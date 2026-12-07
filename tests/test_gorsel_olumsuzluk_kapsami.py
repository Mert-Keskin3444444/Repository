"""Görsel olumsuzluk kapsamı yan cümledir (Anayasa md.1-2). Önceden bölümlü promptta
"Kadın sahilde yürüyor, şapka yok." cümlesi tümüyle düşüp ana özne görselden kayboluyordu."""
import pytest

from mert_engine.prompt.parser import _gorsel_olumsuzlar, _olumlu_cumleler, parse


@pytest.mark.parametrize("metin,olumlu,olumsuz", [
    ("Kadın sahilde yürüyor, şapka yok.", "Kadın sahilde yürüyor.", ["şapka yok"]),
    ("Kadın yürüyor, şapka, gözlük ve çanta olmasın.", "Kadın yürüyor.", ["şapka", "gözlük ve çanta olmasın"]),
    ("A woman walks on the beach, no hat, glasses or bag.", "A woman walks on the beach.",
     ["no hat", "glasses or bag"]),
    ("Kar yağıyor, rüzgar yok.", "Kar yağıyor.", ["rüzgar yok"]),
    ("Hiç insan olmadan boş bir sokak.", "boş bir sokak.", ["Hiç insan olmadan"]),
    ("An empty street without people.", "An empty street.", ["without people"]),
    ("İnsan, hayvan veya araç olmasın. Gece çöl.", "Gece çöl.", ["İnsan", "hayvan veya araç olmasın"]),
])
def test_olumsuz_yan_cumle_duser_ana_cumle_kalir(metin, olumlu, olumsuz):
    assert _olumlu_cumleler(metin) == olumlu
    assert _gorsel_olumsuzlar(metin) == olumsuz


def test_ingilizce_and_ile_baglanan_olumlu_cumle_kalir():
    assert _olumlu_cumleler("A dry storm without rain and the air is dry.") == "A dry storm, the air is dry."


def test_bolumlu_promptta_ana_ozne_korunur_olumsuz_kacinilacaklara_gider():
    p = parse("SAHNE: Kadın sahilde yürüyor, şapka yok. Dalgalar kıyıya vuruyor.\nSES: dalga sesi")
    assert "Kadın sahilde yürüyor" in p.visual_prompt and "şapka" not in p.visual_prompt
    assert "şapka yok" in p.avoid_text


def test_kacinilacaklar_bolumu_korunur_ve_gorsel_olumsuzla_birlesir():
    p = parse("SAHNE: Kadın yürüyor, şapka yok.\nKAÇINILACAKLAR: kalabalık olmasın\nSES: ayak sesi")
    assert p.avoid_text.startswith("kalabalık olmasın") and "şapka yok" in p.avoid_text


def test_tum_cumle_olumsuzsa_duser():
    assert _olumlu_cumleler("Yağmur yok.") == ""
