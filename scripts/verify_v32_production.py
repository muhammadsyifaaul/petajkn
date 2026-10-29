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
    print("  VERIFIKASI PRODUKSI PETA-JKN RELEASE V32 (https://petajkn.com)")
    print("  Penyempurnaan Tur Interaktif Sistem 17 Langkah Lintas Modul")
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
    assert status == 200, f"Failed to get index.html: {status}"
    
    js_matches = re.findall(r'src=["\'](/assets/index-[a-zA-Z0-9_-]+\.js)["\']', html)
    assert len(js_matches) > 0, "No index-*.js found in production index.html!"
    js_url = js_matches[0]
    print(f"    -> Detected bundle: {js_url}")

    status, js_content = get_text(js_url)
    assert status == 200, f"Failed to load JS bundle {js_url}: {status}"
    print(f"    -> Loaded JS bundle ({len(js_content)} chars)")

    # 3. Assertions on Unified 17-step Tour
    print("\n[3] Verifying 17-Step Tour Strings & Structure in Production Bundle...")
    checks = [
        ("Alur Terpadu 17 Langkah (5 Modul Utama)", "17 Steps Intro Title"),
        ("Mulai Tur (17 Langkah • ~3-4 Menit)", "17 Steps Start Button"),
        ("1. Portal Rujukan FKTP", "Step 1: Portal FKTP"),
        ("2. Konteks Peran Nakes (Skenario Demo)", "Step 2: Referral Role"),
        ("3. Jenis Rujukan & Bobot Aturan DWS", "Step 3: Referral Type"),
        ("4. Layanan & Spesialisasi Poli Rujukan", "Step 4: Service Select"),
        ("5. Alasan Rujukan Medis (Justifikasi Klinis)", "Step 5: Referral Reason"),
        ("6. Wilayah Administratif FKTP Perujuk", "Step 6: FKTP Region"),
        ("7. Fasilitas Pengirim (FKTP Perujuk)", "Step 7: FKTP Select"),
        ("8. Lokasi Pasien Advisory (Opsional)", "Step 8: Advisory Patient Location"),
        ("9. Cari Kandidat Rumah Sakit (DWS)", "Step 9: Search Button"),
        ("10. Tampilan Peta Interaktif & Filter", "Step 10: View Toggle"),
        ("11. Kartu Rekomendasi & Skor DWS", "Step 11: Top Recommendation Card"),
        ("12. Aksi Kandidat (Draf / Pengesahan)", "Step 12: Candidate Action"),
        ("13. Tiket Pasien (E-Boarding Pass)", "Step 13: Patient Ticket"),
        ("14. Kiosk Admisi RS Mandiri (Fast-Track)", "Step 14: Admission Kiosk"),
        ("15. Monitoring Kapasitas, BOR & SIRANAP", "Step 15: Capacity Monitor"),
        ("16. Asisten Bantuan AI Cerdas (Gemini)", "Step 16: AI Assistant"),
        ("17. Eksplorasi Selesai & Panduan Siap Pakai", "Step 17: Tour Completion"),
        ("Tur Interaktif", "Header Tour Trigger Label"),
        ("Aman & Non-Destruktif", "Non-destructive Tour Disclaimer"),
        ("tidak menggantikan titik tolak rute rujukan resmi", "Advisory disclaimer preserved"),
    ]

    for needle, label in checks:
        assert needle in js_content, f"Assertion failed: '{needle}' ({label}) not found in production bundle!"
        print(f"    -> PASS: Found '{label}'")

    # 4. API Endpoints Functional Test
    print("\n[4] Functional Verification: FKTP Recommendation API (/api/faskes/recommendations)...")
    status, rec_data = get("/api/faskes/recommendations?fktp_code=FKTP-KDS-01&service_code=POLI_JANTUNG&urgency_level=REGULER")
    assert status == 200, f"Recommendation API failed with {status}"
    candidates = rec_data if isinstance(rec_data, list) else rec_data.get("recommendations", [])
    assert len(candidates) > 0, "No candidates returned from recommendation API!"
    top_cand = candidates[0]
    hospital_name = top_cand.get("hospital", {}).get("name") or top_cand.get("name")
    final_score = top_cand.get("breakdown", {}).get("final_score")
    print(f"    -> PASS: Recommendation API returned {len(candidates)} candidates")
    print(f"       Top RS: {hospital_name} (Rank: {top_cand.get('rank')}, DWS Score: {final_score})")

    # 5. Hospital List & Capacity
    print("\n[5] Functional Verification: Hospital List API (/api/faskes/hospitals)...")
    status, hosp_data = get("/api/faskes/hospitals")
    assert status == 200, f"Hospital list API failed with {status}"
    hospitals = hosp_data if isinstance(hosp_data, list) else hosp_data.get("hospitals", [])
    assert len(hospitals) > 0, "No hospital data returned!"
    print(f"    -> PASS: Hospital API returned {len(hospitals)} hospital records")

    # 6. Regions Master Data
    print("\n[6] Functional Verification: Regions API (/api/faskes/regions)...")
    status, reg_data = get("/api/faskes/regions")
    assert status == 200, f"Regions API failed with {status}"
    provinces = reg_data if isinstance(reg_data, list) else reg_data.get("provinces", [])
    assert len(provinces) > 0, "No regions data returned!"
    print(f"    -> PASS: Regions API returned {len(provinces)} provinces")

    print("\n" + "=" * 80)
    print("  ALL PRODUCTION VERIFICATION CHECKS PASSED FOR RELEASE V32!")
    print("=" * 80)

if __name__ == "__main__":
    run_tests()
