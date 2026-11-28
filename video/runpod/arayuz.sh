#!/usr/bin/env bash
# Web arayüzünü başlatır (arka planda). RunPod > Connect > HTTP Service [Port 7860]
source /workspace/video/ortam.sh >/dev/null
pkill -f '[v]ideo/app.py' 2>/dev/null
HF_HUB_OFFLINE=1 nohup /workspace/envs/video/bin/python /workspace/video/app.py > /workspace/logs/arayuz.log 2>&1 &
echo "Arayüz açılıyor (~3 dk). Günlük: /workspace/logs/arayuz.log"
