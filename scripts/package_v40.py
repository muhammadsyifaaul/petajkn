import os
import tarfile
import zipfile

PROJECT_ROOT = r"C:\Users\Administrator\Documents\PROJECT PETA JKN"
FRONTEND_DIST = os.path.join(PROJECT_ROOT, "frontend", "dist")
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
DEPLOY_DIR = os.path.join(PROJECT_ROOT, "deploy")

FRONTEND_ZIP = os.path.join(DEPLOY_DIR, "peta-jkn-frontend-dist-20261011-v40.zip")
BACKEND_TAR = os.path.join(DEPLOY_DIR, "peta-jkn-backend-20261011-v40.tar.gz")

def verify_frontend_dist():
    print(f"Verifying frontend dist in {FRONTEND_DIST}...")
    index_html = os.path.join(FRONTEND_DIST, "index.html")
    assert os.path.exists(index_html), "dist/index.html missing!"
    
    # Check JS bundle
    assets_dir = os.path.join(FRONTEND_DIST, "assets")
    js_files = [f for f in os.listdir(assets_dir) if f.startswith("index-") and f.endswith(".js")]
    assert len(js_files) > 0, "No index-*.js found in dist/assets!"
    js_bundle = os.path.join(assets_dir, js_files[0])
    
    with open(js_bundle, "r", encoding="utf-8") as f:
        content = f.read()
    
    # V40 Master QA, Anti-UI-Slop & Zero-Error Hardening Checks:
    # 1. Accessible InfoButton & 3-tier progressive disclosure
    # 2. Clinical Contradiction Warning Banner
    # 3. Tailored Card Metrics per referral type
    # 4. Stale Search Indicator Banner & Stale Action Guards
    # 5. Clear simulation banners across Patient Ticket & Kiosk
    # 6. Reconciled Capacity Monitor tables
    # 7. Complete elimination of raw browser alert() dialogs with accessible inline alerts
    checks = [
        "peta-info-button-wrapper",
        "Perbarui Hasil",
        "Parameter pencarian telah diubah",
        "Perlu Hitung Ulang (Hasil Stale)",
        "TIKET SIMULASI PROTOTIPE",
        "KIOSK ADMISI MANDIRI (MODE SIMULASI DEMO)",
        "Tabel 1: Data Skenario Pilot Regional Kudus",
        "Tabel 2: Katalog Simulasi Kapasitas Nasional",
        "Pembanding Katalog (Non-Operasional)",
        "DWS Ditiadakan",
        "FASILITAS PEMBANDING DIREKTORI",
        "Memuat Fasilitas Pengirim (FKTP)...",
        "Gagal memproses reservasi rujukan.",
        "Gagal mencari tiket.",
        "Gagal mengesahkan rujukan.",
        "Mohon cantumkan alasan penolakan rujukan.",
        "Gagal update kapasitas: "
    ]
    for check in checks:
        assert check in content, f"Check '{check}' missing in bundle!"
        print(f"  [PASS] Verified in bundle: '{check}'")
        
    assert "2026-04-12" not in content, "Synthetic fallback date '2026-04-12' still found in bundle!"
    print("  [PASS] Verified zero synthetic dates ('2026-04-12' completely exterminated)")
    
    assert "alert(" not in content, "Browser alert() detected in bundle!"
    print("  [PASS] Verified zero browser alert() calls in production bundle")
    
    print(f"  -> Frontend bundle verified successfully: {js_files[0]}")

def package_frontend():
    print(f"Packaging frontend from {FRONTEND_DIST} to {FRONTEND_ZIP}...")
    with zipfile.ZipFile(FRONTEND_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(FRONTEND_DIST):
            for file in files:
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, FRONTEND_DIST).replace("\\", "/")
                zf.write(full_path, rel_path)
    print(f"Frontend package size: {os.path.getsize(FRONTEND_ZIP)} bytes")

def package_backend():
    print(f"Packaging backend from {BACKEND_DIR} to {BACKEND_TAR}...")
    with tarfile.open(BACKEND_TAR, "w:gz") as tar:
        for root, dirs, files in os.walk(BACKEND_DIR):
            for file in files:
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, BACKEND_DIR).replace("\\", "/")
                parts = rel_path.split("/")
                if any(p in ["__pycache__", ".pytest_cache", ".venv", ".git"] for p in parts):
                    continue
                if rel_path.endswith(".pyc") or rel_path.endswith(".pyo"):
                    continue
                tar.add(full_path, arcname=rel_path)
    print(f"Backend package size: {os.path.getsize(BACKEND_TAR)} bytes")

if __name__ == "__main__":
    os.makedirs(DEPLOY_DIR, exist_ok=True)
    verify_frontend_dist()
    package_frontend()
    package_backend()
    print("\n[SUCCESS] V40 Packaging Complete!")
