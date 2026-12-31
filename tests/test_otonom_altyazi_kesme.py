"""Sözü biten altyazı, sahne değişince yeni sahnenin üstünde kalmaz (30 Aralık, alz5c0g9: "KURTARMAK İÇİNDİ!" kesmeyi 0,2 sn geçti)."""
import re
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / x) for x in ("video", "video/runpod")]
import otonom_altyazi as a

SOZ = [(7.4, 7.7, "kurtarmak"), (7.7, 8.2, "içindi!"), (9.6, 9.9, "Kükürt,")]


def _sonlar(ad, kesmeler):
    """Her yazının en son göründüğü an."""
    son = {}
    for s in a.olaylar(SOZ, ad, a.TONLAR["sinematik"][1], 90, 900, 1080, kesmeler=kesmeler):
        if not s.startswith("Dialogue: 1"):
            continue
        t = s.split(",", 9)
        sa, dk, sn = t[2].split(":")
        yazi = re.sub(r"\{[^}]*\}|\\N", " ", t[9]).split()[0]
        son[yazi] = max(son.get(yazi, 0), int(sa) * 3600 + int(dk) * 60 + float(sn))
    return son


@pytest.mark.parametrize("ad", [x for x in a.STILLER if x not in ("tek", "yok")])
def test_biten_yazi_kesmede_kalkar(ad):
    assert _sonlar(ad, ())["KURTARMAK"] == pytest.approx(8.7, abs=.02)
    assert _sonlar(ad, [5.0, 8.48])["KURTARMAK"] == pytest.approx(8.48, abs=.02)
    assert _sonlar(ad, [7.9])["KURTARMAK"] == pytest.approx(8.7, abs=.02)          # söz kesmenin üstünden sürüyorsa yazı kalır
