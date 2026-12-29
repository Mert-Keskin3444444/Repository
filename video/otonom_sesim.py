"""Klonlanan ses: botta (/sesim) okunan kaydı podun geçici klasörüne indirir; anlatıcı biçimine otonom_audio çevirir.

Alınamazsa video düşmez, hazır anlatıcı okur ve nedeni videonun notlarına yazılır. Kayıt ve otonom_audio'nun ondan temizlediği ses yalnız
bu klasörde durur, kalıcı diske yazılmaz; iş bitse de düşse de silinir. Mert'in yüklediği müzik (/muzigim) de aynı yoldan gelir.

ornek_yap: botta "Klonu Dene"ye basılınca aynı ses, video olmadan kısa bir hikâye okur ve ses bota gider.
"""
from __future__ import annotations

import http.client
import json
import os
import shutil
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request


ORNEK = ["Gece yarısı deniz fenerinin kapısı üç kez çaldı, ama adada benden başka kimse yoktu!",
         "Elimde lambayla merdivenleri indim ve kapıyı yavaşça araladım.",
         "Eşikte küçük, ıslak bir sandık duruyordu, üstünde de benim adım yazıyordu.",
         "Peki onu buraya kim bırakmıştı?"]
ARA_SN = 0.35                                                       # cümleler videoda da ayrı sahnelerde, arada kısa boşlukla duyulur
_denenen: set[tuple] = set()                                        # bota ulaşmayan örnek aynı podda yeniden okunup podu açık tutmasın


def _istek(adres: str, veri: bytes | None = None, tur: str = "") -> urllib.request.Request:
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    return urllib.request.Request(f"{kok}/kuyruk_api/{adres}", data=veri, headers={
        "x-mert-key": os.environ["RUNPOD_API_KEY"].strip(), "User-Agent": "MertEngineSesim/1.0", **({"Content-Type": tur} if tur else {})})


def bottan_al(adres: str, ad: str) -> tuple[str, str]:
    """Botun /kuyruk_api/ altındaki dosyasını kendi geçici klasörüne indirir: (yol, "") ya da ("", neden). Klasörü alan siler."""
    yol = os.path.join(tempfile.mkdtemp(prefix="bottan_"), ad)
    try:
        with urllib.request.urlopen(_istek(adres), timeout=30) as r, open(yol, "wb") as f:
            f.write(r.read())                          # parça parça okunsa yarım kalan indirme hata vermezdi
        return yol, ""
    except (KeyError, OSError, ValueError, http.client.HTTPException) as exc:
        klasoru_sil(yol)
        return "", f"{type(exc).__name__}: {exc}"


def klasoru_sil(yol: str) -> None:
    if yol:
        shutil.rmtree(os.path.dirname(yol), ignore_errors=True)


def _adres(kayit: dict) -> str:
    kimlik = urllib.parse.quote(str(kayit.get("ses") or ""), safe="")
    return f"sesim?ses={kimlik}" if kimlik else "sesim"


def kayit_al(kayit) -> tuple[tuple[str, str] | None, str]:
    """kayit: işteki {"soz": kayıtta söylenen söz, "ses": sesin kimliği}. ((ses dosyası, söz) ya da None, notlara yazılacak uyarı)."""
    soz = str(kayit.get("soz") or "").strip() if isinstance(kayit, dict) else ""
    if not soz:
        return None, ""
    ses, neden = bottan_al(_adres(kayit), "kayit")      # ogg, mp3, m4a ya da wav: ffmpeg içeriğinden tanır
    return ((ses, soz), "") if ses else (None, f"UYARI: klonlanan sesin kaydı bottan alınamadı, hazır anlatıcı okudu ({neden})"[:300])


def muzik_al(job: dict) -> tuple[str, str]:
    """Mert'in yüklediği müzik (botta /muzigim; işteki "muzik_kayit": {"id", "ad"}): (dosya ya da "", notlara yazılacak uyarı)."""
    kayit = job.get("muzik_kayit")
    kimlik = str(kayit.get("id") or "") if isinstance(kayit, dict) else ""
    if not kimlik or job.get("muzik") == "yok":
        return "", ""
    yol, neden = bottan_al(f"muzik?id={urllib.parse.quote(kimlik, safe='')}", "muzik")
    return yol, f"UYARI: yüklediğin müzik bottan alınamadı, hazır müzik çaldı ({neden})"[:300] if neden else ""


def sil(kendi_ses: tuple[str, str] | None) -> None:
    if kendi_ses:
        klasoru_sil(kendi_ses[0])


def bekleyen_ornekler(istekler) -> list[dict]:
    """Botun istediği örneklerden bu podda henüz denenmeyenler."""
    return [k for k in istekler or [] if (k["ses"], k["an"]) not in _denenen]


def ornek_oku(kendi_ses: tuple[str, str], calistir) -> str:
    """Klonlanan sesle ORNEK'i, videodaki anlatımın yolundan okutur; ogg dosyasının yolu. Okunamazsa nedeniyle ValueError."""
    import otonom_audio as oa

    klasor = os.path.dirname(kendi_ses[0])
    oa.kendi_kaydi(kendi_ses, klasor)                               # kullanılamayan kayıtta hazır anlatıcı okurdu: örnek yanıltmasın
    satirlar, notlar = oa.seslendirme_hazirla(ORNEK, "sinematik", "oto", klasor, calistir, kendi=kendi_ses)
    if len(satirlar) != len(ORNEK):
        raise ValueError(notlar[-1] if notlar else "ses modeli okuyamadı")
    yol = os.path.join(klasor, "klon.ogg")
    parcalar = "".join(f"[{i}:a]aresample=48000,apad=pad_dur={ARA_SN}[p{i}];" for i in range(len(satirlar)))
    subprocess.run(["ffmpeg", "-y", "-v", "error", *(x for _, wav, _ in satirlar for x in ("-i", wav)), "-filter_complex",
                    parcalar + "".join(f"[p{i}]" for i in range(len(satirlar))) + f"concat=n={len(satirlar)}:v=0:a=1,loudnorm=I=-16:TP=-1.5[a]",
                    "-map", "[a]", "-ar", "48000", "-ac", "1", "-c:a", "libopus", "-b:a", "48k", yol], check=True, timeout=120)
    return yol


def ornek_yap(istek: dict, calistir) -> None:
    """Örneği okutup bota yollar; olmazsa nedenini yollar. Hata dışarı sızmaz: sıradaki video beklemesin."""
    _denenen.add((istek["ses"], istek["an"]))
    kendi_ses = None
    try:
        kendi_ses, neden = kayit_al(istek)
        if not kendi_ses:
            raise ValueError(neden or "kayıtta okunan söz yazmıyor")
        with open(ornek_oku(kendi_ses, calistir), "rb") as f:
            veri, tur = f.read(), "audio/ogg"
    except Exception as exc:
        print(f"[sesim] klon örneği hazırlanamadı: {type(exc).__name__}: {exc}", flush=True)
        veri, tur = json.dumps({"hata": str(exc)[:200]}).encode(), "application/json"
    finally:
        sil(kendi_ses)
    for bekle in (3, 10, 0):
        try:
            urllib.request.urlopen(_istek(_adres(istek), veri, tur), timeout=60).close()
            return
        except (KeyError, OSError, ValueError, http.client.HTTPException) as exc:
            print(f"[sesim] klon örneği bota ulaşmadı: {type(exc).__name__}: {exc}", flush=True)
            time.sleep(bekle)
