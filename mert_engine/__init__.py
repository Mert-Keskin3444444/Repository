"""Mert Engine — canlı video sunucusunun (video/runpod/server_main.py) kullandığı ince kütüphane.

Yalnızca iki modül taşır (tek kod tabanı planı, adım 3; Mert kararı 7 Ara: ince kütüphane):
  * mert_engine.prompt.parser — tek-prompt ayrıştırma (sahneler, konuşma, SES/SFX, kaçınılacaklar)
  * mert_engine.audio.sfx     — SFX kataloğu ve videoya karıştırma (sfx_miks.py kullanır)

Üretim, TTS, lipsync, renk, büyütme ve QC'nin tek uygulaması video/runpod altındadır.
"""

from mert_engine.version import BRAND, ENGINE_NAME, VERSION

__version__ = VERSION
__all__ = ["VERSION", "ENGINE_NAME", "BRAND"]
