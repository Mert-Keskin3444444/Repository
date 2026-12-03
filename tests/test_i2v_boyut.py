"""model_loader._i2v_size: referans görselli I2V isteğinde boyut hesabı (NameError regresyonu)."""
import os
import sys

import pytest

pytest.importorskip("torch")
PIL = pytest.importorskip("PIL.Image")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "video", "runpod"))


def test_i2v_size_480p_ve_720p():
    import model_loader
    img = PIL.new("RGB", (1920, 1080))
    w, h = model_loader._i2v_size(img)
    assert (w % 16, h % 16) == (0, 0)
    assert abs(w * h - 480 * 832) / (480 * 832) < 0.05
    assert abs(w / h - 16 / 9) < 0.05
    w7, h7 = model_loader._i2v_size(img, resolution="720p")
    assert abs(w7 * h7 - 720 * 1280) / (720 * 1280) < 0.05
