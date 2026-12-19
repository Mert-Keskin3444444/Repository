"""Mert Engine — Tek model yuklemeli coklu 5sn (81 kare) parca uretici.

Wan 2.1 14B modelini YALNIZCA 1 KEZ yukler ve N x 5sn (81 kare) parcayi ayni
process icinde pes pese uretir; boylece 30sn videoda ~20 dk model yukleme
suresi tasarruf edilir.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--prompt", required=True)
    p.add_argument("--negative", default="")
    p.add_argument("--resolution", default="720p")
    p.add_argument("--chunks", type=int, default=1)
    p.add_argument("--frames", type=int, default=81)
    p.add_argument("--dikey", action="store_true")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out-dir", default="outputs")
    args = p.parse_args()

    repo_root = str(Path(__file__).resolve().parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)
    video_dir = str(Path(__file__).resolve().parent)
    if video_dir not in sys.path:
        sys.path.insert(0, video_dir)

    os.makedirs(args.out_dir, exist_ok=True)
    t0 = time.time()

    import shutil
    import torch
    from diffusers.utils import export_to_video
    import wan_yukleyici

    # A40 Ampere Tensor Core hizlandirma (kalite kaybi sifir)
    if torch.cuda.is_available():
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
        torch.backends.cudnn.benchmark = True

    local_tmp = "/tmp/mert_out"
    os.makedirs(local_tmp, exist_ok=True)

    w, h = (720, 1280) if args.dikey else (1280, 720)
    if "480" in args.resolution:
        w, h = (480, 832) if args.dikey else (832, 480)

    print(f"[otonom_render] Model 1 kez yukleniyor ({w}x{h}, {args.chunks}x{args.frames} kare, TF32+NVMe)...", flush=True)
    pipe = wan_yukleyici.load_pipeline("auto", args.resolution, fast=True)
    print(f"[otonom_render] Model hazir ({time.time() - t0:.1f}s)", flush=True)

    for ci in range(max(1, args.chunks)):
        ct = time.time()
        gen = torch.Generator(device="cuda").manual_seed(args.seed + ci)
        print(f"[otonom_render] Parca {ci+1}/{args.chunks} uretiliyor (seed={args.seed + ci})...", flush=True)
        out = pipe(
            prompt=args.prompt,
            negative_prompt=args.negative,
            height=h,
            width=w,
            num_frames=args.frames,
            num_inference_steps=4,
            guidance_scale=1.0,
            generator=gen,
        )
        fname = f"otonom_chunk_{int(t0)}_{ci:02d}.mp4"
        tmp_path = os.path.join(local_tmp, fname)
        out_path = os.path.join(args.out_dir, fname)
        export_to_video(out.frames[0], tmp_path, fps=16)
        shutil.copy2(tmp_path, out_path)
        print(f"[otonom_render] Parca {ci+1}/{args.chunks} OK -> {out_path} ({time.time() - ct:.1f}s)", flush=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
