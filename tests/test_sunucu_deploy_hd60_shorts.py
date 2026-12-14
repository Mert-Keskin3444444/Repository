"""Gerçek entegrasyon testi (Mert emri, FAZ J Madde 7, 14 Ara): hd60.py'nin "import shorts"
bare import'u, sunucu_baslat.sh'nin dinamik kopyaladığı İZOLE dizin düzeninde GERÇEKTEN çalışır mı?

Önceki testler (test_hd60_baslik_altyazi.py) RUNPOD'u (tüm repo) sys.path'e ekleyip hd60.py'yi
oradan çalıştırıyor — bu, deploy edilmiş pod'daki gerçek izolasyonu (yalnızca video/runpod/*.py
kopyalanmış, repo'nun geri kalanı sys.path'te yok) TEST ETMİYOR. Y1'in bulduğu gerçek bug tam
da buydu: hd60.py "import shorts" yapıyordu ama shorts.py deploy listesinde yoktu — ama bu türden
testler (RUNPOD sys.path'teyken) hatayı hiç yakalayamazdı, çünkü repo'nun tam kopyası zaten
sys.path'teydi. Bu test, hd60.py'yi SADECE sunucu_baslat.sh'nin kopyaladığı dosyalarla dolu
izole bir dizinden çalıştırır (repo'nun geri kalanı sys.path'te YOK) — gerçek pod izolasyonunu
taklit eder.
"""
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
"""


def _izole_deploy(tmp_path):
    """sunucu_baslat.sh'nin gerçek dinamik glob kopyasının video/runpod/*.py için yapacağı şeyi
    taklit eder: LOCAL_REPO'daki her .py dosyasını (yalnız ihtiyaç duyulanları değil, hepsini —
    glob böyle çalışıyor) ayrı, boş bir dizine kopyalar. Repo'nun geri kalanı bu dizinden
    GÖRÜNMEZ (sys.path'e eklenmez)."""
    deploy = tmp_path / "deploy_runpod"
    deploy.mkdir()
    for src in RUNPOD.glob("*.py"):
        shutil.copy(src, deploy / src.name)
    return deploy


def _calistir(tmp_path, deploy_hd60, *arg):
    env = {k: v for k, v in __import__("os").environ.items() if k != "PYTHONPATH"}
    r = subprocess.run([sys.executable, "-c", _SAHTE % str(deploy_hd60), *arg],
                       capture_output=True, text=True, cwd=tmp_path, timeout=600, env=env)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return r.stdout


def _kaynak(yol, w=320, h=180, fps=24, n=8):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
                    "-i", f"testsrc2=size={w}x{h}:rate={fps}", "-frames:v", str(n), "-t", f"{n / fps}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", "-pix_fmt", "yuv420p", str(yol)],
                   check=True)


def test_izole_deploy_dizininde_shorts_bulunamazsa_crash_eder(tmp_path):
    """Negatif kontrol: hd60.py'yi shorts.py OLMADAN izole bir dizinden çalıştırırsak
    ModuleNotFoundError ile çökmeli — pozitif testin gerçekten bir şey kanıtladığını doğrular."""
    deploy = tmp_path / "deploy_eksik"
    deploy.mkdir()
    for src in RUNPOD.glob("*.py"):
        if src.name == "shorts.py":
            continue
        shutil.copy(src, deploy / src.name)
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_out.mp4"
    _kaynak(giris)
    r = subprocess.run([sys.executable, "-c", _SAHTE % str(deploy / "hd60.py"),
                        "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24",
                        "--baslik", "SABAH 08:00"],
                       capture_output=True, text=True, cwd=tmp_path, timeout=600)
    assert r.returncode != 0
    assert "ModuleNotFoundError" in r.stderr and "shorts" in r.stderr


def test_izole_deploy_dizininde_hd60_shorts_import_eder_ve_baslik_uretir(tmp_path):
    """Pozitif: hd60.py'yi SADECE sunucu_baslat.sh'nin kopyalayacağı dosyalarla dolu izole bir
    dizinden çalıştırınca --baslik yolu "import shorts" dahil uçtan uca çalışmalı (ModuleNotFoundError
    YOK, ASS hazırlanır, çıktı videosunda başlık kodlanır)."""
    deploy = _izole_deploy(tmp_path)
    assert (deploy / "shorts.py").is_file()
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_out.mp4"
    _kaynak(giris)
    log = _calistir(tmp_path, deploy / "hd60.py", "--video", str(giris), "--out", str(cikis),
                    "--hedef", "4k", "--fps", "24", "--baslik", "SABAH 08:00")
    assert "Başlık/altyazı ASS hazır" in log
    assert cikis.exists()
