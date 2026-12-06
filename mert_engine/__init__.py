"""
Mert Engine — unified AI video production platform.

Quick start:
    from mert_engine import MertEngine, MertConfig

    cfg = MertConfig(prompt="A red fox in a snowy forest, cinematic")
    engine = MertEngine(cfg)
    result = engine.run()
    print(result.video_path)
"""

from mert_engine.version import VERSION, ENGINE_NAME, BRAND

# MertEngine/MertConfig tembel yüklenir: canlı sunucu yalnızca prompt.parser ve
# audio.sfx'i kullanır, paket içe aktarımı engine/enricher/tts zincirini çekmemeli.
_TEMBEL = {
    "MertConfig": "mert_engine.core.config",
    "MertEngine": "mert_engine.core.engine",
}

__version__ = VERSION
__all__ = ["MertEngine", "MertConfig", "VERSION", "ENGINE_NAME", "BRAND"]


def __getattr__(name):
    """Alt modülü yalnızca ilgili ad ilk kez istendiğinde yükler (PEP 562)."""
    modul = _TEMBEL.get(name)
    if modul is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    import importlib
    deger = getattr(importlib.import_module(modul), name)
    globals()[name] = deger
    return deger


def __dir__():
    return sorted(set(globals()) | set(_TEMBEL))
