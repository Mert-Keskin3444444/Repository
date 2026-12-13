#!/usr/bin/env python3
"""Fon müziği kütüphanesini (yalnız CC0, anahtarsız kaynaklar) toplar ve katalog.json yazar.

LİSANS KURALI (pazarlık yok): müzikte PDM bile kabul edilmez; kaynağın kendi üst verisi AÇIKÇA CC0 diyen
dosya iner. Freesound/Sonniss/BBC/Pixabay/Mixkit yok, API anahtarı/üyelik gerektiren kaynak yok.
Her klip kataloğa kaynak URL + kaynak id + lisans ile girer; bunlar olmayan kaydı çalışma anı yükleyicisi
(video/runpod/muzik_kutuphanesi.py) zaten reddeder.

Kaynaklar: archive (Internet Archive, licenseurl=CC0), commons (Wikimedia Commons, LicenseShortName=CC0),
opengameart (Music + CC0 süzgeci; sayfada CC0 teyidi aranır).

Kullanım (herhangi bir makinede; ağ gerekir, GPU gerekmez):
  python tools/muzik_kutuphanesi/topla.py --cikti /workspace/muzik --kaynak archive --hedef 12 --kuru
  python tools/muzik_kutuphanesi/topla.py --cikti /workspace/muzik --kaynak archive --hedef 12 --onay onay.json

İKİ AŞAMA (telif aklama riski): arşivlerde "CC0" yazan kayıtların bir kısmı başkasının eserinin kapağı/remiksi/yapay
zekâ yeniden yorumu çıkıyor (canlı denemede "Bohemian Rhapsody ... reimagined by AI" CC0 etiketli geldi). Bu yüzden
(1) --kuru: otomatik süzgeçten (riskli_mi) geçen adaylar aday_listesi.json'a yazılır, HİÇBİR ŞEY inmez;
(2) bir insan dinleyip uygun olanların id'sini onay dosyasına yazar; --onay ile yalnız onlar iner.

İndirilen dosyalar güvenilmez veridir: ffprobe ile doğrulanır, 48 kHz mono FLAC'a yeniden kodlanır, ham
dosya saklanmaz, hiçbir kod çalıştırılmaz. Kesinti güvenli: her klipten sonra katalog yazılır."""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ses_kutuphanesi"))
import topla as sfx_topla  # noqa: E402  (HizFreni, _istek, opengameart yardımcıları ortak)

TURLER = {
    "komik_neseli": ["cheerful playful upbeat", "funny comedy light", "happy ukulele whistle", "quirky fun"],
    "sinematik_epik": ["epic cinematic orchestral", "heroic trailer drums", "dramatic orchestra", "battle epic"],
    "gerilim_gizem": ["suspense tension dark", "mystery eerie ambient", "thriller horror drone", "noir detective"],
    "sakin_ambiyans": ["calm ambient peaceful", "relaxing soft piano", "meditation drone ambient", "serene pad"],
}
EN_KISA_SN, EN_UZUN_SN = 15.0, 600.0
EN_BUYUK_BAYT = 60 * 1024 * 1024
SES_UZANTILARI = (".mp3", ".ogg", ".flac", ".wav")


def cc0_acik_mi(ham):
    """Yalnız açık CC0 beyanı: 'public domain'/PDM müzikte kabul edilmez."""
    m = str(ham or "").strip().lower()
    return "publicdomain/zero" in m or m in ("cc0", "cc0-1.0", "cc0 1.0", "creative commons 0")


def archive_ara(terim, adet, fren):
    q = urllib.parse.urlencode({
        # '/' içeren joker Lucene'de arama hatası verir: *zero* ile ara, asıl CC0 doğrulaması metadata'da
        "q": f'mediatype:audio AND ({" OR ".join(terim.split())}) AND licenseurl:*zero*',
        "fl[]": "identifier", "rows": min(20, max(5, adet)), "output": "json"})
    fren.bekle()
    try:
        veri = sfx_topla._istek(f"https://archive.org/advancedsearch.php?{q}")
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
            meta = sfx_topla._istek(f"https://archive.org/metadata/{kimlik}")
        except Exception:
            continue
        m = meta.get("metadata") or {}
        if not cc0_acik_mi(m.get("licenseurl")):
            continue
        yaratici = m.get("creator") or ""
        yaratici = ", ".join(yaratici) if isinstance(yaratici, list) else str(yaratici)
        baslik = m.get("title") or kimlik
        koleksiyon = {c.lower() for c in (m.get("collection") if isinstance(m.get("collection"), list)
                                           else [m.get("collection") or ""])}
        if koleksiyon & RISKLI_KOLEKSIYON:
            continue
        ek = " ".join([_metin(m.get("description")), _metin(m.get("subject")), _metin(m.get("rights")),
                       _metin(m.get("notes"))])
        if riskli_mi(str(baslik), yaratici, re.sub(r"<[^>]+>", " ", ek)):
            continue
        # aynı parçanın mp3/ogg/flac/wav kopyaları tek aday olur (küçük biçim önce: mp3 > ogg > flac > wav)
        sira = {u: i for i, u in enumerate((".mp3", ".ogg", ".flac", ".wav"))}
        dosyalar = sorted(meta.get("files") or [], key=lambda d: sira.get(os.path.splitext(d.get("name", ""))[1].lower(), 9))
        goruldu = set()
        for d in dosyalar:
            ad = d.get("name", "")
            govde = os.path.splitext(ad)[0]
            if govde in goruldu:
                continue
            try:
                uzunluk = float(d.get("length") or 0)
            except ValueError:
                uzunluk = 0.0
            if uzunluk and not (EN_KISA_SN <= uzunluk <= EN_UZUN_SN):
                continue            # süre biliniyorsa daha adayken ele (indirip sonra reddetme)
            if ad.lower().endswith(SES_UZANTILARI) and int(d.get("size") or 0) <= EN_BUYUK_BAYT:
                goruldu.add(govde)
                cikti.append({"ad": f"{baslik} / {ad}", "yaratici": yaratici, "lisans": "CC0-1.0",
                              "url": f"https://archive.org/details/{kimlik}",
                              "id": f"archive:{kimlik}:{ad}",
                              "indir": f"https://archive.org/download/{kimlik}/" + urllib.parse.quote(ad)})
    return cikti


def commons_ara(terim, adet, fren):
    q = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"filetype:audio {terim}", "gsrlimit": min(50, max(10, adet * 2)),
        "gsrnamespace": "6", "prop": "imageinfo",
        "iiprop": "url|extmetadata|mime|size", "iiextmetadatafilter": "LicenseShortName|UsageTerms|Artist"})
    fren.bekle()
    try:
        veri = sfx_topla._istek(f"https://commons.wikimedia.org/w/api.php?{q}")
    except Exception as exc:
        print(f"  ! commons arama hatası ({terim}): {str(exc)[:160]}")
        return []
    cikti = []
    for sayfa in (veri.get("query", {}).get("pages") or {}).values():
        bilgi = (sayfa.get("imageinfo") or [{}])[0]
        meta = bilgi.get("extmetadata") or {}
        lisans = re.sub(r"<[^>]+>", "", (meta.get("LicenseShortName", {}).get("value")
                                         or meta.get("UsageTerms", {}).get("value") or ""))
        if not cc0_acik_mi(lisans) or not str(bilgi.get("mime", "")).startswith("audio"):
            continue
        if int(bilgi.get("size") or 0) > EN_BUYUK_BAYT:
            continue
        yaratici = re.sub(r"<[^>]+>", "", (meta.get("Artist", {}) or {}).get("value") or "").strip()
        if riskli_mi(sayfa.get("title", ""), yaratici):
            continue
        cikti.append({"ad": sayfa.get("title", ""), "yaratici": yaratici, "lisans": "CC0-1.0",
                      "url": bilgi.get("descriptionurl", ""), "id": f"commons:{sayfa.get('pageid')}",
                      "indir": bilgi.get("url", "")})
    return cikti


def oga_sayfa_coz(html):
    """OpenGameArt içerik sayfası -> (baslik, yazar, [dosya url]) ya da None. Yalnız sayfada CC0 lisansı AÇIKÇA
    listeliyse (çift lisanslı 'OGA-BY + CC0' dahil); dosyalar mutlak ya da göreli URL olabilir."""
    if "license-name'>CC0<" not in html and 'license-name">CC0<' not in html:
        return None
    baslik = (re.findall(r"<title>([^<|]+)", html) or [""])[0].strip()
    yazar = (re.findall(r'class="username"[^>]*>([^<]+)<', html) or [""])[0].strip()   # ilk kullanıcı = yükleyen
    dosyalar = []
    for u in re.findall(r'href="((?:https?://opengameart\.org)?/sites/default/files/[^"]+\.(?:mp3|ogg|wav|flac))"', html):
        dosyalar.append(urllib.parse.urljoin("https://opengameart.org/", u))
    return baslik, yazar, list(dict.fromkeys(dosyalar))


def opengameart_ara(terim, adet, fren):
    q = urllib.parse.urlencode({"keys": terim, "field_art_type_tid[]": "12",         # 12 = Music
                                "field_art_licenses_tid[]": "4"})                    # 4 = CC0 (sayfada yine doğrulanır)
    fren.bekle()
    try:
        sayfa = sfx_topla._istek(f"https://opengameart.org/art-search-advanced?{q}", bayt=True).decode(
            "utf-8", "replace")
    except Exception as exc:
        print(f"  ! opengameart arama hatası ({terim}): {str(exc)[:160]}")
        return []
    cikti = []
    for yol in [y for y in dict.fromkeys(re.findall(r'href="(/content/[^"#?]+)"', sayfa)) if y != "/content/faq"][:adet]:
        fren.bekle()
        try:
            html = sfx_topla._istek(f"https://opengameart.org{yol}", bayt=True).decode("utf-8", "replace")
        except Exception:
            continue
        cozum = oga_sayfa_coz(html)
        if not cozum:
            continue
        baslik, yazar, dosyalar = cozum
        if riskli_mi(baslik, yazar):
            continue
        for url in dosyalar:
            cikti.append({"ad": f"{baslik} / {url.rsplit('/', 1)[-1]}", "yaratici": yazar, "lisans": "CC0-1.0",
                          "url": f"https://opengameart.org{yol}", "id": f"opengameart:{yol}#{url.rsplit('/', 1)[-1]}",
                          "indir": url})
    return cikti


# Telif aklama (copyright laundering) riski: kaynakta "CC0" yazan ama başkasının eserinin kapağı/remiksi/yapay
# zekâ yeniden yorumu olan ya da müzik olmayan (konuşma örneği) kayıtlar. Başlıkta/yaratıcıda bunlar
# geçen aday listeye HİÇ girmez; geriye kalanlar da YALNIZ insan onayından sonra iner (bkz. --onay).
RISKLI = re.compile(r"\b(?:cover|remix|reimagin\w*|ai\b|a\.i\.|suno|udio|style of|in the style|bossa nova style|"
                    r"tribute|karaoke|instrumental version|version|voice|speech|spoken|narrat\w*|elevenlabs|"
                    r"eleven labs|tts|jessica|podcast|radio|interview|audiobook|sample pack|stem)\b", re.I)


# Kırmızı bayraklar çoğu zaman başlıkta değil açıklama/etiket (subject) alanında: sesli kitap, vinil rip, saha kaydı,
# gürültü etiketi, bilinen ticari sanatçı/albüm ("featuring", "singer-songwriter"), telif ibaresi. KK incelemesinde
# 41 adayın 38'i bu yüzden elendi (hepsi başlık/yaratıcı süzgecinden geçmişti).
RISKLI_META = re.compile(
    r"audiobook|audio book|librivox|podcast|lecture|sermon|vinyl|\brip\b|\bripped\b|field recording|wildlife|"
    r"nature sounds?|bird ?song|\bnoise\b|\bharsh\b|singer[- ]songwriter|\bfeaturing\b|\bfeat\.|"
    r"all rights reserved|©|\bcopyright(?!ed? free)\b|\bsample ?pack\b|\bstems?\b|\bremaster\w*|"
    r"\bbootleg\b|\blive (?:at|in|from)\b|\bconcert\b|\bmixtape\b", re.I)
RISKLI_KOLEKSIYON = {"librivoxaudio", "audio_bookspoetry", "podcasts", "radioprograms", "etree", "oldtimeradio",
                     "audio_religion", "audio_news", "audio_foreign", "78rpm", "vinyl", "audio_tech"}


def riskli_mi(ad, yaratici="", ek=""):
    """ad/yaratıcı + (varsa) açıklama/subject metni. Yaratıcı yoksa denetlenemez: riskli."""
    return (bool(RISKLI.search(f"{ad} {yaratici}")) or bool(RISKLI_META.search(f"{ad} {yaratici} {ek}"))
            or not str(yaratici or "").strip())


def _metin(v):
    return " ".join(str(x) for x in v) if isinstance(v, (list, tuple)) else str(v or "")


ARAMA = {"archive": archive_ara, "commons": commons_ara, "opengameart": opengameart_ara}


def indir_ve_kodla(indir_url, hedef, ham_dizin):
    """İndirir, süreyi doğrular, 48 kHz mono FLAC'a kodlar. Süre (sn) ya da None."""
    os.makedirs(ham_dizin, exist_ok=True)
    ham = os.path.join(ham_dizin, "ham" + os.path.splitext(urllib.parse.urlparse(indir_url).path)[1][:8])
    try:
        veri = sfx_topla._istek(indir_url, bayt=True)
    except Exception as exc:
        print(f"  ! indirilemedi: {str(exc)[:120]}")
        return None
    if len(veri) < 4096 or len(veri) > EN_BUYUK_BAYT:
        print(f"  ! boyut dışı ({len(veri)} bayt)")
        return None
    with open(ham, "wb") as f:
        f.write(veri)
    sure = sfx_topla._ffprobe_sure(ham)
    if sure is None or not (EN_KISA_SN <= sure <= EN_UZUN_SN):
        print(f"  ! süre uygun değil ({sure})")
        return None
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ham, "-vn", "-ar", "48000", "-ac", "1",
                        "-sample_fmt", "s16", "-c:a", "flac", hedef], capture_output=True)
    try:
        os.remove(ham)
    except OSError:
        pass
    if r.returncode != 0 or not os.path.exists(hedef):
        print(f"  ! kodlanamadı: {r.stderr.decode('utf-8', 'replace')[:120]}")
        return None
    return sure


def topla(cikti, kaynak, hedef, kuru=False, yalniz=None, fren=None, indir=indir_ve_kodla, onayli=None):
    os.makedirs(cikti, exist_ok=True)
    yol = os.path.join(cikti, "katalog.json")
    katalog = json.load(open(yol, encoding="utf-8")) if os.path.exists(yol) else []
    gorulen = {k.get("id") for k in katalog}
    fren = fren or sfx_topla.HizFreni()
    ara = ARAMA[kaynak]
    eklenen = 0
    adaylar = []
    for tur, terimler in TURLER.items():
        if yalniz and tur not in yalniz:
            continue
        var = sum(1 for k in katalog if k.get("tur") == tur)
        print(f"[{tur}] {var}/{hedef}")
        for terim in terimler:
            if var >= hedef:
                break
            for aday in ara(terim, hedef - var, fren):
                if var >= hedef:
                    break
                if aday["id"] in gorulen or not aday.get("indir") or not cc0_acik_mi(aday["lisans"]):
                    continue
                dosya = f"{tur}/{var + 1:04d}.flac"
                if kuru:
                    gorulen.add(aday["id"])
                    adaylar.append({"tur": tur, "id": aday["id"], "ad": aday["ad"], "yaratici": aday.get("yaratici", ""),
                                    "kaynak_url": aday["url"]})
                    print(f"  (aday) {aday['id']}  {aday['ad'][:70]}  [{aday.get('yaratici', '')[:30]}]")
                    var += 1
                    eklenen += 1
                    continue
                if onayli is None or aday["id"] not in onayli:
                    continue       # insan onayı olmadan hiçbir müzik inmez (bkz. modül docstring / --onay)
                gorulen.add(aday["id"])
                sure = indir(aday["indir"], os.path.join(cikti, dosya),
                             os.path.join(cikti, ".ham", re.sub(r"\W", "_", aday["id"])[:80]))
                if sure is None:
                    continue
                katalog.append({"dosya": dosya, "tur": tur, "lisans": aday["lisans"], "kaynak_url": aday["url"],
                                "id": aday["id"], "ad": aday["ad"], "sure": round(sure, 3), "sr": 48000})
                var += 1
                eklenen += 1
                with open(yol, "w", encoding="utf-8") as f:
                    json.dump(katalog, f, ensure_ascii=False, indent=1)
    if kuru:
        ay = os.path.join(cikti, "aday_listesi.json")
        with open(ay, "w", encoding="utf-8") as f:
            json.dump(adaylar, f, ensure_ascii=False, indent=1)
        print(f"\n{len(adaylar)} aday yazıldı -> {ay}\nİnsan incelemesi: dinleyip uygun olanların 'id'sini bir JSON "
              f"listesine yazın, sonra --onay <dosya> ile indirin.")
        return adaylar
    print(f"\nbitti: +{eklenen} klip, katalogda {len(katalog)} kayıt -> {yol}")
    return katalog


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--cikti", required=True, help="kütüphane dizini (ör. /workspace/muzik)")
    a.add_argument("--kaynak", default="archive", choices=sorted(ARAMA))
    a.add_argument("--hedef", type=int, default=12, help="tür başına hedef klip sayısı")
    a.add_argument("--yalniz", nargs="*", choices=sorted(TURLER), help="yalnız bu türler")
    a.add_argument("--kuru", action="store_true", help="indirme; aday_listesi.json yaz (insan onayı için)")
    a.add_argument("--onay", help="insanın onayladığı kaynak id'lerinin JSON listesi; yalnız bunlar iner")
    n = a.parse_args(argv)
    if not n.kuru and not n.onay:
        raise SystemExit("[x] --onay verilmeden indirme yok: önce --kuru ile aday listesi çıkarın, dinleyip onaylayın "
                         "(CC0 etiketli ama başkasının eserini içeren kayıt riski, bkz. modül docstring)")
    onayli = set(json.load(open(n.onay, encoding="utf-8"))) if n.onay else None
    topla(n.cikti, n.kaynak, n.hedef, kuru=n.kuru, yalniz=n.yalniz, onayli=onayli)


if __name__ == "__main__":
    main()
