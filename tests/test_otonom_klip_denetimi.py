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
    monkeypatch.setattr(d, "_yuz_sor", lambda c, soru="sirt": False)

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
    assert x.ozet() == "DİKKAT: klip denetimi eksik kaldı: 2 klibin 1 tanesinde bakış çalışmadı, 1 yeniden çizim, 0 sn (ZeroDivisionError: division by zero)"
    ciz, _ = olc(RuntimeError("ilk çizim"))
    with pytest.raises(RuntimeError, match="ilk çizim"):    # ilk çizimin hatası bugünkü gibi yukarı çıkar
        x.en_iyi(ciz, 3, "p")


def test_yuz_yalniz_sirttan_cekilen_parcada_sorulur(olc, monkeypatch):
    sorulan = []
    monkeypatch.setattr(d, "_yuz_sor", lambda c, soru="sirt": (sorulan.append(1), len(sorulan) == 1)[1])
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


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_olcum_gercek_komutla_kosar_kutuphanesi_eksik_python_tek_satirla_yazilir(monkeypatch, tmp_path):
    """bipddbg3: üretimin python'u sanılan yorumlayıcıda cv2 yoktu, nota yarım bir hata izi düştü. Burada sahte yanıt yok, dosya gerçekten çalışır."""
    py = tmp_path / "ciplak"
    py.write_text(f'#!/bin/sh\nexec "{sys.executable}" -S "$@"\n')           # kurulu kütüphaneleri görmeyen python
    py.chmod(0o755)
    monkeypatch.setenv("MERT_ANA_PYTHON", str(py))
    with pytest.raises(RuntimeError, match=r"^ModuleNotFoundError: No module named '\w+'$"):
        d._yuz_sor(_klip(48), "bas")
    py.write_text("#!/bin/sh\nexit 9\n")
    with pytest.raises(RuntimeError, match="9 koduyla"):
        d._yuz_sor(_klip(48), "bas")
    pytest.importorskip("cv2")
    try:
        __import__("otonom_yuz").bulucu_yolu()
    except OSError as exc:
        pytest.skip(f"yüz bulucu inmedi: {exc}")
    monkeypatch.setenv("MERT_ANA_PYTHON", sys.executable)
    assert d._yuz_sor(_klip(48), "bas") is False and d._yuz_sor(_klip(48)) is False


def test_olculemeyen_klip_bakilmis_sayilmaz(olc, monkeypatch):
    import otonom_klip_goz
    import otonom_kalite

    def dus(hata):
        raise RuntimeError(hata)
    monkeypatch.setattr(d, "_yuz_sor", lambda c, soru="sirt": dus("ModuleNotFoundError: No module named 'cv2'"))
    goz = [lambda: dus("klip gözü: ModuleNotFoundError: No module named 'transformers'"), list, list]
    monkeypatch.setattr(otonom_klip_goz, "bak", lambda c, m: goz.pop(0)())
    x, metin = d.Denetim(), "He strikes the beam." + TARIF.format(ADAM)
    ciz, _ = olc([], [], [])
    for t in (1, 2, 3):
        x.en_iyi(ciz, t, f"parça {t}/3", metin=metin)
    assert x.ozet() == ("DİKKAT: klip denetimi eksik kaldı: 3 klibin 3 tanesinde bakış çalışmadı, 0 yeniden çizim, 0 sn (RuntimeError: ModuleNotFoundError: "
                        "No module named 'cv2'; RuntimeError: klip gözü: ModuleNotFoundError: No module named 'transformers')")
    assert otonom_kalite.kusurlar([x.ozet()], 3, 3) == []                          # denetimin aksaması videonun kusuru değildir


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
    monkeypatch.setenv("MERT_GORSEL_ENV", str(tmp_path / "yok"))                  # kare ortamı kurulu makinede de aynı yanıt
    yol, notlar = tmp_path / "p.mp4", []
    monkeypatch.setattr(k, "isler_yap", lambda *_: [{"metin": "m", "yol": str(yol), "tohum": 1}])

    def calistir(cmd, sure, ortam):
        assert ortam["MERT_ANA_PYTHON"] == sys.executable and json.loads(Path(cmd[cmd.index("--isler") + 1]).read_text())
        yol.write_bytes(b"x")
        return 0, "[klip_denetimi] NOT: parça 1/1 üretim sırasında yeniden çizildi (x), düzeldi\n[otonom_kandinsky] ÖZET: tamam\n"
    assert k.uret("p", 1, "k", 1, "e", str(tmp_path), str(tmp_path), calistir, notlar) == [str(yol)]
    assert notlar == ["görüntü 1x5 sn Kandinsky (tamam)", "parça 1/1 üretim sırasında yeniden çizildi (x), düzeldi"]


KAFA, UFAK = [[.45, .36, .37, .9, .8]], [[.5, .3, .08, .9, .9]]


def test_bas_kadrajdan_cikip_donmezse_yakalanir():
    assert d.bas_cikti([KAFA] * 5 + [[]] * 15)                                  # b5t229ac'ın 2. klibi, saniyede 4 ölçüm
    assert d.bas_cikti([[], *[KAFA] * 6, *[[]] * 13])                           # bir karede bulunamayan yüz ölçüyü bozmaz
    assert not d.bas_cikti([KAFA] * 7 + [[]] * 7 + [KAFA] * 6)                  # geri dönen baş
    assert d.bas_cikti([KAFA] * 18 + [[]] * 2)                                  # Cosmos3, 2 Ocak: işini bitiren kişi son yarım saniyede çıkıyor
    assert not d.bas_cikti([KAFA] * 19 + [[]])                                  # son karede bulunamayan yüz
    assert not d.bas_cikti([UFAK] * 8 + [[]] * 12)                              # uzaktaki küçük yüzü bulucu kaçırabilir
    assert not d.bas_cikti([[]] * 20) and not d.bas_cikti([[]] * 5 + [KAFA] * 3 + [[]] * 12)


TARIF = (" The place never changes: everything in the background stays exactly where it is. Real live-action drama film footage, 50mm lens. {} "
         "Second character: Mira, a 5-year-old girl. Key object: the axe. Interior of an attic.")
ADAM = "A man in his mid-forties, lean and weathered, wearing a charcoal shirt."


@pytest.mark.parametrize("sahne", [
    "He spots a small hand reaching through the gap. Close-up shot, shallow depth of field, static camera locked on a tripod.",
    "He lifts the lid. A close-up of the face, handheld shot.",
    "He lifts the bottle, the tension leaves his body. A waist-up medium shot moves alongside the action.",
])
def test_insanin_basi_kadrajda_kalmali(sahne):
    assert d.basi_kalmali(sahne + TARIF.format(ADAM))
    assert not d.basi_kalmali(sahne + TARIF.format("A copper robot with one round eye."))
    assert not d.basi_kalmali(sahne + TARIF.format("A ginger cat with a white chest."))


@pytest.mark.parametrize("sahne", [
    "He turns away from the window.", "She walks away down the corridor.", "He dives into the dark water.", "He runs out of frame.",
    "He grips the rail. The camera does a close-up of his hand gripping the rail.", "He ties the knot. Close-up on his hands.",
    "He stands still. The camera tilts down to the boots.", "Seen from behind, he opens the gate.",
])
def test_metin_istiyorsa_basin_cikmasi_kusur_degildir(sahne):
    assert not d.basi_kalmali(sahne + TARIF.format(ADAM))


def test_kadraj_denetimi_metne_gore_sorulur_ve_yeniden_cizdirir(olc, monkeypatch):
    sorulan = []
    monkeypatch.setattr(d, "_yuz_sor", lambda c, soru="sirt": (sorulan.append(soru), len(sorulan) == 1)[1])
    x, metin = d.Denetim(), "He strikes the beam." + TARIF.format(ADAM)
    ciz, cagri = olc([], [], [], [])
    x.en_iyi(ciz, 1, "parça 1/3", metin=metin)
    assert cagri == [1, 1001] and sorulan == ["bas", "bas"] and x.notlar == ["parça 1/3 üretim sırasında yeniden çizildi (kahramanın başı kadrajdan çıkıyor), düzeldi"]
    x.en_iyi(ciz, 2, "parça 2/3", metin="He turns away." + TARIF.format(ADAM))
    x.en_iyi(ciz, 3, "parça 3/3", sirttan=True, metin=metin)
    assert cagri == [1, 1001, 2, 3] and sorulan == ["bas", "bas", "sirt"]
    monkeypatch.setattr(d, "basi_kalmali", lambda m: 1 / 0)                      # metin okunamazsa klip yine çizilir, not düşer
    ciz, cagri = olc([])
    assert x.en_iyi(ciz, 4, "p", metin=metin) == ([], "ses4") and "ZeroDivisionError" in x.ozet()


def test_yeniden_cizim_hakki_parca_sayisi_kadar(olc):
    x = d.Denetim(parca=4)
    ciz, cagri = olc(*[["renk"], []] * 4)
    for t in range(1, 5):
        x.en_iyi(ciz, t, f"parça {t}/4")
    assert len(cagri) == 8 and x.kalan == 0 and "4 yeniden çizim" in x.ozet() and d.Denetim(parca=1).kalan == d.EN_COK


def test_klip_gozunun_bulgusu_yeniden_cizdirir_hatasi_klibi_bozuk_saymaz(olc, monkeypatch):
    import otonom_klip_goz
    yanit, sorulan = [["esya", "bakis"], ["bakis"], RuntimeError("klip gözü: kart dolu")], []

    def bak(c, metin):
        sorulan.append(metin)
        y = yanit.pop(0)
        if isinstance(y, Exception):
            raise y
        return y
    monkeypatch.setattr(otonom_klip_goz, "bak", bak)
    monkeypatch.setattr(d, "basi_kalmali", lambda m: False)
    x = d.Denetim()
    ciz, cagri = olc([], [], [], [])
    assert x.en_iyi(ciz, 1, "parça 1/3", metin="m1")[1] == "ses1001"
    assert x.notlar == ["parça 1/3 üretim sırasında yeniden çizildi (elindeki eşya başka bir şeye dönüşüyor, kişi işini bırakıp kameraya bakıyor), "
                        "kalan kusur: kişi işini bırakıp kameraya bakıyor"]
    assert x.en_iyi(ciz, 2, "parça 2/3", metin="m2")[1] == "ses2" and "kart dolu" in x.ozet()
    x.en_iyi(ciz, 3, "parça 3/3")                                                 # metni verilmeyen klibe gözle bakılmaz
    assert sorulan == ["m1", "m1", "m2"] and cagri == [1, 1001, 2, 3]


@pytest.mark.parametrize("ilk,yeni,secilen", [(3.09, 1.64, "ses1001"), (2.0, 1.7, "ses1"), (1.64, 3.09, "ses1")])
def test_iki_cizim_de_kameraya_bakiyorsa_az_bakan_kalir(olc, monkeypatch, ilk, yeni, secilen):
    import otonom_kalite
    import otonom_klip_goz
    sira, son = [ilk, yeni], []
    monkeypatch.setattr(otonom_klip_goz, "bak", lambda c, m: (son.append(sira.pop(0)), ["bakis"])[1])
    monkeypatch.setattr(otonom_klip_goz, "son_bakis", lambda: son[-1])
    monkeypatch.setattr(d, "basi_kalmali", lambda m: False)
    x = d.Denetim()
    ciz, _ = olc([], [])
    assert x.en_iyi(ciz, 1, "parça 3/4", metin="m")[1] == secilen
    if secilen == "ses1001":
        assert x.notlar == ["parça 3/4 üretim sırasında yeniden çizildi (kişi işini bırakıp kameraya bakıyor), kameraya bakış azaldı, bitmedi, "
                            "kalan kusur: kişi işini bırakıp kameraya bakıyor"]
    else:
        assert x.notlar == ["DİKKAT: parça 3/4 kusurlu kaldı (kişi işini bırakıp kameraya bakıyor), ikinci çizim de düzeltmedi"]
    assert [k["kod"] for k in otonom_kalite.kusurlar(x.notlar, 4, 4)] == ["bakis"]     # iki durumda da kalan kusur bildirilir


def test_az_bakan_cizim_baska_kusur_getirirse_secilmez(olc, monkeypatch):
    import otonom_klip_goz
    sira = [(3.0, ["bakis"]), (1.6, ["esya", "bakis"])]
    son = []
    monkeypatch.setattr(otonom_klip_goz, "bak", lambda c, m: (son.append(sira.pop(0)), son[-1][1])[1])
    monkeypatch.setattr(otonom_klip_goz, "son_bakis", lambda: son[-1][0])
    monkeypatch.setattr(d, "basi_kalmali", lambda m: False)
    x = d.Denetim()
    ciz, _ = olc([], [])
    assert x.en_iyi(ciz, 1, "parça 1/1", metin="m")[1] == "ses1" and "düzeltmedi" in x.notlar[0]


@pytest.mark.parametrize("ad,toplam,sonu,tohumlar", [
    ("parça 3/3", .95, [0] * 21 + [.9, .9, .88, .9], [1, 1001]),                       # clbi6f7x: film kameraya bakarak bitiyor
    ("parça 3/3", .87, [0] * 19 + [.57, .74, .88, 0, 0, 0], [1, 1001]),                 # e0r6w7s4: dönüp gülümsüyor, sonra işine bakıyor
    ("parça 3/3", .95, [0, .9, .9, 0, .9, .9, 0, .9] + [0] * 17, [1]),                 # göz kayıyor, kesintisiz değil
    ("parça 3/3", .32, None, [1]),                                                     # bakış yoksa bir daha sorulmaz
    ("parça 2/3", .95, [0] * 18 + [.9] * 4 + [0] * 3, [1]),                            # filmin ortasında kısa bakış kusur değil
    ("parça 3/13", .95, [0] * 18 + [.9] * 5 + [0] * 2, [1, 1001]),                     # bir saniyelik bakış her klipte kusur
])
def test_kisa_ama_kesintisiz_bakis(olc, monkeypatch, ad, toplam, sonu, tohumlar):
    import otonom_klip_goz as goz
    sorulan, toplamlar = [], [toplam, .02]
    monkeypatch.setattr(goz, "bak", lambda c, m: (monkeypatch.setattr(goz._GOZ, "bakis", toplamlar.pop(0)), [])[1])
    monkeypatch.setattr(goz._GOZ, "kapali", False)
    monkeypatch.setattr(goz._GOZ, "sor", lambda kareler, soru: (sorulan.append((len(kareler), soru)), [sonu])[1])
    monkeypatch.setattr(d, "basi_kalmali", lambda m: False)
    monkeypatch.setattr(d, "denetle", lambda c: [])
    x, cagri = d.Denetim(), []
    x.en_iyi(lambda t: (cagri.append(t), (_klip(24), None))[1], 1, ad, metin="m")
    assert cagri == tohumlar and sorulan == ([(25, [goz.BAKIYOR])] if sonu else [])
    assert x.notlar == ([f"{ad} üretim sırasında yeniden çizildi (kişi işini bırakıp kameraya bakıyor), düzeldi"] if len(tohumlar) > 1 else []) and not x.hatalar


@pytest.mark.parametrize("puan,metin,kusur", [
    ([.05, .84, .88, .87], "He climbs the slope. Three-quarter front tracking shot, steady.", True),     # edlce93w'nin ilk klibi: ayaklık 1,7. saniyede giriyor
    ([.05, .84, .88, .87], "He waits. Close-up shot, static camera locked on a tripod.", True),          # kendi kamera sözümüz filmin konusu değil
    ([.05, .1, .2, .9], "He climbs the slope.", False),                                                  # tek karede yanılma
    ([.9, .9, .9, .9], "He climbs the slope.", False),                                                   # ilk karede duran alet denetçinin işi
    (None, "The photographer lifts his camera, then walks on.", False),                                   # filmin konusu çekim: sorulmaz
])
def test_kadraja_giren_cekim_aleti(monkeypatch, puan, metin, kusur):
    import otonom_klip_goz as goz
    sorulan = []
    monkeypatch.setenv("MERT_ANA_PYTHON", sys.executable)
    monkeypatch.delenv("MERT_KLIP_GOZ", raising=False)
    monkeypatch.setattr(goz._GOZ, "kapali", False)
    monkeypatch.setattr(goz._GOZ, "sor", lambda kareler, soru: (sorulan.append(len(kareler)), [puan])[1])
    assert d._alet_girdi(_klip(24), metin) is kusur and sorulan == ([4] if puan else [])
    monkeypatch.setattr(goz._GOZ, "kapali", True)
    assert not d._alet_girdi(_klip(24), metin) and len(sorulan) == (1 if puan else 0)


@pytest.mark.parametrize("puan,metin,soru,kusur", [
    ([.95, .95, .02, .02], "He runs, gentle push-in, his face turned up, the repaired kite whole in the sky above him.", "a kite", True),     # ek0jwjvo'nun son klibi
    ([.95, .95, .9, .9], "He waits, him and the dog both whole in the frame.", "a dog", False),
    ([.95, .95, .02, .8], "He waits, him and the dog both whole in the frame.", "a dog", False),          # tek karede bulunamayan şey yitmiş sayılmaz
    ([.3, .2, .02, .02], "He holds its rope, the eagle whole in the frame.", "an eagle", False),          # baştan görünmüyordu
    (None, "He waits, him and the old man both whole in the frame.", None, False),                        # kişiye yüzünden bakılır
    (None, "They wait, all of them whole in the frame.", None, False),
    (None, "He flies the kite.", None, False),
])
def test_butun_kalacak_sey_kadrajdan_cikarsa_yakalanir(monkeypatch, puan, metin, soru, kusur):
    import otonom_klip_goz as goz
    sorulan = []
    monkeypatch.setenv("MERT_ANA_PYTHON", sys.executable)
    monkeypatch.delenv("MERT_KLIP_GOZ", raising=False)
    monkeypatch.setattr(goz._GOZ, "kapali", False)
    monkeypatch.setattr(goz._GOZ, "sor", lambda kareler, s: (sorulan.extend(s), [puan])[1])
    assert d._yitti(_klip(24), metin) is kusur and sorulan == ([f"Can you see {soru} in this image?"] if soru else [])
    y = d.bakisli_metin(metin)
    assert "push-in" not in y and ("same distance" in y) == ("push-in" in metin)


_YER = "The place never changes: same. A man. Second character: the dog, a Labrador. Third character: her aunt, old."


@pytest.mark.parametrize("metin,eklenen", [
    (f"He feels the gate give way. The dog's ears perk up. {_YER} <AUDCAP>x<ENDAUDCAP>", "His face and eyes stay turned toward the dog from start to end. The place never"),
    (f"She smiles in relief. {_YER}", "Her face and eyes stay turned toward the scene around her from start to end. The place never"),   # köpek bu klipte yok
    (f"Her aunt smiles at her. {_YER}", "Her face and eyes stay turned toward her aunt from start to end."),
    (f"He leans harder. Focused, eyes fixed on stone. The dog lunges. {_YER}", "turned toward stone from start to end."),        # metnin dediği yer köpekten önce gelir
    (f"He works, eyes fixed on the shifting logs; the dog waits. {_YER}", "turned toward the shifting logs from start to end."),
    ("He smiles. <AUDCAP>x<ENDAUDCAP>", "He smiles. His face and eyes stay turned toward the scene around him from start to end. <AUDCAP>"),
    ("He smiles.", "around him from start to end."),
    (f"He rows. His face stays turned toward the shore from start to end. {_YER}", None),
    (f"He rows. The framing never changes: the face, turned toward the kitten, stays in view. {_YER}", None),
    ("The gate opens slowly.", None),
])
def test_kameraya_bakan_klibin_metnine_bakacagi_yer_yazilir(metin, eklenen):
    y = d.bakisli_metin(metin)
    assert (y == metin) if eklenen is None else (eklenen in y and len(y) > len(metin) and d.bakisli_metin(y) != metin)
    import otonom_klip_goz
    assert not otonom_klip_goz._ISTENEN.search(y)


_TEMPO = "Natural motion at real-time speed, exactly as fast as in real life."


@pytest.mark.parametrize("is_,eklenen", [
    ("He smiles, then secures the basket to a branch.", "to a branch. Then he stays right where he is and keeps watching it. Natural motion"),
    ("Her hands tie the rope.", "Then she stays right where she is and keeps watching it. Natural"),
    ("They tie the rope.", "Then they stay right where they are and keep watching it. Natural"),
    ("He walks along the fence.", None),
    ("He ties the rope and heads out of frame.", None),
    ("He ties the rope. Then he stays right where he is.", None),
    ("The gate opens slowly.", None),
])
def test_isi_biten_kisinin_yerinde_kalisi_yazilir(is_, eklenen):
    y = d.bakisli_metin(f"{is_} {_TEMPO} {_YER}")
    assert eklenen in y if eklenen else "keeps watching it" not in y
    assert "right where" not in d.bakisli_metin(f"{is_} All movement is fast. {_YER}").replace(is_, "")


@pytest.mark.parametrize("kusur,metinli,giden", [("kadraj", True, "right where he is"), ("bakis", True, "dog"), ("bakis", False, None), ("esya", True, None)])
def test_ikinci_cizime_duzeltilmis_metin_gider(monkeypatch, kusur, metinli, giden):
    bulunan, cagri, sorulan = [[kusur], []], [], []
    monkeypatch.setattr(d, "_kusurlar", lambda c, s, h, b, metin, son: (sorulan.append(metin), bulunan.pop(0))[1])
    metin = f"He smiles at the dog. {_TEMPO} {_YER}"
    ciz = (lambda t, metin=None: (cagri.append((t, metin)), ("klip", None))[1]) if metinli else (lambda t: (cagri.append((t, None)), ("klip", None))[1])
    x = d.Denetim()
    x.en_iyi(ciz, 1, "parça 1/2", metin=metin)
    assert [t for t, _ in cagri] == [1, 1001] and cagri[0][1] is None and (giden in cagri[1][1] if giden else cagri[1][1] is None)
    assert sorulan == [metin] * 2 and "düzeldi" in x.notlar[0]       # denetim filmin kendi metnine göre sorar
