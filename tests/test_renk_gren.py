"""renk_duzenle: 35mm film greni ve hd60 renk varsayılanları.

1080p varsayılanı değişmedi (orta, gren yok). 4K'da orta + hafif gren (4) varsayılan (7 Ara kararı; seedance isteğe bağlı);
MERT_RENK_PROFIL / MERT_FILM_GREN ortam değişkenleri ve komut satırı her ikisini de ezer.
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
    vf = cmd[-1][cmd[-1].index("-vf") + 1]      # ilk komut kaynağın renk etiketini okur
    assert vf.endswith("noise=c0s=6:c0f=t+u")
    cmd.clear()
    renk._ffmpeg_renk("a.mp4", "b.mp4", renk.PROFILLER["orta"], 16)
    assert "noise" not in cmd[-1][cmd[-1].index("-vf") + 1]  # varsayılan: gren yok


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")
def test_gren_gercek_ffmpeg_ile_calisir(renk, tmp_path):
    giris = tmp_path / "g.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=gray:s=64x64:d=0.5:r=10",
                    "-pix_fmt", "yuv420p", str(giris)], check=True)
    renk.duzenle(str(giris), str(tmp_path / "c.mp4"), "seedance", 16, gren=6)
    assert (tmp_path / "c.mp4").stat().st_size > 0


def _hd60_argumanlari(env, ek=None):
    s = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    bas = s.index("HEDEFLER = ")
    son = s.index("\n", s.index("a.renk_guc, a.gren = renk_ayari(")) + 1
    kod = "import argparse, os, sys\nsys.argv = ['hd60.py', '--video', 'x.mp4'] + %r\n" % (ek or []) + s[bas:son] + \
        "print(a.renk_guc, a.gren)"
    r = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, env=env, check=False)
    return r.stdout.strip(), r.stderr


def test_hd60_varsayilanlari_degismedi():
    out, err = _hd60_argumanlari({"PATH": "/usr/bin:/bin"})
    assert out == "orta 0", err


def test_hd60_ortamdan_seedance_gren():
    out, err = _hd60_argumanlari({"PATH": "/usr/bin:/bin", "MERT_RENK_PROFIL": "seedance", "MERT_FILM_GREN": "6"})
    assert out == "seedance 6", err


def test_hd60_4k_varsayilani_orta_hafif_gren():
    out, err = _hd60_argumanlari({"PATH": "/usr/bin:/bin"}, ["--hedef", "4k"])
    assert out == "orta 4", err


def test_hd60_4k_ortam_ve_cli_onceligi():
    env = {"PATH": "/usr/bin:/bin", "MERT_RENK_PROFIL": "orta", "MERT_FILM_GREN": "0"}
    assert _hd60_argumanlari(env, ["--hedef", "4k"])[0] == "orta 0"  # ortam 4K varsayılanını ezer
    assert _hd60_argumanlari(env, ["--hedef", "4k", "--renk-guc", "hafif", "--gren", "2"])[0] == "hafif 2"


def test_hd60_4kda_renk_duzeltme_esrganla_da_acik():
    s = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    satir = next(l for l in s.splitlines() if l.startswith("_yapilacak_renk ="))
    assert 'a.hedef == "4k"' in satir and "not a.no_renk" in satir
