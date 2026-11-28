#!/usr/bin/env bash
# İsteğe bağlı: SeedVR2 video büyütücüyü kurar (hd60 --upscaler seedvr2 için). Otomatik çalışmaz.
#   bash /workspace/video/seedvr2_kurulum.sh            # 3B fp16 (~7.3 GB disk, önerilen)
#   SEEDVR2_MODEL=seedvr2_ema_3b_fp8_e4m3fn.safetensors bash seedvr2_kurulum.sh   # ~3.9 GB, disk darsa
# Sürüm sabit: numz/ComfyUI-SeedVR2_VideoUpscaler v2.5.23 (bağımsız inference_cli.py, ComfyUI gerekmez).
set -euo pipefail
W=/workspace; R=$W/apps/SeedVR2; MD=$W/models/SEEDVR2; TAG=v2.5.23
DIT=${SEEDVR2_MODEL:-seedvr2_ema_3b_fp16.safetensors}
export HF_HOME=$W/hf HF_HUB_ENABLE_HF_TRANSFER=1
[ -x $W/envs/video/bin/python ] || { echo "[!] Önce ana kurulum gerekli (kurulum.sh)"; exit 1; }
echo "[i] Boş disk: $(df -h --output=avail $W | tail -1)  (gereken ~$( [[ $DIT == *fp8* ]] && echo 4 || echo 8) GB)"
[ -d $R ] || git clone -q --depth 1 --branch $TAG https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler $R
# Aynı video ortamına yalnızca eksik küçük paketler (torch/diffusers zaten var, ayrı ortam = ek ~6 GB)
# Paylaşılan ortamdaki diffusers/peft sürümlerine DOKUNMA (Wan LoRA yüklemesi bunlara bağlı): yalnızca eksikleri kur
VIRTUAL_ENV=$W/envs/video uv pip install -q --no-deps "omegaconf>=2.3.0" "rotary_embedding_torch>=0.5.3" einops psutil
$W/envs/video/bin/python -c "import omegaconf, rotary_embedding_torch, einops, psutil, safetensors, peft" \
  || { echo "[!] SeedVR2 bağımlılıkları eksik; paylaşılan ortamı bozmamak için durduruldu."; exit 1; }
mkdir -p $MD
REPO=numz/SeedVR2_comfyUI; [[ $DIT == *mixed* || $DIT == *.gguf ]] && REPO=AInVFX/SeedVR2_comfyUI
$W/envs/video/bin/hf download $REPO "$DIT" ema_vae_fp16.safetensors --local-dir $MD
echo "$DIT" > $MD/VARSAYILAN
echo "[✓] SeedVR2 hazır. Deneme: hd60 --video outputs/x.mp4 --upscaler seedvr2"
