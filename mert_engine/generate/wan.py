"""Wan2.1 generators (14B and 1.3B), registered into the Mert plugin registry."""

import gc
import os
import time
import uuid

import torch

from mert_engine.core.config import MertConfig
from mert_engine.core.registry import register

WAN_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards"
)

FAST_LORA = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"


def _half_dtype():
    major = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
    return torch.bfloat16 if major >= 8 else torch.float16


@register("generate", "wan14b", default=True)
class Wan14BGenerator:
    """Wan2.1-T2V-14B — flagship quality generator."""

    MODEL_ID = "Wan-AI/Wan2.1-T2V-14B-Diffusers"

    def run(self, prompt: str, cfg: MertConfig):
        from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

        dtype = _half_dtype()
        vram = torch.cuda.get_device_properties(0).total_memory / 1024 ** 3 if torch.cuda.is_available() else 0

        vae = AutoencoderKLWan.from_pretrained(self.MODEL_ID, subfolder="vae", torch_dtype=torch.float32)
        pipe = WanPipeline.from_pretrained(self.MODEL_ID, vae=vae, torch_dtype=dtype)

        fast = cfg.fast_mode and os.path.exists(FAST_LORA)
        if fast:
            pipe.load_lora_weights(os.path.dirname(FAST_LORA), weight_name=os.path.basename(FAST_LORA), adapter_name="lightx2v")
            pipe.fuse_lora(lora_scale=1.0)
            pipe.unload_lora_weights()

        w, h = (1280, 720) if cfg.resolution == "720p" else (832, 480)
        shift = 5.0 if (fast or cfg.resolution == "720p") else 3.0
        pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=shift)

        if vram >= 60:
            pipe.to("cuda")
        else:
            pipe.enable_model_cpu_offload()
        try:
            pipe.vae.enable_tiling()
        except Exception:
            pass

        frames_count = int(cfg.duration_sec * 16)
        frames_count = ((frames_count - 1) // 4) * 4 + 1
        steps = cfg.steps or (4 if fast else 50)
        guidance = cfg.guidance or (1.0 if fast else 5.0)
        negative = cfg.negative_prompt or WAN_NEGATIVE

        gen = torch.Generator("cpu").manual_seed(cfg.seed)
        t0 = time.time()
        result = pipe(prompt=prompt, negative_prompt=negative, height=h, width=w,
                      num_frames=frames_count, num_inference_steps=steps,
                      guidance_scale=guidance, generator=gen)
        raw_frames = result.frames[0]

        path = self._save(raw_frames, cfg, fps=16)
        print(f"[wan14b] {path}  ({time.time()-t0:.0f}s)")
        gc.collect()
        torch.cuda.empty_cache()
        return path, "wan14b", cfg.seed

    @staticmethod
    def _save(frames, cfg: MertConfig, fps: int) -> str:
        from diffusers.utils import export_to_video
        os.makedirs(cfg.output_dir, exist_ok=True)
        uid = uuid.uuid4().hex[:6]
        path = os.path.join(cfg.output_dir, f"mert_wan14b_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")
        export_to_video(frames, path, fps=fps)
        return path


@register("generate", "wan1.3b")
class Wan13BGenerator:
    """Wan2.1-T2V-1.3B — fast/lightweight generator for low-VRAM."""

    MODEL_ID = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"

    def run(self, prompt: str, cfg: MertConfig):
        from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

        dtype = _half_dtype()
        vae = AutoencoderKLWan.from_pretrained(self.MODEL_ID, subfolder="vae", torch_dtype=torch.float32)
        pipe = WanPipeline.from_pretrained(self.MODEL_ID, vae=vae, torch_dtype=dtype)
        pipe.enable_model_cpu_offload()
        try:
            pipe.vae.enable_tiling()
        except Exception:
            pass
        pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=3.0)

        w, h = (1280, 720) if cfg.resolution == "720p" else (832, 480)
        frames_count = int(cfg.duration_sec * 16)
        frames_count = ((frames_count - 1) // 4) * 4 + 1

        gen = torch.Generator("cpu").manual_seed(cfg.seed)
        t0 = time.time()
        result = pipe(prompt=prompt, negative_prompt=cfg.negative_prompt or WAN_NEGATIVE,
                      height=h, width=w, num_frames=frames_count,
                      num_inference_steps=cfg.steps or 50,
                      guidance_scale=cfg.guidance or 5.0, generator=gen)
        raw_frames = result.frames[0]
        path = Wan14BGenerator._save(raw_frames, cfg, fps=16)
        print(f"[wan1.3b] {path}  ({time.time()-t0:.0f}s)")
        gc.collect()
        torch.cuda.empty_cache()
        return path, "wan1.3b", cfg.seed
