"""Küçük yüz netleştirme: iz doğru yüzde kalmalı, yüz tam yerine oturmalı, yüzün dışı ve rengi değişmemeli."""
import sys
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
torch = pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))
import yuz_netlik as y  # noqa: E402


def _bulgu(x, yy, boy, goz=0.4):
    """Önden bakan yüz: kutu merkezi, boy ve beş nokta."""
    n = np.array([[-goz / 2, -0.12], [goz / 2, -0.12], [0, 0.08], [-0.17, 0.26], [0.17, 0.26]]) * boy + (x, yy)
    return np.array([x, yy, boy, *n.ravel()], np.float32)


def _doku(h, w, tohum=0):
    return cv2.GaussianBlur(np.random.default_rng(tohum).integers(0, 255, (h, w, 3), np.uint8), (0, 0), 6)


def _net(w, h, yama):
    n = object.__new__(y.YuzNet)
    n.w, n.h, n.yama = w, h, yama
    return n


def test_izler_yuzleri_karistirmaz_kesmede_biter_kisalar_atilir():
    b = [np.stack([_bulgu(50 + i, 50, 40), _bulgu(150, 60, 30)]) for i in range(24)]
    b[5] = b[5][:1]                                     # ikinci yüz bir kare kayboluyor
    b[9] = np.concatenate([b[9], [_bulgu(300, 300, 40)]])       # tek karelik yanlış bulgu
    izler = y.yuz_izleri(b, [12])
    assert sorted((min(z), max(z), len(z)) for z in izler) == [(0, 11, 11), (0, 11, 12), (12, 23, 12), (12, 23, 12)]
    assert all(np.ptp([v[1] for v in z.values()]) == 0 for z in izler)          # hiçbiri öbür yüze atlamadı
    assert y.yuz_izleri([np.zeros((0, 13), np.float32)] * 5) == []


@pytest.mark.parametrize("eski,yeni", [(24, 60), (16, 24), (60, 24)])
def test_kesme_kare_hizi_degisince_dogru_kareye_tasinir(eski, yeni):
    """4K'da RIFE büyütmeden önce çalışır; iz kesmeyi aşarsa iki sahnenin yüzü birbirine karışır."""
    for k in (5, 120, 241):
        ilk = next(j for j in range(10000) if j * eski / yeni >= k - 0.5)       # rife_interp: t < 0.5 eski sahne, sonrası yeni
        assert y.kesme_tasi([k], eski, yeni) == [ilk]


def test_buyuk_yuze_yandan_bakisa_ve_kaybolana_dokunulmaz():
    guc = lambda boy, goz=0.4: y.iz_yolu({i: _bulgu(200, 200, boy, goz) for i in range(20)})[2]  # noqa: E731
    assert guc(60).min() > 0.99 and guc(200).max() == 0 and guc(60, 0.03).max() == 0 and guc(20).max() == 0
    ilk, _, g = y.iz_yolu({i: _bulgu(200, 200, 60) for i in [*range(3, 15), *range(20, 30)]})
    assert ilk == 3 and g[17 - 3] == 0 and g[8 - 3] > 0.99 and g[14 - 3] < 0.9          # boşluğa yumuşakça iner


@pytest.mark.parametrize("w,h,W,H", [(468, 832, 1080, 1920), (832, 464, 1280, 720)])
def test_yuz_buyutulmus_karede_tam_yerine_oturur(w, h, W, H):
    kare = _doku(h, w)
    _, m, _ = y.iz_yolu({i: _bulgu(w * 0.55, h * 0.4, 60) for i in range(8)})
    yuz = cv2.warpAffine(kare, m[0], (512, 512), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    buyuk = cv2.resize(kare, (W, H), interpolation=cv2.INTER_CUBIC)
    x = torch.from_numpy(np.stack([buyuk] * 2)).permute(0, 3, 1, 2).float() / 255
    ayni = _net(w, h, {7: [(m[0], 1.0, yuz)]}).yerine_koy(x.clone(), 6)
    assert torch.equal(ayni[0], x[0])                           # 6. karede yüz yok
    assert (ayni[1] - x[1]).abs().max() < 4 / 255               # onarım bir şey değiştirmezse kare de değişmez
    boyali = _net(w, h, {6: [(m[0], 1.0, np.full_like(yuz, 255))]}).yerine_koy(x.clone(), 6)
    fark = (boyali[0] - x[0]).abs().max(0).values.numpy() > 0.02
    ys, xs = np.nonzero(fark)
    o, boy = W / w, 60 * W / w
    assert abs(xs.mean() - w * 0.55 * o) < 0.1 * boy and boy < np.ptp(xs) < 1.6 * boy         # yalnız yüzün çevresi
    assert float(boyali[0, :, int(h * 0.4 * H / h), int(w * 0.55 * o)].min()) > 0.99


def test_kare_kenarindaki_yuz_hata_vermez():
    _, m, _ = y.iz_yolu({i: _bulgu(5, 8, 50) for i in range(8)})
    x = torch.zeros(1, 3, 400, 300)
    assert _net(150, 200, {0: [(m[0], 1.0, np.full((512, 512, 3), 200, np.uint8))]}).yerine_koy(x, 0).max() > 0.5


def test_ayrinti_kareler_arasi_titremez_renk_girdiden_kalir():
    girdi = np.stack([_doku(512, 512)] * 5)
    ur = np.random.default_rng(1)
    onarilan = np.stack([np.clip(k.astype(int) + ur.integers(-40, 41, k.shape) + 25, 0, 255) for k in girdi]).astype(np.uint8)
    cikan = y.ayrinti_birlestir(girdi, onarilan)
    titreme = lambda a: np.abs(np.diff(a.astype(int), axis=0)).mean()       # noqa: E731
    assert titreme(cikan) < 0.6 * titreme(onarilan)
    assert abs(cikan.mean() - girdi.mean()) < 1.5               # ağın eklediği +25 parlaklık alınmadı


def test_ag_agirlik_dosyasinin_adlarini_tasir():
    ag = y.RestoreFormer()
    adlar = ag.state_dict()
    assert len(adlar) == 441 and sum(v.numel() for v in adlar.values()) == 73472579
    assert ag.eval()(torch.zeros(1, 3, 128, 128)).shape == (1, 3, 128, 128)


def test_hayvan_yuzune_dokunulmaz(tmp_path, monkeypatch):
    """YuNet köpeği insanla aynı puanla yüz sayıyor. İkinci yüz hayvan çıkınca yalnız birincisi onarılır; hiç insan yoksa ağ yüklenmez."""
    yol = str(tmp_path / "k.mp4")
    y_ = cv2.VideoWriter(yol, cv2.VideoWriter_fourcc(*"mp4v"), 24, (320, 320))
    for _ in range(10):
        y_.write(_doku(320, 320))
    y_.release()
    monkeypatch.setattr(y, "yuzleri_bul", lambda *a: [np.stack([_bulgu(80, 100, 60), _bulgu(230, 200, 50)])] * 10)
    monkeypatch.setattr(y, "_dosya", lambda ad, *_: ad)
    monkeypatch.setattr(y, "ag_yukle", lambda yol: torch.nn.Identity())
    paylar = iter([0.1, 0.8, 0.9, 0.9])
    monkeypatch.setattr(y, "hayvan_payi", lambda *_: next(paylar))
    n = y.YuzNet(yol, 320, 320, cihaz="cpu")
    assert n.kare == 10 and sorted(n.yama) == list(range(10)) and all(len(v) == 1 for v in n.yama.values())
    monkeypatch.setattr(y, "ag_yukle", lambda yol: pytest.fail("hayvan için ağ yüklendi"))
    n = y.YuzNet(yol, 320, 320, cihaz="cpu")
    assert n.kare == 0 and torch.equal(n.yerine_koy(torch.ones(1, 3, 640, 640), 0), torch.ones(1, 3, 640, 640))


def test_hayvanlar_insanin_yerini_kapmaz(tmp_path, monkeypatch):
    yol = str(tmp_path / "k.mp4")
    y_ = cv2.VideoWriter(yol, cv2.VideoWriter_fourcc(*"mp4v"), 24, (640, 320))
    for _ in range(12):
        y_.write(_doku(320, 640))
    y_.release()
    hayvan = [_bulgu(80 + 120 * i, 100, 60) for i in range(3)]
    bulgu = [np.stack(hayvan + [_bulgu(500, 200, 60)] * (n > 1)) for n in range(12)]       # insan en kısa iz, sırada sonda
    monkeypatch.setattr(y, "yuzleri_bul", lambda *a: bulgu)
    monkeypatch.setattr(y, "_dosya", lambda ad, *_: ad)
    monkeypatch.setattr(y, "ag_yukle", lambda yol: torch.nn.Identity())
    paylar = iter([0.9, 0.9, 0.9, 0.1])
    monkeypatch.setattr(y, "hayvan_payi", lambda *_: next(paylar))
    assert sorted(y.YuzNet(yol, 640, 320, cihaz="cpu").yama) == list(range(2, 12))
