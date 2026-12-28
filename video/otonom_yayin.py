"""Mert Engine — Otonom işin metinleri (başlık/açıklama/yorum/sahneler) ve YouTube yayını.

Yeni kuyruk işleri metinleri yapısal alanlarda taşır. Eski işlerdeki düz metin paketi
(`prompt` alanı) de okunur ki kuyrukta bekleyen işler kaybolmasın. Yalnız stdlib kullanır.
"""
from __future__ import annotations

import http.client
import json
import os
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

PARCA_SN = 5
YUKLEME_PARCA = 64 * 1024 * 1024  # 256 KB'ın katı olmalı; büyük parça = daha az bekleme, kopan yükleme yine kaldığı bayttan sürer
SAHNE_AYRACI = " ||| "
_YORUM_YEDEK = "Sizce bu hikâye nasıl devam etmeli? Yorumlara yazın, en iyi fikri bir sonraki videoda kullanalım."


# Çizim görünümlü tarzlar (3D animasyon, anime, minyatür). YouTube yapay zekâ beyanını gerçekçi görünen videoda ister.
CIZIM = re.compile(r"animat|anime|miniature|cartoon|claymation|pixar", re.I)


def parca_sayisi(sure: int) -> int:
    return max(1, min(6, (sure + PARCA_SN - 1) // PARCA_SN))


def _temiz(metin: object) -> str:
    return " ".join(re.sub(r"[*_`<>]", "", str(metin or "")).split()).strip(" \"'“”")


def _kisalt(metin: str, sinir: int) -> str:
    """Kelimeyi bölmeden kısaltır."""
    if len(metin) <= sinir:
        return metin
    return metin[: sinir + 1].rsplit(" ", 1)[0].rstrip(" ,;:-")


def _dagit(ogeler: list[str], adet: int) -> list[str]:
    """Sahneleri sırayı bozmadan parçalara yayar (2 sahne, 3 parça -> A, A, B)."""
    return [ogeler[i * len(ogeler) // adet] for i in range(adet)]


def _eski_paket(metin: str) -> dict:
    """Eski serbest biçimli Groq paketini okur; markdown ve iki noktasız başlık satırlarını da tanır."""
    duz = re.sub(r"[*_`]", "", metin)
    baslik = re.search(r"^\W*(?:1\)\s*)?(?:BAŞLIK|BASLIK|TITLE)\b[^:\n]*(?::|\n)\s*(.+)", duz, re.I | re.M)
    aciklama = re.search(
        r"^\W*(?:2\)\s*)?(?:AÇIKLAMA|ACIKLAMA|DESCRIPTION)\b[^:\n]*(?::|\n)\s*(.+?)(?=\n\W*(?:3\)|TOPLAM|SAHNE)|\Z)",
        duz, re.I | re.M | re.S,
    )
    ham = aciklama.group(1) if aciklama else ""
    return {
        "baslik": re.sub(r"\s*#\S+", "", _temiz(baslik.group(1))) if baslik else "",
        "aciklama": re.sub(r"[ \t]*#\w+", "", ham).strip(" \"'\n"),
        "etiketler": re.findall(r"#(\w+)", ham),
        "promptlar": [p for p in map(_temiz, re.findall(r"(?:İngilizce|Ingilizce|English)[^:\n]*:\s*(.+)", duz, re.I)) if len(p) > 30],
        "sesler": [s for s in map(_temiz, re.findall(r"Seslendirme[^:\n]*:\s*(.+)", duz, re.I)) if len(s) > 10],
    }


def is_metinleri(job: dict) -> dict:
    """Kuyruk işinden render, seslendirme ve YouTube metinlerini çıkarır."""
    konu = re.sub(r"^\[[^\]]*\]\s*", "", str(job.get("konu") or "")).strip() or "Mert Engine"
    eski = _eski_paket(str(job.get("prompt") or "")) if not job.get("baslik") else {}
    adet = parca_sayisi(int(job.get("sure") or 15))

    promptlar = [p for p in map(_temiz, job.get("sahne_promptlari") or []) if p] or eski.get("promptlar")
    promptlar = promptlar or [_kisalt(_temiz(job.get("prompt") or konu), 1500)]
    baslik = _kisalt(_temiz(job.get("baslik") or eski.get("baslik")) or _temiz(konu), 95)
    sesler = [_temiz(s) for s in job.get("seslendirmeler") or []] or eski.get("sesler") or [baslik]
    return {
        "baslik": baslik,
        "aciklama": str(job.get("aciklama") or eski.get("aciklama") or "").replace("<", "").replace(">", "").strip(),
        "etiketler": [re.sub(r"\W", "", str(e)) for e in job.get("etiketler") or eski.get("etiketler") or []],
        "ilk_yorum": _temiz(job.get("ilk_yorum")) or _YORUM_YEDEK,
        "kapak": _temiz(job.get("kapak")) or baslik,
        "gercekci": not CIZIM.search(re.split(r"(?<=[.!?])\s+", promptlar[0])[-1]),      # görsel stil son cümledir
        # Mert karşılığında para ya da ürün aldıysa YouTube bunun bildirilmesini ister (bot: tanitim.js)
        "ucretli": bool(((job.get("foto") or {}).get("tanitim") or {}).get("reklam")),
        "prompt": SAHNE_AYRACI.join(_dagit(promptlar, adet)),
        "seslendirme": SAHNE_AYRACI.join(sesler),
    }


def _etiket_sigdir(etiketler: list[str], sinir: int = 480) -> list[str]:
    """YouTube etiketlerin toplamı 500 harfi geçince videoyu hiç kabul etmez; sığmayan etiket atlanır."""
    out, toplam = [], 0
    for e in etiketler:
        if toplam + len(e) + 1 <= sinir:
            out.append(e)
            toplam += len(e) + 1
    return out


def youtube_snippet(metin: dict, dikey: bool) -> dict:
    etiketler = list(dict.fromkeys(
        (["shorts"] if dikey else []) + [e for e in metin["etiketler"] if e and e.lower() != "shorts"] + ["yapayzeka", "SessizKazanç"]
    ))
    # Bot, gizli videoyu yayına alırken beyanı bu cümleden tanır (cloudflare_worker.js ytGizlilik).
    son = f"\n\nBu {'video' if metin.get('gercekci', True) else 'animasyon'} yapay zekâ ile üretildi.\n\n" + " ".join(f"#{e}" for e in _etiket_sigdir(etiketler[:15]))
    # YouTube sınırı karakter değil 5000 bayt; uzun açıklama kısalır, yapay zekâ notu ve etiketler kalır.
    aciklama = (metin["aciklama"] or metin["baslik"]).encode()[:4900 - len(son.encode())].decode(errors="ignore").rstrip() + son
    return {
        "title": metin["baslik"][:100],
        "description": aciklama,
        "tags": _etiket_sigdir(etiketler[:12]),
        "categoryId": "24",
        "defaultLanguage": "tr",
        "defaultAudioLanguage": "tr",
    }


def _istek(url: str, token: str, data: bytes | None = None, method: str = "GET", tur: str = "application/json",
           ek: dict | None = None, timeout: int = 30):
    basliklar = {"Authorization": f"Bearer {token}", "Content-Type": tur, **(ek or {})}
    return urllib.request.urlopen(urllib.request.Request(url, data=data, headers=basliklar, method=method), timeout=timeout)


def _hata_metni(exc: Exception) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        try:
            govde = json.loads(exc.read().decode())
            hata = govde["error"]
            if hata == "invalid_grant":
                return "YouTube oturumu geçersiz (süresi dolmuş ya da izni kaldırılmış): YOUTUBE_REFRESH_TOKEN yenilenmeli"
            # Oturum sunucusu düz metin yollar: {"error": "invalid_client", "error_description": "..."}
            return f"HTTP {exc.code}: {hata['message'] if isinstance(hata, dict) else govde.get('error_description') or hata}"
        except Exception:
            return f"HTTP {exc.code}"
    return f"{type(exc).__name__}: {exc}"


def _yeniden_dene(is_, bekle=time.sleep):
    """Geçici ağ/sunucu hatasında 3 kez dener; kalıcı hata (4xx) hemen yükselir."""
    for i in range(3):
        try:
            return is_()
        except OSError as exc:          # HTTPError ve URLError da OSError'dur
            kod = getattr(exc, "code", None)
            if i == 2 or (kod is not None and kod < 500 and kod != 429):
                raise
            bekle(3 * (i + 1))


def access_token_al() -> str:
    alanlar = {k: os.environ.get(f"YOUTUBE_{k.upper()}", "").strip() for k in ("client_id", "client_secret", "refresh_token")}
    if not all(alanlar.values()):
        raise RuntimeError("YouTube OAuth env eksik")
    data = urllib.parse.urlencode({**alanlar, "grant_type": "refresh_token"}).encode()
    istek = urllib.request.Request("https://oauth2.googleapis.com/token", data=data, method="POST")
    with _yeniden_dene(lambda: urllib.request.urlopen(istek, timeout=20)) as r:
        return json.loads(r.read().decode())["access_token"]


def _parcali_yukle(yol: str, token: str, meta: dict, bekle=time.sleep) -> str:
    """Devam ettirilebilir (resumable) yükleme: kopan bağlantı videoyu baştan yüklemez, ikinci kopya açmaz."""
    boyut = os.path.getsize(yol)
    with _yeniden_dene(lambda: _istek(          # oturum açmak video oluşturmaz, yinelemek güvenli
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=" + ",".join(meta),
        token, json.dumps(meta).encode(), "POST", "application/json; charset=UTF-8",
        {"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(boyut)},
    ), bekle) as r:
        oturum = r.headers["Location"]
    konum, hata, sorgula = 0, 0, False
    with open(yol, "rb") as f:
        while True:
            if sorgula or konum >= boyut:  # sunucuda gerçekte kaç bayt var? Hepsi vardıysa ama video daha kaydedilmediyse yine sorulur
                veri, aralik = b"", f"bytes */{boyut}"
            else:
                f.seek(konum)
                veri = f.read(YUKLEME_PARCA)
                aralik = f"bytes {konum}-{konum + len(veri) - 1}/{boyut}"
            try:
                with _istek(oturum, token, veri, "PUT", "video/mp4", {"Content-Range": aralik}, 300) as r:
                    return json.loads(r.read().decode())["id"]
            except urllib.error.HTTPError as exc:
                if exc.code == 308:
                    alinan = exc.headers.get("Range")
                    yeni = int(alinan.rsplit("-", 1)[1]) + 1 if alinan else 0
                    ilerledi, sorguydu = yeni > konum, sorgula
                    konum, sorgula = yeni, False
                    if ilerledi or sorguydu:
                        hata = 0 if ilerledi else hata
                        continue
                elif exc.code < 500 and exc.code != 429:
                    raise
                son = exc
            except (OSError, http.client.HTTPException, json.JSONDecodeError) as exc:
                son = exc           # yanıt yarıda kesildiyse video alınmış olabilir: sorgu aynı videoyu döndürür, ikinci kopya açılmaz
            hata += 1
            if hata > 5:
                raise son
            bekle(2 ** hata)
            sorgula = True


def ilk_yorum_at(video_id: str, token: str, metin: str) -> str:
    """Boş dize = başarılı, aksi halde hata metni."""
    govde = {"snippet": {"videoId": video_id, "topLevelComment": {"snippet": {"textOriginal": metin[:500]}}}}
    try:
        with _istek("https://www.googleapis.com/youtube/v3/commentThreads?part=snippet", token, json.dumps(govde).encode(), "POST"):
            return ""
    except Exception as exc:
        return _hata_metni(exc)


def altyazi_ekle(video_id: str, token: str, srt: bytes, bekle=time.sleep) -> str:
    """Türkçe altyazıyı videoya ayrı parça olarak ekler. Boş dize = başarılı, aksi halde hata metni. Pod birazdan kapanır, bir daha deneyen
    olmaz ve botun altyazı çevirisi buna bakar: geçici hatada yinelenir. YouTube aynı dildekini ikinci kez almaz (409), kopya oluşmaz."""
    meta = json.dumps({"snippet": {"videoId": video_id, "language": "tr", "name": "", "isDraft": False}}).encode()
    sinir = b"mert-altyazi-parcasi"
    govde = (b"--" + sinir + b"\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n" + meta
             + b"\r\n--" + sinir + b"\r\nContent-Type: application/octet-stream\r\n\r\n" + srt + b"\r\n--" + sinir + b"--\r\n")
    try:
        _yeniden_dene(lambda: _istek("https://www.googleapis.com/upload/youtube/v3/captions?uploadType=multipart&part=snippet", token, govde, "POST",
                                     f"multipart/related; boundary={sinir.decode()}").close(), bekle)
        return ""
    except Exception as exc:
        return "" if getattr(exc, "code", None) == 409 else _hata_metni(exc)


def _boyut(yol: str) -> tuple[int, int]:
    cikti = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", yol],
        text=True, timeout=15,
    )
    g, y = cikti.strip().splitlines()[0].split("x")[:2]
    return int(g), int(y)


def _satirlar(metin: str, genislik: int, en_fazla: int = 4) -> list[str]:
    satirlar: list[str] = []
    for kelime in metin.split():
        if satirlar and len(satirlar[-1]) + 1 + len(kelime) <= genislik:
            satirlar[-1] += " " + kelime
        else:
            satirlar.append(kelime)
    return satirlar[:en_fazla]


KAPAK_KENAR = 1280           # YouTube kapakta 2 MB'ı aşan dosyayı reddeder; 4K kare aşıyordu


def kapak_uret(video: str, baslik: str, cikti: str) -> bool:
    """Bitmiş videodan kapak üretir; tasarımlı kapak olmazsa başlığı düz yazar, o da olmazsa yazısız kare alır."""
    try:
        import otonom_kapak
        if otonom_kapak.uret(video, baslik, cikti):
            return True
    except (ImportError, OSError, ValueError, subprocess.SubprocessError):
        pass
    olcek = f"scale={KAPAK_KENAR}:{KAPAK_KENAR}:force_original_aspect_ratio=decrease:force_divisible_by=2"
    temel = ["ffmpeg", "-y", "-ss", "1.5", "-i", video]
    son = ["-frames:v", "1", "-q:v", "3", cikti]
    with tempfile.TemporaryDirectory() as gecici:
        denemeler = [["-vf", olcek]]
        try:
            g, y = _boyut(video)
            g, y = g * KAPAK_KENAR // max(g, y), y * KAPAK_KENAR // max(g, y)
            punto = max(18, min(g, y) // 14)
            filtreler = []
            satirlar = _satirlar(baslik, max(8, int(g * 0.86 / (punto * 0.62))))
            for i, satir in enumerate(satirlar):
                dosya = os.path.join(gecici, f"{i}.txt")
                with open(dosya, "w", encoding="utf-8") as f:
                    f.write(satir)
                ust = y - int(y * 0.12) - int((len(satirlar) - i) * punto * 1.55)
                filtreler.append(
                    f"drawtext=textfile={dosya}:expansion=none:fontcolor=white:fontsize={punto}:box=1:boxcolor=black@0.65:"
                    f"boxborderw={punto // 5}:x=(w-text_w)/2:y={ust}"
                )
            denemeler.insert(0, ["-vf", ",".join([olcek, *filtreler])])
        except Exception:
            pass
        for vf in denemeler:
            if subprocess.run([*temel, *vf, *son], capture_output=True, timeout=60).returncode == 0 and os.path.isfile(cikti):
                return True
    return False


def youtube_yayinla(video: str, metin: dict, dikey: bool, otomatik: bool, yuklendi=lambda video_id, url: None) -> dict:
    """Videoyu yükler. otomatik=False ise GİZLİ yükler; herkese açma ve ilk yorum Telegram onayıyla yapılır.
    yuklendi: video YouTube'a ulaşır ulaşmaz, kapak ve yorumdan önce çağrılır.

    Döner: {"ok", "video_id", "url", "hata", "uyarilar"}
    """
    sonuc = {"ok": False, "video_id": "", "url": "", "hata": "", "uyarilar": []}
    gizlilik = (os.environ.get("MERT_YT_PRIVACY", "public").strip() or "public") if otomatik else "private"
    try:
        token = access_token_al()
        vid = _parcali_yukle(video, token, {
            "snippet": youtube_snippet(metin, dikey),
            "status": {"privacyStatus": gizlilik, "selfDeclaredMadeForKids": False, "containsSyntheticMedia": metin.get("gercekci", True)},
            **({"paidProductPlacementDetails": {"hasPaidProductPlacement": True}} if metin.get("ucretli") else {}),
        })
    except Exception as exc:
        sonuc["hata"] = _hata_metni(exc)
        return sonuc
    # youtu.be adresi Short'u da yatay video kutusunda gösterir
    sonuc.update(ok=True, video_id=vid, url=f"https://www.youtube.com/shorts/{vid}" if dikey else f"https://youtu.be/{vid}")
    yuklendi(vid, sonuc["url"])

    kapak = f"{video}.kapak.jpg"        # üretimde yazısız kareden yapıldıysa hazırdır; daemon bunu Telegram'a da yollar
    try:
        if os.path.isfile(kapak) or kapak_uret(video, metin["kapak"], kapak):
            with open(kapak, "rb") as f:
                resim = f.read()
            _yeniden_dene(lambda: _istek(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}", token, resim, "POST", "image/jpeg").close())
        else:
            sonuc["uyarilar"].append("kapak üretilemedi")
    except Exception as exc:
        # YouTube, Short'un kapağını video işlenmeden kabul etmeyebilir: bot işlenince yeniden takar, takamazsa nedenini kendisi yazar
        if dikey and os.path.isfile(kapak):
            print(f"[yayin] Short kapağı şimdi takılamadı, bot yeniden deneyecek: {_hata_metni(exc)}", flush=True)
        else:
            sonuc["uyarilar"].append(f"kapak yüklenemedi ({_hata_metni(exc)})")
    if gizlilik == "public":
        hata = ilk_yorum_at(vid, token, metin["ilk_yorum"])
        if hata:
            sonuc["uyarilar"].append(f"ilk yorum atılamadı ({hata})")
    if os.path.isfile(f"{video}.srt"):
        with open(f"{video}.srt", "rb") as f:
            hata = altyazi_ekle(vid, token, f.read())
        if hata:
            sonuc["uyarilar"].append(f"altyazı düğmesi için Türkçe altyazı eklenemedi ({hata})")
    return sonuc
