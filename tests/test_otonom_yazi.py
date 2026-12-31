"""Karedeki uydurma yazının bulunup silinmesi (otonom_yazi)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "video"))

import otonom_yazi as y  # noqa: E402

Image = pytest.importorskip("PIL.Image")


def _kare():
    g = Image.new("RGB", (704, 1280), (30, 90, 170))
    g.paste((255, 255, 255), (400, 600, 480, 620))          # teknenin adı
    return g


def _bul(g):
    """Beyaz piksel kaldıysa yazı duruyor."""
    return [(396, 596, 484, 624)] if g.getpixel((440, 610))[0] > 200 else []


def test_yazi_silinir_gerisi_degismez():
    kare, istenen = _kare(), []

    def ciz(parca, j):
        istenen.append(parca.size)
        return Image.new("RGB", parca.size, (30, 90, 170))

    yeni, silinen, kalan = y.sil(kare, _bul, lambda g: [0.9, 0.8], ciz)
    assert (silinen, kalan, istenen) == (1, 0, [(y.PARCA, y.PARCA)])
    assert yeni.getpixel((440, 610)) == (30, 90, 170) and yeni.size == kare.size
    assert kare.getpixel((440, 610)) == (255, 255, 255)                 # verilen kare yerinde değişmez


@pytest.mark.parametrize("puan", [[0.2, 0.9], [0.9, 0.1], [], None])     # pencere sırası, kitap sayfası, düşen denetçi
def test_yazi_degilse_dokunulmaz(puan):
    kare = _kare()
    assert y.sil(kare, _bul, lambda g: puan, lambda *a: pytest.fail("çizilmemeli")) == (kare, 0, 0)


def test_silinemeyen_yazida_kare_eskisi_gibi_kalir():
    kare, deneme = _kare(), []

    def ciz(parca, j):
        deneme.append(j)
        return Image.new("RGB", parca.size, (255, 255, 255))

    assert y.sil(kare, _bul, lambda g: [0.9, 0.9], ciz) == (kare, 0, 1) and deneme == [0, 1]


SATIRLAR = [(300, 600, 400, 630), (305, 640, 395, 652), (302, 658, 398, 670), (300, 680, 400, 696)]


def test_alt_alta_satirlar_birlikte_silinir():
    # İlaç etiketi (31 Aralık): satırlar tek tek silinince komşusu kutuya değiyor, dördün ikisi kalıyordu
    kare, istenen = Image.new("RGB", (704, 1280), (220, 210, 190)), []
    for x in SATIRLAR:
        kare.paste((20, 20, 20), x)

    def ciz(parca, j):
        istenen.append(j)
        return Image.new("RGB", parca.size, (220, 210, 190))

    bul = lambda g: [x for x in SATIRLAR if g.getpixel(((x[0] + x[2]) // 2, (x[1] + x[3]) // 2))[0] < 100]  # noqa: E731
    yeni, silinen, kalan = y.sil(kare, bul, lambda g: [0.9, 0.9], ciz)
    assert (silinen, kalan, istenen, bul(yeni)) == (1, 0, [0], [])


def test_yarisi_silinen_yazinin_artani_bir_kez_daha_cizdirilir():
    kare, istenen = Image.new("RGB", (704, 1280), (220, 210, 190)), []
    for x in SATIRLAR:
        kare.paste((20, 20, 20), x)
    bul = lambda g: [x for x in SATIRLAR if g.getpixel(((x[0] + x[2]) // 2, (x[1] + x[3]) // 2))[0] < 100]  # noqa: E731

    def ciz(parca, j):
        istenen.append(j)
        g = Image.new("RGB", parca.size, (220, 210, 190))
        if len(istenen) < 3:
            g.paste((20, 20, 20), (0, int(parca.size[1] * 0.62), *parca.size))       # ilk iki denemede en alttaki satır durur
        return g

    yeni, silinen, kalan = y.sil(kare, bul, lambda g: [0.9, 0.9], ciz)
    assert (silinen, kalan, bul(yeni)) == (1, 0, []) and istenen == [0, 1, 0]


@pytest.mark.parametrize("kutular, sayi", [([(0, 0, 50, 10), (200, 0, 260, 10)], 2), ([(0, 0, 50, 10), (0, 60, 50, 70)], 2), ([(0, 0, 50, 10), (10, 15, 60, 25), (12, 30, 55, 40)], 1), ([], 0)])
def test_obekle(kutular, sayi):
    assert len(y.obekle(kutular)) == sayi


def test_silinen_parca_yalniz_yazinin_ustune_konur_ve_rengi_cevresine_uyar():
    kare = _kare()
    kare.paste((200, 60, 60), (0, 0, 704, 500))
    # Parça bordayı biraz koyu, üstteki kırmızıyı bambaşka çizdi: kare yalnız yazının yerinde değişir, orada da bordanın kendi rengi olur
    yeni = y.sil(kare, _bul, lambda g: [0.9, 0.9], lambda parca, j: Image.new("RGB", parca.size, (20, 70, 145)))[0]
    assert max(abs(a - b) for a, b in zip(yeni.getpixel((440, 610)), (30, 90, 170))) <= 1
    assert yeni.getpixel((440, 400)) == (200, 60, 60) and yeni.getpixel((340, 610)) == (30, 90, 170)


@pytest.mark.parametrize("kutu", [(0, 0, 40, 10), (690, 1270, 704, 1280), (100, 600, 700, 700), (300, 10, 320, 1270)])
def test_cevresi_karenin_icinde_kalir(kutu):
    a = y.cevresi(kutu, 704, 1280)
    assert 0 <= a[0] < a[2] <= 704 and 0 <= a[1] < a[3] <= 1280 and a[2] - a[0] == a[3] - a[1]
    assert a[0] <= kutu[0] and a[2] >= min(kutu[2], a[0] + 704)


@pytest.mark.parametrize("metin, sonuc", [
    ("A sprinter wearing a red tank top with the number 7.", True), ("He writes on the blackboard.", True), ("A stone with an inscription.", True),
    ('A wooden sign that reads "BREAD".', True), ("An old fisherman beside a blue wooden boat.", False), ("She reads a letter by the window.", False),
    ("A numb hand grips the rope.", False), ("A menu board hangs behind the counter.", True)])
def test_yazinin_istendigi_sahne(metin, sonuc):
    assert y.istenir(metin) is sonuc


def test_satirlar_haritadan_kutu_cikarir():
    pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    p = np.zeros((960, 544), "float32")
    p[400:408, 200:300] = 0.95          # yazı satırı
    p[700:702, 10:12] = 0.95            # birkaç piksellik leke
    p[100:110, 50:90] = 0.5             # emin olunmayan yer
    (x0, y0, x1, y1), = y.satirlar(p, 704 / 544, 1280 / 960, 704, 1280)
    assert x0 < 200 * 704 / 544 and x1 > 300 * 704 / 544 and y0 < 400 * 1280 / 960 and y1 > 408 * 1280 / 960
    assert y1 - y0 < 40


def test_inen_dosyanin_ozeti_tutmazsa_kullanilmaz(tmp_path, monkeypatch):
    import io

    monkeypatch.setenv("HF_HOME", str(tmp_path / "hf"))
    monkeypatch.setattr(y.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(b"baska dosya"))
    with pytest.raises(ValueError):
        y._dosya()
    assert not (tmp_path / "hf").exists()


# --- kare akışı ----------------------------------------------------------------
HEPSI = "An old fisherman of seventy, white beard, wearing a navy wool sweater. A stone pier with a blue wooden boat. Key object: the lantern, a small brass lantern. "
SON = " Medium shot, eye-level. Photorealistic film still"


def _akis(tmp_path, monkeypatch, olay="He lifts the lantern.", acik="1", yazili=lambda no: True, dusen=False):
    """kareleri_uret'in sahte çizicisi: silme sözüyle gelen her çizim yazısızdır, ötekiler yazili(kaçıncı çizim) ise yazılı."""
    import otonom_kareler as k

    monkeypatch.setenv("MERT_YAZI_SIL", acik)
    cizilen = []

    def ciz(pipe, kod, w, h, tohum, cihaz, referanslar=None):
        temiz = kod == y.SILME
        cizilen.append((kod, w, h, referanslar))
        g = Image.new("RGB", (w, h), (30, 90, 170))
        if not temiz and yazili(len(cizilen) - 1):
            g.paste((255, 255, 255), (100, 300, 140, 310))
        return g

    def bul(g):
        return [(98, 298, 142, 312)] if g.getpixel((120, 305))[0] > 200 else []

    def yukle():
        if dusen:
            raise OSError("ağ yok")
        return bul

    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.6 for _ in a])
    monkeypatch.setattr(k, "ciz", ciz)
    monkeypatch.setattr(y, "bulucu_yukle", yukle)
    s = k.kareleri_uret([HEPSI + olay + SON, HEPSI + "He looks at the sea." + SON], 352, 640, 42, 1, str(tmp_path), "cpu",
                        denetci=lambda c: lambda g, soru: [1.0 for _ in soru])
    return s, cizilen


def test_uydurma_yazi_ana_karede_esyada_ve_sahnelerde_silinir(tmp_path, monkeypatch):
    s, cizilen = _akis(tmp_path, monkeypatch)
    silmeler = [x for x in cizilen if x[0] == y.SILME]
    assert s["yazi"] == [4, 0] and len(silmeler) == 4 and all(x[1:3] == (y.PARCA, y.PARCA) and len(x[3]) == 1 for x in silmeler)           # eşya, ana, iki sahne
    for yol in [s["ana"], *s["kareler"], *map(str, tmp_path.glob("nesne_*.png"))]:
        assert Image.open(yol).convert("RGB").getpixel((120, 305))[0] < 60, yol


def test_yazi_isteyen_sahnede_yazi_kalir(tmp_path, monkeypatch):
    s, _ = _akis(tmp_path, monkeypatch, "He lifts the lantern beside a sign that reads HARBOR.")
    assert [Image.open(x).convert("RGB").getpixel((120, 305))[0] > 200 for x in s["kareler"]] == [True, False]


@pytest.mark.parametrize("ek", [{"acik": "0"}, {"dusen": True}, {"yazili": lambda no: False}])
def test_kapaliyken_inmeyince_ve_yazi_yokken_kare_ayni_cizilir(tmp_path, monkeypatch, ek):
    s, cizilen = _akis(tmp_path, monkeypatch, **ek)
    assert len(s["kareler"]) == 2 and s["yazi"] == [0, 0] and not [x for x in cizilen if x[0] == y.SILME]
