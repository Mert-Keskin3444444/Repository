#!/usr/bin/env bash
# Pod her boot'ta otomatik calisir.
# RunPod pod startup komutu (zaten ayarli):
#   bash <(curl -fsSL "https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/claude/project-thread-gy27zb/video/runpod/on_start.sh")

set -e

BRANCH="claude/project-thread-gy27zb"
BASE="https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/${BRANCH}/video/runpod"
SCRIPT=/root/sunucu_baslat.sh

echo "[on_start] Sunucu baslama scripti indiriliyor..."
curl -fsSL "${BASE}/sunucu_baslat.sh" -o "$SCRIPT"
chmod +x "$SCRIPT"

echo "[on_start] Sunucu baslatiliyor..."
bash "$SCRIPT"

# Container main process'i canli tut, yoksa RunPod surekli yeniden baslatir
exec sleep infinity
