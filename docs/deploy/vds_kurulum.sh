#!/usr/bin/env bash
# VDS kurulum scripti — Debian/Ubuntu tabanlı sistemler için
# Kullanım: bash vds_kurulum.sh
# Ortam: Hetzner CX22 / Contabo / Oracle Always Free (Ubuntu 22.04+)
set -euo pipefail

REPO_URL="https://github.com/Mert-Keskin3444444/Repository"
BRANCH="feat/evrim-motoru"       # güncel kod bu dalda
APP_DIR="/opt/reymantis"
DATA_DIR="/data/reymantis"
SERVICE_USER="reymantis"

log() { echo "[$(date +%T)] $*"; }

log "=== VDS Hibrit Mimari Kurulumu ==="

# --- 1. Sistem paketleri ---
log "1) Sistem paketleri kuruluyor..."
apt-get update -q
apt-get install -y -q \
  git curl wget python3 python3-pip python3-venv \
  nginx ffmpeg sqlite3 jq \
  certbot python3-certbot-nginx

# --- 2. Docker ---
if ! command -v docker &>/dev/null; then
  log "2) Docker kuruluyor..."
  curl -fsSL https://get.docker.com | sh
  systemctl enable --now docker
else
  log "2) Docker zaten kurulu: $(docker --version)"
fi

# --- 3. Uygulama kullanıcısı ---
log "3) Uygulama kullanıcısı oluşturuluyor: $SERVICE_USER"
id "$SERVICE_USER" &>/dev/null || useradd -r -m -s /bin/bash "$SERVICE_USER"
usermod -aG docker "$SERVICE_USER" || true

# --- 4. Dizinler ---
log "4) Dizinler hazırlanıyor..."
mkdir -p "$APP_DIR" "$DATA_DIR/outputs" "$DATA_DIR/queue" /var/log/reymantis
chown -R "$SERVICE_USER:$SERVICE_USER" "$APP_DIR" "$DATA_DIR" /var/log/reymantis

# --- 5. Repo klon ---
log "5) Repo klonlanıyor..."
if [ -d "$APP_DIR/.git" ]; then
  sudo -u "$SERVICE_USER" git -C "$APP_DIR" pull --ff-only
else
  sudo -u "$SERVICE_USER" git clone --branch "$BRANCH" --depth 1 "$REPO_URL" "$APP_DIR"
fi

# --- 6. Python sanal ortam ---
log "6) Python ortamı kurulıyor..."
sudo -u "$SERVICE_USER" python3 -m venv "$APP_DIR/venv"
sudo -u "$SERVICE_USER" "$APP_DIR/venv/bin/pip" install -q --upgrade pip
sudo -u "$SERVICE_USER" "$APP_DIR/venv/bin/pip" install -q \
  fastapi "uvicorn[standard]" gradio \
  httpx aiofiles python-multipart pydantic \
  deep_translator schedule

# --- 7. .env dosyası ---
log "7) .env şablonu oluşturuluyor (doldurun)..."
ENV_FILE="$APP_DIR/.env"
if [ ! -f "$ENV_FILE" ]; then
  cat > "$ENV_FILE" <<'EOF'
# RunPod kimlik bilgileri
RUNPOD_API_KEY=your_runpod_api_key_here
RUNPOD_POD_ID=your_pod_id_here

# GPU arka ucu: runpod_pod | runpod_serverless | local
GPU_BACKEND=runpod_pod

# RunPod Serverless (ileride, GPU_BACKEND=runpod_serverless iken aktif)
RUNPOD_ENDPOINT_ID=

# Webhook güvenlik anahtarı (rastgele uzun string)
WEBHOOK_SECRET=change_me_to_random_secret

# Çıktı dizini
OUTPUT_DIR=/data/reymantis/outputs
QUEUE_DB=/data/reymantis/queue/jobs.db
EOF
  chown "$SERVICE_USER:$SERVICE_USER" "$ENV_FILE"
  chmod 600 "$ENV_FILE"
  log "  → $ENV_FILE oluşturuldu. Doldurmayı unutmayın!"
else
  log "  → $ENV_FILE zaten var, atlandı."
fi

# --- 8. systemd servis dosyaları ---
log "8) systemd servis dosyaları kopyalanıyor..."
cp "$APP_DIR/docs/deploy/reymantis-api.service"        /etc/systemd/system/
cp "$APP_DIR/docs/deploy/reymantis-dispatcher.service" /etc/systemd/system/
systemctl daemon-reload
systemctl enable reymantis-api reymantis-dispatcher

# --- 9. nginx ---
log "9) nginx yapılandırması..."
cp "$APP_DIR/docs/deploy/nginx_vds.conf" /etc/nginx/sites-available/reymantis
ln -sf /etc/nginx/sites-available/reymantis /etc/nginx/sites-enabled/reymantis
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

# --- 10. Servisleri başlat ---
log "10) Servisler başlatılıyor..."
systemctl start reymantis-api reymantis-dispatcher

log ""
log "=== KURULUM TAMAMLANDI ==="
log "API  : http://localhost:8000/health"
log "UI   : http://localhost:7860"
log "Logs : journalctl -u reymantis-api -f"
log ""
log "YAPILACAKLAR:"
log "  1. $ENV_FILE dosyasını doldurun (RUNPOD_API_KEY, RUNPOD_POD_ID, WEBHOOK_SECRET)"
log "  2. DNS'i bu VDS IP'ye yönlendirin"
log "  3. TLS için: certbot --nginx -d yourdomain.com"
log "  4. systemctl restart reymantis-api reymantis-dispatcher"
