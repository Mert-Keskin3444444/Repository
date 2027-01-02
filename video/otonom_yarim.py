"""Yapılmakta olan ana eşya, bitene kadar yarım çizilir.

2 Ocak 2027, 09:00 videosu: "He weaves the slender willow twigs together ... as he forms the tiny basket" sahnesinde adamın elinde kulpuna kadar bitmiş bir sepet vardı, adam
örmüyor, yalnız kulpuna dokunuyordu. Eşyanın görseli tarifinden bir kez çiziliyor, her sahneye o veriliyor. Yapıldığı sahnede tarifine yarım hâli eklenir, o sahneye
eşyanın yarım çizilmiş görseli gider. Yalnız tanınan eşya ve fiil; onarılan, zaten yarım anlatılan ya da belirsiz eşyada hiçbir şey değişmez.
"""
from __future__ import annotations

import re

from otonom_kareler import KAMERA, _adi, _cumleler, nesne_ayir, yerlere_ayir

_ORER, _SEPET_ORER = r"knits|knitting|crochets|crocheting", r"weaves|weaving|braids|braiding|plaits|plaiting|twists|twisting"
_OYAR, _DIKER = r"carves|carving|whittles|whittling|chisels|chiselling|chiseling", r"sews|sewing|stitches|stitching|embroiders|embroidering"
_DOVER, _YOGURUR = r"forges|forging|hammers|hammering", r"shapes|shaping|molds|moulds|molding|moulding|forms|forming"
_KURAR = r"builds|building|assembles|assembling|nails|nailing|glues|gluing|hammers|hammering|makes|making|constructs|constructing"
# (eşya, yapan fiil, yarım hâli)
_YAPIM = (
    (r"basket|hamper|creel", _SEPET_ORER, "still only half woven: a round woven base with a low uneven wall, many long loose twigs sticking straight up all around its open rim, no handle"),
    (r"scarf|sweater|jumper|cardigan|vest|socks?|mittens?|gloves?|blanket|shawl|bootees?|booties|baby shoes?|beanie|hat|cap", _ORER, "still only half knitted, hanging from two long knitting needles, the yarn running down to a ball"),
    (r"carpet|rug|kilim|tapestry", rf"{_SEPET_ORER}|knots|knotting", "still only half woven, its upper part bare stretched threads on the loom"),
    (r"statue|bust|sculpture|gargoyle|column", _OYAR, "still only half carved, its lower part a rough raw block of stone"),
    (r"spoon|figurine|figure|statuette|horse|bird|duck|owl|bear|cat|dog|angel|boat|top|bowl|cane|staff|puppet|marionette|doll|flute|mask|toy", _OYAR, "still only half carved, one half of it a rough raw piece of wood with fresh knife cuts"),
    (r"sword|knife|dagger|blade|horseshoe|axe|ax|ploughshare|plowshare", _DOVER, "still only half forged: a glowing orange bar of hot metal, only roughly in its shape"),
    (r"vase|jug|bowl|pot|pitcher|cup|mug|jar|plate", _YOGURUR, "still only half shaped: wet dark clay, low and uneven, no glaze, no handle"),
    (r"dress|gown|coat|cloak|quilt|shirt|jacket|suit|vest|doll|flag|banner|sail|costume|curtain|tent", _DIKER, "still only half sewn, one side open and held with pins, long loose threads hanging from it"),
    (r"boat|ship|canoe|rowboat|longship|raft", _KURAR, "still only half built, its curved ribs bare, planks on only one side"),
    (r"kite|lantern", rf"{_KURAR}|folds|folding", "still only half finished, its thin bamboo frame bare on one side, paper glued only on the other"),
    (r"birdhouse|dollhouse|chair|stool|table|cradle|shelf|cabinet|glider|sled|sleigh|cart|wagon|doghouse|ladder|bench", _KURAR, "still only half built of raw unpainted boards, one side of it missing"),
    (r"necklace|bracelet|garland|wreath|rosary", rf"{_SEPET_ORER}|strings|stringing|threads|threading", "still only half finished, its open end loose"),
    (r"painting|portrait|canvas|mural", r"paints|painting", "still only half painted, one half of it bare"),
)
_YARIM = r"half-(?:finished|woven|knitted|knit|built|carved|sewn|made|painted|done|stitched|assembled|forged|shaped)|unfinished|incomplete"
_TAKAR = (r"ties|tying|tightens|tightening|pulls|pulling|tucks|tucking|sets|setting|places|placing|adds|adding|drives|driving|lays|laying|fixes|fixing|slides|sliding|slips|slipping|attaches|attaching|"
          r"fastens|fastening|pins|pinning|cuts|cutting|snips|snipping|presses|pressing|makes|making")
_BITTI = re.compile(r"(?<!-)\b(?:finish(?:es|ed|ing)|completes|completed|completing)\b|\b(?:is|looks|stands|lies)\s+(?:now\s+|finally\s+|at\s+last\s+)?(?:complete|whole|done|ready)\b|"
                    r"\b(?:bites|biting|snips|snipping|cuts|cutting)\s+(?:off\s+)?the\s+(?:last\s+)?(?:loose\s+)?(?:thread|yarn)\b", re.I)
_BITMEDI = re.compile(r"\b(?:not|never|almost|nearly|before|until|n['’]t|without)\b(?:\s+[\w-]+){0,4}\s+(?:finish|complete|ready|done)", re.I)
_MALZEME = r"wool|yarn|clay|steel|threads?|twigs?|willow|wicker|reeds?|straw|cane|branches|strips|silk|linen|cotton|boards?|planks?|beads?|wood|stone|marble|flowers|leaves|rushes|raffia|knots|stitches|rows?"
_BOZUK = re.compile(r"\b(?:broken|torn|ripped|cracked|missing|mended|repaired|old|ancient|antique|heirloom|one|unravell?ed|worn|frayed\s+and|faded)\b", re.I)


_AHSAP = re.compile(r"\b(?:wood|wooden|driftwood|oak|olive|walnut|pine|linden|lime|birch|cedar|maple|beech|ebony|hardwood)\b", re.I)
_KIL = re.compile(r"\b(?:clay|ceramic|earthenware|terracotta|stoneware|porcelain|pottery|unglazed|glazed)\b", re.I)
_TAS = re.compile(r"\b(?:stone|marble|granite|limestone|sandstone|basalt|alabaster|travertine)\b", re.I)
_SIFAT = r"(?:(?!(?:an?|the|his|her|their|its|to|on|onto|in|into|with|from|of|for|at|by|over|under|around|near|beside|and|torn|ripped|broken|loose|cracked)\b)[\w-]+,?\s+){0,3}?"


def _yapimi(tarif: str, sahneler: str) -> tuple[str, str] | None:
    """Eşyanın (yapan fiili, yarım hâli). Oyulan ve yoğrulan eşya ancak malzemesi yazılıysa: camdan at oyulmaz. Aynı eşya dikilir de örülür de (yelek): sahnede geçen fiil seçer."""
    ad, olur = _adi(tarif), []
    for neler, fiil, hal in _YAPIM:
        madde = None if fiil not in (_OYAR, _YOGURUR) else _KIL if fiil == _YOGURUR else _TAS if "stone" in hal else _AHSAP
        if re.search(rf"(?:^|\s)(?:{neler})$", ad, re.I) and (not madde or madde.search(tarif)):
            olur.append((fiil, hal))
    return next((x for x in olur if re.search(rf"\b(?:{x[0]})\b|\bhalf-{x[1].split()[3].strip(',:')}\b", sahneler, re.I)), olur[0] if len(olur) == 1 else None)


def _yapiliyor(cumleler: list[str], ad: str, fiil: str) -> bool:
    """Sahnede eşya yapılıyor mu: "weaves the basket", "carves the face of the puppet", "weaves the twigs together as he forms the tiny basket", "the basket's shape taking form".
    "Sews a button onto the coat", "sews the torn sleeve of the coat" ve "weaves a flower into the basket" değil."""
    e, sahip = re.escape(ad.split()[-1]), r"(?:the|an?|his|her|their|another)"
    yapar = re.compile(rf"\b(?:{fiil})\s+(?:(?:together|out)\s+)?{sahip}\s+{_SIFAT}(?:of\s+{sahip}\s+{_SIFAT})?{e}\b(?!['’-]|\s+(?:shut|closed|to|onto|back|together\s+again)\b)|"
                       rf"\b(?:{fiil})\b[^.;]*\b(?:form(?:s|ing)|mak(?:es|ing)|shap(?:es|ing)|build(?:s|ing)|creat(?:es|ing))\s+{sahip}\s+{_SIFAT}{e}\b|"
                       rf"\b(?:{fiil})\b[^.;]*\binto\s+an?\s+{_SIFAT}{e}\b", re.I)
    belirir = re.compile(rf"\b{e}(?:['’]s)?\s+(?:(?:shape|form)\s+)?(?:(?:is|begins|starts)\s+)?(?:slowly\s+)?(?:to\s+take|takes?|taking)\s+(?:shape|form)\b|"
                         rf"\b{e}\s+(?:slowly\s+)?grows\s+(?:under|in|between|beneath)\s+(?:his|her|their)\s+(?:hands|fingers)\b", re.I)
    surer = re.compile(rf"\b(?:{fiil})\s+(?:(?:on|faster|slowly|quickly|silently|steadily|patiently|all\s+(?:night|day)|until|by\s+(?:candle|lamp|fire)\w*|in\s+silence|row|stitch|twig)\b|"
                       rf"(?:(?:the|another|one\s+more|more|a\s+new)\s+)?(?:[\w-]+\s+){{0,2}}?(?:{_MALZEME})\b(?!\s+(?:through|into|onto|to)\s+(?:the|his|her)\s+(?!loom|needles?|warp|rim|frame)))|"
                       rf"\bkeeps\s+(?:{fiil})\b|\b(?:he|she|they|and|keeps|continues|hands)\s+(?:{fiil})[.!]?$"
                       + (rf"|\b(?:he|she|they|and|the\s+[\w-]+)\s+(?:\w+ly\s+)?(?:{fiil})(?=,|\s+(?:by|in|near|beside|under|at|while|as|with|through)\b)" if fiil in (_ORER, _SEPET_ORER, _OYAR, _DIKER) else ""), re.I)
    return any(yapar.search(c) or surer.search(c) for c in cumleler) or any(belirir.search(c) for c in cumleler) and any(re.search(rf"\b(?:{fiil})\b", c, re.I) for c in cumleler)


def _bitiyor(cumleler: list[str], ad: str, fiil: str) -> bool:
    """Eşya bu sahnede bitiyor mu: "tightening the final knot", "sews the last pearl onto the dress", "hangs the finished basket". "The last thread breaks" değil."""
    son = re.compile(rf"\b(?:{fiil}|{_TAKAR})\s+(?:in\s+|on\s+)?(?:the|his|her|one|a)\s+(?:very\s+)?(?:final|last)\s+[a-z]", re.I)
    return any((son.search(c) or _BITTI.search(c)) and not _BITMEDI.search(c) for c in cumleler)


def _yarisi_silinmis(tarif: str) -> str:
    """Tarifin bitmiş hâli: "a half-finished willow basket with long loose ends." -> "a willow basket."."""
    geri = re.sub(r",?\s+with\s+(?:(?:long|many|a\s+few|some|several)\s+)*(?:loose|unfinished|bare)\s+[\w-]+(?:\s+(?:at|on|along|around)\s+[^,.;]*)?(?=[,.;]|\s+and\b|$)", "", tarif, flags=re.I)
    geri = re.sub(rf"\b(an?)\s+((?:[\w-]+,?\s+){{0,3}}?)(?:{_YARIM}),?\s+(?=[a-z])", lambda m: f"{m[1]} {m[2]}", geri, count=1, flags=re.I)
    return re.sub(r"(?<=,\s)an?\s+(?=[a-z])", lambda m: "an " if re.match(r"[aeiou](?!ni|se)", geri[m.end():], re.I) else "a ", geri, count=1)


def _kulpsuz(tarif: str) -> str:
    return re.sub(r",?\s+with\s+(?:an?|two|its)\s+(?:[a-z]+\s+){0,2}?handles?\b(?=[,.;]|$)", "", tarif, flags=re.I).rstrip(" .")


def yarim_hafizasi(prompt: str, aralar: list[tuple[int, str]] | None = None) -> tuple[str, list[tuple[int, str]]]:
    """(senaryo metni, ara planlar): ana eşyanın tarifi yapıldığı sahnelerde yarım hâli, bitirildiği sahnede ve sonrasında bitmiş hâli. İkinci çağrıda bir şey değişmez."""
    aralar = list(aralar or [])
    sahneler = [s.strip() for s in prompt.split("|||") if s.strip()]
    sade, yazili = nesne_ayir(sahneler)
    ham = [re.sub(r",\s+still only half .*", ".", t, flags=re.S) for t in yazili]         # yeniden çizilen sahnenin ham metni, ötekiler çoktan işlenmişken gelir
    bastan = any(re.search(rf"\b(?:{_YARIM})\b", t, re.I) for t in ham)
    tamlar = {_yarisi_silinmis(t) for t in ham if t}
    if len(sahneler) < 2 or len({_kulpsuz(t) for t in tamlar}) != 1:
        return prompt, aralar
    tam = max(tamlar, key=len)
    ad = _adi(tam).lower()
    if not (yapim := _yapimi(tam, prompt)) or _BOZUK.search(tam):
        return prompt, aralar
    (fiil, hal), e = yapim, re.escape(ad.split()[-1])
    yarim, yarim_adi = f"{_kulpsuz(tam)}, {hal}.", re.compile(rf"\b(?:{_YARIM})\s+(?=(?:[\w-]+\s+){{0,2}}?{e}\b)", re.I)
    yeni, haller, bitti = [], [], False
    for s, o, t in zip(sahneler, yerlere_ayir(sade)[2], yazili):
        cumleler = [c for c in _cumleler(o) if not KAMERA.search(c)]
        bitti = bitti or _bitiyor(cumleler, ad, fiil)
        simdi = not bitti and (bastan or "still only half" in t or _yapiliyor(cumleler, ad, fiil) or any(yarim_adi.search(c) for c in cumleler))
        haller.append(yarim if simdi else tam)
        if t:
            s = s.replace(f" {t}", f" {haller[-1]}")
        yeni.append(s.replace(o, yarim_adi.sub("", o)) if bitti and o and yarim_adi.search(o) else s)
    if yarim not in haller:
        return prompt, aralar
    aralar = [(no, next((p.replace(f" {t}", f" {haller[no]}") for t in {*yazili, *ham, tam, yarim} if t and f" {t}" in p), p) if no < len(haller) else p) for no, p in aralar]
    return (prompt if yeni == sahneler else " ||| ".join(yeni)), aralar
