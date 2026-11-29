#!/usr/bin/env bash
# Wan2.1 API sunucusunu baslatir.
# Pod her yeniden basladiginda bu script yeterli.
#
# Kullanim:
#   bash /workspace/video/runpod/sunucu_baslat.sh
# veya tek satirda:
#   bash <(curl -fsSL "https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod/sunucu_baslat.sh")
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
LOCAL_SRV=/workspace/video/runpod/server.py
T_BASLANGIC=$(date +%s%3N)

# Zaten calisiyor mu?
if [ -f "$PID_FILE" ] && kill -0 "$(cat $PID_FILE)" 2>/dev/null; then
    echo "[sunucu] Zaten calisiyor (PID=$(cat $PID_FILE))"
    exit 0
fi

# --- Python yolu belirle ---
VENV_PY=/workspace/envs/video/bin/python

if [ -x "$VENV_PY" ]; then
    echo "[sunucu] Kalici venv bulundu: $VENV_PY"
    # Sunucu bagimliliklari venv'de var mi? (venv --system-site-packages ama sistem pip durabilir)
    if ! "$VENV_PY" -c "import fastapi, uvicorn, multipart" 2>/dev/null; then
        echo "[sunucu] Venv'de sunucu paketleri eksik, kuruluyor..."
        "$VENV_PY" -m pip install -q fastapi "uvicorn[standard]" python-multipart
    fi
    PYTHON="$VENV_PY"
    echo "[sunucu] venv hazir, pip atlanıyor  ($(( $(date +%s%3N) - T_BASLANGIC )) ms)"
else
    echo "[UYARI] /workspace/envs/video/ bulunamadi — pip ile kuruluyor (~2 dk)"
    pip install -q fastapi "uvicorn[standard]" diffusers transformers accelerate \
        peft opencv-python-headless spandrel python-multipart \
        Pillow imageio imageio-ffmpeg numpy
    PYTHON=/usr/local/bin/python3
    echo "[sunucu] pip kurulum bitti  ($(( $(date +%s%3N) - T_BASLANGIC )) ms)"
fi

# --- server.py al: once GitHub main'i dene, ag hatasi varsa volume kopyasina dus ---
T_CURL=$(date +%s%3N)
echo "[sunucu] server.py indiriliyor..."
if curl -fsSL --max-time 30 "$RAW_URL" -o "$SERVER_PY" 2>/dev/null; then
    echo "[sunucu] server.py guncellendi (GitHub main)  ($(( $(date +%s%3N) - T_CURL )) ms)"
elif [ -f "$LOCAL_SRV" ]; then
    cp "$LOCAL_SRV" "$SERVER_PY"
    echo "[UYARI] GitHub erisilemedi, volume kopyasi kullanildi: $LOCAL_SRV"
else
    echo "[HATA] server.py alinamadi: ag hatasi ve volume kopyasi da yok ($LOCAL_SRV)"
    exit 1
fi

# --- Ortam degiskenleri ---
export HF_HOME=/workspace/hf
export PYTHONPATH=/root:$PYTHONPATH
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

echo "[sunucu] On adimlar toplam: $(( $(date +%s%3N) - T_BASLANGIC )) ms"
echo "[sunucu] Baslatiliyor -> log: $LOG"

nohup "$PYTHON" "$SERVER_PY" > "$LOG" 2>&1 &

echo $! > "$PID_FILE"
echo "[sunucu] PID=$!  port=$PORT"
echo "[sunucu] Model yukleme ~1-2 dk. Izlemek icin:"
echo "         tail -f $LOG"
echo "         curl http://localhost:$PORT/health"
echo ""
echo "[sunucu] *** OTO-BASLAT AYARI ***"
echo "         RunPod pod ayarlarinda Container Start Command:"
echo "         bash /workspace/video/runpod/sunucu_baslat.sh && sleep infinity"
