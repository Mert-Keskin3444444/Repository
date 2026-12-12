"""/jobs/generate, /generate ve /shorts bilinmeyen alanı 422 ile reddeder.

Pod testi (12 Ara): {"num_frames": 81, "ses_turu": "tts_erkek", ...} gönderildi. Pydantic bu alanları
sessizce yok saydı: duration yok -> varsayılan frames=17 -> ~1 sn (60 fps'te 61 kare), speech yok -> sessiz.
"""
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
    return server_main


def test_pod_testindeki_istek_reddedilir(sm):
    from pydantic import ValidationError
    with pytest.raises(ValidationError) as e:
        sm.GenerateRequest(prompt="x", num_frames=81, ses_turu="tts_erkek")
    alanlar = {h["loc"][0] for h in e.value.errors()}
    assert alanlar == {"num_frames", "ses_turu"}


def test_shorts_bilinmeyen_alan_reddedilir(sm):
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        sm.ShortsRequest(prompt="x", num_frames=81)


def test_dogru_alanlar_kabul_edilir(sm):
    r = sm.GenerateRequest(prompt="x", duration=10, speech="merhaba", resolution="4k", mod="turbo")
    assert (r.duration, r.speech) == (10, "merhaba")


@pytest.mark.parametrize("yol", ["/jobs/generate", "/generate", "/shorts"])
def test_endpoint_422_ve_alan_adi(sm, yol):
    from fastapi.testclient import TestClient
    r = TestClient(sm.app).post(yol, json={"prompt": "x", "num_frames": 81})
    assert r.status_code == 422
    assert "num_frames" in r.text


def test_ui_ve_ab_uret_yalniz_gecerli_alan_gonderir(sm):
    import re
    alanlar = set(sm.GenerateRequest.model_fields)
    ui = (RUNPOD / "ui.py").read_text(encoding="utf-8")
    govde = re.search(r"const body=\{(.*?)\};", ui, re.S).group(1)
    ui_alanlar = set(re.findall(r"(?:^|[,{\s])(\w+)(?=\s*[:,]|\s*$)", govde.split("...")[0])) - {"Math", "floor", "random"}
    ui_alanlar |= set(re.findall(r"body\.(\w+)\s*=", ui)) | set(re.findall(r"\{(\w+):\w+\}\)", govde))
    assert ui_alanlar <= alanlar, ui_alanlar - alanlar
    ab = (RUNPOD.parent / "ab_uret.py").read_text(encoding="utf-8")
    yuk = re.search(r"payload = json\.dumps\(\{(.*?)\}\)", ab, re.S).group(1)
    assert set(re.findall(r'"(\w+)":', yuk)) <= alanlar
