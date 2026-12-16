"""Otonom bolum hatti: tek cumlelik konudan hazir 1080p60 YouTube Shorts.

    python video/otonom_bolum.py --konu "..." --tema masal --karakter "..." --bolum-no 1 [--dry-run]

Moduller:
  planlayici  konu -> prompts.json + captions.json + youtube.json (vLLM ya da sablon)
  hat         4 asamali komut zinciri: batch.py -> anlatim.py/tts.py -> assemble.py
  cli         komut satiri

Mevcut video/son_fener/ araclarini DEGISTIRMEZ, yalnizca cagirir.
"""

__version__ = '1.0.0'
