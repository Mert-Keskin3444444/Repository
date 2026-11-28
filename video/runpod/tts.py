#!/usr/bin/env python3
"""Metni sese çevirir (Chatterbox Multilingual). Örnek:
  seslendir --text "Merhaba, bu bir deneme." --out outputs/ses.wav [--lang tr] [--ref benim_sesim.wav]
--ref verilirse o sesin tonu klonlanır (5-10 sn temiz kayıt yeterli)."""
import argparse, os
import torch, torchaudio as ta
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
p = argparse.ArgumentParser()
p.add_argument("--text", required=True); p.add_argument("--out", default="outputs/ses.wav")
p.add_argument("--lang", default="tr"); p.add_argument("--ref", default=None)
p.add_argument("--exaggeration", type=float, default=0.5); p.add_argument("--cfg", type=float, default=0.5)
a = p.parse_args()
m = ChatterboxMultilingualTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")
wav = m.generate(a.text, language_id=a.lang, audio_prompt_path=a.ref, exaggeration=a.exaggeration, cfg_weight=a.cfg)
os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
ta.save(a.out, wav, m.sr); print("[✓] Ses hazır:", a.out)
