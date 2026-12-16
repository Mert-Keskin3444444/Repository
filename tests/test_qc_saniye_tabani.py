"""qc.py saniye bazinda hareket tabani + sonda sonme kontrolu.

Klip ORTALAMASI olu bir acilisi ya da sonda sonen hareketi gizliyor:
bolum 1'in gercek s4_01 klibi ortalamayla geciyordu ama hareketi
8.70'ten 2.00'a dusuyordu (mert'in "ikinci yarida sonup sabitlesiyor"
dedigi hata).  Bu testler sentetik kliplerle o iki durumu dogrular.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

SF = Path(__file__).resolve().parent.parent / "video" / "son_fener"
sys.path.insert(0, str(SF))
import qc  # noqa: E402

FFMPEG = shutil.which("ffmpeg") is not None
W, H, N, FPS = 192, 320, 80, 16


def _yaz(xs, out):
    """x konumlari verilen, genis parlak bir blogun kaydigi klip uretir."""
    buf = bytearray()
    for x in xs:
        f = np.zeros((H, W, 3), np.uint8)
        f[:, :, 2] = 40
        x = int(x) % (W - 90)
        f[60:260, x:x + 90] = (255, 150, 0)
        buf += f.tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                    "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "16", str(out)],
                   input=bytes(buf), check=True)
    return out


@pytest.fixture(scope="module")
def klipler(tmp_path_factory):
    if not FFMPEG:
        pytest.skip("ffmpeg yok")
    d = tmp_path_factory.mktemp("qcsn")
    t = np.arange(N) / FPS
    hiz = 130.0           # px/s; her pencerede bol hareket birakir (ekrana sigsin diye modulo)
    return {
        "saglikli": _yaz(10 + hiz * t, d / "saglikli.mp4"),
        "olu_acilis": _yaz(np.where(t < 2, 10, 10 + hiz * (t - 2)), d / "olu_acilis.mp4"),
        "sonda_sonen": _yaz(np.where(t < 3, 10 + hiz * t, 10 + hiz * 3),
                            d / "sonda_sonen.mp4"),
    }


def _sonuc(yol):
    return qc.check(str(yol), "s1_01")


def test_esikler_kalibrasyon_bandinda():
    # saglikli bolum 1 kliplerinin en dusuk penceresi 5.24-7.86, bozuklarinki 2.00-2.45
    assert qc.PENCERE_RED < 2.45 <= qc.PENCERE_SUPHE < 5.24
    assert qc.PENCERE_RED >= qc.MPS_RED        # klip geneli esiginden gevsek olmasin
    assert 0 < qc.SONME_ORANI < 1


def test_saglikli_klipte_olu_saniye_yok(klipler):
    r = _sonuc(klipler["saglikli"])
    assert not any("OLU SANIYE" in i for i in r["issues"]), r["issues"]
    assert not any("DURGUN SANIYE" in w for w in r["warnings"]), r["warnings"]
    assert not any("SONDA SONUYOR" in w for w in r["warnings"]), r["warnings"]


def test_olu_acilis_yakalanir(klipler):
    r = _sonuc(klipler["olu_acilis"])
    hata = [i for i in r["issues"] if "OLU SANIYE" in i]
    assert hata, r["issues"]
    m = r["metrics"]
    assert m["motion_min_window"] < qc.PENCERE_RED
    assert m["motion_min_window_t"] < 2.0          # olu an klibin basinda
    assert m["motion_first_window"] < m["motion_last_window"]


def test_sonda_sonen_hareket_yakalanir(klipler):
    r = _sonuc(klipler["sonda_sonen"])
    assert any("OLU SANIYE" in i for i in r["issues"]), r["issues"]
    assert any("SONDA SONUYOR" in w for w in r["warnings"]), r["warnings"]
    m = r["metrics"]
    assert m["motion_min_window_t"] >= 2.0         # olu an klibin sonunda
    assert m["motion_last_window"] < m["motion_first_window"] * qc.SONME_ORANI


def test_metrikler_rapora_giriyor(klipler):
    m = _sonuc(klipler["saglikli"])["metrics"]
    for anahtar in ("motion_min_window", "motion_min_window_t",
                    "motion_first_window", "motion_last_window"):
        assert anahtar in m, anahtar


def test_ortalama_gizlese_de_pencere_yakalar(klipler):
    """Ortalamasi esigin USTUNDE olan klipte bile olu saniye bildirilir."""
    r = _sonuc(klipler["sonda_sonen"])
    assert r["metrics"]["motion_per_time"] > qc.MPS_SUPHE, "ornek klip zaten yavas sayiliyor"
    assert any("OLU SANIYE" in i for i in r["issues"])
