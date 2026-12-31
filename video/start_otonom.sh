#!/usr/bin/env bash
set +e

# Mert Engine — RunPod VDS otomatik kurulum ve baslangic scripti
REPO_URL="${MERT_REPO_URL:-https://github.com/Mert-Keskin3444444/Repository.git}"
REPO_BRANCH="${MERT_REPO_BRANCH:-feat/evrim-motoru}"
REPO_DIR="${MERT_REPO_DIR:-/workspace/Repository}"
mkdir -p /workspace/logs /workspace/queue /workspace/outputs

# 1) Repo yoksa klonla, varsa guncelle
LOG_DIR="${MERT_LOG_DIR:-/workspace/logs}"
klonla() { git clone --branch "$REPO_BRANCH" --single-branch "$REPO_URL" "$1" >> "$LOG_DIR/git_clone.log" 2>&1; }
guncelle() {
  # Önceki pod git çalışırken kapandıysa kilit dosyası ağ diskinde kalır: git bir daha hiç güncellemez, her açılış sessizce eski kodla üretirdi
  find "$REPO_DIR/.git" -name "*.lock" -type f -delete 2>/dev/null
  # Diskte kalmis yerel degisiklik guncellemeyi sessizce durdurup eski kodu calistirmasin (degisiklik stash'te durur)
  git -C "$REPO_DIR" -c user.name=pod -c user.email=pod@localhost stash || true
  # FETCH_HEAD: klon tek dalla alinmissa origin/<dal> referansi guncellenmez, eski kodda kalinir
  git -C "$REPO_DIR" fetch origin "$REPO_BRANCH" || return 1
  git -C "$REPO_DIR" checkout -B "$REPO_BRANCH" FETCH_HEAD && return 0
  rm -f "$REPO_DIR/.git/index"        # yarım yazılmış dizin: silinince yeniden kurulur
  git -C "$REPO_DIR" checkout -f -B "$REPO_BRANCH" FETCH_HEAD
}
KOD_GUNCEL=0
for bekle in 3 6 12 0; do
  if [ ! -d "$REPO_DIR/.git" ]; then klonla "$REPO_DIR"; else guncelle > "$LOG_DIR/git_pull.log" 2>&1; fi && { KOD_GUNCEL=1; break; }
  sleep "${MERT_BEKLE_SN:-$bekle}"
done
# Depo onarılamayacak kadar bozulmuşsa yenisi iner, eskisi yanında durur
if [ "$KOD_GUNCEL" = 0 ] && [ -d "$REPO_DIR/.git" ] && rm -rf "$REPO_DIR.yeni" && klonla "$REPO_DIR.yeni"; then
  rm -rf "$REPO_DIR.eski"
  mv "$REPO_DIR" "$REPO_DIR.eski" && mv "$REPO_DIR.yeni" "$REPO_DIR" && KOD_GUNCEL=1
fi
[ "$KOD_GUNCEL" = 1 ] || export MERT_KOD_ESKI=1       # daemon bunu videonun haberine yazar

cd "$REPO_DIR"

# 2) :8080 FastAPI/uvicorn ve ffmpeg/ffprobe eksikse kur
if ! python3 -c "import fastapi, uvicorn" >/dev/null 2>&1; then
  pip install -q fastapi uvicorn > /workspace/logs/pip_api.log 2>&1 || true
fi
if ! python3 -c "import numpy" >/dev/null 2>&1; then
  pip install -q numpy > /workspace/logs/pip_numpy.log 2>&1 || true
fi
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
  (apt-get update -qq && apt-get install -y -qq ffmpeg) > /workspace/logs/apt_ffmpeg.log 2>&1 || true
fi

# 3) :8080 video sunucusunu baslat. Adres herkese acik oldugu icin log klasoru buradan servis EDILMEZ.
if [ -f "docs/deploy/vds_server.py" ]; then
  nohup bash -c '
    until QUEUE_DB=/workspace/queue/jobs.db OUTPUT_DIR=/workspace/outputs \
      python3 -m uvicorn vds_server:app --app-dir "'"$REPO_DIR"'/docs/deploy" --host 0.0.0.0 --port 8080 --no-access-log; do
      sleep 15
    done
  ' > /workspace/logs/vds_server.log 2>&1 &
  echo "vds_server (:8080) baslatildi (PID=$!)"
fi

# 3b) Opsiyonel Wan 2.1 -> Wan 2.2 gocu (yalnizca MERT_MIGRATE_WAN22=1 ise)
if [ "${MERT_MIGRATE_WAN22:-0}" = "1" ] && [ -f "video/download_wan22.py" ]; then
  nohup bash -c '
    rm -rf /workspace/hf/hub/models--Wan-AI--Wan2.1-*
    HF_HOME=/workspace/hf PYTHONUNBUFFERED=1 python3 video/download_wan22.py
  ' > /workspace/logs/wan22_dl.log 2>&1 &
  echo "wan22 migration baslatildi (PID=$!)"
fi

# 4) Otonom kuyruk daemon'ini baslat
if [ -f "video/otonom_daemon.py" ]; then
  # Onceki acilisin logu teshis icin kalsin
  [ -s /workspace/logs/otonom_daemon.log ] && mv -f /workspace/logs/otonom_daemon.log /workspace/logs/otonom_daemon.onceki.log
  # Daemon çökerse yeniden başlat: podu boşta kapatan tek şey odur. Temiz çıkış (0) = pod kapatıldı.
  # Üst üste dört kez bir dakika bile çalışamadıysa açılamıyordur: neden Mert'e yazılır, pod kapanır.
  nohup bash -c '
    dusme=0
    while t0=$SECONDS; ! PYTHONUNBUFFERED=1 python3 video/otonom_daemon.py; do
      if [ $((SECONDS - t0)) -lt 60 ]; then dusme=$((dusme + 1)); else dusme=0; fi
      if [ "$dusme" -ge 4 ]; then python3 video/pod_acilamadi.py "$0" && break; dusme=0; fi
      echo "[start] daemon coktu, 15 sn sonra yeniden baslatiliyor"
      sleep "${MERT_BEKLE_SN:-15}"
    done
  ' /workspace/logs/otonom_daemon.log > /workspace/logs/otonom_daemon.log 2>&1 &
  echo "otonom_daemon baslatildi (PID=$!)"
fi

if [ "${MERT_FOREGROUND:-1}" = "1" ]; then
  exec sleep infinity
fi
