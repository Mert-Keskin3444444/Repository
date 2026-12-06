"""renk_duzenle: 35mm film greni (varsayılan kapalı) ve hd60 varsayılanlarının değişmediği.

seedance + gren her videonun görünümünü değiştirir: pod'da önce/sonra onayı olmadan varsayılan
yapılmaz, yalnızca MERT_RENK_PROFIL / MERT_FILM_GREN ortam değişkenleriyle denenir.
"""
import importlib.util
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.fixture(scope="module")
def renk():
    spec = importlib.util.spec_from_file_location("_t_renk", RUNPOD / "renk_duzenle.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_gren_filtresi(renk):
    assert renk.gren_filtresi(0) is None
    assert renk.gren_filtresi(6) == "noise=c0s=6:c0f=t+u"  # yalnız luma, zamansal
    for kotu in (-1, renk.GREN_MAKS + 1):
        with pytest.raises(ValueError):
            renk.gren_filtresi(kotu)


def test_gren_filtre_zincirinin_sonunda(renk, monkeypatch):
    cmd = []
    monkeypatch.setattr(renk.subprocess, "run", lambda c, **kw: cmd.append(c) or subprocess.CompletedProcess(c, 0, "", ""))
    renk._ffmpeg_renk("a.mp4", "b.mp4", renk.PROFILLER["seedance"], 16, gren=6)
    vf = cmd[0][cmd[0].index("-vf") + 1]
    assert vf.endswith("noise=c0s=6:c0f=t+u")
    cmd.clear()
    renk._ffmpeg_renk("a.mp4", "b.mp4", renk.PROFILLER["orta"], 16)
    assert "noise" not in cmd[0][cmd[0].index("-vf") + 1]  # varsayılan: gren yok


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")
def test_gren_gercek_ffmpeg_ile_calisir(renk, tmp_path):
    giris = tmp_path / "g.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=gray:s=64x64:d=0.5:r=10",
                    "-pix_fmt", "yuv420p", str(giris)], check=True)
    renk.duzenle(str(giris), str(tmp_path / "c.mp4"), "seedance", 16, gren=6)
    assert (tmp_path / "c.mp4").stat().st_size > 0


def _hd60_argumanlari(env):
    s = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    bas, son = s.index("p = argparse.ArgumentParser()"), s.index("a = p.parse_args()")
    kod = "import argparse, os\n" + re.search(r"^HEDEFLER = .*$", s, re.MULTILINE).group(0) + "\n" + s[bas:son] + \
        "a = p.parse_args(['--video', 'x.mp4']); print(a.renk_guc, a.gren)"
    r = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, env=env, check=False)
    return r.stdout.strip(), r.stderr


def test_hd60_varsayilanlari_degismedi():
    out, err = _hd60_argumanlari({"PATH": "/usr/bin:/bin"})
    assert out == "orta 0", err


def test_hd60_ortamdan_seedance_gren():
    out, err = _hd60_argumanlari({"PATH": "/usr/bin:/bin", "MERT_RENK_PROFIL": "seedance", "MERT_FILM_GREN": "6"})
    assert out == "seedance 6", err
