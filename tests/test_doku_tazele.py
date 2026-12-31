"""Doku tazeleme: kareler seçilir, çizimin dokusu hareketi izler, videonun ışığı ve olmayan yeri korunur."""
import itertools
import json
import os
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
torch = pytest.importorskip("torch")
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / x) for x in ("video", "video/runpod")]
import doku_tazele as d
import otonom_el
import otonom_gercek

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
    y = dk._cizim(9, "cpu")[0][0].permute(1, 2, 0).numpy()[..., ::-1] * 255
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
    y = dk._cizim(0, "cpu")[0][0].permute(1, 2, 0).numpy()[..., ::-1] * 255 - resim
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


def test_kalkan_basta_eski_goz_alinda_gorunmez(monkeypatch):
    """30 Aralık, alz5c0g9: demirci başını kaldırınca çizilen karenin gözleri alnına konuyor, dört göz görünüyordu. Bakılan yer yalnız bu karenin gözüydü."""
    monkeypatch.setattr(d, "YUZ_EN", (60, 80))
    ten = np.dstack([_desen(H, W, 5, 120, 150)] * 3).astype(np.uint8)
    kareler, yuz = [], []
    for y in (170, 140):                                      # baş kalktı, gözler 30 piksel yukarıda
        k = ten.copy()
        [cv2.circle(k, (100 + dx, y), 6, (30, 30, 30), -1, cv2.LINE_AA) for dx in (-20, 20)]
        kareler.append(cv2.GaussianBlur(k, (0, 0), 1))
        yuz.append(d._yuz_yerleri((55, y - 40, 90, 120, *(v for dx, dy in ((-20, 0), (20, 0), (0, 30), (-18, 55), (18, 55)) for v in (100 + dx, y + dy)), .9)))
    zincir = [(1, d._yerler(H, W), np.ones((H, W)))]          # akış başın kalktığını görmedi
    (_, _, g), = d._agiz_goz(kareler, yuz, 0, zincir)
    for dx in (-20, 20):
        assert g[137:144, 100 + dx - 3:100 + dx + 4].mean() < .1                              # bu karenin gözü
        assert g[167:174, 100 + dx - 3:100 + dx + 4].mean() < .1                              # eski gözün düştüğü yer
    assert g[195:205, 30:45].min() == 1 and g[:90].min() == 1                                 # yanakta doku kalır


def test_kipirdayan_kumasin_dokusu_elenmez(plan, tmp_path, monkeypatch):
    """Video modeli kumaşın ince ayrıntısını her karede biraz başka çiziyor, akış birkaç onda bir piksel titriyor. Titreme esneme sayılınca yürüyen
    kişinin kazağına çizilen doku ulaşmıyordu."""
    r = np.random.default_rng(5)
    kareler = []
    for i in range(13):
        o = 1 + 0.004 * i
        m = np.float32([[o, 0, 4 - W * (o - 1) / 2], [0, o, -H * (o - 1) / 2]])
        k = cv2.warpAffine(GENIS[:, 100:100 + W + 20], m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        ince = cv2.GaussianBlur(r.standard_normal((H, W)).astype(np.float32), (0, 0), 1.5)
        kareler.append(np.dstack([k + ince / ince.std() * 6] * 3).clip(0, 255).astype(np.uint8))
    klasor = tmp_path / "kumas"
    d.planla(_video(tmp_path / "kumas.avi", kareler), str(klasor))
    a, c = json.loads((klasor / "plan.json").read_text())["sahneler"][0][:2]
    with np.load(klasor / f"t_{a}_{c}.npz") as z:
        olculen, kayma = z["guven"][-1][30:-30, 20:-20].mean() / 255, torch.from_numpy(z["kayma"][-1]).float().permute(2, 0, 1)[None] / 128
    kalan = d._Tasima(str(klasor)).al(a, c, c, (H, W), "cpu")[1][0, 0, 60:-60, 40:-40].mean().item() / olculen
    assert kalan > 0.9 and d._esnemeyen(kayma)[..., 30:-30, 20:-20].mean() < 0.8, kalan        # yumuşatılmadan üçte biri eleniyordu


def test_kenardaki_yuz_ve_yuzsuz_kare_bozulmaz():
    kareler = _sahne(3, 0)
    gri, geri, _ = _gri(kareler)
    kose = [(W - 5.0, H + 40.0, 30.0, 20.0, 1.0), (-60.0, 5.0, 12.0, 8.0, 1.0), (2.0, 2.0, 9.0, 6.0, 1.0)]
    for yer in ([], kose):
        for (_, _, g), (_, _, beklenen) in zip(d._agiz_goz(kareler, [yer] * 3, 0, d._zincir(gri, geri, 0, 2)), d._zincir(gri, geri, 0, 2), strict=True):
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


def test_doku_sahne_ilerledikce_birikmez(tmp_path, monkeypatch, cizici):
    """29 Aralık'ın gerçek videosu: her çizim öncekinin dokusunun üstüne yenisini ekliyordu, düz bez ceket 5 saniyede çatlak toprağa döndü."""
    monkeypatch.setattr(d, "KISA", W)
    monkeypatch.setattr(d, "ARALIK", (2, 4))
    monkeypatch.setattr(d, "_yuz_bulucu", lambda: lambda k, esik: [])
    assert d.planla(_video(tmp_path / "v.avi", _sahne(25, 0)), str(tmp_path / "p")) == 7
    assert d.ciz(str(tmp_path / "p"), "cpu", 1e6) == (7, 0)
    guc = [_ince(cv2.imread(str(tmp_path / f"p/o_{i}.png"))).std() for i in range(0, 25, 4)]
    assert 0.8 * guc[0] < min(guc) and max(guc) < 1.1 * guc[0]


def test_cizimin_renkli_kumu_ve_kenar_halesi_videoya_gecmez(plan):
    """Aynı video: ceket mavi benekliydi, başın çevresinde gökyüzü parlıyordu."""
    klasor, video, sahneler = plan
    koyu = np.arange(W)[None, :, None] < W // 2
    video = [np.where(koyu, k // 2, np.uint8([80, 160, 250])) for k in _sahne(15, 0)]
    kum = np.random.default_rng(3).normal(0, 14, (H, W, 3))
    cizilen = [np.where(koyu, k + kum, [140, 175, 215]).clip(0, 255).astype(np.uint8) for k in video]            # göğün rengi de başka
    for i in sum(sahneler, []):
        cv2.imwrite(str(klasor / f"g_{i}.png"), video[i])
    _ciz(klasor, sahneler, cizilen)
    _, y = _uygula(klasor, video)
    fark = y[9] - video[9]
    renk = (fark - fark @ np.float32([0.114, 0.587, 0.299])[None, None, :, None].reshape(3, 1))[60:-60, 20:W // 2 - 10]
    assert renk.std() < 1.5 and _ince(np.dstack([fark @ np.float32([0.114, 0.587, 0.299])] * 3))[:, :60].std() > 3
    assert np.abs(cv2.GaussianBlur(fark, (0, 0), 1)[60:-60, W // 2 + 3:-10]).max() < 4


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


@pytest.mark.parametrize("hazir, cikan", [(["hizli", "doku"], "HIZLI_CIZIM=3,0\nDOKU_CIZIM=4,0"), (["doku"], "DOKU_CIZIM=4,0"), (["hizli"], "HIZLI_CIZIM=3,0"), ([], "")])
def test_model_planlar_surerken_yuklenir_yalniz_plani_bitenler_cizilir(plan, cizici, monkeypatch, tmp_path, hazir, cikan):
    import hizli_ciz
    klasor, _, _ = plan
    dosya, beklenen = tmp_path / "planlar.json", []
    monkeypatch.setattr(hizli_ciz, "ciz", lambda yer, cihaz, boru: (3, 0))

    def bekle(_):
        beklenen.append(cizici.yukleme)
        dosya.write_text(json.dumps(hazir))
    monkeypatch.setattr(d.time, "sleep", bekle)
    assert d.hepsini_ciz(str(klasor), "h", "cpu", plan_dosyasi=str(dosya)) == cikan
    assert beklenen == [1] and cizici.yukleme == 1                      # plan beklenirken model yüklüydü, bir daha yüklenmedi


# --- kimlik ---
def _yuz(x, y, en=40, puan=0.9):
    """YuNet satırı: kutu, iki göz, burun, iki ağız köşesi, puan"""
    return np.array([x, y, en, en * 1.3, x + .3 * en, y + .5 * en, x + .7 * en, y + .5 * en, x + .5 * en, y + .8 * en,
                     x + .35 * en, y + en, x + .65 * en, y + en, puan], np.float32)


def test_yuz_izleri_kisiyi_karistirmaz():
    kareler = [[_yuz(20 + 3 * i, 50), _yuz(150 - 3 * i, 52)] for i in range(12)]
    kareler[5] = kareler[5][:1]                                               # bir karede kaybolan yüz izi koparmaz
    kareler[7].append(_yuz(100, 300, en=12))                                  # çok küçük
    kareler[8].append(_yuz(100, 300, puan=0.4))                               # emin olunmayan
    a, b = d._yuz_izleri(kareler)
    assert sorted(a) == [*range(12)] and sorted(b) == [i for i in range(12) if i != 5]
    assert d._satir(b, 5)[0] == pytest.approx(135) and d._satir(a, 5)[0] == 35
    assert d._yuz_izleri([[_yuz(0, 0)]] * 3 + [[]] * 20 + [[_yuz(200, 0)]] * 3) == []           # üç karelik bulgu iz değildir


def test_kim_kim_kahramani_yoldan_gecenden_ayirir():
    ayni, sonra = {i: 0 for i in range(10)}, {i: 0 for i in range(20, 30)}
    assert d._kim_kim([ayni], [[0.05]], 1) == [0]                             # tek yüz: ne kadar kaymışsa kaysın odur
    assert d._kim_kim([ayni, sonra], [[0.05], [0.7]], 1) == [0, 0]            # arkasını dönüp yeniden döndü
    assert d._kim_kim([ayni, ayni], [[0.6], [0.1]], 1) == [0, None]           # yanındaki yabancı
    assert d._kim_kim([ayni, ayni], [[0.41], [0.40]], 1) == [None, None]      # hangisi belli değil: dokunulmaz
    assert d._kim_kim([ayni, ayni], [[0.3, 0.6], [0.5, 0.45]], 2) == [1, 0]
    assert d._kim_kim([ayni, ayni], [[0.5, 0.5], [0.5, 0.5]], 2) == [None, None]
    assert d._kim_kim([ayni], [[]], 0) == [None]


def test_yuzun_gorundugu_an_cizilir():
    duran = _gri(_sahne(49, 0))
    assert d.sahne_plani(*duran, sart=[11, 47]) == [0, 11, 35, 48]            # sondan bir önceki kare için ayrı çizim yapılmaz
    baslar = [[(60, 60, 90)]] * 49
    assert d.sahne_plani(*duran, baslar=baslar) == [0, 24, 48]


def test_yuzde_delik_kalacaksa_araya_cizim_girer(monkeypatch):
    """29 Aralık'ın gerçek videosu: eğilen başın %94'ü taşınıyordu ama şakağı taşınmıyordu; orada yarım saniye videonun kendi başı göründü."""
    def zincir(gri, akis, a, b, duzelt=True):
        for i in range(a + (1 if b > a else -1), b + (1 if b > a else -1), 1 if b > a else -1):
            guven = np.ones(gri[0].shape, np.float32)
            if abs(i - a) > 6:
                guven[25:30, 20:25] = 0         # yarım boyda, kutunun sekizde biri
            yield i, None, guven
    monkeypatch.setattr(d, "_zincir", zincir)
    kare = _gri(_sahne(49, 0))
    assert d.sahne_plani(*kare) == [0, 24, 48]
    assert max(np.diff(d.sahne_plani(*kare, baslar=[[(20, 20, 80)]] * 49))) <= 13
    assert d.sahne_plani(*kare, baslar=[[(100, 200, 80)]] * 49) == [0, 24, 48]          # delik başta değil


def test_bas_kutusu_goruntunun_disina_tasmaz():
    for b in (_yuz(-5, -8), _yuz(210, 390), _yuz(60, 100, en=200)):
        x, y, k = d._bas_kutusu(b, W, H)
        assert x >= 0 and y >= 0 and x + k <= W + 1e-3 and y + k <= H + 1e-3


def test_asil_kare_klibin_ustune_oturur():
    asil = cv2.resize(np.dstack([(GENIS + INCE)[:, :W]] * 3).clip(0, 255).astype(np.uint8), (2 * W, 2 * H), interpolation=cv2.INTER_CUBIC)
    m = np.float32([[1.03, 0, -4], [0, 1.03, -6]])
    kare = cv2.GaussianBlur(cv2.warpAffine(cv2.resize(asil, (W, H), interpolation=cv2.INTER_AREA), m, (W, H), borderMode=cv2.BORDER_REPLICATE), (0, 0), 1)
    y = d._asil_oturt(kare, asil, (W, H))
    fark = np.abs(cv2.GaussianBlur(y, (0, 0), 2).astype(int) - cv2.GaussianBlur(kare, (0, 0), 2))[20:-20, 20:-20]
    assert y.shape == (H, W, 3) and fark.mean() < 2 and _ince(y).std() > 1.5 * _ince(kare).std()
    assert d._asil_oturt(np.dstack([_desen(H, W, 3, 30, 220, 9)] * 3).astype(np.uint8), asil, (W, H)) is None      # başka sahne


KUTU = 70, 90, 60               # yüz: sol, üst, en


@pytest.fixture
def kimlikli(tmp_path, monkeypatch, cizici):
    """Duran sahnede 6. karede dönüp görünen yüz: videoda koyu, portrede açık. Kimlik: yüzün parlaklığının yönü."""
    x, y, en = KUTU
    video = [k.copy() for k in _sahne(25, 0)]
    for i in range(6, 25):
        cv2.ellipse(video[i], (x + en // 2, y + 40), (28, 38), 0, 0, 360, (40, 40, 40), -1)
    portre = np.full((400, 400, 3), 200, np.uint8)
    cv2.imwrite(str(tmp_path / "yuz_kahraman.png"), portre)
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": [], "yuzler": [{"kim": "kahraman", "yol": str(tmp_path / "yuz_kahraman.png")}]}))

    def bul(k, esik):
        if k.shape[0] == k.shape[1]:            # portre ya da büyütülmüş baş
            return [_yuz(k.shape[1] * .25, k.shape[0] * .2, en=k.shape[1] * .45)]
        o = k.shape[1] / W
        return [_yuz(x * o, y * o, en=en * o)] if k[int((y + 40) * o), int((x + 30) * o)].mean() < 60 else []

    def iz(k, b):
        x, y, w, h = (int(v) for v in b[:4])
        p = k[y + h // 3:y + h * 2 // 3, x + w // 3:x + w * 2 // 3].mean() / 255 * np.pi / 2
        return np.array([np.cos(p), np.sin(p)], np.float32)
    monkeypatch.setenv("MERT_YUZ_KIMLIK", "1")            # conftest kapatır
    monkeypatch.setattr(d, "KISA", W)
    monkeypatch.setattr(d, "_yuz_bulucu", lambda: bul)
    monkeypatch.setattr(d, "BENZER", 0.9)
    monkeypatch.setattr(d, "_ten_isigi", lambda *a: np.ones(3))
    monkeypatch.setitem(sys.modules, "otonom_kimlik", types.SimpleNamespace(yuz_izi=iz, DONUK=0.35, donuklugu=lambda n: 0, acik=lambda: os.environ.get("MERT_YUZ_KIMLIK") != "0"))
    return tmp_path, video


def _planla(tmp_path, video):
    d.planla(_video(tmp_path / "v.avi", video), str(tmp_path / "p"), [], str(tmp_path / "kareler.json"))
    return tmp_path / "p", json.loads((tmp_path / "p/plan.json").read_text())


def test_kayan_yuz_portresine_doner_ve_goruldugu_an_belirir(kimlikli, monkeypatch):
    from PIL import Image
    tmp_path, video = kimlikli
    klasor, p = _planla(tmp_path, video)
    assert p["sahneler"] == [[0, 6, 24]] and sorted(p["baslar"]) == ["24", "6"] and sorted(map(int, p["kutular"])) == [*range(6, 25)]
    istek = []

    def yari(boru, kod, n, cihaz, resimler, gurultu, tut):
        istek.append((n, gurultu, resimler[1].size, np.asarray(resimler[1]).mean()))
        return Image.fromarray(np.full((n, n, 3), 200, np.uint8))
    monkeypatch.setattr(d, "yaridan_ciz", yari)
    assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0)
    assert istek == [(d.KUTU, 0.96, (d.KUTU, d.KUTU), 200)] * 2 and not (klasor / "b_0.png").exists()
    dk, y = _uygula(klasor, video)
    assert dk.baslar == {6: [0], 24: [0]} and dk.bas_atilan == 0
    orta = y[:, 115:145, 85:115].mean((1, 2, 3))
    assert (orta[6:] > 185).all() and (np.abs(orta[:6] - np.stack(video[:6])[:, 115:145, 85:115].mean((1, 2, 3))) < 20).all()
    assert np.abs(np.diff(orta[6:])).max() < 3                                # titremez
    disari = np.abs(cv2.GaussianBlur(y[12], (0, 0), 4) - cv2.GaussianBlur(video[12], (0, 0), 4).astype(np.float32))[260:-20, 20:-20]
    assert disari.max() < 12                                                  # başın dışı videodaki gibi


NOKTA = np.array([[190, 200], [310, 200], [250, 270], [200, 330], [300, 330]], float)       # gözler, burun, ağız köşeleri


def _noktali(kay=(0, 0), n=512):
    """Yüz yerine geçen beş nokta: gözler kırmızı, burun yeşil, ağız mavi. (RGB)"""
    from PIL import Image
    r = np.full((n, n, 3), 90, np.uint8)
    for (x, y), renk in zip(NOKTA + kay, [(255, 0, 0)] * 2 + [(0, 255, 0)] + [(0, 0, 255)] * 2):
        cv2.circle(r, (round(x), round(y)), 11, renk, -1)
    return Image.fromarray(r)


def _nokta_bul(k, esik):
    """YuNet gibi: soldaki göz ve soldaki ağız köşesi önce gelir."""
    nokta = []
    for renk, sayi in ((2, 2), (1, 1), (0, 2)):
        yer = (k[..., renk] > 150) & (np.delete(k, renk, 2).max(2) < 60)
        m = cv2.connectedComponentsWithStats(yer.astype(np.uint8))[3][1:]
        if len(m) != sayi:
            return []
        nokta += sorted(m.tolist())
    en = 240 * k.shape[1] / 512
    x, y = np.mean(nokta, 0)
    return [np.float32([x - en / 2, y - 0.6 * en, en, 1.2 * en, *np.ravel(nokta), 0.9])]


def test_cizilen_yuz_klipteki_yerine_cekilir():
    """30 Aralık: kazana eğilen demircinin çizilen gözleri klipteki gözlerinin biraz üstünde kalmıştı, aradaki karelerde ikisi birden görünüyordu."""
    eski, yeni = _noktali(), _noktali(np.array([[2, -26], [3, -24], [4, -16], [0, -6], [0, -5]]))
    y, kayma = d._yerine_cek(yeni, eski, _nokta_bul)
    assert 0.1 < kayma < 0.12
    assert np.abs(d._yuz_noktalari(y, _nokta_bul)[0] - NOKTA).max() < 3 and np.abs(np.asarray(y, int) - np.asarray(yeni))[:, :40].max() == 0
    uzak = _noktali((0, -60))
    assert d._yerine_cek(uzak, eski, _nokta_bul)[0] is uzak                   # başka yöne dönmüş yüz gerilmez, sonra elenir
    assert d._yerine_cek(yeni, eski, lambda *a: []) == (yeni, None) and d._yerine_cek(eski, eski, _nokta_bul) == (eski, 0)


def test_basini_kaldiran_cizim_daha_az_gurultuyle_yinelenir(monkeypatch):
    istek, kaymalar = [], {0.96: -52, 0.91: -30, 0.85: -8}

    def yari(boru, kod, n, cihaz, resimler, gurultu, tut):
        istek.append(gurultu)
        return _noktali((0, kaymalar[gurultu]), n)
    monkeypatch.setattr(d, "yaridan_ciz", yari)
    monkeypatch.setattr(d, "_ten_isigi", lambda *a: np.ones(3))
    monkeypatch.setattr(d, "_on_plan", lambda eski, yeni, uzak, yuz, ten: (np.ones(uzak.shape, np.float32), ten))
    kare, b = _noktali(), _nokta_bul(np.asarray(_noktali())[..., ::-1], 0)[0]
    for ilk, beklenen in ((0.96, [0.96, 0.91, 0.85]), (0.85, [0.85])):
        istek.clear()
        y, _, guc = d._bas_ciz(None, "cpu", kare, kare, [[0, ilk, *b[:14]]], [(kare, None)], None, _nokta_bul)
        assert istek == beklenen and guc == [0.85] and np.abs(d._yuz_noktalari(y, _nokta_bul)[0] - NOKTA).max() < 3
    kaymalar[0.85] = -30                                                      # hiçbirinde tutmadı: o başa dokunulmaz
    y, maske, guc = d._bas_ciz(None, "cpu", kare, kare, [[0, 0.85, *b[:14]]], [(kare, None)], None, _nokta_bul)
    assert guc == [0] and not maske.any() and np.array_equal(y, kare)
    istek.clear()
    d._bas_ciz(None, "cpu", kare, kare, [[0, 0.96, *b[:14]]], [(kare, None)])
    assert istek == [0.96]                                                    # yüz bulucu yoksa eskisi gibi


def test_portreye_yaklasmayan_ya_da_donen_bas_kullanilmaz(kimlikli, monkeypatch):
    from PIL import Image
    tmp_path, video = kimlikli
    klasor, _ = _planla(tmp_path, video)
    monkeypatch.setattr(d, "yaridan_ciz", lambda boru, kod, n, cihaz, r, gurultu, tut: Image.fromarray(np.full((n, n, 3), 20, np.uint8)))
    d.ciz(str(klasor), "cpu", 1e6)
    dk, y = _uygula(klasor, video)
    assert dk.baslar == {} and dk.bas_atilan == 2
    assert np.abs(y[12, 115:145, 85:115].mean() - 40) < 12


def test_zaten_ayni_olan_yuzun_yalniz_teni_tazelenir_kapaliysa_dokunulmaz(kimlikli, monkeypatch):
    tmp_path, video = kimlikli
    assert {b[1] for x in _planla(tmp_path, video)[1]["baslar"].values() for b in x} == {0.96}
    monkeypatch.setattr(d, "BENZER", 0.1)
    assert {b[1] for x in _planla(tmp_path, video)[1]["baslar"].values() for b in x} == {0.85}
    monkeypatch.setenv("MERT_YUZ_KIMLIK", "0")
    assert _planla(tmp_path, video)[1]["baslar"] == {}


@pytest.mark.parametrize("bozuk", ["ikinci çizim", "portre yok", "kıyas"])
def test_bas_cizimi_dusse_de_doku_kalir(kimlikli, monkeypatch, capsys, bozuk):
    """Sahte kartla baştan sona denemede görüldü (28 Aralık): baş çizimi düşünce ten ve kumaş dokusunun bütünü de gidiyordu."""
    from PIL import Image
    tmp_path, video = kimlikli
    klasor, _ = _planla(tmp_path, video)
    cizilen = []

    def yari(boru, kod, n, *a):
        cizilen.append(n)
        if bozuk == "ikinci çizim" and len(cizilen) > 1:
            raise RuntimeError("kart belleği\nyetmedi")
        return Image.fromarray(np.full((n, n, 3), 200, np.uint8))
    monkeypatch.setattr(d, "yaridan_ciz", yari)
    if bozuk == "portre yok":
        (klasor / "p_0.png").unlink()
    assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0)
    if bozuk == "kıyas":
        monkeypatch.setattr(sys.modules["otonom_kimlik"], "yuz_izi", lambda *a: 1 / 0)
    else:                                       # yüz sahnenin ortasında değişmesin: ilk baş da bırakılır
        assert not [*klasor.glob("b_*.png"), *klasor.glob("m_*.png")]
    dk, y = _uygula(klasor, video)
    assert dk.kare == 25 and dk.baslar == {} and dk.bas_atilan == (2 if bozuk == "kıyas" else 0)
    assert np.abs(y[12, 115:145, 85:115].mean() - 40) < 12                    # yüz videodaki gibi
    cikti = capsys.readouterr().out
    assert ("[zaman] doku çizimi: 3 kare, 2 yüz" if bozuk == "kıyas" else "[zaman] doku çizimi: 3 kare ") in cikti
    satir = [x for x in cikti.splitlines() if x.startswith("[!] yüzler portre")]
    assert len(satir) == 1 and ("kıyaslanamadı (ZeroDivisionError" if bozuk == "kıyas" else "döndürülemedi (") in satir[0]


def test_yuz_kiyasi_dusse_de_doku_tazelenir(kimlikli, monkeypatch, capsys):
    """Yüz kıyaslayıcı inmezse kimlik adımı atlanır, sahnenin çizimleri yine planlanır."""
    tmp_path, video = kimlikli
    monkeypatch.setattr(sys.modules["otonom_kimlik"], "yuz_izi", lambda *a: 1 / 0)
    p = _planla(tmp_path, video)[1]
    assert p["baslar"] == {} and p["sahneler"] and "kıyaslanamıyor (ZeroDivisionError" in capsys.readouterr().out


EL = 150, 270, 190, 320            # videoda duran el
INSAN = 80                         # insan bu sütunun sağında


@pytest.fixture
def gercekli(kimlikli, monkeypatch):
    """Gerçekçi tarzda bir sahne: sağ yandaki insanı, başını ve elini Z-Image'ın yerine geçen çizici çizer; insanın çizimi 8 ton açık, elinki dik çizgili.
    bulunan: çizimde bulunan ellerin, benzer: çizimin eskisine benzerliğinin, puan: el yargıcının art arda cevapları; dus: çizicinin düştüğü çağrı."""
    from PIL import Image
    tmp_path, video = kimlikli
    kayit = json.loads((tmp_path / "kareler.json").read_text())
    kayit["yuzler"][0]["tarif"] = "a fisherman with a gray beard."
    (tmp_path / "kareler.json").write_text(json.dumps(kayit | {"son": "35mm film still."}))
    say = types.SimpleNamespace(cagri=[], bulunan=[], benzer=[], puan=itertools.cycle([0.1, 0.9]), dus=0, metinler={})
    orta = [280, 220, 440, 420]             # elin, kırpığın içindeki yeri

    class Cizici:
        dustu = False

        def birak(self, neden):
            self.dustu = True

        def dokun(self, kare, ad, tohum, guc):
            say.cagri.append((ad[0], kare.size, tohum, guc))
            if self.dustu or len(say.cagri) == say.dus:
                self.dustu = True
                return kare
            x = np.asarray(kare, np.float32)
            ek = np.zeros(x.shape[:2]) if ad[0] == "bas" else INCE[:H, :W] + 8 if ad[0] == "sahne" else np.indices(x.shape[:2])[1] // 24 % 2 * 24
            return Image.fromarray((x + ek[..., None]).clip(0, 255).astype(np.uint8))

    def hazirla(son, metinler, cihaz):
        say.metinler = metinler
        return Cizici()
    monkeypatch.setattr(otonom_gercek, "hazirla", hazirla)
    monkeypatch.setattr(sys.modules["otonom_kareler"], "olcer_yukle", lambda cihaz: lambda ana, adaylar: [say.benzer.pop(0) if say.benzer else 1.0], raising=False)
    monkeypatch.setattr(d, "yaridan_ciz", lambda boru, kod, n, cihaz, resimler, gurultu, tut: Image.fromarray(np.full((n, n, 3), 200, np.uint8)))
    monkeypatch.setattr(otonom_el, "puan", lambda kare, el: next(say.puan))
    insan = torch.zeros(1, 1, H, W)
    insan[..., INSAN:] = 1
    say.insan, say.gorulen = insan, itertools.repeat(insan)                   # bulucunun art arda gördükleri; None: insan yok
    monkeypatch.setattr(d, "insan_bulucu", lambda cihaz: (None, lambda *resimler: None if (x := next(say.gorulen)) is None else (x, x)))
    monkeypatch.setattr(d, "el_bulucu", lambda cihaz, bul: (lambda g: [EL], lambda g: say.bulunan.pop(0) if say.bulunan else [orta]))
    return tmp_path, video, say


def _cizgili(y):
    """El yerindeki dik çizgilerin gücü, kare başına."""
    x = np.asarray(y, np.float32)[:, EL[1] + 8:EL[3] - 8, EL[0] + 4:EL[2] - 4].mean((1, 3))
    return (x - x.mean(1, keepdims=True)).std(1)


def test_insan_bas_ve_el_gercek_fotograf_modelinden_gecer(gercekli, cizici, capsys):
    """29 Aralık, Mert: yüzler ve ten çizgi film gibi, eller bozuk. Arka planı klein'in çizdiği, ilk karenin dokusunu taşıyan eski yol çizer."""
    tmp_path, video, say = gercekli
    klasor, p = _planla(tmp_path, video)
    assert (p["son"], p["metinler"], p["tarifler"]) == ("35mm film still.", [""], ["a fisherman with a gray beard."])
    assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0) and len(cizici.girdiler) == 3
    kare, bas, el = ("sahne", (W, H), 7, d.GERCEK_GUC), ("bas", (d.KUTU,) * 2, 7, d.GERCEK_GUC), ("el", (640, 640), 7, otonom_gercek.EL_GUC)
    assert say.cagri == [kare, el, kare, bas, el, kare, bas, el]
    assert "A fisherman with a gray beard." in say.metinler["bas", 0] and all("35mm film still." in x for x in say.metinler.values())
    assert "[zaman] doku çizimi: 3 kare, 2 yüz, 3 el " in capsys.readouterr().out
    n = cv2.imread(str(klasor / "n_6.png"), 0)
    assert n[EL[1]:EL[3], EL[0]:EL[2]].min() == 255 and n[:, :EL[0] - 14].max() == 0          # yalnız elin çevresi
    y, ham = _uygula(klasor, video)[1], np.stack(video)
    assert (_cizgili(y) > 1.5 * _cizgili(ham)).all()
    assert np.abs(np.diff(_cizgili(y))).max() < 1.5                           # titremez
    yer = np.s_[:, 340:400, INSAN + 20:140]                                   # insanın gövdesi
    acik = (y[yer] - ham[yer]).mean((1, 2, 3))
    assert np.abs(acik - 8 - INCE[yer[1:]].mean()).max() < 2                  # rengi ilk gerçek çizimden gelir, sonrakilerde birikmez
    arka = np.s_[:, 30:-30, 30:INSAN - 20]
    assert np.abs((y[arka] - ham[arka]).mean((1, 2, 3))).max() < 2            # arka plan videonun renginde kalır


def test_kisinin_kumasi_her_cizimde_yumusamaz(gercekli, monkeypatch):
    """30 Aralık, alz5c0g9: kazağın dokusu yarım saniyede üçte bire indi, çünkü insan her çizimde videonun yumuşak hâlinden baştan çiziliyordu."""
    from PIL import Image, ImageFilter
    tmp_path, video, say = gercekli
    klasor, _ = _planla(tmp_path, video)
    asil = otonom_gercek.hazirla

    def hazirla(*a):
        c = asil(*a)
        dokun = c.dokun

        def yumusak(kare, ad, tohum, guc):                    # ilk çizim keskin, sonrakiler yumuşak
            ilk = not any(x[0] == "sahne" for x in say.cagri)
            y = dokun(kare, ad, tohum, guc)
            return y if ad[0] != "sahne" or ilk else Image.fromarray((np.asarray(kare.filter(ImageFilter.GaussianBlur(2)), np.float32) + 8).clip(0, 255).astype(np.uint8))
        c.dokun = yumusak
        return c
    monkeypatch.setattr(otonom_gercek, "hazirla", hazirla)
    assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0)
    cizilen = [cv2.imread(str(klasor / f"o_{i}.png")) for i in sorted(int(x.stem[2:]) for x in klasor.glob("o_*.png"))]
    doku = lambda k: _ince(k)[300:360, INSAN - 10:110].std()                                  # gövde; _ince kenardan 30 piksel atar     # noqa: E731
    assert len(cizilen) == 3 and min(map(doku, cizilen[1:])) > 0.75 * doku(cizilen[0]), [*map(doku, cizilen)]


def test_taninan_basta_ve_guvensiz_yerde_yeni_cizim_kullanilir():
    e = torch.full((1, 3, 200, 100), 0.5)
    ince = torch.from_numpy(INCE[:200, :100].copy())[None, None] / 255
    onceki, yeni, bas = e + ince, e.clone(), d._bas_yerleri([[0.2, 0.1, 0.8, 0.4]], e)
    assert bas[0, 0, 50, 50] == 1 and bas[0, 0, 120:].max() == 0
    guven = torch.ones(1, 1, 200, 100)
    guven[..., 160:, :] = 0.3
    y = d._keskini_kalsin(yeni, onceki, guven, bas, 0.3)
    fark = lambda *s: (y - e)[(0, 0, *s)].std().item() / ince[(0, 0, *s)].std().item()          # noqa: E731
    assert fark(slice(100, 150), slice(None)) > 0.9 and fark(slice(40, 60), slice(35, 65)) < 0.1 and fark(slice(170, 200), slice(None)) < 0.1
    assert torch.equal(d._keskini_kalsin(onceki, yeni, guven, bas, 0.3), onceki)               # yenisi daha keskinse o kullanılır


def test_el_yargic_begenene_kadar_yeniden_cizilir_iyilesmeyen_cizim_atilir(gercekli):
    """Mert: "her an bakılsın düzgün değilse gene yapılsın"."""
    tmp_path, video, say = gercekli
    klasor, _ = _planla(tmp_path, video)
    say.bulunan, say.benzer = [[], [[260, 200, 430, 440]]], [1, 1, 1, 0.06]          # ilk çizimde el kayboldu; ikinci karede tuttuğu eşya
    say.puan = iter([0.1, 0.5, 0.9, 0.5, 0.55, 0.4, 0.85])                           # ilk el üçüncü denemede düzeldi, ikincisi düzelmedi, sonuncu sağlam
    d.ciz(str(klasor), "cpu", 1e6)
    assert [x[2:] for x in say.cagri if x[0] == "el"] == [*zip((7, 8, 9), otonom_gercek.EL_GUCLER)] * 2
    assert [x.name for x in klasor.glob("n_*.png")] == ["n_0.png"] and next(say.puan, None) is None


def test_eller_sahnelerin_suresini_yemez(gercekli, capsys):
    tmp_path, video, say = gercekli
    klasor, _ = _planla(tmp_path, video)
    assert d.ciz(str(klasor), "cpu", -1) == (3, 0) and "el" not in {x[0] for x in say.cagri}
    assert "3 karenin elleri süreye sığmadı" in capsys.readouterr().out


def test_yargic_yoksa_ele_dokunulmaz(monkeypatch):
    monkeypatch.setattr(otonom_el, "hazir", lambda: False)
    with pytest.raises(RuntimeError, match="yargıcı"):
        d.el_bulucu("cpu", None)


def test_kapanan_elin_ustunde_eski_cizim_kalmaz(gercekli):
    tmp_path, video, _ = gercekli
    for i in range(10, 15):                     # parmaklar açılıp kapandı, el yerinde
        video[i][EL[1]:EL[3], EL[0]:EL[2]] = np.where(np.indices((50, 40))[0][..., None] // 12 % 2, 30, 220)
    klasor, _ = _planla(tmp_path, video)
    d.ciz(str(klasor), "cpu", 1e6)
    y = _uygula(klasor, video)[1]
    yer = np.s_[12, EL[1] + 6:EL[3] - 6, EL[0] + 6:EL[2] - 6]
    assert np.abs(y[yer] - video[12][yer[1:]]).mean() < 12


def test_insan_ayrilamazsa_eski_yol_surer(gercekli, cizici, monkeypatch, capsys):
    tmp_path, video, say = gercekli
    klasor, _ = _planla(tmp_path, video)

    def dusen(*resimler):
        raise RuntimeError("kart belleği\nyetmedi")
    for bulucu in (lambda cihaz: 1 / 0, lambda cihaz: (None, dusen)):
        monkeypatch.setattr(d, "insan_bulucu", bulucu)
        assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0)
        assert capsys.readouterr().out.startswith("[!] insanlar ayrıca çizilemedi (")
    assert {x[0] for x in say.cagri} == {"bas"} and not [*klasor.glob("[kne]_*.png")]


def _acik(y, ham):
    """İnsanın gövdesi videodakinden kaç ton açık, kare başına (gerçek çizim 8 ton açar)."""
    yer = np.s_[:, 340:400, INSAN + 20:140]
    return (np.asarray(y, np.float32)[yer] - np.asarray(ham, np.float32)[yer]).mean((1, 2, 3)) - INCE[yer[1:]].mean()


@pytest.mark.parametrize("gorulen, en_az, kare", [("hiçbiri", d.INSAN_EN_AZ, 3), ("öbürü", d.INSAN_EN_AZ, 3), ("hiçbiri", 1.1, 2)])
def test_insan_bir_karede_gozden_kacarsa_rengi_gidip_gelmez(gercekli, monkeypatch, gorulen, en_az, kare):
    """#759'un okumasında bulundu: ortadaki karede insan bulunmayınca teni bir iki saniyeliğine videonun rengine dönüyordu. Yandaki kişi bulunup o
    kaçtığında da öyleydi. Sonuncusu: taşınan yer kalmadı, insan kadrajdan çıktı."""
    tmp_path, video, say = gercekli
    monkeypatch.setattr(d, "INSAN_EN_AZ", en_az)
    klasor, _ = _planla(tmp_path, video)
    yandaki = say.insan.clone()
    yandaki[..., :165] = 0
    eksik = yandaki if gorulen == "öbürü" else None
    say.gorulen = itertools.chain([say.insan] * 2, [eksik] * (kare - 1), itertools.repeat(say.insan))
    assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0)
    acik = _acik(_uygula(klasor, video)[1], np.stack(video))
    assert len([*klasor.glob("k_*.png")]) == kare and (np.ptp(acik) < 2) == (kare == 3), acik


def test_kolun_onunden_acilan_yerde_arka_plan_cizgi_diye_uzamaz(tmp_path):
    def guven(yer):
        """Tam boyda 120x160'lık yer haritası planlayıcının yazdığı gibi diske gider, _Tasima'dan okunur."""
        d._yaz(str(tmp_path / "t_0_1.npz"), [(1, yer.numpy().astype(np.float32), np.ones((120, 160), np.float32))], 0)
        return d._Tasima(str(tmp_path)).al(0, 1, 1, (120, 160), "cpu")[1][0, 0]

    y, x = torch.meshgrid(torch.arange(120.), torch.arange(160.), indexing="ij")
    # Duran, kayan, bir saniyede üçte bir yaklaşan ya da yarı yarıya uzaklaşan görüntü olduğu gibi taşınır
    for kx, ky in ((x, y), (x + 9, y - 4), (x * 0.67 + 20, y * 0.67 + 20), (x * 1.5 - 40, y * 1.5 - 30), (x * 2 - 80, y * 2 - 60)):
        assert guven(torch.stack([kx, ky], 2))[8:-8, 8:-8].min() > 0.95
    # Kol sağa 24 piksel kaydı: arkasında açılan yere çizimin üç pikseli lastik gibi çekilir, önündeki yer sıkışır
    kol = torch.where(x < 60, 0, torch.where(x < 87, (x - 60) * 24 / 27, torch.where(x < 120, 24, torch.where(x < 140, 24 - (x - 120) * 1.2, 0))))
    k = guven(torch.stack([x - kol, y], 2))
    assert k[:, 66:82].max() < 0.1 and k[:, 126:134].max() < 0.5
    assert min(k[:, 6:52].min(), k[:, 96:112].min(), k[:, 148:154].min()) > 0.95


def test_bos_insan_maskesi_ve_dolan_kart_kalan_kareleri_dusurmez(gercekli, monkeypatch):
    """Başı ve eli de çizilmeyen karenin maskesi boş kalınca kalan bütün kareler dokusuz kalıyordu. Kart belleği bir an dolunca da öyleydi."""
    tmp_path, video, _ = gercekli
    klasor, _ = _planla(tmp_path, video)
    assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0)
    beklenen, asil, say = _uygula(klasor, video)[1], d.Doku._cizim, itertools.count()

    def dolan(self, i, cihaz):
        sonuc = asil(self, i, cihaz)
        if next(say) == 4:
            raise torch.cuda.OutOfMemoryError("dolu")
        return sonuc
    monkeypatch.setattr(d.Doku, "_cizim", dolan)
    assert np.array_equal(_uygula(klasor, video)[1], beklenen) and next(say) > 5
    monkeypatch.setattr(d.Doku, "_cizim", asil)
    for ad in "en":
        (klasor / f"{ad}_0.png").unlink()
    cv2.imwrite(str(klasor / "k_0.png"), np.zeros((H, W), np.uint8))
    acik = _acik(_uygula(klasor, video)[1], np.stack(video))
    assert acik[0] < 4 < 6 < acik[-1]                                         # yalnız o karenin insanı eski yoldan, sonrakiler yerinde


def test_cizimin_tutmadigi_yerde_sac_morarmaz(gercekli):
    """30 Aralık: teni gerçek rengine döndüren eşleme kulağın üstündeki parlak kır saçı morumsu bırakıyordu; çizimin tutmadığı karelerde leke görünüyordu."""
    tmp_path, video, _ = gercekli
    klasor, p = _planla(tmp_path, video)
    sac = np.s_[330:370, 150:200]                                             # videoda morumsu, çizimde kır
    ham = [k.copy() for k in video]
    for i, k in enumerate(ham):
        k[sac] = (k[sac] * 0.2 + (185, 150, 160)).astype(np.uint8)
        if i in p["sahneler"][0]:
            cizim = k.copy()
            cizim[sac] = np.uint8([165, 165, 165])
            cv2.imwrite(str(klasor / f"g_{i}.png"), k)
            cv2.imwrite(str(klasor / f"o_{i}.png"), cizim)
            cv2.imwrite(str(klasor / f"k_{i}.png"), np.where(np.arange(W) > INSAN, 255, 0).astype(np.uint8)[None].repeat(H, 0))
    for yol in klasor.glob("t_*.npz"):
        with np.load(yol) as z:
            z = {k: z[k].copy() for k in z.files}
        z["guven"][:, 330 // 2:370 // 2, 150 // 2:200 // 2] = 0               # dokusu hiç tutmuyor
        np.savez(yol, **z)
    y = _uygula(klasor, ham)[1]
    mor = lambda x: np.array([k[sac][8:-8, 8:-8, 0].mean() - k[sac][8:-8, 8:-8, 1].mean() for k in x])      # noqa: E731
    assert mor(np.stack(ham).astype(float)).min() > 30 and np.abs(mor(y)).max() < 9, mor(y)


def test_akisin_kaydirdigi_kenar_insan_sayilmaz():
    m, kayan = torch.zeros(2, 1, 1, 416, 240)
    m[..., 100:300, 60:120], kayan[..., 100:300, 60:128] = 1, 1
    assert d._kacani_ekle((m, m), kayan, 1.0)[0] is m and d._kacani_ekle(None, kayan, 1.0)[0].mean() == kayan.mean()


def test_kart_dolarsa_insan_modeli_birakilir_doku_kalir(gercekli, cizici, monkeypatch, capsys):
    """klein ya da baş kart belleğinden düşünce bütün doku adımı gitmesin: önce insanları çizen modeller bırakılır."""
    class OutOfMemoryError(RuntimeError):
        pass
    tmp_path, video, say = gercekli
    asil, yari = sys.modules["otonom_kareler"].ciz, d.yaridan_ciz
    for yer in ("kare", "baş"):
        klasor, _ = _planla(tmp_path, video)
        say.cagri, sira = [], itertools.count(1)

        def dolan(islev):
            def ciz(*a, **kw):
                if next(sira) == 2:
                    raise OutOfMemoryError("CUDA out of memory")
                return islev(*a, **kw)
            return ciz
        monkeypatch.setattr(sys.modules["otonom_kareler"], "ciz", dolan(asil) if yer == "kare" else asil)
        monkeypatch.setattr(d, "yaridan_ciz", dolan(yari) if yer == "baş" else yari)
        assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0)
        cikti = capsys.readouterr().out
        assert "[!] insanlar ayrıca çizilemedi (kart belleği doldu)" in cikti and "3 kare, 2 yüz" in cikti and "portresine" not in cikti
        assert len([*klasor.glob("b_*.png")]) == 2
    monkeypatch.setattr(sys.modules["otonom_kareler"], "ciz", lambda *a: (_ for _ in ()).throw(OutOfMemoryError("dolu")))
    with pytest.raises(OutOfMemoryError):                                     # bırakılacak model kalmadı
        d.ciz(str(klasor), "cpu", 1e6)


def test_insansiz_sahnede_gercek_model_hic_calismaz(gercekli, cizici, monkeypatch, capsys):
    tmp_path, video, say = gercekli
    klasor, _ = _planla(tmp_path, _sahne(25, 0))
    monkeypatch.setattr(d, "insan_bulucu", lambda cihaz: (None, lambda *resimler: None))
    assert d.ciz(str(klasor), "cpu", 1e6)[1] == 0 and cizici.girdiler and not say.cagri and not [*klasor.glob("[knem]_*.png")]
    assert "[!]" not in capsys.readouterr().out


def test_gercek_model_ya_da_el_bulucu_dusse_de_doku_ve_yuz_kalir(gercekli, cizici, monkeypatch, capsys):
    tmp_path, video, say = gercekli
    klasor, _ = _planla(tmp_path, video)
    say.dus = 3                                                               # ikinci karede düşer: kalanı klein çizer
    assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0) and len(cizici.girdiler) == 3
    y, ham = _uygula(klasor, video)[1], np.stack(video)                       # ilk çizimdeki insan renkleriyle taşınır, videonun rengine dönmez
    assert len([*klasor.glob("k_*.png")]) == 3 and np.ptp(_acik(y, ham)) < 2 < 6 < _acik(y, ham).min()
    assert [x.name for x in klasor.glob("n_*.png")] == ["n_0.png"] and len([*klasor.glob("b_*.png")]) == 2
    monkeypatch.setattr(d, "el_bulucu", lambda cihaz, bul: 1 / 0)
    say.cagri, say.dus = [], 0
    assert d.ciz(str(klasor), "cpu", 1e6) == (3, 0) and {x[0] for x in say.cagri} == {"sahne", "bas"}
    assert "[!] eller ayrıca çizilemedi (ZeroDivisionError" in capsys.readouterr().out


def test_basin_yanindaki_arka_plan_videodaki_kalir(monkeypatch):
    """Çizim başın yanındaki gökyüzünün rengini de değiştiriyordu: başın çevresinde hale, turuncu şimşek kalıyordu."""
    from PIL import Image
    ham = np.full((416, 240, 3), (40, 70, 120), np.uint8) + np.random.default_rng(3).integers(0, 9, (416, 240, 3), np.uint8)
    b = _yuz(80, 120, en=60)
    x, y, k = (round(v) for v in d._bas_kutusu(b, 240, 416))
    yeni, merkez = ham.copy(), (110, 159)
    yeni[:, 145:] = (170, 120, 70)                            # başın sağındaki gök turuncu çizildi
    for resim, ten in ((ham, (120, 90, 80)), (yeni, (180, 140, 120))):
        cv2.ellipse(resim, merkez, (30, 42), 0, 0, 360, ten, -1)
    monkeypatch.setattr(d, "yaridan_ciz", lambda boru, kod, n, *a, **kw: Image.fromarray(yeni[y:y + k, x:x + k]).resize((n, n)))
    monkeypatch.setattr(d, "_ten_isigi", lambda *a: np.ones(3))
    kare, maske, _ = d._bas_ciz(None, "cpu", Image.fromarray(ham), Image.fromarray(ham), [[0, 0.96, *b[:14]]], [(None, None)])
    fark = np.abs(np.asarray(kare, int) - ham).max(2)
    assert fark[merkez[1], merkez[0]] > 40 and fark[159, 148:160].max() <= 2 and maske[..., 0][merkez[1], merkez[0]] == 1


def test_kuculen_sactan_acilan_yer_gokyuzu_olur(monkeypatch):
    """Kabarık saç portredeki kısa saça dönünce eski başın izi, ten rengine boyanmış bir hale gibi gökyüzünde kalıyordu."""
    from PIL import Image
    ham = np.full((416, 240, 3), (40, 70, 120), np.uint8) + np.random.default_rng(3).integers(0, 9, (416, 240, 3), np.uint8)
    yeni, b = (ham * 1.4).astype(np.uint8), _yuz(80, 120, en=60)
    x, y, k = (round(v) for v in d._bas_kutusu(b, 240, 416))
    cv2.ellipse(ham, (110, 157), (40, 50), 0, 0, 360, (60, 45, 35), -1)
    cv2.ellipse(yeni, (110, 157), (30, 40), 0, 0, 360, (190, 150, 130), -1)
    monkeypatch.setattr(d, "yaridan_ciz", lambda boru, kod, n, *a, **kw: Image.fromarray(yeni[y:y + k, x:x + k]).resize((n, n)))
    kare = np.asarray(d._bas_ciz(None, "cpu", Image.fromarray(ham), Image.fromarray(ham), [[0, 0.96, *b[:14]]], [(None, None)])[0], float)
    acilan = kare[150:165, [*range(72, 77), *range(144, 149)]]                # eski başın içinde, yenisinin dışında
    assert np.abs(acilan.mean((0, 1)) - (44, 74, 124)).max() < 8 and np.abs(kare[157, 110] - (60, 45, 35)).max() < 12, acilan.mean((0, 1))


def test_yarisi_golgede_kalan_yuz_kizarmaz():
    """Işık burnun çevresinde ölçülürken gölge oraya düşünce yüz kızarıyordu; mavi ay ışığındaki yüz de ölçülür."""
    b = _yuz(20, 20, en=60)
    yeni = np.full((120, 120, 3), (160, 120, 100), np.float32)
    golgeli = yeni * 0.8
    golgeli[:, 52:] = (51, 46, 47)                            # burundan sağı karanlık, rengi silik
    k = d._ten_isigi(golgeli, yeni, b, 0, 0)
    assert np.ptp(k) / k.mean() <= 0.17 and 0.45 < k.mean() < 0.75, k
    np.testing.assert_allclose(d._ten_isigi(yeni[..., ::-1] * 0.7, yeni[..., ::-1], b, 0, 0), 0.7, atol=0.01)


def test_kimlik_modulu_runpod_klasorunden_bulunur():
    """Üretimde bu dosya video/runpod içinden koşar; video/ yolda değilken de yüz kıyası bulunmalı."""
    yol = str(Path(d.__file__).parent)
    kod = f"import sys; sys.path.insert(0, {yol!r}); import doku_tazele as d; print(d._kimlik().__name__)"
    s = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, cwd="/", env={**os.environ, "PYTHONPATH": ""})
    assert s.stdout.strip() == "otonom_kimlik", s.stderr


@pytest.mark.parametrize("tarif,sakalsiz", [
    ("A fourteen-year-old boy with brown hair", True), ("A 72-year-old grandmother with a headscarf", True), ("A clean-shaven man in his forties", True),
    ("A 45-year-old fisherman with a salt-and-pepper beard. His daughter waits.", False), ("A twenty-seven-year-old man with black hair", False),
    ("A 35-year-old man with short black hair", False), ("A young courier with stubble, her brother", False), ("", False)])
def test_sakalsiz_kisiye_teni_ayrica_soylenir(kimlikli, monkeypatch, tarif, sakalsiz):
    """Karanlıkta kalan çeneye sakal kılı çiziliyordu; sakalı olabilecek adamın metni değişmez."""
    tmp_path, video = kimlikli
    kayit = json.loads((tmp_path / "kareler.json").read_text())
    kayit["yuzler"][0]["tarif"] = tarif
    (tmp_path / "kareler.json").write_text(json.dumps(kayit))
    p = _planla(tmp_path, video)[1]
    assert p["baslar"] and d._bas_metinleri(p) == [d.METIN_SAKALSIZ if sakalsiz else d.METIN_BAS] and d._bas_metinleri(p | {"baslar": {}}) == []
    assert d.METIN_SAKALSIZ != d.METIN_BAS


def test_iki_kisiden_yalniz_tutan_basi_kullanilir(plan, monkeypatch):
    """Aynı karedeki iki baş ayrı ayrı çizilir ve ayrı ayrı yargılanır: birinin çizimi tutmayınca ötekinin yüzü yine portresine döner."""
    from PIL import Image
    klasor, _, sahneler = plan
    _ciz(klasor, sahneler, [*_sahne(9, 3, ince=True), *_sahne(6, 0, ince=True)])
    istenen = []

    def yari(boru, kod, n, cihaz, resimler, gurultu, tut):
        istenen.append((kod, gurultu))
        return Image.new("RGB", (n, n), {"a": (250, 250, 250), "b": (5, 5, 5)}[kod])
    monkeypatch.setattr(d, "yaridan_ciz", yari)
    monkeypatch.setattr(d, "_ten_isigi", lambda *a: np.ones(3))
    portreler = [(Image.new("RGB", (64, 64)), x) for x in "ab"]
    sol, sag = (list(_yuz(x, 120, en=30))[:14] for x in (30, 170))
    o, g = (Image.open(klasor / f"{x}_9.png").convert("RGB") for x in "og")
    b, m, _ = d._bas_ciz(None, "cpu", o, g, [[1, 0.85, *sol], [0, 0.96, *sag]], portreler)
    assert sorted(istenen) == [("a", 0.96), ("b", 0.85)] and m.shape == (H, W, 3) and not (m[..., 0] * m[..., 1]).any() and not m[..., 2].any()
    b.save(klasor / "b_9.png")
    Image.fromarray((m * 255).round().astype(np.uint8)).save(klasor / "m_9.png")
    monkeypatch.setattr(d.Doku, "_baslari_sec", lambda *a: ({9: [1]}, 1))
    y, bas, _ = d.Doku(str(klasor), lambda t: t)._cizim(9, "cpu")
    y, orta = y[0].mean(0).numpy() * 255, int(120 + 0.5 * sol[3])
    assert y[orta, 185] > 200 and np.abs(y - np.asarray(o.convert("L"), np.float32))[orta, 40:50].max() < 25
    assert bas[1][0, 0, orta, 185] > 0.9 and bas[1][0, 0, orta, 45] == 0
