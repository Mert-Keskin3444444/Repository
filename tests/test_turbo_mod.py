"""Üretim modları: turbo (LightX2V + TURBO_ADIM adım, CFG 1, SageAttention) ve sinema (20 adım, CFG 5,
turbo LoRA iptal, First Block Cache). UI ve API modu seçebilir; eski `sinema` alanı geriye uyumlu."""
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("PIL")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main, "_PROMPT_PARSER_OK", False)
    monkeypatch.setattr(server_main.state, "USING_LORA", True)
    return server_main


def _dogrula(sm, **kw):
    r = sm.GenerateRequest(prompt="iki dansçı stüdyoda dans ediyor", **kw)
    sm._validate_generate_request(r)
    return r


def test_varsayilan_turbo_4_adim_cfg1(sm):
    assert sm.TURBO_ADIM == 4  # Mert kararı: turbo 4 adım + CFG 1, yavaşlatılmaz
    r = _dogrula(sm)
    assert (r.mod, r.sinema, r.steps, r.guidance) == ("turbo", False, sm.TURBO_ADIM, 1.0)


def test_mod_sinema_20_adim(sm):
    r = _dogrula(sm, mod="sinema")
    assert (r.mod, r.sinema, r.steps, r.guidance, r.resolution) == ("sinema", True, 20, 5.0, "4k")


def test_eski_sinema_alani_geriye_uyumlu(sm):
    r = _dogrula(sm, sinema=True, resolution="1080p")
    assert (r.mod, r.sinema, r.steps, r.resolution) == ("sinema", True, 20, "1080p")


def test_turbo_istemci_adimi_korunur(sm):
    r = _dogrula(sm, mod="turbo", steps=8)
    assert (r.steps, r.guidance) == (8, 1.0)


@pytest.mark.parametrize("kw", [{"mod": "hizli"}, {"mod": "turbo", "sinema": True}])
def test_gecersiz_mod_400(sm, kw):
    with pytest.raises(sm.HTTPException) as e:
        _dogrula(sm, **kw)
    assert e.value.status_code == 400


def test_lorasiz_turbo_tam_kaliteye_duser(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "USING_LORA", False)
    r = _dogrula(sm, mod="turbo")
    assert r.steps == 50 and r.guidance == 5.0


@pytest.fixture
def hz(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    sys.modules.pop("hizlandir", None)
    import hizlandir
    return hizlandir


def test_onbellek_esigi_sinema_varsayilani_ve_env(hz, monkeypatch):
    monkeypatch.delenv("HIZ_ONBELLEK", raising=False)
    assert hz.onbellek_esigi() is None                      # LoRA'sız / turbo: kapalı
    assert hz.onbellek_esigi(hz.SINEMA_ONBELLEK_ESIGI) == hz.SINEMA_ONBELLEK_ESIGI
    monkeypatch.setenv("HIZ_ONBELLEK", "0")
    assert hz.onbellek_esigi(hz.SINEMA_ONBELLEK_ESIGI) is None  # pod'da kapatma anahtarı
    monkeypatch.setenv("HIZ_ONBELLEK", "0.08")
    assert hz.onbellek_esigi(hz.SINEMA_ONBELLEK_ESIGI) == 0.08
    assert hz.onbellek_esigi() == 0.08


class _T:
    def __init__(self):
        self.acildi = []

    def enable_cache(self, cfg):
        self.acildi.append(cfg)


class _Pipe:
    def __init__(self):
        self.transformer = _T()


def test_turbo_4_adimda_onbellek_acilmaz_sinemada_acilir(hz):
    pytest.importorskip("diffusers.hooks")
    p = _Pipe()
    assert hz.adim_onbellegi_ac(p, 4, esik=hz.SINEMA_ONBELLEK_ESIGI) == []
    assert hz.adim_onbellegi_ac(p, 20, esik=hz.SINEMA_ONBELLEK_ESIGI) == [p.transformer]
    assert p.transformer.acildi[0].threshold == hz.SINEMA_ONBELLEK_ESIGI


def test_workers_sinemada_onbellek_esigini_verir():
    s = (RUNPOD / "workers.py").read_text(encoding="utf-8")
    assert re.search(r"adim_onbellegi_ac\(\s*state\.PIPE, steps,\s*esik=hizlandir\.onbellek_esigi\("
                     r"hizlandir\.SINEMA_ONBELLEK_ESIGI if turbo_kapali else None\)\)", s)


def test_shorts_turbo_adimini_kullanir():
    s = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    assert "(TURBO_ADIM if state.USING_LORA else config.LORASIZ_ADIM)" in s


def test_ui_mod_secici_ve_istek_alani(sm):
    html = (RUNPOD / "ui.py").read_text(encoding="utf-8")
    degerler = re.findall(r'<input type="radio" name="mod" value="(\w+)"', html)
    assert tuple(degerler) == sm.URETIM_MODLARI
    assert "input[name=\"mod\"]:checked" in html
    assert re.search(r"const body=\{[^}]*\bmod\b", html)
