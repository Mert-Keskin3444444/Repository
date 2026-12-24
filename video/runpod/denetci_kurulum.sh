#!/usr/bin/env bash
# Kare denetçisinin (otonom_denetci.py) ağırlıkları: ~10 GB, bir kez iner, ağ diskinde kalır; sonraki işlerde hemen döner.
# Kare ortamını (gorsel_kurulum.sh) kullanır, ona dokunmaz. Başaramazsa kareler denetlenmeden çizilir, iş sürer.
set -euo pipefail
E="${GORSEL_ENV:-/workspace/envs/gorsel}"
export HF_HOME="${HF_HOME:-/workspace/hf}"
BURASI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SURUM="v1 $(cksum < "${BASH_SOURCE[0]}")"

if [ "$(cat "$HF_HOME/.denetci_hazir" 2>/dev/null)" = "$SURUM" ]; then
  exit 0
fi
bos=$(df -Pk "$(dirname "$HF_HOME")" | awk 'NR==2 {print int($4 / 1048576)}')
if [ "$bos" -lt 25 ]; then
  echo "[denetci_kurulum] diskte yer yok: ${bos} GB boş, 25 GB gerekli"
  exit 1
fi
HF_HUB_OFFLINE=0 HF_HUB_DISABLE_XET=1 PYTHONPATH="$BURASI/.." "$E/bin/python" - <<'PY'
from huggingface_hub import snapshot_download
import otonom_denetci as d
for model, surum in ((d.MODEL, d.MODEL_SURUM), (d.EL_MODEL, d.EL_SURUM)):
    snapshot_download(model, revision=surum, allow_patterns=["*.json", "*.txt", "*.jinja", "*.safetensors"])
PY
echo "$SURUM" > "$HF_HOME/.denetci_hazir"
echo "[denetci_kurulum] hazır"
