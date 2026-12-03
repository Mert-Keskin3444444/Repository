"""Auto model selector: picks the best registered generator for the available VRAM."""

import os
import time
from typing import Tuple

from mert_engine.core.config import MertConfig
from mert_engine.core.registry import get, list_all


def _vram_gb() -> float:
    try:
        import torch
        if torch.cuda.is_available():
            return torch.cuda.get_device_properties(0).total_memory / 1024 ** 3
    except Exception:
        pass
    return 0.0


def _pick_model(cfg: MertConfig) -> str:
    if cfg.model != "auto":
        return cfg.model
    vram = _vram_gb()
    if vram >= 20:
        return "wan14b"
    return "wan1.3b"


def generate(prompt: str, cfg: MertConfig) -> Tuple[str, str, int]:
    """Run the best registered generator. Returns (video_path, model_name, seed)."""
    model_key = _pick_model(cfg)
    gen_cls = get("generate", model_key)
    gen = gen_cls()
    return gen.run(prompt, cfg)
