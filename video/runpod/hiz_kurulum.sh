#!/usr/bin/env bash
# SageAttention 2 kurulumu (A40 / Ampere sm86 için CUDA çekirdeği). Bir kez çalıştırın, ~5-15 dk derler.
# pip'teki "sageattention" paketi 1.x'tir (yalnızca Triton); 2.x kaynaktan derlenmelidir.
set -euo pipefail
PY=/workspace/envs/video/bin/python
if $PY -c "from importlib.metadata import version; import sys; sys.exit(0 if int(version('sageattention').split('.')[0]) >= 2 else 1)" 2>/dev/null; then
  echo "[✓] SageAttention 2 zaten kurulu"; exit 0
fi
command -v nvcc >/dev/null || { echo "[!] nvcc yok (CUDA devel imajı gerekli). SageAttention 1.x ile devam edilir."; exit 1; }
D=/workspace/apps/SageAttention
[ -d $D ] || git clone -q https://github.com/thu-ml/SageAttention $D
cd $D
export TORCH_CUDA_ARCH_LIST="8.6" EXT_PARALLEL=4 NVCC_APPEND_FLAGS="--threads 8" MAX_JOBS=8
VIRTUAL_ENV=/workspace/envs/video uv pip install triton ninja packaging 2>/dev/null || $PY -m pip install -q triton ninja packaging
$PY -m pip install --no-build-isolation . 2>&1 | tail -3
$PY -c "from importlib.metadata import version; print('[✓] SageAttention', version('sageattention'))"
