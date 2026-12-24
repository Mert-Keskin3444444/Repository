#!/usr/bin/env bash
# Dudak senkronu (LatentSync 1.6)
# Kullanım: lipsync.sh video.mp4 ses.wav cikti.mp4
# Çıkış kodları: 0=başarı, 1=hata, 2=videoda yüz bulunamadı
set -euo pipefail

V=$(realpath "$1")
A=$(realpath "$2")
O=$(realpath -m "${3:-/workspace/outputs/lipsync.mp4}")

LATENTSYNC_DIR=/workspace/apps/LatentSync
VENV=/workspace/envs/latentsync
CONFIG=$LATENTSYNC_DIR/configs/unet/stage2_512.yaml
CKPT=$LATENTSYNC_DIR/checkpoints/latentsync_unet.pt
WHISPER=$LATENTSYNC_DIR/checkpoints/whisper/tiny.pt

# --- Kurulum kontrolü: anlamlı hata mesajı ---
if [ ! -f "$CKPT" ] || [ ! -f "$WHISPER" ] || [ ! -x "$VENV/bin/python" ]; then
    echo "[HATA] LatentSync kurulu değil." >&2
    [ ! -f "$CKPT" ]    && echo "  Eksik: $CKPT" >&2
    [ ! -f "$WHISPER" ] && echo "  Eksik: $WHISPER" >&2
    [ ! -x "$VENV/bin/python" ] && echo "  Eksik: $VENV/bin/python" >&2
    echo "  Çözüm: bash /workspace/video/latentsync_kurulum.sh" >&2
    exit 1
fi

# --- insightface mesh_core_cython eklentisi: imaj değişince yeniden derle ---
# insightface 0.7.3 PyPI'da yalnızca kaynak (sdist) olarak var; mesh_core_cython eklentisi
# venv'in kurulduğu makinenin g++/libstdc++'ı ile derlenir. Venv kalıcı diskte (/workspace)
# durduğu için pod daha eski libstdc++'lı bir imajla açılınca (ör. 24.04 → 22.04) eski .so
# "GLIBCXX_3.4.32 not found" ile ImportError verir ve /lipsync HTTP 500 döner.
# Hızlı denetim: yalnızca .so'yu yükle (insightface'in ağır __init__'ini çalıştırmadan);
# yüklenmezse kaynağından (setup.py build_ext -i, Cython venv'de) bu imajla yeniden derle.
insightface_eklenti_onar() {
    local py="$1" d so so_yeni tmp
    d=$("$py" -c 'import importlib.util as u, os
s = u.find_spec("insightface")
print(os.path.join(os.path.dirname(s.origin), "thirdparty", "face3d", "mesh", "cython") if s and s.origin else "")' 2>/dev/null) || d=""
    [ -n "$d" ] && [ -f "$d/setup.py" ] || return 0   # insightface/kaynak yok: yapılacak bir şey yok
    so=$(compgen -G "$d/mesh_core_cython*.so" | head -1 || true)
    if [ -n "$so" ] && "$py" -c 'import importlib.util as u, sys
s = u.spec_from_file_location("mesh_core_cython", sys.argv[1])
s.loader.exec_module(u.module_from_spec(s))' "$so" 2>/dev/null; then
        return 0
    fi
    echo "[lipsync] insightface mesh_core_cython bu imajla yüklenemiyor, yeniden derleniyor..." >&2
    tmp=$(mktemp -d)
    cp -r "$d"/. "$tmp"/ && rm -f "$tmp"/*.so
    if (cd "$tmp" && "$py" setup.py build_ext -i >"$tmp/build.log" 2>&1) \
            && so_yeni=$(compgen -G "$tmp/mesh_core_cython*.so" | head -1) && [ -n "$so_yeni" ]; then
        # Aynı dizinde geçici ad + mv: yarım yazılmış .so asla görünmesin
        cp -f "$so_yeni" "$d/.mesh_core_cython.tmp.$$" && mv -f "$d/.mesh_core_cython.tmp.$$" "$d/$(basename "$so_yeni")"
        echo "[lipsync] mesh_core_cython yeniden derlendi: $d/$(basename "$so_yeni")" >&2
        rm -rf "$tmp"
        return 0
    fi
    echo "[HATA] insightface mesh_core_cython derlenemedi (Cython/g++ gerekli). Derleme günlüğü:" >&2
    tail -20 "$tmp/build.log" >&2 || true
    rm -rf "$tmp"
    return 1
}

insightface_eklenti_onar "$VENV/bin/python" || exit 1

export HF_HOME=/workspace/hf
mkdir -p "$(dirname "$O")"

echo "[lipsync] Video  : $V"
echo "[lipsync] Ses    : $A"
echo "[lipsync] Çıktı  : $O"
echo "[lipsync] Model  : $CKPT"

# 1080p için: LatentSync yüz kırpma tabanlı çalışır (512px face crop).
# Yüksek çözünürlüklü video için önce 720p'ye küçült, işle, ardından geri büyüt. Ölçü KISA kenardır: yüksekliğe
# bakılınca dikey 720x1280 video 404x720'ye inip geri büyütülüyor, bütün görüntü yumuşuyordu.
ORIG_H=$(ffprobe -v quiet -select_streams v:0 \
    -show_entries stream=height -of csv=p=0 "$V" 2>/dev/null || echo 0)
ORIG_W=$(ffprobe -v quiet -select_streams v:0 \
    -show_entries stream=width  -of csv=p=0 "$V" 2>/dev/null || echo 0)

USE_PRESCALE=false
TMP_IN=""
TMP_OUT=""
TMP_A=""
INF_LOG=$(mktemp /tmp/ls_inf_XXXX.log)
trap 'rm -f "$TMP_IN" "$TMP_OUT" "$TMP_A" "$INF_LOG"' EXIT

# LatentSync çıktıyı ses uzunluğunda keser: 7 sn konuşma + 10 sn video -> video 7 sn'de bitiyor,
# ses gömme adımı ise Wan'ın konuşan ağzını sessiz kısımda oynatmaya devam ettiriyordu.
# Sesi video süresine sessizlikle uzat: konuşma bitince ağız kapanır, video kısalmaz.
VID_DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$V" 2>/dev/null || echo 0)
AUD_DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$A" 2>/dev/null || echo 0)
if awk -v v="$VID_DUR" -v a="$AUD_DUR" 'BEGIN { exit !(v > 0 && a > 0 && a < v - 0.05) }'; then
    TMP_A=$(mktemp /tmp/ls_a_XXXX.wav)
    if ffmpeg -y -loglevel error -i "$A" -af "apad=whole_dur=$VID_DUR" -ar 16000 -ac 1 "$TMP_A"; then
        echo "[lipsync] Ses ${AUD_DUR} sn -> video süresi ${VID_DUR} sn'ye sessizlikle uzatıldı"
        A="$TMP_A"
    fi
fi

if [ "$ORIG_H" -gt 720 ] 2>/dev/null && [ "$ORIG_W" -gt 720 ] 2>/dev/null; then
    USE_PRESCALE=true
    TMP_IN=$(mktemp /tmp/ls_in_XXXX.mp4)
    TMP_OUT=$(mktemp /tmp/ls_out_XXXX.mp4)
    echo "[lipsync] 1080p+ tespit edildi (${ORIG_W}x${ORIG_H}), LatentSync için 720p 25fps'ye ön ölçekleme..."
    ffmpeg -y -i "$V" -vf "scale='if(gt(iw,ih),-2,720)':'if(gt(iw,ih),720,-2)'" -r 25 -c:v libx264 -crf 18 -loglevel quiet "$TMP_IN"
    PROC_IN="$TMP_IN"
    PROC_OUT="$TMP_OUT"
else
    PROC_IN="$V"
    PROC_OUT="$O"
fi

cd "$LATENTSYNC_DIR"

# Inference — yüz-bulunamadı hatasını yakala
set +e
"$VENV/bin/python" -m scripts.inference \
    --unet_config_path "$CONFIG" \
    --inference_ckpt_path "$CKPT" \
    --inference_steps 25 \
    --guidance_scale 2.0 \
    --enable_deepcache \
    --video_path "$PROC_IN" \
    --audio_path "$A" \
    --video_out_path "$PROC_OUT" 2>"$INF_LOG"
INF_EXIT=$?
set -e

if [ "$INF_EXIT" -ne 0 ]; then
    if grep -q "Face not detected\|No face\|face_not_detected" "$INF_LOG" 2>/dev/null; then
        echo "[HATA] Videoda yüz tespit edilemedi." >&2
        echo "  LatentSync yalnızca yüzün açıkça göründüğü videolarda çalışır." >&2
        echo "  Öneri: Yakın plan, düz bakan bir insan yüzü olan video kullanın." >&2
        exit 2
    fi
    echo "[HATA] LatentSync inference başarısız (exit $INF_EXIT):" >&2
    cat "$INF_LOG" >&2
    exit 1
fi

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
    echo "[HATA] Çıktı dosyası oluşturulamadı veya boş: $O" >&2
    exit 1
fi

SIZE=$(du -sh "$O" | cut -f1)
DURATION=$(ffprobe -v quiet -show_entries format=duration -of csv=p=0 "$O" 2>/dev/null | cut -d. -f1 || echo "?")
echo "[✓] Dudak senkronlu video: $O"
echo "[✓] Boyut: $SIZE  Süre: ${DURATION}s"
