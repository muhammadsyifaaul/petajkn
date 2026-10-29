import pytest
from starlette.testclient import TestClient
from app.main import app
from app.services.routing import fallback_urban_estimate, is_cross_island, is_within_indonesia

def test_indonesia_bounds_and_cross_island_routing():
    # 1. Coordinate within Indonesia
    assert is_within_indonesia(-6.2, 106.8) is True
    # Coordinate outside Indonesia
    assert is_within_indonesia(35.6, 139.6) is False  # Tokyo
    assert is_within_indonesia(13.75, 100.5) is False  # Bangkok (lat > 6.5)
    assert is_within_indonesia(-33.86, 151.2) is False # Sydney (lat < -11.5)

    # 2. Cross-island detection
    # Jakarta (Jawa) to Medan (Sumatra)
    assert is_cross_island(-6.2, 106.8, 3.59, 98.67) is True
    # Surabaya to Kudus (both Jawa)
    assert is_cross_island(-7.25, 112.75, -6.80, 110.84) is False

    # 3. Fallback estimate for cross-island route returns ROUTE_UNAVAILABLE
    dist, road, dur, traffic, engine = fallback_urban_estimate(-6.2, 106.8, 3.59, 98.67)
    assert engine == "ROUTE_UNAVAILABLE"
    assert traffic == "LINTAS_PULAU_TIDAK_TERSEDIA"
    assert dur is None
    assert road is None

    # 4. Fallback estimate for route > 250km within same island
    # Jakarta (-6.2, 106.8) to Surabaya (-7.25, 112.75) is > 600km
    dist_far, road_far, dur_far, traffic_far, engine_far = fallback_urban_estimate(-6.2, 106.8, -7.25, 112.75)
    assert engine_far == "ROUTE_UNAVAILABLE"
    assert traffic_far == "JARAK_MELEBIHI_BATAS"
    assert dur_far is None
    assert road_far is None

    # 5. Fallback estimate for local route (< 250km)
    dist_local, road_local, dur_local, traffic_local, engine_local = fallback_urban_estimate(-6.80, 110.84, -6.81, 110.85)
    assert engine_local == "HEURISTIK_GARIS_LURUS"
    assert traffic_local == "ESTIMASI_SIMULASI"
    assert dur_local is not None
    assert road_local is not None

def test_user_pin_coordinate_validation():
    with TestClient(app) as client:
        # Invalid coordinates (outside Indonesia)
        payload_invalid = {
            "fktp_code": "SIMULATED_USER_PIN",
            "service_code": "POLI_JANTUNG",
            "origin_coordinates": [139.69, 35.68],  # Tokyo [lng, lat]
            "simulation_mode": True
        }
        res_inv = client.post("/api/faskes/recommendations", json=payload_invalid)
        assert res_inv.status_code == 400
        assert "luar batas wilayah Indonesia" in res_inv.json()["detail"]

        # Valid coordinates in Kudus
        payload_valid = {
            "fktp_code": "SIMULATED_USER_PIN",
            "service_code": "POLI_JANTUNG",
            "origin_coordinates": [110.8402, -6.8048],
            "simulation_mode": True
        }
        res_val = client.post("/api/faskes/recommendations", json=payload_valid)
        assert res_val.status_code == 200
        recs = res_val.json()
        assert len(recs) > 0
        first_rec = recs[0]
        assert first_rec["breakdown"]["origin_type"] == "SIMULATED_USER_PIN"
        assert first_rec["breakdown"]["routing_engine"] in ["HEURISTIK_GARIS_LURUS", "GOOGLE_ROUTES_V2", "GOOGLE_DISTANCE_MATRIX"]

def test_route_unavailable_locked_and_deprioritized():
    with TestClient(app) as client:
        # User pin in Medan, requesting recommendations including national facilities
        payload = {
            "fktp_code": "SIMULATED_USER_PIN",
            "service_code": "POLI_JANTUNG",
            "origin_coordinates": [98.67, 3.59],  # Medan [lng, lat]
            "simulation_mode": True,
            "include_national": True
        }
        res = client.post("/api/faskes/recommendations", json=payload)
        assert res.status_code == 200
        recs = res.json()
        assert len(recs) > 0
        # Check if any candidate has ROUTE_UNAVAILABLE (e.g. cross island from Medan to Java)
        unroutable = [r for r in recs if r["breakdown"]["routing_engine"] == "ROUTE_UNAVAILABLE"]
        for r in unroutable:
            assert r["breakdown"]["is_locked_by_safeguard"] is True
            assert "Rute darat tidak tersedia" in r["breakdown"]["safeguard_reason"]
            assert r["recommendation_label"] == "RUTE TIDAK TERSEDIA"

def test_fktp_patient_coordinates_pairwise_and_bounds_validation():
    with TestClient(app) as client:
        # 1. Only patient_lat provided -> 422
        res_lat_only = client.get("/api/faskes/fktp?patient_lat=-6.80")
        assert res_lat_only.status_code == 422
        assert "berpasangan" in res_lat_only.json()["detail"]

        # 2. Only patient_lng provided -> 422
        res_lng_only = client.get("/api/faskes/fktp?patient_lng=110.84")
        assert res_lng_only.status_code == 422
        assert "berpasangan" in res_lng_only.json()["detail"]

        # 3. Coordinates outside Indonesia bounds (e.g. Tokyo) -> 422
        res_out_of_bounds = client.get("/api/faskes/fktp?patient_lat=35.68&patient_lng=139.76")
        assert res_out_of_bounds.status_code == 422
        assert "luar batas wilayah Indonesia" in res_out_of_bounds.json()["detail"]

        # 4. Valid coordinates in Kudus -> 200, distance_to_patient_km populated and sorted
        res_valid = client.get("/api/faskes/fktp?province=Jawa+Tengah&regency=Kabupaten+Kudus&patient_lat=-6.8048&patient_lng=110.8402")
        assert res_valid.status_code == 200
        fktps = res_valid.json()
        assert len(fktps) > 0
        distances = [f["distance_to_patient_km"] for f in fktps if f.get("distance_to_patient_km") is not None]
        assert len(distances) == len(fktps)
        # Verify sorted ascending by proximity
        assert distances == sorted(distances)

def test_lokasi_ambulans_origin_and_emergency_eta_ranking():
    with TestClient(app) as client:
        # 1. Test ambulance location origin with GAWAT_DARURAT referral
        payload_ambulans = {
            "fktp_code": "LOKASI_AMBULANS",
            "origin_type": "LOKASI_AMBULANS",
            "origin_name": "Unit Ambulans Darurat #04 (GPS Riil)",
            "origin_coordinates": [110.8402, -6.8048],  # Kudus center
            "service_code": "POLI_BEDAH",
            "referral_type": "GAWAT_DARURAT",
            "simulation_mode": True
        }
        res = client.post("/api/faskes/recommendations", json=payload_ambulans)
        assert res.status_code == 200
        recs = res.json()
        assert len(recs) > 0

        # Unlocked candidates must be sorted primarily by duration_minutes (ETA) ascending
        unlocked = [r for r in recs if not r["breakdown"]["is_locked_by_safeguard"] and r["breakdown"]["duration_minutes"] is not None]
        assert len(unlocked) > 0
        durations = [r["breakdown"]["duration_minutes"] for r in unlocked]
        assert durations == sorted(durations), f"Durations not sorted ascending: {durations}"

        # First unlocked recommendation should be labeled AKSES DARURAT TERCEPAT
        first_unlocked = unlocked[0]
        assert first_unlocked["recommendation_label"] == "AKSES DARURAT TERCEPAT"
        assert first_unlocked["breakdown"]["origin_type"] == "LOKASI_AMBULANS"
        assert "Wajib konfirmasi telepon IGD RS" in first_unlocked["breakdown"]["formula_explanation"]
        assert "kedaruratan IGD" in first_unlocked["breakdown"]["formula_explanation"]

def test_emergency_provenance_and_traffic_fields():
    with TestClient(app) as client:
        payload = {
            "fktp_code": "FKTP-KDS-01",
            "service_code": "POLI_JANTUNG",
            "referral_type": "GAWAT_DARURAT",
            "simulation_mode": True
        }
        res = client.post("/api/faskes/recommendations", json=payload)
        assert res.status_code == 200
        recs = res.json()
        assert len(recs) > 0
        
        for r in recs:
            bd = r["breakdown"]
            # Verify new traffic and timing fields
            assert "baseline_duration_minutes" in bd
            assert "traffic_delay_minutes" in bd
            assert "calculated_at" in bd
            assert "cache_age_seconds" in bd
            assert "route_data_provenance" in bd
            if bd["calculated_at"]:
                # Ensure ISO-formatted string
                assert "T" in bd["calculated_at"]
            if bd["cache_age_seconds"] is not None:
                assert bd["cache_age_seconds"] >= 0.0
            if bd["route_data_provenance"]:
                assert bd["route_data_provenance"] in [
                    "LIVE_TRAFFIC_ESTIMATE",
                    "CACHED_TRAFFIC_ESTIMATE",
                    "NON_TRAFFIC_ROUTE_ESTIMATE",
                    "HEURISTIC_ESTIMATE",
                    "ROUTE_UNAVAILABLE"
                ]
            # V45 polyline and segment fields
            assert "encoded_polyline" in bd
            assert "speed_reading_intervals" in bd
            assert "traffic_segment_summary" in bd
            assert "traffic_condition" in bd
            assert bd["traffic_condition"] == bd["traffic_status"]

def test_google_maps_health_diagnostic():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert "google_maps" in data
        gmaps = data["google_maps"]
        assert "backend_routing_strategy" in gmaps
        assert "TRAFFIC_ON_POLYLINE" in gmaps["backend_routing_strategy"]["primary"]
        assert "routes.polyline.encodedPolyline" in gmaps["backend_routing_strategy"]["field_mask"]
        assert "routes.legs.travelAdvisory.speedReadingIntervals" in gmaps["backend_routing_strategy"]["field_mask"]

@pytest.mark.anyio
async def test_route_calculation_with_polyline_mock():
    from unittest.mock import patch, MagicMock
    from app.services.routing import calculate_route_details, _ROUTE_CACHE

    mock_routes_resp = {
        "routes": [{
            "distanceMeters": 4500,
            "duration": "600s",
            "staticDuration": "450s",
            "polyline": {
                "encodedPolyline": "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
            },
            "legs": [{
                "travelAdvisory": {
                    "speedReadingIntervals": [
                        {"startPolylinePointIndex": 0, "endPolylinePointIndex": 5, "speed": "NORMAL"},
                        {"startPolylinePointIndex": 5, "endPolylinePointIndex": 8, "speed": "SLOW"},
                        {"startPolylinePointIndex": 8, "endPolylinePointIndex": 12, "speed": "TRAFFIC_JAM"}
                    ]
                }
            }]
        }]
    }

    # Clear cache for unique coordinates
    lat1, lng1, lat2, lng2 = -6.8001, 110.8401, -6.8301, 110.8601
    cache_key = f"{lat1:.4f},{lng1:.4f}->{lat2:.4f},{lng2:.4f}"
    _ROUTE_CACHE.pop(cache_key, None)

    mock_resp_obj = MagicMock()
    mock_resp_obj.status_code = 200
    mock_resp_obj.json.return_value = mock_routes_resp

    with patch("app.config.settings.GOOGLE_ROUTES_SERVER_KEY", "MOCK_VALID_API_KEY"):
        with patch("requests.post", return_value=mock_resp_obj):
            res = await calculate_route_details(lat1, lng1, lat2, lng2)
            assert res.routing_engine == "GOOGLE_ROUTES_V2"
            assert res.data_provenance == "LIVE_TRAFFIC_ESTIMATE"
            assert res.traffic_status == "PADAT"  # Jam detected
            assert res.encoded_polyline == "_p~iF~ps|U_ulLnnqC_mqNvxq`@"
            assert res.speed_reading_intervals is not None
            assert len(res.speed_reading_intervals) == 3
            assert res.traffic_segment_summary["has_traffic_jam"] is True
            assert res.traffic_segment_summary["has_slow"] is True
            assert res.traffic_segment_summary["traffic_jam_intervals"] == 1
            assert res.traffic_segment_summary["slow_intervals"] == 1
            assert res.traffic_segment_summary["normal_intervals"] == 1
            assert res.traffic_delay_minutes == 2.5



