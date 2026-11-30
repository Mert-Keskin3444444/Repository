#!/usr/bin/env bash
# Wan2.1 API sunucusunu baslatir.
# Pod her yeniden basladiginda bu script yeterli — pip kurar, kodu ceker, sunucuyu acar.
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

# Zaten calisiyor mu?
if [ -f "$PID_FILE" ] && kill -0 "$(cat $PID_FILE)" 2>/dev/null; then
    echo "[sunucu] Zaten calisiyor (PID=$(cat $PID_FILE))"
    exit 0
fi

# Gerekli paketleri kur (pod yeniden baslayin silinir)
echo "[sunucu] Paketler kuruluyor..."
# BUG-2 FIX: spandrel — hd60.py ESRGAN icin
# BUG-10 FIX: python-multipart eksikti — FastAPI Form/File "Form data requires python-multipart" hatasiyla
#             sunucu acilista cokuyordu. imageio + imageio-ffmpeg (generate.py), Pillow (PIL) eklendi.
pip install -q fastapi "uvicorn[standard]" diffusers transformers accelerate peft \
    opencv-python-headless spandrel \
    python-multipart Pillow imageio imageio-ffmpeg numpy

# Guncel server.py'i GitHub'dan cek
echo "[sunucu] server.py indiriliyor..."
curl -fsSL "$RAW_URL" -o "$SERVER_PY"

# QC kapisi modulu
QC_URL="https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod/qc_kapisi.py"
echo "[sunucu] qc_kapisi.py indiriliyor..."
curl -fsSL "$QC_URL" -o "/workspace/video/qc_kapisi.py"

echo "[sunucu] Baslatiliyor -> log: $LOG"
export HF_HOME=/workspace/hf
export PYTHONPATH=/root:$PYTHONPATH
# GPU bellek parçalanmasını önler; OOM riskini düşürür
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

# BUG-8 FIX: Paralel pod acilistaki /workspace/hf yarisini onle.
# Modeller cachede varsa Python atlayacak (salt okunur, guvenli).
# Yoksa: flock ile tek pod indiriyor, digerleri bekliyor (maks 10 dk).
mkdir -p "$HF_HOME"
(
  flock -x -w 600 9
  python3 -c "
import os, sys
os.environ['HF_HOME'] = '/workspace/hf'
# BUG-FIX: HuggingFace önbellek yapısı hub/ alt dizini altında
m1b3 = '/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-1.3B-Diffusers'
m14b = '/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-14B-Diffusers'
if os.path.isdir(m1b3) or os.path.isdir(m14b):
    print('[sunucu] Model cache tamam, on indirme atlanıyor.')
    sys.exit(0)
try:
    from huggingface_hub import snapshot_download
    print('[sunucu] 1.3B modeli ilk kez indiriliyor (lock altinda)...')
    snapshot_download('Wan-AI/Wan2.1-T2V-1.3B-Diffusers')
    print('[sunucu] Indirme tamamlandi.')
except Exception as e:
    print(f'[sunucu] On indirme basarisiz (sunucu yine baslar): {e}', file=sys.stderr)
" 2>&1
) 9>"$HF_HOME/.download.lock"

nohup /usr/local/bin/python3 "$SERVER_PY" > "$LOG" 2>&1 &

echo $! > "$PID_FILE"
echo "[sunucu] PID=$!  port=$PORT"
echo "[sunucu] Model yukleme ~3 dakika. Izlemek icin:"
echo "         tail -f $LOG"

# Sunucunun gercekten ayaga kalktigini dogrula (maks 5 dakika bekle)
echo "[sunucu] /health bekleniyor (maks 300s)..."
for i in $(seq 1 60); do
    sleep 5
    STATUS=$(curl -sf "http://localhost:$PORT/health" 2>/dev/null || true)
    if echo "$STATUS" | grep -q '"status"'; then
        MODEL=$(echo "$STATUS" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('model','?'))" 2>/dev/null || echo "?")
        echo "[sunucu] HAZIR  model=$MODEL  (${i}x5s gecti)"
        break
    fi
    if [ $i -eq 60 ]; then
        echo "[sunucu] HATA: 300 saniyede /health yanit vermedi. Son log satırlari:"
        tail -20 "$LOG"
        exit 1
    fi
done

echo ""
echo "[sunucu] *** OTO-BASLAT AYARI ***"
echo "         RunPod pod ayarlarinda Container Start Command:"
echo "         bash /workspace/video/runpod/sunucu_baslat.sh && sleep infinity"
