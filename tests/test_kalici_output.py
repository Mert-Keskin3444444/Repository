"""Kalıcı çıktı yolu: videolar network volume'da (/workspace/outputs) tutulur ve teslimde silinmez.

/root konteyner diskidir; pod kapanınca/yeniden yaratılınca çıktılar kayboluyordu. Ayrıca /video
indirme sonrası dosyayı siliyordu, tekrar indirme 404 veriyordu. GPU'suz.
"""
import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("fastapi")

KOK = Path(__file__).resolve().parent.parent
RUNPOD = KOK / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main.config, "OUTPUT_DIR", str(tmp_path / "out"))
    return server_main


def test_config_varsayilan_workspace_outputs():
    """OUTPUT_DIR env yoksa /workspace/outputs; env ile değiştirilebilir. /root'a asla varsayılan değil."""
    kod = ("import sys; sys.path.insert(0, %r); import config; print(config.OUTPUT_DIR)" % str(RUNPOD))
    env = {k: v for k, v in os.environ.items() if k != "OUTPUT_DIR"}
    r = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "/workspace/outputs"
    env["OUTPUT_DIR"] = "/tmp/baska"
    r = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, env=env, timeout=60)
    assert r.stdout.strip() == "/tmp/baska"


def test_root_outputs_kodda_kalmadi():
    """video/runpod altında (kod ve betikler) /root/outputs referansı kalmamalı."""
    kalanlar = [str(p) for p in RUNPOD.rglob("*") if p.suffix in (".py", ".sh")
                and "/root/outputs" in p.read_text(encoding="utf-8", errors="ignore")]
    assert kalanlar == []


def test_video_indirme_dosyayi_silmez(sm):
    """/video/{ad} dosyayı servis eder ama silmez; ikinci indirme de çalışır."""
    os.makedirs(sm.config.OUTPUT_DIR, exist_ok=True)
    yol = Path(sm.config.OUTPUT_DIR) / "wan_test.mp4"
    yol.write_bytes(b"\x00" * 64)
    from fastapi.testclient import TestClient
    c = TestClient(sm.app)  # lifespan'sız: model yüklenmesin
    for _ in range(2):
        r = c.get("/video/wan_test.mp4")
        assert r.status_code == 200
        assert yol.exists()


def test_lifespan_cikti_klasorunu_olusturur(sm, monkeypatch):
    """Sunucu açılışında OUTPUT_DIR yoksa oluşturulur."""
    monkeypatch.setattr(sm.model_loader, "load_model_tracked", lambda: None)
    async def _bos():
        return None
    monkeypatch.setattr(sm.jobs_module, "cleanup_jobs_loop", _bos)
    assert not os.path.isdir(sm.config.OUTPUT_DIR)

    async def _calis():
        async with sm.lifespan(sm.app):
            assert os.path.isdir(sm.config.OUTPUT_DIR)
    monkeypatch.setattr(sm.torch.cuda, "empty_cache", lambda: None)
    asyncio.run(_calis())


def test_lifespan_klasor_olusturulamazsa_sunucu_acilir(sm, monkeypatch, tmp_path):
    """OUTPUT_DIR oluşturulamazsa (izin yok / volume yok) lifespan çökmez, uyarı basar."""
    engel = tmp_path / "dosya"
    engel.write_text("x")
    monkeypatch.setattr(sm.config, "OUTPUT_DIR", str(engel / "outputs"))  # dosyanın altına klasör açılamaz
    monkeypatch.setattr(sm.model_loader, "load_model_tracked", lambda: None)
    async def _bos():
        return None
    monkeypatch.setattr(sm.jobs_module, "cleanup_jobs_loop", _bos)
    monkeypatch.setattr(sm.torch.cuda, "empty_cache", lambda: None)

    async def _calis():
        async with sm.lifespan(sm.app):
            pass
    asyncio.run(_calis())
