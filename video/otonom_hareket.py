"""Wan'a giden metni gerçek zamanlı harekete çevirir.

24 Aralık 2026: 7 videonun 34 sahnesinde hareket ağır çekim gibiydi (koşan adam 5 saniyede 4 adım). 60 fps ve kurgu süreyi
bozmuyor; yavaşlık çizimde oluşuyor. İlk kareyi çizen model ile kareyi oynatan model aynı metni okuyordu: eylem uzun görünüm
tarifinin arkasında kalıyor, "film still", "film frame" ve "slowly" gibi sözler durağanlık istiyordu. Aynı kare ve tohumla
denendi: sırayı değiştirmek ve yavaşlatan sözleri silmek yetmedi, metni kısaltmak koşan adamın bacak hızını yaklaşık 2 kat artırdı.
Kareleri çizen model (otonom_kareler) worker'ın metnini değişmeden almaya devam eder.
"""
from __future__ import annotations

import re

from otonom_kareler import ikinci_ayir, yerlere_ayir

NEGATIF = "慢动作，慢镜头，升格镜头，动作迟缓，slow motion"
TEMPO = ("Fast, energetic motion at real-time speed: each movement follows straight on from the last, with real weight and "
         "momentum, and is finished within a second or two. The camera moves with the action.")
SAKIN_TEMPO = "Natural motion at real-time speed, exactly as fast as in real life, with real weight and momentum."
_SAKIN = re.compile(r"\b(?:sits?|sitting|sleeps?|sleeping|rests?|resting|gazes?|gazing|stares?|staring|watches|kneels?|prays?|meditates?|waits?|waiting|"
                    r"looks at|listens?|listening|reads?|reading|smiles?|whispers?|gently|quietly|calmly|silently|softly|tenderly)\b", re.I)
_YAVAS = re.compile(r",?\s*\b(?:in|with)\s+(?:super |extreme )?slow[- ]motion\b|\b(?:slow[- ]motion|slowly|slow|gradually|unhurriedly)\b(?:,(?=\s+\w+\s))?", re.I)
_DURAGAN = re.compile(r"\bfilm (?:still|frame)\b", re.I)
_DEKOR = re.compile(r"\b(?:textures?|foreground|background|visible|sounds? of|graffiti|marking the end|grain|lens|scent|palette|covered in|made of|"
                    r"(?:sun|moon)?light (?:source|from|pours|streams|catches|spills))\b", re.I)
_KAMERA = re.compile(r"\b(?:camera|shot|close-up)\b", re.I)
_GIYSI = re.compile(r"\b(?:wears?|wearing|dressed|clad)\b", re.I)
_YUZ = re.compile(r"\b(?:eyes?|hair|beard)\b", re.I)
_YER = re.compile(r"\b(?:takes place|interior|inside|elsewhere|village|city|town|street|room|kitchen|office|house|building|forest|jungle|mountains?|"
                  r"valley|canyon|desert|beach|sea|ocean|harbor|coast|river|lake|rooftop|station|ship|train|cave|castle|temple|tower|market|"
                  r"field|garden|school|hospital|laboratory|lab|factory|workshop|road|bridge|sky|space|planet|night|noon|midday|morning|"
                  r"afternoon|evening|dusk|dawn|twilight)\b", re.I)
EYLEM_SOZCUK, GORUNUM_SOZCUK, YER_SOZCUK = 70, 45, 25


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


def _gorunum(kahraman: str, ikinci: str, yer: str) -> str:
    """Kahraman dönünce giysisi ve yüzü, kamera dönünce yer değişmesin diye: giysi (yoksa ilk cümle), göz ve saç, ikinci kişi, tek yer cümlesi."""
    c = _cumleler(kahraman)
    kisi = [x for x in c if _GIYSI.search(x)][:1] or c[:1]
    kisi += [x for x in c if _YUZ.search(x) and x not in kisi][:1]
    yer = yer or next((x for x in c if x not in kisi and not re.match(r"(?:He|She|It|They|His|Her|Its|Their)\b", x) and _YER.search(x)), "")
    return " ".join([_kisalt(x, GORUNUM_SOZCUK) for x in kisi + ([f"Second character: {ikinci}"] if ikinci else [])] + ([_kisalt(yer, YER_SOZCUK)] if yer else []))


def hareket_metni(sahneler: list[str]) -> dict[str, str]:
    """{worker'ın sahne metni: Wan'a gidecek kısa metin}: eylem, tempo, stil, kahraman, ikinci kişi ve yer.
    Metin parçalara ayrılamazsa yalnız yavaşlatan sözler çıkarılır."""
    farkli = list(dict.fromkeys(sahneler))
    kahraman, bas, ozel, son, yerler = yerlere_ayir(farkli)
    kisiler = ikinci_ayir(farkli)[1]
    stil = _DURAGAN.sub("film footage", son.strip())
    sonuc = {}
    for s, o, yer, ikinci in zip(farkli, ozel, yerler, kisiler):
        eylem = o.strip()[len(yer):].strip()
        if not kahraman or not eylem:
            govde = s[:len(s) - len(son)] if son and s.endswith(son) else s
            sonuc[s] = " ".join(x for x in (_temizle(govde), TEMPO, stil) if x)
            continue
        eylem = _eylem(eylem)
        tempo = SAKIN_TEMPO if _SAKIN.search(_cumleler(eylem)[0]) else TEMPO
        sonuc[s] = " ".join(x for x in (eylem, tempo, stil, _gorunum(kahraman if yer else bas, ikinci, yer)) if x)
    return sonuc
