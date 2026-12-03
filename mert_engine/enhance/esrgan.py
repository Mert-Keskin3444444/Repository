"""Real-ESRGAN upscaling + RIFE → 1080p60, registered as an enhance plugin."""

import os
import subprocess
import sys

from mert_engine.core.registry import register

# Betik depoda video/runpod/ altında (eski yol /workspace/video/hd60.py yoktu).
HD60_SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "video", "runpod", "hd60.py"))


@register("enhance", "hd60")
def hd60(video_path: str, fps: int = 60) -> str:
    """Upscale to 1080p and interpolate to 60 fps. Returns new path."""
    out = os.path.splitext(video_path)[0] + f"_1080p{fps}.mp4"
    if not os.path.exists(HD60_SCRIPT):
        raise FileNotFoundError(f"HD60 script not found: {HD60_SCRIPT}")
    subprocess.run(
        [sys.executable, HD60_SCRIPT, "--video", video_path, "--out", out, "--fps", str(fps)],
        check=True,
    )
    return out
