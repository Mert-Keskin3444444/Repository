"""WAN_FLOW_SHIFT (FAZ C Görev 6d): varsayılan dokunulmaz; 'oto' çözünürlüğe göre, sayı sabit. GPU'suz."""
import sys
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def cfg(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    sys.modules.pop("config", None)
    import config
    monkeypatch.delenv("WAN_FLOW_SHIFT", raising=False)
    return config


def test_varsayilan_dokunulmaz(cfg):
    assert cfg.flow_shift_sec(1280, 720) is None and cfg.flow_shift_sec(832, 480) is None


@pytest.mark.parametrize("w,h,beklenen", [(832, 480, 3.0), (480, 848, 3.0), (1280, 720, 5.0), (720, 1280, 5.0)])
def test_oto_cozunurluge_gore(cfg, monkeypatch, w, h, beklenen):
    monkeypatch.setenv("WAN_FLOW_SHIFT", "oto")
    assert cfg.flow_shift_sec(w, h) == beklenen


def test_sayi_ve_gecersiz(cfg, monkeypatch):
    monkeypatch.setenv("WAN_FLOW_SHIFT", "8")
    assert cfg.flow_shift_sec(832, 480) == 8.0
    for kotu in ("abc", "0", "50"):
        monkeypatch.setenv("WAN_FLOW_SHIFT", kotu)
        assert cfg.flow_shift_sec(832, 480) is None


class _Zam:
    def __init__(self, flow_shift):
        self.config = {"flow_shift": flow_shift}

    @classmethod
    def from_config(cls, config, flow_shift):
        return cls(flow_shift)


class _Pipe:
    def __init__(self):
        self.scheduler = _Zam(3.0)


def test_workers_zamanlayiciyi_yalniz_gerekince_kurar(monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("PIL")
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("workers", "config", "state"):
        sys.modules.pop(m, None)
    import workers
    p = _Pipe()
    ilk = p.scheduler
    monkeypatch.delenv("WAN_FLOW_SHIFT", raising=False)
    assert workers._flow_shift_uygula(p, 1280, 720) is None and p.scheduler is ilk
    monkeypatch.setenv("WAN_FLOW_SHIFT", "oto")
    assert workers._flow_shift_uygula(p, 832, 480) == 3.0 and p.scheduler is ilk   # aynı değer: yeniden kurulmaz
    assert workers._flow_shift_uygula(p, 1280, 720) == 5.0 and p.scheduler.config["flow_shift"] == 5.0
    assert workers._flow_shift_uygula(None, 1280, 720) is None                      # pipe yoksa sessiz


def test_iki_uretim_yolunda_cagrilir():
    s = (RUNPOD / "workers.py").read_text(encoding="utf-8")
    assert s.count("_flow_shift_uygula(state.PIPE, width, height)") == 2
