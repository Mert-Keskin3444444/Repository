"""Olay sesi: çarpan kapı, düşen taş, çatlayan duvar, kırılan cam, ahşaba inen balta ve örse inen çekiç. Ayak sesi (otonom_ayak) düzenli tekrardan tanınır; bir kez olan
olayda o düzen yoktur, bu yüzden üç ayrı kanıt aynı ana denk gelmelidir:

1. metin olayı ve malzemeyi açıkça söyler ("the door slams shut", "drops the stone"),
2. görüntünün modelinin (Kandinsky) parçayla birlikte ürettiği seste tek ve baskın bir vuruş vardır,
3. görüntüde o anda bir şey aniden durur (çarpan kapı, düşen taş) ya da aniden kopar (çatlayan duvar, kırılan cam).

Dördüncü yol: ana eşya kırılınca sahne kırılma anını değil hemen sonrasını, yerdeki parçaları gösterir (otonom_kirik). Görüntüde aranacak an
yoktur; ses kesmenin üstüne konur, izleyen kırılmayı duyar ve sonucunu görür (kirilma).

Balta ve çekiç üst üste iner (otonom_hareket.vurulan). Orada aranan tek vuruş değil düzendir: sesteki keskin vuruşların neredeyse hepsi,
görüntüdeki hareketin aniden durduğu anlara aynı farkla denk gelmelidir (kilit). Bir kez savrulup boşlukta kalan balta sessizdir.

Çöken taş yapı ve çalınan çan tek bir ana bağlı değildir: çöküntü birkaç saniye sürer, çan çalındıkça öter. İkisinde de metin yeter; çan,
görüntüdeki hareketin durduğu anlara, çöküntü modelin sesindeki patlamaya konur, bulunamazsa sahnenin başından duyulur (cokme, can).

Biri eksikse ses konmaz: yanlış ses, sessizlikten kötüdür. Modelin kendi sesi videoya girmez, yerine gerçek kayıt konur
(video/ortam/olay, kaynakları katalog.json'da). Yavaşça açılan kapının gıcırtısı bilerek yok: anı görüntüden okunamıyor."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np

DIZIN = Path(__file__).resolve().parent / "ortam" / "olay"
KAYIT_RMS = 0.1                     # kayıtların en güçlü 50 ms'si
SOZ_DB, ARA_DB = -12.0, -5.0        # olayın, sözün etkin seviyesine göre düzeyi: söz sürerken / boşlukta
TABAN_DB, FARK_DB = 20.0, 6.0       # vuruş sesin ortancasının bu kadar, öteki bütün vuruşların bu kadar üstünde olmalı
YAKIN_SN = 0.15                     # sesteki vuruş ile görüntüdeki an arasındaki en büyük fark
TEKRAR_TABAN_DB = 12.0              # üst üste inen vuruşlar sesin ortancasını da yükseltir: orada bu kadarı yeter
KILIT = 0.79                        # beş vuruştan en çok biri görüntüyle tutmayabilir (gerçek demirci çekiminde 3/5 klip geçti, rastgele eşlenen ses ve görüntüde 2/120)
TEKRAR_DB = -3.0                    # üst üste inen vuruş, tek olaydan bu kadar geride
UZAK_DB, UZAK_HZ = -7.0, 1800.0     # uzaktan duyulan çan: ne kadar kısık, tizi nereden sonra kesik
EN_AZ_HAREKET, EN_AZ_KAT = 4.0, 4.0     # görüntüdeki an: piksel farkı en az bu kadar değişmeli, klibin ortancasının da bu kadar katı olmalı

_ZARF = r"(?:\s+(?:\w+ly|then|now|finally|at last))?"
# Araya giren sözler sıfat olmalı: "shuts his eyes near the door" kapıyı kapatmaz
_SIFAT = (r"(?:the|an?|his|her|their|its|one)\s+(?:(?!(?:the|an?|his|her|their|its|and|or|of|on|onto|in|into|to|at|by|near|beside|behind|from|against|with|over|under|across"
          r"|through|along|towards?|off|around|before|after|for|like|as)\b)[\w-]+,?\s+){0,3}?")
_ARDI = r"[.,;:!?]|$|(?:shut|closed|behind|and|as|with|into|onto|off|over|down|aside|toward|towards|away|until|from|across|through|at|in|on|to)\b"
_SON = rf"(?=\s*(?:{_ARDI}))"
# Fiilden sonra: "falls silent", "breaks the light", "shuts out the noise" olay değildir
_FIIL_SON = (rf"(?=\s*(?:{_ARDI}|\w+ly\b|(?:hard|further|apart|loose|free|under|beneath|below|beside|near|by|against|around|before|after|again|open|between|along"
             r"|above|like|when|while)\b))")


def _olay(ad: str, kendisi: str, yapan: str) -> re.Pattern:
    """"the door slams" ya da "slams the heavy door". Ad, tamlamanın sonunda olmalı: "the stone bridge" taş değildir."""
    return re.compile(rf"\b(?:{ad}){_ZARF}\s+(?:{kendisi})\b{_FIIL_SON}|\b(?:{yapan})\s+{_SIFAT}(?:{ad})\b{_SON}", re.I)


_OLAY = {
    "kapi": _olay(r"doors?", r"slams?|bangs? shut|swings? shut|crash(?:es)? shut|snaps? shut|blows? shut|shuts", r"slams?|shuts?|bangs? shut"),
    "tas": _olay(r"stone|rock|boulder|brick|slab", r"falls|drops|lands|tumbles|thuds|crashes|slams|topples",        # tekil: birkaç taş art arda vurur
                 r"drops?|throws?|hurls?|toss(?:es)?|push(?:es)?|shoves?|heaves?|sets? down|slams?|topples?"),
    "catlak": _olay(r"stones?|rocks?|boulders?|slabs?|walls?|ceilings?|floors?|pillars?|columns?|cliffs?|statues?|plaster|pavement|arch",
                    r"cracks?|splits?|fractures?|breaks? apart|crumbles?", r"cracks?|splits?"),
    "cam": _olay(r"glass|windows?|windowpanes?|panes?|mirrors?|bottles?|vases?|jars?", r"shatters?|smash(?:es)?|breaks?|bursts?|explodes?",
                 r"shatters?|smash(?:es)?|breaks?"),
}
# Kaydı olmayan malzeme ve olayın gerçekleşmediği cümle
_YOK = {"kapi": r"\b(?:metal|steel|iron|bronze|glass|stone|car|van|taxi|cab|truck|bus|train|fridge|refrigerator|freezer|oven|elevator|lift|sliding|vault|safe|cell|cabinet|"
                r"cupboard|locker|hatch|trap|revolving|garage|barn|toy|airlock)\b(?:\s+[\w-]+){0,2}?\s*doors?\b",
        "tas": r"\b(?:water|river|stream|sea|ocean|lake|pond|well|waves?|snow\w*|sand\w*|mud\w*|grass\w*|moss\w*|leaves|carpet|palm|pocket|space|moon|lunar|mars|gem\w*|precious)\b",
        "catlak": r"\b(?:ice|icy|frozen|snow\w*|paper|egg\w*|smile|voice|rivers?|streams?|paths?|roads?|light|shadows?|sunbeams?)\b",
        "cam": r"\b(?:plastic|car|windshield|spyglass|hourglass|underwater|into (?:\w+ )?(?:light|flames?|colou?rs?|view|life|song))\b"}
_OLMADI = re.compile(r"\b(?:not|never|without|almost|nearly|about to|before|if|would|could|might|may|threatens?|barely|instead|refuses?|imagines?|remembers?)\b|n't\b", re.I)
# otonom_kirik'in kırılma sahnesine yazdığı cümle; mermer, alçı ve yeşim için kayıt yok
_KIRIK = re.compile(r"\bJagged shards of broken (?:[\w-]+ ){0,6}?(?:(glass|crystal|obsidian)|(ceramic|porcelain|china|clay|terracotta|earthenware|stoneware)) lie scattered\b")
# Aletle üst üste vurulan ve kaydı olan malzeme: (cümledeki alet, vurulan şey). Ne vurulduğunu görüntünün metni hangi kuralla yazıyorsa ses de ondan okur
_VURULAN = {
    "odun": (r"\b(?:axe|hatchet|maul|adze|chops|chopping)\b", r"\b(?:wood\w*|firewood|timbers?|beams?|rafters?|joists?|logs?|trunks?|trees?|stumps?|planks?|boards?|posts?|branch(?:es)?|"
             r"kindling|crates?|barricades?|doors?|doorframes?|shutters?|roots?|masts?|oaks?|pines?|floorboards?)$"),
    "ors": (r"\b(?:(?:sledge)?hammers?|hammering)\b", r"\b(?:anvil|iron|steel|metal|blade|sword|horseshoe|ingot|billet|(?:iron|steel|metal|bronze|copper)\s+(?:bar|rod|plate|strip|sheet))$"),
}
_BASKA = {"odun": r"\b(?:metal|steel|iron|bronze|glass|stone|marble|concrete|ice|icy|frozen)\b", "ors": r"\b(?:wooden|wood|plastic|toy|rubber)\b"}
# "The massive stone bridge collapses", "large stone blocks crash onto the ground". Ahşap, buz, kar ve suya düşen yapı için kayıt yok; yığılıp kalan insan yapı değildir
_YAPI = r"(?:bridges?|arch(?:way|es)?|walls?|towers?|pillars?|columns?|ceiling|roof|vault|dome|ruins?|buildings?|temple|castle|fortress|gate(?:way|house)?|lighthouse|tunnel|passage|structure|battlements?|ledge|cliff|cave|cavern|mine|monument|statue|colossus)"
_COKER = r"(?:(?:is|are|begins? to|starts? to|suddenly) )?(?:collaps(?:es?|ing)|crumbl(?:es?|ing)|caves? in|caving in|gives? way|giving way|topples?|(?:comes?|coming) (?:crashing |tumbling )?down|(?:crash|fall|tumbl|thunder)(?:e?s)? down)"
_COKME = re.compile(rf"\b{_YAPI}{_ZARF} {_COKER}\b", re.I)
# "He feels the gate give way": omuzlanan kapı çökmez, açılır (cy4ya4ut: açılan kent kapısında taş yıkıntısı duyuldu). "The tunnel gives way to a cavern" da yerin değişmesidir
_ACILAN = re.compile(r"\bgate(?:way|house)?s?(?:\s+\w+ly)? (?:(?:is|are|begins? to|starts? to|suddenly|finally) )?(?:gives? way|giving way)\b|\b(?:gives? way|giving way) to\b"
                     r"|\b(?:gives? way|giving way)\b(?=[^.;]*\b(?:reveal\w*|opens?|opening|ajar|hidden|secret)\b)", re.I)
_TAS_YAGAR = re.compile(r"\b(?:stones?|rocks|boulders|blocks|bricks|slabs|masonry|rubble|debris)(?:\s+\w+ly)? (?:(?:is|are) )?(?:(?:crash|tumbl|thunder|rain|fall|hurtl|plummet)(?:es|s|e|ing)?) (?:down|onto|on the ground|from (?:the|above)|around|behind|all around)\b(?!.*\binto the (?:[\w-]+ )?(?:water|river|sea|ocean|lake|waves)\b)", re.I)
_TASTAN = re.compile(r"\b(?:stone|rocks?|rocky|brick\w*|marble|granite|limestone|sandstone|concrete|masonry|cliff|cave|cavern|boulders?|castle|ruins?)\b", re.I)
# "The ruler of the castle falls down": düşen kale değil insandır
_DUSEN_KISI = re.compile(rf"\b(?:ruler|king|queen|lord|lady|owner|master|keeper|guard(?:ian)?|soldier|knight|warrior|captain|monk|priest|builder|worker|farmer|merchant|thief|stranger|figure|hero|prince(?:ss)?"
                         rf"|m[ae]n|wom[ae]n|boy|girl|child|people|dog|horse|bird)s?\s+(?:of|in|on|from|near|at|by|under|beside)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){{0,2}}?{_YAPI}{_ZARF} {_COKER}\b", re.I)
_COKMEZ = re.compile(r"\b(?:wood\w*|timber\w*|logs?|beams?|rope|bamboo|straw|tents?|paper|cardboard|sand ?castle|toy|model|card|ice|icy|snow\w*|avalanche|glass|metal|steel|iron|scaffold\w*|small|tiny|pebbles?)\b", re.I)
# Çalınan çan: "swings the brass bell", "the bell rings out", "pulls the bell rope". Tasmadaki, kapıdaki ve bisikletteki zil çan değildir
_CAN_ADI = (r"(?:(?!(?:door|bicycle|bike|school|alarm|reception|desk|service|silver|collar|cow|sleigh|jingle|tiny|small|little|blue|wedding|diving|dumb|electric|glass|toy"
            r"|match|pose|deal|near|by|beside|under|behind|at|on|in|with|and|of|to|from|the|an?)\b)[\w'-]+ ){0,3}(?:hand)?bells?")        # "strikes a match near the bell" çan çalmak değildir
_CALAN = re.compile(rf"\b(?:rings?|ringing|tolls?|swings?|swinging|strikes?|clangs?|sounds?|shakes?) (?:(?:the|a|an|his|her|their) )?(?!(?:door|bicycle|bike|school|alarm|silver|cow|sleigh|tiny|small|little)\b){_CAN_ADI}(?! (?:pepper|jar|bottoms?|flowers?|sleeves?|tower|rope|collar))\b"
                    rf"|\b(?:the|a|an|his|her|their) {_CAN_ADI}(?:\s+\w+ly)? (?:rings?|tolls?|clangs?|peals?|chimes?|swings?|swinging|strikes?|booms?|sounds|ringing|tolling)\b(?! (?:silent|still|false|empty))"
                    r"|\b(?:pulls?|pulling|tugs?|hauls?|yanks?)(?: on)? (?:the|a|his|her|their) (?:[\w-]+ ){0,2}bell[- ]?(?:rope|pull)\b", re.I)
_KULE_CANI = re.compile(r"\b(?:church|tower|cathedral|monastery|temple|giant|huge|massive|enormous|colossal|great) (?:[\w-]+ )?bells?\b|\bbell[- ]?(?:tower|rope)\b|\bbelfry\b", re.I)
# "The distant bell of the village church tolls softly": çalan görünmez, görüntüdeki harekete bağlanmaz; boğuk, kısık ve ağır ağır duyulur
_KILISE = r"(?:church|chapel|cathedral|monastery|convent|abbey|(?:bell|clock|watch) ?tower|belfry|temple)"
_CALAR = r"(?:\s+\w+ly)? (?:rings?|tolls?|peals?|chimes?|sounds|ringing|tolling|chiming|pealing)\b(?! (?:silent|still|false|empty))"
_KILISE_CANI = re.compile(rf"\bbells? (?:of|in|from|at) (?:the|an?|his|her|their|its) (?:[\w'-]+ ){{0,3}}{_KILISE}{_CALAR}", re.I)
_UZAK_CAN = re.compile(rf"\b(?:distant|far-?off|faraway) (?:[\w'-]+ ){{0,2}}bells?(?: (?:of|in|from|at) (?:the|an?|his|her|their|its) (?:[\w'-]+ ){{0,4}}[\w'-]+)?{_CALAR}"
                       rf"|\bbells?\b[^.;,]*?\b(?:rings?|tolls?|peals?|chimes?|ringing|tolling|chiming) (?:\w+ly )?(?:in the distance|from afar|far away|(?:from )?across the (?:valley|river|water|lake|fields?|bay))\b", re.I)
_ZIL = re.compile(r"\b(?:door|bicycle|bike|shop|school|alarm|phone|sleigh|(?:cow|goat|sheep|lamb|cat|dog|horse)(?:['’]s)?|collar) (?:[\w-]+ )?bells?\b", re.I)
CAN_ARA = {"can": 2.0, "el_cani": 0.7, "uzak_can": 2.4}      # görüntüden okunamazsa iki vuruş arası (sn)
_BOGUK = re.compile(r"\b(?:underwater|under the water|seabed|submerged|deep space|outer space|lunar|zero gravity)\b", re.I)
_ANI = {"kapi": -1, "tas": -1, "catlak": 1, "cam": 1}       # görüntüde: -1 hareket durur, 1 hareket başlar


def olay(eylem: str) -> str | None:
    """Sahnenin eylem cümlelerinde açıkça söylenen ilk olay; belirsizse, olmamışsa ya da kaydı yoksa None."""
    for cumle in re.split(r"(?<=[.!?;])\s+", eylem):
        bulunan = [(m.start(), ad) for ad, d in _OLAY.items() if (m := d.search(cumle))]
        if bulunan:
            ad = min(bulunan)[1]
            return None if _OLMADI.search(cumle) or re.search(_YOK[ad], cumle, re.I) else ad
    return None


def vurulan(eylem: str) -> str | None:
    """Sahnenin ilk cümlesinde aletle üst üste vurulan malzeme: "He swings the axe as he strikes the wooden beam" -> "odun"."""
    import otonom_hareket

    cumle = (otonom_hareket._cumleler(eylem) or [""])[0]
    yer = otonom_hareket.vurulan(cumle)
    if not yer or _OLMADI.search(cumle) or _BOGUK.search(eylem):
        return None
    return next((tur for tur, (alet, malzeme) in _VURULAN.items()
                 if re.search(alet, cumle, re.I) and (re.search(malzeme, yer, re.I) or tur == "ors" and re.search(r"\bon (?:the|an|his|her) (?:[\w-]+ )?anvil\b", cumle, re.I)) and not re.search(_BASKA[tur], yer, re.I)), None)


def cokme(eylem: str, film: str) -> bool:
    """Sahnede taştan bir yapı ya da kaya o an çöküyor mu. film: sahnenin tamamı, yapının taş olduğu yer tarifinden de anlaşılır."""
    return any((_COKME.search(_ACILAN.sub(" ", _DUSEN_KISI.sub(" ", c))) or _TAS_YAGAR.search(c)) and not _COKMEZ.search(c) and not _OLMADI.search(c) and _TASTAN.search(film) for c in re.split(r"(?<=[.!?;])\s+", eylem)) and not _BOGUK.search(film)


def can(eylem: str) -> str | None:
    """Çalınan çan: "can" kulede asılı büyük çan, "el_cani" elde ya da teknede çalınan pirinç çan, "uzak_can" uzaktan duyulan kilise çanı."""
    cumleler = [c for c in re.split(r"(?<=[.!?;])\s+", eylem) if not _OLMADI.search(c)]
    if _BOGUK.search(eylem):
        return None
    if any(_UZAK_CAN.search(c) and not _ZIL.search(c) for c in cumleler):
        return "uzak_can"
    if any(_KILISE_CANI.search(c) for c in cumleler):
        return "can"
    return None if not any(_CALAN.search(c) for c in cumleler) else "can" if _KULE_CANI.search(eylem) else "el_cani"


def olaylar(parca_promptlari: list[str]) -> list[str | None]:
    """Parça başına olay. Yer tarifi dışarıda kalır: "a cracked wall stands behind" olay değildir."""
    import otonom_hareket

    sahneler = list(dict.fromkeys(parca_promptlari))
    _, _, ozel, _, yerler = otonom_hareket.sahneleri_ayir(sahneler)
    kayitli = {k["tur"] for k in _katalog()}
    bul = {}
    for s, o, y in zip(sahneler, ozel, yerler):
        e = o[len(y):].strip()
        bul[s] = "yikim" if cokme(e, s) else vurulan(e) or can(e) or olay(e)
    return [bul[p] if (bul[p] or "").removeprefix("uzak_") in kayitli else None for p in parca_promptlari]


def kirilma(parca_promptlari: list[str], gecmeyen: list[str] = ()) -> tuple[int, str] | None:
    """(parça, tür): kırılan ana eşyanın parçalarını gösteren sahnenin ilk parçası. Film onunla açılıyorsa önünde kesme yoktur, None.
    gecmeyen: sahne başına denetçinin geçiremediği soru; "nesne" ise eşya karede hâlâ sağlam duruyor olabilir, sessiz kalınır."""
    sahne = 0
    for i, p in enumerate(parca_promptlari):
        sahne += i > 0 and p != parca_promptlari[i - 1]
        if m := _KIRIK.search(p):
            return (i, "cam" if m[1] else "seramik") if i and "nesne" not in gecmeyen[sahne:sahne + 1] else None
    return None


def _gecmeyen(klasorler) -> list[str]:
    """Kare kaydındaki (kareler.json) "gecmeyen" listesi; kayıt yoksa boş."""
    for k in klasorler:
        try:
            return json.loads(Path(k, "kareler.json").read_text(encoding="utf-8")).get("gecmeyen") or []
        except (OSError, ValueError):
            continue
    return []


def _katalog() -> list[dict]:
    return json.loads((DIZIN / "katalog.json").read_text(encoding="utf-8"))


def vurus(x: np.ndarray, sr: int) -> float | None:
    """Sesteki tek ve baskın vuruşun anı. Söz, müzik, yağmur ve adım gibi birden çok vuruşu olan seste None."""
    h = sr // 100
    e = np.abs(x[:len(x) // h * h]).reshape(-1, h).max(1) if len(x) >= h else np.zeros(0)
    if not e.any():
        return None
    k = int(np.argmax(e))
    oteki = max((e[i] for i in range(1, len(e) - 1) if abs(i - k) > 12 and e[i] == e[max(0, i - 12):i + 13].max()), default=0.0)
    if e[k] < 10 ** (TABAN_DB / 20) * np.median(e) or e[k] < 10 ** (FARK_DB / 20) * oteki:
        return None
    bas = max(0, k - 4)
    return (bas + int(np.argmax(e[bas:k + 1] >= 0.5 * e[k]))) / 100


def vuruslar(x: np.ndarray, sr: int) -> list[float]:
    """Sesteki keskin vuruşların anları: aniden başlar, hemen söner, düzeyleri birbirine yakındır. İkiden azsa ya da arada keskin
    olmayan başka sesler varsa (söz, müzik) boş."""
    h = sr // 100
    e = np.abs(x[:len(x) // h * h]).reshape(-1, h).max(1) if len(x) >= h else np.zeros(0)
    if not e.any():
        return []
    tepe = [k for k in range(1, len(e) - 1) if e[k] >= max(10 ** (TEKRAR_TABAN_DB / 20) * np.median(e), 0.25 * e.max()) and e[k] == e[max(0, k - 18):k + 19].max()]
    keskin = [k for k in tepe if e[max(0, k - 8):max(1, k - 3)].max() <= 0.4 * e[k] and np.median(e[k + 8:k + 18] if k + 8 < len(e) else 0) <= 0.4 * e[k]]
    if len(keskin) < max(2, 0.7 * len(tepe)):
        return []
    return [(max(0, k - 4) + int(np.argmax(e[max(0, k - 4):k + 1] >= 0.5 * e[k]))) / 100 for k in keskin]


def patlama(x: np.ndarray, sr: int) -> float | None:
    """Sesin birden yükselip en az yarım saniye yüksek kaldığı an (çöken duvar); öyle bir an yoksa None."""
    h = sr // 20
    e = np.square(x[:len(x) // h * h]).reshape(-1, h).mean(1) + 1e-9 if len(x) >= h else np.zeros(0)
    n, on = 10, 6
    if len(e) < n + on:
        return None
    kat = [e[t:t + n].mean() / e[t - on:t].mean() if np.median(e[t:t + n]) > 0.25 * e[t:t + n].mean() else 0 for t in range(on, len(e) - n)]
    t = int(np.argmax(kat)) if kat else 0
    return (t + on) / 20 if kat and kat[t] >= 10 else None


def duruslar(klip: str, fps: int = 24) -> list[float]:
    """Görüntüde hareketin aniden durduğu bütün anlar: inen balta, örse değen çekiç."""
    guc = _guc(klip, -1, fps, 2)
    return [t / fps for t in range(len(guc)) if guc[t] >= max(EN_AZ_HAREKET, 2 * np.median(guc)) and guc[t] == guc[max(0, t - 4):t + 5].max()]


def kilit(ses: list[float], goruntu: list[float]) -> float:
    """Sesteki vuruşların görüntüdeki duruşlara aynı farkla (en çok 0,18 sn sonra: çekiç durur, sonra kalkar) denk gelen payı."""
    if not ses or not goruntu:
        return 0.0
    fark = np.array(goruntu) - np.array(ses)[:, None]
    return max(float((np.abs(fark - d).min(1) <= 0.08).mean()) for d in np.arange(-0.05, 0.19, 0.02))


def anlar(klip: str, yon: int, fps: int = 24) -> list[float]:
    """Görüntüde hareketin aniden durduğu (yon -1) ya da başladığı (yon 1) en belirgin iki an."""
    guc, out = _guc(klip, yon, fps, 4), []
    for t in np.argsort(-guc):
        if len(out) == 2 or guc[t] < max(EN_AZ_HAREKET, EN_AZ_KAT * np.median(guc)):
            break
        if all(abs(t - u) > 5 for u in out):
            out.append(int(t))
    return [t / fps for t in out]


def _guc(klip: str, yon: int, fps: int, n: int) -> np.ndarray:
    """Kare başına, hareketin aniden durma ya da başlama gücü. Karenin 16 piksellik bölgelerinde, anın öncesindeki ve sonrasındaki n'er
    kare farkı karşılaştırılır; yavaşça yatışan ya da baştan sona süren hareket sayılmaz."""
    b = 16
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", klip, "-vf", f"fps={fps},scale=144:144:flags=area,gblur=sigma=1", "-pix_fmt", "gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    kare = np.frombuffer(ham, np.uint8).reshape(-1, 144, 144).astype(np.float32)
    if len(kare) < 4 * n:
        return np.zeros(1)
    fark = np.abs(np.diff(kare, axis=0)).reshape(len(kare) - 1, 144 // b, b, 144 // b, b).mean((2, 4))
    top = np.cumsum(np.concatenate([np.zeros((1, *fark.shape[1:]), np.float32), fark]), 0)
    guc = np.zeros(len(kare))
    for t in range(n, len(fark) - n + 1):
        cok, az = (top[t] - top[t - n]) / n, (top[t + n] - top[t]) / n
        if yon > 0:
            cok, az = az, cok
        guc[t] = np.sort((np.maximum(0, cok - az - 1) * (az < 0.6 * cok)).ravel())[-4:].mean()
    return guc


def plan(parca_promptlari: list[str], klipler: list[str], uzatma: float, parca_sn: float, oku, klasor: str = "") -> tuple[list[tuple[float, str]], str]:
    """([(videodaki an, tür)], not). klipler: parça başına görüntü; modelin kendi sesi yanında <klip>.ses.wav'dır, olmayan parça (Wan) atlanır.
    oku(yol) -> (örnekler, hız). klasor: işin çalışma klasörü; saklanan videoda kare kaydı kliplerin yanındadır. Not, elenen olayın da nedenini yazar."""
    out, notlar = [], []
    if k := kirilma(parca_promptlari, _gecmeyen(dict.fromkeys([klasor, *(str(Path(x).parent) for x in klipler)]))):
        out.append((k[0] * parca_sn * uzatma, k[1]))
        notlar.append(f"{k[0] + 1}. sahne {k[1]} kesmede")
    for i, (tur, klip) in enumerate(zip(olaylar(parca_promptlari), klipler)):
        if tur == "yikim":
            if i and parca_promptlari[i] == parca_promptlari[i - 1]:       # sahnenin ikinci parçasında yeniden çökmez
                continue
            t = patlama(*oku(klip + ".ses.wav")) if Path(klip + ".ses.wav").is_file() else None
            out.append(((i * parca_sn + (t or 0.0)) * uzatma, tur))
            notlar.append(f"{i + 1}. sahne çökme " + (f"{t:.2f} sn" if t else "sahnenin başında"))
            continue
        if tur in CAN_ARA:
            an, once = [], -9.0
            for t in duruslar(klip) if tur != "uzak_can" else []:
                if 0.1 < t < parca_sn - 0.2 and t - once >= 0.6 * CAN_ARA[tur]:
                    an, once = [*an, t], t
            gorulen = len(an) >= 0.5 * parca_sn / CAN_ARA[tur]
            an = an if gorulen else [float(t) for t in np.arange(0.6 if tur == "uzak_can" else 0.25, parca_sn - 0.2, CAN_ARA[tur])]
            out += [((i * parca_sn + t) * uzatma, tur) for t in an]
            notlar.append(f"{i + 1}. sahne çan {len(an)} vuruş" + (" (uzaktan)" if tur == "uzak_can" else "" if gorulen else " (görüntüden okunamadı, düzenli)"))
            continue
        if not tur or not Path(klip + ".ses.wav").is_file():
            continue
        if tur in _VURULAN:
            an = [t for t in vuruslar(*oku(klip + ".ses.wav")) if t < parca_sn - 0.1]
            pay = kilit(an, duruslar(klip)) if len(an) > 1 else 0.0
            if pay >= KILIT:
                out += [((i * parca_sn + t) * uzatma, tur) for t in an]
            notlar.append(f"{i + 1}. sahne {tur} " + (f"{len(an)} vuruş kilit {pay:.2f}" if pay >= KILIT else f"yok ({f'kilit {pay:.2f}' if len(an) > 1 else 'üst üste vuruş yok'})"))
            continue
        t = vurus(*oku(klip + ".ses.wav"))
        if t is None or t > parca_sn - 0.3:
            notlar.append(f"{i + 1}. sahne {tur} yok (tek vuruş yok)")
            continue
        goruntu = anlar(klip, _ANI[tur])
        if any(abs(t - g) <= YAKIN_SN for g in goruntu):
            out.append(((i * parca_sn + t) * uzatma, tur))
            notlar.append(f"{i + 1}. sahne {tur} {t:.2f} sn")
        else:
            notlar.append(f"{i + 1}. sahne {tur} yok (ses {t:.2f}, görüntü {'/'.join(f'{g:.2f}' for g in goruntu) or 'durgun'})")
    return out, "; ".join(notlar)


def iz(ses: np.ndarray, olay_: list[tuple[float, str]], sr: int, oku, liste_db: float = TEKRAR_DB) -> np.ndarray:
    """Mono olay katmanı [n, 1]. Kaydın vuruşu olayın anına gelir, öncesi (kapının savrulması, taşın ilk çıtırtısı) olduğu gibi kalır.
    Üst üste inen vuruşun kaydında birkaç ayrı vuruş vardır ("vurus" listedir): sırayla çalınır, art arda iki vuruş aynı ses olmaz.
    liste_db: o kayıtların, tek olaya göre düzeyi."""
    import sfx_miks as sm
    from otonom_ortam import LISANSLAR

    n, katalog = len(ses), {k["tur"]: k for k in _katalog()}
    aktif, cerceve = sm.konusma_zarfi(ses)
    ref = sm.rms(ses[:len(aktif) * cerceve].reshape(len(aktif), cerceve)[aktif]) if aktif.any() else 0.1
    kuru = np.zeros(n, np.float32)
    for no, (t, ad) in enumerate(olay_):
        tur = ad.removeprefix("uzak_")
        if katalog[tur]["lisans"] not in LISANSLAR:
            raise ValueError(f"{tur}: lisans {katalog[tur]['lisans']}")
        x, v = oku(str(DIZIN / katalog[tur]["dosya"])), katalog[tur]["vurus"]
        if isinstance(v, list):
            k = no % len(v)
            on = min(v)                                 # her vuruşun önündeki pay, ilkininki kadar
            x = x[int((v[k] - on) * sr):int((v[k + 1] - on) * sr) if k + 1 < len(v) else None] * np.float32(10 ** (liste_db / 20))
            v = on
        if ad != tur:                                   # uzaktan gelen sesin tizi yolda kalır
            f = np.fft.rfftfreq(len(x), 1 / sr)
            x = (np.fft.irfft(np.fft.rfft(x) / np.sqrt(1 + (f / UZAK_HZ) ** 4), len(x)) * 10 ** (UZAK_DB / 20)).astype(np.float32)
        bas = int((t - v) * sr)
        x = x[max(0, -bas):]
        bas = max(0, bas)
        kuru[bas:bas + len(x)] += x[:max(0, n - bas)]
    k = min(n, int(0.2 * sr))
    kuru[n - k:] *= np.linspace(1, 0, k, dtype=np.float32)      # çınlayan çan videonun sonunda bıçakla kesilmez
    kuru *= np.float32(ref * 10 ** (ARA_DB / 20) / KAYIT_RMS)
    return (kuru * sm.ducking_kazanci(ses, n, azalt_db=SOZ_DB - ARA_DB, atak=0.05, tutma=0.2, birakma=0.4))[:, None]
