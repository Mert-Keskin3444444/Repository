#!/usr/bin/env bash
# Sahne karelerini çizen modelin (otonom_kareler.py) ortamı ve ağırlıkları. Bir kez kurulur (~25 GB), ağ diskinde kalır;
# sonraki işlerde hemen döner. Wan ortamına dokunmaz. Sürümler otonom_kareler.py ile birlikte CPU'da denenmiştir.
set -euo pipefail
E="${GORSEL_ENV:-/workspace/envs/gorsel}"
export HF_HOME="${HF_HOME:-/workspace/hf}"
BURASI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SURUM="v1 $(cksum < "${BASH_SOURCE[0]}")"

if [ "$(cat "$E/.hazir" 2>/dev/null)" = "$SURUM" ] && "$E/bin/python" -c "" 2>/dev/null; then
  exit 0
fi
bos=$(df -Pk "$(dirname "$HF_HOME")" | awk 'NR==2 {print int($4 / 1048576)}')
if [ "$bos" -lt 40 ]; then
  echo "[gorsel_kurulum] diskte yer yok: ${bos} GB boş, 40 GB gerekli"
  exit 1
fi
command -v uv >/dev/null 2>&1 || python3 -m pip install -q uv
uv venv -q --clear --python 3.11 "$E"
uv pip install -q --python "$E/bin/python" torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
uv pip install -q --python "$E/bin/python" diffusers==0.43.0 transformers==5.27.1 accelerate safetensors pillow numpy sentencepiece
HF_HUB_OFFLINE=0 HF_HUB_DISABLE_XET=1 PYTHONPATH="$BURASI/.." "$E/bin/python" - <<'PY'
from huggingface_hub import snapshot_download
import otonom_kareler as k
snapshot_download(k.MODEL, revision=k.MODEL_SURUM, ignore_patterns=["flux-2-klein-4b.safetensors", "*.jpg"])
snapshot_download(k.OLCER, revision=k.OLCER_SURUM, allow_patterns=["*.json", "model.safetensors"])
PY
echo "$SURUM" > "$E/.hazir"
echo "[gorsel_kurulum] hazır"
