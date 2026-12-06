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


def test_parser_ingilizce_at_edati_at_kisnemesi_degil():
    """6 Ara A/B v3: zenginleştirilmiş İngilizce promptlardaki 'at eye level', 'at chest height'
    her videoya horse_neigh + doğa ambiyansı ekliyordu (stüdyo sahnesinde bile)."""
    import json
    from pathlib import Path
    from mert_engine.prompt.parser import parse
    liste = Path(__file__).resolve().parents[1] / "video" / "promptlar" / "ab_test_listesi.json"
    for t in json.load(open(liste, encoding="utf-8"))["testler"]:
        for p in (t["eski"], t["yeni"]):
            assert "horse_neigh" not in parse(p).sfx_triggers, (t["id"], parse(p).sfx_triggers)
    assert parse("A horse gallops across the field at dawn").sfx_triggers == ["horse_neigh"]
    # Türkçe 'at' hâlâ at
    assert "horse_neigh" in parse("çayırda beyaz bir at koşuyor").sfx_triggers


def test_parser_dil_duyarli_tum_turkce_anahtarlar():
    """Mert (6 Ara): ses ayrıştırıcı her zaman dil-duyarlı. İngilizce metinde hiçbir Türkçe anahtar
    (ok -> arrow, kar -> snow, deniz ...) aranmaz; Türkçe harfli her anahtar Türkçe kümesinde."""
    from mert_engine.prompt import parser as P
    assert all(k in P._TURKCE_ANAHTARLAR for k in P.SFX_KEYWORDS if P._TR_HARF.search(k))
    assert P.parse("The robot says it is ok and walks into the room").sfx_triggers == ["robot_beep"]
    assert "arrow_whoosh" in P.parse("okçu ok atıyor, gerilim dolu sahne").sfx_triggers


def test_ses_kurallari_mert_karari():
    """Mert (6 Ara): görüntüye ait doğal ses AÇIK; sahneyle alakasız ses (kapalı mekânda doğa) ve
    kullanıcının kapattığı ses ('sessiz/rüzgârsız/müziksiz') üretilmez."""
    from mert_engine.prompt.parser import parse
    # doğal ortam sesi açık
    assert parse("karda koşan tilki").sfx_triggers == ["snow_wind"]
    assert "ocean_waves" in parse("fırtınalı denizde dev dalgalar").sfx_triggers
    # kapalı mekân: açık hava sesleri yasak listesinde (MMAudio negatifi + ses QC), efekt yok
    r = parse("stüdyoda dans eden kadın")
    assert r.sfx_triggers == [] and {"birds chirping", "wind", "outdoor ambience"} <= set(r.ses_yasak)
    r = parse("The woman dancing in the studio, fixed camera at chest height")
    assert r.sfx_triggers == [] and "birds chirping" in r.ses_yasak
    # kapalı mekânda açıkça istenen ses yasaklanmaz
    r = parse("odada kuş kafesi, kuşlar ötüyor")
    assert r.sfx_triggers == ["birds_chirping"] and "birds chirping" not in r.ses_yasak
    # yokluk sözcükleri: hem efekt listesinden hem ailesinden düşer, yasak listesine girer
    r = parse("karda koşan tilki, rüzgârsız bir sabah")
    assert r.sfx_triggers == [] and r.ses_yasak == ["wind"]
    r = parse("yağmursuz sokakta yürüyen adam, köpek havlıyor")
    assert r.sfx_triggers == ["dog_bark"] and r.ses_yasak == ["rain"]
    assert parse("neşeli bir parkta çocuklar, müziksiz").ses_yasak == ["music"]
    # sessiz: hiç efekt yok
    r = parse("sessiz bir ormanda yürüyen adam, kuşlar ötüyor")
    assert r.sessiz and r.sfx_triggers == [] and r.sfx_events == []


def test_kacinilacaklar_acik_ses_istegini_ezmez():
    from pathlib import Path
    from mert_engine.prompt.parser import parse
    s = parse((Path(__file__).parent / "fixtures" / "simsek_prompt.txt").read_text(encoding="utf-8"))
    assert sorted(s.sfx_triggers) == ["thunder", "wind"] and "thunder" not in s.ses_yasak
    assert "rain" in s.ses_yasak  # "yağmur perdesi olmasın"


def test_sfx_olaylari_yasak_listesini_tasir():
    """sfx_miks (#161) olay başına 'yasak' alanını MMAudio negatifine ekler: İngilizce ses adları."""
    from mert_engine.prompt.parser import parse
    pp = parse("Karlı ormanda yürüyen adam. Ses: ayak sesleri, müziksiz.")
    assert pp.sfx_events, pp
    for o in pp.sfx_events:
        assert "music" in o["yasak"]
        assert len(o["yasak"]) <= 12 and all(len(y) <= 40 for y in o["yasak"])
    temiz = parse("Karlı ormanda yürüyen adam. Ses: ayak sesleri.")
    assert all("yasak" not in o for o in temiz.sfx_events)
