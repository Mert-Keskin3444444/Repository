"""Reklam şablonu (Faz B, bug 7): Hook -> ürün yakın çekim -> kullanım -> logo/slogan, Sinema modu,
I2V ürün fotoğrafı kilidi (her klip ürün fotoğrafından başlar)."""
import asyncio
import base64
import io
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNPOD = ROOT / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))

import reklam as sablon  # noqa: E402


def test_dort_sahne_sirali_urun_her_sahnede():
    s = sablon.reklam_sahneleri("a matte black water bottle", "on a mountain hike", "Acme")
    assert [(b, e) for b, e, _ in s] == [(0.0, 1.0), (1.0, 2.0), (2.0, 3.0), (3.0, 4.0)]
    assert all("the Acme a matte black water bottle" in t for _, _, t in s)
    assert "Attention-grabbing" in s[0][2] and "close-up" in s[1][2]
    assert "on a mountain hike" in s[2][2] and "slogan" in s[3][2]


def test_kullanim_verilmezse_varsayilan():
    s = sablon.reklam_sahneleri("a lipstick")
    assert sablon.VARSAYILAN_KULLANIM in s[2][2]


@pytest.mark.parametrize("urun,kw", [("", {}), ("x" * 121, {}), ("ok ürün", {"kullanim": "a | b"}),
                                     ("{urun}", {})])
def test_gecersiz_girdi(urun, kw):
    with pytest.raises(sablon.SablonHatasi):
        sablon.reklam_sahneleri(urun, **kw)


def test_istek_sinema_20sn_ve_urun_kilidi():
    g = sablon.reklam_istegi("a watch", urun_gorseli=True)
    assert (g["mod"], g["duration"], g["zincir"], g["enhance"]) == ("sinema", 20.0, False, False)
    assert len(g["scenes"]) == 4 and g["avoid"] and g["shared_visual"]
    assert "zincir" not in sablon.reklam_istegi("a watch")


@pytest.fixture
def sm(monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("torch")
    monkeypatch.syspath_prepend(str(RUNPOD))
    monkeypatch.syspath_prepend(str(ROOT))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi", "reklam"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main.state, "PIPE", object())
    monkeypatch.setattr(server_main.state, "USING_LORA", True)
    monkeypatch.setattr(server_main.state, "_GPU_LOCK", asyncio.Lock(), raising=False)
    yakalanan = {}

    async def sahte_is(jid, job, req):
        yakalanan["req"] = req
        server_main.state._pending_gpu_requests -= 1
    monkeypatch.setattr(server_main, "_run_generate_job", sahte_is)
    monkeypatch.setattr(server_main, "_cevir", lambda m: (f"EN<{m}>", "test"))
    server_main._yakalanan = yakalanan
    return server_main


def _istemci(sm):
    from fastapi.testclient import TestClient
    return TestClient(sm.app)


def _png_b64():
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (64, 64), (200, 30, 30)).save(b, "PNG")
    return base64.b64encode(b.getvalue()).decode()


def test_sablonlar_listesi(sm):
    r = _istemci(sm).get("/sablonlar")
    assert r.status_code == 200 and r.json()["reklam"]["mod"] == "sinema"


def test_jobs_reklam_sinema_4_klip_her_klip_kendi_sahnesi(sm):
    r = _istemci(sm).post("/jobs/reklam", json={"urun": "mat siyah termos", "slogan": "Hep sıcak"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["job_id"] and j["slogan"] == "Hep sıcak" and len(j["sahneler"]) == 4
    req = sm._yakalanan["req"]
    assert (req.mod, req.sinema, req.steps, req.guidance) == ("sinema", True, sm.SINEMA_ADIM, sm.SINEMA_CFG)
    assert req.resolution == "4k" and req.duration == 20.0
    assert "EN<mat siyah termos>" in req.scenes[0][2]  # Türkçe ürün adı kalıba girmeden çevrildi
    spc = sm.config.MAX_FRAMES / sm.config.SRC_FPS
    n = -(-int(req.duration * 1000) // int(spc * 1000))
    m = sm._klip_promptlari(req, req.prompt, n, spc, False, "test")
    assert n == 4 and len(m) == 4
    for i, metin in enumerate(m):
        assert metin.startswith(req.scenes[i][2])


def test_jobs_reklam_urun_fotografi_kilidi(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE_IS_I2V", True)
    r = _istemci(sm).post("/jobs/reklam", json={"urun": "a red sneaker", "reference_image_b64": _png_b64()})
    assert r.status_code == 200, r.text
    req = sm._yakalanan["req"]
    assert req.zincir is False and not sm._zincir_istek(req)  # her klip ürün fotoğrafından başlar


def test_jobs_reklam_istemci_mod_ve_cozunurluk_ezer(sm):
    r = _istemci(sm).post("/jobs/reklam", json={"urun": "a watch", "mod": "turbo", "resolution": "1080p"})
    assert r.status_code == 200, r.text
    req = sm._yakalanan["req"]
    assert (req.mod, req.resolution, req.steps) == ("turbo", "1080p", sm.TURBO_ADIM)


@pytest.mark.parametrize("govde", [{"urun": ""}, {"urun": "a b", "kullanim": "x|y"}, {"urun": "a", "fiyat": 5}])
def test_jobs_reklam_gecersiz(sm, govde):
    assert _istemci(sm).post("/jobs/reklam", json=govde).status_code in (400, 422)


def test_sunucu_baslat_reklam_modulunu_indirir():
    # Dinamik kopya (13 Ara, Mert kuralı): tek tek isim yazılmıyor, video/runpod/*.py glob'u
    # reklam.py'yi otomatik kapsar — dosyanın o dizinde olduğunu doğrulamak yeterli.
    sh = (RUNPOD / "sunucu_baslat.sh").read_text(encoding="utf-8")
    assert 'for SRC in "$LOCAL_REPO"/video/runpod/*.py' in sh
    assert (RUNPOD / "reklam.py").is_file()
