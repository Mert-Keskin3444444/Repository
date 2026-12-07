"""seedance ve orta (varsayılan) renk profili kalibrasyonu: kırmızı kanal ve cilt doygunluğu güvenli sınırda.

Pod testi (6 Ara, hizli_sinema_karsilastirma.jpg): eski seedance (tokluk 1.28 + vurgularda rh=0.05),
CFG 5 sinema çıktısında stüdyoyu tamamen kırmızı-turuncuya, cildi turuncuya yakıyordu. Bu test
üretimdeki filtre zincirini (renk_filtreleri) gerçek ffmpeg ile renk yamalarına uygular ve ölçer.
Eski profilde ölçülen değerler (aynı yamalar): turuncu yüzey R 230->255 (kırpılma), doygunluk +0.15;
koyu ten +0.21; açık ten +0.10; orta gri 0.00->0.11 (sarı döküm).
"""
import colorsys
import importlib.util
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"

YAMALAR = {
    "acik_ten":       (224, 172, 140),
    "koyu_ten":       (141, 85, 60),
    "turuncu_studyo": (230, 95, 45),
    "kirmizi":        (200, 40, 30),
    "golge":          (40, 40, 40),
    "gri":            (128, 128, 128),
    "gok":            (110, 160, 220),
    "yesil":          (70, 140, 60),
    "beyaz":          (235, 235, 235),
}
ESKI_SEEDANCE = {  # kalibrasyon öncesi profil: testin eski hatayı gerçekten yakaladığını kanıtlar
    "kontrast": 1.12, "tokluk": 1.28, "keskinlik": 0.7, "sicaklik": 0.03,
    "egri": "0/0 0.25/0.27 0.5/0.54 0.75/0.79 1/1",
    "teal_orange": "rs=-0.04:gs=0.02:bs=0.06:rm=0.00:gm=0.00:bm=0.00:rh=0.05:gh=0.02:bh=-0.04",
}


def _ffmpeg():
    yol = shutil.which("ffmpeg")
    if yol:
        return yol
    try:
        import imageio_ffmpeg  # CI'da kurulu (ci.yml)
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        pytest.skip("ffmpeg yok")


@pytest.fixture(scope="module")
def renk():
    spec = importlib.util.spec_from_file_location("_t_renk_kal", RUNPOD / "renk_duzenle.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _olc(renk, profil, tmp_path):
    """Her yamanın (giriş RGB, çıkış ortalama RGB, doygunluk farkı)."""
    img = np.zeros((64, 64 * len(YAMALAR), 3), np.uint8)
    for i, c in enumerate(YAMALAR.values()):
        img[:, i * 64:(i + 1) * 64] = c
    giris, cikis = tmp_path / "p.png", tmp_path / "o.png"
    Image.fromarray(img).save(giris)
    vf = ",".join(renk.renk_filtreleri(profil) + ["format=rgb24"])
    subprocess.run([_ffmpeg(), "-v", "error", "-y", "-i", str(giris), "-vf", vf, str(cikis)], check=True)
    o = np.asarray(Image.open(cikis).convert("RGB")).astype(float)
    sonuc = {}
    for i, (ad, c) in enumerate(YAMALAR.items()):
        m = o[16:48, i * 64 + 16:i * 64 + 48].reshape(-1, 3)
        ort = m.mean(0)
        s0 = colorsys.rgb_to_hsv(*[x / 255 for x in c])[1]
        s1 = colorsys.rgb_to_hsv(*(ort / 255))[1]
        sonuc[ad] = {"rgb": ort, "maks_r": m[:, 0].max(), "doy": s1, "fark": s1 - s0}
    return sonuc


def _guvenli_mi(s):
    """Kabul kriteri; ihlal listesini döner (boş = güvenli)."""
    ihlal = []
    for ad in ("turuncu_studyo", "kirmizi"):
        if s[ad]["maks_r"] >= 250:
            ihlal.append(f"{ad}: kırmızı kanal kırpılıyor (R={s[ad]['maks_r']:.0f})")
        if s[ad]["fark"] > 0.05:
            ihlal.append(f"{ad}: kırmızı-turuncu doygunluk +{s[ad]['fark']:.2f} (> 0.05)")
    for ad in ("turuncu_studyo", "kirmizi", "koyu_ten", "gok", "yesil"):
        if s[ad]["fark"] < -0.15:
            ihlal.append(f"{ad}: renk griye çöktü (doygunluk {s[ad]['fark']:+.2f})")
    for ad, sinir in (("acik_ten", 0.06), ("koyu_ten", 0.08)):
        if s[ad]["fark"] > sinir:
            ihlal.append(f"{ad}: cilt doygunluğu +{s[ad]['fark']:.2f} (> {sinir})")
    r, _, b = s["koyu_ten"]["rgb"]
    if r / b > 2.35 * 1.25:
        ihlal.append(f"koyu_ten: R/B {r / b:.2f} (turuncuya kayma > %25)")
    for ad in ("gri", "beyaz"):
        if s[ad]["doy"] > 0.05:
            ihlal.append(f"{ad}: nötr tonda renk dökümü {s[ad]['doy']:.2f}")
    return ihlal


@pytest.mark.parametrize("ad", ["seedance", "orta"])  # orta: 1080p/4K varsayılanı
def test_kirmizi_ve_cilt_guvenli_sinirda(renk, tmp_path, ad):
    s = _olc(renk, renk.PROFILLER[ad], tmp_path)
    assert _guvenli_mi(s) == []


def test_eski_orta_sinirlari_asiyordu(renk, tmp_path):
    """Kalibrasyon öncesi orta (tokluk 1.22) kırmızı/koyu ten sınırlarını aşıyordu."""
    eski = dict(renk.PROFILLER["orta"], tokluk=1.22)
    ihlal = " | ".join(_guvenli_mi(_olc(renk, eski, tmp_path)))
    assert "turuncu_studyo" in ihlal and "koyu_ten" in ihlal, ihlal


def test_eski_seedance_sinirlari_asiyordu(renk, tmp_path):
    """Ölçüt gerçek hatayı yakalıyor: eski profil kırpılma ve cilt sınırlarını aşmalı."""
    ihlal = " | ".join(_guvenli_mi(_olc(renk, ESKI_SEEDANCE, tmp_path)))
    assert "kırpılıyor" in ihlal and "koyu_ten" in ihlal and "gri" in ihlal, ihlal


def test_seedance_karakteri_korunur(renk, tmp_path):
    """Kalibrasyon teal-orange görünümü silmesin: gölge teal (B > R), gökyüzü mavi kalır."""
    s = _olc(renk, renk.PROFILLER["seedance"], tmp_path)
    r, g, b = s["golge"]["rgb"]
    assert b - r >= 3 and g - r >= 3, s["golge"]["rgb"]
    r, _, b = s["gok"]["rgb"]
    assert b > r * 1.6
    orta = _olc(renk, renk.PROFILLER["orta"], tmp_path)
    assert s["golge"]["rgb"][2] - s["golge"]["rgb"][0] > orta["golge"]["rgb"][2] - orta["golge"]["rgb"][0]


def _gri_coken_oran(renk, profil, tmp_path):
    """Doygun kırmızı rampası (R 100-255, G 0-60, B 0-20; gerçek aksiyon karesindeki ıslak zemin):
    çıkışta griye çöken (maks-min < 15) piksel oranı."""
    r, g = np.meshgrid(np.linspace(100, 255, 156), np.linspace(0, 60, 61))
    img = np.stack([r, g, (g / 3).round()], -1).astype(np.uint8)
    giris, cikis = tmp_path / "k.png", tmp_path / "ko.png"
    Image.fromarray(img).save(giris)
    vf = ",".join(renk.renk_filtreleri(profil) + ["format=rgb24"])
    subprocess.run([_ffmpeg(), "-v", "error", "-y", "-i", str(giris), "-vf", vf, str(cikis)], check=True)
    o = np.asarray(Image.open(cikis).convert("RGB")).astype(int)
    return float(((o.max(2) - o.min(2)) < 15).mean())


@pytest.mark.parametrize("ad", ["hafif", "orta", "güçlü", "seedance"])
def test_doygun_kirmizi_griye_cokmez(renk, tmp_path, ad):
    assert _gri_coken_oran(renk, renk.PROFILLER[ad], tmp_path) == 0.0


def test_colorbalance_pl_kullanilmaz(renk, tmp_path):
    """colorbalance pl=1 (açıklık koru) mavisi ~0 olan doygun kırmızıyı düz griye çeviriyordu (gerçek
    aksiyon karesinde piksellerin %7.6'sı, 144,22,0 -> 72,72,72): hiçbir profilde olmamalı; ölçüt yakalamalı."""
    for ad, p in renk.PROFILLER.items():
        assert not any("pl=1" in f for f in renk.renk_filtreleri(p, gren=4)), ad
    pl = dict(renk.PROFILLER["seedance"], teal_orange=renk.PROFILLER["seedance"]["teal_orange"] + ":pl=1")
    # pl=1 gray collapse only manifests on ffmpeg 5+; ffmpeg 4.x colorbalance doesn't exhibit the bug
    r = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True)
    ffver = int(r.stdout.split()[2].split(".")[0]) if r.returncode == 0 else 5
    if ffver >= 5:
        assert _gri_coken_oran(renk, pl, tmp_path) > 0.02


def test_gren_zincirin_sonunda(renk):
    zincir = renk.renk_filtreleri(renk.PROFILLER["seedance"], gren=4)
    assert zincir[-1].startswith("noise=") and any(f.startswith("colorbalance=") for f in zincir)
