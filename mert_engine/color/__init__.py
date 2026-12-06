"""Tembel dışa aktarımlar: paket içe aktarılınca ağır alt modüller yüklenmez."""

_TEMBEL = {
    "grade": "mert_engine.color.profiles",
    "PROFILES": "mert_engine.color.profiles",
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
