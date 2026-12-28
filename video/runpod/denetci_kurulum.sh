#!/usr/bin/env bash
# Kare denetçisinin (otonom_denetci.py) ağırlıkları: ~10 GB, bir kez iner, ağ diskinde kalır; sonraki işlerde hemen döner.
# Kare ortamını (gorsel_kurulum.sh) kullanır, ona dokunmaz. Başaramazsa kareler denetlenmeden çizilir, iş sürer.
set -euo pipefail
E="${GORSEL_ENV:-/workspace/envs/gorsel}"
export HF_HOME="${HF_HOME:-/workspace/hf}"
BURASI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SURUM="v1 $(cksum < "${BASH_SOURCE[0]}")"

# Yüz kıyası (otonom_kimlik.py) OpenCV ister. Kare ortamı baştan kurulmadan eklenir; eklenemezse kareler yüz portresi olmadan, eskisi gibi çizilir.
if ! ls -d "$E"/lib/python*/site-packages/cv2 >/dev/null 2>&1; then
  { command -v uv >/dev/null 2>&1 || python3 -m pip install -q uv; } && uv pip install -q --no-deps --python "$E/bin/python" opencv-python-headless==4.12.0.88 \
    || echo "[denetci_kurulum] OpenCV eklenemedi, yüzler kıyaslanmayacak"
fi

if [ "$(cat "$HF_HOME/.denetci_hazir" 2>/dev/null)" = "$SURUM" ]; then
  exit 0
fi
bos=$(df -Pk "$(dirname "$HF_HOME")" | awk 'NR==2 {print int($4 / 1048576)}')
gerek=25
[ -s "$HF_HOME/.denetci_hazir" ] && gerek=3     # büyük ağırlıklar önceki kurulumdan diskte: yalnız eksikler iner
if [ "$bos" -lt "$gerek" ]; then
  echo "[denetci_kurulum] diskte yer yok: ${bos} GB boş, ${gerek} GB gerekli"
  exit 1
fi
HF_HUB_OFFLINE=0 HF_HUB_DISABLE_XET=1 PYTHONPATH="$BURASI/.." "$E/bin/python" - <<'PY'
from huggingface_hub import snapshot_download
import otonom_denetci as d
for model, surum in ((d.MODEL, d.MODEL_SURUM), (d.EL_MODEL, d.EL_SURUM), (d.POZ_MODEL, d.POZ_SURUM)):
    try:
        snapshot_download(model, revision=surum, allow_patterns=["*.json", "*.txt", "*.jinja", "*.safetensors"])
    except Exception:
        if model != d.POZ_MODEL:        # bilek ölçümü (üçüncü kol) olmadan da denetim çalışır
            raise
        print("[denetci_kurulum] poz modeli inmedi, eller yalnız sayılacak")
PY
echo "$SURUM" > "$HF_HOME/.denetci_hazir"
echo "[denetci_kurulum] hazır"
