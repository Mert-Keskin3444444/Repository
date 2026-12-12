"""opus-mt-tr-en bağlam hataları çeviri sonrası düzeltilir (Faz A, bug 4).

Girdiler opus-mt-tr-en'in (rev a01ed04) gerçek çıktılarıdır (12 Ara, CPU'da ölçüldü); model CI'da
olmadığı için düzeltme katmanı bu kayıtlı çıktılarla sınanır.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))
import prompt_gelistir as pg  # noqa: E402

KAYITLI = [  # (kaynak, opus-mt ham çıktısı, beklenen)
    ("Bir kartal gökyüzünde süzülüyor.", "An eagle is floating in the sky.", "An eagle is gliding in the sky."),
    ("Kartal vadinin üzerinde süzülüyor.", "The eagle floats over the valley.", "The eagle glides over the valley."),
    ("Planör vadinin üzerinde süzülüyor.", "The glider is floating over the valley.",
     "The glider is gliding over the valley."),
    ("Bir kuğu gölde süzülüyor", "A swan is floating in the lake", "A swan is gliding in the lake"),
    ("Sis gölün üzerinde süzülüyor.", "The fog floats over the lake.", "The fog drifts over the lake."),
    ("Duman havada süzülüyor.", "The smoke is floating in the air.", "The smoke is drifting in the air."),
    ("Işık huzmeleri ağaçların arasından süzülüyor.", "The beam of light is floating through the trees.",
     "The beam of light is filtering through the trees."),
    ("Güneş ışığı perdelerden süzülüyor.", "The sunlight is floating through the curtains.",
     "The sunlight is filtering through the curtains."),
    ("Bal kaşıktan süzülüyor.", "Honey floats from the spoon.", "Honey trickles from the spoon."),
    ("Yağmur damlaları camdan süzülüyor.", "The raindrops are floating through the window.",
     "The raindrops are trickling through the window."),
    ("Kelebek çiçeğin üzerine konuyor.", "The butterfly is placed on the flower.", "The butterfly lands on the flower."),
    ("Kamera yukarıdan aşağı doğru süzülüyor.", "The camera's floating down the stairs.", "The camera's gliding downward."),
    ("Paraşütçü gökyüzünde süzülüyor", "♪ The parachutist floats through the sky ♪",
     "The parachutist glides through the sky"),
    # iki cümle tek cümlede birleşse de her "float" kendi kaynak cümlesinin öznesine göre
    ("Kartal süzülüyor. Sis vadide süzülüyor.", "The eagle floats, the fog floats in the valley.",
     "The eagle glides, the fog drifts in the valley."),
]


@pytest.mark.parametrize("kaynak,ham,beklenen", KAYITLI)
def test_kayitli_opus_ciktilari_duzelir(kaynak, ham, beklenen):
    assert pg.ceviri_sonrasi_duzelt(kaynak, ham) == beklenen


@pytest.mark.parametrize("kaynak,ham", [
    ("Bir adam yağmurda koşuyor.", "A man runs in the rain."),
    ("Adam merdivenlerden aşağı iniyor.", "He's going down the stairs."),           # gerçek merdiven
    ("Tekne denizde yüzüyor.", "The boat is floating on the sea."),                 # süzül- yok: dokunma
    ("Kitap masaya konuyor.", "The book is on the table."),
])
def test_dogru_ceviriye_dokunulmaz(kaynak, ham):
    assert pg.ceviri_sonrasi_duzelt(kaynak, ham) == ham


def test_cumle_cumle_eslenir():
    k = "Kartal süzülüyor. Bal akıyor."
    e = "The eagle floats. Honey floats."
    assert pg.ceviri_sonrasi_duzelt(k, e) == "The eagle glides. Honey floats."


def test_sozluk_yedegi_suzulmeyi_cevirir():
    assert "gliding" in pg.sozluk_cevir("bir kartal gökyüzünde süzülüyor")


def test_cevir_opus_ciktisini_duzeltmeden_gecirir():
    import inspect
    kod = inspect.getsource(pg.cevir)
    assert "ceviri_sonrasi_duzelt(p, tok.decode(" in kod
