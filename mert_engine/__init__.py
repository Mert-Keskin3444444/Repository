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
from mert_engine.core.config import MertConfig
from mert_engine.core.engine import MertEngine

__version__ = VERSION
__all__ = ["MertEngine", "MertConfig", "VERSION", "ENGINE_NAME", "BRAND"]
