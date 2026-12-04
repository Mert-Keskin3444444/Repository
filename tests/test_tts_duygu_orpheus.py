"""tts_duygu.snac_katmanlari: Orpheus 7'li kare düzeni doğru çözülmeli."""

import importlib.util
import random
from pathlib import Path

import pytest

pytest.importorskip("numpy")
YOL = Path(__file__).resolve().parents[1] / "video" / "runpod" / "tts_duygu.py"


def _yukle():
    spec = importlib.util.spec_from_file_location("tts_duygu", YOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _kodla(l1, l2, l3):
    """unsloth/Canopy Orpheus eğitim kodlaması (tokenise_wav)."""
    tok = []
    for i in range(len(l1)):
        k = [l1[i], l2[2*i], l3[4*i], l3[4*i+1], l2[2*i+1], l3[4*i+2], l3[4*i+3]]
        tok += [128266 + j * 4096 + k[j] for j in range(7)]
    return tok


def _rastgele(n, tohum=0):
    r = random.Random(tohum)
    return ([r.randrange(4096) for _ in range(n)], [r.randrange(4096) for _ in range(2*n)],
            [r.randrange(4096) for _ in range(4*n)])


def test_gidis_donus_tum_kareler():
    m = _yukle()
    l1, l2, l3 = _rastgele(25)
    assert m.snac_katmanlari(_kodla(l1, l2, l3) + [128262]) == (l1, l2, l3)


def test_eksik_token_sonraki_kareleri_kaydirmaz():
    m = _yukle()
    l1, l2, l3 = _rastgele(10, 1)
    tok = _kodla(l1, l2, l3)
    del tok[7 * 4 + 3]  # 5. karenin bir tokeni kayıp
    a1, a2, a3 = m.snac_katmanlari(tok)
    assert a1 == l1[:4] + l1[5:]
    assert a2 == l2[:8] + l2[10:]
    assert a3 == l3[:16] + l3[20:]


def test_runner_paylasilan_cozucuyu_kullanir(tmp_path, monkeypatch):
    m = _yukle()
    monkeypatch.setattr(m.os.path, "abspath", lambda p: str(tmp_path / "tts_duygu.py"))
    kod = Path(m._orpheus_runner_olustur()).read_text(encoding="utf-8")
    assert "from tts_duygu import snac_katmanlari" in kod
    assert "OFF1 = 128266 + 4096" not in kod


def test_runner_atomik_yazilir_gecici_dosya_kalmaz(tmp_path, monkeypatch):
    m = _yukle()
    monkeypatch.setattr(m.os.path, "abspath", lambda p: str(tmp_path / "tts_duygu.py"))
    (tmp_path / "_orpheus_runner.py").write_text("ESKI")
    yol = m._orpheus_runner_olustur()
    assert "ESKI" not in Path(yol).read_text(encoding="utf-8")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["_orpheus_runner.py"]
