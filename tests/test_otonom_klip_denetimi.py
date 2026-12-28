"""Üretim sürerken klip denetimi: kusurlu klip bir kez yeniden çizilir, sağlam klibe dokunulmaz."""
import json
import os
import shutil
import sys
import types
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("PIL")
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))

import otonom_kandinsky as k  # noqa: E402
import otonom_klip_denetimi as d  # noqa: E402

RNG = np.random.default_rng(3)


def _doku(h=208, w=120, tohum=0):
    """İri lekeli, renkli bir görüntü: gerçek sahne gibi yapısı ve sönük renkleri var."""
    r = np.random.default_rng(tohum)
    gri = np.kron(r.integers(30, 200, (h // 8 * 2, w // 8 * 2, 1)), np.ones((8, 8, 1)))
    return np.clip(gri + r.integers(-12, 13, (1, 1, 3)), 0, 255).astype(np.uint8)


def _klip(kare=121, hiz=2, tohum=0):
    """Dokunun üstünde sabit hızla kayan pencere."""
    x = _doku(tohum=tohum)
    return np.stack([np.roll(x, -i * hiz, 1)[:208, :120] for i in range(kare)])


def test_saglam_klip_gecer():
    assert d.denetle(_klip()) == []
    assert d.denetle(_klip(hiz=7)) == []                    # hızlı kamera: her karede çok fark var, atlama değil


def test_ortada_baska_goruntuye_atlama():
    c = np.concatenate([_klip(60), _klip(61, tohum=5)])
    assert d.atlama_yeri(d.gri(c)) == 60 and d.denetle(c) == ["atlama"]


def test_simsek_ve_isik_degisimi_atlama_sayilmaz():
    c = _klip().astype(np.int16)
    c[50] = np.clip(c[50] + 90, 0, 255)                     # tek karelik şimşek
    c[80:] = np.clip(c[80:] + 45, 0, 255)                   # yanan lamba: görüntü aynı, ışık başka
    assert d.atlama_yeri(d.gri(c.astype(np.uint8))) is None


def test_donuk_karanlik_ve_renk():
    donuk = np.repeat(_doku()[None, :208, :120], 121, 0)
    titreme = np.clip(donuk.astype(np.int16) + RNG.integers(-3, 4, donuk.shape), 0, 255).astype(np.uint8)
    assert d.denetle(donuk) == ["donuk"] and d.denetle(titreme) == ["donuk"]
    kararan = (_klip() * np.linspace(1, 0, 121)[:, None, None, None].clip(0) ** 3).astype(np.uint8)
    assert "karanlik" in d.denetle(kararan)
    patlayan = _klip()
    patlayan[90:, :, :60, 0] //= 4
    patlayan[90:, :, 60:, 2] //= 4
    assert "renk" in d.denetle(patlayan)


@pytest.fixture
def olc(monkeypatch):
    """Klip yerine kusur listesi dolaşır: ciz() -> (kusurlar, ses)."""
    monkeypatch.setattr(d, "denetle", lambda c: list(c))
    monkeypatch.setattr(d, "_yuz_sor", lambda c: False)

    def kur(*sonuclar):
        sira, cagri = list(sonuclar), []

        def ciz(tohum):
            cagri.append(tohum)
            s = sira.pop(0)
            if isinstance(s, Exception):
                raise s
            return s, f"ses{tohum}"
        return ciz, cagri
    return kur


def test_kusurlu_klip_bir_kez_baska_tohumla_cizilir_iyisi_kalir(olc):
    haber = []
    x = d.Denetim(haber.append)
    ciz, cagri = olc([], ["atlama"], [], ["donuk"], ["atlama", "donuk"])
    assert x.en_iyi(ciz, 7, "parça 1/3") == ([], "ses7") and cagri == [7] and not haber
    assert x.en_iyi(ciz, 8, "parça 2/3") == ([], "ses1008")                         # ses de yeni klibin
    assert haber == ["parça 2/3 yeniden çiziliyor, ortasında başka görüntüye atlıyor"]
    assert x.en_iyi(ciz, 9, "parça 3/3") == (["donuk"], "ses9")                      # ikincisi daha kötü: ilki kalır
    assert cagri == [7, 8, 1008, 9, 1009] and x.kalan == 0
    assert x.ozet() == "klip denetimi: 3 klibe bakıldı, 2 yeniden çizim, 0 sn" and d.Denetim().ozet() == ""
    assert "düzeldi" in x.notlar[0] and x.notlar[1].startswith("DİKKAT: parça 3/3 kusurlu kaldı")


def test_videoda_en_cok_iki_yeniden_cizim(olc):
    x = d.Denetim()
    ciz, cagri = olc(["renk"], [], ["renk"], [], ["renk"])
    for t in (1, 2, 3):
        x.en_iyi(ciz, t, f"parça {t}/3")
    assert cagri == [1, 1001, 2, 1002, 3] and "hakkı bitmişti" in x.notlar[-1]


def test_ikinci_cizim_ya_da_denetim_duserse_ilk_klip_kalir(olc, monkeypatch, capsys):
    x = d.Denetim()
    ciz, _ = olc(["donuk"], RuntimeError("bellek"))
    assert x.en_iyi(ciz, 1, "parça 1/1") == (["donuk"], "ses1") and "ikinci çizim düştü" in x.notlar[0]
    monkeypatch.setattr(d, "denetle", lambda c: 1 / 0)
    ciz, cagri = olc(["atlama"])
    assert x.en_iyi(ciz, 2, "p")[1] == "ses2" and cagri == [2] and "bakılamadı" in capsys.readouterr().out
    assert x.ozet().endswith("; 1 bakış çalışmadı (ZeroDivisionError: division by zero)")
    ciz, _ = olc(RuntimeError("ilk çizim"))
    with pytest.raises(RuntimeError, match="ilk çizim"):    # ilk çizimin hatası bugünkü gibi yukarı çıkar
        x.en_iyi(ciz, 3, "p")


def test_yuz_yalniz_sirttan_cekilen_parcada_sorulur(olc, monkeypatch):
    sorulan = []
    monkeypatch.setattr(d, "_yuz_sor", lambda c: (sorulan.append(1), len(sorulan) == 1)[1])
    x = d.Denetim()
    ciz, cagri = olc([], [], [])
    x.en_iyi(ciz, 1, "parça 1/2")
    assert not sorulan
    x.en_iyi(ciz, 2, "parça 2/2", sirttan=True)
    assert cagri == [1, 2, 1002] and len(sorulan) == 2 and "kameraya dönüyor" in x.notlar[0]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_yuz_uretimin_pythonunda_sorulur(monkeypatch, tmp_path):
    py = tmp_path / "py"
    monkeypatch.setenv("MERT_ANA_PYTHON", str(py))
    for yanit, beklenen in (("DÖNDÜ", True), ("DÖNMEDİ", False)):
        py.write_text(f'#!/bin/sh\ntest -s "$2" && test "$3" = 5.0 && echo {yanit}\n')
        py.chmod(0o755)
        assert d._yuz_sor(_klip(120)) is beklenen
    py.write_text("#!/bin/sh\necho yok >&2; exit 1\n")
    with pytest.raises(RuntimeError, match="yok"):
        d._yuz_sor(_klip(120))
    monkeypatch.delenv("MERT_ANA_PYTHON")
    assert d._yuz_sor(_klip(120)) is False


def test_yuz_dondu_ayni_olcuyu_kullanir(monkeypatch):
    import otonom_kapak
    yuz = [[.5, .3, .3, .9, .9]]
    monkeypatch.setattr(otonom_kapak, "yuzleri_olc", lambda _: [[]] * 10 + [yuz] * 15)
    assert d.yuz_dondu("k.mp4", 5.0)
    monkeypatch.setattr(otonom_kapak, "yuzleri_olc", lambda _: [yuz] * 25)          # baştan görünen yüz uydurma değildir
    assert not d.yuz_dondu("k.mp4", 5.0)


def test_cizim_dongusune_bagli(monkeypatch, tmp_path, capsys):
    """Dosyaların üçü de seçilen klibindir; devam parçası seçilen klibin son karesinden sürer; not üretime ulaşır."""
    import otonom_kandinsky_hiz
    import otonom_render as render
    from PIL import Image
    monkeypatch.setattr(otonom_kandinsky_hiz, "metinleri_kodla", lambda *_: True)
    yazilan, ses, bildirim, cagri = {}, {}, [], []
    monkeypatch.setattr(render, "video_yaz", lambda c, yol, fps: yazilan.update({yol: c}))
    monkeypatch.setattr(k, "ses_yaz", lambda s, hiz, yol: ses.update({yol: s}))
    monkeypatch.setattr(render, "ilerleme_bildir", bildirim.append)
    iyi, atlayan = _klip(tohum=1), np.concatenate([_klip(60), _klip(61, tohum=5)])

    class Boru:
        audio_fps = 44100

        def __call__(self, text, seed, **kw):
            cagri.append((seed, kw["image"]))
            c = atlayan if seed == 1 else iyi
            t = types.SimpleNamespace(permute=lambda *_: types.SimpleNamespace(cpu=lambda: types.SimpleNamespace(numpy=lambda: c)))
            return types.SimpleNamespace(frames=[t], audio=[f"ses{seed}"])
    isler = [{"metin": "m", "kare": "a.png", "tohum": 1, "yol": str(tmp_path / "0.mp4")},
             {"metin": "m", "kare": None, "tohum": 2, "yol": str(tmp_path / "1.mp4")}]
    k.ciz(isler, Boru)
    son = isler[0]["yol"] + ".son.png"
    assert cagri == [(1, "a.png"), (1001, "a.png"), (2, son)]
    assert (yazilan[isler[0]["yol"]] == iyi[:-1]).all() and ses[isler[0]["yol"] + ".ses.wav"] == "ses1001"
    assert (np.asarray(Image.open(son)) == iyi[-1]).all()
    assert bildirim[0].startswith("1/2 Görüntü: parça 1/2 yeniden çiziliyor")
    cikti = capsys.readouterr().out
    assert "[klip_denetimi] NOT: parça 1/2 üretim sırasında yeniden çizildi" in cikti
    assert "[klip_denetimi] NOT: klip denetimi: 2 klibe bakıldı, 1 yeniden çizim" in cikti
    monkeypatch.setenv("MERT_KLIP_DENETIMI", "0")
    os.unlink(son)
    cagri.clear()
    k.ciz([{**isler[0], "yol": str(tmp_path / "2.mp4")}], Boru)
    assert cagri == [(1, "a.png")] and "NOT:" not in capsys.readouterr().out


def test_not_uretim_kaydina_girer(monkeypatch, tmp_path):
    yol, notlar = tmp_path / "p.mp4", []
    monkeypatch.setattr(k, "isler_yap", lambda *_: [{"metin": "m", "yol": str(yol), "tohum": 1}])

    def calistir(cmd, sure, ortam):
        assert ortam["MERT_ANA_PYTHON"] == sys.executable and json.loads(Path(cmd[cmd.index("--isler") + 1]).read_text())
        yol.write_bytes(b"x")
        return 0, "[klip_denetimi] NOT: parça 1/1 üretim sırasında yeniden çizildi (x), düzeldi\n[otonom_kandinsky] ÖZET: tamam\n"
    assert k.uret("p", 1, "k", 1, "e", str(tmp_path), str(tmp_path), calistir, notlar) == [str(yol)]
    assert notlar == ["görüntü 1x5 sn Kandinsky (tamam)", "parça 1/1 üretim sırasında yeniden çizildi (x), düzeldi"]
