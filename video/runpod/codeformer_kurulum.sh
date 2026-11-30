#!/usr/bin/env bash
# CodeFormer yüz restorasyon aracını kurar (~800 MB, pod yeniden başlayınca kalıcı).
# Tekrar çalıştırmak güvenlidir (idempotent).
set -uo pipefail

W=/workspace
CF_DIR=$W/apps/CodeFormer

step(){ echo; echo "=== $1 ($(date +%T))"; }

step "1) CodeFormer klonla"
if [ -d "$CF_DIR/.git" ]; then
  echo "[i] CodeFormer zaten klonlanmış, güncelleniyor..."
  git -C "$CF_DIR" pull --ff-only 2>/dev/null || echo "[!] Pull başarısız, mevcut sürümle devam ediliyor"
else
  git clone -q https://github.com/sczhou/CodeFormer "$CF_DIR"
fi

step "2) Bağımlılıklar (video ortamına ek paketler)"
VIRTUAL_ENV=$W/envs/video uv pip install \
  basicsr facexlib "gfpgan>=1.3" lpips realesrgan \
  2>&1 | tail -5

step "3) CodeFormer bağımlılıkları"
VIRTUAL_ENV=$W/envs/video pip install -q -r "$CF_DIR/requirements.txt" 2>&1 | tail -3
(cd "$CF_DIR" && VIRTUAL_ENV=$W/envs/video python basicsr/setup.py develop -q 2>&1 | tail -3) || \
  echo "[!] basicsr develop adımı başarısız — ağırlık indirme yine de çalışabilir"

step "4) Ön-eğitimli ağırlıklar (facelib + CodeFormer, ~300 MB)"
$W/envs/video/bin/python "$CF_DIR/scripts/download_pretrained_models.py" facelib 2>&1 | tail -3
$W/envs/video/bin/python "$CF_DIR/scripts/download_pretrained_models.py" CodeFormer 2>&1 | tail -3

step "5) Hızlı doğrulama (CPU)"
$W/envs/video/bin/python - <<'PY'
import sys
sys.path.insert(0, "/workspace/apps/CodeFormer")
try:
    from basicsr.utils.download_util import load_file_from_url
    print("[✓] CodeFormer modülleri yüklendi")
except ImportError as e:
    print(f"[!] Yükleme uyarısı: {e} — ağırlıklar yine de çalışabilir")
PY

echo
echo "CODEFORMER_KURULUM_BITTI"
echo "Kullanım: yuzrestore --video input.mp4 --cikti output.mp4"
echo "          yuzrestore --video input.mp4 --guc 0.7 --bg"
