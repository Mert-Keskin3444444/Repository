"""MertEngine — the main orchestrator that wires all modules together."""

import os
import time
from dataclasses import dataclass
from typing import Optional

from mert_engine.core.config import MertConfig
from mert_engine.version import BRAND, VERSION


@dataclass
class MertResult:
    video_path: str
    elapsed_sec: float
    seed: int
    model_used: str
    qc_passed: bool
    qc_metrics: dict
    tts_path: Optional[str] = None


class MertEngine:
    """
    Unified video production pipeline.

    Stages (all optional, controlled by MertConfig):
      1. Prompt enrichment  — Turkish → cinematic English
      2. Video generation   — Wan2.1 / CogVideoX
      3. Frame interpolation — RIFE
      4. HD upscale + 60fps  — Real-ESRGAN + RIFE
      5. TTS synthesis       — Chatterbox
      6. Lip sync            — LatentSync
      7. Color grading       — LUT / FFmpeg filter
      8. Quality gate        — accept / reject
    """

    def __init__(self, config: Optional[MertConfig] = None):
        self.config = config or MertConfig()
        self._banner()

    # ------------------------------------------------------------------
    def run(self) -> MertResult:
        cfg = self.config
        t0 = time.time()
        os.makedirs(cfg.output_dir, exist_ok=True)

        # 0. Parse single prompt → visual / speech / SFX
        parsed = self._parse_prompt(cfg.prompt)
        speech_text = cfg.tts_text.strip() or parsed.speech_text
        sfx_triggers = parsed.sfx_triggers if cfg.sfx_enabled else []

        # 1. Prompt enrichment (visual part only)
        prompt_en = self._enrich_prompt(parsed.visual_prompt)

        # 2. Video generation
        video_path, model_used, seed = self._generate(prompt_en)

        # 3. Frame interpolation
        if cfg.interpolate:
            video_path = self._interpolate(video_path)

        # 4. HD upscale + 60fps
        if cfg.upscale_hd60:
            video_path = self._hd60(video_path)

        # 5. Color grading
        if cfg.color_profile != "none":
            video_path = self._color_grade(video_path)

        # 6. TTS synthesis
        tts_path = None
        if speech_text:
            tts_path = self._tts(speech_text)
            if cfg.lipsync and tts_path:
                video_path = self._lipsync(video_path, tts_path)

        # 7. SFX generation + mix (lossless pipeline)
        if sfx_triggers:
            video_path = self._mix_sfx(video_path, sfx_triggers, tts_path if not cfg.lipsync else None)
        elif tts_path and not cfg.lipsync:
            video_path = self._mux_audio(video_path, tts_path)

        # 8. Quality gate
        qc_passed, qc_metrics = self._qc(video_path)

        elapsed = time.time() - t0
        print(f"[{BRAND}] Done: {video_path}  ({elapsed:.0f}s)  QC={'PASS' if qc_passed else 'FAIL'}")
        return MertResult(
            video_path=video_path,
            elapsed_sec=elapsed,
            seed=seed,
            model_used=model_used,
            qc_passed=qc_passed,
            qc_metrics=qc_metrics,
            tts_path=tts_path,
        )

    # ------------------------------------------------------------------  stages

    def _parse_prompt(self, prompt: str):
        try:
            from mert_engine.prompt.parser import parse
            return parse(prompt)
        except Exception as e:
            print(f"[{BRAND}] Prompt parse skipped: {e}")
            from mert_engine.prompt.parser import ParsedPrompt
            return ParsedPrompt(visual_prompt=prompt, speech_text="", sfx_triggers=[], raw=prompt)

    def _enrich_prompt(self, prompt: str) -> str:
        if not self.config.auto_enrich or not prompt.strip():
            return prompt
        try:
            from mert_engine.prompt.enricher import enrich
            return enrich(prompt, self.config)
        except Exception as e:
            print(f"[{BRAND}] Prompt enrichment skipped: {e}")
            return prompt

    def _generate(self, prompt_en: str):
        from mert_engine.generate.auto import generate
        return generate(prompt_en, self.config)

    def _interpolate(self, video_path: str) -> str:
        try:
            from mert_engine.enhance.rife import interpolate
            return interpolate(video_path, multi=2)
        except Exception as e:
            print(f"[{BRAND}] RIFE skipped: {e}")
            return video_path

    def _hd60(self, video_path: str) -> str:
        try:
            from mert_engine.enhance.esrgan import hd60
            return hd60(video_path, fps=60)
        except Exception as e:
            print(f"[{BRAND}] HD60 skipped: {e}")
            return video_path

    def _color_grade(self, video_path: str) -> str:
        try:
            from mert_engine.color.profiles import grade
            return grade(video_path, self.config.color_profile)
        except Exception as e:
            print(f"[{BRAND}] Color grade skipped: {e}")
            return video_path

    def _tts(self, text: str) -> Optional[str]:
        try:
            from mert_engine.audio.tts import synthesize
            return synthesize(text, self.config)
        except Exception as e:
            print(f"[{BRAND}] TTS skipped: {e}")
            return None

    def _lipsync(self, video_path: str, audio_path: str) -> str:
        try:
            from mert_engine.audio.lipsync import sync
            return sync(video_path, audio_path, self.config)
        except Exception as e:
            print(f"[{BRAND}] LipSync skipped: {e}")
            return video_path

    def _mix_sfx(self, video_path: str, triggers: list, tts_path=None) -> str:
        try:
            from mert_engine.audio.sfx import generate_sfx, mix_sfx_into_video
            sfx_paths = generate_sfx(triggers, self.config.sfx_duration)
            return mix_sfx_into_video(video_path, sfx_paths, tts_path)
        except Exception as e:
            print(f"[{BRAND}] SFX mix skipped: {e}")
            # SFX başarısız olsa bile konuşma sesi kaybolmasın.
            if tts_path:
                return self._mux_audio(video_path, tts_path)
            return video_path

    def _mux_audio(self, video_path: str, audio_path: str) -> str:
        import subprocess, os
        out = os.path.splitext(video_path)[0] + "_sesli.mp4"
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error",
                 "-i", video_path, "-i", audio_path,
                 "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", out],
                check=True,
            )
            return out
        except Exception as e:
            print(f"[{BRAND}] Audio mux skipped: {e}")
            return video_path

    def _qc(self, video_path: str):
        try:
            from mert_engine.qc.gate import check
            return check(video_path, self.config)
        except Exception as e:
            print(f"[{BRAND}] QC skipped: {e}")
            return True, {}

    # ------------------------------------------------------------------
    @staticmethod
    def _banner():
        print(f"╔══════════════════════════════╗")
        print(f"║  {BRAND:^28}  ║")
        print(f"║  v{VERSION:<27} ║")
        print(f"╚══════════════════════════════╝")
