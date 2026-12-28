"""Büyütülmüş 60 fps videonun kaynağıyla kıyaslanması: sağlam çıktı geçer, bozuk çıktı yayına gitmeden yakalanır."""
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]

import buyutme_denetimi as bd  # noqa: E402
import otonom_uretim as u  # noqa: E402

pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
KARE, KES = 24, 12


def _yaz(kareler, yol, fps, boy="") -> str:
    h, w = kareler.shape[1:3]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-vf",
                    f"scale={boy or f'{w}:{h}'}:flags=bicubic", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "8", "-pix_fmt", "yuv420p", str(yol)],
                   input=kareler.astype(np.uint8).tobytes(), check=True)
    return str(yol)


def _sahneler() -> np.ndarray:
    """İki sahne: her karede 3 piksel kayan desen."""
    rng, cikan = np.random.default_rng(1), []
    for taban in ((150, 90, 60), (50, 90, 140)):
        d = np.kron(rng.integers(-45, 46, (60, 20)), np.ones((8, 8)))[..., None] + rng.integers(-12, 13, (480, 160, 1)) + np.array(taban)
        cikan += [d[3 * i:3 * i + 256, :144] for i in range(KES)]
    return np.clip(np.stack(cikan), 0, 255)


def _altmis(k: np.ndarray) -> np.ndarray:
    """RIFE'nin sırası: çıkan j. kare kaynakta j * 0,4'te; kesmede uydurma kare yok."""
    cikan = []
    for j in range(KARE * 5 // 2):
        i, t = math.floor(j * 0.4), j * 0.4 % 1
        s = min(i + 1, KARE - 1)
        cikan.append(k[i if t < 0.5 else s] if s == KES else k[i] * (1 - t) + k[s] * t)
    return np.stack(cikan)


@pytest.fixture(scope="module")
def video(tmp_path_factory):
    yer, k = tmp_path_factory.mktemp("bd"), _sahneler()
    return yer, _yaz(k, yer / "k.mp4", 24), _altmis(k)


def _denetle(video, kareler):
    yer, kaynak, _ = video
    return bd.denetle(kaynak, _yaz(kareler, yer / "c.mp4", 60, "432:768"), 24.0, 60)


def test_saglam_ve_netlestirilmis_cikti_gecer(video):
    c = video[2]
    assert _denetle(video, c)[0] == 0
    keskin = np.clip(c + 0.5 * (c - (np.roll(c, 1, 2) + np.roll(c, -1, 2)) / 2), 0, 255)          # netleştirme ayrıntıyı artırır, ışığı değil
    derece, olcum = _denetle(video, keskin)
    assert derece == 0 and "ışığı en çok" in olcum


def _siyah(c):
    c[40] = 0


def _yama(c):
    c[30, 100:140, 40:80] = 0, 255, 0


def _kayik(c):
    c[20:-5] = c[25:].copy()


def _donuk(c):
    c[31:] = c[31]


def _ters_renk(c):
    c[:] = c[..., ::-1].copy()


def _acik(c):
    c += 14


@pytest.mark.parametrize("boz", [_siyah, _yama, _kayik, _donuk, _ters_renk, _acik])
def test_goruntusu_degisen_cikti_agir_sayilir(video, boz):
    c = video[2].copy()
    boz(c)
    derece, olcum = _denetle(video, c)
    assert derece == 2 and ("başka" in olcum and "sn (" in olcum), olcum


def test_kimligi_duzelen_bas_renk_sapmasi_sayilmaz(video):
    """Koyu saç portredeki kır saça dönünce başın yeri değişir; yalnız o yer serbesttir, başka yerdeki sapma yine yakalanır."""
    yer, kaynak, saglam = video
    c, bas = saglam.copy(), {i: [(0.25, 0.3, 0.6, 0.6)] for i in range(KARE)}
    c[:, 90:140, 45:80] = np.clip(c[:, 90:140, 45:80] + 60, 0, 255)
    yol = _yaz(c, yer / "bas.mp4", 60, "432:768")
    assert bd.denetle(kaynak, yol, 24.0, 60)[0] == 2 and bd.denetle(kaynak, yol, 24.0, 60, serbest=bas)[0] == 0
    c[30, 200:240, 40:80] = 0, 255, 0
    assert bd.denetle(kaynak, _yaz(c, yer / "bas2.mp4", 60, "432:768"), 24.0, 60, serbest=bas)[0] == 2


def test_bulanik_ve_gurultulu_cikti_ayrinti_sayilir(video):
    c = video[2]
    bulanik = sum(np.roll(c, (y, x), (1, 2)) for y in range(-2, 3) for x in range(-2, 3)) / 25
    gurultu = np.clip(c + np.random.default_rng(2).integers(-90, 91, (*c.shape[:3], 1)), 0, 255)
    for bozuk in (bulanik, gurultu):
        derece, olcum = _denetle(video, bozuk)
        assert derece == 1 and olcum.startswith("ayrıntı bozuk"), olcum


def test_podun_ffmpegi_tanimadigi_secenek_yazilmaz():
    """Podun ffmpeg'i 4.4: -fps_mode onda yok, bu denetim her videoda sessizce düşüyordu. CI'ın yeni sürümü bunu göstermez."""
    kodlar = [*(KOK / "video").rglob("*.py"), *(KOK / "video").rglob("*.sh")]
    assert len(kodlar) > 50 and not [p.name for p in kodlar if "-fps_mode" in p.read_text(encoding="utf-8")]


def test_okunamayan_video_hata_verir(video):
    with pytest.raises(ValueError):
        bd.denetle(video[1], str(video[0] / "yok.mp4"), 24.0, 60)


# --- üretimde: sapan görüntü o anda yeniden büyütülür -------------------------------------------------------------------------------
@pytest.fixture
def kos(tmp_path, monkeypatch):
    def calis(dereceler, dusen=(), kalan=9000):
        """dereceler: sırayla her büyütmenin denetim sonucu (yazı: denetim düşer). Döner: (komutlar, notlar, kullanılan çıktı)."""
        monkeypatch.setenv("MERT_IS_BITIS", str(time.time() + kalan))
        komutlar, notlar, sira = [], [], iter(dereceler)
        monkeypatch.setattr(u, "GPU_PYTHONLARI", (sys.executable, str(shutil.which("ffmpeg"))))          # ikisi de var olan yol
        monkeypatch.setattr(u, "_buyutme_hazirla", lambda *a: None)
        monkeypatch.setattr(u, "yeniden_ciz", lambda *a: ["--doku", "d"])
        monkeypatch.setattr(u, "olc", lambda y: {"sure": 5.0, "fps": 60.0, "w": 468, "h": 832})

        def denetle(*_):
            if isinstance(d := next(sira), str):
                raise ValueError(d)
            return d, f"ölçüm {d}"
        monkeypatch.setattr(bd, "denetle", denetle)

        def calistir(cmd, *_):
            ad = Path(cmd[1]).stem + ("+ek" if "--doku" in cmd else "")
            komutlar.append(ad)
            Path(cmd[cmd.index("--out") + 1]).write_text(ad)
            return int(ad in dusen), "DOKU=120" if "--doku" in cmd else ""
        cikan = u.altmis_fps("k.mp4", "1080p", str(tmp_path), calistir, notlar, [120], True)
        assert not Path(tmp_path, "altmis_sapan.mp4").exists()
        return komutlar, notlar, Path(cikan).read_text()
    return calis


def test_saglam_goruntu_bir_kez_buyutulur(kos):
    komutlar, notlar, cikan = kos([0])
    assert (komutlar, cikan) == (["hd60+ek"], "hd60+ek")
    assert notlar == ["büyütme denetimi: ESRGAN+RIFE 1080p kaynağıyla aynı (ölçüm 0)", "60 fps ESRGAN+RIFE 1080p", "ten ve kumaş dokusu tazelendi: 120 kare"]


@pytest.mark.parametrize("ilk,ikinci", [(2, 0), (1, 0), (1, 1)])
def test_sapan_goruntu_ek_adimlar_olmadan_yeniden_buyutulur(kos, ilk, ikinci):
    """Aynı iş öteki python'da yinelenmez. Ek adımsız büyütmede yalnız ayrıntı farkı kaldıysa düz büyütmeye düşülmez."""
    komutlar, notlar, cikan = kos([ilk, ikinci])
    assert (komutlar, cikan) == (["hd60+ek", "hd60"], "hd60")
    assert any(n.startswith("DİKKAT: yüz, hareket ve doku adımları bırakıldı") and f"ölçüm {ilk}" in n for n in notlar)
    assert not any("tazelendi" in n for n in notlar)


def test_buyutme_agi_da_sapiyorsa_duz_altmis_kareye_dusulur(kos):
    komutlar, notlar, cikan = kos([2, 2, 0])
    assert (komutlar, cikan) == (["hd60+ek", "hd60", "rife_interp"], "rife_interp")
    assert "60 fps RIFE" in notlar and any("ESRGAN büyütme çalışmadı" in n and "saptı" in n for n in notlar)


def test_her_yol_sapiyorsa_denetim_yaniliyordur_ilk_cikti_kullanilir(kos):
    komutlar, notlar, cikan = kos([2, 2, 2])
    assert (komutlar, cikan) == (["hd60+ek", "hd60", "rife_interp"], "hd60+ek")
    assert any("her yolda sapma gördü" in n for n in notlar) and "ten ve kumaş dokusu tazelendi: 120 kare" in notlar
    assert kos([2], dusen=("hd60", "rife_interp"))[2] == "hd60+ek"                # öteki yollar hiç çalışmadı


def test_denetim_dusunce_ve_ek_adimlar_cokunce_video_yine_cikar(kos):
    _, notlar, cikan = kos(["bozuk dosya"])
    assert cikan == "hd60+ek" and notlar[0] == "büyütme denetimi çalışmadı: ValueError: bozuk dosya"
    komutlar, notlar, cikan = kos([0], dusen=("hd60+ek",))                        # ek adımlar programı düşürdü: büyütme ağı yine kullanılır
    assert (komutlar, cikan) == (["hd60+ek", "hd60+ek", "hd60"], "hd60") and any("bırakıldı" in n for n in notlar)


def test_yeniden_buyutme_is_suresini_asmaz(kos):
    """Süre azsa bozuk görüntü yerine hızlı yola (yalnız RIFE) geçilir; yalnız ayrıntısı değişmiş görüntü olduğu gibi kullanılır."""
    komutlar, _, cikan = kos([2, 0], kalan=600)
    assert (komutlar, cikan) == (["hd60+ek", "rife_interp"], "rife_interp")
    komutlar, notlar, cikan = kos([1], kalan=600)
    assert (komutlar, cikan) == (["hd60+ek"], "hd60+ek") and "DİKKAT: büyütme ince ayrıntıları değiştirmiş olabilir (büyütme denetimi, ESRGAN+RIFE 1080p: ölçüm 1)" in notlar
