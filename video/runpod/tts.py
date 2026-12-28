#!/usr/bin/env python3
"""Metni Türkçe sese çevirir; --ref / --ses ile KENDİ SESİNİZİ klonlar.

Motorlar (--motor):
  voxcpm2    Türkçe klon benzerliğinde en iyi açık model (Apache-2.0, ücretsiz). --ref/--ses varsa varsayılan.
  trendyol   VoxCPM2'nin Türkçe ince ayarı (MIT). Türkçe telaffuzu en temiz; benzerliği kendi kaydınızla deneyin.
  chatterbox Kurulu çok dilli model (MIT). Referans yoksa varsayılan; voxcpm ortamı kurulu değilse yedek.
Ayrıntılar ve araştırma: SES_KLONLAMA.md

Örnekler:
  seslendir --text "Merhaba, bu bir deneme." --out outputs/ses.wav           # hazır ses (Chatterbox)
  seslendir --ref kaydim.m4a --kaydet mert                                  # sesinizi bir kez kaydedin (20-30 sn ideal)
  seslendir --ses mert --text "2026'da 3 yeni video çektik." --out outputs/anlatim.wav
  seslendir --ses mert --metin-dosyasi senaryo.txt --out outputs/senaryo.wav
  seslendir --ses mert --text "Karşılaştırma cümlesi." --karsilastir         # üç motoru yan yana dinleyin
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time

import numpy as np

try:   # kardeş modül; eski kopya düzenlerinde yoksa varsayılan TTS yolu yine çalışır (yalnız --profil kapanır)
    import ses_profilleri as sp
except ImportError:
    sp = None

W = os.environ.get("VIDEO_KOK", "/workspace")   # testler için değiştirilebilir
SES_KLASORU = os.environ.get("SES_KLASORU", f"{W}/video/sesler")
VOXCPM_PY = f"{W}/envs/voxcpm/bin/python"
MOTORLAR = {"voxcpm2": "openbmb/VoxCPM2", "trendyol": "Trendyol/Trendyol-TTS"}
os.environ.setdefault("HF_HOME", f"{W}/hf")
os.environ.setdefault("MODELSCOPE_CACHE", f"{W}/cache/modelscope")

REF_SR = 16000          # VoxCPM2 referansı 16 kHz okur; Chatterbox kendisi yeniden örnekler
REF_MIN, REF_IDEAL, REF_MAX = 5.0, 20.0, 30.0


def uyar(m):
    print(f"[!] {m}", file=sys.stderr)


# ---------------------------------------------------------------------------
# Türkçe metin hazırlama: rakamları yazıya çevirme ve parçalara bölme
# ---------------------------------------------------------------------------
_BIR = ["", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"]
_ON = ["", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan"]
_BUYUK = ["", "bin", "milyon", "milyar", "trilyon", "katrilyon"]


def _uc_basamak(n):
    y, o, b = n // 100, (n // 10) % 10, n % 10
    s = []
    if y:
        s.append("yüz" if y == 1 else _BIR[y] + " yüz")
    if o:
        s.append(_ON[o])
    if b:
        s.append(_BIR[b])
    return " ".join(s)


def sayi_yaz(n: int) -> str:
    if n == 0:
        return "sıfır"
    if n < 0:
        return "eksi " + sayi_yaz(-n)
    if n >= 1000 ** len(_BUYUK):            # adı olmayan büyüklük: rakam rakam
        return " ".join(sayi_yaz(int(c)) for c in str(n))
    parcalar, i = [], 0
    while n:
        n, k = divmod(n, 1000)
        if k:
            if i == 1 and k == 1:
                parcalar.append("bin")           # "bir bin" değil "bin"
            else:
                parcalar.append((_uc_basamak(k) + " " + _BUYUK[i]).strip())
        i += 1
    return " ".join(reversed(parcalar))


def sira_yaz(n: int) -> str:
    """Sıra sayısı: 2 -> ikinci, 21 -> yirmi birinci, 100 -> yüzüncü (ünlü uyumu + dört->dördüncü)."""
    kelimeler = sayi_yaz(n).split()
    son = kelimeler[-1]
    if son == "dört":
        kelimeler[-1] = "dördüncü"
        return " ".join(kelimeler)
    unlu = next((c for c in reversed(son) if c in "aeıioöuü"), "i")
    ek = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}[unlu]
    kok = son + ("" if son[-1] in "aeıioöuü" else ek)
    kelimeler[-1] = kok + "nc" + ek
    return " ".join(kelimeler)


# Kısaltma okunuşu (Faz E PR-C): TTS "Faz D"yi "Faz d", "4K"yı "dört k" diye yutuyordu. Tek başına büyük harf
# kısaltmalar (ünlüsüz ya da UNLULU_KISALTMALAR'da) harf adlarıyla okunur: D -> De, ABD -> A be de, 4K -> dört Ka.
# Listede olmayan ünlülü büyük harf kelimeler (NATO, ÇOK, BEN) kelime gibi okunur, dokunulmaz. Tamamı büyük harf yazılmış
# metinde (DİKKAT BU ÇOK ÖNEMLİ) kelimeler kısaltma sayılmaz; yalnız rakam bitişik olanlar (4K, 3D) çözülür.
_HARF_ADI = {"A": "a", "B": "be", "C": "ce", "Ç": "çe", "D": "de", "E": "e", "F": "fe", "G": "ge",
             "Ğ": "yumuşak ge", "H": "he", "I": "ı", "İ": "i", "J": "je", "K": "ka", "L": "le", "M": "me",
             "N": "ne", "O": "o", "Ö": "ö", "P": "pe", "Q": "kü", "R": "re", "S": "se", "Ş": "şe", "T": "te",
             "U": "u", "Ü": "ü", "V": "ve", "W": "çift ve", "X": "iks", "Y": "ye", "Z": "ze"}
_BUYUK_HARF = "A-ZÇĞİÖŞÜ"
_KISALTMA = re.compile(rf"(?<![\w'])([{_BUYUK_HARF}]+)(?![a-zçğıöşü\d])")
_RAKAM_HARF = re.compile(rf"(\d)([{_BUYUK_HARF}]{{1,3}})(?![{_BUYUK_HARF}a-zçğıöşü])(\d?)")
_OZEL_OKUNUS = {"TL": "lira"}  # para birimi harf harf okunmaz
# Ünlülü kısaltmalar yalnız bu listedeyse harflenir: "ÇOK", "BEN", "NE" gibi vurgu için büyük yazılmış
# kelimeler kelime olarak okunur (H2 review). Ünlüsüz olanlar (TRT, CHP, PR, D) her zaman harflenir.
UNLULU_KISALTMALAR = frozenset({
    "AB", "ABD", "AKP", "AVM", "AİHM", "AYM", "AÖF", "AI", "API", "CPU", "GPU", "HDR", "IBAN", "İBB", "İTÜ",
    "MEB", "ODTÜ", "ÖSYM", "SEO", "UI", "URL", "USB", "VİP", "YÖK", "AGİT", "DEAŞ", "AA", "BAE", "İHA", "SİHA",
    "AFAD", "EFT", "HES", "OSB", "TÜİK", "AHL", "ATM", "BDDK", "EYT", "KYK", "MİT", "OECD", "SGK", "TBMM",
})
_ROMA = re.compile(r"^[IVX]{2,}$")  # II, IV; tek harf (Faz C, X) harf adıyla okunur. "II. Mehmet" buraya gelmeden _ROMA_SAYI ile açılır
_COZUNURLUK = re.compile(r"\b(360|480|540|720|1080|1440|2160)p\b")


def _harfle(k: str) -> str:
    okunus = " ".join(_HARF_ADI[h] for h in k)
    ilk = {"i": "İ", "ı": "I"}.get(okunus[:1], okunus[:1].upper())   # Türkçe büyük harf (i -> İ)
    return ilk + okunus[1:]


def kisaltmalari_oku(t: str) -> str:
    """Büyük harf kısaltmaları Türkçe harf adlarıyla yazar (TTS doğru okusun)."""
    t = _COZUNURLUK.sub(r"\1 pe", t)                                           # 1080p -> 1080 pe
    t = _RAKAM_HARF.sub(lambda m: f"{m.group(1)} {_harfle(m.group(2))}{' ' if m.group(3) else ''}{m.group(3)}",
                        t)  # 4K -> 4 Ka, 4K60 -> 4 Ka 60
    harfler = [c for c in t if c.isalpha()]
    if harfler and sum(c.isupper() for c in harfler) > len(harfler) / 2:
        return t  # tamamı büyük harf metin: kelimeler kısaltma değil

    def degis(m):
        k = m.group(1)
        if k in _OZEL_OKUNUS:
            return _OZEL_OKUNUS[k]
        unlu = any(c in "AEIİOÖUÜ" for c in k)
        roma = _ROMA.match(k) or (k in "IVX" and t[m.end():m.end() + 1] == ".")  # II. / V. Karl
        if roma or len(k) > 5:
            return k
        if unlu and k not in UNLULU_KISALTMALAR:
            return k   # ÇOK, BEN, NE, NATO: kelime olarak okunur (tek ünlü harf zaten kendi adıyla okunur)
        return _harfle(k)
    return _KISALTMA.sub(degis, t)


_AYLAR = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"]
# Büyük harften önceki "1." cümle sonu da olabilir ("Yaşım 25. Sonra"). Sıra sayısı sayılması için ya metnin başında
# olmalı ya da ardından yalnız sıra sayısıyla anılan bir ad gelmeli.
_SIRALI_AD = (r"(?:Dünya|Haçlı|Yüzyıl|Yüzyılın|Cumhurbaşkanı|Ordu|Kolordu|Tümen|Alay|Filo|Lig|Bölüm|Sezon|Cadde|Sokak|"
              r"Abdülhami[dt]|Abdülmeci[dt]|Ahme[dt]|Bayezi[dt]|Beyazı[dt]|İbrahim|Mahmu[dt]|Mehme[dt]|Mura[dt]|Mustafa|Osman|Selim|"
              r"Süleyman|Kılıçarslan|Keykuba[dt]|Alexander|Aleksandr|Charles|Edward|Elizabeth|Friedrich|George|Henry|James|Karl|"
              r"Katerina|Leopold|Louis|Napol[ey]on|Nikolay?|Petro|Philip|Pius|Ramses|Richard|Wilhelm|William)\b")


_BIRIM = {"km/sa": "kilometre", "km/h": "kilometre", "km/s": "kilometre", "m/s": "metre", "km²": "kilometrekare", "m²": "metrekare", "m³": "metreküp", "km": "kilometre",
          "cm": "santimetre", "mm": "milimetre", "m": "metre", "kg": "kilogram", "gr": "gram", "g": "gram", "mg": "miligram",
          "ml": "mililitre", "lt": "litre", "L": "litre", "sn": "saniye", "dk": "dakika", "x": "kat",
          "°C": "derece", "° C": "derece", "°F": "fahrenhayt", "°": "derece", "$": "dolar", "€": "avro", "₺": "lira", "£": "sterlin"}
_SAYI = r"\d+(?:[.,]\d+)*"
_BIRIMLI = re.compile(rf"({_SAYI})\s?({'|'.join(sorted(map(re.escape, _BIRIM), key=len, reverse=True))})(?![\w²³/])(?:'([a-zçğıöşü]+))?")
_PARA_ONDE = re.compile(rf"([$€₺£])\s?({_SAYI}(?:\s(?:bin|milyon|milyar|trilyon)\b)?)(?:'([a-zçğıöşü]+))?")


def _uyumlu(kelime: str, ek: str | None) -> str:
    """Ek, simgenin okunuşuna uyar: ₺'ye -> liraya. Sondaki -ki değişmez."""
    if not ek:
        return kelime
    genis, dar = {"a": "aı", "ı": "aı", "o": "au", "u": "au", "e": "ei", "i": "ei", "ö": "eü", "ü": "eü"}[
        next(c for c in reversed(kelime) if c in "aeıioöuü")]
    govde, ki = (ek[:-2], "ki") if ek.endswith("ki") else (ek, "")
    return kelime + "".join(genis if c in "ae" else dar if c in "ıiuü" else c for c in govde) + ki


def birimleri_oku(t: str) -> str:
    """5 km'lik -> 5 kilometrelik, -40°C -> -40 derece, $5 milyon -> 5 milyon dolar, 8 TL'ye -> 8 liraya."""
    t = re.sub(r"(?:(?<=\d)\s?|\b)TL\b(?:'([a-zçğıöşü]+))?", lambda m: (" " if m.start() and t[m.start() - 1].isdigit() else "") + _uyumlu("lira", m[1]), t)
    t = _PARA_ONDE.sub(lambda m: f"{m[2]} {_uyumlu(_BIRIM[m[1]], m[3])}", t)
    return _BIRIMLI.sub(lambda m: {"s": "saniyede "}.get(m[2].partition("/")[2], "saatte " if "/" in m[2] else "")
                        + f"{m[1]} {_uyumlu(_BIRIM[m[2]], m[3])}", t)


def _tarih(gun: str, ay: str, yil: str, asil: str) -> str:
    return f"{int(gun)} {_AYLAR[int(ay) - 1]} {yil}" if 1 <= int(gun) <= 31 and 1 <= int(ay) <= 12 else asil


def _aralik(m) -> str:
    """3-5 -> 3 ila 5; skor ve kalıp (2-1, 7-24) yan yana okunur."""
    a, b = (float(x.replace(",", ".")) for x in m.groups())
    return f"{m[1]} {'ila ' if a < b and (a, b) != (7, 24) else ''}{m[2]}"


# Noktalı kısaltma söylenen sözüne açılır. Cümle sonundaki "vb." noktasını korur.
_NOKTALI = [(re.compile(d), y) for d, y in (
    (r"\bM\.?\s?Ö\.?(?=\s*\d)", "milattan önce"), (r"\bM\.?\s?S\.?(?=\s*\d)", "milattan sonra"), (r"\bT\.\s?C\.(?!\w)", "Türkiye Cumhuriyeti"),
    (r"\bDr\.(?=\s|$)", "Doktor"), (r"\bProf\.(?=\s|$)", "Profesör"), (r"\bDoç\.(?=\s|$)", "Doçent"), (r"\bHz\.(?=\s|$)", "Hazreti"),
    (rf"\bAv\.(?=\s+[{_BUYUK_HARF}])", "Avukat"), (rf"\bSn\.(?=\s+[{_BUYUK_HARF}])", "Sayın"),
    (r"(?<=\d\. )yy(?:\.(?=\s+[a-zçğıöşü]))?(?!\w)'?", "yüzyıl"),
    (r"\bvb\.(?=\s+[a-zçğıöşü])", "ve benzeri"), (r"\bvb\b", "ve benzeri"), (r"\bvs\.(?=\s+[a-zçğıöşü])", "vesaire"), (r"\bvs\b", "vesaire"))]
_ROMA_SAYI = re.compile(rf"(?<![\w'.])(?:(?=[IVXL]{{2,}}\.)(X{{0,3}}(?:IX|IV|V?I{{0,3}})|XL(?:IX|IV|V?I{{0,3}}))\.(?=\s+\w)|([IVX])\.(?=\s+(?:yüzyıl|{_SIRALI_AD})))")


def _roma_oku(m) -> str:
    """II. Mehmet -> ikinci Mehmet, XX. yüzyıl -> yirminci yüzyıl."""
    d = [{"I": 1, "V": 5, "X": 10, "L": 50}[h] for h in m[1] or m[2]]
    return sira_yaz(sum(-a if a < b else a for a, b in zip(d, [*d[1:], 0])))


def _ekle(sayi: str, ek: str) -> str:
    """Sayıya ek: dört + ü -> dördü (ünlüden önce yumuşar)."""
    return (sayi[:-1] + "d" if sayi.endswith("dört") and ek[:1] in tuple("aeıioöuü") else sayi) + ek


def _harfi(h: str) -> str:
    """Türkçede büyüğü küçüğü bir: i/İ, ı/I ("New York", "NEW YORK")."""
    es = {"i": "iİI", "İ": "iİI", "I": "ıIi", "ı": "ıI"}.get(h) or {h, h.lower(), h.upper()}
    return "(?:" + "|".join(map(re.escape, sorted(es))) + ")"


def okunuslari_uygula(t: str) -> str:
    """Mert'in okunuş defteri (bot /telaffuz): MERT_OKUNUS = [[yazılışı, okunuşu]]. Kesmeli ek kalır (Shakespeare'in -> Şekspir'in);
    beş harften uzun kelimeye bitişik küçük harfli ek de (pizzayı -> pitsayı). Uzun yazılış önce: "New York" "York"tan."""
    try:
        defter = [(str(a), str(b)) for a, b in json.loads(os.environ.get("MERT_OKUNUS") or "[]") if a and b]
    except (ValueError, TypeError):
        return t
    if not defter:
        return t
    defter.sort(key=lambda x: -len(x[0]))
    ekli, eksiz = r"(?=[a-zçğıöşü]{0,6}(?!\w))", r"(?!\w)"
    desen = "|".join("(" + "".join(map(_harfi, a)) + ")" + (ekli if len(a) >= 5 else eksiz) for a, _ in defter)
    return re.sub(rf"(?<!\w)(?:{desen})", lambda m: defter[m.lastindex - 1][1], t)


def metni_hazirla(t: str) -> str:
    """Rakamları Türkçe okunuşa çevirir; sayıya bitişik ek korunur: 2026'da -> iki bin yirmi altıda."""
    t = okunuslari_uygula(t.replace("\u2019", "'"))
    t = _ROMA_SAYI.sub(_roma_oku, t)
    for desen, okunus in _NOKTALI:
        t = desen.sub(okunus, t)
    t = re.sub(r"(?<![\d./])(\d{1,2})([./])(\d{1,2})\2(\d{4})(?!\d)", lambda m: _tarih(m[1], m[3], m[4], m[0]), t)   # 22.12.2026
    t = re.sub(r"(?<![\d-])(\d{4})-(\d{2})-(\d{2})(?![\d-])", lambda m: _tarih(m[3], m[2], m[1], m[0]), t)          # 2026-12-22
    t = birimleri_oku(t)
    t = re.sub(rf"(?<!\w)([{_BUYUK_HARF}]{{1,3}})(?=\d)", r"\1 ", t)       # A4 -> A 4
    t = kisaltmalari_oku(t)
    t = re.sub(r"%\s?(\d+(?:[.,]\d+)?)", r"yüzde \1", t)            # %20 -> yüzde 20
    t = re.sub(r"(\d+(?:[.,]\d+)?)\s?%", r"yüzde \1", t)            # 20% -> yüzde 20
    t = re.sub(r"\b(\d{1,3}(?:\.\d{3})+)\b", lambda m: m.group(1).replace(".", ""), t)  # 1.250 -> 1250

    t = re.sub(r"(?<![\d.,-])(\d+(?:[.,]\d+)?)\s?[-–]\s?(\d+(?:[.,]\d+)?)(?![\d-])", _aralik, t)
    t = re.sub(rf"(?<=\d) ila (?={_SAYI}(?:\s\w+)?\saras)", " ile ", t)     # 1914 ile 1918 (yılları) arasında
    t = re.sub(r"(?<![\d/])(\d+)/(\d+)(?![\d/])", lambda m: f"{m[1]} {'' if m[0] == '7/24' else 'bölü '}{m[2]}", t)
    t = re.sub(r"(?<![\w'.,)-])[-−](?=\d|yüzde \d)", "eksi ", t)
    t = re.sub(r"(?<=\w)[-–](?=\d)", " ", t)                        # Apollo-11, telefon

    def ondalik(m):
        kes = m.group(2)
        kes_yazi = " ".join(["sıfır"] * (len(kes) - len(kes.lstrip("0")))) + " " + (sayi_yaz(int(kes)) if kes.strip("0") else "")
        return f"{sayi_yaz(int(m.group(1)))} virgül {_ekle(kes_yazi.strip() or 'sıfır', m.group(3) or '')}"
    def saat(m):  # 9:05 -> 9 sıfır 5 ; sondaki (?!\d): bitişik ek ("14:30da") de yakalansın
        dk = m.group(3)
        if dk == "00" and int(m.group(2)):          # 10:00'da -> onda
            return f"{m.group(1) or ''}{m.group(2)}"
        return f"{m.group(1) or ''}{m.group(2)} {'sıfır ' if dk[0] == '0' and dk != '00' else ''}{int(dk)}"
    t = re.sub(r"()\b(\d{1,2}):(\d{2})(?!\d)", saat, t)                    # 14:30 -> on dört otuz
    t = re.sub(r"(?i)\b(saat\s+)(\d{1,2})\.(\d{2})(?!\d)", saat, t)      # "saat 14.30" ondalık değil
    t = re.sub(r"(\d+)[,.](\d+)(?:'?([a-zçğıöşü]+))?", ondalik, t)                       # 3,5 / 3.5 -> üç virgül beş
    # Sıra sayısı: "2. oldu" -> "ikinci oldu" (nokta + küçük harfle devam eden kelime; cümle sonu değil)
    t = re.sub(r"\b(\d+)\.(?=\s+[a-zçğıöşü])", lambda m: sira_yaz(int(m.group(1))), t)
    t = re.sub(rf"(?:^|(?<=\s))(\d{{1,3}})\.(?=\s+{_SIRALI_AD})|^(\d{{1,3}})\.(?=\s+[{_BUYUK_HARF}])",
               lambda m: sira_yaz(int(m[1] or m[2])), t)
    t = re.sub(r"(\d+)'?([a-zçğıöşü]*)", lambda m: _ekle(sayi_yaz(int(m.group(1))), m.group(2)), t)
    return re.sub(r"[ \t]+", " ", t).strip()


def parcala(t: str, sinir: int = 250):
    """Metni cümle sınırlarından ~250 karakterlik parçalara böler (uzun metinde kayma olmasın)."""
    cumleler = re.split(r"(?<=[.!?…])\s+|\n+", t)
    parcalar, simdiki = [], ""
    for c in (c.strip() for c in cumleler):
        if not c:
            continue
        while len(c) > sinir:                      # çok uzun cümleyi virgülden böl
            kes = c.rfind(",", 0, sinir)
            kes = kes if kes > 40 else c.rfind(" ", 0, sinir)
            if kes > 0:
                if simdiki:
                    parcalar.append(simdiki); simdiki = ""
                parcalar.append(c[:kes + 1].strip()); c = c[kes + 1:].strip()
            else:
                # Virgül/boşluk yok: tam sinir noktasından kes (off-by-one önle)
                if simdiki:
                    parcalar.append(simdiki); simdiki = ""
                parcalar.append(c[:sinir].strip()); c = c[sinir:].strip()
        if len(simdiki) + len(c) + 1 <= sinir:
            simdiki = (simdiki + " " + c).strip()
        else:
            parcalar.append(simdiki); simdiki = c
    if simdiki:
        parcalar.append(simdiki)
    return [p for p in parcalar if p]


# ---------------------------------------------------------------------------
# Referans sesi hazırlama
# ---------------------------------------------------------------------------
def _yukle(yol):
    import librosa
    try:
        y, _ = librosa.load(yol, sr=REF_SR, mono=True)
        return y
    except Exception:
        # m4a/opus gibi biçimler için ffmpeg ile wav'a çevir
        gecici = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", yol, "-ac", "1", "-ar", str(REF_SR), gecici], check=True)
        y, _ = librosa.load(gecici, sr=REF_SR, mono=True)
        os.unlink(gecici)
        return y


def referansi_hazirla(yol, cikti):
    """Mono 16 kHz, sessizlik kırpılmış, -20 dBFS; uzunsa en temiz 20 sn'lik pencere."""
    import librosa
    import soundfile as sf
    y = _yukle(yol)
    kirpma = float(np.mean(np.abs(y) > 0.99))
    y, _ = librosa.effects.trim(y, top_db=35)
    sure = len(y) / REF_SR

    hop = REF_SR // 100                                   # 10 ms kareler
    rms = librosa.feature.rms(y=y, frame_length=hop * 4, hop_length=hop)[0] + 1e-8
    db = 20 * np.log10(rms)
    gurultu, konusma = np.percentile(db, 10), np.percentile(db, 95)
    snr = konusma - gurultu

    if sure > REF_MAX:                                    # en temiz 20 sn'yi seç
        pencere = int(REF_IDEAL * 100)
        # Konuşma = gürültü tabanından yüksek VE düz spektrumlu olmayan (hışırtı/uğultu değil) kareler
        duzluk = librosa.feature.spectral_flatness(y=y, n_fft=hop * 4, hop_length=hop)[0][:len(db)]
        aktif = ((db > gurultu + 15) & (duzluk < 0.25)).astype(float)
        puan = np.convolve(aktif, np.ones(pencere), "valid")
        bas = int(np.argmax(puan)) * hop
        y = y[bas:bas + int(REF_IDEAL * REF_SR)]
        print(f"[i] Kayıt {sure:.0f} sn; en temiz {REF_IDEAL:.0f} sn'lik bölüm seçildi ({bas / REF_SR:.0f}. saniyeden).")
        sure = REF_IDEAL

    hedef = 10 ** (-20 / 20)
    y = y * (hedef / (np.sqrt(np.mean(y ** 2)) + 1e-8))
    y = np.clip(y, -0.98, 0.98)

    if sure < 3:
        raise SystemExit(f"[x] Kayıt çok kısa ({sure:.1f} sn). En az 5, ideali 20-30 sn temiz konuşma kaydedin.")
    if sure < REF_MIN:
        uyar(f"Kayıt kısa ({sure:.1f} sn). Benzerlik 20-30 sn'de belirgin artar.")
    elif sure < 15:
        uyar(f"Kayıt {sure:.0f} sn. Çalışır; 20-30 sn olursa ses daha çok size benzer.")
    if snr < 15:
        uyar(f"Arka plan gürültüsü yüksek görünüyor (~{snr:.0f} dB). Sessiz odada, mikrofona yakın tekrar kaydetmek kaliteyi çok artırır (ya da --temizle).")
    if kirpma > 0.001:
        uyar("Kayıtta patlama/kırpılma var. Mikrofon sesini biraz kısıp tekrar kaydedin.")

    os.makedirs(os.path.dirname(cikti) or ".", exist_ok=True)
    sf.write(cikti, y, REF_SR)
    print(f"[✓] Referans hazır: {cikti} ({sure:.1f} sn)")
    return cikti


# ---------------------------------------------------------------------------
# Motorlar
# ---------------------------------------------------------------------------
def _voxcpm_var():
    try:
        import voxcpm  # noqa: F401
        return True
    except ImportError:
        return False


def voxcpm_uret(motor, parcalar, ref, a):
    from voxcpm import VoxCPM
    model = VoxCPM.from_pretrained(hf_model_id=MOTORLAR[motor], load_denoiser=a.temizle, optimize=a.derle)
    sr = model.tts_model.sample_rate
    adim = a.adim or (16 if motor == "trendyol" else 10)
    cfg = a.cfg if a.cfg is not None else 2.0
    sesler, ara = [], np.zeros(int(sr * a.ara), dtype=np.float32)
    ref_metin = a.ref_metin
    tasarim = getattr(a, "_tasarim_profili", None)
    if tasarim is not None:     # profil tasarım referansı: bir kez üret, kapıdan geçerse kilitle, klonla
        try:
            ref = sp.tasarim_referansi_uret(model, tasarim, SES_KLASORU, sr)
            ref_metin = ref_metin or sp.tasarim_metni(ref)
        except sp.TasarimReddedildi as e:
            uyar(f"{e}. Güvenilir 'ref' yöntemine düşülüyor.")
            ref = sp.ref_referansi(tasarim, SES_KLASORU)
    for i, p in enumerate(parcalar, 1):
        print(f"[{motor}] {i}/{len(parcalar)}: {p[:70]}{'…' if len(p) > 70 else ''}")
        kw = dict(text=f"({a.stil}){p}" if a.stil else p, cfg_value=cfg, inference_timesteps=adim,
                  denoise=a.temizle and bool(ref), retry_badcase=True)
        if ref:
            # Her parça orijinal referansa bağlanır (zincirleme yapılmaz: ses kaymasın)
            kw["reference_wav_path"] = ref
            if ref_metin:   # "tam klon": kısa (5-12 sn) referansta en yüksek benzerlik
                kw.update(prompt_wav_path=ref, prompt_text=ref_metin)
        sesler += [model.generate(**kw).astype(np.float32), ara]
    if getattr(a, "dogal", False):
        return sp.dogal_birlestir(sesler[::2], parcalar, sr, a.ara), sr
    return np.concatenate(sesler[:-1]), sr


def chatterbox_uret(parcalar, ref, a):
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    m = ChatterboxMultilingualTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")
    cfg = a.cfg if a.cfg is not None else 0.5
    sesler, ara = [], np.zeros(int(m.sr * a.ara), dtype=np.float32)
    for i, p in enumerate(parcalar, 1):
        print(f"[chatterbox] {i}/{len(parcalar)}: {p[:70]}{'…' if len(p) > 70 else ''}")
        wav = m.generate(p, language_id=a.lang, audio_prompt_path=ref, exaggeration=a.exaggeration, cfg_weight=cfg)
        sesler += [wav.squeeze(0).cpu().numpy().astype(np.float32), ara]
    if getattr(a, "dogal", False):
        return sp.dogal_birlestir(sesler[::2], parcalar, m.sr, a.ara), m.sr
    return np.concatenate(sesler[:-1]), m.sr


def uret(motor, parcalar, ref, cikti, a):
    import soundfile as sf
    t0 = time.time()
    if motor == "chatterbox":
        wav, sr = chatterbox_uret(parcalar, ref, a)
    else:
        wav, sr = voxcpm_uret(motor, parcalar, ref, a)
    profil = getattr(a, "_profil", None)
    if profil is not None and profil.dsp:
        wav = sp.son_islem(profil, wav, sr)
    tepe = float(np.max(np.abs(wav))) or 1.0
    if tepe > 0.95:
        wav = wav * (0.95 / tepe)
    os.makedirs(os.path.dirname(cikti) or ".", exist_ok=True)
    sf.write(cikti, wav, sr)
    print(f"[✓] Ses hazır ({motor}, {len(wav) / sr:.1f} sn, {time.time() - t0:.0f} sn sürdü): {cikti}")


def _diger_ortamda_calistir(motor):
    """Bu Python'da motor yoksa betiği doğru ortamda yeniden başlatır (seslendir hep aynı komut kalsın)."""
    hedef = VOXCPM_PY if motor in MOTORLAR else f"{W}/envs/tts/bin/python"
    if os.environ.get("SESLENDIR_YENIDEN") or not os.path.exists(hedef):
        kur = "ses_kurulum.sh" if motor in MOTORLAR else "kurulum.sh"
        raise SystemExit(f"[x] '{motor}' motoru kurulu değil. Kurmak için: bash {W}/video/{kur}")
    os.environ["SESLENDIR_YENIDEN"] = "1"          # sonsuz döngüye karşı
    os.execv(hedef, [hedef, os.path.abspath(__file__)] + sys.argv[1:])


def main():
    p = argparse.ArgumentParser(description="Türkçe seslendirme ve kendi sesinizle klonlama")
    k = p.add_mutually_exclusive_group()
    k.add_argument("--ref", help="Sizin ses kaydınız (wav/mp3/m4a/ogg). İdeal: 20-30 sn, sessiz oda, tek kişi")
    k.add_argument("--ses", help=f"--kaydet ile saklanmış ses adı ({SES_KLASORU}) ya da hazır bir .wav yolu")
    p.add_argument("--kaydet", help="Hazırlanan referansı bu adla saklar; sonra --ses ADI ile kullanılır")
    m = p.add_mutually_exclusive_group()
    m.add_argument("--text", help="Seslendirilecek metin")
    m.add_argument("--metin-dosyasi", help="Uzun metin için .txt (UTF-8)")
    p.add_argument("--out", default="outputs/ses.wav")
    p.add_argument("--motor", choices=["oto", "voxcpm2", "trendyol", "chatterbox"], default="oto",
                   help="oto: referans varsa voxcpm2 (kuruluysa), yoksa chatterbox")
    p.add_argument("--karsilastir", action="store_true", help="Üç motorla da üretir: <out>_voxcpm2.wav, _trendyol, _chatterbox")
    p.add_argument("--ref-metin", help="Referansta söylediğiniz cümlenin birebir yazısı (VoxCPM 'tam klon'; 5-12 sn referansta)")
    p.add_argument("--stil", help="VoxCPM konuşma tarzı, ör. 'biraz hızlı, neşeli' ya da 'sakin belgesel anlatıcısı'")
    p.add_argument("--lang", default="tr", help="Chatterbox dil kodu; VoxCPM dili metinden kendisi anlar")
    p.add_argument("--exaggeration", type=float, default=0.5, help="Chatterbox duygu yoğunluğu")
    p.add_argument("--cfg", type=float, default=None, help="Varsayılan: chatterbox 0.5, voxcpm 2.0 (1.5 daha doğal; 2.5+ önerilmez)")
    p.add_argument("--adim", type=int, default=0, help="VoxCPM difüzyon adımı (varsayılan voxcpm2=10, trendyol=16)")
    p.add_argument("--ara", type=float, default=None, help="Parçalar arası sessizlik (sn, varsayılan 0.25)")
    p.add_argument("--profil", help="Ses profili (ince/kalın, akıcı, huzurlu, ASMR): "
                   + (", ".join(sp.PROFILLER) if sp else "(ses_profilleri.py yok)")
                   + ". Verilmezse bugünkü ses birebir aynı kalır")
    p.add_argument("--dogal", action="store_true",
                   help="Parça sınırlarını kırp+yumuşat, noktalamaya göre ara koy (profillerde hep açık)")
    p.add_argument("--profil-yontem", choices=("ref", "tasarim"), default=None,
                   help="ref: mevcut erkek/kadin referansı (+perde); tasarim: VoxCPM2 tarifinden kilitli referans")
    p.add_argument("--temizle", action="store_true", help="VoxCPM: referanstaki gürültüyü yapay zekayla temizler")
    p.add_argument("--derle", action="store_true", help="VoxCPM torch.compile: ilk açılış yavaş, uzun işlerde hızlı")
    p.add_argument("--ham-metin", action="store_true", help="Rakamları yazıya çevirmeyi kapatır")
    a = p.parse_args()

    if a.kaydet and not a.ref:
        p.error("--kaydet için --ref ile bir kayıt verin")
    if not (a.text or a.metin_dosyasi or a.kaydet):
        p.error("--text veya --metin-dosyasi verin")
    if (a.profil or a.dogal) and sp is None:
        p.error("--profil için ses_profilleri.py tts.py ile aynı klasörde olmalı")
    try:
        profil = sp.profil_al(a.profil) if sp else None
    except ValueError as e:
        p.error(str(e))
    if profil is not None and (a.ref or a.kaydet):
        p.error("--profil kendi referansını seçer; --ref/--kaydet ile birlikte verilmez")
    a._profil, a._tasarim_profili = profil, None

    klon = bool(a.ref or a.ses or profil)
    if a.karsilastir:
        motorlar = ["voxcpm2", "trendyol", "chatterbox"]
    elif a.motor == "oto":
        motorlar = ["voxcpm2" if klon and (_voxcpm_var() or os.path.exists(VOXCPM_PY)) else "chatterbox"]
    else:
        motorlar = [a.motor]

    # Tek motor isteniyorsa ve bu Python'da yoksa, doğru ortamda yeniden başlat
    if len(motorlar) == 1 and not (a.kaydet and not (a.text or a.metin_dosyasi)):
        tek = motorlar[0]
        var = _voxcpm_var() if tek in MOTORLAR else _chatterbox_var()
        if not var:
            sys.argv = [sys.argv[0]] + [x for x in sys.argv[1:]] + (["--motor", tek] if a.motor == "oto" else [])
            _diger_ortamda_calistir(tek)

    ref = None
    if a.ses and profil is None:
        ref = a.ses if a.ses.endswith(".wav") and os.path.exists(a.ses) else os.path.join(SES_KLASORU, a.ses + ".wav")
        if not os.path.exists(ref):
            mevcut = sorted(f[:-4] for f in os.listdir(SES_KLASORU) if f.endswith(".wav")) if os.path.isdir(SES_KLASORU) else []
            raise SystemExit(f"[x] '{a.ses}' adlı ses yok. Kayıtlı sesler: {', '.join(mevcut) or '(hiç yok)'}")
    elif a.ref:
        hedef = os.path.join(SES_KLASORU, a.kaydet + ".wav") if a.kaydet else tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        ref = referansi_hazirla(a.ref, hedef)
        if a.kaydet:
            print(f"[✓] Sesiniz '{a.kaydet}' adıyla kaydedildi. Kullanım: seslendir --ses {a.kaydet} --text \"...\"")
    if profil is not None:
        ref, a.stil = profil_uygula(profil, a)
    if a.ara is None:
        a.ara = 0.25
    if not (a.text or a.metin_dosyasi):
        return

    metin = open(a.metin_dosyasi, encoding="utf-8").read() if a.metin_dosyasi else a.text
    if a.lang == "tr" and not a.ham_metin:
        metin = metni_hazirla(metin)
    parcalar = parcala(metin)
    if not parcalar:
        raise SystemExit("[x] Metin boş.")

    if len(motorlar) == 1:
        uret(motorlar[0], parcalar, ref, a.out, a)
        return
    # Karşılaştırma: her motor kendi ortamında ayrı süreçte çalışır
    kok, uz = os.path.splitext(a.out)
    for motor in motorlar:
        py = VOXCPM_PY if motor in MOTORLAR else f"{W}/envs/tts/bin/python"
        arg = [x for x in sys.argv[1:] if x not in ("--karsilastir",)]
        arg = _arg_degistir(arg, {"--out": f"{kok}_{motor}{uz or '.wav'}", "--motor": motor})
        if a.ref:   # referansı bir kez hazırladık; tekrar işlenmesin
            arg = _arg_sil(_arg_sil(arg, "--ref"), "--kaydet") + ["--ses", ref]
        if not os.path.exists(py):
            uyar(f"{motor} atlandı: ortam kurulu değil ({py})"); continue
        r = subprocess.run([py, os.path.abspath(__file__)] + arg)
        if r.returncode:
            uyar(f"{motor} başarısız oldu (çıkış kodu {r.returncode})")


def profil_uygula(profil, a):
    """Profili argümanlara işler: referans yolu + stil; cfg/adım/ara yalnız kullanıcı vermediyse.
    --ses verilmişse (sunucu 'voice' referansı) profil tabanı yerine geçmez: profil sesi tanımlar."""
    if a.ses:
        uyar(f"--profil {profil.ad} verildi; --ses {a.ses} yok sayılıyor (profil kendi referansını kullanır)")
    if a.cfg is None and profil.cfg is not None:
        a.cfg = profil.cfg
    if not a.adim and profil.adim:
        a.adim = profil.adim
    if a.ara is None and profil.ara is not None:
        a.ara = profil.ara
    a.dogal = a.dogal or profil.dogal
    yontem = a.profil_yontem or profil.yontem
    stil = sp.stil_birlestir(profil, a.stil)
    if yontem == "tasarim":
        yol = sp.tasarim_yolu(profil, SES_KLASORU)
        if sp.tasarim_onbellek_gecerli(yol, profil):
            if not a.ref_metin:
                a.ref_metin = sp.tasarim_metni(yol)
            return yol, stil
        a._tasarim_profili = profil       # model yüklenince voxcpm_uret üretip kilitler
        return None, stil
    try:
        return sp.ref_referansi(profil, SES_KLASORU), stil
    except FileNotFoundError as e:
        raise SystemExit(f"[x] {e}. Mevcut erkek/kadin referansını {SES_KLASORU} altına koyun "
                         f"ya da --profil-yontem tasarim kullanın.")


def _chatterbox_var():
    try:
        import chatterbox  # noqa: F401
        return True
    except ImportError:
        return False


def _arg_sil(arg, ad):
    out, i = [], 0
    while i < len(arg):
        if arg[i] == ad:
            i += 2; continue
        if arg[i].startswith(ad + "="):
            i += 1; continue
        out.append(arg[i]); i += 1
    return out


def _arg_degistir(arg, degerler):
    for ad, v in degerler.items():
        arg = _arg_sil(arg, ad) + [ad, v]
    return arg


if __name__ == "__main__":
    main()
