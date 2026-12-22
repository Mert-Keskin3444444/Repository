#!/usr/bin/env bash
set +e

# Mert Engine — RunPod VDS otomatik kurulum ve baslangic scripti
REPO_URL="https://github.com/Mert-Keskin3444444/Repository.git"
REPO_BRANCH="${MERT_REPO_BRANCH:-feat/evrim-motoru}"
REPO_DIR="${MERT_REPO_DIR:-/workspace/Repository}"
mkdir -p /workspace/logs /workspace/queue /workspace/outputs

# 1) Repo yoksa klonla, varsa guncelle
if [ ! -d "$REPO_DIR/.git" ]; then
  git clone --branch "$REPO_BRANCH" --single-branch "$REPO_URL" "$REPO_DIR" > /workspace/logs/git_clone.log 2>&1 || true
else
  # Diskte kalmis yerel degisiklik guncellemeyi sessizce durdurup eski kodu calistirmasin (degisiklik stash'te durur)
  git -C "$REPO_DIR" -c user.name=pod -c user.email=pod@localhost stash > /workspace/logs/git_pull.log 2>&1 || true
  # FETCH_HEAD: klon tek dalla alinmissa origin/<dal> referansi guncellenmez, eski kodda kalinir
  (git -C "$REPO_DIR" fetch origin "$REPO_BRANCH" && git -C "$REPO_DIR" checkout -B "$REPO_BRANCH" FETCH_HEAD) >> /workspace/logs/git_pull.log 2>&1 || true
fi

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
  nohup bash -c '
    until PYTHONUNBUFFERED=1 python3 video/otonom_daemon.py; do
      echo "[start] daemon coktu, 15 sn sonra yeniden baslatiliyor"
      sleep 15
    done
  ' > /workspace/logs/otonom_daemon.log 2>&1 &
  echo "otonom_daemon baslatildi (PID=$!)"
fi

if [ "${MERT_FOREGROUND:-1}" = "1" ]; then
  exec sleep infinity
fi
