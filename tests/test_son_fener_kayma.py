"""kayma.py: gorunum kaymasi SIRALAMA araci.

CLIP modeli CI'da yuklenmez; gomucu disaridan verilebilir oldugu icin
cekirdek mantik (kare cikarma, kosinus, siralama, iki sutun) modelsiz test
edilir.  Testin amaci: arac hukum vermiyor, SIRALIYOR -- bilinen kaymis
klip listenin basina cikmali.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

SF = Path(__file__).resolve().parent.parent / "video" / "son_fener"
sys.path.insert(0, str(SF))
import kayma  # noqa: E402

FFMPEG = shutil.which("ffmpeg") is not None
W, H, N, FPS = 160, 288, 32, 16


def _klip(renk_sonu, yol):
    """Ilk karesi turuncu, son karesi verilen renge donen klip."""
    buf = bytearray()
    for i in range(N):
        k = i / (N - 1)
        f = np.zeros((H, W, 3), np.uint8)
        f[:, :, 0] = int(255 * (1 - k) + renk_sonu[0] * k)
        f[:, :, 1] = int(140 * (1 - k) + renk_sonu[1] * k)
        f[:, :, 2] = int(0 * (1 - k) + renk_sonu[2] * k)
        buf += f.tobytes()
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                    "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "8", str(yol)],
                   input=bytes(buf), check=True)
    return str(yol)


@pytest.fixture
def sahte_gomucu():
    """Karenin ortalama RGB'sini gomu sayar: renk degisimi = kayma."""
    from PIL import Image

    def gom(yollar):
        out = []
        for y in yollar:
            a = np.asarray(Image.open(y).convert("RGB"), dtype=np.float64)
            v = a.reshape(-1, 3).mean(axis=0)
            out.append([float(x) for x in v])
        return out
    return gom


def test_kosinus_temel():
    assert kayma.kosinus([1, 0], [1, 0]) == pytest.approx(1.0)
    assert kayma.kosinus([1, 0], [0, 1]) == pytest.approx(0.0)
    assert kayma.kosinus([0, 0], [1, 0]) == 0.0      # sifir vektor patlamasin


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_kare_cikar_ilk_ve_son_farkli(tmp_path):
    k = _klip((0, 0, 255), tmp_path / "k.mp4")
    ilk, son = kayma.kare_cikar(k, str(tmp_path))
    from PIL import Image
    a = np.asarray(Image.open(ilk).convert("RGB")).mean(axis=(0, 1))
    b = np.asarray(Image.open(son).convert("RGB")).mean(axis=(0, 1))
    assert a[0] > a[2], "ilk kare turuncu olmali"
    assert b[2] > b[0], "son kare mavi olmali"


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_kayan_klip_listenin_basina_cikar(tmp_path, sahte_gomucu):
    kayan = _klip((0, 0, 255), tmp_path / "kayan.mp4")       # turuncu -> mavi
    sabit = _klip((255, 140, 0), tmp_path / "sabit.mp4")     # turuncu -> turuncu
    satirlar = kayma.tara([sabit, kayan], gomucu=sahte_gomucu)
    bak = {s["id"]: s for s in satirlar}
    assert bak["kayan"]["ic"] < bak["sabit"]["ic"]
    assert bak["sabit"]["ic"] == pytest.approx(1.0, abs=0.02)

    cikti = []
    kayma.yazdir(satirlar, cikti.append)
    assert "kayan" in cikti[1], "en cok kayan klip en uste gelmeli"


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_referans_sutunu_istege_bagli(tmp_path, sahte_gomucu):
    k = _klip((255, 140, 0), tmp_path / "k.mp4")
    assert kayma.tara([k], gomucu=sahte_gomucu)[0]["ref"] is None

    ilk, _ = kayma.kare_cikar(k, str(tmp_path))
    s = kayma.tara([k], referans=ilk, gomucu=sahte_gomucu)[0]
    assert s["ref"] is not None and s["ref"] == pytest.approx(1.0, abs=0.02)


def test_model_import_edilmeden_yuklenmiyor():
    """Tembel yukleme: modulu import etmek torch/transformers istemesin."""
    kaynak = (SF / "kayma.py").read_text(encoding="utf-8")
    bas = kaynak.split("def clip_gomucu", 1)[0]
    for agir in ("import torch", "from transformers", "from PIL"):
        assert agir not in bas, "agir import modul duzeyinde: %s" % agir

def test_vsync_bayragi_hicbir_yerde_kullanilmiyor():
    """-vsync FFmpeg 7/8'de kaldirildi; geri sizarsa ffmpeg cagrisi coker.

    mert dort yerde bildirmisti (kayma.py x2, chain.py, yuz_restore.py);
    tek tek degil, video/ agacinin tamaminda ariyoruz ki yenisi eklenemesin.
    """
    kok = SF.parent                                   # video/
    suclular = []
    for yol in sorted(kok.rglob("*.py")):
        for no, satir in enumerate(yol.read_text(encoding="utf-8").splitlines(), 1):
            if satir.lstrip().startswith("#"):
                continue
            if "'-vsync'" in satir or '"-vsync"' in satir or '"-vsync",' in satir:
                suclular.append("%s:%d" % (yol.relative_to(kok), no))
    assert not suclular, "-vsync kullanan yerler: %s" % ", ".join(suclular)


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_son_kare_gercekten_sonuncu(tmp_path):
    """Her karesi farkli bir klipte son kare SONUNCU olmali, sondan ikinci degil."""
    n = 24
    buf = bytearray()
    for i in range(n):
        f = np.zeros((H, W, 3), np.uint8)
        f[:, :, 0] = i * 10
        buf += f.tobytes()
    yol = tmp_path / "num.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                    "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-g", "4", "-crf", "5", str(yol)],
                   input=bytes(buf), check=True)
    from PIL import Image
    ilk, son = kayma.kare_cikar(str(yol), str(tmp_path))
    r_ilk = np.asarray(Image.open(ilk).convert("RGB")).mean(axis=(0, 1))[0]
    r_son = np.asarray(Image.open(son).convert("RGB")).mean(axis=(0, 1))[0]
    assert r_ilk < 5, "ilk kare 0. kare olmali"
    assert r_son > (n - 2) * 10 - 5, "son kare sonuncu olmali (sondan ikinci degil)"


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_ayni_adli_klipler_birbirini_ezmiyor(tmp_path, sahte_gomucu):
    """bolum1/s2_01.mp4 ile deney_ref/s2_01.mp4 ayni anda taranabilmeli.

    Yasandi: kareler dosya ADIna gore yazildigi icin ikincisi birincinin
    karelerini ezdi ve iki satir birebir ayni degerleri aldi.
    """
    a = tmp_path / "bolum1"
    b = tmp_path / "deney_ref"
    a.mkdir()
    b.mkdir()
    _klip((255, 140, 0), a / "s2_01.mp4")        # turuncu kalir
    _klip((0, 0, 255), b / "s2_01.mp4")          # maviye kayar

    satirlar = kayma.tara([str(a / "s2_01.mp4"), str(b / "s2_01.mp4")],
                          gomucu=sahte_gomucu)
    assert len({s["id"] for s in satirlar}) == 2, "adlar ayirt edilmeli"
    assert len({s["ic"] for s in satirlar}) == 2, "degerler ezilmis"
    bak = {s["id"]: s["ic"] for s in satirlar}
    assert bak["bolum1/s2_01"] > bak["deney_ref/s2_01"]


def test_referans_varsa_ref_sutununa_gore_siralanir():
    """Bilinen vakalarda ayristiran sutun 'ref'ti; siralama ona gore olmali."""
    satirlar = [
        {"id": "kaymamis", "ic": 0.70, "ref": 0.99},   # ic dusuk ama kanona yakin
        {"id": "kaymis", "ic": 0.97, "ref": 0.84},     # ic yuksek ama kanondan uzak
    ]
    assert [s["id"] for s in kayma.sirala(satirlar)] == ["kaymis", "kaymamis"]
    # referans yoksa ic'e duser
    ref_siz = [{"id": s["id"], "ic": s["ic"], "ref": None} for s in satirlar]
    assert [s["id"] for s in kayma.sirala(ref_siz)] == ["kaymamis", "kaymis"]
