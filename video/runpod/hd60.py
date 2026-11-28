#!/usr/bin/env python3
"""Videoyu 1080p + sabit 60 fps yapar: büyütme -> 1080p -> RIFE -> 60 fps.
  python hd60.py --video outputs/x.mp4  [--out outputs/x_1080p60.mp4] [--upscaler esrgan|seedvr2]
Büyütücü: esrgan (varsayılan, hızlı, kare kare) ya da seedvr2 (maksimum kalite, kareleri gruplar halinde işler, en yavaş;
önce bir kez: bash /workspace/video/seedvr2_kurulum.sh)."""
import argparse, os, subprocess, sys, tempfile, time
import cv2, numpy as np, torch
W = "/workspace/loras/RealESRGAN_x2plus.pth"
p = argparse.ArgumentParser(); p.add_argument("--video", required=True); p.add_argument("--out", default=None)
p.add_argument("--fps", type=int, default=60)
p.add_argument("--upscaler", "--yukseltici", dest="yukseltici", choices=["esrgan", "seedvr2"],
               default=os.environ.get("HD60_UPSCALER", "esrgan"), help="esrgan = hızlı (varsayılan), seedvr2 = maksimum kalite")
p.add_argument("--seedvr2-batch", type=int, default=33, help="SeedVR2 birlikte işlenen kare (4n+1). Büyük = daha tutarlı, daha çok VRAM")
a = p.parse_args()
SV_R, SV_M = "/workspace/apps/SeedVR2", "/workspace/models/SEEDVR2"
out = a.out or os.path.splitext(a.video)[0] + "_1080p60.mp4"
t0 = time.time(); torch.set_grad_enabled(False)
cap = cv2.VideoCapture(a.video); src_fps = cap.get(cv2.CAP_PROP_FPS)
w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); cap.release()
tw, th = (1920, 1080) if w >= h else (1080, 1920)
tmp = tempfile.mkdtemp(); up = os.path.join(tmp, "up.mp4")
if a.yukseltici == "seedvr2" and not os.path.exists(os.path.join(SV_R, "inference_cli.py")):
    print("[!] SeedVR2 kurulu değil (bash /workspace/video/seedvr2_kurulum.sh). Real-ESRGAN ile devam."); a.yukseltici = "esrgan"


def seedvr2():
    """SeedVR2: kareleri gruplar halinde birlikte büyütür (tek adım video difüzyon)."""
    dit = open(os.path.join(SV_M, "VARSAYILAN")).read().strip() if os.path.exists(os.path.join(SV_M, "VARSAYILAN")) \
        else "seedvr2_ema_3b_fp16.safetensors"
    b = max(1, (a.seedvr2_batch - 1) // 4 * 4 + 1)  # 4n+1 kuralı
    sv = os.path.join(tmp, "sv.mp4")
    subprocess.run([sys.executable, os.path.join(SV_R, "inference_cli.py"), a.video, "--output", sv,
                    "--model_dir", SV_M, "--dit_model", dit, "--resolution", str(min(tw, th)), "--max_resolution", str(max(tw, th)),
                    "--batch_size", str(b), "--temporal_overlap", "3", "--color_correction", "lab",
                    "--vae_decode_tiled", "--video_backend", "ffmpeg"], check=True, cwd=SV_R)
    # Tam hedef boyuta getir (ESRGAN yoluyla aynı çıktı boyutu)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", sv, "-vf", f"scale={tw}:{th}:flags=lanczos,fps={src_fps}",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-pix_fmt", "yuv420p", up], check=True)


def esrgan():
    from spandrel import ModelLoader
    m = ModelLoader().load_from_file(W).cuda().eval().half()
    cap = cv2.VideoCapture(a.video); fr = []
    while True:
        ok, f = cap.read()
        if not ok: break
        fr.append(f)
    vw = cv2.VideoWriter(up, cv2.VideoWriter_fourcc(*"mp4v"), src_fps, (tw, th))
    for i in range(0, len(fr), 4):
        b = torch.from_numpy(np.stack([x[:, :, ::-1] for x in fr[i:i + 4]]).copy()).cuda().permute(0, 3, 1, 2).half() / 255.
        y = m(b).clamp(0, 1).float()
        y = torch.nn.functional.interpolate(y, size=(th, tw), mode="bicubic", antialias=True).clamp(0, 1)
        for im in (y * 255).byte().permute(0, 2, 3, 1).cpu().numpy():
            vw.write(np.ascontiguousarray(im[:, :, ::-1]))
    vw.release(); del m; torch.cuda.empty_cache()


t1 = time.time()
if a.yukseltici == "seedvr2":
    try:
        seedvr2()
    except subprocess.CalledProcessError as e:  # çoğunlukla CUDA bellek hatası (OOM)
        print(f"[!] SeedVR2 başarısız (çıkış kodu {e.returncode}, büyük olasılıkla bellek). Real-ESRGAN ile devam.")
        a.yukseltici = "esrgan"; torch.cuda.empty_cache(); t1 = time.time(); esrgan()
else:
    esrgan()
t_up = time.time() - t1
print(f"[i] Büyütme bitti ({a.yukseltici}): {w}x{h} -> {tw}x{th} ({time.time()-t0:.0f} sn)")
multi = max(2, int(np.ceil(a.fps / src_fps)))
ri = os.path.join(tmp, "ri.mp4")
subprocess.run([sys.executable, "/workspace/video/rife_interp.py", "--video", up, "--out", ri, "--multi", str(multi)], check=True)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", ri, "-i", a.video, "-map", "0:v", "-map", "1:a?",
                "-vf", f"fps={a.fps}", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-shortest", out], check=True)
print(f"[✓] 1080p {a.fps} fps hazır: {out}  ({time.time()-t0:.0f} sn)")
print(f"UPSCALE_SN={t_up:.1f}")
print(f"UPSCALER={a.yukseltici}")  # gerçekte kullanılan büyütücü (düşme olduysa esrgan)
