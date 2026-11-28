#!/usr/bin/env python3
"""RIFE ile kare sayısını katlar (akıcı video). Örnek:
  akicilastir --video outputs/x.mp4 --multi 2        # 16 fps -> 32 fps
Ses varsa korunur."""
import argparse, os, subprocess, sys, tempfile
import cv2, numpy as np, torch
from torch.nn import functional as F
R = "/workspace/apps/Practical-RIFE"; sys.path.insert(0, R); sys.path.insert(0, R + "/train_log")
from train_log.RIFE_HDv3 import Model
p = argparse.ArgumentParser(); p.add_argument("--video", required=True); p.add_argument("--out", default=None)
p.add_argument("--multi", type=int, default=2); p.add_argument("--scale", type=float, default=1.0)
a = p.parse_args()
out = a.out or os.path.splitext(a.video)[0] + f"_{a.multi}x.mp4"
dev = torch.device("cuda"); torch.set_grad_enabled(False)
m = Model(); m.load_model(R + "/train_log", -1); m.eval(); m.device()
cap = cv2.VideoCapture(a.video); fps = cap.get(cv2.CAP_PROP_FPS); fr = []
while True:
    ok, f = cap.read()
    if not ok: break
    fr.append(f)
h, w = fr[0].shape[:2]; ph, pw = ((h - 1) // 64 + 1) * 64, ((w - 1) // 64 + 1) * 64
t = lambda x: F.pad(torch.from_numpy(x.transpose(2, 0, 1)).to(dev).float().unsqueeze(0) / 255., (0, pw - w, 0, ph - h))
tmp = tempfile.mkdtemp(); raw = os.path.join(tmp, "v.mp4")
vw = cv2.VideoWriter(raw, cv2.VideoWriter_fourcc(*"mp4v"), fps * a.multi, (w, h))
for i in range(len(fr) - 1):
    I0, I1 = t(fr[i]), t(fr[i + 1]); vw.write(fr[i])
    for k in range(1, a.multi):
        with torch.autocast("cuda", dtype=torch.float16):  # fp16: daha hızlı, görünür fark yok
            mid = m.inference(I0, I1, k / a.multi, a.scale)
        mid = mid.float()
        vw.write((mid[0].clamp(0, 1) * 255.).byte().cpu().numpy().transpose(1, 2, 0)[:h, :w])
vw.write(fr[-1]); vw.release()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-i", a.video, "-map", "0:v", "-map", "1:a?",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-shortest", out], check=True)
print(f"[✓] {len(fr)} kare -> {fps*a.multi:.0f} fps: {out}")
