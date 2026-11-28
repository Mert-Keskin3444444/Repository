#!/usr/bin/env bash
# Maliyet bekçisi: pod gerçekten boşta kalırsa veya oturum sınırını aşarsa pod'u durdurur.
# Kullanım (oturum başında):  nohup bash /workspace/video/runpod/bekci.sh 75 1 > /workspace/bekci.log 2>&1 &
#   1. argüman: oturum üst sınırı, dakika (varsayılan 75 -> A40 0,59 $/sa ile en fazla ~0,74 $)
#   2. argüman: boşta kalma sınırı, dakika (varsayılan 1)
#   3. argüman: açılış toleransı, dakika (varsayılan 5; pod açılıp kurulum başlarken durdurmaz)
#
# "Boşta" = aynı anda HEPSİ doğru, 10 sn'lik her ölçümde:
#   - GPU kullanımı < %5
#   - CPU kullanımı < %15 (model yükleme, ffmpeg, pip derleme CPU kullanır)
#   - ağ trafiği < 1 MB/s (model / paket indirme sürüyorsa)
#   - disk okuma+yazma < 5 MB/s (model ağırlıkları volume'dan okunurken)
#   - son 1 dk içinde arayüze (7860) ya da Jupyter'e (8888) yeni bağlantı yok
# Herhangi biri çalışıyorsa sayaç sıfırlanır. Böylece 1 dk sınırı uzun indirme veya
# model yükleme sırasında pod'u öldürmez; yalnızca kimse bir şey yapmıyorsa durdurur.
# Durdurmak (Stop) volume'u ve /workspace'i korur; yalnızca container disk sıfırlanır.
# Elle bekletmek için: touch /workspace/BEKCI_BEKLE  (dosya durdukça durdurmaz; işin bitince sil)

UST_DK=${1:-75}
BOS_DK=${2:-1}
TOLERANS_DK=${3:-5}
ADIM=10
BOS_SINIR=$(( BOS_DK * 60 / ADIM ))
BASLA=$(date +%s)
BOS_SAYAC=0

cpu_oku() { awk '/^cpu /{print $2+$3+$4+$5+$6+$7+$8, $5+$6}' /proc/stat; }
ag_oku()  { awk 'NR>2 && $1!~/lo:/{s+=$2+$10} END{print s+0}' /proc/net/dev; }
disk_oku(){ awk '$3!~/^(loop|ram)/{s+=$6+$10} END{print s*512}' /proc/diskstats; }
baglanti(){ ss -Htn state established '( sport = :7860 or sport = :8888 )' 2>/dev/null | wc -l; }

durdur() {
  echo "$(date -u +%FT%TZ) DURDURULUYOR: $1"
  sync
  runpodctl stop pod "$RUNPOD_POD_ID" || runpodctl pod stop "$RUNPOD_POD_ID"
  exit 0
}

read CT0 CI0 < <(cpu_oku); AG0=$(ag_oku); DK0=$(disk_oku); BAG0=$(baglanti)
while true; do
  sleep $ADIM
  read CT1 CI1 < <(cpu_oku); AG1=$(ag_oku); DK1=$(disk_oku); BAG1=$(baglanti)
  DT=$(( CT1 - CT0 )); [ "$DT" -le 0 ] && DT=1
  CPU=$(( 100 * (DT - (CI1 - CI0)) / DT ))
  AG=$(( (AG1 - AG0) / ADIM / 1048576 ))
  DSK=$(( (DK1 - DK0) / ADIM / 1048576 ))
  GPU=$(nvidia-smi --query-gpu=utilization.gpu --format=csv,noheader,nounits | head -1 | tr -d ' ')
  CT0=$CT1; CI0=$CI1; AG0=$AG1; DK0=$DK1
  YENI_BAG=0; [ "$BAG1" -gt 0 ] && [ "$BAG1" -ne "$BAG0" ] && YENI_BAG=1; BAG0=$BAG1

  if [ "${GPU:-0}" -lt 5 ] && [ "$CPU" -lt 15 ] && [ "$AG" -lt 1 ] && [ "$DSK" -lt 5 ] \
     && [ "$YENI_BAG" -eq 0 ] && [ ! -e /workspace/BEKCI_BEKLE ]; then
    BOS_SAYAC=$((BOS_SAYAC + 1))
  else
    BOS_SAYAC=0
  fi

  GECEN=$(( ($(date +%s) - BASLA) / 60 ))
  echo "$(date -u +%FT%TZ) gecen=${GECEN}dk gpu=%${GPU} cpu=%${CPU} ag=${AG}MB/s disk=${DSK}MB/s bos=$((BOS_SAYAC*ADIM))sn"
  [ "$GECEN" -ge "$UST_DK" ] && durdur "oturum sınırı ${UST_DK} dk doldu"
  [ "$GECEN" -ge "$TOLERANS_DK" ] && [ "$BOS_SAYAC" -ge "$BOS_SINIR" ] && durdur "${BOS_DK} dk tamamen boşta"
done
