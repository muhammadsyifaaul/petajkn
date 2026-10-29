import logging
import hashlib
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.config import settings
from app.schemas.domain import (
    HospitalBase, PoliklinikService, ScoreBreakdown,
    HospitalRecommendation, RecommendationRequest,
    FKTPBase, GeoLocation, OriginType, CoverageStatus
)
from app.services.routing import calculate_route_details
from app.adapters.directory import get_directory_adapter
from app.adapters.siranap import get_siranap_provider

logger = logging.getLogger("peta_jkn.recommendation")

def get_deterministic_demo_metrics(hospital_code: str, service_code: str) -> Dict[str, Any]:
    """
    Generates deterministic, stable capacity telemetry for regional simulation.
    Uses MD5 hash of hospital_code + service_code as seed so that numbers remain
    consistent across re-queries without mutating the database.
    """
    seed_str = f"{hospital_code}:{service_code}"
    seed_hex = hashlib.md5(seed_str.encode("utf-8")).hexdigest()
    seed_int = int(seed_hex[:8], 16)

    # BOR between 42.0% and 88.5%
    # Predictably triggers safeguard overcapacity (>=85%) when seed_int % 470 >= 430 (~9%)
    bor = round(42.0 + (seed_int % 470) / 10.0, 1)

    # Quota remaining: predictable exhaustion (0) in ~14% of cases
    if (seed_int % 7) == 0:
        quota = 0
    else:
        quota = 3 + (seed_int % 22)

    total_beds = 100 + (seed_int % 250)
    occupied_beds = int(total_beds * (bor / 100.0))

    return {
        "bor": bor,
        "quota_remaining": quota,
        "quota_total": max(quota, 25),
        "total_beds": total_beds,
        "occupied_beds": occupied_beds
    }

def normalize_duration_score(duration_mins: Optional[float]) -> float:
    """Normalize travel time into 0-100 score (10 mins or less = 100, 60 mins or more = 10). Returns 0.0 if duration is None (route unavailable)."""
    if duration_mins is None:
        return 0.0
    if duration_mins <= 10.0:
        return 100.0
    if duration_mins >= 60.0:
        return 10.0
    return round(100.0 - ((duration_mins - 10.0) / 50.0) * 90.0, 1)

def normalize_quota_score(quota_remaining: int, max_benchmark: int = 25) -> float:
    """Normalize remaining quota into 0-100 score."""
    if quota_remaining <= 0:
        return 0.0
    score = (quota_remaining / float(max_benchmark)) * 100.0
    return round(min(100.0, max(0.0, score)), 1)

def normalize_bor_score(bor: float, threshold: float = 85.0, target_safe: float = 50.0) -> float:
    """Normalize BOR (Capacity health) into 0-100 score. Lower BOR = healthier = higher score."""
    if bor >= threshold:
        return 0.0
    if bor <= target_safe:
        return 100.0
    # Linear scale between 50% and 85%
    score = ((threshold - bor) / (threshold - target_safe)) * 100.0
    return round(min(100.0, max(0.0, score)), 1)

async def generate_hospital_recommendations(
    request: RecommendationRequest
) -> List[HospitalRecommendation]:
    """
    Evaluates candidate hospitals for a given referring FKTP and required Poliklinik service.
    
    Principles:
    1. The referring FKTP is the MANDATORY clinical origin for all route and travel calculations.
       Patient coordinates (if provided) are never used as the referral routing origin.
    2. Candidates must strictly possess and offer the requested clinical service/competency.
    3. Calculates straight-line (Haversine) vs road network driving distance transparently.
    4. Distinguishes live/simulation facilities (with DWS scoring & reservation capability)
       from static national directory catalog facilities (honest null scores, non-reservable).
    5. Evaluates Safeguard BOR > 85% and quota availability.
    6. Produces auditable provenance metadata (routing engine, SIMRS update timestamp).
    """
    directory_adapter = get_directory_adapter()
    siranap_provider = get_siranap_provider()

    # 1. Fetch and Validate Referring FKTP (Mandatory Origin)
    if not request.fktp_code or not str(request.fktp_code).strip():
        raise ValueError("Kode faskes asal (fktp_code) wajib disediakan sebagai titik tolak rute rujukan.")

    is_ambulance = (request.origin_type == OriginType.LOKASI_AMBULANS or request.fktp_code == "LOKASI_AMBULANS")
    if is_ambulance or request.fktp_code == "SIMULATED_USER_PIN" or request.origin_type == OriginType.SIMULATED_USER_PIN:
        if not request.origin_coordinates or len(request.origin_coordinates) < 2:
            detail = "Koordinat armada ambulans [lng, lat] wajib disediakan." if is_ambulance else "Koordinat titik pin pengguna wajib disediakan [lng, lat] untuk titik asal simulasi."
            raise ValueError(detail)
        fktp_lng, fktp_lat = float(request.origin_coordinates[0]), float(request.origin_coordinates[1])
        if not (-11.5 <= fktp_lat <= 6.5 and 95.0 <= fktp_lng <= 141.0):
            raise ValueError(f"Koordinat titik asal [{fktp_lat}, {fktp_lng}] berada di luar batas wilayah Indonesia (-11.5 s/d 6.5 LU/LS, 95.0 s/d 141.0 BT).")
        
        origin_code = "LOKASI_AMBULANS" if is_ambulance else "SIMULATED_USER_PIN"
        origin_type = OriginType.LOKASI_AMBULANS if is_ambulance else OriginType.SIMULATED_USER_PIN
        default_name = "Lokasi Armada Ambulans (GPS Lapangan)" if is_ambulance else "Titik Pin Pengguna (Simulasi)"
        origin_name = request.origin_name or default_name
        origin_type_desc = "Ambulans Gawat Darurat" if is_ambulance else "Titik Peta Simulasi"
        origin_addr = "Posisi koordinat armada ambulans (Penentuan GPS/Pin lapangan)" if is_ambulance else "Titik koordinat ditentukan langsung pada peta interaktif"
        prov_note = "Titik tolak rute darurat diambil dari koordinat armada ambulans saat ini." if is_ambulance else "Titik asal simulasi ditentukan dari penempatan pin manual pengguna."

        fktp = FKTPBase(
            code=origin_code,
            name=origin_name,
            type=origin_type_desc,
            address=origin_addr,
            city=request.regency_city or "Simulasi",
            province=request.province or "Indonesia",
            regency_city=request.regency_city or "Simulasi",
            location=GeoLocation(coordinates=[fktp_lng, fktp_lat]),
            coverage_status=CoverageStatus.DEMO_SIMULATION,
            data_source="AMBULANCE_GPS_LOCATION" if is_ambulance else "USER_PIN_SIMULATION",
            is_simulation=True,
            origin_type=origin_type,
            provenance_note=prov_note
        )
    else:
        fktp = await directory_adapter.get_fktp_by_code(request.fktp_code)
        if not fktp:
            raise ValueError(f"FKTP perujuk dengan kode '{request.fktp_code}' tidak ditemukan dalam direktori faskes.")

        if not fktp.location or not fktp.location.coordinates or len(fktp.location.coordinates) < 2:
            raise ValueError(f"FKTP perujuk '{fktp.name}' ({fktp.code}) tidak memiliki koordinat lokasi yang valid.")

        fktp_lng, fktp_lat = fktp.location.coordinates[0], fktp.location.coordinates[1]

    fktp_reg_name = (fktp.regency_city or fktp.city or "").strip().lower()
    is_kudus_origin = (
        ("kudus" in fktp_reg_name) or
        (fktp.code.startswith("FKTP-KDS"))
    )

    is_regional_simulation = (
        request.simulation_mode or
        (fktp.origin_type in (OriginType.SIMULATED_USER_PIN, OriginType.SIMULATED_FROM_MAPPED_FACILITY, OriginType.LOKASI_AMBULANS)) or
        (fktp.code in ("SIMULATED_USER_PIN", "LOKASI_AMBULANS")) or
        (not is_kudus_origin)
    )

    if fktp.origin_type == OriginType.LOKASI_AMBULANS:
        scenario_scope_label = "Titik Asal: Posisi Armada Ambulans (Kedaruratan)"
    elif is_kudus_origin:
        scenario_scope_label = "Konteks Simulasi: FKTP Kudus (Asal Rute)"
    elif is_regional_simulation:
        origin_city_clean = fktp.regency_city or fktp.city or request.regency_city or "Regional"
        scenario_scope_label = f"Metrik Simulasi PETA-JKN ({origin_city_clean})"
    else:
        scenario_scope_label = "Katalog Terdaftar"
    scenario_origin_name = fktp.name

    # Auto-enable national directory search when target region is outside Kudus simulation
    include_nat = request.include_national or is_regional_simulation
    if request.regency_city and request.regency_city != "Semua Kabupaten/Kota":
        if "kudus" not in request.regency_city.lower() and "3319" not in request.regency_city.lower():
            include_nat = True
    elif request.province and request.province != "Semua Provinsi":
        if "jawa tengah" not in request.province.lower() and request.province.upper() not in ("JT", "33"):
            include_nat = True

    # 2. Fetch candidate hospitals possessing the requested service
    candidates = await directory_adapter.search_candidate_hospitals(
        service_code=request.service_code,
        province=request.province,
        regency=request.regency_city,
        search_radius_km=request.search_radius_km,
        search_query=request.search_query,
        include_national=include_nat,
        bpjs_only=request.bpjs_only
    )

    if not candidates:
        logger.info(f"Tidak ada kandidat faskes rujukan yang memiliki layanan {request.service_code}")
        return []

    recommendations: List[HospitalRecommendation] = []

    # Dynamic Weight Score configuration based on clinical urgency and referral type
    ref_type = getattr(request, "referral_type", None) or "RAWAT_JALAN"
    if hasattr(ref_type, "value"):
        ref_type = ref_type.value

    if ref_type == "GAWAT_DARURAT" or request.urgency_level == "PRIORITAS":
        # IGD triase 24 jam: Kuota poli rawat jalan tidak dinilai; prioritas mutlak kecepatan rute & kapasitas
        w_eta = 0.70
        w_quota = 0.00
        w_bor = 0.30
    elif ref_type == "RAWAT_INAP":
        # Rawat inap: Menilai ketersediaan tempat tidur (BOR) dan waktu tempuh; kuota poli rawat jalan tidak dinilai
        w_eta = 0.40
        w_quota = 0.00
        w_bor = 0.60
    else:  # REGULER / RAWAT_JALAN
        # Rawat jalan: Menilai kuota poli terjadwal, waktu tempuh, dan kapasitas rumah sakit
        w_eta = 0.35
        w_quota = 0.35
        w_bor = 0.30

    for cand in candidates:
        if not cand.location or not cand.location.coordinates or len(cand.location.coordinates) < 2:
            continue

        hosp_lng, hosp_lat = cand.location.coordinates[0], cand.location.coordinates[1]

        # Determine if referral is cross-region (antar-kabupaten/kota)
        is_cross_region = False
        fktp_reg = (fktp.regency_city or "").strip().lower()
        cand_reg = (cand.regency_city or "").strip().lower()
        if fktp_reg and cand_reg and fktp_reg != cand_reg:
            is_cross_region = True
        elif fktp.province and cand.province and fktp.province.strip().lower() != cand.province.strip().lower():
            is_cross_region = True

        cand.is_cross_region = is_cross_region

        # Route calculation strictly from referring FKTP to destination hospital
        route_info = await calculate_route_details(
            origin_lat=fktp_lat, origin_lng=fktp_lng,
            dest_lat=hosp_lat, dest_lng=hosp_lng
        )

        # Check search radius constraint if specified
        if request.search_radius_km and route_info.straight_line_km > request.search_radius_km:
            continue

        # Find matching poliklinik service
        matched_service = next(
            (s for s in cand.services if s.code == request.service_code),
            None
        )
        if not matched_service:
            continue

        # Determine route feasibility: route must exist and be within 250 km driving radius
        is_route_available = (
            route_info.duration_minutes is not None and
            route_info.routing_engine != "ROUTE_UNAVAILABLE" and
            (route_info.straight_line_km is None or route_info.straight_line_km <= 250.0)
        )

        has_real_capacity = (
            cand.capacity_status in ("SIMULATION", "LIVE") and
            cand.bor is not None
        )

        if not is_route_available:
            # Out of reach (>250 km or cross-island) or road route unavailable:
            # Must NOT calculate DWS, must NOT fabricate synthetic capacity/quota/BOR.
            # Purely catalog comparison entry.
            bor = None
            quota = None
            data_provenance = "KATALOG_DIREKTORI"
            capacity_status = "UNAVAILABLE"
            cand.capacity_status = capacity_status
            is_demo_metrics = False
            calculate_dws = False
        elif has_real_capacity:
            quota = matched_service.quota_remaining
            bor = cand.bor
            data_provenance = cand.data_source or "SIMULASI_TERJADWAL"
            capacity_status = "SIMULATION"
            cand.capacity_status = capacity_status
            is_demo_metrics = False
            calculate_dws = True
        elif is_regional_simulation:
            # Regional simulation mode: generate deterministic demo metrics for reachable candidate
            demo_metrics = get_deterministic_demo_metrics(cand.code, request.service_code)
            bor = demo_metrics["bor"]
            quota = demo_metrics["quota_remaining"]
            cand.bor = bor
            cand.total_beds = demo_metrics["total_beds"]
            cand.occupied_beds = demo_metrics["occupied_beds"]
            matched_service.quota_remaining = quota
            matched_service.quota_total = demo_metrics["quota_total"]
            data_provenance = "SIMULASI_DEMO_REGIONAL"
            capacity_status = "SIMULATION"
            cand.capacity_status = capacity_status
            is_demo_metrics = True
            calculate_dws = True
        else:
            bor = None
            quota = None
            data_provenance = "KATALOG_DIREKTORI"
            capacity_status = "UNAVAILABLE"
            cand.capacity_status = capacity_status
            is_demo_metrics = False
            calculate_dws = False

        if calculate_dws:
            # Normalized component scores (0 - 100)
            score_eta = normalize_duration_score(route_info.duration_minutes)
            score_quota = normalize_quota_score(quota)
            score_bor = normalize_bor_score(bor, settings.SAFEGUARD_BOR_THRESHOLD, settings.SAFEGUARD_BOR_TARGET)

            # Composite DWS score
            total_score = round(
                (score_eta * w_eta) + (score_quota * w_quota) + (score_bor * w_bor),
                1
            )

            # Safeguard Evaluation & Categorization
            is_locked = False
            safeguard_reason = None
            safeguard_category = None

            if bor is not None and bor >= settings.SAFEGUARD_BOR_THRESHOLD:
                is_locked = True
                safeguard_category = "OVERCAPACITY_BOR"
                safeguard_reason = f"Keterisian tempat tidur (BOR) kritis ({bor:.1f}% >= {settings.SAFEGUARD_BOR_THRESHOLD}%). Penguncian otomatis aktif untuk mencegah overcapacity."
            elif w_quota > 0 and quota is not None and quota <= 0:
                is_locked = True
                safeguard_category = "KUOTA_HABIS"
                safeguard_reason = "Kuota poliklinik spesialis rawat jalan untuk hari ini telah penuh (0 slot tersisa)."

            # Separate provenances per metric dimension
            if cand.data_source and "RS_ONLINE" in cand.data_source.upper():
                profile_prov = "RS Online Kemenkes (Feed Publik)"
            elif cand.data_source:
                profile_prov = cand.data_source
            else:
                profile_prov = "Katalog Direktori Nasional"

            if is_kudus_origin and not is_demo_metrics:
                capacity_prov = "Simulasi PETA-JKN (Sintetis prototipe Kudus)"
            else:
                origin_city_clean = fktp.regency_city or fktp.city or request.regency_city or "Regional"
                capacity_prov = f"Simulasi PETA-JKN (Nilai sintetis {origin_city_clean}, tanpa feed live RS)"

            if route_info.routing_engine == "ROUTE_UNAVAILABLE":
                route_prov = "Rute Darat Tidak Tersedia (Lintas Pulau / Jarak > 250 km)"
            elif route_info.routing_engine == "GOOGLE_ROUTES_V2":
                route_prov = "Google Routes API (Navigasi Jaringan Jalan Riil)"
            elif route_info.routing_engine == "GOOGLE_DISTANCE_MATRIX":
                route_prov = "Google Distance Matrix (Navigasi Jaringan Jalan Riil)"
            else:
                route_prov = "Estimasi demo berbasis garis lurus / heuristik (Faktor Belokan 1.35x @ 25 km/jam; Bukan Navigasi Jalan Riil)"

            eligibility_notes = []
            if is_kudus_origin:
                eligibility_notes.append("Konteks Simulasi: FKTP Kudus (Titik Asal Rute, Kapasitas Simulasi Lokal PETA-JKN)")
                eligibility_notes.append("Bukan data operasional / koneksi live faskes")
            else:
                origin_city_clean = fktp.regency_city or fktp.city or request.regency_city or "Regional"
                eligibility_notes.append(f"Metrik Simulasi PETA-JKN (Titik Asal: {fktp.name}, {origin_city_clean})")
                eligibility_notes.append("Nilai sintetis prototipe; bukan data operasional rumah sakit")

            eligibility_notes.append(f"Titik asal rute: {fktp.name}")
            eligibility_notes.append(f"Metode rute: {route_info.routing_engine}")
            if route_info.traffic_status == "LINTAS_PULAU_TIDAK_TERSEDIA":
                eligibility_notes.append("Rute Darat: Lintas pulau (tidak tersedia rute darat)")
            elif route_info.traffic_status == "JARAK_MELEBIHI_BATAS":
                eligibility_notes.append("Rute Darat: Jarak melebihi batas estimasi darat (>250 km)")
            if is_cross_region:
                eligibility_notes.append(f"Rujukan Antar-Wilayah: Dari {fktp.regency_city} ke {cand.regency_city}")
            if is_locked:
                if safeguard_category == "RUTE_TIDAK_TERSEDIA":
                    eligibility_notes.append("Status: Terkunci (Rute darat tidak tersedia / lintas pulau)")
                elif safeguard_category == "OVERCAPACITY_BOR":
                    eligibility_notes.append(f"Status: Terkunci Safeguard BOR Kritis {bor:.1f}% (Perlu override dokter berwenang jika darurat)")
                elif safeguard_category == "KUOTA_HABIS":
                    eligibility_notes.append("Status: Terkunci Safeguard Kuota Habis (0 slot tersisa)")
                else:
                    eligibility_notes.append("Status: Terkunci Safeguard")

            dws_weights = {
                "eta_weight": w_eta,
                "quota_weight": w_quota,
                "bor_weight": w_bor
            }
            eta_disp = f"{score_eta:.1f}" if route_info.duration_minutes is not None else "0.0 (Rute N/A)"
            if ref_type == "RAWAT_INAP":
                formula_explanation = (
                    f"DWS = ({score_bor:.1f} BOR × {w_bor:.2f}) + ({eta_disp} ETA × {w_eta:.2f}) = {total_score:.1f} "
                    f"(Prioritas keterisian tempat tidur; kuota poli rawat jalan tidak dinilai)"
                )
            elif ref_type == "GAWAT_DARURAT" or request.urgency_level == "PRIORITAS":
                eta_val = f"{route_info.duration_minutes:.0f} menit" if route_info.duration_minutes is not None else "Rute N/A"
                formula_explanation = (
                    f"Prioritas Akses Darurat Tercepat (kedaruratan IGD): Estimasi waktu tempuh {eta_val} (Kondisi: {route_info.traffic_status}, Sumber Rute: {route_info.data_provenance}). "
                    f"Kapasitas BOR: {bor:.1f}%. Wajib konfirmasi telepon IGD RS sebelum rujukan."
                )
            else:
                formula_explanation = (
                    f"DWS = ({score_quota:.1f} Kuota × {w_quota:.2f}) + ({eta_disp} ETA × {w_eta:.2f}) + ({score_bor:.1f} BOR × {w_bor:.2f}) = {total_score:.1f}"
                )

            breakdown = ScoreBreakdown(
                distance_km=route_info.road_distance_km,
                straight_line_km=route_info.straight_line_km,
                road_distance_km=route_info.road_distance_km,
                duration_minutes=route_info.duration_minutes,
                baseline_duration_minutes=route_info.baseline_duration_minutes,
                traffic_delay_minutes=route_info.traffic_delay_minutes,
                calculated_at=route_info.calculated_at,
                cache_age_seconds=route_info.cache_age_seconds,
                traffic_status=route_info.traffic_status,
                traffic_condition=route_info.traffic_status,
                routing_engine=route_info.routing_engine,
                data_provenance=data_provenance,
                route_data_provenance=route_info.data_provenance,
                encoded_polyline=route_info.encoded_polyline,
                speed_reading_intervals=route_info.speed_reading_intervals,
                traffic_segment_summary=route_info.traffic_segment_summary,
                last_data_sync=cand.updated_at,
                eligibility_notes=eligibility_notes,
                quota_remaining=quota,
                bor=bor,
                score_distance=score_eta,
                score_quota=score_quota,
                score_bor=score_bor,
                total_dws_score=total_score,
                is_locked_by_safeguard=is_locked,
                safeguard_reason=safeguard_reason,
                safeguard_category=safeguard_category,
                scenario_scope_label=scenario_scope_label,
                scenario_origin_name=scenario_origin_name,
                profile_provenance=profile_prov,
                capacity_provenance=capacity_prov,
                route_provenance=route_prov,
                is_eligible_for_reservation=not is_locked,
                capacity_status=capacity_status,
                is_cross_region=is_cross_region,
                dws_policy_version="v2.0-composite",
                dws_weights=dws_weights,
                formula_explanation=formula_explanation,
                origin_type=fktp.origin_type,
                simulation_mode=is_regional_simulation
            )
        else:
            # National directory catalog facility (without live SIMRS telemetry) or unroutable facility
            is_bpjs = (cand.bpjs_contract_status == "VERIFIED")
            if not is_route_available:
                safeguard_category = "RUTE_TIDAK_TERSEDIA"
                safeguard_reason = (
                    "Rute darat tidak tersedia (lintas pulau atau jarak >250 km). "
                    "Faskes berada di luar radius operasional rujukan darat faskes asal."
                )
                scenario_scope_label = "Pembanding Katalog (Di Luar Jangkauan)"
                capacity_prov = "Katalog Statis (Di luar jangkauan operasional faskes perujuk)"
                formula_explanation = "Skor DWS tidak dihitung: Fasilitas berada di luar radius operasional rujukan darat faskes perujuk (>250 km atau lintas pulau)."
            elif not is_bpjs:
                safeguard_category = "BUKAN_MITRA_BPJS"
                safeguard_reason = cand.ineligibility_reason or "Bukan mitra BPJS Kesehatan aktif (Rujukan JKN tidak berlaku)."
                scenario_scope_label = "Katalog Terdaftar"
                capacity_prov = "Katalog Statis (Data kapasitas lokal belum terhubung)"
                formula_explanation = "Skor DWS tidak dihitung: Faskes bukan mitra aktif BPJS Kesehatan."
            else:
                safeguard_category = "KATALOG_NON_RESERVASI"
                safeguard_reason = cand.ineligibility_reason or "Katalog Nasional: Data kapasitas lokal belum terhubung ke prototipe untuk reservasi online."
                scenario_scope_label = "Katalog Terdaftar"
                capacity_prov = "Katalog Statis (Data kapasitas lokal belum terhubung)"
                formula_explanation = "Skor DWS tidak dihitung: Faskes berstatus katalog statis tanpa data kapasitas simulasi lokal."

            bpjs_label = "Katalog Faskes Terdaftar BPJS (Perlu Verifikasi PKS)" if is_bpjs else ("Status Kemitraan BPJS Belum Terdaftar" if cand.bpjs_contract_status == "NOT_VERIFIED" else "Status Kemitraan Belum Diverifikasi")
            eligibility_notes = [
                f"Fasilitas Katalog Nasional ({cand.type})",
                f"Titik asal rute: {fktp.name}",
                f"Metode rute: {route_info.routing_engine}",
                f"Status BPJS: {bpjs_label}",
                "Kapasitas: Data kapasitas lokal belum terhubung ke prototipe (Katalog Statis)"
            ]
            if route_info.traffic_status == "LINTAS_PULAU_TIDAK_TERSEDIA":
                eligibility_notes.append("Rute Darat: Lintas pulau (tidak tersedia rute darat)")
            elif route_info.traffic_status == "JARAK_MELEBIHI_BATAS":
                eligibility_notes.append("Rute Darat: Jarak melebihi batas estimasi darat (>250 km)")
            if is_cross_region:
                eligibility_notes.append(f"Rujukan Antar-Wilayah: Dari {fktp.regency_city} ke {cand.regency_city}")

            if cand.data_source and "RS_ONLINE" in cand.data_source.upper():
                profile_prov = "RS Online Kemenkes (Feed Publik)"
            elif cand.data_source:
                profile_prov = cand.data_source
            else:
                profile_prov = "Katalog Direktori Nasional"

            if route_info.routing_engine == "ROUTE_UNAVAILABLE":
                route_prov = "Rute Darat Tidak Tersedia (Lintas Pulau / Jarak > 250 km)"
            elif route_info.routing_engine == "HEURISTIK_GARIS_LURUS":
                route_prov = "Estimasi demo berbasis garis lurus / heuristik (Faktor Belokan 1.35x @ 25 km/jam; Bukan Navigasi Jalan Riil)"
            elif route_info.routing_engine == "GOOGLE_ROUTES_V2":
                route_prov = "Google Routes API (Navigasi Jaringan Jalan Riil)"
            elif route_info.routing_engine == "GOOGLE_DISTANCE_MATRIX":
                route_prov = "Google Distance Matrix (Navigasi Jaringan Jalan Riil)"
            else:
                route_prov = "Estimasi demo berbasis garis lurus / heuristik (Faktor Belokan 1.35x @ 25 km/jam; Bukan Navigasi Jalan Riil)"

            breakdown = ScoreBreakdown(
                distance_km=route_info.road_distance_km,
                straight_line_km=route_info.straight_line_km,
                road_distance_km=route_info.road_distance_km,
                duration_minutes=route_info.duration_minutes,
                baseline_duration_minutes=route_info.baseline_duration_minutes,
                traffic_delay_minutes=route_info.traffic_delay_minutes,
                calculated_at=route_info.calculated_at,
                cache_age_seconds=route_info.cache_age_seconds,
                traffic_status=route_info.traffic_status,
                traffic_condition=route_info.traffic_status,
                routing_engine=route_info.routing_engine,
                data_provenance=data_provenance,
                route_data_provenance=route_info.data_provenance if route_info.routing_engine != "ROUTE_UNAVAILABLE" else "ROUTE_UNAVAILABLE",
                encoded_polyline=route_info.encoded_polyline,
                speed_reading_intervals=route_info.speed_reading_intervals,
                traffic_segment_summary=route_info.traffic_segment_summary,
                last_data_sync=cand.updated_at,
                eligibility_notes=eligibility_notes,
                quota_remaining=None,
                bor=None,
                score_distance=None,
                score_quota=None,
                score_bor=None,
                total_dws_score=None,
                is_locked_by_safeguard=True,
                safeguard_reason=safeguard_reason,
                safeguard_category=safeguard_category,
                scenario_scope_label=scenario_scope_label,
                scenario_origin_name=scenario_origin_name,
                profile_provenance=profile_prov,
                capacity_provenance=capacity_prov,
                route_provenance=route_prov,
                is_eligible_for_reservation=False,
                capacity_status="UNAVAILABLE",
                is_cross_region=is_cross_region,
                dws_policy_version="v2.0-composite",
                dws_weights=None,
                formula_explanation=formula_explanation,
                origin_type=fktp.origin_type,
                simulation_mode=False
            )

        # Query SIRANAP provider for inpatient bed telemetry
        siranap_dict = None
        try:
            siranap_snap = await siranap_provider.get_hospital_beds(cand.code, hospital_meta=cand)
            if siranap_snap:
                cand.kode_rs = siranap_snap.kode_rs
                siranap_dict = siranap_snap.model_dump()
                cand.siranap_summary = siranap_dict
                if ref_type == "RAWAT_INAP":
                    if siranap_snap.is_simulation:
                        breakdown.eligibility_notes.append(
                            f"Simulasi kapasitas rawat inap PETA-JKN (SIRANAP): {siranap_snap.available_beds} tempat tidur kosong (simulasi). Wajib konfirmasi RS."
                        )
                    else:
                        breakdown.eligibility_notes.append(
                            f"SIRANAP: {siranap_snap.available_beds} tempat tidur kosong dilaporkan. Wajib konfirmasi RS."
                        )
        except Exception as e:
            logger.warning(f"Error querying SIRANAP for candidate {cand.code}: {e}")

        rec = HospitalRecommendation(
            hospital=cand,
            service=matched_service,
            breakdown=breakdown,
            rank=0,
            recommendation_label="ANALISIS...",
            siranap_summary=siranap_dict
        )
        recommendations.append(rec)

    # Sort candidates transparently:
    # GAWAT_DARURAT mode:
    # Unlocked simulation candidates ranked primarily by traffic ETA (shortest first),
    # secondary tie-breaker by lowest BOR.
    # Non-emergency mode:
    # Tier 0: Simulation eligible (unlocked, with valid route) -> Highest DWS score first, then shortest duration
    # Tier 1: Simulation locked by safeguard (with valid route) -> Highest DWS score first, then shortest duration
    # Tier 2: National BPJS Verified (with valid route) -> Shortest duration first
    # Tier 3: National Non-BPJS (with valid route) -> Shortest duration first
    # Tier 4: Route unavailable (cross-island or >250 km) -> Shortest straight-line distance first
    def sort_key(item: HospitalRecommendation):
        is_sim = (
            item.breakdown.bor is not None and
            item.breakdown.total_dws_score is not None
        )
        is_locked = item.breakdown.is_locked_by_safeguard
        is_bpjs = (item.hospital.bpjs_contract_status == "VERIFIED")
        has_route = item.breakdown.duration_minutes is not None and item.breakdown.routing_engine != "ROUTE_UNAVAILABLE"

        if not has_route:
            tier = 4
            primary = 999999.0
            secondary = item.breakdown.straight_line_km or 999999.0
            return (tier, primary, secondary)

        dur = item.breakdown.duration_minutes if item.breakdown.duration_minutes is not None else 999999.0

        if ref_type == "GAWAT_DARURAT":
            if is_sim and not is_locked:
                tier = 0
                primary = dur
                secondary = -(item.breakdown.score_bor or 0.0)
            elif is_sim and is_locked:
                tier = 1
                primary = dur
                secondary = -(item.breakdown.score_bor or 0.0)
            elif is_bpjs:
                tier = 2
                primary = dur
                secondary = 0.0
            else:
                tier = 3
                primary = dur
                secondary = 0.0
            return (tier, primary, secondary)

        if is_sim and not is_locked:
            tier = 0
            primary = -(item.breakdown.total_dws_score or 0.0)
        elif is_sim and is_locked:
            tier = 1
            primary = -(item.breakdown.total_dws_score or 0.0)
        elif is_bpjs:
            tier = 2
            primary = 0.0
        else:
            tier = 3
            primary = 0.0

        return (tier, primary, dur)

    recommendations.sort(key=sort_key)

    # Assign ranks and descriptive recommendation labels
    current_rank = 1
    for item in recommendations:
        is_sim = (
            item.breakdown.bor is not None and
            item.breakdown.total_dws_score is not None
        )
        is_locked = item.breakdown.is_locked_by_safeguard
        is_bpjs = (item.hospital.bpjs_contract_status == "VERIFIED")
        has_route = item.breakdown.duration_minutes is not None and item.breakdown.routing_engine != "ROUTE_UNAVAILABLE"

        if not has_route:
            item.rank = 0
            item.recommendation_label = "RUTE TIDAK TERSEDIA"
        elif is_sim:
            item.rank = current_rank
            current_rank += 1
            if is_locked:
                if item.breakdown.safeguard_category == "OVERCAPACITY_BOR":
                    item.recommendation_label = "TERKUNCI / BOR TINGGI"
                elif item.breakdown.safeguard_category == "KUOTA_HABIS":
                    item.recommendation_label = "TERKUNCI / KUOTA HABIS"
                elif item.breakdown.safeguard_category == "RUTE_TIDAK_TERSEDIA":
                    item.recommendation_label = "RUTE TIDAK TERSEDIA"
                else:
                    item.recommendation_label = "TERKUNCI SAFEGUARD"
            elif ref_type == "GAWAT_DARURAT":
                if item.rank == 1:
                    item.recommendation_label = "AKSES DARURAT TERCEPAT"
                else:
                    item.recommendation_label = "ALTERNATIF DARURAT (ETA LALU LINTAS)"
            elif item.rank == 1:
                item.recommendation_label = "REKOMENDASI UTAMA"
            else:
                item.recommendation_label = "ALTERNATIF OPTIMAL"
        else:
            item.rank = 0
            if is_bpjs:
                item.recommendation_label = "PEMBANDING KATALOG DIREKTORI (PKS TERDAFTAR)"
            else:
                item.recommendation_label = "PEMBANDING KATALOG DIREKTORI (BUKAN MITRA)"

    # Limit to max_candidates if requested
    if request.max_candidates and len(recommendations) > request.max_candidates:
        recommendations = recommendations[:request.max_candidates]

    return recommendations
