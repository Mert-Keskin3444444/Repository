#!/usr/bin/env bash
# SageAttention 2 kurulumu (A40 / Ampere sm86 için CUDA çekirdeği). Bir kez çalıştırın, ~5-15 dk derler.
# pip'teki "sageattention" paketi 1.x'tir (yalnızca Triton); 2.x kaynaktan derlenmelidir.
#
# Sabit sürüm: v2.2.0 (commit eb615cf6). setup.py SUPPORTED_ARCHS = 8.0, 8.6, 8.9, 9.0, 12.0 -> sm86 (A40) destekli.
# Gereksinim (README): python>=3.9, torch>=2.3.0, triton>=3.0.0, nvcc CUDA >= 12.0 (sm86 için ek şart yok).
# Kurulu torch'a dokunmaz: --no-deps --no-build-isolation ile derlenir, sonra torch sürümü değişmedi mi kontrol edilir.
set -euo pipefail
# Hangi python ortamına kurulacağı: sunucu (server_main) /workspace/pyenv'de çalışır, bench (oturum.sh)
# /workspace/envs/video'da. Varsayılan eskisi gibi envs/video; sunucu için:
#   HIZ_PY=/workspace/pyenv/bin/python bash hiz_kurulum.sh
# (Faz C, 13 Ara: Sage yalnızca envs/video'ya kuruluydu, sunucu "No module named sageattention" ile SDPA'da kaldı.)
PY="${HIZ_PY:-/workspace/envs/video/bin/python}"
[ -x "$PY" ] || { echo "[!] python bulunamadı: $PY (HIZ_PY ile verin)"; exit 1; }
SAGE_TAG=v2.2.0
SAGE_COMMIT=eb615cf6cf4d221338033340ee2de1c37fbdba4a
if $PY -c "from importlib.metadata import version; import sys; sys.exit(0 if int(version('sageattention').split('.')[0]) >= 2 else 1)" 2>/dev/null; then
  echo "[✓] SageAttention 2 zaten kurulu"; exit 0
fi
command -v nvcc >/dev/null || { echo "[!] nvcc yok (CUDA devel imajı gerekli). SageAttention 1.x ile devam edilir."; exit 1; }
nvcc --version | grep -q "release 1[2-9]" || { echo "[!] nvcc CUDA >= 12.0 gerekli: $(nvcc --version | tail -1)"; exit 1; }
TORCH_ONCE=$($PY -c "import torch; print(torch.__version__)")
$PY - <<'PY'
import torch, sys
from packaging.version import parse
if parse(torch.__version__.split("+")[0]) < parse("2.3.0"):
    sys.exit(f"[!] torch>=2.3.0 gerekli, kurulu: {torch.__version__}")
try:
    import triton
    if parse(triton.__version__) < parse("3.0.0"):
        sys.exit(f"[!] triton>=3.0.0 gerekli, kurulu: {triton.__version__}")
except ImportError:
    sys.exit("[!] triton yok (torch ile gelmesi gerekirdi); torch'u yükseltmemek için elle kurulmadı.")
PY
D=/workspace/apps/SageAttention
[ -d $D/.git ] || git clone -q --branch $SAGE_TAG https://github.com/thu-ml/SageAttention $D
git -C $D fetch -q --depth 1 origin $SAGE_COMMIT 2>/dev/null || true
git -C $D checkout -q $SAGE_COMMIT
cd $D
$PY -m pip install -q ninja packaging  # yalnızca derleme araçları; torch'u çekmez
export TORCH_CUDA_ARCH_LIST="8.6" EXT_PARALLEL=4 NVCC_APPEND_FLAGS="--threads 8" MAX_JOBS=8
$PY -m pip install --no-deps --no-build-isolation . 2>&1 | tail -3
TORCH_SONRA=$($PY -c "import torch; print(torch.__version__)")
[ "$TORCH_ONCE" = "$TORCH_SONRA" ] || { echo "[!] torch sürümü değişti ($TORCH_ONCE -> $TORCH_SONRA)!"; exit 1; }
$PY -c "from importlib.metadata import version; print('[✓] SageAttention', version('sageattention'), '| torch', '$TORCH_SONRA')"
