#!/usr/bin/env bash
# CI makinesine ffmpeg kurar. Paket sunucusu yanıt vermediğinde apt süresiz bekliyor, 15 dakikalık iş sınırı doluyor ve bütün
# birleştirme sırası duruyordu (24 Ara). Her deneme süre sınırlıdır; üçü de tutmazsa adım kırmızı kalır, atlanmaz.
# apt sıradaki sunucuya yalnız dosya hiç gelmezse geçer, yavaş gelen dosyayı sonuna kadar bekler: üç deneme de aynı yavaş
# sunucuda kesiliyordu (25 Ara). Bu yüzden her deneme başka sunucudan başlar. Paketler imzalı, sunucunun hangisi olduğu önemsiz.
set -uo pipefail
SUNUCULAR=(http://azure.archive.ubuntu.com/ubuntu/ https://archive.ubuntu.com/ubuntu/ https://mirrors.edge.kernel.org/ubuntu/)
LISTE=/etc/apt/apt-mirrors.txt          # GitHub makinesinin sunucu listesi
APT=(-q -o Acquire::Retries=1 -o Acquire::http::Timeout=10 -o Acquire::https::Timeout=10 -o DPkg::Lock::Timeout=60)
for deneme in 1 2 3; do
  if [ -f "$LISTE" ]; then
    for i in 0 1 2; do printf '%s\tpriority:%d\n' "${SUNUCULAR[(deneme - 1 + i) % 3]}" $((i + 1)); done | sudo tee "$LISTE"
  fi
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
