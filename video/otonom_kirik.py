"""Bir sahnede kırılan ana eşya o sahnede ve sonrasında kırık kalır.

30 Aralık 2026, alz5c0g9: "He snaps the bottle in one swift motion, crushing it against the iron rim" diyen sahnede şişe elde sağlam çizildi, klipte boynu elin içinde eridi;
ara çekimde kırıkların ortasında, finalde yine elde sağlam duruyordu. Ana eşyanın sağlam görseli referans verilmeyince de değişmedi: "the bottle" sözü sağlam şişe
çizdiriyor. Kırılma anı yerine hemen sonrası yazılınca ("Jagged shards of broken amber glass lie scattered against the iron rim ...") üç çizimde de yalnız parçalar vardı.

Yırtılan mektup da öyleydi: "tears the letter in half" sahnesi doğru çizildi, sonraki sahnede "drops the torn letter into the stove" mühürlü, bütün bir mektup
çizdirdi. "The torn pieces of yellowed paper" yazılıp mektubun görseli verilmeyince yalnız yırtık parçalar vardı.

Metin baştan sona burada değişir; kare, klip ve denetçi aynı sahneyi okur. Yalnız tanınan söz ve malzeme değişir, belirsiz cümleye dokunulmaz.
"""
from __future__ import annotations

import re

from otonom_denetci import NESNE, _RENK
from otonom_kareler import KAMERA, _KAMERAYA, _ad, _adi, _cumleler, _gecer, nesne_ayir, olaylar, yerlere_ayir

_CAM = r"bottle|jar|vial|flask|carafe|decanter|hourglass|goblet|chandelier|bulb|lens|mirror|globe|orb|beaker|tumbler|monocle"
_SERAMIK = r"vase|bowl|cup|mug|teacup|teapot|jug|pitcher|urn|plate|saucer|figurine|pot|tile|dish|platter|amphora|piggy bank|mask|statuette|ornament"
_MALZEME = r"glass|crystal|porcelain|ceramic|clay|terracotta|earthenware|stoneware|china|marble|plaster|jade|alabaster|obsidian"
# "Metal bowl", "wooden mask": bunlar tuzla buz olmaz
_KIRILMAZ = re.compile(r"\b(?:metal|iron|steel|brass|copper|bronze|tin|pewter|silver-plated|wooden|wood|oak|leather|plastic|paper|cloth|woven|rubber|enamel(?:led|ed)?|cast)\b", re.I)
_ZATEN = re.compile(r"\b(?:broken|shattered|smashed|shards?|fragments?|halves|half of|pieces? of|chipped away)\b", re.I)
_TON = r"(?:deep|dark|pale|light|bright|soft|smoky|milky|frosted)"

_BIRAK = r"(?!\s+(?:shut|closed|off|free|loose|back|up|(?:on|down)(?!\s+(?:on|onto|against|the|his|her|its|an?)\b)|into\s+(?:place|focus|view|song|flames?))\b)"
_KIRAR = r"(?:shatter(?:s|ing)|smash(?:es|ing)|crush(?:es|ing)|break(?:s|ing)|snap(?:s|ping))"
_KIRILIR = r"(?:shatters|smashes|breaks|bursts|explodes)"
_DUSER = r"(?:slips|falls|drops|tumbles|crashes|hits|strikes|topples|flies|rolls|lands|slams)"
_KIRILIRKEN = r"(?:shatter(?:s|ing)|smash(?:es|ing)|break(?:s|ing))"
_NESNESIZ = r"(?!\s+(?:the|his|her|its|their|a|an|it|him|them|free|loose|away|through|open|down)\b)"
_OLMADI = re.compile(r"\b(?:not|never|without|almost|nearly|about\s+to|before|if|as\s+though|would|could|might|may|threat\w+|barely|instead|refuses?|imagin\w+|remember\w*|dream\w*|until|unless|"
                     r"ready\s+to|tr(?:y|ies|ying)\s+to|wants?\s+to|fear\w*|afraid|keeps?|stops?|prevents?|sav(?:es|ing)|catch(?:es|ing))\b|n['’]t\b", re.I)
# Eşya yeniden sağlam: "He glues the bowl back together", "the restored vase", "a new bottle"
_ONARILDI = r"(?:repair|mend|restor|fix(?:es|ing|ed)|glu(?:e|ing)|rebuil|reassembl|whole\s+again|intact|unbroken|back\s+together|(?:new|another|second|other|identical|spare)\s+(?:[\w-]+\s+){0,3}?%s)"
_YER = re.compile(r"\b(?:(?:on|onto|against|across|over|upon)\s+(?:the|his|her|its|a|an)\s+(?:(?!(?:and|as|while|with|that|which)\b)[\w'’-]+\s*){1,6}?(?:of\s+(?:the|his|her)\s+[\w-]+)?|"
                  r"at\s+(?:his|her|their)\s+feet)(?=\s*(?:[,.;]|$|(?:and|as|while|with|sending|scattering)\b))", re.I)
_YERDE = re.compile(r"\b(?:floor|ground|street|pavement|cobble\w*|road|sidewalk|deck|sand|grass|snow|dirt|steps?|stairs|wall)\b", re.I)


# "the window beside the vase": araya giren söz sıfat olmalı
_BAGLAR = (r"(?:and|or|but|of|on|in|into|onto|with|without|from|at|to|by|as|while|when|against|near|next|over|under|behind|beside|between|through|inside|outside|around|before|after|across|along|past|"
           r"above|below|beneath|towards?|off|out|for|like|the|his|her|its|their|an?|that|which|who|is|are|shards?|pieces?|fragments?)")


def _obek(ad: str) -> str:
    """Eşyanın adının geçtiği söz öbeği: "the heavy sulfur bottle"; "the bottle's neck" ve "the bottle cap" eşyanın kendisi değildir."""
    return (rf"(?:the|his|her|its|their|an?)\s+(?:(?!{_BAGLAR}\b)[\w'’-]+,?\s+){{0,4}}?{re.escape(ad)}\b"
            r"(?!['’]s\b|-|\s+(?:cap|cork|lid|label|stopper|neck|shop|maker|holder|opener|rack|shelf|collection)\b)")


def malzeme(tarif: str) -> str:
    """Kırıldığında parçalarının neye benzediği: "deep amber glass". Tuzla buz olmayan ya da zaten kırık anlatılan eşyada ""."""
    ad = _adi(tarif)
    if not ad or _KIRILMAZ.search(tarif) or _ZATEN.search(tarif):
        return ""
    m = re.search(rf"\b({_MALZEME})\b", tarif, re.I)
    ne = m[1].lower() if m else "glass" if re.fullmatch(_CAM, ad) else "ceramic" if re.fullmatch(_SERAMIK, ad) else ""
    if not ne:
        return ""
    govde = re.split(r"\b(?:with|bearing|holding|containing|filled|sealed|marked|its|topped)\b", tarif, maxsplit=1)[0]        # "with a red cap" gövdenin rengi değildir
    renk = re.search(rf"\b(?:{_TON}\s+)?(?:{_RENK}|clear|transparent)(?:(?:\s+and\s+|-and-)(?:{_RENK}))?\b", govde, re.I)
    return f"{renk[0].lower()} {ne}" if renk else ne


def _kirilma(c: str, once: str, ad: str) -> re.Match | None:
    """Cümlede eşyanın kırıldığını söyleyen yer; olmamış, belirsiz ya da başka şeyin kırıldığı cümlede None."""
    n = _obek(ad)
    m = (re.search(rf"\b{_KIRAR}\s+{n}{_BIRAK}", c, re.I)
         or re.search(rf"\b{n}(?:,?\s+(?:\w+ly|then|finally|now))?\s+{_KIRILIR}\b{_NESNESIZ}", c, re.I)
         or re.search(rf"\b{n}\s+{_DUSER}\b[^.;]{{0,60}}?(?:,\s*|\s+and\s+){_KIRILIRKEN}\b{_NESNESIZ}", c, re.I))
    if not m and (it := re.search(rf"\b{_KIRAR}\s+it\b{_BIRAK}", c, re.I)):
        arada = c[:it.start()]
        yer = [x.end() for x in re.finditer(rf"\b{n}", arada, re.I)]
        kalan = arada[yer[-1]:] if yer else arada if re.search(rf"\b{n}[^.]*\.\s*$", once, re.I) else None
        # "He throws the bottle at the mirror, shattering it": kırılan hangisi, belli değil
        if kalan is not None and not re.search(rf"\b(?:{_CAM}|{_SERAMIK}|{_MALZEME}|windows?|windowpane|ice|lock)\b", kalan, re.I):
            m = it
    if m and re.match(r"snap", m[0], re.I) and re.match(r"\s+open\b", c[m.end():], re.I):        # kutunun kapağı
        return None
    return m if m and not _OLMADI.search(re.split(r";", c[:m.end()])[-1]) else None


# "Shattered amber glass erupts, scattering across the ember bed as ...": parçalar ilk karede yerde, klipte bir daha havaya fırlamasınlar
_FIRLAR = re.compile(rf"(?:(?:the|its|a|an|shattered|broken|jagged|sharp|tiny|small|glittering|glinting|flying|razor-sharp|{_TON[3:-1]}|{_RENK})\s+){{0,5}}"
                     rf"(?:(?:{_MALZEME})(?:\s+(?:shards?|fragments?|splinters?|pieces))?|shards?|fragments?|splinters?|pieces|shower\s+of\s+[\w\s-]+?)\s+"
                     r"(?:\w+ly\s+)?(?:erupts?|explodes?|bursts?|fly|flies|sprays?|scatters?|showers?|rains?|sprinkles?|leaps?)\b", re.I)


def _cumle(metin: str) -> str:
    """Yan cümleden kalan söz, kendi başına cümle: "As she trips," -> "She trips."; özne ve fiil kalmadıysa ""."""
    x = re.sub(r"(?:[\s,;]+(?:and|as|while|then|when|until|with|sending|before))*[\s,;.!?]*$", "", metin.strip(), flags=re.I)
    x = re.sub(r"^(?:and|as|while|when|then)\s+", "", x, flags=re.I)
    return f"{x[:1].upper()}{x[1:]}." if len(x.split()) >= 3 and re.match(r"(?:he|she|it|they|the|his|her)\b", x, re.I) else ""


def _onu(ozel: str, kahraman: str) -> str:
    z = re.search(r"\b(he|she|they)\b", ozel, re.I)
    return {"he": "him", "she": "her", "they": "them"}[z[1].lower()] if z else f"the {_ad(kahraman) or 'character'}"


def _parcali(c: str, ad: str, ne: str) -> str:
    """Kırıldıktan sonraki cümle: eşyanın adı yerine parçası. "Shards of the vase" -> "shards of broken blue ceramic"."""
    c = re.sub(rf"\b(shards?|pieces?|fragments?|remains|splinters?|bits)\s+of\s+{_obek(ad)}", rf"\1 of broken {ne}", c, flags=re.I)
    c = re.sub(rf"\b(?:the|his|her|its|their|an?)\s+(?:[\w-]+\s+){{0,3}}?{re.escape(ad)}['’]s\s+(?=(?:shards?|pieces?|fragments?|remains)\b)", f"the broken {ne} ", c, flags=re.I)

    def yaz(m: re.Match) -> str:
        bas = "The" if m[0][0].isupper() else "a" if re.match(r"an?\s", m[0], re.I) else "the"
        cok = re.search(r"\b(?:beside|at|over|on|onto|around|near|toward|towards|among|before|to)\s+$", c[:m.start()], re.I)       # "kneels beside the broken vase"
        return f"{'the' if cok and bas == 'a' else bas} jagged broken piece{'s' if cok else ''} of {ne}"

    return re.sub(rf"\b{_obek(ad)}", yaz, c, flags=re.I)


def _sonrasi(ozel: str, ad: str, ne: str, kahraman: str) -> str:
    """Eşyanın kırıldığı sahne: kırılma anı yerine hemen sonrası, parçalar kahramanın önünde. Eşyayı sağlam anlatan öteki cümleler düşer."""
    cikti: list[str] = []
    cumleler, kirildi, parcalar = _cumleler(ozel), False, ""
    for i, c in enumerate(cumleler):
        m = None if kirildi else _kirilma(c, " ".join(cumleler[:i]), ad)
        if m:
            kirildi = True
            once, sonra = c[:m.start()], c[m.end():]
            elde = re.match(r"(?:shatter|smash|crush|break|snap)", m[0], re.I)
            yer = _YER.search(m[0] + sonra) or _YER.search(c)
            bag = re.search(r"(?:,\s*)?\b(?:and|as|while)\s+((?:he|she|they|the|his|her)\s+(?!own\b).*)$", sonra, re.I)
            onu = _onu(ozel, kahraman)
            if not re.search(rf"\b{re.escape(ad)}\b", once, re.I) and re.search(r"(?:,|\band|\bas|\bwhile|\buntil)\s*$", once.rstrip() if elde else once, re.I) and _cumle(once):
                cikti.append(_cumle(once))
            yeri = f" {re.sub(r'^onto', 'on', yer[0].strip(), flags=re.I)}" if yer else ""
            onun = {"him": "his", "her": "her", "them": "their"}.get(onu, "the")
            yakini = "" if re.search(r"\bfeet$", yeri) else f" under {onun} empty hands" if elde and not _YERDE.search(yeri) else f" in front of {onu}"
            parcalar = f"Jagged shards of broken {ne} lie scattered{yeri}{yakini}."
            cikti.append(parcalar)
            if bag and not re.search(rf"\b{re.escape(ad)}\b", bag[1], re.I) and _cumle(bag[1]):
                cikti.append(_cumle(bag[1]))
        elif re.search(rf"\b{re.escape(ad)}\b", c, re.I) and not KAMERA.search(_KAMERAYA.sub(" ", c)):
            if kirildi and (yeni := _parcali(c, ad, ne)) != c and re.search(r"\b(?:shards?|pieces?|fragments?|remains)\b", c, re.I):
                cikti.append(yeni)
        elif not kirildi or not _FIRLAR.match(c):
            cikti.append(_parcali(c, ad, ne))
        elif (yan := re.search(r"\b(?:as|while)\s+((?:he|she|they|the|his|her)\s.+)$", c, re.I)) and not re.match(r"the\s+(?:glass|shards|pieces|fragments)\b", yan[1], re.I):
            cikti.append(_cumle(yan[1]))
    # Kişinin işi kırmaktı, o cümle gidince kadın parçaları bırakıp yürüyüp gidiyordu
    if not any(re.match(rf"(?:he|she|they|his|her|their|the\s+(?:[\w-]+\s+){{0,3}}?{re.escape(_ad(kahraman) or '-')})\b", x, re.I) for x in olaylar(" ".join(cikti))):
        kim = {"him": "He stands", "her": "She stands", "them": "They stand"}.get(_onu(ozel, kahraman)) or f"The {_ad(kahraman) or 'character'} stands"
        cikti.insert(cikti.index(parcalar) + 1, f"{kim} still, looking down at the shards.")
    return " ".join(cikti)


def _hazirlik(ozel: str, ad: str) -> bool:
    """Eşya aynı sahnede kırılmadan önce başka bir işte mi: "She runs through the market clutching the vase". Kaldırıp vurması hazırlıktır, iş sayılmaz."""
    cumleler = _cumleler(ozel)
    for i, c in enumerate(cumleler):
        if m := _kirilma(c, " ".join(cumleler[:i]), ad):
            once = " ".join([*cumleler[:i], re.sub(rf"\b{_obek(ad)}\s*$", "", c[:m.start()] + (c[m.start():m.end()] if not re.match(_KIRAR, m[0], re.I) else ""))])
            once = re.sub(rf"\b(?:lift|rais|swing|grab|grip|hoist|hold|tak|pick|throw|hurl|toss|fling|heav|drop|slam)\w*\s+(?:up\s+)?{_obek(ad)}", "", once, flags=re.I)
            return bool(re.search(rf"\b(?:he|she|they|the)\b[^.]*\b(?:run|walk|climb|danc|rid|carr|cross|sprint|hurr|rush|pour|drink|fill|wash|polish|paint|shap|clutch|cradl)\w*[^.]*\b{re.escape(ad)}\b", once, re.I))
    return False


_KAGIT = (r"letter|love letter|note|page|envelope|telegram|contract|map|ticket|newspaper|poster|drawing|sketch|certificate|invitation|card|postcard|document|paper|parchment|"
          r"photo|photograph|photo\w* print|banknote|will|deed|recipe|list|blueprint")
_KAGIT_DEGIL = re.compile(r"\b(?:torn|tattered|ripped|shredded|half of|framed|laminated|leather|metal|wooden|plastic|glass|stone|digital|electronic|book|notebook)\b", re.I)
_YIRTAR = r"(?:tears|tearing|rips|ripping|shreds|shredding)"
_PARCAYA = r"(?:in\s+(?:half|two|pieces)|into\s+(?:[\w-]+\s+){0,2}?(?:pieces|halves|shreds|strips|bits|scraps|confetti)|to\s+(?:pieces|shreds|bits)|apart|up)\b"
_YIRTIKLAR = r"(?:halves|half|pieces?|scraps?|shreds|bits|strips|fragments?|remains|remnants)"


def kagit(tarif: str) -> str:
    """Yırtıldığında parçalarının neye benzediği: "yellowed paper". Kâğıt olmayan ya da zaten yırtık anlatılan eşyada ""."""
    ad = _adi(tarif)
    if not ad or not re.fullmatch(_KAGIT, ad, re.I) or _KAGIT_DEGIL.search(tarif):
        return ""
    govde = re.split(r"\b(?:with|bearing|holding|containing|sealed|marked|its|showing|in|tied|covered)\b", tarif, maxsplit=1)[0]
    renk = re.search(rf"\b(?:{_TON}\s+)?(?:{_RENK}|yellowed|cream|ivory|aged|sepia)\b", govde, re.I)
    if ad.startswith("photo"):          # "photo paper" yere bir yığın bütün fotoğraf çizdirdi
        return ("a black and white" if re.search(r"\bblack[- ]and[- ]white\b", tarif, re.I) else "an old") + " photograph"
    return (f"{renk[0].lower()} " if renk else "") + ("parchment" if ad == "parchment" else "map paper" if ad == "map" else "paper")


def _yirtilma(c: str, once: str, ad: str) -> bool:
    """Cümle eşyanın yırtılıp parçalandığını söylüyor mu? "Tears open the letter", "tears the letter from his hand", "tears a page from the book" yırtılma değildir."""
    n = _obek(ad)
    m = (re.search(rf"\b{_YIRTAR}\s+(?:up\s+|apart\s+)?{n}(?=\s+{_PARCAYA}|\s*(?:[,.;]|$)|\s+with\s+(?:both|his|her|trembling|shaking)\b)", c, re.I)
         or re.search(rf"\b{n}(?:\s+\w+ly)?\s+(?:tears|rips)\s+{_PARCAYA}", c, re.I))
    if not m and (it := re.search(rf"\b{_YIRTAR}\s+it\s+(?:\w+ly\s+)?{_PARCAYA}", c, re.I)):
        m = it if re.search(rf"\b{n}", c[:it.start()], re.I) or re.search(rf"\b{n}[^.]*\.\s*$", once, re.I) else None
    return bool(m) and not _OLMADI.search(re.split(r";", c[:m.end()])[-1])


def _yirtik(c: str, ad: str, ne: str) -> str:
    """Yırtıldıktan sonraki cümle: "the torn letter" -> "the torn pieces of yellowed paper"; "the letter falls" -> "the torn piece of yellowed paper falls"."""
    c = re.sub(rf"\b(?P<kac>two\s+)?(?:torn\s+|ripped\s+)?(?P<ne>{_YIRTIKLAR})\s+of\s+{_obek(ad)}", lambda m: f"{m['kac'] or ''}torn {m['ne']} of {ne}", c, flags=re.I)

    def yaz(m: re.Match) -> str:
        if re.search(rf"\btorn {_YIRTIKLAR} of $", c[:m.start()], re.I):       # "torn pieces of an old photograph" zaten yazılmış
            return m[0]
        tek = re.match(r"\s+(?:\w+ly\s+)?(?!(?:as|across|towards|its|his|this|pieces|always|besides)\b)\w+s\b", c[m.end():], re.I)
        return f"{'The' if m[0][0].isupper() else 'the'} torn piece{'' if tek else 's'} of {ne}"
    return re.sub(rf"\b{_obek(ad)}", yaz, c, flags=re.I)


def _yirtik_film(sahneler: list[str], sade: list[str], ozel: list[str], ad: str, ne: str, aralar: list[tuple[int, str]]) -> tuple[list[str], list[tuple[int, str]]]:
    """Yırtıldığı sahne aynen kalır (yırtılma anı doğru çiziliyor), sonrakiler parçalarını anlatır; birleştirildiği sahneden sonrası eskisi gibidir."""
    yirtik: set[int] = set()
    for i, o in enumerate(ozel):
        if yirtik or any(_yirtilma(c, " ".join(_cumleler(o)[:j]), ad) for j, c in enumerate(_cumleler(o))):
            if yirtik and re.search(_ONARILDI % re.escape(ad) + rf"|\b(?:tap(?:es|ing)|stitch(?:es|ing)|piec(?:es|ing)\s+(?:it|them|the|his|her))\b[^.]*\b(?:{_YIRTIKLAR}|{re.escape(ad)}|together)\b", o, re.I):
                break
            yirtik.add(i)
    ilk = min(yirtik, default=None)
    if ilk is None or len(yirtik) < 2:
        return sahneler, aralar
    yeni = [x.replace(o, _yirtik(o, ad, ne)) if i in yirtik and i != ilk and o and o in x else s for i, (s, x, o) in enumerate(zip(sahneler, sade, ozel))]
    return yeni, [(no, _yirtik(nesne_ayir([p])[0][0], ad, ne)) if no in yirtik and no != ilk else (no, p) for no, p in aralar]


_DIZILI = re.compile(r"\b((?:(?:white|black|pink|cream|ivory|golden|red|blue|green|amber|small|large|round|tiny|glass|wooden|jade|coral)\s+){0,2})(pearl|bead|shell|coral|turquoise|amber|jade)s?\b", re.I)
_IPI_KOPAR = re.compile(r"\b(?:string|thread|cord|strand|necklace|bracelet|rosary|it)\s+(?:suddenly\s+)?(?:snaps|breaks|bursts|tears)\b", re.I)


def inci_hafizasi(prompt: str, aralar: list[tuple[int, str]]) -> tuple[str, list[tuple[int, str]]]:
    """"The string snaps, and white pearls bounce over the wet stones. ||| He pours a handful of pearls into her palm" (gece pazarındaki inci kolye, 207. tur): kopan kolye bütün bir kolye diye anlatılıyordu."""
    sahneler = [s.strip() for s in prompt.split("|||") if s.strip()]
    sade, tarifler = nesne_ayir(sahneler)
    tarif = next(filter(None, tarifler), "")
    if not re.fullmatch(r"necklace|bracelet|rosary|beads", _adi(tarif) if tarif else "") or not (m := max(_DIZILI.finditer(tarif), key=lambda x: len(x[0]), default=None)) or any(t and t != tarif for t in tarifler):
        return prompt, aralar
    tane = f"{m[1]}{m[2]}".lower() + ("" if re.fullmatch(r"coral|turquoise|amber|jade", m[2], re.I) else "s") + (" beads" if re.fullmatch(r"coral|turquoise|amber|jade", m[2], re.I) else "")
    kopuk, yeni, hal = f"{tarif.split(',')[0]}, a handful of loose {tane} from a broken string.", tarif, []
    for o in yerlere_ayir(sade)[2]:
        if re.search(r"\b(?:restrings?|re-strings?|strings|threads)\s+(?:the|them|each|every|one)\b", o, re.I):
            yeni = tarif
        elif any(_IPI_KOPAR.search(c) and not _OLMADI.search(c) for c in _cumleler(o)) and re.search(rf"\b(?:{m[2]}|bead)s\b[^.]*\b(?:bounc|scatter|roll|spill|fl[iy]|rain|skitter|tumbl|pour|clatter|drop|fall)\w*\b", o, re.I):
            yeni = kopuk
        hal.append(yeni)
    return " ||| ".join(s.replace(f" {tarif}", f" {h}") for s, h in zip(sahneler, hal)) if kopuk in hal else prompt, [(no, p.replace(f" {tarif}", f" {hal[no]}") if no < len(hal) else p) for no, p in aralar]


def kirik_hafizasi(prompt: str, aralar: list[tuple[int, str]] | None = None) -> tuple[str, list[tuple[int, str]]]:
    """(senaryo metni, ara planlar): ana eşyanın kırıldığı sahne ve sonrakiler onu kırık anlatır, onarıldığı sahneden sonrası eskisi gibidir. İkinci çağrıda bir şey değişmez."""
    prompt, aralar = inci_hafizasi(prompt, list(aralar or []))
    sahneler = [s.strip() for s in prompt.split("|||") if s.strip()]
    if len(sahneler) < 2:
        return prompt, aralar
    sade, tarifler = nesne_ayir(sahneler)
    tarif = next(filter(None, tarifler), "")
    ne, ad = malzeme(tarif), _adi(tarif)
    if not (ne or kagit(tarif)) or any(t and t != tarif for t in tarifler):
        return prompt, aralar
    kahraman, _, ozel, _, _ = yerlere_ayir(sade)
    if not ne:
        yeni, aralar = _yirtik_film(sahneler, sade, ozel, ad, kagit(tarif), aralar)
        return (prompt if yeni == sahneler else " ||| ".join(yeni)), aralar
    kirik: dict[int, str] = {}          # sahne no -> eşyayı kırık anlatan olay metni
    durum = False
    for i, o in enumerate(ozel):
        cumleler = _cumleler(o)
        if durum:
            if re.search(_ONARILDI % re.escape(ad), o, re.I):
                break
            kirik[i] = _parcali(o, ad, ne)
            continue
        if any(_kirilma(c, " ".join(cumleler[:j]), ad) for j, c in enumerate(cumleler)):
            durum = True
            if i == len(ozel) - 1 or not _hazirlik(o, ad):
                kirik[i] = _sonrasi(o, ad, ne, kahraman)
        elif i and any(_anilir(x, ad) for x in ozel[:i]) and re.search(rf"\b(?:broken|shattered|smashed)\s+(?:[\w-]+\s+){{0,3}}?{re.escape(ad)}\b|\b(?:shards|fragments|broken pieces)\s+of\s+{_obek(ad)}", o, re.I):
            durum = True
            kirik[i] = _parcali(o, ad, ne)
    if not kirik:
        return prompt, aralar
    # Sağlam tarif ("Key object: ...") sade'de yoktur: kırık sahneye eşyanın sağlam görseli referans verilmez, denetçi de onu sormaz
    yeni = [x.replace(o, kirik[i]) if i in kirik and o and o in x else s for i, (s, x, o) in enumerate(zip(sahneler, sade, ozel))]
    return " ||| ".join(yeni), [(no, _ara(p, ad, ne)) if no in kirik else (no, p) for no, p in aralar]


_GOZDEN_UZAK = re.compile(r"\b(?:pockets?|pocketing|(?:into|in|inside|under|behind)\s+(?:the|an?|his|her|their)\s+(?:[\w-]+\s+){0,2}(?:jacket|coat|bag|satchel|purse|drawer|box|envelope|pocket|back))\b", re.I)
YIRTIK = "Is the paper in this image torn into pieces?"


def kirik_sorulari(ozel: list[str], tarifler: list[str], ortak: str = "") -> list[list[tuple[str, str | int, bool]]]:
    """Sahne başına denetçi sorusu: kırık anlatılan eşya karede sağlam mı duruyor? "Can you see a bottle in this image?" sağlam şişeli beş çizime en az 0,97 "evet",
    yalnız parçaları görünen ikisine en çok 0,11 aldı; "a whole, unbroken bottle" ikisini ayırmadı. Aynı eşyanın başkası metinde geçiyorsa sorulmaz.
    Yırtılan kâğıtta "Is the paper ... torn into pieces?" bütün mektuba en çok 0,03, bütün kalan haritaya 0,20, yırtıklara 0,38-0,93 "evet" dedi."""
    tarif = next(filter(None, tarifler), "")
    ne, ad = malzeme(tarif), _adi(tarif)
    return [[("nesne", NESNE.format(f"{'an' if ad[0] in 'aeiou' else 'a'} {ad}"), False)]
            if ne and not t and re.search(rf"\bbroken (?:pieces? of )?{ne}\b", o) and not _gecer(tarif, f"{ortak} {o}")
            else [("yirtik", YIRTIK, True)] if not t and kagit(tarif) and re.search(r"\btorn pieces of\b", o) and not _GOZDEN_UZAK.search(o) else [] for o, t in zip(ozel, tarifler)]


def _anilir(ozel: str, ad: str) -> bool:
    return bool(re.search(rf"\b(?<!broken )(?<!shattered ){re.escape(ad)}\b", ozel, re.I))


def _ara(p: str, ad: str, ne: str) -> str:
    """Kırıldığı sahnenin ara planı: "Macro insert shot of the sulfur bottle ..." -> "... of the jagged shards of broken deep amber glass"."""
    p = re.sub(rf"(Macro insert shot of )the\s+(?:[\w-]+\s+){{0,3}}?{re.escape(ad)}\b(?!['’]s)(?:\s+(?:shatter|break|smash|burst|crack|explod)ing\b(?:\s+apart)?)?", rf"\1the jagged shards of broken {ne}", nesne_ayir([p])[0][0], flags=re.I)
    p = re.sub(r",?\s+as\s+it\s+(?:shatters|breaks|smashes|bursts|explodes)\b(?:\s+apart)?", "", p, flags=re.I)
    return " ".join(_parcali(c, ad, ne) for c in _cumleler(p))
