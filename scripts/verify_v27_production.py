import json
import urllib.request
import urllib.parse
import ssl
import sys

BASE_URL = "https://petajkn.com"

# Create SSL context that accepts valid certs
ctx = ssl.create_default_context()

def get(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier-v27/1.0"})
    with urllib.request.urlopen(req, context=ctx) as resp:
        return resp.status, json.loads(resp.read().decode())

def get_raw(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier-v27/1.0"})
    with urllib.request.urlopen(req, context=ctx) as resp:
        return resp.status, resp.read().decode()

def post(path, payload):
    url = f"{BASE_URL}{path}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "PETA-JKN-Verifier-v27/1.0"
        }
    )
    with urllib.request.urlopen(req, context=ctx) as resp:
        return resp.status, json.loads(resp.read().decode())

def run_tests():
    print("=" * 75)
    print("  VERIFIKASI PRODUKSI PETA-JKN V27 (petajkn.com)")
    print("  Audit Label Skenario Simulasi, Provenance Data, & Safeguard Disaggregation")
    print("=" * 75)

    # 1. Health check
    print("\n[1] Health Check (/api/health)...")
    status, health = get("/api/health")
    assert status == 200
    assert health["health"] == "HEALTHY"
    assert health["database_details"]["status"] == "CONNECTED"
    print(f"    -> PASS: Backend HEALTHY, DB CONNECTED (ping: {health['database_details']['ping_ms']} ms)")

    # 2. Frontend HTML & Bundle Check
    print("\n[2] Frontend Bundle Check (/)...")
    status, html = get_raw("/")
    assert status == 200
    assert "index-B157iZ21.js" in html, f"New JS bundle index-B157iZ21.js not found in HTML"
    assert "index-BtIFqmYU.css" in html
    print("    -> PASS: HTML points to V27 bundle index-B157iZ21.js and index-BtIFqmYU.css")

    # 3. Content Audit in Bundled JS
    print("\n[3] Auditing JS Bundle for Disaggregated Safeguards and Provenance...")
    status, js_code = get_raw("/assets/index-B157iZ21.js")
    assert status == 200

    # Ensure required qualified strings are PRESENT
    assert "RUTE_TIDAK_TERSEDIA" in js_code, "ERROR: 'RUTE_TIDAK_TERSEDIA' missing from JS bundle!"
    assert "Rute Darat Tidak Tersedia" in js_code, "ERROR: 'Rute Darat Tidak Tersedia' missing from JS bundle!"
    assert "scenario_scope_label" in js_code, "ERROR: 'scenario_scope_label' missing from JS bundle!"
    assert "profile_provenance" in js_code, "ERROR: 'profile_provenance' missing from JS bundle!"
    assert "capacity_provenance" in js_code, "ERROR: 'capacity_provenance' missing from JS bundle!"
    print("    -> PASS: Disaggregated safeguard logic and provenance keys verified in JS bundle.")

    # 4. Recommendation Engine Verification with Balikpapan Origin
    print("\n[4] Testing Recommendation Engine with Balikpapan Origin (SIM-ORIGIN-6471-01)...")
    bpp_payload = {
        "fktp_code": "SIM-ORIGIN-6471-01",
        "service_code": "POLI_JANTUNG",
        "referral_type": "RAWAT_JALAN",
        "urgency_level": "REGULER"
    }
    status, recs = post("/api/faskes/recommendations", bpp_payload)
    assert status == 200
    assert len(recs) > 0, "No recommendations returned for Balikpapan origin!"
    
    found_cross_island = False
    found_local = False
    
    for r in recs:
        h_code = r["hospital"]["code"]
        h_name = r["hospital"]["name"]
        bd = r["breakdown"]
        
        scope_label = bd.get("scenario_scope_label")
        safeguard_cat = bd.get("safeguard_category")
        safeguard_reason = bd.get("safeguard_reason")
        rec_label = r.get("recommendation_label")
        bor = bd.get("bor_percentage")
        
        # Verify scope label is contextual to Balikpapan and NOT Kudus!
        assert "Kudus" not in (scope_label or ""), f"Found 'Kudus' in scope label for Balikpapan origin on {h_name}: {scope_label}"
        assert "Balikpapan" in (scope_label or "") or "Regional" in (scope_label or ""), f"Scope label missing Balikpapan/Regional context: {scope_label}"
        
        # Verify provenance fields
        assert bd.get("profile_provenance") is not None
        assert bd.get("capacity_provenance") is not None
        assert bd.get("route_provenance") is not None
        
        # Check cross-island hospitals (Wahidin in Makassar, Soetomo in Surabaya)
        if "Wahidin" in h_name or "Soetomo" in h_name:
            found_cross_island = True
            print(f"    - Checking Cross-Island Hospital: {h_name} (BOR: {bor}%)")
            assert safeguard_cat == "RUTE_TIDAK_TERSEDIA", f"Expected RUTE_TIDAK_TERSEDIA but got {safeguard_cat}"
            assert "lintas pulau" in (safeguard_reason or "").lower(), f"Expected cross-island reason but got: {safeguard_reason}"
            assert "melebihi ambang batas" not in (safeguard_reason or "").lower(), f"Incorrectly claimed BOR exceeded threshold: {safeguard_reason}"
            assert rec_label == "RUTE TIDAK TERSEDIA", f"Expected recommendation_label 'RUTE TIDAK TERSEDIA' but got: {rec_label}"
            print(f"      [OK] Safeguard correctly categorized as RUTE_TIDAK_TERSEDIA (Reason: {safeguard_reason})")
        
        if "Balikpapan" in h_name or "Kanujoso" in h_name:
            found_local = True
            print(f"    - Checking Local Hospital: {h_name}")
            print(f"      Scope: {scope_label} | Profile: {bd.get('profile_provenance')} | Cap: {bd.get('capacity_provenance')}")

    assert found_cross_island, "Did not evaluate any cross-island candidate!"
    print("    -> PASS: Balikpapan origin has correct contextual scope labels and disaggregated safeguards!")

    # 5. Recommendation Engine Verification with Kudus Origin
    print("\n[5] Testing Recommendation Engine with Kudus Origin (FKTP-KDS-01)...")
    kds_payload = {
        "fktp_code": "FKTP-KDS-01",
        "service_code": "POLI_JANTUNG",
        "referral_type": "RAWAT_JALAN",
        "urgency_level": "REGULER"
    }
    status, recs_kds = post("/api/faskes/recommendations", kds_payload)
    assert status == 200
    assert len(recs_kds) > 0
    for r in recs_kds[:3]:
        h_name = r["hospital"]["name"]
        scope = r["breakdown"].get("scenario_scope_label")
        print(f"    - RS: {h_name} | Scope: {scope}")
        assert scope == "Skenario Pilot Kudus", f"Expected 'Skenario Pilot Kudus' but got: {scope}"
    print("    -> PASS: Kudus origin preserves 'Skenario Pilot Kudus' scope label!")

    # 6. Assistant Query on Safeguard Disaggregation
    print("\n[6] Testing AI Assistant on Safeguard Categories (/api/assistant/chat)...")
    chat_payload = {"message": "Mengapa RSUP Dr Wahidin Sudirohusodo atau RSUD Dr Soetomo dikunci saat dicari dari FKTP Balikpapan?"}
    status, chat_resp = post("/api/assistant/chat", chat_payload)
    assert status == 200
    reply = chat_resp.get("answer") or chat_resp.get("reply", "")
    print(f"    Assistant Reply Snippet:\n    \"{reply[:240]}...\"")
    assert "rute" in reply.lower() or "lintas pulau" in reply.lower() or "darat" in reply.lower(), "Assistant reply should mention route / cross-island constraints"
    print("    -> PASS: Assistant transparently explains cross-island route constraint vs bed overcapacity.")

    print("\n" + "=" * 75)
    print("  ALL V27 PRODUCTION VERIFICATIONS PASSED SUCCESSFULLY!")
    print("=" * 75)

if __name__ == "__main__":
    try:
        run_tests()
    except Exception as e:
        print(f"\n[FAIL] Verification failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
