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
Kaynakların hepsi ANAHTARSIZ ve ÜYELİKSİZDİR (Mert'in kararı, 2026-12-13): Freesound
kullanılmaz, üyelik/API anahtarı gerektiren hiçbir kaynak kullanılmaz.

  hf          — Hugging Face'teki CC0 lisanslı ses dataset'leri. Lisans dataset'in
                kendi `cardData.license` alanından doğrulanır; cc0-1.0 değilse
                dataset'e hiç dokunulmaz.
  archive     — Internet Archive, CC0 / kamu malı ses öğeleri (PDM dahil, bkz.
                PDM_LISANS yorumu; `--pdm-temizle` ile geri alınabilir).
  commons     — Wikimedia Commons, yalnız CC0 / kamu malı ses dosyaları.
  opengameart — OpenGameArt sitesi, yalnız CC0 süzgeci.

Kullanım:
  python tools/ses_kutuphanesi/topla.py --cikti /workspace/sfx_kutuphane \
      --kaynak archive --toplam 5100
  python tools/ses_kutuphanesi/topla.py --cikti /tmp/kut --kaynak opengameart --kuru
  python tools/ses_kutuphanesi/topla.py --cikti /workspace/sfx_kutuphane --pdm-temizle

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
# Public Domain Mark AYRI tutulur: CC0 bir HAK FERAGATİDİR (hak sahibinin kendi
# beyanı); PDM ise genellikle ÜÇÜNCÜ KİŞİNİN "bu zaten kamuya ait" BEYANIDIR ve
# Internet Archive'da çoğu zaman yükleyen koyar — yükleyen hak sahibi olmayabilir.
#
# KK (2026-12-13 10:39) PDM'yi varsayılan DIŞLA dedi: ticari üründe yanlış etiketli
# tek klip geri alınamaz bir talep riski taşır. GM (13:14) bunu ÜÇ ŞARTLA AÇIK'a
# çevirdi: dışlamak gerçek dünya kapsamasını öldürüyor (ölçüm: KAYNAK_KAPSAMI.md,
# PDM kapalıyken Archive.org 10 sorguda 368->156 dosyaya düşüyor). Şartlar:
#   (a) PDM klipleri kataloğa `yukleyen` + `beyan` (ham lisans metni) alanlarıyla
#       girer — denetim izi CC0'dan daha kalın tutulur;
#   (b) bu iki alan okunamayan öğe PDM olarak da kataloğa GİRMEZ (archive_ara);
#   (c) PDM klipleri ayrıca `pdm_manifest.json`'a yazılır (bkz. `topla()`), tek
#       komutla (`temizle_pdm_manifesti`) katalogdan ve diskten çıkarılabilsin diye.
# Bu GM'nin KK'yi bu tek noktada override ettiği bir karardır; KK'ye bildirildi.
# MERT_SFX_PDM=0 ile eski (KK'nin) davranışa dönülebilir.
PDM_LISANS = {
    "http://creativecommons.org/publicdomain/mark/1.0/": "PDM-1.0",
    "https://creativecommons.org/publicdomain/mark/1.0/": "PDM-1.0",
    "public domain mark": "PDM-1.0",
}
KULLANICI_ADI = "reymantis-sfx-toplayici/1.0"   # kişisel bilgi taşımaz
EN_UZUN_SANIYE = 120.0
EN_KISA_SANIYE = 0.2


def _lisans_kodu(ham):
    """Kaynağın yazdığı lisans metnini kanonik koda çevirir; tanımadıysa None."""
    if not ham:
        return None
    anahtar = str(ham).strip().lower()
    kod = KABUL_LISANS.get(anahtar)
    if kod:
        return kod
    if os.environ.get("MERT_SFX_PDM", "1") == "1":
        return PDM_LISANS.get(anahtar)
    return None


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

# Hugging Face'te lisansı doğrulanmış CC0 ses dataset'leri. Her biri için
# `cardData.license` çalışma anında yeniden denetlenir; cc0-1.0 değilse atlanır.
HF_DATASETLERI = (
    "cueharbor/sound-library",      # ~2850 ses, oyun/UI/vurmalı, cc0-1.0
    "wyzowl/sfx-kit",               # ~320 ses, metadata.jsonl ile tarifli, cc0-1.0
    "cueharbor/starter-instruments",
)
HF_SES_UZANTILARI = (".wav", ".flac", ".ogg", ".mp3")


def hf_dosya_listesi(dataset, fren):
    """(indirme_url, yol) listesi. Dataset'in lisansı CC0 değilse boş döner."""
    fren.bekle()
    try:
        bilgi = _istek(f"https://huggingface.co/api/datasets/{dataset}")
    except Exception as exc:
        print(f"  ! hf {dataset}: {str(exc)[:140]}")
        return []
    lisans = str((bilgi.get("cardData") or {}).get("license") or "")
    if _lisans_kodu(lisans) is None:
        print(f"  - hf {dataset} atlandı: lisans '{lisans}' CC0 değil")
        return []
    cikti = []
    for s in bilgi.get("siblings") or []:
        yol = s.get("rfilename", "")
        if yol.lower().endswith(HF_SES_UZANTILARI):
            cikti.append((f"https://huggingface.co/datasets/{dataset}/resolve/main/"
                          + urllib.parse.quote(yol), yol))
    return cikti


_HF_ONBELLEK = {}


def hf_ara(terim, adet, fren):
    """Dataset dosya yollarında terim kelimelerini arar (yollar tarifsel:
    one-shots/fx/whoosh-fast.wav gibi)."""
    if not _HF_ONBELLEK:
        for ds in HF_DATASETLERI:
            _HF_ONBELLEK[ds] = hf_dosya_listesi(ds, fren)
    # Kelime sınırıyla eşleşme: alt dizi araması "cat" -> "catalogs/" gibi yanlış
    # pozitifler üretiyordu. Yol kelimelere bölünüp küme kesişimine bakılır.
    kelimeler = {k for k in re.split(r"[^a-z0-9]+", terim.lower()) if len(k) > 2}
    cikti = []
    for ds, dosyalar in _HF_ONBELLEK.items():
        for url, yol in dosyalar:
            kucuk = yol.lower()
            yol_kelimeleri = {w for w in re.split(r"[^a-z0-9]+", kucuk) if len(w) > 2}
            if kelimeler and kelimeler <= yol_kelimeleri:
                cikti.append({"ad": os.path.basename(yol), "lisans": "CC0-1.0",
                              "url": f"https://huggingface.co/datasets/{ds}/blob/main/{yol}",
                              "id": f"hf:{ds}:{yol}", "indir": url, "sure": 0.0,
                              "etiketler": [w for w in re.split(r"[^a-z0-9]+", kucuk) if len(w) > 2]})
    return cikti[:max(adet * 3, 10)]


def archive_ara(terim, adet, fren):
    """Internet Archive: CC0 / kamu malı ses öğeleri.

    PDM (Public Domain Mark) kabul edildiğinde (MERT_SFX_PDM=1) GM'nin üç şartı
    uygulanır: (a) PDM klipleri kataloğa `yukleyen` + `beyan` alanlarıyla girer,
    (b) bu iki alanı okunamayan öğe PDM olarak da ALINMAZ — beyansız "kamu malı"
    iddiası denetlenebilir değildir, (c) toplayıcı tarafında ayrı manifest
    (`pdm_manifest.json`, bkz. `topla()`) tek komutla temizlenebilsin diye yazılır."""
    q = urllib.parse.urlencode({
        "q": f'mediatype:audio AND ({terim}) AND (licenseurl:*publicdomain* OR '
             f'rights:"public domain" OR licenseurl:*zero*)',
        "fl[]": "identifier", "rows": min(20, max(5, adet)), "output": "json"})
    fren.bekle()
    try:
        veri = _istek(f"https://archive.org/advancedsearch.php?{q}")
    except Exception as exc:
        print(f"  ! archive arama hatası ({terim}): {str(exc)[:140]}")
        return []
    cikti = []
    for doc in (veri.get("response", {}).get("docs") or [])[:adet]:
        kimlik = doc.get("identifier")
        if not kimlik:
            continue
        fren.bekle()
        try:
            meta = _istek(f"https://archive.org/metadata/{kimlik}")
        except Exception:
            continue
        m = meta.get("metadata") or {}
        beyan_metni = str(m.get("licenseurl") or m.get("rights") or "").strip()
        kod = _lisans_kodu(beyan_metni)
        if kod is None:
            continue
        yukleyen = str(m.get("uploader") or m.get("publisher") or "").strip()
        if kod == "PDM-1.0" and not (yukleyen and beyan_metni):
            print(f"  - archive {kimlik} atlandı: PDM ama yükleyen/beyan okunamadı "
                  "(denetlenemeyen 'kamu malı' iddiası kabul edilmez)")
            continue
        for dosya in meta.get("files") or []:
            ad = dosya.get("name", "")
            if ad.lower().endswith(HF_SES_UZANTILARI):
                aday = {"ad": ad, "lisans": kod,
                        "url": f"https://archive.org/details/{kimlik}",
                        "id": f"archive:{kimlik}:{ad}",
                        "indir": f"https://archive.org/download/{kimlik}/"
                                 + urllib.parse.quote(ad),
                        "sure": 0.0, "etiketler": terim.split()}
                if kod == "PDM-1.0":
                    aday["yukleyen"] = yukleyen
                    aday["beyan"] = beyan_metni[:300]
                cikti.append(aday)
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
                                "field_art_licenses_tid[]": "4"})                # 4 = CC0
    fren.bekle()
    try:
        sayfa = _istek(f"https://opengameart.org/art-search-advanced?{q}", bayt=True).decode(
            "utf-8", "replace")
    except Exception as exc:
        print(f"  ! opengameart arama hatası ({terim}): {str(exc)[:160]}")
        return []
    cikti = []
    for yol in dict.fromkeys(re.findall(r'href="(/content/[^"#?]+)"', sayfa)):
        if yol == "/content/faq":            # menü bağlantısı, ses değil
            continue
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
    # yalnız lisans alanı sayılır: açıklamada ya da yorumda geçen "CC0" sözü başka lisanslı dosyayı indirtiyordu
    if not re.search(r"""license-name['"]>\s*CC0\s*<""", html):
        return []
    return [urllib.parse.urljoin("https://opengameart.org/", y)
            for y in re.findall(r'href="((?:https?://opengameart\.org)?/sites/default/files/[^"]+\.(?:wav|ogg|flac|mp3))"', html)]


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


def pdm_manifest_yolu(cikti):
    return os.path.join(cikti, "pdm_manifest.json")


def temizle_pdm_manifesti(cikti):
    """GM'nin (c) şartı: PDM klipleri tek komutla katalogdan ve diskten çıkar.
    `pdm_manifest.json`'daki dosya yolları kataloktan silinir ve diskten kaldırılır;
    manifest de temizlenir. Katalogda hiç PDM yoksa (MERT_SFX_PDM=0 ile toplandıysa)
    sessizce no-op."""
    m_yolu = pdm_manifest_yolu(cikti)
    if not os.path.exists(m_yolu):
        print(f"[pdm-temizle] manifest yok ({m_yolu}): temizlenecek bir şey yok")
        return 0
    with open(m_yolu, encoding="utf-8") as f:
        pdm_dosyalar = set(json.load(f))
    katalog_yolu = os.path.join(cikti, "katalog.json")
    katalog = []
    if os.path.exists(katalog_yolu):
        with open(katalog_yolu, encoding="utf-8") as f:
            katalog = json.load(f)
            if isinstance(katalog, dict):
                katalog = katalog.get("klipler", [])
    kalan = [k for k in katalog if k.get("dosya") not in pdm_dosyalar]
    silinen = len(katalog) - len(kalan)
    with open(katalog_yolu, "w", encoding="utf-8") as f:
        json.dump(kalan, f, ensure_ascii=False, indent=1)
    for dosya in pdm_dosyalar:
        tam = os.path.join(cikti, dosya)
        if os.path.isfile(tam):
            os.remove(tam)
    os.remove(m_yolu)
    print(f"[pdm-temizle] {silinen} PDM kaydı katalogdan ve diskten çıkarıldı")
    return silinen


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
    m_yolu = pdm_manifest_yolu(cikti)
    pdm_dosyalar = set()
    if os.path.exists(m_yolu):
        with open(m_yolu, encoding="utf-8") as f:
            pdm_dosyalar = set(json.load(f))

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
            if kaynak == "hf":
                adaylar += hf_ara(terim, hedef - var, fren)
            elif kaynak == "archive":
                adaylar += archive_ara(terim, hedef - var, fren)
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
            kayit = {"dosya": dosya, "lisans": aday["lisans"], "kaynak": aday["url"],
                    "kaynak_id": aday["id"], "kategori": kategori,
                    "etiketler": list(dict.fromkeys(
                        [kategori.replace("_", " "), *terimler,
                         *[str(e) for e in aday.get("etiketler") or []]]))[:24],
                    "tip": tip, "sure": round(sure, 3), "sr": 48000}
            if aday["lisans"] == "PDM-1.0":              # GM şart (a): denetim izi kalın
                kayit["yukleyen"] = aday.get("yukleyen", "")
                kayit["beyan"] = aday.get("beyan", "")
                pdm_dosyalar.add(dosya)
                with open(m_yolu, "w", encoding="utf-8") as f:    # GM şart (c): ayrı manifest
                    json.dump(sorted(pdm_dosyalar), f, ensure_ascii=False, indent=1)
            katalog.append(kayit)
            var += 1
            eklenen += 1
            with open(katalog_yolu, "w", encoding="utf-8") as f:   # her klipte kaydet: kesinti kayıpsız
                json.dump(katalog, f, ensure_ascii=False, indent=1)
    print(f"\nbitti: +{eklenen} klip, katalogda {len(katalog)} kayıt -> {katalog_yolu}")
    if pdm_dosyalar:
        print(f"  ({len(pdm_dosyalar)} kayıt PDM; tek komutla çıkarmak için "
              "--pdm-temizle, bkz. pdm_manifest.json)")
    print("sonraki adım: python tools/ses_kutuphanesi/indeksle.py --dizin", cikti)
    return katalog


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--cikti", required=True, help="kütüphane dizini (ör. /workspace/sfx_kutuphane)")
    a.add_argument("--kaynak", default="hf",
                   choices=["hf", "archive", "commons", "opengameart"])
    a.add_argument("--toplam", type=int, default=5100, help="hedeflenen toplam klip sayısı")
    a.add_argument("--yalniz", nargs="*", help="yalnız bu kategoriler")
    a.add_argument("--kuru", action="store_true", help="indirme, yalnız ne inecekti yaz")
    a.add_argument("--pdm-temizle", action="store_true",
                   help="PDM klipleri (pdm_manifest.json) katalogdan ve diskten çıkar, çık")
    n = a.parse_args(argv)
    if n.pdm_temizle:
        temizle_pdm_manifesti(n.cikti)
        return
    topla(n.cikti, n.kaynak, n.toplam, kuru=n.kuru, yalniz=n.yalniz)


if __name__ == "__main__":
    main()
