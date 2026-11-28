#!/usr/bin/env python3
"""Videoyu 1080p + sabit 60 fps yapar: Real-ESRGAN x2 büyütme -> 1080p -> RIFE 4x -> 60 fps.
  python hd60.py --video outputs/x.mp4  [--out outputs/x_1080p60.mp4]"""
import argparse, os, subprocess, sys, tempfile, time
import cv2, numpy as np, torch
from spandrel import ModelLoader
W = "/workspace/loras/RealESRGAN_x2plus.pth"
p = argparse.ArgumentParser(); p.add_argument("--video", required=True); p.add_argument("--out", default=None)
p.add_argument("--fps", type=int, default=60)
a = p.parse_args()
out = a.out or os.path.splitext(a.video)[0] + "_1080p60.mp4"
t0 = time.time(); torch.set_grad_enabled(False)
m = ModelLoader().load_from_file(W).cuda().eval().half()
cap = cv2.VideoCapture(a.video); src_fps = cap.get(cv2.CAP_PROP_FPS); fr = []
while True:
    ok, f = cap.read()
    if not ok: break
    fr.append(f)
h, w = fr[0].shape[:2]
tw, th = (1920, 1080) if w >= h else (1080, 1920)
tmp = tempfile.mkdtemp(); up = os.path.join(tmp, "up.mp4")
vw = cv2.VideoWriter(up, cv2.VideoWriter_fourcc(*"mp4v"), src_fps, (tw, th))
for i in range(0, len(fr), 4):
    b = torch.from_numpy(np.stack([x[:, :, ::-1] for x in fr[i:i + 4]]).copy()).cuda().permute(0, 3, 1, 2).half() / 255.
    y = m(b).clamp(0, 1).float()
    y = torch.nn.functional.interpolate(y, size=(th, tw), mode="bicubic", antialias=True).clamp(0, 1)
    for im in (y * 255).byte().permute(0, 2, 3, 1).cpu().numpy():
        vw.write(np.ascontiguousarray(im[:, :, ::-1]))
vw.release(); del m; torch.cuda.empty_cache()
print(f"[i] Büyütme bitti: {len(fr)} kare {w}x{h} -> {tw}x{th} ({time.time()-t0:.0f} sn)")
multi = max(2, int(np.ceil(a.fps / src_fps)))
ri = os.path.join(tmp, "ri.mp4")
subprocess.run([sys.executable, "/workspace/video/rife_interp.py", "--video", up, "--out", ri, "--multi", str(multi)], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", ri, "-i", a.video, "-map", "0:v", "-map", "1:a?",
                "-vf", f"fps={a.fps}", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", out], check=True)
print(f"[✓] 1080p {a.fps} fps hazır: {out}  ({time.time()-t0:.0f} sn)")
