"""Müzik toplayıcı: yalnız açık CC0, riskli kayıt (kapak/remiks/yapay zekâ/konuşma) elenir, insan onayı olmadan inmez."""
import importlib.util
import json
import pathlib
import sys

import pytest

KOK = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "tools" / "ses_kutuphanesi"))


@pytest.fixture
def tp(monkeypatch):
    spec = importlib.util.spec_from_file_location("muzik_topla", KOK / "tools" / "muzik_kutuphanesi" / "topla.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class _Fren:
    def bekle(self):
        pass


def test_cc0_yalniz_acik_beyan(tp):
    assert tp.cc0_acik_mi("http://creativecommons.org/publicdomain/zero/1.0/")
    assert tp.cc0_acik_mi("CC0") and tp.cc0_acik_mi("cc0-1.0")
    assert not tp.cc0_acik_mi("http://creativecommons.org/publicdomain/mark/1.0/")     # PDM müzikte yok
    assert not tp.cc0_acik_mi("public domain") and not tp.cc0_acik_mi("CC-BY-4.0") and not tp.cc0_acik_mi("")


@pytest.mark.parametrize("ad,yaratici,riskli", [
    ("Bohemian Rhapsody Queen in Bossa Nova style reimagined by AI", "x", True),
    ("Jessica playful bright warm", "ElevenLabs", True),
    ("Song cover", "someone", True),
    ("Calm Piano", "", True),                      # yaratıcı belirtilmemiş: denetlenemez
    ("Calm Piano", "Kendi Besteci", False),
])
def test_riskli_mi(tp, ad, yaratici, riskli):
    assert tp.riskli_mi(ad, yaratici) is riskli


def _sahte_istek(tp, monkeypatch):
    def istek(url, basliklar=None, bayt=False, deneme=4):
        if "advancedsearch" in url:
            return {"response": {"docs": [{"identifier": "iyi"}, {"identifier": "kapak"}, {"identifier": "lisanssiz"}]}}
        kimlik = url.rsplit("/", 1)[-1]
        meta = {"iyi": ("Sakin Parca", "Besteci A", "http://creativecommons.org/publicdomain/zero/1.0/"),
                "kapak": ("Pop Song cover", "B", "http://creativecommons.org/publicdomain/zero/1.0/"),
                "lisanssiz": ("Parca", "C", "http://creativecommons.org/licenses/by/4.0/")}[kimlik]
        return {"metadata": {"title": meta[0], "creator": meta[1], "licenseurl": meta[2]},
                "files": [{"name": "a.mp3", "size": 5000000}, {"name": "a.flac", "size": 30000000}]}
    monkeypatch.setattr(tp.sfx_topla, "_istek", istek)


def test_aday_listesi_riskli_ve_lisanssizi_eler_formati_tekillestirir(tp, monkeypatch, tmp_path):
    _sahte_istek(tp, monkeypatch)
    adaylar = tp.topla(str(tmp_path), "archive", 5, kuru=True, yalniz=["sakin_ambiyans"], fren=_Fren())
    assert [a["id"] for a in adaylar] == ["archive:iyi:a.mp3"]       # kapak/lisanssız elendi, flac kopyası yok
    assert json.loads((tmp_path / "aday_listesi.json").read_text())[0]["yaratici"] == "Besteci A"
    assert not (tmp_path / "katalog.json").exists()                  # kuru: hiçbir şey inmez/yazılmaz


def test_onay_olmadan_inmez_onayla_yalniz_onaylanan_iner(tp, monkeypatch, tmp_path):
    _sahte_istek(tp, monkeypatch)
    inen = []
    sahte_indir = lambda url, hedef, ham: inen.append(url) or 42.0
    k = tp.topla(str(tmp_path), "archive", 5, yalniz=["sakin_ambiyans"], fren=_Fren(), indir=sahte_indir, onayli=set())
    assert inen == [] and k == []
    k = tp.topla(str(tmp_path), "archive", 5, yalniz=["sakin_ambiyans"], fren=_Fren(), indir=sahte_indir,
                 onayli={"archive:iyi:a.mp3"})
    assert len(inen) == 1 and k[0]["lisans"] == "CC0-1.0" and k[0]["kaynak_url"] and k[0]["id"] == "archive:iyi:a.mp3"
    assert k[0]["tur"] == "sakin_ambiyans" and k[0]["sure"] == 42.0


def test_cli_onaysiz_indirme_reddeder(tp, tmp_path):
    with pytest.raises(SystemExit) as e:
        tp.main(["--cikti", str(tmp_path), "--kaynak", "archive"])
    assert "--onay" in str(e.value)
