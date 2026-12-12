"""Konuşma metni de ses efekti de yoksa video tamamen sessiz gitmez: otomatik ortam sesi + açık uyarı. GPU'suz."""
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("fastapi")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.delenv("OTO_ORTAM_SESI", raising=False)
    monkeypatch.setattr(server_main, "_PROMPT_PARSER_OK", False)  # ayrıştırıcıdan bağımsız sına
    return server_main


def _req(sm, **kw):
    r = sm.GenerateRequest(prompt="karlı ormanda koşan bir tilki, rüzgar", duration=10, **kw)
    sm._validate_generate_request(r)
    return r


def test_metin_ve_efekt_yoksa_ortam_sesi_eklenir(sm):
    r = _req(sm)
    assert r._oto_ortam is True
    assert r.sfx_events == [{"sfx": "karlı ormanda koşan bir tilki, rüzgar", "mod": "ortam", "hafif": False,
                             "pencere": None, "kesim": False, "mekan": None, "yasak": []}]
    assert sm._ses_bekleniyor(r)  # QC artık ses kanalı bekler: sessiz çıktı yakalanır


def test_konusma_varsa_eklenmez(sm):
    r = _req(sm, speech="Merhaba")
    assert r._oto_ortam is False and not r.sfx_events


def test_istemci_efekt_verdiyse_dokunulmaz(sm):
    r = _req(sm, sfx_events=[{"sfx": "kuş cıvıltısı", "mod": "an"}])
    assert r._oto_ortam is False and r.sfx_events[0]["sfx"] == "kuş cıvıltısı"


def test_bos_efekt_listesi_bilincli_sessizlik(sm):
    r = _req(sm, sfx_events=[])
    assert r._oto_ortam is False and not r.sfx_events


def test_ortamdan_kapatilir(sm, monkeypatch):
    monkeypatch.setenv("OTO_ORTAM_SESI", "0")
    r = _req(sm)
    assert r._oto_ortam is False and not r.sfx_events


def test_istemci_ic_alani_gonderemez(sm):
    """_oto_ortam iç durum: istek gövdesinden ayarlanamaz."""
    r = sm.GenerateRequest.model_validate({"prompt": "x", "speech": "merhaba"})
    sm._validate_generate_request(r)
    assert r._oto_ortam is False
    assert "_oto_ortam" not in sm.GenerateRequest.model_fields


def test_uzun_prompt_80_karaktere_kirpilir(sm):
    r = sm.GenerateRequest(prompt="a " * 100, duration=5)
    sm._validate_generate_request(r)
    assert len(r.sfx_events[0]["sfx"]) <= 80
