"""qc_kapisi görsel QC (2. katman): titreme, bulanıklık, prompt uyumu ve yeniden üretim kararı.
Sentetik ffmpeg klipleriyle gerçek filtreler üzerinden test edilir."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "video" / "runpod"))
import qc_kapisi as q  # noqa: E402

ffmpeg_yok = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
                                reason="ffmpeg/ffprobe yok")
THR = dict(q.DEFAULT_THRESHOLDS)


def _klip(yol, vf=None):
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=16:d=3"]
    if vf:
        cmd += ["-vf", vf]
    subprocess.run(cmd + ["-pix_fmt", "yuv420p", str(yol)], check=True)
    return str(yol)


@pytest.fixture(scope="module")
def klipler(tmp_path_factory):
    d = tmp_path_factory.mktemp("qcv")
    return {
        "duz": _klip(d / "duz.mp4"),
        "titrek": _klip(d / "titrek.mp4", "eq=brightness='0.25*mod(n,2)':eval=frame"),
        "kararma": _klip(d / "kararma.mp4", "fade=t=out:st=0:d=3"),
        "bulanik": _klip(d / "bulanik.mp4", "gblur=sigma=8"),
    }


@ffmpeg_yok
def test_titreme_yakalanir_duz_gecer(klipler):
    assert q.check_flicker(klipler["duz"], THR)["pass"]
    r = q.check_flicker(klipler["titrek"], THR)
    assert not r["pass"] and r["flicker_pct"] > 50 and "flicker" in r["error"]


@ffmpeg_yok
def test_yavas_kararma_titreme_sayilmaz(klipler):
    assert q.check_flicker(klipler["kararma"], THR)["pass"]


@ffmpeg_yok
def test_bulaniklik(klipler):
    duz = q.check_sharpness(klipler["duz"], THR)
    if duz.get("skipped"):
        pytest.skip("ffmpeg blurdetect yok")
    assert duz["pass"]
    assert not q.check_sharpness(klipler["bulanik"], THR)["pass"]


@ffmpeg_yok
def test_uyum_skorlayicisiz_atlanir_skorlayici_ile_karar_verir(klipler):
    assert q.check_alignment(klipler["duz"], "a cat", THR)["skipped"]
    gorulen = []

    def skor(kareler, prompt):
        gorulen.append((len(kareler), prompt))
        return 0.05
    r = q.check_alignment(klipler["duz"], "a cat", THR, scorer=skor)
    assert not r["pass"] and gorulen == [(4, "a cat")]
    assert q.check_alignment(klipler["duz"], "a cat", THR, scorer=lambda k, p: 0.3)["pass"]


@ffmpeg_yok
def test_skorlayici_hatasi_kapiyi_dusurmez(klipler):
    def bozuk(k, p):
        raise RuntimeError("cuda oom")
    r = q.check_alignment(klipler["duz"], "x", THR, scorer=bozuk)
    assert r["pass"] and r["skipped"]


@ffmpeg_yok
def test_run_vision_qc_ve_reroll(klipler):
    iyi = q.run_vision_qc(klipler["duz"])
    assert iyi["pass"] and not iyi["reroll"] and set(iyi["checks"]) == {"flicker", "sharpness", "alignment"}
    kotu = q.run_vision_qc(klipler["titrek"])
    assert not kotu["pass"] and kotu["reroll"]
    assert q.reroll_karari(kotu, deneme=1, max_deneme=2)
    assert not q.reroll_karari(kotu, deneme=2, max_deneme=2)
    assert not q.reroll_karari(iyi, deneme=1)


def test_olmayan_dosya_reroll(tmp_path):
    r = q.run_vision_qc(str(tmp_path / "yok.mp4"))
    assert not r["pass"] and r["reroll"] and r["errors"] == ["file_not_found"]


def test_run_qc_degismedi():
    """1. katman sözleşmesi korunur: run_qc görsel kontrolleri çalıştırmaz."""
    import inspect
    kaynak = inspect.getsource(q.run_qc)
    assert "check_flicker" not in kaynak and "check_alignment" not in kaynak
