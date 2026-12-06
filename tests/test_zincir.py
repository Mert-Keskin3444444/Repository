"""zincir: klipler önceki son kareden başlar, geçişte renk/tekrar kare/QC doğru işlenir."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.fixture(scope="module")
def z():
    spec = importlib.util.spec_from_file_location("zincir", RUNPOD / "zincir.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _kare(r, g, b, h=8, w=8):
    return np.tile(np.array([r, g, b], np.uint8), (h, w, 1))


class SahteBoruHatti:
    """I2V taklidi: ilk kare = verilen görüntü, sonra her karede parlaklık +2; float [0,1] döner."""
    def __init__(self, kayma=0, kare=5):
        self.girdiler, self.kayma, self.kare = [], kayma, kare

    def __call__(self, k, bas, deneme):
        self.girdiler.append((k, bas.copy(), deneme))
        out = []
        for i in range(self.kare):
            f = bas.astype(np.int16) + 2 * i + (self.kayma if i else 0)
            out.append(np.clip(f, 0, 255).astype(np.float32) / 255.0)
        return np.stack(out)


def test_lab_gidis_donus(z):
    rng = np.random.default_rng(0)
    x = rng.integers(0, 256, (16, 16, 3), dtype=np.uint8)
    assert np.abs(z.lab_rgb(z.rgb_lab(x)).astype(int) - x).max() <= 1


def test_klip_onceki_son_kareden_baslar_ve_tekrar_kare_atilir(z):
    bh = SahteBoruHatti()
    capa = _kare(100, 80, 60)
    out = z.zincir_uret(bh, 3, lambda k: capa, renk=False, log=lambda _: None)
    assert [len(f) for f in out] == [5, 4, 4]
    assert np.array_equal(bh.girdiler[0][1], capa)
    assert np.array_equal(bh.girdiler[1][1], out[0][-1])      # kayıpsız son kare
    assert np.array_equal(bh.girdiler[2][1], out[1][-1])
    # geçişte donma yok: klip 2'nin ilk karesi klip 1'in son karesiyle aynı değil
    assert not np.array_equal(out[0][-1], out[1][0])


def test_kesimde_zincir_kirilir_capa_kullanilir(z):
    bh = SahteBoruHatti()
    capalar = {0: _kare(10, 10, 10), 2: _kare(200, 50, 50)}
    out = z.zincir_uret(bh, 3, lambda k: capalar[k], kesimler=[False, False, True], log=lambda _: None)
    assert np.array_equal(bh.girdiler[2][1], capalar[2]) and len(out[2]) == 5


def test_renk_esleme_yalniz_baglanti_noktasinda(z):
    ref = _kare(120, 100, 80)
    # model rengi kaydırmış: tüm klip +30 kırmızı; son karelerde bilinçli ışık değişimi var
    frames = [_kare(150, 100, 80)] * 20 + [_kare(200, 150, 100)] * 4
    out = z.renk_esle(frames, ref, gecis=16)
    assert np.abs(out[0].astype(int) - ref).max() <= 2       # bağlantıda tam eşleşir
    assert out[8][0, 0, 0] < 150                              # geçiş boyunca azalarak
    assert np.array_equal(out[16], frames[16])                # sonrasına dokunulmaz
    assert np.array_equal(out[-1], frames[-1])                # bilinçli ışık değişimi korunur


def test_qc_reddi_sonraki_klipten_once_yeniden_uretir(z):
    bh = SahteBoruHatti()
    kararlar = iter([{"reroll": False}, {"reroll": True, "errors": ["flicker"]}, {"reroll": False},
                     {"reroll": False}])
    sira = []

    def qc(k, frames):
        sira.append(k)
        return next(kararlar)
    z.zincir_uret(bh, 3, lambda k: _kare(90, 90, 90), qc=qc, log=lambda _: None)
    assert sira == [0, 1, 1, 2]
    assert [(k, d) for k, _, d in bh.girdiler] == [(0, 0), (1, 0), (1, 1), (2, 0)]
    # klip 3, klip 2'nin KABUL edilen (ikinci) üretiminden devam eder
    assert np.array_equal(bh.girdiler[1][1], bh.girdiler[2][1])


def test_qc_deneme_siniri(z):
    bh = SahteBoruHatti()
    out = z.zincir_uret(bh, 1, lambda k: _kare(90, 90, 90), qc=lambda k, f: {"reroll": True},
                        max_deneme=2, log=lambda _: None)
    assert len(bh.girdiler) == 2 and len(out) == 1


def test_tek_kare_donerse_hata(z):
    with pytest.raises(RuntimeError, match="en az 2"):
        z.zincir_uret(SahteBoruHatti(kare=1), 2, lambda k: _kare(1, 1, 1), log=lambda _: None)
