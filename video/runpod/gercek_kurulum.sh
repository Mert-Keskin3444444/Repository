#!/usr/bin/env bash
# Kareyi gerçek fotoğrafa çeviren modelin (otonom_gercek.py) ağırlıkları: 7,4 GB, bir kez iner, ağ diskinde kalır; sonraki işlerde hemen döner.
# Kare ortamını (gorsel_kurulum.sh) kullanır, yalnız ağırlığı okuyan küçük paketi ekler. Başaramazsa kareler eskisi gibi çizilir, iş sürer.
# Klipteki insanı arka plandan ayıran model (runpod/doku_tazele.py) de burada iner: inmezse yalnız klip eski yoldan çizilir, sonraki işte yine denenir.
set -euo pipefail
E="${GORSEL_ENV:-/workspace/envs/gorsel}"
export HF_HOME="${HF_HOME:-/workspace/hf}"
BURASI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SURUM="v1 $(cksum < "${BASH_SOURCE[0]}")"

[ "${MERT_GERCEK:-1}" = 0 ] && exit 0
# Kare ortamı baştan kurulunca paket gider, ağırlık kalır: ayrı ayrı bakılır
if ! ls -d "$E"/lib/python*/site-packages/gguf >/dev/null 2>&1; then
  command -v uv >/dev/null 2>&1 || python3 -m pip install -q uv
  uv pip install -q --python "$E/bin/python" gguf==0.19.0
fi
if [ "$(cat "$HF_HOME/.gercek_hazir" 2>/dev/null)" = "$SURUM" ]; then
  exit 0
fi
bos=$(df -Pk "$(dirname "$HF_HOME")" | awk 'NR==2 {print int($4 / 1048576)}')
gerek=12
[ -s "$HF_HOME/.gercek_hazir" ] && gerek=1
if [ "$bos" -lt "$gerek" ]; then
  echo "[gercek_kurulum] diskte yer yok: ${bos} GB boş, ${gerek} GB gerekli"
  exit 1
fi
ayiran=0
HF_HUB_OFFLINE=0 HF_HUB_DISABLE_XET=1 PYTHONPATH="$BURASI/.." "$E/bin/python" - <<'PY' || ayiran=$?
import sys
from huggingface_hub import hf_hub_download, snapshot_download
import otonom_denetci as d
import otonom_gercek as g
snapshot_download(g.MODEL, revision=g.MODEL_SURUM, allow_patterns=g.PARCALAR)
hf_hub_download(g.AGIRLIK, g.AGIRLIK_DOSYA, revision=g.AGIRLIK_SURUM)
try:
    snapshot_download(d.INSAN_MODEL, revision=d.INSAN_SURUM, allow_patterns=["*.json", "*.safetensors"])
except Exception as e:
    print(f"[gercek_kurulum] insanı ayıran model inmedi, klip eski yoldan çizilecek: {type(e).__name__}: {str(e)[:160]}")
    sys.exit(7)
PY
if [ "$ayiran" = 7 ]; then                 # sürüm tutmaz, sonraki iş yine dener; işaret dolu olduğu için inmiş 7 GB'ın yerini bir daha istemez
  echo eksik > "$HF_HOME/.gercek_hazir"
  exit 0
fi
[ "$ayiran" = 0 ] || exit "$ayiran"
echo "$SURUM" > "$HF_HOME/.gercek_hazir"
echo "[gercek_kurulum] hazır"
