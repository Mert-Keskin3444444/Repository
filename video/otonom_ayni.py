"""Bir sahnede el değiştiren ya da çıkan giysi sonraki sahnelerde de öyle kalır.

Kahramanın tarifi her sahnenin başında aynen yazılır: montunu üşüyen çocuğa saran bekçi bir sonraki sahnede yine montluydu, çocuk yine kazağıyla
kalıyordu; havaya atılan şapka da başa dönüyordu (30 Aralık 2026). Burada senaryo baştan sona okunur, giysisi çıkmış kişinin sonraki sahnelerine "The guard is
without the coat." cümlesi, giysiyi alanınkine onu giydiğini söyleyen cümle eklenir. İlkini otonom_kareler.cikardigi tanır: kare, klip ve denetçi o
sahnede kişinin tarifini giysisiz okur. Kişi giysisini geri giyerse ya da sahne onu üstünde anlatırsa ekleme durur.
"""
from __future__ import annotations

import re

from otonom_kareler import (AYRINTI, GIYDI, GIYDIGI, KAMERA, _BASLIK_ADI, _CIKARIR, _KAMERAYA, ONSUZ, _ad, _cumleler, _kadraj_no, cikardigi, ikinci_ayir, tek_olcek,
                            ucuncu_ayir, yerlere_ayir)

_VERIR = r"\b(?:wrap|drap|put|plac|lay|throw|slip|set|pull|tuck|tug|fasten|button|settl)\w*\s+(?:{giysi})\s+(?:[\w-]+\s+)?(?:around|over|on|onto|about|across)\s+(?P<kime>[^,.;]+)"
_UZATIR = r"\b(?:hand|giv|offer|lend|pass)\w*\s+(?:{giysi})\s+(?:over\s+)?to\s+(?P<kime>[^,.;]+)|\b(?:hand|giv|offer|lend|pass)\w*\s+(?P<kime2>(?:the\s+)?[^,.;]+?)\s+(?:{giysi})(?=[\s,.;]|$)"


def _giysi_sozu(tarif: str, ad: str) -> str:
    """Giysinin tarifteki adı, en yakın iki niteliğiyle: "a long navy coat" -> "long navy coat"."""
    m = re.search(rf"\b((?:(?!(?:an?|the|his|her|its|and|with|in|over|under|wearing|wears|of|one|single|long,)\b)[\w'’-]+\s+){{0,3}}){ad}\b", tarif, re.I)
    return f"{m[1] if m else ''}{ad}".strip()


def _alan(ozel: str, ad: str, veren: str, kisiler: dict[str, str]) -> str:
    """Bu sahnede veren'in giysisini alan kişinin adı; kimse almadıysa ya da kim olduğu belli değilse boş."""
    otekiler = [x for x in kisiler if x != veren]
    giysi = rf"it|them|(?:the|his|her|its)\s+(?:own\s+)?(?:[\w-]+\s+){{0,4}}?{ad}"
    for kalip in (_VERIR, _UZATIR):
        for m in re.finditer(kalip.format(giysi=giysi), ozel, re.I):
            kime = next(x for x in m.groupdict().values() if x)
            anilan = [x for x in otekiler if re.search(rf"\b{x}\b", kime, re.I)]
            if len(anilan) == 1:
                return anilan[0]
            if len(otekiler) == 1 and re.match(r"(?:him|her|them)\b(?!\s+(?:own\s+)?(?:knees?|lap|arms?|bed|chair|desk|table|horse|bike)\b)", kime, re.I):
                return otekiler[0]
    return ""


def _ustunde(ozel: str, ad: str, veren: str, kisiler: dict[str, str]) -> bool:
    """Sahne giysiyi yine sahibinin üstünde anlatıyor mu: "He buttons his coat", "his cap low over his eyes", "the guard's coat"."""
    for c in _cumleler(ozel):
        if not re.search(rf"\b(?:(?:his|her|its)\s+(?:own\s+)?|{veren}(?:'s|’s)\s+)(?:[\w-]+\s+){{0,4}}?{ad}\b", c, re.I):
            continue
        ozne = next((x for x in kisiler if re.match(rf"(?:(?:the|an?)\s+)?(?:[\w-]+\s+){{0,3}}?{x}\b", c, re.I)), "")
        if ozne in ("", veren):
            return True
    return False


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
    """Bütün senaryonun metni (sahneler " ||| " ile ayrık), giysi değişimleri sonraki sahnelere taşınmış. İkinci kez çağrılınca bir şey değişmez."""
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
            if (sahibi, x) in burada:
                continue
            if sahibi in kisiler and _ustunde(o, x, sahibi, kisiler):
                del cikan[sahibi, x]
                continue
            if ayrinti:
                continue
            if sahibi in kisiler:
                sahneler[i] = _ekle(sahneler[i], son, f"The {sahibi} is without the {x}.")
            if alan in kisiler and not re.search(rf"\b{x}\b", kisiler[alan], re.I):
                kalip = GIYDI[not re.fullmatch(_BASLIK_ADI, x, re.I)]
                sahneler[i] = _ekle(sahneler[i], son, kalip.format(giysi=sozu[sahibi, x], kim=alan))
        for sahibi, x in burada:
            if _elinde(o, x):             # göğsüne bastırdığı, salladığı şapkayı sonra yine takar
                cikan.pop((sahibi, x), None)
            else:
                cikan[sahibi, x] = _alan(o, x, sahibi, kisiler)
                sozu[sahibi, x] = _giysi_sozu(kisiler[sahibi], x)
    return " ||| ".join(sahneler)

