"""video/runpod tam denetim bulguları: I2V, lipsync VRAM yarışı, kalite varsayılanları,
hd60 geçici dosya sızıntısı. fastapi + torch yoksa sunucu testleri atlanır."""
import base64
import importlib
import io
import re
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNPOD = ROOT / "video" / "runpod"


# --- sunucu davranışı ------------------------------------------------------

def _png_b64(w=640, h=360):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (w, h), (120, 30, 30)).save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


@pytest.fixture
def modul(monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("PIL")
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui"):
        sys.modules.pop(m, None)
    import model_loader
    import state
    import workers
    return model_loader, state, workers


def test_i2v_size_calisir_ve_480p_alanina_sigar(modul):
    model_loader, _, _ = modul
    from PIL import Image
    w, h = model_loader._i2v_size(Image.new("RGB", (1920, 1080)))
    assert w % 16 == 0 and h % 16 == 0
    assert abs(w * h - 480 * 832) / (480 * 832) < 0.05
    assert abs(w / h - 16 / 9) < 0.05


def test_lipsync_offload_snapshot_kaydini_bekler(modul):
    _, state, workers = modul
    bitti = threading.Event()

    def yavas():
        time.sleep(0.3)
        bitti.set()

    t = threading.Thread(target=yavas, daemon=True)
    t.start()
    state._SNAP_THREAD = t
    state.PIPE = object()
    workers._wan_lipsync_offload_worker()
    assert bitti.is_set(), "snapshot PIPE'a referans tutarken silindi -> VRAM boşalmaz, LatentSync OOM"
    assert state.PIPE is None


def test_lipsync_reload_yukleme_durumunu_izler(modul, monkeypatch):
    model_loader, state, workers = modul
    gorulen = {}

    def sahte():
        gorulen["loading"] = state._MODEL_LOADING
        raise RuntimeError("CUDA out of memory (sahte)")

    monkeypatch.setattr(model_loader, "load_model", sahte)
    workers._wan_lipsync_reload_worker()
    assert gorulen["loading"] is True, "reload sırasında /health 'loading' görmeli"
    assert state._PIPE_RELOAD_FAILED is True
    assert "out of memory" in state._LOAD_ERROR


@pytest.fixture
def sunucu(modul, monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    model_loader, state, _ = modul

    def sahte_load():
        state.PIPE = object()
        state.ACTIVE_MODEL = "sahte"

    monkeypatch.setattr(model_loader, "load_model", sahte_load)
    server_main = importlib.import_module("server_main")
    from fastapi.testclient import TestClient
    with TestClient(server_main.app) as c:
        t = time.time()
        while state.PIPE is None and time.time() - t < 5:
            time.sleep(0.02)
        yield c, server_main, state


def test_i2v_modunda_referans_gorsel_zorunlu(sunucu):
    c, _, state = sunucu
    state.PIPE_IS_I2V = True
    r = c.post("/jobs/generate", json={"prompt": "kedi"})
    assert r.status_code == 400 and "reference_image_b64" in r.json()["detail"]


@pytest.mark.parametrize("veri", ["bu-base64-degil!!", base64.b64encode(b"duz metin").decode()])
def test_i2v_bozuk_gorsel_400(sunucu, veri):
    c, _, state = sunucu
    state.PIPE_IS_I2V = True
    r = c.post("/jobs/generate", json={"prompt": "kedi", "reference_image_b64": veri})
    assert r.status_code == 400


def test_i2v_shorts_reddedilir(sunucu):
    c, _, state = sunucu
    state.PIPE_IS_I2V = True
    r = c.post("/shorts", json={"prompt": "kedi"})
    assert r.status_code == 400


def test_lorasiz_modelde_varsayilan_adim_yukseltilir(sunucu):
    _, server_main, state = sunucu
    state.USING_LORA = False
    req = server_main.GenerateRequest(prompt="kedi")
    server_main._validate_generate_request(req)
    assert req.steps >= 30 and req.guidance > 1.0, "damıtma LoRA'sı yokken 4 adım/CFG 1.0 bulanık çıktı verir"
    # açıkça verilen değerlere dokunulmaz
    req = server_main.GenerateRequest(prompt="kedi", steps=4, guidance=1.0)
    server_main._validate_generate_request(req)
    assert (req.steps, req.guidance) == (4, 1.0)
    # LoRA varken turbo varsayılanı (TURBO_ADIM / CFG 1.0) kalır
    state.USING_LORA = True
    req = server_main.GenerateRequest(prompt="kedi")
    server_main._validate_generate_request(req)
    assert (req.steps, req.guidance) == (server_main.TURBO_ADIM, 1.0)


def test_status_uyariyi_dondurur(sunucu):
    c, _, _ = sunucu
    import jobs
    jid, job = jobs.new_job()
    job["warning"] = "LoRA yüklenemedi: x"
    assert c.get(f"/status/{jid}").json()["warning"] == "LoRA yüklenemedi: x"


def test_uzun_prompt_kesilme_uyarisi(modul):
    _, state, workers = modul

    class Tok:
        def __call__(self, metin, **_):
            return {"input_ids": metin.split()}

    class Pipe:
        tokenizer = Tok()

    state.PIPE = Pipe()
    assert workers._prompt_kesilme_uyarisi("kısa prompt") is None
    assert "512" in workers._prompt_kesilme_uyarisi("k " * 600)


def test_hd60_gecici_klasoru_temizler():
    # 1080p kayıpsız ara dosya (up.mkv) her çalıştırmada /tmp'de kalıyordu (pod'da 449 MB)
    kaynak = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert re.search(r"atexit\.register\(shutil\.rmtree,\s*tmp", kaynak)


@pytest.mark.parametrize("prompt,speech,beklenen", [
    ("türkçe konuşmalı komedi skeci", None, True),        # site logundaki gerçek istek tipi
    ("haberleri anlatan spiker", None, True),
    ("karda koşan tilki", None, False),                    # konuşma istenmemiş
    ("türkçe konuşmalı komedi", "Merhaba!", False),        # metin var, TTS çalışır
])
def test_konusma_istenip_metin_yoksa_uyarir(sunucu, prompt, speech, beklenen):
    _, server_main, _ = sunucu
    assert bool(server_main._konusma_uyarisi(prompt, speech)) is beklenen


def test_konusma_uyarisi_job_durumunda(sunucu, monkeypatch):
    c, server_main, state = sunucu
    import workers

    def sahte_uretim(*a, **k):
        raise RuntimeError("sahte üretim durdu")

    monkeypatch.setattr(workers, "_generate_clips_worker", sahte_uretim)
    jid = c.post("/jobs/generate", json={"prompt": "türkçe konuşmalı komedi skeci"}).json()["job_id"]
    t = time.time()
    while c.get(f"/status/{jid}").json()["status"] not in ("done", "error") and time.time() - t < 5:
        time.sleep(0.05)
    uyari = c.get(f"/status/{jid}").json()["warning"] or ""
    assert "konuşmasız" in uyari and "ortam sesi" in uyari  # metin yok: TTS atlanır, ortam sesi eklenir


def test_720p_latent_decode_wan_normalizasyonunu_uygular(modul):
    # 976c01a: latent mod decode'u latents/scaling_factor kullanıyordu; Wan VAE'de scaling_factor
    # yok, latentler kanal başına latents_mean/std ile normalize -> 720p videolarda renk/içerik bozuk.
    import torch
    _, _, workers = modul
    z = 4
    mean, std = [0.5, -1.0, 2.0, 0.0], [2.0, 0.5, 1.5, 3.0]
    gorulen = {}

    class Cfg:
        z_dim = z
        latents_mean = mean
        latents_std = std

    class Vae(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.w = torch.nn.Parameter(torch.zeros(1))
            self.config = Cfg()

        @property
        def dtype(self):
            return self.w.dtype

        def decode(self, x, return_dict=True):
            gorulen["girdi"] = x.clone()
            return (x[:, :3],)

    class Proc:
        def postprocess_video(self, video, output_type):
            gorulen["output_type"] = output_type
            return [["kare"] * video.shape[2]]

    class Pipe:
        vae = Vae()
        video_processor = Proc()

    lat = torch.randn(1, z, 3, 2, 2, dtype=torch.float64)
    kareler = workers._wan_latent_decode(Pipe(), lat)
    beklenen = lat.float() * torch.tensor(std).view(1, z, 1, 1, 1) + torch.tensor(mean).view(1, z, 1, 1, 1)
    assert torch.allclose(gorulen["girdi"], beklenen, atol=1e-6)
    assert gorulen["girdi"].dtype == torch.float32, "latentler VAE dtype'ına çevrilmeli"
    assert gorulen["output_type"] == "pil" and kareler == ["kare"] * 3
