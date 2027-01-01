"""Yapanı yazılmayan iş: "The wedding dress is lowered over the bride's shoulders" karede gelini tek başına, düğmelerini kendi ilikler gösterir, terzi yoktur. Kare ve klip modeli kimin
yaptığını cümlenin öznesinden anlar; edilgen cümle yapanıyla yazılır ("The tailor lowers the wedding dress ..."). Sahipsiz kol ("A trembling hand reaches into the light") ve öznesi
yalnız "Its arm" olan cümle de sahibinin adını alır (121. tur, 2 Ocak). Kimin olduğu belli değilse metin değişmez."""
import re

# elle yapılan işler; durum da anlatabilenler ("is tied to the post", "is painted blue") ancak nasıl yapıldığı yazılıysa iştir
_ISLERI = dict(x.split(":") for x in (
    "drawn:draws lifted:lifts lowered:lowers placed:places pulled:pulls pushed:pushes hammered:hammers taken:takes slipped:slips laid:lays put:puts handed:hands passed:passes poured:pours "
    "raised:raises pressed:presses dragged:drags released:releases mended:mends stirred:stirs kneaded:kneads untied:unties unlocked:unlocks unfolded:unfolds unwrapped:unwraps unrolled:unrolls "
    "removed:removes returned:returns tucked:tucks wiped:wipes brushed:brushes offered:offers picked:picks dipped:dips rinsed:rinses guided:guides led:leads smoothed:smooths scooped:scoops "
    "sprinkled:sprinkles struck:strikes inserted:inserts retrieved:retrieves extended:extends slid:slides").split())
_DURUMU = dict(x.split(":") for x in (
    "set:sets tied:ties wrapped:wraps hung:hangs fastened:fastens stitched:stitches sewn:sews folded:folds rolled:rolls fixed:fixes repaired:repairs attached:attaches glued:glues nailed:nails closed:closes "
    "opened:opens locked:locks filled:fills emptied:empties cut:cuts carved:carves painted:paints turned:turns tightened:tightens loosened:loosens spread:spreads draped:drapes cleaned:cleans "
    "washed:washes polished:polishes dried:dries planted:plants buried:buries carried:carries thrown:throws tossed:tosses dropped:drops held:holds shaped:shapes stacked:stacks loaded:loads swept:sweeps").split())
_TUM_ISLER = {**_ISLERI, **_DURUMU}
_NASIL = r"(?:slowly|carefully|gently|quickly|quietly|softly|finally|tenderly|patiently|delicately|firmly|swiftly|silently|steadily|lovingly|reverently|cautiously|solemnly|deftly|hastily|proudly)"
_KOLLARI = r"(?:hands?|fingers?|fists?|palms?|arms?|fingertips?|thumbs?|grip|touch)"
_BEDENDEN = re.compile(rf"(?:{_KOLLARI}|face|head|hair|chin|cheeks?|eyes?|foreheads?|shoulders?|legs?|knees?|foot|feet|body|back|chest|ears?|nose|lips?|mouth|gaze|neck|wrists?|paws?|tail|wings?|muzzle|snout|trunk|breath|voice|heart|silence|"
                       r"attention|spell|hope|curtain|veil|line|lesson|decision|moment|secret|promise|story|sky|sun|moon|scene|room|air|stage|battle|war|game|ground|path|road|way)", re.I)
# rüzgârın, suyun da kaldırdığı, çektiği şey; başkasının da açtığı kapı
_KENDILIGINDEN = re.compile(r"(?:boat|ship|raft|canoe|kayak|vessel|car|cart|truck|train|tree|roof|house|hut|tent|leaf|leaves|dust|snow|sand|fog|mist|smoke|flag|sails?|kite|balloon|feathers?|door|doors|gates?|hatch|window|windows|shutters?|"
                            r"water|waves?|tide|river|bridge|rocks?|boulders?|stones?|embers|sparks|petals|clouds?)", re.I)
_EDILGEN_CUMLE = re.compile(
    rf"^(?P<nesne>It|(?:The|A|An|His|Her|One|Two|Three|Both)\s+(?:(?!(?:is|are|and|that|which|who|of|in|on|with|at|from|by|to|as|while)\b)[\w'’-]+,?\s+){{0,5}}?(?P<bas>(?!(?:is|are|and|that|which|who)\b)[\w'’-]+)"
    rf"(?P<neyin>\s+of\s+(?:the|an?|his|her)\s+(?:(?!(?:is|are)\b)[\w-]+\s+){{0,2}}?(?!(?:is|are)\b)[\w-]+)?)\s+(?:is|are)\s+(?P<ol>being\s+)?(?:now\s+|then\s+)?(?P<nasil>{_NASIL}\s+)?(?P<is>{'|'.join(_TUM_ISLER)})\b"
    rf"(?P<kalan>[^.!?]*)(?P<son>[.!?])$", re.I)
_YAPANI = re.compile(rf"\s+by\s+(?:(?P<kol>(?:his|her)\s+(?:own\s+)?(?:[\w-]+,?\s+){{0,4}}?{_KOLLARI})|(?P<kim>(?:the|his|her)\s+(?:[\w-]+\s+){{0,2}}?[\w-]+?))"
                     r"(?=\s*[,;]|\s*$|\s+(?:and|as|while|into|onto|from|toward|towards|across|over|through|with|in|on|at|before|until|to|against)\b)", re.I)
_SAHIPSIZ = re.compile(r"^(?:Suddenly,?\s+)?An?\s+(?P<sifat>(?:(?!(?:of|and|robotic|mechanical|metal|wooden|stone|skeletal|plastic|ghostly|second|third|robot|clock)\b)[a-z-]+,?\s+){0,3})(?P<kol>hand|arm|fist|finger)\s+(?=(?:\w+ly\s+)?[a-z]+s\b)", re.I)
_ONUN_PARCASI = re.compile(r"^Its\s+(?=(?:[a-z-]+\s+){0,2}?(?:arms?|paws?|tail|head|ears?|eyes?|nose|snout|muzzle|wings?|beak|claws?|talons|trunk|fur|wheels?|antennas?|antennae|camera|lens|screen|legs?|hooves|hoof|horns?|antlers|mane|"
                           r"whiskers|jaws|teeth|neck|body|back|gripper|fins?|flippers?|feathers)\b)")
_SESSIZ = re.compile(r"(?:Nothing|No\s+words?|Not\s+a\s+(?:single\s+)?word|Nothing\s+else)\s+(?:is|are|needs?\s+to\s+be)\s+(?:said|spoken|exchanged|uttered)(?:\s+between\s+them)?[.!]|"
                     r"(?:Nobody|No\s+one|Neither(?:\s+of\s+them)?)\s+(?:speaks|talks|says\s+(?:a\s+(?:single\s+)?word|anything))[.!]", re.I)


def kahramanin_cinsi(sahneler: list[list[str]], yanlar: dict[str, str], ortak: set[str]) -> str:
    """"A tailor named Nermin", "A glassblower named Marco": tarifi cinsini söylemeyen kahramanınkini giysisi, akrabasının adı ("His daughter") ve olaydaki zamir söyler: "E", "D" ya da ""."""
    from otonom_kim import _olay_mi

    if re.search(r"\bwearing\b[^.]*\b(?:dress|blouse|skirt|gown|sari)\b", sahneler[0][0], re.I):
        return "D"
    if re.search(r"\b(?:\w*beard(?:ed)?|stubble|goatee|mo?ustache)\b", sahneler[0][0], re.I):
        return "E"
    olay = [x for c in sahneler for x in c if _olay_mi(x, ortak)]
    yakini = {m[1].lower() for a in yanlar for x in olay for m in re.finditer(rf"\b(his|her)\s+(?:[\w-]+\s+)?{re.escape(re.sub(r'^(?:the|an?|his|her)[ ]', '', a))}\b", x, re.I)
              if re.search(r"(?:son|daughter|wife|husband|mother|father|brother|sister|nephew|niece|apprentice|dog|cat|horse|donkey)$", a)}
    if len(yakini) == 1:
        return "E" if yakini == {"his"} else "D"
    e, d = (len(re.findall(z, " ".join(olay), re.I)) for z in (r"\b(?:he|his|him)\b", r"\b(?:she|hers?)\b"))
    if bool(e) != bool(d):
        return "E" if e else "D"
    # "The shutter clicks, freezing the groom in mid-laugh. She lowers the camera" (düğün fotoğrafçısı, 2 Ocak): cümle başındaki ilk zamir, o sahnede daha önce anılan yan kişilerden birine uymuyorsa kahramanındır
    yan_cinsi, oylar = {a: _yan_cinsi(t) for a, t in yanlar.items()}, set()
    for c in sahneler:
        once = ""
        for x in [x for x in c if _olay_mi(x, ortak)]:
            if z := re.match(r"(He|His|She|Her)\b", x):
                g = "E" if z[1][1] == "i" or z[1] == "He" else "D"
                if not any(y in (g, "") and re.search(rf"\b{re.escape(re.sub(r'^(?:the|an?|his|her)[ ]', '', a)).split()[-1]}\b", once, re.I) for a, y in yan_cinsi.items()):
                    oylar.add(g)
                break
            once += " " + x
    return next(iter(oylar)) if len(oylar) == 1 else ""


def _yan_cinsi(tarif: str) -> str:
    from otonom_denetci import _insan, adindan_cinsi
    from otonom_kareler import _DISIL, _ERIL

    c = adindan_cinsi(tarif)
    if not _insan(tarif):
        return "-"          # hayvanın zamiri "it"
    return "E" if c in ("man", "boy") or _ERIL.search(tarif) and not _DISIL.search(tarif) or re.search(r"\b(?:\w*beard(?:ed)?|stubble|goatee)\b", tarif, re.I) else "D" if c in ("woman", "girl") or _DISIL.search(tarif) and not _ERIL.search(tarif) else ""


def _kisileri(sahneler: list[list[str]], yanlar: dict[str, str], ortak: set[str]) -> list[tuple[str, str, str, str]]:
    """Filmin insanları: (tarifteki adı, kahramansa ""; yazılacak ad, cinsi "E"/"D"/"", tarifi)."""
    from otonom_denetci import _insan
    from otonom_kim import tam_adi

    sonuc = []
    for a, t in (("", sahneler[0][0]), *yanlar.items()):
        if _insan(t) != 1:
            continue
        cins = _yan_cinsi(t) or ("" if a else kahramanin_cinsi(sahneler, yanlar, ortak))
        sonuc.append((a, re.sub(r"^(?:the|an?|his|her)\s+", "", a) if a else tam_adi(t), cins, t))
    return sonuc


def etkene(metin: str) -> str:
    from otonom_denetci import _INSANLAR, _MESLEK
    from otonom_kareler import KAMERA
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or not kisiler or kisiler[0][0]:          # kahramanı insan olmayan film
        return metin
    _, adi, cinsi, _ = kisiler[0]
    for c in sahneler:
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]:
            if not (m := _EDILGEN_CUMLE.match(c[n])) or re.search(r"\bbetween\s+them\b", m["kalan"].split(",")[0], re.I):
                continue
            isi, kalan, bas = m["is"].lower(), m["kalan"], m["bas"] or ""
            if isi in _DURUMU and not (m["ol"] or m["nasil"] or re.match(rf"\s+(?:\w+\s+)?{_NASIL}\b", kalan, re.I) or _YAPANI.search(kalan)) or _BEDENDEN.fullmatch(bas) and not m["neyin"] or re.search(
                    rf"\bof\s+(?:his|her)\s+(?:[\w-]+\s+)?{_BEDENDEN.pattern}$", m["neyin"] or "", re.I):
                continue
            burada = [k for k in kisiler if not k[0] or any(re.match(rf"(?:Second|Third)\s+character:\s+(?:{re.escape(k[0])})\b", x, re.I) for x in c) or re.search(rf"\b{re.escape(k[1])}\b", " ".join(c[j] for j in range(len(c)) if _olay_mi(c[j], ortak)), re.I)]
            if y := _YAPANI.search(kalan):
                if y["kol"]:
                    kolu = [k for k in burada if k[2] == ("E" if y["kol"].lower().startswith("his") else "D")]
                    if len(kolu) != 1:
                        continue
                    yapan = f"The {kolu[0][1]}" if kolu[0][0] else "He" if cinsi == "E" else "She"
                else:
                    sozu = y["kim"].lower().split()[-1]
                    if not any(re.search(rf"\b{re.escape(sozu)}$", k, re.I) for k in [adi, *[a for a in yanlar]]):
                        continue          # "is lifted by a wave"
                    yapan = y["kim"][0].upper() + y["kim"][1:]
                kalan = kalan[:y.start()] + kalan[y.end():]
            else:
                once = next((c[j] for j in range(n - 1, -1, -1) if _olay_mi(c[j], ortak)), "")
                canlisi = re.search(rf"\b(?:{_INSANLAR}|{_MESLEK})$", bas, re.I) and not re.search(r"\b(?:baby|infant|newborn|boy|girl|child)$", bas, re.I)
                if re.search(r"\bby\b", kalan) or canlisi or bas.lower() == adi.split()[-1].lower() or not (kalan.strip(" ,;") or m["nasil"]) or _KENDILIGINDEN.fullmatch(bas) or not bas and isi in ("led", "guided"):
                    continue
                if any(re.match(r"(?:The|His|Her)\s+(?:[\w-]+\s+)?" + re.escape(re.sub(r"^(?:the|an?|his|her)\s+", "", a)) + r"\b(?!['’])", once, re.I) for a in yanlar):
                    continue          # "The apprentice steps forward. The mold is opened": kimin açtığı belli değil
                # "The cub is lifted onto the sled": hayvanı ya da bebeği kaldıran kahramandır
                ayni = [k for k in burada if k[0] and k[2] in (cinsi, "")]
                yapan = f"The {adi}" if ayni or not cinsi else "He" if cinsi == "E" else "She"
                # "The straps are pulled over his own shoulders" (çay toplayan nine ve torunu, 2 Ocak): kendi omzuna geçiren kahraman değildir
                if (z := re.search(r"\b(his|her)\s+own\b", kalan, re.I)) and cinsi != (oz := "E" if z[1].lower() == "his" else "D"):
                    kendi = [k for k in burada if k[0] and k[2] == oz]
                    if len(kendi) != 1:
                        continue
                    yapan = f"The {kendi[0][1]}"
            # "is slipped off and laid across the chair": ikinci iş de onundur
            onu = "them" if re.match(r"(?:Two|Three|Both)\b", m["nesne"], re.I) or re.search(r"[^su]s$", bas) else "it"
            kalan = re.sub(rf"^((?:\s+(?!and\b)[\w'’-]+){{0,7}})\s+and\s+((?:then\s+)?(?:{_NASIL}\s+)?)({'|'.join(_TUM_ISLER)})\b(?!\s+by\b)",
                           lambda z: f"{z[1]} and {z[2]}{_TUM_ISLER[z[3].lower()]} {onu}", kalan, count=1, flags=re.I)
            nesne = m["nesne"][0].lower() + m["nesne"][1:]
            # "The bundle is placed in the mother's arms. She presses her lips to the baby's hair": yapan yazılınca "she" o sanılmasın, son anılan annedir
            sonraki = next((j for j in range(n + 1, len(c)) if _olay_mi(c[j], ortak)), None)
            if yapan.startswith("The ") and sonraki is not None and (z := re.match(r"(He|She)\s+(?=(?:\w+ly\s+)?[a-z]+s\b)", c[sonraki])):
                anilan = [k for k in burada if k[0] and f"The {k[1]}" != yapan and k[2] == ("E" if z[1] == "He" else "D") and re.search(rf"\b{re.escape(k[1].split()[-1])}\b", kalan, re.I)]
                if len(anilan) == 1:
                    c[sonraki] = f"The {anilan[0][1]} {c[sonraki][z.end():]}"
            c[n] = f"{yapan} {m['nasil'] or ''}{_TUM_ISLER[isi]} {nesne}{kalan}{m['son']}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def kolun_sahibi(metin: str) -> str:
    """"A trembling hand reaches into the light, offering a coiled silver string" (sokak kemancısı ve yaşlı kadın, 2 Ocak): gövdesiz bir el çiziliyor, kişi sorusu düşüyordu. Sahnede adı geçen tek yan kişinin elidir;
    yanında kimse olmayan kahramanın kendi elidir. "Its arm closes around the glass" ile başlayan sahnede kol, filmin tek robotunun ya da hayvanınındır."""
    from otonom_denetci import _insan
    from otonom_kareler import canli_hayvan
    from otonom_kim import _ROBOT_ADI, _filmi, _olay_mi, _yasi_kac

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or not kisiler:
        return metin
    ayri = [(a, t) for a, t in yanlar.items() if canli_hayvan(t) or re.search(rf"\b(?:{_ROBOT_ADI}|rover|drone)\b", t.split(" with ")[0], re.I)]
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        if olay and len(ayri) == 1 and not canli_hayvan(sahneler[0][0]) and _ONUN_PARCASI.match(c[olay[0]]):
            sahip = re.sub(r"^(?:the|an?|his|her)\s+", "", ayri[0][0])
            c[olay[0]] = _ONUN_PARCASI.sub(f"The {sahip}'s ", c[olay[0]])
        for n in olay:
            if not (m := _SAHIPSIZ.match(c[n])):
                continue
            burada = [k for k in kisiler if k[0] and any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(k[0])}\b", x, re.I) for x in c)]
            # "A pale hand waves weakly from behind the broken rock" (mağaracı, 2 Ocak): göçüğün altındakinin elidir, kahramanın değil
            adaylar = burada or ([k for k in kisiler if not k[0]] if len(kisiler) == 1 and not re.search(
                r"\b(?:from\s+(?:behind|under|underneath|beneath|below|inside|within|the)|out\s+of|through|on\s+(?:his|her)|waves?|grabs|reaches\s+(?:out|up|for|toward))\b", c[n], re.I) else [])
            s = m["sifat"].lower()
            if re.search(r"\b(?:small|tiny|little)\b", s):
                adaylar = [k for k in kisiler if k[0] and _yasi_kac(k[3]) <= 13] or [k for k in kisiler if _yasi_kac(k[3]) <= 13]
            elif re.search(r"\b(?:wrinkled|old|bony|withered|gnarled|aged|veined)\b", s):
                adaylar = [k for k in burada if _yasi_kac(k[3]) >= 55]
            if "gloved" in s:
                adaylar = [k for k in adaylar if re.search(r"\b(?:gloves?|mittens?|spacesuit|suit)\b", k[3], re.I)]
            if len(adaylar) == 1 and _insan(adaylar[0][3]) == 1:
                k = adaylar[0]
                sahibi = f"The {k[1]}'s" if k[0] or not k[2] else "His" if k[2] == "E" else "Her"
                c[n] = f"{sahibi} {m['sifat']}{m['kol']} {c[n][m.end():]}"
                if k[0] and _tarifi_gelsin(c, k[0], k[3], ortak):
                    break          # sıra kaydı
    return " ||| ".join(" ".join(c) for c in sahneler)


def yasca_buyuk(metin: str) -> str:
    """"She presses her lips to the baby's hair, as the older woman draws the blanket around them" (ebe ve genç anne, 2 Ocak): yaşlı olan genç anne sanılıyordu. Aynı cinsten iki kişiden yaşça büyük ya da küçük olanın adı yazılır."""
    from otonom_kim import _filmi, _olay_mi, _yasi_kac

    if not re.search(r"\bthe\s+(?:older|elder|younger)\b", metin, re.I):
        return metin
    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    for c in sahneler:
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak)]:
            def adi(m: re.Match) -> str:
                cins = {"man": "E", "gentleman": "E", "brother": "E", "woman": "D", "lady": "D", "sister": "D"}.get((m[3] or "").lower(), "")
                uyan = sorted(((_yasi_kac(k[3]), k[1]) for k in kisiler if not cins or k[2] in (cins, "")), key=lambda z: z[0])
                if len(uyan) < 2:
                    return m[0]
                i, j = (0, 1) if m[2].lower() == "younger" else (-1, -2)
                return f"{m[1]} {uyan[i][1]}" if abs(uyan[i][0] - uyan[j][0]) >= 5 else m[0]
            c[n] = re.sub(r"\b(the)\s+(older|elder|younger)\s+(man|woman|lady|gentleman|one|brother|sister)\b(?!['’-])", adi, c[n], flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


def sozsuz(metin: str) -> str:
    """"Nothing is said": çizilecek bir şey söylemeyen cümle çıkar."""
    from otonom_kareler import KAMERA
    from otonom_kim import _filmi, _olay_mi

    if not _SESSIZ.search(metin):
        return metin
    sahneler, _, ortak = _filmi(metin)
    for c in sahneler:
        if any(_olay_mi(x, ortak) and not KAMERA.search(x) and not _SESSIZ.fullmatch(x) for x in c):          # sahnenin tek cümlesiyse kalır
            c[:] = [x for x in c if not _SESSIZ.fullmatch(x)]
    return " ||| ".join(" ".join(c) for c in sahneler)


_UZAKLIK = tuple((re.compile(x, re.I), y) for x, y in (
    (r"\b(?:only\s+|just\s+|barely\s+|less\s+than\s+)?(?:an?|one)\s+hand['’]?s?[- ](?:breadth|width)\b(?:\s+away(?=\s+from))?", "just a few centimeters"),
    (r"\b(?:only\s+|just\s+|barely\s+)?(?:an?|one)\s+(?:finger['’]?s?|hair['’]?s?)[- ](?:breadth|width)\b(?:\s+away(?=\s+from))?", "just a few millimeters"),
    (r"\b(?:at\s+)?(?:an?|one)\s+arm['’]?s?[- ]length\b", "one step")))


def el_kadar_uzak(metin: str) -> str:
    """"burying itself in the sand a hand's breadth from her boots" (gemi ustası ve kızı, 2 Ocak): ölçü olarak yazılan el kareye el çizdirir, denetçi de onu başkası sanır."""
    for kalip, yerine in _UZAKLIK:
        if yerine == "one step":          # "holds it at arm's length" kolunu uzatmaktır, uzaklık değil
            metin = re.sub(rf"(?<!\bat ){kalip.pattern}(?=\s+(?:away\s+)?from\b)", "one step", metin, flags=re.I)
        else:
            metin = kalip.sub(yerine, metin)
    return metin


_BUYUGU = {"son": ("father|dad|daddy|papa", "mother|mom|mum|mama|mommy"), "daughter": ("father|dad|daddy|papa", "mother|mom|mum|mama|mommy"), "grandson": ("grandfather|grandpa|grandad|granddad", "grandmother|grandma|granny|nana"),
           "granddaughter": ("grandfather|grandpa|grandad|granddad", "grandmother|grandma|granny|nana"), "nephew": ("uncle", "aunt|auntie"), "niece": ("uncle", "aunt|auntie")}


def evladin_buyugu(metin: str) -> str:
    """"Her father drops the bare handle and rushes to her" (gemi ustası ve kızı, 2 Ocak): kızın babası kahramandır, başka bir adam sanılınca kişi soruları düşüyordu."""
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or not kisiler or kisiler[0][0] or kisiler[0][2] not in ("E", "D"):
        return metin
    evlatlar = [k for k in kisiler[1:] if k[1].split()[-1].lower() in _BUYUGU]
    sozler = {_BUYUGU[k[1].split()[-1].lower()][kisiler[0][2] == "D"] for k in evlatlar}
    if len(sozler) != 1 or any(re.search(rf"\b(?:{next(iter(sozler))})\b", t, re.I) for t in yanlar.values()) or re.search(rf"\b(?:{next(iter(sozler))})\b", kisiler[0][3], re.I):
        return metin
    soz, ad = next(iter(sozler)), kisiler[0][1]
    if re.search(r"(?:man|woman|boy|girl|person|lady)$", ad):          # "whispers in the man's ear" babasını söylemez
        return metin
    for c in sahneler:
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak)]:
            c[n] = re.sub(rf"\b(?:(H)is|(H)er|his|her)\s+(?:{soz})\b(?=['’]s\b|\s|[,.;!?])(?!\s+(?:and|once|had|used|in\s+the\s+photo)\b)(?!['’]s\s+(?:\w+\s+)?(?:photo\w*|portrait|picture|letters?|voice|grave|memory)\b)",
                          lambda m: m[0] if re.search(r"\b(?:remembers?|thinks?|memor(?:y|ies)|photo\w*|portrait|picture|letter|voice|grave|watch|ring|like|late|dead)\b[^,;]*$", c[n][:m.start()], re.I) else f"{'The' if m[1] or m[2] else 'the'} {ad}", c[n])
    return " ||| ".join(" ".join(c) for c in sahneler)


_KABI = r"cylinder|jar|pot|box|case|bottle|vase|bowl|dome|vial|tube|capsule|flask|tin|crate|basket|cage|chest|pouch|bag|sack|bucket|tank|glass"


def kabiyla_anilan(metin: str) -> str:
    """"the seedling, a tiny green seedling in a clear glass cylinder ... A gust slams into her, tearing the cylinder from her gloves" (Mars'taki fidan, 2 Ocak): yalnız kabıyla anılan eşyanın tarifi sahnede yoktu, silindir boş çiziliyordu."""
    from otonom_kim import _filmi, _olay_mi

    tarifler = {m[0] for m in re.finditer(r"\bKey object:\s+[^.!?|]+[.!?]", metin)}
    if len(tarifler) != 1:
        return metin
    tarif = next(iter(tarifler))
    m = re.match(rf"Key object:\s+(?:the|an?|his|her)\s+([^,]+),[^.]*?\b(?:in|inside|under)\s+an?\s+(?:[\w-]+\s+){{0,3}}?({_KABI})\b(?=\s*[,.]|\s+(?:with|of|on|and|from)\b)", tarif, re.I)
    if not m or re.search(rf"\b{m[2]}\b", m[1], re.I):
        return metin
    sahneler, _, ortak = _filmi(metin)
    ad, kap = m[1].strip(), m[2].lower()
    if re.search(rf"\b{kap}s?\b", " ".join(x for x in sahneler[0] if not _olay_mi(x, ortak) and x != tarif), re.I):
        return metin
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        if tarif in c or any(re.search(rf"\b{re.escape(ad.split()[-1])}\b", c[n], re.I) for n in olay):
            continue
        n = next((n for n in olay if re.search(rf"\b(?:the|his|her)\s+(?:[\w-]+\s+)?{kap}\b(?!\s+of\b|['’-])", c[n], re.I)), None)
        if n is not None:
            c[n] = re.sub(rf"(\b(?:the|his|her)\s+(?:[\w-]+\s+)?{kap}\b)", rf"\1 with the {ad}", c[n], count=1, flags=re.I)
            c.insert(olay[0], tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


_GORUNEN_YERI = (r"anger|rage|fury|smile|frown|grin|laugh|laughter|scowl|gaze|stare|glare|expression|face|eyes?|eyebrows?|hands?|fingers?|arms?|lips|jaw|mouth|shoulders?|head|knees?|legs?|foot|feet|boots?|shoes?|sleeve|cheeks?|chest|breath|tears?|hair|beard|back|body|"
         r"patience|fear|joy|sadness|pride|surprise|face")


def _tarifi_gelsin(c: list[str], ad: str, tarif: str, ortak: set[str]) -> bool:
    """Yan kişinin tarifini sahnenin ilk olay cümlesinin önüne koyar; ikiden çok yan kişi olmaz."""
    from otonom_kim import _olay_mi

    var = [z for z in c if re.match(r"(?:Second|Third)\s+character:", z)]
    if len(var) > 1 or any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(ad)}\b", z, re.I) for z in var):
        return False
    c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{'Third' if var else 'Second'} character: {tarif}")
    return True


def sahibi_gorunen(metin: str) -> str:
    """"The senator's anger drains away. He kneels beside them" (mozaik ustası, köle kız ve senatör, 2 Ocak): yalnız öfkesi, gülüşü ya da çizmesi anılan kişi sahneye yazılmıyordu; ardından gelen "he" de odur."""
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or not kisiler:
        return metin
    for a, ad, cins, t in [k for k in kisiler if k[0]]:
        kalip = re.compile(rf"^The\s+{re.escape(ad)}['’]s\s+(?:[\w-]+\s+){{0,2}}?(?:{_GORUNEN_YERI})\b", re.I)
        for c in sahneler:
            olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
            if not (yeri := [n for n in olay if kalip.match(c[n])]):
                continue
            # kahramanla aynı cinstense "he" ikisine de uyar
            if kisiler[0][0] == "" and kisiler[0][2] in (cins, "") and cins:
                # "He" ancak yüzü ya da duygusu anlatılan kişidir: "A small hand puts a marble into it. He rolls it" alanı, "The trapped man's boot is stuck fast. He cuts the laces" kurtaranı söyler
                for n in [n for n in yeri if re.match(rf"The\s+{re.escape(ad)}['’]s\s+(?:[\w-]+\s+){{0,2}}?(?:anger|rage|fury|smile|frown|grin|laugh|laughter|scowl|gaze|stare|glare|expression|face|eyes?|eyebrows?|lips|jaw|breath|tears?|cheeks?)\b", c[n], re.I)]:
                    if n + 1 in olay and (z := re.match(r"(He|She)\s+(?=(?:\w+ly\s+)?[a-z]+s\b)", c[n + 1])) and (z[1] == "He") == (cins == "E"):
                        c[n + 1] = f"The {ad} {c[n + 1][z.end():]}"
            _tarifi_gelsin(c, a, t, ortak)
    return " ||| ".join(" ".join(c) for c in sahneler)


_YAS_SIFATI = {"young": (14, 39), "younger": (5, 45), "old": (55, 120), "elderly": (55, 120), "older": (40, 120), "": (0, 120)}
_KISI_SOZLERI = {"man": ("E", 16, 120), "gentleman": ("E", 20, 120), "woman": ("D", 16, 120), "lady": ("D", 16, 120), "boy": ("E", 0, 19), "lad": ("E", 5, 22), "girl": ("D", 0, 21), "teenager": ("", 12, 20), "teen": ("", 12, 20), "youngster": ("", 3, 21)}


def yasi_cinsi_tutan(metin: str) -> str:
    """"The old lady and the young man dance alone under the bulbs" (düğün fotoğrafçısı, 2 Ocak): yaşı ve cinsi filmde yalnız bir kişiye uyuyorsa odur; damat sahneye yazılmıyor, kare iki kişi sanılıyordu."""
    from otonom_kim import _filmi, _olay_mi, _yasi_kac

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or len(kisiler) < 2 or any(not k[2] for k in kisiler):
        return metin
    olayi = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
    sozler = [y for y in _KISI_SOZLERI if not re.search(rf"\b(?:an?|another|two|three|some|other|every|no|one)\s+(?:[\w-]+\s+)?{y}s?\b", olayi, re.I)]
    if not sozler:
        return metin
    kalip = re.compile(rf"\b(the)\s+(?:(young|younger|old|elderly|older)\s+)?({'|'.join(sozler)})\b(?![-]|\s+(?:in|with|from|who)\b)", re.I)
    for c in sahneler:
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak)]:
            for m in reversed([*kalip.finditer(c[n])]):
                (cins, en_az, en_cok), (alt, ust) = _KISI_SOZLERI[m[3].lower()], _YAS_SIFATI[(m[2] or "").lower()]
                uyan = [k for k in kisiler if (not cins or k[2] == cins) and max(en_az, alt) <= _yasi_kac(k[3]) <= min(en_cok, ust)]
                if len(uyan) != 1 or not uyan[0][0] or re.search(rf"\b{m[3]}$", uyan[0][1], re.I):
                    continue
                if any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(uyan[0][0])}\b", z, re.I) for z in c):
                    continue          # tarifi sahnedeyse denetçi sözü tanır
                i = next(j for j, z in enumerate(c) if _olay_mi(z, ortak))
                if _tarifi_gelsin(c, uyan[0][0], uyan[0][3], ortak):
                    n += i <= n
                    c[n] = f"{c[n][:m.start()]}{m[1]} {uyan[0][1]}{c[n][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def kardesler(metin: str) -> str:
    """"The brothers lie on their backs" (halat köprü ustası ve kardeşi, 2 Ocak): kardeşlerin biri kahramandır, öteki sahneye yazılmıyordu."""
    from otonom_kareler import cogul
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or not kisiler or kisiler[0][0] or cogul(sahneler[0][0]):
        return metin
    kardes = [k for k in kisiler[1:] if re.search(r"\b(?:brother|sister)$", k[1])]
    if len(kardes) != 1 or kardes[0][2] != kisiler[0][2] or re.search(r"\b(?:brothers|sisters)\b", " ".join([kisiler[0][3], *yanlar.values()]), re.I):
        return metin
    soz = "brothers" if kardes[0][2] == "E" else "sisters"
    for c in sahneler:
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak)]:
            yeni = re.sub(rf"\b(the)\s+(?:two\s+|young\s+)?{soz}\b(?!['’])", rf"\1 {kisiler[0][1]} and {'his' if soz == 'brothers' else 'her'} {kardes[0][1]}", c[n], count=1, flags=re.I)
            if yeni != c[n]:
                c[n] = yeni
                _tarifi_gelsin(c, kardes[0][0], kardes[0][3], ortak)
                break
    return " ||| ".join(" ".join(c) for c in sahneler)
