"""Islanan kişi kuruyana kadar ıslak kalır.

31 Aralık 2026, işlemcide aynı tohumla: denize düşen adamın sonraki sahnesi "He sits on the wooden chair, shivering" kupkuru saç ve giysiyle çizildi, her sahne aynı kuru ana
görsele bakıyor. "Soaked, he sits ..." yazınca saçı yine kuru kaldı, yalnız havada damlalar vardı; "His hair and clothes are soaking wet." saçı alnına yapıştırdı. Senaryo baştan
sona okunur: suya düşen, dalga yiyen, sudan çıkarılan ya da ıslak anlatılan insanın sonraki sahnelerine bu cümle eklenir; kurulanınca, üstünü değiştirince ya da zaman atlayınca
durur. Yalnız insan; kim olduğu belirsiz cümlede hiçbir şey değişmez.
"""
from __future__ import annotations

import re

from otonom_ayni import _ekle
from otonom_kareler import AYRINTI, GIYDIGI, KAMERA, ONSUZ, _BASLIK_ADI, _ad, _cumleler, _kadraj_no, ikinci_ayir, nesne_ayir, tek_olcek, ucuncu_ayir, yerlere_ayir

_SU = r"(?:water|waves?|river|lake|sea|ocean|pool|pond|stream|canal|surf|rapids|creek|lagoon|harbou?r|bay|floodwater|swamp|marsh|fountain)"
_GIYSI = r"(?:clothes|clothing|coat|overcoat|raincoat|jacket|shirt|sweater|pullover|uniform|dress|trousers|jeans|suit|vest|tunic|robe|cloak|cape|pinafore|skirt|hoodie|cardigan|blouse|kaftan)"
_SAC = r"(?:hair|curls|braids?|beard|ponytail|locks|bangs|fringe)"
_SIRILSIKLAM = r"(?:soaked|drenched|sodden|soaking\s+wet|dripping\s+wet|waterlogged)"
_SIFAT = r"(?:(?!(?:and|with|as|while|sleeves?|cuffs?|hems?)\b)[\w-]+\s+)"
# "Soaked, he ...", "she stands there, drenched to the skin,"; "soaked to the knees" dizine kadar suya girmektir
_KENDI = re.compile(rf"(?:^(?:(?:still|now|completely|thoroughly|utterly)\s+)?|(?:,|\band|\bis|\bstands|\bsits|\blies|\bthere|\bstill|\bcompletely|\bthoroughly)\s+){_SIRILSIKLAM}(?=\s*(?:[,;.]|$)|"
                    r"\s+(?:(?:from\s+head\s+)?to\s+(?:the|his|her)\s+(?:skin|bone|toe|chest|waist|shoulders)|from\s+head\s+to\s+toe|through|and|as|"
                    r"(?:in|with|by|from)\s+(?:the\s+)?(?:\w+\s+)?(?:rain|water|rainwater|seawater|spray|sea|waves?|storm))\b)", re.I)
_USTU = re.compile(rf"\b(?P<iye>his|her)\s+{_SIFAT}{{0,2}}?(?:{_SIRILSIKLAM}|wet|dripping)\s+{_SIFAT}{{0,3}}?(?:(?P<sac>{_SAC})|(?P<giysi>{_GIYSI}))\b(?!\s+(?:sleeves?|cuffs?|hems?))|"
                   rf"\b(?P<sac2>{_SAC})\s+(?:(?:is|are|hangs?|clings?|sticks?|still|plastered)\s+)?{_SIFAT}{{0,3}}?(?:soaked|drenched|soaking|dripping|wet)\b|"
                   rf"\b(?:water|rain|rainwater|seawater|drops)\s+(?:drip|run|stream|pour|fall|trickl)\w*\s+(?:from|off|down)\s+(?P<iye2>his|her)\s+{_SIFAT}{{0,2}}?(?:(?P<sac3>{_SAC})|(?P<giysi3>{_GIYSI}))\b|"
                   rf"\b(?P<giysi2>{_GIYSI})\s+(?:(?:is|are|hangs?|clings?|still)\s+)?{_SIFAT}{{0,3}}?(?:soaked|drenched|soaking|dripping|wet)\b(?!\s+(?:at|to)\s+the\s+(?:hem|cuffs?|sleeves?|knees?|elbows?))", re.I)
_DUSER = re.compile(rf"\b(?:falls|jumps|dives|plunges|leaps|slips|tumbles|crashes|drops|topples|is\s+(?:\w+\s+)?(?:thrown|pulled|dragged|swept|knocked|pushed))\s+"
                    rf"(?:(?!(?:and|on|onto|to|towards?|beside|near|across|the|an?|his|her|its?|their|him|them|another|some|one)\b)[\w'’-]+\s+){{0,3}}?(?:(?:off|from|over)\s+(?:the|an?)\s+(?:[\w'’-]+\s+){{1,3}}?)?"
                    rf"(?:into|under|beneath)\s+(?:the|an?)\s+(?:(?!(?:and|with|of|from|near|by|on)\b)[\w'’-]+\s+){{0,3}}?{_SU}\b(?!\s+(?:bank|shore|side|edge|level|bottle|glass|tank|pump|street|road|house))|"
                    r"\b(?:falls|jumps|dives|leaps|tumbles|slips|goes|is\s+(?:\w+\s+)?(?:thrown|pulled|dragged|swept|knocked|washed))\s+overboard\b|"
                    r"\b(?:in|into|through|under)\s+(?:the\s+)?(?:pouring|driving|torrential|lashing|heavy)\s+rain\b|"
                    r"\b(?:swims|goes\s+under|sinks\s+(?:under|beneath|below))\b", re.I)
_YAN_CUMLE = re.compile(r",?\s+\b(?:as|while|when|until|and|but|before|after|where|then)\s+(?=(?:the|an?|his|her|he|she|it|they)\b)", re.I)
_SUDAN = rf"(?:up\s+)?(?:out\s+of|from)\s+(?:the|an?)\s+(?:(?!(?:and|with|of|from|near|by|on)\b)[\w'’-]+\s+){{0,3}}?{_SU}\b"
_CIKAR = re.compile(rf"\b(?:climbs|crawls|emerges|rises|scrambles|staggers|stumbles|wades|bursts|(?:hauls|drags|pulls|heaves)\s+(?:himself|herself)|is\s+(?:pulled|dragged|lifted|hauled|fished))\s+{_SUDAN}", re.I)
_CIKARIR = r"\b(?:pulls|drags|lifts|hauls|carries|fishes|heaves|scoops|saves|rescues)\s+(?:{})\s+"
_VURUR = re.compile(rf"\b(?:waves?|water|sea|surf|spray|rain|downpour|torrent)\b[^.;]{{0,60}}?\b(?:(?:crash|break|slam|pour|wash|splash|sweep|dump)\w*\s+(?:down\s+)?(?:over|on|onto|against|across)|(?:soak|drench|engulf|swallow)\w*)\s+"
                    rf"(?P<kim>him|her|his)\b(?=\s*(?:[,;.]|$)|\s+(?:and|as|from|while|until|to|in|again|completely)\b|\s+{_SIFAT}{{0,3}}?(?:head|back|shoulders|body|chest|face|{_GIYSI}|{_SAC})\b)", re.I)
_KURUTUR = re.compile(rf"\b(?:dries|drying|towels|towell?ing)\s+(?:himself|herself|off|(?:his|her)\s+{_SIFAT}{{0,2}}?(?:{_SAC}|{_GIYSI}|face|body))\b", re.I)
_KURU = re.compile(rf"\b(?:changes?|changed|changing)\s+(?:into|(?:his|her)\s+clothes)|\b(?:dry|fresh|clean)\s+{_SIFAT}{{0,2}}?(?:{_GIYSI}|{_SAC})\b|\b(?:now|finally|completely)\s+dry\b|"
                   rf"\b(?:{_GIYSI}|{_SAC})\s+(?:(?:is|are|has|have)\s+)?(?:now\s+)?(?:dry|dried)\b|"
                   r"\b(?:next|following)\s+(?:morning|day|evening|night|week|month|spring|summer|autumn|winter|year)\b|\b(?:hours?|days?|nights?|weeks?|months?|seasons?|years?)\s+later\b|\blater\s+that\s+(?:day|night|evening|week)\b|"
                   r"\bby\s+(?:morning|dawn|noon|evening|nightfall)\b", re.I)
_ORTULU_YAGMUR = re.compile(r"\brain\b.*\bumbrella|\bumbrella\b.*\brain\b", re.I | re.S)
_OLMADI = re.compile(r"\b(?:almost|nearly|cannot|can't|does\s+not|doesn't|never|without|before|if|as\s+if|as\s+though|about\s+to|tries\s+to|dreams?|imagines?|remembers?|photo\w*|painting|picture)\b", re.I)
_BEDENI = rf"(?:hands?|arms?|fingers|face|eyes|lips|jaw|chest|shoulders?|legs?|boots|teeth|breath|knees|{_GIYSI}|{_SAC})"
_SUDA = re.compile(r"\b(?:swims|swimming|underwater|floats|floating|submerged)\b|\b(?:under|beneath|below)\s+(?:the\s+)?(?:water|surface|waves?)\b", re.I)
_SOYUNUK = re.compile(r"\b(?:swimsuit|swim\s*(?:trunks|wear)|bathing\s+suit|bikini|wetsuit|diving\s+suit|diver|drysuit|spacesuit|space\s+suit|armou?r)\b", re.I)
YAZILAN = re.compile(r"(?:^|\s)(?P<kim>His|Her|The (?P<ad>[\w-]+)'s) (?P<yer>hair and clothes|hair|clothes) (?:is|are) soaking wet(?:, dark and heavy with water)?\.$")
# Yalnız "soaking wet" balıkçının ceketine boya gibi beyaz benekler çizdi; "dark and heavy with water" pantolonu koyulttu, kadının saçını ve eteğinin ucunu damlattı
ISLAK = "soaking wet, dark and heavy with water"
_ZAMIR = {"man": "he", "boy": "he", "woman": "she", "girl": "she"}


def _bastan_asagi(c: str) -> set[str]:
    """"Soaked, he ...": "hair" ve "clothes"; "soaked to the chest" yalnız "clothes"; ıslak anlatılmıyorsa boş küme."""
    m = _KENDI.search(c)
    return set() if not m else {"clothes"} if re.match(r"\s+to\s+(?:the|his|her)\s+(?:chest|waist|shoulders)\b", c[m.end():], re.I) else {"hair", "clothes"}


def _ustu_islak(c: str, onun: str) -> set[str]:
    """Cümlede ıslak anlatılan saç ("hair") ve giysi ("clothes"). Başkasınınki ("he wrings out her wet dress") sayılmaz."""
    return {"hair" if m["sac"] or m["sac2"] or m["sac3"] else "clothes" for m in _USTU.finditer(c) if (m["iye"] or m["iye2"] or onun).lower() == onun}


def _kisinin_hali(kisi: str, sahneler: list[tuple[str, str, list[str] | None]], bas_kisi: bool) -> list[str]:
    """Her sahneye yazılacak ıslaklık cümlesi ya da "". sahneler: (olaylar, yer cümlesi, sahnedeki öteki kişilerin tarifleri) ya da kişi o sahnede yoksa (olaylar, yer, None)."""
    from otonom_denetci import _cinsi, _insan

    ad = _ad(kisi)
    zamir = _ZAMIR.get(_cinsi(kisi)) or next((x for x in ("he", "she") if bas_kisi and re.search(rf"\b{x}\b", " ".join([kisi, *(o for o, _, _ in sahneler)]), re.I)), "")
    if not ad or _insan(kisi) != 1 or _SOYUNUK.search(kisi) or _KENDI.search(kisi) or bas_kisi and not zamir:
        return [""] * len(sahneler)
    onu, onun = {"he": ("him", "his"), "she": ("her", "her"), "": ("-", "-")}[zamir]
    adi = rf"(?:The|An?)\s+(?:(?!(?:the|an?|his|her|to|at|in|on|of|and|with|into|toward|towards)\b)[\w-]+\s+){{0,3}}?{re.escape(ad)}\b"
    sapkali = bool(re.search(rf"\b(?:{_BASLIK_ADI}|hood)\b", kisi, re.I))
    islak, yazilacak = set(), []
    for o, yer_metni, otekiler in sahneler:
        olaylar = [c for c in _cumleler(o) if not KAMERA.search(c)]
        # Aynı zamirle anılabilecek biri daha varsa kahramanın zamiri yalnız ötekinin adı geçene kadar kesindir; ikinci kişi adıyla anılır
        es = [x for x in otekiler or () if _insan(x) and _ZAMIR.get(_cinsi(x)) in (None, zamir)]
        if _KURU.search(f"{yer_metni} {o}"):
            islak = set()
        if otekiler is None:
            yazilacak.append("")
            continue
        simdi, sonra, suda, belirsiz = set(islak), set(islak), False, bool(es) and not bas_kisi or not zamir
        burada = not bas_kisi            # ikinci kişinin tarifi yalnız göründüğü sahneye yazılır
        for c in olaylar:
            yazili = YAZILAN.search(c)
            if yazili and (yazili["ad"].lower() != ad if yazili["ad"] else not bas_kisi):
                continue
            ozne = adi + r"(?!['’])" + ("" if belirsiz else rf"|{zamir}\b")
            iye = rf"{adi}['’]s" + ("" if belirsiz else rf"|{onun}")
            # "The boat capsizes and he falls overboard", "He watches as the boy falls into the river": her yan cümle kendi öznesiyle okunur
            kendi, bedeni = "", ""
            for y in _YAN_CUMLE.split(c):
                govde = re.sub(r"^[^,;.]{0,40},\s+", "", y)
                if re.match(ozne, y, re.I) or re.match(ozne, govde, re.I):
                    kendi += y + "; "
                elif re.match(rf"(?:{iye})\s+(?:[\w-]+\s+){{0,3}}?{_BEDENI}\b", govde, re.I):
                    bedeni += re.sub(rf"^(?:{iye})\b", onun if zamir else "his", govde, flags=re.I) + "; "
            onu_ = rf"{adi}(?!['’])" + ("" if belirsiz else rf"|{onu}")
            burada |= bool(kendi or bedeni or re.search(rf"\b(?:hugs|holds|pulls|drags|hauls|carries|lifts|helps|wraps|embraces|leads|supports)\s+(?:{onu_})\b", c, re.I))
            suda |= bool(_SUDA.search(kendi))
            if not _OLMADI.search(c) and not (yazili and set(yazili["yer"].split(" and ")) <= simdi):
                yer = set(yazili["yer"].split(" and ")) if yazili else _bastan_asagi(kendi) | _ustu_islak(kendi + bedeni, onun if zamir else "his")
                if _CIKAR.search(kendi) or re.search(_CIKARIR.format(onu_) + _SUDAN, c, re.I):
                    yer = {"hair", "clothes"}
                simdi |= yer
                sonra |= yer
                if _KURUTUR.search(kendi) or re.search(rf"\b(?:dries|towels)\s+(?:{onu_})\b", c, re.I):       # havluyla kurulanan bu karede daha ıslaktır
                    sonra = set()
                if _DUSER.search(kendi) and not _ORTULU_YAGMUR.search(o) or not belirsiz and any(m["kim"].lower() in (onu, onun) for m in _VURUR.finditer(c)):
                    sonra = {"hair", "clothes"}
            belirsiz = belirsiz or any(re.search(rf"\b{re.escape(_ad(x))}\b", c, re.I) for x in es)
        yer = [x for x in ("hair", "clothes") if x in simdi and not (x == "hair" and sapkali and "clothes" in simdi)]
        var = yer and burada and not suda
        kimin = f"The {ad}'s" if es or not bas_kisi else onun.capitalize()
        yazilacak.append((f"{kimin} hair is soaking wet." if yer == ["hair"] else f"{kimin} {' and '.join(yer)} are {ISLAK}.") if var else "")
        islak = sonra
    return yazilacak


def _yaz(sahne: str, son: str, cumle: str) -> str:
    """Olayların ardına, giysi hafızasının cümlelerinin önüne: o, kendi cümlelerini her çağrıda silip sona yazar."""
    c = _cumleler(_ekle(sahne, son, cumle))
    i = j = c.index(cumle)
    while j > 1 and (ONSUZ.match(c[j - 1]) or GIYDIGI.match(c[j - 1])):
        j -= 1
    c.insert(j, c.pop(i))
    return " ".join(c)


def islak_hafizasi(prompt: str) -> str:
    """Filmin metni: suya düşen, dalga yiyen ya da ıslak anlatılan her kişinin sonraki sahnelerinde "His hair and clothes are soaking wet." İkinci çağrıda bir şey değişmez."""
    from otonom_denetci import _tarifi

    sahneler = [s.strip() for s in prompt.split("|||") if s.strip()]
    if len(sahneler) < 2:
        return prompt
    ucsuz, ucunculer = ucuncu_ayir(nesne_ayir(sahneler)[0])
    sade, ikinciler = ikinci_ayir(ucsuz)
    _, bas, ozel, son, yerler = yerlere_ayir(sade)
    kahraman, yanlar = _tarifi(bas), [[x for x in y if x] for y in zip(ikinciler, ucunculer)]
    adlari = dict.fromkeys(_ad(x) for y in yanlar for x in y)
    haller = [_kisinin_hali(kahraman, list(zip(ozel, yerler, yanlar)), True)]
    for ad in adlari:
        if ad and ad != _ad(kahraman):
            tarif = next(x for y in yanlar for x in y if _ad(x) == ad)
            haller.append(_kisinin_hali(tarif, [(o, y, [kahraman, *(x for x in yan if _ad(x) != ad)] if any(_ad(x) == ad for x in yan) else None) for o, y, yan in zip(ozel, yerler, yanlar)], False))
    yeni = []
    for i, s in enumerate(sahneler):
        if _kadraj_no(tek_olcek(ozel[i], bas), bas) != AYRINTI:
            kimler = {m["kim"] for c in _cumleler(ozel[i]) if (m := YAZILAN.search(c))}
            for h in haller:
                if h[i] and not any(h[i].startswith(k) for k in kimler):
                    s = _yaz(s, son, h[i])
        yeni.append(s)
    return prompt if yeni == sahneler else " ||| ".join(yeni)


# Denetçiye sorulan (üç kişi, 31 Aralık): kuru saça "evet" en çok 0,15, ISLAK sözüyle çizilene 0,44-0,94; kuru giysiye en çok 0,22, ıslağına 0,80-0,92. Tam boyda ıslaklığı
# seçilmeyen kare 0,16 ve 0,20 aldı. "Is the man in this image soaking wet?" iyi çizimde bile 0,09.
SAC_ISLAK, GIYSI_ISLAK = "Is the hair of the {} in this image wet?", "Are the clothes of the {} in this image wet?"
_SACI_ORTULU = re.compile(r"\b(?:hood|hat|cap|umbrella|towel|blanket|helmet|headscarf|shawl)\b", re.I)


def islak_sorusu(ozel: str, bas: str) -> list[tuple[str, str, bool]]:
    """Sahnenin her ıslaklık cümlesinin sorusu. Saç cümlede yoksa ya da sahnede örtülüyse giysi sorulur."""
    from otonom_denetci import _cinsi, _tarifi

    sorular = []
    for m in filter(None, map(YAZILAN.search, _cumleler(ozel))):
        kim = m["ad"] or _cinsi(_tarifi(bas)) or _ad(_tarifi(bas))
        saci = "hair" in m["yer"] and not _SACI_ORTULU.search(ozel)
        if saci or "clothes" in m["yer"]:
            sorular.append(("islak", (SAC_ISLAK if saci else GIYSI_ISLAK).format(kim), True))
    return sorular
