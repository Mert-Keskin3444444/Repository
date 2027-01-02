#!/usr/bin/env bash
# GPU'suz RIFE dayanıklılık testi: hiçbir girdide sonsuza kadar takılmamalı.
#  1) ses videodan kısa  -> bitmeli, video süresi korunmalı, ses sessizlikle uzamalı
#  2) ses videodan uzun  -> bitmeli, çıktı video süresinde kesilmeli
#  3) sessiz video       -> bitmeli
#  4) olmayan dosya      -> süre sınırı içinde hata vermeli
#  5) bozuk dosya        -> süre sınırı içinde hata vermeli
# Gerekli: python (torch CPU + opencv-python-headless + numpy), ffmpeg, git, curl.
set -euo pipefail
T=${1:-/tmp/rife_test}; mkdir -p $T
[ -d $T/Practical-RIFE ] || git clone -q --depth 1 https://github.com/hzwer/Practical-RIFE $T/Practical-RIFE
if [ ! -f $T/Practical-RIFE/train_log/flownet.pkl ]; then
  mkdir -p $T/Practical-RIFE/train_log
  for f in flownet.pkl IFNet_HDv3.py RIFE_HDv3.py refine.py; do
    curl -sSfL --connect-timeout 20 --speed-limit 1000 --speed-time 30 --retry 6 --retry-delay 5 --retry-all-errors -o $T/Practical-RIFE/train_log/$f https://huggingface.co/lopi999/rife_v4.26/resolve/main/$f
  done
fi
export RIFE_REPO=$T/Practical-RIFE
R="timeout 180 python video/runpod/rife_interp.py --cpu"
sure(){ ffprobe -v error -select_streams $2 -show_entries stream=duration -of csv=p=0 "$1" | head -1; }
yakin(){ python -c "import sys; a,b,tol=map(float,sys.argv[1:]); assert abs(a-b)<=tol, (a,b)" "$@"; }

# Wan çıktısı gibi: 81 kare @16 fps = 5.06 sn
ffmpeg -y -loglevel error -f lavfi -i testsrc2=size=320x180:rate=16 -f lavfi -i sine=duration=2 -frames:v 81 \
  -c:v libx264 -pix_fmt yuv420p -c:a aac $T/kisa_ses.mp4
$R --video $T/kisa_ses.mp4 --multi 2 --out $T/kisa_ses_32.mp4
yakin "$(sure $T/kisa_ses_32.mp4 v)" 5.06 0.1 && yakin "$(sure $T/kisa_ses_32.mp4 a)" 5.06 0.15
echo "1) kısa ses: OK"

ffmpeg -y -loglevel error -f lavfi -i testsrc2=size=320x180:rate=16:duration=1 -f lavfi -i sine=duration=3 \
  -c:v libx264 -pix_fmt yuv420p -c:a aac $T/uzun_ses.mp4
$R --video $T/uzun_ses.mp4 --fps 60 --out $T/uzun_ses_60.mp4
yakin "$(sure $T/uzun_ses_60.mp4 v)" 1.0 0.05 && yakin "$(sure $T/uzun_ses_60.mp4 a)" 1.0 0.1
echo "2) uzun ses: OK"

ffmpeg -y -loglevel error -f lavfi -i testsrc2=size=320x180:rate=16:duration=1 -c:v libx264 -pix_fmt yuv420p $T/sessiz.mp4
$R --video $T/sessiz.mp4 --fps 60 --out $T/sessiz_60.mp4
yakin "$(sure $T/sessiz_60.mp4 v)" 1.0 0.05
echo "3) sessiz: OK"

hata_vermeli(){  # timeout (124) takılma demektir; 0 da yanlış (çıktı üretilmemeli)
  set +e; $R --video "$1" --fps 60 --out $T/x.mp4 >/dev/null 2>&1; rc=$?; set -e
  [ $rc -ne 0 ] && [ $rc -ne 124 ] || { echo "beklenen hata yok (rc=$rc): $1"; exit 1; }
}
hata_vermeli $T/olmayan.mp4; echo "4) olmayan dosya: OK"
echo "bu bir video değil" > $T/bozuk.mp4; hata_vermeli $T/bozuk.mp4; echo "5) bozuk dosya: OK"
echo "RIFE_TAKILMA_OK"
