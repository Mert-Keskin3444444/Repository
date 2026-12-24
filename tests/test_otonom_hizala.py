"""Altyazı hizalaması: okunuş, en olası yol ve güvenilmeyen satırın reddi (model indirilmeden, yapay olasılıkla)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))

import otonom_hizala as h  # noqa: E402

HARFLER = "abcçdefgğhıijklmnoöprsştuüvyz"
SOZLUK = {"|": 0, **{c: i + 1 for i, c in enumerate(HARFLER)}}
BOS = len(SOZLUK)


def _ses(*parcalar, guc=.95):
    """(metin, kare) parçaları: her harf bir kare duyulur, kalan kareler sessiz."""
    p = []
    for metin, kare in parcalar:
        p += [SOZLUK[c] if c != " " else 0 for c in metin] + [BOS] * (kare - len(metin))
    x = np.full((len(p), BOS + 1), (1 - guc) / BOS)
    x[np.arange(len(p)), p] = guc
    return np.log(x)


@pytest.mark.parametrize("metin,soz", [
    ("Sekiz TL’ye, 28.000 TL indi!", "sekiz liraya yirmisekizbin lira indi"),                       # anlatıcı TL'yi lira okur
    ("3,5 km koştu ve 2. kapıya vardı.", "üçvirgülbeş kilometre koştu ve ikinci kapıya vardı"),
    ("A4 kâğıdı TV'de 1/2 kaldı, 15-20 kez.", "adört kağıdı tevede birbölüiki kaldı onbeşilayirmi kez"),
    ("2026'da %50 arttı – sonra …", "ikibinyirmialtıda yüzdeelli arttı - sonra -"),                 # simge okunmaz, yerini korur
    ("IŞIĞI SÖNDÜ", "ışığı söndü"), ("İndi 0", "indi sıfır"), ("", "")])
def test_seste_anlaticinin_okudugu_aranir(metin, soz):
    out = h.okunuslar(metin)
    assert [k or "-" for k in out] == soz.split() and len(out) == len(metin.split())


def test_her_kelime_duyuldugu_anda_baslar():
    p = _ses(("", 10), ("kapı", 30), (" kırk", 25), (" ağır", 10))
    k = h.kelime_anlari(p, "Kapı, 40 – ağır.", SOZLUK, BOS, .02)
    assert [round(a + h.ONCE, 2) for a, _ in k[:2]] == [.2, .82] and k[3][0] == pytest.approx(1.32 - h.ONCE)
    assert all(a <= b for a, b in k) and [a for a, _ in k] == sorted(a for a, _ in k)       # tire ekranda kalır, sırayı bozmaz


def test_metin_sese_uymuyorsa_ya_da_ses_kisaysa_bos_doner():
    p = _ses(("", 10), ("kapı", 60))
    assert h.kelime_anlari(p, "Bugün hava çok güzel", SOZLUK, BOS, .02) is None
    assert h.kelime_anlari(p[:12], "Bugün hava çok güzel", SOZLUK, BOS, .02) is None
    assert h.kelime_anlari(p, "– …", SOZLUK, BOS, .02) is None


def test_ayni_iki_harf_arasinda_bosluk_aranir():
    p = _ses(("e", 5), ("l", 3), ("l", 3), ("i", 5))
    ilk, son = h.oturt(p, [SOZLUK[c] for c in "elli"], BOS)
    assert ilk.tolist() == [0, 5, 8, 11] == son.tolist()
