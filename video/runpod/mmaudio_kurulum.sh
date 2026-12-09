#!/usr/bin/env bash
# MMAudio (videodan ses) kalıcı kurulumu: /workspace/envs/mmaudio + /workspace/apps/MMAudio.
# MMAudio torch>=2.5.1 istiyor; sunucu venv'i (torch 2.4.1) bozulmasın diye ayrı venv.
# Ağırlıklar CC-BY-NC 4.0 (ticari olmayan kullanım). İndirme: ~3.9 GB ağ + ~3 GB yardımcı (VAE,
# Synchformer, CLIP). Tekrar çalıştırmak güvenlidir.
# Kullanım: bash /workspace/video/runpod/mmaudio_kurulum.sh
set -euo pipefail
export HF_HOME=/workspace/hf HF_HUB_ENABLE_HF_TRANSFER=1 \
  UV_CACHE_DIR=/root/.cache/uv UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=/workspace/uv-python
W=/workspace; E=$W/envs/mmaudio; A=$W/apps/MMAudio
# Bilinen commit (6 Ara 2026 HEAD) — upstream kırılmalarına karşı sabit
MMAUDIO_COMMIT=974010a026c731054592d8f777218bd9d85a6c24
VARIANT=${MERT_MMAUDIO_VARIANT:-large_44k_v2}
mkdir -p $W/envs $W/apps $W/logs
command -v uv >/dev/null || pip install -q uv

echo "=== MMAudio kaynak ($A @ ${MMAUDIO_COMMIT:0:8})"
[ -d $A/.git ] || git clone -q https://github.com/hkchengrex/MMAudio.git $A
git -C $A fetch -q origin && git -C $A checkout -q $MMAUDIO_COMMIT

echo "=== MMAudio ortamı ($E)"
[ -x $E/bin/python ] || uv venv -p 3.11 $E
# torch sürümü MMAudio bağımlılıklarıyla AYNI çözümde sabitlenir: ayrı kurulunca torchcodec en son
# torch'u (cu13, sürücü >= 580 ister) çekip 2.5.1'i eziyordu.
TORCH=("torch==2.5.1" "torchvision==0.20.1" "torchaudio==2.5.1")
VIRTUAL_ENV=$E uv pip install "${TORCH[@]}" -e $A hf_transfer \
  --index-url https://download.pytorch.org/whl/cu124 --extra-index-url https://pypi.org/simple \
  --index-strategy unsafe-best-match

echo "=== Ağırlıklar ($VARIANT)"
cd $A
$E/bin/python - <<PY
from mmaudio.eval_utils import all_model_cfg
cfg = all_model_cfg["$VARIANT"]
cfg.download_if_needed()
print("agirliklar:", cfg.model_path, cfg.vae_path, cfg.synchformer_ckpt)
PY

$E/bin/python -c "import mmaudio, torch; print('mmaudio ok, torch', torch.__version__, 'cuda:', torch.cuda.is_available())"
echo "MMAUDIO_KURULUM_BITTI  (sfx_miks.py MERT_SFX_MOTOR=mmaudio ile otomatik kullanır)"
