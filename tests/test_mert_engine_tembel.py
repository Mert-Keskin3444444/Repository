"""mert_engine paket __init__ dosyaları tembel olmalı: canlı sunucunun kullandığı
prompt.parser ve audio.sfx içe aktarılınca engine/enricher/tts/lipsync yüklenmemeli."""
import json
import os
import subprocess
import sys

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
AGIR = ["mert_engine.core.engine", "mert_engine.prompt.enricher", "mert_engine.audio.tts",
        "mert_engine.audio.lipsync", "mert_engine.generate.auto", "mert_engine.qc.gate",
        "mert_engine.enhance.rife", "mert_engine.color.profiles"]


def _yuklenenler(kod):
    betik = kod + "\nimport sys, json\nprint(json.dumps(sorted(m for m in sys.modules if m.startswith('mert_engine'))))"
    cikti = subprocess.run([sys.executable, "-c", betik], cwd=KOK, capture_output=True, text=True, check=True)
    return set(json.loads(cikti.stdout.strip().splitlines()[-1]))


def test_canli_importlar_agir_modul_yuklemez():
    yuklu = _yuklenenler("from mert_engine.prompt.parser import parse\nfrom mert_engine.audio import sfx")
    assert "mert_engine.prompt.parser" in yuklu and "mert_engine.audio.sfx" in yuklu
    assert not yuklu & set(AGIR), sorted(yuklu & set(AGIR))


def test_eski_dis_aktarimlar_calisir():
    import mert_engine
    from mert_engine import MertConfig, MertEngine, VERSION
    from mert_engine.core import register, get, autodiscover  # noqa: F401
    from mert_engine.audio import synthesize, sync  # noqa: F401
    from mert_engine.color import grade, PROFILES  # noqa: F401
    assert MertEngine.__name__ == "MertEngine" and MertConfig.__name__ == "MertConfig" and VERSION
    assert {"MertEngine", "MertConfig"} <= set(dir(mert_engine))


def test_bilinmeyen_ad_attributeerror():
    import pytest
    import mert_engine.qc as qc
    with pytest.raises(AttributeError):
        qc.yok_boyle_bir_ad  # noqa: B018
