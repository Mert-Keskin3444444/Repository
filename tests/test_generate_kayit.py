"""video/runpod/generate.py: pipeline'ın float [0,1] çıktısı siyah videoya dönmemeli.
diffusers WanPipeline varsayılanı output_type="np" (float); eski kod uint8'e
doğrudan cast edip tüm kareleri 0 yapıyordu. torch/numpy yoksa atlanır."""
import importlib.util
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("torch")

GEN = Path(__file__).resolve().parents[1] / "video" / "runpod" / "generate.py"


@pytest.fixture(scope="module")
def gen():
    spec = importlib.util.spec_from_file_location("runpod_generate", GEN)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_float_kare_siyah_olmaz(gen):
    f = np.full((8, 8, 3), 0.5, dtype=np.float32)
    k = gen._kare_uint8(f)
    assert k.dtype == np.uint8 and k.max() == 128


def test_float_sinirlar_ve_uint8_degismez(gen):
    f = np.array([[[-0.1, 0.0, 1.2]]], dtype=np.float32)
    assert gen._kare_uint8(f).tolist() == [[[0, 0, 255]]]
    u = np.array([[[3, 128, 250]]], dtype=np.uint8)
    assert gen._kare_uint8(u).tolist() == [[[3, 128, 250]]]


def test_pil_kare_aynen(gen):
    Image = pytest.importorskip("PIL.Image")
    im = Image.new("RGB", (4, 4), (10, 200, 30))
    assert gen._kare_uint8(im)[0, 0].tolist() == [10, 200, 30]


def test_save_video_float_kareler_siyah_degil(gen, tmp_path):
    iio = pytest.importorskip("imageio")
    pytest.importorskip("imageio_ffmpeg")
    kareler = np.full((8, 64, 64, 3), 0.6, dtype=np.float32)  # pipeline np çıktısı biçimi
    out = tmp_path / "v.mp4"
    gen.save_video(kareler, str(out), 8)
    ilk = iio.get_reader(str(out)).get_data(0)
    assert ilk.mean() > 100, ilk.mean()


def test_onayar_negatifi_varsayilani_ezmez(gen):
    # --human-preset/--camera-preset negatif ekleri eskiden args.negative'e yazılıyordu:
    # --negative verilmeyince WAN_NEGATIVE (bulanık, bozuk el, düşük kalite...) tamamen düşüyordu.
    from types import SimpleNamespace as NS
    v = gen.WAN_NEGATIVE
    assert gen._negatif(NS(negative=""), v) == v
    assert gen._negatif(NS(negative="", negative_ek="robotic walk"), v) == v + ", robotic walk"
    assert gen._negatif(NS(negative="bulanık", negative_ek="robotic walk"), v) == "bulanık, robotic walk"
    assert gen._negatif(NS(negative=""), None) is None
    assert gen._negatif(NS(negative="", negative_ek="x"), None) == "x"
    kaynak = GEN.read_text(encoding="utf-8")
    assert "args.negative = " not in kaynak, "önayar ekleri args.negative'i ezmemeli"
