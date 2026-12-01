"""Chatterbox Multilingual TTS, registered as an audio plugin."""

import os
import time

from mert_engine.core.config import MertConfig
from mert_engine.core.registry import register


@register("audio", "chatterbox", default=True)
def synthesize(text: str, cfg: MertConfig) -> str:
    """Synthesize speech with Chatterbox. Returns .wav path."""
    import torch
    import torchaudio as ta
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS

    model = ChatterboxMultilingualTTS.from_pretrained(
        device="cuda" if torch.cuda.is_available() else "cpu"
    )
    wav = model.generate(
        text,
        language_id=cfg.tts_lang,
        audio_prompt_path=cfg.tts_ref_audio,
    )
    os.makedirs(cfg.output_dir, exist_ok=True)
    path = os.path.join(cfg.output_dir, f"mert_tts_{time.strftime('%Y%m%d_%H%M%S')}.wav")
    ta.save(path, wav, model.sr)
    print(f"[tts] {path}")
    return path
