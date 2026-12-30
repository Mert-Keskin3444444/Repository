"""Altyazı stilleri ve yazılı kapak: zamanlama, taşma, katman hizası, videoya gerçekten basılması ve kapağın kare/yer seçimi."""
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]

import otonom_altyazi as a  # noqa: E402
import otonom_audio as oa  # noqa: E402
import otonom_kapak as k  # noqa: E402

FFMPEG = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
KELIMELER = [(0.0, 0.4, "Baykuş,"), (0.5, 0.9, "kırık"), (1.0, 1.5, "kanatlarını"), (2, 2.4, "Son"), (2.4, 2.8, "anda.")]
GORUNUR = [s for s in a.STILLER if s != "yok"]


def _satirlar(yol):
    return [x for x in Path(yol).read_text(encoding="utf-8").splitlines() if x.startswith("Dialogue")]


def _duz(satir):
    return re.sub(r"\{[^}]*\}", "", satir.split(",,", 2)[-1])


def test_stiller_telegram_listesiyle_ve_tonlarla_ayni():
    js = (KOK / "video/telegram/gorunum.js").read_text(encoding="utf-8")
    blok = re.search(r"export const ALTYAZILAR = \{(.*?)\n\};", js, re.S).group(1)
    assert set(re.findall(r"^\s*(\w+):", blok, re.M)) == set(a.STILLER) | {"oto"}
    assert set(a.TONLAR) == set(oa.RUHLAR) and all(s in a.STILLER for s, _ in a.TONLAR.values())


def test_oto_tona_gore_secer_kullanicinin_secimi_ezilmez():
    assert a.stil_sec("oto", "korku")[0] == "neon" and a.stil_sec("uydurma", "eglence")[0] == "tek"
    assert a.stil_sec("karaoke", "korku") == ("karaoke", a.TONLAR["korku"][1])


@pytest.mark.parametrize("stil", GORUNUR)
def test_yazi_soz_boyunca_ayni_yerde_kalir_ve_katmanlar_cakisir(tmp_path, stil):
    a.yaz(KELIMELER, 1080, 1920, "", 3.0, str(tmp_path / "a.ass"), stil)
    assert "WrapStyle: 2" in (tmp_path / "a.ass").read_text(encoding="utf-8")
    govde = [x for x in _satirlar(tmp_path / "a.ass") if x.startswith("Dialogue: 1")]
    isik = [x for x in _satirlar(tmp_path / "a.ass") if x.startswith("Dialogue: 0")]
    hepsi = " ".join(_duz(x).replace("\\N", " ") for x in govde)
    assert all(w in hepsi for w in ("BAYKUŞ,", "KANATLARINI", "ANDA."))
    if isik:        # ışıma aynı yazıyı aynı boyda taşımazsa yazıdan kayar
        assert [(_duz(x), re.findall(r"\\fs\d+", x), x.split(",")[1:3]) for x in isik] == [(_duz(x), re.findall(r"\\fs\d+", x), x.split(",")[1:3]) for x in govde]
    if stil not in ("tek", "karaoke"):
        assert len({_duz(x) for x in govde[:3]}) == 1       # kelime parlarken satır düzeni değişmez


def test_uzun_kelime_ekrandan_tasmaz_kuculur():
    b, fs = a.satir_bol(["MUVAFFAKİYETSİZLEŞTİRİCİLEŞTİRİVEREMEYEBİLECEKLERİMİZDENMİŞSİNİZCESİNE"], 160, 900, 1.12)
    assert b == 0 and fs < 40
    assert a.satir_bol(["KISA"], 80, 900, 1.12) == (0, 80)


def _grupla(cumle, en_cok, hece=.09):
    t, k = 0.0, []
    for w in cumle.split():
        k.append((t, t + hece * len(w), w))
        t += hece * len(w) + .02
    g = a.gruplar(k, en_cok)
    assert [w for x in g for w in x] == k and all(1 <= len(x) <= en_cok for x in g)
    return [" ".join(w[2] for w in x) for x in g]


def test_yazi_anlamli_yerden_bolunur():
    """Yayındaki videolardan: "KAPI PASLI VE | AĞIR, AMA ARKAMDAKİ | SU BUNU FARK | ETMİYOR." """
    assert _grupla("Kapı paslı ve ağır, ama arkamdaki su bunu fark etmiyor.", 3) == ["Kapı paslı", "ve ağır,", "ama arkamdaki su", "bunu fark etmiyor."]
    assert _grupla("Merdiven dönüyor, ayağım kayıyor, ama durmak lüks değil.", 3) == ["Merdiven dönüyor,", "ayağım kayıyor,", "ama durmak", "lüks değil."]
    assert _grupla("Fırından çıkan duman görüşünü bulutsa da robot karıştırmaya devam ediyor.", 3)[1] == "görüşünü bulutsa da"
    assert _grupla("Çocuk 'Neden herkes bu kadar zor?' diye sordu, umut var mı?", 4)[1:3] == ["herkes bu kadar zor?'", "diye sordu,"]
    assert _grupla("Koş! Dur.", 3) == ["Koş!", "Dur."] and _grupla("Bir iki üç dört", 1) == ["Bir", "iki", "üç", "dört"]


def test_srt_ekrandaki_sozleri_okunur_parcalarla_verir():
    k = [(.1, .4, "Işık"), (.4, .9, "söndü."), (1.2, 1.5, "Kapı"), (1.5, 1.5, "—"), (1.5, 1.8, "açıldı!"), (3661.5, 3661.9996, "Son.")]
    assert a.srt(k) == ("1\n00:00:00,100 --> 00:00:01,200\nIşık söndü.\n\n2\n00:00:01,200 --> 00:00:02,300\nKapı — açıldı!\n\n"
                        "3\n01:01:01,500 --> 01:01:02,500\nSon.\n\n")
    assert a.srt([]) == ""
    uzun = a.srt([(i * .3, i * .3 + .25, f"söz{i}") for i in range(40)])
    parcalar = [p.split("\n") for p in uzun.strip().split("\n\n")]
    assert all(len(p) == 3 and 1 < len(p[2].split()) <= 8 for p in parcalar)
    anlar = [t for p in parcalar for t in p[1].split(" --> ")]
    assert anlar == sorted(anlar)


def test_uzun_sozcukler_yaziyi_kucultmez(tmp_path):
    k = [(0, .6, "Sokaklarında"), (.6, 1.2, "yankılanan"), (1.2, 1.9, "adımlarını,"), (1.9, 2.4, "duydu.")]
    a.yaz(k, 1080, 1920, "", 3, str(tmp_path / "a.ass"), "klasik")
    assert not any("\\fs" in x.replace("\\fsc", "") for x in _satirlar(tmp_path / "a.ass"))


def test_satir_sonunda_bagli_sozcuk_kalmaz():
    # "TİTRER VE / SONRA" yerine "TİTRER / VE SONRA": iki bölüş de sığar, anlamı bozmayan seçilir
    assert a.satir_bol(["DOKUNUR", "VE", "PARLARDI"], 100, 620, 1.0)[0] == 1
    assert a.satir_bol(["FENER", "İÇİN", "KOŞUYORUZ"], 100, 700, 1.0)[0] == 2
    assert a.satir_bol(["AMA", "ARKAMDAKİ", "SU"], 88, 800, 1.08)[0] == 1       # tek kısa sözcük alt satırda yalnız kalmasın


@pytest.mark.parametrize("stil", GORUNUR)
def test_dikeyde_yazi_sagdaki_dugmelerin_altina_girmez(tmp_path, stil):
    a.yaz([(0, .5, "Gökyüzündekilerden"), (.5, 1, "bulutların"), (1, 2, "arkasındakiler!")], 1080, 1920, "", 2, str(tmp_path / "a.ass"), stil)
    boy, en = round(1080 * a.STILLER[stil].boy), a._olcer()
    buyume = max(y for y, _ in a.STILLER[stil].girisler) / 100
    for x in _satirlar(tmp_path / "a.ass"):
        fs = int(m[1]) if (m := re.search(r"\\fs(\d+)", x)) else boy
        assert max(en(s) for s in _duz(x).split("\\N")) * fs * buyume / 2 <= 540 - 135


def _sn(t):
    sa, dk, sn = t.split(":")
    return int(sa) * 3600 + int(dk) * 60 + float(sn)


@pytest.mark.parametrize("stil", GORUNUR)
def test_ayni_anda_iki_yazi_ekranda_kalmaz(tmp_path, stil):
    """Hizalama tek başına duran çizgiye sıfır süre verir: "Kapı açıldı – kimse yoktu." sözünde yazı birkaç kare çift görünüyordu."""
    k = [(0, .5, "Kapı"), (.5, 1.0, "açıldı"), (1.0, 1.0, "–"), (1.0, 1.02, "o"), (1.03, 1.6, "da"), (1.6, 1.6, "yoktu."), (1.62, 2.2, "Sustu!")]
    a.yaz(k, 1080, 1920, "", 3, str(tmp_path / "a.ass"), stil)
    for katman in "01":
        anlar = [tuple(map(_sn, x.split(",")[1:3])) for x in _satirlar(tmp_path / "a.ass") if x.startswith(f"Dialogue: {katman}")]
        assert all(b > a_ for a_, b in anlar) and all(once[1] <= sonra[0] for once, sonra in zip(anlar, anlar[1:]))
    yazi = " ".join(_duz(x).replace("\\N", " ") for x in _satirlar(tmp_path / "a.ass"))
    assert "AÇILDI –" in yazi and "SUSTU!" in yazi


def test_altyazisiz_stilde_yalniz_filigran_kalir(tmp_path):
    a.yaz(KELIMELER, 1080, 1920, "Kanal", 3.0, str(tmp_path / "a.ass"), "yok")
    assert [_duz(x) for x in _satirlar(tmp_path / "a.ass")] == ["Kanal"]


@pytest.mark.parametrize("ham,beklenen", [
    (None, "SessizKazanç"), ("", ""), ("@Gece Işığı", "@Gece Işığı"), ("{\\pos(0,0)}a\nb\\N\"c\":d🎬", "pos 0 0 a b N c d"), ("İ" * 40, "İ" * 24), (7, "7"), ("Привет", ""),
])
def test_imza_altyazi_dosyasini_bozmaz(tmp_path, ham, beklenen):
    assert a.imza_yaz(ham) == beklenen
    a.yaz([], 1080, 1920, a.imza_yaz(ham), 3.0, str(tmp_path / "a.ass"), "yok")
    assert [_duz(x) for x in _satirlar(tmp_path / "a.ass")] == ([beklenen] if beklenen else [])


@pytest.mark.parametrize("w,h,dil,yazi", [(1080, 1920, "tr", "ABONE OL"), (1920, 1080, "en", "SUBSCRIBE")])
def test_abone_etiketi_yalniz_istenince_ve_son_saniyelerde(tmp_path, w, h, dil, yazi):
    yol = tmp_path / "a.ass"
    a.yaz([], w, h, "", 15.0, str(yol), "yok", dil=dil)
    assert _satirlar(yol) == []
    a.yaz([], w, h, "", 7.0, str(yol), "yok", dil=dil, abone=True)      # çok kısa videoda etiket hikâyenin yerini alır
    assert _satirlar(yol) == []
    a.yaz([], w, h, "", 15.0, str(yol), "yok", dil=dil, abone=True)
    kutu, metin = _satirlar(yol)
    assert kutu.split(",")[1:3] == metin.split(",")[1:3] == ["0:00:12.60", "0:00:15.00"] and metin.endswith("}" + yazi)
    en, ust = max(int(x) for x in re.findall(r"\d+", kutu.split("}")[1])), int(re.search(r"pos\(\d+,(\d+)\)", kutu)[1])
    assert en < .5 * w                                                  # sağ üstteki kanal imzasına ve düğmelere değmez
    assert ust < .2 * h                                                 # alttaki yazının üstünde kalır


@pytest.mark.parametrize("w,h", [(1080, 1920), (1920, 1080)])
@pytest.mark.parametrize("soz", ["robotlu video gelsin", "Robotun devamını çeksene lütfen, adada ne olduğunu ve kime sinyal yolladığını merak ettim!"])
def test_izleyici_yorumu_balona_sigar_ve_ilk_karede_hazirdir(tmp_path, w, h, soz):
    from PIL import Image, ImageChops
    assert a.YORUM_HARF >= len(soz)
    yol = tmp_path / "a.ass"
    a.yaz([], w, h, "Kanal", 15.0, str(yol), "yok", yorum=soz + " 🎬")
    kutu, baslik, metin = [x for x in _satirlar(yol) if "Filigran" not in x]
    assert {x.split(",")[1] for x in (kutu, baslik, metin)} == {"0:00:00.00"} and kutu.split(",")[2] == "0:00:03.20"
    assert _duz(metin).replace("\\N", " ") == soz
    kareler = []
    for ad, satirlar in (("dolu", _satirlar(yol)), ("kutu", [kutu])):
        govde = [x for x in yol.read_text(encoding="utf-8").splitlines() if not x.startswith("Dialogue")]
        (tmp_path / f"{ad}.ass").write_text("\n".join([*govde, *satirlar]) + "\n", encoding="utf-8")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x204060:s={w}x{h}:d=1", "-vf",
                        f"ass={tmp_path / ad}.ass:fontsdir={KOK / 'video' / 'fonts'}", "-frames:v", "1", str(tmp_path / f"{ad}.png")], check=True, timeout=60)
        kareler.append(Image.open(tmp_path / f"{ad}.png").convert("RGB"))
    beyaz = kareler[1].convert("L").point(lambda p: 255 * (p > 240)).getbbox()
    kenar = round(min(w, h) * .02)
    yazi = ImageChops.difference(*kareler).crop((0, beyaz[1], w, beyaz[3])).convert("L").point(lambda p: 255 * (p > 60)).getbbox()
    assert yazi[0] >= beyaz[0] + kenar and yazi[2] <= beyaz[2] - kenar      # yazı kutunun içinde
    assert beyaz[1] > .045 * h + .03 * min(w, h) if h > w else beyaz[2] < .7 * w      # kanal imzasına değmez
    assert beyaz[3] < .42 * h      # altyazı alt yarıdadır


def test_yorum_yoksa_kisaysa_ya_da_ingilizceyse_balon_cizilmez(tmp_path):
    yol = tmp_path / "a.ass"
    for sure, dil, soz in ((15.0, "tr", ""), (15.0, "tr", "🎬🎬"), (6.0, "tr", "robotlu video gelsin"), (15.0, "en", "robotlu video gelsin")):
        a.yaz([], 1080, 1920, "", sure, str(yol), "yok", dil=dil, yorum=soz)
        assert _satirlar(yol) == []
    assert f"SOZ_HARF = {a.YORUM_HARF}," in (KOK / "video/telegram/yorum.js").read_text(encoding="utf-8")


def test_imza_kurali_ve_varsayilani_botla_ayni():
    js, py = ((KOK / y).read_text(encoding="utf-8") for y in ("video/telegram/gorunum.js", "video/otonom_altyazi.py"))
    assert f'VARSAYILAN_IMZA = "{a.IMZA}"' in js and "IMZA_BOYU = 24;" in js
    assert re.search(r"replace\(/(\[\^.*?\]\+)/g", js).group(1) == re.search(r're\.sub\(r"(\[\^.*?\]\+)"', py[py.index("def imza_yaz"):]).group(1)


@FFMPEG
@pytest.mark.parametrize("w,h", [(540, 960), (960, 540)])
@pytest.mark.parametrize("stil", GORUNUR)
def test_yazi_ekranda_gorunur_ve_kenardan_tasmaz(tmp_path, stil, w, h):
    a.yaz([(0.0, .5, "Kanatlarını"), (.5, 1, "gökyüzünde"), (1, 2, "çırptı!")], w, h, "", 2, str(tmp_path / "a.ass"), stil)
    ham = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=gray:s={w}x{h}:d=2:r=10", "-vf",
                          f"ass={tmp_path / 'a.ass'}:fontsdir={KOK / 'video/fonts'}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    fark = np.abs(np.frombuffer(ham, np.uint8).reshape(-1, h, w, 3).astype(int) - 128).max(3) > 25
    assert fark[2:18].any((1, 2)).all()                                          # söz sürerken ekran hiç boş kalmaz
    assert not fark[:, :, :int(w * .02)].any() and not fark[:, :, -int(w * .02):].any() and not fark[:, -int(h * .05):].any()


# --- kapak -------------------------------------------------------------------
def test_kapak_yazisi_kutuya_sigar():
    for yazi in ("Sır", "Bunu Kimse Bilmiyor", "Ormandaki Kapı Neden Işık Saçıyor ve Kimse Neden Görmüyor?"):
        d = k.dizgi(yazi.upper(), 600, 400)
        assert " ".join(s for s, _ in d) == yazi.upper() and sum(f for _, f in d) * .92 <= 401
        assert all(a._olcer()(s) * f <= 601 for s, f in d)


def test_bolum_rozeti_kanal_sayfasinin_kirpmasinda_kaybolmaz():
    ust = int(re.search(r"\\pos\(\d+,(\d+)\)[^}]*\}2\. BÖLÜM", k.kapak_ass("Kapı", (.06, .56, .94, .85), 720, 1280, "&H00D7FF&", "2. Bölüm"))[1])
    assert ust >= (1280 - 720 * 1.5) / 2 + 20         # 20: rozetin zemini yazının üstüne taşar


def test_yatay_kapakta_yazi_sakin_yariya_konur():
    kare = np.full((90, 160, 3), 90, np.uint8)
    gurultu = np.random.default_rng(0).integers(0, 255, kare.shape, np.uint8)
    for solda in (False, True):
        x = kare.copy()
        dolu = (slice(None), slice(0, 80) if solda else slice(80, None))
        x[dolu] = gurultu[dolu]
        assert (k.yazi_yeri(x)[0] > .4) == solda


def test_dikey_kapakta_yazi_basi_ortmez():
    """Koyu saç gökyüzünden sakin ölçülüyordu: 0x158io7 kapağında "KARANLIK ŞEHİR" kahramanın başını örttü."""
    x = np.random.default_rng(0).integers(0, 255, (160, 90, 3), np.uint8)
    x[10:60] = 20                       # üst bant dümdüz koyu, alt taraf çok ayrıntılı
    assert k.yazi_yeri(x)[1] > .5


@FFMPEG
def test_kapak_en_canli_kareden_uretilir_sonu_gostermez(tmp_path):
    v = str(tmp_path / "v.mp4")
    # 0-1 siyah, 1-2 desenli, 2-4 düz gri; son çeyrekte daha canlı desen olsa da seçilmemeli
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=black:s=320x180:d=1:r=24", "-f", "lavfi", "-i",
                    "testsrc2=s=320x180:d=1:r=24", "-f", "lavfi", "-i", "color=gray:s=320x180:d=1:r=24", "-f", "lavfi", "-i",
                    "testsrc2=s=320x180:d=1:r=24", "-filter_complex", "concat=n=4:v=1", v], check=True)
    kareler = k._kareler(v, 160, 90)
    assert int(np.argmax(k.puanla(kareler[:int(len(kareler) * k.SONU_GOSTERME)]))) in range(4, 8)
    assert k.uret(v, "Bak Şuna!", str(tmp_path / "k.jpg"), rozet="2. Bölüm")
    olcu = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(tmp_path / "k.jpg")], text=True)
    assert olcu.strip() == "1280,720" and (tmp_path / "k.jpg").stat().st_size < 2_000_000
    assert not k.uret(v, " .,!", str(tmp_path / "bos.jpg")) or (tmp_path / "bos.jpg").exists()


FENER = [(0, 5, "Dev dalganın gölgesi kasabaya düştüğü an, o feneri yakmak zorundayım."), (5, 10, "Kapı paslı ve ağır, ama arkamdaki su bunu fark etmiyor."),
         (10, 15, "Işığı yakmak yetmez, aynaları doğru açıya getirmeliyim."), (15, 20, "Dalganın tepesi ışığa ulaştı, şimdi parçalanması gerek.")]


def test_kapak_yazisinin_sozunu_ettigi_sahne_bulunur():
    assert k.ilgili_anlar("DALGAYI DURDUR", FENER) == [(0, 5), (15, 20)]
    assert k.ilgili_anlar("IŞIĞA ULAŞTI", FENER) == [(15, 20)]          # en çok ortak kök; I/İ Türkçe küçülür
    assert k.ilgili_anlar("Bunu Kimse Bilmiyor", FENER) == []           # "bunu" bir sahne göstermez
    assert k.ilgili_anlar("SON ŞANS", FENER) == [] == k.ilgili_anlar("DALGAYI DURDUR", ())


@FFMPEG
def test_kapak_karesi_yazinin_sahnesinden_secilir(tmp_path, monkeypatch):
    v, secilen = str(tmp_path / "v.mp4"), []
    # Canlı desen 0-2 sn'de, düz mavi 2-4 sn'de; son iki saniye kapak dışı
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=90x160:d=2:r=24", "-f", "lavfi", "-i",
                    "color=blue:s=90x160:d=4:r=24", "-filter_complex", "concat=n=2:v=1", v], check=True)
    yer = k.yazi_yeri
    monkeypatch.setattr(k, "yazi_yeri", lambda kare, *_: secilen.append(kare.mean((0, 1)).argmax()) or yer(kare))
    sahneler = [(0, 2, "Kapı paslı ve ağır."), (2, 6, "Dalganın tepesi göründü.")]
    for yazi, mavi in (("DALGAYI DURDUR", True), ("KAPI KİLİTLİ", False)):
        assert k.uret(v, yazi, str(tmp_path / "k.jpg"), sahneler=sahneler)
        assert ((tmp_path / "k.jpg").stat().st_size > 0) and (secilen[-1] == 2) == mavi
    # Yazının sahnesi yalnız kapak dışı son çeyrekteyse eski seçim sürer
    assert k.uret(v, "DALGAYI DURDUR", str(tmp_path / "k.jpg"), sahneler=[(0, 5, "Kapı."), (5, 6, "Dalganın tepesi.")])
    assert secilen[-1] == secilen[-2]


def _secilen(tmp_path, monkeypatch, n=40, **ek):
    """uret'in seçtiği saniye: kare numarası karenin kendisine yazılır, son kareler hep daha canlıdır."""
    kareler, secilen = np.zeros((n, 16, 9, 3), np.uint8), []
    kareler[..., 0] = np.arange(n)[:, None, None]
    monkeypatch.setattr(k, "_kareler", lambda *_: kareler)
    monkeypatch.setattr(k, "puanla", lambda x: np.arange(len(x)) / 10.0)
    monkeypatch.setattr(k, "yazi_yeri", lambda kare, yuz=None: secilen.append((int(kare[0, 0, 0]) / k.ORNEK_FPS, yuz)) or (0., .56, 1., .85))
    monkeypatch.setattr(k.subprocess, "check_output", lambda *a, **_: "72x128")
    monkeypatch.setattr(k.subprocess, "run", lambda c, **_: Path(c[-1]).write_bytes(b"x"))
    assert k.uret("v", "KAPIYI AÇ", str(tmp_path / "k.jpg"), **ek)
    return secilen[-1]


def test_kapakta_kahramanin_yuzu_gorunur(tmp_path, monkeypatch):
    """Kapak yazısının sözü çoğu kez omuz üstünden çekilen ilk sahnededir: Selin ve Lira kapağında kahramanın sırtı görünüyordu."""
    sahneler = [(0, 5, "Kapıyı zorluyordu."), (5, 10, "Işık söndü.")]
    yuz = [.5, .3, .2, .95, 1.0]
    dolu = [[yuz] if 20 <= i < 24 else [] for i in range(40)]
    assert _secilen(tmp_path, monkeypatch, sahneler=sahneler)[0] == 4.5                     # yüz ölçülemezse eski kural
    assert _secilen(tmp_path, monkeypatch, sahneler=sahneler, yuzler=dolu) == (5.75, yuz)
    assert _secilen(tmp_path, monkeypatch, sahneler=sahneler, yuzler=[[yuz]] * 40)[0] == 4.5           # ikisi de varsa yazının sahnesi
    buyuk = [[[.5, .3, .3, .95, 1.0]] if i in (8, 9) else [[.5, .3, .08, .95, .1]] for i in range(40)]
    assert _secilen(tmp_path, monkeypatch, yuzler=buyuk)[0] == 2.25                         # iri ve karşıdan görünen yüz öne geçer
    assert _secilen(tmp_path, monkeypatch, sahneler=sahneler, yuzler=dolu, disla=[(5, 6)])[0] == 4.5   # ara plandan seçilmez


def test_insan_yuzu_yoksa_kamera_cumlesine_bakilir(tmp_path, monkeypatch):
    cekimler = [(0, 5, 0.0), (5, 10, 1.0)]
    sahneler = [(0, 5, "Kapıyı zorluyordu.")]
    tek = [[[.5, .3, .2, .9, 1.0]]] + [[]] * 39                # tek karelik yanlış bulgu yüz sayılmaz
    for yuzler in ((), tek):
        an, yuz = _secilen(tmp_path, monkeypatch, sahneler=sahneler, yuzler=yuzler, cekimler=cekimler)
        assert 5.25 <= an <= 7 and yuz is None                 # kahraman sonradan sırtını dönebilir: sahnenin başından


def test_cekim_puani_omuz_ustunu_ve_ayrintiyi_eler():
    bas, son = "A small green dragon with curved horns. A deep stone cave lit by crystals.", "Epic film look."
    kamera = ("Over-the-shoulder tracking shot, low angle.", "Close-up shot, 85mm lens.", "Waist-up medium shot, steady camera, waves crash behind it.",
              "Macro insert shot of the crystal.", "Medium shot, the camera follows close behind it.", "Wide shot from behind.")
    p = k.cekim_puani([f"{bas} It pushes the stone door number {i}. {c} {son}" for i, c in enumerate(kamera)])
    assert [p[0], *p[3:]] == [0.0] * 4 and p[1] > p[2] >= .5
    assert k.cekim_puani(["Bir adam."]) and k.cekim_puani([]) == []
    # Arkadan gelen ışık ve camın ardındaki kamera sırt değildir; iki parçaya yayılan sahne iki kez sayılır.
    onden = ("Close-up of the face, rim light from behind.", "Medium close-up, backlit from behind, 85mm lens.", "Medium shot from behind the cracked glass.",
             "Waist-up medium shot with the warehouse behind it.")
    arkadan = ("Low-angle shot from behind as it runs.", "Tracking shot following it from behind.", "Medium shot from behind the dragon.",
               "Medium shot, the camera slowly gliding behind it.")
    p = k.cekim_puani([f"{bas} It lifts the crystal number {i}. {c} {son}" for i, c in enumerate(onden + arkadan)])
    assert min(p[:4]) >= .5 and p[4:] == [0.0] * 4
    cift = [f"{bas} It runs. {kamera[1]} {son}", f"{bas} It rests. {kamera[0]} {son}"]
    assert k.cekim_puani([cift[0], cift[0], cift[1]]) == [1.0, 1.0, 0.0]
    assert k.cekim_puani([f"{bas} It turns. Medium profile shot, 50mm lens. {son}", cift[0]])[0] == pytest.approx(.6)


def test_yuz_puani_ve_yatay_yazi_yeri():
    assert k.yuz_puani([], True) == k.yuz_puani([[.5, .3, .05, .9, 1]], True) == k.yuz_puani([[.5, .6, .2, .9, 1]], True) == 0
    assert k.yuz_puani([[.5, .6, .2, .9, 1]], False) > k.yuz_puani([[.5, .6, .2, .9, 0]], False) >= .5
    x = np.full((90, 160, 3), 90, np.uint8)
    x[:, 80:] = np.random.default_rng(0).integers(0, 255, (90, 80, 3), np.uint8)
    assert k.yazi_yeri(x)[0] < .1 and k.yazi_yeri(x, [.25, .4, .4, .9, 1])[0] > .4          # sakin yarıda yüz varsa yazı öbür yarıya


def test_neonda_soylenen_kelime_oncekinin_sonuklugunu_devralmaz(tmp_path):
    """ASS etiketleri satır boyunca sürer: önceki kelimenin saydamlığı geri alınmazsa parlayan kelime gri kalır."""
    a.yaz(KELIMELER, 1080, 1920, "", 3.0, str(tmp_path / "a.ass"), "neon", "&H112233&")
    govde = [x for x in (tmp_path / "a.ass").read_text(encoding="utf-8").splitlines() if x.startswith("Dialogue: 1,")]
    for etiket in re.findall(r"\{([^}]*)\}", " ".join(govde)):
        if "3c&H112233&" in etiket:
            assert "1a&H00&" in etiket


def test_uc_kapak_ayri_anlardan_secilir_ve_numarali_tek_resme_konur(tmp_path):
    # Üç ayrı renkte sahne, 4'er saniye; son çeyrek kapak dışı
    v, kapak = str(tmp_path / "v.mp4"), str(tmp_path / "v.mp4.kapak.jpg")
    girdi = [x for renk in ("0x804020", "0x208040", "0x204080", "0x606060") for x in ("-f", "lavfi", "-i", f"color={renk}:s=360x640:r=8:d=4")]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *girdi, "-filter_complex", "[0][1][2][3]concat=n=4,noise=alls=20:allf=t[v]", "-map", "[v]", v], check=True)
    assert k.uret(v, "Kapıda Kim Var?", kapak, secenek=3)
    baskin = []
    for yol in (kapak, k.secenek_yolu(kapak, 2), k.secenek_yolu(kapak, 3)):
        ham = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vf", "crop=iw:ih/4:0:0,scale=1:1:flags=area", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        baskin.append(max(range(3), key=lambda i: ham[i]))
    assert sorted(baskin) == [0, 1, 2]
    olcu = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", k.pano_yolu(kapak)], text=True).strip()
    anlar = [float(Path(yol + ".an").read_text()) for yol in (kapak, k.secenek_yolu(kapak, 2), k.secenek_yolu(kapak, 3))]
    assert olcu == "1200,712" and [int(an // 4) for an in anlar] == baskin, "her kapağın kendi anı yazılır"
    tek = str(tmp_path / "t.mp4.kapak.jpg")
    assert k.uret(v, "Kapıda Kim Var?", tek) and not Path(k.pano_yolu(tek)).exists()


def test_oteki_kapaklar_cizilemezse_asil_kapak_durur(tmp_path, monkeypatch):
    v, kapak = str(tmp_path / "v.mp4"), str(tmp_path / "v.mp4.kapak.jpg")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=360x640:r=8:d=8", v], check=True)

    def bozuk(*_):
        raise subprocess.CalledProcessError(1, "ffmpeg")
    monkeypatch.setattr(k, "pano", bozuk)
    assert k.uret(v, "Kapıda Kim Var?", kapak, secenek=3) and Path(kapak).stat().st_size > 1000


@pytest.mark.parametrize("ham, ekranda", [
    ("Fenerin içinde ne vardı 😮, onu da anlat", "Fenerin içinde ne vardı, onu da anlat"),
    ("😮 , sonra ne oldu?", "sonra ne oldu?"),
    ("Sonunu anlat 🙏 !", "Sonunu anlat!"),
    ("Pilin %50 si bitti 😂", "Pilin %50 si bitti"),
    ("😮😮", ""),
])
def test_silinen_emoji_yorumda_bosluk_birakmaz(ham, ekranda):
    assert a.yorum_yaz(ham) == ekranda
