"""Yüz onarımı: iz doğru yüzde kalmalı, onarım yalnız yüzü değiştirmeli, hata hazır klibi düşürmemeli."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))
import otonom_yuz as y  # noqa: E402

cv2 = pytest.importorskip("cv2")


def _kareler(n=9, h=320, w=192):
    ur = np.random.default_rng(0)
    return np.stack([cv2.GaussianBlur(ur.integers(0, 255, (h, w, 3), np.uint8), (0, 0), 3)] * n)


def test_iz_ilk_yuzde_kalir_ve_ziplamaz():
    b = [[(50, 50, 40), (150, 60, 30)], [(54, 51, 40), (150, 60, 30)], [(150, 60, 30)], [(60, 52, 41)]]
    iz = y.yuz_izi(b)
    assert sorted(iz) == [0, 1, 3] and iz[3][0] == 60
    assert y.yuz_izi([[], [(50, 50, 40)]]) == {} and y.yuz_izi([]) == {}


def test_yuz_alti_en_buyuk_yuzden_olculur(monkeypatch, tmp_path):
    yollar = [str(tmp_path / f"{i}.png") for i in range(2)]
    for yol in yollar:
        cv2.imwrite(yol, _kareler(1)[0])                                    # 192x320
    bulgu = iter([np.float32([[10, 250, 15, 20], [50, 40, 30, 40]]), None])
    monkeypatch.setattr(y, "bulucu_yolu", lambda: "x")
    monkeypatch.setattr(cv2.FaceDetectorYN, "create", lambda *_: type("B", (), {"detect": lambda self, k: (1, next(bulgu))})())
    assert y.yuz_alti(yollar) == [6.0, None]                                # (320 - 80) / 40
    with pytest.raises(AttributeError):
        y.yuz_alti([str(tmp_path / "yok.png")])


def test_yuz_kaybolunca_onarim_yumusakca_birakilir():
    yol, guc = y.yol_ve_guc({i: (50 + i, 60, 40) for i in range(20)}, 60)
    assert guc[10] > 0.99 and guc[40] == 0 and 0 < guc[20] < 0.95
    assert np.abs(np.diff(yol[:, 0])).max() < 2


def test_yerine_koyma_yalniz_yuzu_degistirir():
    k = _kareler()
    yol, guc = y.yol_ve_guc({i: (96.0, 120.0, 50.0) for i in range(9)}, 9)
    kirpik = y.kirp(k, yol)
    ayni = k.copy()
    y.yerine_koy(ayni, kirpik, kirpik, yol, guc)
    assert np.abs(ayni.astype(int) - k).max() <= 6        # onarım bir şey değiştirmezse kare de değişmez
    yeni = kirpik.copy()
    b = slice(int(y.KUTU * 0.42), int(y.KUTU * 0.58))
    yeni[:, b, b] = 255
    son = k.copy()
    y.yerine_koy(son, yeni, kirpik, yol, guc)
    fark = np.abs(son.astype(int) - k).max(-1)[0]
    assert fark[110:130, 90:100].max() > 40 and fark[:, :30].max() == 0 and fark[200:].max() == 0


def test_kenardaki_yuz_kareden_tasmaz():
    k = _kareler()
    yol, guc = y.yol_ve_guc({i: (4.0, 6.0, 50.0) for i in range(9)}, 9)
    kirpik = y.kirp(k, yol)
    y.yerine_koy(k, kirpik, kirpik, yol, guc)


@pytest.mark.parametrize("boy,cagrilir", [(60, True), (210, True), (300, False), (15, False)])
def test_yalniz_uygun_boydaki_yuz_onarilir(monkeypatch, boy, cagrilir):
    k = _kareler().astype(np.float32) / 255
    monkeypatch.setattr(y, "yuzleri_bul", lambda x: [[(96.0, 120.0, float(boy))]] * len(x))
    cagri = []
    monkeypatch.setattr(y, "yeniden_ciz", lambda p, kirpik, *a: cagri.append(1) or kirpik)
    son, durum = y.onar(None, k, None, 1, "cpu")
    assert bool(cagri) == cagrilir and len(son) == len(k)
    assert (son is k) != cagrilir and ("onarıldı" in durum) == cagrilir


def test_hata_klibi_dusurmez(monkeypatch):
    k = _kareler().astype(np.float32) / 255
    monkeypatch.setattr(y, "yuzleri_bul", lambda x: 1 / 0)
    son, durum = y.onar(None, k, None, 1, "cpu")
    assert son is k and "UYARI" in durum


def test_metin_kahramandan_gelir():
    bas = "A young fisherman of twenty-five. He has hazel eyes and short dark hair. He wears a navy jacket. "
    m = y.yuz_metni([bas + "He runs up the steps. Film still.", bas + "He opens the door. Film still."])
    assert "young fisherman" in m and "hazel eyes" in m and "navy" not in m
    assert "{" not in y.yuz_metni([]) and "  " not in y.yuz_metni([])


def test_yeniden_cizim_boyutu_ve_ilk_kareyi_korur():
    torch = pytest.importorskip("torch")
    pytest.importorskip("diffusers")
    from test_otonom_uretim import _minik_pipe
    pipe = _minik_pipe(False)
    kirpik = _kareler(9, 64, 64)
    kod = (torch.randn(1, 512, pipe.transformer.config.text_dim, dtype=pipe.transformer.dtype),) * 2
    son = y.yeniden_ciz(pipe, kirpik, kod, 1, "cpu", adim=4)
    assert son.shape == kirpik.shape and son.dtype == np.uint8
    assert pipe.scheduler._begin_index is None
