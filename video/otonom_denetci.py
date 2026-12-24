"""Çizilen ilk kareyi sahnenin kendi metniyle karşılaştıran denetçi.

DINOv2 benzerliği (otonom_kareler.olcer_yukle) kahramanın aynı kaldığını görür, sahnenin çizilip çizilmediğini görmez: yüzlerce askerin
gemi çektiği sahnede yalnız kahraman, denizde yürüyen adam iskelede, köpeği kucaklayan adam üç kollu çizildiğinde de kare geçiyordu.
Burada görüntüyü okuyan bir model aynı kareye metinden türetilen evet/hayır soruları alır; doğru cevabın olasılığı karenin notudur.
Elleri ve ayakları ayrı bir bulucu sayar: "üç kolu var mı" sorusuna model üç elli karede de hayır diyor. Notu düşük karenin önce yalnız kusuru
düzelttirilir (onarim_metni), olmazsa kare başka tohumla baştan çizilir, en iyisi seçilir. Modeller diskte yoksa denetim atlanır, iş durmaz.
"""
from __future__ import annotations

import re

import otonom_kareler as k

MODEL = "Qwen/Qwen3.5-4B"           # Apache 2.0
MODEL_SURUM = "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"
EL_MODEL = "IDEA-Research/grounding-dino-base"           # Apache 2.0, 0,9 GB
EL_SURUM = "12bdfa3120f3e7ec7b434d90674b3396eccf88eb"
# Bulucuya sorulan metin, aranan adlar, güven eşiği, kutuya yazılacak adın eşiği ve kareye oranla en büyük kutu (bütün bedeni saran kutu
# sayılmaz). El: üç elli karede üçüncü el 0,35; köpeğin patisi 0,30 ile el sanıldı. Ayak: üç ayaklı pod karesi ve ayağı kopyalanmış 16
# karenin 14'ü yakalandı, 80 sağlam karede yanlış alarm yok; 0,18'de başlıyor (24 Aralık ölçümü).
SAYIM = {"el": ("a human hand. a person.", re.compile("hand"), 0.33, 0.2, 0.08),
         "ayak": ("a foot. a shoe. a boot. a person.", re.compile("foot|shoe|boot"), 0.22, 0.15, 0.03)}
KENAR = (640, 960)                  # 704x1280 kare bu kutuya küçültülür; el ve göz sayısı bu boyda okunuyor

EYLEM = 'Does this image show what this sentence describes? "{}"'
KAC_KISI = {1: "Is there exactly one person in this image?", 2: "Are there exactly two people in this image?"}
TEK_GOZ = "Does the {} have exactly one eye?"
SARKAN_KOL = "One arm of the {} holds {}. Is another arm of the same {} hanging down free at the side of the body?"
# 24 Aralık'ta gerçek karelerde ölçüldü. Eylem: 0,45'in altında kalan 11 karenin her birinde cümlenin bir parçası gerçekten eksikti (askerler,
# at sürüsü, açılan sandık, geriye bakış). Kişi sayısı: sağlam karelerde en az 0,76, fazla kişili karede 0,00. Sarkan kol: üç kollu karede 0,84,
# 17 sağlam karede en çok 0,65. Göz: iki gözlü robotta 0,00, tek gözlüde en az 0,66.
AYNI = ("Keep everything else exactly the same: the same {} with the same face and the same clothes, the same objects, the same camera angle, "
        "the same background and the same light.")
# Kandinsky klibin son karesini de alabiliyor. Balıkçının son sahnesinde ilk kare binanın ince bir şeridini gösteriyordu; kamera sağa
# açılınca model oraya başka bir iskele uydurdu, kamera dönünce bina geri geldi. Son kare aynı çekimin birkaç saniye sonrasıdır: ana görsel
# verilmezse binanın kapısı değişti, "yalnız mekân için" denmezse kamera ana görseldeki uzaklığa çekildi (24 Aralık denemesi).
SON_KARE = ("The same shot a few seconds later, with the same lens, the same framing and the same distance to the camera as the first reference "
            "image. The same {} with the same face, hair and clothes, now in the next moment of the action, in a new natural pose:")
SON_YER = ("The second reference image only shows what the place looks like: wherever that part of the place comes into the frame, its buildings, "
           "doors and objects look exactly like there.")
SON_AYNI = "The place, the objects, the weather and the light stay exactly the same as in the first reference image."
ESIK = {"eylem": 0.45, "kisi": 0.60, "kol": 0.25, "goz": 0.50, "el": 0.5, "ayak": 0.5}
# Boşta duran ayakkabı ayak sayılır: "steps over a pair of old shoes", "muddy boots by the door". Giyilen ayakkabıda sayım yapılır.
_AYAKKABI = r"(?:shoe|boot|sandal|slipper|sneaker|skate)s?"
_BOS_AYAKKABI = re.compile(
    rf"(?<!wears a )(?<!wearing a )(?<!\bin a )(?<!\binto a )\b(?:(?:pairs?|rows?|piles?|racks?|full)\s+of|empty|single|lone|lost|abandoned|discarded|forgotten|"
    rf"(?:hold|pick|find|grab|throw|lace|carr[iy]|polish|repair|clean)(?:e?s|ing)(?:\s+up)?|"
    rf"(?:pull|take|tak|kick|put|slip|tug)(?:s|ing|ting|ping|ging)\s+(?:on|off))\s+(?:[\w-]+\s+){{0,3}}?{_AYAKKABI}\b"
    rf"|\b{_AYAKKABI}\s+(?:lies?|lying|floats?|floating|hanging|left\s+(?:by|on|in|at|behind)|(?:by|beside|under|near|next\s+to)\s+(?:the|an?)|"
    r"shop|store|box|rack)\b", re.I)
_GIYSI = re.compile(r"\b(?:wear\w*|wore|dressed|clad|his|her|their)\b", re.I)
_PATILI = re.compile(rf"\b(?:{'|'.join(' '.join(adlar for *_, adlar in k.HAYVANLAR).split())}|pig|boar|elephant|monkey|ape|gorilla|chimpanzee|"
                     r"crocodile|alligator|lizard|turtle|rhino|hippo|giraffe|zebra|kangaroo|koala|panda|dinosaur|dragon)s?\b", re.I)
_HAYVAN_FIIL = re.compile(r"\b(?:he|she|they|and|then|\w+ly)\s+(?:duck|bear|crane|ram|badger|hound)s?\b|"
                          r"\b(?:duck|bear|crane|ram|badger|hound)s?\s+(?:the|an?|his|her|under|down|behind|into|below|beneath|through|past|low)\b", re.I)
_INSANLAR = (r"man|woman|boy|girl|child|men|women|boys|girls|children|brothers?|sisters?|twins|person|teenager|lady|gentleman|"
             r"grand(?:father|mother|pa|ma|son|daughter)|father|mother|son|daughter|soldier|commander|sultan|king|queen|prince|princess|"
             r"knight|fisherman|sailor|farmer|doctor|nurse|detective|astronaut|shepherd|keeper|worker|student|teacher|scientist|firefighter|"
             r"courier|pilot|driver|baker|chef|cook|officer|engineer|mechanic|captain|hunter|miner|diver|climber|hiker|cyclist|boxer|dancer|"
             r"singer|musician|pianist|violinist|painter|artist|tailor|blacksmith|carpenter|watchmaker|librarian|warrior|samurai|pirate|monk|"
             r"nun|priest|widow|clown|magician|thief")
# "Elif, twelve years old, ..." insandır; "an oak tree 300 years old" değil
_INSAN = re.compile(rf"\b(?:{_INSANLAR})\b|^(?!(?:an?|the)\b).*\byears? old\b", re.I)
# İnsanı anlatan öbür adlar. Kahramanda yalnız kendi adıysa insan sayılır: "a Viking longship" gemidir. "-er" ile biten her sözcüğü kişi sanan
# desen bırakıldı: sözlükteki 1.600 eşya, sıfat ve fiilin ("trousers", "dinner", "her", "flickers") 1.150'si kişi çıkıyor, o sahnede soru
# sorulmuyordu.
_MESLEK = (r"[a-z]{3,}(?:woman|women|keeper|maker)|(?!human|german|roman|norman|ottoman|talis|speci|abdo|regi|snow)[a-z]{3,}(?:man|men)|cow(?:boy|girl)|teen|"
           r"(?!(?:(?:co)?ex|ins|ass|cons|res|pers|enl|(?:un)?tw|wa|wr|he?|mo|jo|gr|subs|des|(?:check|play|wish|short|guest)?l|m|f)ist)[a-z]{2,}ist|"
           r"youth|youngster|kid|elder|grandparent|bride|groom|uncle|aunt|nephew|niece|cousin|orphan|beggar|vagabond|nomad|merchant|actress|waitress|hostess|stewardess|seamstress|empress|duchess|duke|lord|heir|"
           r"wizard|witch|ninja|samurai|viking|assassin|spy|agent|thug|surgeon|medic|paramedic|judge|hermit|scholar|poet|dervish|imam|sheikh|"
           r"bedouin|ballerina|acrobat|athlete|lifeguard|lumberjack|maid|chef|guide|pilgrim|refugee|villain|superstar|apprentice|coach|referee|"
           r"peasant|guard|adult|accountant|burglar|bandit|crook|bouncer|"
           r"waiter|actor|archer|explorer|photographer|reporter|lawyer|banker|programmer|hacker|gamer|runner|wrestler|footballer|swimmer|skateboarder|"
           r"surfer|rapper|drummer|teenager|travell?er|trader|butcher|gardener|woodcutter|stonecutter|professor|philosopher|writer|author|inventor|"
           r"potter|weaver|emperor|messenger|gambler|barber|hairdresser|sculptor|janitor|cleaner|butler|conductor|juggler|jester|biker|rower|skater|"
           r"skier|intruder|robber|prisoner|gladiator|leader|manager|director|minister|mayor|senator|governor|president|killer|murderer|attacker|"
           r"walker|jogger|fighter|volunteer|lover|inspector|investigator|civilian|dealer|smuggler|kidnapper|raider|looter|poacher|trapper|physician|"
           r"politician|protester|shooter|sniper|buyer|customer|instructor|trainer|teller|storyteller|seller|vendor|visitor|survivor|rescuer|comedian|"
           r"supervisor|prosecutor|collector|historian|ranger|builder|labou?rer|contractor|plumber|electrician|technician|welder|carver|healer|sorcerer|"
           r"preacher|performer|entertainer|spectator|viewer|onlooker|bystander|pedestrian|commuter|shopper|usher|bartender|receptionist|cashier|"
           r"caretaker|babysitter|carer|trooper|commando|crusader|conqueror|marauder|outsider|foreigner|settler|villager|islander|commoner|wanderer|"
           r"adventurer|camper|golfer|sprinter|racer|navigator|mariner|rower|paddler|kayaker|undertaker|digger|executioner|interpreter|translator|"
           r"announcer|presenter|veterinarian|magistrate|clerk|porter|bellboy|sweeper|roofer|logger|reaper|helper|partner|competitor|opponent|rival|enemy")
# Sahnede tarifi verilmemiş biri, aynadaki ya da resimdeki bir yüz varsa kaç kişi görüneceği bilinmez
_KISI_ADI = (rf"(?:(?:{_INSANLAR}|{_MESLEK})s?|strangers?|figures?|silhouettes?|neighbou?rs?|riders?|passengers?|crew|friends?|wife|husband|"
             r"baby|babies|infant|toddler|ghost|(?:his|her|its) double|clone|saints?|angels?|superhero\w*|someone|somebody|others|two of them|"
             r"mannequins?|scarecrow|suits? of armou?r|mirror\w*|statues?|sculptures?|murals?|billboards?|portraits?|photo\w*|paintings?|painted faces?|"
             r"posters?)")
_BASKA_KISI = re.compile(rf"\b{_KISI_ADI}\b|\ba (?:\w+ )?(?:hand|arm|voice)\b|\b(?:his|her|own|face)\b[^.,]*\breflect\w*", re.I)
_YANINDA = re.compile(rf"\b(?:and|with|holding|carrying|hugging|beside)\s+(?:his|her|an?|the)\s+(?:[\w-]+\s+){{0,2}}{_KISI_ADI}\b", re.I)


def _insan(tarif: str) -> int:
    """Tarifin anlattığı insan sayısı: hayvan, robot ve belirsiz kahraman 0."""
    ilk = (k._cumleler(tarif) or [""])[0]
    if not (_INSAN.search(ilk) or re.search(rf"\b(?:{_MESLEK})$", k._ad_obegi(tarif), re.I)) or k.gercek_beden(tarif) or k._makine(k.ANATOMI, tarif) != k.ANATOMI:
        return 0
    if not k.COGUL.match(ilk):
        return int(not _YANINDA.search(ilk))        # "a young mother holding her baby son" tek kişi değildir
    return 2 if re.match(r"(?:Two|Twin|A (?:pair|couple))\b", ilk, re.I) else 0


def _baskasi(bas: str, ozel: str, ikinci: str = "") -> bool:
    """Kahraman ve ikinci kişi dışında biri ya da insana benzeyen bir şey (heykel, resim, ayna) görünebilir mi."""
    dunya = " ".join(k._cumleler(bas)[1:])
    adlar = {k._ad(bas), k._ad(bas).removesuffix("s"), k._ad(ikinci), *re.findall(r"\w+", re.split(r",", ikinci)[0].lower())}
    kadin, erkek = (re.search(p, bas, re.I) for p in (r"\b(?:she|her)\b|\b(?:woman|girl)\b", r"\b(?:he|his)\b|\b(?:man|boy)\b"))
    # "He sees her at the end of the pier": kahramanın olmayan zamir başka birini gösterir
    zamir = not ikinci and ((erkek and not kadin and re.search(r"\b(?:she|her)\b", ozel, re.I)) or
                            (kadin and not erkek and re.search(r"\b(?:he|him|his)\b", ozel, re.I)))
    return bool(zamir or k.INSANLAR.search(f"{ozel} {dunya}") or _BASKA_KISI.search(dunya)
                or any(m[0].lower() not in adlar or re.search(r"\b(?:an|a|another)\s+(?:[\w-]+\s+){0,2}$", ozel[:m.start()], re.I)
                       for m in _BASKA_KISI.finditer(ozel)))        # "carries an old man" kahraman olan "man" değildir


def _ayak_sayilir(bas: str, ozel: str) -> bool:
    """Kadrajda hayvan patisi ya da boşta duran ayakkabı yoksa; ikisi de ayak sayılır. Kahramanın giydiği ("a pair of old boots") boşta değildir."""
    yer = " ".join(c for c in k._cumleler(bas)[1:] if not _GIYSI.search(c))
    metin = _HAYVAN_FIIL.sub(" ", f"{bas} {ozel}")          # "he ducks under the beam, bears the weight"
    return not (_BOS_AYAKKABI.search(f"{yer} {ozel}") or _PATILI.search(metin) or k.SURU.search(metin))


def _kisi_sorulari(n: int, hayvan: bool = False, ayak: bool = True) -> list[tuple[str, str | int, bool]]:
    # Hayvanın patisi de el ve ayak sayılabiliyor
    return [("kisi", KAC_KISI[n], True)] + ([] if hayvan else [("el", 2 * n, True)] + [("ayak", 2 * n, True)] * ayak)


def ana_sorulari(bas: str) -> list[tuple[str, str | int, bool]]:
    """Ana görselin soruları, (tür, soru, doğru cevap evet mi): kusuru bütün sahnelere kopyalanır. "el" ve "ayak" türünde
    soru, en çok kaç el ya da ayak görünebileceğidir."""
    kahraman = (k._cumleler(bas) or [""])[0]
    s = _kisi_sorulari(n, ayak=_ayak_sayilir(bas, "")) if (n := _insan(bas)) and not _baskasi(bas, "") else []
    if k._makine(k.ANATOMI, bas) != k.ANATOMI and k.TEK_GOZ.search(kahraman) and len(re.findall(r"\beyes?\b", bas, re.I)) == 1:
        s.append(("goz", TEK_GOZ.format(k._ad(bas)), True))
    return s


def sahne_sorulari(bas: str, ozel: str, ikinci: str = "") -> list[tuple[str, str | int, bool]]:
    """Sahnenin soruları. Ayrıntı planında kahraman görünmeyebilir: yalnız ayrıntının kendi hareketi sorulur, kahramanın koşusu değil."""
    if not bas:         # tek sahnelik işte tarif olaydan ayrılamaz: ilk cümle kahramanın boyunu anlatır
        return []
    ozel = k.tek_olcek(ozel, bas)
    eylem = next(iter(k.olaylar(ozel)), "")
    if yakin := "outside the frame" in k.kadraj(ozel, bas):          # yakın kadrajda görünmeyen ayaklar ve zemin sorulmaz
        eylem = k._ustu(eylem) or eylem
    s = [("eylem", EYLEM.format(eylem.replace('"', "'")), True)] if eylem else []
    if k._kadraj_no(ozel, bas) == k.AYRINTI:
        kahramanin = re.match(rf"(?:\w+,?\s+)?(?:he|she|they|it|the\s+(?:[\w-]+\s+)?{re.escape(k._ad(bas))})\b", eylem, re.I)
        return [] if kahramanin else s
    sayi, ek = _insan(bas), _insan(ikinci) if ikinci else 0
    belli = sayi and (not ikinci or ek or k.gercek_beden(ikinci))       # ikinci karakterin insan mı hayvan mı olduğu bilinmiyorsa sorulmaz
    if belli and sayi + ek in KAC_KISI and not _baskasi(bas, ozel, ikinci):
        s += _kisi_sorulari(sayi + ek, bool(ikinci and not ek), not yakin and _ayak_sayilir(bas, ozel))
    if ikinci and (adi := k.kucaktaki(bas, ozel, ikinci)):
        s.append(("kol", SARKAN_KOL.format(k._ad(bas), adi, k._ad(bas)), False))
    return s


def son_kare_metni(bas: str, ozel: str, son: str, ikinci: str = "", ana: bool = True) -> str:
    """Çekimin birkaç saniye sonrasını, ilk kareye (ve ana görsele) bakarak çizdiren metin; olayı bilinmeyen sahnede "".
    ana: ikinci referans ana görseldir, yalnız mekân için bakılır."""
    olay = k.olaylar(k.tek_olcek(ozel, bas))[:2]
    if not bas or not olay:
        return ""
    ad = (k._ad(bas) or "character") + (f" and the same {k._ad(ikinci)}" if ikinci else "")
    return " ".join(x for x in (SON_KARE.format(ad), *olay, SON_YER if ana else "", SON_AYNI, son) if x)


def notu(dogru: list[float], soru: list[tuple[str, str | int, bool]]) -> tuple[float, bool]:
    """(karenin notu, bütün eşikleri geçti mi). dogru: her sorunun doğru cevabının olasılığı."""
    return (sum(dogru) / len(dogru) if dogru else 1.0), all(p >= ESIK[tur] for p, (tur, _, _) in zip(dogru, soru))


def kusur(dogru: list[float], soru: list[tuple[str, str | int, bool]]) -> int | None:
    """Eşiğinin en çok altında kalan sorunun sırası; hepsi geçtiyse None."""
    return min((i for i, p in enumerate(dogru) if p < ESIK[soru[i][0]]), key=lambda i: dogru[i] - ESIK[soru[i][0]], default=None)


def onarim_metni(bas: str, soru: tuple[str, str | int, bool], ikinci: str = "") -> str:
    """Kusurlu kareye bakılarak yalnız kusuru düzelttiren metin; yüz, duruş ve yer aynı kalır."""
    tur, ne, _ = soru
    ad, iki = k._ad(bas) or "character", ne in (4, KAC_KISI[2])
    if tur == "eylem":
        ne_olsun = f"Change the image so that it shows this: {ne[ne.index(chr(34)) + 1:-1]}"
    elif tur == "goz":
        # "Remove the other eye" iki gözü de sildi; gözün tarifi yazılmayınca kehribar göz beyaz oldu
        renk = m[1].strip() + " " if (m := k.TEK_GOZ.search(bas)) and m[1] else ""
        ne_olsun = f"Replace the two eyes of the {ad} with one single large {renk}eye in the middle of its face."
    elif tur == "kisi":
        # "Exactly two people, remove every other person" üç denemede üç kez fazla adamla birlikte çocuğu da sildi
        kalan = f"The {ad} and the {k._ad(ikinci)}" if ikinci else f"The two {ad}"
        ne_olsun = (f"{kalan} both stay exactly where they are. Erase only the third person." if iki else
                    f"The {ad} is the only person in the image. Remove every other person.")
    elif tur == "kol":
        ne_olsun = (f"The {ad} holds {re.search(r'holds (.+?)[.] Is ', ne)[1]} with both arms, both hands clasped over it. "
                    "Remove the third arm that hangs down at the side of the body.")
    else:
        # "Both feet clearly visible in their shoes" yazınca iki ayak hep göründü ama ayakkabı altı denemenin üçünde renk değiştirdi
        uzuv, uc = ("arm", "hand") if tur == "el" else ("leg", "foot")
        ne_olsun = (f"{'Each person' if iki else f'The {ad}'} has exactly two {uzuv}s and two {'hands' if uc == 'hand' else 'feet'}. "
                    f"Remove the extra {uc} and the extra {uzuv}.")
    return f"{ne_olsun} {AYNI.format(ad + (f' and the same {k._ad(ikinci)}' if ikinci else ''))}"


def uzuv_say(kutular: list[tuple[float, list[float], str]], w: int, h: int, tur: str = "el") -> int:
    """Bulucunun kutularından görünen el ya da ayak sayısı: bütün bedeni saran kutu ve aynı uzvun ikinci kutusu sayılmaz."""
    _, adlar, esik, _, en_buyuk = SAYIM[tur]
    kutular = [(puan, kutu, ad) for puan, kutu, ad in kutular
               if adlar.search(ad) and puan >= esik and (kutu[2] - kutu[0]) * (kutu[3] - kutu[1]) <= en_buyuk * w * h]
    if any("shoe" in ad for *_, ad in kutular):         # ayakkabılı çocuğun çıplak dizi "a foot" sanıldı
        kutular = [x for x in kutular if "shoe" in x[2]]
    uzuvlar = []
    for _, (x0, y0, x1, y1), _ in sorted(kutular, reverse=True):
        alan = (x1 - x0) * (y1 - y0)
        kesisim = (max(0, min(x1, a1) - max(x0, a0)) * max(0, min(y1, b1) - max(y0, b0)) / min(alan, (a1 - a0) * (b1 - b0))
                   for a0, b0, a1, b1 in uzuvlar)
        if all(o < 0.5 for o in kesisim):
            uzuvlar.append((x0, y0, x1, y1))
    return len(uzuvlar)


def _modeller(cihaz: str):
    import torch
    from transformers import AutoModelForImageTextToText, AutoModelForZeroShotObjectDetection, AutoProcessor

    return (AutoProcessor.from_pretrained(MODEL, revision=MODEL_SURUM),
            AutoModelForImageTextToText.from_pretrained(MODEL, revision=MODEL_SURUM, dtype=torch.bfloat16).to(cihaz).eval(),
            AutoProcessor.from_pretrained(EL_MODEL, revision=EL_SURUM),
            AutoModelForZeroShotObjectDetection.from_pretrained(EL_MODEL, revision=EL_SURUM).to(cihaz).eval())


def denetci_yukle(cihaz: str):
    """(görsel, sorular) -> [doğru cevabın olasılığı]; modeller diskte yoksa ya da açılamazsa None."""
    try:
        import torch

        isle, model, el_isle, el_model = _modeller(cihaz)
        evet, hayir = ([isle.tokenizer.encode(x, add_special_tokens=False)[0] for x in (y, y.lower(), " " + y)] for y in ("Yes", "No"))
    except Exception as exc:
        print(f"[otonom_denetci] denetim atlandı: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
        return None

    def uzuvlar(g, tur: str) -> int:
        metin, _, _, ad_esigi, _ = SAYIM[tur]
        girdi = el_isle(images=g, text=metin, return_tensors="pt").to(cihaz)
        r = el_isle.post_process_grounded_object_detection(el_model(**girdi), girdi.input_ids, threshold=0.2, text_threshold=ad_esigi,
                                                           target_sizes=[g.size[::-1]])[0]
        return uzuv_say(list(zip(r["scores"].tolist(), r["boxes"].tolist(), r["text_labels"])), *g.size, tur)

    def evet_mi(g, soru: str) -> float:
        mesaj = [{"role": "user", "content": [{"type": "image", "image": g}, {"type": "text", "text": soru + " Answer with one word: Yes or No."}]}]
        girdi = isle.apply_chat_template(mesaj, tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt",
                                         enable_thinking=False).to(cihaz)
        p = model(**girdi).logits[0, -1].float().softmax(-1)
        e, h = p[evet].sum().item(), p[hayir].sum().item()
        return e / (e + h + 1e-9)

    def sor(gorsel, soru: list[tuple[str, str | int, bool]]) -> list[float]:
        g = gorsel.convert("RGB")
        kucuk = g.copy()
        kucuk.thumbnail(KENAR)
        dogru = []
        with torch.inference_mode():
            for tur, s, evet in soru:
                if tur in SAYIM:
                    dogru.append(float(uzuvlar(g, tur) <= s))
                else:
                    p = evet_mi(kucuk, s)
                    dogru.append(p if evet else 1 - p)
        return dogru

    return sor
