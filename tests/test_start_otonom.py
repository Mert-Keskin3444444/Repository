"""Pod açılırken kodun güncellenmesi: kilit, kopan ağ ve bozulan depo podu eski kodla çalıştırmasın (video/start_otonom.sh)."""
import io
import json
import os
import shutil
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "video"))
import pod_acilamadi  # noqa: E402

DAEMON = "import os, pathlib\npathlib.Path(os.environ['IZ']).write_text('{} eski=' + os.environ.get('MERT_KOD_ESKI', ''))\n"


def git(klasor, *arg):
    subprocess.run(["git", "-C", str(klasor), "-c", "user.name=t", "-c", "user.email=t@t", *arg], check=True, capture_output=True)


@pytest.fixture
def pod(tmp_path):
    """Uzak depo iki sürümlü, poddaki kopya birincide kalmış."""
    uzak, yerel, araclar = tmp_path / "uzak", tmp_path / "Repository", tmp_path / "bin"
    (uzak / "video").mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "dal", str(uzak)], check=True)

    def surum(ad):
        (uzak / "video/otonom_daemon.py").write_text(DAEMON.format(ad))
        git(uzak, "add", "-A")
        git(uzak, "commit", "-qm", ad)

    surum("v1")
    subprocess.run(["git", "clone", "-q", "--branch", "dal", "--single-branch", str(uzak), str(yerel)], check=True)
    surum("v2")
    araclar.mkdir()
    for ad in ("pip", "apt-get", "ffmpeg", "ffprobe"):       # test hiçbir şey kurmasın
        (araclar / ad).write_text("#!/bin/sh\nexit 0\n")
        (araclar / ad).chmod(0o755)

    def ac(**ek):
        iz = tmp_path / "iz"
        iz.unlink(missing_ok=True)
        # Daemon arka planda koşar; betik biter, wait yok: izi yazılana dek beklenir
        betik = (KOK / "video/start_otonom.sh").read_text(encoding="utf-8").replace("/workspace/", f"{tmp_path}/").replace('exec sleep infinity', 'true') + "\nwait\n"
        r = subprocess.run(["bash", "-c", betik], capture_output=True, text=True, timeout=60, env={
            "PATH": f"{araclar}:{os.environ['PATH']}", "HOME": str(tmp_path), "IZ": str(iz), "MERT_REPO_URL": str(uzak), "MERT_REPO_BRANCH": "dal",
            "MERT_REPO_DIR": str(yerel), "MERT_BEKLE_SN": "0", **ek})
        return iz.read_text() if iz.exists() else f"daemon açılmadı: {r.stdout}{r.stderr}"

    return type("Pod", (), {"ac": staticmethod(ac), "uzak": uzak, "yerel": yerel, "kok": tmp_path})


def test_pod_her_acilista_yeni_kodu_alir(pod):
    assert pod.ac() == "v2 eski="


def test_onceki_podun_kilidi_guncellemeyi_durdurmaz(pod):
    (pod.yerel / ".git/index.lock").touch()
    (pod.yerel / ".git/refs/heads/dal.lock").touch()
    assert pod.ac() == "v2 eski="


def test_yerel_degisiklik_ve_bozuk_dizin_guncellemeyi_durdurmaz(pod):
    (pod.yerel / "video/otonom_daemon.py").write_text("bozuk(")
    (pod.yerel / ".git/index").write_bytes(b"yarim")
    assert pod.ac() == "v2 eski="


def test_onarilamayan_depo_yeniden_iner_eskisi_durur(pod):
    shutil.rmtree(pod.yerel / ".git/objects")
    (pod.yerel / "outputs").mkdir()
    (pod.yerel / "outputs/video.mp4").touch()
    assert pod.ac() == "v2 eski="
    assert (pod.kok / "Repository.eski/outputs/video.mp4").exists()


def test_depo_hic_yoksa_iner(pod):
    shutil.rmtree(pod.yerel)
    assert pod.ac() == "v2 eski="


def test_acilamayan_program_podu_acik_birakmaz(pod):
    """Dört kez üst üste çöken program: neden bildirilir ve döngü biter. Arada bir çöken yeniden başlatılır."""
    (pod.uzak / "video/pod_acilamadi.py").write_text("import os, pathlib, sys\npathlib.Path(os.environ['IZ']).write_text(pathlib.Path(sys.argv[1]).read_text())\n")
    (pod.uzak / "video/otonom_daemon.py").write_text("import olmayan_modul\n")
    git(pod.uzak, "add", "-A")
    git(pod.uzak, "commit", "-qm", "bozuk")
    gunluk = pod.ac()
    assert gunluk.count("ModuleNotFoundError: No module named 'olmayan_modul'") == 4 and gunluk.count("daemon coktu") == 3


def test_acilamama_nedeni_yazilir_ve_pod_kapatilir(tmp_path, monkeypatch, capsys):
    gunluk, giden, dusen = tmp_path / "g.log", [], set()
    gunluk.write_text("[daemon] basladi\nTraceback (most recent call last):\nModuleNotFoundError: No module named 'cv2'\n[start] daemon coktu\n")
    monkeypatch.setenv("RUNPOD_API_KEY", "gizli")
    monkeypatch.setenv("RUNPOD_POD_ID", "p1")

    def ac(istek, timeout):
        veri = json.loads(istek.data)
        giden.append((istek.full_url, veri))
        if veri.get("action", "bot") in dusen:
            raise urllib.error.HTTPError(istek.full_url, 500, "x", {}, None)
        return io.BytesIO()

    monkeypatch.setattr(pod_acilamadi.urllib.request, "urlopen", ac)
    assert pod_acilamadi.main(str(gunluk)) == 0
    assert giden[0][0].endswith("/kuyruk_api/done") and giden[0][1]["message"].endswith("Neden: ModuleNotFoundError: No module named 'cv2'")
    assert giden[1:] == [("https://api.runpod.io/v2/pods/p1/action", {"action": "terminate"})]
    dusen |= {"bot", "terminate"}           # bota ulaşılamasa da pod kapanır; silinemezse durdurulur
    assert pod_acilamadi.main(str(gunluk)) == 0 and giden[-1][1] == {"action": "stop"}
    dusen.add("stop")
    assert pod_acilamadi.main(str(tmp_path / "yok")) == 1
    assert "gizli" not in capsys.readouterr().out


def test_program_yalniz_podda_olan_modullerle_acilir():
    """Podun python'unda numpy var, cv2 ya da PIL yok sayılır: en üste yazılan bir import bütün üretimi durdurur, CI'da ise fark edilmezdi."""
    kod = """
import os, sys
sys.path.insert(0, "video")
izin = set(sys.stdlib_module_names) | {"numpy"} | {f[:-3] for k in ("video", "video/runpod") for f in os.listdir(k) if f.endswith(".py")}
class Bak:
    def find_spec(self, ad, yol=None, hedef=None):
        if ad.split(".")[0] not in izin:
            kare = sys._getframe(1)
            while kare and ("importlib" in kare.f_code.co_filename or "/numpy/" in kare.f_code.co_filename):
                kare = kare.f_back
            if "/video/" in kare.f_code.co_filename:
                raise ImportError(f"{ad} en üstte import edildi: {kare.f_code.co_filename}")
sys.meta_path.insert(0, Bak())
import otonom_daemon, otonom_uretim, otonom_film
"""
    r = subprocess.run([sys.executable, "-c", kod], cwd=KOK, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]


def test_uzak_depoya_ulasilamazsa_eski_kodla_acilir_ve_bunu_soyler(pod):
    pod.uzak.rename(pod.kok / "gitti")
    assert pod.ac() == "v1 eski=1"
