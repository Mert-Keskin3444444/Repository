"""Sahne metinleri bulanıklık istemesin.

"Shallow depth of field" ve "the background softly blurred" hem ilk karenin hem klibin metnine giriyordu: Çakıl'ın (25 Aralık, 3fx2t8g5)
altı sahnesinin üçü bulanıklığı bizden istemişti. Bu sözler önden arkaya net görüntüye çevrilir. "No blur" gibi olumsuz söz geri teptiği
için yazılmaz. Dönüşüm her sahnede aynıdır: sahneleri ortak baş ve sondan ayıran kod bozulmaz, ikinci kez çalışınca bir şey değişmez."""
import re

DERIN = "deep focus from the foreground to the background"
_ZARF = r"(?:\w+ly )?"
_BULANIK = r"(?:blurred|blurry|defocuss?ed|out[- ]of[- ]focus)"
_ARKA = r"(?:back|fore)grounds?"
_DURUR = (r"(?:stand|l[iy]|sit|hang|slid|pass|drift|ris|loom|lean|rest|sweep|flash|float|swa?y|cross|curl|glow|streak|mov|remain|stay|frame)"
          r"(?:e?s|ing)?|hung|stood|sat|lay|slid|swung|swings?")
_HAFIF = r"(?:(?:an?|the|very|extremely|soft|creamy|warm|gentle|smooth|dreamy|cinematic|slight|slightly|subtle|natural|heavy|strong|realistic)[ -]+)*"
_KURAL = [(re.compile(aranan, re.I), yeni) for aranan, yeni in (
    (rf"\b{_HAFIF}(?:shallow|narrow|thin|razor[- ]thin|tilt[- ]shift|limited|selective)[ -]+(?:cinematic )?(?:depth[- ]of[- ]field|dof)\b", DERIN),
    (r"\bbokeh (?=(?:lights?|lamps?|circles?|orbs?)\b)", ""),
    (rf"\b{_HAFIF}(?:background )?bokeh(?: (?:background|effect))?\b", DERIN),
    (r"\btilt[- ]shift(?: (?:effect|blur|look|lens))?\b", DERIN),
    (r"\b(?:soft|shallow|selective)[ -]focus\b", "sharp focus"),
    (r"\b(?:rack|pull)[ -]focus\b", "push-in"),
    (rf"\b{_HAFIF}motion[ -]blur\b", "crisp movement"),
    (rf"\b({_ARKA}) (?:is |are |falls? |goes |melts? |dissolves? |fades? |in(?:to)? |an? |out )*{_ZARF}(?:soft )?(?:{_BULANIK}|blurs?|(?<=in )focus)\b", r"\1 in sharp focus"),
    (rf"\b{_ZARF}{_BULANIK} ({_ARKA})\b", r"sharp \1"),
    # "over the girl's blurred shoulder", "A blurred coil of rope": sıfat düşer, eşya kalır. "Her vision is blurred" olaydır, dokunulmaz.
    (rf"\ban? {_ZARF}{_BULANIK} (?=[aeiou])", "an "),
    (rf"\ban? {_ZARF}{_BULANIK} (?=\w)", "a "),
    (rf"(\b(?:the|his|her|their|its|some|of|\w+['’]s) ){_ZARF}{_BULANIK} (?=\w)", r"\1"),
    # Yazara "önde bulanık tek bir şey" dendiği için "A stalagmite stands blurred in front" yazılıyor: şey önde kalır, buğusu gider.
    (rf"\b({_DURUR}) {_ZARF}{_BULANIK}(?= (?:in|at|near|across|along|behind|beyond|beside|against|close|over|on)\b|\s*[,.;])", r"\1"),
    # Cümle başındaki "Blurred ripples cross the near foreground". "Blurred by tears, her eyes ..." olaydır.
    (rf"(?:(?<=^)|(?<=[.!?] )){_BULANIK} (?!(?:by|with|and|in|from|behind|beyond|but|at)\b)(\w)", r"\1"),
    (rf"\b(is|are) {_ZARF}{_BULANIK} (?=(?:behind|beyond|in the (?:back|fore)ground)\b)", r"\1 in sharp focus "),
)]


def netlestir(metin: str) -> str:
    """Metindeki bulanıklık isteyen sözler net görüntüye çevrilmiş hâli; böyle söz yoksa metnin kendisi."""
    for aranan, yeni in _KURAL:
        metin = aranan.sub(lambda m, y=yeni: (s := m.expand(y))[:1].upper() + s[1:] if m[0][:1].isupper() else m.expand(y), metin)
    return metin
