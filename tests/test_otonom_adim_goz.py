"""Ayağın yere bastığı an yalnız görüntüden: yürüyen, koşan, arkasını dönüp giden insanda bulunur; duranda, sallananda ve ağır çekimde sessiz kalınır."""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]
import otonom_adim_goz as goz  # noqa: E402
import otonom_ayak as ayak  # noqa: E402
import otonom_uretim as u  # noqa: E402

EN, BOY, GOVDE = 480, 864, 150.0
PROMPT = "A man in his thirties with short dark hair, wearing a brown coat. {} Photorealistic, cinematic."


def beden(basis, kosu=False, bakis="yan", adim_boy=0.5, inis=0.04, ayak=True, n=120, gurultu=0.6, tohum=0):
    """[n, 17, 3]: verilen anlarda (sn) sırayla sol ve sağ ayağı basan insan. bakis: yan (ayak öne gider) ya da arka (ayak kalkar)."""
    t, r = np.arange(n) / goz.FPS, np.random.default_rng(tohum)
    evre = np.interp(t, basis, np.arange(len(basis)), left=np.nan, right=np.nan)
    ilk, son = 1 / (basis[1] - basis[0]), 1 / (basis[-1] - basis[-2])
    evre = np.where(t < basis[0], (t - basis[0]) * ilk, np.where(t > basis[-1], len(basis) - 1 + (t - basis[-1]) * son, evre))
    alcak = goz.KAY[False] / goz.FPS * ilk if not kosu else 0.5 + goz.KAY[True] / goz.FPS * ilk
    y = 300 + 30 * t + inis * GOVDE * np.cos(2 * np.pi * (evre + alcak))
    e = np.zeros((n, 17, 3))
    e[..., 2] = 0.9
    e[..., 0], e[..., 1] = 240, y[:, None]
    e[:, goz.OMUZ, 0] += np.array([-30, 30])
    e[:, goz.KALCA, 0] += np.array([-20, 20])
    e[:, goz.KALCA, 1] += GOVDE
    e[:, goz.YUZ, 1] -= 60
    e[:, goz.BILEK, 0] += np.array([-15, 15])
    e[:, goz.BILEK, 1] = 300 + 30 * t[:, None] + 2.4 * GOVDE
    acik = np.cos(np.pi * evre) if bakis == "yan" else np.sin(np.pi * evre)
    e[:, goz.BILEK, 0 if bakis == "yan" else 1] += adim_boy / 2 * GOVDE * acik[:, None] * np.array([1, -1])
    e[..., :2] += r.normal(0, gurultu, e[..., :2].shape)
    if not ayak:
        e[:, goz.BILEK, 2] = 0.05
    return e


def yakin(bulunan, basis, pay=0.07):
    """Bulunan her an gerçek bir basışa yakın ve içerideki hiçbir basış atlanmamış."""
    ic = [b for b in basis if 0.4 < b < 4.6]
    return all(min(abs(b - x) for b in basis) < pay for x in bulunan) and all(min(abs(b - x) for x in bulunan) < pay for b in ic)


YURUYUS = [0.3 + 0.52 * i for i in range(10)]
KOSU = [0.2 + 0.3 * i for i in range(17)]


@pytest.mark.parametrize("bakis", ["yan", "arka"])
def test_yuruyenin_bastigi_an(bakis):
    an, not_ = goz.anlar(beden(YURUYUS, bakis=bakis, adim_boy=0.8 if bakis == "yan" else 0.25), (EN, BOY))
    assert yakin(an, YURUYUS) and not_.startswith("yürüyüş")


def test_kosanin_bastigi_an():
    for metin_kosu in (True, False):        # metin yalnız "hurries" dese de saniyede üç adım koşudur
        an, not_ = goz.anlar(beden(KOSU, kosu=True, inis=0.06), (EN, BOY), metin_kosu)
        assert yakin(an, KOSU) and not_.startswith("koşu")


def test_ayaklari_kadrajda_olmayan_yuruyen():
    an, not_ = goz.anlar(beden(YURUYUS, ayak=False), (EN, BOY))
    assert yakin(an, YURUYUS) and "kadrajda değil" in not_
    e = beden(YURUYUS)
    e[:, goz.BILEK, 1] = BOY - 2            # model kadrajın altında kalan ayağı alt kenara oturtur
    assert yakin(goz.anlar(e, (EN, BOY))[0], YURUYUS)
    assert goz.anlar(beden(YURUYUS, ayak=False)[:60], (EN, BOY))[0] == []        # ayak görünmüyorsa dört vuruş yetmez


@pytest.mark.parametrize("ad, e", [
    ("ayakları yerinde, bedeni sallanan (boks yapan, halat çeken)", beden(YURUYUS, adim_boy=0.0)),
    ("kıpırdamadan duran", beden(YURUYUS, adim_boy=0.0, inis=0.0)),
    ("ağır çekim", beden([0.3 + 1.1 * i for i in range(5)])),
    ("dalgada sallanan, bacakları suda", beden([0.3 + 1.0 * i for i in range(5)], ayak=False)),
    ("kısa süre görünen", beden(YURUYUS)[:28]),
    ("kimse yok", beden(YURUYUS) * [1, 1, 0.1]),
])
def test_yurumeyende_sessiz(ad, e):
    an, neden = goz.anlar(e, (EN, BOY))
    assert an == [] and neden, ad


@pytest.mark.parametrize("ara", [(0.35, 0.8, 0.45, 0.9), (0.4, 0.7, 0.55, 0.3, 0.75), (0.8, 0.4), (0.5, 0.5, 0.9)])
def test_duzensiz_sallanan_adim_sayilmaz(ara):
    """Ayaklar görünmüyorsa tek kanıt düzendir: işine eğilip kalkan kişi adım atıyor sayılmaz."""
    basis = list(np.cumsum((0.2, *ara * 6)))
    assert goz.anlar(beden(basis, ayak=False), (EN, BOY))[0] == []


@pytest.fixture
def klip(tmp_path):
    yol = str(tmp_path / "p.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "color=gray:s=216x384:r=24:d=5", "-pix_fmt", "yuv420p", yol], check=True)
    return yol


def test_kisi_eklemlerinin_cevresine_daralarak_izlenir(klip):
    gercek, kutular = beden(YURUYUS) * [216 / EN, 384 / BOY, 1], []

    def olc(kare, kutu):
        assert kare.shape == (120, 384, 216, 3)
        kutular.append(kutu)
        return gercek

    e, boyut = goz.izle(klip, olc)
    assert boyut == (216, 384) and np.allclose(e, gercek) and len(kutular) == 3
    assert kutular[0][0].tolist() == [108 - 144, 0, 288, 384]                    # önce bütün kare, 3:4'e tamamlanmış
    x, y, en, boy = kutular[-1].T
    assert np.allclose(en, 0.75 * boy) and (boy < 330).all()
    assert (gercek[..., 1].min(1) > y).all() and (gercek[..., 1].max(1) < y + boy).all()
    assert goz.izle(klip, lambda kare, kutu: gercek * [1, 1, 0.1])[0].shape == (120, 17, 3)      # kimse yoksa düşmez


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    """Görsel ortamın yerine, kaç kez çağrıldığını yazan sahte python."""
    np.save(tmp_path / "e.npy", beden(YURUYUS))
    (tmp_path / "bin").mkdir()
    (tmp_path / "sahte.py").write_text(f"""import json, sys, numpy as np
a = sys.argv[1:]
klipler = json.load(open(a[a.index("--is") + 1]))["klipler"]
open({str(tmp_path / "kac")!r}, "a").write(f"{{len(klipler)}} ")
if "bozuk" in klipler[0]:
    sys.exit("CUDA out of memory")
np.savez(a[a.index("--sonuc") + 1], **{{f"e{{i}}": np.load({str(tmp_path / "e.npy")!r}) for i in range(len(klipler))}}, **{{f"b{{i}}": [{EN}, {BOY}] for i in range(len(klipler))}})
""", encoding="utf-8")
    py = tmp_path / "bin/python"
    py.write_text(f"#!/bin/sh\nexec {sys.executable} {tmp_path / 'sahte.py'} \"$@\"\n")
    py.chmod(0o755)
    monkeypatch.setattr(u, "GORSEL_ENV", str(tmp_path))
    return tmp_path


OKU = lambda yol: pytest.fail("sesi olmayan klibin sesi okunmaz")        # noqa: E731


def test_sesi_olmayan_klipte_adim_goruntuden_konur(ortam, klip):
    """Cosmos3 klibinin yanında .ses.wav yoktur."""
    p = [PROMPT.format("He pushes the heavy wooden door open."), PROMPT.format("He walks along the wet cobblestones.")]
    adim, ozet = ayak.adimlar(p, [klip, klip], 1.1, 5.0, OKU)
    assert yakin([t / 1.1 - 5 for t, _ in adim], YURUYUS) and {z for _, z in adim} == {"tas"}
    assert ozet.startswith("2. sahne tas ") and "adım görüntüden (yürüyüş" in ozet and "1. sahne" not in ozet
    ayak.onden_olc(p, [klip, klip], 5.0)
    assert ayak.adimlar(p, [klip, klip], 1.0, 5.0, OKU)[0]
    assert (ortam / "kac").read_text() == "1 "                                   # aynı klip bir kez ölçülür
    assert ayak.adimlar(p[:1], [klip], 1.0, 5.0, OKU) == ([], "")                # yürüyen yoksa ölçülmez
    np.save(ortam / "e.npy", beden(YURUYUS, adim_boy=0.0))
    goz._OLCULEN.clear()
    adim, ozet = ayak.adimlar(p, [klip, klip], 1.0, 5.0, OKU)
    assert adim == [] and ozet.startswith("2. sahne yok (klibin sesi yok, görüntü: yürüyüş") and "ayak sırası 0.00" in ozet


def test_olcum_duserse_video_dusmez(ortam, klip, monkeypatch):
    p, bozuk = [PROMPT.format("He walks along the wet cobblestones."), PROMPT.format("He opens the heavy wooden door.")], klip.replace("p.mp4", "bozuk.mp4")
    Path(bozuk).write_bytes(b"")
    adim, ozet = ayak.adimlar(p, [bozuk], 1.0, 5.0, OKU)
    assert adim == [] and "CUDA out of memory" in ozet
    ayak.onden_olc(p, [bozuk + ".yok"], 5.0)
    monkeypatch.setattr(u, "GORSEL_ENV", str(ortam / "yok"))                     # görsel ortam kurulu değilse eskisi gibi sessiz
    assert ayak.adimlar(p, [klip], 1.0, 5.0, OKU) == ([], "")


def test_eklem_modeli_denetcininki():
    """Podda ayrıca model inmez: denetçinin sabit sürümlü poz modeli kullanılır."""
    kaynak = (KOK / "video/otonom_adim_goz.py").read_text(encoding="utf-8")
    assert "from otonom_denetci import POZ_MODEL, POZ_SURUM" in kaynak and json.dumps("usyd-community/vitpose-plus-base") in (KOK / "video/otonom_denetci.py").read_text(encoding="utf-8")
