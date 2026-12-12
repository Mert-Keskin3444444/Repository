"""Süre -> kare hesabı (pod testi 12 Ara "1 saniye" bulgusu). GPU'suz.

Pod testindeki ~1 sn video kodda bir latent hesap hatasından değil istekten çıktı: gövdede num_frames=81
vardı (böyle bir alan yok, artık 422) ve duration yoktu -> duration=0 -> tek klip frames=17 (~1 sn); varsayılan artık 5 sn.
duration=10 verilince 2 klip x 81 kare üretilir ve birleştirme 10 sn'ye (60 fps'te 600 kare) kesilir.
"""
import asyncio
import math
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
    monkeypatch.setattr(server_main, "_PROMPT_PARSER_OK", False)
    return server_main


def _yakala(sm, monkeypatch, govde):
    gelen = {}

    async def uret(final_prompt, negative, w, h, clip_frames, n_clips, *a):
        gelen.update(clip_frames=clip_frames, n_clips=n_clips, actual_dur=a[-2])
        raise RuntimeError("yakalandı")

    monkeypatch.setattr(sm, "_uret_birlestir_vision", uret)
    from fastapi.testclient import TestClient
    c = TestClient(sm.app)
    r = c.post("/generate", json=govde)
    assert r.status_code == 500 and "yakalandı" in r.text
    return gelen


@pytest.mark.parametrize("sure", [5, 10, 20])
def test_duration_klip_ve_kare_sayisi(sm, monkeypatch, sure):
    g = _yakala(sm, monkeypatch, {"prompt": "karlı orman", "duration": sure, "resolution": "4k", "sfx_events": []})
    spc = (sm.config.MAX_FRAMES - 1) / 16  # klip başına saniye (81 kare @16 fps = 5 sn)
    assert g["clip_frames"] == sm.config.MAX_FRAMES == 81
    assert g["n_clips"] == math.ceil(sure / spc)
    assert g["n_clips"] * spc >= sure            # üretilen içerik istenen süreyi karşılar
    assert g["actual_dur"] == sure               # birleştirme bu süreye kesilir


def test_duration_verilmezse_varsayilan_5_sn(sm, monkeypatch):
    """duration unutulursa artık 5 sn (eskiden 0 -> tek 17 karelik klip, ~1 sn; pod testindeki çıktı)."""
    g = _yakala(sm, monkeypatch, {"prompt": "karlı orman", "sfx_events": []})
    assert (g["n_clips"], g["clip_frames"], g["actual_dur"]) == (1, 81, 5.0)


def test_yalniz_frames_verilirse_kare_modu_korunur(sm, monkeypatch):
    g = _yakala(sm, monkeypatch, {"prompt": "karlı orman", "frames": 33, "sfx_events": []})
    assert (g["n_clips"], g["clip_frames"], g["actual_dur"]) == (1, 33, 0.0)


def test_duration_sifir_acikca_kare_modu(sm, monkeypatch):
    g = _yakala(sm, monkeypatch, {"prompt": "karlı orman", "duration": 0, "sfx_events": []})
    assert (g["n_clips"], g["clip_frames"]) == (1, 17)


def test_birlestirme_10sn_60fps_600_kare(sm, monkeypatch, tmp_path):
    """Birleştirme süreyi kare sayısıyla keser: 10 sn @ 60 fps -> -frames:v 600."""
    w = sm.workers
    komutlar = []

    class _R:
        returncode = 0
        stderr = b""
        stdout = b""

    def kos(cmd, *a, **k):
        komutlar.append(list(cmd))
        if cmd and cmd[-1].endswith(".mp4"):
            Path(cmd[-1]).write_bytes(b"x")
        return _R()

    monkeypatch.setattr(w.subprocess, "run", kos)
    monkeypatch.setattr(w, "_video_fps", lambda yol: 60.0)  # RIFE sonrası klipler 60 fps
    Path(sm.config.OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    klipler = []
    for i in range(2):
        p = tmp_path / f"k{i}.mp4"
        p.write_bytes(b"x")
        klipler.append(str(p))
    w._concat_and_postprocess_worker(klipler, [], str(tmp_path / "son.mp4"), 10.0, "ts", "u", "4k")
    birlestir = next(c for c in komutlar if "concat" in c)
    assert birlestir[birlestir.index("-frames:v") + 1] == "600"
