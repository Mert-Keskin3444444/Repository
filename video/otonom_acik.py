"""Açılan ana eşya sonraki sahnelerde açık kalır.

31 Aralık 2026, işlemcide aynı tohumla: "the letter, a folded yellowed paper letter with a red wax seal" yazan filmde adam mektubu açtı, "He reads the letter by the
window" sahnesinde elinde yine katlı ve mühürlü mektup vardı. Eşyanın kendi görseli tariften bir kez çiziliyor, her sahneye o veriliyordu: tarif açılan sahneden sonra
açık hâlini anlatır, o sahnelere eşyanın açık çizilmiş görseli gider. Kapanan eşya eski tarifine mühürsüz döner. Yalnız tanınan eşya ve fiil; belirsiz cümlede
hiçbir şey değişmez.
"""
from __future__ import annotations

import re

from otonom_kareler import KAMERA, _adi, _cumleler, nesne_ayir, yerlere_ayir
from otonom_kirik import _OLMADI, _obek
from otonom_yarim import yarim_hafizasi

_YAZILI = r"letter|note|telegram|invitation|document|contract|message"           # açılınca yazılı bir yaprak olur
_KAGIT = rf"{_YAZILI}|map|scroll|parchment|newspaper|chart|blueprint"
_KAPAKLI = r"box|chest|case|trunk|suitcase|tin|casket|coffer|crate|briefcase|toolbox|lunchbox|jewel(?:le)?ry box|music box|hatbox"
_KITAP = r"book|notebook|diary|journal|album|sketchbook|bible"
_KAPALI = r"(?:closed|shut|sealed|folded|furled|rolled(?:[- ]up)?|unopened|locked|unread|latched)"
_ACIK = re.compile(r"\b(?:open|opened|unfolded|unrolled|unfurled|half-open)\b", re.I)
_ACAR = r"(?:opens|opening|unfolds|unfolding|unrolls|unrolling|unseals|unsealing|unfurls|unfurling)"
_KAPAR = r"(?:closes|closing|shuts|shutting|folds|folding|reseals|seals|sealing|furls|furling|rolls\s+up|rolling\s+up|locks|locking)"
_OKUR = r"(?:reads?|reading|re-?reads|stud(?:ies|ying))"
_YAZAR = r"(?:writes?|writing|scribbles|scribbling|pens|signs|signing)"
_MUHUR = re.compile(r",?\s*\b(?:with|and|bearing)\s+(?:an?\s+|its\s+)?(?:[\w-]+\s+){0,3}seal\b(?:\s+(?:on|across|over)\s+(?:its|the)\s+\w+)?", re.I)
_KAGIT_SIFATI = re.compile(r"\b(?:yellowed|yellow|white|cream|ivory|brown|gr[ae]y|blue|pink|red|green|black|old|aged|ancient|faded|worn|weathered|crumpled|creased|wrinkled|stained|thin|thick|rough|lined|[a-z]+-stained)\b(?!-)", re.I)


_TOKA = re.compile(r",?\s*\b(?:with|and|held\s+shut\s+by|tied\s+with)\s+(?:an?\s+|its\s+)?(?:[\w-]+\s+){0,3}(?:clasp|lock|strap|buckle|padlock|ribbon|cord|band)s?\b", re.I)

_BAGI = re.compile(r",?\s*\b(?:(?:and|,)\s+)?(?:(?:tightly|still)\s+)?(?:wrapped|bound|tied|held|fastened|chained)\s+(?:shut\s+|closed\s+|up\s+)?(?:in|with|by)\s+(?:an?\s+)?(?:[a-z]+\s+){0,2}?(?:chains?|strings?|ropes?|cords?|ribbons?|twine|wire|belts?|straps?)\b", re.I)


def _belgisiz(ad: str) -> str:
    return f"{'an' if ad[:1].lower() in 'aeiou' else 'a'} {ad}"


def _halleri(tarif: str) -> tuple[str, str]:
    """(açık hâli, açıldıktan sonra kapanmış hâli); açılmayan ya da zaten açık anlatılan eşyada ("", "")."""
    ad = _adi(tarif).lower()
    m = re.match(r"([^,]+,\s*)(?:an?|one)\s+(.+?)[.\s]*$", tarif.strip(), re.I | re.S)
    if not m or _ACIK.search(tarif):
        return "", ""
    tur = next((t for t, x in (("yazili", _YAZILI), ("kagit", _KAGIT), ("kapakli", _KAPAKLI), ("kitap", _KITAP), ("oteki", "umbrella|parasol|fan")) if re.fullmatch(rf"(?:{x})", ad)), "")
    if not tur:
        return "", ""
    if tur == "yazili":     # "An open, unfolded yellowed paper letter with a broken red wax seal" yine mühürlü bir zarf çizdirdi
        yaprak = " ".join(["sheet of", *_KAGIT_SIFATI.findall(re.split(r"\bwith\b", _MUHUR.sub("", m[2]))[0].lower()), "paper"])
        return f"{m[1]}an unfolded {yaprak} covered in handwriting.", f"{m[1]}a {yaprak} folded in half, blank on the outside."
    govde = re.sub(rf"\b(?:(?:tightly|neatly|carefully|still|firmly)\s+)?{_KAPALI}\b,?\s*(?:and\s+(?={_KAPALI}))?", "", _MUHUR.sub("", m[2], count=1), flags=re.I).strip(" ,")
    kapanan = _MUHUR.sub("", tarif, count=1)
    if ad == "newspaper":       # "an open, unfolded gray newspaper" ortadan katlı çizildi
        return f"{m[1]}{_belgisiz(govde)} spread wide open, two large pages side by side.", kapanan
    if tur == "kitap":          # "an open thick leather book with a gold clasp" tokasından tutulu, kapalı bir kitap çizdirdi
        sayfa = "handwriting" if ad in ("diary", "journal", "notebook") else "old photographs" if ad == "album" else "pencil drawings" if ad == "sketchbook" else "small print"
        return f"{m[1]}an open {_TOKA.sub('', govde)}, its two facing pages covered in {sayfa}.", kapanan
    if tur == "kapakli":        # "an open rusted iron box wrapped in chain": zincir de ip de açılırken çözülür
        govde = _BAGI.sub("", govde).strip(" ,")
    return f"{m[1]}an open{', unfolded' * (tur == 'kagit')} {govde}{', its lid raised' * (tur == 'kapakli')}{', spread wide' * (ad == 'fan')}.", kapanan


# "Is the box in this image open?" kapalı kutuya 0,01, açığa en az 0,92; şemsiyede 0,00 ve 0,93. Mektupta "open" ayırmaz (0,29-0,85), mühürlü zarf ayırır: 0,68-0,97 ve en çok 0,11
MUHURLU, ACIK_MI = "Can you see a sealed envelope in this image?", "Is the {} in this image open?"
_SORULUR = re.compile(rf"(?:{_KAPAKLI}|umbrella|parasol)", re.I)


def acik_sorulari(nesneler: list[str], ozel: list[str]) -> list[list[tuple[str, str | int, bool]]]:
    """Sahne başına denetçi sorusu: açık anlatılan eşya karede açık mı? nesneler: karede görünen ana eşyanın tarifi ya da "". Zarfı da anlatan sahnede zarf sorulmaz."""
    return [[("acik", MUHURLU, False)] if re.search(r"^[^,]+, an unfolded sheet of [^,]*paper covered in handwriting\.$", t) and not re.search(r"\benvelopes?\b", o, re.I)
            else [("acik", ACIK_MI.format(_adi(t).lower().split()[-1]), True)] if re.search(r"^[^,]+, an open\b", t) and _SORULUR.fullmatch(_adi(t)) else [] for t, o in zip(nesneler, ozel)]


# "She breaks the lock with one blow, and the dog pushes its nose inside. Inside lie dozens of old letters" (limandaki sandık, 203. tur): içi görünen sandık "with a heavy lock" diye, kapalı anlatılıyordu
_KILIDI = re.compile(r"\b(?:lifts|raises|opens|pries\s+(?:off|up|open)|throws\s+(?:back|open)|flips\s+(?:up|open)|pushes\s+(?:up|open)|eases\s+(?:up|open))\s+the\s+lid\b|\bthe\s+lid\s+(?:springs|floats|swings|flies|creaks|lifts|pops|falls)\s+"
                     r"(?:open|up|back)\b|\b(?:breaks|snaps|smashes|forces|picks|cuts|shatters|unlocks)\s+(?:open\s+)?the\s+(?:[a-z]+\s+){0,2}?(?:lock|padlock|latch)\b(?!\s+(?:of|on)\s+the\s+(?:door|gate|cage|shop|cell))", re.I)
_ICINDE = re.compile(rf"\bInside(?:\s+(?:it|the\s+(?:[a-z]+\s+)?(?:{_KAPAKLI})))?,?\s+(?:lies?|is|are|sits?|rests?|sleeps?|glows?|waits?)\b")
_ICI = re.compile(rf"{_ICINDE.pattern}|\b(?:takes|lifts|pulls|draws|scoops)\s+out\b|\b(?:floats?|jumps?|spills?|rises?|fl(?:y|ies)|bursts?|tumbles?|pours?|leaps?)\s+out\b"
                  rf"(?!\s+of\s+(?!(?:it|the\s+(?:[a-z]+\s+)?(?:{_KAPAKLI}))\b))|\b(?:light|glow)\s+(?:shines?|spills?|pours?|falls|washes)\s+(?:out|on|onto|over|across|up)\b|\b(?:nose|head|snout|beak|muzzle|face|hand|hands|arm)\s+inside\b|\bnothing\s+in\s+it\b", re.I)


def _yapilan(c: str, once: str, ad: str, fiil: str) -> bool:
    """Cümlede eşyaya bu iş yapılıyor mu: "opens the letter", "unfolds it" (önceki sözde eşya), "the box opens", "opens the lid of the box", "snaps the box shut"."""
    n = _obek(ad)
    m = (re.search(rf"\b{fiil}\s+(?:up\s+|out\s+)?(?:the\s+(?:lid|cover|clasp|latch|seal)\s+(?:of|on)\s+)?{n}(?!\s+(?:door|shop|room))", c, re.I)
         or re.search(rf"\b{n}(?:['’]s\s+lid)?\s+(?:\w+ly\s+)?{fiil}\b", c, re.I))
    if not m and (it := re.search(rf"\b{fiil}\s+it\b", c, re.I)):
        arada = c[:it.start()]
        yer = [x.end() for x in re.finditer(rf"\b{n}", arada, re.I)]
        kalan = arada[yer[-1]:] if yer else arada if not once or re.search(rf"\b{n}[^.]*\.\s*$", once, re.I) else None      # sahnenin ilk sözündeki "it" ana eşyadır
        if kalan is not None and not re.search(r"\b(?:the|an?)\s+(?:[\w-]+\s+){0,2}?(?:doors?|window|gate|box|letter|book|drawer|envelope|bag|curtains?|umbrella|jacket|coat|shirt|hands?|arms?|eyes?|map|paper|cloth)\b", kalan, re.I):
            m = it
    return bool(m) and not _OLMADI.search(re.split(r";", c[:m.end()])[-1])


def _acildi(c: str, once: str, ad: str) -> bool:
    n = _obek(ad)
    return (_yapilan(c, once, ad, _ACAR)
            or bool(re.search(rf"\b(?:breaks|breaking|cracks|cracking)\s+(?:the|its)\s+(?:[\w-]+\s+){{0,2}}seal\b(?:\s+(?:of|on)\s+{n})?", c, re.I) and re.search(rf"\b{re.escape(ad)}\b", f"{once} {c}", re.I))
            or bool(re.search(rf"\b(?:tears|flips|pops|snaps|pries|swings|cracks|flicks|spreads|lifts|clicks|pushes|throws|flings|forces|shakes|pulls|eases)\s+(?:open\s+{n}|{n}\s+open)\b", c, re.I)) and not _OLMADI.search(c)
            or bool(re.fullmatch(_KAPAKLI, ad, re.I) and (_KILIDI.search(c) or _ICINDE.search(c))) and not _OLMADI.search(c))


def _kapandi(c: str, once: str, ad: str) -> bool:
    return _yapilan(c, once, ad, _KAPAR) or bool(re.search(rf"\b(?:snaps|slams|claps|flips|clicks|pushes)\s+(?:shut\s+{_obek(ad)}|{_obek(ad)}\s+(?:shut|closed))\b", c, re.I))


_KAPLARI = r"jar|bottle|flask|thermos|teapot|kettle|pot|jug|pitcher|canister|vial|urn|barrel|cauldron|basket|bucket|pail|sack|bag|bowl|cup|mug"
_KAPAGI = re.compile(r",?\s+(?:and\s+)?sealed\s+(?:shut\s+)?with\s+(?:(?:red|black|green|old|thick|cracked)\s+)?wax\b|,?\s+(?:with|and|under|sealed\s+with|closed\s+with)\s+(?:an?|its|the)\s+(?:[\w-]+\s+){0,3}?(?:(?:lid|cork|stopper|cap)\b(?!\s+(?:missing|off|gone))|(?:cloth|paper|leather|cover|skin|fabric)\s+(?:tied|bound|stretched|fastened)\s+(?:tight(?:ly)?\s+)?"
                     r"(?:over|across|around|on)\s+(?:its|the)\s+(?:mouth|top|opening|neck|rim))", re.I)
_ICINDEKI = re.compile(rf"\b({_KAPLARI})\s+(?:full\s+of|filled\s+with|of)\s+(?:[\w-]+\s+){{0,3}}?[\w-]+(?=\s*(?:[,.]|$)|\s+(?:with|on|in|and|under|tied|sealed|closed)\b)", re.I)
_DOLU = re.compile(r",?\s+(?:and\s+)?(?:(?:half|nearly|almost)[- ])?(?:full\s+of|filled\s+with)\s+[^,.]+", re.I)
_BOSALTIR = r"(?:tilts|tilting|tips|tipping|pours|pouring|scrapes|scraping|stirs|stirring|drinks|drinking|sips|sipping|scoops|scooping|ladles|ladling|opens|opening|uncorks|uncaps|unscrews)"


def _kap_halleri(tarif: str) -> dict[tuple[bool, bool], str]:
    """{(kapağı açık, boşalmış): kabın tarifi}: "a small glass jar of dark honey with a cloth lid" -> "an open small glass jar of dark honey", "an empty small glass jar"."""
    m = re.match(r"([^,]+,\s*)(?:an?|one)\s+(.+?)[.\s]*$", tarif.strip(), re.I | re.S)
    if not m or not re.search(rf"\b(?:{_KAPLARI})$", _adi(tarif), re.I) or re.search(r"\b(?:open|empty)\b", tarif, re.I) or _halleri(tarif)[0]:
        return {}
    kapaksiz, bos = _KAPAGI.sub("", m[2], count=1), _DOLU.sub("", _ICINDEKI.sub(r"\1", m[2], count=1), count=1)
    hal = {(False, False): tarif}
    if kapaksiz != m[2]:
        hal[True, False] = f"{m[1]}an open {kapaksiz}."
    if bos != m[2]:
        hal[False, True], hal[True, True] = f"{m[1]}an empty {bos}.", f"{m[1]}an empty {_KAPAGI.sub('', bos, count=1)}."
    return hal if len(hal) > 1 else {}


def kap_hafizasi(prompt: str, aralar: list[tuple[int, str]] | None = None) -> tuple[str, list[tuple[int, str]]]:
    """(senaryo metni, ara planlar). "She tilts the jar over the cup ... holds the empty jar up to the window" (ballı çay, 2 Ocak): bez kapaklı, dolu kavanozdan bal dökülüyordu. İkinci çağrıda bir şey değişmez."""
    aralar = list(aralar or [])
    sahneler = [s.strip() for s in prompt.split("|||") if s.strip()]
    sade, tarifler = nesne_ayir(sahneler)
    adaylar = {t for t in tarifler if t}
    hal = next((h for t in adaylar if (h := _kap_halleri(t)) and adaylar <= {*h.values()}), None)
    if len(sahneler) < 2 or not hal:
        return prompt, aralar
    e, kapali, bos, yeni, secilen = re.escape(_adi(hal[False, False]).split()[-1]), True, False, [], []
    for s, o, t in zip(sahneler, yerlere_ayir(sade)[2], tarifler):
        kapanir = False
        for c in _cumleler(o):
            if KAMERA.search(c) or _OLMADI.search(c):
                continue
            if re.search(rf"\b{_BOSALTIR}\b[^.;]*\b{e}\b|\b{e}\b[^.;]*\b{_BOSALTIR}\b|\bscrapes\s+the\s+last\b|\b(?:breaks|cracks|peels\s+off|scrapes\s+off)\s+the\s+(?:wax|seal)\b|"
                         rf"\b(?:unties|removes|pulls\s+off|lifts\s+off|peels\s+off|tears\s+off)\s+the\s+(?:[\w-]+\s+)?(?:cloth|cork|lid|cover|stopper|cap)\b(?!\s+of\s+the\s+(?!(?:[\w-]+\s+)?{e}\b))", c, re.I):
                kapali = False
            if re.search(rf"\bempty\s+(?:[\w-]+\s+)?{e}\b|\b{e}\s+(?:is|stands|lies|sits)\s+(?:now\s+)?empty\b|\bempties\s+(?:the|his|her)\s+(?:[\w-]+\s+)?{e}\b", c, re.I):
                bos = True
            elif re.search(rf"\b(?:re)?fills\s+(?:the|his|her)\s+(?:[\w-]+\s+)?{e}\b", c, re.I):
                bos = False
            kapanir = kapanir or bool(re.search(rf"\b(?:closes|corks|seals|caps|covers)\s+(?:the|his|her)\s+(?:[\w-]+\s+)?{e}\b|\b(?:lid|cork|cap|stopper)\s+back\b", c, re.I))
        gorunur = kapali or bool(re.search(r"\b(?:lid|cork|stopper|cap)\b(?!\s+off\b)", o, re.I))          # "a note tucked beneath the cloth lid"
        secilen.append(hal.get((not gorunur, bos)) or hal.get((not gorunur, False)) or hal.get((False, bos)) or hal[False, False])
        yeni.append(s.replace(f" {t}", f" {secilen[-1]}") if t else s)
        kapali = kapali or kapanir
    aralar = [(no, next((p.replace(f" {t}", f" {secilen[no]}") for t in hal.values() if f" {t}" in p), p) if no < len(secilen) else p) for no, p in aralar]
    return (prompt if yeni == sahneler else " ||| ".join(yeni)), aralar


def acik_hafizasi(prompt: str, aralar: list[tuple[int, str]] | None = None) -> tuple[str, list[tuple[int, str]]]:
    """(senaryo metni, ara planlar): ana eşyanın tarifi açıldığı sahneden sonra (okunduğu sahnede hemen) açık hâli. İkinci çağrıda bir şey değişmez."""
    prompt, aralar = kap_hafizasi(*yarim_hafizasi(prompt, aralar))         # üç çağıran da (üretim, sadeleştirme, yeniden çizim) yarım eşyayı buradan alır
    sahneler = [s.strip() for s in prompt.split("|||") if s.strip()]
    sahne_tarifleri = nesne_ayir(sahneler)[1]
    adaylar = {t for t in sahne_tarifleri if t}
    tarif = next((t for t in sahne_tarifleri if t and _halleri(t)[0] and adaylar <= {t, *_halleri(t)}), "")
    if len(sahneler) < 2 or not tarif:
        return prompt, aralar
    acik, kapanan = _halleri(tarif)
    ham = list(sahneler)            # yeniden çizilen sahnenin ham metni, ötekiler çoktan işlenmişken gelir
    for hal in (acik, kapanan):
        ham = [s.replace(f" {hal}", f" {tarif}") for s in ham]
    sade, tarifler = nesne_ayir(ham)
    ad, durum, yeni, hal = _adi(tarif), tarif, [], []
    kagit = re.fullmatch(rf"(?:{_KAGIT})", ad, re.I)
    for s, o, t in zip(ham, yerlere_ayir(sade)[2], tarifler):
        cumleler = [c for c in _cumleler(o) if not KAMERA.search(c)]
        simdi = durum
        for j, c in enumerate(cumleler):
            once = " ".join(cumleler[:j])
            if _kapandi(c, once, ad):
                durum = kapanan if durum == acik else tarif
            elif _acildi(c, once, ad):
                durum = acik
            elif kagit and not _OLMADI.search(c) and (m := re.search(rf"\b(?:{_OKUR}|({_YAZAR}))\s+(?:\w+\s+)?(?:(?:from|on)\s+)?{_obek(ad)}", c, re.I)):
                if not m[1]:
                    durum = acik
                simdi = acik
        # içi görünen kutu o karede açıktır; yalnız açılan kutuyu klip açar
        if durum == acik and re.fullmatch(_KAPAKLI, ad, re.I) and any(_ICI.search(c) for c in cumleler[next((j for j, c in enumerate(cumleler) if _acildi(c, " ".join(cumleler[:j]), ad)), 0):]):
            simdi = acik
        hal.append(simdi)
        yeni.append(s.replace(f" {tarif}", f" {simdi}") if t else s)
    aralar = [(no, p.replace(f" {tarif}", f" {hal[no]}") if no < len(hal) else p) for no, p in aralar]
    return (prompt if yeni == sahneler else " ||| ".join(yeni)), aralar
