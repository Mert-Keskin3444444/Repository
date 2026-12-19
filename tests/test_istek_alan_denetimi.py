"""İstek gövdesinde bilinmeyen alan sessizce yok sayılmaz (pod testi 12 Ara: ses_turu ile ses gelmedi). GPU'suz."""
import asyncio
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("fastapi")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main.config, "OUTPUT_DIR", str(tmp_path / "out"))
    monkeypatch.setattr(server_main.state, "PIPE", object())
    monkeypatch.setattr(server_main.state, "_GPU_LOCK", asyncio.Lock(), raising=False)
    return server_main


def _istemci(sm):
    from fastapi.testclient import TestClient
    return TestClient(sm.app)


@pytest.mark.parametrize("yol", ["/jobs/generate", "/generate"])
def test_bilinmeyen_alan_422_ve_ipucu(sm, yol):
    r = _istemci(sm).post(yol, json={"prompt": "bir adam konuşuyor", "ses_turu": "tts_erkek"})
    assert r.status_code == 422
    j = r.json()
    assert any(h["type"] == "extra_forbidden" and h["loc"][-1] == "ses_turu" for h in j["detail"])
    assert "ses_turu" in j["ipucu"] and "speech" in j["ipucu"]


def test_pod_testindeki_istek_iki_alani_da_adlandirir(sm):
    """Pod testi gövdesi (num_frames + ses_turu): ikisi de raporlanır, ipucu süre alanını da gösterir."""
    r = _istemci(sm).post("/jobs/generate", json={"prompt": "x", "num_frames": 81, "ses_turu": "tts_erkek"})
    assert r.status_code == 422
    assert {h["loc"][-1] for h in r.json()["detail"] if h["type"] == "extra_forbidden"} == {"num_frames", "ses_turu"}
    assert "duration" in r.json()["ipucu"]


def test_ab_uret_yalniz_gecerli_alan_gonderir(sm):
    ab = (RUNPOD.parent / "ab_uret.py").read_text(encoding="utf-8")
    yuk = re.search(r"payload = json\.dumps\(\{(.*?)\}\)", ab, re.S).group(1)
    assert set(re.findall(r'"(\w+)":', yuk)) <= set(sm.GenerateRequest.model_fields)


def test_shorts_bilinmeyen_alan_422(sm):
    r = _istemci(sm).post("/shorts", json={"prompt": "kedi", "ses_turu": "tts_erkek"})
    assert r.status_code == 422 and "ses_turu" in r.json()["ipucu"]


def test_diger_dogrulama_hatalari_ipucusuz_aynen(sm):
    """Eksik zorunlu alan gibi diğer 422'ler değişmez (ipucu yok)."""
    r = _istemci(sm).post("/jobs/generate", json={"resolution": "480p"})
    assert r.status_code == 422 and "ipucu" not in r.json()
    assert r.json()["detail"][0]["type"] == "missing"


def test_arayuzun_gonderdigi_alanlarin_hepsi_taninir(sm):
    """ui.py'nin /jobs/generate gövdesindeki her alan GenerateRequest'te var (UI 422 almamalı)."""
    ui = (RUNPOD / "ui.py").read_text(encoding="utf-8")
    govde = ui[ui.index("const body={"):ui.index("const resp=await fetch('/jobs/generate'")]
    anahtarlar = set(re.findall(r"\b([a-z_]+)\s*:", govde)) | set(re.findall(r"\{([a-z_]+),", govde)) \
        | set(re.findall(r",\s*([a-z_]+)(?=[,}])", govde)) | set(re.findall(r"body\.([a-z_]+)\s*=", govde))
    anahtarlar -= {"Math"}
    alanlar = set(sm.GenerateRequest.model_fields)
    assert {"prompt", "resolution", "mod", "voice", "dikey"} <= anahtarlar
    assert anahtarlar <= alanlar, anahtarlar - alanlar


def test_dogru_alanla_konusma_metni_islenir(sm):
    """speech ile gönderilen metin kabul edilir ve TTS ön sesi tetiklenecek şekilde req'e taşınır."""
    req = sm.GenerateRequest(prompt="bir adam kameraya bakıyor", speech="Merhaba, hoş geldiniz", voice="erkek")
    assert req.speech == "Merhaba, hoş geldiniz" and sm._ses_bekleniyor(req)


def test_ses_tinisi_chip_grid_tum_profilleri_kapsar(sm):
    """KK #305 onay notu (17 Ara): #315'in eklediği enerjik_erkek/enerjik_kadin profilleri
    chip listesinde eksik kalmıştı — eksiklik hata değil ama drift riski. Artık ui.py'nin
    ses-tini-grid'i ses_profilleri.PROFILLER'daki her anahtarı içerdiği test edilir."""
    import ses_profilleri
    ui = (RUNPOD / "ui.py").read_text(encoding="utf-8")
    izgara = ui[ui.index('id="ses-tini-grid"'):ui.index("</div>\n    </div>", ui.index('id="ses-tini-grid"'))]
    chip_degerleri = set(re.findall(r'voice-chip[^"]*"\s+data-val="(\w+)"', izgara))
    assert set(ses_profilleri.PROFILLER) <= chip_degerleri
