"""Bir sahnede el değiştiren ya da çıkan giysi sonraki sahnelerde de öyle kalır.

Kahramanın tarifi her sahnenin başında aynen yazılır: montunu üşüyen çocuğa saran bekçi bir sonraki sahnede yine montluydu, çocuk yine kazağıyla
kalıyordu; havaya atılan şapka da başa dönüyordu (30 Aralık 2026). Burada senaryo baştan sona okunur, giysisi çıkmış kişinin sonraki sahnelerine "The guard is
without the coat." cümlesi, giysiyi alanınkine onu giydiğini söyleyen cümle eklenir. İlkini otonom_kareler.cikardigi tanır: kare, klip ve denetçi o
sahnede kişinin tarifini giysisiz okur. Kişi giysisini geri giyerse ya da sahne onu üstünde anlatırsa ekleme durur.
"""
from __future__ import annotations

import re

from otonom_kareler import (AYRINTI, GIYDI, GIYDIGI, IKINCI, KAMERA, NESNE, UCUNCU, _BASLIK_ADI, _CIKARIR, _KAMERAYA, _MONT_ADI, ONSUZ, _ad, _ad_obegi, _cumleler, _kadraj_no, _ozel_ad, _yan_adlari, _yan_ozu, cikardigi, giysi_sozu,
                            ikinci_ayir, nesne_ayir, tek_olcek, ucuncu_ayir, yerlere_ayir)

_VERIR = r"\b(?:wrap|drap|put|plac|lay|throw|slip|set|pull|tuck|tug|fasten|button|settl)\w*\s+(?:{giysi})\s+(?:[\w-]+\s+)?(?:around|over|on|onto|about|across)\s+(?P<kime>[^,.;]+)"
_UZATIR = r"\b(?:hand|giv|offer|lend|pass)\w*\s+(?:{giysi})\s+(?:over\s+)?to\s+(?P<kime>[^,.;]+)|\b(?:hand|giv|offer|lend|pass)\w*\s+(?P<kime2>(?:the\s+)?[^,.;]+?)\s+(?:{giysi})(?=[\s,.;]|$)"
# "Puts her hat on the ground and comes closer without looking at the bear", "on the rock beside the bear", "on the boy's bed": giysi yere, taşa, yatağa konur, anılan kişi onu almaz
_ARADA = (r"(?:(?!(?:and|while|as|then|but|without|before|until|when|where|near|beside|by|next|close|in|inside|at|from|behind|above|below|under|beneath|towards?|between|against|with|to|of|for)\b)[\w'’-]+\s+){0,5}?")
_ALAN_YER = r"(?:heads?|shoulders?|back|neck|body|chest|waist|hips|hair|curls|braids?|plaits?|locks|pigtails?|ponytail|bun|ears?|face|eyes|forehead|hands?|fingers?|feet|legs?)"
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


# "He wraps his coat around the crow. Two shiny eyes peek out between the buttons." (82. tur): korkuluk paltosunu çıkarmaz, kargayı içine alır
_UFAK = re.compile(r"\b(?:birds?|crow|raven|magpie|sparrow|robin|finch|swallow|pigeon|dove|owl|owlet|parrot|chick|duckling|duck|hen|sea ?gull|gull|kitten|cat|mouse|rat|squirrel|chipmunk|hedgehog|rabbit|bunny|hare|hamster|ferret|puppy|pup|"
                   r"piglet|fox\s+(?:cub|kit)|frog|toad|turtle|tortoise|lizard|butterfly|bee)\b", re.I)
_SOYUNUR = (r"\b(?:(?:tak|pull|slip|shrug|peel|strip|tear|throw)\w*\s+(?:off|out\s+of)\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?{ad}|(?:tak|pull|slip|shrug|peel|strip|tear|throw)\w*\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?{ad}\s+off|"
            r"(?:remov|shed)\w*\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?{ad})\b")


def _icine_alir(ozel: str, ad: str, alan: str, kisiler: dict[str, str]) -> bool:
    """Palto üstündeyken başkasına da mı sarılıyor: karga, kedi yavrusu gibi ufak bir hayvan ya da "around them both"."""
    if re.fullmatch(_BASLIK_ADI + "|scarf|shawl", ad, re.I) or re.search(_SOYUNUR.format(ad=ad), ozel, re.I):
        return False
    return bool(alan in kisiler and _UFAK.search(f"{alan}, {kisiler[alan].split(',')[1] if ',' in kisiler[alan] else ''}")
                or re.search(rf"\b{ad}\s+(?:around|over|about)\s+(?:them\s+both|both\s+of\s+them|the\s+two\s+of\s+them|himself\s+and|herself\s+and)\b", ozel, re.I))


_GIYER = re.compile(r"The (?P<kim>[\w'’-]+(?: [\w'’-]+)??) wears the (?:[\w'’-]+ )*(?P<ne>[\w'’-]+)\.")          # otonom_giyilen'in yazdığı cümle


def _takan(ozel: str, ad: str, sahibi: str, kisiler: dict[str, str], alan: str = "") -> str:
    """Çıkmış giysiyi bu sahnenin sonunda başında ya da üstünde taşıyan kişi: "She puts the cap on his head", "The guard puts the coat back on". Kimse giymediyse boş."""
    from otonom_denetci import _RENK
    from otonom_giyilen import _DUNKU, _adlari, _cinsi, _eline_alan, giyim

    dun = f"the {ad}"
    if not re.search(rf"\b(?:{ad}|{ad[-4:]})\b", ozel, re.I) and not _DUNKU.search(ozel):
        return ""
    cumleler, ayni = _cumleler(ozel), lambda y: bool(y.ne) and (ad == y.ne or ad.endswith(y.ne))
    isler = [y for y in giyim(ozel, kisiler, dun) if ayni(y)]
    if not isler or not isler[-1].giydi:
        return ""
    son = isler[-1]
    kim = sahibi if sahibi in son.kimler else son.kimler[0] if len(son.kimler) == 1 and son.kimler[0] in kisiler else ""
    renk, tarifte = (set(re.findall(rf"\b(?:{_RENK})\b", x.lower())) for x in (son.nasil, giysi_sozu(kisiler[sahibi], ad)))
    # "The girl puts on a blue cap": dedenin gri kasketi değildir
    if tarifte and renk - tarifte or kim != sahibi and re.search(rf"\b(?:an?|another|(?:his|her)\s+own)\s+(?:[\w-]+\s+){{0,4}}?{ad}\b", ozel, re.I):
        return ""
    # "She puts the cap on his head. The wind blows it off again."
    n = next((n for n in range(1, len(cumleler)) if sum(map(ayni, giyim(" ".join(cumleler[:n]), kisiler, dun))) >= len(isler)), len(cumleler))
    # "The merchant sets the sandals in front of the small feet. He puts them on": tüccar da çocuk da erkekse, kimseye verilmemiş sandalı sahibi giyer (Timbuktu, 95. tur).
    # "The merchant picks up the sandals. He puts them on": eline alan giyer. "The desert man sets the sandals down. He puts them on": önüne koyan tanınmasa da giymez
    c, once = cumleler[n - 1], cumleler[n - 2] if n > 1 else ""
    zamir = re.search(r"\b(he|she)\b", c, re.I)
    if son.kimler == son.yapan and zamir and not any(re.search(rf"\b(?:{_adlari(k, t)})\b", c, re.I) for k, t in kisiler.items()):
        uyar = [k for k, t in kisiler.items() if _cinsi(t) in ("", zamir[1].lower())]
        verilen = next((k for k in (_alan(ozel, ad, sahibi, kisiler), alan) if k in uyar and k != sahibi), "")
        if verilen and not re.search(r"\bback\b|\bagain\b", c, re.I):                # "gives them to the merchant. ||| He puts them on": alan giyer; "puts it back on" sahibidir
            kim = verilen
        elif not verilen and kim != sahibi and sahibi in uyar and (not _eline_alan(c, once, ad, kim, kisiler) if kim else re.search(
                rf"\b(?:sets?|puts?|plac(?:es?|ing)|lays?|holds?\s+out|offers?|slides?|pushes|brings?|returns?|drops?|leaves?|hands?|gives?)\b[^.]*\b(?:{ad}|them|it)\b", once, re.I)):
            kim = sahibi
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
    from otonom_giyilen import _GIYSI, _TAKILAN, _gorunur, duz_soz, giyim

    ikinciler, ucunculer = ikinci_ayir(sahneler)[1], ucuncu_ayir(sahneler)[1]
    cikan: dict[tuple[str, str], str] = {}          # (sahibi, giysi) -> alan kişi ya da ""
    sozu: dict[tuple[str, str], str] = {}
    takti: set[tuple[str, str]] = set()             # alan onu yalnız elinde tutmuyor, giydi
    for i, o in enumerate(ozel):
        kisiler = {_ad(t): t for t in (kahraman, ikinciler[i], ucunculer[i]) if t and _ad(t)}
        o = duz_soz(o, kisiler)
        burada = {(ad, x) for ad, t in kisiler.items() for x in cikardigi(t, " ".join(y for z, y in kisiler.items() if z != ad), o)}
        ayrinti = _kadraj_no(tek_olcek(o, kahraman), kahraman) == AYRINTI
        for (sahibi, x), alan in list(cikan.items()):
            takan = _takan(o, x, sahibi, kisiler, alan) if sahibi in kisiler else ""
            if takan == sahibi or sahibi in kisiler and not takan and _geri_verir(o, x, sahibi, kisiler):
                del cikan[sahibi, x]
                burada.discard((sahibi, x))
                for j in range(i, len(sahneler)) if takan else ():          # giyilenler hafızası onu başkasının giydiğini sanmış olabilir
                    sahneler[j] = " ".join(c for c in _cumleler(sahneler[j]) if not ((m := _GIYER.fullmatch(c)) and m["ne"].lower() == x and m["kim"] != sahibi))
                continue
            if (sahibi, x) in burada:
                continue
            if sahibi in kisiler and _ustunde(o, x, sahibi, kisiler, alan):
                del cikan[sahibi, x]
                continue
            if ayrinti:
                continue
            # "The boy slips out of it.": alan da çıkardı, artık kimsenin üstünde değil
            if not takan and alan in kisiler and re.search(r"\b(?:off|out\s+of|remov\w+|sheds?)\b", o, re.I) and (z := [y for y in giyim(o, kisiler, f"the {x}") if y.ne and x.endswith(y.ne)]) and not z[-1].giydi and alan in z[-1].kimler:
                cikan[sahibi, x] = alan = ""
            if sahibi in kisiler:
                sahneler[i] = _ekle(sahneler[i], son, f"The {sahibi} is without the {x}.")
            if takan:
                cikan[sahibi, x] = alan = takan
            if alan in kisiler and not re.search(rf"\b{x}\b", kisiler[alan], re.I):
                # Giyilenler hafızasının "The girl wears the cap." cümlesi aynı kasketi ikinci kez, tarifsiz söyler
                giyer, sozlu = (lambda c: (m := _GIYER.fullmatch(c)) and m["kim"] == alan and m["ne"].lower() == x), re.fullmatch(f"{_BASLIK_ADI}|{_MONT_ADI}", x, re.I)
                sahneler[i] = " ".join(c if not giyer(c) else f"The {alan} wears the {sozu[sahibi, x]}." for c in _cumleler(sahneler[i]) if not (sozlu and giyer(c)))
                if takan:
                    takti.add((sahibi, x))
                elif not sozlu and (sahibi, x) in takti and (m := _GIYSI.search(f"the {x}")) and _gorunur(next(y for y in _TAKILAN if m[y]), _kadraj_no(tek_olcek(o, kahraman), kahraman), o):
                    onsuz = f"The {sahibi} is without the {x}."
                    for c in (f"The {alan} wears the {sozu[sahibi, x]}.", onsuz):          # ikinci çağrıda da aynı sıra
                        sahneler[i] = _ekle(" ".join(y for y in _cumleler(sahneler[i]) if y != onsuz), son, c)
                if sozlu:                                                   # sandal omza sarılmaz: onun cümlesi "wears" olarak kalır
                    sahneler[i] = _ekle(sahneler[i], son, GIYDI[not re.fullmatch(_BASLIK_ADI, x, re.I)].format(giysi=sozu[sahibi, x], kim=alan))
        for sahibi, x in burada:
            takan = _takan(o, x, sahibi, kisiler)
            alan = _alan(o, x, sahibi, kisiler) or takan
            if takan == sahibi or _elinde(o, x) or _icine_alir(o, x, alan, kisiler):             # göğsüne bastırdığı, salladığı şapkayı sonra yine takar
                cikan.pop((sahibi, x), None)
            else:
                cikan[sahibi, x] = alan
                sozu[sahibi, x] = giysi_sozu(kisiler[sahibi].replace("single-breasted ", ""), x)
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


# "A long dark brown wool coat with a teal collar": düğme düzeni yazılmayınca palto iki sahnede tek, üçüncüde çift sıra düğmeliydi (cy4ya4ut, 1 Ocak 15:00).
# Yazılınca yerelde on karenin onunda tek sıra. Düğmesi başka türlü olan paltoya (yağmurluk, trençkot, kürk) ve hayvanın tüyüne dokunulmaz
_PALTO = re.compile(r"(?P<bas>\b(?:wearing|wears|dressed\s+in)\s+(?:[^.;|]{0,160}?(?:,|\band|\bover|\bunder)\s+)?)(?P<a>an?)\s+(?P<boy>(?:(?:very\s+)?(?:long|short|heavy|thick|warm|old|worn|faded|patched|tattered|shabby|thin|elegant|simple|plain|loose|oversized|knee-length|ankle-length|weathered|winter),?\s+)*)"
                    r"(?P<renk>(?:(?!(?:and|with|over|under|an?|the|of|in)\b)[\w-]+,?\s+){0,4}?)(?P<ad>(?:over|great|top)?coat)\b(?!\s+of\b)(?P<ile>(?:\s+with\s+[^,.;|]{0,60})?)", re.I)
_DUGMESI_BASKA = re.compile(r"breasted|button|zip|hood|toggle|belt|\b(?:fur|furry|lab|laboratory|rain|trench|duff(?:le|el)|frock|tail|puffer|puffy|quilted|padded|down|leather|sheepskin|shearling|pea|wrap|oilskin|waxed|plastic|vinyl|doctor's|medical|straw|paper)\b", re.I)


def _tek_sira(m: re.Match) -> str:
    if _DUGMESI_BASKA.search(f"{m['boy']}{m['renk']}{m['ile']}"):
        return m[0]
    return f"{m['bas']}{m['a'] if m['boy'] else 'A' if m['a'][0] == 'A' else 'a'} {m['boy']}single-breasted {m['renk']}{m['ad']}{m['ile']}"


def paltosu_belli(metin: str) -> str:
    """Kişinin tarifindeki paltonun düğme düzeni de yazılır: "a long single-breasted dark brown wool coat"."""
    return _PALTO.sub(_tek_sira, metin)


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


# "The ancient stone gate stands at the edge of the street, its massive arches dark gray": ana görsel boş bir kemer çizdi, yaşlı adamın iteceği kapı yoktu. Birinci sahne
# yana tahta bir kanat, üçüncüsü ahır kapısı uydurdu, adam da torununu itti (cy4ya4ut, 1 Ocak 15:00). Kanatlar yazılınca yerelde iki tohumda da üç karede aynı kapı çizildi,
# "shut tight" demek yetmedi, kanatlar açık çıktı.
_TAS_KAPI = re.compile(r"\b(?:stone|city|town|castle|fortress|citadel|temple|palace|monastery|ancient|arched|monumental)\s+(?:[\w-]+\s+){0,2}?gate(?:way)?\b(?![\s-]+(?:house|keeper|post))", re.I)
_KANATLI = re.compile(r"\b(?:doors?|leaf|leaves|wood|wooden|oak|timber|iron|bronze|brass|steel|metal|golden|bars?|barred|portcullis|grille|lattice|open|opened|ruins?|ruined|broken)\b", re.I)
_KAPIYI_ITER = (r"\b(?:push|shov|thrust|heav|lean|strain|press|forc|ram|throw|slam|brac|struggl)\w*\s+(?:(?!(?:and|then|while|as|but)\b)[\w'’-]+,?\s+){0,7}?")
_KAPIYI = re.compile(rf"(?P<is>{_KAPIYI_ITER}(?:(?:against|at|on|into|open)\s+)?)the\s+(?P<sifat>(?:[\w-]+\s+){{0,3}}?)(?P<kapi>gate(?:way)?)\b(?!['’])", re.I)
# Önceki sahnede itilen kapı bu sahnede anılmaz: "his book sliding down his shoulder as he leans harder" yürüyen adam çizdirdi (1 Ocak, 15:00)
_DAHA_ITER = re.compile(r"\b(?:push|shov|heav|lean|strain|press)(?:es|s|ing)?\s+(?:even\s+|still\s+)?(?:harder|again|once\s+more)\b(?!\s+(?:against|at|on|onto|into|with|over|back|down|toward|towards|for|to|the|his|her|its)\b)", re.I)
_KAPI_ACILIR = re.compile(r"\bgate(?:way)?\b(?:(?!\b(?:not|never|refuses?|cannot|without|until|before|if)\b|n['’]t\b)[^.;]){0,30}?\b(?:ajar|gives?\s+way|giving\s+way|swings?(?!\s+(?:[\w-]+ly\s+)?(?:shut|closed|to)\b)|opens?|opening|yields?|parts?)\b|\b(?:opens?|opening|unlocks?)\s+the\s+(?:[\w-]+\s+){0,3}?gate(?:way)?\b|"
                          r"\b(?:push|shov|swing|forc|pull|heav|throw)\w*\s+(?:open\s+the\s+(?:[\w-]+\s+){0,3}?gate(?:way)?|the\s+(?:[\w-]+\s+){0,3}?gate(?:way)?\s+(?:wide\s+)?open)\b", re.I)
_KAPI_SONRA = re.compile(r",?\s+(?=(?:and|until|but|as|while|till)\s+(?:[\w-]+ly\s+)?the\s+(?:[\w-]+\s+){0,3}?gate(?:way)?\b)", re.I)
_KAPI_ARALIK = re.compile(r"\bthe\s+(?:[\w-]+\s+){0,2}?gate(?:way)?\s+(?:(?:now|finally|slowly)\s+)?(?:stands?|is|hangs?|swings?|creaks?)\s+(?:slowly\s+|wide\s+)?(?:ajar|open)\b", re.I)
# "He pushes the gate shut with his shoulder." açık kanadı kapatır: kanat o sahneye kadar açıktır (denetimin 84. turu)
_KAPATIR = re.compile(r"\b(?:(?:push|pull|slam|swing|shov|heav|forc|drag|haul|press|throw)\w*\s+(?:(?:shut|closed)\s+the\s+(?:[\w-]+\s+){0,3}?gate(?:way)?|the\s+(?:[\w-]+\s+){0,3}?gate(?:way)?\s+(?:[\w-]+ly\s+)?(?:shut|closed))|(?:clos|shut)(?:s|es|ing|ting)\s+the\s+(?:[\w-]+\s+){0,3}?gate(?:way)?|"
                      r"the\s+(?:[\w-]+\s+){0,3}?gate(?:way)?\s+(?:[\w-]+ly\s+)?(?:slams?|swings?|falls?|bangs?|closes)(?:\s+(?:[\w-]+ly\s+)?(?:shut|closed))?)\b", re.I)
_KAPIDAN_GECER = re.compile(r"\b(?:through|past|inside|beyond|under|beneath|out\s+of)\s+the\s+(?:[\w-]+\s+){0,3}?gate(?:way)?\b", re.I)
_YAKIN = re.compile(r"\b(?:close-?\s?up|macro|detail|over[- ]the[- ]shoulder|front(?:al)?\s+(?:view|shot)|facing\s+(?:the\s+)?camera|face)\b", re.I)
_ELI_DOLU = re.compile(r"\b(?:hold|grip|carr(?:y|ies)|clutch|cradl|grasp)\w*\b|\bin\s+(?:his|her|its)\s+(?:other\s+|free\s+)?(?:hand|arms?)\b|\bunder\s+(?:his|her|its)\s+arm\b", re.I)
KANATLAR = "a pair of shut dark oak doors with black iron bands"


def kapali_kapi(sahneler: list[str]) -> list[str]:
    """İtilip açılan taş kapının kanatları da yazılır, açılana kadar kapalıdır; itenler birbirine değil kapıya döner. Kapısı zaten anlatılan, içinden geçilen ya da kimsenin açmadığı kemere dokunulmaz."""
    if not any(map(_TAS_KAPI.search, sahneler)):
        return sahneler
    kahraman, _, ozel, son, yerler = yerlere_ayir(sahneler)
    dunya = next((c for c in _cumleler(sahneler[0])[1:] if _TAS_KAPI.search(c) and not any(c in o for o in ozel) and all(c in s for s, y in zip(sahneler, yerler) if not y)), "")
    if not kahraman or not dunya or any(_KANATLI.search(c) for c in _cumleler(sahneler[0].split(ozel[0][:40])[0])[1:] if re.search(r"\bgate|\barch", c, re.I)):
        return sahneler
    iten = next((i for i, o in enumerate(ozel) if _KAPIYI.search(o) or _KAPATIR.search(o)), None)
    acilan = next((i for i, o in enumerate(ozel) if _KAPI_ACILIR.search(o)), len(ozel))
    kapanan = next((i for i, o in enumerate(ozel) if i != acilan and _KAPATIR.search(o)), len(ozel))
    if iten is None or any(_KAPIDAN_GECER.search(o) or re.search(r"\bdoors?\b", o, re.I) for o in ozel[:iten + 1]):
        return sahneler
    kemer = "The arch" if re.search(r"\barch", dunya, re.I) else "The arch of the gate"
    sifat = m["sifat"] if (m := _KAPIYI.search(ozel[iten])) else ""
    ikinciler, yeni, acik = ikinci_ayir(sahneler)[1], [], kapanan < acilan
    for i, (s, o) in enumerate(zip(sahneler, ozel)):
        if iten < i <= acilan and i < kapanan and not yerler[i] and not _KAPIYI.search(o) and (m := _DAHA_ITER.search(o)):
            s, o = (x.replace(m[0], f"{m[0]} against the {sifat}gate", 1) for x in (s, o))
        s = s.replace(dunya, f"{dunya} {kemer} is completely closed off by {KANATLAR}, like a solid wooden wall.")
        cumleler, aranan = _cumleler(o), _KAPATIR if i == kapanan else _KAPIYI
        if (i == kapanan or not acik) and (c := next((c for c in (*cumleler, *_cumleler(s)[1:]) if c in s and aranan.search(c)), "")):
            if i == kapanan:
                m = aranan.search(c)
                donuk = c[:m.start()] + re.sub(r"\b(the)\s+((?:[\w-]+\s+){0,3}?gate(?:way)?)\b", r"\1 last open oak door of the \2", c[m.start():], count=1, flags=re.I)
                iter_ = re.match(r"push|shov|heav|forc|press", m[0], re.I)
            else:
                donuk, iter_ = _KAPIYI.sub(lambda m: f"{m['is']}the {'shut ' * (i != acilan and not _KAPATIR.search(c))}oak doors of the {m['sifat']}{m['kapi']}", c, count=1), True
            if iter_ and not any(map(_YAKIN.search, cumleler)):
                donuk = _kapiya_doner(donuk, kahraman, ikinciler[i], bool(_ELI_DOLU.search(o)))
            s = s.replace(c, donuk)
        if i == acilan or acik and i != kapanan:
            aralik = f"One of the two dark oak doors with black iron bands in the arch of the gate {'now ' if i == acilan else ''}stands {'ajar' if i == acilan else 'open'}"
            if i == acilan and (m := _KAPI_ARALIK.search(s)):
                s = s[:m.start()] + (aralik if s[:m.start()].rstrip()[-1:] in ".!?" else "one" + aralik[3:]) + s[m.end():]
            elif not yerler[i]:
                s = _ekle(s, son, aralik + ".")
        acik = i == acilan or acik and i != kapanan
        yeni.append(s)
    return yeni


def _kapiya_doner(cumle: str, kahraman: str, ikinci: str, dolu: bool) -> str:
    """Kapıyı itenler ona dönük yazılır: "both his grandson and the dog beside him" yazınca ikisi kapının önünde birbirini itti. Tek kişide duruş aynı cümlenin içindedir: ayrı cümle aynı adamı iki kez çizdirebiliyor."""
    from otonom_giyilen import _cinsi

    if ikinci and _cinsi(ikinci) and re.search(rf"\b(?:{_ad(ikinci)}|both(?!\s+(?:hands|palms|arms|fists|shoulders|feet))|they|together)\b", cumle, re.I):
        o = {"he": "He", "she": "She"}.get(_cinsi(kahraman), f"The {_ad(kahraman)}")
        return f"{cumle} {o} and the {_ad(ikinci)} stand side by side right at the doors, both facing the wood with their palms flat on it, seen from behind at an angle."
    bas, son = (cumle[:m.start()], f", {cumle[m.end():]}") if (m := _KAPI_SONRA.search(cumle)) else (cumle.rstrip(".!"), ".")
    return f"{bas}, facing the wood with {'one palm' if dolu else 'both palms'} flat on it, seen from behind at an angle{son}"


def sahne_hafizasi(prompt: str) -> str:
    """Bütün senaryonun metni: çapraz kayış ve palto tek biçimde, dışarıdaki ateş ve itilen kapı yerinde, yalnız anılan kişi sahneden çıkmış, görülen el karede."""
    eski = [s.strip() for s in prompt.split("|||") if s.strip()]
    sahneler = [kayisi_belli(paltosu_belli(s)) for s in kapali_kapi(disarida_ates(eski))]
    if len(sahneler) > 1:
        sahneler = uzanan_el(sahnede_olmayan(sahneler))
    return " ||| ".join(sahneler) if sahneler != eski else prompt
