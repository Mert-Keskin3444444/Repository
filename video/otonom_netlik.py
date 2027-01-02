"""Sahne metinleri bulanıklık istemesin.

"Shallow depth of field" ve "the background softly blurred" hem ilk karenin hem klibin metnine giriyordu: Çakıl'ın (25 Aralık, 3fx2t8g5)
altı sahnesinin üçü bulanıklığı bizden istemişti. Bu sözler önden arkaya net görüntüye çevrilir. "No blur" gibi olumsuz söz geri teptiği
için yazılmaz. Dönüşüm her sahnede aynıdır: sahneleri ortak baş ve sondan ayıran kod bozulmaz, ikinci kez çalışınca bir şey değişmez."""
import re
from collections import Counter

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
    (rf"\b(is|are) {_ZARF}{_BULANIK} (?=(?:behind|beyond|in the (?:(?:back|fore)ground|(?:far |deep )?distance))\b)", r"\1 in sharp focus "),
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
    yeni = re.sub(r"[^.!?|]+", yaz, metin)
    # "Rings run across the water ... she holds still and watches the rings" (Pompeii, 227. tur): ikinci söz parmaktaki yüzük sanılıyordu
    return re.sub(r"\b(watch(?:es|ing)?|count(?:s|ing)?|looks?\s+at|stares?\s+at)\s+the\s+rings\b(?!\s+on\b)", r"\1 the ripples", yeni) if yeni != metin else yeni


# "The camel tracks, a faint line of moist footprints" beş parmaklı insan ayağı, "wolf tracks, a line of footprints" ayakkabı izi çizdirdi (29 Aralık, aynı tohum).
# "Wolf paw prints" gerçek pati izi, "camel hoofprints" hiç değilse hayvan izi verdi. "The wolf tracks the scent" izlemektir; kişinin kendi izi kalır.
_IZLI = {"paw prints": "wolf|fox|dog|puppy|cat|kitten|lion|lioness|tiger|leopard|cheetah|jaguar|panther|lynx|bear|cub|coyote|jackal|hyena|badger|otter|raccoon|husky|bobcat|caracal|serval|ocelot|marten|marmot|wolverine|fennec",
         "hoofprints": "camel|dromedary|horse|pony|mare|stallion|foal|donkey|mule|deer|stag|doe|fawn|elk|moose|reindeer|goat|sheep|ram|lamb|cow|bull|ox|buffalo|bison|boar|pig|zebra|antelope|gazelle|"
                       "giraffe|ibex|chamois|caribou|oryx|impala|kudu|wildebeest|warthog|okapi|tapir|llama|alpaca|vicuna|guanaco"}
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
_ALTI_VAR = re.compile(r"\b(?:trousers|pants|jeans|chinos|slacks|khakis|capris|knickers|knickerbockers|plus-fours|dungarees|joggers|sweatpants|bottoms|leggings|tights|breeches|"
                       r"skirt|shorts|kilt|overalls|dungarees|jumpsuit|coveralls?|\w*suit|uniform|tuxedo|fatigues|saree?|hanbok|qipao|cheongsam|abaya|romper|leotard|tutu|dress|gown|\w*robes?|kimono|tunic|cassock|"
                       r"habit|trunks|armou?r|deel|chiton|pa?yjamas|pajamas|"
                       r"nightgown|nightshirt|caftan|kaftan|thobe|djellaba|toga|lungi|dhoti|longyi|"
                       r"cloth\s+(?:\w+\s+)?around\s+(?:his|her|the)\s+(?:waist|hips)|chaps|stockings|outfit|costume|loincloth|sarong|scrubs|waders|bare[- ]?(?:legs|legged|knees))\b", re.I)
_ERKEK_SOZU = re.compile(r"\b(?:his|he|(?!(?:\w*wo|hu|ger|ro|sha|talis|otto)m[ae]n)\w*m[ae]n|boy)\b", re.I)


# "5-year-old girl ..., wearing a tiny red sweater and muddy shoes": altında ne olduğu yazmıyordu, çocuk bir sahnede kırmızı etekle, ötekinde bej şortla çizildi (b5t229ac,
# 31 Aralık). Kısa üst giysisi yazıp altını yazmayan insana, kadın ya da çocuk da olsa, aynı pantolon yazılır. Uzun etekli olabilen monta, hayvana ve bebeğe dokunulmaz.
_KISA_UST = re.compile(r"\b(?:sweater|jumper|pullover|sweatshirt|hoodie|cardigan|(?:t-|under|sweat|night)?shirt|tee|blouse|polo|jersey|turtleneck|vest|waistcoat|jacket|parka|anorak|windbreaker|fleece|tailcoat)\b", re.I)
_INSAN_SOZU = re.compile(r"\b(?:(?!(?:hu|ger|ro|sha|talis|otto)m[ae]n\b)\w*m[ae]n|boys?|girls?|child(?:ren)?|teen\w*|kid|(?:grand)?(?:mother|father|son|daughter)|"
                         r"sister|brother|lady|(?:fe)?male|elderly|\w+[- ]years?[- ]old|in (?:his|her|their) (?:(?:early|mid|late)[- ])?(?:teens|\w+ties|[1-9]0s))\b", re.I)
# Boyu yazmayan yün palto kadında çıplak bacakla çizildi (liman provası, 31 Aralık); erkekte model pantolonu kendi çiziyor
_KADIN_MONTU = re.compile(r"\b(?:\w*wom[ae]n|girl|lady|(?:grand)?mother|daughter|sister)\b[^.!?|]*\bwearing\b[^.!?|]*\b(?:(?:over|top|rain|great|pea|frock|trench|duffle|winter|wool)[- ]?)?coat\b", re.I)
_INSAN_DEGIL = re.compile(r"\b(?:bab(?:y|ies)|infant|newborn|toddler|mermaid|centaur|dog|puppy|cat|kitten|fox|bear|rabbit|wolf|robot\w*|android|mouse|penguin|owl|bird|monkey|lion|tiger|panda|creature)\b", re.I)
_ALTI_ACIK = re.compile(r"\b(?:barefoot|bare feet|(?:hospital|patient) gown|pa?yjamas|pajamas|nightgown|nightdress|nightshirt|towel|swim\w*|diving|bikini|diapers?|napp(?:y|ies)|onesie|(?:skins?|hide|fur) (?:wraps?|loincloth)|"
                        r"(?:long|floor-length|ankle-length|flowing|oversized)\s+(?:[\w-]+\s+){0,3}?\w*(?:coat|cloak|cardigan|shirt|jacket|sweater|jumper|hoodie))\b", re.I)


def pantolonlu(metin: str) -> str:
    """"A nomad ..., his ..., wearing a knee-length raincoat and boots" -> "... wearing plain dark trousers, a knee-length raincoat and boots"."""
    def yaz(m: re.Match) -> str:
        c = m[0]
        giyer = re.search(r"\bwearing\s+(?=an?\b)", c)
        if not giyer or _ALTI_VAR.search(c):
            return c
        boylu = _BOYLU_MONT.search(c, giyer.end())
        if not (_ERKEK_SOZU.search(c[:giyer.start()]) and not re.search(r"\b(?:her|she)\b", c, re.I) if boylu else
                (_KISA_UST.search(c, giyer.end()) or _KADIN_MONTU.search(c)) and _INSAN_SOZU.search(c[:giyer.start()]) and not _INSAN_DEGIL.search(c[:giyer.start()]) and not _ALTI_ACIK.search(c)):
            return c
        renk = "black" if re.search(r"\b(?:tailcoat|dinner jacket|black\s+(?:[\w-]+\s+)?(?:blazer|suit jacket))\b", c[giyer.end():], re.I) else "dark"
        return f"{c[:giyer.end()]}plain {renk} trousers, {c[giyer.end():]}"
    return re.sub(r"(?:[^.!?|]|\.(?=\d))+", yaz, metin)


# Liman ustasının provası (31 Aralık): ayağında ne olduğu yazmayan çocuk yalınayak, yün paltolu kaptan ince çoraplı ve bugünün topuklu ayakkabısıyla çizildi; portre bütün
# boy sahnelere referanstır. Giysisi yazılıp ayağı yazılmayan insana aynı sade ayakkabı yazılır. Filmde çıplak ayak, su ya da yatak varsa dokunulmaz.
_AYAKTA_VAR = re.compile(r"\b(?:\w*shoes?|boots?|booties|sandals?|slippers?|sneakers|trainers|loafers|clogs|heels|pumps|stilettos|oxfords|brogues|moccasins|espadrilles|plimsolls|flip-?flops|footwear|cleats|"
                         r"(?<!mud )(?<!salt )(?<!tidal )flats|lace-ups|mukluks|valenki|geta|zori|tabi|waraji|babouches|huaraches|chukkas|brogans|"
                         r"skates?|flippers|fins|feet|foot|barefoot\w*|socks|stockings|tights|waders|galoshes|wellingtons|wellies|legs?|(?:space|wet|dry|diving|hazmat|pressure|rabbit|bunny|bear)[- ]?suit|"
                         r"spacesuit|costume|mascot|kilt|kimono|toga|loincloth)\b", re.I)
_AYAGI_ACIK = re.compile(r"\b(?:bare(?:foot\w*| feet|[- ]footed| foot| toes)|toes|swim\w*|dives?|diving|beach|surf(?:s|ers?|ing|board\w*)?|sauna|hammam|bath(?:tub|room|house|es|ing)?|shower|bed|mattress|asleep|sleeps?|sleeping|yoga|"
                         r"judo|karate|sumo|(?<!arm-)(?<!arm )wrestl\w*|ballet|gymnast\w*|mosque|tatami|prehistoric|stone age|cave ?m[ae]n|tribal)\b", re.I)
# "The metal surface ripples" (204. prova, 1 Ocak) sörf, "a shower of sparks" duş, "the cat sleeps" uyuyan kahraman sanılıyordu: filmin bütününde ayakkabı yazılmadı, çocuk babasının
# makosenleriyle çizildi. Yatak olmayan yatak, kıvılcım yağmuru ve hayvanın ya da bebeğin uykusu, dalışı, yüzüşü kahramanın ayağını açmaz.
_HAYVANIN_HALI = (r"(?:cats?|kittens?|dogs?|pupp(?:y|ies)|bab(?:y|ies)|infants?|newborns?|birds?|eagles?|falcons?|hawks?|owls?|ducks?|ducklings?|swans?|geese|goose|seagulls?|gulls?|penguins?|kingfishers?|pelicans?|"
                  r"fish(?:es)?|whales?|dolphins?|sharks?|turtles?|seals?|otters?|octopus|jellyfish|lions?|cubs?|bears?|foxe?s?|wol(?:f|ves)|tigers?|horses?|foals?|lambs?|sheep|goats?|cows?|cal(?:f|ves)|rabbits?|"
                  r"mouse|mice|squirrels?|hedgehogs?|dragons?|bats?|monkeys?|elephants?|crocodiles?|frogs?|snakes?|submarines?|planes?|city|town|village)")
# "lowers the manuscript into his hands as if it were asleep" (Timbuktu kütüphanesi, 250. tur): benzetmedeki uyku üç kişinin de ayakkabısını sildiriyordu
_AYAGI_ACMAZ = re.compile(rf"\b(?:as\s+(?:if|though)\s+(?:he|she|it|they)\s+(?:were|was|is|are)\s+(?:\w+ly\s+|only\s+)?(?:asleep|sleeping)|like\s+an?\s+sleeping\s+\w+|meteor\s+showers?|showers?\s+of|(?:flower|river|garden|truck|seed|lake|stream|creek|rose|vegetable|sea|lava)\s?-?beds?|bed\s+of|"
                          rf"{_HAYVANIN_HALI}\s+(?:(?!(?:him|her|them|his|as|while|and|the|an?)\b)[\w-]+\s+){{0,3}}?(?:sleep(?:s|ing)?|asleep|dives?|diving|swim\w*)|"
                          rf"(?:sleeping|swimming|diving)\s+(?:[\w-]+\s+){{0,2}}?{_HAYVANIN_HALI}|"
                          # "The building yard of a great domed mosque" (Mimar Sinan'ın çırağı, 248. tur): ayakkabı camiye girerken çıkarılır, şantiyede kimsenin ayağında ne olduğu yazmıyordu
                          r"(?:building|construction)\s+(?:yard|site)\s+of\s+[^.|]{0,40}?\bmosque|mosque\s+(?:under\s+construction|(?:building|construction)\s+site|courtyard|domes?|minarets?|square|gate|wall)|"
                          # "The seal steals the bucket and swims away with it" (1 Ocak): iskeledeki çocuğun ayakkabısı yazılmıyordu
                          rf"{_HAYVANIN_HALI}\s+(?:(?!(?:he|she|they|him|her|them)\b)[\w-]+\s+){{1,7}}?and\s+(?:swims?|dives?|sleeps)|"
                          # "He falls asleep in the armchair" (1 Ocak): ayakkabısıyla uyur, yoksa filmin bütününde ayakkabı yazılmıyordu
                          r"(?:asleep|sleeps?|sleeping)\s+(?:between|beside|next\s+to|against)\s+(?:them|him|her)\b|"
                          r"(?:asleep|sleeps?|sleeping)\s+(?:\w+\s+){0,3}?(?:in|on|at|against|beside|under|by|near|next\s+to|before)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}?"
                          r"(?:armchair|chair|desk|table|workbench|bench|seat|train|bus|car|stairs|steps|shoulder|tree|trunk|wall|boat|counter|(?:camp)?fire|stove|hearth|rock|haystack|horse|camel|donkey|stars|"
                          r"bridge|grave|arms|lap))\b", re.I)
_BOTLU = re.compile(r"\b(?:hunters?|hikers?|trekkers?|backpackers?|(?:park|forest)\s+rangers?|"
                    r"soldiers?|explorers?|fisherm[ae]n|motorc\w+|riders?|knights?|climbers?|mountaineers?|cowboys?|farmers?|shepherds?|pirates?|sailors?|firefighters?|miners?|lumberjacks?|"
                    r"fur(?!\s+(?:stole|collar|trim\w*|cuffs?|wrap|shawl|hat))|rubber|khaki|parka|(?<!school )"
                    r"(?<!nurse )(?<!nurse['’]s )(?<!waiter )(?<!waiter['’]s )(?<!maid['’]s )(?<!hotel )(?<!chef['’]s )(?<!cheerleader )(?<!sports )uniform|"
                    r"waterproof|raincoat|snow(?!drop|[- ]white)\w*|blizzard|mud(?!-?brick)\w*|flood(?!light)\w*)\b", re.I)
# Eşofmanlı antrenöre, boksöre ve geline kahverengi deri ayakkabı yazılıyordu (film okuması, 1 Ocak): ayakkabı giysinin türüne uyar
_GIYSIYE_GORE = (
    (re.compile(r"\b(?:ski|snowboard\w*)\s+(?:suit|jacket|pants|trousers|gear|outfit)\b", re.I), "black ski boots"),
    (re.compile(r"\bdeel\b|\bchain\s?mail\b|\b(?:plate|steel|shining|scale|lamellar)\s+armou?r\b", re.I), "plain brown leather boots"),
    (re.compile(r"\b(?:orange|saffron|maroon|ochre|monk['’]?s?)\s+(?:[\w-]+\s+)?robes?\b", re.I), "plain brown leather sandals"),
    (re.compile(r"\b(?:leotard|unitard|tutu|ballet\s+(?:dress|costume|outfit|skirt))\b", re.I), "soft white ballet slippers"),
    (re.compile(r"\bboxing\s+(?:[\w-]+\s+)?(?:robe|shorts|trunks|gloves|gear)\b", re.I), "plain black boxing boots"),
    (re.compile(r"\b(?:rac(?:e|ing)|flight|motorcycle|biker)\s+(?:[\w-]+\s+)?(?:suit|leathers|jacket|overalls)\b", re.I), "plain black boots"),
    (re.compile(r"\b(?:football|soccer|rugby|baseball)\s+(?:[\w-]+\s+)?(?:uniform|kit|jersey|shorts|strip)\b", re.I), "black cleats"),
    (re.compile(r"\b(?:school\s+uniform|sailor\s+suit)\b", re.I), "plain black leather shoes"),
    (re.compile(r"\b(?:leather|blacksmith['’]?s?|welding|canvas\s+work)\s+apron\b|\btool\s+belt\b|\b(?:beekeep\w*|hazmat|welding)\s+(?:suit|jacket|outfit)\b", re.I), "plain dark brown leather boots"),      # tişörtlü cam ustası
    (re.compile(r"\b(?:track ?suits?|sweat ?(?:pants|suit)|joggers|leggings|hoodie|(?:gym|athletic|basketball|volleyball|tennis|running|track|cycling|cheerleader|sports?)\s+(?:[\w-]+\s+)?(?:shorts|jersey|shirt|kit|uniform|"
                r"clothes|outfit|top|jacket|wear)|sportswear|activewear|t-?shirts?)\b", re.I), "plain white sneakers"),
    (re.compile(r"\b(?:pa?yjamas|pajamas|nightgown|nightshirt|nightdress|bathrobe|dressing gown)\b", re.I), "plain grey slippers"),
    (re.compile(r"\b(?:cotton|linen)\s+wraps?\b", re.I), "plain brown leather sandals"),
    (re.compile(r"\b(?:scrubs|nurse['’]?s?\s+uniform)\b", re.I), "plain white sneakers"), (re.compile(r"\b(?:overalls|dungarees|coveralls)\b", re.I), "plain dark brown leather boots"),
    (re.compile(r"\b(?:wedding|bridal|bride['’]?s?)\s+(?:dress|gown)\b", re.I), "plain white shoes"),
    (re.compile(r"\b(?:tuxedo|frock coat|tailcoat|top hat|dinner jacket|(?:evening|ball|cocktail|black|flapper|sequin(?:ed)?|satin)\s+(?:[\w-]+\s+)?(?:dress|gown)|"
                r"(?:business|three-piece|two-piece|black|charcoal|formal|dark|navy|gr[ae]y|tailored|pinstripe\w*)\s+"
                r"(?:(?!(?:track|wet|dry|space|diving|flight|racing|boiler|snow|work|hazmat)\b)[\w-]+\s+)?suit)\b", re.I), "plain black leather shoes"))

# "His heavy sandals clicking" (Diyojen provası, 31 Aralık): İskender'in ayağı tarifte yoktu, Diyojen'in çıplak ayağı da kuralı bütün filmde susturuyordu; bir sahnede sandalet,
# ötekinde çizme çizildi. Tarifteki çıplak ayak yalnız o kişinindir; olayda adı geçen ayakkabı tarife yazılır, İlk Çağ'da sandalet giyilir.
_OLAYDAKI_AYAK = re.compile(r"\b(?:his|her)\s+(?:(?!(?:and|or|hands?)\b)[\w'’-]+\s+){0,3}?(boots|shoes|sandals)\b", re.I)
_ILK_CAG = re.compile(r"\b(?:ancient\s+(?:gree(?:k|ce)|rom(?:e|an)|egypt\w*|athens|mesopotamia\w*|persia\w*)|roman\s+(?:legion\w*|soldiers?|empire|forum|villa|aqueducts?|fort(?:ress)?|galleys?|senators?|emperors?|centurions?|slaves?|circus|army|camp|engineers?|masons?)|gladiators?|"
                     r"pharaohs?|sumerian?s?|babylon\w*|assyrian?s?|hittites?|phoenician?s?|minoan|mayan?|aztecs?|incas?|carthag\w+|spartans?|ancient\s+(?:city|temple|market|palace|arena|library|harbou?r)|"
                     r"biblical|pyramid\s+(?:building|construction)\s+site|building\s+(?:of\s+)?the\s+(?:great\s+)?pyramid|egyptian\s+(?:queen|king|princess|prince|priest\w*|scribe|slave|general|soldier))\b", re.I)


_CIPLAK = r"(?:bare\s*foot(?:ed)?(?=\s*(?:[.,;!|]|$)|\s+(?:in|on|onto|across|through|over|along|down|up|into|toward|towards|to|and|as|while|with|at|around|from|beside|by|for|under)\b)|(?:bare|bleeding)\s+(?:feet|toes)\b)"
# Altında ne olduğunu söylemeyen ama giyinik olduğunu gösteren sözler: yalnız ayakkabı kuralı bakar
_GIYINIK = re.compile(r"\b(?:(?:cotton|linen|wool(?:len|en)?|silk)\s+wraps?|apron|clothes|rags|garments|attire|breastplate|cuirass|cloth|loincloth|shawl|poncho)\b", re.I)
# "The mother lies in bed and coughs" (veba hekimi, uydurma film, 1 Ocak): yatakta yatan yan kişi, hekimin ve çırağının ayakkabısını da sildiriyordu
_YATAKTAKI = re.compile(r"\bthe\s+((?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:lies|lying|sleeps|sits|rests|is|wakes|dies|coughs|trembles)\s+(?:\w+\s+){0,2}?(?:up\s+)?(?:in|on)\s+(?:the|an?|his|her)?\s*(?:[\w-]+\s+)?(?:bed|mattress)\b", re.I)
_YALIN_KIM = re.compile(rf"\b(?:(he|she|his|her)|the\s+([a-z][\w-]*)(?:['’]s)?)\b(?=(?:(?!\b(?:he|she|his|her|the\s+[a-z][\w-]*)\b)[^.!?|]){{0,60}}?\b{_CIPLAK})", re.I)
_AYAKKABI_SOZU = re.compile(r"\b(?:shoes?|boots?|sandals?|slippers?|sneakers|heels)\b", re.I)
_KADINDIR = re.compile(r"\b(?:\w*wom[ae]n|girl|lady|sister|(?:grand)?mother|(?:grand)?daughter|wife|queen|princess|female|her)\b", re.I)


_BUGUNKU = re.compile(r"\b(?:museum|archaeolog\w*|explorer|tourists?|scientists?|researcher|backpack|flashlight|jeans|jacket|trousers|dig\s+site)\b", re.I)
_TAS_DEVRI = re.compile(r"\b(?:stone\s+age|prehistoric|ice\s+age|neanderthals?|cave\s?(?:m[ae]n|wom[ae]n|painter|dwellers?|people|girl|boy|family|child)|mammoth\s+hunters?)\b", re.I)
_DALGIC = re.compile(r"\b(?:sponge|pearl|free|cliff|shell)[- ]?(divers?)\b", re.I)


def yalinayak(metin: str) -> str:
    """"She dances barefoot in the mud" (14. uydurma film takımı, 1 Ocak): çıplak ayak yalnız o sahnede geçiyordu. Öteki sahnelerde ayağında ne olduğu yazmıyor, kişi bir sahnede
    çizmeli, ötekinde yalınayak çiziliyordu. Ayakkabısı hiç anılmayan kişi bütün filmde yalınayaktır ve bu tarifine yazılır."""
    olay = _TARIF_CUMLESI.sub(" ", metin)
    kimler = {(a or b).lower() for a, b in _YALIN_KIM.findall(olay)}
    # "A sponge diver ..., wearing rolled-up linen trousers ... Deep under water he finds the amphora" (uydurma film, 1 Ocak): suyun altında deri ayakkabıyla çiziliyordu
    if (m := _DALGIC.search(metin)) and not re.search(r"\b(?:diving|scuba|wet|dry)[- ]?suit|\bfins\b|\bhelmet\b|\bsubmarine\b", metin, re.I) \
            and re.search(r"\bunder\s?water|\bseabed|\bdives?\b|\b(?:water|sea|ocean|bay|lagoon|reef|surface|bubbles|waves)\b", metin, re.I):
        kimler.add(m[1].lower())
    # "A cave painter ..., wearing a fur tunic" (uydurma film, 1 Ocak): mağaradaki kıza kahverengi deri çizme yazılıyordu. Taş devrinde ayak çıplaktır, karda kürk sarılıdır
    tas = _TAS_DEVRI.search(metin) and not _AYAKKABI_SOZU.search(metin) and not _BUGUNKU.search(metin)
    if not (kimler or tas) or _AYAKKABI_SOZU.search(olay):
        return metin

    def yaz(m: re.Match) -> str:
        c = m[0]
        giyer = re.search(r"\bwearing\b", c)
        ad = re.match(r"(?:Second|Third)\s+character:\s+(?:the|his|her)\s+([^,]+),", c, re.I)
        if not giyer or _AYAKTA_VAR.search(c) or _INSAN_DEGIL.search(c[:giyer.start()]) or re.match(r"Key", c):
            return c
        if tas and re.search(r"\b(?:fur|hides?|pelts?|skins?|leather|animal)\b", c[giyer.end():], re.I):
            return f"{c[:giyer.end()]} fur boots wrapped in leather straps,{c[giyer.end():]}" if re.search(r"\b(?:snow\w*|ice|blizzard|frozen)\b", metin, re.I) else f"{c[:giyer.start()]}barefoot, {c[giyer.start():]}"
        zamir = {"she", "her"} if _KADINDIR.search(c[:giyer.start()]) else {"he", "his"}
        adi = {ad[1].lower().split()[-1]} if ad else {x.lower() for x in re.findall(r"[A-Za-z][\w-]+", c[:giyer.start()].split(",")[0])}
        basin = None if not ad else _KADINDIR.search(re.split(r"\bwearing\b", metin.lstrip(" |"), maxsplit=1)[0])
        # Zamir önce kahramanındır; yan kişi ancak cinsi kahramanınkinden ayrıysa zamirle anılır
        if kimler & adi or kimler & zamir and (not ad or bool(basin) != ("she" in zamir)):
            return f"{c[:giyer.start()]}barefoot, {c[giyer.start():]}"
        return c
    return _TARIF_CUMLESI.sub(yaz, metin)


_YERLI_KAMPI = re.compile(r"\b(?:tipis?|te?epees?|wigwams?|great\s+plains|plains\s+(?:camp|village|tribe)|lakota|cheyenne|comanche|apache|sioux|blackfoot|pawnee|iroquois|navajo|cherokee)\b", re.I)
_BOYDAN = re.compile(r"\b(?:\w*(?:coat|cloak)|chainmail|tabard|nightgown|nightshirt|nightdress|pa?yjamas|pajamas|bathrobe)\b", re.I)


def ayakkabili(metin: str) -> str:
    """"... boy ..., wearing a cream linen tunic and brown trousers" -> "... wearing plain brown leather shoes, a cream linen tunic and brown trousers". Metin filmin bütünüdür."""
    from otonom_denetci import _insan

    olay = _AYAGI_ACMAZ.sub(" ", _TARIF_CUMLESI.sub(lambda m: "" if re.search(r"^\W*(?:Second|Third)\s+character:\s+(?:the|his|her)\s+(?:[\w-]+\s+)?(?:baby|infant|newborn)\b", m[0], re.I)
                                                                          else re.sub(r"\bbare(?:foot\w*| feet|[- ]footed)\b", "", m[0], flags=re.I), metin))
    # Kimin yalınayak olduğu belliyse (tarifine yazıldı ya da ayakkabısını o sahnede çıkarıyor) ötekilerin ayağı yine yazılır: damat ve balıkçının karısı ayakkabısız kalıyordu (1 Ocak)
    if _YALIN_KIM.search(olay) and (_AYAKKABI_SOZU.search(_TARIF_CUMLESI.sub(" ", metin)) or re.search(r"\bbare(?:foot| feet)\b", " ".join(_TARIF_CUMLESI.findall(metin)), re.I)):
        olay = re.sub(rf"\b{_CIPLAK}", " ", olay, flags=re.I)
    # "They dance barefoot in the mud" (uydurma film, 1 Ocak): yalnız son sahnede yalınayak olanın ayakkabısı öncekilerde yazılır, o sahnede kareler düşürür (yenisini_giyer)
    parcalar = metin.split("|||")
    if len(parcalar) > 1 and not any(re.search(r"\bbare(?:foot\w*|[- ]footed| feet| toes)\b", x, re.I) for x in parcalar[:-1]) and re.search(
            r"\b(?:dance|run|walk|jump|play|step|splash|wade)\w*\s+(?:\w+\s+)?barefoot\b", parcalar[-1], re.I):
        olay = re.sub(r"\bbarefoot\b", " ", olay, flags=re.I)
    # "He finds the cat under a bed" (1 Ocak): itfaiyecinin botu yazılmıyordu. Bale hocasının mayosuna uyan patik listededir, "ballet" sözü onu susturmaz
    olay = re.sub(r"\b(?:under|underneath|beneath|behind|by|beside|near|next\s+to|around|at\s+the\s+(?:foot|side|edge)\s+of)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}?bed\b", " ", olay, flags=re.I)
    yanlari = {x.split(",")[0].split()[-1].lower() for x in re.findall(r"(?:Second|Third)\s+character:\s+((?:the|his|her)\s+[^,.|]+,)", metin, re.I)}
    yatan = {x.split()[-1].lower() for x in _YATAKTAKI.findall(olay)} & yanlari
    if yatan:
        olay = _YATAKTAKI.sub(lambda m: " " if m[1].split()[-1].lower() in yatan else m[0], olay)
    # "She slips the finished sock onto a small bare foot", "He sees a girl with one bare foot" (1 Ocak): çıplak ayak başkasınındır, kahramanın ayakkabısı yazılır
    olay = re.sub(r"\b(?:on|onto|over)\s+(?:an?|the)\s+(?:[\w'’-]+\s+){0,2}?bare\s+(?:foot|feet)\b|\b(?:an?|the)\s+(?:[\w-]+\s+){1,3}?with\s+(?:one\s+)?bare\s+(?:foot|feet)\b", " ", olay, flags=re.I)
    if _BUGUNKU.search(metin):
        olay = re.sub(r"\b(?:prehistoric|stone\s+age|cave\s?m[ae]n)\b", " ", olay, flags=re.I)           # mağara resmini bulan kâşif ayakkabılıdır
    bale = re.search(r"\bballet\b|\bballerinas?\b", metin, re.I) and not re.search(r"\bbare(?:foot|[- ]footed| feet)\b", metin, re.I)
    if bale:          # "A ballet teacher, wearing a black dress" (1 Ocak): hocanın da öğrencisinin de ayağında ne olduğu yazmıyordu
        olay = re.sub(r"\bballet\b", " ", olay, flags=re.I)
    if re.search(r"\b(?:hospital|clinic|infirmary|intensive care)\b", metin, re.I):           # yataktaki hastadır, hemşirenin ayağı açık değil
        olay = re.sub(r"\b(?:beds?|mattress|asleep|sleeps?|sleeping)\b", " ", olay, flags=re.I)
    # El arabasında, trende uyuyan giyiniktir: torunun uyuduğu filmde dedenin de ayağı çıplaktı (uydurma film, 1 Ocak)
    olay = re.sub(r"\b(?:asleep|sleeps?|sleeping)\s+(?:(?:\w+ly|soundly|again)\s+)?(?:in|on|inside|against)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}?(?:wheelbarrow|train|bus|car|truck|cart|wagon|carriage|boat|plane|taxi|tram|"
                  r"sled|sleigh|bench|hay(?:stack)?|tractor|tree|station)\b", " ", olay, flags=re.I)
    # "He dives and stops the ball" (uydurma film, 1 Ocak): kalecinin dalışı yüzme sanılıyor, sahadaki iki çocuk da ayakkabısız kalıyordu
    duvar = re.search(r"\bclimbing\s+(?:hall|gym|wall|cent(?:er|re)|holds)\b|\bbouldering\b", metin, re.I)           # salondaki çocuk tırmanıcıya deri çizme yazılıyordu (1 Ocak)
    mac = re.search(r"\b(?:football|soccer|rugby|baseball)\s+(?:field|pitch|match|game|stadium|team|player|final)\b|\b(?:goalkeeper|penalty (?:spot|kick|shootout))\b", metin, re.I)
    if mac and not re.search(r"\b(?:beach|sand|pool)\b", metin, re.I):
        olay = re.sub(r"\b(?:dives?|diving)\b", " ", olay, flags=re.I)
    olay = re.sub(r"\b(?:dives?|diving)\b(?=[^.!?|]{0,40}\b(?:ball|cover|bullet|puck|frisbee)\b)", " ", olay, flags=re.I)          # "He dives and keeps the ball in the air"
    # "The guard sleeps with his mouth open", "The rhino sleeps below" (1 Ocak): yatak sözü olmayan filmde uyuyan giyiniktir, kimseye ayakkabı yazılmıyordu
    if not re.search(r"\b(?:beds?|bedroom|bedside|bunks?|mattress|pillows?|blankets?|quilt|duvet|pa?yjamas|pajamas|nightgown|nightshirt|nightdress|hammock|futon|couch|sofa|crib|cradle|sleeping\s+bag)\b", metin, re.I):
        olay = re.sub(r"\b(?:sleeps?|sleeping)\b", " ", olay, flags=re.I)
    if _AYAGI_ACIK.search(olay):
        return metin
    olayda = {x.lower() for x in _OLAYDAKI_AYAK.findall(_TARIF_CUMLESI.sub(" ", metin))}
    karli = re.search(r"\b(?:snow(?!drop|[- ]white)\w*|blizzard|(?<!from )(?<!of )(?<!clay and )mud(?![- ]?brick)|muddy|flood(?!light)\w*|swamp|"
                      r"marsh)\b", metin, re.I) and not re.search(r"\bwindow", metin, re.I)      # pencerenin dışındaki kar

    tur = olayda.pop() if len(olayda) == 1 else "sandals" if _ILK_CAG.search(metin) and not karli else ""
    # Onarılan ya da verilen ayakkabı filmin eşyasıysa kahramanınki ona benzemez: ikisi de kahverengi olunca onarılan çift onun ayağında çizilirdi
    esya = re.search(r"\bKey object:\s+[^,.|]*\b(shoe|boot|sandal|sneaker|slipper)s?\b(?=\s*[,.])([^.|]*)", metin, re.I)
    renk = "black" if esya and not re.search(r"\bblack\b", esya[0], re.I) else "brown"
    if esya:
        tur = "shoes" if esya[1].lower() == "boot" else "boots"

    yerli = _YERLI_KAMPI.search(metin) and not _YENI_SOZ.search(metin) and not olayda

    def yaz(m: re.Match) -> str:
        c = m[0]
        if yatan and (adi := re.match(r"\W*(?:Second|Third)\s+character:\s+(?:the|his|her)\s+([^,.]+),", c, re.I)) and adi[1].split()[-1].lower() in yatan:
            return c
        # "Wearing white scrubs", "wearing chainmail under a blue tabard" (1 Ocak): tanımlıksız başlayan giysi
        giyer = re.search(r"\bwearing\s+(?=(?:an?|plain (?:dark(?: grey)?|black) trousers)\b|(?:[\w-]+\s+){0,3}?(?:scrubs|overalls|dungarees|coveralls|fatigues|jeans|trousers|chainmail|(?:leather|hide|padded|scale|"
                          r"lamellar)\s+armou?r|goggles|glasses|spectacles|gloves|robes|shorts|leggings|clothes|rags|garments|attire)\b)", c)
        # "A Plains camp in 1870 has painted tipis" (bozkır kampı, 248. tur): deri gömlekli çocuğa beyaz spor ayakkabısı, ninesine bugünün deri ayakkabısı yazılıyordu
        if yerli and giyer and not _AYAKTA_VAR.search(c) and not _INSAN_DEGIL.search(c[:giyer.start()]):
            alti = "fringed deerskin leggings, " if re.match(r"an?\s+(?:[\w-]+\s+){0,3}?blanket\b", c[giyer.end():], re.I) and not _ALTI_VAR.search(c, giyer.end()) else ""
            return f"{c[:giyer.end()]}soft tan deerskin moccasins, {alti}{c[giyer.end():]}"
        # "a golden crown, a velvet robe and white tights", "a white linen kilt and a gold collar" (uydurma filmler, 1 Ocak): çocuk kralın ve firavunun kâtibinin ayağında ne olduğu yazmıyordu
        if giyer and re.search(r"\bkilt\b", c[giyer.end():], re.I) and not _AYAKTA_VAR.search(re.sub(r"\bkilt\b", " ", c, flags=re.I)) and not _INSAN_DEGIL.search(c[:giyer.start()]):
            iskoc = tur != "sandals" and re.search(r"tartan|plaid|wool|scot|highland|bagpipe|piper|celtic", metin, re.I)
            return f"{c[:giyer.end()]}{'cream wool knee socks and black leather shoes' if iskoc else 'plain brown leather sandals'}, {c[giyer.end():]}"
        ayakta = _AYAKTA_VAR.search(re.sub(r"\b(?:tights|stockings)\b" + (r"|\btoga\b" if tur == "sandals" else ""), " ", c, flags=re.I))
        # "one wooden leg, wearing a navy coat" (uydurma film, 1 Ocak): kaptanın öteki ayağında ne olduğu hiç yazmıyordu
        if giyer and re.search(r"\b(?:wooden|peg)[- ]leg\b", c, re.I) and not _AYAKKABI_SOZU.search(re.sub(r"\bKey object:[^.|]*", "", c)):
            return f"{c[:giyer.end()]}one plain black leather boot, {c[giyer.end():]}"
        if giyer and not tur and re.search(r"\b(?:kimono|yukata|hakama)\b", c[giyer.end():], re.I) and not _AYAKTA_VAR.search(re.sub(r"\bkimono\b", " ", c, flags=re.I)):
            return f"{c[:giyer.end()]}woven straw sandals, {c[giyer.end():]}"           # kılıç ustasının ayağı hiç yazılmıyordu, her sahnede başka çizilir (1 Ocak)
        if not giyer or ayakta or not (_KISA_UST.search(c, giyer.end()) or _ALTI_VAR.search(c, giyer.end()) or _BOYDAN.search(c, giyer.end()) or _GIYINIK.search(c, giyer.end())):
            return c
        if not (_INSAN_SOZU.search(c[:giyer.start()]) or _insan(re.sub(r"^\W*(?:Second|Third)\s+character:\s*", "", c)) == 1) or _INSAN_DEGIL.search(c[:giyer.start()]) or (acik := _ALTI_ACIK.search(c)) and not re.search(
                r"(?:coat|cloak|cardigan|(?<!night)shirt|jacket|sweater|jumper|hoodie)$" if re.search(r"\bbed(?:room|side)?s?\b", metin, re.I)
                else r"(?:coat|cloak|cardigan|shirt|jacket|sweater|jumper|hoodie|pa?yjamas|nightgown|nightdress)$", acik[0], re.I):
            return c            # "a long grey trench coat" pantolonu örter, ayakkabıyı örtmez (1 Ocak)
        if not karli and not tur and re.search(r"\bbride\b(?!['’])", c[:giyer.start()], re.I) and re.search(r"\b(?:white|ivory|cream)\s+(?:[\w-]+\s+){0,2}?(?:dress|gown)\b", c[giyer.end():], re.I):
            return f"{c[:giyer.end()]}plain white shoes, {c[giyer.end():]}"
        if not tur and re.search(r"\b(?:desert|(?:sand\s+)?dunes|oasis|bedouin|caravans?|sahara\w*|timbuktu)\b", metin, re.I) and re.search(
                r"\b(?:robes?|tunic|turban|head(?:scarf|cloth|dress)|keffiyeh|thobe|djellaba|kaftan|caftan)\b", c[giyer.end():], re.I) and not re.search(r"\bboots\b", c, re.I):
            return f"{c[:giyer.end()]}plain brown leather sandals, {c[giyer.end():]}"          # çöldeki cüppeli babaya kapalı ayakkabı yazılıyordu (1 Ocak)
        if bale and not tur and not karli and (re.search(r"\b(?:dancer|ballerina|student|pupil|prodigy)\b", c[:giyer.start()], re.I) or re.search(r"\b(?:leggings|tights|leotard|tutu)\b", c[giyer.end():], re.I)):
            return f"{c[:giyer.end()]}soft white ballet slippers, {c[giyer.end():]}"
        botlu = _BOTLU.search(re.sub(r"\b(?:football|soccer|rugby|baseball|basketball|volleyball)\s+uniform\b", " ", c, flags=re.I))
        sahada = mac and re.search(r"\b(?:jersey|uniform|shorts|kit|strip)\b", c[giyer.end():], re.I)
        if not tur and not karli and re.search(r"\b(?:basketball|volleyball|tennis|handball|badminton)\b(?=[^.|]*\b(?:jersey|shorts|t-?shirt|skirt|uniform)\b)", c, re.I):
            return f"{c[:giyer.end()]}plain white sneakers, {c[giyer.end():]}"
        if duvar and not tur and re.search(r"\b(?:climb(?:er|ing)|shorts|leggings|tank\s+top|t-?shirt)\b", c, re.I):
            return f"{c[:giyer.end()]}snug black climbing shoes, {c[giyer.end():]}"
        ozel = "" if tur and (esya or tur != "shoes") and not sahada else "black cleats" if sahada else "" if karli or botlu else next((ayak for k, ayak in _GIYSIYE_GORE if k.search(c, giyer.end())), "")
        giysisi = next((ayak for k, ayak in _GIYSIYE_GORE if k.search(c, giyer.end())), "")
        if not ozel and (not tur or giysisi.endswith(tur)) and (karli or botlu) and giysisi in ("plain black leather shoes", "black ski boots"):
            ozel = giysisi.replace("shoes", "boots")          # karın yağdığı salonda smokinli kemancıya kahverengi çizme yazılıyordu (1 Ocak)
        return f"{c[:giyer.end()]}{ozel or f'plain {renk} leather ' + (tur or ('boots' if _BOTLU.search(c) or karli else 'shoes'))}, {c[giyer.end():]}"
    return re.sub(r"(?:[^.!?|]|\.(?=\d))+", yaz, metin)


# Eski çağın giysisi bugünün giysisi gibi çiziliyordu (Z-Image portreleri, 2 Ocak): yün cüppe bornoz, "gray wool tunic" düğmeli ve cepli ceket, "plain brown leather shoes" bağcıklı ayakkabı oldu.
# Doğru çizilen yazılışlar: başlıklı keşiş cüppesi, baştan geçirilen bol gömlek, yumuşak düz deri terlik.
_ESKI_YIL = re.compile(r"\bin\s+(?:the\s+year\s+)?(\d{3,4}|\d{1,2}(?=\s+(?:AD|BC|CE|BCE)\b))(\s+BCE?)?\b(?:\s+(?:AD|CE))?(?=\s*(?:[,.;|]|$)|\s+(?:has|have|with|is)\b)")
_ESKI_SOZ = re.compile(r"\b(?:medieval|middle\s+ages|vikings?|byzantin\w*|crusaders?|feudal|seljuk|renaissance|(?:[5-9]|1[0-6])th[- ]century|(?:fifth|sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|"
                       r"fifteenth|sixteenth)[- ]century)\b|\b(?-i:Ottoman)\b", re.I)
_YENI_SOZ = re.compile(r"\b(?:museum|archaeolog\w*|historians?|tourists?|re-?enact\w*|festival|parade|\w*phone|cars?|truck|theat(?:er|re)|rehearsal|film\s+set|jeans|t-?shirt|hoodie|sneakers|photographers?|laptop|robots?)\b", re.I)
_DOGU_KESISI = re.compile(r"\b(?:buddh\w*|tibet\w*|zen|shaolin|pagoda|himalaya\w*|nepal\w*|japan\w*|chin(?:a|ese)|thai\w*|burm\w*|korea\w*|lamas?|saffron|prayer\s+flags?|straw\s+sandals)\b|\b(?:orange|maroon|dark\s+red|ochre)\s+robes?\b", re.I)


def _eski_cag_mi(metin: str) -> bool:
    """Film 1700'den önce mi geçiyor? "A Viking shipyard in 890 has ..." evet, müzedeki miğferi bulan çocuğun filmi hayır."""
    yillar = [0 if mo else int(yil) for yil, mo in _ESKI_YIL.findall(metin)]
    if _YENI_SOZ.search(metin) or yillar:
        return bool(yillar) and max(yillar) < 1700 and not _YENI_SOZ.search(metin)
    # "Worn stone streets of an ancient city", "Narrow alleys of a medieval town" bugün de gezilir: ceketli gezgin varsa eski çağ değildir; Maya bir kız adı da olabilir
    sade = re.sub(r"\bancient\s+(?:city|temple|market|palace|arena|library|harbou?r)\b|\b(?-i:Maya)\b|\bKey\s+object:[^.|]*", " ", metin, flags=re.I)
    kisi = re.search(r"(?:^|\|\|\||\bcharacter:)[^.|]*\b(?:knight|squire|minstrel)\b[^.|]*\bwearing\b", sade, re.I)          # kuklacının tahta şövalyesi eski çağ değildir
    return bool(kisi or _ESKI_SOZ.search(sade) or _ILK_CAG.search(sade)) and not re.search(r"\b(?:zipped|denim|khakis?|sweater|cardigan|backpack|raincoat|parka|shorts|water\s+shoes|(?:canvas|leather|bomber|green|blue|yellow|olive|gr[ae]y|orange)\s+jacket)\b", sade, re.I)


def cag_giysisi(metin: str) -> str:
    """"wearing plain brown leather shoes, a gray wool tunic" -> "wearing soft flat brown leather slippers, a loose gray wool tunic pulled over the head" (yalnız eski çağda)."""
    eski, dogu = _eski_cag_mi(metin), _DOGU_KESISI.search(metin)

    def tunik(m: re.Match) -> str:
        return f"a loose {re.sub(r'^loose ', '', m[1])}tunic pulled over the head"

    def yaz(m: re.Match) -> str:
        c = m[0]
        giyer = re.search(r"\bwearing\b", c)
        if not giyer or re.match(r"\W*Key\b", c) or _INSAN_DEGIL.search(c[:giyer.start()]):
            return c
        kim, giysi = c[:giyer.end()], c[giyer.end():]
        if not dogu and re.search(r"\b(?:monk|friar|abbot|novice)\b", kim, re.I) and not _KADINDIR.search(kim) and "wool monk's habit" not in giysi:
            ip = "" if re.search(r"\b(?:rope|belt|cord)\b", giysi, re.I) else " with a rope belt"
            giysi = re.sub(r"\b(an?)\s+((?:(?!and\b)[\w-]+\s+){0,4}?)(?:wool\s+)?(?:monk['’]s\s+)?(?:robe|habit)\b", rf"\1 \2wool monk's habit{ip}", giysi, count=1)
            if "monk's habit" in giysi:
                giysi = giysi.replace("plain brown leather shoes", "plain brown leather sandals")
        if eski and not _KADINDIR.search(kim) and re.search(r"\b(?:ancient\s+(?:gree(?:k|ce)|rome|roman|athens)|(?:greek|roman)\s+\w+|athens|sparta\w*)\b", metin, re.I) and not re.search(r"\begypt", metin, re.I):
            giysi = re.sub(r"\b((?:white|cream|beige|undyed|linen)\s+(?:[\w-]+\s+)?robe)\b(?=\s*(?:,|$|and\b))", r"\1 draped over one shoulder", giysi, flags=re.I)
        if eski:
            giysi = re.sub(r"\ban?\s+((?:(?!(?:and|over|under|an?|the|of|leather|hide|fur|padded|hooded|velvet|silk)\b)[\w-]+\s+){0,5}?)tunic\b(?=\s*(?:,|$|and\b))", tunik, giysi)
            giysi = re.sub(r"\b(?:(?:plain|simple|worn|old|scuffed|sturdy)\s+)*(brown|black|dark\s+brown|tan)\s+leather\s+shoes\b", r"soft flat \1 leather slippers", giysi)
        return kim + giysi
    return _TARIF_CUMLESI.sub(yaz, metin)


# "Worn leather boots" (21:00 videosu, 31 Aralık): rengi yazmayan çizmenin konçu yeşil, altı kahverengi çizildi, klipte de öyle sürdü. Giysi sıralamasında rengi yazmayan
# ayakkabıya türünün sade rengi yazılır. Rengi filmin başka yerinde geçen, süslü ya da başka maddeden ayakkabıya dokunulmaz.
_RENK_SOZU = (r"(?:black|brown|white|gr[ea]y|red|crimson|scarlet|blue|navy|indigo|green|olive|yellow|gold(?:en)?|silver|tan|beige|cream|ivory|khaki|orange|pink|purple|violet|teal|turquoise|maroon|burgundy|"
              r"oxblood|dark|pale|sand\w*|rust(?:y|-\w+)?|copper|bronze|ochre|mustard|charcoal|chestnut|caramel|camel|cognac|amber|russet|tawny|\w+-colou?red|colou?rful|multi-?colou?red)")
_AYAK_ADI = r"(?:shoes|boots|sandals|slippers|sneakers|trainers|loafers|moccasins|clogs|(?<!mud )(?<!salt )(?<!tidal )flats)"
_AYAK_MADDESI = (r"(?:leather|(?:seal|deer|sheep)skin|suede|canvas|rubber|felt|"
                 r"wool(?:len)?|fur|cloth|rope|straw|papyrus|reed|palm|combat|army|military|police|tactical|riding|motorcycle|work|hiking|walking|running|tennis|rain|ankle|knee-high|lace-up|cowboy|dress)")
_RENKSIZ_AYAK = re.compile(rf"(?:(?<=,)|\b(?:and|wearing|in|into|with))\s+(?:a\s+pair\s+of\s+)?((?:(?!(?:an?|his|her|its|their|the|and|with|in|over|under|on|of|at|into|to|{_RENK_SOZU}|{_AYAK_MADDESI})\b)[\w'’-]+,?\s+){{0,3}})"
                           rf"((?:{_AYAK_MADDESI}\s+){{0,3}}{_AYAK_ADI})\b(?!\s+(?:of|in|dyed|with|that|made)\b)", re.I)
_AYAGI_SUSLU = re.compile(r"\b(?:ballet|pointe|glass|crystal|wooden|metal|iron|steel|armou?red|space|magnetic|ski|ice|clown|mismatched|patterned|striped|embroidered|floral|glitter\w*|sequin\w*|matching|bright\w*|"
                          r"different|two-tone|painted|glowing|magic\w*|enchanted|winged)\b", re.I)
_AYAK_RENGI = ((re.compile(r"\b(?:combat|army|military|police|tactical|motorcycle|dress|polished|patent|shiny)\b", re.I), "black"), (re.compile(r"\b(?:rubber|rain)\b", re.I), "dark green"),
               (re.compile(r"\b(?:canvas|running|tennis|sneakers|trainers)\b", re.I), "grey"))


def corabiyla(metin: str) -> str:
    """"wearing a green wool doublet and grey hose" (Prag 1601, 258. tur): "hose" hortum sanılır, giysi sıralamasında çoraptır."""
    return _TARIF_CUMLESI.sub(lambda m: m[0] if not re.search(r"\bwearing\b", m[0]) else re.sub(
        rf"(?<=\s)((?:{_RENK_SOZU}|wool|woollen|knitted|striped)\s+)hose\b(?=\s*(?:,|\.|$|and\b|with\b))", r"\1stockings", m[0]), metin)


def ayak_renkli(metin: str) -> str:
    """"... boy ..., wearing a linen shirt and worn leather boots" -> "... and worn brown leather boots". Metin filmin bütünüdür."""
    if re.search(rf"\b{_RENK_SOZU}\s+(?:[\w-]+\s+){{0,2}}?{_AYAK_ADI}\b", re.sub(r"[^.!?|]*\bwearing\b[^.!?|]*", "", metin), re.I):
        return metin                # olay "his black boots" diyor: tarif onu bozmasın

    def boya(m: re.Match) -> str:
        if _AYAGI_SUSLU.search(m[0]) or re.match(r"[^,]*\b(?:no|without)\b", m[0][:m.start(2) - m.start()], re.I):          # "a torn grey coat and no shoes" (yankesici kız, 1 Ocak): "no brown shoes" olmuştu
            return m[0]
        renk = next((r for k, r in _AYAK_RENGI if k.search(m[0])), "brown")
        on = m[0][:m.start(2) - m.start()]
        # "trail shoes" -> "trail brown shoes" oluyordu (kanyon, 268. tur): renk ayakkabının çeşidinden önce gelir
        cesit = re.search(r"(?:(?:trail|walking|gym|deck|boat|climbing|cycling|wrestling|boxing|school|house|bedroom|platform|slip-on|high-top|low-top|open-toed|buckled?|strappy|heavy-duty|steel-toed|hobnailed)\s+)+$", on, re.I)
        return f"{on[:cesit.start()]}{renk} {cesit[0]}{m[2]}" if cesit else f"{on}{renk} {m[2]}"
    return re.sub(r"[^.!?|]*\bwearing\b[^.!?|]*", lambda m: _RENKSIZ_AYAK.sub(boya, m[0]) if _INSAN_SOZU.search(m[0]) else m[0], metin)


# Yazara verilen renk kuralı tarife geçiyor: "a single teal scarf wraps around his neck, the only color not found in nature". Kare metni bunu giysi sayıp "in a long earth-brown
# wool coat and the only color not found in nature" yazdı, atkı düştü ve son sahnede inceldi (15:00 videosu, 31 Aralık). Not silinir, boyundaki parça giysilerin arasına girer.
_RENK_NOTU = re.compile(r"[,;]\s+(?:(?:which|that|the\s+(?:[\w-]+\s+){0,2}?(?P<neyin>[\w-]+))\s+is\s+)?(?:his|her|its|their|the)\s+(?:only|sole|single|one)\s+(?:(?:non-natural|unnatural|artificial|man-made|saturated|distinct|bright|vivid|bold|unusual|striking|true|strong|real)\s+)*(?:colou?r|hue|shade)\b"
                        r"(?:\s+(?:that\s+is\s+|that['’]s\s+)?(?:not\s+(?:found|seen|present)|(?:un)?seen|found|foreign|missing|absent|in|on|of|against)\b[^,.;|]*|\s+is\s+(?:the|an?|his|her|that|from)\b[^,.;|]*)?(?=[,.;|]|$)", re.I)
_BOYUNDA = re.compile(r"[,;]\s+(?:and\s+)?(an?)\s+(?:(?:single|lone|solitary)\s+)?((?:(?!(?:and|with|of|in|on|from|to|the)\b)[\w-]+,?\s+){0,4}(?:scarf|shawl|bandana|neckerchief|kerchief|necklace|pendant|amulet))\s+"
                      r"(?:(?:is|hangs|sits|rests)\s+)?(?:(?:\w+ly)\s+)?(?:wraps|wrapped|wound|tied|knotted|draped|loops|looped|slung)?\s*(?:\w+ly\s+)?(?:around|at|from|over)\s+(his|her)\s+(neck|shoulders|throat)(?=\s*[,.;|]|$)", re.I)


# "; a single mustard yellow scarf provides a single vivid accent among the earthy tones" (Çanakkale provası), "; a single bright orange wool collar stands out against
# the muted earth tones" (21:00 videosu, 31 Aralık): vurgu cümlesi yerine parçanın kendisi yazılır, aynı parça sıralamada varsa hiç yazılmaz.
_VURGU = re.compile(r"[,;]\s+(?:and\s+)?(an?)\s+(?:(?:single|lone|solitary)\s+)?((?:(?!(?:and|with|of|in|on|that|which)\b)[\w-]+,?\s+){1,5}?)(?:that\s+|which\s+)?"
                    r"(?:(?:provides?|adds?|offers?|gives?|creates?|forms?|makes?|brings?)\s+(?:an?|the|his|her)\s+"
                    r"(?:(?!(?:and|with)\b)[\w-]+\s+){0,4}?(?:accent|contrast|pop|splash|touch|note|highlight|spot)\b|(?:stands?|pops)\s+out\b|(?:serves?|acts?)\s+as\b|contrasts?\b)[^,.;|]*", re.I)
_BOYUN_ESYASI = re.compile(r"\b(?:scarf|shawl|bandana|neckerchief|kerchief)$", re.I)


def renk_notu(metin: str) -> str:
    """"...; a single teal scarf wraps around his neck, the only color not found in nature." -> "..., and a teal scarf around his neck."."""
    def vurgu(x: re.Match) -> str:
        ad = x[2].strip()
        if re.search(rf"\b{ad.split()[-1]}\b", x.string[:x.start()], re.I):
            return ""               # "a linen shirt with an orange wool collar, ...; a single bright orange wool collar stands out ...": ikinci yaka çizdirir
        kim = "her" if re.search(r"\b(?:\w*woman|girl|lady|she|her)\b", x.string[:x.start()], re.I) else "his"
        return f", {'an' if ad[0].lower() in 'aeiou' else 'a'} {ad}{f' around {kim} neck' if _BOYUN_ESYASI.search(ad) else ''}"

    def yaz(m: re.Match) -> str:
        c = _VURGU.sub(vurgu, m[0]) if re.search(r"\bwearing\b", m[0]) else m[0]
        # "wearing a teal shirt ...; the shirt is the only non-natural colour in his outfit" (uçurtmasını yamalayan adam, 18:00 videosu, 2 Ocak): adı yeni geçen parça silinmez
        c = _RENK_NOTU.sub(lambda m, c=c: m[0] if m["neyin"] and not re.search(rf"\b{re.escape(m['neyin'])}\b", c[:m.start()], re.I) else "", c)
        return _BOYUNDA.sub(lambda x: f", {'an' if x[2][0].lower() in 'aeiou' else 'a'} {x[2]} around {x[3]} {x[4]}", c) if re.search(r"\bwearing\b", c) else c
    return _TARIF_CUMLESI.sub(yaz, metin)


# Tarif boynuzunu söylemeyince aynı keçi bir sahnede uzun kıvrık, ötekinde kısa boynuzlu, sonuncuda boynuzsuz çizildi (15:00 videosu, 31 Aralık). Boynuzu olan
# hayvanın boynuzu tarifte her zaman yazar; yavruda ve boynuzu zaten yazanda metin değişmez.
_BOYNUZ = {"goat": "two short horns curving back", "ram": "two thick curled horns", "bull": "two short curved horns", "ox": "two short curved horns", "buffalo": "two wide curved horns",
           "stag": "two branched antlers", "reindeer": "two branched antlers", "moose": "two wide flat antlers", "bison": "two short curved horns", "yak": "two long curved horns",
           "antelope": "two long straight horns", "gazelle": "two slender curved horns", "ibex": "two long horns curving back",
           "chamois": "two short upright horns hooked at the tips", "mouflon": "two thick curled horns", "markhor": "two long corkscrew horns", "oryx": "two long straight horns",
           "impala": "two long curved horns", "kudu": "two long spiral horns", "wildebeest": "two wide curved horns", "caribou": "two branched antlers", "saiga": "two short ringed horns"}
_BOYNUZLU = re.compile(r"((?:^|\|\|\||(?:Second|Third)\s+character:)\s*)((?:(?:the|an?|his|her)\s+)?(?:[\w'’-]+,\s+)?(?:(?:the|an?)\s+)?(?:(?!(?:and|with|of|in|on|baby|young|kid|newborn|little|toy|stone|wooden|statue)\b)[\w-]+,?\s+){0,4}?"
                       rf"({'|'.join(_BOYNUZ)}))\b(?!['’-])(?!\s+(?:kid|herder|skin|statue|mask|horn))([^.!?|]*)", re.I)


def boynuzlu(metin: str) -> str:
    """"the goat, a sturdy white goat with a brown patch" -> "the goat, a sturdy white goat with two short horns curving back and a brown patch"."""
    def yaz(m: re.Match) -> str:
        if re.search(r"\b(?:horn(?:s|ed|less)?|antler(?:s|ed)?|polled|kid|calf|lamb|fawn|baby|newborn|cartoon|plush|toy)\b", m[0], re.I):
            return m[0]
        boynuz, ad = _BOYNUZ[m[3].lower()], m[3]
        # Tarif adı virgülden sonra yineler: "the goat, a sturdy white goat with ...". Boynuz son adın yanına yazılır.
        son = list(re.finditer(rf"\b{ad}\b(?!['’-])", m[2] + m[4], re.I))[-1]
        once, sonra = (m[2] + m[4])[:son.end()], (m[2] + m[4])[son.end():]
        if ile := re.match(r"\s+with\s+", sonra):
            return f"{m[1]}{once} with {boynuz} and {sonra[ile.end():]}"
        return f"{m[1]}{once} with {boynuz}{sonra}"
    return _BOYNUZLU.sub(yaz, metin)


# Keçinin boynundaki çan "Key object" diye ayrı eşya yazılınca adamın elinde ve keçinin ağzında, ceviz yerine yumruk kadar çizildi (15:00 videosu, 31 Aralık). Hayvanın
# üstünde duran eşya hayvanın tarifine girer: portresinde de vardır, her sahnede aynı yerde ve boyda durur. Eşyayı biri eline alıyorsa ayrı eşya olarak kalır.
_TAKILAN = r"(?:bells?|cowbells?|collar|name\s+tag|tag|medallion)"
_TAKILAN_ESYA = re.compile(rf"\s*\bKey object:\s*(?:the|an?|its|his|her)\s+((?:[\w-]+\s+){{0,3}}?{_TAKILAN})\b,?\s*([^.!?|]*)[.!?]", re.I)
_HAYVAN_KISI = r"\b((?:Second|Third)\s+character:\s*[^.!?|]*?\b(goat|dog|puppy|cat|kitten|cow|calf|sheep|lamb|ram|donkey|horse|pony|foal|camel|ox|mule|reindeer|llama)\b[^.!?|]*)(?=[.!?])"
_ELE_ALINIR = (r"\b(?:tak|hold|lift|t[iy]|unt[iy]|fasten|unfasten|unhook|remov|ring|hang|put|find|drop|pick|giv|throw|grab|catch|reach|rais|shak|attach|polish|clean|hand|search|pull|cut|unclip|clip|grip|"
               r"clutch|touch|open|carr|los)\w*\s+(?:\w+\s+){0,3}?(?:the|his|her|its|an?)\s+(?:[\w-]+\s+){0,3}?%s\b|\b%s\s+(?:falls|drops|rolls|flies|slips|breaks|lies|snaps|hits|lands)\b|\bfallen\s+%s\b")


def takili_esya(metin: str) -> str:
    """"Second character: the goat, a white goat. Key object: the silver bell, a small silver bell, bright against the goat's white fur." -> "... a white goat, a small silver bell
    hanging from a thin leather collar around its neck." Metin filmin bütünüdür: bütün sahnelerde aynı olur."""
    esya = _TAKILAN_ESYA.search(metin)
    hayvan = re.search(_HAYVAN_KISI, metin, re.I)
    if not esya or not hayvan:
        return metin
    ad, tur = esya[1].split()[-1].lower(), hayvan[2]
    eylem = re.sub(r"(?<=[.!?]) {2,}", " ", _TAKILAN_ESYA.sub(" ", metin))
    # "one hand on the dog's neck. She opens her dusty fist, and the medallion gleams" (kervansaray kazısı, 2 Ocak): topraktan çıkan madalyon köpeğin boynuna asılıyordu; boyun eşyayla aynı cümlede geçmeli
    boynu = rf"\b(?:its|(?:the\s+)?{tur}['’]s)\s+(?:[\w-]+\s+)?neck\b"
    boyunda = any(re.search(boynu, x, re.I) and re.search(rf"\b(?:{ad}|collar)\b", x, re.I) for x in re.split(r"(?<=[.!?|])\s+", metin))
    if not (boyunda or re.search(rf"\b{tur}['’]s\s+(?:[\w-]+\s+){{0,3}}?(?:{ad}|collar)\b", metin, re.I) or re.search(rf"\b(?:neck|{tur}|collar)\b", esya[2], re.I)) or re.search(_ELE_ALINIR.replace("%s", ad), eylem, re.I):
        return metin
    tarif = re.split(r",\s+(?!(?:[\w-]+\s+){0,3}(?:%s)\b)" % ad, esya[2])[0].strip(" ,") or f"a small {esya[1]}"
    tarif = tarif if re.search(rf"\b{ad}\b", tarif, re.I) and re.match(r"an?\s", tarif, re.I) else f"a small {esya[1]}"
    takili = f"{tarif[:1].lower()}{tarif[1:]} around its neck" if ad == "collar" else f"{tarif[:1].lower()}{tarif[1:]} hanging from a thin leather collar around its neck"
    return re.sub(_HAYVAN_KISI, lambda m: m[1] if m[2].lower() != tur.lower() or re.search(rf"\b(?:{ad}|collar)\b", m[1], re.I) else f"{m[1]}, {takili}", eylem, flags=re.I)


# 15:00 videosunda (cy4ya4ut, 1 Ocak) paltonun "teal collar"ı yüzünden köpeğin boynunda bir sahnede turkuaz tasma vardı, öbürlerinde yoktu; aynı şey yerel çizimde de çıktı. Evde beslenen köpeğin tasması tarifine yazılır.
_EVCIL = re.compile(r"\b(?:loyal|faithful|devoted|friendly|companion|pet|family|trusty|beloved)\b", re.I)
_TASMASIZ = re.compile(r"\b(?:stray|wild|homeless|feral|abandoned|street\s+dog|lost|ownerless|collar|leash|harness|bandana|scarf|neckerchief|bell|vest|wearing|robot\w*|toy|plush|stuffed)\b", re.I)
_TASMA_ANILIR = re.compile(r"\b(?:stray|homeless|leash|harness|bandana|sled|sledge|cartoon|animated|claymation|pixel)\b|\b(?:its|(?:dog|puppy)['’]s)\s+(?:[\w-]+\s+)?(?:collar|neck)\b|\bcollar\s+(?:around|on|from)\b", re.I)


def evcil_tasma(metin: str) -> str:
    """"the dog, a loyal brown Labrador Retriever dog, ..." -> "..., with a plain brown leather collar around its neck"."""
    hayvan = next((m for m in re.finditer(_HAYVAN_KISI, metin, re.I) if m[2].lower() in ("dog", "puppy")), None)
    if not hayvan or not _EVCIL.search(hayvan[1]) or _TASMASIZ.search(hayvan[1]) or _TASMA_ANILIR.search(metin):
        return metin
    tarif = hayvan[1].split(":", 1)[1].strip()          # bir sahnede ikinci, öbüründe üçüncü kişidir
    return metin.replace(tarif, f"{tarif}, with a plain brown leather collar around its neck")


# "Plain dark trousers" ana karede koyu gri, yan portrede lacivert çizildi (Susuz Göçebe, 30 Aralık). Eski filmlerde rengi böyle açık kalan tek giysi alt giysiydi
# ("dark trousers", "dark wool trousers"): her karede aynı olsun diye koyu gri yazılır. Rengi ya da derisi yazan ("dark blue", "dark leather") olduğu gibi kalır.
_KOYU_ALT = re.compile(r"\bdark(?:-colou?red)?(?=,?\s+(?:(?:wool|wool+en|cotton|linen|canvas|corduroy|tweed|velvet|work|cargo|uniform|dress|suit|school|long|loose|baggy|wide|slim|narrow|straight|thick|"
                       r"thin|heavy|simple|plain|worn|old|patched|tailored|pleated|ankle-length|knee-length),?\s+){0,3}(?:trousers|pants|skirt)\b)", re.I)


def koyu_gri(metin: str) -> str:
    """"plain dark trousers" -> "plain dark grey trousers": rengi yazmayan koyu alt giysi sahneden sahneye renk değiştirmesin."""
    def yaz(m: re.Match) -> str:
        # "wearing ... dark brown canvas trousers ... Mud splatters against the dark canvas trousers" (226. prova, 1 Ocak): olaydaki pantolon tarifteki kahverengi pantolondur, gri değil
        tur = re.match(r"[^.!?|]*?\b(trousers|pants|skirt)\b", metin[m.end():], re.I)
        anilan = re.search(r"\b(?:the|his|her)\s+(?:[\w-]+\s+)?$", metin[:m.start()], re.I)
        renkli = anilan and tur and re.search(rf"\b(?!(?:dark|pale)\b){_RENK_SOZU}(?:\s+(?!(?:and|with|over|under)\b)[\w-]+){{0,2}}?\s+{tur[1]}\b", metin, re.I)
        return m[0] if renkli else f"{m[0][:4]} grey"
    return _KOYU_ALT.sub(yaz, metin)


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
    lies on the left" gibi yeni bir cümle geliyorsa kalır. "...; she wears a leather bracelet" giysi sıralamasının devamıdır."""
    def giysi(m: re.Match) -> str:
        sira = re.search(r"\bwearing\b([^;]*);", m[0])
        if not sira:
            return m[0]
        return re.sub(r"\s*;\s+(?:he|she|it)\s+(?:also\s+)?wears\s+(?=an?\s)", ", " if " and " in sira[1] else " and ", m[0], flags=re.I)
    metin = _TARIF_CUMLESI.sub(giysi, metin)
    return _TARIF_CUMLESI.sub(lambda m: re.sub(r"\s*;(?=\s+(?!(?:the|he|she|it|they|his|her|its|their)\b))", ",", m[0], flags=re.I), metin)


# Işıkta uçuşan toz havayı pusa çevirir: iki avcı provasının finalinde (31 Aralık) "The light catches the floating dust motes in the air" ve "The atmosphere is
# dusty and calm" çıkınca iki tohumda da siyahlar koyulaştı (30 -> 18, 32 -> 23), kenarlar yüzde 14 keskinleşti, montun üstündeki beyaz benekler gitti. Koşan
# ayağın kaldırdığı, üflenen kitaptan kalkan toz olaydır, büyülü ışıltı da istenmiştir: kalır.
_TOZ = (r"(?:(?:the|a|an|some|tiny|fine|small|faint|light|soft|pale|floating|drifting|dancing|swirling|suspended|stray|few|thin|thread|veil|haze|specks?|layer|of)\s+){0,5}"
        r"(?:dust(?:\s+(?:motes?|particles?|specks?))?|motes?(?:\s+of\s+dust)?)")
_UCUSUR = r"(?:\w+ly\s+)?(?:danc|float|drift|hang|swirl|spin|hover|shimmer|glint|glitter|turn|mov|catch|suspend)\w*"
_ISIKTA = r"(?:light|lamplight|sunlight|daylight|moonlight|beams?|shafts?|rays?|air|glow|atmosphere)"
_UCUSAN_TOZ = re.compile(
    rf"(?:{_TOZ}\s+{_UCUSUR}(?:\s+(?:through|across|past|around)\s+(?:it|(?:his|her|the)\s+(?:face|beam))|\s+.*\b{_ISIKTA}\b.*)?"
    rf"|(?:the|a|his|her)\s+(?:[\w-]+\s+){{0,3}}{_ISIKTA}(?:\s+(?:from|through)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){{0,2}}?[\w-]+)?"
    rf"\s+(?:\w+ly\s+)?(?:catches|reveals|picks\s+out|illuminates|shows)\s+{_TOZ}(?:\s+(?:in|through|around)\s+.*)?"
    rf"|(?:the\s+)?air\s+(?:is|hangs|feels)\s+(?:\w+ly\s+)?(?:dusty|(?:thick|heavy|full|hazy|alive)\s+(?:with|of)\s+{_TOZ}(?:\s+in\s+.*)?)|dusty\s+air)", re.I)
_TOZLU_HAVA = re.compile(r"\b(atmosphere\s+(?:is|feels)\s+)dusty(?:\s+and\s+|,\s+)", re.I)
_CIFT_SIFAT = re.compile(r"\b(heavy|warm|stale|cold|cool|hot|still|dim|low|dark|quiet|thick|soft|pale),\s+(?=[\w-]+\s+(?:air|light|atmosphere)\b)", re.I)
_TOZ_OLAYI = re.compile(r"\b(?:blow|wip|brush|swept|shak|kick|beat|rais|crumbl|collaps|explo|shatter|smash|pound|sawing|carv(?:es|ing)|chisel|hammer)\w*\b|\b(?:sand(?:s|ing)|sweep(?:s|ing)?\s+(?:the|his|her|up|away|off|dust)|"
                        r"(?:glowing|golden)\s+(?:dust|particles|motes|specks)|magic\w*|enchanted|fairy|stardust|cosmic|sandstorm|dust\s+storm|desert)\b", re.I)


def _tozsuz_cumle(cumle: str) -> str:
    """Cümlenin uçuşan tozu anlatan parçası çıkmış hâli; bütünü oysa ""."""
    if not re.search(r"\bdust|\bmotes?\b", cumle, re.I):
        return cumle
    son = cumle[len(cumle.rstrip(".!?")):]
    ilk, *kalan = re.split(r"(,\s+(?:(?:and|while|as)\s+)?|\s+while\s+)", _CIFT_SIFAT.sub(r"\1 ", cumle.rstrip(".!?")))
    yeni, onda = [], False
    for bag, x in zip(["", *kalan[::2]], [ilk, *kalan[1::2]]):
        if _UCUSAN_TOZ.fullmatch(x) or onda and re.match(r"catching\b", x, re.I):
            onda = True
            continue
        yeni.append((bag, x))
        onda = False
    if len(yeni) == 1 + len(kalan) // 2:
        return _TOZLU_HAVA.sub(r"\1", cumle)
    metin = "".join(bag + x for bag, x in [("", yeni[0][1]), *yeni[1:]]) if yeni else ""
    return metin and f"{metin[:1].upper()}{metin[1:]}{son}"


def tozsuz(metin: str) -> str:
    """Işıkta uçuşan tozu anlatan cümleler çıkmış sahne metni. Tozu olay kaldırıyorsa ondan sonrası kalır; önceki yer cümleleri bütün sahnelerde aynı çıkar."""
    if not re.search(r"\bdust|\bmotes?\b", metin, re.I):
        return metin
    parca, yeni, olay = re.split(r"((?<=[.!?])\s+|\s*\|\|\|\s*)", metin), [], False
    for x, ara in zip(parca[::2], [*parca[1::2], ""]):
        olay = olay or bool(_TOZ_OLAYI.search(x))
        y = x if olay else _tozsuz_cumle(x)
        if "|||" in ara:
            olay = False
        if y or not x or "|||" in ara:
            yeni += [y, ara]
    return "".join(yeni)


# "He and the girl strain against the gate ... Their faces are flushed ... A close-up of the face": tek yüz istenince kız hiç çizilmedi, örgülü saçı oğlana geçti
# (31 Aralık, köpekli çocuklar provası). İki yüz birlikte istenir.
_INSAN_IKINCI = re.compile(r"Second character: ((?:the|his|her|their)\s+(?:[\w'’-]+\s+){0,3}?([\w'’-]+)),\s+[^.]*?\b(?:(?:wo)?m[ae]n|boy|girl|child|kid|toddler|teenager|lady|old man|year-old)\b", re.I)
_TEK_YUZE = re.compile(r"\b(?:an?\s+)?(?:(?:extreme|tight|slow|intimate)\s+)?close-?up(?:\s+shot)?(?:\s+(?:of|on)\s+(?:the|his|her|their)\s+(?:faces?|expressions?))?(?=\s*[,.;])", re.I)


def iki_yuz(metin: str) -> str:
    """İki kişinin aynı işi birlikte yaptığı yüz çekimi ikisini birden gösterir."""
    def sahne(x: str) -> str:
        kim = _INSAN_IKINCI.search(x)
        if not kim or "Third character:" in x or not re.search(
                rf"(?:^|[.!?]\s+)(?:(?:He|She|The\s+(?:[\w-]+\s+)?[\w-]+)\s+and\s+(?:{re.escape(kim[1])}|(?:the|his|her)\s+(?:[\w-]+\s+)?{re.escape(kim[2])})"
                rf"|They|Both\s+(?:of\s+them|men|women|boys|girls|children))\s+(?!is\b|are\s+both\s+in\s+the\s+frame)[a-z]+\b", x):
            return x
        return _TEK_YUZE.sub(lambda m: ("" if (b := re.match(r"(a)n?\s", m[0], re.I)) is None else f"{b[1]} ") + ("medium" if b or m[0][0].islower() else "Medium") + " two-shot of both faces", x, count=1)

    return "|||".join(map(sahne, metin.split("|||")))


# "She leans her head closer to the cat's ear ... Close-up shot, ... the whole face and both hands in the frame" (197. deneme, 31 Aralık): tek yüz istenince kedi iki gövdeli ve kadının
# mavi bluzunun koluyla çizildi. "Medium two-shot, her whole face and the whole head of the cat side by side" ile tek ve kendi tüyünde bir kedi çıktı.
_YUZLU_HAYVAN = ("cat|kitten|dog|puppy|horse|foal|pony|donkey|goat|lamb|sheep|fox|wolf|bear|cub|rabbit|cow|calf|deer|fawn|lion|lioness|tiger|leopard|cheetah|elephant|monkey|otter|seal|dolphin|camel|"
                 "llama|owl|falcon|eagle|parrot")
_HAYVAN_IKINCI = re.compile(rf"Second character:\s*(?:the|his|her|their)\s+(?:[\w'’-]+\s+){{0,3}}?({_YUZLU_HAYVAN}),", re.I)
_YANASIR = (r"(?:leans?|presses|rests?|nuzzles|kisses|hugs|whispers|strokes|pets|touches|holds|cradles|lays|lowers|buries|scratches|embraces|cuddles|brushes|cups|brings|puts|places)\b")


def hayvanla_yuz_yuze(metin: str) -> str:
    """Hayvana sokulan kahramanın yüz çekimi ikisinin yüzünü birden gösterir."""
    def sahne(x: str) -> str:
        hayvan = _HAYVAN_IKINCI.search(x)
        if not hayvan or "Third character:" in x or not (is_ := re.search(rf"(?:^|[.!?]\s+)(He|She)\s+(?:\w+ly\s+)?{_YANASIR}[^.!?]*?\b{hayvan[1]}\b", x)) or not (yuz := _TEK_YUZE.search(x)):
            return x
        son = next((m.start() for m in re.finditer(r"[.!?](?=\s|$)", x[yuz.end():])), len(x) - yuz.end()) + yuz.end()
        kamera = re.sub(r",\s*(?:the|his|her)\s+whole\s+(?:face|head)\b[^,.;]*", "", x[yuz.end():son])
        ikisi = f"{'his' if is_[1] == 'He' else 'her'} whole face and the whole head of the {hayvan[1].lower()} side by side in the frame"
        bas = "medium" if yuz[0][0].islower() and not re.match(r"an?\s", yuz[0], re.I) else "Medium" if not re.match(r"an?\s", yuz[0], re.I) else f"{yuz[0][0]} medium"
        return f"{x[:yuz.start()]}{bas} two-shot{kamera}, {ikisi}{x[son:]}"

    return "|||".join(map(sahne, metin.split("|||"))) if _HAYVAN_IKINCI.search(metin) else metin


# "He gently tips the bucket, letting a cool stream flow over the animal ... A waist-up medium shot" (kovalı çocuk, 1 Ocak 21:00): yerdeki köpek "everything below the chest is outside the frame"
# denen karede istendi. "The cat drags the bowl across the tiles", "the dog lies at his feet" de öyledir. Yerde olup biten iş baştan ayağa çekimle görünür; diz çökenin yanındaki zaten kadrajdadır.
_BEL_USTU = re.compile(r"\b(?:an?\s+|the\s+)?(?:(?:waist|chest)[- ]up(?:\s+medium)?(?:\s+shot)?|medium(?:\s+close-?up)?\s+shot|medium\s+close-?up|(?:tight\s+|close\s+)shot|close-?up(?:\s+shot)?)\b(?!\s+(?:of|on)\b)", re.I)
_YUKARIDA = re.compile(r"\b(?:(?:in|into|from|on|onto|against)\s+(?:his|her|their|the\s+[\w-]+['’]s)\s+(?:[\w-]+\s+)?(?:arms?|lap|shoulders?|chest|palms?|hands?|knees?|head|neck|back|coat|jacket|hat|pocket)|kneels?|kneeling|crouch\w*|"
                       r"squat\w*|(?:he|she)\s+(?:sits|lies)|sitting|seated|(?:on|onto|in|into|from)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}?"
                       r"(?:table|desk|counter|bench|bed|couch|sofa|armchair|chair|shelf|windowsill|sill|roof|branch|tree|saddle|cage|perch|piano|water|sea|lake|river|pool)|"
                       r"cradl\w+|hugs?|hugging|embrac\w+|carr(?:y|ies|ying)|picks?\s+up|scoops?)\b", re.I)


def yerdeki_is(metin: str) -> str:
    """Yerdeki hayvanla geçen olay bel üstü çekimle istenmişse baştan ayağa çekilir."""
    from otonom_denetci import _insan
    from otonom_kareler import _HAYVAN_ADI, _KUS_ADI, KAMERA

    hayvan = rf"(?:{'|'.join(sorted(map(re.escape, _HAYVAN_ADI - _KUS_ADI), key=len, reverse=True))}|puppy|animal|creature|beast)"
    yerde = re.compile(
        rf"\b{hayvan}\b(?!['’-])(?:,[^,.;]*,)?\s+(?:\w+ly\s+)?(?:lies|sleeps|waits|stands|drags|walks|trots|runs|steps|limps|approaches|crosses|follows|circles|sniffs|shivers|trembles|curls|rolls)\b(?:[^.;]*\b(?:at\s+(?:his|her)\s+feet|"
        rf"(?:across|over|on|along)\s+the\s+(?:[\w-]+\s+){{0,2}}?(?:floor|ground|tiles|carpet|rug|cobblestones|pavement|planks?|snow|sand|grass|stones|mud)))\b|"
        rf"\b(?:tips|tilts|pours|empties|sprinkles|splashes)\b[^.;]*\b(?:over|onto|on)\s+the\s+(?:[\w-]+\s+){{0,2}}?{hayvan}\b|"
        rf"\b(?:bends|leans|reaches|lowers)\b[^.;]*\b(?:down|toward|towards|to)\b[^.;]*\bthe\s+(?:[\w-]+\s+){{0,2}}?{hayvan}\b[^.;]*\b(?:at\s+the\s+bottom|at\s+(?:his|her)\s+feet|on\s+the\s+(?:[\w-]+\s+)?(?:floor|ground|stones))\b", re.I)
    sahneler = metin.split("|||")
    if not _insan(re.split(r"(?<=[.!?])\s+", sahneler[0].strip())[0]) or not yerde.search(metin):
        return metin
    ayri = [re.split(r"(?<=[.!?])\s+", x) for x in sahneler]
    ortak = yinelenen([[c.strip() for c in x] for x in ayri])
    for i, cumleler in enumerate(ayri):
        olay = " ".join(c for c in cumleler if c.strip() not in ortak and not KAMERA.search(c) and not _YAN_TARIFI.match(c))
        if not yerde.search(olay) or _YUKARIDA.search(olay):
            continue
        j = next((j for j, c in enumerate(cumleler) if KAMERA.search(c)), None)
        if j is not None and (m := _BEL_USTU.search(cumleler[j])):
            cumleler[j] = f"{cumleler[j][:m.start()]}{'A' if m[0][0].isupper() else 'a'} full-body shot{cumleler[j][m.end():]}"
            sahneler[i] = " ".join(cumleler)
    return "|||".join(sahneler)


# "A 6-month-old baby wrapped in a yellow blanket": giysisi yazılmayan bebek çıplak omuzlu, battaniyesi pantolon ve terlik olarak çizildi (31 Aralık, bebek provası).
_KUNDAK = re.compile(r"\b(?P<kim>(?:baby|infant|newborn)(?:\s+(?:boy|girl))?)(?P<bag>,?(?:\s+(?:is|lies|sleeps))?)\s+(?:\w+ly\s+)?(?:wrapped|swaddled|bundled)(?:\s+up)?\s+in\s+"
                     r"(?P<ne>an?\s+(?:(?!(?:and|or|with|in|of)\b)[\w-]+\s+){0,4}?blanket)\b(?=\s*(?:[,.;]|$)|\s+(?:and(?!\s+(?:an?|the|his|her)\b)|in|on|as|while)\b)", re.I)
_BEBEK_GIYSISI = re.compile(r"\b(?:onesie|bodysuit|romper|pajamas|pyjamas|gown|sweater|dress|shirt|jumper|overalls|clothes|suit|wearing|dressed)\b", re.I)


def kundakli(metin: str) -> str:
    """"A baby wrapped in a yellow blanket" -> "a baby in a white long-sleeved onesie, snugly swaddled in a yellow blanket that covers both legs and feet". Sahnede bir kez yazılır."""
    def sahne(parca: str) -> str:
        if "snugly swaddled" in parca:
            return parca
        ilk = next((m for m in re.finditer(r"[^.!?]+", parca) if _KUNDAK.search(m[0]) and not _BEBEK_GIYSISI.search(m[0])), None)
        return parca if not ilk else parca[:ilk.start()] + _KUNDAK.sub(
            lambda k: f"{k['kim']}{k['bag']} in a white long-sleeved onesie, snugly swaddled in {k['ne']} that covers both legs and feet", ilk[0], count=1) + parca[ilk.end():]

    return "|||".join(map(sahne, metin.split("|||")))


# "He pours hot water from the kettle into a tin cup": altı karenin altısında su çaydanlığın gövdesinden, kapağından ya da sapından aktı, çıktığı yeri söyleyen dört ayrı söz de
# tutmadı (31 Aralık, bebek provası). Kare dökmeden hemen önceki anı gösterir, suyu klip döker. Kabı yazılmayan ve sıvı olmayan (kum, un, ışık) dökülüşe dokunulmaz.
_SIVI = r"(?:water|tea|coffee|milk|oil|wine|juice|soup|broth|honey|syrup|ink|beer|ale|cider|vinegar|medicine|potion|liquid|cocoa|chocolate|(?:molten|melted)\s+[a-z]+)"
_KAP = (r"(?:(?P<{0}agzi>kettle|tea\s?pot|coffee\s?pot|watering\s+can|oil\s?can)|(?P<{0}kenari>jug|pitcher|carafe|ewer|decanter|bucket|pail|pan|saucepan|pot|ladle|crucible|bowl|basin|mug|cup|glass|beaker)|"
        r"(?P<{0}boynu>bottle|flask|canteen|vial|jar|waterskin|thermos|gourd|jerrycan))\b"
        r"(?=\s*(?:[,.]|$|(?:and|while|as|with|of|into|onto|over|on|in|at|from|by|before|until|then|held|that|high|slowly|carefully|gently|above|toward|to)\b))")
_SIFAT = r"(?:(?!(?:and|or|with|of|in|on|into|onto|over|from|out|while|as|then|to)\b)[\w'’-]+\s+){0,4}?"
_BELIRTEC = r"(?:the|an?|his|her|its|their|each|one|two|three|\w+['’]s)\s+"
_DOKER = re.compile(rf"\b(?:pours|pouring|pour)\s+(?:out\s+)?(?:some\s+|{_BELIRTEC})?{_SIFAT}(?P<sivi>{_SIVI})\b(?P<kalan>[^.;!?]*)", re.I)
_HEDEF = re.compile(rf"\b(?P<yon>into|onto|over)\s+(?P<kimin>{_BELIRTEC}){_SIFAT}(?P<hedef>[a-z]+)\b(?=\s*(?:,|$|(?:and|while|as|with|of|from|on|in|at|for|before|beside|beneath|under|near|until|then|held|that|where)\b))", re.I)
_KAPTAN = re.compile(rf"\b(?:from|out\s+of)\s+{_BELIRTEC}{_SIFAT}{_KAP.format('')}", re.I)
_ELDEKI_KAP = re.compile(rf"\b(?:lifts?|tilts?|tips?|raises?|picks\s+up|takes?|grabs?|holds?|holding|lifting|tilting|tipping|raising)\s+{_BELIRTEC}{_SIFAT}{_KAP.format('')}", re.I)
_TUTULUR = re.compile(r"(?:cup|mug|glass|goblet|teacup|beaker|jar|flask|vial|bottle|bowl)$", re.I)
_TEK_ELLE = re.compile(r"(?:kettle|tea\s?pot|coffee\s?pot|jug|pitcher|carafe|ewer|decanter|ladle|cup|mug|glass|beaker|bottle|flask|canteen|vial|jar|thermos|gourd)$", re.I)
_DURDUGU_YER = re.compile(r"\b(?:hands?|hold\w*|held|table|counter|desk|bench|tray|shelf|floor|ground|stove|stone|rock|sill|lap|saucer)\b", re.I)
_ARADA = re.compile(r"[\s,]*(?:(?:and|then|while)\b[\s,]*)*(?:\w+ly\s+)?$", re.I)
_BEDENE = re.compile(r"(?:heads?|hair|hands?|palms?|face|back|shoulders?|chest|feet|body|skin|fur|wounds?|mouth|eyes?)$", re.I)


def dokmeden(olay: str) -> str:
    """Yalnız kareye giden metinde: "He pours hot water from the kettle into a tin cup" -> "He holds the kettle by its handle in one hand and a tin cup in the other, his eyes on
    the cup. The kettle has only one spout." Son cümle olmayınca bardağın yanına ikinci bir ağız çizildi, "its spout turned toward the cup" da onu çağırdı."""
    def cumle(m: re.Match) -> str:
        x, son = m[0][:-1], m[0][-1]
        d = _DOKER.search(x)
        if not d or re.search(r"\bthey\b|\bpour\s", x, re.I):
            return m[0]
        eldeki, kaynak, hedef = _ELDEKI_KAP.search(x[:d.start()]), _KAPTAN.search(d["kalan"]), _HEDEF.search(d["kalan"])
        bitisik = eldeki and _ARADA.match(x[eldeki.end():d.start()])
        kap = kaynak or bitisik and eldeki
        if not kap or not hedef or _BEDENE.search(hedef["hedef"]):
            return m[0]
        ad, bardak = (y.lower() for y in (kap["agzi"] or kap["kenari"] or kap["boynu"], hedef["hedef"]))
        if ad == bardak:
            return m[0]
        bas = eldeki.start() if bitisik and (not kaynak or ad in eldeki[0].lower().split()) else d.start()
        kuyruk = d["kalan"][max(hedef.end(), kaynak.end() if kaynak else 0):]
        yeri = re.match(r"(?:\s+(?:on|in|at|near|beside|under|held\s+(?:by|in))\s+(?:(?!\b(?:while|as|and|with)\b)[^,])+(?=,|$|\s(?:while|as|and|with)\b))?", kuyruk, re.I)[0].rstrip()
        kabi = re.sub(r"^(?:from|out\s+of|picks\s+up|\w+)\s+", "", kap[0], flags=re.I)
        neye, cogul = hedef[0].split(None, 1)[1], bardak.endswith("s") and not bardak.endswith("ss")
        iye = {"he": "his", "she": "her"}.get(x.split()[0].lower())
        fiil, bakis = "holding" if re.match(r"\w+ing\b", x[bas:], re.I) else "holds", f", {iye} eyes on the {bardak}" if iye else ""
        sap = " by its handle" if kap["agzi"] or re.search(r"(?:jug|pitcher|ewer|bucket|pail|pan|pot|ladle)$", ad) else ""
        # Cam şişenin, potanın, kepçenin içi görünür: "a glass flask of blue liquid"
        kabi += f" of {re.sub(r'^(?:the|an?|his|her|some) ', '', x[d.start():d.end('sivi')].split(None, 1)[1], flags=re.I)}" if kap["boynu"] or ad in ("crucible", "ladle", "glass", "beaker") else ""
        # "A tin cup stands on the table. He pours ...": yeri söylenmiş bardak ele verilmez
        yerde = yeri or hedef["yon"].lower() != "into" or cogul or not _TUTULUR.search(bardak) or not _TEK_ELLE.search(ad) or _DURDUGU_YER.search(x) or re.search(
            rf"\b{bardak}\b", olay[:m.start()], re.I)
        tutar = f"{fiil} {kabi}{sap} above {neye}{yeri}" if yerde else f"{fiil} {kabi}{sap} in one hand and {neye} in the other"
        kuyruk = kuyruk[len(yeri):]
        virgul = "," if bakis and re.match(r"\s(?:while|as|and)\s", kuyruk, re.I) else ""
        return re.sub(r"\b\w+ly\s+$", "", x[:bas], flags=re.I) + f"{tutar}{bakis}{virgul}{kuyruk}{son}{f' The {ad} has only one spout.' if kap['agzi'] else ''}"

    return re.sub(r"[^.!?]+[.!?]", cumle, olay)


# "He lifts the grandson into his arms, the boy's small hands clutching the goat's fur" (15:00 videosu, 31 Aralık): çocuk havadayken yerdeki keçinin kürkünü tutsun diye keçi de adamın
# kucağına çıktı, yerde ikinci bir çocuk belirdi. O söz düşer; cümlede hayvanı başka anan yoksa yanlarında durduğu yazılır. Atın sırtına kaldırılan çocuğa dokunulmaz.
_BUYUK_HAYVAN = "wolf|dog|bear|horse|stallion|mare|foal|deer|stag|doe|goat|sheep|ram|ewe|cow|bull|calf|ox|yak|bison|buffalo|camel|donkey|mule|pony|llama|alpaca|moose|elk|reindeer"
_KUCAGA_KALKAN = re.compile(r"\b(?:lifts|hoists|picks|scoops|swings|gathers|sweeps)\s+(?:up\s+)?(?:(?:the|his|her)\s+(?:(?!(?:and|from|of)\b)[\w-]+\s+){0,3}?(?:boy|girl|child|kid|toddler|baby|son|daughter|grandson|granddaughter|"
                            r"brother|sister|nephew|niece)|him|her)\s+(?:up\s+)?(?:(?:in|into)\s+(?:his|her)\s+(?:strong\s+)?arms|(?:off|from)\s+the\s+(?:ground|floor|snow|grass|sand)|high|up)\b", re.I)
_HAYVANI_TUTAR = re.compile(r"\s*,?\s+(?:(?:and|as|while)\s+)?(?:(?:the|his|her)\s+(?:[\w-]+['’]s\s+)?(?:(?!(?:and|as|while)\b)[\w-]+\s+){0,2}?[\w-]+\s+(?:is\s+|are\s+)?(?:\w+ly\s+)?)?"
                            r"(?:clutch|grip|grab|hold|touch|strok|pat(?=s|t)|pet(?=s|t)|hug|cling)[a-z]*\s+(?:(?:on|onto|to)\s+)?(?:the|his|her|its)\s+(?:(?!(?:and|of|with|toy|wooden|stuffed|plush|carved)\b)[\w-]+\s+){0,2}?"
                            rf"(?P<hayvan>{_BUYUK_HAYVAN})\b(?:['’]s?\s+(?:(?!(?:and|as|while)\b)[\w-]+\s+){{0,2}}?(?:fur|coat|back|necks?|mane|hair|horns?|head|ears?|collar|flank|side|wool|tail|muzzle|nose))?"
                            r"(?=\s*(?:[,.;]|$|(?:and|as|while)\b))", re.I)


def havadaki_el(metin: str) -> str:
    """"He lifts the grandson into his arms, the boy's hands clutching the goat's fur as they step off." -> "He lifts the grandson into his arms, the goat standing beside them as they step off."."""
    def yaz(c: re.Match) -> str:
        cumle = c[0]
        if not (k := _KUCAGA_KALKAN.search(cumle)) or re.match(r"\s+(?:to|onto|on|toward|towards)\b", cumle[k.end():], re.I) or not (h := _HAYVANI_TUTAR.search(cumle, k.end())):
            return cumle
        ad = h["hayvan"].lower()
        oteki = re.search(rf"\b{ad}\b(?!['’])", f"{cumle[:h.start()]} {cumle[h.end():]}", re.I)
        return f"{cumle[:h.start()]}{'' if oteki else f', the {ad} standing beside them'}{cumle[h.end():]}"
    return re.sub(r"[^.!?|]+", yaz, metin)


# "He kneels at the fountain" (yana dönük sokak sahnesi, 31 Aralık): iki tohumun ikisinde de adam havuzun içine, suya diz çöktü
_CESMEDE_COKER = re.compile(r"\b(?P<cok>(?:kneel|crouch|squat)(?:s|es|ing)?(?:\s+down)?)\s+(?:at|by|beside|near|next\s+to|before|in\s+front\s+of)\s+(?P<ad>(?:the|an?)\s+(?:(?!(?:and|of|edge|rim)\b)[\w-]+\s+){0,3}?fountain)\b"
                            r"(?!['’]|\s+(?:pen|edge|rim|steps?|statue|wall)\b)(?P<son>\s*[,.;!?|]|)", re.I)


def havuz_disinda(metin: str) -> str:
    """"He kneels at the fountain and ..." -> "He kneels on the ground in front of the fountain, outside its basin, and ..."."""
    return _CESMEDE_COKER.sub(lambda m: f"{m['cok']} on the ground in front of {m['ad']}, outside its basin{m['son'] or ('' if m.end() == len(metin) else ',')}", metin)


# "He shoves the massive boat forward ... Three-quarter front tracking shot showing the whole face" (21:00 videosu, 31 Aralık): önden istenince çocuk kayığın içine konup kameraya
# yürütüldü, kayık film boyunca hiç itilmedi. Yandan ve bütünüyle istenince üç çizimin üçünde kıyıda durup kayığı itti.
_BINILEN = r"boat|rowboat|canoe|raft|dinghy|kayak|skiff|barge|cart|wagon|carriage|chariot|sled|sledge|sleigh|minecart|car|van|truck|lorry|bus|jeep|taxi|tractor|motorcycle|motorbike"
_MOTORLU = r"car|van|truck|lorry|bus|jeep|taxi|tractor|motorcycle|motorbike"
_AGIR_IS = re.compile(rf"\b(?P<fiil>shov|push|pull|drag|haul|heav|tow|lug)(?P<cekim>e?s|ing|e?)\s+(?:the|an?|his|her|their)\s+"
                      r"(?:(?!(?:and|or|with|from|over|into|onto|in|on|across|out|off|up|down|through|along|towards?|to|at|by|under|behind|past|aboard|toy|model|small|tiny|little|miniature|paper)\b)[\w'’-]+\s+){0,3}?"
                      rf"(?:(?:wheels?|stern|bow|back|side|rear|end|hull)\s+of\s+(?:the|an?|his|her|their)\s+(?:[\w-]+\s+){{0,2}}?)?(?P<ne>{_BINILEN}|boulder|tree\s+trunk|cannon|millstone"
                      r"|(?:(?<=massive\s)|(?<=huge\s)|(?<=giant\s)|(?<=heavy\s)|(?<=enormous\s)|(?<=fallen\s)|(?<=trembling\s))(?:stone|rock|log|beam|block|statue|crate|chest|barrel|wardrobe|piano|anchor))\b"
                      r"(?!['’]|-|\s+(?:doors?|windows?|seats?|keys?|horns?|hoods?|trunks?|wheels?|ropes?|hooks?|mirrors?|lids?|over\b))(?![^.!?;]*\b(?:oars?|paddles?|poles?)\b)", re.I)
_AGIR_OZNE = re.compile(r"(?:^|[,;]\s+|\b(?:and|as|while)\s+)(?:he|she|they|both|(?:the|his|her|two|three|an?)\s+(?:[\w'’-]+\s+){0,3}?(?:m[ae]n|wom[ae]n|boys?|girls?|child|children|kids?|friends|villagers|brothers?|sisters?|"
                        r"(?:grand)?(?:father|mother|son|daughter)s?|apprentice|fisherm[ae]n|farmers?|soldiers?|sailors?|workers?|robot|knight|captain))\b(?![^,;.]*\b(?:sits?|rides?|aboard|inside)\b)", re.I)
_KAMERA_SOZU = re.compile(r"(?<=[.!?]\s)[^.!?|]*\b(?:shot|close-?up)\b[^.!?|]*[.!?]", re.I)
_YANDAN = re.compile(r"\b(?:side|profile|behind|aerial|overhead|bird['’]s|drone|top-down|insert|macro)\b", re.I)


def agir_is(metin: str) -> str:
    """Ağır bir şeyi iten ya da çeken kişinin sahnesi yandan çekilir, itilen şey bütün görünür: "He shoves the massive boat ..." -> "Medium wide shot from the side: the whole boat ..."."""
    def sahne(x: str) -> str:
        for m in _AGIR_IS.finditer(x):
            on = re.split(r"[.!?|]\s", x[:m.start()])[-1]
            if _AGIR_OZNE.search(on) and not (re.fullmatch(_MOTORLU, m["ne"], re.I) and m["fiil"].lower() in ("pull", "drag", "haul")):
                break
        else:
            return x
        kamera = [k for k in _KAMERA_SOZU.finditer(x) if k.start() > m.start()]
        if not kamera or any(_YANDAN.search(k[0]) for k in kamera):
            return x
        ne = re.sub(r"\s+", " ", m["ne"].lower())
        kim = ("every", "characters") if re.search(r"\b(?:Second|Third) character:", x) or m["cekim"] in ("", "e") else ("the whole", "character")
        yandan = (f"Medium wide shot from the side: the whole {ne} and {kim[0]} character in the frame, seen in profile" +
                  (f", the {kim[1]} on the ground outside the {ne}." if re.fullmatch(_BINILEN, ne) else "."))
        for i, k in reversed(list(enumerate(kamera))):
            x = x[:k.start()] + (yandan if i == 0 else "") + x[k.end():]
        return re.sub(r"  +", " ", x)

    return "|||".join(map(sahne, metin.split("|||")))


# "About 1.78 m tall" (09:00 videosu, 31 Aralık): cümleyi noktada bölen kurallar tarifi "1." yerinde kesiyordu; giysi, ayakkabı ve renk notu kuralları o filmde hiç çalışmadı.
_ONDALIK_BOY = re.compile(r"\b(\d)\.(\d{1,2})(\s*-?\s*)(?:m|met(?:er|re)s?)\b(?=[\s,;.-])", re.I)


def tam_boy(metin: str) -> str:
    """"about 1.78 m tall" -> "about 178 cm tall"."""
    return _ONDALIK_BOY.sub(lambda m: f"{round(float(f'{m[1]}.{m[2]}') * 100)}{'-' if '-' in m[3] else ' '}cm", metin)


# "A man in his 50s with long wavy gray hair, a long gray beard, a dark red wool tunic ..., and weathered leather boots; a soft flat cap sits on his head" (Leonardo provası, 31 Aralık):
# "wearing" yazmayınca giysiyi arayan bütün kurallar ve denetçinin giysi sorusu susuyordu. 147 filmin on birinde kişi böyle anlatılmış. Sözcük ilk giysinin önüne girer.
_GIYECEK = (r"(?:tunic|shirt|t-shirt|blouse|sweater|jumper|hoodie|cardigan|pullover|jersey|vest|waistcoat|\w*coat|jacket|blazer|dress|gown|robe|kaftan|caftan|kimono|cloak|cape|toga|uniform|suit|overalls|"
            r"dungarees|apron|pyjamas|pajamas|trousers|pants|jeans|skirt|shorts|breastplate|armou?r|tracksuit|cap|hat|beret|beanie|turban|headscarf|scarf|shawl|boots|shoes|sandals|"
            r"(?:cloth|rags?|sheet|hide|pelt|fur)(?=\s+(?:(?:wrapped|draped|tied|slung)\s+)?(?:around|over|about)\s+(?:his|her)\b))")
_GIYECEK_DEGIL = (r"(?:and|with|of|in|on|under|over|holding|carrying|hair|beard|m(?:o)?ustache|stubble|eyes?|eyebrows|face|skin|nose|cheeks|freckles|bun|braids?|pigtails|ponytail|build|scars?|smile|wrinkles|glasses|an?|the|[\w-]+-year-old|"
                  r"(?:boy|girl|m[ae]n|wom[ae]n|child|kid|teen\w*|(?:grand)?(?:mother|father|son|daughter)|sister|brother|lady)(?!['’]))")
_ILK_GIYECEK = re.compile(rf"([,;]\s+(?:and\s+)?|\s+(?:and|with)\s+)(?=(?:an?\s+|his\s+|her\s+)?(?:(?!{_GIYECEK_DEGIL}\b)[\w'’-]+,?\s+){{0,6}}?"
                          rf"{_GIYECEK}\b(?!['’-]|\s+(?:racks?|hooks?|hangers?|buttons?|pockets?|collar|in\s+(?:his|her)\s+hands?)\b))", re.I)
_GIYINMIS = re.compile(rf"\b(?:wear(?:s|ing)?|dressed|clad|naked|shirtless|bare-chested|carrying|holding)\b"
                       rf"|\bin\s+(?:an?\s+|his\s+|her\s+|plain\s+)?(?:(?!(?:his|her|their|early|mid|late|\d0s|teens|\w+ties)\b)[\w-]+,?\s+){{0,6}}?{_GIYECEK}\b", re.I)
_BASINDA = re.compile(r"[,;]\s+(?:and\s+)?(an?\s+(?:(?!(?:and|with|of|in|on)\b)[\w-]+,?\s+){0,4}?(?:cap|hat|beret|beanie|turban|hood|helmet|headscarf|crown|fez|bonnet))"
                      r"\s+(?:sits|rests|perches|is)\s+(?:\w+ly\s+)?(?:up)?on\s+(his|her)\s+head(?=\s*[,.;|]|$)", re.I)


_SONDAKI_BEDEN = re.compile(r"[,;]\s+(?:and\s+)?((?:(?!(?:with|under|over|in)\b)[\w-]+,?\s+){1,3}(?:skin|eyes|hair|beard|hands|cheeks|freckles|wrinkles|build))(?=\s*(?:[.|;]|$))", re.I)


def giyen(metin: str) -> str:
    """"A man ... with long gray hair, a dark red wool tunic and leather boots; a flat cap sits on his head." -> "..., wearing a dark red wool tunic and leather boots, a flat cap on his head."."""
    def yaz(m: re.Match) -> str:
        if re.match(r"\W*Key object\b", m[0], re.I):
            return m[0]             # "Key object: the coat, a small red wool child's coat": dikilen mont kişi değildir, "the coat, wearing a small red ..." yazılıyordu
        c = _BASINDA.sub(r", \1 on \2 head", m[0])
        if not _INSAN_SOZU.search(c) or _INSAN_DEGIL.search(c) or _GIYINMIS.search(c):
            return c
        c = _ILK_GIYECEK.sub(lambda x: " wearing " if x[1].strip().lower() == "with" else ", wearing ", c, count=1)
        # "wearing a brown cloth around his body, weathered skin": beden sözü giysi sayılmasın, önüne geçer
        if (son := _SONDAKI_BEDEN.search(c)) and (yer := re.search(r",?\s+wearing\s", c)):
            c = f"{c[:yer.start()]}, {son[1]}{c[yer.start():son.start()]}{c[son.end():]}"
        return c
    return _TARIF_CUMLESI.sub(yaz, metin)


# "He lies motionless on the sun-drenched stone" dendikten sonra öteki sahnelerde yalnız "The conqueror walks toward him", "He lifts his head slightly" yazılmıştı (Diyojen provası, 31 Aralık):
# ihtiyar ikinci sahnede askerlerin arasında onların zırhıyla, üçüncüde ayakta çizildi. Kalkmadıysa hâlâ yatıyordur ve bu yazılır.
_YATAR = re.compile(r"^(?:[^.,!?|]{0,40},\s+)?(?P<o>he|she)\s+(?:(?:\w+ly|still)\s+)?(?:lies|is\s+lying|sleeps|sprawls|reclines)\b(?!\s+(?:to|about|in\s+(?:wait|ambush))\b)[^.!?|]*?"
                    r"(?P<yer>\s(?:on|in|across|upon)\s+(?:the|a|an|his|her)\s+(?!(?:back|side|stomach|belly|arms?|hands?|lap)\b)(?:(?!(?:and|or|with|while|as)\b)[\w'’-]+\s+){0,3}?"
                    r"(?:stones?|floor|ground|sand|grass|snow|bed|couch|sofa|deck|mat|blanket|straw|hay|pavement|cot|bunk|stretcher|raft|ice|rock))\b", re.I)
# Yatarken de yapılabilen işler; başka bir işi varsa kalkmış sayılır
_YATARKEN = re.compile(r"^(?:he|she)\s+(?:(?:\w+ly|still)\s+)?(?:lies|sleeps|reclines|breathes|blinks|smiles|frowns|squints|sighs|yawns|snores|dreams|whispers|speaks|says|mutters|answers|replies|listens|looks|gazes|stares|"
                       r"glances|watches|remains|stays|(?:opens|closes|shuts)\s+(?:his|her)\s+(?:\w+\s+)?(?:eyes|mouth)|(?:lifts|raises|turns|tilts)\s+(?:his|her)\s+(?:head|face|gaze|eyes|hand|finger|chin))\b"
                       r"(?![^.!?|]*\b(?:and|then|as\s+(?:he|she))\s+(?:\w+ly\s+)?(?:stands?|rises?|gets?|sits?|walks?|runs?|steps?|jumps?|leaps?|climbs?|crawls?|goes|moves|kneels?|leaves?|follows?)\b)", re.I)
_BASKA_ZAMAN = re.compile(r"\bElsewhere\b|\b(?:later|the\s+next\s+(?:day|morning|night)|years|days|hours)\b", re.I)


def yinelenen(sahneler: list[list[str]]) -> set[str]:
    """Olayın değil bütün filmin cümleleri (kahraman, dünya, stil): en az iki sahnede aynen geçenler. "Elsewhere, ..." sahnesi olan filmde dünya cümlesi her sahnede yoktur; "hepsinde geçen"
    diye arandığında dünya olay sanılıyor, film boyu süren işler o filmlerde sessizce yazılmıyordu (1 Ocak)."""
    ortak = set.intersection(*map(set, sahneler))
    return ortak if len(sahneler) < 3 else ortak | {x for x, n in Counter(x for c in sahneler for x in set(c)).items() if n > 1 and not x.startswith("Elsewhere") and " still lies " not in x}


def yatan_kalir(metin: str) -> str:
    """Yatan kahraman sonraki sahnede kalkmadıysa orada da yatar: "The conqueror walks toward him." -> "He still lies on the stone. The conqueror walks toward him."."""
    if not re.search(r"\b(?:lies|lying|sleeps|sprawls|reclines)\b", metin, re.I) or "|||" not in metin:
        return metin
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler)
    yatar, cikti = None, []
    for c in sahneler:
        olay = [i for i, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third) character:|Key object:", x)]
        onceki, yatar = yatar, None
        kendi = [c[i] for i in olay if re.match(r"(?:he|she)\b", c[i], re.I)]
        ilk = next((m for x in kendi if (m := _YATAR.match(x))), None)
        if ilk and all(_YATARKEN.match(x) for x in kendi[kendi.index(ilk.string):]):
            yatar = (ilk["o"].capitalize(), re.sub(r"\s+", " ", ilk["yer"]).strip())
        elif onceki and olay and not ilk and "still lies" not in c[olay[0]] and all(_YATARKEN.match(x) for x in kendi) and not _BASKA_ZAMAN.search(" ".join(c[i] for i in olay)) and (
                kendi or re.search(r"\b(?:him|her)\b|\b(?:lying|reclining|sleeping)\s+(?:man|woman|boy|girl)\b", " ".join(c[i] for i in olay), re.I)):
            yatar = onceki
            c = [*c[:olay[0]], f"{onceki[0]} still lies {onceki[1]}.", *c[olay[0]:]]
        cikti.append(" ".join(c))
    return " ||| ".join(cikti) if any("still lies" in x for x in cikti) else metin


# "clutching the white daisy carefully in his right hand" diyen sahnenin ardından buharın içinden koştuğu sahnede papatya hiç anılmadı, üçüncüde yine elindeydi (192. deneme,
# 31 Aralık): aradaki karede eli boş çizilir. Eşya sonra yine geliyorsa ve arada elini isteyen başka işi yoksa hâlâ elindedir.
_ANA_ESYA = re.compile(r"^Key object:\s*(?P<ad>(?:the|a|an|his|her|its)\s+[^,.!?|]{2,40}),", re.I)
_ELINDE = re.compile(r"\b(?:clutch(?:es|ing)|hold(?:s|ing)|grip(?:s|ping)|grasp(?:s|ing)|carr(?:ies|ying)|clasp(?:s|ing))\s+(?P<ad>(?:the|a|an|his|her|its)\s+[^.!?;|]{2,40}?)\s+(?:(?:\w+ly|tight|close)\s+)?"
                     r"in\s+(?P<o>his|her)\s+(?P<el>(?:(?:right|left)\s+)?(?:hand|fist)|hands)\b(?!\s+(?:and|over)\b)", re.I)
_ELI_DOLU = re.compile(r"\b(?:both\s+(?:hands|arms)|hands?|palms?|fingers?|fists?|arms|climb|crawl|swim|swam|haul|pull|push|lift|dig|row|paddl|play|reach|grab|grip|grasp|open|touch|wip|tie|untie|cup|hold|carr|catch|throw|"
                       r"tear|cut|hammer|sew|writ|paint|draw|pour|knock|hug|embrac|drop|plac|put|lay|lower|hang|give|gave|hand|hid|steer|driv|rid|kneel)(?:s|es|ing|e)?\b", re.I)


_BIRAKIR = re.compile(r"\b(?:drop|plac|put|set|lay|throw|toss|giv|hand|offer|leav|los|slip|slid|releas|let|fall|pick|find|found|spot|discover|stoop|pocket|tuck)(?:s|es|ing|ping|ting)?\b", re.I)


def elinde_kalir(metin: str) -> str:
    """Elinde taşıdığı ana eşya aradaki sahnede anılmamışsa orada da elindedir: "He bursts through the steam." -> "He bursts through the steam. He still holds the white daisy in his right hand."."""
    if "Key object:" not in metin or metin.count("|||") < 2:
        return metin
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler)
    elinde, cikti, degisti = None, [], False
    for i, c in enumerate(sahneler):
        olay = [j for j, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third) character:|Key object:", x)]
        esya = next((m for x in c if (m := _ANA_ESYA.match(x))), None)
        tutar = next((m for j in olay if (m := _ELINDE.search(c[j])) and esya and m["ad"].lower().split()[-1] == esya["ad"].lower().split()[-1]), None)
        kendi = [j for j in olay if re.match(r"(?:he|she)\b", c[j], re.I)]
        soz = " ".join(c[j] for j in olay)
        if tutar and not any(_BIRAKIR.search(c[j].replace(tutar[0], "")) for j in kendi):
            elinde = (esya.string, esya["ad"], tutar["o"].lower(), tutar["el"].lower())
        elif elinde and not esya and kendi and kendi[0] == olay[0] and not re.search(rf"\b{re.escape(elinde[1].split()[-1])}s?\b", soz, re.I) and not _BASKA_ZAMAN.search(soz) and not any(
                _ELI_DOLU.search(c[j]) for j in kendi) and (sonra := next((x for x in sahneler[i + 1:] if elinde[0] in x), None)) and not any(
                    re.match(r"(?:he|she)\b", x, re.I) and re.search(r"\b(?:picks?|finds?|spots?|discovers?|stoops?)\b", x, re.I) for x in sonra):
            c = [*c[:olay[0]], elinde[0], c[olay[0]], f"{'She' if elinde[2] == 'her' else 'He'} still holds {elinde[1]} in {elinde[2]} {elinde[3]}.", *c[olay[0] + 1:]]
            degisti = True
        else:
            elinde = None
        cikti.append(" ".join(c))
    return " ||| ".join(cikti) if degisti else metin


# "She strokes the grey cat's soft fur on the velvet sofa ... against her lap" (197. deneme, 31 Aralık): oturduğu yazılmayınca kadın kanepenin kesik ucuna yarım ilişti. Kucağı olan oturuyordur.
_KUCAK = re.compile(r"\b(?:on|in|against|across|upon)\s+(his|her)\s+lap\b", re.I)
_OTURAK = re.compile(r"\b(?:on|in|across|along)\s+(the\s+(?:[\w-]+\s+){0,2}?(?P<ad>sofa|couch|bed|bench|armchair|chair|stool|swing|steps?|rug|carpet|floor|grass|deck|pier|sand|blanket))\b", re.I)
_DURUSU = re.compile(r"\b(?:he|she)\b[^.!?|]*\b(?:sits?|sitting|seated|kneels?|kneeling|crouch\w*|squat\w*|lies|lying|stands?|standing|reclin\w*|rid(?:es|ing)|driv(?:es|ing)|rows?|rowing|perch\w*|curls?|walks?|runs?)\b", re.I)


def kucakta_oturan(metin: str) -> str:
    """Kucağında bir şey olan kahramanın oturduğu yazılır: "She strokes the cat on the velvet sofa." -> "She sits on the velvet sofa. She strokes the cat on the velvet sofa."."""
    if not _KUCAK.search(metin):
        return metin
    cikti = []
    for s in metin.split("|||"):
        c = re.split(r"(?<=[.!?])\s+", s.strip())
        i = next((j for j, x in enumerate(c) if re.match(r"(?:he|she)\b", x, re.I)), None)
        if i is not None and _KUCAK.search(s) and not _DURUSU.search(" ".join(c[i:])) and (y := _OTURAK.search(" ".join(c[i:]))):
            ic = "in" if y["ad"].lower() in ("armchair", "swing") else "on"
            c.insert(i, f"{c[i].split()[0]} sits {ic} {y[1]}{', both feet on the floor' if y['ad'].lower() in ('sofa', 'couch', 'bench', 'armchair', 'chair') else ''}.")
        cikti.append(" ".join(c))
    return " ||| ".join(cikti)


# "The man lies on the stone" (Diyojen provası, 31 Aralık): iki erkekli sahnede kahramanın kısa adı yalnız "the man" olunca ihtiyarla komutan yer değiştirdi. Sahnede aynı cinsten
# ikinci biri varsa kahraman yaşıyla anılır: "A man in his late 60s" -> "An old man in his late 60s".
_YASLA_ANILAN = re.compile(r"((?:^|\|\|\|)\s*)A\s+(man|woman)(?=\s+in\s+(?:his|her)\s+(?:(?:early|mid|late)[\s-]+)?(?:(?P<genc>twenties|20s)|(?P<yasli>sixties|seventies|eighties|nineties|[6-9]0s))\b)", re.I)
_IKINCININ_BASI = re.compile(r"\bSecond\s+character:\s*(?:the\s+)?([^.!?|]{0,160})", re.I)


def yasiyla_anilan(metin: str) -> str:
    """Yanında aynı cinsten biri olan "A man in his late 60s" -> "An old man in his late 60s". Tarif bütün sahnelerde aynı kalsın diye film birlikte değişir."""
    if not (ikinci := _IKINCININ_BASI.search(metin)) or not (ilk := _YASLA_ANILAN.search(metin)):
        return metin
    kadin, soz = ilk[2].lower() == "woman", "young" if ilk["genc"] else "old"
    cocuk = re.search(r"\b(?:boy|girl|child|kid|baby|toddler|infant|teen\w*|son|daughter|cat|dog)\b", ikinci[1], re.I)
    ayni = not cocuk and re.search(r"\b(?:(?:wo)?m[ae]n|she|her|he|his|lady|(?:grand)?(?:mother|father)|sister|brother|king|queen|soldier|conqueror|beard)\b", ikinci[1], re.I)
    if not ayni or kadin != bool(re.fullmatch(r"woman|women|she|her|lady|(?:grand)?mother|sister|queen", ayni[0], re.I)) or re.search(rf"\b{soz}\s+(?:wo)?man\b", ikinci[1], re.I):
        return metin
    return _YASLA_ANILAN.sub(lambda m: f"{m[1]}{'A young' if m['genc'] else 'An old'} {m[2]}", metin)


# Uçan makinenin iskelesine tırmanan kahramana "moving back in front of him at walking speed" kamerası yazılmıştı: biri tırmanan, biri yürüyen iki adam çizildi (193. deneme,
# 1 Ocak). Dik bir şeye tırmananın önünde geri yürünecek yer yoktur; yandan çekilince tek kişi çıktı.
_DIK = (r"(?:ladder|scaffold(?:ing|s)?|rope(?!\s+bridge)|mast|rigging|wall|tree|trunk|branch(?:es)?|tower|cliff(?:\s+face)?|rock\s+face|rock\s+wall|boulders?|fence|gate|pole|pillar|column|beam|girder|frame|"
        r"net|chain|vines?|drainpipe|pipe|statue|machine|crane|crates?|shelf|shelves|bookcase|chimney|lamppost|well\s+shaft|shaft|ice\s+wall|glacier\s+wall|facade|trellis|haystack)")
_TIRMANIR = re.compile(
    rf"(?:^|(?<=[.!?|]\s))(?P<o>He|She|(?:The|A|His|Her)\s+(?:[\w'’-]+\s+){{1,3}}?)\s*(?:(?:\w+ly|now|still)\s+){{0,2}}"
    rf"(?:climb|clamber|scale|scal|shinn?(?:y|ie)|ascend|descend)(?:s|es|ing)?\s+(?P<yon>(?:up|down|onto|over|along)\s+)?"
    rf"(?P<ne>(?:the|an?|his|her)\s+(?:(?!(?:and|with|from|of|to|toward|towards|stairs?|staircase|steps?)\b)[\w'’-]+\s+){{0,3}}{_DIK})\b(?!\s+(?:steps?|stairs?|path|trail|road))", re.I)
_GERI_YURUYEN = re.compile(
    r"(?<=[.!?]\s)[^.!?|]*?\bshot\b[^.!?|]*?,?\s+(?:the\s+camera\s+)?(?:mov|glid|pull|track|retreat|drift|back|walk)(?:s|es|ing)\s+(?:back(?:wards?)?\s+)?"
    r"(?:just\s+)?(?:in\s+front|ahead)\s+of\s+(?:him|her|it|them)(?:\s+at\s+(?:(?:his|her|its|their|an?|the)\s+)?(?:same\s+)?[\w-]+\s+(?:speed|pace))?[^.!?|]*[.!?]", re.I)


def tirmanan(metin: str) -> str:
    """Dik bir şeye tırmananın önünden geri çekilen yürüyüş kamerası yandan, onunla yükselen kamera olur."""
    def sahne(x: str) -> str:
        t, k = _TIRMANIR.search(x), _GERI_YURUYEN.search(x)
        if not t or not k:
            return x
        kim = t["o"].strip()
        onu = (("her", "her") if re.search(r"\b(?:she|woman|girl|mother|daughter|sister|grandmother)$", kim, re.I) else
               ("his", "him") if re.search(r"\b(?:he|man|boy|father|son|brother|grandfather|sailor|soldier|knight)$", kim, re.I) else ("its", "it"))
        iner = re.match(r"down\b", t["yon"] or "", re.I) or re.search(r"\bdescend", t[0], re.I)
        uzuv = "all its feet" if onu[0] == "its" else "both hands and both feet"
        ne = re.sub(r"^(?:an?|his|her)\s+", "the ", t["ne"], flags=re.I)
        return f"{x[:k.start()]}Medium wide shot from the side, eye-level, {onu[0]} whole face and whole body in the frame, {uzuv} on {ne[0].lower()}{ne[1:]}, the camera {'sinking' if iner else 'rising'} slowly with {onu[1]}.{x[k.end():]}"

    return "|||".join(map(sahne, metin.split("|||"))) if _GERI_YURUYEN.search(metin) else metin


# "The peregrine falcon dives ... The wind from the falcon's passage stirs the mustard yellow scarf around his neck" (198. deneme, 1 Ocak): "his" kuşun sanıldı, atkı bir de şahinin
# boynuna takıldı. Hayvanı anlatan cümlenin ardından, kişi yeniden anılana kadar giysi ve omuz onun adıyla yazılır.
_KAHRAMANI_INSAN = re.compile(r"^\s*(?:(?:A|An|The)\s+)?(?:[\w'’-]+\s+){0,5}?(man|woman|boy|girl)\b(?!['’]s)", re.I)
_HAYVANI_ANLATAN = re.compile(rf"^(?:The|An?|His|Her)\s+(?:(?!(?:man|woman|boy|girl|child|of|in|on|with|from)\b)[\w-]+\s+){{0,3}}?(?:{_YUZLU_HAYVAN}|hawk|gull|seagull|crow|raven|pigeon|dove|swan|stork|bird|bull|ox|calf|"
                          r"donkey|duck|goose|rooster|hen)(?!['’]s?\s)\b", re.I)
_KISIYI_ANAN = re.compile(r"^(?:(?:[A-Z][\w'’-]*\s+){0,2}?(?:He|She|They|I|You)|(?:The|A|An|His|Her)\s+(?:[\w-]+\s+){0,3}?(?:man|woman|boy|girl|child|character))\b")
_INSANIN = re.compile(r"\b(?P<z>his|her)(?=\s+(?:(?!(?:and|or|as|the|of|in|on|with|its|own)\b)[\w-]+\s+){0,3}?(?P<ne>neck|shoulders?|jaw|cheeks?|forehead|sleeves?|scarf|coat|jacket|shirt|sweater|dress|"
                      r"cloak|parka|vest|apron|trousers|hat|cap|gloves?|boots?|lap|palms?|fingers?|fingertips|wrists?)\b)", re.I)
_IKINCI_KISI_VAR = re.compile(r"\b(?:Second|Third) character:\s*(?:the|his|her)\s+(?:[\w'’-]+\s+){0,3}?(?:man|woman|boy|girl|child|baby|grand\w+|mother|father|son|daughter|friend|brother|sister)\b", re.I)


def hayvandan_sonra(metin: str) -> str:
    """"The falcon dives. The wind stirs the scarf around his neck." -> "... around the man's neck." """
    kim = _KAHRAMANI_INSAN.search(metin)
    if not kim or _IKINCI_KISI_VAR.search(metin):
        return metin
    onunki = " ".join(re.findall(r"\b(?:Second|Third) character:[^.!?|]*", metin, re.I)).lower()       # atkısı olan köpeğin atkısı kişiye geçmez
    ad, onun = kim[1].lower(), {"man": "his", "boy": "his"}.get(kim[1].lower(), "her")

    def sahne(x: str) -> str:
        c, hayvan = re.split(r"((?<=[.!?])\s+)", x), False
        for i in range(0, len(c), 2):
            if hayvan and not _KISIYI_ANAN.match(c[i]) and not _HAYVANI_ANLATAN.match(c[i]):
                c[i] = _INSANIN.sub(lambda m: f"{'T' if m[0][0].isupper() else 't'}he {ad}'s" if m["z"].lower() == onun and m["ne"].lower() not in onunki else m[0], c[i])
            hayvan = bool(_HAYVANI_ANLATAN.match(c[i])) or hayvan and not _KISIYI_ANAN.match(c[i])
        return "".join(c)

    return "|||".join(map(sahne, metin.split("|||")))


# "The glass of water lies on the left, a wooden desk stands on the right. ... The glass of water sits on the dark oak desk" (196. deneme, 1 Ocak): bardak hem yerde hem masada
# yazılınca çocuğun dizine gelen bir bardak döşemede duruyordu. Üstünde durduğu eşya yan yana yazılmışsa ikisi tek yerde anılır.
_YAN_YANA = re.compile(r"(?P<a>\b(?:The|An?)\s+(?P<ad>[^.,;|]{2,60}?))\s+(?:lies|stands|sits|rests|is)\s+on\s+the\s+(?P<bir>left|right),\s+(?:and\s+)?(?P<b>(?:the|an?)\s+(?:[\w'’-]+\s+){0,4}?(?P<zemin>[\w-]+))\s+"
                       r"(?:lies|stands|sits|rests|is)\s+on\s+the\s+(?P<iki>left|right)(?=[.;])", re.I)


def ustunde_duran(metin: str) -> str:
    """Masanın üstünde duran bardak dünyada da masanın üstündedir, yanında yerde değil."""
    def bir(m: re.Match) -> str:
        ust, alt = (m["ad"].strip(), m["zemin"])
        if not re.search(rf"\b{re.escape(ust)}\s+(?:\w+ly\s+)?(?:sits|stands|rests|lies|is)\s+(?:\w+ly\s+)?(?:on|atop|on\s+top\s+of)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){{0,3}}?{re.escape(alt)}\b", metin.replace(m[0], " "), re.I):
            return m[0]
        return f"{m['a']} stands on {m['b'][0].lower()}{m['b'][1:]} on the {m['iki'].lower()}"

    return _YAN_YANA.sub(bir, metin)


# "A clear cylindrical glass filled with water and a few drops of thick white milk" (196. deneme, 1 Ocak): bardak ağzına kadar süt çizildi. Damlası atılan şey suda ince bir bulut olarak yazılır.
_DAMLALI = re.compile(r"\b(?:filled\s+with|full\s+of|containing|of|holding)\s+(?:(?:clear|clean|plain|pure|cold)\s+)?water\s+(?:and|with)\s+(?:a\s+few|a\s+couple\s+of|some|several|two|three|a\s+single|one)\s+"
                      r"(?:(?:small|tiny)\s+)?drops?\s+of\s+(?P<ne>(?:[\w-]+\s+){0,2}?(?:milk|ink|paint|dye|coloring|colouring|syrup|honey|blood))\b", re.I)


def damlali_su(metin: str) -> str:
    """Birkaç damla süt suyu süt yapmaz."""
    return _DAMLALI.sub(lambda m: f"{m[0].split()[0]} {'with ' if m[0].lower().startswith('filled') else ''}clear see-through water, one thin wispy cloud of {m['ne'].replace('thick ', '')} drifting in the middle of it", metin)


# "wearing a mustard yellow tunic and dark navy trousers, paired with worn brown leather sandals" (205. deneme, 1 Ocak): giysi listesi "paired" diye bitiyor, sandalet portrede yazılmıyordu.
# "a coat layered over a shirt", "suspenders holding up brown trousers": giysi "layered" ve "holding" sözünde kesiliyordu.
_GIYSI_ADI = (r"(?:coat|jacket|shirt|t-shirt|tunic|dress|gown|robe|skirt|trousers|pants|jeans|shorts|boots|shoes|sneakers|sandals|slippers|loafers|clogs|socks|scarf|shawl|hat|cap|gloves|mittens|"
              r"apron|vest|waistcoat|sweater|cardigan|hoodie|cloak|cape|blouse|overalls|suit|leggings|breeches|chinos|headscarf|belt)")
_ESLI = re.compile(r",?\s+(?:and\s+)?(?:(?:paired|teamed|matched|coupled|combined|completed|finished|complemented|worn|along|together)\s+(?:off\s+)?(?:with|by)|plus|as\s+well\s+as)\s+"
                   rf"(?P<ne>(?:(?:an?|his|her|the|some)\s+)?(?:[\w-]+,?\s+){{0,5}}?{_GIYSI_ADI}\b)", re.I)
_KATLI = re.compile(rf"\b(?:layered|worn|thrown|pulled|draped|slipped)\s+over\s+(?!(?:the|his|her)\s+(?:head|shoulders?|hips|ears|eyes)\b)(?=(?:an?|his|her|the)\s+(?:[\w-]+,?\s+){{0,5}}?{_GIYSI_ADI}\b)", re.I)
_ASKILI = re.compile(rf"\bsuspenders\s+holding\s+up\s+(?=(?:(?:an?|his|her|the)\s+)?(?:[\w-]+,?\s+){{0,5}}?{_GIYSI_ADI}\b)", re.I)
_GIYIMLI = re.compile(r"\b(?:wearing|wears|dressed\s+in)\s+[^.;|]+", re.I)


def esli_giysi(metin: str) -> str:
    """Giysi listesindeki "paired with", "layered over", "holding up" bağları sade sıralamaya döner; başka cümledeki aynı sözlere dokunulmaz."""
    def liste(m: re.Match) -> str:
        c = _ASKILI.sub("suspenders, ", _KATLI.sub("over ", m[0]))
        return _ESLI.sub(lambda e: (", " if ", and " in c[e.end():] else ", and ") + e["ne"], c)

    return _GIYIMLI.sub(liste, metin)


# 15:00 videosu (edlce93w, 2 Ocak): "both arms wrapped around the leash as the dog rests on his back" köpeği sırtta kimse tutmadan dikti; "The dog lies across his shoulders ... hand reaching toward the leash" omuzdaki köpeğin
# yanına tasmanın ucunda ikinci bir köpek çizdirdi. Taşınan hayvanın ayakları önden elle tutulur, o sahnede tasma yoktur; tarifindeki "standing half a meter tall" da boyudur, yerde duruşu değil.
_SIRTA_ALINAN = r"dog|hound|puppy|pup|cat|kitten|lamb|sheep|ewe|goat|calf|foal|fawn|deer|fox|wolf|cub|piglet|labrador|retriever|shepherd|collie|husky"
_BOYU_AYAKTA = re.compile(r"((?:Second|Third)\s+character:\s*[^.!?|]*?)\bstanding\s+(?=(?:(?:about|around|roughly|nearly|almost|only|just)\s+)?(?:[\w-]+\s+){1,5}?(?:tall|high)\b)", re.I)
_OMUZ = r"(?P<kimin>his|her)\s+(?:(?:broad|bent|own|strong|shaking|tired|weary)\s+)?"
_TASINIRKEN = r"(?:rests?|resting|sits|sitting|rides|riding|hangs|hanging|slung|draped|balanced|clings|clinging|slumps|slumped|sprawled)"
_TASINAN = rf"(?P<hayvan>the\s+(?:[\w-]+\s+){{0,2}}?(?:{_SIRTA_ALINAN}))\s+(?:is\s+)?(?:\w+ly\s+)?"
# "The dog lies on his back" kendi sırtıdır, "The cat sits on his shoulder" olduğu gibi kalır
_OMZUNDA = rf"{_TASINAN}(?:(?:(?:{_TASINIRKEN}|lies|lying)\s+)?(?:\w+ly\s+)?(?:up\s+)?(?:on|across|over|along|around)\s+{_OMUZ}(?:shoulders|neck)|(?:slung|draped)\s+over\s+(?P<kimin2>his|her)\s+shoulder)\b"
_SIRTINDA = rf"{_TASINAN}(?:{_TASINIRKEN}\s+)?(?:\w+ly\s+)?(?:up\s+)?(?:on|across|over|along)\s+{_OMUZ}back\b".replace("<hayvan>", "<hayvan3>").replace("<kimin>", "<kimin3>")
_OMZUNDA_YAN = re.compile(rf"(?:\s*,?\s*\b(?:as|while|with)\s+|\s*,\s*)(?:{_OMZUNDA}|{_SIRTINDA})", re.I)
# "and on his shoulders, chewing on his hood, rides the goat" (selde keçi, 242. tur)
_OMZUNDA_TERS = re.compile(rf",?\s*(?:\band\s+)?\bon\s+(?P<kimin>his|her)\s+(?:shoulders|back)(?:,[^,.]*,)?\s+(?:rides|sits|lies|sleeps|hangs)\s+(?P<hayvan>the\s+(?:[\w-]+\s+){{0,2}}?(?:{_SIRTA_ALINAN}))\b", re.I)
_OMZUNDA_CUMLE = re.compile(rf"^{_OMZUNDA}", re.I)
_SIRTINDA_TASIR = re.compile(rf"(?:,?\s*\b(?:while\s+|and\s+)?(?=[a-z]+ing\b))?\b(?:carries|carrying|hauls|hauling|bears|lugs)\s+(?:{_OMZUNDA}|{_SIRTINDA})", re.I)
_TASMASI = r"(?:the|a|an|its|his|her)\s+(?:(?!(?:and|as|while)\b)[\w'’-]+,?\s+){0,5}?(?:leash|lead\s+rope|halter|harness|reins)\b"
_TASMAYI_TUTAN = re.compile(rf"\s*,?\s*(?:\b(?:and|with|as|while)\s+)?(?:(?:both|one|two)\s+(?:of\s+)?)?(?:(?:his|her)\s+)?(?:arms?|hands?|fingers|fists?)\s+(?:is\s+|are\s+)?(?:(?!(?:and|as|while)\b)[\w-]+\s+){{0,3}}?(?:(?:around|on|over|toward|towards|to|for|at)\s+)?{_TASMASI}"
                            r"(?:\s+(?:in|for|with)\s+[^,.]+)?", re.I)
_TASMA_OZNE = re.compile(rf"^{_TASMASI}\s+[^,.]*(?P<kalan>(?:,|\.)?.*)$", re.I | re.S)
_TASMA_ARADA = re.compile(rf",\s*(?:and\s+)?{_TASMASI}\s+(?:now\s+)?[^,.]*(?=[,.])", re.I)

# Aynı videonun 3. sahnesi: "lowers the dog gently onto the stone steps, then takes the mother's hand, ... the leash now slack, the dog standing close beside them" işin sonunu çizdirdi: köpek yerdeydi, bırakıldığı hiç görünmedi.
_YERE_KOYAR = re.compile(rf"^(?P<once>.*?(?:(?<!\w)(?:he|she)\s+(?:\w+ly\s+)?|,\s*(?:and\s+)?(?:then\s+)?|\s*\band\s+(?:then\s+)?))(?:lowers|sets|puts|lays|places|eases)\s+(?P<hayvan>the\s+(?:[\w-]+\s+){{0,2}}?(?:{_SIRTA_ALINAN}))"
                         r"\s+(?:(?:down|back|\w+ly)\s+){0,2}(?P<yer>(?:on|onto|to|upon|in|into|at)\s+(?:the|his|her|a)\s+(?!(?:and|then|while|as)\b)[\w'’-]+(?:\s+(?!(?:and|then|while|as)\b)[\w'’-]+)*)(?P<kalan>[^.]*)\.$", re.I)

# botun yazdığı "both his hands holding the dog's legs in front of his chest": taşıma cümlesi aynısını söyler
_BACAGINI_TUTAN = re.compile(r"\s*,?\s*\b(?:with\s+|and\s+)?both\s+(?:of\s+)?(?:his\s+|her\s+)?hands\s+(?:firmly\s+|tightly\s+|gently\s+)?(?:holding|gripping)\s+(?:its|the\s+(?:[\w-]+\s+){0,2}?[\w-]+['’]s)\s+(?:front\s+|hind\s+)?(?:legs|paws)\b[^,.]*", re.I)


def _tasmasiz(c: list[str], olay: list[int]) -> None:
    """Olayında tasma geçmeyen sahneden ana eşya tasmanın tarifi çıkar: kalsaydı ürün fotoğrafıyla birlikte ikinci bir köpek çiziliyordu."""
    if not re.search(r"\b(?:leash|lead\s+rope|halter|harness|reins)\b", " ".join(c[n] for n in olay), re.I):
        for n, x in enumerate(c):
            c[n] = "" if re.match(r"Key object:\s+(?:the|an?|his|her|its)\s+(?:[\w-]+\s+){0,2}?(?:leash|lead|halter|harness|reins),", x, re.I) else x


def omuzda_tasinan(metin: str) -> str:
    """Sırtta ya da omuzda taşınan hayvanı kahramanın iki eli önden tutar; o sahnede tasma ve tasmayı tutan el yazılmaz, tasmanın ürün fotoğrafı da verilmez. Yere bırakıldığı sahnede kare bırakma anıdır."""
    from otonom_denetci import _insan
    from otonom_edilgen import kahramanin_cinsi
    from otonom_kareler import KAMERA
    from otonom_kim import tam_adi

    metin = _BOYU_AYAKTA.sub(r"\1", metin)
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, tasindi = yinelenen(sahneler), False
    cins = kahramanin_cinsi(sahneler, {}, ortak)
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:", x, re.I) and not KAMERA.search(x)]
        if not (b := next((b for n in olay if (b := _OMZUNDA_CUMLE.search(c[n]) or _OMZUNDA_TERS.search(c[n]) or _SIRTINDA_TASIR.search(c[n]) or _OMZUNDA_YAN.search(c[n]))), None)) or re.search(r"\b(?:horse|donkey|camel|saddle|cart|sled|stretcher)\b", " ".join(c[n] for n in olay), re.I):
            if tasindi and (koyan := next(((n, m) for n in olay if "arms still around its body" not in c[n] and (m := _YERE_KOYAR.match(c[n]))), None)):
                n, m = koyan
                once = re.sub(r"\s*(?:,\s*(?:and\s+)?(?:then\s+)?|\band\s+(?:then\s+)?)$", ", ", m["once"])
                # "he reaches the clinic doorway, crouches down and sets the dog" iki iş: biri ayakta biri çömelmiş iki adam çizildi
                once = re.sub(r"\b(he|she)\s+(?:\w+ly\s+)?(?:reaches|arrives\s+at|stops\s+at|comes\s+to|gets\s+to|halts\s+at|pauses\s+at)\s+([^,]+),\s*$", lambda h: f"{'At' if h[1][0].isupper() else 'at'} {h[2]}, {h[1].lower()} ", once, flags=re.I)
                once = re.sub(r"\b(he|she)\s+(?:\w+ly\s+)?(?:kneels|bends|crouches|stoops|squats|leans)(?:\s+(?:down|over|forward))?,\s*$", r"\1 ", once, flags=re.I)
                once = re.sub(r"\b(he|she)\s+\w+ly\s+$", r"\1 ", once, flags=re.I)
                onun = {"he": "his", "she": "her"}.get((re.findall(r"\b(he|she)\b", once.lower()) or [""])[-1]) or ("her" if cins == "D" else "his")
                egilir = "leans over and lays" if re.search(r"\b(?:bed|table|sofa|couch|bench|seat|cart|counter|chair|desk|cot|stretcher|crate|armchair)\b", m["yer"], re.I) else "crouches and sets"
                c[n] = f"{once}{egilir} {m['hayvan']} down gently {m['yer'].strip()}, both {onun} arms still around its body."
                kalan = " ".join(c[j] for j in olay)
                for ad in (y[1] for x in c if (y := re.match(r"(?:Second|Third)\s+character:\s+(the\s+[^,]+),", x, re.I))):          # kesilen sözde anılan yan kişi kadrajda kalır
                    if re.search(rf"\b{re.escape(ad)}\b", m["kalan"], re.I) and not re.search(rf"\b{re.escape(ad)}\b", kalan, re.I):
                        c[n] += f" {ad[0].upper()}{ad[1:]} stands right beside them."
                _tasmasiz(c, olay)
                c[:] = [x for x in c if x]
            tasindi = False
            continue
        tasindi = True
        b = b.groupdict()
        ad, kimin = b["hayvan"] or b.get("hayvan3"), (b["kimin"] or b.get("kimin2") or b.get("kimin3")).lower()
        if re.search(r"\bits belly rests on the back of (?:his|her) neck\b", " ".join(c)):          # yazılmış
            _tasmasiz(c, olay)
            c[:] = [x for x in c if x]
            continue
        yeni = {}
        for n in olay:
            x = c[n]
            if re.search(rf"\b{_TASMASI}", x, re.I):
                x = _TASMA_ARADA.sub("", _TASMAYI_TUTAN.sub("", x))
                if m := _TASMA_OZNE.match(x):
                    x = re.sub(r"^[,\s]*(?:and\s+|as\s+|while\s+)?([a-z])", lambda h: h[1].upper(), m["kalan"]).strip(" .") and re.sub(r"^[,\s]*(?:and\s+|as\s+|while\s+)?([a-z])", lambda h: h[1].upper(), m["kalan"])
                elif re.search(rf"\b{_TASMASI}", x, re.I):
                    x = ""
            if m := _OMZUNDA_CUMLE.search(x):          # kendi cümlesi: yerine tek bir duruş yazılır
                kalan = re.sub(r"^[^,.]*(?:,\s*(?:behind|its|with|legs|head|paws|both\s+(?:his|her)|one\s+of\s+(?:his|her))\b[^,.]*)*", "", x[m.end():])
                yeni[n] = "" if "DURUR" in yeni.values() else "DURUR"
                if kalan.strip(" .,!"):
                    yeni[n] += " " + re.sub(r"^,\s*(?:and\s+|while\s+|as\s+)?(\w)", lambda h: h[1].upper(), kalan)
                continue
            if re.match(r"The\s+(?:brown\s+|dark\s+|flood\s+)?water\b", " ".join(c[z] for z in olay if z < n)):          # "He stands in it up to his waist": taşıma cümlesi öne geçince "it" sudur
                x = re.sub(r"\b(stands|wades|walks)\s+(in|through)\s+it\b", r"\1 \2 the water", x)
            x = _OMZUNDA_TERS.sub("", _BACAGINI_TUTAN.sub("", x))
            x = _SIRTINDA_TASIR.sub(lambda m: "" if re.match(r"\W*(?:\w+\s+)?[a-z]+ing\b", m[0], re.I) else "walks", _OMZUNDA_YAN.sub("", x))          # taşıma kendi cümlesinde yazılır, iki kez söylenmez
            x = "" if re.fullmatch(r"(?:he|she|the\s+[\w-]+)\s+(?:(?:slowly|carefully|gently)\s+)?walks\.", x, re.I) else x
            yeni[n] = x
        ilki = olay[0]          # denetçi ilk cümleyi sorar: taşıma cümlesi öne geçer
        yeni = {n: v.replace("DURUR", "").strip() for n, v in yeni.items()}
        baska = re.search(rf"^(?:he|she)\b[^.]*\b(?:{kimin}\s+(?:\w+\s+)?|one\s+)hands?\b(?![^.]*\b(?:legs|paws)\b)", " ".join(v for v in yeni.values() if v and "DURUR" not in v[:5]), re.I)
        # "his mother watches ... The dog lies across his shoulders, both his hands holding them" karesinde köpeği anne taşıdı: yanında biri varken taşıyan adıyla yazılır (3 çizimin 3'ünde doğru kişi)
        o_ = "she" if kimin == "her" else "he"
        tasiyan, yanlar = o_, [y[2] for x in c if (y := re.match(r"(?:Second|Third)\s+character:\s+((the\s+[^,]+),.*)", x, re.I)) and _insan(y[1]) and not re.search(rf"\b(?:{_SIRTA_ALINAN})$", y[2], re.I)]
        if yanlar:
            tasiyan = f"the {tam_adi(sahneler[0][0])}" if not cins or cins == ("D" if kimin == "her" else "E") else yanlar[0] if len(yanlar) == 1 else o_
        durus = (f"{tasiyan[0].upper()}{tasiyan[1:]} carries {ad[0].lower()}{ad[1:]} on {kimin} own shoulders: its belly rests on the back of {kimin} neck, its legs hang down over {kimin} chest, "
                 f"and {o_} holds them with {'one hand' if baska else 'both hands'}.")
        for y in yanlar:
            if y == tasiyan:
                continue
            kim = rf"(?:{re.escape(y)}|(?:his|her)\s+{re.escape(y[4:])})"
            # "his mother watches ..., hand reaching toward the dog": uzanan elle köpek ikisinin arasında, iki başlı çizildi
            yeni = {n: re.sub(rf"(\b{kim}\s[^.]*?),\s*(?:(?:one|a|his|her)\s+)?(?:trembling\s+)?hands?\s+(?:reaching|stretched|extended|outstretched)[^,.]*", r"\1", v, flags=re.I) for n, v in yeni.items()}
            # "He pauses midway, while the mother watches from the street edge. The man carries the dog ..." iki anne çizdirdi (aynı tohumla 2'de 2); bakan kişi taşıma cümlesinin ardında tek kez anılınca tek çizildi
            bakan = re.compile(rf"(?:,?\s*\b(?:while|as|and)\s+|^){kim}\s+(?:\w+ly\s+)?(?P<is>watches|looks|waits|stands|smiles|stares|gazes)\b(?:\s+(?P<nasil>[a-z]+ly)\b)?(?![^.]*\b(?:hands?|arms?|fingers?|holding|carrying|palms?)\b)[^.]*", re.I)
            if (n := next((n for n, v in yeni.items() if bakan.search(v)), None)) is not None:
                m = bakan.search(yeni[n])
                durus += f" {y[0].upper()}{y[1:]} stands beside {'him' if o_ == 'he' else 'her'} with both hands folded and {'smiles' if m['is'].lower() == 'smiles' else 'watches'}{' ' + m['nasil'].lower() if m['nasil'] else ''}."
                yeni[n] = bakan.sub("", yeni[n], count=1)
        for n, v in yeni.items():          # "He pauses midway, breath ragged.": taşıyan ikinci kez, başka bir duruşta anılmaz
            v = "" if not v.strip(" .,") or yanlar and re.match(r"(?:he|she)\s+(?:\w+ly\s+)?(?:pauses|stops|halts|waits|stands|rests)\b(?![^.]*\b(?:at|in\s+front\s+of|before|in|on|up\s+to)\s+(?:the|it|his|her)\b)", v, re.I) else v
            c[n] = f"{durus} {v}".strip() if n == ilki else v
        _tasmasiz(c, olay)
        c[:] = [x for x in c if x]
    return " ||| ".join(" ".join(c) for c in sahneler)


# "The gull tries to hobble forward with its bandaged wing" (205. prova, 31 Aralık): ikinci sahnede kanat sargısız çizildi. "A wide band of white cotton bandage wrapped around its
# body and folded wing" ile sargı göründü.
_SARGILI = re.compile(r"\b(?P<ile>with\s+)?(?P<kim>its|the\s+(?!man|woman|boy|girl|child)[a-z]+['’]s)\s+(?:(?:small|little|tiny|injured|broken|hurt)\s+)?bandaged\s+(?P<uzuv>wing|paw|leg|foot|tail|ear|head|neck|body)\b", re.I)


def sargili_hayvan(metin: str) -> str:
    """Hayvanın "bandaged" denen yeri, sargının kendisi yazılarak anlatılır; insanın sarılı eli olduğu gibi kalır."""
    def yaz(m: re.Match) -> str:
        if m["ile"] and m["uzuv"].lower() == "wing":
            return f"{m['ile']}a wide band of white cotton bandage wrapped around {m['kim']} body and folded wing"
        return f"{m['ile'] or ''}{m['kim']} {m['uzuv']} wrapped in a wide band of white cotton bandage"

    return _SARGILI.sub(yaz, metin)


# "He carefully applies thin, clear glue to the broken violin using a small brush" (221. deneme, 1 Ocak): fırça kemandan bir karış uzakta, havada tutuldu, usta ona uzaktan baktı.
# Aletle yapılan işte aletin ucu eşyaya değer, öbür el eşyanın üstündedir. Eşyanın yanda durduğunu söyleyen cümle ustayı ondan ayırıyordu.
_ALET = (r"(?:(?:(?!(?:and|or|the|his|her|both|one)\b)[\w-]+)\s+){0,3}?(?:(?:paint|glue|wire|tooth)?brush|needle|awl|chisel|gouge|file|rasp|scraper|screwdriver|wrench|spanner|pliers|tweezers|sandpaper|"
         r"palette\s+knife|carving\s+knife|whittling\s+knife|spatula|trowel|cloth|rag|sponge|cotton\s+swab|soldering\s+iron)")
_ISLENEN = (r"(?P<ne>(?:the|a|an|his|her)\s+(?:(?!(?:and|or|of|with|using|to|on)\b)[\w'’-]+\s+){0,4}?(?!(?:man|woman|boy|girl|child|baby|face|forehead|brow|cheeks?|eyes?|tears?|nose|lips|hands?|fingers?|palms?|arms?|"
            r"legs?|feet|foot|knees?|neck|head|hair|skin|wounds?|shoulders?|back|chest|sweat|sleeves?|collar|cuffs?|floor|ground|wall|window|street|road|air|deck|house|car|truck|van|taxi|door|gate|fence|ship|roof|stairs?|ceiling|grave|tombstone|other|same|first|last|and|or|of|with|using|to|on)\b)[\w-]+)")
_ALETLE_ISLER = re.compile(r"^(?P<o>He|She)\s+(?:(?:[\w-]+ly|then)\s+)?(?:(?:applies|brushes|spreads|dabs|smears|rubs|works|sews|stitches|glues)\s+(?:(?!(?:to|onto|on|into|along|over|using|with|and)\b)[\w-]+,?\s+){1,5}?"
                           r"(?:to|onto|on|into|along|over)\s+|(?:sands|polishes|scrubs|cleans|files|carves|engraves|scrapes|paints|varnishes|oils|waxes|repairs|mends|fixes|glues|stitches|sews|solders|restores)\s+"
                           r"(?:(?:the|a|an)\s+(?:[\w-]+\s+){0,2}?(?:cracks?|edges?|seams?|tears?|holes?|surface|legs?|rim|handle|lid|hull|sole)\s+(?:of|in|on)\s+)?)"
                           rf"{_ISLENEN}(?:,|\s)\s*(?:using|with)\s+(?:an?|the|his|her)\s+(?P<alet>{_ALET})\b(?!['’\w-])", re.I)
_DEGIYOR = re.compile(r"\b(?:touch(?:es|ing)|bends?|bending|leans?|leaning|hunch\w*|steadies|steadying|holds?\s+(?:it|the\s+[\w-]+)\s+(?:still|steady|down))\b", re.I)


def aletle_isler(metin: str) -> str:
    """Fırça, iğne, zımpara eşyaya değer; işlenen eşya yanda değil, ellerin altındadır."""
    def sahne(x: str) -> str:
        c = re.split(r"(?<=[.!?])\s+", x.strip())
        i = next((j for j, y in enumerate(c) if _ALETLE_ISLER.match(y)), None)
        if i is None or any(_DEGIYOR.search(y) for y in c if re.match(r"(?:He|She|His|Her)\b", y)):
            return x
        m = _ALETLE_ISLER.match(c[i])
        if re.search(rf"\b(?:{_YUZLU_HAYVAN}|bird|hawk|gull|seagull|crow|pigeon|dove|duck|goose|calf|ox|bull|donkey)$", m["ne"], re.I):
            return x
        onun, ad = ("his", "her")[m["o"].lower() == "she"], m["ne"].split()[-1]
        alet = re.sub(r"^tip\s+of\s+(?:an?|the|his|her)\s+", "", m["alet"], flags=re.I)          # "oils the wheels with the tip of a needle" (maket tren, 224. tur): "the tip of the tip of a needle" yazılıyordu
        uc = "the tip of the" if re.search(r"(?:brush|needle|awl|chisel|gouge|driver|tweezers|knife|iron|spatula)$", alet, re.I) else "the"
        onu = "them" if re.search(r"(?<![su])s$", ad, re.I) and not re.search(r"^(?:canvas|lens|atlas|iris)$", ad, re.I) else "it"
        c.insert(i + 1, f"{m['o']} bends close over the {m['ne'].split(None, 1)[1]}, {uc} {alet} touching {onu}, {onun} other hand resting on {onu}.")
        masada = r"(?:the|a|an|his|her)\s+(?:[\w-]+\s+){0,3}?(?:workbench|bench|table|worktable|desk|counter|worktop)"
        yan = re.compile(rf"^((?:The|His|Her)\s+(?:[\w'’-]+\s+){{0,4}}?{re.escape(ad)}\s+(?:lies|rests|sits|stands)\s+on\s+{masada})\s+(?:on|at|to)\s+(?:the|his|her)\s+(?:left|right)\.$", re.I)
        return " ".join(yan.sub(rf"\1 right under {onun} hands.", y) for y in c)

    return " ||| ".join(map(sahne, metin.split(" ||| ")))


# "He brushes glue onto the broken end of the cane and presses the two halves together" (baston provası, 1 Ocak): usta ana karedeki gibi atölyenin ortasında ayakta durdu, bastonu yürürken tutar
# gibi tuttu, yapıştırma hiç görünmedi. Dünyada tezgâh ya da masa varsa ve duruş yazmıyorsa kucağa sığan eşya onun üstünde onarılır. Kişi oturmuş, kalkmış, diz çökmüş yazıyorsa dokunulmaz.
_MASA = re.compile(r"\b(?:a|an|the)\s+((?:(?!(?:and|of|on|in|with|near|beside|under|behind)\b)[\w-]+\s+){0,3}?(?:workbench|worktable|work\s+table|table|desk))\b(?!\s+(?:lamp|clock|legs?|edge|cloth|top))", re.I)
_MASADA_YAPAR = re.compile(r"^(?P<o>He|She)\s+(?:(?:[\w-]+ly|then)\s+){0,2}(?:glues|brushes|dabs|smears|spreads|applies|sews|stitches|threads|stuffs|sands|oils|trims|polishes|unscrews|screws|winds|wraps|ties|knots|patches|"
                           r"solders|files|scrapes|varnishes|paints|fits|attaches|fastens|inserts|carves|whittles|engraves|mends|repairs|fixes|darns|tapes|presses|pinches|pokes|punches|snips|cuts|restores|assembles|"
                           r"(?:pushes|pulls|draws|passes|runs|works)\s+(?:a|the)\s+(?:[\w-]+\s+){0,3}?(?:needle|awl|thread)|cleans(?=\s+(?:the|an?)\s)|rebuilds|dismantles|disassembles|"
                           r"removes(?=\s+[^.]*?\s+from\s+(?:the|his|her)\s)|takes\s+(?:the|his|her)\s+(?:[\w-]+\s+){1,4}?apart|(?:takes|pulls|pries)\s+apart)\b", re.I)
_DURUSU_VAR = re.compile(r"\b(?:sits?|sitting|seated|stands?|standing|kneel\w*|crouch\w*|squat\w*|lies|lying|walk\w*|runs?|climb\w*|lap|knees?|floor|ground|grass|stool|chair|bed|sofa|ladder|workbench|worktable|table|desk|counter|"
                         r"wall|window|door|outside|horse|deck|street|garden|field|(?:his|her|its|their|[\w-]+['’]s)\s+(?:[\w-]+\s+)?(?:neck|arm|leg|foot|feet|shoulders?|waist|wrist|head|back))\b", re.I)
_MASAYA_SIGAR = re.compile(r"\b(?:cane|walking\s+stick|crutch|umbrella|parasol|kite|doll|toy|bear|puppet|marionette|drum|guitar|violin|fiddle|lute|flute|accordion|trumpet|basket|teapot|kettle|jug|vase|bowl|cup|plate|pot|lantern|lamp|"
                           r"clock|watch|music\s+box|radio|camera|shoes?|sandals?|boots?|slippers?|sword|dagger|knife|razor|axe|hammer|bow|box|frame|photograph|picture|mirror|mask|hat|gloves?|coat|dress|scarf|sweater|shirt|jacket|bag|"
                           r"satchel|purse|backpack|book|album|necklace|bracelet|locket|ring|figurine|ornament|birdhouse|slingshot|model|helmet|shield|saddle|flag|cushion|pillow|typewriter|"
                           r"compass|glasses|binoculars|(?:toy|model)\s+[\w-]+)$", re.I)


# "He holds the lantern high" (fenerli kervancı provası, 1 Ocak): yanan fener avucun üstünde, tabanından tutuldu; öteki sahnelerde sapından tutuyordu
_FENER_KALDIRIR = re.compile(r"\b(?:holds|raises|lifts)\s+(?:the|his|her|a)\s+(?:[\w-]+\s+){0,3}?lantern\s+(?:up\s+)?(?:high|up|aloft|above\s+(?:his|her)\s+head)(?=\s*(?:[,.;]|$)|\s+(?:and|toward|towards|to|as|while|so|into|over)\b)"
                             r"(?![^.!?|]*\bhandle\b)", re.I)


def sapindan(metin: str) -> str:
    """"He holds the lantern high, ..." -> "He holds the lantern high by its top handle, ..."."""
    return _FENER_KALDIRIR.sub(lambda m: f"{m[0]} by its top handle", metin)


# "Tiny fibers of his amber scarf flutter violently in the wind" (207. prova, 1 Ocak): yolun üstünde, havada tek başına duran turuncu bir iplik çizildi. Uçuşan, atkının kendisidir.
_LIFLERI = re.compile(r"\b(?:tiny|fine|loose|small|stray|individual)\s+(?:fib(?:er|re)s|threads|strands)\s+(?:of|from|on)\s+(?P<giysi>(?:his|her|the)\s+(?:[\w-]+\s+){0,4}?(?:scarf|shawl|coat|cloak|cape|sweater|jacket|dress|skirt|"
                      r"shirt|tunic|robe|cardigan|blanket|sash|veil|headscarf|flag|banner|sail))\s+(?P<is>flutter|dance|tremble|sway|wave|whip|ripple|shiver|flap|billow)(?=\s|[,.;])", re.I)


def lifsiz(metin: str) -> str:
    """"Tiny fibers of his amber scarf flutter violently ..." -> "His amber scarf flutters violently ..."."""
    return _LIFLERI.sub(lambda m: f"{m['giysi'][0].upper() if m[0][0].isupper() else m['giysi'][0]}{m['giysi'][1:]} {m['is']}s", metin)


# "He sets the empty pea box down on the desk as the little boy enters the frame, hugging him tightly" (204. prova, 1 Ocak): tek karede kutuyu bırakmak, girmek ve sarılmak birlikte istendi;
# sarılma çizilmedi, adamın iki eli çocuğun boynunda durdu. Karede yalnız sarılma kalır, kolların yeri yazılır, bırakılan eşya da bırakıldığı yerde yatar.
_GELIP_SARILAN = re.compile(r"(?P<kim>He|She)\s+(?P<is>[^.!?|]{3,120}?),?\s+(?:as|while|when)\s+(?P<gelen>(?:the|his|her)\s+(?:[\w'’-]+\s+){1,4}?)(?:enters|arrives|appears|approaches|(?:runs|rushes|comes|walks|bursts|steps|dashes)"
                            r"\s+(?:in|into|up|over|to|toward|towards))\b(?:[^.!?|,]*,)?\s+(?:and\s+)?(?:hugging|hugs|embracing|embraces)\s+(?:him|her)\b(?=\s*[,.!?]|\s+(?:\w+ly|tight|close|hard|from|around|with|and|by|until|in)\b)[^.!?|]*[.!?]")
_BIRAKTI = re.compile(r"^(?:\w+ly\s+)?(?:sets|puts|places|lays)\s+(?:down\s+)?(?P<esya>(?:the|his|her)\s+[\w\s'’-]+?)\s+(?:down\s+)?(?P<yer>on\s+(?:the|his|her)\s+[\w\s'’-]+)$", re.I)


def gelip_sarilan(metin: str) -> str:
    """"He sets the box down on the desk as the little boy enters the frame, hugging him tightly." -> "The little boy hugs him tightly around the waist, ..."."""
    def yaz(m: re.Match) -> str:
        onu, onun = ("him", "his") if m["kim"] == "He" else ("her", "her")
        gelen = m["gelen"].strip()
        cocuk = re.search(r"\b(?:little|small|young)\b|\b(?:boy|girl|child|kid|(?:grand)?(?:son|daughter|child))$", gelen, re.I) and not re.search(r"\b(?:wom[ae]n|m[ae]n|lady)$", gelen, re.I)
        birakti, kimin = _BIRAKTI.match(m["is"]), gelen[0].lower() + gelen[1:]
        son = f" {birakti['esya'][0].upper()}{birakti['esya'][1:]} lies {birakti['yer']}." if birakti else ""
        return f"{gelen[0].upper()}{gelen[1:]} hugs {onu} tightly{' around the waist' if cocuk else ''}, {onun} own arms wrapped around {kimin}'s {'shoulders' if cocuk else 'back'}.{son}"
    return _GELIP_SARILAN.sub(yaz, metin)


# "Ties the string to the wooden frame of the kite": masaya boş bir resim çerçevesi, içine ikinci bir uçurtma çizildi (uçurtma provası, 1 Ocak)
_CITASI = re.compile(r"\b(?:the|its)\s+(?:[\w-]+\s+){0,2}?frame\s+of\s+(?=(?:the|his|her)\s+(?:[\w-]+\s+){0,2}?(?:kite|umbrella|parasol|lantern|lampshade)\b)", re.I)


# "He leans over the workbench, applying warm glue to the broken neck of the long-necked lute" (240. prova, 1 Ocak): saz masanın üstünde kepçe kadar, tek elde çizildi. "He sits at the workbench, the lute
# lying on it right under his hands" iki küçük saz verdi. Boylu boyunca yattığı, gövdesiyle sapının birlikte göründüğü yazılınca gerçek boyunda çizildi.
_SAPLI_CALGI = re.compile(r"\b(?:lute|saz|baglama|oud|guitar|violin|viola|fiddle|cello|banjo|mandolin|ukulele|sitar|balalaika)$", re.I)
_CALGI_ONARIR = re.compile(r"\b(?:appl(?:y|ies)|brush|glu|sand|repair|fix|varnish|lacquer|carv|polish|clean|mend|restor|tighten|scrap|plan|fil|clamp|press|fit)(?:e?s|ing|ting)?\b", re.I)


def masada_calgi(metin: str) -> str:
    """Tezgâhta onarılan saplı çalgı masaya boylu boyunca yatar."""
    def sahne(x: str) -> str:
        c = re.split(r"(?<=[.!?])\s+", x.strip())
        esya = re.search(r"\bKey object:\s+the\s+([^,.;|]+)", x, re.I)
        i = next((j for j, y in enumerate(c) if j and re.match(r"(?:He|She)\b", y)), None)
        if not esya or i is None or not _SAPLI_CALGI.search(esya[1].strip()):
            return x
        ad, olay = esya[1].strip(), " ".join(y for y in c[i:] if not re.search(r"\b(?:shot|close-?up|lens)\b", y, re.I))
        masa = re.search(r"\b(?:over|at|on|toward|towards)\s+(?:the|his|her|an?)\s+(?:[\w-]+\s+){0,3}?(workbench|worktable|bench|table|desk)\b", c[i], re.I)
        calgi = re.escape(ad.split()[-1])
        if not masa or not _CALGI_ONARIR.search(c[i]) or not re.search(rf"\b{calgi}\b(?!['’\s]+(?:string|bow|case|maker)s?\b)", c[i], re.I) or re.search(r"\bclose-?up\b|\bdetail\b", x, re.I) \
                or re.search(rf"\b(?:other\s+hand|lap|knees?|against\s+(?:his|her)|hold(?:s|ing)|pla(?:ys|ying))\b|\b{calgi}\s+(?:[\w-]+\s+){{0,2}}?(?:lies|lying|rests|resting|stands|standing)\b", olay, re.I):
            return x
        c.insert(i + 1, f"The {ad} lies full length on the {masa[1].lower()} in front of {'her' if c[i].startswith('She') else 'him'}, its body and its long neck both in the frame.")
        return " ".join(c)

    return " ||| ".join(map(sahne, metin.split(" ||| ")))


def tezgahta(metin: str) -> str:
    """"He brushes glue onto the broken end of the cane ..." -> "... He sits at the wooden workbench, the cane lying on it right under his hands."."""
    def sahne(x: str) -> str:
        x = _CITASI.sub("", x)
        c = re.split(r"(?<=[.!?])\s+", x.strip())
        i = next((j for j, y in enumerate(c) if j and re.match(r"(?:He|She|They|It|His|Her|The\s+[\w-]+\s+(?:walks|runs|enters))\b", y)), None)
        esya = re.search(r"\bKey object:\s+the\s+([^,.;|]+)", x, re.I)
        m = _MASADA_YAPAR.match(c[i]) if i is not None else None
        # "The wall clock lies on the workbench.": duvar saati de tezgâhta duruyorsa orada onarılır (229. prova)
        ustunde = esya and re.search(rf"\bthe {re.escape(esya[1].strip())} (?:now )?(?:lies|rests|sits|is lying) (?:\w+ )?on (?:the|a|an|his|her) (?:[\w-]+ ){{0,3}}?(?:bench|workbench|worktable|table|desk)\b", x, re.I)
        if not m or not esya or not _MASAYA_SIGAR.search(esya[1].strip()) or not ustunde \
                and re.search(r"\b(?:wall|grandfather|longcase|street|hanging|tower|floor|huge|giant|life-size\w*|(?:man|person|waist|chest|knee)-high)\b", x[esya.start():x.find(".", esya.end())], re.I):
            return x
        ad, olay = esya[1].strip(), " ".join(y for y in c[i:] if not re.search(r"\b(?:shot|close-?up|lens)\b", y, re.I))
        masa = next((y for z in c[1:i] if not re.match(r"(?:Key object|(?:Second|Third) character)\b", z) for y in _MASA.findall(z)), "")
        icinden = re.search(r"\bremoves\b.*?\bfrom\s(.*)", c[i], re.I)          # "removes the cylinder from the music box" eşyanın içindendir, "removes the coat from the hook" değil
        # "He winds the crown ... He presses the watch against his chest" (saatçi, 2 Ocak): elinde tuttuğu saat masada yatmıyor
        elinde = re.search(rf"\b(?:presses|holds|lifts|raises|brings|clutches|hugs|cradles)\s+(?:the\s+(?:[a-z]+\s+)?{re.escape(ad.split()[-1])}|it)\s+(?:\w+\s+)?(?:against|to|toward|near|close\s+to)\s+(?:his|her)\b", olay, re.I)
        if not masa or elinde or not re.search(rf"\b{re.escape(ad.split()[-1])}\b", icinden[1] if icinden else c[i], re.I) or _DURUSU_VAR.search(olay.replace(ad, " ")) or re.search(r"\bwearing\b", c[i]):
            return x
        onun = ("his", "her")[m["o"].lower() == "she"]
        c.insert(i + 1, f"{m['o']} sits at the {masa}, the {ad} lying on it right under {onun} hands.")
        return " ".join(c)

    return " ||| ".join(map(sahne, metin.split(" ||| ")))


# "He splices the frayed end of the rope, twisting the three strands together with his fingers" (d1 provası, 1 Ocak): iki el halatın yanında, boşlukta birbirine değdi. Halat iki elin üstünde, parmaklar çevresinde yazılınca eller işi tuttu.
# Bir yere bağlanan, dolanan, geçirilen ip ("ties the rope around the post") zaten doğru çiziliyor, ona dokunulmaz.
_INCE_UZUN = r"(?:rope|cord|string|twine|thread|yarn|ribbon|strap|rein|wire|cable|chain|wick|vine|reed|straw|wool|strand|knot|line|hose|whip)s?"
_ELDE_ISLEYEN = re.compile(r"^(?P<o>He|She)\s+(?:(?:[\w-]+ly|then)\s+)?(?:splices|braids|plaits|weaves|twists|untwists|untangles|unravels|unties|unknots|knots|mends|untwines|twines|loosens|picks\s+at|works\s+at)\s+"
                           rf"(?:(?:the|a|an|his|her)\s+(?:[\w-]+,?\s+){{0,3}}?(?:ends?|strands?|loops?|knots?|middle|length)\s+(?:of|in)\s+)?(?:the|a|an|his|her|two|three)\s+(?:(?!(?:and|or|of|in|on|to|by|with|hair)\b)[\w'’-]+,?\s+){{0,4}}?"
                           rf"(?P<ne>{_INCE_UZUN})(?:\s+(?:together|apart|open|loose|free|tight))?(?:\s+with\s+(?:both\s+(?:his\s+|her\s+)?hands|(?:his|her)\s+(?:[\w-]+\s+)?(?:fingers|hands)))?(?:,\s+[^.!?|]*)?[.!]$", re.I)
_TUTUYOR = re.compile(r"\b(?:holds?|holding|grips?|gripping|grasps?|clutch\w*|in\s+(?:both\s+)?(?:his|her)\s+(?:lap|hands?|palms?|fingers)|between\s+(?:his|her)\s+\w+|one\s+hand|the\s+other\s+hand)\b", re.I)


def elde_isleyen(metin: str) -> str:
    """Halat, ip, zincir gibi ince uzun eşyayı elleriyle işleyen kişinin parmakları eşyanın çevresindedir."""
    def sahne(x: str) -> str:
        c = re.split(r"(?<=[.!?])\s+", x.strip())
        i = next((j for j, y in enumerate(c) if _ELDE_ISLEYEN.match(y)), None)
        if i is None or "fingers closed around" in x or any(_TUTUYOR.search(y) for y in c if re.match(r"(?:He|She|His|Her|Both)\b", y)):
            return x
        m = _ELDE_ISLEYEN.match(c[i])
        ne, onun = m["ne"].lower(), ("his", "her")[m["o"].lower() == "she"]
        cogul = ne.endswith("s")
        c.insert(i + 1, f"The {ne} {'lie' if cogul else 'lies'} across both {onun} hands, {onun} fingers closed around {'them' if cogul else 'it'}.")
        return " ".join(c)

    return " ||| ".join(map(sahne, metin.split(" ||| ")))


# "She breaks the warm golden bread in half with both hands" (201. deneme, 1 Ocak): ekmek bir elinde bütün, öbür elinde yarım çizildi. Bölünmüş hâli ve iki eldeki iki yarım yazılınca doğru çıktı.
_IKIYE_BOLER = re.compile(r"^(?P<bas>(?P<o>He|She)\b(?:[^.!?|:]*?\s+(?:and|then))?)\s+(?:(?:[\w-]+ly|then)\s+)?(?:breaks|tears|splits|pulls|rips)\s+(?:the|an?|his|her|their)\s+"
                          r"(?P<ne>(?:(?!(?:piece|bit|chunk|slice|and|of|from)\b)[\w-]+,?\s+){0,5}?(?:bread(?:\s+(?:roll|loaf))?|loaf(?:\s+of\s+bread)?|rolls?|bun|flatbread|simit|bagel|baguette|pita))\s+"
                          r"(?:apart|open|in\s+half|in\s+two|into\s+(?:two|halves)|down\s+the\s+middle)(?:\s+(?:equal\s+)?(?:halves|pieces|parts))?(?:\s+with\s+(?:both|his|her)\s+(?:bare\s+)?hands)?"
                          r"(?:(?P<icin>\s+for\s+(?:the|his|her)\s+[^.!?|,;]+)|,?\s+(?:and|then)\s+(?:hands|gives|offers|passes|holds\s+out|shares)\s+(?:a\s+piece|(?:the\s+)?(?:one|other)\s+(?:half|piece)|half|one|it)\s+"
                          r"(?:to|with)\s+(?P<kime>(?:the|his|her)\s+[^.!?|,;]+))?(?P<son>,[^.!?|]*)?[.!]$", re.I)
_BOLER_MI = re.compile(r"\b(?:breaks|tears|splits|pulls|rips)\s", re.I)


def ikiye_bolen(metin: str) -> str:
    """Ekmek bölünürken değil bölünmüş yazılır: her elde bir yarım."""
    def bir(y: str) -> str:
        m = _IKIYE_BOLER.match(y)
        if not m:
            return y
        o, ne = m["o"].lower(), re.sub(r"(?<!\w)(?:loaf\s+of\s+bread|bread\s+loaf|bread)$", "loaf", m["ne"], flags=re.I)
        once = "" if m["bas"].lower() == o else re.sub(r",?\s+(?:and|then)$", ".", m["bas"], flags=re.I) + " "
        buhar = ", steam rising between the two halves" if re.search(r"\bsteam", m["son"] or "", re.I) else ""
        el = f"in one hand and holds the other half out to {m['kime']}" if m["kime"] else "in each hand"
        return (f"{once}The {ne} is already broken in two: {o} holds one half of the {ne.split()[-1]} {el}, golden crust outside, soft white crumb inside{buhar}."
                + (f" One half is{m['icin']}." if m["icin"] else ""))

    return " ||| ".join(" ".join(map(bir, re.split(r"(?<=[.!?])\s+", x.strip()))) if _BOLER_MI.search(x) else x for x in metin.split(" ||| "))


# "the father's button, a small round polished brass button, falls from the mesh onto the sandy floor" (222. deneme, 1 Ocak): bir düğme havada, bir düğme yerde çizildi.
# Karede düşen eşya havadadır, düştüğü yer yönünü söyler.
_KUCUK_ESYA = (r"(?:buttons?|coins?|rings?|keys?|beads?|pearls?|necklace|locket|pendant|brooch|medal|watch|letters?|envelopes?|photographs?|photos?|cards?|pens?|pencils?|spoons?|forks?|knife|cups?|mugs?|glass|bottles?|"
               r"plates?|bowls?|apples?|oranges?|lemons?|tomato(?:es)?|eggs?|balls?|marbles?|dice|stones?|pebbles?|hammer|screws?|nails?|bolts?|gears?|needle|thimble|whistle|compass|candle|matches|phone|books?|toys?|dolls?|"
               r"figurine|feathers?|flowers?|rose|petals?|leaf|leaves|acorns?|chess\s+piece|dagger|sword|helmet|hat|cap|shoe|boot|glove|scarf|bread|loaf|cookie|medicine|pills?|vial)")
_DUSEN = re.compile(rf"\b(?P<ne>(?:the|an?|his|her|one)\s+(?:[\w'’-]+\s+){{0,5}}?{_KUCUK_ESYA}(?:,\s+(?:an?|the)\s+[^.,;!?|]{{3,80}},)?)\s+(?:(?:suddenly|slowly|quietly|softly)\s+)?(?:falls|drops|tumbles|slips)\s+"
                    r"(?P<nerden>(?:from|out\s+of|off)\s+(?:(?:the|his|her|its|a|an)\s+)?(?:[\w'’-]+\s+){0,3}?[\w'’-]+)\s+(?:onto|to|on)\s+"
                    r"(?P<nere>(?:the|his|her)\s+(?:[\w-]+,?\s+){0,3}?(?:floor|ground|sand|floorboards|planks|tiles|stones|pavement|cobblestones|grass|snow|ice|deck|table|carpet|rug|soil|mud|steps?|feet))\b"
                    r"(?!\s*,?\s+(?:and|then|where|breaking|shattering|spilling)\b)", re.I)


# "The bowl slips from her hands and breaks again on the table. She stares at the pieces" (seramik onarımcısı, 1 Ocak): "is in mid-air ... and breaks again" yazılıyordu; kare kırıldıktan sonrasıdır
_DUSUP_KIRILAN = re.compile(r"\b(?P<ne>(?:the|his|her|one|an?)\s+(?:[\w-]+\s+){0,3}?[a-z]+)\s+(?:slips|falls|drops|tumbles)\s+(?:(?:from|out\s+of|off)\s+(?:(?:the|his|her)\s+)?(?:[\w'’-]+\s+){0,3}?[\w'’-]+\s+)?and\s+"
                            r"(?:breaks|shatters|smashes|bursts)(?:\s+(?:again|apart|loudly))?(?:\s+(?:in)?to\s+(?:a\s+(?:thousand|hundred)\s+)?(?:pieces|shards|bits))?\s+(?:on|onto|against|across)\s+"
                            r"(?P<nere>(?:the|his|her)\s+(?:[\w-]+\s+){0,3}?[a-z]+)(?=\s*[.,;!?])", re.I)


def dusen_esya(metin: str) -> str:
    """Düşen küçük eşya karede bir tanedir ve havadadır; düşüp kırılan, parçaları yerde durandır."""
    metin = _DUSUP_KIRILAN.sub(lambda m: f"{m['ne']} lies broken in pieces on {m['nere']}", metin)
    return _DUSEN.sub(lambda m: f"{m['ne']} is in mid-air, falling {m['nerden']} toward {m['nere']}", metin)


# "He crawls face-down along the silver aluminum ladder" (224. deneme, 1 Ocak): merdiven iki ayağı açık, dik çizildi, adam üstünden aştı. "Crawls" karede yarı doğrulmuş
# bir adam ve ikinci bir köpek verdi; "lies flat on his stomach ... both arms reaching forward" adamı buza yatırdı, merdiveni altına koydu.
_MERDIVEN = r"(?P<ad>(?:(?!(?:and|beside|near|with|to|towards?|from|by|under|behind|at|in|on|against|along|across|over|the|his|her)\b)[\w-]+\s+){0,4}?(?:ladder|plank|board))\b"
_UZANAN = re.compile(rf"\b(?:crawl(?:s|ing)|inch(?:es|ing)|l(?:ies|ying))\b[^.;!?|]{{0,60}}?\b(?:on|along|across|over)\s+(?:the|his|her)\s+{_MERDIVEN}[^.!?|]*[.!?]", re.I)
_SURUNUR = re.compile(rf"\b(?P<kim>he|she)\s+(?:\w+ly\s+)?(?:crawls|inches)\s+(?:(?:\w+ly|forward|flat|face-down|on\s+(?:his|her)\s+(?:stomach|belly))\s+)*(?:on|along|across|over)\s+(?:the|his|her)\s+"
                      rf"{_MERDIVEN}(?P<nereye>\s+towards?\s+(?:(?!from\b)[\w'’-]+\s*){{1,7}}?)?(?:\s+from\s+(?:left\s+to\s+right|right\s+to\s+left))?(?=[,.;!?])", re.I)
_YATARAK = re.compile(rf"\blying\s+(?:flat|face-down|on\s+(?:his|her)\s+(?:stomach|belly))\s+on\s+(?:the|his|her)\s+{_MERDIVEN},\s+(?P<kim>he|she)\s+(?=[a-z]+s\b)", re.I)


def yatik_merdiven(metin: str) -> str:
    """Üstünde sürünülen merdiven ya da kalas yerde boylu boyunca yatar, sürünen kişi de üstüne yüzüstü uzanır."""
    def bir(sahne: str) -> str:
        m = _UZANAN.search(sahne)
        if not m or re.search(rf"\b{re.escape(m['ad'].split()[-1])}\b[^.]{{0,40}}\blies\s+(?:flat|stretched)\b", sahne, re.I):
            return sahne
        once = re.split(r"[.!?|]\s+", sahne[:m.start()])[-1]
        # "A whole tuna lies on the board" (suşi ustası, 1 Ocak): balığın tahtası yere, gövdesinin altına konuyordu
        if re.match(r"lie|lying", m[0], re.I) and once.strip() and not re.search(r"\b(?:he|she|they)\b", once, re.I) and not _INSAN_SOZU.search(once):
            return sahne
        yer = next((y for y in ("ice", "snow", "mud", "sand") if re.search(rf"\b{y}\b", sahne[max(0, m.start() - 700):m.end() + 300], re.I)), "ground")
        onun = lambda x: ("his", "him") if x["kim"].lower() == "he" else ("her", "her")  # noqa: E731
        cumle = _SURUNUR.sub(lambda x: f"{x['kim']} lies flat on {onun(x)[0]} stomach on top of the {x['ad']}, stretched out low along the {yer}, both arms reaching forward{x['nereye'] or ''}", m.string[:m.end()])
        cumle = _YATARAK.sub(lambda x: f"{x['kim'].capitalize()} lies flat on {onun(x)[0]} stomach on top of the {x['ad']}, {onun(x)[0]} chest, belly and legs down on it, and ", cumle)
        return f"{cumle} The {m['ad']} lies flat on the {yer}, under the body.{sahne[m.end():]}"
    return " ||| ".join(map(bir, metin.split(" ||| "))) if _UZANAN.search(metin) else metin


# "The magic lamp lies on the central stone pedestal. ... The broken magic lamp glimmers on the ground below" (217. prova, 1 Ocak): hiç kımıldamayan lamba son karede hem kaidede hem kumda, iki tane çizildi.
_ZEMINDE_YATAN = (r"\b(?P<basi>[Tt]he\s+(?:[\w-]+\s+){{0,2}}?{0}\s+(?:\w+ly\s+)?(?:lies|rests|sits|stands|glimmers|gleams|glints|glows|shines|sparkles|remains|stays|waits|is)\s+(?:\w+ly\s+)?)"
                r"on\s+the\s+(?:[\w-]+\s+){{0,2}}?(?:ground|floor|sand|dirt|earth)\b(?:\s+(?:below|beneath|nearby|underneath))?(?=\s*[,.;]|\s+(?:below|beneath|beside|near|behind|in)\b)")
_YERINDEN_EDER = (r"\b(?:falls?|falling|drops?|dropp\w+|tumbl\w+|roll\w*|slips?|slid\w*|knock\w*|throw\w*|toss\w*|kick\w*|pick\w*|tak\w+|grab\w*|lift\w*|hold\w*|rais\w+|carr\w+|clutch\w*|put\w*|plac\w+|set(?:s|ting)|lay\w*|hurl\w*|"
               r"push\w*|snatch\w*|grip\w*|cradl\w+|lower\w*|catch\w*|fling\w*|sweep\w*|topple\w*|bounc\w+|hug\w*|pull\w*|bring\w*|hand(?:s|ing)|giv\w+|finds?|bur(?:y|ies)|digs?)\b")


def yerindeki_esya(metin: str) -> str:
    """Filmde kimsenin yerinden oynatmadığı ana eşya her sahnede dünyada yazdığı yerdedir."""
    esya = re.search(r"\bKey object:\s+(?:the|an?|his|her)\s+([^,.;|]+)", metin, re.I)
    ad = esya[1].strip() if esya else ""
    yer = ad and re.search(rf"\bThe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(ad)}\s+(?:lies|rests|sits|stands|is)\s+((?:on|in|inside)\s+(?:the|an?)\s+(?:[\w-]+\s+){{0,3}}?"
                           rf"(?:pedestal|altar|table|workbench|bench|desk|shelf|counter|podium|plinth|stand|chest|crate|barrel|stump|windowsill|mantelpiece|nightstand|dresser|cabinet|niche))\.", metin[:esya.start()], re.I)
    if not yer:
        return metin
    isler = " ".join(x[x.find(".", x.find("Key object:")) + 1:] for x in metin.split("|||"))
    son = re.escape(ad.split()[-1])
    if re.search(rf"{_YERINDEN_EDER}[^.!?]*\b(?:{son}|it)\b|\b(?:{son}|it)\s+(?:\w+ly\s+)?{_YERINDEN_EDER}", isler, re.I):
        return metin
    return re.sub(_ZEMINDE_YATAN.format(re.escape(ad)), lambda m: f"{m['basi']}{yer[1]}", metin)


# "the history book, ..., deep maroon cover, gold-embossed title" (15:00 videosu, 1 Ocak): kapağa "RESCUTED TUROVENI" gibi uydurma harfler çizildi, beş saniye ekranda kaldı. Aynı tohumda
# "gold-embossed border" yazınca kapak yazısız, kenarı süslü çıktı. Yazısı okunan ya da hikâyede geçen kitap kalır.
_KITAP = (r"(?:book|notebook|journal|diary|photo\s+album|album|tome|ledger|atlas|scrapbook|logbook|sketchbook|songbook|cookbook|storybook|volume|bible|encyclopa?edia)")
_KAPAK_YAZISI = re.compile(r"(?P<ile>\b(?:with|in)\s+)?(?P<art>\ban?\s+|\bthe\s+)?(?P<sifat>\b(?:(?:gold(?:en)?|silver|gilt|gilded|faded|brass|copper|white|black|ornate|worn|old|embossed|stamped|printed|tooled|engraved|raised|shiny|"
                           r"large|small|simple)[\s-]+){1,4})(?:titles?|lettering|letters|text|inscription|words|writing)\b", re.I)
_YAZIYI_OKUR = re.compile(r"\b(?:title|lettering|letters|inscription|words|writing)\b", re.I)


def yazisiz_kapak(metin: str) -> str:
    """Kitabın tarifindeki "gold-embossed title" -> "gold-embossed border": kapağa okunmaz harf çizilmesin."""
    def yaz(c: re.Match) -> str:
        if not re.search(rf"\b{_KITAP}\b", c[0], re.I):
            return c[0]
        return _KAPAK_YAZISI.sub(lambda m: f"{m['ile'] or ''}{m['art'] or ('a ' if m['ile'] else '')}{m['sifat']}border", c[0])
    tarifler = re.findall(r"Key object:[^.!?|]*", metin, re.I)
    if not tarifler or any(_YAZIYI_OKUR.search(re.sub(r"Key object:[^.!?|]*", "", s, flags=re.I)) for s in metin.split("|||")):
        return metin
    return re.sub(r"Key object:[^.!?|]*", yaz, metin, flags=re.I)


# "He thrusts his shoulder against the massive stone gate" (15:00 videosu, 1 Ocak): dünya cümlesi yalnız taş kemeri anlatıyordu. Ana karede kemer ardına kadar açık çıktı, adam açık kemerin
# önünde torununu itti; sonraki sahnede "as he leans harder" kapısız çizildi, açılan kapı bambaşka bir kapıydı. Kapının kanatları dünya cümlesine, kapalı olduğu itilen sahneye yazılır.
_KAPI = r"(?:gates?|doors?|gateway|portal)"
_KAPI_ADI = rf"the\s+(?:(?!(?:and|of|in|on|with|open)\b)[\w-]+,?\s+){{0,4}}?{_KAPI}\b(?!['’-]|\s+(?:frame|post|handle|bell|knob|step|open)\b)"
_ZORLA = r"(?:with\s+(?:all\s+)?(?:his|her|its)\s+(?:whole\s+|full\s+)?(?:strength|might|weight|force|body)|hard(?:er)?|again|once\s+more|with\s+both\s+hands)"
_KAPIYI_ITER = re.compile(rf"\b(?:(?:thrust|hurl|throw|ram|slam|heave|strain|brace|drive)s?\s+(?:(?:his|her|its|(?:him|her|it)self)\s*(?:(?:whole|full|entire|left|right|bony|broad)\s+)?(?:shoulders?|weight|back|body)?\s+)?"
                          rf"(?:{_ZORLA}\s+)?(?:against|at|into|on)\s+|(?:lean|press|push|set|put)(?:s|es)?\s+(?:his|her|its)\s+(?:(?:whole|full|entire|left|right|bony|broad)\s+)?(?:shoulders?|weight|back|body|palms|hands)\s+"
                          rf"(?:{_ZORLA}\s+)?(?:against|into|on)\s+|(?:lean|press)(?:s|es)?\s+{_ZORLA}\s+(?:against|into|on)\s+|(?:push|shove|heave)(?:s|es)?\s+(?:{_ZORLA}\s+)?(?:(?:against|at|on)\s+)?)(?P<ne>{_KAPI_ADI})", re.I)
_KAPI_ACILIR = re.compile(rf"\b{_KAPI}\b[^.;]*?\b(?:gives?\s+way|ajar|opens?|swings?|bursts?|breaks?|falls?|moves?|slides?)\b|\bopens?\s+the\s+(?:[\w-]+\s+){{0,3}}?{_KAPI}\b", re.I)
_DAHA_ITER = re.compile(r"\b(?:lean|push|presse|press|strain|heave|shove)s\s+(?:harder|again|once\s+more|with\s+all\s+(?:his|her|its)\s+(?:strength|might|weight))(?=\s*[.,;]|\s+(?:and|as|while)\b)", re.I)
_KEMERLI = re.compile(r"\bThe\s+(?:(?!(?:and|of|iron|garden|metal|barred|wire|wrought-iron)\b)[\w-]+,?\s+){0,4}?(?:gate|gateway|portal)\s+(?:stands|rises|towers|looms|sits|is|blocks)\b[^.!?]*[.!?]", re.I)
# Üç yazım çizildi (352x640, aynı tohum): "two tall wooden doors fill the arch" kapıyı yarı açık, "its leaves are shut tight" üstünden gök görünen kapı verdi; aşağıdaki kemeri bütünüyle kapattı
_KANATLAR = "A huge wooden castle door with black iron bands fills its arch completely, up to the pointed top."
_ICERISI = re.compile(rf"^(?:Elsewhere,\s+)?(?:inside|in|within)\s+(?:the|an?)\s+[^.!?]*\b(?:interior|inside|chamber|passage|hall|room)\b[^.!?]*\b{_KAPI}\b[^.!?]*[.!?]$", re.I)
_ICERI_GIRER = re.compile(r"\b(?:steps?|walks?|goes|runs?|enters?|slips?|crawls?|climbs?)\s+(?:\w+ly\s+)?(?:inside|in|through|into)\b|\benters\b", re.I)


def kapiyi_iter(metin: str) -> str:
    """Zorlanan kapı açılana kadar her sahnede kapalıdır, iten kişi yüzü ona dönük tam önünde durur; açıldığı sahne kapının önünde geçer."""
    from otonom_denetci import _insan
    from otonom_kareler import _DISIL, _ERIL, _ad, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    bas = sahneler[0][0]
    if len(sahneler) < 2 or not _insan(bas) or not re.search(rf"\b{_KAPI}\b", metin, re.I) or re.search(r"\b(?:right at|leans hard into) the shut\b", metin) \
            or re.search(rf"Key object:[^.,]*\b{_KAPI}\b", metin, re.I):        # sökülmüş kapı eşyadır: "pushes the green door in front of him like a raft"
        return metin
    ortak = yinelenen(sahneler)
    o = "She" if _DISIL.search(bas) and not _ERIL.search(bas) else "He"
    iye = "her" if o == "She" else "his"
    olaylar = [[k for k, x in enumerate(c) if k and x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)] for c in sahneler]
    kemer = next((x for x in sahneler[0] if x in ortak and _KEMERLI.match(x) and not re.search(r"\bdoors?\b", x, re.I)), "")          # bahçe ve demir kapı değil, taş kemer
    ne, ilk, acildi = "", None, None
    for i, (c, olay) in enumerate(zip(sahneler, olaylar)):
        for k in olay:
            if ne and _KAPI_ACILIR.search(c[k]):
                acildi = i
                break
            if ne and (m := _DAHA_ITER.search(c[k])):
                c[k] = f"{c[k][:m.end()]} against {ne}{c[k][m.end():]}"
            m = _KAPIYI_ITER.search(c[k])
            if not m or not re.match(r"(?:[^,.]*,\s+)?(?:he|she|the\s+(?:[\w-]+\s+){1,3}?)\b", c[k], re.I) or any(_KAPI_ACILIR.search(c[j]) for j in olay if j >= k):
                continue
            adi = m["ne"].split()[-1].lower()
            if adi in ("gate", "gates", "gateway", "portal") and not kemer and not re.search(r"\b(?:iron|metal|steel|garden|farm|wooden|barred|picket|rusty|rusted)\b", m["ne"], re.I):
                return metin            # dünya cümlesi başka türlü yazılmış taş kapı: kanatlarını otonom_ayni.kapali_kapi yazar
            ne, ilk = re.sub(r"^The\b", "the", m["ne"]), i if ilk is None else ilk
            kapali = "the shut wooden castle door" if kemer and adi in ("gate", "gates", "gateway", "portal") else f"the shut {adi}"
            onu = "them" if kapali.endswith("s") else "it"
            yanlar = [y[1] for x in c if (y := _YAN_TARIFI.match(x))]
            kisiler = [t.split(",")[0] for t in yanlar if not canli_hayvan(t) and _insan(t) == 1]
            hayvanlar = [t.split(",")[0] for t in yanlar if canli_hayvan(t)]
            # "The goat lowers its head and rams the lower hinge" (kale sokağındaki kardeşler, 2 Ocak): iş yapan hayvan arkada durup seyretmez
            kendi_isi = bool(hayvanlar) and any(re.match(rf"(?:and\s+)?the\s+(?:[\w-]+\s+)?{re.escape(hayvanlar[0].split()[-1])}\s+(?:\w+ly\s+)?(?!stands|watches|waits|sits|looks|is\b|wags|barks)[a-z]+s\b", c[j], re.I) for j in olay)
            # Kapı karşıdan görünür. Yandan istenince adam ile torun yüz yüze durup el ele tutuştu (dört çizim), yalnız adam kapıdan ayrı duran ikinci bir kanadı itti; arkadan istenince
            # kapıya dönüp itti. İtiş ayrı cümleyle bir daha anlatılınca aynı adam iki kez çizildi: sözün kendisi değişir
            if kisiler and re.search(rf"\b{re.escape(kisiler[0].split()[-1])}\b", " ".join(c[j] for j in olay), re.I):
                c[k] = (f"The {_ad(bas)} and {kisiler[0]} stand side by side right at {kapali} with their backs to the camera, arms stretched forward, palms flat on {onu}, pushing with all their weight."
                        + (f" {hayvanlar[0][:1].upper()}{hayvanlar[0][1:]} stands right behind them and watches." if hayvanlar and not kendi_isi else ""))
                kim = "all of them"
            else:
                c[k] = f"{c[k][:m.start()]}leans hard into {kapali}, {iye} back to the camera, {iye} shoulder and both palms pressed flat on {onu}{c[k][m.end():]}"
                kim = f"{iye} whole body and {hayvanlar[0]}" if hayvanlar and re.search(rf"\b{re.escape(hayvanlar[0].split()[-1])}\b", " ".join(c[j] for j in olay), re.I) else f"{iye} whole body"
            cekim = f"Medium wide shot from behind, eye-level, static shot, {kim}{' whole' if kim == 'all of them' else ''} in the frame."
            kamera = [j for j, x in enumerate(c) if j > k and re.search(r"\b(?:shot|close-?up)\b(?!\s+(?:on|with|in)\b)", x, re.I)]
            if kamera and not any(_YANDAN.search(c[j]) for j in kamera):
                for j in kamera:
                    c[j] = ""
                c[kamera[0]] = cekim
            break
        if acildi is not None:
            break
    if ilk is None:
        return metin
    # "Inside the dim interior of the ancient gate ... The gate now stands ajar, revealing a dark interior" (aynı video): kapı yeni açılıyor, içeri giren yok; sahne kapının önünde geçer
    dunya = [x for x in sahneler[ilk][1:] if x in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:", x, re.I) and sahneler[ilk].index(x) < (olaylar[ilk] or [1])[0]]
    if acildi is not None and len(sahneler[acildi]) > 2 and dunya and _ICERISI.match(sahneler[acildi][1]) and not any(_ICERI_GIRER.search(sahneler[acildi][k]) for k in olaylar[acildi] if k > 1):
        sahneler[acildi][1:2] = dunya
    if kemer and acildi is not None and not re.search(r"\bdoors?\b", " ".join(x for x in sahneler[acildi][1:] if x not in ortak), re.I):
        k = max((k for k, x in enumerate(sahneler[acildi]) if x not in ortak and _KAPI_ACILIR.search(x)), default=None)
        if k is not None:
            sahneler[acildi][k] += " The huge wooden castle door in the arch stands half open."
    if kemer:
        sahneler = [[y for x in c for y in ([x, _KANATLAR] if x == kemer else [x])] for c in sahneler]
    return " ||| ".join(" ".join(filter(None, c)) for c in sahneler)


_COCUGU = re.compile(r"\b(?:son|daughter|grandson|granddaughter|boy|girl|child|toddler|baby|\d{1,2}-year-old|(?:five|six|seven|eight|nine|ten|eleven|twelve)[- ]year)", re.I)
_BUYUKLER = (("parents", "father mother dad mom mum papa mama"), ("grandparents", "grandfather grandmother grandpa grandma granddad granny"))


def aile_adiyla(metin: str) -> str:
    """"The newborn asleep between its parents", "he hugs his children" (1 Ocak): sahnede adı yazılan ikinci ve üçüncü kişinin kendisidir. "Parents" ve "children"
    kalabalık sözü olduğundan sahneye yeni insanlar isteniyor, kişi ve el soruları düşüyordu."""
    def sahne(s: str) -> str:
        m = re.search(r"Second character:\s+(the\s+([^,.]+)),([^.]*)\.\s*Third character:\s+(the\s+([^,.]+)),([^.]*)\.", s)
        if not m:
            return s
        adlar, ikisi = (m[2].split()[-1].lower(), m[5].split()[-1].lower()), f"{m[1]} and {m[4]}"
        sozler = next(([cogul] for cogul, tekler in _BUYUKLER if all(x in tekler.split() for x in adlar)), [])
        if all(_COCUGU.search(f"{ad} {tarif}") for ad, tarif in zip(adlar, (m[3], m[6]))):
            sozler = ["children", "kids", "grandchildren", "little ones"]
        if not sozler:
            return s
        is_ = re.sub(rf"\b(the|his|her|its|their)\s+(?:(?:two|both|young|little|small|old|tired|happy)\s+){{0,2}}(?:{'|'.join(sozler)})\b(?!['’])", lambda x: ("T" if x[1][0].isupper() else "t") + ikisi[1:],
                     s[m.end():], flags=re.I)
        return s[:m.end()] + is_
    return "|||".join(sahne(s) for s in metin.split("|||"))


def tekerlekli(metin: str) -> str:
    """Bir sahnede "her racing wheelchair" diye oturduğu sandalye öbür sahnelerde anılmayınca kahraman ayakta çiziliyordu: kişi cümlesine yazılır, ana karede de oturur."""
    if not re.search(r"\bwheelchair\b", metin, re.I):
        return metin
    # "He pushes his father's wheelchair along the path": babanın içinde oturduğu yazmıyordu
    metin = re.sub(r"\b(push(?:es|ing)?)\s+((?:his|her|the)\s+(?:[\w-]+\s+)?[\w-]+)['’]s\s+((?:(?!(?:empty|folded|broken)\b)[\w-]+\s+){0,2}?)"
                   r"wheelchair\b(?![^.!?]*\b(?:sits?|sitting|empty|into)\b)", r"\1 the \3wheelchair, \2 sitting in it,", metin, flags=re.I)
    metin = re.sub(r"(sitting in it),(?=\s*[.,;])", r"\1", metin)
    ilk = metin.split(".")[0].strip()
    zamir = "her" if re.search(r"\b(?:woman|girl)\b", ilk, re.I) else "his" if re.search(r"\b(?:man|boy)\b", ilk, re.I) else ""
    sahneler = metin.split("|||")
    # "A wheelchair basketball player ..." (uydurma film, 1 Ocak): sandalye yalnız işinin adında geçiyordu, oyuncu ayakta çiziliyordu
    isi = zamir and re.search(r"\bwheelchair\s+(racer|user|athlete|player|dancer|basketball|tennis|rugby)\b", ilk, re.I)
    if isi and not re.search(r"\bwheelchair\b", " ".join(x.replace(ilk, "") for x in sahneler), re.I):
        sandalye = {"racer": "racing ", "user": "", "dancer": ""}.get(isi[1].lower(), "sports ") + "wheelchair"
        o, bolunmus = "She" if zamir == "her" else "He", [re.split(r"(?<=[.!?])\s+", x.strip()) for x in sahneler]
        ortak = yinelenen(bolunmus)
        for c in bolunmus:
            i = next((i for i, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)), None)
            if i is not None:
                c[i] = re.sub(r"\b(into|in|from|out\s+of)\s+(the|his|her)\s+chair\b", rf"\1 \2 {sandalye}", c[i], flags=re.I)
                dusen = re.search(rf"\b(?:{o}|falls|lies|crawls)\b[^.!?]*\b(?:falls|lies|crawls|lying)\b", c[i], re.I)
                if dusen or not re.search(r"\bwheelchair\b", c[i]):
                    c.insert(i + 1, f"{zamir.capitalize()} {sandalye} lies on its side next to {'her' if zamir == 'her' else 'him'}." if dusen else f"{o} sits in {zamir} {sandalye}.")
        return " ||| ".join(" ".join(c) for c in bolunmus)
    if not zamir or re.search(r"\bwheelchair(?!\s+(?:racer|user|athlete|player|dancer|basketball))\b", ilk, re.I) or not all(s.strip().startswith(ilk) for s in sahneler) or not (yer := re.search(r",\s*wearing\b", ilk)):
        return metin
    isler = " ".join(s.strip()[len(ilk):] for s in sahneler)
    kendi = re.search(rf"\b{'She' if zamir == 'her' else 'He'}\b[^.!?]*?\b{zamir}\s+((?:[\w-]+\s+){{0,3}}?)wheelchair\b", isler)
    # Ayağa kalkan ya da başkasını iten kahraman sandalyede değildir
    if not kendi or re.search(r"\b(?:stands?|rises?|gets?|climbs?|walks?|runs?|lies|lying|falls?|jumps?|dances?|standing|walking|running)\b", " ".join(re.findall(r"\b(?:He|She)\b[^.!?,]*", isler))) \
            or re.search(r"Second character:\s+the\s+[^.]*\bwheelchair\b", metin, re.I):
        return metin
    yeni = f"{ilk[:yer.start()]}, sitting in {'an' if re.match('[aeiou]', kendi[1], re.I) else 'a'} {kendi[1]}wheelchair{ilk[yer.start():]}"
    return "|||".join(s.replace(ilk, yeni, 1) for s in sahneler)


# "The passenger sits in the back seat and holds her belly, the driver turns around" (taksi provası, 1 Ocak): taksi hiç çizilmedi, yolcu yağmurda yolun ortasında bir
# sandalyede oturdu, şoför yanında ayakta durdu. Aracın içi, şoförün yeri ve camdan görülen orta plan yazılınca ikisi de taksinin içindeydi.
_KAPALI_TASIT = r"(?:car|truck|van|taxi|cab|lorry|pickup|ambulance|minibus|limousine|minivan|jeep)"
_TASIT_ADI = re.compile(rf"\b(?:the|an?|his|her)\s+((?:(?!(?:and|of|in|on|to|with|past|over|toy|model|open|back|front|rear|passenger|driver['’]?s?|parked)\b)[\w-]+\s+){{0,3}}?"
                        rf"{_KAPALI_TASIT})\b(?!\s+(?:keys?|doors?|wheels?|windows?|engine|horn|driver|radio)\b)", re.I)
_KOLTUKTA = (r"(?:sits?|is\s+sitting|slumps?|leans?\s+back|waits?|sleeps?|cries|slides?|climbs?|gets?)\s+(?:\w+ly\s+|down\s+|alone\s+)?(?:in|into|on|onto)\s+the\s+(?P<yer>back|rear|front|passenger)\s+seat\b"
             rf"(?:\s+(?:of|in)\s+(?:the|his|her)\s+(?:[\w-]+\s+){{0,3}}?{_KAPALI_TASIT}\b)?(?!\s+(?:behind|beside|next)\b)")


def arabanin_icinde(metin: str) -> str:
    """Biri arka ya da ön koltukta oturan iki kişinin sahnesi aracın içinde geçer, ikisi de camdan görünür."""
    if not re.search(r"\b(?:back|rear|front|passenger)\s+seat\b", metin, re.I) or re.search(r"\b(?:convertible|cabriolet|motorcycle|scooter|carriage|cockpit|train|plane)\b", metin, re.I):
        return metin
    ilk = metin.split(".")[0]
    meslek = re.search(rf"\b({_KAPALI_TASIT})\s+driver\b", metin, re.I)

    def sahne(s: str) -> str:
        m = re.search(r"Second character:\s+the\s+([^,.]+),([^.]*)\.", s)
        if not m or "Third character:" in s or re.search(rf"\b(?:inside|interior|cabin)\b[^.]*\b{_KAPALI_TASIT}\b", s, re.I):
            return s
        bas, olay = s[:m.end()], s[m.end():]
        o = re.search(rf"(?P<kim>\b(?:he|she)|\b(?:the|his|her)\s+{re.escape(m[1])})\s+{_KOLTUKTA}", olay, re.I)
        if not o:
            return s
        hero = "she" if re.search(r"\b(?:woman|girl|her)\b", ilk, re.I) else "he"
        oteki = f"the {m[1]}" if re.fullmatch("he|she", o["kim"], re.I) else hero
        onun = hero if oteki == hero else "she" if re.search(r"\b(?:woman|girl|her)\b", m[2], re.I) else "he"
        tasit = next((x[1] for x in _TASIT_ADI.finditer(" ".join(x.split("Second character:")[-1] for x in metin.split("|||")))), meslek[1] if meslek else "car")
        yeri = f"{'behind' if o['yer'].lower() in ('back', 'rear') else 'beside'} {'her' if onun == 'she' else 'him'}"
        oturan = re.sub(r"\b(?:slides?|climbs?|gets?)\s+(?:down\s+)?(?:in|into|on|onto)\b", "sits in", o[0], flags=re.I)          # binerken çizilince dışarıda kalıyor
        cumle_basi = max(olay.rfind(x, 0, o.start()) for x in (". ", "! ", "? ")) + 1
        arada = f" Inside the {tasit}, seen from the side through its open windows, {oteki} sits in the driver's seat at the steering wheel."
        olay = f"{olay[:cumle_basi]}{arada}{olay[cumle_basi:o.start()]}{oturan} {yeri}{olay[o.end():]}"
        return bas + re.sub(r"(?<=\. )(?:(?:extreme |medium )?(?:wide|full|long)|full[- ]body|medium|close-up)\b[^.]*\.", "Medium shot, eye-level, static shot, both faces in the frame.", olay, count=1, flags=re.I)
    return "|||".join(sahne(s) for s in metin.split("|||"))


_UCAR = r"biplane|airplane|aeroplane|plane|seaplane|glider|aircraft|helicopter|hot-air\s+balloon|balloon|airship"


def kalkan_ucak(metin: str) -> str:
    """"The grass drops away beneath the wheels. The girl throws both arms up in the front seat" (pilot nine ve torunu, 2 Ocak): uçak adıyla anılmayınca ikisi çimende duruyor, uçak arkada bekliyordu."""
    if not (m := re.search(rf"\b(?:the|an?|his|her)\s+((?:(?!(?:and|of|in|on|to|with|over|toy|model|paper|folded|small|tiny|wooden)\b)[\w-]+\s+){{0,2}}?(?:{_UCAR}))\b(?!['’-])", metin, re.I)):
        return metin
    ad = re.sub(r"^(?:the|an?|his|her)\s+", "", m[1])
    yer = "basket" if "balloon" in ad.lower() else "open cockpit" if re.search(r"biplane|glider", ad, re.I) else "cockpit"
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler)
    for c in sahneler:
        olay = [k for k, x in enumerate(c) if x not in ortak and not _YAN_TARIFI.match(x) and not x.startswith("Key object:") and not re.match(r"(?:Extreme\s+)?(?:Close-up|Medium|Wide|Full)\b", x, re.I)]
        if any(re.search(rf"\b(?:{_UCAR})\b", c[k], re.I) for k in olay):
            continue
        for k in olay:
            if m := re.match(r"(The\s+(?:[\w-]+\s+){0,2}?(?:grass|ground|runway|earth|airfield|fields?|meadow|village|town|city|sea|trees|beach|valley|world))\s+(?:drops?|falls?|sinks?|slips?|shrinks?)\s+away(?:\s+(?:beneath|below|under)(?:\s+(?:the\s+(?:wheels|wings|basket)|them|her|him))?)?(?=[.,])", c[k], re.I):
                c[k] = f"The {ad} flies low above {m[1][0].lower()}{m[1][1:]}, the two of them seated in its {yer}{c[k][m.end():]}" if any(_YAN_TARIFI.match(x) for x in c) else f"The {ad} flies low above {m[1][0].lower()}{m[1][1:]}{c[k][m.end():]}"
                break
    return " ||| ".join(" ".join(c) for c in sahneler)


# "They all eat bread from the clay oven at a low table" (uydurma film, 1 Ocak): bot yan kişiyi yalnız adının geçtiği sahneye yazar. Ninenin yanına asker eklendi, torun
# eksik kaldı, denetçi de "tam iki kişi" sordu. Üçlü filmde "hepsi" diyen sahneye iki yan kişinin de tarifi girer.
_HEPSI = re.compile(r"(?:They\s+all|All\s+(?:three|of\s+them)|The\s+three(?:\s+of\s+them|\s+friends)?|The\s+(?:whole|entire)\s+family|Together,?\s+they\s+all)\b", re.I)
_YAN_TARIFI = re.compile(r"(?:Second|Third)\s+character:\s*(the\s+[^,.]{2,40},.*)", re.I | re.S)


def hep_birlikte(metin: str) -> str:
    """Üç kişilik filmde "They all ..." diyen sahneye anılmayan yan kişiler de yazılır."""
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    yanlar = {}
    for c in sorted(sahneler, key=lambda c: -sum(bool(_YAN_TARIFI.match(x)) for x in c)):          # ikisinin birlikte olduğu sahnenin sırası geçerlidir
        for x in c:
            if m := _YAN_TARIFI.match(x):
                yanlar.setdefault(m[1].split(",")[0].lower(), m[1])
    if len(yanlar) != 2 or not any(_HEPSI.match(x) for c in sahneler for x in c):
        return metin
    ortak = yinelenen(sahneler)
    for c in sahneler:
        olay = next((i for i, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)), None)
        if olay is None or not _HEPSI.match(c[olay]) or any(_YAN_TARIFI.match(x) for x in c[olay:]):
            continue
        c[:olay] = [x for x in c[:olay] if not _YAN_TARIFI.match(x)]
        yer = next((i for i, x in enumerate(c) if x.startswith("Key object:") or _HEPSI.match(x)), 0)
        c[yer:yer] = [f"{sira} character: {tarif}" for sira, tarif in zip(("Second", "Third"), yanlar.values())]
    return " ||| ".join(" ".join(c) for c in sahneler)


# "The thief drops the knife and the three share rice balls", "The dog leads them to a hidden garden", "She wraps his arm with her scarf" (üç karakterli uydurma filmler, 1 Ocak): bot yan kişiyi yalnız
# adının geçtiği sahneye yazıyor, iki yan karakterli filmde zamirle anılan öteki karede hiç yoktu: çocuk sofrada, yaralı haberci kendi sarılan kolunda çizilmiyordu
_UCU_DE = re.compile(r"\b(?:the|all)\s+three(?:\s+of\s+them|\s+friends)?\s+(?!of\b)(?:\w+ly\s+)?"
                     r"(?!(?:[\w-]+\s+){0,2}?(?:strands|days|hours|nights|steps|times|men|women|boys|girls|dogs|cats|children|[\w-]+s\s+(?:of|in|on|from|with|are)\b))[a-z]+|"
                     r"\b(?:the|all)\s+three\s+of\s+them\b|\bthey\s+[^.,;]+,\s+all\s+three\b(?=\s*[.,;]|\s+of\s+them\b)|\ball\s+of\s+them\s+(?:\w+ly\s+)?(?:drink|eat|sit|laugh|smile|walk|run|sleep|dance|sing|hug|"
                     r"stand|watch|look|wave|cheer|share|go|climb|jump|swim|rest|gather|lie|ride|enter|"
                     r"step|cross)\b", re.I)
_ONLAR = (r"(?:them\b(?!selves)|both(?:\s+of\s+them\b|\s+(?:children|kids|boys|girls)\b|(?=\s*(?:[.,;!]|$)|\s+(?:and|on|in|at|from)\b))"
          r"|(?:the|both|his|her)\s+(?:two\s+)?(?:children|kids)\b)")
_ONLARA = re.compile(r"(?:\w+ly\s+)?(?:(?:lead|guide|follow|greet|welcome|join|invite|thank|hug|surround|chase|stop|face|watch|meet|show|warn|find|catch|see|"
                     r"help|save|free|drag|pull|push|wave|smile|look|stare|bark|point|nod|bow|walk|run|come|hurr|"
                     r"wait|lunge|leap|jump|block|attack)\w*\s+"
                     r"(?:\w+ly\s+)?(?:to|at|for|after|toward|towards|behind|beside|with|in\s+front\s+of)?\s*"
                     rf"{_ONLAR}|"
                     rf"(?:pour|serv|read|sing|cook|tell|giv|hand|show|play|bring|offer|throw|carr)\w*\s+[^,;]*\b(?:to|for|with)\s+{_ONLAR}|"
                     rf"[^.,;]*\b(?:and|to)\s+(?:lets?|leads?|guides?|ushers?|waves?|invites?|pulls?|hides?|hugs?|wraps?|warms?|welcomes?|hands?|gives?|serves?|joins?|takes?)\s+(?:{_ONLAR})|"
                     r"[^,;]*\b(?:before|behind|beside|around|toward|towards|between|in\s+front\s+of)\s+"
                     rf"{_ONLAR})", re.I)
_COGUL_ESYA = re.compile(r"\b(?:the|his|her|its|their|some|two|three|many|old|small)\s+(?:[\w-]+\s+){0,2}?(?!(?:\w+(?:ss|us|is)|always|towards|dress|grass|was|has)\b)[a-z]{2,}s\b"
                         r"(?=\s*(?:[.,;]|$)|\s+(?:and|on|in|from|into|under|behind|to|with|at|of|across|near|beside|off|out|up|down|over|around|while|as)\b)", re.I)


_HATIRLAR = re.compile(r"\b(?:remember|think|miss|dream|look\w*\s+for|search|wait\w*\s+for|writ|letter|photo|portrait|call|letter|grave|talk\w*\s+about|tells?\s+(?:the|them|his|her))\w*", re.I)
_GOVDESI = r"\b(?:shoulders|hands|arms|eyes|knees|feet|legs|fingers|cheeks|ears|lips|wings|paws|horns|claws|teeth)\b"          # "The bear rises on its hind legs in front of them": prenses karede yoktu
# "The floor opens. They slide down a long ramp" (arkeolog ve amcası, 1 Ocak): "opens" çoğul eşya sanılıp amca sahneden düşüyordu
_TEK_OZNE = re.compile(r"(?:^|(?<=[.!?]\s))(?:the|his|her|an?)\s+(?:[\w-]+\s+){0,2}?[\w-]*[^\Ws]\s+(?:opens|closes|stops|starts|ends|begins|breaks|snaps|shakes|trembles|creaks|rings|howls|fades|dies|cracks|collapses|"
                       r"explodes|comes|goes|falls|runs|walks|sits|stands|lies|hangs|rolls|slides|drops|flies|jumps|climbs|steps|looks|leans|rises|moves|turns|spins|swings|floats|drifts|shines|burns|glows|rests|roars|"
                       r"rumbles|sinks|grows|waits|sleeps|barks|sings|laughs|smiles|cries|clears|melts|freezes|sets|hits|drums)\b", re.I)
_IKISINE = re.compile(r"(?:he|she)\s+(?:\w+ly\s+)?(?:bows|waves|smiles|winks|points|nods|looks|runs|walks|turns|shouts|sings|reads|plays|dances|kneels|sits|stands|hugs|kisses|thanks|greets|welcomes|joins|leads|guides|"
                      r"watches|embraces|photographs|films|serves|feeds|invites|salutes|applauds|paints|draws)\s+(?:[^.,;]*?\s)?(?:both\s+of\s+them|them\s+both|the\s+two\s+of\s+them|them)(?=\s*(?:[.,;!]|$)|\s+(?:both|and|on|in|at|from|"
                      r"with|under|over|by|as|while|tightly|goodbye|through|across|to|into|again)\b)", re.I)
_COCUGA_BAKAR = re.compile(r"\b(?:dri|dry|feed|tuck|bandag|wash|wrap|comfort|cuddl|rock|lift|carr|hug|comb|warm|bath|dress|button|sooth|calm|teach|read)\w*\b(?!\s+it\b)|"
                           r"\bties\b[^.]*\b(?:under|around)\s+(?:his|her)\s+(?:chin|neck)\b", re.I)
_HAYVANA_YAPAR = re.compile(r"\b(?:strokes|pats|scratches|rubs|bandages|cleans|washes|kisses)\s+its\s+(?:arm|paw|leg|head|neck|back|ear|nose|wing|wound|fur|mane|belly|hand|chest)s?\b|"
                            r"\b(?:holds?\s+out|offers|stretches\s+out|reaches\s+out)\s+(?:an?|the|some|his|her|one)\s+(?:[\w-]+\s+){1,3}?(?:to|toward|towards)\s+it(?=\s*(?:[.,;!]|$)|\s+and\b)|"
                            r"\bwith\s+it\s+(?:safe\s+|asleep\s+|hidden\s+)?(?:inside|in|under|on)\s+(?:his|her)\s+(?:\w+\s+)?(?:hat|arms|coat|jacket|shirt|hood|pocket|lap|shoulders?|apron|scarf|sleeve)\b|"
                            r"\b(?:wash|bathe)(?:es|s)?\s+it\s+(?:in|with|under|by)\b|"
                            r"\b(?:leads?|rides?|pets|strokes?|saddles?|tames?|milks?|grooms?|calms?|feeds?|walks?)\s+it\b(?!\s+(?:into\s+the\s+(?:fire|machine|stove|oven|flames)|to\s+the\s+fire))", re.I)
_COCUKTUR = re.compile(r"\b(?:boy|girl|child|toddler|baby|kid)\b", re.I)
_SALDIRIR = r"(?:raises|lifts|swings|cracks|draws|pulls\s+out|attacks|threatens|hits|grabs|shouts|points|aims|strikes|charges|lunges)\b"
_DURDURUR = r"(?:grabs|catches|stops|blocks|holds|seizes|pulls|pushes|disarms|restrains|knocks|trips)\s+(?:him|her|his\s+(?:arm|hand|wrist|whip|sword)|her\s+(?:arm|hand|wrist))\b"
# "He sees a thorn in its paw. ||| He pulls out the thorn while the boy holds his breath" (1 Ocak): ikinci sahnede aslan yoktu
_AGDA = re.compile(r"\b(?:hangs|caught|tangled|trapped|stuck|struggles)\s+in\s+(?:an?|the|some)\s+(?:[\w-]+\s+){0,2}?(?:net|nets|snare|wire|ropes?|lines?|fence)\b|\b(?:rope|net|wire|string|line|snare|chain)\s+around\s+its\b", re.I)
_AGI_KESER = re.compile(r"(?:he|she|they)\s+(?:\w+ly\s+)?(?:cuts?|unties|loosens|saws|slices|snips)\s+(?:through\s+)?(?:one|the|an?|another)\s+(?:[\w-]+\s+)?(?:ropes?|knots?|mesh|strings?|wires?|lines?|net|cords?|threads?|loops?)\b", re.I)
_SAPLANAN = re.compile(r"\b(thorn|splinter|arrow|hook|nail|spear|needle|spine)\s+(?:stuck\s+)?(?:in|from|out\s+of)\s+(?:(its)|the\s+(?:[\w-]+\s+)?[\w-]+(?:['’]s)?)\s+\w+", re.I)


# "The turtle is caught. ||| Her brother holds the shell while she cuts" (dalgıç, 1 Ocak): kabuk kaplumbağanındır, ikinci sahnede yoktu
_HAYVAN_UZVU = re.compile(r"\b(?:the|its)\s+(?:(?:left|right|front|back|injured|broken|bleeding|trapped|huge|big|long|soft|wet)\s+)?(shell|flippers?|wings?|paws?|hoo(?:f|ves)|beak|antlers?|trunk|fur|mane|saddle|hump|udder|tusks?|"
                          r"claws?|talons?|snout|muzzle|fins?|(?:front|hind|back)\s+legs?)\b"
                          r"(?!\s+(?:of|from|on\s+the\s+(?:beach|sand|wall))\b|['’-])", re.I)
_UZVUN_SAHIBI = {"trunk": r"\b(?:elephant|mammoth)\b", "saddle": r"\b(?:horse|stallion|mare|pony|foal|camel|donkey|mule|ox|elephant|yak|llama|ostrich|dragon|reindeer)\b", "hump": r"\b(?:camel|buffalo|bison|ox|bull|zebu|whale)\b"}
# "His fingers close around one thin leg" (uçurumdaki kuzu, 1 Ocak): tutulan bacak kuzunundur, karede yalnız çobanla dedesi vardı
_ONUN_KALBI = re.compile(r"\bits\s+(?:(?:warm|soft|big|huge|round|front|cold|wet|tiny|small|beating|trembling)\s+)?(?:heart(?:beat)?|belly|knees|ribs|flank)\b(?!\s+(?:of|from)\b|['’-])")
# "She takes the hood off its head and ties the roll to its leg" (doğancının kızı, 1 Ocak): başı ve bacağı olan başka eşya yoksa
_ONUN_BASI = re.compile(r"\bits\s+(?:head|legs?|ears?|neck|tail|nose)\b(?!\s+(?:of|from)\b|['’-])")
_BASLI_ESYA = re.compile(r"\bKey object:[^.|]*\b(?:chair|table|stool|bench|doll|puppet|marionette|robot|statue|figurine|figure|toy|piano|bed|snowman|scarecrow|violin|guitar|cello|lute|kite|arrow|hammer|plane|bear|horse|mask)\b", re.I)
_BIR_BACAGI = re.compile(r"\bone\s+(?:(?:thin|tiny|hind|front|back|woolly|furry|muddy|trembling|kicking|wet)\s+){1,2}(?:legs?|paw|hoof|wing|ear)\b(?!\s+of\b|['’-])|\ba\s+(?:hanging|broken|injured|wounded|bleeding|"
                         r"bandaged|limp)\s+(?:wing|paw|hoof|beak|hind\s+leg)\b(?=\s*[.,;]|\s+and\b)", re.I)
# "and it sits on his palm" (küçük şehzade ve kaplumbağa), "It sleeps against his neck": avuçta, omuzda duran hayvandır
_OZELLIK = (r"bandages?|scar|beard|mustache|moustache|whiskers|braids?|ponytail|veil|cane|crutch(?:es)?|eye\s+patch|freckles|turban|crown|helmet|hook|pigtails|curls|glasses|monocle|pipe|wig|dreadlocks")
_USTUNDE_O = re.compile(r"\bit\s+(?:\w+ly\s+)?(?:sits|sleeps|rests|lies|stands|perches|curls\s+up|stretches|crawls|climbs|hops|walks|nestles|dozes|snuggles)\s+(?:up\s+)?(?:on|in|onto|into|against|across|over)\s+(?:his|her)\s+(?:[\w-]+\s+)?"
                        r"(?:palms?|hands?|laps?|shoulders?|necks?|arms?|chests?|heads?|knees?)\b", re.I)
# "The guard takes him by the collar. ||| She raises one finger. He lets go" (kraliçe ve çırak, 1 Ocak): yakası bırakılan çırak karede yoktu
_KOYVERIR = re.compile(r"\b(?:lets\s+(?:him\s+|her\s+)?go|releases\s+(?:him|her))(?=\s*(?:[.,;!]|$)|\s+(?:and|at\s+once|of\s+(?:him|her))\b)", re.I)
_TUTAR = re.compile(r"\b(?:takes|grabs|holds|seizes|catches|drags|pulls|lifts|has)\s+(?:him|her|the\s+[\w-]+(?:\s+[\w-]+)?)\s+by\b|\b(?:grabs|seizes|catches|holds)\s+(?:his|her)\s+(?:arm|wrist|collar|sleeve|hand|ear|neck)\b", re.I)
_ARALARINDA = re.compile(r"(?:he|she)\s+(?:\w+ly\s+)?(?:sits|stands|walks|kneels|lies|sleeps|dances|rides|runs|steps|squeezes|rests|jumps)\b[^.,;]*\bbetween\s+(?:them|the\s+two(?:\s+of\s+them)?)(?=\s*(?:[.,;!]|$)|"
                         r"\s+(?:and|on|in|at|with)\b)", re.I)


_VE_ONLAR = re.compile(r"\b(?:and|as|while|until)\s+they\s+(?:\w+ly\s+)?(?:stare|look|gaze|watch|duck|cheer|laugh|clap|jump|run|hug|smile|scream|shout|hide|follow|hold|stand|sit|wave|freeze|gasp|cry|dance|walk|climb|share|eat)\b", re.I)
_COGUL_OZNE = re.compile(r"\b(?:the|two|three|some|many|his|her)\s+(?:[\w-]+\s+){0,2}?(?!(?:his|is|as|was|has|this|its)\b)[a-z]+s\s+(?!(?:the|an?|his|her|its|their|in|on|at|to|from|into|onto|over|under|through|across|up|down|"
                         r"off|out|away|by|with|for|of|past|around|above|behind|toward|towards|and|as|while|until|it|him|them|one|another|each|every|two|three|four|five|\w+ly|"
                         r"\w*s)\b)[a-z]+", re.I)          # "The birds circle the trees and they land": "they" kuşlardır
_OBURU = re.compile(r"^(?:he|she)\b(?![^.]*\b(?:one|two|both|pair)\b[^.]*\bthe\s+other\b)[^.]*\b(?:while|and|as)\s+(the\s+other\s+(?:one|man|woman|boy|girl|person|soldier))\s+(?:\w+ly\s+)?"
                    r"(?:cuts|holds|pulls|pushes|watches|helps|lifts|waits|drinks|laughs|nods|ties|digs|carries|keeps|looks|runs|sleeps|reads|sings|smiles|steers|rows|loads|hands|throws|catches)\b", re.I)


# "It charges at the two men", "The two fighters walk out side by side" (korucu, kaçak avcı ve gergedan; gladyatör, rakibi ve imparator, 1 Ocak): kahramanın yanındaki öteki kişi karede yoktu
_IKI_KISI = re.compile(r"\b(?:the\s+two|both)\s+(?:(?:old|young|little|small|tired|wet|exhausted|frightened)\s+)?(men|women|boys|girls|friends|brothers|sisters|fighters|rivals|enemies|opponents|children|kids|people|figures|lovers|"
                       r"soldiers|warriors|dancers|climbers|players|boxers|wrestlers|knights|swordsmen|sailors|hunters|runners|racers|strangers|neighbors|companions|travelers)\b(?!['’])", re.I)
_CANLI_YAPAR = re.compile(r"(?:(?:Now|Then|Suddenly|Finally|Slowly|(?:In|At|On|By|Inside|Outside|Under|Behind)\s+the\s+[a-z]+|"
                          r"(?:Behind|Beside|Next\s+to|Below|Above|Under|Before|In\s+front\s+of)\s+(?:him|her|them))\s+it|(?:[^,.]{0,30},\s+)?[Ii]t)\s+(?:\w+ly\s+)?(?:charges|breathes|(?:puts|sets|lays|drops|hands|"
                          r"gives|lifts|carries)\s+it\b|takes\s+it\b|(?:pulls|"
                          r"drags)\s+the\s+(?:\w+\s+)?(?:rickshaw|cart|sled|sledge|sleigh|"
                          r"wagon|carriage|plow|plough|boat)|(?:pulls|tugs|chews|gnaws|picks|bites)\s+the\s+(?:\w+\s+)?(?:cords?|strings?|ribbons?|ropes?|laces?|cork|plug|pin|threads?|straps?|leash|knots?|buttons?|lock|latch)\s+(?:loose|free|open|off|out|apart|through)\b"
                          r"|throws|claps|grabs|steals|bats|swats|paws|pats|hugs|swoops|preens|growls|roars|barks|snarls|bites|sniffs|licks|gallops|flaps|purrs|howls|hisses|pounces|"
                          r"trots|chirps|squawks|bleats|neighs|whinnies|trumpets|wags|"
                          r"yawns|nuzzles|limps|snorts|stares|blinks|swallows|chews|lunges|kicks|slaps|sleeps|snores|dozes|hops|listens|sneezes|coughs|hiccups|giggles|gurgles|coos|holds\s+on|cries|whimpers|whines|"
                          r"yelps|meows|squeals|squeaks|screams|wails|brays|drinks|eats|smiles|nods|waves|winks|laughs|grins|bows|points|(?:has\s+)?turn(?:s|ed)\s+its\s+head|"
                          r"(?:opens|closes|holds|brings|makes|pours|carries|shows|gives|hands|sings|dances)\b[^.;]*\b(?:for|to)\s+(?:him|her|them)\b|crawls\s+(?:under|into|onto|up|behind|over)\s+(?:his|her)\s+\w+|"
                          r"(?:drops|falls|dives|circles|comes)\b[^.;]*\b(?:lands|settles|perches)\s+on\s+(?:his|her)\s+(?:\w+\s+)?(?:fist|glove|arm|wrist|shoulder|hand)|"
                          r"(?:puts|picks|raises|lifts|sets)\s+(?:the|an?|its|up|down)\b|shakes\s+its\s+(?:head|fur|mane|wings)|"
                          r"(?:stands|sits|lies|looks|walks|waits)\s+(?:[^.]{0,40}\s)?like\s+an?\s+(?:\w+\s+)?(?:captain|king|queen|guard|soldier|child|judge|general|friend|dancer|old\s+man)|"
                          r"(?:sits|stands|lies|comes|lands|climbs|walks|runs|jumps)\b[^.;]*\band\s+(?:\w+ly\s+)?(?:eats|drinks|licks|purrs|yawns|sleeps|watches|sniffs|nibbles|chews|sings|chirps|waits))\b")
# "He tries a third one and it throws a cone at him" (oduncu ve sincap, 1 Ocak): yan cümlenin öznesi de odur
_CANLI_YAPAR_DA = re.compile(r"(?:,\s+|\b(?:and|as|while|until|but)\s+)it\s+(?:\w+ly\s+)?(?:throws|claps|grabs|steals|bats|pats|hugs|barks|bites|sniffs|licks|flaps|trots|chirps|bleats|neighs|yawns|nuzzles|snorts|"
                             r"stares|chews|sleeps|snores|hops|"
                             r"listens|sneezes|cries|whimpers|meows|eats|smiles|nods|winks|laughs|grins|looks\s+(?:at|up\s+at)\s+(?:him|her|them)|watches|takes\s+(?:a|one)\s+(?:bite|sip))\b")
_UCAN = re.compile(r"\b(?:planes?|\w*planes|drones?|helicopters?|kites?|balloons?|rockets?|gliders?|butterfly|bees?|sharks?)\b", re.I)
_KACAN_ESYA = re.compile(r"(?:The|His|Her)\s+(?:[\w-]+\s+){0,2}?[\w-]+\s+(?:rolls|slides|tumbles|bounces|blows|drifts|floats|slips|flies|sails|falls|spins|skids)\b[^.]*\b(?:and|but|while|until)\s+"
                         r"(?:he|she|they|the\s+[\w-]+)\s+(?:\w+ly\s+)?(?:[a-z]+s?)\s+(?:after|behind|toward|towards|for|at|beside)\s+it\b", re.I)
_ORADA_O = re.compile(r"It\s+is\s+(?:already|still|always)\s+(?:there|here|waiting|sitting|standing|lying|awake|asleep)\b")
# "Fog hides the cliffs. It flies ahead and comes back" (kuzgun, 1 Ocak): araya "it" denebilecek başka bir şey girmediyse iki sahne önceki kuzgundur
_BELKI_CANLI = re.compile(r"It\s+(?:\w+ly\s+)?(?:flies|lands|circles|soars|runs|jumps|leaps|walks|swims|climbs|follows|comes|stands|sits|lies|sleeps|looks|turns|waits|stops|disappears|hops|crawls|digs|watches|listens)\b")
_CANSIZ_COGUL = re.compile(r"\b(?:the|some|many|two|three|his|her|its)\s+(?:[\w-]+\s+){0,2}?(?:cliffs|waves|trees|rocks|clouds|stars|walls|windows|streets|roofs|rooftops|lights|lamps|mountains|hills|stones|houses|doors|shadows|flames|"
                           r"leaves|branches|curtains|stairs|(?<!and )steps|dunes|ruins|fields|sails|ropes|chains|candles|bells)\b", re.I)
_SATRANC_HAMLESI = re.compile(r"\b(?:moves|pushes|takes|slides|lifts|touches|loses)\s+(?:his|her|the|an?)\s+(?:last\s+|first\s+|chess\s+)?(?:queen|king|knight|bishop|rook|pawn|piece)\b|\b(?:tips|knocks|"
                              r"lays)\s+(?:over\s+|down\s+)?(?:his|her)\s+(?:chess\s+)?king\b|"
                    r"\b(?:presses|hits|stops)\s+the\s+(?:chess\s+)?clock\b", re.I)
_RAKIBI = re.compile(r"\b(?:opponent|rival|challenger|champion|grandmaster|player|master)\b", re.I)
_KUREK_CEKER = re.compile(r"(?:[^,.]{0,30},\s+)?they\s+(?:\w+ly\s+|both\s+)?(?:row|paddle|sail|steer|drift|float|swim)\b", re.I)
_KIYIDA_BEKLER = re.compile(r"\b(?:the|some|many|all\s+the)\s+(?:[\w-]+\s+)?(?:guests|people|villagers|crowd|children|women|men|families|family|soldiers|neighbou?rs|fishermen|passengers)\s+(?:stands?|waits?|watch(?:es)?|"
                            r"waves?|cheers?|gathers?|sings?|claps?)\s+(?:[^.,;]*?\s)?(?:on|from|along|at)\s+the\s+(?:[\w-]+\s+)?(?:bank|shore|pier|dock|quay|beach|bridge|harbou?r|jetty|riverbank)\b", re.I)
_SESLENIR = re.compile(r"\bcalls\s+(?:out\b|(?:his|her)\s+name\b)|\b(?:looks|searches|waits)\s+for\s+(?:him|her)\b", re.I)          # "She calls his name": seslenen karededir


def eksik_yan(metin: str) -> str:
    """İki yan karakterli filmde adı geçmeyen ama olayda bulunan yan karakter de sahneye yazılır."""
    from otonom_denetci import _baskasi, _insan
    from otonom_edilgen import kahramanin_cinsi
    from otonom_kareler import _BOGAZINA, _DISIL, _ERIL, _HAYVAN_ADI, _IKISI, _KAMERAYA, _KUS_ADI, _OTEKININ_OMZU, KAMERA, _ad, _es_adiyla, canli_hayvan, kahramani_zamirle, onunki, onunla

    def cins(t: str) -> tuple[bool, bool]:
        return bool(_DISIL.search(t)), bool(_ERIL.search(t))

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    yanlar = {}
    for c in sorted(sahneler, key=lambda c: -sum(bool(_YAN_TARIFI.match(x)) for x in c)):
        for x in c:
            if m := _YAN_TARIFI.match(x):
                yanlar.setdefault(m[1].split(",")[0].lower(), m[1])
    def hayvan(y: str) -> bool:          # canavar, robot, ejderha da "it" diye anılır
        return bool(canli_hayvan(y) or not _insan(y))

    def o_denir(y: str) -> bool:          # "He gives it back to her at the door. It holds on to his finger" (kar küreyici, anne ve bebek, 1 Ocak): bebek de "it" diye anılır
        return hayvan(y) or bool(re.search(r"\b(?:baby|newborn|infant)\b", y.split(",")[0], re.I))

    tek = len(yanlar) == 1 and hayvan(next(iter(yanlar.values())))          # tek yan karakteri hayvan olan film: yalnız "it" diye anıldığı sahneler
    tek_insan = len(yanlar) == 1 and not tek and _insan(next(iter(yanlar.values()))) == 1          # ilk cümlesine otonom_kareler._ikisi_birlikte de bakar, burada bütün cümlelere
    if len(yanlar) != 2 and not tek and not tek_insan or len(sahneler) < 2:
        return metin
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    if _insan(bas) != 1:
        return metin
    var = [[a for a in yanlar if any((m := _YAN_TARIFI.match(x)) and m[1].split(",")[0].lower() == a for x in c)] for c in sahneler]
    insan = [a for a in yanlar if _insan(yanlar[a]) == 1 and not canli_hayvan(yanlar[a])]
    evvel, sahnede, adli, anildi, zamirli, simdiye, yer = "", "", "", set(), "", [], 0
    # "An old samurai, 70 years old" (uydurma film, 1 Ocak) tarifinde cinsiyet yok: yalnız olduğu sahnelerin zamiri söyler. Yoksa "The old man catches him" sahnesinde yakalanan oğlan yoktu
    olaylari = [[x for x in c if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)] for c in sahneler]
    yazilan = dict(yanlar)
    if cins(bas) == (False, False):
        ilki = next((n for n, v in enumerate(var) if v), len(var)) or len(var)          # yan kişi gelmeden önceki sahneler
        zamir = {z.lower() for c, v in zip(olaylari[:ilki], var) if not v for x in c for z in re.findall(r"^(?:he|she)\b", x, re.I)}
        # "An old farmer, 75 years old ... He wipes his neck. The granddaughter carries the jug" (1 Ocak): yan kişi kadınsa "he" çiftçidir; torun kız "She looks at the empty jug" sahnesinde yoktu
        yanki = {cins(yanlar[a]) for a in insan}
        if len(zamir) != 1 and yanki in ({(True, False)}, {(False, True)}):
            zamir = {z.lower() for c in olaylari for x in c for z in re.findall(r"^(?:he|she)\b", x, re.I)} & {"he" if yanki == {(True, False)} else "she"}
        if kendi := kahramanin_cinsi(sahneler, yanlar, ortak):          # "His daughter steadies the plank. ||| She freezes" (gemi ustası, 2 Ocak): "she" kızıdır, kahraman kadın sanılıyordu
            zamir = {"he" if kendi == "E" else "she"}
        bas = re.sub(r"\.?$", f", {'his' if zamir == {'he'} else 'hers'}.", bas, count=1) if len(zamir) == 1 else bas
        # "His hammer trembles and misses" (yanında yalnız köle kız varken, Sardes'teki para ustası, 1 Ocak): "his" kahramanındır; kız "She strikes once" sahnesinde yoktu
        if cins(bas) == (False, False):
            belli = set()
            for c, v in zip(olaylari, var):
                burada = {cins(yanlar[a]) for a in v if a in insan}
                if len(burada) == 1 and sum(next(iter(burada))) == 1 and all(cins(yanlar[a]) in burada for a in insan if re.search(rf"\b{re.escape(_ad(yanlar[a]))}\b", " ".join(c), re.I)):
                    belli |= {"his" for x in c if burada == {(True, False)} and re.search(r"\b(?:he|his|him)\b", x, re.I) and not _INSAN_SOZU.search(re.sub(rf"\b{re.escape(_ad(bas))}\b", "", x))}
                    belli |= {"hers" for x in c if burada == {(False, True)} and re.search(r"\b(?:she|her|hers)\b", x, re.I) and not _INSAN_SOZU.search(re.sub(rf"\b{re.escape(_ad(bas))}\b", "", x))}
            if re.search(r"\b(?:beard|mo?ustache|goatee|stubble)\b", bas, re.I):
                belli = {"his"}
            bas = re.sub(r"\.?$", f", {belli.pop()}.", bas, count=1) if len(belli) == 1 else bas
    for a in insan:          # "The apprentice holds her breath" (usta adam): çırak kadındır
        if cins(yanlar[a]) == (False, False) and sum(cins(bas)) == 1:
            obur = "his" if cins(bas)[0] else "her"
            if any(re.match(rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[a]))}\s+(?:\w+ly\s+)?(?:holds|wipes|shakes|lowers|raises|nods|bows|tilts|scratches|closes|opens|rolls\s+up|rolls|bites|crosses|rubs|clenches)\s+{obur}\s+"
                            rf"(?:own\s+)?(?:breath|eyes?|brow|forehead|hands?|head|lips?|sleeves|arms|nose|chin|tears|fists?)\b", x, re.I) for c, v in zip(olaylari, var) if v == [a] for x in c):
                yanlar[a] = re.sub(r"\.?$", f", {obur}{'s' * (obur == 'her')}.", yanlar[a], count=1)
    kendi = "she" if cins(bas) == (True, False) else "he"

    def sonradan(b: str, i: int) -> bool:
        """"He jumps. For a moment he hangs in the air. The pianist forgets to play" (1 Ocak): adı daha sonra geçen ve bir önceki sahnede de olmayan kişi bu cümlenin zamiri değildir."""
        adi = re.compile(rf"\b{re.escape(_ad(yanlar[b]))}\b", re.I)
        return bool(i and b not in var[i - 1] and not any(adi.search(x) for x in simdiye) and any(adi.search(x) for x in sahneler[i][yer + 1:]))

    def iki_kisi(olay: str, i: int) -> list[str]:          # "the two men": kahraman da erkekse yanındaki tek erkek, değilse iki yan kişi
        m = _IKI_KISI.search(olay)
        if not m or re.search(rf"(?<!\bthe )\btwo\s+(?:[\w-]+\s+)?{m[1]}\b", metin, re.I):
            return []
        cinsi = {"women": (True, False), "girls": (True, False), "sisters": (True, False), "men": (False, True), "boys": (False, True), "brothers": (False, True)}.get(m[1].lower())
        ayri = {a for a in var[i] if any(re.search(rf"\b{re.escape(_ad(yanlar[a]))}\b", x, re.I) for x in olaylari[i] if x != sahneler[i][yer])}
        uygun = [a for a in insan if cinsi in (None, cins(yanlar[a]))]
        gerek = 1 if cinsi in (None, cins(bas)) else 2
        secilen = sorted(uygun, key=lambda a: (a in ayri, -max((n for n in range(i) if a in var[n]), default=-1)))[:gerek] if len(uygun) >= gerek else []
        return [a for a in secilen if a not in var[i]]

    def yeni_hayvan(a: str) -> bool:          # "The grandson feeds a goat. It eats greedily" (kartallı aile, 2 Ocak): "it" kartal değil, az önce gelen keçidir
        gelenler = " ".join(x[0] for x in re.finditer(r"\b(?:an?|another)\s+(?:[\w-]+\s+){0,2}[\w-]+", sahnede.lower()))
        return bool(({*re.findall(r"[a-z]+", gelenler)} & _HAYVAN_ADI) - {*re.findall(r"[a-z]+", yanlar[a].lower())})

    def canli_o(a: str, olay: str) -> bool:          # "It charges at the two men": saldıran, iki sahne önce görülen gergedandır
        gelecek = i + 1 < len(var) and a in var[i + 1] and hayvan(yanlar[a])          # "They find it between the stones. It cries like a child. ||| The seal slides toward him"
        # "He grabs her arm. It will not move": yürümeyen, iki sahne önceki gezgin robottur
        durur = re.match(r"It\s+(?:will\s+not|won['’]t|does\s+not|refuses\s+to)\s+(?:move|budge|get\s+up|stand|wake)\b", olay) and hayvan(yanlar[a]) and not [x for x in _adaylar(sahnede) if not re.fullmatch(r"storm|\w*light", x)]
        araya = sahnede or re.split(r"(?<=[.!?])\s+", evvel.strip())[-1]
        belki = a in anildi and "Key object:" not in metin and _BELKI_CANLI.match(olay) and not [x for x in _adaylar(araya) if not re.fullmatch(r"\w*[^su]s|storm|fog|mist|\w*light|braid|sun|moon|sky|dawn", x)]
        ustunde = "Key object:" not in metin and _USTUNDE_O.search(olay)
        orada = i and a in var[i - 1] and _ORADA_O.match(olay) or "Key object:" not in metin and _ad(yanlar[a]) in _KUS_ADI and re.match(
            r"It\s+(?:\w+ly\s+)?(?:circles|soars|glides)\b", olay) and not _UCAN.search(f"{metin.split('|||')[0]} {sahnede}")          # "They reach the top at sunset. It circles below them" (dağcılar ve kartal, 1 Ocak)
        # "The cat sits on the lowest step. It closes its eyes. ||| He climbs over it with the bucket in his hand" (tabelacı, 1 Ocak): üstünden geçilen kedidir
        asar = not sahnede and i and a in var[i - 1] and re.match(r"(?:he|she|they)\s+(?:\w+ly\s+)?(?:climbs?|steps?|jumps?|walks?|tiptoes?|sneaks?)\s+(?:\w+ly\s+)?(?:over|around|past)\s+it\b", olay, re.I) and re.match(
            rf"(?:it|the\s+(?:[\w-]+\s+)?{re.escape(_ad(yanlar[a]))})\b[^.]*\bits\b", re.split(r"(?<=[.!?])\s+", evvel.strip())[-1], re.I)
        yapar = asar or durur or belki or ustunde or orada or _CANLI_YAPAR.match(olay) or _CANLI_YAPAR_DA.search(olay)
        return bool((a in anildi or gelecek) and o_denir(yanlar[a]) and yapar and not (_HAYVAN_ADI - {*re.findall(r"[a-z]+", yanlar[a].lower())}) & {*re.findall(r"[a-z]+", f"{sahnede} {olay}".lower())})

    def omuza(a: str, olay: str, i: int) -> re.Match | None:
        """"Then she claps, and he lifts her onto his shoulders" (kemancı, asker ve kız, 1 Ocak): omza alınan, bir önceki sahnedeki çocuktur; kemancının kendisi askerin omzunda çiziliyordu."""
        m = re.search(r"\b(?:lifts|carries|hoists|swings|puts|sets|takes)\s+(him|her)\s+(?:up\s+)?(?:onto|on|up\s+on|into|in)\s+(?:his|her|the\s+[\w-]+['’]s)\s+(?:shoulders|arms|lap|back)\b|\bpicks\s+(him|her)\s+up\b", olay, re.I)
        cinsi = ((m[1] or m[2]).lower() == "her", (m[1] or m[2]).lower() == "him") if m else None
        return m if m and a in (var[i - 1] if i else ()) and cins(yanlar[a]) == cinsi == cins(bas) and _COCUKTUR.search(yanlar[a]) and not _COCUKTUR.search(bas.split(",")[0]) and not any(
            _COCUKTUR.search(yanlar[b]) and cins(yanlar[b]) == cinsi for b in var[i]) else None

    def otekini(a: str, olay: str, i: int) -> bool:          # "The chief kneels and lets him touch his sword" (kadın kahramanlı uydurma film, 1 Ocak): "him" şefin kendisi de kahraman da değildir, oğlandır
        if len(var[i]) != 1 or var[i][0] not in insan or cins(yanlar[a]) != cins(yanlar[var[i][0]]) or cins(yanlar[a]) == cins(bas) or sum(cins(yanlar[a])) != 1:
            return False
        o = re.match(rf"(?:[^,.]{{0,30}},\s+)?the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\s+", olay, re.I)
        m = o and re.match(r"[^.,;]*?\bhim(?!self\b)\b" if cins(yanlar[a])[1] else r"[^.,;]*?\bher(?=\s*(?:[.,;!]|$)|\s+(?:an?|the|to|in|on|onto|with|from|up|down|by|into|and|as|while|touch|hold|ride|try|sit|go|"
                           r"win|taste|play)\b)", olay[o.end():], re.I) if o else None
        return bool(m and not _INSAN_SOZU.search(m[0]) and not _HATIRLAR.search(m[0]))

    def kollarindan(a: str, olay: str, i: int) -> bool:          # "The nurse takes the rabbit out of his arms", "The guard takes his hand" (cerrah kadın, hemşire ve oğlan, 1 Ocak): kollar hemşirenin değil
        if len(var[i]) != 1 or var[i][0] not in insan or a not in insan or i and a not in var[i - 1] or cins(yanlar[a]) == cins(bas) or sum(cins(yanlar[a])) != 1:
            return False
        onun = "her" if cins(yanlar[a])[0] else "his"
        return bool(re.match(rf"(?:[^,.]{{0,30}},\s+)?the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\s+(?:\w+ly\s+)?(?:(?:takes|pulls|lifts|slips|slides|draws|snatches|"
                             rf"grabs)\s+[^.,;]{{1,40}}?\s+(?:out\s+of|from)\s+{onun}\s+"
                             rf"(?:[\w-]+\s+)?(?:arms?|hands?|lap|fingers|grip|fist|mouth)|(?:takes|holds|squeezes|shakes|grabs|kisses)\s+{onun}\s+(?:[\w-]+\s+)?(?:hands?|wrist|arm)|feels\s+{onun}\s+(?:pulse|forehead)|"
                             rf"(?:puts|lays|rests|places)\s+(?:a|his|her|one)\s+hand\s+on\s+{onun}\s+(?:shoulder|head|back|arm|forehead|cheek))\b", olay, re.I) and not _HATIRLAR.search(olay))

    def onun_giysisi(a: str, olay: str, i: int) -> bool:          # "The son pulls off his helmet and puts it on" (kraliçe, oğlu ve general, 1 Ocak): miğfer yalnız generalin tarifinde var, general karede yoktu
        m = re.match(r"(?:he|she|the\s+[\w-]+(?:\s+[\w-]+)?)\s+(?:\w+ly\s+)?(?:pulls\s+off|takes|takes\s+off|steals|grabs|snatches|tries\s+on|puts\s+on|knocks\s+off|touches|polishes|straightens|admires)\s+"
                     r"(his|her)\s+(?:[\w-]+\s+){0,2}?([\w-]+)\b", olay, re.I)
        if not m or _HATIRLAR.search(olay) or cins(yanlar[a])[0 if m[1].lower() == "her" else 1] is False:
            return False
        var_mi = lambda t: re.search(rf"\bwearing\b[^.]*\b{re.escape(m[2])}\b", t, re.I)          # noqa: E731
        return bool(var_mi(yanlar[a]) and not var_mi(bas) and not any(var_mi(yanlar[b]) for b in var[i]))

    def esiyle(a: str, olay: str) -> bool:          # "He tucks the bird under his chin" (kuş martı yavrusudur): başka sözle anılan da sahnededir
        once = " ".join([bas, *(f"Second character: {yanlar[b]}" for b in yanlar if b != a)])
        return not _es_adiyla(f"{once} {olay}", yanlar[a]).endswith(olay)

    def ozne_oteki(a: str, olay: str, i: int) -> bool:          # "A soldier stands in the door. She drops the dress and runs to him" (terzi, gelin ve asker): "she" ne terzidir ne asker, gelindir
        m = re.match(r"(?:[^,.]{0,30},\s+)?(she|he)\s+(?!is\s+gone|has\s+left|was\b|had\b)", olay, re.I)
        uygun = (m[1].lower() == "she", m[1].lower() == "he") if m else None
        return bool(m and a in insan and cins(yanlar[a]) == uygun != cins(bas) and sum(cins(bas)) == 1 and not _HATIRLAR.search(re.sub(r"\bwrites\b(?!\s+(?:to|that|from|back)\b)", "", _SESLENIR.sub("", olay))) and not any(
            cins(yanlar[b]) == uygun and not sonradan(b, i) and not re.search(rf"\b(?:the\s+(?:[\w-]+\s+){{0,2}}?|his\s+|her\s+){re.escape(_ad(yanlar[b]))}['’]s\b", olay, re.I) for b in var[i] if b in insan))

    def yabanci_disi(olay: str, adsiz: str) -> list[str]:          # "The groom waits on the other bank. She jumps before the boat touches the shore" (1 Ocak): "she" damat olamaz, gelindir
        adsiz = re.sub(r"\b(?:he|him|his|himself|she|hers?|herself)\b", "", adsiz, flags=re.I)
        # "Visitors walk around it in the gallery. He stands in the last row": tekil zamir kalabalığı göstermez
        tekiller = re.sub(r"\b(?:visitors|people|guests|passengers|soldiers|villagers|workers|spectators|customers|neighbou?rs|students|tourists|crowd|audience|dancers|musicians|reporters|strangers)\b", "birds", adsiz, flags=re.I)
        kalabalik = tekiller != adsiz and not _baskasi(bas, tekiller, " ".join(yanlar.values()))
        for zamir, kalip in _ZAMIRLE_ANAR.items():
            kiz = zamir == "she"
            uyan = [a for a in insan if cins(yanlar[a]) == (kiz, not kiz)]
            if cins(bas) == (not kiz, kiz) and len(uyan) == 1 and uyan[0] in eksik and (kalabalik or cins(adsiz) == (not kiz, kiz)) and (kalip.search(olay) or re.search(rf"\bthan\s+{'her' if kiz else 'him'}\b", olay, re.I)):
                return uyan
        return []

    def ozelligi(a: str, olay: str) -> bool:          # "He takes off his cap. Snow falls on his bandage" (1 Ocak): sargılı baş askerin tarifinde, piyano çalan çocuğun değil
        m = re.search(rf"\b(his|her)\s+(?:[\w-]+\s+)?({_OZELLIK})\b", olay, re.I)
        kok = re.sub(r"(?:es?|s)$", "", m[2].lower()) if m else ""
        uyar = m and a in insan and cins(yanlar[a]) in ((False, False), (m[1].lower() == "her", m[1].lower() == "his"))
        return bool(uyar and re.search(rf"\b{kok}", yanlar[a], re.I) and not re.search(rf"\b{kok}", bas, re.I) and not _HATIRLAR.search(olay)
                    and not any(re.search(rf"\b{kok}", yanlar[b], re.I) for b in var[i]))

    def kahramana_yapar(a: str, olay: str, i: int) -> bool:          # "He lifts the barber off the ground", "He stands with his open hand. The guard takes off his cap" (berber ve dev, gardiyan ve mahkûm, 1 Ocak)
        olay = re.sub(r"^(?:Now|Then|Later|Finally|At\s+last)\s+(?=(?:he|she)\b)", "", olay, flags=re.I)
        if a not in insan or not i or a not in var[i - 1] and not (len(insan) == 1 and a in anildi) or cins(yanlar[a]) != cins(bas) or sum(
                cins(bas)) != 1 or any(b in insan and cins(yanlar[b]) == cins(bas) for b in var[i]) or not (adi := re.escape(_ad(bas))):
            return False
        if re.match(rf"{kendi}\b[^.;]*\bthe\s+(?:[\w-]+\s+)?{adi}\b(?!['’])", olay, re.I):
            return True
        # "The snow breaks away under him. The rope snaps tight. The guide throws himself on the other side" (dağ rehberi ve müşterisi, 1 Ocak): kayan rehber değildir
        if i and a in var[i - 1] and re.search(rf"\b(?:under|beneath|away\s+from|out\s+from\s+under)\s+{'her' if kendi == 'she' else 'him'}\b(?!self)", olay, re.I) and not re.search(rf"\bthe\s+(?:[\w-]+\s+)?{adi}\b", sahnede, re.I) and any(
                re.match(rf"the\s+(?:[\w-]+\s+)?{adi}\s+(?:\w+ly\s+)?(?:throws|grabs|reaches|jumps|dives|leaps|pulls|holds|shouts|runs|lies|digs|kneels|catches|leans|drops|screams)\b", x, re.I) for x in sahneler[i][yer + 1:]):
            return True
        # "He throws the whip on the ground. The boy looks through a gap in the curtain" (aslan terbiyecisinin oğlu, 1 Ocak): oğlan kahramanın kendisidir
        cocugu = "girl" if kendi == "she" else "boy"
        if not _COCUKTUR.search(" ".join(yanlar.values())) and re.search(r"\b(?:boy|girl|son|daughter|child|grandson|granddaughter)\b", bas.split(",")[0], re.I) and re.search(
                r"\b(?:[3-9]|1[0-5]|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen)[- ]years?[- ]old\b", bas, re.I):
            adi = rf"(?:{adi}|{cocugu})"
        adiyla = [j for j, x in enumerate(olaylari) if any(re.match(rf"the\s+(?:[\w-]+\s+)?{adi}\b(?!['’]|\s+(?:wears|is|has(?!\s+(?:taken|put|closed|opened|fallen|turned|stopped|left|come|gone|been|lost|seen|"
                                                            rf"heard)\b))\b)", y, re.I) for y in x)]
        return bool(re.match(rf"{kendi}\b", olay, re.I) and re.match(rf"(?:(?:Now|Then|Later|Finally|At\s+last)\s+)?{kendi}\b", sahneler[i][yer], re.I) and any(re.match(rf"the\s+(?:[\w-]+\s+)?{adi}\b(?!['’]|"
                                                            rf"\s+(?:wears|is|has(?!\s+(?:taken|put|closed|opened|"
                                                            rf"fallen|turned|stopped|left|come|gone|been|lost|seen|heard)\b))\b)", re.sub(rf"^[^.]*,\s+(?:and|while|as|but)\s+(?=the\s+(?:[\w-]+\s+)?{adi}\b)", "", x, flags=re.I), re.I)
                        for x in sahneler[i][yer + 1:])
                    and all(j == i or a in var[j] for j in adiyla))

    def musteri(a: str, olay: str, i: int) -> bool:          # "Foam covers everything but his eyes. The blade moves down his cheek" (1 Ocak): tıraş olan dev karede yoktu, berber kendini tıraş ediyordu
        return bool(i and not var[i] and a in insan and a in var[i - 1] and cins(yanlar[a]) == cins(bas) and re.search(r"\b(?:barber|hairdresser|hairstylist|dentist|tattooist|masseur|masseuse|surgeon)\b", bas.split(",")[0], re.I)
                    and not re.match(rf"{kendi}\b", olay, re.I) and re.search(r"\b(?:his|her)\s+(?:[\w-]+\s+)?(?:cheeks?|chin|beard|hair|jaw|neck|teeth|tooth|gums|forehead|eyes|head|scalp)\b", olay, re.I))

    def ona_bakan(a: str, olay: str, i: int) -> bool:          # "He looks at the guard first" (kraliçe, muhafız ve çırak, 1 Ocak): "he" adı geçen muhafız değil, öteki oğlandır
        if len(var[i]) != 1 or var[i][0] not in insan or a not in insan or not cins(yanlar[a]) == cins(yanlar[var[i][0]]) != cins(bas) or sum(cins(yanlar[a])) != 1:
            return False
        return bool(re.match(rf"{'she' if cins(yanlar[a])[0] else 'he'}\s+(?![^.]*\b(?:{'she' if cins(yanlar[a])[0] else 'he'}|who|that)\b)[^.;]*\bthe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\b(?!['’])", olay, re.I)
                    and not _HATIRLAR.search(olay))

    def annesiyle(a: str, olay: str, i: int) -> bool:          # "She plays while her mother covers her mouth" (usta, sağır kız ve annesi): "she" ne usta ne annedir
        m = re.match(r"(?:[^,.]{0,30},\s+)?(she|he)\b", olay, re.I)
        if not m or cins(yanlar[a]) != (m[1].lower() == "she", m[1].lower() == "he"):
            return False
        onun = rf"\b{'her' if m[1].lower() == 'she' else 'his'}\s+(?:\w+\s+)?"
        # "She shakes her grandmother awake" (ninenin filmi): sallayan torunudur
        return bool(cins(yanlar[a]) != cins(bas) and len(var[i]) == 1 and var[i][0] in insan and re.search(rf"{onun}{re.escape(_ad(yanlar[var[i][0]]))}\b", olay, re.I)
                    or cins(yanlar[a]) == cins(bas) and re.search(rf"{onun}{re.escape(_ad(bas))}\b(?!['’])", olay, re.I))

    def adiyla(x: str, i: int) -> str:          # "The boy lays a fish on the snow. It takes it" (torun "the boy" diye anılınca yabancı sanılıyor, tilki karede yoktu; 1 Ocak)
        for b in var[i]:
            once = " ".join([bas, *(f"Second character: {yanlar[a]}" for a in yanlar if a != b)])
            x = _es_adiyla(f"{once} {x}", yanlar[b])[len(once) + 1:]
            if (m := re.search(r"\b(boy|girl)\b", yanlar[b], re.I)) and len(re.findall(rf"\b{m[1]}\b", " ".join([bas, *yanlar.values()]), re.I)) == len(re.findall(rf"\b{m[1]}\b", yanlar[b], re.I)):
                x = re.sub(rf"\bthe\s+{m[1]}\b", f"the {_ad(yanlar[b])}", x, flags=re.I)          # "puts it into the boy's pocket" (yankesici çocuk, 1 Ocak)
        return x

    def dusen_ucuncu(a: str, olay: str, i: int) -> bool:          # "He falls into the pond. The boy and the old man hold on to each other" (çocuk firavun, 1 Ocak): düşen ne oğlan ne bahçıvandır
        if not i or a not in insan or a not in var[i - 1] or cins(yanlar[a]) != cins(bas) or len(var[i]) != 1 or var[i][0] not in insan or not re.match(rf"{kendi}\b", sahneler[i][yer], re.I):
            return False
        biz, o = rf"the\s+(?:[\w-]+\s+)?(?:{re.escape(_ad(bas))}|{'girl' if kendi == 'she' else 'boy'})", rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}"
        return any(re.match(rf"(?:{biz}\s+and\s+{o}|{o}\s+and\s+{biz})\b(?!['’])", adiyla(x, i), re.I) for x in sahneler[i][yer + 1:yer + 2])

    def oteki_ucuncu(a: str, olay: str, i: int) -> bool:          # "They close it together. He sits by the fire. The boy counts his toes" (Viking nine, torunu ve yabancı, 1 Ocak): oturan oğlan değil yabancıdır
        obur = [b for b in var[i] if b != a]
        if not i or a not in insan or a not in var[i - 1] or len(obur) != 1 or obur[0] not in insan or cins(yanlar[a]) != cins(yanlar[obur[0]]) or cins(yanlar[a]) == cins(bas) or sum(cins(yanlar[a])) != 1:
            return False
        o = rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[obur[0]]))}\b(?!['’])"
        zamir = "she" if cins(yanlar[a])[0] else "he"
        return bool(re.match(rf"{zamir}\b(?![^.]*\bthe\s+(?:boy|girl|man|woman)\b)", sahneler[i][yer], re.I) and not re.search(o, adiyla(" ".join(simdiye[:-1]), i), re.I) and any(
            re.match(rf"{o}\s+(?:\w+ly\s+)?[a-z]+s\s+(?:[^.]*\s)?{'her' if zamir == 'she' else 'his'}\b", adiyla(x, i), re.I) for x in sahneler[i][yer + 1:yer + 2]))

    def tasiyan_ucuncu(a: str, olay: str, i: int) -> bool:          # "He sets her father down on the front bench. She runs to them" (gelin, damat ve baba, 1 Ocak): babayı indiren damattır
        if not i or a not in insan or a not in var[i - 1] or len(var[i]) != 1 or var[i][0] not in insan or cins(yanlar[a]) != cins(yanlar[var[i][0]]) or cins(yanlar[a]) == cins(bas) or sum(cins(yanlar[a])) != 1:
            return False
        return bool(re.match(rf"{'she' if cins(yanlar[a])[0] else 'he'}\s+(?:\w+ly\s+)?[a-z]+s\s+(?:(?:down|up|toward|to|beside|behind|for|with)\s+)?(?:the|her|"
                             rf"his)\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\b", sahneler[i][yer], re.I))

    def olay_yerleri(c: list[str]) -> list[int]:
        hepsi = [k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
        return [k for k in hepsi if not KAMERA.search(_KAMERAYA.sub(" ", c[k]))] or hepsi[:1]

    # Botun sahnesi beş altı cümledir; "The storm is over. She opens her hands and it flies up" sahnesinde de anılanlar karededir, yalnız ilk cümleye bakılınca kız ve kuş yoktu (1 Ocak)
    for i, n in [(i, n) for i, c in enumerate(sahneler) for n in range(len(olay_yerleri(c)))]:
        c = sahneler[i]
        ilk, yer = olay_yerleri(c)[0], olay_yerleri(c)[n]
        simdiye = c[ilk:yer + 1]
        olay, eksik = kahramani_zamirle(bas, c[yer], *yanlar.values()), [a for a in yanlar if a not in var[i]]
        evvel, sahnede, adli = (evvel, sahnede, adli) if n else (sahnede, "", "")
        onceki = f"{evvel} {sahnede}".strip()
        okunan = kahramani_zamirle(bas, onceki, *yanlar.values())
        adsiz = re.sub(rf"\b(?:the|an?|his|her)\s+(?:[\w-]+\s+){{0,2}}?(?:{'|'.join(re.escape(_ad(y)) for y in yanlar.values())}{'|animal|creature|beast' * any(hayvan(y) for y in yanlar.values())})\b",
                       "it", re.sub(_GOVDESI, "", adli), flags=re.I) if n else ""
        # "A hand grips the edge of the lifeboat. The goat licks the salt from his face" (fırtınada balıkçı, 1 Ocak): el, adı geçmeyen tek erkeğindir
        if (elin := [a for a in eksik if a in insan and a in anildi and sum(cins(yanlar[a])) == 1 and cins(yanlar[a]) != cins(bas)]) and len(elin) == 1 and re.search(
                r"\b(?:his|him|he)\b" if cins(yanlar[elin[0]])[1] else r"\b(?:her|she)\b", " ".join(c[ilk:]), re.I):
            adsiz = re.sub(r"\ba\s+(?:(?:small|wet|trembling|big|pale|thin|strong|shaking)\s+)?hand\b", "it", adsiz, flags=re.I)
        # "The first drop hits her glasses. They stand there" (yağmurcu, 1 Ocak): duran gözlük değildir; "with the crook": çobanın değneği
        adsiz = re.sub(r"\b(?:his|her|the)\s+(?:\w+\s+)?(?:glasses|boots|shoes|gloves|trousers|sandals|crook)\b", "it", adsiz, flags=re.I)
        # "He turns in front of the mirror. She reaches up and pinches his cheek" (damat ve ninesi, 1 Ocak): "she" aynadaki değildir
        adsiz = re.sub(r"\b(?:mirror|reflection)\b", "window", adsiz, flags=re.I)
        if _KUREK_CEKER.match(olay):          # "The wedding guests stand on the other bank. They row the last meters with one oar" (gelin ve kayıkçı, 1 Ocak): kürek çeken konuklar değildir
            adsiz = _KIYIDA_BEKLER.sub("it waits", adsiz)
        adsiz = _CANSIZ_COGUL.sub("it", adsiz)          # "Fog hides the cliffs. They row": kürek çeken kayalar değildir
        kalabalik, yabanci = bool(re.search(r"\b(?:crowd|audience|team|family|couple|people|men|women|children|police|army|"
                                            r"orchestra)\b", adsiz, re.I) or _COGUL_OZNE.search(adsiz) or _COGUL_ESYA.search(_TEK_OZNE.sub("It", adsiz))), bool(n and _baskasi(bas, adsiz, " ".join(yanlar.values())))
        cogul = olay if not n or not var[i] and not kalabalik else ""          # sahnede biri ya da bir sürü anıldıysa "they" odur
        gelen, adla = [], ""
        if eksik and (gelen := iki_kisi(olay, i) or [a for a in eksik if tasiyan_ucuncu(a, olay, i)]):
            pass
        # "He opens his eyes and laughs. She hugs them both" (kızaktaki oğlan ve köpek, 1 Ocak): oğlan sahnede, ikincisi köpekti ve karede yoktu
        elif len(eksik) == len(var[i]) == 1 and re.match(rf"(?:{kendi}|the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))})\b[^.,;]*\b(?:them\s+both|both\s+of\s+them|"
                                                         rf"the\s+two\s+of\s+them)\b", olay, re.I) and not _COGUL_ESYA.search(
                re.sub(r"\b(?:his|her|its)\s+(?:[\w-]+\s+)?(?:eyes|hands|arms|legs|feet|fingers|lips|ears|paws|teeth|knees|shoulders)\b", "it", _TEK_OZNE.sub("It", sahnede), flags=re.I)):
            gelen = eksik
        elif yabanci and eksik and (karsi := yabanci_disi(olay, adsiz)):
            gelen = karsi
        # "He moves his queen", "He tips over his king and bows to her" (satranç oynayan kız, rakibi ve dedesi, 1 Ocak): taşı süren dede değil rakiptir
        elif len(rakip := [a for a in eksik if a in insan and _RAKIBI.search(yanlar[a].split(",")[0]) and sum(cins(yanlar[a])) == 1 and cins(yanlar[a]) != cins(bas)]) == 1 and re.match(
                "she\\b" if cins(yanlar[rakip[0]])[0] else "he\\b", olay, re.I) and _SATRANC_HAMLESI.search(olay):
            gelen = rakip
        elif yabanci or not eksik:          # "A nurse comes in. She hands him the letter": "she" hemşiredir
            pass
        elif tek:
            gelen = [a for a in eksik if onunki(olay, onceki, yanlar[a]) or canli_o(a, olay)]
            adla = gelen[0] if gelen else ""
        elif tek_insan and _IKISI.match(cogul):
            gelen = eksik
        elif eksik and len(yanlar) == 2 and _ARALARINDA.match(olay) and not _COGUL_ESYA.search(re.sub(_GOVDESI, "", sahnede)):
            gelen = eksik          # "The queen sits on the kitchen floor between them" (kraliçe, muhafız ve çırak, 1 Ocak)
        elif eksik and (_UCU_DE.search(olay) or (m := _IKISINE.match(cogul)) and not _COGUL_ESYA.search(m[0]) and (len(eksik) == 1 or "both" in m[0].lower() or not _COGUL_ESYA.search(re.sub(_GOVDESI, "", onceki)))):
            gelen = eksik          # "She bows to both of them", "He waves at them" (1 Ocak): kahramanın selamladığı iki yan kişiden biri ya da ikisi karede yoktu
        elif len(eksik) == 1 and var[i] and (o := re.match(rf"(?:[^,.]{{0,30}},\s+)?(?:the|his|her)\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\s+", cogul, re.I)) and _ONLARA.match(olay[o.end():]) \
                and not _COGUL_ESYA.search(re.sub(_GOVDESI, "", re.split(r"\b(?:them|both)\b", olay)[0][o.end():])) and (not re.match(r"(?:\w+ly\s+)?(?:find|catch|see|save|free|drag|pull|push|"
                                                            r"show)", olay[o.end():]) or not _COGUL_ESYA.search(onceki, 4)):
            gelen = eksik
        # "The polar bear stands in the morning light and looks at them" (kâşif ve arkadaşı, 1 Ocak): baktığı iki kişiden arkadaş karede yoktu
        elif len(eksik) == len(var[i]) == 1 and eksik[0] in insan and eksik[0] in anildi and hayvan(yanlar[var[i][0]]) and (o := re.match(
                rf"(?:it|the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))})\b(?!['’])(?=[^.]*\b(?:at|to|toward|towards|past|around|behind|between|before|beside|for)\s+them\b)", olay, re.I)) and not _COGUL_ESYA.search(
                re.sub(_GOVDESI, "", f"{sahnede} {re.split(r'them', olay[o.end():])[0]}")):
            gelen = eksik
        # "The rocket shoots through the roof and they stare after it" (mucit, kız kardeşi ve hamsteri, 1 Ocak): cümle onlarla başlamayınca kardeş karede yoktu
        elif len(eksik) == 2 and i and _VE_ONLAR.search(cogul) and not _COGUL_OZNE.match(olay):
            once = next((v for v in var[:i][::-1] if v), [])
            gelen = [a for a in once if a in insan] or once
        # "At sunrise they wave at him from the gate": "they" kahramanın baktığı iki yan karakterdir
        elif len(eksik) == 2 and i and _IKISI.match(cogul) and re.search(rf"\bthey\b[^.,;]*\b(?:at|to|toward|towards|for|from|around|behind|after|past)\s+{'her' if kendi == 'she' else 'him'}"
                                                                        r"(?=\s*(?:[.,;!]|$)|\s+(?:from|and|as|while|with|on|in|at|through|until)\b)", olay, re.I):
            gelen = eksik
        # "They ride the last wave together, the father clapping in the shallows": baba ayrıca anılıyor, dalgada kahramanla foktur
        elif _IKISI.match(cogul) and i and len(eksik) == len(var[i]) == 1 and hayvan(yanlar[eksik[0]]) and var[i][0] in insan and eksik[0] in var[i - 1] and re.search(
                rf"(?:,\s+|\b(?:while|as)\s+)(?:the|his|her)\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\s+(?:\w+ly\s+)?[a-z]+(?:ing|s)\b", olay, re.I):
            gelen = eksik
        elif _IKISI.match(cogul) and len(eksik) == 2:
            gelen = next((v for v in var[:i][::-1] if v), [])
            # "They eat bread and honey on the porch. It licks its paws under the table": ayı ayrıca anılıyor, yiyenler arıcıyla kızıdır
            if len(gelen) == 2 and (kus := [a for a in gelen if _ad(yanlar[a]) in _KUS_ADI]) and not re.search(r"\b(?:fly|flies|land|circle|perch)\b", " ".join(c[yer:]), re.I):
                gelen = [a for a in gelen if a not in kus]          # "They jump into the shallow water": suya atlayan iki kardeştir, kuzgun değil
            # "It puts the camera down and walks away. ||| In the tent they look at the last picture" (fotoğrafçı, korucu ve fil, 1 Ocak): giden fil çadırda değildir
            giden = [a for a in gelen if len(gelen) == 2 and hayvan(yanlar[a]) and re.search(rf"\b(?:it|the\s+(?:[\w-]+\s+)?{re.escape(_ad(yanlar[a]))})\s+(?:[^.]*\s)?(?:(?:walks|runs|flies|swims|trots|gallops|"
                                                            rf"slithers|wanders|hops)\s+(?:away|off)|turns\s+(?:around|back)|disappears|"
                                                                                       r"vanishes)\b", evvel, re.I) and not re.search(rf"\b{re.escape(_ad(yanlar[a]))}\b", " ".join(c[yer:]), re.I)]
            gelen = [a for a in gelen if a not in giden] if len(giden) == 1 else gelen
            if len(gelen) == 1 and hayvan(yanlar[gelen[0]]) and any(_CANLI_YAPAR.match(x) or re.match(rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[gelen[0]]))}\b", x, re.I) for x in c[yer + 1:]):
                gelen = eksik
            elif len(gelen) == 1 and canli_hayvan(yanlar[gelen[0]]) and onunki(olay, onceki, yanlar[gelen[0]]):
                adla, gelen = gelen[0], eksik          # kovaladıkları tilkiyse "they" iki insandır
        # "They chase it over the wet cobblestones", "They walk down to the harbor side by side, the parrot on his shoulder" (1 Ocak): hayvan ayrıca anılıyorsa "they" iki insandır
        elif _IKISI.match(olay) and not kalabalik and len(eksik) == 1 and var[i] and eksik[0] in insan and canli_hayvan(
                yanlar[var[i][0]]) and (re.search(rf"\bthe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\b|\bits?\b", olay, re.I) or i and eksik[0] in var[i - 1] and any(
                    re.match(rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\b(?!['’])", x, re.I) for x in c[yer + 1:]) or i and eksik[0] in var[i - 1] and re.match(
                        r"they\s+(?:both\s+|all\s+)?(?:\w+ly\s+)?(?:watch|hide|duck|crouch|peek|stare|laugh|smile|cheer|clap|talk|sing|hug|drink|applaud|cry|whisper|argue|"
                        r"shout)\b", olay, re.I)):          # "They sit on the branch until dark. The rhino sleeps below"
            gelen = eksik
        # "The cat sleeps on the dashboard while they drive through the snow": kedi uyurken süren iki insandır, nine karede yoktu
        elif len(eksik) == 1 and eksik[0] in insan and len(var[i]) == 1 and hayvan(yanlar[var[i][0]]) and re.match(rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\b[^.]*\b(?:while|as|and|until|"
                                                            rf"then)\s+they\s+\w+", olay, re.I) \
                and not re.search(r"\b(?:the|his|her|its|two|three|some|many)\s+(?:[\w-]+\s+)?\w*[^s\W]s\b", re.sub(_GOVDESI, "", re.split(r"\bthey\b", olay)[0])):
            gelen = eksik
        else:
            def anlatan(a: str, olay: str = olay) -> str:          # "The baker gives her a bun": anan sahnedeki öteki kişiyse cümle kahramanınmış gibi okunur, zamir ikisine de uymuyorsa eksik olandır
                for b in var[i]:
                    yerine = "it" if not any(cins(yanlar[b])) else ("she" if cins(bas)[0] else "he") if b in insan and cins(yanlar[b]) == cins(bas) != cins(yanlar[a]) else ""
                    olay = re.sub(rf"\bthe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[b]))}\b(?!['’])", yerine, olay, flags=re.I) if yerine else olay
                return olay

            def parca(a: str) -> str:          # "He gives him the harmonica and the nurse wipes her eyes" (1 Ocak): zamir cümlenin ilk yarısındadır, hemşire torunu sahneden düşürüyordu
                kalan = anlatan(a)
                for b in var[i]:
                    kalan = re.split(rf",?\s+(?:and|while|as|until)\s+the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[b]))}\b", kalan, maxsplit=1, flags=re.I)[0]
                return kalan

            oburu = _OBURU.search(olay) if len(insan) == 1 and insan[0] in eksik else None          # "He holds its head while the other one cuts the wire": öteki asker karede yoktu
            if oburu:
                c[yer] = olay = f"{olay[:oburu.start(1)]}the {_ad(yanlar[insan[0]])}{olay[oburu.end(1):]}"
            # "The two men sit in the corridor. They look at each other" (taksici ve polis, 1 Ocak): bakışan ikisi sahnededir, arkadaki kadın eklenmez
            # "The donkey sits down in the middle of the road. He lands beside it. They look at each other, nose to nose" (Nasreddin Hoca, 2 Ocak): bakışan eşeğidir, berber önceki sahnede kaldı
            hayvanla = bool(n and len(var[i]) == 1 and hayvan(yanlar[var[i][0]]) and re.match(r"they\b[^.]*\b(?:each\s+other|one\s+another)\b", olay, re.I) and re.search(
                rf"\bthe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\b", " ".join(c[ilk:yer]), re.I) and any(
                re.match(rf"(?:{kendi}|the\s+(?:[\w-]+\s+)?{re.escape(_ad(bas))})\b[^.]*\b(?:it|the\s+(?:[\w-]+\s+)?{re.escape(_ad(yanlar[var[i][0]]))})\b", x, re.I) for x in c[ilk:yer]) and not re.search(r"\bthree\b", " ".join(c[yer:]), re.I))
            uyan = [a for a in eksik if a in insan and not hayvanla and not (n and var[i] and var[i][0] in insan and re.match(r"they\b", olay, re.I)) and (oburu or omuza(a, olay, i) or onun_giysisi(a, olay, i) or onunla(bas, yanlar[a], anlatan(a)) or
                                                        onunla(bas, yanlar[a], parca(a)) or otekini(a, olay, i) or kollarindan(a, olay, i) or annesiyle(a, olay, i) or ozne_oteki(a, olay, i) or
                                                        ona_bakan(a, olay, i) or ozelligi(a, olay) or kahramana_yapar(a, olay, i) or musteri(a, olay, i))]
            # "They both stare at the hole" (Hititli kâtip ve oğlu, 2 Ocak): iki kişidir; önceki sahnede yalnız babası vardı, kraliçe daha gelmedi
            if len(uyan) > 1 and i and re.search(r"\bthey\s+both\b|\bboth\s+of\s+them\b|^Both\s+(?!the\b|of\b)|\bthe\s+two\s+of\s+them\b", olay, re.I) and len(taniyan := [a for a in uyan if a in var[i - 1]]) == 1:
                uyan = taniyan
            # İki yan kişi de aynı zamire uyuyorsa önceki sahnede olan odur
            # İlk sahnede ya da ikisi de orada değilse: bakım işinde çocuk ("She ties the cloak under his chin"), değilse sonraki sahnede tek başına olan, o da yoksa ilk yazılan
            sonra = next((v for v in var[i + 1:] if {*v} & {*uyan}), [])
            # "The father jumps up. The boy sleeps across two seats. ||| His knees give way ... ||| The boy wakes" (hastane koridoru, 2 Ocak): dizleri çözülen, uyuyan çocuk değil babasıdır
            sonraki = " ".join(x for x in (sahneler[i + 1] if i + 1 < len(sahneler) else []) if x not in ortak and not _YAN_TARIFI.match(x))
            uyuyan = lambda a: not re.search(r"\b(?:he|she)\s+(?:\w+ly\s+)?(?:wakes|stirs|sleeps|dreams|mumbles|snores|opens\s+(?:his|her)\s+eyes)\b", olay, re.I) and bool(  # noqa: E731
                re.search(rf"\bthe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[a]))}\s+(?:\w+ly\s+)?(?:sleeps|dozes|snores|(?:lies|is|falls)\s+(?:\w+\s+)?(?:asleep|unconscious))\b", evvel, re.I)
                or re.search(rf"\bthe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[a]))}\s+(?:\w+ly\s+)?(?:wakes|stirs|opens\s+(?:his|her)\s+eyes)\b", sonraki, re.I))
            # "He opens the door. The stranger falls in. He holds a bundle. ||| He has carried it over the whole mountain" (1 Ocak): taşıyan, en son adı geçen yabancıdır
            son_adi = {a: max((m.start() for m in re.finditer(rf"\bthe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[a]))}\b(?!['’])", evvel, re.I)), default=-1) for a in uyan}
            en_son = max(uyan, key=son_adi.__getitem__, default="")
            if not i or len(uyan) < 2 or son_adi[en_son] < 0 or not re.match(rf"[^.!?]*[.!?]\s+{'she' if cins(yanlar[en_son])[0] else 'he'}\b", evvel[son_adi[en_son]:], re.I):
                en_son = ""          # "The captain stands in the doorway. He puts a cap on the table. The boy wakes up. ||| He takes the cap": alan oğlandır, kaptan değil
            zamirli = en_son or zamirli
            gelen = uyan if len(uyan) < 2 or len({cins(yanlar[a]) for a in uyan}) > 1 else sorted((a for a in uyan if i and a in var[i - 1]) if i and {*var[i - 1]} & {*uyan} else uyan if not var[i] else (), key=lambda a: (
                uyuyan(a), not (_COCUGA_BAKAR.search(olay) and _COCUKTUR.search(yanlar[a])), a != zamirli, a not in sonra))[:1]
            if not gelen and i and len(eksik) == 1 and eksik[0] in insan and eksik[0] in var[i - 1] and var[i] and var[i][0] in insan and (
                    o := re.match(rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[eksik[0]]))}\s+(?:\w+ly\s+)?{_SALDIRIR}", onceki, re.I)) and cins(yanlar[eksik[0]]) == cins(yanlar[var[i][0]]) and re.match(
                    rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\s+(?:\w+ly\s+)?{_DURDURUR}", olay, re.I):
                gelen = eksik          # "The overseer raises his whip. ||| The architect grabs his arm and stops him"
            # "He throws the boy a rope. ||| The elephant walks into the water and stretches out its trunk to him": kahraman bu sahnede anılmıyor, "him" bir önce yapılanın kendisidir
            if not gelen and i and not tek and var[i] and len(eksik) == 1 and eksik[0] in insan and eksik[0] in var[i - 1] and hayvan(yanlar[var[i][0]]) and cins(yanlar[eksik[0]]) == cins(bas) and re.match(
                    rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\b(?![^.]*\b{kendi}\b)[^.]*\b{'her' if kendi == 'she' else 'him'}\b(?!self)", olay, re.I) \
                    and re.match(rf"{kendi}\b[^.]*\b(?:{'her' if kendi == 'she' else 'him'}|(?:the|an?)\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[eksik[0]]))})\b(?!['’])", okunan, re.I):
                gelen = eksik
                c[yer] = olay = re.sub(rf"\b{'her' if kendi == 'she' else 'him'}\b", f"the {_ad(yanlar[eksik[0]])}", olay, count=1)
            if m := next((m for a in gelen if a in insan and (m := omuza(a, olay, i))), None):
                k = 1 if m[1] else 2
                c[yer] = olay = f"{olay[:m.start(k)]}the {'girl' if m[k].lower() == 'her' else 'boy'}{olay[m.end(k):]}"
            elif gelen and var[i] and var[i][0] in insan and not sonradan(var[i][0], i) and cins(yanlar[gelen[0]]) == cins(yanlar[var[i][0]]) and not otekini(gelen[0], olay, i) and not kollarindan(gelen[0], olay, i) and not annesiyle(
                    gelen[0], olay, i) and not ozne_oteki(gelen[0], olay, i) and not ona_bakan(gelen[0], olay, i) and not ozelligi(gelen[0], olay) and [_ad(yanlar[a]) and onunla(bas, yanlar[a], olay) for a in var[i]] == [True]:
                gelen = []          # "The boy gives him an apple": zamir zaten sahnede olanı anlatıyor
            if not gelen and not (var[i] and canli_hayvan(yanlar[var[i][0]])):          # "The goat grabs his hat and trots away. ||| The granddaughter chases it down the steps": kovalanan keçi karede yoktu
                # "A turtle hangs in an old net. ||| He cuts one rope after the other" (dalgıç, 1 Ocak): kurtarılan kaplumbağa karede yoktu
                gelen = [a for a in eksik if hayvan(yanlar[a]) and not yeni_hayvan(a) and (i and a in var[i - 1] and _AGI_KESER.match(olay) and any(_AGDA.search(x) and re.match(
                    rf"(?:an?|the)\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[a]))}\b(?!['’])|"
                    rf"it\b", x, re.I) for x in re.split(r"(?<=[.!?])\s+", evvel)) or onunki(olay, onceki, yanlar[a]) or (m := _SAPLANAN.search(onceki)) and re.search(rf"\bthe\s+{m[1]}\b", olay, re.I) and
                                                                    (m[2] or re.search(rf"\b{re.escape(_ad(yanlar[a]))}\b", m[0], re.I)))]
                adla = gelen[0] if gelen and re.search(r"\bits?\b", olay, re.I) else ""
                if gelen and re.match(r"it\b[^.]*\b(?:them|they)\b", olay, re.I) and not _COGUL_ESYA.search(olay):
                    gelen = eksik          # "It carries a tea tray to them and they applaud"
        if not yabanci:
            gelen = [*gelen, *[a for a in eksik if a not in gelen and esiyle(a, c[yer])][:1]]
        gelen = [*gelen, *[a for a in eksik if a not in gelen and (ozelligi(a, olay) or kahramana_yapar(a, olay, i))][:1]]
        # "The sister stands at the door. Neither of them looks up" (denizci, 1 Ocak): başını kaldırmayan iki kişi önceki sahnedekilerdir
        if i and len(eksik) == 1 and var[i] and eksik[0] in var[i - 1] and eksik[0] not in gelen and (
                n and var[i][0] not in var[i - 1] and re.match(r"(?:neither|both|none)\s+of\s+them\b", olay, re.I)
                # "They walk out through the same gate. The keeper steps aside" (Romalı çocuk ve aslan): yürüyenler bekçi değil, önceki sahnedeki aslanla çocuktur
                or not n and var[i][0] not in var[i - 1] and _IKISI.match(olay) and any(re.match(
                    rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\s+(?:\w+ly\s+)?(?:steps|stands|watches|waits|looks|moves|opens|stares|bows|nods|waves|falls|backs|lowers|drops|"
                    rf"takes\s+off)\b", x, re.I) for x in c[yer + 1:])
                # "The boy holds up his scarf between two poles. They run through it together" (koşucular, 1 Ocak): altından geçen oğlan değil, öteki koşucudur
                or n and re.match(r"they\s+(?:\w+ly\s+)?(?:run|walk|step|pass|duck|race|ride|jump|crawl)\s+(?:together\s+)?(?:through|under|past|over)\s+(?:it|him|her)\b", olay, re.I) and re.match(
                    rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[var[i][0]]))}\s+(?:\w+ly\s+)?(?:holds|stretches|opens|raises|lifts|pulls|stands|waits|claps)\b", re.split(r"(?<=[.!?])\s+", sahnede.strip())[-1], re.I)):
            gelen = [*gelen, eksik[0]]
        # "The landlord kicks the door open. He empties his pockets. She hides behind his back" (kuklacının kızı, 1 Ocak): arkasına saklandığı yeni gelen değil, önceki sahnedeki babasıdır
        if i and n and len(eksik) == len(var[i]) == 1 and eksik[0] in insan and eksik[0] in var[i - 1] and eksik[0] not in gelen and var[i][0] not in var[i - 1] and re.search(
                r"\b(?:hides|ducks|steps|slips|cowers)\s+behind\s+(?:(?:his|her)\s+(?:\w+\s+)?(?:back|legs|coat|skirt|knees)|him|her)\b", olay, re.I) and cins(yanlar[eksik[0]])[0 if re.search(r"behind\s+her\b", olay, re.I) else 1]:
            gelen = [*gelen, eksik[0]]
        # "He puts one ring in his lap and runs off" (simitçi çocuk ve asker, 1 Ocak): kucağına bırakılan, koşup giden çocuğun kendisi değildir
        if i and len(eksik) and (m := re.match(rf"{kendi}\s+(?:\w+ly\s+)?(?:puts|lays|places|drops|sets|leaves|presses)\s+[^.,;]*?\s(?:in|into|on|onto)\s+(his|her)\s+(?:lap|hands?|palm|knees)\s+and\s+(?:\w+ly\s+)?"
                                                  r"(?:runs|walks|leaves|hurries|goes|disappears|sneaks|tiptoes|turns)\b", c[yer], re.I)) and not any(a in insan and cins(yanlar[a]) == cins(bas) for a in var[i]) and (
                kim := [a for a in eksik if a in insan and a in var[i - 1] and cins(yanlar[a]) == cins(bas)]):
            gelen = [*gelen, *[a for a in kim[:1] if a not in gelen]]
            c[yer] = f"{c[yer][:m.start(1)]}the {_ad(yanlar[kim[0]])}'s{c[yer][m.end(1):]}"
        # "They close the door together. He sits by the fire. The grandson counts his toes": "they" yabancıyı getirmiş olsa da oturanın adı yazılır
        if ucuncu := [a for a in yanlar if a in eksik and a not in gelen and dusen_ucuncu(a, olay, i) or oteki_ucuncu(a, olay, i)][:1]:
            gelen = [*gelen, *(a for a in ucuncu if a in eksik and a not in gelen)]
            c[yer] = re.sub(r"^(?:he|she)\b", f"The {_ad(yanlar[ucuncu[0]])}", c[yer], count=1, flags=re.I)
        # "A small hand puts a marble into it" (piyanonun altındaki oğlan, 1 Ocak)
        cocuk = [a for a in insan if _COCUKTUR.search(yanlar[a])]
        if len(cocuk) == 1 and cocuk[0] in eksik and cocuk[0] in anildi and cocuk[0] not in gelen and not _COCUKTUR.search(bas) and re.match(r"A\s+(?:small|tiny|little)\s+hand\b", c[yer]):
            gelen = [*gelen, cocuk[0]]
            c[yer] = f"The {_ad(yanlar[cocuk[0]])}'s{c[yer][1:]}"
        # "He lifts its tiny hand and waves with it" (kar küreyici, baba ve bebek, 1 Ocak)
        bebegi = [a for a in eksik if a not in gelen and a in anildi and not canli_hayvan(yanlar[a]) and o_denir(yanlar[a]) and _insan(yanlar[a])]
        if bebegi and (m := re.search(r"\bits(?=\s+(?:tiny|little|small)\s+(?:hands?|feet|foot|fingers?|head|fist|nose|face)\b)", c[yer], re.I)):
            gelen = [*gelen, bebegi[0]]
            c[yer] = f"{c[yer][:m.start()]}the {_ad(yanlar[bebegi[0]])}'s{c[yer][m.end():]}"
        if i and _KOYVERIR.search(olay) and _TUTAR.search(" ".join(re.split(r"(?<=[.!?])\s+", evvel.strip())[-2:])):
            gelen = [*gelen, *[a for a in eksik if a in insan and a in var[i - 1] and a not in gelen]]
        # "He wraps them both in his coat" (fenerci, kız ve köpek, 1 Ocak): saran yan kişi sahnede, sarılan ikinci yoktu
        if len(yanlar) == 2 and len({*var[i], *gelen}) == 1 and (k := ({*var[i], *gelen}).copy().pop()) in insan and cins(yanlar[k]) != cins(bas) and re.match(
                rf"(?:{'she' if cins(yanlar[k])[0] else 'he'}|the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[k]))})\s+(?:\w+ly\s+)?(?:wraps|hugs|covers|lifts|carries|holds|embraces|leads|picks|kisses|feeds|shelters|saves|pulls)\s+"
                r"(?:up\s+)?(?:them\b|both\s+of\s+them)", olay, re.I) and (re.search(r"\bboth\b", olay, re.I) or not _COGUL_ESYA.search(onceki)):
            gelen = [a for a in yanlar if a not in var[i]]
        # "It comes back with a fox and he hugs her", "They lead it over the pass" (kartallı ve katırlı uydurma filmler, 1 Ocak): dede ya da er gelmiş, hayvan gelmemişti
        # "The hatbox rolls down the street, and she runs after it" (Lizbon'da kurye, 2 Ocak): peşinden koşulan papağan değil kutudur
        if not tek and not adla and not any(canli_hayvan(yanlar[a]) for a in var[i]) and not _KACAN_ESYA.match(olay) and (o := next((a for a in eksik if o_denir(yanlar[a]) and a not in gelen and not yeni_hayvan(a) and (
                onunki(olay, onceki, yanlar[a]) or canli_o(a, olay) or a in anildi and _HAYVANA_YAPAR.search(olay))), "")):
            gelen, adla = [*gelen, o], o
        # "She listens to its heart with the stethoscope" (doktor ve buzağı), "They crawl behind its warm belly" (kervancı ve deve, 1 Ocak)
        m = _HAYVAN_UZVU.search(c[yer]) or _BIR_BACAGI.search(c[yer]) or _ONUN_KALBI.search(c[yer]) or (None if _BASLI_ESYA.search(metin) or any(hayvan(y) and not canli_hayvan(y) for y in yanlar.values()) else _ONUN_BASI.search(c[yer]))
        # "The boat drifts toward the trunk" (nehirdeki susamuru, 1 Ocak): kıyıdaki kütük hortum sanılıp "the otter's trunk" yazılıyordu
        m = None if m and (sahibi := next((y for x, y in _UZVUN_SAHIBI.items() if re.search(rf"\b{x}\b", m[0], re.I)), "")) and not any(re.search(sahibi, yanlar[a], re.I) for a in eksik) else m
        # "A wet foal tries to stand and sits down again. The farmer wipes its nose" (kısrağın doğumu, 2 Ocak): silinen kısrağın değil, az önce anılan tayın burnudur
        m = None if m and m[0][:3].lower() == "its" and any(canli_hayvan(f"a {w}") and not any(re.search(rf"\b{w}\b", y, re.I) for y in yanlar.values()) for x in c[:yer] if x not in ortak and not _YAN_TARIFI.match(x) and not x.startswith(
            "Key object:") for w in re.findall(r"\b(?:an?|the)\s+(?:[a-z]+\s+)?([a-z]{3,})\b(?=\s+[a-z]+s\b)", x.lower())) else m
        if m and not adla and (not tek or m[0][:3].lower() != "the") and (o := [a for a in eksik if canli_hayvan(yanlar[a]) and a not in gelen and a in anildi]) and not any(canli_hayvan(yanlar[a]) for a in var[i]):
            gelen = [*gelen, o[0]]
            # "It pushes the apple toward him with its beak", "He finds it with a hanging wing": cümlede "it" varsa adı o alır
            if m[0][:2].lower() == "a " or m[0][:3].lower() == "its" and re.search(r"\bit\b", c[yer][:m.start()], re.I) or re.search(r"\bit\s+by\s+$", c[yer][:m.start()], re.I):
                c[yer] = re.sub(r"\b([Ii])t\b", lambda x: f"{'The' if x[1] == 'I' else 'the'} {_ad(yanlar[o[0]])}", c[yer], count=1)
            else:
                c[yer] = f"{c[yer][:m.start()]}{'the' if m.start() else 'The'} {_ad(yanlar[o[0]])}'s{c[yer][m.start() + 3:]}"
        anildi |= {a for a in yanlar if a in var[i] or a in gelen}
        obur_cins = [a for a in insan if (a in var[i] or a in gelen) and not sonradan(a, i) and cins(yanlar[a]) != cins(bas)]
        if len(obur_cins) == 1 and re.search(r"\b(?:she|her)\b" if kendi == "he" else r"\b(?:he|him|his)\b", olay, re.I):
            zamirli = obur_cins[0]          # sonraki sahnede yalnız "He pulls her into the light" yazıyorsa çeken, en son böyle anılandır
        if gelen:
            var[i] = [a for a in yanlar if a in var[i] or a in gelen]
            kalan = [x for x in c[:ilk] if not _YAN_TARIFI.match(x)]
            k = next((j for j, x in enumerate(kalan) if x.startswith("Key object:")), len(kalan))
            kalan[k:k] = [f"{sira} character: {yazilan[a]}" for sira, a in zip(("Second", "Third"), var[i])]
            # "The monkey grabs a jewel. ||| She takes it out of its paws" (uydurma film, 1 Ocak): alınan mücevherdir, "takes the monkey out of its paws" yazılıyordu
            if adla and (m := re.search(r"\b(it)\s+(?:back\s+)?(?:out\s+of|from|off)\s+(its)(?=\s+(?:[\w-]+\s+)?(?:paws?|mouth|beak|jaws?|claws?|teeth|trunk|hands?|back|neck|tail|horns?)\b)", c[yer])):
                aday = re.findall(rf"\bthe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[adla]))}\s+(?:\w+ly\s+)?(?:grabs|snatches|steals|takes|picks\s+up|holds|finds|catches|carries|hides|bites)\s+(?:the|an?|his|her)\s+"
                                  r"((?:[\w-]+\s+){0,2}?[\w-]+)(?=\s+(?:and|from|in|out|with|off|between)\b|\s*[.,;])", f"{evvel} {sahnede}", re.I)
                c[yer] = f"{c[yer][:m.start(1)]}{f'the {aday[-1]}' if aday else 'it'}{c[yer][m.end(1):m.start(2)]}the {_ad(yanlar[adla])}'s{c[yer][m.end(2):]}"
            elif adla and not esiyle(adla, c[yer]):          # "carries it on his shoulders" -> "carries the lamb ...": model de denetçi de hayvanı adıyla tanır
                c[yer] = re.sub(r"\b(i)t(s?)\b(?!\s+(?:is|was|starts|begins)\b)", lambda m: f"{'The' if m[1] == 'I' else 'the'} {_ad(yanlar[adla])}{chr(39) + 's' if m[2] else ''}",
                                c[yer], count=1, flags=re.I)
            if (m := _OTEKININ_OMZU.search(c[yer]) or _BOGAZINA.search(c[yer])) and len(gelen) == 1 and cins(yanlar[gelen[0]]) == cins(bas):
                c[yer] = f"{c[yer][:m.start(2)]}the {_ad(yanlar[gelen[0]])}'s{c[yer][m.end(2):]}"
            sahneler[i] = kalan + c[ilk:]
        onceki = re.sub(rf"(\b{re.escape(_ad(yanlar[adla]))})['’]s\b", r"\1", c[yer]) if adla else c[yer]
        for a in gelen:          # "Her father swims towards them. ||| It climbs onto the surfboard": "them" ile gelen fok da anılmış sayılır
            onceki += "" if a == adla or not hayvan(yanlar[a]) or re.search(rf"\bthe\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yanlar[a]))}\b", onceki, re.I) else f" With the {_ad(yanlar[a])}."
        sahnede, adli = f"{sahnede} {onceki}".strip(), f"{adli} {adiyla(onceki, i)}".strip()
    return " ||| ".join(" ".join(c) for c in sahneler)


# "They sit on the branch until dark. The rhino sleeps below" (1 Ocak): "below" alt kat sanılıp gergedan sahneden çıkarılıyordu, ağacın dibindedir
# "The guard takes off his helmet and puts it on his head" (fırıncının oğlu, 1 Ocak): miğfer oğlanın başına konur, "his head" bekçinin kendi başıydı
_BASINA_TAKAR = re.compile(r"(\bthe\s+(?:[\w-]+\s+){0,2}?([\w-]+)\s+(?:\w+ly\s+)?(?:takes\s+off|removes|pulls\s+off|lifts\s+off|unwinds|unties)\s+(his|her)\s+(?:[\w-]+\s+){1,4}?and\s+(?:\w+ly\s+)?(?:puts|sets|"
                           r"places|lays|drapes|wraps|hangs|"
                           r"ties|lowers)\s+(?:it|them)\s+(?:on|onto|over|around)\s+)\3(?=\s+(?:head|shoulders|neck|hair)\b)", re.I)


def basina_takar(metin: str) -> str:
    """Yan kişinin çıkarıp kahramanın başına ya da omzuna koyduğu giysi: kimin başı olduğu yazılır."""
    from otonom_kareler import _COCUK_SOZU, _DISIL, _ERIL, _ad

    ilk = re.split(r"(?<=[.!?])\s", metin.strip(), maxsplit=1)[0]
    kiz, oglan = bool(_DISIL.search(ilk)), bool(_ERIL.search(ilk))
    yanlar = [m[1] for m in re.finditer(r"\b(?:Second|Third)\s+character:\s+([^.|]+)", metin)]
    if kiz == oglan or not _ad(ilk):
        return metin
    kim = ("girl" if kiz else "boy") if _COCUK_SOZU.search(ilk) else ("woman" if kiz else "man")
    kim = _ad(ilk) if any(re.search(rf"\b{kim}\b", y) for y in yanlar) else kim
    return _BASINA_TAKAR.sub(lambda m: f"{m[1]}the {kim}'s" if (m[3].lower() == "her") == kiz and any(_ad(y) == m[2].lower() for y in yanlar) else m[0], metin)


_ASAGIDA = re.compile(r"\b((?:sleeps|waits|sits|lies|stands|paces|circles|growls|barks|watches|rests|grazes)(?:\s+(?:patiently|quietly|still|impatiently))?)\s+below(?=\s*(?:[.,;!]|$)|\s+(?:and|while|as)\b)", re.I)


def asagida(metin: str) -> str:
    """Ağaçta, damda ya da duvarın üstünde oturanın altında bekleyen karededir, yerde durur."""
    yeni = []
    for s in metin.split("|||"):
        m = re.search(r"\bon\s+(?:the|a|its|their)\s+(?:[\w-]+\s+){0,2}?(branch|tree|roof|balcony|wall|ladder|ledge|rooftop|fence|platform|scaffold)\b|\b(?:up|climbs?|in)\s+(?:the|a)\s+(?:[\w-]+\s+){0,2}?(tree)\b", s, re.I)
        yeni.append(_ASAGIDA.sub(rf"\1 on the ground right under the {(m[1] or m[2]).lower()}", s) if m else s)
    return "|||".join(yeni)


# "He brakes hard", "She loops over the dunes", "He sails past the rocks" (yarışçı, pilot ve balıkçı, 1 Ocak): sürülen araba, uçak ya da tekne karede yoktu
_ARACI_ISI = (
    (r"car|truck|taxi|van|jeep|tractor|lorry|\w*car", "in", "drives brakes accelerates speeds races swerves overtakes parks"), (r"plane|biplane|airplane|aeroplane|aircraft|helicopter|glider", "in",
                                                                                                                                    "flies loops soars takes\\s+off lands circles banks dives climbs"),
    (r"boat|sailboat|ship|yacht|ferry", "in", "sails steers drifts rows docks"), (r"balloon", "in", "floats drifts rises flies lands"), (r"broom|broomstick|carpet|rug", "on", "flies soars glides circles loops dives lands floats"))


def _aracin_isi(ozne: str, isi: str) -> re.Pattern:
    return re.compile(rf"(?:[^,.]{{0,30}},\s+)?({ozne})\s+(?:\w+ly\s+)?(?:{isi.replace(' ', '|')})\b(?!\s+(?:his|her|the|an?|it|him)\b)", re.I)


_ARACI = tuple((neler, edat, _aracin_isi(r"he|she|the\s+(?:[\w-]+\s+)?[\w-]+", isi)) for neler, edat, isi in _ARACI_ISI)
# "They fly over the chimney" (küçük cadı ve kurbağası, 1 Ocak): birlikte binilen de sahnededir
_ARACI_COGUL = tuple((neler, edat, _aracin_isi("they", re.sub(r"s\b", "", isi.replace("flies", "fly")))) for neler, edat, isi in _ARACI_ISI)


# "He rides inside the curling wave", "She fills the crack with gold" (uydurma filmler, 1 Ocak): bindiği ya da onardığı eşyanın adı geçmeyince sörfçü tahtasız, çatlak lambasız çiziliyordu
_BINEK_ESYASI = {"surfboard": "on", "board": "on", "skateboard": "on", "longboard": "on", "snowboard": "on", "bicycle": "on", "bike": "on", "tricycle": "on", "unicycle": "on", "motorcycle": "on", "motorbike": "on",
            "scooter": "on", "moped": "on", "sled": "on", "sledge": "on", "toboggan": "on", "raft": "on", "broomstick": "on", "kayak": "in", "canoe": "in", "rowboat": "in", "sleigh": "in"}
_BINIP_GIDER = re.compile(r"^(?:(?:At|In|On|By|After|Then|Now|Finally|Suddenly)\b[^,.]{0,30},\s+)?(he|she|the\s+[\w-]+)\s+(?:\w+ly\s+)?(?:rides?|surfs?|pedals?|cycles?|skates?|paddles?|rows?|sleds?|carves?|"
                          r"glides?|speeds?|races|coasts|zooms?)\b", re.I)
_BASKA_BINEK = re.compile(r"\b(?:horse|pony|donkey|camel|elephant|dragon|whale|dolphin|turtle|eagle|bus|train|tram|car|taxi|truck|carriage|elevator|escalator|shoulders|back|boat|ship|"
                          r"\w*board|\w*bike|\w*cycle|motorbike|scooter|sled\w*|sleigh|toboggan|raft|broom\w*|kayak|canoe|rowboat|carousel|roller\s*coaster|away|off|foot|dance\w*|floor|skates|skis)\b", re.I)
_KIRIGI = re.compile(r"\b(crack|tear|rip|hole|dent|scratch)\b", re.I)
_KIRIGI_ONARIR = re.compile(r"\b(?:fills?|mends?|sews?|seals?|patch(?:es)?|stitch(?:es)?|covers?|repairs?|closes?|glues?|along|over|across|into|around)\s+(?:up\s+)?"
                            r"the\s+(crack|tear|rip|hole|dent|scratch)\b(?!\s+(?:in|on|of|through)\b)", re.I)
_KIRIK_HALI = {"torn": "tear rip", "ripped": "tear rip", "tear": "tear", "cracked": "crack", "crack": "crack", "hole": "hole", "dented": "dent", "dent": "dent", "scratched": "scratch"}          # "an old saddle with a torn seat"


# "She finds a small key hidden in the handle" (şemsiye), "A string snaps and he keeps playing" (keman), "They plant it under the rain together" (fide): eşya yalnız parçasıyla ya da zamirle anılıyor
_PARCASI = ((r"jaws?|spring|teeth", r"trap|snare"), (r"antenna|dial", r"radio|transmitter"), (r"page", r"manuscript|codex|psalter"), (r"mouthpiece", r"alphorn|horn|trumpet|flute|bugle|trombone|tuba|pipe"), (r"towers?|walls?|moat|gate|drawbridge", r"castle|sandcastle|fortress"), (r"crook", r"staff"), (r"shaft|tip", r"spear|arrow|lance|"
                                                            r"harpoon"), (r"(?:wooden\s+)?(?:shaft|handle)", r"axe|ax|pickaxe|hammer"), (r"(?:(?:copper|brass|wooden|metal|iron)\s+)?rim", r"drum|kettledrum|cauldron|bucket|"
                                                            r"bowl|barrel|pot|bathtub|pail"), (r"strings", r"piano"), (r"(?:iron\s+|metal\s+|dented\s+)?hoops?", r"barrel|cask|keg"), (r"(?:(?:sharp|blunt|copper|iron|steel)\s+)?edge(?=\s+(?:and|then)\s+(?:strikes|hits|taps|pushes|hammers))", r"chisel|gouge|wedge"), (r"handle", r"trunk|"
                                                            r"chest|umbrella|parasol|knife|dagger|sword|axe|hammer|suitcase|bag|briefcase|basket|teapot|kettle|jug|pitcher|cup|mug|broom|shovel|lantern|"
                                                            r"bucket|cane|hairbrush|mirror|pan"),
            (r"bars|rail", r"crib|cage|cot|birdcage"), (r"lid", r"box|chest|jar|pot|teapot|kettle|trunk|coffin|case|piano|basket|tin|cauldron|casket|thermos|canteen|flask"), (r"lining", r"coat|jacket|hat|suitcase|"
                                                            r"bag|cloak|glove|briefcase"),
            (r"(?:red|black|blue)\s+lines", r"map"),
            (r"sleeves?|collar|pockets?|(?:last\s+)?buttons?|hem|seams?|fabric|cloth", r"coat|jacket|shirt|dress|vest|uniform|cloak|gown|sweater|costume"),
            (r"wings?|sticks?|tail|jaw", r"puppet|marionette"), (r"(?:long\s+|ribbon\s+)?tail", r"kite"), (r"strings?|bow|neck|scroll|seam", r"violin|cello|viola|fiddle"), (r"strings?|neck", r"guitar|harp|lute|banjo|ukulele|saz|oud|kite|puppet|"
                                                            r"marionette"), (r"pages?|cover|spine|binding|sheets|edges?|corners?", r"book|diary|notebook|journal|album|atlas|ledger|codex|tome|manuscript|sketchbook|dictionary"),
            (r"pages?|headline", r"newspaper|magazine"), (r"top|crust", r"loaf|bread|cake|pie"), (r"(?:top|middle|bottom|upper|lower)\s+(?:tier|layer)", r"cake"),
            (r"blade|hilt", r"sword|dagger|knife|katana|saber|axe|razor|scissors"), (r"blunt\s+(?:side|end)", r"axe|ax"), (r"rim|ribs|canopy|spokes", r"umbrella|parasol"), (r"(?:torn|missing|other)\s+half", r"scroll|letter|map|photograph|photo|picture|ticket|parchment|drawing|postcard"),
            (r"wheels?|handlebars?|saddle|chain|pedals?", r"bicycle|bike|motorcycle|motorbike|tricycle|cart|wagon"),
            (r"starter|engine|throttle|kickstand|exhaust|fuel\s+tank", r"motorcycle|motorbike|scooter|moped"), (r"hood|engine|steering\s+wheel|windshield|headlights?|bumper|dashboard", r"car|truck|taxi|van|jeep|bus"),
            (r"keys|keyboard", r"piano|accordion|typewriter|organ"), (r"hands|crown|(?:hour|minute|second)\s+hand", r"watch|clock"), (r"dial", r"watch|clock|radio|compass|safe"),
            (r"roots|stem|leaf|leaves|branches|buds?|petals?", r"sapling|seedling|plant|tree|rose|flower|bush|vine|orchid|lily|tulip|camellia|magnolia|peony|lotus|poppy|cactus"),
            (r"wheels?|smokestack|funnel|cab", r"locomotive"), (r"photo(?:graph)?", r"passport"), (r"wick|flame", r"candle|lamp|lantern|torch"),
            (r"(?:(?:red|broken|cracked)\s+)?wax\s+seal|seal|wax", r"map|letter|scroll|envelope|parchment"), (r"(?:fresh\s+|wet\s+|red\s+)?paint|rim|boss|(?:leather\s+)?straps?", r"shield"), (r"cord|chain|clasp", r"amulet|necklace|pendant|medallion|locket|"
                                                            r"talisman|medal"), (r"corners?", r"tarp|blanket|sheet|sail|carpet|rug|quilt|banner|flag|tapestry|tablecloth|kilim"), (r"eyepiece", r"telescope|microscope|spyglass"), (r"visor|faceplate", r"helmet"), (r"(?:empty|other)\s+pan", r"scales?"), (r"(?:red\s+)?(?:engine|locomotive)|wagons?|"
                                                            r"carriages?", r"train"), (r"rim|spokes?|hub", r"wheel"), (r"neck|lip", r"vase|jug|pitcher|amphora"), (r"frame", r"photograph|picture|painting|portrait|mirror"),
            (r"brim|crown", r"hat|cap|bonnet|fedora|sombrero"), (r"lens|shutter|viewfinder", r"camera"), (r"tail|fins?|scales|gills", r"fish|mackerel|salmon|tuna|sardine|trout|carp|cod|sea\s*bass|anchovy"),          # "pokes through the hole in the crown" (sihirbazın şapkası, 2 Ocak)
            (r"cockpit|nose\s+cone|propeller|wings?|landing\s+gear", r"rocket|airplane|aeroplane|plane|aircraft|spaceship|spacecraft|biplane"))
_ONU = re.compile(r"^(?:(?:At|In|On|By|After|Then|Now|Finally|Together)\b[^,.]{0,30},\s+)?(?:he|she|they|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?"
                  r"(?:plants?|lifts?|raises?|moves?|carr(?:y|ies)|holds?|opens?|closes?|hides?|buries|bury|paints?|repairs?|cleans?|"
                  r"polish(?:es)?|hangs?|places?|puts?|sets?|drops?|throws?|pushes|push|pulls?|launch(?:es)?|releases?|unwraps?|wraps?|lights?|winds?|"
                  r"picks?|gives?|hands?|shows?|hugs?|waters?|dips?|nails?|hammers?|plunges?|soaks?|folds?|ties?|glues?|sews?|screws?|fills?|bakes?|bends?|kneads?|rolls?|shapes?|kisses|kiss|wears?|unfolds?|"
                  r"unrolls?)\s+(it)\b(?!\s+(?:is|was|all)\b)", re.I)


# "The girl brings it back" (asası çalınan masalcı), "He lifts the grandson to hang it on the wall" (guguklu saat, uydurma filmler, 1 Ocak): eşya o sahnede çizilmiyordu
_GERI = re.compile(r"\b(?:brings|gives|hands|gets|carries|returns|retrieves|catches|recovers|finds)\s+(it)(?:\s+back)?(?=\s*(?:[.,;]|$)|\s+(?:and|to|from|in|on|under)\b)|\bto\s+(?:hang|put|place|give|show|reach|light|plant|ring|open|"
                   r"close|launch|lift|wind|carry|hold|paint|repair|fix|raise)\s+(it)\b(?!\s+(?:is|was)\b)", re.I)


_CALGI = r"violin|cello|viola|fiddle|guitar|lute|banjo|ukulele|saz|oud|flute|trumpet|accordion|bandoneon|concertina|harp|harmonica|clarinet|saxophone|trombone|bagpipes?|ocarina|"\
    r"ba[gğ]lama|kemen(?:ç|c|ch)e|ney|zurna|[qk]anun|kopuz|tambur|mandolin|balalaika|sitar|lyre"
_YALIN_CALAR = re.compile(r"\bplays\b(?=\s+(?:standing|sitting|kneeling|for\s+(?:one|him|her|them|the|an?|nobody|no\s+one|everyone|hours)|louder|softly|quietly|again|"
                          r"faster|slowly|alone|beautifully|"
                          r"with\s+(?:his|her)\s+(?:eyes|foot|head|whole|back)|with\s+(?:one|two|three|four|five|both|stiff|cold|numb|trembling|his|her)\s+(?:[a-z]+\s+)?(?:fingers?|hands?))\b|\s*[.,;]|\s+(?:and|while|as|until)\b)")
_EZGI_CALAR = re.compile(r"\b(?:plays?|tries|strikes|strums|plucks|squeezes\s+out|begins|blows)\s+(?:an?|the|his|her|their|one|two|three|four|five|some)\s+(?:[\w-]+\s+){0,2}?(?:notes?|melody|song|tune|music|chords?|lullaby|waltz|march|blasts?)\b", re.I)
# "The concert hall is empty. He plays for one man in the first row" (çellist, 1 Ocak): yalnız yeri ya da havayı söyleyen ilk cümleden sonra gelen cümledir olay
_YERI_KURAR = re.compile(r"(?:(?:The|A|An)\s+(?:[\w-]+\s+){0,2}?(?:halls?|room|house|streets?|city|village|sky|stage|forest|sea|square|harbou?r|station|theat(?:er|re)|church|school|garden|park|beach|town|shop|kitchen|road|world|"
                         r"desert|river|stars|storm|sun|moon)\s+(?:is|are|lies?|sleeps?|glows?|shines?|rises?|sets|turns?|grows?|goes|falls?|comes|stands?|empties)\b(?:(?!\b(?:he|she|it|they|him|her|his|them|the|an?)\b)[^.])*"
                         r"|(?:It\s+is\s+)?(?:\w+\s+)?(?:Spring|Summer|Autumn|Winter|Morning|Evening|Night|Midnight|Dawn|Dusk|Noon|Sunset|Sunrise|Silence)|(?:Rain|Snow|Wind|Night|Fog|Thunder|Dawn|Silence|Evening|Darkness)\s+"
                         r"\w+(?:(?!\b(?:he|she|it|they|him|her|his|them|an?)\b)[^.])*)[.!]", re.I)
_KENDI_ISI = ((r"(?:presses|holds|hugs|clutches|pulls)(?=\s+it\s+(?:tight(?:ly)?\s+|close\s+)?(?:against|to)\s+(?:his|her)\s+(?:chest|heart|cheek|lips)\b)", r"photo|photograph|letter|locket|doll|book|diary|toy|picture|"
               r"postcard|medal|ring|necklace|box|blanket|scarf|hat|flute|notebook|drawing|pendant|violin|watch|compass|music\s+box"), (r"(?:holds|presses|lifts|puts|raises)(?=\s+it\s+(?:up\s+)?(?:to|"
                                                            r"against)\s+(?:his|her)\s+ear\b)", r"watch|clock|\w*phone|\w*shell|radio|box"), (r"reads?|unfolds?", r"letter|book|diary|notebook|"
                                                            r"journal|map|newspaper|note|scroll|postcard"), (r"plays?|strums?|tucks(?=\s+it\s+under\s+(?:his|her)\s+chin\b)", _CALGI), (r"winds?(?:\s+up)?", r"watch|"
                                                            r"clock|box|train|car|toy|robot|bird|monkey|soldier|duck"), (r"ties?(?=\s+it\s+(?:a?round|to|onto)\b)|coils|uncoils", r"rope|string|cord|line|chain|"
                                                            r"bandage|leash|lasso"), (r"(?:throws?|casts?|hauls?|pulls?)(?=\s+it\s+(?:out|in|overboard|up|back\s+in)\b)", r"net"), (r"kneads?", r"dough"),
              (r"(?:puts|pulls|tries|slips)(?=\s+it\s+on\b(?!\s+(?:the|an?|his|her|top)\b))|holds(?=\s+it\s+up\s+by\s+the\s+(?:shoulders|collar|sleeves|hanger)\b)|buttons|unbuttons|zips|irons|hems", r"suit|coat|"
                                                            r"jacket|dress|gown|shirt|vest|cloak|costume|kimono|uniform|sweater|robe|hat|helmet|mask|crown|cape"))


# Tek yetişkinli el işi filmleri (09:00 konuları, 1 Ocak): "He slices a tomato" bıçaksız, "She sews the sleeve" iğnesiz çiziliyordu. Alet filmin ana eşyasıysa işi yapan sahneye adıyla yazılır
_ALET_ISI = (
    (r"knife|cleaver|dagger", "slices|cuts|chops|carves|peels|fillets|dices|minces|trims"), (r"paintbrush|brush", "paints|colou?rs|varnishes"), (r"needle", "sews|stitches|mends|darns|embroiders"),
    (r"hammer|mallet", "hits|hammers|forges|strikes|nails|pounds"), (r"chisel|gouge", "carves|chips|chisels|sculpts|hollows"), (r"ax|axe|hatchet", "chops|splits|fells|cuts"), (r"broom|mop", "sweeps|mops|cleans"),
    (r"pen|quill|pencil", "writes|signs|sketches|draws"), (r"scissors|shears", "cuts|trims|snips|shears"), (r"saw|handsaw", "saws|cuts"), (r"shovel|spade", "digs|shovels|fills"), (r"comb|hairbrush", "combs|brushes|untangles"),
    (r"key", "unlocks"), (r"spoon|ladle", "stirs|tastes|scoops"), (r"rake", "rakes"), (r"screwdriver", "unscrews|tightens|loosens"), (r"tweezers", "lifts|picks\\s+up|places"),
    (r"camera", "photographs|films"), (r"gloves", "hits|punches|strikes|jabs"))
_ALETIYLE = tuple((neler, re.compile(rf"(?:he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:(?:\w+ly|then)\s+)*(?:{fiil})\s+(?:(?:down|in|on|up|off|out|away|together)\s+)?(?!(?:his|her)\s+(?:own\s+)?(?:finger|hand|hair|palm|"
                                     rf"arm|teeth|face)|it\b|them\b)(?:(?:an?|the|his|her|"
                                     rf"some|one)\s+[\w-]+|(?:(?!(?:as|and|while|until|but|then|his|her|it|them)\b)[\w-]+\s+)?(?!(?:as|his|towards|always|perhaps|sometimes)\b)[a-z]{{3,}}s\b)", re.I)) for neler, fiil in _ALET_ISI)
# "A whole tuna lies on the board. He cuts it in one long stroke" (suşi ustası, 1 Ocak): kesilen önceki cümlede, bıçak hiçbir yerde yazmıyordu
_ALETIYLE_ONU = tuple((neler, re.compile(rf"(?:he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:(?:\w+ly|then)\s+)*(?:{fiil})\s+(?:it|them)\b", re.I)) for neler, fiil in _ALET_ISI)
_BASKA_ALET = re.compile(r"\b(?:with|using)\s+(?:an?|the|his|her|both|two|bare)\b|\bby\s+hand\b|\b(?:black|chalk)board\b|\bchalk\b|\bin\s+the\s+(?:sand|dust|snow|air|frost)\b", re.I)
_KAGIDA = re.compile(r"(?:he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:draws|sketches|paints|writes|scribbles|jots)\s+(?!(?:his|her|the)\s+(?:sword|knife|gun|dagger|pistol|bow|curtains?|breath|water|hands?)\b|(?:a|an|another)\s+"
                     r"(?:sword|knife|gun|breath|card|bath|deep)\b|(?:back|near|closer)\b)(?:the|an?|his|her|one|another)\s+(?:(?!(?:on|in|onto|into|with|and|as|while|to|for)\b)[\w-]+\s*){1,5}(?<!\s)(?=\s*[.,;]|"
                     r"\s+(?:and|as|while|with)\b)", re.I)
_HARITAYA = re.compile(rf"{_KAGIDA.pattern}|(?:he|she)\s+(?:\w+ly\s+)?(?:follows|traces)\s+the\s+[\w-]+(?=\s+with\s+(?:his|her|one|a)\s+(?:finger|fingertip|pencil|thumb)\b)|"
                       r"(?:on\s+the\s+[\w-]+,?\s+)(?:he|she)\s+(?:follows|traces)\s+the\s+[\w-]+(?=\s+with\s+(?:his|her)\s+finger\b)", re.I)
_IPLE_INER = re.compile(r"(?:he|she)\s+(?:\w+ly\s+)?(?:climbs|descends|abseils|rappels|lowers\s+(?:himself|herself)|swings|slides|scales)\b(?:\s+(?:down|up|across|over|into|to|onto))?(?:\s+(?:the|an?|into|to)\s+(?:[\w-]+\s+){0,2}?[\w-]+"
                        r"(?=\s*(?:[.,;!]|$)|\s+(?:and|as|while|toward|into|to|with)\b))?", re.I)
_ONU_ISLER = re.compile(r"(?:(?:At|In|On|By|After|Then|Now|Finally)\b[^,.]{0,30},\s+)?(?:he|she)\s+(?:(?:kneels|crouches|squats|bends|sits|leans)(?:\s+down)?(?:\s+(?:in\s+front\s+of|beside|next\s+to|before|behind|"
                        r"opposite)\s+(?:him|her|the\s+[\w-]+)|\s+(?:on|at)\s+the\s+(?:floor|ground|bench|steps|edge|table))?\s+and\s+)?(?:\w+ly\s+)?(?:(?:anchors|secures|fastens|loops|drags|turns|examines|inspects|"
                        r"studies|admires|delivers|presents|"
                        r"unties|tightens|assembles|laces|squeezes|cuts|slices|fillets|peels|breaks|tastes|smells|kisses|burns|puts\s+on|pulls\s+on|"
                        r"brushes|polishes|cleans|washes|repairs|mends|stitches|oils|sharpens|wipes|dusts|opens|closes|loosens|"
                        r"decorates|threads|weaves|dyes|dries|cools|finishes|carries|lifts|holds|raises|hangs|places|sets|wraps|hugs)\s+(it)\b(?!\s+(?:is|was|all)\b)|(?:sticks|puts|pushes|presses|places|sprinkles|pours|drips|paints|"
                        r"writes|carves|draws|engraves|ties|pins|sews|glues|nails|drops|slides|blows|lays|spreads)\s+(?:[^.,;]*?\s)?(?:into|onto|on|over|around|across|to|in|inside|through|"
                        r"along)\s+(it)(?=\s*(?:[.,;!]|$)|\s+(?:and|with|as|while)\b))",
                        re.I)


_ES_ESYA = ((r"paper|sheet|page", r"letter|note|postcard"),
            # "He points at a small cross on the parchment" (limandaki çocuk ve harita), "she shows him the picture" (istasyondaki kız, 1 Ocak): harita da fotoğraf da karede yoktu
            (r"parchment|scroll|chart", r"map|letter"), (r"picture|photo|snapshot|image", r"photograph|photo|polaroid"), (r"painting|portrait|canvas", r"painting|portrait|picture"), (r"sleeves?|collar|hem|lining|"
                                                            r"seams?|fabric|cloth|threads?|stitch(?:es)?", r"jacket|coat|dress|gown|shirt|suit|vest|cloak|costume|kimono|uniform|skirt"),
            (r"soles?|heels?|laces|insoles?|tongue", r"boots?|shoes?|sneakers|sandals|slippers"))


_ISIMDEN_SONRA = re.compile(r"(?:comes|goes|falls|runs|walks|sits|stands|lies|hangs|rolls|slides|drops|flies|jumps|climbs|steps|looks|leans|rises|moves|"
                            r"turns|spins|swings|floats|drifts|shines|burns|glows|rests|slips|tumbles|bounces|lands|sinks|sails|snaps|jerks|leaks|trembles|"
                            r"creaks|sways|disappears|vanishes|bursts|shatters|breaks|cracks|explodes|collapses)", re.I)


def _adaylar(olay: str) -> list[str]:
    """Cümlede "it" diye anılabilecek nesneler: edatın ardındaki yer, beden ve kişi sayılmaz. "The hammer comes down": aday fiil değil çekiçtir."""
    olay = _iyeliksiz(olay)
    bulunan = re.finditer(r"(?:\b(at|on|in|under|near|by|behind|beside|into|onto|from|around|through|over|toward|towards|to|across|of|with|inside|down|up|against|above|below|beneath|past|between|along|"
                          r"outside)\s+)?\b(?:the|an?|his|her(?!\s+(?:his|her|the|an?|one|some|two|three)\b)|one|two|three|some)\s+"
                          r"((?:[\w-]+\s+){0,2}?)([a-z-]+)(?=\s*(?:[.,;!]|$)|\s+(?:and|as|while|at|on|in|under|from|with|to|into|of|over|around|off|down|up|out|away|back|apart|through|until|so|upside|inside)\b)", olay, re.I)
    adlar = []
    for m in bulunan:
        if re.search(r"\bwithout\s+(?:[a-z]+ing\s+)?$", olay[:m.start()], re.I):          # "He pours from high above without spilling a drop" (çaycı, 1 Ocak): kaldırılan damla değil fotoğraf makinesidir
            continue
        sozler = f"{m[2]}{m[3]}".lower().split()
        while len(sozler) > 1 and re.fullmatch(r"again|twice|once|together|aside|(?!(?:family|fly|butterfly|dragonfly|jelly|belly|lily|lolly|trolly)$)\w+ly", sozler[-1]):          # "He winds the train again": aday trendir
            sozler.pop()
        fiil = next((n for n, x in enumerate(sozler) if n and (_ISIMDEN_SONRA.fullmatch(x) or re.search(r"[^su]s$", sozler[n - 1]) and not x.endswith("s"))), len(sozler))          # "the walls begin to shake"
        adlar += [] if m[1] else [sozler[fiil - 1]]
    return [a for a in adlar if not re.fullmatch(r"(?:one|two|three|both|rest|others?|another|fingers?|hands?|eyes?|lips?|head|face|hair|brow|forehead|nose|sleeves?|back|arms?|shoulders?|neck|breath|tears?|smile|"
                                                 r"thumbs?|mouth|cheeks?|fists?|lap|ears?|teeth|toes?|"
                                                 r"man|woman|boy|girl|child|sweat|chin|knees?|feet|"
                                                 r"times?|moment|while|sound|voice|song|music|silence|night|day|morning|evening|rain|storm|wind|thunder|lightning|world|way|word|dust|sawdust|dirt|sigh|nod|laugh)", a, re.I)]


_NESNEYLE_BITER = re.compile(r"(?<![.!?]\s)(?<!^)(?<!\bat )(?<!\bon )(?<!\bin )(?<!\bto )(?<!\bof )(?<!\bby )(?<!\bunder )(?<!\bnear )(?<!\bwith )(?<!\binto )(?<!\bonto )(?<!\bfrom )(?<!\bover )(?<!\bbehind )(?<!\bbeside )"
                      r"\b(?:the|an?|his|her|their)\s+(?:[\w-]+\s+){0,2}?[\w-]+\.$", re.I)        # cümle parçası edatsız bir nesneyle bitiyor: "He cuts his finger."
_GELIP_VERIR = re.compile(r"(?:he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:comes|walks|runs|steps|goes|climbs|rushes|hurries|returns|jumps|crawls|rides|leans|kneels|bends|turns|"
                          r"swims)\s+(?:[\w-]+\s+){0,3}?(?:out\s+of|through|from|into|"
                          r"across|to|down|up|past|at|in|on|over|in\s+front\s+of)\s+(?:the|his|her|an?)\s+(?:[\w-]+\s+){1,2}?and\s+(?:\w+ly\s+)?(?:hands|gives|offers|throws|tosses|brings|passes)\s+it$", re.I)
_ILK_ONU = re.compile(r"(?<=\s)it\b(?!\s+(?:is|was|will|has|had|all|seems|looks|feels|takes|starts|begins|rains|snows|to\s+(?:be|see|have))\b|['’])")
# "He pulls out a child's sock, grey with dust. Inside it lies a folded note" (piyano onarımcısı, 2 Ocak): "it" piyano değil çoraptır; boyu değişmeden "a child's sock" -> "a         sock"
def _iyeliksiz(x: str) -> str:
    return re.sub(r"\b(the|an?|his|her|one|another)(\s+[a-z]+['’]s)(?=\s+[a-z])", lambda m: m[1] + " " * len(m[2]), x, flags=re.I)


_BELIRLI_SOZ = re.compile(r"\b(?:the|an?|his|her|their|another|one|two|three|some)\s+((?:[\w-]+\s+){0,2}?[\w-]+)(?=\s*(?:[.,;!]|$)|\s+[a-z]+(?:s|ing)\b|\s+(?:and|as|while|at|on|in|under|from|with|to|into|of|over|"
                          r"around|off|down|up|until|so)\b)", re.I)


def _ilk_onu(cumleler: list[str], i: int, ortak: set[str], kisiler: set[str]) -> tuple[int, re.Match] | None:
    """Sahnede ilk geçen "it"; ondan önce "it" denebilecek bir şey anılmışsa None."""
    from otonom_denetci import _insan

    for n in range(i, len(cumleler)):
        x = cumleler[n]
        if x in ortak or re.match(r"(?:Second|Third)\s+character:|Key object:|(?:Extreme\s+)?(?:Close-up|Medium|Wide|Full)\b", x, re.I):
            continue
        m, x = _ILK_ONU.search(x), _iyeliksiz(x)
        for ad in _BELIRLI_SOZ.finditer(x[:m.start()] if m else x):
            son = ad[1].split()[-1].lower()
            if son in kisiler or _insan(f"The {ad[1]}.") or re.match(r"(?:eyes|hands|lips|fingers|knees|legs|feet|arms|teeth|shoulders|cheeks|eyelids)\s+[a-z]+$", ad[1], re.I):          # "At seven his eyes close"
                continue
            if not m and re.search(r"\b(?:across|on|in|at|behind|under|over|near|beside|along|through|around|onto|into|from|by|above|below|against)\s+$", x[:ad.start()], re.I):
                continue                # "A boy's hands reach across the counter. She lays it in them": önceki cümlenin yeri "it" olmaz
            if m and _GELIP_VERIR.match(x[:m.end()]):          # "She comes out of the elevator and hands it to him" (cam silici, 1 Ocak): verilen asansör değildir
                continue
            beden = _KONU_OLMAZ.fullmatch(son) or re.fullmatch(r"(?:\w+\s+)?(?:chest|knees?|back|nose|neck|brow|chin|sleeves?|apron|lap|palms?|wrists?|others?)", ad[1], re.I)
            if not beden or m and _NESNEYLE_BITER.search(x[:ad.end()] + "."):
                return None             # "He cuts his finger and wraps it in a cloth"
        if not m and re.match(r"(?!(?:He|She|They|The|A|An|His|Her|Their|Then|Now|Nothing|Nobody|No|Both|All|One|At|In|On|By|After)\b)[A-Z][a-z]+\s+[a-z]+(?:s|ing)?\b", x):
            return None                 # "Smoke rises. He waves it away"
        if m:
            return n, m
    return None


def saatin_kusu(metin: str) -> str:
    """"The cuckoo jumps out and they both laugh": kuş saatin parçasıdır; hayvan sanılınca gülen torun o sahnede yoktu. Kişilere bakan kurallardan önce çalışır."""
    if not re.search(r"\bKey object:[^.|]*\bcuckoo\s+clock\b", metin, re.I):
        return metin
    # "The cuckoo has not come out since the spring", "the door flies open and the bird hits him on the nose" (saatçi, 227. tur): odaya gerçek kuş giriyordu
    metin = re.sub(r"\bThe\s+cuckoo\s+has\s+not\s+(?:come\s+out|called|sung|moved)\b[^.!?|]*(?=[.!?])", "The little door of the cuckoo clock is shut", metin)
    metin = re.sub(r"\bthe\s+(?:little\s+|small\s+|wooden\s+|tiny\s+)*bird\b(?!['’-])", lambda m: f"{m[0][0]}he little carving of the clock", metin, flags=re.I) if not re.search(
        r"\b(?:Second|Third)\s+character:[^.|]*\bbird\b|\ban?\s+(?:[a-z]+\s+)?bird\b", metin, re.I) else metin
    return re.sub(r"\bthe\s+(?:little\s+|small\s+|wooden\s+|tiny\s+)*cuckoo\b(?!\s+clock)", lambda m: f"{m[0][0]}he little carving of the clock", metin, flags=re.I)


_SIRTA_TAKILAN = r"wings|jetpack|parachute|glider|paraglider|rotor"
_HAVALANIR = re.compile(r"(?:[^,.]{0,30},\s+)?(he|she)\s+(?:\w+ly\s+)?(?:jumps|leaps|flies|glides|soars|takes\s+off|lands|swoops|circles|falls|floats|dives|sails)(?:\s+(?:off|from|over|down|into|across|through|above|past|onto|on|in)\s+"
                        r"(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}?[\w-]+(?=\s*(?:[.,;!]|$)|\s+(?:and|as|while|with)\b))?", re.I)


_ELE_ALIR = r"hands|gives|takes|picks\s+up|grabs|holds|holds\s+up|raises|lifts|clutches|carries|lights"


def anilmayan_esya(metin: str) -> str:
    """Kahramanın bindiği ya da kırığını onardığı ana eşya, adı geçmeyen sahneye adıyla ve tarifiyle yazılır."""
    from otonom_denetci import _insan
    from otonom_kareler import _HAYVAN_ADI, _KUS_ADI, _YARATIKLAR, KAMERA

    esyalar = {m[0] for m in re.finditer(r"\bKey object:\s+[^.!?|]+[.!?]", metin)}
    if len(esyalar) != 1:
        return metin
    tarif = next(iter(esyalar))
    ad = re.match(r"Key object:\s+(?:the|an?|his|her)\s+([^,.!?|]+)", tarif, re.I)
    if not ad:
        return metin
    ad = ad[1].strip()
    bas = ad.split()[-1].lower()
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler)
    kirigi = {y for x in re.findall(r"[a-z]+", tarif.lower()) for y in _KIRIK_HALI.get(x, "").split()}
    onceki, gecti, son_olay, arada = False, False, "", []             # önceki: bir önceki sahnenin olayı eşyayı adıyla anıyor mu
    parca = "|".join(p for p, neler in _PARCASI if re.fullmatch(rf"(?:{neler})s?", bas))
    # "the bell, a small bronze sheep bell on a leather strap ... She ties the strap around the lamb's neck" (dağ çayırı, 1 Ocak): tarifinde yazan askısı onundur
    parca = "|".join(filter(None, (parca, *{y.lower() for y in re.findall(r"\b(?:with|on)\s+(?:an?|the|its)\s+(?:[\w-]+\s+){0,3}?(strap|cord|chain|ribbon|string|handle|lid|clasp|hilt|buckle|wick|"
                                                            r"tassel)\b", tarif, re.I) if not re.search(rf"\b{y}\b", parca)})))
    if re.search(r"\bmusic(?:al)?\s+box\b", ad, re.I):
        parca = "key|crank|ballerina|dancer|lid"          # "He winds the key and the ballerina inside starts to turn" (uydurma film, 1 Ocak)
    if re.search(r"\bcuckoo\s+clock\b", tarif, re.I):          # kuş saatin parçasıdır, hayvan sanılınca yanındaki çocuk sahneden düşüyordu
        for c in sahneler:
            if tarif not in c and (i := next((i for i, x in enumerate(c) if "he little carving of the clock" in x), None)) is not None:
                c.insert(i, tarif)
    tanimi = re.match(r"Key object:\s+[^,]+,\s+an?\s+((?:[\w-]+\s+){1,5}?([a-z]+))(?=\s*(?:[,.]|$)|\s+(?:with|without|of|in|on|full|made|from)\b)", tarif, re.I)
    ozel = tanimi and tanimi[2].lower() not in (bas, "piece", "thing", "object", "kind", "pair", "set", "bit")
    tanimi = (tanimi[1], tanimi[2]) if ozel and len(re.findall(rf"\b{re.escape(tanimi[2])}\b", metin.replace(tarif, ""), re.I)) < len(sahneler) else None
    cokca = bool(re.search(r"(?:[^su]s)$", bas)) and bool(re.search(r"\b(?:pair|set|bunch|stack|pile|bundle|two|three|several)\b|\b(?:gloves|boots|shoes|glasses|skates|scissors|keys|flowers|slippers|sandals|letters|coins)\b", tarif, re.I))
    hayvanli_film = re.search(rf"\b(?:Second|Third)\s+character:[^.|]*\b{_HAYVANIN_HALI}\b", metin, re.I)
    kuslu = any({*re.findall(r"[a-z]+", y.lower())} & _KUS_ADI for y in re.findall(r"(?:Second|Third)\s+character:([^,.]*)", metin))
    kahraman_insan = bool(_insan(sahneler[0][0]))
    yanlar = {m[0]: m[1].split()[-1].lower() for m in re.finditer(r"\b(?:Second|Third)\s+character:\s+the\s+([^,.]+),[^.]*\.", metin)}
    kahraman_insan, kisiler = kahraman_insan and all(_insan(y.split(":", 1)[1].strip()) for y in yanlar), set(yanlar.values())

    # "the basket, a flat basket full of bread rings. ... He looks at the bread and looks away" (simitçi çocuk, 1 Ocak); "the car, an old red pickup truck. ... The pickup hangs in a tree"
    icindeki = "|".join(re.escape(x) for m in re.finditer(r"\b(?:full\s+of|filled\s+with)\s+(?:(?:fresh|hot|warm|ripe|red|green|old|small|wooden)\s+)?([a-z]+)(?:\s+([a-z]+))?", tarif, re.I) for x in m.groups() if x and x.lower() not in (
        "of", "and", "with", "water", "things"))
    takma = m[1] if (m := re.search(r"\b(pickup|convertible|limousine|roadster|jeep|van|taxi|sailboat|steamer|rowboat|biplane)\b", tarif.split(",", 1)[-1], re.I)) and m[1].lower() != bas else ""
    # "the puppet, a leather dragon puppet. ... The dragon's shadow opens its mouth on the cloth" (gölge oyuncusu, 1 Ocak): canlı ejderha değil kukladır
    kilik = (m[1] if re.fullmatch(r"puppet|marionette|toy|doll|kite|statue|statuette|figurine|figure|sculpture|balloon|mask|costume|carving", bas) and (m := re.search(
        rf"\b([a-z]+)\s+(?:(?:hand|glove|finger|sock|string|shadow|rod|stick|plush|stuffed|toy)\s+)?{re.escape(bas)}\b",
        tarif.split(",", 1)[-1], re.I)) and (m[1].lower() in _HAYVAN_ADI | _YARATIKLAR or _insan(f"The {m[1]}.") and not re.search(          # "The king stares at the ceiling" (1 Ocak)
            rf"\b{m[1]}s?\b", f"{sahneler[0][0]} {' '.join(yanlar)}", re.I)) else "")
    if not kilik and re.fullmatch(r"puppet|marionette|doll|figurine|statuette", bas) and (m := re.match(          # "the puppet, a wooden knight on strings. ... He lowers the knight" (1 Ocak)
            r"Key object:[^,]+,\s+an?\s+(?:(?:small|little|old|wooden|painted|tiny|cloth|paper|leather|porcelain|felt|tin|carved|tall|worn)\s+)*([a-z]+)(?=\s*[,.]|\s+(?:on|with|in|made|"
            r"of)\b)", tarif, re.I)) and _insan(f"The {m[1]}.") and not any(
                m[1].lower() in y.lower() for y in yanlar):
        kilik = m[1].lower()
    # "a wooden marionette of an old man … The old man takes a bow. ||| She makes him sit on the table" (kuklacı kadın, 2 Ocak): kareye canlı bir dede giriyordu
    kisili = re.search(r"\b(?:puppet|marionette|doll|figurine|statuette)\s+of\s+an?\s+(?:(?:red|green|black|white|blue|golden|horned|winged|smiling|grinning|sad)\s+)?((?:(?:old|young|little|tiny)\s+)?([a-z]+))\b", tarif, re.I) if not kilik and re.fullmatch(r"puppet|marionette|doll|figurine|statuette", bas) else None
    if kisili and (kisili[2].lower() in _YARATIKLAR | {"devil", "angel", "demon", "witch", "skeleton", "ghost"} or _insan(f"The {kisili[2]}.")) and not re.search(rf"\b{kisili[2]}\b", f"{sahneler[0][0]} {' '.join(yanlar)}", re.I):
        kilik = kisili[1].lower()
        if not yanlar and re.search(r"\b(?:man|king|boy|knight|soldier|sailor|wizard|clown|prince|grandfather)\b", kilik) and re.match(r"(?:An?|The)\s+[^.]*\b(?:woman|girl|lady|grandmother)\b", sahneler[0][0], re.I):
            for c in sahneler[1:]:
                for k, x in enumerate(c if not re.search(rf"\b{re.escape(bas)}\b|\b{re.escape(kilik)}\b", " ".join(y for y in c if y not in ortak and y != tarif), re.I) else []):
                    if x not in ortak and x != tarif and re.search(r"\b[a-z]+s\s+him\b", x):
                        c[k] = re.sub(r"\b([a-z]+s)\s+him\b", rf"\1 the {ad}", x, count=1)
                        if tarif not in c:
                            c.insert(k, tarif)
                        break

    def parcasi(x: str) -> re.Match | None:
        x = re.sub(r"\b((?:at|in|on|over|to|toward|towards|from|near)\s+the\s+)bow\b", r"\1baş", x) if re.search(r"\b(?:\w*boat|ship|gondola|canoe|raft|deck)\b", metin, re.I) else x          # "The rat sits at the bow": kemanın yayı değil
        hepsi = re.finditer(r"\b(?:the|an?|one|his|her)\s+(?:(?:hollow|broken|cracked|last|first|front|back|old|worn|wooden|secret|inner|inside|"
                      rf"torn|loose|left|right|missing|new|folded|loose|golden|iron|steel|rusty|metal|sharp|second|third|fourth|tiny|green|red|blue|white|black|yellow|brown|silver|silk|leather|burned|burnt|charred|blackened|singed)\s+)?(?:{parca})\b(?!\s+(?:of|tier|layer|shelf|drawer|floor|step|half)\b|['’-])", x, re.I)
        # "The mayor points at the road with his stick" (kuklacı, 1 Ocak): reisin bastonu kuklanın çubuğu değildir
        m = next((m for m in hepsi if not (re.fullmatch(r"puppet|marionette|trap|snare", bas) and re.match(r"(?:his|her)\b|an?\s+(?:\w+\s+)?sticks?\b", m[0], re.I))), None)
        # "The scribe writes beside the print on the scroll. The widow ties it with the red ribbon" (uydurma film, 2 Ocak): bağlanan eşya zaten "it" diye geçiyor
        # "all three of them whole in the frame" (gardaki büyükanne, 2 Ocak): fotoğrafın çerçevesi değil, çekimin karesidir
        if m and re.fullmatch(r"the\s+frame", m[0], re.I) and re.search(r"\b(?:in|into|inside|within|of|from|through|leaves?|enters?|fills?)\s+$", x[:m.start()], re.I):
            return None
        if m and re.search(r"\b(?:ribbon|string|cord|strap|chain)$", m[0], re.I) and re.search(r"\bwith\s+$", x[:m.start()], re.I):
            return None
        # "She fills the last glass jar, screws the lid shut" (pekmez kazanı, 2 Ocak): kapak kavanozundur
        if m and re.search(r"\b(?:lid|cork|cap|handle|strap|clasp|key)$", m[0], re.I) and any(y.lower() not in tarif.lower() for y in re.findall(
                r"\b(jar|bottle|pot|box|barrel|tin|can|chest|crate|trunk|kettle|teapot|basket|suitcase|bag|cup|mug|pan|flask|thermos|case|door|drawer)s?\b", x[:m.start()], re.I)):
            return None
        return None if m and re.match(r"(?:his|her)\s+(?:\w+\s+)?(?:neck|hands)\b", m[0], re.I) else m

    def elde_kalan(no: int, i: int, andi: bool) -> tuple[int, re.Match] | None:
        """Önceki sahnede ele alınan eşyayı kaldıran ya da indiren cümle; araya ele alınan başka bir şey girdiyse None."""
        eline = rf"\b(?:{_ELE_ALIR})\s+(?:(?:him|her|it)\s+)?(?:the|his|her)\s+(?:[\w-]+\s+){{0,2}}?{re.escape(bas)}\b"
        for k in range(i, len(sahneler[no])):
            x = sahneler[no][k]
            if x in ortak:
                continue
            m = re.search(r"\b(?:holds|lifts|raises|lowers|puts|sets)\s+(it)\s+(?:up|down|high|higher|again|back\s+up|above|toward|towards)\b", x, re.I)
            if m and re.match(r"(?:he|she)\b", x, re.I) and not re.search(r"\b(?:the|an?)\s+\w+", x[:m.start()], re.I):
                onceler = [y for y in sahneler[no - 1] if y not in ortak and y != tarif] if andi else [y for c in sahneler[:no] for y in c if y != tarif] if re.search(r"\bagain\b", x[m.start():], re.I) else []
                return (k, m) if any(re.search(eline, y, re.I) for y in onceler) else None
            if re.search(rf"\b(?:{_ELE_ALIR}|finds|pulls\s+out|buys|catches)\s+(?:(?:him|her)\s+)?(?:the|an?|his|her|one|another)\s+\w+", x, re.I):
                return None
        return None

    sirtta, konusu_esya, tarifinde = False, False, set(re.findall(r"[a-z]+", tarif.lower()))
    # "He sweeps yellow leaves into a pile" (çöpçü, 1 Ocak): süpürge ilk sahnede de elindedir, sonradan bulunan ya da verilen alet değilse
    edinilir = re.search(rf"\b(?:finds?|discovers?|gets|receives|buys|pulls\s+out|gives|hands|steals|brings|unwraps|wins|borrows)\b[^.|]*\b{re.escape(bas)}\b", metin.replace(tarif, ""), re.I)
    for no, c in enumerate(sahneler):
        # bir önceki sahnede en son anılan şey bu eşya mı: "His father sharpens a knife. He nods at the bucket. ||| The boy clutches it to his chest"
        konusu_esya = False
        # "The postman drops all his letters. ||| He picks it up and gives it to her" (küçük cadı, kurbağa ve süpürge, 1 Ocak): kurbağa önceki sahnede yoksa "it" odur diye susulmaz
        hayvanli = hayvanli_film and (not no or any(re.match(rf"(?:Second|Third)\s+character:[^.|]*\b{_HAYVANIN_HALI}\b", x, re.I) for x in sahneler[no - 1]))
        sirtta = bool(no) and (sirtta or any(re.search(rf"\b(?:straps|ties|buckles|puts|fastens|hangs|slings|clips)\s+(?:on\s+)?the\s+(?:[\w-]+\s+)?{re.escape(bas)}\b(?:\s+(?:to|on|onto|over)\s+(?:his|her)\s+(?:back|shoulders)|\s+on\b)|"
                                                      rf"\bputs\s+on\s+the\s+(?:[\w-]+\s+)?{re.escape(bas)}\b", x, re.I) for x in sahneler[no - 1]))
        for x in reversed([y for y in sahneler[no - 1] if y not in ortak and y != tarif and not re.match(r"(?:Second|Third)\s+character:", y)] if no else []):
            if re.search(rf"\b{re.escape(bas)}\b", x, re.I) or _adaylar(x):
                # "He fits the last bar into the crib. It rocks without a sound" (beşik, 1 Ocak): konu takılan çubuk değil beşiktir
                konusu_esya = not [y for y in _adaylar(x) if y != bas and y not in tarifinde and not (parca and re.fullmatch(parca, y))] or bool(re.search(
                    rf"\b(?:fits|screws|nails|glues|sews|fastens|attaches|hammers|ties|fixes|slides|drives|presses|clips|sets)\s+(?:it|(?:the|an?|his|her|one)\s+[^.,;]{{1,30}}?)\s+(?:into|onto|to|on|in)\s+(?:the|his|"
                    rf"her)\s+(?:[\w-]+\s+)?{re.escape(bas)}\b", x, re.I)) or bool(re.fullmatch(
                        r"rabbit|bunny|teddy|bear|doll|puppet|marionette|toy|robot|snowman|scarecrow|statue|mannequin", bas) and re.search(rf"\b(?:puts|places|ties|hangs|wraps|sets|lays)\s+[^.,;]{{1,30}}?\s+(?:on|onto|around|over)\s+"
                                                               rf"the\s+(?:[\w-]+\s+)?{re.escape(bas)}\b", x, re.I))          # "She puts a tiny mask on the rabbit too" (cerrah, 1 Ocak)
                break
        i = next((i for i, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)), None)
        if i is None:
            continue
        ilk_yer = i
        if i + 1 < len(c) and c[i + 1] not in ortak and _YERI_KURAR.fullmatch(c[i]) and not (parca and parcasi(c[i])):
            i += 1
        if kilik and not hayvanli and not re.search(rf"\b{re.escape(bas)}\b", " ".join(c[ilk_yer:]), re.I):
            for k in range(i, len(c)):
                c[k] = c[k] if c[k] in ortak else re.sub(rf"\b(the)\s+({re.escape(kilik)})\b(?!\s+{re.escape(bas)})", rf"\1 \2 {bas}", c[k], count=1, flags=re.I)
            if tarif not in c and re.search(rf"\b{re.escape(kilik)}\s+{re.escape(bas)}\b", " ".join(c[i:]), re.I):
                c.insert(ilk_yer, tarif)
                i, ilk_yer = i + 1, ilk_yer + 1
        elif kilik and kisili and not hayvanli and not _insan(f"The {kilik}.") and tarif in c:          # "He carves a last curl off the chin of the puppet. The devil grins up at him" (kukla oymacısı, 2 Ocak)
            for k in range(i, len(c)):
                c[k] = c[k] if c[k] in ortak or c[k] == tarif else re.sub(rf"\b(the)\s+{re.escape(kilik)}\b(?!\s+{re.escape(bas)})", rf"\1 {ad}", c[k], flags=re.I)
        if takma and not re.search(rf"\b{re.escape(bas)}\b", " ".join(c[ilk_yer:]), re.I):
            for k in range(i, len(c)):
                c[k] = c[k] if c[k] in ortak else re.sub(rf"\b(the)\s+{re.escape(takma)}\b(?!\s+truck)", rf"\1 {ad}", c[k], count=1, flags=re.I)
            if tarif not in c and re.search(rf"\b{re.escape(bas)}\b", " ".join(c[ilk_yer:]), re.I):
                c.insert(ilk_yer, tarif)
                i, ilk_yer = i + 1, ilk_yer + 1
        if icindeki and tarif not in c and no and any(x not in ortak and re.search(rf"\bthe\s+(?:{icindeki})\b(?!\s+(?:seller|shop|oven|maker|stall))", x, re.I) for x in c[i:]):
            c.insert(ilk_yer, tarif)
            i, ilk_yer, onceki, son_olay, gecti, arada = i + 1, ilk_yer + 1, True, c[i + 1], True, []
            continue
        for kalip, neler in _ES_ESYA:          # "Tears fall on the paper" (mektup), "She cuts the last thread" (dikilen ceket): eşya o sahnede çizilmiyordu
            # "a small metal letter shaped like a leaf" (Mainz'da basımevi, 255. tur): soyulan kâğıt dizgi harfi değildir
            if re.fullmatch(neler, bas) and not (kalip.startswith("paper") and re.search(r"\b(?:metal|lead|brass|iron|wooden|bronze|copper|stone|tin|neon)\b", tarif, re.I)) and not re.search(rf"\b{re.escape(bas)}\b", " ".join(c[i:]), re.I) and (gecti or kalip.startswith(("sleeve", "sole"))) and (ikisi := next(((k, m) for k in (
                    [i] if kalip.startswith("paper") else range(i, len(c))) if c[k] not in ortak and (m := re.search(
                    rf"\bthe\s+((?:(?:last|first|second|third|other|missing|torn|loose|left|right|new|heavy|folded|old)\s+)?)({kalip})\b(?!\s+off?\b|['’-])", c[k], re.I))), None)):
                k, m = ikisi
                if k > i and re.match(r"thread|stitch|cloth|fabric", m[2], re.I):          # "She bites the thread off"
                    break
                # "She measures the air. She cuts the second sleeve out of her own curtain" (terzi, 1 Ocak)
                c[k] = f"{c[k][:m.start(2)]}{ad}{c[k][m.end():]}" if kalip.startswith(("paper", "parchment", "picture", "painting")) else f"{c[k][:m.end()]} of the {ad}{c[k][m.end():]}"
                if tarif not in c:
                    c.insert(ilk_yer, tarif)
                    i, ilk_yer = i + 1, ilk_yer + 1
        # "the heart, a small red heart-shaped toy. ... She finds the toy on the bench": eşya tarifindeki adıyla anılınca sahneye gelmiyordu
        if tanimi and "already broken in two" not in c[i] and not re.search(rf"\b{re.escape(bas)}\b", c[i], re.I) and (m := re.search(rf"\bthe\s+((?:little|small|old|tiny|same|"
                                                            rf"broken)\s+)?{re.escape(tanimi[1])}\b(?!\s+of\b|['’-])", c[i], re.I)):
            c[i] = f"{c[i][:m.start() + 3]} {tanimi[0]}{c[i][m.end():]}"
            if tarif not in c:
                c.insert(ilk_yer, tarif)
                i += 1
            onceki, son_olay, gecti, arada = True, c[i], True, []
            continue
        # "She slips one foot into the shoe" (kunduracı ve dansçı, 1 Ocak): çiftin teki anılınca kırmızı pabuçlar karede yoktu
        if cokca and tarif not in c and re.fullmatch(r"(?:\w*shoes|\w*boots|gloves|mittens|slippers|sandals|skates|socks|skis|earrings)", bas) and any(
                x not in ortak and re.search(rf"\b(?:the|one|other|his|her|left|right|each)\s+{bas[:-1]}\b(?!\s+(?:store|shop|box|maker|lace|rack)|['’-])", x, re.I) for x in c[i:]):
            c.insert(ilk_yer, tarif)
            onceki, son_olay, gecti, arada = True, c[i + 1], True, []
            continue
        # "A third leaf has opened, no bigger than a fingernail" (uzay gemisindeki fidan, 2 Ocak): yaprak saksıdakinindir, fidan o sahnede çizilmiyordu
        if re.fullmatch(r"plant|seedling|sapling|flower|rose|tulip|sunflower|orchid|sprout|cactus|daisy|lily|bonsai", bas) and no and (tarif in c or tarif in sahneler[no - 1]) and not re.search(
                rf"\b{re.escape(bas)}\b|\b(?:trees?|bush|forest)\b", " ".join(c[ilk_yer:]), re.I) and (yaprak := next(((k, m) for k in range(i, len(c)) if c[k] not in ortak and (
                    m := re.search(r"\b(?:an?|the|one|another|its)\s+(?:[a-z]+\s+){0,2}?(?:leaf|bud|petal|sprout|shoot|blossom|stem" + (r"|branch|twig|trunk" if bas in ("bonsai", "sapling") else "") + r")\b(?!\s+(?:of|on|in)\b|['’-])", c[k], re.I))), None)):
            k, m = yaprak
            c[k] = f"{c[k][:m.end()]} of the {ad}{c[k][m.end():]}"
            onceki, son_olay, gecti, arada = True, c[k], True, []
            if tarif not in c:
                c.insert(ilk_yer, tarif)
            continue
        if re.search(rf"\b{re.escape(bas)}\b", " ".join(c[ilk_yer:]), re.I):
            arada = []
            kirigi, onceki, son_olay = kirigi | {x.lower() for x in _KIRIGI.findall(c[i])}, True, c[i]
            gecti = True
            continue
        andi, onceki, olayi = onceki, False, son_olay
        # "She lifts it onto a stool and puts its broom hand on the red ball" (temizlik robotu ve oyun kolu, 2 Ocak): eli olan "it" eşya değil robottur
        eli_olan = not kilik and re.search(r"\bit\b[^.]*\bits\s+(?:[\w-]+\s+){0,2}?(?:hands?|arms?|fingers?|eyes?|face|screen|shoulders?|paws?)\b", c[i], re.I) and not re.fullmatch(
                r"rabbit|bunny|teddy|bear|doll|puppet|marionette|toy|robot|snowman|scarecrow|statue|mannequin|clock|watch|phone|tablet|camera|laptop|computer", bas)
        if eli_olan:
            andi = konusu_esya = False
        m = _KIRIGI_ONARIR.search(c[i])
        if m and m[1].lower() in kirigi:
            c[i] = f"{c[i][:m.end()]} in the {ad}{c[i][m.end():]}"
        elif bas in _BINEK_ESYASI and not any(x.startswith("Elsewhere") for x in c) and (m := _BINIP_GIDER.match(c[i])) and (m[1].lower() in ('he', 'she') or m[1].split()[-1].lower() in c[0].lower()) \
                and not _BASKA_BINEK.search(c[i][m.end():]):
            son = re.search(r"(?:,|\s+(?:and|as|while|until|with|through|when)\b|[.!?]$)", c[i][m.end():])
            yer = m.end() + son.start() if son else len(c[i])
            c[i] = f"{c[i][:yer]} {_BINEK_ESYASI[bas]} the {ad}{c[i][yer:]}"
        elif gecti and not any(x.startswith("Elsewhere") for x in c) and (bin := next(((k, m, edat) for neler, edat, isi in (*_ARACI, *(() if kuslu else _ARACI_COGUL))
                                                                                       if re.fullmatch(neler, bas) for k in range(i, len(c)) if c[k] not in ortak and (
                m := isi.match(c[k])) and (m[1].lower() in ("he", "she", "they") or m[1].split()[-1].lower() in c[0].lower()) and not _BASKA_BINEK.search(re.sub(r"\b(?:away|off|back)\b", "", c[k][m.end():]))), None)):
            k, m, edat = bin
            son = re.search(r"(?:,|\s+(?:and|as|while|until|with|when)\b|[.!?]$)", c[k][m.end():])
            yer = m.end() + son.start() if son else len(c[k])
            c[k] = f"{c[k][:yer]} {edat} the {ad}{c[k][yer:]}"
        elif parca and (k := next((k for k in range(i, i + 1 if bas != "kite" and re.search(r"\bit\b", c[i], re.I) else len(c)) if c[k] not in ortak and (andi or bas in ("trap", "snare") and re.search(r"\bjaws\b", c[k]) or parca == "top|"
                                                            r"crust" and not edinilir and re.search(r"\bslash", c[k]) or gecti and re.search(r"\b(?:pages?|headline|shutter|"
                                                            r"jaws|crook|shaft|rim|strings?|spine|binding|sheets|propeller|cockpit|hilt|handlebars?|crown|(?:hour|minute|second)\s+hand|hands\s+(?:slowly\s+|suddenly\s+)?(?:begin|start|"
                                                            r"stop|move|turn|tick|jump|spin|point|stand|freeze|"
                                                            r"creep|race))\b", c[k], re.I)) and parcasi(c[k])), None)) is not None:
            m = parcasi(c[k])          # sahnenin sonraki cümlesinde de: "He does not shout. He closes the small fingers around the handle" (kılıç, 1 Ocak)
            c[k] = f"{c[k][:m.end()]} of the {ad}{c[k][m.end():]}"
        # "The lion tamer cracks the whip. ||| He throws it on the ground" (1 Ocak): yere atılan aslan değil kamçıdır
        elif andi and (m := re.match(r"(?:he|she|the\s+(?:[\w-]+\s+){0,2}?[\w-]+)\s+(?:\w+ly\s+)?(?:throws|flings|hurls|slams|tosses)\s+(it)\s+(?:on|onto|to|against|down|away|across|at|into)\b", c[i], re.I)):
            c[i] = f"{c[i][:m.start(1)]}the {ad}{c[i][m.end(1):]}"
        # "The robot catches it first. ||| The robot turns it over and over" (uzaydaki fotoğraf, 1 Ocak): çevrilen robotun kendisi olamaz
        elif andi and len(yanlar) == 1 and (m := re.match(rf"the\s+(?:[\w-]+\s+)?{re.escape(next(iter(yanlar.values())))}\s+(?:\w+ly\s+)?(?!(?:finds|knows|likes|loves|feels|makes|"
                                                          rf"takes)\b)[a-z]+s\s+(it)\b(?!\s+(?:is|was|all)\b)", c[i], re.I)):
            c[i] = f"{c[i][:m.start(1)]}the {ad}{c[i][m.end(1):]}"
        # "She throws herself between them. It snaps shut" (kurt ve kapan), "It comes off with a jerk" (kovaya başı sıkışan tilki, 1 Ocak)
        elif re.fullmatch(r"trap|snare|box|book|locket|suitcase|chest|trunk|case|gate|umbrella|bucket|helmet|mask|ring|boot|shoe|lid|hat|jar|glove|crown|"
                          r"pot", bas) and (ikisi := next(((k, m) for k in range(i, len(c)) if c[k] not in ortak and (
                m := re.match(r"(?:[^,.]{0,30},\s+)?\b(it)\s+(?:\w+ly\s+)?(?:(?:snaps|clicks|springs|slams|bangs)\s+(?:shut|closed|open)|(?:comes|slips|pops|flies|slides)\s+off(?!\s+(?:the|his|her|its)\b))\b", c[k], re.I))), None)) and (
                andi or gecti and not any(_adaylar(x) for x in c[i:ikisi[0]] if x not in ortak)):
            k, m = ikisi
            c[k] = f"{c[k][:m.start(1)]}{'the' if m.start(1) else 'The'} {ad}{c[k][m.end(1):]}"
        # "The girl takes off her hat and puts it on its head. It gets up" (kukla şövalye, 1 Ocak): şapka giydirilen kukladır
        elif andi and not hayvanli and re.fullmatch(r"puppet|marionette|doll|statue|scarecrow|snowman|robot|mannequin|figurine|toy|bear|dummy|skeleton", bas) and (m := re.search(
                r"\bits(?=\s+(?:[\w-]+\s+)?(?:head|neck|shoulders?|hands?|arms?|face|eyes?|lap|nose|mouth|chest|cheeks?|feet|legs?)\b)", c[i], re.I)):
            c[i] = f"{c[i][:m.start()]}{'the' if m.start() else 'The'} {ad}'s{c[i][m.end():]}"
        # "She cuts a thin slice from a cork and glues it on" (kısa ayaklı iskemle, 1 Ocak): yapıştırılan parçanın altındaki eşya karede yoktu
        elif gecti and kahraman_insan and (ikisi := next(((k, m) for k in range(i, len(c)) if c[k] not in ortak and (m := re.match(
                r"(?:he|she)\s+[^.]*?\b(?:the|an?|one|another)\s+\w+[^.]*?\band\s+(?:\w+ly\s+)?(?:glues|sews|nails|screws|sticks|clips|pins|hammers)\s+it\s+(on)(?=\s*[.,;]|\s+(?:and|with|while)\b)", c[k], re.I))), None)):
            k, m = ikisi
            c[k] = f"{c[k][:m.start(1)]}onto the {ad}{c[k][m.end(1):]}"
        elif gecti and bas == "piano" and (ikisi := next(((k, m) for k in range(i, len(c)) if c[k] not in ortak and (m := re.search(
                r"\b(?:strikes|presses|hits|plays|touches|pushes)\s+(?:a|one|the|another|two|some)\s+(?:(?:black|white|single|high|low|last|first|wrong)\s+)?keys?\b(?!\s+of\b)", c[k], re.I))), None)):
            k, m = ikisi          # "He strikes a key and listens" (akortçu, 1 Ocak)
            c[k] = f"{c[k][:m.end()]} of the {ad}{c[k][m.end():]}"
        elif gecti and re.fullmatch(r"bicycle|bike|tricycle|rickshaw|tram|trolley|streetcar|sleigh", bas) and (m := re.search(r"\brings\s+the\s+bell\b(?!\s+(?:of|on|at)\b)", c[i], re.I)):
            c[i] = f"{c[i][:m.end()]} of the {ad}{c[i][m.end():]}"
        # "She draws a bend of the river" (haritacı, 1 Ocak): çizilen harita karede yoktu
        elif (gecti or not no and not edinilir) and (ikisi := next(((k, m) for k in range(i, len(c)) if c[k] not in ortak and (m := (_HARITAYA if bas in ("map", "chart") else _KAGIDA).match(c[k]))), None) if re.fullmatch(
                r"map|chart|sketchbook|notebook|diary|journal|canvas|scroll", bas) else None):
            k, m = ikisi
            c[k] = f"{c[k][:m.end()]} {'on' if bas in ('map', 'chart', 'canvas', 'scroll') else 'in'} the {ad}{c[k][m.end():]}"
        # "In the evening it is empty" (simit sepeti, 1 Ocak)
        elif andi and re.fullmatch(r"basket|jug|bucket|bottle|box|jar|pot|bowl|sack|bag|cart|cup|tray|barrel|chest|kettle|pail", bas) and (m := re.match(
                r"(?:[^,.]{0,30}?\s+)?\b(it)\s+(?:is|stands|lies)\s+(?:\w+ly\s+|already\s+|almost\s+|half\s+)?(?:empty|full)\b", c[i], re.I)):
            c[i] = f"{c[i][:m.start(1)]}{'the' if m.start(1) else 'The'} {ad}{c[i][m.end(1):]}"
        # "A bride runs over the bridge. It flies behind her like a white bird" (dantelci, 1 Ocak): uçuşan duvak gelinin başındadır
        elif gecti and re.fullmatch(r"veil|scarf|cape|cloak|ribbon|flag|kite|shawl|train|coat|gown|dress", bas) and (ikisi := next(((k, m) for k in range(i, len(c)) if c[k] not in ortak and (m := re.match(
                r"(It)\s+(?:\w+ly\s+)?(?:flies|flutters|trails|streams|floats|billows|waves|glides)\s+(?:behind|after|over|around|above)\s+(?:him|her)\b", c[k]))), None)):
            k, m = ikisi
            c[k] = f"The {ad}{c[k][m.end(1):]}"
        # "She shakes it and it shoots away without her" (küçük cadı, 1 Ocak): silkelenen kurbağa değil süpürgedir
        # "He holds a bundle against his chest. ||| She unwraps it" (Viking nine, 1 Ocak): açılan kapı değil çıkındır
        elif andi and re.search(r"\bunwraps\s+it\b", c[i], re.I) and olayi and (son := [y for y in _adaylar(re.sub(
                r"\b(?:against|under|around|on|over|in|to)\s+(?:his|her)\s+(?:\w+\s+)?\w+", "", re.split(r"(?<=[.!?])\s+", " ".join(x for x in sahneler[no - 1] if x not in ortak and not KAMERA.search(x)))[-1])) if y != bas]):
            c[i] = re.sub(r"(\bunwraps\s+)it\b", rf"\1the {son[-1]}", c[i], count=1, flags=re.I)
            arada.append(c[i])
            continue
        elif andi and (m := re.match(r"(?:he|she)\s+(?:\w+ly\s+)?(?:shakes|winds|unlocks|polishes|lights|repairs|unfolds|unwraps|unrolls|sharpens)\s+(it)\b(?!\s+(?:off|awake)\b)", c[i], re.I)):
            c[i] = f"{c[i][:m.start(1)]}the {ad}{c[i][m.end(1):]}"
        # "The musician runs with the cello on his back. ||| It does not fit into the trunk" (taksici, 1 Ocak)
        elif andi and not hayvanli and (m := re.match(r"(?:now\s+)?(it)\s+(?:(?:does\s+not|doesn['’]t|barely|hardly|almost|finally|still|just)\s+)?fits?\b", c[i], re.I)):
            c[i] = f"{c[i][:m.start(1)]}{'the' if m.start(1) else 'The'} {ad}{c[i][m.end(1):]}"
        # "He dips the wick into the hot wax. ||| It grows thicker with every dip" (mumcu, 1 Ocak): büyüyen, parçası anılan ana eşyadır
        elif konusu_esya and not hayvanli and kahraman_insan and (m := re.match(r"(?:(?:Now|Then|Finally|(?:In|At|By|After)\s+[a-z ]{3,20}?),?\s+)?([Ii]t)\s+(?:\w+ly\s+)?(?:(?:sits|stands|lies|hangs|rests|leans|"
                                                            r"waits)\s+(?:in|on|against|by|next|between|under|over|straight|"
                                                            r"upright|firm|steady|outside|there)\b|"
                                                            r"grows|swells|shines|gleams|glows|cools|hardens|dries|rises|creaks|rocks|swings|spins|ticks|rattles|cracks|runs|rolls|chugs|starts|stops|moves|whistles|races|"
                                                            r"takes\s+shape|fits|smells|sparkles)\b", c[i])):
            c[i] = f"{c[i][:m.start(1)]}{'the' if m.start(1) else 'The'} {ad}{c[i][m.end(1):]}"
        elif gecti and (m := next((m for kalip, neler in _KENDI_ISI if re.fullmatch(rf"(?:{neler})s?", bas) and (m := re.search(rf"\b(?:{kalip})\s+(it)\b", c[i], re.I))), None)):
            c[i] = f"{c[i][:m.start(1)]}the {ad}{c[i][m.end(1):]}"
        # "The boy holds his breath. He winds it again" (kurmalı tren), "The three of them stand in the boat. They throw it out together" (ağ, 1 Ocak)
        elif gecti and (ikisi := next(((k, m) for kalip, neler in _KENDI_ISI[:-1] if re.fullmatch(rf"(?:{neler})s?", bas) for k in range(i + 1, len(c)) if c[k] not in ortak and (
                m := re.search(rf"\b(?:{kalip})\s+(it)\b", c[k], re.I)) and not any(
                    re.search(rf"\b(?:{_ELE_ALIR}|finds|picks)\s+(?:the|an?|his|her|one)\s+(?!breath|hands?\b|head|eyes|arms?\b|nose)\w+", x, re.I) if re.match(r"\(\?:(?:presses|throws)|"
                                                            r"winds", kalip) else _adaylar(x) for x in c[i:k] if x not in ortak)), None)):
            k, m = ikisi
            c[k] = f"{c[k][:m.start(1)]}the {ad}{c[k][m.end(1):]}"
        elif gecti and re.fullmatch(_KENDI_ISI[-1][1], bas) and (k := next((k for k in range(i + 1, len(c)) if c[k] not in ortak and re.search(rf"\b(?:{_KENDI_ISI[-1][0]})\s+it\b", c[k], re.I)), None)) is not None:
            c[k] = re.sub(rf"(\b(?:{_KENDI_ISI[-1][0]})\s+)it\b", rf"\1the {ad}", c[k], count=1, flags=re.I)          # "He brushes a thread from the shoulder. He buttons it up"
        # "He hands her the lantern. ||| The big lamp is dark. She holds it up" (fenercinin torunu), "She raises the camera. ||| ... ||| She lifts it again" (fotoğrafçı, 1 Ocak): eline aldığı eşya sonraki sahnede yazmıyordu
        elif gecti and not hayvanli and (eldeki := elde_kalan(no, i, andi)):
            k, m = eldeki
            c[k] = f"{c[k][:m.start(1)]}the {ad}{c[k][m.end(1):]}"
        # "The log rolls into the river. ||| He pushes from behind. They wedge it between two rocks" (kunduz ve su samuru, 1 Ocak): iki hayvanın birlikte sıkıştırdığı kütük karede yoktu
        elif andi and hayvanli and len(yanlar) == 1 and (ikisi := next(((k, m) for k in range(i, len(c)) if c[k] not in ortak and (m := re.match(
                r"they\s+(?:\w+ly\s+)?(?:wedge|push|pull|roll|drag|carry|lift|hold|open|break|build|hide|bury|fix|load|throw|turn)\s+(it)\b", c[k], re.I))), None)) and not any(
                _adaylar(x) for x in c[i:ikisi[0]] if x not in ortak):
            k, m = ikisi
            c[k] = f"{c[k][:m.start(1)]}the {ad}{c[k][m.end(1):]}"
        # "He brushes the varnish on in long strokes" (keman ustası, 1 Ocak): verniklenen keman karede yoktu
        elif gecti and (m := re.match(r"(?:he|she)\s+(?:\w+ly\s+)?(?:brushes|rubs|wipes|spreads|paints|applies|dabs|rolls)\s+(?:the|a|some|another)\s+(?:[\w-]+\s+)?(?:coat\s+of\s+)?(?:varnish|paint|lacquer|glue|oil|polish|wax|glaze)\s+on"
                                      r"(?=\s+(?:in|with)\b|\s*[.,;])", c[i], re.I)):
            c[i] = f"{c[i][:m.end()]}to the {ad}{c[i][m.end():]}"
        elif gecti and re.fullmatch(_CALGI, bas) and (m := _EZGI_CALAR.search(c[i])) and not re.search(rf"\b(?:{_CALGI}|piano|drums?|harmonica|radio|record|gramophone)\b", c[i], re.I):
            c[i] = f"{c[i][:m.end()]} on the {ad}{c[i][m.end():]}"
        elif andi and not hayvanli and (m := _ELINDEN_ALIR.match(c[i])):          # "He blows into the horn. A sheep stares at him. ||| The grandmother takes it from him" (1 Ocak)
            c[i] = f"{c[i][:m.start(1)]}the {ad}{c[i][m.end(1):]}"
        elif andi and (not hayvanli or re.search(rf"\b(?:steals|takes|grabs|drops|loses|throws|snatches|hides|knocks\s+over)\s+(?:the|his|her)\s+(?:[\w-]+\s+)?{re.escape(bas)}\b", olayi, re.I) and _GERI.search(c[i])) \
                and (m := not hayvanli and _ONU.match(c[i]) or _GERI.search(c[i]) or _ONU.match(c[i])):
            c[i] = f"{c[i][:m.start(m.lastindex)]}the {ad}{c[i][m.end(m.lastindex):]}"
        elif (gecti or not no and not edinilir) and (isi := next(((k, m) for k in range(i, len(c)) if c[k] not in ortak and not _BASKA_ALET.search(c[k]) for neler, fiil in (*_ALETIYLE, *(_ALETIYLE_ONU if k > i else ()))
                                     if re.fullmatch(neler, bas) and (m := fiil.match(c[k]))), None)):
            k, m = isi
            son = re.search(r",|\s+(?:so|and|as|while|until|then|because|for|before|to|in|into|with)\b|[.!?]$" if k > i else r",|\s+(?:so|and|as|while|until|then|because|for|before|to)\b|"
                                                            r"[.!?]$", c[k][m.end():])          # "He slices a tomato so thin that ..." -> "... with the knife so thin that ..."
            yer = m.end() + son.start() if son else len(c[k])
            c[k] = f"{c[k][:yer]} with the {ad}{c[k][yer:]}"
        # "She straps the wings to her back. ||| She jumps. The cloth cracks open" (mucit kız, 1 Ocak): uçarken kanatlar karede yoktu
        elif sirtta and re.fullmatch(_SIRTA_TAKILAN, bas) and (m := _HAVALANIR.match(c[i])):
            c[i] = f"{c[i][:m.end()]} with the {ad} on {'her' if m[1].lower() == 'she' else 'his'} back{c[i][m.end():]}"
        elif gecti and re.fullmatch(r"ropes?", bas) and (m := _IPLE_INER.match(c[i])) and not re.search(r"\b(?:ladder|stairs?|steps|tree)\b", c[i], re.I):
            c[i] = f"{c[i][:m.end()]} on the {ad}{c[i][m.end():]}"
        elif gecti and re.fullmatch(r"tie|necktie|scarf|ribbon|rope|shoelaces?|bow", bas) and (m := re.search(r"\b(?:ties|makes|tightens|undoes|finishes|loosens)\s+(?:an?|the)\s+(?:[\w-]+\s+)?knot\b(?!\s+(?:in|of|on|with)\b)", c[i], re.I)):
            c[i] = f"{c[i][:m.end()]} in the {ad}{c[i][m.end():]}"
        elif andi and (m := re.search(r"\b(?:starts|begins|tries)\s+(?:all\s+)?(?:over\s+)?again\b(?!\s+(?:to|on|with)\b)", c[i], re.I)) and not hayvanli:
            # "The novice tries again on the knife" (suşi çırağı, 1 Ocak): alet üstünde değil onunla çalışılır
            araci = "with" if re.search(r"\b(?:knife|chisel|brush|paintbrush|hammer|needle|saw|pen|pencil|quill|sword|axe|bow|spear|shovel|scissors|key|ladle|spoon|net|rod)$", ad, re.I) else "on"
            c[i] = f"{c[i][:m.end()]} {araci} the {ad}{c[i][m.end():]}"
        elif (andi or gecti and not any(
                not re.fullmatch(_ALET_ADI, y) and (cokca or not re.search(r"[^su]s$", y)) for x in arada for y in _adaylar(x))) and not hayvanli and not eli_olan and (m := _ONU_ISLER.match(re.sub(r"\bthem\b", "it  ", c[i]) if cokca else c[i])):
            k = next(k for k in (1, 2) if m[k])
            c[i] = f"{c[i][:m.start(k)]}the {ad}{c[i][m.end(k) + (2 if c[i][m.start(k):].lower().startswith('them') else 0):]}"
        elif gecti and re.fullmatch(r"teapot|kettle|jug|pitcher|carafe|thermos|coffeepot|samovar", bas) and (m := re.search(r"\bpours\b(?![^.]*\bfrom\b)(?:(?!\s+(?:and|as|while|until|then)\b)[^.,;!])*", c[i], re.I)):
            c[i] = f"{c[i][:m.end()]} from the {ad}{c[i][m.end():]}"
        elif gecti and re.fullmatch(_CALGI, bas) and (m := _YALIN_CALAR.search(c[i])):
            c[i] = f"{c[i][:m.end()]} the {ad}{c[i][m.end():]}"
        elif gecti and bas == "ball" and re.search(r"\bbasketball|\bhoop\b", metin, re.I) and (m := re.search(r"\bscores\b(?=\s*(?:[.,;!]|$))", c[i])):
            c[i] = f"{c[i][:m.start()]}throws the ball through the hoop{c[i][m.end():]}"
        elif andi and not hayvanli and kahraman_insan and konusu_esya and (ilk := _ilk_onu(c, i, ortak, kisiler)):
            n, m = ilk          # "He blows on it and puts it back", "He holds out his hand. The robot slowly gives it to him" (uydurma filmler, 1 Ocak)
            c[n] = f"{c[n][:m.start()]}the {ad}{c[n][m.end():]}"
        else:
            arada.append(c[i])
            continue
        onceki, arada = True, []
        if tarif not in c:
            c.insert(ilk_yer, tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_ELINDEN_ALIR = re.compile(r"(?:he|she|the\s+(?:[\w-]+\s+){0,2}?[\w-]+)\s+(?:\w+ly\s+)?(?:takes|snatches|grabs|pulls|steals|lifts|pries|yanks)\s+(it)\s+(?:back\s+|away\s+)?(?:from\s+(?:him|her)\b|out\s+of\s+(?:his|her)\s+"
                           r"(?:hands?|arms|grip|fingers)\b)", re.I)
_ALET_ADI = (r"hammers?|mallet|pliers|tongs|nails?|needles?|pins?|scissors|shears|knife|chisel|gouge|saw|brush|paintbrush|tweezers|screwdriver|wrench|file|rasp|sandpaper|glue|thread|awl|pencil|ruler|tape|"
             r"cloth|rag|sponge|drill|spatula|trowel|ladle|spoon|rolling\s+pin|comb|torch|lens|magnifier")


# "She slashes a cross into the dough. ||| She slides it into the stone oven", "... the glass swells. ||| He shapes it with wet paper" (uydurma el işi filmleri, 1 Ocak): ana eşya olmayan
# hamur ve cam o sahnede hiç yazmıyordu, her kare yalnız kendi metniyle çizilir
_ONU_YAPAR = re.compile(r"(?:(?:At|In|On|By|After|Then|Now|Finally)\b[^,.]{0,30},\s+)?(?:he|she)\s+(?:\w+ly\s+)?(?!(?:makes|likes|loves|knows|does|finds|feels|takes|gets|hears|sees|watches|believes|calls|leaves|"
                        r"keeps|has|is|was|needs|wants|says)\b)[a-z]+s\s+"
                        r"(?:(?:an?|the|one|another|some|his|her)\s+(?:(?!(?:and|that|who|which|to|of|for|at|as|so)\b)[\w-]+\s+){1,3}?(?:onto|on|into|over|around|from|off|across|against)\s+)?"          # "He squeezes a name onto it" (gemi aşçısının pastası, 2 Ocak)
                        r"(it)\b(?!\s+(?:is|was|all|to\s+(?:be|see|have))\b|['’])", re.I)
_ISIMLER = re.compile(r"\b(?:the|an?|his|her|some)\s+((?:(?!(?:and|of|as|in|on|at|to|with)\b)[\w-]+\s+){0,2}?)([a-z]+)\b(?=\s*(?:[.,;!]|$)|\s+(?:and|as|while|at|on|in|under|from|with|to|into|of|over|around|off|down|"
                      r"up|through|until|so|upside|inside|[a-z]+s)\b)", re.I)
_KONU_OLMAZ = re.compile(r"(?:\w*light|wind|rain|storm|sun|moon|music|silence|night|day|morning|evening|sky|room|smoke|steam|dust|time|sound|voice|song|thunder|lightning|crowd|water|sea|air|snow|floor|ground|wall|"
                         r"ceiling|table|workbench|bench|street|road|"
                         r"kitchen|workshop|window|shop|house|garden|fire|hands?|fingers?|eyes?|face|head|hair|heart|breath|arms?|shoulders?|knees?|feet|foot|lips?|cheeks?|forehead|sweat|tears?|smile|blood|world|"
                         r"moment|side|edge|top|bottom|end|corner|turn|time|while|inch|step|second|minute|hour|beat|"
                         r"cuts?|secret|reason|answer|question|story|mistake|problem|idea|truth|trouble|promise|luck|name|number|hundred|"          # "One of them has a secret. ||| He holds it up to the sky" (Semerkant'ta çini, 241. tur)
                         r"tip|rest|way|work|job|thumbs?|palms?|fists?|knuckles?|elbows?|wrists?|toes?|ankles?|nose|chin|ears?|mouth|beard|moustache|mustache|tongue)", re.I)          # "He hits his thumb with the hammer. ||| He hangs it on the hook": asılan parmak değildir


_GIYILIR = re.compile(r"(?:\w*coat|suit|jacket|dress|gown|\w*shirt|vest|cloak|cape|costume|kimono|uniform|sweater|robe|hat|cap|helmet|mask|crown|scarf|shawl|glasses|goggles|ring|necklace|bracelet|watch|glove|gloves|"
                      r"shoes?|boots?|apron|armou?r|wig|turban|veil|belt|backpack|ribbon|amulet|medal)", re.I)


_OKUNUR = r"letter|note|book|diary|journal|notebook|page|newspaper|paper|map|telegram|postcard|scroll|list|recipe|card|message|label|inscription|magazine|manuscript|parchment|contract|will|ticket|report|envelope|poem|tablet"


def akintidaki(metin: str) -> str:
    """"The puppy drifts past in the basin. ||| The current pulls it around the corner" (Hanoi'de sel, 2 Ocak): akıntının götürdüğü leğen de içindeki yavru da karede yoktu."""
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    tarif = next((x for c in sahneler for x in c if x.startswith("Key object:")), "")
    if not (m := re.match(r"Key object:\s+(the\s+[^,.]+),", tarif)) or not re.search(r"(?:basin|boat|raft|tub|crate|basket|box|barrel|cradle|canoe|rowboat|dinghy|log|plank|door|suitcase|trunk|float|lifebuoy|bucket)$", m[1]):
        return metin
    ad = m[1]
    for once, c in zip(sahneler, sahneler[1:]):
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        bu = olay and re.match(r"(The\s+(?:current|water|river|stream|wave|waves|flood|tide|sea|wind)\s+(?:\w+ly\s+)?(?:pulls?|carr(?:y|ies)|drags?|sweeps?|pushe?s?|takes?|drives?|spins?|turns?))\s+it\b", c[olay[0]])
        if not bu or re.search(rf"\b{re.escape(ad.split()[-1])}\b", " ".join(c[n] for n in olay), re.I):
            continue
        oncesi = " ".join(x for x in once if _olay_mi(x, ortak))
        icinde = next((a for a in yanlar if re.search(rf"\b{re.escape(a)}\b[^.]*\b(?:in|inside|on)\s+{re.escape(ad)}\b", oncesi, re.I)), "")
        if not re.search(rf"\b{re.escape(ad)}\b", oncesi, re.I):
            continue
        c[olay[0]] = f"{bu[1]} {ad}{f' with {icinde} in it' if icinde else ''}{c[olay[0]][bu.end():]}"
        if tarif not in c:
            c.insert(olay[0], tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


# "He walks out with the umbrella over his shoulder like a rifle. ||| He opens it" (230. tur): "He opens the rifle" yazılıyordu, benzetmedeki eşya sahnede yoktur
_BENZETME_SOZU = re.compile(r"\s+(?:like|as\s+[a-z]+\s+as)\s+(?:an?|the|two|his|her)\s+[^.,;]*", re.I)


def onu_adlandir(metin: str) -> str:
    """Önceki sahnenin konusu olan eşya bu sahnede yalnız "it" ise adıyla yazılır."""
    from otonom_denetci import _insan
    from otonom_kareler import _YIYECEK, INSANLAR, KAMERA, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    # "She carries it past the fence" (salyangoz kahramanlı film, 1 Ocak): "it" kahramanın kendisidir, lahana yaprağı yazılıyordu
    if len(sahneler) < 2 or not _insan(sahneler[0][0]) or re.search(rf"\b(?:Second|Third)\s+character:[^.|"
                                                            rf"]*\b{_HAYVANIN_HALI}\b", metin, re.I) or any(canli_hayvan(m[1]) for m in map(_YAN_TARIFI.match, (x for c in sahneler for x in c)) if m):
        return metin
    ortak = yinelenen(sahneler)
    esya = m[1].split()[-1].lower() if (m := re.search(r"Key object:\s+(?:the|an?|his|her)\s+([^,.!?|]+)", metin, re.I)) else ""
    yerler = [next((k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)), None) for c in sahneler]
    adlar = [[] if k is None else [(m[1], m[2].lower()) for m in _ISIMLER.finditer(_BENZETME_SOZU.sub("", c[k])) if not _KONU_OLMAZ.fullmatch(m[2]) and not _insan(f"The {m[2]}.") and not INSANLAR.search(f"the {m[2]}")] for c, k in zip(sahneler, yerler)]
    for i, (c, k) in enumerate(zip(sahneler, yerler)):
        # "The glass cracks at the foot. ||| The boy carries it through the workshop on his open palms" (Murano'daki çırak, 2 Ocak): işi yapan adıyla da anılabilir
        adiyla = re.match(r"The\s+((?:[a-z]+\s+)?[a-z]+)(?=\s+[a-z]+s\s+it\b)", c[k] if k is not None else "")
        if adiyla and not _insan(f"The {adiyla[1]}."):
            adiyla = None
        if not i or k is None or yerler[i - 1] is None or not (m := _ONU_YAPAR.match(c[k]) or adiyla and re.match(r"The\s+(?:[a-z]+\s+)?[a-z]+\s+(?:carries|lifts|raises|holds|hides|sets|places|hangs|drops|wraps|polishes|cleans)\s+(it)\b", c[k])):
            continue
        once, onceki = [[y for _, y in a] for a in adlar[:i]], _BENZETME_SOZU.sub("", sahneler[i - 1][yerler[i - 1]])
        ozne = re.search(r"(?:^|,\s+|\b(?:and|as|while|until)\s+)the\s+(?:[\w-]+\s+){0,2}?([a-z]+)\s+(?:\w+ly\s+)?[a-z]+s\b[^,]*$", onceki, re.I)
        # "Her knuckles push into the dough. ||| She shapes it into a ball" (fırıncı, 1 Ocak): yoğrulan hamur ikinci karede yoktu
        ozne = re.search(r"\b(?:push|press|dig|sink|plunge|work)(?:es|s)?\s+into\s+the\s+(?:[\w-]+\s+)?([a-z]+)\b", onceki, re.I) or ozne
        surekli = {y for y in once[-1] if sum(y in a for a in once) > 1}
        secim = ozne[1].lower() if ozne and ozne[1].lower() in once[-1] else next(iter(surekli)) if len(surekli) == 1 else (tek := {y for y in _adaylar(onceki) if y in once[-1]}) and len(tek) == 1 and next(iter(tek)) or ""
        # "A drop of clear glue falls on the line. ||| She sews it onto a small child's coat" (düğme ustası, 2 Ocak): dikilen çatlağın çizgisi değil düğmedir
        # "She pours in the water and a spoon of white flakes. ||| She warms it between her palms" (kar küresi, 2 Ocak): ısıtılan kaşık değil küredir
        olcek = re.fullmatch(r"spoon|spoonful|ladle|handful|pinch|scoop|dash|splash|sip|gulp", secim) and re.search(rf"\b{secim}\s+of\s+(?!the\b|his\b|her\b)", onceki, re.I)
        if olcek and not esya:
            continue
        if esya and (olcek or re.fullmatch(r"line|crack|scratch|stain|mark|spot|dent|seam|tear|hole|edge|groove|gap|drop|dust|glue|light|shadow|knot|stitch|thread|fold|hem|fringe|tassel", secim)):
            secim = esya if not re.search(rf"\b{re.escape(esya)}\b", c[k], re.I) else ""
            # "She unties the first knot ... ||| She throws it over the line" (boyacının şalı, 2 Ocak): şal olayda hiç adıyla geçmedi, tarifi önceki sahnede
            if not secim or not any(x.startswith("Key object:") for x in sahneler[i - 1]) and not any(re.search(rf"\b{re.escape(esya)}\b", x, re.I) for y in sahneler[:i] for x in y if x not in ortak and not x.startswith("Key object:")):
                continue
            c[k] = f"{c[k][:m.start(1)]}the {esya}{c[k][m.end(1):]}"
            tarif = next((x for y in sahneler for x in y if x.startswith("Key object:")), "")
            if tarif and tarif not in c:
                c.insert(k, tarif)
                yerler[i] += 1
            continue
        # "He hits his thumb with the hammer. He looks at the roof of the birdhouse. ||| He hangs it on the hook" (kuş evi, 2 Ocak): önceki sahnede parmak ve aletten başka anılan tek şey ana eşya
        if (not secim or re.fullmatch(_ALET_ADI, secim)) and esya and re.search(rf"\b{re.escape(esya)}\b", oncesi := " ".join(x for x in sahneler[i - 1] if x not in ortak and not KAMERA.search(x) and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)), re.I) and not [
                y for _, y in _ISIMLER.findall(re.sub(rf"\bthe\s+(?:[\w-]+\s+)?[\w-]+\s+of\s+(?=the\s+(?:[\w-]+\s+)?{re.escape(esya)}\b)", "", oncesi, flags=re.I)) if y.lower() != esya and not _KONU_OLMAZ.fullmatch(y) and not re.fullmatch(rf"{_ALET_ADI}|hole|crack|scratch|stain|tear|dent|line|crease|bubble|above|below|once|twice|again|across|behind|beside", y, re.I)]:          # "A hole opens. He closes it ... ||| He lays it over the cushion" (tandırcı, 2 Ocak)
            secim = esya
            adlar[i - 1].append(("", esya))
        if not secim or re.search(rf"\b{re.escape(secim)}\b", c[k], re.I):
            continue
        # "The gladiator fills the whole counter. ||| He eats it slowly" (Pompeii'deki fırıncının kızı, 1 Ocak): yenen tezgâh değil, koparılan ekmektir
        if re.search(r"\b(?:eats|bites|chews|swallows|nibbles|tastes|devours|drinks|sips)\s+(?:into\s+)?it\b", c[k], re.I) and not re.fullmatch(rf"{_YIYECEK}|water|milk|tea|coffee|juice|wine", secim, re.I):
            if esya and re.fullmatch(_YIYECEK, esya, re.I):
                parca = re.search(r"\b(?:breaks\s+off|cuts|slices|tears\s+off|hands|gives|holds\s+out|offers)\b[^.]*?\b(piece|slice|half|chunk)\b", " ".join(sahneler[i - 1]), re.I)
                c[k] = f"{c[k][:m.start(1)]}the {f'{parca[1].lower()} of the ' if parca else ''}{esya}{c[k][m.end(1):]}"
            continue
        # "Inside, folded small, is a letter. ||| He reads it once" (radyo tamircisi, 2 Ocak): okunan radyo değil mektuptur
        if re.search(r"\b(?:reads|rereads|unfolds|folds|signs)\s+it\b", c[k], re.I) and not re.fullmatch(_OKUNUR, secim, re.I):
            if okunur := [y for x in sahneler[i - 1] if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:", x, re.I) for y in re.findall(rf"\b(?:an?|the|his|her)\s+(?:[\w-]+\s+)?({_OKUNUR})\b", x, re.I)]:
                c[k] = f"{c[k][:m.start(1)]}the {okunur[-1].lower()}{c[k][m.end(1):]}"
            continue
        # "He holds a button against the hole. ||| He gives it a push. It rattles across the workbench" (oyuncakçı, 2 Ocak): itilince giden düğme değil trendir
        if re.search(r"\bgives\s+it\s+(?:a|one)\s+(?:\w+\s+)?(?:push|shove|nudge)\b", c[k], re.I) and not re.fullmatch(r"cart|wagon|car|train|boat|sled|ball|wheel|barrel|swing|door|bicycle|bike|stroller|cradle|raft|canoe|truck|top|toy", secim, re.I):
            continue
        if esya and re.fullmatch(_ALET_ADI, secim):          # "The hammer comes down three times. ||| She places it in the window" (kunduracı, 1 Ocak): vitrine konan pabuçtur, çekiç yazılıyordu
            continue
        if re.search(r"\b(?:puts|pulls|tries|slips)\s+it\s+on\b(?!\s+(?:the|an?|his|her|top)\b)", c[k], re.I) and not _GIYILIR.fullmatch(secim):
            continue          # "He brushes a thread from the shoulder. ||| He puts it on": giyilen iplik değildir (terzi, 1 Ocak)
        sifat = next(s for a in adlar[:i] for s, y in a if y == secim)
        c[k] = f"{c[k][:m.start(1)]}the {sifat}{secim}{c[k][m.end(1):]}"
        adlar[i].append((sifat, secim))
        if secim == esya and not any(x.startswith("Key object:") for x in c) and (tarif := next((x for y in sahneler for x in y if x.startswith("Key object:")), "")):          # adı yazılan ana eşyanın tarifi de gelir
            c.insert(k, tarif)
            yerler[i] += 1
    return " ||| ".join(" ".join(c) for c in sahneler)


_PEDAL = re.compile(r"(?P<once>(?:^|(?<=[.!?|]\s))(?:(?:the\s+(?:[\w-]+\s+){0,2}?[\w-]+)|he|she)\s+(?:\w+ly\s+)?pedals)(?=\s*[.,;]|\s+(?:against|through|along|down|up|past|across|over|into|home|away|as|and|while|faster|slowly|hard|with|"
                    r"on|in|to|towards?|for|until|between|under|after|beside)\b)", re.I)


def bisikletli(metin: str) -> str:
    """"He pedals against the wind" (kurye, uydurma film, 1 Ocak): bisikletin adı filmin hiçbir yerinde geçmiyordu, adam boş sokakta yürüyordu."""
    if not _PEDAL.search(metin) or re.search(r"\b(?:\w*bicycles?|\w*bikes?|cycle|tricycle|unicycle|pedal\s?boat|tandem|velocipede|rickshaw|pedal\s?car|piano|organ|loom|sewing|machine|generator|wheel)\b", metin, re.I):
        return metin
    return _PEDAL.sub(lambda m: f"{m['once']} {'her' if re.search(r'^(?:she|the (?:[a-z-]+ )?(?:girl|woman|mother|daughter|sister))', m['once'], re.I) else 'his'} bicycle", metin)


def piyanolu(metin: str) -> str:
    """"A string snaps", "He sits down, plays a chord" (piyano akortçusu, uydurma film, 1 Ocak): piyano yalnız ilk sahnede anılıyordu, telin ve çalınan şeyin ne olduğu yazmıyordu."""
    sahneler = metin.split("|||")
    # "open grand pianos ... His fingers wander over the strings. He sits down and plays a single chord" (kör akortçu, 2 Ocak): dünyadaki piyanolar çoğul yazılmış, ne çaldığı belli değildi
    if not any(re.search(r"\bpianos?\b(?!\s+(?:tuner|teacher|player|student|maker))", x, re.I) for x in sahneler) or re.search(rf"\b(?:{_CALGI}|drums?|harmonica)\b", metin, re.I):
        return metin
    ortak = yinelenen([re.split(r"(?<=[.!?])\s+", x.strip()) for x in sahneler])
    for i, x in enumerate(sahneler):
        # "He goes on playing with his eyes closed" (terk edilmiş tiyatroda piyanist, 2 Ocak): neyi çaldığı yazmıyordu
        x = re.sub(r"\b((?:he|she)\s+(?:(?:goes|keeps|carries)\s+(?:on\s+)?|(?:starts|begins|continues|is\s+still)\s+)?(?:plays|playing))(?=\s*[,.;]|\s+(?:with\s+(?:his|her)\s+eyes|softly|slowly|quietly|again|louder|faster|"
                   r"and|as|while)\b)", r"\1 the piano", x, count=1, flags=re.I)
        sahneler[i] = x
        # dünya cümlesindeki "A piano workshop" çalınan piyanoyu söylemez
        if not re.search(r"\bpiano\b(?!\s+(?:tuner|teacher|player|student|maker))", " ".join(y for y in re.split(r"(?<=[.!?])\s+", x.strip()) if y not in ortak), re.I):
            x = re.sub(r"(\bfingers?\s+(?:\w+ly\s+)?(?:wanders?|runs?|glides?|slides?|moves?|travels?|walks?)\s+(?:over|across|along)\s+the\s+(?:strings|keys))\b(?!\s+of\b)", r"\1 of the piano", x, count=1, flags=re.I)
            x = re.sub(r"(\bplays?\s+(?:an?|the|his|her|one)\s+(?:[\w-]+\s+){0,2}?(?:chord|melody|tune|song|notes?|lullaby|waltz|sonata)\b)(?!\s+on\b)", r"\1 on the piano", x, count=1, flags=re.I)
            sahneler[i] = re.sub(r"\b((?:an?|the)\s+(?:(?:new|last|broken|thin|steel)\s+)?string)\b(?=\s+(?:snaps|breaks|vibrates|hums)|\s*[.,;])", r"\1 of the piano", x, count=1, flags=re.I)
    return "|||".join(sahneler)


# "The rival steps out of the dark and mirrors her moves" (uydurma film, 1 Ocak): denetçi sahnede ayna var sanıp kişi ve el sorularını düşürüyordu, modele de ayna çizdirir
_TAKLIT = re.compile(r"\bmirror(?P<cekim>s|ing|ed)?\s+(?:(?P<kimin>his|her|their|its)|the\s+(?P<ad>[\w-]+)['’]s?)\s+(?:every\s+|each\s+)?(?:\w+\s+)?(?:moves?|movements?|steps?|gestures?|poses?|dance|motions?|spins?)\b", re.I)


_SATRANC = re.compile(r"\b((?:moves?|moving|slides?|sliding|lifts?|lifting|takes?|taking|captures?|lays?\s+down|knocks?\s+over|places?|puts?|advances?)\s+"
                      r"(?:his|her|the|a|one|another)\s+(?:(?:black|white|last|wooden)\s+)?)(king|queen|knight|bishop|rook|pawn)\b(?P<son>[^.!?|]*)", re.I)


# "He tips over his king", "places a carved wooden knight beside the bottle cap" (parktaki satranççı, 2 Ocak)
_SATRANC_TASI = re.compile(r"(?<!like )\b((?:his|her|its|their|another|an?|the)\s+(?:(?:own|black|white|last|wooden|carved|fallen|missing|lost|lone|small|little|captured)\s+){0,3}"
                           r"(?:(?<=his )|(?<=her )|(?<=own )|(?<=black )|(?<=white )|(?<=last )|(?<=wooden )|(?<=carved )|(?<=fallen )|(?<=missing )|(?<=lost )|(?<=captured )|(?<=lone )))"
                           r"(king|queen|knight|bishop|rook|pawn)\b(?!['’]s|\s+(?:says|speaks|rides|walks|laughs|smiles))", re.I)


def satranc(metin: str) -> str:
    """"The old man moves his queen" (uydurma film, 1 Ocak): satranç tahtası olmayan sahnede vezir taçlı bir kadın çizilebilir; taş ve tahta adıyla yazılır."""
    if not re.search(r"\bchess\b", metin, re.I):
        return metin
    # "Key object: the chess piece, a small walrus ivory king with a crown ... The king has fallen into the porridge" (Grönland, 225. tur): kral, kişi sanılıp bütün kişi sorularını düşürüyordu
    if (m := re.search(r"Key object:\s+the\s+chess\s+(?:piece|figure),\s+an?\s+(?:[a-z]+,?\s+){0,4}?(king|queen|knight|bishop|rook|pawn)\b[^.|]*\.", metin, re.I)) and not re.search(
            rf"\b{m[1]}\b", " ".join(x for x in _TARIF_CUMLESI.findall(metin) if m[0].rstrip(".") not in x), re.I):
        tarif = re.sub(rf"(?i)(Key object:\s+the\s+chess)\s+(?:piece|figure)\b(.*?\b)({m[1]})\b", r"\1 \3\2chess \3", m[0], count=1)
        metin = tarif.join(re.sub(rf"\b((?:the|his|her)\s+(?:own\s+)?){m[1]}\b(?!['’])", rf"\1chess {m[1].lower()}", x, flags=re.I) for x in metin.split(m[0]))
        metin = re.sub(r"\b((?:on|onto|off|from|of|over|across)\s+the\s+)board\b", r"\1chess board", metin)
        from otonom_kim import _filmi, _olay_mi
        sahneler, _, ortak = _filmi(metin)
        for c in sahneler:
            if tarif not in c and any(_olay_mi(x, ortak) and re.search(rf"\bchess\s+{m[1]}\b", x, re.I) for x in c):
                c.insert(next(i for i, x in enumerate(c) if _olay_mi(x, ortak)), tarif)
        metin = " ||| ".join(" ".join(c) for c in sahneler)
    # "a worn wooden chess set missing one knight" (parktaki satranççı, 2 Ocak): takımın eksik taşı kişi değildir
    if re.search(r"\b(?:king|queen|knight|bishop)\b", re.sub(r"\bmissing\s+(?:one|an?|the|its|his|her)\s+(?:[a-z]+\s+)?(?:king|queen|knight|bishop|rook|pawn)\b", "", " ".join(_TARIF_CUMLESI.findall(metin)), flags=re.I), re.I):
        return metin            # kralın kendisi oynuyorsa "the king" kişidir

    def yaz(m: re.Match) -> str:
        son = m["son"] if re.search(r"\bboard\b", m["son"], re.I) else re.sub(r"^((?:\s+(?:forward|back|diagonally|sideways|away|one\s+square))?)", r"\1 on the chess board", m["son"], count=1)
        return f"{m[1]}chess {m[2]}{son}"
    metin = re.sub(r"\b((?:across|on|onto|over|around|off|from|behind|at|turns|flips|closes|folds|studies|watches)\s+the\s+)board\b", r"\1chess board", _SATRANC.sub(yaz, metin), flags=re.I)
    metin = re.sub(r"\b((?:the|his|her|their)\s+(?:(?:black|white|last|wooden|carved|fallen)\s+)?)pieces\b(?!\s+of\b)", r"\1chess pieces", metin, flags=re.I)
    metin = _SATRANC_TASI.sub(r"\1chess \2", metin)
    # "She slides her queen across the board": takımın tarifi yalnız ilk sahnedeydi, tahta ve taşlar her sahnede başka çiziliyordu
    takim = {m[0] for m in re.finditer(r"Key object:\s+the\s+(?:[\w-]+\s+)?chess(?:\s+(?:set|board)|board)\s*,[^.|]*\.", metin, re.I)}
    if len(takim) == 1:
        from otonom_kim import _filmi, _olay_mi

        sahneler, _, ortak = _filmi(metin)
        for c in sahneler:
            olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
            if olay and not any(x.startswith("Key object:") for x in c) and any(re.search(r"\bchess\s+(?:board|set|pieces|king|queen|knight|bishop|rook|pawn)\b|\bchessboard\b", c[n], re.I) for n in olay):
                c.insert(olay[0], *takim)
        metin = " ||| ".join(" ".join(c) for c in sahneler)
    return metin


_YAKINI = r"(?:daughter|son|wife|husband|mother|father|sister|brother|grand(?:mother|father|son|daughter|ma|pa)|child|children|friend|family|parents|baby|love|fianc[eé]e?|bride|comrades?|crew)"
_ANAR = re.compile(rf"(?P<bag>,?\s+(?:and|as\s+(?:he|she)|while)\s+)?\b(?:remember(?:s|ing)?|(?:think|dream)(?:s|ing)?\s+(?:of|about)|miss(?:es|ing))\s+"
                   rf"(?:(?:his|her|their)\s+(?:[\w-]+\s+){{0,3}}?{_YAKINI}\b|him\b|her\b(?!\s+[a-z])|them\b|[A-Z][a-z]+\b)(?:,\s+(?:his|her|their)\s+(?:[\w-]+\s+){{0,2}}?{_YAKINI}\b)?(?:,?\s+(?!and\b|as\b|while\b)[\w'’-]+){{0,6}}")


def anan(metin: str) -> str:
    """"He holds the shoe to the light and remembers his daughter" -> "... with a wistful, distant look" (uydurma film, 1 Ocak): orada olmayan kız sahneye çizilebilir, denetçi de
    başka biri var sanıp kişi ve el sorularını düşürüyordu."""
    # Tarifi o sahneye yazılmış kişiyi anıyorsa sahneden otonom_ayni çıkarır, onun okuduğu söze dokunulmaz ("He thinks of Mira, his daughter, trapped above")
    return "|||".join(x if re.search(r"\b(?:Second|Third)\s+character:", x) else _ANAR.sub(
        lambda m: " with a wistful, distant look" if m["bag"] else "lost in thought" if re.match(r"\w+ing\b", m[0]) else "stares into the distance, lost in thought", x) for x in metin.split("|||"))


def aynilayan(metin: str) -> str:
    """"mirrors her moves" -> "makes the same moves as her"."""
    zamir = {"his": "him", "her": "her", "their": "them", "its": "it"}
    return _TAKLIT.sub(lambda m: f"{ {'s': 'makes', 'ing': 'making', 'ed': 'made'}.get((m['cekim'] or '').lower(), 'make')} the same moves as {zamir[m['kimin'].lower()] if m['kimin'] else 'the ' + m['ad']}", metin)


# 1 Ocak 09:00 videosu (kayığındaki çatlağı ıslak bezle kapatan balıkçı): olayların hepsi kayıkta geçiyor, dünya cümlesi iskeleyi anlatıyordu. Adam iskelede durdu, kayık ikinci
# sahnede yok oldu, üçüncüde kayığın içinde iskele tahtasından bir masa vardı.
_KAYIK_ICI = re.compile(r"\b(?:pulls?|pulling|grips?|gripping|rows?|rowing|dips?)\b[^.]*\boars?\b|\b(?:crack|hole|leak|gap)\b[^.]*\b(?:boat|hull|vessel)\b|\b(?:across|on|onto|of)\s+the\s+deck\b|"
                        r"\bbottom\s+of\s+the\s+(?:\w+\s+)?(?:boat|rowboat)\b|"
                        r"\b(?:sway|rocking|roll|tilt)\s+of\s+the\s+(?:boat|vessel|rowboat)\b|\binside\s+the\s+(?:boat|rowboat|hull)\b|\bbails?\b[^.]*\bwater\b|\bthe\s+hull\s+\w+s\b", re.I)
_KIYI_SOZU = re.compile(r"\b(?:docks?|piers?|jetty|wharf|quay|shore|shoreline|beach|harbou?r|marina)\b", re.I)
_TASIT_SOZU = re.compile(r"\b(?:\w*boat|ship|canoe|kayak|raft|dinghy|skiff|ferry|yacht|trawler|vessel|cabin|submarine)\b", re.I)


def kayikta(metin: str) -> str:
    """Olayları kayığın içinde geçen filmde dünya cümlesi iskele değil kayıktır."""
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    if len(sahneler) < 2:
        return metin
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    dunya = [x for x in sahneler[0][1:] if x in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|(?:The\s+)?Real\b", x, re.I) and not re.search(r"\b(?:film|lens|shot|grain)\b", x, re.I)]
    isler = [" ".join(x for x in c if x not in ortak) for c in sahneler]
    ilk = next((x for x in dunya if _KIYI_SOZU.search(x)), None)
    if not ilk or _TASIT_SOZU.search(" ".join(dunya)) or _TASIT_SOZU.search(bas) or sum(bool(_KAYIK_ICI.search(x)) for x in isler) < max(2, len(isler) - 1) or any(_KIYI_SOZU.search(x) or re.match(r"Elsewhere\b", x) for x in isler):
        return metin
    kim = "She" if re.search(r"\b(?:woman|girl|female|she|her)\b", bas, re.I) else "He" if re.search(r"\b(?:man|boy|male|he|his)\b", bas, re.I) else "The main character"
    su = m[1] if (m := re.search(r"\b(?:over|into|above|across|beside|by|along)\s+((?:[\w-]+\s+){0,4}?(?:water|sea|lake|river|ocean|waves|bay)\b[^.]*)", ilk, re.I)) else "the open water"
    yerine = {ilk: f"{kim} is on board a small old wooden rowboat with weathered grey planks, out on {su.rstrip('.')}."}
    for x in dunya:
        if x != ilk and _KIYI_SOZU.search(x):
            yerine[x] = re.sub(r"\bthe\s+(?:(?:dock|pier|jetty|wharf)(?:['’]s)?\s+planks?|planks\s+of\s+the\s+(?:dock|pier|jetty))\b", lambda m: ("The" if m[0][0] == "T" else "the") + " planks of the rowboat", x, flags=re.I)
            yerine[x] = "" if _KIYI_SOZU.search(yerine[x]) else yerine[x]
    return " ||| ".join(" ".join(filter(None, (yerine.get(x, x) for x in c))) for c in sahneler)


# Aynı video: "the soaked cloth, a damp, feather-covered cloth, pale gray with a few brown hairs". Ürün fotoğrafında kocaman bir tüy, sahnede bezin köşesinden sarkan kıl vardı
_BEZ = r"(?:cloth|rag|towel|blanket|scarf|handkerchief|sheet|sack|shawl|napkin|bandage)"
_TUYLU = re.compile(r"\b(?:feather|fur|hair)[- ]covered,?\s+|,?\s+(?:with|and)\s+(?:a\s+few|some|several|a\s+couple\s+of|tiny|loose|stray)\s+(?:[\w-]+\s+){0,2}?(?:hairs|feathers|strands\s+of\s+(?:hair|"
                    r"fur))\b(?:\s+(?:stuck\s+to\s+it|on\s+it|puffing\s+from\s+"
                    r"(?:its\s+surface|it)|sticking\s+to\s+it))?|,?\s+and\s+(?:tiny\s+|small\s+)?feathers\s+\w+ing\s+from\s+(?:its\s+surface|it)\b", re.I)


def tuysuz_bez(metin: str) -> str:
    m = re.search(rf"Key object:\s+the\s+(?:[\w-]+\s+){{0,2}}?{_BEZ},\s+[^.]*\.", metin, re.I)
    if not m or not _TUYLU.search(m[0]) or re.search(r"\b(?:bird|owl|goose|duck|hen|chicken|swan|eagle|pillow|mattress)\b", metin, re.I):
        return metin
    return re.sub(r"\b(a|an)\s+(damp|wet),\s+(?=cloth)", r"\1 \2 ", _TUYLU.sub("", metin), flags=re.I)


# Aynı video: "He slides a heavy wooden board over the soaked cloth": bez tahtanın üstüne çizildi, denetçi 0,92 verdi. "pressing the cloth deep into the crack of the boat's hull": ne çatlak ne su vardı
_USTUNE_KOYAR = (r"\b(?:he|she)\s+(?:\w+ly\s+)?(?:slides|places|puts|lays|sets|presses|drops|lowers|pushes|drags)\s+(?:an?|the)\s+((?:(?!(?:and|of|with)\b)[\w-]+\s+){{0,3}}?(?:board|plank|stone|rock|brick|slab|"
                 r"panel|lid|plate|book|weight|crate|log|tile))\s+"
                 r"(?:over|on\s+top\s+of|onto|on)\s+the\s+(?:[\w-]+\s+){{0,2}}?{}\b(?!['’])")
_CATLAGA = re.compile(r"\b(?:into|in|over|against|from|through|inside)\s+(?:the|a)\s+(?:[\w-]+\s+){0,2}?(?:crack|hole|leak|gap)\s+(?:of|in)\s+the\s+(?:(?:boat|rowboat|ship|vessel)['’]s\s+hull|hull|boat|rowboat)\b", re.I)


_CATLAK_BASAR = re.compile(r"\b(?:press|push|stuff|plug|wedg|jam|cramm?|forc|pack|hammer|patch|seal)(?:es|s|ing|e)?\b", re.I)
_DIZDE_MI = re.compile(r"\b(?:kneel|crouch|squat|sit|lie|stand)(?:e?s|ing)?\b|\b(?:lying|sitting|knees?)\b", re.I)


# Aynı video: "a navy work shirt with a single amber stripe on the left cuff": kolları sıvalı ana karede şerit yoktu, sahneler onu sırayla üst kola, sağ manşete ve göğüs cebine koydu
_MANSETTE = re.compile(r",?\s+(?:with|and)\s+(?:an?|one|the)\s+(?:(?:single|thin|small|tiny|narrow|little|faint)\s+){0,2}(?:[\w-]+\s+){0,2}?(?:stripe|band|line|patch|button|stitch|stain)\s+on\s+(?:the|his|her|its|"
                       r"one)\s+(?:left\s+|right\s+)?"
                       r"(?:cuff|sleeve|hem)\b(?!\s+of\b)", re.I)


def mansetteki_iz(metin: str) -> str:
    """Yalnız her sahnede aynı olan tarifte; olayın anlattığı leke ya da yama kalır."""
    sahneler = metin.split("|||")
    ilk = sahneler[0].split(".")[0].strip()
    if len(sahneler) < 2 or not (m := _MANSETTE.search(ilk)) or re.search(r"\b(?:stripe|band|patch|button|stain|cuff|sleeve)\b", " ".join(x.replace(ilk, "") for x in sahneler), re.I):
        return metin
    return metin.replace(ilk, ilk.replace(m[0], ""))


def altinda_kalan(metin: str) -> str:
    """Eşyanın üstüne konan tahta eşyanın üstünde, teknedeki çatlak suyuyla birlikte görünür."""
    m = re.search(rf"Key object:\s+the\s+(?:[\w-]+\s+){{0,2}}?({_BEZ}|paper|letter|map|photo|photograph|leaf|flowers?|note)\b", metin, re.I)
    ad = m[1].lower() if m else ""
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler) if len(sahneler) > 1 else set()
    for c in sahneler:
        for i, x in enumerate(c):
            if x in ortak or re.match(r"(?:Second|Third)\s+character:|Key object:", x, re.I):
                continue
            if ad and (m := re.search(_USTUNE_KOYAR.format(re.escape(ad)), x, re.I)):
                ne = m[1].split()[-1].lower()
                c[i] = f"{x} The {ne} lies flat on top of the {ad}, the {ad} is squeezed underneath it and only its edges stick out."
                break
            if _CATLAGA.search(x) and re.search(r"\b(?:water|leak\w*|sink\w*|wet|soaked)\b", " ".join(y for y in c if y not in ortak), re.I):
                # "He lunges forward, both arms pressing the cloth into the crack": adam ana karedeki gibi oturup kaldı
                m = re.match(r"(He|She|The\s+(?:man|woman|boy|girl))\b", x)
                egil = f" {m[1]} kneels on both knees on the planks in the bottom of the boat, bent low over that crack, both hands down at it." if m and _CATLAK_BASAR.search(x) and not _DIZDE_MI.search(" ".join(c)) else ""
                c[i] = f"{x}{egil} Water comes in through that long dark crack between two wooden planks and stands ankle-deep in the bottom of the boat."
                break
    return " ||| ".join(" ".join(c) for c in sahneler)


# "The nurse points at his boots. ||| He takes them off and tiptoes to the bed" (uydurma film, 1 Ocak): çıkarılanın ne olduğu o sahnede yazmayınca adam hastane odasında çizmeyle yürüyordu
_ONLARI_CIKARIR = re.compile(r"\b(He|She|he|she)(\s+(?:\w+ly\s+)?)(takes|pulls|kicks|slips)\s+them\s+off\b")
_GIYDIGI = re.compile(r"\b(?:his|her)\s+(?:(?!(?:and|of|with)\b)[\w-]+\s+){0,2}?(boots|shoes|sandals|slippers|sneakers|gloves|mittens|glasses|goggles|skates|socks)\b", re.I)


def onlari_cikarir(metin: str) -> str:
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, onceki = yinelenen(sahneler) if len(sahneler) > 1 else set(), ""
    for c in sahneler:
        for i, x in enumerate(c):
            if x in ortak or re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I):
                continue
            if (m := _ONLARI_CIKARIR.search(x)) and (ne := _GIYDIGI.findall(x[:m.start()]) or _GIYDIGI.findall(onceki)):
                c[i] = f"{x[:m.start()]}{m[1]}{m[2]}{m[3]} off {'her' if m[1].lower() == 'she' else 'his'} {ne[-1].lower()}{x[m.end():]}"
            onceki = x if not re.search(r"\b(?:shot|lens|film|close-up)\b", x, re.I) else onceki
    return " ||| ".join(" ".join(c) for c in sahneler)


_ONA_YEDIRIR = re.compile(r"(?:he|she)\s+(?:[^.,;]{0,30}?\s+and\s+)?(?:\w+ly\s+)?(?:lets|makes)\s+it\s+(?:eat|drink|sleep|nibble|lick|sniff|climb|ride|sit|rest|warm)\b", re.I)
_IPEK_ORER = re.compile(r"It\s+(?:\w+ly\s+)?(?:wraps|ties|covers|winds|catches|spins|weaves|binds)\b[^.]*\b(?:silk|web|cobweb|threads?)\b", re.I)
_ZAMIRLE_ANAR = {
    "she": re.compile(r"(?:^|[,;]\s+|\b(?:and|as|while|until|then|but|when)\s+)she\s+(?!is\s+gone|has\s+left|was\b|had\b)|\b(?<!of )her(?=\s*(?:[.,;!]|$)|\s+(?:with|to|in|on|at|from|and|as|up|down|by|into|through|home|while|back)\b)|"
                      r"(?:^|\b(?:into|on|onto|in|from|against|around|over|at|under)\s+)her\s+(?:[\w-]+\s+)?(?:hands?|lap|shoulders?|head|chest|neck|legs?|fingers?|face|eyes|voice|arms?|palms?|feet|boots|shoes|shadow|tears)\b", re.I),
    "he": re.compile(r"(?:^|[,;]\s+|\b(?:and|as|while|until|then|but|when)\s+)he\s+(?!is\s+gone|has\s+left|was\b|had\b)|\bhim\b|(?:^|\b(?:into|on|onto|in|from|against|around|over|at|"
                     r"under)\s+)his\s+(?:[\w-]+\s+)?(?:hands?|lap|shoulders?|head|chest|neck|legs?|fingers?|face|eyes|voice|arms?|palms?|feet|boots|shoes|shadow|tears)\b", re.I)}


# Ana eşyanın kendi işi: hayvanlı filmde "it" en son anılan hayvan sanılıyor, uçurtma yerine güvercin kızı çekiyor, adam davul yerine eşeği uzatıyordu (66-67. tur uydurma filmler, 1 Ocak)
_CEBE_GIREN = r"wallet|purse|ring|letter|key|coin|watch|photo|photograph|book|notebook|knife|map|phone|locket|medal|necklace|envelope|ticket|note|button|compass|flute|harmonica"
_KIRILGAN = r"oar|paddle|rope|stick|cane|bow|sword|blade|ladder|mast|rudder|key|pencil|needle|hammer|axe|staff|spear|shovel|rod|pole|plank|crutch|ski|wheel|axle"
# Bu işleri yalnız o eşya yapabilir: arada anılan kar, cam ya da yol "it" sayılmaz
_KESIN_ISI = (
    # 69. tur uydurma filmler (1 Ocak): gerilen halat, köye giren kar küreyici, devrilen kovan, elden kayan sünger
    (re.compile(r"^(?:then\s+|suddenly\s+)?(it)\s+(?:\w+ly\s+)?(?:(?:snaps|pulls|goes|stretches|draws)\s+(?:tight|taut|slack)|jerks|tugs|twitches)\b", re.I), r"rope|line|chain|cord|string|leash|net|cable|lifeline|thread"),
    (re.compile(r"^(?:(?:then|suddenly|slowly|in\s+the\s+\w+)\s+)?(it)\s+(?:\w+ly\s+)?(?:drives|rattles|rumbles|chugs|brakes|stalls|skids|honks|backfires|overtakes)\b", re.I),
     r"plow|plough|snowplow|car|truck|bus|van|taxi|tractor|train|tram|motorcycle|motorbike|scooter|moped|jeep|ambulance|locomotive|cart|wagon|limousine|excavator|bulldozer"),
    (re.compile(r"^(?:then\s+|finally\s+)?(?:he|she)\s+(?:\w+ly\s+)?(?:hits|presses|slaps|punches|winds|stops)\s+(it)\b(?!\s+(?:with|against|on|into|to)\b)", re.I), r"clock"),
    (re.compile(r"^(?:(?:then|finally|at\s+last)\s+)?(?:he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?takes\s+(it)\s+down\b(?!\s+(?:to|from|in|with)\b)", re.I),
     r"violin|cello|viola|guitar|lute|banjo|saz|oud|painting|picture|portrait|photo|photograph|clock|sword|katana|mask|mirror|lantern|rifle|kite|flag|sign|map|coat|hat|umbrella|dress|horn|drum|shield|calendar"),
    (re.compile(r"\btunes\s+(it)\b", re.I), rf"{_CALGI}|piano"),
    # "She sets it on the top step, hitches up her dress, and kicks" (Lizbon'da top, 217. tur): yanındaki kedi tekmeleniyor sanılabilirdi
    (re.compile(r"^(?:he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:sets|places|puts|lays|drops|positions)\s+(it)\b(?=[^.]*\b(?:kicks|shoots|swings\s+(?:his|her)\s+(?:foot|leg))\b)", re.I), r"ball|football|basketball|volleyball"),
    (re.compile(r"^(it)\s+(?:\w+ly\s+)?(?:lies|sits|stands|waits|rests|hangs)\s+(?:beside|next\s+to|in\s+front\s+of|between|behind|on)\s+(?:him|her|them|(?:his|her|the)\s+[\w-]+)\b", re.I), r"rabbit|bunny|teddy|doll|puppet|marionette|toy"))
_ESYANIN_ISI = (
    (re.compile(r"^(?:(?:in|at|on|after|halfway|with)\b[^.,;]{0,40}?,?\s+)?(it)\s+(?:\w+ly\s+)?(?:breaks|snaps|cracks|splits)\b(?!\s+(?:into\s+an?|free|loose|away|down|through|off|its|his|her|the|open)\b)", re.I), _KIRILGAN),
    (re.compile(r"\b(it)\b(?=(?:\s+and\s+\w+\s+it)?\s+(?:back\s+)?on(?:to)?\s+(?:his|her|the\s+[\w-]+['’]s)\s+(?:[\w-]+\s+)?finger\b)", re.I), r"ring|thimble"),
    (re.compile(r"\b(?:beats?|drums?\s+on)\s+(it)\b", re.I), r"drum|gong|tambourine"),
    (re.compile(r"\b(?:sets|stands|puts|pulls|lifts|pushes|props|heaves|tilts)\s+(it)\s+(?:back\s+|up\s+)?upright\b", re.I), r".+"),
    (re.compile(r"^(?:it|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:knocks|pushes|tips|kicks|bumps)\s+(it)\s+(?:over|down|off)\b", re.I), r".+"),
    (re.compile(r"\bholds?\s+(it)\s+(?:\w+\s+)?over\s+(?:them|him|her|his|their|the)\b", re.I), r"umbrella|parasol"),
    (re.compile(r"\b(?:sticks|plunges|drives|thrusts|rams|stabs)\s+(it)\s+(?:deep\s+)?in(?:to)?\b", re.I), r"sword|spear|dagger|knife|staff|shovel|stick|flag|torch|sabre|lance"),
    (re.compile(r"^(?:he|she)\s+(?:\w+ly\s+)?(?:lowers|aims|sheathes|cocks)\s+(it)\b(?!\s+(?:into|onto|to)\b)", re.I), r"spear|sword|rifle|gun|bow|axe|dagger|harpoon|lance|pistol|torch|shotgun"),
    (re.compile(r"^(?:they|he|she)\s+(?:\w+ly\s+)?(?:close|shut|lock|bolt|slam)s?\s+(it)\b", re.I), r"door|gate|hatch|trapdoor"),
    (re.compile(r"\bputs\s+(?:a|one|its)\s+(?:\w+\s+)?paw\s+on\s+(it)\b", re.I), r".+"),
    (re.compile(r"^(it)\s+(?:\w+ly\s+)?(?:circles|bounces|rolls|spins)\b", re.I), r"ball|basketball|football|marble"),
    (re.compile(r"\b(?:takes|snatches|pulls)\s+(it)\s+(?:from|out\s+of)\s+(?:his|her)\s+hands?\b", re.I), _CEBE_GIREN),
    (re.compile(r"\b(?:slides|puts|slips|tucks|pushes|drops)\s+(it)\s+(?:back\s+)?in(?:to)?\s+(?:his|her|the\s+[\w-]+['’]s)\s+(?:\w+\s+)?(?:pocket|jacket|coat|bag|sleeve|boot)\b", re.I), _CEBE_GIREN))
_UFLENEN = r"\w*pipe|trumpet|horn|whistle|flute|bugle|saxophone|conch|harmonica|trombone|clarinet"
_UFLER = re.compile(r"(?:he|she)\s+(?:takes\s+a\s+(?:deep\s+)?breath\s+and\s+|closes\s+(?:his|her)\s+eyes\s+and\s+)?(?:\w+ly\s+)?blows\b(?=\s*(?:[.,;!]|$)|\s+(?:again|once|one\s+(?:more|last)\s+time|twice|hard|"
                    r"harder|softly|gently|three\s+times|with\s+all\s+(?:his|her)\s+(?:strength|might|breath)|as\s+hard\s+as|until|"
                    r"as|while)\b)", re.I)
_ELDEN_KAYAR = re.compile(r"^(?:then\s+|suddenly\s+|but\s+)?(it)\s+(?:slips|slides|falls|drops|flies)\s+(?:out\s+of|from)\s+(?:his|her)\s+(?:[\w-]+\s+)?(?:hands?|fingers|grip|grasp|pocket|lap)\b(?![^.]*\b(?:flies|"
                          r"runs|hops|swims|jumps|crawls)\b)", re.I)
_ELE_SIGAN = re.compile(r"\b(?:fish|goldfish|frog|toad|eel|octopus|crab|turtle|tortoise|hamster|mouse|rat|chick|duckling|kitten|puppy|lizard|gecko|snake|butterfly|beetle|squirrel|hedgehog|snail|worm|dragonfly|bee|firefly)\b", re.I)
_UCURTMANIN_ISI = re.compile(r"^(it)\s+(?:\w+ly\s+)?(?:pulls|tugs|jerks|lifts|climbs|soars|rises|dances|dives|flies|floats|sails)\b", re.I)
_UZATIR = re.compile(r"^(?:he|she)\s+(?:\w+ly\s+)?(?:holds\s+(it)\s+(?:out|up)|(?:hands|gives|throws|tosses|passes)\s+(it)\s+(?:to|back|over))\b", re.I)
_IRI_HAYVAN = re.compile(r"\b(?:wolf|panther|leopard|crocodile|alligator|shark|dolphin|dragon|gorilla|boar|stag|ostrich|walrus|horse|mare|pony|donkey|mule|cow|ox|bull|buffalo|camel|elephant|bear|lion|tiger|deer|"
                         r"moose|giraffe|rhino\w*|hippo\w*|whale)\b", re.I)


def esyanin_isi(metin: str) -> str:
    """Yalnız ana eşyanın yapabileceği iş "it" ile anlatılınca eşya adıyla yazılır; hayvana bakan kurallardan önce çalışır."""
    from otonom_kareler import canli_hayvan

    esyalar = {m[0] for m in re.finditer(r"\bKey object:\s+[^.!?|]+[.!?]", metin)}
    if len(esyalar) != 1 or not (ad := re.match(r"Key object:\s+(?:the|an?|his|her)\s+([^,.!?|]+)", tarif := next(iter(esyalar)), re.I)):
        return metin
    ad, sahneler = ad[1].strip(), [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    bas, ortak = ad.split()[-1].lower(), yinelenen(sahneler)
    yanlar = {m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    hayvanlar = [y for y in yanlar if canli_hayvan(y)]
    hayvan_adi = "|".join(["bird", "animal", *(re.escape(y.split(",")[0].split()[-1]) for y in hayvanlar)])
    kisi_adi = "|".join(["boy", "girl", "man", "woman", *(re.escape(y.split(",")[0].split()[-1]) for y in yanlar)])
    gecti = onceki = False
    for c in sahneler:
        olaylar = [k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b|(?:Extreme\s+)?(?:Close-up|Medium|Wide|Full)\b", x, re.I)]
        anilan = next((k for k in olaylar if re.search(rf"\b(?:{re.escape(bas)}{'|ball' if bas.endswith('ball') else ''})\b", c[k], re.I)), None)
        for n, k in enumerate(olaylar):
            if not gecti or anilan is not None and anilan <= k:
                break
            # "She takes a deep breath and blows once more" (çoban ve kurt), "He blows again. This time it stays round" (camcı, 1 Ocak)
            if re.fullmatch(_UFLENEN, bas) and (u := _UFLER.match(c[k])):
                c[k] = f"{c[k][:u.end()]} into the {ad}{c[k][u.end():]}"
                if tarif not in c:
                    c.insert(olaylar[0], tarif)
                anilan = k
                break
            m = kesin = next((m for kalip, neler in _KESIN_ISI if re.fullmatch(neler, bas) and (m := kalip.search(c[k]))), None) if not hayvanlar or bas not in ("rabbit", "bunny", "teddy", "doll", "puppet", "marionette", "toy") else None
            m = m or next((m for kalip, neler in _ESYANIN_ISI if re.fullmatch(neler, bas) and (m := kalip.search(c[k]))), None)
            if not m and bas in ("kite", "balloon") and hayvanlar and (n and re.search(r"\b(?:string|line|thread|wind)\b", c[olaylar[n - 1]], re.I) or re.search(rf"\band\s+the\s+(?:{hayvan_adi})\b", c[k], re.I)):
                m = _UCURTMANIN_ISI.match(c[k])
            if not m and not any(_ELE_SIGAN.search(y) for y in hayvanlar):
                m = _ELDEN_KAYAR.match(c[k])
            if not m and onceki and hayvanlar and all(_IRI_HAYVAN.search(y) for y in hayvanlar):
                m = _UZATIR.match(c[k])
            once = re.sub(rf"^(?:(?:in|on|at|by|under|inside|outside|behind)\s+the\s+[a-z]+\s+)?(?:the\s+(?:[\w-]+\s+){{0,2}}?(?:{hayvan_adi}|{kisi_adi})|he|she|it)\s+", "", c[k][:m.start(m.lastindex)], flags=re.I) if m else ""
            if m and re.fullmatch(r"(?:in|at|on|after|halfway|with)\b[^.,;]*,?\s+", once, re.I):          # "In the middle of the river it breaks" (kayıkçı ve gelin, 1 Ocak): kırılan nehir değil kürektir
                once = ""
            if m and re.search(r"\bit\s+back\s+in", c[k], re.I):          # "They share a bag of chestnuts. The boy slides it back into his jacket": geri konan cüzdandır, kese değil
                once, n = "", 0
            if m and (kesin or not any(y != bas for x in [*(c[j] for j in olaylar[:n]), once] for y in _adaylar(x) if y not in ("string", "line", "wind", "wrist", "collar") and not re.search(
                    rf"[^su]s$|^(?:{hayvan_adi}|{kisi_adi})$", y, re.I))):
                yer = m.start(m.lastindex)
                c[k] = f"{c[k][:yer]}{'the' if yer else 'The'} {ad}{c[k][m.end(m.lastindex):]}"
                if tarif not in c:
                    c.insert(olaylar[0], tarif)
                anilan = k
                break
        onceki = anilan is not None
        gecti = gecti or onceki
    return " ||| ".join(" ".join(c) for c in sahneler)


# "The little thief bites into the gold", "The pendant swings from its neck" (ormandaki maymun ve muska), "points at the silver thing" (mızıka), "takes the feather from the inkwell" (tüy kalem), "She swings
# the light in wide circles" (fener): ana eşya o sahnede başka sözle anılınca karede yoktu (botun uzun yazımıyla sekiz film, 1 Ocak). Her söz yalnız o eşyayı anlatabiliyorsa değişir.
_ESYA_ESI = (
    (r"alphorn", r"horn"),
    (r"amulet|necklace|pendant|medallion|locket|talisman", r"amulet|necklace|pendant|medallion|locket|talisman|charm|jewel"), (r"quill", r"feather|pen"), (r"ladle", r"scoop"), (r"mortar", r"bowl"), (r"carabiner", r"ring|clip|metal|steel"), (r"doll", r"ragdoll"), (r"blanket|"
                                                            r"quilt", r"cloth|fabric|wool"), (r"rope", r"line|"
                                                            r"cord"), (r"train", r"engine|locomotive"), (r"letter|telegram", r"paper|envelope|message|note"), (r"seedling|sapling|sprout|cactus|bonsai|orchid|tulip|"
                                                            r"sunflower", r"plant|sprout|seedling"), (r"knife", r"blade"), (r"map", r"sheet|paper|parchment"), (r"pie|cake|"
                                                            r"tart|strudel", r"pastry"), (r"bucket", r"pail"), (r"pail", r"bucket"), (r"honeycomb", r"comb|frame"), (r"flashlight|headlamp", r"torch|"
                                                            r"lamp"), (r"pencil", r"pen|stub"), (r"crown", r"wreath|tiara"), (r"wok|"
                                                            r"skillet", r"pan"), (r"chest|trunk|casket", r"box|chest"), (r"axe|ax|hammer|spear|bow|pistol|rifle|musket", r"weapon"),
    (r"tomato|apple|orange|pear|peach|mango|pomegranate|melon|watermelon|lemon|banana|strawberry|cherry|fig|plum|pineapple", r"fruit"), (r"horn|drum|bugle|lyre", r"instrument"), (r"scroll", r"paper|"
                                                            r"parchment"), (r"helmet", r"headpiece"), (r"lifebuoy", r"ring|buoy"), (r"bike|bicycle|motorcycle|motorbike|scooter|moped|car|truck|tractor|van|"
                                                            r"robot", r"machine|vehicle"), (r"trumpet|trombone|tuba|"
                                                            r"saxophone", r"horn"), (r"lantern", r"lamp"), (r"lamp", r"lantern"),
    (rf"{_CALGI}", r"instrument"), (r"sword|dagger|katana|saber|sabre", r"blade|weapon"), (r"book|diary|journal|notebook", r"book|diary|journal|notebook|volume"), (r"bicycle", r"bike"), (r"motorcycle|"
                                                            r"motorbike", r"bike|motorbike|motorcycle"),
    (r"package|parcel|gift|present", r"package|parcel|gift|present"), (r"diamond|ruby|emerald|sapphire|gem|gemstone|crystal", r"gem|jewel|gemstone|crystal|stone"), (r"umbrella|parasol", r"umbrella|"
                                                            r"parasol"), (r"backpack|satchel|suitcase|briefcase|duffel", r"bag|luggage"),
    (r"watch|clock", r"timepiece"), (r"jug|jar|pitcher|amphora|urn", r"vessel|jar|jug|pitcher|urn"), (r"pot", r"vessel|jug"), (r"vase", r"vessel|urn"), (r"radio", r"receiver|set|box|device"), (r"goblet|"
                                                            r"chalice", r"cup|goblet|chalice|vessel"), (r"shears", r"blades|scissors"), (r"statue|sculpture|figurine|carving|statuette", r"statue|sculpture|figurine|"
                                                            r"carving|statuette|figure|fired\s+clay\s+woman|clay\s+woman|clay\s+man|stone\s+woman|stone\s+man|wooden\s+woman|wooden\s+man"), (r"telescope|"
                                                            r"spyglass", r"telescope|spyglass|tube|glass"), (r"ring", r"band"), (r"vial|flask|"
                                                            r"potion", r"vial|flask|potion|bottle"), (r"thermos|canteen", r"flask|bottle"),
    (r"puppet|marionette", r"puppet|marionette"), (r"doll|teddy|rabbit|bunny|bear", r"toy|doll"), (r"rowboat|canoe|dinghy|sailboat|boat", r"boat|vessel"), (r"cane|staff|crutch", r"stick|cane"), (r"trophy|cup", r"trophy|prize"),
    (r"axe|ax|hatchet|scythe|sickle|saw|chisel|razor", r"blade"), (r"mirror", r"disc|disk"), (r"bowl", r"dish"), (r"horse", r"stallion|mare|steed|pony|foal|colt"),
    (r"plant|seedling|sprout|sapling", r"seedling|sprout|shoot|sapling"), (r"carpet|rug", r"carpet|rug|kilim"), (r"loaf", r"bread"), (r"ball", r"sphere|orb"), (r"astrolabe|medallion|gong|coin|discus|plate", r"dis[ck]"), (r"tomato|pumpkin|watermelon|melon|pepper|eggplant|cucumber|squash", r"fruit|vegetable"),
    (r"tulip|rose|sunflower|orchid|lily|daisy|poppy|carnation|peony|lotus|magnolia|dahlia|gardenia", r"flower|bloom|blossom"),
    (r"apple|orange|pear|peach|plum|mango|lemon|pomegranate|fig|cherry|banana|pineapple|quince|papaya|coconut|persimmon|apricot|watermelon|melon|strawberry|tangerine|mandarin|grapefruit|nectarine|guava", r"fruit"),
    (r"manuscript|codex|tome|album|atlas|ledger|dictionary|encyclopedia", r"book|volume|tome|codex"), (r"cloth|fabric", r"fabric|"
                                                            r"cloth|silk|textile|linen|material"), (r"dough", r"mass|ball|lump"), (r"bell", r"casting|(?<=cold )metal"), (r"radiator", r"copper|metal|casting"), (r"tablet", r"clay|slab"),
    (r"gravestone|headstone|tombstone", r"stone|slab|marble|headstone|tombstone|gravestone"), (r"ball", r"basketball|football|volleyball|baseball|softball"), (r"silk|velvet|brocade", r"fabric|cloth|bolt|material|textile"),
    (r"lens", r"glass"), (r"suit|tuxedo", r"jacket|coat"), (r"dress|gown", r"dress|gown"), (r"accordion|concertina", r"squeezebox|accordion|concertina"))
# "She lifts the top to her ear and taps it with a knuckle", "draws the brush along the curve" (Cremona'daki keman ustası, 1 Ocak): yapılan keman karede yoktu
_CEKER = re.compile(r"\b((?:hauls?|pulls?|drags?|reels?|hoists?|heaves?)\s+(?:him|her|them|it|the\s+(?:(?!(?:by|with|from|to)\b)[\w-]+\s+){0,2}?[\w-]+)(?:\s+both)?\s+(?:up|in|out|ashore|back)(?!\s+(?:of|by|with|to|from|into|onto|his|her|the)\b))", re.I)
_YUZEN = {"boat", "rowboat", "raft", "canoe", "kayak", "dinghy", "gondola", "skiff", "barge", "sled", "sledge", "sleigh"}
_SUZULUR = re.compile(r"\b((?:(?:both|all\s+three|the\s+(?:two|three))\s+of\s+them|they|he|she)\s+(?:(?:slowly|quietly|silently|gently|softly|calmly)\s+|[a-z]+\s+very\s+still\s+and\s+)?(?:drifts?|floats?|glides?|sails?|rows?|paddles?))"
                      r"(?=\s+(?:past|under|beneath|down|through|toward|towards|between|along|across|away|out|back|home|into)\b|\s*[,.])", re.I)
_TELLI = r"violin|cello|viola|fiddle|guitar|lute|oud|saz|mandolin|banjo|ukulele|bouzouki"
_TELLI_PARCA = (r"(?:(?<=\blifts the )|(?<=\bholds the )|(?<=\bturns the )|(?<=\btaps the )|(?<=\bsands the )|(?<=\bglues the )|(?<=\bstrokes the )|(?<=\bcarves the ))(?:top|back|neck)|fingerboard|soundboard|fretboard|scroll|"
                # "She presses her fingertips to the frets" (gitar çalan kız, 203. tur): gitar o sahnede hiç anılmıyordu
                r"frets|tuning\s+pegs?|(?:(?<=\bturns the )|(?<=\btightens the )|(?<=\btwists the ))pegs?|(?<=\balong the )(?:curve|waist|edge)")
_KESIN_PARCA = ((r"(?:(?<=\bcloses the )|(?<=\bopens the ))cover", r"book|diary|notebook|journal|album|atlas|ledger|dictionary|tome|codex"),
                # "She presses the patch down and counts" (pabuç tamircisi), "pulls the cord so far that the cup slides off her head" (radyo teleskobunda dinleyen kadın), "He lights the candle" (gemi aşçısının pastası, 2 Ocak)
                (r"(?:(?:new|small|thin|little|leather)\s+)?patch", r"slippers?|shoes?|boots?|sandals?|tent|sail|kite|raft|drum|sack|coat|jacket"), (r"ear\s+cups?|(?:coiled\s+)?cord|headband", r"headphones|headset|earphones"),
                # "She holds out the long handle" (buza saplanan balta), "His nose almost touches the glaze" (vazo, 1 Ocak): uzatılan sap da sırı görülen vazo da karede yoktu
                # "He holds it against the grey fur" (kukla kurt, 1 Ocak): düğmesi dikilen kukla karede yoktu
                (r"(?:(?:grey|brown|white|black|soft|matted)\s+)?fur|felt", r"puppet|teddy|toy|doll"),
                # "She unties the blue string. Inside lie yellowed notes" (kuryenin paketi), "hides the broken leg behind her back" (cam at, 1 Ocak)
                (r"(?<=\bunties the )(?:[a-z]+\s+)?(?:string|ribbon|twine|cord)|(?<=\bcuts the )(?:[a-z]+\s+)?(?:string|ribbon|twine)|(?:(?<=\bchews on the )|(?<=\bbites the )|(?<=\bpulls the )|(?<=\bpulls at the )|(?<=\btugs at the )|(?<=\bholds the ))(?:string|ribbon|twine)|brown\s+paper|wrapping(?:\s+paper)?", r"parcel|package|gift|present"),
                (r"(?:broken|missing|lost|snapped)\s+(?:leg|wing|tail|ear|head|arm|horn|fin|beak)", r"horse|bird|swan|deer|stag|lion|elephant|dragon|figurine|statuette|doll|puppet|toy|angel|soldier|dancer|unicorn|rooster"),
                # "licks the skin. It makes a deep sound" (buz körfezindeki davul, 1 Ocak)
                (r"(?:(?<=\blicks the )|(?<=\btaps the )|(?<=\bstrokes the )|(?<=\bon the )|(?<=\bhits the )|(?<=\btouches the )|(?<=\bover the ))(?:round\s+|stretched\s+|tight\s+)?skin|(?<=\bthe )(?:goatskin|calfskin|drumhead)", r"drum|tambourine|timpani"),
                # "She lays her palm on the torn skin" (alay davulu), "winds wet cord around the blade" (kürek), "push a beam under the rim" (manastır çanı), "The blue square finds its place" (yorgan, 2 Ocak)
                (r"(?:torn|split|broken|cracked|burst|ripped)\s+skin", r"drum|tambourine|timpani"), (r"blade", r"oar|paddle"), (r"(?:flat\s+|wooden\s+)?blade|(?:broken\s+|cracked\s+)?handle", r"peel"), (r"(?<=\bunscrews the )(?:end|cap|top|back|head)", r"flashlight|torch|headlamp"), (r"stump|stub", r"baton|candle|pencil|cane|staff|wand|sword|spear|oar|paddle"), (r"rim|clapper", r"bell|gong"),
                (r"(?:(?:red|blue|green|yellow|white|black|brown|grey|gray|checked|striped|flowered|last|first|next|missing|empty)\s+)(?:square|patch)", r"quilt"),
                # "She seals the bark with black paste" (bonsai ustası), "He hooks one leg over the roof" (teleferik kabini), "under the purple shell" (Mardin'de bavul), "along the rule" (usturlap, 2 Ocak)
                (r"(?:(?:lowest|highest|dead|bent|proud|top|thin|wired)\s+)?(?:bark|branch|twig|trunk|roots)", r"pine|bonsai|tree|sapling|maple|juniper|olive|oak|lemon|cherry"),
                # "She rubs wax over the deck", "The nose digs in", "hauls herself back onto the deck" (sörfçü kız, 215. tur): tahta karede yoktu, "deck" gemi güvertesi, "nose" burun sanılabilir
                (r"deck|fins?|nose(?=\s+(?:digs|dips|lifts|rises|points|cuts|sinks)\b)|(?<=\bover the )nose", r"surfboard|skateboard|snowboard|longboard|paddleboard"),
                (r"roof", r"cabin|carriage|bus|van|tram|wagon|car|caravan|truck|taxi|gondola"), (r"(?:crooked\s+|little\s+|small\s+)?(?:roof|perch)|(?:round\s+|little\s+|small\s+)hole", r"birdhouse|dovecote|dollhouse|kennel|doghouse"),
                (r"(?:(?:red|blue|green|purple|yellow|pink|orange|black|white|silver|brown|hard|plastic)\s+)shell", r"suitcase|trunk|helmet|guitar|briefcase"), (r"rule|star\s+net", r"astrolabe"),
                # "He drives a thin wedge into the split" (çatlak kürek, 2 Ocak)
                (r"(?<=\binto the )(?:split|crack)", r"oar|paddle|board|plank|table|beam|staff|cane|mast|drum|bat|door|chair|hull|boat"),
                # "rolling it along the gold line a little at a time" (altınla onarılan çay kâsesi, 2 Ocak): kâse karede yoktu
                (r"gold(?:en)?\s+(?:line|seam|crack)s?", r"bowl|teabowl|teacup|cup|vase|plate|teapot|jar|dish|pot"),
                # "He turns the dial slowly, static filling the shop", "The healer breaks the wax and smears the balm" (radyocu, şifacı, 2 Ocak)
                (r"(?<!off )(?<!from )(?<!behind )(?:round\s+|small\s+|volume\s+|tuning\s+)?(?:dial|knob|back\s+panel)|(?:broken|loose|torn|snapped)\s+wires?", r"radio|receiver|transistor"),
                (r"(?:(?<=\bbreaks the )|(?<=\bcracks the )|(?<=\bscrapes off the ))wax(?!\s+(?:seal|of)\b)", r"jar|bottle|jug|pot|letter|scroll|envelope|box|chest|flask|vial"),
                # "He turns the handle once, and water wells up" (buz burgusu, 2 Ocak)
                (r"handle|crank", r"drill|auger|grinder|mill|press|winch|pump|phonograph|gramophone|barrel\s+organ|jack"),
                # "One piece is missing ... She sets the piece in place with tweezers" (yırtık deniz haritası, 2 Ocak)
                (r"piece(?=\s+(?:is\s+missing|(?:back\s+)?in(?:to)?\s+(?:its\s+)?place|fits|slides\s+into\s+place))", r"map|chart|letter|photo|photograph|picture|painting|mosaic|puzzle|vase|plate|bowl|jar|cup|tile|mask|statue|mirror"),
                # "The bow comes apart" (bebek patiğinin kurdelesi, 2 Ocak): yay değil, bağlanan kurdele
                (r"(?<=\bthe )bow(?=\s+(?:comes|holds|slips|loosens|opens|sits|falls|unravels)\b)", r"shoe|shoes|boot|boots|slipper|slippers|dress|hat|gift|present|parcel|package"),
                # "She throws him the red cord. He grabs the brass end" (fenercinin düdüğü, 1 Ocak)
                (r"(?:(?:red|blue|long|thin|leather)\s+)?(?:cord|lanyard)|(?:brass|metal|silver|wooden)\s+end", r"whistle|flute|horn|medal|pendant|amulet"),
                (r"(?:(?:brass|metal|cracked|silver)\s+)?lid", r"compass|watch|locket|snuffbox|teapot|kettle|trunk|chest|casket"),
                # "drops a walnut into the bell" (bakırcılar çarşısında trompet), "bursts out of the river with the cord between his teeth" (Mostar'da madalyon, 216. tur): çan ve sahipsiz bir ip çiziliyordu
                (r"(?<=\binto the )bell|mouthpiece|valves", r"trumpet|horn|trombone|saxophone|tuba|bugle|cornet|clarinet"), (r"(?:black\s+|leather\s+|thin\s+)?cord|(?:thin\s+|broken\s+|gold\s+|silver\s+)?chain", r"medallion|locket|necklace|amulet|pendant|medal"),
                # "He closes the lid. The hands begin to move" (saatçi, 2 Ocak): insan eli değil saatin kollarıdır
                (r"hands(?=\s+(?:(?:slowly\s+|suddenly\s+)?(?:begin|start)\s+to\s+(?:move|turn|run|tick|spin|rattle)|stand\s+still|point\s+to|spin|tick|run\s+backwards?)\b)", r"clock|watch"),
                # "She drinks from one half ... scrapes the white flesh ... holds the empty shell over the smoke" (hindistan cevizi), "The octopus lifts the lid and climbs over the rim" (kova), "the bellows" (bandoneon, 2 Ocak)
                (r"half|(?:white\s+|red\s+|orange\s+|yellow\s+|sweet\s+)?flesh|(?:empty\s+|hard\s+|brown\s+|hairy\s+)?shell", r"coconut|melon|watermelon|pumpkin|papaya|mango|pomegranate"),
                (r"(?:tin\s+|wooden\s+|heavy\s+)?(?:lid|rim)", r"bucket|pail|barrel|pot|cauldron|tub|basin|jar|crate|hatbox|hamper"),
                # "She finds the hole with her toes" (ağ onaran nine), "lets the knots slide through his fingers" (İnka düğümleri), "strokes the planks", "kicks the side" (Viking gemisi), "drips one drop behind the keys" (daktilo, 2 Ocak)
                (r"(?:big\s+|small\s+|torn\s+)?holes?|mesh|(?:cork\s+)?floats|(?:last\s+)?knots?|(?<=\bthrows the )end", r"net|hammock"), (r"(?:last\s+|first\s+|red\s+|little\s+)?knots?", r"ropes?|cords?|quipu|strings?|sash"),
                (r"(?:(?<=\bstrokes the )|(?<=\btaps the )|(?<=\btouches the )|(?<=\brubs the )|(?<=\bslaps the )|(?<=\bscrapes the )|(?<=\btars the )|(?<=\bsands the )|(?<=\bkicks the )|(?<=\bover the )|(?<=\bbetween the ))(?:planks|side|wood)|hull|keel|mast", r"ship|boat|canoe|rowboat|sailboat|longship|raft"),
                # "he guides her feet onto the seat ... the three of them drift past the half-sunken bus" (sel baskınında kayık, 204. tur), "the runners scraping over the ice" (buzdaki kızak)
                # "The thread jams, and she opens the small metal plate" (çocukluk evindeki dikiş makinesi, 208. tur)
                (r"(?:small\s+|little\s+|round\s+){0,2}(?:metal|steel|needle|throat|brass)\s+plate|treadle|(?:foot\s+)?pedal|hand\s*wheel|presser\s+foot|bobbin", r"machine"),
                # "the reed gouges a long scar through the marks. The girl smooths the wet clay" (Mezopotamya'da yazıcı çırağı, 209. tur)
                (r"(?:(?:wedge|carved|wet|fresh)\s+)?(?:marks|wedges|signs)|(?:wet|damp|soft)\s+clay", r"tablet"),
                # "One side buckles, and the tall neck folds over" (çarktaki ıslak vazo, 210. tur)
                (r"side(?=\s+(?:buckles|collapses|sags|folds|caves|cracks|slumps)\b)|(?:(?:tall|long|slim|thin)\s+)?neck(?=\s+(?:folds|buckles|snaps|cracks|sags)\b)", r"vase|jar|pot|jug|bottle|bowl|pitcher|cup"),
                # "stitches the loose cloth back onto the tip of the rib" (şemsiyeci dede), "The wheel spins free ... under the dust on the frame" (bisiklet tamircisi, 248. tur): eşya sahnede hiç anılmıyordu
                (r"(?:bent\s+|last\s+|broken\s+|loose\s+|first\s+|next\s+)?ribs?", r"umbrella|parasol"),
                # "She brushes gold along the last crack" (altınla onarılan kâse, 249. tur): kâse o sahnede hiç anılmıyordu
                (r"(?:(?<=\balong the )|(?<=\binto the )|(?<=\bover the )|(?<=\bfills the )|(?<=\btraces the ))(?:(?:last|long|thin|fine|first|final|deep)\s+)?crack", r"bowl|plate|teapot|cup|pitcher"),
                (r"(?:front\s+|back\s+|rear\s+)?wheel(?=\s+(?:\w+ly\s+)?(?:spins|turns|wobbles|ticks|clicks|hums|stops)\b)|(?<=\bon the )frame|(?<=\balong the )frame", r"bicycle|bike|tricycle"),
                (r"runners", r"sled|sledge|sleigh"), (r"handlebars?|pedals", r"bicycle|bike|tricycle|motorcycle|motorbike|scooter|moped"), (r"oarlocks?|rowlocks?|stern|bow(?=\s+of\b)|(?:cracked\s+|broken\s+|heavy\s+|long\s+)?oars?", r"boat|rowboat|skiff|dinghy"),
                (r"(?:back|front|rear|passenger)\s+seat", r"car|taxi|truck|van|jeep|lorry|convertible|limousine"),
                (r"keys?|carriage|roller|(?:ink\s+)?ribbon", r"typewriter"), (r"(?:(?:red|rubber|soft)\s+){0,2}teat", r"bottle"), (r"bellows|(?:(?:pearl|top|white|black|sticky)\s+)?buttons?", r"accordion|bandoneon|concertina"),
                # "He shakes the green bag. A mouse jumps out of the longest pipe" (gaydacı, 1 Ocak)
                (r"(?:(?:green|red|tartan|leather|old)\s+){0,2}bag|(?:(?:long(?:est)?|short(?:est)?|wooden)\s+)?pipes?|chanter|drones?", r"bagpipes?"),
                # "the fringe catches fire", "sews a small bird into the burnt spot" (İsfahan'daki halıcı çırağı), "grabs the silver chain" (istasyondaki dul, 1 Ocak)
                (r"fringes?|(?:burnt|burned|scorched|torn|worn)\s+(?:spot|corner|edge|patch|hole)", r"carpet|rug|shawl|tapestry|blanket|flag|banner|quilt"),
                (r"(?:(?<=\bgrabs the )|(?<=\bholds the )|(?<=\bcatches the )|(?<=\bby the )|(?<=\bpulls the ))(?:(?:silver|gold|golden|brass|thin|fine|long)\s+)?chain", r"watch|locket|medallion|pendant|necklace|amulet|compass"),
                (r"long\s+(?:handle|shaft)|(?<=\bholds out the )(?:handle|shaft)", r"axe|ax|hammer|pickaxe|scythe|harpoon|spear|broom|shovel|rake"),
                (r"(?:(?<=\btouches the )|(?<=\bstrokes the )|(?<=\btaps the )|(?<=\bacross the )|(?<=\bover the )|(?<=\bunder the ))glaze", r"vase|bowl|plate|tile|teapot|jar|jug|pot|dish|cup"),
                (r"(?:green\s+|hard\s+|brown\s+)?shell|rind", r"melon|watermelon|coconut|egg|walnut"), (r"rind", r"cheese"),
                # "He pulls the thread, and the masts rise", "He rubs oil into the seat" (şişedeki gemi, saraç, 2 Ocak)
                (r"(?:(?:small(?:est)?|tiny|last|white|first|tall(?:est)?)\s+)?(?:masts?|sails?|hull|rigging)", r"ship|sailboat|galleon|schooner|clipper|frigate"), (r"seat|stirrups?|pommel|girth", r"saddle"), (r"handlebars?|tires?|front\s+wheel", r"bike|bicycle|motorcycle|motorbike|scooter|moped"), (r"saddle|starter|kickstand|throttle|exhaust",
                                                            r"motorcycle|motorbike|scooter|moped"), (r"lens|viewfinder|display|screen", r"camera"), (r"(?:(?:cracked|broken|dark|bright|glowing)\s+)?(?:screen|display)", r"phone|smartphone|tablet|laptop|computer|television|tv|monitor|watch"), (r"(?:bent|brass|metal|broken)\s+legs?", r"compass|"
                                                            r"tripod"), (r"(?:brass|metal|gilded|gold(?:en)?|iron)\s+frame", r"lens"), (r"(?:metal\s+|silver\s+)?(?:prongs|"
                                                            r"tines)", r"fork"), (r"(?:last\s+|next\s+|torn\s+)?(?:mesh|knot|meshes)|"
                                                            r"cork\s+floats", r"net"), (r"seal", r"letter|scroll|envelope"), (r"visor|"
                                                            r"plume", r"helmet"), (_TELLI_PARCA, _TELLI), (r"(?:big(?:ger|gest)|small(?:er|est)|larg(?:er|est)|last|first)\s+(?:piece|slice|half|chunk)",
                                                            r"loaf|bread|cake|pie|cheese|chocolate|pizza|watermelon|melon|simit|baklava|pumpkin"), (r"case|crown|dial|movement|mainspring|balance\s+wheel", r"watch"),
               (r"movement|mainspring|pendulum", r"clock|metronome"),
               # "draws a fine white line around the edge" (pastacının düğün pastası, 1 Ocak): krema, masanın kenarına sürülüyordu
               (r"(?:top\s+|last\s+|bottom\s+|first\s+|upper\s+|lower\s+)?(?:tiers?|layers?|frosting|icing)|(?<=around\sthe\s)edges?", r"cake|pie|tart"),
               (r"(?:torn\s+|broken\s+|last\s+|first\s+|next\s+|yellow\s+|yellowed\s+)?(?:spine|pages?|binding)", r"book|diary|notebook|journal|album|manuscript|codex|sketchbook|songbook|atlas|ledger|dictionary|tome"),
               (r"(?:brass\s+|silver\s+|"
                                                            r"round\s+)?case|needle|dial", r"compass"), (r"steering\s+wheel|dashboard|"
                                                            r"windshield|bumper", r"car|truck|van|taxi|bus|jeep"))
# "The cone of light slides over the bones", "The beam flares up again" (müzedeki bekçi, 1 Ocak): ışığı düşen el feneri karede yoktu
_FENER_ISIGI = re.compile(r"\b(the|his|her)\s+((?:white\s+|narrow\s+|bright\s+|thin\s+|round\s+)?(?:beam|cone)(?:\s+of\s+light)?)\b(?!\s+of\b)", re.I)
_TUTAR_ISIGI = re.compile(r"\b(?:swings?|raises?|lifts?|holds?(?:\s+up)?|lowers?|waves?|points?|aims?|hangs?|shines?|sets?\s+down|grabs?|hands?\s+(?:him|her))\s+(the\s+(?:(?:red|yellow|small|little|flickering|"
                          r"dim)\s+)?light)\b(?!\s+(?:bulb|switch|"
                          r"of|from)\b)", re.I)
_BOYADIGI = re.compile(r"\b(adds\s+(?:(?:an?|the|one|two|three|more|some|tiny|small|red|blue|gold|white|yellow|green|pink)\s+){0,2}(?:petals?|lea(?:f|ves)|stems?|flowers?|blossoms?|dots?|stars?|waves?|stripes?|lines?|birds?|branch(?:es)?|clouds?|scales?|feathers?)|"
                       r"(?:draws|paints|traces|outlines|fills\s+in)\s+(?:the\s+(?:edge|outline|tip|curve|middle|inside)\s+of\s+)?(?:an?|the|each|one|another)\s+(?:(?:last|first|next|fine|thin|tiny|small|blue|red|green|"
                       r"white|black|gold|golden|single|curved|delicate)\s+){0,2}(?:petals?|stems?|leaf|leaves|flowers?|tulips?|roses?|carnations?|borders?|rims?|branch|vine|bird|fish|star|pattern|line|dots?|eyes?|"
                       r"wings?|feathers?|scales?))\b"
                       r"(?!\s+(?:on|of|onto|across|around|along|over|in\s+the\s+(?:sand|air|dust|snow))\b)", re.I)
_EZGISI = re.compile(r"\b(?:an?|the|one)\s+(?:(?!(?:thank|love|love-)\b)[\w-]+,?\s+){0,2}?(?:notes?|melody|tune|tones?)\b(?!\s+(?:of|from|on|in\s+(?:his|her)\s+(?:hand|pocket))\b)(?=\s+(?:\w+ly\s+)?(?:trembles?|"
                     r"rises?|drifts?|floats?|fills?|rings?|hangs?|echo(?:es)?|"
                     r"escapes?|sounds?|reach(?:es)?|stops|dances?|wavers?|cracks?|fades?|begins|comes\s+out))", re.I)


def kurma_kolu(metin: str) -> str:
    """"He winds the crown of the music watch three turns" (saatçi, 268. tur): saatin kurma kolu başa takılan taç sanılır."""
    kurar = r"\b(winds?|winding|turns?|turning|twists?|pulls?)\s+the\s+(?:small\s+|tiny\s+|little\s+)?crown\b"
    metin = re.sub(kurar + r"\s+of\s+((?:the|his|her)\s+(?:[a-z]+\s+){0,2}?watch)\b", r"\1 the small winding knob on the side of \2", metin)
    saat = re.search(r"Key object:\s+the\s+((?:[a-z]+\s+)?watch),", metin)
    return re.sub(kurar + r"(?!\s+of\b)", rf"\1 the small winding knob on the side of the {saat[1]}", metin) if saat else metin


def esyayi_es_adiyla(metin: str) -> str:
    from otonom_denetci import _insan
    from otonom_kareler import _KUS_ADI, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    tarifler = {x for c in sahneler for x in c if re.match(r"Key object:\s+(?:the|an?|his|her)\s+[^,.]+,", x, re.I)}
    if len(tarifler) != 1:
        return metin
    tarif = tarifler.pop()
    ad = re.match(r"Key object:\s+(?:the|an?|his|her)\s+([^,.]+),", tarif, re.I)[1].strip()
    bas, ortak = ad.split()[-1].lower(), yinelenen(sahneler)
    yerler = [[k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)] for c in sahneler]
    olaylar = " ".join(c[k] for c, o in zip(sahneler, yerler) for k in o)
    oteki = " ".join({x for c in sahneler for x in c if x != tarif and (x in ortak or re.match(r"(?:Second|Third)\s+character:", x))})
    esler = [y for neler, es in _ESYA_ESI if re.fullmatch(neler, bas) for y in es.split("|") if y != bas]
    if bas == "tablet" and re.search(r"\b(?:potter|pottery|kiln)\b", f"{oteki} {sahneler[0][0]}", re.I):          # "the potter shapes the clay with his fingertips" (Ur'daki çömlekçi, 1 Ocak): çarktaki kil tablet değildir
        esler.remove("clay")
    # "the letter, a small lead letter block ... his nose almost on the paper" (1560'ta matbaa, 2 Ocak): kurşun harf kâğıt değildir
    if bas == "letter" and re.search(r"\b(?:lead|metal|iron|brass|bronze|wooden|neon|stone|plastic|block|type|tile|magnet)\b", tarif, re.I):
        esler = [y for y in esler if y not in ("paper", "envelope", "message", "note")]
    # "points the telescope at the window. His finger taps the glass" (hasta oğlan, 1 Ocak): dokunulan camdır, dürbün değil
    if "glass" in esler and bas != "lens" and re.search(r"\b(?:windows?|windowpanes?|panes?|tank|aquarium|greenhouse|mirror|showcase|display\s+case|cabinet|porthole|windshield)\b", f"{oteki} {olaylar}", re.I):
        for c, o in zip(sahneler, yerler):
            for k in o:
                c[k] = re.sub(r"\b((?:taps?|touches|against|on|behind|through|breaks|wipes|at|from|knocks\s+on)\s+the\s+)glass\b", r"\1gla~ss", c[k], flags=re.I)
    # "Three cuts with the blade" (Anadolu'da fırıncı, 242. tur): hamuru kesen küreğin ağzı değildir
    for c, o in zip(sahneler, yerler) if re.fullmatch(r"peel|shovel|oar|paddle|spade", bas) else ():
        for k in o:
            c[k] = re.sub(r"\b((?:cuts?|slashes|slices|scores)\b[^.]*?\b(?:the|a)\s+)blade\b", r"\1bla~de", c[k], flags=re.I)
    # "a round loaf of raw dough ... He breaks the golden loaf in two, steam curling up" (fırıncı, 263. tur): pişen ekmek hamur değildir, çiğ hamurun tarifi de o sahneye girmez
    for c, o in zip(sahneler, yerler) if bas in ("dough", "batter") else ():
        pismis = False
        for k in o:
            c[k], kac = re.subn(r"\b((?:golden|baked|finished|warm|hot|steaming|crusty|browned|brown|fresh)\s+(?:(?:golden|brown|crusty|round|warm)\s+)?(?:lo|bre|bu))(af|aves|ad|ns?)\b", r"\1~\2", c[k], flags=re.I)
            pismis = pismis or bool(kac)
        if pismis and tarif in c and not re.search(rf"\b{bas}\b", " ".join(c[k] for k in o), re.I):
            c[c.index(tarif)] = ""
    # "He stretches the first string and turns the peg": "the first string of the violin" anilmayan_esya'dan gelir, burguya ikinci kez yazılmaz
    for c, o in zip(sahneler, yerler) if re.fullmatch(_TELLI, bas) else ():
        if o and re.search(r"\bthe\s+(?:[a-z]+\s+)?strings?\b", c[o[0]], re.I):
            for k in o:
                c[k] = re.sub(r"\b(the\s+pe)(gs?)\b", r"\1~\2", c[k], flags=re.I)
    # "the figure, a small stone angel with one broken wing ... She sets the angel into the niche" (heykelcinin kızı), "the train, a tin toy train ... The toy runs under the cupboard" (ikizler, 1 Ocak)
    parcalar = [x.split() for x in re.split(r"\b(?:with|of|on|in|made|painted|carved|wrapped|covered|filled|tied|folded|decorated|wearing|worn|that|and|without)\b", tarif.split(",", 1)[1].strip(" ."))[0].split(",") if x.strip()]
    # "a heavy, arm-long iron baseball bat": virgülden önceki sıfat eşyanın adı değildir
    govdesi = next((x for x in parcalar if len(x) > 2), (parcalar or [[]])[0])
    if re.fullmatch(r"puppet|marionette|doll|figurine|statuette", bas) and govdesi and _insan(f"The {govdesi[-1]}."):
        govdesi = []          # "the puppet, a wooden knight on strings": onu anilmayan_esya "the knight puppet" yapar
    esler += [y for y in govdesi[-1:] if y.lower() != bas and len(govdesi) > 1 and re.fullmatch(r"[a-z]{3,}", y) and not re.fullmatch(_RENK_SOZU + r"|heavy|massive|large|huge|big|small|tiny|long|short|round|old|"
                                                            r"ancient|worn|simple|plain|thin|thick|iron|steel|glass|wooden|leather", y)] + ["toy"] * bool(re.search(r"\btoy\b", tarif, re.I) and "toy" not in esler and bas != "toy")
    # "a round red silk lantern ... The duck pushes the red ball farther away" (Hoi An'da fenerci, 2 Ocak): suda yüzen top değil fenerdir
    esler += ["ball"] * bool(re.search(r"\b(?:round|spherical|ball-shaped)\b", re.split(r"\bwith\b", tarif)[0], re.I) and re.fullmatch(
        r"lantern|lamp|balloon|buoy|bauble|ornament|pumpkin|melon|watermelon|cabbage|coconut|cheese|stone|globe|lifebuoy|cushion|bread|loaf|bomb|planet|moon", bas) and "ball" not in esler)
    # "a golden brooch shaped like a swallow ... turns the bird toward the lamp" (kuyumcu, 1 Ocak): gerçek kırlangıç ayrıca "a real swallow" diye yazılır
    bicim = (re.search(r"\b(?:shaped\s+like|in\s+the\s+shape\s+of)\s+an?\s+(?:[\w-]+\s+)?([a-z]+)(?=\s*[,.]|\s+(?:with|and|on|in|of|made|that|holding)\b)", tarif, re.I) or re.search(r"\b(star|heart|crescent|moon|"
                                                            r"sun|fish|bird|leaf|flower|shell|lion|horse|dragon|butterfly)-shaped\b", tarif, re.I) or ("", ""))[1].lower()
    # "a red paper kite shaped like a carp ... frees the paper fish" (uçurtmacı nine, 1 Ocak)
    esler += [bicim, *["bird"] * (bicim in _KUS_ADI | {"swallow"}), *["fish"] * bool(re.fullmatch(r"carp|koi|goldfish|trout|salmon|tuna|swordfish|catfish|pike|shark", bicim))] if bicim and bicim != bas else []
    # "a blue glazed beetle amulet ... He lays the beetle on his palm" (kazı yeri, 2 Ocak): avuçta canlı böcek değil muska vardır
    if not bicim and re.fullmatch(r"amulet|brooch|pendant|ring|necklace|locket|charm|talisman|medallion|earring|bracelet|figurine|statuette|whistle|ornament", bas) and (m := re.search(rf"\b([a-z]+)\s+{bas}\b", tarif.split(",", 1)[1], re.I)) and canli_hayvan(
            f"a {m[1]}") and not re.search(rf"\b{m[1]}s?\b", oteki, re.I):
        bicim = m[1].lower()
        esler += [bicim]
    # "a black stone bull's head vessel ... The child holds the bull's head above her own", "throws herself under the falling bull" (Girit'teki çömlekçi, 1 Ocak): avluya gerçek bir boğa çiziliyordu
    if (basli := re.search(r"\b([a-z]+)['’]s?\s+head\s+(?:vessel|cup|jug|mug|mask|statue|ring|knocker|helmet|goblet|bowl|brooch|seal|pendant)\b", tarif, re.I)) and not re.search(rf"\b{basli[1]}s?\b", oteki, re.I):
        bicim = bicim or basli[1].lower()
        esler += [rf"{basli[1]}['’]s\s+head", basli[1]]
        for c, o in zip(sahneler, yerler):
            for k in o:
                c[k] = re.sub(r"\b((?:above|over|beside|against|near)\s+(?:his|her)\s+own)\b(?!\s+[a-z]+)|\b((?:above|over|beside|against|near)\s+(?:his|her)\s+own)(?=\s+(?:with|and|as|in|"
                              r"on)\b)", lambda m: f"{m[1] or m[2]} head", c[k], flags=re.I) \
                    if re.search(rf"\b{basli[1]}['’]s\s+head\b", c[k], re.I) else c[k]
    olaylar = re.sub(rf"\b(?:an?|the)\s+(?:real|living|live)\s+{bicim}\b|\b(?:one|a)\s+{bicim}\s+is\s+missing\b", "", olaylar, flags=re.I) if bicim else olaylar
    # "He holds a stub so short that it slips from his fingers" (köy okulu, 1 Ocak): tutulan, filmin kalemidir
    if bas == "pencil" and len(re.findall(r"\bstubs?\b", olaylar, re.I)) == 1:
        for c, o in zip(sahneler, yerler):
            for k in o:
                if (m := re.search(r"\b(?:holds|grips|picks\s+up|takes|writes\s+with|clutches)\s+(a\s+(?:tiny\s+|short\s+|yellow\s+|little\s+)?(?:pencil\s+)?stub)\b", c[k], re.I)):
                    c[k] = f"{c[k][:m.start(1)]}the {ad}{c[k][m.end(1):]}"
                    if tarif not in c:
                        c.insert(o[0], tarif)
                        o[:] = [y + 1 for y in o]
                    break
    # başka bir kalem, tüy ya da çanta varsa "the pen" o olabilir
    # "trunks and old toys" mekân tarifinde kalabalıktır, "The toy runs under the cupboard" ise trendir
    # "a mother ... wool socks", "a studio with paper screens": yalnız neyden yapıldığını söyler, "the soft wool" yine battaniyedir
    esler = [y for y in esler if not re.search(rf"\b{y}{'' if y in ('toy', 'plant') else 's?'}\b" + (r"(?=\s*(?:[,.;!?]|$)|\s+(?:and|or|on|in|at|of|with|under|behind|near|beside|over|from|to|is|lies|stands|"
                                                            r"hangs)\b)" if y in ("wool", "paper", "cloth", "fabric", "glass", "metal", "steel") else ""), oteki, re.I) and not re.search(rf"\b(?:an?|another|his|her|its|their|two|"
                                                            rf"three|some|many|every|each|no|"
                                                            rf"one)\s+(?:[\w-]+\s+){{0,2}}?{y}s?\b|\b{y}s\b", olaylar, re.I)]
    # "pushes the green door in front of him like a raft. ||| He pulls the raft toward the church tower" (sel baskını, 1 Ocak)
    benzeri = {y.lower() for y in re.findall(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(bas)}\b[^.]*?\blike\s+an?\s+(?:[\w-]+\s+)?(raft|boat|sled|sledge|shield|umbrella|ladder|bridge|blanket|cradle|flag|tent|sail|"
                                             rf"stretcher|stick|bowl)\b", olaylar, re.I)}
    esler += [y for y in benzeri if y not in esler and not re.search(rf"\b{y}s?\b", oteki, re.I) and len(re.findall(rf"(?<!like )\ban?\s+(?:[\w-]+\s+)?{y}\b", olaylar, re.I)) == 0]
    # "a black tea bowl with a crack filled with gold. ... paints the gold into the crack" (Kyoto'daki çay ustası, 1 Ocak): altın kâsenin kendisi değil
    tarif_ozu = re.sub(r"\b(?:with\s+(?!(?:an?\s+)?(?:gold(?:en)?|silver|bronze|brass)\s+(?:body|case))|filled\b|decorated\b|painted\b|trimmed\b|inlaid\b).*", "", tarif, flags=re.I)
    yontu = re.fullmatch(r"figure|statue|statuette|figurine|sculpture|carving|angel|mask|puppet|doll", bas)
    maden = next((y for y, z in (*((y, y) for y in ("stone", "marble", "clay") if yontu), *((("wood", r"(?:drift)?wood(?:en)?"),) if benzeri or yontu or bas in ("raft", "sled", "rowboat") else ()),
                             ("gold", r"gold(?:en)?"), ("silver", r"silver"), ("bronze", r"bronze"), ("brass", r"brass"), *((("steel", r"steel"), ("iron", r"iron")) if re.fullmatch(r"helmet|sword|dagger|armor|"
                                                            r"armour|shield|katana|saber|axe|chisel|hammer|anchor|sickle|blade|knife|scythe|horseshoe", bas) else ())) if re.search(rf"\b{z}\b", tarif_ozu, re.I) and not re.search(rf"\b{y}\b", oteki, re.I)), "")
    nitelik = [y for y in re.findall(r"[a-z]+", tarif.split(",", 1)[1].lower()) if re.fullmatch(rf"{_RENK_SOZU}|gold(?:en)?|silver|red|blue|green|white|black|brown|round|small|tiny|little|old|glass|metal|wooden|shiny|glowing|"
                                                            r"broken|brass|bronze|copper|iron|steel|leather|stone|clay", y)]
    nitelik += re.findall(r"\b(?:carved|made|cut|woven|molded|shaped|whittled)\s+(?:from|of|out\s+of)\s+([a-z]{3,})\b", tarif.lower())          # "a small horse carved from salt ... sets the salt figure on her back" (tuz madeni, 1 Ocak)
    sifat = "|".join(sorted({*nitelik, *(re.escape(y) for y in govdesi[1:-1]), *(
        "little small old tiny precious heavy golden silver shiny broken worn ancient lost stolen strange glowing falling "
        "spinning flying dripping dusty dirty crumpled full soaked sticky soft cold torn folded open bent cracked muddy wet scratched whirring ticking humming buzzing rattling clicking trembling shaking creaking ringing steaming smoking sputtering "
        "gleaming shining sparkling shimmering glinting rusty rusted dented battered chipped faded scorched charred silent still warm hot frozen empty swaying rocking sinking drifting".split()),
        *(["big", "huge", "giant"] if re.search(r"\b(?:big|huge|giant|enormous|gigantic|massive)\b|\bsize\s+of\b", tarif, re.I) else [])}))          # "The big lamp is dark": fenerin büyük lambası eldeki küçük fener değildir
    # "an enormous golden pie with a pastry crown ... the pastry crown on his head" (şölendeki uşak, 2 Ocak): "the pie crown" oluyordu
    parcasi = "".join(f"|{y}" for y in {y.lower() for y in re.findall(rf"\b(?:{'|'.join(esler)})\s+([a-z]+)\b", tarif, re.I)} - {"with", "and", "in", "on", "of", "that", "made", "from"}) if esler else ""
    kaliplar = [rf"\b(the)\s+(?:(?:{sifat}),?\s+){{0,3}}?(?:{'|'.join(esler)})\b(?![-]|['’](?!s\b)|\s+(?:{re.escape(bas)}|shop|maker|seller|box|"
                rf"case{parcasi})\b)"] if esler else []
    # "She turns the finished piece in the morning light" (çömlekçi, 1 Ocak)
    kaliplar += [r"\b(the\s+(?:finished|completed|repaired|restored|mended))\s+(?:piece|work)\b"] if not re.search(r"\bpieces?\b", oteki, re.I) else []
    # "He blows the dust from the back of the set" (radyo tamircisi, 218. tur): rafta "old sets" durması tezgâhtakini saklamasın
    kaliplar += [r"\b(the)\s+set\b(?!\s+(?:of|up|design|piece)\b)"] if bas == "radio" and "set" not in esler and not re.search(r"\b(?:an?|another)\s+(?:[\w-]+\s+)?set\b", f"{oteki} {olaylar}", re.I) else []
    kaliplar += [rf"\b(the)\s+{maden}\b(?=\s*(?:[.,;!]|$)|\s+(?:and|as|while|glows?|gleams?|shines?|glitters?|flash(?:es)?|glints?|catch(?:es)?|groans?|hums?|rings?|sings?|creaks?|rises?|trembles?|shudders?|between|(?:in|with|under|against)\s+(?:his|her|its)|with\s+an?|(?:into|"
                 rf"onto|from|through|across)\s+(?:the|his|her|its))\b)"] if maden else []
    # "The musician packs his instrument with slumped shoulders" (sokak çalgıcısı ve akordeonu, 1 Ocak)
    kaliplar += [r"\b(the|his|her)\s+(?:(?:old|beloved|silent|precious)\s+)?instrument\b(?!\s*(?:case|maker|shop|panel))"] if re.fullmatch(_CALGI, bas, re.I) and not re.search(r"\binstruments?\b", oteki, re.I) and not re.search(
        r"\binstruments\b|\b(?:an?|another|other)\s+(?:[\w-]+\s+)?instrument\b", olaylar, re.I) else []
    # "The instrument settles and points to the window" (haritacının pusulası, 1 Ocak)
    kaliplar += [r"\b(the|his|her)\s+(?:(?:old|little|brass|precious|delicate)\s+)?instrument\b(?!\s*(?:case|maker|shop|panel))"] if re.fullmatch(r"compass|telescope|sextant|astrolabe|barometer|thermometer|spyglass|"
                                                            r"theodolite|metronome|fork", bas) and not re.search(r"\binstruments?\b", oteki, re.I) else []
    # "He puts the humming steel against her wrist" (akortçunun çatalı, 1 Ocak)
    kaliplar += [r"\b(the)\s+(?:humming|ringing|vibrating|singing|trembling)\s+(?:steel|metal|fork|silver|brass|bronze)\b"] if bas in ("fork", "bell", "gong", "triangle", "bowl", "cymbal") else []
    # "She stands at the railing and swings the red light from side to side" (fenercinin kızı, 2 Ocak): sallanan ışık değil fenerdir
    kaliplar += [r"(?:(?<=\bswings )|(?<=\bwaves )|(?<=\braises )|(?<=\blifts )|(?<=\blowers )|(?<=\bcarries )|(?<=\bholds up ))(the)\s+(?:(?:red|green|yellow|white|blue|small|little|heavy)\s+)?light\b(?!\s*(?:bulb|switch))"] if re.fullmatch(r"lantern|lamp|torch|flashlight|candle", bas) else []
    # "The stonecutter puts down his tool" (piramitteki taş ustası, 1 Ocak)
    kaliplar += [r"\b(the|his|her)\s+(?:(?:red|blue|yellow|orange|black|green|heavy|old|sharp|long|rusty|steel|iron|bronze|brass|copper|silver|wooden)\s+)?tool\b(?!\s*(?:box|belt|bag|kit|shop|shed))"] if (re.fullmatch(r"pliers|tongs|crowbar|drill|scissors|shears|"
                                                            r"tweezers|chisel|hammer|axe|saw|brush|paintbrush|file|trowel|sickle|scythe|pickaxe|shovel|spade|wrench|screwdriver|scalpel|"
                                                            r"awl|plane|rake|hoe", bas) or re.search(r"\b(?:wheel|nail|glue|heat|impact|spray|staple)\s+gun$", ad, re.I)) and not re.search(r"\btools\b", f"{oteki} {olaylar}", re.I) else []
    # "She weighs the red giant in her gloved hands", "cuts the crooked thing in half" (çatıdaki dev domates), "each with one hand on the yellow rubber" (yüzme hocasının halkası, 1 Ocak)
    renkli = "|".join(y for y in nitelik if re.fullmatch(rf"{_RENK_SOZU}|gold(?:en)?|silver|black|white|red|blue|green|brown", y))
    kaliplar += [rf"\b(the)\s+(?:{renkli})\s+giant\b(?=\s*[.,;!]|\s+(?:in|on|from|with|against|to|into|onto|under|over|and)\b)"] if renkli and re.search(
        r"\b(?:huge|giant|enormous|gigantic|massive)\b|\bsize\s+of\b", tarif, re.I) and not re.search(r"\bgiants?\b", oteki, re.I) else []
    for y in re.findall(r"\b(rubber|wood|paper|silk|wool|velvet|plastic|tin|copper|brass|porcelain|crystal|ivory)\b", tarif_ozu.split(",", 1)[-1], re.I) if renkli else ():
        kaliplar += [rf"\b(the)\s+(?:{renkli})\s+{y}\b(?=\s*[.,;!]|$)"] if not re.search(rf"\b{y}\b", oteki, re.I) else []
    # "A snake lies curled around the rubber" (top oyuncusu, 1 Ocak)
    kaliplar += [r"\b(the)\s+rubber\b(?=\s*[.,;!]|$)"] if re.fullmatch(r"ball|ring|duck|tire|tyre|boot|raft", bas) and re.search(r"\brubber\b", tarif, re.I) and not re.search(r"\brubber\b", oteki, re.I) else []
    nitelik += [y for y in re.findall(r"[a-z]+", " ".join(govdesi[:-1]).lower()) if y not in nitelik and y not in ("the", "an", "and", "his", "her")]
    kaliplar += [rf"\b(the)\s+(?:{'|'.join(sorted({*nitelik, 'little', 'small', 'tiny', 'precious', 'heavy', 'shiny', 'strange', 'old', 'glittering'}))})\s+(?:thing|object|treasure|"
                 rf"item)\b"] if not re.search(r"\b(?:thing|object|treasure|item)s?\b", oteki, re.I) else []
    # "She throws the thing aside and grabs a long iron bar" (yarış tamircisinin tabancası, 1 Ocak)
    kaliplar += [r"(?:(?<=\bthrows )|(?<=\bdrops )|(?<=\blifts )|(?<=\bgrabs )|(?<=\bholds )|(?<=\bflings )|(?<=\btosses )|(?<=\bshakes )|(?<=\braises )|(?<=\bhurls )|(?<=\bpicks up )|(?<=\bputs down ))(the)\s+thing\b"] \
        if not re.search(r"\bthings?\b", oteki, re.I) and not re.search(r"\ban?\s+(?:[\w-]+\s+)?thing\b", olaylar, re.I) else []
    # "rolls a silver piece over his knuckles" (sihirbazın parası), "stops in front of a black thing on three legs" (penguen ve kamera), "picks up a clay pot and brushes off the dust" (seradaki robotun fidanı, 1 Ocak)
    kaliplar += [r"\b(an?|the)\s+(?:(?:old|large|little|shiny|worn|round)\s+)?(?:gold(?:en)?|silver|copper|bronze)\s+piece\b(?!\s+of)"] if bas == "coin" else []
    renkler = [y for y in nitelik if re.fullmatch(rf"{_RENK_SOZU}|brass|copper|bronze|iron|steel|silver|gold|golden|wooden|leather|glass|stone|metal|porcelain|ivory", y)]          # "pulls a brass thing from his pocket" (denizaltı, 1 Ocak)
    kaliplar += [rf"\b(an?)\s+(?:{'|'.join(renkler)})\s+(?:thing|object)\b"] if renkler and not re.search(r"\b(?:thing|object)s?\b", oteki, re.I) else []
    kabi = re.search(r"\bin\s+an?\s+(?:([\w-]+)\s+)?(pot|vase|jar|cage|bowl)\b", tarif, re.I)
    if kabi and re.fullmatch(r"seedling|sapling|sprout|plant|flower|rose|cactus|bonsai|orchid|tulip|sunflower|goldfish|canary|firefly|butterfly|"
                             r"bird", bas) and not re.search(rf"\b{kabi[2]}s?\b", oteki, re.I) and not re.search(rf"\b{kabi[2]}s\b", olaylar, re.I):
        # "stops the glass with its wheel" (Mars'taki fasulye fidesi, 1 Ocak): cam, içinde durduğu kavanozdur
        cami = "|glass" if (kabi[1] or "").lower() == "glass" and not re.search(r"\bglass|\bwindows?\b", oteki, re.I) else ""
        for c, o in zip(sahneler, yerler):
            if not re.search(rf"\b{re.escape(bas)}s?\b", " ".join(c[k] for k in o), re.I):
                for k in o:
                    if (m := re.search(rf"\b(?:an?|the)\s+(?:(?:{re.escape(kabi[1] or kabi[2])}\s+)?{kabi[2]}{cami})\b(?!\s+(?:of|with(?!\s+(?:its|his|her|the)\b)|{kabi[2]}|wall|door|dome)\b|['’-])", c[k], re.I)):
                        c[k] = f"{c[k][:m.start()]}{'The' if not m.start() else 'the'} {ad} in its {m[0].split(' ', 1)[1]}{f' {kabi[2]}' * m[0].lower().endswith('glass')}{c[k][m.end():]}"
                        if tarif not in c:
                            c.insert(o[0], tarif)
                            o[:] = [y + 1 for y in o]          # "The jar rolls down the slope. The seedling shakes inside": araya giren tarif son cümleyi atlatıyordu
                        break
    # "The sailor wakes up and stares at the flame" (buz evindeki taş kandil, 1 Ocak): başka ateşin olmadığı filmde alev kandilindir
    alevi = re.fullmatch(r"lamp|lantern|candle|torch", bas) and not re.search(r"\b(?:fires?|fireplace|hearth|campfire|bonfire|torch(?:es)?|candles?|stove|forge|furnace|lamps|lanterns|embers)\b", re.sub(rf"\bthe\s+(?:[a-z]+\s+)?{re.escape(bas)}\b", "", f"{oteki} {olaylar}", flags=re.I), re.I)
    # üstü boyanan eşya: bir tabak, çini, tuval
    boyanan = re.fullmatch(r"plate|bowl|vase|tile|cup|mug|jug|pitcher|pot|jar|dish|egg|canvas|fan|mask|doll|eggshell|box|chest|kite|sign|panel", bas) and re.search(r"\b(?:\w*-)?painted\b|\bblank\b|\bunpainted\b|\bpainting\b", tarif, re.I) or re.fullmatch(
        r"umbrella|parasol|lantern|fan|kite|screen|drum|boat|cradle|scroll", bas) and re.search(r"\b(?:paper|white|plain|silk|wooden)\b", tarif, re.I) and re.search(r"\b(?:brush|paint)\b(?!\s+the\s+(?:dust|snow|dirt))", olaylar, re.I)
    # "The neck holds", "The lights glitter in the wing" (buzdan kuğu, 1 Ocak): canlı hayvanın olmadığı filmde hayvan heykelinin parçaları onundur
    heykeli = bas in {*_KUS_ADI, "horse", "dragon", "lion", "elephant", "deer", "stag", "fish", "dolphin", "whale", "bear", "wolf", "fox", "cat", "dog", "unicorn", "turtle", "swan"} and not canli_hayvan(
        re.sub(r"^Key object:\s+", "", tarif)) and not canli_hayvan(sahneler[0][0]) and not any((m := _YAN_TARIFI.match(x)) and canli_hayvan(m[1]) for c in sahneler for x in c)
    gecti, kesin = False, "|".join([*(p for p, neler in _KESIN_PARCA if re.fullmatch(neler, bas)), *["flame|wick"] * bool(alevi),
                                 # "a heavy iron ankle ring with a broken lock ... She kneels in the straw and looks at the lock" (Racastan'daki prenses, 2 Ocak)
                                 *[y.lower() for y in re.findall(r"\bwith\s+an?\s+(?:[\w-]+\s+){0,2}?(lock|padlock|latch|label|clasp|buckle|rope)\b", tarif, re.I) if not any(re.search(rf"\b{y}\b", z := " ".join(c[k] for k in o), re.I) and re.search(
                                     r"\b(?:doors?|gates?|chests?|boxes|box|drawers?|cabinets?|bottles?|jars?)\b", z, re.I) for c, o in zip(sahneler, yerler))],
                                 *[y for y in ("wing", "wings", "neck", "beak", "tail", "head", "mane", "trunk", "antlers", "fin") if heykeli and not re.search(rf"\b{y}s?\b", oteki, re.I)]])
    for c, o in zip(sahneler, yerler):
        burada = re.search(rf"\b{re.escape(bas)}s?\b", " ".join(c[k] for k in o), re.I)
        degisti = False
        # "He hammers the glowing blade on the anvil" (kılıç ustası): dövülen demir daha kılıç değildir, kabzasıyla çizilmesin
        doven = re.search(r"\b(?:anvil|forge|furnace|molten|red-hot|glowing\s+(?:blade|steel|metal))\b", " ".join(c[k] for k in o), re.I)
        for k in o:
            yeni = c[k]
            # "She draws the knife and slides the blade under the mesh": adı cümlede varken parçasının sözü kalır
            for kalip in kaliplar if not doven and "already broken in two" not in yeni and not re.search(rf"\b{re.escape(bas)}s?\b", yeni, re.I) else ():
                # "the medicine, a small leather pouch ... the strap of the pouch": kabın sözü kalır, içindekinin adı önüne yazılır
                yeni = re.sub(kalip, lambda m: f"{'the' if m[1] in ('a', 'an') else 'The' if m[1] in ('A', 'An') else m[1]} {ad}" + (f" {m[0].split()[-1]}" if re.search(r"(?:pouch|bag|(?<!squeeze)box|case|chest|"
                                                            r"basket|satchel|sack|jar|bottle|vial|"
                                                            r"crate)$", m[0], re.I) and not re.search(r"(?:pouch|bag|backpack|satchel|suitcase|briefcase|duffel|box|case|chest|basket|sack|jar|bottle|vial|flask|"
                                                            r"potion|thermos|canteen|crate|package|parcel|gift|present)$", bas) else ""), yeni, flags=re.I)
            # "The wick catches. ||| He swings the light in a wide arc" (demiryolu kulübesi, 2 Ocak): adı geçmese de tarifi önceki karede duran fenerdir
            if bas in ("lantern", "lamp", "torch", "flashlight", "headlamp") and (gecti or burada or any(tarif in y for y in sahneler[:sahneler.index(c)])) and (m := _TUTAR_ISIGI.search(yeni)):
                yeni = f"{yeni[:m.start(1)]}the {ad}{yeni[m.end(1):]}"
            # "She pulls it out, and water runs from the silk. The old man lights it anyway" (Hoi An'da fenerci, 2 Ocak): yakılan, sudan çekilen fenerdir
            if re.fullmatch(r"lantern|lamp|candle|torch", bas) and (gecti or burada) and (m := re.search(r"\b(?:re)?lights\s+(it)\b(?!\s+up\b)", yeni)) and not any(re.search(r"\b(?:stove|fire|pipe|cigarette|match|fuse)\b", c[j], re.I) for j in o):
                yeni = f"{yeni[:m.start(1)]}the {ad}{yeni[m.end(1):]}"
                if not burada and (ceken := next(((j, y) for j in o if j < k and (y := re.search(r"\b(?:pulls|lifts|fishes|scoops|takes|catches|grabs|picks)\s+(it)\b", c[j]))), None)):
                    c[ceken[0]] = f"{c[ceken[0]][:ceken[1].start(1)]}the {ad}{c[ceken[0]][ceken[1].end(1):]}"
            # "He wipes the soot off the red glass with his sleeve" (aynı film): silinen cam pencerenin değil fenerindir
            if bas in ("lantern", "lamp") and not burada and not degisti and not re.search(r"\b(?:windows?|windowpanes?|panes?|mirror|greenhouse|showcase|cabinet|porthole|windshield|goggles|glasses)\b", f"{oteki} {olaylar}", re.I):
                yeni = re.sub(r"\b((?:wipes|rubs|polishes|cleans|brushes|blows|scrubs|scrapes)\s+(?:the\s+|a\s+)?(?:(?:soot|dust|grime|frost|ash|dirt|snow|film\s+of\s+\w+)\s+(?:off|from)\s+)?the\s+(?:(?:red|green|blue|cracked|"
                              r"cloudy|sooty|blackened|dusty|curved|round)\s+)?glass(?:\s+(?:chimney|globe|pane))?)\b(?!\s+(?:of|jar|door|bowl|case|counter|eyes?|wall|bottle)\b)", rf"\1 of the {ad}", yeni, count=1, flags=re.I)
            if bas in ("flashlight", "headlamp", "torch") and not burada and not degisti and not re.search(r"\b(?:lighthouse|headlights?|spotlight|searchlight|moon)\b", f"{oteki} {yeni}", re.I):
                yeni = _FENER_ISIGI.sub(lambda m: f"{m[1]} {m[2]} of the {ad}", yeni, count=1)
            # "The ram stops in front of her and chews. The man plays again, up to his knees in water" (yalakta akordeon çalan adam, 2 Ocak): çalınan akordeon karede yoktu
            if gecti and not burada and not degisti and re.fullmatch(_CALGI, bas) and (m := _YALIN_CALAR.search(yeni)) and not re.search(rf"\b(?:{_CALGI}|piano|drums?|radio|gramophone)\b", " ".join(c[j] for j in o), re.I):
                yeni = f"{yeni[:m.end()]} the {ad}{yeni[m.end():]}"
            # "He takes a shallow breath and a thin note trembles in the air" (hastanede mızıka çalan dede, 1 Ocak)
            if gecti and not burada and not degisti and (re.fullmatch(_CALGI, bas) or re.fullmatch(r"music\s+box|gramophone|phonograph|radio|jukebox", ad, re.I)) and (m := _EZGISI.search(yeni)) and not re.search(rf"\b(?:{_CALGI}|piano|drums?|radio|gramophone|sings?|hums?|whistles?|"
                                                            rf"voice)\b", " ".join(c[j] for j in o), re.I):
                yeni = f"{yeni[:m.end()]} of the {ad}{yeni[m.end():]}"
            # "draws the edge of a petal", "paints the stem in one stroke" (Kütahya'daki çini ustası, 1 Ocak): boyanan tabak yakın çekimde yoktu
            if not burada and not degisti and boyanan:
                yeni = _BOYADIGI.sub(rf"\1 on the {ad}", yeni, count=1)
            # "the scientist films him from the bank" (ormandaki oğlan, 207. tur): çeken kadının elinde kamera yoktu
            if not burada and not degisti and re.fullmatch(r"camera|camcorder|smartphone|phone", bas):
                yeni = re.sub(r"\b((?:films|photographs)\s+(?:him|her|it|them|(?:the|an?|his|her)\s+(?:(?!(?:from|with|on|in|at|as|and|through|of)\b)[\w-]+\s*){1,3}?(?:of\s+(?:the\s+)?[\w-]+)?))(?=\s*(?:[,.]|\b(?:from|on|in|at|as|and|through)\b))",
                              lambda m: f"{m[1].rstrip()} with the {ad}" + " " * m[1].endswith(" "), yeni, count=1)
            # "She hauls them in, hand over hand" (deniz fenerindeki kadın, 206. tur): çekilen halat karede yoktu
            if not burada and not degisti and bas in ("rope", "line", "chain", "cable", "cord") and not re.search(rf"\b{bas}\b", yeni, re.I):
                yeni = re.sub(r"\b(pulls?|hauls?)(?=\s+together,\s+hand\s+over\s+hand\b)", rf"\1 the {ad}", _CEKER.sub(rf"\1 by the {ad}", yeni, count=1), count=1)
            # "the three of them drift past the half-sunken bus" (sel baskını, 204. tur): kayık anılmayınca üçü suda yüzüyordu
            if not burada and not degisti and bas in _YUZEN:
                yeni = _SUZULUR.sub(lambda m: f"{m[1]} {'on' if bas in ('raft', 'sled', 'sledge') else 'in'} the {ad}", yeni, count=1)
            # "They pull at both ends, their heels digging into the ground" (çamurdaki fil yavrusu, 1 Ocak): çekilen battaniye karede yoktu
            if gecti and not burada and not degisti and re.fullmatch(r"rope|blanket|scarf|ribbon|net|sheet|rug|carpet|tarp|ladder|pole|plank|shawl|chain|stretcher", bas) and not re.search(r"\b(?:rope|branch|stick|table|pole|"
                                                            r"log|cloth)\b", yeni, re.I):
                yeni = re.sub(r"\b(both\s+ends|(?<!\bin\s)(?<!\bat\s)(?<!\bby\s)(?<!\buntil\s)(?<!\bto\s)the\s+(?:other\s+|free\s+|loose\s+)?end)\b(?!\s+of\b)", rf"\1 of the {ad}", yeni, count=1, flags=re.I)
            # "He dips the spoon and stops halfway to his mouth" (1640'ta çeşnici, 2 Ocak): kaşığın daldığı kâse karede yoktu
            if gecti and not burada and not degisti and bas in ("bowl", "pot", "cauldron", "jar", "cup", "kettle", "bucket", "vat", "inkwell", "pail", "jug"):
                yeni = re.sub(r"\b(dips\s+(?:the|a|his|her)\s+(?:[a-z]+\s+)?(?:spoon|ladle|finger|bread|quill|pen|brush|cloth|sponge))(?=\s*[.,;]|\s+(?:and|again)\b)", rf"\1 into the {ad}", yeni, count=1, flags=re.I)
            if bas in ("cake", "pie", "cupcake") and not degisti and re.search(r"\bcandles?\b", tarif, re.I):          # "He lights the candle and shields it with his palm" (gemi aşçısı, 2 Ocak)
                yeni = re.sub(r"\b(the\s+(?:(?:single|small|little|last|tiny)\s+)?candles?)\b(?!\s+(?:on|of)\b|['’-])", rf"\1 on the {ad}", yeni, count=1, flags=re.I)
            # "He trims the edges with curved scissors, turning it like a loaf" (sünger avcısı, 2 Ocak): kenarı düzeltilen sünger karede yoktu
            if gecti and not burada and not degisti and not re.fullmatch(r"knife|scissors|shears|plane|saw|file|chisel|razor|blade|sandpaper|needle|brush|hammer", bas):
                yeni = re.sub(r"\b((?:trims|smooths|sands|files|rounds|hems|folds|seals|glues|polishes|evens)\s+(?:down\s+)?the\s+(?:(?:rough|sharp|torn|loose|ragged|frayed|outer)\s+)?edges?)\b(?!\s+of\b)", rf"\1 of the {ad}", yeni, count=1, flags=re.I)
            # "He blows into its nostrils. Its ribs rise" (bozkırda doğan tay, 2 Ocak): soluk verilen tay karede yoktu
            if gecti and not burada and not degisti and canli_hayvan(re.sub(r"^Key object:\s+", "", tarif)) and not any((m := _YAN_TARIFI.match(x)) and canli_hayvan(m[1]) for x in c):
                yeni = re.sub(r"\b(its)\s+(?=(?:[a-z]+\s+)?(?:nostrils|ribs|mouth|nose|ears?|eyes?|head|neck|back|legs?|belly|fur|mane|tail|paws?|hooves|muzzle|chest|wings?|beak)\b)", lambda m: f"{'The' if m[1][0] == 'I' else 'the'} {ad}'s ", yeni, count=1, flags=re.I)
            # "She keeps turning, slower now" (asansör ustası, 2 Ocak): çevrilen anahtar karede yoktu
            if gecti and not burada and not degisti and re.fullmatch(r"wrench|spanner|screwdriver|crank|key|handle|drill|wheel", bas):
                yeni = re.sub(r"\b((?:he|she)\s+(?:keeps|starts|stops|goes\s+on)\s+turning)(?=\s*[.,;]|\s+(?:slower|faster|harder|and|until|while)\b)", rf"\1 the {ad}", yeni, count=1, flags=re.I)
            # "He pulls a single black stroke around the curve without lifting his hand" (fenerci nine, 2 Ocak): boşlukta beliren çizgi, fırça karede yoktu
            if gecti and not burada and not degisti and re.fullmatch(r"brush|paintbrush|quill|pen|pencil|chalk|crayon", bas) and not re.search(r"\bwith\s+(?:the|an?|his|her)\b", yeni, re.I):
                yeni = re.sub(r"\b((?:pulls|draws|paints|makes|sets|lays|puts)\s+(?:an?|one|the|another)\s+(?:(?!(?:and|of|on|in)\b)[\w-]+,?\s+){0,3}?(?:stroke|line|dot|curve|circle))\b(?!\s+of\b)", rf"\1 with the {ad}", yeni, count=1, flags=re.I)
            # "She scratches the second eye with the tip of the knife ... A thin red line runs over the cheek" (ağaç maske oyan kadın, 2 Ocak): kadın bıçakla kendi gözünü çiziyordu
            if not burada and re.fullmatch(r"mask|puppet|marionette|doll|statue|statuette|figurine|figure|sculpture|bust|snowman|scarecrow|teddy|portrait", bas):
                yeni = re.sub(r"\b(the\s+(?:(?:first|second|other|left|right|missing|last|wooden|stone|painted|carved|empty)\s+)?(?:eyes?|ears?|cheeks?|nose|mouth|lips|chin|brows?|forehead|beard|horns?))\b(?!\s+of\b|['’-])", lambda m: m[0] if re.search(
                    r"\b(?:him|her|them|himself|herself|man|woman|boy|girl)\s+(?:\w+ly\s+)?(?:right\s+)?(?:on|in|across|over|under|between|by)\s+$", yeni[:m.start()], re.I) else f"{m[1]} of the {ad}", yeni, flags=re.I)          # "One arm jerks up and hits him on the nose": vurulan kuklacının burnudur
            # "He ties a string to each hand" (kukla oymacısı, 2 Ocak): ip adamın değil kuklanın eline bağlanır
            if not burada and re.fullmatch(r"puppet|marionette|doll|teddy|scarecrow|snowman|robot", bas):
                yeni = re.sub(r"\b((?:ties|attaches|fastens|sews|glues|screws|hooks|knots)\s+[^.,;]{1,30}?\s(?:to|onto|on)\s+(?:each|one|both|the\s+(?:left|right|other))\s+(?:hands?|arms?|feet|foot|legs?|wrists?|paws?))\b(?!\s+of\b)", rf"\1 of the {ad}", yeni, count=1, flags=re.I)
            # "She tries a brown eye, then a yellow one", "presses the yellow eye in" (doldurulmuş baykuş, 2 Ocak): takılan cam gözdür
            if re.search(r"\b(?:missing|lost|one|no|broken)\s+(?:[a-z]+\s+)?eyes?\b", tarif, re.I):
                adli = re.search(rf"\b{re.escape(bas)}\b", yeni, re.I)
                yeni = re.sub(r"\b((?:tries|presses|glues|sews|sets|fits|pushes|holds|picks|chooses|takes)\s+(?:an?|the|one))\s+(brown|yellow|green|blue|black|red|amber|new|second|small|round|shiny)\s+eye\b(\s+in\b(?!\s+(?:the|his|her|its)\b))?",
                              lambda m: f"{m[1]} {m[2]} glass eye{f' into the {ad}' if m[3] else '' if adli else f' on the {ad}'}", yeni, count=1, flags=re.I)
            # "He holds the stick over the flame", "combs the white hair" (yay ustası, 2 Ocak): taranan adamın saçı değil yayın kılıdır
            if bas == "bow" and not burada and not degisti and (yay := re.search(r"\b(?:violin|viola|cello|fiddle)\s+bow\b", tarif, re.I)):
                yeni = re.sub(r"\b(the\s+(?:stick|frog|(?:white\s+|new\s+|loose\s+)?(?:horse)?hair))\b(?!\s+of\b|['’-])", rf"\1 of the {yay[0].lower()}", yeni, count=1, flags=re.I)
            if bas in ("headphones", "headset"):          # "the cup slides off her head": çay fincanı değil
                yeni = re.sub(r"\b(the|one|an?|left|right)\s+cup\b(?=\s+(?:slides|slips|presses|falls|closer|off|against|to|over|from)\b)", lambda m: f"{'an' if m[1] == 'a' else m[1]} ear cup", yeni, flags=re.I)
            # "The nun puts out her foot, and it tips over and spins" (Évora'da yuvarlanan peynir, 2 Ocak): devrilen ayak değil peynirdir
            if gecti and not burada and not degisti and re.fullmatch(r"cheese|wheel|barrel|ball|pumpkin|melon|watermelon|coin|hoop|tire|tyre|bucket|pot|drum|egg|pie|bread|loaf|bottle|jar|cart|plate|apple|orange|top", bas) and (m := re.search(
                    r"(?:,\s+|\b(?:and|as|until)\s+)(it)\s+(?:\w+ly\s+)?(?:tips\s+over|spins|rolls|wobbles|bounces|hops|topples|falls\s+over)\b", yeni, re.I)) and not [y for y in _adaylar(yeni[:m.start(1)]) if not _KONU_OLMAZ.fullmatch(y) and not _insan(f"The {y}.") and re.search(rf"\b(?:an?|the|his|her|its)\s+(?:[\w-]+\s+){{0,2}}?{y}\b", yeni, re.I) and not re.search(rf"^The\s+\w+\s+{y}\b", yeni)]:
                yeni = f"{yeni[:m.start(1)]}the {ad}{yeni[m.end(1):]}"
            # "The midwife lays the bundle on it, and the girl rocks with one foot" (1888'de ebe, 2 Ocak): sallanan beşik karede yoktu
            if bas in ("cradle", "crib", "bassinet") and not re.search(r"\b(?:rocking|armchair|chair)\b", f"{oteki} {olaylar}", re.I):
                yeni = re.sub(r"\b(rocks)(?=\s+with\s+(?:one|his|her)\s+(?:foot|hand|finger|toes?)\b|\s+(?:gently|slowly|softly)\s*[.,])", rf"\1 the {ad}", yeni, count=1, flags=re.I)
            # "She yanks the handlebars to the side" (orman yolunda bisikletli, 1 Ocak): adı daha anılmamış sahnede de parçası yalnız onundur
            if not burada and not degisti and kesin and not re.search(rf"\b(?:{kesin})s?\b", re.sub(r"\b(?:handheld|camera)\s+movement\b", "", oteki), re.I):
                yeni = re.sub(rf"\b((?:the|one|another|an?(?=\s+(?:broken|loose|torn|snapped)\s+wire\b))\s+(?:(?:silver|gold(?:en)?|front|back|red|white|worn|old|crooked|broken|missing|last|first|left|right|other|little|small|tiny|open)\s+)?(?:{kesin}))\b(?!\s+of\b|['’-])", lambda m: m[0] if re.search(r"\b(?:lid|rim|handle|cap|cover)$", m[1], re.I) and any(y.lower() not in tarif.lower() for y in re.findall(
                    r"\b(jar|bottle|pot|box|barrel|tin|can|chest|crate|trunk|kettle|teapot|basket|suitcase|bag|cup|mug|pan|flask|thermos)s?\b", yeni[:m.start()], re.I)) else f"{m[1]} of the {ad}", yeni, count=1, flags=re.I)          # "She fills the last glass jar and screws the lid shut" (pekmez kazanı, 2 Ocak)
            # "The instrument roars over the valley" -> "The bagpipes roar": çoğul adın eylemi
            if yeni != c[k] and re.fullmatch(r"bagpipes|scissors|shears|pliers|tongs|binoculars|goggles|glasses|spectacles|headphones|skis|skates|drums|boots|shoes|gloves|wings|bells|keys|scales", bas):
                yeni = re.sub(rf"\b(the\s+{re.escape(ad)})\s+(is|was|has|goes|[a-z]{{2,}}(?:ss|sh|ch|x|zz)es|[a-z]{{2,}}ies|[a-z]{{2,}}[^s\W]s)\b(?=\s+(?!of\b)|[.,;!])", lambda m: f"{m[1]} " + (
                    {"is": "are", "was": "were", "has": "have", "goes": "go"}.get(m[2].lower()) or (f"{m[2][:-3]}y" if m[2].endswith("ies") else m[2][:-2] if re.search(r"(?:ss|sh|ch|x|zz)es$", m[2]) else m[2][:-1])), yeni, flags=re.I)
            degisti |= yeni != c[k]
            c[k] = yeni
        if degisti and tarif not in c:
            c.insert(o[0], tarif)
        gecti |= bool(burada) or degisti
    return " ||| ".join(" ".join(x for x in c if x) for c in sahneler).replace("~", "")


def cogul_gelen(metin: str) -> str:
    """"She sits between them on the floor, an arm around each" (tavan arasındaki nine ve ikizler, 1 Ocak): yalnız "they" ve "them" diye anılan iki çocuk karede yoktu, denetçi tek kişi arıyordu."""
    from otonom_kareler import cogul

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    yanlar = {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    ortak, coklar = yinelenen(sahneler), [a for a in yanlar if cogul(yanlar[a])]
    if len(yanlar) != 1 or not coklar or cogul(sahneler[0][0]):
        return metin
    for c in sahneler:
        olay = [k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
        if not olay or any(_YAN_TARIFI.match(x) for x in c) or not (m := _ONLARDIR.search(hepsi := " ".join(c[k] for k in olay))):
            continue
        once = re.sub(_GOVDESI, "", hepsi[:m.start()])
        if not _COGUL_ESYA.search(once) and not _COGUL_OZNE.search(once) and not re.search(r"\b(?:crowd|audience|people|guests|villagers|men|women|team|neighbors|animals|birds)\b", once, re.I):
            c.insert(olay[0], f"Second character: {yanlar[coklar[0]]}")
    return " ||| ".join(" ".join(c) for c in sahneler)


_ONLARDIR = re.compile(r"(?:^|(?<=[.!?]\s))(?:They|Both)\b|\b(?:between|hugs|kisses|around|at|to|toward|with|for|behind|beside|after|watches|tells|shows|gives|leads|follows|pulls)\s+(?:them\b(?!selves)|both\s+of\s+them\b)")


def meslegiyle_gelen(metin: str) -> str:
    """"A wounded warrior staggers up the slope. ||| The soldier points down at the valley" (çoban çocuğun borazanı),
    "Something orange moves in a shrinking pool. ||| The octopus presses itself into a crack" (kıyıdaki ahtapot, 1 Ocak):
    ilk göründüğü sahnede başka sözle anılan yan karakter karede yoktu."""
    from otonom_denetci import _insan
    from otonom_kareler import _COCUK_SOZU, _DISIL, _ERIL, _MESLEK_ESI, _YASLI_SOZU, _ad, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    var = [{m[1].split(",")[0].lower(): m[1] for x in c if (m := _YAN_TARIFI.match(x))} for c in sahneler]
    hepsi, ortak = {a: t for v in var for a, t in v.items()}, yinelenen(sahneler)
    # "The Viking lifts the girl onto his shoulders" (kıyıya vuran balina, 1 Ocak): kahraman çocuksa halkının adıyla anılan yetişkin yanındakidir
    halk = re.match(r"(?:The|An?)\s+(?:(?:young|little|small|brave|old)\s+)?([A-Z][a-z]{3,}|samurai|knight)\s+(?:boy|girl|child)\b", sahneler[0][0])
    yetiskin = [a for a, t in hepsi.items() if _insan(t) == 1 and not _COCUK_SOZU.search(t.split(", wearing")[0])] if halk else []
    if len(yetiskin) == 1 and not re.search(rf"\b(?:[Aa]n?|[Aa]nother|[Tt]wo|[Oo]ther)\s+(?:[\w-]+\s+)?{halk[1]}s?\b(?!\s+(?:boy|girl|child))|\b{halk[1]}s\b", " ".join(x for c in sahneler for x in c if x not in ortak)):
        for i, c in enumerate(sahneler):
            for k, x in enumerate(c):
                if x in ortak or _YAN_TARIFI.match(x) or not (m := re.search(rf"\b([Tt]he)\s+(?:(?:big|old|huge|tall|proud|bearded)\s+)?{halk[1]}(?=['’]s\b|[,.;!]|\s+(?:\w+ly\s+)?[a-z]+s\b)(?!\s+(?:boots|ships|girls|boys)\b)", x)):
                    continue
                c[k] = f"{x[:m.start()]}{m[1]} {_ad(hepsi[yetiskin[0]])}{x[m.end():]}"
                if yetiskin[0] not in var[i] and len(var[i]) < 2:
                    yer = next(j for j, z in enumerate(c) if z not in ortak and not _YAN_TARIFI.match(z))
                    c.insert(yer, f"{'Third' if var[i] else 'Second'} character: {hepsi[yetiskin[0]]}")
                    var[i][yetiskin[0]] = hepsi[yetiskin[0]]
                break
    for a, tarif in hepsi.items():
        ilk, ad = next(i for i, v in enumerate(var) if a in v), _ad(tarif)
        esler = [y for x in _MESLEK_ESI if x[0] == ad for y in x[1:]] if _insan(tarif) == 1 else []
        oteki = " ".join([sahneler[0][0], *(t for b, t in hepsi.items() if b != a)])
        # "An old lady at the window on the second floor does not look up" (cambaz ve penceredeki nine, 1 Ocak)
        yasli = _insan(tarif) == 1 and _YASLI_SOZU.search(tarif) and not _YASLI_SOZU.search(oteki) and ("(?:lady|woman)" if _DISIL.search(tarif) else "(?:gentleman|man)" if _ERIL.search(tarif) else "")
        if yasli and len(re.findall(rf"\b(?:an?|another|two|other)\s+(?:[\w-]+\s+)?(?:old|elderly|aged)\s+{yasli}\b", metin.replace(tarif, " "), re.I)) == 1:
            kalip = re.compile(rf"^An?\s+()(?:(?:little|tiny|kind|frail|lonely)\s+)?(?:old|elderly|aged)\s+{yasli}(?=\s+(?:(?:at|in|on|by|behind|near|from|with)\b|(?:\w+ly\s+)?[a-z]+s\b))")
        elif esler and not re.search(rf"\b(?:{'|'.join((*esler, ad))})s?\b", oteki, re.I) and len(re.findall(rf"\b(?:{'|'.join(esler)})s?\b", metin, re.I)) == 1:
            kalip = re.compile(rf"^A(?:n)?\s+((?:[a-z]+\s+)?)(?:{'|'.join(esler)})(?=\s+(?:\w+ly\s+)?[a-z]+s\b)")
        elif canli_hayvan(tarif) and (renk := "|".join(y for y in re.findall(r"[a-z]+", tarif.lower()) if re.fullmatch(_RENK_SOZU + r"|small|little|tiny|furry|big|huge|dark", y))):
            kalip = re.compile(rf"^Something()\s+(?:small\s+|little\s+|big\s+)?(?:{renk})(?=\s+(?:moves|stirs|crawls|wriggles|twitches|rustles|sits|lies|darts|slides|glides|hides|floats|swims|jumps|flutters|trembles|creeps)\b)")
        else:
            continue
        for i in (ilk - 1, ilk):
            if i < 0 or a not in var[i] and len(var[i]) > 1 or canli_hayvan(tarif) and any(canli_hayvan(t) for b, t in {**var[i], **hepsi}.items() if b != a):
                continue
            k, m = next(((k, m) for k, x in enumerate(sahneler[i]) if x not in ortak and (m := kalip.match(x))), (0, None))
            if m:
                sahneler[i][k] = f"The {m[1]}{ad}{sahneler[i][k][m.end():]}"
                if a not in var[i]:
                    yer = next(j for j, x in enumerate(sahneler[i]) if x not in ortak and not _YAN_TARIFI.match(x))
                    sahneler[i].insert(yer, f"{'Third' if var[i] else 'Second'} character: {tarif}")
                break
    return " ||| ".join(" ".join(c) for c in sahneler)


_ESKI_DEVIR = re.compile(r"\b(?:1[0-8]th[- ]century|1[0-8]\d\ds?|(?:tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth)[- ]century|medieval|ancient|ottoman|seljuk|roman|"
                         r"byzantine|viking|renaissance|historical\s+film\s+frame)\b", re.I)
_VINC = re.compile(r"\b(an?|the)\s+((?:(?:tall|huge|big|large|simple|old|massive|towering|heavy|high|great|creaking|rough|primitive)(?:,\s*|\s+)){0,2})(?:wooden|timber|treadwheel|lifting|construction|building)\s+(?:(?:treadwheel|"
                   r"construction|lifting|building)\s+)?crane\b(?!\s+(?:built|made|of|shot)\b)", re.I)
_ISKELE = re.compile(r"(?<![\w-])((?:an?\s+)?)(?:(?:rough|tall|simple|high|rickety|old|heavy|makeshift),?\s+){0,2}(?:wooden|timber)\s+scaffold(?:ing|s)?\b(?!\s+(?:of|made|built|tied|lashed|bound|poles?|boards?|planks?)\b)", re.I)


_CAMI = re.compile(r"\b((?:an?|the)\s+(?:[\w-]+,?\s+){0,4}?mosque)\b(?![-'’]|\s+(?:courtyard|wall|walls|door|gate|garden|hall|interior|floor|carpet|window|windows|steps|dome|entrance|lamp|yard|school|library|square)\b)", re.I)


_COK_KISI = re.compile(r"\b(?:they|them|their|theirs|themselves|both(?!\s+(?:[\w-]+\s+)?(?:hands|arms|feet|eyes|sides|ends|palms|knees|legs|cheeks|ears|fists|thumbs|elbows|sleeves|boots|oars)\b)|"
                       r"three(?!\s+(?:[\w-]+\s+)?(?!(?:guests|villagers|sailors|soldiers|others|kids|boys|girls|brothers|sisters|workers|monks|guards|dancers|friends|figures|strangers|riders|hunters|travell?ers)\b)[a-z]+s\b)|everyone|"
                       r"everybody|all(?!\s+(?:of\s+)?the\s+(?!(?:guests|villagers|sailors|soldiers|others|kids|boys|girls|brothers|sisters|workers|monks|guards|dancers)\b)[a-z]+s\b)|others|"
                       r"other(?!\s+(?:end|side|half|edge|corner|way|hand|arm|foot|leg|knee|shoulder|cheek|ear|eye|shoe|boot|glove|sleeve|pocket|bank|shore|direction|room|bowl|cup|plate|piece|wing|rope|oar|wheel|wall)\b)|"
                       r"(?<!hands )(?<!gloves )(?<!palms )(?<!edges )(?<!pieces )(?<!shards )"
                       r"(?<!fingers )(?<!lips )(?<!knees )(?<!hooves )(?<!halves )(?<!parts )(?<!ends )(?<!boards )(?<!teeth )together|someone|somebody|anyone|group|family|crowd|trio|men|women|people|friends)\b", re.I)


def anilmayan_yan(metin: str) -> str:
    """"The old master raises his head", "The builder grabs him" (mimar, çırak ve padişah, 84-0): bot, adı tarifte olmayan sözü üçüncü kişi sandığı için padişah daha gelmeden üç sahnede de çiziliyordu.
    İki yan kişili sahnede adı, zamiri ya da ortak bir söz geçmeyen kişi sahneden çıkar."""
    from otonom_denetci import _BASKA_KISI, _INSANLAR, _MESLEK, _insan
    from otonom_kareler import (_COCUK_SOZU, _DISIL, _ERIL, _SAC_IZI, _YASLI_SOZU, _es_adiyla, _gecer, _kahraman_esi, adlari, canli_hayvan, cogul,
                                ikinciyi_adiyla)

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    hepsi = {m[1].split(",")[0].lower() for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    if len(hepsi) != 2 or cogul(bas) or _insan(bas) != 1:
        return metin
    for c in sahneler:
        yan = [(k, m[1]) for k, x in enumerate(c) if (m := _YAN_TARIFI.match(x))]
        if len(yan) != 2 or any(cogul(t) for _, t in yan):
            continue
        kalan = [x for x in c if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
        cekim = [x for x in kalan if re.search(r"\b(?:shot|frame|close-up|camera)\b", x, re.I)]
        kadraj = " ".join(x for x in c if re.search(r"\b(?:shot|close-up)\b", x, re.I))          # aynı kadraj cümlesi birkaç sahnede geçince ortak sayılır
        olay = _kahraman_esi(f"{bas} {' '.join(x for x in kalan if x not in cekim)}", " ".join(t for _, t in yan))[len(bas) + 1:]
        # "Rain runs down their cheeks. The crowd falls silent" (kaleci ve golcü, 1 Ocak): tribün, antrenörün karede olduğunu söylemez
        olay = re.sub(r"(?:^|(?<=[.!?]\s))The\s+(?:crowd|audience|spectators)\b[^.!?]*[.!?]\s*", "", olay)
        olay = re.sub(r"\s+(?:like|as)\s+an?\s+(?:[\w-]+\s+){0,2}?[\w-]+(?=\s*[.,;!])", "", olay)          # "like a dance partner" (hastane koridoru, 2 Ocak): benzetme, cerrahı karede tutmaz
        # "The blind man gropes for her hand", "The old man throws his weight against the winch" (hattat, çan ustası, 1 Ocak): tarifi öyle olan kahramandır
        kendisi = [y for y, z in _SAC_IZI if re.search(rf"\b(?:{z})\b", bas, re.I) and not any(re.search(rf"\b(?:{z})\b", x, re.I) for _, x in yan)] + ["old", "elderly"] * bool(
            _YASLI_SOZU.search(bas) and not any(_YASLI_SOZU.search(x) for _, x in yan))
        if kendisi and (kimse := adlari(bas)):
            olay = re.sub(rf"\b(the)\s+(?:{'|'.join(kendisi)})\s+(?:{'woman|lady' if _DISIL.search(bas) else 'man|gentleman'})\b", lambda m: f"{m[1]} {sorted(kimse, key=len)[-1]}", olay, flags=re.I)
        for _, t in yan:          # "The sentry crosses his spear", "The boy slips on the wet planks": ötekinin başka adıdır
            once = f"{bas} Second character: {next(y for _, y in yan if y != t)}"
            olay = ikinciyi_adiyla(_es_adiyla(f"{once} {olay}", t), t)[len(once) + 1:]
        yok = [(k, t) for k, t in yan if not _gecer(t, olay) and not any(re.search(rf"\b{re.escape(y)}\b", olay, re.I) for y in adlari(t))]
        adi = lambda z, x: _gecer(z, x) or any(re.search(rf"\b{re.escape(y)}\b", x, re.I) for y in adlari(z))  # noqa: E731
        isi_ = re.findall(r"[a-z]{3,}", re.sub(r"\s+(?:boy|girl|man|woman)$", "", re.split(r"[,.]|\s(?:of|in|with|who|about|aged)\s", bas)[0].lower()))[-1:]
        isiyle = re.compile(rf"\b{isi_[0] if isi_ and re.fullmatch(f'(?:{_MESLEK}|{_INSANLAR})', isi_[0]) else '-'}\b", re.I)          # "a glassblower's apprentice boy": çırak
        # "The leader pulls the camel through the portal. Snow swirls in behind them": ikisi de adıyla geçtiyse "them" onlardır
        # "The wind steals three feathers. The girl chases them along the edge of the roof" (tüy işleyen kız, 1 Ocak): "them" eşyadır
        olay = re.sub(r"(\b(?:two|three|four|five|some|many|several|a\s+few)\s+(?:[\w-]+\s+)?(?!(?:guests|villagers|sailors|soldiers|others|kids|boys|girls|brothers|sisters|workers|monks|guards|dancers|friends|figures|strangers|"
                      r"riders|hunters|travell?ers)\b)[a-z]+s\.\s+[A-Z][^.]*?\b)them\b", r"\1it", olay)
        cok = _COK_KISI.search(olay)
        # "The two of them kneel by the tub. The mother tucks a strand behind the kid's ear" (Sur'daki boyacının kızı, 1 Ocak): ikisi sonra adıyla geçenlerdir
        once = olay if cok and re.search(r"\b(?:the\s+two|both)\s+of\s+$", olay[:cok.start()], re.I) else olay[:cok.start()] if cok else ""
        ikisi = cok and re.fullmatch(r"they|them|their|both|together", cok[0], re.I) and len(yok) == 1 and all(
            adi(z, once) or z is bas and (isiyle.search(once) or _COCUK_SOZU.search(bas.split(",")[0]) and re.search(
                r"\bthe\s+(?:[\w-]+\s+)?(?:kid|child|youngster)\b|\b(?:his|her)\s+(?:(?:little|young|own)\s+)?(?:son|daughter|grandson|granddaughter|nephew|niece|apprentice)\b", once, re.I)) for z in (
                bas, *(y for _, y in yan if y != yok[0][1]))) \
            and not re.search(r"\b(?:three|everyone|everybody|all|others?|someone|somebody|group|family|crowd|trio|men|women|people|friends)\b", olay, re.I)
        # "pulls out the painted saddle ... The boy strokes it with his mitten" (bozkırdaki nine, 1 Ocak): "it" o sahnede anılan ana eşyadır, kartal değil
        esyali = (e_ := next((y[1] for x in c if (y := re.match(r"Key object:\s+the\s+(?:[^,.]*\s)?([\w-]+),", x, re.I))), "")) and re.search(rf"\b{re.escape(e_)}\b.*?\bit\b", olay, re.I)
        # "A crocodile slides off the bank. The young woman screams" (nehir kılavuzu ve susamuru, 1 Ocak): adı, zamiri ya da hayvan sözü geçmeyen yan hayvan o sahnede yoktur
        if len(yok) == 1 and canli_hayvan(yok[0][1]) and not _insan(yok[0][1]) and (not cok or ikisi) and not re.search((r"\b(?:" if esyali else r"\b(?:it(?!\s+(?:holds|snaps|breaks|works|fits|burns|stops|"
                                                            r"gives\s+way|is\s+(?:empty|over|gone))\b)|") + r"its|itself|animals?|creature|beast|paws?|tail|fur|feathers?|wings?|barks?|howls?|growls?|hoo(?:f|ves)|beak|claws?)\b"
                                                                                                         r"|\b(?:furry|feathered|four-legged|whiskered|horned|shaggy|"
                                                            r"sleek)\b", olay, re.I) and re.search(r"\bboth\s+of\s+them\b", kadraj, re.I):          # kadraj cümlesi iki kişi sayar
            del c[yok[0][0]]
            c[:] = [re.sub(r"^Third(?=\s+character:)", "Second", x) for x in c]
            continue
        # "She spreads her arms. He runs ... both of them" (penaltı atan oğlan, kaleci kız ve antrenör, 2 Ocak): ikisi de yalnız zamirle geçiyor, çekim iki kişi sayıyor; kalan, botun ilk yazdığıdır
        if len(yok) == 2 and not cok and re.search(r"\bboth\s+of\s+them\b", kadraj, re.I) and all(_insan(t) == 1 for _, t in yan) and re.search(r"\bShe\b", olay) and re.search(r"\bHe\b", olay) and len({bool(_DISIL.search(t)) for _, t in yan}) == 1 \
                and bool(_DISIL.search(bas)) != bool(_DISIL.search(yan[0][1])):
            del c[yan[1][0]]
            continue
        # "He empties his pockets. She hides behind his back": arkasına saklanılan, adı yazılmayan babadır
        if len(yok) != 1 or _insan(yok[0][1]) != 1 or re.search(r"\bhid(?:es?|ing)\s+behind\s+(?:his|her|him)\b", olay, re.I) or cok and not ikisi or re.search(r"\b(?:all\s+)?three\b", kadraj, re.I):
            continue
        k, t = yok[0]
        duran = [bas, *(y for _, y in yan if y != t)]
        bilinen = {y.lower() for z in duran for y in (*adlari(z), *re.findall(r"[a-z]{3,}", re.split(r",|\b(?:of|in|with|who|about|aged)\b", z)[0].lower()),
                                                            *re.findall(r"^[^,]+,\s+an?\s+[\w\s-]+['’]s\s+(?:[a-z]+\s+)?([a-z]+)(?=,)", z))}          # "A Hittite messenger boy of about twelve", "A girl of nine, a weaver's daughter, thin"
        baska = {y[1].lower() for y in re.finditer(rf"\b(?:the|an?|another|his|her)\s+(?:(?!(?:and|as|while|to)\b)[\w-]+\s+){{0,2}}?((?:{_MESLEK})|man|woman|boy|girl|child|lady|gentleman|guy|stranger|figure|voice|"
                                                   rf"ruler|master|fellow)\b", olay, re.I)}
        baska = {*baska, *(y[0].lower() for y in _BASKA_KISI.finditer(olay) if re.search(r"\b(?:the|an?|another|his|her)\s+(?:(?!(?:and|as|while|"
                                                            r"to)\b)[\w-]+\s+){0,2}$", olay[:y.start()], re.I))} - bilinen          # "The king raises his hand": padişahtır
        uyan = {"master": _ERIL, "man": _ERIL, "gentleman": _ERIL, "guy": _ERIL, "boy": _ERIL, "woman": _DISIL, "lady": _DISIL, "girl": _DISIL}
        # "gives him the bigger half. He looks at the guard first": zamir adı yazılmayan kişi olabilir; kesin başka cinsten değilse ve sahneyi kahraman açmıyorsa kişi kalır
        eril, disil = (lambda z: bool(_ERIL.search(z) or re.search(r"\b(?:his|beard|mo?ustache)\b", z, re.I))), (lambda z: bool(_DISIL.search(z) or re.search(r"\bher\b", z, re.I)))
        olabilir = [not disil(t) or eril(t), not eril(t) or disil(t)]
        nesnel = (r"\bhim\b", r"\bher\b(?=\s*(?:[.,;!]|$)|\s+(?:to|from|with|and|up|down|in|on|by|into|as|while|before|back|a|an|the)\b)")
        ilk = re.split(r"(?<=[.!?])\s+", olay)[0]
        isi = {y for y in bilinen if re.search(rf"\b(?:{_MESLEK})\b", y) and re.search(rf"\b{y}\b", bas.split(",")[0], re.I)}
        isi |= {"boy", "girl", "child", "kid", "youngster", "little one", "lad", "lass"} if _COCUK_SOZU.search(bas.split(",")[0]) else set()
        akrabasi = next(iter(re.findall(r"^[^,]+,\s+an?\s+[\w\s-]+['’]s\s+(?:[a-z]+\s+)?([a-z]+)(?=,)", bas)), "") or "-"          # "His nephew wipes it away": tarifinde "a tomb painter's nephew" yazan kahraman
        gecti = lambda z, x: adi(z, x) or z is bas and re.search(rf"\b(?:his|her|the)\s+{akrabasi}\b", x, re.I) or z is bas and any(re.search(rf"\bthe\s+(?:[\w-]+\s+)?{y}\b", x, re.I) for y in isi)  # noqa: E731
        # "The boy slips on the wet planks. The builder grabs him by the vest": duran ikisi de adıyla geçtiyse "him" onlardan biridir
        belli = [(m := re.search(x, olay, re.I)) and (sum(g(y) for y in duran) == 2 and all(gecti(y, olay[:m.start()]) for y in duran)
                                                      # "The messenger runs up the road. Dust trails behind him"
                                                      or (c_ := re.split(r"(?<=[.!?])\s+", olay[:m.start()])) and not re.search(r"\b(?:he|she|they)\b", c_[-1], re.I) and not any(gecti(y, c_[-1]) for y in duran)
                                                      and any(g(y) and gecti(y, " ".join(c_[:-1])) for y in duran)) for x, g in zip(nesnel, (eril, disil))]
        # "His granddaughter guides his wrist" (hattat, 1 Ocak): fiildir
        baska -= {y for y in baska if y.endswith("s") and re.search(rf"\b{y}\s+(?:the|his|her|him|it|them|an?)\b", olay, re.I)} | ({"two of them", "both of them"} if ikisi else set())
        baska -= {"boy", "girl", "child", "kid", "youngster", "lad", "lass"} if not _COCUK_SOZU.search(t) and any(_COCUK_SOZU.search(z) for z in duran) else set()          # "The boy brakes" ulağın kendisidir, kral değil
        # "The son pulls off his helmet and puts it on": miğfer yalnız generalin tarifindedir; "He sets the helmet on the boy's head": kahraman çocuk adıyla geçtiyse "He" şövalyedir
        esyasi = {y.lower() for y in re.findall(r"[a-z]{3,}", t.split(",", 1)[-1], re.I)} - {y.lower() for z in duran for y in re.findall(r"[a-z]{3,}", z, re.I)} - set(
            "hand hands arm arms head face eyes eye beard hair shoulder shoulders neck chest waist feet skin nose man woman boy girl forties fifties sixties thirties twenties seventies eighties".split())
        baskasi_var = any(y.lower() in esyasi for y in re.findall(r"\b(?:his|her|the|its)\s+(?:[\w-]+\s+){0,2}?([a-z]{3,})\b(?=\s*[.,;!]|\s+(?:[a-z]+|on|in)\b)", olay, re.I)) or bool(
            re.match(r"(?:he|she)\b", ilk, re.I) and gecti(bas, ilk)) or any(y not in uyan or olabilir[uyan[y] is _DISIL] or not any((disil if uyan[y] is _DISIL else eril)(z) for z in duran) for y in baska)
        for i, (z, g) in enumerate((("he|his", eril), ("she|her|hers", disil))):
            if not olabilir[i] or baskasi_var:
                continue
            once = re.split(rf"\b(?:{z})\b", olay, maxsplit=1, flags=re.I)
            sahibi = any(g(y) and (gecti(y, once[0]) or y is bas and re.match(rf"(?:{z})\b", ilk, re.I)) for y in duran)
            baskasi_var = bool(not belli[i] and re.search(nesnel[i], olay, re.I)) or len(once) > 1 and not sahibi
        # "The griot strikes the kora. His son looks up at him" (Timbuktu, 1 Ocak): çekim iki kişi sayıyor, ikisi de adıyla geçiyorsa "him" üçüncü kişi değildir
        ikili = re.search(r"\bboth\s+of\s+them\b", kadraj, re.I) and all(gecti(y, olay) for y in duran) and not baska and not re.search(r"\b(?:another|third|someone|somebody|everyone|others?)\b", olay, re.I)
        if baskasi_var and not ikili:
            continue
        del c[k]
        for j, x in enumerate(c):
            c[j] = re.sub(r"^Third(?=\s+character:)", "Second", x)
    return " ||| ".join(" ".join(c) for c in sahneler)


def hayvanli_ikili(metin: str) -> str:
    """Tilki ana, yavrusu ve aşçı (1 Ocak): "The fox sniffs at the sausage. The cub tugs at the other end. They tumble backward" sahnesinde aşçı daha gelmeden çiziliyordu. Hayvan kahramanlı
    filmde çekim iki kişi sayıyor, ikisi de adıyla geçiyor, insanı anlatan tek söz yoksa insan o sahnede yoktur."""
    from otonom_denetci import _BASKA_KISI, _INSANLAR, _MESLEK, _insan
    from otonom_kareler import _ad, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    bas, ortak = sahneler[0][0], yinelenen(sahneler)
    if not canli_hayvan(bas) or not _ad(bas):
        return metin
    for c in sahneler:
        yan = [(k, m[1]) for k, x in enumerate(c) if (m := _YAN_TARIFI.match(x))]
        kisi = [(k, t) for k, t in yan if _insan(t) == 1 and not canli_hayvan(t)]
        hayvan = [(k, t) for k, t in yan if _insan(t) != 1 or canli_hayvan(t)]
        olay = " ".join(x for x in c if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I) and not re.search(r"\b(?:shot|close-up)\b", x, re.I))
        # "The hedgehog knocks on the mole's door" (köstebek, kirpi ve baykuş, 1 Ocak): çekim iki kişi sayıyor, adı geçmeyen baykuş ilk sahnede de çiziliyordu
        olan = [(k, t) for k, t in hayvan if re.search(rf"\b{re.escape(t.split(',')[0][4:])}\b", olay, re.I)] if len(hayvan) == 2 else []
        if len(olan) == 1 and re.search(r"\bboth\s+of\s+them\b", " ".join(c), re.I) and re.search(rf"\b{re.escape(_ad(bas))}\b", olay, re.I) and not _COK_KISI.search(olay) and not re.search(
                r"\bthe\s+(?:[\w-]+\s+)?(?:lady|gentleman|friend|fellow|one|guy|bird|animal|creature|beast|companion|neighbou?r|guest|stranger|hero)\b", olay, re.I):
            del c[next(k for k, t in hayvan if t != olan[0][1])]
            c[:] = [re.sub(r"^Third(?=\s+character:)", "Second", x) for x in c]
            continue
        if len(yan) != 2 or len(kisi) != 1 or not re.search(r"\bboth\s+of\s+them\b", " ".join(c), re.I) or not all(re.search(rf"\b{re.escape(_ad(y))}\b", olay, re.I) for y in (bas, *(t for _, t in yan if t != kisi[0][1]))):
            continue
        if re.search(rf"\b(?:{_MESLEK}|{_INSANLAR}|man|woman|boy|girl|child|lady|hand|hands|fingers?|{re.escape(_ad(kisi[0][1]))}|someone|somebody|voice|figure|stranger)\b", olay, re.I) or _BASKA_KISI.search(olay) or re.search(
                r"\b(?:he|him|his)\b" if re.search(r"\b(?:man|boy|beard|his)\b", kisi[0][1], re.I) else r"\b(?:she|her|hers)\b", olay, re.I):
            continue
        del c[kisi[0][0]]
        c[:] = [re.sub(r"^Third(?=\s+character:)", "Second", x) for x in c]
    return " ||| ".join(" ".join(c) for c in sahneler)


def kubbeli_cami(metin: str) -> str:
    """"The courtyard of a half-built stone mosque" (1 Ocak provası): üçgen alınlıklı, tepesinde haç olan bir kilise çizildi. Kubbesi ve minaresi yazılınca cami çizildi."""
    if not re.search(r"\bmosque\b", metin, re.I) or re.search(r"\b(?:domes?|domed|minarets?)\b", metin, re.I) or re.search(r"\b(?:church|cathedral)\b", metin, re.I):
        return metin
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler) if len(sahneler) > 1 else set(sahneler[0])
    for c in sahneler:
        for k, x in enumerate(c):
            if x not in ortak or re.match(r"(?:Second|Third)\s+character:|Key object:", x, re.I) or re.search(r"\b(?:inside|interior|in|within)\s+(?:of\s+)?(?:an?|the)\s+(?:[\w-]+,?\s+){0,4}?mosque\b", x, re.I):
                continue
            x = re.sub(r"\b(An?|an?|The|the)\s+((?:[\w-]+,?\s+){0,3}?)mosque\s+(courtyard|garden|"
                       r"yard)\b", lambda m: f"{'The' if m[1][0].isupper() else 'the'} {m[3]} of {'an' if re.match('[aeiou]', m[2]) else 'a'} {m[2]}mosque,", x, count=1)
            x = _CAMI.sub(lambda m: f"{m[1]} with a stone dome{',' if re.match(' with ', x[m.end():]) else ' and'} one minaret", x, count=1)
            c[k] = re.sub(r"(?<=one minaret) with (?=an? |[a-z])", " and ", x, count=1)
    return " ||| ".join(" ".join(c) for c in sahneler)


def ahsap_vinc(metin: str) -> str:
    """"A tall wooden crane stands on the left ... rough wooden scaffolding" (on altıncı yüzyılda yarım kalan taş yapı, 1 Ocak provası): kafes kirişli çelik kule vinç ve boru iskele çizildi.
    Kalaslardan iple bağlı diye anlatılınca dönemine uyan vinç ve sırık iskele çıktı."""
    if not _ESKI_DEVIR.search(metin) or not (_VINC.search(metin) or _ISKELE.search(metin)):
        return metin
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler) if len(sahneler) > 1 else set(sahneler[0])
    # "a tall crane built of rough timber beams tied with rope" iki tohumdan birinde yine çelik kafes kule oldu; vinç sözü geçmeyince iki tohumda da doğru
    vinc = lambda m: f"{m[1]} {m[2] or 'tall '}wooden hoist of tree trunks tied with rope, a hemp rope hanging from its pulley" + (  # noqa: E731
        "," if re.match(r"\s+(?!(?:and|or|with|on|in|at|beside|near|behind|by)\b)[a-z]", m.string[m.end():]) else "")
    for c in sahneler:
        for k, x in enumerate(c):
            if x in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:", x, re.I):
                c[k] = _ISKELE.sub(lambda m: ("S" if m[0][0].isupper() else "s") + "caffolding of wooden poles tied with rope", _VINC.sub(vinc, x, count=1), count=1)
            elif x not in ortak:          # "The crane creaks in the wind"
                c[k] = re.sub(r"\b(the)\s+(?:(?:tall|huge|big|large|wooden|old|heavy|creaking)\s+){0,2}crane\b(?![-'’]?\s+(?:shot|flies|bird|calls)\b)", r"\1 wooden hoist", x, flags=re.I) if _VINC.search(metin) else x
    return " ||| ".join(" ".join(c) for c in sahneler)


_SONDA_TAKAR = r"(?:sets|puts|places|sticks|fixes|pins|presses|lays|glues|screws|attaches|fastens|lowers|slides)"


def sonda_takilan(metin: str) -> str:
    """"a tall white wedding cake with a sugar rose on top ... She rolls sugar paste into petals. ||| She sets the sugar rose on top" (pastacı, 1 Ocak): gül daha yapılmadan pastanın üstünde duruyordu. Filmde sonradan
    takılan parça tarifte yazmaz, takıldığı sahnede kendi cümlesiyle görünür."""
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    tarifler = {x for c in sahneler for x in c if re.match(r"Key object:\s+(?:the|an?)\s+[^,.]+,", x, re.I)}
    if len(tarifler) != 1 or len(sahneler) < 2:
        return metin
    tarif = tarifler.pop()
    m = re.search(r"\s+with\s+an?\s+(?:[\w-]+\s+){0,3}?([a-z]{3,})\s+(?:on|at)\s+(?:the\s+|its\s+)?(?:very\s+)?(?:top|tip|front|lid|peak)(?=\s*[.,])", tarif, re.I)
    if not m:
        return metin
    takar = re.compile(rf"\b{_SONDA_TAKAR}\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){{0,3}}?{m[1]}\s+(?:\w+ly\s+)?(?:on\s+(?:the\s+)?(?:very\s+)?top|onto|in\s+(?:its\s+)?place|into\s+place|on\s+the)\b", re.I)
    i = next((i for i, c in enumerate(sahneler) if i and any(takar.search(x) for x in c)), 0)
    if not i or re.search(rf"\b{m[1]}\s+(?:falls|breaks|comes|drops|slides|snaps|rolls|tips|flies|is\s+(?:gone|missing|broken))\b|"
                          rf"\b(?:takes|lifts|pulls|breaks|knocks|removes|loses|drops|steals|finds|picks)\s+(?:up\s+|off\s+)?(?:the|his|her|its|a)\s+"
                          rf"(?:[\w-]+\s+){{0,2}}?{m[1]}\b", " ".join(x for c in sahneler[:i + 1] for x in c if x != tarif), re.I):
        return metin
    ad, yeni = re.match(r"Key object:\s+(?:the|an?)\s+([^,.]+),", tarif, re.I)[1].strip(), tarif[:m.start()] + tarif[m.end():]
    for n, c in enumerate(sahneler):
        c[:] = [yeni if x == tarif else x for x in c]
        if n == i and not any(re.search(rf"\b{re.escape(ad)}\b", x, re.I) for x in c if x != yeni):
            c[:] = [re.sub(r"\bon\s+(?:the\s+)?(?:very\s+)?top\b(?!\s+of\b)", f"on top of the {ad}", x, count=1, flags=re.I) if takar.search(x) else x for x in c]
            if yeni not in c:
                c.insert(next(k for k, x in enumerate(c) if takar.search(x)), yeni)
    return " ||| ".join(" ".join(c) for c in sahneler)


_HAYVANIN_CINSI = {"fox": "vixen", "lion": "lioness", "tiger": "tigress", "deer": "doe|stag|hind|buck", "horse": "mare|stallion", "sheep": "ewe|ram", "wolf": "she-wolf", "bear": "she-bear", "goose": "gander", "duck": "drake"}
_YAKIN_AKRABA = {r"niece|nephew": ("uncle", "aunt|auntie"), r"grand(?:son|daughter|child)": ("grandpa|grandfather|granddad|grandad", "nan|nana|grandma|granny|grandmother"),
           r"(?<!grand)(?<!grand )(?:son|daughter)": ("father|dad|papa", "mother|mom|mum|mama"), r"wife": ("husband", "-"), r"husband": ("-", "wife")}
_EVLAT = "son|daughter|grandson|granddaughter|nephew|niece"
_EVLAT_YASI = {y: i for i, y in enumerate("three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen".split(), 3)}


def evladin_yasi(metin: str) -> str:
    """"A Cappadocian potter's son of about ten" (Avanos'taki çocuk, 1 Ocak): tarif anasının babasının işiyle başlayınca sahnedeki "the boy" ve "the youngster" başkası sanılıyor, tüccar
    gelmediği üç sahnede de çiziliyor, kişi sorusu düşüyordu. Tarif kişinin kendisiyle başlar: "A boy of about ten, a Cappadocian potter's son"."""
    from otonom_denetci import _insan

    sahneler = [x.strip() for x in metin.split("|||")]
    # "A young Inca messenger of about thirteen" (And köprüsündeki ulak, 1 Ocak): kız mı erkek mi yazmıyor, "The boy crawls forward" başkası sanılıyordu; cinsini olay cümlelerindeki zamir söyler
    if (m := re.match(r"(An?\s+(?:[\w'’-]+\s+){0,3}?([a-z]+))(\s+(?:of|aged)\s+(?:about\s+|around\s+|only\s+|just\s+)?(\d{1,2}|[a-z]+))(?=\s*,)", sahneler[0], re.I)) and 3 <= (
            int(m[4]) if m[4].isdigit() else _EVLAT_YASI.get(m[4].lower(), 0)) <= 17 and not re.search(r"\b(?:boy|girl|prince|princess|son|daughter|nephew|niece|brother|sister|child|"
                                                            r"kid|grandson|granddaughter)$|\b(?:boy|girl)\b(?!['’])", m[1], re.I) and _insan(sahneler[0].split(". ")[0]) == 1:
        zamir = [y.lower() for x in sahneler for y in re.findall(rf"\bThe\s+{m[2]}\b[^.!?]*?\b(his|her|himself|herself)\b", x)]
        # "The boy's cheeks bulge" (camcı çırağı, 1 Ocak)
        # "The boy hides behind the piano" (zengin kızın yanındaki baca temizleyicisi, 1 Ocak): yan kişi kızsa "the boy" yine kahramandır
        zamir += ["his" if y.lower() == "boy" else "her" for x in sahneler for y in re.findall(r"\bthe\s+(?:young\s+|little\s+|small\s+)?(boy|girl)\b", x, re.I)
                  if not re.search(rf"character:[^.|]*\b(?:{y}|{'son|brother|prince|lad|nephew|grandson' if y.lower() == 'boy' else 'daughter|sister|princess|lass|niece|granddaughter'})\b", metin, re.I)]
        erkek, kiz = sum(y.startswith("hi") for y in zamir), sum(y.startswith("he") for y in zamir)
        if bool(erkek) != bool(kiz):
            # "A child king of seven" -> "A boy king of seven"; "A boy soldier of fourteen" olduğu gibi kalır (2 Ocak: "A boy soldier boy of fourteen" oluyordu)
            cinsi, cocuk = "boy" if erkek else "girl", re.search(r"\bchild\s+(?=[a-z]+$)", m[1], re.I)
            yeni = f"{m[1][:cocuk.start()]}{cinsi} {m[1][cocuk.end():]}" if cocuk else f"{m[1]} {cinsi}"
            return " ||| ".join(f"{yeni}{x[m.end(1):]}" if x.startswith(m[0]) else x for x in sahneler)
    m = re.match(r"(An?)\s+((?:[\w-]+\s+){0,4}?[\w-]+['’]s)\s+(grandson|granddaughter|son|daughter|nephew|niece)(\s+(?:of|aged)\s+(?:about\s+|around\s+|only\s+|just\s+)?|,\s*(?:aged\s+|about\s+)?)"
                 r"(\d{1,2}|[a-z]+)((?:[- ]years?[- ]old)?)(?=\s*[,.]|\s+(?:with|wearing)\b)", sahneler[0], re.I)
    yas = m and (int(m[5]) if m[5].isdigit() else _EVLAT_YASI.get(m[5].lower(), 0))
    if not yas or not 3 <= yas <= 17 or not (m[6] or re.search(r"\bof\b|\baged\b", m[4])):
        return metin
    cins = "girl" if m[3].lower() in ("granddaughter", "daughter", "niece") else "boy"
    yeni = f"A {cins}{m[4]}{m[5]}{m[6]}, {m[1].lower()} {m[2]} {m[3]}"
    return " ||| ".join(yeni + x[m.end():] if x.startswith(m[0]) else x for x in sahneler)


# kahramanın işi yalnız olayda yazılınca işyerinden tanınır; sürücü, garson, doktor gibi karşısındakine hizmet edenler yok
_ISYERI = ((r"teacher|schoolteacher|schoolmaster|schoolmistress", r"school\s?room|classroom|blackboard|chalkboard|school\s?house"), (r"lumberjack|woodcutter|woodsman|logger", r"forest|pines?|axe|logs?|trunk|timber"), (r"baker", r"bakery|dough|brick\s+oven|flour"), (r"cook|chef", r"kitchens?|stew|galley"), (r"potter", r"pottery|kiln|clay|potter's"),
           (r"blacksmith|smith", r"forge|anvil|smithy"), (r"fisherman|fisher", r"(?:fishing|rowing|wooden)\s+boat|nets?|harbou?r|quay|oilskins?"), (r"farmer", r"farm|barn|plough|plow|wheat"),
           (r"shepherd|herder|goatherd", r"flock|sheep|pasture|goats"), (r"carpenter|woodcarver|carver|joiner", r"workbench|sawdust|wood\s+shavings|carpentry|chisels?"), (r"tailor|seamstress", r"sewing|fabric|tailor's"),
           (r"painter|artist", r"studio|easel|canvas(?:es)?"), (r"gardener", r"greenhouse|garden|flowerbeds?"), (r"cobbler|shoemaker", r"shoes|cobbler's"), (r"watchmaker|clockmaker", r"clocks?|gears"), (r"beekeeper", r"hives?|beehives?"),
           (r"weaver", r"loom"), (r"archaeologist|excavator", r"dig\s+site|excavation|string\s+grids?"), (r"miner", r"mine|coal"), (r"mechanic", r"garage|engines?"), (r"glassblower", r"furnace|glass"), (r"scribe|calligrapher", r"ink|scrolls?|reed\s+pens?|quills?"), (r"sculptor|stonemason|mason", r"marble|stone\s+blocks?|chisels?"))


# Giysisi işini yalnız sahnelerin hepsinde öyle anılırsa belli eder: önlüklü adamın dükkânına başka bir fırıncı da girebilir
_GIYSIYLE_IS = tuple((re.compile(rf"\bwearing\b.*\b(?:{x})\b", re.I | re.S), y) for x, y in (
    (r"cassock|clerical\s+collar", "priest"), (r"(?:monk|nun)['’]?s?\s+(?:robes?|habit)|(?:saffron|orange|brown)\s+robes?|habit", "monk nun"), (r"crown|tiara|diadem", "king queen prince princess emperor empress sultan"),
    (r"(?:navy|naval|captain['’]?s?|peaked|sailor['’]?s?)\s+(?:[a-z]+\s+)?(?:coat|cap|uniform|jacket|hat|shirt)", "captain sailor"), (r"oilskins?|waders|rubber\s+boots", "fisherman fisherwoman"),
    (r"apron", "baker cook chef blacksmith smith potter cobbler shoemaker carpenter butcher florist barista tailor seamstress glassblower toymaker clockmaker jeweler painter"),
    (r"breastplate|cuirass|chain\s?mail|(?:ring\s?)?mail\s+(?:shirt|coat|hauberk)|hauberk|scale\s+armou?r", "captain commander general warrior soldier centurion legionary knight"),
    (r"overalls|coveralls|jumpsuit", "mechanic farmer engineer painter"), (r"straw\s+hat", "farmer fisherman gardener"), (r"armou?r|hakama", "samurai")))


def _giysisinden_adi(sahneler: list[list[str]], ortak, bas: str, yan: str, ad: str) -> str:
    """"wearing a chainmail shirt ... The knight stands" (kuşatma kampı, 208. tur): giysisinden işi belli olan kahramanın olaydaki adı; belli değilse ""."""
    from otonom_denetci import _GIYSININ_ISI, adindan_cinsi

    olaylar = [[x for x in c if x not in ortak and not _YAN_TARIFI.match(x) and not x.startswith("Key object:")] for c in sahneler]
    hepsi, kalan = " ".join(x for c in olaylar for x in c), " ".join([bas, yan, *(x for x in ortak if x != bas)])
    if re.search(rf"\bthe\s+(?:old\s+|young\s+)?{ad}\b", hepsi, re.I):
        return ""
    def anar(y: str, metin: str) -> bool:
        return bool(re.search(rf"\bthe\s+(?:old\s+|young\s+)?{y}\b(?!-)", metin, re.I))
    def tek(y: str) -> bool:
        return not re.search(rf"\b{y}s?\b", kalan, re.I) and not re.search(rf"\b(?:an?|another|other|two|three|second|his|her|their)\s+(?:[\w-]+\s+)?{y}\b|\b{y}s\b", hepsi, re.I)
    adaylar = {y for kalip, isler in _GIYSININ_ISI if kalip.search(bas) for y in isler.split() if y not in ("nurse", "medic", "officer", "worker", "player", "rider") and anar(y, hepsi)}
    adaylar |= {y for kalip, isler in _GIYSIYLE_IS if kalip.search(bas) for y in isler.split() if all(anar(y, " ".join(c)) for c in olaylar)}
    if len(adaylar) != 1 or not tek(y := adaylar.pop()):
        return ""
    # "The doctor checks his pulse", "The cook hands him a bowl": yanında aynı cinsten biri yoksa "him" kahramandır, işiyle anılan başkasıdır
    erkek = adindan_cinsi(bas) in ("man", "boy")
    onu = r"\bhim\b" if erkek else r"\bher(?=\s*[.,;!]|\s+(?:the|an?|to|into|up|down|from|with|on|in|at|away|back|and)\b)"
    yaninda = re.search(r"\b(?:man|boy|he|his|father|grandfather|brother|son|king|prince)\b" if erkek else r"\b(?:woman|girl|she|her|mother|grandmother|sister|daughter|queen|princess)\b", yan, re.I)
    return "" if not yaninda and any(anar(y, x) and re.search(onu, x, re.I) for c in olaylar for x in c) else y


def kahramanin_takma_adi(metin: str) -> str:
    """"The creature yawns" (mağaradaki ejderha), "The old railwayman drops onto his knees" (istasyondaki dede, 1 Ocak): başka canavarın ya da yaşlının olmadığı filmde kahramanın kendisidir."""
    from otonom_denetci import _INSANLAR, _MESLEK, _insan, adindan_cinsi
    from otonom_kareler import _AILE_KISA, _ESKI_USTA, _YASLI_SOZU, _ad, canli_hayvan, cogul

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    yanlar = {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    ad, olay = _ad(bas), " ".join(x for c in sahneler for x in c if x not in ortak and not _YAN_TARIFI.match(x))
    if not ad or cogul(bas):
        return metin
    # "Nana hangs a hide over the entrance", "His granny lays her arm around his shoulders" (buzdaki nine, 1 Ocak): filmin ninesi kahramandır, adı geçmeyince denetçi kişileri saymıyordu
    if (kisalt := _AILE_KISA.get(ad.lower())) and not any(re.search(rf"\b(?:{ad}|(?i:{kisalt}))\b", t) for t in yanlar.values()) and not re.search(rf"\b(?:an?|another)\s+(?:(?i:{kisalt})|{ad})\b", olay):
        for c in sahneler:
            for k, x in enumerate(c):
                c[k] = x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"(?:\b(?:His|Her|Their|The|his|her|their|the)\s+(?i:{kisalt})\b|(?<![\w-])(?:{kisalt}|{kisalt.lower()})\b)(?!\s+(?:{ad})\b)", lambda m: (
                    "The " if m[0][0].isupper() and re.search(r"(?:^|[.!?]\s|[\"“])$", x[:m.start()]) else "the ") + ad, x)
    # "Grandma holds the doll up to the light" (seksenindeki emekli terzi, 1 Ocak): yanında başka yaşlı yoksa kahramandır, başkası sanılıp kişi soruları düşüyordu
    if _insan(bas) == 1 and _YASLI_SOZU.search(bas) and not any(_YASLI_SOZU.search(t) for t in yanlar.values()) and (cins := adindan_cinsi(bas)) in ("man", "woman"):
        buyuk = r"grandma|granny|grandmother|nana" if cins == "woman" else r"grandpa|grandad|granddad|grandfather|gramps"
        for c in sahneler if not re.search(rf"\b(?:an?|another)\s+(?:{buyuk})\b|\b(?:{buyuk})['’]s\b", olay, re.I) else []:
            for k, x in enumerate(c):
                c[k] = x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"(?:\b[Tt]he\s+(?i:{buyuk})\b|\b(?:{'|'.join(y.capitalize() for y in buyuk.split('|'))})\b)", lambda m: (
                    "The " if re.search(r"(?:^|[.!?]\s|[\"“])$", x[:m.start()]) else "the ") + ad, x)
    # "The builder strokes the planks" (Viking gemi ustası "shipbuilder", 2 Ocak): adının yarısıyla anılan kahraman yabancı sanılıyor, kişi sorusu hiç sorulmuyordu
    if (m := re.fullmatch(r"[a-z]{3,}?(builder|maker|smith|keeper|painter|carver|hunter|diver|singer|dancer|player|master|seller|driver|catcher|tamer|mender|cutter|blower|weaver|binder|wright|herder)", ad.lower())) and not any(
            re.search(rf"{m[1]}s?\b", t, re.I) for t in yanlar.values()) and not re.search(rf"\b(?:an?|another|two)\s+(?:[\w-]+\s+)?{m[1]}s?\b", olay, re.I):
        for c in sahneler:
            for k, x in enumerate(c):
                c[k] = x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the\s+(?:old\s+)?){m[1]}\b", rf"\1{ad.lower()}", x, flags=re.I)
    # "The master closes his eyes" (Rönesans mucidi ve çırağı, 1 Ocak): yanında çırağı olan usta kahramandır, dük sanılıp dük de çiziliyordu
    if _insan(bas) == 1 and ad not in ("boy", "girl") and ad != "master" and any(re.search(r"\b(?:pupil|apprentice|disciple|student)$", a) for a in yanlar) and not re.search(
            r"\bmasters?\b", " ".join(yanlar.values()), re.I) and not re.search(
            r"\b(?:an?|another|his|her)\s+(?:[\w-]+\s+)?master\b", olay, re.I):
        # "A Renaissance painter's model ... The master lays his hand on the apprentice's head" (ressam, modeli ve çırağı, 1 Ocak): usta, yanındaki ressamdır
        ustalar = [re.sub(r"^(?:the|an?)\s+", "", a, flags=re.I) for a in yanlar if re.search(r"(?:painter|sculptor|potter|carver|maker|smith|baker|tailor|weaver|carpenter|mason|cook|chef|builder|cutter|printer|jeweler|artist)$", a)]
        usta = ad if not ustalar else ustalar[0] if len(ustalar) == 1 and re.search(rf"\b{ustalar[0].split()[-1]}['’]s\b", bas.split("wearing")[0]) else ""
        # "The master shipwright runs his palm along the rib" (Osmanlı tersanesi, 265. tur): yalnız "master" değişince "The man shipwright" kalıyordu
        zanaat = [y for y in ("shipwright", "carpenter", "builder", "mason", "smith", "blacksmith", "goldsmith", "potter", "weaver", "carver", "painter", "baker", "cook", "chef", "tailor", "sculptor", "craftsman", "craftswoman", "artisan", "calligrapher",
                              "founder", "glassblower", "luthier", "swordsmith", "bookbinder", "cobbler", "saddler", "jeweler") if y not in " ".join(yanlar.values()).lower()]
        for c in sahneler if usta else []:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:old\s+|great\s+)?master(?:\s+(?:{'|'.join(zanaat)}))?\b(?!\s*(?:key|plan|copy|[a-z]+(?:er|wright|smith|mason|sman|swoman|tailor|artisan|chef|cook|luthier|sculptor))\b|['’]s\s+(?:house|shop|workshop)\b)", rf"\1 {usta}", x, flags=re.I) for x in c]
    # "The woman in orange throws herself flat" (turuncu ceketli dağ kurtarıcısı, 1 Ocak): üstündeki renk yalnız onda olan kahramandır
    if _insan(bas) == 1 and (cins := adindan_cinsi(bas)) in ("man", "woman") and "wearing" in bas:
        for c in sahneler:
            for k, x in enumerate(c):
                c[k] = x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b([Tt]he)\s+{cins}\s+in\s+({_RENK_SOZU})(?=\s*[.,;!]|\s+(?:\w+ly\s+)?[a-z]+s\b)", lambda m: f"{m[1]} {ad}" if (
                    r_ := re.compile(rf"\b{m[2]}\s+(?:[\w-]+\s+){{0,2}}?(?:{_GIYSI_ADI}|jersey|tracksuit|jumpsuit|uniform|parka|kaftan|caftan|leotard|nightgown|spacesuit|wetsuit|swimsuit|toga|kimono|poncho|scrubs|"
                                     rf"tank\s+top)", re.I)).search(bas.split("wearing", 1)[1]) and not any(r_.search(t) for t in yanlar.values()) else m[0], x)
    if _insan(bas) == 1 and ad in ("man", "woman", "boy", "girl") and "wearing" in bas and (isi := _giysisinden_adi(sahneler, ortak, bas, " ".join(yanlar.values()), ad)):
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the\s+(?:old\s+|young\s+)?){isi}\b(?!-)(?!\s+(?:statue|figurine|piece|armou?r|costume|uniform|suit|helmet|toy|game|school|hat|bus|hall|table|class|shop|boat)\b)", rf"\1{ad}", x, flags=re.I) for x in c]
    # "The lantern keeper turns away, trims the wick" (Selçuklu yolundaki ihtiyar, 2 Ocak): elindeki eşyayla anılan kahramandır, kareye başka bir bekçi giriyordu
    if _insan(bas) == 1 and (esya := re.search(r"Key object:\s+the\s+(?:[\w-]+\s+)?([a-z]+),", metin)) and not re.search(rf"\b(?:an?|another)\s+(?:[a-z]+\s+)?{esya[1]}\s+(?:keeper|bearer|maker|mender|carrier)\b", metin, re.I) and not re.search(
            r"\b(?:keeper|bearer|maker|mender|carrier)\b", " ".join([bas, *yanlar.values()]), re.I):
        yaslisi = f"{m[1]} {ad}" if (m := re.match(r"(?:An?|The)\s+(old|elderly)\s+(?:man|woman)\b", bas)) and ad in ("man", "woman") else ad
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:(?:old|young|little)\s+)?{esya[1]}[\s-]+(?:keeper|bearer|maker|mender|carrier)\b(?!['’]s?\s+(?:shop|house|hut|workshop|stall)\b)", rf"\1 {yaslisi}", x, flags=re.I) for x in c]
    # "wearing a page's blue tabard ... The page stands on a stool" (kral mutfağındaki çocuk, 2 Ocak): giysisinin sahibi kahramandır, kareye üçüncü kişi giriyordu
    if _insan(bas) == 1 and (giyen := re.search(r"\b(?!(?:man|woman|boy|girl|child|lady|king|queen|father|mother|brother|sister|grand\w+|husband|wife|uncle|aunt|son|daughter|friend|nobody|someone|baby|doll|neighbou?r)\b)([a-z]{3,})['’]s\s+(?:[a-z-]+\s+){0,2}?(?:tabard|"
                                      r"uniform|cap|robe|habit|apron|coat|jacket|hat|tunic|livery|smock|vest|cassock|costume|overalls|shirt|whites|trousers|clogs|boots|dress|outfit|blouse|gown)\b",
                                            bas.split("wearing", 1)[-1] if "wearing" in bas else "")) and not re.search(rf"\b{giyen[1]}\b", " ".join(yanlar.values()), re.I) and not re.search(rf"\b(?:an?|another|two)\s+(?:[a-z]+\s+)?{giyen[1]}s?\b|\b{giyen[1]}s\b", olay, re.I):
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:(?:old|young|little)\s+)?{giyen[1]}\b(?!['’-]|\s+of\b)(?=\s+(?:\w+ly\s+)?[a-z]+s\b|[.,;!])", rf"\1 {ad}", x, flags=re.I) for x in c]
    # "A man of thirty-six … A misty pine forest. The lumberjack pretends not to see" (ormandaki baba ve oğlu, 2 Ocak): işyeri filmin dünyası olan kahramandır, kareye üçüncü kişi giriyordu
    if _insan(bas) == 1 and (cins := adindan_cinsi(bas)) in ("man", "woman") and ad == cins:
        dunyasi, karakterler = f"{bas} {' '.join(x for x in sahneler[0] if x in ortak)} {' '.join(x for c in sahneler for x in c if x.startswith('Key object:'))}", " ".join(yanlar.values())
        for isi, kanit in _ISYERI:
            kalip = re.compile(rf"\b(the)\s+(?:(?:old|young|tired|weary|big|burly|poor|exhausted)\s+)?({isi})\b(?=\s+(?:\w+ly\s+)?[a-z]+s\b|\s*[.,;!]|['’]s\s+(?!shop|house|hut|stall|wife|son|daughter|workshop))", re.I)
            sozu = [x for c in sahneler for x in c if x not in ortak and not _YAN_TARIFI.match(x) and kalip.search(x)]
            if not sozu or re.search(rf"\b(?:{isi})s?\b|\b(?:{kanit})\b", karakterler, re.I) or not re.search(rf"\b(?:{kanit})\b", dunyasi, re.I) or re.search(rf"\b(?:an?|another|two|other)\s+(?:[a-z]+\s+)?(?:{isi})s?\b", olay, re.I):
                continue
            # "The baker hands him a loaf", "The man nods at the baker": fırıncı başka biridir
            if any(re.search(rf"\bthe\s+(?:[a-z]+\s+)?{ad}\b" + (r"|\bhim\b" if cins == "man" else r"|\bher\b(?=\s*[.,;!]|\s+(?:the|an?|by|in|on|to|with|from|up|back)\b)"), x, re.I) for x in sozu):
                continue
            adi = f"old {ad}" if re.match(r"An?\s+(?:old|elderly)\s", bas) else ad
            for c in sahneler:
                c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else kalip.sub(rf"\1 {adi}", x) for x in c]
    # "The patient winces as if in pain, and holds out his hand" (pijamalı dede ve hemşire, 2 Ocak): hastanede pijamayla yatan kahramandır, kareye başka hasta giriyordu
    if _insan(bas) == 1 and re.search(r"\bp[ay]jamas?\b|\bhospital\s+gown\b|\bnight(?:gown|shirt)\b", bas, re.I) and re.search(r"\b(?:hospital|clinic|ward|sickroom|infirmary)\b", " ".join(x for x in sahneler[0] if x in ortak), re.I) and not re.search(
            r"\bpatients?\b|\bp[ay]jamas?\b|\bhospital\s+gown\b", " ".join(yanlar.values()), re.I) and not re.search(r"\b(?:an?|another|other|two)\s+(?:[a-z]+\s+)?patients?\b|\bpatients\b", olay, re.I):
        hastanin_adi = f"{m[1]} {ad}" if (m := re.match(r"(?:An?|The)\s+(old|elderly)\s", bas)) else f"old {ad}" if ad in ("man", "woman") and re.search(r"\bof\s+(?:about\s+)?(?:sixty|seventy|eighty|ninety)", bas) else ad
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(r"\b(the)\s+(?:(?:old|young|poor|tired|sleeping)\s+)?patient\b(?!['’]s\s+(?:room|bed|chart|file)\b)", rf"\1 {hastanin_adi}", x, flags=re.I) for x in c]
    # "The widow throws her head back" (tavan arasındaki nine ile torunu, 2 Ocak): yanında başka yetişkin kadın yoksa dul kahramandır, başkası sanılıyordu
    if _insan(bas) == 1 and (dul := {"woman": "widow", "man": "widower"}.get(adindan_cinsi(bas) or "")) and (yasi := re.search(r"\bof\s+(?:about\s+)?([a-z]+)", bas)) and re.match(r"thirty|forty|fifty|sixty|seventy|eighty|ninety", yasi[1]) and not re.search(
            rf"\b{dul}\b", f"{bas} {' '.join(yanlar.values())}", re.I) and not re.search(rf"\b(?:an?|another)\s+(?:[a-z]+\s+)?{dul}\b", olay, re.I) and not any(adindan_cinsi(t) == adindan_cinsi(bas) for t in yanlar.values()):
        dulun_adi = f"old {ad}" if re.match(r"An?\s+(?:old|elderly)\s", bas) else ad
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:(?:old|young)\s+)?{dul}\b(?!['’]s\s+(?:house|walk|peak)\b)", rf"\1 {dulun_adi}", x, flags=re.I) for x in c]
    # "The punk pulls one earphone out" (deri ceketli kız ile rahibe, 2 Ocak): giysisinden ötürü öyle anılan kahramandır
    if _insan(bas) == 1 and (soz := next((y for kalip, y in ((r"leather\s+jacket|mohawk|ripped\s+(?:black\s+)?jeans", "punk|rocker"), (r"leather\s+(?:jacket|vest)", "biker")) if re.search(rf"\b(?:{kalip})\b", bas, re.I) and re.search(
            rf"\bthe\s+(?:[a-z]+\s+)?(?:{y})\b", olay, re.I)), "")) and not any(re.search(rf"\b(?:{soz}|leather\s+jacket)\b", t, re.I) for t in yanlar.values()) and not re.search(rf"\b(?:an?|another|two)\s+(?:[a-z]+\s+)?(?:{soz})\b", olay, re.I):
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:(?:young|old|little|silver-haired|pale)\s+)?(?:{soz})\b(?!['’]s?\s+(?:club|bar)|\s+(?:band|club|girl|boy|music|concert)\b)", rf"\1 {ad}", x, flags=re.I) for x in c]
    # "The tin man catches the plant", "The metal gardener tilts his head" (bahçıvan robot, 1 Ocak): insan sanılıp karede ikinci biri çıkıyordu
    if ad in ("robot", "android", "droid") and not re.search(r"\b(?:robot|android|droid)\b", " ".join(yanlar.values()), re.I):
        isleri = "|".join(y for y in re.findall(r"[a-z]+", bas.split(" with ")[0].lower()) if re.fullmatch(rf"{_MESLEK}|{_INSANLAR}", y)) or "-"
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:tin|metal|iron|steel|mechanical|rusty|copper|brass)\s+(?:man|giant|fellow|friend|creature|helper|being|guy|"
                                                            rf"{isleri})\b", rf"\1 {ad}", x, flags=re.I) for x in c]
            # "The tall machine draws the other half with a pen" (kütüphaneci robot, 1 Ocak)
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(r"\b(the)\s+(?:(?:tall|big|old|huge|small|little|gentle|metal|copper)\s+)?(?:machine|automaton)\b(?!['’-])(?=\s+(?:\w+ly\s+)?[a-z]+s\b)", rf"\1 {ad}", x, flags=re.I) for x in c] \
                if len(re.findall(r"\bmachines?\b", f"{' '.join(ortak)} {olay}", re.I)) == len(re.findall(r"\bthe\s+(?:[a-z]+\s+)?machine\b", olay, re.I)) else c
    # "The vixen bares her teeth and stands over her young" (tilki ana, 1 Ocak)
    if (disisi := _HAYVANIN_CINSI.get(ad.lower())) and canli_hayvan(bas) and not any(re.search(rf"\b(?:{disisi})\b", t, re.I) for t in yanlar.values()) and not re.search(rf"\b(?:an?|another)\s+(?:{disisi})\b", olay, re.I):
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:{disisi})\b", rf"\1 {ad}", x, flags=re.I) for x in c]
    if canli_hayvan(bas) and len(yavrusu := [a for a in yanlar if re.search(r"\b(?:cub|kitten|puppy|pup|foal|calf|lamb|fawn|chick|duckling|piglet|joey|gosling|kit|colt|baby)\b", yanlar[a], re.I)]) == 1:
        for c in sahneler:
            for k, x in enumerate(c):
                if x not in ortak and not _YAN_TARIFI.match(x) and (m := re.search(r"\b(?:his|her|its)\s+(?:young|baby|little\s+one|child|offspring)\b(?=\s*(?:[.,;!]|$)|\s+(?:and|with|in|on|by|under|behind|close|"
                                                            r"from|against)\b)", x, re.I)):
                    c[k] = f"{x[:m.start()]}{'The' if not m.start() else 'the'} {re.sub(r'^the ', '', yavrusu[0])}{x[m.end():]}"
                    var = [n for n, y in enumerate(c) if _YAN_TARIFI.match(y)]
                    if len(var) < 2 and not any(yanlar[yavrusu[0]] in c[n] for n in var):          # yavru o sahneye tarifiyle gelir
                        c.insert(var[-1] + 1 if var else k, f"{'Third' if var else 'Second'} character: {yanlar[yavrusu[0]]}")
                    break
    # "The kite maker's son leans on his shoulder" (damdaki uçurtmacının oğlu, 1 Ocak): tarifin başındaki söz kahramanın kendisidir
    if isi := re.search(rf"\b([a-z]+)['’]s\s+({_EVLAT})\b", " ".join(bas.split("wearing")[0].split(",")[:2])):
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:[a-z-]+\s+){{0,2}}?{isi[1]}['’]s\s+{isi[2]}\b(?!['’-])", rf"\1 {ad}", x, flags=re.I) for x in c]
    # "The baker boy pulls the little girl under the millstone" (Pompeii'deki fırıncının oğlu, 1 Ocak)
    if ad in ("boy", "girl") and (isi := re.search(rf"\b([a-z]+)['’]s\s+(?:{_EVLAT}|apprentice|assistant|helper)\b", bas)) and not any(re.search(rf"\b{isi[1]}\b", t, re.I) for t in yanlar.values()):
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:(?:young|little)\s+)?{isi[1]}\s+(?:{ad}|kid|child|lad)\b", rf"\1 {ad}", x, flags=re.I) for x in c]
    # "The daughter sets the last violet", "The little baker curtsies" (Viyanalı pastacının kızı, 1 Ocak): filmin tek çocuğu, adı "girl" olan kahramandır
    if ad in ("boy", "girl") and not any(re.search(rf"\b(?:boy|girl|child|kid|baby|toddler|teen\w*|{_EVLAT})\b", t, re.I) for t in yanlar.values()):
        meslegi = {y[1].lower() for y in re.finditer(rf"\bthe\s+(?:little|young|small|tiny)\s+((?:{_MESLEK}|{_INSANLAR})|helper|"
                                                     rf"assistant)\b", olay, re.I)} - {ad, "man", "woman", "lady"} - {y for t in yanlar.values() for y in re.findall(r"[a-z]+", t.lower())}
        evladi = _EVLAT if re.search(rf"['’]s\s+(?:{_EVLAT})\b", bas) else "-"
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:(?:little|young|small|tiny)\s+(?:{'|'.join(sorted(meslegi)) or '-'})|{evladi})\b(?!['’]?s\b)", rf"\1 {ad}", x, flags=re.I) for x in c]
    # "the pastry cook catches it with his bare hands" kızın babası, "The old glassblower closes the apprentice's fingers" çırağın ustasıdır
    if (isi := re.search(rf"\b(?:([a-z]+)\s+)?([a-z]+)['’]s\s+(?:(?:young\s+)?(?:apprentice|assistant|helper|pupil)|{_EVLAT})\b", bas)) and (
            anasi := next((a for a in yanlar if re.search(r"\b(?:father|mother|master|mistress|teacher|boss)$", a)), "")) and not any(
            re.search(rf"\b{isi[2]}\b", t, re.I) for t in yanlar.values()) and not re.search(rf"\b(?:an?|another)\s+(?:[\w-]+\s+)?{isi[2]}\b", olay, re.I):
        for c in sahneler:
            # "The dyer's girl stirs the vat" (Sur'daki boyacının kızı, 1 Ocak): kahramanın kendisidir
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:old\s+)?(?:{isi[1] or '-'}\s+)?{isi[2]}['’]s\s+(?:(?:little|young)\s+)?(?:girl|boy|child|kid|lad|apprentice|helper|"
                                                            rf"{_EVLAT})\b", rf"\1 {ad}", x, flags=re.I) for x in c]
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:old\s+)?(?:{isi[1] or '-'}\s+)?{isi[2]}\b(?!['’]s\s+(?:shop|hut|house|workshop)\b)", rf"\1 {anasi.split(' ', 1)[-1]}", x, flags=re.I) for x in c]
    # "The old miller's wife lifts her chin" (değirmencinin dul karısı, 1 Ocak): kahramanın kendisidir, "The widow's wife" olmuştu
    if (esi := re.match(r"an?\s+(?:[\w-]+\s+){0,4}?([a-z]+)['’]s\s+(?:widow|wife)\b", bas, re.I)):
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:(?:old|elderly|late|dead|young|poor)\s+)?{esi[1]}['’]s\s+(?:wife|widow|woman)\b", rf"\1 {ad}", x, flags=re.I) for x in c]
    # "A pregnant firefighter's husband ... The firefighter grabs the lid" (itfaiyeci karısı, 1 Ocak): işi yapan, yandaki eştir; koca sanılıyordu
    if (esi := re.search(r"\b([a-z]+)['’]s\s+(wife|husband)\b", bas.split("wearing")[0], re.I)) and (yandaki := next((a for a in yanlar if a == ("the wife" if esi[2].lower() == "husband" else "the husband")), "")) and not re.search(
            rf"\b(?:an?|another|his|her)\s+(?:[\w-]+\s+)?{esi[1]}\b", olay, re.I):
        for c in sahneler:
            for k, x in enumerate(c):
                if x not in ortak and not _YAN_TARIFI.match(x) and (y := re.sub(rf"\b(the)\s+(?:(?:old|young|brave|tall|pregnant)\s+)?{esi[1]}\b(?!['’]s\s+(?:wife|husband)\b)", rf"\1 {yandaki[4:]}", x, flags=re.I)) != x:
                    c[k], var = y, [z for z in c if _YAN_TARIFI.match(z)]
                    if len(var) < 2 and not any(yanlar[yandaki] in z for z in var):
                        c.insert(next(j for j, z in enumerate(c) if z not in ortak and not _YAN_TARIFI.match(z) and not z.startswith("Key object:")), f"{'Third' if var else 'Second'} character: {yanlar[yandaki]}")
                        break
    # "An elderly lighthouse keeper's widow ... The old keeper strokes her cap" (fenerci dul, 1 Ocak): feneri artık o bekler
    if (esi := re.match(r"an?\s+(?:[\w-]+\s+){0,4}?([a-z]+)['’]s\s+(?:widow|wife|widower|husband)\b", bas, re.I)) and not any(re.search(rf"\b{esi[1]}\b", t, re.I) for t in yanlar.values()) and not re.search(
            rf"\b(?:an?|another|her|his)\s+(?:[\w-]+\s+)?{esi[1]}\b", olay, re.I):
        for c in sahneler:
            # "The young hunter pulls off the red hood too early" (kartalcının dulu ve yeğeni, 1 Ocak): genç olan yaşlı dul değildir
            genci = "" if re.search(r"\b(?:old|elderly)\b|\b(?:fif|six|seven|eigh|nine)ty\b|\bin\s+(?:his|her)\s+(?:\w+\s+)?(?:fifties|sixties|seventies|eighties)\b", bas.split("wearing")[0], re.I) else "young|"
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:(?:old|elderly|aged|{genci}weathered)\s+)?{esi[1]}(?:\s+(?:woman|man|lady))?\b(?!['’]s\b)", rf"\1 {ad}", x, flags=re.I) for x in c]
    # "Her uncle heaves himself aboard" (define dalgıcı ve yeğeni), "Her nan clings to the railing" (1 Ocak): yan kişinin ağzından anılan kahramandır, başkası sanılıp kişi soruları düşüyordu
    if _insan(bas) == 1 and (cins := adindan_cinsi(bas)) in ("man", "woman") and (yakini := next((z[cins == "woman"] for y, z in _YAKIN_AKRABA.items() if any(re.search(rf"\b(?:{y})$", t) for t in yanlar)), "")) and not any(
            re.search(rf"\b(?:{yakini})\b", t, re.I) for t in yanlar.values()) and not re.search(rf"\b(?:an?|another|late|dead|old)\s+(?:{yakini})\b|\b(?:{yakini})['’]s\b", olay, re.I) and not re.search(
            r"\b(?:photo\w*|picture|portrait|grave|memory|ghost|dream)\b", olay, re.I):
        for c in sahneler:
            for k, x in enumerate(c):
                if x not in ortak and not _YAN_TARIFI.match(x):
                    c[k] = re.sub(rf"^(?:(?:His|Her|The)\s+(?:{yakini})|{'|'.join(y.capitalize() for y in yakini.split('|'))})\b(?=\s+(?:\w+ly\s+)?[a-z]+s\b)", f"The {ad}", x)
                    c[k] = re.sub(rf"\bthe\s+(?:{yakini})\b", f"the {ad}", c[k])
    # "The granddaughter steps in front of her grandfather" (Varanasi'li dokumacı, 252. tur): tarifi "An old man" olan kahraman cümlenin içinde başka bir adla anılınca ikinci yaşlı sanılır
    if _insan(bas) == 1 and (cins := adindan_cinsi(bas)) in ("man", "woman"):
        for yavru, buyuk in ((t[4:], z[cins == "woman"]) for t in yanlar for y, z in _YAKIN_AKRABA.items() if re.fullmatch(rf"the\s+(?:{y})", t)):
            from otonom_kim import yasli_adi
            tam = yasli_adi(bas)
            onun = "her" if re.search(r"daughter|niece|wife$", yavru) else "his" if re.search(r"son|nephew|husband$", yavru) else "(?:his|her)"
            if buyuk == "-" or any(re.search(rf"\b(?:{buyuk})\b", t, re.I) for t in yanlar.values()) or re.search(rf"\b(?:an?|another|late|dead)\s+(?:{buyuk})\b", olay, re.I) or re.search(
                    r"\b(?:photo\w*|picture|portrait|grave|memory|ghost|dream)\b", olay, re.I):
                continue
            for c in sahneler:
                c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"(?<=[a-z]\s){onun}\s+(?:{buyuk})\b(?!\s+(?:clock|chair|watch|[a-z]+ed)\b)", f"the {tam}", x)
                        if re.match(rf"(?:The|Her|His)\s+{yavru}\b", x) else x for x in c]
    # "the tramway veteran throws his arms in the air" (emekli vatman, 1 Ocak)
    if _insan(bas) == 1 and re.search(r"\b(?:retired|former|veteran|old|elderly)\b|\bin\s+(?:his|her)\s+(?:\w+\s+)?(?:fifties|sixties|seventies|eighties)\b", bas.split(" wearing ")[0], re.I) and not any(
            re.search(r"\bveteran\b", t, re.I) for t in yanlar.values()) and len(re.findall(r"\bveterans?\b", olay, re.I)) == len(re.findall(r"\bthe\s+(?:[\w-]+\s+)?veteran\b", olay, re.I)) and not any(
            _YASLI_SOZU.search(t) or re.search(r"\b(?:soldier|guard|watchman|sailor|fighter|knight|officer)\b", t, re.I) for t in yanlar.values()):
        for c in sahneler:
            c[:] = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(r"\b(the)\s+(?:[\w-]+\s+)?veteran\b", rf"\1 {ad}", x, flags=re.I) for x in c]
    metin = " ||| ".join(" ".join(c) for c in sahneler)
    if re.fullmatch(r"dragon|dinosaur|monster|griffin|unicorn|phoenix|yeti|troll|ogre", ad, re.I):
        if any(_insan(t) != 1 for t in yanlar.values()) or re.search(r"\b(?:an?|another|two|other|some|his|her)\s+(?:[\w-]+\s+)?(?:beast|creature|monster|animal)s?\b", olay, re.I):
            return metin
        kalip = r"\b(the)\s+(?:(?:scaly|green|huge|great|winged|fire-breathing|mighty|old|big|giant|sleepy|enormous|strange|gentle)\s+)?(?:beast|creature|monster|animal)\b"
    elif _insan(bas) == 1 and _YASLI_SOZU.search(bas) and not any(_YASLI_SOZU.search(t) or canli_hayvan(t) and re.search(r"\bold\b", t) for t in yanlar.values()) and adindan_cinsi(bas) in ("man", "woman"):
        kalip = (rf"\b(the)\s+(?:old|elderly|aged)\s+(?:{_ESKI_USTA}|railwayman|conductor|fellow|storyteller|veteran|{'gentleman' if adindan_cinsi(bas) == 'man' else 'lady'})\b(?!['’]s\s+(?:hut|cabin|house|boat|shop|"
                rf"grave|wife|widow|son|daughter|grandson|granddaughter|apprentice|dog|horse)\b)")
        if re.search(rf"\b(?:an?|another|two|other)\s+(?:old|elderly|aged)\s+(?:{_ESKI_USTA}|railwayman|conductor|fellow|storyteller|veteran|{'gentleman' if adindan_cinsi(bas) == 'man' else 'lady'})s?\b", olay, re.I):
            return metin
    else:
        return metin
    for c in sahneler:
        for k, x in enumerate(c):
            c[k] = x if x in ortak or _YAN_TARIFI.match(x) else re.sub(kalip, rf"\1 {ad}", x, flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


def kimin_kolu(metin: str) -> str:
    """"One arm curls around her finger" (ahtapot), "One wheel grabs the edge and lifts the white box" (teslimat robotu, 1 Ocak): sahibi yazılmayan kol insan kolu, "the white box" robotun taşıdığı bir kutu çizdirirdi."""
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    robot = re.match(r"(?:The|An?)\s+(?:[\w-]+,?\s+){0,4}?(robot|android|droid)\b", bas, re.I)
    # "She unscrews the flap on the metal back" (bodrumdaki robot köpek, 1 Ocak): sırtı açılan robot karede yoktu
    yanlar = {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    robotu = [a for a, t in yanlar.items() if re.match(r"the\s+(?:[\w-]+\s+)?(?:robot|android|droid)\b", a)]
    for c in sahneler if len(robotu) == 1 and not robot else []:
        for k, x in enumerate(c):
            if x in ortak or re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I):
                continue
            if (yeni := re.sub(r"\b(the)\s+((?:small\s+|cold\s+)?metal\s+(?:back|body|leg|head|paw|hand|arm|chest|belly|shell))\b(?!\s+of\b)", rf"{robotu[0]}'s \2", x, count=1, flags=re.I)) != x:
                c[k] = yeni
                var = [m[1].split(",")[0].lower() for y in c if (m := _YAN_TARIFI.match(y))]
                if robotu[0] not in var and len(var) < 2:
                    yer = next(j for j, y in enumerate(c) if y not in ortak and not _YAN_TARIFI.match(y))
                    c.insert(yer, f"{'Third' if var else 'Second'} character: {yanlar[robotu[0]]}")
                break
    for c in sahneler:
        yan = " ".join(x for x in c if _YAN_TARIFI.match(x))
        ahtapot = re.search(r"\b(octopus|squid)\b", f"{bas} {yan}", re.I)
        for k, x in enumerate(c):
            if x in ortak or re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I):
                continue
            if ahtapot:
                c[k] = x = re.sub(r"^(One|Another|Two|Three)\s+((?:long\s+|thin\s+|small\s+|curled\s+)?(?:arms?|tentacles?))\b(?!\s+of\b)", rf"\1 \2 of the {ahtapot[1].lower()}", x)
            if robot and not re.search(r"\b(?:robot|machine|box)\b", yan, re.I):
                ad = robot[1].lower()
                if not re.search(r"\bmachines?\b", bas, re.I) and not re.search(r"\b(?:an?|another|his|her|its|two)\s+(?:[\w-]+\s+)?machines?\b|\bmachines\b", metin.replace(bas, " "), re.I):
                    c[k] = x = re.sub(r"\b(the)\s+(?:(?:little|small|big|old|strange|kind|white|metal|green|grey|gray|red|blue|yellow|black|silver|rusty|round|iron|tin|rolling|walking)\s+)?machine\b", rf"\1 {ad}", x, flags=re.I)
                c[k] = x = re.sub(r"^(One|The\s+(?:left|right|front|back))\s+(wheel|arm|hand|track)\b(?!\s+of\b)", rf"\1 \2 of the {ad}", x)
                if re.search(r"\b(?:box|boxy|cube)\b", bas.split(". ")[0], re.I) and not re.search(r"\b(?:an?|another|his|her|its)\s+(?:[\w-]+\s+)?box\b", metin.replace(bas, " "), re.I):
                    c[k] = x = re.sub(r"\b(the)\s+(?:(?:little|small|big|heavy)\s+)?(?:white|metal|rusty|boxy|grey|yellow|red|blue)\s+box\b", rf"\1 {ad}", x, flags=re.I)
                c[k] = re.sub(r"\b(the)\s+((?:white|metal|round|cold|blue|little)\s+(?:lid|hand|arm|head|body|face|display)|display)\b(?!\s+of\b)", rf"\1 {ad}'s \2", x, flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


_BEDENINDE = r"boots?|shoes?|feet|foot|hands?|arms?|wrist|legs?|knees?|face|eyes|cheeks?|forehead|shoulders?|back|chest|head|hair|beard|fingers|grip|sleeve|jacket|coat|vest|hood|backpack"


def es_adiyla_gelen(metin: str) -> str:
    """"The little one toddles across the shiny floor" (dedesine gelen torun), "The young woman clings to her arm" (fırtınada balıkçının karısı, 1 Ocak): yalnız ona uyan başka bir sözle anılan yan kişi sahneye tarifiyle gelir."""
    from otonom_denetci import adindan_cinsi
    from otonom_kareler import _es_adiyla, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    yanlar = {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    yerler = [[k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)] for c in sahneler]
    if not all(yerler):
        return metin
    for a in [a for a in yanlar if not canli_hayvan(yanlar[a]) or re.search(r"\bmother\b", yanlar[a], re.I)]:          # "the elephant, a grey mother elephant ... The mother sways" (82-2)
        once = " ".join([bas, *(f"Second character: {t}" for b, t in yanlar.items() if b != a)])
        eski = [[c[k] for k in o] for c, o in zip(sahneler, yerler)]
        yeni = _es_adiyla(f"{once} {' ||| '.join(' '.join(x) for x in eski)}", yanlar[a])[len(once) + 1:].split(" ||| ")
        # "The ledge breaks away under the man's boots" (kadın kurtarıcı ve dağcı, 1 Ocak): kahramanın cinsinden olmayan tek kişidir
        cins = {y: adindan_cinsi(y) for y in (bas, *yanlar.values())}
        if (g := cins[yanlar[a]]) in ("man", "woman") and cins[bas] in ("man", "woman") and [*cins.values()].count(g) == 1 and not re.search(rf"\b(?:an?|another|other|two)\s+(?:[\w-]+\s+)?{g}\b", " ".join(yeni), re.I):
            yeni = [re.sub(rf"\b([Tt]he)\s+{g}(?=['’]s\s)", lambda m: f"{m[1]} {re.sub(r'^(?:the|an?|his|her) ', '', a)}", x) for x in yeni]
        yeni = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in yeni]
        kisa = re.escape(re.sub(r"^(?:the|an?|his|her)\s+", "", a))
        adi = re.compile(rf"\bthe\s+(?:[\w-]+\s+){{0,2}}?{kisa}\b(?!['’])|\bthe\s+{kisa}['’]s\s+(?:{_BEDENINDE})\b", re.I)
        for n, c in enumerate(sahneler):
            var = [m[1].split(",")[0].lower() for x in c if (m := _YAN_TARIFI.match(x))]
            if len(yeni) != len(sahneler) or a in var or len(var) > 1 or len(yeni[n]) != len(eski[n]) or not any(x != y and adi.search(x) for x, y in zip(yeni[n], eski[n])):
                continue
            for k, x in zip(yerler[n], yeni[n]):
                c[k] = x
            c.insert(yerler[n][0], f"{'Third' if var else 'Second'} character: {yanlar[a]}")
            yerler[n] = [k + 1 for k in yerler[n]]
    return " ||| ".join(" ".join(c) for c in sahneler)


_KOPEK_SOYU = r"husky|terrier|poodle|corgi|hound|mutt"
_AT_SOYU = "stallion mare steed gelding pony colt filly".split()
_KEDI_SOYU = "tabby tomcat siamese calico".split()


def cinsini_yaz(metin: str) -> str:
    """"the Saint Bernard, a huge brown and white Saint Bernard" (karda kurtarma, 1 Ocak): türü yazılmayan cins hayvan sayılmıyor, "the dog" diye anıldığı üç sahnede karede yoktu."""
    from otonom_kareler import turunu_yaz

    return turunu_yaz(metin)


_YIRTICI = r"fox|wolf|lion|lioness|tiger|tigress|leopard|panther|cheetah|jaguar|lynx|puma|cougar|cat|bear|eagle|hawk|falcon|owl|shark|crocodile|alligator|snake|cobra|python|hyena|coyote|dog|orca|weasel|ferret|badger"
_IRI_KEDI = ("lion", "lioness", "tiger", "tigress", "leopard", "panther", "cheetah", "jaguar", "lynx", "puma", "cougar")


def takma_adiyla(metin: str) -> str:
    """"The little scout hides behind a big ear", "The young cat lifts his paw" (fil, mirket ve aslan, 1 Ocak): birden çok hayvanlı filmde de yalnız birine uyan söz onundur; kedi değil aslandır."""
    from otonom_kareler import _COCUK_SOZU, _HAYVAN_ESI, _KUS_ADI, _YAVRU_ADI, _ad, bebek, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    yanlar = {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    # "The chick waddles across the snow", "The bird stops" (kameralı penguen, 1 Ocak): başka kuşun olmadığı sahnede kahramanın kendisidir
    if canli_hayvan(sahneler[0][0]) and (kendi := _ad(sahneler[0][0])) in _KUS_ADI | {"penguin", "ostrich", "swan"} and not any(_ad(t) in _KUS_ADI for t in yanlar.values()) and kendi not in ("bird", "chick"):
        govde = metin.replace(sahneler[0][0], " ")
        sozler = ["bird"] * (not re.search(r"\b(?:an?|another|other|two|some|many)\s+(?:[\w-]+\s+)?birds?\b|\bbirds\b", govde, re.I)) + ["chick"] * bool(
            re.search(r"\b(?:small|little|young|baby|tiny|fluffy)\b", sahneler[0][0], re.I) and not re.search(r"\b(?:an?|another|two|her|his|its)\s+(?:[\w-]+\s+)?chicks?\b|\bchicks\b", govde, re.I))
        for c in sahneler if sozler else []:
            olay = [k for k, x in enumerate(c) if x != sahneler[0][0] and not _YAN_TARIFI.match(x)]
            if not re.search(rf"\b(?:an?|another|other|two)\s+(?:[\w-]+\s+){{0,2}}?{kendi}s?\b|\b{kendi}s\b", " ".join(c[k] for k in olay), re.I):
                for k in olay:
                    c[k] = re.sub(rf"\b(the)\s+(?:{'|'.join(sozler)})\b(?!['’-]s?\s+(?:nest|house|cage))", rf"\1 {kendi}", c[k], flags=re.I)
    # "The shepherd runs along the edge of the avalanche" (kurtarma köpeği, 1 Ocak): tarifinde çoban köpeği ya da boxer yazan kahraman çoban ya da boksör sanılıp kişi soruları düşüyordu
    if canli_hayvan(sahneler[0][0]) and _ad(sahneler[0][0]) == "dog" and (soyu := re.search(r"\b(?:shepherd|boxer|pointer|setter|retriever)\b(?!\s+(?:boy|girl|man|woman)\b)", sahneler[0][0], re.I)) and not any(
            re.search(rf"\b{soyu[0]}\b", t, re.I) for t in yanlar.values()) and not re.search(rf"\b(?:an?|another|two)\s+(?:[\w-]+\s+)?{soyu[0]}s?\b", metin.replace(sahneler[0][0], " "), re.I):
        for c in sahneler:
            for k, x in enumerate(c):
                c[k] = x if x == sahneler[0][0] or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+{soyu[0]}\b(?!['’]s\s+(?:hut|crook|cloak)\b)", r"\1 dog", x, flags=re.I)
    hayvanlar, ortak, bas = [a for a in yanlar if canli_hayvan(yanlar[a])], yinelenen(sahneler), sahneler[0][0]
    # "His guide lifts its ears" (kör piyanist, 2 Ocak): koşumlu köpeğidir; kareye rehber giriyor, kişi soruları düşüyordu
    if len(hayvanlar) == 1 and _ad(yanlar[hayvanlar[0]]) == "dog" and re.search(r"\b(?:harness|guide)\b", yanlar[hayvanlar[0]], re.I) and re.search(r"\bblind\b|\bdark\s+glasses\b|\bwhite\s+cane\b", metin, re.I) and not any("guide" in a for a in yanlar):
        for c in sahneler:
            for k, x in enumerate(c):
                if x in ortak or _YAN_TARIFI.match(x) or not (m := re.search(r"\b(?:his|her)\s+(?:faithful\s+|furry\s+|four-legged\s+|loyal\s+|old\s+)?guide\b(?!['’-]|\s+(?:dog|book|rope))", x, re.I)):
                    continue
                c[k] = f"{x[:m.start()]}{'The' if x[m.start()].isupper() else 'the'} dog{x[m.end():]}"
                if not any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(hayvanlar[0])}\b", z, re.I) for z in c):
                    c.insert(k, f"{'Third' if any(_YAN_TARIFI.match(z) for z in c) else 'Second'} character: {yanlar[hayvanlar[0]]}")
                    break
    # "The hunter creeps closer, belly in the snow" (aynı film): insanın olmadığı filmde avcı, avlanan hayvan kahramandır
    # "The little thief freezes. So does the hunter" (fenerin kedisi, fare ve bekçi, 2 Ocak): yanında avı olan kedi, bekçi de olsa avcıdır
    avi = bool(hayvanlar) and not any(re.fullmatch(_YIRTICI, _ad(yanlar[a])) for a in hayvanlar)
    if canli_hayvan(bas) and (len(hayvanlar) == len(yanlar) or avi) and re.fullmatch(_YIRTICI, _ad(bas)) and not re.search(r"\b(?:an?|another|two|some)\s+(?:[\w-]+\s+)?(?:hunter|predator)s?\b|\bhunters\b|\b(?:"
                                                            rf"rifle|gun|bow|trap{'' if avi else '|man|woman|boy|girl'})\b", metin, re.I):
        for c in sahneler:
            for k, x in enumerate(c):
                c[k] = x if x in ortak or _YAN_TARIFI.match(x) else re.sub(r"\b(the)\s+(?:(?:old|young|hungry|red|sly|silent|patient|orange|grey|tired|little)\s+)?(?:hunter|predator)\b(?!['’]s\s+(?:hut|cabin|house|"
                                                            r"trap))", rf"\1 {_ad(bas)}", x, flags=re.I)
    ufak = re.compile(r"\b(?:small|little|tiny|baby|miniature|newborn|pup|cub|kitten|puppy|chick|duckling|mouse|lamb)\b", re.I)
    # "The little one sneezes" (çöl korucusu, dede ve "a young aardvark", 1 Ocak): yavru hayvan da küçüktür
    kucukler = [a for a in (*yanlar, "") if ufak.search((yanlar[a] if a else bas).split(" with ")[0])] or [a for a in hayvanlar if re.search(r"\byoung\b", yanlar[a].split(" with ")[0], re.I)]
    for a in hayvanlar:
        ad, oteki = _ad(yanlar[a]), " ".join([bas, *(t for b, t in yanlar.items() if b != a)])
        sozler = [r"(?:little|tiny|small)\s+(?:scout|lookout|guide|helper|hero|passenger|friend|companion|fellow|guy|thief|robber|burglar|rascal|one(?!\s+of))"] if kucukler == [a] and not _COCUK_SOZU.search(oteki) and not bebek(oteki) else []
        # "She rubs the cold little body with a towel", "curled around the runt" (domuz yavrusu, 2 Ocak): yavru o karede hiç yoktu
        sozler += [r"runt", r"youngster|young\s+one", r"(?:(?:cold|wet|limp|lifeless|still|warm|trembling|shivering|soaked|frozen)\s+)+(?:little|tiny|small)\s+(?:body|thing|creature|bundle)", r"(?:little|tiny|small)\s+(?:cold|wet|limp|lifeless|trembling|shivering)\s+(?:body|thing|creature)"] if (
            kucukler == [a] and not _COCUK_SOZU.search(oteki) and not bebek(oteki)) else []
        sozler += [r"(?:(?:big|young|wild|old|hungry|spotted|striped|great|black)\s+)?cat"] if ad in _IRI_KEDI and not re.search(r"\b(?:cats?|kittens?|lion\w*|tiger\w*|leopard|panther|jaguar)\b", oteki, re.I) else []
        # "The great bird dives with open claws", "The white one thumps its hind leg" (tilki, tavşan ve baykuş, 1 Ocak)
        sozler += [r"(?:great|big|huge|giant|large|small|little|old|grey|gray|white|black|"
                   r"brown)\s+bird"] if ad in _KUS_ADI - {"bird"} and not re.search(r"\bbirds?\b", oteki, re.I) and not any(b != a and _ad(yanlar[b]) in _KUS_ADI for b in hayvanlar) else []
        renk = (re.match(rf"[^,]*,\s+(?:an?|the)\s+(?:[\w-]+\s+){{0,2}}?({_RENK_SOZU})\s+(?:[\w-]+\s+){{0,2}}?{re.escape(ad)}\b", yanlar[a], re.I) or ("", ""))[1]
        sozler += [rf"{renk}\s+one(?!\s+of)"] if renk and not any(re.search(rf"\b{renk}\b", x.split(" with ")[0], re.I) for x in (
            bas, *(t for b, t in yanlar.items() if b != a))) and not re.search(rf"\ban?\s+{renk}\s+one\b", metin, re.I) else []
        # "The small bear sniffs at the fish", "the white ball of fur squeezes in after him", "The bear child raises its head" (buzdaki nine ve kutup ayısı yavrusu, 1 Ocak)
        soyu = re.search(r"\b(bear|lion|tiger|wolf|fox|leopard|panther|seal|elephant|deer|sheep|goat)\b", yanlar[a].split(",", 1)[-1].split(" with ")[0], re.I) if ad in _YAVRU_ADI else None
        sozler += [rf"(?:small|little|tiny|young|baby|white|brown|black)\s+{soyu[1]}(?!\s+cub)", rf"{soyu[1]}\s+(?:child|baby|kid)"] if soyu and not re.search(rf"\b{soyu[1]}s?\b", oteki, re.I) else []
        sozler += [r"(?:(?:little|small|tiny|white|grey|brown|black|orange|soft|shivering|trembling|furry|wet)\s+){0,2}(?:(?:ball|bundle)\s+of\s+(?:(?:white|grey|brown|black|wet|orange)\s+)?(?:fur|fluff)|furball)"] \
            if (ad in _YAVRU_ADI or ufak.search(yanlar[a].split(" with ")[0])) and len(hayvanlar) == 1 and not canli_hayvan(bas) else []
        # "the tiny friend climbs onto it" (oyuncak robot ve fare, 1 Ocak): tek yan karakteri hayvan olan filmde dost odur
        sozler += [r"(?:tiny|small|little|new|furry|feathered|four-legged)\s+(?:friend|companion|visitor|guest|helper)"] if len(yanlar) == 1 else []
        # "The macaw screeches and spreads its wings" (prensin papağanı), "The calf staggers to its feet" (telden kurtulan zürafa, 1 Ocak): tarifindeki adıyla ya da yavru sözüyle anılan da odur
        cinsi = re.sub(r"^.*\s", "", re.split(r"\b(?:with|in|on|of|at|that|who|wearing|and|from)\b|[,.]", (yanlar[a].split(",", 1) + [""])[1].strip())[0].strip()).lower()
        sozler += [rf"(?:[a-z]+\s+)?{cinsi}"] if re.fullmatch(r"[a-z]{3,}", cinsi) and cinsi != ad and cinsi not in ("dog", "cat", "bird", "animal", "fur", "eyes") and canli_hayvan(f"the animal, a {cinsi}") and not re.search(
            rf"\b{cinsi}s?\b", oteki, re.I) else []
        yavrusu = [y for x in _HAYVAN_ESI if x[0] == ad for y in x[1:] if y in _YAVRU_ADI]
        sozler += [rf"(?:(?:little|small|young|injured|wounded|frightened)\s+)?(?:{'|'.join(yavrusu)})"] if yavrusu and re.search(r"\b(?:young|baby|small|little|newborn|tiny)\b", yanlar[a], re.I) and not re.search(
            rf"\b(?:{'|'.join(yavrusu)})s?\b", oteki, re.I) else []
        sozler += [r"(?:(?:little|small|old|frightened|wet|furry)\s+)?pet"] if hayvanlar == [a] and ad in ("cat", "dog", "rabbit", "hamster", "parrot", "turtle", "kitten", "puppy") else []
        sozler += [re.escape(m[1])] if (m := re.search(rf"\b([A-Z][a-z]{{3,}})\s+{ad}\b", yanlar[a])) and hayvanlar == [a] else []          # "The Persian hisses at his glove" (itfaiyeci, 1 Ocak)
        # "On the far bank the big one stamps and swings her trunk" (fil yavrusu ve annesi, 2 Ocak): aynı türden ikisi varsa irisi yavru olmayandır
        turdesi = [b for b in hayvanlar if b != a and _ad(yanlar[b]) == ad]
        if len(turdesi) == 1 and ufak.search(yanlar[turdesi[0]].split(" with ")[0]) and not ufak.search(yanlar[a].split(" with ")[0]):
            sozler += [r"(?:big|huge|great|large|old|grown)\s+one(?!\s+of)"]
        if not sozler or any(re.search(rf"\b(?:an?|another|two|some)\s+(?:{y})s?\b", metin.replace(yanlar[a], ""), re.I) for y in sozler):
            continue
        kalip = re.compile(rf"\b(the)\s+(?:{'|'.join(sozler)})\b(?!['’-]|\s+(?:{re.escape(ad)}|shop|food|owner|door|bed)\b)", re.I)
        tam = a.removeprefix("the ") if re.fullmatch(rf"the\s+[a-z]+\s+{re.escape(ad)}", a) and (ad in _YAVRU_ADI or turdesi) else f"baby {ad}" if turdesi and ufak.search(yanlar[a].split(" with ")[0]) else ad          # "the little thief" ayı yavrusudur, "the bear cub" yazılır
        for c in sahneler:
            o = [k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
            orada = [m[1].split(",")[0].lower() for x in c if (m := _YAN_TARIFI.match(x))]
            if not any(kalip.search(c[k]) for k in o) or a not in orada and len(orada) > 1:
                continue
            for k in o:
                c[k] = kalip.sub(lambda m: f"{m[1]} {tam}", c[k])
            if a not in orada:
                c.insert(o[0], f"{'Third' if orada else 'Second'} character: {yanlar[a]}")
    return " ||| ".join(" ".join(c) for c in sahneler)


def turuyle_anilan(metin: str) -> str:
    """"The dog digs its claws into the snow" (husky'li buz kurtarma filmi, 1 Ocak): cinsi yazılan yan hayvan türüyle de, "the animal" diye de anılır; adı yazılmayınca karede yoktu ya da ikinci bir köpek sanılıyordu."""
    from otonom_kareler import _CINSI, _DEV_YAPAR, _HAYVAN_ESI, _KUS_ADI, _ad, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    yanlar = {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    hayvanlar = [a for a in yanlar if canli_hayvan(yanlar[a])]
    if len(hayvanlar) != 1 or canli_hayvan(sahneler[0][0]) or len(sahneler) < 2:
        return metin
    a, ortak = hayvanlar[0], yinelenen(sahneler)
    ad, tarif = _ad(yanlar[a]), yanlar[a]
    # "the horse, a black stallion ... The stallion rears": tarifteki cins de onun adıdır
    cinsi = [y for y in (*_AT_SOYU, *_KEDI_SOYU, *_KOPEK_SOYU.split("|")) if y != ad and re.search(rf"\b{y}\b", tarif, re.I)] if ad in ("horse", "cat", "dog") else []
    # "the dog, a big black Newfoundland dog. The Newfoundland races ahead" (fener bekçisi, 1 Ocak): listede olmayan cins adı
    cinsi += [m[1]] if (m := re.search(rf"\b([A-Z][a-z]{{3,}}) (?:{ad}|dog|hound|cat|horse|pony)\b", tarif)) and m[1].lower() not in (y.lower() for y in cinsi) else []
    turu = "dog" if re.fullmatch(rf"{_CINSI}|{_KOPEK_SOYU}", ad, re.I) else "horse" if ad in _AT_SOYU else "cat" if ad in _KEDI_SOYU else "bird" if ad in _KUS_ADI - {"bird"} else ad if ad in ("dog", "cat", "bird", "horse") else ""
    olaylar = [[k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)] for c in sahneler]
    butun = " ".join([sahneler[0][0], *[t for y, t in yanlar.items() if y != a], *re.findall(r"Key object:[^.|]*", metin), *[sahneler[i][k] for i, o in enumerate(olaylar) for k in o]])
    sozler = [y for y in (turu, *cinsi, *(rf"{y}\s+{ad}" for y in cinsi), "animal", "creature", "beast") if y and not re.search(rf"\b(?:an?|another|two|three|some|many|other|every|no|one|stuffed|toy|wild|his|"
                                                            rf"her)\s+(?:[\w-]+\s+)?{y}s?\b|\b{y}s\b", butun, re.I)
              and not re.search(rf"\b{y}\b", " ".join([sahneler[0][0], *[t for z, t in yanlar.items() if z != a], *re.findall(r"Key object:[^.|]*", metin)]), re.I)]
    # "A mouse jumps out. The collie chases it" (gaydacının çoban köpeği, 1 Ocak): cinsi yazılan köpek filmin tek köpeğidir, yanında başka hayvan anılsa da
    for y in {z.lower() for z in re.findall(rf"\bthe\s+({_CINSI})\b", butun, re.I)} if turu == "dog" else ():
        if not re.search(rf"\b{y}\b", tarif, re.I) and not re.search(rf"\b(?:an?|another|two|three)\s+(?:[\w-]+\s+)?{y}s?\b", butun, re.I):
            for n, (c, o) in enumerate(zip(sahneler, olaylar)):
                if not any(re.search(rf"\bthe\s+{y}\b", c[k], re.I) for k in o):
                    continue
                for k in o:
                    c[k] = re.sub(rf"\b(the)\s+{y}(?:\s+dog)?\b", rf"\1 {ad}", c[k], flags=re.I)
                if not any((m := _YAN_TARIFI.match(x)) and m[1].split(",")[0].lower() == a for x in c):
                    c.insert(o[0], f"{'Third' if any(_YAN_TARIFI.match(x) for x in c) else 'Second'} character: {tarif}")
                    olaylar[n] = [k + 1 for k in o]
            metin = " ||| ".join(" ".join(c) for c in sahneler)
    # "The little thief sits above him and bites into the gold" (muskayı kapan maymun, 1 Ocak): hırsız bir insan sanılıyor, kişi soruları düşüyordu
    sozler += [r"(?<=little\s)(?:thief|rascal|troublemaker|bandit|saboteur|vandal|prankster|burglar|culprit|pirate)", r"(?<=furry\s)(?:thief|rascal|friend|visitor|bandit|guest|companion|fellow|helper)", r"(?<=feathered\s)(?:thief|friend|visitor|guest|companion|fellow)",
               r"(?<=four-legged\s)(?:friend|thief|guest|companion|helper)", *(rf"(?<={y}\s)(?:thief|rascal|bandit|"
                                                            rf"glutton)" for y in ("fat", "greedy", "cheeky", "hungry", "sleepy", "naughty", "clever", "sly", "plump", "chubby", "sneaky", "shameless"))] \
        if not re.search(r"\b(?:thief|thieves|burglar|robber|rascal|bandits?|pickpocket)\b", " ".join([sahneler[0][0], *[t for z, t in yanlar.items() if z != a]]), re.I) else []
    # "Cook and thief look at each other. ... and the thief claps with both flippers" (fok, 2 Ocak): filmde başka insan yoksa hırsız odur
    sozler += [r"(?:thief|culprit)"] if len(yanlar) == 1 and not re.search(r"\b(?:thief|thieves|burglar|robber|an?\s+culprit)\b", f"{sahneler[0][0]} {tarif}", re.I) and not re.search(
        r"\b(?:an?|another|two)\s+(?:[\w-]+\s+)?(?:thief|thieves|burglar|robber)\b", metin, re.I) else []
    # "Seals it with red wax, and sets the culprit on top of it" (haritacının kedisi, 2 Ocak): kaldırılıp konan suçlu, yanındaki çırak değil kedidir
    sozler += [r"(?:culprit|offender)"] if len(yanlar) == 2 and len(hayvanlar) == 1 and re.search(
        r"\b(?:puts|sets|lifts|picks\s+up|scoops\s+up|carries|places|drops|tucks|cradles|strokes|scratches)\s+the\s+(?:[a-z]+\s+)?(?:culprit|offender)\b", metin, re.I) else []
    # "The ring-tailed guest fishes noodles out of the broth" (rakun), "The grey hunter leaps after a moth", "The whiskered artist watches his hand" (manastır kedisi, 1 Ocak)
    renk, kisileri = "|".join(y for y in re.findall(r"[a-z]+", tarif.lower()) if re.fullmatch(_RENK_SOZU, y)), " ".join([sahneler[0][0], *[t for z, t in yanlar.items() if z != a]])
    lakap = [y for y in ("thief", "rascal", "troublemaker", "bandit", "friend", "visitor", "guest", "companion", "fellow", "helper", "hunter", "artist", "intruder", "passenger", "assistant", "hero", "patient", "singer", "beauty",
                         "explorer", "acrobat", "swimmer", "diver", "climber", "prisoner", "survivor", "pilot", "musician",
                         "guide", "rescuer", "traveler", "stranger", "stowaway", "guard", "dancer", "messenger", "songster", "racer", "sprinter", "winner", "champion", "porter") if not re.search(
                             rf"\b{y}s?\b", " ".join([sahneler[0][0], *[t for z, t in yanlar.items() if z != a]]), re.I)]
    # "The green jewel lands on her finger" (sinek kuşu, 1 Ocak): filmde başka bir dev, mücevher ya da kaçak anılıyorsa o değildir
    lakap += [y for y in ("runaway", "burglar", "sleeper", "rebel", "giant", "jewel", "gem", "blur") if re.search(rf"\bthe\s+(?:[\w-]+\s+){{1,2}}{y}\b", metin, re.I) and not re.search(
        rf"\b(?:an?|another|his|her|two|three|some|many)\s+(?:[\w-]+\s+){{0,2}}?{y}s?\b", metin, re.I)]
    sifati = "|".join(["[a-z]+-(?:tailed|beaked|winged|pawed|furred|clawed|necked|horned)|antlered|tusked|humped|maned"] + ["[a-z]+-eared"] * (not re.search(r"\bears?\b", kisileri)) + [
        "(?:red|orange|ginger|copper)-haired"] * bool(re.search(r"\b(?:red|orange|ginger|copper|rust\w*)\b", tarif, re.I) and not re.search(
            r"\b(?:red|orange|ginger|copper|auburn)\b[^,.]*\b(?:hair|curls|braids?|bun|ponytail)", kisileri, re.I)) + ["whiskered|striped|ring-tailed|masked|purring|long-eared|"
                                                            r"long-tailed|bushy-tailed|one-eyed|prickly|spiky|winged|shaggy|woolly|horned|hoofed|sleek|slippery|scaly|four-legged|furry|feathered"] + [renk] * bool(renk))
    # "The fat intruder slides onto the ice" (fok), "The little runaway squeezes under the bench" (fil yavrusu, 1 Ocak): tarifi hayvanınkidir, yerine palyaço ve meslektaşı çiziliyordu
    ozu = re.match(rf"the\s+[^,]*,\s+(?:an?|the)\s+((?:[a-z-]+,?\s+){{1,4}}?){re.escape(ad)}\b", tarif, re.I)
    sifati = "|".join([sifati, *(y for y in re.findall(r"[a-z-]+", ozu[1].lower() if ozu else "") if y not in ("baby", "young", "old", "big", "huge", "large", "small", "little", "tiny") and not re.search(rf"\b{y}\b", kisileri, re.I)), *(
        ["little", "small", "tiny", "young"] * bool(re.search(r"\b(?:baby|newborn|small|tiny|little|calf|cub|pup|puppy|kitten|foal|lamb|kid|chick|duckling|piglet|fawn|joey)\b", tarif, re.I) and not re.search(
            r"\b(?:boy|girl|child|kid|toddler|small|tiny|little|short)\b", re.sub(r"\bwearing\b[^.]*", "", kisileri), re.I)))])
    sozler += [r"(?:sea|marine|ocean)\s+(?:creature|animal|beast)"] * bool(re.fullmatch(r"seal|whale|dolphin|orca|walrus|octopus|squid|shark|turtle|ray|manatee|otter|crab|lobster|narwhal|porpoise|jellyfish|seahorse|fish", ad))
    # "The fluffy ball jumps onto the tablecloth" (emekli itfaiyeci ve yavru kedi, 1 Ocak)
    sozler += [r"(?:fluffy|furry|woolly)\s+ball(?:\s+of\s+(?:fur|wool|fluff))?|ball\s+of\s+(?:fur|fluff)|bundle\s+of\s+(?:fur|fluff)|furball"] * (not re.search(r"\bball\b", " ".join([kisileri, *re.findall(r"Key object:[^.|]*", metin)]), re.I))
    sozler += [rf"(?:{sifati})\s+(?:{'|'.join(lakap)})"] \
        if lakap and not re.search(rf"\b(?:an?|another|two)\s+(?:[\w-]+\s+)?(?:masked|striped|one-eyed{f'|{renk}' if renk else ''})\s+(?:{'|'.join(lakap)})s?\b", butun, re.I) else []
    # "Two eyes, one blue, one yellow, shine beneath the bed. She grabs the white fur" (itfaiyeci ve Ankara kedisi, 1 Ocak): kedi karede yoktu
    sozler += [rf"(?<={y}\s)(?:fur|feathers|plumage)(?=\s*[.,;!]|\s+(?:and|with|in|from|as|while|between|against)\b)" for y in renk.split("|") if y] if not re.search(
        r"\b(?:fur|furs|feathers?|feathered|plume)\b", f"{kisileri} {' '.join(x for x in sahneler[0] if x in ortak)} {' '.join(re.findall(r'Key object:[^.|]*', metin))}", re.I) else []
    sozler += [y for y, z in (("feline", "cat"), ("canine", "dog"), ("colt", "foal"), ("filly", "foal"), ("raptor", "eagle|hawk|falcon|owl|buzzard"),
                               ("tomcat", "cat"), ("kitty", "cat"), ("pachyderm", "elephant|mammoth"), ("seabird", "gull|seagull|albatross|pelican|cormorant|puffin|gannet|tern|frigatebird|petrel|skua|penguin"),
                               ("reptile", "crocodile|lizard|snake|turtle|tortoise|iguana|alligator"),
                               ("primate", "monkey|ape|chimpanzee|gorilla|orangutan|gibbon|bonobo"), ("ape", "chimpanzee|gorilla|orangutan|gibbon|bonobo|siamang"), (r"sled\s+dog", "husky|malamute|samoyed|dog"),
                               (r"wild\s+dog", "coyote|dingo|jackal|dhole|hyena|wolf"), (r"big\s+cat", "lion|lioness|tiger|tigress|leopard|jaguar|panther|cheetah|puma|cougar"),
                               (r"raccoon\s+dog", "tanuki"), ("rodent", "mouse|rat|hamster|squirrel|gerbil|marmot|beaver|chipmunk|capybara|vole|dormouse|chinchilla|gopher|porcupine"), 
                               ("amphibian", "frog|toad|newt|salamander|axolotl"),
                               ("marsupial", "kangaroo|koala|wallaby|wombat|quokka|opossum|possum"), ("crustacean", "crab|lobster|shrimp"),
                               ("predator", "lion|tiger|leopard|wolf|lynx|panther|jaguar|cheetah|cougar|puma|"
                                            "crocodile|shark|eagle|hawk|falcon")) if re.fullmatch(z, ad) and not re.search(rf"\b(?:an?|"
                                                            rf"another|two)\s+(?:[\w-]+\s+)?{y}s?\b", butun, re.I)]
    # "The old grey pulls toward the door" (Pompeii'deki eşek, 1 Ocak)
    sozler += [r"(?<=old\s)(?:gr[ea]y|black|bay|brown|white)(?=\s+(?:\w+ly\s+)?(?:pulls|trots|gallops|kicks|snorts|stops|stands|walks|lowers|lifts|shakes|turns|nods|waits|stumbles|plods)\b)"] * bool(re.fullmatch(r"donkey|horse|mule|mare|stallion|ox|camel", ad))
    # "The torn-eared pig eats from the boy's hand" (yaban domuzu, 1 Ocak)
    sozler += [y for x in _HAYVAN_ESI if x[0] == ad for y in x[1:] if len(hayvanlar) == 1 and not re.search(rf"\b{y}s?\b", kisileri, re.I) and not re.search(rf"\b(?:an?|another|two|three|its|her|his)\s+(?:[\w-]+\s+)?{y}s?\b", butun, re.I)]
    # "The black giant shakes himself" (aynı film): iri hayvan, başka iri kişi yoksa
    sozler += [rf"giant(?={_DEV_YAPAR})"] if re.search(r"\b(?:big|huge|large|giant|massive|enormous|elephant|mammoth|whale|rhino(?:ceros)?|"
                                                       r"hippo(?:potamus)?)\b", tarif, re.I) and not re.search(r"\bgiants?\b", re.sub(r"\bthe\s+(?:[\w-]+\s+)?giant\b", "", butun, flags=re.I), re.I) else []
    if not sozler:
        return metin
    # "The shaggy animal grunts" (kervansaraydaki deve, 1 Ocak): tarifteki her sıfat onundur
    renkleri = {y for y in re.findall(r"[a-z]{3,}(?:-[a-z]+)?", tarif.split(",", 1)[-1].lower())
                if y not in ("the", "and", "with", "wearing", "from", "around", "over", "its", "one", "two", ad)}          # "The green bird preens its wing" (postacının papağanı, 1 Ocak)
    kalip = re.compile(rf"\b(the)\s+(?:(?:poor|little|big|huge|small|wet|old|tired|frightened|scared|trembling|helpless|injured|wounded|giant|massive|enormous|brave|loyal|furry|feathered|four-legged|fat|plump|"
                       rf"herding|hunting|sleepy|lazy|tame|ribboned|bandaged|hissing|growling|purring|squeaking|horned|trapped|captive|sleek|shy|gentle|mighty|three-legged|one-eyed|playful|exhausted|stubborn|bleating|barking|"
                       rf"[a-z]+-(?:eared|beaked|winged|tailed|pawed|furred|horned|feathered)|collared|hooded|spotted|striped|hungry|curious|antlered|tusked|humped|hoofed|maned|"
                       rf"cheeky|greedy|clever|nervous|radiant|beautiful|colou?rful|bright|splendid|magnificent|majestic|noble|graceful|elegant|strange|rare|silent|startled|dripping|naughty|sly"
                       rf"{''.join(f'|{y}' for y in (*cinsi, *renkleri))})\s+)?(?:{'|'.join(sozler)})\b(?!\s+{re.escape(ad)}\b)"
                       r"(?!\s+(?:house|food|collar|sled|tag|bowl|bed|cage|shelter|trainer|tamer|doctor|world|kingdom|skin|hide|tracks?|mask|costume|toy)\b)", re.I)
    baska = re.compile(rf"(?<!\binto )(?<!\blike )\b(?:an?|another|some|two|three)\s+(?:[\w-]+\s+){{0,2}}?{_HAYVANIN_HALI}\b", re.I)
    # "A whiskered head pops out of the hole" (buz deliğindeki fok, 1 Ocak): başı çıkan filmin hayvanıdır
    basi = re.compile(rf"^(?:Suddenly,?\s+)?An?\s+((?:(?:wet|dark|shiny|round|big|small|huge|furry|whiskered|feathered|scaly|horned|long|curious{f'|{renk}' if renk else ''})\s+){{1,2}})(head|nose|snout|muzzle|paw|trunk|beak|fin|tail|flipper)\s+"
                      r"(?=(?:\w+ly\s+)?(?:pops|rises|appears|pokes|breaks|emerges|peeks|slides|comes|reaches|pushes|shoots|bursts|lifts|curls|taps|touches)\b)", re.I)
    for c, o in zip(sahneler, olaylar):
        for k in o if (len(hayvanlar) == 1 and not any(baska.search(c[j]) for j in o)) else ():
            if m := basi.match(c[k]):
                c[k] = f"The {ad}'s {m[1]}{m[2]} {c[k][m.end():]}"
                sozler = sozler or ["animal"]
                if not any((z := _YAN_TARIFI.match(x)) and z[1].split(",")[0].lower() == a for x in c):
                    c.insert(o[0], f"{'Third' if any(_YAN_TARIFI.match(x) for x in c) else 'Second'} character: {tarif}")
                    o[:] = [j + 1 for j in o]
                break
    for c, o in zip(sahneler, olaylar):
        if any(baska.search(c[k]) for k in o) or not any(kalip.search(c[k]) for k in o):          # "A wolf steps out. The animal growls"
            continue
        for k in o:
            c[k] = kalip.sub(lambda m: f"{m[1]} {ad}", c[k])
        if not any((m := _YAN_TARIFI.match(x)) and m[1].split(",")[0].lower() == a for x in c):
            ikisi = [m[1] for x in c if (m := _YAN_TARIFI.match(x))]
            c.insert(o[0], f"{'Third' if ikisi else 'Second'} character: {tarif}")
    return " ||| ".join(" ".join(c) for c in sahneler)


# "All three stand on the far side of the bridge. ... It lowers its head and drinks from the cup" (katır, 1 Ocak): adı o sahnede hiç geçmeyen hayvan ilk anıldığı yerde adıyla yazılır
_O_HAYVAN = re.compile(r"^It(?=\s+(?:\w+ly\s+)?(?:(?:lowers|raises|lifts|tilts|shakes|turns|cocks|bows|stretches|pricks|flicks|wags|swishes|tucks|folds|spreads|ruffles|bares|rests|lays|puts|presses|buries|rubs|arches|licks|nods)"
                       r"\s+its\s+(?:[\w-]+\s+)?(?:head|neck|ears?|tail|nose|snout|muzzle|paws?|wings?|feathers|beak|back|teeth|trunk|eyes|legs?|body|fur|mane|front|hooves|hoof)|(?:opens|snaps|"
                       r"closes)\s+its\s+(?:[\w-]+\s+)?(?:jaws?|mouth|beak|eyes|wings)|(?:sniffs|licks|barks|growls|purrs|howls|neighs|brays|"
                       r"bleats|chirps|gallops|trots|whimpers|whines|pants|snorts|yawns|nuzzles|nudges|pricks|snarls|bites(?=\s*[.,;]|\s+(?:and|into|down|off)\b)|chews|munches|hisses(?!\s+(?:\w+\s+)?(?:and|as|until)\s+(?:\w+\s+)?(?:glows|steams|smokes|sputters|burns|cools|lights|flickers|boils|sinks|goes)\b))\b))")
# Cansızın da yapabildiği iş: yalnız o sahnede ondan önce başka eşya anılmadıysa ("It pulls with a lowered head, the runners scraping over the ice")
_O_HAYVAN_MI = re.compile(r"^It(?=\s+(?:\w+ly\s+)?(?:pulls\s+(?:with|harder|again|back)|leaps|jumps|runs|follows|crawls|climbs|digs\s+its|walks|sits|sleeps|lies\s+down|stands\s+(?:still|up|beside|behind)|looks|"
                          r"watches|(?:takes|grabs|snatches|steals|eats|chews|swallows)\s+(?:the|an?|his|her)\s+(?!(?:whole|entire|rest|full|long|few|little|night|day|hour|moment|minute|second|while|week|month|year|breath|force|strength|shape|form|place|turn|corner|weight)\b)[a-z]+|comes\s+(?:closer|running|back|up\s+to|to\s+(?:him|her|them))|(?:shoots|darts|dashes|races|slips|squeezes|bolts|scurries|sneaks|scampers)\s+(?:between|past|under|through)\s+(?:his|her|the\s+(?:man|woman|boy|girl)['’]s)\s+(?:legs|arms|feet|knees|skirt|coat))\b)")


def adsiz_hayvan(metin: str) -> str:
    from otonom_denetci import _insan
    from otonom_kareler import _ad, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler)
    if _insan(sahneler[0][0]) != 1:          # "It climbs down from its pole" (korkuluk, 1 Ocak): inen karga değil korkuluğun kendisidir
        return metin
    for c in sahneler:
        hayvanlar = [_ad(m[1]) for x in c if (m := _YAN_TARIFI.match(x)) and canli_hayvan(m[1])]
        olay = [k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
        k = next((k for n, k in enumerate(olay) if _O_HAYVAN.match(c[k]) or _O_HAYVAN_MI.match(c[k]) and not any(_adaylar(c[j]) for j in olay[:n])), None)
        if len(hayvanlar) != 1 or k is None or any(re.search(rf"\b(?:{re.escape(hayvanlar[0])}|animal|creature|beast)\b|\b(?:an?|another)\s+(?:[\w-]+\s+){{0,2}}?{_HAYVANIN_HALI}\b", c[j], re.I) for j in olay if j < k):
            continue
        c[k] = f"The {hayvanlar[0]}{c[k][2:]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


# "He kneels in front of him and points at a small cross on the map. The boy nods" (limandaki çocuk ve kaptan, 1 Ocak): ikisi de erkekse diz çöken, arkasından adıyla anılan kahraman değil ötekidir
_YANINA_COKER = re.compile(r"^(He|She)(?=\s+(?:\w+ly\s+)?(?:kneels|crouches|squats|bends|leans|stoops|sits|stands|stops|steps|walks|comes|hurries|runs)\b[^.,;]{0,30}?\b(?:in\s+front\s+of|beside|next\s+to|before|behind|over|"
                           r"(?:up|down|over)?\s*to|toward|towards)\s+(him|her)\b(?!\s+(?:own|hands?|face|eyes|back|shoulders?|head|knees?|chest|[a-z]+)\b(?<!\band)(?<!\bas)(?<!\bwhile)(?<!\bwith)))", re.I)


def yanina_coken(metin: str) -> str:
    from otonom_denetci import _insan, adindan_cinsi
    from otonom_kareler import _ad, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    kim = adindan_cinsi(bas) if _insan(bas) == 1 else ""
    if not kim:
        return metin
    zamir, cocuk = ("she", "her") if kim in ("woman", "girl") else ("he", "him"), kim in ("boy", "girl")
    for c in sahneler:
        yan = [m[1] for x in c if (m := _YAN_TARIFI.match(x)) and not canli_hayvan(m[1])]
        olay = [k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
        ayni = [y for y in yan if _insan(y) == 1 and adindan_cinsi(y) in (("woman", "girl") if zamir[0] == "she" else ("man", "boy"))]
        if len(ayni) != 1 or not olay or not (m := _YANINA_COKER.match(c[olay[0]])) or (m[1].lower(), m[2].lower()) != zamir:
            continue
        buyuk = cocuk and adindan_cinsi(ayni[0]) in ("man", "woman")          # çocuğun önünde çömelen büyüktür
        sonraki = c[olay[1]] if len(olay) > 1 else ""
        if re.match(rf"the\s+(?:[\w-]+\s+)?{kim}\b(?!['’])", sonraki, re.I) or buyuk and re.search(r"\b(?:kneels|crouches|squats|bends|stoops|leans)\b", c[olay[0]], re.I):
            c[olay[0]] = f"The {_ad(ayni[0])}{c[olay[0]][m.end(1):]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


# "His scar twitches as he smiles" (1 Ocak): iki erkekten yalnız birinin tarifinde yazan yara izi, sakal ya da taç onun adıyla yazılır
_BELIRTISI = re.compile(r"^(His|Her)\s+((?:(?:long|thick|grey|gray|white|black|bushy|narrow|thin|golden|heavy|dark|red|short)\s+)?(scar|beard|mustache|moustache|crown|glasses|spectacles|monocle|earrings?|tattoo|"
                        r"braids?|bald\s+head|turban|helmet|"
                        r"headscarf|veil|cape|cloak|eyepatch|wig|freckles|necklace|apron))\b(?=\s+(?:\w+ly\s+)?[a-z]+s?\b)")


def belirtisiyle(metin: str) -> str:
    from otonom_denetci import _insan, adindan_cinsi
    from otonom_kareler import _ad, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    kim = adindan_cinsi(bas) if _insan(bas) == 1 else ""
    kadin = ("woman", "girl")
    for c in sahneler if kim else ():
        yan = [m[1] for x in c if (m := _YAN_TARIFI.match(x)) and not canli_hayvan(m[1]) and _insan(m[1]) == 1 and (adindan_cinsi(m[1]) in kadin) == (kim in kadin)]
        for k, x in enumerate(c):
            if len(yan) == 1 and x not in ortak and (m := _BELIRTISI.match(x)) and (m[1] == "Her") == (kim in kadin) and re.search(rf"\b{m[3]}\b", yan[0], re.I) and not re.search(rf"\b{m[3]}\b", bas, re.I):
                c[k] = f"The {_ad(yan[0])}'s {x[m.start(2):]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def ilk_gorunen(metin: str) -> str:
    """"A man stands in the headlights. ||| The father climbs into the cab" (kar küreyici, 1 Ocak): ilk sahnedeki adsız adam, sonraki sahnede adıyla gelen kişidir; tarifi yazılmayınca başka biri çiziliyordu."""
    from otonom_denetci import _insan, adindan_cinsi
    from otonom_kareler import _YASLI_SOZU, _ad, bebek

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    var = [{m[1].split(",")[0].lower(): m[1] for x in c if (m := _YAN_TARIFI.match(x))} for c in sahneler]
    hepsi, ortak = {a: t for v in var for a, t in v.items()}, yinelenen(sahneler)
    for i, c in enumerate(sahneler):
        for k, x in enumerate(c):
            m = None if x in ortak else re.match(r"A(?:n)?\s+(?:(?:young|old|elderly|little|tall|small|thin|lone|wet|tired)\s+)?(man|woman|boy|girl)(?=\s+(?:\w+ly\s+)?(?:stands|waits|sits|runs|walks|steps|waves|lies|comes|appears|"
                                                 r"knocks|leans|kneels|enters)\b)", x)
            # "A stranger in a long coat leans against the hut. ||| The traveler opens the door" (dağ kulübesi, 1 Ocak)
            if not m and x not in ortak and i + 1 < len(sahneler) and len(var[i]) < 2 and (y := _YABANCI.match(x)):
                yeni = [a for a in var[i + 1] if not any(a in v for v in var[:i + 1]) and _insan(hepsi[a]) == 1 and adindan_cinsi(hepsi[a]) in ("man", "woman") and (not y[1] or re.search(rf"\b{y[1].split()[-1]}\b", hepsi[a], re.I))]
                if len(yeni) == 1 and sum(_insan(t) == 1 and adindan_cinsi(t) in ("man", "woman") for t in hepsi.values()) == 1 and len(re.findall(r"\b(?:stranger|visitor|newcomer)s?\b", metin, re.I)) == 1:
                    c[k] = f"The {_ad(hepsi[yeni[0]])}{x[y.end():]}"
                    ilk = next(j for j, z in enumerate(c) if z not in ortak and not re.match(r"(?:Second|Third)\s+character:", z))
                    c.insert(ilk, f"{'Third' if var[i] else 'Second'} character: {hepsi[yeni[0]]}")
                    var[i][yeni[0]] = hepsi[yeni[0]]
                    break
            # "A man in a yellow coat stands at the oars. ||| The fisherman climbs up the ladder" (iskelede bekleyen kadın, 1 Ocak)
            if not m and x not in ortak and (y := _GIYSIYLE_GELEN.match(x)) and len(re.findall(rf"\b{y[1]}\s+in\s+an?\b", metin)) == 1:
                renk, giysi = y[2].split()[0], y[2].split()[-1]
                uyan = [a for a in hepsi if _insan(hepsi[a]) == 1 and (y[1] == "figure" or adindan_cinsi(hepsi[a]) == y[1]) and re.search(rf"\b{renk}\s+(?:[\w-]+\s+){{0,2}}?{giysi}\b" if renk != giysi else rf"\b{giysi}\b", hepsi[a], re.I)]
                if len(uyan) == 1 and not any(uyan[0] in v for v in var[:i]) and (uyan[0] in var[i] or len(var[i]) < 2 and i + 1 < len(sahneler) and uyan[0] in var[i + 1]):
                    c[k] = f"The {_ad(hepsi[uyan[0]])}{x[y.end():]}"
                    if uyan[0] not in var[i]:
                        ilk = next(j for j, z in enumerate(c) if z not in ortak and not re.match(r"(?:Second|Third)\s+character:", z))
                        c.insert(ilk, f"{'Third' if var[i] else 'Second'} character: {hepsi[uyan[0]]}")
                        var[i][uyan[0]] = hepsi[uyan[0]]
                    break
            # "An elderly woman stands in the light" (tramvaya dönen dul, 1 Ocak): tarifi o sahnede yazan kişi adsız anılınca yabancı sanılıyor, kişi sorusu düşüyordu
            orada = [a for a in var[i] if not any(a in v for v in var[:i]) and _insan(hepsi[a]) == 1 and adindan_cinsi(hepsi[a]) == m[1].lower() and not re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(_ad(hepsi[a]))}\b", " ".join(
                y for y in c if not _YAN_TARIFI.match(y)), re.I)] if m else []
            if len(orada) == 1 and adindan_cinsi(sahneler[0][0]) != m[1].lower() and sum(_insan(t) == 1 and adindan_cinsi(t) == m[1].lower() for t in hepsi.values()) == 1 and not re.search(rf"\b(?:another|second|"
                                                            rf"other)\s+{m[1]}\b", metin, re.I):
                c[k] = f"The {_ad(hepsi[orada[0]])}{x[m.end():]}"
                break
            # "The groom carries an old man on his back" (yağmurdaki düğün), "A carriage stops, and an old woman in black gets out" (oyuncakçı, 1 Ocak)
            o = None if m or x in ortak or _YAN_TARIFI.match(x) or re.search(r"\b(?:another|draws?|paints?|photographs?|pictures?|portraits?|statues?|like|as)\b", x, re.I) else re.search(
                r"\ban?\s+(?:(young|old|elderly)\s+|(?:tall|small|thin|lone|wet|tired)\s+)?(man|woman)\b(?:\s+in\s+(?:black|white|red|blue|grey|green|rags))?(?!['’]|\s+(?:with|in|from|who)\b)", x)
            orada = [a for a in var[i] if not any(a in v for v in var[:i]) and _insan(hepsi[a]) == 1 and adindan_cinsi(hepsi[a]) == o[2].lower() and (not o[1] or bool(_YASLI_SOZU.search(hepsi[a])) == (o[1] != "young")) and not re.search(
                rf"\b(?:the|his|her)\s+(?:[\w-]+\s+)?{re.escape(_ad(hepsi[a]))}\b", " ".join(y for y in c if not _YAN_TARIFI.match(y) and y not in ortak), re.I)] if o else []
            if len(orada) == 1 and not re.search(rf"\b(?:another|second|other|two)\s+(?:[\w-]+\s+)?{o[2]}\b", metin, re.I) and (
                    o[1] or adindan_cinsi(sahneler[0][0]) != o[2].lower() and sum(_insan(t) == 1 and adindan_cinsi(t) == o[2].lower() for t in hepsi.values()) == 1):
                c[k] = f"{x[:o.start()]}{'The' if not o.start() else 'the'} {_ad(hepsi[orada[0]])}{x[o.end():]}"
                break
            # "Between two bins a kid sits with his knees pulled up ... both of them in the frame" (polis atı ve kaçan çocuk, 2 Ocak): filmin tek çocuğudur, tarifi o sahnede yazıyor
            o = None if m or x in ortak or _YAN_TARIFI.match(x) or re.search(r"\b(?:another|draws?|drawings?|paints?|photographs?|pictures?|portraits?|statues?|like|as)\b", x, re.I) else re.search(
                r"\ban?\s+(?:(?:small|little|tiny|young|thin|skinny|lone|wet|dirty|frightened|scared)\s+)?(kid|child|boy|girl|lad)\b(?!['’]|\s+(?:with|in|from|who|on|carr\w+|rid\w+)\b)", x)
            cocuk = [a for a in hepsi if _insan(hepsi[a]) == 1 and adindan_cinsi(hepsi[a]) in ("boy", "girl") and not bebek(hepsi[a])] if o else []
            if len(cocuk) == 1 and cocuk[0] in var[i] and not any(cocuk[0] in v for v in var[:i]) and adindan_cinsi(sahneler[0][0]) not in ("boy", "girl") and adindan_cinsi(hepsi[cocuk[0]]) in {
                    "kid": ("boy", "girl"), "child": ("boy", "girl"), "lad": ("boy",)}.get(o[1].lower(), (o[1].lower(),)) and not re.search(rf"\b(?:another|second|other|two)\s+(?:[\w-]+\s+)?(?:{o[1]}|child|children|kids)\b", metin, re.I) and not re.search(
                    rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(_ad(hepsi[cocuk[0]]))}\b", " ".join(y for y in c if not _YAN_TARIFI.match(y) and y not in ortak), re.I):
                c[k] = f"{x[:o.start()]}{'The' if not o.start() else 'the'} {_ad(hepsi[cocuk[0]])}{x[o.end():]}"
                break
            if i + 1 == len(sahneler):
                continue
            yeni = [a for a in var[i + 1] if not any(a in v for v in var[:i + 1]) and _insan(hepsi[a]) == 1 and not bebek(hepsi[a]) and adindan_cinsi(hepsi[a]) == m[1].lower()] if m and len(var[i]) < 2 else []
            if len(yeni) == 1 and sum(_insan(t) == 1 and adindan_cinsi(t) == m[1].lower() for t in hepsi.values()) == 1 and not re.search(rf"\b(?:another|second|other)\s+{m[1]}\b", metin, re.I):
                c[k] = f"The {_ad(hepsi[yeni[0]])}{x[m.end():]}"
                ilk = next(j for j, y in enumerate(c) if y not in ortak and not re.match(r"(?:Second|Third)\s+character:", y))
                c.insert(ilk, f"{'Third' if var[i] else 'Second'} character: {hepsi[yeni[0]]}")
                var[i][yeni[0]] = hepsi[yeni[0]]
                break
            # "The last carriage door opens and a pair of dusty boots steps onto the platform. He puts down his bag. ||| The soldier falls to his knees" (istasyondaki kız, 1 Ocak): inen asker karede yoktu
            m = None if x in ortak or k + 1 >= len(c) or len(var[i]) > 1 else _SILUET.search(x)
            o = re.match(r"(He|She)\b", c[k + 1]) if m else None
            yeni = [a for a in var[i + 1] if not any(a in v for v in var[:i + 1]) and _insan(hepsi[a]) == 1 and (adindan_cinsi(hepsi[a]) in ("woman", "girl")) == (o[1] == "She") and adindan_cinsi(hepsi[a])] if o else []
            if len(yeni) == 1 and (adindan_cinsi(sahneler[0][0]) in ("woman", "girl")) != (o[1] == "She"):
                ad = _ad(hepsi[yeni[0]])
                c[k], c[k + 1] = f"{x[:m.start()]}{'The' if not m.start() else 'the'} {ad}{x[m.end():]}", f"The {ad}{c[k + 1][o.end():]}"
                ilk = next(j for j, y in enumerate(c) if y not in ortak and not re.match(r"(?:Second|Third)\s+character:", y))
                c.insert(ilk, f"{'Third' if var[i] else 'Second'} character: {hepsi[yeni[0]]}")
                var[i][yeni[0]] = hepsi[yeni[0]]
                break
    return " ||| ".join(" ".join(c) for c in sahneler)


_YABANCI = re.compile(r"A\s+(?:(?:tall|lone|mysterious|thin|dark|wet|tired|silent)\s+)?(?:stranger|visitor|newcomer)(?:\s+in\s+an?\s+((?:[\w-]+\s+){0,2}[\w-]+?))?(?=\s+(?:\w+ly\s+)?(?:stands|waits|sits|runs|walks|"
                      r"steps|waves|comes|appears|knocks|leans|kneels|enters|watches)\b)")
_GIYSIYLE_GELEN = re.compile(r"A\s+(?:(?:tall|lone|old|young|thin|bearded|wet|tired|broad|little|small)\s+)?(man|woman|figure|girl|boy)\s+in\s+an?\s+((?:[a-z-]+\s+)?[a-z-]+)(?=\s+(?:\w+ly\s+)?[a-z]+s\b)")
_SILUET = re.compile(r"\ban?\s+(?:(?:(?:dark|tall|small|lone|thin|shadowy|familiar)\s+)?(?:figure|silhouette)|pair\s+of\s+(?:[\w-]+\s+)?(?:boots|shoes|legs))(?=\s+(?:\w+ly\s+)?(?:steps|appears|comes|climbs|emerges|stands|walks)\b)", re.I)


def insansizin_yani(metin: str) -> str:
    """Kahramanı robot, oyuncak ya da hayvan olan filmde yalnız "she" ya da "he" diye anılan kişi de sahneye yazılır."""
    from otonom_denetci import _insan
    from otonom_kareler import _DISIL, _ERIL, INSANLAR, _ad, bebek, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    bas = sahneler[0][0]
    yanlar = {}
    for c in sorted(sahneler, key=lambda c: -sum(bool(_YAN_TARIFI.match(x)) for x in c)):
        for x in c:
            if m := _YAN_TARIFI.match(x):
                yanlar.setdefault(m[1].split(",")[0].lower(), m[1])
    if len(sahneler) < 2 or not yanlar or _insan(bas):
        return metin
    ortak, sonuncu, n, once, o_diye = yinelenen(sahneler), {}, 0, [], any(re.match(r"its?\b", x, re.I) for c in sahneler for x in c)
    for c in sahneler:          # "She wipes the glass until the sun comes in. It copies her with its thin arm" (serada robot ve kız, 1 Ocak): kız karede yoktu
        ilk = next((i for i, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)), None)
        var = [a for a in yanlar if any((m := _YAN_TARIFI.match(x)) and m[1].split(",")[0].lower() == a for x in c)]
        if ilk is None or re.search(r"\b(?:crowd|audience|family|people|children|men|women)\b", " ".join(c[ilk:]), re.I):
            once = var or once
            continue
        gelen = []
        # "They mop the floor together until midnight. It sits on the windowsill" (büyücünün kedisi), "They sit on the dam side by side" (kunduz ve su samuru, 1 Ocak): "they" önceki sahnede yanında olanlardır
        onlar = next((k for k in range(ilk, len(c)) if c[k] not in ortak and re.search(r"(?:^|[,;]\s+|\b(?:and|as|while|until|then)\s+)they\s+\w", c[k], re.I)), None)
        if onlar is not None and not var and not INSANLAR.search(soz := " ".join(c[ilk:onlar + 1])) and not canli_hayvan(re.sub(r"\bits\b", "the", soz)) and not _COGUL_ESYA.search(
                _TEK_OZNE.sub("It", _CANSIZ_COGUL.sub("it", re.split(r"\bthey\b", soz, flags=re.I)[0]))):
            gelen = [*once]
        # "The father opens the door with a bottle. They both lie on the carpet" (dadı robot ve bebek, 1 Ocak): yatanlar kapıdaki baba değil, önceki sahnedekilerdir
        elif onlar is not None and onlar > ilk and len(var) == 1 and once and var[0] not in once and re.match(rf"the\s+(?:[\w-]+\s+)?{re.escape(var[0].split()[-1])}\b", c[onlar - 1], re.I):
            gelen = [*once]
        for zamir, kalip in _ZAMIRLE_ANAR.items() if (o_diye or bool(_DISIL.search(bas)) != bool(_ERIL.search(bas))) and not gelen else ():          # "He cuts one cord after the other" (deniz kızı ve balıkçı, 1 Ocak)
            kiz = zamir == "she"
            uyan = [a for a in yanlar if _insan(yanlar[a]) == 1 and not canli_hayvan(yanlar[a]) and ((_DISIL if kiz else _ERIL).search(
                yanlar[a]) or bebek(yanlar[a])) and not (_ERIL if kiz else _DISIL).search(yanlar[a].split(",")[0])]          # "The baby cries in the crib. He cries even louder" (dadı robot, 1 Ocak): "he" sonra gelen baba değil bebektir
            k = next((k for k in range(ilk, len(c)) if c[k] not in ortak and kalip.search(c[k])), None)
            # "He grabs him by the ear" (maymun, tüccar ve hırsız, 1 Ocak): tutan da tutulan da karededir; tek kişiyse en son adı geçendir
            ikisi = k is not None and len(uyan) == 2 and re.match(rf"{zamir}\b[^.;]*?\b{'her' if kiz else 'him'}\b(?!self)", c[k], re.I) and not all(a in var for a in uyan)
            if not ikisi and len(uyan) == 2 and not any(a in var for a in uyan):
                uyan = [max(uyan, key=lambda a: sonuncu.get(a, -1))]
            if k is None or not uyan or not ikisi and (len(uyan) != 1 or uyan[0] in var):
                continue
            if (_DISIL if kiz else _ERIL).search(bas) or INSANLAR.search(" ".join(c[ilk:k])) or INSANLAR.search(re.split(rf"\b{zamir}\b", c[k], maxsplit=1, flags=re.I)[0]):
                continue
            gelen += [a for a in uyan if a not in var]
        # "She limps away between the trees. It runs back, sniffs at his boot and runs after her" (kurt ve yavrusu, 1 Ocak): kahraman "she" ise "it" yavrudur
        yavru = [a for a in yanlar if canli_hayvan(yanlar[a])]
        zamirleri = {m[0].lower() for x in (y for s in sahneler for y in s) if x not in ortak and (m := re.match(r"(?:he|she)\b", x, re.I))} if all(canli_hayvan(y) for y in yanlar.values()) else set()
        # "He bends down and lets it eat. It sleeps at his feet" (kardan adam, kız ve tavşan, 1 Ocak): yanındaki tek insan kızsa "he" kardan adamdır, "it" tavşan
        if not zamirleri and not _DISIL.search(bas) and not _ERIL.search(bas) and (insanlar := [y for y in yanlar.values() if _insan(y) == 1 and not canli_hayvan(y)]):
            zamirleri = {z for z, k in (("he", _ERIL), ("she", _DISIL)) if not any(k.search(y) or bebek(y) or not _DISIL.search(y) and not _ERIL.search(y) for y in insanlar) and any(
                x not in ortak and re.match(rf"{z}\b", x, re.I) for s in sahneler for x in s)}
        # "It puts a paw on it. He pulls from the other side" (terzi fare ve kedi, 1 Ocak): yanında insan yokken "he" faredir, "it" kedi
        if len(yavru) == 1 and yavru[0] in sonuncu and yavru[0] not in (*var, *gelen) and (bool(_DISIL.search(bas)) != bool(_ERIL.search(bas)) or len(zamirleri) == 1) and (k := next((k for k in range(ilk, len(c)) if c[k] not in ortak and (
                _CANLI_YAPAR.match(c[k]) or _ONA_YEDIRIR.match(c[k]) or re.match(r"It\s+(?:\w+ly\s+)?(?:watches|walks|puts\s+a\s+paw)\b", c[k]) or re.match(r"It\s+(?:\w+ly\s+)?(?:runs|jumps|walks|crawls|hops|comes|"
                                                            r"creeps|trots|follows|climbs|"
                                                            r"hides|looks|lies|sits|curls)\b[^.]*\b(?:her|him|sniffs|licks|back|paws?|"
                                                     r"tail|up)\b", c[k]))), None)) is not None \
                and (_CANLI_YAPAR.match(c[k]) or _ONA_YEDIRIR.match(c[k]) or re.match(r"It\s+(?:\w+ly\s+)?watches\b", c[k]) or not any(
                    y for x in c[ilk:k] if x not in ortak for y in _adaylar(x) if not re.search(r"[^su]s$", y))) and not canli_hayvan(" ".join(c[ilk:k]) or "x"):
            gelen += yavru
            c[k] = re.sub(r"\b(?:lets|makes)\s+it\b" if _ONA_YEDIRIR.match(c[k]) else r"^It\b", lambda m: f"{m[0][:-2] or ''}{'the' if m[0][:-2] else 'The'} {yavru[0].split()[-1]}", c[k], count=1)
        # "The spider lowers itself on a thread. ||| It wraps her foot in silk" (kurşun asker ve balerin, 1 Ocak): ipek saran örümcektir
        orumcek = [a for a in yanlar if re.search(r"\bspider\b", yanlar[a].split(",")[0], re.I) and a in sonuncu and a not in (*var, *gelen)]
        if len(orumcek) == 1 and (k := next((k for k in range(ilk, len(c)) if c[k] not in ortak and _IPEK_ORER.match(c[k])), None)) is not None:
            gelen += orumcek
            c[k] = re.sub(r"^It\b", f"The {orumcek[0].split()[-1]}", c[k])
        # "The bear looks at her for a long time" (ayı, yavrusu ve orman bekçisi, 1 Ocak): bakılan, kahramanın kendisi değildir
        for zamir, kalip in (("her", _DISIL), ("him", _ERIL)):
            uyan = [a for a in yanlar if _insan(yanlar[a]) == 1 and not canli_hayvan(yanlar[a]) and kalip.search(yanlar[a])]
            if len(uyan) == 1 and uyan[0] in sonuncu and uyan[0] not in (*var, *gelen) and not INSANLAR.search(re.sub(r"\bits\s+(?:mother|father)\b", "it", " ".join(c[ilk:]), flags=re.I)) and any(
                    x not in ortak and re.match(rf"the\s+(?:[\w-]+\s+)?{re.escape(_ad(bas))}\s+(?:\w+ly\s+)?[a-z]+s\s+(?:[^.,;]*?\s)?(?:at|to|toward|towards|past|around|from|after)\s+{zamir}(?=\s*(?:[.,;!]|$)|"
                                                rf"\s+(?:for|and|as|while|with|in|on|until|through|from)\b)", x, re.I) for x in c[ilk:]):
                gelen += uyan
        # "He sits down on the floor and leans against it. It covers them with a blanket" (1 Ocak): örtülen baba ile bebektir
        if len(yanlar) == 2 and len({*var, *gelen}) == 1 and any(c[j] not in ortak and re.match(r"it\b[^.;]*\bthem\b", c[j], re.I) and not _COGUL_ESYA.search(" ".join(c[ilk:j])) for j in range(ilk, len(c))):
            gelen = [a for a in yanlar if a not in var]
        for a in yanlar:
            sonuncu |= {a: n * 100 + j for j, x in enumerate(c[ilk:]) if x not in ortak and re.search(rf"\b{re.escape(a.split()[-1])}\b", x, re.I)}
        n, once = n + 1, [a for a in yanlar if a in var or a in gelen] or once
        if gelen:
            kalan = [x for x in c[:ilk] if not _YAN_TARIFI.match(x)]
            k = next((j for j, x in enumerate(kalan) if x.startswith("Key object:")), len(kalan))
            c[:ilk] = kalan[:k] + [f"{sira} character: {yanlar[a]}" for sira, a in zip(("Second", "Third"), [a for a in yanlar if a in var or a in gelen])] + kalan[k:]
    return " ||| ".join(" ".join(c) for c in sahneler)


_BIRINI = re.compile(r"\b((?:catches|takes|grabs|picks|picks\s+up|holds|holds\s+out|throws|tosses|eats|drops|steals|balances|lifts|chooses|hands|gives|offers|brings|lights|peels|reaches\s+for|pulls\s+out|swallows|"
                     r"cracks|pushes|kicks|hits|touches|beside|near|on|under|over|at)\s+"
                     r"(?:(?:him|her|it|them)\s+)?(?:up\s+)?)(another\s+one|that\s+one|another|one|an?\s+(?:red|green|blue|brown|black|white|yellow|grey|gray|golden|darker|lighter|bigger|larger|smaller|better|new|"
                     r"fresh|longer|shorter)\s+one)"
                     r"(?=\s*(?:[.,;!]|$)|\s+(?:on|in|to|at|from|into|with|and|between|under|against|over|up|away|next|by\s+(?:the|its|his|"
                     r"her))\b)(?!\s+(?:by|after|at\s+a)\s+(?:one|another|time)\b)", re.I)
_COKTAN = re.compile(r"^(?:[A-Z][\w-]*\s+)?(?:[\w-]+\s+){0,2}?([A-Za-z]+s)\s+(?:lie|hang|float|fall|roll|stand|end|lead|glitter|shine|wait|sit|cover|drift|spin|dance|grow|burn|swim|fly|circle|glow|bob|open|stare|snap)\b")
_NEYI = re.compile(r"(?:\b[a-z]+s\s+(?:up\s+|down\s+|out\s+)?(?:all\s+)?(?:(?:the|an?|his|her|another|one|that|some|many|two|three|four|five|six|seven|eight|nine|ten|twelve|several|a\s+hundred|a\s+dozen|"
                   r"hundreds\s+of|dozens\s+of)\s+)(?:(?:handful|pile|basket|"
                   r"bunch|row|box|stack)\s+of\s+)?"
                   r"(?:(?:small|little|big|red|blue|green|yellow|white|black|golden|gold|silver|shiny|old|new|ripe|paper|wooden|glass|last|first|hot|fresh)\s+)*)([A-Za-z]+)\b(?=\s*(?:[.,;!]|$)|\s+(?:and|as|while|"
                   r"at|on|in|under|from|with|to|into|"
                   r"over|across|off|down|up|out|end|ends|lead|leads|lie|fall|float|hang|stand)\b)")
_TEKILI = {"loaves": "loaf", "leaves": "leaf", "knives": "knife", "halves": "half", "scarves": "scarf", "shelves": "shelf", "matches": "match", "peaches": "peach", "boxes": "box", "glasses": "glass",
           "torches": "torch", "brushes": "brush", "fish": "fish", "tomatoes": "tomato", "potatoes": "potato"}


_KALDIRDIGI = re.compile(r"\b(?:raises|lifts|aims|points|draws|cocks|swings|grips)\s+(?:his|her|the|an?)\s+(?:[\w-]+\s+)?(rifle|gun|shotgun|pistol|revolver|sword|spear|bow|crossbow|axe|hammer|knife|dagger|torch|"
                         r"stick|club|whip|harpoon|lance)\b", re.I)


_ONU_KESER = re.compile(r"(?:he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:(?:kneels|bends|crouches|runs|swims|wades|climbs|dives|hurries|leans|jumps)\b[^.,;]{0,40}?\s+and\s+)?(?:\w+ly\s+)?(?:cuts|unties|loosens|slices|saws|unhooks|snips)\s+"
                        r"(it)\b(?=\s*(?:[.,;!]|$)|\s+(?:with|off|away|open|loose|through|and|using|as|while)\b)", re.I)
_BAGLAYAN = re.compile(r"\b(?:with\s+)?(?:an?|the|some)\s+(?:[\w-]+\s+){0,2}?(rope|net|wire|string|line|snare|chain|cord|fishing\s+line|strap)\s+(?:is\s+)?(?:wrapped\s+|tied\s+|tight\s+|tangled\s+)?around\s+(?:its|"
                       r"his|her|one\s+of\s+its)\s+"
                       r"(?:[\w-]+\s+)?(?:neck|legs?|wings?|paws?|foot|feet|tail|body|hooves|hoof|fins?|flippers?|beak|ankles?|wrists?|horns?|antlers|belly)\b|"
                       r"\b(?:caught|tangled|trapped|stuck|hangs)\s+in\s+(?:an?|the)\s+(?:[\w-]+\s+){0,2}?(net|snare|wire|rope)\b", re.I)


def indirir(metin: str) -> str:
    """"The ranger raises his rifle. ||| He lowers it" (ayı ve kız, 1 Ocak): indirilen tüfek, yanındaki hayvan değildir. Dövmecinin sildiği ten de yatan kişinindir."""
    from otonom_denetci import _insan
    from otonom_kareler import _ad, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, onceki = yinelenen(sahneler), []
    yanlar = {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    hayvanlar = [_ad(y) for y in yanlar.values() if canli_hayvan(y)]
    dovmeci = len(yanlar) == 1 and re.search(r"\btattoo(?:ist|er|\s+(?:artist|master))\b", sahneler[0][0].split(",")[0], re.I) and _insan(next(iter(yanlar.values()))) == 1
    for c in sahneler:
        olaylar = [k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
        if olaylar and onceki and (m := re.match(r"(?:he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:lowers|drops|throws\s+down|throws\s+away|puts\s+down|puts\s+away)\s+(it)\b(?!\s+(?:into|onto|in|on|to|from|over)\b)",
                                                 c[olaylar[0]], re.I)) and (ne := _KALDIRDIGI.findall(onceki[-1]) or len(onceki) > 1 and _KALDIRDIGI.findall(onceki[-2])):
            c[olaylar[0]] = f"{c[olaylar[0]][:m.start(1)]}the {ne[-1].lower()}{c[olaylar[0]][m.end(1):]}"
        # "A seal pup lies between the stones with a rope around its neck. ||| He kneels and cuts it with his knife" (fenercinin kızı, 1 Ocak): kesilen ip, yavru değildir
        if olaylar and onceki and (m := _ONU_KESER.match(c[olaylar[0]])) and (ne := _BAGLAYAN.findall(" ".join(onceki))):
            c[olaylar[0]] = f"{c[olaylar[0]][:m.start(1)]}the {next(x for x in ne[-1] if x).lower()}{c[olaylar[0]][m.end(1):]}"
            if len(hayvanlar) == 1 and len(olaylar) > 1 and re.match(r"It\s+(?:does\s+not|doesn['’]t|lies|opens|lifts|raises|looks|blinks|breathes|trembles|shakes|jumps|runs|swims|flies|stands|sneezes)\b", c[olaylar[1]]):
                c[olaylar[1]] = f"The {hayvanlar[0]}{c[olaylar[1]][2:]}"          # "It does not move": kıpırdamayan ip değildir
        onceki = [c[k] for k in olaylar if not re.match(r"(?:Extreme\s+)?(?:Close-up|Medium|Wide|Full)\b", c[k], re.I)] or onceki
        if dovmeci and olaylar and (k := next((k for k in olaylar if re.search(r"\bthe\s+skin\b(?!\s+of\b)", c[k], re.I)), None)) is not None:
            tarif = next(iter(yanlar.values()))
            c[k] = re.sub(r"\b(t)he\s+skin\b", lambda m: f"{m[1]}he {_ad(tarif)}'s skin", c[k], count=1, flags=re.I)
            if not any(_YAN_TARIFI.match(x) for x in c):
                c.insert(olaylar[0], f"Second character: {tarif}")
    return " ||| ".join(" ".join(c) for c in sahneler)


def birini_adlandir(metin: str) -> str:
    """"She throws it another. It catches that one too": adı önceki cümlede ya da sahnede kalan eşya adıyla yazılır."""
    from otonom_denetci import _insan
    from otonom_kareler import INSANLAR

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, onceki = yinelenen(sahneler), []
    esya = m[1].split()[-1].lower() if (m := re.search(r"Key object:\s+(?:the|an?|his|her)\s+([^,.!?|]+)", metin, re.I)) else ""
    for c in sahneler:
        olaylar = [k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b|(?:Extreme\s+)?(?:Close-up|Medium|Wide|Full)\b", x, re.I)]
        for n, k in enumerate(olaylar):
            m = _BIRINI.search(c[k])
            if not m:
                continue
            # "She opens a drawer and a hundred eyes look at her. ||| She holds a green one next to his face" (cam göz ustası, 1 Ocak): "another drawer" yazılıyordu
            kume = esya and next((True for x in [*[c[j] for j in olaylar[:n][::-1]], *onceki[::-1]] if re.search(rf"\b{re.escape(esya)}s\b", x, re.I)), False)
            ad = esya if kume else ""          # en yakın nesne: "The pelican steals a fish from his basket. ||| The granddaughter holds out another one by the tail" (1 Ocak)
            # "He stretches the first string over the bridge and turns the peg. It snaps. He takes a new one from the drawer" (keman çırağı, 1 Ocak): yenisi alınan kopan teldir, burgu değil
            if not ad and re.search(r"\b(?:new|fresh|another)\b", m[2], re.I) and (kopan := next((j for j in range(n - 1, 0, -1) if re.match(r"It\s+(?:\w+ly\s+)?(?:snaps|breaks|tears|cracks|shatters|bursts|splits|"
                                                            r"rips)\b", c[olaylar[j]])), 0)):
                ad = next(iter(re.findall(r"\b(string|rope|thread|needle|blade|pencil|cord|wire|branch|match|lace|stick|egg|bulb|nail|board|plank|reed|yarn|chain|hook|cup|glass|arrow|twig|stem|"
                                          r"wick)\b", c[olaylar[kopan - 1]], re.I)), "").lower()
            edatli = re.match(r"(?:beside|near|on|under|over|at)\b", m[1], re.I)          # "Footprints end in the middle of the bridge. She puts her glove beside one"
            # "The drops do not fall. They hang around his head, and he catches one on his tongue" (uzay istasyonu, 220. tur): "they" bir önceki cümlenin öznesidir; yakalanan yaprak yazılıyordu
            if not ad and n and re.match(r"They\b", c[k]) and (oz := re.match(r"(?:The|Two|Three|Four|Some|Many|A\s+few)\s+(?:[a-z-]+\s+){0,2}?([a-z]+[^su\W]s)\s+(?!of\b|and\b)", c[olaylar[n - 1]])) and not INSANLAR.search(f"the {oz[1]}"):
                ad = _TEKILI.get(oz[1]) or re.sub(r"(?<=ch|sh)es$|(?<=x)es$|s$", "", re.sub(r"ies$", "ys", oz[1]))
            for x in [] if ad else ["" if edatli else c[k][:m.start()], *[c[j] for j in olaylar[:n][::-1]], *onceki[::-1]]:
                for o in [*filter(None, [_COKTAN.match(x)]), *_NEYI.finditer(x)]:
                    y = o[1].lower()          # "one" bir kümeden seçilendir: "Gold buttons lie in a row on the table. She picks one"
                    if m[2].lower() == "one" and not re.search(r"[^su]s$", y) and y not in ("fish", "fruit", "bread"):
                        continue
                    if not (_KONU_OLMAZ.fullmatch(y) or INSANLAR.search(f"the {y}") or _insan(f"The {y}.") or re.fullmatch(r"nothing|nobody|one|another|other|others|times?|steps?|days?|he|she|it|they|fists?|beard|"
                                                            r"mustache|chest|back|knees?|paws?|tail|wings?|nose|mouth|ears?|breath|fingertips?|palms?|legs?|"
                                                                                                                                   r"trunk|beak|eyebrows?|sleeves?|collar|curls|braids?", y)):
                        ad = _TEKILI.get(y) or (re.sub(r"ies$", "y", y) if y.endswith("ies") else y[:-2] if re.search(r"(?:ch|sh|x|ss)es$", y) else y[:-1] if re.search(r"[^su]s$", y) else y)
                if ad:
                    break
            if ad and not re.search(rf"\b{re.escape(ad)}s?\b", c[k], re.I):
                soz = re.sub(r"\s+one$", "", m[2], flags=re.I)
                c[k] = f"{c[k][:m.start(2)]}{soz} {ad}{c[k][m.end(2):]}"
                # "The seagull takes one half, the cat takes the other" (balıkçı, 2 Ocak): "the other" başka biri sanılıyordu
                c[k] = re.sub(rf"(\bone\s+{re.escape(ad)}\b.*?\bthe\s+other)(?=\s*[,.;!?]|\s+(?:and|as|while)\b)", rf"\1 {ad}", c[k], count=1, flags=re.I)
        onceki = [c[k] for k in olaylar] or onceki
    return " ||| ".join(" ".join(c) for c in sahneler)


_GITMIS = re.compile(r"(?:[^.]{0,40}?,?\s+)?\b(it|he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:is|has)\s+(?:suddenly\s+|already\s+|just\s+)?(?:gone|disappeared|vanished)[.!]", re.I)


def gitmis(metin: str) -> str:
    """"It waits for them at every bend. At the last one it is gone": aynı karede hem bekleyen hem giden yan kişi olmaz, gittiğini söyleyen cümle çıkar."""
    from otonom_kareler import _DISIL, _ERIL, _ad, canli_hayvan

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler)
    for c in sahneler:
        yanlar = [m[1] for x in c if (m := _YAN_TARIFI.match(x))]
        olaylar = [k for k, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
        for k in olaylar[:0:-1]:
            if not (m := _GITMIS.fullmatch(c[k])):
                continue
            kim = m[1].lower()
            uyan = [y for y in yanlar if (canli_hayvan(y) if kim == "it" else _ERIL.search(y) if kim == "he" else _DISIL.search(y) if kim == "she" else re.search(rf"\b{re.escape(_ad(y))}$", kim, re.I))]
            if len(uyan) == 1 and any(re.search(rf"\b{re.escape(_ad(uyan[0]))}\b(?!['’])", c[j], re.I) for j in olaylar if j < k):
                del c[k]
    return " ||| ".join(" ".join(c) for c in sahneler)


_UZAKTAN_SES = re.compile(r"(?:Somewhere|Far\s+(?:away|off)|In\s+the\s+distance|From\s+(?:far\s+away|afar|the\s+(?:[\w-]+\s+)?(?:valley|forest|hills?|mountains?|woods|ridge)))\b[^.]*\b(?:howls|barks|calls|cries|"
                          r"answers|sings|hoots|roars|bleats|neighs|crows)\b[^.]*[.!]|"
                          # "A cat meows somewhere in the dark" (metro sürücüsü, 1 Ocak)
                          r"(?:The|An?)\s+(?:[\w-]+\s+){1,3}?(?:howls|barks|calls|cries|meows|sings|hoots|roars|bleats|neighs|crows|growls|whimpers|whines|screeches)\s+(?:\w+ly\s+)?"
                          r"(?:somewhere|far\s+(?:away|off)|in\s+the\s+(?:distance|dark(?:ness)?)|from\s+(?:somewhere|far\s+away|afar|the\s+dark(?:ness)?|deep\s+inside))\b[^.]*[.!]", re.I)


def uzakta_oten(metin: str) -> str:
    """"Somewhere far away the wolf howls back" (çoban ve kurt, 1 Ocak): yalnız sesi gelen hayvan ateşin başında, kişilerin yanında çiziliyordu."""
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak = yinelenen(sahneler)
    for c in sahneler:
        olaylar = [k for k, x in enumerate(c) if x not in ortak and not _YAN_TARIFI.match(x) and not re.match(r"Key object:|Elsewhere\b|(?:Extreme\s+)?(?:Close-up|Medium|Wide|Full)\b", x, re.I)]
        for k in olaylar[:0:-1]:
            if not _UZAKTAN_SES.fullmatch(c[k]) or len(olaylar) < 2:
                continue
            oten = [x for x in c if (m := _YAN_TARIFI.match(x)) and re.search(rf"\b{re.escape(m[1].split(',')[0].split()[-1])}\b", c[k], re.I)]
            if len(oten) != 1 or any(re.search(rf"\b{re.escape(_YAN_TARIFI.match(oten[0])[1].split(',')[0].split()[-1])}\b", c[j], re.I) for j in olaylar if j != k):
                continue
            del c[k]
            c.remove(oten[0])
            if oten[0].startswith("Second"):
                c[:] = [re.sub(r"^Third(?=\s+character:)", "Second", x) for x in c]
    return " ||| ".join(" ".join(c) for c in sahneler)


def olmayan_esya(metin: str) -> str:
    """"He has no nose and no scarf" (kardan adam, 1 Ocak): yok denen ana eşyanın tarifi ve fotoğrafı o sahneye verilmez."""
    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    for c in sahneler:
        for tarif in [x for x in c if x.startswith("Key object:")]:
            ad = re.match(r"Key object:\s+(?:the|an?|his|her)\s+([^,.!?|]+)", tarif, re.I)
            kalan = " ".join(x for x in c if x != tarif and not _YAN_TARIFI.match(x))[len(c[0]):] if ad else ""
            bas = re.escape(ad[1].strip().split()[-1]) if ad else ""
            if bas and re.search(rf"\b(?:no|without\s+(?:the|an?|his|her|its))\s+(?:[\w-]+\s+)?{bas}\b", kalan, re.I) and not re.search(
                    rf"\b(?<!no )(?<!without the )(?<!without his )(?<!without her )(?<!without a )(?<!without an )(?<!without its ){bas}\b", kalan, re.I):
                c.remove(tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_SURULEN = r"bus|minibus|tram|trolley|taxi|cab|truck|van|train|car|ambulance|limousine|pickup"
_ARACTA = ((re.compile(r"\b(?:he|she|the\s+[\w-]+)\s+(?:\w+ly\s+)?(?:drives|steers)\b(?!\s+(?:the|an?|his|her|it|him|them|us)\b)", re.I), " the {ad}"),
            (re.compile(r"\bthe\s+(?:back\s+|front\s+|folding\s+|sliding\s+)?(?:steps|doors?)\b(?!\s+(?:of|to)\b)", re.I), " of the {ad}"),
            (re.compile(r"\bbehind\s+(?:his|her|the\s+driver['’]s)\s+seat\b(?!\s+(?:of|in)\b)", re.I), " in the {ad}"),
            (re.compile(r"\b(?:gets|climbs|steps|hops)\s+(?:back\s+)?(?:on|in|off)\b(?!\s+(?:the|his|her|it|an?|to|with|top)\b)", re.I), " the {ad}"))


def surulen_arac(metin: str) -> str:
    """"He closes the door. It sleeps on the heater behind his seat. He drives more slowly" (otobüs şoförü, 1 Ocak): araç adıyla anılmayınca sahne otobüssüz çiziliyordu."""
    esyalar = {m[0] for m in re.finditer(r"\bKey object:\s+[^.!?|]+[.!?]", metin)}
    if len(esyalar) != 1 or not (ad := re.match(r"Key object:\s+(?:the|an?|his|her)\s+([^,.!?|]+)", tarif := next(iter(esyalar)), re.I)) or not re.fullmatch(_SURULEN, ad[1].strip().split()[-1], re.I):
        return metin
    ad, sahneler = ad[1].strip(), [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    if not re.search(r"\b(?:driver|conductor|chauffeur|cabbie|trucker)\b", sahneler[0][0].split(",")[0], re.I):
        return metin
    ortak, gecti = yinelenen(sahneler), False
    for c in sahneler:
        olaylar = [k for k, x in enumerate(c) if x not in ortak and not _YAN_TARIFI.match(x) and not re.match(r"Key object:|Elsewhere\b|(?:Extreme\s+)?(?:Close-up|Medium|Wide|Full)\b", x, re.I)]
        if any(re.search(rf"\b(?:{_SURULEN}|house|room|kitchen|bed|shop|home|hospital)\b", c[k], re.I) for k in olaylar):
            gecti = gecti or any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", c[k], re.I) for k in olaylar)
            continue
        if gecti and (bulunan := next(((k, m, ek) for k in olaylar for kalip, ek in _ARACTA if (m := kalip.search(c[k]))), None)):
            k, m, ek = bulunan
            c[k] = f"{c[k][:m.end()]}{ek.format(ad=ad)}{c[k][m.end():]}"
            if tarif not in c:
                c.insert(olaylar[0], tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


# "the radio operator", "The kite maker holds the thread", "the bell founder" (1 Ocak): işinin adında geçen eşya karede sayılınca asıl eşya yazılmıyor, "jumps across the crack" buzdaki yarık telsizin çatlağı oluyordu
_ESYAYLA_ISI = (r"(?:maker|operator|master|founder|carver|keeper|seller|player|restorer|repairer|repairman|repairwoman|tuner|painter|collector|thief|hunter|driver|pilot|rider|racer|mender|smith|builder|dancer|catcher|vendor|dealer|"
                r"merchant|conductor|ringer|lighter|caster|grinder|binder|weaver|teacher|student|tamer|trainer|owner|captain|tailor|craftsman|craftswoman|artisan|apprentice|expert|engineer|mechanic|designer|writer|reader)")


def _isi_ortulu(kural, metin: str) -> str:
    """Kuralı, kişinin işindeki eşya adı örtülmüş metinle çalıştırır."""
    if not (m := re.search(r"Key object:\s+(?:the|an?|his|her)\s+([^,.]+),", metin, re.I)):
        return kural(metin)
    bas = re.escape(m[1].split()[-1])
    ortulu = re.sub(rf"\b({bas})(?=\s+{_ESYAYLA_ISI}\b)", r"\1_", metin, flags=re.I)
    return re.sub(rf"\b({bas})_(?=\s)", r"\1", kural(ortulu), flags=re.I) if ortulu != metin else kural(metin)


# Tarih tarzının görünüm cümlesi "natural window and fire light": kuyudaki çocuğun taşlarında nedensiz turuncu ışık (dazzpn08), sisli nehirde kayığın ve ıslak kütüklerin üstünde yanan ateş
# (bvjcs0b9), kitaplığın pencere önünde alev çıkıyordu. Ateşi, mumu olan yerin ışığını yer cümlesi zaten yazar.
_ATES_ISIGI = re.compile(r"\b(?:natural\s+)?(?:window\s+and\s+fire|fire\s+and\s+window)\s*light\b", re.I)
_SOGUK_ISIK = re.compile(r"\b(?:overcast|cloudy|(?:gr[ea]y|dark|stormy)\s+(?:sky|clouds|light)|storm\w*|rain(?:y|ing|s)?|moonl\w+|night|midnight|cold\s+(?:[a-z]+\s+)?light|cool\s+(?:[a-z]+\s+)?light|dim\s+daylight|fog(?:gy)?|"
                         r"snow\w*|blizzard|twilight|blue\s+hour|blue\s+light|green\s+light)\b", re.I)
_SICAK_ISIK = re.compile(r"\b(?:warm|golden|amber|sunlight|sunny|sunset|sunrise|candle\w*|lamp\w*|lanterns?|fire\w*|hearth|torch\w*|stove|embers|glow\w*)\b", re.I)


_ACIKTA = re.compile(r"\b(?:exterior|outdoors?|river(?:bank|side)?|shore|harbou?r|quay|pier|streets?|fields?|forest|road|bridge|sea|beach|valley|meadow|hillside|mountain|square|courtyard)\b", re.I)
_ATES_YERI = re.compile(r"\b(?:interior|inside|indoors|room|kitchen|hall|workshop|tavern|cabin|hut|campfire|bonfire|fire\s+pit|brazier|torch\w*|forge|furnace|hearth|fireplace|burn\w*|flames?|on\s+fire)\b", re.I)


def stil_isigi(metin: str) -> str:
    """Görünüm cümlesinin ışığı filmin yerindekiyle çelişmesin: kapalı havada "warm natural sunlight", ay ışığında "soft warm light" yazınca kareye nedensiz sıcak ışık giriyordu."""
    def uslup(m: re.Match) -> str:
        c = _ATES_ISIGI.sub("soft natural light", m[0])
        return re.sub(r"\b(?:warm\s+natural\s+sunlight|soft\s+warm\s+light|dynamic\s+natural\s+light|pale\s+hazy\s+sunlight)\b", "soft natural light", c, flags=re.I) if soguk else c

    yer = " ".join(x for x in re.split(r"(?<=[.!?])\s+", metin.split("|||")[0]) if not re.search(r"\bwearing\b|\bcharacter:|\bKey object:|\bReal live-action\b", x, re.I))
    soguk = _SOGUK_ISIK.search(yer) and not _SICAK_ISIK.search(yer)
    # "Exterior of a riverbank ... and the soft firelight from a nearby hearth flickers on the wet wood" (bvjcs0b9): görünmeyen ocağın ateşi ıslak kütüklerin üstünde yanıyordu
    if _ACIKTA.search(yer) and not _ATES_YERI.search(re.sub(r"\bnearby\s+(?:hearth|fireplace|fire)\b", "", metin)):
        metin = re.sub(r",?\s+(?:and\s+|while\s+|as\s+)?(?:(?:the|an?)\s+)?(?:(?:soft|warm|faint|dim|gentle|distant|orange|flickering)\s+)*(?:firelight|fire\s+glow|glow\s+of\s+a\s+fire)\s+(?:from\s+(?:an?|the)\s+(?:[a-z]+\s+){1,2})?"
                       r"(?:flickers|glows|dances|falls|plays|spills|glints|shimmers|warms|lights|catches|touches)\b[^,.;|]*(?=[,.;])", "", metin)
    return re.sub(r"\bReal\s+live-action\b[^.|]*", uslup, metin)


def cizilir(metin: str) -> str:
    """Sahne metni, modelin yanlış çizdiği sözler düzeltilmiş: su halkası, hayvanın izi, genç kişiyi yaşlandıran sözler, montun altı, alt giysinin rengi, kuru havuz, gömlek
    yakası, sönük fener, tarifteki noktalı virgül, ışıkta uçuşan toz, iki kişinin ve hayvanla yüz yüze gelenin yakın çekimi, kundaktaki bebeğin giysisi, ayakkabı ve
    rengi, hayvanın boynuzu ve boynundaki çan, tarife geçen renk notu, kucağa alınan çocuğun hayvanı tutan eli, çeşmenin önünde diz çöken, ağır bir şeyi iten, dik bir
    şeye tırmanan, noktalı boy ölçüsü, "wearing" yazmayan giysi sıralaması, yattığı yerden kalkmayan, elindeki eşyayı bırakmayan, kucağında bir şey olan kahraman,
    yaşıyla anılan kahraman, hayvanın ardından anılan omuz ve atkı, masanın üstündeki eşyanın dünyadaki yeri, suya damlayan süt, "paired with" diye eklenen ayakkabı, hayvanın sargısı,
    aletle işlenen eşya, tezgâhta onarılan saplı çalgı, ikiye bölünen ekmek, düşen küçük eşya, üstünde sürünülen merdiven,
    adı hiç geçmeyen üçüncü kişi, gelip sarılan kişi, kumaşından kopup uçuşan iplik, kimsenin dokunmadığı eşyanın yeri,
    eski çağın vinci ve iskelesi, caminin kubbesi, "parents" ve "children" diye anılan iki kişi, üçünün birlikte olduğu sahnede anılmayan yan kişi, tekerlekli sandalyede oturan kahraman, arabanın arka koltuğundaki yolcu,
    adı geçmeden binilen ya da onarılan eşya, hareketi aynen yapan, orada olmayan birini anan kişi,
    kayıkta geçen filmin dünyası, bezin üstündeki tüy, tahtanın altında kalan bez, "takes them off" ile çıkarılan çizme, "pedals" diye anılan bisiklet, ağacın altında bekleyen, adı yerine görünüşüyle anılan kişi, yapanı yazılmayan iş, sahibi yazılmayan el."""
    from otonom_edilgen import gecmisteki_kisi, adi_konan, hayaletsiz, olmayanin_esyasi, artikelsiz_ikili, basli_sap, boyali_kalan, el_kadar_uzak, emeklinin_adi, esya_canlanan, esyadaki_figur, etkene, buyugun_evladi, evladin_buyugu, gelen_hayvan, gerceklesmeyen, giden_kisi, hasta_oyuncak, hayvan_da_kadrajda, hayvan_ebeveyni, kabiyla_anilan, kardesler, kilidin_kapisi, kolun_sahibi, obur_kisi, onceki_kopan, oyunda_anilan, parcali_robot, repligi_sil, sahibi_gorunen, sekli_kim, sozsuz, tanisan, tarife_yazilan, uzaktan_gorunen, yalniz_ikisi_kadrajda, yalniz_zamirli, yasca_buyuk, yasi_cinsi_tutan, yavrunun_annesi, cizeni_gorunmeyen, ikisi_kadrajda, altindaki_yuz, resmin_icinde
    from otonom_kim import adsiz_kalan, oglagi, arada_kalan_zamir, asil_adiyla, yamanin_butunu, ipi_gergin, geri_verilen, taninan_akraba, ilk_onu, aracin_icinde, ekranin_sahibi, kabi_degisen, kucagindaki, biri_kim, esyanin_devami, ezgiyle_anilan, hangi_kapi, isiyle_anilan_kahraman, kabaran_hamur, yanlis_kafa, dusen_sey, parcasi_kimin, hangisi, olan_kim, pesinden, savrulan_esya, gizlenen, yerinde_anlam, camdaki_cizim, kipirdayan_yigin, testerenin_disi, govdesi_kimin, yaniltan_parca, tekeri_kimin, meydandaki_heykel, beliren_el, birakilan_esya, basta_anilan, boyanan_figur, boyaya_batan, oymanin_basi, dala_baglanan, kutudan_cikan, malzemesiyle_anilan, muzik_kutusunun_disi, iki_elli_is, isten_cikan, duyulan_ses, oteki_eli, bulunan_sey, mozaikteki_yuz, tablodaki_kisi, tam_adiyla, calgisini_yaz, parcanin_sahibi, kulagi_gorunen, cocuk_takmasi, esya_iziyle, isiyle_anilan_hayvan, kadraji_say, lakabiyla, omzu_kimin, ona_veren, esyasindan_belli, esyayi_ceviren, unvaniyla, onarimi_biten, once_gelen, cogulun_esi, kafesteki, parcasiyla_anilan, saatin_kolu, sahnede_kalan, sifatiyla, tarifiyle_anilan, ucu_birden

    ham = metin
    for kural in (corabiyla, oglagi, yamanin_butunu, ipi_gergin, asil_adiyla, ekranin_sahibi, hayaletsiz, hangi_kapi, yanlis_kafa, kabaran_hamur, dusen_sey, parcasi_kimin, hangisi, olan_kim, pesinden, savrulan_esya, gizlenen, yerinde_anlam, camdaki_cizim, biri_kim, arada_kalan_zamir, kipirdayan_yigin, tam_adiyla, tablodaki_kisi, meydandaki_heykel, bulunan_sey, birakilan_esya, duyulan_ses, akintidaki, oteki_eli, boyaya_batan, oymanin_basi, isten_cikan, basta_anilan, boyanan_figur, gecmisteki_kisi, parcanin_sahibi, mozaikteki_yuz, beliren_el, kulagi_gorunen, hayvan_ebeveyni, yavrunun_annesi, cizeni_gorunmeyen, altindaki_yuz, resmin_icinde, emeklinin_adi, esyadaki_figur, hasta_oyuncak, giden_kisi, yalniz_ikisi_kadrajda, olmayanin_esyasi, tarife_yazilan, oyunda_anilan, repligi_sil, basli_sap, parcali_robot, onceki_kopan, evladin_yasi, sonda_takilan, gerceklesmeyen, sozsuz, el_kadar_uzak, etkene, kolun_sahibi, yasca_buyuk, evladin_buyugu, sahibi_gorunen, uzaktan_gorunen, sekli_kim, kardesler, calgisini_yaz, cinsini_yaz, artikelsiz_ikili, takma_adiyla, gelen_hayvan, tanisan, boyali_kalan, turuyle_anilan,
                  lakabiyla, unvaniyla, isiyle_anilan_hayvan, sifatiyla, cocuk_takmasi, parcasiyla_anilan, kahramanin_takma_adi, isiyle_anilan_kahraman, meslegiyle_gelen, kimin_kolu, es_adiyla_gelen, tarifiyle_anilan, yasi_cinsi_tutan, once_gelen, esyasindan_belli, adsiz_kalan, sahnede_kalan, cogulun_esi, kafesteki,
                  cogul_gelen, esyayi_es_adiyla, kurma_kolu, esya_iziyle, saatin_kolu, iki_elli_is, dala_baglanan, muzik_kutusunun_disi, yaniltan_parca, tekeri_kimin, malzemesiyle_anilan, kutudan_cikan, kilidin_kapisi,
                  kayikta, asagida, basina_takar, onlari_cikarir, tuysuz_bez, mansetteki_iz, altinda_kalan, saatin_kusu, birini_adlandir, indirir, hep_birlikte,
                  ilk_gorunen, uzakta_oten, olmayan_esya, surulen_arac, esyanin_isi, insansizin_yani, esyayi_ceviren, eksik_yan, ikisi_kadrajda, yalniz_zamirli, hayvan_da_kadrajda, obur_kisi, esya_canlanan,
                  adsiz_hayvan, anilmayan_yan, hayvanli_ikili, ucu_birden, ona_veren, kadraji_say, ikisi_kadrajda, onarimi_biten, omzu_kimin, govdesi_kimin, buyugun_evladi, yanina_coken, belirtisiyle, gitmis, satranc, anilmayan_esya, kabiyla_anilan, onu_adlandir, esyanin_devami, ezgiyle_anilan, testerenin_disi, tam_adiyla, bisikletli, piyanolu, aynilayan, anan, tam_boy,
                  giyen, esli_giysi, yasiyla_anilan, geri_verilen, taninan_akraba, ilk_onu, aracin_icinde, elinde_kalir, kucakta_oturan, yatan_kalir, agir_is, tirmanan, havuz_disinda, havadaki_el, takili_esya, evcil_tasma, boynuzlu,
                  renk_notu, virgullu, hayvanla_yuz_yuze, iki_yuz, yerdeki_is, tozsuz, kuru_cukur, gomlek_yakasi, sonuk_lamba, kundakli, su_halkasi, hayvan_izi, genc_yuz,
                  pantolonlu, yalinayak, ayakkabili, ayak_renkli, cag_giysisi, koyu_gri, ustunde_duran, damlali_su, hayvandan_sonra, sargili_hayvan, omuzda_tasinan, aletle_isler, masada_calgi, tezgahta, elde_isleyen, ikiye_bolen, dusen_esya,
                  kapiyi_iter, ahsap_vinc, kubbeli_cami, yazisiz_kapak, yatik_merdiven, sapindan, gelip_sarilan, lifsiz, yerindeki_esya, aile_adiyla, tekerlekli, arabanin_icinde, kalkan_ucak, kabi_degisen, kucagindaki, stil_isigi):
        metin = adi_konan(ham, metin) if kural is adsiz_hayvan else metin          # adını koyan kuralların hepsi bitti
        metin = _isi_ortulu(kural, metin) if kural in (esyayi_es_adiyla, anilmayan_esya, belirtisiyle, ilk_gorunen, olmayan_esya, esyanin_isi, onu_adlandir) else kural(metin)
    return metin
