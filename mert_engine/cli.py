#!/usr/bin/env python3
"""
Mert Engine CLI

Usage:
    python -m mert_engine "A red fox in a snowy forest"
    python -m mert_engine "yağmurda yürüyen adam" --resolution 720p --hd60
    python -m mert_engine "..." --tts "Bu video Mert tarafından üretildi."
"""

import argparse
import sys

from mert_engine import MertConfig, MertEngine
from mert_engine.version import BRAND, VERSION


def main():
    p = argparse.ArgumentParser(prog="mert_engine", description=f"{BRAND} v{VERSION}")
    p.add_argument("prompt", help="Video açıklaması (Türkçe veya İngilizce)")
    p.add_argument("--model", default="auto", help="wan14b | wan1.3b | cogvideox2b | auto")
    p.add_argument("--resolution", default="720p", choices=["480p", "720p"])
    p.add_argument("--duration", type=float, default=5.0, metavar="SEC")
    p.add_argument("--steps", type=int, default=0)
    p.add_argument("--guidance", type=float, default=0.0)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--no-fast", dest="fast_mode", action="store_false")
    p.add_argument("--no-rife", dest="interpolate", action="store_false")
    p.add_argument("--hd60", dest="upscale_hd60", action="store_true")
    p.add_argument("--color", default="cinematic", dest="color_profile",
                   choices=["cinematic", "natural", "vivid", "golden_hour", "night", "none"])
    p.add_argument("--tts", default="", dest="tts_text", metavar="TEXT")
    p.add_argument("--tts-ref", default=None, dest="tts_ref_audio", metavar="WAV")
    p.add_argument("--lipsync", action="store_true")
    p.add_argument("--no-qc", dest="qc_enabled", action="store_false")
    p.add_argument("--out", default="/workspace/video/outputs", dest="output_dir")
    p.add_argument("--list-plugins", action="store_true")
    args = p.parse_args()

    if args.list_plugins:
        from mert_engine.core.registry import autodiscover, list_all
        autodiscover()
        import json
        print(json.dumps(list_all(), indent=2))
        return

    cfg = MertConfig(
        prompt=args.prompt,
        model=args.model,
        resolution=args.resolution,
        duration_sec=args.duration,
        steps=args.steps,
        guidance=args.guidance,
        seed=args.seed,
        fast_mode=args.fast_mode,
        interpolate=args.interpolate,
        upscale_hd60=args.upscale_hd60,
        color_profile=args.color_profile,
        tts_text=args.tts_text,
        tts_ref_audio=args.tts_ref_audio,
        lipsync=args.lipsync,
        qc_enabled=args.qc_enabled,
        output_dir=args.output_dir,
    )

    engine = MertEngine(cfg)
    result = engine.run()
    print(f"\n[{BRAND}] Video: {result.video_path}")
    print(f"[{BRAND}] Süre: {result.elapsed_sec:.0f}s  Model: {result.model_used}  QC: {'PASS' if result.qc_passed else 'FAIL'}")
    if not result.qc_passed:
        print(f"[{BRAND}] QC metrikleri: {result.qc_metrics}")
    return result.video_path


if __name__ == "__main__":
    main()
