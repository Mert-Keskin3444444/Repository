"""Sonu başta gösteren açılış (otonom_basta.py): çözümden hemen önceki an başa konur, geri kalan her şey aynı kadar kayar; kapalıyken hiçbir şey değişmez."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "tests"), str(KOK / "video"), str(KOK / "video/runpod")]

import otonom_audio as oa  # noqa: E402
import otonom_basta as b  # noqa: E402
import otonom_dil as dil  # noqa: E402
import otonom_film as film  # noqa: E402
import otonom_inceleme as inceleme  # noqa: E402
import otonom_uretim as u  # noqa: E402
import otonom_yeniden as yeniden  # noqa: E402
from test_otonom_uretim import _calistir  # noqa: E402

FFMPEG = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
MERAK = "Kapıyı neden açmadı?"


@pytest.mark.parametrize("istek,okunan", [
    (MERAK, MERAK), ("  Kapıyı \n neden açmadı? ", MERAK), ("Kapıyı Açma", "Kapıyı Açma."), (True, ""), ("", ""), (None, ""), ("?!", ""), ("a" * 61, ""),
    ("Bir kapı vardı", ""), ("BİR KAPI VARDI!", ""), ("iki kişi", ""),          # hikâyenin söylediği söz ikinci kez okunmaz
])
def test_merak_sozu(istek, okunan):
    assert b.soz(istek, ["Bir kapı vardı.", "İki kişi geldi."]) == okunan


@pytest.mark.parametrize("sn,beklenen,hiz", [(None, 2.3, 0), (1.0, 2.0, 1), (1.9, 2.3, 1), (2.4, 2.8, 1), (2.6, 2.8, 1.12), (3.2, 2.3, 0)])
def test_parcanin_boyu_soze_uyar_sigmayan_soz_yalniz_yazilir(sn, beklenen, hiz):
    kare, tempo = b.boy(sn, oa.MAKS_TEMPO)
    assert kare / 60 == pytest.approx(beklenen, abs=.09) and tempo == pytest.approx(hiz, abs=.06) and 2.0 <= kare / 60 <= b.EN_COK_SN
    if tempo:
        assert b.SOZ_BAS + sn / tempo + b.SOZ_SON <= kare / 60 + 1 / 60


def test_parcada_yarim_saniyelik_plan_kalmaz_komsu_sahne_gorunmez():
    for kesme in ([], [6.7, 8.5], [7.5], [5.4, 9.6]):
        for sn in (2.0, 2.3, 2.8):
            kare = round(sn * 60)
            yer = b.yerler(5, 10, kare, kesme)
            assert yer and min(yer) > 300 and max(yer) + kare < 600
            for i in yer:
                assert all(x * 60 < i or x * 60 > i + kare or min(x * 60 - i, i + kare - x * 60) >= b.KENAR_SN * 60 - 1 for x in kesme), (kesme, sn, i)
    assert b.yerler(5, 6.5, 120) == []


def _film(yol, anlar, kesme=()):
    """15 sn; anlar: hareketin olduğu saniye aralıkları, gerisi durur."""
    x, kareler = 0, np.zeros((360, 64, 36), np.uint8)
    for i in range(360):
        t = i / 24
        x += 3 * any(a <= t < c for a, c in anlar)
        kareler[i, 10:40, x % 26:x % 26 + 10] = 220
        kareler[i, 50:] = 80 * int(t // 5) + 40 * sum(k <= t for k in kesme)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "36x64", "-r", "24", "-i", "-", "-crf", "10", "-pix_fmt", "yuv420p", yol],
                   input=kareler.tobytes(), check=True)
    return yol


@FFMPEG
def test_sondan_onceki_sahnenin_en_hareketli_ani_secilir(tmp_path):
    yol = _film(str(tmp_path / "f.mp4"), [(0, 5), (7.2, 9.6), (10, 15)])
    an = b.sec(yol, [5, 10], 138)
    assert 7.1 < an < 7.6, "ilk ve son sahne daha hareketli olsa da onlardan alınmaz"
    assert b.sec(yol, [10], 138) is None and b.sec(yol, [], 138) is None, "iki sahnede sonu söylemeden gösterilecek an yok"
    durgun = _film(str(tmp_path / "d.mp4"), [])
    assert b.sec(durgun, [5, 10], 138) == pytest.approx(10 - 2.3 - b.UC_KARE / 60, abs=.02), "hepsi denkse çözüme en yakını"


@pytest.fixture
def uret(tmp_path, monkeypatch):
    """Üç sahnelik işi sahte modeller ve gerçek ffmpeg ile üretir; f.isler: ses modeline giden satırlar."""
    monkeypatch.setattr(u, "_buyutme_sapmasi", lambda *a: (0, ""))
    monkeypatch.setattr(u, "GPU_PYTHONLARI", ())
    monkeypatch.setattr(u, "gpu_sayisi", lambda: 1)
    monkeypatch.setattr(oa, "VOXCPM_PY", sys.executable)
    monkeypatch.setattr(u, "hedef_boyut", lambda coz, dikey: (144, 256))
    monkeypatch.setattr(yeniden, "EN_AZ_BOS", 0)
    asil = _calistir([3.0, 3.0, 3.0, 1.9])

    def calistir(cmd, zaman, ortam=None):
        f.komut.append(cmd)
        if "otonom_tts.py" in cmd[1]:
            f.isler.append([x["metin"] for x in json.loads(Path(cmd[cmd.index("--is") + 1]).read_text(encoding="utf-8"))["satirlar"]])
        return asil(cmd, zaman, ortam)

    def f(ad="a", sahne=3, **ek):
        klasor = tmp_path / ad
        klasor.mkdir(exist_ok=True)
        for m in (u, yeniden):
            monkeypatch.setattr(m, "CIKTI", str(klasor))
        monkeypatch.setattr(yeniden, "SAKLI", str(klasor / "kurgu"))
        f.isler, f.komut = [], []
        sozler = ["Bir kapı vardı.", "İki kişi geldi.", "Üç anahtar düştü."][:sahne]
        return u.uret_video("7", " ||| ".join("abc"[:sahne]), " ||| ".join(sozler), 5 * sahne, "720p60", "oto", True, "Deniz", sys.executable, calistir,
                            lambda _: None, kapak="Bak!", **ek)
    f.calistir, f.isler, f.komut = calistir, [], []
    return f


def _kareler(yol, w=36, h=64):
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vf", f"scale={w}:{h}", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(ham, np.uint8).reshape(-1, h, w).astype(int)


def _srt(yol):
    an = lambda m: int(m[0]) * 3600 + int(m[1]) * 60 + int(m[2]) + int(m[3]) / 1000
    return [(an(re.findall(r"\d+", p.split("\n")[1])[:4]), an(re.findall(r"\d+", p.split("\n")[1])[4:]), p.split("\n")[2]) for p in Path(yol + ".srt").read_text(encoding="utf-8").strip().split("\n\n")]


@FFMPEG
def test_uctan_uca_her_sey_ayni_kadar_kayar(uret):
    olaylar, yaz = [], u.altyazi_stili.yaz

    def yazan(*a, **k):
        yaz(*a, **k)
        olaylar.append(Path(a[5]).read_text(encoding="utf-8"))
    u.altyazi_stili.yaz, geri = yazan, yaz
    try:
        duz, bas = uret("duz", abone=True, yorum="robot gelsin"), uret("bas", abone=True, yorum="robot gelsin", basta=MERAK)
    finally:
        u.altyazi_stili.yaz = geri
    T = b.suresi(bas["yol"])
    assert T == pytest.approx(2.3, abs=.02) and b.suresi(duz["yol"]) == 0 and not Path(duz["yol"] + ".basta").exists()
    assert bas["ses_ok"] and uret.isler == [["Bir kapı vardı.", "İki kişi geldi.", "Üç anahtar düştü.", MERAK]], bas["notlar"]
    assert u.olc(bas["yol"])["sure"] == pytest.approx(u.olc(duz["yol"])["sure"] + T, abs=.03)

    # Görüntü: parça sondan bir önceki sahnenin kareleridir, ardından film ilk karesinden eksiksiz sürer
    d, k = _kareler(duz["yol"]), _kareler(bas["yol"])
    n, an = round(T * 60), float(re.search(r"sonu başta: (\d+\.\d)", " ".join(bas["notlar"]))[1])
    assert 5 < an and an + T < 10.05 and len(k) == len(d) + n
    ust = slice(16, 20)             # hareketli kutunun, balon ve altyazının değmediği satırları
    assert np.abs(k[n:, ust] - d[:, ust]).mean() < 2
    kay = min(range(round(an * 60) - 20, min(600 - n, round(an * 60) + 20)), key=lambda i: np.abs(k[:n, ust] - d[i:i + n, ust]).mean())
    assert abs(kay / 60 - an) < .06 and np.abs(k[:n, ust] - d[kay:kay + n, ust]).mean() < 3

    # Altyazı, ayrı altyazı dosyası, yorum balonu, abone etiketi ve kapağın anı
    s, d_ = _srt(bas["yol"]), _srt(duz["yol"])
    assert s[0][2] == MERAK and s[0][0] < .3 and s[0][1] <= T + .01 and [x[2] for x in s[1:]] == [x[2] for x in d_]
    assert all(x[i] == pytest.approx(y[i] + T, abs=.005) for x, y in zip(s[1:], d_) for i in (0, 1))
    baslar = [[int(m[1]) * 60 + float(m[2]) for m in re.finditer(r"Dialogue: \d,0:(\d\d):([\d.]+),.*(?:YORUM|ABONE)", x)] for x in olaylar]
    assert len(baslar[0]) >= 2 and [round(x + T, 1) for x in baslar[0]] == pytest.approx([round(x, 1) for x in baslar[1]], abs=.11)
    kapak = [[float(p.read_text()) for p in sorted(Path(x["yol"]).parent.glob(Path(x["yol"]).name + ".kapak*.an"))] for x in (duz, bas)]
    assert len(kapak[0]) > 1 and kapak[1] == pytest.approx([an + T for an in kapak[0]], abs=.002) and Path(duz["yol"] + ".kapak.jpg").read_bytes() == Path(bas["yol"] + ".kapak.jpg").read_bytes()

    # Ses: hikâyenin sözleri ve müziği aynı kadar kayar, başta merak sözü okunur, sesin boyu görüntüye uyar
    import muzik_kutuphanesi as mk
    x, y = mk.oku(duz["yol"], 1), mk.oku(bas["yol"], 1)
    assert len(y) / 48000 == pytest.approx(u.olc(bas["yol"])["sure"], abs=.05)
    bir, iki = x[48000:13 * 48000], y[round((1 + T) * 48000):][:12 * 48000]
    assert np.corrcoef(bir, iki)[0, 1] > .98
    assert np.sqrt(np.mean(y[9600:int(1.8 * 48000)] ** 2)) > .5 * np.sqrt(np.mean(bir ** 2))
    assert np.abs(y[-9600:]).max() > 0, "başa dönen Short'un sonu sessiz kalmaz"


@FFMPEG
def test_kapaliyken_hicbir_sey_degismez(uret, monkeypatch):
    """Son kodlamanın komutu harfi harfine eskisidir; parçayla ilgili hiçbir iş yapılmaz."""
    miks, asil = [], oa.miks_yaz
    monkeypatch.setattr(oa, "miks_yaz", lambda *a: miks.append(a[-2:]) or asil(*a))
    monkeypatch.setattr(b, "sec", lambda *a: 1 / 0)
    s = uret()
    son = [c for c in uret.komut if c[-1].endswith(".yarim.mp4") and "-c:a" in c][-1]
    ara = str(Path(s["yol"]).parent / "ara_7")
    assert son[1:9] == ["-y", "-v", "error", "-i", son[5], "-i", f"{ara}/miks.wav", "-vf"] and "-filter_complex" not in son and "-ss" not in son
    assert son[9] == f"scale=144:256:flags=lanczos,setsar=1,ass={ara}/ustyazi.ass:fontsdir={KOK / 'video/fonts'},fps=60,format=yuv420p"
    assert son[son.index("-map"):] == ["-map", "0:v:0", "-map", "1:a:0", "-t", "15.000", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-colorspace", "bt709",
                                       "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart", s["yol"] + ".yarim.mp4"]
    assert miks == [(True, "")] and uret.isler == [["Bir kapı vardı.", "İki kişi geldi.", "Üç anahtar düştü."]] and not any("başta" in n for n in s["notlar"])


@FFMPEG
@pytest.mark.parametrize("ek", [{"sahne": 2}, {"konusanlar": [None, {"ad": "Ali", "cins": "erkek"}, None]}])
def test_iki_sahneli_ve_konusmali_videoda_yapilmaz(uret, ek, monkeypatch):
    if "konusanlar" in ek:
        monkeypatch.setattr(u.otonom_konusma, "kisiler", lambda k, n: ["Ali"] * n)
        monkeypatch.setattr(u.otonom_konusma, "kayit", lambda k: None)
    s = uret(basta=MERAK, **ek)
    assert s["yol"] and not b.suresi(s["yol"]) and MERAK not in uret.isler[0] and any("bu videoda yapılmaz" in n for n in s["notlar"]), s["notlar"]


@FFMPEG
def test_parca_hazirlanamazsa_video_bastan_baslar(uret, monkeypatch):
    monkeypatch.setattr(b, "sesi_ekle", lambda *a: 1 / 0)
    s = uret(basta=MERAK)
    assert s["yol"] and u.olc(s["yol"])["sure"] == pytest.approx(15, abs=.1) and not b.suresi(s["yol"])
    assert any("UYARI: sonu başta" in n for n in s["notlar"]) and _srt(s["yol"])[0][2] == "Bir kapı vardı."


@FFMPEG
def test_sozsuz_istenince_parca_yazisiz_konur(uret):
    s = uret(basta=True)
    assert b.suresi(s["yol"]) == pytest.approx(b.SOZSUZ_SN) and len(uret.isler[0]) == 3 and _srt(s["yol"])[0][2] == "Bir kapı vardı."


@FFMPEG
def test_parca_da_yuklenen_muzikle_calar(uret, monkeypatch):
    """Başa konan parça ile hikâye aynı müziği kullanır; hikâyenin sonunu parçanın başına sesi_ekle bağlar."""
    miks, asil, muzik = [], oa.miks_yaz, str(KOK / "video/muzik/gerilim_gizem/0001.opus")
    monkeypatch.setattr(oa, "miks_yaz", lambda *a: miks.append(a[-2:]) or asil(*a))
    assert b.suresi(uret(basta=MERAK, muzik_dosya=muzik)["yol"]) and miks == [(False, muzik)] * 2


@FFMPEG
@pytest.mark.parametrize("kod, sozler, soz", [("en", ["There was a door.", "Two people came.", "Three keys fell."], "Why keep it shut?"),
                                              ("es", ["Había una puerta.", "Llegaron dos personas.", "Cayeron tres llaves."], "¿Qué ocultan?")])
def test_sonradan_duzeltilen_ve_oteki_dildeki_surum_de_parcayla_baslar(uret, monkeypatch, kod, sozler, soz):
    s = uret(basta=MERAK, kurgu_kalsin=True)
    giden = []
    ceviri = {"baslik": "T", "aciklama": "A", "ilk_yorum": "Q", "kapak": "K", "satirlar": [*sozler, soz]}
    monkeypatch.setattr(dil, "_bota", lambda veri, sure: giden.append(veri) or {"metin": ceviri})
    notlar = []
    yol = dil.kur(s["kurgu"], f"{kod}_7", dil.cevir(s["kurgu"], {**ceviri, "etiketler": []}, kod), "oto", None, uret.calistir, notlar, kod)
    assert giden[0]["satirlar"][-1] == MERAK and giden[0]["merak"] is True and giden[0]["dil"] == kod and giden[0]["sahne_sn"] == 5
    assert b.suresi(yol) and _srt(yol)[0][2] == soz and u.olc(yol)["sure"] == pytest.approx(15 + b.suresi(yol), abs=.1), notlar

    assert yeniden.sakla("7", s["kurgu"], s["okuma"])
    uret.isler.clear()
    yazi = yeniden.kur({"id": "y1", "altyazi": "klasik", "yeniden": {"asil": "7"}}, {"kapak": "Yeni"}, None, uret.calistir, notlar)[0]
    assert b.suresi(yazi) == b.suresi(s["yol"]) and _srt(yazi) == _srt(s["yol"]) and not uret.isler
    ses = yeniden.kur({"id": "y2", "anlatici_cins": "kadin", "yeniden": {"asil": "7", "ses": True}}, {"kapak": "Yeni"}, None, uret.calistir, notlar)[0]
    assert b.suresi(ses) and uret.isler[0][-1] == MERAK and _srt(ses)[0][2] == MERAK


@FFMPEG
def test_inceleme_ve_film_basa_konan_parcayi_atlar(tmp_path, monkeypatch):
    """İncelenen kareler hikâyenin sahneleridir; birleştirilen filmde parça, sözü ve sesi yoktur."""
    from test_otonom_film import bolum, calistir, frekans, piksel, yakin
    monkeypatch.setattr(film, "CIKTI", str(tmp_path))
    yollar = [str(tmp_path / f"otonom_{ad}_720p60.mp4") for ad in "xy"]
    parca, hikaye = str(bolum(tmp_path, "p", "red", 400, 2.0)), str(bolum(tmp_path, "h", "blue", 900, 3.0))
    subprocess.run(["ffmpeg", "-v", "error", "-i", parca, "-i", hikaye, "-filter_complex", "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", yollar[0]], check=True)
    bolum(tmp_path, "y", "green", 600, 2.0)
    b.isaretle(yollar[0], 2.0)
    zaman = "1\n00:00:00,100 --> 00:00:01,900\nNeden?\n\n2\n00:00:02,600 --> 00:00:04,000\nMavi.\n\n"
    Path(yollar[0] + ".srt").write_text(zaman, encoding="utf-8")
    Path(yollar[1] + ".srt").write_text("1\n00:00:00,500 --> 00:00:01,000\nYeşil.\n\n", encoding="utf-8")
    notlar = []
    kaynak = film.bolumleri_bul([{"id": "x", "baslik": "X"}, {"id": "y", "baslik": "Y"}], notlar)
    assert [k["sure"] for k in kaynak] == pytest.approx([3, 2], abs=.02)
    out = film.film_yap("f1", kaynak, True, calistir, notlar)
    assert out, notlar
    assert film.olc(out)["sure"] == pytest.approx(5, abs=.03) and yakin(piksel(out, 0, 180, 320), (0, 0, 255)) and yakin(piksel(out, 3.1, 180, 320), (0, 128, 0))
    assert abs(frekans(out, .3) - 900) < 20 and abs(frekans(out, 3.3) - 600) < 20
    assert [(round(a, 2), x) for a, _, x in _srt(out)] == [(.6, "Mavi."), (3.5, "Yeşil.")]

    (tmp_path / "t").mkdir()
    sahne, resim = inceleme.tablolar(yollar[0], 5.0, 1, True, str(tmp_path / "t"))
    orta = subprocess.run(["ffmpeg", "-v", "error", "-i", resim[0], "-vf", "scale=3:1:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    assert sahne == [0] and all(yakin(orta[i:i + 3], (0, 0, 255)) for i in (0, 3, 6)), list(orta)
