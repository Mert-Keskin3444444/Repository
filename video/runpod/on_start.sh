#!/usr/bin/env bash
# Pod her boot'ta otomatik calisir.
# RunPod pod startup komutu (zaten ayarli):
#   bash <(curl -fsSL "https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod/on_start.sh")

set -e

# ffmpeg pod image'inda yok; imageio_ffmpeg binary'sini sisteme bagla.
ln -sf /workspace/envs/video/lib/python3.12/site-packages/imageio_ffmpeg/binaries/ffmpeg-linux-x86_64-v9.0.2 /usr/local/bin/ffmpeg
echo "[on_start] ffmpeg symlink olusturuldu: $(ffmpeg -version 2>&1 | head -1 || echo 'ffmpeg bulunamadi')"

# BUG-9 FIX: Eski kisisel branch hardcoded'di; yeni pod'lar eski server.py cekiyordu.
BRANCH="main"
BASE="https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/${BRANCH}/video/runpod"
SCRIPT=/root/sunucu_baslat.sh

echo "[on_start] Sunucu baslama scripti indiriliyor..."
curl -fsSL "${BASE}/sunucu_baslat.sh" -o "$SCRIPT"
chmod +x "$SCRIPT"

echo "[on_start] Sunucu baslatiliyor..."
# sunucu_baslat.sh /health 300 sn icinde gelmezse exit 1 verir (ilk 14B yuklemesi daha uzun surebilir).
# set -e burada betigi oldurup "exec sleep infinity"ye ulastirmazsa konteyner surekli yeniden baslar
# (yukleme hic bitmez). Hata loglanir, konteyner canli kalir, sunucu arka planda yuklemeye devam eder.
bash "$SCRIPT" || echo "[on_start] UYARI: sunucu_baslat.sh hata verdi (kod $?), log: /tmp/server.log"

# Container main process'i canli tut, yoksa RunPod surekli yeniden baslatir
exec sleep infinity
