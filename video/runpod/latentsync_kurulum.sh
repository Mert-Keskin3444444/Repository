#!/usr/bin/env bash
# LatentSync 1.6 kalıcı kurulum betiği
# /workspace (kalıcı ağ diski) üzerine kurar — pod yeniden başlayınca kurulum tekrar gerekmez.
# Tekrar çalıştırmak güvenlidir (idempotent).
set -uo pipefail

W=/workspace
L=$W/logs
mkdir -p "$L"

LATENTSYNC_DIR=$W/apps/LatentSync
VENV=$W/envs/latentsync
CHECKPOINTS=$LATENTSYNC_DIR/checkpoints
export HF_HOME=$W/hf HF_HUB_ENABLE_HF_TRANSFER=1
export UV_CACHE_DIR=/root/.cache/uv UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=$W/uv-python

# Bilinen çalışan commit — upstream kırılmalarına karşı sabit
LS_COMMIT=a229c3948406bc2cf6eaf4873e662e70c6a04746

step() { echo; echo "=== $1 ($(date +%T))"; }

# --- İdempotency: tamamen kuruluysa kısa çık ---
check_complete() {
    [ -x "$VENV/bin/python" ]                              || return 1
    [ -f "$CHECKPOINTS/latentsync_unet.pt" ]              || return 1
    [ -f "$CHECKPOINTS/whisper/tiny.pt" ]                 || return 1
    [ -f "$LATENTSYNC_DIR/configs/unet/stage2_512.yaml" ] || return 1
    # torch dahil tüm kritik paketleri denetle
    $VENV/bin/python -c "import torch, librosa, omegaconf, einops, diffusers" 2>/dev/null || return 1
    return 0
}

if check_complete; then
    echo "[✓] LatentSync zaten kurulu: $LATENTSYNC_DIR"
    echo "[✓] Venv: $VENV"
    echo "[✓] Model: $CHECKPOINTS/latentsync_unet.pt"
    exit 0
fi

step "1) LatentSync reposu (bytedance/LatentSync)"
if [ -d "$LATENTSYNC_DIR/.git" ]; then
    echo "[i] Mevcut repo — sabit commit'e alınıyor..."
    if ! git -C "$LATENTSYNC_DIR" fetch -q origin 2>&1; then
        echo "[!] UYA: fetch başarısız — mevcut HEAD kullanılıyor (kırılma riski)" >&2
    elif ! git -C "$LATENTSYNC_DIR" checkout -q "$LS_COMMIT" 2>&1; then
        echo "[!] UYA: $LS_COMMIT checkout başarısız — HEAD kullanılıyor (kırılma riski)" >&2
    else
        echo "[✓] Commit: $LS_COMMIT"
    fi
else
    git clone -q --depth=1 https://github.com/bytedance/LatentSync "$LATENTSYNC_DIR"
    if ! git -C "$LATENTSYNC_DIR" fetch -q --depth=1 origin "$LS_COMMIT" 2>&1; then
        echo "[!] UYA: Sabit commit ($LS_COMMIT) alınamadı — HEAD kullanılıyor (kırılma riski)" >&2
    elif ! git -C "$LATENTSYNC_DIR" checkout -q "$LS_COMMIT" 2>&1; then
        echo "[!] UYA: $LS_COMMIT checkout başarısız — HEAD kullanılıyor (kırılma riski)" >&2
    else
        echo "[✓] Commit: $LS_COMMIT"
    fi
fi

step "2) Python venv"
if [ ! -x "$VENV/bin/python" ]; then
    uv venv -p 3.10 "$VENV" 2>/dev/null \
        || uv venv -p 3.11 "$VENV" 2>/dev/null \
        || uv venv --python python3 --system-site-packages "$VENV"
fi

step "3) Bağımlılıklar"
# requirements.txt (repo bağımlılıkları)
if [ -f "$LATENTSYNC_DIR/requirements.txt" ]; then
    VIRTUAL_ENV=$VENV uv pip install --quiet --index-strategy unsafe-best-match \
        -r "$LATENTSYNC_DIR/requirements.txt" 2>&1 | tail -5 || true
fi

# Eksik veya eksik kalabilecek paketleri açıkça kur
# cython: insightface (yalnızca sdist) mesh_core_cython eklentisini imaj değişince
# lipsync.sh yerinde yeniden derleyebilsin diye (GLIBCXX uyumsuzluğu).
VIRTUAL_ENV=$VENV uv pip install --quiet \
    "librosa>=0.10" \
    "omegaconf>=2.3" \
    "einops" \
    "diffusers>=0.26" \
    "accelerate>=0.26" \
    "transformers>=4.37" \
    "moviepy<2.0" \
    "av" \
    "resampy" \
    "python-speech-features" \
    "cython" \
    "huggingface_hub[cli,hf_xet]" \
    "hf_transfer" 2>&1 | tail -5 || true

step "4) ffmpeg kontrolü"
if ! which ffmpeg >/dev/null 2>&1; then
    apt-get install -y -qq ffmpeg >/dev/null 2>&1 || pip install imageio[ffmpeg] -q || true
fi
ffmpeg -version 2>&1 | head -1 | sed 's/^/  /'

step "5) Checkpoint indirme"
mkdir -p "$CHECKPOINTS/whisper"

# huggingface-cli: video venv varsa onu kullan, yoksa latentsync venv'dekini
HF=""
for candidate in "$W/envs/video/bin/huggingface-cli" "$VENV/bin/huggingface-cli" "$(which huggingface-cli 2>/dev/null)"; do
    [ -x "$candidate" ] && HF="$candidate" && break
done
[ -z "$HF" ] && { VIRTUAL_ENV=$VENV uv pip install -q "huggingface_hub[cli]" hf_transfer; HF="$VENV/bin/huggingface-cli"; }

# Ana model (~700 MB)
if [ ! -f "$CHECKPOINTS/latentsync_unet.pt" ]; then
    echo "[→] latentsync_unet.pt indiriliyor (~700 MB)..."
    $HF download ByteDance/LatentSync-1.6 latentsync_unet.pt \
        --local-dir "$CHECKPOINTS" > "$L/dl_ls.log" 2>&1
else
    echo "[i] latentsync_unet.pt mevcut"
fi

# Whisper tiny ses modeli (~150 MB)
if [ ! -f "$CHECKPOINTS/whisper/tiny.pt" ]; then
    echo "[→] whisper/tiny.pt indiriliyor (~150 MB)..."
    $HF download ByteDance/LatentSync-1.6 "whisper/tiny.pt" \
        --local-dir "$CHECKPOINTS" >> "$L/dl_ls.log" 2>&1
else
    echo "[i] whisper/tiny.pt mevcut"
fi

# VAE: sd-vae-ft-mse (~335 MB, HF cache'e gider)
VAE_CHECK=$(python3 -c "
import os
cache = os.path.expanduser('$HF_HOME')
for d in ('models--stabilityai--sd-vae-ft-mse',):
    p = os.path.join(cache, 'hub', d)
    if os.path.isdir(p):
        import glob
        if glob.glob(os.path.join(p, 'snapshots', '*', '*.safetensors')):
            print('ok'); break
" 2>/dev/null)
if [ "$VAE_CHECK" != "ok" ]; then
    echo "[→] sd-vae-ft-mse indiriliyor (~335 MB)..."
    $HF download stabilityai/sd-vae-ft-mse \
        config.json diffusion_pytorch_model.safetensors \
        >> "$L/dl_ls.log" 2>&1 || true
else
    echo "[i] sd-vae-ft-mse mevcut (HF cache)"
fi

step "6) Config kontrolü"
if [ ! -f "$LATENTSYNC_DIR/configs/unet/stage2_512.yaml" ]; then
    echo "[!] HATA: configs/unet/stage2_512.yaml bulunamadı!"
    echo "    Mevcut configs:"
    find "$LATENTSYNC_DIR/configs" -name '*.yaml' 2>/dev/null | sed 's/^/    /' || echo "    (boş)"
    exit 1
fi
echo "[✓] configs/unet/stage2_512.yaml mevcut"

step "7) Kurulum doğrulama"
$VENV/bin/python - <<'PY'
import sys
try:
    import torch
    print(f"  torch {torch.__version__}  CUDA={torch.cuda.is_available()}")
except ImportError:
    print("  [!] HATA: torch yok — kurulum eksik"); sys.exit(1)
try:
    import librosa, omegaconf, einops, diffusers
    print("  librosa, omegaconf, einops, diffusers: OK")
except ImportError as e:
    print(f"  [!] Eksik paket: {e}"); sys.exit(1)
print("  Doğrulama başarılı")
PY

echo ""
echo "===== KURULUM TAMAMLANDI ====="
echo "  Dizin     : $LATENTSYNC_DIR"
echo "  Venv      : $VENV"
echo "  Commit    : $LS_COMMIT"
echo "  Model     : $CHECKPOINTS/latentsync_unet.pt"
echo "  Whisper   : $CHECKPOINTS/whisper/tiny.pt"
echo "  Kullanım  : bash /workspace/video/lipsync.sh video.mp4 ses.wav cikti.mp4"
echo "  API       : POST /lipsync (server_main.py)"
