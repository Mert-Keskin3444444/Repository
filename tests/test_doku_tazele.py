"""Doku tazeleme: kareler seçilir, çizimin dokusu hareketi izler, videonun ışığı ve olmayan yeri korunur."""
import json
import sys
import types
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
torch = pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))
import doku_tazele as d

W, H = 240, 416


def _desen(h, w, s, a, u, tohum=0):
    x = cv2.GaussianBlur(np.random.default_rng(tohum).random((h, w)), (0, 0), s)
    return cv2.normalize(x, None, a, u, cv2.NORM_MINMAX).astype(np.float32)


GENIS = _desen(H, W * 4, 5, 60, 180)            # videonun gördüğü iri desen
INCE = _desen(H, W * 4, 0.8, -40, 40, 1)        # yalnız çizimin bildiği ince doku


def _sahne(n, hiz, ince=False, isik=0.0):
    k = GENIS + (INCE if ince else 0)
    return [np.dstack([k[:, 20 + round(hiz * i):20 + round(hiz * i) + W] + isik * i] * 3).clip(0, 255).astype(np.uint8) for i in range(n)]


def _video(yol, kareler):
    v = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"FFV1"), 24, (W, H))
    if not v.isOpened():
        pytest.skip("FFV1 yazılamıyor")
    [v.write(k) for k in kareler]
    v.release()
    return str(yol)


def _gri(kareler):
    g = [cv2.cvtColor(k, cv2.COLOR_BGR2GRAY) for k in kareler]
    return g, [None, *map(d._akis, g[1:], g[:-1])], [*map(d._akis, g[:-1], g[1:]), None]


def test_duran_sahnede_az_degisen_sahnede_cok_kare_secilir():
    duran = d.sahne_plani(*_gri(_sahne(49, 0)))
    kayan = d.sahne_plani(*_gri(_sahne(49, 2)))
    baska = d.sahne_plani(*_gri([np.dstack([_desen(H, W, 3, 30, 220, i)] * 3).astype(np.uint8) for i in range(15)]))
    assert duran == kayan == [0, 24, 48]
    assert d.sahne_plani(*_gri(_sahne(51, 0))) == [0, 24, 50]       # son iki kare için ayrı çizim yapılmaz
    assert baska == [0, 4, 8, 14]               # her kare başka: en sık aralık
    assert d.sahne_plani([np.zeros((H, W), np.uint8)], [None], [None]) == [0]


@pytest.fixture
def plan(tmp_path, monkeypatch):
    """İki sahne: kayan desen ve duran desen; çizim boyu videonunki."""
    monkeypatch.setattr(d, "KISA", W)
    monkeypatch.setattr(d, "_yuz_bulucu", lambda: lambda k, esik: [])
    video = [*_sahne(9, 3), *_sahne(6, 0)]
    n = d.planla(_video(tmp_path / "v.avi", video), str(tmp_path / "p"), [9])
    p = json.loads((tmp_path / "p/plan.json").read_text())
    assert p["sahneler"] == [[0, 8], [9, 14]] and n == 4 and p["boy"] == [W, H] and p["sn"] == 15 / 24
    return tmp_path / "p", video, p["sahneler"]


def _ciz(klasor, sahneler, resimler):
    for i in sum(sahneler, []):
        cv2.imwrite(str(klasor / f"o_{i}.png"), resimler[i])


def _tensor(kareler):
    return torch.from_numpy(np.stack(kareler)[..., ::-1].copy()).permute(0, 3, 1, 2).float() / 255


def _uygula(klasor, video, **ek):
    dk = d.Doku(str(klasor), lambda t: t, **ek)
    y = dk.yerine_koy(torch.cat([dk.yerine_koy(_tensor(video[:4]), 0), _tensor(video[4:])[:0]]), 1000)      # parti parti, sıra dışı numaraya dokunmaz
    kalan = dk.yerine_koy(_tensor(video[4:]), 4)
    return dk, (torch.cat([y, kalan]).permute(0, 2, 3, 1).numpy()[..., ::-1] * 255)


def _ince(x):
    x = np.asarray(x, np.float32)
    return (x - cv2.GaussianBlur(x, (0, 0), 2))[30:-30, 30:-30, 1]


def test_cizilen_doku_aradaki_karelerde_hareketi_izler(plan):
    klasor, video, sahneler = plan
    cizilen = [*_sahne(9, 3, ince=True), *_sahne(6, 0, ince=True)]
    _ciz(klasor, sahneler, cizilen)
    dk, y = _uygula(klasor, video)
    assert len(dk.uclar) == len(video) and dk.atilan == 0
    for i, k in enumerate(y):
        assert np.corrcoef(_ince(k).ravel(), _ince(cizilen[i]).ravel())[0, 1] > 0.85, i        # ince doku yerinde
        assert _ince(k).std() > 0.8 * _ince(cizilen[i]).std(), i                              # iki çizimin ortasında sönmez


def test_isik_ve_renk_videodan_gelir(plan):
    klasor, video, sahneler = plan
    sari = [(k * np.array([0.8, 1.0, 1.1]) + 12).clip(0, 255).astype(np.uint8) for k in [*_sahne(9, 3, ince=True), *_sahne(6, 0, ince=True)]]
    _ciz(klasor, sahneler, sari)
    _, y = _uygula(klasor, video)
    assert np.abs(sari[4].mean((0, 1)) - video[4].mean((0, 1))).max() > 10
    assert max(np.abs(a.mean((0, 1)) - b.mean((0, 1))).max() for a, b in zip(y, video)) < 2


def test_baska_sey_cizilen_yer_videodaki_gibi_kalir(plan):
    klasor, video, sahneler = plan
    cizilen = [k.copy() for k in [*_sahne(9, 3, ince=True), *_sahne(6, 0, ince=True)]]
    for k in cizilen:
        k[191:210, 111:130] = (k[191:210, 111:130].astype(int) + 70).clip(0, 255)
    _ciz(klasor, sahneler, cizilen)
    _, y = _uygula(klasor, video)
    assert np.abs(y[9][196:204, 116:124] - video[9][196:204, 116:124]).max() < 25
    assert _ince(y[9]).std() > 2 * _ince(video[9]).std()


def test_tutmayan_cizim_kullanilmaz(plan):
    klasor, video, sahneler = plan
    _ciz(klasor, sahneler, [255 - k for k in video])
    dk, y = _uygula(klasor, video)
    assert dk.atilan == 4 and not dk.uclar and np.abs(y - np.stack(video)).max() < 1e-3


def test_olmayan_yuz_cizilen_yerde_cizimin_girdisi_kalir(plan):
    klasor, _, sahneler = plan
    _ciz(klasor, sahneler, [*_sahne(9, 3, ince=True), *_sahne(6, 0, ince=True)])
    dk = d.Doku(str(klasor), lambda t: t, lambda girdi, cizim: [(100, 180, 40, 40)])
    g, o = (cv2.imread(str(klasor / f"{x}_9.png")).astype(int) for x in "go")
    y = dk._cizim(9, "cpu")[0].permute(1, 2, 0).numpy()[..., ::-1] * 255
    assert np.abs(y - g)[190:210, 110:130].max() < 2 < np.abs(o - g)[190:210, 110:130].max() and np.abs(y - o)[:60].max() < 1


def test_cizimin_kumu_duz_yere_gecmez(plan):
    """Büyütme ağı kumu siler: düz gökte onunki, ayrıntılı yerde çizimin gözeneği de kalır."""
    klasor, _, sahneler = plan
    resim = np.full((H, W, 3), 120, np.uint8)
    resim[H // 2:] = np.dstack([_desen(H - H // 2, W, 1.5, 40, 220)] * 3)
    kum = np.random.default_rng(3).integers(-9, 10, (H, W, 1))
    _ciz(klasor, sahneler, [(resim + kum).clip(0, 255).astype(np.uint8)] * 15)
    dk = d.Doku(str(klasor), lambda t: _tensor([resim]))
    dk.kapali = dict.fromkeys(range(15), [])                # burada benzerliğe bakılmaz
    y = dk._cizim(0, "cpu")[0].permute(1, 2, 0).numpy()[..., ::-1] * 255 - resim
    assert np.abs(y[:H // 2 - 20]).max() < 0.5 and 0.4 < np.corrcoef(y[H // 2 + 20:, :, 1].ravel(), kum[H // 2 + 20:].ravel())[0, 1]


def test_acilan_agzin_yeri_videodaki_gibi_kalir(monkeypatch):
    """Yüz kayar, 3. karede ağız açılır: yalnız ağzın güveni düşer; kapalı ağızda, gözlerde ve yanakta doku kalır. Küçük yüzde kural yok."""
    monkeypatch.setattr(d, "YUZ_EN", (60, 80))
    assert not d._yuz_yerleri(np.arange(15.0) + 10) and len(d._yuz_yerleri(np.arange(15.0) * 40)) == 3
    kareler = []
    for i in range(6):
        k = np.ascontiguousarray(np.roll(np.dstack([_desen(H, W, 5, 90, 150)] * 3).astype(np.uint8), 2 * i, 1))
        x = 100 + 2 * i
        [cv2.circle(k, (x + dx, 170), 5, (30, 30, 30), -1, cv2.LINE_AA) for dx in (-20, 20)]
        cv2.ellipse(k, (x, 225), (18, 3 if i < 3 else 9), 0, 0, 360, (60, 40, 120), -1, cv2.LINE_AA)
        if i > 2:
            cv2.ellipse(k, (x, 222), (13, 4), 0, 0, 360, (225, 230, 230), -1, cv2.LINE_AA)
        kareler.append(cv2.GaussianBlur(k, (0, 0), 1))
    yuz = [(100 + 2 * i - 45, 130, 90, 120, *(v for dx, y in ((-20, 170), (20, 170), (0, 200), (-18, 225), (18, 225)) for v in (100 + 2 * i + dx, y)), .9)
           for i in range(6)]
    gri, geri, _ = _gri(kareler)
    once = {i: g for i, _, g in d._zincir(gri, geri, 0, 5)}
    sonra = {i: g for i, _, g in d._agiz_goz(kareler, [d._yuz_yerleri(b) for b in yuz], 0, d._zincir(gri, geri, 0, 5))}
    for i in range(1, 6):
        agiz, goz = (sonra[i][y - 3:y + 4, 100 + 2 * i + dx - 3:100 + 2 * i + dx + 4].mean() for dx, y in ((0, 223), (20, 170)))
        assert goz > .9 and (agiz < .1 if i > 2 else agiz > .9), (i, agiz, goz)
        dis = np.hypot(*(np.ogrid[:H, :W][1] - 100 - 2 * i, np.ogrid[:H, :W][0] - 225)) > 45
        np.testing.assert_allclose(sonra[i][dis], once[i][dis], atol=1e-6)


def test_kenardaki_yuz_ve_yuzsuz_kare_bozulmaz():
    kareler = _sahne(3, 0)
    gri, geri, _ = _gri(kareler)
    kose = [(W - 5.0, H + 40.0, 30.0, 20.0, 1.0), (-60.0, 5.0, 12.0, 8.0, 1.0), (2.0, 2.0, 9.0, 6.0, 1.0)]
    for yer in ([], kose):
        for (i, w, g), (_, _, beklenen) in zip(d._agiz_goz(kareler, [yer] * 3, 0, d._zincir(gri, geri, 0, 2)), d._zincir(gri, geri, 0, 2), strict=True):
            np.testing.assert_allclose(g, beklenen, atol=1e-6)


def test_bulanik_yuz_yeni_sayilmaz(monkeypatch):
    import yuz_netlik
    monkeypatch.setattr(yuz_netlik, "_dosya", lambda *a: "yol")

    class Bulucu:                                   # her satırın ilk pikseli bir kutu: x, y, puan
        def __init__(self, esik):
            self.esik = esik

        def detect(self, resim):
            b = [[x, y, 20, 20] for x, y, p in resim[:, 0].tolist() if p and p / 100 >= self.esik]
            return 1, np.array(b, np.float32) if b else None
    monkeypatch.setattr(cv2, "FaceDetectorYN", types.SimpleNamespace(create=lambda yol, _, boy, esik, *a: Bulucu(esik)))
    girdi, cizim = np.zeros((4, 4, 3), np.uint8), np.zeros((4, 4, 3), np.uint8)
    girdi[0, 0], cizim[0, 0], cizim[1, 0], cizim[2, 0] = (10, 10, 40), (12, 8, 95), (90, 90, 95), (150, 150, 60)
    assert d.yeni_yuz_bulan()(girdi, cizim) == [(90, 90, 20, 20)]       # bulanık yüz (0,40) tanınır, emin olunmayan (0,60) sayılmaz


def test_yarim_kalan_sahne_oldugu_gibi_kalir(plan):
    klasor, video, sahneler = plan
    _ciz(klasor, sahneler, [*_sahne(9, 3, ince=True), *_sahne(6, 0, ince=True)])
    (klasor / "o_8.png").unlink()
    dk, y = _uygula(klasor, video)
    assert len(dk.uclar) == 6 and np.abs(y[:9] - np.stack(video[:9])).max() < 1e-3


@pytest.fixture
def cizici(monkeypatch):
    say = types.SimpleNamespace(yukleme=0, girdiler=[], saat=0.0)

    def yukle(cihaz):
        say.yukleme += 1
        return "boru"

    def ciz(boru, kod, w, h, tohum, cihaz, referanslar):
        assert boru == "boru" and referanslar[0].size == (w, h)
        say.girdiler.append(np.array(referanslar[0])[..., ::-1])
        say.saat += 1
        from PIL import Image
        k = say.girdiler[-1].astype(np.float32)
        return Image.fromarray((k + INCE[:h, :w, None]).clip(0, 255).astype(np.uint8)[..., ::-1])
    monkeypatch.setitem(sys.modules, "otonom_kareler", types.SimpleNamespace(cizici_yukle=yukle, ciz=ciz, rengi_koru=lambda yeni, eski: yeni))
    import hizli_ciz
    monkeypatch.setattr(hizli_ciz, "metin_kodu", lambda *a: None)
    monkeypatch.setattr(d.time, "time", lambda: say.saat)
    return say


def test_her_cizim_oncekinin_dokusuyla_baslar(plan, cizici):
    klasor, video, _ = plan
    assert d.ciz(str(klasor), "cpu", 1e6) == (4, 0)
    ilk, sonraki = cizici.girdiler[:2]
    assert np.abs(ilk.astype(int) - cv2.imread(str(klasor / "g_0.png"))).max() == 0
    assert _ince(sonraki).std() > 2 * _ince(video[8]).std()                   # girdide önceki çizimin dokusu var
    assert np.corrcoef(_ince(cizici.girdiler[3]).ravel(), _ince(cv2.imread(str(klasor / "o_9.png"))).ravel())[0, 1] > 0.8


def test_sure_yetmezse_sahne_butunuyle_atlanir(plan, cizici):
    klasor, _, _ = plan
    assert d.ciz(str(klasor), "cpu", 2) == (2, 1)
    assert sorted(p.name for p in klasor.glob("o_*.png")) == ["o_0.png", "o_8.png"]


def test_iki_is_modeli_bir_kez_yukler_biri_duserse_oteki_cizilir(plan, cizici, monkeypatch, capsys):
    import hizli_ciz
    klasor, _, _ = plan
    monkeypatch.setattr(hizli_ciz, "ciz", lambda yer, cihaz, boru: (3, 0))
    assert d.hepsini_ciz(str(klasor), "h", "cpu") == "HIZLI_CIZIM=3,0\nDOKU_CIZIM=4,0" and cizici.yukleme == 1
    monkeypatch.setattr(hizli_ciz, "ciz", lambda yer, cihaz, boru: 1 / 0)
    assert d.hepsini_ciz(str(klasor), "h", "cpu") == "DOKU_CIZIM=4,0" and "HIZLI_CIZIM çizilemedi" in capsys.readouterr().out
    assert d.hepsini_ciz("", "h", "cpu") == ""
