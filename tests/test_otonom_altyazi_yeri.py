"""Altyazının yeri (otonom_altyazi_yeri): yazı yüzün, hayvanın ve ana eşyanın üstüne gelmez, çekim içinde yerinden oynamaz."""
import json
import os
import re
import sys
import threading

import pytest

KOK = os.path.join(os.path.dirname(__file__), "..", "video")
sys.path[:0] = [KOK, os.path.join(KOK, "runpod")]

import otonom_altyazi as a  # noqa: E402
import otonom_altyazi_yeri as y  # noqa: E402

YAZI = (.45, .093)          # iki satırlık yazının eni ve boyu
SEPET = [y.AGIRLIK["esya"], .3, .6, .6, .76]
KITAP = [y.AGIRLIK["esya"], .3, .42, .6, .6]     # göğüs hizasında: ilk çekimde eski yer daha iyi
YUZ = [y.AGIRLIK["yuz"], .35, .1, .65, .35]


def _kareler(t0, t1, *kutular):
    return [(t0 + .5 + i, list(kutular)) for i in range(round(t1 - t0))]


def _yazilar(*baslar):
    return [(t, t + 1, *YAZI) for t in baslar]


def _ustunde(alt, kutu):
    return 1 - alt - YAZI[1] < kutu[4] and 1 - alt > kutu[2] and (1 - YAZI[0]) / 2 < kutu[3] and (1 + YAZI[0]) / 2 > kutu[1]


def test_yazi_sepetin_ve_yuzun_ustune_gelmez_yerinde_de_oynamaz():
    yer = y.sec(_yazilar(.5, 1.5, 3), _kareler(0, 5, YUZ, SEPET), [], 5)
    assert len(set(yer)) == 1 and not _ustunde(yer[0], SEPET) and not _ustunde(yer[0], YUZ)


@pytest.mark.parametrize("kutular", [[], _kareler(0, 5), _kareler(0, 5, YUZ), _kareler(0, 5, [.8, .1, .6, .3, .7])])
def test_orttugu_bir_sey_yoksa_yazi_eski_yerinde_kalir(kutular):
    assert y.sec(_yazilar(1, 3), kutular, [], 5) == [y.VARSAYILAN] * 2


def test_yer_yalniz_kesmede_degisir():
    kutular = _kareler(0, 5, YUZ, KITAP) + _kareler(5, 10, YUZ, SEPET)
    ilk, orta, son = y.sec(_yazilar(1, 6, 8), kutular, [5], 10)
    assert ilk == y.VARSAYILAN and orta == son and not _ustunde(son, SEPET)
    # Kesmeyi az geçen yazı çoğunun durduğu çekimdendir
    assert y.sec([(4, 5.2, *YAZI), (5.2, 6, *YAZI)], kutular, [5], 10)[0] == y.VARSAYILAN


def test_yazi_bosuna_ziplamaz():
    """Yeni yer önceki çekimde de bir şey örtmüyorsa film boyunca orada durur."""
    yer = y.sec(_yazilar(1, 6, 11), _kareler(0, 5, YUZ) + _kareler(5, 10, YUZ, SEPET) + _kareler(10, 15, YUZ), [5, 10], 15)
    assert len(set(yer)) == 1 and not _ustunde(yer[0], SEPET)


def test_her_yer_doluysa_yuz_acik_kalir():
    yer = y.sec(_yazilar(1), _kareler(0, 5, YUZ, [y.AGIRLIK["el"], .2, .38, .8, .8]), [], 5)[0]
    assert not _ustunde(yer, YUZ)


def test_yazi_uygulamanin_dugmelerine_girmez():
    dolu = _kareler(0, 5, [3.0, 0, .2, 1, .8])
    yer = y.sec([(1, 2, .45, .2)], dolu, [], 5)[0]
    assert .27 <= yer and 1 - yer - .2 >= y.TEPE


def test_etiket_varken_yazi_onun_ustune_cikmaz():
    kutular = _kareler(0, 5, [3.0, .2, .36, .8, .6], [3.0, .2, .6, .8, .78])         # orta dolu: en ucuz yer yukarısı
    tepe = lambda t, k: 1 - y.sec(_yazilar(t), k, [], 5)[0] - YAZI[1]
    assert tepe(3.5, kutular) + YAZI[1] <= .36
    assert tepe(3.5, y.etiketle(kutular, 2.6, None)) >= .22
    assert tepe(.5, y.etiketle(kutular, None, (0, 3.2))) >= .33


def test_bulunanlar():
    bulunan = [(.6, [100, 200, 200, 350], "a face"), (.3, [40, 100, 520, 950], "a face"), (.6, [170, 580, 260, 710], "basket"), (.4, [175, 575, 265, 715], "woven basket"),
               (.5, [300, 500, 380, 600], "hand"), (.5, [290, 480, 420, 690], "hand"), (.7, [300, 600, 500, 940], "a an animal"),
               (.5, [320, 610, 420, 700], "an animal head"), (.22, [0, 0, 90, 90], "basket"), (.5, [0, 0, 90, 90], "a")]
    out = y.onemliler(bulunan, 540, 960, ["woven basket"])
    assert sorted(x[0] for x in out) == sorted(y.AGIRLIK[t] for t in ("yuz", "esya", "el", "hayvan_basi"))
    assert out[0][1:] == [round(x, 4) for x in (100 / 540, 200 / 960, 200 / 540, 350 / 960)]


def test_esya_adi_metindeki_ana_esyadir():
    sahneler = ["A man in a garden. Key object: the soaked cloth, a damp gray cloth, folded. He holds it.", "A man in a garden. He smiles."]
    import otonom_kareler as k
    asil, k.nesne_ayir = k.nesne_ayir, lambda s: (s, ["the soaked cloth, a damp gray cloth", "", "a bell, small"])
    try:
        assert y.esya_adlari(sahneler) == ["soaked cloth", "bell"]
    finally:
        k.nesne_ayir = asil
    assert y.soru(["bell"]).endswith("an animal. bell.")


def test_her_cekimin_karesine_bakilir():
    t = y.anlar([5.0, 6.7, 8.5, 10.0], 15.0)
    assert all(sum(x < z < w for z in t) >= 2 for x, w in y.cekimler([5.0, 6.7, 8.5, 10.0], 15.0)) and 13 <= len(t) <= 18
    assert len(y.anlar([i * 5 for i in range(1, 24)], 120)) <= y.EN_COK_KARE + 24


def test_sonu_basta_gosteren_acilista_kutular_da_kayar():
    assert y.kaydir([(1.0, "a"), (8.5, "b"), (11.0, "c")], 8.0, 2.0) == [(.5, "b"), (3.0, "a"), (10.5, "b"), (13.0, "c")]


def _satirlar(yol):
    return [x for x in open(yol, encoding="utf-8") if x.startswith("Dialogue: 1,")]


def test_secilen_yer_altyazi_dosyasina_yazilir(tmp_path):
    soz = [(.5, .9, "Ahmet"), (.9, 1.3, "bahçede"), (1.3, 2, "örüyor!"), (6, 6.4, "Sepet"), (6.4, 7, "bitti.")]
    yol, kutular = str(tmp_path / "x.ass"), _kareler(0, 5, YUZ, KITAP) + _kareler(5, 10, YUZ, SEPET)
    assert a.yaz(soz, 1080, 1920, "", 10, yol, kesmeler=[5], kutular=kutular) == "1/2 yazı görüntüyü örtmesin diye kaydı"
    pay = [int(re.match(r"Dialogue: 1,[^,]*,[^,]*,Alt,,0,0,(\d+),,", x)[1]) for x in _satirlar(yol)]
    assert pay[:3] == [0] * 3 and len(set(pay[3:])) == 1 and pay[3] > .27 * 1920
    # Ölçüm yoksa ve yatay videoda dosya eskisiyle aynı
    for w, h in ((1080, 1920), (1920, 1080)):
        assert a.yaz(soz, w, h, "", 10, yol, kesmeler=[5], kutular=kutular if w > h else ()) == ""
        assert all(",Alt,,0,0,0,," in x for x in _satirlar(yol))


def test_olcum_bir_kez_yapilir_sonucu_son_kurgu_alir(tmp_path, monkeypatch):
    monkeypatch.setattr(y, "esya_adlari", lambda s: ["basket"])
    monkeypatch.setattr(y, "GORSEL_ENV", str(tmp_path))
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "python").write_text("")
    cagri = []

    def calistir(komut, sure, ortam):
        is_ = json.loads(open(komut[komut.index("--is") + 1], encoding="utf-8").read())
        cagri.append((is_, ortam))
        with open(komut[komut.index("--sonuc") + 1], "w", encoding="utf-8") as f:
            json.dump([[t, [SEPET]] for t in is_["anlar"]], f)
        return 0, ""
    film = str(tmp_path / "birlesik.mp4")
    y.onden_olc(film, ["..."], [5.0], 10.0, str(tmp_path), calistir)
    out = y.kutular(film, ["..."], [5.0], 10.0, str(tmp_path), calistir)
    assert len(cagri) == 1 and cagri[0][0]["esyalar"] == ["basket"] and cagri[0][1]["CUDA_VISIBLE_DEVICES"] == ""
    assert [t for t, _ in out] == y.anlar([5.0], 10.0) and out[0][1] == [SEPET]


@pytest.mark.parametrize("sonuc", [(1, "CUDA"), RuntimeError("bozuk")])
def test_olculemezse_video_durmaz(tmp_path, monkeypatch, sonuc):
    monkeypatch.setattr(y, "esya_adlari", lambda s: [])
    monkeypatch.setattr(y, "GORSEL_ENV", str(tmp_path))
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "python").write_text("")

    def calistir(*_):
        if isinstance(sonuc, Exception):
            raise sonuc
        return sonuc
    assert y.kutular("yok.mp4", ["..."], [], 5.0, str(tmp_path), calistir) == []
    monkeypatch.setattr(y, "GORSEL_ENV", str(tmp_path / "yok"))
    assert y.kutular("baska.mp4", ["..."], [], 5.0, str(tmp_path), calistir) == []


def test_geciken_olcum_son_kurguyu_bekletmez(tmp_path, monkeypatch):
    bitir = threading.Event()
    monkeypatch.setattr(y, "esya_adlari", lambda s: [])
    monkeypatch.setattr(y, "_olc", lambda *_: bitir.wait(20) and [(1.0, [SEPET])])
    monkeypatch.setattr(y, "BEKLE", .05)
    try:
        y.onden_olc("gec.mp4", ["..."], [], 5.0, str(tmp_path), None)
        assert y.kutular("gec.mp4", ["..."], [], 5.0, str(tmp_path), None) == []
    finally:
        bitir.set()
    monkeypatch.setattr(y, "BEKLE", 20)
    assert y.kutular("gec.mp4", ["..."], [], 5.0, str(tmp_path), None) == [(1.0, [SEPET])]


def test_son_kurgu_olculen_yerleri_altyaziya_verir(tmp_path, monkeypatch):
    import otonom_uretim as u
    istenen, notlar = [], []
    monkeypatch.setattr(u.oa, "miks_yaz", lambda *_: "miks")
    monkeypatch.setattr(u, "son_kodla", lambda *_: (True, ""))
    monkeypatch.setattr(u, "kesme_anlari", lambda *_: [5.0])
    monkeypatch.setattr(u.yazi_yeri, "kutular", lambda video, sahneler, kesmeler, sure, *_: istenen.append((video, kesmeler, sure)) or _kareler(0, 5, YUZ, KITAP) + _kareler(5, 10, YUZ, SEPET))
    k = u.Kurgu(str(tmp_path), "g.mp4", "b.mp4", "A man. ||| A man.", 2, ["a.mp4", "b.mp4"], ["Ahmet bahçede örüyor!", "Sepet artık bitti!"], [.5, 5.5], 1.0, "1080p",
                (1080, 1920), "duygu", "erkek", 1, "klasik", "&H00FFFF&", "", None, [], None)
    olculen = [[[0, .4], [.4, .9], [.9, 1.6]]] * 2
    kur = lambda k: u.kurgula(k, [(0, "a.wav", 2.0), (1, "b.wav", 2.0)], k.metinler, u.oa.Yerlesim(k.baslar, 1.0, 1.0, 0.0, 10.0), lambda: olculen, str(tmp_path / "o.mp4"), None, notlar)
    assert kur(k) and istenen == [("b.mp4", [5.0], 10.0)] and "altyazı: klasik, 1/2 yazı görüntüyü örtmesin diye kaydı" in notlar
    pay = [int(x.split(",")[7]) for x in _satirlar(str(tmp_path / "ustyazi.ass"))]
    assert pay[:3] == [0] * 3 and pay[3] > .27 * 1920
    # Yatay videoda yazı alttadır, ölçülmez
    assert kur(k._replace(boyut=(1920, 1080))) and len(istenen) == 1 and notlar[-1] == "altyazı: klasik"
