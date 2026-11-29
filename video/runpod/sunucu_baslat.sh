#!/usr/bin/env bash
# Wan2.1 API sunucusunu arka planda başlatır.
# Kullanım: bash /root/sunucu_baslat.sh
set -e

LOG=/tmp/server.log
PID_FILE=/tmp/server.pid
PORT=7860

# Zaten çalışıyor mu?
if [ -f "$PID_FILE" ] && kill -0 "$(cat $PID_FILE)" 2>/dev/null; then
    echo "[sunucu] Zaten çalışıyor (PID=$(cat $PID_FILE))"
    exit 0
fi

echo "[sunucu] Başlatılıyor -> log: $LOG"
export HF_HOME=/workspace/hf
export PYTHONPATH=/root:$PYTHONPATH

nohup /usr/local/bin/python3 /root/server.py \
    > "$LOG" 2>&1 &

echo $! > "$PID_FILE"
echo "[sunucu] PID=$!  port=$PORT"
echo "[sunucu] Yükleme ~90-120 saniye sürer. İzlemek için:"
echo "         tail -f $LOG"
echo "         curl http://localhost:$PORT/health"
