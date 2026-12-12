"""'|' ile ayrılmış sahneler ayrı klip olur.

Hata (Faz A, bug 2): "Sahne 1 manzara | Sahne 2 yakın çekim" tek prompt olarak, çizgi ve
"Sahne N" etiketleriyle birlikte her klibe aynen gidiyordu.
"""
import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNPOD = ROOT / "video" / "runpod"
sys.path.insert(0, str(ROOT))

from mert_engine.prompt.parser import ayracli_sahneler, parse, sahneleri_ayir  # noqa: E402

IKI = "Sahne 1 manzara: karlı dağlar, gün doğumu | Sahne 2 yakın çekim: bir kartal süzülüyor"


def test_iki_sahne_ayrilir_etiketler_atilir():
    p = parse(IKI)
    assert [(b, s) for b, s, _ in p.scenes] == [(0.0, 1.0), (1.0, 2.0)]
    assert "karlı dağlar" in p.scenes[0][2] and "kartal" not in p.scenes[0][2]
    assert "kartal" in p.scenes[1][2] and "dağlar" not in p.scenes[1][2]
    for _, _, t in p.scenes:
        assert "|" not in t and not t.lower().startswith("sahne")
    assert "|" not in p.visual_prompt


def test_sahnedeki_konusma_gorselden_cikar_speech_olur():
    p = parse('Sahne 1: sahilde yürüyen kadın | Sahne 2: kadın "Merhaba" diyor | Sahne 3: deniz')
    assert len(p.scenes) == 3
    assert p.speech_text == "Merhaba"
    assert "Merhaba" not in p.scenes[1][2] and "diyor" not in p.scenes[1][2]


@pytest.mark.parametrize("metin", ["bir kedi kanepede uyuyor", "a | b", "kedi |", "| köpek"])
def test_tek_sahne_ya_da_anlamsiz_parca_bolunmez(metin):
    assert parse(metin).scenes == []
    assert ayracli_sahneler(metin) == []


def test_zamanli_sahneler_oncelikli():
    metin = "0-3 sn: bulut | sis\n3-6 sn: şimşek"
    assert [(b, s) for b, s, _ in sahneleri_ayir(metin)] == [(0.0, 3.0), (3.0, 6.0)]


def test_bolumlu_prompttaki_ayracli_sahne_akisi():
    p = parse("SAHNE AKIŞI: orman | şelale\nKAMERA: yavaş dolly")
    assert [t for _, _, t in p.scenes] == ["orman", "şelale"]


@pytest.fixture
def sm(monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("torch")
    monkeypatch.syspath_prepend(str(RUNPOD))
    monkeypatch.syspath_prepend(str(ROOT))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui"):
        sys.modules.pop(m, None)
    return importlib.import_module("server_main")


def test_10_sn_iki_sahne_iki_klip_her_klip_kendi_sahnesi(sm):
    if not sm._PROMPT_PARSER_OK:
        pytest.skip("mert_engine yok")
    req = sm.GenerateRequest(prompt=IKI, duration=10, enhance=False)
    sm._validate_generate_request(req)
    assert len(req.scenes) == 2
    spc = sm.config.MAX_FRAMES / sm.config.SRC_FPS
    n_clips = -(-10 // spc)
    m = sm._klip_promptlari(req, req.prompt, int(n_clips), spc, False, "test")
    assert len(m) == 2
    assert "dağlar" in m[0] and "kartal" not in m[0]
    assert "kartal" in m[1] and "dağlar" not in m[1]
