#!/usr/bin/env bash
# Ses klonlama motorlarını (VoxCPM2 + Trendyol-TTS) /workspace üzerine kurar. Tekrar çalıştırmak güvenlidir.
# Kullanım: bash /workspace/video/ses_kurulum.sh        (~10 GB indirme, 5-10 dk)
set -euo pipefail
export HF_HOME=/workspace/hf HF_HUB_ENABLE_HF_TRANSFER=1 MODELSCOPE_CACHE=/workspace/cache/modelscope \
  UV_CACHE_DIR=/root/.cache/uv UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=/workspace/uv-python
W=/workspace; E=$W/envs/voxcpm; mkdir -p $W/envs $W/video/sesler $W/cache/modelscope $W/logs
command -v uv >/dev/null || pip install -q uv

echo "=== VoxCPM ortamı ($E)"
[ -x $E/bin/python ] || uv venv -p 3.11 $E
VIRTUAL_ENV=$E uv pip install "voxcpm>=2.0.3,<3" "huggingface_hub[cli,hf_xet]" hf_transfer soundfile librosa

echo "=== Modeller indiriliyor"
$E/bin/hf download openbmb/VoxCPM2 > $W/logs/dl_voxcpm2.log 2>&1
$E/bin/hf download Trendyol/Trendyol-TTS --exclude "lora_adapter/*" > $W/logs/dl_trendyol.log 2>&1

$E/bin/python -c "import voxcpm, torch; print('voxcpm ok, cuda:', torch.cuda.is_available())"
echo "SES_KURULUM_BITTI  ->  seslendir --ref kaydiniz.m4a --kaydet adiniz"
