"""
Prompt enrichment pipeline:
  Turkish input -> translation -> cinematic expansion -> Wan-optimised output.
Wraps the existing prompt_gelistir.py logic and registers as a plugin.
"""

import importlib.util
import os
import sys

from mert_engine.core.config import MertConfig
from mert_engine.core.registry import register

# Path to the original prompt enricher in the repo
_GELISTIR_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "video", "prompt_gelistir.py")


def _load_gelistir():
    path = os.path.abspath(_GELISTIR_PATH)
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location("prompt_gelistir", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@register("prompt", "enricher", default=True)
def enrich(prompt: str, cfg: MertConfig) -> str:
    """
    Enrich a prompt using the existing prompt_gelistir logic.
    Falls back to the raw prompt on any error.
    """
    mod = _load_gelistir()
    if mod is None:
        return prompt

    # Detect language and run enrichment
    args_ns = type("Args", (), {
        "prompt": prompt,
        "dikey": False,
        "llm": False,
        "cihaz": "cpu",
    })()
    try:
        return mod.gelistir(args_ns)
    except Exception:
        # Older version without gelistir() function
        try:
            return mod.gelistir_metin(prompt)
        except Exception:
            return prompt
