#!/usr/bin/env bash
set -euo pipefail

# Mert Engine — RunPod VDS otomatik baslangic scripti
REPO_DIR="${MERT_REPO_DIR:-/workspace/Repository}"
cd "$REPO_DIR"

if [ -f "video/otonom_daemon.py" ]; then
  nohup python3 video/otonom_daemon.py > /workspace/otonom_daemon.log 2>&1 &
  echo "otonom_daemon baslatildi (PID=$!)"
fi
