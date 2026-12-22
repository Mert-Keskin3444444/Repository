"""Web sunucusu: Wan 2.1 diskten silinip yalnız Wan2.2-TI2V-5B kaldığında doğru ayarlarla çalışmalı."""
import importlib
import subprocess
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
for d in (KOK / "video" / "runpod", KOK / "video"):
    if str(d) not in sys.path:
        sys.path.insert(0, str(d))
import config  # noqa: E402


def _indir(hf, model_id, tam=True):
    d = hf / "hub" / ("models--" + model_id.replace("/", "--")) / "snapshots" / "abc"
    d.mkdir(parents=True)
    if tam:
        (d / "model_index.json").write_text("{}")


@pytest.fixture
def hf(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "HF_HOME", str(tmp_path))
    monkeypatch.delenv("WAN_SERVER_MODEL", raising=False)
    monkeypatch.delenv("USE_I2V", raising=False)
    return tmp_path


def test_yalniz_5b_varsa_5b_secilir(hf, monkeypatch):
    _indir(hf, config.MODEL_5B_ID)
    _indir(hf, config.MODEL_14B_ID, tam=False)  # silinen modelden kalan boş klasör
    assert config._sunucu_5b_mi()
    monkeypatch.setenv("WAN_SERVER_MODEL", "wan21")
    assert not config._sunucu_5b_mi()


def test_wan21_duruyorsa_davranis_degismez(hf):
    _indir(hf, config.MODEL_5B_ID)
    _indir(hf, config.MODEL_14B_ID)
    assert not config._sunucu_5b_mi()


def test_hicbiri_yoksa_eski_yol(hf):
    assert not config._sunucu_5b_mi()
    assert (config.SRC_FPS, config.MAX_FRAMES, config.LORASIZ_ADIM) == (16, 81, 50)


def test_sinema_5bde_480p_uretmez(monkeypatch):
    monkeypatch.setattr(config, "SUNUCU_5B", True)
    assert config.uretim_boyutu("sinema") == (1280, 720)
    assert config.uretim_boyutu("sinema", True) == (720, 1280)


@pytest.fixture
def workers():
    pytest.importorskip("torch")
    pytest.importorskip("PIL")
    return importlib.import_module("workers")


@pytest.mark.parametrize("ad,beklenen", [
    ("Wan-AI/Wan2.2-T2V-A14B-Diffusers", True), ("Wan-AI/Wan2.2-TI2V-5B-Diffusers", False),
    ("Wan-AI/Wan2.1-T2V-14B-Diffusers", False), (None, False)])
def test_guidance_scale_2_yalniz_moe_modele_gider(workers, monkeypatch, ad, beklenen):
    monkeypatch.setattr(workers.state, "ACTIVE_MODEL", ad)
    assert workers._moe_mu() is beklenen


def test_boyuta_getir_orani_bozmaz(workers):
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (1280, 704))
    ImageDraw.Draw(im).ellipse((540, 252, 740, 452), fill="white")
    cikti = workers._boyuta_getir([im], 1280, 720)[0]
    x0, y0, x1, y1 = cikti.convert("L").point(lambda p: 255 if p > 128 else 0).getbbox()
    assert cikti.size == (1280, 720)
    assert abs((x1 - x0) - (y1 - y0)) <= 1  # daire daire kalır


@pytest.mark.parametrize("w,h", [(144, 80), (80, 144)])
def test_minik_5b_ile_klip_uretimi(workers, monkeypatch, tmp_path, w, h):
    """Gerçek WanPipeline (rastgele minik ağırlık): boyut, süre ve kare hızı uçtan uca tutmalı."""
    pytest.importorskip("diffusers")
    import shutil
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg yok")
    from test_otonom_uretim import _minik_pipe
    pipe = _minik_pipe(False)
    monkeypatch.setattr(pipe.vae, "to", lambda *a, **k: pipe.vae)  # GPU yok
    monkeypatch.setattr(workers.config, "SUNUCU_5B", True)
    monkeypatch.setattr(workers.config, "SRC_FPS", 24)
    monkeypatch.setattr(workers.config, "OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(workers.state, "PIPE", pipe)
    monkeypatch.setattr(workers.state, "PIPE_IS_I2V", False)
    monkeypatch.setattr(workers.state, "RIFE_NET", None)
    monkeypatch.setattr(workers.state, "ACTIVE_MODEL", config.MODEL_5B_ID)
    monkeypatch.setattr(workers, "_wan_hazirla", lambda: None)
    cagri = {}
    asil = type(pipe).__call__

    def casus(self, *a, **k):
        cagri.update(k)
        return asil(self, *a, **k)
    monkeypatch.setattr(type(pipe), "__call__", casus)
    job = {}
    yollar, _ = workers._generate_clips_worker("a cat", "bad", w, h, 25, 1, 2, 5.0, 1, "t", "u", job)
    assert (cagri["width"], cagri["height"]) == (w // 32 * 32, h // 32 * 32)
    assert cagri["output_type"] == "latent" and "guidance_scale_2" not in cagri
    b = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-count_frames", "-show_entries",
                        "stream=width,height,r_frame_rate,nb_read_frames", "-of", "csv=p=0", yollar[0]],
                       capture_output=True, text=True).stdout.strip().split(",")
    assert b[:3] == [str(w), str(h), "60/1"]
    assert 60 <= int(b[3]) <= 64  # 25 kare / 24 fps ~ 1.04 sn
