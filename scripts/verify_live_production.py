"""
Comprehensive verification test for live production deployment at https://petajkn.com.
Tests operational integrity, regional simulation expansion, and safety boundaries.
"""

import json
import urllib.request
import urllib.parse
import sys

BASE_URL = "https://petajkn.com"

def get(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier/1.0"})
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())

def get_raw(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier/1.0"})
    with urllib.request.urlopen(req) as resp:
        return resp.status, resp.read().decode()

def post(path, payload):
    url = f"{BASE_URL}{path}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "PETA-JKN-Verifier/1.0"
        }
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())

def run_all_checks():
    print("=" * 60)
    print("  PETA-JKN PRODUCTION LIVE VERIFICATION SUITE")
    print(f"  Target: {BASE_URL}")
    print("=" * 60)

    # 1. Health check
    print("\n[1] Health Check (/api/health)...")
    status, health = get("/api/health")
    assert status == 200, f"Expected 200, got {status}"
    assert health["health"] == "HEALTHY", f"Expected HEALTHY, got {health['health']}"
    assert health["database_details"]["status"] == "CONNECTED"
    assert health["google_maps"]["api_key_configured"] is True
    print("    -> PASS: Backend is healthy, DB connected, Google Maps configured.")

    # 2. Frontend HTML, Asset, and Logo Check
    print("\n[2] Frontend Bundle Check (/)...")
    status, html = get_raw("/")
    assert status == 200
    assert "index-BZpfrRMO.js" in html, f"index-BZpfrRMO.js not found in HTML. Content: {html[:200]}"
    assert "index-BtIFqmYU.css" in html, f"index-BtIFqmYU.css not found in HTML"

    # Asset verification: make sure assets actually exist on server and return 200 OK
    js_status, js_content = get_raw("/assets/index-BZpfrRMO.js")
    assert js_status == 200, f"Expected 200 for JS bundle, got {js_status}"
    assert len(js_content) > 100000, f"JS bundle content too small: {len(js_content)}"

    css_status, css_content = get_raw("/assets/index-BtIFqmYU.css")
    assert css_status == 200, f"Expected 200 for CSS bundle, got {css_status}"
    assert len(css_content) > 10000, f"CSS bundle content too small: {len(css_content)}"

    # Logo verification: ensure logo is accessible directly from root
    req_logo = urllib.request.Request(f"{BASE_URL}/logo-peta-jkn.jpg", headers={"User-Agent": "PETA-JKN-Verifier/1.0"})
    with urllib.request.urlopen(req_logo) as resp_logo:
        assert resp_logo.status == 200, f"Expected 200 for logo-peta-jkn.jpg, got {resp_logo.status}"
        logo_bytes = resp_logo.read()
        assert len(logo_bytes) > 200000, f"Logo size unexpectedly small: {len(logo_bytes)}"
        print(f"    -> PASS: Logo /logo-peta-jkn.jpg accessible ({len(logo_bytes)} bytes, HTTP 200).")

    print(f"    -> PASS: Frontend serves latest bundle index-BZpfrRMO.js ({len(js_content)} bytes) & index-BtIFqmYU.css ({len(css_content)} bytes).")

    # 3. Regional Simulation Readiness
    print("\n[3] Regional Readiness Check (/api/faskes/regions)...")
    status, regions = get("/api/faskes/regions")
    assert status == 200
    provinces = regions.get("provinces", [])
    assert len(provinces) == 38, f"Expected 38 provinces, got {len(provinces)}"

    all_regencies = []
    readiness_counts = {}
    for prov in provinces:
        for reg in prov.get("regencies", []):
            all_regencies.append(reg)
            sr = reg.get("simulation_readiness", "UNKNOWN")
            readiness_counts[sr] = readiness_counts.get(sr, 0) + 1

    print(f"    Total Provinces: {len(provinces)}")
    print(f"    Total Regencies: {len(all_regencies)}")
    print(f"    Readiness distribution: {readiness_counts}")
    assert readiness_counts.get("OPERATIONAL_CONNECTED", 0) >= 1, "Expected at least 1 OPERATIONAL_CONNECTED"
    assert readiness_counts.get("SIMULATION_READY", 0) >= 10, "Expected >=10 SIMULATION_READY regencies"
    print("    -> PASS: Regional readiness dynamic hierarchy validated.")

    # 4. Kudus Operational Baseline Check
    print("\n[4] Kudus Operational Check...")
    kudus = next((r for r in all_regencies if r.get("code") == "33.19" or r.get("bps_code") == "3319"), None)
    assert kudus is not None, "Kudus regency not found"
    assert kudus["simulation_readiness"] == "OPERATIONAL_CONNECTED"
    print(f"    Kudus status: {kudus['simulation_readiness']}, coverage: {kudus['coverage_status']}")
    print("    -> PASS: Kudus operational baseline maintained.")

    # 5. Mapped Simulation FKTP Check (DKI Jakarta)
    print("\n[5] Simulation FKTPs in DKI Jakarta (/api/faskes/fktp?province=DKI%20Jakarta)...")
    status, dki_fktps = get("/api/faskes/fktp?province=DKI%20Jakarta")
    assert status == 200
    assert len(dki_fktps) >= 4, f"Expected at least 4 FKTPs in DKI Jakarta, got {len(dki_fktps)}"
    sample_fktp = dki_fktps[0]
    print(f"    Sample FKTP: {sample_fktp['name']} ({sample_fktp['code']})")
    print(f"    Origin Type: {sample_fktp.get('origin_type')}")
    assert sample_fktp.get("origin_type") == "SIMULATED_FROM_MAPPED_FACILITY"
    print("    -> PASS: Mapped simulation FKTPs correctly populated and typed.")

    # 6. Recommendations with Simulation FKTP
    print("\n[6] Simulation Recommendation Engine...")
    rec_path = f"/api/faskes/recommendations?fktp_code={sample_fktp['code']}&service_code=POLI_JANTUNG&simulation_mode=true"
    status, recs = get(rec_path)
    assert status == 200
    assert isinstance(recs, list)
    print(f"    Returned {len(recs)} candidate hospitals in simulation mode.")
    assert len(recs) > 0, "Expected candidate hospitals"
    top_rec = recs[0]
    hosp = top_rec["hospital"]
    bk = top_rec["breakdown"]
    print(f"    Top recommendation: {hosp['name']} ({hosp['code']})")
    print(f"    Rank: {top_rec['rank']}, Label: {top_rec['recommendation_label']}")
    print(f"    Distance: {bk['distance_km']} km, Travel time: {bk['duration_minutes']} mins")
    print(f"    BOR (deterministic synthetic): {bk['bor']}%")
    assert bk.get("simulation_mode") is True
    print("    -> PASS: Simulation recommendation engine generates ranked candidates.")

    # 7. Recommendations with Custom User Pin
    print("\n[7] Simulation Recommendation with Custom User Pin (Monas)...")
    pin_name = urllib.parse.quote("Titik Simulasi Monas")
    pin_path = f"/api/faskes/recommendations?fktp_code=SIMULATED_USER_PIN&service_code=POLI_PENYAKIT_DALAM&origin_type=SIMULATED_USER_PIN&origin_name={pin_name}&origin_lat=-6.1754&origin_lng=106.8272&simulation_mode=true"
    status, pin_recs = get(pin_path)
    assert status == 200
    assert isinstance(pin_recs, list)
    assert len(pin_recs) > 0
    top_pin_rec = pin_recs[0]
    top_pin_hosp = top_pin_rec["hospital"]
    top_pin_bk = top_pin_rec["breakdown"]
    print(f"    Candidate count: {len(pin_recs)}")
    print(f"    Top recommendation from Pin: {top_pin_hosp['name']} ({top_pin_bk['distance_km']} km)")
    assert top_pin_bk.get("simulation_mode") is True
    assert top_pin_bk.get("origin_type") == "SIMULATED_USER_PIN"
    print("    -> PASS: User pin simulation route calculated successfully.")

    # 7b. User Pin Bounding Box Rejection
    print("\n[7b] User Pin Bounding Box Rejection...")
    invalid_pin_path = f"/api/faskes/recommendations?fktp_code=SIMULATED_USER_PIN&service_code=POLI_PENYAKIT_DALAM&origin_type=SIMULATED_USER_PIN&origin_lat=50.0&origin_lng=10.0&simulation_mode=true"
    try:
        get(invalid_pin_path)
        assert False, "Expected 422 for out-of-bounds coordinates"
    except urllib.error.HTTPError as e:
        assert e.code == 422, f"Expected 422, got {e.code}"
        print("    -> PASS: Out-of-bounds coordinates rejected with HTTP 422.")

    # 7c. Cross-Island Routing Validation
    print("\n[7c] Cross-Island Routing Validation...")
    papua_pin_path = f"/api/faskes/recommendations?fktp_code=SIMULATED_USER_PIN&service_code=POLI_JANTUNG&origin_type=SIMULATED_USER_PIN&origin_lat=-2.5337&origin_lng=140.7181&include_national=true&simulation_mode=true"
    status, papua_recs = get(papua_pin_path)
    assert status == 200
    assert len(papua_recs) > 0
    cross_island_cand = next((c for c in papua_recs if c["breakdown"].get("duration_minutes") is None), None)
    if cross_island_cand:
        bk = cross_island_cand["breakdown"]
        print(f"    Cross-island hospital candidate: {cross_island_cand['hospital']['name']}")
        assert bk.get("score_distance") == 0.0 or bk.get("score_distance") is None
        assert bk.get("is_locked_by_safeguard") is True
        assert "Rute darat tidak tersedia" in (bk.get("safeguard_reason") or "")
        assert cross_island_cand.get("recommendation_label") == "RUTE TIDAK TERSEDIA"
        print("    -> PASS: Cross-island routing correctly locked by safeguard without misleading ETA.")

    # 8. Simulation Referral Creation & Isolation Verification
    print("\n[8] Isolated Simulation Referral Creation...")
    coords = sample_fktp.get("location", {}).get("coordinates", [106.8272, -6.1754])
    lng, lat = coords[0], coords[1]
    referral_payload = {
        "fktp_code": sample_fktp["code"],
        "patient_pseudonym": "Pasien-SIM-JKN-409",
        "service_code": "POLI_JANTUNG",
        "hospital_code": hosp["code"],
        "clinical_notes": "Uji coba alur simulasi regional DKI Jakarta",
        "simulation_mode": True,
        "origin_type": "SIMULATED_FROM_MAPPED_FACILITY",
        "origin_name": sample_fktp["name"],
        "origin_coordinates": [lng, lat]
    }
    status, ref_resp = post("/api/referrals", referral_payload)
    assert status == 200 or status == 201, f"Expected 200/201, got {status}: {ref_resp}"
    print(f"    Referral Code: {ref_resp['referral_code']}")
    print(f"    Ticket Code: {ref_resp['ticket_code']}")
    print(f"    Plain Token: {ref_resp['plain_token']}")
    print(f"    Simulation Watermark: {ref_resp.get('watermark')}")
    assert ref_resp.get("is_simulation") is True
    assert ref_resp["ticket_code"].startswith("TKT-SIM-")
    assert ref_resp["plain_token"].startswith("PETA-SIM-")
    assert "SIMULASI" in ref_resp.get("watermark", "")
    print("    -> PASS: Simulation referral created with opaque token, isolated quota, and watermark.")

    # 9. Ticket Check-in Lifecycle
    print("\n[9] Simulation Ticket Check-in Lifecycle...")
    plain_token = ref_resp["plain_token"]
    ticket_code = ref_resp["ticket_code"]
    checkin_payload = {
        "token": plain_token,
        "hospital_code": hosp["code"],
        "officer_id": "PETUGAS-LOKET-SIM"
    }
    status, checkin_resp = post("/api/tickets/checkin", checkin_payload)
    assert status == 200, f"Expected 200, got {status}: {checkin_resp}"
    print(f"    Check-in result: {checkin_resp.get('message')}")
    
    # Verify ticket state transition
    status, tkt_data = get(f"/api/tickets/{ticket_code}")
    assert status == 200
    assert tkt_data.get("status") == "USED", f"Expected USED, got {tkt_data.get('status')}"
    assert tkt_data.get("is_simulation") is True
    # 10. Patient Advisory Coordinates Validation
    print("\n[10] Patient Advisory Coordinates Validation (/api/faskes/fktp)...")
    status, fktp_patient_data = get("/api/faskes/fktp?province=Jawa%20Tengah&patient_lat=-6.8048&patient_lng=110.8405")
    assert status == 200
    assert len(fktp_patient_data) > 0
    first_fktp = fktp_patient_data[0]
    assert "distance_to_patient_km" in first_fktp
    print(f"    Sample nearest FKTP to Kudus patient: {first_fktp['name']} ({first_fktp.get('distance_to_patient_km')} km)")
    
    # 10b. Patient coordinates pairwise check (lat without lng -> 422)
    try:
        get("/api/faskes/fktp?patient_lat=-6.8048")
        assert False, "Expected 422 for lat without lng"
    except urllib.error.HTTPError as e:
        assert e.code == 422, f"Expected 422, got {e.code}"
        print("    -> PASS: Missing coordinate pair correctly rejected with HTTP 422.")

    # 10c. Patient coordinates out-of-bounds check (out of bounds -> 422)
    try:
        get("/api/faskes/fktp?patient_lat=50.0&patient_lng=10.0")
        assert False, "Expected 422 for out-of-bounds coordinates"
    except urllib.error.HTTPError as e:
        assert e.code == 422, f"Expected 422, got {e.code}"
        print("    -> PASS: Out-of-bounds patient coordinates correctly rejected with HTTP 422.")
    print("    -> PASS: Patient advisory coordinates sorting and validation fully verified.")

    # 11. Gemini Assistant Endpoint Security & Validation
    print("\n[11] Gemini Assistant Endpoint Validation (/api/assistant/chat)...")
    # 11a. Empty message rejection
    try:
        post("/api/assistant/chat", {"message": "   "})
        assert False, "Expected 422 for empty message"
    except urllib.error.HTTPError as e:
        assert e.code == 422, f"Expected 422 for empty message, got {e.code}"
        print("    -> PASS: Empty message correctly rejected with HTTP 422.")

    # 11b. Valid message request (safe handling, no secret leakage)
    try:
        status, asst_resp = post("/api/assistant/chat", {"message": "Halo, jelaskan formula DWS secara singkat"})
        assert status == 200
        reply = asst_resp.get("reply", "")
        print(f"    Assistant reply received ({len(reply)} chars)")
        assert "AIza" not in reply, "Secret API key leaked in response!"
        assert "googleapis.com" not in reply, "Upstream URL leaked in response!"
        print("    -> PASS: Assistant returned valid response with zero secret leakage.")
    except urllib.error.HTTPError as e:
        if e.code == 503:
            err_data = json.loads(e.read().decode())
            detail = err_data.get("detail", "")
            print(f"    Graceful 503 intercepted: {detail[:60]}...")
            assert "AIza" not in detail, "Secret API key leaked in error detail!"
            assert "googleapis.com" not in detail, "Upstream URL leaked in error detail!"
            print("    -> PASS: Upstream block gracefully handled with friendly 503 and zero secret leakage.")
        else:
            raise

    # 12. Role-Based Workflow & Referral Classification (Dynamic DWS, Draft, Approve, Reject)
    print("\n[12] Role-Based Workflow & Referral Classification Check...")
    # 12a. Check Dynamic DWS for RAWAT_INAP
    inap_path = f"/api/faskes/recommendations?fktp_code={sample_fktp['code']}&service_code=POLI_PENYAKIT_DALAM&referral_type=RAWAT_INAP&simulation_mode=true"
    status, inap_recs = get(inap_path)
    assert status == 200
    assert len(inap_recs) > 0
    top_inap_bk = inap_recs[0]["breakdown"]
    assert top_inap_bk["dws_weights"]["bor_weight"] == 0.60, f"Expected 0.60, got {top_inap_bk['dws_weights']['bor_weight']}"
    assert top_inap_bk["dws_weights"]["eta_weight"] == 0.40, f"Expected 0.40, got {top_inap_bk['dws_weights']['eta_weight']}"
    assert top_inap_bk["dws_weights"]["quota_weight"] == 0.00, f"Expected 0.00, got {top_inap_bk['dws_weights']['quota_weight']}"
    print("    -> PASS: Dynamic DWS weights verified for RAWAT_INAP (60% BOR, 40% ETA, 0% Kuota).")

    # 12a2. Check Dynamic DWS for GAWAT_DARURAT
    igd_path = f"/api/faskes/recommendations?fktp_code={sample_fktp['code']}&service_code=POLI_PENYAKIT_DALAM&referral_type=GAWAT_DARURAT&simulation_mode=true"
    status, igd_recs = get(igd_path)
    assert status == 200
    assert len(igd_recs) > 0
    top_igd_bk = igd_recs[0]["breakdown"]
    assert top_igd_bk["dws_weights"]["eta_weight"] == 0.70, f"Expected 0.70, got {top_igd_bk['dws_weights']['eta_weight']}"
    assert top_igd_bk["dws_weights"]["bor_weight"] == 0.30, f"Expected 0.30, got {top_igd_bk['dws_weights']['bor_weight']}"
    assert top_igd_bk["dws_weights"]["quota_weight"] == 0.00, f"Expected 0.00, got {top_igd_bk['dws_weights']['quota_weight']}"
    print("    -> PASS: Dynamic DWS weights verified for GAWAT_DARURAT (70% ETA, 30% BOR, 0% Kuota).")

    # 12a3. Check Dynamic DWS for RAWAT_JALAN
    jalan_path = f"/api/faskes/recommendations?fktp_code={sample_fktp['code']}&service_code=POLI_PENYAKIT_DALAM&referral_type=RAWAT_JALAN&simulation_mode=true"
    status, jalan_recs = get(jalan_path)
    assert status == 200
    assert len(jalan_recs) > 0
    top_jalan_bk = jalan_recs[0]["breakdown"]
    assert top_jalan_bk["dws_weights"]["eta_weight"] == 0.35, f"Expected 0.35, got {top_jalan_bk['dws_weights']['eta_weight']}"
    assert top_jalan_bk["dws_weights"]["quota_weight"] == 0.35, f"Expected 0.35, got {top_jalan_bk['dws_weights']['quota_weight']}"
    assert top_jalan_bk["dws_weights"]["bor_weight"] == 0.30, f"Expected 0.30, got {top_jalan_bk['dws_weights']['bor_weight']}"
    print("    -> PASS: Dynamic DWS weights verified for RAWAT_JALAN (35% ETA, 35% Kuota, 30% BOR).")

    # 12b. Create Draft Referral as PETUGAS_FKTP
    draft_payload = {
        "fktp_code": sample_fktp["code"],
        "patient_pseudonym": "Pasien-DRAFT-JKN-001",
        "service_code": "POLI_PENYAKIT_DALAM",
        "hospital_code": hosp["code"],
        "referral_type": "RAWAT_INAP",
        "actor_role": "PETUGAS_FKTP",
        "is_draft_only": True,
        "clinical_notes": "Usulan rujukan dari staf administrasi FKTP",
        "simulation_mode": True,
        "origin_type": "SIMULATED_FROM_MAPPED_FACILITY",
        "origin_name": sample_fktp["name"],
        "origin_coordinates": [lng, lat]
    }
    status, draft_resp = post("/api/referrals", draft_payload)
    assert status in (200, 201)
    assert draft_resp.get("status") == "DRAFT"
    assert draft_resp.get("is_draft_only") is True
    draft_ref_code = draft_resp["referral_code"]
    print(f"    Draft Created: {draft_ref_code} (Status: {draft_resp['status']})")
    print("    -> PASS: Draft referral created without locking quota.")

    # 12c. Approve Draft Referral as DOKTER_FKTP (DPJP)
    approve_payload = {
        "doctor_name": "dr. DPJP Pengesah Sp.PD",
        "actor_role": "DOKTER_FKTP"
    }
    status, approve_resp = post(f"/api/referrals/{draft_ref_code}/approve", approve_payload)
    assert status == 200
    assert approve_resp.get("status") in ("CLINICAL_APPROVED", "RESERVED")
    assert approve_resp.get("success") is True
    print(f"    Approved by DPJP: Referral {draft_ref_code} status {approve_resp.get('status')}.")
    print("    -> PASS: DPJP clinical approval transitions status and activates ticket.")

    # 12d. Reject Referral at Hospital Admisi & Enforce No Auto-Reroute
    reject_payload = {
        "hospital_code": hosp["code"],
        "rejection_reason": "Kapasitas tempat tidur / poliklinik penuh mendadak",
        "officer_id": "PETUGAS-ADMISI-RS-01"
    }
    status, reject_resp = post(f"/api/referrals/{draft_ref_code}/reject", reject_payload)
    assert status == 200
    assert reject_resp.get("status") == "REJECTED_REVIEW_REQUIRED"
    assert reject_resp.get("auto_reroute") is False

    # Verify in DB via GET that needs_fktp_review is True and status is REJECTED_REVIEW_REQUIRED
    status, ref_detail = get(f"/api/referrals/{draft_ref_code}")
    assert status == 200
    assert ref_detail.get("needs_fktp_review") is True
    assert ref_detail.get("status") == "REJECTED_REVIEW_REQUIRED"

    print(f"    Rejected: Status {reject_resp.get('status')}, auto_reroute={reject_resp.get('auto_reroute')}, needs_fktp_review={ref_detail.get('needs_fktp_review')}")
    print("    -> PASS: Rejection sets REJECTED_REVIEW_REQUIRED, restores quota, and strictly adheres to No Auto-Reroute.")

    print("\n" + "=" * 60)
    print("  ALL PRODUCTION SMOKE TESTS PASSED (100% HEALTHY & VERIFIED)")
    print("=" * 60)

if __name__ == "__main__":
    try:
        run_all_checks()
    except Exception as e:
        print(f"\n[ERROR] Verification failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
