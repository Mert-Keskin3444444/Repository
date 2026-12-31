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
    (rf"\b({_ARKA}) (?:melts?|dissolves?|fades?|falls?|turns?|blurs?) (?:away )?into {_HAFIF}(?:bokeh|blur)\b", r"\1 in sharp focus"),
    (rf"\b{_HAFIF}(?:shallow|narrow|thin|razor[- ]thin|tilt[- ]shift|limited|selective)[ -]+(?:cinematic )?(?:depth[- ]of[- ]field|dof)\b", DERIN),
    (r"\bbokeh (?=(?:lights?|lamps?|circles?|orbs?)\b)", ""),
    (rf"\b{_HAFIF}(?:background )?bokeh(?: (?:background|effect))?\b", DERIN),
    (r"\btilt[- ]shift(?: (?:effect|blur|look|lens))?\b", DERIN),
    (r"\b(?:soft|shallow|selective)[ -]focus\b", "sharp focus"),
    (r"\b(?:rack|pull)[ -]focus\b", "push-in"),
    (rf"\b{_HAFIF}motion[ -]blur\b", "crisp movement"),
    (rf"\b({_ARKA}) (?:is |are |falls? |goes |melts? |dissolves? |fades? |remains? |stays? |sits? |looks? |appears? |rests? |kept |in(?:to)? |an? |out )*{_ZARF}(?:soft )?(?:{_BULANIK}|blurs?|(?<=in )focus)\b", r"\1 in sharp focus"),
    # "The background remains dark and out of focus" bulanık kalıyordu, "The barn remains out of focus" yarım cümle oluyordu ("The barn remains.", 31 Aralık)
    (rf"\b({_ARKA} (?:[\w-]+ ){{1,3}}?[\w-]+),? and {_ZARF}{_BULANIK}(?=\s*[,.;]|\s+(?:behind|beyond|as|while|in)\b|\s*$)", r"\1"),
    (rf"(?<!vision )(?<!sight )(?<!eyes )(?<!view )\b((?:remain|stay)(?:s|ing)?) {_ZARF}{_BULANIK}(?=\s*[,.;]| (?:in|at|behind|beyond|as|while)\b)", r"\1 in sharp focus"),
    (rf"\b{_ZARF}{_BULANIK} ({_ARKA})\b", r"sharp \1"),
    # "over the girl's blurred shoulder", "A blurred coil of rope": sıfat düşer, eşya kalır. "Her vision is blurred" olaydır, dokunulmaz.
    (rf"\ban? {_ZARF}{_BULANIK} (?=[aeiou])", "an "),
    (rf"\ban? {_ZARF}{_BULANIK} (?=\w)", "a "),
    (rf"(\b(?:the|his|her|their|its|some|of|\w+['’]s) ){_ZARF}{_BULANIK} (?=\w)", r"\1"),
    # Yazara "önde bulanık tek bir şey" dendiği için "A stalagmite stands blurred in front" yazılıyor: şey önde kalır, buğusu gider.
    (rf"(?<!vision )(?<!sight )(?<!eyes )(?<!view )\b({_DURUR}) {_ZARF}{_BULANIK}(?= (?:in|at|near|across|along|behind|beyond|beside|against|close|over|on)\b|\s*[,.;])", r"\1"),
    # Cümle başındaki "Blurred ripples cross the near foreground". "Blurred by tears, her eyes ..." olaydır.
    (rf"(?:(?<=^)|(?<=[.!?] )){_BULANIK} (?!(?:by|with|and|in|from|behind|beyond|but|at)\b)(\w)", r"\1"),
    (rf"\b(is|are) {_ZARF}{_BULANIK} (?=(?:behind|beyond|in the (?:back|fore)ground)\b)", r"\1 in sharp focus "),
)]


def netlestir(metin: str) -> str:
    """Metindeki bulanıklık isteyen sözler net görüntüye çevrilmiş hâli; böyle söz yoksa metnin kendisi."""
    for aranan, yeni in _KURAL:
        metin = aranan.sub(lambda m, y=yeni: (s := m.expand(y))[:1].upper() + s[1:] if m[0][:1].isupper() else m.expand(y), metin)
    return metin


# "Rings spread on the water around him": fokun çevresine altı metal halka çizildi (29 Aralık). Su yüzündeki halka dalgacık diye yazılır; demir, duman,
# yüzük ya da sirk halkasına dokunulmaz.
_SU_YUZU = re.compile(r"\b(?:water|pond|pool|puddles?|lake|river|stream|canal|sea|bay|harbou?r|lagoon|basin|fountain|well|bath(?:tub)?|bucket|surface|honey|milk|coffee|tea|soup)\b", re.I)
_HALKA_SIFATI = r"(?:(?:small|tiny|little|slow|wide|soft|gentle|perfect|faint|silent|round|quick|fine|bright|dark|widening|spreading|expanding|growing|concentric),?\s+)"
_BASKA_HALKA = r"(?<!\biron )(?<!\bmetal )(?<!\bsteel )(?<!\bbrass )(?<!\bgold )(?<!\bgolden )(?<!\bsilver )(?<!\bsmoke )(?<!\brubber )(?<!\bplastic )(?<!\bwooden )(?<!\brope )(?<!\bswim )(?<!\bwedding )(?<!\bkey )(?<!\bboxing )(?<!\bcircus )(?<!\brusty )(?<!\brusted )"
_YAYILIR = r"(?:\w+ly\s+|now\s+)?(?:spread|widen|expand|ripple|race|roll|travel|glide|grow|drift|run|chase|fan|form|tremble|shiver|appear|break|pulse)"
_HALKA = tuple((re.compile(aranan, re.I), yeni) for aranan, yeni in (
    (r"\brings\s+of\s+(?:water|ripples)\b", "ripples"),
    (rf"{_BASKA_HALKA}\brings(?=\s+{_YAYILIR}(?:ing)?\b)", "ripples"),
    (rf"{_BASKA_HALKA}\bring(?=\s+(?:\w+ly\s+)?(?:spreads|widens|expands|ripples)\b)", "ripple"),
    (rf"(\bin\s+{_HALKA_SIFATI}{{0,3}})rings\b", r"\1ripples"),
    (r"(\b(?:widening|spreading|expanding|concentric)\s+)rings\b", r"\1ripples"),
    (rf"(\b(?:throws?|sends?|makes?|leaves?|draws?|push(?:es)?|casts?)\s+(?:out\s+)?{_HALKA_SIFATI}{{1,3}})rings(?=\s+(?:across|over|on|through|against|outward|out|around|in|into)\b)", r"\1ripples"),
))


def su_halkasi(metin: str) -> str:
    """"Rings spread on the water" -> "Ripples spread on the water": cümlede su ya da başka bir sıvı yoksa metin aynen döner."""
    def yaz(m: re.Match) -> str:
        cumle = m[0]
        if not re.search(r"\brings?\b", cumle, re.I) or not _SU_YUZU.search(cumle):
            return cumle
        for aranan, yeni in _HALKA:
            cumle = aranan.sub(lambda x, y=yeni: (s := x.expand(y))[:1].upper() + s[1:] if x[0][:1].isupper() else x.expand(y), cumle)
        return cumle
    return re.sub(r"[^.!?|]+", yaz, metin)


# "The camel tracks, a faint line of moist footprints" beş parmaklı insan ayağı, "wolf tracks, a line of footprints" ayakkabı izi çizdirdi (29 Aralık, aynı tohum).
# "Wolf paw prints" gerçek pati izi, "camel hoofprints" hiç değilse hayvan izi verdi. "The wolf tracks the scent" izlemektir; kişinin kendi izi kalır.
_IZLI = {"paw prints": "wolf|fox|dog|puppy|cat|kitten|lion|lioness|tiger|leopard|cheetah|jaguar|panther|lynx|bear|cub|coyote|jackal|hyena|badger|otter|raccoon|husky",
         "hoofprints": "camel|dromedary|horse|pony|mare|stallion|foal|donkey|mule|deer|stag|doe|fawn|elk|moose|reindeer|goat|sheep|ram|lamb|cow|bull|ox|buffalo|bison|boar|pig|zebra|antelope|gazelle|giraffe"}
_IZ_ADI = r"(?:(?:foot|paw|hoof)[- ]?prints?|tracks|prints)\b(?!\s+(?:the|an?|it|him|her|them|its|his|their|down)\b)"
_IZ_SIFATI = r"(?:leaves|leaving|left|fresh|deep|faint|moist|wet|damp|dark|small|large|big|tiny|muddy|old|clear|single|round|half-buried)"
_HAYVAN_IZI = tuple((ad, re.compile(rf"\b((?:{tur})(?:s|e?s?['’]s?|s['’])?\s+(?:{_IZ_SIFATI}\s+){{0,3}}){_IZ_ADI}|\b{_IZ_ADI}(\s+(?:of|left by|made by)\s+(?:the|an?|two|three|several)?\s*(?:[\w-]+\s+){{0,2}}?(?:{tur})s?\b)", re.I))
                    for ad, tur in _IZLI.items())
_KISININ_IZI = re.compile(r"\b(?:his|her|their|my|human|boot|shoe|bare|child['’]s|man['’]s|woman['’]s|train|railway|tram|tire|tyre|wheel|sled|car)\s+(?:own\s+)?(?:foot[- ]?prints?|tracks|prints)\b", re.I)


def hayvan_izi(metin: str) -> str:
    """"The wolf tracks, a line of footprints" -> "The wolf paw prints, a line of paw prints"; metinde başka birinin izi de varsa yalnız adı yazan iz değişir."""
    for ad, kalip in _HAYVAN_IZI:
        if kalip.search(metin):
            metin = kalip.sub(lambda m, a=ad: f"{m[1]}{a}" if m[1] else f"{a}{m[2]}", metin)
            if not _KISININ_IZI.search(metin):
                metin = re.sub(r"\bfoot[- ]?prints?\b|(?<=\bthe )tracks\b(?!\s+(?:the|an?|it|him|her|them|its|his|their|down)\b)", ad, metin, flags=re.I)
            return metin
    return metin


# Susuz Göçebe (29 Aralık, 8j963kz3): "a weathered nomad in his late thirties, lean and sun-scorched, sun-bleached hair" ak saçlı ve altmışını geçkin çizildi, bütün film
# öyle çıktı. Aynı tohumda yalnız saç değişince elli sekiz, yalnız yüz değişince kır saçlı kaldı; ikisi birden değişince yaşında çizildi. Elliye varmamış kişide yıpranmış
# yüz "suntanned", rengi yazmayan güneşten ağarmış saç "light brown" olur. Giysinin ve eşyanın yıpranması ("weathered boots") kalır.
_ELLIDEN_GENC = re.compile(
    r"\bin (?:his|her|their) (?:(?:early|mid|late)[- ])?(?:teens|twenties|thirties|forties|[1-4]0s)\b|\b(?:of|aged)\s+(?:1[3-9]|[2-4]\d|(?:twenty|thirty|forty)(?:-\w+)?)"
    r"(?=\s*(?:[,;.]|$)|\s+(?:with|in|wearing|who|whose|and|from)\b)|\b(?:(?:twenty|thirty|forty)(?:-\w+)?|1[3-9]|[2-4]\d)[- ]years?[- ]old\b", re.I)
_YIPRANMIS = r"(?:weathered|weather-?(?:beaten|worn)|sun-?(?:scorched|baked|beaten|burnt|burned|weathered)|leathery|craggy)"
_YUZDE = r"(?:skin|faces?|features|complexion|cheeks?|brows?|forehead|tone|jaw|look)"
# "A weathered nomad in his late thirties", "A weathered desert guide, 45 years old". "A weathered boat carries a boy of fourteen" teknenindir.
_YIPRANMIS_KISI = re.compile(rf"^(\W*)(an?)\s+{_YIPRANMIS}\s+(?=((?:[\w-]+\s+){{0,4}}?[\w-]+)(?:,|\s+(?:in\s+(?:his|her|their)|of|aged|with|who|wearing)\b))", re.I)
_YAS_KURAL = tuple((re.compile(aranan, re.I), yeni) for aranan, yeni in (
    # "a lean, weathered man of forty"
    (rf",\s+{_YIPRANMIS}(?=\s+(?:[\w-]+\s+){{1,3}}?(?:in\s+(?:his|her|their)|of|aged)\s)", ""),
    (rf",?\s+{_YIPRANMIS}(?=\s+(?:build|physique|frame|body|figure)\b)", ""),
    (rf"\b{_YIPRANMIS}(?=\s+(?:[\w-]+,?\s+){{0,2}}?{_YUZDE}\b)", "suntanned"),
    (rf"(?<=\band ){_YIPRANMIS}(?=\s*(?:[,;.]|$)|\s+(?:with|from|by)\b)", "suntanned"),
    (rf"(?<=, ){_YIPRANMIS}(?=\s*(?:[,;.]|$)|\s+and\s+[\w-]+\s*(?:[,;.]|$))", "suntanned"),
    (r"\bsun-?(?:bleached|lightened|whitened)(?=\s+(?:(?:long|short|shaggy|messy|tousled|wavy|curly|straight|thick|thin|matted|unkempt|tangled|shoulder-length),?\s+){0,2}hair\b)", "light brown"),
    (r"\bhair\s+(?:bleached|lightened|whitened)\s+by\s+(?:the\s+)?(?:[\w-]+\s+)?sun\b", "light brown hair"),
))


def genc_yuz(metin: str) -> str:
    """Yaşı elliden küçük yazılan kişinin tarif cümlesinden onu yaşlı çizdiren sözleri çıkarır; başka cümlelere dokunmaz."""
    def yaz(m: re.Match) -> str:
        cumle = m[0]
        if not _ELLIDEN_GENC.search(cumle):
            return cumle
        cumle = _YIPRANMIS_KISI.sub(lambda x: f"{x[1]}{x[2][0]}{'n' if x[3][0].lower() in 'aeiou' else ''} ", cumle)
        for aranan, yeni in _YAS_KURAL:
            cumle = aranan.sub(lambda x, y=yeni: (s := x.expand(y))[:1].upper() + s[1:] if x[0][:1].isupper() else x.expand(y), cumle)
        return cumle
    return re.sub(r"[^.!?|]+", yaz, metin)


# "Wearing a sand-colored, knee-length raincoat ... and ankle boots": tarifte pantolon yoktu, göçebe yağmurluğun altında çıplak bacakla çizildi, bütün film öyle
# çıktı (Susuz Göçebe, 29 Aralık). Boyu yazan montu giyip altına bir şey yazılmamış erkeğe düz koyu pantolon eklenir. Boyu yazmayan montta model pantolonu kendi çiziyor.
_BOYLU_MONT = re.compile(r"\b(?:knee|thigh|hip|calf|waist|mid-?(?:thigh|calf)|three-quarter)-length\s+(?:[\w-]+\s+){0,4}?(?:\w*coat|jacket|parka|cloak|cape|poncho|mackintosh|cardigan|shirt|vest|sweater)\b", re.I)
_ALTI_VAR = re.compile(r"\b(?:trousers|pants|jeans|leggings|tights|breeches|skirt|shorts|kilt|overalls|dungarees|jumpsuit|coveralls?|\w*suit|uniform|dress|gown|\w*robes?|kimono|tunic|cassock|habit|trunks|armou?r|pa?yjamas|pajamas|"
                       r"nightgown|nightshirt|caftan|kaftan|thobe|djellaba|toga|chaps|stockings|outfit|costume|loincloth|sarong|scrubs|waders|bare[- ]?(?:legs|legged|knees))\b", re.I)
_ERKEK_SOZU = re.compile(r"\b(?:his|he|(?!(?:\w*wo|hu|ger|ro|sha|talis|otto)m[ae]n)\w*m[ae]n|boy)\b", re.I)


def pantolonlu(metin: str) -> str:
    """"A nomad ..., his ..., wearing a knee-length raincoat and boots" -> "... wearing plain dark trousers, a knee-length raincoat and boots"."""
    def yaz(m: re.Match) -> str:
        c = m[0]
        giyer = re.search(r"\bwearing\s+(?=an?\b)", c)
        if not giyer or not _BOYLU_MONT.search(c, giyer.end()) or _ALTI_VAR.search(c) or not _ERKEK_SOZU.search(c[:giyer.start()]) or re.search(r"\b(?:her|she)\b", c, re.I):
            return c
        return f"{c[:giyer.end()]}plain dark trousers, {c[giyer.end():]}"
    return re.sub(r"[^.!?|]+", yaz, metin)


# "Plain dark trousers" ana karede koyu gri, yan portrede lacivert çizildi (Susuz Göçebe, 30 Aralık). Eski filmlerde rengi böyle açık kalan tek giysi alt giysiydi
# ("dark trousers", "dark wool trousers"): her karede aynı olsun diye koyu gri yazılır. Rengi ya da derisi yazan ("dark blue", "dark leather") olduğu gibi kalır.
_KOYU_ALT = re.compile(r"\bdark(?:-colou?red)?(?=,?\s+(?:(?:wool|wool+en|cotton|linen|canvas|corduroy|tweed|velvet|work|cargo|uniform|dress|suit|school|long|loose|baggy|wide|slim|narrow|straight|thick|"
                       r"thin|heavy|simple|plain|worn|old|patched|tailored|pleated|ankle-length|knee-length),?\s+){0,3}(?:trousers|pants|skirt)\b)", re.I)


def koyu_gri(metin: str) -> str:
    """"plain dark trousers" -> "plain dark grey trousers": rengi yazmayan koyu alt giysi sahneden sahneye renk değiştirmesin."""
    return _KOYU_ALT.sub(lambda m: f"{m[0][:4]} grey", metin)


# "A shallow basin of dry clay sits on the left": klein kenarı yuvarlak bir çanak çizdi, kart onu suyla doldurdu, susuz adamın yanında havuz durdu (Susuz Göçebe, 29 Aralık).
# "A shallow hollow of bare cracked clay" iki tohumun birinde yine suluydu; tabanı da yazılınca ikisinde de kuru bir çukur çıktı (30 Aralık). "He washes in a clay basin" leğendir, kalır.
_KURU = r"(?:dry|dried(?:[- ](?:up|out))?|parched|cracked|sun-?(?:baked|dried|cracked)|baked|barren|waterless)"
_CATLAK = r"(?:dried[- ](?:up|out)|parched|cracked|sun-?(?:baked|dried|cracked)|barren|waterless)"
_KIL = r"(?P<{}>clay|mud|earth|soil|silt|dirt)"
_CUKUR_SIFATI = r"(?:(?:shallow|wide|small|large|broad|deep|round|natural|old|ancient|empty|vast|low),?\s+)"
_KURU_CUKUR = re.compile(rf"\b(?P<art>an?|the|this|that|one)\s+(?:{_CUKUR_SIFATI}{{0,3}}(?:{_KURU},?\s+)?basin\s+of\s+(?:{_KURU}(?:,|\s+and)?\s+){{1,3}}{_KIL.format('a')}|"
                         rf"{_CUKUR_SIFATI}{{0,3}}(?:{_CATLAK},?\s+){{1,3}}{_CUKUR_SIFATI}{{0,2}}(?:{_KIL.format('b')}\s+)?basin(?!\s+of\b))\b", re.I)
_LEGEN = re.compile(r"\b(?:wash\w*|potter\w*|pottery|kitchen|bathroom|sinks?|taps?|faucets?|fountains?|porcelain|ceramic|towels?|shelf|table)\b", re.I)


def kuru_cukur(metin: str) -> str:
    """"A shallow basin of dry clay" -> "A dried-up hollow with a floor of flat, cracked bare clay"; öyle bir yer yoksa metnin kendisi."""
    if not _KURU_CUKUR.search(metin) or any(_LEGEN.search(c) for c in re.findall(r"[^.!?|]*\bbasin\b[^.!?|]*", metin, re.I)):
        return metin

    def yaz(m: re.Match) -> str:
        art = {"an": "a", "An": "A"}.get(m["art"], m["art"])
        return f"{art} dried-up hollow with a floor of flat, cracked bare {(m['a'] or m['b'] or 'clay').lower()}"
    return re.sub(r"\b(the|this|that|its) basin\b", r"\1 dried-up hollow", _KURU_CUKUR.sub(yaz, metin), flags=re.I)


# "A single brass lantern hanging unlit on its hook": 30 Aralık'ın H100 filminde (alz5c0g9) fener iki sahnede yandı. Camının karanlık olduğu yazılınca sönük
# çizildi. Yalnız camlı fener ve gaz lambası: kâğıt fenerin, masa lambasının, mumun camı yoktur.
_LAMBA = r"(?:lantern|(?:oil|kerosene|paraffin|gas|hurricane|storm|miner['’]s)\s+lamp)"
_CAMSIZ = r"(?!(?:[\w-]+,?\s+){0,4}?(?:paper|silk|rice|stone|pumpkin|led|electric|sky|floating|toy|street)\b)"
_SONUK_LAMBA = re.compile(
    rf"\b(?P<art>an?|one|the|his|her)\s+{_CAMSIZ}(?P<tek>(?:single|lone|solitary)\s+)?(?:(?P<once>unlit),?\s+)?"
    rf"(?P<sifat>(?:(?!(?:and|or|of|with|on|in|by|unlit|lit|dark|burning|glowing)\b)[\w-]+,?\s+){{0,4}}?)(?P<ad>{_LAMBA})\b(?!['’-])(?P<cam>\s+with\s+(?:(?!(?:and|on|in|hanging|unlit)\b)[\w-]+\s+){{1,4}}?glass\b)?"
    r"(?:(?P<durus>\s+(?:that\s+)?(?:hang|stand|sitt?|rest|ly|lie)(?:s|ing)?|\s+left)\s+(?P<sonra>unlit)\b)?", re.I)
_YANAR = (r"\b(?:light(?:s|ing)|ignit\w+|kindl\w+|strik\w+|relight\w*|turn\w*\s+on|switch\w*\s+on|flar\w+|glow\w*|burn\w*|blaz\w+|lit)\b[^.;]{0,40}\blamba\b(?![- ]?light)|"
          r"\blamba\b(?![- ]?light)[^.;]{0,40}\b(?:flares?|glow\w*|burn\w*|ignites?|catches|flicker\w*|shin\w+|blaz\w+|(?<!\bno )flame|lit|lights\s+it|lighting\s+it|comes?\s+(?:on|alive|to\s+life))\b")
_LAMBA_YANAR = re.compile(_YANAR.replace("lamba", r"(?:lanterns?|lamps?)") + r"|\bwick\b|\b(?:strikes?|striking|lights?|lighting)\s+(?:a|the|his|her)\s+match\b", re.I)


def sonuk_lamba(metin: str) -> str:
    """"A brass lantern hanging unlit" -> "a dark, unlit brass lantern with empty black glass and no flame hanging". Metin filmin bütünüdür: bir yerinde feneri yakan
    ya da yanan bir fener varsa hiçbir şey değişmez."""
    def yaz(m: re.Match) -> str:
        if not (m["once"] or m["sonra"]):
            return m[0]
        art = "A" if m["art"][0].isupper() else "a"
        art = m["art"] if m["art"].lower() not in ("a", "an") else art
        cam = f"{m['cam']} and no flame" if m["cam"] else " with empty black glass and no flame"
        return f"{art} {m['tek'] or ''}dark, unlit {m['sifat']}{m['ad']}{cam}{m['durus'] or ''}"
    return metin if _LAMBA_YANAR.search(metin) else _SONUK_LAMBA.sub(yaz, metin)


# Gömleğin "high collar"ı hiçbir karede dik çizilmedi: ana kare ve üç sahne devrik yaka verdi, klip metni "high" deyince yaka klip içinde büyüyüp yayıldı
# (30 Aralık, alz5c0g9, 4,6. saniye). Parkanın, montun, üniformanın dik yakası ve kravatlı eski gömlek kalır.
_GOMLEK_YAKASI = re.compile(r"\b((?:shirt|flannel|henley|polo)\s+with\s+(?:a|its)\s+)(?:(?:high|tall|raised|upturned|large|big),?\s+)+(?=collar\b)(?![^.]*\b(?:cravat|ruff|clerical|priest)\b)", re.I)


def gomlek_yakasi(metin: str) -> str:
    """"A wool shirt with a high collar" -> "a wool shirt with a small folded collar"."""
    return _GOMLEK_YAKASI.sub(r"\1small folded ", metin)


_TARIF_CUMLESI = re.compile(r"(?:^|\|\|\||\b(?:Second|Third)\s+character:|\bKey\s+object:)[^.!?|]*")


def virgullu(metin: str) -> str:
    """"..., short salt-and-pepper hair; long dark brown canvas coat, ...": tarifi virgülden bölen işlevler saçla montu tek parça sanıyordu, avcının el
    kırpığının metninden mont saçla birlikte düştü (31 Aralık, iki avcı provası). Kişinin ve eşyanın tarifinde noktalı virgül virgül olur; ardından "the pot
    lies on the left" gibi yeni bir cümle geliyorsa kalır."""
    return _TARIF_CUMLESI.sub(lambda m: re.sub(r"\s*;(?=\s+(?!(?:the|he|she|it|they|his|her|its|their)\b))", ",", m[0], flags=re.I), metin)


def cizilir(metin: str) -> str:
    """Sahne metni, modelin yanlış çizdiği sözler düzeltilmiş: su halkası, hayvanın izi, genç kişiyi yaşlandıran sözler, montun altı, alt giysinin rengi, kuru havuz,
    gömlek yakası, sönük fener, tarifteki noktalı virgül."""
    metin = sonuk_lamba(gomlek_yakasi(kuru_cukur(virgullu(metin))))
    return koyu_gri(pantolonlu(genc_yuz(hayvan_izi(su_halkasi(metin)))))
