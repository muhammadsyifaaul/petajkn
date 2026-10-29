import os
import tarfile
import zipfile

PROJECT_ROOT = r"C:\Users\Administrator\Documents\PROJECT PETA JKN"
FRONTEND_DIST = os.path.join(PROJECT_ROOT, "frontend", "dist")
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
DEPLOY_DIR = os.path.join(PROJECT_ROOT, "deploy")

FRONTEND_ZIP = os.path.join(DEPLOY_DIR, "peta-jkn-frontend-dist-20261010-v34.zip")
BACKEND_TAR = os.path.join(DEPLOY_DIR, "peta-jkn-backend-20261010-v34.tar.gz")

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
    
    # V34 Verifications
    assert "Alur Triase IGD: Kuota poli tidak dinilai (Prioritas rute darurat)" in content, "Emergency action row label missing in bundle!"
    assert "Catatan Kesiapan IGD:" in content, "Emergency notice title missing in bundle!"
    assert "Sistem belum terhubung ke feed live IGD RS" in content, "Emergency notice body missing in bundle!"
    assert "Status Kesiapan IGD" in content, "Status Kesiapan IGD missing in bundle!"
    assert "23 Butir FAQ" in content, "23 Butir FAQ heading missing in bundle!"
    assert "Mengapa status kesiapan IGD tidak disimpulkan dari angka BOR" in content, "FAQ item 23 missing in bundle!"
    assert "Tahap 3: Pengesahan Rujukan Darurat DPJP" in content, "Emergency modal header missing in bundle!"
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
    print("Packaging Release V34 completed successfully!")
