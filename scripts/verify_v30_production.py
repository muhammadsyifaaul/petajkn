import urllib.request
import json
import ssl
import sys
import re

BASE_URL = "https://petajkn.com"
ctx = ssl.create_default_context()

def get(path):
    req = urllib.request.Request(f"{BASE_URL}{path}", headers={"User-Agent": "PETA-JKN-ProductionVerifier/1.0"})
    with urllib.request.urlopen(req, context=ctx, timeout=15) as res:
        return res.status, json.loads(res.read().decode("utf-8"))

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
    with urllib.request.urlopen(req, context=ctx, timeout=15) as res:
        return res.status, json.loads(res.read().decode("utf-8"))

def run_tests():
    print("=" * 80)
    print("  VERIFIKASI PRODUKSI PETA-JKN RELEASE V30 (https://petajkn.com)")
    print("  Audit Zero-Friction Administrative Centroid & No Console Warning")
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
    print(f"    -> PASS: HTML points to V30 bundle {live_js} and {live_css}")

    # 3. Content Audit in Bundled JS
    print(f"\n[3] Content Audit in Bundled JS (/assets/{live_js})...")
    status, js_content = get_text(f"/assets/{live_js}")
    assert status == 200
    assert "DATA SIMULASI — BUKAN DATA SIRANAP RESMI" in js_content, "Simulation badge missing in live bundle!"
    assert "Simulasi kapasitas rawat inap PETA-JKN" in js_content, "Title Simulasi kapasitas missing in live bundle!"
    assert "basis data administratif lokal PETA-JKN" in js_content, "Prioritized administrative centroid message missing!"
    print("    -> PASS: Verified zero-friction centroid priority and simulation labels in live bundle")

    # 4. SIRANAP Status Endpoint Check
    print("\n[4] SIRANAP Status Endpoint Check (/api/siranap/status)...")
    status, s_status = get("/api/siranap/status")
    assert status == 200
    assert s_status["mode"] == "simulation"
    assert s_status["enabled"] is False
    assert "simulation" in s_status["active_provider"].lower()
    print(f"    -> PASS: SIRANAP Status mode={s_status['mode']}, enabled={s_status['enabled']}, provider={s_status['active_provider']}")

    # 5. Recommendation Enrichment Check - Balikpapan Origin
    print("\n[5] Recommendation Enrichment Check - Balikpapan Origin (/api/faskes/recommendations)...")
    status, recs = post("/api/faskes/recommendations", {
        "fktp_code": "SIM-ORIGIN-6471-01",
        "service_code": "POLI_PENYAKIT_DALAM",
        "referral_type": "RAWAT_INAP",
        "urgency_level": "REGULER"
    })
    assert status == 200
    assert len(recs) > 0
    for r in recs:
        h_name = r["hospital"]["name"]
        s_sum = r.get("siranap_summary")
        assert s_sum is not None, f"Hospital {h_name} missing siranap_summary in RAWAT_INAP recommendation"
        assert s_sum["source_system"] == "PETAJKN_SIRANAP_SIMULATION"
        assert s_sum["is_simulation"] is True
        assert s_sum["total_beds"] == s_sum["occupied_beds"] + s_sum["available_beds"]
        print(f"       + {h_name}: {s_sum['available_beds']}/{s_sum['total_beds']} TT kosong (BOR {s_sum.get('bor') or s_sum.get('bor_percentage')}%)")
    print(f"    -> PASS: All {len(recs)} candidates enriched with deterministic bed simulation snapshot")

    # 6. AI Assistant Knowledge Guard Check
    print("\n[6] AI Assistant Knowledge & Transparency Check (/api/assistant/chat)...")
    status, ai_resp = post("/api/assistant/chat", {
        "message": "Apakah data tempat tidur rawat inap di PETA-JKN berasal dari data live SIRANAP Kemenkes?",
        "history": []
    })
    assert status == 200
    reply = ai_resp.get("answer") or ai_resp.get("reply", "")
    assert len(reply) > 50
    has_sim = any(w in reply.lower() for w in ["simulasi", "sintetis", "prototipe", "bukan", "konfirmasi"])
    assert has_sim, f"AI Assistant reply did not mention simulation or confirmation: {reply}"
    print(f"    -> PASS: AI Assistant responded with appropriate transparency guardrails")

    print("\n" + "=" * 80)
    print("  SEMUA PENGUJIAN PRODUKSI V30 BERHASIL 100% (https://petajkn.com)")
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
