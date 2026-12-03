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


def test_registry_acik_default_sonradan_kaydedilse_de_kazanir():
    from mert_engine.core import registry
    cat = "_test_default_kat"
    registry.register(cat, "ilk")(object())
    registry.register(cat, "asil", default=True)(object())
    registry.register(cat, "son")(object())
    assert registry._DEFAULTS[cat] == "asil"


def test_autodiscover_generate_varsayilani_wan14b():
    from mert_engine.core.registry import autodiscover, _DEFAULTS
    autodiscover()
    if "generate" in _DEFAULTS:  # torch yoksa generate modülleri yüklenemez
        assert _DEFAULTS["generate"] == "wan14b"


def _ffmpeg_var():
    import shutil
    return shutil.which("ffmpeg") and shutil.which("ffprobe")


def test_sfx_sessiz_videoya_karisir(tmp_path):
    import subprocess
    import pytest
    if not _ffmpeg_var():
        pytest.skip("ffmpeg yok")
    from mert_engine.audio.sfx import mix_sfx_into_video, _has_audio, _duration
    v = str(tmp_path / "sessiz.mp4")
    w = str(tmp_path / "sfx.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc=size=160x120:rate=16", "-t", "3", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", v], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "sine=f=440:d=2", "-ar", "48000", w], check=True)
    assert not _has_audio(v)
    out = mix_sfx_into_video(v, [w])
    assert out != v and _has_audio(out)
    assert abs(_duration(out) - 3.0) < 0.3


def test_engine_sfx_basarisizsa_tts_yine_eklenir(monkeypatch):
    from mert_engine.core.engine import MertEngine
    import mert_engine.audio.sfx as sfx
    eng = MertEngine.__new__(MertEngine)
    from mert_engine.core.config import MertConfig
    eng.config = MertConfig()
    monkeypatch.setattr(sfx, "generate_sfx", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x")))
    cagri = []
    monkeypatch.setattr(eng, "_mux_audio", lambda v, a: cagri.append((v, a)) or "muxed.mp4")
    assert eng._mix_sfx("v.mp4", ["rain"], "tts.wav") == "muxed.mp4"
    assert cagri == [("v.mp4", "tts.wav")]


def test_enricher_turkce_promptu_gercekten_gelistirir():
    from mert_engine.prompt.enricher import enrich
    from mert_engine.core.config import MertConfig
    ham = "yağmurda yürüyen yaşlı adam"
    out = enrich(ham, MertConfig())
    assert isinstance(out, str)
    assert out != ham and "rain" in out.lower()


def test_enhance_betik_yollari_mevcut():
    import os
    from mert_engine.enhance.rife import RIFE_SCRIPT
    from mert_engine.enhance.esrgan import HD60_SCRIPT
    from mert_engine.qc.gate import _QC_SCRIPT
    for p in (RIFE_SCRIPT, HD60_SCRIPT, _QC_SCRIPT):
        assert os.path.exists(p), p


def test_qc_gercekten_calisir_ve_bozuk_dosyayi_reddeder(tmp_path):
    import pytest
    if not _ffmpeg_var():
        pytest.skip("ffmpeg yok")
    from mert_engine.qc.gate import check
    from mert_engine.core.config import MertConfig
    bozuk = tmp_path / "bozuk.mp4"
    bozuk.write_bytes(b"\x00" * 1000)
    ok, rapor = check(str(bozuk), MertConfig())
    assert ok is False and "checks" in rapor


def test_betik_yolu_pod_duzeninde_workspace_videoya_duser(tmp_path, monkeypatch):
    import importlib
    import mert_engine.core.yollar as y
    (tmp_path / "hd60.py").write_text("")
    monkeypatch.setattr(y, "_PAKET_KOKU", str(tmp_path / "root"))
    monkeypatch.setattr(y, "_WORKSPACE_VIDEO", str(tmp_path))
    assert y.betik_yolu("video", "runpod", "hd60.py") == str(tmp_path / "hd60.py")
    assert y.betik_yolu("video", "yok.py").endswith("root/video/yok.py")
