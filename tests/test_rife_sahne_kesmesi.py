"""Faz C Görev 6c: in-process RIFE (workers._clip_to_60fps) sahne kesmesinde ara kare sentezlemez.

rife_interp.py (subprocess yolu) --sahne 0.2 ile kesmede en yakın kaynak kareyi yazıyordu; asıl kullanılan
in-process yolda bu koruma yoktu: kesme (ya da zincir sınırında beklenmedik sıçrama) boyunca RIFE iki
farklı görüntüyü birbirine "eritiyordu" (morph). Eşik ölçümü: 16 fps Wan kliplerinde ardışık kare farkı
en çok 0.013; 0.2 eşiği normal hareketi asla kesme saymaz.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
torch = pytest.importorskip("torch")
pytest.importorskip("PIL")
pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
W, H = 64, 48


@pytest.fixture
def w(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("workers", "state", "config"):
        sys.modules.pop(m, None)
    import workers
    monkeypatch.setattr(torch.Tensor, "cuda", lambda self, *a, **k: self)
    _tensor = torch.tensor
    monkeypatch.setattr(torch, "tensor", lambda *a, device=None, **k: _tensor(*a, **k))  # GPU'suz
    cagrilar = []

    def sahte_rife(pair, t, sl):  # doğrusal karışım; çağrılan çiftleri kaydeder
        cagrilar.append(float(t.flatten()[0]))
        out = pair[:, :3] * (1 - t) + pair[:, 3:] * t
        return None, None, [out]

    monkeypatch.setattr(workers.state, "RIFE_NET", sahte_rife, raising=False)
    monkeypatch.setattr(workers.state, "RIFE_HALF", False, raising=False)
    workers._cagrilar = cagrilar
    return workers


def _kareler(path, n):
    o = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True, check=True).stdout
    return np.frombuffer(o, np.uint8).reshape(-1, H, W, 3)


def _klip(degerler):
    return [np.full((H, W, 3), v, np.uint8) for v in degerler]


def test_kesmede_ara_kare_sentezlenmez(w, tmp_path):
    # 0-1-2 aynı sahne (yavaş değişim), 2 -> 3 sert kesme (40 -> 220)
    fr = _klip([40, 41, 42, 220, 221])
    yol = tmp_path / "k.mp4"
    assert w._clip_to_60fps(fr, str(yol), W, H, dst_fps=60)
    plan = w._rife_plani(len(fr), 60)
    sentez = [t for i, t in plan if t and i != 2]
    assert len(w._cagrilar) == len(sentez)  # kesme aralığında (i=2) RIFE hiç çağrılmadı
    cikti = _kareler(yol, len(plan)).reshape(len(plan), -1).mean(1)
    for (i, t), m in zip(plan, cikti):
        if i == 2 and t:
            beklenen = 42 if t < 0.5 else 220
            assert abs(m - beklenen) < 3, (t, m)  # karışım (ör. 131) değil, en yakın kaynak kare


def test_normal_hareket_kesme_sayilmaz(w, tmp_path):
    fr = _klip([40, 43, 46, 49, 52])  # kare başına ~0.012 (gerçek Wan kliplerindeki en büyük fark düzeyi)
    assert w._sahne_kesmeleri(fr, w._rife_plani(len(fr), 60), w.config.RIFE_SAHNE_ESIGI) == set()
    assert w._clip_to_60fps(fr, str(tmp_path / "n.mp4"), W, H, dst_fps=60)
    assert len(w._cagrilar) == sum(1 for _, t in w._rife_plani(len(fr), 60) if t)


def test_esik_sifir_kapatir(w):
    fr = _klip([0, 255])
    plan = w._rife_plani(2, 60)
    assert w._sahne_kesmeleri(fr, plan, 0) == set()
    assert w._sahne_kesmeleri(fr, plan, 0.2) == {0}


def test_varsayilan_esik_rife_interp_ile_ayni(w):
    kod = (RUNPOD / "rife_interp.py").read_text(encoding="utf-8")
    assert 'p.add_argument("--sahne", type=float, default=0.2' in kod
    assert w.config.RIFE_SAHNE_ESIGI == 0.2
