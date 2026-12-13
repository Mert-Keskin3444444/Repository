#!/usr/bin/env python3
"""Lisansı belgelenmiş ses efektlerini toplar ve kütüphane kataloğunu yazar.

LİSANS KURALI (pazarlık yok): yalnızca lisansı kaynağın kendi üst verisinde AÇIKÇA
CC0 / kamu malı olarak yazan dosyalar indirilir. Lisansı belirsiz, eksik ya da
başka bir CC türü olan dosya indirilmez — süzgeç kaynak tarafında değil, burada da
ikinci kez uygulanır. BBC Sound Effects (RemArc) arşivi ticari kullanıma kapalı
olduğu için kaynak listesinde hiç yoktur.

Her klip için kataloğa kaynak URL + kaynak id + lisans yazılır (denetim izi).
Kaynak kaydı olmayan klibi çalışma anı yükleyicisi zaten reddeder.

Kaynaklar:
  freesound  — Freesound APIv2, `filter=license:"Creative Commons 0"`.
               API anahtarı gerekir (FREESOUND_TOKEN). Freesound'un API şartları
               API'nin ticari kullanımını kısıtladığı için toplama TEK SEFERLİK ve
               ÇEVRİMDIŞI yapılır: üründe canlı API çağrısı yoktur. Hız sınırı
               60 istek/dk, 2000 istek/gün — betik kendini buna göre yavaşlatır.
  opengameart — OpenGameArt, yalnız CC0 süzgeci (anahtar gerekmez).
  commons     — Wikimedia Commons, yalnız CC0 / kamu malı ses dosyaları.

Kullanım:
  python tools/ses_kutuphanesi/topla.py --cikti /workspace/sfx_kutuphane \
      --kaynak freesound --toplam 5100
  python tools/ses_kutuphanesi/topla.py --cikti /tmp/kut --kaynak opengameart --kuru

İndirilen dosyalar güvenilmez veridir: her biri kendi dizinine iner, ffprobe ile
doğrulanır, ffmpeg ile 48 kHz FLAC'a yeniden kodlanır (ham dosya saklanmaz).
Betik indirilen dosyalardan hiçbir kod çalıştırmaz.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from taksonomi import olcekle  # noqa: E402

KABUL_LISANS = {
    "creative commons 0": "CC0-1.0",
    "http://creativecommons.org/publicdomain/zero/1.0/": "CC0-1.0",
    "https://creativecommons.org/publicdomain/zero/1.0/": "CC0-1.0",
    "cc0": "CC0-1.0",
    "cc0-1.0": "CC0-1.0",
    "cc0 1.0": "CC0-1.0",
    "public domain": "CC0-1.0",
    "publicdomain": "CC0-1.0",
}
KULLANICI_ADI = "reymantis-sfx-toplayici/1.0"   # kişisel bilgi taşımaz
EN_UZUN_SANIYE = 120.0
EN_KISA_SANIYE = 0.2


def _lisans_kodu(ham):
    """Kaynağın yazdığı lisans metnini kanonik koda çevirir; tanımadıysa None."""
    if not ham:
        return None
    s = str(ham).strip().lower().rstrip("/") + ("/" if str(ham).strip().endswith("/") else "")
    return KABUL_LISANS.get(str(ham).strip().lower()) or KABUL_LISANS.get(s)


def _istek(url, basliklar=None, bayt=False, deneme=4):
    """429/5xx'te üstel bekleyerek yeniden dener (kaynağa kibar davranmak zorunlu)."""
    son = None
    for i in range(deneme):
        istek = urllib.request.Request(
            url, headers={"User-Agent": KULLANICI_ADI, **(basliklar or {})})
        try:
            with urllib.request.urlopen(istek, timeout=60) as y:
                ham = y.read()
            return ham if bayt else json.loads(ham.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            son = exc
            if exc.code not in (429, 500, 502, 503, 504):
                raise
            bekle = float(exc.headers.get("Retry-After") or 0) or (2.0 ** i) * 5.0
            print(f"  . {exc.code}, {bekle:.0f} sn beklenip tekrar denenecek")
            time.sleep(min(bekle, 60.0))
        except urllib.error.URLError as exc:
            son = exc
            time.sleep((2.0 ** i) * 2.0)
    raise son


class HizFreni:
    """Kaynağın hız sınırına uyar: dakikada `dk` ve günde `gun` istekten fazlası yok."""

    def __init__(self, dk=55, gun=1900):
        self.dk, self.gun = dk, gun
        self.damgalar, self.toplam = [], 0

    def bekle(self):
        if self.toplam >= self.gun:
            raise SystemExit(f"günlük istek sınırına ulaşıldı ({self.gun}); yarın devam edin "
                             "(katalog ve inen dosyalar korunur)")
        simdi = time.time()
        self.damgalar = [t for t in self.damgalar if simdi - t < 60.0]
        if len(self.damgalar) >= self.dk:
            time.sleep(max(0.0, 60.0 - (simdi - self.damgalar[0])) + 0.5)
            self.damgalar = [t for t in self.damgalar if time.time() - t < 60.0]
        self.damgalar.append(time.time())
        self.toplam += 1


# ───────────────────────────── kaynaklar ────────────────────────────────────

def freesound_ara(terim, adet, fren, token):
    """CC0 süzgeçli arama. Dönen her kayıt {ad, url, id, lisans, indir, sure, etiketler}."""
    alanlar = "id,name,license,duration,tags,previews,url,channels,samplerate"
    q = urllib.parse.urlencode({
        "query": terim, "page_size": min(150, max(15, adet * 3)), "fields": alanlar,
        "filter": f'license:"Creative Commons 0" duration:[{EN_KISA_SANIYE} TO {EN_UZUN_SANIYE}]',
        "sort": "rating_desc", "token": token})
    fren.bekle()
    try:
        veri = _istek(f"https://freesound.org/apiv2/search/text/?{q}")
    except Exception as exc:
        print(f"  ! freesound arama hatası ({terim}): {str(exc)[:160]}")
        return []
    cikti = []
    for s in veri.get("results", []):
        kod = _lisans_kodu(s.get("license"))
        if kod is None:                     # süzgece rağmen CC0 olmayan kayıt: atla
            print(f"  - atlandı (lisans '{s.get('license')}'): {s.get('name')}")
            continue
        onizleme = (s.get("previews") or {}).get("preview-hq-ogg") or \
                   (s.get("previews") or {}).get("preview-hq-mp3")
        if not onizleme:
            continue
        cikti.append({"ad": s.get("name", ""), "url": s.get("url", ""),
                      "id": f"freesound:{s.get('id')}", "lisans": kod, "indir": onizleme,
                      "sure": float(s.get("duration") or 0), "etiketler": s.get("tags") or []})
    return cikti


def commons_ara(terim, adet, fren):
    """Wikimedia Commons: yalnız CC0 / kamu malı ses dosyaları."""
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"filetype:audio {terim}", "gsrlimit": min(50, max(10, adet * 2)),
        "gsrnamespace": "6", "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime|size", "iiextmetadatafilter": "LicenseShortName|UsageTerms"})
    fren.bekle()
    try:
        veri = _istek(f"https://commons.wikimedia.org/w/api.php?{q}")
    except Exception as exc:
        print(f"  ! commons arama hatası ({terim}): {str(exc)[:160]}")
        return []
    cikti = []
    for sayfa in (veri.get("query", {}).get("pages") or {}).values():
        bilgi = (sayfa.get("imageinfo") or [{}])[0]
        meta = bilgi.get("extmetadata") or {}
        lisans_metni = (meta.get("LicenseShortName", {}).get("value")
                        or meta.get("UsageTerms", {}).get("value") or "")
        kod = _lisans_kodu(re.sub(r"<[^>]+>", "", lisans_metni))
        if kod is None:
            continue
        if not str(bilgi.get("mime", "")).startswith("audio"):
            continue
        cikti.append({"ad": sayfa.get("title", ""), "url": bilgi.get("descriptionurl", ""),
                      "id": f"commons:{sayfa.get('pageid')}", "lisans": kod,
                      "indir": bilgi.get("url", ""), "sure": 0.0,
                      "etiketler": terim.split()})
    return cikti


def opengameart_ara(terim, adet, fren):
    """OpenGameArt CC0 süzgeci. OGA'nın JSON API'si yok; arama sayfası ayrıştırılır."""
    q = urllib.parse.urlencode({"keys": terim, "field_art_type_tid[]": "13",      # 13 = Sound Effect
                                "field_art_licenses_tid[]": "17982"})            # 17982 = CC0
    fren.bekle()
    try:
        sayfa = _istek(f"https://opengameart.org/art-search-advanced?{q}", bayt=True).decode(
            "utf-8", "replace")
    except Exception as exc:
        print(f"  ! opengameart arama hatası ({terim}): {str(exc)[:160]}")
        return []
    cikti = []
    for yol in dict.fromkeys(re.findall(r'href="(/content/[^"#?]+)"', sayfa)):
        cikti.append({"ad": yol.rsplit("/", 1)[-1].replace("-", " "),
                      "url": f"https://opengameart.org{yol}", "id": f"opengameart:{yol}",
                      "lisans": "CC0-1.0", "indir": None, "sure": 0.0,
                      "etiketler": terim.split()})
        if len(cikti) >= adet * 2:
            break
    return cikti


def opengameart_dosyalari(sayfa_url, fren):
    fren.bekle()
    try:
        html = _istek(sayfa_url, bayt=True).decode("utf-8", "replace")
    except Exception:
        return []
    if "publicdomain/zero" not in html and "CC0" not in html:
        return []                            # sayfada CC0 teyidi yoksa dokunma
    return [urllib.parse.urljoin("https://opengameart.org/", y)
            for y in re.findall(r'href="(/sites/default/files/[^"]+\.(?:wav|ogg|flac|mp3))"', html)]


# ──────────────────────────── indirme + kodlama ─────────────────────────────

def _ffprobe_sure(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", yol], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def indir_ve_kodla(indir_url, hedef_flac, ham_dizin):
    """İndirir, ffprobe ile doğrular, 48 kHz FLAC'a kodlar. (sure, kanal) ya da None."""
    os.makedirs(ham_dizin, exist_ok=True)
    ham = os.path.join(ham_dizin, "ham" + os.path.splitext(
        urllib.parse.urlparse(indir_url).path)[1][:8])
    try:
        veri = _istek(indir_url, bayt=True)
    except Exception as exc:
        print(f"  ! indirilemedi: {str(exc)[:120]}")
        return None
    if len(veri) < 1024 or len(veri) > 80 * 1024 * 1024:
        print(f"  ! boyut dışı ({len(veri)} bayt)")
        return None
    with open(ham, "wb") as f:
        f.write(veri)
    sure = _ffprobe_sure(ham)
    if sure is None or not (EN_KISA_SANIYE <= sure <= EN_UZUN_SANIYE):
        print(f"  ! süre uygun değil ({sure})")
        return None
    os.makedirs(os.path.dirname(hedef_flac), exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-ar", "48000",
                        "-sample_fmt", "s16", "-c:a", "flac", hedef_flac], capture_output=True)
    if r.returncode != 0 or not os.path.exists(hedef_flac):
        print(f"  ! kodlanamadı: {r.stderr.decode('utf-8', 'replace')[:120]}")
        return None
    try:
        os.remove(ham)
    except OSError:
        pass
    return sure


def _dosya_adi(kategori, sira, ad):
    temiz = re.sub(r"[^a-z0-9]+", "_", str(ad).lower()).strip("_")[:40] or "klip"
    return f"{kategori}/{kategori}_{sira:03d}_{temiz}.flac"


def topla(cikti, kaynak, toplam, kuru=False, yalniz=None, fren=None):
    os.makedirs(cikti, exist_ok=True)
    katalog_yolu = os.path.join(cikti, "katalog.json")
    katalog = []
    if os.path.exists(katalog_yolu):
        with open(katalog_yolu, encoding="utf-8") as f:
            katalog = json.load(f)
            if isinstance(katalog, dict):
                katalog = katalog.get("klipler", [])
    gorulen = {k.get("kaynak_id") for k in katalog}

    token = os.environ.get("FREESOUND_TOKEN", "")
    if kaynak == "freesound" and not token and not kuru:
        raise SystemExit("FREESOUND_TOKEN tanımlı değil. Anahtar: https://freesound.org/apiv2/apply "
                         "(tek seferlik çevrimdışı toplama için; üründe canlı API çağrısı yok).")
    fren = fren or HizFreni()
    plan = olcekle(toplam)
    if yalniz:
        plan = [p for p in plan if p[0] in set(yalniz)]

    eklenen = 0
    for kategori, terimler, tip, hedef in plan:
        var = sum(1 for k in katalog if k.get("kategori") == kategori)
        if var >= hedef:
            continue
        print(f"[{kategori}] {var}/{hedef} ({tip})")
        adaylar = []
        for terim in terimler:
            if kaynak == "freesound":
                adaylar += freesound_ara(terim, hedef - var, fren, token)
            elif kaynak == "commons":
                adaylar += commons_ara(terim, hedef - var, fren)
            elif kaynak == "opengameart":
                for sayfa in opengameart_ara(terim, hedef - var, fren):
                    for url in opengameart_dosyalari(sayfa["url"], fren):
                        adaylar.append(dict(sayfa, indir=url, id=f"{sayfa['id']}#{url.rsplit('/', 1)[-1]}"))
            else:
                raise SystemExit(f"bilinmeyen kaynak: {kaynak}")
            if len([a for a in adaylar if a["id"] not in gorulen]) >= (hedef - var):
                break
        for aday in adaylar:
            if var >= hedef:
                break
            if aday["id"] in gorulen or not aday.get("indir"):
                continue
            if _lisans_kodu(aday["lisans"]) is None:    # üçüncü lisans denetimi
                continue
            gorulen.add(aday["id"])
            dosya = _dosya_adi(kategori, var + 1, aday["ad"])
            if kuru:
                print(f"  (kuru) {dosya} <- {aday['url']}")
                var += 1
                eklenen += 1
                continue
            sure = indir_ve_kodla(aday["indir"], os.path.join(cikti, dosya),
                                  os.path.join(cikti, ".ham", aday["id"].replace("/", "_")[:80]))
            if sure is None:
                continue
            katalog.append({"dosya": dosya, "lisans": aday["lisans"], "kaynak": aday["url"],
                            "kaynak_id": aday["id"], "kategori": kategori,
                            "etiketler": list(dict.fromkeys(
                                [kategori.replace("_", " "), *terimler,
                                 *[str(e) for e in aday.get("etiketler") or []]]))[:24],
                            "tip": tip, "sure": round(sure, 3), "sr": 48000})
            var += 1
            eklenen += 1
            with open(katalog_yolu, "w", encoding="utf-8") as f:   # her klipte kaydet: kesinti kayıpsız
                json.dump(katalog, f, ensure_ascii=False, indent=1)
    print(f"\nbitti: +{eklenen} klip, katalogda {len(katalog)} kayıt -> {katalog_yolu}")
    print("sonraki adım: python tools/ses_kutuphanesi/indeksle.py --dizin", cikti)
    return katalog


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--cikti", required=True, help="kütüphane dizini (ör. /workspace/sfx_kutuphane)")
    a.add_argument("--kaynak", default="freesound", choices=["freesound", "commons", "opengameart"])
    a.add_argument("--toplam", type=int, default=5100, help="hedeflenen toplam klip sayısı")
    a.add_argument("--yalniz", nargs="*", help="yalnız bu kategoriler")
    a.add_argument("--kuru", action="store_true", help="indirme, yalnız ne inecekti yaz")
    n = a.parse_args(argv)
    topla(n.cikti, n.kaynak, n.toplam, kuru=n.kuru, yalniz=n.yalniz)


if __name__ == "__main__":
    main()
