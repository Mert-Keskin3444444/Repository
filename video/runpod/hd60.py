#!/usr/bin/env python3
"""Videoyu 1080p + sabit 60 fps yapar: Real-ESRGAN x2 -> 1080p -> RIFE -> tam 60 fps.
  python hd60.py --video outputs/x.mp4  [--out outputs/x_1080p60.mp4] [--fps 60] [--scale 1.0]

Önceki sürüme göre farklar (hız + kalite):
  * Ara dosya yok: kareler GPU'da kalır, doğrudan ffmpeg'e akar (eski mp4v ara kodlaması kaliteyi düşürüyordu).
  * RIFE fp16 (autocast) çalışır.
  * 16 fps -> 60 fps tam zamanlamayla: her çıkış karesi için gerçek ara zaman (t = k*16/60) hesaplanır.
    Eski yol 64 fps üretip ffmpeg'le 60'a düşürüyordu; bu her 16 karede bir kare atıp takılma yapıyordu
    ve gereksiz %7 fazla RIFE hesabı demekti.
"""
import argparse, math, os, subprocess, sys, time
import cv2, numpy as np, torch
from torch.nn import functional as F
from spandrel import ModelLoader

W = "/workspace/loras/RealESRGAN_x2plus.pth"
R = "/workspace/apps/Practical-RIFE"

p = argparse.ArgumentParser()
p.add_argument("--video", required=True)
p.add_argument("--out", default=None)
p.add_argument("--fps", type=int, default=60)
p.add_argument("--scale", type=float, default=1.0, help="RIFE akış ölçeği (1.0 = 1080p için önerilen)")
p.add_argument("--crf", type=int, default=16)
a = p.parse_args()
out = a.out or os.path.splitext(a.video)[0] + f"_1080p{a.fps}.mp4"
t0 = time.time()
torch.set_grad_enabled(False)
dev = torch.device("cuda")

# 1) kareleri oku
cap = cv2.VideoCapture(a.video)
src_fps = cap.get(cv2.CAP_PROP_FPS) or 16.0
fr = []
while True:
    ok, f = cap.read()
    if not ok:
        break
    fr.append(f)
if not fr:
    sys.exit(f"[!] Kare okunamadı: {a.video}")
h, w = fr[0].shape[:2]
tw, th = (1920, 1080) if w >= h else (1080, 1920)

# 2) Real-ESRGAN x2 -> 1080p, sonuç GPU'da uint8 RGB olarak tutulur (81 kare ~0.5 GB)
m = ModelLoader().load_from_file(W).to(dev).eval().half()
up = []
for i in range(0, len(fr), 4):
    b = torch.from_numpy(np.stack([x[:, :, ::-1] for x in fr[i:i + 4]]).copy()).to(dev).permute(0, 3, 1, 2).half() / 255.
    y = m(b).clamp(0, 1).float()
    y = F.interpolate(y, size=(th, tw), mode="bicubic", antialias=True).clamp(0, 1)
    up.extend((y * 255).round().byte())  # her biri 3 x th x tw
del m, fr
torch.cuda.empty_cache()
print(f"[i] Büyütme bitti: {len(up)} kare {w}x{h} -> {tw}x{th} ({time.time() - t0:.0f} sn)")

# 3) RIFE ile tam hedef fps
sys.path[:0] = [R, R + "/train_log"]
from train_log.RIFE_HDv3 import Model  # noqa: E402

rife = Model()
rife.load_model(R + "/train_log", -1)
rife.eval()
rife.device()
ph, pw = ((th - 1) // 64 + 1) * 64, ((tw - 1) // 64 + 1) * 64
_pad = {}


def pad(i):
    if i not in _pad:
        if len(_pad) > 2:
            _pad.pop(min(_pad))
        _pad[i] = F.pad(up[i].float().unsqueeze(0) / 255., (0, pw - tw, 0, ph - th))
    return _pad[i]


n = len(up)
sure = (n - 1) / src_fps
n_out = int(math.floor(sure * a.fps + 1e-6)) + 1
enc = subprocess.Popen(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tw}x{th}", "-r", str(a.fps),
     "-i", "-", "-i", a.video, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-preset", "medium",
     "-crf", str(a.crf), "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out],
    stdin=subprocess.PIPE)
for k in range(n_out):
    t = k * src_fps / a.fps
    i = min(int(math.floor(t + 1e-6)), n - 1)
    frac = t - i
    if frac < 1e-3 or i >= n - 1:
        img = up[i]
    else:
        with torch.autocast("cuda", dtype=torch.float16):
            mid = rife.inference(pad(i), pad(i + 1), frac, a.scale)
        img = (mid[0, :, :th, :tw].float().clamp(0, 1) * 255).round().byte()
    enc.stdin.write(img.permute(1, 2, 0).contiguous().cpu().numpy().tobytes())
enc.stdin.close()
if enc.wait() != 0:
    sys.exit("[!] ffmpeg kodlama başarısız")
print(f"[✓] 1080p {a.fps} fps hazır: {out}  ({n} -> {n_out} kare, {time.time() - t0:.0f} sn)")
