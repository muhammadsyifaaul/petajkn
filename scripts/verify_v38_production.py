import urllib.request
import ssl
import json
import sys

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def fetch(url, is_json=False, data=None):
    headers = {'User-Agent': 'Mozilla/5.0'}
    if data:
        headers['Content-Type'] = 'application/json'
        req = urllib.request.Request(url, headers=headers, data=json.dumps(data).encode('utf-8'))
    else:
        req = urllib.request.Request(url, headers=headers)
        
    with urllib.request.urlopen(req, context=ctx, timeout=25) as resp:
        content = resp.read()
        if is_json:
            return json.loads(content.decode('utf-8'))
        return content.decode('utf-8')

def main():
    print("==================================================")
    print("  VERIFYING LIVE PRODUCTION PETA-JKN RELEASE V38  ")
    print("  (Master Audit, Catalog Rank 0 & Reconciled Data)")
    print("  Target: https://petajkn.com                     ")
    print("==================================================")

    print("\n=== 1. HTML & Bundle Entry Verification ===")
    html = fetch("https://petajkn.com/")
    assert "index-DLGZl-qf.js" in html, "Active HTML does not reference V38 JS bundle (index-DLGZl-qf.js)!"
    assert "index-CPDNmD9t.css" in html, "Active HTML does not reference V38 CSS bundle (index-CPDNmD9t.css)!"
    print("  -> index.html successfully references V38 JS (index-DLGZl-qf.js) and CSS (index-CPDNmD9t.css) bundles.")

    print("\n=== 2. JS Bundle V38 Tokens Verification ===")
    js = fetch("https://petajkn.com/assets/index-DLGZl-qf.js")
    checks = [
        "Pembanding Katalog — Bukan Opsi Rujukan Operasional",
        "Opsi Rujukan Berperingkat",
        "Pembanding Katalog (Non-Operasional)",
        "RUTE N/A",
        "DWS Ditiadakan",
        "FASILITAS PEMBANDING DIREKTORI",
        "Memuat Fasilitas Pengirim (FKTP)...",
        "Tabel 1: Data Skenario Pilot Regional Kudus (Terhubung Simulasi Rekomendasi PETA-JKN)",
        "Tabel 2: Katalog Simulasi Kapasitas Nasional (Data Sintetis Referensi Direktori)",
        "Apa perbedaan katalog faskes statis vs faskes simulasi aktif",
        "Mengapa faskes luar wilayah/luar Kudus tidak memiliki skor DWS atau kuota"
    ]
    for c in checks:
        assert c in js, f"Check '{c}' NOT FOUND in production JS bundle!"
        print(f"  [PASS] Feature Token: '{c}'")
    
    assert "2026-04-12" not in js, "Synthetic fallback date '2026-04-12' still found in live bundle!"
    print("  [PASS] Zero synthetic dates verified ('2026-04-12' completely exterminated from live bundle)")

    print("\n=== 3. API Health Check ===")
    health = fetch("https://petajkn.com/api/health", is_json=True)
    print(f"  -> Health status: {health.get('status')}")
    print(f"  -> Database status: {health.get('database_details', {}).get('status')}")
    assert health.get("status") == "ok", "Backend health status is not ok!"

    print("\n=== 4. Bed Capacity Reconcile Verification (RSU 'Aisyiyah Kudus) ===")
    catalog_res = fetch("https://petajkn.com/api/siranap/simulation-catalog?q=Aisyiyah", is_json=True)
    items = catalog_res.get('items', [])
    assert len(items) > 0, "No results for Aisyiyah in simulation catalog!"
    aisyiyah_catalog = items[0]
    print(f"  Catalog RS Name: {aisyiyah_catalog.get('hospital_name')}")
    print(f"  Catalog Total Beds: {aisyiyah_catalog.get('total_beds')} (Expected: 160)")
    print(f"  Catalog Occupied Beds: {aisyiyah_catalog.get('occupied_beds')} (Expected: 72)")
    print(f"  Catalog BOR: {aisyiyah_catalog.get('bor')}% (Expected: 45.0%)")
    assert aisyiyah_catalog.get('total_beds') == 160, f"Expected 160 beds, got {aisyiyah_catalog.get('total_beds')}"
    assert aisyiyah_catalog.get('occupied_beds') == 72, f"Expected 72 occupied, got {aisyiyah_catalog.get('occupied_beds')}"
    assert abs(aisyiyah_catalog.get('bor') - 45.0) < 0.1, f"Expected 45.0% BOR, got {aisyiyah_catalog.get('bor')}"
    print("  [PASS] RSU 'Aisyiyah Kudus bed capacity in simulation catalog is 100% reconciled to 160 TT, 72 Terpakai, 45.0% BOR!")

    print("\n=== 5. Test Live Recommendation API across Referral Types ===")
    
    # 5A. Gawat Darurat
    print("\n  --- [5A] GAWAT_DARURAT ---")
    rec_gd = fetch(
        "https://petajkn.com/api/faskes/recommendations",
        is_json=True,
        data={
            "fktp_code": "FKTP-KDS-01",
            "service_code": "POLI_PENYAKIT_DALAM",
            "referral_type": "GAWAT_DARURAT",
            "urgency_level": "PRIORITAS"
        }
    )
    print(f"  Candidates returned: {len(rec_gd)}")
    assert len(rec_gd) > 0, "No candidates returned for GAWAT_DARURAT!"
    top_gd = rec_gd[0]
    bd_gd = top_gd.get("breakdown", {})
    formula_gd = bd_gd.get("formula_explanation", "")
    print(f"  Rank #1: {top_gd.get('hospital', {}).get('name')}")
    print(f"  Hospital Capacity Status: {top_gd.get('hospital', {}).get('capacity_status')}")
    print(f"  Breakdown Capacity Status: {bd_gd.get('capacity_status')}")
    print(f"  Score: {bd_gd.get('total_dws_score')} | BOR: {bd_gd.get('bor')}% | ETA: {bd_gd.get('duration_minutes')} mnt")
    print(f"  Formula: {formula_gd}")
    assert top_gd.get('hospital', {}).get('capacity_status') == bd_gd.get('capacity_status'), "Capacity status mismatch between hospital and breakdown!"

    # 5B. Rawat Inap
    print("\n  --- [5B] RAWAT_INAP ---")
    rec_inap = fetch(
        "https://petajkn.com/api/faskes/recommendations",
        is_json=True,
        data={
            "fktp_code": "FKTP-KDS-01",
            "service_code": "POLI_PENYAKIT_DALAM",
            "referral_type": "RAWAT_INAP",
            "urgency_level": "REGULER"
        }
    )
    print(f"  Candidates returned: {len(rec_inap)}")
    assert len(rec_inap) > 0, "No candidates returned for RAWAT_INAP!"
    top_inap = rec_inap[0]
    bd_inap = top_inap.get("breakdown", {})
    print(f"  Rank #1: {top_inap.get('hospital', {}).get('name')}")
    print(f"  Score: {bd_inap.get('total_dws_score')} | BOR: {bd_inap.get('bor')}% | ETA: {bd_inap.get('duration_minutes')} mnt")
    print(f"  Formula: {bd_inap.get('formula_explanation')}")

    # 5C. Rawat Jalan
    print("\n  --- [5C] RAWAT_JALAN ---")
    rec_rj = fetch(
        "https://petajkn.com/api/faskes/recommendations",
        is_json=True,
        data={
            "fktp_code": "FKTP-KDS-01",
            "service_code": "POLI_PENYAKIT_DALAM",
            "referral_type": "RAWAT_JALAN",
            "urgency_level": "REGULER"
        }
    )
    print(f"  Candidates returned: {len(rec_rj)}")
    assert len(rec_rj) > 0, "No candidates returned for RAWAT_JALAN!"
    top_rj = rec_rj[0]
    bd_rj = top_rj.get("breakdown", {})
    print(f"  Rank #1: {top_rj.get('hospital', {}).get('name')}")
    print(f"  Score: {bd_rj.get('total_dws_score')} | BOR: {bd_rj.get('bor')}% | Quota: {bd_rj.get('quota_remaining')} slot")
    print(f"  Formula: {bd_rj.get('formula_explanation')}")

    # 5D. Catalog & Unroutable Candidate Handling (Strict Rank 0 Verification)
    print("\n  --- [5D] CATALOG & UNROUTABLE CANDIDATE VERIFICATION (STRICT RANK 0) ---")
    rec_cross = fetch(
        "https://petajkn.com/api/faskes/recommendations",
        is_json=True,
        data={
            "fktp_code": "SIM-ORIGIN-6471-01",
            "service_code": "POLI_PENYAKIT_DALAM",
            "referral_type": "RAWAT_JALAN",
            "urgency_level": "REGULER"
        }
    )
    print(f"  Cross-island query candidates returned: {len(rec_cross)}")
    catalog_or_unroutable = [c for c in rec_cross if c.get("rank") == 0 or c.get("breakdown", {}).get("safeguard_category") == "RUTE_TIDAK_TERSEDIA"]
    print(f"  Catalog / unroutable comparison candidates found: {len(catalog_or_unroutable)}")
    assert len(catalog_or_unroutable) > 0, "Expected cross-island candidates with rank 0!"
    for cand in catalog_or_unroutable:
        name = cand.get("hospital", {}).get("name")
        rank = cand.get("rank")
        score = cand.get("breakdown", {}).get("total_dws_score")
        safeguard = cand.get("breakdown", {}).get("safeguard_category")
        print(f"    Candidate: {name} | Rank: {rank} | DWS: {score} | Safeguard: {safeguard}")
        assert rank == 0, f"Expected rank 0 for comparison candidate {name}, got {rank}!"
        assert score is None, f"Expected null DWS score for comparison candidate {name}, got {score}!"
        assert safeguard == "RUTE_TIDAK_TERSEDIA", f"Expected RUTE_TIDAK_TERSEDIA, got {safeguard}"
    print("  [PASS] All non-operational catalog candidates strictly assigned rank 0 and have null DWS!")

    print("\n=== 6. Directory & SIRANAP Status ===")
    directory = fetch("https://petajkn.com/api/directory/facilities", is_json=True)
    print(f"  Total facilities indexed in national directory: {len(directory.get('items', []))}")
    
    siranap = fetch("https://petajkn.com/api/siranap/status", is_json=True)
    print(f"  SIRANAP status: mode={siranap.get('mode')}, total_hospitals={siranap.get('total_hospitals')}")

    print("\n==================================================")
    print("  ALL VERIFICATION CHECKS PASSED FOR RELEASE V38! ")
    print("==================================================")

if __name__ == "__main__":
    main()
