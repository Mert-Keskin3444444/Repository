"""P0 (7 Ara): ASCII yazılmış Türkçe prompt "zaten İngilizce" sayılıp çevrilmeden Wan'a gidiyordu.

Pod günlüğü: "prompt gelistirildi (kural + çeviri: yok (zaten İngilizce)): Cinematic wildlife shot,
kutup tilkisi karda kosarken, 4K sinematik." -> model kutup AYISI üretti.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))
import prompt_gelistir as pg  # noqa: E402

ASCII_TR = [
    ("kirmizi tilki karda kosuyor", "kırmızı tilki karda koşuyor"),
    ("kutup tilkisi karda kosarken", "kutup tilkisi karda koşarken"),
    ("kopek sahilde yuzuyor", "köpek sahilde yüzüyor"),
    ("araba yagmurda gidiyor", "araba yağmurda gidiyor"),
    ("orman icinde yuruyen adam", "orman içinde yürüyen adam"),
    ("yasli adam yagmurda yuruyor", "yaşlı adam yağmurda yürüyor"),
    ("cocuk bahcede top oynuyor", "çocuk bahçede top oynuyor"),
    ("kiz catida dans ediyor", "kız çatıda dans ediyor"),
    ("tilki kosuyor", "tilki koşuyor"),
    ("Cinematic wildlife shot, kutup tilkisi karda kosarken, 4K sinematik.",
     "Cinematic wildlife shot, kutup tilkisi karda koşarken, 4K sinematik."),
]

INGILIZCE = [
    "A red fox running in the snow",
    "Cinematic wildlife shot of a polar fox, golden hour",
    "A man walking in the rain, close up",
    "Two dancers performing an energetic hip-hop routine in a bright studio with mirrors",
    "A garden with hidden golden kittens",
    "The broken car is taken to the garage",
    "ice cold water",
    "red car at night",
    "in uniform",
    "neon green",
]


@pytest.mark.parametrize("ascii_tr,_", ASCII_TR)
def test_ascii_turkce_ingilizce_sayilmaz(ascii_tr, _):
    assert pg.ascii_turkce_mi(ascii_tr) is True
    assert pg.ingilizce_mi(ascii_tr) is False


@pytest.mark.parametrize("ascii_tr,beklenen", ASCII_TR)
def test_turkce_harfler_onarilir(ascii_tr, beklenen):
    assert pg.turkce_harf_onar(ascii_tr) == beklenen


@pytest.mark.parametrize("metin", INGILIZCE)
def test_ingilizce_bozulmaz(metin):
    assert pg.ingilizce_mi(metin) is True
    assert pg.turkce_harf_onar(metin) == metin


def test_kutuphanedeki_ingilizce_metinler_ingilizce_kalir():
    """Kütüphanedeki tüm Türkçe harfsiz, 5+ sözcüklü İngilizce şablonlar ingilizce_mi'de True kalmalı."""
    import re
    metinler = []

    def gez(o):
        if isinstance(o, str):
            if len(o.split()) >= 5 and not re.search(r"[çğıöşüÇĞİÖŞÜ]", o):
                metinler.append(o)
        elif isinstance(o, dict):
            [gez(v) for v in o.values()]
        elif isinstance(o, list):
            [gez(v) for v in o]
    gez(pg.kutuphane())
    assert len(metinler) > 100
    yanlis = [m for m in metinler if not pg.ingilizce_mi(m) and m != "Gece otoyolda giden spor araba"]
    assert yanlis == []


def test_cevir_ascii_turkceyi_atlamaz(monkeypatch):
    """cevir() ASCII Türkçe metni 'zaten İngilizce' diye geri döndürmez; çeviriye Türkçe harfli metin gider."""
    giden = []
    monkeypatch.setattr(pg, "sozluk_cevir", lambda m: giden.append(m) or "polar fox running in the snow")
    monkeypatch.setattr(pg, "_ceviri", None)
    import builtins
    gercek_import = builtins.__import__

    def import_yok(ad, *a, **k):  # opus-mt yok -> sözlüğe düşsün (CI'da transformers olabilir)
        if ad == "transformers":
            raise ImportError("test")
        return gercek_import(ad, *a, **k)
    monkeypatch.setattr(builtins, "__import__", import_yok)
    ceviri, yontem = pg.cevir("kutup tilkisi karda kosarken")
    assert yontem != "yok (zaten İngilizce)"
    assert giden == ["kutup tilkisi karda koşarken"]


def test_gelistir_ascii_turkcede_tur_algilanir():
    """Onarım kurallardan önce: tür/fizik kuralları Türkçe harfli anahtarlarla eşleşir."""
    assert pg.gelistir("kutup tilkisi karda kosarken")["tur"] == "hayvan"
    assert pg.gelistir("kopek sahilde yuzuyor")["tur"] == "evcil"


def test_ingilizce_an_tanimligi_tek_seferlik_ses_sayilmaz():
    """'an energetic dog' İngilizce tanımlığı Türkçe 'an' (anlık) sanılıp mod='an' vermemeli."""
    from mert_engine.prompt.parser import parse
    assert parse("an energetic dog barks in the park").sfx_events[0]["mod"] == "ortam"
    assert parse("köpek o an havladı").sfx_events[0]["mod"] == "an"
    assert parse("a dog barks once in the park").sfx_events[0]["mod"] == "an"
