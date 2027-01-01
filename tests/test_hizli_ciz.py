"""En hızlı yerin yeniden çizimi: hızlı yer bulunur, net örnek seçilir, bozuk çizim videoya girmez."""
import json
import re
import sys
import types
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))
import hizli_ciz as h

W, H, KUTU = 240, 416, 64          # 468x832'nin yarısı: sınırlar kareyle küçülür


def _sahne(hizlar, kamera=0, tohum=0):
    """Desenli zeminde kareden kareye verilen piksel kadar sağa kayan desenli kutu; hızlı karede yatay bulanık."""
    r = np.random.default_rng(tohum)
    desen = lambda y, x, s, a, u: cv2.normalize(cv2.GaussianBlur(r.random((y, x)), (0, 0), s), None, a, u, cv2.NORM_MINMAX).astype(np.uint8)
    zemin = cv2.merge([desen(H, W * 6, 14, 60, 110)] * 3)
    kutu, kareler, x = cv2.merge([desen(KUTU, KUTU, 5, 60, 140) + desen(KUTU, KUTU, 0.8, 40, 110)] * 3), [], 10
    for i, v in enumerate(hizlar):
        k, x = zemin[:, kamera * i:kamera * i + W].copy(), x + v
        parca = cv2.blur(kutu, (max(1, v), 1)) if v else kutu
        k[180:180 + KUTU, x:x + KUTU] = parca
        kareler.append(k)
    return kareler


HAREKET = [0] * 8 + [10] * 12 + [0] * 8


def test_hizli_yeri_bulur_ve_net_kareyi_ornek_secer():
    p, = h.sahne_plani(_sahne(HAREKET))
    ilk, son = p["ilk"], p["ilk"] + len(p["yol"])
    assert 5 <= ilk <= 8 and 19 <= son <= 23
    for i, (x, y) in zip(range(ilk, son), p["yol"]):        # pencere kutuyu izler
        kutu = 10 + sum(HAREKET[:i + 1])
        assert x <= kutu + 8 and kutu + KUTU <= x + p["boy"] + 8 and y <= 180 and y + p["boy"] >= 180 + KUTU
    assert len(p["ornekler"]) == -(-len(p["yol"]) // 3)
    for kare, x, y in p["ornekler"]:
        assert HAREKET[kare] == 0 and not 9 <= kare < 19
        assert 0 <= x <= W - p["boy"] and 0 <= y <= H - p["boy"]


def test_pencere_yuzu_kenarda_birakmaz():
    kare = np.full((H, W, 3), 60, np.uint8)
    kare[100:130, 110:140] = (95, 125, 190)                 # ten: pencerenin (y 100-200) en üstünde
    oynayan = np.ones((2, H // 2, W // 2), bool)
    oynayan[1] = False
    m = h._yuzu_al([kare, kare], oynayan, 0, np.array([[120, 150], [120, 150]]), 100)
    assert 134 <= m[0][1] <= 136 and m[0][0] == 120         # yüz içeride kalacak kadar yukarı, yana değil
    assert list(m[1]) == [120, 150]                         # duran yüz pencereyi çekmez


def test_renk_duzeltmesi_komsu_renge_tasmaz():
    """Düz yayılan düzeltme kırmızı atkının çevresindeki göğü kızartıyordu."""
    eski = np.full((h.BOLME, h.BOLME, 3), (150, 110, 60), np.uint8)
    yeni = eski.copy()
    eski[150:230, 100:280], yeni[150:230, 100:280] = (30, 20, 200), (60, 60, 190)
    renk = lambda g: cv2.cvtColor(g, cv2.COLOR_BGR2YCrCb)[..., 1:].astype(int)
    fark = lambda g, y: np.abs(renk(g)[y] - renk(eski)[y]).mean()
    atki, gok = np.s_[170:210, 120:260], np.s_[120:142, 100:280]
    y = h._rengi_uydur(yeni, eski)
    assert fark(yeni, atki) > 10 and fark(y, atki) < 2 and fark(y, gok) < 2


def test_ornek_yuz_gorununce_yuzun_net_karesine_gecer():
    kareler = _sahne(HAREKET)
    ten = np.array([95, 125, 190]) / 160                    # BGR
    for i in range(14, len(kareler)):                       # kutu hareketin ortasında ten rengi yüzünü döner
        x = 10 + sum(HAREKET[:i + 1])
        yer = kareler[i][180:180 + KUTU, x:x + KUTU]
        yer[:] = (yer * ten).clip(0, 255)
    p = h.sahne_plani(kareler)[0]
    ortalar = [p["ilk"] + min(3 * g + 1, len(p["yol"]) - 1) for g in range(len(p["ornekler"]))]
    assert all((kare >= 14) == (orta >= 14) for orta, (kare, _, _) in zip(ortalar, p["ornekler"]))
    assert {o[0] >= 14 for o in p["ornekler"]} == {True, False}


@pytest.mark.parametrize("kareler", [_sahne([0] * 20), _sahne([1] * 20), _sahne([0] * 20, kamera=12), _sahne([10] * 3)])
def test_duran_yavas_ve_kamerasi_donen_sahneye_dokunulmaz(kareler):
    assert h.sahne_plani(kareler) == []


def test_720p_cizen_motorda_yalniz_cok_hizli_yer_yeniden_cizilir():
    """Cosmos3'te 8-11 piksel giden el ve yüz nettir (31 Aralık, bvjcs0b9): yeniden çizmek onu boşuna değiştirirdi."""
    buyut = lambda kareler: [cv2.resize(k, (720, 1280), interpolation=cv2.INTER_CUBIC) for k in kareler]
    orta, hizli = (_sahne([0] * 8 + [v] * 10 + [0] * 8) for v in (5, 9))        # 468x832'de 10 ve 18 piksel
    assert h.sahne_plani(orta) and h.sahne_plani(hizli)
    assert not h.sahne_plani(buyut(orta)) and h.sahne_plani(buyut(hizli))


def test_kamera_savrulurken_yalniz_ten_cizilir():
    """Kamera da akınca karenin yarısından çoğu hızlı sayılıyor, koşan adamın savrulan yumruğu o anda leke kalıyordu."""
    kareler, duran, x = _sahne(HAREKET), _sahne([0] * 28, kamera=12), 10
    for i, v in enumerate(HAREKET):                         # el savrulurken arka plan da akar
        x += v
        el = (kareler[i][180:180 + KUTU, x:x + KUTU] * (np.array([95, 125, 190]) / 160)).clip(0, 255).astype(np.uint8)
        kareler[i] = duran[max(0, min(i, 19) - 7)].copy()
        kareler[i][180:180 + KUTU, x:x + KUTU] = el
    hiz = h._hizlar(h._akislar(kareler)) * 2
    assert (hiz[10:18] > h.HIZ).mean((1, 2)).min() > h.KAMERA
    p, = h.sahne_plani(kareler)
    assert p["ilk"] <= 8 and p["ilk"] + len(p["yol"]) >= 19
    for i, (x, y) in zip(range(p["ilk"], 19), p["yol"]):
        assert x <= 10 + sum(HAREKET[:i + 1]) + 8 <= x + p["boy"]
    for i, m in zip(range(9, 19), h._maskeler(kareler[9:19], [(20, 112)] * 10, 200)):
        el = 10 + sum(HAREKET[:i + 1]) - 20
        assert m[76:124, el + 8:el + KUTU - 8].mean() > 0.9, i
        assert m[16:24, 20:180].max() < 0.1 and m[176:184, 20:180].max() < 0.1, i     # akan arka planın ortasında net pencere yok


def test_net_ornek_yoksa_cizilmez():
    assert h.sahne_plani(_sahne([10] * 14)) == []


def test_uzak_bolum_ornegini_sahnenin_basindan_alir():
    """Koşan adamın son saniyesi: çevresindeki iki buçuk saniyede net kare yok, sahnenin başında (çizilen kare) var."""
    kareler = _sahne([0] * 4 + [10] * 12)
    kareler[4:4] = [cv2.blur(kareler[3], (10, 1))] * 80
    p, = h.sahne_plani(kareler)
    assert p["ilk"] > 80 and {kare for kare, _, _ in p["ornekler"]} == {0}


def test_butun_maske_ust_uste_gelen_cizimleri_birlestirir():
    yama, m = np.zeros((40, 40, 3), np.uint8), np.full((40, 40), .5, np.float32)
    b = h.butun_maske({2: [(0, 0, yama, m), (20, 0, yama, m)]}, 4, 100, 80)
    assert b.shape == (4, 50, 40) and b.dtype == np.uint8 and not b[[0, 1, 3]].any()
    assert [int(b[2, 10, x]) for x in (4, 15, 25, 35)] == [128, 191, 128, 0] and not b[2, 21:].any()


@pytest.fixture
def plan(tmp_path):
    """Plan ve bölmeli resimler, video okumadan: (klasör, kareler, bölüm)."""
    kareler = _sahne(HAREKET)
    yol = tmp_path / "v.avi"
    v = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"FFV1"), 24, (W, H))
    if not v.isOpened():
        pytest.skip("FFV1 yazılamıyor")
    [v.write(k) for k in kareler * 2]
    v.release()
    pytest.importorskip("torch")
    n = h.planla(str(yol), str(tmp_path / "p"), [len(kareler)])
    bolumler = json.loads((tmp_path / "p" / "plan.json").read_text())
    assert len(bolumler) == 2 and n == sum(len(b["yol"]) for b in bolumler)
    assert {b["ilk"] // len(kareler) for b in bolumler} == {0, 1} == {o[0] // len(kareler) for b in bolumler for o in b["ornekler"]}     # örnek kendi sahnesinden
    return tmp_path / "p", kareler * 2, bolumler


def _ciz(klasor, bolumler, degistir=lambda g: g):
    for b in bolumler:
        for ad in b["resimler"]:
            g = cv2.imread(str(klasor / ("g_" + ad)))
            assert g.shape == (2 * h.BOLME, 2 * h.BOLME, 3)
            cv2.imwrite(str(klasor / ("o_" + ad)), degistir(g))


def test_ayni_cizim_kareyi_degistirmez_ve_yalniz_hizli_yere_konur(plan):
    klasor, kareler, bolumler = plan
    _ciz(klasor, bolumler)
    yamalar, atilan = h.yamalar(str(klasor), kareler)
    assert atilan == 0 and set(yamalar) == {b["ilk"] + i for b in bolumler for i in range(len(b["yol"]))}
    for i, y in yamalar.items():
        yeni = h.uygula(kareler[i].copy(), y)
        assert np.abs(yeni.astype(int) - kareler[i]).mean() < 1
        assert (yeni[:80] == kareler[i][:80]).all()         # hareketsiz yer bit bit aynı


def test_modelin_sertlestirdigi_doku_net_ornegin_dokusuna_doner(plan):
    """Model örneği de çizer: örnekte ne kadar sertleştirdiyse öteki bölmelerden o kadar geri alınır."""
    klasor, kareler, bolumler = plan
    sert = lambda g: np.clip(g + 1.5 * (g.astype(np.float32) - cv2.GaussianBlur(g, (0, 0), 2)), 0, 255).astype(np.uint8)
    _ciz(klasor, bolumler, sert)
    yamalar, atilan = h.yamalar(str(klasor), kareler)
    ayrinti = lambda g: np.abs(g - cv2.GaussianBlur(g.astype(np.float32), (0, 0), 1.5)).mean()
    i = bolumler[0]["ilk"] + len(bolumler[0]["yol"]) // 2
    x, y, yama, _ = yamalar[i][0]
    asil = kareler[i][y:y + len(yama), x:x + len(yama)]
    assert atilan == 0 and ayrinti(sert(asil)) > 1.6 * ayrinti(asil) and ayrinti(yama) < 1.25 * ayrinti(asil)


def test_cizim_uclarda_yumusak_girer(plan):
    klasor, kareler, bolumler = plan
    _ciz(klasor, bolumler)
    yamalar, _ = h.yamalar(str(klasor), kareler)
    b = bolumler[0]
    pay = [float(yamalar[b["ilk"] + i][0][3].max()) for i in range(len(b["yol"]))]
    assert pay[0] < 0.4 and pay[-1] < 0.4 and max(pay) > 0.95


@pytest.mark.parametrize("bozuk", [lambda g: 255 - g, lambda g: np.full_like(g, 90), lambda g: np.random.default_rng(1).integers(0, 255, g.shape, np.uint8)])
def test_girdisine_benzemeyen_cizim_atilir(plan, bozuk):
    klasor, kareler, bolumler = plan
    _ciz(klasor, bolumler, bozuk)
    assert h.yamalar(str(klasor), kareler) == ({}, sum(len(b["resimler"]) for b in bolumler))


def test_tutmayan_cizim_yalniz_kendi_karelerini_birakir(plan):
    """31 Aralık'ta tutmayan 5 çizim, bölümleriyle birlikte 141 karenin 67'sini leke bıraktı."""
    klasor, kareler, bolumler = plan
    _ciz(klasor, bolumler)
    b = bolumler[0]
    ad = b["resimler"][2]
    cv2.imwrite(str(klasor / ("o_" + ad)), 255 - cv2.imread(str(klasor / ("g_" + ad))))
    yamalar, atilan = h.yamalar(str(klasor), kareler)
    assert atilan == 1 and set(yamalar) == {x["ilk"] + i for x in bolumler for i in range(len(x["yol"]))} - {b["ilk"] + i for i in (6, 7, 8)}
    pay = {i: float(yamalar[b["ilk"] + i][0][3].max()) for i in (3, 5, 9, 11)}
    assert pay[5] < 0.4 and pay[9] < 0.4 and pay[3] > 0.9 and pay[11] > 0.9         # atılan karelere yumuşak geçilir


def test_bir_an_hizlanan_el_oncesi_ve_sonrasiyla_cizilir():
    """Kalası bırakan elin hızı sınırı iki karede aştı, bölüm üç kareden kısa diye parmakları leke kaldı (31 Aralık, bipddbg3, 4,75. saniye)."""
    p, = h.sahne_plani(_sahne([0] * 20 + [12, 3] + [0] * 20))
    assert p["ilk"] <= 18 and p["ilk"] + len(p["yol"]) >= 23
    assert h.sahne_plani(_sahne([0] * 20 + [4, 4] + [0] * 20)) == []                # yavaş hareketi ağ temizler


def test_olmayan_yuz_getiren_cizim_atilir_ornekteki_yuz_sayilir(plan):
    klasor, kareler, bolumler = plan
    _ciz(klasor, bolumler, lambda g: g // 2 + 60)
    bolme = lambda g, a, c: g[a * h.BOLME:(a + 1) * h.BOLME, c * h.BOLME:(c + 1) * h.BOLME]
    girdiler = [cv2.imread(str(klasor / ("g_" + ad))) for b in bolumler for ad in b["resimler"]]
    yeni = lambda r: not any(np.array_equal(r, bolme(g, a, c)) for g in girdiler for a in (0, 1) for c in (0, 1))
    ornek = lambda r: any(np.array_equal(r, bolme(g, 0, 0)) for g in girdiler)
    assert h.yamalar(str(klasor), kareler, lambda r: int(yeni(r)))[1] == len(girdiler)                # yüz yalnız çizimde
    assert h.yamalar(str(klasor), kareler, lambda r: int(yeni(r) or ornek(r)))[1] == 0          # net örnekte de var


def test_yarim_kalan_cizim_kullanilmaz(plan):
    klasor, kareler, bolumler = plan
    _ciz(klasor, bolumler)
    (klasor / ("o_" + bolumler[0]["resimler"][-1])).unlink()
    yamalar, atilan = h.yamalar(str(klasor), kareler)
    assert atilan == 0 and set(yamalar) == {bolumler[1]["ilk"] + i for i in range(len(bolumler[1]["yol"]))}
    assert h.yamalar(str(klasor / "yok"), kareler) == ({}, 0)


def test_onemli_bolum_ustte_kalir():
    kare, tam = np.zeros((8, 8, 3), np.uint8), np.ones((4, 4), np.float32)
    ilk, sonraki = (0, 0, np.full((4, 4, 3), 200, np.uint8), tam), (2, 0, np.full((4, 4, 3), 50, np.uint8), tam)
    yeni = h.uygula(kare, [ilk, sonraki])
    assert (yeni[:4, :4] == 200).all() and (yeni[:4, 4:6] == 50).all() and not yeni[4:].any()


@pytest.fixture
def cizici(monkeypatch, tmp_path):
    torch = pytest.importorskip("torch")
    say = types.SimpleNamespace(kod=0, resim=0, saat=0.0)

    def kodla(metinler, cihaz):
        say.kod += 1
        return [torch.zeros(1, 2)]

    def ciz(boru, kod, w, yuk, tohum, cihaz, referanslar):
        assert (w, yuk) == (2 * h.BOLME,) * 2 == referanslar[0].size
        say.resim += 1
        say.saat += 10
        return referanslar[0].copy()
    monkeypatch.setitem(sys.modules, "otonom_kareler", types.SimpleNamespace(
        MODEL="m", MODEL_SURUM="1", promptlari_kodla=kodla, cizici_yukle=lambda c: None, ciz=ciz, rengi_koru=lambda yeni, eski: yeni))
    monkeypatch.setenv("MERT_YUZ_KLASOR", str(tmp_path / "loras"))
    monkeypatch.setattr(h.time, "time", lambda: say.saat)
    return say


def test_sure_yetmezse_onemsiz_bolum_butunuyle_atlanir(plan, cizici):
    klasor, _, bolumler = plan
    ilk = len(bolumler[0]["resimler"])
    assert h.ciz(str(klasor), "cpu", 10 * ilk) == (1, 1) and cizici.resim == ilk
    assert all((klasor / ("o_" + ad)).is_file() for ad in bolumler[0]["resimler"])
    assert not any((klasor / ("o_" + ad)).exists() for ad in bolumler[1]["resimler"])
    assert h.ciz(str(klasor), "cpu", 1e6) == (2, 0) and cizici.kod == 2        # iki metnin kodu saklandı, model yeniden yüklenmedi


@pytest.mark.parametrize("tutan,deneme", [("ikinci örnek", 1), ("başka tohum", 2), ("", 2)])
def test_tutmayan_cizim_once_ikinci_ornekle_sonra_baska_tohumla_denenir(plan, cizici, monkeypatch, capsys, tutan, deneme):
    """21:00 videosunda (31 Aralık) 250 çizimin 41'i girdisine benzemediği için atıldı, o eller bulanık kaldı. 1 Ocak 15:00'te ikinci örnek beşin üçünü kurtardı;
    kalan ikisinden biri köpeğin hayalet gibi duran kuyruğuydu."""
    klasor, _, bolumler = plan
    ad, kotu = bolumler[0]["resimler"][0], []
    yedek = np.full((h.BOLME, h.BOLME, 3), (10, 200, 90), np.uint8)
    cv2.imwrite(str(klasor / ("y_" + ad)), yedek)
    kare, duz = sys.modules["otonom_kareler"], sys.modules["otonom_kareler"].ciz
    ilk_girdi = cv2.imread(str(klasor / ("g_" + ad)))

    def ciz(boru, kod, w, yuk, tohum, cihaz, referanslar):
        o = duz(boru, kod, w, yuk, tohum, cihaz, referanslar)
        ikinci = np.asarray(referanslar[0])[5, 5].tolist() == [90, 200, 10]
        if not kotu or ikinci and tutan != "ikinci örnek" or tohum == 8 and not tutan:
            kotu.append(1)
            return o.rotate(180)
        return o
    monkeypatch.setattr(h, "_sinir", lambda g: 1.0)
    monkeypatch.setattr(kare, "ciz", ciz)
    toplam = sum(len(b["resimler"]) for b in bolumler)
    assert h.ciz(str(klasor), "cpu", 1e6) == (2, 0) and cizici.resim == toplam + deneme
    yazi = capsys.readouterr().out
    assert f"{ad} ikinci örnekle yeniden çizildi" in yazi and (f"{ad} başka tohumla yeniden çizildi" in yazi) == (deneme == 2)
    g, o = (cv2.imread(str(klasor / (on + ad))) for on in ("g_", "o_"))
    assert (g[:h.BOLME, :h.BOLME] == (yedek if tutan == "ikinci örnek" else ilk_girdi[:h.BOLME, :h.BOLME])).all()
    assert (g[h.BOLME:] == ilk_girdi[h.BOLME:]).all() and (h.uyum(o[h.BOLME:], g[h.BOLME:]) > h.UYUM) == bool(tutan)
    levha = klasor / ("hizli_" + ad)                # yalnız bulanık kalan yerin resimleri arşive gider: girdi ve üç çizim
    assert levha.exists() != bool(tutan) and (tutan or cv2.imread(str(levha)).shape == (8 * h.BOLME, 2 * h.BOLME, 3))


@pytest.mark.parametrize("tutan,deneme", [("bölmeler ayrılarak", 1), ("ikinci örnekle", 2), ("başka tohumla", 2), ("", 2)])
def test_siniri_gorunmeyen_bolmeler_cizgiyle_ayrilir(plan, cizici, monkeypatch, capsys, tutan, deneme):
    """1 Ocak 21:00 (dazzpn08): karanlık kuyuda model dört bölmeyi üç sütuna yaydı, 48 çizimin 6'sı üç denemede de tutmadı, sallanan ip yumuşak kaldı.
    Düzeni yazan metinle ve aralarında çizgiyle çizilince dört bölme yerinde kaldı."""
    klasor, _, bolumler = plan
    ad, yedek = bolumler[0]["resimler"][0], np.full((h.BOLME, h.BOLME, 3), (10, 200, 90), np.uint8)
    (klasor / ("y_" + ad)).unlink(missing_ok=True)
    if tutan != "başka tohumla":
        cv2.imwrite(str(klasor / ("y_" + ad)), yedek)
    kare, duz = sys.modules["otonom_kareler"], sys.modules["otonom_kareler"].ciz
    monkeypatch.setattr(kare, "promptlari_kodla", lambda metinler, cihaz: [sys.modules["torch"].full((1, 2), float(metinler[0] == h.DUZENLI))])
    ilk_girdi, yeniden = cv2.imread(str(klasor / ("g_" + ad))), []

    def ciz(boru, kod, w, yuk, tohum, cihaz, referanslar):
        o, g = duz(boru, kod, w, yuk, tohum, cihaz, referanslar), np.asarray(referanslar[0])
        ayrik = (g[h.BOLME - 4:h.BOLME + 4] == 235).all() and (g[:, h.BOLME - 4:h.BOLME + 4] == 235).all()
        assert ayrik == bool(kod[0, 0])                     # çizgi ile düzeni yazan metin birlikte verilir
        if ayrik:
            yeniden.append("ikinci örnekle" if g[5, 5].tolist() == [90, 200, 10] else "başka tohumla" if tohum == 8 else "bölmeler ayrılarak")
        elif cizici.resim > 1:
            return o
        return o if ayrik and yeniden[-1] == tutan else o.rotate(180)
    monkeypatch.setattr(kare, "ciz", ciz)
    monkeypatch.setattr(h, "_sinir", lambda g: .3)
    toplam = sum(len(b["resimler"]) for b in bolumler)
    assert h.ciz(str(klasor), "cpu", 1e6) == (2, 0) and cizici.resim == toplam + deneme
    assert yeniden == ["bölmeler ayrılarak", tutan or "ikinci örnekle"][:deneme]
    yazi = capsys.readouterr().out
    assert all(f"{ad} {ne} yeniden çizildi" in yazi for ne in yeniden)
    g, o = (cv2.imread(str(klasor / (on + ad))) for on in ("g_", "o_"))
    assert (g[:h.BOLME, :h.BOLME] == (yedek if tutan == "ikinci örnekle" else ilk_girdi[:h.BOLME, :h.BOLME])).all()
    assert (g[h.BOLME:] == ilk_girdi[h.BOLME:]).all() and (h.uyum(o[h.BOLME:], g[h.BOLME:]) > h.UYUM) == bool(tutan)
    assert not tutan or (o == g).all()              # çizgi çizimde kalmaz
    levha = klasor / ("hizli_" + ad)                # yalnız bulanık kalan yerin resimleri arşive gider: girdi ve üç çizim
    assert levha.exists() != bool(tutan) and (tutan or cv2.imread(str(levha)).shape == (8 * h.BOLME, 2 * h.BOLME, 3))


def test_bolme_siniri_ne_kadar_gorunuyor():
    from PIL import Image
    a = np.full((2 * h.BOLME, 2 * h.BOLME, 3), 20, np.uint8)
    assert h._sinir(Image.fromarray(a)) == 0
    a[h.BOLME:] = 90                                # alttaki bölmeler ayrı, sağ ve sol aynı
    assert h._sinir(Image.fromarray(a)) == 0
    a[:, h.BOLME:] += 60
    assert h._sinir(Image.fromarray(a)) == 1


def test_cizgiyle_cizilenin_siniri_daha_sikidir(plan, cizici, monkeypatch, capsys):
    """Örnekteki kova karanlık bölmeye 0,94 uyumla sızmıştı: o çizim konmaz, yer yalnız netleştirilmiş kalır."""
    from PIL import Image
    klasor, _, bolumler = plan
    ad, kare = bolumler[0]["resimler"][0], sys.modules["otonom_kareler"]
    duz, n = kare.ciz, h.BOLME

    def ciz(*a):
        o = duz(*a)
        if cizici.resim == 1:
            return o.rotate(180)
        if np.asarray(o)[n, 5].tolist() != [235] * 3:
            return o
        for pay in np.linspace(0, .5, 51):
            x = Image.blend(o, o.rotate(180), pay)
            if min(h.uyum(np.asarray(x)[y:y + n, z:z + n], np.asarray(o)[y:y + n, z:z + n]) for y, z in ((0, n), (n, 0), (n, n))) < .935:
                return x
    monkeypatch.setattr(kare, "ciz", ciz)
    monkeypatch.setattr(h, "_sinir", lambda g: .3)
    ilk = h.ciz(str(klasor), "cpu", 1e6) and cv2.imread(str(klasor / ("o_" + ad)))
    son = float(re.findall(rf"{ad} .*-> ([\d.]+)", capsys.readouterr().out)[-1])
    assert h.UYUM <= son < h.SIKI and (klasor / ("hizli_" + ad)).is_file()
    assert h.uyum(ilk, cv2.imread(str(klasor / ("g_" + ad)))) < h.UYUM


def test_ikinci_ornek_sure_bitince_denenmez(plan, cizici, monkeypatch):
    klasor, _, bolumler = plan
    toplam, kare = sum(len(b["resimler"]) for b in bolumler), sys.modules["otonom_kareler"]
    duz = kare.ciz
    monkeypatch.setattr(kare, "ciz", lambda *a: duz(*a).rotate(180))
    h.ciz(str(klasor), "cpu", 10 * toplam + 10)
    assert cizici.resim == toplam + 1


def test_ikinci_ornek_ilkinden_baska_yerdir(plan):
    """Plan her üçlüye, varsa, ona en çok benzeyen ve ondan net başka bir yer yazar; resmi yanına kaydedilir."""
    klasor, kareler, bolumler = plan
    for b in bolumler:
        assert len(b["yedekler"]) == len(b["ornekler"])
        for ad, ornek, yedek in zip(b["resimler"], b["ornekler"], b["yedekler"]):
            assert (klasor / ("y_" + ad)).is_file() == bool(yedek)
            if yedek:
                assert yedek[0] // (len(kareler) // 2) == b["ilk"] // (len(kareler) // 2)
                assert abs(yedek[0] - ornek[0]) > 2 or max(abs(yedek[1] - ornek[1]), abs(yedek[2] - ornek[2])) > b["boy"] // 8
    assert any(y for b in bolumler for y in b["yedekler"])


def test_arkada_yazilamayan_cizim_yutulmaz(plan, cizici, monkeypatch):
    klasor, _, _ = plan
    monkeypatch.setattr(sys.modules["otonom_kareler"], "rengi_koru", lambda yeni, eski: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        h.ciz(str(klasor), "cpu", 1e6)


def test_cizecek_yer_yoksa_model_yuklenmez(tmp_path, cizici):
    (tmp_path / "plan.json").write_text("[]")
    assert h.ciz(str(tmp_path), "cpu") == (0, 0) and cizici.kod == 0
