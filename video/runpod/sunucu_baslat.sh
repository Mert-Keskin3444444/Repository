#!/usr/bin/env bash
# Wan2.1 API sunucusunu baslatir.
# Pod her yeniden basladiginda bu script yeterli — pip kurar, kodu ceker, sunucuyu acar.
#
# Kullanim:
#   bash <(curl -fsSL "https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/claude/project-thread-gu5zbw/video/runpod/sunucu_baslat.sh")
# veya /workspace'e kopyalandiysa:
#   bash /workspace/video/runpod/sunucu_baslat.sh
#
# OTO-BASLAT (bir kez ayarla, her pod acilisinda calisssin):
#   RunPod pod ayarlarinda "Container Start Command" alani:
#   bash /workspace/video/runpod/sunucu_baslat.sh && sleep infinity

set -e

LOG=/tmp/server.log
PID_FILE=/tmp/server.pid
PORT=7860
SERVER_PY=/root/server.py
RAW_URL="https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod/server.py"

# Zaten calisiyor mu?
if [ -f "$PID_FILE" ] && kill -0 "$(cat $PID_FILE)" 2>/dev/null; then
    echo "[sunucu] Zaten calisiyor (PID=$(cat $PID_FILE))"
    exit 0
fi

# Gerekli paketleri kur (pod yeniden baslayin silinir)
echo "[sunucu] Paketler kuruluyor..."
# BUG-2 FIX: spandrel eksikti — hd60.py ESRGAN (upscale + 1080p) için gerekli
pip install -q fastapi "uvicorn[standard]" diffusers transformers accelerate peft opencv-python-headless spandrel

# Guncel server.py'i GitHub'dan cek
echo "[sunucu] server.py indiriliyor..."
curl -fsSL "$RAW_URL" -o "$SERVER_PY"

echo "[sunucu] Baslatiliyor -> log: $LOG"
export HF_HOME=/workspace/hf
export PYTHONPATH=/root:$PYTHONPATH

nohup /usr/local/bin/python3 "$SERVER_PY" > "$LOG" 2>&1 &

echo $! > "$PID_FILE"
echo "[sunucu] PID=$!  port=$PORT"
echo "[sunucu] Model yukleme ~3 dakika. Izlemek icin:"
echo "         tail -f $LOG"
echo "         curl http://localhost:$PORT/health"
echo ""
echo "[sunucu] *** OTO-BASLAT AYARI ***"
echo "         RunPod pod ayarlarinda Container Start Command:"
echo "         bash /workspace/video/runpod/sunucu_baslat.sh && sleep infinity"
