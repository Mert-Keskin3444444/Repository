#!/usr/bin/env bash
# Wan2.1 API sunucusunu başlatır.
# Pod her yeniden başladığında bu script yeterli — pip kurar, kodu çeker, sunucuyu açar.
# Kullanım:
#   bash <(curl -s "https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/claude/project-thread-gy27zb/video/runpod/sunucu_baslat.sh")
# veya /root/sunucu_baslat.sh olarak kopyalandıysa:
#   bash /root/sunucu_baslat.sh

set -e

LOG=/tmp/server.log
PID_FILE=/tmp/server.pid
PORT=7860
SERVER_PY=/root/server.py
RAW_URL="https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/claude/project-thread-gy27zb/video/runpod/server.py"

# Zaten çalışıyor mu?
if [ -f "$PID_FILE" ] && kill -0 "$(cat $PID_FILE)" 2>/dev/null; then
    echo "[sunucu] Zaten çalışıyor (PID=$(cat $PID_FILE))"
    exit 0
fi

# Gerekli paketleri kur (pod yeniden başlayınca silinir)
echo "[sunucu] Paketler kuruluyor..."
pip install -q fastapi "uvicorn[standard]" diffusers transformers accelerate

# Güncel server.py'ı GitHub'dan çek
echo "[sunucu] server.py indiriliyor..."
curl -fsSL "$RAW_URL" -o "$SERVER_PY"

echo "[sunucu] Başlatılıyor -> log: $LOG"
export HF_HOME=/workspace/hf
export PYTHONPATH=/root:$PYTHONPATH

nohup /usr/local/bin/python3 "$SERVER_PY" > "$LOG" 2>&1 &

echo $! > "$PID_FILE"
echo "[sunucu] PID=$!  port=$PORT"
echo "[sunucu] Model yükleme ~3 dakika. İzlemek için:"
echo "         tail -f $LOG"
echo "         curl http://localhost:$PORT/health"
