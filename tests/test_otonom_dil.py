"""İngilizce sesli sürüm (otonom_dil.py): aynı görüntü, İngilizce anlatım, altyazı ve kapak; Türkçe videoya ve kuyruğa dokunmaz."""
import json
import os
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod"), str(KOK / "tests")]

import otonom_altyazi as oy  # noqa: E402
import otonom_audio as oa  # noqa: E402
import otonom_dil as dil  # noqa: E402
import otonom_hizala as hz  # noqa: E402
import otonom_uretim as u  # noqa: E402
import paylasim_gonder as p  # noqa: E402
from test_otonom_uretim import _calistir  # noqa: E402

METIN = {"baslik": "Fener", "aciklama": "Işık söndü.", "etiketler": ["deniz"], "ilk_yorum": "Sence?", "kapak": "SON IŞIK", "gercekci": True}
EN = {"baslik": "The Lighthouse", "aciklama": "The light went out.", "etiketler": ["sea"], "ilk_yorum": "What would you do?", "kapak": "LAST LIGHT",
      "satirlar": ["The first line isn't long.", "This is the last line."]}
KURGU = u.Kurgu("ara", "g", "b", "a ||| b", 2, [], ["İlk sahne.", "Son sahne."], [0.0, 5.0], 1.0, "720p", (144, 256), "sinematik", "erkek", 1, "parlak",
                "&H00FFFF&", "", None, [], None)


@pytest.fixture
def bot(monkeypatch, tmp_path):
    """Bota giden istekler; yanit: çeviri isteğinin yanıtı."""
    durum = {"giden": [], "yanit": {"ok": True, "metin": EN}}

    def _bota(veri, sure):
        durum["giden"].append(veri)
        return {"ok": True} if "sonuc" in veri else durum["yanit"]
    monkeypatch.setattr(dil, "_bota", _bota)
    monkeypatch.setattr(p, "SIRA", str(tmp_path / "sira"))
    monkeypatch.setattr(p, "arkada_gonder", lambda: durum["giden"].append("yolla"))
    return durum


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_ayni_goruntuden_ingilizce_surum_cikar(tmp_path, monkeypatch, bot):
    isler, sesler, gercek = [], [], _calistir([3.0, 3.4])

    def calistir(cmd, sure, ortam=None):
        if "otonom_render.py" in cmd[1] or "otonom_tts.py" in cmd[1]:
            isler.append(os.path.basename(cmd[1]))
        if "otonom_tts.py" in cmd[1]:
            sesler.append(json.loads(Path(cmd[cmd.index("--is") + 1]).read_text(encoding="utf-8")))
        return gercek(cmd, sure, ortam)
    monkeypatch.setattr(u, "_buyutme_sapmasi", lambda *a: (0, ""))
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u, "GPU_PYTHONLARI", ())
    monkeypatch.setattr(oa, "VOXCPM_PY", sys.executable)
    monkeypatch.setattr(u, "hedef_boyut", lambda coz, dikey: (144, 256))
    hizalar, hizala = [], u.kelime_hizalari
    monkeypatch.setattr(u, "kelime_hizalari", lambda *a: hizalar.append(a[5:]) or hizala(*a))
    kapaklar, uret = [], u.otonom_kapak.uret
    monkeypatch.setattr(u.otonom_kapak, "uret", lambda v, yazi, c, renk, rozet, **k: kapaklar.append((yazi, rozet, k["dil"])) or uret(v, yazi, c, renk, rozet, **k))
    s = u.uret_video("42", "a ||| b", "İlk sahne. ||| Son sahne.", 10, "720p60", "oto", True, "Deniz", sys.executable, calistir, lambda _: None,
                     kapak="Son Işık", dizi={"id": "d1", "bolum": 2}, kurgu_kalsin=True)
    tr = Path(s["yol"])
    once = {y.name: y.read_bytes() for y in tmp_path.glob("otonom_42*")}
    assert os.path.isdir(s["kurgu"].klasor)
    dil.surum_yap({"id": "42"}, METIN, s["kurgu"], True, "VID", None, calistir, time.time() + 9999)
    en = tmp_path / "en_42_720p60.mp4"
    assert en.is_file() and tr.name == "otonom_42_720p60.mp4", bot["giden"]
    assert {y.name: y.read_bytes() for y in tmp_path.glob("otonom_42*")} == once, "Türkçe video değişmez"
    assert isler == ["otonom_render.py", "otonom_tts.py", "otonom_tts.py"], "görüntü ikinci kez çizilmez"
    tr_ses, en_ses = sesler
    assert ("dil" in tr_ses, en_ses["dil"], hizalar) == (False, "en", [(), ("en",)])
    assert [x["metin"] for x in en_ses["satirlar"]] == EN["satirlar"] and en_ses["kayit"] == tr_ses["kayit"] and en_ses["kayit_sozu"] == tr_ses["kayit_sozu"]
    assert not {x["out"] for x in en_ses["satirlar"]} & {x["out"] for x in tr_ses["satirlar"]}
    srt = Path(f"{en}.srt").read_text(encoding="utf-8")
    assert "isn't" in srt and "sahne" not in srt
    assert kapaklar == [("Son Işık", "2. Bölüm", "tr"), ("LAST LIGHT", "Part 2", "en")] and Path(f"{en}.kapak.jpg").is_file()
    a, b = u.olc(str(tr)), u.olc(str(en))
    assert (a["w"], a["h"], a["fps"]) == (b["w"], b["h"], b["fps"]) and abs(a["sure"] - b["sure"]) < .2
    istek, _, bitti = bot["giden"]
    assert istek["satirlar"] == ["İlk sahne.", "Son sahne."] and istek["sahne_sn"] == 5 and istek["baslik"] == "Fener" and "gercekci" not in istek
    assert bitti["sonuc"]["baslik"] == "Fener" and bitti["sonuc"]["sn"] >= 0 and "neden" not in bitti["sonuc"]
    kayit = json.loads((tmp_path / "sira" / "42-en.json").read_text(encoding="utf-8"))
    assert kayit["video"] == str(en) and {k: kayit["bilgi"][k] for k in ("is", "dil", "asil", "youtube", "baslik", "gercekci")} == {
        "is": "42-en", "dil": "en", "asil": "42", "youtube": "VID", "baslik": "The Lighthouse", "gercekci": True}
    dil.sil(s["kurgu"])
    assert not os.path.isdir(s["kurgu"].klasor)


@pytest.mark.parametrize("yanit,neden", [
    ({"ok": False, "hata": "yapay zekâ sözleri çeviremedi"}, "yapay zekâ sözleri çeviremedi"),
    ({"ok": True, "metin": {**EN, "satirlar": EN["satirlar"][:1]}}, "çeviri eksik geldi"),
    ({"ok": True, "metin": {**EN, "kapak": ""}}, "çeviri eksik geldi"),
    ({}, "çeviri eksik geldi"),
])
def test_ceviri_gelmezse_surum_atlanir_nedeni_bota_yazilir(bot, yanit, neden, capsys):
    bot["yanit"] = yanit
    dil.surum_yap({"id": "42"}, METIN, KURGU, True, "VID", None, None, time.time() + 9999)
    assert bot["giden"][-1] == {"sonuc": {"baslik": "Fener", "neden": neden}} and "yolla" not in bot["giden"] and not os.path.exists(p.SIRA)
    assert neden in capsys.readouterr().out


def test_vakit_kalmadiysa_baslanmaz_hata_disari_cikmaz(bot, monkeypatch):
    dil.surum_yap({"id": "42"}, METIN, KURGU, True, "VID", None, None, time.time() + dil.EN_AZ_KALAN - 5)
    assert len(bot["giden"]) == 1 and "süre sınırına" in bot["giden"][0]["sonuc"]["neden"]
    monkeypatch.setattr(dil, "_bota", lambda *a: (_ for _ in ()).throw(OSError("ağ yok")))
    dil.surum_yap({"id": "42"}, METIN, KURGU, True, "VID", None, None, time.time() + 9999)


def test_sigmayan_anlatim_yayinlanmaz(bot, monkeypatch, tmp_path):
    kurgu = KURGU._replace(klasor=str(tmp_path))
    monkeypatch.setattr(oa, "seslendirme_hazirla", lambda *a: ([(0, "a", 7.0), (1, "b", 7.0)], []))
    dil.surum_yap({"id": "42"}, METIN, kurgu, True, "VID", None, None, time.time() + 9999)
    assert "sığmadı" in bot["giden"][-1]["sonuc"]["neden"]


def test_istenmeyen_ve_konusmali_videoda_yapilmaz():
    assert dil.istenir("en", {"konusanlar": [None, None]}) and dil.istenir("en", {})
    assert not dil.istenir("", {}) and not dil.istenir("en", {"konusanlar": [None, {"ad": "Can"}]})
    assert not dil.istenir("en", {"secim": {"seri": "s"}}) and not dil.istenir("en", {"bolumler": ["a"]})


def test_ikinci_okuma_gorsele_uydurulur():
    yer = oa.yerlesim_uydur([0, 5], [3, 3], 10, 1.0)
    assert (yer.tempo, yer.uzatma, yer.kuyruk, yer.sure) == (1.0, 1.0, 0.0, 10) and yer.baslar[1] == pytest.approx(5 - oa.KESME_PAY)
    yer = oa.yerlesim_uydur([0, 5], [4.6, 4.6], 10, 1.03)
    assert yer.tempo > 1 and yer.uzatma == 1.03 and yer.kuyruk == 0 and yer.sure == pytest.approx(10.3)
    yer = oa.yerlesim_uydur([0, 5], [6, 6], 10, 1.0)
    assert yer.kuyruk > dil.EN_COK_BEKLEME and yer.sure == pytest.approx(10 + yer.kuyruk)


def test_ingilizce_harf_kurallari():
    assert oy.buyut("silent night", "en") == "SILENT NIGHT" and oy.buyut("gizli iz") == "GİZLİ İZ"
    assert hz.okunuslar("It's “him,” I’m sure.", "en") == ["IT'S", "HIM", "I'M", "SURE"]
    sozluk = {"<pad>": 0, "|": 1, "H": 2, "I": 3}
    olasilik = np.log(np.full((12, 4), .01))
    for t, k in enumerate([0, 2, 2, 3, 0, 1, 1, 2, 3, 3, 0, 0]):
        olasilik[t, k] = np.log(.97)
    assert [[round(x, 2) for x in k] for k in hz.kelime_anlari(olasilik, "hi, hi", sozluk, 0, .1, "en")] == [[.04, .4], [.64, 1.0]]
    kelimeler = [(i * .3, i * .3 + .28, k) for i, k in enumerate("She walked into the old house and saw a light.".split())]
    for g in oy.gruplar(kelimeler, 4, dil="en"):
        assert g[-1][2] not in ("into", "the", "and", "a"), "ekran edat ya da tanımlıkla bitmez"
