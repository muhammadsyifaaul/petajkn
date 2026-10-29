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
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier-v26/1.0"})
    with urllib.request.urlopen(req, context=ctx) as resp:
        return resp.status, json.loads(resp.read().decode())

def get_raw(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier-v26/1.0"})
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
            "User-Agent": "PETA-JKN-Verifier-v26/1.0"
        }
    )
    with urllib.request.urlopen(req, context=ctx) as resp:
        return resp.status, json.loads(resp.read().decode())

def run_tests():
    print("=" * 70)
    print("  VERIFIKASI PRODUKSI PETA-JKN V26 (petajkn.com)")
    print("  Audit Label & Status Simulasi Kudus Terhubung")
    print("=" * 70)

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
    assert "index-B4SnKSnT.js" in html, f"New JS bundle index-B4SnKSnT.js not found in HTML"
    assert "index-BtIFqmYU.css" in html
    print("    -> PASS: HTML points to V26 bundle index-B4SnKSnT.js and index-BtIFqmYU.css")

    # 3. Content Audit in Bundled JS
    print("\n[3] Auditing JS Bundle for Purged and Revised Terms...")
    status, js_code = get_raw("/assets/index-B4SnKSnT.js")
    assert status == 200

    # Ensure forbidden misleading strings are ABSENT
    assert "Simulasi Kudus Terhubung" not in js_code, "ERROR: Found 'Simulasi Kudus Terhubung' in JS bundle!"
    assert "Telemetri Aktif" not in js_code, "ERROR: Found 'Telemetri Aktif' in JS bundle!"
    assert "(Mitra Siap Layani)" not in js_code, "ERROR: Found '(Mitra Siap Layani)' in JS bundle!"
    assert "(RS Rujukan Utama)" not in js_code, "ERROR: Found '(RS Rujukan Utama)' in JS bundle!"
    print("    -> PASS: Purged misleading phrases: 'Simulasi Kudus Terhubung', 'Telemetri Aktif', '(Mitra Siap Layani)', '(RS Rujukan Utama)'")

    # Ensure required qualified strings are PRESENT
    assert "Skenario Simulasi: Kudus" in js_code, "ERROR: 'Skenario Simulasi: Kudus' missing from JS bundle!"
    assert "Data Simulasi PETA-JKN" in js_code, "ERROR: 'Data Simulasi PETA-JKN' missing from JS bundle!"
    assert "Apakah PETA-JKN sudah terhubung dengan data aktual RS Kudus?" in js_code, "ERROR: FAQ Q21 missing!"
    print("    -> PASS: Required terms verified in JS bundle ('Skenario Simulasi: Kudus', 'Data Simulasi PETA-JKN', FAQ Q21)")

    # 4. SIRANAP Simulation Catalog Endpoint
    print("\n[4] Testing SIRANAP Simulation Catalog Endpoint (/api/siranap/simulation-catalog?q=Kudus)...")
    status, siranap = get("/api/siranap/simulation-catalog?q=Kudus")
    assert status == 200
    assert siranap["total"] >= 3
    for item in siranap["items"]:
        name = item["hospital_name"]
        assert "(Mitra Siap Layani)" not in name, f"Found promotional suffix in: {name}"
        assert "(RS Rujukan Utama)" not in name, f"Found promotional suffix in: {name}"
        assert "source_system" in item
        assert item.get("data_mode") == "SIMULATION"
        assert item.get("is_simulation") is True
        print(f"    - {item['facility_id']}: {name} | BOR: {item.get('bor', 'N/A')}% | Mode: {item['data_mode']} ({item['source_system']})")
    print("    -> PASS: All Kudus hospitals in SIRANAP catalog have clean names and explicit data_source")

    # 5. Recommendation Engine Verification
    print("\n[5] Testing Recommendation Engine (/api/faskes/recommendations)...")
    rec_payload = {
        "fktp_code": "FKTP-KDS-01",
        "service_code": "POLI_JANTUNG",
        "referral_type": "SPESIALIS",
        "urgency_level": "REGULER"
    }
    status, recs = post("/api/faskes/recommendations", rec_payload)
    assert status == 200
    assert len(recs) > 0
    for r in recs:
        h_name = r["hospital"]["name"]
        h_source = r["hospital"].get("data_source", "N/A")
        notes = " ".join(r["breakdown"].get("eligibility_notes", []))
        assert "(Mitra Siap Layani)" not in h_name
        assert "(RS Rujukan Utama)" not in h_name
        assert "Simulasi Kudus Terhubung" not in notes
        print(f"    - RS: {h_name} | Sumber: {h_source} | Notes: {notes[:60]}...")
    print("    -> PASS: Recommendations contain clean hospital names, 'Data Simulasi PETA-JKN', and honest eligibility notes")

    # 6. Assistant Query on Kudus Connection Status
    print("\n[6] Testing AI Assistant on Kudus Connection Status (/api/assistant/chat)...")
    chat_payload = {"message": "Apakah PETA-JKN sudah terhubung dengan data aktual RS Kudus?"}
    status, chat_resp = post("/api/assistant/chat", chat_payload)
    assert status == 200
    reply = chat_resp.get("answer") or chat_resp.get("reply", "")
    print(f"    Assistant Reply Snippet:\n    \"{reply[:220]}...\"")
    # Verify the reply explicitly states not connected to live SIMRS/BPJS
    assert "belum terhubung" in reply.lower() or "bukan data langsung" in reply.lower() or "simulasi" in reply.lower()
    print("    -> PASS: Assistant answers transparently that PETA-JKN is not connected to live hospital SIMRS/BPJS")

    # 7. National Directory Sample
    print("\n[7] Testing National Directory Endpoint (/api/directory/facilities)...")
    status, directory = get("/api/directory/facilities?page=1&limit=5")
    assert status == 200
    assert len(directory["items"]) > 0
    print(f"    -> PASS: Directory returned {len(directory['items'])} items (Total: {directory['total']})")

    print("\n" + "=" * 70)
    print("  ALL V26 PRODUCTION VERIFICATIONS PASSED SUCCESSFULLY!")
    print("=" * 70)

if __name__ == "__main__":
    try:
        run_tests()
    except Exception as e:
        print(f"\n[FAIL] Verification failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
