"""Kalite Kapısı'nın pod tarafı: hangi üretim notu kesin kusurdur ve kusurlu video kendiliğinden yayınlanır mı?"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "video"))
import otonom_daemon as d  # noqa: E402
import otonom_inceleme as i  # noqa: E402
import otonom_kalite as k  # noqa: E402

METIN = {"baslik": "Kapı", "aciklama": "a", "etiketler": ["x"], "ilk_yorum": "y", "kapak": "Kapı", "prompt": "bir ||| iki ||| üç ||| dört", "seslendirme": "a ||| b ||| c ||| d"}
IS = {"id": "a1", "sure": 20, "yayin_turu": "short", "cozunurluk": "720p60"}
KUSURLU = ["müzik x/1.opus (CC0-1.0)", "denetçinin geçiremediği: ana görsel yas, 3. sahne el"]


def kodlar(*notlar, sahne=4, parca=4):
    return {x["kod"]: x["sahne"] for x in k.kusurlar(list(notlar), sahne, parca)}


def test_olagan_notlar_kusur_sayilmaz():
    assert kodlar("4 sahne tek ana görselden (benzerlik 0.71-0.84), 512 sn, süre daraldığı için 1 sahnede daha az deneme", "4 kare gerçek fotoğraf modelinden geçti, 3 el düzgün çıkmadı",
                  "kareler metinle denetlendi (uyum 0.61-0.92)", "müzik sinematik/1.opus (CC0-1.0), ortam ruzgar",
                  "müziksiz", "altyazı: klasik", "altyazı sese hizalandı: 3/4 satır", "seslendirme voxcpm2, anlatıcı macera, 4 satır", "yüz portresine döndürüldü: 44 baş (tutmayan 12 başta videodaki yüz kaldı)",
                  "parça 2/4 üretim sırasında yeniden çizildi (ekran kararıyor), düzeldi", "klip denetimi: 4 klibe bakıldı, 1 yeniden çizim, 3 sn", "UYARI: kare denetçisi çalışmadı, kareler yalnız benzerlikle seçildi",
                  "tek nefeste okunamadı (sessiz), satır satır okundu", "denetçinin geçiremediği: ana görsel el", "ara plan: 2. sahne", "DİKKAT: küçük yüz netleştirme çalışmadı",
                  "DİKKAT: klipte gerçek fotoğraf modeli kart doldu, bir kez daha denenecek: OutOfMemoryError: x", "1080x1920 60 fps 20.4 sn") == {}


def test_kusurun_sahnesi_bulunur_ara_plan_girdigi_sahneye_yazilir():
    ara = "ara plan: 2. sahne, 4. sahne"
    assert kodlar("denetçinin geçiremediği: ana görsel el, 3. sahne yuz, 5. sahne kol, 6. sahne ten", ara) == {"kare_yuz": [3], "kare_kol": [2], "kare_ten": [4]}
    assert kodlar("DİKKAT: parça 5/6 kusurlu kaldı (görüntü hiç kıpırdamıyor, renkler patlıyor), ikinci çizim de düzeltmedi", ara) == {"donuk": [2], "renk": [2]}
    assert kodlar("DİKKAT: parça 4/6 kusurlu kaldı (ekran kararıyor), yeniden çizim hakkı bitmişti", sahne=2, parca=6) == {"karanlik": [2]}      # 30 saniyede iki sahne
    assert kodlar("parça 1/4 üretim sırasında yeniden çizildi (ekran kararıyor, görüntü hiç kıpırdamıyor), kalan kusur: görüntü hiç kıpırdamıyor") == {"donuk": [1]}
    assert kodlar("DİKKAT: sırtı dönük kahraman kameraya döndü, yüzünü model uydurdu: parça 1, 2") == {"donen": [1, 2]}


def test_yuzun_cogu_portresine_donmediyse_kusurdur():
    assert kodlar("yüz portresine döndürüldü: 5 baş (tutmayan 6 başta videodaki yüz kaldı)") == {"yuz": []}
    assert kodlar("yüz portresine döndürüldü: 6 baş (tutmayan 6 başta videodaki yüz kaldı)") == {}


def test_gercek_fotograf_modeli_dusen_video_kusurludur():
    """Mert: "çizgi film kalitesinde" ten gitsin. O adım karede ya da klipte düşerse video kendiliğinden yayına çıkmaz."""
    kare = [(KOK / f"video/{ad}.py").read_text(encoding="utf-8") for ad in ("otonom_uretim", "otonom_gercek")]
    for soz in ("gerçek fotoğraf modeli kurulamadı", "gerçek fotoğraf modeli açılamadı", "gerçek fotoğraf modeli olmadan yeniden denendi", "model yarıda düştü", "ten ve kumaş dokusu tazelenemedi",
                "doku tazeleme çalışmadı", "yüz, hareket ve doku adımları bırakıldı"):
        assert soz in kare[0] and kodlar(f"UYARI: {soz}: x") == {"gercek": []}, soz
    from otonom_uretim import _yuz_hatasi

    for soz in ("durdu, kareler olduğu gibi kalacak", "açılamadı, kareler olduğu gibi kalacak"):
        assert soz in kare[1] and kodlar(*_yuz_hatasi(f"[otonom_gercek] {soz}: ValueError: x")) == {"gercek": []}, soz
    assert "kart doldu, bir kez daha denenecek" in kare[1]
    klip = (KOK / "video/runpod/doku_tazele.py").read_text(encoding="utf-8")
    assert "[!] insanlar ayrıca çizilemedi (" in klip and kodlar(*_yuz_hatasi("[!] insanlar ayrıca çizilemedi (kart belleği doldu), kalan kareler eski yoldan çizilecek")) == {"gercek": []}


def test_desenler_notlari_yazan_kodun_sozleridir():
    """Not başka sözle yazılmaya başlarsa kapı kusuru sessizce kaçırırdı."""
    from otonom_klip_denetimi import ADLAR
    from otonom_uretim import _yuz_hatasi

    assert {k.KLIP["donen" if ad == "yuz" else ad] in soz for ad, soz in ADLAR.items()} == {True} and len(ADLAR) == len(k.KLIP)
    kaynak = {ad: (KOK / f"video/{ad}.py").read_text(encoding="utf-8") for ad in ("otonom_uretim", "otonom_audio", "otonom_konusma", "otonom_film", "otonom_klip_denetimi", "otonom_tts", "otonom_sesim")}
    for ad, soz in (("otonom_uretim", "UYARI: ortak ana görsel çizilemedi, "), ("otonom_uretim", "UYARI: altyazı yazılamadı ("), ("otonom_uretim", "sözleri anlatıcı okudu"),
                    ("otonom_uretim", "dudağı söze uymuyor"), ("otonom_uretim", "sırtı dönük kahraman kameraya döndü, yüzünü model uydurdu: parça "), ("otonom_uretim", "denetçinin geçiremediği: "),
                    ("otonom_uretim", '"ara plan: " + ", ".join(f"{no + 1}. sahne"'), ("otonom_uretim", "yüz portresine döndürüldü: {m[1]} baş"), ("otonom_uretim", " (tutmayan {m[2]} başta"),
                    ("otonom_audio", "UYARI: müzik konamadı ("), ("otonom_audio", "hikâyeyi hazır anlatıcı okudu"), ("otonom_sesim", "hazır anlatıcı okudu ("), ("otonom_konusma", "dudağı söze tam uymuyor"),
                    ("otonom_film", "bölüm atlandı, "), ("otonom_klip_denetimi", "kusurlu kaldı ({neden}), "), ("otonom_klip_denetimi", "kalan kusur: "), ("otonom_tts", 'f"satır {no + 1}: {kusur}"')):
        assert soz in kaynak[ad], (ad, soz)
    doku = (KOK / "video/runpod/doku_tazele.py").read_text(encoding="utf-8")
    satirlar = re.findall(r'print\(f"(\[\S+\] yüzler portre[^{]+\()', doku)
    assert len(satirlar) == 3 and all(kodlar(*_yuz_hatasi(s + "ValueError: x)")) == {"yuz": []} for s in satirlar)
    assert kodlar("UYARI: müzik konamadı (OSError: x), ortam ruzgar", "UYARI: altyazı yazılamadı (ValueError: x)", "satır 2: sessiz", "bölüm atlandı, dosyası yok ya da bozuk: X") == \
        {"muzik": [], "altyazi": [], "okuma": [], "bolum": []}


def test_an_yazilir_ve_yuklemesi_yinelenen_videonun_kusuru_unutulmaz(tmp_path, monkeypatch):
    v = str(tmp_path / "v.mp4")
    monkeypatch.setattr(i, "sure_olc", lambda video: 20.4)
    beklenen = [{"kod": "kare_el", "sahne": [3], "an": 13}]
    assert k.bul(IS, METIN, v, KUSURLU) == beklenen and k.bul(IS, METIN, v, []) == beklenen
    assert k.bul(IS, METIN, str(tmp_path / "saglam.mp4"), ["müziksiz"]) == [] and not list(tmp_path.glob("saglam*"))

    basta = str(tmp_path / "basta.mp4")          # sonu başta gösteren videoda sahneler başa konan parçadan sonra başlar
    (tmp_path / "basta.mp4.basta").write_text("2.400")
    assert k.bul(IS, METIN, basta, KUSURLU) == [{**beklenen[0], "an": 14}]

    def bozuk(video):
        raise OSError("ffprobe yok")

    monkeypatch.setattr(i, "sure_olc", bozuk)
    assert k.bul(IS, METIN, v, KUSURLU) == [{"kod": "kare_el", "sahne": [3]}]
    (tmp_path / "v.mp4.kusur.json").write_text("{yarım")
    assert k.oku(v) == [] and k.bul({"sure": "?"}, METIN, v, KUSURLU) == []             # okunamayan not videoyu durdurmaz


@pytest.fixture
def pod(tmp_path, monkeypatch):
    """Yüklemesi sahte daemon; döndürdüğü işlev bir videoyu bitirir: (herkese açık mı, bitiş bildirimi, sonradan yollananlar, paylaşım kaydı)."""
    monkeypatch.setattr(d, "DURUM_DOSYASI", str(tmp_path / "q" / "isler.json"))
    monkeypatch.setattr(d.paylasim_gonder, "SIRA", str(tmp_path / "q" / "paylasim"))
    monkeypatch.setattr(d.paylasim_gonder, "arkada_gonder", lambda: None)
    monkeypatch.setattr(d.arsiv_gonder, "not_birak", lambda *a: None)
    monkeypatch.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    monkeypatch.setattr(d, "_dikey_mi", lambda p: None)
    monkeypatch.setattr(d, "_fetch_runpod_balance", lambda: None)
    monkeypatch.setattr(i, "sure_olc", lambda video: 20.0)
    monkeypatch.setattr(i, "gonder", lambda *a: None)
    monkeypatch.setattr(i, "_arkada", lambda ad, govde: arka.append(ad))
    monkeypatch.setenv("MERT_KALITE_KAPISI", "")
    arka, giden = [], []
    monkeypatch.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)

    def bitir(bot, notlar, video="v.mp4", yuklenir=True, **ek):
        acik = []
        monkeypatch.setattr(d, "_http_json", lambda *a, **b: {"queue": [], **bot})
        monkeypatch.setattr(d, "youtube_yayinla", lambda v, m, dikey, otomatik, **b: acik.append(otomatik) or
                            {"ok": yuklenir, "video_id": "VID" if yuklenir else "", "url": "https://youtu.be/VID", "hata": "" if yuklenir else "kota", "uyarilar": []})
        yol = tmp_path / video
        yol.write_bytes(b"x")
        arka.clear()
        d.fetch_queue()
        d._yayinla_ve_bitir({**IS, **ek}, METIN, "auto", str(yol), True, True, 0.0, notlar, lambda s: None)
        return acik[0], next(p for p in reversed(giden) if "message" in p), list(arka), json.loads((tmp_path / "q/paylasim/a1.json").read_text())["bilgi"]
    return bitir


@pytest.mark.parametrize("bot,notlar,acik", [
    ({"yt_upload_mode": "auto", "kalite_kapisi": True}, KUSURLU, False),
    ({"yt_upload_mode": "auto", "kalite_kapisi": True}, ["müziksiz"], True),
    ({"yt_upload_mode": "auto"}, KUSURLU, True),                    # kapı kapalı ya da bot eski: bugünkü gibi
])
def test_kapi_acikken_yalniz_kusurlu_video_gizli_yuklenir(pod, bot, notlar, acik):
    herkese, m, arka, kopya = pod(bot, notlar)
    assert herkese is acik and ("YAYINDA" in m["message"]) is acik and ("yayin" in m) is not acik
    assert m.get("kusur") == ([{"kod": "kare_el", "sahne": [3], "an": 12}] if notlar is KUSURLU else None)
    assert m.get("kapi") == kopya.get("kapi") == (None if acik else True) and arka == ([] if acik else ["kusur"])


def test_saatli_ve_yuklemesi_yinelenen_video_da_kapida_durur(pod):
    kapi = {"yt_upload_mode": "takvim", "kalite_kapisi": True}
    herkese, m, _, kopya = pod(kapi, KUSURLU, yayin_ani=1798560000000)
    assert not herkese and m["kapi"] and m["yayin"]["videoId"] == "VID" and kopya["kapi"]
    _, m, arka, kopya = pod({**kapi, "yt_upload_mode": "auto"}, KUSURLU, "y.mp4", yuklenir=False)       # YouTube almadı: öteki hesaplara da gitmesin
    assert m["tekrar"]["hazir_video"].endswith("y.mp4") and m["kapi"] and kopya["kapi"] and not kopya["youtube"] and not arka
    herkese, m, *_ = pod({**kapi, "yt_upload_mode": "auto"}, [], "y.mp4", id="a1y", asil_id="a1", hazir_video="y.mp4")
    assert not herkese and m["kusur"][0]["kod"] == "kare_el"


def test_yuklemenin_ardindan_kapanan_podda_kusur_unutulmaz(pod, tmp_path, monkeypatch):
    v, giden, arka = tmp_path / "v.mp4", [], []
    v.write_bytes(b"x")
    monkeypatch.setenv("MERT_KALITE_KAPISI", "1")
    k.bul(IS, METIN, str(v), KUSURLU)
    monkeypatch.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    monkeypatch.setattr(i, "_arkada", lambda ad, govde: arka.append(ad))
    monkeypatch.setattr(d, "is_metinleri", lambda job: METIN)
    d._yarim_yayini_bitir(IS, {"hazir": str(v), "yayin": {"video_id": "VID", "url": "u", "otomatik": False, "dikey": True}})
    assert giden[0]["kapi"] and giden[0]["kusur"][0]["sahne"] == [3] and giden[0]["yayin"]["videoId"] == "VID" and arka == ["kusur"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_yalniz_kusurlu_sahnelerin_kareleri_gider(tmp_path, monkeypatch):
    v, giden = str(tmp_path / "v.mp4"), []
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=180x320:d=8:r=10", v], check=True)
    monkeypatch.setattr(i, "_yolla", giden.append)
    assert i.kusuru_gonder(METIN, v, True, "VID", [{"kod": "muzik", "sahne": []}]) is None
    i.kusuru_gonder(METIN, v, True, "VID", [{"kod": "kare_el", "sahne": [2, 4]}, {"kod": "donuk", "sahne": [1]}]).join()
    kare = giden[0]["kusur_kare"]
    assert kare["sahneler"] == [1, 2, 4] and len(kare["resimler"]) == 2 and kare["videoId"] == "VID"
