"""Wan'a giden metni gerçek zamanlı harekete çevirir.

24 Aralık 2026: 7 videonun 34 sahnesinde hareket ağır çekim gibiydi (koşan adam 5 saniyede 4 adım). 60 fps ve kurgu süreyi
bozmuyor; yavaşlık çizimde oluşuyor. İlk kareyi çizen model ile kareyi oynatan model aynı metni okuyordu: eylem uzun görünüm
tarifinin arkasında kalıyor, "film still", "film frame" ve "slowly" gibi sözler durağanlık istiyordu. Aynı kare ve tohumla
denendi: sırayı değiştirmek ve yavaşlatan sözleri silmek yetmedi, metni kısaltmak koşan adamın bacak hızını yaklaşık 2 kat artırdı.
Kareleri çizen model (otonom_kareler) worker'ın metnini değişmeden almaya devam eder.
"""
from __future__ import annotations

import re

from otonom_kareler import BASKA_YER, _ad, ikinci_ayir, yerlere_ayir

NEGATIF = "慢动作，慢镜头，升格镜头，动作迟缓，slow motion"
TEMPO = ("Fast, energetic motion at real-time speed: each movement follows straight on from the last, with real weight and "
         "momentum, and is finished within a second or two. The camera moves with the action.")
SAKIN_TEMPO = "Natural motion at real-time speed, exactly as fast as in real life, with real weight and momentum."
# "Fast, energetic" yalnız bütün bedenle yapılan hızlı eylemde istenir; bakan, duran, uzanan kişi aceleci görünmesin.
_HIZLI = re.compile(r"\b(?:(?<!that )runs?|running|sprint(?:s|ing)?|dash(?:es|ing)?|dart(?:s|ing)?|rac(?:es|ing)|charg(?:es|ing)|chas(?:es|ing)|gallop(?:s|ing)?|"
                    r"leap(?:s|ing)?|jump(?:s|ing)?|div(?:es|ing)|plung(?:es|ing)|fall(?:s|ing)|tumbl(?:es|ing)|plummet(?:s|ing)?|"
                    r"fight(?:s|ing)?|punch(?:es|ing)?|kick(?:s|ing)?|strik(?:es|ing)|swing(?:s|ing)?|hurl(?:s|ing)?|throw(?:s|ing)?|slam(?:s|ming)?|"
                    r"rush(?:es|ing)|lung(?:es|ing)|hurr(?:ies|ying)|stumbl(?:es|ing)|scurr(?:ies|ying)|vault(?:s|ing)|bolts (?:for|toward\w*|through|across|down|up|out|past|away)|"
                    r"smash(?:es|ing)?|dodg(?:es|ing)|snatch(?:es|ing)?|climb(?:s|ing)?|scrambl(?:es|ing)|burst(?:s|ing)?|"
                    r"fl(?:y|ies|ying)|soar(?:s|ing)?|launch(?:es|ing)?|swoop(?:s|ing)?|crash(?:es|ing)?|explod(?:es|ing))\b", re.I)
_BIRLESIK = re.compile(r"\bslow-(?!motion)[a-z]+\s*", re.I)
_YAVAS = re.compile(r",?\s*\b(?:in|with)\s+(?:super |extreme )?slow[- ]motion\b|\b(?:slow[- ]motion|slowly|slow|gradually|unhurriedly)\b(?:\s+(?:and|but)\b|,(?=\s+\w+\s))?", re.I)
_DURAGAN = re.compile(r"\bfilm (?:still|frame)\b", re.I)
_DEKOR = re.compile(r"\b(?:textures?|foreground|background|visible|sounds? of|graffiti|marking the end|grain|lens|scent|palette|covered in|made of|"
                    r"(?:sun|moon)?light (?:source|from|pours|streams|catches|spills))\b", re.I)
_KAMERA = re.compile(r"\b(?:camera|shot|close-up)\b", re.I)
_GIYSI = re.compile(r"\b(?:wears?|wearing|dressed|clad)\b", re.I)
# Dönünce insana ya da başka türe kaymasın: insan olmayan kahramanın tür ve malzeme cümlesi düşmez
_INSAN = re.compile(r"\b(?:man|woman|boy|girl|child|male|female|person|lady|guy|teenager|men|women|father|mother|worker|soldier|knight|king|queen)\b", re.I)
_YAPAY = re.compile(r"\b(?:android|robot\w*|cyborg|humanoid|mechanical|creature|alien)\b", re.I)
_YUZ = re.compile(r"\b(?:eyes?|hair|beard)\b", re.I)
_YER = re.compile(r"\b(?:takes place|interior|inside|elsewhere|village|city|town|street|room|kitchen|office|house|building|forest|jungle|mountains?|"
                  r"valley|canyon|desert|beach|sea|ocean|harbor|coast|river|lake|rooftop|station|ship|train|cave|castle|temple|tower|market|"
                  r"field|garden|school|hospital|laboratory|lab|factory|workshop|road|bridge|sky|space|planet|night|noon|midday|morning|"
                  r"afternoon|evening|dusk|dawn|twilight)\b", re.I)
EYLEM_SOZCUK, GORUNUM_SOZCUK, YER_SOZCUK = 70, 45, 25


def _temizle(metin: str) -> str:
    metin = re.sub(r"\s{2,}", " ", _YAVAS.sub("", _BIRLESIK.sub("", metin)))
    metin = re.sub(r"\s+([,.;!?])", r"\1", metin)
    metin = re.sub(r",+(?=[.;!?])", "", metin)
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
    if c and c[0] not in kisi and (_YAPAY.search(c[0]) or not _INSAN.search(c[0])):
        kisi.insert(0, c[0])
    kisi += [x for x in c if _YUZ.search(x) and x not in kisi][:1]
    yer = _cumleler(yer)[0] if yer else next((x for x in c if x not in kisi and not re.match(r"(?:He|She|It|They|His|Her|Its|Their)\b", x) and _YER.search(x)), "")
    return " ".join([_kisalt(x, GORUNUM_SOZCUK) for x in kisi + ([f"Second character: {ikinci}"] if ikinci else [])] + ([_kisalt(yer, YER_SOZCUK)] if yer else []))


def sahneleri_ayir(sahneler: list[str]) -> tuple[str, str, list[str], str, list[str]]:
    """yerlere_ayir, bir eksiği kapanmış olarak: ana mekânda tek sahne kalınca (2 sahneli video, biri başka yerde) dünya tarifi
    eyleme yapışık gelir ve öteki sahnenin yeri de boş çıkar. Orada yer ilk cümledir, ana mekânda eylem kahramanın özne olduğu ilk cümleyle başlar."""
    kahraman, bas, ozel, son, yerler = yerlere_ayir(sahneler)
    baska = [bool(BASKA_YER.match(o)) for o in ozel]
    if not kahraman or any(yerler) or not any(baska) or baska.count(False) > 1:
        return kahraman, bas, ozel, son, yerler
    ilk = kahraman.split()[0]                       # "Selin is a ..."; "A" ve "The" ad değildir
    adlar = "|".join(re.escape(x) for x in (_ad(kahraman), "" if ilk.lower() in ("a", "an", "the") else ilk) if x) or "-"
    ozne = re.compile(rf"(?:He|She|It|They)\b|(?:The |An? )?(?:[\w-]+ ){{0,3}}?(?:{adlar})\b", re.I)
    for i, o in enumerate(ozel):
        c = _cumleler(o)
        n = 1 if baska[i] else next((j for j, x in enumerate(c) if ozne.match(x)), 0)
        yerler[i] = o[:o.index(c[n])].strip() if 0 < n < len(c) else ""
    return kahraman, bas, ozel, son, yerler


def hareket_metni(sahneler: list[str]) -> dict[str, str]:
    """{worker'ın sahne metni: Wan'a gidecek kısa metin}: eylem, tempo, stil, kahraman, ikinci kişi ve yer.
    Metin parçalara ayrılamazsa yalnız yavaşlatan sözler çıkarılır."""
    farkli = list(dict.fromkeys(sahneler))
    kahraman, bas, ozel, son, yerler = sahneleri_ayir(farkli)
    kisiler = ikinci_ayir(farkli)[1]
    stil = _temizle(_DURAGAN.sub("film footage", son))
    sonuc = {}
    for s, o, yer, ikinci in zip(farkli, ozel, yerler, kisiler):
        eylem = o.strip()[len(yer):].strip()
        if not kahraman or not eylem:
            govde = s[:len(s) - len(son)] if son and s.endswith(son) else s
            sonuc[s] = " ".join(x for x in (_temizle(govde), TEMPO if _HIZLI.search(govde) else SAKIN_TEMPO, stil) if x)
            continue
        eylem = _eylem(eylem)
        tempo = TEMPO if _HIZLI.search(_cumleler(eylem)[0]) else SAKIN_TEMPO
        sonuc[s] = " ".join(x for x in (eylem, tempo, stil, _gorunum(kahraman if yer else bas, ikinci, yer)) if x)
    return sonuc
