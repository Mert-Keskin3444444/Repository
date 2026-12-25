#!/usr/bin/env bash
# Konuşan sahneleri çizen Kandinsky S2V 1.0 modelinin (otonom_konusma.py, MIT) ağırlıkları. İlk konuşmalı videoda bir kez iner, ağ
# diskinde kalır; sonraki işlerde hemen döner. Ortamı sahne karelerininkiyle aynıdır (gorsel_kurulum.sh): diffusers 0.43 modeli içerir.
# Küçük model ortak ağlarıyla 24 GB, büyüğün çizim ağı 43 GB. Büyüğe yer yoksa ya da inmezse "büyük model yok" yazar, video küçükle çizilir.
set -euo pipefail
E="${GORSEL_ENV:-/workspace/envs/gorsel}"
export HF_HOME="${HF_HOME:-/workspace/hf}"
BURASI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SURUM="v1 $(cksum < "${BASH_SOURCE[0]}") $(sed -n 's/^\(KUCUK\|BUYUK\) = //p' "$BURASI/../otonom_konusma.py" | cksum)"
ISARET="$HF_HOME/.konusma_hazir"
bos() { df -Pk "$(dirname "$HF_HOME")" | awk 'NR==2 {print int($4 / 1048576)}'; }
indir() {
  HF_HUB_OFFLINE=0 HF_HUB_DISABLE_XET=1 PYTHONPATH="$BURASI/.." "$E/bin/python" - "$1" <<'PY'
import sys
from huggingface_hub import snapshot_download
import otonom_konusma as k
if sys.argv[1] == "kucuk":
    snapshot_download(k.KUCUK[0], revision=k.KUCUK[1], ignore_patterns=["*.mp4", "*.png", "*.jpg", "*.wav"])
else:
    snapshot_download(k.BUYUK[0], revision=k.BUYUK[1], allow_patterns=["transformer/*"])
PY
}

if [ "$(cat "$ISARET" 2>/dev/null)" != "$SURUM" ]; then
  if [ "$(bos)" -lt 30 ]; then
    echo "[konusma_kurulum] diskte yer yok: $(bos) GB boş, 30 GB gerekli"
    exit 1
  fi
  indir kucuk
  echo "$SURUM" > "$ISARET"
fi
if [ "$(cat "$ISARET.buyuk" 2>/dev/null)" != "$SURUM" ]; then
  if [ "$(bos)" -ge 60 ] && indir buyuk; then
    echo "$SURUM" > "$ISARET.buyuk"
  else
    echo "[konusma_kurulum] büyük model yok ($(bos) GB boş, 60 GB gerekli)"
    exit 0
  fi
fi
echo "[konusma_kurulum] hazır"
