"""Altyazı anlamlı yerden bölünür: yan cümle grubun sonunda biter, sıfat adından ayrılmaz (Senaryo'nun 102 yeni denemesinin sözleri)."""
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / x) for x in ("video", "video/runpod")]
import otonom_altyazi as a


def _grupla(cumle, en_cok=3):
    t, k = 0.0, []
    for w in cumle.split():
        k.append((t, t + .09 * len(w), w))
        t += .09 * len(w) + .02
    return " | ".join(" ".join(w[2] for w in g) for g in a.gruplar(k, en_cok))


@pytest.mark.parametrize("beklenen", [
    "Herkes kıyıya kaçarken | o neden bu | küçük sandalla açıldı?",                 # "KAÇARKEN O NEDEN"
    "Fırtına koparken | yaşlı balıkçı | tüm ağlarını | denize fırlatıyordu!",
    "Kendi saatini söküp | dişliye taktı.",                                         # "SÖKÜP DİŞLİYE TAKTI"
    "Rakibi ıslak pistte | yere düştü!",                                            # "ISLAK | PİSTTE"
    "Traktör yarı yolda | kara saplandı!",
    "O pahalı kumaş, | sönmek üzere olan | tek bir | mum için miydi?",              # "ÜZERE | OLAN TEK BİR"
])
def test_yazi_yan_cumleyi_ve_sifati_bolmez(beklenen):
    assert _grupla(beklenen.replace(" | ", " ")) == beklenen


def test_yan_cumleyi_bitirmeyen_benzer_sozcukler():
    for ad in "erken yelken diken garip sahip kayıp grup yürek gerek gereken neden zamandan ince birinci masa yoksa".split():
        assert not a.YAN_CUMLE.match(ad), ad
    for ad in "uyurken üzereyken bırakıp koşarak donmadan çözülünce durmazsa koyduklarında".split():
        assert a.YAN_CUMLE.match(ad), ad


def test_yabanci_dilde_turkce_kurali_calismaz():
    k = [(i * .4, i * .4 + .35, w) for i, w in enumerate("The kraken rises above ships.".split())]
    assert [w for g in a.gruplar(k, 3, dil="en") for w in g] == k
