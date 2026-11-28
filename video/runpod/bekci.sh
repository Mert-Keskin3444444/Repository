#!/usr/bin/env bash
# Maliyet bekçisi: pod boşta kalırsa veya oturum bütçesini aşarsa pod'u durdurur.
# Kullanım (oturum başında):  nohup bash /workspace/video/runpod/bekci.sh 90 15 > /workspace/bekci.log 2>&1 &
#   1. argüman: oturum üst sınırı, dakika (varsayılan 90  -> A40 0,59 $/sa ile en fazla ~0,89 $)
#   2. argüman: boşta kalma sınırı, dakika (varsayılan 15; GPU kullanımı %5 altı = boşta)
# Durdurmak (Stop) volume'u ve /workspace'i korur; yalnızca container disk sıfırlanır.
UST_DK=${1:-90}
BOS_DK=${2:-15}
BASLA=$(date +%s)
BOS_SAYAC=0

durdur() {
  echo "$(date -u +%FT%TZ) DURDURULUYOR: $1"
  sync
  runpodctl stop pod "$RUNPOD_POD_ID" || runpodctl pod stop "$RUNPOD_POD_ID"
}

while true; do
  sleep 60
  GECEN=$(( ($(date +%s) - BASLA) / 60 ))
  KULLANIM=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1 | tr -d ' ')
  if [ "${KULLANIM:-0}" -lt 5 ]; then BOS_SAYAC=$((BOS_SAYAC + 1)); else BOS_SAYAC=0; fi
  echo "$(date -u +%FT%TZ) gecen=${GECEN}dk gpu=%${KULLANIM} bos=${BOS_SAYAC}dk"
  [ "$GECEN" -ge "$UST_DK" ] && { durdur "oturum sınırı ${UST_DK} dk doldu"; exit 0; }
  [ "$GECEN" -ge 10 ] && [ "$BOS_SAYAC" -ge "$BOS_DK" ] && { durdur "${BOS_DK} dk boşta"; exit 0; }
done
