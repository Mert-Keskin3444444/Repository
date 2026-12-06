"""lipsync.sh insightface_eklenti_onar: imaj değişince bozulan mesh_core_cython .so'yu
yerinde yeniden derler (pod'da 'GLIBCXX_3.4.32 not found' → /lipsync HTTP 500 hatası)."""
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import textwrap
from pathlib import Path

import pytest

LIPSYNC = Path(__file__).resolve().parents[1] / "video" / "runpod" / "lipsync.sh"
KURULUM = Path(__file__).resolve().parents[1] / "video" / "runpod" / "latentsync_kurulum.sh"

DERLEYICI_VAR = shutil.which("gcc") is not None and os.path.isfile(
    os.path.join(sysconfig.get_paths()["include"], "Python.h"))

C_KAYNAK = textwrap.dedent("""
    #include <Python.h>
    static struct PyModuleDef m = {PyModuleDef_HEAD_INIT, "mesh_core_cython", NULL, -1, NULL};
    PyMODINIT_FUNC PyInit_mesh_core_cython(void) { return PyModule_Create(&m); }
""")
SETUP = textwrap.dedent("""
    from setuptools import setup, Extension
    setup(name="mesh_core_cython",
          ext_modules=[Extension("mesh_core_cython", sources=["mesh_core_cython.c"])])
""")


def _fonksiyon() -> str:
    metin = LIPSYNC.read_text(encoding="utf-8")
    m = re.search(r"^insightface_eklenti_onar\(\) \{.*?^\}", metin, re.S | re.M)
    assert m, "insightface_eklenti_onar fonksiyonu lipsync.sh'de yok"
    return m.group(0)


def _sahte_insightface(kok: Path, bozuk_so: bool) -> Path:
    d = kok / "insightface" / "thirdparty" / "face3d" / "mesh" / "cython"
    d.mkdir(parents=True)
    (kok / "insightface" / "__init__.py").write_text("raise RuntimeError('agir init calismamali')\n")
    (d / "mesh_core_cython.c").write_text(C_KAYNAK)
    (d / "setup.py").write_text(SETUP)
    if bozuk_so:
        ek = sysconfig.get_config_var("EXT_SUFFIX")
        (d / f"mesh_core_cython{ek}").write_bytes(b"\x7fELF bozuk-eski-imaj")
    return d


def _calistir(kok: Path) -> subprocess.CompletedProcess:
    betik = _fonksiyon() + f'\ninsightface_eklenti_onar "{sys.executable}"\n'
    env = dict(os.environ, PYTHONPATH=str(kok))
    return subprocess.run(["bash", "-c", betik], capture_output=True, text=True, env=env, timeout=300)


def _yuklenir(so: Path) -> bool:
    kod = ("import importlib.util as u, sys\n"
           "s = u.spec_from_file_location('mesh_core_cython', sys.argv[1])\n"
           "s.loader.exec_module(u.module_from_spec(s))")
    return subprocess.run([sys.executable, "-c", kod, str(so)]).returncode == 0


@pytest.mark.skipif(not DERLEYICI_VAR, reason="gcc / Python.h yok")
def test_bozuk_so_yeniden_derlenir_ve_ikinci_cagri_dokunmaz(tmp_path):
    d = _sahte_insightface(tmp_path, bozuk_so=True)
    so = next(d.glob("mesh_core_cython*.so"))
    assert not _yuklenir(so)

    r = _calistir(tmp_path)
    assert r.returncode == 0, r.stderr
    assert "yeniden derlendi" in r.stderr
    assert _yuklenir(so)
    assert not list(d.glob(".mesh_core_cython.tmp.*")), "geçici dosya kalmamalı"

    mtime = so.stat().st_mtime_ns
    r2 = _calistir(tmp_path)
    assert r2.returncode == 0, r2.stderr
    assert "derleniyor" not in r2.stderr
    assert so.stat().st_mtime_ns == mtime


def test_insightface_yoksa_sessizce_gecer(tmp_path):
    r = _calistir(tmp_path)
    assert r.returncode == 0
    assert r.stderr == ""


def test_derleme_basarisizsa_hata_doner(tmp_path):
    d = _sahte_insightface(tmp_path, bozuk_so=True)
    (d / "setup.py").write_text("raise SystemExit('derleyici yok')\n")
    r = _calistir(tmp_path)
    assert r.returncode == 1
    assert "derlenemedi" in r.stderr


def test_lipsync_inference_oncesi_onarim_cagrilir():
    metin = LIPSYNC.read_text(encoding="utf-8")
    cagri = metin.index('insightface_eklenti_onar "$VENV/bin/python" || exit 1')
    assert cagri < metin.index("-m scripts.inference")


def test_kurulum_cython_kurar():
    assert '"cython"' in KURULUM.read_text(encoding="utf-8")
