"""Wan'a giden metni gerçek zamanlı harekete çevirir.

24 Aralık 2026: 7 videonun 34 sahnesinde hareket ağır çekim gibiydi (koşan adam 5 saniyede 4 adım). 60 fps ve kurgu süreyi
bozmuyor; yavaşlık çizimde oluşuyor. İlk kareyi çizen model ile kareyi oynatan model aynı metni okuyordu: eylem uzun görünüm
tarifinin arkasında kalıyor, "film still", "film frame" ve "slowly" gibi sözler durağanlık istiyordu.
Kareleri çizen model (otonom_kareler) worker'ın metnini değişmeden almaya devam eder.
"""
from __future__ import annotations

import re

from otonom_kareler import yerlere_ayir

NEGATIF = "慢动作，慢镜头，升格镜头，动作迟缓，slow motion"
TEMPO = ("Fast, energetic motion at real-time speed: each movement follows straight on from the last, with real weight and "
         "momentum, and is finished within a second or two. The camera moves with the action.")
_YAVAS = re.compile(r",?\s*\b(?:in|with)\s+(?:super |extreme )?slow[- ]motion\b|\b(?:slow[- ]motion|slowly|slow|gradually|unhurriedly)\b(?:,(?=\s+\w+\s))?", re.I)
_DURAGAN = re.compile(r"\bfilm (?:still|frame)\b", re.I)
_DEKOR = re.compile(r"\b(?:textures?|foreground|background|visible|sounds? of|graffiti|marking the end|grain|lens|scent|palette|covered in|made of|"
                    r"(?:sun|moon)?light (?:source|from|pours|streams|catches|spills))\b", re.I)
_KAMERA = re.compile(r"\b(?:camera|shot|close-up)\b", re.I)
_GIYSI = re.compile(r"\b(?:wears?|wearing|dressed|clad)\b", re.I)
_YER = re.compile(r"\b(?:takes place|interior|inside|elsewhere|village|city|town|street|room|kitchen|office|house|building|forest|jungle|mountains?|"
                  r"valley|canyon|desert|beach|sea|ocean|harbor|coast|river|lake|rooftop|station|ship|train|cave|castle|temple|tower|market|"
                  r"field|garden|school|hospital|laboratory|lab|factory|workshop|road|bridge|sky|space|planet|night|noon|midday|morning|"
                  r"afternoon|evening|dusk|dawn|twilight)\b", re.I)
EYLEM_SOZCUK, GORUNUM_SOZCUK, YER_SOZCUK = 60, 45, 25


def _temizle(metin: str) -> str:
    metin = re.sub(r"\s{2,}", " ", _YAVAS.sub("", metin))
    metin = re.sub(r"\s+([,.;!?])", r"\1", metin)
    metin = re.sub(r"\ban(?= [bcdfgjklmnpqrstvwxyz])", "a", metin)
    metin = re.sub(r"\ba(?= [aeio])", "an", metin)
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m[1] + m[2].upper(), metin.strip())


def _cumleler(metin: str) -> list[str]:
    return [c for c in re.split(r"(?<=[.!?])\s+", metin.strip()) if c]


def _kisalt(cumle: str, sinir: int) -> str:
    """Uzun cümleyi sınırı aşmadan önceki son virgülde bitirir."""
    if len(cumle.split()) <= sinir:
        return cumle
    bas = " ".join(cumle.split()[:sinir])
    return (bas.rsplit(",", 1)[0] if "," in bas else bas).rstrip(",;: ") + "."


def _eylem(metin: str) -> str:
    """Eylemin kendisi: ilk cümle ve kamera cümlesi hep kalır, dokuyu, ışığı, kokuyu anlatanlar atılır, kalanı sınıra kadar."""
    c = _cumleler(_temizle(metin))
    kalan = [c[0]] + [x for x in c[1:] if not _DEKOR.search(x)] if c else []
    kamera = next((x for x in reversed(c[1:]) if _KAMERA.search(x)), "")
    if kamera and kamera not in kalan:
        kalan.append(kamera)
    sozcuk = sum(len(x.split()) for x in {c[0], kamera}) if c else 0
    secilen = []
    for x in kalan:
        if x in (c[0], kamera):
            secilen.append(x)
        elif sozcuk + len(x.split()) <= EYLEM_SOZCUK:
            sozcuk += len(x.split())
            secilen.append(x)
    return " ".join(secilen)


def _gorunum(bas: str) -> str:
    """Kahraman dönünce kıyafeti, kamera dönünce yer değişmesin diye giysi cümlesi (yoksa ilk cümle), ikinci kişi ve tek yer cümlesi."""
    c = _cumleler(bas)
    kisi = [x for x in c if _GIYSI.search(x) and not x.startswith("Second character:")][:1] or c[:1]
    ikinci = [x for x in c if x.startswith("Second character:")][:1]
    yer = next((x for x in c if x not in kisi + ikinci and not re.match(r"(?:He|She|It|They|His|Her|Its|Their)\b", x) and _YER.search(x)), "")
    return " ".join([_kisalt(x, GORUNUM_SOZCUK) for x in kisi + ikinci] + ([_kisalt(yer, YER_SOZCUK)] if yer else []))


def hareket_metni(sahneler: list[str]) -> dict[str, str]:
    """{worker'ın sahne metni: Wan'a gidecek kısa metin}: eylem, tempo, stil, giysi ve yer.
    Metin parçalara ayrılamazsa yalnız yavaşlatan sözler çıkarılır."""
    farkli = list(dict.fromkeys(sahneler))
    _, _, ozel, son, _ = yerlere_ayir(farkli)
    sonuc = {}
    for s, o in zip(farkli, ozel):
        bas, ayrildi, kuyruk = s.partition(o) if o else (s, "", "")
        if not ayrildi or not bas.strip():
            govde = s[:len(s) - len(son)] if son and s.endswith(son) else s
            sonuc[s] = " ".join(x for x in (_temizle(govde), TEMPO, _DURAGAN.sub("film footage", s[len(govde):].strip())) if x)
            continue
        sonuc[s] = " ".join(x for x in (_eylem(o), TEMPO, _DURAGAN.sub("film footage", kuyruk.strip()), _gorunum(bas)) if x)
    return sonuc
