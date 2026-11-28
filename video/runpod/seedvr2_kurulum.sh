#!/usr/bin/env bash
# İsteğe bağlı: SeedVR2 video büyütücüyü kurar (hd60 --upscaler seedvr2 için). Otomatik çalışmaz.
#   bash /workspace/video/seedvr2_kurulum.sh            # 3B fp16 (~7.3 GB disk, önerilen)
#   SEEDVR2_MODEL=seedvr2_ema_3b_fp8_e4m3fn.safetensors bash seedvr2_kurulum.sh   # ~3.9 GB, disk darsa
# Sürüm sabit: numz/ComfyUI-SeedVR2_VideoUpscaler v2.5.23 (bağımsız inference_cli.py, ComfyUI gerekmez).
set -euo pipefail
W=/workspace; R=$W/apps/SeedVR2; MD=$W/models/SEEDVR2; TAG=v2.5.23
DIT=${SEEDVR2_MODEL:-seedvr2_ema_3b_fp16.safetensors}
export HF_HOME=$W/hf HF_HUB_ENABLE_HF_TRANSFER=1
[ -x $W/envs/video/bin/python ] || { echo "[!] Önce ana kurulum gerekli (kurulum.sh)"; exit 1; }
echo "[i] Boş disk: $(df -h --output=avail $W | tail -1)  (gereken ~$( [[ $DIT == *fp8* ]] && echo 4 || echo 8) GB)"
[ -d $R ] || git clone -q --depth 1 --branch $TAG https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler $R
# Paylaşılan video ortamı: Wan üretimini bozmamak için hiçbir mevcut paket değiştirilmez.
# 1) SeedVR2'nin istediği diffusers/peft/torch sürümleri zaten var mı? Yoksa yükseltme YAPMA, dur.
PY=$W/envs/video/bin/python
$PY - <<'CHK' || { echo "[!] Ortam SeedVR2 için uygun değil; paylaşılan ortam değiştirilmedi. Durdu."; exit 1; }
from importlib.metadata import version as v
from packaging.version import Version as V
need = {"diffusers": "0.33.1", "peft": "0.17.0", "torch": "2.4"}
bad = [f"{k} {v(k)} < {m}" for k, m in need.items() if V(v(k).split("+")[0]) < V(m)]
print("[i] Mevcut:", ", ".join(f"{k} {v(k)}" for k in need))
if bad: print("[!] Eski:", "; ".join(bad)); raise SystemExit(1)
CHK
# 2) Yalnızca eksik olan küçük paketler, tam sürümle. Önce deneme kurulumu: mevcut bir paket değişecekse dur.
EKSIK=()
for spec in omegaconf==2.3.0 einops==0.8.2 rotary-embedding-torch==0.9.2 psutil==7.2.2; do
  mod=${spec%%==*}; mod=${mod//-/_}
  $PY -c "import $mod" 2>/dev/null || EKSIK+=("$spec")
done
if [ ${#EKSIK[@]} -gt 0 ]; then
  PLAN=$(VIRTUAL_ENV=$W/envs/video uv pip install --dry-run "${EKSIK[@]}" 2>&1) || { echo "$PLAN"; exit 1; }
  echo "$PLAN"
  if echo "$PLAN" | grep -qE '^ - '; then
    echo "[!] Bu kurulum mevcut paketleri değiştirecekti (yukarıda '-' satırları). Paylaşılan ortam korunuyor, durdu."; exit 1
  fi
  VIRTUAL_ENV=$W/envs/video uv pip install -q "${EKSIK[@]}"
fi
mkdir -p $MD
REPO=numz/SeedVR2_comfyUI; [[ $DIT == *mixed* || $DIT == *.gguf ]] && REPO=AInVFX/SeedVR2_comfyUI
$W/envs/video/bin/hf download $REPO "$DIT" ema_vae_fp16.safetensors --local-dir $MD
echo "$DIT" > $MD/VARSAYILAN
echo "[✓] SeedVR2 hazır. Deneme: hd60 --video outputs/x.mp4 --upscaler seedvr2"
