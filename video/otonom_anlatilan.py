"""Anlatıcının söz ettiği ses. "Bekçi her gece aynı sesi takip ediyordu" denirken hiçbir şey duyulmuyordu: sır bir sesti, izleyen onu yalnız
duyduğunu hayal ediyordu. Kaynağı belli olan ses, söylendiği cümlenin hemen ardında gerçek kayıtla duyulur.

Üç kanıt birden gerekir, biri eksikse sessiz kalınır (yanlış ses, sessizlikten kötüdür):
1. cümle bir sesten söz eder ve kaynağını söyler ("kedinin çığlığı", "havlama", "metalik sesler"); kaynağı söylemeyen "garip bir ses" ancak film
   sonra açıklarsa duyulur ("... sadece aç bir kedinin çığlığıydı", "... küçük bir köpekti"),
2. o kaynak filmin görüntü metninde de vardır ("kedi gibi sessiz" benzetmesi kedi değildir),
3. sözün ardında sesin duyulacağı kadar boşluk vardır: anlatımın üstüne binmez.

Yalnız Türkçe okumada çalışır. Kayıtlar video/ortam/olay'dadır, miks otonom_olay.iz ile yapılır."""
from __future__ import annotations

import json
import re
from pathlib import Path

EN_AZ_BOSLUK, ARDINDAN = 0.4, 0.06      # sözün ardındaki en kısa boşluk ve sesin söze uzaklığı (sn)
DUZEY_DB = 3.0                          # öteki olay seslerine göre: hikâyenin sözünü ettiği ses müziğin altında kalmaz

# Kaynak başına: Türkçe adı, tek başına yeten kendi sesi, filmin İngilizce metnindeki karşılığı
_KAYNAK = {
    "kedi": (r"kedi(?!r\b)\w*", r"miyav(?!lama[dyz]|lamıyor)\w*", r"(?<!big )(?<!wild )\b(?:cats?|kittens?|tabby)\b"),
    "kopek": (r"köpe[kğ](?! ?bal[ıi])\w*", r"havl(?:a(?!ma[dyz]|mıyor)|ıyor)\w*", r"(?<!robot )(?<!toy )(?<!stuffed )\b(?:dogs?|pupp(?:y|ies)|hounds?)\b"),
    "yavru_kus": (r"(?:kuş yavru|yavru kuş|minik kuş|küçük kuş|civciv)\w*", r"(?<!cıvıl )cıvıl(?! cıvıl)\w*", r"\b(?:birds?|chicks?|nestlings?|fledglings?|sparrows?|swallows?)\b"),
    "can": (r"(?:kilise |kule )?çan(?:ı|ın|ının|lar|ları|ların|larının)?", r"çan(?:lar|ı|ları)? (?:\w+ ){0,3}(?:çal(?!ış|ın)|vur)\w*",
            r"\bbell ?tower\b|\bbelfry\b|\b(?:church|cathedral|monastery|tower|temple|bronze|giant|huge|massive|great) (?:[\w-]+ )?bells?\b"),
    "metal": (r"metal(?:in|ik)?|demir(?:in)?", r"tangırtı\w*|şangırtı\w*|metalik (?:\w+ )?(?:ses|yankı)\w*",
              r"\b(?:metal\w*|iron|steel|brass|copper|tin)\b"),
}
_KAYNAK = {ad: tuple(re.compile(rf"\b(?:{d})\b" if i < 2 else d, re.I) for i, d in enumerate(uc)) for ad, uc in _KAYNAK.items()}
_YAVRU = re.compile(r"\b(?:yavru|küçük|minik|minicik|ufak|ufacık|bebek)\b[\w\s]{0,20}\bköpe[kğ]|\bköpek yavru|\benik|\bpupp(?:y|ies)\b|\b(?:small|tiny|little) (?:[\w-]+ ){0,2}dogs?\b", re.I)
_SES = r"(?:ses(?:i|e|in|ini|inin|ler|leri|lerin|lerini|ten|iydi|leriydi)?|çığlı(?:k|ğı|ğını|ğıydı|kla|klar|kları|klarını|klarıydı)|inilti(?:si|sini|siydi|yi|ler|leri|lerini)?)"
_SOZU = re.compile(rf"\b{_SES}\b", re.I)
# Duyulmayan, olmayan ve insanın kendi konuşan sesi; "ses" sözünün geçtiği ama ses olmayan deyimler
_YOK = re.compile(r"\bsessiz(?!li[kğ]\w* (?:boz|böl|yırt|del))\w*|\bhiç(?:bir)? ses|\bses(?:i|ini)? (?:bile |hiç )?(?:çık|yok|kes|kıs|yüksel|duyulma|gelme|duyur|titre|soluk)\w*|\bduy(?:a|ul)?m(?:a(?!k|sı|y[ıi])|[ıiuü]yor|az|ed)\w*|\biç ses\w*"
                  r"|\b(?:yüksek|alçak|kısık|titrek|kendi|insan|robot) ses\w*|\bses(?: tonu| kayd| getir|ini duy(?!du))\w*|\bvicdan\w*|\bkalbi\w* ses|\b(?:oyuncak|gibi|sanki|adeta)\b|\bhırsız\w*", re.I)
# "Rüzgârın sesi", "çocuğun çığlığı": kaynağı başkası olan ses. "Bir canlının çığlığı" kimin olduğunu söylemez
_BASKASI = re.compile(rf"\b(?!canlının|şeyin|yaratığın|hayvanın)\w+(?:n[ıiuü]n|[^\Wn][ıiuü]n)\s+(?!içi|altı|üstü|arka|ardı|deri)(?:\w+\s+)?{_SES}\b", re.I)
_DUYULAN = re.compile(r"\b(?:garip|tuhaf|gizemli|ince|derin|boğuk|aynı|bir|o|bu|korkunç|metalik|esrarengiz|uzak)\b", re.I)
_IDI = r"(?:[dt][ıiuü]r?|m[ıiuü]ş)[.!?…]*$"
_VARDI = r"(?:varmış|vardı|çıktı|(?:bekli|yatı|duru|oturu|saklanı|ağlı|inli|üşü|titri)yordu)[.!?…]*$"


def _kucuk(s: str) -> str:
    return s.replace("İ", "i").replace("I", "ı").lower()


def _aciklar(tur: str, cumle: str) -> bool:
    """Cümle kaynağı açıklıyor mu: "küçük bir köpekti", "bir kuş yavrusu varmış". "Köpeği onu kurtardı" açıklamaz."""
    if re.search(r"\bne (?:de|bir)\b", cumle):
        return False
    return any(re.match(_VARDI, cumle[m.end():].strip()) or not cumle[m.end():].strip(".!?… ") and re.search(_IDI, m[0]) for m in _KAYNAK[tur][0].finditer(cumle))


def _acik(cumle: str) -> str | None:
    """Kaynağını kendisi söyleyen ses: kendi sesi ("miyavladı"), "kedinin çığlığı", "köpek sesi"."""
    for tur, (ad, kendi, _) in _KAYNAK.items():
        # "Köpek bir ses duydu" köpeğin sesi değildir: tamlama ister ("köpeğin sesi", "bir köpek sesi", "çan sesi")
        if kendi.search(cumle) or any(re.search(r"n[ıiuü]n$", m[0]) and re.match(rf"\s+(?:\w+\s+)?{_SES}\b", cumle[m.end():])
                                      or (tur in ("can", "metal") or re.search(r"\bbir (?:\w+ )?$", cumle[:m.start()])) and re.match(r"\s+(?:ses|çığlı[kğ])(?:i|leri|ı|ları)", cumle[m.end():])
                                      for m in ad.finditer(cumle)):
            return tur
    return None


def turler(satirlar: list[str], film: str) -> list[str | None]:
    """Satır başına, ardında duyulacak ses. film: görüntü metinlerinin tamamı."""
    metin = [_kucuk(s or "") for s in satirlar]
    var = {tur for tur, (_, _, en) in _KAYNAK.items() if en.search(film)}
    out: list[str | None] = [None] * len(metin)
    belirsiz = []
    for i, satir in enumerate(metin):
        for cumle in re.split(r"(?<=[.!?…])\s+", satir):
            if _YOK.search(cumle):
                continue
            if tur := _acik(cumle):
                out[i] = tur if tur in var else None
            elif _SOZU.search(cumle) and _DUYULAN.search(cumle) and not _BASKASI.search(cumle):
                belirsiz.append(i)
    for i in belirsiz:
        if out[i]:
            continue
        once = " ".join(metin[:i + 1])
        for j in range(i + 1, len(metin)):
            # Sonra söylenen ses aynı sesse ("bu metalik sesler", "bir kedinin çığlığıydı") odur; "köpek havladı" başka bir olaydır
            if out[j] and _SOZU.search(metin[j]) and re.search(rf"\b(?:o|bu|aynı)\b[^.!?]*\b{_SES}\b|\b{_SES}[.!?…]*$", metin[j]):
                out[i] = out[j]
                break
            # Sesin sahibi ortaya çıkar: "mahsur kalan küçük bir köpekti". Filmde baştan beri adı geçen hayvan sır değildir
            adlar = [tur for tur in ("kedi", "kopek", "yavru_kus") if tur in var and _aciklar(tur, metin[j]) and not _KAYNAK[tur][0].search(once)]
            if len(adlar) == 1:
                out[i] = adlar[0]
                break
    kucuk = _YAVRU.search(" ".join(metin) + " " + film)
    return ["yavru_kopek" if t == "kopek" and kucuk else t for t in out]


def okunanlar(satirlar) -> dict[str, str]:
    """{wav: okunan söz}. Seslendirme işinin kaydından (otonom_audio.seslendirme_hazirla) okunur; Türkçe olmayan okuma boş döner."""
    out: dict[str, str] = {}
    for klasor in dict.fromkeys(Path(yol).parent for _, yol, _ in satirlar):
        for is_ in sorted(klasor.glob("tts_*.json")):
            veri = json.loads(is_.read_text(encoding="utf-8"))
            if isinstance(veri, dict) and veri.get("dil", "tr") == "tr":
                out |= {s["out"]: s["metin"] for s in veri.get("satirlar") or [] if "metin" in s}
    return out


def plan(satirlar, baslar: list[float], tempo: float, sure: float, parca_promptlari: list[str]) -> tuple[list[tuple[float, str]], str]:
    """([(videodaki an, tür)], not). satirlar: [(no, wav, süre)], baslar: her sözün başladığı an, sure: videonun uzunluğu."""
    metin, p = okunanlar(satirlar), list(parca_promptlari)
    satirlar = [s for s in satirlar if s[0] <= sum(a != b for a, b in zip(p, p[1:]))]      # başa konan söz (otonom_basta) hemen ardından kesilir
    out, notlar = [], []
    for k, tur in enumerate(turler([metin.get(yol, "") for _, yol, _ in satirlar], " ".join(dict.fromkeys(p)))):
        if not tur:
            continue
        son = baslar[k] + satirlar[k][2] / tempo
        bosluk = (baslar[k + 1] if k + 1 < len(satirlar) else sure) - son
        if bosluk >= EN_AZ_BOSLUK:
            out.append((son + ARDINDAN, tur))
        notlar.append(f"{k + 1}. sözün ardında {tur}" + ("" if bosluk >= EN_AZ_BOSLUK else f" yok (boşluk {bosluk:.2f} sn)"))
    return out, "; ".join(notlar)
