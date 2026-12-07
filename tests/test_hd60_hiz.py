"""hd60.py 4K hızı (ADIM 4a): 4K/24'te büyütülen kareler doğrudan TEK son kodlamaya gider.

Canlı ölçüm: tilki_4k 485 sn, dans_4k ~255 sn. Kök neden ESRGAN değil x264: 4K iki kez "slow" kodlanıyordu
(24->24 boşuna çalışan RIFE geçişi + ayrı renk_duzenle geçişi) ve arada kayıpsız 4K ara dosya vardı.
Bu testler hd60.py'yi GPU'suz (sahte .cuda + sahte ESRGAN) gerçek ffmpeg ile uçtan uca çalıştırır.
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

# GPU'suz çalıştırma: .cuda() kimlik, ESRGAN yerine en yakın komşu x2 (yalnız boyut önemli)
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


def _probe(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate,nb_read_frames:format=duration",
                        "-of", "json", str(yol)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _calistir(tmp_path, *arg):
    r = subprocess.run([sys.executable, "-c", _SAHTE, *arg], capture_output=True, text=True,
                       cwd=tmp_path, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return r.stdout


def test_4k24_tek_gecis_boyut_fps_kare_ses(tmp_path):
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris)
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24")
    p = _probe(cikis)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"], v["r_frame_rate"]) == (3840, 2160, "24/1")
    assert int(v["nb_read_frames"]) == 12                       # kare atılmadı/çoğaltılmadı
    assert any(s["codec_type"] == "audio" for s in p["streams"])  # kaynağın sesi korunur
    assert abs(float(p["format"]["duration"]) - 0.5) < 0.06
    assert "son kodlamada uygulandı" in log                      # 4K renk düzeltmesi açık, ayrı geçiş yok
    assert not (tmp_path / "x_4k24_renk.mp4").exists()


def test_4k24_dikey_kaynak_dikey_cikar(tmp_path):
    giris, cikis = tmp_path / "d.mp4", tmp_path / "d_4k.mp4"
    _kaynak(giris, w=180, h=320, n=6, ses=False)
    _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24")
    v = next(s for s in _probe(cikis)["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (2160, 3840)


def test_tek_gecis_eski_iki_gecisle_ayni_goruntu(tmp_path):
    """Renk filtresi son kodlamada = eski ayrı renk_duzenle geçişi (aynı zincir; fark yalnız kodlama)."""
    giris, yeni = tmp_path / "x.mp4", tmp_path / "yeni.mp4"
    _kaynak(giris, n=6, ses=False)
    _calistir(tmp_path, "--video", str(giris), "--out", str(yeni), "--hedef", "4k", "--fps", "24", "--gren", "0")
    # Eski yol: büyütme (aynı sahte model = en yakın x2 + bicubic) yerine yeni çıktının renksiz hâli alınır
    renksiz = tmp_path / "renksiz.mp4"
    _calistir(tmp_path, "--video", str(giris), "--out", str(renksiz), "--hedef", "4k", "--fps", "24", "--no-renk")
    sys.path.insert(0, str(RUNPOD))
    import renk_duzenle
    eski = tmp_path / "eski.mp4"
    renk_duzenle.duzenle(str(renksiz), str(eski), "orta", 16, gren=0)
    r = subprocess.run(["ffmpeg", "-i", str(yeni), "-i", str(eski), "-lavfi", "psnr", "-f", "null", "-"],
                       capture_output=True, text=True)
    psnr = float(r.stderr.split("average:")[1].split()[0])
    assert psnr > 40, psnr


def test_rife_son_kodlamaya_renk_filtresi_gecer():
    s = (RUNPOD / "rife_interp.py").read_text(encoding="utf-8")
    assert '*(["-vf", a.vf] if a.vf else [])' in s
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert '*(["--vf", _vf] if _vf else [])' in h
    assert "renk_duzenle.py" not in h.split("def renk_vf")[1]   # ayrı renk geçişi kalmadı


def test_4k_preset_tek_gecis_varsayilani():
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert 'SON_PRESET = {"1080p": "slow", "4k": "medium"}' in h
