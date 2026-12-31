"""Mert Engine — biten videoyu arşive yollar (pod tarafı).

Yalnız kuyruk boşken çağrılır: üretimi ve YouTube yüklemesini geciktirmez. Hiçbir hata dışarı sızmaz, toplam süre
sınırlıdır; gönderilemeyen video ağ diskinde kalır ve sonraki açılışta yeniden denenir. Dosya burada ASLA silinmez.
"""
from __future__ import annotations

import base64
import glob
import gzip
import hashlib
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request

CIKTI = os.environ.get("MERT_OUT_DIR", "/workspace/outputs")
DURUM = os.environ.get("MERT_ARSIV_DURUM", "/workspace/queue/arsiv.json")
PARCA = 20 * 1024 * 1024
EN_BUYUK = 200 * 1024 * 1024        # daha büyüğü (4K) 1080p60 kopya olarak gider; aslı diskte kalır
BUTCE_SN = 300
GUNLUK = os.path.join(os.environ.get("MERT_LOG_DIR", "/workspace/logs"), "otonom_daemon.log")
KARE_SINIRI = 450_000               # bayt; kareler bilgi kaydının içinde gider, Worker onu bir istekte çözer
GUNLUK_SINIRI = 4_000_000           # harf; aşan günlüğün başı ve sonu kalır
_vazgecilen: set[str] = set()       # bu açılışta başarısız olanlar: her turda yeniden denenip podu açık tutmasın


def _istek(yol: str, metod: str, veri: bytes, kalan: float) -> None:
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    istek = urllib.request.Request(f"{kok}/arsiv/{yol}", data=veri, method=metod, headers={
        "x-mert-key": os.environ["RUNPOD_API_KEY"].strip(), "User-Agent": "MertEngineArsiv/1.0",
        "Content-Type": "application/octet-stream"})
    urllib.request.urlopen(istek, timeout=max(5.0, min(90.0, kalan))).close()


def _gonderilenler() -> dict:
    try:
        with open(DURUM, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _gonderilenleri_yaz(giden: dict) -> None:
    os.makedirs(os.path.dirname(DURUM), exist_ok=True)
    with open(DURUM + ".tmp", "w", encoding="utf-8") as f:
        json.dump(giden, f)
    os.replace(DURUM + ".tmp", DURUM)


def adi_degisti(eski: str, yeni: str) -> None:
    """Önceki video başka ada taşındı: "gönderildi" kaydı onunla gider, yoksa aynı adla üretilen yeni video arşive hiç gitmez."""
    giden = _gonderilenler()
    if os.path.basename(eski) in giden:
        giden[os.path.basename(yeni)] = giden.pop(os.path.basename(eski))
        try:
            _gonderilenleri_yaz(giden)
        except OSError as exc:
            print(f"[arsiv] kayıt taşınamadı: {type(exc).__name__}", flush=True)


def bekleyenler() -> list[str]:
    """Henüz gönderilmemiş bitmiş videolar, en yenisi önce (önceki açılışlardan kalanlar dahil)."""
    giden = _gonderilenler()
    adaylar = [y for y in [*glob.glob(os.path.join(CIKTI, "otonom_*60.mp4")), *glob.glob(os.path.join(CIKTI, "otonom_*_gunluk.txt.gz"))]
               if re.search(r"_(720p|1080p|4k)60\.mp4$|_gunluk\.txt\.gz$", y) and "otonom_chunk_" not in y
               and os.path.basename(y) not in giden and y not in _vazgecilen]
    return sorted(adaylar, key=os.path.getmtime, reverse=True)


def _gizle(metin: str) -> str:
    """Ortamdaki anahtarlar günlüğe yazılmaz; bir kütüphanenin hata metnine düşmüşse burada silinir."""
    for ad, deger in os.environ.items():
        if re.search(r"KEY|TOKEN|SECRET|PASS|CRED", ad) and len(deger.strip()) >= 8:
            metin = metin.replace(deger.strip(), "***")
    return re.sub(r"Bearer\s+\S+|\bya29\.[\w-]+|\b(?:ghp|gho|ghs|hf|rpa)_\w{10,}|github_pat_\w+", "***", metin)


def gunluk_birak(jid: str, dosya: str | None = None) -> str | None:
    """İşin podda yazdığı bütün satırları (denetçinin soruları, süreler, hata metni) arşive bırakır. Poda girilmez, pod kapanınca günlük kaybolur:
    video hiç çıkmadıysa nedenini yalnız burası söyler."""
    try:
        with open(dosya or GUNLUK, encoding="utf-8", errors="replace") as f:
            metin = f.read()
        bas = metin.find(f"[daemon] is basladi: #{jid} ")
        if bas < 0:
            return None
        metin = _gizle(metin[bas:])
        if len(metin) > GUNLUK_SINIRI:
            metin = f"{metin[:GUNLUK_SINIRI // 4]}\n[...]\n{metin[-3 * GUNLUK_SINIRI // 4:]}"
        yol = os.path.join(CIKTI, f"otonom_{re.sub(r'[^0-9A-Za-z-]', '', jid)[:20]}_{int(time.time())}_gunluk.txt.gz")
        with gzip.open(yol + ".tmp", "wt", encoding="utf-8") as f:
            f.write(metin)
        os.replace(yol + ".tmp", yol)
    except OSError as exc:
        print(f"[arsiv] günlük ayrılamadı: {type(exc).__name__}", flush=True)
        return None
    print(f"[arsiv] #{jid} günlüğü ayrıldı", flush=True)
    return yol


def yarim_gunlugu_birak() -> None:
    """Pod üretimin ortasında kapandıysa o işin günlüğü önceki açılışın dosyasında kalır (start_otonom.sh): o da arşive gider."""
    onceki = re.sub(r"\.log$", ".onceki.log", GUNLUK)
    try:
        with open(onceki, encoding="utf-8", errors="replace") as f:
            metin = f.read()
    except OSError:
        return
    isler = re.findall(r"^\[daemon\] is basladi: #(\S+) ", metin, re.M)
    if isler and f"[arsiv] #{isler[-1]} günlüğü ayrıldı" not in metin and gunluk_birak(isler[-1], onceki):
        try:
            with open(onceki, "a", encoding="utf-8") as f:      # program yeniden başlarsa ikinci kez gönderilmesin
                f.write(f"[arsiv] #{isler[-1]} günlüğü ayrıldı\n")
        except OSError:
            pass


def _kopya(yol: str, bitis: float) -> str:
    if os.path.getsize(yol) <= EN_BUYUK:
        return yol
    kucuk = "/tmp/arsiv_1080p60.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", yol, "-vf",
                    r"scale=if(gt(iw\,ih)\,1920\,1080):-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    "-c:a", "copy", kucuk], check=True, timeout=max(1, bitis - time.time()))
    return kucuk


def _bilgiyi_yaz(kimlik: str, bilgi: dict, bitis: float, **ek) -> None:
    try:
        _istek(kimlik, "POST", json.dumps({**bilgi, **ek}).encode(), bitis - time.time())
    except OSError:
        if not bilgi.pop("kareler", None):
            raise
        _istek(kimlik, "POST", json.dumps({**bilgi, **ek}).encode(), bitis - time.time())      # kareler yüzünden video arşivsiz kalmasın


def gonder(yol: str, bitis: float) -> None:
    kaynak = _kopya(yol, bitis)
    with open(kaynak, "rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(f.read()).hexdigest()
    boyut = os.path.getsize(kaynak)
    kimlik = re.sub(r"[^\w-]", "", re.sub(r"\.mp4$|\.txt\.gz$", "", os.path.basename(yol)))[:60] + "-" + sha[:8]
    bilgi = {"ad": os.path.basename(yol), "boyut": boyut, "parca": -(-boyut // PARCA), "sha256": sha,
             "asil_boyut": os.path.getsize(yol), "uretim_zamani": int(os.path.getmtime(yol))}
    try:
        with open(yol + ".notlar.json", encoding="utf-8") as f:
            bilgi["notlar"] = json.load(f)
    except (OSError, ValueError):
        pass
    try:
        with open(yol + ".sesler.json", encoding="utf-8") as f:
            bilgi["klip_sesleri"] = json.load(f)
    except (OSError, ValueError):
        pass
    try:
        with open(yol + ".kareler.json", encoding="utf-8") as f:
            bilgi["kareler"] = json.load(f)
    except (OSError, ValueError):
        pass
    _bilgiyi_yaz(kimlik, bilgi, bitis)
    with open(kaynak, "rb") as f:
        for no in range(bilgi["parca"]):
            if time.time() > bitis:
                raise TimeoutError("arşiv süre bütçesi doldu")
            _istek(f"{kimlik}/{no}", "PUT", f.read(PARCA), bitis - time.time())
    _bilgiyi_yaz(kimlik, bilgi, bitis, tamam=True)


def not_birak(yol: str, bilgi: dict) -> None:
    """Üretim notlarını videonun yanına yazar; arşive videoyla birlikte gider."""
    try:
        with open(yol + ".notlar.json", "w", encoding="utf-8") as f:
            json.dump(bilgi, f, ensure_ascii=False)
    except (OSError, TypeError) as exc:
        print(f"[arsiv] not yazılamadı: {type(exc).__name__}", flush=True)


def sesleri_sakla(yol: str, parcalar: list[str]) -> None:
    """Görüntü modelinin parçalarla birlikte ürettiği sesler (videoya girmez) silinmeden küçültülüp videonun yanına yazılır; arşive onunla
    gider. Ayak ve olay seslerinin görüntüye oturup oturmadığı bunlarla ölçülür, yoksa her deneme için pod açmak gerekir."""
    sesler = {}
    for i, p in enumerate(q for q in parcalar if q.endswith(".mp4")):
        if not os.path.isfile(p + ".ses.wav"):
            continue
        try:
            opus = subprocess.run(["ffmpeg", "-v", "error", "-i", p + ".ses.wav", "-ac", "1", "-c:a", "libopus", "-b:a", "24k", "-f", "ogg", "-"],
                                  capture_output=True, check=True, timeout=20).stdout
            sesler[f"{i:02d}"] = base64.b64encode(opus).decode()
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"[arsiv] {i}. parçanın sesi saklanamadı: {type(exc).__name__}", flush=True)
    if sesler:
        try:
            with open(yol + ".sesler.json", "w", encoding="utf-8") as f:
                json.dump(sesler, f)
        except OSError as exc:
            print(f"[arsiv] sesler yazılamadı: {type(exc).__name__}", flush=True)


def kareleri_sakla(yol: str, is_klasoru: str) -> None:
    """Ana görsel, boş yer, portreler ve sahnelerin ilk kareleri küçültülüp videonun yanına yazılır; arşive onunla gider. Mekân ya da kişi
    sahneden sahneye değişince neden yalnız bunlarda görünür: ana görsel mi öyle çizildi, sahne mi ondan saptı."""
    klasor, kareler, toplam = os.path.join(is_klasoru, "kareler"), {}, 0
    # Önce ana görsel ve sahneler: sınır dolarsa portreler dışarıda kalır
    for ad in sorted((os.path.basename(p)[:-4] for p in glob.glob(os.path.join(glob.escape(klasor), "*.png"))),
                     key=lambda ad: (not ad.startswith(("ana", "sahne_", "yan_")), ad)):
        try:
            jpg = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(klasor, ad + ".png"), "-vf", "scale=432:-2", "-q:v", "6", "-f", "mjpeg", "-"],
                                 capture_output=True, check=True, timeout=20).stdout
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"[arsiv] {ad} saklanamadı: {type(exc).__name__}", flush=True)
            continue
        if toplam + len(jpg) > KARE_SINIRI:
            continue
        toplam += len(jpg)
        kareler[ad] = base64.b64encode(jpg).decode()
    if kareler:
        try:
            with open(yol + ".kareler.json", "w", encoding="utf-8") as f:
                json.dump(kareler, f)
        except OSError as exc:
            print(f"[arsiv] kareler yazılamadı: {type(exc).__name__}", flush=True)
    print(f"[arsiv] {len(kareler)} kare videoyla gidecek ({toplam // 1000} KB)", flush=True)


def bekleyenleri_gonder() -> int:
    """Gönderilen video sayısı. Exception fırlatmaz."""
    sayi, bitis = 0, time.time() + BUTCE_SN
    try:
        for yol in bekleyenler():
            if time.time() > bitis:
                break
            try:
                gonder(yol, bitis)
            except Exception as exc:
                _vazgecilen.add(yol)
                print(f"[arsiv] {os.path.basename(yol)} gönderilemedi, diskte duruyor: {type(exc).__name__}: {exc}", flush=True)
                if getattr(exc, "code", None) == 507:     # ara depo dolu: ötekiler de sığmaz, sonraki açılışı bekle
                    _vazgecilen.update(bekleyenler())
                    break
                continue
            _gonderilenleri_yaz({**_gonderilenler(), os.path.basename(yol): int(time.time())})
            sayi += 1
            print(f"[arsiv] {os.path.basename(yol)} arşive gönderildi", flush=True)
    except Exception as exc:
        print(f"[arsiv] atlandı: {type(exc).__name__}: {exc}", flush=True)
    return sayi
