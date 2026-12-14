"""Faz J Madde 2 (Mert, Keko Shorts final izleme): keko_v1 LoRA seçiliyken tetikleyici kelime +
sabit fiziksel kimlik bloğu sahne promptlarının başına basılmıyordu, model her sahnede farklı bir
yüze kayıyordu."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNPOD = ROOT / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))

import karakter_kutuphanesi as kk  # noqa: E402


@pytest.fixture(autouse=True)
def _onbellek_temiz():
    kk._onbellegi_temizle()
    yield
    kk._onbellegi_temizle()


@pytest.fixture
def katalog_dizini(tmp_path):
    katalog = {
        "keko_v1.safetensors": {
            "tetikleyici": "keko_v1",
            "kimlik": ("fair Mediterranean skin, straight dark short hair, thin mustache, "
                       "young Turkish man, exact same face"),
        }
    }
    (tmp_path / "karakterler.json").write_text(json.dumps(katalog), encoding="utf-8")
    return tmp_path


def test_kimlik_onek_kayitli_karakter_icin_tetikleyici_ve_kimlik_doner(katalog_dizini):
    onek = kk.kimlik_onek(str(katalog_dizini / "keko_v1.safetensors"))
    assert onek.startswith("keko_v1,")
    assert "young Turkish man" in onek and "exact same face" in onek


def test_kimlik_onek_kayitsiz_karakter_bos_doner(katalog_dizini):
    assert kk.kimlik_onek(str(katalog_dizini / "baska_karakter.safetensors")) == ""


def test_kimlik_onek_lora_yoksa_bos_doner(katalog_dizini):
    assert kk.kimlik_onek(None) == ""
    assert kk.kimlik_onek("") == ""


def test_kimlik_onek_katalog_dosyasi_olmayan_dizinde_sessizce_bos_doner(tmp_path):
    assert kk.kimlik_onek(str(tmp_path / "keko_v1.safetensors")) == ""


def test_kimlik_onek_kayitsiz_karakter_icin_uyari_loglar(katalog_dizini, caplog):
    """GM takip isteği (2026-12-14): kayıt yoksa artık sessiz değil, log.warning ile görünür."""
    with caplog.at_level("WARNING", logger="karakter_kutuphanesi"):
        kk.kimlik_onek(str(katalog_dizini / "baska_karakter.safetensors"))
    assert any("baska_karakter.safetensors" in r.message and "kimlik kilidi" in r.message.lower()
               for r in caplog.records)


def test_kimlik_onek_lora_secilmemisse_uyari_loglanmaz(katalog_dizini, caplog):
    with caplog.at_level("WARNING", logger="karakter_kutuphanesi"):
        kk.kimlik_onek(None)
        kk.kimlik_onek("")
    assert caplog.records == []


def test_kimlik_onek_zayif_tarif_icin_uyari_loglar(tmp_path, caplog):
    """Faz K Madde 4 (Mert): çok genel bir kimlik tarifi ('young man, exact same face' gibi, yüz
    çapası yok) çok sahneli yüz tutarlılığını düşürüyor — ikiden az çapa kategorisi varsa uyarı."""
    katalog = {"zayif.safetensors": {"tetikleyici": "zayif_v1", "kimlik": "young man, exact same face"}}
    (tmp_path / "karakterler.json").write_text(json.dumps(katalog), encoding="utf-8")
    with caplog.at_level("WARNING", logger="karakter_kutuphanesi"):
        kk.kimlik_onek(str(tmp_path / "zayif.safetensors"))
    assert any("zayif.safetensors" in r.message and "kimlik tarifi zayıf" in r.message
               for r in caplog.records)


def test_yuz_capasi_kisa_kok_yanlis_pozitif_olmaz():
    """Mert #312 onay notu: 'chin\\w*' önceden 'Chinese' ile, 'beard\\w*' ise 'bearded dragon'
    tür adıyla yanlış eşleşiyordu (#290/#297'deki kısa-kök sınıfı)."""
    assert not kk._YUZ_CAPASI_KATEGORILERI["çene hattı"].search("Chinese man, exact same face")
    assert kk._YUZ_CAPASI_KATEGORILERI["çene hattı"].search("strong chin and jawline")
    assert not kk._YUZ_CAPASI_KATEGORILERI["bıyık/sakal kalınlığı"].search("a bearded dragon lizard")
    assert kk._YUZ_CAPASI_KATEGORILERI["bıyık/sakal kalınlığı"].search("thin mustache, bearded man")


def test_kimlik_onek_yeterli_tarif_icin_uyari_loglanmaz(katalog_dizini, caplog):
    """keko_v1 fixture'ı saç + bıyık çapalarını içeriyor (2/5) - uyarı eşiğinin altında kalmaz."""
    with caplog.at_level("WARNING", logger="karakter_kutuphanesi"):
        kk.kimlik_onek(str(katalog_dizini / "keko_v1.safetensors"))
    assert not any("kimlik tarifi zayıf" in r.message for r in caplog.records)


def test_onek_uygula_metnin_basina_ekler():
    onek = "keko_v1, young Turkish man, exact same face"
    sonuc = kk.onek_uygula("a man walks down the street", onek)
    assert sonuc.startswith("keko_v1, young Turkish man, exact same face, a man walks")


def test_onek_uygula_tetikleyici_metnin_ortasinda_gecse_bile_kimlik_kilidi_dusmez():
    """KK incelemesi (#300): kullanıcı sahne promptunda karakteri kendi tetikleyici adıyla
    anarsa ("keko_v1 bir kafede oturuyor" gibi — en gerçekçi senaryo) eski kod kimlik bloğunun
    TAMAMINI atlıyordu. _kimlik_kilidi_uygula istek başına tam bir kez çağrıldığı için
    idempotency kontrolüne gerek yok; önek her zaman eklenir."""
    onek = "keko_v1, young Turkish man, exact same face"
    metin = "keko_v1 walks down the street"
    assert kk.onek_uygula(metin, onek) == f"{onek}, {metin}"


def test_onek_uygula_onek_zaten_basta_varsa_tekrar_eklemez():
    onek = "keko_v1, young Turkish man, exact same face"
    metin = f"{onek}, a man walks down the street"
    assert kk.onek_uygula(metin, onek) == metin


def test_onek_uygula_onek_bossa_metni_aynen_doner():
    assert kk.onek_uygula("a man walks", "") == "a man walks"


def _yukle(ad, yol):
    spec = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture
def sm(monkeypatch, tmp_path, katalog_dizini):
    pytest.importorskip("fastapi")
    pytest.importorskip("torch")
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui",
              "karakter_kutuphanesi"):
        sys.modules.pop(m, None)
    mod = importlib.import_module("server_main")
    monkeypatch.setattr(mod.config, "LORA_DIR", str(katalog_dizini))
    (katalog_dizini / "keko_v1.safetensors").write_bytes(b"\x00")
    return mod


def test_coklu_sahnede_her_klibin_basina_kimlik_kilidi_eklenir(sm):
    """Çok sahneli (|) videoda HER sahnenin promptunun en başına aynı kimlik kilitlenir
    (Faz J Madde 2) — tek seferlik değil, sahne sayısı kadar tekrar."""
    if not sm._PROMPT_PARSER_OK:
        pytest.skip("mert_engine yok")
    req = sm.GenerateRequest(
        prompt="Sahne 1: bir adam parkta yürüyor | Sahne 2: aynı adam bankta oturuyor",
        duration=10, enhance=False, lora_path="keko_v1.safetensors", lora_scale=0.9,
    )
    sm._validate_generate_request(req)
    spc = sm.config.MAX_FRAMES / sm.config.SRC_FPS
    n_clips = -(-10 // spc)
    m = sm._klip_promptlari(req, req.prompt, int(n_clips), spc, False, "test")
    assert len(m) == 2
    for klip in m:
        assert klip.startswith("keko_v1, fair Mediterranean skin")
    assert req.lora_scale == 0.9


def test_lora_secili_degilse_kimlik_kilidi_eklenmez(sm):
    if not sm._PROMPT_PARSER_OK:
        pytest.skip("mert_engine yok")
    req = sm.GenerateRequest(
        prompt="Sahne 1: bir adam parkta yürüyor | Sahne 2: aynı adam bankta oturuyor",
        duration=10, enhance=False,
    )
    sm._validate_generate_request(req)
    spc = sm.config.MAX_FRAMES / sm.config.SRC_FPS
    n_clips = -(-10 // spc)
    m = sm._klip_promptlari(req, req.prompt, int(n_clips), spc, False, "test")
    for klip in m:
        assert "keko_v1" not in klip
