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


def test_altyazisiz_stilde_yalniz_filigran_kalir(tmp_path):
    a.yaz(KELIMELER, 1080, 1920, "Kanal", 3.0, str(tmp_path / "a.ass"), "yok")
    assert [_duz(x) for x in _satirlar(tmp_path / "a.ass")] == ["Kanal"]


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


@pytest.mark.parametrize("w,h", [(160, 90), (90, 160)])
def test_yazi_kahramanin_olmadigi_bolgeye_konur(w, h):
    kare = np.full((h, w, 3), 90, np.uint8)
    gurultu = np.random.default_rng(0).integers(0, 255, kare.shape, np.uint8)
    for bas in (False, True):
        x = kare.copy()
        dolu = (slice(None), slice(0, w // 2) if bas else slice(w // 2, None)) if w > h else (slice(0, h // 2) if bas else slice(h // 2, None),)
        x[dolu] = gurultu[dolu]
        sol, ust, *_ = k.yazi_yeri(x)
        assert ((sol if w > h else ust) > .4) == bas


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


def test_neonda_soylenen_kelime_oncekinin_sonuklugunu_devralmaz(tmp_path):
    """ASS etiketleri satır boyunca sürer: önceki kelimenin saydamlığı geri alınmazsa parlayan kelime gri kalır."""
    a.yaz(KELIMELER, 1080, 1920, "", 3.0, str(tmp_path / "a.ass"), "neon", "&H112233&")
    govde = [x for x in (tmp_path / "a.ass").read_text(encoding="utf-8").splitlines() if x.startswith("Dialogue: 1,")]
    for etiket in re.findall(r"\{([^}]*)\}", " ".join(govde)):
        if "3c&H112233&" in etiket:
            assert "1a&H00&" in etiket
