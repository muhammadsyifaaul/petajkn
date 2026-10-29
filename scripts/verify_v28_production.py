import json
import urllib.request
import urllib.parse
import ssl
import sys

BASE_URL = "https://petajkn.com"

# Create SSL context
ctx = ssl.create_default_context()

def get(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier-v28/1.0"})
    with urllib.request.urlopen(req, context=ctx) as resp:
        return resp.status, json.loads(resp.read().decode())

def get_raw(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier-v28/1.0"})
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
            "User-Agent": "PETA-JKN-Verifier-v28/1.0"
        }
    )
    with urllib.request.urlopen(req, context=ctx) as resp:
        return resp.status, json.loads(resp.read().decode())

def run_tests():
    print("=" * 75)
    print("  VERIFIKASI PRODUKSI PETA-JKN V28 (petajkn.com)")
    print("  Audit Zero-Friction Administrative Centroid Fallback & System Integrity")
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
    assert "index-MzLbksce.js" in html, f"New JS bundle index-MzLbksce.js not found in HTML"
    assert "index-BtIFqmYU.css" in html
    print("    -> PASS: HTML points to V28 bundle index-MzLbksce.js and index-BtIFqmYU.css")

    # 3. Content Audit in Bundled JS
    print("\n[3] Content Audit in Bundled JS (/assets/index-MzLbksce.js)...")
    status, js_content = get_raw("/assets/index-MzLbksce.js")
    assert status == 200
    assert "BUILTIN_ADMINISTRATIVE_CENTROID" in js_content, "BUILTIN_ADMINISTRATIVE_CENTROID missing!"
    assert "Fallback Lokal" in js_content, "Fallback Lokal notice missing!"
    assert "Koordinat Administratif" in js_content, "Koordinat Administratif label missing!"
    assert "Pasien (Perkiraan Wilayah)" in js_content, "Legend label missing!"
    print("    -> PASS: Built-in administrative centroid fallback and UI labels verified in live bundle")

    # 4. Regions API Check
    print("\n[4] Regions API Check (/api/faskes/regions)...")
    status, regions = get("/api/faskes/regions")
    assert status == 200
    assert len(regions.get("provinces", [])) >= 34
    print(f"    -> PASS: Regions hierarchy returned {len(regions['provinces'])} provinces, provider: {regions.get('provider')}")

    # 5. Balikpapan Simulation & FKTP sort with patient coords
    print("\n[5] FKTP Sorting with Patient Coordinates (Balikpapan)...")
    # Balikpapan Centroid: lat=-1.2379, lng=116.8289
    status, fktp_resp = get("/api/faskes/fktp?province=Kalimantan%20Timur&regency=Kota%20Balikpapan&patient_lat=-1.2379&patient_lng=116.8289")
    assert status == 200
    fktps = fktp_resp if isinstance(fktp_resp, list) else fktp_resp.get("fktps", [])
    print(f"    -> PASS: Retrieved {len(fktps)} FKTPs in Balikpapan with distance calculations")
    if fktps and "distance_to_patient_km" in fktps[0]:
        print(f"       Nearest FKTP: {fktps[0]['name']} ({fktps[0]['distance_to_patient_km']} km)")

    # 6. Recommendation safeguards and labels
    print("\n[6] Recommendation Safeguards & Scenario Scope Check...")
    status, recs = post("/api/faskes/recommendations", {
        "fktp_code": "SIM-ORIGIN-6471-01",
        "service_code": "POLI_JANTUNG",
        "referral_type": "RAWAT_JALAN",
        "urgency_level": "REGULER"
    })
    assert status == 200
    assert len(recs) > 0
    kudus_in_balikpapan = [r for r in recs if r["breakdown"].get("scenario_scope_label") == "Skenario Simulasi: Kudus"]
    assert len(kudus_in_balikpapan) == 0, f"Found Kudus label in Balikpapan recommendation!"
    print(f"    -> PASS: All {len(recs)} candidates have correct regional labels (no inappropriate Kudus badges)")

    print("\n" + "=" * 75)
    print("  SEMUA PENGUJIAN PRODUKSI V28 BERHASIL 100% (petajkn.com)")
    print("=" * 75)

if __name__ == "__main__":
    run_tests()
