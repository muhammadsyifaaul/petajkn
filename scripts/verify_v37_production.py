import urllib.request
import ssl
import json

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
        
    with urllib.request.urlopen(req, context=ctx, timeout=20) as resp:
        content = resp.read()
        if is_json:
            return json.loads(content.decode('utf-8'))
        return content.decode('utf-8')

def main():
    print("==================================================")
    print("  VERIFYING LIVE PRODUCTION PETA-JKN RELEASE V37  ")
    print("  (Data Consistency, Routing Heuristics & Tour)   ")
    print("  Target: https://petajkn.com                     ")
    print("==================================================")

    print("\n=== 1. HTML & Bundle Entry Verification ===")
    html = fetch("https://petajkn.com/")
    assert "index-DOyloV5O.js" in html, "Active HTML does not reference V37 JS bundle!"
    assert "index-CPDNmD9t.css" in html, "Active HTML does not reference V37 CSS bundle!"
    print("  -> index.html successfully references V37 JS (index-DOyloV5O.js) and CSS (index-CPDNmD9t.css) bundles.")

    print("\n=== 2. JS Bundle V37 Tokens Verification ===")
    js = fetch("https://petajkn.com/assets/index-DOyloV5O.js")
    checks = [
        "Pembanding Katalog — Bukan Opsi Rujukan Operasional",
        "Opsi Rujukan Berperingkat",
        "Pembanding Katalog (Non-Operasional)",
        "RUTE N/A",
        "DWS Ditiadakan",
        "FASILITAS PEMBANDING DIREKTORI",
        "Memuat Fasilitas Pengirim (FKTP)...",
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

    print("\n=== 4. Test Live Recommendation API across Referral Types ===")
    
    # 4A. Gawat Darurat
    print("\n  --- [4A] GAWAT_DARURAT ---")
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

    # 4B. Rawat Inap
    print("\n  --- [4B] RAWAT_INAP ---")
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

    # 4C. Rawat Jalan
    print("\n  --- [4C] RAWAT_JALAN ---")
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

    # 4D. Distant / Unroutable Candidate Handling
    print("\n  --- [4D] UNROUTABLE / DISTANT CANDIDATE VERIFICATION ---")
    unroutable_cands = [c for c in rec_rj if c.get("rank") == 0 or c.get("breakdown", {}).get("safeguard_category") == "RUTE_TIDAK_TERSEDIA"]
    print(f"  Unroutable candidates separated with rank 0: {len(unroutable_cands)}")
    if unroutable_cands:
        unr = unroutable_cands[0]
        print(f"  Sample Unroutable RS: {unr.get('hospital', {}).get('name')}")
        print(f"  Rank: {unr.get('rank')}")
        print(f"  Safeguard Category: {unr.get('breakdown', {}).get('safeguard_category')}")
        print(f"  DWS Score: {unr.get('breakdown', {}).get('total_dws_score')}")
        print(f"  Capacity Status: {unr.get('breakdown', {}).get('capacity_status')}")
        assert unr.get("rank") == 0, "Unroutable candidate should have rank 0!"
        assert unr.get("breakdown", {}).get("total_dws_score") is None, "Unroutable candidate should have null DWS score!"
        print("  [PASS] Distant hospital correctly excluded from ranking and marked with rank 0")

    print("\n=== 5. Directory & SIRANAP Status ===")
    directory = fetch("https://petajkn.com/api/directory/facilities", is_json=True)
    print(f"  Total facilities indexed in national directory: {len(directory.get('items', []))}")
    
    siranap = fetch("https://petajkn.com/api/siranap/status", is_json=True)
    print(f"  SIRANAP status: mode={siranap.get('mode')}, total_hospitals={siranap.get('total_hospitals')}")

    print("\n==================================================")
    print("  ALL VERIFICATION CHECKS PASSED FOR RELEASE V37! ")
    print("==================================================")

if __name__ == "__main__":
    main()
