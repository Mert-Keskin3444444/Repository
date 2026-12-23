"""konu_genislet: kısa konu genişletilir, hazır konuşma metni aynen kalır."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))

from konu_genislet import genislet, tam_metin_mi  # noqa: E402


def test_kisa_konu_genisletilir():
    out = genislet("kekonun 1 gününü anlatan")
    assert "Kekonun 1 gününü anlatan" in out
    assert len(out) > len("kekonun 1 gününü anlatan")


def test_tam_metin_aynen_kalir():
    metin = "Merhaba arkadaşlar. Bugün size yeni tarifimi göstereceğim!"
    assert tam_metin_mi(metin)
    assert genislet(metin) == metin


def test_uzun_tek_cumle_aynen_kalir():
    metin = "Bugün hava çok güzel ve ben parka gidiyorum sen de gel"
    assert genislet(metin) == metin


def test_bos_girdi():
    assert genislet("   ") == ""


def test_400_karakter_siniri():
    assert len(genislet("a " * 300)) <= 400


def test_sozcuk_ortasindan_kesilmez():
    assert genislet("merhaba " * 60).split()[-1] == "merhaba"
