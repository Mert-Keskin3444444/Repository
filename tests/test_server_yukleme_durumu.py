"""server_main: model yükleme hatası görünür olmalı, reload kilitlenmemeli,
yükleme sürerken LatentSync / ikinci load_model başlamamalı.
fastapi + torch yoksa atlanır (GPU'suz CI)."""
import importlib
import sys
import threading
import time
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("torch")
pytest.importorskip("httpx")
pytest.importorskip("uvicorn")

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.fixture
def sunucu(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui"):
        sys.modules.pop(m, None)
    import model_loader
    import state
    calls = {"n": 0, "fail": True, "gate": threading.Event()}

    def sahte_load():
        calls["n"] += 1
        calls["gate"].wait(5)
        if calls["fail"]:
            raise RuntimeError("CUDA out of memory (sahte)")
        state.PIPE = object()
        state.ACTIVE_MODEL = "sahte"

    monkeypatch.setattr(model_loader, "load_model", sahte_load)
    server_main = importlib.import_module("server_main")
    from fastapi.testclient import TestClient
    with TestClient(server_main.app) as c:
        yield c, calls, state


def _bekle(kosul, sure=5):
    t = time.time()
    while time.time() - t < sure:
        if kosul():
            return True
        time.sleep(0.05)
    return False


def test_yukleme_hatasi_health_de_gorunur_ve_reload_tetiklenir(sunucu):
    c, calls, state = sunucu
    assert c.get("/health").json()["status"] == "loading"
    # yükleme sürerken /lipsync LatentSync'i başlatmamalı
    r = c.post("/lipsync", files={"video": ("v.mp4", b"x"), "audio": ("a.wav", b"y")})
    assert r.status_code == 503 and "yukleniyor" in r.json()["detail"]
    calls["gate"].set()
    assert _bekle(lambda: c.get("/health").json()["status"] == "load_failed")
    h = c.get("/health").json()
    assert "out of memory" in h["load_error"]
    # sonraki istek 503 alır ama arka plan reload'u tetikler; ikinci yükleme başarılı
    calls["fail"] = False
    r = c.post("/jobs/generate", json={"prompt": "kedi"})
    assert r.status_code == 503 and "yeniden" in r.json()["detail"]
    assert _bekle(lambda: c.get("/health").json()["status"] == "ready")
    assert calls["n"] == 2
    assert c.get("/health").json()["load_error"] is None


def test_yukleme_surerken_ikinci_load_model_baslamaz(sunucu):
    c, calls, state = sunucu
    for _ in range(3):
        r = c.post("/jobs/generate", json={"prompt": "kedi"})
        assert r.status_code == 503 and "yukleniyor" in r.json()["detail"]
    calls["fail"] = False
    calls["gate"].set()
    assert _bekle(lambda: c.get("/health").json()["status"] == "ready")
    assert calls["n"] == 1
