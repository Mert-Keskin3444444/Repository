"""Uzun video: hazır bölümlerin birleştirilmesi (gerçek ffmpeg) ve daemon'un film yolu."""
import subprocess
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "video"))

import otonom_daemon as d  # noqa: E402
import otonom_film as f  # noqa: E402

RENK = {"red": (255, 0, 0), "green": (0, 128, 0), "blue": (0, 0, 255)}


def calistir(cmd, zaman, ek=None):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=zaman)
    return r.returncode, (r.stdout + r.stderr)[-700:]


def bolum(klasor, ad, renk, hz, sn=1.0, boyut="180x320", ses_sn=None, ek=()):
    yol = klasor / f"otonom_{ad}_720p60.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"color={renk}:s={boyut}:r=60:d={sn}", "-f", "lavfi", "-i",
                    f"sine=f={hz}:r=48000:d={ses_sn or sn}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", *ek,
                    "-c:a", "aac", "-ac", "2", str(yol)], check=True)
    return yol


def piksel(yol, an, w, h, x=None, y=None):
    ham = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(an), "-i", str(yol), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    i = ((y if y is not None else h // 2) * w + (x if x is not None else w // 2)) * 3
    return tuple(ham[i:i + 3])


def frekans(yol, an):
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-ss", str(an), "-t", "0.2", "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    np = pytest.importorskip("numpy")
    x = np.frombuffer(ham, dtype=np.int16).astype(float)
    return np.abs(np.fft.rfft(x)).argmax() * 8000 / len(x)


def yakin(a, b):
    return all(abs(x - y) < 25 for x, y in zip(a, b))


@pytest.fixture
def cikti(tmp_path, monkeypatch):
    monkeypatch.setattr(f, "CIKTI", str(tmp_path))
    return tmp_path


def test_ayni_bolumler_kayipsiz_birlesir_ses_kaymaz(cikti):
    # İlk bölümün sesi görüntüsünden uzun: düzeltilmezse sonraki bölümler geç başlar
    bolum(cikti, "a", "red", 400, ses_sn=1.3)
    bolum(cikti, "b", "green", 800, ses_sn=0.7)
    bolum(cikti, "c", "blue", 1600)
    notlar = []
    k = f.bolumleri_bul([{"id": x, "baslik": x} for x in "abc"], notlar)
    yol = f.film_yap("film_x1", k, True, calistir, notlar)
    assert yol and Path(yol).name == "film_x1_180p60.mp4" and "kayıpsız" in notlar[-1], notlar
    o = f.olc(yol)
    assert o["kare"] == 180
    for an, renk, hz in ((0.5, "red", 400), (1.05, "green", 800), (1.4, "green", 800), (2.1, "blue", 1600), (2.7, "blue", 1600)):
        assert yakin(piksel(yol, an, 180, 320), RENK[renk]), an
        assert abs(frekans(yol, an) - hz) < 15, an
    np = pytest.importorskip("numpy")
    x = np.abs(np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-ac", "1", "-ar", "8000", "-f", "s16le", "-"],
                                            capture_output=True, check=True).stdout, np.int16).astype(float))
    assert all(x[8000 * i - 80:8000 * i - 24].max() < 0.3 * x[8000 * i - 4000:8000 * i - 2000].max() for i in (1, 2))      # müzik bölüm sonunda patlamaz
    assert (cikti / "otonom_a_720p60.mp4").is_file()
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-f", "null", "-"], capture_output=True, text=True)
    assert r.returncode == 0 and not r.stderr


def test_filmin_altyazisi_bolumlerin_yerine_kayar(cikti):
    bolum(cikti, "a", "red", 400)
    bolum(cikti, "b", "green", 800, sn=2.0)
    k = f.bolumleri_bul([{"id": x, "baslik": x} for x in "ab"], [])
    Path(k[0]["yol"] + ".srt").write_text("1\n00:00:00,100 --> 00:00:00,950\nIşık söndü.\n\n", encoding="utf-8")
    yol = f.film_yap("film_x1", k, True, calistir, [])
    assert yol and not Path(yol + ".srt").exists()          # ikinci bölümün altyazısı yok: yarım altyazı yüklenmez
    Path(k[1]["yol"] + ".srt").write_text("1\n00:00:00,000 --> 00:00:00,500\nKapı açıldı.\n\n2\n00:00:00,500 --> 00:00:01,900\nSon.\n\n", encoding="utf-8")
    yol = f.film_yap("film_x1", k, True, calistir, [])
    assert Path(yol + ".srt").read_text(encoding="utf-8") == (
        "1\n00:00:00,100 --> 00:00:00,950\nIşık söndü.\n\n2\n00:00:01,000 --> 00:00:01,500\nKapı açıldı.\n\n"
        "3\n00:00:01,500 --> 00:00:02,900\nSon.\n\n")
    assert f.film_altyazisi([{**k[0], "sure": 3599.95}, k[1]]).split("\n")[5] == "00:59:59,950 --> 01:00:00,450"


def test_farkli_kodlanmis_ve_farkli_yonlu_bolum_yeniden_kodlanir(cikti):
    bolum(cikti, "a", "red", 400, sn=2)
    bolum(cikti, "b", "green", 800, boyut="320x180")
    bolum(cikti, "c", "blue", 1600, boyut="360x640", ek=("-bf", "0"))
    notlar = []
    yol = f.film_yap("film_x2", f.bolumleri_bul([{"id": x, "baslik": x} for x in "abc"], notlar), True, calistir, notlar)
    assert yol and "yeniden kodlandı" in notlar[-1], notlar
    o = f.olc(yol)
    assert (o["w"], o["h"], o["kare"]) == (180, 320, 240)
    assert yakin(piksel(yol, 2.5, 180, 320), RENK["green"]) and piksel(yol, 2.5, 180, 320, y=10)[1] > 40   # üstü siyah değil, bulanık dolgu
    assert yakin(piksel(yol, 3.5, 180, 320), RENK["blue"]) and abs(frekans(yol, 3.5) - 1600) < 15


def test_eksik_bolum_atlanir_tek_bolumle_film_olmaz(cikti):
    bolum(cikti, "a", "red", 400)
    (cikti / "otonom_b_720p60.mp4").write_bytes(b"bozuk")
    notlar = []
    k = f.bolumleri_bul([{"id": "a", "baslik": "A"}, {"id": "b", "baslik": "B"}, {"id": "yok", "baslik": "C"}], notlar)
    assert len(k) == 1 and len(notlar) == 2
    assert f.film_yap("film_x", k, True, calistir, notlar) is None


def test_yuklemesi_yinelenen_bolum_verilen_yoldan_bulunur(cikti):
    yol = bolum(cikti, "asil", "red", 400)
    assert f.bolumleri_bul([{"id": "sonray", "baslik": "A", "dosya": str(yol)}], [])[0]["yol"] == str(yol)


def test_bolum_listesi_youtube_kuralina_uyar():
    k = [{"baslik": x, "sure": s} for x, s in (("Bir", 15.4), ("İki", 50), ("Üç", 20))]
    assert f.bolum_listesi(k) == "Bölümler\n0:00 Bir\n0:15 İki\n1:05 Üç"
    assert f.bolum_listesi(k[:2]) == "" and f.bolum_listesi([*k, {"baslik": "Kısa", "sure": 9}]) == ""


def _daemon(monkeypatch, tmp_path, sureler, is_ek=None, eksik=()):
    giden, yayin = [], []
    monkeypatch.setattr(d, "DURUM_DOSYASI", str(tmp_path / "durum.json"))
    monkeypatch.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    monkeypatch.setattr(d, "fetch_queue", lambda: {})
    monkeypatch.setattr(d, "_fetch_runpod_balance", lambda: None)
    monkeypatch.setattr(d, "_latest_mp4_fps", lambda y: 60.0)
    monkeypatch.setattr(f, "bolumleri_bul", lambda b, n: n.extend(eksik) or [{"yol": "x", "baslik": f"B{i}", "sure": s} for i, s in enumerate(sureler)])
    film = tmp_path / "film_1_720p60.mp4"
    film.write_bytes(b"x")
    monkeypatch.setattr(f, "film_yap", lambda *a: str(film))
    monkeypatch.setitem(sys.modules, "otonom_uretim", None)      # film yolu görüntü üretimine hiç uğramaz
    monkeypatch.setattr(d, "youtube_yayinla", lambda y, m, dikey, otomatik, **k: yayin.append((m, dikey)) or
                        {"ok": True, "video_id": "abcdefghijk", "url": "https://youtu.be/abcdefghijk", "hata": "", "uyarilar": []})
    job = {"id": "film_1", "konu": "Uzun video: 3 bölüm", "baslik": "Haftanın Filmi", "aciklama": "Üç hikâye.", "etiketler": ["a"], "ilk_yorum": "Yorum",
           "bolumler": [{"id": "a", "baslik": "A"}], "sure": 45, "cozunurluk": "720p60", "yayin_turu": "short", "tts": "yok", **(is_ek or {})}
    d.process_job(job, "manuel")
    return giden, yayin


def test_daemon_filmi_uretmeden_birlestirip_yukler(monkeypatch, tmp_path):
    giden, yayin = _daemon(monkeypatch, tmp_path, [60, 70, 80])
    metin, dikey = yayin[0]
    assert "0:00 B0\n1:00 B1\n2:10 B2" in metin["aciklama"] and dikey is False      # 3 dakikayı aşan dikey video Short değildir
    assert giden[-1]["yayin"]["videoId"] == "abcdefghijk" and "210 sn" in giden[-1]["message"]


def test_filme_giremeyen_bolum_yayin_mesajinda_yazar(monkeypatch, tmp_path):
    giden, _ = _daemon(monkeypatch, tmp_path, [60, 70, 80], eksik=["bölüm atlandı, dosyası yok ya da bozuk: Fener", "3 bölüm, kopyalandı"])
    mesaj = giden[-1]["message"]
    assert "⚠️ bölüm atlandı, dosyası yok ya da bozuk: Fener" in mesaj and mesaj.count("⚠️") == 1 and "kopyalandı" not in mesaj


def test_kisa_dikey_film_short_kalir_ve_hazir_film_bolumleriyle_yuklenir(monkeypatch, tmp_path):
    hazir = tmp_path / "film_1_720p60.mp4"
    _, yayin = _daemon(monkeypatch, tmp_path, [20, 20, 20], {"hazir_video": str(hazir)})
    assert yayin[0][1] is True and yayin[0][0]["aciklama"].count("Bölümler") == 1


def test_tanitim_filmi_yalniz_acilis_cumlelerini_alir(cikti):
    # İlk cümle 3,4 saniyede biter; ondan önce biten iki sözlük giriş tek başına alınmaz.
    srt = "1\n00:00:00,000 --> 00:00:01,200\nDur!\n\n2\n00:00:01,200 --> 00:00:03,400\nHalat kopuyor.\n\n3\n00:00:03,400 --> 00:00:05,900\nKaptan koştu.\n\n"
    for ad, renk, hz in (("a", "red", 400), ("b", "green", 800)):
        Path(str(bolum(cikti, ad, renk, hz, sn=6)) + ".srt").write_text(srt, encoding="utf-8")
    bolum(cikti, "c", "blue", 1600, sn=2)                    # açılıştan kısa video bütünüyle girer
    notlar = []
    k = f.bolumleri_bul([{"id": x, "baslik": x, "acilis": True} for x in "abc"], notlar)
    assert [round(x["sure"], 2) for x in k] == [3.4, 3.4, 2.0] and not notlar
    yol = f.film_yap("film_t1", k, True, calistir, notlar)
    assert yol and f.olc(yol)["kare"] == round(8.8 * 60) and not Path(yol + ".srt").exists(), notlar
    for an, renk, hz in ((3.1, "red", 400), (3.6, "green", 800), (6.5, "green", 800), (7.2, "blue", 1600)):
        assert yakin(piksel(yol, an, 180, 320), RENK[renk]), an
        assert abs(frekans(yol, an) - hz) < 15, an


def test_acilis_cumlesi_bulunamazsa_ilk_sahne_alinir(cikti):
    yol = str(bolum(cikti, "a", "red", 400, sn=6))
    assert f.kesmeler(yol) == [] and f.acilis_sonu(yol) == f.ACILIS_YEDEK_SN
    for metin in ("bozuk", "1\n00:00:00,000 --> 00:00:12,000\nBitmeyen uzun cümle.\n\n", "1\n00:00:00,000 --> 00:00:04,000\nyarım kalan söz\n\n"):
        Path(yol + ".srt").write_text(metin, encoding="utf-8")
        assert f.acilis_sonu(yol) == f.ACILIS_YEDEK_SN


def test_acilis_sahne_gecisinde_kesilir(cikti):
    # Sahne 4. saniyede değişiyor, altyazının satırı ondan 0,3 sn sonra bitiyor: sonraki sahneden kare görünmez.
    for ad, renk in (("x", "red"), ("y", "blue")):
        bolum(cikti, ad, renk, 400, sn=4)
    yol = f.film_yap("film_s", f.bolumleri_bul([{"id": x, "baslik": x} for x in "xy"], []), True, calistir, [])
    Path(yol + ".srt").unlink(missing_ok=True)
    assert abs(f.acilis_sonu(yol) - 4) < 0.02           # altyazısı olmayan eski video
    Path(yol + ".srt").write_text("1\n00:00:00,000 --> 00:00:04,300\nHalat koptu.\n\n", encoding="utf-8")
    assert abs(f.acilis_sonu(yol) - 4) < 0.02
    Path(yol + ".srt").write_text("1\n00:00:00,000 --> 00:00:06,000\nHalat koptu.\n\n", encoding="utf-8")
    assert f.acilis_sonu(yol) == 6                      # geçiş cümlenin ortasında: söz yarıda kalmaz
