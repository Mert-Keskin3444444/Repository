"""H4 bulgu 2: RIFE (in-process + subprocess) düşerse kare tekrarı sessiz kalmamalı.

60 fps kuralı kare tekrarıyla sağlanmış sayılmaz ve QC bunu göremez; iş sonucuna rife_yedek + uyarı
yazılır. Subprocess RIFE düşerse bellek boşaltılıp bir kez yeniden denenir. GPU'suz."""
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("torch")
pytest.importorskip("PIL")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def w(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("workers", "state", "config"):
        sys.modules.pop(m, None)
    import workers
    monkeypatch.setattr(workers.config, "OUTPUT_DIR", str(tmp_path))
    rife = tmp_path / "rife_interp.py"
    rife.write_text("")
    monkeypatch.setattr(workers.config, "RIFE_SCRIPT", str(rife))
    monkeypatch.setattr(workers, "_clip_to_60fps", lambda *a, **k: False)  # in-process RIFE yok
    monkeypatch.setattr(workers, "_frames_to_mp4_pipe", lambda fr, yol, *a: Path(yol).write_bytes(b"r"))
    return workers


def _yaz(w, job, clip_idx=0):
    yollar = []
    w._klip_yaz([np.zeros((4, 4, 3), np.uint8)] * 5, clip_idx, 2, "ts", "u", 4, 4, 60, yollar, [], job=job)
    return yollar


def test_rife_dusunce_job_uyarisi_ve_isaret(w, monkeypatch):
    cagri = []
    monkeypatch.setattr(w, "_rife_to_60", lambda *a, **k: cagri.append(1) or False)
    monkeypatch.setattr(w, "_fps_kopyala", lambda gir, cik, *a, **k: Path(cik).write_bytes(b"k"))
    job = {"warning": "önceki uyarı"}
    _yaz(w, job, 0)
    _yaz(w, job, 1)
    assert job["rife_yedek"] == [1, 2]
    assert job["warning"].startswith("önceki uyarı; ")
    assert "kare tekrarıyla 60 fps" in job["warning"] and "klip 2" in job["warning"]
    assert len(cagri) == 4  # klip başına ilk deneme + 1 yeniden deneme


def test_ikinci_denemede_rife_basarirsa_uyari_yok(w, monkeypatch):
    sonuc = iter([False, True])
    monkeypatch.setattr(w, "_rife_to_60", lambda *a, **k: next(sonuc))
    kopya = []
    monkeypatch.setattr(w, "_fps_kopyala", lambda *a, **k: kopya.append(1))
    job = {}
    yollar = _yaz(w, job)
    assert yollar and not kopya
    assert "rife_yedek" not in job and not job.get("warning")


def test_rife_betigi_yoksa_yeniden_deneme_yok_ama_isaret_var(w, monkeypatch, tmp_path):
    monkeypatch.setattr(w.config, "RIFE_SCRIPT", str(tmp_path / "yok.py"))
    cagri = []
    monkeypatch.setattr(w, "_rife_to_60", lambda *a, **k: cagri.append(1) or False)
    monkeypatch.setattr(w, "_fps_kopyala", lambda gir, cik, *a, **k: Path(cik).write_bytes(b"k"))
    job = {}
    _yaz(w, job)
    assert len(cagri) == 1 and job["rife_yedek"] == [1]


def test_job_yoksa_dusmez(w, monkeypatch):
    monkeypatch.setattr(w, "_rife_to_60", lambda *a, **k: False)
    monkeypatch.setattr(w, "_fps_kopyala", lambda gir, cik, *a, **k: Path(cik).write_bytes(b"k"))
    assert _yaz(w, None)


def test_uretim_dongusu_job_u_klip_yaz_a_gecirir(w, monkeypatch):
    gelen = []
    monkeypatch.setattr(w, "_klip_yaz", lambda *a, job=None, **k: gelen.append(job))
    monkeypatch.setattr(w, "_wan_hazirla", lambda: None)
    monkeypatch.setattr(w.hizlandir, "metin_kodla", lambda *a, **k: {})
    monkeypatch.setattr(w.hizlandir, "calistir", lambda *a, **k: [np.zeros((4, 4, 3), np.uint8)] * 5)
    monkeypatch.setattr(w.hizlandir, "adim_onbellegi_ac", lambda *a, **k: [])
    monkeypatch.setattr(w.torch.cuda, "empty_cache", lambda: None)

    class P:
        vae = None
    monkeypatch.setattr(w.state, "PIPE", P(), raising=False)
    monkeypatch.setattr(w.state, "PIPE_IS_I2V", False, raising=False)
    monkeypatch.setattr(w.state, "USING_LORA", False, raising=False)
    monkeypatch.setattr(w.state, "ACTIVE_MODEL", "wan2.1", raising=False)
    job = {}
    w._generate_clips_worker("p", "n", 4, 4, 5, 2, 4, 1.0, 1, "ts", "u", job=job)
    assert gelen == [job, job]
