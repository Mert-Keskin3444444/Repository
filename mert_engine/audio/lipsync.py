"""LatentSync lip-sync wrapper, registered as an audio plugin."""

import os
import subprocess
import time

from mert_engine.core.config import MertConfig
from mert_engine.core.registry import register

LATENTSYNC_DIR = "/workspace/apps/LatentSync"
LATENTSYNC_ENV = "/workspace/envs/latentsync/bin/python"


@register("audio", "latentsync", default=True)
def sync(video_path: str, audio_path: str, cfg: MertConfig) -> str:
    """Apply LatentSync to match lip movement with audio. Returns new video path."""
    out = os.path.splitext(video_path)[0] + f"_lipsync.mp4"
    subprocess.run(
        [
            LATENTSYNC_ENV, "-m", "scripts.inference",
            "--unet_config_path", f"{LATENTSYNC_DIR}/configs/unet/stage2_512.yaml",
            "--inference_ckpt_path", f"{LATENTSYNC_DIR}/checkpoints/latentsync_unet.pt",
            "--inference_steps", "20",
            "--guidance_scale", "1.5",
            "--enable_deepcache",
            "--video_path", video_path,
            "--audio_path", audio_path,
            "--video_out_path", out,
        ],
        cwd=LATENTSYNC_DIR,
        check=True,
    )
    print(f"[lipsync] {out}")
    return out
