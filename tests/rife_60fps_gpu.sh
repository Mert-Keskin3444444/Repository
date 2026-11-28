#!/usr/bin/env bash
# Pod (GPU) doğrulaması: 720p 16 fps klip -> hd60 (1080p60) ve rife_interp fp16/fp32 süre karşılaştırması.
#   bash tests/rife_60fps_gpu.sh [KLIP.mp4]     (klip verilmezse 5 sn 1280x720 testsrc üretilir)
# Çıktı sonunda: GPU60_OK  ya da hata ile çıkış.
set -euo pipefail
PY=${PY:-/workspace/envs/video/bin/python}; V=${VIDEO_DIR:-/workspace/video}; T=${T:-/workspace/video/outputs/test60}
mkdir -p $T
IN=${1:-$T/in720_16.mp4}
[ -f "$IN" ] || ffmpeg -y -loglevel error -f lavfi -i testsrc2=size=1280x720:rate=16:duration=5 \
  -f lavfi -i sine=f=440:duration=5 -c:v libx264 -pix_fmt yuv420p -c:a aac -shortest "$IN"
kontrol(){  # $1 dosya, $2 beklenen genişlik
  ffprobe -v error -select_streams v -show_entries packet=pts_time -of csv=p=0 "$1" | python3 -c "
import sys; t=sorted(float(x) for x in sys.stdin if x.strip()); d=sorted({round(b-a,4) for a,b in zip(t,t[1:])})
print('  kare:', len(t), 'aralıklar:', d); assert d==[round(1/60,4)], d"
  ffprobe -v error -select_streams v -show_entries stream=width,height,r_frame_rate -of csv=p=0 "$1"
  ffprobe -v error -select_streams v -show_entries stream=width -of csv=p=0 "$1" | grep -qx "$2"
  python3 - "$IN" "$1" <<'PY'
import subprocess, sys
d = lambda f: float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]))
a, b = d(sys.argv[1]), d(sys.argv[2]); print(f"  süre: giriş {a:.3f} sn, çıkış {b:.3f} sn"); assert abs(a-b) < 0.1, (a, b)
PY
}
echo "== 1) rife_interp fp16 (varsayılan) ve fp32, 720p -> 60 fps"
for m in "" "--fp32"; do s=$(date +%s.%N)
  $PY $V/rife_interp.py --video "$IN" --fps 60 --out $T/r60${m:+_fp32}.mp4 $m | tail -1
  echo "  süre ${m:-fp16}: $(python3 -c "print(round($(date +%s.%N)-$s,1))") sn"; kontrol $T/r60${m:+_fp32}.mp4 1280; done
echo "== 2) hd60 (ESRGAN -> 1080p -> RIFE 60 fps)"
s=$(date +%s.%N); $PY $V/hd60.py --video "$IN" --out $T/hd60.mp4 | tail -3
echo "  süre hd60: $(python3 -c "print(round($(date +%s.%N)-$s,1))") sn"; kontrol $T/hd60.mp4 1920
echo "GPU60_OK"
