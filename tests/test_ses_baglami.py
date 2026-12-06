"""Ses bağlamı: istenmeyen ses eklenmez (Kalite Anayasası md. 1); kapalı mekâna dış ortam sesi sızmaz (ab17)."""
import importlib.util
import shutil
from pathlib import Path

import pytest

from mert_engine.prompt.parser import _sfx_bul, mekan_bul, parse

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.mark.parametrize("metin", [
    "Shot during magic hour, warm light.",
    "Dramatic lighting with deep shadows.",
    "Dramatik ışık, sert gölgeler.",
    "The subject sits in negative space on the left.",
    "He gives an ok sign to the cam.",
    "Sad expression on her face.",
    "Tension in his shoulders.",
])
def test_sinema_terimi_ses_sanilmaz(metin):
    assert _sfx_bul(metin) == []


@pytest.mark.parametrize("metin,beklenen", [
    ("Okçu ok attı, cam kırıldı.", {"arrow_whoosh", "glass_break"}),
    ("Hüzünlü bir müzik çalıyor.", {"music_sad"}),
    ("Dramatic music swells.", {"music_dramatic"}),
    ("Kahramanlar uzayda süzülüyor.", {"space_ambience"}),
])
def test_gercek_ses_istegi_korunur(metin, beklenen):
    assert set(_sfx_bul(metin)) == beklenen


@pytest.mark.parametrize("metin,mekan", [
    ("stüdyoda dans eden kadın", "ic"),
    ("Vertical video, the woman dancing in the studio. Fixed camera at chest height, shallow depth of field.", "ic"),
    ("odasında kitap okuyan çocuk", "ic"),
    ("odaklı bir çekim, sahilde yürüyen adam", "dis"),
    ("dağınık bir masa, ofiste", "ic"),
    ("gölgeli bir köşede oturan kadın, salonda", "ic"),
    ("karlı dağda koşan tilki", "dis"),
    ("a man in a park at sunset", "dis"),
    ("yakın çekim bir yüz", None),
])
def test_mekan_bul(metin, mekan):
    assert mekan_bul(metin) == mekan


def test_olaylar_mekani_tasir():
    p = parse("Stüdyoda piyano çalan adam, yağmur sesi pencereden duyuluyor.")
    assert p.sfx_events and all(e.get("mekan") == "ic" for e in p.sfx_events)


@pytest.fixture(scope="module")
def sm():
    spec = importlib.util.spec_from_file_location("sfx_miks", RUNPOD / "sfx_miks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_ic_mekanda_dis_ortam_negatife_girer(sm):
    ic = [{"sfx": "footsteps", "mod": "ortam", "mekan": "ic"}]
    neg = sm.mmaudio_negatifi(ic)
    for w in ("birds", "wind", "grass rustling", "outdoor ambience"):
        assert w in neg
    tarif = sm.mmaudio_tarifi(ic)
    assert "natural ambience" not in tarif and "indoor" in tarif


def test_ic_mekanda_acikca_istenen_ses_yasaklanmaz(sm):
    neg = sm.mmaudio_negatifi([{"sfx": "rain", "mod": "ortam", "mekan": "ic"}])
    assert "rain" not in neg.split(", ") and "birds" in neg


def test_dis_mekanda_ek_yasak_yok(sm):
    dis = [{"sfx": "wind", "mod": "ortam", "mekan": "dis"}]
    assert sm.mmaudio_negatifi(dis) == sm.MMAUDIO_NEGATIF
    assert "natural ambience" not in sm.mmaudio_tarifi(dis)
