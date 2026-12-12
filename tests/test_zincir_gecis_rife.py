"""Zincirde klip sınırı da RIFE ile ara karelenir (workers._klip_yaz onceki_kare).

Eskiden her klip ayrı ara kareleniyordu: klip k'nın son çıkış karesi kaynak kare 80, klip k+1'in ilk
çıkış karesi kaynak kare 81. 60 fps'te normal adım 16/60 = 0.267 kaynak kare iken sınırda 1.0 kare
(3.75 kat hız sıçraması: her geçişte takılma) ve her geçişte ~0.046 sn kayıp.
"""
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("torch")
pytest.importorskip("PIL")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


@pytest.fixture
def w(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("workers", "state", "config"):
        sys.modules.pop(m, None)
    import workers
    monkeypatch.setattr(workers.config, "OUTPUT_DIR", str(tmp_path))
    return workers


def _eski_plan(n, dst, src=16):
    """Değişiklikten önceki _clip_to_60fps döngüsünün çıkış sırası (birebir)."""
    total_out = math.ceil((n - 1) * dst / src) + 1
    plan, j = [], 0
    for i in range(n - 1):
        while j < total_out:
            p = j * src / dst
            if p >= i + 1:
                break
            t = p - i
            plan.append((i, 0.0) if t < 1e-6 else (i, t))
            j += 1
    while j < total_out:
        plan.append((n - 1, 0.0))
        j += 1
    return plan


@pytest.mark.parametrize("n,dst", [(81, 60), (81, 24), (80, 60), (17, 60), (5, 24)])
def test_plan_eski_donguyle_ayni(w, n, dst):
    yeni = w._rife_plani(n, dst)
    eski = _eski_plan(n, dst)
    assert [i for i, _ in yeni] == [i for i, _ in eski]
    assert np.allclose([t for _, t in yeni], [t for _, t in eski])
    assert w._rife_plani(n, dst, ilk_atla=True) == yeni[1:]


def _konumlar(plan, kaydir):
    return [kaydir + i + t for i, t in plan]


@pytest.mark.parametrize("dst", [60, 24])
def test_sinirda_hiz_sicramasi_yok(w, dst):
    adim = 16 / dst
    a = _konumlar(w._rife_plani(81, dst), 0)                     # klip 0: kaynak 0..80
    # zincir: klip 1'in ilk karesi atıldı, kalan 80 kare global 81..160
    eski = a + _konumlar(w._rife_plani(80, dst), 81)
    yeni = a + _konumlar(w._rife_plani(81, dst, ilk_atla=True), 80)  # önceki son kare (80) eklendi
    eski_fark, yeni_fark = np.diff(eski), np.diff(yeni)
    assert eski_fark.max() == pytest.approx(1.0)          # eski: sınırda tam kaynak kare atlama
    assert np.allclose(yeni_fark, adim)                   # yeni: sınır dahil sabit adım
    assert yeni[-1] == pytest.approx(160)


def test_klip_yaz_onceki_kareyi_ekler_ve_ilkini_atlar(w, monkeypatch):
    cagri = {}

    def sahte(kareler, yol, gen, yuk, dst_fps=60, ilk_atla=False):
        cagri.update(n=len(kareler), ilk=kareler[0], ilk_atla=ilk_atla)
        Path(yol).write_bytes(b"x")
        return True

    monkeypatch.setattr(w, "_clip_to_60fps", sahte)
    onceki = np.full((4, 4, 3), 7, np.uint8)
    yollar = []
    w._klip_yaz([np.zeros((4, 4, 3), np.uint8)] * 5, 1, 2, "ts", "u", 4, 4, 60, yollar, [], onceki_kare=onceki)
    assert cagri["n"] == 6 and cagri["ilk_atla"] and cagri["ilk"] is onceki
    w._klip_yaz([np.zeros((4, 4, 3), np.uint8)] * 5, 0, 2, "ts", "u", 4, 4, 60, yollar, [])
    assert cagri["n"] == 5 and not cagri["ilk_atla"]


def test_zincir_uretimi_onceki_son_kareyi_gecirir(w, monkeypatch):
    klipler = [[np.full((4, 4, 3), v, np.uint8) for v in (k * 10, k * 10 + 1, k * 10 + 2)] for k in range(3)]
    monkeypatch.setattr(w, "_zincir_klipleri", lambda *a, **k: klipler)
    gelen = []
    monkeypatch.setattr(w, "_klip_yaz", lambda fr, k, *a, onceki_kare=None: gelen.append(onceki_kare))
    monkeypatch.setattr(w.state, "PIPE", object(), raising=False)
    monkeypatch.setattr(w.state, "PIPE_IS_I2V", True, raising=False)
    monkeypatch.setattr(w.state, "USING_LORA", False, raising=False)
    monkeypatch.setattr(w.model_loader, "_i2v_size", lambda im: (4, 4))
    import base64
    import io
    from PIL import Image
    buf = io.BytesIO()
    Image.fromarray(np.zeros((4, 4, 3), np.uint8)).save(buf, format="PNG")
    w._generate_clips_worker("p", "n", 4, 4, 5, 3, 4, 1.0, 1, "ts", "u",
                             reference_image_b64=base64.b64encode(buf.getvalue()).decode(), zincir=True)
    assert gelen[0] is None
    assert gelen[1] is klipler[0][-1] and gelen[2] is klipler[1][-1]


def test_subprocess_rife_ilk_kareyi_atlar(w, monkeypatch, tmp_path):
    cagri = []

    def calistir(cmd, **k):
        cagri.append(cmd)
        Path(cmd[cmd.index("--out") + 1]).write_bytes(b"x")
        return subprocess.CompletedProcess(cmd, 0, b"", b"")

    monkeypatch.setattr(w.subprocess, "run", calistir)
    monkeypatch.setattr(w.config, "RIFE_SCRIPT", __file__)
    assert w._rife_to_60("raw.mp4", "x", str(tmp_path / "o.mp4"), dst_fps=60, ilk_atla=True)
    assert cagri[0][cagri[0].index("--vf") + 1] == w._ILK_KARE_AT
    w._rife_to_60("raw.mp4", "x", str(tmp_path / "o.mp4"), dst_fps=60)
    assert "--vf" not in cagri[1]


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_kare_tekrari_yedegi_ilk_kareyi_atlar(w, tmp_path):
    raw = tmp_path / "raw.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=64x48:r=16",
                    "-frames:v", "17", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(raw)], check=True)

    def kare(yol):
        r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                            "stream=nb_read_frames", "-of", "default=nw=1:nk=1", str(yol)],
                           capture_output=True, text=True, check=True)
        return int(r.stdout)

    w._fps_kopyala(str(raw), str(tmp_path / "a.mp4"), 60)
    w._fps_kopyala(str(raw), str(tmp_path / "b.mp4"), 60, ilk_atla=True)
    assert kare(tmp_path / "b.mp4") == kare(tmp_path / "a.mp4") - 1
