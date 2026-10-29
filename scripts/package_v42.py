import os
import tarfile
import zipfile

PROJECT_ROOT = r"C:\Users\Administrator\Documents\PROJECT PETA JKN"
FRONTEND_DIST = os.path.join(PROJECT_ROOT, "frontend", "dist")
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
DEPLOY_DIR = os.path.join(PROJECT_ROOT, "deploy")

FRONTEND_ZIP = os.path.join(DEPLOY_DIR, "peta-jkn-frontend-dist-20261011-v42.zip")
BACKEND_TAR = os.path.join(DEPLOY_DIR, "peta-jkn-backend-20261011-v42.tar.gz")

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
    
    # Positive assertions for Release V42
    checks = [
        "cmdbar-empty-reset-btn",
        "Palet Perintah & Filter Cepat",
        "Bersihkan Pencarian",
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
        "Katalog Informasi Fasilitas",
        "Gagal memproses reservasi rujukan.",
        "Gagal mencari tiket.",
        "Gagal mengesahkan rujukan.",
        "Mohon cantumkan alasan penolakan rujukan.",
        "Gagal update kapasitas: "
    ]
    for check in checks:
        assert check in content, f"Check '{check}' missing in bundle!"
        print(f"  [PASS] Verified in bundle: '{check}'")
        
    # Negative assertions (Forbidden text per user requirements)
    forbidden = [
        "Stack: FastAPI",
        "FastAPI (Port 8009)",
        "React (Port 5175)",
        "FITUR SEKUNDER",
        "READ-ONLY",
        "Read-only",
        "2026-04-12",
        "alert("
    ]
    for fb in forbidden:
        assert fb not in content, f"Forbidden text '{fb}' still found in production bundle!"
        print(f"  [PASS] Verified clean: '{fb}' completely eliminated from bundle")
        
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
    print("\n[SUCCESS] V42 Packaging Complete!")
