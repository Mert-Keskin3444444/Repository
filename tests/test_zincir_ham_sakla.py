"""ZINCIR_HAM_SAKLA=1: ham 16 fps klip (in-process RIFE başarılı olsa da) kalıcı çıktı olarak yazılır.

B4/H4 bulgusu: workers._klip_yaz başarı yolunda (_clip_to_60fps True) path_raw hiç üretilmiyordu,
yalnız RIFE'ın düştüğü yedek yolda üretiliyordu ("silme" yetmez, hiç yazılmıyordu). Varsayılan
kapalı: çağrılmazsa davranış/çıktı bit-bit aynı kalır. Yazma hatası işi düşürmez. GPU'suz."""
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
    return workers


def _yaz(w, job=None, clip_idx=0):
    yollar = []
    w._klip_yaz([np.zeros((4, 4, 3), np.uint8)] * 5, clip_idx, 1, "ts", "u", 4, 4, 60, yollar, [], job=job)
    return yollar


def test_varsayilan_kapali_ham_yazilmaz(w, monkeypatch):
    cagrilar = []
    monkeypatch.setattr(w, "_clip_to_60fps", lambda *a, **k: cagrilar.append("60fps") or True)
    monkeypatch.setattr(w, "_frames_to_mp4_pipe", lambda *a, **k: cagrilar.append("ham"))
    monkeypatch.delenv("ZINCIR_HAM_SAKLA", raising=False)
    _yaz(w)
    assert cagrilar == ["60fps"]  # ham kopya için hiç çağrı yok: bit-identical davranış


def test_acikken_basari_yolunda_bile_ham_dosya_yazilir(w, monkeypatch, tmp_path):
    monkeypatch.setenv("ZINCIR_HAM_SAKLA", "1")
    monkeypatch.setattr(w, "_clip_to_60fps", lambda *a, **k: True)  # in-process RIFE BAŞARILI
    _yaz(w)
    ham = list(tmp_path.glob("*_ham16fps.mp4"))
    assert len(ham) == 1 and ham[0].read_bytes()  # başarı yolunda bile üretildi


def test_ham_yazma_60fps_cagrisindan_once_olur(w, monkeypatch):
    sira = []
    monkeypatch.setenv("ZINCIR_HAM_SAKLA", "1")
    monkeypatch.setattr(w, "_frames_to_mp4_pipe", lambda *a, **k: sira.append("ham"))
    monkeypatch.setattr(w, "_clip_to_60fps", lambda *a, **k: sira.append("60fps") or True)
    _yaz(w)
    assert sira == ["ham", "60fps"]


def test_kapaliyken_frames_to_mp4_pipe_hic_cagrilmaz_basari_disi_yolda_da(w, monkeypatch):
    """Kapalıyken eski davranış (yalnız RIFE düşerse path_raw yazılır) değişmemeli."""
    cagrilar = []
    monkeypatch.delenv("ZINCIR_HAM_SAKLA", raising=False)
    monkeypatch.setattr(w, "_clip_to_60fps", lambda *a, **k: False)
    monkeypatch.setattr(w, "_frames_to_mp4_pipe", lambda fr, yol, *a: cagrilar.append(yol) or Path(yol).write_bytes(b"r"))
    monkeypatch.setattr(w, "_rife_to_60", lambda *a, **k: True)
    _yaz(w)
    assert len(cagrilar) == 1 and cagrilar[0].endswith("_raw16.mp4")  # yalnız yedek yolun kendi dosyası


def test_yazma_hatasi_isi_dusurmez_ve_uyari_birakir(w, monkeypatch):
    monkeypatch.setenv("ZINCIR_HAM_SAKLA", "1")
    monkeypatch.setattr(w, "_clip_to_60fps", lambda *a, **k: True)

    def patlar(*a, **k):
        raise RuntimeError("disk dolu")
    monkeypatch.setattr(w, "_frames_to_mp4_pipe", patlar)
    job = {"warning": "önceki"}
    yollar = _yaz(w, job)
    assert len(yollar) == 1  # klip yine üretildi, iş düşmedi
    assert "önceki" in job["warning"] and "ham kare yazılamadı" in job["warning"]


def test_kapali_bayrak_varyantlari():
    import os
    import sys as _sys
    _sys.path.insert(0, str(RUNPOD.parent))
    _sys.path.insert(0, str(RUNPOD))
    for m in ("workers", "state", "config"):
        _sys.modules.pop(m, None)
    import workers
    for v in ("0", "", "hayir", "false"):
        os.environ["ZINCIR_HAM_SAKLA"] = v
        assert workers._zincir_ham_sakla() is False
    for v in ("1", "true", "acik", "açık", "True"):
        os.environ["ZINCIR_HAM_SAKLA"] = v
        assert workers._zincir_ham_sakla() is True
    del os.environ["ZINCIR_HAM_SAKLA"]
