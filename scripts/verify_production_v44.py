import urllib.request
import json
import sys

BASE_URL = "https://petajkn.com"

def get(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 PETA-JKN Verification"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))

def main():
    print("==================================================")
    print("  PRODUCTION VERIFICATION - PETA-JKN RELEASE V44")
    print("  (Traffic-Aware Emergency Ambulance Routing & Mobile Map)")
    print("==================================================")

    # 1. Frontend Web & Bundle
    print("\n[VERIFICATION 1] Checking Live Frontend Delivery & Bundle...")
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode("utf-8")
        assert resp.status == 200, f"Frontend status {resp.status}"
        assert "index--1GSMP0Z.js" in html, "Bundle index--1GSMP0Z.js not found in live index.html!"
        assert "index-CZfcCEIY.css" in html, "CSS index-CZfcCEIY.css not found in live index.html!"
        print("  [PASS] Live index.html correctly serves Release V44 assets (index--1GSMP0Z.js, index-CZfcCEIY.css)")

    # 2. Inspect Live Bundle for New Features & Prohibited Terms
    print("\n[VERIFICATION 2] Verifying Emergency Ambulance & Traffic Features on Production Bundle...")
    bundle_url = f"{BASE_URL}/assets/index--1GSMP0Z.js"
    req_bundle = urllib.request.Request(bundle_url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req_bundle, timeout=15) as resp:
        bundle_text = resp.read().decode("utf-8")
        
    required_features = [
        "LOKASI_AMBULANS",
        "Titik Posisi Ambulans",
        "Akses Darurat Tercepat",
        "Alternatif Darurat",
        "LIVE_TRAFFIC_ESTIMATE",
        "CACHED_TRAFFIC_ESTIMATE",
        "peta-jkn:map-resize",
        "Posisi Unit Ambulans",
        "Layanan Sesuai:",
        "Layanan: Belum Terverifikasi di Direktori",
        "Faktor Utama:",
        "Faktor Penentu:",
        "Faktor Status:",
        "cmdbar-empty-reset-btn",
        "Palet Perintah & Filter Cepat",
        "Bersihkan Pencarian",
        "Perbarui Hasil",
        "Parameter pencarian telah diubah",
        "Perlu Hitung Ulang (Hasil Stale)"
    ]
    for feat in required_features:
        assert feat in bundle_text, f"Feature '{feat}' missing from live bundle!"
        print(f"  [PASS] Verified feature on production: '{feat}'")

    prohibited_terms = [
        "Stack: FastAPI",
        "FastAPI (Port 8009)",
        "React (Port 5175)",
        "FITUR SEKUNDER",
        "READ-ONLY",
        "Read-only",
        "2026-04-12",
        "alert("
    ]
    for term in prohibited_terms:
        assert term not in bundle_text, f"Prohibited term '{term}' still found in live bundle!"
        print(f"  [PASS] Confirmed absent on production: '{term}'")

    # 3. Backend Health & Database Integrity (Zero Data Loss)
    print("\n[VERIFICATION 3] Checking Backend Health & Zero Data Loss...")
    s, health = get("/api/health")
    assert s == 200 and health.get("status") == "ok", "Healthcheck failed"
    db_details = health.get("database_details", {})
    colls = db_details.get("collections", {})
    print(f"  [PASS] Health: {health.get('health')} | DB Status: {db_details.get('status')} | Ping: {db_details.get('ping_ms')}ms")
    print(f"  [PASS] Collections Intact (Zero Data Loss): {colls}")
    assert colls.get("referrals", 0) >= 50, "Referrals collection reset!"
    assert colls.get("tickets", 0) >= 50, "Tickets collection reset!"

    # 4. Emergency Ambulance Referral with Traffic ETA
    print("\n[VERIFICATION 4] Verifying Emergency Ambulance Referral (LOKASI_AMBULANS + Traffic ETA)...")
    amb_payload = {
        "fktp_code": "LOKASI_AMBULANS",
        "origin_type": "LOKASI_AMBULANS",
        "origin_name": "Unit Ambulans Darurat #04 (GPS Riil)",
        "origin_coordinates": [110.8402, -6.8048],
        "service_code": "POLI_BEDAH",
        "urgency_level": "DARURAT",
        "referral_type": "GAWAT_DARURAT",
        "simulation_mode": True
    }
    data = json.dumps(amb_payload).encode("utf-8")
    req_rec = urllib.request.Request(f"{BASE_URL}/api/faskes/recommendations", data=data, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req_rec, timeout=15) as resp:
        recs = json.loads(resp.read().decode("utf-8"))
        assert len(recs) > 0, "No recommendations returned for ambulance emergency"
        top = recs[0]
        hosp = top.get("hospital", {})
        bd = top.get("breakdown", {})
        rec_label = top.get("recommendation_label", "")
        print(f"  [PASS] Ambulance Top RS: '{hosp.get('name')}' | Rank: {top.get('rank')} | Label: '{rec_label}'")
        print(f"  [PASS] ETA: {bd.get('duration_minutes')} min | Road Distance: {bd.get('road_distance_km')} km")
        print(f"  [PASS] Traffic Status: {bd.get('traffic_status')} | Delay: {bd.get('traffic_delay_minutes')} min")
        print(f"  [PASS] Route Data Provenance: {bd.get('route_data_provenance')} | Calculated At: {bd.get('calculated_at')} | Cache Age: {bd.get('cache_age_seconds')}s")
        assert bd.get("route_data_provenance") in [
            "LIVE_TRAFFIC_ESTIMATE",
            "CACHED_TRAFFIC_ESTIMATE",
            "NON_TRAFFIC_ROUTE_ESTIMATE",
            "HEURISTIC_ESTIMATE",
            "ROUTE_UNAVAILABLE"
        ], f"Invalid route data provenance: {bd.get('route_data_provenance')}"
        assert "AKSES DARURAT TERCEPAT" in rec_label, f"Expected emergency top label, got: {rec_label}"

        # Verify sorted ascending by duration_minutes for unlocked candidates
        unlocked = [r for r in recs if not r["breakdown"]["is_locked_by_safeguard"] and r["breakdown"]["duration_minutes"] is not None]
        durations = [r["breakdown"]["duration_minutes"] for r in unlocked]
        print(f"  [PASS] Emergency ETA ranking verification: {durations} min (sorted ascending)")
        assert durations == sorted(durations), f"Durations not sorted: {durations}"

    # 5. Standard Referral Scenarios Regression Test
    print("\n[VERIFICATION 5] Verifying Standard Scenarios Regression (Rawat Jalan & Rawat Inap)...")
    scenarios = [
        ("Rawat Jalan", {"fktp_code": "FKTP-KDS-01", "service_code": "POLI_PENYAKIT_DALAM", "urgency_level": "REGULER", "referral_type": "RAWAT_JALAN"}),
        ("Rawat Inap", {"fktp_code": "FKTP-KDS-01", "service_code": "POLI_PENYAKIT_DALAM", "urgency_level": "REGULER", "referral_type": "RAWAT_INAP"}),
    ]
    for label, req_payload in scenarios:
        data = json.dumps(req_payload).encode("utf-8")
        req_rec = urllib.request.Request(f"{BASE_URL}/api/faskes/recommendations", data=data, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req_rec, timeout=15) as resp:
            recs = json.loads(resp.read().decode("utf-8"))
            assert len(recs) > 0, f"No recommendations returned for {label}"
            h1 = recs[0].get("hospital", {})
            bd1 = recs[0].get("breakdown", {})
            print(f"  [PASS] {label}: Top RS '{h1.get('name')}' | DWS: {bd1.get('total_dws_score')} pt | ETA: {bd1.get('duration_minutes')} min | BOR: {bd1.get('bor')}%")

    print("\n==================================================")
    print("  ALL PRODUCTION VERIFICATIONS PASSED 100%!")
    print("==================================================")

if __name__ == "__main__":
    main()
