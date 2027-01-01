"""Bir sahnede giyilen giysi, çıkana kadar sonraki sahnelerde de giyilidir.

"She puts on the helmet and starts her motorcycle." yazan sahneden sonra "She weaves between the cars." geliyordu: kask ne kuryenin tarifinde ne o sahnede geçer, kurye
yolda kasksız çiziliyordu (1 Ocak 2027). Burada film baştan sona okunur, kimin ne giydiği tutulur ve giysiyi anmayan sonraki sahnelere "The courier wears the glossy red
motorcycle helmet." cümlesi eklenir. Giysi filmin ana eşyasıysa "Key object:" cümlesi de o sahneye girer: kare onun görseline bakar, denetçi orada olup olmadığını sorar.
Tarifteki giysinin çıkması ve el değiştirmesi otonom_ayni'nin işidir; burada yalnız tarifte olmayan giysi vardır.
"""
from __future__ import annotations

import re
from typing import NamedTuple

from otonom_kareler import (AYRINTI, IKINCI, NESNE, UCUNCU, YAKIN_YUZ, _ad, _cumleler, _kadraj_no, _ozel_ad, cogul, ikinci_ayir, tek_olcek, ucuncu_ayir, yerlere_ayir)

EN_UZUN = 2200          # bir sahnenin metni bundan uzun olamaz

# Giysi, takıldığı yere göre: aynı yere takılan yenisi öncekini çıkarır, kadraja girmeyen yerdeki yazılmaz.
_TAKILAN = {
    "bas": "hats?|caps?|berets?|beanies?|helmets?|bonnets?|turbans?|crowns?|tiaras?|headscar(?:f|ves)|hoods?|veils?|wigs?|headbands?",
    "yuz": "masks?|goggles|glasses|sunglasses|spectacles|visors?|respirators?|blindfolds?|eyepatch",
    "boyun": "scar(?:f|ves)|shawls?|bandann?as?|garlands?|stethoscope",
    "taki": "necklaces?|pendants?|medals?|medallions?|amulets?|lockets?",
    "ust": "(?:over|rain)?coats?|jackets?|parkas?|cloaks?|capes?|cardigans?|blazers?|ponchos?|vests?|waistcoats?|robes?|aprons?|armou?r|breastplates?|uniforms?|(?:space|wet|jump)?suits?|costumes?|gowns?|"
           "dress(?:es)?|kimonos?|tunics?|sweaters?|hoodies?|blankets?|sash",
    "sirt": "backpacks?|rucksacks?|parachutes?",
    "el": "gloves?|mittens?|gauntlets?",
    "ayak": "boots|shoes|sneakers|sandals|slippers|skates|snowshoes|flippers|fins"}
# "The grandfather puts the fox hat back on her braids." (denetimin 110. turu): saçın başka adları da baştır
_SAC = "hair|curls|braids?|plaits?|locks|dreadlocks|tresses|pigtails?|ponytails?|bun|scalp"
_BEDENDE = {
    "bas": f"heads?|{_SAC}|brows?|foreheads?|ears|eyes|faces?", "yuz": "faces?|eyes?|nose|mouth|ears|heads?", "boyun": f"necks?|throat|shoulders|heads?|{_SAC}|face|mouth|nose|chin|chest", "taki": "necks?|chest",
    "ust": "shoulders|back|body|chest|arms|necks?|waist", "sirt": "back|shoulders?", "el": "hands?|fingers?|fists?|wrists?", "ayak": "feet|foot|legs?"}
# Niteliğin yerinde yüklem duramaz: "The boy drops goggles". "glass", "enormous" gibi sıfatlar -s ile biter ama geniş zaman değildir.
_ARADA_OLMAZ = r"(?!(?:and|or|of|with|in|on|to|from|for|over|around|into|the|an?|his|her|its|their|as|while|off|up|down|back|own)\b|[\w-]*[^su\W]s\s|[\w-]*[^o\W]us\s|[\w-]+['’]s\s)"
_SIFAT = (r"(?:red|blue|green|yellow|orange|purple|pink|brown|black|white|gr[ae]y|silver|gold|golden|bronze|copper|navy|beige|cream|dark|light|bright|thick|thin|heavy|old|new|worn|torn|dirty|clean|long|short|tall|wide|small|big|large|warm|"
          r"leather|wool|woollen|knitted|cotton|silk|velvet|rubber|metal|steel|iron|brass|wooden|straw|glass|fur|surgical|safety|protective)")
# "pulls on her coat sleeve", "the cap rack", "a mask of indifference" giysi değildir
_GIYSI = re.compile(
    rf"\b(?:(?:(?:the|an?|his|her|its|their|one|both)\s+|(?P<iyesi>(?:(?:the|his|her|their)\s+)?(?:{_ARADA_OLMAZ}[\w-]+\s+){{0,2}}[\w-]+['’]s)\s+)(?:own\s+)?(?P<nasil>(?:{_ARADA_OLMAZ}[\w'’-]+,?\s+){{0,5}}?)|(?P<sade>(?:{_SIFAT},?\s+){{0,3}}))"
    rf"(?P<ne>{'|'.join(f'(?P<{yer}>{x})' for yer, x in _TAKILAN.items())})\b(?!['’-]|\s+(?:sleeves?|collar|straps?|pockets?|buttons?|hem|laces?|rack|hook|box|stand|strings?|cords?|edge|corner|brim|tail|buckle|zipper|"
    r"shop|bag|case|tree|peg|hanger|of\s+(?:the|an?|his|her|their)\s+(?:[\w-]+\s+){0,2}?(?:car|taxi|cab|truck|van|jeep|bus|stove|tree|bottle|hill|head)|of\s+(?:calm|indifference|courage|bravery|confidence|joy|fear|sorrow|grief|pain|anger|ice|mud|snow|dust|sweat|foam|clouds?|leaves|light))\b)", re.I)


def _genis(f: str) -> str:
    """"put" -> "puts", "carry" -> "carries", "press" -> "presses"."""
    return f"{f[:-1]}ies" if f.endswith("y") and f[-2] not in "aeo" else f + ("es" if re.search(r"(?:s|sh|ch|x|z)$", f) else "s")


def _cekimler(*fiiller: str) -> str:
    """"put" -> "puts|putting": geniş zaman ve -ing. Yalın hâl başkasına verilen emirdir ya da addır, alınmaz."""
    def ing(f: str) -> str:
        return f"{f[:-2]}ying" if f.endswith("ie") else f"{f[:-1]}ing" if f.endswith("e") else f"{f}ing" if f.endswith("y") else f"{f}{f[-1]}?ing"
    return r"\b(?:" + "|".join(f"{_genis(f)}|{ing(f)}" for f in fiiller) + ")"


_TAKMAK = ("put pull slip throw tug strap buckle clip tie draw slide jam fit place set lower wrap drape fasten clasp hang loop wind settle lay press push drop swing sling knot secure snap flip toss fling lift raise spread try").split()
_ALMAK = ("remove lose discard shed untie unbuckle unclasp unfasten unstrap unwrap unwind unlace hand give pass offer lend hold clutch carry grab snatch steal catch pick take wave tear whip peel strip rip yank kick "
          "shake shrug knock blow sweep hurl leave break smash crush burn").split()
_TAKAR, _ALIR = _cekimler(*_TAKMAK), _cekimler(*_ALMAK)
_YALIN = "|".join([*_TAKMAK, *_ALMAK, "don", "wear", "button", "zip", "help", "dress", "cover"])
_BIRI = r"(?:(?P<{0}kendi>himself|herself|itself|themselves)|(?P<{0}zamir>him|her|them)|(?P<{0}kisi>(?:the|his|her)\s+(?:[\w-]+\s+){{0,3}}?[\w-]+))"
_ICINE = (_cekimler("step", "climb", "slip", "slide", "push", "shrug", "get", "wriggle", "squeeze", "change", "struggle", "pull", "zip")
          + r"\s+(?:(?:(?:him|her|it)self|(?:his|her|its|their)\s+(?:[\w-]+\s+)?(?:foot|feet|hands?|arms?))\s+)?(?:back\s+)?into")
_DISINA = r"\b(?:steps?|stepping|climbs?|climbing|slips?|slipping|wriggles?)\s+out\s+of"
_KENDI_GIYER = [re.compile(x + r"\s*$", re.I) for x in (
    rf"{_TAKAR}\s+(?:back\s+)?on(?:\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){{1,4}}and)?",        # "puts on a fake beard and a wide black hat"
    _cekimler("don"), r"(?:\b(?:is|are)\s+(?:now\s+|still\s+)?)?\b(?:wears?|wearing)",
    rf"{_ICINE}")]
_SARAR = [re.compile(x + r"\s*$", re.I) for x in (
    rf"{_cekimler('wrap', 'bundle', 'cloak', 'drape', 'cover', 'dress')}\s+{_BIRI.format('')}\s+(?:up\s+|back\s+)?(?:(?:tightly|warmly|snugly|gently)\s+)?(?:in|with)",
    rf"{_cekimler('help')}\s+{_BIRI.format('')}\s+(?:(?:to\s+)?put\s+on|into)")]
_KAPANIR = r"(?:\s+(?:down|shut|closed))?(?:\s*[,.;!]|\s*$|\s+(?:and|as|while|before)\b)"
_KOYAR = r"\b(?:put(?:s|ting)?|plac(?:es?|ing)|set(?:s|ting)?|lay(?:s|ing)?|settl(?:es?|ing))\s*$"
_EGILIR = re.compile(rf"{_cekimler('kneel', 'bow', 'crouch', 'bend')}\b", re.I)
_ILIKLER = re.compile(_cekimler("button", "zip", "fasten", "buckle", "lace", "tie", "strap", "clasp", "adjust", "straighten", "tighten") + r"(?:\s+up)?\s+(?=(?:his|her|its|their)\b)", re.I)
# "The queen adjusts the crown", "She ties the scarf": üstündeyse üstünde kalır, çıkarmak değildir. "Ties the scarf to the pole" çıkarmaktır
_AYARLAR = re.compile(_cekimler("button", "zip", "fasten", "buckle", "lace", "tie", "strap", "clasp", "adjust", "straighten", "tighten", "secure") + r"(?:\s+up)?\s*$", re.I)
_KILITLER = re.compile(_cekimler("lock", "seal", "latch", "secure", "fasten") + r"\s*$", re.I)               # "locks the helmet": uzay giysisinin kaskı
_DURUR = r"(?=\s*[,.;!]|\s*$|\s+(?:and|then|before|after|while|until|without|because|so|once|when|as|with|again|quickly|tightly|under|against|over|in|at|for)\b)"
_USTUNE = re.compile(
    r"\s+(?:(?:back|down|up|low|tight|tightly|snugly|firmly|gently|carefully|slowly|warmly)\s+){0,2}(?:on|onto|over|around|about|across)\s+(?:(?:the\s+)?(?:top|crown|back)\s+of\s+)?(?:(?P<iye>his|her|its|their)\s+(?P<oz>own\s+)?(?:(?!and\b)\w+\s+){0,2}?(?P<beden>\w+)|"
    r"(?P<sahip>(?:(?:the|his|her|their)\s+)?(?:[\w-]+\s+){0,3}?[\w-]+)['’]s\s+(?:\w+\s+){0,2}?(?P<beden2>\w+)|(?P<kendi>himself|herself|itself|themselves)|(?P<zamir>him|her|them)|(?P<kisi>the\s+(?:[\w-]+\s+){0,3}?[\w-]+))"
    r"(?=\s*[,.;!]|\s*$|\s+(?:and|as|while|with|before|then|to|in|at|until|so|against|from|under)\b)", re.I)
_CIKAN_FIIL = re.compile(rf"(?:(?:{_TAKAR}|{_ALIR})(?:\s+(?:up|off|back|out\s+of|down))?(?:\s+(?:him|her|them|the\s+(?:[\w-]+\s+){{0,2}}?[\w-]+))?|{_DISINA}|\bwithout)\s*$", re.I)
_BASTIRIR = re.compile(_cekimler("hold", "clutch", "press", "push", "pull", "tug", "slide") + r"\s*$", re.I)           # "holds her hat against the wind": başındadır
_TUTAR = re.compile(rf"(?:{_cekimler('hold', 'clutch', 'grip', 'press', 'push', 'adjust')})(?:\s+(?:up|back))?\s*$", re.I)
_YERINDE = re.compile(r"\s+(?:(?:down|tight)\b|in\s+place\b|(?:on|onto|to|against|over)\s+(?:his|her|its|the)\s+(?:head|face|hair|ears|shoulders)\b|(?:against|in)\s+the\s+(?:wind|gale|storm|rain))", re.I)
_DUSER = re.compile(
    r"\s+(?:(?:back\s+)?off\b|(?:breaks?|shatters?|melts?|burns?|dissolves?|vanish(?:es)?|disappears?)\b|from\s+(?:his|her|its|the)\b|(?:falls|flies|blows|tumbles|slips|slides|rolls|drops|comes|sails|lands|floats|sinks|lies|rests|sits|hangs|waits|lying|resting|hanging|floating)\b"
    r"(?!\s+(?:\w+ly\s+)?(?:on|over|around|down|across|low|askew|crooked)\b(?:\s+(?:on|over)\b)?\s*(?:(?:his|her|its|one)\s+(?:\w+\s+)?(?:head|" + _SAC + r"|eyes?|face|brow|ears|neck|shoulders|back|chest)\b|[,.;]|$))|"
    r"(?:in|under|on)\s+(?:his|her|its|both|one)\s+(?:\w+\s+)?(?:hands?|arms?|lap|fists?|knees?|grip)\b|(?:beside|next\s+to|near)\s+(?:him|her|it|the)\b)", re.I)
_CIPLAK = (("bas", re.compile(r"\bbare-?\s?head(?:ed)?\b", re.I)), ("ayak", re.compile(r"\bbarefoot\b|\bbare\s+(?:feet|foot|toes)\b", re.I)), ("el", re.compile(r"\bbare\s+(?:hands?|fingers?|knuckles)\b", re.I)))

# Sahneler arası: aradan gece ya da yıl geçtiyse, kişi uyuyor ya da yıkanıyorsa üstündekiler unutulur; yemek yiyenin maskesi, eve girenin kaskı da.
_SONRA = re.compile(r"\b(?:(?:years?|months?|weeks?|days?|decades?|centur(?:y|ies))\s+later|the\s+(?:next|following)\s+(?:day|morning|evening|night|week|month|year|spring|summer|autumn|fall|winter))\b", re.I)
_ONCE = re.compile(r"\b(?:(?:years?|months?|weeks?|days?|decades?)\s+(?:earlier|ago|before)|flashback|in\s+(?:his|her|its)\s+(?:memory|memories|dreams?))\b", re.I)
_SOYUNUK = re.compile(r"\b(?:sleeps?|sleeping|asleep|in\s+(?:his|her|its|the|a)\s+(?:\w+\s+)?(?:bed|bath|bathtub|shower)|showers)\b", re.I)
_YER_ICER = re.compile(r"\b(?:eats?|eating|drinks?|drinking|sips?|sipping|bites?|chews?|chewing|kiss(?:es|ing)?)\b", re.I)
_EVDE = re.compile(r"\b(?:kitchen|bedroom|living\s+room|dining\s+room|bathroom|caf[eé]|restaurant|classroom|office)\b", re.I)
_YUZU_ORTER = re.compile(r"(?:helmet|mask|goggles|visor|respirator|veil|blindfold)s?$", re.I)
_HIZLI = re.compile(rf"{_cekimler('run', 'sprint', 'climb', 'swim', 'jump', 'leap', 'ride', 'fight', 'dance', 'skip')}\b", re.I)
# "The son wears the soft blue blanket." kundaktaki bebeğe pelerin çizdirir: battaniye giyilmez, sarılır. Bebeğe sarılan palto ve şal da öyledir
_BEBEK = re.compile(r"\b(?:baby|newborn|infant)\b", re.I)
_PARMAK = re.compile(r"\b(?:fingers?|fingertips?|fingernails?|palms?|needle|thread|skips\s+rope)\b", re.I)
_ZAMIR = {"he": "he|his|him", "she": "she|hers?"}
_CIFT = {"goggle", "glasse", "sunglasse", "spectacle"}
_INSANLAR = "man|woman|boy|girl|child|lady|gentleman|stranger|sailor|soldier|officer|guard|nurse|doctor|teacher|king|queen|prince|princess|clerk|worker|driver|player|rider|passenger|vendor"
_INSANSI = re.compile(r"(?:snow|scare|tin|gingerbread)|robot|android|statue|mannequin|doll|puppet|alien|ghost|giant|monster|skeleton|golem|toy", re.I)
_COGULU = re.compile(r"(?:s|scarves)$", re.I)


def _acik(metin: str, cogullar: str = "", adlar: str = "", onceki: str = "") -> str:
    """"They put on their masks" -> "They puts on ...", "She picks up the mask and puts it on" -> "... puts the mask on": yalnız okumak için. Arada başka bir şey alındıysa dokunulmaz.

    Giysi önceki cümlede de anılmış olabilir: "The girl catches the cap. She puts it back on his head"."""
    if re.search(rf"\b(?:they|both{cogullar})\b", metin, re.I):
        metin = re.sub(rf"(\b(?:they|both|and|then{cogullar})\s+|,\s+)((?:(?:both|\w+ly|then)\s+)?)({_YALIN})\b", lambda m: m[1] + m[2] + _genis(m[3]), metin, flags=re.I)
    metin = f"{onceki} {metin}".strip()
    parcalar, bas = [], len(metin) - len(metin[len(onceki):].lstrip()) if onceki else 0
    for m in re.compile(rf"(?:(?:{_TAKAR}|{_ALIR})\s+(?:on\s+|off\s+)?|{_ICINE}\s+|{_DISINA}\s+)(?P<onu>it|them)\b(?!\s+(?:slow(?:ly)?|easy|all|in)\b)", re.I).finditer(metin, bas):
        anilan = [*_GIYSI.finditer(metin, 0, m.start())]
        son = anilan[-1:]
        while m["onu"].lower() == "them" and son and len(son) < len(anilan) and re.fullmatch(r"\s*(?:,\s*(?:and\s+)?|and\s+)", metin[anilan[-len(son) - 1].end():son[0].start()], re.I):
            son.insert(0, anilan[-len(son) - 1])            # "grabs his helmet and coat, puts them on": ikisi birden
        if not son or (len(son) > 1 or bool(_COGULU.search(son[0]["ne"]))) is not (m["onu"].lower() == "them"):
            continue
        ara = re.sub(r"\b(?:from|on|in|of|at|to|by|with|over|under|into|inside|off|near|beside|behind)\s+(?:the|an?|his|her)\b", " ", metin[son[-1].end():m.start()], flags=re.I)
        ara = re.sub(rf"\b(?:the|an?)\s+(?:[\w-]+\s+){{0,2}}?(?:{adlar or 'wind'}|wind|gust|breeze|gale|storm|breath|moment|step|look|bow)\b(?!['’])", " ", ara, flags=re.I)
        if not re.search(rf"\b(?:the|an?|another{'|his|her|its|their' if onceki and son[-1].start() < len(onceki) else ''})\s+\w+", ara, re.I):
            parcalar += [metin[bas:m.start("onu")], " and ".join(f"the {x['ne']}" for x in son)]
            bas = m.end("onu")
    return "".join(parcalar) + metin[bas:]


def _adlari(ad: str, tarif: str) -> str:
    return "|".join(re.escape(x) for x in {ad, *_ozel_ad(tarif)} if x)


def _cinsi(tarif: str) -> str:
    from otonom_denetci import adindan_cinsi

    return {"man": "he", "boy": "he", "woman": "she", "girl": "she"}.get(adindan_cinsi(tarif), "")


def _kim(soz: str, kisiler: dict[str, str]) -> list[str] | None:
    """Sözün başındaki özne: kişinin adı, "they" ise hepsi; filmde tanınmayan biriyse [], özne yoksa None."""
    bas = r"(?:(?:\w+ly|now|then|still|finally|again|there)\s+)*"
    if re.match(rf"{bas}(?:they|both)\b", soz, re.I):
        return list(kisiler)
    if m := re.match(rf"{bas}(he|she|it)\b", soz, re.I):
        return ([ad for ad, t in kisiler.items() if _cinsi(t) == m[1].lower()] or [ad for ad, t in kisiler.items() if not _cinsi(t)])[:1]
    for ad, t in kisiler.items():
        if re.match(rf"{bas}(?:(?:the|an?|his|her|their)\s+)?(?:(?!(?:and|with|of|to|at|on|in|from)\b)[\w-]+\s+){{0,3}}?(?:{_adlari(ad, t)})\b(?!['’])", soz, re.I):
            return [ad]
    return [] if re.match(rf"{bas}(?:the|an?|another|two|three|everyone|someone)\s", soz, re.I) else None


def _yabanci(soz: str, kisiler: dict[str, str]) -> bool:
    """Söz filmde tarifi olmayan birini anıyor mu: "He watches the old man as he puts on a hat"."""
    tanidik = "|".join(_adlari(ad, t) for ad, t in kisiler.items())
    return bool(re.search(rf"\b(?:the|an?|another)\s+(?:(?!and\b)[\w-]+\s+){{0,2}}?(?!(?:{tanidik})\b)(?:{_INSANLAR})\b", soz, re.I))


def _ozne(once: str, kisiler: dict[str, str], sonra: str = "", onceki: str = "") -> list[str]:
    """Yüklemden önceki söze göre işi yapan; söz yüklemle başlıyorsa ("Wearing the crown, she walks") virgülden sonraki."""
    if m := re.search(r"\b(?:he|she|it|they)\s+(?:(?:\w+ly|then|now|still|is|are|has)\s+)*$", once, re.I):
        baskasi = _yabanci(once[:m.start()], kisiler) or not once[:m.start()].strip() and _kim(onceki, kisiler) == [] and _yabanci(onceki, kisiler)
        return [] if baskasi else _kim(once[m.start():], kisiler) or []
    sirayla = [*reversed(re.split(r"[,;:]|\b(?:and|then|while|as|but|before|after|when|until)\b", once, flags=re.I)), *([] if once.strip() else sonra.split(",")[1:])]
    return next((x for parca in sirayla if (x := _kim(parca.strip(), kisiler)) is not None), [])


def _eline_alan(once: str, onceki: str, ne: str, yapan: str, kisiler: dict[str, str]) -> str:
    """"The boy picks up a hat. He puts it on.": kahraman da erkek olsa giyen, bir önceki cümlede onu eline alan çocuktur. Öyle biri yoksa boş."""
    if not re.search(r"\b(?:he|she)\b", once, re.I) or any(re.search(rf"\b(?:{_adlari(ad, t)})\b", once, re.I) for ad, t in kisiler.items()):
        return ""
    return next((ad for ad, t in kisiler.items() if _cinsi(t) in ("", _cinsi(kisiler[yapan])) and re.match(
        rf"(?:(?:the|an?)\s+)?(?:[\w-]+\s+){{0,3}}?(?:{_adlari(ad, t)})\s+(?:[\w-]+ly\s+)?(?:picks?|takes?(?!\s+off)|grabs?|finds?|catch(?:es)?|lifts?|snatch(?:es)?|tr(?:y|ies)|borrows?|steals?|looks?\s+at|admires?)\b"
        rf"(?!.*\b(?:gives?|hands?|offers?|passes|holds?\s+out|sets|puts|lays|places|drops)\b).*\b{re.escape(ne)}\b", onceki, re.I)), "")


def _kime(m: re.Match, yapan: list[str], kisiler: dict[str, str], yer: str, koyar: bool = False) -> list[str] | None:
    """Giysi kimin üstüne kondu: adlar; bir eşyanın ya da başka bir yerin üstüneyse []; kim olduğu belirsizse None."""
    g = {x: y for x, y in m.groupdict().items() if y}
    beden = g.get("beden") or g.get("beden2")
    if beden and not re.fullmatch(_BEDENDE[yer], beden, re.I):
        return []
    if "kendi" in g:
        return yapan
    if soz := g.get("sahip") or g.get("kisi"):
        return [ad for ad, t in kisiler.items() if re.search(rf"\b(?:{_adlari(ad, t)})\b", soz, re.I)][:1]
    zamir = (g.get("iye") or g.get("zamir") or "").lower()
    cins = {"his": "he", "him": "he", "her": "she"}.get(zamir, "")
    uyan = [ad for ad, t in kisiler.items() if not cins or _cinsi(t) in (cins, "")]
    if cins and any(_cinsi(kisiler[ad]) for ad in uyan):                # sahnede dede de varken "his head" köpeğin başı değildir; kardan adamınki olabilir
        uyan = [ad for ad in uyan if _cinsi(kisiler[ad]) or _INSANSI.search(ad)]
    elif zamir == "its":                                                # "She puts the cap on its head": kızın değil, köpeğin başı
        uyan = [ad for ad in uyan if not _cinsi(kisiler[ad])] or uyan
    oteki = [ad for ad in uyan if ad not in yapan]
    if "zamir" in g or not set(yapan) & set(uyan):
        return oteki if len(oteki) == 1 else None
    # "The girl kneels. The queen places the crown on her head.": kimin başı olduğu belli değildir
    return None if koyar and oteki and "oz" not in g and zamir != "their" else yapan


class Giyim(NamedTuple):
    giydi: bool             # False: çıktı
    kimler: list[str]       # giyenler ya da çıkaranlar; tanınmayan biriyse [], giydirilenin kim olduğu belirsizse ["?"]
    yer: str                # _TAKILAN'daki yeri
    ne: str                 # "helmet"; çıplak baş, ayak ve elde ""
    nasil: str              # "glossy red motorcycle"
    yapan: list[str]        # işi yapanlar: başkasına giydirende giyen değildir
    eli: str = ""           # tek eldivenin takıldığı el: "left"


def _sifati(m: re.Match) -> str:
    return re.sub(r"\b(?:same|other|second|first|last|matching)\s+", "", f"{m['nasil'] or m['sade'] or ''}", flags=re.I).strip()


# Önceki sahnedeki giysiye bakan zamir: "gives them to the merchant. ||| The merchant puts them on." Yalnız giyme ve çıkarma sözünde, "He grabs it" başka bir şeydir
_DUNKU = re.compile(rf"\b(?:it|them)\s+(?:back\s+)?(?:on|off){_DURUR}|\b(?:into|out\s+of)\s+(?:it|them)\b", re.I)


# Giyme ve çıkarmanın başka sözleri, tanınan söze çevrilir. Yalnız okumak için: karenin metni yazarın sözüyle kalır.
_GIYSILER = rf"(?:{'|'.join(_TAKILAN.values())})"
_OBEK = rf"(?P<iye>the|an?|his|her|its|their)\s+(?:own\s+)?(?P<soz>(?:{_ARADA_OLMAZ}[\w'’-]+,?\s+){{0,4}}?{_GIYSILER})\b(?!['’-])"
_KISI = r"(?P<kim>him|her|(?:the|his|her)\s+(?:(?!(?:and|with|of|in|into|on)\b)[\w-]+\s+){0,2}?[\w-]+)"
_ONU_CIKARIR = (r"(?:lets?\s+it\s+(?:\w+\s+)?(?:fall|slip|slide|drop)|(?:drops|sheds|removes)\s+it|(?:lifts|slides|slips|takes|pulls|shrugs|peels|tugs)\s+it\s+off|(?:steps|slips|shrugs|wriggles|climbs)\s+out\s+of\s+it)\b")
_TAC, _SOKAR, _SOYAR, _ACAR, _BIRAKIR, _KOLUNA, _KAPAR, _BASINA, _ILISTIRIR = (re.compile(x, re.I) for x in (
    rf"\bcrown(?:s|ing)\s+{_KISI}\s+with\s+{_OBEK}",                                                                     # "She crowns him with the cap"
    rf"\b(?:bundl|swaddl|snuggl)(?:es|ing)\s+{_KISI}\s+(?:up\s+)?(?:into|inside|in)\s+{_OBEK}",                         # "bundles the girl into his coat"
    rf"\bhelp(?:s|ing)\s+{_KISI}\s+(?:(?:to\s+)?(?:take|slip|pull)\s+off|(?:to\s+)?remove|off\s+with|(?:slip\s+|step\s+)?out\s+of)\s+{_OBEK}",
    rf"\b(?:unbutton|unzip|unbuckle|unfasten|undo|unti|unclasp|unstrap|loosen|open)(?:s|es)\s+{_OBEK}(?:\s*,)?\s+(?:and\s+)?(?:then\s+)?(?:\w+ly\s+)?{_ONU_CIKARIR}",
    rf"\blet(?:s|ting)\s+{_OBEK}\s+(?:\w+ly\s+)?(?:fall|slip|slide|drop)\b(?!\s+(?:low|open|forward|down\s+over|over|askew|sideways)\b)",                  # "lets her coat slip from her shoulders"
    rf"\b(?:fold|drap|sling|hang|carr)(?:s|es|ies|ing|ying)\s+{_OBEK}\s+(?:\w+ly\s+)?(?:over|on)\s+(?:his|her|one)\s+(?:own\s+)?(?:\w+\s+)?arm\b",       # "folds her coat over her arm"
    rf"\b(?:pluck|swip|grab|nab|sweep|whisk|flick|yank|knock|lift|tug)(?:s|es|ing)\s+{_OBEK}\s+(?:right\s+|clean\s+)?(?:from|off)\s+(?=(?:his|her|its|the\s+(?:[\w-]+\s+){{0,2}}?[\w-]+['’]s)\s+(?:\w+\s+)?"
    rf"(?:heads?|{_SAC}|shoulders|back|neck|face)\b)",                                                                      # "The eagle plucks the hat from her head"
    rf"\b(?:pop|plop|plunk|plonk|plant|perch|clap|tuck|fold|wind|balanc|nestl)(?:s|es|ing)\s+(?={_OBEK}\s+(?:(?:\w+ly|back|down|low)\s+)?(?:on|onto|over|around|about)\s)",
    rf"\b(?:pin|clip|fasten|attach|fix|hook|stick)(?:s|es|ning|ping|ing)\s+(?P<taki>(?:the|an?|his|her)\s+(?:{_ARADA_OLMAZ}[\w'’-]+,?\s+){{0,4}}?(?:{_TAKILAN['taki']}))\s+(?:on|onto|to)\s+"
    r"(?P<kimin>his|her|the\s+(?:[\w-]+\s+){0,2}?[\w-]+['’]s)\s+(?:own\s+)?(?:[\w-]+\s+){0,2}?(?:chest|coat|jacket|uniform|shirt|dress|lapel|collar|vest|sweater|tunic|cardigan|blazer)\b"))      # "pins the medal to her coat"


def duz_soz(ozel: str, kisiler: dict[str, str]) -> str:
    """"The girl crowns him with her hat" -> "The girl puts her hat on his head": giyme ve çıkarma kalıplarının tanıdığı söz. İkinci çağrıda bir şey değişmez."""
    def obek(m: re.Match) -> str:
        return f"{m['iye']} {m['soz']}"

    def onun(kim: str) -> str:
        return {"him": "his", "her": "her"}.get(kim.lower(), f"{kim}'s")

    def sokar(m: re.Match) -> str:                      # "The grandfather bundles the girl into her coat": kendi montunu giydirir
        kim = next((ad for ad, t in kisiler.items() if re.search(rf"\b(?:{_adlari(ad, t)})\b", m["kim"], re.I)), "")
        cins = {"him": "he", "her": "she"}.get(m["kim"].lower()) or _cinsi(kisiler.get(kim, ""))
        baskasinin = m["iye"].lower() in ("his", "her") and cins and {"his": "he", "her": "she"}[m["iye"].lower()] != cins
        return f"wraps {m['kim']} in {obek(m)}" if baskasinin else f"dresses {m['kim']} in {obek(m)}"

    def soyar(m: re.Match) -> str:                      # "The grandfather helps the girl out of her coat": çıkaran kızdır
        kim = {"him": "he", "her": "she"}.get(m["kim"].lower(), m["kim"])
        return f"helps, and {kim} takes off {obek(m)}"

    for kalip, yerine in ((_TAC, lambda m: f"puts {obek(m)} on {onun(m['kim'])} head"), (_SOKAR, sokar), (_SOYAR, soyar), (_ACAR, lambda m: f"takes off {obek(m)}"), (_BIRAKIR, lambda m: f"takes off {obek(m)}"), (_KOLUNA, lambda m: f"takes off {obek(m)}"),
                          (_KAPAR, lambda m: f"takes {obek(m)} off "), (_BASINA, lambda m: "puts "), (_ILISTIRIR, lambda m: f"puts {m['taki']} on {m['kimin']} chest")):
        ozel = kalip.sub(yerine, ozel)
    return ozel


def giyim(ozel: str, kisiler: dict[str, str], dun: str = "") -> list[Giyim]:
    """Sahnede sırasıyla giyilenler ve çıkanlar. dun: önceki sahnelerde adı geçen son giysi, "the cap"."""
    ozel = duz_soz(ozel, kisiler)
    isler, cogullar, adlar = [], "".join(f"|{_adlari(ad, t)}" for ad, t in kisiler.items() if cogul(t)), "|".join(_adlari(ad, t) for ad, t in kisiler.items())
    onceki = daha_once = ""
    for cumle in _cumleler(ozel):
        c = _acik(cumle, cogullar, adlar, f"{f'{dun}.' if dun and _DUNKU.search(cumle) else ''} {daha_once} {onceki}".strip())          # "The guard takes off his cap. The boy laughs. He puts it back on."
        gruplar: list[list[re.Match]] = []
        for m in _GIYSI.finditer(c):                    # "the helmet and the gloves" tek iştir
            if gruplar and re.fullmatch(r"\s*(?:,\s*(?:and\s+)?|and\s+)?", c[gruplar[-1][-1].end():m.start()], re.I):
                gruplar[-1].append(m)
            else:
                gruplar.append([m])
        for g in gruplar:
            once, sonra = c[:g[0].start()], c[g[-1].end():]
            yer, ne = next(x for x in _TAKILAN if g[0][x]), g[0]["ne"].lower()
            fiil = re.search(rf"{_TAKAR}\s*$", once, re.I)
            kimler: str | re.Match | list[str] | None
            if m := next((y for x in _KENDI_GIYER if (y := x.search(once))), None):
                giydi, bas, kimler = True, m.start(), "kendi"
            elif m := next((y for x in _SARAR if (y := x.search(once))), None):
                giydi, bas, kimler = True, m.start(), m
            elif fiil and re.match(rf"\s+(?:back\s+)?on{_DURUR}", sonra, re.I):
                giydi, bas, kimler = True, fiil.start(), "kendi"
            elif (m := re.search(r"\bwith\s*$", once, re.I)) and re.match(rf"\s+(?:still\s+)?on{_DURUR}", sonra, re.I):
                giydi, bas, kimler = True, m.start(), "kendi"
            # "He raises the hood and steam pours out": arabanın kaputu. Kişinin kapüşonu "his hood" ya da "against the wind" yazar
            elif fiil and ne.startswith("hood") and (re.match(r"(?:his|her|its|their)\b", g[0][0], re.I) or re.match(r"\s+(?:up\s+)?against\b", sonra, re.I)) and (re.match(r"\s+up\b", sonra, re.I) or re.match(r"(?:rais|draw|pull)", fiil[0], re.I) and not re.match(r"\s+(?:back|down|off)\b", sonra, re.I)):
                giydi, bas, kimler = True, fiil.start(), "kendi"
            elif fiil and re.match(r"(?:lower|flip|snap|pull|slid)", fiil[0], re.I) and re.match(r"(?:mask|visor|goggles|veil)", ne) and re.match(_KAPANIR, sonra, re.I):
                giydi, bas, kimler = True, fiil.start(), "kendi"
            elif fiil and (m := _USTUNE.match(sonra)):
                giydi, bas, kimler = True, fiil.start(), m
            elif (m := _ILIKLER.search(c, max(0, g[0].start() - 25))) and m.end() == g[0].start() and not re.match(r"\s+(?:to|on|onto|off|in|from)\b(?!\s+(?:his|her|its|their)\b)", sonra, re.I):
                giydi, bas, kimler = True, m.start(), "kendi"
            elif ne == "helmet" and (m := _KILITLER.search(once)) and not re.match(r"\s+(?:in|inside|into|away)\b", sonra, re.I):
                giydi, bas, kimler = True, m.start(), "kendi"
            elif (_CIKAN_FIIL.search(once) or _DUSER.match(sonra)) and not (
                    _AYARLAR.search(once) and not re.match(r"\s+(?:to|on|onto|off|in|into|from|around|inside|away|down)\b", sonra, re.I)
                    or _BASTIRIR.search(once) and _YERINDE.match(sonra) or re.match(rf"\s+on\s+(?:his|her|its|their)\s+(?:\w+\s+)?(?:{_BEDENDE[yer]})\b", sonra, re.I)
                    # "she runs along the beach, holding her bonnet", "pushes the cap up with one finger": başındadır
                    or _TUTAR.search(once) and re.match(r"(?:hat|cap|bonnet|beret|crown|scarf|shawl|cloak|cape|coat)$", ne) and (
                        re.match(r"(?:his|her|its|their)\b", g[0][0], re.I) and re.match(r"\s*(?:[,.;]|$|(?:closed|shut|tight)\b)", sonra) or re.search(r"\bpush", once[-10:], re.I) and re.match(r"\s+(?:up|back)\b", sonra, re.I))):
                m = re.search(rf"(?:{_TAKAR}|{_ALIR})[^,;]*$", once, re.I)
                giydi, bas, kimler = False, m.start() if m else 0, "kendi"
            else:
                continue
            yapan = _ozne(c[:bas], kisiler, sonra, onceki)
            if giydi and len(yapan) == 1 and (alan := _eline_alan(c[:bas], onceki, ne, yapan[0], kisiler)):
                yapan = [alan]
            if isinstance(kimler, str):
                kimler = yapan
            else:
                kimler = _kime(kimler, yapan, kisiler, yer, bool(re.search(_KOYAR, once, re.I) and _EGILIR.search(ozel)))
                giydi = kimler != []            # bir eşyanın üstüne konan giysi çıkmıştır
                kimler = ["?"] if kimler is None else kimler or yapan
            eli = re.match(r"[^,.;]*?\b(left|right)\s+hand\b", sonra, re.I) if yer == "el" and not _COGULU.search(ne) else None
            isler += [Giyim(giydi, kimler, next(x for x in _TAKILAN if y[x]), y["ne"].lower(), _sifati(y), yapan, eli[1].lower() if eli else "") for y in g]
        isler += [Giyim(False, _ozne(c[:m.start()], kisiler), yer, "", "", []) for yer, kalip in _CIPLAK if (m := kalip.search(c))]
        daha_once, onceki = onceki, c
    return isler


def _teki(ne: str) -> str:
    """"helmets" -> "helmet", "scarves" -> "scarf": aynı giysiyi tanımak için."""
    return re.sub(r"(?<!s)s$", "", re.sub(r"ves$", "f", ne.lower()))


def _tarifte(ne: str, tarif: str) -> bool:
    return bool(re.search(rf"\b{re.escape(_teki(ne))}(?:e?s|ed)?\b", tarif, re.I))


def _sozu(ne: str, nitelikler: list[str], nesneler: list[str]) -> tuple[str, str]:
    """(giysinin nitelikleriyle adı, filmin ana eşyasıysa onun cümlesi): "glossy red motorcycle helmet with a clear visor"."""
    for cumle in nesneler:
        ad, _, tarif = NESNE.match(cumle)[1].rstrip(".!?").partition(",")
        if re.search(rf"\b{re.escape(_teki(ne))}", ad.split(" of ")[0].split(" with ")[0], re.I):
            m = re.match(rf"\s*(?:an?\s+|the\s+|one\s+)?(?P<soz>(?:(?!(?:and|with|of|in|on|for|that|which)\b)[\w'’-]+,?\s+){{0,6}}?{re.escape(ne)})\b(?P<ile>\s+with\s+[^,.;]{{3,60}})?", tarif, re.I)
            return (f"{m['soz']}{m['ile'] or ''}" if m else re.sub(r"^(?:the|an?|his|her)\s+", "", ad, flags=re.I)), cumle
    return f"{max(nitelikler, key=lambda x: len(x.split()), default='')} {ne}".strip(), ""


def _gorunur(yer: str, no: int | None, ozel: str) -> bool:
    """Giysinin takıldığı yer bu kadrajda görünür mü? Yüz çekiminde çizmeyi yazmak kamerayı geri çeker; geniş çekimde madalya büyük çizilir."""
    dar = no == YAKIN_YUZ
    return {"taki": dar or no == YAKIN_YUZ - 1, "ayak": no is None or no >= YAKIN_YUZ + 1, "sirt": not dar and no != YAKIN_YUZ - 1, "el": not dar and not _PARMAK.search(ozel)}.get(yer, True)


def _ana_esya_yaz(sahne: str, ozel: str, cumle: str) -> str:
    """Ana eşyanın cümlesini botun koyduğu yere, kişilerin ardına ve olayların önüne koyar."""
    ilk = (_cumleler(ozel) or [""])[0]
    i = max([m.end() for kalip in (IKINCI, UCUNCU) if (m := kalip.search(sahne))], default=-1)
    i = i if i >= 0 else sahne.find(ilk) if ilk else -1
    return f"{sahne[:i].rstrip()} {cumle} {sahne[i:].lstrip()}".strip() if i >= 0 else sahne


def giyilen_hafizasi(prompt: str) -> str:
    """Filmin metni (sahneler " ||| " ile ayrık): bir sahnede giyilen giysi, çıkana, verilene, düşene kadar sonraki sahnelerde de yazılıdır. İkinci çağrıda bir şey değişmez."""
    from otonom_ayni import _ekle

    sahneler = [s.strip() for s in prompt.split("|||") if s.strip()]
    if len(sahneler) < 2 or not _GIYSI.search(prompt):
        return prompt
    kahraman, _, ozel, son, yerler = yerlere_ayir(sahneler)
    if not kahraman:
        return prompt
    yeni, ikinciler, ucunculer = list(sahneler), ikinci_ayir(sahneler)[1], ucuncu_ayir(sahneler)[1]
    nesneler = list(dict.fromkeys(m[0].strip() for s in sahneler if (m := NESNE.search(s))))
    ustunde: dict[str, dict[str, tuple[str, str, str, str]]] = {}      # kişi -> giysi ("helmet") -> (yeri, yazıldığı ad, giyildiği mekân, tek eldivenin eli)
    sifatlar: dict[str, list[str]] = {}
    dun = ""
    for i, o in enumerate(ozel):
        kisiler = {_ad(t): t for t in (kahraman, ikinciler[i], ucunculer[i]) if t and _ad(t)}
        if len(kisiler) < sum(map(bool, (kahraman, ikinciler[i], ucunculer[i]))):
            continue                                                    # iki kişinin adı aynı: kimin giydiği söylenemez
        if _SONRA.search(o):
            ustunde.clear()
        for c in _cumleler(o):
            if m := _SOYUNUK.search(c):
                for ad in _ozne(c[:m.start()], kisiler):                # uyuyan bebek battaniyesinde kalır
                    ustunde[ad] = {x: y for x, y in ustunde.get(ad, {}).items() if x == "blanket" and not re.search(r"bath|shower", m[0], re.I)}
            if m := _YER_ICER.search(c):
                for ad in _ozne(c[:m.start()], kisiler):
                    ustunde[ad] = {x: y for x, y in ustunde.get(ad, {}).items() if not _YUZU_ORTER.search(x)}
        for ad in kisiler:
            ustunde[ad] = {x: y for x, y in ustunde.get(ad, {}).items() if not (_EVDE.search(yerler[i]) and y[2] != yerler[i] and _YUZU_ORTER.search(x)) and not (x == "blanket" and _HIZLI.search(o))}
        isler, anilan = giyim(o, kisiler, dun), {_teki(m["ne"]) for m in _GIYSI.finditer(o)}
        no = _kadraj_no(tek_olcek(o, kahraman), kahraman)
        for ad, tarif in kisiler.items() if no != AYRINTI and not _ONCE.search(o) else ():
            burada = ad != _ad(kahraman) or re.search(rf"\b(?:{_adlari(ad, tarif)}|{_ZAMIR.get(_cinsi(tarif), 'it|its|they|their|them')})\b", o, re.I)
            degisen = {x.yer for x in isler if ad in x.kimler}
            yaz = [(x, y) for x, y in ustunde[ad].items() if burada and x not in anilan and y[0] not in degisen and _gorunur(y[0], no, o)][:3]
            if not yaz:
                continue
            sozler = [_sozu(y[1], sifatlar.get(x, []), nesneler) for x, y in yaz]
            onun = {"he": "his", "she": "her"}.get(_cinsi(tarif), "its")
            giydikleri = [f"the {soz}{' up' if x == 'hood' else f' on {onun} {y[3]} hand' if y[3] else ''}" for (x, y), (soz, _) in zip(yaz, sozler)]
            sarili = [x == "blanket" or y[0] in ("ust", "boyun") and bool(_BEBEK.search(tarif)) for x, y in yaz]
            metin = yeni[i]
            for fiil, liste in ((("wear", "wears"), [g for g, s in zip(giydikleri, sarili) if not s]), (("are wrapped in", "is wrapped in"), [g for g, s in zip(giydikleri, sarili) if s])):
                if liste:
                    metin = _ekle(metin, son, f"The {ad} {fiil[not cogul(tarif)]} {' and '.join(filter(None, [', '.join(liste[:-1]), liste[-1]]))}.")
            # Ana eşyanın cümlesi girince kare eşyanın görseline bakar, denetçi "Can you see the helmet in this image?" diye sorar. İki kişide de varsa "iki kask" sorusu yanılır.
            esya = next((cumle for (x, _), (_, cumle) in zip(yaz, sozler) if cumle and not any(x in ustunde.get(k, {}) or _tarifte(x, t) for k, t in kisiler.items() if k != ad)), "")
            if esya and not NESNE.search(metin) and len(esya) + len(metin) < EN_UZUN:
                metin = _ana_esya_yaz(metin, o, esya)
            if len(metin) <= EN_UZUN:
                yeni[i] = metin
        dun = next((f"the {m['ne']}" for m in reversed([*_GIYSI.finditer(o)])), dun)
        if _ONCE.search(o):                                             # geçmişte giydiği bugün üstünde değildir
            continue
        for m in _GIYSI.finditer(o):
            if not m["iyesi"] and (soz := _sifati(m)):
                sifatlar.setdefault(_teki(m["ne"]), []).append(soz)
        for x in isler:
            ne = _teki(x.ne)
            if not x.giydi:
                kimden = [ad for ad in x.kimler if not ne or ne in ustunde.get(ad, {})] or ([] if not ne else list(ustunde))
                for ad in kimden:
                    ustunde[ad] = {y: z for y, z in ustunde.get(ad, {}).items() if not (y == ne if ne else z[0] == x.yer)}
                continue
            if x.nasil:                                                 # giydiği şapkanın nitelikleri, filmdeki başka bir şapkanınkinden önce gelir
                sifatlar[ne] = [y for y in sifatlar.get(ne, []) if set(x.nasil.split()) <= set(y.split())] + [x.nasil]
            for ad in ustunde if x.kimler != x.yapan else ():           # başkasına geçen giysi öncekinin üstünde kalmaz
                ustunde[ad].pop(ne, None)
            for ad in x.kimler:
                if ne == "visor" and ("helmet" in anilan or "helmet" in ustunde.get(ad, {})):
                    continue                                            # siperlik kaskın parçasıdır, onunla çıkar
                # Tarifinde yazan her sahnede zaten yazılır; verenin tarifinden çıkanı otonom_ayni._giysiler izler
                if ad not in kisiler or _tarifte(ne, kisiler[ad]) or x.kimler != x.yapan and any(_tarifte(ne, t) for t in kisiler.values()):
                    continue
                tek = x.ne if cogul(kisiler[ad]) or x.yer in ("el", "ayak") or ne in _CIFT else ne
                ustunde[ad] = {y: z for y, z in ustunde.get(ad, {}).items() if z[0] != x.yer or x.yer in ("ust", "boyun", "taki")} | {ne: (x.yer, tek, yerler[i], x.eli)}
    return " ||| ".join(yeni) if yeni != sahneler else prompt
