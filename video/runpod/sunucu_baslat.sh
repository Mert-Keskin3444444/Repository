#!/usr/bin/env bash
# Wan2.1 API sunucusunu baslatir.
# Pod her yeniden basladiginda bu script yeterli.
# venv /workspace/envs/video/ varsa pip kurmaz (~2 dk tasarruf).
#
# Kullanim:
#   bash <(curl -fsSL "https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod/sunucu_baslat.sh")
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
VENV_PY=/workspace/envs/video/bin/python

T_BASLANGIC=$(date +%s%3N)
echo "[sunucu] $(date -u +%FT%TZ) baslatiliyor..."

# Zaten calisiyor mu?
if [ -f "$PID_FILE" ] && kill -0 "$(cat $PID_FILE)" 2>/dev/null; then
    echo "[sunucu] Zaten calisiyor (PID=$(cat $PID_FILE))"
    exit 0
fi

# --- Paket kontrolu ---
# /workspace venv varsa pip atlanir (~2 dk tasarruf).
# venv yoksa (kurulum.sh hic calistirilmadiysa) yedek pip calisiyor.
if [ -x "$VENV_PY" ]; then
    PYTHON="$VENV_PY"
    T_PKG=$(date +%s%3N)
    echo "[sunucu] venv hazir: $PYTHON  (pip atlanıyor, tasarruf ~2 dk)"
else
    echo "[UYARI] /workspace/envs/video/ bulunamadi — kurulum.sh hic calistirilmadi mi?"
    echo "[sunucu] Yedek: pip ile paket kurulumu (uzun surebilir)..."
    pip install -q fastapi "uvicorn[standard]" diffusers transformers accelerate peft opencv-python-headless
    PYTHON=/usr/local/bin/python3
    T_PKG=$(date +%s%3N)
    echo "[sunucu] pip bitti: $((T_PKG - T_BASLANGIC)) ms"
fi

# --- server.py hazirla ---
# Volume'da guncel server.py varsa kopyala (~10x hizli); yoksa GitHub'dan indir.
LOCAL_SRV=/workspace/video/runpod/server.py
if [ -f "$LOCAL_SRV" ]; then
    cp "$LOCAL_SRV" "$SERVER_PY"
    echo "[sunucu] server.py volume'dan kopyalandi"
else
    echo "[sunucu] server.py indiriliyor (main)..."
    curl -fsSL "$RAW_URL" -o "$SERVER_PY"
fi

T_SRV=$(date +%s%3N)
echo "[sunucu] On adimlar: $((T_SRV - T_BASLANGIC)) ms"

# --- Baslatma ---
export HF_HOME=/workspace/hf
export PYTHONPATH=/root:$PYTHONPATH
# mmap ile yukleme icin fiziksel adres araligini genislet
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

echo "[sunucu] Baslatiliyor -> log: $LOG"
nohup "$PYTHON" "$SERVER_PY" > "$LOG" 2>&1 &

echo $! > "$PID_FILE"
echo "[sunucu] PID=$!  port=$PORT"
echo "[sunucu] On adimlar: $((T_SRV - T_BASLANGIC)) ms  model yukleme ~2-3 dk  izle:"
echo "         tail -f $LOG"
echo "         curl http://localhost:$PORT/health"
echo ""
echo "[sunucu] *** OTO-BASLAT AYARI ***"
echo "         RunPod pod ayarlarinda Container Start Command:"
echo "         bash /workspace/video/runpod/sunucu_baslat.sh && sleep infinity"
