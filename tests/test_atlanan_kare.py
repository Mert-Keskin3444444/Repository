"""Video modeli saniyede bir kare atlar gibi çiziyor (24 karede bir tek adımda iki kat hareket): 60 fps adımı o adımı iki kat uzun gösterir."""
import shutil
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]
import atlanan_kare as ak  # noqa: E402
import buyutme_denetimi as bd  # noqa: E402

FFMPEG = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")


def _fark(n, evre=None, kat=2.0, tohum=1):
    """n karelik sahnenin kare farkları; evre: atlanan adımın döngüdeki yeri."""
    d = 4 + np.sin(np.arange(n - 1) / 9) + np.random.default_rng(tohum).normal(0, 0.3, n - 1)
    if evre is not None:
        d[evre::24] *= kat
    d[0] = 0.4                                                 # klibin ilk iki karesi neredeyse aynıdır
    return list(d)


def test_atlanan_adim_sahne_sahne_bulunur():
    fark = [*_fark(120, 11), 60.0, *_fark(120), 60.0, *_fark(120, 0, 1.7), 60.0, *_fark(41, 15), 60.0]
    assert ak.sahnede(fark, 0, 120) == [11, 35, 59, 83, 107]
    assert ak.sahnede(fark, 120, 240) == []
    assert ak.sahnede(fark, 240, 360) == [264, 288, 312, 336]
    assert ak.sahnede(fark, 360, 401) == []                    # iki kez görülen yeter kanıt değil


@pytest.mark.parametrize("tohum", range(6))
def test_ritimli_hareket_atlama_sayilmaz(tohum):
    """Yarım saniyede bir basan adım ya da vuran çekiç her döngüde iki yerde tepe yapar; bir kez sıçrayan şimşek de döngü değildir."""
    for yer, kat in ((np.s_[5::12], 1.8), ([30, 71], 4), (np.s_[4::17], 2)):
        d = np.array(_fark(120, tohum=tohum))
        d[yer] *= kat
        assert ak.sahnede(list(d), 0, 120) == []


def test_atlanan_adim_iki_kat_surer_sahnenin_suresi_degismez():
    anlar = ak.anlar(240, [11, 35, 59, 83, 107], [120])
    adim = [b - a for a, b in zip(anlar, anlar[1:])]
    assert len(anlar) == 241 and anlar[0] == 0 and anlar[120] == 120 and anlar[240] == 240
    assert adim[11] == 2 * adim[10] == Fraction(240, 125) and set(adim[120:]) == {1}
    assert max(abs(a - i) for i, a in enumerate(anlar)) < 1    # ses en çok bir kare oynar
    assert ak.anlar(5) == [0, 1, 2, 3, 4, 5]


def _kayan():
    """İki sahne: kayan desen; ilkinde her 24 adımda bir hareket iki katına çıkar. (kareler, her karenin deseninki yeri)"""
    desen = np.kron(np.random.default_rng(1).integers(40, 216, (26, 80)), np.ones((16, 16)))
    yerler, yer = [], 0
    for i in range(192):
        yerler.append(yer)
        yer += 8 if i < 96 and i % 24 == 7 else 4
    return lambda yer, i: np.repeat(desen[:, round(yer) % 700 + (300 if i >= 96 else 0):][:416, :234, None], 3, 2), yerler


def _yaz(kareler, yol, fps):
    kareler = np.stack(kareler).astype(np.uint8)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "234x416", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                    "-preset", "ultrafast", "-crf", "8", "-pix_fmt", "yuv420p", str(yol)], input=kareler.tobytes(), check=True)
    return str(yol)


@FFMPEG
def test_videodan_okunur_ve_buyutme_denetimi_yeni_anlari_bilir(tmp_path):
    kare, yerler = _kayan()
    kaynak = _yaz([kare(y, i) for i, y in enumerate(yerler)], tmp_path / "k.mp4", 24)
    atlanan = ak.bul(kaynak, [96])
    assert atlanan == [7, 31, 55, 79]
    anlar, cikan, hiz = ak.anlar(192, atlanan, [96]), [], []
    for j in range(480):
        t = Fraction(j * 2, 5)
        i = next(k for k in range(192) if anlar[k] <= t < anlar[k + 1])
        pay = float((t - anlar[i]) / (anlar[i + 1] - anlar[i]))
        s = i if i in (95, 191) else i + 1
        hiz.append(yerler[i] + pay * (yerler[s] - yerler[i]))
        cikan.append(kare(hiz[-1], i))
    akan = np.diff(hiz[:235])
    assert akan.max() < 1.05 * akan.min()                      # 60 fps'te hareket artık takılmaz
    yol = _yaz(cikan, tmp_path / "c.mp4", 60)
    assert bd.denetle(kaynak, yol, 24.0, 60, anlar=anlar)[0] == 0


def test_60_fps_adimina_aktarilir():
    rife, hd60 = ((KOK / "video/runpod" / ad).read_text(encoding="utf-8") for ad in ("rife_interp.py", "hd60.py"))
    assert '"--atlanan", "" if fps_degisti else a.atlanan' in hd60 and "atlanan_kare.anlar(n, atlanan, kesmeler)" in rife
    # 4K'da fps büyütmeden önce değişir: o çevrim de aynı adımları bilmezse takılma kalır, büyütme denetimi de görüntüyü başka sanır
    once = hd60[hd60.index("fps_degisti = os.path.join(tmp, \"fps.mp4\"), True"):]
    assert '"--atlanan", a.atlanan' in once[:once.index("check=True")]


def test_bozuk_dosya_uretimi_durdurmaz(tmp_path):
    (tmp_path / "x.mp4").write_bytes(b"bozuk")
    assert ak.bul(str(tmp_path / "x.mp4")) == []
