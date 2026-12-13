"""FAZ I Madde 2: baslik/baslik_sure/altyazi API-seviyesi doğrulama testleri.

_validate_generate_request hem async hem sync /generate tarafından paylaşılır; burada yalnız
doğrulama dalı test edilir (hd60/subprocess çağrısı yok, pod/GPU gerektirmez).
"""
import sys
from pathlib import Path

import pytest
from fastapi import HTTPException

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main, "_PROMPT_PARSER_OK", False)
    return server_main


def test_baslik_80_karakteri_gecemez(sm):
    r = sm.GenerateRequest(prompt="x", baslik="a" * 81)
    with pytest.raises(HTTPException) as e:
        sm._validate_generate_request(r)
    assert e.value.status_code == 400


def test_baslik_80_karakter_tam_siniri_gecer(sm):
    r = sm.GenerateRequest(prompt="x", baslik="a" * 80)
    sm._validate_generate_request(r)  # raise etmemeli


def test_baslik_sure_aralik_disi_reddedilir(sm):
    for deger in (0.0, 0.4, 15.1, 100.0):
        r = sm.GenerateRequest(prompt="x", baslik="t", baslik_sure=deger)
        with pytest.raises(HTTPException):
            sm._validate_generate_request(r)


def test_baslik_sure_aralik_ici_kabul_edilir(sm):
    for deger in (0.5, 3.0, 15.0):
        r = sm.GenerateRequest(prompt="x", baslik="t", baslik_sure=deger)
        sm._validate_generate_request(r)


def test_altyazi_speech_olmadan_reddedilir(sm):
    r = sm.GenerateRequest(prompt="x", altyazi=True, speech=None)
    with pytest.raises(HTTPException) as e:
        sm._validate_generate_request(r)
    assert e.value.status_code == 400

    r2 = sm.GenerateRequest(prompt="x", altyazi=True, speech="   ")
    with pytest.raises(HTTPException):
        sm._validate_generate_request(r2)


def test_altyazi_speech_ile_kabul_edilir(sm):
    r = sm.GenerateRequest(prompt="x", altyazi=True, speech="merhaba dünya")
    sm._validate_generate_request(r)


def test_baslik_ve_altyazi_varsayilan_hicbiri_zorunlu_degil(sm):
    r = sm.GenerateRequest(prompt="x")
    sm._validate_generate_request(r)
    assert r.baslik is None and r.baslik_sure == 3.0 and r.altyazi is False
