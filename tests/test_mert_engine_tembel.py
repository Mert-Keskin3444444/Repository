"""mert_engine ince kütüphane (tek kod tabanı adım 3, Mert kararı): canlının kullandığı prompt.parser ve
audio.sfx dışında modül kalmadı; içe aktarım başka bir şey yüklemez, ölü kopyalar geri gelmez."""
import json
import os
import subprocess
import sys

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
PAKET = os.path.join(KOK, "mert_engine")
BEKLENEN = {
    "mert_engine/__init__.py", "mert_engine/version.py",
    "mert_engine/core/__init__.py", "mert_engine/core/registry.py",
    "mert_engine/prompt/__init__.py", "mert_engine/prompt/parser.py",
    "mert_engine/audio/__init__.py", "mert_engine/audio/sfx.py",
}


def _yuklenenler(kod):
    betik = kod + "\nimport sys, json\nprint(json.dumps(sorted(m for m in sys.modules if m.startswith('mert_engine'))))"
    cikti = subprocess.run([sys.executable, "-c", betik], cwd=KOK, capture_output=True, text=True, check=True)
    return set(json.loads(cikti.stdout.strip().splitlines()[-1]))


def test_yalniz_canli_moduller_kaldi():
    bulunan = set()
    for kok, dizinler, dosyalar in os.walk(PAKET):
        dizinler[:] = [d for d in dizinler if d != "__pycache__"]
        for f in dosyalar:
            if f.endswith(".py"):
                bulunan.add(os.path.relpath(os.path.join(kok, f), KOK).replace(os.sep, "/"))
    assert bulunan == BEKLENEN, sorted(bulunan ^ BEKLENEN)


def test_canli_importlar_yalniz_gerekeni_yukler():
    yuklu = _yuklenenler("from mert_engine.prompt.parser import parse\nfrom mert_engine.audio import sfx")
    assert yuklu == {"mert_engine", "mert_engine.version", "mert_engine.prompt", "mert_engine.prompt.parser",
                     "mert_engine.audio", "mert_engine.audio.sfx", "mert_engine.core",
                     "mert_engine.core.registry"}, sorted(yuklu)


def test_sunucu_baslat_kontrolu_ve_mert_komutu_yok():
    subprocess.run([sys.executable, "-c", "from mert_engine.prompt.parser import parse"], cwd=KOK, check=True)
    with open(os.path.join(KOK, "setup.py"), encoding="utf-8") as f:
        assert "console_scripts" not in f.read()
