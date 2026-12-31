"""Hareket netleştirme: kareler kayıpsız geçer, sahneler karışmaz, kenarda parlak çizgi kalmaz."""
import json
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np
import pytest

cv2 = pytest.importorskip("cv2")
torch = pytest.importorskip("torch")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))
import hareket_netlik as h

ffmpeg_ister = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")


def _oku(yol):
    c, kareler = cv2.VideoCapture(str(yol)), []
    while (k := c.read())[0]:
        kareler.append(k[1])
    return np.stack(kareler), c.get(cv2.CAP_PROP_FPS)


@pytest.mark.parametrize("n,kes", [(120, []), (480, [120, 240, 360]), (130, [5, 5, 129, 200, 0]), (1, []), (41, [40])])
def test_pencereler_her_kareyi_bir_kez_yazar_ve_sahneden_tasmaz(n, kes):
    p = [x for a, b in h.sahneler(n, kes) for x in h.pencereler(a, b)]
    assert [k for _, _, i, j in p for k in range(i, j)] == list(range(n))
    for a, b, i, j in p:
        assert a <= i < j <= b and b - a <= h.PENCERE + 2 * h.ORTAK
        assert not any(a < k < b for k in kes)          # komşu kareler başka sahneden gelmez


def _video(yol, sahneler, w=160, yuk=128):
    """Her sahne 20 kare: desenli zeminde, kare başına verilen piksel kadar kayan desenli kutu."""
    r = np.random.default_rng(0)
    zemin, kutu = (cv2.GaussianBlur(r.integers(0, 255, (y, x, 3), np.uint8), (0, 0), 2) for y, x in ((yuk, w), (48, 48)))
    kareler = []
    for adim in sahneler:
        for i in range(20):
            k = zemin.copy()
            k[40:88, 4 + adim * i:52 + adim * i] = kutu
            kareler.append(k)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{yuk}", "-r", "24", "-i", "-", "-c:v", "ffv1",
                    "-pix_fmt", "bgr0", str(yol)], input=b"".join(k.tobytes() for k in kareler), check=True)
    return np.stack(kareler)


class _Koyult(torch.nn.Module):
    gorulen = 0

    def forward(self, x):
        self.gorulen += len(x)
        return x - 1


@ffmpeg_ister
@pytest.mark.parametrize("w,yuk", [(160, 128), (159, 127)])
def test_ag_hicbir_sey_yapmazsa_kareler_bit_bit_ayni_kalir(tmp_path, w, yuk):
    once = _video(tmp_path / "a.mkv", [5, 5], w, yuk)
    assert h.netlestir(str(tmp_path / "a.mkv"), str(tmp_path / "net.mkv"), [20], "cpu", torch.nn.Identity()) == (40, 0)
    sonra, fps = _oku(tmp_path / "net.mkv")
    assert np.array_equal(once, sonra) and fps == 24


@ffmpeg_ister
def test_yalniz_hizli_yere_dokunur_duran_sahne_islenmez(tmp_path):
    once, ag = _video(tmp_path / "a.mkv", [0, 5]), _Koyult()
    assert h.netlestir(str(tmp_path / "a.mkv"), str(tmp_path / "net.mkv"), [20], "cpu", ag) == (20, 0) and ag.gorulen == 20
    fark = np.abs(once.astype(int) - _oku(tmp_path / "net.mkv")[0]).mean(3)
    assert fark[:20].max() == 0                                 # duran sahne
    assert fark[30, 50:78, 60:96].mean() > 10 and fark[30, 110:, :20].max() == 0      # kayan kutu değişir, uzaktaki zemin değişmez
    _video(tmp_path / "b.mkv", [0])
    assert h.netlestir(str(tmp_path / "b.mkv"), str(tmp_path / "yok.mkv"), [], "cpu", ag) == (0, 0) and not (tmp_path / "yok.mkv").exists()


@ffmpeg_ister
def test_sure_dolunca_en_hareketli_sahne_islenmis_olur(tmp_path, monkeypatch):
    monkeypatch.setattr(h, "SURE", 0)
    once = _video(tmp_path / "a.mkv", [3, 5, 3])
    assert h.netlestir(str(tmp_path / "a.mkv"), str(tmp_path / "net.mkv"), [20, 40], "cpu", _Koyult()) == (20, 2)
    fark = np.abs(once.astype(int) - _oku(tmp_path / "net.mkv")[0]).reshape(3, -1).max(1)
    assert fark[1] > 0 and fark[0] == fark[2] == 0


@ffmpeg_ister
def test_yeniden_cizilen_yer_netlestirmenin_ustune_konur(tmp_path, monkeypatch):
    once, yer = _video(tmp_path / "a.mkv", [0, 5]), tmp_path / "hizli"
    yer.mkdir()
    yama, gorulen = np.full((20, 20, 3), 7, np.uint8), []

    def yamalar(klasor, kareler, yuz_say):
        gorulen.append((klasor, np.array_equal(np.stack(kareler), once), yuz_say))      # maske netleştirilmemiş karelerden ölçülür
        return {2: [(0, 0, yama, np.ones((20, 20), np.float32))]}, 1
    monkeypatch.setattr(h.hizli_ciz, "yuz_sayar", lambda: "bulucu")
    monkeypatch.setattr(h.hizli_ciz, "yamalar", yamalar)
    giris, cikis = str(tmp_path / "a.mkv"), str(tmp_path / "net.mkv")
    assert h.netlestir(giris, cikis, [20], "cpu", torch.nn.Identity(), str(yer)) == (20, 0)
    sonra = _oku(cikis)[0]
    assert gorulen == [(str(yer), True, "bulucu")] and (sonra[2, :20, :20] == 7).all()
    sonra[2, :20, :20] = once[2, :20, :20]
    assert np.array_equal(sonra, once)
    assert json.loads((yer / "sonuc.json").read_text()) == {"kare": 1, "atilan": 1}
    maske = np.load(yer / "maske.npy")                          # klibi büyüten adım çizimi buradan tanır
    assert maske.shape == (40, *(v // 2 for v in once.shape[1:3])) and (maske[2, :10, :10] == 255).all() and maske.sum() == 255 * 100
    monkeypatch.setattr(h.hizli_ciz, "yamalar", lambda *a: 1 / 0)                       # çizim okunamazsa netleştirme yine çıkar
    (yer / "sonuc.json").unlink()
    assert h.netlestir(giris, cikis, [20], "cpu", torch.nn.Identity(), str(yer)) == (20, 0)
    assert np.array_equal(_oku(cikis)[0], once)
    sonuc = json.loads((yer / "sonuc.json").read_text())        # neden videonun notuna yazılır
    assert sonuc["kare"] == 0 and sonuc["hata"]


@ffmpeg_ister
def test_cizimlerin_yeri_netlestirme_surerken_asil_karelerden_olculur(tmp_path, monkeypatch):
    once, yer, netlesti, gorulen = _video(tmp_path / "a.mkv", [5]), tmp_path / "hizli", threading.Event(), []
    yer.mkdir()

    class Ag(_Koyult):
        def forward(self, x):
            netlesti.set()
            return super().forward(x)

    def yamalar(klasor, kareler, yuz_say):
        assert netlesti.wait(10)
        time.sleep(.3)
        gorulen.append(np.array_equal(np.stack(kareler), once))
        return {}, 0
    monkeypatch.setattr(h.hizli_ciz, "yuz_sayar", lambda: "bulucu")
    monkeypatch.setattr(h.hizli_ciz, "yamalar", yamalar)
    assert h.netlestir(str(tmp_path / "a.mkv"), str(tmp_path / "net.mkv"), [], "cpu", Ag(), str(yer)) == (20, 0)
    assert gorulen == [True] and not np.array_equal(_oku(tmp_path / "net.mkv")[0], once)


def test_hiz_kare_boyuna_gore_olculur():
    """Aynı hareket 720x1280'de 1,5 kat çok piksel eder; sınırlar 468x832'dedir, duran yerin dokusu silinmesin."""
    r = np.random.default_rng(0)
    desen = cv2.GaussianBlur(r.integers(0, 255, (832, 520, 3), dtype=np.uint8), (0, 0), 3)
    kucuk = [desen[:, 2 * i:2 * i + 468] for i in range(6)]
    buyuk = [cv2.resize(k, (720, 1280), interpolation=cv2.INTER_CUBIC) for k in kucuk]
    (a, hiz_a), (b, hiz_b) = h.maskeler(kucuk), h.maskeler(buyuk)
    assert 1.7 < hiz_a < 2.3 and abs(hiz_a - hiz_b) < 0.15 and abs(float(a.mean()) - float(b.mean())) < 20


def test_keskinlesen_kenar_cevresindeki_renkleri_asmaz():
    class Parlat(torch.nn.Module):
        def forward(self, x):
            return x + 0.5
    k = np.full((2, 32, 32, 3), 100, np.uint8)
    k[:, 8:16, 8:16] = 140
    y = h._isle(Parlat(), k, "cpu")
    assert y[:, 11, 11].max() == 144 and y[:, 28, 28].max() == 104


def test_ag_bir_ve_cok_karede_calisir_boy_degismez():
    torch.manual_seed(0)
    ag = h.DSTNetPlus(c=8, k=1, n=1).eval()
    torch.nn.init.normal_(ag.wave.haar_weights)     # dosyadan gelir, kurulunca sıfırdır
    with torch.no_grad():
        for n in (1, 2, 4):
            x = torch.rand(n, 3, 38, 46)
            y = ag(x)
            assert y.shape == x.shape and torch.isfinite(y).all()
        for i, j in ((3, 0), (0, 3)):               # her kare hem öncekilerden hem sonrakilerden okur
            x2 = x.clone()
            x2[i] = 0
            assert (ag(x2)[j] - y[j]).abs().max() > 0
