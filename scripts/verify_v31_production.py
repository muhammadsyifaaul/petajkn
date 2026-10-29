import urllib.request
import urllib.error
import json
import ssl
import sys
import re

BASE_URL = "https://petajkn.com"
ctx = ssl.create_default_context()

def get(path):
    req = urllib.request.Request(f"{BASE_URL}{path}", headers={"User-Agent": "PETA-JKN-ProductionVerifier/1.0"})
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=15) as res:
            return res.status, json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, body

def get_text(path):
    req = urllib.request.Request(f"{BASE_URL}{path}", headers={"User-Agent": "PETA-JKN-ProductionVerifier/1.0"})
    with urllib.request.urlopen(req, context=ctx, timeout=15) as res:
        return res.status, res.read().decode("utf-8")

def post(path, payload):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{BASE_URL}{path}",
        data=data,
        headers={"Content-Type": "application/json", "User-Agent": "PETA-JKN-ProductionVerifier/1.0"}
    )
    try:
        with urllib.request.urlopen(req, context=ctx, timeout=15) as res:
            return res.status, json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, body

def run_tests():
    print("=" * 80)
    print("  VERIFIKASI PRODUKSI PETA-JKN RELEASE V31 (https://petajkn.com)")
    print("  Audit Alur Lokasi Pasien, Pemilihan FKTP, & Tombol Pencarian RS")
    print("=" * 80)

    # 1. Health check
    print("\n[1] Health Check (/api/health)...")
    status, health = get("/api/health")
    assert status == 200, f"Health check failed with {status}"
    assert health.get("status") == "ok"
    assert health.get("database") == "connected"
    print(f"    -> PASS: Backend HEALTHY, DB CONNECTED (ping: {health['database_details']['ping_ms']} ms)")

    # 2. Frontend bundle check
    print("\n[2] Frontend Bundle Check (/)...")
    status, html = get_text("/")
    assert status == 200
    m_js = re.search(r"index-[a-zA-Z0-9_-]+\.js", html)
    m_css = re.search(r"index-[a-zA-Z0-9_-]+\.css", html)
    assert m_js, "No JS bundle found in index.html"
    assert m_css, "No CSS bundle found in index.html"
    live_js = m_js.group(0)
    live_css = m_css.group(0)
    print(f"    -> Live bundle detected: {live_js} and {live_css}")
    assert live_js == "index-CIT4E2MP.js", f"Expected bundle index-CIT4E2MP.js, found {live_js}"
    print(f"    -> PASS: HTML points exactly to V31 bundle {live_js}")

    # 3. Content Audit in Bundled JS
    print(f"\n[3] Content Audit in Bundled JS (/assets/{live_js})...")
    status, js_content = get_text(f"/assets/{live_js}")
    assert status == 200
    
    # Check key text elements added/modified in v31
    checks = [
        ("Belum Ada FKTP Terdaftar di Wilayah Ini", "Empty state message for regions with no FKTP"),
        ("Tentukan Titik Asal untuk Memulai Rekomendasi", "Right panel empty state when origin not ready"),
        ("Titik Pin Bebas", "Free pin CTA"),
        ("22 Butir FAQ", "FAQ item count badge updated to 22"),
        ("Mengapa tombol pencarian rekomendasi nonaktif saat belum ada FKTP", "FAQ item 22 question"),
        ("tidak boleh diam-diam menggantikan posisi faskes perujuk", "FAQ item 22 answer"),
        ("Tombol hanya aktif jika titik asal yang sah telah siap", "Guided Tour Step 8 search button requirement"),
        ("Jika wilayah belum memiliki FKTP terdaftar, gunakan opsi Titik Pin Bebas", "Guided Tour Step 8 limit"),
    ]
    for pattern, desc in checks:
        assert pattern in js_content, f"Missing pattern in bundle: '{pattern}' ({desc})"
        print(f"    -> PASS: '{pattern}' verified in JS bundle")

    # 4. Backend Validation Check: Rejecting Missing / Blank Origin
    print("\n[4] Backend Validation Check (Origin Validation Enforcement)...")
    # 4a. Empty fktp_code in POST
    status, err_resp = post("/api/faskes/recommendations", {
        "fktp_code": "",
        "service_code": "POLI_PENYAKIT_DALAM",
        "referral_type": "RAWAT_INAP",
        "urgency_level": "REGULER"
    })
    assert status == 400, f"Expected 400 for empty fktp_code, got {status}: {err_resp}"
    print(f"    -> PASS: POST with empty fktp_code correctly rejected with HTTP 400: {err_resp}")

    # 4b. Missing fktp_code in POST (Pydantic schema level rejection)
    status, err_resp2 = post("/api/faskes/recommendations", {
        "service_code": "POLI_PENYAKIT_DALAM",
        "referral_type": "RAWAT_INAP",
        "urgency_level": "REGULER"
    })
    assert status in (400, 422), f"Expected 400/422 for missing fktp_code, got {status}: {err_resp2}"
    print(f"    -> PASS: POST without fktp_code correctly rejected with HTTP {status}: {err_resp2}")

    # 4c. Empty fktp_code in GET
    status, err_resp3 = get("/api/faskes/recommendations?fktp_code=&service_code=POLI_PENYAKIT_DALAM")
    assert status == 400, f"Expected 400 for GET empty fktp_code, got {status}: {err_resp3}"
    print(f"    -> PASS: GET with empty fktp_code correctly rejected with HTTP 400: {err_resp3}")

    # 5. Recommendation Check with Valid Origin
    print("\n[5] Recommendation Check with Valid Origin (/api/faskes/recommendations)...")
    status, recs = post("/api/faskes/recommendations", {
        "fktp_code": "SIM-ORIGIN-6471-01",
        "service_code": "POLI_PENYAKIT_DALAM",
        "referral_type": "RAWAT_INAP",
        "urgency_level": "REGULER"
    })
    assert status == 200, f"Expected 200 for valid origin, got {status}"
    assert len(recs) > 0, "Expected candidates list to be non-empty"
    print(f"    -> PASS: Recommendations with valid FKTP origin returned {len(recs)} candidates successfully")

    # 6. Simulated User Pin Origin
    print("\n[6] Recommendation Check with Simulated User Pin Origin...")
    status, pin_recs = post("/api/faskes/recommendations", {
        "fktp_code": "SIMULATED_USER_PIN",
        "origin_coordinates": [106.6319, -6.1783],
        "origin_name": "Titik Pin Tangerang (Simulasi)",
        "service_code": "POLI_PENYAKIT_DALAM",
        "referral_type": "RAWAT_INAP",
        "urgency_level": "REGULER"
    })
    assert status == 200, f"Expected 200 for SIMULATED_USER_PIN origin, got {status}: {pin_recs}"
    assert len(pin_recs) > 0, "Expected pin origin candidates list to be non-empty"
    print(f"    -> PASS: Recommendations with SIMULATED_USER_PIN origin returned {len(pin_recs)} candidates successfully")

    # 7. SIRANAP Status Mode Verification
    print("\n[7] SIRANAP Status Endpoint Check (/api/siranap/status)...")
    status, s_status = get("/api/siranap/status")
    assert status == 200
    assert s_status["mode"] == "simulation"
    assert s_status["enabled"] is False
    print(f"    -> PASS: SIRANAP Status mode={s_status['mode']}, enabled={s_status['enabled']}")

    print("\n" + "=" * 80)
    print("  SEMUA PENGUJIAN PRODUKSI RELEASE V31 BERHASIL 100% (https://petajkn.com)")
    print("=" * 80)

if __name__ == "__main__":
    try:
        run_tests()
    except AssertionError as e:
        print(f"\n[FAIL] Assertion error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Unexpected error: {e}")
        sys.exit(2)
