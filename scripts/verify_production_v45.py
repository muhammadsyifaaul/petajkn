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
    print("  PRODUCTION VERIFICATION - PETA-JKN RELEASE V45")
    print("  (Road Geometry Polyline & Traffic Visualization)")
    print("==================================================")

    # 1. Frontend Web & Bundle
    print("\n[VERIFICATION 1] Checking Live Frontend Delivery & Bundle...")
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode("utf-8")
        assert resp.status == 200, f"Frontend status {resp.status}"
        assert "index-CW-mnRd2.js" in html, "Bundle index-CW-mnRd2.js not found in live index.html!"
        assert "index-DNLSDVYK.css" in html, "CSS index-DNLSDVYK.css not found in live index.html!"
        print("  [PASS] Live index.html correctly serves Release V45 assets (index-CW-mnRd2.js, index-DNLSDVYK.css)")

    # 2. Inspect Live Bundle for New Features & Prohibited Terms
    print("\n[VERIFICATION 2] Verifying V45 Features & Clean Code on Production Bundle...")
    bundle_url = f"{BASE_URL}/assets/index-CW-mnRd2.js"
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
        "Trafik Belum Tersedia",
        "Simulasi Jarak",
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

    # 3b. Google Maps Health Diagnostic
    gmaps = health.get("google_maps", {})
    strat = gmaps.get("backend_routing_strategy", {})
    print(f"  [PASS] Google Maps Strategy: {strat.get('primary')} | Key Configured: {gmaps.get('routes_api_server_key_configured')}")
    assert "TRAFFIC_ON_POLYLINE" in strat.get("primary", ""), "TRAFFIC_ON_POLYLINE not in primary strategy!"
    assert "routes.polyline.encodedPolyline" in strat.get("field_mask", ""), "Polyline missing in field_mask!"

    # 4. Emergency Ambulance Referral with Traffic ETA and Polyline
    print("\n[VERIFICATION 4] Verifying Emergency Ambulance Referral (LOKASI_AMBULANS + Traffic ETA + Polyline)...")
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
        assert len(recs) > 0, "No recommendations returned!"
        print(f"  [PASS] Received {len(recs)} candidates for LOKASI_AMBULANS emergency referral")
        
        # Check ETA ranking ascending
        unlocked = [r for r in recs if not r["breakdown"]["is_locked_by_safeguard"] and r["breakdown"]["duration_minutes"] is not None]
        durations = [r["breakdown"]["duration_minutes"] for r in unlocked]
        assert durations == sorted(durations), f"Durations not ascending: {durations}"
        print(f"  [PASS] ETA ranking sorted ascending: {durations[:5]}")
        
        first = unlocked[0]
        assert first["recommendation_label"] == "AKSES DARURAT TERCEPAT"
        print(f"  [PASS] Top candidate labeled: '{first['recommendation_label']}' ({first['hospital']['name']})")
        assert "Wajib konfirmasi telepon IGD RS" in first["breakdown"]["formula_explanation"]
        print("  [PASS] Mandatory emergency clinical triage explanation present")

        # Verify polyline & segment breakdown fields
        bd = first["breakdown"]
        assert "encoded_polyline" in bd
        assert "speed_reading_intervals" in bd
        assert "traffic_segment_summary" in bd
        assert "traffic_condition" in bd
        print(f"  [PASS] V45 Polyline Fields Present (polyline: {bool(bd.get('encoded_polyline'))}, traffic_condition: {bd.get('traffic_condition')}, provenance: {bd.get('route_data_provenance')})")

        # Verify no false "Lancar"
        if bd.get("route_data_provenance") == "HEURISTIC_ESTIMATE":
            assert bd.get("traffic_condition") != "LANCAR", "False 'LANCAR' detected on heuristic fallback!"
            print("  [PASS] Verified heuristic route correctly marks traffic as non-Lancar")

    print("\n==================================================")
    print("  [ALL VERIFICATION CHECKS PASSED FOR RELEASE V45]")
    print("==================================================")

if __name__ == "__main__":
    main()
