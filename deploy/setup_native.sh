#!/usr/bin/env bash
# ==============================================================================
# PETA-JKN Native Linux Systemd Deployment Script (Non-Docker Alternative)
# Target: Ubuntu 22.04 / 24.04 / Debian 12 on GCP Compute Engine
# ==============================================================================
set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo -e "${CYAN}==================================================================${NC}"
echo -e "${CYAN}      PETA-JKN Native Systemd & Nginx Deployment Setup            ${NC}"
echo -e "${CYAN}==================================================================${NC}"

# 1. Update and install packages
echo -e "\n${YELLOW}[1/6] Menginstal Nginx, Python 3 venv, curl, dan MongoDB...${NC}"
sudo apt-get update -y
sudo apt-get install -y python3 python3-pip python3-venv nginx curl gnupg

# Check/Install MongoDB if not running
if ! systemctl is-active --quiet mongod; then
    echo "Memasang MongoDB Community Edition..."
    curl -fsSL https://www.mongodb.org/static/pgp/server-7.0.asc | sudo gpg -o /usr/share/keyrings/mongodb-server-7.0.gpg --dearmor --yes
    echo "deb [ arch=amd64,arm64 signed-by=/usr/share/keyrings/mongodb-server-7.0.gpg ] https://repo.mongodb.org/apt/ubuntu $(lsb_release -cs)/mongodb-org/7.0 multiverse" | sudo tee /etc/apt/sources.list.d/mongodb-org-7.0.list || true
    sudo apt-get update -y || true
    sudo apt-get install -y mongodb-org || sudo apt-get install -y mongodb
    sudo systemctl daemon-reload
    sudo systemctl enable mongod || sudo systemctl enable mongodb
    sudo systemctl start mongod || sudo systemctl start mongodb
fi

# 2. Paths
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "$PROJECT_ROOT"

# 3. Setup Python Virtual Environment
echo -e "\n${YELLOW}[2/6] Menyiapkan Python Virtual Environment untuk Backend...${NC}"
python3 -m venv "$PROJECT_ROOT/backend/venv"
source "$PROJECT_ROOT/backend/venv/bin/activate"
pip install --upgrade pip
pip install -r "$PROJECT_ROOT/backend/requirements.txt"

# 4. Seed Database
echo -e "\n${YELLOW}[3/6] Mengisi data awal MongoDB (Kudus faskes & index)...${NC}"
cd "$PROJECT_ROOT/backend"
python seed_data.py
cd "$PROJECT_ROOT"

# 5. Setup Systemd Service for Backend
echo -e "\n${YELLOW}[4/6] Mengonfigurasi Systemd service untuk FastAPI...${NC}"
CURRENT_USER="$USER"
cat << EOF | sudo tee /etc/systemd/system/peta-jkn-backend.service
[Unit]
Description=PETA-JKN FastAPI Backend Service
After=network.target mongod.service

[Service]
User=$CURRENT_USER
WorkingDirectory=$PROJECT_ROOT/backend
Environment="PATH=$PROJECT_ROOT/backend/venv/bin:/usr/local/bin:/usr/bin:/bin"
Environment="HOST=0.0.0.0"
Environment="PORT=8009"
Environment="MONGODB_URI=mongodb://127.0.0.1:27017"
Environment="MONGODB_DB_NAME=peta_jkn_db"
Environment="GOOGLE_MAPS_API_KEY=AIzaSyDqvjkWu1aSovGLNSDLQAF-4GojXXRIoOk"
ExecStart=$PROJECT_ROOT/backend/venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8009
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable peta-jkn-backend
sudo systemctl restart peta-jkn-backend

# 6. Configure Nginx
echo -e "\n${YELLOW}[5/6] Mengonfigurasi Nginx Web Server...${NC}"
cat << 'EOF' | sudo tee /etc/nginx/sites-available/peta-jkn
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    server_name _;

    client_max_body_size 20M;

    # Gzip
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_types text/plain text/css text/javascript application/json application/javascript image/svg+xml;

    # Frontend Single Page App
    location / {
        root __FRONTEND_DIST__;
        index index.html;
        try_files $uri $uri/ /index.html;
    }

    # Backend API Reverse Proxy
    location /api/ {
        proxy_pass http://127.0.0.1:8009/api/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF

sudo sed -i "s|__FRONTEND_DIST__|$PROJECT_ROOT/frontend/dist|g" /etc/nginx/sites-available/peta-jkn
sudo rm -f /etc/nginx/sites-enabled/default
sudo ln -sf /etc/nginx/sites-available/peta-jkn /etc/nginx/sites-enabled/peta-jkn
sudo nginx -t
sudo systemctl restart nginx

# 7. Verification
echo -e "\n${YELLOW}[6/6] Verifikasi Layanan...${NC}"
sleep 3
EXTERNAL_IP=$(curl -s -m 2 -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/network-interfaces/0/access-configs/0/external-ip 2>/dev/null || true)
if [ -z "$EXTERNAL_IP" ]; then
    EXTERNAL_IP=$(curl -s -m 3 https://ifconfig.me 2>/dev/null || echo "IP-PUBLIK-SERVER")
fi

echo -e "\n${GREEN}==================================================================${NC}"
echo -e "${GREEN}   DEPLOYMENT NATIVE PETA-JKN SELESAI & AKTIF!                    ${NC}"
echo -e "${GREEN}==================================================================${NC}"
echo -e "Frontend Web:     ${CYAN}http://${EXTERNAL_IP}/${NC}"
echo -e "Backend Health:   ${CYAN}http://${EXTERNAL_IP}/api/health${NC}"
echo -e "API Docs:         ${CYAN}http://${EXTERNAL_IP}:8009/docs${NC}"
echo -e "${GREEN}==================================================================${NC}"
