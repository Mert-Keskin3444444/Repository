"""API 'ses_profili' alanı: verilmezse _tts_worker çağrısı birebir eskisi (profil kwarg'ı YOK),
verilince kanonik ad geçer; bilinmeyen ad GPU sırasından ÖNCE 400."""
import asyncio
import sys
import types
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.fixture
def srv(monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("fastapi")
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi",
              "ses_profilleri"):
        sys.modules.pop(m, None)
    import server_main
    return server_main


def _sahte(srv, monkeypatch, cagrilar):
    def sahte_tts(metin, out, *a, **k):
        cagrilar.append(k)
        Path(out).write_bytes(b"RIFF")
        return types.SimpleNamespace(returncode=0, stderr="")

    async def sahte_in_thread(fn, *a, **k):
        return fn(*a, **k)
    monkeypatch.setattr(srv.workers, "_tts_worker", sahte_tts)
    monkeypatch.setattr(srv.workers, "_in_thread", sahte_in_thread)
    monkeypatch.setattr(srv.state, "_GPU_LOCK", asyncio.Lock())


def _pre(srv, req, tmp_path):
    return asyncio.run(srv._tts_pre_uret(req, str(tmp_path / "a.wav"), srv.config.EMOTION_PARAMS["nötr"],
                                         "nötr", "tts.py", "py", None))


def test_profilsiz_cagri_birebir_eski(srv, monkeypatch, tmp_path):
    cagrilar = []
    _sahte(srv, monkeypatch, cagrilar)
    req = srv.GenerateRequest(prompt="x", speech="Merhaba dünya.")
    srv._ses_profili_dogrula(req)
    _pre(srv, req, tmp_path)
    assert cagrilar == [{"stil": srv.config.EMOTION_STIL["nötr"], "motor": "oto"}]


def test_profil_kanonik_adla_gecer(srv, monkeypatch, tmp_path):
    cagrilar = []
    _sahte(srv, monkeypatch, cagrilar)
    req = srv.GenerateRequest(prompt="x", speech="Merhaba dünya.", ses_profili="Akıcı Kadın")
    srv._ses_profili_dogrula(req)
    assert req.ses_profili == "akici_kadin"
    _pre(srv, req, tmp_path)
    assert cagrilar[0]["profil"] == "akici_kadin"


def test_yok_degeri_profilsiz_yola_doner(srv):
    req = srv.GenerateRequest(prompt="x", ses_profili="yok")
    srv._ses_profili_dogrula(req)
    assert req.ses_profili is None and srv._profil_kw(req) == {}


def test_bilinmeyen_profil_400(srv):
    req = srv.GenerateRequest(prompt="x", speech="a", ses_profili="robot")
    with pytest.raises(srv.HTTPException) as e:
        srv._validate_generate_request(req)
    assert e.value.status_code == 400 and "bilinmeyen ses profili" in e.value.detail


def test_lipsync_hatti_profili_tasir(srv, monkeypatch, tmp_path):
    cagrilar = []
    _sahte(srv, monkeypatch, cagrilar)
    monkeypatch.setattr(srv.config, "OUTPUT_DIR", str(tmp_path))
    # TTS'ten sonrası (lipsync/gömme) bu testin konusu değil: ilk TTS çağrısından sonra dur
    monkeypatch.setattr(srv.os.path, "getsize", lambda p: (_ for _ in ()).throw(RuntimeError("dur")))

    async def kos(**k):
        try:
            await srv._run_tts_lipsync_pipeline("Merhaba.", "nötr", "tr", "nötr", 3.0, str(tmp_path / "v.mp4"),
                                                "ts", "uid", lipsync=False, **k)
        except Exception:
            pass
    asyncio.run(kos())
    asyncio.run(kos(ses_profili="asmr_erkek"))
    assert "profil" not in cagrilar[0] and cagrilar[1]["profil"] == "asmr_erkek"


def test_tts_endpoint_profil(srv, monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    cagrilar = []
    _sahte(srv, monkeypatch, cagrilar)
    monkeypatch.setattr(srv.config, "OUTPUT_DIR", str(tmp_path))
    c = TestClient(srv.app)
    assert c.post("/tts", json={"text": "Merhaba.", "ses_profili": "robot"}).status_code == 400
    assert c.post("/tts", json={"text": "Merhaba."}).status_code == 200
    assert c.post("/tts", json={"text": "Merhaba.", "ses_profili": "ince_erkek"}).status_code == 200
    assert "profil" not in cagrilar[0] and cagrilar[1]["profil"] == "ince_erkek"
