"""Wan'a giden metni gerçek zamanlı harekete çevirir.

24 Aralık 2026: 7 videonun 34 sahnesinde hareket ağır çekim gibiydi (koşan adam 5 saniyede 4 adım). 60 fps ve kurgu süreyi
bozmuyor; yavaşlık çizimde oluşuyor. İlk kareyi çizen model ile kareyi oynatan model aynı metni okuyordu: eylem uzun görünüm
tarifinin arkasında kalıyor, "film still", "film frame" ve "slowly" gibi sözler durağanlık istiyordu. Aynı kare ve tohumla
denendi: sırayı değiştirmek ve yavaşlatan sözleri silmek yetmedi, metni kısaltmak koşan adamın bacak hızını yaklaşık 2 kat artırdı.
Kareleri çizen model (otonom_kareler) worker'ın metnini değişmeden almaya devam eder.
"""
from __future__ import annotations

import os
import re

from otonom_kareler import (AYRINTI, BASKA_YER, HAYVANLAR, IKINCI, NESNE, adlari, _dunya, _gecer, _isini_soyler, _kadraj_no, _kisa_ad, _ozel_ad, _ustu, bakilan_ikinci, cikani_yaz, esya_yaz, giysi_notu, ic_hava,
                            ikinci_ayir, kahramani_adiyla, kuslarin_isi, merdiven_kamerasi, nesne_ayir, tek_olcek, ucuncu_ayir, yalniz_ikinci, yana_donuk_yer, yerlere_ayir)

NEGATIF = "慢动作，慢镜头，升格镜头，动作迟缓，slow motion"
KAMERA_TEMPO = " The camera moves with the action."
TEMPO = ("Fast, energetic motion at real-time speed: each movement follows straight on from the last, with real weight and "
         "momentum, and is finished within a second or two." + KAMERA_TEMPO)
SAKIN_TEMPO = "Natural motion at real-time speed, exactly as fast as in real life, with real weight and momentum."
# "Fast, energetic" yalnız bütün bedenle yapılan hızlı eylemde istenir; bakan, duran, uzanan kişi aceleci görünmesin.
# Yanlış "sakin" zararsızdır (tempo yine gerçek hız ister), yanlış "hızlı" sahneyi telaşlı yapar: kuşkuda sakin seçilir.
_FIIL = ("run sprint dash dart race charge chase gallop leap jump dive plunge fall tumble plummet fight punch kick strike swing hurl throw slam rush lunge "
         "hurry stumble scurry vault skid smash dodge snatch climb scramble burst fly soar launch swoop crash explode").split()


def _cekim(f: str) -> tuple[str, str]:
    """run -> runs, running"""
    s = f[:-1] + "ies" if f.endswith("y") else f + ("es" if f.endswith("sh") or f.endswith("ch") else "s")
    return s, (f + f[-1] if f in ("run", "slam", "skid") else f.removesuffix("e")) + "ing"


_CEKIMLI, _YALIN = "|".join(x for f in _FIIL for x in _cekim(f)), "|".join(_FIIL)
_HIZLI = re.compile(rf"\b(?<!that )(?<!which )(?<!who )(?:{_CEKIMLI}|(?:bolts|barrels) (?:for|toward\w*|through|across|down|up|out|past|away))\b"
                    # Yalın hâli ad da olabilir ("his run", "a jump"): yalnız çoğul öznenin ya da "to", "and" sözcüğünün ardında fiildir
                    rf"|\b(?:they|and|then|to|men|women|children|people|wolves|(?!(?:his|its|this|has|was|is|across|less)\b)[\w'-]*[^\W\ds]s)\s+(?:\w+ly\s+)?(?:{_YALIN})\b", re.I)
# Aynı fiilin sakin kullanımları: parmağını gezdirir, uykuya dalar, kibrit çakar; çarpan kalp, düşen ışık, uçuşan saç
_SAHTE_HIZ = re.compile("|".join((
    rf"\b(?:an?|the|his|her|its|their|of) (?:{_CEKIMLI})\b",        # "the swinging sign", "his punches": fiil değil
    r"\brun(?:s|ning)? (?:(?:his|her|its|their|a|one|the) )?(?:\w+ )?(?:fingers?|fingertips?|thumbs?|hands?|palms?|paws?|cloth|brush|comb|eyes|gaze)\b",
    r"\brunning (?:water|taps?|faucets?|shoes?|engines?|late|low|out)\b|\b(?:water|tap|faucet) running\b|\bfalling (?:snow\w*|rain|petals?|leaves|dust|light)\b",
    r"\bfall(?:s|ing)? (?:asleep|silent|still|quiet|short|apart|in love|into (?:\w+ )?(?:thought|silence|sleep|step|place|line|rhythm))\b",
    r"\bstrik(?:es|ing) (?:an? |the )(?:\w+ )?(?:match|pose|chord|note|balance|deal)\b|\bcharg(?:es|ing) (?:the|his|her|its|a) (?:\w+ )?(?:phone|battery|device|cell|lamp)\b",
    # Sarılma telaşlı olmaz; direğe, halata atılan kol telaşlıdır
    r"\bthrow(?:s|ing)? (?:(?:both|an?|his|her|its|their|two|small|thin) )*arms? (?:around|about) (?:him|her|them|each other|one another|(?:his|its|their|the|an?) (?:[\w-]+ ){0,2}"
    r"(?:neck|shoulders?|waist|mother|father|mom|dad|parents?|son|daughter|child|boy|girl|man|woman|baker|brother|sister|friend|grand\w+|dog|puppy|cat|kitten|horse|fox|bear|robot))\b",
    r"\bthrow(?:s|ing)? (?:(?:an?|his|her|its|their|one) )?(?:\w+ )?(?:glance|look|smile|shadows?|light|glow)\b",
    r"\bburst(?:s|ing)? (?:with|into (?:\w+ )?(?:laughter|tears|bloom|song|light))\b|\bdiv(?:es|ing) into (?:the |a |his |her )?(?:\w+ )?(?:book|work|notes|story)\b",
    r"\bfight(?:s|ing)? (?:back |off |against )?(?:the |his |her |its )?(?:heat|cold|tears|urge|fear|panic|sleep|smile|pain|exhaustion)\b",
    r"\b(?:heart|heartbeat|pulse|mind|thoughts?|blood|breath|eyes|gaze|glance|hands?|fingers?|light|sunlight|moonlight|glow|beams?|rays?|shadows?|hair|curtains?|fabric|leaves|snow\w*|rain|petals?|"
    r"dust|steam|smoke|sparks?|silence|night|dusk|darkness|tears?|sweat|drops?|droplets?|beads?|strands?) (?:of \w+ )?(?:(?:is|are|\w+ly) )?" + rf"(?:{_CEKIMLI}|{_YALIN})\b")), re.I)
# Aletle vurulan iş tek hareket değil, süren bir iştir. "Is finished within a second or two" deyince adam baltayı bir buçuk saniyede indirdi, kalan üç buçuk saniye
# kameraya dönüp boş durdu; savrulurken balta iki ağızlı oldu ve hiçbir şeye değmedi (31 Aralık, b5t229ac). Sonucu yazılan vuruş (kırılır, devrilir) bir kez olur.
_ALET = r"(?:axe|hatchet|(?:sledge)?hammer|mallet|pick(?:axe)?|crowbar|adze|maul)"
_VURULAN_AD = (r"(?:(?:the|an?|his|her|their)\s+)?((?:(?!(?:with|and|as|in|on|of|at|to|until|while|into|over|along|across|through|down|up|off|away|out|back|by|for|from|like|against)\b)[\w-]+\s+){0,3}?"
               r"(?!(?:with|and|as|in|on|of|at|to|until|while|into|over|along|across|through|down|up|off|away|out|back|by|for|from|like|against)\b)[\w-]+)"
               r"(?=\s+(?:with|and|as|in|on|of|at|to|until|while|again|above|below|before|beneath|behind|beside|that|which|over|from|by|into|onto|through|under|against|across|along|for|one|\w+ly)\b|\s*[,.;]|\s*$)")
_BELIRLI = r"(?=(?:the|an?|his|her|their)\s)"
_ALETLE = rf"(?:the|an?|his|her)\s+(?:[\w-]+\s+){{0,3}}?{_ALET}"
_SONRA = r"(?:(?:away|down|hard|again|repeatedly|\w+ly)\s+)*"
_VURULAN = tuple(re.compile(x, re.I) for x in (
    rf"\b(?:swing|bring|slam|smashe|drive|strike|hit)s\s+{_ALETLE}\s+{_SONRA}(?:at|into|against|on|onto|through)\s+{_BELIRLI}{_VURULAN_AD}",        # swings the axe into the beam
    rf"\b{_ALET}\s+(?:strikes|hits|smashes|slams|bites|pounds)\s+{_SONRA}(?:(?:at|into|against|on|onto|through)\s+)?{_BELIRLI}{_VURULAN_AD}",         # the hammer strikes the anvil
    rf"\b(?:strikes|hits|smashes|striking|hitting|smashing)\s+{_SONRA}(?:(?:at|into|against|on|through)\s+)?{_BELIRLI}{_VURULAN_AD}",                 # strikes the beam (aletle)
    rf"\b(?:hammers|chops|pounds|hacks(?!\s+into\b))\s+{_SONRA}(?:(?:at|into|against|on|through)\s+)?{_VURULAN_AD}",                                  # chops vegetables
    rf"\b(?:hammering|chopping|pounding|hacking(?!\s+into\b))\s+{_SONRA}(?:(?:at|into|against|on|through)\s+)?{_BELIRLI}{_VURULAN_AD}"))              # keeps hammering the nail
_ALETLI = re.compile(rf"\b(?:with|using|swings?|swinging|raises|lifts)\s+{_ALETLE}\b|\b(?:strikes|hits|smashes)\s+with\s+{_ALETLE}\b", re.I)
_BOS_VURUS = re.compile(rf"\b(?:hammers|chops|pounds|hacks)\s+away\b[^.;]*\b{_ALET}\b|\bswings\s+{_ALETLE}(?=\s*(?:[.,;]|$)|\s+(?:again|over and over|repeatedly|hard|down|downward|upward|with all)\b)", re.I)
# Kendisi vuran (yağmur, dalga, kalp, ayak, nal) ve vurulan iş sayılmayan (fren, düğme, yol, sunucu, omuz) şeyler
_VURAN_DOGA = re.compile(r"\b(?:rain|hail|sleet|waves?|surf|wind|gale|storm|thunder|sea|water|sun|heat|hearts?|heartbeat|pulse|blood|headache|music|drums?|bass|feet|foot|footsteps|boots|shoes|paws|hoof|hooves|horses?|horsemen|riders?|"
                         r"stallion|mare|herd)\b", re.I)
_VURUS_DEGIL = re.compile(r"\b(?:brakes?|buttons?|switch(?:es)?|pedals?|gas|keyboard|keypad|piano|road|track|trail|street|path|pavement|sidewalk|tarmac|asphalt|server|system|computer|network|account|database|code|"
                          r"mainframe|terminal|firewall|laptop|phone|shoulders?|palm|fist|fists|air|waves?|pose|note|chord|match|deal|bell|gong|drums?|ball)$", re.I)
_YURUR = re.compile(r"(?:^(?:[\w'’-]+\s+){1,3}?|\b(?:and|then|he|she|they|while|,)\s+)(?:\w+ly\s+)?(?:walk|run|sprint|stride|march|rush|ride|race|flee|hurrie|leave|stroll|wander|gallop|jog|trudge|climb)s\b", re.I)
_SONUCLU = re.compile(r"\b(?:break(?:s|ing)|broke\w*|shatter\w*|splits?|splitting|snap(?:s|ping)|collaps\w*|gives? way|crack(?:s|ing)? open|burst\w*|falls?|topples?|explod\w*|throw(?:s|ing)?|once|one (?:last|final|single)|final(?:ly)?|last)\b", re.I)
VURMA_FIILI = re.compile(r"\b(?:swing|strike|hammer|chop|hack|pound|smashe|slam|hit|bring)s\b", re.I)
_YAN = re.compile(r"\s+(?:as|while|when|before|until|where|like|because|so that)\s+", re.I)
_ON_BAS = re.compile(r"(?:As|While|When|After|Before|Once|With|In|On|At|Under|Beneath|Inside|Outside|Behind|Beside|Near|Among|Between|Above|Below|Through|Across|From|Amid)\b", re.I)
_BIRLESIK = re.compile(r"\bslow-(?!motion)[a-z]+\s*", re.I)
_YAVAS = re.compile(r",?\s*\b(?:in|with)\s+(?:super |extreme )?slow[- ]motion\b|\b(?:slow[- ]motion|slowly|slow|gradually|unhurriedly)\b(?:\s+(?:and|but)\b|,(?=\s+\w+\s))?", re.I)
_DURAGAN = re.compile(r"\bfilm (?:still|frame)\b", re.I)
_DEKOR = re.compile(r"\b(?:textures?|foreground|background|sounds? of|graffiti|marking the end|(?:film|wood|fine) grain|\d+ ?mm|(?:anamorphic|telephoto|wide-angle|macro) lens|scent|palette|"
                    r"(?:sun|moon)?light (?:source|from|pours|streams|catches|spills))\b", re.I)
# Worker'daki KAMERA kalıbıyla aynı: "water shot out", "handheld lantern" kamera değildir
_KAMERA = re.compile(r"\b(?:camera|close-up|dolly|steadicam|push(?:es|ing)?[- ]in|crane[sd]? (?:up|down)|(?:handheld|tracking) (?:shot|move|movement|framing)"
                     r"|shot(?! (?:out|up|through|across|past|forward|off|into)\b))\b", re.I)
_SABIT_KAMERA = re.compile(r"\b(?:static|locked(?:[- ](?:off|down))?|fixed|motionless|still) (?:\w+[- ]){0,3}(?:camera|shot|frame)\b|\bcamera (?:(?:is|stays|remains|holds|sits|rests|stands) )?(?:perfectly |completely )?"
                           r"(?:static|locked|fixed|still|steady|motionless)\b", re.I)
_GIYSI = re.compile(r"\b(?:wears?|wearing|dressed|clad)\b", re.I)
# Dönünce insana ya da başka türe kaymasın: insan olmayan kahramanın tür ve malzeme cümlesi düşmez
_INSAN = re.compile(r"\b(?:man|woman|boy|girl|child|male|female|person|lady|guy|teenager|men|women|father|mother|worker|soldier|knight|king|queen)\b", re.I)
_YAPAY = re.compile(r"\b(?:android|robot\w*|cyborg|humanoid|mechanical|creature|alien)\b", re.I)
_YUZ = re.compile(r"\b(?:eyes?|hair|beard)\b", re.I)
_YUZUN = re.compile(r"\b(?:face|eyes?|\w*eyed|beard|mo?ustache|stubble|freckles?|wrinkles?|cheeks?|cheekbones|jaw|jawline|nose|lips?|(?:eye)?brows?|smile|muzzle|snout|beak)\b", re.I)
_YUZ_DISI = re.compile(r"\b(?:hair\w*|braids?|bun|wears?|wearing|dressed|clad|coat|jacket|cloak|cape|hood|hat|cap|scarf|shirt|dress|mane|fur|feathers?|scales|shell|wings?)\b", re.I)
# Kahramanı anlatan ama eylem taşımayan cümle: "Wears a ...", "His hair is ...", "He has ...", "She is a ..." ("He is running" değil)
_TARIF = re.compile(r"(?:His|Her|Its|Their|Wears|Wearing|Dressed|Has)\b", re.I)
_DURUM = re.compile(r"\s+(?:has|have|wears?|carries|(?:is|are)(?! \w+ing\b))\b", re.I)
_YER = re.compile(r"\b(?:takes place|interior|inside|elsewhere|village|city|town|streets?|alley|\w*rooms?|kitchen|office|house|home|building|apartment|forest|woods|jungle|swamp|meadow|mountains?|"
                  r"hills?|valley|canyon|cliffs?|desert|dunes?|beach|sea|ocean|reef|harbou?r|dock|pier|coast|island|river|lake|glacier|volcano|rooftops?|station|ship|boat|train|cave|castle|temple|palace|"
                  r"cathedral|church|ruins|tower|lighthouse|market|shop|store|bakery|caf[eé]|restaurant|library|museum|theat(?:er|re)|hall|hallway|corridor|cellar|attic|basement|field|farm|barn|"
                  r"garden|park|school|hospital|laboratory|lab|factory|workshop|warehouse|garage|hangar|cabin|cockpit|road|highway|bridge|sky|space|planet|night|noon|midday|morning|afternoon|"
                  r"evening|dusk|dawn|twilight|sunset|sunrise)\b", re.I)
# Kişinin tarifi 45 sözcükte kesilince önlük ve üstündeki turuncu yama klip metnine hiç girmedi, yama klip içinde kayboldu (30 Aralık, alz5c0g9). Worker tek renkli
# işareti ("one bright crimson scarf") hep en sona yazar: sınırı aşan tarifte sondaki söz değil, ondan öncekiler düşer.
# Yerin cümlesi 25 sözcükte kesilince "floor slick with rising flood water" metne girmedi, evi su basan sahnenin yeri klipte kuruydu (31 Aralık, b5t229ac).
EYLEM_SOZCUK, KISI_SOZCUK, GORUNUM_SOZCUK, YER_SOZCUK = 70, 90, 45, 60
# Ana nesnenin tarifi klibe giden metinde yoktu: balıkçının sandalındaki branda metinde geçmeyince 2,3. saniyede kayboldu (25 Aralık,
# gerçek kart); ilk karesinde kısa ve kalın çizilen kehribar şişe klip içinde uzun bir bira şişesine döndü (30 Aralık, alz5c0g9, 0,05 ve 1,5. saniye). MERT_NESNE_METNI=0 kapatır.
_BOYU = re.compile(r",?\s*\b(?:(?:about|roughly|nearly|almost) )?(?:as [\w-]+ as|the size of|no (?:bigger|larger) than)\b[^,.]*", re.I)
# Tarifteki hâl sözü ilk karede zaten görünür, sahne onu her fiille bozabilir ("reads the letter", "the lantern glows"): hiç yazılmaz. Tireli sıfatın parçası hâl değildir ("cloth-wrapped handle").
_HALI = re.compile(r"\s*(?<![\w-])\b(?:(?:tightly|firmly|still|half|partly|neatly|carefully)[ -])?(?:(?:sealed|filled|wrapped|packed)(?: (?:with|in|by) (?!(?:with|and (?:an?|its|two))\b)[^\s,.]+(?: (?!(?:with|and (?:an?|its|two))\b)(?=\w)[^\s,.]+)*)?|"
                   r"stuffed(?: full)?|closed|open(?:ed)?|shut|(?:un)?(?:locked|lit|folded|rolled|opened)(?: up)?(?! into\b)|glowing|burning|flickering|intact|unbroken|empty|full(?! moon))(?= |,|\.|$)", re.I)
_BOL = re.compile(r"[,.;]|\b(?:with|on|in|of|and|at|for|by|over|under|that|its|an?|the|one|two|[\w-]+ed)\b", re.I)
_PARCA_DEGIL = set("half side sides end ends top bottom back front edge edges middle center surface size shape color pattern light hand".split())
# Nesnenin hâlini değiştiren iş: tarifi ("a closed box", "an unlit lantern") artık doğru olmayabilir. Fiil nesnenin hemen önünde ya da
# ardındadır: "pulling the rowboat by the broken rope" sandalı değiştirmez.
_HAL = (r"(?:(?:un)?lock(?:s|ed|ing)?(?! on)|(?:un)?(?:open|fold|roll|wrap|seal|cover|button|buckle|latch|plug|cork)(?:s|ed|ing)?|clos(?:es?|ed|ing)|shut(?:s|ting)?|br(?:eaks?|oken?|eaking)|"
        r"snap(?:s|ped|ping)?|(?:shatter|crack|crumple|crumble|splinter|burst|explode|collapse|melt|burn|ignite|flicker|flare|dim|empty|fill|spill|crush|smash|"
        r"split|dent|tear|rip|soak|freeze|untie|loosen|light)(?:s|es|d|ed|ing|ting|ping)|exploding|collapsing|igniting|flaring|freezing|burnt|torn|tore|lit|unlit|untying|empties|emptied|frozen|froze|"
        r"empty|(?:falls?|fell|falling|comes?|coming|came) (?:apart|off|loose)|goes (?:out|dark))")


def _temizle(metin: str) -> str:
    metin = _YAVAS.sub("\0", _BIRLESIK.sub("\0", metin))
    # Silinen sözün önündeki "a/an" yeni komşusuna uyar; metnin geri kalanına dokunulmaz ("an hour", "a one-eyed cat")
    metin = re.sub(r"\b([Aa])n?\s+\0\s*(?=(\w))", lambda m: m[1] + ("n " if m[2].lower() in "aeio" else " "), metin).replace("\0", "")
    metin = re.sub(r"\s+([,.;!?])", r"\1", re.sub(r"\s{2,}", " ", metin))
    metin = re.sub(r",+(?=[.;!?])", "", metin)
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m[1] + m[2].upper(), metin.strip())


def _cumleler(metin: str) -> list[str]:
    return [c for c in re.split(r"(?<=[.!?])\s+", metin.strip()) if c]


def _kisalt(cumle: str, sinir: int) -> str:
    """Uzun cümleyi sınırı aşmadan önceki son virgülde bitirir."""
    if len(cumle.split()) <= sinir:
        return cumle
    bas = " ".join(cumle.split()[:sinir])
    return (bas.rsplit(",", 1)[0] if "," in bas else bas).rstrip(",;: ") + "."


def _kisi_kisalt(cumle: str) -> str:
    p = cumle.split(", ")
    while len(" ".join(p).split()) > KISI_SOZCUK and len(p) > 3:
        p.pop(-2)
    return _kisalt(", ".join(p), KISI_SOZCUK)


def _hizli(cumle: str) -> bool:
    """Öznenin yaptığı iş hızlı mı? Yan cümledeki ("as the wave crashes") ve girişteki ("With the storm crashing, ...") hız sayılmaz."""
    p = re.split(r"[,;:]\s*", _SAHTE_HIZ.sub(" ", cumle))
    if len(p) > 1 and _ON_BAS.match(p[0]):
        p.pop(0)
    while len(p) > 1 and (len(p[0].split()) <= 3 or re.match(r"(?:\w+ly )?\w+ing\b", p[0])) and not _HIZLI.search(p[0]):      # "Suddenly, ...", "Breathing hard, ..."
        p.pop(0)
    return bool(_HIZLI.search(_YAN.split(p[0])[0]) or any(_HIZLI.match(re.sub(r"^(?:and |then )+", "", x)) for x in p[1:]))


def vurulan(cumle: str) -> str:
    """Aletle üst üste vurulan şey: "He swings the axe as he strikes the wooden beam" -> "the wooden beam", "He chops vegetables" -> "the vegetables". Vuran yağmur, dalga,
    ayak ise, vururken yürünüyorsa, sonucu yazılıysa ya da insana, hayvana, frene, düğmeye vuruluyorsa ""."""
    from otonom_denetci import _INSANLAR

    if _SONUCLU.search(cumle) or _YURUR.search(cumle):
        return ""
    canli = "|".join(" ".join(a for *_, a in HAYVANLAR).split())
    canli = re.compile(rf"\b(?:{_INSANLAR}|{canli}|him|her|them|heads?|face|chest|back|enemy|enemies|crowd)\b", re.I)
    if re.search(r"\b(?:strikes|hits|smashes|pounds) (?:him|her|them)\b(?!\s+[a-z]+)", cumle, re.I):
        return ""
    for no, kalip in enumerate(_VURULAN):
        if no == 2 and not _ALETLI.search(cumle):
            continue
        for m in kalip.finditer(cumle):
            once = re.split(r"[,;]|\b(?:and|as|while|then)\b", cumle[:m.start()])[-1]
            if _VURAN_DOGA.search(once) or re.search(rf"\b{_ALET}$|ly$", m[1], re.I):
                continue
            return "" if _VURUS_DEGIL.search(m[1]) or canli.search(m[1]) else f"the {m[1]}"
    return "the same spot" if _BOS_VURUS.search(cumle) else ""


def _vuruslu(eylem: str) -> str:
    """Vuruşun klibin sonuna kadar sürdüğünü ve değdiği yeri söyleyen cümle, vuran cümlenin ardına."""
    c = _cumleler(eylem)
    if c and (yer := vurulan(c[0])):
        c.insert(1, f"Blow after blow lands on {yer}, and the work goes on until the very last moment.")
    return " ".join(c)


def _tempo(eylem: str) -> str:
    """Eylemin ilk cümlesine göre tempo cümlesi. Sabit kamera isteyen sahnede kameranın hareketi istenmez."""
    if vurulan((_cumleler(eylem) or [""])[0]) or not _hizli((_cumleler(eylem) or [""])[0]):
        return SAKIN_TEMPO
    return TEMPO.removesuffix(KAMERA_TEMPO) if _SABIT_KAMERA.search(eylem) else TEMPO


def _isi(cumle: str, kahraman: str) -> bool:
    """_isini_soyler, bir de virgülsüz giriş: "With both hands he steadies the rim"."""
    ad = (adlari(kahraman) or [""])[0]
    if (s := re.match(rf"The\s+((?:[\w-]+\s+){{1,2}}){re.escape(ad)}\b(?!['’-])", cumle, re.I)) and ad and all(x in kahraman.lower() for x in s[1].lower().split()):
        cumle = f"The {ad}{cumle[s.end():]}"        # "The elderly woman drapes ...": iki kişilik sahnede kahraman sıfatıyla anılır
    return _isini_soyler(cumle, kahraman) or bool(re.match(r"(?:With|Using)\s+(?:(?!(?:he|she|they)\b)[\w'’-]+\s+){1,5}(?:he|she|they)\s+(?!(?:is|are|was|were|has|have|wears?|seems?|looks|remains?)\b)[a-z]+", cumle, re.I))


# Filme çekilemeyen cümle: "He thinks of Mira", "Kenan hears a faint cry". Yerini çekilebilen bir cümle alsın; "feels along the wall" bir harekettir
_GORUNMEZ = re.compile(r"(?:[\w'’-]+,?\s+){1,4}?(?:thinks?|remembers?|recalls?|knows?|reali[sz]es?|hopes?|wonders?|believes?|imagines?|understands?|wishes|hears?|senses?|"
                       r"feels?(?!\s+(?:along|around|about|for|under|across|his\s+way|her\s+way)\b))\b", re.I)


# "He lunges forward, both arms pressing the cloth into the crack": ilk karede kişi işin başında, elleri işin üstündedir. Klip hamleyi de çizmek isteyince adamın
# bacağı suyun üstüne savruldu, tempo da "fast, energetic" oldu (1 Ocak, clbi6f7x). Silahla hamle gerçek harekettir, kalır
_HAMLE = re.compile(r"\b(?:lunge|surge)(s|ing)(?=(?:\s+(?:forward|down(?:ward)?|in|over|(?:toward|to)s?\s+the\s+[\w-]+)){0,2},\s+(?:(?:(?:both|his|her|their|the)\s+(?:of\s+(?:his|her|their)\s+)?)(?:\w+\s+)?"
                    r"(?:hands?|arms?|palms?|fingers|fists?|shoulders?|weight)\s+)?(?:\w+ly\s+)?(?:press|push|pull|grip|grasp|clutch|hold|clamp|wrapped|wrap|pin|brac|jam|stuff|wedg|ram|shov|squeez|plug)\w*\b"
                    r"(?![^.;]*\b(?:sword|spear|blade|lance|bayonet|rapier|knife|dagger|staff|axe)\b))", re.I)


def _eylem(metin: str, kahraman: str = "") -> str:
    """Eylemin kendisi: ilk cümle ve kamera cümlesi hep kalır. Senaryoda ikinci ve üçüncü cümle eylemin sürmesi ve tepkidir, sınıra
    sığarsa kalır; dokuyu, mekânı ve ışığı anlatan sonrakiler atılır: onlar ilk karede zaten çizili. Sonraki cümlede kahramanın bir işi varsa o önce
    alınır: "He bends, cupping the clear water in his hands" dördüncü cümleydi, klipte göçebe suya varıp elleri boş durdu (29 Aralık).
    Kahramanın sınıra sığmayan işi düşmez, virgülünde kısalır: "then pours ... onto the bubbling mixture, his arms extending ..."."""
    c = _cumleler(_temizle(metin))
    if not c:
        return ""
    kamera = next((i for i in reversed(range(1, len(c))) if _KAMERA.search(c[i])), 0)
    sozcuk = sum(len(c[i].split()) for i in {0, kamera})
    secilen = {0, kamera}
    isi = [i for i in range(3, len(c)) if kahraman and not _GORUNMEZ.match(c[i]) and _isi(c[i], kahraman)][:1]
    for i in [*isi, 1, 2]:
        if i >= len(c) or i == kamera or i in secilen or len(secilen - {0, kamera}) >= 2 or _DEKOR.search(c[i]) or _GORUNMEZ.match(c[i]):
            continue
        if sozcuk + len(c[i].split()) > EYLEM_SOZCUK and kahraman and _isi(c[i], kahraman) and "," in " ".join(c[i].split()[8:max(8, EYLEM_SOZCUK - sozcuk)]):
            c[i] = _kisalt(c[i], EYLEM_SOZCUK - sozcuk)
        if sozcuk + len(c[i].split()) <= EYLEM_SOZCUK:
            sozcuk += len(c[i].split())
            secilen.add(i)
    return " ".join(c[i] for i in sorted(secilen))


_BAKIS = re.compile(r"\b(?:eyes?|gaz(?:e[sd]?|ing)|star(?:es|ing)|glanc(?:es|ing)|look(?:s|ing)?|watch(?:es|ing)?|peer(?:s|ing)?|squint(?:s|ing)?|blink(?:s|ing)?|eyelids|face|head(?!-)|reads?|reading|asleep|sleep(?:s|ing)?)\b", re.I)
_BAKILAN = re.compile(r"(?:^|,\s+|\band\s+)(?:(?:his|her|its|their)\s+)?(?:[\w-]+\s+)?(?:eyes|gaze|face|stare)\s+(?:(?:stays?|remains?|is|are|still)\s+)*(?:(?:fixed|locked|set|trained|riveted|focused)\s+(?:up)?on|tracks?|tracking|follow(?:s|ing)?)"
                      r"\s+((?:the|his|her|its|their|an?)\s+[^,.;]+?)(?=\s+(?:that|which|while|as|and|with)\b|[,.;]|$)", re.I)
# Bakışın öteki yazılışları: "eyes on the flour", "eyes scan the tracks", "She looks down at the letter". Bir anlık bakış ("glances", "turns and looks") sayılmaz
_HEDEFE = (r"\s+(?!(?:his|her|its)\s+shoulder\b)((?:(?:the|his|her|its|their|an?|both|two|three)\s+[^,.;]+?|him|her|them|(?-i:[A-ZÇĞİÖŞÜ][\w-]+))"
           r"(?=\s+(?:that|which|while|as|and|with|until|before|when|by|towards?|rise|fall|burn|grow|glow|move|drift|fade|float|fly|run|walk|sway|spin|open|close|settle|sink|climb|approach|pass|vanish|disappear|dance|flicker|swing|"
           r"boil|melt|tie|work|play|sleep)\b|['’]s\b|[,.;]|$))")
_BAKTIGI = [re.compile(x + _HEDEFE, re.I) for x in (
    r"\b(?:eyes|gaze|stare)\s+(?:\w+\s+)?(?:(?:stays?|remains?|is|are|still|and)\s+)*(?:(?:\w+ly\s+)?(?:fixed|locked|set|trained|riveted|focused|lowered|glued|intent|resting|rests?|linger(?:s|ing)?|focus(?:es)?)\s+)?(?:\w+ly\s+)?(?:(?:up)?on|down\s+(?:at|on|to))",
    r"\b(?:eyes|gaze|stare)\s+(?:lowered\s+to|(?:scan|sweep|search|study|studie|examine|inspect|watch|trace|read)(?:s|es|ing)?(?:\s+(?:across|over|along))?|scanning|sweeping(?:\s+(?:across|over|along))?|follow(?:s|ing)?|track(?:s|ing)?)",
    r"\b(?:he|she|it)\s+(?:\w+ly\s+)?(?:(?:looks?|stares?|gazes?|peers?|squints?)\s+(?:(?:\w+ly|down|up|out|closely|hard)\s+)*(?:at|into|toward|towards|over|across)|watches|studies|examines|inspects|reads)")]


# "The boy looks at the needle": aynı cinsten iki kişide zamir olmaz, ad yazılır. "The window looks over the valley" bakış değildir
_ADIYLA = re.compile(r"(?:^|,\s+|\b(?:and|while|as)\s+)((?-i:[Tt]he)\s+(?:[\w-]+\s+){0,2}?[\w-]+|(?-i:(?!(?:The|He|She|It|They|His|Her|Its|Their|This|One)\b)[A-ZÇĞİÖŞÜ][\w-]+))\s+(?:\w+ly\s+)?"
                     r"(?:(?:looks?|stares?|gazes?|peers?|squints?)\s+(?:(?:\w+ly|down|up|out|closely|hard)\s+)*(?:at|into|towards?|along)|watches|studies|examines|inspects|reads)", re.I)
_ADIYLA_BAKTIGI = re.compile(_ADIYLA.pattern.replace("((?-i:[Tt]he)", "(?:(?-i:[Tt]he)", 1) + _HEDEFE, re.I)
# "The patient sits still and looks at him", "The dog guards the bags, looking toward the open door": durup baktığı yer. Durup, dönüp, kalkıp bakan sayılmaz
_ISI_ARASINDA = re.compile(r"^(?!.*\b(?:stop|paus|freez|rais|halt|rush|run|jump|stand\w*\s+up|sits?\s+down)\w*\b.*\blook)(?-i:The\s+(?:[\w-]+\s+){0,2}?[\w-]+|He|She|It|(?!(?:The|They|His|Her|Its|Their|This|One)\b)[A-ZÇĞİÖŞÜ][\w-]+)\s+\w+s\b"
                           r"(?:(?!\b(?:and|as|while)\s+(?:the|he|she|it|they|his|her|its|an?|(?-i:[A-ZÇĞİÖŞÜ])\w+)\b)[^.;])*?(?:\band\s+(?:watches|(?:looks|stares|gazes|peers)\s+(?:(?:\w+ly|down|up|out|closely|hard)\s+)*(?:at|into|towards?|along))|"
                           r",\s+(?:watching|(?:looking|staring|gazing|peering)\s+(?:(?:\w+ly|down|up|out|closely|hard)\s+)*(?:at|into|towards?|along)))" + _HEDEFE, re.I)


# "the faint, moist camel tracks": virgül bakılan yerin sonu değildir
_IKI_SIFAT = re.compile(r"\b((?:the|his|her|its|their|an?)\s+(?:faint|old|ancient|small|tiny|little|big|large|huge|long|short|narrow|wide|tall|deep|dark|pale|bright|dim|cold|warm|hot|wet|damp|dry|rough|smooth|worn|"
                        r"weathered|rusty|rusted|dusty|muddy|cracked|broken|torn|faded|heavy|thin|thick|steep|soft|sharp|white|black|red|blue|green|yellow|brown|gr[ae]y|golden|silver)),\s+"
                        r"(?=[\w-]+\s+[\w-]+)(?!(?:his|her|its|their|the|an?|and|with|as|jaw|lips?|mouth|brows?|breath|teeth|shoulders|arms|hands|fingers|head|chin|face)\b)", re.I)


def baktigi(eylem: str) -> tuple[str, str] | None:
    """Kişinin klip boyunca baktığı yer ve kimin baktığı: ("the flour", "his")."""
    c = [_IKI_SIFAT.sub(r"\1 ", x) for x in _cumleler(eylem) if not _KAMERA.search(x)]
    m, cumle = next(((m, x) for k in (_BAKILAN, *_BAKTIGI, _ADIYLA_BAKTIGI, _ISI_ARASINDA) for x in c if (m := k.search(x))), (None, ""))
    if not m or m.re is not _BAKILAN and re.search(r"\b(?:turn|glanc|lift(?:s|ing)? (?:his|her|its) (?:head|eyes)|then|sudden|finally|for a moment|briefly)\w*\b", cumle[:m.start(1)], re.I):
        return None
    if m.re is _ADIYLA_BAKTIGI:
        return m[1], f"{_ADIYLA.match(m[0])[1]}'s"
    if m.re is _ISI_ARASINDA and not re.match(r"(?:He|She|It)\b", cumle):
        return m[1], re.match(r"((?:The\s+(?:[\w-]+\s+){0,2}?)?[\w-]+)\s+\w+s\b", cumle)[1] + "'s"
    if ad := re.search(r"\b((?:the\s+(?:[\w-]+\s+){0,2}?[\w-]+|(?-i:[A-ZÇĞİÖŞÜ]\w+))['’]s)\s+(?:eyes|gaze|face)\b", cumle[:m.start(1)], re.I):
        return m[1], ad[1]
    kim = re.search(r"\b(?:he|his|she|her|its?)\b", m[0][:m.start(1) - m.start()], re.I) or re.search(r"\b(?:he|his|she|her|its?)\b", cumle, re.I) or re.search(r"\b(?:he|his|she|her)\b", eylem, re.I)
    return m[1], {"h": "his", "s": "her", "i": "its"}[kim[0][0].lower()] if kim and kim[0].lower() != "her" else "her" if kim else ""


# "eyes bright with relief" gözün hâlidir, yeri değil: sahnenin tek bakış sözü buysa kişi yine kameraya bakıyordu (31 Aralık, bipddbg3, son üç saniye)
_GOZUN_HALI = re.compile(r"\b(?:eyes?|gaze|face)\s+(?:(?:is|are|still|now|\w+ly)\s+)*(?:bright|wide(?:ns?|ning|ned)?|narrow(?:s|ing|ed)?(?!\s+to\b)|shin(?:es?|ing)|gleam(?:s|ing)?|glisten(?:s|ing)?|sparkl(?:es?|ing)|glow(?:s|ing)?|lit|alight|"
                         r"tense|calm|soft(?:ens?|ening|ened)?|brighten(?:s|ing|ed)?|light(?:s|ing)?\s+up|full|filled|flushed|pale|wet|damp|determined)\b(?!\s+(?:as|at|on|upon|toward\w*|by|from)\b)|"
                         r"\b(?:smiles?|grins?|relief|joy|tears?|sweat|light|glow|shadows?|water|rain|snow|dust|soot)\b[^.,;]*?\b(?:across|over|on|down|to|up)\s+(?:his|her|their)\s+(?:[\w-]+\s+)?(?:face|eyes)\b", re.I)
# Kucağına aldığına, tuttuğuna, beslediğine bakar; kaçtığına ya da peşinden gittiğine değil
_ONU = r"((?:(?:the|his|her|their|an?)\s+(?:[\w-]+\s+){0,2}?)?(?:ADLAR))\b"
_KISIYE_IS = (
    r"\b(?:lift|hold|hug|embrac|carr|cradl|comfort|help|pat|strok|pet|feed|groom|brush|wash|bandag|sooth|steady|steadi|support|kiss|rock|nurs|examin|tend|wrap|cover|dress)(?:s|es|ies|ing|ting|ning|ying)?\s+(?:up\s+)?"
    + _ONU + r"(?!['’-])",
    # "drapes the blanket over Yusuf's shoulders", "hands the bread to the boy", "gives the boy a coin": işin vardığı kişi
    r"\b(?:drap|wrap|plac|put|lay|tuck|slip|settl|fasten|hang|t(?=ie|y)|button|pin)(?:s|es|ies|ing|ting|ping|ying)?\s+[^.,;]*?\b(?:over|around|on|onto|about|across|in|into)\s+"
    + _ONU + r"['’]s?\s+(?:[\w-]+\s+)?(?:shoulders?|head|neck|back|hair|chest|arms?|wrists?|hands?|palms?|fingers?|waist|coat|collar|lap|chin)\b",
    r"\b(?:touch|cup|caress|strok|brush|wip|dab|clean|wash|kiss|pinch)(?:s|es|ing)?\s+(?:[^.,;]*?\s)??" + _ONU + r"['’]s?\s+(?:[\w-]+\s+)?(?:cheeks?|face|forehead|brow|chin|nose|tears?|eyes|hair|head)\b",
    r"\b(?:hand|giv|offer|pass|show|hold|bring|present|extend)(?:s|es|ing)?\s+[^.,;]*?\b(?:to|towards?)\s+" + _ONU + r"(?!['’-])",
    r"\b(?:hand|giv|offer|pass|show|bring)(?:s|es|ing)?\s+" + _ONU + r"\s+(?:the|an?|his|her|their|some)\s")


def _isin_kisisi(cumle: str, adlar) -> str:
    """İşin yöneldiği kişi ya da hayvan, bakışa yazılacak hâliyle: "the grandson", "Yusuf"; yoksa ""."""
    ad = "|".join(map(re.escape, adlar)) or "-"
    m = next((m for k in _KISIYE_IS if (m := re.search(k.replace("ADLAR", ad), cumle, re.I))), None)
    if not m or re.match(rf"\s*(?:,|and\b)\s+(?:the|his|her|their|{ad})\b", cumle[m.end(1):], re.I):       # iki kişiye birden sarılan birine bakmaz
        return ""
    ad = m[1].split()[-1]
    return ad if ad[0].isupper() else f"the {ad}"


def _anilanlar(tarif: str, kahraman: str = "") -> list[str]:
    """Kişinin sahnede geçebilecek adları: "Yusuf, an 8-year-old boy with ..." -> ["Yusuf", "boy"]. Kahramanla ortak olan söz ("woman") sayılmaz."""
    from otonom_denetci import _INSANLAR

    tur = re.search(rf"\b(?:{_INSANLAR})\b", " ".join((_cumleler(tarif) or [""])[0].split(",")[:2]), re.I)
    return [x for x in dict.fromkeys([*_ozel_ad(tarif), *adlari(tarif), *([tur[0].lower()] if tur else [])]) if x and x.lower() not in {y.lower() for y in adlari(kahraman)}]


def _onun(kahraman: str) -> str:
    """Cümlede zamir yoksa kahramanın tarifinden: "Her", "His"; belli değilse "The captain's"."""
    m = re.search(r"\b(?:(woman|girl|lady|mother|grandmother|sister|daughter|queen|princess|widow|bride|wife|nun|her)|man|boy|father|grandfather|brother|son|king|prince|monk|husband|his)\b",
                  (_cumleler(kahraman) or [""])[0], re.I)
    return f"The {(adlari(kahraman) or ['person'])[0]}'s" if not m else "Her" if m[1] else "His"


def _yaninda_ne_yapiyor(cumle: str, adlar) -> str:
    """Cümleden yanındakinin yaptığı ve onun başı, yüzü çıkar: "as Emine watches from the doorway" kahramanın bakışı değildir."""
    if not adlar:
        return cumle
    o = rf"(?:(?:the|his|her|their|an?)\s+(?:[\w-]+\s+){{0,2}}?)?(?:{'|'.join(map(re.escape, adlar))})\b"
    if re.match(rf"{o}(?!['’-])", cumle, re.I):
        return ""
    cumle = re.sub(rf"\b{o}\s+(?:\w+ly\s+)?(?!(?:is|has|across|towards|as|always)\b)\w+(?:s|ing)\b[^.,;]*", " ", cumle, flags=re.I)
    return re.sub(rf"\b{o}['’]s?\s+(?:[\w-]+\s+)?(?:head|face|eyes?|gaze)\b", " ", cumle, flags=re.I)


# Gözü elinde olan işler: kapı, perde, şemsiye açmak, fıçı yuvarlamak, ciğerini doldurmak, omzundaki karı silkmek değildir. Birden çok anlamı olan fiilde nesne sayılır
_NESNESI = r"\s+(?:the|an?|his|her|their|another|two|three)\s+(?:[\w-]+\s+){0,3}?"
_BEDENI = (r"(?:arms?|hands?|legs?|knees?|elbows?|shoulders?|hair|beard|face|eyes?|mouth|jaw|chin|forehead|brows?|cheeks?|teeth|lungs|head|neck|heels?|feet|foot|ankles?|fingers|coat|jacket|cloak|cape|scarf|shawl|blanket|"
           r"sleeves?|trousers|skirt|dress|mane|way|path)")
_EL_ISI = re.compile(
    rf"\b(?:(?:pour|cut|carv|slic|chop|stir|hammer|unlock|unwrap|unfold|fold|wrap|paint|sew|stitch|knead|mix|screw|polish|sharpen|assembl|repair|mend|weigh|measur|scrap|solder|weav|knit|engrav|sketch|brush)(?:s|es|ing|ting)"
    rf"(?=\s+(?!(?:through|across|between|around|on|at|in|off|out|away|back|up|down|past|along|towards?|to|into|open|shut|under|over|by|her\s+way|his\s+way)\b))(?!(?:(?!\bwith\b)[^.,;])*\b{_BEDENI}\b)|writ(?:es|ing)\b|"
    rf"(?:braid|plait|comb)(?:s|ing)(?=\s)|open(?:s|ing){_NESNESI}(?:letter|box|book|notebook|envelope|jar|drawer|case|locket|watch|parcel|package|chest|tin|pouch|purse|wallet|scroll|map)\b|"
    rf"roll(?:s|ing){_NESNESI}(?:dough|pastry|paper|parchment|sheet|scroll|map|bandage|clay|cigarette|yarn|wire)\b|"
    rf"fill(?:s|ing){_NESNESI}(?:cup|mug|glass|bowl|jar|bottle|flask|canteen|kettle|pot|lamp|lantern|pen|bag|sack|basket)\b|"
    rf"(?:un)?t(?:ies|ying){_NESNESI}(?:ends?|knot|ribbon|(?:shoe)?laces?|string|thread|bandage|bow|cord)\b|"
    rf"(?:turn|twist|pull)(?:s|ing){_NESNESI}(?:key|knob|dial|screw|page|valve|crank|lens|glove|bolt|thread|wire|cap|lid)\b|draw(?:s|ing){_NESNESI}(?:picture|line|circle|sketch|portrait|plan|symbol|letter)\b)", re.I)
# Eldeki eşyayı kaldıran, koyan, silen de ona bakar; başı eğik olmayabilir. Kendi bedenine, kapıya, silaha, taşıta uzanan el sayılmaz.
# Ölçüm (31 Aralık): 58 örnek filmin 305 sahnesinden 233'ünde yüzün yönü hiç yazmıyordu, elinde iş olanların yarısı bu listede yoktu
_KENDINE = rf"(?!(?:(?!\bwith\b)[^.,;])*\b(?:his|her|its|their)\s+(?:own\s+)?(?:[\w-]+\s+)?(?:{_BEDENI}|lips|ears?|chest|waist|hips?|pocket|palms?|lap)\b)"
_ESYA = (r"\s+(?:the|an?|his|her|their|one|two|three|another|more|some)\s+(?!(?:[\w-]+\s+){0,2}?(?:doors?|gates?|curtains?|shutters?|sails?|anchor|flag|rifle|gun|pistol|sword|spear|bow|weapon|shield|boat|raft|cart|wagon|sled|"
         r"sleigh|car|truck|bicycle|bike|ladder|reins|pace|speed|stairs|steps?|mirror|reflection|man|woman|boy|girl|child|baby|crowd|horse|dog|goat|sheep)\b)(?:[\w-]+\s+){0,4}?")
_ELIYLE = re.compile(
    rf"\b(?:(?:tighten|loosen|fasten|untangl|unroll|peel|pluck|scoop|sift|sprinkl|dip|trac|spread|crack|tap|rub|wip|clean|scrub|rins|grind)(?:s|es|ing|ping|ning)(?=\s+(?:the|an?|his|her|their|mud|dust|dirt|snow|rust|soot|ash|sand|flour|more|some)\s)|"
    rf"light(?:s|ing){_ESYA}(?:lantern|candle|lamp|match|stove|fire|torch|wick|oven)\b|pick(?:s|ing)\s+up(?={_ESYA}[\w-])|"
    rf"(?:lift|pull|tak|draw|slid|slip|eas|pr[iy]|fish|tug|gather|remov)(?:s|es|ing|ping|ging)(?={_ESYA}[\w-]+\s+(?:out|from|off|into|onto|between)\b)|"
    rf"(?:plac|set|lay|lower|put|arrang|stack|insert|press|fit|lean|return|balanc)(?:s|es|ing|ting)(?={_ESYA}[\w-]+\s+(?:on|onto|in|into|inside|under|beside|against|over|between|back|down)\b)|"
    rf"dig(?:s|ging)\s+(?:with|in|into|through|at)\b|reach(?:es|ing)\s+(?:into|inside)\b){_KENDINE}", re.I)
# İki eliyle çektiği, ittiği ağır şeye bakar: "He pulls the boat onto the sand" yazan sahnede çocuk son iki saniye kameraya baktı (31 Aralık, bvjcs0b9).
# Arkasından sürüklenen araba, kızak sayılmaz: onu çeken önüne bakar
_CEKTIGI = re.compile(r"\b(?:pull|drag|haul|heav|shov|push|roll|tug)(?:s|es|ing|ging)\s+(?:the|an?|his|her|their)\s+(?:[\w-]+\s+){0,3}?"
                      r"(boat|canoe|raft|log|crate|chest|barrel|boulder|stone|rock|beam|timber|trunk|net|wheel|lever|plank|sack|anchor|millstone|statue|column|block|slab|bell|cask|coffin|table|mattress|tree)\b(?!['’-])", re.I)
_GORMEZ = re.compile(r"\b(?:blind(?!s\b|ly\b|ing\b)|sightless|unseeing|blindfold\w*|bandaged\s+eyes|(?:dark|black|tinted)\s+glasses|sunglasses)\b", re.I)
# Yürürken, konuşurken, karşısındakine ya da uzağa bakarken gözü elinde değildir
_ELE_BAKMAZ = re.compile(r"\b(?:bow|wav|sing|danc|perform|speak|talk|say|shout|scream|call|laugh|smil|greet|hug|embrac|run|walk|climb|crawl|rid|driv|swim|jump|leap|aim|throw|point|arriv|enter|follow|camera|viewer|audience|crowd|"
                         r"behind (?:him|her|them)|above (?:his|her|their) head|steps? (?:into|through|onto|out|down|up)|goes|going|stair(?:s|case|way))(?:s|es|ing|ning|ping|ming)?\b", re.I)


def _bakisli(eylem: str, sahne: str, kahraman: str, yalniz: bool, yanindakiler=()) -> str:
    """Bakışın yeri klip metninde kalır. "His weathered face stays fixed on the flame" sınıra sığmayıp düşünce demirci klip boyunca kameraya baktı (30 Aralık, alz5c0g9,
    1,5-4,6. saniye). Sahne hiç söylemiyorsa ve tek başına elleriyle çalışıyorsa gözü elindedir; yürüyende, konuşanda, görmeyende, karşısında biri olanda bir şey eklenmez.
    yanindakiler: sahnedeki öteki kişilerin ve hayvanların adları; kucağına aldığı, beslediği birinin yüzüne bakar."""
    from otonom_denetci import _insan

    c = _cumleler(eylem)
    is_ = next((i for i, x in enumerate(c) if not _KAMERA.search(x) and _isi(x, kahraman)), None)
    # yanında biri varken yalnız kendi cümleleri okunur: "Yusuf smiles up at her" kadının bakışı değildir
    sozu = [_yaninda_ne_yapiyor(x, yanindakiler) for x in c if not _KAMERA.search(x)]
    govde = _GOZUN_HALI.sub(" ", " ".join(sozu))
    hepsi = [_yaninda_ne_yapiyor(x, yanindakiler) for x in _cumleler(_temizle(sahne)) if not _KAMERA.search(x)]
    tamami = _GOZUN_HALI.sub(" ", " ".join(hepsi))
    if is_ is None or _BAKIS.search(govde):
        return eylem
    m = next((m for x in _cumleler(_temizle(sahne)) if x not in c and not _KAMERA.search(x) and (m := _BAKILAN.search(x))), None)
    onun = re.search(r"\b(?:he|his|she|her|they|their)\b", c[is_], re.I)
    goren = not _BAKIS.search(tamami) and not _GORMEZ.search(f"{kahraman} {tamami}") and not _hizli(c[is_])
    kime = m[1] if m else _isin_kisisi(c[is_], yanindakiler) if goren and not re.search(r"\bpoint(?:s|ing)\b", c[is_], re.I) else ""
    onun_eli = ("Her" if onun[0].lower() in ("she", "her") else "Their" if onun[0][0].lower() == "t" else "His") if onun else _onun(kahraman)
    # iki kadın birlikteyken cümle "The elderly woman ties ..." diye başlar: "Her eyes" ötekinin gözü sanılmasın
    ozne = not onun and re.match(rf"The\s+(?:[\w-]+\s+){{0,2}}?{re.escape((adlari(kahraman) or ['-'])[0])}\b", c[is_], re.I)
    kimin = f"{ozne[0]}'s" if ozne else onun_eli
    isleri = [_yaninda_ne_yapiyor(x, yanindakiler) for x in c if not _KAMERA.search(x) and _isi(x, kahraman)]
    elinin = onun_eli.lower() if onun_eli in ("Her", "His", "Their") else "the"
    if kime:
        c.insert(is_ + 1, f"{kimin} eyes stay on {kime}.")
        return " ".join(c)
    if not goren or _insan(kahraman) != 1:
        return " ".join(c)
    # yalnız kendi işine bakılır: "Drops run down his moustache" koşmak değildir
    if (onun or ozne) and (yalniz or yanindakiler) and not _ELE_BAKMAZ.search(" ".join(isleri)):
        kendi = [(i, _yaninda_ne_yapiyor(x, yanindakiler)) for i, x in enumerate(c) if not _KAMERA.search(x) and _isi(x, kahraman)]
        isi = next((i for k in (_EL_ISI, _ELIYLE) for i, x in kendi if k.search(x)), None)
        if isi is not None:
            c.insert(isi + 1, f"{kimin} eyes stay on what {elinin} hands are doing.")
            return " ".join(c)
        if agir := next(((i, m[1]) for i, x in kendi if (m := _CEKTIGI.search(x))), None):
            c.insert(agir[0] + 1, f"{kimin} eyes stay on the {agir[1].lower()}.")
            return " ".join(c)
    benim = _onun(kahraman)
    sabit = _SABIT_BAKIS.search(" ".join(sozu))
    yer = sabit[1] if sabit else _yanindakine(" ".join(isleri), " ".join(x for x in c if not _KAMERA.search(x)), yanindakiler)
    if yer and (onun_eli == benim or benim.startswith("The ") and onun_eli != "Their"):          # "She reaches the tractor": erkek kahramanın işi değildir
        if is_ and not yer.startswith("what ") and not _yaninda_ne_yapiyor(c[is_ - 1], yanindakiler):
            kimin = f"The {(adlari(kahraman) or ['person'])[0]}'s"                           # "The grandson swims closer. He ...": "His eyes" torunun sanılmasın
        c.insert(is_ + 1, f"{kimin} eyes stay on {yer.format(elinin)}.")
    return " ".join(c)


# Hiçbir yere baktığı yazılmayan kişi kameraya döner. "His shoulders relax, a relieved smile spreads across his face" yazan son sahnede adam bir saniyede
# doğrulup döndü, dört saniye poz verdi; paltosunun görünmeyen önü de uydurulunca düğmeler çift sıra oldu (1 Ocak, cy4ya4ut). Elindeki işe, işi yoksa
# yanındakine bakar. Kameraya konuşan, yol alan, kulak veren, sarılan, yükünü arkasından çeken kişi sayılmaz
_BASKASINA = re.compile(r"\b(?:camera|viewer|audience|crowd|mirror|steer\w*|gallop\w*|trot\w*|mount\w*|dismount\w*|behind (?:him|her|them)|above (?:his|her|their) head|overhead|sky|horizon|listen\w*|hug(?:s|ging)?|embrac(?:es?|ing)|"
                        r"row(?:s|ing)?|mov(?:es?|ing) (?:together|towards?|from|across|through|along)|(?:push|pull|haul|drag)\w* (?:the|an?|his|her) (?:[\w-]+ ){0,3}?(?:sled|sledge|sleigh|cart|wagon|bicycle|bike|stroller|wheelchair|wheelbarrow|suitcase))\b", re.I)
# "eyes narrowed against the wind, fixed on the horizon": gözün hâliyle yeri aynı cümlede, aralarında virgül var
_SABIT_BAKIS = re.compile(r"\b(?:fixed|locked|trained|riveted) (?:up)?on ((?:the|his|her|their|an?) [^,.;{}]+?)(?= (?:that|which|while|as|and|with|before)\b|[,.;]|$)", re.I)
_ELDE = re.compile(rf"\b(?:(push|press|pull|wedg|knot|haul|thrust|brac|heav|shov|lift|hoist|secur|ti(?=e)|ty(?=i)|fasten|plug|seal|drag|squeez|wrap|tighten)(?:s|es|ing|ging)?|(grip|grasp|hold|clutch)(?:s|es|ing|ping)?|"
                   rf"reach(?:es|ing)? (?:out |down |up )?(?:towards?|into|for))\s+(?:the|an?|his|her|their)\s+(?!(?:[\w-]+\s+){{0,2}}?{_BEDENI}\b){_KENDINE}((?:[\w-]+\s+){{0,3}}[\w-]+)", re.I)


def _yanindakine(isleri: str, olay: str, adlar) -> str:
    """Yönü yazılmamış kişinin bakacağı yer: elindeki iş ("what {} hands are doing"), işi onunlaysa ya da işi yoksa olayda ilk anılan yanındaki ("the dog"); yoksa ""."""
    if _YUZU_GEZER.search(isleri) or _BASKASINA.search(isleri):
        return ""
    adi = re.compile(rf"\b(?:{'|'.join(map(re.escape, adlar))})\b(?!-)", re.I) if adlar else None
    yani = adi.search(olay) if adi else None
    for m in _ELDE.finditer(isleri):                # bir şeyi yalnız tutan kişi yanındakine bakar
        if not (adi and adi.search(m[3])) and not (m[2] and yani):
            return "what {} hands are doing"
    return "" if not yani else yani[0] if yani[0][0].isupper() else f"the {yani[0].lower()}"


# Yürüyen, konuşan, uzağı gösteren kişinin yüzü klip boyunca aynı yere dönük kalmaz
_YUZU_GEZER = re.compile(r"\b(?:walk|run|climb|crawl|rid|driv|swim|jump|leap|arriv|enter|leav|follow|point|aim|throw|danc|sleep|turn|shout|call|sing|wav|speak|talk|whisper|chas|rush|hurr|march|race|step|stroll|approach|wander)"
                         r"(?:s|es|ies|ing|ning|ping|ming|ed)?\b(?!\s+(?:stool|stone))", re.I)


def _yandakinin_isi(cumleler: list[str], adlar) -> str:
    """Sahnede öteki kişinin yaptıkları: "Yusuf holds up a spool", "as Emine watches from the doorway", "the boy's hands clutching the fur"."""
    o = rf"\b(?:(?:the|his|her|their|an?)\s+(?:[\w-]+\s+){{0,2}}?)?(?:{'|'.join(map(re.escape, adlar))})\b"
    isi = rf"{o}(?:['’]s?\s+(?:[\w-]+\s+){{0,2}}?(?:hands?|fingers|arms|eyes|gaze|face|head)\b|\s+(?:\w+ly\s+)?(?!(?:is|has|across|towards|as|always)\b)\w+(?:s|ing)\b)(?:(?!\b(?:as|while)\b)[^.,;])*"
    return " ".join(c if re.match(rf"{o}(?!['’-])(?!.*\b(?:as|while)\b)", c, re.I) else " ".join(m[0] for m in re.finditer(isi, c, re.I)) for c in cumleler)


_BIRLIKTE = re.compile(r"\b(?:they|both of them|the two of them)\s+(?:(?:all|both|\w+ly)\s+)?(?:gaze|look|stare|peer|watch)(?:\s+(?:down|up|out|together|quietly|silently))*(?:\s+(?:at|into|towards?|over))?\s+"
                       r"((?:the|his|her|its|their|an?)\s+(?:[\w’'-]+\s+){0,3}?[\w’'-]+)(?=\s+(?:that|which|while|as|and|with|on|in|under|behind|beside|before|until|from|\w+ing)\b|[,.;]|$)", re.I)


def yandakilerin_yuzu(sahneler: list[str]) -> dict[str, str]:
    """{sahne: kahramanın yanındaki kişilerin yüzünün klip boyunca döndüğü yer}. Metin yalnız kahramanın yüzünü anlatınca öteki kişi kameraya dönüyordu; ilk karede yandan
    görünen yüzün önünü model kendisi uydurduğu için kişi de değişmiş görünüyor (31 Aralık, bipddbg3, 12. saniye). İşi olan işine, olmayan kahramana bakar.
    Hayvana, yürünen sahneye ve bakışı zaten yazılı olana bir şey eklenmez."""
    from otonom_denetci import _insan

    farkli = list(dict.fromkeys(sahneler))
    kahraman, bas, ozel, _, yerler = sahneleri_ayir(farkli)
    sonuc = {}
    for s, o, yer, ikinci, ucuncu in zip(farkli, ozel, yerler, ikinci_ayir(farkli)[1], ucuncu_ayir(farkli)[1]):
        k, o = kahraman if yer else bas, o.strip()[len(yer):].strip()
        olay = [c for c in _cumleler(_temizle(o)) if not _KAMERA.search(c)]
        if not k or not ikinci or not olay or _insan(k) != 1 or _kadraj_no(tek_olcek(o, k), k) == AYRINTI or not ucuncu and (yalniz_ikinci(k, o, ikinci) or bakilan_ikinci(k, o, ikinci)):
            continue
        adlar = {t: a for t in (ikinci, ucuncu) if t and _insan(t) == 1 and (a := _anilanlar(t, k))}
        hepsi = [a for x in adlar.values() for a in x]
        if _hizli(olay[0]) or (m := _YUZU_GEZER.search(_yaninda_ne_yapiyor(olay[0], hepsi))) and len(olay[0][:m.start()].split()) <= 4:     # birlikte yürüyorlar
            continue
        if adlar and (m := next((m for c in olay if (m := _BIRLIKTE.search(c))), None)):       # "They gaze at a small wooden box": biri kutuya, öteki onun eline bakmaz
            sonuc[s] = f" They keep their faces turned toward {m[1]} from start to end."
            continue
        isleyen, bakan = [], []                      # işini yapan: (adı, başı eğik mi)
        for t, a in adlar.items():
            isi = _GOZUN_HALI.sub(" ", _yandakinin_isi(olay, a))
            if _BAKIS.search(isi) or _YUZU_GEZER.search(isi) or _GORMEZ.search(t):
                continue
            ad = next((x for x in re.findall(r"\b[A-ZÇĞİÖŞÜ]\w+", t) if x.lower() in a), "") or f"the {a[0]}"
            if _EL_ISI.search(isi) or _ELIYLE.search(isi):
                isleyen.append((ad, "down " if _EL_ISI.search(isi) else ""))
            else:
                bakan.append(ad)
        ad = (adlari(k) or [""])[0]                  # iki kadından hangisi: "the elderly woman"
        kim = f"the {_kisa_ad(k) if not ad or any(ad in adlari(t) for t in (ikinci, ucuncu) if t) else ad}"
        is_ = next((_yaninda_ne_yapiyor(c, hepsi) for c in olay if _isi(c, k)), "")
        hedef = f"{kim}'s hands" if _EL_ISI.search(is_) or _ELIYLE.search(is_) else kim
        c = [f"{x[0].upper()}{x[1:]}'s face stays turned {egik}toward the work from start to end." for x, egik in isleyen]
        if bakan:
            ad = " and ".join(bakan)
            c.append(f"{ad[0].upper()}{ad[1:]}{' keep their faces' if bakan[1:] else chr(39) + 's face stays'} turned toward {hedef} from start to end.")
        if c:
            sonuc[s] = " " + " ".join(c)
    return sonuc


def _nesne_cumlesi(tarif: str, sahne: str, eylem: str) -> str:
    """Ana nesne klip boyunca aynı kalsın diye metne eklenen tek cümle. Adı sahnede geçmiyorsa "": karede olmayan nesne klibin içinde
    belirmesin. Sahnede nesnenin ya da bir parçasının hâli değişiyorsa sahnenin o cümlesi yazılır, tarif onunla çelişmesin."""
    if not tarif or not _gecer(tarif, sahne):
        return ""
    ad, _, ayrinti = tarif.partition(",")
    ad = ad.lower().split()
    parca = re.split(r"\b(?:with|its)\b", re.sub(r"\blike\b[^,.]*", "", _BOYU.sub("", ayrinti)), maxsplit=1)[1:]        # öncesi nesnenin kendisidir
    parca = {p.split()[-1].lower() for x in parca for p in _BOL.split(x) if p.strip()} - _PARCA_DEGIL - {*ad}
    kendi = rf"\b(?:{'|'.join(re.escape(x) for x in [ad[-1], *sorted(parca)])})(?:e?s)?\b"
    kendi_adi = re.compile(rf"\b{re.escape(' '.join(ad[ad[0] in ('the', 'a', 'an'):]))}\b", re.I)       # "the broken compass": adındaki söz olay değildir
    kopan = "|".join(re.escape(x) for x in sorted(parca)) or "-"                                       # "yanks the canvas off the rowboat"
    degisen = re.compile(rf"\b(?:{kopan})(?:e?s)?\s+(?:off|away|aside)\b|\b{_HAL}\s+(?:[\w-]+\s+){{0,4}}?{kendi}|{kendi}\s+(?:(?!(?:as|while|when|until|before|after)\b)[\w-]+\s+){{0,2}}?{_HAL}\b|"
                         rf"{kendi}[^.;]*?(?:,|\band|\bthen)\s+(?:\w+ly\s+)?{_HAL}\b", re.I)
    degisen = next((c for c in _cumleler(_temizle(sahne)) if not _KAMERA.search(c) and degisen.search(kendi_adi.sub(ad[-1], c))), "")
    if degisen:
        return "" if degisen in eylem else _kisalt(degisen, GORUNUM_SOZCUK)
    ad, virgul, tarif = _BOYU.sub("", tarif).partition(",")          # adın kendisi değişmez: "the sealed envelope"
    yalin = _HALI.sub("", tarif)
    if yalin != tarif:                                              # "an unlit brass lamp" -> "a brass lamp"
        yalin = re.sub(r"\ban? (?=(\w))", lambda m: "an " if m[1].lower() in "aeiou" else "a ", yalin, count=1)
    if not re.search(r"\b(?:double|two|twin)\b|-?blade", yalin, re.I):       # savrulurken iki ağızlı oldu
        yalin = re.sub(r"\baxe\b", "single-bladed axe", yalin, count=1, flags=re.I)
    bicimi = re.search(rf"\b{_BICIMI_DEGISIR}\s+(?:[\w-]+\s+){{0,4}}?{kendi}|{kendi}\s+(?:[\w-]+\s+){{0,2}}?{_BICIMI_DEGISIR}\b", _temizle(sahne), re.I)     # "He bends the key in the fire until it melts"
    ad_ = ad[:1].upper() + ad[1:]
    return ("Key object: " + _kisalt(ad + virgul + re.sub(r"[\s,]+\.", ".", re.sub(r"\s+", " ", yalin)), GORUNUM_SOZCUK) +
            (f" {ad_} keeps exactly the same shape, size and parts from start to end." if _SERT.search(ad) and not bicimi else ""))


# Biçimi hiç değişmeyen sert eşya; ip, kumaş, hamur, kitap iş görürken biçim değiştirir
_SERT = re.compile(rf"\b(?:{_ALET}|saw|chisel|shovel|spade|scythe|sickle|sword|dagger|knife|spear|wrench|key|compass|watch|clock|lantern|lamp|bottle|flask|jar|mug|cup|bowl|locket|telescope|"
                   r"camera|phone|radio|violin|guitar|flute|bell|crown|ring|coin|helmet|shield|gear|cane|oar|figurine|statue|medal|music box)$", re.I)

_BICIMI_DEGISIR = (r"(?:bend(?:s|ing)?|bent|melt\w*|molten|forg(?:es|ed|ing)|reshap\w*|warp\w*|dent(?:s|ed|ing)?|crush\w*|crumpl\w*|dissolv\w*|dismantl\w*|disassembl\w*|assembl\w*|sharpen\w*|"
                   r"(?:takes?|taking|falls?|comes?) apart)")


# "The bottle cap", "the box lid": ardından gelen söz asıl eşyadır
_BASKA_AD = r"(?:caps?|lids?|necks?|racks?|shelf|shelves|corks?|stand|holder|rims?|shop|store|maker|edges?|handles?|glass)"


def _bicimiyle(tarif: str, eylem: str) -> str:
    """Hâli değişen ana nesne eylemde biçimiyle anılır: "He snaps the bottle" -> "He snaps the short thick glass bottle", "the broken
    bottle" -> "the broken short thick glass bottle". Tarif cümlesi o sahnede yazılmaz (kırılan şişe sağlam anlatılmasın); biçimi hiç yazmayınca kırılan
    kısa şişe klibin sonunda uzun boyunlu bir şişe olarak geri geldi (30 Aralık, alz5c0g9)."""
    ad, _, ayrinti = tarif.partition(",")
    ad = ad.lower().split()[ad.lower().split()[0] in ("the", "a", "an"):]
    m = re.match(rf"\s*(?:an?|one)\s+((?:(?!(?:of|with|into|in|on|and|for|to|from|by|like)\b)[\w-]+,?\s+)+?){re.escape(ad[-1])}\b", ayrinti, re.I)
    sifat = [x for x in re.split(r",?\s+", _HALI.sub("", f" {m[1]}").strip()) if x and x.lower() not in ad and not re.search(r"-(?:sized|long|high|tall|wide)$", x)] if m else []
    if not sifat:
        return eylem
    onceki = "".join(rf"(?:{re.escape(x)}\s+)?" for x in ad[:-1])
    return re.sub(rf"\b(the(?:\s+(?:broken|cracked|shattered|crushed|torn|open|opened|empty))?)\s+({onceki}{re.escape(ad[-1])})\b(?!['’-]|\s+(?:of|{_BASKA_AD})\b)", lambda x: f"{x[1]} {' '.join(sifat)} {x[2]}", eylem, count=1, flags=re.I)


# Kamera yürüyünce "solda" ve "sağda" tutmaz: yön düşer, eşyanın adı kalır (adı yazılmayan ev kayboluyordu, 25 Aralık)
_YONU = re.compile(r"\s+(?:(?:lies?|stands?|spreads?|rises?|sits?|looms?|hangs?|stretch(?:es)?|waits?|runs?|extends?|towers?|rests?|is|are)\s+)?(?:on|to|at)\s+(?:the|one's)\s+(?:far\s+)?(?:left|right)(?:\s+side)?(?=\s*[,.;]|\s+and\b|$)", re.I)


def _yonsuz(yerler: list[str]) -> list[str]:
    """Yönü düşen cümlede yalnız adlar kalır: "The target water, the dock." (1 Ocak, clbi6f7x). Başka yer cümlesinin aynı sözcüklerle anlattığı ad bir daha yazılmaz."""
    sonuc = []
    for n, x in enumerate(yerler):
        if (duz := _YONU.sub("", x)) != x:
            baska = set(re.findall(r"[\w-]+", " ".join(yerler[:n] + yerler[n + 1:]).lower())) | {"target"}
            adlar = re.split(r"[,;]\s+(?=(?:the|an?)\b)", duz.rstrip(". "), flags=re.I)
            kalan = [a for a in adlar if not (m := re.fullmatch(r"(?:the|an?)\s+([\w-]+(?:\s+[\w-]+){0,3})", a, re.I)) or not set(m[1].lower().split()) <= baska]
            duz = duz if kalan == adlar else ", ".join(kalan) + "." * bool(kalan)
        sonuc.append(duz)
    return [x for x in sonuc if x]


# Yakın planda yerdeki su da kadrajın altındadır: "the water lies on the left"
_YERDEKI_SU = re.compile(r"(?:the|an?)\s+(?:[\w-]+\s+){0,3}(?:water|puddles?|mud|slush)\s+(?:lies|pools|covers|spreads|stands|rises)\b", re.I)


_HEDEF = re.compile(r"\bthe (?:goal|destination|target|objective),\s+(?:((?:an?|the)\s+(?:[\w-]+\s+){0,2}?(?:crossing|safety|escape|freedom|rescue|exit|success|peace|hope|passage|way out)),(?:\s*,)?(?:\s*(?:lies?|stands?|waits?|sits?|is)\s+(?:on|to|at)\s+the\s+(?:far\s+)?(?:left|right)(?:\s+side)?\s*,?)?|([^,.;]+)(?:,\s*(?=,|(?:lies?|stands?|waits?|sits?|rises?|is)\b)|(?=,)))\s*", re.I)
_KOYAR = r"(?:push|lay|lai|lower|plac|position|slid|drag|lift|rais|hoist|carr|haul|heav|put|set|roll|align|wedg)(?:s|es|ies|ing|ying|ting|ging|ling)?"


def yerine_koyulan(yer: str, olay: str) -> str:
    """Kişinin o sahnede yerine koyduğu eşya yer tarifinde zaten yerinde yazmaz. "The wooden plank lies across the gap" yazılıyken adam kalası yerine itiyordu:
    biri yerde, biri elinde iki kalas çıktı (31 Aralık, bipddbg3). Yer cümlesinin yalnız o eşyayı anlatan parçası düşer."""
    kalan = []
    for c in _cumleler(yer):
        m = re.match(r"(?:the|an?|one)\s+((?:[\w-]+\s+){0,4}?)([\w-]+)\s+(?:already\s+)?(?:lies?|rests?|stands?|sits?|spans?|leans?|stretch(?:es)?|bridges|waits?|is)\b[^.;]*?(?:;|\.|$)", c, re.I)
        ad = m and not re.fullmatch(r"doors?|gates?|windows?|curtains?|levers?|it|this|that|there", m[2], re.I) and re.escape(m[2])
        if ad and any(re.search(rf"\b{ad}\b(?!['’-])", x, re.I) and re.search(rf"\b{_KOYAR}\s+(?:it\b|(?:the|his|her|its|their|an?)\s+(?:[\w-]+\s+){{0,3}}?{ad}\b(?!['’-]))", x, re.I) for x in _cumleler(olay)):
            c = c[m.end():].strip()
        if c:
            kalan.append(c[0].upper() + c[1:])
    return " ".join(kalan)


def _gorunum(kahraman: str, ikinci: str, yer: str, ayrinti: bool = False, tam_yer: bool = False, nesne: str = "", ucuncu: str = "", yakin: bool = False, yonsuz: bool = False, olay: str = "") -> str:
    """Kahraman dönünce giysisi ve yüzü, kamera dönünce yer değişmesin diye: giysi (yoksa ilk cümle), göz ve saç, ikinci kişi, tek yer cümlesi.
    Yalnız bir eşyayı gösteren ayrıntı planında kişiler yazılmaz: karede olmayan adam klibin içinde belirmesin.
    tam_yer: yerin bütün cümleleri yazılır (ayrıntı planı dışında). nesne: ana nesnenin cümlesi, kişilerden sonra gelir.
    yakin: göğüsten aşağısı kadrajda değil; pantolon, bot ve zemin yazılmaz. yonsuz: yerin "solda", "sağda" sözleri düşer. olay: bu sahnenin olayı (yerine_koyulan)."""
    c = _cumleler(kahraman)
    kisi = [x for x in c if _GIYSI.search(x)][:1] or c[:1]
    if c and c[0] not in kisi and (_YAPAY.search(c[0]) or not _INSAN.search(c[0])):
        kisi.insert(0, c[0])
    kisi += [x for x in c if _YUZ.search(x) and x not in kisi][:1]
    aday = [x for x in c[1:] if x not in kisi and not _GIYSI.search(x) and not _YUZ.search(x) and not re.match(r"(?:He|She|It|They|His|Her|Its|Their)\b", x)]
    if tam_yer and not ayrinti:
        yerler = _cumleler(yer) if yer else aday
    else:
        yerler = _cumleler(yer)[:1] if yer else [x for x in aday if _YER.search(x)][:1] or aday[:1]
    yerler = [y for x in yerler if (y := yerine_koyulan(x, olay))] if olay else yerler
    kisi = [] if ayrinti else kisi + ([f"Second character: {ikinci}"] if ikinci else []) + ([f"Third character: {ucuncu}"] if ucuncu else [])
    if yakin:
        kisi, yerler = [_ustu(x) or x for x in kisi], [y for y in map(_ustu, yerler) if y]
        yerler = [y for x in yerler if (y := ", ".join(z for z in re.split(r"[,;]\s+", x) if not _YERDEKI_SU.match(z)))]
    if yonsuz:
        yerler = _yonsuz(yerler)
    yerler = [x[0].upper() + x[1:] for y in yerler if (x := re.sub(r",(?:\s*,)+", ",", _HEDEF.sub(lambda m: f"{m[2]} " if m[2] else "", y).replace(" ,", ",")).strip(" ,"))]
    return " ".join([_kisi_kisalt(x) for x in kisi] + [nesne] * bool(nesne) + [_kisalt(x, YER_SOZCUK) for x in yerler])


def yuzsuz(kahraman: str) -> str:
    """Kahramanın tarifi, yüzünü anlatan parçalar olmadan; saçı ve giysisi kalır."""
    kalan, cumleler = [], _cumleler(kahraman)
    dunya = _dunya(cumleler)                        # "the rock face" yüz değildir
    for c in cumleler:
        if c in dunya:
            kalan.append(c)
            continue
        ilk, *x = re.split(r",\s+(?:and\s+)?", c.rstrip("."))
        x = [y for y in x if not _YUZUN.search(y) or _YUZ_DISI.search(y)]
        if not kalan or not _YUZUN.search(ilk) or _YUZ_DISI.search(ilk):        # ilk cümlenin başı kim olduğudur
            kalan.append(", ".join([ilk, *x]) + ".")
    return " ".join(kalan)


def _ozne(kahraman: str) -> re.Pattern:
    """Kahramanın özne olduğu cümlenin başı: zamiri, adı ya da türü ("He", "Selin", "The old keeper", "His hands"). "The old man" gibi
    genel adlar her kahramanda geçerlidir: öznesi insan olan cümle yer tarifi değildir."""
    ilk = kahraman.split()[0].strip(",")            # "Selin is a ...", "Selin, a ..."; "A" ve "The" ad değildir
    kahraman = re.sub(r"\s+(?:about |nearly )?(?:\d[\d.,]*|an?|one|two|three|half a)[ -](?:met(?:er|re)s?|centimet(?:er|re)s?|cm|m|feet|foot|inch(?:es)?|hand)\b[^,.]*", ",", kahraman, count=1)     # "turtle one metre long"
    bas = re.split(r",|\b(?:with|in|of|wearing|holding|and)\b", kahraman)[0]      # "A young android woman" sahnede "The android" da olur
    turler = [m[0] for m in re.finditer(rf"{_INSAN.pattern}|\b(?:android|robot|cyborg|humanoid|creature|alien)\b", bas, re.I)]
    adlar = "|".join(re.escape(x) for x in (*adlari(kahraman), "" if ilk.lower() in ("a", "an", "the") else ilk, *turler) if x) or "-"
    insan = _INSAN.search(bas) or re.search(r"\b(?:He|She|His|Her)\b", kahraman)     # insan kahramanda "it" bir eşyadır
    return re.compile(rf"(?:He|She|They{'' if insan else '|It'})\b|(?:His|Her|Their{'' if insan else '|Its'}) [\w-]+|(?:The |An? )?(?:[\w-]+ ){{0,3}}?(?:{adlar}|man|woman|boy|girl)\b(?!['’-])", re.I)


def _eylem_basi(c: list[str], ozne: re.Pattern, ilk: int) -> int | None:
    """Kahramanın bir iş yaptığı ilk cümlenin sırası. Özne cümlenin ortasında da olabilir ("Suddenly she", "Gripping the rail, he",
    "Rain hammers the planks as she runs"): dünya tarifinde kahraman anılmaz, onu anan ilk cümle eylemdir."""
    gecen = re.compile(rf"\b(?:{ozne.pattern})", re.I)
    return next((i for i in range(ilk, len(c)) if any(not _DURUM.match(c[i][m.end():]) for m in gecen.finditer(c[i]))), None)


def _tek_ayir(metin: str) -> tuple[str, str, list[str], str, list[str]]:
    """Tek sahneli video (5 sn): karşılaştıracak ikinci sahne yok, ayrım özneden yapılır. Baştaki tarif cümleleri kahraman, sonra
    gelenler dünya, kahramanın bir iş yaptığı ilk cümle eylem, son cümle stildir. Emin olunmazsa hiçbir şey ayrılmaz."""
    isaret = min((m.start() for k in (IKINCI, NESNE) if (m := k.search(metin))), default=0)
    c = _cumleler(NESNE.sub("", IKINCI.sub("", metin)))
    ayrilmaz = "", "", [metin], "", [""]
    if len(c) < 4:
        return ayrilmaz
    ozne = _ozne(c[0])
    dunya = next((i for i in range(1, len(c)) if not ozne.match(c[i]) and not _TARIF.match(c[i])), len(c))
    if isaret:                                      # ikinci kişinin ve ana nesnenin cümlesi eylemin hemen önündedir
        eylem = len(_cumleler(metin[:isaret]))
    else:
        eylem = _eylem_basi(c[:-1], _ozne(" ".join(c[:dunya])), dunya + 1) or len(c)
    if not dunya < eylem < len(c) - 1:
        return ayrilmaz
    kahraman = " ".join(c[:dunya])
    return kahraman, " ".join(c[:eylem]), [" ".join(c[eylem:-1])], c[-1], [""]


def _ortak_eylem(kahraman: str, bas: str, ozel: list[str], son: str, yerler: list[str]) -> tuple[str, str, list[str], str, list[str]]:
    """Ana mekândaki bütün sahneler aynı eylem cümlesiyle açılırsa cümle ortak tarife karışır; sahnelere geri verilir."""
    c = _cumleler(bas)
    ozne = _ozne(kahraman or bas) if c else None
    dunya = next((i for i in range(1, len(c)) if not ozne.match(c[i]) and not _TARIF.match(c[i])), len(c))
    n = next((i for i in range(dunya + 1, len(c)) if (m := ozne.match(c[i])) and not _DURUM.match(c[i][m.end():])), 0)
    if not n:
        return kahraman, bas, ozel, son, yerler
    kisa, eylem = " ".join(c[:n]), " ".join(c[n:])
    return kisa if kahraman == bas else kahraman, kisa, [o if y else f"{eylem} {o}" for o, y in zip(ozel, yerler)], son, yerler


def sahneleri_ayir(sahneler: list[str]) -> tuple[str, str, list[str], str, list[str]]:
    """yerlere_ayir, iki eksiği kapanmış olarak: tek sahneli video (bkz. _tek_ayir) ve ana mekânda tek sahne kalması. İkincide dünya
    tarifi eyleme yapışık gelir, öteki sahnenin yeri boş çıkar: yer ilk cümledir, ana mekânda eylem kahramanın özne olduğu ilk cümledir."""
    sahneler = ucuncu_ayir(sahneler)[0]
    if len(sahneler) == 1:
        return _tek_ayir(sahneler[0])
    kahraman, bas, ozel, son, yerler = _ortak_eylem(*yerlere_ayir(sahneler))
    baska = [bool(BASKA_YER.match(o)) for o in ozel]
    if not kahraman or any(yerler) or not any(baska) or baska.count(False) > 1:
        return kahraman, bas, ozel, son, yerler
    ozne = _ozne(kahraman)
    for i, o in enumerate(ozel):
        c = _cumleler(o)
        n = 1 if baska[i] else _eylem_basi(c, ozne, 1) or 0
        yerler[i] = o[:o.index(c[n])].strip() if 0 < n < len(c) else ""
    return kahraman, bas, ozel, son, yerler


def hareket_metni(sahneler: list[str], kare: bool = True, tam_yer: bool = False, sirttan=(), donuk=(), konusan=(), yakin=(), kilitli=None) -> dict[str, str]:
    """{worker'ın sahne metni: Wan'a gidecek metin}: eylem, tempo, stil, kahraman, ikinci kişi ve yer.
    İlk karesi olmayan sahnede (kare=False) görünüm yalnız metinde yazılıdır: hiçbir cümle düşmez, yavaşlatan sözler çıkar,
    tempo eklenir. Metin parçalara ayrılamazsa da böyledir. tam_yer: yer tek cümleyle değil bütün cümleleriyle yazılır (Kandinsky).
    sirttan: kahramanın sırttan göründüğü sahneler; tarifinde yüzü yazılmaz (Kandinsky).
    konusan: karedeki kişinin konuştuğu sahneler; bakışı konuşma metni yazar.
    yakin: göğüsten aşağısının klip boyunca kadraj dışında kaldığı sahneler; pantolon, bot ve zemin yazılmaz (Kandinsky).
    kilitli: kamerası duran sahneler; ötekilerde yerin "solda", "sağda" sözleri düşer. None: hiçbirinde düşmez.
    donuk: kameranın yana döndüğü ya da yukarıdan baktığı sahneler; ilk karede olmayan ay ve "solda kule, sağda çeşme" düzeni yazılmaz."""
    farkli = list(dict.fromkeys(sahneler))
    yazilan = [ic_hava(s) for s in farkli]          # ilk karede pencerenin dışında kalan yağmur klipte de içeri yağmasın
    kahraman, bas, ozel, son, yerler = sahneleri_ayir(yazilan)
    kisiler, ucunculer = ikinci_ayir(yazilan)[1], ucuncu_ayir(yazilan)[1]
    nesneler = nesne_ayir(yazilan)[1] if os.environ.get("MERT_NESNE_METNI", "").strip() != "0" else [""] * len(farkli)
    stil = _temizle(_DURAGAN.sub("film footage", son))
    sonuc = {}
    for s, o, yer, ikinci, ucuncu, nesne in zip(farkli, ozel, yerler, kisiler, ucunculer, nesneler):
        if not ucuncu and (bakilan := bakilan_ikinci(kahraman if yer else bas, o, ikinci)):         # ilk karede yok: klipte adamın arkasından çıkmasın
            o, ikinci = bakilan, ""
        o = merdiven_kamerasi(kahraman if yer else bas, o, son, ikinci)             # ilk karede merdiven yandan: kamera önünde geri gitmesin
        o = kuslarin_isi(kahraman if yer else bas, o, son, ikinci)                     # ilk karede kanatları kapalı, iş gagasında
        sahne = eylem = o.strip()[len(yer):].strip()
        if kahraman and ikinci and (ucuncu or not yalniz_ikinci(kahraman if yer else bas, o, ikinci)):  # iki kadından hangisi "She": ilk kare de adıyla yazar
            sahne = eylem = kahramani_adiyla(kahraman, kahramani_adiyla(kahraman, eylem, ikinci), ucuncu)
        if not kahraman:                            # eylem hangi cümle belli değil: hızlı bir cümle varsa odur
            eylem = next((x for x in _cumleler(eylem) if _hizli(x)), eylem)
        if not kare or not kahraman or not eylem:
            sonuc[s] = f'{_temizle(_DURAGAN.sub("film footage", ic_hava(s)))} {_tempo(eylem)}'
            continue
        eylem, giyilen = giysi_notu(_HAMLE.sub(r"lean\1", eylem))
        eylem = _eylem(eylem, kahraman)
        if s in yakin:                              # "water splashing over his boots": kadrajda olmayan bot için kamera aşağı inmesin
            ilk, *kalan = _cumleler(eylem)
            eylem = " ".join(y for y in (_ustu(ilk) or ilk, *(x if _KAMERA.search(x) else _ustu(x) for x in kalan)) if y)
        ayrinti = _kadraj_no(tek_olcek(o, kahraman), kahraman) == AYRINTI
        tarif = kahraman if yer else bas
        if s in sirttan:
            tarif = tarif.replace(kahraman, yuzsuz(kahraman), 1)
        if s in donuk:
            tarif = yana_donuk_yer(tarif)
        if not ayrinti:                             # ilk karede başı açık olanın tarifi klipte de şapkasız: "wearing a straw hat" şapkayı başına geri koymasın
            tarif, _, ikinci = cikani_yaz(tarif, o, ikinci)
        if not ucuncu and yalniz_ikinci(tarif, o, ikinci):         # ilk kare de yalnız ikinci kişiyi gösterir: kahramanın tarifi yüzünü kahramana çevirirdi
            tarif, ikinci = " ".join([ikinci[:1].upper() + ikinci[1:], *_dunya(_cumleler(tarif))]), ""
        if giyilen and ikinci and not ayrinti:      # bekçinin paltosu bu sahnede çocuğun üstünde
            ikinci = f"{ikinci} {giyilen}"
        if not ayrinti and s not in sirttan and s not in konusan:
            eylem = _bakisli(eylem, sahne, kahraman, not ikinci and not ucuncu, [a for x in (ikinci, ucuncu) if x for a in _anilanlar(x, kahraman)])
        eylem = _vuruslu(eylem)
        esya = _nesne_cumlesi(nesne, sahne, eylem)
        if nesne and not esya:
            eylem = _bicimiyle(nesne, eylem)
        sonuc[s] = " ".join(x for x in (eylem, _tempo(eylem), stil, _gorunum(tarif, ikinci, yer, ayrinti, tam_yer, esya, "" if ayrinti else ucuncu, s in yakin,
                                                                             kilitli is not None and s not in kilitli, sahne)) if x)
    return {s: esya_yaz(m, kahraman or bas) for s, m in sonuc.items()}
