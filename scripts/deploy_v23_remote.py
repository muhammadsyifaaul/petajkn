import subprocess
import sys
import os

PROJECT_ROOT = r"C:\Users\Administrator\Documents\PROJECT PETA JKN"
FRONTEND_ZIP = os.path.join(PROJECT_ROOT, "deploy", "peta-jkn-frontend-dist-20261010-v23.zip")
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

def upload_bundle():
    print(f"Uploading {FRONTEND_ZIP} to {REMOTE_HOST}:{REMOTE_DIR}/...")
    scp_cmd = [
        "scp",
        "-i", SSH_KEY,
        "-o", "StrictHostKeyChecking=no",
        FRONTEND_ZIP,
        f"{REMOTE_HOST}:{REMOTE_DIR}/"
    ]
    run_cmd(scp_cmd)

def deploy():
    print("==================================================")
    print("  DEPLOYING PETA-JKN RELEASE V23 TO PRODUCTION")
    print("==================================================")

    upload_bundle()

    remote_script = """set -e
cd /home/solusiagrinusantara/peta-jkn
echo "Backing up current frontend dist..."
rm -rf backup_frontend_pre_deploy_20261010_v22
cp -r frontend/dist backup_frontend_pre_deploy_20261010_v22

echo "Unpacking v23 frontend..."
rm -rf frontend/dist/*
python3 -c "import zipfile; z = zipfile.ZipFile('peta-jkn-frontend-dist-20261010-v23.zip'); z.extractall('frontend/dist/'); print('Extracted', len(z.namelist()), 'files')"

echo "Listing frontend/dist:"
ls -la frontend/dist
echo "Listing frontend/dist/assets:"
ls -la frontend/dist/assets

echo "Restarting frontend container with --no-deps..."
docker compose up -d --no-deps --build frontend

echo "Docker status:"
docker ps --format "table {{.Names}}\\t{{.Status}}\\t{{.Ports}}"
"""
    run_ssh(remote_script)
    print("\nDeployment execution completed successfully.")

if __name__ == "__main__":
    deploy()
