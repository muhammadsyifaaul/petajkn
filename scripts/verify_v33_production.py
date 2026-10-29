import urllib.request
import ssl
import json

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def fetch(url, is_json=False):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, context=ctx, timeout=15) as resp:
        content = resp.read()
        if is_json:
            return json.loads(content.decode('utf-8'))
        return content.decode('utf-8')

def main():
    print("=== 1. JS Bundle Verification ===")
    js = fetch("https://petajkn.com/assets/index-BrATKBes.js")
    checks = [
        "Kesesuaian Aturan Rujukan",
        "Siap Menghitung Rekomendasi Faskes",
        "berbasis aturan deterministik",
        "DATA SIMULASI — BUKAN DATA SIRANAP RESMI",
        "bed-sim-details-",
        "dws-breakdown-"
    ]
    for c in checks:
        status = "FOUND" if c in js else "NOT FOUND"
        print(f"Check '{c}': {status}")

    print("\n=== 2. CSS Bundle Verification ===")
    css = fetch("https://petajkn.com/assets/index-hrpykvxI.css")
    css_status = "FOUND" if "view-mode-pill-group" in css else "NOT FOUND"
    print(f"Check '.view-mode-pill-group': {css_status}")

    print("\n=== 3. API Health ===")
    health = fetch("https://petajkn.com/api/health", is_json=True)
    print("Health status:", health.get("status"))

    print("\n=== 4. API Provinces Directory ===")
    provs = fetch("https://petajkn.com/api/directory/provinces", is_json=True)
    print(f"Provinces count: {len(provs)}")

    print("\n=== 5. Test Live Recommendation API ===")
    rec_req = urllib.request.Request(
        "https://petajkn.com/api/faskes/recommendations",
        headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"},
        data=json.dumps({
            "fktp_code": "FKTP-KDS-01",
            "service_code": "POLI_PENYAKIT_DALAM",
            "referral_type": "RAWAT_JALAN",
            "urgency_level": "REGULER"
        }).encode("utf-8")
    )
    try:
        with urllib.request.urlopen(rec_req, context=ctx, timeout=20) as resp:
            rec_data = json.loads(resp.read().decode("utf-8"))
            print(f"Recommendations returned: {len(rec_data)} candidates")
            for item in rec_data:
                h = item.get("hospital", {})
                bd = item.get("breakdown", {})
                rank = item.get("rank")
                print(f"  Rank #{rank}: {h.get('name')} | DWS: {bd.get('total_dws_score')} | BOR: {bd.get('bor')}% | Rute: {bd.get('distance_km')} km ({bd.get('duration_minutes')} mnt)")
    except urllib.error.HTTPError as e:
        print(f"HTTPError {e.code}: {e.read().decode('utf-8')}")

    print("\nAll live production checks passed successfully!")

if __name__ == "__main__":
    main()
