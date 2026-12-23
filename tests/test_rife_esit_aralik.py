"""Yavaş harekette ara kare istenen anda olmalı; hızlı/örtüşmeyen bölgede RIFE'ın sonucu değişmemeli."""
import sys
from pathlib import Path

import numpy as np
import pytest

torch = pytest.importorskip("torch")
cv2 = pytest.importorskip("cv2")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))
import rife_interp as ri  # noqa: E402


def _kare(kayma):
    doku = cv2.GaussianBlur(np.random.RandomState(1).rand(200, 260).astype(np.float32), (0, 0), 2)
    doku = (doku - doku.min()) / (doku.max() - doku.min())
    x = cv2.warpAffine(doku, np.float32([[1, 0, kayma], [0, 1, 0]]), (260, 200), flags=cv2.INTER_CUBIC)[20:180, 20:240]
    return torch.from_numpy(np.stack([x] * 3))[None]


def _dene(px, akis_x):
    ts = torch.tensor([0.4, 0.8]).view(-1, 1, 1, 1)
    yapisik = torch.cat((_kare(0), _kare(px)))                     # RIFE'ın en yakın kareye yapışmış hâli
    akis = torch.zeros(1, 4, 160, 220)
    akis[:, 0], akis[:, 2] = -akis_x / 2, akis_x / 2
    return yapisik, ri.esit_aralikli(_kare(0), _kare(px), ts, yapisik, akis)


def test_yavas_kayma_istenen_anda():
    eski, yeni = _dene(1.5, 1.0)
    for t, e, y in zip((0.4, 0.8), eski, yeni):
        gercek = _kare(1.5 * t)[0, :, 20:-20, 20:-20]
        assert (y[:, 20:-20, 20:-20] - gercek).abs().mean() < 0.35 * (e[:, 20:-20, 20:-20] - gercek).abs().mean()


def test_hizli_harekette_rife_aynen_kalir():
    eski, yeni = _dene(12.0, 12.0)
    assert torch.allclose(eski, yeni, atol=1e-4)
