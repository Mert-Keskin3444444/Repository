"""Tembel dışa aktarımlar: paket içe aktarılınca ağır alt modüller yüklenmez."""

_TEMBEL = {
    "interpolate": "mert_engine.enhance.rife",
    "hd60": "mert_engine.enhance.esrgan",
}
__all__ = list(_TEMBEL)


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
