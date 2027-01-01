"""Mert Engine — biten videodan küçük kareler çıkarıp bota yollar (pod tarafı); bot kusurları not eder, sonraki senaryoyu ona göre yazar (inceleme.js).

Arka planda, videonun kendisi yüklendikten sonra çalışır: birkaç saniye sürer, üretimi beklemez ve podun boşta kapanma süresini uzatmaz.
Hiçbir hata dışarı sızmaz, video dosyasına dokunulmaz.
"""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import tempfile
import threading
import urllib.request

import otonom_basta

EN_COK_SAHNE = 6
KAPI_SAHNE = 4                      # iki resim
ANLAR = (.15, .5, .95)              # sahnenin başı, ortası, sonu. Klip en çok sonunda bozulur: 1 Ocak filminde (clbi6f7x) kameraya bakış .84'te başladı, .85'teki karede görünmedi
HUCRE = {True: (360, 640), False: (512, 288)}
KALITE = "7"                        # göze 4 ile aynı, üçte bir küçük (~0,4 MB): botun 10 ms işlemci hakkı okumaya yetsin
NOT = re.compile(r"UYARI|DİKKAT|geçiremediği|yeniden çizildi|silinemedi|^bot kapattı|bot tarifi sadeleştirdi|^klonladığın ses kullanılamadı")


def sure_olc(video: str) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", video], text=True, timeout=30))


def secilen_sahneler(n: int) -> list[int]:
    """Uzun videoda ilki ve sonu da içeren, eşit aralıklı en çok EN_COK_SAHNE sahne (0'dan sayılır)."""
    return list(range(n)) if n <= EN_COK_SAHNE else [round(i * (n - 1) / (EN_COK_SAHNE - 1)) for i in range(EN_COK_SAHNE)]


def tablolar(video: str, sure: float, n: int, dikey: bool, klasor: str, sahneler: list[int] | None = None) -> tuple[list[int], list[str]]:
    """Her satırı bir sahnenin başı, ortası ve sonu olan resimler; resimde en çok iki sahne. Döner: sahneler ve resim yolları.
    Sonu başta gösteren açılışta ilk sahne, başa konan parçadan sonra başlar."""
    kayma = otonom_basta.suresi(video)
    sahneler, (w, h), yollar = sahneler or secilen_sahneler(n), HUCRE[dikey], []
    for k in range(0, len(sahneler), 2):
        ikili = sahneler[k:k + 2]
        girdi = [x for s in ikili for a in ANLAR for x in ("-ss", f"{kayma + (s + a) * (sure - kayma) / n:.3f}", "-i", video)]
        parca = [f"[{j}:v]scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1[k{j}]" for j in range(3 * len(ikili))]
        parca += ["".join(f"[k{3 * r + j}]" for j in range(3)) + f"hstack=3[s{r}]" for r in range(len(ikili))]
        parca.append("[s0][s1]vstack[v]" if len(ikili) == 2 else "[s0]null[v]")
        yol = os.path.join(klasor, f"{k}.jpg")
        subprocess.run(["ffmpeg", "-y", "-v", "error", *girdi, "-filter_complex", ";".join(parca), "-map", "[v]", "-frames:v", "1", "-q:v", KALITE, yol],
                       check=True, timeout=90)
        yollar.append(yol)
    return sahneler, yollar


def _resimler(video: str, sure: float, n: int, dikey: bool, sahneler: list[int] | None = None) -> tuple[list[int], list[str]]:
    """tablolar'ın resimleri base64 olarak."""
    with tempfile.TemporaryDirectory() as klasor:
        sahneler, yollar = tablolar(video, sure, n, dikey, klasor, sahneler)
        resimler = []
        for yol in yollar:
            with open(yol, "rb") as f:
                resimler.append(base64.b64encode(f.read()).decode())
    return sahneler, resimler


def hazirla(job: dict, metin: dict, video: str, dikey: bool, video_id: str, notlar: list[str]) -> dict:
    sozler, sure = metin.get("seslendirme") or [], sure_olc(video)
    sozler = [x.strip() for x in (sozler.split("|||") if isinstance(sozler, str) else sozler)]
    n = len(str(metin.get("prompt") or "").split("|||"))
    n = n if n > 1 else max(1, round((sure - otonom_basta.suresi(video)) / 5))
    sahneler, resimler = _resimler(video, sure, n, dikey)
    return {"is": str(job["id"]), "videoId": video_id, "baslik": metin["baslik"], "toplam": n, "resimler": resimler,
            "sahneler": [{"no": s + 1, "soz": sozler[s][:200] if s < len(sozler) else ""} for s in sahneler],
            "notlar": [x[:300] for x in notlar if NOT.search(x)][:12], "dersler": job.get("dersler") or []}


def _yolla(govde: dict) -> None:
    """Bot kareleri okurken bekletir. Yanıt gelmezse yeniden yollanmaz: aynı video iki kez okunur."""
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    istek = urllib.request.Request(f"{kok}/kuyruk_api/done", data=json.dumps(govde).encode(), method="POST", headers={
        "x-mert-key": os.environ["RUNPOD_API_KEY"].strip(), "User-Agent": "MertEngineInceleme/1.0", "Content-Type": "application/json"})
    urllib.request.urlopen(istek, timeout=90).close()


def gonder(job: dict, metin: dict, video: str, dikey: bool, video_id: str, notlar: list[str]) -> threading.Thread | None:
    """Yalnız yüklemesi tekrarlanan video ilk üretiminde incelenmiştir; filmin bölümleri de öyle."""
    if job.get("hazir_video") or job.get("bolumler"):
        return None

    return _arkada("inceleme", lambda: {"inceleme": hazirla(job, metin, video, dikey, video_id, notlar)})


def kusuru_gonder(metin: dict, video: str, dikey: bool, video_id: str, kusurlar: list[dict]) -> threading.Thread | None:
    """Kalite Kapısı'nda duran videonun kusurlu sahneleri: Mert videoyu açmadan karelerini görür (kalite_kapisi.js)."""
    sahneler = sorted({s for k in kusurlar for s in k["sahne"]})[:KAPI_SAHNE]
    if not sahneler:
        return None

    def govde() -> dict:
        _, resimler = _resimler(video, sure_olc(video), len(str(metin["prompt"]).split("|||")), dikey, [s - 1 for s in sahneler])
        return {"kusur_kare": {"videoId": video_id, "baslik": metin["baslik"], "sahneler": sahneler, "resimler": resimler}}
    return _arkada("kusur", govde)


def kahramani_gonder(job: dict, resim: bytes) -> threading.Thread | None:
    """Videonun kahramanını bota yollar, Mert isterse saklayıp yeni filmde oynatır (foto.js). Fotoğraftan gelen zaten kayıtlıdır; konuşmalı videoda
    ana görselde iki kişi vardır, hangisinin saklanacağı belli değildir."""
    if not resim or not job.get("karakter") or job.get("foto") or job.get("konusanlar"):
        return None
    return _arkada("kahraman", lambda: {"kahraman": {"is": str(job["id"]), "jpg": base64.b64encode(resim).decode()}})


def _arkada(ad: str, govde) -> threading.Thread:
    def calis() -> None:
        try:
            _yolla(govde())
        except Exception as exc:
            print(f"[{ad}] gönderilemedi: {type(exc).__name__}: {exc}", flush=True)
    t = threading.Thread(target=calis, daemon=True, name=ad)
    t.start()
    return t
