#!/usr/bin/env bash
# Kandinsky 6.0 Pro Distill (29B, MIT lisansı) INT8 ortamı. Elle ya da kalite_kiyas.py ile bir kez kurulur; üretim hattı kurulum yapmaz,
# yalnız kurulu olanı kullanır (otonom_kandinsky.py). 52 GB ağırlık ilk çizimde ağ diskine iner. A40'ta denendi: parça başına ~500 sn, tepe 44 GB.
set -euo pipefail
K="${KANDINSKY_DIZIN:-/workspace/apps/kandinsky-6}"
export KANDINSKY_HOME="${KANDINSKY_HOME:-/workspace/hf/kandinsky}" UV_CACHE_DIR="${UV_CACHE_DIR:-/workspace/.cache/uv}"
export UV_PYTHON_INSTALL_DIR="${UV_PYTHON_INSTALL_DIR:-/workspace/.cache/uv-python}"
SURUM="${KANDINSKY_SURUM:-0008278db972c98bd36bb36acaa303e1fe146e9d}"
if [ -f "$K/.hazir" ] && [ "$(cat "$K/.hazir")" = "$SURUM" ]; then exit 0; fi
bos=$(df -Pk /workspace | awk 'NR==2 {print int($4 / 1048576)}')
if [ "$bos" -lt 70 ]; then
  echo "[kandinsky_kurulum] diskte yer yok: ${bos} GB boş, 70 GB gerekli"
  exit 1
fi
command -v uv >/dev/null 2>&1 || python3 -m pip install -q uv
mkdir -p "$K"
[ -d "$K/.git" ] || git clone -q https://github.com/kandinskylab/kandinsky-6.git "$K"
git -C "$K" fetch -q origin "$SURUM"
git -C "$K" checkout -q "$SURUM"
cd "$K"
# Kendi setup betiği SageAttention da derliyor; podun CUDA 12'siyle derlenmez ve INT8 yolu onu kullanmaz.
# KANDINSKY_EKLER="hopper": H100'ün 16 bitlik yolu (FlashAttention 3), yalnız kalite_kiyas'ın kandinsky16 kolu kurar, ayrı klasöre
read -ra ekler <<< "${KANDINSKY_EKLER:-consumer int8}"
uv sync -q --frozen --no-dev --inexact "${ekler[@]/#/--extra=}"
.venv/bin/python - <<'PY'
import sys, torch
sys.exit(0 if torch.cuda.is_available() else f"[kandinsky_kurulum] sürücü CUDA {torch.version.cuda} için eski, kart görünmüyor")
PY
echo "$SURUM" > .hazir
echo "[kandinsky_kurulum] hazır"
