import os
import tarfile
import zipfile

PROJECT_ROOT = r"C:\Users\Administrator\Documents\PROJECT PETA JKN"
FRONTEND_DIST = os.path.join(PROJECT_ROOT, "frontend", "dist")
BACKEND_DIR = os.path.join(PROJECT_ROOT, "backend")
DEPLOY_DIR = os.path.join(PROJECT_ROOT, "deploy")

FRONTEND_ZIP = os.path.join(DEPLOY_DIR, "peta-jkn-frontend-dist-20261010-v16.zip")
BACKEND_TAR = os.path.join(DEPLOY_DIR, "peta-jkn-backend-20261010-v16.tar.gz")

def package_frontend():
    print(f"Packaging frontend from {FRONTEND_DIST} to {FRONTEND_ZIP}...")
    with zipfile.ZipFile(FRONTEND_ZIP, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(FRONTEND_DIST):
            for file in files:
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, FRONTEND_DIST).replace("\\", "/")
                zf.write(full_path, rel_path)
                print(f"  + {rel_path}")
    print(f"Frontend package size: {os.path.getsize(FRONTEND_ZIP)} bytes")

def package_backend():
    print(f"Packaging backend from {BACKEND_DIR} to {BACKEND_TAR}...")
    def tar_filter(tarinfo):
        # Exclude pycache, cache, etc.
        parts = tarinfo.name.split("/")
        for p in parts:
            if p in ["__pycache__", ".pytest_cache", ".venv", ".git"]:
                return None
            if p.endswith(".pyc") or p.endswith(".pyo"):
                return None
        return tarinfo

    with tarfile.open(BACKEND_TAR, "w:gz") as tar:
        for root, dirs, files in os.walk(BACKEND_DIR):
            for file in files:
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, BACKEND_DIR).replace("\\", "/")
                # Check exclusion
                parts = rel_path.split("/")
                if any(p in ["__pycache__", ".pytest_cache", ".venv", ".git"] for p in parts):
                    continue
                if rel_path.endswith(".pyc") or rel_path.endswith(".pyo"):
                    continue
                tar.add(full_path, arcname=rel_path)
    print(f"Backend package size: {os.path.getsize(BACKEND_TAR)} bytes")

if __name__ == "__main__":
    package_frontend()
    package_backend()
    print("Packaging v16 completed successfully.")
