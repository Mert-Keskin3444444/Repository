#!/usr/bin/env bash
# Dudak senkronu (LatentSync 1.6)
# Kullanım: lipsync.sh video.mp4 ses.wav cikti.mp4
set -euo pipefail

V=$(realpath "$1")
A=$(realpath "$2")
O=$(realpath -m "${3:-/root/outputs/lipsync.mp4}")

LATENTSYNC_DIR=/workspace/apps/LatentSync
VENV=/workspace/envs/latentsync
CONFIG=$LATENTSYNC_DIR/configs/unet/stage2_512.yaml
CKPT=$LATENTSYNC_DIR/checkpoints/latentsync_unet.pt
WHISPER=$LATENTSYNC_DIR/checkpoints/whisper/tiny.pt

# --- Kurulum kontrolü: anlamlı hata mesajı ---
if [ ! -f "$CKPT" ] || [ ! -f "$WHISPER" ] || [ ! -x "$VENV/bin/python" ]; then
    echo "[HATA] LatentSync kurulu değil."
    [ ! -f "$CKPT" ]    && echo "  Eksik: $CKPT"
    [ ! -f "$WHISPER" ] && echo "  Eksik: $WHISPER"
    [ ! -x "$VENV/bin/python" ] && echo "  Eksik: $VENV/bin/python"
    echo "  Çözüm: bash /workspace/video/latentsync_kurulum.sh"
    exit 1
fi

export HF_HOME=/workspace/hf
mkdir -p "$(dirname "$O")"

echo "[lipsync] Video  : $V"
echo "[lipsync] Ses    : $A"
echo "[lipsync] Çıktı  : $O"
echo "[lipsync] Model  : $CKPT"

# 1080p için: LatentSync yüz kırpma tabanlı çalışır (512px face crop).
# Yüksek çözünürlüklü video için önce 720p'ye küçült, işle, ardından geri büyüt.
ORIG_H=$(ffprobe -v quiet -select_streams v:0 \
    -show_entries stream=height -of csv=p=0 "$V" 2>/dev/null || echo 0)
ORIG_W=$(ffprobe -v quiet -select_streams v:0 \
    -show_entries stream=width  -of csv=p=0 "$V" 2>/dev/null || echo 0)

USE_PRESCALE=false
TMP_IN=""
TMP_OUT=""

if [ "$ORIG_H" -gt 720 ] 2>/dev/null; then
    USE_PRESCALE=true
    TMP_IN=$(mktemp /tmp/ls_in_XXXX.mp4)
    TMP_OUT=$(mktemp /tmp/ls_out_XXXX.mp4)
    trap 'rm -f "$TMP_IN" "$TMP_OUT"' EXIT
    echo "[lipsync] 1080p+ tespit edildi (${ORIG_W}x${ORIG_H}), LatentSync için 720p'ye ön ölçekleme..."
    ffmpeg -y -i "$V" -vf "scale=-2:720" -c:v libx264 -crf 18 -loglevel quiet "$TMP_IN"
    PROC_IN="$TMP_IN"
    PROC_OUT="$TMP_OUT"
else
    PROC_IN="$V"
    PROC_OUT="$O"
fi

cd "$LATENTSYNC_DIR"
"$VENV/bin/python" -m scripts.inference \
    --unet_config_path "$CONFIG" \
    --inference_ckpt_path "$CKPT" \
    --inference_steps 25 \
    --guidance_scale 2.0 \
    --enable_deepcache \
    --video_path "$PROC_IN" \
    --audio_path "$A" \
    --video_out_path "$PROC_OUT"

# 1080p ise işlenmiş çıktıyı geri büyüt
if [ "$USE_PRESCALE" = true ]; then
    echo "[lipsync] Çıktı ${ORIG_W}x${ORIG_H} çözünürlüğe geri büyütülüyor..."
    ffmpeg -y -i "$PROC_OUT" \
        -vf "scale=${ORIG_W}:${ORIG_H}:flags=lanczos" \
        -c:v libx264 -crf 16 -preset slow -pix_fmt yuv420p \
        -movflags +faststart \
        -loglevel quiet "$O"
fi

# Çıktı doğrulama
if [ ! -f "$O" ] || [ ! -s "$O" ]; then
    echo "[HATA] Çıktı dosyası oluşturulamadı veya boş: $O"
    exit 1
fi

SIZE=$(du -sh "$O" | cut -f1)
echo "[✓] Dudak senkronlu video: $O ($SIZE)"
