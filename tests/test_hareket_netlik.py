"""Hareket netleştirme: kareler kayıpsız geçer, sahneler karışmaz, kenarda parlak çizgi kalmaz."""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
torch = pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))
import hareket_netlik as h

ffmpeg_ister = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")


def _oku(yol):
    c, kareler = cv2.VideoCapture(str(yol)), []
    while (k := c.read())[0]:
        kareler.append(k[1])
    return np.stack(kareler), c.get(cv2.CAP_PROP_FPS)


@pytest.mark.parametrize("n,kes", [(120, []), (480, [120, 240, 360]), (130, [5, 5, 129, 200, 0]), (1, []), (41, [40])])
def test_pencereler_her_kareyi_bir_kez_yazar_ve_sahneden_tasmaz(n, kes):
    p = h.pencereler(n, kes)
    assert [k for _, _, i, j in p for k in range(i, j)] == list(range(n))
    for a, b, i, j in p:
        assert a <= i < j <= b and b - a <= h.PENCERE + 2 * h.ORTAK
        assert not any(a < k < b for k in kes)          # komşu kareler başka sahneden gelmez


@ffmpeg_ister
@pytest.mark.parametrize("w,yuk", [(96, 64), (95, 63)])
def test_ag_hicbir_sey_yapmazsa_kareler_bit_bit_ayni_kalir(tmp_path, w, yuk):
    giris, cikis = tmp_path / "a.mkv", tmp_path / "net.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=size={w}x{yuk}:rate=24", "-frames:v", "50", "-c:v", "ffv1",
                    "-pix_fmt", "bgr0", str(giris)], check=True)
    assert h.netlestir(str(giris), str(cikis), [20], "cpu", torch.nn.Identity()) == 50
    (once, fps1), (sonra, fps2) = _oku(giris), _oku(cikis)
    assert np.array_equal(once, sonra) and fps1 == fps2 == 24


def test_keskinlesen_kenar_cevresindeki_renkleri_asmaz():
    class Parlat(torch.nn.Module):
        def forward(self, x):
            return x + 0.5
    k = np.full((2, 32, 32, 3), 100, np.uint8)
    k[:, 8:16, 8:16] = 140
    y = h._isle(Parlat(), k, "cpu")
    assert y[:, 11, 11].max() == 144 and y[:, 28, 28].max() == 104


def test_ag_bir_ve_cok_karede_calisir_boy_degismez():
    torch.manual_seed(0)
    ag = h.DSTNetPlus(c=8, k=1, n=1).eval()
    torch.nn.init.normal_(ag.wave.haar_weights)     # dosyadan gelir, kurulunca sıfırdır
    with torch.no_grad():
        for n in (1, 2, 4):
            x = torch.rand(n, 3, 38, 46)
            y = ag(x)
            assert y.shape == x.shape and torch.isfinite(y).all()
        for i, j in ((3, 0), (0, 3)):               # her kare hem öncekilerden hem sonrakilerden okur
            x2 = x.clone()
            x2[i] = 0
            assert (ag(x2)[j] - y[j]).abs().max() > 0
