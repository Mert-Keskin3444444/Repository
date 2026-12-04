"""RIFE frame interpolation wrapper, registered as an enhance plugin."""

import os
import subprocess
import sys

from mert_engine.core.registry import register
from mert_engine.core.yollar import betik_yolu

# Depoda video/runpod/, pod'da /workspace/video/ altında; ikisi de denenir.
RIFE_SCRIPT = betik_yolu("video", "runpod", "rife_interp.py")


@register("enhance", "rife", default=True)
def interpolate(video_path: str, multi: int = 2) -> str:
    """Double (or more) the frame rate using RIFE. Returns new path."""
    out = os.path.splitext(video_path)[0] + f"_{multi}x.mp4"
    if not os.path.exists(RIFE_SCRIPT):
        raise FileNotFoundError(f"RIFE script not found: {RIFE_SCRIPT}")
    subprocess.run(
        [sys.executable, RIFE_SCRIPT, "--video", video_path, "--out", out, "--multi", str(multi)],
        check=True,
    )
    return out
