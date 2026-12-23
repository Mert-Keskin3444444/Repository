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


@pytest.mark.parametrize("ek,riskli", [
    ("subject: audiobook, fiction", True), ("A vinyl rip of the record", True), ("harsh noise wall", True),
    ("featuring Some Artist", True), ("© 2020 Label, all rights reserved", True),
    ("field recording of a forest", True), ("An ambient piano piece I composed.", False)])
def test_riskli_mi_aciklama_ve_subject_taranir(tp, ek, riskli):
    assert tp.riskli_mi("Parca", "Besteci", ek) is riskli


def test_riskli_koleksiyon_ve_sure_adayken_elenir(tp, monkeypatch, tmp_path):
    def istek(url, basliklar=None, bayt=False, deneme=4):
        if "advancedsearch" in url:
            return {"response": {"docs": [{"identifier": "kitap"}, {"identifier": "uzun"}, {"identifier": "tamam"}]}}
        kimlik = url.rsplit("/", 1)[-1]
        z = "http://creativecommons.org/publicdomain/zero/1.0/"
        if kimlik == "kitap":
            return {"metadata": {"title": "T", "creator": "C", "licenseurl": z, "collection": ["librivoxaudio"]},
                    "files": [{"name": "a.mp3", "size": 1000, "length": "120"}]}
        if kimlik == "uzun":
            return {"metadata": {"title": "T", "creator": "C", "licenseurl": z},
                    "files": [{"name": "a.mp3", "size": 1000, "length": "5000"}, {"name": "b.mp3", "size": 1000, "length": "90"}]}
        return {"metadata": {"title": "Sakin", "creator": "C", "licenseurl": z, "description": "Kendi bestem.",
                             "subject": ["ambient"]}, "files": [{"name": "a.mp3", "size": 1000, "length": "200"}]}
    monkeypatch.setattr(tp.sfx_topla, "_istek", istek)
    ids = [a["id"] for a in tp.archive_ara("ambient", 5, _Fren())]
    assert "archive:kitap:a.mp3" not in ids and "archive:uzun:a.mp3" not in ids   # koleksiyon / 5000 sn
    assert "archive:uzun:b.mp3" in ids and "archive:tamam:a.mp3" in ids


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


def test_oga_sayfa_yalniz_acik_cc0(tp):
    cc0 = ("<title>Calm Pad | OpenGameArt.org</title><a class=\"username\" href=\"/u/x\">Besteci</a>"
           "<div class='license-name'>CC0</div><a href=\"https://opengameart.org/sites/default/files/a_0.ogg\">")
    assert tp.oga_sayfa_coz(cc0) == ("Calm Pad", "Besteci", ["https://opengameart.org/sites/default/files/a_0.ogg"])
    cc_by = cc0.replace("CC0", "CC-BY-SA 4.0")
    assert tp.oga_sayfa_coz(cc_by) is None


def test_efekt_toplayici_yalniz_lisans_alanindaki_cc0a_guvenir(monkeypatch):
    import topla as sfx
    dosya = '<a href="https://opengameart.org/sites/default/files/ses.wav">'
    sayfa = {"a": "<div class='license-name'>CC0</div>" + dosya,
             "b": "<div class='license-name'>CC-BY 3.0</div><p>CC0 değildir</p>" + dosya}
    monkeypatch.setattr(sfx, "_istek", lambda url, **_: sayfa[url].encode())
    assert sfx.opengameart_dosyalari("a", _Fren()) == ["https://opengameart.org/sites/default/files/ses.wav"]
    assert sfx.opengameart_dosyalari("b", _Fren()) == []
