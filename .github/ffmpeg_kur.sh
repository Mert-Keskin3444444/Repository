#!/usr/bin/env bash
# CI makinesine ffmpeg kurar. Paket sunucusu yanıt vermediğinde apt süresiz bekliyor, 15 dakikalık iş sınırı doluyor ve bütün
# birleştirme sırası duruyordu (24 Ara). Her deneme süre sınırlıdır; üçü de tutmazsa adım kırmızı kalır, atlanmaz.
set -uo pipefail
APT=(-qq -o Acquire::Retries=3 -o Acquire::http::Timeout=20 -o Acquire::https::Timeout=20 -o DPkg::Lock::Timeout=60)
for deneme in 1 2 3; do
  sudo dpkg --configure -a          # önceki deneme paket açılırken kesildiyse
  if sudo timeout 60 apt-get "${APT[@]}" update && sudo timeout 120 apt-get "${APT[@]}" install -y ffmpeg; then
    ffmpeg -hide_banner -version | head -1
    exit 0
  fi
  echo "::warning::ffmpeg kurulamadı (deneme $deneme/3)"
  sleep $((deneme * 5))
done
echo "::error::ffmpeg üç denemede kurulamadı"
exit 1
