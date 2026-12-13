"""H4 bulgu 5: /shorts 16 -> 60 fps'i ana üretimle aynı RIFE ile yapar (minterpolate yalnız son çare),
kodlama GPU kilidi içinde çalışır ve kilit her istekten sonra serbest kalır (kilitlenme yok). GPU'suz."""
import asyncio
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("torch")
pytest.importorskip("fastapi")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def w(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("workers", "state", "config"):
        sys.modules.pop(m, None)
    import workers
    rife = tmp_path / "rife_interp.py"
    rife.write_text("")
    monkeypatch.setattr(workers.config, "RIFE_SCRIPT", str(rife))
    monkeypatch.setattr(workers, "_frames_to_mp4_pipe", lambda fr, yol, *a: Path(yol).write_bytes(b"r"))
    return workers


KARELER = [np.zeros((8, 4, 3), np.uint8)] * 5  # (H=8, W=4): dikey


def test_in_process_rife_ilk_tercih(w, monkeypatch, tmp_path):
    gelen = {}
    monkeypatch.setattr(w, "_clip_to_60fps", lambda fr, yol, gen, yuk, dst_fps: gelen.update(
        wh=(gen, yuk), fps=dst_fps) or True)
    monkeypatch.setattr(w, "_shorts_minterpolate", lambda *a: pytest.fail("minterpolate çağrılmamalı"))
    assert w._shorts_encode_worker(KARELER, str(tmp_path / "s.mp4")) is None
    assert gelen == {"wh": (4, 8), "fps": 60}


def test_subprocess_rife_yedegi(w, monkeypatch, tmp_path):
    monkeypatch.setattr(w, "_clip_to_60fps", lambda *a, **k: False)
    cagri = []
    monkeypatch.setattr(w, "_rife_to_60", lambda raw, _, out, dst_fps: cagri.append(dst_fps) or True)
    monkeypatch.setattr(w, "_shorts_minterpolate", lambda *a: pytest.fail("minterpolate çağrılmamalı"))
    out = tmp_path / "s.mp4"
    assert w._shorts_encode_worker(KARELER, str(out)) is None
    assert cagri == [60]
    assert not (tmp_path / "s_raw16.mp4").exists()  # ara dosya silindi


def test_iki_rife_de_duserse_bir_yeniden_deneme_sonra_minterpolate_uyarili(w, monkeypatch, tmp_path):
    monkeypatch.setattr(w, "_clip_to_60fps", lambda *a, **k: False)
    cagri = []
    monkeypatch.setattr(w, "_rife_to_60", lambda *a, **k: cagri.append(1) or False)
    mint = []
    monkeypatch.setattr(w, "_shorts_minterpolate", lambda fr, yol: mint.append(yol))
    uyari = w._shorts_encode_worker(KARELER, str(tmp_path / "s.mp4"))
    assert uyari == w.SHORTS_YEDEK_UYARISI
    assert len(cagri) == 2 and len(mint) == 1


def test_kare_yoksa_acik_hata(w):
    with pytest.raises(RuntimeError):
        w._shorts_encode_worker([], "/tmp/x.mp4")


@pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg yok")
def test_minterpolate_son_care_gercek_60fps(w, tmp_path):
    out = tmp_path / "m.mp4"
    kareler = [np.full((64, 64, 3), i * 20, np.uint8) for i in range(5)]
    w._shorts_minterpolate(kareler, str(out))
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate", "-of", "csv=p=0", str(out)], capture_output=True, text=True)
    assert r.stdout.strip() == "60/1"


@pytest.fixture
def sm(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main.config, "OUTPUT_DIR", str(tmp_path / "out"))
    monkeypatch.setattr(server_main.state, "PIPE", object())
    monkeypatch.setattr(server_main.state, "USING_LORA", True)
    monkeypatch.setattr(server_main.state, "_GPU_LOCK", asyncio.Lock(), raising=False)
    monkeypatch.setattr(server_main.workers, "_shorts_inference_worker", lambda *a: KARELER)
    return server_main


def test_shorts_kodlama_gpu_kilidi_icinde_ve_kilit_birakilir(sm, monkeypatch):
    kilit_durumu = []

    def encode(frames, path):
        kilit_durumu.append(sm.state._GPU_LOCK.locked())
        Path(path).write_bytes(b"\x00" * 32)
        return sm.workers.SHORTS_YEDEK_UYARISI

    monkeypatch.setattr(sm.workers, "_shorts_encode_worker", encode)
    from fastapi.testclient import TestClient
    c = TestClient(sm.app)
    for _ in range(2):  # kilit yeniden girişli değil: ikinci istek de takılmadan bitmeli
        r = c.post("/shorts", json={"prompt": "a cat", "mod": "turbo"})
        assert r.status_code == 200, r.text
        assert r.json()["warning"] == sm.workers.SHORTS_YEDEK_UYARISI
    assert kilit_durumu == [True, True]
    assert not sm.state._GPU_LOCK.locked()


def test_kodlama_hatasinda_kilit_birakilir(sm, monkeypatch):
    def encode(frames, path):
        raise RuntimeError("Shorts ffmpeg hatasi: test")

    monkeypatch.setattr(sm.workers, "_shorts_encode_worker", encode)
    from fastapi.testclient import TestClient
    r = TestClient(sm.app).post("/shorts", json={"prompt": "a cat", "mod": "turbo"})
    assert r.status_code == 500
    assert not sm.state._GPU_LOCK.locked()
    assert sm.state._pending_gpu_requests == 0


def test_shorts_ic_cagrisi_yok():
    """generate_shorts yalnız HTTP uç noktası: kilidi tutan bir işten çağrılırsa (asyncio.Lock yeniden
    girişli değil) kilitlenirdi. Kaynakta başka çağrı yeri olmadığını denetler."""
    kaynak = "".join(p.read_text(encoding="utf-8") for p in RUNPOD.glob("*.py"))
    assert kaynak.count("generate_shorts(") == 1  # yalnız tanım
