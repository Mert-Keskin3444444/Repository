#!/usr/bin/env bash
# CI makinesine ffmpeg kurar. Paket sunucusu yanıt vermediğinde apt süresiz bekliyor, 15 dakikalık iş sınırı doluyor ve bütün
# birleştirme sırası duruyordu (24 Ara). Her deneme süre sınırlıdır; üçü de tutmazsa adım kırmızı kalır, atlanmaz.
# apt sıradaki sunucuya yalnız dosya hiç gelmezse geçer, yavaş gelen dosyayı sonuna kadar bekler: üç deneme de aynı yavaş
# sunucuda kesiliyordu (25 Ara). Bu yüzden her deneme başka sunucudan başlar. Paketler imzalı, sunucunun hangisi olduğu önemsiz.
set -uo pipefail
SUNUCULAR=(http://azure.archive.ubuntu.com/ubuntu/ https://archive.ubuntu.com/ubuntu/ https://mirrors.edge.kernel.org/ubuntu/)
LISTE=/etc/apt/apt-mirrors.txt          # GitHub makinesinin sunucu listesi
APT=(-q -o Acquire::Retries=1 -o Acquire::http::Timeout=10 -o Acquire::https::Timeout=10 -o DPkg::Lock::Timeout=60)

# Pod Ubuntu 22.04, ffmpeg'i 4.4.2; buradaki 8'e çıkmıştı ve aradaki farkı hiçbir test görmüyordu: "-fps_mode" burada geçti, podda büyütme
# denetimini hiç başlatmayacaktı (28 Aralık). Podun sürümü kendi kitaplıklarıyla ayrı klasöre açılır, sistemin paketlerine karışmaz.
pod_ffmpeg() {
  local kok=/opt/ffmpeg44 is sunucu
  is=$(mktemp -d) && mkdir -p "$is"/{lists,arsiv}/partial && : > "$is/status" && sudo mkdir -p "$kok" || return 1
  for sunucu in http://azure.archive.ubuntu.com/ubuntu https://archive.ubuntu.com/ubuntu; do
    printf 'deb [arch=amd64 signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] %s %s main universe\n' "$sunucu" jammy "$sunucu" jammy-updates > "$is/kaynak.list"
    local ayar=("${APT[@]}" -o Dir::State::lists="$is/lists" -o Dir::State::status="$is/status" -o Dir::Cache="$is" -o Dir::Cache::archives="$is/arsiv"
      -o Dir::Etc::sourcelist="$is/kaynak.list" -o Dir::Etc::sourceparts=/yok -o Dir::Etc::preferencesparts=/yok -o Acquire::Languages=none
      -o APT::Architecture=amd64 -o APT::Architectures=amd64 -o APT::Sandbox::User=root)
    sudo timeout 40 apt-get "${ayar[@]}" update && sudo timeout 90 apt-get "${ayar[@]}" install -y --no-install-recommends --download-only ffmpeg && break
  done
  ls "$is"/arsiv/ffmpeg_*.deb || return 1
  for p in "$is"/arsiv/*.deb; do sudo dpkg-deb -x "$p" "$kok" || return 1; done
  sudo rm -rf "$is"
  local k=$kok/usr/lib/x86_64-linux-gnu ad
  for ad in ffmpeg ffprobe; do
    printf '#!/bin/sh\nexec %s --library-path %s %s "$@"\n' "$kok/lib/x86_64-linux-gnu/ld-linux-x86-64.so.2" \
      "$kok/lib/x86_64-linux-gnu:$k:$k/blas:$k/lapack:$k/pulseaudio" "$kok/usr/bin/$ad" > "/tmp/$ad"
    "$BASH" -c 'sh "$1" -version > /dev/null' _ "/tmp/$ad" || return 1
    sudo install -m 755 "/tmp/$ad" "/usr/local/bin/$ad"
  done
}

for deneme in 1 2 3; do
  if [ -f "$LISTE" ]; then
    for i in 0 1 2; do printf '%s\tpriority:%d\n' "${SUNUCULAR[(deneme - 1 + i) % 3]}" $((i + 1)); done | sudo tee "$LISTE"
  fi
  sudo dpkg --configure -a          # önceki deneme paket açılırken kesildiyse
  if sudo timeout 60 apt-get "${APT[@]}" update && sudo timeout 120 apt-get "${APT[@]}" install -y ffmpeg; then
    pod_ffmpeg || echo "::warning::podun ffmpeg 4.4 sürümü kurulamadı, testler makinenin sürümüyle koşuyor"
    ffmpeg -hide_banner -version | head -1
    exit 0
  fi
  echo "::warning::ffmpeg kurulamadı (deneme $deneme/3)"
  sleep $((deneme * 5))
done
echo "::error::ffmpeg üç denemede kurulamadı"
exit 1
