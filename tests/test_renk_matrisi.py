"""Renkler sahneden yayına kadar aynı kalmalı.

Sahneler BT.709 yazılıp etiketleniyordu; 60 fps adımı kareleri ffmpeg'in varsayılanıyla (BT.601) geri yazıyor, son
kodlama da onlara 709 diyordu: kırmızı ve ten turuncuya, yeşil sarıya kayıyordu. Podun ffmpeg 4.4'ü renk eşitlemesinden
(LUT) geçen birleşik dosyanın etiketini düşürdüğü için çok sahneli videolar bundan rastlantıyla kurtuluyordu."""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
torch = pytest.importorskip("torch")
cv2 = pytest.importorskip("cv2")
pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")

KOK = Path(__file__).resolve().parents[1] / "video"
sys.path[:0] = [str(KOK), str(KOK / "runpod"), str(Path(__file__).parent)]
import kodlayici  # noqa: E402
import otonom_render  # noqa: E402
import otonom_uretim as u  # noqa: E402
import rife_interp  # noqa: E402

RENKLER = [(200, 40, 40), (40, 180, 60), (40, 60, 200), (220, 180, 150), (20, 25, 30), (235, 235, 230)]


def _kaynak(yol, w=384, h=216, n=6, etiketli=True):
    kareler = np.zeros((n, h, w, 3), np.uint8)
    for i, c in enumerate(RENKLER):
        kareler[:, :, i * w // 6:(i + 1) * w // 6] = c
    if etiketli:
        otonom_render.video_yaz(kareler, str(yol), 24)
    else:
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", "24",
                        "-i", "-", "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", str(yol)],
                       input=kareler.tobytes(), check=True)
    return str(yol)


def _renkler(yol, matris="bt709"):
    """Şeritlerin ortasındaki renkler: dosya, oynatıcının yaptığı gibi verilen matrisle okunur."""
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-frames:v", "1", "-vf",
                        f"scale=192:108:flags=area+accurate_rnd+full_chroma_int:in_color_matrix={matris}:in_range=tv", "-pix_fmt", "rgb24", "-f", "rawvideo",
                        "-"], capture_output=True, check=True).stdout
    return np.frombuffer(b, np.uint8).reshape(108, 192, 3)[54, 16::32].astype(int)


def _ayni(yol, sinir=4):
    assert kodlayici.bt709_etiketli(yol)
    fark = abs(_renkler(yol) - np.array(RENKLER))
    assert fark.max() <= sinir, _renkler(yol).tolist()


def _rife(monkeypatch, *arg):
    """rife_interp'i gerçek dosyalarla, sahte ağla (iki kareyi karıştırır) çalıştırır."""
    def ag(x, t, _):
        kare = x[:, :3] * (1 - t) + x[:, 3:] * t
        return [torch.zeros(len(x), 4, *x.shape[-2:])], None, [kare]
    monkeypatch.setattr(rife_interp, "model_yukle", lambda *a: (ag, "", None))
    monkeypatch.setattr(sys, "argv", ["rife_interp.py", "--cpu", "--fps", "60", "--preset", "ultrafast", *arg])
    rife_interp.main()


@pytest.fixture(autouse=True)
def _cpu(monkeypatch):
    monkeypatch.setenv("STUDYO_NVENC", "0")


@pytest.mark.parametrize("cozunurluk", ["720p", "1080p"])
@pytest.mark.parametrize("esitle", [False, True])
def test_sahneden_yayina_renkler_ayni(tmp_path, monkeypatch, cozunurluk, esitle):
    """Gerçek hat: video_yaz, birlestir (renk eşitlemeli ve eşitlemesiz), 60 fps adımı, son_kodla. Yalnız ağlar sahte."""
    import otonom_renk
    import test_hd60_hiz as h
    w, yuk = 512, 288
    renkler = np.array([(200, 40, 40), (40, 180, 60), (40, 60, 200), (220, 180, 150), (150, 105, 80), (128, 128, 128),
                        (0, 0, 0), (255, 255, 255)])

    def renk_farki(yol):
        """Oynatıcının göreceği renkler eksi sahnenin rengi; altyazı ve filigran üst şeride değmez."""
        b = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-frames:v", "1", "-vf",
                            "scale=256:144:flags=area+accurate_rnd+full_chroma_int:in_color_matrix=bt709:in_range=tv",
                            "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(b, np.uint8).reshape(144, 256, 3)[16, 16::32].astype(int) - renkler

    def calistir(cmd, *_):
        if len(cmd) > 1 and str(cmd[1]).endswith("hd60.py"):
            cmd = [cmd[0], "-c", h._SAHTE, *cmd[2:]]
        r = subprocess.run(cmd, capture_output=True, text=True)
        return r.returncode, (r.stdout + r.stderr)[-2000:]

    model = tmp_path / "rife" / "train_log"
    model.mkdir(parents=True)
    torch.save({}, model / "flownet.pkl")
    (model / "IFNet_HDv3.py").write_text(
        "import torch\nclass IFNet(torch.nn.Module):\n    def forward(self, x, t, s):\n"
        "        return [torch.zeros(len(x), 4, *x.shape[-2:])], None, [x[:, :3] * (1 - t) + x[:, 3:6] * t]\n", encoding="utf-8")
    monkeypatch.setenv("RIFE_REPO", str(model.parent))
    monkeypatch.setenv("MERT_ESRGAN_TOP", "2")
    monkeypatch.setattr(u, "GPU_PYTHONLARI", (sys.executable,))
    monkeypatch.setattr(u, "_buyutme_hazirla", lambda *a: None)
    parcalar = [str(tmp_path / f"{i}.mp4") for i in range(2)]
    for p in parcalar:
        kareler = np.zeros((4, yuk, w, 3), np.uint8)
        for i, c in enumerate(renkler):
            kareler[:, :, i * w // 8:(i + 1) * w // 8] = c
        otonom_render.video_yaz(kareler, p, 24)
        if esitle:      # rengi değiştirmeyen LUT: yalnız yol denenir
            otonom_renk.lut_yaz((np.array([50.0, 0, 0]), np.ones(3), np.zeros(3)), p + ".cube")
    birlesik, notlar = str(tmp_path / "birlesik.mp4"), []
    u.birlestir(parcalar, 1.0, birlesik)
    assert kodlayici.bt709_etiketli(birlesik)
    altmis = u.altmis_fps(birlesik, cozunurluk, str(tmp_path), calistir, notlar, [4])
    assert altmis and "minterpolate" not in " ".join(notlar), notlar
    ses, ass, son = str(tmp_path / "s.wav"), str(tmp_path / "a.ass"), str(tmp_path / "son.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "1", ses], check=True)
    u.altyazi_stili.yaz([(0.5, 0.8, "deneme")], w, yuk, "", 1.0, ass)
    yer = u.oa.Yerlesim(*[0] * len(u.oa.Yerlesim._fields))._replace(sure=1.0, kuyruk=0)
    tamam, cikti = u.son_kodla(altmis, ses, ass, w, yuk, yer, son, calistir)
    assert tamam, cikti
    for yol in (altmis, son):
        assert kodlayici.bt709_etiketli(yol)
        fark = abs(renk_farki(yol))
        assert fark.max() <= 6 and fark[[0, 3, 4, 5, 6, 7]].max() <= 3, renk_farki(yol).tolist()


def test_etiketsiz_kaynak_etiketsiz_kalir(tmp_path, monkeypatch):
    """Web sunucusu bu çıktıyı kendi etiketsiz klipleriyle yeniden kodlamadan birleştirir: klipler arasında renk atlamasın."""
    kaynak, alt = _kaynak(tmp_path / "s.mp4", etiketli=False), str(tmp_path / "alt.mp4")
    _rife(monkeypatch, "--video", kaynak, "--out", alt, "--crf", "10")
    assert not kodlayici.bt709_etiketli(alt)
    assert abs(_renkler(alt, "bt601") - np.array(RENKLER)).max() <= 6


def test_buyutulen_ara_dosyadan_gelen_kare_709_yazilir(tmp_path, monkeypatch):
    """hd60 kayıpsız ara dosyası etiketsizdir; RIFE onu okuyup son dosyayı yazar."""
    kaynak, alt = _kaynak(tmp_path / "s.mp4", etiketli=False), str(tmp_path / "alt.mp4")
    _rife(monkeypatch, "--video", kaynak, "--out", alt, "--crf", "10", "--matris", "bt709", "--vf", "eq=saturation=1.0")
    _ayni(alt)
    assert re.search(r'"--matris", MATRIS', (KOK / "runpod" / "hd60.py").read_text(encoding="utf-8"))


@pytest.mark.parametrize("etiketli", [True, False])
@pytest.mark.parametrize("arg,ortam", [(["--no-renk"], {}), ([], {}), ([], {"HD60_RENK_GPU": "0"})])
def test_4k_buyutme_renkleri_korur(tmp_path, etiketli, arg, ortam):
    import test_hd60_hiz as h
    giris, cikis = _kaynak(tmp_path / "x.mp4", n=2, etiketli=etiketli), tmp_path / "y.mp4"
    r = subprocess.run([sys.executable, "-c", h._SAHTE, "--video", giris, "--out", str(cikis), "--hedef", "4k", "--fps", "24",
                        "--gren", "0", "--preset", "ultrafast", *arg], capture_output=True, text=True, cwd=tmp_path, timeout=600,
                       env={**os.environ, **ortam})
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    if arg:
        return _ayni(cikis)
    # renk düzeltmesi açık: beklenen, aynı zincirin tek kareye doğrudan uygulanmış hâli
    import renk_duzenle
    f = renk_duzenle.renk_filtreleri(renk_duzenle.PROFILLER["orta"], 0)
    kare = np.repeat(np.concatenate([np.full((1, 32, 3), c, np.uint8) for c in RENKLER], 1), 108, 0)
    b = subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "192x108", "-i", "-", "-vf",
                        ",".join(f), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], input=kare.tobytes(), capture_output=True,
                       check=True).stdout
    beklenen = np.frombuffer(b, np.uint8).reshape(108, 192, 3)[54, 16::32].astype(int)
    assert kodlayici.bt709_etiketli(cikis)
    assert abs(_renkler(cikis) - beklenen).max() <= 5, (_renkler(cikis).tolist(), beklenen.tolist())


def test_yedek_rife_ncnn_renkleri_korur(tmp_path, monkeypatch):
    kaynak, out = _kaynak(tmp_path / "s.mp4"), str(tmp_path / "o.mp4")

    def calistir(cmd, *_):
        if cmd[0] == "rife-ncnn-vulkan":
            for p in Path(cmd[2]).glob("*.png"):
                shutil.copy(p, Path(cmd[4]) / p.name)
            return 0, ""
        r = subprocess.run(cmd, capture_output=True, text=True)
        return r.returncode, r.stderr
    monkeypatch.setattr(u.shutil, "which", lambda ad: ad)
    assert u._ncnn_rife(kaynak, out, 0.25, str(tmp_path), calistir)
    _ayni(out)


def test_yuz_onarimi_renkleri_korur(tmp_path, monkeypatch):
    import yuz_restore
    (tmp_path / "inference_codeformer.py").write_text(
        "import os, shutil, sys\na = sys.argv\nhedef = os.path.join(a[a.index('--output_path') + 1], 'final_results')\n"
        "shutil.copytree(a[a.index('--input_path') + 1], hedef)\n", encoding="utf-8")
    monkeypatch.setattr(yuz_restore, "CODEFORMER_DIR", str(tmp_path))
    out = str(tmp_path / "o.mp4")
    yuz_restore.restore(_kaynak(tmp_path / "s.mp4"), out, 0.5, False)
    _ayni(out)


def test_etikete_bakmayan_eski_opencv(tmp_path, monkeypatch):
    """OpenCV 4.12 ve öncesi 709 etiketini yok sayar: o kareler 601 yazılınca kaynağın kendisi geri gelir."""
    kaynak = _kaynak(tmp_path / "s.mp4")
    for surum, beklenen in (("4.12.0", "bt601"), ("4.13.0", "bt709"), ("5.1.0", "bt709")):
        monkeypatch.setattr(cv2, "__version__", surum)
        assert kodlayici.renk_matrisi(kaynak) == beklenen
    assert kodlayici.renk_matrisi(_kaynak(tmp_path / "e.mp4", etiketli=False)) is None
