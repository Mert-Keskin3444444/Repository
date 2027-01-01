"""Bir sahnede el değiştiren ya da çıkan giysi sonraki sahnelerde de öyle kalır.

Kahramanın tarifi her sahnenin başında aynen yazılır: montunu üşüyen çocuğa saran bekçi bir sonraki sahnede yine montluydu, çocuk yine kazağıyla
kalıyordu; havaya atılan şapka da başa dönüyordu (30 Aralık 2026). Burada senaryo baştan sona okunur, giysisi çıkmış kişinin sonraki sahnelerine "The guard is
without the coat." cümlesi, giysiyi alanınkine onu giydiğini söyleyen cümle eklenir. İlkini otonom_kareler.cikardigi tanır: kare, klip ve denetçi o
sahnede kişinin tarifini giysisiz okur. Kişi giysisini geri giyerse ya da sahne onu üstünde anlatırsa ekleme durur.
"""
from __future__ import annotations

import re

from otonom_kareler import (AYRINTI, GIYDI, GIYDIGI, IKINCI, KAMERA, NESNE, UCUNCU, _BASLIK_ADI, _CIKARIR, _KAMERAYA, ONSUZ, _ad, _ad_obegi, _cumleler, _kadraj_no, _ozel_ad, _yan_adlari, _yan_ozu, cikardigi, giysi_sozu,
                            ikinci_ayir, nesne_ayir, tek_olcek, ucuncu_ayir, yerlere_ayir)

_VERIR = r"\b(?:wrap|drap|put|plac|lay|throw|slip|set|pull|tuck|tug|fasten|button|settl)\w*\s+(?:{giysi})\s+(?:[\w-]+\s+)?(?:around|over|on|onto|about|across)\s+(?P<kime>[^,.;]+)"
_UZATIR = r"\b(?:hand|giv|offer|lend|pass)\w*\s+(?:{giysi})\s+(?:over\s+)?to\s+(?P<kime>[^,.;]+)|\b(?:hand|giv|offer|lend|pass)\w*\s+(?P<kime2>(?:the\s+)?[^,.;]+?)\s+(?:{giysi})(?=[\s,.;]|$)"
# "Puts her hat on the ground and comes closer without looking at the bear", "on the rock beside the bear", "on the boy's bed": giysi yere, taşa, yatağa konur, anılan kişi onu almaz
_ARADA = (r"(?:(?!(?:and|while|as|then|but|without|before|until|when|where|near|beside|by|next|close|in|inside|at|from|behind|above|below|under|beneath|towards?|between|against|with|to|of|for)\b)[\w'’-]+\s+){0,5}?")
_ALAN_YER = r"(?:heads?|shoulders?|back|neck|body|chest|waist|hips|hair|ears?|face|eyes|forehead|hands?|fingers?|feet|legs?)"
_ALAN = (rf"^(?:(?:{_ARADA}(?:top|{_ALAN_YER})|both)\s+of\s+)?{_ARADA}", rf"\b(?:['’]s?\s+(?:[\w-]+,?\s+){{0,3}}?{_ALAN_YER}\b|(?!['’]))")


def _alan(ozel: str, ad: str, veren: str, kisiler: dict[str, str]) -> str:
    """Bu sahnede veren'in giysisini alan kişinin adı; kimse almadıysa ya da kim olduğu belli değilse boş."""
    otekiler = [x for x in kisiler if x != veren]
    giysi = rf"it|them|(?:the|his|her|its)\s+(?:own\s+)?(?:[\w-]+\s+){{0,4}}?{ad}"
    for kalip in (_VERIR, _UZATIR):
        for m in re.finditer(kalip.format(giysi=giysi), ozel, re.I):
            kime = next(x for x in m.groupdict().values() if x)
            anilan = [x for x in otekiler if re.search(x.join(_ALAN), kime, re.I)]
            if len(anilan) == 1 and not any(re.search(rf"\band\s+(?:the|his|her)\s+(?:[\w-]+\s+){{0,2}}?{x}\s*$", kime, re.I) for x in otekiler if x != anilan[0]):      # ikisine birden sarılan palto
                return anilan[0]
            if len(otekiler) == 1 and re.match(r"(?:him|her|them)\b(?!\s+(?:own\s+)?(?:knees?|lap|arms?|bed|chair|desk|table|horse|bike)\b)", kime, re.I):
                return otekiler[0]
    return ""


# "The lamb nibbles at the brim of his hat", "Snow settles on his hat": dokunulan şapka başındadır. "The dog runs with his hat in its mouth", "sniffs his hat on the ground" değildir
_DOKUNUR = (r"\b(?:nibbl|tug|peck|lick|nuzzl|nudg|paw|pat|tap|brush|bat|land|perch|settl|drip|drum|patter|whip|cling|pull(?=\w*\s+at\b))[\w]*\s+(?:(?!(?:and|as|while|with|his|her|its)\b)[\w-]+\s+){0,6}?")
_BASKA_YERDE_DURUR = re.compile(r"\b(?:mouth|beak|teeth|jaws|paws|claws|hands?|ground|floor|grass|sand|mud|table|chair|bench|hook|peg|rack|shelf|bed|lying|lies|fallen|dropped|empty|floating)\b", re.I)


def _ustunde(ozel: str, ad: str, veren: str, kisiler: dict[str, str], alan: str = "") -> bool:
    """Sahne giysiyi yine sahibinin üstünde anlatıyor mu: "He buttons his coat", "his cap low over his eyes", "the guard's coat", "The lamb nibbles at the brim of his hat"."""
    for c in _cumleler(ozel):
        giysi = rf"\b(?:(?:his|her|its)\s+(?:own\s+)?|{veren}(?:'s|’s)\s+)(?:[\w-]+\s+){{0,4}}?{ad}\b"
        if not re.search(giysi, c, re.I):
            continue
        if not alan and re.search(_DOKUNUR + r"(?:the\s+)?" + giysi.replace(r"\b", "", 1), c, re.I) and not _BASKA_YERDE_DURUR.search(c):
            return True
        ozne = next((x for x in kisiler if re.match(rf"(?:(?:the|an?)\s+)?(?:[\w-]+\s+){{0,3}}?{x}\b", c, re.I)), "")
        if ozne in ("", veren):
            return True
    return False


def _geri_verir(ozel: str, ad: str, veren: str, kisiler: dict[str, str]) -> bool:
    """Başkası çıkmış giysiyi sahibine mi uzatıyor: "The boy hands him his cap", "The boy brings the cap back to the guard"."""
    onun, giysi = rf"(?:him|her|(?:the\s+)?(?:[\w-]+\s+){{0,2}}?{veren})\b", rf"(?:(?:the|his|her)\s+(?:[\w-]+\s+){{0,4}}?{ad}|it)\b"
    uzatir = re.compile(rf"\b(?:hand|giv|return|pass|bring|offer)\w*\s+(?:{onun}\s+(?:back\s+)?{giysi}|{giysi}\s+(?:back\s+)?to\s+{onun})", re.I)
    return any(re.search(rf"\b{ad}\b", c, re.I) and uzatir.search(c) and any(re.match(rf"(?:(?:the|an?)\s+)?(?:[\w-]+\s+){{0,3}}?{x}\b", c, re.I) for x in kisiler if x != veren) for c in _cumleler(ozel))


def _takan(ozel: str, ad: str, sahibi: str, kisiler: dict[str, str]) -> str:
    """Çıkmış giysiyi bu sahnenin sonunda başında ya da üstünde taşıyan kişi: "She puts the cap on his head", "The guard puts the coat back on". Kimse giymediyse boş."""
    from otonom_denetci import _RENK
    from otonom_giyilen import giyim

    if not re.search(rf"\b(?:{ad}|{ad[-4:]})\b", ozel, re.I):
        return ""
    cumleler, ayni = _cumleler(ozel), lambda y: bool(y.ne) and (ad == y.ne or ad.endswith(y.ne))
    isler = [y for y in giyim(ozel, kisiler) if ayni(y)]
    if not isler or not isler[-1].giydi:
        return ""
    son = isler[-1]
    kim = sahibi if sahibi in son.kimler else son.kimler[0] if len(son.kimler) == 1 and son.kimler[0] in kisiler else ""
    renk, tarifte = (set(re.findall(rf"\b(?:{_RENK})\b", x.lower())) for x in (son.nasil, giysi_sozu(kisiler[sahibi], ad)))
    # "The girl puts on a blue cap": dedenin gri kasketi değildir
    if tarifte and renk - tarifte or kim != sahibi and re.search(rf"\b(?:an?|another|(?:his|her)\s+own)\s+(?:[\w-]+\s+){{0,4}}?{ad}\b", ozel, re.I):
        return ""
    # "She puts the cap on his head. The wind blows it off again."
    n = next((n for n in range(1, len(cumleler)) if sum(map(ayni, giyim(" ".join(cumleler[:n]), kisiler))) >= len(isler)), len(cumleler))
    return "" if ad in cikardigi(kisiler[sahibi], " ".join(t for k, t in kisiler.items() if k != sahibi), " ".join(cumleler[n:])) else kim


def _elinde(ozel: str, ad: str) -> bool:
    """Şapka çıkıyor ama yalnız elde duruyor ya da sallanıyor mu?"""
    m = [x for x in _CIKARIR.finditer(ozel) if ad in (y.lower() for y in x.groupdict().values() if y)]
    return bool(m) and all(x["g5"] or x["g4"] and re.match(r"wav", x[0], re.I) for x in m)


def _ekle(sahne: str, son: str, cumle: str) -> str:
    """Cümleyi sahnenin olay cümlelerinin ardına, ışık ve kamera cümlelerinin önüne koyar."""
    c, sonda = _cumleler(sahne), len(_cumleler(son))
    if cumle in c:
        return sahne
    n = len(c) - sonda
    while n > 1 and KAMERA.search(_KAMERAYA.sub(" ", c[n - 1])):
        n -= 1
    return " ".join([*c[:n], cumle, *c[n:]])


def _notsuz(sahne: str) -> str:
    """Önceki çağrının yazdığı cümleler çıkmış sahne. Yazarın kendi "The coat is wrapped around the boy's shoulders." cümlesi kalır."""
    cumleler = _cumleler(sahne)
    if not any(map(ONSUZ.match, cumleler)):
        return sahne
    return " ".join(c for c in cumleler if not ONSUZ.match(c) and not GIYDIGI.match(c))


def giysi_hafizasi(prompt: str) -> str:
    """Bütün senaryonun metni (sahneler " ||| " ile ayrık), kişileri ve giysileri sahneden sahneye tutarlı: önce sahne_hafizasi, sonra giyilenler (otonom_giyilen) ve tarifteki giysinin değişimleri.

    Üretim, tek sahne yenileme ve onarım bu tek adı çağırır. İkinci kez çağrılınca bir şey değişmez."""
    from otonom_giyilen import giyilen_hafizasi

    return _giysiler(giyilen_hafizasi(sahne_hafizasi(prompt)))


def _giysiler(prompt: str) -> str:
    """Bir sahnede çıkan ya da verilen giysi sonraki sahnelerde de öyle kalır."""
    sahneler = [s.strip() for s in prompt.split("|||") if s.strip()]
    if len(sahneler) < 3 and not (len(sahneler) == 2 and _CIKARIR.search(sahneler[0])):
        return prompt
    sahneler = [_notsuz(s) for s in sahneler]
    kahraman, _, ozel, son, _ = yerlere_ayir(sahneler)
    if not kahraman:
        return prompt
    ikinciler, ucunculer = ikinci_ayir(sahneler)[1], ucuncu_ayir(sahneler)[1]
    cikan: dict[tuple[str, str], str] = {}          # (sahibi, giysi) -> alan kişi ya da ""
    sozu: dict[tuple[str, str], str] = {}
    for i, o in enumerate(ozel):
        kisiler = {_ad(t): t for t in (kahraman, ikinciler[i], ucunculer[i]) if t and _ad(t)}
        burada = {(ad, x) for ad, t in kisiler.items() for x in cikardigi(t, " ".join(y for z, y in kisiler.items() if z != ad), o)}
        ayrinti = _kadraj_no(tek_olcek(o, kahraman), kahraman) == AYRINTI
        for (sahibi, x), alan in list(cikan.items()):
            takan = _takan(o, x, sahibi, kisiler) if sahibi in kisiler else ""
            if takan == sahibi or sahibi in kisiler and not takan and _geri_verir(o, x, sahibi, kisiler):
                del cikan[sahibi, x]
                burada.discard((sahibi, x))
                continue
            if (sahibi, x) in burada:
                continue
            if sahibi in kisiler and _ustunde(o, x, sahibi, kisiler, alan):
                del cikan[sahibi, x]
                continue
            if ayrinti:
                continue
            if sahibi in kisiler:
                sahneler[i] = _ekle(sahneler[i], son, f"The {sahibi} is without the {x}.")
            if takan:
                cikan[sahibi, x] = alan = takan
            if alan in kisiler and not re.search(rf"\b{x}\b", kisiler[alan], re.I):
                # Giyilenler hafızasının "The girl wears the cap." cümlesi aynı kasketi ikinci kez, tarifsiz söyler
                sahneler[i] = " ".join(c for c in _cumleler(sahneler[i]) if not re.fullmatch(rf"The {alan} wears the (?:[\w-]+ )*{x}\.", c))
                kalip = GIYDI[not re.fullmatch(_BASLIK_ADI, x, re.I)]
                sahneler[i] = _ekle(sahneler[i], son, kalip.format(giysi=sozu[sahibi, x], kim=alan))
        for sahibi, x in burada:
            takan = _takan(o, x, sahibi, kisiler)
            if takan == sahibi or _elinde(o, x):             # göğsüne bastırdığı, salladığı şapkayı sonra yine takar
                cikan.pop((sahibi, x), None)
            else:
                cikan[sahibi, x] = _alan(o, x, sahibi, kisiler) or takan
                sozu[sahibi, x] = giysi_sozu(kisiler[sahibi], x)
    return " ||| ".join(sahneler)


# --- Sahnede olmayan kişi, uzanan el, çapraz kayış (31 Aralık 2026, b5t229ac) ---
# "He thinks of Mira, his daughter, trapped above." kızı 1. sahnede babasının yanına, tavşanıyla birlikte ayakta çizdirdi.
_ANAR = (r"\b(?:(?:think|dream)(?:s|ing)?\s+(?:only\s+|back\s+)?(?:of|about)|(?:remember|imagin|recall|pictur)(?:s|es|ing)|miss(?:es|ing)|(?:long|yearn|pray|hop)(?:s|es|ing)\s+for|worr(?:ies|ying)\s+(?:about|for))\s+{kim}|"
         r"\b(?:(?:call|shout|scream|cr|yell)(?:s|ies|ing|ying)?\s+(?:out\s+)?for|(?:search|look|listen)(?:s|es|ing)\s+for|hear(?:s|ing))\s+{kim}(?!['’]s\s+(?!(?:voice|cry|cries|crying|calls?|screams?|laughter|song|sobs?)\b))")
_BASKA_YERDE = (r"^{kim}(?:,[^,.;]{{1,40}},)?\s+(?:(?:(?:is|lies|waits|sits|remains)\s+)?(?:still\s+|alone\s+)?(?:trapped|stuck|stranded|locked|waiting|somewhere)|is|lies|waits|sits|remains|stays|sleeps)\s+"
                r"(?:in\s+the\s+(?:room|attic|floor|cellar)\s+)?(?:above|below|upstairs|downstairs|far\s+away|miles\s+away|on\s+the\s+other\s+side)\b(?!\s+(?:him|her|them|the|his)\b(?!\s+(?:wall|door|ceiling|floor)))|"
                r"^{kim}['’]s\s+(?:voice|cry|cries|calls?|screams?|laughter|song|sobs?)\b")
_BAGLAR = r"[\s,;]*(?:\b(?:and|while|as|then|but)\b\s*)?(?:\b(?:he|she|they|it)\b\s*)?$"


def _anilanlar(kisi: str) -> str:
    adlar = "|".join(re.escape(x) for x in sorted({_ad(kisi), *_ozel_ad(kisi)} - {""}, key=len, reverse=True))
    sifatlar = "|".join(re.escape(x) for x in sorted({"the", "his", "her", "their", "little", "young", "old", *re.findall(r"[\w-]+", _ad_obegi(kisi).lower())}))
    return rf"(?:(?:{sifatlar})\s+){{0,4}}(?:{adlar})\b"


def _yalniz_anilir(cumleler: list[str], kisi: str) -> dict[str, str]:
    """Kişi sahnede yalnız düşünülüyor, aranıyor ya da sesi başka yerden geliyorsa {onu anan cümle: yerine kalan söz ya da ""}, yoksa boş. Kendi işi olan kişi sahnededir."""
    kim = _anilanlar(kisi)
    anar, yerde, adi = re.compile(_ANAR.format(kim=kim), re.I), re.compile(_BASKA_YERDE.format(kim=kim), re.I), re.compile(rf"\b{kim}", re.I)
    dusen: dict[str, str] = {}
    for c in cumleler:
        if not adi.search(c):
            continue
        if re.search(r"\b(?:beside|next\s+to|near|behind|against|with)\s+(?:him|her|them)\b", c, re.I):
            return {}               # "He hears the boy laughing beside him"
        m = anar.search(c)
        if m and not adi.search(c[:m.start()] + " " + c[m.end():]):
            bas = re.sub(_BAGLAR, "", c[:m.start()], flags=re.I)
            dusen[c] = bas.rstrip(",;: ") + "." if len(bas.split()) >= 4 else ""
        elif yerde.search(c):
            dusen[c] = ""
        else:
            return {}
    return dusen


def sahnede_olmayan(sahneler: list[str]) -> list[str]:
    """Yalnız anılan ikinci ya da üçüncü kişinin tarifi ve onu anan söz çıkmış sahneler: karede, klipte ve denetçide o sahnede yoktur."""
    from otonom_denetci import adindan_cinsi

    kahraman, _, ozel, _, _ = yerlere_ayir(nesne_ayir(ikinci_ayir(ucuncu_ayir(sahneler)[0])[0])[0])
    yeni = list(sahneler)
    for i, s in enumerate(sahneler):
        for kalip in (UCUNCU, IKINCI):
            m = kalip.search(yeni[i])
            if not m or not kahraman or {_ad(m[1]), *_ozel_ad(m[1])} & {_ad(kahraman), *_ozel_ad(kahraman)}:
                continue
            cumleler = _cumleler(NESNE.sub("", IKINCI.sub("", UCUNCU.sub("", yeni[i]))))
            dusen = _yalniz_anilir(cumleler, m[1])
            olay = [c for c in _cumleler(ozel[i]) if not KAMERA.search(_KAMERAYA.sub(" ", c))]
            cinsi, onun = (adindan_cinsi(x) in ("woman", "girl") for x in (m[1], kahraman))
            if not dusen or not [c for c in olay if dusen.get(c, c)] or (
                    cinsi != onun and re.search(rf"\b(?:{'she|hers?' if cinsi else 'he|him|his'})\b", " ".join(c for c in cumleler if c in olay and c not in dusen), re.I)):
                continue
            metin = kalip.sub("", yeni[i], count=1)
            for c, kalan in dusen.items():
                metin = metin.replace(c, kalan, 1)
            yeni[i] = re.sub(r"\s{2,}", " ", metin if kalip is UCUNCU else metin.replace("Third character:", "Second character:", 1)).strip()
    return yeni


# "He spots a small hand reaching through the broken beam gap." yakın yüz planında çizildi: el hiçbir karede yoktu, adam baltasıyla kameraya bakıyordu (5-10. sn).
# Görülen el özne olunca ve bakanın önüne konunca hem karede hem denetçinin sorusunda durur.
_GORULEN_EL = re.compile(r"\b(?P<ozne>he|she|the\s+[\w-]+(?:\s+[\w-]+)?|[A-ZÇĞİÖŞÜ]\w+)\s+(?:(?:suddenly|then|finally)\s+)?(?:spots|sees|notices|glimpses|catches\s+sight\s+of|discovers)\s+(?:an?|one|the)\s+"
                         r"(?P<sifat>(?:(?!(?:and|of|in|on|with|his|her|own|robot\w*|mechanical|clock)\b)[\w'’-]+,?\s+){0,3}?)(?P<uzuv>hand|arm)\s+(?P<fiil>reach|stick|pok|wav|stretch|com|emerg|grop|push|claw)ing\s+"
                         r"(?P<yer>[^.;,]+?)(?=\s*[.;,]|\s+(?:and|as|while|when|before|until|then|but)\s|\s*$)", re.I)
_ELI_VAR = re.compile(r"\b(?:(?:hand|arm|finger|palm|fist)s?|(?:grab|grip|hold|tak|pull|lift|reach|clasp|squeez|clutch|touch|catch|push|carr|rais|dig|hammer|swing)(?:e?s|ies|ing|e)?)\b", re.I)
_NEREDEN = re.compile(r"(?:(?:out|up|down)\s+)?(?:through|from|between|under|beneath|below|above|behind|over|around|inside|within)\b|out\s+of\b", re.I)
_CEKIM = {"reach": "reaches", "stick": "sticks", "pok": "pokes", "wav": "waves", "stretch": "stretches", "com": "comes", "emerg": "emerges", "grop": "gropes", "push": "pushes", "claw": "claws"}
# Kolu filmdeki öteki kişinin giysisiyle yazmaya izin veren sıfatlar; "an old hand", "a skeletal hand" başkasınındır
_YALIN_EL = re.compile(r"^(?:(?:small|tiny|little|child['’]?s|pale|trembling|shaking|wet|muddy|dirty|dusty|cold|weak|thin|slender|lone|single|human|bare|desperate|outstretched)[,\s]+)*$", re.I)
_YAKIN_PLAN = re.compile(r"\bclose[- ]?up\b|\bhead\s+and\s+shoulders\b", re.I)


def _esyasiz(sahne: str, bas: str) -> str:
    """Yakın planda uzanan el, portresi verilen ana eşyayı (balta) tutarak çizildi. Kahramanın o sahnede kullanmadığı eşya kadrajın dışındadır: tarifi ve onu süsleyen cümle çıkar."""
    if not (m := NESNE.search(sahne)):
        return sahne
    anan = [c for c in _cumleler(NESNE.sub("", sahne)) if re.search(rf"\b{re.escape(_ad(m[1]))}s?\b", c, re.I) and c not in bas]
    if any(re.search(r"\b(?:he|she|they)\b", c, re.I) for c in anan):
        return sahne
    for c in (m[0].strip(), *anan):
        sahne = sahne.replace(c, "", 1)
    return re.sub(r"\s{2,}", " ", sahne).strip()


def uzanan_el(sahneler: list[str]) -> list[str]:
    """Kahramanın gördüğü, sahibi kadraj dışında kalan el: "Through the gap a small child's hand in the sleeve of a red sweater reaches out toward his face, palm open, and he has turned his head and stares at the small hand."."""
    from otonom_denetci import _gorunum, adindan_cinsi

    yeni, kisiler = [], sorted({m[1] for s in sahneler for k in (IKINCI, UCUNCU) if (m := k.search(s))})
    bas = yerlere_ayir(nesne_ayir(ikinci_ayir(ucuncu_ayir(sahneler)[0])[0])[0])[0]
    for s in sahneler:
        m = _GORULEN_EL.search(s)
        bakan = m and (m["ozne"] if m["ozne"].lower() in ("he", "she") else next(iter(re.findall(r"\b(?:he|she)\b", s[m.end():] + " " + s, re.I)), "")).lower()
        if not bakan or IKINCI.search(s):
            yeni.append(s)
            continue
        cocuklar = [x for x in kisiler if adindan_cinsi(x) in ("girl", "boy") or re.search(r"\b(?:child|\d{1,2}[- ]year[- ]old)\b", x, re.I)]
        kucuk = bool(re.search(r"\b(?:small|tiny|little|child['’]?s)\b", m["sifat"], re.I))
        sahibi = (cocuklar if kucuk else [x for x in kisiler if x not in cocuklar]) if _YALIN_EL.match(m["sifat"]) else []
        kol = f" in the sleeve of {ust}" if len(sahibi) == 1 and (ust := _gorunum(sahibi[0]).get("ust")) else ""
        sifat = m["sifat"] + ("child's " if kucuk and cocuklar and "child" not in m["sifat"].lower() else "")
        onceki, sonraki = re.split(r"(?<=[.!?])\s+", s[:m.start()])[-1].strip(), re.match(r"[^.!?]*", s[m.end():])[0].strip()
        if onceki and not re.search(r"\b(?:and|then|while|as|when)$", onceki, re.I):
            yeni.append(s)          # "Kneeling in the mud, he spots ...": özne değişirse çamurda diz çöken el olur
            continue
        # Yakın planda "right in front of his face" eli yanağa değdirdi, "open empty hand" ona baltayı tutturdu; adamın kendi kolu da çizilince kırmızı kol ona geçti.
        # Bu yazım üç tohumda da ayrı bir çocuk eli verdi, adam ona dönüktü
        yakin, (onu, onun) = bool(_YAKIN_PLAN.search(s)), ("him", "his") if bakan == "he" else ("her", "her")
        el = f"{sifat}{m['uzuv']}{kol}".strip()
        el = f"{'an' if el[0].lower() in 'aeiou' else 'a'} {el}"
        neye = f"{onun} face" if yakin else onu
        if _NEREDEN.match(m["yer"]):
            cumle = f"{m['yer']} {el} " + (f"waves close to {neye}" if m["fiil"].lower() == "wav" else f"reaches out toward {neye}")
        else:
            cumle = f"{el} {_CEKIM[m['fiil'].lower()]} {m['yer']} right in front of {neye}"
        cumle += f", palm open, and {bakan} has turned {onun} head and stares at the {'small ' if kucuk else ''}{m['uzuv'].lower()}"
        kalan = s[m.end():]
        if yakin and not sonraki and not any(_ELI_VAR.search(c) for c in _cumleler(s[:m.start()] + kalan) if c not in bas and not KAMERA.search(c) and not NESNE.match(c)):
            kalan = f". {onun.capitalize()} own arms are down, outside the frame" + (kalan or ".")
        yazilan = s[:m.start()] + (cumle if onceki else cumle[0].upper() + cumle[1:]) + kalan
        yeni.append(_esyasiz(yazilan, bas) if yakin else yazilan)
    return yeni


# "With a bright green leather strap across his chest": üç sahnede üç biçimde çizildi, sonuncusunda yarım kaldı, klipte 11,75-13. saniyede kayboldu.
# Yalnız tarif: "He pulls the strap across his chest" bir hareket, çıplak göğüste ve hayvanda giysi yoktur
_KAYIS = re.compile(r"(?P<bas>\b(?:with|wearing|wears|has|and)\s+|,\s*)(?P<kayis>an?\s+(?:[\w'’-]+,?\s+){0,6}?(?:strap|sash|baldric|bandolier))\s+(?:(?:worn|slung|running|crossing|tied|draped)\s+)?(?:diagonally\s+)?"
                    r"(?:across|over)\s+(?P<kim>his|her|the)\s+(?:chest|torso|body)\b(?!\s*,?\s*(?:from|over)\b)", re.I)
_CIPLAK = re.compile(r"\b(?:shirtless|bare[- ]chest(?:ed)?|bare[- ](?:torso|skin(?:ned)?)|bare\s+(?:muscular\s+)?upper\s+body)\b", re.I)


def kayisi_belli(metin: str) -> str:
    """Çapraz kayışın iki ucu da yazılır: omuzdan karşı kalçaya, giysinin üstünden. "Left shoulder" yazınca model ana karedekinin yanına ters yönde ikinci bir kayış çizdi."""
    if _CIPLAK.search(metin):
        return metin
    return _KAYIS.sub(lambda m: f"{m['bas']}{m['kayis']} running in one single diagonal line over the outside of {m['kim']} clothes from one shoulder down to the opposite hip", metin)


# "The soft firelight from a nearby hearth flickers on the wet wood" yazan nehir kıyısında ateş kayığın içinde ve kalasların üstünde yandı (bvjcs0b9, 31 Aralık
# 21:00): ocak evin eşyasıdır, dışarıda yeri yazılmayınca model ateşi bulduğu ağaca koyar.
_OCAKLI = re.compile(r"\b(?:hearth|fire ?place)s?\b", re.I)
_OCAK_CUMLESI = re.compile(r"\b(?:the\s+|an?\s+)?(?:(?:soft|warm|faint|dim|gentle|golden|amber|orange|flickering|low|dull|steady|distant)\s+)*(?:firelight|fire|light|glow|flames?|embers)\s+(?:of|from|in)\s+"
                           r"(?:an?|the)\s+(?:[\w-]+\s+){0,3}?(?:hearth|fire ?place)\b[^,.;]*", re.I)
_OCAK_ISIGI = re.compile(r"\b(?:hearth|fire ?place)(?:['’]s)?(\s+(?:light|fire)\b)?", re.I)
_ACIKTA = re.compile(r"^(?:the\s+)?exterior\b|\b(?:outdoors?|open[- ]air|river ?banks?|shore(?:line)?|beach|meadow|forest|clearing|field|street|courtyard|harbou?r|dock|pier|"
                     r"under\s+(?:an?|the)\s+(?:[\w-]+,?\s+){0,4}sky)\b", re.I)
_KAPALI = re.compile(r"\b(?:interior|inside|indoors?|room|kitchen|hall|tavern|forge|smithy|blacksmith|kiln|oven|bakery|walls?\s+of\s+the)\b", re.I)
# "The light of the fireplace spills from the cottage window onto the snow": ocak evin içindedir, dışarıya yalnız ışığı vurur
_EVDEN_VURUR = re.compile(r"\b(?:windows?|doors?|doorways?|chimneys?|through|behind\s+(?:the|an?|its|his|her))\b", re.I)
_ICERI = re.compile(r"\b(?:enters?|entering|inside|indoors|(?:steps?|walks?|runs?|goes|comes|ducks?|slips?|rushes)\s+(?:back\s+)?into\s+(?:the|a|an|his|her)\s+(?:[\w-]+\s+){0,2}?"
                    r"(?:house|hut|cabin|cottage|shed|barn|inn|room|home|shack|lodge|farmhouse))\b", re.I)
_YAPI = {"shed", "hut", "cabin", "cottage", "house", "barn", "workshop", "mill", "boathouse", "tent", "inn", "tower", "stable", "wall", "farmhouse", "shack", "lodge"}


def disarida_ates(sahneler: list[str]) -> list[str]:
    """Dışarıda geçen filmde ocağın ışığı yerdeki küçük ateştir, yeri de yazılır: "a small fire burns in a ring of stones on the ground beside the shed".

    Dünya ocağın ışığını anlatmıyorsa (harabedeki taş ocak), ışık evin penceresinden ya da kapısından vuruyorsa filme dokunulmaz. İçeri girilen
    sahneden sonraki ocak evin ocağıdır."""
    if not any(map(_OCAKLI.search, sahneler)) or any(_OCAKLI.search(c) and _EVDEN_VURUR.search(c) for s in sahneler for c in _cumleler(s)):
        return sahneler
    bas = yerlere_ayir(nesne_ayir(ikinci_ayir(ucuncu_ayir(sahneler)[0])[0])[0])[0]
    dunya = " ".join(_cumleler(bas)[1:])
    if not _OCAK_CUMLESI.search(dunya) or not _ACIKTA.search(dunya) or _KAPALI.search(dunya):
        return sahneler
    yapi = next((x for x in map(_yan_ozu, _yan_adlari(bas)) if x in _YAPI), "")
    ates = "a small fire burns in a ring of stones on the ground " + (f"beside the {yapi}" if yapi else "a few steps away")
    yeni = _OCAK_CUMLESI.sub(lambda m: ates if re.search(r"[^.!?\s]\s*$", dunya[:m.start()]) else ates[0].upper() + ates[1:], dunya, count=1)
    sonuc, iceride = [], False
    for s in sahneler:
        iceride = iceride or bool(_ICERI.search(s.replace(dunya, "")))
        s = s.replace(dunya, yeni)
        sonuc.append(s if iceride else _OCAK_ISIGI.sub(lambda m: "firelight" if m[1] and "light" in m[1].lower() else "fire", s))
    return sonuc


def sahne_hafizasi(prompt: str) -> str:
    """Bütün senaryonun metni: çapraz kayış tek biçimde, dışarıdaki ateş yerinde, yalnız anılan kişi sahneden çıkmış, görülen el karede."""
    eski = [s.strip() for s in prompt.split("|||") if s.strip()]
    sahneler = [kayisi_belli(s) for s in disarida_ates(eski)]
    if len(sahneler) > 1:
        sahneler = uzanan_el(sahnede_olmayan(sahneler))
    return " ||| ".join(sahneler) if sahneler != eski else prompt
