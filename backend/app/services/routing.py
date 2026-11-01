import math
import time
import logging
import asyncio
import requests
from datetime import datetime, timezone
from typing import Tuple, List, Dict, Any, NamedTuple, Optional
from app.config import settings

logger = logging.getLogger("peta_jkn.routing")

class RouteCalculationResult(NamedTuple):
    straight_line_km: float
    road_distance_km: Optional[float]
    duration_minutes: Optional[float]
    traffic_status: str
    routing_engine: str
    data_provenance: str
    baseline_duration_minutes: Optional[float] = None
    traffic_delay_minutes: Optional[float] = None
    calculated_at: Optional[str] = None
    cache_age_seconds: Optional[float] = None
    encoded_polyline: Optional[str] = None
    speed_reading_intervals: Optional[List[Dict[str, Any]]] = None
    traffic_segment_summary: Optional[Dict[str, Any]] = None

class CachedRoute(NamedTuple):
    straight_line_km: float
    road_distance_km: Optional[float]
    duration_minutes: Optional[float]
    baseline_duration_minutes: Optional[float]
    traffic_delay_minutes: Optional[float]
    traffic_status: str
    routing_engine: str
    data_provenance: str
    cached_at: float
    encoded_polyline: Optional[str] = None
    speed_reading_intervals: Optional[List[Dict[str, Any]]] = None
    traffic_segment_summary: Optional[Dict[str, Any]] = None

# In-memory routing cache: key = f"{origin_lat},{origin_lng}->{dest_lat},{dest_lng}"
_ROUTE_CACHE: Dict[str, CachedRoute] = {}
CACHE_TTL_SECONDS = 600  # 10 minutes cache

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate great-circle distance between two points in km."""
    R = 6371.0  # Earth radius in kilometers
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat / 2) ** 2 +
         math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2)
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return round(R * c, 2)

def is_within_indonesia(lat: float, lon: float) -> bool:
    """Checks if coordinates are within Indonesia's geographical bounding box."""
    return (-11.5 <= lat <= 6.5) and (95.0 <= lon <= 141.0)

def detect_indonesian_island(lat: float, lon: float) -> str:
    """
    Detects main island region in Indonesia based on geographic bounding regions.
    Used to prevent absurd overland driving heuristics across sea/straits.
    """
    # 1. Jawa & Madura
    if -8.9 <= lat <= -5.7 and 105.8 <= lon <= 114.7:
        return "JAWA"
    # 2. Sumatra & surrounding islands
    if -6.0 <= lat <= 6.0 and 95.0 <= lon <= 106.0:
        if not (-8.9 <= lat <= -5.7 and lon >= 105.8):
            return "SUMATRA"
    # 3. Bali
    if -9.0 <= lat <= -8.0 and 114.4 <= lon <= 115.8:
        return "BALI"
    # 4. Nusa Tenggara (Lombok, Sumbawa, Flores, Sumba, Timor)
    if -11.2 <= lat <= -8.0 and 115.8 < lon <= 125.5:
        return "NUSA_TENGGARA"
    # 5. Kalimantan
    if -4.5 <= lat <= 4.5 and 108.5 <= lon <= 119.5:
        return "KALIMANTAN"
    # 6. Sulawesi
    if -6.0 <= lat <= 2.5 and 118.5 <= lon <= 125.5:
        return "SULAWESI"
    # 7. Maluku
    if -8.5 <= lat <= 3.0 and 125.5 < lon <= 135.0:
        return "MALUKU"
    # 8. Papua
    if -9.5 <= lat <= 1.0 and 130.0 <= lon <= 141.0:
        return "PAPUA"
    return "LAINNYA"

def is_cross_island(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> bool:
    """Returns True if origin and destination are located on different major islands."""
    orig_island = detect_indonesian_island(origin_lat, origin_lon)
    dest_island = detect_indonesian_island(dest_lat, dest_lon)
    return orig_island != dest_island

def fallback_urban_estimate(lat1: float, lon1: float, lat2: float, lon2: float) -> Tuple[float, Optional[float], Optional[float], str, str]:
    """
    Fallback estimation with honest geographic boundaries:
    - If cross-island / cross-sea: routing overland is not available.
    - If distance > 250 km without live verified route: out of reach for local road referral.
    - Intra-island <= 250 km: honest simulation estimate with straight-line winding factor (1.35x @ 25 km/h).
    """
    dist_straight = haversine_distance(lat1, lon1, lat2, lon2)
    
    if is_cross_island(lat1, lon1, lat2, lon2):
        return dist_straight, None, None, "LINTAS_PULAU_TIDAK_TERSEDIA", "ROUTE_UNAVAILABLE"

    if dist_straight > 250.0:
        return dist_straight, None, None, "JARAK_MELEBIHI_BATAS", "ROUTE_UNAVAILABLE"

    road_factor = 1.35  # urban road winding factor
    road_km = round(dist_straight * road_factor, 1)
    mins = max(round((road_km / 25.0) * 60), 5)
    return dist_straight, road_km, float(mins), "ESTIMASI_SIMULASI", "HEURISTIK_GARIS_LURUS"

async def calculate_route_details(
    origin_lat: float, origin_lng: float,
    dest_lat: float, dest_lng: float
) -> RouteCalculationResult:
    """
    Computes complete routing details:
    - straight_line_km (Geodesic / Haversine)
    - road_distance_km (Road network driving distance, or None if route unavailable)
    - duration_minutes (Estimated travel time, or None if route unavailable)
    - traffic_status (Traffic condition / indicator)
    - routing_engine ("GOOGLE_ROUTES_V2", "GOOGLE_DISTANCE_MATRIX", "HEURISTIK_GARIS_LURUS", "ROUTE_UNAVAILABLE")
    - data_provenance ("LIVE_GOOGLE_API", "CACHE", "FALLBACK_ESTIMATE", "TIDAK_TERSEDIA")
    """
    cache_key = f"{origin_lat:.4f},{origin_lng:.4f}->{dest_lat:.4f},{dest_lng:.4f}"
    now = time.time()
    dist_straight = haversine_distance(origin_lat, origin_lng, dest_lat, dest_lng)

    # 0. Check cache
    if cache_key in _ROUTE_CACHE:
        entry = _ROUTE_CACHE[cache_key]
        if now - entry.cached_at < CACHE_TTL_SECONDS:
            cache_age = round(now - entry.cached_at, 1)
            calc_iso = datetime.fromtimestamp(entry.cached_at, tz=timezone.utc).isoformat()
            cache_prov = "CACHED_TRAFFIC_ESTIMATE" if entry.data_provenance in ("LIVE_TRAFFIC_ESTIMATE", "CACHED_TRAFFIC_ESTIMATE") else entry.data_provenance
            return RouteCalculationResult(
                straight_line_km=entry.straight_line_km,
                road_distance_km=entry.road_distance_km,
                duration_minutes=entry.duration_minutes,
                traffic_status=entry.traffic_status,
                routing_engine=entry.routing_engine,
                data_provenance=cache_prov,
                baseline_duration_minutes=entry.baseline_duration_minutes,
                traffic_delay_minutes=entry.traffic_delay_minutes,
                calculated_at=calc_iso,
                cache_age_seconds=cache_age,
                encoded_polyline=entry.encoded_polyline,
                speed_reading_intervals=entry.speed_reading_intervals,
                traffic_segment_summary=entry.traffic_segment_summary
            )

    api_key = settings.effective_routes_server_key
    if not api_key or api_key.startswith("YOUR_"):
        _, road_km, dur_mins, traffic_status, engine = fallback_urban_estimate(origin_lat, origin_lng, dest_lat, dest_lng)
        data_prov = "ROUTE_UNAVAILABLE" if engine == "ROUTE_UNAVAILABLE" else "HEURISTIC_ESTIMATE"
        now_iso = datetime.fromtimestamp(now, tz=timezone.utc).isoformat()
        _ROUTE_CACHE[cache_key] = CachedRoute(
            straight_line_km=dist_straight,
            road_distance_km=road_km,
            duration_minutes=dur_mins,
            baseline_duration_minutes=dur_mins,
            traffic_delay_minutes=0.0,
            traffic_status=traffic_status,
            routing_engine=engine,
            data_provenance=data_prov,
            cached_at=now,
            encoded_polyline=None,
            speed_reading_intervals=None,
            traffic_segment_summary=None
        )
        return RouteCalculationResult(
            straight_line_km=dist_straight,
            road_distance_km=road_km,
            duration_minutes=dur_mins,
            traffic_status=traffic_status,
            routing_engine=engine,
            data_provenance=data_prov,
            baseline_duration_minutes=dur_mins,
            traffic_delay_minutes=0.0,
            calculated_at=now_iso,
            cache_age_seconds=0.0,
            encoded_polyline=None,
            speed_reading_intervals=None,
            traffic_segment_summary=None
        )

    # 1. Try Google Routes API v2
    routes_url = "https://routes.googleapis.com/directions/v2:computeRoutes"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "routes.duration,routes.staticDuration,routes.distanceMeters,routes.polyline.encodedPolyline,routes.legs.travelAdvisory.speedReadingIntervals"
    }
    body = {
        "origin": {"location": {"latLng": {"latitude": origin_lat, "longitude": origin_lng}}},
        "destination": {"location": {"latLng": {"latitude": dest_lat, "longitude": dest_lng}}},
        "travelMode": "DRIVE",
        "routingPreference": "TRAFFIC_AWARE",
        "extraComputations": ["TRAFFIC_ON_POLYLINE"]
    }

    def _fetch_routes_api():
        try:
            resp = requests.post(routes_url, headers=headers, json=body, timeout=3.5)
            if resp.status_code == 200:
                data = resp.json()
                if "routes" in data and len(data["routes"]) > 0:
                    route = data["routes"][0]
                    meters = route.get("distanceMeters", 0)
                    duration_str = route.get("duration", "0s")
                    static_duration_str = route.get("staticDuration", duration_str)

                    dur_seconds = int(duration_str.replace("s", "")) if duration_str.endswith("s") else int(float(duration_str))
                    static_seconds = int(static_duration_str.replace("s", "")) if static_duration_str.endswith("s") else int(float(static_duration_str))

                    road_km = round(meters / 1000.0, 1)
                    duration_mins = round(dur_seconds / 60.0, 1)
                    baseline_mins = round(static_seconds / 60.0, 1)
                    delay_seconds = max(0, dur_seconds - static_seconds)
                    delay_mins = round(delay_seconds / 60.0, 1)

                    # Extract polyline and speedReadingIntervals
                    encoded_polyline = route.get("polyline", {}).get("encodedPolyline")
                    legs = route.get("legs", [])
                    speed_reading_intervals = None
                    if legs and isinstance(legs, list) and len(legs) > 0 and "travelAdvisory" in legs[0]:
                        speed_reading_intervals = legs[0]["travelAdvisory"].get("speedReadingIntervals")
                    elif "travelAdvisory" in route:
                        speed_reading_intervals = route["travelAdvisory"].get("speedReadingIntervals")

                    ratio = dur_seconds / max(1, static_seconds)
                    segment_summary = None
                    if speed_reading_intervals:
                        norm_cnt = sum(1 for iv in speed_reading_intervals if iv.get("speed") == "NORMAL")
                        slow_cnt = sum(1 for iv in speed_reading_intervals if iv.get("speed") == "SLOW")
                        jam_cnt = sum(1 for iv in speed_reading_intervals if iv.get("speed") == "TRAFFIC_JAM")
                        has_traffic_jam = jam_cnt > 0
                        has_slow = slow_cnt > 0
                        segment_summary = {
                            "total_intervals": len(speed_reading_intervals),
                            "normal_intervals": norm_cnt,
                            "slow_intervals": slow_cnt,
                            "traffic_jam_intervals": jam_cnt,
                            "has_traffic_jam": has_traffic_jam,
                            "has_slow": has_slow
                        }
                        if has_traffic_jam or (ratio >= 1.25 and delay_mins >= 3.0):
                            traffic_status = "PADAT"
                        elif has_slow or (ratio >= 1.10 and delay_mins >= 1.5):
                            traffic_status = "RAMAI_LANCAR"
                        else:
                            traffic_status = "LANCAR"
                    else:
                        if ratio >= 1.25 and delay_mins >= 3.0:
                            traffic_status = "PADAT"
                        elif ratio >= 1.10 and delay_mins >= 1.5:
                            traffic_status = "RAMAI_LANCAR"
                        else:
                            traffic_status = "LANCAR"

                    return (
                        road_km, duration_mins, baseline_mins, delay_mins,
                        traffic_status, "GOOGLE_ROUTES_V2", "LIVE_TRAFFIC_ESTIMATE",
                        encoded_polyline, speed_reading_intervals, segment_summary
                    )
        except Exception as e:
            logger.debug(f"Routes API v2 attempt exception: {e}")
        return None

    route_res = await asyncio.to_thread(_fetch_routes_api)
    if route_res:
        road_km, dur_mins, baseline_mins, delay_mins, traffic_status, engine, prov, enc_poly, intervals, seg_summary = route_res
        now_iso = datetime.fromtimestamp(now, tz=timezone.utc).isoformat()
        _ROUTE_CACHE[cache_key] = CachedRoute(
            straight_line_km=dist_straight,
            road_distance_km=road_km,
            duration_minutes=dur_mins,
            baseline_duration_minutes=baseline_mins,
            traffic_delay_minutes=delay_mins,
            traffic_status=traffic_status,
            routing_engine=engine,
            data_provenance=prov,
            cached_at=now,
            encoded_polyline=enc_poly,
            speed_reading_intervals=intervals,
            traffic_segment_summary=seg_summary
        )
        return RouteCalculationResult(
            straight_line_km=dist_straight,
            road_distance_km=road_km,
            duration_minutes=dur_mins,
            traffic_status=traffic_status,
            routing_engine=engine,
            data_provenance=prov,
            baseline_duration_minutes=baseline_mins,
            traffic_delay_minutes=delay_mins,
            calculated_at=now_iso,
            cache_age_seconds=0.0,
            encoded_polyline=enc_poly,
            speed_reading_intervals=intervals,
            traffic_segment_summary=seg_summary
        )

    # 2. Try Google Directions API (widely available, returns encoded_polyline)
    directions_url = "https://maps.googleapis.com/maps/api/directions/json"
    directions_params = {
        "origin": f"{origin_lat},{origin_lng}",
        "destination": f"{dest_lat},{dest_lng}",
        "mode": "driving",
        "departure_time": "now",
        "traffic_model": "best_guess",
        "key": api_key
    }

    def _fetch_directions_api():
        try:
            resp = requests.get(directions_url, params=directions_params, timeout=4.0)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") == "OK" and data.get("routes"):
                    route = data["routes"][0]
                    leg = route["legs"][0]
                    meters = leg["distance"]["value"]
                    static_seconds = leg["duration"]["value"]
                    has_traffic = "duration_in_traffic" in leg
                    dur_seconds = leg.get("duration_in_traffic", leg["duration"])["value"]

                    road_km = round(meters / 1000.0, 1)
                    duration_mins = round(dur_seconds / 60.0, 1)
                    baseline_mins = round(static_seconds / 60.0, 1)
                    delay_seconds = max(0, dur_seconds - static_seconds)
                    delay_mins = round(delay_seconds / 60.0, 1)

                    ratio = dur_seconds / max(1, static_seconds)
                    if ratio >= 1.25 and delay_mins >= 3.0:
                        traffic_status = "PADAT"
                    elif ratio >= 1.10 and delay_mins >= 1.5:
                        traffic_status = "RAMAI_LANCAR"
                    else:
                        traffic_status = "LANCAR"

                    # overview_polyline covers the entire route — this is what the map draws
                    encoded_polyline = route.get("overview_polyline", {}).get("points")
                    prov = "LIVE_TRAFFIC_ESTIMATE" if has_traffic else "NON_TRAFFIC_ROUTE_ESTIMATE"
                    return road_km, duration_mins, baseline_mins, delay_mins, traffic_status, "GOOGLE_DIRECTIONS_API", prov, encoded_polyline
        except Exception as e:
            logger.debug(f"Directions API attempt exception: {e}")
        return None

    directions_res = await asyncio.to_thread(_fetch_directions_api)
    if directions_res:
        road_km, dur_mins, baseline_mins, delay_mins, traffic_status, engine, prov, enc_poly = directions_res
        now_iso = datetime.fromtimestamp(now, tz=timezone.utc).isoformat()
        _ROUTE_CACHE[cache_key] = CachedRoute(
            straight_line_km=dist_straight,
            road_distance_km=road_km,
            duration_minutes=dur_mins,
            baseline_duration_minutes=baseline_mins,
            traffic_delay_minutes=delay_mins,
            traffic_status=traffic_status,
            routing_engine=engine,
            data_provenance=prov,
            cached_at=now,
            encoded_polyline=enc_poly,
            speed_reading_intervals=None,
            traffic_segment_summary=None
        )
        return RouteCalculationResult(
            straight_line_km=dist_straight,
            road_distance_km=road_km,
            duration_minutes=dur_mins,
            traffic_status=traffic_status,
            routing_engine=engine,
            data_provenance=prov,
            baseline_duration_minutes=baseline_mins,
            traffic_delay_minutes=delay_mins,
            calculated_at=now_iso,
            cache_age_seconds=0.0,
            encoded_polyline=enc_poly,
            speed_reading_intervals=None,
            traffic_segment_summary=None
        )

    # 3. Try Legacy Distance Matrix API
    legacy_url = "https://maps.googleapis.com/maps/api/distancematrix/json"
    params = {
        "origins": f"{origin_lat},{origin_lng}",
        "destinations": f"{dest_lat},{dest_lng}",
        "departure_time": "now",
        "traffic_model": "best_guess",
        "key": api_key
    }

    def _fetch_distance_matrix():
        try:
            resp = requests.get(legacy_url, params=params, timeout=3.5)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") == "OK":
                    row = data["rows"][0]["elements"][0]
                    if row.get("status") == "OK":
                        meters = row["distance"]["value"]
                        static_seconds = row["duration"]["value"]
                        has_traffic = "duration_in_traffic" in row
                        dur_seconds = row.get("duration_in_traffic", row["duration"])["value"]

                        road_km = round(meters / 1000.0, 1)
                        duration_mins = round(dur_seconds / 60.0, 1)
                        baseline_mins = round(static_seconds / 60.0, 1)
                        delay_seconds = max(0, dur_seconds - static_seconds)
                        delay_mins = round(delay_seconds / 60.0, 1)

                        ratio = dur_seconds / max(1, static_seconds)
                        if ratio >= 1.25 and delay_mins >= 3.0:
                            traffic_status = "PADAT"
                        elif ratio >= 1.10 and delay_mins >= 1.5:
                            traffic_status = "RAMAI_LANCAR"
                        else:
                            traffic_status = "LANCAR"

                        prov = "LIVE_TRAFFIC_ESTIMATE" if has_traffic else "NON_TRAFFIC_ROUTE_ESTIMATE"
                        return road_km, duration_mins, baseline_mins, delay_mins, traffic_status, "GOOGLE_DISTANCE_MATRIX", prov
        except Exception as e:
            logger.debug(f"Distance Matrix legacy attempt exception: {e}")
        return None

    legacy_res = await asyncio.to_thread(_fetch_distance_matrix)
    if legacy_res:
        road_km, dur_mins, baseline_mins, delay_mins, traffic_status, engine, prov = legacy_res
        now_iso = datetime.fromtimestamp(now, tz=timezone.utc).isoformat()
        _ROUTE_CACHE[cache_key] = CachedRoute(
            straight_line_km=dist_straight,
            road_distance_km=road_km,
            duration_minutes=dur_mins,
            baseline_duration_minutes=baseline_mins,
            traffic_delay_minutes=delay_mins,
            traffic_status=traffic_status,
            routing_engine=engine,
            data_provenance=prov,
            cached_at=now,
            encoded_polyline=None,
            speed_reading_intervals=None,
            traffic_segment_summary=None
        )
        return RouteCalculationResult(
            straight_line_km=dist_straight,
            road_distance_km=road_km,
            duration_minutes=dur_mins,
            traffic_status=traffic_status,
            routing_engine=engine,
            data_provenance=prov,
            baseline_duration_minutes=baseline_mins,
            traffic_delay_minutes=delay_mins,
            calculated_at=now_iso,
            cache_age_seconds=0.0,
            encoded_polyline=None,
            speed_reading_intervals=None,
            traffic_segment_summary=None
        )

    # 4. Graceful Fallback to Geometric Heuristic
    _, road_km, dur_mins, traffic_status, engine = fallback_urban_estimate(origin_lat, origin_lng, dest_lat, dest_lng)
    data_prov = "ROUTE_UNAVAILABLE" if engine == "ROUTE_UNAVAILABLE" else "HEURISTIC_ESTIMATE"
    now_iso = datetime.fromtimestamp(now, tz=timezone.utc).isoformat()
    _ROUTE_CACHE[cache_key] = CachedRoute(
        straight_line_km=dist_straight,
        road_distance_km=road_km,
        duration_minutes=dur_mins,
        baseline_duration_minutes=dur_mins,
        traffic_delay_minutes=0.0,
        traffic_status=traffic_status,
        routing_engine=engine,
        data_provenance=data_prov,
        cached_at=now,
        encoded_polyline=None,
        speed_reading_intervals=None,
        traffic_segment_summary=None
    )
    return RouteCalculationResult(
        straight_line_km=dist_straight,
        road_distance_km=road_km,
        duration_minutes=dur_mins,
        traffic_status=traffic_status,
        routing_engine=engine,
        data_provenance=data_prov,
        baseline_duration_minutes=dur_mins,
        traffic_delay_minutes=0.0,
        calculated_at=now_iso,
        cache_age_seconds=0.0,
        encoded_polyline=None,
        speed_reading_intervals=None,
        traffic_segment_summary=None
    )

async def calculate_route_matrix(
    origin_lat: float, origin_lng: float,
    dest_lat: float, dest_lng: float
) -> Tuple[Optional[float], Optional[float], str]:
    """Backward-compatible wrapper returning (road_distance_km, duration_minutes, traffic_status)."""
    res = await calculate_route_details(origin_lat, origin_lng, dest_lat, dest_lng)
    return res.road_distance_km, res.duration_minutes, res.traffic_status

async def check_google_maps_health() -> Dict[str, Any]:
    """Diagnoses Google Maps API integration state."""
    server_key = settings.effective_routes_server_key
    has_key = bool(server_key and not server_key.startswith("YOUR_"))
    
    js_sdk_status = "NOT_CONFIGURED"
    js_sdk_code = None
    
    if has_key:
        def _check_js():
            try:
                r = requests.get(f"https://maps.googleapis.com/maps/api/js?key={server_key}", timeout=4.0)
                return r.status_code, "OK" if r.status_code == 200 else f"HTTP_{r.status_code}"
            except Exception as e:
                return 500, str(e)
                
        code, status = await asyncio.to_thread(_check_js)
        js_sdk_code = code
        js_sdk_status = status

    return {
        "api_key_configured": has_key,
        "maps_javascript_sdk": {
            "status": js_sdk_status,
            "http_status": js_sdk_code,
            "used_by": "Frontend React Map Canvas & Markers"
        },
        "backend_routing_strategy": {
            "primary": "Google Routes API v2 (TRAFFIC_AWARE + TRAFFIC_ON_POLYLINE)",
            "secondary": "Google Directions API (driving mode, overview_polyline)",
            "tertiary": "Google Distance Matrix (traffic_model: best_guess)",
            "fallback": "Haversine + Urban Road Winding Factor (1.35x @ 25km/h)",
            "resilience": "Automatic graceful degradation, zero downtime guarantee",
            "field_mask": "routes.duration,routes.staticDuration,routes.distanceMeters,routes.polyline.encodedPolyline,routes.legs.travelAdvisory.speedReadingIntervals",
            "extra_computations": ["TRAFFIC_ON_POLYLINE"],
            "provenance_contract": [
                "LIVE_TRAFFIC_ESTIMATE",
                "CACHED_TRAFFIC_ESTIMATE",
                "NON_TRAFFIC_ROUTE_ESTIMATE",
                "HEURISTIC_ESTIMATE",
                "ROUTE_UNAVAILABLE"
            ]
        },
        "routing_cache_entries": len(_ROUTE_CACHE)
    }
