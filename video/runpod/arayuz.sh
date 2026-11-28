#!/usr/bin/env bash
# Video Stüdyosu web arayüzünü başlatır (arka planda). RunPod > Connect > HTTP Service [Port 7860]
# Adres herkese açık olduğu için şifre korumalıdır: kullanıcı adı "mert", şifre aşağıda yazdırılır.
source /workspace/video/ortam.sh >/dev/null
mkdir -p /workspace/logs
SIFRE_DOSYASI=/workspace/video/.arayuz_sifre
[ -s "$SIFRE_DOSYASI" ] || { tr -dc 'a-z0-9' </dev/urandom | head -c 10 > "$SIFRE_DOSYASI"; chmod 600 "$SIFRE_DOSYASI"; }
pkill -f '[v]ideo/app.py' 2>/dev/null
STUDYO_SIFRE="$(cat "$SIFRE_DOSYASI")" HF_HUB_OFFLINE=1 nohup /workspace/envs/video/bin/python /workspace/video/app.py \
  > /workspace/logs/arayuz.log 2>&1 &
echo "Arayüz açıldı: Connect > HTTP 7860. Model arkada yükleniyor (sayfada durum görünür). 20 dk boşta kalırsa pod kendini durdurur (STUDYO_BOSTA_DK=0 ile kapatılır)."
echo "Giriş: kullanıcı adı mert, şifre $(cat "$SIFRE_DOSYASI")   (değiştirmek için $SIFRE_DOSYASI dosyasını düzenle)"
echo "Günlük: /workspace/logs/arayuz.log"
