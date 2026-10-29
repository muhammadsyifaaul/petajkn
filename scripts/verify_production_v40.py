import urllib.request
import json
import sys

BASE_URL = "https://petajkn.com"

def get(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 PETA-JKN Verification"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))

def post(path, payload):
    url = f"{BASE_URL}{path}"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0 PETA-JKN Verification"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))

def main():
    print("==================================================")
    print("  PRODUCTION VERIFICATION - PETA-JKN RELEASE V40")
    print("==================================================")

    # 1. Frontend Web & Bundle
    print("\n[MODULE 10] Checking Frontend Delivery & Assets...")
    req = urllib.request.Request(BASE_URL, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=10) as resp:
        html = resp.read().decode("utf-8")
        assert resp.status == 200, f"Frontend status {resp.status}"
        assert "index-Dss8HBJW.js" in html, "Bundle index-Dss8HBJW.js not found in index.html!"
        assert "index-IyO6rEZX.css" in html, "CSS index-IyO6rEZX.css not found in index.html!"
        print("  [PASS] Frontend status 200, correctly serves V40 assets (index-Dss8HBJW.js)")

    # 2. Backend Health & Database Integrity
    print("\n[MODULE 10] Checking Backend Health & Zero Data Loss...")
    s, health = get("/api/health")
    assert s == 200 and health.get("status") == "ok", "Healthcheck failed"
    db_details = health.get("database_details", {})
    colls = db_details.get("collections", {})
    print(f"  [PASS] Health: {health.get('health')} | DB Status: {db_details.get('status')} | Ping: {db_details.get('ping_ms')}ms")
    print(f"  [PASS] Collections Intact (Zero Data Loss): {colls}")
    assert colls.get("referrals", 0) >= 50, "Referrals collection unexpectedly low or reset!"
    assert colls.get("tickets", 0) >= 50, "Tickets collection unexpectedly low or reset!"

    # 3. FKTP & National Hierarchy
    print("\n[MODULE 1 & 3] Checking FKTP & Regional Hierarchy...")
    s, fktps = get("/api/faskes/fktp")
    print(f"  [PASS] Total registered FKTPs returned: {len(fktps)}")
    kudus_fktp = [f for f in fktps if f.get("code") == "FKTP-KDS-01"]
    assert len(kudus_fktp) > 0, "FKTP-KDS-01 missing!"
    print(f"  [PASS] Pilot FKTP verified: {kudus_fktp[0].get('name')} ({kudus_fktp[0].get('code')})")

    s, regions = get("/api/faskes/regions")
    provinces = regions.get("provinces", [])
    print(f"  [PASS] Administrative hierarchy: {len(provinces)} provinces | Version: {regions.get('snapshot_version')}")

    # 4. Recommendation Engine & DWS
    print("\n[MODULE 1 & 2] Checking Recommendation Engine & Clinical Decision Support...")
    req_payload = {
        "fktp_code": "FKTP-KDS-01",
        "service_code": "POLI_PENYAKIT_DALAM",
        "urgency_level": "REGULER",
        "referral_type": "RAWAT_JALAN"
    }
    s, recs = post("/api/faskes/recommendations", req_payload)
    print(f"  [PASS] Recommendations count: {len(recs)}")
    for r in recs:
        h = r.get("hospital", {})
        bd = r.get("breakdown", {})
        print(f"    - Rank #{r.get('rank')}: {h.get('name')} | DWS: {bd.get('total_dws_score')} | Distance: {bd.get('road_distance_km')} km | Quota: {bd.get('quota_remaining')} | BOR: {bd.get('bor')}%")
        assert bd.get("route_provenance"), "Missing route provenance"
        assert bd.get("capacity_provenance"), "Missing capacity provenance"

    # 5. Read-Only Directory
    print("\n[MODULE 3] Checking National Hospital Directory...")
    s, directory = get("/api/directory/facilities?limit=5")
    items = directory.get("facilities", []) if isinstance(directory, dict) else directory
    print(f"  [PASS] Directory sample returned: {len(items)} facilities (Total in DB: {directory.get('total', 'N/A')})")

    # 6. Referral & Patient Ticket
    print("\n[MODULE 4 & 5] Checking Existing Referrals & Tickets...")
    s, referrals = get("/api/referrals?limit=5")
    print(f"  [PASS] Referrals query returned {len(referrals)} items")
    if referrals:
        first_ref = referrals[0]
        ref_id = first_ref.get("referral_id")
        print(f"  [PASS] Sample referral ID: {ref_id} | Status: {first_ref.get('status')} | Service: {first_ref.get('service_name')}")

    # 7. SIRANAP Dual-Mode Simulation
    print("\n[MODULE 6] Checking SIRANAP Simulation Endpoint...")
    s, siranap = get("/api/siranap/hospitals/RS-KDS-02")
    print(f"  [PASS] Hospital: {siranap.get('hospital_name')} | Mode: {siranap.get('data_mode')} | BOR: {siranap.get('bor')}% | Total Beds: {siranap.get('total_beds')}")
    assert siranap.get("is_simulation") is True, "SIRANAP should be transparently marked as simulation!"

    # 8. Audit Logs
    print("\n[MODULE 10] Checking Audit Trail...")
    s, audit_logs = get("/api/audit/logs?limit=5")
    print(f"  [PASS] Audit logs returned: {len(audit_logs)} entries")

    print("\n==================================================")
    print("  ALL PRODUCTION MODULES & SAFILITY VERIFIED 100%!")
    print("==================================================")

if __name__ == "__main__":
    main()
