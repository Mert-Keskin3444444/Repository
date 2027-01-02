"""Filmde adıyla değil, görünüşüyle anılan kişi kendi adını alır: "The man with the gold teeth lands on his back" korsan, "The mute child clings to the rails" komşu çocuk,
"The purple-haired woman pushes from behind" stajyerdir (90. tur, 1 Ocak). Ad yazılmayınca kare o kişiyi çizmiyor ya da denetçi onu başkası sanıp kişi, el ve ayak
sorularını sormuyordu. Kim olduğu filmdeki tariflerden bulunur: cinsi ve yaşı uymayan elenir, kalanlardan sözü edilen iz yalnız birinde varsa odur; emin değilse metin değişmez."""
import re

_YAS_ONU = {"twent": 25, "thirt": 35, "fort": 45, "fift": 55, "sixt": 65, "sevent": 75, "eight": 85, "ninet": 95, "teen": 16}
# söz: (cinsi, en küçük yaş, en büyük yaş)
_KISI_BASI = {"man": ("E", 16, 120), "guy": ("E", 16, 120), **dict.fromkeys(("colossus", "hulk", "titan"), ("E", 16, 120)),
           "fellow": ("E", 16, 120), "bloke": ("E", 16, 120), "gentleman": ("E", 30, 120), "woman": ("D", 16, 120), "lady": ("D", 16, 120), "craftsman": ("E", 20, 120), "patient": ("", 0, 120), "one": ("", 0, 120), "elder": ("", 55, 120),
           "boy": ("E", 0, 19), "lad": ("E", 0, 24), "girl": ("D", 0, 29), "lass": ("D", 0, 24), "child": ("", 0, 13), "kid": ("", 0, 16), "youngster": ("", 0, 22), "teenager": ("", 12, 19),
           "teen": ("", 12, 19), "youth": ("E", 12, 29), "urchin": ("", 4, 15), "redhead": ("", 0, 120), "blonde": ("D", 0, 120), "brunette": ("D", 0, 120),
           **dict.fromkeys(("stranger", "traveler", "traveller"), ("", 16, 120)), **dict.fromkeys(("newcomer", "visitor", "intruder", "guest", "foreigner", "outsider", "stowaway", "runaway", "castaway", "fugitive"), ("", 0, 120))}
# "The patient's finger twitches" (Kayseri darüşşifasındaki asker, 1 Ocak): hasta olduğu tarifinden anlaşılan kişi
_HASTA = re.compile(r"\b(?:nightshirt|nightgown|hospital\s+gown|pajamas|pyjamas|bandaged?|bandages|pale|fever\w*|sick|ill|wounded|injured|sling|cast|frail|weak)\b", re.I)
# "The pale one whispers a single word" (aynı film): kişiden başkasına söylenmeyen sıfat
_ANCAK_KISI = re.compile(r"pale|bearded|bald|freckled|mo?ustached|toothless|one-eyed|one-armed|one-legged|bespectacled|skinny|gaunt|mute|silent|blind|blonde?|wounded|injured|(?:[a-z]+)-(?:haired|bearded|eyed|nosed|eared)", re.I)
_YABANCI = ("stranger", "foreigner", "outsider", "newcomer", "visitor", "intruder", "traveler", "traveller", "guest", "stowaway", "runaway", "castaway", "fugitive")
# "An Inca messenger's mother" filminde "her son" habercidir
_TERS_YAKIN = {"mother": ("son", "daughter"), "father": ("son", "daughter"), "grandmother": ("grandson", "granddaughter"), "grandfather": ("grandson", "granddaughter"), "wife": ("husband", ""), "husband": ("", "wife"),
               "niece": ("uncle", "aunt"), "nephew": ("uncle", "aunt"), "uncle": ("nephew", "niece"), "aunt": ("nephew", "niece")}
_SAC_SOZU = r"(?:hair|curls?|braids?|bun|bob|ponytail|pigtails|locks|cornrows|dreadlocks|crew\s+cut|afro|mohawk|plait|topknot|knot)"
_SAC_BASI = {"redhead": r"(?:red|ginger|copper|auburn)", "blonde": r"(?:blonde?|golden)", "brunette": r"(?:brown|brunette|dark|chestnut)"}
# sıfat: tarifteki izi
_SIFAT_IZI = [(re.compile(rf"(?:{a})", re.I), re.compile(rf"\b(?:{b})\b", re.I)) for a, b in (
    (r"mo?ustached|mo?ustachioed", r"mo?ustache"),
    (r"bearded|whiskered|stubbled|unshaven", r"\w*beard|stubble|goatee|whiskers"), (r"bald|shaven", r"bald|balding|shaved\s+head|shaven"), (r"funny|silly|comical", r"clown|jester|comedian|fool"),
    (r"freckled", r"freckle[sd]"),
    (r"tattooed", r"tattoo\w*"), (r"hooded", r"hood|hoodie"), (r"uniformed", r"uniform"), (r"veiled", r"veil"), (r"crowned", r"crown|diadem|tiara|"
                                                            r"coronet"), (r"masked", r"mask"), (r"turbaned", r"turban"), (r"bespectacled", r"glasses|spectacles"),
    (r"armou?red", r"armou?r|breastplate|chain\s?mail|cuirass"), (r"helmeted", r"helmet"), (r"cloaked|caped", r"cloak|cape"), (r"robed", r"robes?"), (r"scarred", r"scar(?:red|s)?"), (r"braided", r"braid(?:s|ed)?|cornrows|plaits?"), (r"ponytailed", r"ponytail"), (r"pigtailed", r"pigtails"), (r"curly", r"curls|curly"),
    (r"toothless|gap-toothed", r"toothless|missing\s+(?:[\w-]+\s+)?(?:tooth|teeth)|gap(?:-toothed|\s+(?:between|in)\s+\w+(?:\s+front)?\s+teeth)"), (r"barefoot", r"bare(?:foot|\s+feet)|no\s+shoes"),
    (r"wounded|injured|hurt|bandaged|bleeding", r"bandaged?|bandages|cut|wound(?:ed)?|injured|burned|burnt|frostbitten|sling|cast|bleeding|bruised?|broken\s+(?:arm|leg|wrist|rib)|(?:crooked|splinted|limp\w*)\s+leg|splint|limp"),
    (r"wet|soaked|soaking|drenched|dripping", r"wet|soaked|drenched|dripping"), (r"mute|silent|speechless|voiceless|deaf", r"mute|deaf|silent|speechless"),
    (r"blind|sightless", r"blind|sightless|(?:cloudy|clouded|milky|unseeing)\s+(?:[\w-]+\s+)?eyes"), (r"frostbitten|frozen|freezing", r"frostbitten|frozen|ice\s+in"),
    (r"lanky|thin|skinny|lean|gaunt|slim|slender|wiry|bony|scrawny", r"lanky|thin|skinny|lean|gaunt|slim|slender|wiry|bony|scrawny|rail-thin"),
    (r"big|huge|giant|burly|large|stout|heavy|fat|broad|stocky|massive|heavyset|hefty|enormous|hulking|round|plump|chubby|strong|muscular|broad-shouldered",
     r"big|huge|giant|burly|large|stout|heavy|fat|broad|stocky|massive|heavyset|hefty|enormous|hulking|round|plump|chubby|strong|muscular|broad-shouldered|mountain\s+of\s+a|bear\s+of\s+a"),
    (r"royal", r"princess|prince|king|queen|sultan|emperor|empress|crown|tiara|diadem"),
    (r"rich|wealthy|noble", r"gold\s+(?:rings?|chain|teeth|buttons)|jewel\w*|brocade|velvet|silk|pearls|merchant|banker|noble\w*|lord|prince"), (r"wrinkled|wizened|weathered", r"wrinkl\w*|wizened|weathered"),
    (r"tall|towering", r"tall|towering|lanky"), (r"small|tiny|petite|short|little", r"small|tiny|petite|short|little"), (r"pregnant", r"pregnant"), (r"one-eared", r"(?:missing|torn|lost|"
                                                            r"half)\s+(?:an?\s+)?(?:left\s+|right\s+)?ear|one\s+ear"),
    (r"one-eyed", r"eye\s?patch|(?:missing|glass|blind)\s+eye|one\s+(?:good\s+|dead\s+|cloudy\s+|milky\s+)?eye|blind\s+in\s+(?:one|the\s+left|the\s+right)"),
    (r"one-legged", r"(?:wooden|missing|one|iron)\s+leg|peg\s?leg"), (r"one-armed|one-handed", r"(?:missing|one|wooden|iron)\s+(?:arm|hand)|hook"),
    (r"learned|scholarly|wise|bookish", r"scholar|professor|teacher|sage|philosopher|scribe|librarian|astronomer"), (r"sooty|soot-covered|soot-blackened", r"soot\S*"), (r"bent|stooped|hunched", r"bent|stooped|"
                                                            r"hunch\w*|crooked\s+back|hump\w*"), (r"feathered", r"feathers?"), (r"limping", r"limp\w*|cane|crutch(?:es)?|(?:wooden|crooked)\s+leg"))]
_BELLI_IZ = re.compile(r"mo?ustach\w*|bearded|whiskered|bald|freckled|tattooed|veiled|turbaned|bespectacled|braided|ponytailed|pigtailed|curly|toothless|gap-toothed|one-(?:eyed|eared|legged|armed|handed)|pregnant", re.I)
# kişinin o anki hâli: kim olduğunu söylemez, tarifte aranmaz
_HALLER = re.compile(r"(?:tired|weary|exhausted|sleepy|drowsy|frightened|scared|terrified|panicked|angry|furious|grumpy|stern|strict|kind|gentle|poor|brave|proud|smiling|grinning|laughing|weeping|crying|sobbing|startled|surprised|"
                     r"stunned|amazed|happy|sad|lonely|desperate|confused|nervous|anxious|worried|curious|excited|breathless|panting|shivering|trembling|shaking|sweating|muddy|dusty|dirty|fallen|sleeping|unconscious|kneeling|"
                     r"trapped|stranded|young|old|elderly|aged|older|younger|other|shy|timid|stubborn|quiet|calm|clumsy|strange|mysterious|friendly|relieved|defeated|victorious|embarrassed|determined|disguised)", re.I)
_RENGI = r"big|small|pointed|" \
         r"black|brown|white|gr[ea]y|red|blue|green|yellow|orange|pink|purple|violet|turquoise|silver|gold(?:en)?|" \
         r"blonde?|ginger|auburn|dark|fair|long|short|curly|straight|wild|messy|white|hook(?:ed)?|crooked|broken|flat|thick|iron|sharp|missing"
_TIREL = re.compile(rf"({_RENGI})-(haired|bearded|mo?ustached|toothed|eyed|braided|skinned|nosed|legged|eared)", re.I)
_TIREL_IZI = {"haired": _SAC_SOZU, "bearded": r"(?:beard|stubble|goatee)", "mustached": r"mo?ustache",
              "toothed": r"(?:teeth|tooth)", "moustached": r"mo?ustache", "eyed": r"eyes?", "braided": r"braids?", "skinned": r"skin", "nosed": r"nose", "eared": r"ears?", "legged": r"legs?"}
_TARIF_ESYASI = (r"teeth|tooth|ring|earrings?|necklace|hair|beard|mo?ustache|braids?|ponytail|pigtails|bun|curls|cornrows|dreadlocks|eyes|eye|ears|nose|lips?|scar|tattoos?|freckles|glasses|spectacles|monocle|patch|eyepatch|hat|cap|helmet|hood|"
           r"hoodie|turban|crown|veil|headscarf|scarf|shawl|coat|jacket|vest|waistcoat|shirt|t-shirt|sweater|cardigan|blouse|dress|gown|robe|skirt|apron|uniform|suit|tunic|cloak|cape|overalls|jumpsuit|jersey|tracksuit|kimono|"
           r"leg|arm|hand|hook|limp|trousers|pants|jeans|shorts|boots|shoes|sandals|slippers|sneakers|gloves|mittens|bandage|cast|sling|cane|crutch|crutches|backpack|satchel|toolbelt|belt|mask|goggles|whistle|stethoscope|badge|medal|bow\s+tie|tie")
_ANAN = re.compile(rf"\b(?P<the>the)\s+(?P<sifat>(?:(?!(?:the|an?|his|her|its|and|to|of|at|with|in|on)\b)[a-z-]+,?\s+){{0,3}}?)(?P<bas>{'|'.join(_KISI_BASI)})\b(?P<izi>\s+(?:with|in)\s+(?:(?:the|his|her|"
                   rf"an?)\s+)?(?P<esya>(?:[a-z-]+\s+){{0,3}}?(?:{_TARIF_ESYASI}))\b)?"
                   r"(?=['’]s\b|[.,;:!?]|$|\s+(?:\w+ly\s+)?(?!(?:scouts|bands|gloves|ladies|gentlemen)\b)(?:[a-z]+s|and|or|with|in|on|at|by|to|from|into|onto|over|under|behind|beside|through|towards?|off|up|down|out|away|back|forward|for|"
                   r"before|after|while|as|is|has|an?|his|her|against|around|across|past|close|free|awake|inside|aboard|ashore|aside|upright|along|near|again|alone|home|there|here|gently|safely|once|until|so|but|then)\b)", re.I)
# "the man in the photo", "the woman at the window", "the boy who stole it": tarifi cümlede yazan başka biri olabilir
_BASKA_YERDE = re.compile(r"\s+(?:of|who|whose|that|at\s+the|from\s+the|across|opposite|next\s+to|(?:in|on|from)\s+the\s+(?:[\w-]+\s+)?(?:photo\w*|picture|painting|portrait|poster|mirror|screen|video|moon|window|crowd|statue|mural|stamp|coin|"
                          r"card|frame|glass|reflection|news(?:paper)?|magazine|cover|wall))\b", re.I)
_AILESI = re.compile(r"\b(?:mother|father|mom|dad|(?:grand)?(?:mother|father|son|daughter|child|ma|pa)|sister|brother|uncle|aunt|niece|nephew|cousin|wife|husband|twin|neighbou?r|apprentice|friend)$", re.I)
# "A figure staggers out of the blizzard" (buz evi), "A figure waves beside the torn tent" (dağ kurtarma, 1 Ocak): sonraki sahnede adı konan kişinin ilk görünüşüdür
_ILK_GELEN = re.compile(r"(?:An?|One)\s+(?:(?:dark|lone|lonely|strange|shadowy|tall|soaked|snow-covered|ragged|exhausted|wounded|limping|small|tiny|distant|hooded|unknown)\s+){0,2}(figure|stranger|man|woman|boy|girl|travell?er)"
                        r"(?=\s+(?:\w+ly\s+)?[a-z]+s\b)")
_YASI_GELIR = re.compile(r"\s+of\s+(?:about\s+|around\s+|nearly\s+|almost\s+|over\s+)?(?:\d+|(?:twen|thir|for|fif|six|seven|eigh|nine)ty(?:-\w+)?|[a-z]+teen|ten|eleven|twelve|five|six|seven|eight|nine)\b", re.I)
_BAS_COGULU = {"man": "men", "woman": "women", "gentleman": "gentlemen", "lady": "ladies", "child": "children"}


def _yasi_kac(tarif: str) -> int:
    """Tarifteki yaş: "of sixty", "in his forties", "19 years old"; yazmıyorsa sözünden ("boy" 10, "young" 25, "old" 70), hiç yoksa 40."""
    from otonom_kareler import _YASLI_SOZU, _kac_yasinda

    govde = re.split(r"\bwearing\b", tarif, maxsplit=1)[0]
    if re.search(r"\b(?:months?|weeks?|days?)[- ]old\b", govde, re.I):          # "about eight months old": 70 sayılıyordu
        return 1
    if yas := _kac_yasinda(govde):
        return yas
    if re.search(r"\b(?:of|aged|about|around|nearly|almost|over)\s+(?:an?\s+|one\s+)?hundred\b", govde, re.I):
        return 100
    if m := re.search(r"\b(?:in\s+(?:his|her|their)\s+(?:early\s+|mid-?\s*|late\s+)?|(?:of|aged)\s+(?:about\s+|around\s+|nearly\s+)?|,\s+(?:about|around|nearly|almost|roughly|over)\s+)(twent|thirt|fort|fift|sixt|sevent|eight|ninet|teen)(?:y-\w+|y|ies|s)\b", govde, re.I):
        # "an apprentice of twenty ... ties it on the youngster" (suşi çırağı, 1 Ocak): "in his twenties" 25, "of twenty-two" 22
        birler = re.search(r"(?:\b(?:of|aged)\s+(?:about\s+|around\s+|nearly\s+)?|,\s+(?:about|around|nearly|almost|roughly|over)\s+)twenty(?:-(one|two|three|four|five|six|seven|eight|nine))?\b", m[0], re.I)
        return 20 + ("", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine").index((birler[1] or "").lower()) if birler else _YAS_ONU[m[1].lower()]
    if m := re.search(r"\b(\d{2})s\b|\b(eighteen|nineteen)\b", govde, re.I):
        return int(m[1]) + 5 if m[1] else 18
    if re.search(r"\b(?:baby|infant|newborn|toddler)\b", govde, re.I):
        return 1
    if re.search(r"\bteen\w*\b", govde, re.I):
        return 15
    ilk = govde.split(" with ")[0]
    return 10 if re.search(r"\b(?:boy|girl|child|kid)\b", ilk, re.I) else 70 if _YASLI_SOZU.search(ilk) else 25 if re.search(r"\byoung\b", ilk, re.I) else 40


def _izi_var(soz: str, tarif: str) -> bool | None:
    """Sıfatın tarifte karşılığı var mı; kim olduğunu söylemeyen söz için None."""
    if m := _TIREL.fullmatch(soz):
        return bool(re.search(rf"\b{m[1]}(?:ed)?(?:-{m[2]}\b|\b,?\s+(?:[\w-]+,?\s+){{0,2}}?{_TIREL_IZI[m[2].lower()]}\b)", tarif, re.I))
    if (iz := next((b for a, b in _SIFAT_IZI if a.fullmatch(soz)), None)) is not None:
        return bool(iz.search(tarif))
    return None


def _esyasi_var(esya: str, tarif: str) -> bool:
    """"the gold teeth", "the nose ring", "the red coat": son söz tarifte, önündekiler de onun önünde yazıyor mu."""
    sozler = re.findall(r"[a-z-]+", esya.lower())
    onceki = "".join(rf"(?=(?:[\w-]+,?\s+){{0,3}}?{re.escape(x)}\b)" for x in sozler[:-1])
    return bool(re.search(rf"\b{onceki}(?:[\w-]+,?\s+){{0,3}}?{re.escape(sozler[-1])}\b", tarif, re.I))


def tam_adi(bas: str) -> str:
    """Kahramanın sahnede anıldığı ad: "An Ottoman kite maker of eighty" yalnız "maker" değil "kite maker"dır (uçurtmacı, 1 Ocak)."""
    from otonom_kareler import _ad

    ad = _ad(bas)
    m = re.search(rf"\b([a-z]{{3,}})\s+{re.escape(ad)}\b", re.split(r"[,.]|\bwearing\b", bas)[0]) if ad in ("maker", "keeper", "seller", "driver", "player", "tamer", "trainer", "smith", "master", "worker", "cutter", "builder", "picker", "layer", "operator", "carver", "sweeper", "catcher", "cleaner", "repairer", "setter", "blower") else None
    return f"{m[1]} {ad}" if m and not re.fullmatch(r"old|young|elderly|aged|retired|former|little|small|tall|poor|famous|master|humble|lonely|blind|deaf|mute|skinny|thin|sturdy|stout|tiny|the|and|who|his|her", m[1]) else ad



def yasli_adi(bas: str) -> str:
    """"The old sailor salutes the city" (emekli kaptan, çocuk ve makinist, 2 Ocak): yanında başka bir adam varken "the man" kim olduğunu söylemez, yaşlı kahraman "old man"dır."""
    ad = tam_adi(bas)
    return f"{m[1].lower()} {ad}" if ad in ("man", "woman") and (m := re.match(r"(?:An?|The)\s+(old|elderly)\s+(?:man|woman)\b", bas)) else ad


def _filmi(metin: str) -> tuple[list[list[str]], dict[str, str], set[str]]:
    from otonom_netlik import _YAN_TARIFI, yinelenen

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    return sahneler, {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}, yinelenen(sahneler)


def _olay_mi(x: str, ortak: set[str]) -> bool:
    return x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)


def once_gelen(metin: str) -> str:
    """"The general marches in and demands the tablet ... ||| He kneels and reads the signs. ... The scribe snores" (Hattuşa'daki kâtibin kızı, 1 Ocak): iki erkekten "he", bir önceki sahnede olandır."""
    from otonom_denetci import _insan, adindan_cinsi
    from otonom_kareler import _DISIL, _ERIL, KAMERA, _ad, canli_hayvan
    from otonom_edilgen import _tarifi_gelsin

    sahneler, yanlar, ortak = _filmi(metin)
    # "He sits against the hut wall ... She licks the last of the oil" (kar leoparı ve taşıyıcı, 2 Ocak): "she" denen hayvanın yanında "he" insandır
    if len(yanlar) == 1 and canli_hayvan(sahneler[0][0]) and _insan(tarif := next(iter(yanlar.values()))) == 1 and (c_ := adindan_cinsi(tarif)) in ("man", "boy", "woman", "girl"):
        ad, (o, oteki) = next(iter(yanlar)), ("He", r"she|her") if c_ in ("man", "boy") else ("She", r"he|his|him")
        olayi = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
        for c in sahneler if re.search(rf"\b(?:{oteki})\b", olayi, re.I) else ():
            ilk = next((n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)), None)
            if ilk is not None and re.match(rf"{o}\s+(?:\w+ly\s+)?[a-z]+s\b", c[ilk]) and not re.search(rf"\b{re.escape(ad)}\b", c[ilk], re.I):
                c[ilk] = f"{ad[0].upper()}{ad[1:]}{c[ilk][len(o):]}"
                if not any(f" character: {ad}," in x.lower() for x in c):
                    c.insert(ilk, f"Second character: {tarif}")
        return " ||| ".join(" ".join(c) for c in sahneler)
    if len(yanlar) != 2 or any(canli_hayvan(t) or _insan(t) != 1 for t in yanlar.values()) or _insan(sahneler[0][0]) != 1:
        return metin

    def cinsi(t: str) -> str:
        c = adindan_cinsi(t)
        return "E" if c in ("man", "boy") or _ERIL.search(t) and not _DISIL.search(t) else "D" if c in ("woman", "girl") or _DISIL.search(t) and not _ERIL.search(t) else ""

    cins = {cinsi(t) for t in yanlar.values()}
    if len(cins) != 1 or "" in cins or cinsi(sahneler[0][0]) == "":
        return metin
    # "He holds the compass out to the boy" (cami şantiyesindeki çocuk ve mimar, 2 Ocak): kahraman da erkek, ama cümlede adıyla karşısında duruyor
    kendisi = _ad(sahneler[0][0]) if cinsi(sahneler[0][0]) in cins else ""
    zamir, zamirle = "He" if cins == {"E"} else "She", ""
    for i, c in enumerate(sahneler[1:], 1):
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        once = " ".join(x for x in sahneler[i - 1] if _olay_mi(x, ortak))
        orada = [a for a in yanlar if re.search(rf"\bthe\s+(?:[a-z]+\s+)?{re.escape(a[4:])}\b", once, re.I)]          # "The old architect lifts a hand"
        # "The father pushes between them, lays his ear against the granite, and raises one hand. ||| He guides her to a spot" (Mısır'da taş ocağı, 219. tur): ikisi de oradaysa son işi yapan
        # "The burglar slides the door open. The grandson stands behind him. ||| He kneels, pulls down the cloth" (Kyoto, 1868): yalnız duran iş yapmış sayılmaz
        if len(orada) == 2 and (son := [x for x in sahneler[i - 1] if _olay_mi(x, ortak) and not KAMERA.search(x) and not re.match(r"The\s+(?:[a-z]+\s+){1,2}(?:stands|waits|watches|sits|lies|sleeps)\b", x)]):
            # "He jumps. The pianist forgets to play. ||| He pulls her into the light" (bale salonu): önceki sahnede de "he" denen öğrencidir
            orada = [zamirle] if zamirle in orada else [a for a in orada if re.match(rf"The\s+(?:[a-z]+\s+)?{re.escape(a[4:])}\b(?!['’])", son[-1], re.I)]
        ayni, zamirle = orada == [zamirle], ""
        # "The emperor's hand flies to his chest. ||| He laughs then, and unhooks it" (Prag'daki saat, 221. tur): sahneye yalnız çırağın tarifi yazılmıştı
        sonuncu = len(orada) == 1
        ikisi = sum(a in x.lower() for a in yanlar for x in c if x.startswith(("Second", "Third"))) == 2
        # "The grandfather holds his cane. ||| He moves his chess queen" (satranç salonu): sahneye yalnız rakibin tarifi yazılmışsa "he" odur; taş ocağında tarifi yazılan ustabaşı o sahnede ayrıca adıyla anılıyor
        yazili = [a for a in yanlar if any(x.startswith(("Second", "Third")) and a in x.lower() for x in c)]
        sonuncu = sonuncu and (ikisi or ayni and not yazili or len(yazili) == 1 and orada != yazili and any(re.search(rf"\bthe\s+(?:[a-z]+\s+)?{re.escape(yazili[0][4:])}\b", c[n], re.I) for n in olay[1:]))
        if olay and len(orada) == 1 and (ikisi or sonuncu) and re.match(rf"{zamir}\s+(?:\w+ly\s+)?[a-z]+s\b", c[olay[0]]) and not any(
                re.search(rf"\b{re.escape(a)}\b", c[olay[0]], re.I) for a in yanlar) and (not kendisi or re.search(rf"\bthe\s+{kendisi}\b(?!['’])", c[olay[0]], re.I)):
            c[olay[0]], zamirle = f"{orada[0][0].upper()}{orada[0][1:]}{c[olay[0]][len(zamir):]}", orada[0]
            if sonuncu:
                _tarifi_gelsin(c, orada[0], yanlar[orada[0]], ortak)
    return " ||| ".join(" ".join(c) for c in sahneler)


def kadraji_say(metin: str) -> str:
    """Kadraj cümlesi sahnedekilerden çok kişi saymasın: kızla generalin sahnesinde "all three whole in the frame" yazınca kareye tarifsiz bir üçüncü kişi giriyordu (Hattuşa, 1 Ocak)."""
    from otonom_denetci import _baskasi, _hayvan, _insan
    from otonom_kareler import _HAYVAN_ADI, KAMERA, _es_adiyla, cogul
    from otonom_edilgen import _kisileri

    sahneler, yanlar, ortak = _filmi(metin)
    bas = sahneler[0][0]
    # "She spreads her ears ... all three of them" (fil, yavrusu ve korucu, 2 Ocak): yavru o sahnede yoktu
    if not yanlar or cogul(bas) or any(cogul(t) for t in yanlar.values()) or len(sahneler) < 2 or not _insan(bas) and not _hayvan(bas) and not re.search(rf"\b(?:robot|{_ROBOT_ADI})\b", bas.split(",")[0], re.I):
        return metin
    vinc = {"crane"} if re.search(r"\b(?:wooden|tower|steel|dock|harbou?r|construction|treadwheel)\s+crane\b", metin, re.I) else set()          # su kemerindeki vinç turna sanılıyordu (245. tur)
    kisi_adi = [k[1] for k in _kisileri(sahneler, yanlar, ortak)]
    for c in sahneler:
        burada = [x for x in c if re.match(r"(?:Second|Third)\s+character:", x)]
        olay = " ".join(x for x in c if _olay_mi(x, ortak) and not KAMERA.search(x))
        # "The inspector drops the letter into his pocket and leaves. The printer slides down the press. The girl opens her other hand ... both of them whole" (1560'ta matbaa, 2 Ocak): ilk karede üçü de durur
        if len(burada) == 2 and len(kisi_adi) == 3 and all(re.search(rf"(?:^|[.!?]\s+)The\s+{re.escape(a)}\s+(?:\w+ly\s+)?[a-z]+s\b", olay, re.I) for a in kisi_adi):
            c[:] = [re.sub(r"\bboth(?:\s+of\s+them)?(?=\s+(?:\w+\s+)?(?:whole\s+)?in\s+(?:the\s+)?(?:frame|shot|view)\b)", "all three of them", x, flags=re.I) if KAMERA.search(x) and x not in ortak else x for x in c]
        bilinen = {*re.findall(r"[a-z]+", " ".join([bas, *burada]).lower())}
        olay = _es_adiyla(f"{bas} {olay}", burada[0].split(": ", 1)[1])[len(bas) + 1:] if len(burada) == 1 else olay          # "The soldier stops": general
        olay = re.sub(r"\b(?:the|both)\s+dancers\b", "both", olay, flags=re.I)          # "The dancers do not see him ... all three of them" (hemşire, hasta ve cerrah, 2 Ocak)
        if len(burada) != 1 or _baskasi(bas, olay, " ".join(burada)) or (_HAYVAN_ADI & {*re.findall(r"[a-z]+", olay.lower())}) - bilinen - vinc:
            continue
        # "The boy looks from one grown-up to the other ... all three of them whole in the frame" (doktor, baba ve oğlu, 2 Ocak): filmde tam üç kişi varsa eksik olan, o sahnede anılmayan üçüncüdür.
        # Kadraj cümlesi bütün sahnelerde aynıysa bir şey söylemez; giden ya da yalnız kalan varsa da eklenmez
        uclu = [x for x in c if KAMERA.search(x) and re.search(r"\b(?:all|the)\s+three(?:\s+of\s+them)?\s+(?:\w+\s+)?(?:whole\s+)?in\s+(?:the\s+)?(?:frame|shot|view)\b", x, re.I)]
        kalan = [a for a in yanlar if not burada[0].split(": ", 1)[1].lower().startswith(f"{a},")]
        if uclu and len(yanlar) == 2 and len(kalan) == 1 and uclu[0] not in ortak and not re.search(r"\b(?:alone|gone|left|leaves|away|disappear\w*|vanish\w*|without|misses|remembers|(?:nobody|no\s+one)\s+(?:is|comes|answers|waits|stands|sits|remains)|empty|dead|died|grave|photo\w*)\b", olay, re.I):
            c.insert(c.index(burada[0]) + 1, f"Third character: {yanlar[kalan[0]]}")
            continue
        if not _insan(bas):          # "It kneels and gives her the seed ... all three of them" (Ay'daki robot bahçıvan, 2 Ocak): kız eksikti
            continue
        c[:] = [re.sub(r"\b(?:all|the)\s+three(?:\s+of\s+them)?(?=\s+(?:\w+\s+)?(?:whole\s+)?in\s+(?:the\s+)?(?:frame|shot|view)\b)", "both of them", x, flags=re.I) if KAMERA.search(x) else x for x in c]
    return " ||| ".join(" ".join(c) for c in sahneler)


_YALNIZ_ONDA = (r"pike|spear|lance|halberd|sword|saber|sabre|rifle|musket|cane|staff|crook|whip|pipe|monocle|spectacles|glasses|hat|cap|helmet|turban|crown|fez|hood|veil|beard|mo?ustache|whiskers|braids?|ponytail|"
                r"earrings?|apron|cloak|cape|robe|vest|waistcoat|sash|shawl|scarf|lantern|drum|broom|toolbox|satchel|medals?|epaulettes")


_CALGILAR = ("lute", "violin", "fiddle", "cello", "guitar", "flute", "oud", "saz", "ney", "harp", "drum", "accordion", "trumpet", "lyre", "harmonica", "clarinet", "bagpipes", "shamisen", "erhu", "kora", "banjo", "mandolin")


def esyasindan_belli(metin: str) -> str:
    """"The soldier sniffs the pot, not the face. ||| He eats out of the spoon, closes his eyes, and lowers his pike" (kulübede saklanan prens, 2 Ocak): mızrağı olan askerdir, kaşığı prens yalıyor diye çiziliyordu.
    Sahneyi açan "he" ya da "she", tarifinde o eşyası yazan tek kişinin adıyla yazılır; kahramanın tarifinde varsa söz değişmez."""
    from otonom_edilgen import _kisileri
    from otonom_kareler import KAMERA

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(kisiler) < 2 or kisiler[0][0]:
        return metin
    for i, c in enumerate(sahneler[1:], 1):
        n = next((n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)), None)
        if n is None or not (m := re.match(r"(He|She)\s+(?=(?:\w+ly\s+)?[a-z]+s\b)", c[n])):
            continue
        cins, onun = ("E", "his") if m[1] == "He" else ("D", "her")
        esyalar = {y.lower() for y in re.findall(rf"\b{onun}\s+(?:own\s+)?(?:(?!(?:and|or|of|in|on)\b)[a-z]+\s+)?({_YALNIZ_ONDA})\b(?!['’-]|\s+(?:pocket|strap)\b)", c[n], re.I)}
        # "a blind monk, wearing a grey robe and carrying a lute ... ||| He sits down in the snow and plays" (1590, Japon kalesi, 223. tur): çalan, udu taşıyandır; kahraman oğlan çalıyor, keşiş sahneye hiç girmiyordu
        if re.search(r"\b(?:plays|strums|plucks|tunes)\b(?!\s+(?:with|chess|cards|dice|football|ball|a\s+game)\b)", c[n], re.I):
            esyalar |= {y for y in _CALGILAR if sum(bool(re.search(rf"\b{y}\b", k[3], re.I)) for k in kisiler) == 1 and not re.search(rf"\b(?!{y}\b)(?:{'|'.join(_CALGILAR)})\b", c[n], re.I)}
        # "a skinny man with a cloth over his mouth ... He kneels, pulls down the cloth, and drinks" (Kyoto'daki hırsız, 2 Ocak): torun da erkekti, diz çökenin kim olduğu yazmıyordu
        esyalar |= {y.lower() for y in re.findall(r"\b(?:pulls\s+(?:down|off|up)|lowers|lifts|takes\s+off|removes|unties)\s+the\s+(cloth|mask|hood|veil|scarf|bandana|goggles|blindfold|helmet)\b(?!\s+(?:from|of|over)\b)", c[n], re.I)}
        sahibi = [k for k in kisiler if esyalar and any(re.search(rf"\b{y}\b", k[3], re.I) for y in esyalar)]
        if len(sahibi) != 1 or not sahibi[0][0] or sahibi[0][2] != cins or sum(k[2] == cins for k in kisiler) < 2 or re.search(rf"\b{re.escape(sahibi[0][1].split()[-1])}\b", c[n], re.I):
            continue
        # "The boy gives her his cap. ||| He pulls his cap down": önceki sahnede el değiştiren eşya kimindir belli değil
        once = " ".join(x for d in sahneler[:i] for x in d if _olay_mi(x, ortak))
        if any(re.search(rf"\b(?:the|an?|his|her)\s+(?:[a-z]+\s+)?{y}\b", once, re.I) for y in esyalar) and not re.search(rf"\bthe\s+(?:[a-z]+\s+)?{re.escape(sahibi[0][1].split()[-1])}\b", " ".join(
                x for x in sahneler[i - 1] if _olay_mi(x, ortak)), re.I):
            continue
        a, ad = sahibi[0][0], sahibi[0][1]
        c[n] = f"The {ad} {c[n][m.end():]}"
        var = [z for z in c if re.match(r"(?:Second|Third)\s+character:", z)]
        if len(var) < 2 and not any(f" character: {a}," in z.lower() for z in var):
            c.insert(n, f"{'Third' if var else 'Second'} character: {yanlar[a]}")
    return " ||| ".join(" ".join(c) for c in sahneler)


# "it" sözünün hayvan değil eşya olduğunu gösteren iş: "turns it over and flicks the broken wheel"
_ELLE_ISLENEN = re.compile(r"\b(?:turns\s+it\s+(?:over|upside\s+down|inside\s+out|on\s+its\s+side)|(?:opens|unlocks|locks|unfolds|folds|unrolls|unzips|zips|screws|winds|repairs|fixes|mends|polishes|hammers|shakes|flips)\s+(it))\b", re.I)
_BITKI_PARCASI = r"branch|twig|leaf|root|trunk|bud|stem"


def gizlenen(metin: str) -> str:
    """"Under the floor somebody is trying very hard not to cough" (1944, fener mutfağında saklanan havacı, 236. tur): saklanan karede görünmez; tarifi o sahneye yazılınca subayın yanında, odanın ortasında çiziliyordu."""
    if not re.search(r"\b(?:Under|Behind|Below)\s+the\s+(?:floor|floorboards|stairs|bed|wall)\s+(?:somebody|someone)\b", metin):
        return metin
    sahneler, yanlar, ortak = _filmi(metin)
    for c in sahneler:
        n = next((n for n, x in enumerate(c) if re.match(r"(?:Under|Behind|Below)\s+the\s+(?:floor|floorboards|stairs|bed|wall)\s+(?:somebody|someone)\b", x)), None)
        if n is None or sum(_olay_mi(x, ortak) for x in c) < 3:
            continue
        olay = " ".join(x for m, x in enumerate(c) if m != n and _olay_mi(x, ortak))
        yok = [a for a in yanlar if not re.search(rf"\b{re.escape(a.split()[-1])}\b", olay, re.I) and any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(a)},", x, re.I) for x in c)]
        if len(yok) == 1:
            kalan = [x for m, x in enumerate(c) if m != n and not re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(yok[0])},", x, re.I)]
            c[:] = [re.sub(r"\b(?:all|the)\s+three(?:\s+of\s+them)?(?=\s+(?:\w+\s+)?(?:whole\s+)?in\s+(?:the\s+)?(?:frame|shot|view)\b)", "both of them", x, flags=re.I) for x in kalan]
    return " ||| ".join(" ".join(c) for c in sahneler)


def esyayi_ceviren(metin: str) -> str:
    """"The suitcase slips from her hand ... the donkey does not move. ||| The coppersmith catches it with one foot. He turns it over and flicks the broken wheel" (Mardin merdivenleri, 2 Ocak):
    tekeri kırık olan, önceki sahnede düşen bavuldur; "it" eşek sanılıp eşek ters çevriliyordu. "One branch is too proud. She wraps copper wire around it. ||| She bends it down": eğilen, çamın dalıdır."""
    from otonom_denetci import _insan
    from otonom_kareler import KAMERA, canli_hayvan
    from otonom_netlik import _adaylar

    sahneler, _, ortak = _filmi(metin)
    tarif = next((x for c in sahneler for x in c if x.startswith("Key object:")), "")
    if not (m := re.match(r"Key object:\s+(?:the|an?|his|her)\s+([^,.]+),\s*(.*)", tarif, re.I)) or canli_hayvan(re.sub(r"^Key object:\s+", "", tarif)):
        return metin
    ad, bas = m[1].strip(), m[1].split()[-1].lower()
    # tarifinde sıfatıyla yazan parçası: "with one broken wheel"
    ozgu = [re.escape(y.lower()) for y in re.findall(r"\b(?:with|and)\s+(?:an?|one|two|its)?\s*([a-z-]+\s+[a-z]+)(?=\s*[.,]|\s+(?:and|on|in|at)\b)", m[2], re.I)]
    adi = re.compile(rf"\b{re.escape(bas)}\b", re.I)
    onu = re.compile(r"(?<=[a-z]s\s)it\b(?!\s+(?:is|was|has|will|all|seems|looks)\b)")
    for i, c in enumerate(sahneler[1:], 1):
        burada = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        once = [x for x in sahneler[i - 1] if _olay_mi(x, ortak) and not KAMERA.search(x)]
        ilki = next((n for n in burada if onu.search(c[n])), None)
        if ilki is None or re.match(r"It\b", c[ilki]) or adi.search(re.sub(rf"\bof\s+the\s+{re.escape(ad)}\b", "", " ".join(c[n] for n in burada), flags=re.I)):          # "It turns it over and over": çeviren robottur
            continue
        bosta = lambda x: [y for y in _adaylar(x) if y != bas and not _insan(f"The {y}.") and re.search(rf"\b(?:the|an?|his|her|one)\s+(?:[\w-]+\s+){{0,2}}?{re.escape(y)}\b", x, re.I)]  # noqa: E731
        if any(bosta(c[n]) for n in burada if n < ilki) or bosta(re.sub(r"[a-z]+s\s+$", "", c[ilki][:onu.search(c[ilki]).start()])):
            continue
        yeni = ""
        if any(adi.search(x) for x in once) and not any(bosta(x) for x in once) and any(
                _ELLE_ISLENEN.search(c[n]) or ozgu and re.search(rf"\b(?:the|its)\s+(?:{'|'.join(ozgu)})\b", c[n], re.I) for n in burada):
            yeni = f"the {ad}"
        # "One branch is too proud. She wraps copper wire around it": bir önceki cümlenin "it"i o daldır
        elif len(once) > 1 and ilki == burada[0] and re.fullmatch(r"pine|bonsai|tree|sapling|plant|maple|juniper|olive|oak|rose|orchid|seedling|vine", bas) and re.search(r"\bit\b", once[-1]) and (
                dal := re.match(rf"(?:one|the|a|another)\s+((?:(?:last|first|lowest|highest|small|thin|dead|new)\s+)?(?:{_BITKI_PARCASI}))\b(?!['’])", once[-2], re.I)):
            yeni = f"the {dal[1].lower()} of the {ad}"
        if not yeni:
            continue
        c[ilki] = onu.sub(yeni, c[ilki], count=1)
        if yeni == f"the {ad}":          # ardından gelen "He turns it over" da eşeğe yazılmasın
            for n in (n for n in burada if n > ilki and (x := _ELLE_ISLENEN.search(c[n])) and not bosta(c[n][:x.start()])):
                c[n] = onu.sub(yeni, c[n], count=1)
        if tarif not in c:
            c.insert(burada[0], tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_ACEMI = r"novice|beginner|newbie|learner|little\s+(?:one|diver|swimmer)"


def adsiz_kalan(metin: str) -> str:
    """"The diver laughs. The octopus waves one arm. The novice whistles back ... all three in the frame" (Koreli dalgıç nine ve torunu, 1 Ocak): ikisi adıyla anılan üç kişilik sahnede kalan söz üçüncünündür."""
    from otonom_edilgen import _kisileri
    from otonom_kareler import _DISIL, _ERIL, _ad, canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    if len(yanlar) != 2 or any(not a.startswith("the ") for a in yanlar):
        return metin
    tarifler = " ".join([sahneler[0][0], *yanlar.values()])
    for c in sahneler:
        olay = " ".join(x for x in c if _olay_mi(x, ortak))
        if not re.search(r"\ball\s+three\b[^.]*\bframe\b", " ".join(c), re.I) or not re.search(rf"\bthe\s+(?:\w+\s+)?{re.escape(_ad(sahneler[0][0]))}\b", olay, re.I):
            continue
        # "It shoots between his legs ... He spins around twice" (Edinburgh'da tilki, 2 Ocak): "It" diye anılan hayvan kalan sayılmaz
        kalan = [a for a in yanlar if not re.search(rf"\b{re.escape(a.split()[-1])}\b", olay, re.I) and not (re.search(r"(?:^|[.!?]\s)It\b", olay) and canli_hayvan(yanlar[a]))]
        # "The young woman touches the crown of braids. The grandmother winks. The hairdresser leans on the wall" (Lagos'taki gelin, 1 Ocak)
        genci = kalan and len(kalan) == 1 and _yasi_kac(yanlar[kalan[0]]) <= 35 and ("woman|lady" if _DISIL.search(yanlar[kalan[0]]) else "man" if _ERIL.search(yanlar[kalan[0]]) else "")
        sozler = {m[0].lower(): m for m in (*(re.finditer(rf"\bthe\s+young\s+(?:{genci})\b(?!['’-])", olay, re.I) if genci else ()), *_TAKMASI.finditer(olay), *re.finditer(rf"\bthe\s+(?:{_ACEMI})\b(?!['’-])", olay, re.I)) if m[0].split()[-1].lower() in ("man", "woman", "lady") or not re.search(rf"\b{m[0].split()[-1]}s?\b", tarifler, re.I)}
        # "The monk swings the beam. The samurai throws his head back and laughs, and she climbs on his back" (1651'de samuray ve torunu, 2 Ocak): "she" adı hiç geçmeyen tek kızdır
        if len(kalan) == 1 and not sozler:
            cinsler = {k[0]: k[2] for k in _kisileri(sahneler, yanlar, ortak)}
            o = {"D": "she", "E": "he"}.get(cinsler.get(kalan[0], ""))
            # "The captain hangs the compass around her neck. The cook gives her the biggest spoon" (1715'te korsan, aşçı kadın ve kaçak kız, 2 Ocak): aşçının verdiği "her" aşçı olamaz, kalan kızdır
            onu = {"she": "her", "he": "him"}.get(o or "", "")
            veren = next((n for n, x in enumerate(c) if onu and _olay_mi(x, ortak) and any(g == cinsler[kalan[0]] and a and re.match(rf"{re.escape(a)}\s+(?:\w+ly\s+)?(?:gives|hands|shows|throws|offers|tells|hugs|lifts|kisses|pushes|pulls|helps|watches|follows)\s+{onu}\b(?!\s+(?:own|hands?|head|eyes|face|back|arms?|shoulders?|apron|skirt|sleeves?|cloak|coat|hat)\b)", x, re.I)
                                                                                                          for a, g in cinsler.items() if a != kalan[0])), None)
            if veren is not None:
                for n in range(veren + 1):
                    if n == veren:
                        c[n] = re.sub(rf"\b{onu}\b", kalan[0], c[n], count=1)
                    elif _olay_mi(c[n], ortak):
                        c[n] = re.sub(rf"\b((?:around|over|on|onto|into|to|at|beside|against)\s+){'(?:his)' if onu == 'him' else 'her'}\s+(?=(?:neck|shoulders?|head|hands?|palm|lap|back|arms)\b)", lambda m: f"{m[1]}{kalan[0]}'s ", c[n], count=1) \
                            if re.match(r"The\s", c[n]) and not any(g == cinsler[kalan[0]] and re.match(rf"{re.escape(a)}\b", c[n], re.I) for a, g in cinsler.items() if a and a != kalan[0]) else c[n]
                continue
            if o and all(g != cinsler[kalan[0]] for a, g in cinsler.items() if a != kalan[0]):
                n = next((n for n, x in enumerate(c) if _olay_mi(x, ortak) and re.search(rf"\b{o}\s+(?:\w+ly\s+)?[a-z]+s\b", x, re.I)), None)
                if n is not None:
                    c[n] = re.sub(rf"\b{o}\b(?=\s+(?:\w+ly\s+)?[a-z]+s\b)", lambda m: kalan[0] if m[0].islower() else f"The {kalan[0][4:]}", c[n], count=1, flags=re.I)
            continue
        if len(kalan) != 1 or len(sozler) != 1 or re.search(rf"\b(?:an?|another)\s+(?:[\w-]+\s+)?{next(iter(sozler)).split()[-1]}\b", olay if next(iter(sozler)).split()[-1] in ("man", "woman", "lady") else metin, re.I):
            continue
        soz = next(iter(sozler))
        for n, x in enumerate(c):
            c[n] = re.sub(rf"\b(the)\s+{re.escape(soz[4:])}\b", rf"\1 {kalan[0][4:]}", x, flags=re.I) if _olay_mi(x, ortak) else x
        if not any(x.lower().startswith((f"second character: {kalan[0]},", f"third character: {kalan[0]},")) for x in c):
            ilk = next(n for n, x in enumerate(c) if _olay_mi(x, ortak))
            c.insert(ilk, f"{'Third' if any(x.startswith('Second character:') for x in c) else 'Second'} character: {yanlar[kalan[0]]}")
    return " ||| ".join(" ".join(c) for c in sahneler)


_UCU_KADRAJDA = re.compile(r"\b(?:all|the)\s+three(?:\s+of\s+them)?\s+(?:\w+\s+)?(?:whole\s+)?in\s+(?:the\s+)?(?:frame|shot|view)\b", re.I)
_UCU_BIRDEN = re.compile(r"\b(?:all\s+three(?:\s+of\s+them)?|the\s+three\s+of\s+them)\b(?!\s+(?!(?:is|was|has)\b)[a-z]+(?:s|ren)\b)", re.I)


def ucu_birden(metin: str) -> str:
    """"All three hold their hands over their eyes and look up" (uçurtmacının torunu, dedesi ve nöbetçi, 1 Ocak): dedenin adı o sahnede geçmiyor, karede iki kişi kalıyordu. Üç kişilik filmde
    üçünü birden anan sahneye eksik olanın tarifi yazılır."""
    from otonom_denetci import _baskasi, _hayvan, _insan
    from otonom_kareler import KAMERA, cogul
    from otonom_netlik import _YAN_TARIFI

    sahneler, yanlar, ortak = _filmi(metin)
    # "It sneezes, turns around, and trots off ... all three of them whole in the frame" (arıcının ikizleri ve ayı, 2 Ocak): kahraman iki kişiyse üçüncüsü filmin tek yan kişisidir, kaçan ayı karede yoktu
    if len(yanlar) == 1 and len(sahneler) > 1 and cogul(sahneler[0][0]) == 2 and not cogul(tarif := next(iter(yanlar.values()))):
        for c in sahneler:
            olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
            if olay and not any(_YAN_TARIFI.match(x) for x in c) and any(_UCU_KADRAJDA.search(x) and not all(x in y for y in sahneler) for x in c) and not re.search(
                    r"\b(?:another|a|an|some)\s+(?:[\w-]+\s+){0,2}?(?:man|woman|boy|girl|child|stranger|guard|waiter|policeman)\b", " ".join(c[n] for n in olay), re.I):
                c.insert(olay[0], f"Second character: {tarif}")
        return " ||| ".join(" ".join(c) for c in sahneler)
    if len(yanlar) != 2 or cogul(sahneler[0][0]) or any(cogul(t) for t in yanlar.values()) or not (_insan(sahneler[0][0]) or _hayvan(sahneler[0][0])):
        return metin
    ikisi = [*yanlar.values(), " ".join(yanlar.values()), " ".join(reversed(yanlar.values()))]
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        var = [m[1].split(",")[0].lower() for x in c if (m := _YAN_TARIFI.match(x))]
        if not olay or len(var) == 2 or not any(_UCU_BIRDEN.search(c[n]) for n in olay) or any(          # "A nurse comes in. All three look up": üçüncü kişi hemşiredir
                all(_baskasi(sahneler[0][0], _UCU_BIRDEN.sub("The wind", c[n]), t) for t in ikisi) for n in olay):
            continue
        for a, t in yanlar.items():
            if a not in var:
                c.insert(olay[0], f"{'Third' if var else 'Second'} character: {t}")
                var.append(a)
    return " ||| ".join(" ".join(c) for c in sahneler)


_DISARIDAN = re.compile(r"\b(?:envoy|ambassador|messenger|courier|guards?|soldier|sentry|knight|officer|policeman|inspector|official|merchant|trader|stranger|customer|buyer|collector|tourist|travell?er|duke|prince|king|sultan|"
                        r"emperor|pharaoh|general|commander|governor|judge|thief|robber|bandit|smuggler|pirate|landlord|teacher|doctor|priest|monk)\b", re.I)
_KISA_GIYSI = r"coat|robe|caftan|kaftan|dress|skirt|skirts|cloak|cape|apron|gown|kimono|shawl|toga|tunic|cassock|raincoat|overcoat"
_ONARIR = re.compile(r"\b(?:sews|stitches)\b[^.]*\bbuttons?\b|\b(?:sews|stitches|patches|darns|closes|glues|mends|repairs|welds|solders|fixes)\b[^.]*\b(?:tear|hole|rip|crack|gap|halves|pieces|shards|fragments)\b|"
                     r"\b(?:fits|puts|screws|snaps|presses|sets|slides|glues|sews|attaches|hammers|pushes|tightens)\s+(?:the|a)\s+(?:missing|last|new|lost|broken)\s+"
                     r"(?:[\w-]+\s+)?(?:wheel|handle|piece|wing|arm|leg|ear|gear|spring|string|page|button|shard|tile|key)\b", re.I)
_YINE_BOZULUR = re.compile(r"\b(?:breaks|snaps|tears|cracks|rips|shatters|bursts|splits|comes\s+(?:off|loose|apart)|falls\s+(?:off|apart)|still\s+(?:broken|torn|missing))\b", re.I)


def onarimi_biten(metin: str) -> str:
    """"He sews the button on ... ||| He hangs the little suit on the window handle" (Balat'taki terzi, 1 Ocak): düğmesi dikilen takım son sahnede yine "with one missing button" diye çiziliyordu."""
    from otonom_kareler import _HASAR_EKI, KAMERA, onarilmis

    sahneler, _, ortak = _filmi(metin)
    tarifler = {x for c in sahneler for x in c if re.match(r"Key object:\s+(?:the|an?|his|her)\s+[^,.]+,", x, re.I)}
    if len(tarifler) != 1:
        return metin
    tarif = tarifler.pop()
    ad = re.match(r"Key object:\s+(?:the|an?|his|her)\s+([^,.]+),", tarif, re.I)[1].strip()
    olaylar = [[n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)] for c in sahneler]
    son = max((i for i, (c, o) in enumerate(zip(sahneler, olaylar)) if any(_ONARIR.search(c[n]) for n in o)), default=-1)
    if son < 0 or not _HASAR_EKI.search("," + tarif.split(",", 1)[1]) or any(_YINE_BOZULUR.search(c[n]) for c, o in zip(sahneler[son + 1:], olaylar[son + 1:]) for n in o):
        return metin
    for c, o in list(zip(sahneler, olaylar))[son + 1:]:
        anan = [n for n in o if re.search(rf"\b{re.escape(ad.split()[-1])}\b", c[n], re.I)]
        if anan and tarif in c and f"The {ad} is whole again." not in c and onarilmis(tarif, " ".join(c[n] for n in o)) == tarif:
            c.insert(anan[0] + 1, f"The {ad} is whole again.")
    return " ||| ".join(" ".join(c) for c in sahneler)


def _cinsi_zamirden(kisiler: list[tuple], yanlar: dict[str, str], olay: str) -> str:
    """Kahramanın cinsi: "A subway violinist of fifty-eight, unshaven" ve yanında iki kadın; filmdeki "he" ondan başkası olamaz (metroda keman çalan, 1 Ocak)."""
    if re.search(r"\b(?:\w*beard(?:ed)?|unshaven|stubble|mo?ustached?|goatee|sideburns)\b", kisiler[0][1], re.I):
        return "E"
    if len(kisiler) - 1 != len(yanlar):          # yanında hayvan varsa zamir onun da olabilir
        return ""
    olan = {z for z, k in (("E", r"he|his|him"), ("D", r"she|her|hers")) if re.search(rf"\b(?:{k})\b", olay, re.I) and all(y[2] and y[2] != z for y in kisiler[1:])}
    return olan.pop() if len(olan) == 1 else ""


# lakap: o lakabın söylendiği canlılar
_LAKAPLAR = (
    (r"feathered|winged", "bird|owl|eagle|hawk|falcon|crow|raven|magpie|parrot|macaw|cockatoo|sparrow|robin|duck|goose|swan|pelican|penguin|stork|heron|crane|flamingo|peacock|hen|rooster|chicken|turkey|pigeon|dove|seagull|gull|"
                         "woodpecker|hummingbird|toucan|puffin|shoebill|quetzal|ostrich|emu|canary|finch|swallow|vulture|kingfisher|hoopoe|nightingale"),
    (r"spiny|prickly|spiky|thorny", "hedgehog|porcupine|echidna"), (r"blind|short-sighted|near-sighted|nearsighted|shortsighted|velvety", "mole"), (r"long-eared|floppy-eared|big-eared", "rabbit|hare|bunny|donkey|fennec|jackrabbit"),
    (r"bushy-tailed", "fox|squirrel|chipmunk|raccoon"), (r"shelled|hard-shelled|armou?red", "turtle|tortoise|snail|armadillo|crab"),
    (r"long-nosed|long-trunked", "elephant|anteater|tapir"), (r"long-necked", "giraffe|swan|ostrich|goose|llama"),
    (r"striped", "zebra|tiger|badger|skunk|chipmunk|raccoon"), (r"woolly|curly", "sheep|lamb|ram|alpaca|llama"), (r"horned", "goat|ram|bull|ibex|deer|stag|moose|reindeer|rhino|rhinoceros"),
    # "The winged thief takes one, the furry one takes the other" (balıkçının martısı ve kedisi, 2 Ocak)
    (r"furry|four-legged|whiskered", "dog|puppy|hound|husky|cat|kitten|tabby|fox|wolf|bear|cub|rabbit|hare|bunny|squirrel|mouse|rat|hamster|monkey|raccoon|otter|beaver|badger|weasel|ferret|lynx|marmot|seal|lion|tiger|leopard"),
    (r"slithering|legless", "snake|viper|cobra|python|adder|boa"))
_LAKAP_ADI = r"lady|gentleman|friend|fellow|one|guy|companion|neighbou?r|creature|animal|hero|rascal|ball|trio\s+member|thief|bandit|guest|visitor|beast"
# "The ship of the desert breathes softly against his cheek" (göçebe ve devesi, 2 Ocak)
_DEYIMLI = ((r"ship\s+of\s+the\s+desert", "camel|dromedary"), (r"king\s+of\s+(?:the\s+)?(?:jungle|beasts|savannah?|animals)", "lion"), (r"king\s+of\s+the\s+(?:skies|sky)", "eagle|hawk|falcon|condor"))
_ROBOT_ADI = r"(?:ro)?bot|android|droid|automaton|machine|drone|rover"


_BEDENI = (r"trunk|snout|muzzle|paws?|claws?|talons?|beak|tail|wings?|neck|nose|tongue|mouth|ears?|hoof|hooves|horns?|antlers|head|back|flanks?|mane|fins?|tentacles?|jaws|teeth|fangs|eyes?")


_USTU_RESIMLI = r"vase|bowl|plate|tile|jar|jug|cup|teapot|dish|fan|screen|scroll|carpet|rug|tapestry|shield|flag|banner|kimono|quilt|blanket|box|chest|map|coin|kite|mural|canvas|painting"


_YAPILDIGI = r"plastic|leather|silk|canvas|velvet|wool|linen|burlap|copper|brass|bronze|iron|steel|gold|silver|glass|marble|clay|porcelain|rubber|tin|paper|cardboard|parchment"
_MADEN_YAPAR = (r"sags|gleams|shines|glints|glitters|glistens|tears|rips|creaks|cracks|bends|folds|flaps|billows|glows|stretches|splits|wobbles|trembles|shimmers|softens|hardens|cools|warms|melts|slips|slides|"
                r"rolls|unrolls|buckles|crumples|flutters|strains|sways|swings")
_DILIMLENIR = r"(?:[\w-]+\s+)*(?:cheese(?:\s+wheel)?|bread|loaf|cake|pie|melon|watermelon|pizza|pastry|baklava|lemon|orange|salami|ham|pumpkin)"
# ibresi ve camı olan ölçü aleti; iğnesi adıyla yazılmazsa dikiş iğnesi, camı bardak çizilir
_IBRELI = r"barometer|compass|gauge|thermometer|speedometer|altimeter|clock|watch|stopwatch|metronome|seismograph|sundial|voltmeter|scales?"
_AGACTAN = r"wooden|wood|spruce|oak|walnut|maple|pine|cherry|cedar|birch|mahogany|rosewood|olive|beech|ebony|teak"
_RENGIYLE = r"white|red|blue|yellow|green|purple|orange|pink"
_ISIRILAN = (r"dumpling|bun|bread|loaf|cake|cookie|biscuit|pie|pastry|croissant|sandwich|burger|pizza|taco|cupcake|muffin|doughnut|donut|bagel|pretzel|baklava|apple|pear|peach|plum|persimmon|fig|apricot|orange|"
             r"mango|tomato|strawberry|watermelon|melon|chocolate|cheese|kebab|sausage|noodles|roll|pancake|waffle|tart|macaron|onion|pepper")
_DIKILEN = (r"umbrella|parasol|sail|tent|kite|flag|banner|quilt|blanket|coat|jacket|dress|bag|backpack|glove|boot|shoe|hat|parachute|balloon|costume|puppet|bear|doll|rabbit|ball|curtain|saddle|kimono|cloak|robe|"
            r"caftan|sack|cushion|pillow|wing|canopy|awning")
_KUTULAR = r"box|chest|trunk|suitcase|case|basket|bag|sack|jar|crate|drawer|envelope|locket|casket|coffin|package|parcel|tin|barrel|egg|safe|satchel|backpack|purse|wallet|urn|pouch"


_SAAT = r"clock|watch|stopwatch|timepiece|chronometer|pocketwatch|wristwatch|cuckoo\s+clock"


def saatin_kolu(metin: str) -> str:
    """"She empties her pocket onto the counter: a bent hand", "All around him, a hundred hands point to different hours" (saatçi dede, 2 Ocak): akreple yelkovandır, karede tezgâhın üstünde kopuk bir el
    ve duvarda insan elleri çiziliyordu."""
    if not re.search(r"\bhands?\b", metin, re.I) or not re.search(rf"\b(?:{_SAAT})s?\b", metin, re.I):
        return metin
    tur = "watch" if (e := re.search(rf"Key object:\s+the\s+[^,]*?\b({_SAAT})\b", metin, re.I)) and "watch" in e[1].lower() else "clock"
    sahneler, _, ortak = _filmi(metin)
    tarif = next((x for c in sahneler for x in c if e and x.startswith(e[0].split(",")[0])), "")
    for c in sahneler:
        once = list(c)
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            # "a hundred hands point to different hours", "all the hands stop at once"
            x = re.sub(r"\b((?:an?\s+|two\s+|three\s+)?(?:hundred|thousand|dozen)s?(?:\s+of)?|dozens\s+of|countless|all\s+the)\s+hands(?=\s+(?:all\s+|suddenly\s+|slowly\s+)?(?:point|spin|tick|stop|freeze|turn|sweep|whirl|jump|race)\b)", r"\1 clock hands", x, flags=re.I)
            x = re.sub(r"\b(the)\s+hands(?=\s+(?:suddenly\s+|slowly\s+)?(?:point\s+to|spin|tick|sweep|whirl)\b)", rf"\1 {tur} hands", x, flags=re.I)
            # "He winds the crown, and the second hand jumps forward" (saatçi, 2 Ocak): "the second watch hand" ikinci bir kol diye okunuyordu
            x = re.sub(r"\b(the)\s+second\s+hand\b(?!['’-]|\s+(?:of|reaches|grips|holds|rests|clutches|grabs|shakes|trembles|lies\s+in)\b)", rf"\1 thin second hand of the {tur}", x, flags=re.I)
            # "a bent hand, no longer than an eyelash"
            x = re.sub(r"\b(an?|the|one|another|its)\s+(bent|broken|missing|minute|hour|steel|brass|snapped|loose|rusty)\s+hand\b(?!['’-]|\s+(?:reaches|grips|holds|rests|clutches|grabs|shakes|trembles|lies\s+in)\b)", rf"\1 \2 {tur} hand", x, flags=re.I)
            # "He fits the hand with a trembling pair of tweezers"
            x = re.sub(r"\b(fits|sets|seats|replaces|adjusts|straightens|aligns|mounts|attaches|glues|screws\s+in|polishes)\s+the\s+hand\b(?!['’-]|\s+of\b)", rf"\1 the {tur} hand", x, flags=re.I)
            c[n] = re.sub(r"^((?:\w+ly,\s+)?)(The)\s+hand(?=\s+(?:ticks|jumps|clicks|sweeps|quivers|jerks|spins|stops|moves|slides|slips)\b)", rf"\1\2 {tur} hand", x)
        if c != once and tarif and tarif not in c and any(f"{tur} hand" in y and y != x for x, y in zip(once, c)):
            c.insert(next(k for k, x in enumerate(c) if _olay_mi(x, ortak)), tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


def _adsiz_esya(sahneler: list[list[str]], ortak: set[str], tarif: str, ad: str) -> None:
    """"The bird teeters on his fingertips" (ana eşyası beyaz güvercin olan güvercinci), "Her thumb presses the new amber eye into place" (oyuncak ayının gözünü diken kadın),
    "He pipes a thick white line along the crack" (bir önceki sahnede duvarı çatlayan zencefilli ev), "The blue plastic sags" (yunusu taşıyan branda), "Inside lies a nest of dry straw" (kuyudan çıkan
    demir kutu), "yanks the cord from the boy's neck" (ucunda pirinç anahtar, 2 Ocak): ana eşya sahnede adıyla geçmeyince tarifi de gelmiyordu; kuş başka bir kuş, göz kadının gözü olur."""
    from otonom_kareler import _KUS_ADI, KAMERA, canli_hayvan

    bas = ad.split()[-1].lower()
    olaylar = [[n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)] for c in sahneler]
    olayi = " ".join(sahneler[k][n] for k, o in enumerate(olaylar) for n in o)
    yanlar = " ".join({x for c in sahneler for x in c if re.match(r"(?:Second|Third)\s+character:", x, re.I)})
    oyuncak = re.search(r"\b(?:teddy|toy|stuffed|plush|doll|puppet|marionette|figurine|nutcracker)\b", tarif, re.I)
    calgi = re.fullmatch(r"violin|viola|cello|fiddle|guitar|lute|oud|harp|mandolin|banjo|double\s+bass", bas)          # "He taps the seam with one knuckle": yapıştırılan kemandır
    turu = "" if oyuncak else "bird" if {bas, f"{bas}s", bas.rstrip("s")} & _KUS_ADI else "animal|creature" if canli_hayvan(re.sub(r"Key object:\s+", "", tarif)) else ""
    tek_hayvan = turu and not canli_hayvan(sahneler[0][0]) and not any(canli_hayvan(y) for y in re.findall(r"character:\s+([^.]*)", yanlar)) and not re.search(
        rf"\b(?:an?|another|two|other|every|each)\s+(?:[\w-]+\s+)?(?:{turu})\b|\b(?:birds|animals|creatures)\b", f"{olayi} {sahneler[0][1] if len(sahneler[0]) > 1 else ''}", re.I)
    dunya = f"{yanlar} {sahneler[0][0]} {' '.join(ortak)}".replace(tarif, "")
    maden = re.search(rf"\b(?:([a-z]+)\s+)?({_YAPILDIGI})\s+(?:[a-z]+\s+)?{re.escape(bas)}\b", tarif.split(",", 1)[1], re.I)
    maden = maden if maden and not re.search(rf"\b{maden[2]}\b", dunya, re.I) else None
    aski = m[1] if (m := re.search(r"\bon\s+(?:an?|its)\s+(?:[\w-]+\s+){0,3}?(cord|chain|ribbon|string|strap|leash)\b", tarif, re.I)) and not re.search(rf"\b{m[1]}", dunya, re.I) else ""
    bagi = m[1] if (m := re.search(r"\b(?:tied|bound|wrapped|fastened|held\s+shut)\s+(?:up\s+)?with\s+(?:an?\s+)?(?:[\w-]+\s+){0,2}?(string|ribbon|rope|twine|cord|strap)\b", tarif, re.I)) and not re.search(rf"\b{m[1]}", dunya, re.I) else ""
    kisa = m[1] if (m := re.fullmatch(r"[a-z]{3,}(watch|pot|book|boat|brush|chair|ball|box|bag|case|stick|bell|cart|drum|board|coat|knife|stone|basket|lamp|plane|sword|guitar)", bas)) and not re.search(rf"\b{m[1]}", dunya, re.I) else ""
    desen = m[1].lower() if (m := re.search(r"\b(?:(?:painted|decorated|embroidered|printed|engraved|carved|stitched|inlaid)\s+with\s+(?:an?|the)\s+(?:[\w-]+\s+){0,2}?|with\s+an?\s+(?:half-|hand-)?(?:carved|engraved|painted|embroidered|etched|stitched|finished)\s+(?:(?:red|blue|green|gold|golden|silver|black|white|yellow|small|tiny)\s+)?)"
                                                r"([a-z]+)\b(?=\s*[,.]|\s+(?:in|on|and)\b)", tarif, re.I)) and not re.search(
        rf"\b{m[1]}", dunya, re.I) else ""
    izi = m[1].lower() if (m := re.search(r"\bwith\s+(?:an?|one)\s+(?:[\w-]+\s+){0,2}?(knot|dent|notch|crack|chip|scratch|hole)\b", tarif, re.I)) and not re.search(rf"\b{m[1]}|\b(?:rope|string|ribbon|wall|ice|ceiling|ground)s?\b", dunya, re.I) else ""
    # "a brass gear with one missing tooth ... She presses it into the gap" (saat kulesinin ustası, 2 Ocak): boşluk duvarda değil dişlidedir
    if not izi and re.search(r"\b(?:missing|broken|lost)\s+(?:[\w-]+\s+)?(?:tooth|teeth|piece|tile|plank|stone|button|corner)\b", tarif, re.I) and not re.search(r"\bgaps?\b", dunya, re.I):
        izi = "gap"
    sargi = re.search(r"\b(?:wrapped|rolled|bundled|tied)\s+(?:up\s+)?in\s+(?:an?\s+)?(?:(?:old|thick|soft|dirty)\s+)?(?:([a-z]+)\s+)?(?:cloth|silk|linen|paper|canvas|blanket|burlap|leather|wool|velvet)\b", tarif, re.I) if not re.search(
        r"\b(?:bundles?|packages?|parcels?)\b", dunya, re.I) else None
    yuzu = re.search(r"\bwith\s+(?:an?|the)\s+(?:[a-z]+\s+)?([a-z]+)['’]s\s+(head|face|portrait|profile)\b", tarif, re.I)
    insanca = re.fullmatch(r"marionette|puppet|doll|nutcracker|mannequin|figurine|statue|statuette", bas)
    # "a round copper tray with a half-finished star pattern ... a dent breaks the last point of the star" (bakırcı, 2 Ocak)
    if not desen and (m := re.search(r"\b(?:with|in)\s+an?\s+(?:[\w-]+\s+){0,2}?([a-z]+)\s+(?:pattern|design|motif)\b", tarif, re.I)) and re.fullmatch(
            r"star|moon|sun|flower|rose|tulip|leaf|vine|crane|bird|peacock|fish|dragon|lion|deer|heart|wave|snowflake|feather|butterfly|horse|tree", m[1], re.I) and not re.search(rf"\b{m[1]}", dunya, re.I):
        desen = m[1].lower()
    # "She rolls it into a snail. ||| The two snails come out of the oven" (fırıncı ve kızı, 2 Ocak): fırından canlı salyangoz değil hamurdan salyangoz çıkar
    sekil = "-"
    if re.fullmatch(r"dough|clay|marzipan|wax|snow", bas) and (m := re.search(r"\b(?:rolls?|shapes?|forms?|mou?lds?|twists?|kneads?|presses|turns?|pinches|squeezes)\s+(?:it|his|hers|them|the\s+[a-z]+)\s+into\s+an?\s+(?:(?:little|small|tiny|fat|round|"
                                                            r"clumsy|crooked)\s+)?([a-z]+)\b", olayi, re.I)) and canli_hayvan(f"a {m[1]}") and not re.search(rf"\b{m[1]}s?\b", dunya, re.I):
        sekil = m[1]
        for c, o in zip(sahneler, olaylar):
            for n in o:
                c[n] = re.sub(rf"(?<!{bas} )\b({m[1]}s?)\b(?!['’-])", rf"{bas} \1", c[n], flags=re.I)
    for no, c in enumerate(sahneler):
        onceki = " ".join(x for x in sahneler[no - 1] if _olay_mi(x, ortak) and x != tarif) if no else ""
        adli, degisti = any(re.search(rf"\b{re.escape(bas)}\b(?!\s+{sekil})", c[n], re.I) for n in olaylar[no]), False
        for n in olaylar[no]:
            x = c[n]
            if insanca and no and not adli and tarif in sahneler[no - 1] and (y := re.sub(
                    r"\b(the\s+(?:(?:little|tiny|small|left|right|wooden|loose|broken|painted)\s+)?(?:wrist|hand|arm|leg|head|foot|knee|elbow|shoulder|neck|chest|face|mouth|jaw))\b(?!\s+of\b|['’-])", rf"\1 of the {ad}", x, count=1, flags=re.I)) != x:
                x, adli = y, True          # "He bores a tiny hole in the wrist" (kuklacı, 2 Ocak): kendi bileğini değil
            if tek_hayvan:
                x = re.sub(rf"\b(the)\s+(?:(?:little|small|tiny|frightened|poor|trembling|startled|injured|wounded)\s+)?(?:{turu})\b(?!['’]s\s+(?:nest|cage)|\s+(?:cage|feeder|house)|-)", rf"\1 {bas if adli else ad}", x, flags=re.I)
            # "He drives his fist into the heavy bag ... dust bursts from the leather" (boksör, 2 Ocak): deri torbanındır, çivide asılı eldivenin değil
            elif maden and not adli and not (maden[2].lower() == "leather" and re.search(r"\b(?:bag|saddle|belt|sofa|couch|armchair|chair|jacket|boots?|ball|seat|reins|whip|drum|book)\b", x, re.I)) and not re.search(r"\b(?:scissors|shears|cuts?|cutting|snips?|weaves?|forges?|pours?)\b", x, re.I) and re.search(kalip := rf"\b(the)\s+((?:{maden[1] or 'old'}\s+)?{maden[2]})\b(?=\s+(?:{_MADEN_YAPAR})\b|\s*[,.;])", x, re.I):
                x = re.sub(kalip, rf"\1 \2 {bas}", x, count=1, flags=re.I)
            elif maden and not adli and re.search(kalip := rf"\b(the\s+{maden[2]}\s+(?:rim|edge|side|lip|handle|surface|base|lid|spout|frame|hilt|hinge|clasp))\b(?!['’-]|\s+of\b)", x, re.I):          # "off the bronze rim" (çan dökümcüsü, 2 Ocak)
                x = re.sub(kalip, rf"\1 of the {ad}", x, count=1, flags=re.I)
            elif no and not adli and tarif not in c and tarif in sahneler[no - 1] and (m := re.match(r"The\s+(leather|wood|canvas|cloth|silk|metal|brass|iron|paper|felt|clay|wool)\s+(?=(?:\w+ly\s+)?(?:closes|gives|creaks|groans|bends|splits|softens|"
                                                                                                    r"shines|gleams|tears|stretches|yields|darkens|cracks)\b)", x)) and re.search(rf"\b(?:{m[1]}|{'wooden' if m[1] == 'wood' else m[1]})\b", tarif, re.I):
                x = f"The {m[1]} of the {ad} {x[m.end():]}"          # "The leather closes like a mouth" (saraç, 2 Ocak): duvarda asılı kayışlar değil, dikilen eyer
            elif kisa and not adli and re.search(rf"\bthe\s+{kisa}\b(?!['’-])", x, re.I):          # "The coach clicks the watch" (kronometre)
                x = re.sub(rf"\b(the)\s+{kisa}\b(?!['’-])", rf"\1 {bas}", x, count=1, flags=re.I)
            elif desen and not adli and re.search(kalip := rf"\b(the\s+(?:[a-z]+\s+)?{desen})\b(?!['’-]|\s+on\b)", x, re.I):          # "hides her smile behind the painted crane" (yelpaze)
                x = re.sub(kalip, rf"\1 on the {ad}", x, count=1, flags=re.I)
            elif izi and not adli and re.search(kalip := rf"\b(the\s+(?:[a-z]+\s+)?{izi})\b(?!\s+(?:of|in|on)\b|['’-])", x, re.I):          # "stops at the knot" (kayıkçının kalası, 2 Ocak): ip düğümü değil ağacın budağı
                x = re.sub(kalip, rf"\1 in the {ad}", x, count=1, flags=re.I)
            elif re.fullmatch(_IBRELI, bas) and not re.search(r"\bneedles?\b|\bdial\b", dunya, re.I) and not adli and re.search(
                    kalip := r"\b(the\s+(?:needle|dial|pointer))\b(?!\s+of\b|['’-])", x, re.I) or re.fullmatch(_IBRELI, bas) and not adli and re.search(
                    kalip := r"\b((?:taps|knocks\s+on|wipes|strokes)\s+the\s+glass)\b(?!\s+of\b|['’-])", x, re.I):          # "She taps the glass, and the needle drops" (fenercinin barometresi, 2 Ocak)
                x = re.sub(kalip, rf"\1 of the {ad}", x, count=1, flags=re.I)
            elif re.fullmatch(r"violin|viola|fiddle", bas) and re.search(kalip := r"\b(tucks|settles|sets|places|lifts|raises)\s+it(?=\s+(?:beneath|under|to)\s+(?:his|her|the)\s+(?:chin|jaw|shoulder)\b)", x, re.I):
                x = re.sub(kalip, rf"\1 the {ad}", x, count=1, flags=re.I)
            elif re.search(kalip := r"^((?:He|She|They|The\s+[a-z]+(?:\s+[a-z]+)?)\s+(?:turns|flips))\s+it(?=\s+(?:upside\s+down|inside\s+out)\b)", x) and n == olaylar[no][0] and (tarif in c or no and tarif in sahneler[no - 1]):
                x = re.sub(kalip, rf"\1 the {ad}", x, count=1)          # "She turns it upside down and pushes it into the puddle" (kirpi ve şemsiye, 2 Ocak): suya itilen kirpi sanılıyordu
            elif no and not adli and tarif not in c and re.search(kalip := r"\b(the\s+(?:[a-z]+\s+)?bundle)\b(?!\s+(?:of|with)\b|['’-])", x, re.I) and not re.search(r"\bbundle", dunya, re.I) and re.search(
                    rf"\b(?:wraps|winds|ties|folds|rolls|bundles)\b[^.]*\b{re.escape(bas)}\b", onceki, re.I):
                x = re.sub(kalip, rf"\1 with the {ad}", x, count=1, flags=re.I)          # "winds the string around the letter" … "holds the bundle over the candle" (keman teli ustası, 2 Ocak)
            elif re.search(r"\b(?:scroll|paper|page|parchment|canvas|letter|painting|manuscript|book|map|drawing|plate|tile)\b", tarif, re.I) and (m := re.search(
                    r"\b(?:turns|makes|changes|transforms)\s+the\s+(blot|stain|smudge|scribble|line|drop|spot|splash|scratch)\s+into\s+(an?)\s+([a-z]+)\b", x, re.I)) and canli_hayvan(f"a {m[3]}"):
                x = f"{x[:m.end(1)]}{'' if adli else f' on the {ad}'} into a painted {m[3]}{x[m.end():]}"          # "He turns the blot into a bird with three strokes" (hattat, 2 Ocak): masada canlı kuş çiziliyordu
            elif no and not adli and tarif not in c and re.fullmatch(r"dough|loaf|bread|cake|pie|pastry|clay|cheese|chocolate|simit|bun", bas) and re.search(
                    kalip := r"\b((?:tears|breaks|pinches|cuts|pulls|twists)\s+off\s+(?:an?|the|one|another)\s+(?:[a-z]+\s+)?(?:piece|lump|bit|corner|chunk|pinch))\b(?!\s+of\b)", x, re.I):
                x = re.sub(kalip, rf"\1 of the {ad}", x, count=1, flags=re.I)          # "He tears off a small piece and puts it in her palm" (fırıncı ve kızı, 2 Ocak)
            elif no and not adli and tarif not in c and tarif in sahneler[no - 1] and re.fullmatch(r"\w*tomato|apple|pear|peach|plum|cherry|strawberry|orange|lemon|fig|pomegranate|olive|apricot|pepper|pumpkin|melon|mushroom|berry|grape|\w*flower|"
                                                            r"rose|tulip|daisy|poppy|lily|orchid|bluebell|bud", bas) and re.search(kalip := r"^((?:He|She|The\s+[a-z]+(?:\s+[a-z]+)?)\s+(?:\w+ly\s+)?(?:picks|plucks))\s+it\b(?!\s+(?:up|apart|open|clean)\b)", x):
                x = re.sub(kalip, rf"\1 the {ad}", x, count=1)          # "He picks it with two fingers instead" (yörüngedeki domates, 2 Ocak): koparılan makas sanılıyordu
            elif no and not adli and tarif not in c and re.fullmatch(r"dough|loaf|bread", bas) and re.search(kalip := r"\b((?:scores|cuts|slashes|carves)\s+(?:an?|the|one|two|three)\s+(?:[a-z]+\s+)?(?:cross|line|slash|leaf|pattern|star|cuts?|lines|slashes))\b(?!\s+(?:on|in|into|across)\b)", x, re.I):
                x = re.sub(kalip, rf"\1 into the {ad}", x, count=1, flags=re.I)          # "He scores a cross with a razor blade" (fırıncı, 2 Ocak): neyi çizdiği yazmıyordu
            elif no and not adli and tarif not in c and re.search(r"\b(?:paper|letter|page|newspaper|drawing|note|map|photograph|envelope)\b", tarif, re.I) and (m := re.search(
                    rf"\b(?:folds|turns|makes)\b[^.]*\b(?:{re.escape(bas)}|it)\b[^.]*\b(?:into|to)\s+an?\s+(?:(?:paper|little|small|tiny|neat|sharp)\s+)*(plane|airplane|aeroplane|boat|ship|crane|bird|hat|star|dart|flower|butterfly)\b",
                    onceki, re.I)) and not re.search(rf"\b{m[1]}", dunya, re.I):
                x = re.sub(r"\b(lets|throws|launches|sends|tosses|releases|holds|drops|sets|places|puts|floats|lifts|raises)\s+(?:it|the\s+(?:paper|plane|boat|crane|bird|hat|star|dart|flower|butterfly|ship))\b(?!['’-])", rf"\1 the paper {m[1]}", x, count=1, flags=re.I)
            elif no and not adli and tarif not in c and (m := re.search(r"\b(the)\s+([a-z]+(?:ed|en|ken))\s+one\b", x, re.I)) and re.search(rf"\b{m[2]}\b", tarif, re.I):
                x = f"{x[:m.start()]}{m[1]} {m[2]} {bas}{x[m.end():]}"          # "She picks out the carved one" (mumcu, 2 Ocak): oyma güllü mumun tarifi sahnede yoktu
            elif re.search(r"\b(?:paper|letter|page|newspaper|drawing|note|map|photograph|envelope)\b", tarif, re.I) and re.search(kalip := rf"\b((?:folds|turns|makes)\b[^.]*\b(?:{re.escape(bas)}|it)\b[^.]*\b(?:into|to)\s+an?\s+(?:(?:little|small|tiny|neat|sharp)\s+)*)(plane|airplane|aeroplane|boat|ship|crane|bird)\b", x, re.I):
                x = re.sub(kalip, r"\1paper \2", x, count=1, flags=re.I)          # "turns it into a plane": gerçek uçak değil
            elif calgi and re.search(kalip := r"\bagainst\s+the\s+belly\b(?!\s+of\b)", x, re.I):          # "one ear against the belly": kemanın göğsü, adamın karnı değil
                x = re.sub(kalip, f"against the front of the {ad}", x, count=1, flags=re.I)
            elif no and not adli and tarif not in c and re.search(rf"\b(?:{_AGACTAN})\b", tarif, re.I) and not re.search(r"\b(?:wheat|rice|corn|barley|mill|barn|granary|field|plough|plow|oats|rye|harvest)", dunya, re.I) and re.search(
                    kalip := r"\b(the\s+grain)\b(?!\s+of\b|['’-])", x, re.I):          # "a ridge where the grain has lifted" (ağacın damarı, buğday değil)
                x = re.sub(kalip, rf"\1 of the {ad}", x, count=1, flags=re.I)
            elif no and not adli and tarif not in c and (m := re.search(rf"\b((?:across|onto|into|over|against|down)\s+the\s+({_RENGIYLE}))(?=\s*[,.;]|\s+and\b)", x, re.I)) and re.search(rf"\b{m[2]}\b", tarif.split(" with ")[0], re.I):
                x = f"{x[:m.end(1)]} {ad}{x[m.end(1):]}"          # "Red explodes across the white" (ressamın boş tuvali)
            elif not adli and tarif not in c and re.fullmatch(_ISIRILAN, bas) and re.search(kalip := r"^((?:He|She|The\s+[a-z]+(?:\s+[a-z]+)?)\s+bites)(?=\s*[,.]|\s+and\b)", x):          # "She bites. Broth squirts …"
                x = re.sub(kalip, rf"\1 into the {ad}", x, count=1)
            elif not adli and tarif not in c and re.fullmatch(_DILIMLENIR, ad) and re.search(kalip := r"\b((?:an?|the|one|another)\s+(?:(?:thin|thick|small|tiny|last|first|big)\s+)?(?:slice|wedge))\b(?!\s+of\b)", x, re.I):
                x = re.sub(kalip, rf"\1 of the {ad}", x, count=1, flags=re.I)
            elif not adli and tarif not in c and (m := re.match(r"Something\s+([a-z]+)\s+(glints|gleams|glitters|shines|sparkles|winks|twinkles|flashes|pokes\s+out|sticks\s+out)\s+(?=(?:beneath|under|in|from|between|out\s+of)\s+the\b)", x)) and re.search(
                    rf"\b{m[1]}\b", tarif.split(" with ")[0], re.I):          # "Something silver glints beneath the sand" (gömülü lamba)
                x = f"The {ad} {m[2]} half buried {x[m.end():]}"
            elif no and not adli and tarif not in c and re.fullmatch(_DIKILEN, bas) and re.match(r"The\s+(?:new\s+|tiny\s+|neat\s+)?stitches\s+[a-z]+\b(?!\s+of\b)", x) and re.search(
                    r"\b(?:torn|ripped|rip|tear|split|seam|hole)\b", " ".join(sahneler[no - 1]), re.I) and not re.search(rf"\b(?:{_DIKILEN})s?\b", x, re.I):          # "The stitches climb toward the tip" (şemsiye tamircisi, 2 Ocak)
                x = re.sub(r"^(The\s+(?:[a-z]+\s+)?stitches)\b", rf"\1 on the {ad}", x)
            elif not no and not adli and tarif not in c and re.fullmatch(_KUTULAR, bas) and re.match(r"The\s+lid\s+[a-z]+s\b", x):          # "The lid flips open, and the cat springs out" (hasır sepet)
                x = f"The lid of the {ad}{x[7:]}"
            elif not adli and tarif not in c and re.search(rf"\b(?:{_AGACTAN}|metal|steel|iron|brass|bronze|copper|silver)\b", tarif, re.I) and (m := re.search(r"\b(?:close|closes|tighten|tightens|lock|locks)\s+(?:around|on)\s+(cold|smooth|rough|hard|warm)\s+(wood|metal|steel|iron|brass|bronze|copper|silver)\b(?!\s+[a-z]+\b(?<!and)(?<!in)(?<!on))", x, re.I)):
                x = f"{x[:m.start(1)]}the {m[1]} {m[2]} of the {ad}{x[m.end():]}"          # "His fingers close around cold wood" (kolideki müzik kutusu, 2 Ocak)
            elif no and not adli and tarif not in c and re.fullmatch(r"umbrella|parasol|hat|box|bucket|basket|bathtub|shoe|boot|suitcase|drawer|helmet|pot", bas) and not re.search(r"\b(?:boat|ship|raft|harbou?r|pier|dock|market)s?\b", dunya, re.I) and not re.search(
                    r"\b(?:an?|one|another|two|wooden|fishing|rowing|sail\w*)\s+(?:boat|ship|raft)\b", olayi, re.I) and re.search(
                    kalip := r"\b(the)\s+(?:(?:little|small|tiny|strange|makeshift)\s+)?(?:[a-z]+\s+)?(?:boat|ship|raft)\b(?!['’-])", x, re.I) and re.search(r"\b(?:floats?|puddle|water|pond|stream|upside\s+down)\b", olayi, re.I):
                x = re.sub(kalip, rf"\1 floating {ad}", x, count=1, flags=re.I)          # "The little red boat spins slowly" (ters çevrilmiş kırmızı şemsiye, 2 Ocak)
            elif aski and not no and not adli and tarif not in c:
                x = re.sub(rf"\bthe\s+{aski}\b(?!['’-])", f"the {ad} on its {aski}", x, count=1)
            elif bagi and not adli and re.search(kalip := rf"\b((?:unties|cuts|undoes|loosens|snaps|pulls|tugs|unknots|snips|unwinds)\s+(?:at\s+)?the\s+{bagi})\b(?!\s+of\b|['’-])", x, re.I):          # "She unties the string. … Inside are two sandwiches" (iple bağlı bavul, 2 Ocak)
                x = re.sub(kalip, rf"\1 of the {ad}", x, count=1, flags=re.I)
            elif not no and not adli and tarif not in c and re.fullmatch(r"book|diary|notebook|journal|album|atlas|ledger|manuscript|bible|codex|sketchbook", bas) and re.search(kalip := r"\b(the\s+(?:[a-z]+\s+)?(?:cover|spine|binding))\b(?!\s+of\b|['’-])", x, re.I):
                x = re.sub(kalip, rf"\1 of the {ad}", x, count=1, flags=re.I)          # "She eases a blade under the burnt cover" (ciltçi, 2 Ocak)
            elif not adli and tarif not in c and re.fullmatch(r"caber|pole|log|beam|plank|oar|ladder|mast|trunk|pipe|canoe|boat", bas) and re.search(kalip := r"\b((?:under|lifts|raises|grips|grabs|holds|takes|by|drops)\s+the\s+(?:(?:other|far|thick|thin|heavy|loose|free|near)\s+)?end)\b(?!\s+of\b|['’-])", x, re.I):
                x = re.sub(kalip, rf"\1 of the {ad}", x, count=1, flags=re.I)          # "slides her fingers under the end, and stands" (tomruk atan kız, 2 Ocak)
            elif not adli and tarif not in c and re.search(r"\b(?:broken|split|snapped|cut|torn|cracked)\s+(?:in|into)\s+(?:two|half|halves)\b", tarif, re.I) and re.search(kalip := r"\b((?:the\s+(?:two\s+)?|both\s+|two\s+)(?:halves|pieces))\b(?!\s+of\b|['’-])", x, re.I):
                x = re.sub(kalip, rf"\1 of the {ad}", x, count=1, flags=re.I)          # "drops the two halves onto the anvil" (kırık kılıç, 2 Ocak)
            elif no and not adli and tarif not in c and any(tarif in y for y in sahneler[:no]) and re.fullmatch(_KUTULAR, bas):
                x = re.sub(r"^(Inside|Within)(?=\s+(?:lies?|sits?|rests?|waits?|sleeps?|gleams?|glows?|glitters?|nestles?|is|are|there\s+(?:is|are|lies))\b|,\s)", rf"\1 the {ad}", x)
            elif no and not adli and tarif not in c and re.fullmatch(_USTU_RESIMLI, bas) and re.search(kalip := r"\b(the\s+(?:[a-z]+\s+)?(?:stain|spot|smudge|blot|smear))\b(?!\s+(?:of|on|in|from)\b|['’-])", x, re.I) and re.search(
                    r"\b(?:drop|stain|spot|smudge|blot|smear)\b", onceki, re.I):          # "She stares at the stain" (fincan boyayan kız, 2 Ocak)
                x = re.sub(kalip, rf"\1 on the {ad}", x, count=1, flags=re.I)
            elif sargi and not adli and re.search(kalip := rf"\bthe\s+(?:(?:{sargi[1] or 'little'}|small|little|round)\s+)?(?:bundle|package|parcel)\b(?!['’-]|\s+of\b)", x, re.I):          # "the yellow bundle slides to the edge" (sarı beze sarılı davul, 2 Ocak)
                x = re.sub(kalip, f"the wrapped {ad}", x, count=1, flags=re.I)
            elif not adli and tarif not in c and re.fullmatch(_NOTA_VEREN, bas) and re.match(r"The\s+(?:(?:long|low|deep|first|single|clear|high|last)\s+)?note\s+[a-z]+s\b", x) and not re.search(rf"\b(?:{_NOTA_VEREN})s?\b", dunya, re.I):
                x = re.sub(r"\bnote\b", f"note of the {ad}", x, count=1)          # "The note shakes the gulls off the roof" (Viking kızı, 2 Ocak): ses boynuzdan çıkar
            elif yuzu and re.match(rf"An?\s+{yuzu[1]}\s+(?:looks|stares|smiles|gazes|glares|frowns)\b", x, re.I):          # "An emperor looks back at her" (Roma sikkesi, 2 Ocak): sahneye imparator girmez
                x = re.sub(r"^An?\s+([a-z]+)", rf"The \1's {yuzu[2]} on the {ad}", x, count=1, flags=re.I)
            elif (oyuncak or calgi) and no and not adli and tarif not in c and tarif in sahneler[no - 1]:
                x = re.sub(rf"\b(the\s+(?:[a-z]+\s+){{0,2}}?(?:{'seam|split|soundboard' if calgi else 'eyes?|ear|paw|snout|stuffing|seam'}))\b(?!\s+of\b|['’-])", rf"\1 of the {ad}", x, count=1, flags=re.I)
            elif no and not adli and tarif not in c and tarif in sahneler[no - 1] and re.search(
                    rf"\b(?:the\s+(?:[\w-]+\s+)?{re.escape(bas)}|one\s+(?:wall|side|corner|edge|arm|leg|wing|wheel|panel|half))\s+(?:cracks|splits)\b", onceki, re.I):
                x = re.sub(r"\b(the\s+(?:[a-z]+\s+)?(?:crack|split))\b(?!\s+(?:of|in)\b|['’-])", rf"\1 in the {ad}", x, count=1, flags=re.I)
            if x != c[n]:
                c[n], adli, degisti = x, True, True
        if degisti and tarif not in c:
            c.insert(olaylar[no][0], tarif)


def esya_iziyle(metin: str) -> str:
    """"The red roof glows" (bebek evi ustası, 1 Ocak): ana eşyanın tarifinde yazan parça, eşyanın anılmadığı sahnede onun karede olduğunu söyler; tarifi yoktu, kiremitli bir ev çizilebilirdi."""
    from otonom_kareler import _HAYVAN_ADI, _KUS_ADI, _YARATIKLAR

    sahneler, _, ortak = _filmi(metin)
    tarifler = {x for c in sahneler for x in c if re.match(r"Key object:\s+the\s+[^,.]+,", x, re.I)}
    if len(tarifler) != 1 or len(sahneler) < 2:
        return metin
    tarif = tarifler.pop()
    ad = re.match(r"Key object:\s+the\s+([^,.]+),", tarif, re.I)[1].strip()
    _adsiz_esya(sahneler, ortak, tarif, ad)
    izi = re.search(r"\bwith\s+([^.]*)", tarif.split(",", 1)[1])
    baska = " ".join({x for c in sahneler for x in c if x != tarif and (x in ortak or re.match(r"(?:Second|Third)\s+character:", x))} | {sahneler[0][0]})
    parcalar = [(a, b) for a, b in re.findall(r"\b([a-z-]{3,})\s+([a-z-]{3,})(?=\s*(?:,|\.|$)|\s+(?:and|in|on|at|of)\b)", izi[1] if izi else "") if a not in ("the", "and", "with", "its", "one", "two", "inside") and not re.fullmatch(
        r"stamp|key|ribbon|string|cord|rope|tag|label|seal|bag|cloth|flower|feather|note|page|pages|leaves|strap|chain|button|stitches|stopper|lid", b) and not re.search(
        rf"\b{b}s?\b", baska, re.I)]
    # "The little thief drops the red handle on a ledge" ("a wide paintbrush with a red wooden handle", fener boyacısı, 1 Ocak)
    parcalar += [(y, b) for a, b in parcalar for y in re.findall(rf"\b([a-z]{{3,}})\s+{re.escape(a)}\s+{re.escape(b)}\b", izi[1]) if y not in ("the", "and", "with", "its", "one", "two")]
    # "The painter draws the last claw of the dragon" ("a tall white vase with a blue dragon", 1 Ocak): ejderha vazonun üstündedir
    if re.fullmatch(_USTU_RESIMLI, ad.split()[-1], re.I):
        for b in dict.fromkeys(b for _, b in parcalar if b in _HAYVAN_ADI | _YARATIKLAR | _KUS_ADI or re.fullmatch(r"roses?|tulips?|flowers?|dragon|phoenix|carp", b)):
            olayi = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
            for c in sahneler if not re.search(rf"\b(?:an?|another|real|living|two)\s+(?:[\w-]+\s+)?{b}s?\b", olayi, re.I) else ():
                for n, x in enumerate(c):
                    if _olay_mi(x, ortak) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", x, re.I) and (yeni := re.sub(rf"\b(the\s+(?:[a-z]+\s+)?{b})\b(?!\s+of\b|['’-])", rf"\1 on the {ad}", x, count=1, flags=re.I)) != x:
                        c[n] = yeni
                        c[:] = c if tarif in c else [*c[:(j := next(j for j, z in enumerate(c) if _olay_mi(z, ortak)))], tarif, *c[j:]]
                        break
    # "draws it along the crack in one slow stroke" ("a small terracotta vase with a thin jagged crack", çömlekçi, 2 Ocak): altınla doldurulan çatlak vazonundur, sahnede vazo yoktu
    for b in ("crack", "dent", "scratch"):
        if re.search(rf"\b{b}\b", izi[1] if izi else "") and not re.search(rf"\b{b}", baska, re.I) and not re.search(rf"\b(?:an?|another)\s+(?:[\w-]+\s+){{0,2}}?{b}\b", " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak)), re.I):
            for c in sahneler:
                if tarif not in c and not any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", x, re.I) for x in c if _olay_mi(x, ortak)) and (n := next((n for n, x in enumerate(c) if _olay_mi(x, ortak) and re.search(
                        rf"\bthe\s+(?:[a-z]+\s+)?{b}\b(?!\s+(?:of|in\s+(?:the|his|her|an?))\b|['’-])", x, re.I)), None)) is not None:
                    c[n] = re.sub(rf"\b(the\s+(?:[a-z]+\s+)?{b})\b", rf"\1 in the {ad.split()[-1]}", c[n], count=1, flags=re.I)
                    c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), tarif)
    for c in sahneler:
        if tarif in c or not parcalar or any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", x, re.I) for x in c if _olay_mi(x, ortak)):
            continue
        for n, x in enumerate(c):
            if _olay_mi(x, ortak) and (yeni := re.sub(rf"\b(the\s+(?:{'|'.join(f'{a}[ ]{b}' for a, b in parcalar)}))\b(?!\s+of\b|['’-])", rf"\1 of the {ad}", x, count=1, flags=re.I)) != x:
                c[n] = yeni
                c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), tarif)
                break
    return " ||| ".join(" ".join(c) for c in sahneler)


_OMZA_KONAN = re.compile(r"(?:The|His|Her)\s+(?P<kim>(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:(?:puts|lays|rests|places|sets|claps|drops|throws|slings|wraps|lowers|keeps|leans)\s+(?:an?|one|his|her|both)\s+(?:[\w-]+,?\s+){0,3}?"
                     r"(?:hands?|palm|arms?)\s+(?:\w+ly\s+)?(?:on|around|over|across|onto)|squeezes|pats|grips|claps)\s+(?P<onun>his|her)\s+(?=(?:(?:left|right|small|thin|narrow|broad)\s+)?(?:shoulders?|back)\b)|"
                     r"(?:The|His|Her)\s+(?P<kim2>(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:ruffles|tousles|strokes|pats)\s+(?P<onun2>his|her)\s+(?=(?:hair|head)\b)|"
                     # "The shipwright grabs his ankle" (tersanedeki çocuk, 2 Ocak): usta kendi bileğini tutmaz
                     r"(?:The|His|Her)\s+(?P<kim3>(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:grabs|catches|seizes|yanks|snatches|takes|tugs(?:\s+at)?)\s+(?P<onun3>his|her)\s+(?=(?:(?:left|right|thin|small|free)\s+)?(?:ankle|wrist|sleeve|elbow|hand)\b)|"
                     # "The old man feels his face, the brow, the cheek" (kör aşık ve asker, 2 Ocak)
                     r"(?:The|His|Her)\s+(?P<kim4>(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:feels|cups|kisses|slaps)\s+(?P<onun4>his|her)\s+(?=(?:(?:left|right|wet|small|cold|warm|burning)\s+)?(?:face|cheeks?|forehead|brow|hand)\b(?!\s+(?:in|with)\s+(?:his|her|both)\b))")


_KARSIYA_VERIR = re.compile(r"The\s+(?P<yapan>(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?(?:[a-z]+s\b[^.]*?\s)??(?:holds|gives|hands|offers|passes|brings|shows|throws|pushes|carries|lifts|reads|sings|runs|walks|turns|bows|nods|waves|smiles)\b[^.]*?\s(?:to|at|for|toward|towards|before|behind|beside|after)\s+"
                        r"(?P<ona>him|her)(?=\s*[.,;]|\s+(?:and|with|while|as)\b)")
_ALAN_ICER = re.compile(r"(?P<o>He|She)\s+(?:\w+ly\s+)?(?:drinks|takes|tastes|sips|eats|bites|reads|accepts|weighs|unwraps|hits|beats|strikes|taps|plays|squeezes|shakes|sniffs|tries)\b")


def ona_veren(metin: str) -> str:
    """"The big man catches him by the belt. ||| The boy fills the horn with rain and holds it up to him. He drinks it empty and wipes his beard" (Viking gemisindeki çocuk ve dümenci, 2 Ocak): içen dümencidir,
    son sahnede adı geçmeyince kareye çizilmiyor, sakal çocuğa kalıyordu. Yapanla aynı cinsten tek kişi kalıyorsa ve bir önceki sahnede de varsa adı yazılır."""
    from otonom_edilgen import _kisileri

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(kisiler) < 2:
        return metin
    for i, c in enumerate(sahneler):
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        once = " ".join(x for x in sahneler[i - 1] if _olay_mi(x, ortak)) if i else ""
        for sira, n in enumerate(olay):
            if not (m := _KARSIYA_VERIR.match(c[n])):
                continue
            yapan, cins = [k for k in kisiler if k[1].lower().split()[-1] == m["yapan"].lower().split()[-1]], "E" if m["ona"] == "him" else "D"
            oteki = [k for k in kisiler if k not in yapan and k[2] in ("", cins)]
            if len(yapan) != 1 or yapan[0][2] != cins or len(oteki) != 1 or not oteki[0][2] or re.search(rf"\b{re.escape(oteki[0][1].split()[-1])}\b", c[n], re.I):
                continue
            a, ad = oteki[0][0], oteki[0][1]
            sonraki = olay[sira + 1] if sira + 1 < len(olay) else None
            if not re.search(rf"\b{re.escape(ad.split()[-1])}\b", " ".join([once, *(c[k] for k in olay[:sira])]), re.I):
                continue
            c[n] = f"{c[n][:m.start('ona')]}the {ad}{c[n][m.end('ona'):]}"
            if sonraki is not None and (z := _ALAN_ICER.match(c[sonraki])) and (z["o"] == "He") == (cins == "E"):
                c[sonraki] = f"The {ad}{c[sonraki][z.end('o'):]}"
            var = [z for z in c if re.match(r"(?:Second|Third)\s+character:", z)]
            if a and len(var) < 2 and not any(f" character: {a}," in z.lower() for z in var):
                c.insert(olay[0], f"{'Third' if var else 'Second'} character: {yanlar[a]}")
            break
    return " ||| ".join(" ".join(c) for c in sahneler)


def _zamir_kimin(c: list[str], once: list[int], kisiler: list, zamir: str):
    """"The boy lifts the frame. He reaches to pluck it out. The master catches his wrist" (Kyoto'da kâğıtçı, 217. tur): "He" ile süren işin sahibi, ondan önce adıyla anılandır. Bulunmazsa None."""
    zamir, gecti = "He" if zamir.lower() in ("his", "he", "him") else "She", False
    for n in reversed(once):
        if re.match(rf"{zamir}\b", c[n]):
            gecti = True
            continue
        kim = [k for k in kisiler if re.match(rf"The\s+(?:[\w-]+\s+)?{re.escape(k[1].split()[-1])}\b(?!['’-])", c[n], re.I)]
        return kim[0] if gecti and len(kim) == 1 else None
    return next((k for k in kisiler if gecti and not k[0]), None)


def omzu_kimin(metin: str) -> str:
    """"The bishop hands the mallet back to the boy. The mason rests a heavy palm on his shoulder" (katedralde çırak, usta ve piskopos, 2 Ocak): "his" kimin olduğu belli değildi, yerel çizimde usta iki kez çıktı,
    biri elini uzatıyor öteki omzuna dokunuluyordu. Aynı cinsten iki kişi varken omzuna el konanın adı yazılır: bir önceki cümlede son anılan, o da yoksa kahraman."""
    from otonom_edilgen import _kisileri

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(kisiler) < 2:
        return metin
    for c in sahneler:
        burada = [k for k in kisiler if not k[0] or any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(k[0])}\b", x, re.I) for x in c)]
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        for once, n in zip([None, *olay], olay):
            if not (m := _OMZA_KONAN.match(c[n])):
                continue
            kim, grup = (m["kim"] or m["kim2"] or m["kim3"] or m["kim4"]).lower().split()[-1], next(g for g in ("onun", "onun2", "onun3", "onun4") if m[g])
            yapan = [k for k in burada if k[1].lower().split()[-1] == kim]
            cins = "E" if m[grup] == "his" else "D"
            oteki = [k for k in burada if k not in yapan and k[2] == cins]
            if len(yapan) != 1 or not oteki or yapan[0][2] != cins and len(oteki) < 2:
                continue
            yeri = {k[1]: max((z.start() for z in re.finditer(rf"\b{re.escape(k[1].split()[-1])}\b", c[once], re.I)), default=-1) if once is not None else -1 for k in oteki}
            son = max(oteki, key=lambda k: (yeri[k[1]], not k[0]))
            if grup in ("onun3", "onun4") and len(oteki) > 1 and max(yeri.values()) < 0 and not (son := _zamir_kimin(c, [y for y in olay if y < n], oteki, m[grup])):
                continue                                                                          # "The ruler picks up the stick. The daughter grabs his sleeve": hangisi olduğu belli değil
            # "The old man presses his forehead to the window. His granddaughter tugs his sleeve" (İskoçya'da köprü, 256. tur): "the man" ikinci bir adam oluyordu
            adi = sifatli[0] if once is not None and (sifatli := re.search(rf"\b(?:old|young|elderly|little)\s+{re.escape(son[1])}\b", c[once], re.I)) else son[1]
            c[n] = f"{c[n][:m.start(grup)]}the {adi}'s{c[n][m.end(grup):]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def arada_kalan_zamir(metin: str) -> str:
    """"The soldier blinks and looks at the nurse's muddy face. She winds the crank again. He holds out his hand" (1916'da sahra hastanesi, 217. tur): kahraman kadın, sahnede doktorla asker var; araya kadının işi girince
    "He" ikisinden herhangi biri olabiliyordu. Öteki cinsten en az iki kişi varken, son adıyla anılan işi yapanın adı yazılır."""
    from otonom_edilgen import _kisileri

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(kisiler) < 3 or kisiler[0][0] or kisiler[0][2] not in ("E", "D"):
        return metin
    onun, oteki, cins = ("She", "He", "E") if kisiler[0][2] == "D" else ("He", "She", "D")
    for c in sahneler:
        burada = [k for k in kisiler if k[2] == cins and any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(k[0])}\b", x, re.I) for x in c)]
        if len(burada) < 2:
            continue
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        for i, n in enumerate(olay[2:], 2):
            if not re.match(rf"{oteki}\b", c[n]) or not re.match(rf"{onun}\b", c[olay[i - 1]]) or re.search(rf"\b(?:{'|'.join(re.escape(k[1].split()[-1]) for k in burada)})\b", c[olay[i - 1]], re.I):
                continue
            kim = [k for k in burada if re.match(rf"The\s+(?:[\w-]+\s+)?{re.escape(k[1].split()[-1])}\b(?!['’-])", c[olay[i - 2]], re.I)]
            if len(kim) == 1 and not re.search(rf"\b{re.escape(kim[0][1].split()[-1])}\b", c[n], re.I):
                c[n] = f"The {kim[0][1]}{c[n][len(oteki):]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_KAPAKLI_ESYA = r"wardrobe|closet|cupboard|refrigerator|fridge|locker|oven|stove|furnace|cage"
_KAPI_ISI = r"is\s+(?:still\s+|half\s+)?(?:open|ajar|closed|shut)|stands|creaks|opens|swings|flies|slams|bursts|groans|squeaks|closes|shakes|rattles|trembles"


def hangi_kapi(metin: str) -> str:
    """"The beam stops at the wardrobe. The door is open a hand's width. ||| The door creaks" (çatı katındaki çocuk, 219. tur): odanın kapısı değil dolabın kapısıdır."""
    sahneler, yanlar, ortak = _filmi(metin)
    dunya = " ".join([*(x for x in sahneler[0] if x in ortak), *yanlar.values()])
    if re.search(r"\b(?:doors?|doorway|gate|hatch)\b", dunya, re.I):
        return metin
    dolap = ""
    for c in sahneler:
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            if dolap and (m := re.match(rf"The\s+door(?=\s+(?:\w+ly\s+)?(?:{_KAPI_ISI})\b)", x)):
                c[n] = f"The {dolap} door{x[m.end():]}"
            elif re.search(r"\b(?:the|a|his|her)\s+(?:[a-z]+\s+)?(?:door|doorway|gate)\b", x, re.I):
                dolap = ""
            elif bulunan := re.findall(rf"\bthe\s+(?:[a-z]+\s+)?({_KAPAKLI_ESYA})\b(?!\s+door)", x, re.I):
                dolap = bulunan[-1].lower()
    return " ||| ".join(" ".join(c) for c in sahneler)


_SAPKA = r"turban|hat|crown|helmet|cap|wig|tiara|headdress|fez|bonnet"


def yanlis_kafa(metin: str) -> str:
    """"The trunk fishes the turban out of the water and sets it back on the wrong head. ||| The emperor looks at the boy under the huge wet turban" (Babür sarayı, 219. tur): kimin başı olduğu sonraki sahnede yazar."""
    sahneler, _, ortak = _filmi(metin)
    for i, c in enumerate(sahneler):
        for n, x in enumerate(c):
            if _olay_mi(x, ortak) and re.search(r"\bon\s+the\s+wrong\s+head\b", x, re.I):
                sonra = " ".join(y for d in sahneler[i:i + 2] for y in d if _olay_mi(y, ortak) and y is not x)
                if m := re.search(rf"\bthe\s+([a-z]+)(?:\s+under|['’]s\s+eyes\s+under|,?\s+(?:now\s+)?(?:in|wearing))\s+(?:the|his|her)\s+(?:[a-z]+,?\s+){{0,3}}(?:{_SAPKA})\b", sonra, re.I):
                    c[n] = re.sub(r"\bon\s+the\s+wrong\s+head\b", f"on the {m[1]}'s head", x, flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


def kabaran_hamur(metin: str) -> str:
    """"Behind him the bowl begins to swell. A soft white belly creeps over the rim ... He wakes with his arm stuck up to the elbow" (uyuyakalan fırıncı, 219. tur): kabaran hamurun adı yazılmayınca kareye
    göbek çiziliyordu; un bulutu da gökteki bulut değildir."""
    sahneler, _, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    if not re.search(r"\b(?:dough|batter)$", ad):
        return metin
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        once = " ".join(c[n] for n in olay)
        for n in olay:
            x = re.sub(r"\b(a|the)\s+((?:(?:soft|white|pale|sticky|puffy|big|huge|round|slow|smooth)\s+){1,3})(?:belly|blob|mass|tongue|bulge|bubble|hill|mound|thing)(?=\s+(?:\w+ly\s+)?(?:creeps|crawls|swells|rises|spills|"
                       r"oozes|pours|bulges|climbs|slides|grows|flows|drips|hangs)\b)", lambda m: f"{'The' if m[1][0].isupper() else 'the'} {m[2]}{ad}", c[n], flags=re.I)
            x = re.sub(r"(?<!\bin\s)\bthe\s+(bowl|tub|trough|bucket|basin|pan|tin)(?=\s+(?:\w+ly\s+)?(?:begins\s+to\s+swell|starts\s+to\s+swell|swells|bulges))", lambda m: f"{'The' if m[0][0].isupper() else 'the'} {ad} in the {m[1]}", x, flags=re.I)
            x = re.sub(r"\b(stuck\s+(?:\w+ly\s+)?(?:up\s+to|to)\s+the\s+(?:elbows?|wrists?|shoulders?))\b(?!\s+in\b)", rf"\1 in the {ad}", x, flags=re.I)
            x = re.sub(r"\b(a\s+(?:small\s+|big\s+|huge\s+)?(?:white\s+)?(?:cloud|puff))(?=\s+(?:rises|puffs|explodes|flies|bursts|goes\s+up|billows|hangs|settles|covers|hits)\b)", r"\1 of flour", x, flags=re.I)
            x = re.sub(r"\band\s+both\s+of\s+them\s+(land|fall|tumble|roll|crash)(?=\s+(?:on|onto|to|off)\s+the\b)([^.;]*)", lambda m: f"and he {m[1]}s{m[2]} with the {ad}", x) if re.search(r"\bHe\b", x) else re.sub(
                r"\band\s+both\s+of\s+them\s+(land|fall|tumble|roll|crash)(?=\s+(?:on|onto|to|off)\s+the\b)([^.;]*)", lambda m: f"and she {m[1]}s{m[2]} with the {ad}", x) if re.search(r"\bShe\b", x) else x
            c[n] = re.sub(r"\b((?:tears|pulls|pinches|cuts|breaks|rips)\s+off\s+a\s+(?:small\s+|little\s+|big\s+)?(?:piece|lump|bit|chunk|handful))\b(?!\s+of\b)", rf"\1 of the {ad}", x, flags=re.I)
        if re.search(rf"\bthe\s+(?:[a-z]+\s+){{0,3}}{re.escape(ad)}\b", simdi := " ".join(c[n] for n in olay), re.I) and simdi != once and tarif not in c:
            c.insert(olay[0], tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_DUSEN_ISI = r"falls|slides|slips|drops|flutters|floats|tumbles|rolls|sails|pokes|sticks|peeks"
_PARCA_SOZU = r"strip|scrap|slip|sheet|piece|stack|bundle|coil|lump|lock|sliver|shard|block"


def dusen_sey(metin: str) -> str:
    """"Something falls out and sails under the desk ... ||| It is a pressed violet and a strip of paper ... ||| She lays the strip next to another one" (kütüphaneci, 219. tur): düşenin ne olduğu sonraki sahnede yazıyordu,
    ilk karede belirsiz bir şey çiziliyordu. "It is a" cümlesinde de kimse yoktu: kahraman onu elinde tutar. Yarım kalan ad ("the strip") da tamamlanır."""
    from otonom_denetci import _INSANLAR, _MESLEK, _insan, adindan_cinsi
    from otonom_kareler import _HAYVAN_ADI, KAMERA
    from otonom_netlik import _CEBE_GIREN

    sahneler, _, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    onun = {"man": "He", "boy": "He", "woman": "She", "girl": "She"}.get(adindan_cinsi(sahneler[0][0]) or "", "") if _insan(sahneler[0][0]) == 1 else ""
    olaylar = [[n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)] for c in sahneler]
    for i, (c, o) in enumerate(zip(sahneler, olaylar)):
        for k, n in enumerate(o):
            # "Something green shines between two fingers" (Tenoçtitlan'da yeşim boncuk, 228. tur): rengi tutan küçük ana eşyadır
            if not i and ad and tarif not in c and (m := re.match(r"Something\s+([a-z]+)\s+(?=(?:shines|gleams|glitters|glows|glints|sparkles)\b(?!\s+(?:beneath|under)\b))", c[n])) and re.search(rf"\b{m[1]}\b", tarif, re.I) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", " ".join(c[y] for y in o), re.I):
                c[n] = f"The {ad} {c[n][m.end():]}"
                c.insert(o[0], tarif)
                break
            m = re.match(rf"Something\s+(?:(?:small|flat|light|thin|heavy|hard|white|shiny|round)\s+)?(?=(?:\w+ly\s+)?(?:{_DUSEN_ISI})\b)", c[n])
            if not m:
                continue
            sira = [(c, y) for y in o[k + 1:]] + ([(sahneler[i + 1], olaylar[i + 1][0])] if i + 1 < len(sahneler) and olaylar[i + 1] else [])
            bu = next(((d, y, z) for d, y in sira if (z := re.match(r"(?:It\s+is|It['’]s)\s+(an?\s+(?:[a-z-]+\s+){0,3}?([a-z]+)(?:\s+of\s+[a-z]+)?)(?=\s+and\s+an?\s|,|\.)", d[y]))), None)
            if bu and onun and bu[2][2] not in _HAYVAN_ADI and not re.fullmatch(rf"{_INSANLAR}|(?:{_MESLEK})", bu[2][2], re.I):
                d, y, z = bu
                c[n], d[y] = f"{z[1][0].upper()}{z[1][1:]} {c[n][m.end():]}", f"{onun} holds {d[y][z.start(1):]}"
                if d is c:          # "Something slides out. It is a pressed violet" (ciltçi, 251. tur): aynı karede iki menekşe olmasın
                    d[y] = re.sub(r"\bholds\s+an?\s", "holds the ", d[y], count=1)
            # "Something falls out of the pie ... She wipes the gravy off" (İskoçya'da mühür, 226. tur): düşen, filmin adı henüz geçmeyen küçük ana eşyasıdır
            elif not i and ad and tarif not in c and re.search(rf"\b(?:{_CEBE_GIREN}|seal|pearl|diamond|brooch|earring|bracelet|amulet|tooth|bone|scroll|tablet|figurine|medallion|pendant|nut|screw|bolt|marble|whistle|thimble)$", ad, re.I) and not re.search(
                    rf"\b{re.escape(ad.split()[-1])}\b", " ".join(c[y] for y in o), re.I):
                c[n] = f"The {ad} {c[n][m.end():]}"
                c.insert(o[0], tarif)
                break
    olaylar = [[n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)] for c in sahneler]
    # "a strip of paper ... She lays the strip next to another one"
    for i, c in enumerate(sahneler):
        once = " ".join(d[n] for d, o in zip(sahneler[:i], olaylar) for n in o)
        olay = " ".join(c[n] for n in olaylar[i])
        for p, neyin in dict(re.findall(rf"\ban?\s+(?:[a-z-]+\s+){{0,2}}?({_PARCA_SOZU})\s+of\s+(paper|cloth|fabric|silk|rope|hair|glass|wood|ice|soap|chocolate|leather|bread|cheese|wax|coal|stone|marble|clay|metal)\b", once, re.I)).items():
            if not re.search(rf"\b{neyin}\b", olay, re.I) and len(re.findall(rf"\b(?:an?|another|two|three)\s+(?:[a-z-]+\s+){{0,2}}?{p}s?\b", once, re.I)) == 1:
                for n in olaylar[i]:
                    if re.search(kalip := rf"\b(the\s+(?:same\s+|torn\s+|small\s+|little\s+)?{p})\b(?!\s+of\b|-|['’])(?!\s+[a-z]+(?<!s)(?<!ly)\s+(?:is|are|on|in|of)\b)", c[n], re.I):
                        c[n] = re.sub(kalip, rf"\1 of {neyin}", c[n], count=1, flags=re.I)
                        break
    return " ||| ".join(" ".join(c) for c in sahneler)


_UZUN_BOYUN = r"flamingo|swan|giraffe|goose|ostrich|heron|crane|camel|llama|alpaca|stork|turtle|tortoise|emu"
_TUYLU_YUZ = r"whiskered|furry|striped|snouted|feathered|scaly|horned|woolly|shaggy|bristly|beaked"
_EKSIK_BACAK = r"one-legged|(?:wooden|missing|one|iron)\s+leg|peg\s?leg|crutch(?:es)?|limp(?:s|ing)?|lame"


def parcasi_kimin(metin: str) -> str:
    """"A whiskered face bursts through the surface" (mangrovdaki su samuru), "a long neck sticks out of a nest of straw" (el arabasındaki flamingo): filmin tek hayvanınındır, sahipsiz kalınca insan yüzü çiziliyordu.
    "The cripple throws his crutch" tarifinde tek bacaklı yazan kişidir; "closes his big hands around the small ones" çocuğun elleridir (fiyortta savaşçı, 219-220. tur)."""
    from otonom_edilgen import _kisileri, _tarifi_gelsin
    from otonom_kareler import _HAYVAN_ADI, _KUS_ADI, canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    hayvanlar = [(a, t) for a, t in yanlar.items() if canli_hayvan(t)]
    kisiler = _kisileri(sahneler, yanlar, ortak)
    aksak = [k for k in kisiler if re.search(rf"\b(?:{_EKSIK_BACAK})\b", k[3] if k[0] else sahneler[0][0], re.I)]
    cocuklar = [k for k in kisiler if re.search(r"\b(?:boy|girl|child|toddler)\b", (k[3] if k[0] else sahneler[0][0]).split("wearing")[0], re.I)]
    for c in sahneler:
        gelen = False
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            if len(hayvanlar) == 1:
                ad = hayvanlar[0][0]
                ekler = rf"(?:(?:small|wet|big|little|round|sleek)\s+)?(?:{_TUYLU_YUZ})\s+(?:face|head|nose|snout)" + (r"|long\s+(?:[a-z]+\s+)?neck" if re.search(rf"\b(?:{_UZUN_BOYUN})\b", hayvanlar[0][1], re.I) else "")
                x = re.sub(rf"\b([Aa])\s+({ekler})(?=\s+(?:\w+ly\s+)?(?:bursts|pokes|sticks|peeks|pops|rises|appears|emerges|looks|pushes|breaks|slides|stretches|comes)\b)", lambda m: f"{ad[0].upper() if m[1] == 'A' else ad[0]}{ad[1:]}'s {m[2]}", x)
                # "Something lands on his stomach, heavy and warm, and starts to clean its feathers" (Fes'te damdaki şahin, 221. tur)
                x = re.sub(rf"^Something\s+(?:(?:heavy|warm|small|soft|wet|big|cold)\s+(?:and\s+(?:heavy|warm|small|soft|wet|big|cold)\s+)?)?(?=[^.]*\bits\s+(?:[a-z]+\s+)?(?:{'feathers|beak|wings?|talons|claws|tail' if _KUS_ADI & {*re.findall('[a-z]+', hayvanlar[0][1].lower())} else 'fur|paws?|whiskers|claws|tail|trunk|ears?|nose|snout'})\b)",
                           f"{ad[0].upper()}{ad[1:]} ", x)
                # "A tail curls around the railing", "Small cold fingers take a slice" (Jaisalmer'de maymun, 222. tur)
                x = re.sub(r"^A\s+((?:(?:long|thin|brown|grey|gray|black|white|striped|furry|bushy|wet|small|big)\s+){0,2}(?:tail|paw|trunk|beak|snout|muzzle|hoof|wing))(?=\s+(?:\w+ly\s+)?(?:curls|hangs|flicks|swings|sticks|reaches|pokes|appears|taps|"
                           r"touches|slides|comes|lands|twitches|wraps|knocks)\b)", lambda m: f"{ad[0].upper()}{ad[1:]}'s {m[1]}", x)
                if re.search(r"\b(?:monkey|macaque|chimpanzee|chimp|ape|gorilla|orangutan|lemur|baboon|gibbon)\b", hayvanlar[0][1], re.I):
                    x = re.sub(r"^((?:Small|Tiny|Thin|Hairy|Quick|Cold)\s+(?:[a-z]+\s+)?(?:fingers|hands))(?=\s+(?:\w+ly\s+)?(?:take|grab|close|reach|pull|pluck|snatch|leave|touch|steal|open)\b)", lambda m: f"{ad[0].upper()}{ad[1:]}'s {m[1].lower()}", x)
                gelen = gelen or x != c[n]
            if len(aksak) == 1 and not re.search(r"\bcripples?\b", " ".join([sahneler[0][0], *yanlar.values()]), re.I):
                x = re.sub(r"\b([Tt]he)\s+(?:old\s+)?cripple\b", rf"\1 {aksak[0][1]}", x)
            if len(cocuklar) == 1:
                x = re.sub(r"\b((?:his|her)\s+(?:big|large|old|rough|wrinkled|huge|strong|scarred|calloused|own)\s+(?:hands?|fingers|palms?)\s+(?:around|over|on|onto|under|against))\s+the\s+(small|little|tiny)\s+ones?\b",
                           lambda m: f"{m[1]} the {cocuklar[0][1]}'s {m[2]} hands", x)
            c[n] = x
        if gelen:
            _tarifi_gelsin(c, hayvanlar[0][0], hayvanlar[0][1], ortak)
    # "a brass leopard with a spotted back ... under the black crust an ear appears ... She rubs the back with sand" (Benin'de dökümcü, 222. tur): kulak da sırt da heykelindir
    tarif, esya = _tek_ana_esya(sahneler)
    # "a tall painted clay cup with a jaguar on it ... the jaguar between her hands seems to lick its lips" (Copan, 223. tur): jaguar kadehin üstünde boyalıdır
    if (ustunde := re.search(r"\bwith\s+an?\s+(?:(painted|carved|embroidered|engraved|drawn|etched)\s+)?(?:(?:small|tiny|little|single)\s+)?([a-z]+)\s+((?:painted|carved|engraved|etched|embroidered|scratched|stamped)\s+)?(?:on|into)\s+"
                             r"(?:it|(?:the|its|one)\s+(?:side|lid|front|back|base|handle|rim|bottom))\b", tarif)) and ustunde[2] in _HAYVAN_ADI | {"swallow"} and not hayvanlar:          # "an engraved swallow on its lid ... He closes the lid over the swallow" (saatçi, 268. tur)
        nasil = ustunde[1] or (ustunde[3] or "painted").strip()
        for c in sahneler:
            for n, x in enumerate(c):
                if _olay_mi(x, ortak) and x != tarif:
                    # "until a small bird appears beneath the grime" (Halep bakırcılar çarşısı, 256. tur): kirin altından canlı kuş çıkıyordu
                    x = re.sub(rf"\ban?\s+((?:small|tiny|little|faint)\s+)?{ustunde[2]}\s+(appears|emerges|shows|surfaces|comes\s+up|comes\s+through)\b", lambda m: f"the {m[1] or ''}{nasil} {ustunde[2]} {m[2]} on the {esya}", x)
                    c[n] = re.sub(rf"\b([Tt]he)\s+{ustunde[2]}\b(?!['’-]|\s+(?:on|painted|carved|engraved|etched)\b)", rf"\1 {nasil} {ustunde[2]} on the {esya}", x)
    if len(hayvanlar) == 1:          # "The ice has taken the swan by one foot ... Then the foot comes up, black and wet" (Amsterdam, 226. tur): çıkan, kuğunun ayağıdır
        for c in sahneler:
            for n, x in enumerate(c):
                if _olay_mi(x, ortak):
                    c[n] = re.sub(r"\bthe\s+(foot|paw|hoof|wing)(?=\s+(?:comes|slides|slips|pulls|pops|breaks)\s+(?:up|free|out|loose)\b)", rf"{hayvanlar[0][0]}'s \1", x)
                    # "he holds on to the only thing within reach, which is a horn" (asma köprüde yak, 227. tur): elinde kopuk bir boynuz çiziliyordu
                    c[n] = re.sub(r"\bthe\s+(?:only|first|nearest)\s+thing\s+(?:within\s+(?:(?:his|her)\s+)?reach|(?:he|she)\s+can\s+reach|at\s+hand),\s+which\s+is\s+an?\s+(horn|tail|ear|mane|wing|leg|trunk)\b(?!\s+of\b)", rf"{hayvanlar[0][0]}'s \1", c[n])
    if figur := re.search(r"\ban?\s+(?:[a-z]+,?\s+){0,2}?(brass|bronze|stone|marble|wooden|clay|golden|gold|silver|iron|copper|jade|ivory|glass|porcelain|tin)\s+(?:toy\s+)?([a-z]+)\b", tarif):
        if figur[2] == esya.lower() and figur[2] in _HAYVAN_ADI and not hayvanlar:
            kendisi = f"the {figur[1]} {figur[2]}"
            for c in sahneler:
                once = list(c)
                for n, x in enumerate(c):
                    if _olay_mi(x, ortak) and x != tarif:
                        x = re.sub(r"\b(an?|one)\s+(ear|paw|eye|tail|tooth|head|nose|claw|wing|horn)(?=\s+(?:\w+ly\s+)?(?:appears|shows|comes\s+out|emerges|shines|gleams)\b)", lambda m: f"{'A' if m[1][0].isupper() else 'a'} {figur[1]} {m[2]} of the {figur[2]}", x, flags=re.I)
                        c[n] = re.sub(r"\b((?:rubs|wipes|polishes|strokes|cleans|brushes|scrubs|sands|files)\s+the\s+(?:back|head|ears?|paws?|tail|teeth|face|legs?|belly|neck|spots))\b(?!\s+of\b)", rf"\1 of {kendisi}", x, flags=re.I)
                if once != c and tarif not in c:
                    c.insert(next(n for n, x in enumerate(c) if _olay_mi(x, ortak)), tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_ASILI = r"hook|shelf|wall|peg|rack|stand|nail|row|pile|stack|table"


def hangisi(metin: str) -> str:
    """"The violins on the wall answer with a hum. ||| He takes the smallest one off its hook" (kemancı ustası, 220. tur): "one" dünyada ve olayda adı geçen kümedendir, elinde ne olduğu yazmıyordu."""
    from otonom_kareler import INSANLAR

    sahneler, yanlar, ortak = _filmi(metin)
    dunya = " ".join(x for x in sahneler[0][1:] if x in ortak and not re.match(r"(?:Second|Third)\s+character:|Key\s+object:", x))
    once, (tarif, esya) = "", _tek_ana_esya(sahneler)
    for c in sahneler:
        yayli = False
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            if m := re.search(rf"\bthe\s+(smallest|biggest|largest|oldest|nearest|finest|best|last|first|tallest|shortest|longest)\s+one(?=\s+(?:off|from|out\s+of|on|down\s+from)\s+(?:its|the)\s+(?:[a-z]+\s+)?(?:{_ASILI})\b)", x):
                kume = [y for y in re.findall(r"\b([a-z]{3,}[^s\W]s)\b", dunya) if re.search(rf"\bthe\s+(?:[a-z-]+\s+)?{y}\b", once, re.I) and not INSANLAR.search(f"the {y}")]
                if len(set(kume)) == 1:
                    c[n] = f"{x[:m.start()]}the {m[1]} {kume[0][:-1]}{x[m.end():]}"
            # "tucks it under his chin. The first stroke scratches": sesi çıkaran yaydır, kemancının elinde yay yoktu
            if re.search(r"\bbow$", esya) and "under" in once and re.search(r"\b(?:chin|violin|viola|fiddle|cello)\b", once) and (m := re.match(r"(The\s+(?:first|second|last|next|long|slow)\s+stroke)(?=\s+[a-z]+s\b)", x)):
                c[n] = f"{m[1]} of the {esya}{x[m.end():]}"
                yayli = True
            once += " " + x
        if yayli and tarif not in c:
            c.insert(next(n for n, x in enumerate(c) if _olay_mi(x, ortak)), tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_GIDEN = r"drifts|rolls|flies|floats|slides|bounces|sails|tumbles|falls|slips|hops|spins|glides|blows|shoots"


def pesinden(metin: str) -> str:
    """"He finds a single red tomato behind a leaf ... It drifts away from his fingers. ||| He kicks off the wall and sails after it" (uzay istasyonundaki domates, 220. tur): kaçanın ne olduğu o sahnede yazmıyordu."""
    from otonom_kareler import KAMERA

    sahneler, _, ortak = _filmi(metin)
    olaylar = [[n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)] for c in sahneler]
    for i, c in enumerate(sahneler[1:], 1):
        if not olaylar[i] or not olaylar[i - 1] or not re.match(rf"It\s+(?:\w+ly\s+)?(?:{_GIDEN})\b", sahneler[i - 1][olaylar[i - 1][-1]]):
            continue
        once = " ".join(sahneler[i - 1][n] for n in olaylar[i - 1])
        bulunan = re.findall(r"\b(?:finds|picks(?:\s+up)?|plucks|takes|pulls\s+out|discovers|spots|holds|catches|lifts|loses|drops|releases)\s+an?\s+(?:single\s+|lone\s+)?((?:[a-z-]+\s+){0,2}?[a-z]+)(?=\s+(?:behind|under|in|on|from|out|between|inside|"
                             r"beneath|with|off)\b|[,.])", once, re.I)
        ilk = c[olaylar[i][0]]
        if len(bulunan) == 1 and (m := re.search(r"\b(?:after|chases|follows|lunges\s+for|reaches\s+for|dives\s+for|swims\s+after)\s+(it)\b(?!\s+(?:is|was)\b)", ilk)) and not re.search(rf"\b{re.escape(bulunan[0].split()[-1])}\b", ilk, re.I):
            c[olaylar[i][0]] = f"{ilk[:m.start(1)]}the {bulunan[0]}{ilk[m.end(1):]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_TASIYAN = r"wind|gust|breeze|river|water|current|tide|wave|storm|gale"


def savrulan_esya(metin: str) -> str:
    """"Out of the satchel slips the envelope, and the wind takes it up the street. ||| The girl runs after it. It dances just above her fingers ... ||| She comes out holding it" (Mardin'de mektup, 221. tur):
    kovalanan, sokakta duran eşek değil mektuptur; "it" eşek sanılıyor, elindekinin ne olduğu da yazmıyordu."""
    from otonom_kareler import _HAYVAN_ADI, KAMERA
    from otonom_netlik import _ESYA_ESI

    sahneler, yanlar, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    olaylar = [[n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)] for c in sahneler]
    esler = {ad.split()[-1].lower(), *(y for neler, es in _ESYA_ESI if ad and re.fullmatch(neler, ad.split()[-1].lower()) for y in es.split("|"))} if ad else set()
    kacan = ""
    for i, c in enumerate(sahneler[1:], 1):
        if not olaylar[i] or not olaylar[i - 1]:
            kacan = ""
            continue
        son, ilk = sahneler[i - 1][olaylar[i - 1][-1]], c[olaylar[i][0]]
        if not kacan:
            np = r"(?:the|an?|his|her)\s+((?:(?!(?:and|of|in|on|from)\b)[a-z-]+\s+){0,2}?[a-z]+)"
            m = (re.match(rf"(?:Out\s+of|From|Off|Down|Up|Through)\b[^,.]*?\b(?:slips?|falls?|drops?|flies|rolls?|tumbles?|pops?|slides?|sails?)\s+{np},?\s+and\s+(?:the|an?)\s+(?:[a-z]+\s+)?(?:{_TASIYAN})\s+[a-z]+\s+it\b", son, re.I)
                 or re.match(rf"{np}\s+(?:\w+ly\s+)?(?:slips|falls|drops|flies|rolls|tumbles|slides|sails|blows)\b[^.]*?\band\s+(?:the|an?)\s+(?:[a-z]+\s+)?(?:{_TASIYAN})\s+[a-z]+\s+it\b", son, re.I)
                 or re.search(rf"\b(?:drops|loses|lets\s+go\s+of|releases|opens)\s+{np},?\s+and\s+(?:the|an?)\s+(?:[a-z]+\s+)?(?:{_TASIYAN})\s+[a-z]+\s+it\b", son, re.I)
                 or re.search(rf"\b(?:the|an?)\s+(?:[a-z]+\s+)?(?:{_TASIYAN})\s+(?:takes|snatches|steals|grabs|tears|blows|carries|sweeps)\s+{np}(?=\s+(?:out|off|from|away|up|down|over|across|into)\b)", son, re.I))
            if not m or re.search(r"\b(?:his|her|the)\s+(?:hand|fingers|arms?|eyes?)$", m[0], re.I) or {*re.findall(r"[a-z]+", m[1].lower())} & _HAYVAN_ADI:
                continue
            k = re.search(r"\b(?:after|chases|follows|reaches\s+for|jumps\s+for|lunges\s+for|dives\s+for|catches|grabs)\s+(it)\b(?!\s+(?:is|was)\b)", ilk)
            if not k:
                continue
            kacan, ana = m[1], m[1].split()[-1].lower() in esler
            c[olaylar[i][0]] = f"{ilk[:k.start(1)]}the {kacan}{ilk[k.end(1):]}"
            if len(olaylar[i]) > 1 and re.match(rf"It\s+(?:\w+ly\s+)?(?:{_GIDEN}|dances|twirls|whirls|flutters|lands|skips|disappears|vanishes|rises|drops|turns|swirls)\b", c[olaylar[i][1]]):
                c[olaylar[i][1]] = f"The {kacan}{c[olaylar[i][1]][2:]}"
        elif k := re.match(r"(?:He|She|The\s+(?:[a-z]+\s+){1,2}?)\s*[^.;]*?\b(?:holding|carrying|clutching|hugging|waving|gripping|holds|carries|clutches|waves)\s+(it)\b", ilk):
            c[olaylar[i][0]] = f"{ilk[:k.start(1)]}the {kacan}{ilk[k.end(1):]}"
        else:
            kacan = ""
            continue
        if ana and tarif not in c:
            c.insert(olaylar[i][0], tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_EYERLI = "camel|horse|donkey|mule|pony|yak|elephant|llama"


_ANNESININ_TURU = {"calf": "cow", "foal": "horse", "lamb": "sheep", "kid": "goat", "fawn": "deer", "puppy": "dog", "kitten": "cat", "duckling": "duck", "chick": "hen", "joey": "kangaroo", "gosling": "goose", "piglet": "pig"}


def yerinde_anlam(metin: str) -> str:
    """İki anlamlı söz filmin işine göre yazılır: kovandan koparılan "piece of comb" tarak, mermere dökülen "amber" taş, körüğün "two puffs"ı belirsiz, çalışmayan scooter'ın "It coughs, it spits, it dies"ı öksüren biri çiziliyordu (221. tur).
    "A bee has lost her way in his moustache ... until she finds the exit": arı "her" diye anılınca kareye bir kadın giriyor, kişi sayımı da susuyordu."""
    from otonom_denetci import _insan
    from otonom_edilgen import _SESSIZ, _kisileri, _tarifi_gelsin, _yan_cinsi
    from otonom_kareler import _DISIL, _HAYVAN_ADI, _KUS_ADI
    from otonom_netlik import _CALGI, _RENK_SOZU

    sahneler, yanlar, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    ari, tatli = (re.search(k, metin, re.I) for k in (r"\b(?:beehives?|hives?|beekeeper|honeycomb|honey)\b", r"\b(?:syrup|caramel|sugar|candy|toffee|lollipops?)\b"))
    tamir = re.search(r"\b(?:watchmaker|clockmaker|garage|auto\s+repair|repair\s+shop|mechanic|spanners?|wrench(?:es)?)\b", " ".join(x for x in sahneler[0] if x in ortak), re.I)
    minyatur, figurlu = re.search(r"\b(?:model\s+(?:railway|railroad|train|town|village|city)|miniature\s+(?:town|village|city|railway)|dollhouse|diorama)\b", metin, re.I), False
    golge = re.search(r"\bmakes\s+an?\s+[a-z]+\s+with\s+(?:two|both|his|her)\s+(?:hands|fingers)\b", metin) and re.search(r"\b(?:torch|flashlight|lamp|lantern|candle|shadows?)\b", metin, re.I) and not any(re.search(rf"\b(?:{'|'.join(_HAYVAN_ADI)})\b", y) for y in yanlar.values())
    teleskop, susi = re.search(r"\btelescope\b", metin, re.I), re.search(r"\bsushi\b", metin, re.I)
    kabartma = re.search(r"\b(?:seal|coin|medal|medallion|ring|plate|shield|tablet|locket|tile|tombstone|plaque)$", ad, re.I)
    agir = re.search(r"\b(?:obelisk|statue|block|stone|boulder|column|pillar|sledge|wardrobe|piano|cart|wagon|gate|barge)$", ad, re.I)
    kus = re.match(r"(?:white\s+|grey\s+|little\s+)?(pigeon|dove|falcon|canary|starling)$", ad, re.I)
    kus = [kus[1]] if kus and not yanlar else None
    from otonom_kareler import canli_hayvan
    hayvanlari = [(a, t) for a, t in yanlar.items() if canli_hayvan(t) and a.startswith("the ")]
    hayvanim = hayvanlari[0] if len(hayvanlari) == 1 else None
    insanim = insanlari = [(a, t) for a, t in yanlar.items() if a.startswith("the ") and not canli_hayvan(t) and _insan(t) == 1]
    havuz, kalip = re.search(r"\b(?:swimming|indoor|empty|outdoor|blue)\s+pool\b", " ".join(sahneler[0][:4]), re.I), re.search(r"\bmould\s+in\s+a\s+pit\b|\bmold\s+in\s+a\s+pit\b", metin, re.I)
    calgi = re.search(rf"(?:{_CALGI}|piano|organ|harpsichord|accordion|alphorn|horn|trumpet|flute|bugle|trombone|saxophone|clarinet)$", ad, re.I)
    oyuncak_robot = re.search(r"\brobot$", ad, re.I) and not any("robot" in t for t in yanlar.values())
    yazma = re.search(r"\b(?:manuscript|codex|psalter|bible|gospel|scroll)$", ad, re.I)
    neon, otomat = re.search(r"\bneon\b", metin, re.I), re.search(r"\bvending\s+machine\b", metin, re.I) and not re.search(r"\b(?:sewing|washing|coffee|pinball|slot|fax|drum)\s+machine\b", metin, re.I)
    mektup = re.search(r"\b(?:letters?|letter-writing|envelope)\b", metin, re.I)
    ucan = re.search(r"\b(?:flying\s+machine|biplane|airplane|aeroplane|plane|glider)$", ad, re.I)
    cizelge = re.search(r"\b(?:chart|map|calendar|drawing|blueprint|plan)$", ad, re.I)
    canli_esya = ad.split()[-1].lower() if ad and not yanlar and (ad.split()[-1].lower() in _HAYVAN_ADI or re.search(r"\b(?:snail|caterpillar|worm|ladybug|ladybird|beetle|butterfly|moth|bumblebee|bee|ant|spider|hedgehog|crab)$", ad, re.I)) and _insan(sahneler[0][0]) == 1 else ""
    oyma, takildi = re.search(r"\b(?:dragon|lion|horse|wolf|eagle|serpent|bear)\s+head$|\bfigurehead$", ad, re.I) and re.search(r"\b(?:ship|boat|longship|galley)\b", metin, re.I), False
    kap = re.search(r"\b(?:jug|bowl|vase|pot|pitcher|jar|amphora|cup|plate|urn|bottle)$", ad, re.I) and re.search(r"\b(?:potter\w*|pottery|kiln)\b", metin, re.I)
    sepet = re.search(r"\bbasket$", ad, re.I) and re.search(r"\bback\s*basket\b|\bon\s+(?:his|her)\s+back\b", tarif, re.I)
    yay = re.search(r"\bbow$", ad) and re.search(r"\b(?:violin|cello|viola|fiddle)\b", tarif, re.I)
    kadin_k, dolu = _DISIL.search(sahneler[0][0]), re.search(r"\bfull\s+of\s+((?:[a-z]+\s+)?[a-z]+[^s\W])s\b", tarif, re.I)
    cicek = re.search(r"\b(?:orchid|lily|tulip|camellia|magnolia|peony|lotus|poppy|cactus|rose|flower)$", ad, re.I)
    yiyecek = re.search(r"\b(pasta|noodles|spaghetti|tagliatelle|rice|beans|cherries|berries|olives)$", ad, re.I)
    kule = re.search(r"\bthe\s+((?:tower|pile|stack|pyramid|heap)\s+of\s+[a-z]+)\b", metin, re.I)
    hamur = re.search(r"\b(?:dough|flatbreads?|pancakes?|batter|rolling\s+pin)\b", metin, re.I)
    haritada = re.search(r"\b(?:spreads|unfolds|unrolls|lays|opens|flattens|smooths)\s+(?:out\s+)?(?:the|his|her)\s+(?:[a-z]+\s+)?map\b", metin, re.I)
    motor = re.search(r"\b(?:scooter|motorcycle|motorbike|moped|car|truck|van|tractor|engine|motor|generator|lawnmower|bus|taxi|jeep|plane|airplane|biplane|motorboat)$", ad, re.I)
    kadin = _DISIL.search(" ".join([sahneler[0][0], *map(str, yanlar.values() if isinstance(yanlar, dict) else yanlar)]))
    insan_kahraman = any(not k[0] and k[2] for k in _kisileri(sahneler, yanlar, ortak)[:1])
    for c in sahneler:          # "The dough was a ball. Now it is a moon. Now it is a sheet so thin ..." (yufka açan nine, 222. tur): tek karede yalnız son hâli çizilir, hamurun yanına ay konuyordu
        for n in range(len(c) - 1, 0, -1):
            if (simdi := re.match(r"(?:And\s+)?[Nn]ow\s+it\s+is\s+(?=an?\b)", c[n])) and (eski := re.match(r"(The\s+(?:[a-z]+\s+)?[a-z]+)\s+(?:was|is)\s+an?\b|(?:And\s+)?[Nn]ow\s+it\s+is\s+an?\b", c[n - 1])):
                c[n - 1:n + 1] = [f"{eski[1]} is {c[n][simdi.end():]}" if eski[1] else c[n]]
    for s, c in enumerate(sahneler):
        bocek, gelen, hayvanli = False, False, False
        # "Tangled, tired, one wing out" (Delhi'de güvercin), "nobody has bitten him so politely, and the whistle ... belongs to someone else" (trendeki kaz), "says the cloak" (Kartaca, 240. tur)
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            kim_, y = None, x
            if hayvanim and re.match(r"(?:Tangled|Tired|Wet|Cold),\s+[^.]*\bone\s+wing\s+out\.", x):
                kim_, y = hayvanim, f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} hangs tangled in the wires above, one wing out."
            elif hayvanim and (m := re.match(r"In\s+[a-z]+\s+years\s+nobody\s+has\s+bitten\s+(?:him|her)\b[^.]*\bthe\s+([a-z]+),\s+for\s+once,\s+belongs\s+to\s+someone\s+else(?=\.)", x)):
                kim_, y = hayvanim, f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} holds the {m[1]} in its {'beak' if set(re.findall('[a-z]+', hayvanim[0])) & _KUS_ADI else 'mouth'}{x[m.end():]}"
            elif (m := re.search(r"(?:^|,\s+)says\s+the\s+(cloak|hat|uniform|cap|veil|robe|apron)(?=\.)", x)) and len(giyen_ := [(a, t) for a, t in insanlari if re.search(rf"\b{m[1]}\b", t)]) == 1:
                kim_, y = giyen_[0], f"{giyen_[0][0][0].upper()}{giyen_[0][0][1:]} speaks."
            if kim_:
                c[n] = y
                _tarifi_gelsin(c, *kim_, ortak)
                break
        # "only one customer has come, with a camera" (Palermo), "two eyes on the other side of the road", "somebody red is seeing her off" (Kars'ta tilki), "Somebody has come in with the storm" (İzlanda, 239. tur): adı geçmeyen, filmin tek kişisi ya da hayvanıdır
        gelen_kisi = [(a, t) for a, t in insanlari if re.search(r"\b(?:stranger|visitor|guest|traveller|traveler|newcomer|pilgrim)$", a)]
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            kim_, y = None, x
            if len(insanim) == 1 and (m := re.search(r"\b(?:only\s+)?one\s+customer\s+has\s+come(,\s+with\s+an?\s+[a-z]+)?\b[^.]*(?=\.)", x)):
                kim_, y = insanim[0], f"{x[:m.start()]}{insanim[0][0]} stands in front of {'her' if kadin_k else 'him'}{' and holds' + m[1].split('with', 1)[1] if m[1] else ''}{x[m.end():]}"
            elif hayvanim and (m := re.search(r"\bhas\s+company:\s+two\s+eyes\s+([^.,]*)(?:,\s+and\s+they\s+are\s+not\s+looking\s+at\s+(?:him|her))?(?=\.)", x)):
                kim_, y = hayvanim, f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} sits {m[1]} and watches {'her' if kadin_k else 'him'}."
            elif hayvanim and (m := re.search(r"\bsomebody\s+(?:red|grey|gray|brown|black|white|small|furry)\s+is\s+seeing\s+(?:him|her|them)\s+off(?=\.)", x)):
                kim_, y = hayvanim, f"{x[:m.start()]}{hayvanim[0]} sits and watches{x[m.end():]}"
            elif len(gelen_kisi) == 1 and (m := re.match(r"Somebody\s+has\s+come\s+in\s+with\s+the\s+(storm|rain|snow|wind)(?=\.)", x)):
                kim_, y = gelen_kisi[0], f"{gelen_kisi[0][0][0].upper()}{gelen_kisi[0][0][1:]} stands dripping wet inside the door{x[m.end():]}"
            if kim_:
                c[n] = y
                _tarifi_gelsin(c, *kim_, ortak)
                break
        # "heavier by one small boy. He sleeps on the ropes", "One does. He puts two coins in her hand" (Ren 1350), "When the captain walks past ... He stops" (balina gemisi, 243. tur): kahraman değil, az önce anılandır
        kadinlar = [(a, t) for a, t in insanlari if _yan_cinsi(t) == "D"]
        for n, x in enumerate(c):
            # "He hands the child up to her without a word. She wraps her blanket around both of them" (enkazda anne): çocuk o an görünür, "her" annedir
            if len(kadinlar) == 1 and not kadin_k and _olay_mi(x, ortak) and (m := re.search(r"\bhands\s+the\s+(child|baby|boy|girl)\s+(?:up\s+|over\s+|down\s+)?to\s+her\b[^.]*(?=\.)", x)) and not any(a.split()[-1] == m[1] for a in yanlar):
                c[n] = f"{x[:m.start()]}hands a small {m[1]} up to {kadinlar[0][0]}{x[m.end():]}"
                if n + 1 < len(c):
                    c[n + 1] = re.sub(r"^She\s+wraps\s+her\s+(blanket|shawl|coat)\s+around\s+(?:both|all)\s+of\s+them\b", rf"{kadinlar[0][0][0].upper()}{kadinlar[0][0][1:]} wraps her \1 around the {m[1]}", c[n + 1])
                _tarifi_gelsin(c, *kadinlar[0], ortak)
                break
        for n, x in enumerate(c):
            if not n or not _olay_mi(x, ortak) or not (m := re.match(r"(He|She)\s+(?=[a-z])", x)):
                continue
            cinsten = [(a, t) for a, t in insanlari if _yan_cinsi(t) == ("E" if m[1] == "He" else "D")]
            if g := re.search(r"\bone\s+(?:small|little|sleepy|tired|sleeping)\s+(boy|girl)\.$", c[n - 1]):
                aday = [k for k in cinsten if k[0].split()[-1] == g[1]]
            elif g := re.match(r"When\s+(the\s+[a-z]+)\s+(?:walks|comes|passes|strides|marches)\b", c[n - 1]):
                aday = [k for k in cinsten if k[0] == g[1]]
            else:
                aday = [k for k in cinsten if not re.search(r"\b(?:boy|girl|baby|child)$", k[0])] if re.fullmatch(r"One\s+does\.", c[n - 1]) and bool(kadin_k) != (m[1] == "She") else []
            if len(aday) == 1:
                c[n] = f"{aday[0][0][0].upper()}{aday[0][0][1:]} {x[m.end():]}"
                _tarifi_gelsin(c, *aday[0], ortak)
                break
        # "lifting the map from the goat's horns while his daughter wraps both arms around its neck": keçinin boynudur. "They climb side by side ... while she spins on the landing" (244. tur): aynı kişi iki iş
        # yapınca iki kez çiziliyor. "until the string tightens ... He flinches as it snaps": kopan, teldir
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            x = re.sub(r"\b(the\s+[a-z]+)(['’]s\s+(?:horns?|ears?|back|saddle|collar|reins)\b[^.]*?\b(?:arms?|hands?|cheek|face)\s+(?:around|on|against|over)\s+)its\s+(?=(?:neck|head|back|side|flank)\b)", r"\1\2\1's ", x)
            x = re.sub(rf"^(They\s+(?:both\s+)?(?:climb|walk|run|ride|stride|march|stroll|trot|hurry|stand|sit|kneel)\b[^.]*?),?\s+while\s+{'she' if kadin_k else 'he'}\s+[a-z]+s\b[^.]*(?=\.)", r"\1", x)
            if n and re.search(r"\bthe\s+(?:first\s+|last\s+|next\s+)?string\b", " ".join(c[max(0, n - 2):n]), re.I):
                x = re.sub(r"\b(as|when|until|and|before)\s+it\s+(snaps|breaks|tears)\b", r"\1 the string \2", x)
            c[n] = x
        # "He throws again and this time she catches it" (selde keçi, 250. tur): atılan halattır, tutan ablasıdır; ikisi de o sahnede hiç anılmıyordu
        gelen_kisi, gelen_esya = None, False
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            onceki = " ".join(z for z in c[:n] if _olay_mi(z, ortak))
            if ad and ad.split()[-1].lower() in ("rope", "ball", "net", "line", "hook", "frisbee", "stone", "spear", "boomerang") and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", onceki, re.I):
                x = re.sub(r"^((?:He|She)\s+(?:throws|tosses|casts|flings|hurls))\s+(?=again\b)", rf"\1 the {ad} ", x)
            # "just as the otter reaches in again" (rıhtımdaki su samuru, 252. tur): elin girdiği, tarifi o sahnede yazılı sepettir
            if tarif and s and re.search(rf"\b{re.escape(ad.split()[-1])}\b", " ".join(z for z in sahneler[s - 1] if _olay_mi(z, ortak)), re.I) and re.search(r"\b(?:basket|box|bag|jar|chest|barrel|bucket|pot|crate|sack|drawer|suitcase|backpack)$", ad, re.I) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", f"{onceki} {x}", re.I):
                # "He breaks open the sealed kiln and reaches in with wrapped hands" (çömlekçi, 259. tur): el kavanoza değil, açılan fırına girer
                acilan = re.search(r"\b(?:opens|breaks\s+open|unlocks|unlatches|pulls\s+open|lifts\s+open|unseals)\s+the\s+(?:[a-z]+\s+)?([a-z]+)\s+and\s+(?=reaches\s+in\b)", x)
                y = re.sub(r"\b(reach(?:es|ing))\s+in(?=\s+(?:again|once\s+more|with|and)\b|[.,])", rf"\1 into the {ad if not acilan or acilan[1] in ad.split() else acilan[1]}", x, count=1)
                x, gelen_esya = y, gelen_esya or y != x
            o_teki = [(a, t) for a, t in insanlari if _yan_cinsi(t) == ("E" if kadin_k else "D")]
            if len(o_teki) == 1 and not re.search(rf"\b{re.escape(o_teki[0][0].split()[-1])}\b", f"{onceki} {x}", re.I) and (
                    m := re.match(rf"{'She' if kadin_k else 'He'}\s+(?!(?:has|is|was|does)\b)[a-z]+s\b[^.]*?(?:,\s+|\s+)(?:and|but)\s+(?:this\s+time\s+|then\s+|now\s+)?{'he' if kadin_k else 'she'}(?=\s+[a-z]+s\b)", x)):
                # "He hands the letter to her and she reads it": cümlede ilk anılışı adıyla yazılır, sonrası zamirle kalır
                x = re.sub(r"\b(?:him|his|he)\b" if kadin_k else r"\b(?:her|she)\b", lambda z: o_teki[0][0] + ("'s" if z[0] == "his" or z[0] == "her" and not re.match(
                    r"[,.]|\s+(?:the|an?|his|and|but|to|up|down|in|into|on|onto|with|for|from|by|at|over|off|away|out|back|through|across)\b", x[z.end():]) else ""), x, count=1)
                gelen_kisi = o_teki[0]
            # "lunges, her fingertips brushing its tail. The falcon wheels toward the blue gate": kuyruk, adı sonraki cümlede geçen şahinindir
            if hayvanim and not re.search(r"\b(?:kites?|(?:air)?planes?|comet|rocket)\b", tarif, re.I) and n + 1 < len(c) and re.match(rf"{re.escape(hayvanim[0])}\b", c[n + 1], re.I) \
                    and not re.search(rf"\b(?:{re.escape(hayvanim[0].split()[-1])}|it)\b", f"{onceki} {x}", re.I):
                x = re.sub(r"\bits\s+(?=(?:[a-z]+\s+)?(?:tail|wings?|feathers?|beak|talons?|claws?|paws?|muzzle|snout|fur|mane|hooves|horns?|antlers|collar)\b)", f"{hayvanim[0]}'s ", x, count=1)
            # "She drops the blanket over it ... It thrashes", "They carry it down the slipway between them, the blanket sagging" (fok yavrusu, 251. tur): battaniyenin örttüğü de taşınan da hayvandır
            if hayvanim and ad and not re.search(rf"\b{re.escape(hayvanim[0].split()[-1])}\b", f"{onceki} {x}", re.I):
                sonra = " ".join(z for z in c[n + 1:] if _olay_mi(z, ortak))
                canli = re.search(rf"\bIt\s+(?:thrashes|struggles|wriggles|squirms|kicks|bites|hisses|growls|whimpers|trembles|shivers|blinks|yelps|barks)\b|\b{re.escape(hayvanim[0].split()[-1])}\b", sonra, re.I)
                adi = rf"\b{re.escape(ad.split()[-1])}\b"
                # "She climbs after it on her hands and feet ... The monkey looks down and tears a corner off the map" (tapınaktaki maymun, 252. tur): peşinden gidilen, kaçan hayvandır
                if canli and not onceki:
                    x = re.sub(r"^((?:He|She|The\s+[a-z]+)\s+(?:climbs|runs|races|chases|scrambles|hurries|crawls|leaps|jumps|sprints|rushes|dashes|dives|swims|goes|creeps|stumbles)\s+(?:\w+ly\s+)?after)\s+it\b", rf"\1 {hayvanim[0]}", x)
                if canli and re.search(rf"{adi}\s+(?:\w+ly\s+)?(?:over|around|under|beneath|toward|towards|onto|near|beside)\s+it\b", x, re.I):
                    x = re.sub(rf"({adi}\s+(?:\w+ly\s+)?(?:over|around|under|beneath|toward|towards|onto|near|beside))\s+it\b", rf"\1 {hayvanim[0]}", x, count=1, flags=re.I)
                elif canli and len(insanlari) == 1 and not onceki and (m := re.match(r"They\s+((?:\w+ly\s+)?(?:carry|lift|lower|drag|haul|pull|hoist|free|wash|dry|wrap|hold|set))\s+it\b", x)) and (
                        re.search(adi, x[m.end():], re.I) or not re.search(adi, sonra, re.I)):
                    x, gelen_kisi = f"The {tam_adi(sahneler[0][0])} and {insanlari[0][0]} {m[1]} {hayvanim[0]}{x[m.end():]}", insanlari[0]
            # "the three of them stand black against the fire" (İskenderiye feneri, 251. tur): üç kişi kapkara çiziliyordu
            x = re.sub(r"\b((?:stands?|sits?|waits?|walks?)\s+)(?:black|dark)\s+(?=against\s+the\s+(?:fire|sky|sun|light|flames|sunset|glow|moon)\b)", r"\1", x)
            c[n] = x
        if gelen_kisi:
            _tarifi_gelsin(c, *gelen_kisi, ortak)
        if gelen_esya and tarif not in c:
            c.insert(next(n for n, x in enumerate(c) if _olay_mi(x, ortak)), tarif)
        # "From the kitchen window she runs the whole mountain with one finger", "ninety years dig in their heels" (Faroe'de nine, 238. tur): erkek kahramanın filminde "she" ninedir, doksan yıl da odur
        if len(insanim) == 1 and bool(_DISIL.search(insanim[0][1])) != bool(kadin_k):
            a_, o_ = insanim[0][0], "his" if kadin_k else "her"
            for n, x in enumerate(c):
                if not _olay_mi(x, ortak) or re.search(rf"\b{re.escape(a_)}\b", " ".join(z for z in c[:n] if _olay_mi(z, ortak)), re.I):
                    continue
                y = re.sub(rf"^((?:From|At|In)\s+the\s+(?:[a-z]+\s+)?(?:window|door|doorway|balcony|porch|gate))\s+{'he' if kadin_k else 'she'}\b", rf"\1 {a_}", x)
                y = re.sub(r"\b(sixty|seventy|eighty|ninety)\s+years\s+dig\s+in\s+their\s+heels\b[^.]*(?=\.)", lambda m: f"{a_} digs in {o_} heels and holds the rope tight" if m[1] in insanim[0][1] else m[0], y)
                if y != x:
                    c[n] = y
                    _tarifi_gelsin(c, *insanim[0], ortak)
                    break
        # "A letter is missing. The printer has emptied three drawers" (Mainz, 224. tur): kayıp eşya o sahnede çizilmez. "They bend over it ... and there it is": görünen, odur
        if ad and not re.search(r"(?<![su])s$", ad):
            yok = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and re.fullmatch(rf"(?:An?|One|The)\s+(?:[a-z]+\s+)?{re.escape(ad.split()[-1])}\s+(?:is|has\s+gone)\s+(?:missing|gone|lost)\.", x, re.I)]
            if yok and sum(_olay_mi(x, ortak) for x in c) > len(yok) + 1:
                c[:] = [x for n, x in enumerate(c) if n not in yok]
                if tarif in c and not re.search(rf"(?<!\bno\s)\b{re.escape(ad.split()[-1])}\b", " ".join(x for x in c if _olay_mi(x, ortak)), re.I):
                    c.remove(tarif)
                for y in sahneler[s + 1:s + 2]:          # "She finds it in her clog": bulunan, kayıp olandır
                    n = next((n for n, x in enumerate(y) if _olay_mi(x, ortak)), 0)
                    y[n] = re.sub(r"\b(finds|sees|spots|discovers|notices|has)\s+it\b", rf"\1 the {ad}", y[n], count=1)
                    if f"the {ad}" in y[n] and tarif not in y:
                        y.insert(n, tarif)
            # "Overnight it has grown past the fence. She walks around it" (balkabağı, 225. tur): film "it" ile açılıyorsa o, ana eşyadır; balkabağı ilk iki sahnede hiç çizilmiyordu
            ilk = next((n for n, x in enumerate(c) if _olay_mi(x, ortak)), None)
            if not s and not yanlar and ilk is not None and (m := re.match(r"((?:(?!\b(?:the|an?|his|her|one|this|that|its|two|three)\b)[^.])*?)\b(it)\b(?!\s+(?:is|was|has\s+been|gets|grows|smells)\s+(?:\w+ly\s+|so\s+|too\s+|almost\s+|still\s+|already\s+)?(?:rain|snow|dark|late|early|cold|hot|warm|"
                                                                          r"time|morning|night|evening|noon|dawn|winter|summer|spring|autumn|quiet|silent|easy|hard|midnight|cool)|\s+(?:rains|snows|takes)\b)", c[ilk], re.I)) and not re.search(
                    rf"\b{re.escape(ad.split()[-1])}\b", " ".join(x for x in c if _olay_mi(x, ortak)), re.I) and _insan(sahneler[0][0]) == 1:
                c[ilk] = f"{m[1]}{'The' if not m[1] else 'the'} {ad}{c[ilk][m.end():]}"
                if tarif not in c:
                    c.insert(ilk, tarif)
            if re.search(r"\bpassport$", ad, re.I) and (n := next((n for n, x in enumerate(c) if _olay_mi(x, ortak)), None)) is not None and re.search(r"\b(?:the|his|her)\s+photo\b(?!\s+(?:of|in)\b)", c[n], re.I) and not re.search(
                    r"\bpassport\b", " ".join(x for x in c if _olay_mi(x, ortak)), re.I):          # "Her photo has been chewed at one corner" (Marakeş'te keçi, 226. tur)
                c[n] = re.sub(r"\b((?:the|his|her)\s+photo)\b", rf"\1 in the {ad}", c[n], count=1, flags=re.I)
                if tarif not in c:
                    c.insert(n, tarif)
            # "He oils the wheels with the tip of a needle" (maket tren), "One bud has been closed since March" (orkide, 224. tur): eşya ilk sahnede yalnız parçasıyla anılıyor, neyin parçası olduğu yazmıyordu
            parca = "wheels" if re.search(r"\b(?:locomotive|train|wagon|cart|carriage)$", ad, re.I) else "bud" if cicek else ""
            if parca and (n := next((n for n, x in enumerate(c) if _olay_mi(x, ortak)), None)) is not None and not re.search(
                    rf"\b{re.escape(ad.split()[-1])}\b", " ".join(x for x in c if _olay_mi(x, ortak)), re.I) and re.search(rf"\b(?:the|one|a)\s+(?:[a-z]+\s+)?{parca}\b(?!\s+of\b|[-'’])", c[n], re.I):
                c[n] = re.sub(rf"\b((?:the|one|a)\s+(?:[a-z]+\s+)?{parca})\b(?!\s+of\b|[-'’])", rf"\1 of the {ad}", c[n], count=1, flags=re.I)
                if tarif not in c:
                    c.insert(n, tarif)
            # "There it is. Small, a little to the left" diyen gökbilimci defterini değil yıldızı bulmuştur (226. tur): yalnız kaybolan ya da aranan eşya için
            if re.search(r"\b(?:missing|lost|disappeared|vanished|nowhere|stolen|search(?:es|ing)|look(?:s|ing)\s+for|hunts?\s+for)\b", metin, re.I) and not re.search(
                    rf"\b{re.escape(ad.split()[-1])}\b", " ".join(x for x in c if _olay_mi(x, ortak)), re.I) and (n := next((n for n, x in enumerate(c) if _olay_mi(x, ortak) and re.search(r"(?:^|\band\s+)there\s+it\s+is(?=\s*[,.:])", x, re.I)), None)) is not None:
                c[n] = re.sub(r"(^|\band\s+)(there)\s+it\s+is(?=\s*[,.:])", rf"\1\2 is the {ad}", c[n], count=1, flags=re.I)
                if tarif not in c:
                    c.insert(next(i for i, x in enumerate(c) if _olay_mi(x, ortak)), tarif)
        ilk = next((n for n, x in enumerate(c) if _olay_mi(x, ortak)), None)
        # "Her eyes wander over the gold chain ... ||| The emperor laughs, and unhooks it" (Prag'daki saat, 221. tur): çözülen, önceki sahnedeki zincirdir
        takilar = {m.lower() for x in (sahneler[s - 1] if s else ()) if _olay_mi(x, ortak) for m in re.findall(r"\b(?:the|his|her|a)\s+((?:[a-z]+\s+)?(?:chain|necklace|ring|bracelet|medal|brooch|belt|crown|earring|amulet|pendant|locket|watch))\b", x, re.I)}
        if ilk is not None and len(takilar) == 1:
            c[ilk] = re.sub(r"\b(unhooks|unclasps|unfastens|unbuckles|takes\s+off|pulls\s+off|slips\s+off)\s+it\b", rf"\1 the {takilar.pop()}", c[ilk], count=1)
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            # "The razor ... In the mirror the chair is empty too. ||| He sits down in it himself" (berber, 223. tur): "usturaya oturuyor" yazılıyordu
            koltuk = {y.lower() for y in re.findall(r"\b(?:the|his|her|an?)\s+(?:[a-z]+\s+){0,2}?(chair|armchair|bench|stool|throne|sofa|couch|bed|swing|saddle|hammock|cart|boat|sled|sleigh|basket)\b", " ".join(
                y for y in [*(sahneler[s - 1] if s else ()), *c[:n]] if _olay_mi(y, ortak)), re.I)}
            if len(koltuk) == 1:
                x = re.sub(r"\b((?:sits|sinks|settles|lies|climbs|drops|falls)\s+(?:down\s+|back\s+)?(?:into|in|onto|on)\s+)it\b(?!\s+(?:is|was)\b)", rf"\1the {next(iter(koltuk))}", x, flags=re.I)
            # tek kişilik filmde "He gives him a tip" kendisidir
            if not yanlar and _insan(sahneler[0][0]) == 1:
                x = re.sub(r"\b(He|She)(\s+(?:gives|pays|hands|offers|tips|owes|promises)\s+)(him|her)(?=\s+(?:an?|the|one|two)\b)", lambda m: f"{m[1]}{m[2]}{m[3]}self" if (m[1] == "He") == (m[3] == "him") else m[0], x)
            if minyatur:          # "In front of the station stands a girl in a yellow coat, no taller than a match ... ||| He lifts her up" (maket kasaba, 224. tur): kız, kibrit boyunda bir maket figürdür
                y = re.sub(r"\b(stands|sits|waits)\s+an?\s+((?:girl|boy|man|woman|couple|soldier|lady)\b[^.,;]*),\s+no\s+(?:taller|bigger|larger)\s+than\s+[^.,;]+", r"\1 a tiny painted figurine of a \2", x)
                figurlu, x = figurlu or y != x, re.sub(r"\bthe\s+baker(?=\s*,)", "the baker's shop", y)
                if figurlu and y == c[n] and not _DISIL.search(sahneler[0][0]) and not kadin:
                    x = re.sub(r"\bher\b(?=\s*[.,;]|\s+(?:up|down|inside|into|onto|back|in|on)\b)", lambda m: "it" if "the tiny figurine" in m.string[:m.start()] else "the tiny figurine", x, count=1)
                    x = re.sub(r"\bher\b(?=\s*[.,;]|\s+(?:up|down|inside|into|onto|back|in|on)\b)", "it", x)
            if teleskop and re.fullmatch(r"There\s+it\s+is\.", x):
                x = f"{'She' if kadin_k else 'He'} looks into the eyepiece of the telescope."
            if susi and re.search(r"\btakes\s+rice\b", " ".join(c[:n])):          # "He wets his hands, claps once, takes rice ... It sits on the board" (suşi ustası, 226. tur)
                x = re.sub(r"^It\s+(?=(?:sits|lies|rests)\b)", "The piece of sushi ", x)
            x = re.sub(r"\b(behind|under|through)\s+the\s+(gills?)\b(?!\s+of\b)", r"\1 the \2 of the fish", x) if not re.search(r"\bfish\b", x, re.I) else x
            # "She wipes the gravy off with her thumb, and a lion comes out, then a crown" (İskoçya'da mühür, 226. tur): mutfağa gerçek aslan giriyordu
            if kabartma and (m := re.match(r"((?:He|She|The\s+[a-z]+)\s+(?:wipes|rubs|scrapes|brushes|polishes|blows|washes)\s+[^.,]*?)(\s+with\s+(?:his|her|a)\s+[a-z]+)?,?\s+and\s+an?\s+((?:[a-z]+\s+)?[a-z]+)\s+(?:comes\s+(?:out|up|through)|appears|emerges|shows)\b", x)):
                x = f"{m[1]}{'' if re.search(rf'{kabartma[0]}$', m[1]) else f' the {ad}'}{m[2] or ''}, and an engraved {m[3]} appears on it{x[m.end():]}"
                gelen = True
            # "The obelisk does not want to leave" (Asvan, 226. tur); "It slides": kızakta kayan, dikilitaştır
            if ad:
                x = re.sub(rf"^The\s+((?:[a-z]+\s+)?{re.escape(ad.split()[-1])})\s+does\s+not\s+want\s+to\s+(?:leave|move|go|come|budge)(?=[.,])", r"The \1 stands still", x)
            if agir and not any(_olay_mi(y, ortak) for y in c[:n]) and re.match(r"It\s+(?:\w+ly\s+)?(?:slides|moves|creaks|tilts|tips|rocks|shifts|sways|gives\s+way)\b", x):
                x, gelen = f"The {ad}{x[2:]}", True
            # "The boy strikes the skin once" (Gana'da davul, 228. tur): insan derisi değil, davulun derisidir; "something in there is looking back at the boy" kalıptan çıkan çandır
            if ad and re.search(r"\b(?:drum|tambourine|kettledrum|banjo)$", ad):
                x = re.sub(r"\b(strikes|beats|hits|taps|strokes|touches|slaps)\s+the\s+skin\b(?!\s+of\b)", rf"\1 the skin of the {ad}", x)
                gelen = gelen or f"skin of the {ad}" in x
            if ad and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", " ".join(y for y in c if _olay_mi(y, ortak)), re.I) and (m := re.search(r"\bsomething\s+(?:in|under|down)\s+there\s+is\s+looking\s+(?:back|up|out)\s+at\s+(?:him|her|them|the\s+[a-z]+)\b", x)):
                x, gelen = f"{x[:m.start()]}the {ad} shows underneath{x[m.end():]}", True
            # "Nineteen have come home ... It falls into his hands more than it lands" (Lahor'da güvercin, 228. tur): ana eşya kuştur, adı geçmeyince ilk iki sahnede güvercin yoktu
            if kus and (m := re.match(r"([A-Z][a-z]+(?:-[a-z]+)?)\s+(?:have|are)\s+(?:come\s+(?:home|back)|home|back)\.", x)):
                x = f"{m[1]} {kus[0]}s sit on the loft."
            if kus:
                y = re.sub(r"^It\s+falls\s+into\s+(his|her)\s+hands\s+more\s+than\s+it\s+lands(?=\.)", rf"The {ad} lands in \1 hands", re.sub(
                    r"\bthe\s+speck\s+makes\s+up\s+its\s+mind\s+and\s+grows\s+wings(?=\.)", f"the {ad} flies toward {'her' if kadin_k else 'him'}", x))
                gelen, x = gelen or y != x, y
            if hayvanim:          # "Somebody has decided to sleep in the drum" (Gana'da horoz, 228. tur): uyuyan filmin tek hayvanıdır
                y = re.sub(r"^(?:Somebody|Someone)\s+(?:has\s+(?:decided\s+to\s+sleep|fallen\s+asleep|moved|made\s+(?:a\s+bed|himself\s+comfortable))|is\s+(?:sleeping|asleep))\s+in(?:side|to)?\s+(?=the\s+[a-z]+(?:\s+[a-z]+)?\.)", f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} is asleep inside ", x)
                y = re.sub(r",?\s+then\s+a\s+(?:great|good)\s+deal\s+of\s+bad\s+temper(?=\.)", f", then {hayvanim[0]}", y)
                y = re.sub(r"^(?:Now\s+)?[Ii]t\s+(?=(?:sits|stands|perches)\s+on\s+(?:his|her|the\s+[a-z]+['’]s)\s+(?:shoulder|head|arm|hat|knee)\b)", f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} ", y)
                y = re.sub(rf"^The\s+{hayvanim[0][4:]}\s+has\s+the\s+(baobab|tree|oak|palm|roof|fence|wall),\s+(the\s+[a-z]+)\s+has\s+(the\s+[a-z]+),\s+and\s+neither\s+will\s+give\s+(?:way|in|up)(?=\.)",
                           lambda m: f"The {hayvanim[0][4:]} sits {'in' if m[1] in ('baobab', 'tree', 'oak', 'palm') else 'on'} the {m[1]}, {m[2]} holds {m[3]}", y)
                y = re.sub(r"^The\s+([a-z]+)\s+pushes,\s+the\s+\1\s+pulls,\s+the\s+\1\s+(?=[a-z]+s\b)", rf"The \1 pushes {hayvanim[0]} with both hands, pulls and ", y)
                y = re.sub(r"\bthey\s+sit\s+down\s+around\s+it\b(?=.*\bwool\b)", f"they sit down on both sides of {hayvanim[0]}", y)
                x, hayvanli = y, hayvanli or y != x and hayvanim[0][4:] in y.lower()
            if havuz:
                x = re.sub(r"\b(hangs\s+on(?:to)?|holds(?:\s+on(?:to)?)?|grabs|leaves|reaches|sits\s+on|climbs\s+over)\s+the\s+edge\b(?!\s+of\b)", r"\1 the edge of the pool", x)
            if re.search(r"\boven\b", metin, re.I):
                x = re.sub(r"\bin\s+front\s+of\s+the\s+glass(?=[.,])", "in front of the glass of the oven", x)
            if kalip:          # "The metal ... goes down into the earth" (çan dökümü, 228. tur)
                x = re.sub(r"\bgoes\s+down\s+into\s+the\s+(?:earth|ground)(?=[.,])", "flows down into the clay mould in the pit", x)
            # 230. tur: "The glass turns orange" (cam boru), "He has one note" (trompet), "a white thing opens and shuts its eyes" (fok), "Something strikes the cloth" (şemsiye), "The line closes" (yıldız haritası)
            o_ = "She" if kadin_k else "He"
            if (m := re.fullmatch(r"([a-z]+)\s+(tube|pipe|rod|bar|wire|strip|cane)", ad or "", re.I)) and not any(ad in z for z in c[:n] if _olay_mi(z, ortak)):
                y = re.sub(rf"^The\s+{m[1]}\s+(?=(?:turns|glows|softens|bends|melts|cools|sags|reddens|stretches)\b)", f"The {ad} ", x, flags=re.I)
                y = re.sub(r"^A\s+(?:curve|bend|loop|twist),\s+and\s+another(?:\s+one)?(?:\s+the\s+other\s+way)?(?=\.)", f"{o_} bends the hot {ad} into a curve", y)
                x, gelen = y, gelen or y != x
            if neon:
                x = re.sub(r"\b((?:pink|red|blue|green|yellow|white|orange|purple)\s+)(?=(?:heart|star|arrow|flamingo|bird|crown|moon)\s+(?:lights|glows|flickers|shines|that)\b)", r"\1neon ", x)
            if calgi and re.search(r"horn|trumpet|flute|pipe|bugle|trombone|saxophone|clarinet", calgi[0], re.I):
                y = re.sub(r"^(He|She)\s+has\s+(?:only\s+)?one\s+(?:note|tune|song)\b[^.]*(?=\.)", rf"\1 blows the {ad}", x)
                x, gelen = y, gelen or y != x
            if (m := re.search(r"\b(whistle|flute|horn|pipe|ocarina)$", ad or "", re.I)) and not any(re.search(rf"\b{m[1]}\b", z) for z in c if _olay_mi(z, ortak)):
                y = re.sub(r"\b(puts|lifts|raises|brings|presses)\s+the\s+(?:bone|brass|silver|tin|reed|wood|clay)\s+(?=to\s+(?:his|her)\s+(?:lips|mouth)\b)", rf"\1 the {ad} ", x)
                x, gelen = y, gelen or y != x
            if hayvanim and not any(re.search(rf"\b{re.escape(hayvanim[0].split()[-1])}\b", z) for z in c[:n] if _olay_mi(z, ortak)):
                h = hayvanim[0]
                y = re.sub(r"\ba\s+(?:(?:small|white|black|grey|gray|brown|dark|wet|round)\s+){1,2}(?:thing|shape|something)\s+(?=(?:opens|blinks|lifts|shuts|closes|turns)\b[^.]*\bits\s+(?:eyes?|head|mouth|ears?)\b)", f"{h} ", x)
                y = re.sub(r"^((?:In|On|At|By|Under)\s+the\s+[a-z]+,?\s+)?[Ii]t\s+(?=(?:lies|sits|stands)\b[^.]*\band\s+(?:hates|looks|sleeps|snores|yawns|blinks)\b)", lambda m: f"{m[1]}{h} " if m[1] else f"{h[0].upper()}{h[1:]} ", y)
                x, hayvanli = y, hayvanli or y != x
            if hayvanim:
                x = re.sub(rf"^The\s+(?:[a-z]+\s+)?{re.escape(hayvanim[0].split()[-1])}\s+has\s+it\s+too(?=\.)", f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} opens its {'beak' if re.search(r'parrot|bird|raven|crow|canary|cockatoo|macaw|rooster', hayvanim[0]) else 'mouth'} wide beside {'her' if kadin_k else 'him'}", x)
            if re.search(r"\b(?:umbrella|parasol)$", ad or "", re.I):
                y = re.sub(r"^(One|A|Two)\s+(ribs?)\b(?!\s+of\b)", rf"\1 \2 of the {ad}", x)
                y = re.sub(r"^(?:Then\s+)?[Ss]omething\s+(?:strikes|hits|taps|touches)\s+it(?:\s+again)?(?:,?\s+and\s+(?:again|a\s+third\s+time))?(?=[.,])", f"More raindrops hit the {ad}", y)
                y = re.sub(r"^(?:Then\s+)?[Ss]omething\s+(?:strikes|hits|taps|touches)\s+the\s+(?:cloth|silk|canvas|fabric)(?=[.,])", f"A raindrop hits the cloth of the {ad}", y)
                y = re.sub(r"^(He|She)\s+(opens|closes|unfolds|folds|shakes)\s+it\b", rf"\1 \2 the {ad}", y) if n == ilk else y
                y = re.sub(r"\bputs\s+out\s+a\s+hand\s+and\s+turns\s+it\s+over\b", "puts out a hand and turns the palm up", y)
                x, gelen = y, gelen or y != x
            if cizelge:
                y = re.sub(r"^The\s+line\s+closes(?=\.)", f"{o_} finishes drawing a curved line on the {ad}", x)
                y = re.sub(r"^Somewhere\s+between\s+[^.]*?\b(he|she)\s+has\s+lost\s+an?\s+(?:whole\s+)?(?:week|day|year|hour|night|month)(?=\.)", lambda m: f"{m[1].capitalize()} bends over the {ad}", y)
                y = re.sub(r"\bwalks\s+across\s+the\s+year\s+\d+\s+and\s+leaves\s+[^.]*(?=\.)", f"walks across the {ad} and leaves small black footprints on it", y)
                x, gelen = y, gelen or y != x
            if otomat:          # "He puts his forehead against the glass. The machine hums" (hastane koridoru): cam, otomatın camıdır
                x = re.sub(r"\bthe\s+machine\b", "the vending machine", re.sub(r"\bThe\s+machine\b", "The vending machine", re.sub(r"\bagainst\s+the\s+glass(?=[.,])", "against the glass of the vending machine", x)))
            if (m := re.match(r"(?:The|A)\s+(?:[a-z]+\s+)?(elephant|horse|donkey|goat|cat|dog|mule|ox|boy|girl|man|woman)\s+stops\s+in\s+the\s+middle\b(?!\s+of\b)", x)) and (yol := next((k[1] for z in reversed(c[:n]) if _olay_mi(z, ortak) and (k := re.match(r"The\s+(plank|bridge|road|ladder|rope)\b", z))), "")):
                x = f"{m[0]} of the {yol}{x[m.end():]}"
            # "her nose is so near to it that it pulls in one of its horns" (kaldırımda salyangoz): filmin tek canlısı ana eşyadır, üç karenin ikisinde adı yoktu
            if canli_esya and not any(re.search(rf"\b{re.escape(canli_esya)}\b", z) for z in c[:n + 1] if _olay_mi(z, ortak)) and (m := re.search(r"\bit\b(?!\s+(?:is|was|could|would|might|may|must|seems|rains|snows|will)\b)", x, re.I)) and not re.search(r"\b(?:an?|the|one|this|that|it)\s+(?!time\b)[a-z]+|\b(?:his|her)\s+(?!chin|knees?|nose|head|hands?|face|eyes?|cheek|ear|finger|feet|foot|back|palm)[a-z]+", x[:m.start()], re.I):
                x, gelen = f"{x[:m.start()]}{'The' if not m.start() else 'the'} {ad}{x[m.end():]}", True
            # 231. tur: "a brown hand comes down from the awning and takes the sun away from her" (Zanzibar), "what hangs on the end of it has been asleep" (fiyort), "the red begins to write" (kurdele), "It lands on his head" (pizzacı)
            if re.search(r"\bcustomer$", next(iter(re.findall(r"^The\s+(?:[a-z]+['’]s\s+)?customer\b", x)), "")) and not any("customer" in t for t in yanlar.values()):
                x = re.sub(r"^The\s+(?:[a-z]+['’]s\s+)?customer\s+has\s+the\s+whole\s+([a-z]+)\s+for\s+a\s+chair(?=\.)", rf"{o_} sits on a chair in the middle of the \1", x)
            if hayvanim and ad:
                h = hayvanim[0]
                y = re.sub(r"\ba\s+(?:(?:small|little)\s+)?(brown|black|grey|gray|hairy|furry)\s+(hand|paw|arm)\s+(?=(?:comes|reaches|appears|slides|creeps)\b)", rf"{h}'s \1 \2 ", x) if re.search(r"\b(?:monkey|ape|chimpanzee|raccoon|cat|dog|bear|fox|lemur|kitten|puppy)$", h) else x
                y = re.sub(r"\btakes\s+the\s+(?:sun|light)\s+away\s+from\s+(her|him)\b", rf"takes the {ad} away from \1", y) if y != x else y
                y = re.sub(rf"^(The\s+(?:[a-z]+\s+)?{re.escape(h.split()[-1])})\s+has\s+discovered\s+what\s+it\s+can\s+do\s+with\s+it\b[^.]*(?=\.)", rf"\1 turns the {ad} in its {'hands' if re.search('monkey|ape', h) else 'paws'}", y)
                y = re.sub(r"^Two\s+hands\s+let\s+go,\s+two\s+hands\s+catch(?=\.)", f"{h[0].upper()}{h[1:]} lets go of the {ad}, and {o_.lower()} catches it", y)
                y = re.sub(rf"^(The\s+(?:[a-z]+\s+)?{re.escape(h.split()[-1])})\s+has\s+moved\s+in\s+on\s+the\s+other\s+side(?=\.)", rf"\1 sits on the other side of the {ad}", y)
                once_ = next((z for z in reversed(c[:n]) if _olay_mi(z, ortak)), "")
                if h[4:] in once_.lower():
                    y = re.sub(r"^One\s+step,\s+two\s+steps,\s+[^.]*?\band\s+the\s+most\s+[a-z]+\s+[a-z]+\s+in\s+[^.]*?\s+is\s+gone(?=\.)", f"{h[0].upper()}{h[1:]} stretches its neck and snatches the {ad} with its {'beak' if re.search('goose|duck|swan|raven|crow|magpie|heron|gull|parrot|hen|rooster', h) else 'teeth'}", y)
                x, gelen, hayvanli = y, gelen or f"the {ad}" in y and y != x, hayvanli or h in y.lower() and y != x
            if ad:
                y = re.sub(r"\bwhat\s+hangs\s+on\s+the\s+end\s+of\s+it\s+has\s+been\s+[^.]*(?=\.)", f"the {ad} hangs on the end of it", x)
                if re.search(r"\b(?:bell|gong)$", ad):
                    y = re.sub(r"\bis\s+allowed\s+to\s+be\s+(?:the\s+)?first(?=\.)", f"pulls the rope of the {ad}", y)
                    y = re.sub(r"\b(scrubs|polishes|wipes)\s+(?=until\b)", rf"\1 the {ad} ", y)
                if re.search(r"\bmirror$", ad):
                    y = re.sub(r"\b(kisses|wipes|breathes\s+on|taps|touches)\s+the\s+glass(?=\.)", rf"\1 the glass of the {ad}", y)
                if re.search(r"\b(?:ribbon|scarf|kite|flag|rope|shawl)$", ad):
                    if renk := re.search(rf"\b({_RENGIYLE})\b", tarif, re.I):
                        y = re.sub(rf"\band\s+the\s+{renk[1]}\s+begins\s+to\s+(?:write|draw|dance|sing|speak)(?=\.)", f"and the {ad} begins to curl through the air", y, flags=re.I)
                    y = re.sub(r"^A\s+circle,\s+a\s+(?:snake|wave|spiral)\b[^.]*(?=\.)", f"The {ad} draws a big circle and a wavy line in the air", y)
                    y = re.sub(r"\bpulls\s+it\s+in(?=,?\s+hand\s+over\s+hand\b)", f"pulls the {ad} in", y)
                if re.search(r"\bdough$", ad):
                    y = re.sub(r"^(?:It|The\s+dough)\s+goes\s+up\s+round\s+and\s+comes\s+down\s+rounder(?=\.)", f"{o_} tosses the {ad} spinning into the air", y)
                if re.search(r"\bbowl$", ad) and re.search(r"\btea\b", tarif):
                    y = re.sub(r"^Green\s+powder,\s+hot\s+water,\s+and\s+then\s+the\s+whisk\b[^.]*(?=\.)", f"{o_} whisks green powder and hot water in the {ad}", y)
                if re.search(r"\bball$", ad):
                    if not any(re.search(r"\bball\b", z) for z in c[:n] if _olay_mi(z, ortak)):
                        y = re.sub(r"^It\s+(?=(?:rolls|bounces|spins|drops|hits|flies)\b)", f"The {ad} ", y)
                        y = re.sub(r"^(He|She)\s+(bounces|dribbles|throws|kicks|shoots)\s+it\b", rf"\1 \2 the {ad}", y)
                    if re.search(r"\bhoop\b", metin, re.I):
                        y = re.sub(r"\bthe\s+rim\b(?!\s+of\b)", "the rim of the hoop", y)
                        y = re.sub(r"^The\s+net\s+says\s+it\b[^.]*(?=\.)", f"The {ad} drops through the net", y)
                        y = re.sub(r",\s+and\s+lets\s+go(?=\.)", ", and throws it", y)
                if ucan:
                    y = re.sub(r"^The\s+(sand|ground|grass|runway|earth|beach|water)\s+lets\s+go\s+of\s+(?:it|the\s+[a-z]+)(?=\.)", rf"The {ad} lifts off the \1 and flies low above it", y)
                    y = re.sub(r"^It\s+comes\s+down\s+hard(?:\s+on\s+one\s+(?:foot|leg|wheel|wing))?(?=\s|,)", f"The {ad} lands hard", y)
                    y = re.sub(r"^It\s+(?=(?:shakes|trembles|rolls|rattles|lifts|climbs|rises|tilts)\b)", f"The {ad} ", y)
                if not any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", z) for z in c[:n] if _olay_mi(z, ortak)):
                    y = re.sub(r"^((?:The\s+[a-z]+|He|She)\s+holds)\s+it\s+(?=up\s+between\s+(?:two|his|her)\b)", rf"\1 the {ad} ", y)
                    if s and n == ilk and not yanlar and not re.search(r"\b(?:rain|snow|fog|smoke|water|music|song|night|sun|moon)$", ad):
                        y = re.sub(r"^It\s+(?=(?:hangs|dangles|lands|lies|sits|sticks)\s+(?:from|on|in|over|to)\s+(?:the|his|her)\b)", f"The {ad} ", y)
                if not yanlar and _insan(sahneler[0][0]) == 1:          # "drinks it for him": boş minderdeki kişi kareye giriyor, kişi sorusu düşüyordu (Kyoto)
                    y = re.sub(r"\b(drinks|eats|finishes|reads)\s+it\s+for\s+(?:him|her|them)(?=\.)", r"\1 it", y)
                x, gelen = y, gelen or y != x and f"the {ad}" in y.lower()
            # 232. tur: "a blue tassel swings" (Kapalıçarşı'da anahtar), "something small and yellow" (trende bilet), "Tickets, says the hand under his nose", "With a dish towel and her whole back she turns" (kavanoz), "a piece of lawn" (yoga matı)
            if ad and (m := re.search(rf"\bwith\s+an?\s+((?:{_RENGIYLE})\s+([a-z]+))$", tarif.rstrip(".").strip(), re.I)):
                y = re.sub(rf"\ban?\s+{re.escape(m[1])}\b(?!\s+of\b|[-'’])", f"the {m[1]} of the {ad}", x, flags=re.I)
                x, gelen = y, gelen or y != x
            if ad and (m := re.search(rf"\bsomething\s+(?:small|big|round|long|flat)\s+and\s+({_RENGIYLE})\b", x)) and re.search(rf"\b{m[1]}\b", tarif, re.I) and not any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", z) for z in c[:n] if _olay_mi(z, ortak)):
                x, gelen = f"{x[:m.start()]}the {m[1]} {ad.split()[-1]}{x[m.end():]}", True
            if hayvanim:
                h = hayvanim[0]
                y = re.sub(r"(?<!by\s)\bthe\s+tail\b(?!\s+of\b|[-'’])", f"{h}'s tail", x) if not re.search(r"\b(?:kites?|comet|plane|airplane|fish|whale|coat|shirt)\b", f"{x} {ad}", re.I) and not any(w in _HAYVAN_ADI for w in re.findall(r"[a-z]+", x)) else x
                if not any(re.search(rf"\b{re.escape(h.split()[-1])}\b", z) for z in c[:n + 1] if _olay_mi(z, ortak)):
                    y = re.sub(r"\ba\s+(?:long\s+|furry\s+)?face\s+with\s+(?:long\s+(?:eyelashes|ears|whiskers)|whiskers|horns)\s+(?=(?:is|looks|appears|chews)\b)", f"{h} ", y)
                y = re.sub(r"^A\s+(?:long\s+)?((?:blue|pink|rough|purple)\s+)?tongue\s+(?:as\s+([a-z]+)\s+as\s+[^.,]*?\s+)?(?=(?:comes|reaches|takes|licks|slides)\b)", lambda m: f"{h[0].upper()}{h[1:]}'s long {m[1] or (m[2] + ' ' if m[2] else '')}tongue ", y)
                if re.fullmatch(rf"The\s+(?:[a-z]+\s+)?{re.escape(h.split()[-1])}\s+does\s+not\s+(?:recogni[sz]e|respect|believe\s+in|care\s+(?:about|for)|know)\s+[^.,]*\.", y) and n + 1 < len(c) and re.match(r"It\s", c[n + 1]):
                    y, c[n + 1] = "", f"{h[0].upper()}{h[1:]}{c[n + 1][2:]}"
                x, hayvanli = y, hayvanli or y != x and h in " ".join((y, *c[n + 1:n + 2])).lower()
            if (m := re.match(r"[A-Z][a-z]+,\s+says\s+the\s+hand\s+under\s+(his|her)\s+nose(?=\.)", x)) and (kisi := next(((a, t) for a, t in yanlar.items() if re.search(r"\b(?:conductor|inspector|guard|officer|waiter|waitress|teacher|nurse|clerk|guide)$", a)), None)):
                x = f"{kisi[0][0].upper()}{kisi[0][1:]} holds out a hand under {m[1]} nose{x[m.end():]}"
                _tarifi_gelsin(c, *kisi, ortak)
                n, ilk = c.index(m.string), next((i for i, z in enumerate(c) if _olay_mi(z, ortak)), ilk)
            if ad and (m := re.match(r"(He|She)\s+has\s+it\s+in\s+this\s+pocket,\s+or\s+in\s+that\s+one\b[^.]*(?=\.)", x)):
                x = f"{m[1]} searches {'her' if m[1] == 'She' else 'his'} pockets" + (f" while the {ad} flies out through the window" if re.search(r"\bleaving\s+through\s+the\s+window\b", m[0]) else "") + x[m.end():]
                gelen = gelen or f"the {ad}" in x
            if re.search(r"\b(?:jar|bottle)$", ad or ""):
                y = re.sub(r"^With\s+(an?\s+(?:[a-z]+\s+)?(?:towel|cloth|rag))\s+and\s+(?:his|her)\s+whole\s+(?:back|body|weight)\s+(he|she)\s+(?:turns|twists|pulls)(?=\.)", lambda m: f"{m[2].capitalize()} twists the lid of the {ad} with {m[1]}", x)
                x, gelen = y, gelen or y != x
            if re.search(r"\bmat$", ad or ""):
                y = re.sub(r"\bunrolls\s+an?\s+(?:piece|strip|patch)\s+of\s+(?:lawn|grass|sea|sky|green)\b", f"unrolls the {ad}", x)
                y = re.sub(r"^One\s+leg\s+goes\s+up\s+behind\s+(him|her)\b[^.]*(?=\.)", lambda m: f"{'He' if m[1] == 'him' else 'She'} stands on one leg on the {ad} and lifts the other leg high behind {m[1]}", y)
                x, gelen = y, gelen or y != x
            if re.search(r"\b(?:souffl[eé]|cake|bread|loaf|pie|dough|pudding)$", ad or "") and not any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", z) for z in c[:n] if _olay_mi(z, ortak)):
                y = re.sub(r"^(Through\s+the\s+[a-z ]+?,?\s+)it\s+is\s+getting\s+taller\s+than\s+[^.]*(?=\.)", rf"\1the {ad} rises high above the rim of its dish", x)
                y = re.sub(r"^It\s+(?=is\s+still\s+(?:standing|warm|whole|steaming)\b)", f"The {ad} ", y)
                y = re.sub(r"^(?:Two|Three|Four|Five|Six|Ten)\s+steps\s+from\s+(the\s+[a-z]+)\s+to\s+(the\s+[a-z]+)(?=\.)", rf"{o_} carries the {ad} from \1 to \2", y)
                x, gelen = y, gelen or y != x
            if m := re.search(r"\b(pen|radio)$", ad or ""):          # "The nib touches down", "one half of the earphone": eşya yalnız parçasıyla anılınca karede tarifi yoktu
                y = re.sub(r"\b(the\s+nib)\b(?!\s+of\b)" if m[1] == "pen" else r"\b(the\s+(?:earphones?|headphones?))\b(?!\s+of\b)", rf"\1 of the {ad}", x, count=1, flags=re.I)
                x, gelen = y, gelen or y != x
            if mektup:
                x = re.sub(r"^(He|She)\s+folds\s+it,\s+and\s+folds\s+it\s+again\b", r"\1 folds the letter twice", x)
                if any("envelope" in z or "folds the letter" in z for z in c[:n]):
                    x = re.sub(r"^(He|She)\s+puts\s+it\s+on\s+top\b", r"\1 puts the envelope on top", re.sub(r"^It\s+is\s+full\s+of\s+them(?=\.)", "The drawer is full of blank envelopes", x))
            if re.search(r"\btablet$", ad or "") and re.search(r"\bclay\b", tarif):
                y = re.sub(r"^The\s+(?:peace|treaty|law|war)\s+(?:with\s+[A-Z][a-z]+\s+)?is\s+as\s+(?:big|small)\s+as\s+an?\s+(?:hand|palm|brick|loaf)\b", f"{o_} holds the {ad} in one hand", x)
                y = re.sub(r"\bthe\s+corner\s+that\s+is\s+missing(?=\.)", f"the broken corner of the {ad}", y)
                x, gelen = y, gelen or y != x
            # 234. tur: "everything she owns under one arm" (bavul), "The chain swings from her fist" (usturlap), "One of them has come out of the oven" (tart), "a mistake eleven rows back" (atkı), "The wheel is no bigger than a fish scale" (saat), "The first piece" (Berlin'de çekiç)
            if ad:
                son_, y = ad.split()[-1], x
                adsiz = not any(re.search(rf"\b{re.escape(son_)}\b", z, re.I) for z in c[:n + 1] if _olay_mi(z, ortak))
                if adsiz:
                    if re.fullmatch(r"suitcase|bag|trunk|bundle|backpack|chest|sack", son_):
                        y = re.sub(r"\beverything\s+(?:he|she)\s+owns\b(?=\s+(?:under|in|on|over)\b)", f"the {ad}", y)
                        y = re.sub(r"\bsits\s+on\s+what\s+is\s+left\b", f"sits on the {ad}", y)
                    if m := re.search(r"\bon\s+an?\s+(?:[a-z]+\s+)?(chain|cord|string|ribbon)\b", tarif):
                        y = re.sub(rf"^The\s+{m[1]}\s+(swings|hangs|dangles)\s+from\s+(?=(?:his|her|the)\b)", rf"The {ad} \1 on its {m[1]} from ", y)
                    if re.fullmatch(r"tart|cake|pie|bread|loaf|cookie|biscuit|bun|pretzel|pizza|waffle|croissant|apple|orange|pomegranate|fig|peach|pumpkin|melon", son_):
                        y = re.sub(r"^One\s+of\s+them\s+(?=has\s+(?:come\s+out|burn[et]d?)\b)", f"The {ad} ", y)
                        y = re.sub(r"^(He|She)\s+(breaks|cuts|splits|tears)\s+it\s+in\s+(two|half)\b", rf"\1 \2 the {ad} in \3", y)
                        y = re.sub(r"\b(puts|places|lays|gives|holds|sets)\s+one\s+half\b(?!\s+of\b)", rf"\1 one half of the {ad}", y)
                        y = re.sub(r"\b(gets|wraps|puts)\s+both\s+arms\s+around\s+it\b", rf"\1 both arms around the {ad}", re.sub(r"\bsits\s+down\s+on\s+it(?=\.)", f"sits down on the {ad}", y))
                    if re.fullmatch(r"scarf|sweater|blanket|carpet|rug|shawl|sock|mittens?|kilim|tapestry|cardigan|hat", son_):
                        y = re.sub(r"^There\s+is\s+a\s+mistake\b[^.]*(?=\.)", f"There is one small wrong stitch in the {ad}", y)
                        y = re.sub(r"^The\s+(?:evening|night|day|week|winter)\s+runs\s+backwards\s+through\s+(his|her)\s+fingers(?=\.)", rf"The {ad} unravels row by row through \1 fingers", y)
                    if re.fullmatch(r"watch|clock", son_):
                        y = re.sub(r"^(He|She)\s+winds\s+it\b", rf"\1 winds the {ad}", y)
                        y = re.sub(r"^The\s+(wheel|spring|screw|cog)\s+is\s+no\s+bigger\s+than\s+an?\s+[a-z]+(?:\s+[a-z]+)?(?=[,.])", lambda m: f"{o_} holds a tiny {m[1]} of the {ad} in a pair of tweezers", y)
                    if re.fullmatch(r"hammer|pickaxe|chisel|mallet", son_) and re.search(r"\b(wall|rock|stone|ice)\b", sahneler[0][0] + " " + " ".join(z for z in c if z in ortak)):
                        y = re.sub(r"^The\s+first\s+piece\s+is\s+no\s+bigger\s+than\s+an?\s+[a-z]+(?=\.)", f"{o_} hits the wall with the {ad}, and a small piece breaks off", y)
                    if re.search(r"\b(?:iron|chisel|mallet)$", ad):
                        y = re.sub(r"\b(drives|hammers|pushes)\s+the\s+(rope|oakum|hemp)\s+into\s+the\s+(seams?|gaps?|cracks?)\b(?!\s+with\b)", rf"\1 the \2 into the \3 with the {ad}", y)
                    # 243. tur: "The backs of both hands under it" (hamur), "he goes looking for them with his palms" (sörf tahtası), "it disappears into a sleeve" (balina dişi), "Red, left, right, red" (fener)
                    if son_ == "dough":
                        y = re.sub(r"^You\s+should\s+be\s+able\s+to\s+read\b[^.]*\bthrough\s+it\b[^.]*(?=\.)", f"{o_} bends over the {ad} and looks closely at it", y)
                        y = re.sub(r"^The\s+backs\s+of\s+both\s+hands\s+under\s+it\b[^.]*?\b(he|she)\s+walks\s+around\s+the\s+table\b[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} walks around the table and stretches the {ad} on the backs of {'his' if m[1] == 'he' else 'her'} hands", y)
                    if son_ in ("board", "surfboard"):
                        y = re.sub(r"\band\s+(?:he|she)\s+goes\s+looking\s+for\s+them\s+with\s+(his|her)\s+palms(?=\.)", lambda m: f"and {'he' if m[1] == 'his' else 'she'} runs both palms over the {ad}", y)
                        y = re.sub(r"^A\s+breath\s+of\s+sandpaper\b[^.]*(?=\.)", f"{o_} sands the edge of the {ad} with a small piece of sandpaper", y)
                    if son_ == "lantern" and re.search(r"\b(?:railway|railroad|train)\b", metin):
                        y = re.sub(r"^Red,\s+left,\s+right,\s+red(?=\.)", f"{o_} swings the {ad} from side to side", y)
                    if son_ == "tooth" and "whale" in tarif:
                        y = re.sub(r"^(He|She)\s+is\s+allowed\s+to\s+do\s+one\s+(?:himself|herself)(?=\.)", f"The {tam_adi(sahneler[0][0])} scratches one wave into the {ad} with a needle", y)
                        y = re.sub(r"\bit\s+disappears\s+into\s+a\s+sleeve(?=\.)", f"the {tam_adi(sahneler[0][0])} hides the {ad} in {'her' if kadin_k else 'his'} sleeve", y)
                    # 242. tur: "Three cuts with the blade", "pulls them out on the peel" (fırıncı), "combs it" (zeytin), "has put it on the window sill" (lale soğanı), "One finger, lightly, in the middle" (davul)
                    y = re.sub(r"^(He|She)\s+has\s+put\s+it\s+(?=(?:on|in|under|beside)\s+the\b)", rf"\1 puts the {ad} ", y)
                    if son_ == "peel":
                        y = re.sub(r"^(?:Two|Three|Four)\s+cuts\s+with\s+the\s+blade\b[^.]*(?=\.)", f"{o_} cuts three lines into each loaf with a small razor blade", y)
                    if re.search(r"\bolive\s+(?:grove|trees?|orchard)\b", metin):
                        y = re.sub(r"^(He|She)\s+combs\s+it\b[^.]*(?=\.)", rf"\1 combs the branches of the olive tree{f' with the {ad}' if son_ == 'rake' else ''}", y)
                        y = re.sub(r"^(He|She)\s+rolls\s+it\s+between\s+(two|his|her)\s+fingers\b", r"\1 rolls one olive between \2 fingers", y)
                        y = re.sub(r"\bspits\s+the\s+future\s+of\s+the\s+[a-z]+\s+(?=over|into|onto)", "spits the olive stone ", y)
                    if son_ == "drum":
                        y = re.sub(r"^One\s+finger,\s+(?:lightly|softly|gently),\s+in\s+the\s+middle(?=\.)", f"{o_} taps the middle of the {ad} with one finger", y)
                    if son_ == "tube" and "neon" in metin:
                        y = re.sub(r"^Then\s+the\s+gas,\s+then\s+the\s+current\b[^.]*(?=\.)", f"The {ad} glows bright red in front of {'her' if kadin_k else 'him'}", y)
                    if son_ == "bulb" and "tulip" in tarif:
                        y = re.sub(r"^What\s+(?:he|she)\s+has\s+taken\b[^.]*\bbelieves\s+to\s+be\s+an?\s+[a-z]+(?=\.)", f"He holds the {ad} in his hand", y)
                    # 241. tur: "has already hidden it behind his back" (çini), "opens it where it falls open" (kitap), "She says nothing, and taps" (çekiç), "Over, under, around the thumb, pull" (ağ)
                    y = re.sub(r"\bhas\s+(?:already\s+)?hidden\s+it\s+behind\s+(his|her)\s+back\b", rf"holds the {ad} hidden behind \1 back", y)
                    if re.fullmatch(r"tile|stone|brick|mosaic", son_):
                        y = re.sub(r"\b(presses|pushes|sets)\s+it\s+into\s+(?=the\s+(?:wet\s+)?(?:plaster|mortar|clay|cement)\b)", rf"\1 the {ad} into ", y)
                    if re.fullmatch(r"book|diary|album|atlas|notebook", son_):
                        y = re.sub(r"\b(opens|bends|closes|leafs\s+through)\s+it\b(?:\s+where\s+it\s+falls\s+open\s+by\s+itself)?", rf"\1 the {ad}", y)
                    if son_ == "hammer":
                        y = re.sub(r"^(He|She)\s+(?:says\s+nothing,\s+and\s+)?taps,\s+and\s+the\s+(?:stone|rock)\s+lets\s+go\s+of\s+[^.]*(?=\.)", rf"\1 taps the rock with the {ad}, and a small piece of stone breaks off", y)
                    if son_ == "net":
                        y = re.sub(r"^Over,\s+under,\s+around\s+the\s+thumb,\s+pull(?=\.)", f"{o_} ties a knot in the torn {ad} with both hands", y)
                    # 240. tur: "He blows until his ears ring" (düdük), "The plane takes off a curl" (çello), "He draws it" (defter), "the wrong one" (kalas), "walks around it on tiptoe" (şeker kale)
                    if son_ == "whistle":
                        y = re.sub(r"^(He|She)\s+blows\s+until\b[^.]*(?=\.)", rf"\1 blows the {ad} with full cheeks", y)
                    if re.fullmatch(r"cello|violin|viola|guitar|lute", son_):
                        y = re.sub(r"^The\s+plane\s+takes\s+off\s+a\s+curl\b[^.]*(?=\.)", f"{o_} pushes a small hand plane along the {ad}, and a thin curl of wood comes off", y)
                    if re.fullmatch(r"notebook|sketchbook|diary", son_):
                        y = re.sub(r"^(He|She)\s+draws\s+it\s+without\s+moving\b[^.]*(?=\.)", rf"\1 draws in the {ad}", y)
                    if son_ == "plank":
                        y = re.sub(r"\b(?:the\s+letters\s+on\s+the\s+wood)\b", f"the red letter on the {ad}", y)
                        y = re.sub(r"\bsits\s+down\s+on\s+the\s+wrong\s+one(?=\.)", f"sits down on the {ad}", y)
                        y = re.sub(r"^It\s+fits(?=\.)", f"{o_} fits the {ad} into the gap", y)
                    if re.fullmatch(r"castle|cake|tower", son_):
                        y = re.sub(r"\bwalks\s+around\s+it\s+on\s+tiptoe\b", f"walks around the {ad} on tiptoe", y)
                        y = re.sub(r"^(The\s+[a-z]+)\s+only\s+wanted\s+to\s+know\s+whether\b[^.]*(?=\.)", rf"\1 stands in front of the {ad} with sugar on his lips", y)
                        y = re.sub(r"^(He|She)\s+breaks\s+off\s+the\s+(?:second|other|next)\s+one\b[^.]*(?=\.)", rf"\1 breaks one tower off the {ad}", y)
                    if re.fullmatch(r"rose|lily|tulip|orchid|flower", son_):
                        y = re.sub(r"^By\s+the\s+time\s+(he|she)\s+has\s+found\b[^.]*\bit\s+is\s+finished\s+being\s+a\s+bud(?=\.)", f"The {ad} is wide open, and {'she' if kadin_k else 'he'} bends over it", y)
                    # 239. tur: "One arm, two arms, and the rim is behind it" (ahtapot), "Half for me, half for you" (sandviç), "a small sun" (cam), "the colour of a frog" (çivit), "The red dot sits down on the water" (olta), "writes it down" (seyir defteri)
                    if hayvanim and re.search(r"\b(?:octopus|crab|lobster|eel|turtle|tortoise|frog|snail)$", hayvanim[0]):
                        y = re.sub(r"^One\s+arm,\s+two\s+arms,\s+and\s+the\s+rim\s+is\s+behind\s+it,\s+and\s+the\s+cobbles\s+are\s+wet\b[^.]*(?=\.)", f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} climbs over the rim of the {ad} and crawls away over the wet cobbles", y)
                    if re.search(r"\b(?:sandwich|bread|loaf|cake|bun|pretzel|apple|cookie|biscuit)$", ad):
                        y = re.sub(r"^Half\s+for\s+me,\s+half\s+for\s+you(?=\.)", f"{o_} breaks the {ad} in two and lays one half down", y)
                        if y != x and hayvanim and n + 1 < len(c):
                            c[n + 1] = re.sub(r"^It\b(?=\s+(?:\w+ly\s+)?(?:takes|eats|grabs|sniffs|snatches|carries)\b)", f"{hayvanim[0][0].upper()}{hayvanim[0][1:]}", c[n + 1])
                    if re.fullmatch(r"vase|bottle|bowl|glass|jug", son_) and re.search(r"\b(?:furnace|glassblower|glass\s+(?:studio|workshop))\b", metin, re.I):
                        y = re.sub(r"^One\s+tap,\s+and\s+it\s+lets\s+go\s+of\s+(?:him|her)(?=\.)", f"{o_} taps the {ad} off the end of the pipe", y)
                        y = re.sub(r"^The\s+neck\s+gets\s+longer\b[^.]*(?=\.)", f"The soft glass neck of the {ad} grows long and thin", y)
                    if re.fullmatch(r"cloth|fabric|dress|shawl|scarf", son_) and re.search(r"\bvats?\b", metin):
                        y = re.sub(r"^It\s+comes\s+out\s+of\s+the\s+vat\s+the\s+colou?r\s+of\s+an?\s+[a-z]+\b[^.]*(?=\.)", f"{o_} pulls the {ad} out of the vat, dripping wet and bright green", y)
                        y = re.sub(r"^From\s+the\s+edges\s+inwards\s+the\s+evening\s+comes\s+over\s+it\b[^.]*(?=\.)", f"The {ad}, still wet, turns dark blue from the edges inwards", y)
                        y = re.sub(r"^(He|She)\s+unties\s+the\s+last\s+knot,\s+and\s+there\s+they\s+are,\s+the\s+stars\b[^.]*(?=\.)", rf"\1 unties the last knot of the {ad}, and the {ad} opens out with white stars all over it", y)
                    if son_ == "rod" and "fishing" in tarif:
                        y = re.sub(r"^The\s+red\s+(?:dot|float)\s+sits\s+down\s+on\s+the\s+water\b[^.]*(?=\.)", f"The red float of the {ad} sits on the water", y)
                        y = re.sub(r"^It\s+nods\.?(?=$)", f"The red float of the {ad} bobs on the water.", y)
                        y = re.sub(r"^It\s+is\s+as\s+long\s+as\s+(his|her)\s+hand\s+and\s+[a-z]+(?=\.)", f"A small silver fish wriggles in {'her' if kadin_k else 'his'} hands", y)
                        y = re.sub(r"\b(?:wets\s+(?:his|her)\s+palms\s+first,\s+as\s+(?:he|she)\s+has\s+been\s+taught,\s+)?looks\s+it\s+in\s+the\s+eye,\s+and\s+opens\s+(his|her)\s+fingers(?=\.)", r"looks at the fish and opens \1 fingers", y)
                    if re.fullmatch(r"logbook|diary|journal|notebook", son_):
                        y = re.sub(r"^(He|She)\s+writes\s+it\s+down\b[^.]*(?=\.)", rf"\1 writes in the {ad}", y)
                    # 238. tur: "admires what she is carrying" (pasta), "The Pacific is still wet" (küre), "weighs less than a word" (tohum), "it says its name on the leather" (ustura), "so does the thing inside" (akordeon), "he has it under his arm" (somun)
                    y = re.sub(r"\b(admires|watches|sniffs|eyes|(?:looks|stares|points|smiles)\s+at)\s+what\s+(he|she)\s+is\s+(?:carrying|holding)(?=\.)", lambda m: f"{m[1]} the {ad} in {'his' if m[2] == 'he' else 'her'} hands", y)
                    if "glass dome" in tarif:
                        y = re.sub(r"\blooks\s+at\s+the\s+dome\s+and\s+then\s+at\s+(him|her)(?:,\s+and\s+then\s+at\s+the\s+dome)?(?=\.)", rf"looks up at the {ad} under its glass dome", y)
                    if re.fullmatch(r"tart|cake|pie|pizza|bread|loaf", son_):
                        y = re.sub(r"\bthere\s+are\s+((?:two|three|four|several)\s+(?:slices|pieces))\s+missing\b", rf"\1 of the {ad} are missing", y)
                    if son_ == "globe":
                        y = re.sub(r"^(?:The\s+)?(?:[A-Z][a-z]+)\s+is\s+still\s+wet(?=\.)", f"The paper on the {ad} is still wet", y)
                        y = re.sub(r"^([A-Z][a-z]+)\s+goes\s+on\s+in\s+(two|three)\s+halves(?=\.)", rf"{o_} lays a printed paper strip with the map of \1 on the {ad}", y)
                        y = re.sub(r"^(He|She)\s+gives\s+it\s+a\s+(push|spin|turn)(?=\.)", rf"\1 gives the {ad} a \2", y)
                    if re.fullmatch(r"seed|bean|acorn|nut", son_):
                        y = re.sub(r"^(On\s+the\s+[a-z]+\s+(?:day|morning|night))\s+there\s+is\s+a\s+crack(?=\.)", rf"The {ad} has a fine crack in it", y)
                        y = re.sub(r"^White,\s+thin,[^.]*\bit\s+lifts\s+its\s+head\b[^.]*(?=\.)", f"A thin white sprout rises out of the {ad}", y)
                    if re.fullmatch(r"razor|knife|blade", son_):
                        y = re.sub(r"^(He|She)\s+opens\s+it,\s+and\s+it\s+says\s+its\s+name\s+on\s+the\s+leather\b[^.]*(?=\.)", lambda m: f"{m[1]} opens the {ad} and strokes it along a leather strap", y)
                        y = re.sub(r"^Along\s+the\s+cheek\s+it\s+draws\s+a\s+clean\s+road\s+through\s+the\s+(?:snow|foam)(?=\.)", f"{o_} shaves {'her' if kadin_k else 'his'} own cheek with the {ad}, white foam on {'her' if kadin_k else 'his'} face", y)
                    if re.fullmatch(r"accordion|violin|guitar|trumpet|flute|cello|harp|drum", son_):
                        y = re.sub(r"^When\s+(he|she)\s+lifts\s+the\s+lid\s+it\s+lets\s+it\s+out,\s+and\s+so\s+does\s+the\s+thing\s+inside(?=\.)", lambda m: f"{m[1].capitalize()} lifts the lid of the biggest trunk, and the {ad} lies inside", y)
                        y = re.sub(r"^It\s+is\s+heavier\s+than\s+it\s+looks\s+and\s+it\s+bites(?=\.)", f"The {ad} lies heavy on {'her' if kadin_k else 'his'} knees", y)
                        y = re.sub(r"^The\s+[a-z]+\s+note\s+is\s+the\s+right\s+one(?=[.;])", f"{o_} plays the {ad}", y)
                    if re.fullmatch(r"bust|statue|sculpture|portrait", son_):
                        y = re.sub(r"^(?:For\s+an?\s+[a-z]+\s+)?(he|she)\s+has\s+been\s+sitting\s+opposite\s+(?:herself|himself)\b[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} sits facing the {ad}", y)
                        y = re.sub(r"^One\s+eye\s+is\s+missing(?=\.)", f"One eye of the {ad} is still unpainted", y)
                        y = re.sub(r"\btouches\s+the\s+(cheek|face|nose|chin)\s+that\b", rf"touches the \1 of the {ad} that", y)
                    if son_ == "bell" and hayvanim and re.match(rf"{re.escape(hayvanim[0])}\b[^.]*\bhas\s+found\s+the\s+only\s+ledge\b", y, re.I):
                        y = f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} stands on a narrow rock ledge of the cliff with the {ad} around its neck."
                    # 237. tur: "The seagull walks off with Giovanni" (dişli), "The little wheels go round" (teyp), "the string climbs up to its place" (yay), "One becomes two, two become four" (erişte), "the news runs behind her" (gazeteden uçurtma), "She pours from high up" (testi)
                    if re.fullmatch(r"gear|cog|wheel|screw|bolt", son_):
                        y = re.sub(r"\bhas\s+the\s+inside\s+of\s+it\s+spread\s+out\s+on\s+(an?\s+[a-z]+)", rf"kneels beside the {ad} and other iron parts on \1", y)
                        y = re.sub(r"^(With\s+the)\s+piece\s+(?=back\s+in\s+its\s+place\b)", rf"\1 {ad} ", y)
                        if hayvanim and n + 1 < len(c) and (m := re.match(rf"({re.escape(hayvanim[0][0].upper() + hayvanim[0][1:])}\s+(?:walks|runs|flies|hops)\s+off)\s+with\s+([A-Z][a-z]+)(?=\.)", y)) and c[n + 1].startswith(f"{m[2]} is the one that matters"):
                            y = f"{m[1]} with the {ad} in its {'beak' if set(re.findall('[a-z]+', hayvanim[0])) & _KUS_ADI else 'mouth'}{y[m.end():]}"
                    if re.search(r"\b(?:recorder|radio|projector|camera|gramophone)$", ad):
                        y = re.sub(r"^The\s+(?:little|two|small)\s+(?:wheels|reels)\s+(?:go|turn|spin)(?:\s+round)?(?=\.)", f"The small reels of the {ad} turn", y)
                        y = re.sub(r"\bthe\s+(?:machine|device)\b(?!['’-])", f"the {ad}", y, count=1)
                    if son_ == "bow":
                        y = re.sub(r"^(He|She)\s+has\s+talked\s+it\s+out\s+of\s+that\b[^.]*(?=\.)", rf"\1 shaves thin curls of wood off the {ad}", y)
                        y = re.sub(r"^(He|She)\s+steps\s+through,\s+leans,\s+and\s+the\s+string\s+climbs\s+up\s+to\s+its\s+place\b[^.]*(?=\.)", lambda m: f"{m[1]} bends the {ad} against {'his' if m[1] == 'He' else 'her'} leg and slips the string into its notch", y)
                        y = re.sub(r"\bdraws\s+it\s+to\s+(?:the\s+corner\s+of\s+)?(his|her)\s+(?:mouth|cheek|ear|chin)\b", rf"holds the {ad} up and draws its string back to \1 cheek", y)
                    if re.fullmatch(r"noodles|dough|spaghetti|pasta", son_):
                        y = re.sub(r"^One\s+becomes\s+two,\s+(?:and\s+)?two\s+become\s+four(?=\.)", f"{o_} stretches the {ad} between both hands", y)
                        y = re.sub(r"^At\s+[a-z ]+?\s+they\s+are\s+as\s+thin\s+as\s+[a-z]+(?=\.)", f"The {ad} hang in hair-thin strands between {'her' if kadin_k else 'his'} hands", y)
                        y = re.sub(r"^(He|She)\s+lifts\s+them\b", rf"\1 lifts the {ad}", y)
                    if son_ == "jug":
                        y = re.sub(r"^(He|She)\s+pours\s+from\s+high\s+up\b", rf"\1 pours from the {ad} held high", y)
                    if son_ == "calendar":
                        y = re.sub(r"\bputs\s+the\s+(?:last\s+)?(seal|stamp)\s+under\s+it(?=\.)", rf"presses the red \1 onto the {ad}", y)
                    # 236. tur: "out of the mud comes a mouth" (çan), "The swan has had no head since Tuesday" (dantel), "White snow comes off it" (sörf tahtası), "On the other side lies the merchant's thumb" (terazi), "the rest of it is sitting in a shop window" (kâse)
                    if re.fullmatch(r"bowl|vase|plate|jug|cup|pot|dish", son_):
                        y = re.sub(r"^[A-Z][a-z-]+\s+years\s+(he|she)\s+has\s+carried\s+(an?\s+[a-z]+)\s+in\s+(his|her)\s+(pocket|hand|bag),\s+and\s+today\s+the\s+rest\s+of\s+it\s+is\s+(?:sitting|standing|lying)\s+in\s+(an?\s+[a-z ]+?)(?=\.)",
                                   lambda m: f"{m[1].capitalize()} takes {m[2]} out of {m[3]} {m[4]}, and the {ad} with a piece missing from its rim stands in {m[5]}", y)
                        y = re.sub(r"^(He|She)\s+tries\s+it\s+against\s+the\s+rim\b[^.]*(?=\.)", rf"\1 holds the shard against the broken rim of the {ad}, and it fits", y)
                        y = re.sub(r"\b(eats?|drinks?)((?:\s+[a-z]+)?)\s+(?:out\s+of|from)\s+it\b", rf"\1\2 out of the {ad}", y)
                    if son_ == "bell":
                        y = re.sub(r"^According\s+to\s+(the\s+[a-z]+)\s+it\s+is\b[^.]*(?=\.)", lambda m: f"{m[1][0].upper()}{m[1][1:]} points at the {ad}", y)
                        y = re.sub(r"\b(out\s+of\s+the\s+[a-z]+\s+comes)\s+a\s+mouth,?\s+and\s+inside\s+the\s+mouth\s+a\s+tongue\b", rf"\1 the {ad}", y)
                        y = re.sub(r"^(?:In\s+the\s+end\s+)?(the\s+[a-z]+)\s+does\s+it,\s+with\s+its\s+beak,\s+once(?=\.)", lambda m: f"{m[1][0].upper()}{m[1][1:]} taps the {ad} with its beak", y, flags=re.I)
                    if re.fullmatch(r"lace|tapestry|embroidery|carpet|quilt|shawl|rug", son_):
                        y = re.sub(r"^Over,\s+under,\s+(?:pin|over|pull)(?=\.)", f"{'Her' if kadin_k else 'His'} fingers cross the threads of the {ad}", y)
                        y = re.sub(r"^The\s+([a-z]+)\s+has\s+had\s+no\s+(?:head|face|eyes|wings?)\s+since\s+[^.]*(?=\.)", rf"The \1 in the {ad} is only half finished", y)
                        y = re.sub(r"^What\s+(?:stays|remains)\s+is\s+mostly\s+air\b[^.]*(?=\.)", f"The finished {ad} lies on the pillow", y)
                    if re.fullmatch(r"surfboard|board|boat|canoe|paddle|oar", son_):
                        y = re.sub(r"^White\s+(?:snow|dust)\s+comes\s+off\s+it\b", f"White foam dust comes off the {ad}", y)
                    if re.fullmatch(r"scales?|balance", son_):
                        y = re.sub(r"^On\s+one\s+side\s+lies\s+the\s+([a-z ]+?),\s+(?:and\s+)?on\s+the\s+other\s+(?:side\s+)?(?:lies\s+)?(the\s+[a-z]+)['’]s\s+(thumb|finger|hand)(?=\.)", rf"The \1 lies in one pan of the {ad}, and \2 presses one \3 on the other pan", y)
                    if son_ == "triangle":
                        y = re.sub(r"^The\s+steel\s+(?=(?:turns|swings|hangs)\b)", f"The {ad} ", y)
                        y = re.sub(r"^It\s+is\s+no\s+bigger\s+than\s+a\s+raindrop\b[^.]*(?=\.)", f"{o_} strikes the {ad} once", y)
                    if son_ == "rake":
                        y = re.sub(r"^Grain\s+by\s+grain\b[^.]*(?=\.)", f"{o_} pulls the wet salt into a long white ridge with the {ad}", y)
                        y = re.sub(r"^(He|She)\s+signs\s+(?:his|her)\s+name\s+on\s+the\s+water\b[^.]*(?=\.)", rf"\1 draws the {ad} through the shallow water", y)
                    # 235. tur: "The diver pushes it up onto the last step" (sandık), "Three turns of the key" (müzik kutusu), "One sound ... and her head is suddenly lighter" (örgü), "He knocks, and waits" (peynir), "She unties one" (kipu)
                    if all(re.search(r"\bit\b", z) or _SESSIZ.fullmatch(z) for z in c[ilk:n] if _olay_mi(z, ortak)):
                        y = re.sub(r"^(The\s+[a-z ]+?\s+(?:pushes|pulls|drags|carries|lifts|brings|rolls))\s+it\s+(?=(?:up|onto|out|ashore|across|over)\b)", rf"\1 the {ad} ", y)
                        if not any(re.search(r"(?<=[a-z]s\s)it\b", z) for z in c[ilk:n] if _olay_mi(z, ortak)):          # "The coppersmith catches it with one foot. He turns it over": ikisini birden esyayi_ceviren adlandırır
                            y = re.sub(r"^(He|She)\s+(turns)\s+it\s+(?=over\b)|^(He|She)\s+(holds)\s+it\s+(?=out\s+with\s+both\s+hands\b)", lambda m: f"{m[1] or m[3]} {m[2] or m[4]} the {ad} ", y)
                        y = re.sub(r"^(He|She)\s+lays\s+it\s+(?=in(?:to|side)?\s+the\s+(?:envelope|box|drawer|suitcase|basket|bag)\b)", rf"\1 lays the {ad} ", y)
                    if re.search(r"\b(?:music box|clock|toy|robot|locomotive|carousel)$", ad):
                        y = re.sub(r"^(?:Two|Three|Four|One)\s+turns?\s+of\s+the\s+key\b[^.]*(?=\.)", f"{o_} turns the small key of the {ad}", y)
                    if son_ == "dough":
                        y = re.sub(r"^The\s+thinnest\s+(?:place|spot|part)\s+lets\s+[^.]*\bthrough(?=\.)", f"The {ad} is stretched so thin that light shines through it", y)
                    if son_ == "braid":
                        y = re.sub(r"^One\s+sound\b[^.]*\bhead\s+is\b[^.]*(?=\.)", f"The scissors cut through the {ad} close to {'his' if not kadin_k else 'her'} neck", y)
                    if son_ == "cheese":
                        y = re.sub(r"^(He|She)\s+knocks,?\s+and\s+(?:waits|listens)\b[^.]*(?=\.)", rf"\1 knocks on the {ad} and listens", y)
                        y = re.sub(r"^The\s+(?:little|thin|small)\s+(drill|iron|borer)\s+goes\s+in\s+and\s+comes\s+out\s+with\s+[^.]*(?=\.)", rf"{o_} pushes a thin \1 into the {ad} and pulls out a thin piece", y)
                    if son_ == "quipu":
                        y = re.sub(r"^(He|She)\s+unties\s+one(?=\.)", rf"\1 unties one knot of the {ad}", y)
                    if son_ == "book":
                        y = re.sub(r"\breads\s+the\s+(?:Arabic|Greek|Hebrew|Latin)\s+aloud\b", f"reads aloud from the {ad}", y)
                        y = re.sub(r"^(He|She)\s+writes\s+it\s+down\b", lambda m: f"{'The ' + tam_adi(sahneler[0][0]) if n and any(c[n - 1].startswith(f'T{a[1:]} ') for a in yanlar) and (m[1] == 'She') == bool(kadin_k) else m[1]} writes in the {ad}", y)
                    if son_ in ("brush", "paintbrush"):
                        y = re.sub(r"^Down,\s+(?:a)?round,?\s+and\b[^.]*(?=\.)", f"{o_} paints a curved {'gold ' if re.search(r'gold', metin) else ''}letter on the glass with the {ad}", y)
                    if re.fullmatch(r"chest|box|trunk|crate|safe", son_):
                        y = re.sub(r"^One\s+kick\s+from\s+(the\s+[a-z]+),\s+and\b[^.]*(?=\.)", lambda m: f"{m[1][0].upper()}{m[1][1:]} kicks the {ad}, and the lid flies open", y)
                    if tarif in c:
                        y = re.sub(r"\b(shows\s+(?:him|her|them)\s+how\s+to\s+(?:hold|use|open|wind|tie|play|throw|light))\s+it\b", rf"\1 the {ad}", y)
                if n and re.search(r"\ba\s+small\s+piece\s+breaks\s+off\b", c[n - 1]):
                    y = re.sub(r"^It\s+(?:jumps|falls|flies|drops)\s+into\s+(?=(?:the|his|her)\b)", "The piece lands in ", y)
                y = re.sub(r"^(He|She)\s+(holds|grips|takes)\s+the\s+end\s+of\s+it\b", rf"\1 \2 the end of the {ad}", y)
                if (rahip := [k for k in yanlar if re.search(r"\b(?:monk|priest|friar|abbot|bishop|imam|rabbi|hermit|pilgrim)$", k)]) and len(rahip) == 1:
                    y = re.sub(r"\bthe\s+holy\s+man\b", rahip[0], y)
                if son_ == "globe":
                    y = re.sub(r"^(He|She)\s+has\s+been\s+smoothing\s+it\b[^.]*(?=\.)", lambda m: f"{m[1]} smooths the wet paper on the {ad} with {'his' if m[1] == 'He' else 'her'} thumb", y)
                    y = re.sub(r"^(He|She)\s+holds\s+(his|her)\s+breath\s+over\s+the\s+seam\b[^.]*(?=\.)", r"\1 bends close over the seam", y)
                    y = re.sub(r"^(?:(?:Winter|Summer|Spring|Autumn)\b,?\s*)(?:(?:winter|summer|spring|autumn),?\s+)*and\s+for\s+a\s+while\s+(he|she)\b[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} watches it turn", y)
                if re.fullmatch(r"bread|loaf|cake|pie", son_):
                    y = re.sub(r"^In\s+the\s+end\s+(he|she)\s+has\s+it\s+under\s+(his|her)\s+arm\b", lambda m: f"{m[1].capitalize()} has the {ad} under {m[2]} arm", y)
                if re.fullmatch(r"suitcase|trunk|bag|box|crate|chest|basket", son_) and hayvanim:
                    y = re.sub(r"^What\s+comes\s+out\s+is\s+[^.]*(?=\.)", f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} climbs out of the {ad}", y)
                    hayvanli = hayvanli or y.startswith(f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} climbs out")
                y = re.sub(r"^(He|She)\s+holds\s+it\s+up\s+(?=(?:to|against)\s+the\s+(?:sky|sun|light|lamp|window)\b[^.]*\b(?:crack|glass|blue|glow|light)\w*\b)", rf"\1 holds the {ad} up ", y)          # 241. tur: çatlağı ışıkta görünen çini
                if re.search(r"\b(?:railway|railroad|train)\b", metin):
                    y = re.sub(r"^The\s+light\s+that\s+comes\s+around\s+the\s+bend\b[^.]*(?=\.)", "A train with one big bright headlight comes around the bend", y)
                if son_ == "strip" and re.search(r"\bperfume\b", metin):
                    y = re.sub(r"^(He|She)\s+writes\s+down\s+only\s+the\s+[a-z]+(?=\.)", rf"\1 smells the {ad} and writes in a small notebook", y)
                    y = re.sub(r"^(He|She)\s+holds\s+it\s+under\s+(?=(?:his|her)\s+(?:own\s+)?nose\b)", rf"\1 holds the {ad} under ", y)
                    y = "" if re.fullmatch(r"(?:A|An|Somebody\s+else['’]s)\s+(?:[a-z]+\s+)?[a-z]+\.|One\s+drop\s+(?:more|less)\b[^.]*\.", y) else y          # koku sözü: "A school bag. Somebody else's garden."
                if son_ == "pipe" and re.search(r"\borgan\b", metin):
                    y = re.sub(r"\bthe\s+lip\s+back\b", f"the dented lip of the {ad} back", y)
                    y = re.sub(r"\bputs\s+it\s+back\s+among\s+(?:the\s+others|its\s+(?:brothers|sisters))\b", f"puts the {ad} back among the other pipes", y)
                if son_ == "dough":
                    y = re.sub(r"\band\s+it\s+rolls\s+itself\s+up(?=[.,])", f"and the {ad} rolls up into a long roll", y)
                if son_ in ("board", "surfboard"):
                    y = re.sub(r"\bfrom\s+nose\s+to\s+tail(?=\.)", f"along the whole {ad}", y)
                if son_ == "peel":
                    y = re.sub(r"\b(pulls|lifts|slides)\s+them\s+out\s+(?=(?:on|with)\s+the\b)", r"\1 the round loaves out of the oven ", y)
                if re.search(r"\bolive\s+(?:grove|trees?|orchard)\b", metin):
                    y = re.sub(r"^It\s+rains\s+on\s+the\s+nets\b[^.]*(?=\.)", "Green and black olives drop onto the nets", y)
                if re.search(r"\bheadlamp\b", metin):
                    y = re.sub(r"^(He|She)\s+turns\s+the\s+lamp\s+off\b", lambda m: f"{m[1]} puts one hand on the headlamp on {'his' if m[1] == 'He' else 'her'} forehead", y)
                if re.fullmatch(r"castle|cake|tower", son_):
                    y = re.sub(r"^Now\s+there\s+are\s+(?:two|three|four)\s+towers\b[^.]*(?=\.)", f"One tower of the {ad} is broken off", y)
                if re.fullmatch(r"cello|violin|viola|guitar|lute", son_):
                    y = re.sub(r"\bputs\s+(his|her)\s+ear\s+where\s+the\s+shoulder\s+would\s+be\b[^.]*(?=\.)", rf"lays \1 ear against the {ad} and listens", y)
                if re.fullmatch(r"rose|lily|tulip|orchid|flower", son_):
                    y = re.sub(r"^A\s+wild\s+one\s+below,\s+a\s+noble\s+one\s+above\b[^.]*(?=\.)", f"{o_} ties two cut green stems together with a strip of raffia, {'her' if kadin_k else 'his'} knife beside them", y)
                    y = re.sub(r"^(He|She)\s+looks\.(?=$)", r"\1 bends down to the green stem.", y)
                    y = re.sub(r"^The\s+cut\s+has\s+closed\s+its\s+mouth(?=\.)", "The cut in the stem has healed", y)
                if son_ == "rod" and "fishing" in tarif:
                    y = re.sub(r"^It\s+nods\s+again,\s+and\s+then\s+it\s+isn['’]t\s+there\b[^.]*(?=\.)", f"The float sinks, and the {ad} bends down toward the water", y)
                if son_ == "quilt":
                    y = re.sub(r"^Under\s+(his|her)\s+hand\s+it\s+has\s+become\s+heavy\b[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} hand rests on the {ad}", y)
                    y = re.sub(r"^This\s+square\s+was\s+[^.]*(?=\.)", f"The {ad} is sewn from many old fabrics", y)
                    y = re.sub(r"^There\s+is\s+one\s+hole\s+left\s+in\s+the\s+middle(?=\.)", f"One square is still missing in the middle of the {ad}", y)
                if re.fullmatch(r"vase|bottle|bowl|glass|jug", son_) and re.search(r"\b(?:furnace|glassblower|glass\s+(?:studio|workshop))\b", metin, re.I):
                    y = re.sub(r"^At\s+the\s+end\s+of\s+the\s+pipe\s+hangs\s+a\s+small\s+sun(?=\.)", "A small glowing ball of molten glass hangs at the end of the long pipe", y)
                    y = re.sub(r"^(He|She)\s+breathes\s+into\s+it,\s+and\s+it\s+grows\s+a\s+belly(?=\.)", r"\1 blows into the pipe, and the glowing glass swells", y)
                    y = re.sub(r"^Turn,\s+turn,\s+never\s+stop(?=\.)", f"{o_} turns the pipe", y)
                    y = re.sub(r"^It\s+stands\s+on\s+its\s+own\s+for\s+the\s+first\s+time\b[^.]*(?=\.)", f"The {ad} stands on the table, and the firelight shines through it", y)
                if re.fullmatch(r"horn|cup|mug|goblet|bowl", son_):
                    y = re.sub(r"\bholds\s+it\s+a\s+moment\s+longer\b[^.]*\bsmells\s+it\b[^.]*(?=\.)", f"holds the {ad} under his nose and smells it", y)
                if son_ == "seed" and re.match(rf"(?:The\s+{re.escape(ad)}|It)\s+is\s+older\s+than\s+[^.]*\.", y):
                    y = ""
                    if n + 1 < len(c):
                        c[n + 1] = re.sub(r"^(He|She)\s+(lays|puts|holds|places)\s+it\b", rf"\1 \2 the {ad}", c[n + 1])
                if re.match(rf"(?:The\s+{re.escape(ad)}|It)\s+was\s+(?:his|her)\s+[a-z]+['’]s,\s+and\s+it\s+has\s+never\b[^.]*\.", y) and n + 1 < len(c):
                    y = ""
                if son_ == "bust":
                    y = re.sub(r"\bback\s+and\s+forth\s+between\s+the\s+two\b", f"back and forth between {'her' if kadin_k else 'him'} and the {ad}", y)
                if son_ == "kite":
                    y = re.sub(r"\bthe\s+news\s+runs\s+behind\s+(him|her)\b[^.]*(?=\.)", rf"the {ad} drags behind \1 through the grass", y)
                    y = re.sub(r"^High\s+up\s+(?:there\s+)?it\s+is\s+no\s+bigger\s+than\s+an?\s+[a-z]+(?=\.)", f"The {ad} flies high up in the sky, tiny", y)
                if re.search(r"\btuning\b", metin):
                    y = re.sub(r"^It\s+beats\s+like\s+an?\s+[a-z]+\b[^.]*,\s+and\s+(his|her)\s+wrist\s+moves\b[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} hand turns a tuning pin of the piano very slightly", y)
                if son_ == "rake":
                    y = re.sub(rf"^The\s+{re.escape(ad)}\s+goes\s+out,\s+lies\s+down,\s+(?:and\s+)?comes\s+back\s+with\s+", f"{o_} pulls the {ad} back with ", y)
                if son_ == "surfboard":
                    y = re.sub(r"^It\s+stands\s+still\s+for\s+a\s+second\b[^.]*?,\s+and\s+then\s+it\s+goes(?=\.)", "It floats still for a second and then glides away", y)
                if son_ == "dough":
                    y = re.sub(r"^(He|She)\s+lets\s+it\s+talk\b[^.]*\bfist\s+into\s+[^.]*(?=\.)", rf"\1 pushes one fist into the middle of the {ad}", y)
                if re.fullmatch(r"watch|clock|radio|shell|phone", son_):
                    y = re.sub(r",\s+because\s+(?:one|you|he|she)\s+do(?:es)?\s+not\s+need\s+them\s+(?:for\s+listening|to\s+listen)(?=\.)", f" and holds the {ad} to {'her' if kadin_k else 'his'} ear", y)
                if re.fullmatch(r"scarf|sweater|blanket|shawl|sock|mittens?|cardigan", son_):
                    y = re.sub(r"^(Then\s+(?:he|she)\s+pulls)(?=\.)", r"\1 the loose thread", re.sub(r"\bfinds\s+the\s+(?:lentil|mistake)\b", "finds the wrong stitch", y))
                x, gelen = y, gelen or y != x and f"the {ad}" in y.lower()
            if re.search(r"\bsalt\b", metin):
                x = re.sub(r"\btakes\s+a\s+pinch\s+(?=and\b)", "takes a pinch of salt ", x)
            # "There are two plates on the table. She has the second in her apron before the boots reach the third step" (Bretanya'da fener, 1944)
            if n and (m := re.match(r"(He|She)\s+has\s+the\s+second\s+in\s+(his|her)\s+(apron|pocket|sleeve|bag)\b[^.]*(?=\.)", x)) and (iki_ := re.search(r"\btwo\s+([a-z]+?)s\b", c[n - 1])):
                x = f"{m[1]} hides one {iki_[1]} in {m[2]} {m[3]}{x[m.end():]}"
            if m := re.search(r"\b(carousel|mill\s+wheel|water\s+wheel|windmill)\b", sahneler[0][0] + " " + " ".join(ortak)):
                x = re.sub(r"\bsomething\s+(?:wooden|big|heavy|old)\s+(?=(?:begins|starts)\s+to\s+(?:turn|move)\b)", f"the {m[1]} ", x)
            x = re.sub(r"\bset\s+off\s+on\s+their\s+own(?=\.)", "float away on the water" if re.search(r"\b(?:canal|river|sea|flooded|lake|water)\b", metin) else "slide away", x)
            if hayvanim and re.search(rf"\b(?:{'|'.join(_KUS_ADI)})\b", hayvanim[0]):
                x = re.sub(rf"\b({re.escape(hayvanim[0][4:])})\s+has\s+(?:saved|rescued|stolen|found)\s+((?:one|a|the)\s+[a-z]+)\b", r"\1 holds \2 in its beak", x)
            # 233. tur: "He tries the left knee" (kukla), "the longest one off the rail" (duvak), "It waves" (süt dişi), "Into the bucket" (nal), "Something small has fallen asleep on his vest" (yarasa), "The girl has it behind her back" (tablet)
            if ad and (m := re.search(r"\b(puppet|marionette|doll|tooth|horseshoe|tablet|flare|helmet)$", ad)):
                y, k_ = x, m[1]
                if k_ in ("puppet", "marionette", "doll"):
                    y = re.sub(r"\b(?:tries|bends|tests|moves|oils|sands|paints|lifts)\s+the\s+(?:left|right)\s+(?:knee|arm|leg|elbow|hand|foot|wrist)\b(?!\s+of\b|['’-])|\b(?:on|to|into)\s+the\s+(?:left|right)\s+(?:knee|arm|leg|elbow|hand|foot|wrist)\b(?!\s+of\b|['’-])", rf"\g<0> of the {ad}", y, count=1)
                    y = re.sub(r"\b(?:lifts|raises|takes)\s+the\s+(?:cross\s+of\s+wood|wooden\s+cross|cross)(?=\.)", f"lifts the {ad} by its wooden control bar", y)
                elif k_ == "tooth":
                    y = re.sub(r"\bhas\s+held\s+on\s+since\s+[A-Z][a-z]+\b[^.]*(?=\.)", "is loose and hangs by a thread", re.sub(r"^It\s+waves(?=\.)", "It wobbles", y))
                    y = re.sub(r"\bties\s+one\s+end\s+to\s+(?=(?:it|the\s+tooth)\b)", "ties one end of a long thread to ", y)
                elif k_ == "horseshoe":
                    y = re.sub(r"^Into\s+the\s+(bucket|trough|barrel|water)(?=\.)", lambda m: f"{o_} dips the glowing {ad} into the {m[1]}{'' if m[1] == 'water' else ' of water'}", y)
                    y = re.sub(r"^(Under\s+(?:each|every)\s+blow)\s+it\b", rf"\1 the {ad}", y)
                elif k_ == "tablet":
                    y = re.sub(r"\b(runs|walks|crawls|climbs)\s+over\s+the\s+(?:king|queen|emperor)['’]s\s+[a-z]+,\s+[^.]*\bstops\s+at\s+[^.]*(?=\.)", r"\1 along the shelf over the clay tablets and stops", y)
                elif k_ == "flare":
                    y = re.sub(r"\bpulls\s+(?:off\s+)?the\s+cap(?=\.)", f"pulls the cap off the {ad}, and it burns bright red", y)
                else:
                    y = re.sub(r"\bthe\s+crest\b(?!\s+of\b|['’-])", f"the crest of the {ad}", y, count=1, flags=re.I)
                x, gelen = y, gelen or y != x and f"the {ad}" in y
            if ad and (m := re.search(r"\bthe\s+(long|small|old|white|big|heavy|thin|tall)(?:er|g?est|est)\s+one\b(?!\s+(?:of|in)\b)", x)) and re.search(rf"\b{m[1]}\b", tarif, re.I):
                x, gelen = f"{x[:m.start()]}the {ad}{x[m.end():]}", True
            if ad and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", " ".join(z for z in c[:n + 1] if _olay_mi(z, ortak)), re.I):
                y = re.sub(r"\bsomething\s+no\s+(?:bigger|larger)\s+than\s+an?\s+(?:grain\s+of\s+[a-z]+|[a-z]+)\b", f"the {ad}", x)
                y = re.sub(r"\bhas\s+it\s+behind\s+(his|her)\s+back\b", rf"hides the {ad} behind \1 back", y)
                x, gelen = y, gelen or y != x
            # "In front of the mirror she holds it to her hair ... and the lace swings after her" (duvak)
            if ad and n == ilk and tarif in c and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", x, re.I):
                x = re.sub(r"^((?:(?:In|At|By|On|Before|Under)\s+[^,.]*?,?\s+)?(?:he|she)\s+(?:holds|lifts|presses))\s+it(?=\s+(?:up\s+)?(?:to|against)\s+(?:his|her)\s+(?:hair|face|cheek|chest|heart|body|shoulders?|nose)\b)", rf"\1 the {ad}", x, flags=re.I)
            if re.search(r"\bveil$", ad or "") and re.search(r"\blace\b", tarif):
                y = re.sub(r"\bthe\s+lace\b(?!\s+(?:veil|of|curtains?|tablecloth|dress|gloves?|collar)\b|['’-])", "the lace veil", x)
                x, gelen = y, gelen or y != x
            if re.search(r"\bman\b" if not kadin_k else r"\bwoman\b", sahneler[0][0].split(",")[0]):          # "At roll call one man stands without a helmet" (Roma kampı): kahramanın kendisidir
                x = re.sub(rf"^((?:At|In|On|During)\s+[^,.]*?,?\s+)?one\s+({'woman' if kadin_k else 'man'})\s+(?=(?:stands|sits|stays|waits|kneels)\b)", lambda m: f"{m[1] or ''}{'the' if m[1] else 'The'} {m[2]} ", x, flags=re.I)
            if hayvanim and not any(re.search(rf"\b{re.escape(hayvanim[0].split()[-1])}\b", z) for z in c[:n + 1] if _olay_mi(z, ortak)):
                y = re.sub(r"^Something\s+(?:small|warm|heavy|soft|furry|tiny)\s+(?=(?:has\s+fallen\s+asleep|is\s+(?:asleep|sleeping|breathing)|sleeps|snores|breathes|purrs|curls\s+up)\b)", f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} ", x)
                x, hayvanli = y, hayvanli or y != x
            # 253. tur: "It comes down for the leaf" (kasaların üstündeki keçi), "snips the bandage" ve "throws her arm up and the weight is gone" (sargılı kartal), "from its saddle" (Petra'daki deve)
            # "They eat bread on the porch. It licks its paws" (arıcı, kızı ve ayı): "they"nin kim olduğu sonra yazılır; burada yalnız ayının tarifi gelince kız düşüyordu
            # "It climbs down from its pole" (buğday tarlasında korkuluk ve karga): kahraman insan değilse "it" odur
            if hayvanim and insan_kahraman and not any(re.match(r"They\b", z) or re.search(rf"\b{re.escape(hayvanim[0].split()[-1])}\b", z) for z in c[:n + 1] if _olay_mi(z, ortak)):
                y = re.sub(r"^It\s+(?=(?:(?:comes|climbs|jumps|hops)\s+(?:down|out|over|back)\s+(?:for|to|from|and)|(?:lands|perches|settles)\s+on\s+(?:his|her)\b|trots|hops|creeps|gallops|sniffs|licks|chews|nibbles|barks|bleats|growls|purrs|yawns)\b)", f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} ", x)
                x, hayvanli = y, hayvanli or y != x
            for kisi, kilik in yanlar.items():
                if (m := re.search(r"\bbandaged\s+(leg|wing|paw|ear|foot|hand|arm|knee|head)\b", kilik, re.I)) and not re.search(r"\bbandage\s+(?:on|around|from|over|of)\b", x):
                    x = re.sub(r"\b(snips|cuts|unwinds|unwraps|removes|changes|checks|loosens|unties|undoes|peels\s+off|takes\s+off|lifts)\s+the\s+bandage\b(?!\s+[a-z]+ing\b)", rf"\1 the bandage on {kisi}'s {m[1].lower()}", x, count=1)
            if re.search(r"\bthe\s+weight\s+is\s+gone\b", x):
                kus = hayvanim[0] if hayvanim and re.search(rf"\b(?:{'|'.join(_KUS_ADI)})\b", hayvanim[0]) else ""
                x = re.sub(r",?\s+and\s+(?:then\s+)?the\s+weight\s+is\s+gone(?=\.)", f", and {kus} flies off it" if kus and re.search(r"\b(?:arm|glove|hand|fist|wrist)\b", x) else "", x)
            if not hayvanim and (m := re.search(r"(?<!on\s)(?<!in\s)\bits\s+(saddle|saddlebags?|reins|bridle|halter|hump)\b", x)) and not re.search(rf"\b(?:{_EYERLI})s?\b", x, re.I) and (
                    binek := next((k[1].lower() for z in [*reversed(c[:n]), *(s and reversed(sahneler[s - 1]) or ()), *ortak] if (k := re.search(rf"\b({_EYERLI})s?\b", z, re.I))), "")):
                x = f"{x[:m.start()]}the {binek}'s {m[1]}{x[m.end():]}"
            # "lifts the lamp to see his face. It is blue with cold" (Cornwall feneri): yüz mavi çizilir
            if (m := re.match(r"It\s+is\s+(?:blue|white|grey|gray|pale)\s+with\s+cold(?=\.)", x)) and n and (k := re.search(r"\b(his|her)\s+face\.?$", c[n - 1])):
                x = f"{k[1].capitalize()} face is pale with cold{x[m.end():]}"
            x = re.sub(r"\b((?:face|cheeks|skin|nose|hands?|fingers)\s+(?:is|are|has\s+turned|have\s+turned|turns?))\s+blue\s+(?=with\s+(?:the\s+)?cold\b)", r"\1 pale ", x)
            # "He pulls it out by the ribbon" (mavi kurdeleli anahtar): çekilen ana eşyanın kendisidir
            if ad and (m := re.search(r"\b(pulls|lifts|drags|draws|hauls|swings|holds|carries|picks)\s+it\s+((?:out|up|along|in|down)\s+)?by\s+the\s+(ribbon|cord|string|strap|handle|chain|loop)\b(?!\s+of\b)", x)) and re.search(rf"\b{m[3]}\b", tarif):
                x, gelen = f"{x[:m.start()]}{m[1]} the {ad} {m[2] or ''}by its {m[3]}{x[m.end():]}", True
            if ad and re.search(r"\bglass\b", tarif) and re.search(r"\bfurnace\b", metin, re.I) and not any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", z) for z in c if _olay_mi(z, ortak)):
                x = re.sub(r"\bthe\s+stem\b(?=\s+(?:bends|sags|droops|twists|leans|cracks)\b)", "the hot glass stem", x)
            # 255. tur: "lowering the jug on its rope" (sarnıçtaki tilki; ip tilkinin sanılıyordu), "and blows, his cheeks swelling" (bakır boru), "It lifts off over the waves" (pelikan)
            if ad and re.search(rf"\b{re.escape(ad.split()[-1])}\b", x):
                x = re.sub(rf"\b({re.escape(ad.split()[-1])}\s+(?:(?:down|up|slowly|back)\s+)?)(?:on|by|from)\s+its\s+(?:long\s+)?(rope|chain|cord|string)\b", r"\1on a long \2", x)
            if re.search(r"\b(?:horn|flute|trumpet|whistle|trombone|bugle|clarinet|ocarina|conch|bagpipes?|saxophone|oboe|recorder|ney)$", ad or "") and not any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", z) for z in c[:n + 1] if _olay_mi(z, ortak)):
                y = re.sub(r"\b(blows)(?=,|\s+and\b|\s+(?:again|once|hard|harder|softly)\b|\.)", rf"\1 into the {ad}", x, count=1)
                x, gelen = y, gelen or y != x
            if hayvanim and re.search(rf"\b(?:{'|'.join(_KUS_ADI)})\b", hayvanim[0]) and not re.search(r"\b(?:kite|plane|airplane|balloon|drone|helicopter|glider|rocket|lantern|feather|hat|umbrella)\b", f"{ad} {x}"):
                y = re.sub(r"^It\s+(?=(?:lifts\s+off|takes\s+off|takes\s+to\s+the\s+(?:air|sky)|flies|soars|flaps|glides)\b)", f"{hayvanim[0][0].upper()}{hayvanim[0][1:]} ", x)
                x, hayvanli = y, hayvanli or y != x
            # 254. tur: "She has it by the green band" (uçan şapka), "He goes in" (sele kapılan dana), "He reads the line twice" (gözlemevi), "It sinks" (terazi), "gives it back to him" (boynuz yay), "touches the rims together" (iki fincan)
            if ad and (m := re.match(r"(He|She|The\s+[a-z]+(?:\s+[a-z]+)?)\s+(?:has|has\s+got|gets)\s+it\s+by\s+the\s+((?:[a-z]+\s+)?([a-z]+))(?=[.,])", x)) and re.search(rf"\b{m[3]}\b", tarif):
                x, gelen = f"{m[1]} holds the {ad} by its {m[2]}{x[m.end():]}", True
            if (m := re.match(r"(He|She|The\s+[a-z]+(?:\s+[a-z]+)?)\s+(goes|jumps|dives|wades|steps)\s+in(?=\.)", x)) and (su := next((k[1] for z in reversed(c[:n]) if _olay_mi(z, ortak) and (k := re.search(r"\b(?:in|into|across|on)\s+the\s+(?:[a-z]+\s+)?(river|lake|sea|water|stream|pool|canal|pond)\b", z))), "")):
                x = f"{m[1]} {'wades' if m[2] == 'goes' else m[2]} into the {su}{x[m.end():]}"
            x = re.sub(r"\b(goes|is|pulls|stands)\s+(tight|taut|stiff)\s+as\s+an?\s+[a-z]+(?=[.,])", r"\1 \2", x)
            if re.search(r"\b(?:notebook|diary|journal|ledger|logbook|letter|manuscript|book)$", ad or "") and not (ad.endswith("letter") and re.search(r"\b(?:metal|lead|iron|brass|bronze|wooden|block|type|tile)\b", tarif)) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", x):
                y = re.sub(r"\b(reads|rereads|underlines|crosses\s+out)\s+the\s+((?:last|first|same|next)\s+)?(line|word|sentence|page|number|name)\b(?!\s+(?:of|in|on)\b|['’-])", rf"\1 the \2\3 in the {ad}", x)
                x, gelen = y, gelen or y != x
            x = re.sub(r"\bone\s+star\s+is\s+where\s+no\s+star\s+should\s+be(?=\.)", "one star shines much brighter than all the rest", x)
            if re.match(r"It\s+(?:sinks|tips|drops|dips|rises)\b(?=[.,])", x) and n and (m := re.search(r"\b(?:in|into|on|onto)\s+(?:one|the)\s+(?:other\s+|left\s+|right\s+)?pan\.?$", c[n - 1])):
                x = f"The pan{x[2:]}"
            if re.search(r"\bcup\b", " ".join(z for z in c[:n + 1] if _olay_mi(z, ortak))):
                x = re.sub(r"\btouches\s+(?:the\s+|their\s+)?rims\s+together\b", "touches the two cups together", x)
            # 257. tur: "presses it into the gap with tweezers" (müzik kutusunun kopan dişi), "threads the film onto the spool ... The back clicks shut" (körüklü makine), "the pulp settles into an even skin" (kâğıtçı)
            if ad and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", " ".join(z for z in c[:n + 1] if _olay_mi(z, ortak)), re.I):
                y = x
                if re.search(r"\b(?:broken|missing|snapped|lost|chipped)\s+(?:tooth|gear|cog|key|stone|tile|piece|spoke|rung|plank|pin|shard)\b", " ".join(z for w in sahneler[:s + 1] for z in w), re.I):
                    y = re.sub(r"\b(into|in)\s+the\s+(gap|empty\s+(?:space|slot|socket))(?=\s+with\b|[.,;])", rf"\1 the \2 in the {ad}", y)
                if ad.endswith("camera"):
                    y = re.sub(r"\b(onto|on|around)\s+the\s+spool(?=[.,;])", rf"\1 the spool of the {ad}", y)
                x, gelen = y, gelen or y != x
            if (ad or "").endswith("camera"):
                x = re.sub(r"^The\s+back(?=\s+(?:clicks|snaps|swings|closes)\b)", f"The back of the {ad}", x)
            x = re.sub(r"\b(into|forms)\s+an?\s+(even|thin|smooth|pale|white|fine)\s+skin(?=[.,;]|\s+(?:on|over|across)\b)", lambda m: f"{m[1]} {'an' if m[2] == 'even' else 'a'} {m[2]} layer", x) if re.search(
                r"\b(?:pulp|milk|paint|glue|ice|wax|plaster|varnish|dough|batter)\b", x) else x
            # 256. tur: "winds a strand of green thread around both" (sera), "a drop of molten blue", "into its heart" (Murano), "slices an onion into thin moons", "takes one away, then puts it back" (lokanta)
            if re.search(r"\baround\s+(?:them\s+)?both(?=[.,;])", x) and (m := re.search(r"\b(?:sliding|slides|laying|lays|placing|places|setting|sets|pressing|presses|standing|stands)\s+(?:an?|the)\s+((?:[a-z]+\s+)?[a-z]+)\s+"
                                                                                       r"(?:beside|against|along|alongside|next\s+to)\s+(?:its|the)\s+((?:[a-z]+\s+)?[a-z]+)(?=[.,;])", " ".join(z for z in c[:n] if _olay_mi(z, ortak)))):
                x = re.sub(r"\baround\s+(?:them\s+)?both(?=[.,;])", f"around the {m[2]} and the {m[1]}", x)
            x = re.sub(rf"\bmolten\s+({_RENK_SOZU})(?=[.,;]|\s+(?:at|on|in)\b)", r"molten \1 glass", x) if re.search(r"\bglass(?:blower|maker|works?)?\b", " ".join(ortak)) else x
            if re.search(r"\bglass|\b(?:clay|dough|wax|metal|gold|silver|bronze|stone|wood)\b", x):
                x = re.sub(r"\b(press(?:es|ing)|push(?:es|ing)|plac(?:es|ing)|drop(?:s|ping)|set(?:s|ting)|tuck(?:s|ing))\s+([^.,;]*?)\s+into\s+its\s+heart\b", r"\1 \2 into its center", x)
            x = re.sub(r"\b(slic(?:es|ing)|cut(?:s|ting)|chop(?:s|ping))\s+([^.,;]*?)\s+into\s+((?:thin|fine|neat|pale|even)\s+)?(?:half-?\s?)?moons\b", r"\1 \2 into \3curved slices", x)
            x = re.sub(r",\s+then\s+takes\s+(?:one|it|the\s+second\s+one)\s+(?:away|back|off),?\s+(?:and\s+)?then\s+puts\s+it\s+back(?=[.,;])", "", x)
            # 258. tur: "the cage door swinging open behind her" (Mardin'de güvercin), "He rubs in small circles" (fener camı), "slides the peel under the loaf ... tears off the heel" (gece fırını: meyve kabuğu ve ayakkabı topuğu çizilir)
            tumu = " ".join(z for z in c if _olay_mi(z, ortak))
            if ad == "birdcage" or ad.endswith(" birdcage"):
                x = re.sub(r",\s+the\s+(?:bird)?cage\s+door\s+(swinging|hanging|banging|flapping)\s+open\s+behind\s+(him|her)(?=\.)", lambda m: f" with the {ad} in {'his' if m[2] == 'him' else 'her'} hand, its door {m[1]} open", x)
                x = re.sub(r"\b(the|his|her)\s+cage\b", rf"\1 {ad}", x)
                gelen = gelen or f"the {ad}" in x
            if re.search(r"\b(?:cloth|rag|sponge|chamois|towel)$", ad) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", tumu) and (m := re.match(r"(He|She|The\s+(?:[a-z]+\s+)?[a-z]+)\s+(rubs|wipes|polishes|scrubs)\s+(?=in\s+(?:small|slow|tight|wide|neat)\s+circles\b)", x)):
                x, gelen = f"{m[0]}with the {ad} {x[m.end():]}", True
            if re.search(r"\b(?:loaf|loaves|bread|bakery|baker|pizza)\b", metin, re.I):
                x = re.sub(r"(?<!\bof\s)\b(the|a|his|her)\s+(?:long\s+)?(?:wooden\s+)?peel\b(?=\s+(?:under|beneath|into|in|onto|out|toward|from|with|against|deep|back)\b|[.,;])", lambda m: f"{m[1]} long flat wooden bread shovel", x)
                if re.search(r"\bpeel$", ad) and not re.search(r"\b(?:kni(?:fe|ves)|razor|scissors|axe|cuts?|scores?|slices?)\b", metin, re.I):
                    x = re.sub(r"\b(the\s+blade)\b(?!\s+of\b|['’-])", r"\1 of the bread shovel", x)
                x = re.sub(r"\b(tears|cuts|breaks|slices|pulls|twists|tearing|cutting|breaking|slicing)\s+(off\s+)?(the|a)\s+heel\b(?!\s+of\s+(?:his|her|the\s+(?:hand|boot|shoe))\b)(\s+of\s+(?:the\s+)?(?:bread|loaf))?", r"\1 \2\3 crusty end of the loaf", x)
            if m := re.search(r"\b(starter|dough|batter)\b", " ".join(z for w in sahneler[:s + 1] for z in w if _olay_mi(z, ortak)), re.I):
                x = re.sub(r"\b(drops|drop)\s+a\s+(?:little\s+|small\s+|tiny\s+)?bit\s+(?=(?:in|into|onto|on)\b)", rf"\1 a small bit of the {m[1].lower()} ", x)
            if re.match(r"It\s+(?:floats|sinks)\.$", x) and n and re.search(r"\b(?:into|in)\s+(?:a|the)\s+(?:bowl|glass|cup|bucket|basin|tub|jar)\s+of\s+(?:cold\s+|warm\s+)?water\b", c[n - 1]):
                x = f"{x[:-1]} {'on' if 'floats' in x else 'in'} the water."
            # "the hardened block", "lifts the bar to her nose" (sabun atölyesi): tahta ve metal sanılır
            if re.search(r"\bsoap\b", " ".join(z for w in sahneler for z in w if z != tarif), re.I) and not re.search(r"\bchocolate\b", metin, re.I):
                x = re.sub(r"\b(the|a|each|one|another|first|last|fresh|finished|hardened|green|white)\s+(block|bar)\b(?!\s+of\b|['’-]|\s+(?:stool|counter|table|door|stamp|stand)\b)", r"\1 \2 of soap", x, count=1)
            x = re.sub(r"\b(sweeping|throwing|casting|pouring|spilling|sweeps|throws|casts|pours|spills)\s+(gold|amber|silver)\s+(?=(?:across|over|onto|on|down|through)\b)", lambda m: f"{m[1]} {'golden' if m[2] == 'gold' else m[2]} light ", x) if re.search(
                r"\b(?:lamp|lens|light|lantern|sun|sunlight|sunrise|sunset|window|beam|lighthouse|dawn)\b", f"{' '.join(c[:n])} {x}", re.I) else x
            # "the knotted cords swinging from his neck" (And Dağları'nda koşan çocuk; "the quipu, a bundle of knotted red and yellow cords"): parçaları adsız anılınca ana eşya tarifsiz kalıyordu
            if (m := re.search(r",\s+an?\s+(?:[a-z]+\s+)?(?:bundle|string|strand|cluster|bunch|set|tangle)\s+of\s+(?:[\w-]+,?\s+){0,5}?([a-z]{3,}s)(?=[.,]|\s+(?:with|on|in|tied)\b)", tarif, re.I)) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", " ".join(
                    z for z in c[:n + 1] if _olay_mi(z, ortak)), re.I) and not ad.split()[-1].endswith("s"):
                y = re.sub(rf"\bthe\s+((?:[a-z]+ed\s+)?{m[1]})\b(?!\s+of\b|['’])", rf"the \1 of the {ad}", x, count=1)
                x, gelen = y, gelen or y != x
            x = re.sub(r"\b(eyes\s+(?:fixed\s+)?on|stares\s+(?:at|down)|watches|looks\s+(?:at|toward))\s+the\s+bend(?=[.,;])", r"\1 the bend in the road", x) if re.search(r"\b(?:road|path|track|trail)\b", " ".join(ortak), re.I) else x
            if re.search(r"\bshell\s+(trumpet|horn)\b", metin):
                x = re.sub(r"\b(the|his|her)\s+shell\b(?!\s+(?:trumpet|horn|necklace|of)\b|['’-])", lambda m: f"{m[1]} shell {re.search(r'shell (trumpet|horn)', re.sub(r'[ ]+', ' ', metin))[1]}", x)
            # "He swings one leg over the railing" (önceki sahnede balkonda duran fırıncı), "bails with a bread pan", "lowers the goat to her by its collar", "goes limp in her lap" (su basan kent)
            if s and not re.search(r"\bbalcony\b", tumu) and re.search(r"\bbalcony\b", " ".join(z for z in sahneler[s - 1] if _olay_mi(z, ortak))):
                x = re.sub(r"\bover\s+the\s+railing(?=[.,;])", "over the railing of the balcony", x)
            if re.search(r"\b(?:boat|rowboat|raft|canoe|dinghy|gondola|skiff)\b", metin, re.I):
                x = re.sub(r"\b(bails|bailing)\s+(?:out\s+)?(?:the\s+)?(?:water\s+|boat\s+)?(?:out\s+)?(?=with\s+(?:an?|his|her|the)\b)", lambda m: f"{'scoops' if m[1] == 'bails' else 'scooping'} water out of the boat ", x)
            x = re.sub(r"\b(lowers|lifts|hands|passes)\s+(the\s+[a-z]+)\s+(down\s+|up\s+)?(to\s+(?:him|her|the\s+[a-z]+))\s+by\s+its\s+(?:collar|scruff|leash|neck|horns?)(?=[.,;])", lambda m: f"{m[1]} {m[2]} {m[3] or ''}{m[4]} in both hands", x)
            x = re.sub(r"\bgoes\s+limp(?=\s+(?:in|on|across|against)\s+(?:his|her|the)\b)", "settles down quietly", x) if hayvanlari else x
            # "takes off his coat and lays it over the old woman" (kağnı ve asker): üstü örtülen ölü gibi çiziliyordu, omzuna konur
            x = re.sub(r"\b(takes\s+off|pulls\s+off|shrugs\s+off|removes)\s+(his|her)\s+((?:[a-z]+\s+)?(?:coat|jacket|cloak|shawl|cape))\s+and\s+(?:lays|drapes|puts|throws|spreads)\s+it\s+(?:over|on|around)\s+(the\s+(?:old\s+|young\s+|little\s+)?[a-z]+)(?=\.)",
                       lambda m: m[0] if re.search(r"\b(?:table|floor|ground|bed|chair|bench|fire|horse|mud|puddle|crate|cart|grave|body)$", m[4]) else f"{m[1]} {m[2]} {m[3]} and lays it around the shoulders of {m[4]}", x)
            if n and re.match(r"The\s+[a-z]+\s+looks\s+at\s+her\s+bare\s+arms\b", x) and (m := re.match(r"The\s+((?:old\s+)?[a-z]+)\s+(?:pulls|takes|lifts|slips)\s+the\s+[^.]*?\s+(?:from|off)\s+her\s+(?:own\s+)?shoulders\b", c[n - 1])) and m[1] not in x:
                x = re.sub(r"\bher\s+bare\s+arms\b", f"the {m[1]}'s bare arms", x, count=1)
            if s and (m := re.search(r"\bthe\s+(candle|lamp|lantern|torch|oil\s+lamp|fire)\b[^.]*?\b(?:goes\s+out|dies|blows\s+out|is\s+snuffed\s+out)\b", sahneler[s - 1][-1] if _olay_mi(sahneler[s - 1][-1], ortak) else " ".join(z for z in sahneler[s - 1] if _olay_mi(z, ortak)), re.I)) and m[1] not in " ".join(
                    z for z in c[:n] if _olay_mi(z, ortak)):
                x = re.sub(r"\b(relights|lights)\s+it\b(?=\s+(?:from|with|again)\b|[.,;])", rf"\1 the {m[1]}", x)
            # 259. tur: "scratches a zigzag band around the neck" (çömlekçi: insan boynu sanılır), "Days pass ..." (sera), "draws the blade up his throat" (berber), "zips it inside her jacket, its ears poking out" (yardaki oğlak)
            if re.search(r"\b(?:jar|jug|vase|bottle|pitcher|amphora|urn|flask|violin|cello|guitar|lute)$", ad) and not re.search(r"\bneck\s+of\b", x):
                y = re.sub(r"\b(around|along|across|on|onto|into|over|up|down|by)\s+the\s+neck(?=[.,;]|\s+(?:with|using|and)\b)", rf"\1 the neck of the {ad}", x)
                x, gelen = y, gelen or y != x
            if kap and re.search(r"\b(?:lump|ball|slab)\s+of\s+(?:wet\s+|red\s+|brown\s+)?clay\b", tumu) and not re.search(rf"\b{re.escape(ad)}\b", re.sub(rf"\b(?:rim|lip|neck|walls?|base|edge)\s+of\s+the\s+{re.escape(ad)}\b", "", tumu)):
                x = re.sub(r"\b(on|over|across|along|around)\s+the\s+(rim|lip|neck)(?=[.,;])", r"\1 the \2 of the wet clay", x)
                x = re.sub(rf"\b(rim|lip|neck|walls?|base|edge)\s+of\s+the\s+{re.escape(ad)}\b", r"\1 of the wet clay", x)          # kavanoz daha yapılmadı: bitmiş hâlinin resmi kareye girmesin
            x = re.sub(r"\breach(es|ing)\s+in(to\s+(?:it|the\s+[a-z]+))?\s+with\s+wrapped\s+hands\b", r"reach\1 in\2 with both hands wrapped in thick cloth", x)
            x = re.sub(r"(,?\s+)still\s+ticking\s+with\s+heat\b", r"\1still hot", x)
            if not yanlar:
                x = re.sub(r"\buntil\s+they\s+are\s+nose\s+to\s+nose\b", lambda m: f"until {'her' if kadin_k else 'his'} nose almost touches it", x)
            x = re.sub(r",\s+(?:grabs|takes\s+out|pulls\s+out|picks\s+up|reaches\s+for)\s+(?:her|his)\s+(?:phone|camera|keys),?\s+(?:and\s+)?then\s+puts\s+it\s+(?:away|back|down)(?:\s+again)?(?=\s+and\b|[.,;])", "", x)
            x = re.sub(r"\bstrops\s+(the\s+[a-z]+)\s+on\s+(?:an?|the|his)\s+(?:old\s+|long\s+|worn\s+)?leather\s+(?:belt|strap|strop)\b", r"sharpens \1 on a hanging leather strap", x)
            x = re.sub(r"\b(?:draws|pulls|slides|glides|runs|scrapes|drags)\s+the\s+(razor|blade)\s+(?:up|down|along|across|over)\s+(his|her)\s+(?:own\s+)?(?:throat|neck)\b", r"shaves the white foam off \2 chin with the \1", x) if re.search(r"\brazor$", ad) or re.search(r"\b(?:barber\w*|foam|lather|shav\w+)\b", metin, re.I) else x
            if re.search(r"\bmirror\b", " ".join(ortak), re.I):
                x = re.sub(r"\b(himself|herself)\s+in\s+the\s+glass\b", r"\1 in the mirror", x)
            if re.match(r"It\s+gives\s+(?:with\s+an?\s+[a-z]+|way|at\s+last|suddenly|at\s+once)(?=\.)", x) and n and (m := re.search(r"\b(gate|door|hatch|lid|shutter)\b", c[n - 1])):
                x = f"The {m[1]} swings open."
            x = re.sub(r"\beyes\s+(?:flash|glow|shine|glint|gleam)\s+(?:green|yellow|red|white|like\s+(?:lamps|coins|embers))\b", "eyes shine", x) if hayvanlari else x
            if hayvanim and n == next((j for j, z in enumerate(c) if _olay_mi(z, ortak)), None) and (m := re.match(r"(?:He|She|The\s+[a-z]+)\s+(?:\w+ly\s+)?(?:zips|tucks|wraps|bundles|carries|lifts|scoops|cradles|holds|hugs|sets|lowers|buttons)\s+it\b(?=[^.]*,\s+its\s+(?:ears?|paws?|head|nose|"
                                                                                                                            r"snout|muzzle|tail|hooves|legs|wings?|beak|whiskers|fur|feathers)\b)", x)):
                x, hayvanli = f"{m[0][:-2]}{hayvanim[0]}{x[m.end():]}", True
            if (m := re.match(r"A\s+(pinch|bit|dab|smudge|smear|speck|little)\s+of\s+it\s+(?=(?:stays|lands|sticks|clings|ends\s+up|remains)\b)", x)) and n and (k := re.search(r"\bthe\s+(powder|flour|paint|ink|dough|cream|foam|mud|clay|sugar|dust|glue|plaster)\b", " ".join(
                    z for z in c[:n] if _olay_mi(z, ortak)))):
                x = f"A {m[1]} of the {k[1]} {x[m.end():]}"
            if (m := re.search(r"\bthe\s+(heron|falcon|ibis|bird|horse|lion|bull|fish|deer|cat|dog|eagle|snake|duck|goose|owl|fox|wolf|elephant)\b(?!['’])", x)) and not any(m[1] in a_ for a_ in yanlar) and re.search(
                    rf"\b(?:draws?|paints?|sketch(?:es)?|carves?)\s+(?:the|an?)\s+(?:[a-z]+\s+of\s+an?\s+|(?:[a-z]+\s+)?){m[1]}\b", " ".join(z for w in sahneler[:s] for z in w if _olay_mi(z, ortak))) and re.search(
                    r"\b(?:dots|draws|paints|finishes|outlines|colou?rs|fills\s+in|adds)\b", x) and re.search(r"\bwalls?\b", tumu):
                x = f"{x[:m.start(1)]}painted {x[m.start(1):]}"
            if re.search(r"\b(?:planks?|logs?|hull|timber|wood|beam|board)\b", tumu) and not re.search(r"\b(?:ropes?|strings?|cords?|threads?|yarn)\b", tumu):
                if n and re.search(r"\bfinds\s+a\s+knot\.$", c[n - 1]) or n and c[n - 1].endswith(" finds a knot in the wood."):
                    x = re.sub(r"\bpoints\s+(at|to)\s+it(?=[.,])", r"points \1 the knot in the wood", x)
                x = re.sub(r"\bfinds\s+a\s+knot(?=[.,])", "finds a knot in the wood", x)
            if s and (m := re.match(r"A\s+(?:lump|bulge|bump|shape|ripple)\s+(crawls|moves|wriggles|creeps|slides|travels)\s+(?:along\s+|around\s+|about\s+)?(beneath|under|underneath)\s+the\s+([a-z]+)(?=[.,])", x)) and (k := re.search(
                    r"\b(The\s+[a-z]+)\s+(?:dives|crawls|slips|ducks|hides|wriggles|scrambles)\s+(?:under|beneath|underneath|into)\b", " ".join(z for z in sahneler[s - 1] if _olay_mi(z, ortak)))) and k[1].lower() in (a_.lower() for a_ in yanlar):
                x = f"{k[1]} {m[1]} {m[2]} the {m[3]}, a moving bump under the cloth{x[m.end():]}"
                if n + 1 < len(c):
                    c[n + 1] = re.sub(r"\band\s+it\s+(giggles|laughs|squeals|wriggles|squeaks)\b", rf"and {k[1].lower()} \1", c[n + 1])
            if re.search(r"\b(?:silk|cloth|fabric|ribbon|linen|velvet|lace|rope|bandage|canvas|tape)$", ad) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", tumu):
                y = re.sub(r"\b(snips|cuts|tears|rips|slices)\s+(an?\s+(?:[a-z]+\s+)?(?:strip|piece|length|scrap|square|corner))\s+(?:from|off)\s+the\s+(end|edge|corner)(?=\s+and\b|[.,])", rf"\1 \2 from the \3 of the {ad}", x)
                x, gelen = y, gelen or y != x
            if satici := next((a_ for a_ in yanlar if re.search(r"\b(?:merchant|seller|vendor|shopkeeper|trader|peddler|stallholder|baker|butcher|grocer|ferryman|driver|innkeeper)$", a_) and _yan_cinsi(yanlar[a_]) in ("E", "D")), ""):
                onun = "his" if _yan_cinsi(yanlar[satici]) == "E" else "her"
                # "The thief jumps. ||| It puts the coin into his hand": aynı cinsten başkası da varsa satıcı bu sahnede ya da öncekinde iş yapmış olmalı
                yakinda = any(z.startswith(f"The {satici.split(maxsplit=1)[-1]} ") for z in (*c[:n], *(sahneler[s - 1] if s else ())))
                x = x if not yakinda and any(a_ != satici and _yan_cinsi(yanlar[a_]) == _yan_cinsi(yanlar[satici]) for a_ in yanlar) else re.sub(rf"\b((?:counts|drops|presses|puts|places|lays|pours)\s+[^.,]*?\b(?:coins?|silver|money|bills|notes)\s+(?:into|in|onto|on))\s+{onun}\s+(?:open\s+)?(palm|hand)\b", rf"\1 {satici}'s \2", x)
            # 260. tur: "then the miner's black face" (Galler'de maden), "roll it onto the sled. ||| They run, the sled hissing" (karlı limanda fok), "a white line stays above her lip" (Masai köyü), "The tip clogs" (doğum günü pastası)
            x = re.sub(r"^The\s+tip\s+(clogs|jams|drips)\b", r"The tip of the icing bag \1", x) if re.search(r"\b(?:icing|piping|pastry)\s+bag\b", tumu) else x
            maden = re.search(r"\b(?:mine|miners?|coal|tunnel|cave|cellar|quarry|pit)\b", " ".join(ortak), re.I)
            if maden:
                x = re.sub(r"^A\s+prop\s+(?=(?:cracks|snaps|groans|splinters|breaks|gives)\b)", "A timber roof prop ", x)
                x = re.sub(r"^A\s+(lantern|lamp|torch|candle)\s+(?:pushes|pokes|breaks|comes)\s+through\s+(the\s+(?:rubble|rocks|stones|debris|dust)),\s+then\s+an?\s+(?:arm|hand),\s+then\s+(the\s+[a-z]+)['’]s\s+(?:[a-z-]+\s+)?face(?=\.)",
                           lambda m: f"{m[3][0].upper()}{m[3][1:]} pushes through {m[2]} with a lit {m[1]} in one hand, black soot on the face", x)
                x = re.sub(r"\b((?:his|her|the\s+[a-z]+['’]s))\s+black\s+face\b", r"\1 soot-streaked face", x)
                if n and any(_olay_mi(z, ortak) for z in c[:n]) and not re.search(r"\b(?:outside|out\s+of\s+the\s+(?:mine|tunnel|cave|cellar)|into\s+the\s+(?:sun|daylight|open))\b", " ".join(z for z in c[:n] if _olay_mi(z, ortak)), re.I):
                    x = re.sub(r"\b(sits?|stands?|lies?|lie|rests?)\s+on\s+the\s+(?:grass|snow|ground|hillside|steps)\s+outside\b(,[^.]*?)?\s+in\s+the\s+(?:sun|sunlight|daylight)(?=\.)", r"\1 on the ground\2 in the light", x)
            x = re.sub(r",\s+the\s+(two|three)\s+of\s+them\s+white-eyed(?=\s+in\b|[.,])", r", the \1 of them squinting", x)
            if re.search(r"\bmilk\b", tumu):
                x = re.sub(r"\ba\s+white\s+(line|stripe|mustache|moustache)\s+(stays|remains|is\s+left|sits|forms)\s+(above|on|over)\b", r"a white \1 of milk \2 \3", x)
            if hayvanim:
                x = re.sub(r"\b([Tt]ogether\s+they\s+(?:roll|lift|push|heave|haul|pull|carry|ease))\s+it\s+(?=(?:onto|on|into|in|up|toward|back)\b)", lambda m: f"{m[1]} {hayvanim[0]} ", x)
                hayvanli = hayvanli or f"they roll {hayvanim[0]}" in x
                if s and (k := re.search(rf"\b(?:roll|lift|push|heave|haul|pull|ease|load|lay|set)s?\s+(?:{re.escape(hayvanim[0])}|it)\s+(?:onto|on|into)\s+the\s+(sled|sledge|cart|wagon|stretcher|raft|boat|wheelbarrow|blanket)\.?$", next((z for z in reversed(sahneler[s - 1]) if _olay_mi(
                        z, ortak) and not re.search(r"\bshot\b", z)), ""))) and not re.search(rf"\b{re.escape(hayvanim[0].split()[-1])}\b", " ".join(z for z in c[:n] if _olay_mi(z, ortak))) and (m := re.search(rf"\bthe\s+{k[1]}\b(?!\s+with\b|['’-])", x)) and hayvanim[0] not in x:
                    x, hayvanli = f"{x[:m.end()]} with {hayvanim[0]} {'on' if k[1] in ('sled', 'sledge', 'stretcher', 'raft', 'blanket') else 'in'} it{x[m.end():]}", True
                if n and (k := re.search(r"\bwith\s+an?\s+(?:[a-z]+\s+)?(herring|fish|sardine|carrot|apple|biscuit|crust|bone|sausage)\s+(?:inside|in\s+it|on\s+it)\.?$", c[n - 1])):
                    x = re.sub(r"\b(swallows|eats|gulps|snatches|grabs|takes)\s+it\b", rf"\1 the {k[1]}", x, count=1)
                if re.search(r"\b(?:picks|snatches|grabs|takes|holds)\b[^.]*\b(?:in|between)\s+its\s+(?:teeth|jaws?|beak)\b", tumu):
                    x = re.sub(r",\s+and\s+it\s+tugs\s+back(?=\.)", f", and {hayvanim[0]} pulls back", x)
                    x = re.sub(r",\s+and\s+(?:the|its)\s+jaws?\s+loosens?(?=\.)", ", and its jaws open", x)
            # 261. tur: "He hurls it, and the wind throws it back" (fırtınada can simidi), "She follows it" (çölde tilki), "He raises the oar again" (Venedik'te gondol), "uncovers a row of white keys" (Varşova'da piyano)
            if s and ad and n == next((j for j, z in enumerate(c) if _olay_mi(z, ortak)), None) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", x, re.I):
                once_olay = [z for z in sahneler[s - 1] if _olay_mi(z, ortak) and not re.search(r"\bshot\b", z)]
                if re.search(rf"\b{re.escape(ad.split()[-1])}\b", " ".join(z for w in sahneler[:s] for z in w if _olay_mi(z, ortak)), re.I) and re.search(r"\b(?:lifebuoy|ball|stone|rope|net|spear|hook|disc|hat|paper\s+plane|anchor|boomerang|ring)$", ad, re.I):
                    y = re.sub(r"^(He|She|The\s+[a-z]+)\s+((?:\w+ly\s+)?(?:hurls|throws|flings|tosses|casts|swings|heaves))\s+it\b", rf"\1 \2 the {ad}", x)
                    y = re.sub(r"^(He|She|The\s+[a-z]+)\s+((?:hurls|throws|flings|tosses|casts))\s+(?=(?:once|one)\s+(?:more|last)\b|again\b)", rf"\1 \2 the {ad} ", y)
                    x, gelen = y, gelen or y != x
                if hayvanim and once_olay and re.match(rf"(?i:{re.escape(hayvanim[0])})\b", once_olay[-1]) and (m := re.match(r"(He|She|They|The\s+[a-z]+)\s+(follows?|chases?|watch(?:es)?|trails?|approach(?:es)?)\s+it\b", x)):
                    x, hayvanli = f"{m[1]} {m[2]} {hayvanim[0]}{x[m.end():]}", True
            if re.search(r"\b(?:gondola|boat|rowboat|canoe|raft|dinghy|punt|skiff|kayak)$", ad, re.I) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", tumu, re.I) and any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", z, re.I) for w in sahneler[:s] for z in w if _olay_mi(z, ortak)):
                y = re.sub(r"\b((?:raises|lifts|dips|pulls|plants|lowers|grabs|picks\s+up)\s+(?:the|his|her)\s+(?:oars?|paddles?|pole))(\s+again)?(?=\s+on\b|[.,]|\s+and\b)", rf"\1\2 in the {ad}", x, count=1)
                x, gelen = y, gelen or y != x
            if re.search(r"\bpiano$", ad, re.I) and not re.search(r"\bpiano\b", " ".join(z for z in c[:n + 1] if _olay_mi(z, ortak)), re.I):
                y = re.sub(r"\b(a\s+row\s+of|the|a\s+few|some|two|three)\s+((?:white|black|ivory|yellowed|dusty|broken)\s+)?keys\b", rf"\1 \2keys of the {ad}", x, count=1)
                x, gelen = y, gelen or y != x
            if re.search(r"\b(?:lifebuoy|life\s+ring|anchor|harpoon)$", ad, re.I):
                x = re.sub(r"\b(the|The)\s+line\b(?!\s+of\b|['’-])", r"\1 rope", x)
            if s and (m := re.search(r"\blowers\s+the\s+([a-z]+)\s+on\s+(his|her|the|a)\s+((?:long\s+|leather\s+)?(?:belt|rope|cord|string|strap)),\s+and\s+it\s+comes\s+(?:up|back)\s+(dripping|full|heavy)(?=\.)", x)) and (
                    k := re.search(r"\b(well|hole|cistern|shaft|pit)\b", " ".join(z for z in sahneler[s - 1] if _olay_mi(z, ortak)))):
                x = f"{x[:m.start()]}pulls the dripping {m[1]} up out of the {k[1]} on the end of {m[2]} {m[3]}{x[m.end():]}"
            gelen = gelen or bool(ad and re.search(r"\b(?:clock|watch|minute|hour)\s+hand$", ad) and re.search(r"\bclock\s+hand\b", x))          # saat tamiri, 264. tur: ibrenin tarifi ibreyi tutan elin sahnesinde yoktu
            # 263. tur: "clutching the small carved horse" (Truva: kapıdaki dev at ile avuçtaki at karışıyordu), "presses her ear against the giant wooden leg", "heaves it over his own head" (64'te Roma: kova başına geçiyordu)
            if m := re.search(r"\b([a-z]+)\s+(?:figure|figurine|toy|carving)$", ad):
                y = re.sub(rf"\b(the|The|his|her)\s+(?:(?:small|little|tiny|carved|wooden|painted)\s+)+{m[1]}\b(?!\s+(?:figure|figurine|toy|carving|is|was)\b|['’-])", rf"\1 small {ad}", x)
                x, gelen = y, gelen or y != x
            if re.search(r"\bgiant\s+wooden\s+(?:leg|hoof|foot|belly|neck)\b", x) and (m := re.search(r"\b(?:enormous|giant|huge|towering|great|colossal)\s+wooden\s+(horse|bull|elephant|dragon|bird)\b", " ".join(z for w in sahneler[:s + 1] for z in w))):
                x = re.sub(r"\bthe\s+giant\s+wooden\s+(leg|hoof|foot|belly|neck)\b", rf"the \1 of the giant wooden {m[1]}", x, count=1)
            x = re.sub(r"\b((?:plunges|dips|dunks|sinks|lowers)\s+the\s+(?:bucket|pail|jug|pot)\s+(?:into|in)\s+the\s+[a-z]+)\s+and\s+(?:heaves|lifts|tips|empties|dumps|pours|upends|raises)\s+it\s+over\s+(his|her)\s+own\s+head\b", r"\1 and pours the water from it over \2 own head", x)
            # 262. tur: "A drop of gold gathers at the tip" (altınla onarılan kâse): fırçanın ucu; "kneels beside the finished bow" (kayıkhane): yay değil kayığın burnu
            if re.search(r"\b(?:at|on|from|off)\s+the\s+tip(?=\s+and\b|[.,])", x) and (m := re.search(r"\b(?:with|dips|lifts|holds|raises|takes)\s+(?:a|an|the|his|her)\s+(?:[a-z]+\s+){0,2}?(brush|pen|quill|needle|pipette)\b", " ".join(c[:n]))):
                x = re.sub(r"\b((?:at|on|from|off)\s+the\s+tip)(?=\s+and\b|[.,])", rf"\1 of the {m[1]}", x, count=1)
            if re.search(r"\bbow\b", x) and (m := re.search(r"\b(boat|ship|canoe|rowboat)\b", " ".join(ortak))) and not re.search(r"\b(?:arrows?|archer|violin|fiddle|cello|quiver|ribbon|strings?|bowstring)\b", metin, re.I):
                x = re.sub(r"\b((?:beside|against|along|at|on|to|toward|onto|over|touches|sands|paints|strokes|pats|from)\s+the\s+(?:(?:finished|curved|wooden|smooth|painted|high|sharp|broken)\s+)?bow)\b(?!\s+of\b)", rf"\1 of the {m[1]}", x, count=1)
            # "bites off a piece, and holds it out to him" (Arizona, 229. tur): uzatılan köpek yazılıyordu
            x = re.sub(r"\b((?:bites|breaks|cuts|tears|snips)\s+off\s+a\s+piece),?\s+and\s+(holds|hands|gives|throws|passes)\s+it\b", r"\1 and \2 the piece", x)
            if calgi:          # "The last string but one gives up", "It buzzes like a wasp", "The note goes down into the valley", "One note." (gitar, boru, piyano, 229. tur): çalınan, filmin çalgısıdır
                o_ = "She" if kadin_k else "He"
                # "The grandmother takes it from him and wipes the mouthpiece. A deep note rolls over the valley": çalan, son işi yapandır
                once_ = next((z for z in reversed(c[:n]) if _olay_mi(z, ortak)), "")
                if (m := re.match(r"The\s+((?:[a-z]+\s+)?[a-z]+)\b", once_)) and (kisi := next((a for a in yanlar if re.search(rf"^{re.escape(a)}\b", f"the {m[1]}") and not (hayvanim and a == hayvanim[0])), "")):
                    o_ = f"{kisi[0].upper()}{kisi[1:]}"
                x = re.sub(r"^The\s+(first|last|new|second|third)\s+string\s+goes\s+on(?=\.)", rf"{o_} fits the \1 string onto the {ad}", x)          # takılan tel kopmaz (çellocu, 240. tur)
                y = re.sub(r"^(?:The\s+(?:(?:last|first|thinnest|thickest)\s+)?string(?:\s+but\s+one)?|A\s+string)\s+(?:gives\s+up|goes)\b[^.]*(?=\.)", f"A string of the {ad} snaps", x)
                y = re.sub(r"^It\s+(?:buzzes|twangs|wheezes|squeaks|hums)\s+like\s+[^.]*(?=\.)", f"{o_} plays the {ad}", y) if not hayvanim or not any(hayvanim[0][4:] in z for z in c[max(0, n - 1):n] if _olay_mi(z, ortak)) else y
                if re.fullmatch(r"piano|organ|harpsichord|accordion", calgi[0]):
                    y = re.sub(r"^One\s+note\.", f"{o_} presses one key of the {ad}.", y)
                elif re.search(r"horn|trumpet|flute|pipe|bugle|trombone|saxophone|clarinet", calgi[0]):
                    y = re.sub(r"^(?:The|One|A)\s+(?:(?:first|long|deep|low)\s+)?note\s+(?:goes|rolls|runs|travels|flies|walks|floats)\s+(?:down\s+|out\s+|up\s+)?(?:into|over|across|through)\s+(the\s+(?:(?:white|green|dark|quiet|empty|misty|snowy|frozen|sleeping|deep|wide|open|long|silent)\s+)?[a-z]+)\b[^.]*(?=\.)", rf"{o_} blows the {ad} toward \1", y)
                y = re.sub(r"\b(he|she)\s+plays\s+with\s+(the|his|her)\s+(?=[a-z]+\s+(?:leaning|resting|lying|still)\b)", rf"\1 plays the {ad} with \2 ", y)
                x, gelen = y, gelen or y != x
            if oyuncak_robot:          # "One bottle cap too few", "The screwdriver is bigger than the patient", "It rolls to the edge of the desk" (oyuncak robot, 229. tur)
                y = re.sub(r"^One\s+((?:bottle\s+)?(?:cap|wheel|screw|arm|leg|button|eye|bolt))\s+too\s+few(?=\.)", rf"The {ad} on the table is missing one \1", x)
                y = re.sub(r"\bthe\s+patient\b", f"the {ad}", re.sub(r"^It\s+(?=(?:rolls|drives|walks|whirs|beeps|wobbles)\b)", f"The {ad} ", y))
                x, gelen = y, gelen or y != x
            if hayvanim:          # "The lunch has grown two black ears ... It eats the dumplings ... something follows at a polite distance" (Siçuan'da panda, 229. tur): panda hiçbir karede yoktu
                h = hayvanim[0]
                y = re.sub(r"^The\s+([a-z]+)\s+has\s+grown\s+(two\s+(?:[a-z]+\s+){0,2}ears)(?=\.)", lambda m: f"{h[0].upper()}{h[1:]} has its face in the {ad if ad and m[1] in ad.split() else m[1]}, only its {m[2]} showing", x)
                y = re.sub(r"^It\s+(?=eats\b)", f"{h[0].upper()}{h[1:]} ", y) if not any(h[4:] in z for z in c[:n] if _olay_mi(z, ortak)) and not any(w in _HAYVAN_ADI for z in c[:n] if _olay_mi(z, ortak) for w in re.findall(r"[a-z]+", z)) else y
                y = re.sub(r"^When\s+the\s+(basket|bowl|plate|bag|box|jar)\s+is\s+empty,?\s+it\s+(holds|hands|gives|pushes)\s+it\s+", lambda m: f"{h[0].upper()}{h[1:]} {m[2]} the empty {m[1]} ", y)
                y = re.sub(r"\bThe\s+(lid|hat|cap|bowl|bucket)\s+it\s+has\s+put\s+on\s+its\s+head(?=\.)", r"It wears the \1 on its head", y)
                y = re.sub(r"\bbehind\s+(them|him|her)\s+something\s+follows(?:\s+at\s+an?\s+[a-z]+\s+distance)?(?=\.)", rf"{h} follows behind \1", y)
                y = re.sub(r"\bkeeps\s+better\s+time\s+than\s+(?:either|any|all)\s+of\s+them(?=\.)", "hops in time", y) if h[4:] in y.lower() else y
                y = re.sub(r"^The\s+culprit\b", f"{h[0].upper()}{h[1:]}", re.sub(r"\bwashes\s+the\s+evidence(?=\.)", "licks its paw", y))
                x, hayvanli = y, hayvanli or y != x and h[4:] in y.lower()
            if yazma:          # "four paw prints on the Gospel of Matthew", "there grows a small gold garden" (manastırda kedi, 229. tur): kitabın adı değil, açık sayfasıdır
                y = re.sub(r"\bon\s+the\s+(?:Gospel|Book|Psalm|Letters?)\s+of\s+(?:the\s+)?[A-Z][a-z]+\b", f"on the open page of the {ad}", x)
                y = re.sub(r"\bthere\s+grows\s+a\s+", f"{'she' if kadin_k else 'he'} paints a ", y)
                x, gelen = y, gelen or y != x
            if re.search(r"\bhorse|elephant|bull|pig|bear|doll\b", ad) and re.search(r"\b(?:model|toy|carved|wooden|clay|tin)\b", tarif):          # "The boy opens the belly with his fingernail" (Truva'da tahta at, 229. tur)
                y = re.sub(r"\b(opens|closes|taps|knocks\s+on)\s+the\s+belly\b(?!\s+of\b)", rf"\1 the belly of the {ad}", x)
                x, gelen = y, gelen or y != x
            # "The carpenter puts it down between them on the sand" (Truva, 229. tur): film "it" ile açılıyor; konan, ana eşyadır
            if ad and not s and yanlar and n == ilk and (m := re.match(r"(?:He|She|The\s+[a-z]+)\s+(?:puts|sets|lays|places|unwraps|brings|carries)\s+(it)\b", x)):
                x, gelen = f"{x[:m.start(1)]}the {ad}{x[m.end(1):]}", True
            if ad and re.fullmatch(r"plane|airplane|aeroplane|biplane|car|truck|van|cart|boat|canoe|wagon|tractor", ad.split()[-1]):
                x = re.sub(r"^(With\s+(?:his|her)\s+(?:shoulder|back|hands)\s+against\s+[^,.]+?,?\s+(?:he|she)\s+pushes)(?=[.,])", rf"\1 the {ad}", x)
            x = re.sub(r"\bbut\s+the\s+hand\s+only\b", f"but {'her' if kadin_k else 'his'} hand only", x) if re.match(r"(?:He|She)\b", x) else x
            # "Somewhere inside, a tooth finds its neighbour" (guguklu saat, 227. tur): saatin dişlisi yerine insan dişi çiziliyor, saat sahnede yoktu
            if re.search(r"\b(?:clock|watch|music\s+box|typewriter|gramophone|automaton)$", ad) and (y := re.sub(r"\ba\s+(?:small\s+|tiny\s+|brass\s+)?tooth\s+(?:finds\s+its\s+neighbou?r|catches|clicks|falls\s+into\s+place)\b", "a tiny brass gear clicks into place", re.sub(
                    r"^(?:Somewhere|Deep|Far)\s+inside(?=,)", f"Inside the {ad}", x))) != x:
                x, gelen = y, True
            # "The ship has no face yet. The shipbuilder carries it along the pier in her arms" (Viking limanı, 227. tur): kucağında taşınan gemi değil, oyma baştır
            if oyma:
                if (m := re.fullmatch(r"The\s+([a-z]+)\s+has\s+no\s+(?:face|head)\s+yet\.", x)) and n + 1 < len(c):
                    x, c[n + 1] = f"The bow of the {m[1]} is still bare.", re.sub(r"\bit\b", f"the {ad}", c[n + 1], count=1)
                    gelen = gelen or f"the {ad}" in c[n + 1]
                if m := re.match(r"(?:He|She)\s+(?:lifts|sets|hoists|heaves|fixes|nails)\s+(it)\s+(?:up\s+)?(?:on)?to\s+the\s+(?:stem|bow|prow|post)\b", x):
                    x, gelen, takildi = f"{x[:m.start(1)]}the {ad}{x[m.end(1):]}", True, True
                if takildi:          # "It looks left ... and now it looks at the sea": bakan, yerine takılan ejderha başıdır
                    x = re.sub(r"^It\s+looks\s+(?=left|right|at\b|toward)", f"The {ad} faces ", x).replace(" faces at ", " faces ")
                    x = re.sub(r"\bnow\s+it\s+looks\s+(?:at|toward|out\s+to)\s+", "now it faces ", x)
                x = re.sub(r"\b(the\s+(?:open\s+)?jaws)\b(?!\s+of\b|['’-])", rf"\1 of the {ad}", x, count=1)
                gelen = gelen or x.count(f"jaws of the {ad}") > 0
            if kap:          # "The neck leans, folds" (çömlekçi, 227. tur): kadının boynu sanılıyordu; "it has a waist" incelen kildir
                x = re.sub(r"^The\s+(neck|belly|shoulder|lip|foot)\s+(?=(?:leans|folds|wobbles|bends|cracks|collapses|sags|sinks|tears|breaks|dries|widens|narrows)\b)", rf"The \1 of the {ad} ", x)
                x = re.sub(r"\band\s+it\s+has\s+a\s+waist(?=[.,])", "and the clay narrows in the middle", x)
                x = re.sub(r"\bcuts\s+it\s+off\s+the\s+wheel\b", f"cuts the {ad} off the wheel", x)
                gelen = gelen or x != c[n] and f"the {ad}" in x
            if sepet:          # "throws them over her shoulder", "only the basket can be seen, going along above the bushes by itself" (çay toplayan nine, 227. tur): kare boşta uçan sepet istiyordu
                x = re.sub(r"\bover\s+(his|her)\s+shoulder(?:\s+without\s+looking)?(?=\.)", rf"over \1 shoulder into the {ad} on \1 back", x)
                x = re.sub(r"^(?:Now\s+)?[Oo]nly\s+the\s+(?:[a-z]+\s+)?basket\s+can\s+be\s+seen,?\s+[^.]*\b(?:above|between|over|among)\s+the\s+([a-z]+)\b[^.]*(?=\.)",
                           rf"{'She' if kadin_k else 'He'} walks along between the \1 with the {ad} on {'her' if kadin_k else 'his'} back", x)
                gelen = gelen or x != c[n]
            if not yanlar and ad and _insan(sahneler[0][0]) == 1:          # "The box slides, he bends, and for a moment the two of them dance" (pasta kuryesi, 227. tur): kareye ikinci kişi giriyordu
                x = re.sub(r"\b(?:and\s+)?for\s+a\s+(?:moment|second|while)\s+the\s+two\s+of\s+them\s+dance\b", f"and {'she' if kadin_k else 'he'} sways with the {ad}", x)
            if golge:          # "He makes a rabbit with two hands ... The eagle flies over the bunk bed" (el gölgesi, 225. tur): odaya gerçek kurt ve kartal giriyordu
                x = re.sub(r"\b(makes\s+)an?\s+([a-z]+)\s+with\s+(?:two|both|his|her)\s+(?:hands|fingers)\b", r"\1the shadow of a \2 on the wall with both hands", x)
                x = re.sub(r"(?<!shadow\sof\s)\b([Tt])he\s+([a-z]+)\b(?!['’-])", lambda m: f"{m[1]}he shadow of the {m[2]}" if m[2] in _HAYVAN_ADI else m[0], x)
                x = re.sub(r"(?<!shadow\sof\s)\b(an?)\s+([a-z]+)\b(?!['’-])(?:\s+that\s+is\s+(?:mostly|all)\s+[a-z]+)?", lambda m: f"the shadow of {m[1]} {m[2]}" if m[2] in _HAYVAN_ADI else m[0], x)
                x = re.sub(r"\b(on\s+the\s+(?:[a-z]+\s+)?wall)\s+loses\s+an?\s+[a-z]+(?=\.)", r"\1 trembles", x)
            if re.search(r"\bhelmet$", ad) and re.search(r"\bwindow\b", tarif):          # "She rubs the window with her sleeve" (dalgıç, 225. tur): başlığın camıdır
                x = re.sub(r"\bthe\s+((?:round\s+|little\s+)?window)\b(?!\s+of\b|[-'’])", rf"the \1 of the {ad}", x, count=1)
            if yay:          # "One stroke on the nearest violin" (yay ustası, 225. tur): çeken elindeki yaydır
                x = re.sub(r"^One\s+stroke\s+on\s+the\s+((?:nearest\s+|first\s+|old\s+)?(?:violin|cello|viola|fiddle))\.", rf"{'She' if kadin_k else 'He'} draws the {ad} across the \1.", x)
            if not yanlar and _insan(sahneler[0][0]) == 1:          # "sits down beside it, and both of them look at the water": dalgıç ile başlığıdır, ikinci kişi yoktur
                x = re.sub(r"\bboth\s+of\s+them\s+(look|stare|gaze)\b", r"\1s", x)
            if dolu and re.fullmatch(r"One\s+is\s+missing\.", x) and n + 1 < len(c):          # "a basket full of papyrus scrolls ... One is missing. The girl pulls it out of her sleeve" (İskenderiye, 225. tur)
                c[n + 1] = re.sub(r"\bit\b", f"a {dolu[1]}", c[n + 1], count=1)
                x = ""
            if cicek:
                x = re.sub(r"\bsomething\s+(purple|red|white|pink|yellow|blue|orange)\s+is\s+(?:pushing|showing|peeking|peeping)\s+(?:out\s+)?(?:from\s+(?:the\s+)?inside|through|out)\b", r"a \1 petal shows through it", x, flags=re.I)
            if yiyecek:
                x = re.sub(r"\b(nest|handful|bundle|heap|pile|bowl)\s+of\s+them\b", rf"\1 of {yiyecek[1].lower()}", x, flags=re.I)
            # "He counts: one old man, one yak, one book" (Tibet geçidi, 224. tur): yaşlı adamı sayan, çocuktur
            if (m := re.search(r"\b(he|she)\s+counts:\s+one\s+([a-z]+(?:\s+[a-z]+)?)\b", x, re.I)) and re.search(rf"\b{m[2]}\b", sahneler[0][0], re.I):
                sayan = [k[1] for k in _kisileri(sahneler, yanlar, ortak) if k[0] and k[2] == ("E" if m[1].lower() == "he" else "D")]
                if len(sayan) == 1:
                    x = f"{x[:m.start(1)]}{'The' if not m.start(1) else 'the'} {re.sub(r'^the ', '', sayan[0], flags=re.I)}{x[m.end(1):]}"
            # "The brown belt lies on the floor ... She unties the blue one" (karate kuşağı, 224. tur): mavisi, tarifinde belinde yazandır
            if ad and (m := re.search(rf"\bthe\s+({_RENGI})\s+one\b", x, re.I)) and re.search(rf"\b{m[1]}\s+{re.escape(ad.split()[-1])}\b", sahneler[0][0], re.I):
                x = f"{x[:m.end(1)]} {ad.split()[-1].lower()}{x[m.end():]}"
            # "He carries the bulb up ... The old one is black inside" (fener, 223. tur): eskisi de ampuldür
            if not yanlar and ad:
                x = re.sub(r"\b(the\s+(?:old|new|broken|burnt|dead|spare))\s+one\b(?=\s+(?:is|was|has|lies|goes)\b)", rf"\1 {ad.split()[-1].lower()}", x, flags=re.I)
            if re.search(r"\bsoap$", ad, re.I):
                x = re.sub(r"\b(one|a|the|another)\s+((?:green|white|square|small)\s+)?bar\b(?!\s+of\b|[-'’])", lambda m: f"{m[0]} of soap", x, flags=re.I)
            if kule:
                x = re.sub(r"\b(the\s+(?:[a-z]+\s+)?(?:wall|side|top|foot|edge))\s+of\s+it\b", rf"\1 of the {kule[1].lower()}", x, flags=re.I)
            if ari and "comb" in x:
                x = re.sub(r"\b((?:piece|chunk|slab|bit|corner)\s+of\s+|golden\s+|dripping\s+|sealed\s+|full\s+)comb\b(?!-)", r"\1honeycomb", x, flags=re.I)
            if tatli and "amber" in x.lower():
                x = re.sub(r"\b(amber)\b(?=\s+(?:spreads|pours|drips|runs|flows|spills|has|is|goes|turns|thickens|cools|bubbles)\b|[.,;])", r"\1 syrup", x, flags=re.I)
            if ari and not re.search(r"\bsmoke\b", x, re.I):
                x = re.sub(r"^(One|Two|Three|A\s+few)\s+(puffs?)\b(?!\s+of\b)", rf"\1 \2 of smoke from {'the smoker' if ad.endswith('smoker') else 'a small tin smoker'}", x)
            if motor:
                x = re.sub(r"^It\s+coughs,\s+(?:and\s+)?it\s+coughs(?:\s+again)?,\s+(?:and\s+)?it\s+catches(?=\.)", f"The engine of the {ad} starts with a puff of grey smoke", x)          # 229. tur
                x = re.sub(r"^It\s+(?:coughs|sputters|spits|splutters|chokes|wheezes)(?:,\s+(?:and\s+)?(?:it\s+)?(?:coughs|sputters|spits|splutters|chokes|wheezes|dies|stops|goes\s+(?:quiet|silent)))*\.",
                           lambda m: f"The {ad} shakes and puffs out grey smoke.", x)
                gelen = gelen or x != c[n]
            # "He bites the cord and spits out the end" (ağ onaran balıkçı, 222. tur): ağın ucu değil ipin ucudur
            x = re.sub(r"\b((?:bites|cuts|snips|ties|threads|wets|licks)\s+(?:off\s+)?the\s+(cord|thread|string|rope|line|twine|yarn)\s+and\s+[^.]*?\bthe\s+end)\b(?!\s+of\b)", r"\1 of the \2", x, flags=re.I)
            if hamur:
                x = re.sub(r"\b(the\s+hot\s+iron)\b(?!\s+(?:griddle|pan|plate|sheet|stove))", r"\1 griddle", x, flags=re.I)
                x = re.sub(r"\b((?:brown|dark|golden|pale|small)\s+)islands\b(?=\s+(?:rise|appear|burst|form|grow|spread))", r"\1bubbles", x, flags=re.I)
                if re.search(r"\b(?:griddle|hot\s+iron|pan|oven|stove)\b", metin, re.I) and not re.search(r"\b(?:bread|flatbread|dough|cake|pancake|pastry|page|paper|letter|cloth)\b", x, re.I):
                    ekmek = "flatbread" if re.search(r"\b(?:griddle|hot\s+iron|pan|flatbreads?|rolling\s+pin|pancakes?)\b", metin, re.I) else "loaf"          # fırıncının filminde bölünen, somundur
                    x = re.sub(r"\b(tears|breaks|folds|cuts)\s+it\s+(in\s+(?:two|half))\b", rf"\1 the warm {ekmek} \2", x)
            if re.search(r"\bmap$", ad, re.I) and haritada:
                # "She spreads the map ... ||| He taps the river with his stick, then the tower" (Ani'de çoban, 222. tur): dokunulan ırmak haritadadır
                y = re.sub(r"\b((?:taps|touches|points\s+(?:at|to)|circles|marks)\s+the\s+(?:river|tower|mountain|lake|bridge|castle|island|coast|valley|city|village|forest|pass))\b(?!\s+(?:on|of)\b)", r"\1 on the map", x, count=1, flags=re.I)
                gelen, x = gelen or y != x, y
            if re.search(r"\bnet$", ad):
                y = re.sub(r"^(The\s+(?:[a-z]+\s+)?needle\s+(?:dives|goes|slips|passes)\s+(?:under|through))(?=\s*[,.]|\s+and\b)", rf"\1 the mesh of the {ad}", x)
                gelen, x = gelen or y != x, y
            if re.search(r"\btelescope$", ad):
                y = re.sub(r"\b(turns\s+the\s+)(ring)\b(?!\s+of\b)", rf"\1metal \2 of the {ad}", x)          # çocuğun parmağına yüzük takılıyordu
                gelen, x = gelen or y != x, y
                x = re.sub(r"^(Mountains|Craters|Rings|Stars|Hills|Valleys)\b(?=\s+(?:stand|rise|appear|come|glow|float|open|grow))", lambda m: f"In the round eyepiece, {m[1].lower()}", x)
            if tamir and (m := re.match(r"Something\s+(?:(?:small|tiny|round|shiny)\s+)?(?=(?:rolls|drops|falls|pops|jumps|bounces)\b)", x)):          # "Something rolls away under the bench" (garajda scooter, 221. tur)
                x = ("A tiny brass screw " if re.search("watch|clock", tamir[0], re.I) else "A small steel nut ") + x[m.end():]
            if not kadin:
                if m := re.search(r"\b(?:bee|wasp|ant|beetle|butterfly|moth|fly|snail|spider|ladybug|ladybird|cricket|dragonfly)\b[^.]*?\b(her|she)\b", x, re.I):
                    x, bocek = x[:m.start(1)] + ("its" if m[1].lower() == "her" else "it") + x[m.end(1):], True
                elif bocek:
                    x = re.sub(r"\bshe\b", "it", re.sub(r"\bher\b", "its", x))
            c[n] = x
        if hayvanli:
            _tarifi_gelsin(c, *hayvanim, ortak)
        if gelen and tarif not in c:
            c.insert(ilk, tarif)
    return " ||| ".join(" ".join(filter(None, c)) for c in sahneler)


def camdaki_cizim(metin: str) -> str:
    """"Steam climbs up the window ... She draws a small house with her finger. A drop runs down from the roof and cuts the door in half" (Artvin'de ninenin mutfağı, 220. tur): ev cama çizilidir, çatısı da kapısı da.
    Tek kişilik filmde karşısındaki sandalye boştur, yoksa oraya birini oturtuyordu."""
    sahneler, yanlar, ortak = _filmi(metin)
    for c in sahneler:
        cam, ev = "", False
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            if ev:
                c[n] = re.sub(r"\b(from|off|over|down|through|cuts|crosses|splits|erases)\s+the\s+(roof|door|chimney|window|wall)\b", r"\1 the drawn \2", x)
            if (m := re.search(r"\b(?:steam|mist|fog|frost|breath|condensation)\b[^.]*\b(window|glass|mirror|pane|windshield|windscreen)\b|\b(window|glass|mirror|pane|windshield|windscreen)\b[^.]*\b(?:fogs|mists|steams|steamed|fogged)\b", x, re.I)):
                cam = (m[1] or m[2]).lower()
            if cam and (m := re.search(r"\b(?:draws|writes|traces|paints)\s+an?\s+(?:[a-z]+\s+){0,2}?([a-z]+)(?=\s+with\s+(?:his|her|one|a)\s+(?:finger|fingertip)\b)", c[n], re.I)) and not re.search(r"\bon\s+(?:the|it)\b", c[n], re.I):
                c[n], ev = f"{c[n][:m.end()]} on the fogged {cam}{c[n][m.end():]}", m[1].lower() in ("house", "cottage", "hut", "castle", "home")
            if not yanlar:
                c[n] = re.sub(r"\b(the\s+)(?:other\s+|second\s+)?((?:chair|seat|stool|armchair)\s+(?:(?:across|opposite)\s+(?:from\s+)?|facing\s+|next\s+to\s+|beside\s+)(?:him|her)\b)", r"\1empty \2", c[n])
    return " ||| ".join(" ".join(c) for c in sahneler)


_BIRI_YAPAR = r"(?:claps|applauds|waves|whistles|calls(?:\s+out)?|shouts|laughs|coughs|knocks|sings|hums|cheers)"


def biri_kim(metin: str) -> str:
    """"Someone claps in the last row, slowly, then faster. An old usher steps into the aisle" (boş operada soprano, 217. tur): alkışlayan, hemen ardından görünen yer göstericidir; "someone" ikinci bir seyirci çizdiriyordu."""
    from otonom_denetci import _INSANLAR, _MESLEK

    sahneler, _, ortak = _filmi(metin)
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        for n, sonra in zip(olay, olay[1:]):
            if (m := re.match(rf"(?:Someone|Somebody)(?=\s+(?:\w+ly\s+)?{_BIRI_YAPAR}\b)", c[n])) and (y := re.match(
                    rf"(An?\s+((?:(?:[a-z-]+,?\s+){{0,2}})(?:{_INSANLAR}|(?:{_MESLEK}))))\s+(?=(?:\w+ly\s+)?(?:steps|stands|rises|walks|comes|appears|emerges|leans|sits|gets)\b)", c[sonra], re.I)):
                c[n], c[sonra] = f"{y[1]}{c[n][m.end():]}", f"The {y[2]}{c[sonra][y.end(1):]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_ONUN_ESYASI = r"pot|saucepan|basket|bag|handbag|hat|cap|coat|apron|headscarf|turban|glasses|cane|umbrella|plate|cup|bowl|chair|armchair|cart|stall|boat|boots?|shoes?|slippers?|skirt|dress|mittens?|gloves?|scarf"
_GOVDE = r"stomach|chest|belly|back|shoulders?|arms?|legs?|knees?|hands?|fingers|face|neck|cheeks?|forehead|brow|lap|feet|palms?|beard|moustache|mustache|hair|sleeve|sleeves"
_AYAGINA_ATAR = re.compile(r"\b(?:throws|tosses|kicks|rolls|slides|pushes|shoves|hurls|flings|scatters|spills|pours|drops|sweeps)\b[^.;]*?\s(?:under|at|before|in\s+front\s+of|across|between|against)\s+(his|her)\s+(?:bare\s+|running\s+)?"
                            r"(?:feet|legs|ankles|shins|knees|path|boots)\b", re.I)


def govdesi_kimin(metin: str) -> str:
    """"A strap tears, and the accordion slides down his stomach" (durakta kadın ve akordeoncu), "The boy throws the linen under his feet. The thief's legs fly up" (tapınaktaki hırsız, 215. tur): kendi adı henüz
    geçmeyen kişinin karnı kadının, hırsızın ayağı çocuğun sanılabilir; sahibinin adı yazılır. "lands in her soup pot" (Lizbon'da top, 217. tur): tenceresi de öyle."""
    from otonom_denetci import _INSANLAR, _MESLEK
    from otonom_edilgen import _kisileri
    from otonom_kareler import KAMERA

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(kisiler) < 2 or kisiler[0][0]:
        return metin
    for s, c in enumerate(sahneler):
        onceki_olay = next((x for x in reversed(sahneler[s - 1]) if _olay_mi(x, ortak) and not KAMERA.search(x)), "") if s else ""
        burada = [k for k in kisiler if not k[0] or any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(k[0])}\b", x, re.I) for x in c)]
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        for kendi, cins in (("his", "E"), ("her", "D")):
            sahibi = [k for k in burada if k[2] == cins]
            # "The knight kneels at the well, drinking from her cupped hands as the child drapes the cloak" (262. tur): yanında küçük bir kız da varken "her" çocuğun avucu sanılır; kahramanın adı yazılır
            if len(sahibi) > 1 and not sahibi[0][0] and olay and not any(not k[2] for k in burada) and (oznesi := re.match(r"The\s+(?:[\w-]+\s+)?([a-z]+)\b(?!['’])", c[olay[0]])) and any(
                    k[0] and k[2] != cins and k[1].split()[-1] == oznesi[1] for k in burada) and (m := re.search(rf"\b{kendi}\s+(?=(?:[\w-]+\s+)?(?:{_GOVDE})\b)", c[olay[0]])):
                adi = yasli_adi(next((x for x in c if x in ortak), ""))
                if re.fullmatch(r"(?:old\s+|elderly\s+)?(?:man|woman|boy|girl)", adi) and not re.search(rf"\b(?:{'he|him|his' if cins == 'E' else 'she|her'}|{'|'.join(re.escape(k[1].split()[-1]) for k in sahibi)})\b", c[olay[0]][:m.start()], re.I):
                    c[olay[0]] = f"{c[olay[0]][:m.start()]}the {adi}'s {c[olay[0]][m.end():]}"
            # Sahnede o cinsten tek kişi varsa ve kahraman değilse: adı geçmeden "his stomach" denemez
            if not (len(sahibi) == 1 and sahibi[0][0] and kisiler[0][2] and not any(not k[2] for k in burada)):
                continue
            # Önceki sahnenin sonunda o cinsten başkası anılıyorsa "covers his hand" onun eli olabilir: ilk_onu bakar (Timbuktu, 257. tur)
            if any(k[0] and k[2] == cins and k is not sahibi[0] and re.match(rf"The\s+(?:[\w-]+\s+)?{re.escape(k[1].split()[-1])}\b(?!['’])", onceki_olay, re.I) for k in kisiler):
                continue
            ad, gecen = sahibi[0][1], ""
            for n in olay:          # "The ground gives a low groan. A crack runs between his feet" (Efes'te nine ve torunu, 218. tur): ayak sonraki cümlede de olabilir
                x = c[n]
                m = re.search(rf"\b{kendi}\s+(?=(?:[\w-]+\s+)?(?:{_GOVDE}|{_ONUN_ESYASI})\b)", x)
                # "The dwarf sits by the fire, his beard full of icicles" (cüce demirci), "Papa covers his face": başka adla anılan kendisidir
                once = re.sub(rf"\b(?:{'|'.join(re.escape(k[1].split()[-1]) for k in burada if k[2] != cins and k[1].split()[-1] != ad.split()[-1]) or '-'})\b", "", gecen + x[:m.start() if m else len(x)], flags=re.I)
                if re.search(rf"\b(?:{re.escape(ad.split()[-1])}|{'he|him|his' if cins == 'E' else 'she|her'}|{_INSANLAR}|(?:{_MESLEK})|[a-z]+wright|dwarf|giant|elf|papa|mama|dad|daddy|mom|mum|grandpa|grandma|uncle|aunt)\b", once, re.I):
                    break
                if m:
                    c[n] = f"{x[:m.start()]}the {ad}'s {x[m.end():]}"
                    break
                gecen += f"{x} "
        for onceki, n, sonra in zip(olay, olay[1:], olay[2:]):
            if not (m := _AYAGINA_ATAR.search(c[n])) or not (y := re.match(r"The\s+((?:[\w-]+\s+)?[\w-]+)['’]s\s+(?:legs|feet|knees|ankles|boots?|heels?)\b", c[sonra], re.I)):
                continue
            kim = [k for k in burada if k[1].lower().split()[-1] == y[1].lower().split()[-1] and k[2] == ("E" if m[1].lower() == "his" else "D")]
            son = kim[0][1].split()[-1] if len(kim) == 1 else ""
            if son and re.search(rf"\b{re.escape(son)}\b", c[onceki], re.I) and not re.search(rf"\b{re.escape(son)}\b", c[n], re.I):
                c[n] = f"{c[n][:m.start(1)]}the {kim[0][1]}'s{c[n][m.end(1):]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_INSANCA_ISI = (r"fisherman|fisher|angler|robber|burglar|guard|sentry|watchman|acrobat|dancer|swimmer|diver|climber|singer|musician|builder|architect|carpenter|stranger|visitor|gentleman|lady|hermit|judge|lifeguard|"
               r"gardener|pilot|postman|messenger|athlete|runner|sprinter|boxer|king|queen|princess|emperor|knight|general|captain|philosopher|professor|comedian|clown|mechanic|engineer|detective|old\s+man|old\s+woman")
_OYUNCAK = r"toy|stuffed|plush|corduroy|teddy|rag|knitted|felt|cloth|doll|sock"
_ESYA_DEVAMI = r"wheel|tree|rock|wave|statue|door|ship|shadow|hand"
_HIZMETLI = r"kitchen|stable|serving|servant|scullery|cabin|galley"


def isiyle_anilan_hayvan(metin: str) -> str:
    """"The tall fisherman watches from the shallows" (su samuru ve balıkçıl), "She throws her friend at it" (koridordaki kız ve bez aslanı), "The kitchen boy weeps over the onions" (mutfakta gizlenen şehzade, 2 Ocak):
    insan gibi anılan hayvan ya da oyuncak ve kılık değiştiren kahraman kareye yabancı bir insan sokuyordu; filmde tek birine uyuyorsa onun adı yazılır."""
    from otonom_denetci import _insan, adindan_cinsi
    from otonom_edilgen import _tarifi_gelsin
    from otonom_kareler import _KUS_ADI, KAMERA, _ad, canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    if len(sahneler) < 2:
        return metin
    bas = sahneler[0][0]
    herkes = [("", bas, _ad(bas)), *((a, t, a.split(" ", 1)[-1]) for a, t in yanlar.items())]
    tarifler = " ".join(t for _, t, _ in herkes)
    oyuncak = [(a, t, y) for a, t, y in herkes[1:] if re.search(rf"\b(?:{_OYUNCAK})\b", t.split(" with ")[0], re.I)]
    # "In two steps the stone man kneels", "The giant holds its breath" (köydeki golem, 2 Ocak): yanına ikinci bir dev ya da insan çiziliyordu
    tastan = [h for h in herkes if re.search(r"\b(?:golem|gargoyle|snowman|scarecrow|statue)\b", h[1].split(" with ")[0], re.I)]
    if len(tastan) == 1:
        t = tastan[0]
        ad = re.search(r"\b(?:golem|gargoyle|snowman|scarecrow|statue)\b", t[1], re.I)[0].lower()
        iri = re.search(r"\b(?:huge|giant|big|massive|towering|enormous|tall)\b", t[1].split(" with ")[0], re.I) and not re.search(r"\b(?:an?|another|two)\s+(?:[\w-]+\s+)?giants?\b", metin, re.I)
        takma = re.compile(rf"\b(the)\s+(?:(?:old|big|huge|gentle|grey|gray|white)\s+)?(?:(?:stone|rock|clay|straw|snow|granite|mossy)\s+(?:man|giant|creature|figure|fellow|guardian|being|colossus){'|giant|colossus' if iri else ''})\b(?!['’-]|\s+(?:{_ESYA_DEVAMI})\b)", re.I)
        for c in sahneler:
            c[:] = [takma.sub(rf"\1 {ad}", x) if _olay_mi(x, ortak) else x for x in c]
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        gelen: list[tuple[str, str]] = []
        if all(canli_hayvan(t) for _, t, _ in herkes):
            for n in olay:
                def hangisi(m: re.Match) -> str:
                    if re.search(rf"\b{re.escape(m['is'])}\b", tarifler, re.I):
                        return m[0]
                    cumle, kus = c[n], [h for h in herkes if h[2].split()[-1] in _KUS_ADI | {"penguin", "ostrich", "swan"}]
                    uyan = [h for h in herkes if m["sifat"] and re.search(rf"\b{re.escape(m['sifat'])}\b", h[1], re.I)] or (kus if re.search(r"\b(?:feathers?|wings?|beak|bill)\b", cumle, re.I) else [])
                    if len(uyan) != 1:
                        return m[0]
                    gelen.append(uyan[0][:2])
                    return f"{m[1]} {uyan[0][2]}"
                c[n] = re.sub(rf"\b(the)\s+(?:(?P<sifat>[a-z]+)\s+)?(?P<is>{_INSANCA_ISI})\b(?!['’-])", hangisi, c[n], flags=re.I)
        elif len(oyuncak) == 1 and _insan(bas) == 1 and not re.search(r"\bfriends?\b", tarifler, re.I):
            for n in olay:
                # "her friend at it": tutulan, fırlatılan arkadaş oyuncaktır; "her friend laughs" başkası olabilir
                yeni = re.sub(r"\b((?:throws|hugs|holds|grips|squeezes|drags|carries|lifts|picks\s+up|drops|hurls|clutches|tucks|kisses|grabs|shakes|pushes|sets|puts|lays)\s+)(?:his|her)\s+(?:(?:small|little|old|brave|best|loyal|only)\s+)?"
                              r"(?:friend|companion|protector|bodyguard|comrade)\b(?!['’-])", lambda m: f"{m[1]}the {oyuncak[0][2]}", c[n], flags=re.I)
                if yeni != c[n]:
                    c[n] = yeni
                    gelen.append(oyuncak[0][:2])
        elif re.search(rf"\bthe\s+(?:{_HIZMETLI})\s+(?:boy|girl|lad|maid)\b", " ".join(c[n] for n in olay), re.I) and not re.search(rf"\b(?:{_HIZMETLI})\s+(?:boy|girl|lad|maid)\b", tarifler, re.I):
            gencler = [h for h in herkes if _insan(h[1]) == 1 and _yasi_kac(h[1]) <= 24]
            if len(gencler) == 1 and not gencler[0][0] and not re.search(rf"\bthe\s+{re.escape(gencler[0][2])}\b", " ".join(c[n] for n in olay), re.I):
                cinsi = "girl|maid" if adindan_cinsi(bas) == "woman" or re.search(r"\b(?:girl|princess)\b", gencler[0][2], re.I) else "boy|lad"
                for n in olay:
                    c[n] = re.sub(rf"\b(the)\s+(?:{_HIZMETLI})\s+(?:{cinsi})\b(?!['’-])", rf"\1 {gencler[0][2]}", c[n], flags=re.I)
        for a, t in dict.fromkeys(gelen):
            if a:
                _tarifi_gelsin(c, a, t, ortak)
    return " ||| ".join(" ".join(c) for c in sahneler)


_UNVAN = {"sir": r"knight|lord", "captain": r"captain", "doctor": r"doctor|surgeon|physician", "dr.": r"doctor|surgeon|physician", "dr": r"doctor|surgeon|physician", "professor": r"professor", "king": r"king", "queen": r"queen",
          "prince": r"prince", "princess": r"princess", "sultan": r"sultan", "sergeant": r"sergeant|soldier", "general": r"general", "chef": r"chef|cook", "inspector": r"inspector|detective", "detective": r"detective|inspector"}


def unvaniyla(metin: str) -> str:
    """"Sir Edmund draws his sword" (köprüdeki şövalye ve yamağı, 2 Ocak): tarifinde adı yazmayan şövalyenin kendisidir; model yabancı adı ikinci bir adam olarak çizebilir."""
    from otonom_denetci import _insan

    sahneler, yanlar, ortak = _filmi(metin)
    if len(sahneler) < 2:
        return metin
    herkes = [(t, a[4:] if a.startswith("the ") else "") for a, t in (("the " + tam_adi(sahneler[0][0]), sahneler[0][0]), *yanlar.items()) if _insan(t) == 1]
    tarifler = " ".join(t for t, _ in herkes)

    def kimin(m: re.Match) -> str:
        if re.search(rf"\b{re.escape(m[2])}\b", tarifler):
            return m[0]
        uyan = [ad for t, ad in herkes if ad and re.search(rf"\b(?:{_UNVAN[m[1].lower()]})\b", re.split(r"\bwearing\b|\.", t)[0], re.I)]
        return f"{'The' if not m.start() else 'the'} {uyan[0]}" if len(uyan) == 1 else m[0]
    kalip = re.compile(rf"\b({'|'.join(x.capitalize().replace('.', '[.]') for x in _UNVAN)})\s+([A-Z][a-z]{{2,}})\b(?!['’-]?\s*(?:Street|Square|Island|Bridge|Tower|Castle|Palace))")
    for c in sahneler:
        c[:] = [kalip.sub(kimin, x) if _olay_mi(x, ortak) else x for x in c]
    return " ||| ".join(" ".join(c) for c in sahneler)


def lakabiyla(metin: str) -> str:
    """"The feathered lady dives and snatches the glasses" (baykuş), "The blind fellow crawls on his hands and knees" (gözlüğü düşen köstebek), "The bot tilts its head" (istasyondaki robot, 1 Ocak): hayvan ya da robot,
    türünün lakabıyla anılınca karede yoktu. Lakap filmde tek bir canlıya uyuyorsa onun adı yazılır, tarifi yoksa gelir."""
    from otonom_denetci import _insan
    from otonom_kareler import _CINSI, _KUS_ADI, _ad, canli_hayvan
    from otonom_netlik import _AT_SOYU, _KEDI_SOYU, _KOPEK_SOYU, _YAN_TARIFI, yinelenen

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    yanlar = {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    if len(sahneler) < 2 or not yanlar:
        return metin
    herkes = [("", bas), *yanlar.items()]
    canlilar = [(a, t, (a.split(" ", 1)[-1] if a else _ad(bas))) for a, t in herkes if canli_hayvan(t) or not _insan(t)]
    robotlar = [(a, t, y) for a, t, y in canlilar if re.search(rf"\b(?:{_ROBOT_ADI})\b", y, re.I) or a and re.match(rf"[^,]*,\s+(?:an?|the)\s+(?:[\w-]+,?\s+){{0,4}}?(?:{_ROBOT_ADI})\b", t, re.I)]
    # "The elephant's trunk creeps over the railing" (saray ressamının çırağı, 1 Ocak): hortumu görünen fil karede yoktu; "The giant dips the brush" de odur
    devsiz = not re.search(r"\b(?:an?|another|two|three)\s+(?:[\w-]+\s+)?giants?\b(?!\s+[a-z]+\s+with\b)", metin, re.I)          # "The dog barks at a giant": dev başkasıdır
    for a, t, ad in canlilar:
        iri = re.search(r"\b(?:elephant|mammoth|whale|rhino|rhinoceros|hippo|hippopotamus|dinosaur|dragon|giraffe)$", ad, re.I) and not re.search(r"\b(?:giant|huge|big|large|massive|burly)\b", " ".join(z for b, z in herkes if b != a), re.I)
        for c in sahneler if a else ():
            olay = [n for n, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
            # "Two orange arms hang down behind him" (botanikçi ve orangutan, 1 Ocak): gövdesiz iki kol çizilmesin, tüyünün rengi yazılan hayvanındır
            for n in olay if (m := re.search(r"\b(black|brown|white|gr[ea]y|red|orange|ginger|golden)\s+(?:fur|hair|coat|paws)\b", t, re.I)) else ():
                if not re.search(rf"\b{re.escape(ad)}\b", " ".join(c[n] for n in olay), re.I) and not re.search(rf"\b{m[1]}\b[^,.]*\b(?:hair|fur|coat|gloves|sleeves)\b", " ".join(z for b, z in herkes if b != a), re.I):
                    c[n] = re.sub(rf"(?:^|(?<=\s))(?:(the)|(two)|an?)\s+((?:(?:long|hairy|small|big|huge|shaggy)\s+)?{m[1]}\s+(?:arms?|paws?|tail|snout|muzzle|trunk))\b(?!\s+of\b|['’-])",
                                  lambda b: f"{'The' if not b.start() else 'the'} {ad}'s {'two ' if b[2] else ''}{b[3]}", c[n], count=1, flags=re.I)
            # "The trunk sets the child down in the sawdust" (ip cambazının torunu, 1 Ocak): filin adı başka cümlede geçse de hortum onundur
            for n in olay if re.search(r"\b(?:elephant|elephant calf|mammoth|tapir)$", ad, re.I) and not re.search(r"\btree\s+trunk|\b(?:an?|his|her|old|wooden|open)\s+trunk\b", metin, re.I) else ():
                c[n] = re.sub(r"^The\s+(?=trunk\s+(?:sets|lifts|wraps|curls|reaches|sprays|swings|touches|sniffs|picks|grabs|pulls|pushes|strokes|snakes|creeps|hands|takes|steals|slides|feels|nudges|finds|holds|pats|taps|blows|sucks|comes|lowers|places|puts)\b)",
                              f"The {ad}'s ", c[n])
            # "The ranger washes the pink snout" (yer domuzu, 1 Ocak): filmin tek hayvanının burnudur
            for n in olay if len(canlilar) == 1 and not re.search(r"\bits\b|\b(?:beside|to|towards?|near|after|against|on|onto|over|behind)\s+it\b", " ".join(c[n] for n in olay), re.I) else ():
                c[n] = re.sub(rf"\b(the)\s+((?:(?:[a-z]+\s+)?(?:snout|muzzle|beak|hooves|paws(?!\s+(?:at|the|through)\b)|antlers|mane))|(?:{'|'.join(f'{y}[ ]{z}' for y, z in re.findall(r'([a-z]+) (horns?|tail|trunk|wings|gills|wattle|ears|claws)', t)) or '-'}))\b"
                              rf"(?!\s+of\b|['’-])", rf"\1 {ad}'s \2", c[n], count=1, flags=re.I) if not re.search(rf"\b{re.escape(ad)}['’]s\b", c[n], re.I) else c[n]
            # "Two black eyes appear behind the ice" (balıkçı ve fok, 1 Ocak): havada iki göz çizilmesin
            for n in olay if (m := re.search(r"\b(black|brown|green|yellow|blue|orange|red|amber|golden|dark|gr[ea]y)\s+eyes\b", t, re.I)) and not re.search(rf"\b{re.escape(ad)}\b", " ".join(c[n] for n in olay), re.I) and not re.search(
                    rf"\b{m[1]}\s+eyes\b", " ".join(z for b, z in herkes if b != a), re.I) else ():
                c[n] = re.sub(rf"^(?:Two|A\s+pair\s+of)\s+((?:(?:big|huge|glowing|bright|round|shining|small|tiny)\s+)?{m[1]}\s+eyes)\b(?!\s+of\b)", lambda b: f"The {ad}'s two {b[1]}", c[n], flags=re.I)
            # "The brown giant trots up the hill" (arıcının ayısı, 1 Ocak)
            boz, onceki = not iri and devsiz and re.search(r"\b(?:large|big|huge|massive|giant|enormous)\s+([a-z]+)\b", t, re.I), " ".join(c)
            for n in olay if boz and re.fullmatch(r"black|brown|white|gr[ea]y|red|golden", boz[1], re.I) else ():
                c[n] = re.sub(rf"\b(the)\s+{boz[1]}\s+giant\b(?!\s+(?:tree|rock|wave|wheel|statue|door|ship|hand|shadow)\b|-)", rf"\1 {ad}", c[n], flags=re.I)
            if iri and devsiz:
                for n in olay:
                    c[n] = re.sub(r"\b(the)\s+(?:(?:grey|gray|gentle|old|green|white|black|wet|friendly)\s+)?giant\b(?!\s+(?:tree|rock|wave|wheel|statue|door|ship|hand|shadow)\b|-)", rf"\1 {ad}", c[n], flags=re.I)
            var = [m[1].split(",")[0].lower() for x in c if (m := _YAN_TARIFI.match(x))]
            # "The white giant turns away" (kutup kâşifi, köpeği ve kutup ayısı, 2 Ocak): adı yeni yazılan ve cümlenin öznesi olan hayvanın tarifi de gelir
            if olay and a not in var and len(var) < 2 and any(" ".join(c) != onceki and re.match(rf"The\s+{re.escape(ad)}\s+[a-z]+", c[n]) or re.search(
                    rf"\bthe\s+{re.escape(ad)}(?:['’]s\s+(?:[\w-]+\s+){{0,2}}?(?:{_BEDENI}|arms?|legs?)\b|(?=\s+(?:dips|lays|draws|lifts|takes|sprays|holds|stands|bends)\b))", c[n], re.I) for n in olay):
                c.insert(olay[0], f"{'Third' if var else 'Second'} character: {t}")
    # "The dog lifts its ears", "The guardian licks the lamb's ears" (kuzusu olan çobanın çoban köpeği, 1 Ocak): iki hayvanlı filmde türünün genel adı
    turu = (("dog|hound|watchdog|guard(?:ian)?", rf"{_CINSI}|{_KOPEK_SOYU}|dog"),
            # "The canine bolts through the gap, and the raptor spreads its wings" (orman bekçisi, tilki ve baykuş), "The predator flinches" (çoban kızı, kurt ve kuzu, 2 Ocak)
            ("canine", rf"fox|wolf|jackal|coyote|dingo|{_CINSI}|{_KOPEK_SOYU}|dog"), (r"raptor|bird\s+of\s+prey", "eagle|hawk|falcon|owl|buzzard|kestrel|vulture|osprey|condor"),
            ("predator", "wolf|lion|lioness|tiger|tigress|leopard|jaguar|panther|lynx|cheetah|puma|cougar|hyena|bear|crocodile|alligator|shark|eagle|hawk|falcon|owl|fox|snake|viper|cobra"),
            ("bird|feathered\\s+one", "|".join(sorted(_KUS_ADI))), ("cat|feline|kitty", "|".join(("cat", *_KEDI_SOYU))),
            ("horse|steed", "|".join(("horse", *_AT_SOYU))),
            # "The insect plays the violin" (salyangoz, çekirge ve kurbağa, 1 Ocak)
            ("insect|bug", "grasshopper|cricket|beetle|ant|bee|bumblebee|ladybug|ladybird|butterfly|moth|mantis|dragonfly|firefly|cicada|wasp|fly"), ("amphibian", "frog|toad|newt|salamander|axolotl"),
            ("reptile", "turtle|tortoise|lizard|gecko|snake|viper|cobra|python|adder|crocodile|alligator|iguana|chameleon"), ("rodent", "mouse|rat|hamster|squirrel|chipmunk|beaver|marmot|gerbil|porcupine"),
            (r"big\s+cat", "lion|lioness|tiger|tigress|leopard|jaguar|panther|cheetah|puma|cougar"))
    # "The green fellow pulls at one corner", "The warty giant opens one eye", "The musician drops his bow" (aynı film): sıfatı ya da çalgısı yalnız onda olan hayvan
    for a, t, ad in canlilar if len(canlilar) > 1 and len(canlilar) == len(herkes) else ():
        otekiler, olayi = " ".join(z for b, z in herkes if b != a), " ".join(x for c in sahneler for x in c if x != bas and not _YAN_TARIFI.match(x))
        sifatlar = [z for z in re.findall(r"[a-z]{3,}", t.split(",", 1)[-1].lower()) if z not in ("the", "and", "with", "wearing", "big", "small", "little", "one", "two", "its", ad.lower()) and not re.search(rf"\b{z}\b", otekiler, re.I)]
        kaliplari = [rf"\b(the)\s+(?:{'|'.join(sifatlar)})\s+(?:{_LAKAP_ADI}|giant|musician|traveler|traveller|thief|guest|stranger|visitor)\b"] if sifatlar else []
        if re.search(r"\b(?:violin|fiddle|guitar|banjo|trumpet|flute|accordion|drum|cello|harp|saxophone)\b", t, re.I) and not re.search(r"\bmusicians?\b", f"{otekiler} {t}", re.I):
            kaliplari.append(r"\b(the)\s+(?:(?:little|small|poor|skinny)\s+)?musician\b")
        if re.search(r"\b(?:huge|giant|enormous|massive)\b", t, re.I) and not re.search(r"\b(?:huge|giant|enormous|massive|big|large)\b", otekiler, re.I) and not re.search(
                r"\b(?:an?|another)\s+(?:[\w-]+\s+)?giant\b(?!\s+[a-z]+\b)", olayi, re.I):
            kaliplari.append(r"\b(the)\s+giant\b(?!\s+(?:mushrooms?|trees?|rocks?|waves?|wheel|flowers?|leaf|leaves|doors?)\b|-)")
        for c in sahneler if kaliplari else ():
            olay = [n for n, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
            if not any(re.search(y, c[n], re.I) for n in olay for y in kaliplari):
                continue
            for n in olay:
                for y in kaliplari:
                    c[n] = re.sub(y, rf"\1 {ad}", c[n], flags=re.I)
            var = [m[1].split(",")[0].lower() for x in c if (m := _YAN_TARIFI.match(x))]
            if a and a not in var and len(var) < 2:
                c.insert(olay[0], f"{'Third' if var else 'Second'} character: {t}")
    # "The tiny animal does not move" (aynı film): boyu iki hayvandan birine uyar
    kucukler = r"tiny|small|little|newborn|baby|young|lamb|kitten|puppy|chick|cub|foal|fawn|mouse|rat|hamster|snail|frog|sparrow|robin|squirrel|hedgehog"
    for boy in (kucukler, r"big|huge|large|giant|massive|enormous|great|elephant|bear|whale|camel|horse|ox|bull|cow|buffalo|bison|moose|giraffe") if len(canlilar) > 1 else ():
        uyan = [(a, t, y) for a, t, y in canlilar if re.search(rf"\b(?:{boy})\b", (ilki := re.split(r"\bwith\b|\bwearing\b", t)[0]), re.I) and (boy == kucukler or not re.search(rf"\b(?:{kucukler})\b", ilki, re.I))]
        if len(uyan) == 1 and uyan[0][2]:
            a, t, ad = uyan[0]
            for c in sahneler:
                var = [m[1].split(",")[0].lower() for x in c if (m := _YAN_TARIFI.match(x))]
                yeni = [x if x in ortak or _YAN_TARIFI.match(x) else re.sub(rf"\b(the)\s+(?:{boy})\s+(?:animal|creature|beast{'|one' if len(canlilar) == len(herkes) else ''})\b(?!\s+of\b)", rf"\1 {ad}", x, flags=re.I) for x in c]
                # "The great beast rears back" (göçebe, deve ve engerek, 2 Ocak): adı yazılan devenin tarifi de gelir
                if yeni != c and (not a or a in var or len(var) < 2):
                    c[:] = yeni if not a or a in var else [*yeni[:(i := next(n for n, x in enumerate(c) if _olay_mi(x, ortak)))], f"{'Third' if var else 'Second'} character: {t}", *yeni[i:]]
    for lakap, turler in (*_LAKAPLAR, *_DEYIMLI, ("", ""), *(turu if len(canlilar) > 1 else ())):
        uyan = [(a, t, y) for a, t, y in canlilar if re.search(rf"\b(?:{turler})$", y, re.I)] if lakap else robotlar
        if len(uyan) != 1 or not uyan[0][2]:
            continue
        a, t, ad = uyan[0]
        otekiler = " ".join(z for b, z in herkes if b != a)
        if (lakap, turler) in turu:
            olayi = " ".join(x for c in sahneler for x in c if x != bas and not _YAN_TARIFI.match(x))
            sozler = [z for z in lakap.split("|") if z.replace("(?:ian)?", "") != ad.lower() and not re.search(rf"\b{z}s?\b", otekiler, re.I) and not re.search(
                rf"\b(?:an?|another|two|three|other|some|stray|wild)\s+(?:[\w-]+\s+)?{z}s?\b|\b{z}s\b", olayi, re.I)]
            if not sozler:
                continue
            kalip = rf"\b(the)\s+(?:(?:little|small|tiny|big|huge|great|old|poor|brave|loyal|faithful|tired|wet|lean|hungry|fierce|wild|angry|wounded|injured|frightened|startled|trembling|trapped|silent|black|white|brown|grey|golden|green)\s+)?(?:{'|'.join(sozler)})\b(?!\s+(?:house|food|collar|sled|tag|bowl|bed|cage|cart|tower|post)\b|-)"
        elif (lakap, turler) in _DEYIMLI:
            kalip = rf"\b(the)\s+(?:(?:old|proud|mighty|true|great|noble|weary)\s+)?{lakap}\b"
        elif lakap:
            if re.search(rf"\b(?:{lakap})\b", otekiler, re.I):
                continue
            kalip = rf"\b(the)\s+(?:(?:little|small|big|old|poor|wise|brave|clever|kind|grumpy|fat|plump|round|tiny)\s+)?(?:{lakap})\s+(?:{_LAKAP_ADI})\b"
        else:
            sozler = [z for z in ("robot", "bot", "android", "droid", "automaton", "machine") if z != ad.split()[-1].lower() and not re.search(rf"\b{z}s?\b", otekiler, re.I) and not re.search(
                rf"\b(?:an?|another|two|other)\s+(?:[\w-]+\s+)?{z}s?\b", " ".join(x for c in sahneler for x in c if x != bas and not _YAN_TARIFI.match(x)), re.I)]
            # "dusty game machines ... The machine wakes up with a jingle" (oyun salonundaki robot, 2 Ocak): uyanan, salonun oyun makinesidir
            if "machine" in sozler and re.search(r"\bmachines\b|\b(?:game|arcade|slot|vending|washing|sewing|coffee|ticket|pinball|knitting|printing|popcorn|claw)\s+machine\b", metin.replace(bas, ""), re.I):
                sozler.remove("machine")
            kalip = rf"\b(the)\s+(?:(?:little|small|big|old|poor|brave|clever|round|tiny|white|rusty|metal|metallic|tin)\s+)?(?:{'|'.join(sozler)})\b(?!\s+(?:gun|room|shop|parts?|oil|arm|hand|head)\b|-)"
        for c in sahneler:
            olay = [n for n, x in enumerate(c) if x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)]
            if not any(re.search(kalip, c[n], re.I) for n in olay):
                continue
            once = " ".join(c[n] for n in olay)
            for n in olay:
                # "The machine lifts its hat politely" (Ay'daki robot bahçıvan ve robot arı, 2 Ocak): kahraman da robotsa söz, parçası yazılan robotundur
                if not lakap and a and re.search(rf"\b(?:robot|{_ROBOT_ADI})\b", bas.split(",")[0], re.I):
                    c[n] = re.sub(kalip + r"(?=[^.]*?\bits\s+(?:[\w-]+\s+)?([a-z]+))?", lambda m: f"{m[1]} {ad}" if m[2] and re.search(rf"\b{m[2]}\b", t, re.I) else f"{m[1]} robot", c[n], flags=re.I)
                else:
                    c[n] = re.sub(kalip, rf"\1 {ad}", c[n], flags=re.I)
            var = [m[1].split(",")[0].lower() for x in c if (m := _YAN_TARIFI.match(x))]
            if a and a not in var and len(var) < 2 and (ad.lower() in (simdi := " ".join(c[n] for n in olay)).lower() or simdi == once):
                c.insert(olay[0], f"{'Third' if var else 'Second'} character: {t}")
    # "The goat butts the little thief gently from behind" (arıcının oğlu, ayı yavrusu ve keçi, 2 Ocak): özne bir hayvansa küçük hırsız ötekidir, insan sanılınca kişi soruları düşüyordu
    ikisi = [(t, ad) for a, t, ad in canlilar if a] if len([a for a, _, _ in canlilar if a]) == 2 and not re.search(r"\b(?:thief|thieves|robber|burglar|rascal|intruder|bandit|glutton|troublemaker)\b", " ".join(z for _, z in herkes), re.I) else []
    for c in sahneler if ikisi else ():
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        for (_, ozne), (_, oteki) in (ikisi, ikisi[::-1]):
            if oteki and any(re.search(rf"\b{re.escape(oteki.split()[-1])}\b", c[n], re.I) for n in olay):
                for n in olay:
                    c[n] = re.sub(rf"^(The\s+(?:[\w-]+\s+)?{re.escape(ozne)}\s[^.]*?\s)the\s+(?:(?:little|small|furry|sticky|greedy|cheeky|hungry|sly|clumsy|naughty|tiny)\s+)?(?:thief|robber|burglar|rascal|intruder|bandit|glutton|troublemaker)\b(?!['’-])",
                                  rf"\1the {oteki}", c[n], count=1, flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


# sıfatı tarifinde yazan ama adı filmde geçmeyen kişi sözü: "the white-turbaned man", "the plump official", "the torn-eared one"
_SIFATLI = (r"(?P<sifat>[a-z]+-[a-z]+ed|plump|fat|stout|burly|chubby|slim|skinny|thin|lanky|gaunt|tall|pale|wrinkled|bearded|mo?ustached|bald|freckled|tattooed|veiled|turbaned|hooded|masked|crowned|scarred|armou?red|helmeted|cloaked|caped|robed|uniformed|"
            r"pigtailed|ponytailed|bespectacled|braided|tiny|huge|sturdy|frail|"
            r"barefoot|bent|stooped|hunched|limping|blonde?|toothless|one-eyed|one-armed|one-legged|ginger|spotted|striped|speckled|shaggy|woolly|furry|feathered)")
TUYLU = ("ginger", "spotted", "striped", "speckled", "shaggy", "woolly", "furry", "feathered", "limping", "fat", "skinny", "bent", "plump")
_HAYVAN_ISI = (r"\s+(?:\w+ly\s+)?(?:(?:circles|soars|glides|hovers)\s+(?:high\s+|low\s+)?(?:above|over|in\s+the\s+(?:sky|air))|(?:folds|spreads|flaps|beats|unfolds|opens|stretches)\s+(?:its|his|her)\s+(?:[a-z]+\s+)?wings|"
               r"by\s+(?:its|the)\s+(?:[a-z]+\s+)?(?:tail|scruff|paws?|hind\s+legs?)|eats\s+(?:[a-z]+\s+)?(?:from|out\s+of)\s+(?:the|his|her)\s+(?:[\w-]+['’]s\s+)?(?:[a-z]+\s+)?(?:hands?|palms?)|barks(?!\s+(?:an?\s+|the\s+)?(?:order|command|out|instruction))|bleats|purrs|neighs|whinnies|meows|brays|oinks|quacks|clucks|chirps|nuzzles|wags\s+(?:its|his|her)\s+tail|"
               r"(?:stops\s+and\s+|(?:comes|runs|walks)\s+back\s+and\s+)?licks\s+(?:the|his|her)\s+(?:[\w-]+['’]s\s+)?(?:beard|face|hands?|cheeks?|nose|ears?|wounds?|tears?)|chews\s+(?:on|through)\s+(?:the|his|her|a)\s+(?:[\w-]+['’]s\s+)?(?:ropes?|shoelaces?|sleeve|hat|strap|hem|cable)|[a-z]+s\s+(?:up\s+|down\s+)?its\s+(?:[a-z]+\s+)?(?:head|ears?|tail|paws?|nose|snout|muzzle|"
               r"beak|wings?|neck|fur|trunk|horns?|hoof|hooves|claws?|jaws|teeth|tongue|back|eyes?|feathers|chin|body)|"
               r"(?:lands|perches|settles|alights)\s+on\s+(?:the|his|her)\s+(?:[\w-]+['’]s\s+)?(?:[a-z]+\s+)?(?:arm|shoulders?|glove|hand|head|wrist|finger|fist|lap|branch|perch|perched))\b")
# "The one-eyed helper drives down the slope and stops the glass with its wheel" (Mars, 1 Ocak): tekerleği, merceği olan filmin tek robotudur
_ROBOT_ISI = r"(?=\s+[a-z]+s\b[^.]*\bits\s+(?:[a-z]+\s+)?(?:wheels?|lens|antennas?|antennae|gripper|claws?|tracks|treads|screen|display|camera|sensors?|motors?|circuits|metal\s+\w+)\b)"

# Herkesin olabileceği roller: sıfatı ("the pigtailed helper") kim olduğunu söyler
_ROLU = (r"helper|assistant|saboteur|apprentice|trainee|learner|partner|rider|driver|worker|hunter|twin|sibling|messenger|courier|singer|dancer|artist|inventor|explorer|adventurer|athlete|acrobat|"
         r"fighter|warrior|genius|prankster|troublemaker|culprit|spectator|listener|onlooker|witness|survivor|rescuer|patient|prisoner|intruder|stowaway|runaway|newcomer|customer|neighbou?r|villager|islander|reader|writer|sleeper|pupil|student|cook|chef")

_TAKMASI = re.compile(r"\b(the)\s+(?:(?:old|young|little|small|brave|poor|tired|strange|silent|loyal|faithful|pale|wet|nervous|frightened|trembling|shivering|curious|clumsy|exhausted|shy|proud|elegant|muddy|soaked)\s+)?(guide|guest|visitor|hero|rascal|thief|friend|companion|helper|fugitive|stranger|newcomer|survivor|rescuer|"
                      r"swimmer|climber|traveler|traveller|champion|winner|loser|dreamer|troublemaker|prisoner|intruder|stowaway|protector|guardian|messenger|fool|rogue|scoundrel|codger|devil)\b(?!['’-]|\s+(?:dog|book|post|rope|lines?|rails?|wires?|horse|room|house|boat)\b)", re.I)
_UCAN_GIYSI = re.compile(rf"The\s+(?P<renk>{_RENGI})\s+(?P<giysi>hat|cap|scarf|shawl|glove|shoe|boot|slipper|sandal|beret|helmet|turban|veil|headscarf|cloak|cape)(?=\s+(?:\w+ly\s+)?(?:flies|falls|rolls|floats|drops|lands|blows|sails|"
                         r"tumbles|slips|comes\s+off)\b)", re.I)


def sifatiyla(metin: str) -> str:
    """"The white-turbaned man shades his eyes" (kaptanıderya), "The plump official bends closer" (haremağası), "The torn-eared one takes his piece" (kurt), "The little climber licks the worker's beard" (dağ keçisi,
    1 Ocak): filmde adı geçmeyen söz, sıfatı ya da işi yalnız birinde olan canlıdır; karede yoktu, denetçi de başkası sanıp kişi sorularını düşürüyordu."""
    from otonom_denetci import _INSANLAR, _MESLEK, _insan, adindan_cinsi
    from otonom_kareler import _ad, canli_hayvan, cogul

    sahneler, yanlar, ortak = _filmi(metin)
    bas = sahneler[0][0]
    if len(sahneler) < 2 or not yanlar or cogul(bas) or any(cogul(t) for t in yanlar.values()):
        return metin
    canlilar = [("", bas, tam_adi(bas) if _insan(bas) else _ad(bas), canli_hayvan(bas)), *((a, t, t.split(",")[0][4:], canli_hayvan(t)) for a, t in yanlar.items() if a.startswith("the "))]
    tarifler = " ".join([bas, *yanlar.values(), *{x for c in sahneler for x in c if x in ortak or x.startswith("Key object:")}])
    olayi = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))

    def bos(ad: str) -> bool:
        """Bu söz filmde kimsenin adı değil, adsız biri de onunla anılmıyor."""
        return not re.search(rf"\b{ad}s?\b(?!['’]s)", tarifler, re.I) and not re.search(rf"\b(?:an?|another|two|three|other|some|many|second)\s+(?:[\w-]+\s+)?{ad}s?\b(?!['’])|\b{ad}s\b(?!['’])", olayi, re.I)

    def izi(sifat: str, t: str) -> bool:
        if not (m := re.fullmatch(r"([a-z]+)-([a-z]+?)(?:(?<=([a-z]))\3)?ed", sifat)):
            return bool(v if (v := _izi_var(sifat, t)) is not None else re.search(rf"\b{sifat}\b", t.split("wearing")[0], re.I))
        if m[0] == "long-eared" and re.search(r"\b(?:donkey|mule|burro|hinny|rabbit|hare|bunny|aardvark|fennec|basset|spaniel)\b", t, re.I):          # "The long-eared worker stops" (Pompeii'deki eşek, 1 Ocak)
            return True
        if m[1] == "eight":          # "The eight-armed creature slides into a crack" (Koreli dalgıç, 1 Ocak)
            return bool(re.search(r"\b(?:octopus|squid|spider|tarantula)\b", t, re.I))
        sozu = rf"(?:{_SAC_SOZU}|hair)" if m[2] == "hair" else rf"{m[2]}e?s?"
        return bool(re.search(rf"\b{m[1]}(?:ed)?(?:-{m[2]}|\b,?\s+(?:[\w-]+,?\s+){{0,2}}?{sozu}\b)", t, re.I))

    kisi_sozu = rf"{_MESLEK}|{_INSANLAR}|{_LAKAP_ADI}|racer|sprinter|winner|giant|climber|digger|swimmer|rascal|thief|guest|visitor|stranger|{_ROLU}"
    hayvanlar, robotu = [y for y in canlilar if y[3]], [
        y for y in canlilar if y[0] and (re.search(rf"\b(?:{_ROBOT_ADI})$", y[2], re.I) or re.match(rf"[^,]*,\s+(?:an?|the)\s+(?:[\w-]+,?\s+){{0,4}}?(?:{_ROBOT_ADI})\b", y[1], re.I))]
    kalip = re.compile(rf"\b(?P<the>the)\s+(?:(?:old|young|little|small|big|tired|wet|brave|poor|great|kind|gentle|angry)\s+)?{_SIFATLI}\s+(?P<ad>[a-z]+)\b(?!-|['’](?!s\b)|\s+(?:{'|'.join(_KISI_BASI)})\b)", re.I)

    def kimdir(m: re.Match) -> tuple | None:
        ad, sifat = m["ad"].lower(), m["sifat"].lower()
        if "-" in sifat and re.fullmatch(r"creature|beast|animal|critter|baby|newborn|calf", ad):          # "The long-legged baby stands" (yeni doğan zürafa, 1 Ocak)
            uyan = [y for y in hayvanlar if y[2] and izi(sifat, y[1])]
            return uyan[0] if len(uyan) == 1 and bos(ad) else None
        if "-" in sifat and re.fullmatch(rf"passenger|companion|friend|guest|hero|heroine|traveler|traveller|visitor|guide|swimmer|runner|musician|{_ROLU}", ad):
            # "The blue-eyed passenger sleeps across their knees" (kamyoncunun köpeği)
            uyan = [y for y in canlilar if y[2] and izi(sifat, y[1])]
            return uyan[0] if len(uyan) == 1 and bos(ad) else None
        if ad in _KISI_BASI and "-" not in sifat and not (ad in ("one", "fellow") and sifat in TUYLU) or ad not in _KISI_BASI and not (re.fullmatch(kisi_sozu, ad) and (ad in ("twin", "sibling") or bos(ad))):
            return None          # "the bald man" tarifiyle_anilan'ın işi
        if ad in ("twin", "sibling"):          # "the bespectacled twin holds the mirror" (fenerdeki ikizler, 1 Ocak)
            uyan = [y for y in canlilar if y[2] and not y[3] and izi(sifat, y[1])]
            return uyan[0] if len(uyan) == 1 and len(canlilar) - len(hayvanlar) == 2 else None
        if sifat in ("tiny", "huge", "sturdy", "frail") and (ad in _KISI_BASI or not re.fullmatch(rf"{_ROLU}|{_KUCUK_KISI}|rascal|guest|visitor", ad)):
            return None
        if sifat in ("tiny", "huge", "sturdy", "frail"):          # "The tiny dancer turns slowly in the snow" (Prag'daki kemancı ve ufak tefek nine, 1 Ocak): gövdesi öyle olan
            uyan = [y for y in canlilar if re.search(rf"\b{sifat}\b(?:\s+[\w-]+){{0,2}}\s+(?:man|woman|boy|girl|lady|{re.escape(y[2].split()[-1])})\b", y[1].split(" with ")[0], re.I)]
            return uyan[0] if len(uyan) == 1 and uyan[0][2] and not (sifat == "tiny" and not uyan[0][3] and [y for y in canlilar if y is not uyan[0] and (y[3] or _yasi_kac(y[1]) <= 9)]) else None
        cins, az, cok = _KISI_BASI.get(ad, ("", 0, 120))
        uyan = [y for y in canlilar if y[2] and izi(sifat, y[1]) and (not y[3] or ("-" in sifat or ad in ("one", "fellow") and sifat in TUYLU) and ad not in ("man", "woman", "boy", "girl", "lady", "gentleman"))]
        uyan = [y for y in uyan if y[3] or az <= _yasi_kac(y[1]) <= cok and (not cins or adindan_cinsi(y[1]) in ("", *(("man", "boy") if cins == "E" else ("woman", "girl"))))]
        return uyan[0] if len(uyan) == 1 and not re.search(rf"\b{re.escape(ad)}\b", uyan[0][2], re.I) else None

    for c in sahneler:
        gelen: list[str] = []
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            x = kalip.sub(lambda m: f"{m['the']} {kim[2]}" if (kim := kimdir(m)) and not gelen.append(kim[0]) else m[0], x)
            if len(hayvanlar) == 1 and hayvanlar[0][2]:
                a, t, ad, _ = hayvanlar[0]
                # "He grabs the kid around the belly" (kız öğrenci ve dağ keçisi, 1 Ocak): karnından kavranan oğlaktır
                oglak = (r"|kid(?=\s+(?:around\s+the\s+(?:belly|neck)|by\s+the\s+(?:horns?|scruff|fur)|bleats|(?:stands|rises|gets\s+up|struggles)\s+(?:up\s+)?on\s+"
                         r"(?:(?:its|all|four|wobbly|trembling|shaky|thin)\s+)+legs))") if re.fullmatch(r"goat|chamois|ibex", ad) else ""
                x = re.sub(rf"\b(the)\s+(?:(?:old|young|little|small|tiny|big|tired|wet|brave|poor|fat|sly|greedy|clever|cheeky|furry|hungry|sleepy|stubborn|restless|curious|nosy|naughty|four-legged|"
                           rf"golden|white|black|brown|gr[ea]y|feathered|winged|great|mighty|proud|plump|chubby|round)\s+)?(?:([a-z]+)(?={_HAYVAN_ISI}){oglak})\b", lambda m: m[0] if m[2] and not (
                    (m[2].lower() not in _KISI_BASI or m[2].lower() in ("one", "fellow", *_YABANCI)) and re.fullmatch(kisi_sozu, m[2], re.I) and bos(m[2])) else f"{m[1]} {ad}" if not gelen.append(a) else "", x, flags=re.I)
            if len(robotu) == 1:
                x = re.sub(rf"\b(the)\s+(?:(?:old|young|little|small|big|brave|poor|one-eyed|rusty|metal|round|four-wheeled|tiny|faithful|loyal|clever)\s+){{0,2}}([a-z]+){_ROBOT_ISI}", lambda m: f"{m[1]} {robotu[0][2]}" if re.fullmatch(
                    kisi_sozu + r"|helper|friend|companion|guide|explorer|assistant|partner|hero", m[2], re.I) and m[2].lower() not in _KISI_BASI and bos(m[2]) and not gelen.append(robotu[0][0]) else m[0], x, flags=re.I)
            # "The yellow hat flies away" (1 Ocak): uçan şapka onu giyenindir
            m = _UCAN_GIYSI.match(x)
            sahibi = [y for y in canlilar if y[2] and re.search(rf"\b{m['renk']}\s+(?:[\w-]+\s+){{0,2}}?{m['giysi']}\b", y[1].split("wearing")[-1], re.I)] if m else []
            c[n] = f"The {sahibi[0][2]}'s {m['renk']} {m['giysi']}{x[m.end():]}" if len(sahibi) == 1 and not gelen.append(sahibi[0][0]) else x
        # "They come up in the pool ... She pulls off her mask ... The guide floats between them" (dalgıç, fotoğrafçı ve semender, 1 Ocak): üçü de kadrajda denen sahnede ikisi anılmışsa adsız kalan üçüncüdür
        olay = " ".join(x for x in c if _olay_mi(x, ortak))
        if len(canlilar) == 3 and re.search(r"\ball\s+three\b[^.]*\bframe\b", " ".join(c), re.I) and len({*(adsiz := [m for m in _TAKMASI.finditer(olay) if bos(m[2])])} and {m[2].lower() for m in adsiz}) == 1:
            kalan = [y for y in canlilar if y[2] and not re.search(rf"\b{re.escape(y[2].split()[-1])}\b", olay, re.I)]
            if len(kalan) > 1 and (cinsi := [(y, adindan_cinsi(y[1])) for y in canlilar if not y[3]]):          # adı geçmeyen ama zamiriyle anılan
                for zamir, ci in ((r"she|her", ("woman", "girl")), (r"he|his|him", ("man", "boy"))):
                    if len(tek := [y for y, z in cinsi if z in ci]) == 1 and len(tek) + sum(z not in ci and z != "" for _, z in cinsi) == len(cinsi) and re.search(rf"\b(?:{zamir})\b", olay, re.I):
                        kalan = [y for y in kalan if y is not tek[0]]
            # "The old hero catches it with his scarred hand" (emekli itfaiyeci ve yavru kedi, 1 Ocak): eli olan hayvan değildir
            if m := next((m for m in (re.search(rf"{_TAKMASI.pattern}[^.]*?\b(?P<iye>his|her)\s+(?:own\s+)?(?:[a-z]+\s+)?(?:hands?|fingers?|arms?|palms?|sleeves?|elbows?)\b", x, re.I) for x in c if _olay_mi(x, ortak)) if m), None):
                kalan = [y for y in canlilar if not y[3] and y[2] and adindan_cinsi(y[1]) in (("man", "boy") if m["iye"].lower() == "his" else ("woman", "girl"))]
                if len(kalan) == 1:
                    c[:] = [_TAKMASI.sub(lambda m: f"{m[1]} {kalan[0][2]}", x) if _olay_mi(x, ortak) else x for x in c]
                    gelen.append(kalan[0][0])
                kalan = []
            # "The guide taps the water. The reptile dives. The pale visitor sits down" (bataklık rehberi ve fotoğrafçı, 1 Ocak): kahramanın adı da geçiyorsa kalan insandır
            if len(kalan) == 1 and (kalan[0][3] or kalan[0][0] and canlilar[0][2] and all(
                    re.search(rf"\bthe\s+{re.escape(y[2])}\b", olay, re.I) for y in canlilar if y is not kalan[0]) and not re.search(
                    r"\b(?:mistress|master|one|man|woman|boy|girl|lady|child|kid|lad|youngster|old-timer)\b", re.sub("|".join(rf"\b{re.escape(y[2])}\b" for y in canlilar), "", olay, flags=re.I), re.I)):          # "The rescuer crawls under the smoke" (itfaiyeci, 1 Ocak): insan kalırsa iş sözü kahramanın da olabilir
                for n, x in enumerate(c):
                    c[n] = _TAKMASI.sub(lambda m: f"{m[1]} {kalan[0][2]}", x) if _olay_mi(x, ortak) else x
                gelen.append(kalan[0][0])
        var = [m[1].split(",")[0].lower() for x in c if (m := re.match(r"(?:Second|Third)\s+character:\s+([^.]*)", x, re.I))]
        for a in dict.fromkeys(gelen):
            if a and a not in var and len(var) < 2:
                c.insert(next(j for j, x in enumerate(c) if _olay_mi(x, ortak)), f"{'Third' if var else 'Second'} character: {yanlar[a]}")
                var.append(a)
    return " ||| ".join(" ".join(c) for c in sahneler)


_HAYVAN_TAKIMI = r"hood|saddle|bridle|harness|collar|leash|halter|muzzle|reins|bell"
_BEDEN_PARCASI = r"eyebrows|mo?ustache|beard|whiskers|braids?|ponytail|curls|hair|cheeks|ears|nose|turban"
_KANAT_PARCASI = r"wings?|tail|beak|paws?|claws|snout|muzzle|horns?|mane|feathers|talons|hooves"
_USTA_ISI = r"chef|cook|smith|blacksmith|potter|painter|weaver|carpenter|tailor|baker|builder|craftsman|artist|teacher|calligrapher|swordsmith|glassblower|jeweler|goldsmith|shoemaker|cobbler|sculptor|carver|mason|fisherman|archer|barber"


_UZUV_SIFATI = r"small|little|tiny|big|huge|great|massive|large|long|wet|warm|cold|soft|rough|grey|gray|white|black|brown|furry|scaly|strong|heavy"
_UZVUN_SAHIBI = {"trunk": r"elephant|mammoth", "tentacle": r"octopus|squid|kraken", "hoof": r"horse|pony|donkey|mule|goat|sheep|cow|ox|bull|deer|camel|zebra|foal|calf|lamb|reindeer|stallion|mare",
                 "paw": r"dog|cat|bear|wolf|fox|lion|lioness|tiger|leopard|panther|puppy|kitten|cub|rabbit|cheetah|lynx|raccoon|badger|otter|hound|husky",
                 "beak": r"bird|crow|raven|parrot|owl|eagle|hawk|falcon|penguin|duck|goose|swan|seagull|gull|stork|crane|heron|pelican|rooster|hen|chicken|toucan|magpie|pigeon|dove|vulture|ostrich"}


def parcasiyla_anilan(metin: str) -> str:
    """"The bushy eyebrows go up" (suşi ustası), "The black wings beat in his face" (saat kulesindeki kuzgun), "The sushi chef takes the knife" (çırağın ustası), "The veteran pulls at the lever" (tek bacaklı baba, 1 Ocak):
    yalnız bir parçasıyla ya da işiyle anılan kişi ve hayvan karede yoktu."""
    from otonom_denetci import _MESLEK, _insan
    from otonom_kareler import _DISIL, _ERIL, _ad, canli_hayvan, cogul

    sahneler, yanlar, ortak = _filmi(metin)
    bas = sahneler[0][0]
    if len(sahneler) < 2 or not yanlar or cogul(bas) or any(cogul(t) or not a.startswith("the ") for a, t in yanlar.items()):
        return metin
    herkes = [("", bas, yasli_adi(bas) if _insan(bas) else _ad(bas)), *((a, t, a[4:]) for a, t in yanlar.items())]
    tarifler = " ".join([t for _, t, _ in herkes] + [x for x in sahneler[0] if x in ortak])
    olayi = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
    insanlar = [y for y in herkes if _insan(y[1]) == 1 and not canli_hayvan(y[1])]
    cirak = re.search(r"\b(?:apprentice|pupil|student|trainee|disciple)\b", bas.split(",")[0], re.I)

    def adsiz(soz: str) -> bool:
        return not re.search(rf"\b{soz}s?\b(?!['’]s)", tarifler, re.I) and not re.search(rf"\b(?:an?|another|two|three|other)\s+(?:[\w-]+\s+)?{soz}s?\b|\b{soz}s\b(?!['’])", olayi, re.I)

    def kimin(x: str) -> tuple[str, str] | None:
        """(yan kişinin anahtarı, yeni cümle)"""
        # "The tasseled ears turn toward him" (kulağı püsküllü lama, 1 Ocak)
        # "The crown lies in the flour. His Majesty is asleep with his head on the dough" (şato mutfağındaki çocuk kral, 2 Ocak)
        if (m := re.search(r"\b(?:His|Her)\s+(?:(?:Royal|Little|Small|Tiny|Imperial)\s+)?(?:Majesty|Highness|Excellency|Grace|Lordship|Ladyship)\b(?!['’])", x)) and len(uyan := [y for y in insanlar if y[2] and re.search(
                r"\b(?:king|queen|prince|princess|sultan|sultana|emperor|empress|pharaoh|shah|khan|tsar|duke|duchess|lord|countess|governor)\b", y[1].split("wearing")[0], re.I)]) == 1:
            return uyan[0][0], f"{x[:m.start()]}{'The' if not m.start() else 'the'} {uyan[0][2]}{x[m.end():]}"
        # "The red beard laughs until the whole pier shakes" (Viking limanı, 227. tur): gülen sakal değil, sakallı adamdır
        if (m := re.match(r"The\s+((?:red|white|grey|gray|black|brown|long|big|great|blond|silver)\s+(?:beard|mo?ustache|braids?))\s+(?=(?:laughs|says|nods|sings|shouts|walks|stands|sits|goes|comes|cries|smiles|grins|roars|takes|lifts|gives|holds|pulls|looks|answers)\b)", x)) and len(
                uyan := [y for y in insanlar if y[2] and re.search(rf"\b{m[1].split()[-1]}\b", y[1], re.I)]) == 1:
            return uyan[0][0], f"The {uyan[0][2]} with the {m[1]} {x[m.end():]}"
        # "One rope begins to swing. Then the beard moves" (durgun denizdeki kaptan, 2 Ocak)
        if (m := re.match(r"(?:(?:Then|And|Now|Even|Only),?\s+)?(the)\s+(beard|mo?ustache)\b(?=\s+(?:\w+ly\s+)?[a-z]+s\b)", x, re.I)) and len(uyan := [y for y in insanlar if y[2] and re.search(rf"\b{m[2]}\b", y[1], re.I)]) == 1:
            return uyan[0][0], f"{x[:m.end(1)]} {uyan[0][2]}'s {x[m.start(2):]}"
        # "A gloved hand holds out a coin from the train window" (gazeteci çocuk ve hanımefendi, 2 Ocak)
        if (m := re.match(r"An?\s+(?:(gloved)|(tattooed)|(bandaged)|(ringed))\s+hand\b(?=\s+(?:\w+ly\s+)?[a-z]+s\b)", x)) and len(uyan := [y for y in insanlar if y[2] and re.search(
                next(z for z, y_ in zip((r"gloves?", r"tattoo\w*", r"bandaged?|bandages", r"rings?(?!\s+of)"), m.groups()) if y_), y[1], re.I)]) == 1 and uyan[0][0]:
            return uyan[0][0], f"The {uyan[0][2]}'s {x[2:].lstrip()}"
        if (m := re.match(r"The\s+(?:(tassel(?:l)?ed)|(ringed)|(tattooed)|(bandaged)|(gloved))\s+(ears?|hands?|fingers?|arms?|neck|horns?|paws?)\b(?=\s+(?:\w+ly\s+)?(?!of\b)[a-z]+)", x, re.I)):
            kok = next(z for z, y in zip((r"tassels?", r"rings?(?!\s+of)", r"tattoo\w*", r"bandaged?|bandages", r"gloves?"), m.groups()) if y)
            uyan = [y for y in herkes if re.search(rf"\b(?:{kok})\b", y[1], re.I) and (not canli_hayvan(y[1]) or re.match(r"ear|neck|horn|paw", m[6]))]
            return (uyan[0][0], f"The {uyan[0][2]}'s {m[0][4:]}{x[m.end():]}") if len(uyan) == 1 and uyan[0][2] else None
        # "He goes under, and a small trunk curls around his arm" (nehirdeki çocuk ve fil yavrusu, 2 Ocak): hortum karedeki tek filin, ufaksa yavrunundur; fil karede yoktu
        if (m := re.search(rf"(?:^|,\s+(?:and|but|then)\s+|\bthen\s+)(an?)\s+((?:(?:{_UZUV_SIFATI})\s+)?({'|'.join(_UZVUN_SAHIBI)}))\s+(?=(?:\w+ly\s+)?[a-z]+s\b)", x, re.I)) and (
                uyan := [y for y in herkes if y[0] and canli_hayvan(y[1]) and re.fullmatch(_UZVUN_SAHIBI[m[3].lower()], _ad(y[1]), re.I)]):
            if len(uyan) > 1:
                ufak = re.search(r"\b(?:small|little|tiny)\b", m[2], re.I)
                uyan = [y for y in uyan if bool(re.search(r"\b(?:baby|young|newborn|small|little|tiny|calf|cub|pup|foal|kitten)\b", y[1].split(" with ")[0], re.I)) == bool(ufak)]
            if len(uyan) == 1 and not re.search(rf"\b{re.escape(_ad(uyan[0][1]))}\b", x, re.I):
                return uyan[0][0], f"{x[:m.start(1)]}{'The' if m[1][0] == 'A' else 'the'} {uyan[0][2]}'s {m[2]} {x[m.end():]}"
        # "She takes off the leather hood and turns the boy's hand palm up" (kartalcı kadın, 2 Ocak): başlık kartalındır, kartal karede yoktu
        if m := re.search(rf"\b(?:takes\s+off|removes|unbuckles|unties|loosens|tightens|pulls\s+off|slips\s+off|lifts\s+off|unhooks)\s+(the)\s+(?=(?:[a-z]+\s+)?({_HAYVAN_TAKIMI})\b(?!['’]))|\b(?:pulls|takes|lifts|slips|tugs|yanks)\s+(the)\s+(?=(?:[a-z]+\s+)?({_HAYVAN_TAKIMI})\s+(?:off|loose|away)\b(?!\s+(?:of\s+)?(?:the|its|his|her)\b(?!\s+teeth)))", x, re.I):
            m_bas, m_takim = m.start(1) if m[1] else m.start(3), m[2] or m[4]          # "She pulls the hood off with her teeth" (Moğol kartalcının kızı, 2 Ocak)
            uyan = [y for y in herkes if re.search(rf"\b{m_takim}\b", y[1], re.I)]
            if len(uyan) == 1 and uyan[0][2] and canli_hayvan(uyan[0][1]):
                return uyan[0][0], f"{x[:m_bas]}the {uyan[0][2]}'s {x[m.end():]}"
        if m := re.match(rf"The\s+([a-z]+)\s+({_BEDEN_PARCASI}|{_KANAT_PARCASI})\b(?=\s+(?:\w+ly\s+)?(?!of\b)[a-z]+)", x):
            uyan = [y for y in herkes if re.search(rf"\b{m[1]}\s+(?:[\w-]+\s+)?{m[2]}\b", y[1].split("wearing")[0], re.I)]
            if not uyan and re.fullmatch(_KANAT_PARCASI, m[2]):          # "a large black raven": kanadı da karadır
                uyan = [y for y in herkes if canli_hayvan(y[1]) and re.search(rf"\b{m[1]}\b", y[1].split(" with ")[0], re.I)]
            # "The horse paws at the ice" (fenerli köy, 2 Ocak): "The horse's horse paws" yazılıyordu, eşeleyen atın kendisidir
            return (uyan[0][0], f"The {uyan[0][2]}'s {m[1]} {m[2]}{x[m.end():]}") if len(uyan) == 1 and m[1] not in uyan[0][2].lower().split() else None
        # "His child slides down into his arms" (gemi ustası ve kızı), "His small guest falls asleep on the warm copper hand" (kütüphaneci robot ve fare, 1 Ocak)
        if (m := re.search(r"\b(?:his|her|its)\s+(?:(?:own|little|only|brave)\s+)?(child|kid)\b(?!['’-])", x, re.I)) and not re.search(r"\b(?:childr?e?n?|kids?)\b", tarifler, re.I) and len(uyan := [
                y for y in herkes[1:] if re.search(r"\b(?:son|daughter)$", y[2], re.I)]) == 1 and len([y for y in insanlar if _yasi_kac(y[1]) <= 15]) == 1:
            return uyan[0][0], f"{x[:m.start()]}{'The' if not m.start() else 'the'} {uyan[0][2]}{x[m.end():]}"
        if len(herkes) == 2 and herkes[1][2] and (canli_hayvan(herkes[1][1]) or _yasi_kac(herkes[1][1]) <= 9) and (m := re.search(
                r"\b(?:his|her|its)\s+(?:small|little|tiny|furry|feathered)\s+(guest|friend|companion|helper|passenger|visitor|assistant|partner)\b(?!['’-])", x, re.I)) and adsiz(m[1]):
            return herkes[1][0], f"{x[:m.start()]}{'The' if not m.start() else 'the'} {herkes[1][2]}{x[m.end():]}"
        # "The father-to-be freezes with the bread in his mouth" (hamile itfaiyecinin kocası, 1 Ocak)
        if (m := re.search(r"\b(the)\s+(?:(father|dad)|mother|mom|mum)-to-be\b(?!['’])", x, re.I)) and len(uyan := [y for y in insanlar if (_ERIL if m[2] else _DISIL).search(y[1].split("wearing")[0]) and _yasi_kac(y[1]) >= 18]) == 1 and uyan[0][2]:
            return uyan[0][0], f"{x[:m.start()]}{m[1]} {uyan[0][2]}{x[m.end():]}"
        # "The cleaning lady plays one chord" (temizlikçi), "The hair artist leans on the wall" (kuaför, 1 Ocak): işinin kökü adındadır
        if (m := re.search(r"\b(the)\s+(?:(?:old|young|tall|tired)\s+)?(?:([a-z]{3,})ing|([a-z]{4,}))\s+(?:artist|lady|woman|man|master|girl|boy|guy|worker|expert|specialist)\b(?!['’-])", x, re.I)) and not re.search(
                rf"\b{m[2] or m[3]}(?:ing)?\s+(?:artist|lady|woman|man|master|girl|boy|guy|worker)\b", tarifler, re.I):
            uyan = [y for y in insanlar if re.match(rf"{m[2] or m[3]}[a-z]{{1,7}}$", y[2].split()[-1], re.I)]
            if len(uyan) == 1:
                return uyan[0][0], f"{x[:m.start()]}{m[1]} {uyan[0][2]}{x[m.end():]}"
        # "The bride-to-be screams", "The night watchman writes in his notebook" (1 Ocak)
        if (m := re.search(r"\b(the)\s+([a-z]+)-to-be\b", x, re.I)) and [y for y in insanlar if y[2].lower() == m[2].lower()]:
            return next(y[0] for y in insanlar if y[2].lower() == m[2].lower()), f"{x[:m.start()]}{m[1]} {m[2]}{x[m.end():]}"
        if (m := re.search(r"\b(the)\s+night\s+(?:watchman|guard|porter)\b(?!['’])", x, re.I)) and len(uyan := [y for y in insanlar if re.search(r"(?:guard|watchman|porter|guardsman|sentry)$", y[2], re.I)]) == 1:
            return uyan[0][0], f"{x[:m.start()]}{m[1]} {uyan[0][2]}{x[m.end():]}"
        # "The giantess drops the iron" (sirkin güçlü kadını, yanında fil yavrusu varken de, 1 Ocak)
        if (m := re.search(r"\b(the)\s+giantess\b(?!['’])", x, re.I)) and len(uyan := [y for y in insanlar if re.search(r"\b(?:huge|giant|enormous|massive|tall|big|large|towering)\s+(?:[\w-]+\s+){0,2}?woman\b", y[1], re.I)]) == 1:
            return uyan[0][0], f"{x[:m.start()]}{m[1]} {uyan[0][2]}{x[m.end():]}"
        # "The tiny matriarch blows out the flame" (gelinin ninesi, 1 Ocak)
        if (m := re.search(r"\b(the)\s+(?:(?:tiny|old|proud|little|wise)\s+)?(?:(matriarch|granny|nana|crone)|(patriarch|greybeard|old-timer))\b(?!['’])", x, re.I)) and adsiz(m[2] or m[3]):
            uyan = [y for y in insanlar if _yasi_kac(y[1]) >= 58]
            if len(uyan) == 1 and bool((_DISIL if m[2] else _ERIL).search(uyan[0][1])):
                return uyan[0][0], f"{x[:m.start()]}{m[1]} {uyan[0][2]}{x[m.end():]}"
        # "Her workmate pulls at a flipper" (kutuptaki sondajcı, 1 Ocak)
        if (m := re.search(r"\b(?:his|her|the)\s+(?:(?:young|old|tired)\s+)?(workmate|co-?worker|colleague|teammate|partner|buddy|sidekick)\b(?!['’])", x, re.I)) and len(insanlar) == 2 and not insanlar[0][0] and re.fullmatch(
                r"colleague|assistant|partner|friend|helper|co-?worker|teammate|workmate|apprentice|trainee|sidekick", insanlar[1][2], re.I) and insanlar[1][2].lower() != m[1].lower():
            return insanlar[1][0], f"{x[:m.start()]}{'The' if not m.start() else 'the'} {insanlar[1][2]}{x[m.end():]}"
        # "Her trainer hobbles closer with a bottle" (maratoncu ve antrenörü, 1 Ocak)
        if (m := re.search(r"\b(?:his|her)\s+(?:(?:old|young|tired|loyal)\s+)?(trainer|coach|instructor|mentor|teacher)\b(?!['’])", x, re.I)) and len(uyan := [
                y for y in insanlar[0 if insanlar and insanlar[0][0] else 1:] if re.search(r"(?:trainer|coach|instructor|mentor|teacher|master)$", y[2], re.I)]) == 1 and uyan[0][2].lower() != m[1].lower():
            return uyan[0][0], f"{x[:m.start()]}{'The' if not m.start() else 'the'} {uyan[0][2]}{x[m.end():]}"
        # "The young scientist shrugs" (aynı film): işi yazmayan genç, filmin tek gencidir
        if (m := re.search(rf"\b(the)\s+(young|old|elderly)\s+({_MESLEK})\b(?!['’-])", x, re.I)) and m[3].lower() not in _KISI_BASI and adsiz(re.escape(m[3])):
            yaslar = sorted(((_yasi_kac(y[1]), y) for y in insanlar), key=lambda z: z[0], reverse=m[2].lower() != "young")
            if len(yaslar) > 1 and (yaslar[0][0] <= 32 and yaslar[1][0] >= yaslar[0][0] + 10 if m[2].lower() == "young" else yaslar[0][0] >= 58 and yaslar[1][0] <= yaslar[0][0] - 12):
                return yaslar[0][1][0], f"{x[:m.start()]}{m[1]} {yaslar[0][1][2]}{x[m.end():]}"
        if len(insanlar) != 2 or insanlar[0][0]:
            return None
        oteki = insanlar[1]
        # "The cook lifts her owner into a boat", "The nobleman clings to her sleeve" (Pompei'deki aşçı, 1 Ocak)
        if oteki[2] == "master" and re.search(r"\b(?:slave|servant|maid|maidservant|serf)\b", bas.split(",")[0], re.I) and (
                m := re.search(r"\b(?:(his|her)\s+(?:owner|lord)|(the)\s+(?:nobleman|owner|patrician|lord))\b(?!['’-]|\s+of\b)", x, re.I)) and adsiz("(?:nobleman|owner|patrician|lord)"):
            return oteki[0], f"{x[:m.start()]}{m[1] or m[2]} master{x[m.end():]}"
        # "The courier holds the pizza box over the tomato" (dağıtıcının öteki adı, 1 Ocak)
        for kisi, soz in ((r"delivery\s+(?:man|boy|woman|girl|driver|guy)", r"courier|deliveryman|messenger"), (r"police\s*(?:man|woman|officer)", r"cop|officer|constable"),
                          (r"fire\s*(?:man|fighter|woman)", r"rescuer|firefighter|fireman"), (r"fisher(?:man|woman)", r"angler|seaman"), (r"(?:taxi|cab|cart|bus|truck)\s+driver", r"cabbie|chauffeur|trucker|coachman")):
            for y in insanlar[1:] if re.fullmatch(kisi, oteki[2], re.I) else ():
                if (m := re.search(rf"\b(the)\s+(?:young\s+|old\s+|tired\s+)?({soz})\b(?!['’-])", x, re.I)) and adsiz(m[2]):
                    return y[0], f"{x[:m.start()]}{m[1]} {y[2]}{x[m.end():]}"
        if cirak and oteki[2] == "master" and (m := re.match(rf"The\s+(?:[a-z]+\s+)?({_USTA_ISI})\b(?!['’-])", x)) and adsiz(m[1]):
            return oteki[0], f"The master{x[m.end():]}"
        return None

    for c in sahneler:
        gelen = []
        for n, x in enumerate(c):
            while _olay_mi(x, ortak) and (y := kimin(x)) and y[1] != x:
                x = c[n] = y[1]
                gelen += [y[0]] * bool(y[0])
        for a in gelen:
            var = [z for z in c if re.match(r"(?:Second|Third)\s+character:", z)]
            if len(var) < 2 and not any(f" character: {a}," in z.lower() for z in var):
                c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{'Third' if var else 'Second'} character: {yanlar[a]}")
    return " ||| ".join(" ".join(c) for c in sahneler)


_YASLI_YOLCU = r"passenger|traveler|traveller|visitor|guest|customer|client|villager|neighbor|neighbour|listener|spectator|stranger"
_KUCUK_KISI = (r"swimmer|listener|climber|helper|singer|dancer|artist|hero|heroine|genius|captain|explorer|musician|adventurer|fighter|warrior|traveler|traveller|visitor|guest|runner|thief|sailor|inventor|dreamer|"
               r"rascal|troublemaker|stowaway|passenger|customer|navigator|scientist|engineer|drummer|pirate|astronaut|chef|builder|mechanic|farmer|fisherman|hunter|knight|magician|wizard|doctor|nurse|teacher|tailor|potter|"
               r"conductor|director|reporter|photographer|guard|watchman|judge|champion|athlete|acrobat|driver|diver|boss|chief|general|assistant|apprentice|painter|baker|cook|gardener|detective|pilot|reader|sleeper|rider|student|stargazer|racer|goalkeeper|sculptor|weaver|(?:samba|dancing|carnival)\s+(?:queen|king)")


def cocuk_takmasi(metin: str) -> str:
    """"The little swimmer takes a breath and dives" (Koreli dalgıç nine), "The little listener takes off one red mitten" (metro kemancısı, 1 Ocak): filmin tek çocuğudur; karede yoktu, denetçi yabancı sanıyordu."""
    from otonom_denetci import _insan
    from otonom_kareler import _ad, canli_hayvan, cogul

    sahneler, yanlar, ortak = _filmi(metin)
    herkes = [("", sahneler[0][0]), *yanlar.items()]
    cocuklar = [(a, t) for a, t in herkes if _insan(t) == 1 and not canli_hayvan(t) and _yasi_kac(t) <= 14]
    # "The tiny thief gives his sister the last cookie" (sekiz yaşındaki ablanın dolaptaki kardeşi, 1 Ocak): iki çocuğun belirgin küçüğüdür
    if len(cocuklar) == 2 and abs(_yasi_kac(cocuklar[0][1]) - _yasi_kac(cocuklar[1][1])) >= 3:
        cocuklar = [min(cocuklar, key=lambda y: _yasi_kac(y[1]))]
    if len(sahneler) < 2 or len(cocuklar) != 1 or any(cogul(t) or canli_hayvan(t) and re.search(r"\b(?:small|tiny|little|baby|young|newborn)\b", t, re.I) and not re.search(r"\b(?:octopus|frog|fish|crab|snail|turtle|parrot)\b", t, re.I)
                                                      for a, t in herkes if (a, t) != cocuklar[0]):
        return metin
    a, t = cocuklar[0]
    from otonom_denetci import _MESLEK

    ad, tarifler = a[4:] if a else _ad(t), " ".join(t for _, t in herkes)
    olayi = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
    # "The young stargazer climbs the stairs" (gökbilimcinin kızı, 1 Ocak): babasının işiyle anılan genç, çocuğun kendisidir
    for c in sahneler if min((_yasi_kac(y) for b, y in herkes if b != a and _insan(y) == 1 and not canli_hayvan(y)), default=0) >= 30 else ():
        c[:] = [re.sub(rf"\b(the)\s+(?:little|young)\s+(?:{_MESLEK}|stargazer|farmer)\b(?!['’]s\s+(?:{'|'.join(_KISI_BASI)})|-)", lambda m: f"{m[1]} {ad}" if re.search(
            rf"\b{re.escape(m[0].split()[-1])}\b|\bstargazer|\bfarmer", f"{tarifler} {m[0]}", re.I) and re.search(rf"\b{re.escape(m[0].split()[-1])}\b|\bastronomer\b", tarifler, re.I) else m[0], x, flags=re.I)
                if _olay_mi(x, ortak) and (not a or any(f" character: {a}," in y for y in c)) else x for x in c]
    for c in sahneler:
        for n, x in enumerate(c):
            if _olay_mi(x, ortak) and (m := re.search(rf"\b(the)\s+(?:little|small|tiny|young|smallest|littlest|tiniest|youngest)\s+({_KUCUK_KISI})\b(?!['’-]|\s+(?:statue|figure|doll|toy|boat|book)\b)", x, re.I)) and not re.search(
                    rf"\b{m[2]}s?\b", tarifler, re.I) and not re.search(rf"\b(?:an?|another|two)\s+(?:[\w-]+\s+)?{m[2]}s?\b", olayi, re.I):
                c[n] = f"{x[:m.start()]}{m[1]} {ad}{x[m.end():]}"
                var = [y for y in c if re.match(r"(?:Second|Third)\s+character:", y)]
                if a and len(var) < 2 and not any(f" character: {a}," in y for y in var):
                    c.insert(next(j for j, y in enumerate(c) if _olay_mi(y, ortak)), f"{'Third' if var else 'Second'} character: {t}")
                break
    # "A camel driver's boy stumbles out of the dust" (Selçuklu yolu), "a child slides across the floor in his socks" (feribotun garsonu, 2 Ocak): sahneye tarifiyle gelen çocuktur, yabancı sanılıp kişi ve el soruları düşüyordu
    for c in sahneler if a and ad in ("boy", "girl") else ():
        if any(f" character: {a}," in y for y in c) and not any(_olay_mi(y, ortak) and re.search(rf"\bthe\s+(?:[a-z]+\s+)?{ad}\b|\b(?:children|kids|boys|girls)\b", y, re.I) for y in c):
            for n, x in enumerate(c):
                if _olay_mi(x, ortak) and (m := re.search(rf"\b(an?)\s+(?:(?:small|little|young|tiny)\s+)?(?:child|kid|(?:[a-z]+\s+)?(?!(?:child|boy|girl|doll|soldier)\b)[a-z]+['’]s\s+{ad}|{ad})\b(?!['’-]|\s+(?:of|from|in\s+the\s+(?:photo|picture)))", x, re.I)) and not re.search(
                        r"\b(?:like|as)\s+$", x[:m.start()], re.I):
                    c[n] = f"{x[:m.start()]}{'The' if m[1][0] == 'A' else 'the'} {ad}{x[m.end():]}"
                    break
    return " ||| ".join(" ".join(c) for c in sahneler)


_CIRAK_SOZU = r"apprentice|trainee|pupil|disciple"
_USTA_SOZU = r"master|mistress|boss|owner"
# Kim olduğunu söylemeyen sözler: bir işin genel adı ya da yarışın sonucu. "the king", "the nurse" gibi ayrı bir kişiyi gösterenler burada yoktur
_GENEL_IS = (r"viking|champion|champ|boxer|fighter|wrestler|norseman|scientist|detective|inspector|investigator|sleuth|researcher|worker|workman|labou?rer|athlete|player|artist|artisan|craftsman|craftswoman|tradesman|professional|expert|specialist|performer|musician|merchant|employee|official|veteran|carver|digger|maker|"
             r"mail\s+carrier|mailman|seaman|mariner|navigator|seafarer|newsboy|builder|repairman|handyman|technician|mechanic|sportsman|competitor|contestant|novice|initiate|beginner|rookie|rider|hunter|"
             rf"clerk|businessman|businesswoman|executive|banker|cook|chef|[a-z]{{3,}}(?:maker|monger|wright)|{_CIRAK_SOZU}|{_USTA_SOZU}")
_GENEL_SONUC = r"winner|loser|champion|victor|islander|northerner|southerner|highlander|(?:space|moon)\s+(?:travell?er|walker)|spacewoman|spaceman|cosmonaut|lad|schoolgirl|schoolboy|teenager|fellow|newcomer|latecomer|daredevil|dreamer|optimist|pessimist|joker|fool|rogue|scoundrel|codger"
_MESLEKSIZ = r"tourist|bride|groom|visitor|guest|customer|client|patient|passenger|hitchhiker|stranger|boy|girl|child|(?:grand)?(?:son|daughter|father|mother|ma|pa)|brother|sister|uncle|aunt|nephew|niece|cousin|wife|husband|neighbou?r|widow|widower|prisoner|hostage"
_BINENIN_ISI = r"(?:rides|gallops|trots|mounts|swings\s+into\s+the\s+saddle|climbs\s+(?:onto|on))\b"
_ADSIZ_KISI = re.compile(rf"\b(?P<the>the)\s+(?P<sifat>(?:(?!(?:the|an?|his|her|its|and|or|of|other|two|three)\b)[a-z-]+\s+){{0,2}}?)(?P<ad>{_GENEL_IS}|{_GENEL_SONUC}|(?<=[a-z]\s)(?:man|woman|boy|girl))\b"
                         r"(?P<izi>['’]s)?(?!-|\s+(?:who|whose|that|in|with|from|at|of|on)\b)", re.I)


# Kahramanın karşısına çıkan kişi: tarifi yoksa da kahraman sayılmaz
_BASKASININ_ISI = (r"(?:prison\s+|security\s+|palace\s+)?guards?|soldier|policem[ae]n|policewoman|officer|cop|sheriff|judge|king|queen|emperor|empress|sultan|prince|princess|pharaoh|boss|owner|landlord|thief|robber|burglar|pirate|waiter|waitress|"
                   r"customer|client|passenger|visitor|guest|stranger|messenger|referee|umpire|opponent|enemy|attacker|intruder|neighbou?r|mother|father|daughter|son|sister|brother|uncle|aunt|cousin|niece|nephew|wife|husband|bride|groom|friend|"
                   r"companion|partner|spectator|audience|host|hostess|villager|priest|assistant|apprentice|helper|adult|patient|god|goddess|angel|ghost|witch")


def isiyle_anilan_kahraman(metin: str) -> str:
    """"A woman in her thirties, tall, freckled ... The ranger lifts the lantern" (sisli ormandaki korucu, 219. tur): tarifinde işi yazmayan kahraman yabancı sanılıyor, kareye ikinci bir kişi girebiliyor ve
    kişi sorusu hiç sorulmuyordu. Filmi açan ya da iki sahnede iş gören, tarifi olmayan tek iş sahibi kahramandır; karşısındakini ("hands him") ya da öbür cinsi ("his cap") gösteren cümle varsa dokunulmaz."""
    from otonom_denetci import _MESLEK, _insan, adindan_cinsi
    from otonom_kareler import KAMERA, _ad, canli_hayvan, cogul
    from otonom_netlik import _GIYSIYLE_IS

    sahneler, yanlar, ortak = _filmi(metin)
    bas = sahneler[0][0]
    cins = adindan_cinsi(bas)
    if len(sahneler) < 2 or cins not in ("man", "woman") or _ad(bas) != cins or _insan(bas) != 1 or cogul(bas):
        return metin
    olay = [[n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)] for c in sahneler]
    hepsi = " ".join(c[n] for c, o in zip(sahneler, olay) for n in o)
    tarifler = " ".join([bas, *yanlar.values(), *(x for x in sahneler[0] if x in ortak)])
    kalip = re.compile(rf"(?:^|(?<=[,;]\s)|(?<=\band\s)|(?<=\bwhile\s)|(?<=\bas\s))the\s+(?:(?:old|young|tired|brave|lone)\s+)?({_MESLEK}|fishwife|alewife|warrior)(?=\s+(?:\w+ly\s+)?(?!(?:is|was|has)\b)[a-z]+s\b)", re.I)
    isler = [{m[1].lower() for n in o for m in kalip.finditer(c[n])} for c, o in zip(sahneler, olay)]
    yok = [x for x in set().union(*isler) if not re.search(rf"\b{re.escape(x)}s?\b", tarifler, re.I)]
    if len(yok) != 1 or re.fullmatch(_BASKASININ_ISI, isi := yok[0]) or not (sum(isi in y for y in isler) > 1 or olay[0] and (m := kalip.match(sahneler[0][olay[0][0]])) and m[1].lower() == isi):
        return metin
    oteki = "he|his|him" if cins == "woman" else "she|her|hers"
    kendi = r"him\b" if cins == "man" else r"her\b(?=\s*(?:[.,;!]|$|(?:and|to|by|in|on|from|with|into|onto|at|over|down|up|back|out|the|an?)\b))"
    karsi = [t for t in yanlar.values() if not canli_hayvan(t) and adindan_cinsi(t) in (("man", "boy") if cins == "woman" else ("woman", "girl"))]
    if re.search(rf"\b(?:an?|another|two|some|his|her|their)\s+(?:[\w-]+\s+)?{re.escape(isi)}\b|\b{re.escape(isi)}s\b", hepsi, re.I):
        return metin
    # "The fishwife rolls the barrel ... The woman studies her boots" (Galata'da balıkçı kadın), "The warrior swings the axe" (zincir zırhlı baba, 220. tur): adının cinsi ya da giysisi kahramanı gösterir
    hemcinsi = any(not canli_hayvan(t) and adindan_cinsi(t) in ((cins, "girl") if cins == "woman" else (cins, "boy")) for t in yanlar.values())
    belli = not hemcinsi and re.search(r"(?:woman|wife|maid)$" if cins == "woman" else r"(?:herds|fisher|wood|crafts|plough|plow|ferry|boat|milk)man$", isi) or any(k.search(bas) and isi in y.split() for k, y in _GIYSIYLE_IS)
    if not belli and re.search(rf"\bthe\s+(?:old\s+|young\s+)?{cins}\b(?!\s+in\b)", hepsi, re.I):
        return metin
    for c, o in zip(sahneler, olay):
        for n in o:
            if re.search(rf"\b{re.escape(isi)}\b", c[n], re.I) and (not karsi and re.search(rf"\b(?:{oteki})\b", c[n], re.I) or re.search(rf"\b{re.escape(isi)}\s+(?:\w+ly\s+)?[a-z]+s\s+(?:{kendi})", c[n], re.I)):
                return metin
    for c, o in zip(sahneler, olay):
        for n in o:
            c[n] = re.sub(rf"\b(the)\s+(?:(?:old|young|tired|brave|lone)\s+)?{re.escape(isi)}\b(?!-|\s+(?:hat|uniform|suit|station|costume|doll|statue|puppet|figure|school|badge|car|truck|hut|tower|boat|house)\b)", rf"\1 {cins}", c[n], flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


def sahnede_kalan(metin: str) -> str:
    """"The worker drops the hide" (derici), "The winner puts his flat cap on the boxer's chest" (gazeteci çocuk), "The islander slaps her knee" (fenercinin dulu, 1 Ocak): başka kuralın çözemediği söz, cinsiyeti,
    yaşı ve işi uyan, o cümlede adı geçmeyen tek kişinindir; iki kişi kalıyorsa söz değişmez."""
    from otonom_denetci import _insan, adindan_cinsi
    from otonom_kareler import _ad, canli_hayvan, cogul

    sahneler, yanlar, ortak = _filmi(metin)
    bas = sahneler[0][0]
    if len(sahneler) < 2 or any(not a.startswith("the ") for a in yanlar):
        return metin
    herkes = [("", bas, _ad(bas)), *((a, t, a[4:]) for a, t in yanlar.items())]
    kisiler = [y for y in herkes if y[2] and _insan(y[1]) == 1 and not canli_hayvan(y[1]) and not cogul(y[1])]
    robot = next((y for y in herkes if re.search(r"\b(?:robot|android|droid)\b", y[1].split(",")[0], re.I)), None)
    hayvanli = any(canli_hayvan(t) for _, t, _ in herkes)
    tarifler = " ".join([t for _, t, _ in herkes] + [x for x in sahneler[0] if x in ortak])
    olayi = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))

    def cinsi(t: str) -> str:
        return {"man": "E", "boy": "E", "woman": "D", "girl": "D"}.get(adindan_cinsi(t) or "", "")

    def kimi(m: re.Match, x: str) -> tuple | None:
        ad, sifat = m["ad"].lower(), m["sifat"].lower().split()
        if m["izi"] and re.match(r"\s+(?:[a-z]+\s+)?(?:son|daughter|child|boy|girl|wife|widow|husband|widower|(?:grand)?(?:son|daughter)|apprentice|assistant|shop|house|workshop|hut|stall)\b", x[m.end():], re.I):
            return None          # "The kite maker's son leans on his shoulder" (1 Ocak)
        kisi = ad in ("man", "woman", "boy", "girl")
        if not kisi and re.search(rf"\b{ad}s?\b(?!['’]s)", tarifler, re.I) or re.search(rf"\b(?:an?|another|two|three|some|other)\s+(?:[\w-]+\s+){{0,2}}?{ad}s?\b|\b{'men' if ad == 'man' else 'women' if ad == 'woman' else ad + 's'}\b(?!['’])", olayi, re.I):
            return None
        if hayvanli and ({"little", "small", "tiny", "furry", "feathered", "striped"} & {*sifat} or ad == "digger") or any(re.search(r"-(?:eared|tailed|furred|winged|beaked|horned|nosed|necked|footed)$", z) for z in sifat):
            return None
        # "The cook waves his arms" (çorbayı taşıran koca, 1 Ocak): ocağın başındaki
        if ad in ("cook", "chef") and not re.search(r"\b(?:stirs?|pots?|pans?|stove|kitchen|oven|ladle|soup)\b", f"{tarifler} {olayi}", re.I):
            return None
        # "The office worker takes off his wet shoes" (dalgıç anne ve takım elbiseli oğlu, 1 Ocak): takım elbise giyendir
        if ad in ("worker", "clerk") and "office" in sifat or re.fullmatch(r"businessman|businesswoman|executive|banker|clerk", ad):
            uyan = [y for y in kisiler if re.search(r"\b(?:suit|necktie|tie|blazer)\b(?!\s+of)", y[1].split("wearing")[-1], re.I) and not re.search(r"\b(?:wet|space|swim|racing|diving|track|jump)\s*suit", y[1], re.I)]
            return uyan[0] if len(uyan) == 1 else None
        # "The worker lifts his pickaxe" (sokağın altında kazı, 2 Ocak): iş tulumunu ya da baretini giyen
        if re.fullmatch(r"worker|workman|labou?rer|builder|digger", ad) and len(uyan := [y for y in kisiler if re.search(
                r"\b(?:overalls?|coveralls?|boiler\s+suit|hard\s+hat|safety\s+(?:vest|helmet)|tool\s+belt)\b", y[1], re.I)]) == 1 and not re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(uyan[0][2])}\b", x, re.I):
            return uyan[0]
        # "The apprentice covers his head" (yirmi ikisindeki yeğen), "The master lowers the stick" (fırıncı ve on altısındaki köle, 1 Ocak): aralarında on iki yaş olan iki kişinin genci ya da yaşlısıdır
        if re.fullmatch(_CIRAK_SOZU, ad) or re.fullmatch(_USTA_SOZU, ad):
            # "The master stares at it, then at him" (tersanedeki çocuk, gemi ustası ve elçi, 2 Ocak): üç kişiden zanaatı olan büyük ustadır
            zanaatkar = [y for y in kisiler if re.search(r"(?:wright|smith|maker|mason|carver|weaver|potter|carpenter|tailor|baker|sculptor|painter|cobbler|builder|binder|blower|miller)$", y[2], re.I)]
            if re.fullmatch(_USTA_SOZU, ad) and len(kisiler) == 3 and len(zanaatkar) == 1 and _yasi_kac(zanaatkar[0][1]) >= 30 and any(_yasi_kac(y[1]) <= 19 for y in kisiler) and not re.search(
                    rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(zanaatkar[0][2])}\b", x, re.I):
                return zanaatkar[0]
            # "The sultan straightens the apprentice's turban" (hattatın yanındaki çocuk, usta ve padişah, 2 Ocak): iki büyüğün yanındaki tek genç çıraktır
            gencler = [y for y in kisiler if _yasi_kac(y[1]) <= 24]
            if re.fullmatch(_CIRAK_SOZU, ad) and len(kisiler) == 3 and len(gencler) == 1 and all(_yasi_kac(y[1]) >= 30 for y in kisiler if y is not gencler[0]) and not re.search(
                    rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(gencler[0][2])}\b", x, re.I):
                return gencler[0]
            sirali = sorted(kisiler, key=lambda y: _yasi_kac(y[1]))
            if len(kisiler) != 2 or _yasi_kac(sirali[1][1]) - _yasi_kac(sirali[0][1]) < 12:
                return None
            y, genc = (sirali[0], True) if re.fullmatch(_CIRAK_SOZU, ad) else (sirali[1], False)
            uygun = _yasi_kac(y[1]) <= 35 if genc else _yasi_kac(y[1]) >= 30 and not re.fullmatch(_MESLEKSIZ, y[2].split()[-1], re.I)
            return y if uygun and not (ad == "mistress" and cinsi(y[1]) == "E") and not re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(y[2])}\b", x, re.I) else None
        # "The boy opens his eyes" (kardan çıkarılan yirmi yaşındaki kayakçı, 2 Ocak): o cinsten tek kişi yirmili yaşlardaysa odur
        # "The girl in the boy's cap" (yankesici kız, 1 Ocak): "a boy's cap" kızın kendi tarifindedir, askerin şapkası değil
        if ad in ("boy", "girl") and not sifat and not re.search(rf"\b{ad}s?\b", tarifler, re.I):
            uyan = [y for y in kisiler if cinsi(y[1]) in ("", "E" if ad == "boy" else "D")]
            # "He plays cards with the boy": kahraman kendisiyle oynamaz
            if len(uyan) != 1 or not uyan[0][0] and re.search(r"\b(?:he|him|his)\b" if ad == "boy" else r"\b(?:she|her)\b", x[:m.start()], re.I):
                return None
            return uyan[0] if cinsi(uyan[0][1]) and 19 <= _yasi_kac(uyan[0][1]) <= 27 and not re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(uyan[0][2])}\b", x, re.I) else None
        # "The rider slides off slowly" (eşeğine ters binen Hoca ve berber, 2 Ocak): bineğe binen kimse odur
        if ad == "rider" and hayvanli and (binen := [y for y in kisiler if re.search(rf"\bthe\s+{re.escape(y[2])}\s+(?:\w+ly\s+)?{_BINENIN_ISI}", olayi, re.I) or not y[0] and any(
                re.match(rf"(?:{'He' if cinsi(y[1]) == 'E' else 'She'})\s+(?:\w+ly\s+)?{_BINENIN_ISI}", z) for c in sahneler for z in c)]) and len(binen) == 1:
            return binen[0]
        if kisi and not {*sifat} - {"old", "young", "older", "younger", "elder", "elderly", "aged", "little", "small", "tiny", "big", "tall", "short", "thin", "sick", "sleeping", "poor", "other"}:
            return None          # "the old man", "the woman": denetçi bunları zaten tanır
        g = "E" if re.fullmatch(r"man|boy|newsboy|schoolboy|mailman|lad|fellow|\w+sman|workman|repairman|handyman", ad) else "D" if re.fullmatch(r"woman|girl|schoolgirl|craftswoman", ad) else ""
        # "The islander slaps her knee", "The muddy scientist slides down the slope on her back"
        if not g and (o := re.match(r"\s+(?:\w+ly\s+)?[a-z]+s\b(?:\s+(?:[a-z]+\s+){0,5}?)(his|her)\s+(?:own\s+)?(?:\w+\s+)?(?:knees?|back|head|hands?|eyes|chin|brow|forehead|arms?|shoulders?|lips|chest|stomach|cheeks?|fists?|feet|hat|cap|shoes?|boots?|socks?|gloves?|coat|jacket|shirt|sleeves?|belt|helmet|glasses|visor|legs?|nose|ears?|teeth|mouth)\b", x[m.end():], re.I)):
            g = "E" if o[1].lower() == "his" else "D"
            zamirli = [y for y in kisiler if cinsi(y[1]) == g]
            # "The rider throws her glove after it" (motosikletçi ve tamirci, 1 Ocak): o cinsten tek kişi
            if re.fullmatch(_GENEL_IS, ad) and len(zamirli) == 1 and all(cinsi(y[1]) for y in kisiler) and _yasi_kac(zamirli[0][1]) >= 16 and not re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(zamirli[0][2])}\b", x, re.I):
                return zamirli[0]
        uyan = [y for y in kisiler if not g or cinsi(y[1]) in ("", g)]
        uyan = [y for y in uyan if cinsi(y[1]) == g] or uyan if g else uyan
        # "The swamp woman raises the pole" (bataklık rehberi), "The ginger man reaches after it" (fener boyacısı, 1 Ocak): sıfatı yalnız birinin tarifinde yazan
        izli = [z for z in sifat if re.search(rf"\b{re.escape(z)}\b", tarifler, re.I)]
        uyan = [y for y in uyan if all(re.search(rf"\b{re.escape(z)}", y[1], re.I) for z in izli)] if kisi and izli else uyan
        yas = {y[0]: _yasi_kac(y[1]) for y in uyan}
        if ad in ("boy", "girl", "newsboy", "lad", "schoolgirl", "schoolboy", "teenager") or "young" in sifat:
            uyan = [y for y in uyan if yas[y[0]] <= (24 if ad == "lad" else 19 if ad in ("boy", "girl", "newsboy", "schoolgirl", "schoolboy", "teenager") else 35)]
        elif {"old", "elderly", "aged"} & {*sifat}:
            # "The old papermaker takes off his cap" (kâğıt değirmeninde usta: "a stout man with flour-white eyebrows", yanında genç keşiş, 220. tur)
            aksacli = [y for y in uyan if re.fullmatch(_GENEL_IS, ad) and cinsi(y[1]) == g and re.search(r"\b(?:white|gr[ae]y|silver)\b[^,]*\b(?:hair|beard|brows?|eyebrows|mustache|moustache|curls|braids?|bun)\b", y[1], re.I)]
            uyan = [y for y in uyan if yas[y[0]] >= 55] or aksacli
        elif kisi:
            uyan = [y for y in uyan if yas[y[0]] >= 17]
        if re.fullmatch(_GENEL_IS, ad) and "young" in sifat and len(genci := [y for y in kisiler if yas.get(y[0], _yasi_kac(y[1])) <= 35]) == 1 and all(_yasi_kac(y[1]) >= 45 for y in kisiler if y is not genci[0]):
            uyan = genci          # "The young hunter pulls off the red hood" (kartalcının dulu ve yeğeni, 1 Ocak)
        elif re.fullmatch(_GENEL_IS, ad) and "young" in sifat and len(cocuk := [y for y in uyan if yas[y[0]] <= 19]) == 1:          # "The young carver's eyes grow wide" (gemi ustasının kızı, 1 Ocak)
            uyan = cocuk
        elif re.fullmatch(_GENEL_IS, ad) and ad != "newsboy":
            uyan = [y for y in uyan if not re.fullmatch(_MESLEKSIZ, y[2].split()[-1], re.I) and yas[y[0]] >= 12] or ([y for y in uyan if yas[y[0]] >= 17] if ad == "veteran" else [])
        uyan = [y for y in uyan if yas[y[0]] <= 40] if ad in ("novice", "initiate", "beginner", "rookie") else uyan
        # "The winner puts his flat cap on the boxer's chest": o cümlede adı geçen değildir
        uyan = [y for y in uyan if not re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(y[2])}\b", x, re.I)]
        # "The champion walks through the arch. The coach laughs" (maratoncu, 1 Ocak): o sahnede adıyla anılan da değildir
        if len(uyan) > 1 and (ad in ("winner", "loser", "champion", "victor") or ad in ("man", "woman") and sifat and not izli and any("-" in z for z in sifat)):
            uyan = [y for y in uyan if not re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(y[2])}\b", sahnesi, re.I)]
        return uyan[0] if len(uyan) == 1 else None

    # "The grandfather dozes ... The sleeper opens one eye" (domuz ve çoban çocuk, 1 Ocak): bir önceki sahnede uyuyandır
    if not re.search(r"\bsleepers?\b", tarifler, re.I):
        for onceki, c in zip(sahneler, sahneler[1:]):
            m = re.search(r"\bthe\s+([\w-]+(?:\s+[\w-]+)??)\s+(?:sleeps|dozes|snores|naps|(?:lies|is|falls)\s+(?:fast\s+|sound\s+)?asleep|nods\s+off)\b", " ".join(x for x in onceki if _olay_mi(x, ortak)), re.I)
            uyuyan = [y for y in herkes if m and y[2].lower() == m[1].lower()]
            for n, x in enumerate(c) if uyuyan else ():
                if _olay_mi(x, ortak) and (yeni := re.sub(r"\b(the)\s+(?:old\s+)?sleeper\b(?!['’])", rf"\1 {uyuyan[0][2]}", x, flags=re.I)) != x:
                    c[n] = yeni
                    var = [z for z in c if re.match(r"(?:Second|Third)\s+character:", z)]
                    if uyuyan[0][0] and len(var) < 2 and not any(f" character: {uyuyan[0][0]}," in z.lower() for z in var):
                        c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{'Third' if var else 'Second'} character: {uyuyan[0][1]}")
                    break
    # "The elderly lantern maker laughs until she must sit down" (fenercinin dulu, 1 Ocak)
    dul = re.match(r"An?\s+(?:[\w-]+\s+){0,3}?((?:[a-z]+\s+)?[a-z]+)['’]s\s+(widow|wife|widower|daughter|son)\b", bas)
    cozulen: dict[str, set[str]] = {}
    for c in sahneler:
        gelen, sahnesi = [], " ".join(x for x in c if _olay_mi(x, ortak))
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            if dul and (m := re.search(rf"\b(the)\s+(?:(?:old|elderly|young|tired|little)\s+)?{re.escape(dul[1])}\b(?!['’-])(?=[^.]*\b(?:{'he|his' if dul[2] in ('widower', 'son') else 'she|her'})\b)", x, re.I)) and not any(
                    re.search(rf"\b{re.escape(dul[1])}\b", y[2], re.I) for y in herkes[1:]):
                x = c[n] = f"{x[:m.start()]}{m[1]} {herkes[0][2]}{x[m.end():]}"
            # "The buyer hides her hand under the cloak", "The noblewoman puts all the coins on the slab" (camcı ve tüccar kadın, 1 Ocak): iki kişilik filmin o cinsten tek kişisidir
            if len(kisiler) == 2 and cinsi(kisiler[0][1]) != cinsi(kisiler[1][1]) and (m := re.search(
                    r"\b(the)\s+(?:(?:rich|old|proud|elegant|young)\s+)?(?:(noblewoman|gentlewoman|aristocrat|lady)|(nobleman|gentleman)|(buyer|customer|client|seller|shopper|patron))\b(?!['’-]|\s+(?:who|with|in)\b)", x, re.I)):
                soz, iye = (m[2] or m[3] or m[4]).lower(), re.match(r"\s+(?:\w+ly\s+)?[a-z]+s\s+(?:[a-z]+\s+){0,2}?(his|her)\b", x[m.end():], re.I)
                g = "D" if m[2] and soz != "aristocrat" else "E" if m[3] else {"his": "E", "her": "D"}.get(iye[1].lower() if iye else "", "")
                uyan = [y for y in kisiler if g and cinsi(y[1]) == g and not re.search(rf"\bthe\s+{re.escape(y[2])}\b", x, re.I)]
                if len(uyan) == 1 and not re.search(rf"\b{soz}s?\b", tarifler, re.I) and not re.search(rf"\b(?:an?|another|two|three|other)\s+(?:[\w-]+\s+)?{soz}s?\b|\b{soz}s\b(?!['’])", olayi, re.I):
                    x = c[n] = f"{x[:m.start()]}{m[1]} {uyan[0][2]}{x[m.end():]}"
                    gelen += [uyan[0][0]] * bool(uyan[0][0])
            # "The old hand raises his fist" (madenci, 1 Ocak): el değil, işin eskisi
            x = c[n] = re.sub(r"\bthe\s+old\s+hand(?=\s+(?:\w+ly\s+)?[a-z]+s\b(?:\s+[a-z]+){0,2}?\s+(?:his|her)\b)", lambda m: f"{m[0][:3]} veteran", x, flags=re.I)
            # "Both athletes run after it" (top oyuncuları, 1 Ocak)
            if len(kisiler) == 2 and not re.search(r"\bfour\b", olayi, re.I):
                x = c[n] = re.sub(r"^Both\s+(?:athletes|players|fighters|competitors|opponents|rivals|friends|musicians|workers|climbers|divers|sailors|runners|artists|craftsmen|scientists)\s+(?=[a-z]+\b(?<!s)\s)", "They ", x)
                # "hands the ball to his opponent"
                karsi = [y for y in kisiler if re.search(r"(?:rival|opponent|competitor|challenger|adversary)$", y[2], re.I)]
                if len(karsi) == 1:
                    x = c[n] = re.sub(r"\b(?:his|her|the)\s+(?:opponent|rival|competitor|challenger|adversary)\b", lambda m: f"{'The' if not m.start() else 'the'} {karsi[0][2]}", x, flags=re.I)
                    gelen += [karsi[0][0]] * bool(karsi[0][0] and re.search(rf"\bthe\s+{re.escape(karsi[0][2])}\b", x, re.I))
            # "The master ties his own towel around the round head. The little helper's screen turns pink" (suşi robotu ve aşçı, 1 Ocak)
            if robot and len(kisiler) == 1:
                x = c[n] = re.sub(r"\b(the)\s+(?:(?:little|small|metal|helpful|tireless|white)\s+)*(?:helper|assistant|machine|cook|waiter|worker)(['’]s\s+(?:[\w-]+\s+)?(?:screen|lens|lenses|antenna|sensors?|wheels?|circuits|display|speaker|face|lights?))\b",
                                  lambda m: f"{m[1]} {robot[2]}{m[2]}", x, flags=re.I)
                if kisiler[0][0] and not re.search(r"\b(?:masters?|owners?|boss|bosses)\b", tarifler, re.I) and re.search(r"\bthe\s+(?:(?:old|tired|proud)\s+)?(?:master|owner|boss)\b", x, re.I):
                    x = c[n] = re.sub(r"\b(the)\s+(?:(?:old|tired|proud)\s+)?(?:master|owner|boss)\b", rf"\1 {kisiler[0][2]}", x, flags=re.I)
                    gelen.append(kisiler[0][0])
            for m in reversed([*_ADSIZ_KISI.finditer(x)]):
                if y := kimi(m, x):
                    if not m["izi"] and not re.fullmatch(_GENEL_SONUC, m["ad"], re.I):
                        cozulen.setdefault(m["ad"].lower(), set()).add(y[2])
                    adi = f"{m['the']} {y[2]}{m['izi'] or ''}"
                    if m["ad"].lower() == "rider" and not y[0] and not m["izi"] and not m.start() and y[2] in ("man", "woman", "boy", "girl"):
                        adi = "He" if y[2] in ("man", "boy") else "She"          # "The man" berber de olabilir
                    x = c[n] = f"{x[:m.start()]}{adi}{x[m.end():]}"
                    gelen += [y[0]] * bool(y[0])
        for a in gelen:
            var = [z for z in c if re.match(r"(?:Second|Third)\s+character:", z)]
            if len(var) < 2 and not any(f" character: {a}," in z.lower() for z in var):
                c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{'Third' if var else 'Second'} character: {yanlar[a]}")
    # "the merchant catches his wrist without looking away from the sailor. ||| The merchant takes the boy's hand" (Kilve'de baharat tartan adam, 2 Ocak): bir cümlede çözülen ad öbürlerinde de aynı kişidir,
    # ikincisinde yabancı bir tüccar sanılıyor, kişi ve el soruları düşüyordu
    for soz, adlar in cozulen.items():
        kisi = next(iter(adlar))
        for c in sahneler if len(adlar) == 1 else ():
            for n, x in enumerate(c):
                if _olay_mi(x, ortak) and not re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(kisi)}\b", x, re.I):
                    c[n] = re.sub(rf"\b(the)\s+(?:(?:old|young|tired|proud)\s+)?{soz}\b(?!-|\s+(?:who|whose|that|in|with|from|at|of|on)\b)", rf"\1 {kisi}", x, flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


def cogulun_esi(metin: str) -> str:
    """"The sisters hop around him", "The girls float the duck on a bowl of water" (postacı ve ikizler, 1 Ocak): filmin tek çifti başka sözle anılınca karede yoktu."""
    from otonom_kareler import _ad, canli_hayvan, cogul

    sahneler, yanlar, ortak = _filmi(metin)
    kardes = [a for a in yanlar if re.search(r"\b(?:brother|sister|twin)$", a)]
    if len(sahneler) > 1 and len(kardes) == 1 and len([t for t in yanlar.values() if not canli_hayvan(t)]) == 1 and (kim := _ad(sahneler[0][0])) and not cogul(sahneler[0][0]) and not re.search(
            r"\b(?:siblings|twins)\b", " ".join([sahneler[0][0], *yanlar.values(), *ortak]), re.I):
        # "The siblings slide down the wall" (fenerdeki ikizler, 1 Ocak): kız ile erkek kardeşi
        for c in sahneler:
            for n, x in enumerate(c):
                if _olay_mi(x, ortak) and (y := re.sub(r"\b(the)\s+(?:two\s+|little\s+|young\s+)?(?:siblings|twins)\b(?!['’])", rf"\1 {kim} and {kardes[0]}", x, flags=re.I)) != x:
                    c[n], var = y, [z for z in c if re.match(r"(?:Second|Third)\s+character:", z)]
                    if len(var) < 2 and not any(f" character: {kardes[0]}," in z.lower() for z in var):
                        c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{'Third' if var else 'Second'} character: {yanlar[kardes[0]]}")
                    break
        metin = " ||| ".join(" ".join(c) for c in sahneler)
    ciftler = [a for a, t in yanlar.items() if cogul(t) and not canli_hayvan(t) and a.startswith("the ")]
    if len(sahneler) < 2 or len(ciftler) != 1 or cogul(sahneler[0][0]):
        return metin
    a, t = ciftler[0], yanlar[ciftler[0]]
    oteki = " ".join([sahneler[0][0], *(y for z, y in yanlar.items() if z != a)])
    kiz, oglan = bool(re.search(r"\b(?:girls|sisters|daughters|granddaughters)\b", t, re.I)), bool(re.search(r"\b(?:boys|brothers|sons|grandsons)\b", t, re.I))
    sozler = ["children", "kids", "siblings", "little ones", "youngsters"] * (kiz or oglan or bool(re.search(r"\b(?:children|kids|twins)\b", t, re.I))) + ["girls", "sisters"] * (kiz and not oglan) + ["boys", "brothers", "lads"] * (
        oglan and not kiz) + ["twins"] * bool(re.search(r"\b(?:twins?|identical)\b", t, re.I)) + ["pair", "duo"]
    sozler = [y for y in sozler if y != a.split()[-1] and not re.search(rf"\b{y}\b|\b{re.sub('(?:ren|s)$', '', y)}\b", oteki, re.I)]
    olayi = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
    dunya = " ".join(x for x in sahneler[0][1:] if x in ortak and not re.match(r"(?:Second|Third)\s+character:", x))
    sozler = [y for y in sozler if not re.search(rf"\b{y}\b", dunya, re.I) and not re.search(rf"(?<!\bthe )\b(?:some|other|three|four|many|two|his|her|their)\s+(?:[\w-]+\s+)?{y}\b", olayi, re.I)]
    if not sozler:
        return metin
    kalip = re.compile(rf"\b(the)\s+(?:(?:two|little|small|young|laughing|identical|curious)\s+){{0,2}}(?:{'|'.join(sozler)})\b(?!\s+of\b)(?=['’]|\W|$)", re.I)
    for c in sahneler:
        once = [*c]
        c[:] = [kalip.sub(rf"\1 {a[4:]}", x) if _olay_mi(x, ortak) else x for x in c]
        var = [z for z in c if re.match(r"(?:Second|Third)\s+character:", z)]
        if c != once and len(var) < 2 and not any(f" character: {a}," in z.lower() for z in var):
            c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{'Third' if var else 'Second'} character: {t}")
    return " ||| ".join(" ".join(c) for c in sahneler)


def kafesteki(metin: str) -> str:
    """"The miner pushes the trainee into the cart and grabs the cage" (madenci ve kanarya, 1 Ocak): kafes boş çiziliyordu, kuş içindedir."""
    from otonom_kareler import _ad, canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    hayvanlar = [(a, t) for a, t in yanlar.items() if canli_hayvan(t) and a.startswith("the ")]
    if len(sahneler) < 2 or len(hayvanlar) != 1:
        return metin
    a, t = hayvanlar[0]
    ad, icinde = _ad(t), False
    for c in sahneler:
        olay = " ".join(x for x in c if _olay_mi(x, ortak))
        adli = re.search(rf"\b{re.escape(ad)}\b", olay, re.I)
        if icinde and not adli and not re.search(r"\b(?:empty|open)\s+(?:bird)?cage\b|\bcage\s+(?:is|stands|hangs)\s+(?:empty|open)\b|\bfl(?:y|ies|ew)\b|\bescapes?\b", olay, re.I):
            for n, x in enumerate(c):
                if _olay_mi(x, ortak) and (m := re.search(r"\bthe\s+((?:little\s+|wooden\s+|wire\s+)?(?:bird)?cage)\b(?!['’-]|\s+(?:door|bars|with|of)\b)", x, re.I)):
                    c[n] = f"{x[:m.end()]} with the {ad} inside{x[m.end():]}"
                    var = [z for z in c if re.match(r"(?:Second|Third)\s+character:", z)]
                    if len(var) < 2 and not any(f" character: {a}," in z.lower() for z in var):
                        c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{'Third' if var else 'Second'} character: {t}")
                    break
        if adli:
            disarida = re.search(rf"\b{re.escape(ad)}\s+(?:\w+ly\s+)?(?:flies|flutters|hops|jumps|escapes|slips|climbs|leaps|runs|lands|bursts|flaps|circles|soars|swoops|perches|glides|darts|shoots)\b|\b(?:opens|unlatches)\s+(?:the|its|his|her)\s+(?:[a-z]+\s+)?(?:cage|door)\b", olay, re.I)
            icinde = not disarida and (icinde or bool(re.search(r"\b(?:bird)?cage\b", olay, re.I)))
    return " ||| ".join(" ".join(c) for c in sahneler)


_GORUNEN_KULAK = re.compile(r"\b(?P<kac>two|a\s+pair\s+of)\s+(?P<ne>(?:(?:long|big|small|little|tiny|pink|grey|gray|white|black|brown|pointed|pointy|furry|floppy|huge|wet|striped|curved)\s+)+(?:ears|horns|paws|antlers|tusks|wings))\b"
                            r"(?!\s+(?:of|on)\b)", re.I)


def kulagi_gorunen(metin: str) -> str:
    """"Around the corner, two long ears" (Fes sokaklarında katır, 2 Ocak): kulak katırındır, sahnede adı geçmeyince köşeden bir insan kulağı çıkıyordu. Filmin tek hayvanının adı yazılır."""
    from otonom_kareler import canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    hayvanlar = [(a, t) for a, t in yanlar.items() if canli_hayvan(t)]
    if len(hayvanlar) != 1 or canli_hayvan(sahneler[0][0]) or not hayvanlar[0][0].startswith("the "):
        return metin
    a, tarif = hayvanlar[0]
    for c in sahneler:
        var = [x for x in c if re.match(r"(?:Second|Third)\s+character:", x)]
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak) or not (m := _GORUNEN_KULAK.search(x)) or not re.search(r"^$|[,:;]\s+$|\b(?:sees|spots|notices|only|just|then|there\s+are)\s+$", x[:m.start()], re.I) or re.search(rf"\b{re.escape(a[4:])}\b", x, re.I):
                continue
            burada = any(f" character: {a}," in z.lower() for z in var)
            if not burada and len(var) > 1:
                break
            c[n] = f"{x[:m.start()]}{'The' if not m.start() else 'the'} {a[4:]}'s {m['kac'].lower() if m['kac'].lower() == 'two' else 'pair of'} {m['ne']}{x[m.end():]}"
            if not burada:
                c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{'Third' if var else 'Second'} character: {tarif}")
            break
    return " ||| ".join(" ".join(c) for c in sahneler)


_CALGICI = {"violinist": "violin", "fiddler": "fiddle", "cellist": "cello", "guitarist": "guitar", "pianist": "piano", "trumpeter": "trumpet", "flutist": "flute", "flautist": "flute", "harpist": "harp", "accordionist": "accordion",
            "saxophonist": "saxophone", "clarinetist": "clarinet", "piper": "bagpipes", "bagpiper": "bagpipes", "drummer": "drum", "bugler": "bugle", "organist": "organ", "lutenist": "lute"}


def parcanin_sahibi(metin: str) -> str:
    """"touches the angel's eye with the tip of the brush ... ||| The eye looks back at her, wet and alive" (kubbedeki fresk, 2 Ocak): sahibi önceki sahnede yazan göz, adı geçmeyince boşlukta duran bir göz çizdirir."""
    sahneler, yanlar, ortak = _filmi(metin)
    bas = sahneler[0][0].split(",")[0].lower()
    once: dict[str, set[str]] = {}
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        for n in olay:
            m = re.match(r"The\s+(?P<sifat>(?:left|right|painted|stone|carved)\s+)?(?P<p>eyes?|face|hand|wing|head|mouth|smile|lips|arm|claw|tail)\s+(?=(?:\w+ly\s+)?(?!of\b|on\b|in\b|with\b)[a-z]+s?\b)", c[n])
            sahip = once.get(m["p"], set()) if m else set()
            if len(sahip) == 1 and not re.search(rf"\b{next(iter(sahip))}\b", " ".join(c[k] for k in olay), re.I):
                c[n] = f"The {next(iter(sahip))}'s {m['sifat'] or ''}{m['p']} {c[n][m.end():]}"
        for n in olay:
            for ad, parca in re.findall(r"\bthe\s+(?:[a-z]+\s+)?([a-z]+)['’]s\s+(?:[a-z]+\s+)?(eyes?|face|hand|wing|head|mouth|smile|lips|arm|claw|tail)\b", c[n], re.I):
                once.setdefault(parca.lower(), set()).add(ad.lower())
        # kişinin gözünü başka kurallar bilir; burada yalnız resim, heykel gibi filmin kişisi olmayan sahipler
        once = {p: {a for a in s if a not in bas and not any(a in y for y in yanlar) and not re.fullmatch(r"man|woman|boy|girl|child|baby|other|others", a)} for p, s in once.items()}
    return " ||| ".join(" ".join(c) for c in sahneler)


_TAM_ADLI = r"toy|model|paper|tin|lead|rocking|rubber|glass|clay|chess|tuning|teddy|wooden|stuffed|wax|sugar|spun-sugar|chocolate|marzipan|origami|plush|miniature|wind-up|clockwork|mechanical|carousel|porcelain|bronze|marble|straw|shadow"

_MADDE_ADLARI = r"crystal|ceramic|stone|iron|ice|felt|knitted|carved|cloth|rag|alabaster|jade|ivory|bone|amber|plaster|terracotta|soapstone|obsidian|snow|sand|cardboard|metal|brass"
_HEYKELI = r"statue|statuette|figurine|figure|sculpture|carving|idol|toy|doll|puppet|amulet|ornament"


# Kısa adı başka bir şeyi çizdiren birleşik adlar: "the worn pin" (merdane, 211. tur) iğne, "the bat" yarasa, "the mouse" fare, "the ring" yüzük, "the bank" banka, "the house" ev olur
_BIRLESIK_AD = (r"rolling\s+pin|key\s+ring|piggy\s+bank|(?:baseball|cricket|softball)\s+bat|computer\s+mouse|(?:lucky|waving)\s+cat|(?:bird|doll|dolls|gingerbread|tree)\s+house|sand\s+castle|snow\s+globe|music\s+box|pizza\s+peel|"
                r"(?:steering|spinning|water|potter['’]s|pottery|ship(?:['’]s)?|prayer)\s+wheel|fishing\s+rod|bear\s+trap|(?:pepper|coffee|spice|salt)\s+(?:mill|grinder)|hot\s+air\s+balloon|bow\s+tie|(?:hockey|drum)\s+stick|sewing\s+machine|"
                r"(?:hand|block|wood|jack)\s+plane|chess\s+(?:clock|board)|weather\s+vane|wind\s+chimes?|dream\s+catcher|lava\s+lamp|hair\s+dryer|(?:tape|cassette)\s+(?:recorder|player)|record\s+player|flying\s+carpet|magic\s+wand")


def tam_adiyla(metin: str) -> str:
    """"Key object: the rocking horse ... He sands the horse", "He sets the soldier on the shelf", "He strikes the fork on his knee" (2 Ocak): kısa adı gerçek at, asker, çatal çizdiriyor;
    "the soldier" başka bir insan sanılıp kişi soruları da düşüyordu. Oyuncağın adı olayda da tam yazılır."""
    from otonom_denetci import _insan
    from otonom_kareler import canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    tarif = next((x for c in sahneler for x in c if x.startswith("Key object:")), "")
    # "the letter, a small lead letter block ... She crawls out with the letter between her teeth" (1555'te matbaa, 2 Ocak): ağzında mektup değil kurşun harf vardır
    harf = re.match(r"Key object:\s+the\s+letter,\s+an?\s+(?:(?:small|tiny|single|old|little|heavy)\s+)*((?:lead|metal|wooden|brass|iron)\s+(?:letter|type)(?:\s+(?:block|stamp|tile))?)\b", tarif, re.I)
    # "the bow, a dark wooden violin bow ... He draws the bow across his own forearm" (yay ustası, 2 Ocak): okçunun yayı değildir
    yay = re.match(r"Key object:\s+the\s+bow,\s+an?\s+(?:[\w-]+,?\s+){0,4}?((?:violin|viola|cello|fiddle)\s+bow)\b", tarif, re.I)
    birlesik = re.match(rf"Key object:\s+the\s+(?:[a-z-]+\s+){{0,2}}?({_BIRLESIK_AD}),", tarif, re.I)
    # "the bird, a small glass bird with one blue wing ... the bird stands whole on her palm" (cam ustası, 212. tur): gerçek bir kuş çiziliyordu
    yapma = re.match(rf"Key object:\s+the\s+([a-z]+),\s+an?\s+(?:[\w-]+,?\s+){{0,3}}?((?:{_TAM_ADLI}|{_MADDE_ADLARI})\s+\1)\b", tarif, re.I)
    # "the cat, a small striped cat statue, carved from alabaster ... holds the cat behind his back" (Teb'de tahıl ambarı, 246. tur), "the swan, a life-sized swan carved from clear ice": canlı hayvan çiziliyordu
    yapma = yapma or re.match(rf"Key object:\s+the\s+([a-z]+),\s+an?\s+(?:[\w-]+,?\s+){{0,3}}?(\1\s+(?:{_HEYKELI}))\b", tarif, re.I)
    if not yapma and (neden := re.match(r"Key object:\s+the\s+([a-z]+),\s+an?\s+(?:[\w-]+,?\s+){0,3}?\1,?\s+(?:carved|sculpted|cast|made|folded|sewn|woven)\s+(?:from|out\s+of|of|in)\s+(?:[a-z]+\s+){0,2}?"
                                        rf"({_TAM_ADLI}|{_MADDE_ADLARI}|wood)\b(?!\s+[a-z])", tarif, re.I)):
        yapma = (neden[0], neden[1], f"{re.sub('^wood$', 'wooden', neden[2].lower())} {neden[1]}")
    if yapma and not (canli_hayvan(f"A {yapma[1]}.") or _insan(f"A {yapma[1]}.") or re.fullmatch(r"house|castle|boat|ship|train|car|truck|bus|plane|tractor|locomotive|dragon|unicorn|rocket|robot|lighthouse", yapma[1], re.I)) or yapma and re.match(r"(?:wooden|stone|iron|glass|tin)\s+(?:house|castle|boat|ship|cart|lighthouse)", yapma[2], re.I) and not re.search(r"\b(?:tiny|palm-sized|hand-sized|toy|miniature)\b", tarif, re.I):
        yapma = None
    if not (m := re.match(rf"Key object:\s+the\s+((?:{_TAM_ADLI})\s+([a-z]+)),", tarif, re.I)) and not harf and not yay and not birlesik and not yapma:
        return metin
    ad, bas = (harf[1].lower(), "letter") if harf else (yay[1].lower(), "bow") if yay else (birlesik[1], birlesik[1].split()[-1]) if birlesik else (yapma[2], yapma[1]) if yapma else (m[1], m[2])
    onu = rf"{_TAM_ADLI}|violin|viola|cello|fiddle|{_MADDE_ADLARI}" + (rf"|{re.escape(birlesik[1].split()[-2])}|last|next|first|second|third|other|nearest|top|cardboard|moving|front|back|burning|neighbou?ring|whole" if birlesik else "")          # "He tapes the last box shut": taşınma kolisidir
    olay = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
    oteki = " ".join([*ortak, sahneler[0][0], *yanlar, *yanlar.values()]).replace(tarif, "")
    oteki = re.sub(r"\b(?:violin|viola|cello|fiddle)\s+bows?\b", "", oteki, flags=re.I) if yay else oteki          # "A narrow violin bow workshop"
    if harf:          # "racks of metal letters in the middle ... He slots the last letter into the wooden frame" (Gutenberg, 263. tur)
        olay, oteki = (re.sub(r"\b(?:metal|lead|black|iron|wooden|brass|tiny)\s+letters\b", "", y, flags=re.I) for y in (olay, oteki))
    if re.search(rf"\b{re.escape(bas)}s?\b", oteki, re.I) or re.search(rf"\b(?:an?|another|real|living|other|two|three|his|her|its|their)\s+(?:(?!(?:{onu})\b)[a-z-]+\s+)?{re.escape(bas)}s?\b|\b{re.escape(bas)}s\b", olay, re.I):
        return metin
    kuyruk = ad.split()[-1] if yapma and ad.lower().startswith(f"{bas.lower()} ") else ""          # "the cat statue" ikinci kez uzatılmaz
    onu = "the" if kuyruk else onu
    kisa = re.compile(rf"\b(the\s+(?:(?!(?:{onu})\b)[a-z]+\s+)?){re.escape(bas)}\b(?!\s+(?:{f'{kuyruk}|' if kuyruk else ''}case|shop|maker|box|stand{'|of|keeper|owner|arm|cover|top|bottom|tree' if birlesik else ''})\b|-|['’]s\s+(?:owner|maker)\b)", re.I)
    for c in sahneler:
        for n, x in enumerate(c):
            if _olay_mi(x, ortak):
                c[n] = kisa.sub(rf"\g<1>{ad}", x)
    return " ||| ".join(" ".join(c) for c in sahneler)


# Eşyanın tarifinde adından sonra gelen sözler: "a flat brass astrolabe engraved with stars"
_TARIFTE_SONRA = (r"with|of|on|in|made|painted|carved|wrapped|covered|filled|tied|folded|decorated|worn|that|and|without|engraved|etched|studded|inlaid|set|trimmed|bound|stamped|embroidered|stitched|sewn|marked|topped|attached|full|from|for|"
                  r"shaped|held|holding|packed|bent|cut|woven|cast|lined|closed|inside|under|around|showing|hanging|by|at|to|still|already|about|almost|lying|dripping|mounted|fitted|hung|strung|scored|dusted")
_GENEL_AD = r"machine|device|gadget|contraption|object|thing|item|gift|present|treasure|heirloom|keepsake|relic|artifact|find|tool|instrument|iron|craft|prize|souvenir"


def asil_adiyla(metin: str) -> str:
    """"Key object: the compass, a flat brass astrolabe ... He tilts the astrolabe toward the sun ... steady on the brass ring" (Sahra'da tuz kervanı, 246. tur): iki ayrı eşya çiziliyordu, halkası da "the compass ring" oluyordu.
    "the iron, a short iron chisel" (ütü çıkar), "the machine, a biplane of white cloth": olay asıl adını söylüyorsa ya da adı geneldir, eşya tarifindeki adıyla yazılır."""
    from otonom_denetci import _insan
    from otonom_kareler import canli_hayvan
    from otonom_netlik import _RENK_SOZU

    sahneler, yanlar, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    if not (m := re.match(r"Key object:\s+the\s+([a-z]+),\s+an?\s+([^.]+)", tarif, re.I)):
        return metin
    parcalar = re.split(rf"\s(?:{_TARIFTE_SONRA})\b", m[2])[0].split(",")
    asil = next((x for x in parcalar if len(x.split()) > 1), parcalar[0]).split()[-1:] or [""]
    bas, asil = m[1].lower(), asil[0].lower()
    genel = bool(re.fullmatch(_GENEL_AD, bas))
    if bas != "iron" and re.search(rf"\b{bas}s?\b", m[2], re.I) or not re.fullmatch(r"[a-z]{3,}", asil) or asil.endswith("ed") or re.fullmatch(rf"{_RENK_SOZU}|pair|set|bundle|ball|roll|piece|sheet|strip|round|small|large|old|little|long|short|iron|steel|wooden|leather|glass|paper|brass|silver|golden", asil) \
            or canli_hayvan(f"A {asil}.") or _insan(f"A {asil}.") or re.search(rf"\b{asil}\s+of\b", m[2], re.I) and not genel:
        return metin
    olay = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak) and x != tarif)
    oteki = " ".join([*(y for y in ortak if y != tarif), sahneler[0][0], *map(str, yanlar.values())])
    # Adı olayda geçiyorsa o ad kalır ("the train, a tin locomotive ... The train runs under the cupboard")
    if re.search(rf"\b{asil}s?\b", oteki, re.I) or not genel and (re.search(rf"\b{bas}s?\b", olay, re.I) or not re.search(rf"\b(?:the|his|her|its)\s+(?:[a-z-]+\s+)?{asil}\b", olay, re.I)):
        return metin
    asil = birlesik[0].lower() if (birlesik := re.search(rf"\b(?:{_BIRLESIK_AD})\b", m[2], re.I)) and birlesik[0].lower().endswith(f" {asil}") else asil          # "the gift, a small silver music box"
    for c in sahneler:
        for n, x in enumerate(c):
            if x == tarif:
                c[n] = f"{x[:m.start(1)]}{asil}{x[m.end(1):]}"
            elif genel and _olay_mi(x, ortak):
                c[n] = re.sub(rf"\b(the\s+(?:(?:old|strange|little|broken|precious|heavy)\s+)?){bas}\b(?!['’-]|\s+(?:[a-z]+ed|shop|gun|room|bars?|gate|ring|door|box|hook|rod|pole|fence|part|oil)\b)", rf"\1{asil}", x, flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


_KABINDA = r"pot|flowerpot|planter|vase|jar|bowl|tank|aquarium|cage|frame"


def kabi_degisen(metin: str) -> str:
    """"the bonsai, a small old pine bonsai in a cracked blue pot ... then lowers the tree into a new gray pot. ||| He winds copper wire around a low branch" (bonsai ustası, 247. tur): yeni saksıya geçen ağaç sonraki
    sahnelerde yine çatlak mavi saksıda yazılıyordu. Tarifteki kap, değiştiği sahneden sonra yenisidir."""
    sahneler, yanlar, ortak = _filmi(metin)
    kap = ""
    for c in sahneler:
        n = next((n for n, x in enumerate(c) if x.startswith("Key object:")), -1)
        if n < 0 or not (m := re.search(rf"\b(?:in|inside)\s+(an?\s+(?:(?!(?:in|on|with|and|of)\b)[a-z-]+\s+){{0,3}}?({_KABINDA}))\b", c[n], re.I)):
            continue
        yeni = next((y[1] for x in c if _olay_mi(x, ortak) and x != c[n] and (y := re.search(
            rf"\b(?:lowers?|sets?|places?|presses|eases?|puts?|plants?|moves?|transfers?|slips?|slides?|settles?|lifts?|repots?)\b[^.;]*?\b(?:into|in)\s+(an?\s+(?:(?:new|fresh|bigger|larger|clean|wider|deeper|whole|unbroken)\s+)(?:[a-z-]+\s+){{0,2}}?{m[2]})\b", x, re.I))), "")
        kap = yeni or kap
        if kap and kap.lower() != m[1].lower():
            c[n] = f"{c[n][:m.start(1)]}{kap}{c[n][m.end(1):]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def kucagindaki(metin: str) -> str:
    """"The scout slides off his horse. She sets the drum in the grandson's lap and folds his fingers around the beater. He swallows" (bozkır kampı, 248. tur): kadın kahramanın yanında iki erkek varken "he" izci de
    olabilirdi, davulu o çalıyordu. Zamir, bir önceki cümlede tek başına anılan yan kişinindir ve adıyla yazılır."""
    from otonom_edilgen import _yan_cinsi, kahramanin_cinsi

    sahneler, yanlar, ortak = _filmi(metin)
    cinsler = {a: _yan_cinsi(str(t)) for a, t in yanlar.items() if a.startswith("the ")}
    bas = _yan_cinsi(sahneler[0][0]) or kahramanin_cinsi(sahneler, yanlar, ortak) if sahneler and sahneler[0] else ""
    zamir, adlar = ("He", [a for a, c in cinsler.items() if c == "E"]) if bas == "D" else ("She", [a for a, c in cinsler.items() if c == "D"]) if bas == "E" else ("", [])
    if len(adlar) < 2:
        return metin
    for c in sahneler:
        onceki = ""
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            anilan = [a for a in adlar if re.search(rf"\b{re.escape(a)}\b", onceki, re.I)]
            if len(anilan) == 1 and re.match(rf"{zamir}\s+[a-z]+\b", x) and not re.search(r"\b(?:an?|another|old|young)\s+(?:man|boy|woman|girl)\b", onceki, re.I):
                x = c[n] = f"{anilan[0][0].upper()}{anilan[0][1:]}{x[len(zamir):]}"
            onceki = x
    return " ||| ".join(" ".join(c) for c in sahneler)


_EKRANLI = r"phone|smartphone|cellphone|tablet|laptop|computer|television|monitor"


def ekranin_sahibi(metin: str) -> str:
    """"A phone buzzes on the counter. ||| She stops and stares at the glowing screen, her floured fingers hovering above it" (hamur yoğuran kadın, 246. tur): telefon cümlenin sonunda anılıyor, kadın televizyona bakıyordu."""
    sahneler, yanlar, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    baslar = " ".join([*(y for y in ortak if y != tarif), *map(str, yanlar.values())])
    olay = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
    neler = {re.sub("^(?:smart|cell)", "", x.lower()) for x in re.findall(rf"\b({_EKRANLI})s?\b", f"{olay} {baslar} {ad}", re.I)}
    if len(neler) != 1 or re.search(r"\b(?:screens?|projector|cinema|radar|scanner)\b", baslar, re.I) or re.search(r"\b(?:an?|another|paper|cloth|folding|silk|bamboo|movie|big|wind|sun)\s+screen\b", olay, re.I):
        return metin
    ne = neler.pop()
    for c in sahneler:
        for n, x in enumerate(c):
            if _olay_mi(x, ortak) and not re.search(rf"{ne}\b", x[:m.start()] if (m := re.search(r"\bscreen\b", x, re.I)) else ne, re.I):
                c[n] = re.sub(r"\b(the)\s+((?:(?:glowing|lit|bright|dark|cracked|blank|tiny|small)\s+)?screen)\b(?!\s+of\b)", lambda m: f"{m[1]} {ne}'s {m[2]}", x, count=1, flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


_RESMEDILEN = re.compile(r"\b(portrait|painting|picture|sketch|drawing|mural|fresco|bust|statue|sculpture)\s+(?:of|showing|depicting)\s+(?:an?|the|his|her)\s+(?:[\w-]+\s+){0,3}?([a-z]+)(?=\s+(?:in|with|wearing|on|at|holding)\b|\s*[.,])", re.I)
_RESMIN_YERI = (r"(?:left\s+|right\s+|unfinished\s+|other\s+|half-finished\s+)?(?:eyes?|lips|cheeks?|nose|chin|face|jaw|brow|forehead|hair|collar|cap)")
_FIRCA = r"(?:brush|pencil|charcoal|chisel|crayon|fingertip|finger|thumb|cloth|sponge|palette\s+knife)"


def tablodaki_kisi(metin: str) -> str:
    """"the painting, a half-finished portrait of a young sailor ... She touches the brush to the left eye, and a single drop runs down his cheek ... she gives him a smile" (212. tur): gözü, yanağı olan tuvaldeki denizcidir;
    odaya gerçek bir denizci giriyor, fırça kadının kendi gözüne değiyordu."""
    from otonom_denetci import _cinsi, _insan

    sahneler, yanlar, ortak = _filmi(metin)
    tarif, _ = _tek_ana_esya(sahneler)
    if not (m := _RESMEDILEN.search(tarif)) or _insan(f"A {m[2]}.") != 1:
        return metin
    kim, nasil = m[2].lower(), "carved" if re.match(r"bust|statue|sculpture", m[1], re.I) else "painted"
    baslar = " ".join([*(y for y in ortak if y != tarif), *map(str, yanlar.values() if isinstance(yanlar, dict) else yanlar)])
    if re.search(rf"\b{kim}\b", baslar, re.I) or re.search(rf"\b(?:an?|real|living|another)\s+(?:[\w-]+\s+)?{kim}\b(?!\s+in\b)", " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak) and x != tarif), re.I):
        return metin
    kahraman = _cinsi(sahneler[0][0])
    yanda = any(_insan(str(y)) for y in (yanlar.values() if isinstance(yanlar, dict) else yanlar))
    zamir = None if yanda or not kahraman else r"\b(he|him|his)\b" if kahraman in ("woman", "girl") else r"\b(she|her)\b"
    ad = f"the {nasil} {kim}"

    def yerine(y: re.Match) -> str:
        soz, ardi = y[1].lower(), y.string[y.end():]
        sahip = soz == "his" or soz == "her" and re.match(r"\s+(?!(?:an?|the|to|in|on|with|and|from|at|as)\b)[a-z]", ardi, re.I)
        yeni = f"{ad}'s" if sahip else ad
        return yeni[0].upper() + yeni[1:] if y[1][0].isupper() else yeni

    for c in sahneler:
        degisti = False
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak) or x == tarif:
                continue
            y = re.sub(rf"\b([Tt]he)\s+(?!(?:painted|carved)\b)((?:young|old|unfinished)\s+)?{kim}\b(?!\s+(?:in|on|from)\s+the\b)", rf"\1 {nasil} {kim}", x)
            y = re.sub(rf"\b({_FIRCA}\b[^.,;]*?\b(?:to|on|over|along|across|around|under|against)\s+the\s+{_RESMIN_YERI})\b(?!\s+of\b|['’])", rf"\1 of {ad}", y, flags=re.I)
            if zamir:
                y = re.sub(r"\bgives\s+(?:him|her)\s+(a\s+(?:[a-z]+\s+)?smile)\b", rf"paints \1 on {ad}'s lips", y, flags=re.I) if nasil == "painted" else y
                y = re.sub(zamir, yerine, y, count=1, flags=re.I)
            degisti, c[n] = degisti or y != x, y
        if degisti and tarif not in c:
            c.insert(next(n for n, x in enumerate(c) if _olay_mi(x, ortak)), tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


def mozaikteki_yuz(metin: str) -> str:
    """"The woman wipes the dust from the stones, and an eye looks up at her. ||| The hedgehog runs straight across the face and stops on the nose" (Zeugma'daki mozaik, 2 Ocak): yüz yerdeki mozaiğindir, kirpi kadının yüzünde yürüyordu."""
    sahneler, _, ortak = _filmi(metin)
    dunya = " ".join(x for x in ortak if not re.search(r"\bwearing\b", x))
    if not (m := re.search(r"\b(mosaic|fresco|mural|relief)s?\b", dunya, re.I)):
        return metin
    tur, gecti = m[1].lower(), False
    for c in sahneler:
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            if re.search(r"\b(?:dust|sand|stones?|floor|wall|mud|brush|sponge|tiles?|plaster)\b", x, re.I):
                x = re.sub(r"\b(an?)\s+((?:huge|big|dark|single|stone|painted|blue|green|brown)\s+)?(eye|face)\b(?=\s+(?:looks|stares|gazes|appears|shines|comes|emerges)\b)", rf"a \2{tur} \3", x, count=1, flags=re.I)
            gecti = gecti or bool(re.search(rf"\b{tur}\s+(?:eye|face)\b", x, re.I))
            c[n] = re.sub(r"\b((?:across|over|on|onto|along|off|from|around)\s+the\s+)(face|nose|eyes?|cheeks?|lips|hair|forehead)\b(?!\s+of\b)", rf"\1{tur} \2", x, flags=re.I) if gecti else x
    return " ||| ".join(" ".join(c) for c in sahneler)


_BELIREN_EL = re.compile(r"^(An?)\s+((?:[a-z]+\s+){0,2}?(?:hand|arm))\b(?!\s+of\b)(?=\s+(?:with|holding)\s+[^.,;]*\s(?:appears|reaches|comes|pokes|rises|slides|emerges|shoots)\b|\s+(?:\w+ly\s+)?(?:appears|reaches|comes|pokes|rises|slides|emerges|shoots|"
                        r"grabs|catches|holds|offers)\b)", re.I)


def beliren_el(metin: str) -> str:
    """"A hand with a piece of chocolate appears over the sandbags. The boy climbs the ladder. The enemy soldier stands there" (1914 siperi, 2 Ocak): el, bu sahnede gelen kişinindir;
    sahibi yazılmayınca kareye kopuk bir el giriyor, kişi sorusu da düşüyordu."""
    sahneler, yanlar, ortak = _filmi(metin)
    for i, c in enumerate(sahneler):
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        for n in olay:
            if not (m := _BELIREN_EL.match(c[n])):
                continue
            once = " ".join([*(sahneler[i - 1] if i else []), *(c[k] for k in olay if k < n)])
            gelen = [a for a in yanlar if re.search(rf"\b{re.escape(a)}\b(?!['’])", " ".join(c[k] for k in olay if k > n), re.I) and not re.search(rf"\b{re.escape(a)}\b", once, re.I)]
            if len(gelen) == 1:
                c[n] = f"{gelen[0][0].upper()}{gelen[0][1:]}'s {m[2]}{c[n][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def calgisini_yaz(metin: str) -> str:
    """"The violinist plays with closed eyes. ... A string snaps" (metro kemancısı, 1 Ocak): kemanın adı hiçbir sahnede yazmıyor, elinde ne olduğu belli değildi."""
    sahneler, yanlar, ortak = _filmi(metin)
    # "The piper lowers his fists. He sits down on the lowest step and plays them something slow" (Edinburgh'da tilki, 2 Ocak): çalan, yan karakter de olabilir
    for ad, tarif in yanlar.items():
        if (yan := re.search(rf"\b({'|'.join(_CALGICI)})$", ad, re.I)) and not re.search(rf"\b{_CALGICI[yan[1].lower()]}\b", tarif, re.I):
            for c in sahneler:
                olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
                if re.search(rf"\b{_CALGICI[yan[1].lower()]}\b", " ".join(c[n] for n in olay), re.I):
                    continue
                for j, n in enumerate(olay):
                    onun = re.match(rf"The\s+{re.escape(ad[4:])}\b", c[n], re.I) or j and re.match(r"(?:He|She)\b", c[n]) and re.match(rf"The\s+{re.escape(ad[4:])}\b", c[olay[j - 1]], re.I)
                    y = re.sub(r"\b(plays)((?:\s+(?:them|him|her|us|everyone))?\s+(?:something|a\s+(?:slow|sad|happy|quiet|loud|wild|soft|merry|short|old)\s+(?:tune|song|melody|march|dance))(?:\s+(?:slow|sad|happy|quiet|loud|wild|soft|merry|old|new))?)\b(?!\s+on\b)|"
                               r"\b(plays)(?=\s*(?:[.,;]|$)|\s+(?:and|as|while|again|softly|slowly|louder|faster|quietly|with\s+(?:his|her)|for)\b)", lambda m: f"{m[1]}{m[2]} on the {_CALGICI[yan[1].lower()]}" if m[1] else f"{m[3]} the {_CALGICI[yan[1].lower()]}", c[n], count=1, flags=re.I) if onun else c[n]
                    if y != c[n]:
                        c[n] = y
                        break
    isi = re.search(rf"\b({'|'.join(_CALGICI)})\b", sahneler[0][0].split(",")[0], re.I)
    if not isi:
        return " ||| ".join(" ".join(c) for c in sahneler) if yanlar else metin
    calgi = _CALGICI[isi[1].lower()]
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        if re.search(rf"\b{calgi}\b", " ".join(c[n] for n in olay), re.I):
            continue
        for n in olay:
            y = re.sub(rf"^((?:The\s+(?:[\w-]+\s+)?(?:{isi[1]}|musician|busker)|He|She)\s+(?:\w+ly\s+)?plays)\b(?!\s+(?:the|an?|his|her|it|on|cards|chess|tag|hide|catch|ball|football|soccer|dead|one|two|three|some)\b)", rf"\1 the {calgi}",
                       c[n], flags=re.I)
            if calgi in ("violin", "fiddle", "cello", "guitar", "harp"):
                y = y if y != c[n] else re.sub(r"^A\s+string\b(?!\s+of\b)|\bthe\s+(?:(?:two|three|four|five|loose|thin|last|other)\s+)?strings\b(?!\s+of\b|['’-])", lambda m: f"{m[0]} of the {calgi}", c[n], count=1, flags=re.I)
            if y != c[n]:
                c[n] = y
                break
    return " ||| ".join(" ".join(c) for c in sahneler)


_HUKUMDAR = r"ruler|monarch|sovereign|king|queen|emperor|empress|sultan|pharaoh|shah|khan|tsar|prince|princess|governor|lord"


_NOTA_VEREN = r"horn|trumpet|flute|bugle|whistle|bell|violin|cello|harmonica|saxophone|trombone|oboe|clarinet|gong|ney|recorder|ocarina|conch"
_BULUNUR = re.compile(r"\b(?:pushes|sweeps|pulls|digs|finds|fishes|uncovers|drags|kicks|draws|lifts|picks|spots|notices|rakes|scoops|discovers|nudges|rolls)\s+(something)\b(?!\s+(?:else|like|about|to|for|from|in\s+(?:his|her)\s+eye|heavy|huge|big|moving|alive|[a-z]+s\b))", re.I)


_YUVARLANIR = re.compile(r"\b(something\s+(silver|gold|golden|red|blue|green|white|black|yellow|brass|copper|metal|wooden|round|small|shiny|heavy))\s+(?=(?:rolls|drops|falls|tumbles|slides|clinks|clatters|pops|bounces|floats|lands)\b)", re.I)


def bulunan_sey(metin: str) -> str:
    """"His broom pushes something out from under a bench. ... ||| He wipes the mud off. He tucks it inside his vest. ||| He sets the silver shoe on the rim" (gece süpürgecisi, 2 Ocak): bulunan şeyin adı son sahnede
    yazıyor, ilk iki karede ne çizileceği belli değildi; her karede başka bir eşya çıkıyordu. Seyirci eşyayı zaten görür, adı ilk göründüğü sahneye yazılır."""
    from otonom_kareler import canli_hayvan
    from otonom_netlik import yinelenen

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    tarifler = {x for c in sahneler for x in c if x.startswith("Key object: the ")}
    if len(sahneler) < 2 or len(tarifler) != 1 or len(re.findall(r"\bsomething\b", metin, re.I)) != 1:
        return metin
    tarif, ortak = next(iter(tarifler)), yinelenen(sahneler)
    ad = re.match(r"Key object:\s+the\s+([^,.]+)", tarif)[1].strip()
    kisa = re.match(r"Key object:[^,]+,\s+((?:an?|one)\s+(?:(?!with\b|of\b|in\b|on\b|from\b|that\b)[\w'’-]+\s*){1,6})", tarif)
    olay = [[n for n, x in enumerate(c) if _olay_mi(x, ortak)] for c in sahneler]
    gecen = [any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", c[n], re.I) for n in o) for c, o in zip(sahneler, olay)]
    yer = next(((i, n, m) for i, (c, o) in enumerate(zip(sahneler, olay)) for n in o if (m := _BULUNUR.search(c[n]) or (
        # "something silver rolls to her knee" (Roma sikkesi, 2 Ocak): rengi ya da madeni tarifinde yazan
        m if (m := _YUVARLANIR.search(c[n])) and re.search(rf"\b{m[2]}\b", tarif, re.I) else None))), None)
    if not yer or not kisa or canli_hayvan(re.sub(r"^Key object:\s+", "", tarif)) or any(gecen[:yer[0] + 1]) or True not in gecen[yer[0] + 1:]:
        return metin
    i, n, m = yer
    son = gecen.index(True)
    # ilk adı geçtiği yerde "a shoe" diye tanıtılıyorsa bulunan başka bir şeydir
    if re.search(rf"\b(?:an?|another)\s+(?:[\w-]+\s+){{0,2}}?{re.escape(ad.split()[-1])}\b", " ".join(sahneler[son][k] for k in olay[son]), re.I):
        return metin
    sahneler[i][n] = f"{sahneler[i][n][:m.start(1)]}{kisa[1].strip()}{sahneler[i][n][m.end(1):]}"
    for c, o in list(zip(sahneler, olay))[i:son]:
        if c is not sahneler[i]:
            k = next((k for k in o if re.search(r"^(?:He|She|The\s+[a-z]+(?:\s+[a-z]+)?)\s+(?:\w+ly\s+)?[a-z]+s\s+it\b", c[k])), None)
            if k is None or re.search(r"\b(?:an?|another)\s+(?:[a-z]+\s+)?[a-z]+\b", " ".join(c[z] for z in o if z < k)):
                continue
            c[k] = re.sub(r"\bit\b", f"the {ad}", c[k], count=1)
        if tarif not in c:
            c.insert(o[0], tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_OLAN_KIM = re.compile(r"\bthe\s+one\s+(?:with|in|wearing)\s+(?:the\s+|an?\s+|his\s+|her\s+|its\s+)?((?:(?!(?:and|who|that|while|as|is|has)\b)[\w-]+\s*){1,3})", re.I)


def olan_kim(metin: str) -> str:
    """"the one with the torn ear looks", "first the one with the ears, then the one with the nose ring" (Sicilya'da eşek, selde keçi ve nine, 241-242. tur): izi tek bir yan tarifte yazan, adıyla anılır."""
    sahneler, yanlar, ortak = _filmi(metin)
    if not yanlar:
        return metin
    bas = sahneler[0][0]

    def adi(m: re.Match) -> str:
        sozler = m[1].split()
        for uzun in range(len(sozler), 0, -1):
            son = re.escape(re.sub(r"s$", "", sozler[uzun - 1].lower()))
            var = [a for a, t in yanlar.items() if re.search(rf"(?<![\w-]){son}(?:s|ed)?\b", t.partition(",")[2], re.I)]
            if len(son) > 2 and len(var) == 1 and not re.search(rf"(?<![\w-]){son}s?\b", bas, re.I):
                bulunan.append(var[0])
                return (var[0][0].upper() + var[0][1:] if m[0][0] == "T" else var[0]) + m[0][m.start(1) - m.start() + sum(x.end() for x in [list(re.finditer(r"[\w-]+", m[1]))[uzun - 1]]):]
        return m[0]
    for c in sahneler:
        bulunan: list[str] = []
        for n, x in enumerate(c):
            if _olay_mi(x, ortak):
                c[n] = _OLAN_KIM.sub(adi, x)
        for a in dict.fromkeys(bulunan):
            from otonom_edilgen import _tarifi_gelsin
            _tarifi_gelsin(c, a, yanlar[a], ortak)
    return " ||| ".join(" ".join(c) for c in sahneler)


def tarifiyle_anilan(metin: str) -> str:
    from otonom_denetci import _INSANLAR, _MESLEK, _insan, adindan_cinsi
    from otonom_kareler import _DISIL, _ERIL, _MESLEK_ESI, canli_hayvan, cogul
    from otonom_netlik import _YAN_TARIFI, yinelenen

    sahneler = [re.split(r"(?<=[.!?])\s+", x.strip()) for x in metin.split("|||")]
    ortak, bas = yinelenen(sahneler), sahneler[0][0]
    yanlar = {m[1].split(",")[0].lower(): m[1] for c in sahneler for x in c if (m := _YAN_TARIFI.match(x))}
    if not yanlar or len(sahneler) < 2:
        return metin
    kisiler = []          # (adı, tarifi, cinsi, yaşı)
    for a, t in [("", bas), *yanlar.items()]:
        if canli_hayvan(t) or _insan(t) != 1:
            continue
        c = adindan_cinsi(t)
        cins = "E" if c in ("man", "boy") else "D" if c in ("woman", "girl") else "E" if _ERIL.search(t) and not _DISIL.search(t) else "D" if _DISIL.search(t) and not _ERIL.search(t) else ""
        kisiler.append((a, t, cins, _yasi_kac(t)))
    olay = " ".join(x for c in sahneler for x in c if x not in ortak and not _YAN_TARIFI.match(x))
    dunya = " ".join(x for x in sahneler[0][1:] if x in ortak and not _YAN_TARIFI.match(x))
    if not kisiler or any(cogul(t) for _, t, *_ in kisiler):
        return metin

    cinsiz = not kisiler[0][0] and not adindan_cinsi(bas) and not _ERIL.search(bas) and not _DISIL.search(bas)
    kisiler[0] = (*kisiler[0][:2], _cinsi_zamirden(kisiler, yanlar, olay), kisiler[0][3]) if not kisiler[0][0] and not kisiler[0][2] else kisiler[0]

    def kimdir(m: re.Match, x: str, burada: list[str]) -> tuple | None:
        bas_, sifatlar, esya = m["bas"].lower(), re.findall(r"[a-z-]+", m["sifat"].lower()), m["esya"]
        cins, az, cok = _KISI_BASI[bas_]
        if esya and bas_ in ("kid", "boy", "lad"):
            cok = 29          # "The kid with the guitar case": yirmisindeki otostopçudur
        # "The man with the harpoon climbs aboard": izi hiçbir tarifte aranamayan özne başka biri olabilir
        if not esya and (_BASKA_YERDE.match(x[m.end():]) or not x[:m.start()].strip() and re.match(r"\s+(?:with|in)\s+(?:the|an?|his|her)\b", x[m.end():], re.I)):
            return None
        if not cins and (o := re.match(r"\s+(?:\w+ly\s+)?[a-z]+s\s+(?:\w+\s+)?(his|her)\s+(?:own\s+)?(?:knees|eyes?|head|hands?|arms?|face|tears?|breath|nose|feet|lips|fingers?|shoulders|hair|hat|cap|mouth)\b", x[m.end():], re.I)):
            cins = "E" if o[1].lower() == "his" else "D"          # "The little stowaway hugs his knees" (yelken atölyesi, 1 Ocak): ustası kadındır
        adaylar = [k for k in kisiler if az <= k[3] <= cok and (not cins or not k[2] or k[2] == cins)]
        if bas_ in ("girl", "boy", "lad", "lass") and any(k[3] <= 14 for k in adaylar):          # yanında küçük kız varken "the girl" yirmisindeki kadın değildir
            adaylar = [k for k in adaylar if k[3] <= 15]
        if bas_ in ("youth", "teenager", "teen", "lad", "kid", "youngster") and len(kendi := [k for k in adaylar if re.search(rf"\b{bas_}\b", k[1], re.I)]) == 1:          # "the grandson, a tall youth of nineteen"
            adaylar = kendi
        if bas_ in _SAC_BASI:
            adaylar = [k for k in adaylar if re.search(rf"\b{_SAC_BASI[bas_]}(?:-haired\b|\b,?\s+(?:[\w-]+,?\s+){{0,2}}?{_SAC_SOZU}\b)", k[1], re.I)]
            if len(adaylar) != 1:
                return None
        if bas_ in _YABANCI:          # "The boy tugs at the stranger's sleeve" (buz evi ve denizci): kahraman da ailesi de değildir
            adaylar = [k for k in adaylar if k[0] and not _AILESI.search(k[0])]
            # "The mistress hands the newcomer a bowl" (yelken atölyesi, 1 Ocak): ilk sahnede olan ustası değil, sonradan gelendir
            adaylar = sonradan if len(adaylar) > 1 and len(sonradan := [k for k in adaylar if k[0] not in eski[0]]) == 1 else adaylar
        if bas_ == "patient":
            adaylar = [k for k in adaylar if k[0] and _HASTA.search(k[1])]
            if len(adaylar) != 1:
                return None
        if bas_ == "one" and (not sifatlar or not all(_ANCAK_KISI.fullmatch(z) for z in sifatlar) or any(canli_hayvan(t) for t in (bas, *yanlar.values()))):
            return None
        puan = {k: 0 for k in adaylar}
        for s in sifatlar:
            if s in ("old", "elderly", "aged", "older", "ancient", "young", "younger", "other"):
                continue
            var = {k: _izi_var(s, k[1]) for k in adaylar}
            if None in var.values():
                var = {k: bool(re.search(rf"\b{re.escape(s)}\b", k[1].split("wearing")[0], re.I)) for k in adaylar}
                if not any(var.values()) and not _HALLER.fullmatch(s):
                    return None          # "the cabin boy", "the gingerbread man": adın parçasıdır
            # "The bald youth hides a smile" (saçı örgülü çırak kız, 1 Ocak): izi kimsede yoksa kim olduğu bilinmez
            elif (_TIREL.fullmatch(s) or not cins and _BELLI_IZ.fullmatch(s)) and not any(var.values()):
                return None
            for k, v in var.items():
                puan[k] += v
        if esya:
            adaylar = [k for k in adaylar if _esyasi_var(esya, k[1])]
            if len(adaylar) != 1:
                return None
            puan[adaylar[0]] += 1
        if {"old", "elderly", "aged", "older", "ancient"} & {*sifatlar}:
            adaylar = [k for k in adaylar if k[3] >= 55 and k[3] >= max(y[3] for y in adaylar) - 14]
        elif {"young", "younger"} & {*sifatlar} and adaylar:
            adaylar = [k for k in adaylar if k[3] <= 35 and k[3] <= min(y[3] for y in adaylar)]
        if "other" in sifatlar or not adaylar:
            return None
        en = max(puan[k] for k in adaylar)
        kalan = [k for k in adaylar if puan[k] == en]
        # "The old man scratches his bald head" (altmışında keşiş ve yetmişinde başrahip): iki yaşlıdan o sahnede duran odur
        if len(kalan) > 1 and all(k[0] for k in kalan):
            kalan = [k for k in kalan if k[0] in burada] if sum(k[0] in burada for k in kalan) == 1 else kalan
            en = en or len(kalan) == 1
        if len(kalan) != 1 or en == 0 and (len(kalan) != len(adaylar) or cogul(bas)):          # iki kardeşin filminde "the tall man" kardeşlerden biri de olabilir
            return None
        # "Two men carry a crate ... The man stumbles": filmde adsız biri daha varsa iz aranır
        cogulu = _BAS_COGULU.get(bas_, f"{bas_}s")
        olay = " ".join(y for c in sahneler for y in c if olay_mi(y))          # adı konan yabancı artık adsız değildir
        yabanci = re.search(rf"\b(?:an?|another|one|two|three|four|some|several|many|other|few)\s+(?:(?!(?:the|to|of|at|in|on|from|with|and|his|her|its|for|by|into|over)\b)[\w-]+,?\s+){{0,3}}?(?:{bas_}|{cogulu})\b|\b{cogulu}\b", f"{dunya} {olay}", re.I)
        return None if yabanci and not en else kalan[0]

    def olay_mi(x: str) -> bool:
        return x not in ortak and not re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I)

    kisa = {k[0]: k[1].split(",")[0][4:] if k[0].startswith("the ") else "" for k in kisiler if k[0]}          # "the Roman" büyük harfle kalır
    adim = tam_adi(bas)
    tarifler = " ".join(k[1] for k in kisiler)

    def anilanlar(c: list[str]) -> set[str]:
        sozu = " ".join(x for x in c if olay_mi(x))
        # "puts his hand around the painter's trembling hand" (mezar ressamının yeğeni, 1 Ocak): eli tutulan da karededir
        return {a for a, y in kisa.items() if y and re.search(rf"\bthe\s+{re.escape(y)}\b(?!['’])|\b(?:around|on|onto|by|against|into|takes|grabs|holds|squeezes|kisses|strokes)\s+the\s+{re.escape(y)}['’]s\s+"
                                                            r"(?:[a-z]+\s+)?(?:hands?|arms?|wrist|shoulders?|back|neck|head|cheeks?|face|forehead|knees?|lap|sleeve)\b", sozu, re.I)}

    def isigiyla(c: list[str], var: list[str]) -> list[str]:
        """"The watchman's flashlight catches him ... both of them whole in the frame" (emekli vatman, 1 Ocak): feneri tutan bekçi de kadrajdadır."""
        sayi = re.search(r"\b(both|all\s+three)\b[^.]*\bin\s+the\s+frame\b", " ".join(c), re.I)
        eksik = [a for a, y in kisa.items() if y and a not in var and re.search(rf"\bthe\s+{re.escape(y)}['’]s\s+(?:[a-z]+\s+)?(?:flashlight|torch|lantern|lamp|whistle|beam|light|"
                                                                                        r"sword|spear|rifle|hammer|stick|cane)\s+(?:\w+ly\s+)?[a-z]+s\b",
                                                                                      " ".join(x for x in c if olay_mi(x)), re.I)]
        return eksik if sayi and len(var) + len(eksik) == len(yanlar) == (1 if sayi[1].lower() == "both" else 2) else []

    eski = [anilanlar(c) for c in sahneler]
    kimligi = re.split(r"\bwearing\b|\.", bas)[0]          # "A boy of ten, an Egyptian tomb painter's nephew, thin"
    # "A small hand reaches through the window and grabs the scroll" (kâğıtçının dul eşi ve küçük hırsız, 1 Ocak): filmin tek çocuğunundur
    cocuklar = [k for k in kisiler if k[3] <= 13]
    if len(cocuklar) == 1 and kisa.get(cocuklar[0][0]):
        for c in sahneler:
            if cocuklar[0][0] not in anilanlar(c) and (any(_YAN_TARIFI.match(x) and x.split(",")[0].lower().endswith(cocuklar[0][0]) for x in c) or sum(bool(_YAN_TARIFI.match(x)) for x in c) < 2
                                                                  and re.search(r"\b(?:both|all\s+three)\b[^.]*\bin\s+the\s+frame\b", " ".join(c), re.I)):          # yalnız el görünecekse kişi istenmez
                c[:] = [re.sub(r"^A\s+(?=(?:small|tiny|little)\s+(?:\w+\s+)?hand\b)", f"The {kisa[cocuklar[0][0]]}'s ", x) if olay_mi(x) else x for x in c]
                if any(x.startswith(f"The {kisa[cocuklar[0][0]]}'s ") for x in c) and not any(_YAN_TARIFI.match(x) and x.split(": ", 1)[1].split(",")[0].lower() == cocuklar[0][0] for x in c):
                    # "A small hand reaches under the tent" (safran hırsızı, 1 Ocak)
                    c.insert(next(j for j, x in enumerate(c) if x not in ortak and not _YAN_TARIFI.match(x)), f"{'Third' if any(_YAN_TARIFI.match(x) for x in c) else 'Second'} character: {cocuklar[0][1]}")
    # "The soldier's fingers tap on the blanket", "The veteran blows into the flute" (hasta: "a feverish old soldier of seventy", 1 Ocak): tarifinde yazan işi onun adıdır
    for a, t, *_ in kisiler:
        isi = re.match(r"[^,]+,\s+an?\s+(?:[\w-]+\s+){0,3}?([a-z]+)(?=\s+(?:of|in|with|who|from|whose)\b|,|\.)", t) if a and kisa[a] else None
        # "the grandfather, a San tracker of seventy", "the blacksmith, a dwarf of fifty" (1 Ocak): yaşı yazılan sözün meslek listesinde olması gerekmez
        if not isi or isi[1] in _KISI_BASI or not (re.fullmatch(rf"{_MESLEK}|{_INSANLAR}", isi[1]) or _YASI_GELIR.match(t[isi.end():])) or re.search(rf"\b{isi[1]}\b", kisa[a]) or _AILESI.search(isi[1]):
            continue
        sozler = [y for y in dict.fromkeys([isi[1], *(z for r in _MESLEK_ESI if r[0] == isi[1] for z in r[1:])]) if not any(re.search(rf"\b{y}s?\b", z[1], re.I) for z in kisiler if z[0] != a) and not re.search(
            rf"\b(?:an?|another|two|other)\s+(?:[\w-]+\s+)?{y}s?\b(?!['’])|\b{y}s\b(?!['’])", f"{dunya} {olay}", re.I)]
        if sozler:
            for c in sahneler:
                c[:] = [re.sub(rf"\b(the)\s+(?:(?:old|young|sick|tired|wounded|feverish|brave|retired|former)\s+)?(?:{'|'.join(sozler)})\b(?!\s+(?:{'|'.join(_KISI_BASI)})\b|-)", rf"\1 {kisa[a]}", x, flags=re.I)
                        if olay_mi(x) else x for x in c]
    # "The old keeper throws herself on the rope" (köprü bekçisi), "The little neighbor leans on the jars" (komşu kız, 1 Ocak): iki sözlü adın yarısıdır
    for a, y in kisa.items():
        sozler = y.split()
        yari = sozler[-1] if len(sozler) > 1 and sozler[-1] not in _KISI_BASI and re.fullmatch(rf"{_MESLEK}|{_INSANLAR}", sozler[-1]) else sozler[0] if len(sozler) == 2 and re.fullmatch(
            r"neighbou?r|messenger|servant|slave|apprentice|shepherd|orphan|refugee|beggar", sozler[0]) else ""
        if yari and not any(re.search(rf"\b{yari}s?\b", x, re.I) for x in (bas, dunya, *(k[1] for k in kisiler if k[0] != a))) and not re.search(rf"\b(?:an?|another|two|other)\s+(?:[\w-]+\s+)?{yari}s?\b(?!['’])", olay, re.I):
            for c in sahneler:
                c[:] = [re.sub(rf"\b(the)\s+(?:(?:little|small|old|young|tiny|elderly|big|tall|poor|brave|kind|stern|angry|frightened)\s+)?{yari}\b(?!\s+(?:{'|'.join(_KISI_BASI)})\b|-)", rf"\1 {y}", x, flags=re.I) if olay_mi(x) else x for x in c]
    # "The teacher dips his own finger in the ink" (kâtibin çırağı, 1 Ocak): çırağın ustası, kâtibin kendisidir
    cirak = re.search(r"\b([a-z]+)['’]s\s+(?:(?:young|little|only|new)\s+)?(?:pupil|apprentice|student|assistant|helper|disciple)\b", bas)
    ustasi = [k for k in kisiler if cirak and k[0] and k[0].endswith(cirak[1]) and k[3] >= 20 and kisa[k[0]]]
    if len(ustasi) == 1 and not re.search(r"\b(?:teacher|master|mistress|tutor|mentor|boss)\b", f"{tarifler} {dunya}", re.I) and not re.search(r"\b(?:an?|another|other)\s+(?:[\w-]+\s+)?(?:teacher|master|mistress|"
                                                            r"tutor|mentor|boss)\b", olay, re.I):
        for c in sahneler:
            c[:] = [re.sub(r"\b(the|his|her)\s+(?:(?:old|stern|strict)\s+)?(?:teacher|master|mistress|tutor|mentor|"
                           r"boss)\b", lambda m: f"{'The' if m[1][0].isupper() else 'the'} {kisa[ustasi[0][0]]}", x, flags=re.I) if olay_mi(x) else x for x in c]
    # "She feeds the Venetian with a spoon" (bozkırdaki kamp çocuğu ve elçi, 1 Ocak): tarifinde yazan ulusu onun adıdır
    for a, t, *_ in kisiler:
        ad_ = kisa[a] if a else adim          # "The Roman holds the other end" (köprü mühendisi, 1 Ocak): kahramanın kendisidir
        for ulus in dict.fromkeys(re.findall(r"(?<=\s)([A-Z][a-z]+(?:ian|ean|an|ese|ish|ic|k|ard|man))(?=\s+(?:[a-z-]+\s+){0,2}?(?:man|woman|boy|girl|lady|[a-z]+er|[a-z]+or|of|in|with)\b)",
                                                    t.split("wearing")[0])) if ad_ and ad_ not in ("boy", "girl") else ():
            if ulus not in ad_ and not any(re.search(rf"\b{ulus}s?\b", z[1]) for z in kisiler if z[0] != a) and not re.search(rf"\b(?:an?|another|two|some|other)\s+(?:[\w-]+\s+)?{ulus}s?\b|\b{ulus}s\b", f"{dunya} {olay}"):
                for c in sahneler:
                    c[:] = [re.sub(rf"\b([Tt]he)\s+(?:(?:young|old|pale|tall|tired|frozen|poor)\s+)?{ulus}\b(?=\s*(?:[.,;!]|$)|['’]s\b|\s+(?:with|and|in|on|at|by|from|to|into|onto|over|up|down|back|as|while|"
                                   rf"(?:\w+ly\s+)?[a-z]+s)\b)", rf"\1 {ad_}", x)
                            if olay_mi(x) else x for x in c]
    # "The mother goes pale" (ipek dokumacısının kızı, 1 Ocak): tarifte işiyle anılan anası ya da babasıdır
    evlat = re.search(r"\b([a-z]+)['’]s\s+(?:(?:young|little|only|eldest|youngest|two|twin|three)\s+)*(?:sons?|daughters?|boys?|girls?|child|children)\b", bas)
    if evlat and (cocugu := adindan_cinsi(bas)) in ("boy", "girl"):          # "The keeper's girl waves with both arms" (fener bekçisinin kızı, 1 Ocak): kahramanın kendisidir
        for c in sahneler:
            c[:] = [re.sub(rf"\b(the)\s+(?:(?:old|little|young)\s+)?{evlat[1]}['’]s\s+(?:little\s+)?(?:{cocugu}|kid|child|{'daughter|lass' if cocugu == 'girl' else 'son|lad'})\b(?!['’])",
                           rf"\1 {cocugu}", x, flags=re.I) if olay_mi(x) else x for x in c]
    anasi = [k for k in kisiler if evlat and k[0] and k[0].endswith(evlat[1]) and k[2] and k[3] >= 20 and kisa[k[0]]]
    if len(anasi) == 1 and not re.search(r"\b(?:mother|father|mom|mum|dad|papa|mama)\b", tarifler, re.I):
        sozu = "mother|mom|mum|mama" if anasi[0][2] == "D" else "father|dad|papa|daddy"
        for c in sahneler:
            c[:] = [re.sub(rf"\b(The|Her|His|Their|the|her|his|their)\s+(?:{sozu})\b", lambda m: f"{'The' if m[1][0].isupper() else 'the'} {kisa[anasi[0][0]]}", x) if olay_mi(x) else x for x in c]
    # "The mother lowers her phone" (metrodaki yolcu kadın ve iki yaşındaki kız), "The grandmother plays very quietly" (doksanındaki hasta, 1 Ocak): filmde o cinsten ve o yaştan tek kişidir
    for sozu, cinsi_, az_, cok_ in (("mother|mom|mum|mama|mommy", "D", 18, 60), ("father|dad|papa|daddy", "E", 18, 65), ("grandmother|grandma|granny", "D", 58, 120), ("grandfather|grandpa|granddad", "E", 58, 120)):
        uyan = [k for k in kisiler if k[2] in (cinsi_, "") and az_ <= k[3] <= cok_]
        # "The father holds the lamp close" (tablet bekçisinin kızı, yaşlı arşivci ve Mısır elçisi, 1 Ocak): kahramanın babası dışarıdan gelen elçi değil, evdeki büyüktür
        if evlat and cok_ < 70 and kisiler[0][3] <= 17 and any(k[0] and _DISARIDAN.search(k[0]) for k in uyan):
            uyan = [k for k in kisiler if k[0] and k[2] == cinsi_ and k[3] >= 25 and not _DISARIDAN.search(k[0])]
        if len(uyan) != 1 or not uyan[0][0] or not kisa[uyan[0][0]] or cok_ < 70 and not any(k[3] <= 15 for k in kisiler) or re.search(rf"\b(?:{sozu})\b", f"{tarifler} {dunya}", re.I) or re.search(
                rf"\b(?:an?|another|other|two)\s+(?:[\w-]+\s+)?(?:{sozu})\b", olay, re.I):
            continue
        for c in sahneler:
            c[:] = [re.sub(rf"\b(the)\s+(?:(?:old|young|little|tired|poor|worried)\s+)?(?:{sozu})\b(?!\s+(?:cat|dog|hen|bear|bird|goose|duck|elephant|wolf|ship|tree|clock)\b|-)",
                            rf"\1 {kisa[uyan[0][0]]}", x, flags=re.I) if olay_mi(x) else x
                    for x in c]
    # "Her son counts the knots" (İnka habercisinin anası, 1 Ocak)
    yakini = re.search(rf"\b([a-z]+)['’]s\s+(?:[\w-]+\s+)?({'|'.join(_TERS_YAKIN)})\b", kimligi)
    oteki = [k for k in kisiler if yakini and k[0] and k[0].endswith(yakini[1]) and k[2] and kisa[k[0]]]
    if len(oteki) == 1 and (sozu := _TERS_YAKIN[yakini[2]][oteki[0][2] == "D"]) and not re.search(rf"\b{sozu}\b", f"{tarifler} {dunya}", re.I):
        for c in sahneler:
            c[:] = [re.sub(rf"\b(The|Her|His|the|her|his)\s+(?:own\s+)?{sozu}\b", lambda m: f"{'The' if m[1][0].isupper() else 'the'} {kisa[oteki[0][0]]}", x) if olay_mi(x) else x for x in c]
    # "The old polisher does not look up" (kılıç bileyicisinin torunu, 1 Ocak): dedesinin işidir
    isiyle = re.search(r"\b([a-z]+)['’]s\s+(?:[\w-]+\s+)?(grandson|granddaughter|grandchild|son|daughter|niece|nephew|apprentice|pupil)\b", kimligi)
    buyugu = [k for k in kisiler if isiyle and k[0] and k[3] >= 35 and kisa[k[0]] and re.search(r"\b(?:grandfather|grandmother|grandpa|grandma)$" if isiyle[2].startswith("grand") else r"\b(?:father|mother)$" if isiyle[
        2] in ("son", "daughter") else r"\b(?:uncle|aunt)$" if isiyle[2] in ("niece", "nephew") else r"\b(?:master|mistress|teacher)$", k[0])]
    # "The thief stuffs the amulet into his son's belt" (mezar soyguncusunun oğlu), "The smith" (demircinin oğlu, 1 Ocak): işin eş anlamlısı da odur
    isleri = [isiyle[1], *(y for x in _MESLEK_ESI if x[0] == isiyle[1] for y in x[1:]), *["smith"] * isiyle[1].endswith("smith")] if len(buyugu) == 1 else []
    for isi in dict.fromkeys(isleri):
        if any(re.search(rf"\b{isi}\b", t, re.I) for a, t, *_ in kisiler if a) or isi != isiyle[1] and re.search(rf"\b{isi}\b", f"{kimligi} {dunya}", re.I) or re.search(
                rf"\b(?:an?|another|two|other)\s+(?:[\w-]+\s+)?{isi}s?\b(?!['’])|\b{isi}s\b", f"{dunya} {olay}", re.I):
            continue
        for c in sahneler:
            c[:] = [re.sub(rf"\b(the)\s+(?:(?:old|master|stooped|stern|tired|blind)\s+)?{isi}\b(?!['’]s\s+(?:{isiyle[2]}|wife|widow|son|daughter)\b)", rf"\1 {kisa[buyugu[0][0]]}", x, flags=re.I) if olay_mi(x) else x for x in c]
    # "The old master throws himself in front of the lad" (mimarbaşı), "The old seaman puts his cap on her head" (fener bekçisi), "The old bard laughs" (kör ozan, 1 Ocak): filmin tek yaşlısıdır
    yaslilar = [k for k in kisiler if k[3] >= 55]
    if len(yaslilar) == 1 and (adi := kisa.get(yaslilar[0][0]) or ("" if yaslilar[0][0] else adim)):
        for c in sahneler:
            for n, x in enumerate(c):
                c[n] = re.sub(rf"\b(the)\s+(?:old|elderly|aged|ancient)\s+({_MESLEK}|{_INSANLAR}|master|bard|minstrel|seaman|seafarer|soldier|fighter|rower|scholar|sage)\b(?!['’]s\s+(?:wife|widow|son|daughter|hut|"
                              rf"house|cabin|boat|shop|grave|dog|horse)\b)", lambda m: (
                    # "The old ruler lowers the spoon" (sarayın mutfağı, 2 Ocak): hükümdar, aşçıbaşı değildir
                    m[0] if re.fullmatch(_HUKUMDAR, m[2], re.I) and not re.search(rf"\b(?:{_HUKUMDAR})\b", yaslilar[0][1], re.I) or m[2].lower() in _KISI_BASI or re.search(rf"\b{re.escape(m[2])}\b(?!['’]s\b)", tarifler, re.I) or re.search(rf"\b(?:an?|another|two|other)\s+(?:[\w-]+\s+)?{re.escape(m[2])}s?\b(?!['’]s\b)", f"{dunya} {olay}", re.I)
                    else f"{m[1]} {adi}"), x, flags=re.I) if olay_mi(x) else x
        # "The old hand finds the cracked star" (Konya'daki kör çini ustası, 1 Ocak)
        for c in sahneler:
            if not yaslilar[0][0] or any((m := _YAN_TARIFI.match(x)) and m[1].split(",")[0].lower() == yaslilar[0][0] for x in c):
                c[:] = [re.sub(r"\b(the)\s+old\s+(?=hands?\s+(?:\w+ly\s+)?(?:find|lift|reach|touch|hold|grab|grip|tremble|shake|close|stroke|catch|rest|push|pull|stop|open|slide|move|take|lay|point|feel|pat|brush|"
                               r"squeeze)(?:e?s)?\b)", rf"\1 {adi}'s ",
                               x, flags=re.I) if olay_mi(x) else x for x in c]
        # "The pensioner points at the red tram" (emekli vatman), "The ancient one pulls himself out" (iz süren dede, 1 Ocak)
        emekli = "|".join(y for y in ("pensioner", "retiree", "old-timer") if not re.search(rf"\b(?:an?|another|two)\s+(?:[\w-]+\s+)?{y}s?\b|\b{y}s\b", olay, re.I) and not re.search(rf"\b{y}s?\b", f"{tarifler} {dunya}", re.I)) or "-"
        for c in sahneler:
            c[:] = [re.sub(rf"\b([Tt]he)\s+(?:{emekli})\b(?!['’-])|^(The)\s+(?:old|ancient|elderly|aged)\s+one(?=\s+(?:\w+ly\s+)?[a-z]+s\b)", lambda m: f"{m[1] or m[2]} {adi}", x) if olay_mi(x) else x for x in c]
    # "The elderly passenger holds her scarf to her lips" (istasyondaki dul, 1 Ocak): filmin tek yaşlısı
    if len(yaslilar) == 1:
        for c in sahneler:
            c[:] = [re.sub(rf"\b(the)\s+(?:elderly|old|aged)\s+(?:{_YASLI_YOLCU})\b(?!['’-]|\s+(?:car|train|seat|bag|list)\b)", lambda m: m[0] if re.search(rf"\b{m[0].split()[-1]}s?\b", f"{tarifler} {dunya}", re.I) or re.search(
                rf"\b(?:an?|another|other)\s+(?:[\w-]+\s+)?{m[0].split()[-1]}s?\b", olay, re.I) else f"{m[1]} {adi}", x, flags=re.I) if olay_mi(x) else x for x in c]
    # "The scholar hands the man a lamp" (Timbuktu kütüphanesindeki çocuk, âlim ve hırsız, 2 Ocak): cümlede adı geçen değil, öteki adamdır
    for cinsi, sozu in (("E", "man"), ("D", "woman")):
        ikili = [(k, kisa.get(k[0]) if k[0] else adim) for k in kisiler if k[2] == cinsi and k[3] >= 17]
        if len(ikili) != 2 or not all(a for _, a in ikili) or any(a.split()[-1].lower() == sozu for _, a in ikili) or re.search(rf"\b(?:an?|another|two|three|some|other)\s+(?:[\w-]+\s+){{0,2}}?{sozu}\b|\b{'men' if sozu == 'man' else 'women'}\b", olay, re.I):
            continue
        for c in sahneler:
            olan = [n for n, x in enumerate(c) if olay_mi(x)]
            for onceki, n in zip([None, *olan], olan):
                m = re.search(rf"\b(the)\s+{sozu}\b(?!['’-]s?\s+(?:wife|husband|son|daughter)\b|-|\s+(?:in|with|who|from|on|at)\b)", c[n], re.I)
                gecen = [a for _, a in ikili if re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(a)}\b", c[n], re.I)]
                andigi = [a for _, a in ikili if onceki is not None and re.search(rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(a)}\b", c[onceki], re.I)]
                odur = next(a for _, a in ikili if a not in gecen) if len(gecen) == 1 else andigi[0] if not gecen and len(andigi) == 1 and not re.search(r"\b(?:him|her)\b", c[onceki], re.I) else ""
                if m and odur:
                    c[n] = f"{c[n][:m.start()]}{m[1]} {odur}{c[n][m.end():]}"
    # "The girl holds out a rice ball to the boy in the mud" (yaşlı samuray ve yirmi yaşındaki meydan okuyan, 2 Ocak): filmde çocuk yok, kadrajdaki tek delikanlıdır
    for cinsi, sozu in (("E", r"boy|lad|youngster|youth"), ("D", r"girl|lass")):
        gencler = [k for k in kisiler if k[2] == cinsi and 18 <= k[3] <= 27]
        if len(gencler) != 1 or any(0 < k[3] < 18 and k[2] in (cinsi, "") for k in kisiler) or not any(k[3] >= 40 for k in kisiler) or re.search(rf"\b(?:{sozu})s?\b", f"{tarifler} {dunya}", re.I) or re.search(
                rf"\b(?:an?|another|two|three|some|little|small)\s+(?:[\w-]+\s+)?(?:{sozu})s?\b|\b(?:{sozu})s\b", olay, re.I):
            continue
        for c in sahneler:
            c[:] = [re.sub(rf"\b(the)\s+(?:(?:young|fallen|beaten|proud)\s+)?(?:{sozu})\b(?!['’-]s?\s+(?:mother|father)\b|-|\s+(?:with|who|from|on|at)\b)", rf"\1 {kisa[gencler[0][0]] if gencler[0][0] else adim}", x, flags=re.I) if (
                kisa.get(gencler[0][0]) if gencler[0][0] else adim) and olay_mi(x) else x for x in c]
    # "The giant raises his hand. The pupil ducks" (iri yarı taş ustası ve çırağı, 1 Ocak): dev, tarifinde iri yazan kişidir; vezir sanılıp daha gelmeden karede duruyordu
    iriler = [k for k in kisiler if re.search(r"\b(?:huge|giant|enormous|massive|gigantic|towering|colossal)\s+(?:[\w-]+\s+){0,2}?(?:man|woman|fellow|guy|boy|girl)\b", k[1].split("wearing")[0], re.I)]
    # "The giant catches it in his apron" (Napolili fırıncı ve rahibe, 1 Ocak): dev yazan yoksa tek iri kişi
    iriler = iriler or [k for k in kisiler if re.search(r"\b(?:big|large|burly|broad|hulking|heavyset|heavy)\s+(?:[\w-]+\s+){0,2}?(?:man|woman|fellow|guy)\b", k[1].split("wearing")[0], re.I)]
    iri_ad = (kisa[iriler[0][0]] if iriler[0][0] else adim) if len(iriler) == 1 else ""
    if iri_ad and not any(canli_hayvan(t) and re.search(r"\b(?:huge|giant|enormous|massive|elephant|whale|bear|mammoth|rhino|hippo)\b", t, re.I) for t in yanlar.values()) and not re.search(
            r"\b(?:an?|another|two|three)\s+(?:[\w-]+\s+)?giants?\b(?=\s*[.,;!?]|\s+(?:[a-z]+s|in|on|at|with|by|near|behind|under|who|made|of)\b)", f"{dunya} {olay}", re.I):
        for c in sahneler:
            c[:] = [re.sub(r"\b(the)\s+(?:(?:old|gentle|bearded|bald|big)\s+)?giant(?:ess)?\b(?!\s+(?:tree|rock|wave|wheel|statue|door|ship|hand|shadow|mushrooms?|squid|crab|block|stone|star|fish)\b|-)", rf"\1 {iri_ad}", x, flags=re.I) if olay_mi(
                x) else x for x in c]
    # "The grandson hides behind the green caftan" (uçurtmacının torunu, 1 Ocak): arkasına saklanılan giysinin içinde dedesi vardır
    for a, t, *_ in kisiler:
        for renk, giysi in re.findall(rf"\b([a-z]+)\s+({_KISA_GIYSI})\b", t.split("wearing")[-1].lower()) if a and kisa[a] else ():
            # "A yellow raincoat squeezes through the gap" (robotlu oyun salonu, 2 Ocak): boş yağmurluk değil, onu giyen büyükannedir
            if not any(re.search(rf"\b{renk}\s+{giysi}\b", k[1], re.I) for k in kisiler if k[0] != a):
                # "The red kimono lands in the mud" (yere düşen meydan okuyan, 2 Ocak): giysi elden çıkmıyorsa düşen kişidir
                dusen = "" if re.search(rf"\b(?:takes?\s+off|removes?|hangs?|drops?|folds?|throws?|tosses|flings?|lays?|spreads?|sheds?|slips?\s+out|lets?\s+go)\b[^.]*\b(?:{giysi}|it)\b", olay, re.I) else (
                    r"|(?:lands|falls|tumbles|crashes)(?=\s+(?:face\s+down\s+)?(?:in|into|on|onto|to)\s+the\s+(?:mud|dirt|dust|ground|snow|grass|sand|road|stones?|floor|water)\b)")
                for c in sahneler:
                    c[:] = [re.sub(rf"^(?:A|The)\s+(?:(?:big|small|little|long|flapping|familiar)\s+)?{renk}\s+{giysi}\s+(?=(?:\w+ly\s+)?(?:squeezes|steps|walks|strides|marches|hurries|rushes|races|climbs|pushes|crawls|sneaks|slips|ducks|"
                                   r"comes|appears|emerges|approaches|waits|vanishes|disappears|turns|sprawls|staggers|stumbles|lunges|attacks|charges" + dusen + r")\b)", f"The {kisa[a]} ", x, flags=re.I) if olay_mi(x) else x for x in c]
                olay = " ".join(x for c in sahneler for x in c if olay_mi(x))
            if any(re.search(rf"\b{renk}\s+{giysi}\b", k[1], re.I) for k in kisiler if k[0] != a) or re.search(
                    rf"\b(?:an?|another)\s+(?:[\w-]+\s+)?{giysi}\b|\b(?:takes?\s+off|hangs?|drops?|folds?|throws?|lays?|spreads?|sews?|washes|irons)\b[^.]*\b{giysi}\b", f"{dunya} {olay}", re.I):
                continue
            for c in sahneler:
                c[:] = [re.sub(rf"\bbehind\s+the\s+{renk}\s+{giysi}\b(?!['’-])", f"behind the {kisa[a]}", x, flags=re.I) if olay_mi(x) else x for x in c]
    gorunen: set[str] = set()
    for i, c in enumerate(sahneler):
        var = [m[1].split(",")[0].lower() for x in c if (m := _YAN_TARIFI.match(x))]
        gelen = [a for a in kisa if a in anilanlar(c) and a not in var] or isigiyla(c, var)          # "The father grabs him by the sweater" (fener yapan ustanın oğlu, 1 Ocak): adı yeni konanın tarifi de gelir
        sonra = {m[1].split(",")[0].lower() for x in (sahneler[i + 1] if i + 1 < len(sahneler) else []) if (m := _YAN_TARIFI.match(x))}
        yeniler = [k for k in kisiler if k[0] and kisa[k[0]] and k[0] not in gorunen and (k[0] in var or k[0] in sonra)]
        for n, x in enumerate(c):
            if olay_mi(x) and len(yeniler) == 1 and (m := _ILK_GELEN.match(x)):
                cins, az, cok = _KISI_BASI.get(m[1].lower(), ("", 0, 120))
                if (not cins or cins == yeniler[0][2]) and az <= yeniler[0][3] <= cok and not re.search(rf"\b{re.escape(kisa[yeniler[0][0]])}\b", " ".join(y for y in c[:n] if olay_mi(y)), re.I):
                    c[n] = f"The {kisa[yeniler[0][0]]}{x[m.end():]}"
                    gelen += [yeniler[0][0]] * (yeniler[0][0] not in var)
                    break
        for n, x in enumerate(c):
            if x in ortak or re.match(r"(?:Second|Third)\s+character:|Key object:|Elsewhere\b", x, re.I):
                continue
            parca, yer = [], 0
            for m in _ANAN.finditer(x):
                anilan = re.sub(r"\s+", " ", f"the {m['sifat']}{m['bas']}".lower())
                if anilan in yanlar or not (kim := kimdir(m, x, var)):
                    continue
                ad = kisa[kim[0]] if kim[0].startswith("the ") else adim if not kim[0] and not cogul(bas) else ""
                bas_ = m["bas"].lower()
                # "The old man shakes his head" (yıldız okuyan kılavuz, 1 Ocak): tarifinde cinsi yazmayan kahraman işiyle anılır, yoksa başka bir adam sanılıp kişi sorusu düşer
                kendisi = not kim[0] and cinsiz and re.search(r"old|elderly", m["sifat"], re.I)
                kendisi = kendisi or not kim[0] and kim[3] > 17 and bas_ in ("boy", "girl", "kid", "child", "lad", "lass", "youngster")          # "She points her cane at the boy" (on dokuzundaki ressam, 1 Ocak)
                if not ad or ad.split()[-1].lower() == bas_ and not m["izi"] or not kendisi and not kim[0] and not m["izi"] and not any(_izi_var(z, bas) for z in re.findall(r"[a-z-]+", m["sifat"].lower()) if z not in (
                        "little", "small", "tiny", "big", "tall", "short")) and bas_ in ("man", "woman", "boy", "girl", "child", "kid", "youngster", "teenager", "teen", "lad", "lass"):
                    continue
                parca += [x[yer:m.start()], f"{m['the']} {ad}"]
                yer = m.end()
                if kim[0] and kim[0] not in var and kim[0] not in gelen:
                    gelen.append(kim[0])
            if parca:
                c[n] = "".join(parca) + x[yer:]
        sozu = " ".join(x for x in c if olay_mi(x))          # bot tarifini yazsa da adı geçmeyen o sahnede görünmez
        gorunen |= {*(a for a in var if re.search(rf"\b{re.escape(kisa.get(a) or a)}\b", sozu, re.I)), *gelen}
        for a in gelen:          # "The mustached man rubs his bare hand" (dağcı ve sağlıkçı): tarifi o sahnede yoksa gelir
            if len(var) < 2:
                yer = next(j for j, y in enumerate(c) if y not in ortak and not _YAN_TARIFI.match(y))
                c.insert(yer, f"{'Third' if var else 'Second'} character: {yanlar[a]}")
                var.append(a)
    return " ||| ".join(" ".join(c) for c in sahneler)


def birakilan_esya(metin: str) -> str:
    """"The eagle snatches the kettle by its handle. ||| It lands on the wall and lets go. The woman catches it against her chest" (Hive çarşısı, 2 Ocak): bırakılan da tutulan da önceki sahnede kapılan çaydanlıktır."""
    from otonom_kareler import canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    tarif = next((x for c in sahneler for x in c if x.startswith("Key object:")), "")
    hayvanlar = [a for a, t in yanlar.items() if canli_hayvan(t)]
    if len(hayvanlar) != 1 or not (m := re.match(r"Key object:\s+(the\s+[^,.]+),", tarif)):
        return metin
    ad, bas, hayvan = m[1], m[1].split()[-1], hayvanlar[0]
    for once, c in zip(sahneler, sahneler[1:]):
        if not any(_olay_mi(x, ortak) and re.search(rf"\b(?:snatches|grabs|steals|seizes|carries|takes|lifts|catches|flies\s+(?:off|away)\s+with)\s+(?:away\s+|off\s+)?the\s+(?:[\w-]+\s+)?{re.escape(bas)}\b", x, re.I)
                   and re.search(rf"\b{re.escape(hayvan.split()[-1])}\b", x, re.I) for x in once):
            continue
        n = next((n for n, x in enumerate(c) if _olay_mi(x, ortak)), None)
        if n is None or not (m := re.match(rf"(It|The\s+{re.escape(hayvan[4:])})\b([^.]*?\b(?:lets\s+go|opens\s+its\s+(?:claws|talons|beak|jaws|mouth)))(?=\s*[.,;]|\s+and\b)", c[n], re.I)):
            continue
        c[n] = f"The {hayvan[4:]}{m[2]}{f' of {ad}' if m[2].endswith('go') else ''}{c[n][m.end():]}"
        k = next((k for k in range(n, len(c)) if _olay_mi(c[k], ortak) and re.search(r"\b(?:catches|grabs|hugs|picks|holds|takes|scoops)\s+it\b", c[k][m.end() if k == n else 0:])), None)
        if k is not None:
            c[k] = re.sub(r"\b(catches|grabs|hugs|picks|holds|takes|scoops)\s+it\b", rf"\1 {ad}", c[k], count=1)
        if tarif not in c:
            c.insert(n, tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


def duyulan_ses(metin: str) -> str:
    """"A woman's voice reads names, one after another" (kulübede radyo dinleyen balıkçı, 2 Ocak): okuyan kadın karede değildir, radyodan gelen sestir; kadın çizdirmesin diye kimin sesi olduğu silinir."""
    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = " ".join([sahneler[0][0], *yanlar, *yanlar.values()])
    aygit = m[1].lower() if (m := re.search(r"Key object:\s+the\s+(?:[\w-]+\s+)?(radio|phone|telephone|gramophone|record\s+player|receiver|walkie-talkie|speaker|tape\s+recorder|answering\s+machine|headphones)\b", metin, re.I)) else ""
    for c in sahneler:
        for n, x in enumerate(c):
            if _olay_mi(x, ortak) and (m := re.match(r"An?\s+(?:[\w-]+\s+){0,2}?(man|woman|child|girl|boy|stranger)['’]s\s+voice\s+(reads|counts|announces|says|speaks|sings|calls|whispers|repeats|begins|comes|fills)\b", x, re.I)) and not re.search(
                    rf"\b{m[1]}\b", kisiler if m[1].lower() not in ("man", "woman") else " ".join([*yanlar, *yanlar.values()]), re.I):
                c[n] = f"A voice{f' from the {aygit}' if aygit and not re.search(aygit, x, re.I) else ''} {m[2]}{x[m.end():]}"
            # "Through the hiss comes a woman singing, far away" (radyo tamircisi, 218. tur): dükkâna şarkı söyleyen bir kadın giriyordu
            elif aygit and _olay_mi(x, ortak):
                c[n] = re.sub(r"\b(comes|drifts|floats|rises|crackles)\s+an?\s+(?:(?:old|young|tired|low|soft)\s+)?(?:man|woman|child|girl|boy|choir)\s+(singing|speaking|talking|laughing|reading|counting|calling)\b(?:,\s+far\s+away|\s+in\s+the\s+distance)?", r"\1 faint, faraway \2", x)
    return " ||| ".join(" ".join(c) for c in sahneler)


def oteki_eli(metin: str) -> str:
    """"The painter's hand shakes, and the line runs off. The boy slides his own hand under the old one" (Mısır'da duvar ressamı ve çırağı, 2 Ocak): "the old one" kareye yabancı bir yaşlı sokar; yaşlı ressamın elidir."""
    sahneler, _, ortak = _filmi(metin)
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        sahibi = next((m[1] for n in olay if (m := re.match(r"(The\s+(?:[a-z]+\s+)?[a-z]+)['’]s\s+hands?\b", c[n]))), "")
        for n in olay if sahibi else ():
            c[n] = re.sub(r"\b((?:his|her)\s+(?:own\s+)?(?:small\s+|little\s+)?hand\s+(?:under|over|on|onto|beside|against|around))\s+the\s+(?:old|other|big|small|shaking|trembling|large|rough|older)\s+one\b", rf"\1 the {sahibi[4:]}'s hand", c[n], flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


def boyaya_batan(metin: str) -> str:
    """"The painter dips the boy's thumb in the blue and presses it into the corner" (aynı film, 2 Ocak): batırılan yer boyadır."""
    sahneler, _, ortak = _filmi(metin)
    if not re.search(r"\b(?:paint|paints|painter|painting|palette|ink|dye|dyer|pigments?)\b", metin, re.I):
        return metin
    boya = "dye" if re.search(r"\b(?:dyer|dye|vats?)\b", metin, re.I) and not re.search(r"\bpaint", metin, re.I) else "paint"
    for c in sahneler:
        for n, x in enumerate(c):
            if _olay_mi(x, ortak):
                c[n] = re.sub(r"\b((?:dips|dunks|plunges|presses|sinks|pokes)\s+(?:the|his|her|an?|one)\s+[^.,;]{1,30}?\s(?:in|into)\s+the\s+(?:bright\s+|wet\s+|dark\s+)?(?:red|blue|green|yellow|white|black|gold|orange|purple|brown))(?=\s*(?:[.,;]|$)|\s+(?:and|then|again)\b)",
                              rf"\1 {boya}", x, flags=re.I)
                # "he lands up to his waist in red" (Fas'ta tabakhane, 218. tur): kan değil boyadır
                c[n] = re.sub(r"\b(up\s+to\s+(?:his|her|their|the)\s+(?:waist|knees?|chest|necks?|elbows?|wrists?|chin|ankles)\s+in\s+(?:bright\s+|dark\s+)?(?:red|blue|green|yellow|black|gold|orange|purple|brown))(?=\s*(?:[.,;]|$))", rf"\1 {boya}", c[n], flags=re.I)
                # "He adds petals with two fingers. A drop falls on his bare knee, and he makes a flower out of it" (şemsiye boyacısı, 2 Ocak): düşen boyadır, kandan ya da yağmurdan ayrılmıyordu
                if n and re.search(r"\b(?:brush|paints|petals?|draws|adds)\b", " ".join(y for y in c[:n] if _olay_mi(y, ortak)), re.I):
                    c[n] = re.sub(r"^(A|One)\s+((?:big\s+|small\s+|single\s+|thick\s+)?drop)(?=\s+(?:falls|drips|lands|runs|slides|rolls)\b)", rf"\1 \2 of {boya}", c[n])
    return " ||| ".join(" ".join(c) for c in sahneler)


_KALIPTAN = re.compile(r"^(A|The|One|Another)\s+((?:small|perfect|tiny|little|second|first)\s+)?(flower|star|heart|fish|bird|horse|moon|shell|rabbit|leaf|tile|letter|coin|bear|butterfly|rose|turtle)\s+(falls|drops|slides|slips|pops|comes|jumps)\s+out\b(?!\s+of\b)")
_SPOTU = re.compile(r"\b((?:strikes|hits|taps|hammers|rubs|polishes|touches|sands|presses|fills|covers|scrapes|brushes|heats|knocks\s+on|points\s+at)\s+(?:the|that)\s+(?:same\s+)?(spot|dent|mark|scratch|crack))\b(?!\s+(?:on|in|of|with\s+the\s+x)\b)", re.I)


def isten_cikan(metin: str) -> str:
    """"She presses pink dough into the mold. ||| A flower falls out into her palm" (Japon şekerci), "He strikes the spot with a small hammer" (çelik davul ustası), "The lamb drinks" (biberon),
    "He takes a second spoon" (Meroe'de çeşnici), "The old man spits in his hands and pulls" (zangoç, 2 Ocak): işin yapıldığı ana eşya karede yoktu, hamurdan çiçek gerçek çiçek sanılıyordu."""
    from otonom_kareler import KAMERA, _HAYVAN_ADI, canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    tarif = next((x for c in sahneler for x in c if x.startswith("Key object:")), "")
    ad = m[1] if (m := re.match(r"Key object:\s+the\s+([^,.]+),", tarif)) else ""
    bas = ad.split()[-1].lower() if ad else ""
    dunya = " ".join(x for x in sahneler[0] if x in ortak)
    hayvanlar = [a for a, t in yanlar.items() if canli_hayvan(t)]
    once, hamur, cikan = "", "", ""
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        burada, ekle = bool(ad) and bool(re.search(rf"\b{re.escape(bas)}s?\b", " ".join(c[n] for n in olay), re.I)), False
        for n in olay:
            x, sahnede = c[n], " ".join(c[k] for k in olay if k < n)
            if re.fullmatch(r"molds?|moulds?", bas):          # kalıptan çıkan çiçek hamurdandır
                if y := re.search(r"\b((?:(?:pink|red|white|green|yellow|blue|brown|dark|wet|soft|hot|melted)\s+)?)(dough|clay|wax|chocolate|plaster|sugar|soap|bronze|silver|gold|lead)\b", x, re.I):
                    hamur = hamur or f"{y[1].strip().lower()} {y[2].lower()}".strip()
                if hamur and (y := _KALIPTAN.match(x)):
                    x, cikan, ekle = f"{y[1]} {y[2] or ''}{hamur} {y[3]} {y[4]} out of the {ad}{x[y.end():]}", y[3], True
                elif cikan:
                    x = re.sub(rf"\b(the)\s+{cikan}\b(?!['’-])", rf"\1 {hamur} {cikan}", x, flags=re.I)
                    if n == olay[0]:          # "She sets it on a leaf next to eleven others": yaprağa konan kalıp değil çiçektir
                        x = re.sub(r"^((?:He|She)\s+(?:\w+ly\s+)?(?:sets|puts|lays|places|lifts|holds|turns|slides|carries|dusts|wraps|shows))\s+it\b", rf"\1 the {hamur} {cikan}", x)
                    x = re.sub(r"^(One|A|The)\s+(petal|wing|fin|leaf|corner|ear|tail|point)(?=\s+(?:is|breaks|tears|bends|cracks|falls|comes)\b)", rf"\1 {hamur} \2", x)
            if ad and not burada and not ekle:
                if (y := _SPOTU.search(x)) and re.search(rf"\b(?:an?|one|another)\s+(?:[a-z]+\s+)?{y[2]}\b", f"{once} {sahnede}", re.I):
                    x, ekle = f"{x[:y.end(1)]} {'in' if y[2].lower() in ('dent', 'crack') else 'on'} the {ad}{x[y.end(1):]}", True
                elif re.fullmatch(r"drum|handpan|xylophone|marimba|tambourine|gong|glockenspiel|vibraphone", bas) and not re.search(r"\b(?:piano|guitar|violin|flute)\b", x, re.I) and (
                        y := re.search(r"\bplays\s+(?:the\s+same|an?|one|two|three|four|five|the)\s+(?:[a-z]+\s+){0,2}?(?:notes?|rhythm|beat|scale|melody|song|tune|chords?)\b(?!\s+on\b)", x, re.I)):
                    x, ekle = f"{x[:y.end()]} on the {ad}{x[y.end():]}", True
                elif re.fullmatch(r"bottle|bowl|bucket|dish|trough", bas) and not re.search(r"\bit\b", sahnede) and (y := re.match(r"(?:The|A)\s+(?:[a-z]+\s+)?([a-z]+)\s+(?:\w+ly\s+)?(?:drinks|sucks|suckles)(?=\s*[,.]|\s+(?:and|while|until)\b)", x)) and y[1] in _HAYVAN_ADI | {"baby", "newborn"}:
                    x, ekle = f"{x[:y.end()]} from the {ad}{x[y.end():]}", True
                elif re.fullmatch(r"bowl|pot|pan|cauldron|plate|jar|dish", bas) and (y := re.search(r"\b(takes|eats|tries|has)\s+(another|an?\s+(?:second|third|last|big|tiny|small))\s+(?:spoon|spoonful)\b(?!\s+(?:of|from)\b)", x, re.I)):
                    x, ekle = f"{x[:y.start()]}{y[1]} {y[2]} spoonful from the {ad}{x[y.end():]}", True
            if ekle and ad and bas in ("bowl", "pot", "pan", "cauldron", "plate", "jar", "dish") and x == c[n]:
                x = re.sub(r"\b(pulls|takes|snatches|pushes|grabs|slides|yanks)\s+it\s+(?=away\b|back\b)", rf"\1 the {ad} ", x, count=1, flags=re.I)
            # "The boat stops against a fallen apple, its paper growing soft. He lifts it out with both palms" (kâğıt gemi, 2 Ocak): kaldırılan elma değil gemidir
            if bas and n and re.match(rf"The\s+(?:[a-z]+\s+){{0,2}}?{re.escape(bas)}\s+(?:\w+ly\s+)?(?:stops|drifts|floats|sinks|lands|falls|rolls|lies|sits|rests|slides|wobbles|bobs|settles|catches|hangs|slips|tumbles|spins)\b", c[n - 1], re.I):
                x = re.sub(r"^((?:He|She)\s+(?:\w+ly\s+)?(?:lifts|picks|takes|scoops|pulls|grabs|catches|snatches|fishes|dries|turns))\s+it\b(?!['’-])", rf"\1 the {ad}", x, count=1)
            # "The donkey bolts up the steps ... as the boy clings to its mane" (taş kasaba, 2 Ocak): çocuk sırtındadır, yanında koşmuyor
            if re.search(r"\b(?:donkey|horse|pony|mule|camel|elephant|stallion|mare|foal|stag|ox|dragon|zebra|unicorn|bear|lion|wolf)\s+(?:\w+ly\s+)?(?:bolts|gallops|races|runs|charges|leaps|climbs|dashes|rears|trots|thunders|sprints|flies|swoops)\b", x, re.I):
                x = re.sub(r"\b((?:as|while|and|with)\s+(?:the\s+(?:[a-z]+\s+)?[a-z]+|he|she))\s+(?:clings|holds\s+on|hangs\s+on)\s+(tight(?:ly)?\s+)?to\s+its\s+(mane|neck)\b", r"\1 rides on its back and clings \2to its \3", x, count=1, flags=re.I)
            # "He spits in his hands and pulls. The orphan hangs on the same rope" (zangoç): çekilen çanın ipidir
            if bas == "bell" and re.search(r"\bropes?\b", dunya, re.I):
                x = re.sub(r"\b(pulls)(?=\s*[.,])", r"\1 the bell rope", x, count=1)
            # "He cuts the neck with wet scissors", "a blue bubble grows at the other end" (camcı, 2 Ocak): kesilen boyun değil camdır
            if re.search(r"\bglass\s*blow(?:er|ing)\b|\bglowing\s+glass\b", metin, re.I):
                x = re.sub(r"\b(cuts|snips|trims|breaks)\s+the\s+neck\b(?!\s+of\b)", r"\1 the hot glass neck", x, flags=re.I)
                x = re.sub(r"\b(an?\s+(?:(?:blue|green|red|small|round|glowing|orange)\s+)?)bubble\b(?!\s+of\b)", r"\1glass bubble", x, flags=re.I)
            # "The cat drops the ring. The uncle kisses it on the head" (Kapalıçarşı, 2 Ocak): öpülen yüzük değil kedidir
            if len(hayvanlar) == 1 and re.search(rf"\b{re.escape(hayvanlar[0].split()[-1])}\b", sahnede, re.I):
                x = re.sub(r"\b(kisses|pats|strokes|scratches|taps|tickles)\s+it(?=\s+(?:on|behind|under|between)\s+(?:the|its)\s+(?:head|nose|back|ears?|belly|forehead|chin|neck)\b)", lambda y: f"{y[1]} {hayvanlar[0]}", x, count=1, flags=re.I)
            c[n] = x
        if ekle and tarif not in c and olay:
            c.insert(olay[0], tarif)
        once = " ".join(x for x in c if _olay_mi(x, ortak))
    return " ||| ".join(" ".join(c) for c in sahneler)


def oymanin_basi(metin: str) -> str:
    """"a long wooden ship with a carved dragon head. ... She stands in front with one hand on the dragon's neck" (Viking gemisi, 2 Ocak): canlı ejderha değil, geminin başındaki oymadır.
    "She sits inside" (aynı gemi), "She ties knot after knot" (ağ onaran nine): ana eşyanın içi ve düğümü de adıyla yazılır."""
    from otonom_kareler import _HAYVAN_ADI, _YARATIKLAR, canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    tarif = next((x for c in sahneler for x in c if x.startswith("Key object:")), "")
    if not (ad := re.match(r"Key object:\s+the\s+([^,.]+),", tarif)):
        return metin
    bas = ad[1].split()[-1].lower()
    m = re.search(r"\bwith\s+an?\s+(?:[a-z]+\s+)?(carved|painted|golden|gilded|wooden|stone|iron|bronze|brass|silver)\s+([a-z]+)(\s+head)?\b(?!\s+(?:handle|lid|legs?|wheels?|box))", tarif, re.I)
    oyma = m if m and m[2].lower() in _HAYVAN_ADI | _YARATIKLAR and not re.search(rf"\b{m[2]}s?\b", f"{' '.join(yanlar.values())} {' '.join(x for x in sahneler[0] if x in ortak and x != tarif)}", re.I) else None
    # "a carved wooden dragon figurehead ... smears red paint along the dragon's tongue" (Viking tersanesi, 245. tur): canlı ejderha çiziliyordu, eşya da sahnede hiç anılmıyordu
    sekli = re.search(rf"\b([a-z]+)\s+{re.escape(bas)}\b", tarif.split(",", 1)[1], re.I) if re.fullmatch(r"figurehead|statue|statuette|figurine|carving|sculpture|weathervane|brooch|puppet|kite|mask|lantern|toy", bas) else None
    if sekli and (sekli[1].lower() not in _HAYVAN_ADI | _YARATIKLAR or re.search(rf"\b{sekli[1]}s?\b", f"{' '.join(yanlar.values())} {' '.join(x for x in sahneler[0] if x in ortak and x != tarif)}", re.I)):
        sekli = None
    for c in sahneler:
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak):
                continue
            if sekli:
                sekil = f"{sekli[1].lower()} {bas}"
                x = re.sub(rf"\b(the)\s+{sekli[1]}['’]s\s+([a-z]+)\b", lambda y: f"{y[1]} {sekil}" if y[2].lower() == "head" else f"{y[1]} {sekil}'s shadow" if y[2].lower() == "shadow" else f"{y[1]} {y[2]} of the {sekil}", x, flags=re.I)
                x = re.sub(rf"\b(the)\s+{sekli[1]}\b(?!\s+(?:head|{bas})\b|['’-])", rf"\1 {sekil}", x, flags=re.I)
                # "The longship slides into the water, the dragon's head rising against the clouds": baş gemiye bağlı değildi, kızın arkasında havada asılı çizildi (Viking tersanesi, 247. tur)
                if bas == "figurehead" and not re.search(r"\b(?:bow|prow|stern|stem)\b", x, re.I):
                    x = re.sub(rf"(\b(?:long|war)?(?:ship|boat|galley)\b[^.]*?,\s+(?:and\s+|with\s+)?the\s+{sekil})(?=\s+(?:rising|rises|gleaming|gleams|shining|shines|towering|towers|looking|looks|staring|stares|nodding|nods|dripping|drips)\b)", r"\1 fixed high on its bow", x, count=1, flags=re.I)
            if oyma:
                parca = f"{oyma[1]} {oyma[2]}{oyma[3] or ''}".lower()
                x = re.sub(rf"\bthe\s+{oyma[2]}['’]s\s+([a-z]+)\b", lambda y: f"{'The' if y[0][0] == 'T' else 'the'} {parca}" if y[1].lower() == "head" and oyma[3] else f"{'The' if y[0][0] == 'T' else 'the'} {y[1]} of the {parca}", x, flags=re.I)
                x = re.sub(rf"\b(the)\s+{oyma[2]}\b(?!\s+head\b|['’-])", rf"\1 {parca}", x, flags=re.I)
            if re.fullmatch(r"ship|boat|canoe|rowboat|longship|barrel|crate|chest|cabin|carriage|basket|cart|wagon|wardrobe|balloon|tent|bathtub|trunk", bas):
                x = re.sub(r"\b((?:sits|crouches|climbs|hides|sleeps|lies|waits|kneels|curls\s+up)\s+(?:\w+ly\s+)?inside)(?=\s*[.,;]|\s+(?:and|while|with)\b)", rf"\1 the {ad[1]}", x, count=1, flags=re.I)
            # "They push. It slides over the logs" (aynı gemi): itilen de adıyla yazılır
            if n + 1 < len(c) and re.match(r"It\s+(?:\w+ly\s+)?(?:slides|moves|rolls|gives|tips|rises|creaks|groans|does\s+not|will\s+not|starts)\b", c[n + 1]) and not any(canli_hayvan(y) for y in yanlar.values()):
                x = re.sub(r"^((?:They|He|She|The\s+[\w-]+)\s+(?:all\s+)?(?:push|pull|heave|lift|drag)(?:e?s)?)(?=(?:\s+together|\s+again|\s+hard)?\.$)", rf"\1 the {ad[1]}", x)
            if re.fullmatch(r"net|hammock|carpet|rug|rope|quipu|shawl|blanket", bas):
                x = re.sub(r"\b(knot\s+after\s+knot)\b(?!\s+(?:in|into|on|of|along)\b)", rf"\1 in the {ad[1]}", x, count=1, flags=re.I)
            if x != c[n]:
                c[n] = x
                if tarif not in c and re.search(rf"\bthe\s+(?:{sekli[1] if sekli else '(?!)'}\s+)?{re.escape(ad[1])}\b", x, re.I):
                    c.insert(next(j for j, y in enumerate(c) if _olay_mi(y, ortak)), tarif)
                    break
    return " ||| ".join(" ".join(c) for c in sahneler)


def basta_anilan(metin: str) -> str:
    """"He squeezes it slowly over the bucket" (filmin ilk cümlesi, sünger avcısı, 2 Ocak): öncesinde hiçbir şey anılmadan "it" denen, filmin ana eşyasıdır; sünger ilk karede yoktu."""
    sahneler, yanlar, ortak = _filmi(metin)
    tarif = next((x for c in sahneler for x in c if x.startswith("Key object:")), "")
    n = next((n for n, x in enumerate(sahneler[0]) if _olay_mi(x, ortak)), None)
    if n is None or len(sahneler) < 2 or not (ad := re.match(r"Key object:\s+(the\s+[^,.]+),", tarif)):
        return metin
    c = sahneler[0]
    bas = ad[1].split()[-1]
    if re.search(rf"\b{re.escape(bas)}\b", " ".join(x for x in c if _olay_mi(x, ortak)), re.I) or re.search(r"[^su]s$", bas) or not (
            m := re.match(r"(?:He|She|The\s+(?:man|woman|boy|girl))\s+(?:\w+ly\s+)?[a-z]+(?:s|es)\s+(it)\b(?!\s+(?:is|was|has|hurts|rains|seems|snows)\b)", c[n])):
        return metin
    c[n] = f"{c[n][:m.start(1)]}{ad[1]}{c[n][m.end(1):]}"
    if tarif not in c:
        c.insert(n, tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_RESIM_ISI = re.compile(r"\b(?:miniature|painter|painting|paints?|illustrator|calligrapher|brush(?:es)?|engraver|fresco|ceramicist|tile\s+maker)\b", re.I)


def boyanan_figur(metin: str) -> str:
    """"A horseman appears under the tip, no bigger than a grain of rice. ||| The riders begin to gallop over the wall" (devekuşu yumurtasına minyatür yapan kadın, 2 Ocak): atlı fırçanın ucunda beliren resimdir,
    duvarda koşan da gölgesidir; kareye gerçek bir atlı çiziliyordu."""
    from otonom_denetci import _insan
    from otonom_kareler import canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    if not _RESIM_ISI.search(metin):
        return metin
    tarif = next((x for c in sahneler for x in c if x.startswith("Key object:")), "")
    ad = m[1] if (m := re.match(r"Key object:\s+(the\s+[^,.]+),", tarif)) and not re.search(r"(?:brush|pen|quill|pencil|paints?|palette|paper)$", m[1]) else ""
    boyandi = False
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        hepsi = " ".join(c[n] for n in olay)
        for n in list(olay):
            m = re.match(r"(An?|The\s+first)\s+(?:(?:tiny|small|little)\s+)?((?:[a-z]+\s+)?[a-z]+)\s+(appears|emerges|grows|rises|takes\s+shape|comes\s+to\s+life)\s+(under|from|beneath|at|below)\s+(the\s+(?:tip|brush|nib|pen|pencil|quill|needle)(?:\s+of\s+the\s+[a-z]+)?)\b", c[n])
            if m and (_insan(f"The {m[2]}.") or canli_hayvan(f"a {m[2]}")) and "painted" not in m[2]:
                burada = bool(ad) and not re.search(rf"\b{re.escape(ad.split()[-1])}\b", hepsi, re.I)
                c[n] = f"A tiny painted {m[2]} {m[3]}{f' on {ad}' if ad else ''} {m[4]} {m[5]}{c[n][m.end():]}"
                boyandi = True
                if burada and tarif not in c:
                    c.insert(olay[0], tarif)
                    break
        if boyandi or re.search(r"\b(?:painted|drawn|engraved)\s+(?:horsem[ae]n|riders?|figures?|dancers?|soldiers?|birds?|horses?)\b", metin, re.I):
            if re.search(r"\b(?:candle|lamp|lantern|light|flame)\b", hepsi, re.I):
                for n, x in enumerate(c):
                    if _olay_mi(x, ortak):
                        c[n] = re.sub(r"^The\s+(riders|horsemen|horses|dancers|soldiers|birds|figures|hunters|deer|lions)\s+(?=(?:begin\s+to\s+|start\s+to\s+)?(?:gallop|dance|run|fly|march|move|walk|ride|ripple|race)\b[^.]*\b(?:wall|walls|ceiling|floor|screen)\b)", r"The shadows of the painted \1 ", x)
    return " ||| ".join(" ".join(c) for c in sahneler)


# İki elle yapılan iş, -ing hâli -> geniş zamanı: bir eliyle tutup öbürüyle yapılamaz
_IKI_ELLI = {"tightening": "tightens", "tying": "ties", "knotting": "knots", "threading": "threads", "stitching": "stitches", "sewing": "sews", "weaving": "weaves", "loosening": "loosens", "winding": "winds",
             "wrapping": "wraps", "fastening": "fastens", "lacing": "laces", "buttoning": "buttons", "unbuttoning": "unbuttons", "screwing": "screws", "unscrewing": "unscrews", "untying": "unties",
             "untangling": "untangles", "braiding": "braids", "gluing": "glues", "untwisting": "untwists", "unlacing": "unlaces"}
_KALDIRIP_ISLER = re.compile(r"^(?P<o>He|She)\s+(?:\w+ly\s+)?(?:lifts|raises|holds|picks|cradles|clutches|cups|balances|grips|takes|steadies)\s+(?:up\s+)?(?P<ne>(?:the|his|her)\s+(?:(?!(?:to|in|on|with|against|of|and|by|between|up|off|from)\b)[\w'’-]+\s+){0,3}?"
                             r"(?:(?!(?:to|in|on|with|against|of|and|by|between|up|off|from)\b)[\w'’-]+))(?:\s+(?:up|off|from)(?P<ana>\s+the\s+(?:[\w-]+\s+){0,2}?[\w-]+)?)?(?:\s+(?:with|in)\s+(?:both|one|his|her)\s+hands?)?,\s+"
                             rf"(?:(?:his|her|with|careful|trembling|shaking|steady|patient|nimble|quick|swollen|old|small|thin|stiff|numb|cold|rough|both)\s+){{0,3}}(?:fingers|hands|thumbs|fingertips)\s+(?:\w+ly\s+)?(?P<is>{'|'.join(_IKI_ELLI)})"
                             r"\s+(?P<neyi>[^,.;]+)", re.I)
_USTU = re.compile(r"\b(?:an?|the)\s+((?:(?!(?:an?|the|with|and|on|of|in|at|by|above|under)\b)[\w-]+\s+){0,3}?(?:workbench|worktable|bench|table|desk|counter|stool|crate|barrel|stump|trunk|boulder|flat\s+rock))\b(?!['’])", re.I)


def iki_elli_is(metin: str) -> str:
    """"He lifts the basket, trembling fingers tightening the final knot" (sepet ören adam, 2 Ocak yayını): düğüm iki el ister, sepeti kaldıran el üçüncü oluyordu. "one hand ... the other", "exactly two hands",
    "his left hand ... his right hand" yazımları da üç el verdi (6 çizimin 6'sı); eşya bankın üstünde dururken iki elle bağlanınca iki el çizildi."""
    sahneler, _, ortak = _filmi(metin)
    dunya = " ".join(x for x in sahneler[0][1:] if x in ortak and not re.match(r"(?:Key object|(?:Second|Third)\s+character):", x))
    yer = m[1].lower() if (m := _USTU.search(dunya)) else ""
    for c in sahneler:
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak) or not (m := _KALDIRIP_ISLER.match(x)) or re.search(r"\b(?:lap|knees?|table|bench|workbench|desk|counter)\b", x, re.I):
                continue
            onun, ana = ("his", "her")[m["o"] == "She"], (m["ana"] or "").strip()
            esya = ana or re.sub(r"^(?:his|her)\b", "the", m["ne"])
            neyi = m["neyi"] if re.search(r"\b(?:of|on|around|through)\b", m["neyi"]) else f"{m['neyi']} on {m['ne']}{f' of {ana}' if ana else ''}"
            c[n] = f"{m['o']} {_IKI_ELLI[m['is'].lower()]} {neyi} with the fingers of both hands, {esya} resting {f'on the {yer}' if yer else f'in {onun} lap'}{x[m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_DALA_BAGLAR = re.compile(r"^(?P<o>He|She)\s+(?:(?P<once>smiles|nods|laughs|grins|sighs|exhales|kneels|stands)(?:\s+\w+ly)?,?\s+(?:and\s+)?)?(?:then\s+)?(?:\w+ly\s+)?(?:secures|ties|fastens|attaches|knots|lashes|binds|straps)\s+(?P<ne>(?:the|his|her)\s+"
                          r"(?:[\w-]+\s+){0,2}?(?P<ad>basket|bucket|pail|lantern|lamp|cage|birdcage|birdhouse|feeder|bell|swing))\s+(?:to|on|onto|from|around)\s+(?P<neye>(?:an?|the)\s+(?:[\w-]+\s+){0,3}?(?:branch|bough|limb|beam|rafter|hook))\b(?P<kalan>[^.!?]*)[.!]$", re.I)
_ICINE_KOYAR = re.compile(r"^(?:He|She)\s+(?:\w+ly\s+)?(?:places|sets|lowers|lays|settles|tucks|puts|nestles|slides|eases)\s+(?P<ne>the\s+(?:[\w-]+\s+){0,2}?[\w-]+)\s+(?:back\s+)?(?:in|into|inside)\s+(?P<kap>(?:the|his|her)\s+(?:[\w-]+\s+){0,2}?[\w-]+)(?=,\s+its\b|[.!])", re.I)


_DALDA_DURUR = re.compile(r"^(?P<ne>The\s+(?:[\w-]+\s+){0,2}?(?P<ad>basket|bucket|pail|cage|birdcage|birdhouse|feeder|swing))\s+(?:is|hangs)\s+already\s+(?:tied|secured|fastened|attached)\s+(?:to|on|onto|from|around)\s+"
                          r"(?P<neye>(?:an?|the)\s+(?:[\w-]+\s+){0,3}?(?:branch|bough|limb|beam|rafter))\b(?P<kalan>[^.!?]*)[.!]$", re.I)


def dala_baglanan(metin: str) -> str:
    """"He smiles, then secures the basket to a sturdy branch, the rope tight against the rough bark" (sepet ören adam, 2 Ocak yayını): ip hiçbir yere bağlı değildi, kulp kuşun içinden geçiyordu.
    Bağlarken üç el çiziliyor; sepet bağlanmış, ipten düz sarkarken ve eller altında dururken iki el ve düğüm doğru çıktı (4 çizimin 3'ü)."""
    from otonom_kareler import canli_hayvan

    sahneler, _, ortak = _filmi(metin)
    for c in sahneler:
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak) or not (m := _DALA_BAGLAR.match(x) or _DALDA_DURUR.match(x)):
                continue
            ne = m["ne"]
            ip = "a rope tied to its arched handle" if m["ad"].lower() in ("basket", "bucket", "pail") else "its rope"
            kalan = "" if re.search(r"\b(?:ropes?|knots?|cord|string|twine|secured?|tight|firm(?:ly)?|hands?|fingers|sway\w*)\b", m["kalan"], re.I) else m["kalan"]
            if "o" not in m.re.groupindex:          # botun yazdığı "The basket is already tied to a sturdy branch" (Senaryo, 74. paket): eller yalnız içine koyan kişinindir
                koyan = next((z[0][:3].strip().lower() for y in c[:n] if _olay_mi(y, ortak) and (z := _ICINE_KOYAR.match(y)) and z["kap"].split()[-1].lower() == m["ad"].lower()), "")
                elleri = {"he": ", his open hands just below it", "she": ", her open hands just below it"}.get(koyan, "")
                c[n] = f"{ne} hangs straight down from {m['neye']} above by {ip}{elleri}{kalan}."
            else:
                c[n] = f"{m['o']} {m['once'].lower()}, {ne}" if m["once"] else f"{m['o']} lets go of {ne}, now"
                c[n] += f" hanging straight down from {m['neye']} above by {ip}, {'her' if m['o'] == 'She' else 'his'} open hands just below it{kalan}."
            for k, y in enumerate(c[:n]):
                if _olay_mi(y, ortak) and (z := _ICINE_KOYAR.match(y)) and z["kap"].split()[-1].lower() == m["ad"].lower():
                    konan = f"T{z['ne'][1:]}"
                    c[k] = f"{konan} {'sit' if canli_hayvan(f'the {konan}, a {konan[4:]}.') else 'lie'}{'' if re.search(r'[^s]s$', konan) else 's'} low inside {z['kap']}{y[z.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_KUTUNUN_DISI = re.compile(r"\b(?P<art>an?|the|one|another|each|every|its)\s+(?P<sif>(?:(?!(?:gear|wheel|cog|saw|of|in|his|her|front|white|gold)\b)[\w-]+\s+){0,2}?)(?P<ne>tooth|teeth)\b(?!\s+of\b|['’-])", re.I)
_KUTUNUN_TARAGI = re.compile(r"\b(the\s+(?:(?:brass|steel|metal|silver|tiny|little|silent|spinning|pinned|old)\s+){0,2}(?:comb|cylinder))\b(?!\s+(?:of|inside|in|through|from|against)\b|['’-])", re.I)


def muzik_kutusunun_disi(metin: str) -> str:
    """"With tweezers he bends a crooked tooth back into line" (müzik kutusu onarımcısı, 209. tur): diş insanın dişi, "the brass comb" saç tarağı diye çiziliyor, kutu o sahnede hiç anılmıyordu."""
    sahneler, _, ortak = _filmi(metin)
    tarif = next((x for c in sahneler for x in c if re.match(r"Key object:\s+the\s+(?:[\w-]+\s+)?music(?:al)?\s+box,", x)), "")
    if not tarif:
        return metin
    ad = re.match(r"Key object:\s+the\s+([^,]+),", tarif)[1]
    for c in sahneler:
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak) or not re.search(r"\b(?:tooth|teeth|comb|cylinder)\b", x, re.I):
                continue
            yeni = _KUTUNUN_DISI.sub(lambda m: f"{m['art']} {m['sif']}steel tine{'s' * (m['ne'].lower() == 'teeth')}", x)
            yeni = re.sub(r"\b([Aa])n(?=\s+steel\b)", r"\1", yeni)
            if not re.search(rf"\b{re.escape(ad)}\b", " ".join(y for y in c[:n + 1] if _olay_mi(y, ortak)), re.I) or ad not in yeni and _KUTUNUN_TARAGI.search(yeni):
                yeni = re.sub(r"\b(steel tines?)\b", rf"\1 of the {ad}", yeni, count=1) if yeni != x and ad not in yeni else _KUTUNUN_TARAGI.sub(rf"\1 inside the {ad}", yeni, count=1)
            c[n] = yeni
        if re.search(rf"\b{re.escape(ad)}\b", " ".join(y for y in c if _olay_mi(y, ortak)), re.I) and tarif not in c:
            c.insert(next(j for j, y in enumerate(c) if _olay_mi(y, ortak)), tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_MALZEMESI = (r"goatskin|calfskin|sheepskin|deerskin|parchment|vellum|papyrus|leather|silk|satin|velvet|linen|canvas|wool|bronze|copper|brass|iron|silver|gold|ebony|ivory|porcelain|ceramic|marble|jade|crystal|wicker|oak|walnut|"
              r"mahogany|rosewood|bamboo|pine|cedar|maple|beech|birch|teak|spruce|willow|olive\s+wood|driftwood|tin|pewter|granite|slate|obsidian|amber|felt|burlap|cardboard|salt(?=\s+(?:slabs?|blocks?|pillars?|bricks?)\b)|ice(?=\s+(?:slabs?|blocks?|sculpture|swan|statue)\b)")          # kil yok: çarktaki kil daha kap değildir
_MALZEME_ISI = (r"flash(?:es)?|snaps|darkens|gleams|glints|shines|glitters|creaks|tears|splits|cracks|rips|ripples|flaps|billows|trembles|shudders|burns|glows|sways|rustles|crackles|stretches|gives|rings|hums|sings|slips|falls|"
                r"catches|feels|bends|melts|softens|rattles|whistles|quivers|vibrates|warms|cools|smokes|unrolls|unfolds|opens")


def _tek_ana_esya(sahneler: list[list[str]]) -> tuple[str, str]:
    """Filmin tek ana eşyasının tarifi ve adı; yoksa ya da iki ayrı tarif varsa boş."""
    tarifler = {x for c in sahneler for x in c if x.startswith("Key object:")}
    if len(tarifler) != 1 or not (m := re.match(r"Key object:\s+the\s+([^,]+),", tarif := tarifler.pop())):
        return "", ""
    return tarif, m[1].strip()


_KIPIRDAYAN_YIGIN = re.compile(r"\b(an?|the)\s+((?:small|dark|black|shivering|trembling|wet|oily|muddy|snowy|little|grey|gray)\s+)?(lump|bundle|heap|clump|ball)(\s+of\s+((?:(?:black|thick|wet|sticky|dark)\s+)?(?:oil|tar|mud|snow|ash|soot|seaweed|leaves|feathers)))?\b", re.I)


def kipirdayan_yigin(metin: str) -> str:
    """"She kneels beside a lump of black oil ... The lump opens one red eye. ||| The bird stabs at her cheek. ||| The penguin looks back" (petrollü kumsal, 216. tur): gözünü açan topak değil penguendir;
    ne olduğu son sahnede yazıyordu, ilk karede gözlü bir yağ topağı çiziliyordu."""
    from otonom_kareler import _HAYVAN_ADI

    sahneler, yanlar, ortak = _filmi(metin)
    for s, c in enumerate(sahneler):
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        acan = next((m for n in olay if (m := re.match(r"(?:The|One)\s+(?:[a-z]+\s+)?(lump|bundle|heap|clump|ball)\s+(?:\w+ly\s+)?(?:opens\s+(?:one|an|its|two)\s+(?:[a-z]+\s+)?eyes?|blinks|sneezes|lifts\s+its\s+head|whimpers|squeaks|mews|breathes)\b", c[n], re.I))), None)
        if not acan:
            continue
        sonrasi = " ".join(x for d in sahneler[s:] for x in d if _olay_mi(x, ortak))
        genel = {"bird", "animal", "creature", "chick", "cub", "pup"}
        adlar = [w for m in re.finditer(r"\b(?:the|a)\s+([a-z]+)(?=(?:\s+([a-z]+))?)", sonrasi.lower()) for w in m.groups() if w and (w in _HAYVAN_ADI or w in genel)]
        if not adlar or any(re.search(rf"\b{re.escape(w)}\b", " ".join([*ortak, *map(str, yanlar)]), re.I) for w in adlar):
            continue
        ad = next((w for w in adlar if w not in genel), adlar[0])
        for d in sahneler[s:]:
            for n in [n for n, x in enumerate(d) if _olay_mi(x, ortak)]:
                def yaz(m: re.Match[str]) -> str:
                    if m[3].lower() != acan[1].lower():
                        return m[0]
                    belirli = m[1].lower() == "the"
                    tekil = f"{'the' if belirli else 'an' if ad[0] in 'aeiou' else 'a'} {ad}{f' covered in {m[5]}' if m[5] else ''}"
                    return tekil[0].upper() + tekil[1:] if m[1][0].isupper() else tekil
                d[n] = _KIPIRDAYAN_YIGIN.sub(yaz, d[n])
                if ad not in genel:
                    d[n] = re.sub(r"\b([Tt])he\s+(?:bird|animal|creature)\b", rf"\1he {ad}", d[n])
    return " ||| ".join(" ".join(c) for c in sahneler)


def testerenin_disi(metin: str) -> str:
    """"The merchant draws a saw ... lays his hand flat in front of the teeth" (tuz kervanı, 216. tur): diş testerenindir; "grabs a hind leg" bir önceki cümledeki keçinin bacağıdır."""
    from otonom_kareler import _HAYVAN_ADI

    sahneler, _, ortak = _filmi(metin)
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        for onceki, n in zip(olay, olay[1:]):
            if (y := re.search(r"\b(?:an?|the|his|her)\s+(?:[\w-]+\s+)?(saw|comb|rake|zipper)\b", c[onceki], re.I)):
                c[n] = re.sub(r"\b(in\s+front\s+of|between|under|over|along|against|from|across|on)\s+the\s+((?:sharp|iron|steel|metal|rusty)\s+)?teeth\b(?!\s+of\b)", lambda m: f"{m[1]} the {m[2] or ''}teeth of the {y[1].lower()}", c[n], count=1, flags=re.I)
        for i, n in enumerate(olay[1:], 1):
            if (m := re.search(r"\b(grabs|catches|seizes|holds|clutches)\s+(?:an?|one|the)\s+(hind\s+leg|front\s+leg|back\s+leg|wing|tail|horn|hoof|paw)\b(?!\s+of\b)", c[n], re.I)):
                oncesi = " ".join(c[z] for z in olay[max(0, i - 3):i])
                hayvanlar = {w for m in re.finditer(r"\bthe\s+([a-z]+)(?=(?:\s+([a-z]+))?)", oncesi.lower()) for w in m.groups() if w in _HAYVAN_ADI}
                if len(hayvanlar) == 1:
                    c[n] = f"{c[n][:m.start()]}{m[1]} the {hayvanlar.pop()}'s {m[2]}{c[n][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def esyanin_devami(metin: str) -> str:
    """Bir önceki cümlede ya da sahnede ne olduğu yazılan ana eşya "it", "the bundle", "the red hand" diye sürünce adını alır (218. tur uydurma filmler, 2 Ocak): "the ring slides off his wet finger. It sinks" (yanında keçi varken),
    "He drags off his shirt and wraps it around the stem. ||| the bundle in his lap" (orkide), "She steps in with one boot. ||| It bumps against the fence and tips her into the mud" (ters şemsiye), "the snow from the red hand" (üstüne el boyanmış davul)."""
    sahneler, yanlar, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    if not ad:
        return metin
    bas, once = re.escape(ad.split()[-1]), ""
    boyali = re.search(r"\bpainted\s+((?:[a-z]+\s+){0,2}?(hand|eye|face|heart|star|sun|moon|bird|fish|snake|wolf|bear|horse|lion|eagle|dragon|skull|flower|rose|spiral|cross))\b(?=\s*(?:[.,]|$)|\s+(?:on|in|and)\b)", tarif, re.I)
    boyali = boyali if boyali and not re.search(rf"\b{boyali[2]}s?\b", " ".join([*(x for x in ortak if x != tarif), *yanlar.values()]), re.I) and (len(boyali[1].split()) > 1 or boyali[2].lower() not in ("hand", "eye", "face", "heart")) else None
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        anilir = lambda: re.search(rf"\b{bas}\b", " ".join(c[n] for n in olay), re.I)  # noqa: E731
        degisti = False
        for a, n in zip(olay, olay[1:]):
            if re.match(r"It\s+(?:\w+ly\s+)?(?:sinks|vanishes|disappears|clinks|rolls|bounces|tumbles)\b", c[n]) and re.search(rf"\bthe\s+{re.escape(ad)}\s+(?:\w+ly\s+)?(?:slides|slips|falls|drops|flies|rolls|jumps|tumbles|pops|plops)\b[^,;]*$", c[a], re.I):
                c[n] = f"The {ad}{c[n][2:]}"
        if olay and once and not anilir():
            if re.search(rf"\bwraps\s+(?:it|(?:his|her|the)\s+(?:[a-z]+\s+)?[a-z]+)\s+(?:around|over)\s+the\s+(?:{bas}|stem|pot|roots|leaves|petals|plant|handle|blade|frame|strings|wings?)\b|\bwraps\s+the\s+(?:[a-z]+\s+)?{bas}\s+in\b", once, re.I):
                for n in olay:
                    if (m := re.search(r"\b(the|his|her)\s+(?:small\s+|little\s+)?bundle\b(?!\s+of\b)", c[n], re.I)):
                        c[n], degisti = f"{c[n][:m.start()]}{m[1]} wrapped {ad}{c[n][m.end():]}", True
                        break
            if re.search(rf"\b(?:{bas}|it)\b[^|]*\b(?:steps|climbs|gets|jumps|sits\s+down)\s+(?:in|into\s+it|inside)\b(?!\s+(?:the|an?|his|her|front|circles?)\b)", once, re.I) and not any(re.search(r"\b(?:dog|cat|horse|goat|bear|wolf|bird|seal|donkey)\b", y, re.I) for y in yanlar.values()) and (
                    m := re.match(r"It(?=\s+(?:\w+ly\s+)?(?:bumps|drifts|floats|spins|tips|glides|sails|sinks|crashes|stops|wobbles)\b)", c[olay[0]])):
                c[olay[0]], degisti = f"The {ad}{c[olay[0]][m.end():]}", True
        for n in olay if boyali else ():
            sifat = boyali[1].rsplit(None, 1)[0] + r"\s+" if len(boyali[1].split()) > 1 else ""
            yeni = re.sub(rf"\b([Tt]he)\s+(?:painted\s+)?{sifat}{boyali[2]}\b(?!\s+(?:on|of|painted)\b|['’-])", rf"\1 painted {boyali[1]} on the {ad}", c[n])
            degisti, c[n] = degisti or yeni != c[n], yeni
        if degisti and tarif not in c:
            c.insert(olay[0], tarif)
        once += " " + " ".join(x for x in c if _olay_mi(x, ortak))
    return " ||| ".join(" ".join(c) for c in sahneler)


def ezgiyle_anilan(metin: str) -> str:
    """"He slips his arm under it, tries a chord, and bows to her" (durakta akordeoncu, 215. tur): önceki sahnede anılan çalgı burada yalnız çalınan ezgiyle anılıyor, elinde ne olduğu yazmıyordu."""
    from otonom_netlik import _CALGI, _EZGI_CALAR, _UFLENEN

    sahneler, _, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    if not ad or not re.fullmatch(rf"{_CALGI}|{_UFLENEN}", ad.split()[-1], re.I):
        return metin
    gecti = False
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        if not re.search(rf"\b(?:{_CALGI}|{re.escape(ad.split()[-1])}|piano|drums?|harmonica|radio|record|gramophone)\b", " ".join(c[n] for n in olay), re.I):
            # "She seizes him by the hood and blows three shrill blasts" (Bergen'de fok, 217. tur): üflenen düdüktür, kemanla üflenmez
            if gecti and (n := next((n for n in olay if re.match(r"(?:He|She|The)\b", c[n]) and (m := _EZGI_CALAR.search(c[n])) and (not re.match(r"blow", m[0], re.I) or re.fullmatch(_UFLENEN, ad.split()[-1], re.I))), None)) is not None:
                son = _EZGI_CALAR.search(c[n]).end()
                c[n] = f"{c[n][:son]} on the {ad}{c[n][son:]}"
                if tarif not in c:
                    c.insert(olay[0], tarif)
        gecti = gecti or any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", c[n], re.I) for n in olay)
    return " ||| ".join(" ".join(c) for c in sahneler)


def malzemesiyle_anilan(metin: str) -> str:
    """"clutching the rolled goatskin to her chest" (keçi derisi harita, 210. tur), "The canvas snaps in the wind" (yamalı çadır): yalnız malzemesi yazılan eşya karede yoktu, yerine deri ya da bez parçası çiziliyordu."""
    sahneler, yanlar, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    bas = ad.split()[-1] if ad else ""
    if not bas or not (m := re.search(rf"\b({_MALZEMESI})\s+(?:[\w-]+\s+)?{re.escape(bas)}\b", tarif, re.I)) or re.search(
            rf"\b{m[1]}\b", " ".join([*(y for y in ortak if y != tarif), *map(str, yanlar.values() if isinstance(yanlar, dict) else yanlar)]), re.I):
        return metin
    # Dikilen, kesilen kumaş daha giysi değildir ("The scissors whisper through the velvet"); "dust bursts from the leather" kum torbasınındır
    if re.search(r"silk|satin|velvet|linen|canvas|wool|leather|skin$", m[1], re.I) and re.search(r"\b(?:tailor|seamstress|dressmaker|cobbler|shoemaker|saddler|sew\w*|sti?tch\w*|scissors|shears|needle|cuts?|weav\w*|loom)\b", metin, re.I):
        return metin
    kalip = re.compile(rf"\b(the\s+(?:(?!(?:of|in|on)\b)[\w-]+\s+){{0,2}}?{m[1]})(?=\s*(?:[.,;!]|$)|\s+(?:to|in|into|on|onto|with|against|under|over|from|at|and|as|while|between|until|across|above|beneath|closer|tight|around|upright|steady|{_MALZEME_ISI})\b)", re.I)
    for c in sahneler:
        olaylar = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not x.startswith("Key object:")]
        if not olaylar or re.search(rf"\b{re.escape(bas)}s?\b", " ".join(c[n] for n in olaylar), re.I) or (n := next((n for n in olaylar if kalip.search(c[n])), -1)) < 0:
            continue
        if re.search(r"\b(?:bag|ball|saddle|chair|armchair|sofa|seat|belt|boots?|shoes?|book|jacket|harness|reins|flag|sail|curtain|bell|statue|door|gate|railing|pipe|pot|kettle)\b", c[n], re.I):
            continue
        c[n] = kalip.sub(rf"\1 {bas}", c[n], count=1)
        if tarif not in c:
            c.insert(olaylar[0], tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


# Adı insanın ya da başka bir eşyanın parçasını da anlatan söz: eşyanın adı sahnede geçse bile sahibi yazılır
_YANILTAN_PARCA = ((r"nose", r"surfboard|snowboard|skateboard|longboard|paddleboard|kayak|canoe|plane|airplane|glider|sled|sledge"), (r"blade", r"peel|oar|paddle|shovel|spade|trowel|spatula|propeller|windmill|skate|skates"), (r"skin", r"drum|tambourine|banjo"), (r"neck", r"guitar|violin|cello|viola|lute|banjo|ukulele|mandolin|oud|saz|bottle|vase|jug|amphora"),
                   (r"head", r"hammer|axe|hatchet|mallet|pickaxe|shovel|rake|broom|mop|spear|arrow|screw|nail"), (r"face", r"clock|watch"), (r"legs?", r"chair|table|stool|tripod|easel|piano|bench"), (r"teeth|tooth", r"comb|saw|key|gear|zipper|rake"),
                   (r"mouth", r"jar|bottle|jug|vase|trumpet|cannon|sack|amphora"), (r"eye", r"needle"), (r"belly", r"guitar|violin|cello|lute|oud|boat|stove|teapot|jug"), (r"tongue", r"bell|shoe|boot"), (r"arms?", r"chair|armchair|sofa|gramophone|scarecrow|crane"),
                   (r"wings?", r"kite|plane|airplane|glider"), (r"tail", r"kite|plane|airplane|glider"), (r"bones?|ribs?", r"umbrella|kite|boat|accordion|fan"), (r"lips?", r"pipe|jug|pitcher|bowl|cup|vase|pot|bell"))


def yaniltan_parca(metin: str) -> str:
    """"He slides the peel into the oven ... catches the blade with his bare forearm" (fırıncı, 212. tur): küreğin ağzı bıçak çiziliyor. "Her hand slides along the neck" (gitar) başka birinin boynu olur."""
    from otonom_kareler import canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    bas = ad.split()[-1].lower() if ad else ""
    parcalar = [p for p, neler in _YANILTAN_PARCA if re.fullmatch(neler, bas)]
    oteki = " ".join([*(y for y in ortak if y != tarif), *map(str, yanlar.values() if isinstance(yanlar, dict) else yanlar)])
    if not parcalar or canli_hayvan(oteki) or any(canli_hayvan(str(y)) for y in (yanlar.values() if isinstance(yanlar, dict) else yanlar)):
        return metin
    # "a tall astronomical clock with a blue face ... She opens the blue face like a cupboard" (Prag'daki saat, 221. tur): mavi yüzlü biri değil saatin kadranıdır
    if bas in ("clock", "watch") and (renk := re.search(r"\bwith\s+(?:an?|its)\s+(?:[a-z]+\s+)?([a-z]+)\s+face\b", tarif)):
        for c in sahneler:
            for n, x in enumerate(c):
                if _olay_mi(x, ortak) and x != tarif:
                    c[n] = re.sub(rf"\b([Tt]he\s+{renk[1]}\s+face)\b(?!\s+of\b|['’-])", rf"\1 of the {ad}", x, count=1)
    kalip = re.compile(rf"\b(the\s+(?:(?:long|flat|slim|thin|wooden|broken|cracked|scorched|loose|worn|curved|round|white|stretched|sharp|front|back|left|right|last|first|missing)\s+)?(?:{'|'.join(parcalar)}))\b(?!\s+of\b|['’-]|\s+(?:{re.escape(bas)}|bones?)\b)", re.I)
    for c in sahneler:
        olaylar = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and x != tarif]
        olay = " ".join(c[n] for n in olaylar)
        # "the knife ... the blade": başka kesici, başka çalgı ya da başka bir hayvan, insan adı varsa parça onun olabilir
        if tarif not in c or not re.search(rf"\b{re.escape(bas)}\b", olay, re.I) or re.search(r"\b(?:kni(?:fe|ves)|sword|dagger|razor|scissors|axe|saw|chisel|machete|sickle|statue|mannequin|doll|puppet|skeleton|corpse|horse|dog|cat|bird|fish|goose|chicken)s?\b", olay.replace(bas, ""), re.I):
            continue
        for n in olaylar:
            if not re.search(rf"\b{re.escape(bas)}\b", c[n], re.I):          # "ties the tail to the kite"
                c[n] = kalip.sub(rf"\1 of the {'bread shovel' if bas == 'peel' else ad}", c[n], count=1)
    return " ||| ".join(" ".join(c) for c in sahneler)


def tekeri_kimin(metin: str) -> str:
    """"He braces the wheel between his knees" (bisiklet ustası, 213. tur): bisiklet o sahnede anılmayınca kucağına araba lastiği çiziliyordu. Bisikletin tarifi yazılmaz, yoksa bütün bisiklet kucağına girer."""
    sahneler, _, ortak = _filmi(metin)
    _, ad = _tek_ana_esya(sahneler)
    if not ad or not (m := re.search(r"\b(bicycle|bike|tricycle|cart|wagon|wheelbarrow|motorcycle)$", ad, re.I)):
        return metin
    for c in sahneler:
        olaylar = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not x.startswith("Key object:")]
        if not re.search(rf"\b{m[1]}\b", " ".join(c[n] for n in olaylar), re.I) and (n := next((n for n in olaylar if re.search(r"\bthe\s+(?:[a-z]+\s+)?wheel\b", c[n])), -1)) >= 0:
            c[n] = re.sub(r"\b(the\s+(?:(?!(?:steering|spinning|potter|water|ferris|ship|cart|car|front|of)\b)[a-z]+\s+)?)wheel\b(?!\s+of\b|['’-])", rf"\1{m[1].lower()} wheel", c[n], count=1)
    return " ||| ".join(" ".join(c) for c in sahneler)


# "a stone statue of a mermaid on the left ... The girl crouches behind the mermaid's tail" (liman, 213. tur): meydana canlı bir denizkızı çiziliyordu
_MEYDAN_HEYKELI = re.compile(r"\b(?:statue|sculpture|fountain|figure)\s+(?:of|shaped\s+like)\s+an?\s+(?:[\w-]+\s+){0,2}?([a-z]+)(?=\s+(?:on|at|in|with|holding|above|beside|near)\b|\s*[.,])", re.I)


def meydandaki_heykel(metin: str) -> str:
    sahneler, yanlar, ortak = _filmi(metin)
    dunya = " ".join(x for x in ortak if x != sahneler[0][0] and not x.startswith("Key object:"))
    oteki = " ".join([sahneler[0][0], *map(str, yanlar), *map(str, yanlar.values() if isinstance(yanlar, dict) else ()), *(x for c in sahneler for x in c if x.startswith("Key object:"))])
    for kim in {m[1].lower() for m in _MEYDAN_HEYKELI.finditer(dunya)}:
        if re.search(rf"\b{kim}\b", oteki, re.I) or re.search(rf"\b(?:an?|another|real|living)\s+(?:[\w-]+\s+)?{kim}\b", " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak)), re.I):
            continue
        for c in sahneler:
            for n, x in enumerate(c):
                if _olay_mi(x, ortak):
                    c[n] = re.sub(rf"\b(the\s+(?:(?!(?:statue|stone|bronze|marble)\b)[a-z]+\s+)?{kim})\b(?!\s+(?:statue|fountain|sculpture)\b)(?=['’]s\b|\s|[.,;!?])", r"\1 statue", x, flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


_KAPLI_ESYA = r"chest|box|bag|case|trunk|suitcase|basket|jar|drawer|envelope|sack|pouch|crate|hatbox|satchel|backpack|briefcase|casket|tin|handbag|purse|parcel|package"
_ICINDEN_ALIR = re.compile(r"\b(takes|pulls|lifts|draws|brings|fishes|digs)\s+out\s+((?:an?|the|one|two|his|her)\s+(?:(?!(?:of|from)\b)[\w-]+\s+){0,3}?(?!(?:of|from|and)\b)[\w-]+)(?=\s+and\b|\s*[.,;])", re.I)


def kutudan_cikan(metin: str) -> str:
    """"She lifts the lid. ||| She takes out a single peacock feather and laughs" (Nübye kraliçesinin sandığı, 210. tur): tüyün çıktığı sandık karede yoktu."""
    sahneler, _, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    if not ad or not re.fullmatch(_KAPLI_ESYA, ad.split()[-1], re.I):
        return metin
    bas, acildi = ad.split()[-1], False
    for c in sahneler:
        olaylar = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not x.startswith("Key object:")]
        olay = " ".join(c[n] for n in olaylar)
        if acildi and olaylar and not re.search(rf"\b{re.escape(bas)}\b|\b(?:pockets?|coat|jacket|drawers?|oven|water|sleeves?|boxes|bags?|belt|well)\b", olay, re.I) and (n := next((n for n in olaylar if _ICINDEN_ALIR.search(c[n])), -1)) >= 0:
            c[n] = _ICINDEN_ALIR.sub(rf"\1 \2 out of the {ad}", c[n], count=1)
            if tarif not in c:
                c.insert(olaylar[0], tarif)
        acildi = acildi or bool(re.search(rf"\b(?:opens?|lifts?|unlocks?|raises?|pries|unties|unzips|unbuckles|unwraps|breaks\s+open)\b[^.]*\b(?:lid|{re.escape(bas)})\b", olay, re.I))
    return " ||| ".join(" ".join(c) for c in sahneler)


# Ana eşya "yama" olunca yamanın üstünde durduğu bütün eşya; bezi kahramanın gömleğinden ayrı renktedir
_YAMALI_BUTUN = {"kite": ("a diamond-shaped kite of plain {bez} cloth on a thin wooden frame", "sail"), "tent": ("a small tent of plain {bez} canvas", "roof")}


def yamanin_butunu(metin: str) -> str:
    """"Key object: the kite patch, a small square of teal fabric ... sewn onto the kite's sail" (uçurtmasını yamalayan ressam, 18:00 videosu, 2 Ocak): uçurtmanın kendisi hiç tarif edilmemişti, üç sahnede
    üç ayrı uçurtma çizildi, yama da ana karede gömleğin göğsüne cep gibi dikildi. Ana eşya yamanın üstünde durduğu uçurtmadır; yama dikilmeden önceki sahnede uçurtmayı düz bir cümle anlatır."""
    from otonom_edilgen import kahramanin_cinsi
    from otonom_kareler import KAMERA
    from otonom_netlik import _RENK_SOZU

    sahneler, yanlar, ortak = _filmi(metin)
    tarif, ad = _tek_ana_esya(sahneler)
    butun = next((b for b in _YAMALI_BUTUN if re.fullmatch(r"(?:.* )?patch", ad or "", re.I) and (re.search(rf"\b{b}\b", ad, re.I) or re.search(rf"\b(?:onto|on|to|over|of|for)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+)?{b}\b", tarif, re.I))), "")
    if not butun:
        return metin
    olaylar = [[n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)] for c in sahneler]
    olay = " ".join(c[n] for c, o in zip(sahneler, olaylar) for n in o)
    if sum(any(re.search(rf"\b{butun}\b", c[n], re.I) for n in o) for c, o in zip(sahneler, olaylar)) < 2 or re.search(rf"\b(?:an?|another|two|other)\s+(?:[\w-]+\s+){{0,2}}?{butun}s?\b", olay, re.I):
        return metin
    renk = m[0].lower() if (m := re.search(rf"\b{_RENK_SOZU}\b", tarif.split(",", 1)[-1], re.I)) else ""
    govde, yuzu = _YAMALI_BUTUN[butun]
    govde = govde.format(bez="sky blue" if re.fullmatch(r"cream|white|ivory|beige|off-white|natural", renk) else "cream")
    yeni = f"Key object: the {butun}, {govde}, one small square {renk + ' ' if renk else ''}patch in the middle of the {yuzu}."
    bez, onun = f"a small torn piece of {renk + ' ' if renk else ''}cloth", "her" if kahramanin_cinsi(sahneler, yanlar, ortak) == "D" else "his"
    yamali, yer = False, "sand" if re.search(r"\bsand\b", " ".join(ortak)) else "ground"
    for c, o in zip(sahneler, olaylar):
        for n in o:
            # Yırtılan gömlek sonraki sahnede yine bütündür: eldeki küçük bezin nereden geldiği karede görünmez
            x = re.sub(r"\b(?P<cek>pull|tear|ripp?)(?P<ek>s|ing)\s+an?\s+(?:(?:small|torn|ripped|thin|little)\s+){0,2}(?:piece|strip|scrap|patch|square)\s+(?:of\s+(?:cloth|fabric)\s+)?(?:from|off|out\s+of)\s+(?:his|her)\s+(?:own\s+)?(?:[\w-]+\s+){0,2}?"
                       r"(?:shirt|sleeve|scarf|coat|jacket|dress|skirt|apron)\s+and\s+press(?:es|ing)\s+it\s+(?:on|onto|over|against)\s+(?:the\s+" + butun + r"['’]s\s+(?P<y1>rip|tear|hole)|the\s+(?P<y2>rip|tear|hole)\s+in\s+the\s+" + butun + r")\b",
                       lambda m: f"press{'es' if m['ek'] == 's' else 'ing'} {bez} onto the small {m['y1'] or m['y2']} in the {butun} with both hands", c[n], flags=re.I)
            x = re.sub(r"\bthread(s|ing)\s+the\s+((?:[\w-]+\s+)?patch)\s+with\s+(an?\s+(?:[\w-]+\s+)?needle)\b", r"sew\1 the edge of the \2 with \3", x, flags=re.I)
            c[n] = re.sub(rf"^(He|She)\s+(?:grips|holds)\s+the\s+{butun}['’]s\s+frame,\s+sewing\s+([^,.]+),\s+both\b", rf"\1 sits on the {yer} with the {butun} across {onun} knees and sews \2. Both", x)
        ilk = next((n for n in o if re.search(rf"\b{butun}\b", c[n], re.I)), None)
        if tarif in c:
            c[c.index(tarif)], yamali = yeni, True
        elif ilk is not None and yamali:
            c.insert(o[0], yeni)
        elif ilk is not None:
            c.insert(ilk + 1, f"The {butun} is {govde}" + (f", and it lies flat on the {yer} in front of {onun} knees." if re.match(r"(?:He|She)\s+(?:kneels|crouches|squats)\b", c[ilk]) and butun == "kite" else "."))
    return " ||| ".join(" ".join(c) for c in sahneler)


# Uçurtmayı havaya kaldırıp koşarken aynı karede uçurtma gökte: elde bir, gökte bir uçurtma, ipi de yok
_UCURTMA_KALKAR = re.compile(r"^(?P<kim>He|She|The\s+[a-z]+(?:\s+[a-z]+)?)\s+(?:lifts|raises|launches|releases|throws|holds\s+up|lets\s+go\s+of)\s+(?:the|his|her)\s+(?:(?:repaired|mended|patched|finished|new|old|little)\s+)?kite\b[^.]*\.?$", re.I)


def ipi_gergin(metin: str) -> str:
    """"He lifts the repaired kite, running toward the open sky ... The kite soars, the wind tugging the string tight" (18:00 videosu, 2 Ocak): uçurtma baştan gökte çizildi, adamın elinde ip yoktu, ip 11. saniyede
    belirdi. Uçurtması uçan sahnede adam ipi iki eliyle tutar, ip elinden uçurtmaya kadar gider."""
    sahneler, _, ortak = _filmi(metin)
    if not re.fullmatch(r"(?:.* )?kite", _tek_ana_esya(sahneler)[1] or "", re.I):
        return metin
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        n = next((n for n in olay if _UCURTMA_KALKAR.match(c[n])), None)
        if n is not None and not re.search(r"\b(?:holds?|holding|grips?|gripping)\s+(?:the|his|her)\s+(?:[\w-]+['’]s\s+)?(?:string|line|spool|reel)\b", " ".join(c[i] for i in olay), re.I) and any(
                re.search(r"\bkite\s+(?:soars|climbs|rises|flies|dances|floats|shoots\s+up|goes\s+up)\b|\bkite\b[^.]{0,20}\bin\s+the\s+sky\b", c[i], re.I) for i in range(n + 1, len(c))):
            kim = _UCURTMA_KALKAR.match(c[n])["kim"]
            onun = {"he": "his", "she": "her"}.get(kim.lower(), "those")
            c[n] = f"{kim} holds the kite's string with both hands. The string goes in a straight line from {onun} hands up to the kite, high in the sky above."
    return " ||| ".join(" ".join(c) for c in sahneler)


def geri_verilen(metin: str) -> str:
    """"The boy takes the bow down from the tent pole, and she takes it out of his hands. ||| ... Then she gives it back to him" (bozkır kampı, 254. tur): "him" yayı az önce tutan torundur, atındaki ulak değil."""
    from otonom_edilgen import _yan_cinsi

    sahneler, yanlar, ortak = _filmi(metin)
    _, ad = _tek_ana_esya(sahneler)
    if not ad:
        return metin
    esya = re.escape(ad.split()[-1])
    for s, c in enumerate(sahneler[1:], 1):
        olaylar = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        for n in olaylar:
            if not (m := re.search(r"\b((?:gives|hands|passes)\s+(?:it|the\s+(?:[\w-]+\s+){0,2}?" + esya + r")\s+back\s+to)\s+(him|her)(?=[.,;]|\s+and\b)", c[n])):
                continue
            cins = "E" if m[2] == "him" else "D"
            adaylar = [a for a, t in yanlar.items() if _yan_cinsi(t) == cins]
            tutan = [a for z in sahneler[s - 1] if _olay_mi(z, ortak) for a in adaylar if re.match(rf"{re.escape(a)}\b[^.]*\b{esya}\b", z, re.I)]
            if tutan and len(adaylar) > 1 and not any(re.search(rf"\b{re.escape(a)}\b", c[i], re.I) for i in olaylar if i < n for a in adaylar):
                c[n] = f"{c[n][:m.start()]}{m[1]} {tutan[-1]}{c[n][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_AKRABA = {"father": ("E", 1), "mother": ("D", 1), "grandfather": ("E", 1), "grandmother": ("D", 1), "son": ("E", -1), "daughter": ("D", -1), "grandson": ("E", -1), "granddaughter": ("D", -1), "brother": ("E", 0), "sister": ("D", 0)}


def taninan_akraba(metin: str) -> str:
    """"The blind man speaks a name ... The coppersmith kneels, taking his father's hand" (Halep, 1740; 256. tur): filmin sonunda baba olduğu anlaşılan kişi, karedeki kör adamdır; kareye tarifsiz dördüncü bir adam
    giriyordu. Elinden tutulan ya da sarılınan akraba tarifi yazılı, yaşı ve cinsi uyan tek kişiyse adı yazılır."""
    from otonom_edilgen import _kisileri

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or len(kisiler) < 2:
        return metin
    tarifler = " ".join([*ortak, *(k[1] for k in kisiler), *(k[3] for k in kisiler)])
    for c in sahneler:
        burada = [k for k in kisiler if not k[0] or any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(k[0])}\b", x, re.I) for x in c)]
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak)]:
            if not (m := re.match(r"(?P<once>(?P<kim>The\s+(?:[\w-]+\s+){1,3}?|He\s+|She\s+)(?:[^.;]*?,\s+)?(?:[a-z]+ly\s+)?(?:tak|hold|grasp|grip|clasp|kiss|squeez|hug|embrac|touch|strok|support|lift|help|cradl|reach)(?:es|s|ing|ches|ching|ps|ping)\s+(?:for\s+|up\s+)?)"
                                  r"(?:his|her)\s+(?:own\s+)?(?:(?:old|long-lost|lost)\s+)?(?P<kimi>" + "|".join(_AKRABA) + r")(?P<eli>['’]s\s+(?:[a-z]+\s+)?(?:hands?|arms?|shoulders?|face|cheeks?|wrists?|fingers|head|forehead|knees)\b|(?=\s*[.,;]|\s+(?:and|by|in|to|with|from)\b))", c[n])):
                continue
            if re.search(rf"\b{m['kimi']}s?\b", tarifler, re.I):
                continue
            cins, yon = _AKRABA[m["kimi"]]
            kim = m["kim"].strip().lower().removeprefix("the ")
            yapan = [k for k in burada if k[1].lower() == kim or k[1].lower().split()[-1] == kim.split()[-1]] if kim not in ("he", "she") else [kisiler[0]]
            if len(yapan) != 1 or not (yasi := _yasi_kac(yapan[0][3])):
                continue
            adaylar = [k for k in burada if k not in yapan and k[2] == cins and (y := _yasi_kac(k[3])) and (abs(y - yasi) <= 20 if not yon else (y - yasi) * yon >= 15)]
            if len(adaylar) == 1:
                c[n] = f"{m['once']}the {adaylar[0][1]}{m['eli'] or ''}{c[n][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def ilk_onu(metin: str) -> str:
    """"She loops the rope around the signpost, hauling him up an arm's length at a time" (buzlu geçit, 256. tur): sahnenin ilk cümlesindeki "him" kimseyi anmadan geliyordu. Sahnede öteki cinsten tek kişi varsa adı yazılır."""
    from otonom_denetci import _INSANLAR
    from otonom_edilgen import _kisileri, _tarifi_gelsin
    from otonom_kareler import KAMERA, canli_hayvan

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or not kisiler or kisiler[0][0] or kisiler[0][2] not in ("E", "D"):
        return metin
    onu, kim = (r"\bhim\b", "She") if kisiler[0][2] == "D" else (r"\bher\b(?=\s*[.,;]|\s+(?:up|down|back|away|out|over|into|onto|to|toward|from|by|with|in|on|and|as|while)\b)", "He")
    olaylar = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
    if any(canli_hayvan(t) and not re.search(rf"\b{re.escape(a)}\b[^.]*\b(?:its|it)\b", olaylar, re.I) for a, t in yanlar.items()):          # "him" köpek de olabilir
        return metin
    for s, c in enumerate(sahneler):
        ilk = next((n for n, x in enumerate(c) if _olay_mi(x, ortak)), None)
        onlar = [k for k in kisiler[1:] if k[2] != kisiler[0][2] and any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(k[0])}\b", x, re.I) for x in c)]
        # "The scholar clutches the last book, unable to hand it over. ||| The woman covers his hand with hers" (Timbuktu, 257. tur): iki erkekten, önceki sahnenin sonunda anılandır
        adaylar = [k for k in kisiler[1:] if k[2] != kisiler[0][2]]
        if ilk is not None and s and len(adaylar) > 1 and all(k[2] for k in adaylar) and (m := re.search(r"\b(?:covers|takes|grips|squeezes|holds|touches|grabs|catches|clasps|guides|steadies)\s+(his|her)\s+(?=(?:[a-z]+\s+)?(?:hands?|arm|shoulder|wrist|fingers|sleeve|face|cheek)\b)", c[ilk])) and (
                m[1] == ("his" if kim == "She" else "her")) and re.match(rf"(?:{kim}|The\s+{re.escape(kisiler[0][1])})\s", c[ilk]) and m.start() < 40:
            sonu = next((x for x in reversed(sahneler[s - 1]) if _olay_mi(x, ortak) and not KAMERA.search(x)), "")
            biri = [k for k in adaylar if re.match(rf"The\s+(?:[\w-]+\s+)?{re.escape(k[1].split()[-1])}\b(?!['’])", sonu, re.I)]
            if len(biri) == 1 and not any(re.search(rf"\b{re.escape(k[1].split()[-1])}\b", sonu, re.I) for k in adaylar if k is not biri[0]):
                c[ilk] = f"{c[ilk][:m.start(1)]}the {biri[0][1]}'s{c[ilk][m.end(1):]}"
                _tarifi_gelsin(c, biri[0][0], yanlar[biri[0][0]], ortak)
            continue
        if ilk is None or len(onlar) != 1 or not onlar[0][2] or not re.match(rf"(?:{kim}|The\s+{re.escape(kisiler[0][1])})\s", c[ilk]) or not (m := re.search(onu, c[ilk])):
            continue
        oncesi = c[ilk][:m.start()]
        if not re.search(rf"\b(?:{'his|he' if kim == 'She' else 'her|she'}|{re.escape(onlar[0][1].split()[-1])}|{_INSANLAR})\b", oncesi.removeprefix(f"The {kisiler[0][1]}"), re.I):
            c[ilk] = f"{oncesi}the {onlar[0][1]}{c[ilk][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def aracin_icinde(metin: str) -> str:
    """"The tram's lights flicker on, washing their faces. Her brother pulls the brass lever. The cat leaps onto the driver's seat" (eski tramvay deposu, 257. tur): yer cümlesi depoyu dışarıdan anlatıyor, sürücü
    koltuğu rayların ortasına konuyordu. Koltuğa oturulan sahne aracın içinde geçer."""
    sahneler, _, ortak = _filmi(metin)
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        hepsi = " ".join(c[n] for n in olay)
        if not olay or not re.search(r"\b(?:on|onto|in|into)\s+the\s+driver['’]s\s+seat\b", hepsi) or re.search(r"\b(?:inside|aboard|cabin|cab|interior)\b", hepsi, re.I):
            continue
        if m := re.match(r"The\s+(tram|trolley|bus|train|streetcar)['’]s\s+(?=(?:[a-z]+\s+)?(?:lights?|lamps?|engine|doors?|bell)\b)", c[olay[0]]):
            c[olay[0]] = f"Inside the {m[1]}, the {c[olay[0]][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_IKI_ANLAMLI_AD = (("kid", r"\b(?:goat|ibex)\b", "baby goat"), ("blade", r"\b(?:running\s+blade|prosthe\w+)\b", "running blade"),
                    ("plane", r"\b(?:hand|block|jack|smoothing|carpenter['’]s|woodworking)\s+plane\b", "hand plane"),
                    ("shell", r"\b(?:artillery|cannon|mortar)\s+shell\b", "artillery shell"), ("hammer", r"\bpiano\s+hammer\b", "piano hammer"))


def oglagi(metin: str) -> str:
    """"Third character: the kid, a white baby goat ... The kid bleats from a ledge" (uçurum köyü, 259. tur): "kid" çocuk da demek, yanında çocuk varken yarda bir çocuk daha çiziliyordu. Oğlak "the baby goat" diye anılır.
    "Key object: the blade, a curved black carbon running blade on his right leg" (koşucu, 261. tur): "the blade" bıçak sanılır."""
    for ad, tarif, yeni in _IKI_ANLAMLI_AD:
        if any(re.search(tarif, m[1]) for m in re.finditer(rf"\b(?:(?:Second|Third)\s+character|Key\s+object):\s+the\s+{ad},\s+(an?\s+[^.]*)", metin)):
            metin = re.sub(rf"\b(the|The|his|her)\s+((?:old|worn|wooden|heavy|little|small|tiny|brass)\s+)?{ad}\b(?!['’-]?\s+of\b)", rf"\1 \2{yeni}", metin)
    # "the clock hand, a slender black iron clock hand ... holding the slender black hand between his thumb and forefinger" (saat tamiri, 264. tur): avucunda siyah bir insan eli tutuyordu
    if re.search(r"\bKey\s+object:\s+the\s+(?:clock|watch|minute|hour)\s+hand,", metin):
        metin = re.sub(r"\b(the|The|its)\s+((?:(?:slender|black|thin|long|short|iron|brass|steel|gold|golden|ornate|tiny|curved|rusty)\s+)+)hand\b(?!\s+of\b)", r"\1 \2clock hand", metin)
    # "a small wooden piano hammer with a worn felt head ... presses his thumb into the softened head" (piyano ustası, 266. tur): insan başı çiziliyor, çekicin kendisi de sahneye girmiyordu
    if m := re.search(r"\bKey\s+object:\s+the\s+(?:[\w-]+\s+)?(hammer|mallet|axe|hatchet|drumstick|brush|broom|pin|nail|arrow|spear|cane|cello|guitar|violin),\s+an?\s+[^.]*?\bwith\s+(?:an?\s+)?(?:[\w-]+\s+){0,2}?(felt|leather|iron|steel|brass|stone|wooden|metal|bone|silver|carved|rubber)\s+head\b", metin):
        adi = re.search(r"\bKey\s+object:\s+the\s+([^,]+),", metin)[1]
        adi = "piano hammer" if "piano hammer" in metin and adi == "hammer" else adi
        metin = re.sub(r"\b(the|The)\s+((?:softened|worn|hardened|flattened|cracked|loose|heavy|new|smooth|polished|dented|shaped|trimmed|repaired)\s+)(?:(?:felt|leather|iron|steel|brass|stone|wooden|metal)\s+)?head\b(?!\s+of\b|['’-])", rf"\1 \2{m[2]} head of the {adi}", metin)
    # "Key object: the head, a bronze head of a queen" (Benin dökümcüsü, 267. tur): "the head" insan başı sanılır
    if m := re.search(r"\bKey\s+object:\s+the\s+head,\s+an?\s+(?:[\w-]+\s+){0,2}?(bronze|stone|marble|clay|wooden|plaster|wax|terracotta|iron|gold|golden|brass|copper|ivory)\s+head\b", metin):
        metin = re.sub(r"\b(the|The)\s+head\b(?=\s*(?:[,.;]|(?:stands|rests|lies|gleams|looks|cools|emerges|on|in|with|from|into|onto|to)\b))", rf"\1 {m[1]} head", metin)
    # "the hippo calf, a baby hippopotamus ... The calf's ears flick ... beside its enormous mother" (nehir deltası, 267. tur): "calf" inek buzağısı, annesi insan sanılmasın
    sahneler, yanlar, ortak = _filmi(metin)
    from otonom_kareler import yavru_adi
    for tarif in yanlar.values():
        turlu = yavru_adi(tarif)
        m = re.fullmatch(r"(?:baby\s+([a-z]+)|([a-z]+)\s+(calf|pup|cub|kit|chick))", turlu)
        if not (turu := (m[1] or m[2]) if m else _ANNESININ_TURU.get(turlu, "")):
            continue
        for c in sahneler:
            for j, x in enumerate(c):
                if _olay_mi(x, ortak):
                    if m and m[3] and sum(bool(re.search(rf"\b{m[3]}\b", t)) for t in yanlar.values()) == 1:
                        x = re.sub(rf"(?<![\w-])(the|The)\s+{m[3]}\b(?!\s+of\b)", rf"\1 {turlu}", x)
                    c[j] = re.sub(r"\bits\s+((?:[a-z]+\s+)?)mother\b(?!\s+(?:hippo|seal|elephant|bear|whale|cow|cat|dog|goat|horse|mare|sheep|deer|duck|hen))", lambda y, t=turu: f"its {'' if y[1].strip() == t else y[1]}{t} mother", x)
        metin = " ||| ".join(map(" ".join, sahneler))
    # "She slides the bridge under the slack strings" (kemancı, 265. tur): keman atölyesinde küçük bir köprü çizilmesin, teli taşıyan tahta parçasıdır
    if calgi := re.search(r"\bKey\s+object:\s+the\s+(?:[\w-]+\s+)?(violin|viola|cello|fiddle|guitar|lute|oud|mandolin|banjo|ukulele|double\s+bass),", metin):
        sahneler, _, ortak = _filmi(metin)
        if not any(re.search(r"\bbridge\b", x, re.I) for x in ortak):
            kopru, adi = r"\b(the|The)\s+(?:(?:thin|tiny|small|little|carved|new|old|maple|wooden)\s+)*bridge\b(?!\s+(?:of|over|across)\b|['’-])", rf"\1 {calgi[1]}'s small wooden bridge"
            for c in sahneler:
                if f"{calgi[1]}'s small wooden bridge" not in " ".join(c) and (j := next((j for j, x in enumerate(c) if x not in ortak and re.search(kopru, x)), None)) is not None:
                    c[j] = re.sub(r"(?<=small wooden bridge)(.*?)" + kopru, r"\1\2 bridge", re.sub(kopru, adi, c[j], count=1))
            metin = " ||| ".join(map(" ".join, sahneler))
    return metin
