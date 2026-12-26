"""Mert Engine — biten videoyu arşive yollar (pod tarafı).

Yalnız kuyruk boşken çağrılır: üretimi ve YouTube yüklemesini geciktirmez. Hiçbir hata dışarı sızmaz, toplam süre
sınırlıdır; gönderilemeyen video ağ diskinde kalır ve sonraki açılışta yeniden denenir. Dosya burada ASLA silinmez.
"""
from __future__ import annotations

import base64
import glob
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
    adaylar = [y for y in glob.glob(os.path.join(CIKTI, "otonom_*60.mp4"))
               if re.search(r"_(720p|1080p|4k)60\.mp4$", y) and "otonom_chunk_" not in y
               and os.path.basename(y) not in giden and y not in _vazgecilen]
    return sorted(adaylar, key=os.path.getmtime, reverse=True)


def _kopya(yol: str, bitis: float) -> str:
    if os.path.getsize(yol) <= EN_BUYUK:
        return yol
    kucuk = "/tmp/arsiv_1080p60.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", yol, "-vf",
                    r"scale=if(gt(iw\,ih)\,1920\,1080):-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
                    "-c:a", "copy", kucuk], check=True, timeout=max(1, bitis - time.time()))
    return kucuk


def gonder(yol: str, bitis: float) -> None:
    kaynak = _kopya(yol, bitis)
    with open(kaynak, "rb") as f:
        sha = hashlib.file_digest(f, "sha256").hexdigest() if hasattr(hashlib, "file_digest") else hashlib.sha256(f.read()).hexdigest()
    boyut = os.path.getsize(kaynak)
    kimlik = re.sub(r"[^\w-]", "", os.path.basename(yol)[:-4])[:60] + "-" + sha[:8]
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
    _istek(kimlik, "POST", json.dumps(bilgi).encode(), bitis - time.time())
    with open(kaynak, "rb") as f:
        for no in range(bilgi["parca"]):
            if time.time() > bitis:
                raise TimeoutError("arşiv süre bütçesi doldu")
            _istek(f"{kimlik}/{no}", "PUT", f.read(PARCA), bitis - time.time())
    _istek(kimlik, "POST", json.dumps({**bilgi, "tamam": True}).encode(), bitis - time.time())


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
