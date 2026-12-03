"""Basic unit tests for Mert Engine (no GPU required)."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def test_import():
    from mert_engine import MertEngine, MertConfig, VERSION
    assert VERSION == "1.1.0"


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


def test_parser_sahte_konusma_yok():
    """Fiilden sonra gelen metin konuşma sayılmamalı; kelime içi 'der'/'söyler' eşleşmemeli."""
    from mert_engine.prompt.parser import parse
    for p in ("adam eve gider ve kapıyı açar", "ender bir manzara", "kadın derin bir nefes alır"):
        r = parse(p)
        assert r.speech_text == "", (p, r.speech_text)
        assert r.visual_prompt == p, (p, r.visual_prompt)


def test_parser_tirnak_ve_iki_nokta_konusma():
    from mert_engine.prompt.parser import parse
    r = parse('"Merhaba" diyor kız')
    assert r.speech_text == "Merhaba" and r.visual_prompt == "kız"
    r = parse("kız “Seni seviyorum” diye fısıldıyor")
    assert r.speech_text == "Seni seviyorum" and r.visual_prompt == "kız"
    r = parse("anlatıcı der: Bu şehir hiç uyumaz. Gece çöker.")
    assert r.speech_text == "Bu şehir hiç uyumaz"
    assert parse("The man says: welcome to the show").speech_text == "welcome to the show"


def test_parser_sfx_kelime_ici_eslesmez():
    """'film'->fil, 'yatakta'->at, 'smooth'->moo, 'window'->wind, 'karanlık'->kar gibi alt dize eşleşmeleri yok."""
    from mert_engine.prompt.parser import parse
    for p in ("yatakta uzanan sarı saçlı kadın, film sahnesi", "karanlık sokakta yürüyen adam",
              "A smooth cinematic shot of a window, been there", "ağaçların arasında yürüyen çocuk",
              "kahve fincanı masada, camii önünde", "Katil kaçıyor, kurtarma ekibi geliyor"):
        assert parse(p).sfx_triggers == [], (p, parse(p).sfx_triggers)
    # gerçek anahtarlar çekim/çoğul ekleriyle hâlâ yakalanır
    s = parse("kediler bahçede, at koşuyor, kuşlar ötüyor, yağmurlu bir sabah").sfx_triggers
    assert {"cat_meow", "horse_neigh", "birds_chirping", "rain"} <= set(s), s
