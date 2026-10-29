#!/usr/bin/env bash
# ==============================================================================
# PETA-JKN Automated Cloud Deployment Script (Google Cloud Compute Engine)
# Target VM: web-server-peta-jkn (Debian / Ubuntu)
# ==============================================================================
set -e

CYAN='\033[0;36m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${CYAN}==================================================================${NC}"
echo -e "${CYAN}   PETA-JKN Production Deployment (Google Cloud Compute Engine)   ${NC}"
echo -e "${CYAN}==================================================================${NC}"

# 1. Check prerequisites
echo -e "\n${YELLOW}[1/5] Memeriksa dan memperbarui dependensi sistem Linux...${NC}"
sudo apt-get update -y
sudo apt-get install -y curl wget git tar ca-certificates gnupg lsb-release

# 2. Install Docker if not installed
echo -e "\n${YELLOW}[2/5] Memeriksa instalasi Docker Engine & Compose...${NC}"
if ! command -v docker &> /dev/null; then
    echo "Docker belum terdeteksi. Memulai instalasi otomatis Docker..."
    curl -fsSL https://get.docker.com -o /tmp/get-docker.sh
    sudo sh /tmp/get-docker.sh
    sudo usermod -aG docker "$USER" || true
    sudo systemctl enable docker
    sudo systemctl start docker
    echo -e "${GREEN}[OK] Docker Engine berhasil diinstal.${NC}"
else
    echo -e "${GREEN}[OK] Docker sudah terpasang: $(docker --version)${NC}"
fi

# Ensure docker compose is available
if ! docker compose version &> /dev/null; then
    echo "Memasang docker-compose-plugin..."
    sudo apt-get install -y docker-compose-plugin || true
fi

# 3. Locate project directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "$PROJECT_ROOT"

echo -e "\n${YELLOW}[3/5] Mengatur lingkungan kerja di: ${PROJECT_ROOT}${NC}"

# Check docker-compose.yml existence
if [ ! -f "docker-compose.yml" ]; then
    if [ -f "deploy/docker-compose.yml" ]; then
        cp deploy/docker-compose.yml docker-compose.yml
    else
        echo -e "${RED}[ERROR] File docker-compose.yml tidak ditemukan!${NC}"
        exit 1
    fi
fi

# 4. Stop previous containers and deploy
echo -e "\n${YELLOW}[4/5] Membangun dan menjalankan container (MongoDB, FastAPI, Nginx)...${NC}"
sudo docker compose down --remove-orphans || true
sudo docker compose build --no-cache
sudo docker compose up -d

# 5. Health Check Loop
echo -e "\n${YELLOW}[5/5] Melakukan pengujian kesiapan layanan (Health Check)...${NC}"
HEALTH_URL="http://127.0.0.1/api/health"
MAX_ATTEMPTS=30
ATTEMPT=1
IS_HEALTHY=false

while [ $ATTEMPT -le $MAX_ATTEMPTS ]; do
    HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" "$HEALTH_URL" || true)
    if [ "$HTTP_STATUS" = "200" ]; then
        IS_HEALTHY=true
        break
    fi
    echo -e "Menunggu backend dan database siap... (percobaan $ATTEMPT/$MAX_ATTEMPTS, status: $HTTP_STATUS)"
    sleep 2
    ATTEMPT=$((ATTEMPT + 1))
done

# Try fetching Google Cloud VM External IP
EXTERNAL_IP=$(curl -s -m 2 -H "Metadata-Flavor: Google" http://metadata.google.internal/computeMetadata/v1/instance/network-interfaces/0/access-configs/0/external-ip 2>/dev/null || true)
if [ -z "$EXTERNAL_IP" ]; then
    EXTERNAL_IP=$(curl -s -m 3 https://ifconfig.me 2>/dev/null || echo "IP-PUBLIK-SERVER")
fi

echo -e "\n${CYAN}==================================================================${NC}"
if [ "$IS_HEALTHY" = true ]; then
    echo -e "${GREEN}  SUCCESS: DEPLOYMENT PETA-JKN SELESAI & BERJALAN AKTIF!${NC}"
    echo -e "${CYAN}==================================================================${NC}"
    echo -e "Aplikasi Web (Frontend):   ${GREEN}http://${EXTERNAL_IP}/${NC}"
    echo -e "Diagnosa Kesehatan (API):  ${GREEN}http://${EXTERNAL_IP}/api/health${NC}"
    echo -e "Dokumentasi OpenAPI/Docs:  ${GREEN}http://${EXTERNAL_IP}:8009/docs${NC}"
    echo -e "\nCatatan: Pastikan firewall Google Cloud mengizinkan port 80 (HTTP) dan port 8009."
else
    echo -e "${RED}  PERINGATAN: Layanan belum mengembalikan status 200.${NC}"
    echo -e "Silakan periksa log container dengan perintah: ${YELLOW}sudo docker compose logs${NC}"
fi
echo -e "${CYAN}==================================================================${NC}"
