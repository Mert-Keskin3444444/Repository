"""Senaryonun noktalı virgülle bağladığı cümleleri ayırır; kare, klip, denetçi ve ses aynı metni okur.

31 Aralık 2026, bvjcs0b9 (21:00 videosu): yazar bütün olayı noktalı virgülle bağladı ("He shoves the boat forward, ...; his face tightens, eyes fixed on the distant
shore; ...; three-quarter front tracking shot showing the whole face, handheld; ..."). Pod metni nokta, ünlem ve soru işaretinden böler: olay tek cümle oldu, içinde
"shot" geçtiği için kamera cümlesi sayıldı; bakışı, yüzün yönünü, kadrajı ve eldeki işi okuyan hiçbir kural çalışmadı. Çocuk iki sahnede kameraya baktı.

Kahramanın (ilk cümle), ikinci kişinin ve eşyanın tarifinde işaret kalır ("worn leather boots; a single crimson sash"): parçalanırsa kişinin işareti yer sanılır.
"""
from __future__ import annotations

import re

from otonom_kareler import BASKA_YER, _cumleler

_TARIF = re.compile(r"\s*(?:(?:Second|Third|Fourth|Another|Main)\s+character|Key\s+object)\s*:", re.I)
_BAG = re.compile(r"^(?:and|then|but|so)(?:\s+then)?\s+", re.I)
_YAN = re.compile(r"(?:while|as|when|with|until|because|which|that|or|like)\b", re.I)

# "He pushes the door; steps inside": öznesiz parça öznesini önceki parçadan alır, yoksa kimin işi olduğu okunmaz
_OZNE = re.compile(r"^(He|She|They|It|The(?:\s+[\w'’-]+){1,3}?)\s+(?:\w+ly\s+)?[a-z]+s\b")
_OZNESIZ = re.compile(r"^(?:\w+ly\s+)?(?:steps|leans|turns|pulls|pushes|grabs|grips|lifts|reaches|kneels|runs|walks|looks|stares|gazes|picks|sets|places|holds|drops|opens|closes|climbs|jumps|leaps|bends|crouches|presses|"
                      r"strikes|throws|takes|puts|wipes|ties|raises|lowers|rises|stands|sits|smiles|nods|breathes|stops|starts|begins|rushes|stumbles|slides|hauls|drags|shoves|heaves|tugs|swings|catches|clutches|"
                      r"squeezes|tightens|loosens|cuts|digs|pours|lights|carries|hurries|ducks|spins|glances|peers|listens|exhales|inhales|gasps|shouts|whispers|laughs|cries)\b"
                      r"(?=\s*(?:$|,)|\s+(?:and|the|an?|his|her|its|their|it|him|them|one|two|both|in(?:to|side)?|out|up|on(?:to)?|over|off|down|away|back|a?round|against|at|to(?:ward)?s?|through|across|along|past|under|beside|behind|"
                      r"from|for|with|still|again|\w+ly|open|shut|closer|forward|harder|hard)\b)", re.I)


def _parcala(cumle: str) -> str:
    son = re.search(r"[.!?]+$", cumle)
    sonuc, ozne = "", ""
    for p in (x.strip(" ,;") for x in cumle[:son.start() if son else None].split(";")):
        if sonuc and _YAN.match(p):                          # "; while the crowd watches" kendi başına cümle olmaz
            sonuc += f", {p}"
        elif p:
            p = _BAG.sub("", p, count=1) if sonuc else p
            if ozne and ozne != "They" and _OZNESIZ.match(p):
                p = f"{ozne} {p[:1].lower()}{p[1:]}"
            ozne = m[1] if (m := _OZNE.match(f"{p[:1].upper()}{p[1:]}")) else ""
            sonuc += f"{'. ' if sonuc else ''}{p[:1].upper()}{p[1:]}"
    return sonuc + (son[0] if son else ".")


def noktala(prompt: str) -> str:
    """Sahneler " ||| " ile ayrılmış. Ayrılacak cümle yoksa metin olduğu gibi döner."""
    sahneler = [_cumleler(s) for s in prompt.split("|||")]
    yeni = [[_parcala(c) if i and ";" in c and not _TARIF.match(c) and not BASKA_YER.match(c) else c for i, c in enumerate(s)] for s in sahneler]
    return " ||| ".join(" ".join(s) for s in yeni) if yeni != sahneler else prompt
