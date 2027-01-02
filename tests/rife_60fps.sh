#!/usr/bin/env bash
# GPU'suz RIFE testi: 720p 16 fps testsrc -> 60 fps; kare sayısı ve eşit aralıklı zaman damgaları kontrol edilir.
# Gerekli: python (torch CPU + opencv-python-headless + numpy), ffmpeg, git, curl.
set -euo pipefail
T=${1:-/tmp/rife_test}; mkdir -p $T
[ -d $T/Practical-RIFE ] || git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=30 clone -q --depth 1 https://github.com/hzwer/Practical-RIFE $T/Practical-RIFE
if [ ! -f $T/Practical-RIFE/train_log/flownet.pkl ]; then
  mkdir -p $T/Practical-RIFE/train_log
  for f in flownet.pkl IFNet_HDv3.py RIFE_HDv3.py refine.py; do
    # Hız sınırı: veri akmayan bağlantı 30 sn sonra yeniden denenir; sınırsız curl CI'ı 20 dakika bekletip iptal ettirdi (2 Ocak 2027, #1113)
    curl -sSfL --connect-timeout 20 --speed-limit 1000 --speed-time 30 --retry 6 --retry-delay 5 --retry-all-errors -o $T/Practical-RIFE/train_log/$f https://huggingface.co/lopi999/rife_v4.26/resolve/main/$f
  done
fi
ffmpeg -y -loglevel error -f lavfi -i testsrc2=size=1280x720:rate=16:duration=1 -f lavfi -i sine=f=440:duration=1 \
  -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest $T/in16.mp4
RIFE_REPO=$T/Practical-RIFE python video/runpod/rife_interp.py --video $T/in16.mp4 --fps 60 --out $T/out60.mp4 --cpu
ffprobe -v error -select_streams v -show_entries packet=pts_time -of csv=p=0 $T/out60.mp4 | python -c "
import sys
t = sorted(float(x) for x in sys.stdin if x.strip())
d = sorted({round(b - a, 4) for a, b in zip(t, t[1:])})
print('kare:', len(t), 'aralıklar:', d)
assert len(t) == 60, len(t)           # 1 sn x 60 fps (720p giriş)
assert d == [round(1 / 60, 4)], d     # tek aralık: kare atma / çift kare yok"
ffprobe -v error -select_streams a -show_entries stream=codec_name -of csv=p=0 $T/out60.mp4 | grep -q aac  # ses korundu
echo "RIFE_60FPS_OK"
