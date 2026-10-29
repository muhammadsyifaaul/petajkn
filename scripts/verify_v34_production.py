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
    print("  VERIFYING LIVE PRODUCTION PETA-JKN RELEASE V34  ")
    print("  Target: https://petajkn.com                     ")
    print("==================================================")

    print("\n=== 1. HTML & Bundle Entry Verification ===")
    html = fetch("https://petajkn.com/")
    assert "index-BsrXUuP3.js" in html, "Active HTML does not reference V34 JS bundle!"
    assert "index-hrpykvxI.css" in html, "Active HTML does not reference CSS bundle!"
    print("  -> index.html successfully references V34 JS and CSS bundles.")

    print("\n=== 2. JS Bundle V34 Features Verification ===")
    js = fetch("https://petajkn.com/assets/index-BsrXUuP3.js")
    checks = [
        "Alur Triase IGD: Kuota poli tidak dinilai (Prioritas rute darurat)",
        "Catatan Kesiapan IGD:",
        "Sistem belum terhubung ke feed live IGD RS",
        "Status Kesiapan IGD",
        "23 Butir FAQ",
        "Tahap 3: Pengesahan Rujukan Darurat DPJP",
        "Mengapa status kesiapan IGD tidak disimpulkan dari angka BOR"
    ]
    for c in checks:
        assert c in js, f"Check '{c}' NOT FOUND in production JS bundle!"
        print(f"  [PASS] Check: '{c}'")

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
    print(f"  Score: {bd_gd.get('total_dws_score')} | BOR: {bd_gd.get('bor')}% | ETA: {bd_gd.get('duration_minutes')} mnt")
    print(f"  Formula: {formula_gd}")
    assert "Prioritas kecepatan kedaruratan IGD" in formula_gd, "GD formula explanation missing expected text!"
    assert "kuota poli tidak dinilai" in formula_gd, "GD formula explanation missing quota note!"
    assert "Bukan triase klinis mandiri" in formula_gd, "GD formula explanation missing clinical boundary note!"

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
    formula_inap = bd_inap.get("formula_explanation", "")
    print(f"  Rank #1: {top_inap.get('hospital', {}).get('name')}")
    print(f"  Score: {bd_inap.get('total_dws_score')} | BOR: {bd_inap.get('bor')}% | ETA: {bd_inap.get('duration_minutes')} mnt")
    print(f"  Formula: {formula_inap}")
    assert "Prioritas keterisian tempat tidur" in formula_inap, "Inpatient formula missing expected text!"

    # 4C. Rawat Jalan
    print("\n  --- [4C] RAWAT_JALAN ---")
    rec_jalan = fetch(
        "https://petajkn.com/api/faskes/recommendations",
        is_json=True,
        data={
            "fktp_code": "FKTP-KDS-01",
            "service_code": "POLI_PENYAKIT_DALAM",
            "referral_type": "RAWAT_JALAN",
            "urgency_level": "REGULER"
        }
    )
    print(f"  Candidates returned: {len(rec_jalan)}")
    assert len(rec_jalan) > 0, "No candidates returned for RAWAT_JALAN!"
    top_jalan = rec_jalan[0]
    bd_jalan = top_jalan.get("breakdown", {})
    formula_jalan = bd_jalan.get("formula_explanation", "")
    print(f"  Rank #1: {top_jalan.get('hospital', {}).get('name')}")
    print(f"  Score: {bd_jalan.get('total_dws_score')} | Quota: {bd_jalan.get('quota_remaining')} | BOR: {bd_jalan.get('bor')}% | ETA: {bd_jalan.get('duration_minutes')} mnt")
    print(f"  Formula: {formula_jalan}")
    assert "Kuota" in formula_jalan and "ETA" in formula_jalan and "BOR" in formula_jalan, "Outpatient formula missing components!"

    print("\n=== 5. Test Live Assistant Chat API (DWS & Emergency Topic) ===")
    chat_resp = fetch(
        "https://petajkn.com/api/assistant/chat",
        is_json=True,
        data={
            "message": "Bagaimana formula pembobotan Dynamic Weighted Scoring (DWS) dihitung?",
            "history": []
        }
    )
    reply = chat_resp.get("answer", "")
    print("  Assistant reply excerpt:")
    print("  " + reply.replace("\n", "\n  ")[:350] + "...")
    assert "Rawat Jalan" in reply and "Gawat Darurat" in reply, "Assistant chat response missing multi-type DWS explanation!"
    assert "70%" in reply or "Waktu Tempuh" in reply, "Assistant chat response missing weights!"

    print("\n==================================================")
    print("  ALL PRODUCTION V34 VERIFICATION CHECKS PASSED!  ")
    print("  Live URL: https://petajkn.com                   ")
    print("==================================================")

if __name__ == "__main__":
    main()
