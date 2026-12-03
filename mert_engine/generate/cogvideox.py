"""CogVideoX-2B generator — fallback for very low VRAM."""

import gc
import os
import time
import uuid

import torch

from mert_engine.core.config import MertConfig
from mert_engine.core.registry import register


@register("generate", "cogvideox2b")
class CogVideoXGenerator:
    """CogVideoX-2B — works on 16 GB VRAM (T4, 3080)."""

    MODEL_ID = "THUDM/CogVideoX-2b"

    def run(self, prompt: str, cfg: MertConfig):
        from diffusers import CogVideoXPipeline

        pipe = CogVideoXPipeline.from_pretrained(self.MODEL_ID, torch_dtype=torch.float16)
        pipe.enable_model_cpu_offload()
        pipe.vae.enable_slicing()
        pipe.vae.enable_tiling()

        frames_count = min(int(cfg.duration_sec * 8), 49)
        gen = torch.Generator("cpu").manual_seed(cfg.seed)
        t0 = time.time()
        result = pipe(prompt=prompt, num_frames=frames_count,
                      num_inference_steps=cfg.steps or 50,
                      guidance_scale=cfg.guidance or 6.0,
                      generator=gen)
        raw_frames = result.frames[0]

        from diffusers.utils import export_to_video
        os.makedirs(cfg.output_dir, exist_ok=True)
        uid = uuid.uuid4().hex[:6]
        path = os.path.join(cfg.output_dir, f"mert_cogvx_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")
        export_to_video(raw_frames, path, fps=8)
        print(f"[cogvideox2b] {path}  ({time.time()-t0:.0f}s)")
        gc.collect()
        torch.cuda.empty_cache()
        return path, "cogvideox2b", cfg.seed
