"""Mert Engine — biten videonun paylaşım kopyasını bota bırakır (pod tarafı); TikTok, Instagram ve ek kanallara bot yükler (paylas.js).

Kopya arka planda gider: üretimi beklemez, podun boşta kapanma süresini uzatmaz. Sıra ağ diskindedir (<kuyruk>/paylasim/<iş>.json);
pod yarıda kapanırsa sonraki açılışta sürer. Hiçbir hata dışarı sızmaz, video dosyasına dokunulmaz.
"""
from __future__ import annotations

import base64
import glob
import hashlib
import json
import os
import re
import subprocess
import tempfile
import threading
import time
import urllib.request

import otonom_kalite

SIRA = os.environ.get("MERT_PAYLASIM_SIRASI", "/workspace/queue/paylasim")
PARCA = 20 * 1024 * 1024
EN_BUYUK = 180 * 1024 * 1024        # Instagram 300 MB'a kadar alır; botun geçici alanı daha küçük
EN_BUYUK_SURUM = 80 * 1024 * 1024   # öteki dildeki sürüm, Türkçesiyle aynı alana sığsın
SURUMLER_TOPLAMI = 120 * 1024 * 1024        # birden çok dilde çıkan videonun sürümleri birlikte en çok bu kadar
EN_UZUN_KENAR = 1920                # Instagram daha genişini reddeder
EN_COK_BIT = 20_000_000             # Instagram sınırı 25 Mbps
EN_COK_DENEME = 5
_kilit = threading.Lock()


def _istek(yol: str, metod: str, veri: bytes) -> None:
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    istek = urllib.request.Request(f"{kok}/paylas/{yol}", data=veri, method=metod, headers={
        "x-mert-key": os.environ["RUNPOD_API_KEY"].strip(), "User-Agent": "MertEnginePaylasim/1.0", "Content-Type": "application/octet-stream"})
    urllib.request.urlopen(istek, timeout=120).close()


def _olc(video: str) -> dict:
    v = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height:format=duration", "-of", "json", video], text=True, timeout=30))
    goruntu = next(s for s in v["streams"] if s["codec_type"] == "video")
    return {"en": int(goruntu["width"]), "boy": int(goruntu["height"]), "sure": round(float(v["format"]["duration"]), 2), "kodek": goruntu["codec_name"]}


def kopya_komutu(video: str, cikti: str, olcu: dict, boyut: int, en_buyuk: int = EN_BUYUK) -> list[str]:
    """Platformların kabul ettiği biçim: H.264, en çok 1920 piksel, ses 128 kbps, başlık bilgisi dosyanın başında. Görüntü uygunsa yeniden
    kodlanmaz, aynen taşınır."""
    uygun = (olcu["kodek"] == "h264" and max(olcu["en"], olcu["boy"]) <= EN_UZUN_KENAR and boyut <= en_buyuk
             and boyut * 8 / max(olcu["sure"], 1) <= EN_COK_BIT * 1.2)
    bit = int(min(EN_COK_BIT, en_buyuk * 7.5 / max(olcu["sure"], 1)))
    goruntu = ["-c:v", "copy"] if uygun else [
        "-vf", f"scale={EN_UZUN_KENAR}:{EN_UZUN_KENAR}:force_original_aspect_ratio=decrease:force_divisible_by=2:flags=lanczos",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-maxrate", str(bit), "-bufsize", str(bit * 2), "-pix_fmt", "yuv420p"]
    return ["ffmpeg", "-y", "-v", "error", "-i", video, "-map", "0:v:0", "-map", "0:a:0?", *goruntu, "-c:a", "aac", "-b:a", "128k", "-ar", "48000",
            "-movflags", "+faststart", cikti]


def siraya_koy(job: dict, metin: dict, video: str, dikey: bool, youtube_id: str = "", dil: str = "", kac_dil: int = 1) -> None:
    """Yalnız yüklemesi tekrarlanan iş, ilk işin kimliğiyle gider: bot aynı videoyu iki kez paylaşmaz. dil: "en", "es" ya da "de" ise o
    dildeki sürüm (otonom_dil.py), kac_dil: videonun çıktığı öteki dillerin sayısı. youtube_id yine Türkçesininki: o herkese açılınca bu da çıkar.
    bekle: YouTube'daki videoyu Mert ya da onun verdiği saat açacak, öteki hesaplara da o zamana kadar gitmez."""
    try:
        duzeltme = job.get("yeniden") or {}
        asil = re.sub(r"[^\w-]", "", str(job.get("asil_id") or job["id"]))[:57]
        kimlik = f"{asil}-{dil}" if dil else asil
        kayit = {"video": os.path.abspath(video), "deneme": 0, "ts": time.time(), **({"en_buyuk": min(EN_BUYUK_SURUM, SURUMLER_TOPLAMI // kac_dil)} if dil else {}), "bilgi": {
            "is": kimlik, "dikey": bool(dikey), "gercekci": bool(metin.get("gercekci", True)), "youtube": youtube_id, **({"dil": dil, "asil": asil} if dil else {}),
            **({"kapi": True} if otonom_kalite.tutulur(video) else {}),         # kusurlu video öteki hesaplarda da Mert'i bekler
            **({"bekle": True} if youtube_id and (job.get("yayin_ani") or (duzeltme and not duzeltme.get("diller"))) else {}),
            **{k: metin[k] for k in ("baslik", "aciklama", "etiketler", "ilk_yorum")}}}
        os.makedirs(SIRA, exist_ok=True)
        yol = os.path.join(SIRA, f"{kimlik}.json")
        with open(yol + ".tmp", "w", encoding="utf-8") as f:
            json.dump(kayit, f, ensure_ascii=False)
        os.replace(yol + ".tmp", yol)
    except Exception as exc:
        print(f"[paylasim] sıraya konamadı: {type(exc).__name__}: {exc}", flush=True)


def _kapak(video: str) -> dict:
    """Tasarımlı kapak ve seçildiği an. TikTok kapak resmi almaz, videodan bir an ister. kapak_anlar: Mert'in bottan seçebildiği kapakların
    hepsinin anı; başkasını seçerse bot onunkini kullanır (sosyal_kopya.js)."""
    kapak, anlar = {}, []
    try:
        with open(f"{video}.kapak.jpg", "rb") as f:
            kapak["kapak"] = base64.b64encode(f.read()).decode()
        for ek in ("kapak", "kapak2", "kapak3"):
            with open(f"{video}.{ek}.jpg.an", encoding="utf-8") as f:
                anlar.append(float(f.read()))
    except (OSError, ValueError):
        pass
    return {**kapak, **({"kapak_an": anlar[0]} if anlar else {}), **({"kapak_anlar": anlar} if len(anlar) > 1 else {})}


def gonder(kayit: dict) -> None:
    video, bilgi = kayit["video"], kayit["bilgi"]
    olcu = _olc(video)
    with tempfile.TemporaryDirectory() as d:
        kaynak = os.path.join(d, "paylas.mp4")
        subprocess.run(kopya_komutu(video, kaynak, olcu, os.path.getsize(video), kayit.get("en_buyuk") or EN_BUYUK), check=True, timeout=300, capture_output=True)
        olcu, boyut = _olc(kaynak), os.path.getsize(kaynak)
        with open(kaynak, "rb") as f:
            sha = hashlib.sha256(f.read()).hexdigest()
        bilgi = {**bilgi, **_kapak(video), "boyut": boyut, "parca": -(-boyut // PARCA), "parca_boyu": PARCA, "sha256": sha,
                 **{k: olcu[k] for k in ("en", "boy", "sure")}}
        _istek(bilgi["is"], "POST", json.dumps({"boyut": boyut, "parca": bilgi["parca"], **{k: bilgi[k] for k in ("asil",) if k in bilgi}}).encode())
        with open(kaynak, "rb") as f:
            for no in range(bilgi["parca"]):
                _istek(f"{bilgi['is']}/{no}", "PUT", f.read(PARCA))
        _istek(bilgi["is"], "POST", json.dumps({**bilgi, "tamam": True}).encode())


def bekleyenleri_gonder() -> int:
    """Sıradaki kopyaları yollar, gönderilen sayısını döndürür. Aynı anda tek iş parçacığı çalışır."""
    if not _kilit.acquire(blocking=False):
        return 0
    sayi = 0
    try:
        bakilan: set[str] = set()
        while kalan := sorted(set(glob.glob(os.path.join(SIRA, "*.json"))) - bakilan, key=os.path.getmtime):     # yükleme sürerken gelen de gider
            yol = kalan[0]
            bakilan.add(yol)
            try:
                with open(yol, encoding="utf-8") as f:
                    kayit = json.load(f)
                if not os.path.isfile(kayit["video"]) or kayit["deneme"] >= EN_COK_DENEME:
                    os.remove(yol)
                    continue
                kayit["deneme"] += 1        # önce yazılır: podu düşüren video her açılışta yeniden denenmesin
                with open(yol + ".tmp", "w", encoding="utf-8") as f:
                    json.dump(kayit, f, ensure_ascii=False)
                os.replace(yol + ".tmp", yol)
                gonder(kayit)
                os.remove(yol)
                sayi += 1
                print(f"[paylasim] {os.path.basename(kayit['video'])} paylaşım için bota bırakıldı", flush=True)
            except Exception as exc:
                print(f"[paylasim] {os.path.basename(yol)} gönderilemedi, sonra yeniden denenecek: {type(exc).__name__}: {exc}", flush=True)
    finally:
        _kilit.release()
    return sayi


def arkada_gonder() -> threading.Thread:
    is_ = threading.Thread(target=bekleyenleri_gonder, daemon=True)
    is_.start()
    return is_
