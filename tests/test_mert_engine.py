"""Basic unit tests for Mert Engine (no GPU required)."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def test_import():
    from mert_engine import MertEngine, MertConfig, VERSION
    assert VERSION == "1.0.0"


def test_config_defaults():
    from mert_engine.core.config import MertConfig
    cfg = MertConfig()
    assert cfg.model == "auto"
    assert cfg.resolution == "720p"
    assert cfg.fast_mode is True
    assert cfg.qc_enabled is True


def test_registry_register_and_get():
    from mert_engine.core.registry import register, get

    @register("test_cat", "foo", default=True)
    def foo_fn():
        return "foo"

    result = get("test_cat", "foo")
    assert result() == "foo"


def test_registry_autodiscover():
    from mert_engine.core.registry import autodiscover, list_all
    autodiscover()
    cats = list_all()
    # At minimum non-GPU modules must register
    assert "color" in cats
    assert "enhance" in cats
    assert "audio" in cats
    # generate requires torch/GPU so it may be absent in CI
    # but if present, wan14b must be there
    if "generate" in cats:
        assert "wan14b" in cats["generate"]


def test_color_profiles():
    from mert_engine.color.profiles import PROFILES
    for name in ["cinematic", "natural", "vivid", "golden_hour", "night"]:
        assert name in PROFILES


def test_version_constants():
    from mert_engine.version import VERSION, ENGINE_NAME, BRAND
    assert ENGINE_NAME == "Mert"
    assert "Mert" in BRAND


def test_prompt_parser_sfx():
    from mert_engine.prompt.parser import parse
    result = parse("köpek havlıyor ve fırtına çıkıyor, dramatik sahne")
    assert "dog_bark" in result.sfx_triggers
    assert "storm" in result.sfx_triggers
    assert result.visual_prompt  # something left as visual


def test_prompt_parser_speech():
    from mert_engine.prompt.parser import parse
    result = parse('adam "Merhaba dünya" diyor ve uçak geçiyor')
    assert "Merhaba dünya" in result.speech_text
    assert "airplane" in result.sfx_triggers


def test_sfx_catalog_coverage():
    from mert_engine.audio.sfx import SFX_CATALOG
    from mert_engine.prompt.parser import SFX_KEYWORDS
    # Every canonical name from keywords must exist in catalog
    for canon in SFX_KEYWORDS.values():
        assert canon in SFX_CATALOG, f"'{canon}' missing from SFX_CATALOG"


def test_prompt_parser_english():
    from mert_engine.prompt.parser import parse
    result = parse("wolf howling in the forest, rain falling, thunder")
    assert "wolf_howl" in result.sfx_triggers
    assert "forest_ambience" in result.sfx_triggers
    assert "thunder" in result.sfx_triggers
