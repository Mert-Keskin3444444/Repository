#!/usr/bin/env bash
set -euo pipefail

# Mert Engine — RunPod VDS otomatik baslangic scripti
REPO_DIR="${MERT_REPO_DIR:-/workspace/Repository}"
mkdir -p /workspace/logs

if [ -d "$REPO_DIR/.git" ]; then
  git -C "$REPO_DIR" pull --ff-only >/workspace/logs/git_pull.log 2>&1 || true
fi

if [ -d "$REPO_DIR" ]; then
  cd "$REPO_DIR"
fi

# 1) :8080 render API sunucusunu baslat (varsa)
if ! ss -ltn 2>/dev/null | grep -q ':8080 '; then
  if [ -f "docs/deploy/vds_server.py" ] && command -v uvicorn >/dev/null 2>&1; then
    nohup uvicorn docs.deploy.vds_server:app --host 0.0.0.0 --port 8080 > /workspace/logs/vds_server.log 2>&1 &
    echo "vds_server (:8080) baslatildi (PID=$!)"
  elif [ -f "/workspace/video/arayuz.sh" ]; then
    nohup bash /workspace/video/arayuz.sh > /workspace/logs/arayuz_boot.log 2>&1 &
    echo "arayuz.sh baslatildi (PID=$!)"
  else
    echo "UYARI: :8080 vds_server veya /workspace/video/arayuz.sh bulunamadi"
  fi
fi

# 2) Otonom kuyruk daemon'ini baslat
if [ -f "video/otonom_daemon.py" ]; then
  nohup python3 video/otonom_daemon.py > /workspace/logs/otonom_daemon.log 2>&1 &
  echo "otonom_daemon baslatildi (PID=$!)"
fi
