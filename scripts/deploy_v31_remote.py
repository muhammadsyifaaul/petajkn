import subprocess
import sys
import os

PROJECT_ROOT = r"C:\Users\Administrator\Documents\PROJECT PETA JKN"
FRONTEND_ZIP = os.path.join(PROJECT_ROOT, "deploy", "peta-jkn-frontend-dist-20261010-v31.zip")
BACKEND_TAR = os.path.join(PROJECT_ROOT, "deploy", "peta-jkn-backend-20261010-v31.tar.gz")
SSH_KEY = os.path.join(PROJECT_ROOT, "ssh", "peta_jkn_agent")
REMOTE_HOST = "solusiagrinusantara@34.31.106.19"
REMOTE_DIR = "/home/solusiagrinusantara/peta-jkn"

def run_cmd(cmd_list):
    print(f"\n[RUN] {' '.join(cmd_list)}")
    res = subprocess.run(cmd_list, capture_output=True, text=True)
    if res.stdout:
        print("STDOUT:\n" + res.stdout)
    if res.stderr:
        print("STDERR:\n" + res.stderr)
    if res.returncode != 0:
        print(f"FAILED with return code: {res.returncode}")
        sys.exit(res.returncode)
    return res.stdout

def run_ssh(cmd_str):
    full_cmd = [
        "ssh",
        "-i", SSH_KEY,
        "-o", "StrictHostKeyChecking=no",
        REMOTE_HOST,
        cmd_str
    ]
    print(f"\n[EXEC] Running on server:\n{cmd_str}\n" + "-"*50)
    res = subprocess.run(full_cmd, capture_output=True, text=True)
    print("STDOUT:\n" + res.stdout)
    if res.stderr:
        print("STDERR:\n" + res.stderr)
    if res.returncode != 0:
        print(f"FAILED with return code: {res.returncode}")
        sys.exit(res.returncode)
    return res.stdout

def upload_packages():
    print(f"Uploading {FRONTEND_ZIP} and {BACKEND_TAR} to {REMOTE_HOST}:{REMOTE_DIR}/...")
    scp_cmd = [
        "scp",
        "-i", SSH_KEY,
        "-o", "StrictHostKeyChecking=no",
        FRONTEND_ZIP,
        BACKEND_TAR,
        f"{REMOTE_HOST}:{REMOTE_DIR}/"
    ]
    run_cmd(scp_cmd)

def deploy():
    print("==================================================")
    print("  DEPLOYING PETA-JKN RELEASE V31 TO PRODUCTION")
    print("  (Alur Lokasi Pasien, FKTP Selection & Validation)")
    print("==================================================")

    upload_packages()

    remote_script = """set -e
cd /home/solusiagrinusantara/peta-jkn

echo "=== STEP 1: BACKUP PREVIOUS STATE ==="
rm -rf backup_backend_pre_deploy_20261010_v30
cp -r backend backup_backend_pre_deploy_20261010_v30
rm -rf backup_frontend_pre_deploy_20261010_v30
cp -r frontend/dist backup_frontend_pre_deploy_20261010_v30

echo "=== STEP 2: UNPACK BACKEND V31 ==="
tar -xzf peta-jkn-backend-20261010-v31.tar.gz -C backend/
echo "Backend unpacked successfully."

echo "=== STEP 3: UNPACK FRONTEND V31 ==="
rm -rf frontend/dist/*
python3 -c "import zipfile; z = zipfile.ZipFile('peta-jkn-frontend-dist-20261010-v31.zip'); z.extractall('frontend/dist/'); print('Extracted', len(z.namelist()), 'files')"
ls -la frontend/dist
ls -la frontend/dist/assets

echo "=== STEP 4: REBUILD & RESTART BACKEND + FRONTEND (--no-deps) ==="
docker compose up -d --no-deps --build backend frontend

echo "=== STEP 5: VERIFY DOCKER STATUS & UPTIME ==="
sleep 5
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

echo "=== STEP 6: SMOKE TEST INTERNAL ENDPOINTS ==="
echo "Testing backend health..."
curl -s http://127.0.0.1:8009/api/health | python3 -m json.tool || curl -s http://127.0.0.1:8009/api/health
echo ""

echo "Testing frontend nginx healthz..."
curl -s -I http://127.0.0.1/healthz
echo ""

echo "Checking index.html asset references..."
curl -s -k https://127.0.0.1/ | grep -E "index-[a-zA-Z0-9_-]+\.(js|css)"
"""
    run_ssh(remote_script)
    print("\n==================================================")
    print("  DEPLOYMENT V31 TO REMOTE COMPLETED SUCCESSFULLY")
    print("==================================================")

if __name__ == "__main__":
    deploy()
