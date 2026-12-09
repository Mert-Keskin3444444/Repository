"""
Plugin registry — the heart of Mert's extensibility.

Any new module (a new video model, an upscaler, a TTS, a QC metric,
a color profile…) registers itself here with a single decorator call:

    from mert_engine.core.registry import register

    @register("generate", "seedance")
    class SeedanceGenerator:
        def run(self, prompt, config): ...

The engine then discovers and uses it automatically, with no changes
to core code. This is how Mert grows forever.
"""

from __future__ import annotations

import importlib
import pkgutil
from typing import Any, Callable, Dict, Optional, Type

# category -> name -> class/callable
_REGISTRY: Dict[str, Dict[str, Any]] = {}

# category -> default name (the first registered or explicitly set)
_DEFAULTS: Dict[str, str] = {}


def register(category: str, name: str, *, default: bool = False):
    """Decorator: register a class or function in a category."""
    def decorator(obj: Any) -> Any:
        _REGISTRY.setdefault(category, {})[name] = obj
        # Açık default=True her zaman kazanır; yoksa ilk kaydedilen varsayılan olur.
        # (Eski kod setdefault kullandığı için default=True, alfabetik olarak önce
        # yüklenen bir modül varsa yok sayılıyordu: generate → cogvideox2b.)
        if default:
            _DEFAULTS[category] = name
        else:
            _DEFAULTS.setdefault(category, name)
        return obj
    return decorator


def get(category: str, name: Optional[str] = None) -> Any:
    """Return a registered entry. name=None returns the default."""
    cat = _REGISTRY.get(category, {})
    if not cat:
        raise KeyError(f"No entries in category '{category}'")
    key = name or _DEFAULTS.get(category)
    if key not in cat:
        raise KeyError(f"'{key}' not found in category '{category}'. Available: {list(cat)}")
    return cat[key]


def list_all(category: Optional[str] = None) -> Dict[str, Any]:
    if category:
        return dict(_REGISTRY.get(category, {}))
    return {c: list(v.keys()) for c, v in _REGISTRY.items()}


def set_default(category: str, name: str):
    if name not in _REGISTRY.get(category, {}):
        raise KeyError(f"'{name}' not registered in '{category}'")
    _DEFAULTS[category] = name


def autodiscover(package_name: str = "mert_engine"):
    """
    Walk every subpackage of mert_engine and import it so that
    @register decorators fire. Called once at engine startup.
    New modules added to any subpackage are found automatically.
    """
    pkg = importlib.import_module(package_name)
    _walk(pkg)


def _walk(pkg):
    pkg_path = getattr(pkg, "__path__", None)
    if pkg_path is None:
        return
    for _, modname, ispkg in pkgutil.walk_packages(pkg_path, prefix=pkg.__name__ + "."):
        try:
            importlib.import_module(modname)
        except Exception:
            pass
        if ispkg:
            try:
                _walk(importlib.import_module(modname))
            except Exception:
                pass
