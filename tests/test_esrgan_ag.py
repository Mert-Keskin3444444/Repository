"""Yerleşik ESRGAN ağı: spandrel yokken 1080p büyütme düşmesin, çıktı değişmesin."""
import ast
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import esrgan_ag  # noqa: E402


@pytest.mark.parametrize("giris,olcek", [(12, 2), (3, 4)])
def test_olcek_ve_tek_sayili_boyut(giris, olcek, tmp_path):
    ag = esrgan_ag.RRDBNet(giris, 2)
    torch.save({"params_ema": ag.state_dict()}, tmp_path / "a.pth")
    ag2, x = esrgan_ag.yukle(tmp_path / "a.pth"), torch.rand(1, 3, 21, 18)
    with torch.no_grad():
        assert ag2(x).shape == (1, 3, 21 * olcek, 18 * olcek) and torch.equal(ag(x), ag2(x))


def test_spandrel_ile_bit_bit_ayni(tmp_path):
    spandrel = pytest.importorskip("spandrel")
    torch.save({"params_ema": esrgan_ag.RRDBNet(12, 23).state_dict()}, tmp_path / "a.pth")
    x = torch.rand(1, 3, 32, 24)
    with torch.no_grad():
        assert torch.equal(esrgan_ag.yukle(tmp_path / "a.pth")(x).clamp(0, 1),     # spandrel kendisi kırpar
                           spandrel.ModelLoader().load_from_file(tmp_path / "a.pth").eval()(x))


def _hd60_islevi(ad, **ortam):
    agac = ast.parse((RUNPOD / "hd60.py").read_text(encoding="utf-8"))
    alan = {"torch": torch, **ortam}
    exec(compile(ast.Module([d for d in agac.body if getattr(d, "name", "") == ad], []), "hd60", "exec"), alan)
    return alan[ad]


def test_spandrel_yoksa_yerlesik_ag(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "spandrel", None)
    torch.save(esrgan_ag.RRDBNet(12, 1).state_dict(), tmp_path / "a.pth")
    assert isinstance(_hd60_islevi("ag_yukle")(str(tmp_path / "a.pth")), esrgan_ag.RRDBNet)


def test_bellek_yetmezse_parti_bolunur():
    boylar = []

    def m(b):
        boylar.append(len(b))
        if len(b) > 2:
            raise torch.cuda.OutOfMemoryError("dolu")
        return b.repeat_interleave(2, 2).repeat_interleave(2, 3)
    x = torch.rand(7, 3, 8, 6)
    y = _hd60_islevi("buyut", th=16, tw=12)(m, x)
    assert torch.allclose(y, torch.cat([m(k) for k in x.split(1)]), atol=1e-6)
    assert boylar[0] == 7 and max(boylar[1:]) <= 4
