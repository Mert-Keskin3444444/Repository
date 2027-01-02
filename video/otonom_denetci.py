"""Çizilen ilk kareyi sahnenin kendi metniyle karşılaştıran denetçi.

DINOv2 benzerliği (otonom_kareler.olcer_yukle) kahramanın aynı kaldığını görür, sahnenin çizilip çizilmediğini görmez: yüzlerce askerin
gemi çektiği sahnede yalnız kahraman, denizde yürüyen adam iskelede, köpeği kucaklayan adam üç kollu çizildiğinde de kare geçiyordu.
Burada görüntüyü okuyan bir model aynı kareye metinden türetilen evet/hayır soruları alır; doğru cevabın olasılığı karenin notudur.
Elleri ve ayakları ayrı bir bulucu sayar: "üç kolu var mı" sorusuna model üç elli karede de hayır diyor. Notu düşük karenin önce yalnız kusuru
düzelttirilir (onarim_metni), olmazsa kare başka tohumla baştan çizilir, en iyisi seçilir. Modeller diskte yoksa denetim atlanır, iş durmaz.
"""
from __future__ import annotations

import functools
import math
import re

import otonom_kareler as k
from otonom_islak import islak_sorusu
from otonom_netlik import _BUYUK_HAYVAN, _KUCAGA_KALKAN

MODEL = "Qwen/Qwen3.5-4B"           # Apache 2.0
MODEL_SURUM = "851bf6e806efd8d0a36b00ddf55e13ccb7b8cd0a"
EL_MODEL = "IDEA-Research/grounding-dino-base"           # Apache 2.0, 0,9 GB
EL_SURUM = "12bdfa3120f3e7ec7b434d90674b3396eccf88eb"
# Bulucuya sorulan metin, aranan adlar, güven eşiği, kutuya yazılacak adın eşiği ve kareye oranla en büyük kutu (bütün bedeni saran kutu
# sayılmaz). El: üç elli karede üçüncü el 0,35; köpeğin patisi 0,30 ile el sanıldı. Ayak: üç ayaklı pod karesi ve ayağı kopyalanmış 16
# karenin 14'ü yakalandı, 80 sağlam karede yanlış alarm yok; 0,18'de başlıyor (24 Aralık ölçümü).
SAYIM = {"el": ("a human hand. a person.", re.compile("hand"), 0.33, 0.2, 0.08),
         "ayak": ("a foot. a shoe. a boot. a person.", re.compile("foot|shoe|boot"), 0.22, 0.15, 0.03)}
# Hayvanlı sahnede el hiç sayılmıyordu, pati el sanılıyordu. Patinin adı da sorulunca ikisi ayrıldı: kediyi seven kadının üçüncü eli bulundu (0,27), hayvanlı düzgün karelerde
# yanlış alarm yok (197. deneme, 31 Aralık).
PATILI = "patili"
PATILI_METIN = "a human hand. an animal paw. a person."
# Üçüncü kol: iki kişilik sahnede birinin üç eli, ötekinin görünmeyen eliyle toplam dördü geçmez; Qwen'in "ikiden çok kolu mu var" cevabı da
# bozukla sağlamı ayırmadı. Poz modelinin bilekleri ayırıyor (28 Aralık): bileğine en uzak el, el boyunun katı olarak, iki kişilik 45 sağlam
# karede en çok 0,55, üç kollu 9 karenin 6'sında 1,35 ve üstü; tek kişilik karelerde üç elli bisikletliyi de buldu. Eller SAYIM'dan düşük
# eşikle aranır: fazla eller 0,26-0,30 alıyor, dalgıcın belindeki çanta 0,22.
POZ_MODEL = "usyd-community/vitpose-plus-base"          # Apache 2.0, 0,5 GB
POZ_SURUM = "92be54d7a29e42fad47b6e2ca01dd9e685a61e0d"
INSAN_MODEL = "facebook/sam2.1-hiera-base-plus"         # Apache 2.0, 0,3 GB: insanı saçına kadar arka plandan ayırır (runpod/doku_tazele.py)
INSAN_SURUM = "b7320756a13354e7530a63935656d35b2f91a290"
BILEK = {"el": 0.25, "gizli": 0.2, "uzak": 0.9}
KENAR = (640, 960)                  # 704x1280 kare bu kutuya küçültülür; el ve göz sayısı bu boyda okunuyor

EYLEM = 'Does this image show what this sentence describes? "{}"'
# Üçüncü kol (09:00 videosu, 2 Ocak): yakın çekimde kişi ve el hiç sorulmuyordu. Üç elli dört karede "evet" 0,62-0,76, sağlam dört karede 0,05-0,15. "Are there more than two human hands" (0,32-0,80) ayırmadı.
IKI_KISI_ELI = "Do the hands in this image belong to two different people?"
KAC_KISI = {1: "Is there exactly one person in this image?", 2: "Are there exactly two people in this image?"}
# Görüntülü aramada kahraman ikiye katlanınca hiçbir soru yakalamıyordu: ekrandaki yüz sayıyı şaşırttığı için kişi sorusu hiç sorulmuyordu. Bu söz dokuz çizimde
# tek kadınlı dört kareye 0,75-0,96, iki kişili dördüne 0,12-0,25, önde yalnız eli görünen birine 0,65 verdi (2 Ocak)
ODADA_TEK = "Is there exactly one person in the room, not counting the face on the {} screen?"
# Aynalı odada kişi hiç sayılmıyordu. 15 çizimde ölçüldü (2 Ocak): iki gerçek adam 0,01-0,11, aynada yansıyan tek kişi 0,59-0,87; yüzün yakın planında 0,38'e iniyor, orada sorulmaz
AYNADA_TEK = "Is there exactly one person in the room, not counting reflections in the mirror?"
# Dünyada heykel ya da duvarda fotoğraf varsa kişi hiç sayılmıyordu. On iki çizimde ölçüldü (2 Ocak): heykelin yanında tek adam 0,73-0,93, iki adam 0,09-0,10
HEYKELDEN_BASKA_TEK = "Is there exactly one living person in this image, not counting the statue?"
DUVARDAKINDEN_BASKA_TEK = "Is there exactly one person in the room, not counting the photographs on the wall?"
# Duvardaki fresk de öyle: kadın ve melek freskli odada tek kişi 0,96, iki kadın 0,05 aldı; "not counting the painting on the wall" ve düz soru daha az ayırdı (2 Ocak)
RESIMDEKINDEN_BASKA_TEK = "Is there exactly one living person in this image, not counting the figures painted on the wall?"
# Gelinlikçideki ya da terzideki manken (2 Ocak, 12 çizim): tek kişi 0,96-0,97, iki kişi 0,03
MANKENDEN_BASKA_TEK = "Is there exactly one living person in this image, not counting the mannequins?"
UC_KISI = "Are there exactly three people in this image?"
TEK_GOZ = "Does the {} have exactly one eye?"
# Yandan görünen tek gözlü robota "exactly one eye" 0,36 verdi; bu soruda tek gözlü on karenin en yükseği 0,12, iki gözlü beş karenin en düşüğü 0,73
IKI_GOZ = "Does the {} have two eyes?"
SARKAN_KOL = "One arm of the {} holds {}. Is another arm of the same {} hanging down free at the side of the body?"
# 24 Aralık'ta gerçek karelerde ölçüldü. Eylem: 0,45'in altında kalan 11 karenin her birinde cümlenin bir parçası gerçekten eksikti (askerler,
# at sürüsü, açılan sandık, geriye bakış). Kişi sayısı: sağlam karelerde en az 0,76, fazla kişili karede 0,00. Sarkan kol: üç kollu karede 0,84,
# 17 sağlam karede en çok 0,65. Göz: iki gözlü robotta 0,00, tek gözlüde en az 0,66.
AYNI = ("Keep everything else exactly the same: the same {} with the same face and the same clothes, the same objects, the same camera angle, "
        "the same background and the same light.")
# Kandinsky klibin son karesini de alabiliyor: aynı çekimin birkaç saniye sonrası. Bina iki karede aynı pikselde değilse model onu klip
# boyunca oraya sürükler: balıkçıda depo 453. pikselden 378'e kaydı, kapısı ve çatısı sonradan belirdi (25 Aralık, gerçek kart). Kamerayı
# kaydıran, ikinci referans olarak verilen ana görseldi; yalnız ilk kareye bakılınca bina, sandal ve basamaklar yerinde kaldı.
# "Its buildings, doors and objects" yazınca boş buğday tarlasına ev çizildi: bu metinde olmayabilecek hiçbir şeyin adı geçmez. "Medium
# close-up" gibi bir ölçek de yazılmaz, yatay kare ikiye bölündü.
SON_KARE = ("The same shot a few seconds later. The camera has not moved: the {0} is exactly as large in the frame as in the reference image, and "
            "everything behind the {0} stands at exactly the same spot. The same {1} with the same face, hair and clothes, now in the next moment of "
            "the action, in a new natural pose:")
SON_AYNI = "The light and the weather stay exactly the same."
# Oturan tilkide yukarıdaki cümle kamerayı her denemede geri çekti; kusur düzelten kalıp (AYNI) değirmeni, ayı, ağacı ve kadrajı yerinde tuttu.
# Balıkçıda ise kareyi neredeyse kopyaladı (benzerlik 0,98), bu yüzden ikinci denemedir.
SON_DUZELT = "A moment later in the same shot:"
# Koşu, yürüyüş gibi süren eylemde son kare klibi dondurur: koşan tilki verilen kareye 3. saniyede vardı, kalan iki saniyede kareler arası
# hareket 19'dan 1'e düştü. Kucağında köpekle merdivende duran balıkçıda klip sonuna kadar canlı kaldı. Süren eylemin
# listesi bitmez; bu yüzden duranlar sayılır, tanınmayan fiilde son kare çizilmez ve klip eskisi gibi yalnız ilk kareyle sürer.
def _cekimler(fiil: str) -> set[str]:
    """carry -> carry, carries, carrying; sit -> sitting; lie -> lying."""
    ucuncu = re.sub(r"(?<=[^aeiou])y$", "ie", fiil) + ("e" if re.search(r"(?:s|x|ch|sh)$", fiil) else "") + "s"
    govde = fiil[:-2] + "y" if fiil.endswith("ie") else re.sub(r"(?<=[^e])e$", "", fiil)
    cift = govde[-1] if govde == fiil and re.search(r"[^aeiou][aeiou][bdgpt]$|grin$", fiil) else ""
    return {fiil, ucuncu, govde + cift + "ing"}


_DURAN = {x for f in """stand sit kneel crouch lie rest wait lean bow hold hug embrace cradle clutch grip clasp grasp squeeze carry look gaze stare watch
    glance peer study examine inspect turn tilt lift lower raise open close shut read listen breathe inhale exhale sigh nod touch stroke caress pat press
    point wipe brush trace tip whisper speak murmur say smile grin laugh giggle cry weep sob blink wink squint frown gasp sleep wake yawn sniff smell taste
    sip drink eat chew kiss tremble shiver pick place put give offer show reveal write draw tie untie button adjust notice realize think pause freeze
    straighten relax soften tighten""".split() for x in _cekimler(f)}
# Duran fiille yol alanlar: "turns the corner", "picks up speed", "carries the box across the bridge". Kanıtlanan "carries ... up the steps" kalır
_GIDER = re.compile(r"\bspeed\b|\bstrides?\b|\bpace\b|\bfoot after\b|\bsteps? (?:closer|forward|back|toward)|\bdraw(?:s|ing)? (?:closer|near)|"
                    r"(?<!their )\bheads (?:home|for|to|toward|into|back|out|off|down|up|away|straight|north|south|east|west)\b|"
                    r"\bturn(?:s|ing)? (?:(?:down|up|at|around|round) )?(?:(?:the|a) (?:\w+ )?corner|into|onto|off)\b|"
                    r"\bcarr(?:y|ies|ying)\b[^,]*?\b(?:across|through|along|over|down|towards?|into|out|past|home|away)\b", re.I)
_BEDEN = re.compile(r"(?:eye|eyelid|eyebrow|brow|ear|nose|nostril|mouth|lip|jaw|chin|cheek|face|head|hair|beard|neck|shoulder|chest|arm|hand|finger|palm|paw|"
                    r"knuckle|tail|whisker|gaze|smile|grin|breath|tear)s?")
_FIIL_DEGIL = set("his its is as this was has always perhaps across besides sometimes towards upwards downwards backwards afterwards us hers yes".split())
_YAN = re.compile(r"[,;:]|\b(?:and|but|then|as|while|until|before|after|when)\b", re.I)
# Kahramanın türü: "about the size of a large house cat" yazılan ejderha bütün videoda kedi çizildi, hiçbir soru bunu görmüyordu (25 Aralık)
TUR = "Is the main character in this image {}?"
KARISIK = "Does the {} have the face of {} {} instead of a beak?"
# Adı iki sözcük olan tür ve canlı olmayan hayvan: "guinea pig" domuz, "sea lion" aslan değildir, "robot dog" gerçek köpek değildir
_IKILI = re.compile(r"(?:guinea|sea|prairie|red|flying|bearded|komodo|mountain|honey|polar|snow|arctic|water|robot\w*|mechanical|clockwork|toy|teddy|rocking|gummy|gingerbread|sock|stuffed|plush|paper|origami|"
                    r"stone|wooden|clay|skelet\w+|ghost\w*)$")
_TURLER = (k._HAYVAN_ADI | k._YARATIKLAR | {"centaur", "minotaur", "troll", "goblin", "fairy", "mermaid", "genie", "skeleton", "zombie", "alien", "faun", "satyr",
                                                "ogre", "werewolf", "yeti", "cyclops", "gargoyle"}) - {"droid", "automaton"}
# Kişinin üstündeki eşya: tarifte "a single" ile yazılan ikiye katlanıyor (tek tüy iki kulakta birer tüy oldu), tek örgü koşarken ikileniyor
# ("tek"); kahramanın çantası ikinci kişinin omzuna, tüyü ara plandaki kristale geçiyor ("sizma")
_TAKI = (r"satchel|handbag|backpack|rucksack|bag|pouch|scarf|hat|cap|beret|helmet|(?<!\bits )(?<!\bhis )(?<!\bher )crown|tiara|cloak|cape|feather|"
         r"goggles|glasses|spectacles|monocle|necklace|amulet|pendant|medallion|locket|medal|badge|brooch|sword|dagger|shield|quiver|earring|bow tie|tie|"
         r"headband|headphones|apron|armou?r|harness|collar|bell|umbrella|eyepatch|mask|veil|shawl")
_SAC = r"braid|plait|ponytail|pigtail|topknot|bun"
_TEK = re.compile(rf"\b(?:(?:one|a|an) (?:single|lone|solitary)|one)\s+(?:(?!and\b|with\b|eye\b)[\w-]+\s+){{0,4}}?({_TAKI}|{_SAC}|horn|antenna|tail)\b"
                  rf"|\ban?\s+(?:(?!and\b|with\b|of\b)[\w-]+\s+){{0,4}}?({_SAC})\b", re.I)
_TAKILI = re.compile(rf"\b(?:an?|his|her|its|the|one|single)\s+((?:(?!and\b|with\b|of\b|an?\b|the\b|over\b|on\b|in\b)[\w-]+\s+){{0,3}}?)({_TAKI})\b(?!-)", re.I)
# Kedi çizilen ejderhada "two feathers on the dragon" iki tüyü kaçırdı (0,04-0,27), "on the head of the character" hepsini tuttu (0,65-0,97, tek
# tüyde en çok 0,38); insanda meslek adı yetti (iki örgü 0,44, tek örgü 0,05)
FAZLA = "Are there two {} on the {}?"
SIZMA = "Can you see the {} on the {}?"
SIZMA_AYRINTI = "Can you see the {} in this image?"
# Hayvan, yaratık ya da robot kahraman karede ikileniyor (küçük bir ejderha daha, ikinci kartal); insanı kişi sayısı sorusu tutar.
# "Exactly one eagle" iki kartala 0,56 verdi, bu soru ikilenende 0,78-0,85, tek olanda 0,06-0,47 evet diyor
# Kahramanın yanındaki hayvan da ikileniyor: kadının omzuna yaslanan köpeğin yanında ikinci bir köpek oturuyordu (0,88; tek olan on karede 0,01-0,25)
IKIZ = "Can you see more than one {} in this image?"
# Karede gerçekten ikinci bir hayvan olabilir: ailesi, sürüsü, yansıması, heykeli
# Ana eşya, sahnenin eylemi onu anıyorsa karede ve kendi renginde olmalı; kaybolduğu, fırlatıldığı, saklandığı sahnede görünmeyebilir
NESNE = "Can you see {} in this image?"
# Elindeki şemsiyenin yanında ikinci bir şemsiye yerde duruyordu (26 Aralık denemesi). İki eşyalı beş kareye 0,89-0,96, tek eşyalı karelere en çok 0,56
# "evet" verildi; iki parçası görünen tek halat 0,84 aldı. Bu yüzden uzun, bölünen eşya ile çevresinde benzeri olan eşya sorulmaz.
CIFT = "Are there two {} in this image?"
_BOLUNEN = re.compile(r"(?:rope|cord|cable|chain|wire|thread|string|ribbon|hose|net|cloth|fabric|smoke|light|water|fire|flame|snow|sand|dust|blood|track|trail|path|door|gate|wall|"
                      r"bridge|rail|fence|branch|root|vine|cloud|[^s]s)$", re.I)
# "The skateboard snaps in two" (1 Ocak): iki parçası görünen kaykay iki kaykay sanılırdı
_IKIYE_BOLUNUR = re.compile(r"\b(?:snap|break|broke|split|crack|tear|torn|cut|saw|fall|shatter)\w*\s+(?:[\w'’-]+\s+){0,4}?(?:(?:in|into)\s+(?:two|half|halves|three|pieces|parts)|apart|to\s+pieces)\b|"
                            r"\b(?:two|both|the)\s+(?:broken\s+|torn\s+)?(?:halves|pieces|parts)\b", re.I)
_BASKA_ESYA = r"two|three|four|both|pair|an?\s+(?:brand\s+)?new|another|second|other|twin|identical|smaller|larger|bigger|similar|spare|matching|every|each|many|several|dozens|hundreds|rows?|piles?|stacks?|shel(?:f|ves)"
_YANSIMA = re.compile(r"\b(?:mirror\w*|reflect\w*|photo\w*|pictures?|paint\w*|posters?|drawing|murals?|screens?|copy|copies|replicas?|duplicat\w*)\b", re.I)
_YOK = re.compile(r"\b(?:lost|missing|gone|without|empty|vanish\w*|disappear\w*|search\w*|look\w* for|remember\w*|memor\w+|dream\w*|sinks?|sank|sinking|buried|bur(?:y|ies)|"
                  r"hidden|hid(?:es|ing)?|inside (?:his|her|its|their)|pockets?|swallow\w*|fall\w*|fell|drop\w*|slip(?!per)\w*|toss\w*|throw\w*|threw|hurl\w*|snatch\w*|swept|shatter\w*|"
                  r"break\w*|broke\w*|explod\w*|melt\w*|burn\w*|tear\w*|torn)\b", re.I)
_BASKA_CANLI = (r"another|others|each other|twins?|doubles?|rivals?|mates?|companions?|partners?|mother|father|parents?|siblings?|brothers?|sisters?|bab(?:y|ies)|cubs?|"
                r"cal(?:f|ves)|chicks?|hatchlings?|nestlings?|kittens?|pupp(?:y|ies)|pups?|kits?|foals?|fawns?|lambs?|eggs?|flocks?|herds?|packs?|schools?|pods?|swarms?|"
                r"colon(?:y|ies)|birds?|animals?|creatures?|beasts?|monsters?|(?:its|his|her|own) reflection|mirrors?|statues?|sculptures?|carv\w+|paint\w+|murals?|posters?|toys?")
# Kahramanın saçı, sakalı, üst giysisi, başlığı: sahneden sahneye aynı kalmalı. Sahnede adı geçen giysi değişiyor olabilir ("takes off his
# hat"); örtünen, karanlıkta kalan ya da arkasını dönen kişide hiçbiri sorulmaz. Örtülen kişinin kendisi olmalı: "Grains cover the sugar", "the hood of the
# taxi", "a hidden panel", "a veil of mist" ve suyun gizlediği bacaklar yüzünden kırk üç gerçek filmin on sahnesinde bu sorular hiç sorulmuyordu (28 Aralık).
_ORTULEN = (r"(?:(?:him|her|it|them)(?:sel(?:f|ves))?(?=[.,;]|$|\s+(?:up|with|in|under|beneath|from|whole|completely|entirely|behind)\b)|"
            r"(?:his|her|its|their|the (?:man|woman|boy|girl|child)['’]s)\s+(?:(?!lower\b)[\w-]+\s+){0,2}?(?:faces?|heads?|hair|bod(?:y|ies)|eyes?|mouths?|noses?|ears?|chests?|shoulders?|"
            r"coats?|jackets?|clothes|shirts?|dress)\b)")
# "The dark silhouette of the train emerges from the mist" (Çanakkale provası, 31 Aralık): trenin, dağın karaltısı ne kahramanı gizler ne de ikinci bir kişidir
_SEYIN = (r"(?: [\w-]+){0,2} (?:city|town|skyline|village|trains?|locomotive|carriages?|ships?|boats?|cars?|trucks?|planes?|towers?|castles?|buildings?|houses?|bridge|lighthouse|church|mosque|"
          r"minarets?|temple|ruins|factory|cranes?|mountains?|peaks?|hills?|ridge|cliffs?|trees?|forest|pines?|branch(?:es)?|machine|gate|fence)\b")
_KISISI = r"(?:he|she|it|they|man|woman|boy|girl|child|faces?|heads?|hair|bod(?:y|ies)|chests?|shoulders?|coats?|jackets?|clothes|shirt|dress)"
_GORUNMEZ = re.compile(r"\b(?:(?<!car )(?<!van )(?<!taxi )(?<!truck )(?<!['’]s )(?<!on the )(?<!onto the )(?<!against the )(?<!across the )(?<!off the )(?<!opens the )(?<!closes the )(?<!slams the )"
                       r"hood(?!\s+of\b)|(?<!off his )(?<!off her )(?<!removes his )(?<!removes her )helmet|visor|mask|veil(?!s?\s+of\b)|(?<!saddle )(?<!horse )blanket|towel|"
                       rf"(?:cover|hid|bur)(?:s|es|ies|ed|ied|e|den|ing|ying)?\s+{_ORTULEN}|(?:takes?|taking|ducks? for|dives? for|runs? for) cover|(?:the|his|her) covers|"
                       rf"{_KISISI}\s+(?:(?:is|are|was|now|still|half|partly|partially|completely|fully|almost|remains?|stays?|stands?|sits?|lies)\s+){{0,3}}(?:covered|buried|hidden)|"
                       r"(?:covered|buried) (?:from head|head to|to (?:his|her|the) (?:neck|chin|chest))|(?:(?:he|she|it|they|man|woman|boy|girl|child)\s+(?:\w+ly\s+)?)hides?\s+(?:behind|under|beneath|in|inside|among|from)|"
                       rf"silhouetted|in silhouette|as an? (?:[\w-]+ ){{0,2}}silhouettes?|(?:his|her|its|their|['’]s) (?:[\w-]+ ){{0,2}}silhouettes?|silhouettes? of (?:him|her|them|the|an?)\b(?!{_SEYIN})|"
                       r"years? (?:later|ago|earlier)|(?:older|younger) (?:now|than|self)|"
                       r"disguis\w*|undress\w*|chang\w+ (?:into|his|her)|(?:seen|viewed|shot|filmed|follow\w*|him|her|them) from behind|(?:turns?|with|keeps?) (?:his|her|their) backs?|(?:turns?|walks?|runs?) away|"
                       r"(?:his|her|their) backs? (?:turned )?(?:to|toward|towards) (?:the )?(?:camera|viewer|us)|face[- ]down|pitch[- ]black|(?:total|complete) darkness|"
                       r"only (?:his|her|its|their|the) (?:\w+ )?\w+ (?:is |are )?(?:visible|showing)|tiny (?:in|against|amid|among|beneath|below|under)|a (?:small|distant) (?:figure|speck|dot)|aerial)\b"
                       r"|(?:^|[.,;]\s+)covered\s+(?:in|with|by)\b"
                       # "Dim blue light filters from far above": yukarıdan bakan kamera değil, gelen ışıktır
                       r"|(?:^|[.,;]\s+)(?:(?!\b(?:light|sun|moon|star|beam|ray|glow|lamp|lantern|water|rain|snow|drop|drip|dust|lea[fv]|petal|fall|filter|pour|drift|rock|stone|echo|voice)\w*)[^.,;])*\bfrom (?:high|far) above\b", re.I)
_KIL = r"hair|curls|dreadlocks|afro|beard|mustache|moustache|stubble|goatee"
# "Ski jumper" kazak değil, kayakla atlayan sporcudur
_KAZAK = "".join(f"(?<!{x} )" for x in "ski base bungee long high triple smoke show stunt".split()) + "jumper"
_UST = (rf"raincoat|overcoat|trench ?coat|coat|jacket|parka|anorak|poncho|sweater|{_KAZAK}|hoodie|cardigan|dress|gown|kaftan|caftan|robes?|tunic|cloak|cape|suit|"
        r"jumpsuit|pantsuit|spacesuit|kimono|vest|waistcoat|shirt|blouse|t-shirt|overalls|uniform|armou?r|breastplate|p[ay]jamas|apron|pinafore|frock|smock|blazer|"
        r"pullover|turtleneck|windbreaker|tracksuit|wetsuit|doublet|jerkin|dungarees|sari|toga|sweatshirt|scrubs|nightgown|"
        r"bathrobe|swimsuit|leotard|tutu|corset|chainmail|kurta|abaya|hanbok|tuxedo|tailcoat|jersey|bodysuit|onesie|undershirt|singlet|(?<!\bon )(?<!\bthe )top(?!\s+(?:hat|of|half|knot))")
_DIS = re.compile(r"\b(?:raincoat|overcoat|trench ?coat|coat|jacket|parka|anorak|poncho|cloak|cape|jumpsuit|spacesuit|armou?r|breastplate|uniform|apron)$", re.I)
_BASTA = r"hat|cap|beanie|beret|turban|helmet|headscarf|glasses|spectacles|goggles|eyepatch|scarf"
_TARIF_BOL = re.compile(r"[,;.]|(?<!-)\b(?:and|with|wears?|wearing|dressed in|over|under|in|has|have|on|around|matted|tied|pulled|wrapped|worn|buttoned)\b(?!-)", re.I)
# "in a yellow shirt sitting on the step", "a long coat reaching his ankles": giysiden sonra virgülsüz fiil gelince giysi hiç sorulmuyordu.
# Yalnız bu sözler geçer: "coat hanger", "shirt collar", "jacket lining" giysi değildir.
_GIYSI_EKI = (r"(?<!hair)(?<!curls)(?<!beard)\s+(?:that|which|too|down|to|at|of|from|made|open|torn|(?!(?:lining|string|ring|earring|wing|opening|clothing|trimming)\b)[a-z]+ing|"
              r"(?!(?:red|bed|thread)\b)[a-z]{2,}ed)\b.*")
_GORUNUM = re.compile(rf"((?:an?|his|her|one)\s+)?(?:(?:single|lone)\s+)?((?:(?!(?:he|she|it|they|an?|the|his|her|its|is|was|no|not|without)\b)[\w'-]+\s+){{1,6}}(?:({_KIL})(?:\s+(?:cropped|cut|trimmed|shaved|buzzed|clipped)\s+(?:very\s+)?(?:short|close)(?:\s+[\w-]+){{0,3}})?|({_UST})|({_BASTA})))(?:\s+\w+ly|{_GIYSI_EKI})?", re.I)
# "salt-and-pepper hair cropped short": "hair"dan sonra söz gelince saç hiç sorulmuyordu, bir sahnede omuza inen saç geçti (3fx2t8g5). Kesimi soran cümle
# altı sağlam kareye 0,84-0,97, o kareye 0,01 verdi; yalnız rengi soran 0,84. Yakın planda görünmeyen uç ("falling to her waist") sorulmaz.
_SAC_UCU = re.compile(r"\b(hair|curls|beard)\s+(?:falling|flowing|reaching|hanging|cascading|spilling|tumbling|slicked|combed|swept|brushed|parted|(?:cropped|cut|trimmed)(?!\s+(?:very\s+)?(?:short|close)\b))\b[^,;.]*", re.I)
# "Slicked black hair" sorusu geriye taranmış siyah saçlı üç kareye 0,18-0,44 verdi, yalnız "black hair" 0,57-0,71: tarayış sorulmaz
_TARANMIS = re.compile(r"\b(?:neatly\s+|carefully\s+)?(?:slicked|combed|swept|brushed|side-parted|parted)(?:-(?:back|over|down|aside))?,?\s+(?=(?:[\w-]+,?\s+){0,3}(?:hair|curls)\b)", re.I)
# "Short black hair with a few gray strands": yalnız siyah saç sorulunca bir filmin dört yüz portresi de elendi, akı kaybolan son sahne seçildi (bipddbg3, 31 Aralık).
# Altı yüzde ölçüldü: siyah saç sorusu akı doğru çizilene 0,58-0,88, akı kaybolana 0,91 ve 0,95; "streaked with gray" sorusu doğruya 0,91-0,97, kaybolana 0,50 ve
# 0,78 verdi. "Streaked with silver", "graying at the temples" yazınca saç hiç sorulmuyordu.
_SAC_AKI = re.compile(r"\bhair,?\s+(?:with\s+(?:(?:a|some|the|few|several|many|first|thin|faint|light|single|visible)\s+){0,3}(gr[ae]y|silver|white)\s+(?:strands?|streaks?|threads?|flecks?|hairs)|"
                      r"(?:lightly\s+)?(?:streaked|flecked|threaded|touched|peppered|sprinkled)\s+with\s+(gr[ae]y|silver|white)|(?:turning\s+gr[ae]y|gr[ae]ying))"
                      r"(?:\s+(?:at|on|around)\s+(?:the|his|her)\s+(?:temples|sides))?(?![\w-])", re.I)
_SAC_RENGI = r"(?:(?:dark|light|pale|bright)\s+)?(?:blonde?|red|ginger|auburn|chestnut|copper|brown|black|gr[ae]y|silver|white|golden|pink|blue|green|purple)"
# Giysi sorusunda yalnız rengi ve adı kalır
_RENK = (r"red|crimson|scarlet|burgundy|maroon|ruby|pink|coral|salmon|orange|amber|rust|yellow|mustard|ochre|gold|golden|green|olive|emerald|teal|turquoise|cyan|aqua|blue|"
         r"navy|cobalt|sapphire|azure|indigo|purple|violet|lavender|magenta|brown|tan|beige|khaki|cream|ivory|white|black|gr[ae]y|silver|charcoal|copper|bronze|brass")
_RENKLI = re.compile(rf"(?:dark|light|bright|pale|deep|striped|checkered|plaid|tartan|floral|(?:[\w-]+-)?(?:{_RENK})(?:-[\w-]+)?)$", re.I)
KIL, GIYSILI = "Does the {} have {}?", "Is the {} wearing {}?"
KAYMA = ("Are the feet of the {} visible in this image?", "Is this image split into two or more separate pictures side by side?")
ESIK = {"eylem": 0.45, "kisi": 0.60, "kol": 0.25, "goz": 0.50, "el": 0.5, "ayak": 0.5, "kayma": 0.50, "tur": 0.50, "tek": 0.60, "ikiz": 0.35, "sizma": 0.50, "nesne": 0.55, "cift": 0.20, "bos": 0.50, "ters": 0.50, "iki": 0.35,
        "gorunum": 0.40, "yas": 0.60, "orta": 0.25, "bas": 0.80, "cins": 0.60, "cocuk": 0.50, "uzuv": 0.80, "pati": 0.50, "kimse": 0.70, "cikan": 0.50, "bacak": 0.70, "ten": 0.52, "bozuk": 0.45, "bassiz": 0.57,
        "sonuk": 0.30, "yirtik": 0.28, "acik": 0.50, "islak": 0.35, "itis": 0.70}
GERILEME = 0.2
# Boşta duran ayakkabı ayak sayılır: "steps over a pair of old shoes", "muddy boots by the door". Giyilen ayakkabıda sayım yapılır.
_AYAKKABI = r"(?:shoe|boot|sandal|slipper|sneaker|skate)s?"
_BOS_AYAKKABI = re.compile(
    rf"(?<!wears a )(?<!wearing a )(?<!\bin a )(?<!\binto a )\b(?:(?:pairs?|rows?|piles?|racks?|full)\s+of|empty|single|lone|lost|abandoned|discarded|forgotten|"
    rf"(?:hold|pick|find|grab|throw|lace|carr[iy]|polish|repair|clean)(?:e?s|ing)(?:\s+up)?|"
    rf"(?:pull|take|tak|kick|put|slip|tug)(?:s|ing|ting|ping|ging)\s+(?:on|off))\s+(?:[\w-]+\s+){{0,3}}?{_AYAKKABI}\b"
    rf"|\b{_AYAKKABI}\s+(?:lies?|lying|floats?|floating|hanging|left\s+(?:by|on|in|at|behind)|(?:by|beside|under|near|next\s+to)\s+(?:the|an?)|"
    r"shop|store|box|rack)\b", re.I)
_GIYSI = re.compile(r"\b(?:wear\w*|wore|dressed|clad|his|her|their)\b", re.I)
# "Birds fly over the square", "in Turkey": sahnedeki kuş sürüsü pati sayılmaz, ayak sorusu kalır
_PATILI = re.compile(rf"\b(?:{'|'.join(x for *_, adlar in k.HAYVANLAR for x in adlar.split() if x not in ('bird', 'songbird', 'turkey'))}|pig|boar|elephant|monkey|ape|gorilla|chimpanzee|"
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


def _adlar(liste: str) -> str:
    """Boşlukla ayrılmış adların çoğullarıyla birlikte deseni."""
    return "|".join(re.sub(r"y$", "(?:y|ies)", a) if re.search(r"[^aeiou]y$", a) else a + ("(?:es)?" if re.search(r"(?:s|ch|o)$", a) else "s?")
                    for a in liste.split())


# İnsanı anlatan öbür adlar. Kahramanda yalnız kendi adıysa insan sayılır: "a Viking longship" gemidir. "-er" ile biten her sözcüğü kişi sanan
# desen bırakıldı: sözlükteki 1.600 eşya, sıfat ve fiilin ("trousers", "dinner", "her", "flickers") 1.150'si kişi çıkıyor, o sahnede soru
# sorulmuyordu. Eksik ad da zararlıdır (sağlam kare boşuna yeniden çizilir): liste sözlükteki 3.000 kişi adına bakılarak dolduruldu.
_MESLEK = (r"[a-z]{3,}(?:woman|women)|(?!human|german|roman|norman|ottoman|talis|speci|abdo|regi|snow)[a-z]{3,}(?:man|men)|"
           r"[a-z]{3,}(?:keeper|maker|smith)s?|(?:cow|school|news|paper|ball|choir)(?:boy|girl)s?|step(?:mother|father|son|daughter|brother|sister)s?|"
           r"(?!(?:(?:co)?ex|ins|ass|cons|res|pers|enl|(?:un)?tw|wa|wr|he?|ho|sch|mo|jo|gr|subs|des|(?:check|play|wish|short|guest)?l|m|f)ist)[a-z]{2,}ists?|"
           r"(?<!record )(?<!music )players?|(?:his|her|their) twin|" + _adlar("""
    abbot accountant acrobat actor actress admiral admirer adolescent adult adventurer agent aide ambassador analyst ancestor announcer apostle apprentice archbishop
    archer architect artisan assailant assassin assistant astronomer athlete attacker attendant auctioneer aunt auntie author aviator babysitter bachelor backpacker
    bailiff ballerina bandit banker barbarian barber bard barista baron bartender bedouin beggar biker billionaire bishop bodyguard boss bouncer boyfriend bricklayer
    bride bridesmaid brute buddy builder bullfighter bully bureaucrat burglar busker butcher butler buyer cabbie cadet caliph caller camper captive caregiver carer
    caretaker carver cashier castaway celebrity centurion chamberlain champ champion chap chaplain chauffeur cheerleader chief chieftain citizen civilian classmate
    cleaner cleric clerk coach cobbler colleague collector colonel comedian commando commentator commoner commuter companion competitor composer comrade conductor
    conqueror constable consultant contractor convict cop coroner corporal cosmonaut councillor counsellor countess courtesan courtier cousin coward criminal critic
    crone crook crusader culprit curator customer dad daddy damsel deacon dealer deckhand defender demonstrator deputy dervish designer detainee developer dictator
    digger diplomat director disciple docker donor druid drummer duchess dude duke educator elder electrician emir emperor employee employer empress enchantress enemy
    entertainer envoy evacuee executioner explorer eyewitness falconer farmhand fellow fiance fiancee fiddler fighter fishmonger fool footballer foreigner friar
    fugitive gambler gamer gangster gardener geek geisha gendarme general giantess girlfriend gladiator glassblower goalie goddess godfather godmother golfer goon
    governess governor grandad grandchildren granddad grandparent granny gravedigger greengrocer grocer groom guard guest guide guru guy gymnast gypsy hacker hag
    hairdresser healer heckler heir heiress helper herder hermit hero heroine hippie hipster historian hitchhiker hobo host hostage hostess housemate housewife hubby hunchback
    imam imposter impostor infant inmate inspector instructor intern interpreter intruder inventor investigator investor islander jailer janissary janitor jester
    jeweler jeweller jockey jogger joker judge juggler kayaker khan kid kidnapper killer kitesurfer laborer labourer lad ladies lamplighter landlady landlord lass
    lawyer leader learner lecturer liar lieutenant lifeguard lifter listener logger looter lord loser lover lumberjack madam madame maestro mage magistrate magnate maid
    maiden mama manager maniac marauder marine mariner marshal martyr matador mayor medic member mentor mercenary merchant messenger midwife midwives milkmaid
    millionaire mime minion minister minstrel missionary mistress mobster mom mommy monarch mountaineer mourner muezzin mum murderer musketeer nanny narrator navigator
    necromancer nephew nerd newborn newcomer newlywed niece ninja nobles nomad novice nursemaid observer official onlooker operator opponent oracle orphan outsider
    paddler padre pal paladin papa paraglider paramedic paratrooper parent partner pasha passerby passersby patient patriot pauper peasant peddler pedestrian pensioner
    performer pharaoh philosopher photographer physician pickpocket pilgrim playwright plumber poacher poet politician pope porter postie potter preacher presenter
    president priestess prince princesses prisoner professor programmer prophet prosecutor protester punk pupil puppeteer quarterback rabbi racer raider rancher ranger
    rapper reaper rebel recruit redhead referee refugee relatives reporter rescuer researcher resident reverend ringmaster rioter rival robber roofer roommate rower
    ruler runner sailor samurai savages savior saviour scholar schoolteacher sculptor seamstress secretary seller senator sentry sergeant servant settler sheikh
    shepherdess sheriff shogun shooter shopper sibling sidekick sinner skateboarder skater skier skipper skydiver slave smuggler sniper snorkeler snorkeller snowboarder
    sommelier songwriter sorcerer sorceress spectator spokesperson spouse sprinter spy squatter squire stagehand stalker stevedore steward stewardess stonecutter
    stonemason storyteller stowaway streetsweeper striker suitor sunbather superstar supervisor supporter surfer surgeon surveyor survivor suspect sweeper sweetheart
    swimmer swindler swordfighter teammate technician teen teenager teller tenant thieves thug trader trainee trainer traitor tramp translator trapper traveler
    traveller trekker trespasser trickster trooper troubadour trucker trumpeter tsar tutor tycoon tyrant umpire uncle undertaker urchin usher vagabond vassal vendor vet
    veteran veterinarian vicar victim viewer vigilante viking villager villain visitor vizier volunteer waiter waitress walker wanderer warden warlock warlord weaver
    weightlifter welder widower windsurfer winner witch witness wives wizard woodcutter wrestler writer wrongdoer youngster youth"""))
# Üçüncü tekil fiil ("he guides the boat", "she judges the distance") ve kişisiz kullanım
_KISI_DEGIL = (r"(?<!single-)(?<!one-)(?<!two-)(?<!three-)(?<!four-)(?!(?:guide|judge|guard|coach|host|witness|recruit|suspect|marshal|nurse|pilot|cook|shepherd|usher|captain|father|mother|man|spi|champion)e?s\s+"
               r"(?:the|an?|his|her|its|their|it|him|them)\b|crooks? of|"
               r"guard[- ]?rails?|couple of|general (?:store|direction|shape|area)|kid gloves|tramps (?:through|across|over|along)|"
               r"police (?:cars?|vans?|sirens?|stations?|lights?|boats?|helicopters?|tape)|teams? of (?:horses|dogs|oxen|huskies)|fairy (?:lights?|tales?))")
# Sahnede tarifi verilmemiş biri, insana benzeyen bir varlık, aynadaki ya da resimdeki bir yüz varsa kaç kişi görüneceği bilinmez
_KISI_ADI = (rf"{_KISI_DEGIL}(?:(?:{_INSANLAR})s?|{_MESLEK}|strangers?|figures?|silhouettes?(?! of (?:the|an?)\b{_SEYIN})|neighbou?rs?|riders?|passengers?|crews?|friends?|wife|husbands?|"
             r"bab(?:y|ies)|toddlers?|ghosts?|(?:his|her|its) double(?!\s+chin)|clones?|saints?|angels?|superhero\w*|someone|somebody|others|two of them|"
             r"famil(?:y|ies)|couples?|teams?|gangs?|squads?|choirs?|orchestras?|infantry|police|audience|elderly|homeless|"
             r"zombies?|vampires?|mumm(?:y|ies)|wer(?:ewolf|ewolves)|genies?|mermaids?|el(?:f|ves)|dwar(?:f|ves)|fair(?:y|ies)|ogres?|trolls?|"
             r"mannequins?|scarecrows?|suits? of armou?r|mirror\w*|statues?|sculptures?|murals?|billboards?|portraits?|photo(?!real)\w*|paintings?|(?<!a )(?<!his )(?<!her )(?<!white )(?<!green )(?<!blue )(?<!gold )(?<!red )painted faces?|"
             r"posters?)")
# "A grey messenger bag", "a cowboy hat": sözcük kişiyi değil eşyayı anlatır. Kurye bu yüzden insan sayılmıyor, elleri hiç sorulmuyordu.
_ESYASI = (r"(?!\s+(?:style\s+)?(?:bags?|satchels?|backpacks?|hats?|caps?|berets?|helmets?|boots?|shoes?|sandals?|gloves?|gauntlets?|coats?|jackets?|sweaters?|jumpers?|shirts?|"
           r"blouses?|trousers|pants|shorts|tights|uniforms?|suits?|dress(?:es)?|gowns?|costumes?|aprons?|vests?|robes?|cloaks?|capes?|scar(?:f|ves)|badges?|watch(?:es)?|belts?|bun|"
           r"braids?|haircut|beard|mo?ustache|tattoos?|masks?|goggles|glasses|sunglasses|rings?|necklaces?|medals?|whistles?|lanterns?|lamps?|sticks?|canes?|swords?|knife|knives|"
           r"axes?|carts?|wagons?|dolls?|puppets?|figurines?|tags?|collars?|blankets?|tan|build|physique|posture|"
           r"clocks?|pianos?|strollers?|cribs?|saddles?|chairs?|beds?|desks?|stoves?|huts?|cabins?|easels?)\b|[\s-](?:made|sized?)\b)")
# Mekândaki "a tall grandfather clock", "a captain's wheel", "a passenger train" kimseyi göstermez; duvarında ayaklı saat olan bütün sahnelerde kişi ve el
# sayısı bu yüzden hiç sorulmamış. "A soldier's body", "a king's guard" ve "a tailor's dummy" sayılır.
_YERDEKI_ESYA = re.compile(
    rf"\b(?:{_INSANLAR}|{_MESLEK}|bab(?:y|ies)|passenger|spectator|neighbou?r|rider)(?:['’]s?\s+(?!(?:[\w-]+\s+){{0,2}}?(?:bod(?:y|ies)|corpses?|skeletons?|skulls?|hands?|arms?|legs?|faces?|heads?|"
    rf"silhouettes?|shadows?|ghosts?|reflections?|figures?|statues?|busts?|dumm(?:y|ies)|{_KISI_ADI}|crew|army|sons?|daughters?|assistants?|apprentices?)\b)[\w-]+|"
    r"(?<!s)\s+(?:stations?|rooms?|doors?|train|seat(?:s|ing)?|cars?|quarters|pole|block|tank|light|boats?|ship|tower|house|shops?|workshops?|studio|tent|stall|sign|lockers?|table|bug|blue|pink)\b)", re.I)
# "The blue rowboat, a man-high wooden boat", "a hand-sized map", "a hand-carved box": ölçü ve yapılış sözü kimseyi göstermez. Senaryo büyük eşyaya hep "arm-long",
# "man-high" yazar; o filmlerde kişi ve el sayısı hiç sorulmuyordu, yüze doğru kesme de kapanıyordu.
_OLCU = r"(?!-(?!in-law|next-door)\w)"
_EL_ALETI = (r"(?!\s+(?:drills?|saws?|planes?|carts?|trucks?|towels?|mirrors?|bells?|lamps?|torch(?:es)?|pumps?|brush(?:es)?|cranks?|grenades?|cream|soap|fans?|rails?|recorders?|rests?|"
             r"press|mills?|looms?|wheels?|lens(?:es)?|tools?|file|clamp|vi[cs]e|iron|blender|mixer|grinder|winch|roller|sprayer|stamp|drum|axe|trowel|chisel|rake|hoe|organ|baskets?|prints?|puppets?)\b)")          # "a hand press" (düğme ustası, 2 Ocak): tekil, "a hand presses the button" başkasının elidir
_BASKA_KISI = re.compile(rf"\b{_KISI_ADI}\b{_OLCU}{_ESYASI}|\ba (?:\w+ )?(?:hand|arm|voice)\b{_OLCU}{_EL_ALETI}|\b(?:his|her|own|face)\b[^.,]*\breflect(?!ed (?:light|glow|sunlight)\b)\w*", re.I)
# Sahnedeki "the neighbor's door", "his father's letter", "the driver's seat" o kişiyi göstermez. "The man's coat", "the baker's shop" gösterebilir, bu yüzden yalnız
# sahibi yanında olmadan duran eşyalar sayılır.
_SAHIPLI = re.compile(
    rf"\b(?:his |her |the |an? )?{_KISI_ADI}(?:['’]s?\s+(?:(?:old|worn|torn|faded|rusty|empty|front|back|little|small|tiny|lost|wooden|leather|silver|gold|golden|pocket|wedding|recipe|tool)\s+){{0,2}}"
    r"(?:doors?|gates?|mailbox|seats?|wheel|cabins?|quarters|letters?|diary|journal|notebook|book|recipes?|rings?|watch|locket|necklace|shoes?|toys?|bikes?|bicycle|guitar|violin|"
    r"piano|toolbox|tools|chair|grave(?:stone)?|tomb(?:stone)?|name)|(?<!s)\s+(?:seats?|doors?|lockers?|signs?|poles?|albums?|frames?|quarters|lights?|badges?|radios?|flags?|crests?))\b"
    r"(?![^.]*\b(?:and|with|sees?|finds?|watch(?:es)?|wakes?|hugs?|kiss(?:es)?|greets?|meets?)\s+(?:him|her|them)\b)", re.I)
# "The father's button falls from the mesh" (222. prova, 31 Aralık): babadan kalan düğme babayı göstermez. Elle sayılan eşyada yalnız yakınlar geçer; "the man's coat" yine sayılır.
_YADIGAR = re.compile(
    r"\b(?:his |her |the |an? )?(?:late |dead |lost |old |missing )?(?:(?:great-?)?grand(?:father|mother|pa|ma|dad)|father|mother|dad|mom|mum|husband|wife|son|daughter|brother|sister|uncle|aunt)['’]s\s+"
    r"(?:(?!(?:and|in|on|of|by|to|as|is|was|has|with)\b)[\w-]+\s+){0,3}?(?:buttons?|coats?|overcoat|jackets?|sweater|cardigan|shirt|dress|gown|apron|scarf|shawl|gloves|hats?|caps?|boots|slippers|glasses|spectacles|"
    r"handkerchief|medals?|cane|walking stick|pipe|lighter|compass|pocket ?knife|knife|razor|hammer|axe|saw|scissors|needle|thimble|sewing machine|typewriter|pens?|pencil|keys?|wallet|coins?|bag|suitcase|"
    r"trunk|chest of drawers|box|tin|radio|cassette|records?|record player|camera|photo(?:graph)?s?|albums?|lamp|lantern|clock|flute|harmonica|accordion|drum|saz|oud|whistle|kite|nets?|fishing rod|oars?|"
    r"rowboat|boat|cup|teacup|mug|bowl|comb|hairbrush|mirror|earrings?|bracelet|beads|rosary|helmet|uniform|flag|quilt|blanket|doll|ball)\b"
    r"(?![^.]*\b(?:and|with|around|on|over|for|to|sees?|finds?|watch(?:es)?|wakes?|hugs?|kiss(?:es)?|greets?|meets?)\s+(?:him|her|them)\b)", re.I)
_YAVRU = re.compile(r"\b(?:baby|guard|police|shepherd)\s+(\w+)", re.I)
# "The front page has a photo of a ship": resimde kimse yok. İçinde kişi, özel ad ya da zamir geçen resim yine sayılır.
_RESMI = re.compile(r"\b(?:photo\w*|paintings?|portraits?|posters?|murals?)\s+of\s+((?:(?!(?:and|as|while|with|on|in|at|from|that|which)\b)[\w'’-]+\s*){1,6})", re.I)
_RESIMDEKI = re.compile(rf"\b(?:{_KISI_ADI}|him|her|his|them|their|himself|herself|themselves|faces?|people|me|us|you)\b|(?-i:[A-Z])", re.I)


# "Revealing deep amber pupils" öğrenci, "the wooden ruler" hükümdar, "his muddy trainers" antrenör sanılınca o sahnede kişi ve el sayısı hiç sorulmuyordu (197. deneme, 31 Aralık)
_KISI_SANILAN = re.compile(
    r"\b(?:(?:amber|golden|green|blue|brown|black|dark|deep|wide|narrow|large|tiny|round|slit|slitted|dilated|vertical)\s+pupils?|(?:his|her|its)\s+pupils\s+(?:are|grow|get|become|turn|shine)\s+(?:as\s+)?(?:small|tiny|big|large|huge|wide|black|narrow|thin|round|pin\w*|still|dark)|pupils?\s+(?:dilat|widen|contract|narrow|shrink|reflect)\w*|"
    r"(?:(?:table|lace|sled|sledge|sleigh|carpet|rug|metal|steel|iron|wooden|stair)\s+|(?:sled|sledge|sleigh|boat|skate)['’]s\s+)runners?|(?<=\bunder\sthe\s)runners|runners?\s+(?:\w+ly\s+)?(?:scrap|hiss|squeak|carv|"
    r"creak|screech|grind|cut)\w*|(?:vacuum|pipe|carpet)\s+cleaners?|(?<=\band\s)fans(?=\s+(?:it|him|her|himself|herself|the|his)\b)|(?<=\b[Hh]e\s)fans|(?<=\b[Ss]he\s)fans|"
    r"(?:tin|toy|lead|plastic)\s+soldiers?|(?:queen|worker|nurse)\s+(?:bees?|ants?)|(?:match|matchbox|door)\s+strikers?|(?<=on the )striker|(?:copper|metal|electrical|lightning)\s+conductors?|"
    r"(?:wooden|metal|steel|plastic|folding|brass)\s+rulers?|(?:white|muddy|worn|running|red|blue|black|grey|gray)\s+trainers(?!['’])|boxer\s+(?:shorts|dogs?)|tailor\s*birds?|angel\s+hair|"
    r"mother\s+(?:tree|ship|duck|hen|cat|dog|bird|bear|whale|elephant|cow|goat|sheep|owl|fox|wolf|lioness|deer|horse|swan|goose|stork|penguin|seal|dolphin))\b", re.I)
_SATRANC_TASI = re.compile(r"\b(?:king|queen|knight|bishop|pawn|rook)s?\b", re.I)


# "He ties the rope to the iron bollard with a sailor's knot" (film okuması, 1 Ocak): "a" ile anılan meslek eşyanın türünü söyler, karede denizci yoktur. "The captain's hat" sahibiyle birlikte
# görünebilir, o sayılır.
_TURU = re.compile(rf"\ban?\s+(?:(?:old|small|long|wooden|simple|black|white|brown|tall|worn)\s+){{0,2}}{_KISI_ADI}['’]s\s+(?:(?:old|small|wooden|leather|straw|felt|woollen|wool)\s+)?(?:knots?|crook|staff|"
                   r"baton|wand|bag|kit|case|lamp|lantern|knife|axe|hammer|chisel|needle|brush|palette|whistle|compass|cane|basket|sack|cart|chest|bell|ladder|stool|bench)\b", re.I)


def _esyasiz(ozel: str) -> str:
    """Sahne metni, kimseyi göstermeyen sahipli eşyalar, kişisiz resimler ve kişi adına benzeyen eşya adları çıkarılmış."""
    ozel = _KISI_SANILAN.sub("thing", _RESMI.sub(lambda m: m[0] if _RESIMDEKI.search(m[1]) else "thing ", ozel))
    ozel = _SATRANC_TASI.sub("piece", ozel) if re.search(r"\bchess", ozel, re.I) else ozel
    return _YADIGAR.sub("the thing", _SAHIPLI.sub("the thing", _TURU.sub("a thing", ozel)))


# "A stocky man with a grey crew cut", "a scout uniform", "a baby carrier", "a mirror-polished breastplate": ardından başka ad gelen söz eşyayı niteler. Yanında
# biri var sanılınca kahramanın elleri ve kişi sayısı bütün filmde sorulmuyordu. "With his friend Tom", "with a boy next to him" yine sayılır.
_NITELER = (r"(?!-(?!in-law)\w|\s+(?!(?:and|or|who|whom|whose|that|which|in|on|at|with|without|by|to|from|of|for|under|over|beside|behind|near|nearby|next|close|along|alongside|aboard|"
            r"around|inside|outside|as|is|are|was|asleep|awake|alone|half|just|always|still|far|up|down|\w+ing|\w+ed|\w+ly)\b)(?-i:[a-z])\w*)")
# "wearing a leather skirt and a bronze shoulder guard" (uydurma film, 1 Ocak): omuzluk muhafız sanılıyor, gladyatör insan sayılmıyor, kişi, el ve ayak soruları hiç sorulmuyordu
_KORUYUCU = r"(?:shoulder|mouth|shin|wrist|arm|forearm|knee|elbow|neck|nose|chin|leg|shoulder|chest|body|cheek)[- ]guards?"
_YANINDA = re.compile(rf"\b(?:and|with|holding|carrying|hugging|beside)\s+(?:his|her|an?|the)\s+(?!(?:[\w-]+\s+){{0,2}}{_KORUYUCU}\b)(?:[\w-]+\s+){{0,2}}{_KISI_ADI}\b(?!['’]s?\s+\w){_NITELER}{_ESYASI}", re.I)


# "A horse rider in his forties" insan sayılmıyor, elleri, kişi sayısı ve giysisi hiç sorulmuyordu. Bu adlar yalnız kahramanın kendisi için: sahne
# metninde "a tracker" ya da "the brewer" başka bir şey olabilir
_YASI_BELLI = re.compile(r"\bin (?:his|her|their) (?:(?:early|mid|late|middle)(?:\s+to\s+late)?[\s-]+)?(?:teens|(?:twen|thir|for|fif|six|seven|eigh|nine)ties|[1-9]0s)\b", re.I)
_KENDI_ISI = _adlar("rider bellhop editor dj fencer whaler harpooner carrier streamer vlogger influencer scout restorer calligrapher tanner miller brewer confectioner stranger "
                    "neighbor neighbour pastor kickboxer judoka karateka breakdancer freediver driller tracker valet toddler watcher maker master tuner ringer bearer sweep mason goatherd "
                    "hatter perfumer vintner cartographer bookbinder stationmaster forester luthier charioteer gondolier croupier bellboy dockworker crabber distiller chocolatier huntress "
                    "outlaw gunslinger guerrilla scribe tinkerer ragpicker scavenger drifter loner exile tamer charmer herder slayer eater swallower thrower chaser prospector "
                    "choreographer joiner mathematician bodybuilder retiree boatbuilder shipwright seer supermodel masseur steelworker dyer picker tuareg blonde "
                    "brunette passenger busboy tween preteen octogenarian nonagenarian centenarian podcaster youtuber psychic expert saddler farrier wheelwright thatcher scaffolder "
                    "sherpa headmaster principal dean orderly optician ascetic yogi sharpshooter mate aristocrat count laundress husband wife crier stoker concierge smokejumper "
                    "gunner bugler cowhand wrangler toreador vaulter hurdler marathoner triathlete powerlifter newsreader newscaster paparazzo gaffer cutler quilter riveter "
                    "abbess legionary apothecary bootlegger coder milliner shiner bootblack twin angel shipbuilder engraver armorer armourer embalmer knitter caver spelunker typesetter gaucho "
                    "codebreaker cooper furrier beachcomber deminer sapper") + (
                    r"|(?:ski|base|bungee|long|high|triple|smoke|show|stunt)[- ]jumper|(?:organ|knife|scissors)[- ]grinder|rickshaw[- ]puller|(?:news|tv|television)[- ]anchor")


# "A Viking shipbuilder named Leif, about forty-four, braided red beard, ... wearing" (2 Ocak): işi listede olmayan kahraman insan sayılmıyor, kişi sorusu sorulmuyordu; adı, yaşı, saçı ya da sakalı ve giysisi olan insandır
_GORUNUSLU = re.compile(r"An?\s(?![^,]*\b(?:robot\w*|android|cyborg|droid|puppet|marionette|doll|mannequin|snowman|scarecrow|statue|figurine|toy|ghost|alien|monster|yeti|troll|golem|ogre|goblin|creature|beast|cat|dog)\b)[^,]{3,60}?\snamed\s"
                        r"[^,]+,\s+(?:about|around|aged|nearly|almost|in\s+(?:his|her)|[\w-]+\s+years?)\b[^.]*\b(?:\w*hair(?:ed)?|\w*beard(?:ed)?|stubble|mo?ustache|skin|cheeks|wrinkles?|wrinkled|freckle[sd]?|bald|eyebrows)\b[^.]*\bwearing\b", re.I)


def _adsiz(tarif: str) -> str:
    """Ad öbeği, sondaki özel adı olmadan: "his wife Selin" -> "his wife". İnsan olduğunu ve cinsini söyleyen söz sonda aranır."""
    return re.sub(r"(?<=[a-z])\s+[A-ZÇĞİÖŞÜ](?=[\w'’-]*[a-zçğıöşü])[\w'’-]+$", "", k._ad_obegi(tarif))        # "a tall DJ" özel ad değildir


def _insan(tarif: str) -> int:
    """Tarifin anlattığı insan sayısı: hayvan, robot ve belirsiz kahraman 0."""
    ilk = (k._cumleler(tarif) or [""])[0]
    isli = re.search(rf"\b(?:{_MESLEK}|{_KENDI_ISI}|male|female)$", _adsiz(tarif), re.I) or re.search(          # "the model, a young athlete, wearing ..." (heykeltıraş, uydurma film, 1 Ocak)
        rf",\s+an?\s+(?:[\w-]+\s+)?(?:young|old|elderly|middle-aged|teenage|tall|retired)\s+(?:[\w-]+\s+){{0,2}}?(?:{_MESLEK})(?=\s*[,.]|\s+(?:in|with|wearing)\b)", ilk, re.I)
    if (k._ad(ilk) in _TUM_HAYVAN or _isi_olan_hayvan(ilk)) and not re.search(r"\b(?:humanoid|half[- ]human)\b", ilk, re.I):
        return 0
    if not (_INSAN.search(ilk) or k.bebek(ilk) or _YASI_BELLI.search(ilk) or isli or _GORUNUSLU.match(ilk)) or k.gercek_beden(tarif) or k.melez_beden(tarif) or k._makine(k.ANATOMI, tarif) != k.ANATOMI:
        return 0        # deniz kızının iki ayağı aranmaz
    if k._isiyle_anilan(ilk)[0]:        # "the captain, a red koi"
        return 0
    if n := k.cogul(ilk):
        return 2 if n == 2 else 0
    return int(not _YANINDA.search(ilk))        # "a young mother holding her baby son" tek kişi değildir


# İkinci kişi olabilen küçük hayvanların yaklaşık boyu, cm. Kedi, köpek ve daha büyükleri portreleriyle de kendi boyunda çiziliyor
_BOY = {ad: boy for boy, adlar in (
    (5, "mouse hamster frog toad lizard gecko snail butterfly moth bee beetle dragonfly cricket grasshopper ladybug firefly crab"),
    (13, "sparrow robin finch canary wren swallow nightingale hummingbird bat chick duckling hedgehog chipmunk"),
    (22, "squirrel pigeon dove turtle tortoise owlet"),
    (45, "crow raven owl parrot hen chicken rooster duck falcon hawk seagull gull magpie rabbit hare cat fox raccoon"),
    (100, "penguin eagle swan goose dog wolf lynx leopard lion lioness tiger tigress bear panda crocodile alligator dragon")) for ad in adlar.split()}
_YENI_DOGAN = re.compile(r"\b(?:newborn|new-born|newly[- ](?:hatched|born)|just[- ](?:hatched|born)|freshly[- ]hatched|(?:hours?|days?|day)[- ]old|hatchling)\b", re.I)
_BOYU_BASKA = re.compile(r"\b(?:giant|gigantic|huge|enormous|colossal|massive|towering|oversized|human-sized|life-sized|humanoid|anthropomorphic|robot\w*|mechanical|"
                         r"clockwork|toy|plush|statue|half[- ]human|sea|ocean|marine|leatherback|loggerhead|snapping|gal[aá]pagos|monitor|"
                         r"(?:the size of|as (?:big|large|tall|long|wide|heavy) as)(?!\s+(?:an?|his|her|the|its)\s+(?:[\w-]+\s+)?(?:fist|palm|hand|thumb|finger|apple|orange|plum|"
                         r"walnut|nut|egg|coin|cup|teacup|leaf|mouse|sparrow)\b))\b", re.I)
PORTREDE = 0.55         # portrede hayvanın karenin boyunda kapladığı pay


def _boyu(tarif: str) -> int:
    """Hayvanın boyu; "the chick, a tiny newly hatched penguin" türünün yavrusudur. Bilinmiyorsa 0."""
    ilk = re.split(r"\b(?:with|wearing|on|in|under|beside|from|that|who)\b", (k._cumleler(tarif) or [""])[0], maxsplit=1)[0]
    boylar = [_BOY[x] for x in re.findall(r"[a-z]+", ilk.lower()) if x in _BOY]
    return 0 if not boylar else max(1, round(max(boylar) * 0.15)) if _YENI_DOGAN.search(ilk) and max(boylar) > 22 else boylar[-1]


def _karisik_sorulari(bas: str, ikinci: str) -> list[tuple[str, str | int, bool]]:
    """Hayvan kahramanın yanındaki kuşa kahramanın yüzü mü çizilmiş? Tilki yüzlü iki kuşa 0,59 ve 0,71, gerçek yüzlü dokuz kuşa en çok 0,44 "evet" verildi."""
    kuslar, adlar = set(k.HAYVANLAR[0][2].split()), [[] if k._hayvanci(o := k._ad_obegi(x)) else re.findall(r"[a-z]+", o.lower()) for x in (bas, ikinci)]
    kahraman, kus = next((x for x in adlar[0] if x in k._HAYVAN_ADI - kuslar), ""), next((x for x in adlar[1] if x in kuslar), "")
    return [("tur", KARISIK.format(kus, "an" if kahraman[0] in "aeiou" else "a", kahraman), False)] if kahraman and kus else []


def portre_orani(bas: str, ikinci: str) -> float:
    """İkinci kişi kahramandan çok küçük bir hayvansa portresinin örnek görselde kaplayacağı pay (otonom_kareler.kucult), değilse 1.0."""
    if k.minik_olcek(bas) or k.cogul(ikinci) or _insan(ikinci) or _BOYU_BASKA.search(ikinci) or _BOYU_BASKA.search(k._ad_obegi(bas)):
        return 1.0
    kucuk, buyuk = _boyu(ikinci), 165 if _insan(bas) else _boyu(bas)
    # Yarıya inen portre boyu az değiştiriyor ama türü karıştırıyor: tilkinin yanındaki kızılgerdana tilki yüzü çizildi, tam portreyle düzeldi
    oran = kucuk / buyuk / PORTREDE if kucuk and buyuk and kucuk <= 22 else 1.0
    return max(0.22, round(oran, 2)) if oran <= 0.4 else 1.0


# "A busy harbor fish market" tezgâh başında insanlarla çiziliyor: "Is there exactly one person" ana görselde ve altı sahnenin hepsinde 0,00-0,13 aldı,
# doğru kareler de boşuna yeniden çizilirdi. "hard packed snow", "lively colors" yer değildir.
_KALABALIK_YER = re.compile(
    r"\b(?:busy|bustling|crowded|packed|teeming|thronged|lively)\s+(?:(?!and\b|with\b|of\b)[\w'-]+\s+){0,3}?(?:market(?:place)?|bazaar|street|avenue|boulevard|square|plaza|crossroads|"
    r"intersection|harbou?r|port|pier|dock|quay|wharf|station|platform|airport|terminal|subway|metro|train(?!\s+(?:yard|depot|shed|tracks?)\b)|bus(?!\s+(?:yard|depot|garage)\b)|ferry|caf[eé]|restaurant|diner|tavern|inn|bar|pub|club|hall|fair|festival|"
    r"mall|shop|store|kitchen|office|newsroom|hospital|classroom|school|stadium|arena|gym|beach|park|city|town|village)\b|\b(?:rush hour|carnival|street festival|street parade)\b", re.I)
# Çorba tezgâhının satıcısı "busy" yazmadan da çiziliyor: yağmurlu caddede temiz üç kare "tek kişi" sorusunda 0,02-0,18 aldı. Orada yalnız kişi sayısı
# sorulmaz: el ve ayak sayımı altı karede de doğru çıktı, alkışlayan kalabalıkta çıkmadı (28 Aralık).
_TEZGAH = re.compile(
    r"(?<!plate\sof\s)(?<!bowl\sof\s)(?<!dish\sof\s)(?<!tray\sof\s)(?<!pot\sof\s)(?<!basket\sof\s)\b(?:noodle|food|fruit|vegetable|fish|flower|tea|spice|kebab|snack|street|market|ice[- ]cream)\s+(?:stalls?|carts?|kiosks?|stands?)\b"
    r"|\b(?:night|fish|street|flea|farmers['’]?|open[- ]air|fruit|spice|food|grand)\s+(?:market|bazaar)\b", re.I)
_ISSIZ = re.compile(r"\b(?:quiet|empty|closed|shuttered|abandoned|deserted|ruined|silent|lonely|derelict|sleeping)\b[^,.;]*$", re.I)


# "Busy harbor", "busy city street": arkada uzak insanlar çizilir, kişi sayısı sorulamaz. Sahnede kimse anılmıyorsa el ve ayak yine sayılır: on bir doğru karenin hepsi
# 1,00 aldı, üç ayaklı gazeteci çocuk 0,00 (29 Aralık). Alkışlayan kalabalıkta sayım yanılır, orada sorulmaz.
_ELDEKI_RESIM = re.compile(r"\b(?:the|an?|his|her|one|this|that)\s+(?:(?:small|old|creased|faded|torn|yellowed|crumpled|folded|black-and-white|little|framed|worn)\s+){0,2}(?:photograph|photo|picture|snapshot|polaroid)\b(?!\s+(?:frame|album|studio|hangs|on\s+the\s+wall)\b)"
                           # "A photograph of a young violinist leans against the lamp" (kemancı usta, 2 Ocak): masadaki küçük resimdir
                           r"(?:\s+of\s+(?:an?|the|his|her|two)\s+(?:[\w-]+\s+){0,3}?[\w-]+(?=\s+(?:leans|stands|lies|rests|sits|waits|is\s+propped)\b))?|"
                           # "a child's pencil drawing of two figures appears" (ciltçi kadın, 2 Ocak): sayfadaki çizimdir
                           r"\b(?:the|an?|his|her)\s+(?:(?:child|kid|boy|girl|daughter|son)['’]s\s+)?(?:[a-z]+\s+){0,2}?(?:drawing|sketch|doodle)\s+of\s+(?:(?:an?|the|his|her|two|three|some)\s+)?(?:[\w-]+\s+){0,2}?"
                           r"(?:figures?|people|persons?|m[ae]n|wom[ae]n|child(?:ren)?|boys?|girls?|family|faces?)\b", re.I)


_AYNA = re.compile(r"\b(?:(?:hand|pocket|compact|dressing|vanity|shaving)\s+)?mirrors?\b", re.I)
_MEKAN_HEYKELI = re.compile(r"\b(?:statues?|sculptures?|busts?|monuments?)\b(?:\s+of\s+(?:an?\s+|the\s+|two\s+)?(?:[a-z]+\s+){0,2}?[a-z]+(?=\s+(?:on|in|at|with|by|beside|behind|holding|stands?|towers?|above|near)\b|\s*(?:[.,;]|$)))?", re.I)
_DUVAR_FOTOSU = re.compile(r"\b(?:photographs?|photos?|pictures?|portraits?|paintings?)\b(?:\s+of\s+(?:an?\s+|the\s+|his\s+|her\s+|old\s+)?(?:[a-z]+\s+){0,2}?[a-z]+)?(?=\s+(?:(?:hang(?:s|ing)?|hung|pinned|taped|fixed)\s+)?"
                           r"(?:on|along|across|covering)\s+(?:the|one|a|every|its)\s+(?:[a-z]+\s+){0,2}?walls?\b)", re.I)
_DUVAR_RESMI = re.compile(r"\b(?:frescos?|frescoes|murals?|wall\s+paintings?)\b(?:\s+of\s+(?:(?:an?|the|two|three)\s+)?(?:[a-z]+\s+){0,2}?[a-z]+(?:\s+and\s+(?:an?\s+|the\s+)?[a-z]+)?(?=\s+(?:on|in|at|with|by|above|over|near|behind)\b|\s*(?:[.,;]|$)))?", re.I)
_MANKEN = re.compile(r"\b(?:(?:shop|store|dressmaker['’]s|tailor['’]s|display|dress)\s+)?mannequins?\b", re.I)
# Dünyadaki insana benzer şey, sayıyı şaşırtmayan karşılığı ve onu saymayan soru
_SAYILMAYANLAR = ((_AYNA, "shelf", AYNADA_TEK), (_MEKAN_HEYKELI, "pillar", HEYKELDEN_BASKA_TEK), (_DUVAR_FOTOSU, "shelf", DUVARDAKINDEN_BASKA_TEK),
                  (_DUVAR_RESMI, "plaster", RESIMDEKINDEN_BASKA_TEK), (_MANKEN, "shelf", MANKENDEN_BASKA_TEK))


def _yalniz_yer(bas: str, ozel: str, ikinci: str = "") -> bool:
    return _baskasi(bas, ozel, ikinci) and not _baskasi(bas, ozel, ikinci, yer=False)


def _saticisiz(bas: str, ozel: str, sorular: list[tuple[str, str | int, bool]]) -> list[tuple[str, str | int, bool]]:
    """Satıcısıyla çizilen tezgâhın olduğu yerde kişi sayısı sorulmayan sorular."""
    metin = " ".join([ozel, *k._cumleler(bas)[1:]])
    # "A narrow street food stall at night" (erişteci, 2 Ocak): tezgâhın satıcısı kahramanın kendisidir, filmin hiçbir sahnesinde kişi sayılmıyordu
    satan = re.search(r"\b(?:vendor|seller|merchant|grocer|butcher|fishmonger|baker|cook|chef|shopkeeper|barista|trader|apron|chef['’]s)\b", (k._cumleler(bas) or [""])[0], re.I)
    satici = not satan and any(not _ISSIZ.search(metin[:m.start()]) for m in _TEZGAH.finditer(metin))
    return [x for x in sorular if x[0] != "kisi"] if satici else sorular


def _sahnedeki_adi(bas: str, ozel: str, ikinci: str = "") -> str:
    """Tarifi cinsini söylemeyen kahramanın sahnedeki adı: "A retired tram driver of seventy-eight" sahnede "the old man" olunca başka biri
    sanıldı, dört sahnede kişi ve el sorulmadı, üç elli kare geçti (27 Aralık). Kahraman kendi adıyla ya da daha önce zamirle geçiyorsa adam başkasıdır."""
    m = re.search(r"\bthe\s+(?:[\w-]+\s+)?(man|woman)\b", ozel, re.I)
    if not m or m[1].lower() == _cinsi(ikinci) or k._gecer(k._ad(bas), ozel):
        return ""
    erkek, kadin = r"\b(?:he|his|him)\b", r"\b(?:she|her)\b"
    onun, oteki = (erkek, kadin) if m[1].lower() == "man" else (kadin, erkek)
    if not ikinci and re.search(oteki, ozel, re.I):         # "The old woman takes her ticket and he nods"
        return ""
    ayni_cins = _cinsi(ikinci) == {"man": "boy", "woman": "girl"}[m[1].lower()]         # önceki "his" torunundur
    return "" if not ayni_cins and re.search(onun, ozel[:m.start()], re.I) else m[1].lower()


def _kendileri(ozel: str, *kisiler: str) -> str:
    """"The old man smiles warmly at the boys": karakterlerin ikisi de oğlansa "the boys" onlardır, sahneye giren başkaları değil (84. senaryo provası)."""
    cins = [_cinsi(x) for x in kisiler if x]
    cocuk = sum(c in ("boy", "girl") for c in cins)
    sozler = [cogul for tek, cogul in (("boy", "boys"), ("girl", "girls"), ("man", "men"), ("woman", "women")) if cins.count(tek) == 2] + (["children", "kids"] if cocuk == 2 else [])
    # "The two lads wave their caps" (yelkencinin çırağı ve miço, 1 Ocak): cinsi yazmayan kahraman öteki oğlanın eşidir
    bilinmez = len(cins) == 3 and sum(not c and _insan(x) == 1 for c, x in zip(cins, [x for x in kisiler if x])) == 1
    sozler += [cogul for tek, cogul in (("boy", "boys"), ("girl", "girls"), ("man", "men"), ("woman", "women")) if bilinmez and cins.count(tek) == 1]
    sozler += ["lads"] * ("boys" in sozler) + ["lasses"] * ("girls" in sozler)
    return re.sub(rf"\b(?<!other )(?<!all )(?<!of )the (?:two (?:young )?)?(?:{'|'.join(sozler)})\b(?!['’]s)", "them", ozel, flags=re.I) if sozler else ozel


_EL_KOYAR = (r"(?:(?:put|place|lay|rest|set|raise|lift|extend|offer|drop|slide|run|keep|wave|throw|drape|hook|wrap|stretch|reach|press|"
             r"clap|clamp|slap|smack|cup|pass|brush|sweep|trail|drag|dip|plunge|stick|thrust|shove|push|poke|move|dig|curl|close|tuck|fling|bring|snake)(?:e?s)?(?:\s+(?:out|up|down|back))?|holds?\s+(?:out|up)|"
             r"hold(?:s|ing)?(?=\s+an?\s+(?:\w+\s+)?(?:hand|arm)\s+(?:out|up|over|to|against|in\s+front|above|under|between)\b)|(?:clapping|clamping|cupping|passing|brushing|sweeping|trailing|dragging|dipping|plunging|sticking|thrusting|curling)|"
             r"(?:putting|placing|laying|resting|raising|lifting|extending|offering|keeping|waving|throwing|wrapping|stretching|pressing|reaching)(?:\s+(?:out|up|down|back))?)")
_IKISI_DE = re.compile(r"(^|[.!?]\s+)the two (?:[\w-]+ ){0,2}?([a-z]+)s(?=\s+(?:\w+ly\s+)?[a-z]+\b)", re.I)
_IKILININ_ADI = {"friend", "companion", "partner", "lover", "stranger", "traveler", "traveller", "figure", "rival", "neighbor", "neighbour"}


def _yasi_ters(ilk: str, ikinci: str, once: str) -> bool:
    """"The young man hugs him" (uydurma film, 1 Ocak): altmış yaşındaki kahramanın filminde "the young man" kahraman sayılıyor, denetçi iki kişilik karede "tam bir kişi" arıyordu."""
    s = re.search(r"\b(young|old|elderly|aged)\s+$", once, re.I)
    if not s or re.search(r"\b(?:young|old|elderly|aged|teen\w*)\b", (k._cumleler(ikinci) or [""])[0], re.I):
        return False
    genc = s[1].lower() == "young"
    yas = re.search(r"\b(?:of\s+|in\s+(?:his|her)\s+(?:early\s+|mid-?\s?|late\s+)?|aged?\s+|,\s*)(\d{2})\b|\b(\d{2})[- ]year[- ]old\b", ilk, re.I)
    if yas:
        return int(yas[1] or yas[2]) >= 50 if genc else int(yas[1] or yas[2]) < 40
    return bool(re.search(r"\b(?:old|elderly|aged|grand(?:father|mother|pa|ma))\b" if genc else r"\b(?:young|teen\w*)\b", ilk, re.I))


_GIYSININ_ISI = tuple((re.compile(rf"\bwearing\b.*\b(?:{x})\b", re.I | re.S), y) for x, y in (
    (r"scrubs|stethoscope|surgical\s+(?:cap|gown|mask)|(?:white|lab)\s+coat", "doctor surgeon nurse physician medic"), (r"lab\s+coat", "scientist chemist researcher"),
    (r"boxing\s+(?:gloves|shorts|shirt|shoes|robe|boots)", "boxer fighter"), (r"space\s?suit", "astronaut cosmonaut"), (r"chef['’]?s?\s+(?:hat|jacket|coat|uniform)", "chef cook"),
    (r"wet\s?suit|diving\s+suit", "diver surfer"), (r"(?:firefighter|firefighting|fireproof|fire)\s+(?:suit|jacket|coat|helmet|gear)", "firefighter fireman"), (r"police\s+(?:uniform|cap|hat|jacket)", "officer policeman policewoman cop"),
    (r"(?:army|military|camouflage)\s+(?:uniform|jacket|fatigues|coat)|fatigues", "soldier"), (r"flight\s+suit|flying\s+(?:cap|helmet|jacket)|aviator\s+(?:cap|helmet|goggles)", "pilot aviator"),
    (r"(?:judo|karate)\s+(?:gi|uniform)|\bgi\b", "fighter"), (r"tutu|pointe\s+shoes|ballet\s+(?:shoes|slippers)", "dancer ballerina"), (r"leotard", "gymnast dancer"), (r"armou?r|chain\s?mail|breastplate|cuirass|tabard", "knight warrior soldier"),
    (r"(?:racing|race)\s+(?:suit|helmet|overalls)", "driver racer"), (r"(?:football|soccer|basketball|baseball|hockey)\s+(?:jersey|shirt|uniform|shorts|boots|cleats)|goalkeeper\s+gloves", "player footballer goalkeeper striker"),
    (r"(?:climbing|hiking|mountaineering)\s+(?:jacket|boots|harness|helmet|gear)", "climber hiker mountaineer"), (r"running\s+(?:shoes|shorts|vest)", "runner"), (r"hard\s+hat|reflective\s+vest|safety\s+helmet", "worker builder"),
    (r"leather\s+jacket", "punk biker rocker"), (r"cowboy\s+(?:hat|boots)", "cowboy rider cowgirl"), (r"riding\s+(?:boots|helmet|jacket)", "rider"), (r"clown\s+\w+|red\s+rubber\s+nose", "clown"), (r"waiter['’]?s?\s+(?:vest|jacket|uniform)", "waiter")))


_YER_ADLARI = (r"(?:workshop|studio|shop|store|bakery|forge|smithy|hut|cabin|cottage|house|home|apartment|kitchen|bedroom|room|attic|office|study|library|laboratory|lab|tent|wagon|caravan|garage|garden|yard|courtyard|"
               r"stable|barn|farm|farmhouse|shed|cell|chamber|mill|greenhouse|boathouse|cellar|basement|salon|parlou?r|mansion|villa|tomb|pyramid|palace|castle|"
               r"boat|rowboat|sailboat|dhow|ferry|barge|canoe|lighthouse|observatory|clinic|classroom|loft|barbershop|darkroom|cockpit)")          # "A pearl diver's wooden dhow" (inci avcısı, 2 Ocak)
_YERIN_SAHIBI = re.compile(rf"\b(?P<y>{_YER_ADLARI})\s+of\s+(?:an?|the)\s+(?:(?!(?:who|that|where|and|or)\b)[\w-]+\s+){{0,3}}?[\w'’-]+(?:\s+(?:family|couple|widow|widower))?(?=\s*(?:[,.;:]|$)|\s+(?:with|in|at|on|near|by|during|under|above|beside|from|"
                           rf"filled|full|lit|before|after|overlooking)\b)(?!,?\s+(?:who|where)\b)|\b(?:an?|the)\s+(?:[\w-]+\s+){{0,3}}?[\w-]+['’]s?\s+(?:(?:old|small|little|tiny|quiet|dim|wooden|stone|cluttered|narrow)\s+){{0,2}}"
                           rf"(?P<s>{_YER_ADLARI})\b(?!['’])", re.I)


_MESLEK_FIILI = re.compile(r"\b(to\s+(?:\w+ly\s+)?)(?:judge|guard|cook|nurse|guide|host|pilot|coach|witness|tailor|shepherd|captain|man|crew|butcher|champion|police|baby|mother)(?=\s+(?:it|them|him|her|the|an?|his|its|their|this|that|how|"
                           r"every|each|some|two|three|dinner|breakfast|lunch|supper)\b)|\b((?:he|she|it|they|who)\s+(?:\w+ly\s+)?)(?:guards|cooks|nurses|guides|judges|tailors|doctors|butchers|shepherds)(?=\s+(?:it|them|him|her|the|an?|his|its|their|this|that|how|"
                           r"every|each|some|two|three)\b)", re.I)


def _baskasi(bas: str, ozel: str, ikinci: str = "", yer: bool = True) -> bool:
    """Kahraman ve ikinci kişi dışında biri ya da insana benzeyen bir şey (heykel, resim, ayna) görünebilir mi. yer=False: "busy harbor" sayılmaz."""
    ozel = re.sub(rf"\bsome(?:one|thing) {k.DISARIDA}\b", "it", ozel)        # otonom_kareler.bakilan_ikinci: kadrajda değil
    # "Wide shot, the whole man in the frame" (otobüs şoförü, 2 Ocak): kadraj cümlesi kahramanı anlatır, yabancı sanılınca kişi ve el soruları düşüyordu
    ozel = re.sub(r"(\bshot\b[^.]*?),?\s+the\s+(?:(?:whole|entire|full)\s+)?(?:[\w-]+\s+){1,3}?(?:in|inside)\s+the\s+(?:frame|shot|view)\b", r"\1", ozel, flags=re.I)
    # "The girl points, and her brother swallows" (arıcının ikizleri, 2 Ocak): kahraman bir oğlanla bir kızsa kardeşi öbürüdür
    if k.cogul(bas) == 2 and re.search(r"\ba\s+(?:[\w-]+\s+){0,2}?(?:boy\s+and\s+a\s+(?:[\w-]+\s+){0,2}?girl|girl\s+and\s+a\s+(?:[\w-]+\s+){0,2}?boy)\b", (k._cumleler(bas) or [""])[0], re.I):
        ozel = re.sub(r"\b(?:her|the)\s+(?:twin\s+)?brother\b", "the boy", re.sub(r"\b(?:his|the)\s+(?:twin\s+)?sister\b", "the girl", ozel, flags=re.I), flags=re.I)
    # "She steps back to judge it", "He sits down to guard the fire" (pastacı, 208. tur): fiildir, kareye yargıç da bekçi de girmez; kişi ve el soruları düşüyordu
    ozel = _MESLEK_FIILI.sub(lambda y: f"{y[1]}check" if y[1] else f"{y[2]}checks", ozel)
    # "A newborn lamb butts the teat away" (kuzu besleyen kadın, 2 Ocak): yeni doğan kuzudur, bebek sanılınca kişi sorusu düşüyordu
    ozel = re.sub(r"\bnew-?born\s+(?=(?:[a-z]+\s+)?([a-z]+)\b)", lambda y: "" if any(w in k._HAYVAN_ADI for w in re.findall(r"[a-z]+", y.string[y.end():].lower())[:2]) else y[0], ozel, flags=re.I)
    # "A magnifying lamp on a steel arm stands on the left" (porselen onarımcısı, 2 Ocak): lambanın koludur
    ozel, bas = (re.sub(r"\b(on|from|at\s+the\s+end\s+of)\s+an?\s+(?:[\w-]+\s+)?(?:steel|metal|iron|brass|chrome|swing|swivel|folding|jointed|hinged|mechanical|robotic|wooden|crane)\s+arm\b", r"\1 a stand", y, flags=re.I) for y in (ozel, bas))
    # "steel beams in the middle, a crane arm on the left" (gökdelen işçisi, 228. tur): vincin koludur, filmin bütün kişi ve el soruları düşüyordu
    ozel, bas = (re.sub(r"\b(an?|the|one|two)\s+((?:[a-z]+\s+)?(?:crane|robot|excavator|lever|signal|semaphore|record|gramophone))\s+arms?\b(?!\s+of\b)", r"\1 \2", y, flags=re.I) for y in (ozel, bas))
    # "A voice crackles from the receiver" (kutup kâşifi, 1 Ocak): telsizden gelen ses kimseyi göstermez
    ozel = re.sub(r"\b(?:an?|the)\s+(?:[\w-]+\s+)?voices?\s+(?:crackles?|hisses|booms?|comes?|speaks?|answers?|sounds?|calls?|breaks?|rasps?|echo(?:es)?)\s+(?:\w+\s+)?(?:from|out\s+of|through|over|on)\s+the\s+"
                  r"(?:[\w-]+\s+)?(?:radio|receiver|speakers?|loudspeaker|phone|telephone|walkie-talkie|headset|intercom|set|box|earpiece)\b", "sound crackles", ozel, flags=re.I)
    # "A family living room on a Sunday morning" (yastık kalesindeki çocuk, 2 Ocak): aile odanın sahibidir, filmin bütün kişi ve el soruları düşüyordu
    bas, ozel = (re.sub(r"\bfamily(?=(?:['’]s)?\s+(?:living\s+room|dining\s+(?:room|table)|sitting\s+room|home|house|apartment|flat|kitchen|farm\w*|garden|yard|car|van|sofa|table|dinner|bakery|shop|store|restaurant|business|workshop|vineyard|orchard|boat|"
                        r"recipe|album|photos?|albums|heirloom|treasure|chest|clock|bible|ring|name|tree|tomb|grave|crest|tradition|secret|cabin|cottage|tent|dog|cat|room|lounge|bathroom)\b)", "old", x, flags=re.I) for x in (bas, ozel))
    if re.search(r"\bthe\s+(?:whole|entire)\s+(?:camp|village|town|crew|street|class|market|square|team|tavern|bar|cafe|restaurant|station|crowd|tribe|neighbou?rhood)\s+(?:\w+ly\s+)?(?!is\b|was\b|lies\b|glows\b|shines\b|sparkles\b|smells\b)[a-z]+s\b", ozel, re.I):
        return True          # "the whole camp moves at once": kalabalıktır
    # "A nomad camp on the Anatolian plateau" (halı dokuyan kız, 2 Ocak): obanın adıdır, filmin bütün kişi ve el soruları düşüyordu
    bas, ozel = (re.sub(rf"\b(?:{_MESLEK})\s+(?=(?:camp|encampment|tent|tents|village|settlement|hut|huts|cabin|cottage|quarter|district|yurt|trail|path|road|forge|longhouse|longship|hall|fort|stronghold|outpost|harbou?r|dock|shipyard|boatyard|quarry|workshop|north|south|east|west|country|lands(?=\s*[,.])|coast|shore|age|era|times(?=\s*[,.])|world|kingdom|empire|port|town|city|island)\b(?!\s+of\b))", "old ", x, flags=re.I) for x in (bas, ozel))
    # "The goat springs onto the coppersmith's stall" (Mostar, 216. tur): mekânda yazan tezgâhın adıdır, bakırcı kareye girmez
    ozel = re.sub(rf"\b(the|an?)\s+((?:{_MESLEK})['’]s\s+(stall|shop|counter|booth|cart|workshop|forge|bench|tent|hut|boat|wagon))\b", lambda y: f"{y[1]} {y[3]}" if re.search(rf"\b{re.escape(y[2])}\b", bas, re.I) else y[0], ozel, flags=re.I)
    # "his thumb rests on a child's drawing of a house" (ciltçi, 2 Ocak): resmi yapan çocuk karede değildir
    ozel = re.sub(r"\b(?:an?|the|some)\s+(?:[a-z]+\s+)?(?:child|kid|boy|girl|baby|toddler|stranger|soldier|sailor|woman|man|king|queen)['’]s\s+(?=(?:[a-z]+\s+){0,3}?(?:drawings?|handwriting|scribbles?|marks?|doodles?|scrawl|fingerprints?|crayons?|pencil|sketch|signature|letter|name|shoes?|socks?|slippers?|boots?|backpack|schoolbag|blanket|marbles?|handprints?|footprints?|tooth|coat|dress|mittens?|"
                  r"shirts?|jackets?|sweaters?|cardigans?|jumpers?|trousers|pants|skirts?|uniforms?|costumes?|caps?|bonnets?|capes?|vests?|pajamas|pyjamas|nightgowns?|bed|chair|stool|notebook|balloon|sled|ball|doll|rattle|cup|spoon|bowl|bootees|booties|toys?|cradle|crib|portrait|diary|ring|sword|glove|scarf|hat|song|grave|lullaby|bicycle|bike|kite|paper\s+[a-z]+)\b)", "an old ", ozel, flags=re.I)
    # "cutting one strand after another while the girl holds the beak" (ağa takılan pelikan, 255. tur): "another while the girl" ikinci bir kız sanılıyordu
    ozel = re.sub(r"\b(one\s+[a-z]+)\s+after\s+(?:another|the\s+other)\b", r"\1", ozel, flags=re.I)
    # "her knuckles swollen, her fingertips patient", "her gaze lost in the curved reflection" (orkideli kadın, bakır cezve, 2 Ocak): hasta da ayna da yok, kişi ve el soruları düşüyordu
    ozel = re.sub(r"(?<!\bthe )(?<!\ban )(?<!\ba )(?<!\bevery )(?<!\beach )(?<!\banother )\bpatient\b(?!\s+(?:lies|sits|sleeps|wakes|in|on)\b)|\bpatient(?=\s+(?:hands?|fingers?|fingertips|strokes?|smile|eyes|gaze|voice|movements?|care|rhythm|face)\b)", "calm", ozel, flags=re.I)
    ozel = re.sub(r"\b(?:in|at|on|into)\s+the\s+(?:curved|warped|blurred|blurry|distorted|faint|dim|bent|stretched|trembling|golden|copper|brass)\s+reflection\b(?!\s+of\b)", "there", ozel, flags=re.I)
    # "the boy answers for every one of them in a different voice" (köy okulu, 2 Ocak): kendi sesidir
    ozel = re.sub(r"\bin\s+(?:an?|his|her|its|the\s+same)\s+(?:[\w-]+,?\s+){0,3}voice\b", "aloud", ozel, flags=re.I)
    # "An empty boxing gym, peeling posters" (boksör ile kızı, 2 Ocak): afiş kareye dağ ve gemi resmi diye yazılıyor (tabela_resmi), filmin bütün kişi ve el soruları düşüyordu
    bas, ozel = (k._AFIS.sub("prints", x) for x in (bas, ozel))
    # "a collapsed billboard on the right" (sel altındaki çatı, 245. tur): yıkık panoda yüz yoktur, filmin bütün kişi soruları düşüyordu
    bas, ozel = (re.sub(r"\b(?:collapsed|fallen|toppled|blank|empty|bare|rust(?:y|ed)|broken|wrecked)\s+billboards?\b", "metal frame", x, flags=re.I) for x in (bas, ozel))
    # "holds the cat statue behind his back" (Teb'de tahıl ambarı, 246. tur): heykel hayvandır, insana benzemez; üç kişilik filmin bütün kişi ve el soruları düşüyordu
    bas, ozel = (re.sub(r"\b([a-z]+)\s+(?:statues?|statuettes?|figurines?|sculptures?|carvings?|figures?|figureheads?|idols?)\b", lambda y: f"{y[1]} toy" if y[1].lower() in k._HAYVAN_ADI | k._YARATIKLAR else y[0], x, flags=re.I) for x in (bas, ozel))
    # "a long mirror covered with a sheet" (kapanan berber, 2 Ocak): örtülü ayna kimseyi göstermez
    bas, ozel = (re.sub(r"\bmirrors?\s+(?:is\s+|are\s+|all\s+|now\s+)?(?:covered|draped|hidden|wrapped)\s+(?:with|by|in|under|behind)\b", "shelf covered with", x, flags=re.I) for x in (bas, ozel))
    # "He checks the rearview mirror" (taksici), "the motorcycle's side mirror": avuç kadar cam kimseyi çoğaltmaz
    bas, ozel = (re.sub(r"\b(?:rear-?view|rear|side|wing|handlebar|door)\s+mirrors?\b", "car window", x, flags=re.I) for x in (bas, ozel))
    # "A misty rice terrace at sunrise, mirrored water" (çeltik tarlasındaki manda, 2 Ocak): durgun sudur, ayna değil; filmin bütün kişi soruları düşüyordu
    bas, ozel = (re.sub(r"\bmirrored\s+(?=(?:[a-z]+\s+)?(?:water|waters|lake|sea|pond|paddies|paddy|fields?|terraces?|pools?|puddles?|canals?|clouds?|sky|skies|light|towers?|windows|skyscrapers?|glass|sunglasses|glasses|lenses|visor)\b)", "still ", x, flags=re.I) for x in (bas, ozel))
    # "Pink dawn, the sky mirrored underfoot" (Tuz Gölü), "A frozen fjord in the age of the Vikings" (219-220. tur): ne ayna var ne kalabalık, filmin bütün kişi soruları düşüyordu
    bas, ozel = (re.sub(r"\b(sky|clouds?|stars?|sun|moon|light|trees|mountains?|peaks?|hills?|city|lights|lanterns?)\s+(?:(?:is|are)\s+)?mirrored\b", r"\1 shining", re.sub(
        r"\b(?:in|from|during)\s+the\s+(?:age|ages|time|times|days|era|reign|century)\s+of\s+(?:the\s+)?(?:[a-z]+\s+)?[A-Z][a-z]+s?\b(?:\s+(?:the\s+[A-Z][a-z]+|[IVX]+))?", "long ago", x), flags=re.I) for x in (bas, ozel))
    # "The baskets of oysters crowd the right" (inci avcısı, 2 Ocak): fiildir, kalabalık yoktur
    bas, ozel = (re.sub(r"(?<!\bthe\s)(?<!\ba\s)(?<!-)\bcrowd(?=\s+(?:the|every|each|both|its|his|her|a)\s+[a-z])", "fill", x) for x in (bas, ozel))
    # "It rattles across the workbench, over the ruler, past the paint pots" (oyuncakçı, 2 Ocak): cetveldir
    if not re.search(r"\b(?:palace|throne|king|queen|sultan|emperor|court|crown|pharaoh)\b", f"{bas} {ikinci}", re.I):
        ozel = re.sub(r"\b((?:over|under|with|past|along|across|against|onto|on|picks\s+up|holds|lifts|takes|grabs|uses)\s+(?:the|a|his|her)\s+)ruler\b(?!['’])", r"\1stick", ozel, flags=re.I)
    # "A voice calls for help from behind the boxes" (itfaiyeci ve papağan, 2 Ocak)
    ozel = re.sub(r"\b(?:an?|the)\s+(?:[\w-]+\s+){0,2}?voices?\s+(?:\w+ly\s+)?(?:calls?|cries|shouts?|screams?|sings?|whispers?|answers?|laughs?|says?|speaks?|begs?|asks?|hums?|groans?|sobs?|reads?|counts?|announces?|repeats?)\b[^.;]*?\s(?:from|behind|inside|beyond|outside|somewhere|below|above)\b",
                  "sound comes from", ozel, flags=re.I)
    ozel = re.sub(r"\b(?:an?|the)\s+(?:[\w-]+\s+)?voice\s+from\s+the\s+(?:radio|phone|telephone|gramophone|record\s+player|receiver|walkie-talkie|speaker|tape\s+recorder|answering\s+machine|headphones)\s+[a-z]+s\b", "sound comes", ozel, flags=re.I)
    # "A voice reads names, one after another" (radyo dinleyen balıkçı, 2 Ocak)
    ozel = re.sub(r"(^|(?<=[.!?]\s))A\s+voice\s+(?:reads|counts|announces|repeats|begins|comes|fills)\b[^.;!?]*", "A distant sound", ozel, flags=re.I)
    # "From the other side, a voice begins to sing" (1914 siperi, 2 Ocak): şarkı söyleyen karede değildir, kişi ve el soruları düşüyordu
    ozel = re.sub(r"(^|(?<=[.!?]\s))(From|Behind|Beyond|Outside|Somewhere|Far\s+away|In\s+the\s+(?:dark|distance|fog|next\s+room))\b([^.,;!?]*),\s+(?:an?|another)\s+(?:[\w-]+\s+){0,2}?voices?\s+[^.;!?]*", "A distant sound", ozel, flags=re.I)
    # "Children's voices ring up from the street" (terzi nine, 1 Ocak): yalnız duyulur, karede değildir
    ozel = re.sub(r"\b(?:the\s+|some\s+|distant\s+)*(?:children|kids|women|men|people|neighbou?rs|strangers|soldiers|sailors|workers|guests)['’]s?\s+(?:(?:distant|muffled|happy|loud|far-off)\s+)?"
                  r"(?:voices?|laughter|shouts?|cries|singing|songs?|footsteps|screams?|cheers|chatter|applause)\b", "sounds", ozel, flags=re.I)
    ozel = re.sub(r"\b(?:waves|calls|shouts|smiles|nods)\s+(?:\w+ly\s+)?(?:to|at)\s+some(?:one|body)\s+(?:outside|below|down\s+there|in\s+the\s+distance|off-?screen)\b", "waves", ozel, flags=re.I)
    ozel = re.sub(r"\b(like|as)\s+(?:an?|the)\s+(?:[\w-]+\s+){0,2}?(?:child|baby|boy|girl|man|woman|king|queen|prince|princess|soldier|dancer|doctor|thief|ghost|statue|teacher|mother|father|school(?:boy|girl)|giant|"
                  r"hero|sailor|clown|puppet|monk|wizard|beggar|general|warrior|student|conductor|champion|ballerina|pirate|knight|gentleman|lady|partner|bride|groom|friend|sultan|emperor|empress|guest|guard|acrobat|"
                  r"schoolboy|schoolgirl|toddler|tourist|stranger|priest|nurse|hunter|captain)\b(?!['’])(?!\s+(?:who|"
                  r"walks|runs|sits|stands|comes)\b)",
                  r"\1 that", ozel, flags=re.I)          # "It cries like a child" (fok yavrusu, 1 Ocak): benzetmedeki çocuk karede değildir
    # "A dark tomb in the Valley of the Kings" (mezar soyguncusunun oğlu, 1 Ocak): yer adı, krallar karede değildir
    yeri = re.compile(r"\b(Valley|Temple|Bridge|Gate|Hall|Tower|Square|Street|Palace|House|Isle|Island|Bay|Cape|Church|Mosque|Tomb|Well)\s+of\s+(?:the\s+)?(?:[A-Z][\w-]+\s+)?[A-Z][\w-]+")
    bas, ozel = yeri.sub(r"\1", bas), yeri.sub(r"\1", ozel)
    ozel = re.sub(r"\b(?:nobody|no\s+one)\b(?!\s+(?:but|except|else)\b)", "nothing", ozel, flags=re.I)          # "Nobody moves" (firavun mezarı, 2 Ocak): üç kişilik son sahnede kişi sayılmıyordu
    # "Medium wide shot, the whole figure in the frame" (Rus köyünde nine, 2 Ocak): kahramanın bedenidir
    ozel = re.sub(r"\b((?:the|his|her|their)\s+(?:whole|full|entire)\s+)figures?\b", r"\1body", ozel, flags=re.I)
    # "Her dark eyes reflect a thousand points of light" (uzay gemisindeki fidan, 2 Ocak): gözde parlayan ışıktır, ayna değil
    ozel = re.sub(r"\b(eyes?|pupils?|glasses|spectacles|goggles|visor|helmet|lenses)\s+(?:\w+ly\s+)?reflect(?:s|ing)?\s+(?=(?:[\w-]+\s+){0,6}?(?:light|lights|points?|stars?|fire|flames?|glow|screens?|sky|sea|waves|water|sun|moon|city|candles?|lanterns?|"
                  r"lamps?|colou?rs|snow|sparks|embers|neon)\b)", r"\1 shine with ", ozel, flags=re.I)
    # "lines it up with the others on the fence" (pekmez kaynatan nine, 2 Ocak): ötekiler kavanozdur
    ozel = re.sub(r"\b((?:puts?|places?|sets?|lines?|hangs?|lays?|stacks?|adds?|drops?|arranges?|piles?|tucks?|pins?|slides?|stores?)\s+(?:it|them|one|(?:the|an?|his|her|one)\s+(?:[\w-]+\s+){0,3}?[\w-]+)\s+(?:up\s+|down\s+|back\s+|in\s+)?"
                  r"(?:with|among|beside|next\s+to|on\s+top\s+of|between|to|behind|under|above)|\b(?:puts?|places?|sets?|hangs?|lays?|keeps?)\s+(?:it|them)\b[^.;]{0,30}?(?:apart|away)\s+from)\s+the\s+others?\b", r"\1 it", ozel, flags=re.I)
    # "She puts it on the windowsill beside eleven others" (kâğıt turna katlayan hemşire, 2 Ocak): ötekiler turnadır
    ozel = re.sub(r"\b((?:puts?|places?|sets?|lines?|hangs?|lays?|stacks?|adds?|pins?)\s+(?:it|them|one|(?:the|an?|his|her|one)\s+(?:[\w-]+\s+){0,2}?[\w-]+)\s+(?:(?:on|onto|in|into|at)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}?[\w-]+,?\s+)?"
                  r"(?:with|among|beside|next\s+to|between|behind|under|above))\s+(?:the|all\s+the|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:a\s+|two\s+|three\s+)?(?:dozen|hundred|thousand)s?(?:\s+of)?|many|\d+)\s+others\b", r"\1 it", ozel, flags=re.I)
    # "The tiny brass ballerina on the music box turns" (2 Ocak): kutunun figürüdür
    ozel = re.sub(r"\bthe\s+(?:[a-z-]+\s+){0,4}?(?:ballerina|dancer|angel|sailor|soldier|knight|horseman|rider|king|queen|prince|princess|sultan|shepherd|saint|mermaid|bride|groom|skater|fisherman|clown|acrobat|goddess|couple|lady|girl|boy|man|woman)\s+on\s+the\s+"
                  r"(?=(?:[\w-]+\s+){0,2}?(?:box|lid|vase|clock|watch|plate|coin|medal|jar|cup|teapot|ring|locket|brooch|carpet|rug|kilim|tapestry|tile|stamp|cover|card|poster|shield|hilt|globe|pendant|bowl|cake|bell|button)\b)", "part of the ", ozel, flags=re.I)
    # "She slips the glove onto a wooden hand" (eldivenci, 2 Ocak): kalıptır, kişinin eli değil
    ozel = re.sub(r"\ban?\s+(?:[\w-]+\s+)?(?:wooden|plaster|porcelain|ceramic|marble|plastic|bronze|brass|wax|mannequin['’]s)\s+(?:arm|hand|leg|foot|head|finger)\b", "a display form", ozel, flags=re.I)
    # "A guard's shadow slides across the wall" (hücredeki dövmeci, 2 Ocak): duvarda yalnız gölge var
    ozel = re.sub(r"\b(?:an?|the)\s+(?:[\w-]+\s+)?[\w-]+['’]s\s+(?:[\w-]+\s+)?shadow\b", "a shadow", ozel, flags=re.I)
    # "He holds a tiny arm against the shoulder" (kukla ustası, 2 Ocak): kuklanın koludur
    if re.search(r"\b(?:puppets?|puppeteer|dolls?|marionettes?|mannequins?|toys?|toymaker|sculptor|statues?|figurines?|prosthe\w+)\b", bas, re.I):
        ozel = re.sub(r"\ba\s+(?:(?:tiny|small|little|wooden|new|missing|broken|painted|porcelain|plastic|clay|tin|carved|loose)\s+)+(?:arm|hand|leg|foot|head|face|finger)\b", "a small part", ozel, flags=re.I)
    # "The pages riffle as if someone were breathing on them" (gece kütüphanesi, 2 Ocak): benzetmedeki kişi karede değildir
    ozel = re.sub(r",?\s+as\s+(?:if|though)\s+(?:someone|somebody|an?\s+(?:[\w-]+\s+)?(?:hand|finger|person|child|man|woman|giant|ghost))\b[^.;]*", "", ozel, flags=re.I)
    # "A child's cough echoes from beneath the bridge" (Floransa'daki yaşlı kadın, 2 Ocak): yalnız duyulur
    ozel = re.sub(r"\b(?:an?|the|some(?:one|body)['’]s)\s+(?:(?:[\w-]+\s+)?[\w-]+['’]s\s+)?(?:[\w-]+\s+)?(?:cough|cry|scream|shout|laugh|sob|whistle|song|lullaby|whisper|moan|yell|sneeze|call)\s+(?:echoes|rings|drifts|floats|rises|comes|carries|rolls|bounces)\b",
                  "sound echoes", ozel, flags=re.I)
    # "He hangs it on the nail, where two others already wait" (yay ustası, 2 Ocak): bekleyenler yaydır
    ozel = re.sub(r"\b((?:puts?|places?|sets?|hangs?|lays?|stands?|leans?)\s+(?:it|them|the\s+[^.;,]{1,40}?)\s+[^.;]{0,40}?,?\s*where\s+)(?:the|all\s+the|two|three|four|five|six|seven|eight|nine|ten|a\s+dozen|many|some|several)\s+others\b", r"\1more", ozel, flags=re.I)
    # "The lady fans herself by the door", "She fans the coals" (Murano'daki cam ustası, 2 Ocak): yelpazelenir, seyirci değildir
    ozel = re.sub(r"\bfans(?=\s+(?:himself|herself|itself|themselves|him|her|(?:the|his|her)\s+(?:[a-z]+\s+)?(?:fire|flames?|coals|embers|face|smoke|steam|neck|cheeks|dough|meat|corn|grill))\b)", "cools", ozel, flags=re.I)
    # "A tiny painted horseman appears on the egg under the tip" (minyatürcü, 2 Ocak): pirinç tanesi kadar resim kişi sayısını bozmaz
    ozel = re.sub(r"\ba\s+tiny\s+painted\s+(?:[a-z]+\s+)?[a-z]+(?=\s+(?:appears|emerges|grows|rises|takes|comes)\b)|\bthe\s+shadows\s+of\s+the\s+painted\s+[a-z]+", "a small pattern", ozel, flags=re.I)
    # "The others on the beam hum back" (keman tamircisi, 2 Ocak): kirişte asılı duran kemanlardır
    ozel = re.sub(r"\b(the)\s+others\s+(?=(?:hanging\s+|standing\s+|lined\s+up\s+)?(?:on|from|in)\s+(?:the|a|its|his|her|their)\s+(?:[a-z]+\s+)?(?:beam|shel(?:f|ves)|rack|hooks?|nails?|wall|cabinet|drawer|box|tray|case|jar|vase|counter|workbench|rail|"
                  r"string|basket|crate|window\s+sill|windowsill|sill)\b)", r"\1 rest ", ozel, flags=re.I)
    # "The workshop of a medieval clockmaker" (saatçi ile sultan, 2 Ocak): yerin sahibi kahramandır ya da karede yoktur; filmin bütün kişi ve el soruları düşüyordu
    # "The office of a bank director ... The director holds out the last spoon" (kasadaki reçel, 2 Ocak): tarifinde işi yazmayan kahramanın işini yeri söyler
    sahibi = {re.findall(r"[a-z]+", re.sub(r"['’]s?\s.*$", "", re.sub(r"^.*?\bof\s+", "", m[0]) if m["y"] else m[0]).lower())[-1] for m in _YERIN_SAHIBI.finditer(bas) if not re.search(r"\b(?:tomb|pyramid|palace|castle)\b", m[0], re.I)}
    bas = _YERIN_SAHIBI.sub(lambda m: m["y"] or f"the {m['s']}", bas)          # olayda "He enters the baker's shop": fırıncı içeride olabilir
    bas = re.sub(r"\b(?:Viking|Samurai|Roman|Aztec|Spartan)(?=\s+(?:age|era|times|ship|longship|village|hall|camp|settlement|empire|city|temple|boat|harbou?r)\b)", "old", bas, flags=re.I)          # "a beach in the Viking age" (1 Ocak)
    # "A painting table stands on the left" (porselen ressamı, 1 Ocak): tablo değil masadır, filmin hiçbir sahnesinde kişi sorulmuyordu
    bas, ozel = (re.sub(r"\b(?:painting|drawing)(?=\s+(?:tables?|desks?|boards?|studio|workshop|room|class|lesson|brush(?:es)?|tools|supplies|kit|apron)\b)", "work", x, flags=re.I) for x in (bas, ozel))
    # "The bishop taps his staff on the floor" (mozaik ustası, 1 Ocak): asasıdır, çalışanları değil
    ozel = re.sub(r"\b(?:his|her|the)\s+(?:(?:long|wooden|golden|gold|silver|heavy|tall|old|crooked|carved)\s+)?staff\b(?!\s+(?:members?|room|meeting)\b)", "the stick", ozel, flags=re.I)
    # "She raises her crook with both hands" (kurtla karşılaşan çoban kızı, 2 Ocak): dolandırıcı değil çoban değneğidir
    ozel = re.sub(r"\b(?:his|her|(?:the|an?)\s+shepherd['’]s)\s+(?:(?:long|wooden|heavy|old|carved|own)\s+)?crook\b", "the stick", ozel, flags=re.I)
    # "a statue of a cat on the right" (tapınak avlusu, 1 Ocak): hayvanın heykeli insana benzemez, kâtiple çırağının bütün kişi soruları düşüyordu
    heykel = re.compile(r"\b(?:statue|sculpture|carving|relief|mural|painting|picture|drawing|photo|portrait)s?\s+of\s+(?:an?\s+|the\s+)?([\w-]+(?:\s+[a-z]+)?)\b", re.I)
    bas, ozel = (heykel.sub(lambda m: "stone" if any(re.sub(r"s$", "", y) in _TUM_HAYVAN for y in m[1].lower().split()) else m[0], x) for x in (bas, ozel))
    if re.search(r"\bchess", f"{bas} {ozel}", re.I):          # "He moves the knight": satranç taşıdır, kişi ve el soruları düşmesin
        ozel = re.sub(r"\b((?:the|his|her|an?|their|one|two|last) (?:\w+ )?)(?:king|queen|knight|bishop|rook|pawn)(s?)\b", r"\1piece\2", ozel, flags=re.I)
    if ikinci or k.COGUL.match(bas):         # "focus on both men": kahramanla ikinci kişinin kendisidir, kişi ve el soruları bu yüzden düşmesin
        ozel = re.sub(r"\b(?:both|the (?:two|pair))(?: of)?(?: the)?(?: (?:old|young|little|small|elderly))? (?:men|women|people|boys|girls|children|kids|elders|friends|brothers|sisters|lovers|figures|rivals|opponents|teammates)\b", "both", ozel, flags=re.I)
        ozel = re.sub(r"\b(?:the (?:(?:old|elderly|aged|older|young|happy|loving|tired|smiling|little) ){0,2}(?:newlyweds|couple|duo|dancers|spouses|two of them|pair of them)|both of them)\b", "both", ozel, flags=re.I)
        # "The siblings chase the goat" (1 Ocak): tarifinde erkek kardeş ya da kız kardeş yazan ikinci kişi ile kahramandır
        ozel = re.sub(r"(?<!with )(?<!to )\bthe (?:(?:two|young|little|old) ){0,2}(?:siblings|twins|cousins|friends|travell?ers|companions)\b(?!['’])", "both", ozel, flags=re.I)
    ozel = re.sub(r"\b(light|lights|lamps?|lanterns?|sky|sun|moon|neon|clouds?|glow|stars|fire)\s+mirrors?\s+(?=in\b|on\b)", r"\1 shines ", ozel, flags=re.I)          # "Light mirrors in the puddles" (basketbol sahası, 1 Ocak): ayna yoktur
    # "The chrome mirrors the last light" (motorcu, 1 Ocak): fiildir; "his dark glasses mirror the window" da öyle
    ozel = re.sub(r"\b(?!(?:the|an?|his|her|its|this|that|old|big|small|tall|cracked|dusty|broken|hand|wall|bathroom|magic|rearview|round|and|or|in|of)\b)([a-z]+)\s+mirrors?\s+(?=(?:the|its|his|her|an?)\b)", r"\1 shows ", ozel, flags=re.I)
    if k.canli_hayvan(bas) or ikinci and k.canli_hayvan(ikinci):          # "The chick runs toward its mother" (penguen, 1 Ocak): annesi de hayvandır
        ozel = re.sub(r"\bits\s+(?:own\s+)?(?:mother|father|parents?|brothers?|sisters?|siblings?|family)\b", "the animal", ozel, flags=re.I)
    ozel = re.sub(r"\b(teeth|mouth)\b([^.;]{0,40}?)\bmirror\b", r"\1\2tool", ozel, flags=re.I)          # dişçinin aynası kimseyi göstermez
    ozel = re.sub(r"\bguide\s+(?=(?:lines?|ropes?|rails?|wires?)\b)", "long ", ozel, flags=re.I)          # "throws himself on the guide line" (Chartres şantiyesi, 252. tur): rehber değil halattır
    ozel = re.sub(r"\b(bronze|copper|signal(?:l?ing)?)\s+mirror\b", r"\1 disc", ozel, flags=re.I)          # İskenderiye fenerinin tunç yansıtıcısı (251. tur): tunç kimseyi ikinci bir kişi gibi göstermez
    # "The coach puts a hand on the boy's shoulder": el, adı yazılan kişinindir; "a hand lands on his shoulder" başkasınındır
    ozel = re.sub(rf"\b({_EL_KOYAR}\s+)a(?=\s+(?:\w+\s+)?(?:hand|arm)\b)", r"\1the", ozel, flags=re.I)
    # "writes her own name under three others", "carves a small hand into the last stone" (ciltçi ve basamaklı kuyu, 251. tur): ötekiler addır, oyulan el kimsenin değildir
    ozel = re.sub(r"\b(names?|signature|initials)\s+(under|below|beneath|among|beside|next\s+to|above|after)\s+(?:the\s+)?(?:[a-z]+\s+){0,2}?others\b", r"\1 \2 the list", ozel, flags=re.I)
    ozel = re.sub(r"\b(carves|chisels|engraves|scratches|draws|paints|sketches|etches)\s+an?\s+(?:[\w-]+\s+){0,2}?(?:hand|handprint|palm|finger|foot|eye|face)\b(?=\s+(?:in|into|on|onto|beside|at)\b|[.,])", r"\1 a shape", ozel, flags=re.I)
    # "leans against the doorframe with a hand over her heart" (kanal kentindeki yavru kedi, 249. tur): kendi göğsündeki el kendisinindir, omzuna konan el başkasının olabilir
    ozel = re.sub(r"(,\s+|\bwith\s+)an?(?=\s+(?:[\w-]+\s+)?(?:hand|palm|fist|finger)\s+(?:over|on|to|at|against|under|in|pressed\s+(?:to|over|against))\s+(?:her|his)\s+(?:own\s+)?(?:heart|chest|mouth|hips?|knees?|belly|stomach|forehead|cheek|chin|eyes?|lips|"
                  r"throat|waist|brow|ear|face|side|head|pocket|lap|temple|thigh)\b)", r"\1the", ozel, flags=re.I)
    # "He carves a figure smaller than a match" (bebek evi ustası, 1 Ocak): yontulan, kişi değildir
    ozel = re.sub(r"\b(carves|whittles|sews|models|molds|shapes|glues|varnishes)\s+(?:an?|the)\s+(?:(?:tiny|small|little|wooden|clay|wax|cloth|paper)\s+)*(?:figure|figurine|doll|puppet|angel|soldier|mermaid|man|woman)\b(?!['’])",
                  r"\1 a toy", ozel, flags=re.I)
    ozel = re.sub(r"\b(?:hand\s+over\s+hand|hand\s+in\s+hand|arm\s+in\s+arm|side\s+by\s+side|shoulder\s+to\s+shoulder)\b", "slowly", ozel, flags=re.I)          # "lowering the lantern on a rope hand over hand" (kuyu, 212. tur): "a ... hand" başkasının eli sanılıyordu
    # "He poles the narrow boat between the others" (yüzen pazar, 214. tur): ötekiler kayıktır, film kişi sorusuz kalıyordu
    ozel = re.sub(r"\b((?:boat|canoe|cart|wagon|car|truck|tent|stall|basket|crate|box|horse|camel|bottle|jar|book|balloon|kite|lantern)\b[^.;]{0,40}?\b(?:between|among|past|beside|behind|from|with|onto|over))\s+the\s+others\b", r"\1 the rest", ozel, flags=re.I)
    # "The widow pours tea with a steady hand" (samurayın dul eşi, 1 Ocak): el, işi yapanındır; kişi ve el soruları düşüyordu
    ozel = re.sub(r"\b(with\s+)(?:an?|one)(?=\s+(?!(?:severed|cut-off|wooden|metal|robotic|plastic|stone|mannequin|strange|stranger)\b)(?:[\w-]+\s+){0,2}?(?:hand|arm|palm|fist|finger|thumb|knuckle|foot|knee|elbow|"
                  r"shoulder)\b(?!\s+(?:on|around|over)\s+(?:his|her|their)\b))", r"\1the", ozel, flags=re.I)
    if ikinci and _insan(ikinci) == 1:          # "A yellow boot appears below the edge, then a hand in a grey glove" (dağcı ve arkadaşı, 1 Ocak): çekilen arkadaşınındır
        ozel = re.sub(r"\b(?:an?)\s+(?:[\w-]+\s+)?(?:boot|shoe|glove|hand|arm|foot|head)(?=\s+(?:in\s+an?\s+(?:[\w-]+\s+)?(?:glove|mitten|sleeve)\b|(?:\w+ly\s+)?(?:appears|emerges|(?:reaches|creeps|shoots|slips|"
                      r"gropes|stretches|darts|sneaks|pokes)\s+(?:in|out|up|through|from|over|around|under|across)\b)\b))", "it", ozel, flags=re.I)
    if ikinci and _insan(ikinci) == 1:          # "The two climbers plant the flag": kahramanla arkadaşıdır
        ozel = _IKISI_DE.sub(lambda m: f"{m[1]}both" if m[2].lower() in _IKILININ_ADI or re.search(rf"\b{m[2]}\b", f"{(k._cumleler(bas) or [''])[0]} {ikinci}", re.I) else m[0], ozel)
    ozel = _esyasiz(_kendileri(ozel, bas, ikinci))
    if _insan(bas):         # "He feeds the baby elephant", "the guard dog barks": hayvandır, kişi sayısı değişmez
        ozel = _YAVRU.sub(lambda m: "the animal" if _hayvan(f"A {m[1]}.") else m[0], ozel)
    if re.search(r"\b(?:everybody|everyone)\s+(?:else\s+)?(?:\w+ly\s+)?(?:claps|cheers|applauds|laughs|sings|dances|stares|gasps|shouts|stands\s+up|screams)\b", ozel, re.I):
        return True          # "He lifts her onto the table and everybody claps" (kahvedeki satranç, 1 Ocak): salondakiler de karededir
    if (ad_ := k._ad(ikinci)) and re.match(rf"(?:the\s+)?[\w-]+['’]s\s+{re.escape(ad_)}\b", ikinci, re.I):          # "the emperor's envoy": imparator karede değildir
        ozel = re.sub(rf"\b[\w-]+['’]s\s+(?={re.escape(ad_)}\b)", "", ozel, flags=re.I)
    dunya = _YERDEKI_ESYA.sub("thing", " ".join(k._cumleler(bas)[1:]))
    adlar = {k._ad(bas), k._ad(bas).removesuffix("s"), k._ad(ikinci), *re.findall(r"\w+", re.split(r",", ikinci)[0].lower())}
    kadin, erkek = (re.search(p, bas, re.I) for p in (r"\b(?:she|her)\b|\b(?:woman|girl)\b", r"\b(?:he|his)\b|\b(?:man|boy)\b"))
    # "Male, mid-30s ..." diye yazılan ya da mesleğiyle anılan adam sahnede "the man" olur; başka biri sanılınca altı sahnede kişi ve el hiç sorulmadı.
    # Çocuk kahramanın sahnesindeki "the man" başkasıdır.
    ilk = (k._cumleler(bas) or [""])[0]
    # "A boy soldier of fourteen ... The boy climbs the ladder" (1914 siperi, 2 Ocak): asker çocuk "the boy" diye anılınca başkası, yanındaki "the old man" ise kendisi sanılıyordu
    cocuk = re.match(r"An?\s+(?:[\w-]+\s+){0,3}?(boy|girl)\s+(?!of\b|with\b|in\b|and\b|who\b)[a-z]+\b", ilk, re.I)
    if cocuk:
        adlar.add(cocuk[1].lower())
    elif (c := _cinsi(bas)) or (kadin or erkek or re.match(r"(?:fe)?male\b", ilk, re.I)) and not re.search(r"\b(?:child|kid|teen\w*|toddler|baby|years?[- ]old)\b", ilk, re.I):
        adlar.add(c or ("woman" if kadin and not erkek or re.match("female", ilk, re.I) else "" if kadin and erkek else "man"))
    elif not re.search(r"\b(?:child|kid|teen\w*|toddler|baby|years?[- ]old)\b", ilk, re.I):
        adlar.add(_sahnedeki_adi(bas, ozel, ikinci))
    if ikinci and _insan(ikinci) == 1:          # "seeking comfort from the stranger" (215. prova): asansördeki yaşlı adamın kendisidir; "a stranger" yine başkasıdır
        adlar.add("stranger")
        # "Medium wide shot, static, the whole woman in the frame" (yarışçı ile kadın tamircisi, 2 Ocak): tarifinde "a woman" yazan ikinci kişidir
        adlar.add(adindan_cinsi(ikinci) or "stranger")
        if 0 < k._kac_yasinda(ikinci) <= 13:
            adlar.update(("child", "kid"))
    yas = k._kac_yasinda(ilk)
    if _insan(bas) == 1 and 0 < yas <= 17 and adindan_cinsi(bas):          # "An Inca runner's sister of eleven ... The girl runs out onto the swaying bridge" (1 Ocak)
        adlar.add(adindan_cinsi(bas))
    if _insan(bas) == 1 and (k._COCUK_SOZU.search(ilk) or 0 < yas <= 13) and not k._COCUK_SOZU.search((k._cumleler(ikinci) or [""])[0]):       # tek çocuk kahraman "the child", "the kid" diye de anılır
        adlar.update(("child", "kid", "youngster", "teenager", "teen", "lad", "lass"))
    # "A Hittite messenger boy of about twelve": "the messenger" kahramanın kendisidir (84. tur, 1 Ocak); başkası sanılınca kişi, el ve ayak hiç sorulmadı
    adlar.update(re.findall(r"[a-z]{4,}", re.split(r"[,.]|\b(?:of|in|with|who|about|aged|and|from|at|on|for|to|near|beside|behind)\b", ilk, maxsplit=1)[0].lower()))
    # "A boy of ten, an Egyptian tomb painter's nephew, thin": "His nephew wipes it away" kahramanın kendisidir (1 Ocak)
    adlar.update(x.lower() for x in re.findall(r"^[^,]+,\s+an?\s+[\w\s-]+['’]s\s+(?:[a-z]+\s+)?([a-z]+)(?=,)", ilk))
    if k.bebek(ilk):
        adlar.update(("baby", "newborn", "infant"))
    if k.cogul(ilk):          # "Two brothers, 8-year-old twin boys": "the twins", "both kids" onların kendisidir
        adlar.update({*re.findall(r"[a-z]+", ilk.lower()), "siblings", "pair"}, ("twins",) if re.search(r"\btwins?\b", ilk, re.I) else (), ("kids", "children") if k._COCUK_SOZU.search(ilk) else ())
    # "A woman ..., wearing a white doctor's coat": sahnede "the doctor" kahramanın kendisidir
    adlar.update(x.lower() for x in re.findall(r"\b([a-z]+)['’]s\s+(?:[\w-]+\s+){0,2}?(?:coat|uniform|hat|apron|outfit|suit|jacket|helmet|cap|robe|habit|gown|scrubs)\b", ilk))
    # "wearing teal scrubs ... He offers the doctor a chocolate", "red boxing shoes ... against the boxer's chest" (2 Ocak): tarifte iş yazmaz, giysisi söyler; başka biri sanılıp bütün kişi ve el soruları düşüyordu
    adlar.update(y for kalip, isler in _GIYSININ_ISI if kalip.search(ilk) and not kalip.search(ikinci) for y in isler.split() if not re.search(rf"\b{y}\b", ikinci, re.I))
    adlar.update(x for x in sahibi if _insan(bas) == 1 and re.fullmatch(_MESLEK, x) and not re.search(rf"\b{x}\b", ikinci, re.I))
    adlar.update(k._yakinligi(bas, ikinci))         # "The granddaughter hugs her grandfather": kahramanın kendisidir, kişi ve el soruları düşmesin
    # "He sees her at the end of the pier": kahramanın olmayan zamir başka birini gösterir
    zamir = not ikinci and ((erkek and not kadin and re.search(r"\b(?:she|her)\b", ozel, re.I)) or
                            (kadin and not erkek and re.search(r"\b(?:he|him|his)\b", ozel, re.I)))
    return bool(zamir or k.INSANLAR.search(f"{ozel} {dunya}") or yer and _KALABALIK_YER.search(f"{ozel} {dunya}") or _BASKA_KISI.search(dunya)
                or any(m[0].lower() not in adlar or _yasi_ters(ilk, ikinci, ozel[:m.start()]) or re.search(r"\b(?:an|a|another)\s+(?:[\w-]+\s+){0,2}$", ozel[:m.start()], re.I)
                       for m in _BASKA_KISI.finditer(ozel)))        # "carries an old man" kahraman olan "man" değildir


# Eli insanınkine benzeyen hayvan: bulucu ikisini ayıramaz
_ELLI_HAYVAN = re.compile(r"\b(?:monkeys?|baboons?|apes?|gorillas?|chimp\w*|orangutans?|macaques?|gibbons?|lemurs?|raccoons?|koalas?|sloths?)\b", re.I)


def _pati_var(bas: str, ozel: str) -> bool:
    metin = _HAYVAN_FIIL.sub(" ", _biblosuz(f"{bas} {ozel}"))          # "he ducks under the beam, bears the weight"
    metin = re.sub(r"\b(?:camel|horse|dog|donkey|mule|elephant|cat|lion|reindeer|goat|cattle|sheep)[- ](?:driver|trainer|breeder|"
                   r"seller|catcher|tamer|merchant|walker|doctor|dealer)s?\b", " ", metin, flags=re.I)
    return bool(_PATILI.search(metin) or k.SURU.search(metin))


def _ayak_sayilir(bas: str, ozel: str) -> bool:
    """Kadrajda hayvan patisi ya da boşta duran ayakkabı yoksa; ikisi de ayak sayılır. Kahramanın giydiği ("a pair of old boots") boşta değildir."""
    yer = " ".join(c for c in k._cumleler(bas)[1:] if not _GIYSI.search(c))
    return not (_BOS_AYAKKABI.search(f"{yer} {ozel}") or _pati_var(bas, ozel))


def _kisi_sorulari(n: int, hayvan: bool = False, ayak: bool = True, pati: bool = False, patili: bool = False) -> list[tuple[str, str | int, bool | str]]:
    """"el" sorusunun üçüncü alanı: eller sayılmakla kalmaz, her biri bir bileğe de düşmeli mi. pati: hayvan kadrajda geçiyor; kucaktaki yavrunun
    sarkan patisi 0,28 ile sahipsiz el sanıldı, sayımın 0,33 eşiğine ulaşmadı. patili: yanında patili ya da toynaklı bir hayvan var, patisi ayrı aranır."""
    # Hayvanın patisi de el ve ayak sayılabiliyor
    return [("kisi", KAC_KISI.get(n, UC_KISI), True)] + ([("el", 2 * n, PATILI)] * patili if hayvan else [("el", 2 * n, PATILI if pati and patili else not pati)] + [("ayak", 2 * n, True)] * ayak)


def _ayrinti_elleri(bas: str, ozel: str, ikinci: str, isi: str) -> list[tuple[str, str | int, bool]]:
    """Yakın çekimde görünen eller tek kahramanınsa ikisi de onun mu, ikiden çok mu. Yanında insan, adı geçen başkası ya da elli bir eşya (kukla, heykel) varsa sorulmaz."""
    if re.search(r"\b(?:puppets?|marionettes?|dolls?|mannequins?|statues?|statuettes?|figurines?|figures?|sculptures?|busts?|robots?|portraits?|photographs?|photos?|pictures?|paintings?|monkeys?|apes?|chimps?)\b", ozel, re.I):
        return []
    if _insan(bas) != 1 or ikinci and _insan(ikinci) or not re.search(r"\b(?:hands?|fingers?|fingertips?|fists?|palms?|thumbs?)\b", ozel, re.I) and not re.match(
            r"(?:\w+,?\s+)?(?:he|she|the\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:\w+ly\s+)?\w+s\s+(?:(?:at|up|down|on|off|out|open|into)\s+)?(?:the|an?|his|her|another|one|two)\b", isi, re.I) or _BIRI.search(ozel) or _baskasi(bas, ozel, ikinci):
        return []
    return [("kisi", IKI_KISI_ELI, False), ("el", 2, False)]


def _tur(bas: str) -> str:
    """Hayvan, yaratık ya da robot kahramanın türü: "A small fox kit" → "fox kit", "A red panda" → "red panda"; insanda, eşyada ve
    çoğul kahramanda boş."""
    bas = k._yavru_tarifi(bas)
    *once, ad = re.findall(r"\w+", k._ad_obegi(bas).lower()) or [""]
    if k.COGUL.match(bas) or not (ad in _TURLER or ad in k.YAVRU and once and once[-1] in _TURLER):
        return ""
    if ad in k.YAVRU and (m := re.search(rf"\b\w+[ -]\w+(?=\s+{ad}$)", k._ad_obegi(bas).lower().strip())) and (k._ADI_YANILTAN.search(m[0]) or k._IKI_SOZLU.search(m[0])):
        return f"{m[0]} {ad}"           # "A sea lion pup": "Is the main character ... a lion pup?" doğru kareyi elerdi
    return f"{once[-1]} {ad}" if once and (ad in k.YAVRU and once[-1] in _TURLER or _IKILI.match(once[-1])) else ad


def _ikiz_sorulari(bas: str, ozel: str, ikinci: str = "") -> list[tuple[str, str | int, bool]]:
    """Hayvan, yaratık ya da robot kahraman karede tek mi; metinde kendi türünden ya da ona benzeyen başka bir canlı geçiyorsa sorulmaz."""
    if not (tur := _tur(bas)):
        return []
    turler = [x for x in tur.split() if x in _TURLER or x in k.YAVRU]
    benzer = next((adlar.split() for *_, adlar in k.HAYVANLAR if set(turler) & set(adlar.split())), [])
    metin = " ".join([*k._dunya(k._cumleler(bas)), ozel, ikinci])
    # "He and his sister follow the dog": kız kardeş insandır, ikinci bir köpek değil
    if ikinci and _insan(ikinci) and (yakin := set(re.findall(r"\b(?:mother|father|parent|sibling|brother|sister|twin|rival|partner|companion|mate)\b", ikinci.lower()))):
        metin = re.sub(rf"\b(?:{'|'.join(yakin)})s?\b", " ", metin, flags=re.I)
    # Kahramanın kendisi: "the small hatchling", "the dragon"
    adlari = "|".join(x for x in re.findall(r"\w+", k._ad_obegi(bas).lower()) if x not in ("a", "an", "the"))
    metin = re.sub(rf"\b(?:the|this|its|his|her)\s+(?:(?!(?:{_BASKA_CANLI}|other|second)\b)[\w-]+\s+){{0,3}}?(?:{adlari})(?:\s+(?:{adlari}))*\b", " ", metin, flags=re.I)
    if re.search(rf"\b(?:{_BASKA_CANLI}|(?:{'|'.join([*benzer, *turler])})(?:e?s)?)\b", metin, re.I):
        return []
    return [("ikiz", IKIZ.format(tur), False)]


def _tarifi(bas: str) -> str:
    """Ortak başın kahramanı anlatan cümleleri."""
    c = k._cumleler(bas)
    dunya = k._dunya(c)
    return " ".join(x for x in c if x not in dunya)


def _cogul(ad: str) -> str:
    return re.sub(r"rf$", "rve", re.sub(r"(?<=s)$|(?<=x)$", "e", ad)) + "s"


def _tek_sorulari(bas: str) -> list[tuple[str, str | int, bool]]:
    if k.COGUL.match(bas):
        return []
    adlar = dict.fromkeys((m[1] or m[2]).lower() for m in _TEK.finditer(_tarifi(bas)))
    return [("tek", FAZLA.format(_cogul(x), k._ad(bas) if _insan(bas) else "head of the character" if x in ("feather", "horn", "antenna") else "character"), False)
            for x in adlar if not (x == "collar" and _insan(bas))]     # gömleğin yakası iki parçadır: "Are there two collars on the boy?" sekiz sağlam kareyi eledi


def _sizma_sorulari(bas: str, ozel: str, ikinci: str, ayrinti: bool) -> list[tuple[str, str | int, bool]]:
    """Kahramanın üstündeki eşyalardan sahnede adı geçmeyen ve ikinci kişinin tarifinde olmayanlar: öteki kişide ya da ayrıntı planında görünmemeli."""
    if not (ikinci or ayrinti) or ayrinti and k.KISININ.search(ozel):
        return []
    tarif = _tarifi(bas)
    esya = {m[2].lower(): re.sub(r"\b(?:single|lone|solitary) ", "", f"{m[1]}{m[2]}".lower()) for m in _TAKILI.finditer(tarif)
            if not re.search(rf"\b{m[2]}s?\b", f"{ozel} {ikinci}", re.I)
            and not (m[2].lower() == "collar" and _insan(bas))}        # insanda "a coat with a wide flat collar" giysinin parçasıdır
    esya = list(esya.values())[:3]
    # Sarılınca fırıncının üstünde postacının lacivert montu çıktı. Giysiler ortak söz taşıyorsa ya da ikincinin giysisi yazılmamışsa sorulmaz.
    ust, giydigi = (_ARTIKEL.sub("", _sade(x)) if (x := _gorunum(t).get("ust")) else "" for t in (tarif, ikinci))
    # Cinsi bilinen ikinci kişide bunu _ters_sorulari sorar: "Can you see the mustard yellow cardigan on the caretaker?" siyah paltolu bekçiye 0,08-0,10 verdi
    if ust and giydigi and (ayrinti or not _cinsi(ikinci)) and not {*ust.split()} & {*giydigi.split()} and not re.search(rf"\b{ust.split()[-1]}\b", f"{ozel}. {' '.join(esya)}", re.I):
        esya.append(ust)
    return [("sizma", SIZMA_AYRINTI.format(x) if ayrinti else SIZMA.format(x, _kim(ikinci, True)), False) for x in esya]


def _kim(ikinci: str, giysiyle: bool = False) -> str:
    """Yan kişinin denetçiye söylenen adı. "On the Deniz" kimdir, model bilemez: özel adın yerini cinsi alır, giysiyle anılırsa giysisi de söylenir."""
    ad = _ARTIKEL.sub("", k._ad_obegi(ikinci))
    if not _OZEL_AD.fullmatch(ad) or not (cins := isinden(ikinci)):
        return ad
    ust = _ARTIKEL.sub("", _sade(x)) if giysiyle and (x := _gorunum(ikinci).get("ust")) else ""
    return f"{cins} in the {ust}" if ust else f"other {cins}" if adindan_cinsi(ikinci) else cins


_OZEL_AD = re.compile(r"[A-ZÇĞİÖŞÜ][\w'’-]+")
_YAKINI = (r"(?:his|her|their|the|an?)\s+(?:(?:little|young|older?|elder|younger|small|twin|best|baby|lost|new)\s+){0,2}(?:(?:grand|step)?(?:daughter|son|child|mother|father)|sister|brother|"
           r"wife|husband|friend|girl|boy|baby|niece|nephew|aunt|uncle|partner|colleague|neighbou?r|assistant|apprentice|student|teacher)")


def _adi_kim(olay: str, bas: str, *yanlar: str) -> str:
    """Olayda özel adıyla geçen yan kişiler cinsleriyle: "She carries Deniz" -> "She carries the boy", aynı cinstense "the other woman"."""
    for i, yan in enumerate(yanlar):
        adi = re.match(rf"(?:the\s+)?({_OZEL_AD.pattern})\s*,", yan)
        if not adi or not (cins := isinden(yan) or _tur(yan)) or cins in map(adindan_cinsi, yanlar[:i]):
            continue
        ad = re.escape(adi[1])
        kim = f"other {cins}" if cins == adindan_cinsi(bas) else cins
        olay = re.sub(rf"\b((?:{_YAKINI})),?\s+{ad}\b", r"\1", olay)            # "his daughter Mira" -> "his daughter"
        olay = re.sub(rf"\b(?:[Tt]he\s+)?((?:little|young|old|small|poor|tiny)\s+)?{ad}\b", lambda m, kim=kim: f"the {m[1] or ''}{kim}", olay)
    return olay[:1].upper() + olay[1:]


def _anilan(kisi: str, oteki: str = "") -> str:
    """Görünüm sorularında kişinin adı. Taksicinin doğru karesinde "Does the driver have curly dark brown hair?" 0,38, "Does the man have ..." 0,89 aldı; sekiz
    filmin doğru karelerinde cinsiyle anmak hep en az mesleği kadar tuttu (28 Aralık). Yanındaki de aynı cinstense "the man" hangisi olduğunu söylemez."""
    if _insan(kisi) == 1 and (cins := _cinsi(kisi)) and not (oteki and _insan(oteki) and _cinsi(oteki) in ("", cins)):
        return cins
    return ""


# "A bride of twenty-five", "his mother": cinsini adı söyler, yaşı çocuksa söylemez
_CINS_ADI = re.compile(r"\b(?:(bride|waitress|actress|hostess|stewardess|seamstress|queen|princess|duchess|empress|countess|nun|widow|lady|(?:god|grand|step)?mother|grandma|wife|(?:grand|step)?daughter|(?:step)?sister|niece|aunt|\w+woman)|"
                       r"(?:(?:bride)?groom|waiter|king|prince|duke|emperor|monk|widower|gentleman|(?:god|grand|step)?father|grandpa|husband|(?:grand|step)?son|(?:step)?brother|nephew|uncle|(?!(?:hu|ger|ro|sha|talis|otto)man\b)\w+man))$", re.I)
_COCUK_YASI = re.compile(r"\b(?:little|child|baby|infant|toddler|teen\w*|(?:of|aged)\s+(?:about\s+)?(?:[1-9]|1\d|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen)(?!-))\b|"
                         r"(?:\d|1\d|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen))[- ]years?[- ]old)", re.I)


def _cinsi(tarif: str) -> str:
    """"woman", "man", "girl", "boy"; tarif söylemiyorsa "" (bot yan kişiyi "the Mira, 5-year-old girl with ..." diye yazar). Meslek adıyla sorulunca ("the restorer") denetçi iki kişiyi karıştırdı."""
    if m := re.search(r"\b(woman|man|girl|boy)$", _adsiz(tarif), re.I) or re.search(
            r"^[^,]+,\s+(?:an?\s[^,]*?|(?:(?!(?:with|wearing|holding|carrying|in|on|at|of|by|and|or|like|near|beside|from|to|for|than|who|whose)\b)[\w'’-]+\s+){0,4}?)\b(woman|man|girl|boy)\b(?!['’]s)",
            (k._cumleler(tarif) or [""])[0], re.I):
        return m[1].lower()
    ilk = (k._cumleler(tarif) or [""])[0]
    if (m := re.match(r"(?:an?\s+|the\s+)?(fe)?male\b(?:\s+(?:[\w-]+\s+){0,2}?(child|kid|toddler|teen\w*)\b)?", ilk, re.I)) and _insan(tarif):
        return "" if m[2] and "teen" in m[2].lower() else ("girl" if m[1] else "boy") if m[2] else "woman" if m[1] else "man"
    # "A lion tamer's son, nine years old" (1 Ocak): sahnede "the boy" diye anılınca başkası sanılıp kişi ve el soruları düşüyordu
    if (m := re.match(r"(?:an?|the)\s+(?:[\w'’-]+\s+){0,4}?(?:(grandson|son|nephew|prince)|(?:granddaughter|daughter|niece|princess))(?:,|\s+of\s+(?=[\w]+\b,?))", ilk, re.I)) and re.search(
            r"\b(?:[3-9]|1[0-5]|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen)[- ]years?[- ]old\b"
            r"|^[^,]*\b(?:prince|princess|son|daughter|nephew|niece)\s+of\s+(?:[3-9]|1[0-5]|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen)(?=\s*[,.]|\s+with\b|"
            r"$)", ilk, re.I):          # "A young prince of eleven" (1 Ocak)
        return "boy" if m[1] else "girl"
    # "A shipyard carpenter's daughter of about nine", "a daughter aged eight" (85. tur, 1 Ocak): "the girl" kahramanın kendisidir
    if m := re.match(r"(?:an?|the)\s+(?:[\w'’-]+\s+){0,5}?(?:(grandson|son|nephew)|(?:granddaughter|daughter|niece))\s+(?:of\s+about|of|aged|about|around)\s+(?:about\s+)?"
                     r"(?:[3-9]|1[0-5]|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen)\b", ilk, re.I):
        return "boy" if m[1] else "girl"
    if m := re.match(r"(?:an?|the)\s+(?:(?!(?:with|in|of|and)\b)[\w'’-]+\s+){0,3}?(boy|girl)\s+[a-z]+(?=\s*(?:[,.]|$))", ilk, re.I):          # "A boy king, nine years old" (1 Ocak)
        return m[1].lower()
    yas = _YASI_BELLI.search(ilk)
    return "" if not yas or "teens" in yas[0].lower() else {"his": "man", "her": "woman"}.get(yas[0].split()[1].lower(), "")


_TAKTIGI = re.compile(rf"(?:^|,|\band|\bwith|\bwearing|\bin)\s+(?:an?\s+)?((?:{_RENK})\s+(?:(?!and\b|with\b|of\b)[\w-]+\s+){{0,2}}?(gloves|mittens|hat|cap|beret|turban|headscarf|scarf))\b", re.I)
TERS = "Is the {} wearing {}?"


def adindan_cinsi(tarif: str) -> str:
    """_cinsi'nin bilemediğini adından söyler ("the bride" -> "woman", "his son, 8" -> "boy"); adı söylemiyorsa "". Denetçinin sorduğu ad değişmesin diye ayrıdır."""
    if c := _cinsi(tarif):
        return c
    m = _CINS_ADI.search(_adsiz(tarif))
    if not m or not _insan(tarif):
        return ""
    ilk = (k._cumleler(tarif) or [""])[0]
    if _COCUK_YASI.search(", ".join(ilk.split(", ")[:2])) or re.match(r"[^,]*,\s*(?:[1-9]|1[0-2])\s*(?:,|$|years? old\b)", ilk):
        return "girl" if m[1] else "boy"
    return "" if _COCUK_YASI.search(ilk) else "woman" if m[1] else "man"         # "his wife, holding a baby": yaş kucağındakinindir


def isinden(tarif: str) -> str:
    """Özel adıyla yazılan kişinin ne olduğu: cinsi, o belli değilse işi ("the Emre, 19-year-old soldier with ..." -> "soldier"); ikisi de yoksa ""."""
    if c := adindan_cinsi(tarif):
        return c
    m = re.match(rf"(?:the\s+)?{_OZEL_AD.pattern},\s+(?:an?\s+)?([^,.;]*?)(?=\s+(?:with|wearing|in|who|whose|of|from|holding|carrying)\b|[,.;]|$)", tarif)
    is_ = m and re.search(rf"\b(?:{_INSANLAR}|{_MESLEK}|{_KENDI_ISI})$", m[1], re.I)
    return is_[0].lower() if is_ else ""


def _artikelli(giysi: str) -> str:
    return giysi if giysi[-1] == "s" or re.search(r"armou?r$", giysi) else f"{'an' if giysi[0] in 'aeiou' else 'a'} {giysi}"


# Saçın koyuluğu: siyah ile koyu kahverengi yağmurlu gecede ayırt edilmez, ak ile kızıl edilir
_SAC_TONU = (r"\b(?:white|gr[ae]y|silver|salt-and-pepper)", r"\b(?:black|brown|dark|chestnut|brunette)\b", r"\b(?:red|ginger|auburn|copper|orange)\b", r"\b(?:blond|blonde|golden|fair)\b")


def _sacin_sahibi(bas: str, ozel: str, ikinci: str, ust: str, onun: str) -> list[tuple[str, str | int, bool]]:
    """Aynı cinsten iki kişinin yüzleri yer değiştirmiş mi? Kaptan büyükanneyi sırtında taşırken lacivert paltonun içinde büyükannenin başı vardı; "Is the woman in
    the navy coat wearing a purple cardigan?" bunu görmez. "Does the woman in the navy coat have white hair?" o kareye 0,32 ve 0,03, yirmi dört doğru kareye en az 0,89 verdi."""
    kisiler = [(adindan_cinsi(t), giysi, _TARANMIS.sub("", _gorunum(t).get("sac", ""))) for t, giysi in ((_tarifi(bas), ust), (ikinci, onun))]
    ton = [{i for i, r in enumerate(_SAC_TONU) if re.search(r, sac, re.I)} for _, _, sac in kisiler]
    erkek = [c in ("man", "boy") for c, _, _ in kisiler]
    if not all(c for c, _, _ in kisiler) or erkek[0] != erkek[1] or not all(ton) or ton[0] & ton[1] or {m[0].lower() for m in _GORUNMEZ.finditer(ozel)} - {"blanket", "towel"}:
        return []
    return [("ters", KIL.format(f"{kim} in the {giysi}", kisiler[1 - i][2]), False) for i, (kim, giysi, _) in enumerate(kisiler)]


# Kızın örgüsü demir kapıyı iten oğlanın omzuna da çizildi: "Does the boy have braided hair?" o iki
# kareye 0,96 ve 0,97, saçı kendisinin olan yedi kareye en çok 0,09 verdi (31 Aralık)
_ORGULU = re.compile(r"\b(?:braid(?:s|ed)?|plait(?:s|ed)?|pigtails?|cornrows|dreadlocks)\b", re.I)


def _gecen_orgu(bas: str, ozel: str, ikinci: str) -> list[tuple[str, str | int, bool]]:
    """Örgülü saç, saçı örgüsüz öteki kişiye de geçmiş mi? Yalnız adı ayrı söylenen iki kişide sorulur, sırtı dönükken sorulmaz."""
    tarifler = (_tarifi(bas), ikinci)
    adlar, orgulu = [adindan_cinsi(t) for t in tarifler], [bool(_ORGULU.search(t)) for t in tarifler]
    if not all(adlar) or adlar[0] == adlar[1] or orgulu[0] == orgulu[1] or _ORGULU.search(ozel) or k._kadraj_no(ozel, bas) == 0:
        return []
    return [("ters", KIL.format(adlar[orgulu.index(False)], "braided hair"), False)]


def _ters_sorulari(bas: str, ozel: str, ikinci: str) -> list[tuple[str, str | int, bool]]:
    """İkinci kişinin eldiveni ya da şapkası kahramana geçmiş mi? Bekçinin beyaz eldiveni dört karede kadının eline de çizildi: "Is the woman wearing white
    gloves?" onlara en çok 0,16, eldivensiz kadına en az 0,83 doğru dedi; eldiven ve şapka yalnız cinsi ayrı iki kişide sorulur."""
    biz, o = _cinsi(bas), _cinsi(ikinci)
    # Müfettişin kahverengi ceketi balıkçıya da çizildi. "Is the man in the blue apron wearing a brown suit?" ceketli üç kareye 0,06-0,11, beş filmin doğru
    # yirmi sekiz karesine 0,96-1,00 verdi; "Is the seller wearing ..." kusurluya 0,32. Tersi önlüğü alan müfettişe 0,03-0,09, doğru otuz iki kareye en az 0,87
    ust, onun = (_ARTIKEL.sub("", _sade(x)) if (x := _gorunum(t).get("ust")) else "" for t in (_tarifi(bas), ikinci))
    s = []
    if ust and onun and not {*ust.split()} & {*onun.split()} and "ust" not in _giydirilen(_tarifi(bas), ozel) | _giydirilen(ikinci, ozel):
        # Koyu kahverengi paltosunun altında beyaz gömleği olan adama "wearing a light blue shirt?" sorulunca doğru kare elendi (cy4ya4ut, 1 Ocak): kendi tarifinde de gömlek varsa sorulmaz
        s = [("ters", TERS.format(f"{kim} in the {kendi}", _artikelli(oteki)), False) for kim, kendi, oteki, tarifi in ((adindan_cinsi(bas), ust, onun, _tarifi(bas)), (adindan_cinsi(ikinci), onun, ust, ikinci))
             if kim and not re.search(rf"\b{oteki.split()[-1]}\b", tarifi, re.I) and not _degisir(oteki, "ust", ozel) and not re.search(rf"\b(?:wear\w*|in|inside|into|under|beneath|shar\w+)\s+(?:his|her|its|their|"
                                                            rf"the)\s+(?:[\w'’-]+\s+){{0,3}}?{oteki.split()[-1]}\b", ozel, re.I)]
    s += _sacin_sahibi(bas, ozel, ikinci, ust, onun) if s else []
    s += _gecen_orgu(bas, ozel, ikinci)
    if not biz or not o or (biz in ("man", "boy")) == (o in ("man", "boy")):
        return s
    return s + [("ters", TERS.format(biz, x if ad.endswith("s") else f"a {x}"), False) for x, ad in ((m[1].lower(), m[2].lower()) for m in _TAKTIGI.finditer(ikinci))
            if not re.search(rf"\b{ad}\b", _tarifi(bas), re.I) and not re.search(
                rf"\b(?:giv(?:es|ing)|hand(?:s|ing) (?:over|her|him|the)|put(?:s|ting)|plac(?:es|ing)|wrap(?:s|ping)|drap(?:es|ing)|pull(?:s|ing)|tak(?:es|ing)|lend(?:s|ing)|"
                rf"slip(?:s|ping)|wear(?:s|ing)|set(?:s|ting)|lay(?:s|ing)|tie(?:s|d)|tries)\b[^.;]*\b{ad}\b", ozel, re.I)][:2]


# Yerin tek olması gereken büyük eşyası; kapı, pencere, ağaç, masa bir yerde birden çok olabilir
_BIRICIK = set("clock statue fountain fireplace stove altar throne piano tomb well tower lighthouse jukebox telescope portal".split())


def _iki_sorulari(bas: str, ozel: str) -> list[tuple[str, str | int, bool]]:
    """Solda ya da sağda duran büyük saat karede ikilenmiş mi? İki saatli beş karenin dördü 0,12-0,32 (biri 0,56), tek saatli ya da tek kuleli
    on dokuz kare 0,47-0,91 aldı."""
    s = []
    for yan in k._yan_adlari(bas):
        ad = k._yan_ozu(yan)
        if ad in _BIRICIK and not re.search(rf"\b(?:{ad}s|(?:another|other|second|twin|two|old|new)\s+(?:[\w-]+\s+)?{ad}\s+(?:beside|next to|and)\b)", f"{bas} {ozel}", re.I) and not _YANSIMA.search(f"{bas} {ozel}"):
            adi = re.search(rf"((?:[a-z]+\s+)?){ad}\b", re.sub(r"^(?:the|an?)\s+", "", yan.lower()))
            s.append(("iki", CIFT.format(f"{adi[1] if adi else ''}{ad}s"), False))
    return s


_ART = re.compile(r"^(?:an?\s+|(?=[a-z]))", re.I)
_ARTIKEL = re.compile(r"^(?:an?|the|his|her|one)\s+", re.I)


# "Two blond pigtails" yazan kızın saçı hiç sorulmuyordu. Örgüyü soran cümle doğru kareye 0,25'e kadar iniyor; "Does the girl have black hair?" örgülü,
# at kuyruklu ve topuzlu dört kişinin yirmi doğru karesine 0,57-0,99, yanlış renk en çok 0,38. "Silver-streaked black" gibi karışık renk 0,20'ye iniyor, sorulmaz.
_ORGU_RENGI = re.compile(rf"\b(?:with|has|have|and|in|,)\s+(?:(?:her|his|an?|two|three|long|short|thick|thin|neat|messy|loose|tight|tiny|small|little|low|high|single)\s+)*"
                         rf"({_SAC_RENGI})\s+(?:(?:french|braided|curly|wavy|side|low|high|tight|loose|messy)\s+)*(?:{_SAC})s?\b(?!-|\s+(?:of|on a|in (?:his|her|one) hands?)\b)", re.I)


def _gorunum(tarif: str) -> dict[str, str]:
    """Tarifte yazan saç, sakal, üst giysi ve başlık, her birinden ilki; kazağın üstüne mont giyildiyse görünen monttur."""
    s, tarif = {}, _SAC_UCU.sub(r"\1", tarif)
    tarif = re.sub(rf"\b((?:{_RENK})\s+hair)\s+(?:plastered|clinging|sticking)\b[^,;.]*", r"\1", tarif, flags=re.I)      # rengi yazmayan "wet hair" sorulmaz
    # "a striped red and white shirt": bölününce gömlek yalnız beyaz sorulur, doğru kare elenirdi; iki renkli giyside renk sorulmaz
    tarif = re.sub(rf"\b(?:(striped|checkered|plaid) )?(?:{_RENK})(?:, (?:{_RENK}))*,? and (?:{_RENK})(?= (?:[\w-]+ ){{0,3}}?(?:{_UST}|{_BASTA})\b)", lambda m: m[1] or "", tarif, flags=re.I)
    for x in _TARIF_BOL.split(tarif):
        if m := _GORUNUM.fullmatch(x.strip()):
            tur = ("sac" if re.fullmatch("hair|curls|dreadlocks|afro", m[3], re.I) else "sakal") if m[3] else "ust" if m[4] else "bas"
            if tur not in s or tur == "ust" and _DIS.search(m[4]) and not _DIS.search(s[tur]):
                iyelik = m[3] and re.match(r"(?:his|her|its)\b", m[1] or "", re.I)          # "Does the woman have her auburn hair?"
                s[tur] = (("a " if tur == "sakal" and m[3].lower() != "stubble" else "") if iyelik else m[1] or ("" if m[3] or m[2][-1] in "sS" or re.search("armou?r$", m[2], re.I) else "an " if m[2][0] in "aeioAEIO" else "a ")).lower() + m[2].lower()
    return s


def _sade(giysi: str) -> str:
    """"a heavy navy blue wool uniform jacket" → "a navy blue jacket": kumaşı ve kesimi soran cümle doğru cekete de hayır dedi (0,29)."""
    *sozler, ad = giysi.split()
    ilk = sozler[:1] if sozler and _ARTIKEL.match(giysi) else []
    ad = f"trench {ad}" if sozler[-1:] == ["trench"] else ad
    s = [x for x in sozler[len(ilk):] if _RENKLI.match(x)]
    return " ".join([*(["an" if (s + [ad])[0][0] in "aeiou" else "a"] if ilk and ilk[0] in ("a", "an") else ilk), *s, ad])


# Sahnede adı geçen giysi, saç ve sakal hiç sorulmuyordu: "his coat trails behind him", "jacket snaps in the wind", "moustache trembling" değişen bir şey anlatmaz.
# Kırk üç gerçek filmde böyle otuz sahne vardı, giysinin en çok göründüğü sahneler. Yalnız çıkan, düşen, elde tutulan, başkasına verilen giysi sorulmaz.
_GIYSI_ALIR = (r"\b(?:tak(?:es?|ing)|took|remov\w*|shed\w*|strip\w*|peel\w*|pull\w*|tug\w*|slip\w*|slid\w*|shrug\w*|throw\w*|threw|toss\w*|fling\w*|flung|drop(?:s|ped|ping)?|los(?:es?|ing|t)|knock\w*|tips?|"
               r"tipping|lift\w*|rais\w*|hands?|handed|handing|giv\w+|gave|offer\w*|lend\w*|borrow\w*|wrap\w*|drap\w*|cover\w*|wip\w+|dr(?:y|ies|ying)|put(?:s|ting)?|chang\w*|swap\w*|tear\w*|tore|"
               r"rip\w*|burn\w*|hold\w*|held|clutch\w*|grab\w*|grip\w*|carr\w+|hang\w*|hid(?:es?|ing)|open\w*|unbutton\w*|unzip\w*|fold\w*|wav\w+)(?: on| off| up| open| out of)?"
               r"(?:\s+(?!(?:against|from|into|onto|at|near|under|beneath|across|in|inside|on|to|towards?|of|beside|behind|below|above)\b)[\w'’-]+){0,6}?\s+"
               r"|\b(?:without|missing|another|new|empty|spare|torn|burnt|folded|discarded)\s+(?:[\w-]+\s+){0,2}")
_GIYSI_GIDER = (r"\s+(?:\w+\s+){0,2}?(?:falls?|falling|fell|fl(?:y|ies|ying|ew)|slip\w*|slid\w*|jump\w*|tumbl\w*|roll\w*|drop(?:s|ped|ping)?|hang\w*|l(?:ies|ying|ay)|land\w*|com(?:es|ing) off|blow\w* (?:off|away)|gone|"
                r"cover\w*|burn\w*|tear\w*|torn|rip\w*|over (?:his|her|its|their|the) (?:head|face|eyes?|child|girl|boy)|in (?:his|her|its|their|both) hands?)\b")
_KIL_DEGISIR = re.compile(r"\b(?:cut\w*|shav\w*|trim\w*|dye\w*|foam|lather\w*|cover\w*|hid(?:es?|ing|den)|wrap\w*|towel|hood|helmet|fake|wig|remov\w*|peel\w*|burn\w*|turn(?:s|ed|ing)? (?:white|gr[ae]y))\b", re.I)


def _degisir(x: str, tur: str, ozel: str) -> bool:
    """Tarifteki giysi, saç ya da sakal bu sahnede değişiyor mu? Söz, adının geçtiği yan cümlede aranır."""
    ad = re.escape(x.split()[-1])
    kalip = rf"\b{ad}\b" if tur in ("sac", "sakal") else rf"(?:{_GIYSI_ALIR}){ad}\b|\b{ad}\b{_GIYSI_GIDER}"
    return any(re.search(kalip, yan, re.I) and (tur not in ("sac", "sakal") or _KIL_DEGISIR.search(yan)) for yan in re.split(r"[,;.]|\b(?:while|as|then)\b", ozel))


_GIYDIRIR = re.compile(r"\b(?:wrap|drap|put|plac|lay|throw|slip|pull|tuck|set|button)\w*\s+(?:[\w'’-]+\s+){0,7}?(?:around|over|on|onto|about|across)\s+(?:the\s+|his\s+|her\s+|him\b|them\b)", re.I)


def _giydirilen(oteki: str, ozel: str) -> set[str]:
    """Öteki kişi montunu ya da şapkasını çıkarıp bu kişiye giydiriyorsa altında kalıp görünmeyecek olanlar: çocuğun kazağı montun, saçı şapkanın altında kalır."""
    g = _gorunum(oteki) if oteki and _GIYDIRIR.search(ozel) else {}
    return {altta for tur, altta in (("ust", "ust"), ("bas", "sac")) if tur in g and _degisir(g[tur], tur, ozel)}


def _gorunum_sorulari(tarif: str, kim: str, ozel: str = "", arkadan: bool = False, genis: bool = False, altta: set[str] | frozenset = frozenset()) -> list[tuple[str, str | int, bool]]:
    """Kişinin saçı, sakalı, giysisi ve başlığı tarifteki gibi mi. Hayvanda ve robotta yalnız giydiği, şapkalıda saçı sorulmaz."""
    orten = {m[0].lower() for m in _GORUNMEZ.finditer(ozel)}
    if k.COGUL.match(tarif) or orten - {"helmet", "visor", "mask"}:
        return []
    tarif = k.yenisini_giyer(tarif, "", ozel)            # kask takanın "red cap"i aranmaz
    ak, tarif = _SAC_AKI.search(tarif), _SAC_AKI.sub("hair", tarif)
    g, insan, hayvan = _gorunum(tarif), _insan(tarif), _tur(tarif)
    if any(m["kim"].lower() == k._ad(tarif) and re.search(rf"\b(?:{k._MONT_ADI}|robe|blanket)\b", m["liste"], re.I) for m in filter(None, map(_GIYDIRILEN_CUMLE.match, k._cumleler(ozel)))):
        g.pop("ust", None)          # üstüne giydiği yağmurluk altındakini örter
    if orten:       # maske ve miğfer yalnız başı örter: dalgıcın giysisi "bubbles rise from his mask" yazan sahnede hiç sorulmuyordu
        g = {tur: x for tur, x in g.items() if tur == "ust"}
    if "sac" in g:
        g["sac"] = _TARANMIS.sub("", g["sac"])
    elif m := _ORGU_RENGI.search(tarif):
        g["sac"] = f"{m[1].lower()} hair"
    if arkadan:
        g = {tur: x for tur, x in g.items() if tur in ("sac", "ust")}
    if genis:       # geniş planda kahraman küçüktür: sakal, saç ve gözlük seçilmez
        g = {tur: x for tur, x in g.items() if tur == "ust"}
    if re.search(r"(?:hat|cap|beanie|beret|turban|helmet|headscarf)$", g.get("bas", "")):
        g.pop("sac", None)
    # Kazınmış başlı boksöre at kuyruğu çizildi, soran yoktu: at kuyruklu iki kareye 0,01 ve 0,15, doğru on dört kareye en az 0,93 verdi. "Bald" ölçülünce
    # tepesi açık doğru kare 0,60'ta kaldı, örgü sorusu doğru karelere 0,19 verdi: ikisi sorulmaz.
    elif insan and not genis and "sac" not in g and (m := k._KEL.search(tarif)) and "shave" in m[0].lower() and not re.search(
            r"\b(?:hat|cap|beanie|beret|turban|helmet|hood(?:ed)?|headscarf|towel|wig)\b", ozel, re.I):
        g["sac"] = "a shaved head"
    cikan = k.cikardigi(tarif, "", ozel)            # "She wraps the fox in her raincoat": yağmurluk artık üstünde aranmaz
    akli = f" streaked with {'white' if 'white' in ak[0].lower() else 'gray'}" if ak and g.get("sac", "").endswith("hair") else ""
    return [("gorunum", KIL.format(kim, x + akli * (tur == "sac")) if tur in ("sac", "sakal") else GIYSILI.format(kim, _sade(x)), True) for tur, x in g.items()
            if (insan or hayvan and tur in ("ust", "bas")) and tur not in altta and not _degisir(x, tur, ozel)
            and not any(re.search(rf"\b{y}\b", x, re.I) for y in cikan)]


# "In his late 20s" yazan dağcı ak sakallı ve kırk yaşında çizildi, bütün sahnelere öyle geçti (25 Aralık). On üç karede doğru yaşta 0,78-0,97,
# yanlış yaşta 0,27-0,56. Otuzlu ve kırklı yaşlarda aradaki yaş ayırt edilemiyor ama elliyi geçmiş görünen ayrılıyor: 31 karede yaşında görünene
# 0,02-0,71, ellisini geçmiş görünene 0,78-0,95 (28 Aralık).
YAS = "Does the person in this image look {} years old?"
_ONLUK = {"twent": 20, "thirt": 30, "fort": 40, "fift": 50, "sixt": 60, "sevent": 70, "eight": 80, "ninet": 90}
_YAZILI_YAS = re.compile(
    rf"\bin (?:his|her|their) (?:(?:early|mid|late)[- ])?(?:(\d0)s\b|({'|'.join(_ONLUK)})ies\b|(teens)\b)|"
    rf"^(?:(?-i:[A-ZÇĞİÖŞÜ][\w'’-]*(?: [A-ZÇĞİÖŞÜ][\w'’-]*){{0,2}}), )?(?:an?|the) (?:[\w-]+ ){{0,2}}?(?:(\d\d)|({'|'.join(_ONLUK)})y(?:-\w+)?|(\w+teen))[- ]years?[- ]old\b|(?<![\d-])(\d\d) years old\b|\baged? (\d\d)\b|^[^,]*, (\d\d)(?=,|$)|"
    # "the grandmother, a woman of seventy with a wrinkled face": yaşı isimden sonra yazılan ninenin genç çizildiği hiç sorulmuyordu (21.00 provası, 31 Aralık)
    rf"^(?:[^,.]*, )?(?:an?|the) (?:[\w-]+ ){{1,4}}?of (?:(\d\d)|({'|'.join(_ONLUK)})y(?:-\w+)?)(?=[,.]| (?:with|in|wearing|who)\b|$)", re.I)


def _yas_sorulari(kahraman: str) -> list[tuple[str, str | int, bool]]:
    """Yazan yaş sıfattan önce gelir: "a man in his 40s with his teenage son" genç değildir. Sıfat yalnız kahramanın kendi adında aranır:
    "a boy in an old man's coat" yaşlı değildir."""
    if _insan(kahraman) != 1:
        return []
    if m := _YAZILI_YAS.search(kahraman):
        y = next(x for x in m.groups() if x).lower()
        yas = _ONLUK.get(y) or (int(y) if y.isdigit() else 17)
        if 30 <= yas < 50:
            return [] if k._YIPRANMIS.search((k._cumleler(kahraman) or [""])[0]) else [("orta", YAS.format("older than 50"), False)]
        genc, yasli = 13 <= yas < 30, yas >= 60
    else:
        # "the younger brother, a teenage boy, pale face": virgülden sonraki ikinci adı da odur
        ikinci_ad = re.match(r"[^,]*,\s+(an?\s+[^,]*?)(?=,|\.|\s+(?:with|in|wearing|holding|of)\b|$)", kahraman, re.I)
        ad = {x for o in (k._ad_obegi(kahraman), ikinci_ad[1] if ikinci_ad else "") if not re.search(r"['’]s?\b", o) for x in re.findall(r"[\w-]+", o.lower())}
        cocuk = ad & {"boy", "girl", "child", "kid", "toddler"}
        genc, yasli = bool(ad & {"teen", "teenage", "teenaged", "teenager"} or "young" in ad and not cocuk), bool(ad & {"old", "elderly"} and not cocuk)
    return [("yas", YAS.format("younger than 35" if genc else "older than 50"), True)] if genc != yasli else []


# Kadın doktor ana görselde erkek çizildi, ilk sahneye öyle geçti, sonrakilerde kadın oldu; soran yoktu. Karşı cins sorulur: "a man" sekiz erkeğe ve bir
# oğlana 0,82-0,96, dört kadına ve bir kıza en çok 0,04; "a woman" kadınlara 0,68-0,92, erkeklere en çok 0,03 (28 Aralık). "Look like a man" 0,13'e çıktı.
# On filmin tek kişilik kırk sekiz karesinde yanlış alarm yok (en az 0,81 doğru).
CINS = "Is this person a {}?"


def _cins_sorusu(tarif: str) -> list[tuple[str, str | int, bool]]:
    return [("cins", CINS.format("woman" if c in ("man", "boy") else "man"), False)] if _insan(tarif) == 1 and (c := _cinsi(tarif)) else []


# Üç kişilik karede kadın kaptan erkek yüzüyle çizildi, soran yoktu: cins yalnız tek kişilik karede soruluyordu
KISI_CINSI = "Is the person in the {} a {}?"
# Çocuğun yetişkin çizildiği yalnız ana görselde soruluyordu; iki ve üç kişilik karede de sorulur. Sekiz filmin yirmi kişisinde (31 Aralık): çocuklar 0,00, yetişkinler
# en az 0,92. "an old person": yaşlılar en az 0,71 (altmışındaki fırıncı kadın), ötekiler en çok 0,01. "over sixty years old" kırk yaşındakine 0,13'e çıktı, sorulmadı.
KISI_YETISKIN = "Is the person in the {} an adult?"
KISI_YASLI = "Is the person in the {} an old person?"


def _herkesin_cinsi(ozel: str, *kisiler: str) -> list[tuple[str, str | int, bool]]:
    """İki ya da üç karakterli karede her insanın cinsi, üst giysisiyle anılarak. Yirmi filmin 64 karesinde 101 kişi ölçüldü: yüzü erkeğe benzeyen postacı kadın 0,28,
    kusurlu üç kaptan 0,20-0,53, doğrular 0,64-1,00 aldı. Giysisi yazmayan, ötekiyle aynı renkte giyinen ve montunu veren sorulmaz."""
    insanlar = [t for t in kisiler if t and _insan(t) == 1]
    ust = [_ARTIKEL.sub("", _sade(x)) if (x := _gorunum(t).get("ust")) else "" for t in insanlar]
    if {m[0].lower() for m in _GORUNMEZ.finditer(ozel)} - {"blanket", "towel"}:
        return []
    renk = [{*x.split()[:-1]} - {"dark", "light", "bright", "pale", "deep"} or {x} for x in ust]
    ayri = [x and not any(i != j and r & y for j, y in enumerate(renk)) and not _degisir(x, "ust", ozel) for i, (x, r) in enumerate(zip(ust, renk))]
    return ([("cins", KISI_CINSI.format(x, "woman" if c in ("man", "boy") else "man"), False) for x, a, c in zip(ust, ayri, map(adindan_cinsi, insanlar)) if a and c]
            + [("cocuk", KISI_YETISKIN.format(x), False) for x, a, t in zip(ust, ayri, insanlar) if a and k.cocuk_mu(t)]
            + [("yas", KISI_YASLI.format(x), True) if y[0][0] == "yas" else ("orta", KISI_YASLI.format(x), False) for x, a, t in zip(ust, ayri, insanlar)
               if a and (y := _yas_sorulari(t)) and "older than 50" in y[0][1]])


# On bir yaşındaki gazeteci çocuk ana görselde yetişkin çizildi, soran yoktu. "Is this person an adult?" yetişkin çizilen beş çocuğa 0,77-0,95, yaşında
# görünen on yedi kareye en çok 0,29 verdi (28 Aralık). Caddede arkadan geçenler cevabı değiştirmedi: ana görselde kalabalıkta da sorulur.
YETISKIN = "Is this person an adult?"


def _cocuk_sorusu(tarif: str) -> list[tuple[str, str | int, bool]]:
    return [("cocuk", YETISKIN, False)] if _insan(tarif) == 1 and k.cocuk_mu(tarif) else []


# Portre bütün yana dönük sahnelere referanstır: sihirbazın başındaki tüyler yakın plana da geçti (28 Aralık). Tüylü üç portre 0,93'ten, kafasının arkasından
# kara bir uç çıkan 0,41 evet aldı, temiz yedi portre en çok 0,01.
PORTRE_BASI = "Does this person have feathers, fur or horns on the head?"


def yan_portre_sorulari(bas: str) -> list[tuple[str, str | int, bool]]:
    """Yana dönük sahnelerin portresine ana görselin sorularından başka sorulan."""
    tarif = _tarifi(bas)
    return [("bas", PORTRE_BASI, False)] if _insan(tarif) == 1 and not re.search(r"\b(?:feather\w*|plume\w*|fur(?:ry)?|horn(?:s|ed)?|antlers?|headdress|masked|mask|costume|ears)\b", tarif, re.I) else []


def _tek_gozlu(bas: str) -> bool:
    kahraman = next(iter(k._cumleler(bas)), "")
    return bool(k._makine(k.ANATOMI, bas) != k.ANATOMI and k.TEK_GOZ.search(kahraman) and len(re.findall(r"\beyes?\b", bas, re.I)) == 1)


# Sudan sıçrayan sazanın insan bacağı ve eli vardı, denetçi geçirdi (28 Aralık): o kareye 0,39 evet, on bir doğru kareye en çok 0,01.
UZUV = "Does the {} have human arms or legs?"


# İşini gagasıyla yapması istenen kuşun göğsünden çıkan kol (28 Aralık): kollu on bir karenin dokuzuna 0,84-0,95, kolsuz on üç kareye en çok 0,30 verdi.
KUS_KOLU = "Is the {} reaching forward with a limb?"
# Uzatılan yiyeceği insan gibi tutan kedi (28 Aralık): yiyeceği patisiyle tutan on yedi kareye 0,68-0,97, tutmayan dört kareye en çok 0,08 verdi.
PATI = "Is the {} holding something with its front paws?"


# Pantolonu tarifte yazan göçebe montunun altında çıplak bacakla çizildi (29 Aralık): on dokuz karesi 0,03-0,67, on iki filmin pantolonlu yetmiş üç
# karesi 0,79-1,00 aldı; yalnız su basmış yerde sürünen adamın düzgün karesi 0,18 aldı, bacağı suda olana sorulmaz.
BACAK = "Does the {} have bare legs?"
_UZUN = r"(?:trousers|jeans|(?<!\bhe )(?<!\bshe )pants|leggings|overalls|coveralls|jumpsuit)"
_UZUN_ALT = re.compile(rf"\b{_UZUN}\b", re.I)
# "Sleeves rolled up", "a torn left pocket", "takes off his hat" bacağı açmaz
_ACIK_BACAK = re.compile(rf"\b(?:barefoot|bare[- ](?:feet|foot|legs?|legged|knees?)|shorts|(?:torn|ripped|shredded|rolled|cropped|knee-length|short)(?:[- ]up)?,?\s+(?:[\w-]+\s+){{0,3}}?{_UZUN}|"
                         rf"{_UZUN}\s+(?:[\w-]+\s+){{0,3}}?(?:torn|ripped|rolled|cropped|cut|hiked)|(?:rolls?|rolling|hikes?|hiking|pulls?|pulling)\s+(?:up\s+)?(?:his|her|the)\s+(?:[\w-]+\s+){{0,2}}?{_UZUN}|"
                         r"(?:takes?|taking|pulls?|pulling|kicks?|kicking)\s+off\s+(?:his|her|the|both)\s+(?:[\w-]+\s+){0,2}?(?:trousers|boots?|shoes?|socks)|(?:knee|ankle|shin|calf)-deep|"
                         r"wad(?:es?|ing)|flooded|crawl\w*|sw[iu]m\w*|bath\w*|undress\w*|chang\w+\s+into|bandag\w*|prosthetic|naked)\b", re.I)


def _bacak_sorusu(bas: str, ozel: str = "", ikinci: str = "") -> list[tuple[str, str | int, bool]]:
    tarif = _tarifi(bas)
    kim = "" if ikinci and _insan(ikinci) else _anilan(bas)
    return [("bacak", BACAK.format(kim), False)] if kim and _UZUN_ALT.search(tarif) and not _ACIK_BACAK.search(f"{tarif} {ozel}") and not k.GIZLI_ALT.search(ozel) else []


# Başsız gövde (30 Aralık): başı silinen on dört karenin hepsi en çok 0,47, insanlı sağlam karelerin hepsi en az 0,68 aldı (en düşükler kenardan kesilen kalabalık).
BASSIZ = "Does every person in this image have a head?"
# Başı işi gereği görünmeyen kişi başsız sayılmasın: her deneme geri çevrilir, süre boşa giderdi
_BASI_GIZLI = re.compile(r"\b(?:headless|umbrellas?|parasols?|underwater|submerg\w*|div(?:es?|ing)|plung\w*|upside|(?:lean|bend|climb|crawl|reach|peer|look|duck|squeez)\w*\s+(?:\w+\s+){0,2}?(?:into|inside|under|beneath|through)|"
                         r"(?:puts?|sticks?|pokes?|lowers?|buries|dips?)\s+(?:his|her|their|the)\s+(?:head|face))\b", re.I)


# Sönük anlatılan fener (otonom_netlik.sonuk_lamba). alz5c0g9'da yanan iki karede "evet" 0,95 ve 0,96, sönük çizilen sekizinde en çok 0,38.
LAMBA = "Is the {} in this image lit?"
_SONUK_LAMBA = re.compile(r"\bdark, unlit (?:[\w-]+,?\s+){0,4}?(lantern|lamp)\b[^.;]*? no flame\b", re.I)


def lamba_sorusu(metin: str) -> list[tuple[str, str | int, bool]]:
    return [("sonuk", LAMBA.format(m[1].lower()), False)] if (m := _SONUK_LAMBA.search(metin)) else []


# Eski kasabanın çeşmesindeki taş başlık üç ayaklı bir film kamerasına döndü (31 Aralık, macera provası): "evet" o karede 0,73-0,80, aletsiz karelerde en çok
# 0,41 (fırtınada duran gemi direği), ötekilerde 0,03.
CEKIM_ALETI = "Is there filming equipment, such as a camera on a tripod, a light stand or a boom microphone, in this image?"
# Filmin kendisi kamerayı, sahneyi, stüdyoyu anlatıyorsa o aletler yerindedir. "Static camera" ile "toward the camera" çekimin sözüdür
_CEKIM_KONUSU = re.compile(r"\b(?:camera(?:man|men|woman|s)|(?:an?|his|her|their|old|vintage|film|movie|video|news|security|the)\s+(?:(?!static|handheld|moving|locked|fixed|steady|slow)[\w-]+\s+){0,2}?camera"
                           r"(?=\s+(?:in|on|around|from|hangs|lies|sits|flash\w*|bag|strap|shop|falls|slips|clicks)\b|[,.;]\s+(?:a|an|his|her|the)\b)|(?:his|her|their|old|vintage)\s+camera|"
                           r"photograph(?:er|ers|ing)|photo\s+(?:shoot|studio)|film(?:ing|\s+(?:crew|set|director|studio))|movie\s+set|studio|tripods?|telescopes?|theodolite|surveyors?|"
                           r"micro(?:phone|phones|scope)|reporters?|journalists?|television|tv|broadcast\w*|stage|theat(?:er|re)|concert|easels?|spotlights?|floodlights?|podium|orchestra|singer|music\s+stand)\b", re.I)


def cekim_sorusu(metin: str) -> list[tuple[str, str | int, bool]]:
    """Karede film ekipmanı var mı? metin: sahnenin görünüm sözü dışındaki bütün metni."""
    return [] if _CEKIM_KONUSU.search(metin) else [("iki", CEKIM_ALETI, False)]


def _bassiz_sorusu(ozel: str) -> list[tuple[str, str | int, bool]]:
    return [] if _BASI_GIZLI.search(ozel) or _GORUNMEZ.search(ozel) else [("bassiz", BASSIZ, True)]


# İki büyüğün elden ele verdiği eşya aralarındaki çocuğun yüzü hizasındadır: gemi maketi yedi çizimin beşinde oğlanın gözlerini ya da bütün yüzünü örttü, yerini
# anlatan beş söz de tutmadı (31 Aralık, 21:00 provası). "evet" örtülen beş karede 0,35-0,87, yüzü görünen 27 karede en çok 0,13.
ORTULEN_YUZ = "Is the face of the {} hidden behind an object?"
_YUZUNU_ORTER = re.compile(r"\b(?:hid(?:es?|ing|den)|peek\w*|peer\w*|behind|cover\w*|mask\w*|veil\w*|visor|helmet|binoculars|spyglass|telescope|magnifying|camera\s+to|mirror|umbrella|drink\w*|sip\w*|gulp\w*|blow\w*|bit(?:es?|ing)|"
                           r"eat\w*|smell\w*|sniff\w*|kiss\w*|hug\w*|embrac\w*|read\w*|sleep\w*|asleep|bow(?:s|ing)|under(?:neath)?|inside|back\s+to|turn\w*\s+away|to\s+(?:(?:his|her|its|their|the)\s+)?(?:[\w-]+['’]s\s+)?"
                           r"(?:eyes?|lips|mouth|nose|face|cheeks?|forehead|ears?|head)|(?:over|against|into|on|onto)\s+(?:his|her)\s+(?:head|face|eyes))\b", re.I)


def _ortulen_yuz(bas: str, ozel: str, kisiler, nesne: str) -> list[tuple[str, str | int, bool]]:
    """Başkasıyla aynı karedeki çocuğun yüzü olaydaki eşyanın arkasında mı kalmış? Aynı adla anılan iki çocukta hangisi olduğu belli değildir."""
    olay = " ".join(k.olaylar(ozel))
    if not nesne or not k._gecer(nesne, olay) or k._kadraj_no(ozel, bas) in (0, k.AYRINTI) or _YUZUNU_ORTER.search(olay) or sum(_insan(x) == 1 for x in kisiler if x) < 2:
        return []
    adlar = [m[0].lower() for x in kisiler if x and k.cocuk_mu(x) and (m := re.search(r"\b(?:boy|girl)\b", (k._cumleler(x) or [""])[0], re.I))]
    return [("bas", ORTULEN_YUZ.format(ad), False) for ad in dict.fromkeys(adlar) if adlar.count(ad) == 1]


# Dedenin kucağına aldığı çocuk keçinin sırtında oturur ya da keçiyle birleşir çizildi (15:00 videosu, 31 Aralık): yanlış karelerde 0,63-0,81, doğrularda 0,00. "Can you see both legs of the boy?"
# ata binen çocukta da düşük çıkar, sorulmaz.
KUCAKTAKI = "Is the {} sitting on the {}?"
_BINIYOR = re.compile(rf"\b(?:on|onto|atop|astride|across|to)\s+(?:(?:the|his|her|its)\s+)?(?:[\w-]+\s+){{0,2}}?(?:{_BUYUK_HAYVAN}|back|saddle|withers)\b|\b(?:rid(?:es?|ing|den)|rode|mount\w*|saddle\w*|astride|piggyback)\b", re.I)


def _kucaktaki(ozel: str, *kisiler: str) -> list[tuple[str, str | int, bool]]:
    """Kucağa kaldırılan çocuk yanlarında duran hayvanın sırtında mı çizilmiş? Hayvana bindirilene sorulmaz."""
    olay = " ".join(k.olaylar(ozel))
    hayvan = re.search(rf"\b(?:{_BUYUK_HAYVAN})\b", olay, re.I)
    cocuklar = [c for x in kisiler if x and _insan(x) == 1 and (c := _cinsi(x)) in ("boy", "girl")]
    return [("bas", KUCAKTAKI.format(cocuklar[0], hayvan[0].lower()), False)] if hayvan and len(cocuklar) == 1 and _KUCAGA_KALKAN.search(olay) and not _BINIYOR.search(olay) else []


# Küçük yüz yakından çizilirken paltonun yaka ucu adamın dudakları arasında bir çöpe döndü (keçi filminin son sahnesi, 31 Aralık): 0,68. Sağlam 40 karede en çok 0,32 (pusulasını yüzüne yakın tutup koşan adam), ötekiler en çok 0,15.
# "Is something sticking out of the mouth of a person?" doğru karelere 0,50'ye kadar verdi, sorulmaz.
AGIZDAKI = "Is the {} holding something between {} lips?"
_AGZINDA = re.compile(r"\b(?:mouth\w*|lips?|teeth|tooth|tongue|pipes?|cigar\w*|smok\w*|whistl\w*|flutes?|trumpet\w*|bugle|horns?|harmonica|saxophone|clarinet|oboe|recorder|kazoo|bagpipes?|blow\w*|bit(?:es?|ing|ten)|chew\w*|"
                      r"eat\w*|ate|feed\w*|fed|drink\w*|sip\w*|gulp\w*|swallow\w*|tast\w*|lick\w*|kiss\w*|suck\w*|pacifier|straw|toothpick|toothbrush|candy|lollipop|popsicle|ice\s+cream|spoon\w*|fork\w*|sandwich|breathes?\s+through|"
                      r"snorkel|regulator|scuba|div(?:er|ing)|oxygen|respirator|masks?|masked|veils?|helmets?|visor|gag\w*|microphone|megaphone|thermometer)\b", re.I)
_AGZINDA_TASIR = re.compile(r"\b(?:pipes?|cigar\w*|toothpick|straw\s+(?:in|between)|pacifier|harmonica|whistle|flute)\b", re.I)
_COK_UZAKTAN = re.compile(r"\b(?:extreme(?:ly)?|very|ultra)[- ]wide\b|\b(?:aerial|drone|establishing|long|bird['’]?s[- ]eye)\s+(?:shot|view)\b", re.I)


def _agiz_sorusu(bas: str, ozel: str, *kisiler: str) -> list[tuple[str, str | int, bool]]:
    """Yüzü görünen kişinin ağzında senaryoda olmayan bir çöp mü çıkmış? Ağzıyla iş yapana, yüzü örtülü olana ve çok uzaktakine sorulmaz."""
    if k._kadraj_no(ozel, bas) in (0, k.AYRINTI) or _COK_UZAKTAN.search(ozel) or k._SIRTI_DONUK.search(ozel) or _AGZINDA.search(ozel) or _AGZINDA_TASIR.search(" ".join(kisiler)):
        return []
    cinsler = [_cinsi(x) for x in kisiler if x and _insan(x) == 1 and not k._YUZ_ORTULU.search(x) and not re.search(r"\b(?:baby|infant|newborn|toddler)\b", x, re.I)]
    return [("bas", AGIZDAKI.format(c, "his" if c in ("man", "boy") else "her"), False) for c in dict.fromkeys(filter(None, cinsler))]


# Yakın planda çocuğun saçına mavi, ip gibi halkalar çizildi (31 Aralık, 21:00 videosu): 0,91. Kısa saçlı 11 erkek ve çocukta en çok 0,44; örgülü ve uzun saçlı
# kadında sağlam saç da 0,73'e çıktı, onlara sorulmaz.
SACTAKI_IP = "Is there a string or a wire in the {}'s hair?"
_SACA_TAKILI = re.compile(rf"\b(?:{_SAC}|ribbons?|beads?|bands?|headbands?|hairbands?|bandanas?|wreath|threads?|strings?|wires?|straw|twigs?|leaves|seaweed|cobwebs?|long|shoulder-length|bald|shaved|"
                          r"hats?|caps?|helmets?|hoods?|turbans?|headscar(?:f|ves)|berets?|crown|goggles|headphones|headlamp)\b", re.I)


def _sac_sorusu(bas: str, ozel: str) -> list[tuple[str, str | int, bool]]:
    """Kısa saçlı erkeğin ya da çocuğun saçında ip gibi teller mi var? Saçına bir şey takılı, saçı örtülü ya da uzaktan görünene sorulmaz."""
    if (kim := _cinsi(bas)) not in ("man", "boy") or _insan(bas) != 1 or not re.search(r"\bhair\b", bas, re.I) or _SACA_TAKILI.search(f"{_tarifi(bas)} {ozel}") \
            or k._kadraj_no(ozel, bas) in (0, k.AYRINTI) or _COK_UZAKTAN.search(ozel) or k._SIRTI_DONUK.search(ozel):
        return []
    return [("islak", SACTAKI_IP.format(kim), False)]


# Kayığı iten çocuk kayığın içinde çizildi (aynı video): 0,79; kıyıda durup iten iki karede 0,08 ve 0,17
_DISINDA = re.compile(r"\bcharacters? on the ground outside the (\w+)\.")


# Kapı yerine torununu iten adamın karesi bütün sorulardan geçti (cy4ya4ut, 1 Ocak): itilen şeye dokunuyor mu diye soran yoktu. Bu soru yanlış sekiz kareye en çok 0,53, kapıyı iten
# altı kareye en az 0,87 verdi; "Are the man's hands touching a closed door?" yanlışlara 0,65'e kadar çıktı
_KAPIYA_DAYALI = re.compile(r"\b(?:right at|leans hard into) the shut (?:[\w-]+\s+){0,3}?(?:door|gate|doors|gates|gateway|portal)\b")
KAPIDA_EL = "Is the {} facing a closed door with {} hands on it?"


# "He lifts the wooden bucket with both arms" karesinde kova asılı duruyor, çocuk yalnız ipi tutuyordu; kare 0,93 ile geçti, klip eksik kovayı kadrajın dışından uçurdu (dazzpn08, 1 Ocak). Gerçek
# videoların karelerinde elde tutulan eşya en az 0,87, tutulmayan (asılı kova, yerdeki sandık, sandalyenin üstündeki kitap) en çok 0,29 aldı.
_ELDE_GORULUR = (r"plank|board|log|basket|bucket|pail|lantern|crate|box|rope|sack|suitcase|broom|shovel|spade|axe|hammer|umbrella|stool|book|candle|torch|kettle|pot|jug|jar|tray|drum|guitar|violin|oar|sword|shield|"
            r"spear|letter|toolbox|lamp|bottle|bowl|cup|mug|vase|amphora|scroll|bag|knife|chisel|paintbrush|flashlight|cloth|blanket|stone|rock|teapot|trophy|cake|clock|map|mirror|camera|telescope|plant")
_ELIYLE_TUTAR = re.compile(rf"^(?:\w+ly,?\s+)?(he|she|the\s+(?:[\w-]+\s+){{0,2}}?[\w-]+)\s+(?:\w+ly\s+)?(?:lifts|holds|carries|raises|hoists|grips|clutches|cradles|swings|tilts|tips|wields|grasps)\s+"
                           r"(?:up\s+|out\s+)?(?:the|his|her|an?|one)\s+"
                           rf"(?:(?!(?:and|with|of|to|from|on|in|at|over|by|against|off|onto|into|out|under|inside|through|behind|for)\b)[\w-]+,?\s+){{0,4}}?({_ELDE_GORULUR})"
                           r"(?=\s*[.,;!]|\s+(?:and|with|in|to|from|on|up|high|low|aloft|overhead|back|above|over|against|toward|towards|into|out|as|while|between|close|tight|at|near|beside|before|under|upward|\w+ly)\b)(.*)", re.I | re.S)
_ELLE_DEGIL = re.compile(r"\b(?:on|over|across|under)\s+(?:his|her|one|both)\s+(?:back|shoulders?|head|arm|elbow)\b|\bhang(?:s|ing)\b|\busing\b|\bby\s+(?:the|an?|its)\b|"
                         r"\bwith\s+(?!(?:[\w-]+\s+){0,3}?(?:hands?|arms?|fingers|palms?|fists?|care|effort|ease|strength|might|pride|joy|smile|grin|groan|sigh)\b)", re.I)
TUTULAN = "Is the {} holding {} {} in {} hands?"


def _elde_sorusu(bas: str, ozel: str, *yanlar: str) -> list[tuple[str, str | int, bool]]:
    """Sahnenin ilk işi elle tutulan bir eşyaysa: o eşya gerçekten kişinin elinde mi?"""
    if k._kadraj_no(ozel, bas) in (0, k.AYRINTI, k.YAKIN_YUZ) or not (m := _ELIYLE_TUTAR.match(next(iter(k.olaylar(ozel)), ""))) or _ELLE_DEGIL.search(re.split(r"[,;]|\b(?:as|while)\b", m[3])[0]):
        return []
    kisiler = [x for x in (bas, *yanlar) if x and _insan(x) == 1 and not k.cogul(x) and not k._uzuvsuz(x)]
    ozne, adlari_ = m[1].lower(), [k._ad(x).lower() for x in kisiler]
    kim = (bas if bas in kisiler and k._isini_soyler(m[0], bas) else None) if ozne in ("he", "she") or ozne.split()[-1] in {*k.adlari(bas)} else next((x for x, a in zip(kisiler, adlari_) if a == ozne.split()[-1]), None)
    if not kim or adlari_.count(k._ad(kim).lower()) != 1:
        return []
    ne = m[2].lower()
    return [("itis", TUTULAN.format(k._ad(kim), "an" if ne[0] in "aeiou" else "a", ne, "her" if k._DISIL.search(kim) and not k._ERIL.search(kim) else "his"), True)]


def _disinda_sorusu(bas: str, ozel: str) -> list[tuple[str, str | int, bool]]:
    """Kayığı, arabayı iten kişi (otonom_netlik.agir_is) itmesi gereken şeyin içinde mi, kapıyı iten (otonom_netlik.kapiyi_iter) ona dokunuyor mu?"""
    m = _DISINDA.search(ozel)
    s = [("itis", KAPIDA_EL.format(k._ad(bas), "her" if k._DISIL.search(bas) and not k._ERIL.search(bas) else "his"), True)] if _KAPIYA_DAYALI.search(ozel) and _insan(bas) == 1 else []
    return s + ([("eylem", f"Is the {k._ad(bas)} standing inside a {m[1]}?", False)] if m and _insan(bas) == 1 else [])


def _uzuv_sorusu(bas: str, ikinci: str = "") -> list[tuple[str, str | int, bool]]:
    return [("uzuv", UZUV.format(k._ad(bas)), False)] if k._uzuvsuz(bas) and not ikinci and not k.COGUL.match(bas) else []


# Kâğıt geminin iki, kelebeğin bir sahnesine senaryoda olmayan bir insan çizildi (28 Aralık): 0,65-0,91, insansız kareler 0,00. "Is there a person" vitrindeki
# giysilere 0,47 verdi.
KIMSE = "Is there a large human figure in the foreground of this image?"


# Beden cümlesi yazılmayan hayvanlar k.HAYVANLAR'da yok; fil, balina, yılan ve ahtapotun sahnesine çizilen fazladan insan bu yüzden hiç sorulmuyordu. Yılan, sazan ve
# balina karesi soruya 0,00 verdi. Maymunlar insana benzediği için burada değil.
_DIGER_HAYVANLAR = set("""elephant seal giraffe whale walrus zebra rhino rhinoceros hippo hippopotamus kangaroo koala panda sloth mole snake cobra python frog toad newt salamander shark
    dolphin octopus squid crab lobster seahorse jellyfish starfish scorpion snail caterpillar armadillo porcupine tapir capybara pig piglet boar warthog caribou ocelot dinosaur mammoth
    chinchilla crocodile alligator orca manatee narwhal stingray""".split())
# "An elephant wearing a captain's hat", "a chimpanzee in an astronaut suit": kılıktaki meslek adı hayvanı insan saydırıyordu; "Is there exactly one person?" doğru kareyi düşürüyordu (1 Ocak)
_TUM_HAYVAN = k._HAYVAN_ADI | k._YARATIKLAR | _DIGER_HAYVANLAR | set("chimp baboon gibbon ape macaque koala wallaby shrew mammoth hog mink stoat marten vole okapi axolotl slug moose griffon velociraptor "
                                                                     "triceratops pterodactyl quokka ibex ladybird locust cicada gnat flea cockroach centipede millipede tadpole".split())
# "A round hamster chef", "a panda monk": işi yazılan çizgi film hayvanı. "A dog trainer", "a fish market worker" insandır
_HAYVANIN_ISI = (r"(?:chef|cook|baker|barista|waiter|detective|pirate|wizard|witch|magician|king|queen|superhero|hero|pilot|astronaut|teacher|professor|mayor|musician|drummer|guitarist|violinist|pianist|dj|singer|"
                 r"dancer|ballerina|samurai|ninja|sheriff|cowboy|boxer|librarian|postman|mailman|firefighter|clown|monk|judge|nurse|tailor|blacksmith|explorer|adventurer|gardener|student|spy|gentleman|sultan|athlete|robot)")


def _isi_olan_hayvan(ilk: str) -> bool:
    obek = k._ad_obegi(ilk).lower()
    m = re.search(rf"(?<![\w-])([a-z]+)\s+{_HAYVANIN_ISI}$", obek)
    # "A mouse knight", "a wolf warrior" ikisi de olabilir: hayvanın bedeni ya da minik boyu yazıyorsa hayvandır
    m = m or re.search(r"\b(?:its|whiskers|tail|paws?|snout|muzzle|beak|feathered|tiny|miniature)\b", ilk, re.I) and re.search(
        r"(?<![\w-])([a-z]+)\s+(?:knight|prince|princess|captain|warrior|sailor|soldier|burglar|priest|fighter)$", obek)
    return bool(m and m[1] in _TUM_HAYVAN and not re.search(r"\b(?:market|shop|stable|farm|ranch|boat|stall|circus)\b", obek))



def _hayvan(tarif: str) -> bool:
    return k._hayvan(tarif) or k._ad(tarif) in _DIGER_HAYVANLAR and not re.search(r"\b(?:humanoid|anthropomorphic|half[- ]human)\b", tarif, re.I)


_YAPI_TASIT = set("lighthouse windmill watermill tower castle house cottage cabin hut barn tree oak willow pine bridge train locomotive tram streetcar tractor truck car bus taxi van bicycle motorcycle scooter ship "
                  "boat sailboat rowboat ferry submarine airplane plane biplane helicopter well fountain piano bell".split())


def _cansiz_kahraman(bas: str) -> bool:
    """Kahraman yüzü ve kolu yazılmamış bir yapı, taşıt ya da eşya mı."""
    return k._esya_mi(bas) or k._ad(bas) in _YAPI_TASIT and not re.search(r"\b(?:eyes?|eyed|legs?|feet|humanoid|anthropomorphic|living|talking|faces?|mouth|smil\w*|arms?|hands?|wear(?:s|ing))\b", (k._cumleler(bas) or [""])[0], re.I)


def _kimse_sorusu(bas: str, ozel: str = "", ikinci: str = "") -> list[tuple[str, str | int, bool]]:
    """Kahramanı eşya ya da hayvan olan karede, metin kimseyi anmıyorsa, insan var mı."""
    kimsesiz = not ikinci and (k._esya_mi(bas) or _hayvan(bas) and not _insan(bas)) and not _baskasi(bas, ozel)
    return [("kimse", KIMSE, False)] if kimsesiz and _saticisiz(bas, ozel, [("kisi", KIMSE, False)]) else []


def _cikan_sorusu(bas: str, ozel: str, ikinci: str = "") -> list[tuple[str, str | int, bool]]:
    """Bu sahnede çıkan şapka ya da mont hâlâ üstünde mi: "He throws his straw hat into the air" karesinde biri havada biri başta iki şapka vardı. Kalabalıkta
    "the man" seyirci de olabilir, sorulmaz. Ölçü (28 Aralık): şapkalı yedi kişiye 0,95-0,99, şapkası çıkmış ya da hiç olmayan altı kişiye en çok 0,10.
    Mont (30 Aralık): paltolu dört kareye 0,98-0,99, paltosunu çocuğa vermiş aynı adamın beş karesine en çok 0,32."""
    if _baskasi(bas, ozel, ikinci):
        return []
    kendi = _tarifi(bas)
    return [("cikan", GIYSILI.format(kim, f"a {x}"), False) for kisi, oteki in ((kendi, ikinci), (ikinci, kendi)) if kisi and (kim := _anilan(kisi, oteki))
            for x in k.cikardigi(kisi, oteki, ozel) if re.fullmatch(rf"{k._BASLIK_ADI}|(?:over|rain)?coat|jacket|parka", x, re.I)]


# Metin "single-breasted" derken gerçek fotoğraf modeli ana görselde paltoyu çift sıra düğmeli çizdi; ilk sahne metne uyup tek sıra, öteki ikisi görsele uyup
# çift sıra çıktı (edlce93w, 2 Ocak 15:00). Çift sıra düğmeli beş kareye "evet" 0,82-0,97, tek sıra
# düğmeli sekiz kareye 0,11-0,47, koyu bir paltoya 0,59; "Is the coat double-breasted?" tek sıraya 0,68'e kadar "evet" dedi
DUGME = "Does the coat have two parallel rows of buttons down the front?"


def _dugme_sorusu(bas: str) -> list[tuple[str, str | int, bool]]:
    return [("cikan", DUGME, False)] if re.search(r"\bsingle-breasted\b[^.;,]*\b(?:over|great|top)?coat\b", _tarifi(bas), re.I) else []


def ana_sorulari(bas: str) -> list[tuple[str, str | int, bool]]:
    """Ana görselin soruları, (tür, soru, doğru cevap evet mi): kusuru bütün sahnelere kopyalanır. "el" ve "ayak" türünde
    soru, en çok kaç el ya da ayak görünebileceğidir."""
    kahraman = (k._cumleler(bas) or [""])[0]
    yerde = _yalniz_yer(bas, "")
    s = _saticisiz(bas, "", _kisi_sorulari(n, ayak=_ayak_sayilir(bas, ""), pati=_pati_var(bas, ""))) if (n := _insan(bas)) and (yerde or not _baskasi(bas, "")) else []
    s = [x for x in s if x[0] != "kisi"] if yerde else s
    s += _cins_sorusu(kahraman) if s and not yerde else []            # kalabalığın içinde "this person" kahraman olmayabilir
    s += _cocuk_sorusu(kahraman)
    if _tek_gozlu(bas):
        s.append(("goz", TEK_GOZ.format(k._ad(bas)), True))
    if tur := _tur(bas):
        s.append(("tur", TUR.format(("an " if tur[0] in "aeio" or re.match(r"u(?!ni)", tur) else "a ") + tur), True))
    return s + _uzuv_sorusu(bas) + _bacak_sorusu(bas) + _kimse_sorusu(bas) + _yas_sorulari(kahraman) + _ikiz_sorulari(bas, "") + _tek_sorulari(bas) + _dugme_sorusu(bas) + _gorunum_sorulari(_tarifi(bas), _anilan(kahraman) or _tur(bas) or k._ad(bas) or "character")


_KAP = r"(?:pouch|bag|satchel|backpack|rucksack|sack|purse|wallet|box|case|tin|chest|crate|basket|bottle|jar|vial|flask|phial|tube|envelope|package|packet|parcel|bundle|casket|canister|pendant|locket)"


_GORUNMEZ_SAHIP = re.compile(r"\b(?:lost|missing|stolen|forgotten|secret|precious|beloved|family|last|final)\s+(?=[a-z])|['’]s\b", re.I)


def _esya_gorunen(nesne: str) -> str:
    """Ana eşyanın görselde tanınacak adı. "the medicine, a small dark brown leather pouch": doğru çizilmiş keseye "the medicine" sorulunca 0,01-0,10,
    "a small dark brown leather pouch" sorulunca 0,76-0,96 çıkıyordu (1 Ocak, 223. prova); kare boşuna yeniden çizilirdi.
    "The father's button" da öyle: kimin olduğu karede görünmez, doğru düğme 0,53 (eşik 0,55), "a small round polished brass button" 0,94."""
    ad = re.split(r",|\b(?:is|with|made|on|has)\b", nesne)[0].strip().rstrip(".")
    kendi = re.escape(ad.split()[-1]) if ad and _GORUNMEZ_SAHIP.search(ad) else ""
    if re.search(rf"\b{_KAP}\b", ad, re.I) and not kendi:
        return ad
    tarif = re.match(rf"((?:an?|one)\s+(?:(?!(?:in|on|of|with|and|or|from|for|inside|holding|under|to|at|by)\b)[\w'-]+\s+){{0,7}}?(?:{kendi or _KAP}))"
                     r"(?=\s*(?:$|[,.;(])|\s+(?:with|in|on|that|which|and|tied|worn|sealed|wrapped|from|by|at|under|hanging|closed|open|bound|covered|decorated|engraved|made|about|as|no)\b)",
                     k._virgulsuz(nesne.partition(",")[2].strip()), re.I)
    return tarif[1] if tarif else ad


def portre_sorulari(nesne: str) -> list[tuple[str, str | int, bool]]:
    """Ana eşyanın kendi görselinin sorusu."""
    return [("nesne", NESNE.format(_esya_gorunen(nesne)), True)]


ELSIZ = "Is there a human hand in this image?"
_ELI_OLAN = re.compile(r"\b(?:hands?|gloves?|mittens?|gauntlets?|doll|puppet|marionette|mannequin|statue\w*|figur\w+|robot|action\s+figure|photo\w*|portrait|painting|picture|poster|drawing|sketch|album|clock|watch)\b(?!-)", re.I)


def elsiz_sorusu(nesne: str) -> list[tuple[str, str | int, bool]]:
    """Ana eşyanın görselinde onu tutan bir el var mı: el eşyayla birlikte sahnelere taşınır. Elli dört görsel 0,01-0,02, elsiz beş görsel 0,99 üstü aldı (2 Ocak)."""
    return [] if _ELI_OLAN.search(nesne) else [("bos", ELSIZ, False)]


_ISIK_ESYA = re.compile(r"\b(?:lamp|lantern|candle|torch|match|lighter|firework|sparkler|incense|cigar)", re.I)


def _gozden_kayip(metin: str, nesne: str) -> bool:
    """Eşya bu olayda kaybolmuş, saklanmış ya da kırılmış mı? Söz eşyanın geçtiği yan cümlede aranır: "his mouth falling open", "her lips moving without a pause",
    "he sinks down on the step" yüzünden beş gerçek senaryoda görünen eşya ya da ikizi hiç sorulmuyordu. Boş kap, kırık fener ve damla yine görünür."""
    ad = rf"{re.escape(k._adi(nesne))}(?:e?s)?"
    tam_ad = re.escape(re.sub(r"^(?:the|an?|his|her)\s+", "", nesne.split(",")[0].strip(" ."), flags=re.I))
    for yan in re.split(r"[,;.]|\b(?:and|while|as|then|but|before|until)\b", metin):
        onunla = re.search(rf"\b{ad}\b", yan, re.I)
        yan = re.sub(rf"\b(?:broken|empty|torn|burning)\s+(?=(?:[\w-]+\s+){{0,4}}?(?:{ad}|rope|string|strap|chain|ribbon)\b)|\bdrops?\s+of\b|\b(?:throw|toss|hurl|drop)\w*\s+\w+sel(?:f|ves)\b", "", yan, flags=re.I)
        yan = re.sub(r"\bburn\w*", "", yan, flags=re.I) if _ISIK_ESYA.search(ad) else yan          # yanan fener görünür
        if re.match(rf"\s*(?:he|she|the\s+(?!{ad}\b)[\w-]+)\s+(?:drops?|falls?|slips?)\s+(?:in|into|down|onto|over)\b.*\bon\s+(?:the|his|her)\s+(?:[\w-]+\s+){{0,2}}?{ad}\b", yan, re.I):
            continue            # "She drops into the bowl on the skateboard" (1 Ocak): inen kendisidir, kaykay altındadır
        # "He opens the pocket watch", "ties the sapling with a strip of cloth torn from his shirt" (1 Ocak): eşyanın kendi adı ve başka şeyin yırtığı onu gizlemez
        yan = re.sub(rf"\b{tam_ad}\b|\btorn\s+from\b", "", yan, flags=re.I)
        if (onunla or re.match(r"\s*(?:it|which)\b", yan, re.I)) and _YOK.search(yan):
            return True
    return False


def _nesne_sorulari(ozel: str, nesne: str, ayrinti: bool = False) -> list[tuple[str, str | int, bool]]:
    cumleler = [c for c in (k._cumleler(ozel) if ayrinti else k.olaylar(ozel)) if nesne and k._gecer(nesne, c)]
    return portre_sorulari(nesne) if cumleler and not _gozden_kayip(" ".join(cumleler), nesne) else []


def boy_plani(bas: str, ozel: str, ikinci: str = "", nesne: str = "") -> tuple[list[tuple[str, int]], list[str]] | None:
    """Yukarıdan çekilen kare kişilere doğru kesilebilir mi (otonom_kareler.boydan_yaklastir)? ([(bulucudaki adı, kaç tane)], [ana eşya]) ya da None."""
    kimler: dict[str, int] = {}
    if k._kalabalik(ozel, bas, ikinci)[0] or _baskasi(bas, ozel, ikinci):
        return None
    for kim in filter(None, (bas, ikinci)):
        insan = _insan(kim)
        if insan != 1 and (k.cogul(kim) or not k.canli_hayvan(kim)):
            return None
        soz = f"{k.IKI_KISI}." if insan else f"a {k._ad(kim)}."
        kimler[soz] = kimler.get(soz, 0) + 1
    return list(kimler.items()), [_esya_gorunen(nesne)] if nesne and k._gecer(nesne, ozel) else []


def yakin_plan(bas: str, ozel: str, ikinci: str = "", nesne: str = "") -> tuple[str, list[str]] | None:
    """Kare yüze doğru kesilebilir mi (otonom_kareler.yaklastir)? Yakın planda (yüzün bulucudaki adı, kesilmemesi gerekenlerin adları), başka
    sahnede None. İki kişilik sahnede ikisinin de gövdesinin üstü kalır."""
    ozel, insan, hayvan = k.tek_olcek(ozel, bas), _insan(bas), k.canli_hayvan(bas) and not k.COGUL.match(bas)
    yaninda = "" if _yalniz_yonu(bas, ozel, ikinci) else ikinci         # "She turns her face toward the old caretaker": kadrajda yalnız o var
    ikinci_insan = bool(yaninda) and _insan(yaninda) == 1
    if (insan != 1 and not hayvan or k._kadraj_no(ozel, bas) not in k.YUZ_PAYI or k._kalabalik(ozel, bas, ikinci)[0] or _baskasi(bas, ozel, ikinci)
            or yaninda and not (ikinci_insan and insan or k.canli_hayvan(yaninda))      # ikincinin ne olduğu bilinmiyor
            or k.minik_olcek(bas, "")):                         # parmak boyundaki kahramanın boyunu çevresindeki eşya gösterir
        return None
    esya = [_esya_gorunen(nesne)] if nesne and k._gecer(nesne, ozel) else []
    return (k.INSAN_YUZU if insan else f"the head of a {k._ad(bas)}.",
            esya + ([k.IKI_KISI] if ikinci_insan else [f"a {k._ad(yaninda)}"] if yaninda else []))


def cift_sorulari(bas: str, ozel: str, nesne: str) -> list[tuple[str, str | int, bool]]:
    """Ana eşya karede iki tane mi çizilmiş? Metinde aynı eşyadan başkası, aynası ya da resmi varsa sorulmaz."""
    adi = re.sub(r"^(?:the|an?|his|her|its|their)\s+", "", re.split(r"\b(?:is|with|made|on|has|of)\b", _esya_gorunen(nesne))[0].strip(), flags=re.I)
    son = (re.findall(r"[\w-]+", adi) or [""])[-1].lower()
    if len(son) < 3 or _BOLUNEN.search(son) or _IKIYE_BOLUNUR.search(ozel) or k._gecer(nesne, " ".join(k._cumleler(bas)[1:])) or _YANSIMA.search(f"{bas} {ozel}"):
        return []
    cogul = re.sub(r"(?<=[^aeiou])y$", "ie", re.sub(r"(?<=[ae])f$|(?<=i)fe$", "ve", son)) + ("es" if re.search(r"(?:s|x|z|ch|sh)$", son) else "s")
    if re.search(rf"\b(?:{re.escape(cogul)}|(?:{_BASKA_ESYA})\s+(?:[\w-]+\s+){{0,3}}{re.escape(son)})\b", f"{ozel} {nesne}", re.I):
        return []
    return [("cift", CIFT.format(adi[:len(adi) - len(son)] + cogul), False)]


# Tek karede görünmeyen beden işi: "chest heaving, its tiny paws trembling" yazınca doğru kare 0,27, yazılmayınca 0,90 aldı; "flippers paddling"
# 0,44 / 0,76, "eyes widening as it senses ..." 0,38 / 0,88. Merdivensiz sahne iki yazımda da kaldı (0,02 / 0,04). Olayın kendisi ("its small body
# bumping into a hard surface") ve eldeki eşya ("both arms wrapped around the lantern") sorulur.
_NESNESIZ = r"(?!\s+(?:the|an?|his|her|its|their|open|aside|shut|apart)\b)"        # "hands pushing the door open" karede görünür
_GORUNMEZ_IS = re.compile(
    r",\s+(?:and\s+)?(?:(?:his|her|its|their|both|the)\s+)*(?:[\w-]+\s+){0,3}?(?:(?:chests?|breath(?:ing|s)?|hearts?|pulse|muscles?|lungs|jaws?|paws?|hands?|fingers?|arms?|legs?|knees?|"
    r"boots?|feet|hooves|flippers?|wings?|body|shoulders?|eyes?|gaze|nostrils|ears?|lips?|whiskers|tail)\s+(?:\w+ly\s+)?(?:(?:heav|trembl|quiver|shiver|rac|throb|ach|strain|widen|narrow|"
    rf"dart|twitch|quicken|scrambl|flar)ing\b|(?:shak|pound|hammer|driv|churn|paddl|push|strik)ing\b{_NESNESIZ}|tightening\b(?!\s+(?:around|on|over)\b)|"
    r"(?:burn|flicker)ing\b(?!\s+(?:with|red|blue|green|gold\w*|white|yellow|orange|amber)\b))|(?:chests?|shoulders?)\s+(?:\w+ly\s+)?rising\b)"
    # "chest heaving as he lifts the anchor": görünen iş kalır, "eyes widening as it senses the shark" gider
    r"(?:(?!\s(?:as|while)\s)[^,;.])*(?:\s(?:as|while)\s+(?:he|she|it|they)\s+(?:sens|see|hear|realiz|notic|feel|watch|look|star|listen)\w*[^,;.]*)?(?=[,;.]|\s(?:as|while)\s|$)", re.I)


# "He jumps off the fallen bicycle and runs up the stone stairway": tek kare iki işten yalnız birini gösterebilir. Merdiveni koşan doğru kare bütün cümleye
# 0,03, son işe 0,62 verdi; dört doğru kare böyle geri çevriliyordu, başka sahnenin karesinde puan oynamıyor (27 Aralık, 12 film). Bakmak, durmak, solumak gibi
# her karede doğru çıkan işler listede yok: "looks straight ahead" başka sahnenin karesine de 0,62 aldı.
_SON_ISLER = ("runs|walks|climbs|jumps|leaps|dives|lands|steps|sprints|gallops|crawls|swims|flies|glides|rides|slides|rolls|rises|falls|lifts|holds|raises|lowers|pulls|pushes|drags|carries|throws|"
              "hurls|swings|kicks|punches|hits|strikes|grabs|catches|wraps|hugs|embraces|kisses|lays|puts|places|sets|hands|gives|offers|opens|closes|pours|drinks|eats|bites|wipes|kneels|sits|"
              "crouches|bends|curls|hides|points|waves|spreads|folds|cuts|digs|ties|fastens|squeezes|presses|tucks|plays|slaps")
_ILK_ISLER = rf"(?:{_SON_ISLER}|freezes|stops|turns|gasps|leans|looks|breathes|sinks|reaches|stretches|shouts|nods|smiles|stands|stumbles|dips|scoops|takes|grips|bursts|spins|strains|heaves)"
_IKI_IS = re.compile(rf"^((?:he|she|it|the\s+(?:[\w'’-]+\s+){{1,3}}?))\s*(?:\w+ly\s+)?{_ILK_ISLER}\b((?:(?![,;:]\s+(?:the|an?|he|she|it|they)\b|\b(?:and|while|as|but|until|when)\s+(?:the|an?|he|she|it|they|his|her|"
                     rf"its|their)\b).)*?),?\s+and\s+(?:then\s+)?((?:\w+ly\s+)?(?:{_SON_ISLER})\s+(?!of\b|and\b).+)$", re.I)


def son_is(cumle: str) -> str:
    """Aynı kişinin art arda iki işini anlatan cümlenin yalnız son işi: "He runs up the stone stairway"; öyle değilse ""."""
    m = _IKI_IS.match(cumle.strip())
    return f"{m[1].strip()} {m[3]}" if m else ""


# Karede görünmeyen söz: "the sick child", "carefully", "in sudden realization", "producing a resonant note". Kare bunları gösteremez, soru yine de onları arar:
# doğru kareler 0,10 ve 0,16 alıp geri çevriliyordu, söz çıkınca 0,65 ve 0,80; başka sahnenin karesi 27 çiftte eşiğin altında kaldı. İlk virgülde kesmek denendi,
# yanlış kareye 0,97 verdi. Kısa kalan cümle ("He watches the descent.") her kareye uyar, sorulmaz (1 Ocak).
_GORUNMEZ_SIFAT = re.compile(r"\b(?:sick|ill|lost|stray|lonely|brave|curious|kind|poor|tired|weary|exhausted|hungry|faithful|loyal|beloved|missing|orphaned|worried|anxious|grateful)\s+(?=[a-z])", re.I)
_GORUNMEZ_ZARF = re.compile(
    r"\s+(?:very\s+)?(?:carefully|gently|slowly|quickly|rapidly|frantically|proudly|rhythmically|precariously|powerfully|violently|heavily|firmly|tightly|slightly|softly|steadily|deeply|sharply|suddenly|"
    r"neatly|quietly|silently|cautiously|desperately|eagerly|fiercely|furiously|gracefully|instinctively|nervously|patiently|swiftly|tenderly|urgently|weakly|wildly|calmly|briskly|delicately|joyfully|"
    r"methodically|precisely|hurriedly|reverently|solemnly|intently|anxiously|hesitantly|effortlessly|meticulously|repeatedly|finally|instantly|immediately)\b(?!\s+(?:lit|worn|closed|open|shut|dressed))", re.I)
_GORUNMEZ_DUYGU = re.compile(
    r"\s+(?:in|with)\s+(?:(?:a|an|all|his|her|its|their|sudden|quiet|deep|pure|silent|desperate|soft|joyful|great|visible)\s*,?\s+)*(?:realization|relief|joy|strength|determination|fear|wonder|awe|disbelief|hope|"
    r"despair|care|sadness|grief|pride|focus|concentration|sleep|effort|urgency|resolve|anticipation|satisfaction)\b(?=[,.;!?]|$|\s+(?:as|while|and|when|before|after|at|on|under|beside)\b)", re.I)
_GORUNMEZ_KUYRUK = re.compile(
    r",\s+(?:and\s+)?(?:(?:feeling|listening|thinking|remembering|sensing|hearing|realizing|hoping|soaking\s+in)\b[^,;.]*|producing\b[^;.]*?\b(?:note|sound|music|melody|hum|tone|rhythm)s?\b|"
    r"(?:(?:his|her|its|their)\s+)?(?:eyes|gaze)\s+(?:searching|scanning|darting)\b[^,;.]*|(?:(?:his|her|its|their)\s+)?shoulders\s+(?:dropping|relaxing)\b(?:(?!\s+(?:as|while)\s)[^,;.])*(?:,\s+\w+\s+\w+(?=[.!?]?$))?)", re.I)


def yalin_is(cumle: str) -> str:
    """Olay cümlesinin karede görünen hâli; görünmeyen sözü yoksa ya da çıkınca geriye bir şey kalmıyorsa ""."""
    c = _GORUNMEZ_SIFAT.sub("", _GORUNMEZ_ZARF.sub("", _GORUNMEZ_DUYGU.sub("", _GORUNMEZ_KUYRUK.sub("", cumle))))
    return "" if c == cumle or len(c.split()) < 6 else re.sub(r"\s+([,.])", r"\1", re.sub(r"\s{2,}", " ", c)).strip()


def baska_soz(cumle: str) -> list[str]:
    """Olay cümlesi kalınca sorulan öteki yazımları: art arda iki işin sonuncusu, görünmeyen sözleri çıkmış hâlleri."""
    son = son_is(cumle)
    return [x for x in dict.fromkeys((son, yalin_is(cumle), yalin_is(son))) if x]


def _yalniz_yonu(bas: str, ozel: str, ikinci: str) -> bool:
    """Yüzün yakın planında ikinci kişi yalnız bakılan ya da gidilen yön mü ("She turns her face toward the old caretaker"): kadrajda olması gerekmez.
    Tek yüzlü doğru kareye "tam iki kişi" sorulunca kare geri çevrilir, yakın plana ikinci bir yüz sığdırılan kare seçilirdi."""
    if not ikinci or k._kadraj_no(ozel, bas) != k.YAKIN_YUZ or re.search(r"\b(?:both|two|together|each other|one another|faces)\b", ozel, re.I):
        return False
    adi = f"(?:{'|'.join(map(re.escape, k.adlari(ikinci)))})"
    anan = [c for c in k._cumleler(ozel) if re.search(rf"\b{adi}\b", c, re.I)]
    yonu = re.compile(rf"\b(?:towards?|at|past|from|after|behind|beside|near|for)\s+(?:the|her|his|its|their|an?)\s+(?:[\w-]+\s+){{0,3}}?{adi}\b", re.I)
    return bool(anan) and not any(re.search(rf"\b{adi}\b", yonu.sub(" ", c), re.I) for c in anan)


_INSANSI = re.compile(r"\b(?:human\w*|androids?|droids?|life-sized|puppet|marionette|mannequin|doll|statue|snowman|scarecrow|golem)\b", re.I)


def _isi_var(ozel: str, yan: str) -> bool:
    """Yan karakterin olayda kendi işi var mı: "The hunter kneels ...", "... while the wolf growls"."""
    adi = f"(?:{'|'.join(map(re.escape, k.adlari(yan)))})"
    isi = re.compile(rf"^(?:(?:the|an?)\s+)?(?:[\w-]+\s+){{0,2}}?{adi}\b|\b(?:and|while|as)\s+the\s+(?:[\w-]+\s+){{0,2}}?{adi}\b"
                     # "Below her, the porter bends under his load", "A slab of snow breaks loose under the porter's boot, and he slides" (kar leoparı, 2 Ocak): hayvanın karşısındaki insan hiç sayılmıyordu
                     rf"|^(?:below|behind|beside|above|beyond|ahead\s+of|in\s+front\s+of|across\s+from|next\s+to|under|near|around)\s+(?:[\w-]+\s+){{0,3}}?[\w-]+,\s+the\s+(?:[\w-]+\s+){{0,2}}?{adi}\s+(?:\w+ly\s+)?[a-z]+s\b"
                     rf"|\b(?:under|beneath|from|in)\s+the\s+(?:[\w-]+\s+)?{adi}['’]s\s+(?:[a-z]+\s+)?(?:boots?|feet|foot|hands?|shoulders?|arms?|knees?|legs?|weight)\b", re.I)
    return any(isi.search(o) for o in k.olaylar(ozel))


# "The dog follows the girl through the puddles" (uydurma film, 1 Ocak): kızın işi yazmadığı için karede olup olmadığı, kaç kişi olduğu ve elleri hiç sorulmuyordu. "Waits for the girl"
# ya da "watches the girl leave" karede olduğunu söylemez.
def _yaninda_biri(ozel: str, yan: str) -> bool:
    """Hayvanın yaptığı iş bu kişiyle birlikte mi yapılıyor: peşinden gider, yalar, yanına oturur, kucağına atlar."""
    adi = f"(?:{'|'.join(map(re.escape, k.adlari(yan)))})"
    isi = re.compile(r"\b(?:(?:follow|lead|guid|lick|nuzzl|greet|nudg|pull|drag|hug|chas|comfort|escort|accompan(?:y|i)|circl)(?:s|es|ing)?|(?:walk|trot|run|sit|lie|sleep|stand|swim|rest|lean|snuggle|curl)(?:s|es)?"
                     rf"(?: up)?(?: (?:right|close|down|happily|quietly))? (?:beside|next to|with|alongside|against|behind|in front of)|(?:jumps?|leaps?|climbs?) (?:on|onto|up on|into)) "
                     rf"the (?:[\w-]+ ){{0,2}}?{adi}\b(?!['’]s (?!arms|lap|side|legs|feet|chest|shoulder))", re.I)
    return any(isi.search(o) for o in k.olaylar(ozel))


def _hayvan_var(bas: str, ozel: str, hayvan: str) -> list[tuple[str, str | int, bool]]:
    """Olayda kendi işi olan hayvan karede mi: köpekli, tilkili altı kareye en az 0,95, hayvansız iki kareye en çok 0,04. Yakın planda kadraj dışında kalabilir."""
    if not (tur := _tur(hayvan)) or k._kadraj_no(ozel, bas) in (k.AYRINTI, 2, k.YAKIN_YUZ) or not (_isi_var(ozel, hayvan) or _yaninda_biri(ozel, hayvan)):
        return []
    return [("tur", NESNE.format(("an " if tur[0] in "aeio" else "a ") + tur), True)]


# "The cat, a small ginger tabby with soft fur, approaches him": kedi yan karakter olarak yazılmadı, portresi yok, karede olmadığı hiç sorulmuyordu
_HAYVAN_OZNE = re.compile(rf"(?:The|An?)\s+(?:[\w-]+\s+){{0,2}}?({'|'.join(sorted(k._HAYVAN_ADI | k._GERCEK_YARATIK, key=len, reverse=True))})(?:,[^.]*?,)?\s+(?:\w+ly\s+)?"
                          r"(?!(?:tags|paws|ears|eyes|bells|tracks|prints|toys|cages|statues|figures|shadows|reflections|silhouettes|stalls|boxes|masks)\b)[a-z]+s\b", re.I)


# "The glass horse slips from his hand and shatters" (uydurma film, 1 Ocak): cam at patili hayvan sayılıyor, kırılınca "at görünüyor mu" diye soruluyordu
def _biblosuz(ozel: str, nesne: str = "") -> str:
    """Camdan, tahtadan, kumaştan hayvanların adı çıkarılmış metin. Ana eşya böyle bir hayvansa yalın adı da ("the horse") odur."""
    hayvan = rf"(?:{'|'.join(sorted(k._HAYVAN_ADI | k.YAVRU, key=len, reverse=True))})s?\b"
    ozel = re.sub(rf"\b{hayvan}\s+(?:statue|statuette|figurine|sculpture|carving|figurehead|idol)\b", "figurine", ozel, flags=re.I)          # "the cat, a small striped cat statue" (246. tur)
    # Peluş ayının patisi ele benzer, o yine patili sayılır. "a wooden ox cart"ı gerçek bir öküz çeker
    ozel = re.sub(rf"(?!(?:plush|stuffed|teddy|knitted|crocheted|woollen|felt|cloth|rag|sock|toy)\b){k._YAPMA.pattern}\s+(?:[\w-]+\s+)?{hayvan}(?!['’]|\s+(?:cart|wagon|carriage|stall|stable|pen|cage|house|bowl|collar)s?\b)",
                  "figurine", ozel, flags=re.I)
    return re.sub(rf"\b{re.escape(k._ad(nesne))}\b", "figurine", ozel, flags=re.I) if nesne and k._yapma(nesne) and _biblosuz(nesne) != nesne and re.fullmatch(hayvan, k._ad(nesne), re.I) else ozel


def _yazilmayan_hayvan(bas: str, ozel: str, ikinci: str) -> list[tuple[str, str | int, bool]]:
    """Olayın öznesi olan ama karakter diye yazılmayan ilk hayvan karede mi."""
    ad = next((m[1].lower() for o in k.olaylar(ozel) if (m := _HAYVAN_OZNE.match(_biblosuz(o)))), "")
    return _hayvan_var(bas, ozel, f"the {ad}") if ad and not any(ad in k._ad(x).split() or ad in _tur(x).split() for x in (bas, ikinci) if x) else []


def _uclu_sorulari(bas: str, ozel: str, ikinci: str, ucuncu: str, ikili: list, oteki: list) -> list[tuple[str, str | int, bool]]:
    """Üçü bir arada olan sahnenin soruları. ikili ve oteki: kahramanın ikinciyle ve üçüncüyle iki kişilik soruları; kişi, el ve ayak üçü sayılarak sorulur.
    "Does the woman have white hair?" iki kadından hangisini soruyor belli değildir: üçünün cinsi ayrı değilse herkesin saçı ve giysisi yalnız kendi
    giysisiyle anılarak sorulur (_ters_sorulari)."""
    uc = (bas, ikinci, ucuncu)
    # İki kişi ve bir hayvan: insanlar iki kişilik sahnedeki gibi eksiksiz sorulur. Hayvan sayılınca saç ve giysi soruları düşüyor, ikinci köpek hiç sorulmuyordu:
    # kızın sarı örgüsü oğlanın omzuna da çizildi, sorulmadığı için geçti.
    # "The boy throws himself on his knees beside it" (hurdacı, çocuk ve robotu, 208. tur): robot da hayvan gibi ayrılır, yoksa çocuk başkası sanılıp kaç kişi olduğu sorulmuyordu
    if _insan(bas) == 1 and sorted(map(_insan, uc[1:])) == [0, 1] and (k.canli_hayvan(hayvan := min(uc[1:], key=_insan)) or k.makine_mi(hayvan) and not _INSANSI.search(hayvan)):
        kisi, sorular = (ikinci, ikili) if hayvan == ucuncu else (ucuncu, oteki)
        # Patisi el ve ayak sayılabilir; eşyayı taşıyan kahraman değil hayvan olabilir
        return list(dict.fromkeys([x for x in sorular if x[0] not in ("el", "ayak")] + _ikiz_sorulari(hayvan, ozel, f"{bas} {kisi}") + _hayvan_var(bas, ozel, hayvan)))
    cins = [adindan_cinsi(x) for x in uc]
    ayri = all(cins) and len({*cins}) == 3
    atilan = {"kisi", "el", "ayak", "ters", "kimse", "sizma", "kol", "bacak", "ikiz", "cins", "cocuk", "yas", "orta"} | (set() if ayri else {"gorunum"})
    kalan = [x for x in ikili if x[0] not in atilan] + [x for x in oteki if ayri and x[0] == "gorunum"]
    n = sum(_insan(x) == 1 for x in uc)
    # Üçüncünün adı ve "all three" kahramanla yanındakilerdir, sahneye giren başkası değil
    adsiz = re.sub(rf"\b(?:the\s+)?(?:[\w-]+(?:['’]s)?\s+)?{re.escape(k._ad(ucuncu))}\b"
                   r"|\b(?:the (?:whole )?family|(?:all|the) three(?: of (?:them|the))?)(?: (?:people|men|women|friends|children|boys|girls|figures))?\b", "it", _kendileri(ozel, *uc), flags=re.I)
    if n == 3:          # "The desert man sets down the sandals", "The man from the palace bows" (1 Ocak): üç kişilik sahnede belirli sözle anılan, üçünden biridir
        sozu = {"man": "man|fellow", "boy": "boy|lad", "woman": "woman|lady", "girl": "girl|lass"}
        adsiz = re.sub(rf"\bthe\s+(?!other\b|second\b|third\b|next\b|last\b)(?:(?!(?:and|of|to|with|in|on|at)\b)[\w-]+\s+){{0,2}}?(?:{'|'.join(sozu[c] for c in {*cins} if c in sozu) or '-'})\b(?!\s+(?:at|behind|"
                       rf"near|by|next|who|opposite|across|outside|"
                       r"(?:in|on)\s+the\s+(?:window|photo\w*|picture|painting|poster|street|crowd|door\w*|corner))\b)(?:\s+from\s+the\s+[a-z]+)?", "it", adsiz, flags=re.I)
    sayi = [("kisi", UC_KISI if n == 3 else KAC_KISI[n], True)] if n and all(_insan(x) == 1 or k.canli_hayvan(x) for x in uc) and not _baskasi(bas, adsiz, ikinci) else []
    sayi += [("el", 6, True)] if sayi and n == 3 else []
    sayi += [("ayak", 6, True)] if sayi and n == 3 and any(x[0] == "ayak" for x in ikili + oteki) else []
    sayi += _bassiz_sorusu(ozel) if sayi else []          # üçüncünün adı ikili soruda "başkası" sayılıyor, bu soru düşüyordu
    ters = [x for a, b in ((bas, ikinci), (bas, ucuncu), (ikinci, ucuncu)) for x in _ters_sorulari(a, ozel, b) if " in the " in str(x[1])]
    return list(dict.fromkeys(kalan[:1] + sayi + kalan[1:] + ters + _herkesin_cinsi(ozel, _tarifi(bas), ikinci, ucuncu)))


# "One of the apprentices holds the lamp": iki çıraktan kaçının karede olduğu belli değildir, kişi sayısı sorulmaz
_BIRI = re.compile(r"\b(?:one|either|neither|each) of (?:the|them)\b|\bone (?:boy|girl|man|woman|child|twin|brother|sister)\b|\bthe (?:first|second|other|younger|older|elder|taller|smaller) "
                   r"(?:one|boy|girl|man|woman|child|twin|brother|sister|[a-z]+(?:er|or|ist|man|ice))\b", re.I)


# Yüzdeki ve duruştaki işler sorulmaz: bakan, gülen, bekleyen kişi doğru karede de düşük alır; yer ve kadraj cümlesi iş değildir
_YUZ_ISI = re.compile(r"\b(?:smil\w*|eyes?|gaze\w*|faces?|lips?|breath\w*|brows?|jaw|expression|tears?|cheeks?|laugh\w*|look(?:s|ing)?|watch\w*|star(?:es|ing)|think\w*|hears?|feels?|remains?|stays?|"
                      r"stands?|waits?|listens?|glanc\w+|nods?|mouth|heart|frame|camera|screen|(?:relax|slump|heav|shak|trembl|shiver|shout|scream|whisper|sa(?:y|id)|speak|gasp|sigh)\w*)\b", re.I)
_YONUYLE = re.compile(r"\s+(?:from|on|to) (?:the |his |her )?(?:left|right)(?:(?: side)? of the (?:frame|image|picture))?(?: to (?:the )?(?:left|right))?(?=[.,\s]|$)", re.I)


def _oteki_isler(bas: str, ozel: str, *yanlar: str) -> list[tuple[str, str | int, bool]]:
    """İlk cümlede işi olmayan kişinin kendi cümlesindeki ilk işi: "The donkey stops at the stairs. The granddaughter strokes the donkey's neck."
    Yalnız ilk cümle soruluyordu, boynu okşamayan torun geçiyordu. Doğru kareler 0,59-0,76, yanlışlar 0,01-0,41 aldı (31 Aralık)."""
    if k._kadraj_no(ozel, bas) in (k.AYRINTI, 2, k.YAKIN_YUZ) or "outside the frame" in k.kadraj(ozel, bas):
        return []
    olay, sorular = [_YONUYLE.sub("", _GORUNMEZ_IS.sub("", x)) for x in k.olaylar(ozel)], []
    zamirler = [{"man": "he", "boy": "he", "woman": "she", "girl": "she"}.get(adindan_cinsi(x), "") for x in (_tarifi(bas), *filter(None, yanlar))]
    for kim in (bas, *filter(None, yanlar)):
        ozel_adi = re.match(rf"(?:the\s+)?({_OZEL_AD.pattern})\s*,", kim)
        adi = "|".join(map(re.escape, [*k.adlari(kim), *([ozel_adi[1]] if ozel_adi else [])]))
        # "He" yalnız sahnede aynı cinsten başka kimse yoksa kahramandır
        adi += f"|{zamirler[0]}" if kim == bas and zamirler[0] and zamirler[0] not in zamirler[1:] else ""
        if not adi or re.search(rf"^(?:the\s+)?(?:[\w-]+\s+){{0,2}}?(?:{adi})\b(?!['’])|\b(?:and|while|as|with)\s+(?:the\s+)?(?:[\w-]+\s+){{0,2}}?(?:{adi})\b(?!['’])", (olay or [""])[0], re.I):
            continue
        ozne = re.compile(rf"(?:the\s+)?(?:[\w-]+\s+){{0,2}}?(?:{adi})\s+(?!(?:is|are|was|were|has|have|and|or|of)\b)[a-z]", re.I)
        for x in olay[1:]:
            isi = re.split(r",\s|;|\s+(?:as|while|until|before|after|because|so|when)\s", x.rstrip(".!?"))[0] if ozne.match(x) else ""
            if len(isi.split()) > 3 and not _YUZ_ISI.search(isi):
                sorular.append(("eylem", EYLEM.format(_adi_kim(isi + ".", bas, *filter(None, yanlar)).replace('"', "'")), True))
                break
    return sorular


def _giysisinin_adi(ozel: str, tarifler: str) -> str:
    """"The pickpocket in the boy's cap" (tarifinde "a boy's cap", 1 Ocak): giysinin adıdır, sahnede bir oğlan yoktur."""
    for m in re.finditer(r"\ban?\s+((?:boy|man|girl|woman|child|soldier|sailor|father|mother|grandfather|grandmother)['’]s\s+(?:[\w-]+\s+)?[a-z]+)\b", tarifler, re.I):
        ozel = re.sub(rf"\b(the|his|her|an?)\s+{re.escape(m[1])}\b", lambda x, son=m[1].split()[-1]: f"{x[1]} {son}", ozel, flags=re.I)
    return ozel


def sahne_sorulari(bas: str, ozel: str, ikinci: str = "", nesne: str = "", son: str = "", ucuncu: str = "") -> list[tuple[str, str | int, bool]]:
    """Sahnenin soruları. Ayrıntı planında kahraman görünmeyebilir: yalnız ayrıntının kendi hareketi sorulur, kahramanın koşusu değil."""
    ozel = k.kucaktan_inen(k.birakma_ani(ozel, bas, ikinci, ucuncu), ikinci, ucuncu)
    ozel = _giysisinin_adi(ozel, f"{bas} {ikinci} {ucuncu}")
    if ucuncu and ikinci and bas:
        s = _uclu_sorulari(bas, ozel, ikinci, ucuncu, sahne_sorulari(bas, ozel, ikinci, nesne, son), sahne_sorulari(bas, ozel, ucuncu, nesne, son))
        s = [x for i, x in enumerate(s) if x[0] not in ("eylem", "itis") or not i and '"' in x[1]] + _oteki_isler(bas, k.tek_olcek(ozel, bas), ikinci, ucuncu)
        s += _disinda_sorusu(bas, ozel) + _elde_sorusu(bas, k.tek_olcek(ozel, bas), ikinci, ucuncu)
        s = [x for x in s if x[0] != "bas"] + _ortulen_yuz(bas, k.tek_olcek(ozel, bas), (bas, ikinci, ucuncu), nesne) + _kucaktaki(ozel, _tarifi(bas), ikinci, ucuncu) + _agiz_sorusu(bas, k.tek_olcek(ozel, bas), _tarifi(bas), ikinci, ucuncu)
        return [("eylem", re.sub(r'"(.+)"', lambda m: f'"{_adi_kim(m[1], bas, ikinci, ucuncu)}"', x[1]), *x[2:]) if x[0] == "eylem" else x for x in s]
    if not bas:         # tek sahnelik işte tarif olaydan ayrılamaz: ilk cümle kahramanın boyunu anlatır
        return []
    if ikinci and (cihaz := k.ekrandaki(ozel, ikinci)):          # görüntülü aramadaki baba odada değildir: iki kişi, dört el ve dört ayak soruluyordu (2 Ocak)
        ad = k._kisa_ad(ikinci)
        kalan = " ".join(x for x in k._cumleler(ozel) if not re.search(rf"\b{re.escape(ad)}\b", x, re.I))
        sorular = sahne_sorulari(bas, kalan, "", nesne, son)
        return [("eylem", EYLEM.format(f"The face of a {adindan_cinsi(ikinci) or 'person'} is on the lit {cihaz} screen."), True)] + [
            ("kisi", ODADA_TEK.format(cihaz), True) for x in sorular if x[1] == KAC_KISI[1]] + [x for x in sorular if x[0] not in ("kisi", "cins", "cocuk")]
    ozel = k.tek_olcek(ozel, bas)
    kus = []
    for kim, oteki in ((bas, ikinci), (ikinci, bas)):
        if not kim or k._kadraj_no(ozel, bas) == k.AYRINTI or (gagayla := k.kusun_isi(kim, ozel, son, oteki, kim != bas)) == ozel:
            continue
        # Kare bu cümleyle çizilir. Senaryonun cümlesi ("The owl pushes the door open") sorulunca omzuyla iten doğru kuş 0,13, kollu üç kuş 0,65-0,96 aldı;
        # çizilen cümleyle doğru kuş 0,71, o üçü 0,05-0,16.
        # El sallamak yerine kanadını açan kuşa bu soru sorulmaz: uzattığı kanat da uzuvdur, doğru kare geri çevrilirdi.
        ozel, kus = gagayla, [*kus, *([] if "its long flight feathers spread" in gagayla else [("kol", KUS_KOLU.format(k._ad(kim)), False)])]
    if ikinci and k._kadraj_no(ozel, bas) != k.AYRINTI and (oturan := k.yemege_uzanan(bas, ozel, son, ikinci)) != ozel:
        ozel, kus = oturan, [*kus, ("pati", PATI.format(k._ad(ikinci if k._ad(ikinci) in ("cat", "kitten") else bas)), False)]
    for kim, oteki in ((ikinci, bas), (bas, ikinci)):                # kuslarin_isi'ndeki sıra
        if kim and k._kadraj_no(ozel, bas) != k.AYRINTI and (agziyla := k.agzinin_isi(kim, ozel, son, oteki, kim != bas)) != ozel:
            ozel, kus = agziyla, [*kus, ("pati", PATI.format(k._ad(kim)), False)]
    ozel, _ = k.aractaki(bas, ozel, k._kadraj_no(ozel, bas), "outside the frame" in k.kadraj(ozel, bas))
    eylem = next(iter(k.olaylar(ozel)), "")
    if yakin := "outside the frame" in k.kadraj(ozel, bas):          # yakın kadrajda görünmeyen ayaklar ve zemin sorulmaz
        eylem = k._ustu(eylem) or eylem
    s = [("eylem", EYLEM.format(_adi_kim(_GORUNMEZ_IS.sub("", eylem), bas, ikinci).replace('"', "'")), True)] if eylem else []
    if k._kadraj_no(ozel, bas) == k.AYRINTI:
        kahramanin = re.match(rf"(?:\w+,?\s+)?(?:he|she|they|it|the\s+(?:[\w-]+\s+)?(?:{'|'.join(map(re.escape, k.adlari(bas)))}))\b", eylem, re.I)
        # "The old man turns the key": tarifinde adamın işi yazar, yine de kadrajda olmayan kahramandır
        genel = re.match(r"(?:\w+,?\s+)?the\s+(?:[\w-]+\s+){0,2}?(?:man|woman|boy|girl|child|kid|lady|animal|creature|beast)\b(?!['’])", eylem, re.I)
        kahramanin = kahramanin or genel and any(re.search(x, genel[0], re.I) for x in k._genel_ad(bas, ikinci))
        return ([] if kahramanin else s) + _ayrinti_elleri(bas, ozel, ikinci, eylem if kahramanin else "") + _nesne_sorulari(ozel, nesne, True) + _sizma_sorulari(bas, ozel, "", True)
    sayi, ek = _insan(bas), _insan(ikinci) if ikinci and not (k.cogul(ikinci) and _BIRI.search(ozel)) else 0
    if uzakta := _yalniz_yonu(bas, ozel, ikinci):
        sayi = 0
    belli = sayi and (not ikinci or ek or k.canli_hayvan(ikinci) or k.makine_mi(ikinci) and not _INSANSI.search(ikinci))       # ikinci karakterin insan mı hayvan mı olduğu bilinmiyorsa sorulmaz
    sade = _biblosuz(ozel, nesne)
    patili = bool((ikinci and not ek and k.canli_hayvan(ikinci) or _PATILI.search(sade)) and not _ELLI_HAYVAN.search(f"{ikinci} {ozel}"))
    # "the figure, a small stone figure of a sparrow. ... she hides the figure in her apron" (katedraldeki kız, 2 Ocak): avuca sığan biblo insana benzeyen biri sanılıp kişi ve el soruları düşüyordu
    biblo = re.match(r"(?:the|an?|his|her)\s+(?:[\w-]+\s+)?(figure|figurine|statuette|sculpture|carving|statue)\b.*\b(?:small|tiny|little|palm|hand-sized|thumb)\b", nesne or "", re.I)
    sayilan = re.sub(rf"\b(the|an?|his|her)\s+{biblo[1]}\b", r"\1 pebble", ozel, flags=re.I) if biblo else ozel
    if belli and sayi + ek <= 3 and not _baskasi(bas, sayilan, ikinci):
        s += _saticisiz(bas, ozel, _kisi_sorulari(sayi + ek, bool(ikinci and not ek), not yakin and _ayak_sayilir(bas, sade), _pati_var(bas, sade), patili))
        s += _bassiz_sorusu(ozel)
        s += islak_sorusu(ozel, bas) if k._kadraj_no(ozel, bas) != len(k.KADRAJLAR) - 1 else []         # çok uzaktan görülmez
        s += _herkesin_cinsi(ozel, _tarifi(bas), ikinci) if ikinci else _cins_sorusu((k._cumleler(bas) or [""])[0]) + _cocuk_sorusu((k._cumleler(bas) or [""])[0])
    # "She holds the photograph against her chest" (gardaki büyükanne, 2 Ocak): elde tutulan küçük resimdeki kişi yalnız sayıyı şaşırtır; eller ve baş yine sorulur, filmin bütün el soruları düşüyordu
    elif belli and sayi + ek <= 3 and (_yalniz_yer(bas, ozel, ikinci) or _ELDEKI_RESIM.search(ozel) and not _baskasi(bas, _ELDEKI_RESIM.sub("the card", ozel), ikinci, yer=False)):
        s += [x for x in _kisi_sorulari(sayi + ek, bool(ikinci and not ek), not yakin and _ayak_sayilir(bas, sade), _pati_var(bas, sade), patili) if x[0] != "kisi"]
    # "A narrow barbershop, a wide mirror on the left" (berber, 2 Ocak): yansıma eli ve ayağı çoğaltır ama odada ikinci bir gerçek kişi olup olmadığı sorulabilir
    elif belli and sayi == 1 and not ek and k._kadraj_no(ozel, bas) not in (k.AYRINTI, k.YAKIN_YUZ) and (sorusu := next((
            soru for kalip, yerine, soru in _SAYILMAYANLAR if kalip.search(f"{bas} {ozel}") and not _baskasi(kalip.sub(yerine, bas), kalip.sub(yerine, ozel), ikinci)), "")):
        s.append(("ikiz", sorusu, True))
    # Kahraman hayvanken avcı hiç sayılmıyordu: ikinci bir avcı ya da avcısız kare geçiyordu. Yakın planda kişi kadrajın dışında kalabilir
    # "An old lighthouse ... She climbs the spiral stairs" (bekçinin dulu, 2 Ocak): kahraman yapı ya da taşıtsa "she" yanındaki tek insandır, kaç kişi olduğu hiç sorulmuyordu
    cansiz = ek == 1 and not sayi and _cansiz_kahraman(bas)
    if ek == 1 and not sayi and (cansiz or k.canli_hayvan(bas)) and k._kadraj_no(ozel, bas) not in (2, k.YAKIN_YUZ) and (_isi_var(ozel, ikinci) or _yaninda_biri(ozel, ikinci) or cansiz and any(
            re.match(r"(?:he|she)\b", x, re.I) for x in k.olaylar(ozel))) and not _baskasi(bas, ozel, ikinci):
        s += _saticisiz(bas, ozel, _kisi_sorulari(1, True, False)) + _bassiz_sorusu(ozel) + _herkesin_cinsi(ozel, ikinci)
    if _tek_gozlu(bas) and not uzakta and k._kadraj_no(ozel, bas) not in (0, len(k.KADRAJLAR) - 1):       # arkadan ve çok uzaktan göz görünmez
        s.append(("goz", IKI_GOZ.format(k._ad(bas)), False))
    if ikinci and (adi := k.kucaktaki(bas, ozel, ikinci)):
        s.append(("kol", SARKAN_KOL.format(k._ad(bas), adi, k._ad(bas)), False))
    if esya := _nesne_sorulari(ozel, nesne):
        # Yüzün yakın planında eldeki eşya kadraj dışında kalabilir; iki tane olması ise her kadrajda kusurdur. Bel üstünde olayın kendisi eşyayı
        # anıyorsa görünmesi gerekir: "lies beside the amber acorn" karesinde palamut yoktu (0,01), eşyası görünen 16 kare 0,85-0,98 aldı.
        gorunur = not yakin or k._kadraj_no(ozel, bas) != k.YAKIN_YUZ and k._gecer(nesne, next(iter(k.olaylar(ozel)), ""))
        s += (esya if gorunur else []) + cift_sorulari(bas, ozel, nesne)
    return (s + kus + _uzuv_sorusu(bas, ikinci) + ([] if uzakta else _bacak_sorusu(bas, ozel, ikinci)) + _kimse_sorusu(bas, ozel, ikinci) + ([] if uzakta else _cikan_sorusu(bas, ozel, ikinci)) + _iki_sorulari(bas, ozel) + ([] if uzakta or not ikinci else _ters_sorulari(bas, ozel, ikinci)) + _karisik_sorulari(bas, ikinci) + _ikiz_sorulari(bas, ozel, ikinci)
            + ([] if uzakta or not ikinci else _ikiz_sorulari(ikinci, ozel, bas) + _hayvan_var(bas, ozel, ikinci)) + _yazilmayan_hayvan(bas, ozel, ikinci) + _tek_sorulari(bas) + _sizma_sorulari(bas, ozel, "" if uzakta else ikinci, False)
            + _gorunum_sorulari(_tarifi(bas), _anilan(bas, ikinci) or _tur(bas) or k._ad(bas) or "character", ozel, k._kadraj_no(ozel, bas) == 0,
                                k._kadraj_no(ozel, bas) == len(k.KADRAJLAR) - 1, _giydirilen(ikinci, ozel))
            + (_gorunum_sorulari(ikinci, _anilan(ikinci, bas) or _kim(ikinci), ozel, genis=k._kadraj_no(ozel, bas) == len(k.KADRAJLAR) - 1, altta=_giydirilen(_tarifi(bas), ozel))
               if ikinci and not uzakta else []) + ([] if uzakta or not ikinci else _oteki_isler(bas, ozel, ikinci) + _ortulen_yuz(bas, ozel, (bas, ikinci), nesne) + _kucaktaki(ozel, _tarifi(bas), ikinci))
            + ([] if uzakta else _agiz_sorusu(bas, ozel, _tarifi(bas), ikinci) + _sac_sorusu(bas, ozel) + _disinda_sorusu(bas, ozel) + _elde_sorusu(bas, ozel, ikinci)) + _giyilen_sorulari(bas, ozel, "" if uzakta else ikinci, nesne))


# otonom_giyilen'in yazdığı cümle: "The courier wears the glossy red motorcycle helmet." (1 Ocak). Ana eşya olmayan giysi, hele yan kişinin şapkası, hiç sorulmuyordu.
_GIYDIRILEN_CUMLE = re.compile(r"^The (?P<kim>[\w'-]+) (?:wears|is wrapped in) the (?P<liste>[^.]+)\.$")


def _giyilen_sorulari(bas: str, ozel: str, ikinci: str, nesne: str) -> list[tuple[str, str | int, bool]]:
    """Önceki sahnede giyilen şapka, kask, mont bu karede de üstünde mi. Küçük takı, eldiven ve ayakkabı sorulmaz: kadraja girmeyebilir ya da seçilmez."""
    if (no := k._kadraj_no(ozel, bas)) == k.AYRINTI:
        return []
    sorular, secilir = [], rf"{k._MONT_ADI}|robe|apron|dress|blanket" + (rf"|vest|mask|{k._BASLIK_ADI}" if no != len(k.KADRAJLAR) - 1 else "")          # geniş planda şapka küçüktür
    for m in filter(None, map(_GIYDIRILEN_CUMLE.match, k._cumleler(ozel))):
        kim = next((ad for t, ad in ((_tarifi(bas), _anilan(bas, ikinci) or k._ad(bas)), (ikinci, ikinci and (_anilan(ikinci, bas) or _kim(ikinci)))) if t and k._ad(t) == m["kim"].lower()), "")
        for giysi in re.split(r",\s+the\s+|\s+and\s+the\s+", m["liste"]) if kim else []:
            giysi = giysi.split(" with ")[0].split(" on ")[0]
            if re.search(rf"\b(?:{secilir})$", giysi, re.I) and not (nesne and re.search(rf"\b{re.escape(giysi.split()[-1])}\b", nesne.split(",")[0], re.I)):
                sorular.append(("gorunum", GIYSILI.format(kim, _sade(f"a {giysi}")), True))
    return sorular


def _duran(cumle: str, ad: str) -> bool:
    """Cümlenin her yan cümlesinde fiil duran bir iş mi? ad: kahraman ("fox", "twins"). Fiil sözlüksüz aranır: üçüncü kişide -s ile biten
    ilk sözcük; çoğulda özneden sonraki sözcük; yan cümlenin başındaki ya da "is"ten sonraki -ing. Bedenin kendi işi (kulak, ağız) sayılmaz."""
    bulunan = False
    if _GIDER.search(cumle):
        return False
    for yan in _YAN.split(cumle.lower()):
        soz = [x for x in re.findall(r"[a-z']+", yan) if not x.endswith("ly") and x not in ("still", "now", "again", "both", "all")]
        cogul = re.match(rf"(?:they|(?:the |both |two |his |her )*{re.escape(ad.lower())})$", " ".join(soz[:2])) or soz[:1] == ["they"]
        if soz[:1] == ["they"] or (cogul and ad.endswith("s")):
            fiil = soz[1 if soz[0] == "they" else 2:][:1]
        else:
            fiil = [x for n, x in enumerate(soz) if x.endswith("ing") and (not n or soz[n - 1] in ("is", "are"))][:1] or [
                x for x in soz if re.search(r"[^s'u]s$", x) and x not in _FIIL_DEGIL and x != ad.lower()][:1]
        if not fiil:
            continue
        once = soz[:soz.index(fiil[0]) + 1]
        if fiil[0] not in _DURAN and ({"he", "she", "they", "it"} & set(once) or not any(map(_BEDEN.fullmatch, once))):
            return False
        bulunan = True
    return bulunan


# Kamera kilidinin ölçüsü ayrıdır: kişi elini, yüzünü, gövdesini oynatır ama olduğu yerden ayrılmaz. Son karede sakıncalı olan süren iş (keman
# çalmak, hamur yoğurmak) kilide engel değildir. Listede olmayan fiilde kilit takılmaz: yanlış kilitte yürüyen kişi kadrajdan çıkar.
_YERINDE = _DURAN | {x for f in """coil sense spot sniff scent smell huddle shield hunch cower curl stretch rub scratch swallow mutter mumble hum sing pray shout yell scream shake clench unclench
    tug twist wind unwind crank stir pour cut slice carve sew knit knead paint polish repair fix solder hammer light ignite fold unfold wrap unwrap peel type tap
    knock count sort feed pet comfort nuzzle nudge lick wag bark pant howl purr meow crane arch stiffen tense shudder flinch bite chuckle beam recognize remember
    discover blow play strum drum thread unlock flip steady cup warm sway rock fasten unfasten face see hear feel want need ask answer reply choke cough sneeze
    seem remain stay have wear hug brace strain blush lace unlace buckle sign scribble sketch dust clean wash rinse dry sharpen grind dial sprinkle water unbutton
    bend squat pluck braid comb shave chant recite bless mourn grieve suffer hesitate consider ponder compare measure weigh strike set tear dip hang snap clamp
    aim yank wince add scoop pack stack stuff tuck pin nail stamp stitch spread smear crush crumple rip crack gulp swirl spit ring honk tune scan salute clap cheer gesture
    wave shrug grimace scowl glare gape marvel beg plead argue warn thank greet nibble gnaw paw cuddle snuggle cork uncork jab""".split() for x in _cekimler(f)} | set(
    """has having humming strumming drumming wrapping unwrapping flipping tapping cupping petting wagging tugging cutting setting dipping snapping clapping pinning
    ripping scanning shrugging spitting begging ringing jabbing""".split())
# Kapalı listedeki fiille de yer değiştirilir ("leans into the storm", "is dragged across"); tersine, yol fiiliyle de yerinde iş yapılır
# ("runs his fingers along the wall", "throws both arms around her neck", "pulls the scarf tighter")
_YERINDEN = re.compile(
    r"\b(?:is|are|gets?|being) (?:\w+ly )?(?:thrown|knocked|dragged|pulled|swept|carried|lifted|pushed|flung|hurled|tossed|hauled|blown|sucked|yanked|jolted|chased|"
    r"washed|led|driven|hoisted|lowered|shoved|swallowed)\b|\bgiv\w+ chase\b|\bfoot after\b|\bstep (?:by|after) step\b|\bup the distance\b", re.I)
_YOLA = re.compile(rf"{_GIDER.pattern}|\bsqueez\w+ (?:\w+ )?(?:between|through|past|into)\b|\bpress\w* (?:on|onward|forward|ahead|through)\b|\blift(?:s|ing)? off\b|"
                   r"\bshow\w* up\b|\blean\w* into the (?:wind|storm|turn|climb)|\bturn\w* back\b|\bstrik\w+ out\b|\b(?:strain|brac|play)\w* (?:up|toward|along|across)|"
                   r"\bstretch\w* into\b|\b(?:curl|coil|wind|twist|arch|sway|spin|swirl)\w* through (?:the )?(?:\w+ )?(?:air|sky|clouds?|water|crowd|tunnel|trees)\b", re.I)
_YERINDE_IS = [(re.compile(p, re.I), y) for p, y in (
    (r"\breach(?:es|ing)? (?:out|for|up|down|over|under|behind|inside|into|across|toward)", "points"),
    (r"\bthrow(?:s|ing)? (?:(?:both|his|her|its|their) )+(?:\w+ )?arms? around\b", "hugs"),
    (r"\bbur(?:y|ies|ying) (?:his|her|its|their) (?:\w+ )?(?:face|head|nose|muzzle|snout|chin|hands?|fingers?)\b", "holds"),
    (r"\b(?:runs?|running|walks?|walking) (?:his|her|its|their|one|a) (?:\w+ )?(?:hands?|fingers?|fingertips?|thumbs?|palms?)\b", "traces"),
    (r"\b(?:pull|push|drop|slid|work)\w* (?:the|an?|his|her|its|their) (?:\w+ ){0,2}?(?:scarf|hood|coat|cloak|collar|hat|cap|blanket|sleeves?|gloves?|lever|trigger|"
     r"curtains?|cork|threads?|letter|note|coins?|keys?|ring|photo\w*|book|drawer|switch|button|bolt|pump|bellows|stone|pebble|seeds?|petals?|mask|glasses|"
     r"helmet)\b", "holds"),
    # "She passes the shuttle through the warp threads", "He pushes the saw across the plank": aleti yürütür, kendisi yürümez
    (r"\b(?:pass|thread|pull|push|draw|slid|guid|run|work|mov|press|sweep)\w* (?:the|an?|his|her|its|their) (?:[\w-]+,? ){0,2}?(?:shuttle|needle|yarn|string|cord|wire|saw|chisel|plane|file|rasp|knife|"
     r"blade|brush|comb|razor|iron|pen|quill|clay|dough|cloth|leather|linen|rag|sandpaper|spatula|rolling pin) (?:through|across|along|between|into|over|down|up|back and forth)\b"
     r"(?! (?:(?:the|an?) )?(?:[\w-]+ )?(?:hangar|runway|tarmac|airfield|fields?|forest|woods|streets?|roads?|yard|snow|mud|desert|hall|corridor|tunnel|room|doorway|crowd|village|stairs|hill)\b)", "holds"))]
_AYAK_ISI = re.compile(r"\s*(?:(?:his|her|its|their|the|both) )?(?:\w+ )?(?:legs?|foot|feet|boots|shoes|knees|hooves|paws|body|wings)\b"
                       r"(?! (?:is|are|\w+ed|dangl|trembl|shak|shiver|tuck|stiff|tens|curl)\w*)", re.I)
_TASIT = re.compile(r"\b(?:boat|ship|raft|canoe|kayak|train|tram|bus|car|truck|van|taxi|cart|wagon|carriage|sled|sleigh|bike|bicycle|motorcycle|scooter|horse|camel|"
                    r"elevator|lift|escalator|plane|helicopter|balloon|carousel|swing|rocket|spaceship|submarine)\b(?!['’]s\b)", re.I)          # "presses the cloth into the crack of the boat's hull": kayık özne değildir
_BAGLAC = re.compile(r"(\b(?:as|while|until|before|after|when)\b)|[,;:]|\b(?:and|but|then)\b", re.I)
_YARDIMCI = set("is are was keeps keep continues continue starts start begins begin tries try to can cannot finally still now both all just only then".split())
_BAKIS_ISI = re.compile(r"(?:heads|shoulders|hands|faces|eyes|noses|tears) (?:for|to|towards?|through|into|past|along|off|out|up|down|home|the|an?|him|her|it|his|at)\b")


def yerinde_duruyor(bas: str, ozel: str, ikinci: str = "") -> bool:
    """Kişi sahne boyunca olduğu yerde mi kalıyor? Her yan cümlenin öznesi bulunur; kahramanın, öteki kişinin ve bindikleri aracın fiiline
    bakılır, alevin, suyun, tozun ne yaptığına bakılmaz."""
    ad, adlar = k._ad(bas) or "character", [a for x in (bas, ikinci) for a in k.adlari(x)]
    zamir = {"he", "she", "they"} | (set() if _INSAN.search((k._cumleler(bas) or [""])[0]) else {"it"})
    canli = re.compile(rf"\b(?:{'|'.join(map(re.escape, adlar)) or ad}|{_INSANLAR}|{_MESLEK}|{'|'.join(' '.join(a for *_, a in k.HAYVANLAR).split())}|"
                       r"dog|cat|puppy|kitten|horse|bird)\b(?!['’]s)", re.I)
    surukler = re.compile(r"\b(?:knock|sweep|drag(?!on)|pull|push|hurl|carr[yi]|toss|slam|throw|yank|lift|chas|haul|suck|jolt)\w* (?:him|her|them|it|both|the "
                          rf"{re.escape(ad)})\b(?! (?:hair|hand|arm|head|face|scarf|hat|coat|sleeve|close|into (?:his|her) arms))", re.I)

    def fiil_mi(x: str) -> bool:
        return bool(re.search(r"[^s'u]s$", x)) and x not in _FIIL_DEGIL

    bulunan = False
    for c in k.olaylar(k.tek_olcek(ozel, bas)):
        for kalip, yerine in _YERINDE_IS:
            c = kalip.sub(yerine, c)
        if _YERINDEN.search(c):
            return False
        parca, ozne, asil = _BAGLAC.split(c.lower()), "esya", ""
        for sira, (yan, bagli) in enumerate(zip(parca[::2], [None, *parca[1::2]])):
            soz = re.findall(r"[a-z']+", yan.replace("’", "'"))
            if surukler.search(yan):
                return False
            ilk = next((n for n, x in enumerate(soz) if x not in _YARDIMCI and not x.endswith("ly")), None)
            if ilk is None:
                continue
            bas_soz, kalan = soz[ilk], soz[ilk + 1:]
            # ", tears on his cheeks", ", eyes wide", ", boots striking": bedenin adı fiil değildir; "and heads for the door" fiildir
            surer = sira and not bagli and (bas_soz in _YERINDE or fiil_mi(bas_soz) and not re.search(r"(?:ing|ed)$", (kalan or [""])[0])) and (
                not _BEDEN.fullmatch(bas_soz) or _BAKIS_ISI.match(" ".join(soz[ilk:])))
            if bas_soz in zamir or bas_soz == "it":
                ozne = "kisi" if bas_soz in zamir else "tasit" if _TASIT.search(c) else "esya"
            elif surer or bas_soz.endswith("ing") and not re.fullmatch(r"(?:even|morn|lightn|build|ceil|rail|str|spr|w|k|r|dur|paint|cloth|\w+th)ing", bas_soz):          # "and hugs her", "jaw set, pulling": özne bir önceki yan cümleninki
                # "He lifts the bottle, wrapped in a cloth, and walks toward the forge": araya giren sözün fiili yoktur, yürüyen yine kişidir
                ozne, kalan = (asil if surer and asil else ozne) if sira else "kisi", soz[ilk:]
            elif m := canli.search(yan):
                ozne = "esya" if re.match(r"\s*(?:an?|two|three|\w+ of)\b", yan) else "kisi"      # "a man passes behind her" kahraman değildir
                kalan = re.findall(r"[a-z']+", yan[m.end():])
                if kalan[:1] and re.fullmatch(r"beside|with|in|on|at|of|from|behind|under|near|by|inside|through|above|below|next", kalan[0]):
                    kalan = [x for x in kalan if fiil_mi(x)]
            elif _AYAK_ISI.match(yan):
                return False
            else:
                ozne, kalan = "tasit" if _TASIT.search(yan) else "esya", [x for x in soz if fiil_mi(x) or x.endswith("ing")]
            if ozne != "esya" or any(map(fiil_mi, soz)):
                asil = ozne
            if ozne == "esya":
                bulunan |= bool(re.match(rf"\s*(?:(?:his|her|its|their|both|one)(?: \w+)? {_BEDEN.pattern}|tears)\b", yan))
                continue
            fiil = next((x for x in kalan if not x.endswith("ly") and x not in _YARDIMCI), "")
            if _YOLA.search(yan):
                return False
            if fiil in _YERINDE:
                bulunan |= ozne == "kisi"
            elif (fiil_mi(fiil) or fiil.endswith("ing") or fiil and bas_soz == "they") and not (
                    ozne == "tasit" and re.match(r"(?:rock|bob|creak|sway|gleam|float)", fiil)):
                return False
    return bulunan


def son_kare_metinleri(bas: str, ozel: str, son: str, ikinci: str = "") -> list[str]:
    """Çekimin birkaç saniye sonrasını ilk kareye bakarak çizdiren metinler, deneme sırasıyla; olayı bilinmeyen ya da duran bir iş olmayan sahnede [].
    İlki sahnenin sonraki anını anlatır, ikincisi ilk karede yalnız duruşu değiştirir."""
    hepsi, ad = k.olaylar(k.tek_olcek(ozel, bas)), k._ad(bas) or "character"
    olay, ozne = hepsi[:2], re.compile(rf"(?:he|she|they|it|(?:the |both )+{re.escape(ad)})\b", re.I)
    if not bas or not olay or not all(_duran(c, ad) for n, c in enumerate(hepsi) if n < 2 or ozne.match(c)):
        return []
    kisiler = ad + (f" and the same {k._ad(ikinci)}" if ikinci else "")
    giris = SON_KARE.format(ad, kisiler)
    if k.COGUL.match(bas):
        giris = giris.replace(f"{ad} is exactly", f"{ad} are exactly")
    return [" ".join(x for x in m if x) for m in ((giris, *olay, SON_AYNI, son), (SON_DUZELT, *olay, AYNI.format(kisiler), son))]


def kayma_sorulari(bas: str) -> list[tuple[str, str | int, bool]]:
    """Yakın planın son karesine sorulur: ilk karede kadraj dışında kalan ayaklar göründüyse kamera geri çekilmiştir."""
    return [("kayma", s.format(k._ad(bas) or "character"), False) for s in KAYMA]


def notu(dogru: list[float], soru: list[tuple[str, str | int, bool]]) -> tuple[float, bool]:
    """(karenin notu, bütün eşikleri geçti mi). dogru: her sorunun doğru cevabının olasılığı."""
    return (sum(dogru) / len(dogru) if dogru else 1.0), all(p >= ESIK[tur] for p, (tur, _, _) in zip(dogru, soru))


# 15:00 videosunun 2. sahnesi (edlce93w, 2 Ocak): dört denemenin ikisinde iki köpek vardı, ikisinde yalnız iş eksikti. On yedi sorunun ortalamasında fazladan köpek notu 0,04 düşürüyor; iki köpekli kare
# 0,84 ile 0,81'i geçip videoya girdi. İzleyenin ilk bakışta gördüğü kusuru olan kare, olmayan her kareden sonra gelir.
COK_GORUNEN = frozenset(("kisi", "ikiz", "kol", "bassiz", "cins"))


def cok_gorunen(dogru: list[float], soru: list[tuple[str, str | int, bool]]) -> bool:
    """Karede fazladan kişi ya da hayvan, üçüncü kol, başsız gövde ya da cinsiyeti değişmiş kişi var mı?"""
    return any(p < ESIK[tur] for p, (tur, _, _) in zip(dogru, soru) if tur in COK_GORUNEN)


def kusur(dogru: list[float], soru: list[tuple[str, str | int, bool]]) -> int | None:
    """Eşiğinin en çok altında kalan sorunun sırası; hepsi geçtiyse None."""
    return min((i for i, p in enumerate(dogru) if p < ESIK[soru[i][0]]), key=lambda i: dogru[i] - ESIK[soru[i][0]], default=None)


def gerileyen(once: list[float], sonra: list[float], soru: list[tuple[str, str | int, bool]]) -> str:
    """Aynı sorularla ölçülen iki kareden yenisinin geri kaldığı ilk sorunun türü; yoksa "". Puan her karede biraz oynar: düşen puan ancak eşiğin
    altındaysa ya da GERILEME'den çok düştüyse sayılır. Sahnenin işi bilerek değiştiği için eylem sorulmaz."""
    return next((tur for a, b, (tur, _, _) in zip(once, sonra, soru) if tur != "eylem" and b < a and (b < ESIK[tur] or a - b > GERILEME)), "")


def kesince_bozulan(denet, kare, kesik, soru: list[tuple[str, str | int, bool]]) -> str:
    """Bütün karede doğru olup kesilmişinde yanlış çıkan ilk sorunun türü; yoksa "". Karenin eski kusuru kesmeye engel değildir. Eylemin notu
    doğru kesilen 12 karede en çok 0,27 oynadı (0,65 -> 0,38); işin kendisi kadraj dışında kalınca 0,1'in altına iniyor."""
    kalan = [x for p, x in zip(denet(kesik, soru), soru) if p < ESIK[x[0]] * (0.5 if x[0] == "eylem" else 1)] if soru else []
    return next((x[0] for p, x in zip(denet(kare, kalan), kalan) if p >= ESIK[x[0]]), "") if kalan else ""


def onarim_metni(bas: str, soru: tuple[str, str | int, bool], ikinci: str = "") -> str:
    """Kusurlu kareye bakılarak yalnız kusuru düzelttiren metin; yüz, duruş ve yer aynı kalır. Boşsa kare düzeltilmez, baştan çizilir."""
    tur, ne, _ = soru
    if ne in (6, UC_KISI, IKI_KISI_ELI) or str(ne).startswith(ODADA_TEK.split("{}")[0]):
        return ""               # üç kişiden hangisinin fazla olduğu söylenemez; "remove every other person" telefondaki babayı da siler
    ad, iki = k._ad(bas) or "character", ne in (4, KAC_KISI[2])
    if tur == "eylem":
        if '"' not in ne:
            return ""           # kayığın içindeki kişi yerinde düzeltilmez, kare baştan çizilir
        ne_olsun = f"Change the image so that it shows this: {ne[ne.index(chr(34)) + 1:-1]}"
    elif tur == "goz":
        # "Remove the other eye" iki gözü de sildi; gözün tarifi yazılmayınca kehribar göz beyaz oldu
        renk = re.sub(r"\b(?:large|big)\s+", "", m[1].strip() + " ") if (m := k.TEK_GOZ.search(bas)) and m[1] else ""
        ne_olsun = f"Replace the two eyes of the {ad} with one single large {renk}eye in the middle of its face."
    elif tur == "kimse":
        ne_olsun = f"Remove the person from the image: nobody is there. The ground and the background continue naturally where the person was. The {ad} stays exactly where it is."
        return f"{ne_olsun} {AYNI.format(ad)}".replace(" with the same face and the same clothes", "")
    elif tur == "kisi":
        # "Exactly two people, remove every other person" üç denemede üç kez fazla adamla birlikte çocuğu da sildi
        kalan = f"The {ad} and the {k._ad(ikinci)}" if ikinci else f"The two {ad}"
        ne_olsun = (f"{kalan} both stay exactly where they are. Erase only the third person." if iki else
                    f"The {ad} is the only person in the image. Remove every other person.")
    elif tur == "kol" and ne.endswith(KUS_KOLU.split("{}")[1]):
        return ""
    elif tur == "kol":
        ne_olsun = (f"The {ad} holds {re.search(r'holds (.+?)[.] Is ', ne)[1]} with both arms, both hands clasped over it. "
                    "Remove the third arm that hangs down at the side of the body.")
    elif tur == "tek" and (x := re.search(rf"\b({_SAC})s on the ", ne)):
        ne_olsun = f"The {ad} has exactly one {x[1]}. Remove the extra {x[1]}."
    elif ne == DUGME:
        palto = re.search(r"\bsingle-breasted\b[^.;,]*?\b((?:over|great|top)?coat)\b", _tarifi(bas), re.I)
        ne_olsun = (f"Change the buttons of the {ad}'s {k.giysi_sozu(_tarifi(bas).replace('single-breasted ', ''), palto[1]) if palto else 'coat'}: "
                    "the coat is single-breasted, closed by one single vertical row of buttons down the middle of the chest. Remove the second row of buttons.")
    elif tur == "ters" and re.search(r"\b(?:gloves|mittens)\?$", ne) and (biz := _gorunum(_tarifi(bas)).get("ust")) and (onun := _gorunum(ikinci).get("ust")):
        # "Remove the white gloves from the restorer" iki kişinin de eldivenini çıkardı; herkes giysisiyle anılınca yalnız kadınınki çıktı
        kim, esya = re.match(r"Is the (\w+) wearing (.+)\?", ne).groups()
        o, onun_ = ("her", "his") if kim in ("woman", "girl") else ("his", "her")
        return (f"The {kim} in {_ART.sub('the ', biz)} has bare hands with natural skin. Change only {o} hands: take the {esya} off {'her' if o == 'her' else 'him'}. "
                f"The {_cinsi(ikinci)} in {_ART.sub('the ', onun)} keeps {onun_} {esya}. Keep everything else exactly the same: the same faces, the same clothes, "
                "the same poses, the same objects, the same background and the same light.")
    elif tur in ("tur", "tek", "ikiz", "nesne", "cift", "yas", "orta", "cins", "cocuk", "iki", "ters", "bas", "uzuv", "pati", "cikan", "bacak", "bassiz", "sonuk", "yirtik", "acik", "islak", "itis"):
        # Düzeltilen kedi kanatsız, iki ayaklı bir kertenkele oldu; iki tüyden birini sildiren cümleler üç denemede ikisini de sildi; "remove the
        # other eagle" kahramanı silip kadrajın köşesindeki kanadı bıraktı, ikinci ejderhayla birlikte kahramanın tüyü de gitti
        return ""
    elif tur == "sizma":
        esya, kimde = re.match(r"Can you see the (.+?) (?:on the (.+)|in this image)\?", ne).groups()
        if not kimde:
            return f"Remove the {esya} from the image. Keep everything else exactly the same: the same camera angle, the same background and the same light."
        if (ust := _gorunum(_tarifi(bas)).get("ust")) and esya == _ARTIKEL.sub("", _sade(ust)):
            return ""           # sarılan iki kadından fırıncıya kendi giysisi istenince postacının da montu gitti
        ne_olsun = f"Remove the {esya} from the {kimde}."
    elif tur == "gorunum":
        kimde, var, nasil = re.match(r"(?:Does|Is) the (.+?) (have|wearing) (.+)\?", ne).groups()
        onun = ikinci and (_anilan(ikinci, bas) or _kim(ikinci))
        if ikinci and (onun in (_anilan(bas, ikinci), _tur(bas), ad) or kimde == onun and onun.startswith("other ")):
            return ""           # "A man in his seventies" ile "the man": "Dress the man in ..." hangisi olduğunu söylemez
        nasil = next((x for x in _gorunum(ikinci if ikinci and kimde == onun else _tarifi(bas)).values() if nasil in (x, _sade(x))), "")
        if re.search(r"\b(?:cropped|cut|trimmed|shaved|buzzed|clipped)\b", nasil):
            return ""           # "Give the man ... hair cropped short" saçı kazıdı, yüzü gençleştirdi; baştan çizilen dört karenin dördünde saç doğruydu
        if not nasil:
            return ""           # bütün düzeltme cümleleri çizimden önce kurulur: burada çıkan istisna kareleri hiç çizdirmezdi
        ne_olsun = f"{'Give' if var == 'have' else 'Dress'} the {kimde} {'' if var == 'have' else 'in '}{nasil}."
        return f"{ne_olsun} {AYNI.format(ad + (f' and the same {k._ad(ikinci)}' if ikinci else '')).replace(' and the same clothes', '')}"
    else:
        # "Both feet clearly visible in their shoes" yazınca iki ayak hep göründü ama ayakkabı altı denemenin üçünde renk değiştirdi
        uzuv, uc = ("arm", "hand") if tur == "el" else ("leg", "foot")
        ne_olsun = (f"{'Each person' if iki else f'The {ad}'} has exactly two {uzuv}s and two {'hands' if uc == 'hand' else 'feet'}. "
                    f"Remove the extra {uc} and the extra {uzuv}.")
    return f"{ne_olsun} {AYNI.format(ad + (f' and the same {k._ad(ikinci)}' if ikinci else ''))}"


# Oyuncak gibi ten ve yamuk yüz (28 Aralık, 21 portre ve 45 sahne yüzü, elle bakıldı). Plastik ten: bilerek bozulan altısı 0,91-0,96, boyalı bebek gibi
# çizilen balıkçı 0,56-0,63, doğallar en çok 0,38. Bozuk yüz: doğallar en çok 0,33, bozulanlar 0,48-0,69; yalnız sakin bakan portrede sorulur, dişini
# sıkan astronotun düzgün yüzü 0,56 aldı. Yalnız burnu soran cümle eğri burunda da 0,21'i geçmedi, "real photograph" ise gerçek yüze 0,17 dedi.
TEN = ("ten", "Does the skin of this person look like smooth plastic?", False)
BOZUK = ("bozuk", "Is the face of this person distorted or deformed?", False)
_YAPAY_TEN = re.compile(r"\b(?:android|robot|cyborg|mannequin|doll|puppet|marionette|toy|figurine|statue|hologram|mask)\w*|\b(?:porcelain|plastic|wax\w*|clay|metal\w*|chrome|"
                        r"silicone|rubber\w*|marble|glass|wooden|painted)\s+(?:skin|face|cheeks|body)\b", re.I)
_YARALI_YUZ = re.compile(r"\b(?:disfigur|deform|burn[ts]?\b|crooked|broken nose|swollen|bruis|stitch|zombie|undead|monst|mutant|alien|mask|clown|witch|crone)\w*", re.I)


def yuz_kusur_sorulari(tarif: str) -> list[tuple[str, str, bool]]:
    """Tarif plastik ten ya da bozuk yüz istiyorsa o soru sorulmaz."""
    return ([] if _YAPAY_TEN.search(tarif) else [TEN]) + ([] if _YARALI_YUZ.search(tarif) else [BOZUK])


def yuz_portre_sorulari(tarif: str) -> list[tuple[str, str | int, bool]]:
    """Yakın yüz portresinin soruları: ana karenin sorularından yüzde görünenler (cins, yaş, göz, saç, sakal), ten ve yüzün düzgünlüğü."""
    return ([x for x in ana_sorulari(tarif) if x[0] in ("cins", "cocuk", "yas", "orta", "goz") or x[0] == "gorunum" and x[1].startswith("Does ")]
            + yuz_kusur_sorulari(tarif))


# "Change only the face ... exactly the face shown" kimliği tuttururken ıslak saçı kurutup yüzü düzleştirdi; sahnenin olayını eklemek yüzü eski hâlinde bıraktı
YUZ_ONAR = ("The {} in the first image is the person of the second reference image: the same bone structure, nose, lips, jaw, eyebrows, skin and facial hair. Everything else stays exactly "
            "as in the first image: where the eyes look, the opening of the mouth, the expression, the direction and tilt of the head, the hair and how wet it is, the clothes, the other people, "
            "the light, the colors and the background.")


def yuz_onarim_metni(tarif: str) -> str:
    """Başkasına benzeyen yüzü, ikinci referans olarak verilen portredeki yüze çevirir. Kişi giysisiyle anılır: iki erkekten hangisi olduğu belli olsun."""
    ust = _gorunum(tarif).get("ust")
    return YUZ_ONAR.format((_cinsi(tarif) or k._ad(tarif) or "person") + (f" in {_ART.sub('the ', ust)}" if ust else ""))


def uzuv_kutulari(kutular: list[tuple[float, list[float], str]], w: int, h: int, tur: str = "el", esik: float | None = None) -> list[list[float]]:
    """Bulucunun kutularından görünen eller ya da ayaklar: bütün bedeni saran kutu ve aynı uzvun ikinci kutusu sayılmaz."""
    _, adlar, tur_esigi, _, en_buyuk = SAYIM[tur]
    kutular = [(puan, kutu, ad) for puan, kutu, ad in kutular
               if adlar.search(ad) and puan >= (esik or tur_esigi) and (kutu[2] - kutu[0]) * (kutu[3] - kutu[1]) <= en_buyuk * w * h]
    if any("shoe" in ad for *_, ad in kutular):         # ayakkabılı çocuğun çıplak dizi "a foot" sanıldı
        kutular = [x for x in kutular if "shoe" in x[2]]
    uzuvlar = []
    for _, kutu, _ in sorted(kutular, reverse=True):
        if all(_kesisim(kutu, u) < 0.5 * min(_alan(kutu), _alan(u)) for u in uzuvlar):
            uzuvlar.append(kutu)
    return uzuvlar


def uzuv_say(kutular: list[tuple[float, list[float], str]], w: int, h: int, tur: str = "el") -> int:
    return len(uzuv_kutulari(kutular, w, h, tur))


def _alan(kutu: list[float]) -> float:
    return (kutu[2] - kutu[0]) * (kutu[3] - kutu[1])


def _kesisim(a: list[float], b: list[float]) -> float:
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def kisi_kutulari(kutular: list[tuple[float, list[float], str]], h: int) -> list[list[float]]:
    """Bulucunun gördüğü kişiler; arkadaki ufak kişi ve aynı kişinin ikinci kutusu sayılmaz."""
    kisiler = []
    for puan, kutu, ad in sorted(kutular, reverse=True):
        if ("person" in ad and puan > 0.25 and kutu[3] - kutu[1] > 0.12 * h
                and all((k_ := _kesisim(kutu, x)) < 0.7 * (_alan(kutu) + _alan(x) - k_) for x in kisiler)):
            kisiler.append(kutu)
    return kisiler


def sahipsiz_el(eller: list[list[float]], bilekler: list[tuple[float, float, float]], ayaklar=()) -> bool:
    """Eller birer bileğe dağıtılınca biri açıkta kalıyor mu? bilekler ve ayaklar (ayak bilekleri): (x, y, güven). Yeri bilinmeyen (gizli) bilek
    her elin sahibi olabilir; ayak bileğinin ucundaki "el" dalgıcın beyaz paletidir."""
    def ucunda(el, eklem):
        x, y, _ = eklem
        return math.hypot(max(el[0] - x, 0, x - el[2]), max(el[1] - y, 0, y - el[3])) <= BILEK["uzak"] * max(el[2] - el[0], el[3] - el[1])

    eller = [el for el in eller if not any(a[2] >= BILEK["gizli"] and ucunda(el, a) for a in ayaklar)]
    yakin = [[j for j, b in enumerate(bilekler) if b[2] < BILEK["gizli"] or ucunda(el, b)] for el in eller]
    sahibi = {}

    def bagla(i: int, bakilan: set) -> bool:
        for j in yakin[i]:
            if j not in bakilan:
                bakilan.add(j)
                if j not in sahibi or bagla(sahibi[j], bakilan):
                    sahibi[j] = i
                    return True
        return False

    return not all(bagla(i, set()) for i in range(len(eller)))


def bilek_yukle(cihaz: str):
    """(görsel, kişi kutuları) -> iki ayrı kırpışta kişilerin (bilekleri, ayak bilekleri), [(x, y, güven)]. Poz modeli yoksa None: eller eskisi
    gibi yalnız sayılır."""
    try:
        import numpy as np
        import torch
        from PIL import Image
        from transformers import VitPoseForPoseEstimation

        model = VitPoseForPoseEstimation.from_pretrained(POZ_MODEL, revision=POZ_SURUM).to(cihaz).eval()
        orta, yayilim = (torch.tensor(x, device=cihaz).view(3, 1, 1) for x in ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]))
    except Exception as exc:
        print(f"[otonom_denetci] bilekler ölçülmeyecek: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
        return None

    def olc(g, kisiler: list[list[float]]) -> list[tuple[list, list]]:
        yer, kesik = [], []
        for pay in (1.25, 1.1):             # raslantıyla yanlış ele oturan bilek öteki kırpışta yerini buluyor: tek kırpış 9 karenin 5'ini yakaladı
            for x0, y0, x1, y1 in kisiler:
                en = pay * max(x1 - x0, 0.75 * (y1 - y0))
                x, y, boy = (x0 + x1 - en) / 2, (y0 + y1 - en / 0.75) / 2, en / 0.75
                yer.append((x, y, en, boy))
                kesik.append(np.asarray(g.crop((round(x), round(y), round(x + en), round(y + boy))).resize((192, 256), Image.Resampling.BICUBIC)))
        girdi = (torch.from_numpy(np.stack(kesik)).to(cihaz).permute(0, 3, 1, 2) / 255 - orta) / yayilim
        isi = model(pixel_values=girdi, dataset_index=torch.zeros(len(girdi), dtype=torch.long, device=cihaz)).heatmaps[:, [9, 10, 15, 16]]    # COCO sırası
        guven, nerede = (t.tolist() for t in isi.flatten(2).max(-1))
        satir, sutun = isi.shape[-2:]
        hepsi = [[(x + (n % sutun + 0.5) / sutun * en, y + (n // sutun + 0.5) / satir * boy, p) for n, p in zip(*kisi)]
                 for (x, y, en, boy), *kisi in zip(yer, nerede, guven)]
        return [tuple([p for kisi in hepsi[i:i + len(kisiler)] for p in kisi[uc]] for uc in (slice(2), slice(2, 4))) for i in range(0, len(hepsi), len(kisiler))]

    return olc


def _goren_model(cihaz: str):
    import torch
    from transformers import AutoModelForImageTextToText, AutoProcessor

    return (AutoProcessor.from_pretrained(MODEL, revision=MODEL_SURUM),
            AutoModelForImageTextToText.from_pretrained(MODEL, revision=MODEL_SURUM, dtype=torch.bfloat16).to(cihaz).eval())


def _modeller(cihaz: str):
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

    return (*_goren_model(cihaz),
            AutoProcessor.from_pretrained(EL_MODEL, revision=EL_SURUM),
            AutoModelForZeroShotObjectDetection.from_pretrained(EL_MODEL, revision=EL_SURUM).to(cihaz).eval())


def _evet_mi(isle, model, cihaz: str):
    """(görsel, soru) -> gören modelin "evet" deme olasılığı. torch.inference_mode içinde çağrılır."""
    evet, hayir = ([isle.tokenizer.encode(x, add_special_tokens=False)[0] for x in (y, y.lower(), " " + y)] for y in ("Yes", "No"))

    def evet_mi(g, soru: str) -> float:
        mesaj = [{"role": "user", "content": [{"type": "image", "image": g}, {"type": "text", "text": soru + " Answer with one word: Yes or No."}]}]
        girdi = isle.apply_chat_template(mesaj, tokenize=True, add_generation_prompt=True, return_dict=True, return_tensors="pt",
                                         enable_thinking=False).to(cihaz)
        p = model(**girdi).logits[0, -1].float().softmax(-1)
        e, h = p[evet].sum().item(), p[hayir].sum().item()
        return e / (e + h + 1e-9)

    return evet_mi


def goz_yukle(cihaz: str):
    """Yalnız gören model, el bulucu olmadan: (görsel, soru) -> "evet" olasılığı (otonom_klip_goz)."""
    import torch

    evet_mi = _evet_mi(*_goren_model(cihaz), cihaz)

    def bak(g, soru: str) -> float:
        kucuk = g.convert("RGB")
        kucuk.thumbnail(KENAR)
        with torch.inference_mode():
            return evet_mi(kucuk, soru)
    return bak


def denetci_yukle(cihaz: str):
    """(görsel, sorular) -> [doğru cevabın olasılığı]; modeller diskte yoksa ya da açılamazsa None."""
    try:
        import torch

        isle, model, el_isle, el_model = _modeller(cihaz)
        evet_mi = _evet_mi(isle, model, cihaz)
    except Exception as exc:
        print(f"[otonom_denetci] denetim atlandı: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
        return None

    def bul(g, metin: str, ad_esigi: float = 0.2) -> list[tuple[float, list[float], str]]:
        girdi = el_isle(images=g, text=metin, return_tensors="pt").to(cihaz)
        r = el_isle.post_process_grounded_object_detection(el_model(**girdi), girdi.input_ids, threshold=0.2, text_threshold=ad_esigi,
                                                           target_sizes=[g.size[::-1]])[0]
        return list(zip(r["scores"].tolist(), r["boxes"].tolist(), r["text_labels"]))

    bilekci = functools.cache(lambda: bilek_yukle(cihaz))       # elleri sayılan ilk karede açılır

    def uzuv_dogru(g, tur: str, en_cok: int, bilekten: bool | str) -> bool:
        kutular = bul(g, PATILI_METIN if bilekten == PATILI else SAYIM[tur][0], SAYIM[tur][3])
        if uzuv_say(kutular, *g.size, tur) > en_cok:
            return False
        kisiler = kisi_kutulari(kutular, g.height) if tur == "el" and bilekten else []
        if not kisiler or 2 * len(kisiler) != en_cok or not bilekci():      # kişi sayısı tutmuyorsa hangi elin kimin olduğu bilinmez
            return True
        # Kişinin kutusu dışındaki el onun değildir: robotun kendi eli, tezgâhtaki balıkların kuyrukları
        eller = [(a, b, c, e) for a, b, c, e in uzuv_kutulari([x for x in kutular if "person" not in x[2]], *g.size, tur, BILEK["el"])
                 if any(x0 <= (a + c) / 2 <= x1 and y0 <= (b + e) / 2 <= y1 for x0, y0, x1, y1 in kisiler)]
        try:
            return not any(sahipsiz_el(eller, *uclar) for uclar in bilekci()(g, kisiler))
        except Exception as exc:        # ek ölçüm düşerse bütün denetim onunla düşmesin
            print(f"[otonom_denetci] bilekler ölçülemedi: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
            return True

    def sor(gorsel, soru: list[tuple[str, str | int, bool]]) -> list[float]:
        g = gorsel.convert("RGB")
        kucuk = g.copy()
        kucuk.thumbnail(KENAR)
        dogru = []
        with torch.inference_mode():
            for tur, s, evet in soru:
                if tur in SAYIM:
                    dogru.append(float(uzuv_dogru(g, tur, s, evet)))
                else:
                    p = evet_mi(kucuk, s)
                    for oteki in baska_soz(s.partition('"')[2].rstrip('"')) if tur == "eylem" else ():
                        if p < ESIK[tur]:
                            p = max(p, evet_mi(kucuk, EYLEM.format(oteki)))
                    dogru.append(p if evet else 1 - p)
        return dogru

    def kutular(gorsel, metin: str) -> list[tuple[float, list[float]]]:
        with torch.inference_mode():
            return [(p, kutu) for p, kutu, _ in bul(gorsel.convert("RGB"), metin)]

    def eller(gorsel) -> list[list[float]]:
        """Karedeki kişilerin görünen elleri, büyükten küçüğe. Kişinin kutusunda olmayan (robotun, heykelin eli) ve ucunda bileği görünmeyen
        (kucaktaki köpeğin patisi) sayılmaz; poz modeli yoksa bileğe bakılmaz."""
        g = gorsel.convert("RGB")
        with torch.inference_mode():
            bulunan = bul(g, SAYIM["el"][0], SAYIM["el"][3])
            kisiler = kisi_kutulari(bulunan, g.height)
            gorunen = [x for x in uzuv_kutulari(bulunan, *g.size, "el")
                       if any(a <= (x[0] + x[2]) / 2 <= c and b <= (x[1] + x[3]) / 2 <= e for a, b, c, e in kisiler)]
            uclar = bilekci()(g, kisiler)[0][0] if gorunen and bilekci() else None

        def bilekte(x):
            return any(guven >= BILEK["gizli"] and math.dist((bx, by), ((x[0] + x[2]) / 2, (x[1] + x[3]) / 2)) <= 1.5 * max(x[2] - x[0], x[3] - x[1])
                       for bx, by, guven in uclar)
        return sorted((x for x in gorunen if uclar is None or bilekte(x)), key=_alan, reverse=True)

    sor.kutular, sor.eller = kutular, eller         # otonom_kareler yüzün, eşyanın ve ellerin yerini buradan öğrenir
    return sor
