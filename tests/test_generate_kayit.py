"""video/generate.py: pipeline'ın float [0,1] çıktısı siyah videoya dönmemeli (runpod/generate.py'den taşındı).
diffusers WanPipeline varsayılanı output_type="np" (float); uint8'e doğrudan cast tüm kareleri 0 yapar.
LightTAE (--vae hizli) çıktısı [0,1] dışına taşabilir; kırpılmadan 255 ile çarpılırsa renk bozulur.
Ayrıca: kalite LoRA'sı Wan2.2 hızlı modunun lightx2v adaptörlerini kapatmamalı."""
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("torch")

VIDEO = Path(__file__).resolve().parents[1] / "video"
GEN = VIDEO / "generate.py"


@pytest.fixture(scope="module")
def gen():
    sys.path.insert(0, str(VIDEO))
    sys.modules.pop("generate", None)
    import generate
    return generate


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


def test_kayit_float_kareler_siyah_degil(gen, tmp_path):
    iio = pytest.importorskip("imageio")
    pytest.importorskip("imageio_ffmpeg")
    kareler = list(np.full((8, 64, 64, 3), 0.6, dtype=np.float32))  # pipeline np çıktısı biçimi
    out = tmp_path / "v.mp4"
    gen.kareleri_kaydet(kareler, str(out), 8)
    ilk = iio.get_reader(str(out)).get_data(0)
    assert 140 < ilk.mean() < 165, ilk.mean()


def test_kayit_tasan_float_renk_bozmaz(gen, tmp_path):
    iio = pytest.importorskip("imageio")
    pytest.importorskip("imageio_ffmpeg")
    kareler = list(np.full((8, 64, 64, 3), 1.02, dtype=np.float32))  # LightTAE taşması: beyaz kalmalı
    out = tmp_path / "t.mp4"
    gen.kareleri_kaydet(kareler, str(out), 8)
    assert iio.get_reader(str(out)).get_data(0).mean() > 240


def test_kayit_export_to_video_kullaniyor(gen):
    kaynak = GEN.read_text(encoding="utf-8")
    assert "export_to_video(frames" not in kaynak, "kareler _kare_uint8'den geçmeden yazılmamalı"
    assert "kareleri_kaydet(frames, path, fps)" in kaynak


class _Pipe:
    def __init__(self, aktif):
        self._aktif, self.cagri = list(aktif), []

    def get_active_adapters(self):
        return list(self._aktif)

    def set_adapters(self, adlar, adapter_weights):
        self._aktif = list(adlar)
        self.cagri.append((list(adlar), list(adapter_weights)))


def test_kalite_lorasi_lightx2v_adaptorlerini_kapatmaz(gen):
    p = _Pipe(["lightx2v", "lightx2v_2"])  # Wan2.2 hızlı mod: GGUF'ta birleştirilmeden kalır
    gen.adaptor_ekle(p, ["quality_hi", "quality_lo"], [0.8, 0.8])
    assert p.cagri[-1] == (["lightx2v", "lightx2v_2", "quality_hi", "quality_lo"], [1.0, 1.0, 0.8, 0.8])


def test_adaptor_agirligi_korunur_ve_guncellenir(gen):
    p = _Pipe([])
    gen.adaptor_ekle(p, ["quality"], [0.6])
    gen.adaptor_ekle(p, ["ozel"], [0.9])
    gen.adaptor_ekle(p, ["quality"], [0.7])
    assert p.cagri[-1] == (["quality", "ozel"], [0.7, 0.9])


def test_kalite_lorasi_set_adapters_dogrudan_cagirmaz():
    kaynak = GEN.read_text(encoding="utf-8")
    assert 'set_adapters(["quality' not in kaynak


def test_wan22_negatifi_wan21_terimlerini_korur(gen):
    assert gen.WAN22_NEGATIVE.startswith(gen.WAN_NEGATIVE)
    assert "twisted wrists" in gen.WAN22_NEGATIVE and "temporal inconsistency" in gen.WAN22_NEGATIVE
    assert "(WAN22_NEGATIVE if is22 else WAN_NEGATIVE)" in GEN.read_text(encoding="utf-8")


def test_eski_model_adi_ve_kalite_bayraklari(gen):
    assert gen.pick_model("wan22-14b") == "wan22"
    assert gen.pick_model("wan14b") == "wan14b"
    kaynak = GEN.read_text(encoding="utf-8")
    assert '"--upscaler", upscaler' in kaynak and 'upscaler = "seedvr2" if args.hd60s else "esrgan"' in kaynak
    assert "args.steps = args.steps or 50" in kaynak  # --maks elle verilen --steps'i ezmez
