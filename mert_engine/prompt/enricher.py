"""
Prompt enrichment pipeline:
  Turkish input -> translation -> cinematic expansion -> Wan-optimised output.
Wraps the existing prompt_gelistir.py logic and registers as a plugin.
"""

import importlib.util
import os

from mert_engine.core.config import MertConfig
from mert_engine.core.registry import register
from mert_engine.core.yollar import betik_yolu

# Path to the original prompt enricher in the repo
# (pod'da mert_engine /root altında, prompt_gelistir /workspace/video altında)
_GELISTIR_PATH = betik_yolu("video", "prompt_gelistir.py")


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

    # prompt_gelistir.gelistir(fikir, dikey, llm, cihaz, seed) bir sözlük döndürür
    # ({"prompt": ..., "ceviri": ..., ...}). Eski kod buraya bir nesne veriyordu;
    # .strip() AttributeError atıyor ve var olmayan gelistir_metin'e düşüp ham
    # Türkçe prompt'u modele gönderiyordu.
    try:
        sonuc = mod.gelistir(prompt, dikey=False, llm=False, cihaz="cpu")
    except Exception as e:
        print(f"[enricher] prompt_gelistir başarısız, ham prompt kullanılıyor: {e}")
        return prompt
    if isinstance(sonuc, dict):
        sonuc = sonuc.get("prompt") or ""
    return sonuc.strip() or prompt
