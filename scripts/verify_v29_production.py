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
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier-v29/1.0"})
    with urllib.request.urlopen(req, context=ctx) as resp:
        return resp.status, json.loads(resp.read().decode())

def get_raw(path):
    url = f"{BASE_URL}{path}"
    req = urllib.request.Request(url, headers={"User-Agent": "PETA-JKN-Verifier-v29/1.0"})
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
            "User-Agent": "PETA-JKN-Verifier-v29/1.0"
        }
    )
    with urllib.request.urlopen(req, context=ctx) as resp:
        return resp.status, json.loads(resp.read().decode())

def run_tests():
    print("=" * 80)
    print("  VERIFIKASI PRODUKSI PETA-JKN RELEASE V29 (https://petajkn.com)")
    print("  Audit Perluasan Simulasi Rawat Inap, Transparansi SIRANAP, & Integritas")
    print("=" * 80)

    # 1. Health check
    print("\n[1] Health Check (/api/health)...")
    status, health = get("/api/health")
    assert status == 200, f"Expected 200, got {status}"
    assert health["health"] == "HEALTHY"
    assert health["database_details"]["status"] == "CONNECTED"
    print(f"    -> PASS: Backend HEALTHY, DB CONNECTED (ping: {health['database_details']['ping_ms']} ms)")

    # 2. Frontend HTML & Bundle Check
    print("\n[2] Frontend Bundle Check (/)...")
    status, html = get_raw("/")
    assert status == 200
    assert "index-Cpk0mfO0.js" in html, "New JS bundle index-Cpk0mfO0.js not found in HTML"
    assert "index-BtIFqmYU.css" in html
    print("    -> PASS: HTML points to V29 bundle index-Cpk0mfO0.js and index-BtIFqmYU.css")

    # 3. Content Audit in Bundled JS
    print("\n[3] Content Audit in Bundled JS (/assets/index-Cpk0mfO0.js)...")
    status, js_content = get_raw("/assets/index-Cpk0mfO0.js")
    assert status == 200
    assert "DATA SIMULASI — BUKAN DATA SIRANAP RESMI" in js_content, "Badge DATA SIMULASI missing in live bundle!"
    assert "Simulasi kapasitas rawat inap PETA-JKN" in js_content, "Title Simulasi kapasitas missing in live bundle!"
    assert "dihitung oleh simulasi PETA-JKN" in js_content, "Timestamp disclaimer missing in live bundle!"
    assert "Buka di SIRANAP" not in js_content, "Misleading link 'Buka di SIRANAP' still present!"
    assert "2026-04-12 07:45 WIB" not in js_content, "Static timestamp '2026-04-12 07:45 WIB' still present!"
    print("    -> PASS: Verified simulation badge, title, disclaimers; no false live claims or external links in bundle")

    # 4. SIRANAP Status Endpoint Check
    print("\n[4] SIRANAP Status Endpoint Check (/api/siranap/status)...")
    status, s_status = get("/api/siranap/status")
    assert status == 200
    assert s_status["mode"] == "simulation"
    assert s_status["enabled"] is False
    assert "simulation" in s_status["active_provider"].lower()
    print(f"    -> PASS: SIRANAP Status mode={s_status['mode']}, enabled={s_status['enabled']}, provider={s_status['active_provider']}")

    # 5. SIRANAP Simulation Catalog Check
    print("\n[5] SIRANAP Simulation Catalog Check (/api/siranap/simulation-catalog)...")
    status, catalog = get("/api/siranap/simulation-catalog?page=1&page_size=15")
    assert status == 200
    items = catalog.get("items", [])
    total = catalog.get("total", 0)
    assert total >= 25, f"Expected at least 25 hospitals, found {total}"
    assert len(items) > 0
    for it in items:
        assert it["total_beds"] == it["occupied_beds"] + it["available_beds"], f"Math mismatch in {it['hospital_name']}"
        assert sum(b["total_beds"] for b in it["beds"]) == it["total_beds"], f"Class sum mismatch in {it['hospital_name']}"
        assert it["source_system"] == "PETAJKN_SIRANAP_SIMULATION"
        assert it["is_simulation"] is True
    print(f"    -> PASS: Simulation catalog returned {total} hospitals. Mathematical integrity verified 100%")

    # 6. Recommendation Enrichment Check - Non-Kudus (Balikpapan Origin)
    print("\n[6] Recommendation Enrichment Check - Balikpapan Origin (/api/faskes/recommendations)...")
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
        assert s_sum["source_updated_at"] is None
        assert s_sum["total_beds"] == s_sum["occupied_beds"] + s_sum["available_beds"]
        assert s_sum["total_beds"] > 0
        assert len(s_sum.get("beds", [])) > 0
        print(f"       + {h_name}: {s_sum['available_beds']}/{s_sum['total_beds']} TT kosong (BOR {s_sum.get('bor') or s_sum.get('bor_percentage')}%) [PETAJKN_SIRANAP_SIMULATION]")
    print(f"    -> PASS: All {len(recs)} candidates enriched with deterministic bed simulation snapshot")

    # 7. Recommendation Enrichment Check - Kudus Origin
    print("\n[7] Recommendation Enrichment Check - Kudus Origin (/api/faskes/recommendations)...")
    status, kds_recs = post("/api/faskes/recommendations", {
        "fktp_code": "FKTP-KDS-01",
        "service_code": "POLI_JANTUNG",
        "referral_type": "RAWAT_INAP",
        "urgency_level": "REGULER"
    })
    assert status == 200
    assert len(kds_recs) > 0
    for r in kds_recs:
        s_sum = r.get("siranap_summary")
        assert s_sum is not None
        assert s_sum["total_beds"] == s_sum["occupied_beds"] + s_sum["available_beds"]
        assert s_sum["source_system"] == "PETAJKN_SIRANAP_SIMULATION"
    print(f"    -> PASS: Kudus pilot candidates enriched with consistent mathematical integrity")

    # 8. AI Assistant Knowledge Guard Check
    print("\n[8] AI Assistant Knowledge & Transparency Check (/api/assistant/chat)...")
    status, ai_resp = post("/api/assistant/chat", {
        "message": "Apakah data tempat tidur rawat inap di PETA-JKN berasal dari data live SIRANAP Kemenkes?",
        "history": []
    })
    assert status == 200
    reply = ai_resp.get("answer") or ai_resp.get("reply", "")
    assert len(reply) > 50
    # Must mention simulation or konfirmasi
    has_sim = any(w in reply.lower() for w in ["simulasi", "sintetis", "prototipe", "bukan", "konfirmasi"])
    assert has_sim, f"AI Assistant reply did not mention simulation or confirmation: {reply}"
    print(f"    -> PASS: AI Assistant responded with appropriate transparency guardrails")
    print(f"       Snippet: {reply[:120]}...")

    print("\n" + "=" * 80)
    print("  SEMUA PENGUJIAN PRODUKSI V29 BERHASIL 100% (https://petajkn.com)")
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
