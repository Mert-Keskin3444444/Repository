"""FAZ I Madde 2: viral shorts üst başlık + dinamik altyazı (hd60.py son NVENC kodlama geçişi).

GPU'suz: shorts.kelime_zamanlari/build_ass saf Python; hd60.py uçtan uca gerçek ffmpeg + sahte
(.cuda kimlik, ESRGAN yerine en yakın komşu x2) GPU ile çalıştırılır (bkz. test_hd60_hiz.py).
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNPOD = ROOT / "video" / "runpod"
pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")
pytest.importorskip("cv2")
pytest.importorskip("torch")

sys.path.insert(0, str(RUNPOD))
import shorts  # noqa: E402

_SAHTE = r"""
import sys, types, runpy, torch
torch.Tensor.cuda = lambda self, *a, **k: self
torch.nn.Module.cuda = lambda self, *a, **k: self
torch.cuda.empty_cache = lambda: None
class _X2(torch.nn.Module):
    def forward(self, x):
        return torch.nn.functional.interpolate(x.float(), scale_factor=2, mode="nearest")
class _Yukleyici:
    def load_from_file(self, yol):
        return _X2()
sys.modules["spandrel"] = types.SimpleNamespace(ModelLoader=_Yukleyici)
sys.argv = ["hd60.py"] + sys.argv[1:]
runpy.run_path(%r, run_name="__main__")
""" % str(RUNPOD / "hd60.py")


def _kaynak(yol, w=320, h=180, fps=24, n=12, ses=True):
    girdi = ["-f", "lavfi", "-i", f"testsrc2=size={w}x{h}:rate={fps}"]
    if ses:
        girdi += ["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *girdi, "-frames:v", str(n), "-t", f"{n / fps}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", "-pix_fmt", "yuv420p",
                    *(["-c:a", "aac", "-shortest"] if ses else []), str(yol)], check=True)


def _ses(yol, sure):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                    "-i", f"sine=frequency=440:duration={sure}",
                    "-c:a", "pcm_s16le", str(yol)], check=True)


def _probe(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                        "-of", "json", str(yol)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _calistir(tmp_path, *arg):
    r = subprocess.run([sys.executable, "-c", _SAHTE, *arg], capture_output=True, text=True,
                       cwd=tmp_path, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return r.stdout


# --- saf Python: kelime_zamanlari + build_ass -----------------------------------------------

def test_kelime_zamanlari_bos_girdi():
    assert shorts.kelime_zamanlari("", 5.0) == []
    assert shorts.kelime_zamanlari("merhaba dünya", 0.0) == []


def test_kelime_zamanlari_toplam_sureyi_asmaz():
    kelimeler = shorts.kelime_zamanlari("kedi at dört", 10.0)  # 4, 2, 4 karakter
    assert len(kelimeler) == 3
    assert kelimeler[0][0] == 0.0
    assert abs(kelimeler[-1][1] - 10.0) < 1e-6
    # kısa kelime ("at") uzun kelimelerden daha az süre alır (karakter ağırlıklı dağıtım)
    sure = lambda i: kelimeler[i][1] - kelimeler[i][0]
    assert sure(1) < sure(0) and sure(1) < sure(2)


def test_build_ass_cozunurluk_oransal_olcekler(tmp_path):
    """4K'da (2x boyut) fontsize/margin de 2x olmalı ki ekrandaki ORANSAL boyut aynı kalsın."""
    ass_1080 = tmp_path / "a1080.ass"
    ass_4k = tmp_path / "a4k.ass"
    kelimeler = shorts.kelime_zamanlari("merhaba dünya nasılsın", 3.0)
    shorts.build_ass(kelimeler, ass_1080, 3, True, "BAŞLIK", 2.0, "DejaVu Sans Bold", "sari",
                      width=1080, height=1920)
    shorts.build_ass(kelimeler, ass_4k, 3, True, "BAŞLIK", 2.0, "DejaVu Sans Bold", "sari",
                      width=2160, height=3840)
    t1 = ass_1080.read_text(encoding="utf-8")
    t4 = ass_4k.read_text(encoding="utf-8")
    fs_1080 = int(t1.split("Style: Alt,")[1].split(",")[1])
    fs_4k = int(t4.split("Style: Alt,")[1].split(",")[1])
    assert fs_4k == fs_1080 * 2
    assert "PlayResX: 1080" in t1 and "PlayResY: 1920" in t1
    assert "PlayResX: 2160" in t4 and "PlayResY: 3840" in t4


# --- hd60.py uçtan uca: --baslik ------------------------------------------------------------

def test_baslik_son_kodlamaya_girer(tmp_path):
    """DOGRUDAN yol (kaynak fps == hedef fps): RIFE geçişi gerekmez, sandbox'ta model dosyası gerektirmez."""
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, fps=24, n=8, ses=False)
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24",
                    "--baslik", "SABAH 08:00")
    assert "Başlık/altyazı ASS hazır" in log
    assert cikis.exists()
    p = _probe(cikis)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (3840, 2160)
    # ASS geçici dizinle birlikte temizlenir, kalıcı çıktı dizininde ass dosyası kalmaz
    assert not list(tmp_path.glob("*.ass"))


def test_altyazi_metin_ve_ses_kelime_sayisini_loglar(tmp_path):
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    ses = tmp_path / "tts.wav"
    _kaynak(giris, fps=24, n=8, ses=False)
    _ses(ses, 1.0)
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24",
                    "--altyazi-metin", "merhaba dünya nasılsın", "--altyazi-ses", str(ses))
    assert "3 kelime" in log
    assert cikis.exists()


def test_baslik_ve_altyazi_yoksa_ass_uretilmez(tmp_path):
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, fps=24, n=8, ses=False)
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24")
    assert "ASS hazır" not in log
    assert cikis.exists()
