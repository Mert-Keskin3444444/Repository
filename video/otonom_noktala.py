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


def _parcala(cumle: str) -> str:
    son = re.search(r"[.!?]+$", cumle)
    sonuc = ""
    for p in (x.strip(" ,;") for x in cumle[:son.start() if son else None].split(";")):
        if sonuc and _YAN.match(p):                          # "; while the crowd watches" kendi başına cümle olmaz
            sonuc += f", {p}"
        elif p:
            p = _BAG.sub("", p, count=1) if sonuc else p
            sonuc += f"{'. ' if sonuc else ''}{p[:1].upper()}{p[1:]}"
    return sonuc + (son[0] if son else ".")


def noktala(prompt: str) -> str:
    """Sahneler " ||| " ile ayrılmış. Ayrılacak cümle yoksa metin olduğu gibi döner."""
    sahneler = [_cumleler(s) for s in prompt.split("|||")]
    yeni = [[_parcala(c) if i and ";" in c and not _TARIF.match(c) and not BASKA_YER.match(c) else c for i, c in enumerate(s)] for s in sahneler]
    return " ||| ".join(" ".join(s) for s in yeni) if yeni != sahneler else prompt
