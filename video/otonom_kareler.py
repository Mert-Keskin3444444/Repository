"""Mert Engine — sahnelerin ilk karelerini TEK bir ana görselden türetir (FLUX.2 klein 4B, Apache 2.0).

Wan her sahneyi yalnız metinden üretince aynı tarif bile her seferinde başka yer, başka nesne ve başka ışık
veriyor. Burada önce kahramanı, ana nesneyi ve mekânı birlikte gösteren bir ana görsel çizilir; her sahnenin ilk
karesi bu görsele BAKILARAK yeni bir çekim olarak üretilir. otonom_render her sahneyi kendi karesinden başlatır.

Kendi Python ortamında çalışır (gorsel_kurulum.sh): Wan ortamının paket sürümlerine dokunmaz.
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import re
import time
import zlib

BASLADI = time.monotonic()      # programın açılışı: --sure bundan sayılır
SURELER: dict[str, float] = {}  # hangi iş kaç saniye sürdü (nota yazılır): kare adımı videonun beşte biri, nerede geçtiği bilinmiyordu


class Sureli:
    """Bir modelin ya da işlevin her çağrısını SURELER'e yazar; geri kalan her şeyi olduğu gibi durur."""

    def __init__(self, asil, ad: str):
        self._asil, self._ad = asil, ad

    def __call__(self, *a, **k):
        bas = time.monotonic()
        try:
            return self._asil(*a, **k)
        finally:
            SURELER[self._ad] = SURELER.get(self._ad, 0.0) + time.monotonic() - bas

    def __getattr__(self, ad: str):
        return Sureli(x, self._ad) if callable(x := getattr(self._asil, ad)) else x


def sure_dokumu(toplam: float) -> dict[str, int]:
    """{"klein": 120, ..., "öteki": 15}: ölçülen işler ve toplamdan geriye kalan, saniye."""
    return {ad: round(x) for ad, x in [*SURELER.items(), ("öteki", max(0.0, toplam - sum(SURELER.values())))] if round(x)}
SURE_PAYI = 90                  # saniye: son denemenin uzaması ve kayıt
INSAN_MI = "Is this the face of a human?"     # hayvanlı sahnede yüzü yakından çizilmeden önce kırpığa sorulur
INSAN_ESIK = 0.25               # köpek, kedi, tilki, kuş, maymun, robot en çok 0,04; bulanık ve kaymış insan yüzleri 0,68-0,95, plastik olanlar 0,53-0,59

MODEL = "black-forest-labs/FLUX.2-klein-4B"
MODEL_SURUM = "e7b7dc27f91deacad38e78976d1f2b499d76a294"
OLCER = "facebook/dinov2-base"
OLCER_SURUM = "f9e44c814b77203eaa57a6bdbbd535f21ede1415"
ADIM = 4                    # model 4 adıma damıtılmış
# DINOv2 benzerliği (ana görsel - sahne). Birbirini tutmayan eski test videosu 0,21-0,33. Doğru çizilmiş yüz yakını 0,48,
# arkasında dalga yükselen sahne 0,39-0,42 çıktı: sınır 0,55 iken bunlar elenip ana görselin duruşunu kopyalayan kare seçiliyordu.
# Üst sınır: ana görselin kopyası, yeni çekim sayılmaz. Aynı cepheden duruşu tekrarlayan kareler 0,94-0,99, duruşu
# gerçekten değişenler (ana görselde duran, sahnede koşan kurt dahil) en çok 0,92 çıktı (24 Aralık ölçümü).
KABUL = (0.35, 0.93)
# Ayrıntı planı (yalnız kart, pati, çizme, ip) ana görsele doğru çizilince 0,07-0,36 benzedi; kahramanı da gösteren yanlışlar
# 0,42-0,83. Sınır bilerek altta: doğru kare boşuna bir kez daha çizilebilir ama yanlış kare videoya girmez.
AYRINTI_KABUL = (0.0, 0.40)
# Son karenin ilk karesine en az benzerliği. Kopya buradan anlaşılmaz: eşyası çok bir dükkânda gözyaşı akıp yüzü düşen kare 0,974, kopyalar
# 0,980-0,995 çıktı (25 Aralık). Kopya, kişinin değişen parçalarından anlaşılır (degisen): kopyalarda 0,02-0,04, ötekilerde en az 0,11;
# oturan tilkinin 0,29'luk karesiyle çizilen klip gerçek kartta donmadı.
SON_KABUL, DEGISIM = 0.60, 0.08
# Son karenin arka planı ilk kareyle aynı olduğu için akan şey de o şekle bağlanır: balıkçı klibinde deniz dondu, köpük ilk karedeki yerine
# döndü (25 Aralık, gerçek kart). Bu sözlerin geçtiği sahnede son kare çizilmez; mekânı orada kamera kilidi tutar.
# Stile (son cümle) bakılmaz: "soft volumetric fog", "window and fire light" yazan tarzda hiçbir sahnede çizilmezdi.
_AKAN = re.compile(
    r"\b(?:(?:under|flood)?waters?|waterfalls?|seas?|sea(?:side|shores?)|oceans?|waves?|surf|foam\w*|tides?|shores?|beach(?:es)?|"
    r"harbou?rs?|river(?:s|banks?|sides?)?|lake(?:s|side|shores?)?|ponds?|streams?|creeks?|canals?|fountains?|rapids|rain(?:s|y|ing|drops?|fall|storms?)?|drizzl\w+|snow(?:s|y|ing|fall|flakes?|storms?)?|blizzard|storm\w*|"
    r"hail|sandstorm|fires?|fireplace|bonfires?|campfires?|flames?|torch(?:es)?|lava|smoke|smok(?:y|ing)|steam(?:s|y|ing)?|"
    r"drip(?:s|ping)|boil(?:s|ing)|candles?|candlelight|fog|foggy|mist|misty|traffic|crowds?|flags?)\b(?!-(?:white|green|blue|red|gr[ae]y|colou?red)\b)", re.I)
# Son karede yerinde duran arka plan parçalarının oranı (yerinde). Mekânı doğru sekiz karede 0,71-1,00, klipte binayı kaydıran karede 0,00,
# öteki kayıklarda en çok 0,31 (25 Aralık, 17 çizim).
YER_KABUL = 0.70
# İki yanda ilk karede düz (gök, sis) olup son karede dokulu çıkan parçaların oranı bunu geçerse kadraja yeni bir şey girmiştir.
YENI_DOKU = 0.10

# Burada el, kol gibi uzuv adı GEÇMESİN, olumsuz kalıpta bile: "nesne elinde" ve "no human hands" yazınca model baykuşa insan
# eli çizdi, uzuv adı geçmeyen bu olumlu tarifte iki kanat ve iki pençe çıktı (23 Aralık denemeleri).
ANATOMI = ("Anatomically correct body exactly as this species exists in nature, in its natural posture, with the correct number "
           "of limbs, each growing from the body.")
# Robotta, oyuncakta ve heykelde ANATOMI insan bedeni çağırıyordu: "small round robot" bacaklı, uzun boylu bir insan gibi çizildi, bu
# cümleyle aynı tohumda küçük ve yuvarlak çıktı (24 Aralık denemesi). Cümle hiçbir parçanın adını anmaz, andığı parça çiziliyor.
MAKINE = "The body is built exactly as described: the same overall shape and size, the same number of parts, each part in its own place."
MAKINELER = re.compile(r"\b(?:robots?|automaton|drone|(?-i:rover)|space\s+probe|machine|mechanical|clockwork|wind-?up|toy|statue|doll|puppet|scarecrow|snowman|gingerbread|nutcracker|marionette|mannequin|figurine|"
                       r"chess\s+(?:king|queen|knight|bishop|rook|pawn|piece))\b", re.I)
# "One glowing amber eye" yazan robota iki göz çizildi; yeri söylenince iki tarifte de tek göz çıktı
TEK_GOZ = re.compile(r"\b(?:one single|a single|one)((?:\s+(?!(?:eye|and|or|with|of|on|over|in|into|to|at|from|under|near|across|its|his|her|the|an?)\b)[\w-]+){0,5})\s+eye\b"
                     r"(?!\s+(?:closed|shut|missing|covered|open|dark))(\s+in the (?:middle|cent))?", re.I)
# Eylemin "ilk anı" istenince kahraman ana görseldeki dik duruşu kopyalıyor, poz veriyordu: kare eylemin ortasından.
DOGAL = ("The character is caught unposed in mid-action: body turned toward the action, weight shifting, gaze on what is happening "
         "in the scene.")
# Duran sahnede DOGAL'ın yerine: "in mid-action, weight shifting" yazınca kediye sarılan kız iki denemede iki kez yürürken ya da koşarken,
# iskelenin kenarında oturan adam diz üstünde hamle yaparken çizildi; bu cümleyle ikisi de doğal oturdu (24 Aralık denemesi).
DURGUN = ("The character is caught unposed in a quiet moment, settled in place with relaxed, natural weight, gaze on what is happening "
          "in the scene.")
_OTURUR = re.compile(r"\b(?:sits?|sat|sitting|seats?|seated|rest(?:s|ing|ed)?|sleep\w*|asleep|(?:he|she|they|man|woman|boy|girl|child)\s+(?:\w+ly\s+)?lies|lying|kneel\w*|knelt|crouch\w*|squat\w*|lean(?:s|ing|ed)|perch\w*|"
                     r"slump\w*|curl(?:s|ed|ing)\s+up|hug\w*|embrac\w*|cuddl\w*|cradl\w*|rid(?:es|ing)|armchair|wheelchair|chair|stool|sofa|couch|throne|saddle|lap|bed|steering\s+wheel|cockpit|driv(?:es|ing|er['’]s)|"
                     r"row(?:s|ing|boat))\b", re.I)
_DURAN = (r"(?:hugs?|embraces?|cradles?|cuddles?|sits?(?!\s+(?:back\s+)?up)|stands?(?!\s+(?:(?:back\s+)?up|to\s+\w+\s+feet|on\s+the\s+pedals))|"
          r"sleeps?|rests?|waits?|listens?|stares?|gazes?|watch(?:es)?|smiles?)\b")
# Yere yığılan, yatan kahraman: "the whole figure fills most of the height of the frame, in mid-motion" cümlesiyle yedi çizimin yedisinde biri
# ayakta biri yerde iki tilki çıktı; "exactly one fox kit" yetmedi. Olay en başa alınıp yatan kadraj istenince tek tilki yattı (25 Aralık).
# "The rival collapses on the slick track": pist listede yoktu, biri ayakta biri yerde iki koşucu çizildi (31 Aralık)
_YATILAN = (r"(?:ground|floor|earth|sand|snow|mud|grass|ice|dirt|deck|pavement|stones?|rocks?|cobblestones|bed|couch|sofa|(?:race)?track|"
            r"asphalt|concrete|tarmac|road|street|sidewalk|gravel|beach|lawn|field|path|trail)\b(?!\s+(?:bench|steps?|stairs?|ledge|wall|throne|seat|chair)\b)")
_YATAN = (rf"(?:lies?\b(?!\s+(?:to|about|in\s+(?:wait|ambush))\b)|sleeps?\b|sprawls?\b|faints?\b|passes\s+out\b|curls?\s+up\s+(?:on|beside|next)\b|collapses?\b(?=\s*(?:[.,]|$)|\s+face)|"
          rf"(?:(?:collapses?|crumples?|slumps?|falls?|topples?)\s+(?:on|onto|to|in(?:to)?)\s+(?:(?:the|his|her|its)\s+)?(?:[\w-]+\s+){{0,2}}{_YATILAN}|(?:collapses?|slumps?|falls?|topples?)\s+(?:on|onto)\s+(?:his|her|its)\s+(?:side|back|belly|stomach)\b|(?:falls?|drops?)\s+(?:flat|face[- ]down)\b))")
_KALKAR = re.compile(r"\b(?:then|before|and|but)\s+(?:\w+ly\s+)?(?:rises?|gets?|stands?|leaps?|jumps?|springs?|scrambles?|crawls?|rolls?|runs?|pushes|slides?|tumbles?|skids?|sinks?)\b|"
                     # Ayakta, oturarak, asılı ya da havada uyuyan ve kucağa düşen yere yatmaz
                     r"\b(?:standing|upright|sitting|upside down|hang(?:s|ing)|perched|float(?:s|ing)|weightless|seat|saddle|desk|chair|catch(?:es)?|caught)\b|"
                     r"\bagainst (?:a|the|his|her|its) (?:[\w-]+ ){0,2}(?:wall|window|door|tree|trunk|post|pillar|rock|boulder|crate|railing)\b", re.I)
_SUDA = r"(?:surf|water|shallows|waves|bath(?:tub)?|tub|pool|puddle|seabed|sea ?floor|reef|underwater)"
YATAN_KADRAJ = "Wide low frame: the character lies {}, the whole body visible, with open space above."
YATAN_DOGAL = "The character lies {} with the full weight of the body resting on it."
# Yere yakın ilerleyen hayvan aynı kadrajda ikilenir: "crawls low, its belly close to the ground" biri çömelen biri zıplayan iki tilki çizdirdi.
# İnsanda gerekmez, dizlerinin üstünde sürünen adam tek ve doğru çıktı.
_ALCAK = (r"(?:(?:crawl|creep|slink|slither|prowl|stalk)s?|crouch(?:es)?|flattens?\s+(?:itself|himself|herself|its\s+body)|squeezes?\s+(?:under|through|beneath)|"
          r"ducks?\s+(?:under|down|low|behind|beneath))\b")
ALCAK_KADRAJ = "Wide low frame: the character keeps its body low and close to the ground, the whole body visible, with open space above."
ALCAK_DOGAL = "The character is caught unposed in mid-action, its body low and close to the ground, gaze on what is happening in the scene."
# Duran sahneyi bozmayan ikinci işler. Aynı cümlede bunların dışında bir iş varsa sahne hareketlidir: hareketli fiilleri tek tek saymak
# yetmedi ("stands at the wheel, turning it hard", "waits for the wave, then bolts" durgun sanılıyordu).
_SAKIN = (r"(?:smil|look|gaz|star|watch|hold|hugg?|embrac|cradl|cuddl|sitt?|stand|sleep|rest|wait|listen|lean|read|think|breath|clos|sigh|whisper|"
          r"hum|nodd?|blink|sipp?|clutch|clasp|cupp?|kneel|crouch|press|bur[iy]|nestl|admir|study|studi|dream|doz|pray|warm|wear|fac|strok|pett?|"
          r"sett?|shin|glow|flicker|burn|drift|lapp|shimmer|glisten|glint|sparkl|hover|fill)(?:e?s|ing)\b")
_BASKA_IS = re.compile(
    rf"(?<!\bthe )(?<!\ba )(?<!\ban )\b(?!{_SAKIN}|(?:even|morn|dur|some|any|every|no|str|cloth)?(?:th)?ing\b)[a-z]+ing\b"
    rf"|(?:,|\b(?:and|then|but|he|she|they|it))\s+(?:\w+ly\s+)?(?!{_SAKIN}|(?:his|its|this|across|towards|always|is|has|was)\b)[a-z]+s\b"
    rf"|\bas\s+(?:the|an?|his|her|their)\s+(?:[\w-]+\s+){{1,3}}?(?!{_SAKIN})[a-z]+s\b"
    r"|\b(?:tiptoes?|brac(?:es|ed)|balanc(?:es|ed)|one\s+(?:leg|foot)|(?:ready|about|starts?|begins?|tries)\s+to|mid-\w+|raised|drawn|whole\s+weight|"
    r"lean(?:s|ing)\s+(?:hard|back|into)|(?:gallop|speed|mov|rac|rush|roll|sink|rock|sway|fall|collaps|charg)ing|full\s+(?:gallop|speed)|"
    r"(?:is|are|was|gets?)\s+\w+(?:ed|pt|wn))\b|;", re.I)
# "sits on the path and lifts its nose toward a firefly": yalnız baş ya da bakış oynar, beden durur
_BAS_OYNAR = re.compile(r"\b(?:lift|tilt|turn|lower|bow|rais|tip)(?:e?s|p?ing)\s+(?:his|her|its|their)\s+(?:\w+\s+)?(?:head|nose|eyes|chin|face|gaze)\b",
                        re.I)
# Hayvan kahraman: "muscular body, chest covered in armor" yazan kartal insan gövdeli ve kollu çizildi, ANATOMI bunu önlemedi.
# Bu cümle promptun BAŞINDA olunca aynı tarifle, aynı tohumla gerçek kuş bedeni çıktı (24 Aralık denemesi).
GERCEK = ("A real living {ad}{doga}, a true {ad}: the body, proportions and posture of a living {ad}{durus}, covered in "
          "{ortu}.")
# Ayağında halka olan kartal, "strapped" yazınca koşum takımıyla; yakın planda "clearly visible" yazınca pençesini el gibi kaldırıp
# halkayı gösterirken çizildi: bağ yalnız zırh gibi giysilerde istenir, yakın planda giysi hiç anılmaz.
GIYSI = " What it wears is small and clearly visible{bag} over the {ortu}."
# "A hatchling sea turtle ... a true turtle" altı karede de yetişkin kaplumbağa çizdirdi; "a true hatchling turtle" ve "no longer than a finger, soft body of
# a newborn" kabuğu küçülttü ama yavruya benzetmedi. Baş, kabuk ve yüzgecin oranı ile iri kum yazılınca yavru oldu (gemma_2_doga, 26 Aralık).
YENI_KAPLUMBAGA = ("Macro photograph of a newborn {tur} hatchling, five centimeters long, its head nearly as wide as its soft shell"
                   "{yuzgec}{kum}.")
BAGLI = re.compile(r"\b(?:armou?r\w*|harness|saddle|vest|jacket|plates?|satchel|bag|strap\w*)\b", re.I)
GIYINIK = re.compile(r"\b(?:wear\w*|armou?r\w*|scar[fv]\w*|cloak|cape|(?<!glossy )(?<!thick )(?<!winter )(?<!fur )coat|jacket|vest|collar|harness|saddle|necklace|pendant|anklet|"
                     r"hat|helmet|crown|goggles|bandana|ribbon|bag|satchel|strap\w*|belt|plates?)\b", re.I)
# Zırhlı kartal ana karede etekli, kemerli bir insan bedeniyle çizildi, öteki sahneler onu kopyaladı (0sv9t17v). Bu sözle iki tohumda da eğik sırtlı,
# kuyruklu kuş oldu. Yalnız zırh, koşum gibi giysilerde yazılır: pelerinli baykuşun pelerini kanadına karışıp kayboldu.
# Pelerini sırtında ayrı kumaş diye anlatan cümle de yazılmaz: duran baykuşta pelerin düzeldi ama kanadını kaldırınca kanat üç karenin üçünde insan koluna döndü.
KUS_DURUSU = ", standing on its two scaled legs, its back sloping down to the tail feathers"
# Bu tarzlarda hayvan çizgi film kahramanıdır, giyinik ve insansı olabilir: gerçek beden istenmez.
CIZIM = re.compile(r"animat|anime|miniature|cartoon|claymation|pixar", re.I)
# Yakın planda gagasıyla tel çeken kartala, teli tutan eldivenli bir el çizildi (dokuz denemede dokuz). Bu ekle iki denemenin birinde düzeldi.
TUTAR = {"feathers": ", holding things only with its beak, both wings at its sides", "fur": ", holding things only with its jaws",
         "scales": ", holding things only with its jaws"}
# Yalnız fiilin çekimleri: "drag\w*" "dragon"u, "bit\w*" "bitter"ı, "hold\w*" "holder"ı da tutar
TUTUS = re.compile(r"\b(?:(?:pull|clutch|lift|pick|snatch|yank)(?:s|es|ed|ing)?|(?:tug|grip|grab|clamp|drag)(?:s|[gpb]?ed|[gpb]?ing)?|holds?|holding|held|"
                   r"carr(?:y|ies|ied|ying)|bit(?:es?|ing|ten)?|tears?|tearing|tore)\b", re.I)
# "The camera pulls back", "It lifts its wing", "talons grip the stone", "keeping the chick lifted off the ice", "snatches the boy with its talons":
# ağızda bir şey yoktur, cümle yazılırsa model gagaya bir şey koyar
_UZVU = (r"(?:head|neck|wings?|tail|ears?|paws?|flippers?|beak|bill|muzzle|snout|chin|eyes?|feathers|belly|chest|body|legs?|foot|feet|claws?|talons?|"
         r"nose|gaze|breath|shoulders?|back|lips?|jaws?|crest|ground|balance)")
_AYAKLA_TUTAR = re.compile(r"\b(?:with|in|by|between|on)\s+(?:its|his|her|both|two)\s+(?:[\w-]+\s+){0,2}(?:talons?|claws?|paws?|feet|foot|wings?(?!\s+folded)|back)\b", re.I)
_TUTAN_BASKA = re.compile(r"\b(?:camera|lens|talons?|claws?|paws?|feet|wings?)\s+(?:\w+ly\s+)?$", re.I)
_TUTULAN_YOK = re.compile(rf"\s+(?:(?:up|down|out)\s+)?(?:(?:its|his|her|their)\s+(?:own\s+)?(?:[\w-]+\s+){{0,2}}{_UZVU}|itself|himself|herself|"
                          r"still|steady|back|away|off|clear|from|forward|ahead)\b", re.I)
YAVRU = {"cub", "pup", "chick", "calf", "kit", "kid", "duckling", "owlet", "eaglet", "hatchling"}
HAYVANLAR = (
    ("feathers", "", "eagle hawk falcon owl raven crow parrot swan pigeon dove sparrow seagull gull crane heron stork penguin robin "
     "vulture magpie rooster hen duck goose peacock hummingbird finch canary macaw toucan pelican flamingo chicken chick duckling ostrich kingfisher woodpecker nightingale "
     "albatross emu quail pheasant wren bird songbird parakeet osprey blackbird bluebird cockatoo cockatiel budgie lovebird goldfinch kestrel hoopoe condor puffin partridge "
     "cuckoo starling jackdaw egret ibis cormorant buzzard hornbill turkey "
     "cygnet gosling petrel skua guillemot bittern kookaburra cockerel bantam dodo frigatebird "
     "shoebill cassowary gander loon grouse spoonbill oystercatcher curlew lapwing sandpiper tern gannet quetzal oriole mynah myna lyrebird roadrunner bullfinch chaffinch nuthatch thrush plover lorikeet "
     "toucanet wagtail chickadee siskin linnet skylark nightjar corncrake woodcock avocet jacana moorhen mallard wigeon eider merganser guineafowl peahen peafowl hoatzin secretarybird"),
    ("fur", ", standing on all fours", "wolf fox dog sheepdog wolfdog bulldog colt filly heifer vixen leveret bullock zebu dromedary gnu hartebeest eland springbok bushpig genet hyrax ratel dhole numbat bilby "
     "bandicoot loris bushbaby puppy cat kitten lion lioness tiger tigress bear horse stallion mare foal deer stag "
     "doe fawn rabbit hare mouse rat squirrel hedgehog leopard panther cheetah lynx badger otter raccoon goat sheep ram lamb cow bull "
     "bison camel donkey hyena jackal coyote husky moose elk pony mule llama alpaca buffalo reindeer antelope gazelle calf hamster gerbil chipmunk weasel ferret skunk "
     "beaver poodle terrier corgi jaguar cougar puma dingo ewe ox yak wombat meerkat mongoose opossum possum anteater platypus "
     # "the shoebill, a tall grey shoebill", "the marmot, a fat brown marmot" (1 Ocak): hayvan sayılmıyor, "the bird" ve "the animal" tanınmıyor, kişi sorusu düşüyordu
     "okapi tapir capybara wallaby quokka ibex chamois mouflon markhor vicuna guanaco saiga oryx impala kudu wildebeest caribou bobcat caracal serval ocelot marmot gopher chinchilla marten stoat "
     "wolverine dormouse vole lemming polecat fennec jackrabbit pika coati civet aardvark warthog "
     "tanuki jerboa muskrat nutria quoll aardwolf hog peccary burro hinny tamarin shrew nyala duiker gerenuk steenbok waterbuck reedbuck blackbuck nilgai gaur banteng tahr muntjac chital sambar wapiti"),
    # Duruşu yazılmaz: "low horizontal body on four clawed legs" sahneye ikinci, küçük bir ejderha çizdirdi
    ("scales", "", "dragon lizard crocodile alligator gecko iguana chameleon skink caiman gharial tuatara"),
    ("leathery skin under a hard shell", "", "turtle tortoise"),
)

# "A golden retriever", "An orange tabby", "A barn swallow": cins adıyla yazılan hayvan hayvan sayılmıyor, ağız, pati ve gaga kuralları işlemiyordu; "A German
# shepherd" ise mesleğinden insan sayılıyordu (29 Aralık). Türün adı cinsin ardına yazılır: "A golden retriever dog".
_CINSI = r"(?:(?:golden|labrador|flat-coated)\s+)?retriever|labrador|(?:border\s+)?collie|beagle|dachshund|dalmatian|greyhound|(?:cocker\s+|springer\s+)?spaniel|bloodhound|wolfhound|foxhound|" \
         r"deerhound|basset|kangal|mongrel|mutt|rottweiler|bulldog|chihuahua|malamute|samoyed|whippet|schnauzer|doberman|pinscher|mastiff|pomeranian|weimaraner|vizsla|malinois|" \
         r"sheepdog|wolfdog|pug(?!\s+nose)|akita|shiba(?:\s+inu)?|pit\s?bull|great\s+dane|(?:saint|st\.?)\s+bernard|(?:irish|english|gordon)\s+setter|" \
         r"(?:german|belgian|dutch|australian|anatolian)\s+shepherd|(?<=\bold\s)hound|(?<=\bhunting\s)hound"
# "A young Anatolian shepherd of nineteen, thin black mustache, wearing a felt cloak" (yayladaki çoban, 1 Ocak): çoban köpek sanılıp "The dog dog plays the flute" yazılıyordu
_INSAN_COBAN = re.compile(r"\b(?:german|belgian|dutch|australian|anatolian)\s+shepherd\b[^.]*?\b(?:shirt|trousers|pants|robe|tunic|cloak|dress|skirt|sandals|shoes|jeans|sweater|jacket|apron|beard(?:ed)?|"
                          r"mou?stached?|braids?|hands?|turban|headscarf|kepenek|(?:early|mid|late)?[\s-]*(?:teens|twenties|thirties|forties|fifties|sixties|seventies|eighties)|"
                          r"of\s+(?:about\s+)?(?:ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|(?:twen|thir|for|fif|six|seven|eigh|nine)ty(?:-\w+)?|[1-9]\d))\b", re.I)
_CINS_ARDI = (r"(?=\s*(?:[,.;!?]|$|['’]s\b)|\s+(?:with|who|that|which|whose|named|called|is|was|has|and|or|but|as|while|in|on|at|from|of|to|into|onto|under|over|beside|behind|near|through|across|"
              r"along|against|wearing|(?:\w+ly\s+)?\w*[^\Ws]s)\b)")
CINSLER = (
    (re.compile(rf"\b(?<!\bin\s)(?<!\bnear\s)(?<!\bof\s)(?<!\bfrom\s)(?<!\boutside\s)({_CINSI}){_CINS_ARDI}", re.I), lambda m: m[1] if m[1].lower().endswith("dog") else f"{m[1]} dog"),           # "a village near Akita" kenttir
    (re.compile(rf"\b((?<=\ba\s)siamese|(?<=\bthe\s)siamese|tabby|calico|(?<!\bthe\s)tomcat|maine\s+coon|ragdoll\b(?=[^.]*\b(?:cat|fur|whiskers|paws?|ears|purrs?)\b)|sphynx\b(?=[^.]*\b(?:cat|fur|whiskers|paws?|"
                rf"ears)\b)){_CINS_ARDI}", re.I), r"\1 cat"),
    # "the swallow, a small dark blue swallow with a forked tail" (mozaik ustası, 1 Ocak): hayvan sayılmıyor, üç kişilik karede kişi sorusu düşüyordu
    (re.compile(r"\b(?<=[a-z]\s)((?<!\bthe\s)swallow(?=\s+with\s+[^.,]*\b(?:tail|wings?|feathers?|breast|beak)\b)|"
                r"(?:black|red)\s+kite(?=\s+with\s+[^.,]*\b(?:forked\s+tail|feathers?|beak|talons)\b))(?![^.]*\b(?:paper|string)\b)", re.I), r"\1 bird"),
    (re.compile(rf"\b((?:barn|tree|cliff)\s+swallow|(?:blue|steller['’]?s)\s+jay|(?:sky|wood|meadow)?lark){_CINS_ARDI}", re.I), r"\1 bird"),
    # Türün adındaki renk boya sanıldı: "a yellow baboon" limon sarısı çizildi (29 Aralık). "A blue monkey with grey fur" türdür, "a small blue monkey" mavi oyuncak olabilir
    (re.compile(r"\b(?:yellow|olive)\s+(?=baboons?\b)", re.I), ""),
    (re.compile(r"\b(?:blue|green)\s+(?=monkey\b[^.]{0,60}?\b(?:gr[ae]y|brown|olive|black|silver)(?:[\w-]*\s+){1,3}?(?:fur|coat)\b)", re.I), ""),
    # "A flying fox" yarasadır, tilki çizildi
    (re.compile(r"\bflying\s+fox(es)?\b(?=[^.]{0,80}?\b(?:wings?|hang(?:s|ing)?|fruit|roosts?|leathery|upside)\b)", re.I), lambda m: "fruit bats" if m[1] else "fruit bat"),
)


def turunu_yaz(metin: str) -> str:
    """"A golden retriever with ..." -> "A golden retriever dog with ...", "The tabby's ears" -> "The tabby cat's ears"."""
    insan = _INSAN_COBAN.search(metin)
    for kalip, yerine in CINSLER:
        metin = kalip.sub(lambda m, y=yerine: m[0] if insan and m[0].lower().endswith("shepherd") else m.expand(y) if isinstance(y, str) else y(m), metin)
    for ad, tur in re.findall(r"\w (shepherd|setter|dane|swallow|jay|kite) (dog|bird)\b", metin, re.I):         # tarifte "A German shepherd dog", olayda "The shepherd"
        metin = re.sub(rf"\b(the {ad})\b(?! {tur}\b)", rf"\1 {tur}", metin, flags=re.I)
    return metin


# "An old wolf with a thick grey coat": tüyü giysi sayılıyordu; çizimden "What it wears is small ... over the fur" isteniyor, denetçi "Is the wolf wearing a grey
# coat?" diye sorup doğru kareleri eliyordu (29 Aralık). Hayvanın kendi rengindeki "with a ... coat" ve "its ... coat" fur olur; "a dog in a yellow raincoat",
# "a bear with a blue coat", "a fox wearing a brown coat" giysi kalır.
_POST_RENGI = (r"(?:(?:dark|light|pale|deep|bright|rich|warm|soft|dusty|smoky|snowy|snow|jet)-)?(?:golden|gold|gr[ae]y|silver|silvery|white|black|brown|reddish|orange|rust|russet|copper|ginger|cream|creamy|"
               r"tan|tawny|sandy|chestnut|bay|dun|amber|fawn|cinnamon|honey|caramel|chocolate|mahogany|palomino|buff|ivory|charcoal|ash|ashen|brindled?|tricolou?r(?:ed)?)(?:-(?:brown|gr[ae]y|white|black|gold|red|"
               r"orange|tipped|colou?red|flecked|speckled))*")
_POST_SIFATI = (rf"(?:very|thick|long|short|soft|shaggy|glossy|shiny|sleek|smooth|silky|fluffy|wooll?y|wiry|curly|wavy|coarse|rough|dense|heavy|matted|scruffy|dusty|wet|thin|full|fine|patchy|patched|"
                rf"dappled|mottled|spotted|striped|speckled|winter|summer|double|velvety|plush|dull|gleaming|glistening|snow-covered|bright|deep|dark|light|pale|rich|warm|smoky|jet|red|{_POST_RENGI})")
_POST_DEGIL = r"(?!\s+(?:of|with\s+(?:[\w-]+\s+)?(?:buttons?|collar|sleeves|pockets)|hangers?|racks?|sleeves?|pockets?|collar|buttons?)\b)"
_POST_TURLERI = HAYVANLAR[1][2].split() + ("seal pup cub kit monkey baboon macaque gorilla chimpanzee chimp orangutan lemur sloth panda koala kangaroo zebra giraffe "
                                            "pig piglet boar mole bat marten mink stoat wolverine hound").split()
_POST_CANLI = rf"\b(?:{'|'.join(_POST_TURLERI)})"
# Hayvandan sonra en çok dört söz ("named Grey Paw"), sonra "with" ve özellikler gelir: "The dog looks at the man with a grey coat" adamın paltosudur
_POST = re.compile(rf"({_POST_CANLI}\b(?!\s+\w+(?:er|or|man|woman|boy|girl)\b)(?:,?\s+(?!(?:the|an?|his|her|its|their|at|to|by|for|from|in|on|and|or|as|while|with|has|beside|behind|near)\b)[\w'’-]+){{0,4}},?\s+(?:with|has|have)\s+(?:[^.;]*?(?:\band|,)\s+)?)"
                   rf"an?\s+((?:{_POST_SIFATI}(?:,\s*|\s+(?:and|or)\s+|\s+))+)coat\b{_POST_DEGIL}", re.I)
_POSTU = re.compile(rf"\b(its)\s+((?:{_POST_SIFATI}(?:,\s*|\s+(?:and|or)\s+|\s+))*)coat\b{_POST_DEGIL}", re.I)
_PALTOLU = re.compile(r"\b(?:wear\w*|dressed\s+in|in|puts?\s+on|takes?\s+off)\s+(?:an?|its|his|her|the)\s+(?:(?!(?:with|on|as|while|its)\b)[\w-]+,?\s+){0,5}?coat\b|"
                       r"\bcoat\s+(?:is\s+|hangs\s+)?(?:torn|ripped|unbuttoned|buttoned)\b|\bcoat\b[^.!?]{0,40}\b(?:hem|buttons?|sleeves?|pockets?|lapels?|lining|seams?)\b|"          # "its coat torn from collar to hem": fare paltolu (127. tur)
                       r"\b(?:flap|hem|collar|pocket|sleeve|button|lining)s?\s+of\s+(?:the|its|his|her|a)\s+(?:\w+\s+)?coat\b", re.I)


# "A brown mongrel dog with ... a white collar of fur": köpeğin boynuna beyaz bir tasma takıldı (29 Aralık)
_TUY_YAKA = re.compile(r"\b(?:an?\s+)?((?:(?!(?:with|has|have|and|or|of|the|its|his|her)\b)[\w-]+,?\s+){0,3}?)(collar|scarf|bib|apron)\s+of\s+((?:(?!(?:with|and|or|of|the)\b)[\w-]+\s+){0,2}?)(fur|feathers|down)\b", re.I)
_TUYLU = re.compile(rf"{_POST_CANLI}\b|\b(?:bird|{'|'.join(HAYVANLAR[0][2].split())})s?\b", re.I)
_GIYIMLI = re.compile(r"\b(?:wear\w*|coat|jacket|cloak|robe|cape|dress|man|woman|boy|girl)\b", re.I)


def tuylu_yaka(metin: str) -> str:
    """Hayvanın "white collar of fur"u -> "white fur around the neck"; kürk yakalı palto giyen insanın cümlesi kalır."""
    if not _TUY_YAKA.search(metin):
        return metin
    return "".join(_TUY_YAKA.sub(lambda m: f"{m[1]}{m[3]}{m[4]} {'around the neck' if m[2].lower() in ('collar', 'scarf') else 'on the chest'}", c)
                   if _TUYLU.search(c) and not _GIYIMLI.search(c) else c for c in re.split(r"(?<=[.!?])(?= )", metin))


# "A shaggy white sheepdog with a black patch over its left eye": lekenin tek olduğu yazılmayınca gövdeye de leke çizilebiliyor. Yalnız yüzündeki tek leke
# yazılıysa gövdenin rengi de söylenir; başka yerinin rengi de yazılıysa ("brown spots", "a black tail", "white and brown cow") dokunulmaz.
_YUZDE = r"(?:left\s+|right\s+)?(?:eye|ear|cheek|nose|muzzle|forehead|face)"
_YUZ_LEKESI = re.compile(rf"(?<!\band )(?<![-/])\b(?P<renk>{_POST_RENGI})\s+(?:(?!(?:with|and|or)\b)[\w-]+,?\s+){{0,4}}?{_POST_CANLI}\b[^.;]*?(?:\b(?:with|has|and)|,)\s+(?:an?|one)\s+(?:(?!(?:with|and|or)\b)[\w-]+\s+){{0,3}}?"
                         rf"(?P<leke>{_POST_RENGI})\s+(?:patch|spot|marking|splotch|blotch|ring|circle)\s+(?:over|around|on|across|above|covering|under|near)\s+(?:its|his|her|one|the)\s+{_YUZDE}"
                         rf"(?=\s*[,.;]|\s*$|\s+(?:and|with)\s+(?!(?:its|his|her|the|one|{_YUZDE})\b))", re.I)
_GOVDE_RENGI = re.compile(rf"\b{_POST_RENGI}\s+(?:[\w-]+\s+)?(?:patch(?:es)?|spots?|markings?|stripes?|saddle|back|chest|belly|bib|tail|legs?|paws?|socks?|stockings|ears?|muzzle|mane|speckles|flecks|tips?|"
                          r"fur|flanks?|sides?|head|face|hooves|underside)\b|\b(?:body|everywhere|all over|spotted|striped|speckled|patchy|dappled|mottled|brindled?|piebald|calico|tabby|tortoiseshell)\b", re.I)


def tek_leke(metin: str) -> str:
    """"A white sheepdog with a black patch over its left eye, ..." -> "... over its left eye, an all-white body, ..."."""
    def yaz(c: str) -> str:
        m = _YUZ_LEKESI.search(c)
        if (not m or m["renk"].lower() == m["leke"].lower() or _GOVDE_RENGI.search(c[:m.start("leke")] + c[m.end():])
                or re.search(r"\b(?:man|woman|boy|girl|child|person|he|she)\b", c[:m.start()], re.I)):        # "a man with a white dog and a black patch over his eye"
            return c
        renk = re.sub(r"^(?:snow|snowy|jet)-", "", m["renk"].lower())
        return f"{c[:m.end()]}, an all-{renk} body{c[m.end():]}"

    return "".join(yaz(c) for c in re.split(r"(?<=[.!?])(?= )", metin)) if re.search(r"\b(?:patch|spot|marking|splotch|blotch|ring|circle)\b", metin, re.I) else metin


def postu_yaz(metin: str) -> str:
    """"An old wolf with a thick grey coat" -> "An old wolf with thick grey fur", "snow on its wet coat" -> "snow on its wet fur"."""
    if "coat" not in metin.lower() or not re.search(rf"{_POST_CANLI}\b", metin, re.I) or _PALTOLU.search(metin):
        return metin
    # Kırmızı palto da kırmızı post da olur: yalnız kızıl türlerde post sayılır
    kizil = re.search(r"\b(?:fox|setter|cow|bull|calf|ox|horse|mare|foal|stallion|deer|squirrel)\b", metin, re.I)
    metin = _POST.sub(lambda m: m[0] if re.search(r"\bred\b", m[2], re.I) and not kizil else f"{m[1]}{m[2]}fur", metin)
    return _POSTU.sub(lambda m: f"{m[1]} {m[2]}fur", metin)


# "About ninety centimetres tall", "one metre tall at the shoulder", "six feet two", "6'2\" tall", "5ft 10in", "1.85m"
_SAYI = (r"(?:\d[\d.,]*|half|an?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|(?:thir|four|fif|six|seven|eigh|nine)teen|"
         r"(?:twen|thir|for|fif|six|seven|eigh|nine)ty|hundred|and)")
OLCU = re.compile(rf"\s*\b(?:(?:about|around|nearly|almost|roughly|over|under|just|some|only)\s+)*"
                  rf"(?:(?:{_SAYI}[\s-]+)+(?:(?:centi|milli)?met(?:er|re)s?|cm|mm|m|inch(?:es)?|f(?:oo|ee)t)\b"
                  r"|\d['’′]\s?(?:\d\d?(?:[\"”″]|['’]{2})?)?(?![\w'’])|\df(?:oo)?t\b(?:\s?\d\d?\s?in\b)?|\d[\d.,]*(?:cm|mm|m)\b)(?:[\s-]+(?:tall|long|high|wide))?"
                  r"(?:\s+(?:at|to) the (?:shoulders?|withers))?", re.I)

# "A diminutive dragon named Lira, about the size of a large house cat": ejderha baştan sona kedi çizildi (25 Aralık, ilk gerçek üretim). Boyu
# başka bir canlıyla anlatan söz yerini sıfata bırakır.
_KUCUK_CANLI = ("cat kitten puppy mouse rat hamster squirrel sparrow robin hummingbird pigeon crow raven parrot owl hen chicken chick duck rabbit hare hedgehog "
                "frog toad lizard turtle fox ferret raccoon badger beetle bee butterfly toddler baby child")
_BUYUK_CANLI = "horse stallion pony lion tiger bear elephant mammoth whale bull ox bison cow camel giraffe rhino hippo dinosaur crocodile gorilla moose elk"
_CANLI = rf"(?:{'|'.join(f'{_KUCUK_CANLI} {_BUYUK_CANLI}'.split())})"
BENZETME = re.compile(
    rf",?\s*\b((?:(?:about|around|roughly|nearly|almost|barely|just|only|no|hardly|not)\s+)*)(?:(?:(?:half|twice)\s+)?the\s+size\s+of|(?:as\s+)?(?:big|small|large|tall|tiny|"
    rf"little|huge)\s+as|(bigger|larger|taller|smaller|shorter)\s+than)\s+an?\s+(?:[\w-]+\s+){{0,3}}?({_CANLI})\b(?!['’-]|\s+(?:eggs?|cubs?|foal|calf|seals?|heads?|skulls?|"
    rf"teeth|tooth|bones?|statues?|toys?|carts?|carriages?|houses?|bells?)\b)(\s*,)?|\b({_CANLI})[- ]sized\b", re.I)


# "Tanned skin with frost-nipped cheeks" yüzü kırağıyla kapladı: yirmili yaşlarındaki sakalsız dağcı üç yazımda da ak sakallı, kırk yaşında çizildi
AYAZ = re.compile(r"\bfrost(?:[- ]?(?:nipped|bitten|kissed|touched|burned|burnt)|ed)(?=\s+(?:[\w-]+\s+)?(?:cheeks?|nose|skin|face|ears?|lips|fingers|fingertips|hands?|knuckles)\b)", re.I)

# "A bald head and red cheeks": balıkçının yanaklarına palyaço gibi iki kırmızı daire boyandı, yüzü oyuncağa döndü; "a healthy complexion" yazınca
# aynı tohumda doğal çizildi (28 Aralık). Çizim tarzında ve yüzü boyalı kişide olduğu gibi kalır.
_AL = r"(?:(?:bright|deep|dark|slightly|very|apple|cherry|rose)[- ])?(?:red|rosy|ruddy|pink|crimson|scarlet|reddish|pinkish)"
_YANAK_TIPI = r"(?:round|full|plump|chubby|hollow|sunken|freckled|wrinkled|weathered|soft|smooth)"
_YANAK_ONU = r"(?:(?:cold|warm|frozen|chapped|shiny|glossy|big|cute|little|small),?\s+(?:and\s+)?)*"
# "Tiny red veins show on his cheeks": fırıncının yanağına kesik gibi kırmızı bir yara izi çizildi (28 Aralık)
_DAMAR = r"(?:(?:a\s+(?:web|network|map)\s+of|tiny|fine|thin|small|faint|delicate|broken|burst|red|purple|blue),?\s+)*(?:veins|capillaries)"
AL_YANAK = (
    (re.compile(rf"\b{_DAMAR}\s+(?:show|spread|run|web|mark|appear|stand|branch|trace|cross|cover|line)\w*(?:\s+out)?\s+(?:(?:on|across|over|in|through|along)\s+)?"
                rf"(his|her|their)\s+((?:{_YANAK_TIPI}\s+)?cheeks(?:\s+and\s+nose)?|nose\s+and\s+cheeks)\b", re.I),
     lambda m: f"{m[1].capitalize() if m[0][0].isupper() else m[1]} {m[2]} are flushed"),
    (re.compile(rf"\bcheeks\s+(?:webbed|lined|threaded|marked|mapped|laced)\s+with\s+{_DAMAR}\b", re.I), "flushed cheeks"),
    (re.compile(rf"\b({_YANAK_TIPI}),?\s+(?:and\s+)?{_AL}\s+(?=cheeks\b)|\b{_AL},?\s+(?:and\s+)?({_YANAK_TIPI})\s+(?=cheeks\b)", re.I), lambda m: f"{m[1] or m[2]} "),
    (re.compile(rf"\b(his|her|their|its|the)\s+{_YANAK_ONU}{_AL}\s+(?=cheeks\b)", re.I), r"\1 flushed "),
    (re.compile(rf"\b{_YANAK_ONU}{_AL}\s+cheeks\b", re.I), "a healthy complexion"),
    (re.compile(rf"\b(cheeks\s+(?:and\s+(?:his\s+|her\s+)?nose\s+)?(?:(?:are|were|turn|glow|look)\s+)?){_AL}\b", re.I),
     lambda m: f"{re.sub(r'(?i)(?:turn|glow)' + chr(92) + 's+$', 'are ', m[1])}flushed"),
    (re.compile(rf"\b(a)n?\s+{_AL}[- ]cheeked,?\s+(?=(\w))", re.I), lambda m: f"{m[1]}{'n' if m[2].lower() in 'aeiou' else ''} "),
    (re.compile(rf"\b{_AL}[- ]cheeked,?\s+", re.I), ""),
)
BOYALI_YUZ = re.compile(r"\b(?:(?:clown|jester|harlequin|mime|geisha|doll|puppet|marionette|nutcracker)(?:s|['’]s)?|puppeteers?|rouged?|make-?up|face[- ]paint(?:ed|ing)?|painted\s+(?:face|cheeks))\b", re.I)

# "A red nose" balıkçıya palyaço burnu taktı, "a long hooked nose" ağza kadar inen takma bir burun, "a bulbous nose" şişkin bir burun çizdirdi. Aynı tohumda
# "an aquiline / a prominent / a broad nose" doğal kaldı (28 Aralık). Hayvanda, cadıda, kuklada, kardan adamda ve çizim filminde olduğu gibi kalır.
_BURUN_SIFAT = r"(?:(?:very|long|big|large|huge|great|thin|narrow|sharp|bony|pointed|crooked|round|fat|red|thick|heavy|fleshy|swollen),?\s+(?:and\s+)?)"
BURUN = (
    (re.compile(rf"\b(?:(an?)|(his|her|their|the))\s+{_BURUN_SIFAT}*(?:hooked|beaked|beak[- ]?like|hawk(?:ish|[- ]?like)|hook[- ]?shaped),?\s+(?:and\s+)?{_BURUN_SIFAT}*(?=nose\b)", re.I),
     lambda m: f"{(m[1][0] + 'n') if m[1] else m[2]} aquiline "),
    (re.compile(rf"\b(an?|his|her|their|the)\s+{_BURUN_SIFAT}*(?:bulbous|huge|enormous|giant|gigantic|oversized|swollen|potato[- ]?(?:like|shaped)?),?\s+(?:and\s+)?{_BURUN_SIFAT}*(?=nose\b)", re.I),
     lambda m: f"{'a' if m[1] == 'an' else 'A' if m[1] == 'An' else m[1]} broad "),
    (re.compile(rf"(\b(?:an?|his|her|their|the)\s+(?:(?:big|large|round|broad|long|small|thin|sharp|crooked|pointed),?\s+)+?)(?:and\s+)?{_AL}\s+(?=nose\b)", re.I), lambda m: f"{m[1].rstrip(', ')} "),
    (re.compile(rf"\b(an?|his|her|their|the)\s+(?:very\s+)?long,?\s+(?:and\s+)?(?=(?:{_BURUN_SIFAT}|straight\s+)+nose\b)", re.I), r"\1 "),
    (re.compile(r"\b(an?|his|her|their|the)\s+(?:very\s+)?long\s+(?=nose\b)", re.I), r"\1 prominent "),
    (re.compile(rf"\ban?\s+{_AL}\s+nose\b", re.I), "a healthy complexion"),
    (re.compile(rf"\b(his|her|their|the)\s+{_AL}\s+(?=nose\b)", re.I), r"\1 "),
)
BURNU_BASKA = re.compile(r"\b(?:witch(?:es)?|elf|elves|dwar(?:f|ves)|snow(?:man|woman|men)|pinocchio|(?:goblin|troll|gnome|ogre|scarecrow|robot|android|statue|mask|costume|figurine|sculpture|gargoyle|"
                         r"monster|alien|creature|cyborg)s?|prosthetic|(?:carved|wooden|marble|bronze|clay|false|fake)\s+(?:[\w-]+\s+)?(?:nose|face|head|figure|boy|man|bust))\b", re.I)

# "A gold tooth" boksörün bütün dişlerini sarı, küçük ve düzensiz çizdi, ağzını her karede açtı. Tarifte yazılmaz; olayda geçerse "straight white teeth with one
# small gold tooth" düzgün çizildi. "Teeth clenched" da karışık dişler çizdirdi (28 Aralık). Hayvanda, kuklada ve çizim filminde olduğu gibi kalır.
_ALTIN_DIS = r"(?:an?|one|his|her)\s+(?:(?:single|small|shiny|gleaming|bright)\s+)?(?:gold(?:en)?|silver)(?:[- ](?:front|capped|plated|crowned))*[- ]tooth\b"
_DIZI = "straight white teeth with one small gold tooth at the side"
_SIKAR = "jaw set, brow furrowed with effort"
DIS = (
    (re.compile(rf"\b{_ALTIN_DIS}\s+(?:flash|glint|gleam|shin|sparkl|glitter|show|catch)\w*(?:\s+the\s+light)?\s+(?:as|when|while)\s+((?:he|she)\s+(?:\w+ly\s+)?(?:grin|smile|laugh|shout|speak|talk)s)\b", re.I),
     lambda m: f"{m[1][0].upper() if m[0][0].isupper() else m[1][0]}{m[1][1:]}, {_DIZI}"),
    (re.compile(rf"\b(?:show|reveal|flash|expos)ing\s+{_ALTIN_DIS}", re.I), _DIZI),
    (re.compile(rf"\bwith\s+{_ALTIN_DIS}(?:,\s+(?:and\s+)?|\s+and\s+)(?=an?\s)", re.I), "with "),
    (re.compile(rf"\s+with\s+{_ALTIN_DIS}(?=\s*(?:[,.;]|$))", re.I), ""),
    (re.compile(rf"(?:,?\s+and\s+|,\s+){_ALTIN_DIS}(?=\s*(?:[,.;]|$)|\s+and\b)", re.I), ""),
    # "over the merchant's swollen wrist, her fingers firm, his teeth clenched" (kervansaraydaki şifacı, 2 Ocak): dişini sıkan tüccardır
    (re.compile(r"\b(?:(his|her)\s+)?teeth\s+(?:\w+ly\s+)?(?:clenched|gritted)\b(?:\s+(?:tight(?:ly)?|hard))?", re.I),
     lambda m: f"{m[1]} jaw set and {m[1]} brow furrowed" if m[1] and re.search(rf"\b{'her' if m[1].lower() == 'his' else 'his'}\b", re.split(r"[.!?]\s", m.string[:m.start()])[-1], re.I) else _SIKAR),
    (re.compile(r"\b(?:clench|gritt)ing\s+(?:his|her)\s+teeth\b", re.I), _SIKAR),
    (re.compile(r"\b(?:clenches|grits)\s+(his|her)\s+teeth\b", re.I), r"sets \1 jaw"),
    (re.compile(r"\b(?:with|through)\s+(?:(?:his|her)\s+)?(?:clenched|gritted)\s+teeth\b", re.I), "with a set jaw"),
)

# "A large, jagged spiderweb crack across the pane": fenerin camına çatlak yerine gerçek örümcek ağı çizildi (26 Aralık)
_CATLAK = r"(?:cracks?|cracking|fractures?|fissures?|splits?)\b"
_AG = r"(?:spider(?:['’]?s)?[- ]?|cob)web"
AG = (
    (re.compile(rf"\b{_AG}s?\s+of\s+(?=(?:[\w-]+\s+){{0,2}}{_CATLAK})", re.I), "branching network of "),
    # "A hairline runs down the side" (çan dökümcüsü, 2 Ocak): saç çizgisi değil çatlak
    (re.compile(r"\b(an?|the)\s+hairline(?=\s+(?:\w+ly\s+)?(?:runs|spreads|snakes|appears|splits|crosses|creeps|opens|races|zigzags)\b)", re.I), r"\1 thin crack"),
    (re.compile(rf"\b{_AG}(?:bed|bing|[- ]?(?:like|shaped|style|patterned|pattern))?\s+(?=(?:(?:fine|thin|deep|hairline|jagged)\s+)*{_CATLAK})", re.I), "branching "),
    (re.compile(rf"(\b{_CATLAK}[^.;]{{0,60}}?),?\s+like\s+(?:an?\s+|the\s+)?(?:[\w-]+\s+)?{_AG}s?\b", re.I), r"\1"),
    (re.compile(rf"\b{_AG}(?:bed|s)?\s+(?=(?:with|by|in)\s+(?:[\w-]+\s+){{0,2}}{_CATLAK})", re.I), "covered "),
    (re.compile(rf"(\b{_CATLAK}[^.,;]{{0,40}}?\s)spider(?:web)?(s|ed|bed|ing|bing)?(?=\s+(?:out|across|over|through|along|up|down|from|into|toward))", re.I),
     lambda m: m[1] + {"": "branch", "s": "branches", "ed": "branched", "bed": "branched"}.get((m[2] or "").lower(), "branching")),
)

# "The ice cliff stands darker behind": açık renkli uçurumun arkasına ikinci, kapkara bir uçurum çizildi; söz çıkınca aynı tohumda gitti (27 Aralık)
KOYU_ARKA = re.compile(r"\b(stands?|rests?|lies|rises?|looms?|sits?|towers?|waits?|remains?)\s+(?:(?:slightly|much|even|far|a little)\s+)?"
                       r"(?:darker|dimmer|paler|fainter|lighter|brighter)(?=\s+(?:behind|beyond|in the (?:distance|background))\b)", re.I)


def yanagi_boyama(metin: str) -> str:
    """"a bald head and red cheeks" -> "a bald head and a healthy complexion", "Her cheeks are red" -> "Her cheeks are flushed"."""
    def cumle(m: re.Match) -> str:
        c = m[0]
        for kalip, yerine in () if BOYALI_YUZ.search(c) else AL_YANAK:
            c = kalip.sub(yerine, c)
        return c
    return re.sub(r"[^.!?]*\bcheek(?:s|ed)\b[^.!?]*", cumle, metin, flags=re.I) if "cheek" in metin.lower() else metin


def burnu_dogal(metin: str) -> str:
    """"a man with a long hooked nose" -> "a man with an aquiline nose"; hayvanın, cadının, kuklanın burnuna dokunmaz."""
    from otonom_denetci import _INSANLAR, _MESLEK, _PATILI

    def cumle(m: re.Match) -> str:
        c = m[0]
        if BOYALI_YUZ.search(c) or BURNU_BASKA.search(c) or _PATILI.search(re.sub(r"\b(?:hawk|beak)\w*", "", c, flags=re.I)) or not re.search(rf"\b(?:he|she|his|her|{_INSANLAR}|{_MESLEK})\b", c, re.I):
            return c
        for kalip, yerine in BURUN:
            c = kalip.sub(yerine, c)
        return c
    return re.sub(r"[^.!?]*\bnose\b[^.!?]*", cumle, metin, flags=re.I) if "nose" in metin.lower() else metin


def disi_dogal(metin: str) -> str:
    """"a flat nose and a gold tooth, wearing" -> "a flat nose, wearing", "teeth clenched" -> "jaw set"; hayvanın ve kuklanın dişine dokunmaz."""
    from otonom_denetci import _INSANLAR, _MESLEK, _PATILI

    def cumle(m: re.Match) -> str:
        c = m[0]
        if BOYALI_YUZ.search(c) or BURNU_BASKA.search(c) or _PATILI.search(c) or not re.search(rf"\b(?:he|she|his|her|{_INSANLAR}|{_MESLEK})\b", c, re.I):
            return c
        for kalip, yerine in DIS:
            c = kalip.sub(yerine, c)
        return c
    return re.sub(r"[^.!?]*\b(?:teeth|tooth)\b[^.!?]*", cumle, metin, flags=re.I) if re.search("teeth|tooth", metin, re.I) else metin


# "His eyes are red (from crying)": taksicinin ve okullu kızın göz bebeği kan kırmızısı parladı, dört çizimin dördünde. "Red-rimmed" ve "bloodshot" doğal
# kaldı; "swollen from crying" ağlamış, "tired and puffy, the lower lids swollen and pink" yorgun bir göz verdi, "wet" yazınca bütün yüz terledi (29 Aralık).
# Canavarda, robotta, hayvanda ve çizim filminde kırmızı göz kalır.
_KIZARIK = r"red(?:dened)?(?:,?\s+(?:and\s+)?(?:wet|swollen|puffy|glistening|shining|tired|watery|teary|sore|raw|irritated))*(?:\s+(?:from|with|after)(?:\s+(?!and\b|as\b|while\b)[\w'’-]+){1,4})?"
_ISLAK = r"(?:(?:wet|swollen|puffy|glistening|shining|tired|watery|teary|sore|raw)(?:,\s*|\s+)(?:and\s+)?)*"
_AGLAMIS = re.compile(r"\b(?:cr(?:y|ies|ied|ying)|tears?|teary|weep\w*|wept|sob\w*|grief)\b", re.I)


def _sis(m: re.Match) -> str:
    return "swollen from crying" if _AGLAMIS.search(m[0]) else "tired and puffy, the lower lids swollen and pink"


GOZ = (
    (re.compile(rf"\b(eyes\s+(?:(?:are|were|look|turn|grow|become|have\s+turned|have\s+gone)\s+)?(?:still\s+|all\s+)?){_ISLAK}{_KIZARIK}(?=\s*(?:[,.;!]|$|(?:and|as|while|behind|above|under|below|beneath)\b))", re.I),
     lambda m: f"{m[1]}{_sis(m)}"),
    (re.compile(r"\b(eyes),\s+red(?:dened)?\s+(?:from|with|after)(?:\s+(?!and\b|as\b|while\b)[\w'’-]+){1,4}(?=\s*[,.;!])", re.I), lambda m: f"{m[1]}, {_sis(m)}"),
    (re.compile(rf"\b((?:his|her|their|with|the)\s+)({_ISLAK})red(?:dened)?,?\s+(?:and\s+)?((?:swollen|puffy|wet|tired|teary|watery|weary|sleepless)\s+)?(?=eyes\b)", re.I),
     lambda m: f"{m[1]}{m[2]}{m[3] or ''}" if m[2] or m[3] else f"{m[1]}tired, puffy "),
)
def _buyuk(m: re.Match, c: str) -> str:
    return c[0].upper() + c[1:] if m[0][0].isupper() else c


# "His eyes glow with hope": taksicinin gözü lamba gibi sarı ışık saçtı, "fiery eyes" kor gibi yandı. "Sparkle, gleam, shine, burn, blaze with ..." doğal kaldı.
PARLAK_GOZ = (
    (re.compile(r"\b(eyes\s+(?:\w+ly\s+)?)(?:glow(?P<ek>s|ing|ed)?|(?P<a>aglow))(?=(?:\s+\w+ly)?(?:\s+(?:with|from|at|in|as|when)\b|\s*(?:[,.;!]|$)))", re.I),
     lambda m: f"{m[1]}sparkl{'ing' if m['a'] else {'s': 'es', 'ing': 'ing', 'ed': 'ed'}.get((m['ek'] or '').lower(), 'e')}"),
    (re.compile(r"\b((?:his|her|their|with)\s+(?:(?:bright|wide|dark|big|large|\w+ly),?\s+)?)glowing\s+(?=(?:(?:brown|blue|green|grey|gray|hazel|dark)\s+)?eyes\b)", re.I), r"\1sparkling "),
    # "Fire burns in his eyes" taksicinin tek gözüne alev çizdi (29 Aralık)
    (re.compile(r"\bwith\s+(?:an?\s+|the\s+)?(?:(?:\w+\s+)?(?:fire|flames?|blaze|embers?))\s+(?:(?:burn|blaz|rag|smolder|glow)ing\s+)?in\s+(?:his|her|their)\s+eyes\b", re.I), "with fierce, determined eyes"),
    (re.compile(r"\b(?:an?\s+|the\s+)?(?:(?!of\b)\w+\s+)?(?:fire|flames?|blaze|embers?|inferno)\s+(?:of\s+\w+\s+)?(?:burn|blaz|rag|smolder|smoulder|glow|ignit|flar|kindl|light)(?P<ek>s|es|ing|ed)?\s+(?:up\s+|brightly\s+|fiercely\s+)?(?:with)?in\s+(?P<iye>his|her|their)\s+eyes\b", re.I),
     lambda m: _buyuk(m, f"{m['iye'].lower()} eyes {'' if m['ek'] == 'ing' else 'are '}fierce and determined")),
    (re.compile(r"\b(?:an?\s+|the\s+)(?:(?!of\b)\w+\s+)?(?:light|glow)\s+(?:burn|glow|shin|kindl|flicker|com|return)(?P<ek>s|es|ing|ed)?\s+(?:on\s+|back\s+)?(?:in|(?<=s\s)to|(?<=ing\s)to)\s+(?P<iye>his|her|their)\s+eyes\b", re.I),
     lambda m: _buyuk(m, f"{m['iye'].lower()} eyes sparkl{'ing' if m['ek'] == 'ing' else 'e'}")),
    (re.compile(r"\b(?:fiery|flaming)(?=,?\s+(?:(?:and\s+)?(?:angry|dark|brown|blue|green|grey|gray|hazel|determined)\s+)?eyes\b)", re.I), "fierce"),
)
# "Tears run down his cheeks and he wipes them with the back of his hand", "wipes the tears from his face with both hands": yüzüne su sıçramış gibi çizildi
GOZYASI = (
    (re.compile(r"\btears\s+(?:run|stream|roll|fall|pour|flow|slide|trickle)(ing)?\s+down\s+(his|her)\s+(?:(?:[\w-]+)\s+)?(?:cheeks?|face)(,?\s+(?:and|as|while)\s+)(he|she)\s+wipes\s+them\b", re.I),
     lambda m: f"{'A' if m[0][0] == 'T' else 'a'} single tear run{'ning' if m[1] else 's'} down {m[2]} cheek{m[3]}{m[4]} wipes it"),
    (re.compile(r"\bwip(es|ing)\s+(?:away\s+)?(?:the|his|her)\s+tears\s+(?:away\s+|off\s+)?(?:from|off)\s+(his|her)\s+(?:(?:[\w-]+)\s+)?(?:cheeks?|face|eyes)\s+with\s+both\s+(?:of\s+(?:his|her)\s+)?hands\b", re.I),
     lambda m: f"{'W' if m[0][0] == 'W' else 'w'}ip{m[1]} a tear from {m[2]} cheek with {m[2]} thumb"),
)
SIHIRLI_GOZ = re.compile(r"\b(?:magic\w*|supernatural|spells?|energy|powers?|superhero\w*|sorcer\w+|wizards?|witch\w*|gods?|goddess\w*|angels?|mutants?|aliens?|glow\w*\s+(?:red|green|blue|white|gold\w*|"
                         r"yellow|amber|orange|purple|violet|silver)|(?:red|green|blue|white|gold\w*|yellow|amber|orange|purple|violet|silver)\s+(?:glow|light)|in\s+the\s+dark(?:ness)?)\b", re.I)
GOZU_BASKA = re.compile(r"\b(?:vampires?|demon\w*|devil\w*|zombies?|ghosts?|ghouls?|spirits?|possessed|undead|werewol\w+|albinos?|cyborgs?|glow\w*|burning|blazing|lenses|laser\w*|goggles|gemstones?|rub(?:y|ies)|glass)\b", re.I)


def gozu_dogal(metin: str) -> str:
    """"His eyes are red from crying" -> "His eyes are swollen from crying", "eyes glow with hope" -> "eyes sparkle with hope"; canavarın, robotun ve hayvanın gözüne dokunmaz."""
    from otonom_denetci import _INSANLAR, _MESLEK, _PATILI

    def cumle(m: re.Match) -> str:
        c = m[0]
        if BOYALI_YUZ.search(c) or BURNU_BASKA.search(c) or _PATILI.search(c) or not re.search(rf"\b(?:he|she|his|her|{_INSANLAR}|{_MESLEK})\b", c, re.I):
            return c
        if not SIHIRLI_GOZ.search(c):
            for kalip, yerine in PARLAK_GOZ:
                c = kalip.sub(yerine, c)
        if GOZU_BASKA.search(c):
            return c
        for kalip, yerine in GOZ:
            c = kalip.sub(yerine, c)
        return c
    return re.sub(r"[^.!?]*\beyes\b[^.!?]*", cumle, metin, flags=re.I) if "eyes" in metin.lower() and re.search(r"\b(?:red(?:dened)?|a?glow\w*|fiery|flaming|fire|flames?|blaze|embers?|inferno|light)\b", metin, re.I) else metin


def gozyasini_sil(metin: str) -> str:
    """"Tears run down his cheeks and he wipes them with ..." -> "A single tear runs down his cheek and he wipes it with ..."."""
    for kalip, yerine in GOZYASI:
        metin = kalip.sub(yerine, metin)
    return metin


# "Veins bulge on his neck and forehead as he shouts" boyna kırmızı çatlaklar, "A vein throbs at his temple" şakağa siyah bir çatlak çizdirdi. "His neck and jaw are
# tense" bağıran ve susan yüzde doğal çıktı (taksici, 29 Aralık). Parlayan damar ve canavarın, heykelin, hayvanın damarı kalır.
_DAMARLAR = r"(?:(?:the|an?|one|two|three|thick|thin|blue|purple|dark|tiny|small|large|big|swollen|bulging|throbbing|pulsing|prominent|visible|angry|of|his|her),?\s+(?:and\s+)?){0,5}?veins?"
_DAMAR_YERI = r"(?:thick\s+|thin\s+|bare\s+|own\s+|slender\s+)?(?:neck|throat|temples?|forehead|brow|face|jaw|scalp|head)"
_DAMAR_YERI = rf"{_DAMAR_YERI}(?:,\s+(?:on\s+|in\s+)?(?:his\s+|her\s+)?{_DAMAR_YERI}(?=,?\s+and\b))?(?:,?\s+(?:and|or)\s+(?:on\s+|in\s+|at\s+)?(?:his\s+|her\s+)?{_DAMAR_YERI}(?!\s+(?:is|are|set|red)\b))?"
_DAMAR_ATAR = r"(?:bulg|puls|throb+|beat|swell|pop+|tick|twitch|jump|show|appear|ris|stand|strain|visibl|tighten)(?:e?s|e|ing)?"
_DAMAR_EKI = rf"{_DAMAR_ATAR}(?:\s+(?:out|up|visibly|wildly|hard|fast|slowly|angrily|faintly|clearly|sharply))*"
DAMAR_YUZDE = (
    re.compile(rf"\b(?P<ile>with\s+)?{_DAMARLAR}\s+(?:(?:are\s+|is\s+)?(?P<fiil>{_DAMAR_EKI})\s+)?(?:in|on|at|along|across|of|over|down)\s+(?P<iye>his|her)\s+{_DAMAR_YERI}\b(?:\s+(?:are\s+|is\s+)?(?P<fiil2>{_DAMAR_EKI}|swollen|visible)\b)?", re.I),
    re.compile(rf"\b(?P<ile>with\s+)?(?P<iye>his|her)\s+{_DAMAR_YERI}\s+veins?\s+(?P<fiil>{_DAMAR_EKI})\b(?P<fiil2>)", re.I),
)
# "Thick blue veins stand out on the backs of his hands" çiftçinin eline dövme gibi mavi çatlaklar çizdi, rengi yazılmayan damar doğal kabardı (29 Aralık)
EL_DAMARI = re.compile(r"\b(?:(?:thick|thin|swollen|bulging|prominent|fine|delicate|pale|dark|knotted|ropy|raised),?\s+(?:and\s+)?)*(?:blue|bluish|purple|violet|green|greenish)(?:[- ]?(?:blue|green|purple|gr[ae]y))?(?:,?\s+|-(?=veined))"
                       r"(?:(?:and\s+)?(?:thick|thin|swollen|bulging|prominent|raised)\s+)?(?=vein(?:s|ed)?\b)", re.I)
_EL_KOL = re.compile(r"\b(?:hands?|arms?|forearms?|wrists?|fingers?|knuckles|fists?|biceps)\b", re.I)
DAMARI_BASKA = re.compile(r"\b(?:glow\w*|light|luminous|shin(?:es?|ing)|gold\w*|silver|black|crystal\w*|lava|molten|ink|magic\w*|poison\w*|venom\w*|infect\w*|curse\w*|marble|statues?|golems?|gargoyles?|of\s+stone|stone\s+(?:face|skin|giant|man|woman|lion|figure)|leaf|leaves)\b", re.I)


def damari_dogal(metin: str) -> str:
    """"Veins bulge on his neck" -> "His neck and jaw are tense", "thick blue veins on his hands" -> "veins on his hands"."""
    from otonom_denetci import _PATILI

    def yaz(m: re.Match) -> str:
        fiil = (m["fiil"] or m["fiil2"] or "").split(" ")[0].lower()
        olur = re.search(r"\b(?:are|is)\s", m[0], re.I)
        ortac = m["ile"] or not olur and (not fiil or fiil.endswith("ing") or re.search(r"\bvein\b", m[0], re.I) and not fiil.endswith("s"))      # "watches a vein throb"
        iye = m["iye"].lower()
        c = f"{'with ' if m['ile'] else ''}{iye} neck and jaw {'' if ortac else 'are '}tense"
        return c[0].upper() + c[1:] if m[0][0].isupper() else c

    def cumle(m: re.Match) -> str:
        c = m[0]
        if BOYALI_YUZ.search(c) or BURNU_BASKA.search(c) or DAMARI_BASKA.search(c) or _PATILI.search(c):
            return c
        for kalip in DAMAR_YUZDE:
            c = kalip.sub(yaz, c)
        if _EL_KOL.search(c):
            c = EL_DAMARI.sub(lambda x: "\0" if x[0][0].isupper() else "", c)
            c = re.sub(r"\0(\w)", lambda x: x[1].upper(), c)
        return c
    return re.sub(r"[^.!?]*\bvein(?:s|ed)?\b[^.!?]*", cumle, metin, flags=re.I) if "vein" in metin.lower() else metin


# "The blood drains from his face": taksicinin gözünden çenesine kan aktı (29 Aralık). Kan sözü geçen deyimler görünen hâliyle yazılır: solan yüz, kızaran
# yanak, büyüyen göz. Gerçek kan ("a drop of blood on the snow") kalır.
_YUZU = r"(?P<iye>his|her|their|the\s+(?:[\w-]+\s+){0,2}?[\w-]+['’]s)\s+(?:own\s+)?(?:entire\s+|whole\s+|\w+ed\s+|\w+ly\s+)?"
_KAN_SOZU = r"(?:(?:all|every\s+(?:drop|bit|trace)\s+of|the|what\s+little|last\s+of)\s+)*(?:blood|colou?r)"
KAN = (
    (re.compile(rf"\b{_KAN_SOZU}\s+(?:(?:is|has|suddenly|slowly|quickly|visibly|completely|instantly)\s+)*(?P<f>drain|leav|left|rush|fad|vanish|disappear|flee)(?P<ek>es|e|s|ing|ed)?\s+(?:(?:away|out|entirely|completely)\s+)?"
                rf"(?:(?:from|of)\s+)?{_YUZU}(?:face|cheeks?|lips|skin)s?\b"), "solar"),
    (re.compile(rf"\b{_YUZU}(?:face|cheeks?|lips|skin)s?\s+(?:(?:is|are|has|have|been|suddenly|slowly|quickly)\s+)*(?P<f>drain)(?P<ek>s|ing|ed)?\s+(?:completely\s+|entirely\s+)?(?:of|from)\s+(?:all\s+|its\s+)*(?:blood|colou?r)\b"), "solar"),
    (re.compile(rf"\b(?:the\s+)?(?:blood|heat|colou?r)\s+(?:\w+ly\s+)?(?P<f>rush|ris|flood|creep|flow|surg|climb|com|shoot)(?P<ek>es|s|ing|e)?\s+(?:back\s+|up\s+)*(?:in)?to\s+{_YUZU}(?:face|cheeks?|ears|head)s?\b"), "kizarir"),
    (re.compile(r"\b(?P<iye>his|her|their)\s+blood\s+(?P<f>runs?|turns?|goes|go|running|turning)(?P<ek>)\s+(?:ice[- ]cold|cold|to\s+ice)(?:\s+in\s+(?:his|her|their)\s+veins)?\b"), "korkar"),
    (re.compile(r"\b(?P<iye>his|her|their)\s+blood\s+(?P<f>freez|curdl|chill)(?P<ek>es|e|s|ing)(?:\s+in\s+(?:his|her|their)\s+veins)?\b"), "korkar"),
    (re.compile(r"\b(?P<iye>his|her|their)\s+blood\s+(?P<f>boil)(?P<ek>s|ing)?(?:\s+(?:with|in)\s+(?!and\b)[\w-]+(?:\s+veins)?)?\b"), "kizar"),
    (re.compile(r"\bbloodless(?=\s+(?:face|lips|cheeks?|skin|hands?|fingers?)\b)"), "pale"),
)
KAN = tuple((re.compile(kalip.pattern, re.I), ne) for kalip, ne in KAN)


def kani_dogal(metin: str) -> str:
    """"The blood drains from his face" -> "His face goes pale", "blood rushes to her cheeks" -> "her cheeks are flushed"."""
    if not re.search(r"blood|colou?r|\bheat\b", metin, re.I):
        return metin
    for kalip, ne in KAN:
        def yaz(m: re.Match) -> str:
            if ne == "pale":
                c = "pale"
            else:
                iye, coklu = m["iye"][0].lower() + m["iye"][1:], m["iye"].lower() == "their"
                ortac = (m["ek"] or m["f"]).lower().endswith("ing") and not re.search(r"\b(?:is|are)\s", m[0], re.I)
                c = {"solar": f"{iye} face{'s' if coklu else ''} {'going' if ortac else 'go' if coklu else 'goes'} pale", "kizarir": f"{iye} cheeks {'' if ortac else 'are '}flushed",
                     "korkar": f"{iye} eyes {'wide' if ortac else 'widen'} with fear", "kizar": f"{iye} jaw{'s' if coklu else ''} {'' if ortac else 'are ' if coklu else 'is '}set with anger"}[ne]
            return c[0].upper() + c[1:] if m[0][0].isupper() else c
        metin = kalip.sub(yaz, metin)
    return metin


def _cizim_filmi(sahneler: list[str]) -> bool:
    return bool(sahneler) and all(CIZIM.search(s) for s in sahneler)


# "A thin sunburnt face": alnı, burnu, yanağı kırmızı lekelerle kaplandı, ana karede yüz kıpkırmızı boyandı; "suntanned" aynı tohumda doğal bronz ten verdi
# (29 Aralık). Kavrulmuş tarla ve ot kalır.
_YANIK_YER = (r"(?:face|cheeks?|nose|skin|neck|nape|forehead|brow|arms?|forearms|hands?|shoulders?|back|legs?|chest|complexion|features|"
              r"man|woman|boy|girl|sailor|farmer|fisherman|fisherwoman|captain|shepherd|cowboy|soldier|explorer|climber|surfer|runner|cyclist|worker|traveler|traveller|castaway)")
_YANIK = re.compile(rf"\b(?:(?:badly|slightly|deeply|lightly|heavily)\s+)?(sun|wind)[- ]?burn(?:t|ed)\b(?=,?\s+(?:(?!(?:and|on|in|with|of|over|under)\b)[\w-]+,?\s+){{0,2}}{_YANIK_YER}\b)"
                    rf"|(?<=\b)(?P<yer>{_YANIK_YER}\s+(?:(?:is|are|looks?)\s+)?)(?:(?:badly|slightly|deeply|lightly|heavily)\s+)?(?P<ne>sun|wind)[- ]?burn(?:t|ed)\b", re.I)


def yanigi_dogal(metin: str) -> str:
    """"A thin sunburnt face" -> "a thin suntanned face", "wind-burned cheeks" -> "weathered cheeks"."""
    return _YANIK.sub(lambda m: f"{m['yer'] or ''}{'suntanned' if (m[1] or m['ne']).lower() == 'sun' else 'weathered'}", metin)


# "He sits on the rope and cracks an egg": cambaz ipin üstünde, havada oturdu, birinde üçüncü bacağı çıktı. "Legs hanging down", "astride" yazımları da havada
# bıraktı; tek dizinin üstünde çökünce ipe bastı (29 Aralık). Bahçedeki salıncak ipi, kuş ve kedi sayılmaz.
_IP = r"(?:tightrope|high[- ]?wire|slackline|rope|wire|cable)(?![- ](?:cars?|bridges?|fences?|ladders?|swings?|nets?|railings?)\b)"
_IPTE_OTURUR = re.compile(r"\bsits(?:\s+down)?(?P<nasil>\s+(?:calmly|quietly|carefully|slowly|still|alone))?\s+on\s+the\s+(?P<ip>(?:(?:taut|tight|thin|thick|hemp|steel|swaying|high)\s+){0,2}"
                          rf"{_IP})\b", re.I)


def ipte_oturan(metin: str) -> str:
    """"He sits on the rope beside the stove" -> "He kneels on one knee on the rope beside the stove"; ip gerili ve kahraman insansa."""
    from otonom_denetci import _insan
    if not _IPTE_OTURUR.search(metin) or not _GERGIN.search(metin) or _insan((_cumleler(metin) or [""])[0]) != 1:
        return metin
    return _IPTE_OTURUR.sub(lambda m: f"kneels{m['nasil'] or ''} on one knee on the {m['ip']}", metin)


# "She rides her wooden broom past the moon": cadı elinde süpürgeyle yerde koştu, denetçi 0,92 ile geçirdi; "rides on the back of a young green dragon over the
# ruined castle": ejderha kanatsız, yerde yürüdü. Oturduğu ve uçtuğu yazılınca ikisi de gökte çizildi (29 Aralık).
_BINER = r"\b(?:(rides|rode|is\s+riding)|(riding))\s+"
_UCAN_BINEK = r"(?:dragon|wyvern|griffin|gryphon|pegasus|phoenix|hippogriff|(?:winged|flying)\s+(?:[\w-]+\s+)?(?:horse|unicorn|lion|creature|beast|steed)|giant\s+(?:[\w-]+\s+)?(?:eagle|owl|bird|hawk|crow|swan|goose|bat|moth|butterfly))"
_GOKTE = r"(?=\s+(?:high|low|soaring|up)?\s*(?:over|above|(?:through|across|into|toward|towards|past|around|beneath|under|up\s+to|to)\s+(?:the\s+|an?\s+)?(?:[\w-]+,?\s+){0,3}?(?:air|sky|skies|clouds?|moon|stars|heavens|sunset|storm))\b)"
_BINEK_ADI = r"((?:the|an?|his|her|their)\s+(?:(?!(?:and|over|above|through|across|to|with|of|in|on)\b)[\w-]+,?\s+){0,4}?"
BINEK = (
    (re.compile(rf"{_BINER}(?:on\s+)?{_BINEK_ADI}broom(?:stick)?)\b(?!\s+(?:closet|handle|cupboard))(\s+(?:high|low|through|across|up|into)\b)?", re.I),
     lambda m: f"{'sits' if m[1] else 'Sitting' if m[2][0] == 'R' else 'sitting'} astride {m[3]} and {'flying' if m[2] else 'flies'}{m[4] or ' through the air'}"),
    (re.compile(rf"{_BINER}(?:(?:on|upon)\s+(?:the\s+back\s+of\s+)?)?{_BINEK_ADI}{_UCAN_BINEK})\b{_GOKTE}", re.I),
     lambda m: f"{'sits' if m[1] else 'Sitting' if m[2][0] == 'R' else 'sitting'} astride the back of {m[3]} as it flies"),
)


# "He leans over the edge of the basket and waves": balondaki çocuk bir bacağını sepetin dışına attı; "leans on the edge" ile iki ayağı da içeride (29 Aralık)
_SEPETTEN = re.compile(r"\b(lean(?:s|ing)?)\s+(?:far\s+|way\s+|out\s+|right\s+)*over\s+(the\s+(?:edge|side|rim|lip)\s+of\s+the\s+(?:[\w-]+\s+){0,2}?basket\b|the\s+(?:[\w-]+\s+)?basket(?:['’]s)?\s+(?:edge|side|rim)\b)", re.I)


def ucarak_biner(metin: str) -> str:
    """"She rides her broom past the moon" -> "She sits astride her broom and flies through the air past the moon"; uçan binek de öyle."""
    if re.search(r"\b(?:rides|rode|riding)\b", metin, re.I):
        for kalip, yerine in BINEK:
            metin = kalip.sub(yerine, metin)
    return metin


# "A man in his forties with frost in his eyebrows": iki kaşı da gözüne inen kar topağı oldu, denetçi "50 yaşından büyük" deyip kareyi geri çevirdi. "A few snowflakes on
# her eyelashes" gözaltına beyaz pul döktü; "frosty eyebrows" ve sakaldaki kırağı doğal çizildi (29 Aralık).
_KIRAGI = r"(?:(?:hoar)?frost|rime|(?:fresh\s+)?snow(?:flakes?)?|ice(?:\s+crystals?)?|icicles?|frost\s+crystals?)"
_KIRPIK = r"(?:(?:(?!and\b)[\w-]+,?\s+){0,2}?)(eyebrows?|brows|eyelashes|lashes)"
_KILI = r"(?:(?:[\w-]+\s+)?(?:beard|mustache|moustache|hair|stubble|hood|scarf|muzzle|whiskers|fur|mane|snout|coat|cap|hat|collar))"
KIRAGI = (
    (re.compile(rf"\b(?P<a>{_KIRAGI}\s+(?:[a-z]+\s+){{0,2}}?(?:his|her|their|the)\s+)(?:{_KIRPIK}\s+and\s+(?:(?:his|her|their)\s+)?(?P<k>{_KILI})|(?P<l>{_KILI})\s+and\s+(?:(?:his|her|their)\s+)?{_KIRPIK})\b", re.I),
     lambda m: f"{m['a']}{m['k'] or m['l']}"),
    (re.compile(r"(?:(?<=\bwith )|(?<=\band )|(?<=\bhas )|(?<=, ))"
                rf"(?:(?:a\s+(?:little|few|bit\s+of|dusting\s+of|touch\s+of|layer\s+of)|white|thick|thin|light|some|tiny|small|melting|fine),?\s+)*{_KIRAGI}\s+"
                rf"(?:(?:clinging|frozen|stuck|caught|crusted|forming|melting|hanging|gathered)\s+)?"
                rf"(?:on|in|to|from|across|over)\s+(?:his|her|their|the)\s+{_KIRPIK}\b", re.I), lambda m: "frosty eyebrows" if "brow" in m[1].lower() else "dark eyelashes"),
    (re.compile(rf"\b({_KIRAGI}\s+(?:[a-z]+\s+){{0,3}}?(?:his|her|their)\s+){_KIRPIK}\b", re.I), r"\1hair"),
    (re.compile(r"\b(?:frost(?:ed|[- ]\w+ed)|ic(?:y|e[- ]\w+ed)|snow(?:y|[- ]\w+ed))\s+(eyebrows?|brows|eyelashes|lashes)\b", re.I), lambda m: "frosty eyebrows" if "brow" in m[1].lower() else "dark eyelashes"),
)


def kiragiyi_dogal(metin: str) -> str:
    """"frost in his eyebrows" -> "frosty eyebrows", "frost on his eyebrows and beard" -> "frost on his beard"."""
    for kalip, yerine in KIRAGI if re.search(r"brows?\b|lashes\b", metin, re.I) else ():
        metin = kalip.sub(yerine, metin)
    return metin


# "Short dark brown hair, long sideburns": doktorun bütün karelerinde saçı omzuna indi. "Long" çıkınca aynı tohumda saçı kısa kaldı; "short-cropped hair,
# sideburns down to the jaw" saçını kazıttı (29 Aralık).
_UZUN_FAVORI = re.compile(r"\blong,?\s+((?:(?!(?:hair|beard|and|or|with)\b)[\w-]+,?\s+){0,2})sideburns\b", re.I)


# "His mouth opens with the paper tube at his ear": boru kulağının yanında havada durdu, tutan el yoktu. Tutan el yazılınca boruyu gerçekten tuttu (29 Aralık).
_TEK_ELLE = (r"(?:phone|smartphone|telephone|receiver|handset|radio|walkie[- ]talkie|seashell|shell|conch|tube|cone|tin can|pocket watch|watch|cup|mug|teacup|glass|goblet|bottle|flask|canteen|"
             r"bowl|spoon|ladle|megaphone|microphone|harmonica|horn|spyglass|telescope|magnifying glass|loupe)")
_IKI_ELLE = r"(?:binoculars|camera|trumpet|flute|saxophone|clarinet)"
_YUZUNDE = re.compile(rf"(?P<once>,?\s+|^|(?<=[.!?]\s))(?P<ile>with)\s+(?P<esya>(?:(?:the|an?|his|her|its)\s+)?(?:(?!(?:and|or|of|in|on|at|to|his|her|its|the|with)\b)[\w-]+\s+){{0,3}}?"
                      rf"(?:{_TEK_ELLE}(?:\s+of\s+(?:[\w-]+\s+){{0,2}}?[\w-]+)?|(?P<iki>{_IKI_ELLE})))\s+(?:(?:held|pressed|raised|lifted|clamped|tight|close|up)\s+){{0,2}}(?:at|to|against|near|by|on)\s+"
                      r"(?P<yer>(?P<kim>his|her)\s+(?:(?:left|right|good|open)\s+)?(?:ears?|lips|mouth|eyes?))\b(?P<ek>[,.;]?)", re.I)
_EL_SOZU = re.compile(r"\b(?:hands?|hands-free|fingers?|palms?|fists?|hold(?:s|ing)?|grips?|gripping|clutch(?:es|ing)?|strapped|headset|tripod|stand)\b", re.I)
# "past a man with a phone at his ear", "A captain with a spyglass at his eye stands": eşyayı tutan, hemen önünde adı geçen kişidir
_TUTAN = re.compile(r"\b(?:an?|the|another|one)\s+(?:(?!(?:of|in|on|at|to|with|and|the)\b)[\w-]+,?\s+){0,4}(?:man|woman|boy|girl|child|person|stranger|captain|sailor|soldier|officer|guard|driver|"
                    r"doctor|nurse|detective|astronaut|pilot|fisherman|keeper|farmer|worker|singer|reporter|clerk|lady|king|queen|prince|princess|neighbou?r)$", re.I)
_UZUV_OZNE = re.compile(r"\b(?:his|her)\s+(?:[\w-]+\s+)?(?:mouth|eyes?|face|lips|brows?|eyebrows|jaw|head|shoulders?|smile|breath)\s+\w+[^,;]*$", re.I)


def elinde_tutar(metin: str) -> str:
    """"He freezes with a phone at his ear" -> "He freezes, holding a phone to his ear with one hand"; cümlede el ya da tutma sözü varsa dokunulmaz."""
    def yaz(cumle: re.Match) -> str:
        c = cumle[0]
        if not (m := _YUZUNDE.search(c)) or _EL_SOZU.search(c):
            return c
        el = "both hands" if m["iki"] else "one hand"
        if not c[:m.start("ile")].strip():
            return f"{c[:m.start('ile')]}Holding {m['esya']} to {m['yer']} with {el}{m['ek'] or ','}{c[m.end():]}"
        if _TUTAN.search(c[:m.start()]):
            return f"{c[:m.start()]} who holds {m['esya']} to {m['yer']} with {el}{m['ek']}{c[m.end():]}"
        if _UZUV_OZNE.search(c[:m.start()]):
            return f"{c[:m.start()]} as {'he' if m['kim'].lower() == 'his' else 'she'} holds {m['esya']} to {m['yer']} with {el}{m['ek']}{c[m.end():]}"
        return f"{c[:m.start()]}, holding {m['esya']} to {m['yer']} with {el}{m['ek'] or (',' if c[m.end():].strip() else '')}{c[m.end():]}"
    return re.sub(r"[^.!?|]+[.!?]*", yaz, metin)


# "A one-armed fisherman, his left sleeve pinned up": on yazımın hiçbirinde model kolu eksiltmedi, iki elli adam çizdi. Boş kolun ucu cepte yazılınca üç karede de
# yalnız sağ eli göründü ve işi o el gördü (29 Aralık).
_KOLU = r"(?:(left|right)\s+)?(?:arm|sleeve)"
_TEK_KOL = (
    re.compile(r"\bone-armed\s+(?!bandits?\b)", re.I),
    re.compile(rf"(?:,\s*(?:and\s+|with\s+)?|\s+(?:and|with)\s+)(?:his|her|the|an?)\s+{_KOLU}\s+(?:is\s+)?(?:missing|gone|amputated|empty|pinned|knotted|sewn)\b[^,.;]*", re.I),
    re.compile(rf"(?:,\s*(?:and\s+|with\s+)?|\s+(?:and|with)\s+)(?:his|her|the|an?)\s+(?:empty|missing|amputated|lost)\s+{_KOLU}\b[^,.;]*", re.I),
    re.compile(r"(?<=\bwith )(?:only|just)\s+one\s+arm\s+and\s+", re.I),
    re.compile(r",?\s*(?:\band\s+)?\bwith\s+(?:only|just)\s+one\s+arm\b", re.I))


def tek_kollu(metin: str) -> str:
    """Tek kollu kahramanın tarifinde boş kolun ucunu cebe koyar; olay cümleleri ve "one-armed bandit" kalır."""
    if not re.search(r"\bone-armed\b|\b(?:only|just)\s+one\s+arm\b|\b(?:arm|sleeve)\b", metin, re.I):
        return metin
    cumleler = re.split(r"(?<=[.!?])(?= )", metin)
    for i, c in enumerate(cumleler):
        if not re.match(r"\s*(?:an?|the)\s", c, re.I) or not (bulunan := [m for kalip in _TEK_KOL for m in kalip.finditer(c)]):
            continue
        # "the puppet, a wooden king puppet with a missing arm" (Praglı kuklacı, 1 Ocak): kuklaya pantolon cebi yazılıyordu
        if re.search(r"\b(?:puppet|marionette|doll|figurine|statue|statuette|figure|toy|teddy|robot|android|droid|mannequin|dummy|scarecrow|snowman|clock|chair|armchair|sofa)\b", re.split(r"\b(?:with|wearing)\b", c)[0], re.I):
            continue
        for kalip in _TEK_KOL:
            c = kalip.sub("", c)
        kadin = re.search(r"\b(?:her|woman|girl|lady|mother|grandmother)\b", cumleler[i], re.I)
        yan = next((g.lower() for m in bulunan for g in m.groups() if g), "left")
        kisi, cep = "her" if kadin else "his", "pocket" if kadin or re.search(r"\b(?:robe|gown|tunic|kaftan|toga)\b", c, re.I) else "trouser pocket"
        c = re.sub(r"\b(an?)(\s+)(?=([a-z]))", lambda m: f"{('A' if m[1][0] == 'A' else 'a') + ('n' if m[3].lower() in 'aeiou' else '')}{m[2]}", c, count=1, flags=re.I)
        cumleler[i] = re.sub(r"\s*([.!?]*)$", lambda m: f", the end of {kisi} {yan} sleeve tucked deep into {kisi} {cep}{m[1]}", c, count=1)
    return "".join(cumleler)


_KISI_GIBI = re.compile(r"(?<!\blook)(?<!\blooks)(?<!\blooking)(?<!\blooked)(?<!\bseem)(?<!\bseems)(?<!\bdressed)(?<!\bdisguised)(?<!\bshaped)(?<!\bsomething)(?<!\bcarved)(?<!\bpainted)(?<!\bbuilt)(?<!\bsounds)(?<!\bsound),?\s+(?:just\s+|almost\s+)?like\s+"
                        r"(?:(?:(?:an?|two|three)\s+)?(?:(?:small|little|happy|excited|naughty|old|young|proud|tired|sleepy|lost|frightened|scared|real|five-year-old|drunken|drunk|newborn|sleeping|waiting|crying|laughing|dancing|hungry|curious|wounded|quiet|silent|shy|stubborn|sulking|patient|angry|grumpy|polite|bored|blind|serious|jealous|guilty)\s+){0,2}(?:"
                        r"headmaster|headmistress|schoolmaster|policeman|policewoman|guard|sentry|bodyguard|judge|waiter|waitress|butler|servant|doctor|surgeon|nurse|teacher|buyer|seller|customer|merchant|banker|scientist|farmer|passenger|champion|hero|student|pupil|painter|sculptor|fisherman|referee|lawyer|clerk|diplomat|tightrope\s+walker|priest|monk|nun|knight|warrior|samurai|ninja|thief|burglar|detective|conductor|bride|groom|magician|wizard|boxer|"
                        r"wrestler|gymnast|acrobat|athlete|swimmer|sailor|pirate|hunter|tourist|guest|stranger|sleepwalker|beggar|sultan|emperor|tailor|nobleman|boy|girl|child|kid|baby|toddler|schoolboy|schoolgirl|teenager|man|woman|king|queen|prince|princess|soldier|dancer|ballerina|ghost|clown|statue|general|captain|gentleman|lady|hero|father|mother|grandmother|grandfather|scarecrow|puppet|marionette|"
                        r"orchestra|choir|army|audience|congregation|parliament|children|kids|boys|girls|brothers|sisters|dancers|soldiers|statues|ghosts|kings|queens|thieves|acrobats|Indians|cowboys|campers|spies|pirates|sailors|strangers|lovers|conspirators|old\s+friends)(?:\s+(?:in|on|at|around|under|by)\s+(?:an?|the)\s+(?:[a-z]+\s+)?[a-z]+(?=\s*[,.;!?])|\s+(?:button|carry|hold|walk|danc|wait|look|listen|read|open|sleep|pray|greet|say|tell|teach|feed|comfort|count|climb|play|cross|hid|search|wash|dress|tuck|sign|conduct|plant|rock|bath)\w*ing\b"
                        r"(?:(?!\s+(?:and|while|as|but|then|until|before|when)\b)[^,.;!?])*|\s+of\s+(?:[a-z]+\s+)?[a-z]+(?=\s*[,.;!?]))?)\b(?=\s*[,.;!?]|\s+(?:and|while|as|but|then|until|before|when)\b)", re.I)          # "like a buyer of horses" (bostanda balkabağı, 234. tur)

# "with the mallet over his shoulder like a soldier's musket" (tersanedeki çocuk, 2 Ocak): asker çiziliyor, kişi ve el soruları düşüyordu
_KISININ_ESYASI = re.compile(r"(?<!\blook)(?<!\blooks)(?<!\blooking)(?<!\bshaped)(?<!\bsounds),?\s+(?:just\s+|almost\s+)?like\s+(?:an?|the)\s+(?:[a-z]+\s+)?(?:soldier|king|queen|knight|general|conductor|priest|sailor|pirate|hunter|warrior|ghost|mother|father|"
                             r"giant|dancer|surgeon|doctor|thief|bride|magician|wizard|witch|drummer|shepherd|boxer|cowboy|monk|sultan|emperor|cat|dog|puppy|kitten|horse|baby|child|bird|lion|lamb|snake)['’]s\s+(?:[a-z]+\s+)?[a-z]+(?=\s*[,.;!]|\s+(?:and|while|as|but|then|until|before|when)\b)", re.I)


# "The gap between the houses is wider than a man" (damdan dama atlayan genç, 2 Ocak): ölçü diye anılan kişi başkası sanılıyor, kişi ve el soruları düşüyordu
_KISI_KADAR = re.compile(r"(?P<fiil>\b(?:is|are|was|were|looks?|seems?))?(?P<virgul>,)?\s+(?:(?:much|far|even|a\s+little|no|not|almost|nearly|about)\s+)?(?:(?P<sifat>wid|broad|long|deep|high|thick|heavi|tall|bigg|larg)er\s+than|as\s+"
                         r"(?P<sif>wide|broad|long|deep|high|thick|heavy|tall|big|large)\s+as)\s+(?:an?|any|two|three)\s+(?:(?:grown|full-grown|tall)\s+)?(?:man|men|person|people|woman|women|adults?|humans?)\b(?!['’-])(?P<son>\s*,)?", re.I)


def benzetmesiz(metin: str, cizim: bool = False) -> str:
    """Modelin sözcüğü sözcüğüne çizdiği sözü siler. "the size of a large house cat" -> "small", "bigger than a cat" -> "large",
    "frost-nipped cheeks" -> "flushed cheeks", "spiderweb crack" -> "branching crack", "stands darker behind" -> "stands behind". cizim: çizim tarzındaki filmde
    kişinin kırmızı yanakları kalır."""
    def yaz(m: re.Match) -> str:
        kucuk, kiyas = (m[3] or m[5]).lower() in _KUCUK_CANLI.split(), (m[2] or "").lower()
        buyuk = kiyas in ("bigger", "larger", "taller") and not re.search(r"\b(?:no|not|hardly|barely)\b", m[1], re.I)
        boy = ("large" if buyuk else "small") if kucuk else "medium-sized" if kiyas in ("smaller", "shorter") else "huge"
        if not m[5] and re.search(r"\b(?:is|are|was|were|be|looks?|seems?)$", metin[:m.start()], re.I):      # "The dragon is no bigger than a cat."
            return f" {boy}{m[4] or ''}"
        surer = m[4] or re.match(r" (?!and\b|or\b)[a-z]", metin[m.end():])
        return boy if m[5] else f", {boy}," if surer else f", {boy}"
    metin = tek_kollu(_SEPETTEN.sub(r"\1 on \2", metin) if "basket" in metin else metin)
    metin = _UZUN_FAVORI.sub(r"\1sideburns", ucarak_biner(ipte_oturan(kani_dogal(postu_yaz(tuylu_yaka(tek_leke(turunu_yaz(elinde_tutar(metin)))))))))
    for kalip, yerine in AG:
        metin = kalip.sub(yerine, metin)
    # "covered in dust, laughing like children" (kurtarılan mağaracı, 2 Ocak): benzetmedeki çocuklar kareye çiziliyor, kişi sorusu da düşüyordu
    # "He throws his head back and laughs like a little boy": altmışlık kel hademe saçlı, bıyıksız, çocuk boyunda çizildi; "like a sword", "like a cat" ise kareyi bozmadı (6 prova çizimi, 2 Ocak)
    # "He combs it like a child before school", "They will open by themselves, like people, as soon as ..." (zeytinlik, fırın, 242. tur)
    metin = re.sub(r",?\s+like\s+(?:(?:an?\s+)?(?:child|children|boy|girl|schoolboy|schoolgirl)\s+(?:before|after|on\s+the\s+way\s+to)\s+(?:school|bed|a\s+party|church)|people(?=\s*[,.;!?]))", "", metin)
    metin = _KISININ_ESYASI.sub("", _KISI_GIBI.sub("", _BIRI_GIBI.sub("", metin)))
    # "She waves at it as if at a child leaving for school" (çay toplayan kadın, 2 Ocak): benzetmedeki çocuk kareye giriyor, kişi ve el soruları düşüyordu
    metin = re.sub(r",?\s+as\s+(?:if|though)\s+(?:at|to|for|with|from)\s+(?:an?|the|his|her)\s+[^.,;!?|]+(?=[.,;!?])", "", metin)
    # "He covers the open box with both hands as if it were a bird", "as if the devil were behind him" (müzik kutusu, 209. tur): benzetilen kuş da şeytan da kareye girer
    metin = _SANKI.sub("", metin)
    # "folding the edges slowly, as if tucking in a child", "the fish darkens, as if slipping underwater" (ayakkabı tamircisi, kürek, 256-257. tur): çocuk da su da karede yoktur; "as if listening" duruşu anlatır, kalır
    metin = re.sub(r",?\s+as\s+(?:if|though)\s+[a-z]+ing\s+(?:(?:[a-z]+\s+)?under\s?water|(?:(?:in|up|down|away|off|on|out|for|to|at|over|under|with)\s+)?(?:an?|the|his|her|its|it)\b)[^.,;!?|]*(?=[.,;!?])", "", metin)
    # "opens the book the way you open a door to a sleeping child", "though she could not hold a cat", "A finger the size of a sausage" (ciltçi, şahin, İskenderiye, 221. tur): çocuk, kedi ve sosis kareye giriyordu
    metin = _NASIL_ACAR.sub("", metin)
    metin = _SIGACAK.sub(r"very \1", metin)
    metin = _KADAR_IRI.sub(lambda m: f"{m[1]} {'thick' if re.match(r'finger|thumb', m[2], re.I) else 'big'} {m[2]}", metin)
    # "He lays the grapes in the cart as gently as an egg" (buz şarabı, 214. tur): arabaya yumurta çiziliyor; nasıl yaptığı kalır, benzetilen düşer
    metin = re.sub(r"\bas\s+((?!(?:near|ear|dai|week|fami|on|like|far)ly\b)[a-z]+ly|still|quiet|silent|light|white|pale|red|black|cold|heavy|warm|soft|hard|smooth|stiff|calm|flat|dry|thin)\s+as\s+(?:an?|the|his|her)\s+(?:(?!(?:and|while|as|but|before|in|on|at)\b)[\w-]+\s*){1,3}(?=[.,;!?]|\b(?:and|while|as|but|before|in|on|at)\b)",
                   lambda m: (m[1] if m[1].endswith("ly") else f"very {m[1]}") + (" " if metin[m.end():m.end() + 1].isalpha() else ""), metin)

    def olcu(m: re.Match) -> str:
        sifat = {"bigg": "huge", "big": "huge", "larg": "huge", "large": "huge", "heavi": "very heavy", "wid": "very wide"}.get((m["sifat"] or m["sif"]).lower(), f"very {(m['sifat'] or m['sif']).lower()}")
        return f"{m['fiil']} {sifat}{m['son'] or ''}" if m["fiil"] else f", {sifat}{',' if m['son'] or re.match(r' [a-z]', metin[m.end():]) else ''}"
    metin = _KISI_KADAR.sub(olcu, metin)
    if not cizim:
        metin = damari_dogal(gozyasini_sil(gozu_dogal(disi_dogal(burnu_dogal(yanagi_boyama(yanigi_dogal(kiragiyi_dogal(metin))))))))
    return KOYU_ARKA.sub(r"\1", AYAZ.sub("flushed", BENZETME.sub(yaz, metin)))


# İlk kareye çizilen şimşek klip boyunca gökte asılı kalır: "a faint blue glow from distant lightning flickers" diyen dünyada altı sahnenin
# altısında aynı çatal beş saniye kıpırdamadı, birinde iki beyaz topa döndü (3fx2t8g5, 25 Aralık). Klip metni (otonom_hareket) bu sözü zaten
# taşımaz, gök gürültüsü iş metninden seçilir: ikisi de değişmez. Elden çıkan, yara izine benzeyen ve olayın kendisi olan şimşek ("Lightning strikes the oak") kalır.
_SIMSEK = r"\b(?:lightning|thunderbolts?)\b(?![- ](?:fast|quick|speed|bugs?|rods?|reflexes))"
_SIFAT = r"(?:(?!(?:and|or|in|on|of|at|an?|the|with|from|by|for|to|into|over|under|as|while)\b)[\w-]+\s+){0,3}?"
_SIMSEGIN = rf"(?:(?:flash|bolt|fork|streak|vein|web|burst|sheet|crack)(?:e?s)?\s+of\s+)?{_SIFAT}{_SIMSEK}(?:\s+(?:bolts?|flash(?:es)?|storms?)\b)?"
_OZEL_SIMSEK = re.compile(
    rf"\b(?:shaped|like|scar|tattoo|emblem|symbol|logo|pattern|mark|crest|badge|hurls?|throws?|holds?|grips?|wields?|summons?|catch(?:es)?|raises?|shoots?|fires?|unleash(?:es)?|jars?|bottles?)\b[^.;]*{_SIMSEK}"
    rf"|{_SIMSEK}[- ](?:shaped|scar|tattoo|mark|symbol|emblem|logo|pattern|crest|badge)\b"
    rf"|{_SIMSEK}[^.;,]*\b(?:(?:from|in|around|between|along|inside|across|through)\s+(?:his|her|its|their|him|it|them|the\s+(?:[\w-]+\s+)?(?:jar|bottle|cage|sword|blade|staff|spear))\b"
    r"|(?:strik|hit|slam|blast)(?:es|s|ing)\b)", re.I)
_SIMSEK_SIL = (
    (re.compile(r"\b(?:lightning|thunderbolts?)\s+(?=storms?\b)", re.I), ""),
    (re.compile(rf"^(?:the\s+|an?\s+)?{_SIFAT}{_SIMSEGIN}\s+(?:reveals?|illuminates?|lights?(?:\s+up)?|exposes?|shows?|catches|outlines?|silhouettes?)\s+(?!up\b|(?:the\s+)?(?:[\w-]+\s+)?(?:sky|clouds?|horizon|night)\b)(?=\w)",
                re.I), "cold light falls on "),
    # "Lightning flashes through the shutters as she wrings a cloth" (köy ebesi, 2 Ocak): odanın içine fırtına bulutu yazılıyordu
    (re.compile(rf"^(?:the\s+|an?\s+)?{_SIFAT}{_SIMSEGIN}\s+(?:\w+ly\s+)?(?:flash(?:es)?|flickers?|flares?|pulses?|glows?|shines?|comes?|bursts?|blazes?)\s+(?=(?:through|behind|outside|beyond|in|across|against)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){{0,2}}?"
                r"(?:windows?|shutters?|curtains?|blinds|glass|panes?|doorway|door|skylight|portholes?|slats|windshield)\b)", re.I), "dim stormy light comes "),
    (re.compile(rf"^(?:lit(?:\s+up)?|illuminated|framed|silhouetted)\s+(?:by|against|in)\s+(?:the\s+|an?\s+)?{_SIFAT}{_SIMSEGIN}[^,.;!?]*", re.I), ""),
    (re.compile(rf"\b(light|glow|shimmer)\s+(?:from|of|cast\s+by)\s+(?:the\s+|a\s+)?{_SIFAT}{_SIMSEK}", re.I), r"\1"),
    (re.compile(rf"\s+(?:and|or)\s+{_SIFAT}{_SIMSEK}(?=\s*(?:[,;.!?]|$))", re.I), ""),
    (re.compile(rf"^(?:in|by|with|under|between)\s+(?:the\s+|an?\s+|each\s+|every\s+)?{_SIFAT}{_SIMSEGIN},?\s+(?=(?:he|she|it|they|the|an?|his|her)\b)", re.I), ""),
    (re.compile(rf"(?:^|,?\s+)(?:and\s+)?(?:with|as|while|when|(?:lit(?:\s+up)?|illuminated|split|torn|broken|cracked)\s+(?:open\s+)?by|streaked\s+with)\s+(?:the\s+|an?\s+)?{_SIMSEGIN}"
                r"(?:(?=\s+(?:over|above|near|beside|behind)\s[^,.;!?]*\b(?:left|right)\b)|(?!\s+(?:over|above|near|beside|behind)\s[^,.;!?]*\b(?:left|right)\b)(?:(?!\s+(?:rises?|stands?|lies|and\s+(?:he|she|it|they|the|an?|his|her|[a-z]+s)|(?:his|her|its)\s+\w+)\b)[^,.;!?])*)", re.I), ""),
)
_SIMSEK_KENDI = re.compile(rf"^(?:and\s+|the\s+|an?\s+|one\s+)?{_SIFAT}{_SIMSEGIN}(?:(?!\s+(?:and|as|while)\s+(?:he|she|it|they|the|an?|his|her)\b)[^,.;!?])*", re.I)
BULUT = "dark storm clouds fill the sky"


def simseksiz(metin: str) -> str:
    """Gökteki şimşeği kare metninden çıkarır."""
    if not re.search(_SIMSEK, metin, re.I):
        return metin
    bulutlu, cumleler = False, []
    bulut = "dim stormy light comes through the window" if any(_ic_mekan(x) for x in _cumleler(metin)) else BULUT
    for cumle in _cumleler(metin):
        parcalar = []
        for parca in re.split(r"(?<=[,;])\s+", cumle):
            if re.search(_SIMSEK, parca, re.I) and not _OZEL_SIMSEK.search(parca):
                for kalip, yerine in _SIMSEK_SIL:
                    parca = kalip.sub(yerine, parca)
                if re.search(_SIMSEK, parca, re.I) and (m := _SIMSEK_KENDI.match(parca)):
                    parca = "" if bulutlu and not parca[m.end():].strip(",;.!? ") else bulut + parca[m.end():]
                    bulutlu = True
                if not parca.strip(",;.!? "):
                    continue
            parcalar.append(parca)
        if parcalar:
            yeni = re.sub(r"[,;]+$", "", " ".join(parcalar))
            cumleler.append(yeni[:1].upper() + yeni[1:] + (cumle[-1] if cumle[-1] in ".!?" and yeni[-1] not in ".!?" else ""))
    return " ".join(cumleler)


# "While distant thunder rolls faintly" güneşli gökyüzüne çatal şimşek çizdirdi (zedvib8d, 26 Aralık). Gök gürültüsü sestir: sesi iş metninden
# seçilir, kare metninden çıkar. "The waves thunder against the cliff" ve "a horse named Thunder" ses değildir, kalır.
_GUR_SIFAT = r"(?:(?:distant|low|heavy|deep|faint|muffled|sudden|rolling|booming|far-?off|faraway|loud|sharp|soft|ominous|constant|violent|deafening|great|single|first|last)\s+)*"
_GUR = (rf"(?:(?:the|an?|one|another|each|every)\s+)?{_GUR_SIFAT}(?:(?:clap|crack|peal|roll|rumble|rumbling|boom|burst|roar|sound|crash|growl|echo)(?:e?s)?\s+of\s+{_GUR_SIFAT})?"
        r"thunder\b(?![-\u2011'’]|\s+(?:gods?|clouds?|birds?|storms?|stones?|mountain)\b)")
_GUR_ISI = (r"(?:\s+(?:\w+ly\s+)?(?:roll|rumbl|crack|boom|growl|echo|roar|clap|crash|shak|rattl|murmur|mutter|grumbl|sound|break|split|follow|answer|fill|drown|is\s+heard|can\s+be\s+heard)(?:e?s|ing|e)?\b"
            r"(?:(?!\s+(?:(?:and|as|while)\s+)?(?:he|she|it|they)\b)[^,.;!?])*)?")
_GURLEME = (
    (re.compile(rf"^(?:with|at|under|between|amid|beneath)\s+{_GUR},?(?:$|\s+(?=(?:the|an?|his|her|he|she|it|they)\b))", re.I), ""),
    (re.compile(rf"^(?:(?:and|while|as|with|when|then)\s+)*{_GUR}{_GUR_ISI}(?=\s*[,.;!?]*$|\s+(?:(?:and|as|while)\s+)?(?:he|she|it|they)\b)", re.I), ""),
    (re.compile(rf"(?<=\w)\s+(?:and|while|as|with|when|to|at|by|amid)\s+{_GUR}{_GUR_ISI}(?=\s*[,.;!?]*$)", re.I), ""),
)


def gurlemesiz(metin: str) -> str:
    """Kare metninden gök gürültüsünün sesini çıkarır."""
    if not re.search(r"\bthunder\b", metin, re.I) or re.search(r"(?<=[\w,;]\s)Thunder\b|\bThunder(?:['’]s\b|,?\s+(?:is\s+)?an?\b)", metin):       # atın adı
        return metin
    cumleler = []
    for c in _cumleler(metin):
        kalan = []
        for p in re.split(r"(?<=[,;])\s+", c):
            for kalip, yerine in _GURLEME:
                if (yeni := kalip.sub(yerine, p)) != p:
                    p = re.sub(r"^(?:and|as|while)\s+", "", yeni.strip())
            if p.strip(",;.!? "):
                kalan.append(p)
        if kalan:
            yeni = re.sub(r"^and\s+|[,;]+$", "", " ".join(kalan), flags=re.I)
            cumleler.append(yeni[:1].upper() + yeni[1:] + (c[-1] if c[-1] in ".!?" and yeni[-1] not in ".!?" else ""))
    return " ".join(cumleler)


# "His breath fogging" diyen yakın plan karesinde yüzü örten yoğun duman çizildi, klip bununla başladı (3fx2t8g5).
_NEFES = re.compile(r"(?:^|\s+)(?:(?:and|as|while|with)\s+)*(?:(?:his|her|its|their|the\s+[\w-]+['’]s)\s+)?(?:[\w-]+\s+)?breath(?:s|ing)?\s+(?:(?:is|are|comes?|coming|hangs?|hanging|rises?|rising)\s+)?"
                    r"(?:(?:\w+ly|out|in|thick|pale|white|small|short|faint)\s+)*(?:(?:fogg?|steam|mist|smok|billow|condens|whiten)(?:e?s|ing|e)?\b|(?:cloud|plum|puff)(?:e?s|ing)?\b(?!\s+(?:the|his|her|its|an?)\b)|"
                    r"(?:form|turn)(?:s|ing)\s+(?:[\w-]+\s+){0,3}(?:clouds?|plumes?|mist|fog|steam|vapou?r)\b|visible\b)[^,.;!?]*", re.I)


_SANKI = re.compile(r",?\s+as\s+(?:if|though)\s+(?:(?:it|he|she|they|this|that|the\s+[\w-]+)\s+(?:were|was|is)\s+(?:an?|the|his|her|another)\s+[^.,;!?|]+|(?:an?|the|his|her)\s+(?:[\w-]+\s+)?[\w-]+\s+(?:were|was)\s+[^.,;!?|]+|(?:it|he|she|they|this|that|the\s+[\w-]+|nothing|time|someone|somebody|something)\s+(?:had|has|have)\s+[^.,;!?|]+|(?:it|he|she|they)\s+(?:were|was)\s+(?:still|already|back|somewhere|alone)\b[^.,;!?|]*|(?:he|she|they)\s+(?:were|was)\s+[a-z]+ing\s+an?\s+[^.,;!?|]+|"
                    r"(?:holding|cradling|carrying|rocking|greeting|stroking|feeding|dancing\s+with|talking\s+to|speaking\s+to)\s+(?:an?|the|his|her)\s+[^.,;!?|]+|(?:someone|somebody|anyone|a\s+(?:child|baby|man|woman))\s+(?:were|was|is)\s+[^.,;!?|]+|(?:against|to|toward|on(?!\s+a\s+sled\b)|under|beside|behind|from|into|onto|in|by)\s+(?:an?|another|some|someone|somebody|the|his|her)\b[^.,;!?|]*)(?=[.,;!?])", re.I)
_NASIL_ACAR = re.compile(r",?\s+(?:just\s+|exactly\s+)?the\s+way\s+(?:you|one|we|people|others|children|mothers|fathers|(?:an?|other)\s+[\w-]+)\s+[^.,;!?|]+(?=[.,;!?])|"
                         r",?\s+when\s+you\s+(?:close|shut|open)\s+your\s+eyes\b|"          # "It has the color of the sun when you close your eyes" (Benin'de dökümcü, 222. tur)
                         r",?\s+though\s+(?:he|she|it|they)\s+(?:could|would)(?:\s+not|n['’]t|\s+hardly|\s+barely)\s+[^.,;!?|]+(?=[.,;!?])", re.I)
# "The hole is big enough for a dolphin to swim through" (ağ onaran balıkçı, 222. tur): kareye yunus giriyordu; "big enough for the boy" filmdeki çocuktur, kalır
_SIGACAK = re.compile(r"\b(big|large|wide|high|deep|tall|small|narrow)\s+enough\s+(?:for\s+(?:an?|two|three|ten)\s+(?:[a-z]+\s+){1,2}to\s+[a-z]+(?:\s+(?:through|in|into|under|inside|on|over|across|up))?|to\s+(?:hide|swallow|hold|fit)\s+an?\s+(?:[a-z]+\s+)?[a-z]+)(?=\s*[.,;!?]|\s+and\b)", re.I)
# "It opens all at once, like someone who has been holding a secret" (orkide, 224. tur): benzetilen kişi başkası sanılıyor, kişi ve el soruları düşüyordu
_BIRI_GIBI = re.compile(r"(?<!\blook)(?<!\blooks)(?<!\blooking)(?<!\blooked)(?<!\bseem)(?<!\bseems)(?<!\bdressed)(?<!\bsounds)(?<!\bsomething),?\s+(?:just\s+|almost\s+|exactly\s+)?like\s+(?:someone|somebody|anyone|people|those|"
                        r"(?:an?|the)\s+(?:[a-z]+\s+)?(?:person|man|woman|child|boy|girl|mother|father|king|queen|thief|doctor|teacher|soldier|guest|friend|animal|bird|cat|dog|horse|fish|eye))\s+(?:who|that|[a-z]+ing)\b"
                        r"(?:(?!\s+(?:and|while|as|but|then|until|before)\b)[^.,;!?|])*(?=\s*[.,;!?]|\s+(?:and|while|as|but|then|until|before)\b)", re.I)
_KADAR_IRI = re.compile(r"\b(an?|one|his|her)\s+(fingers?|thumbs?|hands?|fists?|palms?|feet|foot)\s+(?:the\s+size\s+of|as\s+(?:big|thick|large|fat)\s+as)\s+(?:an?\s+)?(?:(?:dinner|frying|soup)\s+)?"
                        r"(?:sausages?|shovels?|plates?|hams?|spades?|potatoes|potato|cucumbers?|bananas?|carrots?|bricks?|loaf|loaves|pans?|melons?|tree\s+roots?)\b", re.I)
# "He exhales a long, heavy breath while checking the broken neck" (240. prova, 1 Ocak): ılık atölyede ağzından sigara dumanı gibi bulut çıktı. Durağan karede
# verilen nefes inen omuzdur. Eline, cama, ateşe üfleyen, duman çıkaran ve hayvan olduğu gibi kalır.
_VERILEN_NEFES = re.compile(r"\b(?:(?P<e>exhal(?:es|ing)|breath(?:es|ing)\s+out)(?:\s+(?:(?:a|an|one|his|her)\s+)?(?:[\w-]+,?\s+){0,3}?(?:breaths?|sighs?|air)\b|(?:\s+\w+ly\b){0,2}(?:\s+(?:in|with)\s+relief\b)?)|"
                            r"(?P<l>let(?:s|ting)\s+out|releas(?:es|ing)|blow(?:s|ing)\s+out)\s+(?:a|an|one|his|her)\s+(?:[\w-]+,?\s+){0,3}?(?:breaths?|sighs?)\b)(?:\s+of\s+relief\b)?(?:\s+(?:\w+ly\s+)?through\s+(?:(?:his|her|pursed|parted|clenched|the)\s+)+(?:nose|nostrils|lips|teeth|mouth)\b)?"
                            r"(?!\s+(?:(?:[\w-]+,?\s+){0,4}?(?:smoke|fire|flames?|steam|bubbles?|breaths?)|on|onto|into|over|against|at|across)\b)", re.I)


def _omzu_iner(c: str) -> str:
    kim = re.search(r"\b(he|his|she|her)\b", c, re.I)
    if not kim or re.search(r"\b(?:smok\w*|cigar\w*|pipe|hookah)\b", c, re.I):
        return c
    onun = "his" if kim[1].lower() in ("he", "his") else "her"
    # "The yak puts its nose in his hood and breathes out" (Nepal, 227. tur): soluyan hayvandır, adamın omuzları iniyordu
    if (m := _VERILEN_NEFES.search(c)) and (x := re.search(r"(?:^|[.!?]\s+)The\s+((?:[a-z]+\s+)?[a-z]+)\b[^.!?]*$", c[:m.start()])) and set(x[1].split()) & _HAYVAN_ADI and re.search(r"\bits\b", x[0]):
        return c
    c = _VERILEN_NEFES.sub(lambda m: f"{'lowering' if re.match(r'(?:exhaling|breathing|letting|releasing|blowing)', m[0], re.I) else 'lowers'} {onun} shoulders", c, count=1)
    # "He exhales, shoulders sinking" (havuzdaki çocuk, 209. tur): aynı omuz iki kez yazılıyordu
    return re.sub(r"\b(lower(?:s|ing)\s+(?:his|her)\s+shoulders),?\s+(?:and\s+)?(?:(?:his|her|the)\s+)?shoulders\s+(?:(?:finally|slowly|visibly)\s+)?(?:sink|drop|sag|slump|fall|loosen|relax|lower)(?:s|ing|ping|ging)?\b(?!\s+(?:against|onto|into))", r"\1", c, flags=re.I)


# "He lifts the lid, and his breath clouds over a dozen wrinkled beans. He picks one up" (buzdaki tohum kasası, 217. tur): buhar atılınca altındaki fasulyeler de gidiyor, "one" karşılıksız kalıyordu
_NEFESIN_ALTI = re.compile(r"\b(his|her)\s+(?:[\w-]+\s+)?breath\s+(?:clouds|fogs|steams|plumes|mists|puffs|smokes)\s+over\s+(?=(?:an?|the|two|three|four|five|six|some)\s+(?!(?:[\w-]+\s+){0,2}?(?:air|snow|ice|water|street|city|town|roofs?|ground|road|"
                           r"crowd|field|lake|river|sea|scarf|collar|shoulders?|glass|window|pane)\b))", re.I)


def dumansiz(metin: str) -> str:
    """Kare metninden nefesin buharını çıkarır."""
    metin = _NEFESIN_ALTI.sub(lambda m: f"{'he' if m[1].lower() == 'his' else 'she'} leans over ", metin)
    # "leaning so close that her breath fogs the glaze" (altınla onarılan kâse, 249. tur): buhar atılınca cümle "leaning so close that." diye yarım kalıyordu
    if (m := re.search(r"\bso\s+(close|near|low)\s+that(?=\s+(?:his|her|their|its)\s)", metin, re.I)) and _NEFES.match(metin, m.end()):
        metin = f"{metin[:m.start()]}{m[1]}{metin[m.end():]}"
    if _VERILEN_NEFES.search(metin):
        metin = " ".join(map(_omzu_iner, _cumleler(metin)))
    if not re.search(r"\bbreath(?:s|ing)?\b", metin, re.I):
        return metin
    metin = re.sub(r"\b(breath(?:ing)?\s+is\s+[\w-]+)\s+and\s+visible\b(?:\s+in\s+the\s+(?:[\w-]+\s+){0,2}?air)?", r"\1", metin, flags=re.I)
    cumleler = []
    for c in _cumleler(metin):
        parcalar = re.split(r"(?<=[,;])\s+", c)
        kalan = [y for y in (_NEFES.sub("", p) for p in parcalar) if y.strip(",;.!? ")]
        if kalan == parcalar:
            cumleler.append(c)
        elif kalan:
            y = re.sub(r"[\s,;.!?]+$", "", re.sub(r"^and\s+", "", " ".join(kalan), flags=re.I))
            kim = re.match(r"(?:his|her|its)\b", c, re.I)
            y = f"{kim[0]} {y[:1].lower()}{y[1:]}" if kim and re.match(r"(?:eyes|gaze|jaw|brows?|mouth|lips|teeth|fists?|hands?|shoulders)\b", y, re.I) else y
            cumleler.append(y[:1].upper() + y[1:] + (c[-1] if c[-1] in ".!?" else ""))
    return " ".join(cumleler) or metin


# Kare tek an gösterir. "Close-up of his hand gripping the wallet, then pulls back to a wide shot as he walks toward the exit" aynı adamı hem önde hem
# kapıda, "the crystal hovering beside it ... where the fragment now rests on a pedestal" iki kristal çizdirdi (0x5t4fmc, 2tzx9lmn; 26 Aralık).
# Kameranın sonraki hareketi ve eşyanın sonraki yeri yalnız klip metninde kalır: adam klipte cüzdanı koyup kapıya yürüdü. Kahramanın "then" ile başlayan ikinci
# işi kareden de atılmaz: robotun hamur kasesi kayboldu, sıçrayan hamur havada kaldı.
_KAMERA_OZNE = re.compile(r"^(?:(?:the|an?)\s+)?(?:camera|(?:[\w-]+\s+){0,4}(?:shot|close-up|closeup|view|framing))\b", re.I)
_KAMERA_SONRASI = re.compile(r",?\s+(?:(?:(?:and|but)\s+)?(?:then|finally|before)\s+(?:\w+ly\s+)?(?:pull|pan|tilt|zoom|cut|doll|crane|widen|push|swing|move|moving|drift|glid|track|rise|rising|"
                             r"rack)\w*|and\s+(?:\w+ly\s+)?(?:pull|zoom)(?:s|ing)\s+(?:back|out|away))\b[^.;!?]*", re.I)
_SONRAKI_YER = re.compile(r",?\s+where\s+the\s+(?:[\w-]+\s+){0,2}?([\w-]+)\s+now\s+(?:rests?|sits?|lies?|stands?|hangs?|floats?|hovers?|waits?)\b[^.;!?]*", re.I)


def tek_an(metin: str) -> str:
    """Kare metninden kameranın ve eşyanın sonraki anını çıkarır."""
    if not re.search(r"\b(?:then|finally|before|now|pull\w*|zoom\w*)\b", metin, re.I):
        return metin
    cumleler = _cumleler(metin)
    for n, c in enumerate(cumleler):
        yeni = _KAMERA_SONRASI.sub("", c) if _KAMERA_OZNE.match(c) else c
        onceki = " ".join(cumleler[:n])
        yeni = _SONRAKI_YER.sub(lambda m: "" if re.search(rf"\b{re.escape(m[1])}\b", f"{onceki} {c[:m.start()]}", re.I) else m[0], yeni)
        if yeni != c and len(yeni.split()) > 3:
            cumleler[n] = yeni.rstrip(" ,;.!?") + (c[-1] if c[-1] in ".!?" else "")
    return " ".join(cumleler)


KIMLIK = ("Candid frame from the middle of a take of the same film, from a clearly different camera position and angle than the "
          f"reference image. {DOGAL} Exactly the same character: same face, age, body, clothes and hair. {ANATOMI} Same "
          "objects, location, weather, time of day, light direction and color palette. Every object exists only once in the image.")

# Metin sınırı aşılınca KIMLIK'in yerine: kahraman ve mekân cümlelerine yer açar. Aynı tohumla yedi karede sonuç aynı kaldı.
KISA_KIMLIK = ("Candid frame from the middle of a take of the same film as the reference image, from a clearly different camera position "
               "and angle. The character is caught unposed in mid-action, weight shifting, gaze on what is happening. Exactly the same "
               "character: same face, age, body, clothes and hair, with an anatomically correct body. Same place, weather, "
               "time of day, light and colors. Every object exists only once.")

# Dizinin yeni bölümü: yalnız kahraman taşınır, mekân ve ışık yeni metinden gelir (KIMLIK eski mekânı da taşırdı).
DIZI_KIMLIK = ("New episode of the same film series, set in a completely new location. Exactly the same character as in the reference "
               "image: same face, age, body proportions, clothes and hair, with the same colors and materials. Only the "
               "character comes from the reference image; the location, objects, weather, light and background are new, as described here.")

# Mert'in telefonla çektiği fotoğraftaki evcil hayvan, oyuncak, eşya ya da çizim. Önce filmin tarzında düz fonda portresi çizilir, ana görsel ona
# bakar: fotoğraftan doğrudan orman sahnesine çizilince çocuk çizimindeki canavarın üçüncü gözü burun oldu, portreden geçince iki tohumda da üç göz
# ve iki kol çıktı (28 Aralık denemesi).
FOTO_PORTRE = ("The reference image is a photo or drawing of the main character: exactly the same individual, same shape, face, markings, colors and "
               "materials, now as a real solid character; everything else in it is gone. {}, alone, the whole body visible, on a plain light grey "
               "studio background, soft even light. {}")

# Aynı filmde başka yerde geçen sahne. KIMLIK burada işe yaramıyor: "fenerin lamba odasında" diyen sahne, dünya tarifi ve
# "same location" yüzünden hep rıhtımda çizildi; yer açıkça yazılıp dünya tarifi çıkarılınca oda çizildi (23 Aralık denemesi).
YER_KIMLIK = ("Next shot of the same film, now in a completely different place. Exactly the same character as in the reference image: "
              "same face, age, body, clothes and hair, with the same colors and materials. Only the character, the color "
              "palette and the time of day come from the reference image; the place and everything in the background are new, as described "
              f"here. {DOGAL} {ANATOMI} Every object exists only once in the image.")
# YER_KIMLIK'in metin sınırı aşılınca kullanılan kısa hâli
KISA_YER_KIMLIK = ("Next shot of the same film, now in a completely different place. Exactly the same character as in the reference image: "
                   "same face, age, body, clothes and hair, with an anatomically correct body, caught unposed in "
                   "mid-action, gaze on what is happening. Only the character, the color palette and the time of day come from the "
                   "reference image; the place and everything in the background are new, as described here. Every object exists only once.")
# Ayrıntı planı (sahnenin ortasına kesilen "Macro insert shot of the bank card"): kahramanın yüzü ve duruşu istenmez. "The rest of the scene is a
# soft blur" odayı buğulu gösteriyordu; "with the rest of the scene still recognizable" ise fenerin arkasına kahramanı koydu (26 Aralık).
AYRINTI_KIMLIK = ("Detail shot of the same film as the reference image, taken from very near: the detail described here fills the whole "
                  "frame from edge to edge, in sharp focus down to its smallest texture. {} Every object exists only once in the image.")
# Model ana görselin arka planını olduğu gibi kopyalıyor: KIMLIK'in "clearly different camera position" sözüne karşın altı sahnenin arkasında aynı
# kule, aynı ay aynı yerde durdu, film tek fotoğrafın önünde oynanmış gibiydi. "Low angle", "reverse angle", "the camera has turned to the left side"
# da hiçbir şeyi değiştirmedi. Yer ile kişi ayrı referans olunca ve yerin resmi boş ana görselin bir yanından kesilince kamera gerçekten o yana
# döndü; yer, kişi ve ışık aynı kaldı (27 Aralık, dört sahnenin dördü).
# Yerin görseli en sonda: başta durunca iki kişilik sahnede işler yer değiştirdi, süpürge kıza, şemsiye adama geçti.
YAN_KIMLIK = (f"Candid frame from the middle of a take. {DOGAL} The first reference image shows the main character: exactly the same face, age, "
              f"body, clothes and hair as in that image; its plain background is not in this shot. {ANATOMI} The last reference image "
              "shows the place behind the action in this shot: everything happens inside that place, lit by its light. Same weather, time of day, "
              "light direction and color palette. Every object exists only once in the image.")
KISA_YAN_KIMLIK = ("Candid frame from the middle of a take. The character is caught unposed in mid-action, weight shifting, gaze on what is happening. "
                   "The first reference image shows the main character: exactly the same face, age, body, clothes and hair, with an "
                   "anatomically correct body, without its plain background. The last reference image shows the place behind the action, lit by its "
                   "light. Same weather, time of day, light and colors. Every object exists only once.")
YAN_PORTRE = ("The same {0} as in the reference image, alone, the whole body visible, {1}, on a plain light grey studio background, "
              "soft even light. Exactly the same face, age, body, clothes and hair, with the same colors and materials.")
BOS_YER = ("The same place with nobody in it: remove the {0}. The ground and the background continue naturally where the {0} was. Keep "
           "everything else exactly the same: same camera, buildings, objects, light, weather and colors.")
YAN_PAY, YAN_UST = 0.42, 0.30           # ana görselden kesilen parçanın eni ve boyu, üstten başladığı yer
YAN_DENEME = 2                          # bu kadar denemede tutmayan sahne eskisi gibi ana görsele bakılarak çizilir
YAN_ACIK = os.environ.get("MERT_ACI", "1") != "0"
AYNI_YER = "Same materials, clothes, place, light direction and color palette."
AYRI_YER = "Same materials, clothes and color palette; the place is a completely different one, as described here."
# On bir yaşındaki çocuğun parmağı yakın planda kıllı bir yetişkin eli çıktı; bu cümleyle iki tohumda da genç ve pürüzsüz (28 Aralık)
COCUK_ELI = "The {0} in the shot {1} the small, smooth {0} of a child."
_ELI = re.compile(r"\b(?:his|her)\s+(?:(?!and\b|on\b)[\w-]+\s+){0,2}?(hands|palms|fists|(?:hand|palm|fist|finger|fingertip|thumb|wrist)s?)\b", re.I)
KISININ = re.compile(r"\b(?:his|her|their|hands?|fingers?|fingertips?|palms?|paws?|sleeves?|wrists?|arms?)\b", re.I)       # ayrıntıda kişi de görünür
# Başka yerde geçen sahnenin düzeni: "kahraman. yer cümlesi. sahne. stil." Dünya tarifi yazılmaz, yer cümlesi bunlardan biriyle başlar.
BASKA_YER = re.compile(r"(Inside|Elsewhere)\b")

# Sahnelerdeki ikinci kişi: worker geçtiği her sahnede dünya ya da yer cümlesinden sonra birebir aynı "Second character: ..."
# cümlesini yazar. Tek bir portresi çizilip ikinci referans olarak verilir; yoksa her sahnede başka biri çıkıyor ve kahramanın
# zırhını giyiyordu (24 Aralık kartal videosu).
IKINCI = re.compile(r"\bSecond character:\s*(.+?[.!?])(?=\s|$)\s*")
IKINCI_KIMLIK = ("The second reference image shows another character: {tarif} Same face, hair, age, body and clothes as in that image, "
                 "wearing nothing of the main character; its plain wall is not in this shot.")
KISA_IKINCI = ("The second reference image shows another character: {tarif} Same face, hair, age, body and clothes as there, wearing "
               "nothing of the main character, without its plain wall.")
# İkinci karakter gerçek hayvansa insan sözcükleri ("face, hair, clothes, wearing") yazılmaz: baykuşun yerine ikinci bir çocuk çizildi,
# kaldığı karede göğsünden kol çıktı. Kahraman insansa sahnenin ilk cümlesi ikisini sayar: "the boy" ile "the character" iki ayrı çocuk oluyordu.
IKINCI_HAYVAN = ("The second reference image shows another character: {tarif} It is a real living {ad} exactly as in that image: the body, "
                 "proportions and posture of a living {ad}, covered in {ortu}; its plain wall is not in this shot.")
KISA_IKINCI_HAYVAN = ("The second reference image shows another character: {tarif} It is a real living {ad} exactly as there, covered in {ortu}, "
                      "without its plain wall.")
# Altı tekerlekli keşif robotundan "same face, hair, age, body and clothes" isteniyordu: yan karakter robotsa, oyuncaksa yapısı istenir (31 Aralık, metin provası)
IKINCI_MAKINE = ("The second reference image shows another character: {tarif} It is built exactly as in that image: the same shape, size, parts, colors and "
                 "materials; its plain wall is not in this shot.")
KISA_IKINCI_MAKINE = "The second reference image shows another character: {tarif} It is built exactly as there, without its plain wall."
INSAN_VE_HAYVAN = "One {} and one real living {} act in this shot."
INSAN_VE_MAKINE = "One {} and one {} act in this shot."
# Üç kişi aynı karede (kanal sahibi "üçü sarılsın" derse): worker ikinci kişinin cümlesinin ardına aynı biçimde "Third character: the grandmother, a ..." yazar.
KISI_ETIKETI = ("Second character:", "Third character:")
UCUNCU = re.compile(r"\bThird character:\s*(.+?[.!?])(?=\s|$)\s*")
UCUNCU_KIMLIK = ("The third reference image shows one more character: {tarif} Same face, hair, age, body and clothes as in that image, "
                 "wearing nothing of the other characters; its plain wall is not in this shot.")
# Üçüncü karakter hayvansa ona da insan sözcükleri ("face, hair, clothes") yazılmaz (bkz. IKINCI_HAYVAN)
UCUNCU_HAYVAN, KISA_UCUNCU_HAYVAN, UCUNCU_MAKINE, KISA_UCUNCU_MAKINE = (
    x.replace("second reference image shows another", "third reference image shows one more") for x in (IKINCI_HAYVAN, KISA_IKINCI_HAYVAN, IKINCI_MAKINE, KISA_IKINCI_MAKINE))
KISA_UCUNCU = "The third reference image shows one more character: {tarif} Same face, hair, age, body and clothes as there, without its plain wall."
# İki kişinin kimlik sözü ayrı ayrı yazılınca yerin cümlesi metin sınırının dışında kalıyor, sağanakta geçen filmin finali kuru güvertede çiziliyordu (29 Aralık)
IKISININ_KIMLIGI = " Both keep the same face, hair, age, body and clothes as there, wearing nothing of the main character, without the plain walls."
UC_KISILIK = "{} act in this shot, each only in their own clothes: {}, {} and {}."
UC_KISI_SAY = "{} act in this shot: {}, {} and {}."
IKI_KISI_VE_HAYVAN = "{} and one real living {} act in this shot, each person only in their own clothes: {} and {}."
# Dede kayışı sıkar, torun eşeğin boynunu okşarken eşeğin başı dedenin önlüğünün arkasında kayboldu, bir denemede tek kulağı kaldı (31 Aralık, 15:00 provası).
# Yanlarında yalnız yürüyen hayvana yazılmaz: metin sınırında yerin ve giysinin cümlesini düşürürdü.
HAYVANIN_BASI = " The whole head of the {ad}, with both eyes and both ears, is in plain sight, in front of everyone's clothes."
_BASI_GORUNMEZ = re.compile(r"\b(?:behind|away\s+from|hid(?:es?|ing|den)|cover\w*|bur(?:y|ies|ied|ying)|dig(?:s|ging)?|curl(?:s|ed)|sleep\w*|asleep|distan\w+|under(?:neath)?|inside|flies|flying|swims?|swimming)\b", re.I)
_HAYVANLA_IS = (r"\b(?:strok|pet(?=s|t)|pat(?=s|t)|check|saddl|brush|comb|feed|bandag|wrap|treat|clean|wash|examin|inspect|touch|load|unload|harness|t[iy]|unt[iy]|fre|calm|sooth|help|lift|"
                r"pull|push|shear|milk|kneel|crouch|lean|lead|hold|steady|steadi|hug|embrac|clutch|grab|grip|grasp|cling|rub|scratch|tug|cuddl|nuzzl)[tpmbg]?"
                r"(?:es|s|ing)\s+(?:(?:up|against|beside|over|toward|around|by|onto|on\s+to|to|next\s+to)\s+)?"
                r"(?:the|his|her|their)\s+(?:[\w-]+\s+){0,2}?%s\b")
# Olayın ana nesnesi: worker kullanıldığı her sahnede ikinci kişinin yerinde birebir aynı "Key object: the bank card, a ..." cümlesini
# yazar. Tek görseli çizilip referans verilir; yalnız metinle aynı kart bir sahnede kimlik kartı, birinde banknot, birinde ışıklı
# levha çizildi, referansla üç sahnede de aynı mavi kart çıktı (24 Aralık denemesi).
NESNE = re.compile(r"\bKey object:\s*(.+?[.!?])(?=\s|$)\s*")
NESNE_KIMLIK = ("The {sira} reference image shows the key object: {tarif} Same shape, color and material as in that image, at its real "
                "natural size; the plain background of that image is not in this shot.")
KISA_NESNE = ("The {sira} reference image shows the key object: {tarif} Same shape, color and material as there, at its real size, "
              "without its plain background.")
# Ana karede kişi boydandır, yüzü boyun %6-10'udur: 1280 piksellik karede yüz portrelere bakılmadan çizilince aynı kurye üç sahnede üç ayrı adam oldu
# (28 Aralık). Kişi başına bir kez yakın portre çizilir, yüzün göründüğü sahnelere ek referans olur (bkz. otonom_kimlik).
YUZ_PORTRE = ("Close-up portrait photograph of the same person as in the reference image, the head and shoulders fill the frame. Exactly the same person: same face "
              "shape, eyes, eyebrows, nose, lips, jaw, skin, facial hair, hairline and age. {tarif} The person faces the camera with a calm, natural expression, both "
              "eyes open and clearly visible. Even soft daylight, plain light grey studio background. Realistic photograph, 85mm lens, sharp focus on the eyes, "
              "natural skin texture with visible pores.")
YUZ_FOTO = ("Close-up portrait photograph of a real person, the head and shoulders fill the frame. {tarif} The person faces the camera with a calm, natural expression, "
            "both eyes open and clearly visible. Even soft daylight, plain light grey studio background, 85mm lens, true skin with fine pores and small irregularities.")
# Şapkasını başkasının başına koyan bekçinin portresi şapkalıydı: karede kendi başında ikinci bir şapka kaldı (iki tohumun ikisinde, 28 Aralık)
# Yüzü daha dar kırpmak yetmedi, portresiz çizim de şapkayı geri getirdi; başı açık portreyle iki tohumda da tek şapka çizildi. Portreye yalnız
# "the head is bare" yazılınca kır saçlı bekçi kel çıktı: saçı yazılır.
BASI_ACIK = " The person wears no hat{sac}."
# Kişi başına ayrı cümle, iki kişilik sahnede yerin ve ışığın tarifini metin sınırının dışına itiyordu
YUZ_KIMLIK = "The {sira} reference image is the face of {kim} up close{ikinci}: exactly these eyes, eyebrows, nose, lips, jaw and skin."
KISA_YUZ = "The {sira} reference image is the face of {kim}{ikinci}: exactly this face."
YUZ_KIMLIK_2 = ", the {sira} is the face of {kim}"
_SIRA = ("first", "second", "third", "fourth", "fifth", "sixth", "seventh")
KISA = {KIMLIK: KISA_KIMLIK, YER_KIMLIK: KISA_YER_KIMLIK, YAN_KIMLIK: KISA_YAN_KIMLIK}

# "Hugging the brown puppy tight against his chest" üç kol çizdirdi: biri köpeği sarıyor, biri yanda sarkıyordu. Kolların sayısı ve işi
# yazılınca aynı tohumla da öteki iki tohumla da iki kol çıktı (24 Aralık denemesi). Hayvan ve robot kahramana yazılmaz.
_SARILIR = r"(?:hug|cradl|embrac|cuddl)\w*"
_TASIR = r"(?:carr[yi]|clutch|scoop)\w*|(?:hold|lift|rock)\w*(?=[^.;]*\b(?:arms|chest|shoulders?|lap)\b)"
KOLLAR_YAZILI = re.compile(r"\b(?:both|two|one|each|other|free|left|right)(?:\s+of)?(?:\s+(?:his|her|their|the))?\s+(?:arm|hand)s?\b", re.I)
IKI_KOL = "The main character has only two arms and both of them hold {}."
# Bebekte bu söz yetmedi: iki tohumda da kucakta üç el göründü, her elin yeri yazılınca ikisinde de iki el kaldı (31 Aralık, bebek provası)
BEBEK_KOL = "The main character has only two arms: one forearm carries {} from below, the other hand rests flat on its back."
_HAYVAN_ADI = {x for *_, t in HAYVANLAR for x in t.split()}
_KUS_ADI = set(HAYVANLAR[0][2].split())
# "A beekeeper's twins of nine, a boy and a girl", "A Nubian boatman's twin sons" (arıcının ikizleri ve ayı, 2 Ocak): kahraman iki kişidir; tek kişi sayılınca portresi tek çocukla çiziliyor, kişi soruları susuyordu
_IKIZI = r"Twins\b|An?\s+(?:[\w-]+\s+){0,3}?[\w-]+['’]s\s+(?:[\w-]+\s+){0,2}?(?:twins|(?:two|twin)\s+(?:(?:little|small|young|teenage|grown|blond|blonde|red-haired|identical)\s+)?(?:sons|daughters|boys|girls|children|sisters|brothers|grandsons|granddaughters|nephews|nieces))\b"
# "An elderly couple, a tall thin man … and a tiny woman" (istasyondaki yaşlı çift, 2 Ocak): başına sıfat gelince tek kişi sayılıyor, kişi ve el soruları hiç sorulmuyordu. "A husband and father" tek adamdır
_CIFT_BAS = (r"An?\s+(?:(?!(?:of|with|in|who|and|wearing|for)\b)[\w-]+,?\s+){1,3}?(?:couple|pair|duo)\b(?!['’-])|(?:Identical|Young|Little|Teenage|Elderly|Old|Small)\s+twins?\b|(?:An?\s+)(?:(?!(?:of|with|in|who|and|wearing|for)\b)[\w-]+,?\s+){0,3}?"
             r"(?:husband\s+and\s+(?:his\s+)?wife|wife\s+and\s+(?:her\s+)?husband|man\s+and\s+(?:an?\s+|his\s+)?(?:[\w-]+\s+){0,2}?(?:woman|wife|girl|daughter|son|boy|granddaughter|grandson)|woman\s+and\s+(?:an?\s+|her\s+)?(?:[\w-]+\s+){0,2}?(?:man|husband|boy|son|daughter|girl|granddaughter|grandson)|"
             r"boy\s+and\s+(?:an?\s+|his\s+)?(?:[\w-]+\s+){0,2}?(?:girl|sister|brother)|girl\s+and\s+(?:an?\s+|her\s+)?(?:[\w-]+\s+){0,2}?(?:boy|brother|sister)|(?:grand)?(?:father|mother)\s+and\s+(?:his\s+|her\s+)?(?:[\w-]+\s+){0,2}?(?:grand)?(?:son|daughter|child)|"
             r"brother\s+and\s+(?:his\s+)?sister|sister\s+and\s+(?:her\s+)?brother|bride\s+and\s+(?:her\s+)?groom|groom\s+and\s+(?:his\s+)?bride|king\s+and\s+(?:his\s+)?queen|prince\s+and\s+(?:an?\s+)?princess)\b(?!['’-])")
COGUL = re.compile(rf"(?:Two|Three|Four|Five|Twin|A (?:pair|couple|group|team))\b(?!['’])|{_CIFT_BAS}|{_IKIZI}", re.I)
# Yan karakterin adı çoğul, sayısı tarifinde: "the apprentice boys, two young boys, 12 years old". Tek kişi sayılınca denetçi üç kişilik doğru kareye "exactly two people?" diye
# soruyor, iki çırağa tek yüz portresi çiziliyordu (31 Aralık). "the princess", "the genius" ve "the sister, two years older" tek kişidir.
_COGUL_YAN = re.compile(r"(?:the|his|her|their)\s+(?P<ikisi>two\s+)?(?:[\w'’-]+\s+){0,4}?(?:(?!\w*(?:ss|us|is)\b)[\w-]+s|[\w-]*men|children|people|couple|pair|duo|trio)\s*,\s*(?P<iki>(?:both\s+)?(?:two|twin|a (?:pair|couple) of)\b"
                        r"(?!\s+(?:[\w-]+\s+)?(?:years?|months?|decades?|heads?|inch(?:es)?|feet|cent\w*|met(?:er|re)s?)\b))?", re.I)

# "Hundreds of soldiers haul a huge wooden ship behind him": ana görselde yalnız kahraman olduğu için model onu kopyalayıp askerleri ve
# gemiyi hiç çizmedi. Kalabalığı anlatan cümle en başa alınıp kimlik cümlesinden "same objects" ve "only once" çıkınca dört denemenin
# dördünde ordu, halatlar ve gemi çizildi, kahraman aynı kaldı (24 Aralık). Kalabalıksız beş sahnede cümleyi başa almak fark etmedi.
_TOPLULUK = (r"soldiers|warriors|knights|guards|troops|janissaries|archers|horsemen|riders|cavalry|sailors|fishermen|rowers|pirates|villagers|"
             r"townspeople|townsfolk|citizens|peasants|farmers|workers|miners|builders|slaves|prisoners|refugees|rebels|protesters|rioters|"
             r"spectators|fans|onlookers|bystanders|passengers|commuters|pedestrians|shoppers|tourists|dancers|guests|students|"
             r"kids|schoolchildren|classmates|schoolmates|teachers|neighbou?rs|musicians|waiters|doctors|firefighters|policemen|policewomen|vendors|merchants|"
             r"monks|priests|pilgrims|mourners|reporters|journalists|photographers|customers|diners|teammates|parents|servants|courtiers|cowboys|bandits|thieves|"
             r"men|women|people|children|robots|zombies|demons|monsters")
# Birkaç hayvan ("lean grey wolves circle him") bu cümle olmadan da çizildi; "dozens of horses" ancak bununla sürü oldu
_SURU = (r"wolves|dogs|hounds|horses|lions|tigers|bears|foxes|bulls|cows|cattle|sheep|goats|elephants|camels|monkeys|cats|rats|penguins|"
         r"dolphins|sharks|whales|snakes|birds|crows|ravens|seagulls|gulls|bats|pigeons|geese|eagles|vultures")
# "The two men", "both men" kahramanla ikinci kişidir; "no people", "toy soldiers" ve "hundreds of lanterns" kalabalık değildir
_BASKALARI = (r"(?<!\bthe two )(?<!\bboth )(?<!\bno )(?<!\bwithout )(?<!\bno other )(?<!\btoy )(?<!-)"
              r"\b(?:{})\b(?!['’-])")
INSANLAR = re.compile(_BASKALARI.format(rf"(?:crowds?|mobs?|army|armies|hordes?)(?!\s+of\b)|{_TOPLULUK}"), re.I)
SURU = re.compile(_BASKALARI.format(_SURU), re.I)
# "A photograph of smiling children", "statues of soldiers", "empty of people" sahnede kimse olduğunu söylemez; "knee guards" ve
# "ceiling fans" eşyadır, "army jacket" giysidir. Bulanık ya da uzaktaki insanlardan "clearly visible" istenmez.
_KALABALIK_ONU = re.compile(
    r"(?:\b(?:photo\w*|pictures?|paintings?|portraits?|posters?|murals?|drawings?|sketch\w*|statues?|sculptures?|figurines?|carvings?|"
    r"names?|memor(?:y|ies)|dreams?|stor(?:y|ies)|shadows?|footprints?|tracks|voices?|laughter|sounds?|noise|graves?|bones|skeletons|"
    r"uniforms?|empty|clear|devoid|free)\s+of\s+(?:[\w-]+\s+){0,3}|\b(?:any|few|fewer)\s+(?:\w+\s+)?|"
    r"\b(?:knee|shin|elbow|wrist|mouth|ceiling|electric|cooling|exhaust|paper|wind|baseball|cricket)\s+|"
    r"\b(?:distant|far[- ]?(?:away|off))\s+(?:[\w-]+\s+){0,2})$", re.I)
_KALABALIK_ARDI = re.compile(
    r"\s+(?:(?:are\s+|have\s+|had\s+)?(?:all\s+)?(?:long\s+)?(?:gone|left|vanished)\b|(?:green|noise|sounds?|roar|surplus|\w*coats?|"
    r"jackets?|boots?|trousers|pants|uniforms?|helmets?|caps?|blankets?|bags?|kni(?:fe|ves)|trucks?|jeeps?|vehicles?|tents?|camps?|bases?|"
    r"barracks)\b)", re.I)
# "The dog sits on the mail bags and guards them", "fans the flames", "soldiers on through the snow": fiildir; köpeğin çevresine "other people" isteniyordu (29 Aralık)
_KISI_FIILI = re.compile(
    r"(?:guards\s+(?:them|it|him|her|his|its|their|the|an?|this|that|every|each|over|against)(?!\s+size\b)|fans\s+(?:them|it|him|her|his|its|their|the|an?|(?:him|her|it)self|themselves|out|open|away|smoke|flames|air|dust)|"
    r"soldiers\s+on(?=\s*(?:[,.;]|$)|\s+(?:through|despite|alone|anyway|until|against|into|toward)\b))\b", re.I)
BULANIK = re.compile(r"\b(?:blur\w*|out[- ]of[- ]focus|unfocused)\b", re.I)
KALABALIK_BASI = "This frame also shows {} besides the main character, all of them clearly visible: "
# "Hundreds of soldiers" öteki girişle on beş asker ve gemisiz, bununla bütün ordu ve gemi çizildi
BUYUK_KALABALIK = re.compile(r"\b(?:hundreds|thousands|dozens|scores|crowds?|crowded|mobs?|army|armies|hordes?)\b", re.I)
BUYUK_BASI = "Crowded frame with many {} around the main character, all of them clearly visible: "
# "The men on the tugboat shout and wave at her": adamlar yüzücünün yanında, denizin içinde dikildi. "All of them clearly visible" onları öne çekiyordu;
# bu girişle iki sahnede de hepsi güvertedeydi. Küpeşteden sarkan yolcular (yunus filmi) öteki girişle de doğru çizildi (29 Aralık).
GEMIDE_BASI = "Far in the background, small figures stand on the deck of the {}. "
_GEMIDE = re.compile(rf"\b(?:{_TOPLULUK}|crew)\s+(?:(?:standing|waiting|watching|gathered|lined up|back)\s+)?(?:on|on ?board|aboard)\s+(?:the\s+deck\s+of\s+)?(?:the|a|an|his|her|their)\s+"
                     r"((?:(?!(?:deck|and|of|in|on|to)\b)[\w-]+\s+){0,2}?(?:tug\s?boat|tug|(?:steam|sail|cruise |battle|war)?ship|steamer|boat|ferry|trawler|yacht|schooner|liner|barge|vessel))\b", re.I)
KALABALIK_KIMLIK = "Only the main character and the place come from the reference image; the {} are new in this shot."

# Çekim ölçeği. Yalnız "waist-up shot" ya da "over-the-shoulder shot" yazınca model ana görselin tam boy kadrajını kopyalıyor;
# neyin kadraj dışında kaldığı promptun başında söylenince gerçekten yaklaşıyor. Ölçek yazılmamışsa hiçbir şey eklenmez.
YUZ = {"face", "faces", "eye", "eyes", "gaze", "expression", "expressions", "head", "heads", "beak", "muzzle", "snout"}
# Bunlar yalnız birininse yüzdür: "his mouth", "the girl's cheek"; "the mouth of the cave" değildir
YUZ_PARCASI = {"mouth", "lips", "smile", "jaw", "chin", "nose", "cheek", "cheeks", "brow", "forehead", "profile", "beard", "ear", "ears"}
KISI = {"man", "woman", "boy", "girl", "child", "character", "hero", "men", "women", "boys", "girls", "children", "characters", "heroes",
        "brothers", "sisters", "twins", "siblings", "friends", "couple"}
_ESYA = r"(?:clock|watch|dial|coin|dice|drum|hammer|axe|arrow|spear|nail|screw|needle|cave|tunnel|river|pipe|bottle|jar|rock|cliff|mountain)s?"
# Eşyanın yüzü ve başı yüz değildir: "the clock face", "the head of the hammer", "the eye of the needle"
ESYA_YUZU = re.compile(rf"\b{_ESYA}(?:['’]s)?\s+(?:faces?|heads?|eyes?)\b"
                       rf"|\b(?:faces?|heads?|eyes?)\s+of\s+(?:(?:the|an?|his|her|its)\s+)?(?:\w+\s+){{0,2}}{_ESYA}\b")
# "The silhouette of the man", "the back of the girl": kişinin bütünüdür; "the back of the man's hand" değildir
KISI_BUTUNU = {"figure", "figures", "silhouette", "silhouettes", "reflection", "reflections", "back", "backs", "shoulders", "body", "bodies"}
KADRAJLAR = (
    (r"\bover[- ]the[- ]shoulder\b", "The only character in the frame is seen from behind at a three-quarter angle."),
    (r"\b(?:insert|macro)\b[^.,;]*\bshot\b", "Detail close-up from very near, the frame filled by {}."),
    (r"\bmedium close-?up\b|\bwaist[- ]up\b|\bmedium(?![- ](?:wide|long|full))\b[^.,;]*\bshot\b|\bprofile shot\b"
     # "The camera pushes in slowly on her face": kare hareketin başıdır, yaklaşacak pay kalır
     r"|\b(?:push|mov|zoom|doll|track|creep)\w*\b[^.,;]{0,20}\b(?:in|into|closer|towards?)\b[^.,;]{0,20}\b(?:faces?|eyes?|gaze|expressions?)\b",
     "Medium close-up, the head, shoulders and chest fill the frame and everything below the chest is outside the frame."),
    (r"\bclose-?ups?\b|\b(?:tight|close) shot\b", "Close-up, the head and shoulders fill the frame and everything below the chest is "
     "outside the frame."),
    # Yalnız "full-body": kahraman kadrajı doldursun, koşarken bacakları üst üste binip tek bacaklı görünmesin
    (r"\b(?:wide[\s-]+)?full[- ](?:body|length)\b(?:[\s-]+\w+){0,2}[\s-]+shot\b",
     "Full-body frame: the whole figure fills most of the height of the frame, every limb clearly visible and separate in mid-motion."),
    (r"\b(?:wide|establishing|full[- ](?:body|length))(?![- ](?:angle|aperture|lens|open|eyed))\b(?:[\s-]+\w+){0,2}[\s-]+shot\b|\blong shot\b"
     r"|\b(?:starts?|starting|opens?|opening|begins?|beginning)\s+(?:on\s+a\s+|with\s+a\s+)?wide\b", ""),
)

AYRINTI, YAKIN_YUZ, TAM_BOY = 1, 3, 4             # KADRAJLAR'daki yerleri
# "The water stays around his waist and hides his legs": tam boy kadrajın "every limb clearly visible" sözüyle çelişir
_ORTU = r"(?:water|mud|snow|sand|fog|mist|grass|foam)"
_SULAR = r"(?:rivers?|streams?|lakes?|sea|ocean|surf|waves|ponds?|pools?|shallows|swamps?|marsh|current|tide)"
GIZLI_ALT = re.compile(rf"\b({_ORTU})\b[^.;]*\bhid(?:es?|ing) (?:his|her|its|their|the) (?:legs|feet|lower (?:body|half))\b|"
                       rf"\b(?:waist|chest|shoulder|neck)-deep (?:in|into|through) (?:(?:the|an?) )?(?:\w+ )?(?:({_ORTU})|{_SULAR})\b", re.I)
GIZLI_KADRAJ = "Full-figure frame: the character fills most of the height of the frame, and the opaque {} covers everything below the {}."
_ILGEC = r"as|while|in|on|at|by|near|beside|behind|before|under|over|from|with|and"
_EK = re.compile(rf"\b(?:{_ILGEC})\b", re.I)
# Eşyanın adından sonra gelen eylem de addan sayılmaz: "the bank card | pinched between", "her hands | tying the rope", "the card | shows the amount"
_AD_SONU = re.compile(rf"\s*\b(?:{_ILGEC}|(?:shows|reveals|captures|catches|fills|highlights|emphasi[sz]es)(?=\s+\w)|to|into|through|between|against|being|\w{{2,}}ing(?=\s+\w)|"
                      rf"\w{{3,}}ed(?=\s+(?:{_ILGEC}|between|against|to|into)\b))\b", re.I)

# İki kişilik omuz üstü çekim. "The back of the head and one shoulder fill the near side of the frame" diyen eski cümle, eylemi yapan
# kahramanı bir kez de omzundan bakılan kişi olarak çizdi: üç denemenin üçünde kareye fazladan biri girdi. Tek kişilik sahnedeki
# arkadan çapraz açı ve kişi sayısı yazılınca dört denemenin dördünde ikisi de birer kez çizildi (24 Aralık, fener sahneleri).
OMUZ_IKILI = ("Exactly two characters in the frame, each of them only once: the main character seen from behind at a three-quarter angle, "
              "the other one seen from the front.")
# Görüntülü aramada ya da televizyonda görünen kişi (botun cümlesi, 2 Ocak): iki kişi sayan metin babayı mutfakta ayakta çizdiriyordu.
_EKRANDAKI = re.compile(r"\bOnly the ([^.]+?)['’]s head and shoulders show, small, inside the lit ([a-z]+(?: [a-z]+)?) screen\b", re.I)
EKRAN_KADRAJI = ("Only one person is in the room: the main character, seen from behind at a three-quarter angle. The {kim} is somewhere else and is visible only as a small moving picture on the "
                 "lit {cihaz} screen, as in a video call.")
EKRAN_KIMLIK = "The second reference image shows who is on the {cihaz} screen: {{tarif}} Same face, hair and age as in that image, only the head and shoulders, small, inside the screen."


def ekrandaki(ozel: str, tarif: str) -> str:
    """Tarifi verilen kişi bu sahnede yalnız ekranda görünüyorsa cihazın adı, yoksa boş."""
    m = _EKRANDAKI.search(ozel)
    return m[2].lower() if m and re.match(rf"(?:the\s+)?{re.escape(m[1])}\b", tarif, re.I) else ""


# Bel altı kadraj dışındayken bunları anlatan ortak cümle modeli yine tam boya itiyor.
_ALT_GIYSI = r"boots?|shoes?|sneakers|sandals|slippers|clogs|loafers|moccasins|trousers|(?<!\bhe )(?<!\bshe )(?<!\bit )pants|breeches|leggings|tights|jeans|skirt|shorts|socks|stockings"
# Tek parlak eşya hep "one bright red scarf" ya da "with a single red scarf" diye yazılır: çizmenin parçasında kalınca atkı da onunla atılıyordu
_UST_AKSESUAR = r"scarf|shawl|bandana|kerchief|neckerchief|headscarf|hat|cap|beanie|beret|hood|helmet|goggles|glasses|gloves?|pendant|necklace|brooch|badge|pin|satchel|backpack|bag"
# "Third-floor apartment", "forest floor" yerin kendisidir; "at the foot of a mountain" ve "he pants" beden değildir
_ZEMIN = (r"ground(?! floor)|(?<!-)(?<!ground )(?<!forest )(?<!jungle )(?<!valley )(?<!ocean )(?<!sea )(?<!dance )(?<!shop )(?<!factory )"
          r"floor(?!-| (?:apartment|flat|office|room|window|corridor|hallway))|pavement")
ALT_KISIM = re.compile(rf"\b(?:{_ZEMIN}|feet|foot(?! of\b)|legs?|ankles?|{_ALT_GIYSI})\b", re.I)
# Cümlenin parçaları ve bir parçanın zemini söyleyen kuyruğu ("the card lies on the wet concrete floor"). Ayaktaki şeyin kuyruğu
# atılmaz, kendisi atılır: "a red ring on its left leg" yakın planda halka diye kalınca kartal onu göstermek için pençesini kaldırdı.
_PARCA = re.compile(rf",\s+(?:and\s+)?|;\s+|\s+and\s+(?=(?:an?|the|his|her|its|two|four|(?:[\w-]+\s+){{0,4}}(?:{_ALT_GIYSI}))\b)|"
                    rf"\s+(?:and\s+(?=one\s)|with\s+(?=(?:an?|one)\s))(?=(?:[\w-]+\s+){{1,5}}(?:{_UST_AKSESUAR})\b)", re.I)
_ALT_KUYRUK = re.compile(r"\s+(?:(?:that\s+|which\s+)?(?:lies|lying|stands?|standing|rests?|resting|sits|sitting)\s+)?(?:on|onto|across|over|"
                         r"along|above|from|to|into|under|beneath)\s+(?:(?:the|an?|its|his|her|their|two|four)\s+)?(?:[\w-]+\s+){0,3}"
                         rf"(?:{_ZEMIN})\b.*$", re.I)
# "Inside a cramped cockpit with a metal floor": yalnız zemin atılır, mekânın kendisi ve öteki eşyaları kalır
_ZEMINLI = re.compile(rf"\s+with\s+(?:(?!(?:on|onto|over|across|along|above|under|in|near)\b)[\w-]+\s+){{0,4}}(?:{_ZEMIN})\b(?:(\s+and)\b|.*$)", re.I)
# Kahramanı anlatan cümlenin başı; "It is a stormy late afternoon ..." kahraman değil havadır
_ZAMIR = (r"(?:He|She|They|His|Her|Its|Their|It(?! is\b[^.]*\b(?:day|night|noon|midday|dawn|dusk|twilight|sunset|sunrise|morning|afternoon|"
          r"evening|winter|summer|autumn|spring|storm\w*|rain\w*|snow\w*|fog\w*|light|sky|clouds?|weather)\b))\b")
YUZ_TARIFI = re.compile(r"\b(?:eyes?|eyed|face|hair|beard|wears?|wearing|dressed)\b", re.I)

# "He sprints straight toward the camera", "She lifts her old camera": çekim tarifi değil, eylemdir
_KAMERAYA = re.compile(r"\b(?:towards?|to|at|into|past|from|behind|under|over|near|beside|facing)\s+(?:the\s+)?camera\b"
                       r"|\b(?:his|her|their)\s+(?:\w+\s+){0,2}camera\b"
                       # "She films it, then she lowers the camera and hugs him" (fırtına avcısının kızı, 1 Ocak): eldeki makine çekim sözü değildir, cümle olay sayılmıyordu
                       r"|\b(?:lowers?|raises?|lifts?|holds?|grabs?|drops?|picks?\s+up|puts?\s+down|takes?(?:\s+out)?|hands?|gives?|fix(?:es)?|repairs?|cleans?|loads?|opens?|carr(?:y|ies)|winds?|steals?|sets?\s+up|hides?)\s+"
                       r"(?:(?:him|her)\s+)?(?:up\s+|down\s+)?(?:the|an?)\s+(?:[\w-]+\s+){0,2}camera\b"
                       # "The camera hangs out of the window of the wreck by its strap" (İzlanda, 225. tur): asılı duran, makinenin kendisidir
                       r"|\bthe\s+camera(?=\s+(?:hangs|clicks|flashes|snaps|slips|whirs|jams|bounces|lies\s+(?:on|in|under|beside)|is\s+(?:old|broken|open|empty|wet|heavy|gone|missing|his|hers|full)|strap|bag|case|lens|shutter)\b)"
                       r"|\b(?:old|silver|film|vintage|antique|broken|wooden|box|instant|leather|dusty)\s+camera\b(?!\s+(?:move|push|pan|tilt|motion|angle|movement|drift|shake|look|style|footage)\w*\b)", re.I)


class _CekimSozu:
    """Çekim tarifi mi? Elindeki fotoğraf makinesi çekim sözü değildir: "She lifts the camera" diyen cümle adlandırma kurallarının çoğunda olay sayılmıyordu."""
    kalip = re.compile(r"\b(?:camera|close-?up|\d+ ?mm|shot|dolly|push-in|focus)\b", re.I)

    def search(self, metin: str) -> re.Match | None:
        return self.kalip.search(_KAMERAYA.sub(" ", metin) if "amera" in metin else metin)


# Kare tarifinin sınır aşılınca da kalan kamera cümlesi ("85mm lens at eye level, focus on the eyes")
KAMERA = _CekimSozu()
ISIK = re.compile(r"\b(?:light\w*|lit|glow\w*|sun\w*|moon\w*|lamps?|shadows?)\b", re.I)

# Modelin metin sınırı 512 token, 13'ü sohbet kalıbı; bu metinlerde bir token en az 4,46 harf ölçüldü:
# 2220 harf sığar. Uzunluk metnin çizilecek hâlinde ölçülür (postlu, yas_sayisi, tabela_resmi).
PROMPT_HARF = 2220


def _cumleler(metin: str) -> list[str]:
    return [c for c in re.split(r"(?<=[.!?])\s+", metin.strip()) if c]


def olaylar(ozel: str) -> list[str]:
    """Sahnenin olay cümleleri: yer, kamera ve ışık cümleleri sayılmaz."""
    return [c for c in _cumleler(ozel) if not BASKA_YER.match(c) and not KAMERA.search(_KAMERAYA.sub(" ", c))]


# "Medium wide shot, eye-level, gentle push-in, her and the gull both whole in the frame": üç sahnede de aynı yazılan çekim filmin görünümü sanıldı, ana kareye,
# martının portresine ve sargının ürün fotoğrafına girdi. Kızın ana karesinde iki martı çıktı, sahnede de ikisi kaldı (205. prova).
_CEKIM_CUMLESI = re.compile(r"(?![^,.]*(?:\b(?:film|movie|documentary|photograph\w*|footage|animation|render\w*|cartoon|anime)\b|\blook(?=[,.]|$)|\bshot\s+(?:on|with|in)\s))"
                            r"(?:(?:an?|the)\s+)?(?:\w+[ \-\u2011]){0,6}?(?:close-?ups?|shot|view)\b|(?:the\s+)?camera\s+(?:\w+ly\s+)?(?:is\s|[a-z]+s\b)", re.I)


# "Two thick hemp ropes are stretched level across the canyon" dünya cümlesi olunca ana karede adam kayada durdu, halatlar arkasından geçti; o duruş ilk sahneye kopyalandı,
# ikincide de üç halat oldu (223. prova, 1 Ocak). Üstünden geçilen halat yerin eşyası değil olayındır: kendi sahnesine yazılır, o sahne ana kareye değil yandan çizilen yere bakar.
_GERILI_HALAT = re.compile(r"^(?:(?:an?|the|one|two|both)\s+)?(?:(?!bridge\b)[\w-]+,?\s+){0,5}?(?:ropes?|cables?|wires?|tightrope)\s+(?:(?:is|are|has\s+been)\s+)?(?:\w+ly\s+)?"
                           r"(?:stretch(?:es|ed)?|strung|spans?|tied|runs?|lies|reach(?:es)?)\b"
                           r"[^.]*\b(?:across|over|between|above)\b", re.I)
_HALATTA = re.compile(r"(?:^|(?<=[.!?]\s))(?:He|She|His|Her|Both)\b[^.!?]*?\b(?:boots|feet|shoes|sandals|ankles|legs|walk\w*|cross\w*|hang\w*|balanc\w*|stand\w*|step\w*|"
                      r"shuffl\w*|crawl\w*|slid\w*|inch\w*|edg\w*)\b[^.,;]{0,40}?\b(?:on|along|under|beneath|from)\s+"
                      r"(?:the|a|one|two)\s+(?:(?!bridge\b)[\w-]+\s+){0,2}?(?:ropes?|cables?|wire|tightrope)\b(?!\s+(?:bridge|ladder|railing))", re.I)


def ortak_ayir(sahneler: list[str]) -> tuple[str, list[str], str]:
    """(ortak baş, sahneye özel kısımlar, ortak son). Worker her sahnenin başına kahramanı ve dünyayı, sonuna görsel
    stili birebir aynı cümlelerle koyar; ayrım bu yüzden metinden güvenle çıkar. Çekimi anlatan cümle hep sahnenindir."""
    c = [_cumleler(s) for s in sahneler]
    if len(c) < 2:
        return "", list(sahneler), ""
    en_az = min(map(len, c)) - 1        # her sahnede en az bir özel cümle kalsın
    bas = 0
    while bas < en_az and len({x[bas] for x in c}) == 1:
        bas += 1
    son = 0
    while son < en_az - bas and len({x[-1 - son] for x in c}) == 1:
        son += 1
    sonlar = c[0][len(c[0]) - son:]
    # "Soft light hits the side of her face" üç sahnede de yazılınca eşyanın ürün fotoğrafına kadın yüzü çağırır: kişiyi anan cümle de sahnenindir
    cekim = [x for x in sonlar if _CEKIM_CUMLESI.match(x) or bas and re.search(r"\b(?:he|she|his|her|him|they|their|them)\b", x, re.I)]
    ozel = [" ".join(x[bas:len(x) - son] + cekim) for x in c]
    halat = [x for x in c[0][1:bas] if _GERILI_HALAT.match(x)] if any(map(_HALATTA.search, ozel)) else []
    if halat:
        tanitim = re.compile(r"(?:second character|third character|key object)\s*:", re.I)
        for i, x in enumerate(ozel):
            if re.search(r"\b(?:ropes?|cables?|wires?|tightrope)\b", x, re.I):
                y = _cumleler(x)
                n = next((j for j, z in enumerate(y) if not tanitim.match(z)), len(y))
                ozel[i] = " ".join([*y[:n], *halat, *y[n:]])
    return " ".join(x for x in c[0][:bas] if x not in halat), ozel, " ".join(x for x in sonlar if x not in cekim)


def cogul(tarif: str) -> int:
    """Çoğul karakterin kişi sayısı ("Two sisters", "the twins, two girls"): 2, sayısı ikiden çok ya da belirsizse 3; tek kişide 0."""
    m = _COGUL_YAN.match(tarif)
    return (2 if m["iki"] or m["ikisi"] or re.match(r"[^,]*\b(?:couple|pair|duo|twins)\s*,", tarif, re.I) else 3) if m else 0 if not COGUL.match(tarif) else 2 if re.match(rf"(?:Two|Twin|A (?:pair|couple))\b(?!['’])|{_CIFT_BAS}|{_IKIZI}", tarif, re.I) else 3


def sayisini_yaz(ozel: str, *yanlar: str) -> str:
    """"The apprentice boys run toward the barrel" -> "The two apprentice boys run toward the barrel": sayısı yalnız tarifte ve ilk cümlede yazan
    iki çırak iki kadrajda da üç çocuk çizildi, olayda yazınca iki çocuk (31 Aralık, film 65)."""
    for yan in yanlar:
        ad = re.match(r"(?:the|his|her|their)\s+([\w'’-]+(?:\s+[\w'’-]+){0,4}?)\s*,", yan, re.I)
        if ad and cogul(yan) == 2 and not re.search(r"\b(?:two|twins?|both|pair|couple|duo)\b", ad[1], re.I):
            ozel = re.sub(rf"(?<!of )(?<!both )\b(the|his|her|their)\s+(?={re.escape(ad[1])}\b)", r"\1 two ", ozel, count=1, flags=re.I)
    return ozel


def _isaret_ayir(kalip: re.Pattern, sahneler: list[str]) -> tuple[list[str], list[str]]:
    cizim = _cizim_filmi(sahneler)
    return [kalip.sub("", s).strip() for s in sahneler], [benzetmesiz(m[1], cizim) if (m := kalip.search(s)) else "" for s in sahneler]


_COCUK_SOZU = re.compile(r"\b(?:child|kid|girl|boy|teen\w*|toddler|baby|(?:\d|1\d|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen)[- ]years?[- ]old)\b", re.I)


# "The soft blue wool settles over the infant's chest" (228. prova, 1 Ocak): ikinci kişi "the baby" iken "infant", torun iken "the child" başka biri sanıldı; kişi, el ve yüz
# soruları hiç sorulmuyor, kareye ikinci bir çocuk da girebiliyordu. Kahramanın olamayacağı söz ikinci kişinin adına döner.
_YASLI_SOZU = re.compile(r"\b(?:(?<!year-)(?<!year )(?<!years )(?<!years-)old|older|elderly|aged|retired|[6-9]\ds|[6-9]\d(?=[- ]years?[- ]old)|(?<=aged )[6-9]\d|(?:six|seven|eigh|nine)ty|(?:six|seven|eigh|nine)ties)\b", re.I)
_DEV_YAPAR = (r"['’]s\b|[.,;!?]|\s+(?:\w+ly\s+)?(?:and|who|rises|stands|sits|lifts|laughs|grins|smiles|nods|bends|kneels|shakes|steps|walks|turns|looks|grabs|takes|holds|stops|frowns|growls|roars|leans|raises|lowers|points|puts|"
              r"wipes|scratches|stares|waves|bows|cries|sighs|hands|gives|carries|pulls|pushes|opens|closes|slams|blinks|crouches|reaches|shrugs|whispers|snores|sleeps|circles|glides|swims|floats|dives|drifts|"
              r"nudges|moves|stomps|lumbers|trumpets|bellows|snorts|yawns|lunges|charges|runs|jumps|leaps|climbs|falls|stumbles|swings|throws|catches|drops|follows|waits|watches|eats|drinks|rubs|picks|sinks|drags|blocks|guards|salutes|hugs)\b")
_ERGEN_YAS = re.compile(r"\b(?:1[6-9]|sixteen|seventeen|eighteen|nineteen)\b", re.I)
_GENC_YAS = re.compile(r"\b(?:young|twent(?:y|ies)|2\d(?:s|[- ]years?[- ]old)?|(?:1[89]|eighteen|nineteen)[- ]years?[- ]old)\b", re.I)
_YASI_YAZAR = re.compile(r"\b(?:(?:of|aged)\s+(?:about\s+|around\s+|only\s+|just\s+|almost\s+)?(\d{1,2}|[a-z]+)(?=\s*[,.]|\s+(?:with|wearing|and|in)\b|$)|(\d{1,2}|[a-z]+)[- ]years?[- ]old\b)|"
                         r",\s+(?:about|around|only|just|almost|barely|nearly)\s+(\d{1,2}|[a-z]+)(?=\s*[,.]|\s+(?:with|wearing|and|in)\b|$)", re.I)          # "A lighthouse keeper's daughter named Maren, about ten, freckles"
_SAYI_ADI = {y: n for n, y in enumerate("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen".split(), 1)}


def _kac_yasinda(tarif: str) -> int:
    """Tarifte yazan çocuk yaşı; yazmıyorsa 0."""
    yaslar = [int(y) if y.isdigit() else _SAYI_ADI.get(y.lower(), 0) for m in _YASI_YAZAR.finditer(tarif) for y in m.groups() if y]
    return next((y for y in yaslar if y), 0)


_ES_ONU = (r"(?:(?:little|small|young|tiny|old|elderly|big|tall|burly|wiry|fat|thin|stout|lean|gaunt|bald|bearded|stern|angry|furious|proud|wounded|injured|exhausted|soaked|kind|gruff)\s+)*"
           r"((?:sleeping|tired|frightened|scared|sick|poor|smiling|laughing|crying|weeping|shivering|sad|happy|curious|excited)\s+)?")


_HAYVAN_ESI = [x.split() for x in ("dog pup puppy hound terrier mutt pooch retriever shepherd collie", "cat kitten kitty feline tomcat", "horse mare stallion steed pony gelding", "donkey mule", "octopus mollusk mollusc cephalopod",
                                   "chamois goat buck", "ibex goat buck", "goat buck billy nanny", "turkey gobbler", "rooster cockerel", "hen chicken", "pig hog sow boar piglet swine", "hog pig swine sow boar", "rabbit bunny hare", "hare rabbit",
                                   "bison buffalo", "buffalo bison", "reindeer caribou", "moose elk", "snake serpent viper", "cobra snake serpent", "python snake serpent", "crocodile croc", "alligator gator", "chimpanzee chimp",
                                   "goose gander gosling", "duck drake duckling", "aardvark anteater", "puppy dog pup", "kitten cat kitty", 
                                   "foal colt filly horse", "whale calf", "elephant calf pachyderm", "dolphin calf", "seal pup", "deer fawn doe buck stag", "wolf cub pup", "bear cub",
                                   "fox cub pup kit", "lion cub", "tiger cub", "sheep lamb ewe ram", "cow calf bull", "bird chick nestling", "eagle raptor", "pigeon dove", "falcon hawk raptor",
                                   "parrot macaw cockatoo", "seagull gull", "gull seagull", "giraffe calf", "hippo calf", "rhino calf", "camel calf", "swan cygnet", "owl owlet", "turtle tortoise hatchling")]
_ISI_OLAN = (r"acrobat|performer|dancer|clown|magician|violinist|pianist|captain|boatman|ship(?:wright|builder)|boatbuilder|craftsman|stonemason|mason|locksmith|goldsmith|silversmith|watchmaker|clockmaker|cobbler|"
             r"shoemaker|woodcarver|carver|sculptor|glassblower|cooper|saddler|gardener|cook|"
             r"fisherman|sailor|farmer|baker|blacksmith|smith|carpenter|tailor|potter|hunter|miner|musician|painter|weaver|beekeeper|shepherd|seamstress|healer|master|maker|builder|artisan|veteran|soldier|nurse|teacher|miller")
_ESKI_USTA = (r"shepherd|herdsman|fisherman|sailor|farmer|baker|blacksmith|carpenter|tailor|potter|hunter|miner|musician|violinist|pianist|painter|teacher|soldier|captain|boatman|ferryman|weaver|beekeeper|"
              r"gardener|watchmaker|clockmaker|cobbler|shoemaker|miller|woodcutter|lumberjack|cook|master|wizard|monk")
_YAVRU_ADI = {"pup", "puppy", "kitten", "cub", "kit", "foal", "lamb", "calf", "chick", "nestling"}
_AILE_KISA = {"father": r"(?:Dad|Daddy|Papa)", "mother": r"(?:Mom|Mommy|Mum|Mummy|Mama)", "grandfather": r"(?:Grandpa|Grandad|Granddad|Gramps)", "grandmother": r"(?:Grandma|Granny|Gran|Nana)",
              "grandma": r"(?:Granny|Nana)", "granny": r"(?:Grandma|Nana)", "grandpa": r"(?:Grandad|Granddad|Gramps)", "grandad": r"(?:Grandpa|Gramps)"}


def _es_adiyla(metin: str, ikinci: str) -> str:
    from otonom_denetci import _insan, _tur

    m, tarif, kim = re.match(r"the\s+([^,]{2,40}),", ikinci, re.I), (_cumleler(ikinci) or [""])[0], (_cumleler(metin) or [""])[0]
    hayvan = canli_hayvan(ikinci)
    if not m or cogul(ikinci) or cogul(kim) or not hayvan and _insan(ikinci) != 1 and _ad(ikinci) not in ("robot", "android", "droid"):
        return metin
    oteki = " ".join([kim, *re.findall(r"(?:Second|Third) character:([^.]*)", metin)])
    esya = re.compile(r"Key object:[^.!?]*[.!?]")         # "a small red child's boot": eşyanın tarifindeki söz kişiyi anlatmaz
    cocuk, sozler = _COCUK_SOZU.search(oteki), []
    if hayvan:      # "He wraps the baby in his cloak": kucaktaki kuzu bir insan bebeği çizdirebilirdi
        yavru = _ad(ikinci) in YAVRU | {"lamb", "foal", "kitten", "puppy", "piglet", "fawn", "gosling", "joey"} or re.search(r"\b(?:baby|newborn|new-born)\b", tarif, re.I)
        sozler = [y for x in _HAYVAN_ESI if x[0] == _ad(ikinci) for y in x[1:] if not re.search(rf"\b{y}s?\b", oteki.replace(tarif, " "), re.I)
                  and (y not in _YAVRU_ADI or x[0] in _YAVRU_ADI or not re.search(rf"\b{x[0]}\b", metin, re.I))]           # "the pup wags its tail" filmin tek köpeğidir, "the cub hides behind the bear" ayrı bir yavrudur
        sozler += ["baby", "newborn", "infant", "little one"] * bool(yavru and not bebek(oteki) and not cocuk) + ["animal", "creature"] * (not any(
            canli_hayvan(x) for x in (oteki, kim, *re.findall(r"(?:Second|Third) character:([^.]*)", metin)) if x.strip() != tarif.rstrip(". ")))
    elif _insan(ikinci) != 1:
        sozler = ["machine"] + [r"(?:mechanical|metal|robot|robotic|little)\s+dog"] * bool(re.search(r"\b(?:robot|mechanical)\s+dog\b", tarif, re.I) and not re.search(r"\bdogs?\b", oteki.replace(tarif.rstrip(". "), " "), re.I))
    elif bebek(tarif):
        sozler = ["infant", "newborn", "baby"] * (not bebek(oteki)) + ["child", "little one", "small one"] * (not cocuk)
    elif _COCUK_SOZU.search(tarif):
        sozler = ["child", "kid", "youngster", "teenager", "teen", "little one", "small one", "pupil", "student", "youth",
                  *(["lad"] if _ERIL.search(tarif) else ["lass"])] * (not cocuk) + ["little one", "small one"] * bool(
                      # "The gladiator takes the small one on his shoulders" (Pompeii'deki on bir yaşındaki oğlan ve beşindeki kardeşi, 1 Ocak): iki çocuktan küçük olanıdır
                      cocuk and (yasi := _kac_yasinda(tarif)) and all((y := _kac_yasinda(x)) >= yasi + 3 or not y and not _COCUK_SOZU.search(x) for x in (
                          kim, *re.findall(r"(?:Second|Third) character:([^.]*)", metin)) if x.strip() != tarif.rstrip(". "))) + ["baby"] * bool(re.search(r"\btoddler\b", ikinci.split(",")[0], re.I) and not bebek(oteki))
        # "The young man waves. She puts an arm around his shoulders" (on yedisindeki tayfa, 1 Ocak)
        genc = "woman" if _DISIL.search(tarif) else "man"
        if _ERGEN_YAS.search(tarif) and not re.search(rf"\byoung\s+(?:[\w-]+\s+)?{genc}\b", oteki, re.I) and not re.search(rf"\b(?:an?|another|two|other)\s+young\s+{genc}\b", metin, re.I) and not any(
                _GENC_YAS.search(x) and (_DISIL if genc == "woman" else _ERIL).search(x) for x in (kim, *re.findall(r"(?:Second|Third) character:([^.]*)", metin)) if x.strip() != tarif.rstrip(". ")):
            metin = re.sub(rf"\b(the)\s+young\s+{genc}\b", rf"\1 {m[1].strip()}", metin, flags=re.I)
    else:
        sozler = ["elder", "senior"] * bool(_YASLI_SOZU.search(tarif) and not _YASLI_SOZU.search(oteki)) + ["lady"] * bool(_DISIL.search(tarif) and not _DISIL.search(oteki)) \
            + ["gentleman"] * bool(_ERIL.search(tarif) and not _ERIL.search(oteki)) + ["girl"] * bool(re.search(r"\byoung woman\b", tarif, re.I) and not _DISIL.search(oteki))
        # "The young woman clings to her arm" (yaşlı denizci kadın ve hamile gelin, 1 Ocak): iki kadından genç olanı ikinci kişidir
        ciftleri = [x for x in (kim, *re.findall(r"(?:Second|Third) character:([^.]*)", metin)) if x.strip() != tarif.rstrip(". ") and (_DISIL if _DISIL.search(tarif) else _ERIL).search(x)]
        if _GENC_YAS.search(tarif) and not any(_GENC_YAS.search(x) for x in ciftleri):
            kadin = _DISIL.search(tarif)
            if not re.search(rf"\b(?:an?|another|two|other|some)\s+young\s+(?:[\w-]+\s+)?{'(?:wom[ae]n|lad(?:y|ies))' if kadin else 'm[ae]n'}\b", metin.replace(tarif.rstrip('. '), " "), re.I):
                metin = re.sub(rf"\b(the)\s+young\s+{'(?:woman|lady)' if kadin else 'man'}\b", rf"\1 {m[1].strip()}", metin, flags=re.I)
            # "The giant rises slowly behind the anvil" (iri demirci, 1 Ocak): devlerin olmadığı filmde iri yarı kişidir
        # "The big man shakes his head and points at the girl" (taş ustası, piskopos ve kız, 1 Ocak): iki erkekten tarifinde iri yazan
        iri = re.compile(r"\b(?:big|huge|large|giant|burly|stout|heavy|fat|broad|broad-shouldered|hefty|massive|stocky|heavyset)\b,?\s+(?:[\w-]+,?\s+){0,2}?(?:man|woman)\b"
                         r"|^(?:Second character:\s*)?the\s+[^,]*,\s+an?\s+(?:big|huge|giant|burly|massive|towering|"
                         r"hefty)\s+[a-z]+\b", re.I)          # "the guard, a huge guard in his forties ... The giant lunges over the railing" (saraydaki prens, 1 Ocak)
        if iri.search(tarif) and not any(iri.search(x) for x in ciftleri) and not re.search(r"\b(?:an?|another|two|other)\s+(?:big|huge|large|giant|burly|stout|heavy|fat)\s+(?:wo)?m[ae]n\b", metin.replace(tarif.rstrip(". "), " "), re.I):
            metin = re.sub(rf"\b(the)\s+(?:big|huge|large|giant|burly|stout|heavy|fat)\s+{'woman' if _DISIL.search(tarif) else 'man'}\b", rf"\1 {m[1].strip()}", metin, flags=re.I)
            metin = metin if re.search(r"\bgiants\b|\bgiant\s+(?:[\w-]+\s+)?(?:man|woman|creature|monster)\b|\b(?:an?|"
                                       r"another)\s+giant\b", metin, re.I) else re.sub(rf"\b(the)\s+giant(?={_DEV_YAPAR})", rf"\1 {m[1].strip()}", metin, flags=re.I)
        # "The old lady dances with the bride" (1 Ocak): iki kadından yaşlı olanı ikinci kişidir
        ninesi = _DISIL.search(tarif)
        if _YASLI_SOZU.search(tarif) and not _YASLI_SOZU.search(oteki) and not re.search(rf"\b(?:an?|another|two|other)\s+(?:old|elderly|aged)\s+{'(?:wom[ae]n|lad(?:y|ies))' if ninesi else 'm[ae]n'}\b", metin.replace(tarif, " "), re.I):
            metin = re.sub(rf"\b(the)\s+(?:(?:little|tiny|kind|frail)\s+)?(?:old|elderly|aged)\s+{'(?:woman|lady)' if ninesi else 'man'}\b", rf"\1 {m[1].strip()}", metin, flags=re.I)
        # "The old shepherd wipes his eyes" (borazanı çalan çoban çocuk ve dedesi, 1 Ocak): ailenin işiyle anılan yaşlı da odur
        meslek = {y for y in re.findall(r"[a-z]+", f"{kim.split(',')[0]} {tarif}".lower()) if re.fullmatch(_ESKI_USTA, y)} | {"fellow", "storyteller"}
        if _YASLI_SOZU.search(tarif) and not _YASLI_SOZU.search(oteki) and not re.search(rf"\b(?:an?|another|two|other)\s+(?:old|elderly|aged)\s+(?:{'|'.join(meslek)})s?\b", metin.replace(tarif, " "), re.I):
            metin = re.sub(rf"\b(the)\s+(?:old|elderly|aged)\s+(?:{'|'.join(sorted(meslek))})\b(?!['’]s\s+(?:hut|house|shop|boat|grave)\b)", rf"\1 {m[1].strip()}", metin, flags=re.I)
            # "The old shipwright throws his shoulder under the beam" (marangozun kızı ve dedesi, 1 Ocak): filmde işi yazmayan dede; bot onu üçüncü kişi sanıp kaptanı da çizdiriyordu
            if re.search(r"\b(?:grand(?:father|mother|pa|ma)|father|mother|uncle|aunt)$", m[1].strip(), re.I):
                metin = re.sub(rf"\b(the)\s+(?:old|elderly|aged)\s+(?:{_ISI_OLAN})\b(?!['’]s\s+(?:hut|house|shop|boat|grave)\b)", lambda x: x[0] if re.search(
                    rf"\b{re.escape(x[0].split()[-1])}s?\b", oteki.replace(tarif.rstrip(". "), " "), re.I) else f"{x[1]} {m[1].strip()}", metin, flags=re.I)
    # "the landlord, a fat man in his 50s. ... The fat man stops with one foot in the air" (kuklacının kızı, 1 Ocak): yalnız onun tarifindeki sıfatla anılan da odur
    if not hayvan and (t := re.match(r"(?:an?|the)\s+((?:[a-z-]+,?\s+){1,3}?)(man|woman|boy|girl|lady)\b", tarif.split(",", 1)[-1].strip(), re.I)):
        for sifat in re.findall(r"[a-z-]+", t[1].lower()):
            if sifat not in ("old", "elderly", "young", "little", "small", "aged") and not re.search(rf"\b{re.escape(sifat)}\s+(?:[\w-]+\s+)?{t[2]}\b", oteki.replace(tarif.rstrip(". "), " "), re.I):
                metin = re.sub(rf"\b(the)\s+{re.escape(sifat)}\s+{t[2]}\b(?!['’]s\s+best)", rf"\1 {m[1].strip()}", metin, flags=re.I)
    # "The man in the red vest grabs his thigh", "He pulls the blond man up" (maratoncu ve rakibi, 1 Ocak): saçının ya da giysisinin rengi yalnız ona uyan kişidir
    if not hayvan and (kimi := "woman" if _DISIL.search(tarif) else "man" if _ERIL.search(tarif) else "") and not _COCUK_SOZU.search(tarif):
        baskalari = oteki.replace(tarif.rstrip(". "), " ")
        for sac, izi in _SAC_IZI:
            if re.search(rf"\b(?:{izi})\b", tarif, re.I) and not re.search(rf"\b(?:{izi})\b", baskalari, re.I) and not re.search(rf"\ban?\s+{sac}\s+{kimi}\b", metin.replace(tarif.rstrip('. '), " "), re.I):
                metin = re.sub(rf"\b(the)\s+{sac}\s+(?:{kimi}{'|guy|fellow|youth' if kimi == 'man' else ''})\b", rf"\1 {m[1].strip()}", metin, flags=re.I)
        metin = re.sub(rf"\b(the)\s+{kimi}\s+(?:in|with)\s+the\s+((?:red|blue|green|black|white|yellow|orange|grey|brown|purple|pink)\s+[a-z]+)\b", lambda x: f"{x[1]} {m[1].strip()}" if re.search(
            rf"\b{x[2].split()[0]}\s+(?:[\w-]+\s+){{0,2}}?{x[2].split()[1]}\b", tarif, re.I) and not re.search(rf"\b{x[2].split()[0]}\s+(?:[\w-]+\s+){{0,2}}?{x[2].split()[1]}\b", baskalari, re.I) else x[0], metin, flags=re.I)
    # "A plank breaks under the man in glasses", "The kid with the guitar case holds the copper steady" (rehber ve fotoğrafçı, otostopçu, 1 Ocak): gözlüğü ya da yükü yalnız onun tarifinde yazılan kişidir
    if not hayvan and _insan(ikinci) == 1:
        baskalari = oteki.replace(tarif.rstrip(". "), " ")
        metin = re.sub(r"\b(the)\s+(man|guy|fellow|kid|youth|boy|lad|woman|lady|girl)\s+(?:with|in)\s+(?:the\s+|round\s+)?((?:[a-z]+\s+)?(?:glasses|case|backpack|cane|crutch|scar|monocle|eyepatch|eye\s+patch|pipe|turban|guitar|satchel))\b",
                       lambda x: f"{x[1]} {m[1].strip()}" if re.search(rf"\b{x[3]}\b", tarif, re.I) and not re.search(rf"\b{x[3]}\b", baskalari, re.I) and not (
                           _ERIL.search(tarif) if x[2].lower() in ("woman", "lady", "girl") else x[2].lower() != "kid" and _DISIL.search(tarif)) else x[0], metin, flags=re.I)
        # "The musician drags the mutt inside" (gitar kutulu otostopçu, 1 Ocak)
        if re.search(r"\b(?:guitar|violin|fiddle|cello|accordion|trumpet|saxophone|flute|banjo|lute)\b", tarif, re.I) and not re.search(r"\bmusicians?\b|\b(?:guitar|violin|cello|accordion|trumpet|flute)", oteki.replace(
                tarif.rstrip(". "), " "), re.I):
            sozler.append("musician")
    # "The ponytailed girl pounds him on the back" (dalgıç ve yeğeni, 1 Ocak)
    if not hayvan and (kimi := re.search(r"\b(?:girl|boy)\b", tarif, re.I)):
        for sac, izi in (("ponytailed", r"ponytail"), ("pigtailed", r"pigtails"), ("braided", r"braids?"), ("freckled", r"freckle[sd]"), ("curly-haired", r"curls|curly"), ("barefoot", r"bare(?:foot|\s+feet)")):
            if re.search(rf"\b(?:{izi})\b", tarif, re.I) and not re.search(rf"\b(?:{izi})\b", oteki.replace(tarif.rstrip(". "), " "), re.I):
                metin = re.sub(rf"\b(the)\s+{sac}\s+{kimi[0]}\b", rf"\1 {m[1].strip()}", metin, flags=re.I)
    # "His boy drags a plank through the snow" (Viking ve oğlu), "Her grandchild hops from one foot to the other" (1 Ocak): filmin tek çocuğudur
    if not hayvan and _COCUK_SOZU.search(tarif) and not bebek(tarif) and not cocuk:
        metin = re.sub(rf"\b(his|her)\s+(?:(?:little|young|small)\s+)?(?:grandchild|{'boy|lad' if _ERIL.search(tarif) else 'girl'})\b(?!['’]?s\s+(?:room|bed)\b|\s+(?:friend|scout|band))",
                       lambda x: f"{'The' if x[1][0].isupper() else 'the'} {m[1].strip()}", metin, flags=re.I)
    # "The guy in white jumps out and pulls her up" (yarış pilotu, 1 Ocak): üstündeki rengi yalnız ona uyan kişidir
    if not hayvan and _insan(ikinci) == 1:
        cinsi = r"man|guy|figure|boy" if _ERIL.search(tarif) else r"woman|lady|figure|girl" if _DISIL.search(tarif) else "figure"
        metin = re.sub(rf"\b(the)\s+(?:{cinsi})\s+in\s+(red|blue|green|black|white|yellow|orange|grey|gray|brown|purple|pink)(?=\s*[.,;!]|\s+(?:\w+ly\s+)?[a-z]+s\b)", lambda x: f"{x[1]} {m[1].strip()}" if (g := re.compile(
            rf"\b{x[2]}\b(?!\s+(?:[\w-]+\s+)?(?:hair|beard|eyes|mustache|braids?|curls|ponytail))", re.I)).search(tarif.split("wearing", 1)[-1]) and not g.search(oteki.replace(tarif.rstrip(". "), " ")) else x[0], metin, flags=re.I)
    # "The maid brings a little box" (Kyoto'daki çay ustası, 1 Ocak): "the servant girl" hizmetçidir
    sozler += ["maid"] * bool(re.match(r"(?:servant|serving|kitchen|chamber)\s*(?:girl|maid|woman)\b", m[1], re.I) and not re.search(r"\bmaids?\b", oteki.replace(tarif.rstrip(". "), " "), re.I))
    sozler += [y for x in _MESLEK_ESI if x[0] == m[1].split()[-1].lower() for y in x[1:] if not re.search(rf"\b{y}\b", oteki, re.I)] if not hayvan else []
    # "The redhead stands up and holds out a crumpled bill" (motorcu kadın ve otostopçu, 1 Ocak): saç rengiyle anılan, filmde o saçın tek sahibidir
    sozler += [y for y, izi in (("redhead", r"(?:red|ginger|copper|auburn)"), ("blonde", r"(?:blonde?|golden)")) if not hayvan and re.search(rf"\b{izi}(?:-haired\b|\s+(?:[\w-]+\s+){{0,2}}?)(?:(?<=haired)|hair|curls|"
                                                            rf"braids?|ponytail|pigtails|"
                                                            rf"locks|bob|bun)\b", tarif, re.I)
               and not re.search(rf"\b{izi}\b", oteki.replace(tarif.rstrip(". "), " "), re.I)]
    if (kisalt := _AILE_KISA.get(m[1].split()[-1].lower())) and not re.search(rf"\b{kisalt}\b", oteki):         # "Dad lifts her over the puddle"
        metin = re.sub(rf"\b(?:((?:[Hh]er|[Hh]is|[Tt]heir|[Tt]he)\s+)(?i:{kisalt})|{kisalt})\b", lambda x: (x[1] or f"{'The' if re.search(r'(?:^|[.!?|] )$', metin[:x.start()]) else 'the'} ") + m[1].strip(), metin)
    if hayvan and _ad(ikinci) in _KUS_ADI and not re.search(r"\bbirds?\b", oteki.replace(tarif, " "), re.I):
        sozler.append("bird")
    # "The mother sways from foot to foot, her belly huge" (hayvan bakıcısı ve doğuran fil, 1 Ocak): filmde insan anne yoksa tarifinde anne yazan hayvandır
    if hayvan and re.search(r"\bmother\b", tarif, re.I) and not re.search(r"\b(?:mother|mom|mum|woman|wife)\b", oteki.replace(tarif.rstrip(". "), " "), re.I):
        metin = re.sub(rf"\b(the)\s+(?:(?:big|tired|exhausted|grey|old|proud|anxious)\s+)?mother\b(?!\s+{re.escape(_ad(ikinci))}\b)", rf"\1 {m[1].strip()}", metin, flags=re.I)
    # "The boy throws himself against the wheel" (denizaltı kaptanı ve on dokuzundaki tayfa, 1 Ocak): çocuğun olmadığı filmde ergen yan kişidir
    if not hayvan and _insan(ikinci) == 1 and _ERGEN_YAS.search(tarif) and not cocuk:
        sozler += ["youngster", "teenager", "teen", "kid"] + ["boy", "lad"] * (not _DISIL.search(tarif)) + ["girl", "lass"] * (not _ERIL.search(tarif) and bool(_DISIL.search(tarif)))
    # "They march around the table, the little queen in front" (kral, soytarı ve torunu, 1 Ocak): tacı takan torunudur
    sozler += [r"(?<=\blittle\s)queen"] * bool(re.search(r"\bgirl\b", tarif, re.I) and not hayvan and not re.search(r"\bqueen\b", oteki, re.I)) + [r"(?<=\blittle\s)king"] * bool(
        re.search(r"\bboy\b", tarif, re.I) and not hayvan and not re.search(r"\bking\b", oteki, re.I))
    sozler += ["princess"] * bool(re.search(r"\bgirl\b", tarif, re.I) and not _DISIL.search(oteki)) + ["prince"] * bool(re.search(r"\bboy\b", tarif, re.I) and not _COCUK_SOZU.search(oteki)) if not hayvan else []
    if hayvan and yavru and gercek_beden(kim) and not re.search(r"\b(?:mother|father)\b", oteki, re.I) and (tur := _tur(kim)):          # "The mother licks the cub's head": anne, kadın değil parstır
        metin = re.sub(rf"\b(the\s+(?:mother|father))(?!\s+{re.escape(tur)}\b)(?=['’]s\b|\s+(?:\w+ly\s+)?[a-z]+s\b|[,.;])", rf"\1 {tur}", metin, flags=re.I)
    for soz in sozler:
        belirli = rf"\b(the)\s+{_ES_ONU}{soz}\b(?!\s+(?:{re.escape(m[1].split()[-1])}|elephant|goat|bird|bear|deer|seal|animal|carriage|blanket|bed|seat|chair|clothes|shoes)\b)"
        cogulu = {"child": "children", "baby": "babies", "lady": "ladies", "gentleman": "gentlemen"}.get(soz, f"{soz}s")
        if re.search(rf"\b{soz}\b", m[1], re.I) or len(re.findall(belirli, metin, re.I)) != len(re.findall(rf"\b(?:{soz}|{cogulu})\b", esya.sub(" ", metin), re.I)):
            continue
        # "The old seaman puts his cap on her head" (fener bekçisi ve kırkındaki kaptan, 1 Ocak): yaşlı olan kahramandır, kasketi takan kaptan olmuştu
        baska_yasli = not hayvan and not _YASLI_SOZU.search(tarif) and _YASLI_SOZU.search(oteki)
        metin = re.sub(belirli, lambda x: x[0] if baska_yasli and re.search(r"\b(?:old|elderly)\b", x[0], re.I) else f"{x[1]} {x[2] or ''}{m[1].strip()}", metin, flags=re.I)
    return metin


def ikinciyi_adiyla(metin: str, ikinci: str) -> str:
    """İkinci kişi "the granddaughter, a girl of six" ise sahnedeki "the girl" -> "the granddaughter": kucaklama, kaldırma, bakılan kişi kuralları
    onu adından tanır (29 Aralık). Kahraman da o sözle anılabiliyorsa ya da başka bir "girl" varsa metin aynen döner."""
    from otonom_denetci import _insan

    metin = _es_adiyla(metin, ikinci)
    m = re.match(r"(the\s+[^,]{2,40}),\s+(?:an?|one)\s+([^,.]*)", ikinci, re.I)
    tur = m and re.search(r"\b(girl|boy|man|woman|child|toddler|baby)\b", m[2], re.I)
    kim = (_cumleler(metin) or [""])[0]
    if not tur or re.search(rf"\b{tur[1]}\b", m[1], re.I) or not re.search(rf"\bthe\s+(?:[\w-]+\s+){{0,2}}{tur[1]}\b", metin, re.I):
        return metin
    ad, n = m[1][4:].strip(), tur[1].lower()
    # Kahraman o sözle anılamaz: çocuk sözünde yetişkin, "man" sözünde kadın ya da hayvan
    # "The little boy bends over the water" (Nil'deki kız ve kardeşi, 1 Ocak): kız kahramanın filminde "the boy" kardeşidir
    karsi = n in ("boy", "girl") and bool((_DISIL if n == "boy" else _ERIL).search(kim)) > bool((_ERIL if n == "boy" else _DISIL).search(kim))
    olmaz = not _insan(kim) and canli_hayvan(kim) or (not _COCUK_SOZU.search(kim) or karsi if n not in ("man", "woman") else (_DISIL if n == "man" else _ERIL).search(kim) or _COCUK_SOZU.search(kim))
    belirli = rf"\b(the)\s+(?:(?:little|small|young|tiny|old|elderly)\s+)*((?:sleeping|tired|frightened|scared|sick|poor|smiling|laughing|crying|weeping|shivering|sad|happy)\s+)?{n}\b"
    if not olmaz or len(re.findall(belirli, metin, re.I)) != len(re.findall(rf"\b(?:{n}s?|{n}ren|{'women' if n == 'woman' else 'men' if n == 'man' else 'babies'})\b", metin, re.I)):
        return metin
    return re.sub(belirli, lambda x: f"{x[1]} {x[2] or ''}{ad}", metin, flags=re.I)


# "The granddaughter kisses the old man on the cheek" iki dudağı birbirine değdirdi, "kisses the granddaughter on the forehead" burunları (29 Aralık). Çocuğun olduğu
# sahnede öpmek kucaklamaya döner: "hugs the old man tightly" aynı ikiliyi doğal çizdi. El öpmek, uzaktan öpücük, eşya ve hayvan öpmek kalır.
_OPULEN = r"(?:(?:the\s+)?(?:top|back|side|crown)\s+of\s+)?"
_OPULEN_YER = r"(?:\w+\s+)?(?:forehead|cheeks?|head|nose|temples?|brow|hair|curls|face|lips|mouth|chin)\b"
_OPULEN_KISI = r"(?P<kim>him|her|them|each other|one another|(?:the|his|her)\s+(?:[\w-]+\s+){0,2}?[\w-]+)"
_OPULENIN = r"(?P<kim>his|her|their|(?:the|his|her)\s+(?:[\w-]+\s+){0,2}?[\w-]+['’]s)"
OPMEK = tuple(re.compile(x, re.I) for x in (
    rf"\bkiss(?P<ek>es|ing|ed)?\s+{_OPULEN_KISI}\s+(?:\w+ly\s+)?on\s+{_OPULEN}(?:the|his|her|both|each)\s+{_OPULEN}(?:(?:his|her)\s+)?{_OPULEN_YER}",
    rf"\bkiss(?P<ek>es|ing|ed)?\s+{_OPULEN}{_OPULENIN}\s+{_OPULEN_YER}",
    rf"\b(?:press|plant|plac|lay|giv|put|leav)(?P<ek>es|ing|e|s)?\s+an?\s+(?:\w+,?\s+){{0,2}}kiss\s+(?:on|to|onto|against|upon)\s+{_OPULEN}{_OPULENIN}\s+{_OPULEN_YER}",
    rf"\bgiv(?P<ek>es|ing|e)\s+{_OPULEN_KISI}\s+an?\s+(?:\w+,?\s+){{0,2}}kiss\b(?:\s+on\s+(?:the|his|her)\s+{_OPULEN_YER})?",
    rf"\bpress(?P<ek>es|ing)?\s+(?:his|her)\s+lips\s+(?:\w+ly\s+)?(?:to|on|onto|against)\s+{_OPULEN}{_OPULENIN}\s+{_OPULEN_YER}",
    r"\bkiss(?P<ek>es|ing|ed)?\s+(?P<kim>him|her|them|each other|one another|(?:the|his|her)\s+(?:(?:little|small|young|old|sleeping|smiling|crying)\s+)*(?:boy|girl|child|baby|son|daughter|grand(?:son|daughter|child|mother|father|ma|pa)|"
    r"mother|father|mom|dad|sister|brother|(?:wo)?man))(?:\s+good(?:night|bye))?(?=\s*(?:[,.;!]|$)|\s+(?:and|as|while|before|then|softly|gently|again)\b)",
))


# "The old man sits behind the granddaughter and braids her hair": dedenin eli boş durdu, torun kendi saçını tuttu. İki elin yeri ve torunun eli yazılınca doğru
# örüldü (29 Aralık)
ORMEK = re.compile(r"\b(?P<yer>(?:sits|stands|kneels)\s+behind\s+(?P<kim>her|him|the\s+(?:[\w-]+\s+){0,2}?[\w-]+))\s+and\s+(?:\w+ly\s+)?(?:braids|plaits)\s+(?P<iye>her|his)\s+(?:(?:long|wet|curly|dark|brown|black|blond|red)\s+)*hair"
                   r"(?:\s+with\s+both\s+(?:of\s+)?(?:(?:his|her)\s+)?hands)?(?=\s*[.;]|,\s+(?:humming|smiling|singing)\b)", re.I)


def ormeyi_yaz(metin: str, ikinci: str) -> str:
    """"He sits behind the girl and braids her hair." -> "He sits behind the girl, braiding her hair with both hands, while she looks ahead with her hands resting in her lap."."""
    from otonom_denetci import _insan

    if not ORMEK.search(metin) or not (_insan((_cumleler(metin) or [""])[0]) and _insan(ikinci)):
        return metin
    return ORMEK.sub(lambda m: f"{m['yer']}, braiding {m['iye'].lower()} hair with both hands, while {'she' if m['iye'].lower() == 'her' else 'he'} looks ahead with {m['iye'].lower()} hands resting in {m['iye'].lower()} lap", metin)


# "The barber cuts his hair with scissors" (film okuması, 1 Ocak): oturduğu yazmayan adam ayakta, berberle yüz yüze duruyordu
_SAC_ISI = re.compile(r"(?:^|(?<=[.!?,] )|(?<=and ))(?:(?P<yapan>He|She|he|she|[Tt]he\s+(?:[\w-]+\s+){0,2}?[\w-]+)\s+|(?<=and ))(?:\w+ly\s+)?(?:cuts|trims|combs|brushes|styles|braids|plaits|dries|curls|shaves)\s+"
                      r"(?P<iye>his|her|the\s+(?:[\w-]+\s+){0,2}?[\w-]+['’]s)\s+(?:(?:long|short|wet|curly|thick|thin|messy|dark|brown|black|blond|red|grey|gray|white)\s+){0,2}(?:hair|beard|head|braids?)\b[^.!?]*[.!?]")


_SAC_FIILI = {"cuts": "cutting", "trims": "trimming", "combs": "combing", "brushes": "brushing", "styles": "styling", "braids": "braiding", "plaits": "plaiting", "dries": "drying", "curls": "curling",
              "shaves": "shaving"}


def sac_isi(metin: str, ikinci: str) -> str:
    """Saçı başkası tarafından kesilen, taranan, örülen kişi sandalyede oturur, öteki hemen arkasında durur. Önce oturan yazılır, yapan bir kez anılır: eylemden sonra bir daha
    "him standing right behind her" yazınca dede kızın iki yanına iki kez çizildi (1 Ocak, altı çizim)."""
    from otonom_denetci import _insan

    kim = (_cumleler(metin) or [""])[0]
    ad = re.match(r"the\s+([^,]{2,40}),", ikinci, re.I)
    m = _SAC_ISI.search(metin, len(kim))
    if not m or not ad or _insan(kim) != 1 or _insan(ikinci) != 1 or re.search(r"\b(?:sits?|sitting|seated|lies|lying|kneels?|kneeling|behind|chair|stool|bench|lap|bed|horse|mirror)\b", " ".join(olaylar(metin[len(kim):])), re.I):
        return metin
    bas = m.start() if metin[m.start() - 2:m.start()] == ". " else metin.rfind(". ", 0, m.start()) + 2
    ozne = re.match(rf"he\b|she\b|the\s+{re.escape(ad[1].strip())}\b(?!['’])", metin[bas:], re.I)                # "He hums a song and braids her hair"
    oteki, yapan, iye = ad[1].strip(), (m["yapan"] or (ozne[0] if ozne else "")).lower(), m["iye"].lower()
    zamir = "she" if _DISIL.search(kim) else "he"
    ikincinin = "she" if _DISIL.search(ikinci) else "he"
    # "The boy dries his hair with a towel": ikisi de erkekse söz kendi saçıdır. Berber, çocuğun yanındaki büyük de ötekinin saçını yapar
    ustasi = zamir != ikincinin or re.search(r"\b(?:barber|hairdresser|hair\s?stylist|stylist|coiffeur|nurse|caregiver)\b", oteki, re.I) or _COCUK_SOZU.search(kim) and not _COCUK_SOZU.search(ikinci)
    yapan = zamir if re.fullmatch(rf"the\s+(?:{'|'.join(map(re.escape, adlari(kim)))})", yapan, re.I) else yapan
    if ustasi and re.fullmatch(rf"the\s+{re.escape(oteki)}", yapan, re.I) and iye in ("his", "her") and {"his": "he", "her": "she"}[iye] == zamir:          # berber kahramanın saçını keser
        oturan, tarifi, onun = zamir.capitalize(), kim, zamir
    elif yapan in ("he", "she") and yapan == zamir and (re.fullmatch(rf"the\s+{re.escape(oteki)}['’]s", iye, re.I) or iye in ("his", "her") and {"his": "he", "her": "she"}[iye] == ikincinin != zamir):
        oturan, tarifi, onun = f"The {oteki}", ikinci, ikincinin
    else:
        return metin
    ayak = "shoes" if re.search(r"\b(?:shoes|boots|sneakers|loafers|moccasins)\b", tarifi, re.I) else "feet"
    fiil = re.search(r"((?:\w+ly\s+)?)\b(" + "|".join(_SAC_FIILI) + r")\b", m[0])
    isi = f"{m[0][:fiil.start()]}stands right behind the chair, {fiil[1]}{_SAC_FIILI[fiil[2]]}{m[0][fiil.end():]}"
    return (f"{metin[:bas]}{oturan} sits on a wooden chair, both {ayak} flat on the floor, both hands resting in {'his' if onun == 'he' else 'her'} lap. "
            f"{metin[bas:m.start()]}{isi}{metin[m.end():]}")


def opmeyi_yaz(metin: str, ikinci: str) -> str:
    """Çocuklu sahnede "kisses the granddaughter on the forehead" -> "hugs the granddaughter tightly"."""
    from otonom_denetci import _insan

    if not re.search(r"\bkiss|\blips\b", metin, re.I):
        return metin
    kim = (_cumleler(metin) or [""])[0]
    if not (_insan(kim) and _insan(ikinci) and (_COCUK_SOZU.search(kim) or _COCUK_SOZU.search(ikinci))):
        return metin

    def yaz(m: re.Match) -> str:
        o = re.sub(r"['’]s$", "", m["kim"])
        o = {"his": "him", "their": "them"}.get(o.lower(), o)
        ek = (m["ek"] or "").lower()
        c = f"hug{'ging' if ek == 'ing' else 'ged' if ek == 'ed' else 's' if ek in ('es', 's') else ''} {o} tightly"
        return c[0].upper() + c[1:] if m[0][0].isupper() else c
    for kalip in OPMEK:
        metin = kalip.sub(yaz, metin)
    return metin


def _hayvana_genis(metin: str, ikinci: str) -> str:
    """"The hunter kneels and opens the trap with both hands ... A medium shot": kahraman kurtken bel planı kurdun başını ve göğsünü istiyor, avcının elleri ve kapan
    kadrajın dışında kalıyordu (31 Aralık, metin provası). Yerdeki hayvanla ya da uzun robotla insanın birlikte olduğu bel planı dizden yukarıyı gösterir; kucaktaki hayvan bel planına sığar."""
    from otonom_denetci import _insan

    kahraman = (_cumleler(metin) or [""])[0]
    yerde = re.search(r"on all fours|hard shell|covered in scales", gercek_beden(kahraman)) or _ad(kahraman) in _GERCEK_YARATIK or _makine(ANATOMI, kahraman) != ANATOMI
    if _insan(ikinci) != 1 or not yerde or re.search(rf"\b(?:{_SARILIR}|{_TASIR})|\b(?:arms|lap|shoulders?)\b", metin[len(kahraman):], re.I):
        return metin
    return " ".join(_BEL_PLANI.sub(UCLU_PLAN, c) if KAMERA.search(c) else c for c in _cumleler(metin))


# "At dawn they shake hands", "As the sun sets, they walk home" (uydurma film, 1 Ocak): sahne "They" ile değil zaman sözüyle açılıyor
_IKISI = re.compile(r"(?:They|Their|Both of them|The two of them|(?:Together|Finally|Later|Then|Now|Soon|Outside|Inside|Side by side|Hand in hand),?\s+they|"
                    r"(?:At|In|On|By|After|Before|Under|Beside|Near)\s+(?:(?!(?:and|as|while|when|but)\b)[\w-]+\s+){0,4}?(?!(?:and|as|while|when|but)\b)[\w-]+,?\s+they|"
                    r"As\s+the\s+(?:sun|moon|rain|snow|storm|music|night|day|door|light|train|boat)\s+\w+(?:\s+\w+)?,\s+they)\b(?!\s+(?:who|say)\b)")

# (kahraman kadın, erkek, yan kişi kadın, erkek) -> yan kişiyi gösteren söz. "his letter", "her photo" kişinin kendisi değildir
# "She rests her head on his shoulder", "asleep in the chair beside her bed, holding her hand" (1 Ocak): omzu ya da eli anılan kişi sahnededir, çizilmiyordu
_BEDEN_SOZU = (r"(?:[\w-]+\s+){0,2}?(?:hands?|fingers?|palms?|arms?|shoulders?|feet|foot|legs?|ankles?|wrists?|toes|heels?|wounds?|beard|hair|head|face|cheeks?|forehead|hair|head|"
               r"eyes|ears?|lips|chin|nose|brow|neck|chest|back|lap|knees?|tears|embrace|side|bedside|(?:hospital\s+)?bed|wheelchair)\b"
           r"(?!['’])")
_ONA = {(True, False, False, True): re.compile(rf"\b(?:he|him)\b|\bhis\s+{_BEDEN_SOZU}|\b(?:over|around|against|on|in|into|under|beside|touching|holding)\s+his(?=\s*[.,;]|\s+(?:on|in|and|as|while)\b)", re.I),
        (False, True, True, False): re.compile(rf"\bshe\b|\bher\s+{_BEDEN_SOZU}|"
                                               r"\bher(?=\s*(?:[.,;!]|$)|\s+(?:an?|the|to|at|in|on|with|from|up|down|by|into|onto|and|as|while|through|toward|towards|across|over|his|around|back|off|out|close|tightly|"
                                               r"gently|home|away|aside|forward|along|inside|outside|ashore|upright|awake|high|"
                                               r"until|so|before|after|for|about|near|beside|behind|under|past|against|because|if|what|where|why|when|how|who|that|but|alone|softly|slowly|quietly|carefully|all|some|one|two|this|his)\b)|"
                                               # "He pours her tea from the thermos" (kamyoncu ve otostopçu, 1 Ocak): "her tea" kızın çayı sanılıyordu, kız karede yoktu
                                               r"\b(?:pour|give|hand|offer|bring|make|buy|serve|cook|throw|toss|pass|feed)e?s\s+her\s+(?:(?:some|hot|warm|cold|fresh|black|sweet)\s+)?(?:tea|coffee|water|soup|milk|bread|food|"
                                               r"breakfast|dinner|chocolate|medicine|juice|cocoa|rice|honey|flowers)\b|"
                                               # "He helps her climb onto the camel", "He lets her drink" (1 Ocak): pilot sahnede yoktu
                                               r"\b(?:help|let|make|watch|hear|see|teach)(?:e?s)?\s+her\s+(?:to\s+)?(?:climb|drink|stand|sit|ride|walk|get|eat|sleep|rest|breathe|cross|carry|hold|lift|put|pull|push|open|escape|mount|"
                                               r"dismount|reach|see|find|look|touch|feed|dance|swim|run|jump|try|go|pass|win|taste|play|steer|paddle|tie|pack|build|dig|leave|board|float|balance)\b", re.I)}
_IKISI_ARADA = re.compile(r"\b(?:they both|they (?:\w+ ){0,3}together|both of them|the two of them|hand in hand|arm in arm|each other|one another)\b", re.I)
# "A ship's horn answers and they hug", "He pins the hem of her dress" (uydurma filmler, 1 Ocak): cümle "They" ile başlamayınca yanındaki çocuk, adı geçmeyince üstündeki elbise iğnelenen gelin çizilmiyordu
_SONRA_IKISI = re.compile(r"\b(?:and|as|while|until|then|before)\s+they\s+(?:\w+ly\s+)?(?:hug|embrace|laugh|smile|cry|weep|dance|kiss|shake\s+hands|"
                          r"hold\s+hands|cheer|celebrate|sit|walk|run|stand|look\s+at\s+each|share|sing|eat|drink|wave|watch)\b", re.I)
_HAYVAN_YAPAR = (r"sniff|lick|bark|howl|growl|purr|roar|nuzzle|nudge|wag|jump|leap|run|walk|trot|sit|lie|sleep|curl|climb|follow|eat|drink|look|stare|watch|tilt|lift|lower|rest|press|swim|fly|land|perch|hop|chase|"
                 r"snatch|steal|grab|drop|drag|pull|bring|lead|guard|stand|stop|turn|crouch|creep|sneak|snuggle|lean|paw")
_USTUNDEKI = r"(?:pin|hem|adjust|straighten|fasten|zip|button|unbutton|tie|lace|smooth|fix|brush|dust|lift|tuck|plump|fluff|change)(?:s|es)?\s+(?:up\s+|off\s+|in\s+)?(?:the\s+(?:hem|collar|sleeves?|train|veil|back|buttons?|" \
    r"ribbon)\s+of\s+)?{}\s+(?:[\w-]+\s+){{0,2}}?" \
    r"(?:dress|gown|skirt|collar|sleeves?|tie|bow\s+tie|coat|jacket|shirt|vest|veil|scarf|necklace|hat|cap|hem|train|shoes?|boots?|shoelaces?|laces|uniform|costume|kimono|sash|belt|cloak|blankets?|pillows?|quilt|bandages?|" \
    r"sling|oxygen\s+mask)\b"
_UZAKTA_ANAR = re.compile(r"\b(?:think|miss|remember|wait|dream|search|look(?:s|ing)?\s+for|call|phon|writ|letter|photo|portrait|picture|video|memor|voice|grave|imagin|gone|disappear|vanish)\w*", re.I)


# "The goat grabs his hat and trots away. ||| She chases it down the steps", "The foal stumbles. ||| He strokes it" (1 Ocak): bir önceki sahnede anılan hayvan bu sahnede yalnız "it" ise karede yoktu
# "whispers in its ear and gives it a carrot", "throws it a piece of his sandwich", "the squire rides on its back" (eşekli, köpekli, atlı uydurma filmler, 1 Ocak): hayvan karede yoktu
_ONA_VERIR = re.compile(r"\b(?:giv|feed|throw|toss|offer|hand)(?:s|es)\s+it\s+(?:half|the\s+(?:rest|other|last|bigger)|one|some)\b|"          # "He breaks his bread in two and throws it half": kurt karede yoktu
                        r"\b(?:giv|feed|throw|toss|offer|bring|hand|buy|show)(?:s|es)\s+it\s+(?:an?|the|some|his|her|their)\s+(?:[\w-]+\s+){0,3}?(?:carrots?|food|fish|bread|chocolates?|cand(?:y|ies)|flowers?|"
                        r"biscuits?|cakes?|eggs?|honey(?:comb)?|bananas?|peanuts?|handful|toys?|blanket|scarf|bottle|bowl|meat|milk|water|sandwich|bone|apples?|hay|oats|"
                        r"seeds?|nuts?|grain|treats?|"
                        r"cookies?|cheese|drink|bath|hug|kiss|pat|name|scratch|pieces?|crumbs?|sugar|ball|stick|leaf|grass|corn|berr(?:y|ies)|sausage)\b|"
                        r"\bits\s+(?:[\w-]+\s+)?(?:ears?|fur|mane|muzzle|nose|paws?|belly|hoof|hooves|beak|feathers|snout|forehead|chin|cheeks?|eyes)\b|\b(?:rid|sit|climb|jump|get|hop)\w*\s+(?:up\s+)?(?:on|onto)\s+its\s+back\b|"
                        r"\b(?:strok|pat|pet|kiss|scratch|rub|bandag|comb|touch|wip|wash|bind|wrap|splint|stitch|treat|hold|support|cradl)\w*\s+its\s+(?:[\w-]+\s+){0,2}?(?:neck|head|back|side|wings?|tail|face|legs?|"
                        r"feet|foot|wounds?|arms?|hands?|paws?|shoulders?|chest)\b|"
                        # "A gull dives at it and the girl shields it with her body", "turns it over gently", "holds out a honeycomb to it", "watch it swim away" (kaplumbağalı, ayılı uydurma filmler, 1 Ocak)
                        r"\b(?:turns|flips|rolls)\s+it\s+(?:over|upright|back\s+on\b)|\b(?:shields|protects|defends|hides|saves|frees)\s+it\b|\b(?:dives|snaps|growls|barks|hisses|shouts|smiles|waves)\s+at\s+it\b|"
                        r"\b(?:holds?\s+out|offers?|gives?|hands?|throws?|stretch(?:es)?\s+out|reach(?:es)?\s+out|brings?)\s+(?:an?|the|some|his|her|one)\s+(?:[\w-]+\s+){1,3}?(?:to|toward|towards|for)\s+it(?=\s*(?:[.,;!]|$)|\s+and\b)|"
                        r"\b(?:watch|watches|see|sees|let|lets|help|helps)\s+it\s+(?:swim|fly|go|run|walk|crawl|climb|play|sleep|eat|dance|drink|leave|disappear|stand|escape)\b|"
                        r"\b(?:shak|hold|tak|squeez|repair|fix|clean|polish|oil|bandag|lift)\w*\s+its\s+(?:[\w-]+\s+){0,2}?(?:hands?|paws?|claws?|wings?|arms?|legs?)\b|"
                        # "looks it in the eyes", "The widow shoos it away with a broom", "It turns around and disappears", "It climbs onto the surfboard" (jaguarlı, kazlı, foklu uydurma filmler, 1 Ocak)
                        r"\b(?:looks|stares|gazes)\s+it\s+(?:\w+\s+)?in\s+the\s+eyes?\b|\b(?:shoos|chases|scares|drives|waves|frightens)\s+it\s+(?:away|off|out|back)\b|"
                        r"^it\s+(?:\w+ly\s+)?(?:turns\s+(?:around|back|its)|climbs|crawls|swims|leaps|hops|creeps|scurries|gallops|steps|backs\s+away|slips\s+away|runs\s+off|lowers\s+its|raises\s+its|shakes\s+itself)\b|"
                        # "The recruit pulls its rope" (katır), "ties its hood", "throws it into the sky", "It comes back with a fox" (kartal): tarihî uydurma filmler, 1 Ocak
                        r"\b(?:above|around|over|under|beneath|behind|beside|near|off|onto|on|from|against)\s+its\s+(?:[\w-]+\s+){0,2}?(?:neck|head|back|side|shoulders?|legs?|tail)\b|"          # "He saws through the branch above its neck"
                        r"\bits\s+(?:[\w-]+\s+)?(?:rope|reins?|leash|halter|bridle|saddle|hood|harness|tail|talons|tusks|trunk|hump)\b|"
                        r"\b(?:throw|releas|launch|toss|let|set)(?:e?s)?\s+it\s+(?:free|go|(?:up\s+)?(?:into|to|toward)\s+the\s+(?:[\w-]+\s+)?(?:sky|air|wind|clouds|sun))\b|"
                        r"^it\s+(?:\w+ly\s+)?(?:comes|returns|flies|lands|circles|soars|swoops|glides|dives|charges|attacks|escapes|limps|wakes|licks|refuses|obeys|hides|peeks|stretches|flaps|flutters|perches|bends|slurps|"
                        r"(?:pulls|breaks|wriggles|struggles)\s+free|(?:spins|jumps|bounces|hums|beeps|rolls|glows|trembles|shakes)\s+with\s+(?:joy|delight|excitement|happiness|fear))\b|"
                        # "Slowly she rolls the jar towards it" (arıcı ve ayı)
                        r"\b(?:rolls|slides|pushes|tosses|kicks|walks|steps|creeps|crawls|inches|moves|leans|bends|runs|nods|points)\s+(?:(?:the|an?|some|his|her)\s+(?:[\w-]+\s+){1,3}?)?(?:slowly\s+|carefully\s+)?"
                        r"(?:toward|towards)\s+it(?=\s*(?:[.,;!]|$)|\s+(?:and|with|on|while)\b)|"
                        r"^it\s+(?:\w+ly\s+)?(?:carr|br|serv|pour|hand|giv|offer|show|lead|guid|follow|pull|drag|chas|splash|watch|sav|warn|greet|star|take)\w*\b[^.]*\b(?:them|him|her)\b|"
                        r"^it\s+(?:\w+ly\s+)?(?:sit|stand|lie|walk|run|jump|look|stare|wait|kneel|bow|nod|dance|cr(?:y|ie)|sleep|"
                        r"follow|eat|drink|sniff|lick|bark|howl|growl|purr|roar|nuzzle|nudge|wag|blink|nod|smile|yawn|snuggle|curl|chew|nibble|limp|trot|gallop|hop|whimper|whine|meow|chirp|bleat|neigh|grin|giggle|wave)s\b|"
                        r"^(?:he|she|they|the\s+(?:[\w-]+\s+){1,2}?)\s*(?:walk|run|rid|kneel|sit|stand|li|sleep|crouch|play|danc)(?:e?s|ies)?\s+(?:down\s+)?(?:beside|next\s+to|with|alongside|behind)\s+it\b", re.I)
# "The boy pulls the lamb out. ||| The boy carries it on his shoulders": taşınan, son anılan hayvandır
_ONU_TASIR = re.compile(r"\b(?:carr(?:y|ies)|holds?|cradles?|lifts?|rocks|warms|dries|washes|bathes|wraps|covers|leads|guides|rescues)\s+it\b|\b(?:lays|puts|sets|places)\s+it\b[^.,;]*\b(?:lap|arms|shoulders?|bed|"
                        r"nest|crib|cockpit|basket|cage|"
                        r"pocket|backpack|saddle|stall|stable|pen|tank|aquarium|pond|hood)\b|\bwith\s+it\s+(?:in|on|under|against|inside)\s+(?:his|her|their)\s+(?:arms?|lap|shoulders?|chest|coat|hands|back)\b", re.I)
_ONU_SEVER = re.compile(r"\b(?:(?:chas|strok|cuddl|pet|pat|hug|feed|calm|rid|sooth|sadd?l|groom|milk|sheer|comfort|kiss|tam)(?:e?s|les|le|es|e|ing|ting)?|(?:run|rush|race|hurr|sprint|dash|call|crawl)\w*\s+(?:after|to|toward|towards)|"
                        r"(?:scratch|rub|tickl)\w*\s+(?=it\s+(?:behind|under|on))|(?:wrap|throw|put)\w*\s+(?:his|her|both)\s+arms\s+around)\s+it\b(?!\s+(?:into|onto|through|open|shut)\b)", re.I)


# "He takes off his cape and puts it on his shoulders" (titreyen er, uydurma film, 1 Ocak): kendi çıkardığını kendi omzuna koymaz, öteki kişidir ve karede yoktu
_OTEKININ_OMZU = re.compile(r"\b(?:takes\s+off|removes|unfastens|unclasps|unties)\s+(his|her)\s+(?:[\w-]+\s+){1,4}?and\s+(?:\w+ly\s+)?(?:puts|lays|drapes|places|wraps|hangs|throws|ties|sets)\s+(?:it|them)\s+"
                            r"(?:on|over|around|across|upon)\s+(\1)\s+(?:[\w-]+\s+){0,2}?(?:shoulders|neck|back|head|feet|hands)\b", re.I)
# "He holds the blade at his throat" (gladyatör, uydurma film, 1 Ocak): boğazına kılıç dayanan rakiptir, sahnede yoktu
_BOGAZINA = re.compile(r"^(he|she)\s+(?:\w+ly\s+)?(?:holds|presses|puts|lays|points|aims|raises|lowers)\s+(?:the|his|her|an?)\s+(?:[\w-]+\s+){0,2}?(?:blade|sword|knife|dagger|spear|lance|axe|tip|sabre|saber|staff)\s+"
                       r"(?:of\s+(?:the|his|her)\s+\w+\s+)?(?:at|to|against|toward|towards)\s+(his|her)\s+(?:throat|neck|chest)\b", re.I)


def onunki(olay: str, onceki: str, yan: str) -> bool:
    """Olay, önceki sahnede anılan hayvanı "it" diye mi anlatıyor?"""
    son = list(re.finditer(rf"\b(?:the|an?|his|her)\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yan))}\b"
                           r"(?!['’](?!s?\s+(?:[\w-]+\s+)?(?:head|neck|legs?|paws?|wings?|tail|eyes?|ears?|back|beak|trunk|horns?|fur|mane|nose|mouth|side|belly)\b))", onceki, re.I))
    if not son:
        return False
    # "The pelican steals a fish. ||| The granddaughter holds out another fish. She hides it behind her back" (1 Ocak): saklanan pelikan değil uzattığı balıktır
    if re.search(r"\b(?:holds\s+(?:out|up)|picks\s+up|pulls\s+out|takes\s+out)\s+(?:another|an?|one)\s+", onceki[son[-1].end():], re.I) and re.match(
            r"(?:he|she)\s+(?:\w+ly\s+)?(?:hides|drops|throws|eats|puts|keeps|swallows|breaks|lowers)\s+it\b", olay, re.I):
        return False
    # "She opens her hands, and it flutters up to the window" (martı yavrulu uydurma film, 1 Ocak): yan cümlenin öznesi de odur, araya başka eşya girmediyse
    yarisi = re.search(r",?\s+(?:and|as|but|until|while|then)\s+(it\s.*)", olay, re.I)
    if yarisi and not re.search(r"\b(?:the|an?|his|her|its)\s+(?!(?:[\w-]+\s+)?(?:hands?|arms?|fingers?|palms?|eyes|head|fists?|lap|shoulders?|face|mouth)\b)\w+", olay[:yarisi.start()], re.I) and _ONA_VERIR.search(yarisi[1]):
        return True
    # "It slurps the noodles and claps. ||| He stares at it": son cümlenin öznesi hayvansa bakılan odur
    if re.search(r"\b(?:stares|looks|gazes|blinks|glares|points|laughs|grins|nods|winks|whistles)\s+at\s+it\b", olay, re.I) and re.match(
            rf"(?:it|the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yan))})\b", re.split(r"(?<=[.!?])\s+", onceki.strip())[-1], re.I):
        return True
    return bool(_ONU_SEVER.search(olay) or _ONA_VERIR.search(olay) or _ONU_TASIR.search(olay) and not re.search(          # "takes off his cape and puts it on ...": "it" pelerindir
        r"\b(?:takes|removes|picks|grabs|unfastens|unties|pulls|finds|opens)\b[^.]*\b(?:his|her|the|an?)\s+[\w-]+[^.]*\band\b[^.]*\bit\b", olay, re.I) and not re.search(
        r"\b(?:the|an?|his|her|its|another)\s+\w+", re.sub(r"\b(?:out\s+of|from|into|onto|in|on|under|behind|over|at|to|through|near|across|down|up|off|between)\s+(?:the|an?|his|her|its)\s+\w+", " ", re.sub(
            r"\b(?:his|her|its)\s+(?:[\w-]+\s+)?(?:eyes?|nose|ears?|tail|paws?|head|mouth|hands?|fingers?|face|lips|cheeks?|heart|breath|arms?|knees?|feet)\b", " ", onceki[son[-1].end():], flags=re.I), flags=re.I), re.I))


def kahramani_zamirle(bas: str, olay: str, *yanlar: str) -> str:
    """"The ranger throws him a rope", "The monk grabs him by the wrist" (filli ve maymunlu uydurma filmler, 1 Ocak): kahraman işiyle anılınca "him" kendisi sanılıyor, oğlan ve
    tüccar sahneye girmiyordu. Özne olan kahramanın adı "He" diye okunur; metin değişmez, yalnız kimin eksik olduğuna bakılırken kullanılır."""
    adi, kiz, oglan = _ad(bas), bool(_DISIL.search(bas)), bool(_ERIL.search(bas))
    if not adi or kiz == oglan or any(re.search(rf"\b{re.escape(adi)}\b", y.split(",")[0], re.I) for y in yanlar):
        return olay
    sifat, kendi = "|".join(map(re.escape, dict.fromkeys(re.findall(r"[a-z][\w-]*", bas.split(",")[0].lower())))), "she" if kiz else "he"
    # "The old man catches him by the collar" (ihtiyar samuray ve yetim, 1 Ocak): yaşıtı ve cinsi aynı başka yan kişi yoksa "the old man" kahramandır
    yasit = ("girl" if kiz else "boy") if (cocuk := bool(_COCUK_SOZU.search(bas))) else ("woman" if kiz else "man")
    if not any(bool((_DISIL if kiz else _ERIL).search(y)) and bool(_COCUK_SOZU.search(y)) == cocuk or re.search(rf"\b{yasit}\b", y, re.I) for y in yanlar):
        adi, sifat = rf"(?:{re.escape(adi)}|{yasit})", f"{sifat}|old|young|little|small"
    else:
        adi = re.escape(adi)
    return re.sub(rf"(^|,\s+|\b(?:and|as|while|until|then|but)\s+)the\s+(?:(?:{sifat})\s+){{0,3}}?{adi}\b(?!['’])", lambda m: m[1] + (kendi if m[1] else kendi.capitalize()), olay, flags=re.I)


def onunla(bas: str, yan: str, olay: str) -> bool:
    """"She gives him a high five" (1 Ocak): adı geçmeyen tek yan kişi zamirle anılınca sahnede yoktu, kadın tek başına çiziliyordu."""
    from otonom_denetci import _baskasi, _insan

    olay = kahramani_zamirle(bas, olay, yan)
    kiz, oglan = bool(_DISIL.search(yan)), bool(_ERIL.search(yan))
    zamir = _ONA.get((bool(_DISIL.search(bas)), bool(_ERIL.search(bas)), kiz, oglan))
    # "She drags him onto the beach" (deniz kızı), "The dog licks his face" (köpek): insan olmayan kahramanın sahnesinde "him" kendisi değildir
    if _insan(bas) != 1 and _insan(yan) == 1 and kiz != oglan and (melez_beden(bas) or canli_hayvan(bas) or makine_mi(bas)):
        onu = _ONA[(True, False, False, True) if oglan else (False, True, True, False)]
        oznesi = re.match(rf"(?:{'|'.join(['the', *(['he'] if kiz else ['she'])])})\b", olay, re.I) and not re.match(rf"the\s+(?:[\w-]+\s+){{0,2}}?{re.escape(_ad(yan))}\b", olay, re.I)
        m = oznesi and onu.search(olay, olay.find(" ", 4) if olay[:4].lower() == "the " else 0)
        return bool(m and not (" " in m[0] and re.search(r"\b(?:shakes?|lowers?|raises?|lifts?|turns?|tilts?|cocks?|buries|hides?|opens?|closes?|wags?|folds?|stretch\w*)\s+$", olay[:m.start()], re.I))
                    and not _UZAKTA_ANAR.search(olay) and not _baskasi(bas, olay, yan))
    # "She sniffs the lens and sits down next to him", "he lowers the camera and they watch the sunset side by side" (dişi aslanlı uydurma film, 1 Ocak): aslan iki sahnede de yoktu
    if _insan(bas) == 1 and canli_hayvan(yan):
        kadin = bool(_DISIL.search(bas))
        o = re.match(r"(?:(?:At|In|On|By|After|Then|Finally|Suddenly)\b[^,.]{0,30},\s+)?(it|he|she)\s+(?:\w+ly\s+)?(?:" + _HAYVAN_YAPAR + r")(?:e?s)\b", olay, re.I)
        return bool((o and o[1].lower() in ("it", "he" if kadin else "she") or _IKISI_ARADA.search(olay) or _SONRA_IKISI.search(olay)) and not _baskasi(bas, olay, yan))
    # "She kneels and wraps a blanket around her legs", "He gives him the key" (1 Ocak): aynı cinsten iki kişide nesne olan zamir ötekidir, yan kişi sahnede yoktu
    if _insan(bas) == _insan(yan) == 1 and (kiz, oglan) in ((True, False), (False, True)) and (kiz, oglan) == (bool(_DISIL.search(bas)), bool(_ERIL.search(bas))) and (
            not _UZAKTA_ANAR.search(olay) or re.match(r"(?:he|she)\s+(?:\w+ly\s+)?(?:shows|hands|gives|passes|offers)\s+(?:him|her)\s+(?:the|an?|his|her)\b", olay, re.I)):
        o, onun, onu = ("she", "her", r"her(?=\s*(?:[.,;!]|$)|\s+(?:an?|the|to|in|on|with|from|up|down|by|into|and|as|while|home|away|high|close|tightly|gently|until|before|after)\b)") if kiz else ("he", "his", "him(?!self)")
        beden = rf"{onun}\s+(?:legs|knees|feet|shoulders|lap|hands?)"
        # "closes the door behind him", "the flour falls around him" kendisidir: yalnız fiilin hemen ardındaki zamir ötekini gösterir
        if re.match(rf"{o}\b(?:[^.]*?\b(?:and|then)\s+|\s+)(?:\w+ly\s+)?(?:[a-z]+s|(?:glares|smiles|looks|stares|nods|waves|points|shouts|yells|winks|bows|grins|frowns|whispers|turns|runs|walks)\s+(?:at|to|toward|"
                    rf"towards))\s+{onu}", olay, re.I) \
                or _OTEKININ_OMZU.search(olay) or _BOGAZINA.search(olay) or re.search(
                rf"^{o}\b[^.]*?\b(?:kiss(?:es)?\s+{onun}\s+(?:forehead|cheeks?|hands?)|(?:pats|claps|slaps|squeezes|taps)\s+{onun}\s+(?:shoulders?|back|hands?)|kneels?\b[^.]*\b(?:around|over|on)\s+{beden})\b", olay, re.I):
            return not _baskasi(bas, olay, yan)
    once = m[0] if (m := re.match(r".*?(?=\b(?:and|as|while|until|then|before)\s+they\b)", olay, re.I)) else ""
    cogul_ozne = re.search(r"\b(?:the|two|three|his|her|some|many)\s+(?:[\w-]+\s+){0,2}?(?!(?:his|is|as|was|has|this|its)\b)[a-z]+s\s+(?![\w-]*s\b)[a-z]+", once, re.I)           # "The dogs bark and they run"
    ikili = (_IKISI_ARADA.search(olay) or _SONRA_IKISI.search(olay) and not cogul_ozne) and not (_HAYVAN_ADI | YAVRU) & set(re.findall(r"[a-z]+", olay.lower()))         # "She tickles her, they both laugh"
    ustunde = zamir and re.search(_USTUNDEKI.format("her" if kiz else "his"), olay, re.I)
    gosterir = re.match(r"(?:he|she)\s+(?:\w+ly\s+)?(?:shows?|hands?|gives?|passes|offers?|tells?|reads?)\s+(?:(?:him|her)(?=\s+(?:the|an?|his|her|some)\b)|(?:the|an?|his|her)\s+[^.,;]{1,40}?\s+to\s+(?:him|"
                        r"her)\b)", olay, re.I)        # "She shows him a photo"
    resimsiz = re.sub(r"\b(?:an?|the|his|her|their)\s+(?:[\w-]+\s+){0,5}?(?:photo\w*|portrait|picture|drawing)\b(?:\s+of\s+[^.!?]*)?", "it", olay, flags=re.I) if gosterir else olay
    # "The audience claps, he watches her from behind the curtain" (1 Ocak): salondaki kalabalık, "he" denen hademeyi sahneden düşürüyordu
    resimsiz = re.sub(r"\bthe\s+(?:whole\s+|entire\s+)?(?:audience|crowd|orchestra|class|jury)\b", "it", resimsiz, flags=re.I) if zamir else resimsiz
    yakin = re.sub(r"^it\s[^.]*?\b(?:and|as|while)\s+(?=(?:he|she)\b)", "", olay, flags=re.I)          # "It turns around and disappears, and she lets out her breath": giden jaguardır, rehber oradadır
    # "She pours him tea and reads the letter aloud": mektup yandaki iştir, çayı veren karededir
    yakin = re.sub(r"\s+(?:and|while|as)\s+(?:(?:he|she)\s+)?(?:reads|opens|folds|unfolds|takes|holds|unwraps|hides|finds)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}?(?:letter|photo\w*|portrait|note|telegram|postcard|picture)\b[^.]*",
                   "", yakin, flags=re.I)
    return bool(_insan(bas) == _insan(yan) == 1 and (ikili or ustunde or zamir and zamir.search(olay) and (gosterir or not _UZAKTA_ANAR.search(yakin))) and not _baskasi(bas, resimsiz, yan))


def _ikisi_birlikte(sahneler: list[str], tarifler: list[str]) -> list[str]:
    """"They lift a big silver fish out of the water together": bot yan kişiyi yalnız adının geçtiği sahneye yazar. Bu sahnede balıkçı tek başına çiziliyor, denetçi de
    "tam bir kişi" soruyordu (31 Aralık, metin provası). Kahraman tek, yan kişi filmde hep aynıysa ve sahnenin olayı "They" ile açılıyorsa onun da tarifi verilir."""
    kim = {t for t in tarifler if t}
    if len(kim) != 1 or all(tarifler) or cogul(next(iter(kim))) or cogul((_cumleler(sahneler[0]) or [""])[0]):
        return tarifler
    cumleler = [[c for c in _cumleler(s) if not re.match(r"(?:Second character|Third character|Key object):|Elsewhere\b", c)] for s in sahneler]
    from otonom_netlik import yinelenen

    ortak = yinelenen(cumleler)
    ilk = [next((c for c in x if c not in ortak), "") for x in cumleler]
    yan, bas = next(iter(kim)), (_cumleler(sahneler[0]) or [""])[0]

    def onlar(olay: str, once: str) -> bool:          # "The crowd forms a circle around them": önceki sahnede yanında olan kızdır; "lays the cards down and looks at them" değildir
        m = re.search(r"\b(?:around|toward|towards|at|for|behind|before|between|past|over|above|beside)\s+them\b", olay, re.I)
        return bool(once and m and not re.search(r"\b(?:the|his|her|its|some|two|three|many|old|small)\s+(?:[\w-]+\s+){0,2}?[a-z]{2,}s\b", olay[olay.find(" ", 4):m.start()], re.I))

    return [t or (yan if _IKISI.match(c) or onunla(bas, yan, c) or canli_hayvan(yan) and onunki(c, o, yan) or onlar(c, e) else "") for t, c, o, e in zip(tarifler, ilk, ["", *ilk], ["", *tarifler])]


# "The master holds the pages ... The gentleman drums his fingers" (ciltçi dükkânı, 207. tur): üçüncünün tarifi ucuncu_ayir'da çıkınca filmde tek beyefendi usta sanılıyor, "The master drums his fingers" oluyordu
_UCUNCUSU: dict[str, str] = {}


def _ucuncusuyla(metin: str, ikinci: str, ucuncu: str) -> str:
    """ikinciyi_adiyla; sahneden çıkarılmış üçüncü kişinin adı ikinciye geçtiyse üçüncü de bilinerek yeniden."""
    yeni = ikinciyi_adiyla(metin, ikinci)
    adi = re.compile(rf"\b{re.escape(ucuncu.split(',')[0].split()[-1])}\b", re.I) if ucuncu.split(",")[0].split() else None
    if not adi or len(adi.findall(yeni)) >= len(adi.findall(metin)):
        return yeni
    yeni = ikinciyi_adiyla(f"{metin} Third character: {ucuncu}", ikinci)
    return yeni[:yeni.rindex(" Third character: ")]


def ikinci_ayir(sahneler: list[str]) -> tuple[list[str], list[str]]:
    """(ikinci kişinin cümlesi çıkarılmış sahneler, her sahnedeki ikinci kişinin tarifi ya da "")."""
    metinler, tarifler = _isaret_ayir(IKINCI, sahneler)
    tarifler = _ikisi_birlikte(sahneler, tarifler)
    return [_hayvana_genis(sac_isi(ormeyi_yaz(opmeyi_yaz(_ucuncusuyla(m, t, _UCUNCUSU.get(s, "")), t), t), t), t) if t else m for s, m, t in zip(sahneler, metinler, tarifler)], tarifler


# Üç kişi göğüs planına sığmaz, çocuk kadrajın altında kalır: yakın ölçek dizden yukarısını gösteren plana döner
_UCLUYE_YAKIN = re.compile(
    r"\b(?:extreme\s+|tight\s+)?(?:medium\s+)?close-?ups?\b(?:\s+shot\b)?(?:\s+(?:of|on)\s+(?:(?:the|her|his|their)\s+)?(?:[\w'’-]+\s+){0,2}?(?:faces?|eyes|expressions?|hands?|fingers)\b)?|"
    r"\b(?:tight|close) shot\b|\b(?:waist[- ]up|over[- ]the[- ]shoulder|medium(?!\s+(?:wide|long|full)))\s+(?:[\w-]+\s+)?shot\b", re.I)
UCLU_PLAN = "medium wide shot from the knees up"
_BEL_PLANI = re.compile(r"\b(?:waist[- ]up|medium)(?!\s+(?:wide|long|full|close))(?:\s+[\w-]+){0,2}?\s+shot\b", re.I)


def _ucluye_genis(metin: str) -> str:
    return " ".join(_UCLUYE_YAKIN.sub(lambda m: UCLU_PLAN if m[0][0].islower() else UCLU_PLAN.capitalize(), c) if KAMERA.search(c) and not re.search(r"\b(?:insert|macro)\b", c, re.I) else c
                    for c in _cumleler(metin))


def ucuncu_ayir(sahneler: list[str]) -> tuple[list[str], list[str]]:
    """(üçüncü kişinin cümlesi çıkarılmış, yakın ölçeği üç kişiye göre açılmış sahneler, üçü bir arada olan sahnede onun tarifi, ötekilerde "")."""
    metinler, tarifler = _isaret_ayir(UCUNCU, sahneler)
    yeni = [_ucluye_genis(sac_isi(ormeyi_yaz(opmeyi_yaz(ikinciyi_adiyla(m, t), t), t), t)) if t else m for m, t in zip(metinler, tarifler)]
    _UCUNCUSU.update((x, t) for x, t in zip(yeni, tarifler) if t)
    return yeni, tarifler


# "the dough, a large soft ball of pale dough ... She slides the baked loaf out of the oven": hamur ekmek olmuşken hamurun görseli verilirse karede ekmeğin yanında bir top hamur da durur
_DONUSUR = [(re.compile(rf"\b(?:{neden})\b", re.I), re.compile(rf"\b(?:{ne})\b", re.I)) for neden, ne in (
    ("dough|batter", r"baked|loaf|loaves|bread|flatbread|pastry|pastries|pies?|pizza|cookies|buns|cakes?|pancakes?|bagels?|simit"), ("clay", r"pots?|vases?|jugs?|bowls?|cups?|jars?|pitchers?|figurine|statue|sculpture"),
    ("seeds?|seedlings?|saplings?|acorn", r"trees?|sprouts?|flowers?|blossoms?|plants?"), ("eggs?", r"chicks?|hatchlings?|duckling|gosling"), ("caterpillar|cocoon|chrysalis", r"butterfly|moth"),
    ("yarn|wool", r"scarf|sweater|cardigan|mittens?|blanket|socks?|shawl|hat"), ("fabric|cloth", r"dress|shirt|coat|curtains?|flag|sail|quilt"), ("grapes", r"juice|wine"),
    # "the bread, a round loaf ... She folds the dough over itself" (fırın, 268. tur): yoğrulurken ekmek daha yoktur
    ("bread|loaf|loaves|baguette|buns?|pies?|cakes?|pizza|pastry|cookies?|simit|pretzel", r"dough|batter"), ("vase|pot|jug|bowl|cup|jar|pitcher|figurine|plate|lamp", r"(?:lump|ball|slab|block)\s+of\s+(?:wet\s+|raw\s+|gray\s+|red\s+)?clay"))]


def nesne_ayir(sahneler: list[str]) -> tuple[list[str], list[str]]:
    """(ana nesnenin cümlesi çıkarılmış sahneler, her sahnedeki ana nesnenin tarifi ya da ""). Nesnenin yerini aldığı şeyi gösteren sahnede nesne yoktur."""
    metinler, tarifler = _isaret_ayir(NESNE, sahneler)
    for i, (metin, tarif) in enumerate(zip(metinler, tarifler)):
        ad, isi = tarif.split(",")[0], " ".join(olaylar(metin)) if tarif else ""
        # "with the egg zipped inside his windbreaker ... the egg bulging against the zipper" (kanyon, 268. tur): giysinin içindeki eşya görünmez, görseli verilirse karede ikinci bir yumurta durur
        gizli = ad and re.search(rf"\b(?:the|his|her)\s+{re.escape(ad.split()[-1])}\s+(?:\w+ly\s+)?(?:zipped|buttoned|hidden|stuffed|tucked(?:\s+away)?|safe|warm|snug|bulging)\s+(?:up\s+)?(?:inside|under|beneath|into|against)\s+(?:his|her|the)\s+"
                                 r"(?:[\w-]+\s+){0,2}?(?:jacket|coat|windbreaker|shirt|sweater|hoodie|parka|vest|robe|tunic|kaftan|cloak|zipper|buttons)\b", isi, re.I)
        if gizli or ad and any(neden.search(ad) and ne.search(isi) and not neden.search(isi) for neden, ne in _DONUSUR):
            tarifler[i] = ""
    return metinler, tarifler


# "With a long silver-streaked black braid" iki yandan sarkan iki örgü çizdirdi, "hair in one single long braid" bir örgü
_ORGU = re.compile(r"\b(?P<on>with|has|and|,)\s+an?\s+(?P<sifat>(?:(?!(?:and|with|of|single|one)\b)[\w-]+,?\s+){0,4})(?P<ad>braid|plait)\b(?!\s+of\b)|"
                   r"\bhair\s+(?P<bag>(?:[\w-]+\s+){0,2}in(?:to)?)\s+an?\s+(?!single\b)(?P<sifat2>(?:(?!(?:and|with|of|single|one)\b)[\w-]+\s+){0,3})(?P<ad2>braid|plait)\b", re.I)
_ORGU_SIFATI = re.compile(r"(?:very\s+)?(?:long|short|thick|thin|loose|tight|neat|messy|heavy|simple|high|low|fat|slim|intricate|french|fishtail|side|waist|[\w]+-length)$", re.I)


# "With a long black ponytail" üç tohumda da saçı iki yandan sarkan iki tutama böldü, "hair pulled back into a high ponytail" tek at kuyruğu verdi (28 Aralık)
_AT_KUYRUGU = re.compile(r"\b(?P<on>with|has|and|,)\s+an?\s+(?P<sifat>(?:(?!(?:and|with|of|single|one)\b)[\w-]+,?\s+){0,4})ponytail\b|"
                         r"\bhair\s+(?:(?:tied|pulled|drawn|gathered|swept|worn|combed)\s+(?:back\s+|up\s+)?)?in(?:to)?\s+an?\s+(?P<sifat2>(?:(?!(?:and|with|of)\b)[\w-]+\s+){0,3})ponytail\b", re.I)
_KUYRUK_SIFATI = re.compile(r"(?:short|thick|thin|loose|tight|neat|messy|heavy|simple|high|low|slim|side|sleek|single|small|bouncy)$", re.I)


def _at_kuyrugu(metin: str) -> str:
    def yaz(m: re.Match) -> str:
        sozler = (m["sifat"] or m["sifat2"] or "").replace(",", " ").split()
        kuyruk = [x for x in sozler if m["sifat2"] is not None or _KUYRUK_SIFATI.match(x)]
        if re.search(r"\b(?:girl|wom[ae]n|she|her|female)\b", metin[:m.start()], re.I) and not {"high", "low", "side"} & {x.lower() for x in kuyruk}:
            kuyruk.append("high")
        sac = " ".join([m["on"], *[x for x in sozler if x not in kuyruk], "hair"]) if m["on"] else "hair"
        return f"{sac} pulled back into a {' '.join([*kuyruk, 'ponytail'])}"

    return _AT_KUYRUGU.sub(yaz, metin)


def tek_orgu(metin: str) -> str:
    """Tek örgünün ya da at kuyruğunun sayısını ve saç rengini ayrı ayrı söyleyen metin."""
    def yaz(m: re.Match) -> str:
        sozler = (m["sifat"] or m["sifat2"] or "").replace(",", " ").split()
        orgu = [x for x in sozler if _ORGU_SIFATI.match(x)]
        if m["ad2"]:
            return f"hair {m['bag']} one single {' '.join([*sozler, m['ad2']])}"
        return f"{m['on']} {' '.join([x for x in sozler if x not in orgu] + ['hair in one single', *orgu, m['ad']])}"

    return _at_kuyrugu(_ORGU.sub(yaz, metin))


# Çiftçi şapkasını havaya atarken başında ikinci bir şapka kaldı (28 Aralık): tarif onu her sahnede giydiriyordu.
_BASLIK_ADI = r"(?:hat|cap|beret|beanie|helmet|bonnet|turban|crown|headscarf|fez|fedora|skullcap|kalpak|bandana)"
_MONT_ADI = r"(?:coat|overcoat|raincoat|jacket|parka|cloak|cape|scarf|shawl|cardigan|blazer)"
_AYAK_GIYSI = r"(?:shoes|boots|sandals|slippers|sneakers|heels|loafers|moccasins|clogs|trainers)"
# "He pulls down his mask and takes a deep breath", "She takes off her glasses and rubs her eyes" (uydurma filmler, 1 Ocak): maske, gözlük ve eldiven tarifte kalıyor, yüzü yine örtülü çiziliyordu
_YUZDE_ADI = r"(?:mask|goggles|sunglasses|glasses|spectacles|blindfold)"
_ELDIVEN_ADI = r"(?:gloves|mittens|gauntlets)"
_YANINDAKI = (r"(?:beside|next\s+to|near|under|on|in|at|between|by)\s+(?:him\b|her(?=[,.;]|$)|it(?=[,.;]|$)|(?:(?:his|her|its|the|an?)\s+)(?:(?!(?:head|hair|forehead|ears?|brows?|eyes?)\b)[\w-]+\s+){0,2}?"
              r"(?:paws?|feet|foot|side|lap|knees?|thighs?|hands?|arms?|elbow|legs?|chest|pillow|floor|ground|bench|table|desk|chair|seat|bed|grass|sand|snow|counter|shelf|hook|peg|step|stone|rock|blanket)\b)")
_ELDE_BASLIK = (
    r"(?:wring(?:s|ing)?(?:\s+(?:out|(?:(?:the|cold|dirty|sea|rain|salt)\s+){0,2}?\w+\s+(?:out\s+of|from)))?|fan(?:s|ning)?\s+(?:himself|herself|(?:his|her|the)\s+(?:[\w-]+\s+){0,2}?[\w-]+)\s+with|"
    r"(?:catch(?:es|ing)?|collect(?:s|ing)?|gather(?:s|ing)?|carr(?:ies|ying)|hid(?:es|ing)|scoop(?:s|ing)?|drop(?:s|ping)?|toss(?:es|ing)?|pour(?:s|ing)?|put(?:s|ting)?)\s+"
    r"(?:(?!(?:on|onto|in|into|inside|feathers?|flowers?|rose|daisy|pin|badge|pencil|sprig)\b)[\w'’-]+\s+){1,5}?(?:in|into|inside)|"
    r"(?:kitten|mouse|puppy|chick|bird|duckling|hedgehog|rabbit|frog|hamster|squirrel)\s+(?:sleeps|sits|curls\s+up|naps|hides|rides|peeks\s+out)\s+(?:in|inside|of)|"
    r"(?:shak(?:es|ing)|beat(?:s|ing)?|slap(?:s|ping)?|knock(?:s|ing)?)\s+(?:the\s+)?(?:\w+\s+)?(?:snow|dust|rain|water|sand|flour|ash|mud|leaves)\s+(?:off|from|out\s+of)|"
    r"(?:drink(?:s|ing)?|sip(?:s|ping)?|eat(?:s|ing)?|(?:pour(?:s|ing)?|pull(?:s|ing)?|tak(?:es|ing)|draw(?:s|ing)?)\s+(?!down\b|off\b|from\b|out\b)[\w'’-]+)\s+(?:(?!(?:off|from|out|down)\b)[\w'’-]+\s+){0,4}?(?:from|out\s+of)|"
    r"(?:crumpl(?:es|ing)|squeez(?:es|ing)|knead(?:s|ing)?|fold(?:s|ing)?|mend(?:s|ing)?|sew(?:s|ing)?|wash(?:es|ing)?|empt(?:ies|ying)|fill(?:s|ing)?))")
_CIKARIR = re.compile("|".join((
    rf"\b(?:tak(?:es?|ing)|pull(?:s|ing)?|tear(?:s|ing)?|whip(?:s|ping)?|shrug(?:s|ging)?|slip(?:s|ping)?|peel(?:s|ing)?|strip(?:s|ping)?|lift(?:s|ing)?|kick(?:s|ing)?)\s+off\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?"
    rf"(?P<g1>{_BASLIK_ADI}|{_MONT_ADI}|{_AYAK_GIYSI})\b",
    rf"\b(?:tak(?:es?|ing)|pull(?:s|ing)?|lift(?:s|ing)?|remov(?:es?|ing)|tear(?:s|ing)?|rip(?:s|ping)?|blow(?:s|ing)?|snatch(?:es|ing)?|knock(?:s|ing)?|whip(?:s|ping)?|kick(?:s|ing)?)\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?"
    rf"(?P<g2>{_BASLIK_ADI}|{_MONT_ADI}|{_AYAK_GIYSI})\s+(?:off|from\s+(?:his|her|its)\s+(?:head|hair|shoulders|feet))\b",
    rf"\b(?:remov(?:es?|ing)|los(?:es?|ing)|(?:shrugs?|slips?|steps?|climbs?|wriggles?)\s+out\s+of)\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?"
    rf"(?P<g3>{_BASLIK_ADI}|{_MONT_ADI}|{_AYAK_GIYSI})\b",
    rf"\b(?:tak(?:es?|ing)|pull(?:s|ing)?|tear(?:s|ing)?|rip(?:s|ping)?|slip(?:s|ping)?|peel(?:s|ing)?|strip(?:s|ping)?|lift(?:s|ing)?|yank(?:s|ing)?|snap(?:s|ping)?)\s+off\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?"
    rf"(?P<g18>{_YUZDE_ADI}|{_ELDIVEN_ADI})\b",
    rf"\b(?:tak(?:es?|ing)|pull(?:s|ing)?|lift(?:s|ing)?|tear(?:s|ing)?|rip(?:s|ping)?|slip(?:s|ping)?|peel(?:s|ing)?|tug(?:s|ging)?|yank(?:s|ing)?)\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?"
    rf"(?P<g19>{_YUZDE_ADI}|{_ELDIVEN_ADI})\s+(?:off|from\s+(?:his|her|its)\s+(?:face|eyes|nose|hands))\b",
    rf"\bremov(?:es?|ing)\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?(?P<g20>{_YUZDE_ADI}|{_ELDIVEN_ADI})\b",
    r"\b(?:(?:pull|tug|yank)(?:s|ing)?\s+down|slid(?:es|ing)\s+down|lower(?:s|ing)?|lift(?:s|ing)?|flip(?:s|ping)?\s+up|push(?:es|ing)?\s+up)\s+(?:his|her)\s+(?:[\w-]+\s+){0,3}?(?P<g21>mask)\b(?!\s+(?:on|over|onto|back|into)\b)",
    r"\b(?:(?:pull|tug|yank)(?:s|ing)?|slid(?:es|ing))\s+(?:his|her)\s+(?:[\w-]+\s+){0,3}?(?P<g22>mask)\s+down\b(?!\s+over\b)",
    # "She walks away barefoot, her shoes in her hand" (1 Ocak): ayakkabısı hem elinde hem ayağındaydı
    rf"\b(?:his|her)\s+(?:[\w-]+\s+){{0,3}}?(?P<g16>{_AYAK_GIYSI})\s+(?:(?:held|hanging|dangling|swinging|tied\s+together)\s+)?(?:in|from|over)\s+(?:his|her|one)\s+(?:own\s+)?(?:\w+\s+)?(?:hands?|fingers|shoulder)\b",
    rf"\b(?:carr(?:ies|ying)|dangl(?:es|ing)|swing(?:s|ing))\s+(?:his|her)\s+(?:[\w-]+\s+){{0,3}}?(?P<g17>{_AYAK_GIYSI})\b",
    rf"\b(?:throw(?:s|ing)?|toss(?:es|ing)?|fling(?:s|ing)?|hurl(?:s|ing)?|wav(?:es?|ing)|drop(?:s|ping)?)\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?(?P<g4>{_BASLIK_ADI})\b(?!\s+(?:back\s+)?on\s+(?:his|her|its)\s+(?:own\s+)?head)",
    # "He wrings water out of his cap", "fans himself with his hat", "catches the raindrops in his hat" (1 Ocak): eldeki şapkanın bir eşi başında kalıyordu
    rf"\b(?:(?P<tut>hold(?:s|ing)?|clutch(?:es|ing)?|press(?:es|ing)?|twist(?:s|ing)?|grip(?:s|ping)?|crush(?:es|ing)?)|{_ELDE_BASLIK})\s+(?:his|her|its|the)\s+(?:own\s+)?(?:[\w-]+\s+){{0,4}}?(?P<g5>{_BASLIK_ADI})\b"
    r"(?(tut)\s+(?:in|between|against|over|to)\s+(?!place\b|(?:his|her|its|the|a|an)\s+(?:[\w-]+\s+){0,2}?(?:head|hair|ears?|wind|winds|gale|gust|storm|breeze|rain|snow|blizzard|spray)\b))",
    rf"\b(?:wrap(?:s|ping)?|drap(?:es?|ing)|put(?:s|ting)?|plac(?:es?|ing)|lay(?:s|ing)?|throw(?:s|ing)?|slip(?:s|ping)?|"
    rf"hang(?:s|ing)?|set(?:s|ting)?|t(?:ies?|ying)|spread(?:s|ing)?)\s+(?P<onun>his|her)\s+(?:own\s+)?(?:[\w-]+\s+){{0,4}}?(?P<g6>{_BASLIK_ADI}|{_MONT_ADI})\s+"
    r"(?:around|over|on|onto|about|across)\s+(?!(?P=onun)\s+(?:own\s+)?(?:head|shoulders?|neck|back|body|hair|arms?)\b)",
    rf"\b(?:hand(?:s|ing)?|giv(?:es?|ing)|offer(?:s|ing)?|lend(?:s|ing)?|pass(?:es|ing)?)\s+(?:(?:him|her|them|the\s+(?:[\w-]+\s+){{0,3}}?[\w-]+)\s+)?(?:his|her)\s+(?:own\s+)?(?:[\w-]+\s+){{0,4}}?(?P<g7>{_BASLIK_ADI}|{_MONT_ADI})\b",
    rf"\b(?:his|her|its|the(?:\s+[\w-]+['’]s)?)\s+(?:[\w-]+\s+){{0,4}}?(?P<g8>{_BASLIK_ADI})\s+(?:falls|flies|blows|tumbles|sails|spins|lands|rolls|drops)\s+"
    r"(?:off|away|from|to|into|onto|through|across|over|down)\b(?!\s+(?:(?:his|her|its|the|one)\s+)?(?:eyes?|forehead|brows?|ears?|face|nose)\b)",
    rf"\b(?:steal(?:s|ing)?|snatch(?:es|ing)?)\s+(?:his|her|its|the\s+(?:[\w-]+\s+){{0,3}}?[\w-]+['’]s)\s+(?:[\w-]+\s+){{0,3}}?(?P<g12>{_BASLIK_ADI})\b",
    rf"\b(?:wind|gust|gale|storm|breeze|wave|monkey|seagull|crow|magpie|goat)\s+(?:(?:suddenly|quickly|gently)\s+)?(?:blows|takes|grabs|carries|sweeps|whips|tears|rips|lifts|plucks|catches)\s+"
    rf"(?:his|her|its)\s+(?:[\w-]+\s+){{0,3}}?(?P<g13>{_BASLIK_ADI})\b",
    rf"\b(?:his|her|its|the(?:\s+[\w-]+['’]s)?)\s+(?:[\w-]+\s+){{0,4}}?(?P<g14>{_BASLIK_ADI})\s+(?:floats|drifts|bobs|sinks)\b",
    rf"\b(?:into|from|inside|beside|near|towards?)\s+(?:his|her|its)\s+(?:[\w-]+\s+){{0,3}}?(?P<g15>{_BASLIK_ADI})\s+{_YANINDAKI}",
    # "The cat sleeps ... with the cap beside her paws": kasket başında kaldı (29 Aralık)
    rf"(?:\bwith|,)\s+(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?(?P<g9>{_BASLIK_ADI})\s+(?:(?:lying|resting|placed|set|laid|left|still|held|crushed|clutched|crumpled|twisted|gripped|clasped|pressed|tucked|balanced)\s+)?{_YANINDAKI}",          # "his fez crushed in his hands" (Kapadokya, 257. tur)
    rf"\b(?:his|her|its|the)\s+(?:[\w-]+\s+){{0,4}}?(?P<g10>{_BASLIK_ADI})\s+(?:lies|rests|sits|hangs|waits)\s+(?:\w+ly\s+)?{_YANINDAKI}",
    # "He covers the sleeping girl with his coat", "wraps her in his cloak"; "covers his face with his scarf" kendi üstünde kalır
    rf"\b(?:cover|wrap|bundl|swaddl|shelter|shield)(?:e?s|p?ing)?\s+(?:him|her|them|the\s+(?:[\w-]+\s+){{0,3}}?[\w-]+)\s+(?:up\s+)?(?:with|in|under)\s+(?:his|her)\s+(?:own\s+)?(?:[\w-]+\s+){{0,4}}?(?P<g11>{_MONT_ADI})\b",
    # "covers its eyes with his bandana" (katırı uçurumdan geçiren adam, 266. tur): bandana hem katırın gözünde hem adamın başında kalıyordu
    rf"\b(?:cover|wrap|bind|blindfold|bandage|tie)(?:e?s|p?ing)?\s+(?:up\s+)?(?:its|the\s+(?:[\w-]+\s+){{0,3}}?[\w-]+['’]s)\s+(?:[\w-]+\s+){{0,2}}?[\w-]+\s+(?:up\s+)?(?:with|in|under)\s+(?:his|her)\s+(?:own\s+)?(?:[\w-]+\s+){{0,4}}?(?P<g23>{_BASLIK_ADI}|{_MONT_ADI})\b")), re.I)
ALTTAKI = "The {} is in {}."
# Önceki sahnede çıkardığı ya da verdiği giysi (otonom_ayni.giysi_hafizasi yazar): "The guard is without the coat."
ONSUZ = re.compile(rf"^The (?P<kim>[\w'-]+) is without the (?P<ad>{_BASLIK_ADI}|{_MONT_ADI}|{_AYAK_GIYSI}|{_YUZDE_ADI}|{_ELDIVEN_ADI})\.$", re.I)
# Onu alanın sonraki sahneleri; (şapka, mont)
GIYDI = ("The {giysi} is set on the {kim}'s head.", "The {giysi} is wrapped around the {kim}'s shoulders.")
GIYDIGI = re.compile(rf"^The (?P<giysi>(?:[\w'-]+ )*(?:{_BASLIK_ADI}|{_MONT_ADI})) is (?:set on|wrapped around) the (?P<kim>[\w'-]+)'s (?:head|shoulders)\.$", re.I)
_KOYAR = r"(?:an?|his|her|its|one)\s+(?:(?!(?:and|with|wearing|over|under|an?)\b)[\w'’-]+\s+){0,6}?"


def giysi_notu(metin: str) -> tuple[str, str]:
    """(otonom_ayni'nin yazdığı giysi cümleleri çıkmış metin, giysiyi kimin giydiğini söyleyen cümle ya da ""): giysi klibin eylemi değil, görünüşüdür."""
    cumleler = _cumleler(metin)
    return (" ".join(c for c in cumleler if not ONSUZ.match(c) and not GIYDIGI.match(c)) or metin,
            " ".join(c for c in cumleler if GIYDIGI.match(c)) if any(map(ONSUZ.match, cumleler)) else "")


def cikardigi(tarif: str, oteki: str, ozel: str) -> list[str]:
    """Kişinin bu sahnede üstünden çıkan şapkası ya da montu ("straw hat"in "hat"i). İki kişide de aynı addan varsa hangisi olduğu bilinmez."""
    from otonom_giyilen import duz_soz

    ozel = duz_soz(ozel, {_ad(x): x for x in (tarif, oteki) if x and _ad(x)})          # "She unbuttons her coat and lets it fall" -> "She takes off her coat"
    adlar = dict.fromkeys(x.lower() for m in _CIKARIR.finditer(ozel) for a, x in m.groupdict().items() if x and a not in ("onun", "tut"))
    # "The welder lowers her mask": kaynak maskesi inince yüz örtülür
    if "mask" in adlar and re.search(r"\bweld", f"{tarif} {ozel}", re.I) and not re.search(r"\b(?:lift|flip|push|tak|remov|tear|rip)\w*\s+(?:(?:up|off)\s+)?(?:his|her|the)\s+(?:[\w-]+\s+){0,3}?mask\b", ozel, re.I):
        del adlar["mask"]
    yok = {m["ad"].lower(): None for c in _cumleler(ozel) if (m := ONSUZ.match(c)) and m["kim"].lower() == _ad(tarif)}         # adıyla yazılır: ötekinin de ayakkabısı olabilir
    from otonom_ayni import _icine_alir

    # "He wraps his coat around the crow": palto üstünde kalır, karga içine sokulur (korkuluk, 1 Ocak)
    adlar = {x: None for x in adlar if x in yok or not (oteki and re.fullmatch(_MONT_ADI, x) and re.search(rf"\bwraps?\s+(?:his|her|the)\s+(?:[\w-]+\s+){{0,4}}?{x}\s+(?:around|over|about)\b", ozel, re.I)
                                                       and _icine_alir(ozel, x, _ad(oteki), {_ad(oteki): oteki}))}
    return [x for x in adlar | yok if re.search(rf"\b{x}\b", tarif, re.I) and (x in yok or not re.search(rf"\b{x}\b", oteki, re.I) or _cikaran(tarif, oteki, ozel, x))]


def _cikaran(tarif: str, oteki: str, ozel: str, ad: str) -> bool:
    """İkisinin de şapkası ya da ayakkabısı varken çıkaran tarifteki kişi mi: cümlenin öznesi adı ya da yalnız ona uyan zamirdir."""
    kadin, obur = bool(_DISIL.search(tarif)), bool(_DISIL.search(oteki))
    for c in _cumleler(ozel):
        for m in _CIKARIR.finditer(c):
            if ad in (x.lower() for x in m.groupdict().values() if x):
                # "The schoolgirl's yellow hat flies away" (1 Ocak): şapka adı yazılanındır
                if sahibi := re.search(rf"\bthe\s+({re.escape(_ad(tarif))}|{re.escape(_ad(oteki))})['’]s\s", m[0], re.I):
                    if sahibi[1].lower() == _ad(tarif).lower():
                        return True
                    continue
                ozne = re.findall(rf"\b(he|she|the\s+(?:{re.escape(_ad(tarif))}|{re.escape(_ad(oteki))}))\b(?!['’])", c[:m.start()], re.I)
                if ozne and (ozne[-1].lower().split()[-1] == _ad(tarif) or kadin != obur and ozne[-1].lower() == ("she" if kadin else "he")):
                    return True
    return False


def giysisiz(tarif: str, ad: str) -> str:
    """Tarifin giysi sıralamasından bir parçası çıkmış hâli: "wearing a straw hat, a blue shirt and boots" -> "wearing a blue shirt and boots"."""
    koyar = r"(?:a\s+pair\s+of\s+)?(?:(?!(?:and|with|wearing|over|under|an?|in|his|her)\b)[\w'’-]+\s+){0,5}?" if re.fullmatch(rf"{_AYAK_GIYSI}|{_YUZDE_ADI}|"
                                                            rf"{_ELDIVEN_ADI}", ad, re.I) and ad.lower() not in ("mask", "blindfold") else _KOYAR           # "white shoes": tanımlıksız
    parca = rf"{koyar}{ad}\b(?:\s+(?:buttoned|pulled|tied|with)\b[^,.;]*?(?=,|\.|;|\s+and\s))?"
    for eski, yeni in ((rf"\b(wearing|wears|dressed in|in|with)\s+{parca}(?:,\s*(?:and\s+)?|\s+(?:and|over(?!\s+(?:his|her|one)\b))\s+)", r"\1 "), (rf",?\s+(?:and\s+)?(?:wearing|dressed in|in)\s+{parca}(?=[,.;])", ""),
                       (rf",\s*(?:and\s+)?{parca}(?=[,.;]|\s+and\s)|\s+and\s+{parca}", ""),
                       (rf"\s+(?:above|behind|under|beneath)\s+(?:his\s+|her\s+)?{parca}", "")):          # "tired blue eyes above a white mask", "grey hair under a green cap"
        if (yeni_tarif := re.sub(eski, yeni, tarif, count=1, flags=re.I)) != tarif:
            return re.sub(r",?\s+(?:in|with)\s+(?=wearing\b)", ", ", yeni_tarif)          # "a tall figure in a beaked mask, wearing a long black coat"
    return tarif


# Yalnız "a yellow raincoat and red rubber boots" yazılan çocuğun montu düşünce tarifte bot kalıyordu: model altını uydurur, üstü çıplak da çizebilir. Montun altında
# üst giysi yoksa düz kazak, alt giysi yoksa düz pantolon yazılır. Yelek, askı, tulum ve önlük üst giysi sayılmaz: altı yine çıplak kalır.
_ALTINDA_GIYSI = re.compile(r"(?:coat|jacket|parka|blazer|cardigan|cloak|cape)$", re.I)
_UST_GIYSI = re.compile(r"\b(?:\w*shirt|tee|blouse|sweater|pullover|jumper|hoodie|turtleneck|tunic|jersey|polo|top|camisole|corset|(?!waist)\w*coat|jacket|parka|blazer|cardigan|\w*suit|uniform|"
                        r"dress|gown|\w*robes?|kimono|cassock|habit|armou?r|pa?yjamas|pajamas|caftan|kaftan|thobe|djellaba|toga|outfit|costume|scrubs|coveralls?|shirtless|bare-?chested)\b", re.I)
ALTINA_UST, ALTINA_ALT = "a plain grey long-sleeved sweater", "plain dark grey trousers"


def montsuz_tarif(tarif: str, ad: str, butun: str = "") -> str:
    """Tarifin montu (ad) çıkmış hâli; altında ne olduğu yazmayan insana düz kazak ve pantolon yazılır. butun: kişinin bütün tarifi, tarif onun bir cümlesiyse."""
    from otonom_denetci import _insan
    from otonom_netlik import _ALTI_VAR

    yeni = giysisiz(tarif, ad)
    if not _ALTINDA_GIYSI.search(ad) or _insan(butun or tarif) != 1:
        return yeni
    parca = re.compile(rf"(?P<once>\b(?:wearing|wears|dressed in|clad in|in|with)\s+(?:(?:only|just|nothing but)\s+)?|,\s*(?:and\s+)?|\s+and\s+|\s+over\s+){_KOYAR}{ad}\b"
                       r"(?:\s+(?:buttoned|pulled|tied|with)\b[^,.;]*?(?=,|\.|;|\s+and\s))?(?P<ustu>\s+over(?!\s+(?:his|her|one)\b))?", re.I)
    if not parca.search(tarif):
        return yeni
    kalan = parca.sub(" ", butun or tarif, count=1)
    ek = [x for x, var in ((ALTINA_UST, _UST_GIYSI), (ALTINA_ALT, _ALTI_VAR)) if not var.search(kalan)]
    if not ek:
        return yeni

    def yaz(m: re.Match) -> str:
        surer = bool(m["ustu"]) or re.match(r"\s+and\s", tarif[m.end():])
        return re.sub(r"(?:only|just|nothing but)\s+$", "", m["once"]) + (", " if surer else " and ").join(ek) + (" and" if m["ustu"] else "")
    return parca.sub(yaz, tarif, count=1)


# "The guard has taken off the long navy coat and wears only ..." paltoyu ceket yaptı: adı geçen giysi çiziliyor. Yalnız altındakiler yazılınca aynı tohumda
# gömlekli, yüzü, duruşu ve yeri aynı adam çıktı (30 Aralık).
MONTSUZ = ("Dress the {kim} in {kalan}.{kol} Everything else stays exactly the same: the same {kim} with the same face, hair and body, the same pose, the same place, "
           "the same light, the same camera angle.")
_KOLLU = re.compile(r"\b(?:shirt|blouse|sweater|pullover|jumper|hoodie|sweatshirt|turtleneck|tunic)$", re.I)


def montunu_al(tarif: str, oteki: str, ozel: str) -> str:
    """Tarifin bu sahnede üstünden çıkan montu düşmüş hâli."""
    for ad in cikardigi(tarif, oteki, ozel) if tarif else []:
        if _ALTINDA_GIYSI.search(ad) and (yeni := montsuz_tarif(tarif, ad)) != tarif and _giydikleri(yeni, False):
            tarif = yeni
    return tarif


def montsuz_prompt(tarif: str, montsuz: str) -> str:
    """Montlu görselden aynı kişiyi montsuz çizdiren düzeltme."""
    kalan = [x for x in _giydikleri(montsuz, False, True) if not re.search(rf"\b{_BASLIK_ADI}$", x, re.I)]
    kollu = next((re.sub(r"^an?\s+", "", x) for x in kalan if _KOLLU.search(x)), "")
    return MONTSUZ.format(kim=_ad(tarif), kalan=_sirala(kalan), kol=f" Both arms are in {kollu} sleeves." if kollu else "")


def cikan_baslik(tarif: str, oteki: str, ozel: str) -> str:
    """Kişinin bu sahnede başından çıkan şapkanın adı; yoksa boş."""
    return next((x for x in cikardigi(tarif, oteki, ozel) if re.fullmatch(_BASLIK_ADI, x, re.I)), "") if tarif else ""


def giysi_sozu(tarif: str, ad: str) -> str:
    """Giysinin tarifteki adı, en yakın iki niteliğiyle: "a long navy coat" -> "long navy coat"."""
    m = re.search(rf"\b((?:(?!(?:an?|the|his|her|its|and|with|in|over|under|wearing|wears|of|one|single|long,)\b)[\w'’-]+\s+){{0,3}}){ad}\b", tarif, re.I)
    return f"{m[1] if m else ''}{ad}".strip()


_AYNI_YER = {"bas": r"(?:hats?|caps?|berets?|beanies?|helmets?|bonnets?|turbans?|crowns?|tiaras?)", "ayak": r"(?:shoes|boots|sandals|slippers|sneakers|heels|loafers|moccasins|clogs|trainers|skates|flippers)"}


_KILIK = r"(?:suit|tuxedo|dress|gown|uniform|costume|kimono|armou?r|jumpsuit|spacesuit|wetsuit|outfit|robes?)"
_KILIK_GIYER = re.compile(rf"\b(?:(?:tr(?:y|ies)|puts?|slips?|pulls?)\s+on|(?:changes?|slips?|steps?)\s+into|(?:is\s+)?(?:dressed|standing|dancing|walking)\s+in|(?:is\s+)?wear(?:s|ing)|"
                          rf"(?:walks?|steps?|comes?|stands?|twirls?|spins?|dances?|poses?|appears?|returns?|runs?|sits?|kneels?|smiles?)\b[^.,;]{{0,45}}?\bin)\s+"
                          rf"(?P<hangi>the|his|her)\s+(?P<ne>(?:(?!(?:and|of|with|in|on)\b)[\w'’-]+\s+){{0,3}}?{_KILIK})\b(?!\s+(?:shop|store|rehearsal|pocket|sleeve|jacket|trousers|case|bag|rack)\b)", re.I)


def yeni_kilik(tarif: str, oteki: str, ozel: str) -> str:
    """Bu sahnede başka takım ya da elbise giyenin tarifi: "The soldier tries on the suit" yazan sahnede askerin tarifinde "a green army uniform" kalıyordu (uydurma film, 1 Ocak),
    üniforma ile takım üst üste isteniyor, denetçi de üniformayı arıyordu. Tarifindeki giysisiyse ("in his green uniform") değişmez."""
    from otonom_denetci import _insan

    ad, c = _ad(tarif), re.search(r"\bwearing\s+[^.]*", tarif)
    if not ad or not c or _insan(tarif) != 1:
        return tarif
    for m in _KILIK_GIYER.finditer(ozel):
        once = ozel[max(ozel.rfind(x, 0, m.start()) for x in (".", "!", "?")) + 1:m.start()]
        kim = re.findall(rf"\b(?:he|she|{re.escape(ad)}|{re.escape(_ad(oteki)) if oteki else 'he'})\b", once, re.I)
        ben, obur = ("she", "he") if _DISIL.search(tarif) else ("he", "she"), ("she", "he") if _DISIL.search(oteki) else ("he", "she")
        if not kim or not (kim[-1].lower() == ad or kim[-1].lower() == ben[0] and not (oteki and obur[0] == ben[0])):
            continue
        ne = m["ne"].split()[-1].lower()
        if re.search(rf"\b{re.escape(ne.rstrip('s'))}s?\b", c[0], re.I):
            continue
        ayak = re.match(rf"wearing\s+((?:(?!(?:and|an?)\b)[\w'’-]+\s+){{0,4}}?{_AYNI_YER['ayak']})\b", c[0], re.I)
        return f"{tarif[:c.start()]}wearing {ayak[1] + ' and ' if ayak else ''}the {m['ne']}{tarif[c.end():]}"
    return tarif


def yenisini_giyer(tarif: str, oteki: str, ozel: str) -> str:
    """Tarifin başına ya da ayağına bu sahnede başkası giyilen eskisi düşmüş hâli. "She tries on the red dancing shoes" yazan sahnede müşterinin tarifinde "plain black leather boots", kask
    takan bekçinin tarifinde "a red cap" kalıyordu (uydurma film, 1 Ocak): iki ayakkabı da, iki şapka da isteniyordu. "Puts on her shoes" kendi ayakkabısıdır."""
    tarif = yeni_kilik(tarif, oteki, ozel) if tarif else tarif
    if tarif and (m := re.search(r"(?:^|[.!?,]\s+|\b(?:and|then)\s+)((?:they|he|she|the\s+(?:[\w-]+\s+){0,2}?[\w-]+))\s+(?:\w+\s+){0,4}?barefoot\b", ozel, re.I)):
        kim, kiz = m[1].split()[-1].lower(), bool(_DISIL.search(tarif))             # "They dance barefoot in the mud": tarifteki çizme bu sahnede yok
        if (kim == "they" or kim == _ad(tarif) or kim == ("she" if kiz else "he") and not (oteki and bool(_DISIL.search(oteki)) is kiz)) and "barefoot" not in tarif.lower():
            for eski in dict.fromkeys(x[0] for x in re.finditer(rf"\b{_AYNI_YER['ayak']}\b", tarif, re.I)):
                tarif = giysisiz(tarif, eski)
            tarif = re.sub(r"\bwearing\b", "barefoot, wearing", tarif, count=1)
    if not tarif or not re.search(rf"\b{_AYNI_YER['bas']}\b|\b{_AYNI_YER['ayak']}\b", ozel, re.I):
        return tarif
    from otonom_giyilen import giyim

    ad = _ad(tarif)
    for g in giyim(ozel, {_ad(x): x for x in (tarif, oteki) if x and _ad(x)}):
        if not g.giydi or ad not in g.kimler or not re.fullmatch(_AYNI_YER.get(g.yer, "(?!)"), g.ne, re.I):
            continue
        if g.yer == "ayak":
            tarif = re.sub(r"\bbarefoot,?\s+(?=wearing\b)|,\s+barefoot(?=[,.])", "", tarif, flags=re.I)
        for eski in dict.fromkeys(x[0] for x in re.finditer(rf"\b{_AYNI_YER[g.yer]}\b", tarif, re.I)):
            soz = giysi_sozu(tarif, eski)
            yeni_mi = eski.lower().rstrip("s") != g.ne.rstrip("s") or g.nasil and not re.search(rf"\b{re.escape(g.nasil.split()[0])}\b", soz, re.I) or (
                soz.startswith("plain ") and re.search(rf"\bthe\s+(?:[\w-]+\s+){{0,3}}?{re.escape(g.ne)}\b", ozel, re.I))
            if yeni_mi:
                tarif = giysisiz(tarif, eski)
    return tarif


def cikani_yaz(bas: str, ozel: str, ikinci: str = "") -> tuple[str, str, str]:
    """(kahraman, olay, ikinci kişi): şapkasını ya da montunu çıkaranın tarifinden o giysi düşer, üstünde kalan yazılır. "He throws his straw hat into the air"
    iki şapka çizdirmişti; aynı tohumda şapka tarifte yazılmayıp "His head is bare." denince yalnız havadaki kaldı."""
    ortak = _cumleler(bas)
    dunya = _dunya(ortak)
    kendi = " ".join(c for c in ortak if c not in dunya)
    if (yeni := yenisini_giyer(kendi, ikinci, ozel)) != kendi:
        ortak, kendi = [*_cumleler(yeni), *(c for c in ortak if c in dunya)], yeni
        bas = " ".join(ortak)
    ikinci = yenisini_giyer(ikinci, kendi, ozel)
    ek, olaylari = [], _cumleler(ozel)
    for kim, oteki in ((kendi, ikinci), (ikinci, kendi)):
        for ad in cikardigi(kim, oteki, ozel) if kim else []:
            onceki = " ".join([*ortak, "|", ikinci])
            if kim is kendi:
                ortak = [c if c in dunya else montsuz_tarif(c, ad, " ".join(c for c in ortak if c not in dunya)) for c in ortak]
            else:
                ikinci = montsuz_tarif(ikinci, ad)
            if " ".join([*ortak, "|", ikinci]) != onceki:
                # Tarifinden düşünce rengi de düşüyordu: "takes off her raincoat" yazan çocuğun elindeki sarı yağmurluk siyah çizildi (30 Aralık); atkı ve şapka da öyle (1 Ocak)
                soz = giysi_sozu(kim, ad)
                anilan = rf"\b(his|her|the)\s+{ad}\b(?!\s+(?:rack|hook|stand|hanger|peg|check|tree|room|rail|pocket|button|sleeve|collar)s?\b)"
                olaylari = [c if ONSUZ.match(c) or re.search(rf"\b{ad}\b", oteki, re.I) else re.sub(anilan, rf"\1 {soz}", c, flags=re.I)
                            for c in olaylari]
            if re.fullmatch(_BASLIK_ADI, ad, re.I):
                ek.append(f"The head of the {_ad(kim)} is bare.")
            elif re.fullmatch(_YUZDE_ADI, ad, re.I):
                ek.append(f"The whole face of the {_ad(kim)} is uncovered, {'eyes' if ad.lower() not in ('mask', 'masks') else 'nose, mouth'} and cheeks in plain sight.")
            elif re.fullmatch(_ELDIVEN_ADI, ad, re.I):
                ek.append(f"Both hands of the {_ad(kim)} are bare.")
            elif re.fullmatch(_AYAK_GIYSI, ad, re.I):
                if kim is kendi:
                    ortak = [c if c in dunya else re.sub(r"(?<!barefoot, )\bwearing\b", "barefoot, wearing", c, count=1) for c in ortak]
                else:
                    ikinci = re.sub(r"(?<!barefoot, )\bwearing\b", "barefoot, wearing", ikinci, count=1)
                if re.search(r"\b(?:full-body|wide|long) shot\b", ozel, re.I):          # yakın çekimde ayak kadrajda değildir
                    ek.append(f"Both feet of the {_ad(kim)} are bare.")
            elif " ".join([*ortak, "|", ikinci]) != onceki and _ALTINDA_GIYSI.search(ad):
                altta = _giydikleri(" ".join(c for c in ortak if c not in dunya) if kim is kendi else ikinci, False)
                ek += [ALTTAKI.format(_ad(kim), _sirala(altta))] if altta else []
    sira = next((i for i, c in enumerate(olaylari) if _CIKARIR.search(c) or ONSUZ.match(c)), len(olaylari) - 1)
    if not ek and not any(map(ONSUZ.match, olaylari)):
        return " ".join(ortak) if " ".join(ortak) != " ".join(_cumleler(bas)) else bas, ozel if olaylari == _cumleler(ozel) else " ".join(olaylari), ikinci
    return " ".join(ortak), " ".join(c for c in [*olaylari[:sira + 1], *ek, *olaylari[sira + 1:]] if not ONSUZ.match(c)), ikinci


# "In her thirties" yazan postacı ellisinde, "in her forties" yazan saatçi altmışına yakın çizildi. Söz dururken yanına yazılan "smooth firm skin" az
# değiştirdi, yaş sayıyla söylenince ikisi de yaşında çıktı (28 Aralık). Kırklarındakini aynı söz yirmi sekizinde gösterdi, ona yalnız sayı yazılır;
# "young" yirminin altına indiriyor. Ten sözü otuzlarındaki erkeği yirmi ikisinde gösterdi: yalnız kadına yazılır. Yüzü
# yıpranmış ya da saçı ağarmış yazan kahramana dokunulmaz. "A village doctor in her forties" kadın olduğunu yalnız "her" ile söylüyordu, o söz çıkınca
# doktor ana görselde erkek çizildi, sonraki sahnede kadın oldu (28 Aralık): adı cinsini söylemeyenin yanına "a woman" yazılır.
# Erkek (29 Aralık, dört kahraman, ikişer tohum): "in his forties" taksiciyi ve sihirbazı altmışına yakın ve kır sakallı, "in his thirties" ip cambazını ellisinde
# çizdi; denetçi de "elliden yaşlı" deyip baştan çizdirir. Yalnız sayı yazılınca otuzlarındaki yaşında çıktı; "of 46" kırklarındakini otuz sekizinde, "of 50" kırk üçünde gösterdi: ona dört
# fazlası yazılır. "Young" yazan erkek olduğu gibi kalır.
_ORTA_YAS = re.compile(r"\bin (?P<kim>her|his) (?:(?P<ne>early|mid|late)[- ])?(?P<on>thirties|forties|30s|40s)\b(?=[,.]|\s+(?!and\b)|$)", re.I)
_YIPRANMIS = re.compile(r"\b(?:wrinkl\w*|weather(?:ed|[- ]?(?:worn|beaten))|leathery|craggy|haggard|gaunt|rugged|tired|sunken|elderly|(?:gr[ae]y|white|silver|pepper)[- ](?:hair|beard)\w*|"
                        r"(?:lined|aged|rough|cracked) (?:[\w-]+ ){0,2}(?:face|skin|forehead|cheeks))\b", re.I)


_KADIN_ADI = r"(?:\w*wom[ae]n|girl|lady|\w*mother|sister|daughter|wife|widow|queen|princess|duchess|actress|waitress|nun|heroine|female)"
_ERKEK_ADI = r"(?:(?!(?:\w*wo|hu|ger|ro|sha|talis|otto)m[ae]n)\w*m[ae]n|boy|\w*father|brother|son|husband|widower|king|prince|monk|male)"
# "In her thirties" kadını, "his" erkeği söyler; "human", "German", "shaman" söylemez
_CINSI_YAZILI = re.compile(rf"\b(?:{_KADIN_ADI}|(?!(?:hu|ger|ro|sha|talis|otto)m[ae]n)\w*m[ae]n|boy|\w*father|brother|son|husband|widower|king|prince|monk|male|"
                           r"his|her|he|she|him)\b", re.I)


# Görünüm yalnız sonda yazılınca uzun tarif ağır basıyor: gölge oyunu ve minyatür düz çizgi filme döndü. Adı başa yazılınca ikisi de tuttu (28 Aralık,
# aynı tohum). "Doğadaki gibi" sözü çizimi gerçeğe çekiyordu. Yalnız botun "Animated ..." diye başlayan görünümlerinde; öncekiler olduğu gibi kalır.
_CIZIM_ADI = re.compile(r"Animated ([^,.]+?)(?: look)?(?=[,.])")
ANATOMI_CIZIM = "Every character has the correct number of limbs, each growing from the body."


def cizim_dili(metin: str, son: str) -> str:
    m = _CIZIM_ADI.match((_cumleler(son) or [""])[-1])
    return f"{m[1][:1].upper()}{m[1][1:]}. {metin.replace(ANATOMI, ANATOMI_CIZIM)}" if m else metin


def postlu(metin: str, insan: bool) -> str:
    """İnsan olmayan kahramanın kimlik cümlesine postunu ve tüyünü ekler. Her kahramana ortak yazılınca "hair, fur or feathers" sözü sihirbazın portresinde
    başına tüy, yeninin ucuna kürk çizdirdi, o portre de bütün yana dönük sahnelere referanstır (28 Aralık)."""
    return metin if insan else re.sub(r"\b(body(?: proportions)?, clothes) and hair\b", r"\1, hair, fur or feathers", metin)


# "A newspaper boy of eleven" iki tohumda da yirmi beşinde adam, "a boy of twelve" on altısında çizildi. "A child of eleven" ikisinde de yaşında çıktı; "an
# eleven-year-old child, a newspaper boy" biraz büyük, "a small child ... with a round childish face" dokuzunda gösterdi. Yedi yaşına dek zaten yaşında çiziliyor.
_COCUK_YASI = re.compile(r"\b(an?\s+(?:[\w'’-]+\s+){0,3}?(?:boy|girl))\s+of\s+(eight|nine|ten|eleven|twelve|thirteen|[89]|1[0-3])\b(?!\s+(?:or|to)\b)", re.I)


_COCUK = re.compile(r"\b(?:boy|girl|child|kid)\s+of\s+(?:three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|[3-9]|1[0-3])\b|"
                    r"\b(?:three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|[3-9]|1[0-3])[- ]years?[- ]old\s+(?:[\w-]+\s+){0,3}?(?:boy|girl|child|kid)\b", re.I)


def cocuk_mu(tarif: str) -> bool:
    """Kahraman yaşı yazılı, on üçünü geçmemiş bir çocuk mu? "A man with a boy of ten" değildir."""
    # "the Yusuf, an 8-year-old boy with ...", "the grandson, a boy of seven ...": bot yandakini adıyla yazar, ne olduğu virgülden sonradır
    tarif = re.sub(r"^the\s+(?:[\w'’-]+\s+){0,2}[\w'’-]+,\s+(?=an?\s|\d|\w+[- ]years?\b)", "", tarif, flags=re.I)
    return bool(re.search(r"\b(?:boy|girl|child|kid)\b", _ad_obegi(tarif), re.I) and _COCUK.search((_cumleler(tarif) or [""])[0]))


def yas_sayisi(metin: str) -> str:
    """Otuzlu ve kırklı yaşlardaki kadının ve erkeğin, sekiz-on üç yaşındaki çocuğun yaşı modelin tutturduğu yazımla: "in her thirties, tall" -> "of 32 with smooth firm
    skin, tall". Yalnız çizilen metinde: soruları ve ölçeği çıkaran kod kahramanı kendi tarifinden okur."""
    metin = _COCUK_YASI.sub(r"\1, a child of \2", metin)

    def yaz(c: str) -> str:
        m = _ORTA_YAS.search(c)
        if not m or _YIPRANMIS.search(c):
            return c
        erkek, once = m["kim"].lower() == "his", c[:m.start()]
        if erkek and re.search(r"\byoung\b", once, re.I):
            return c
        otuz = m["on"].lower() in ("thirties", "30s")
        yas = {"early": 1, "mid": 5, "late": 7}.get((m["ne"] or "").lower(), (4 if erkek else 2) if otuz else 6) + (30 if otuz else 44 if erkek else 40)
        on = once if re.search(rf"\b{_ERKEK_ADI if erkek else _KADIN_ADI}\b", once, re.I) else f"{once.rstrip()}, a {'man' if erkek else 'woman'} "
        ten = otuz and not erkek
        return f"{on}of {yas}{' with smooth firm skin' if ten else ''}{re.sub(r'^ with ', ', ', c[m.end():]) if ten else c[m.end():]}"

    return re.sub(r"[^.!?]+", lambda m: yaz(m[0]), metin) if _ORTA_YAS.search(metin) else metin


# Model tabelaya anlamsız harf çiziyor: kuryenin sokağında "PAIHIKEN", taksicininkinde her tabela. Yazacağı söz verilince üç tabeladan biri yine bozuk çıktı
# ("HOTTE", "MARKIET"). Ne resmi olacağı söylenince haç iki tohumda temiz çıktı; "neon signs in the shapes of ..." yan tabelalarda harf bıraktı, "sign" sözü de
# çıkınca caddede okunmaya çalışılan yazı kalmadı (28 Aralık).
_RESIM = r"pharmacy|drugstore|chemist|apothecary|hospital|clinic|first[- ]aid:a cross|bakery|baker|bread:a loaf of bread|caf[eé]|coffee|tea:a steaming cup|" \
         r"noodle|ramen|soup|restaurant|diner|kebab:a steaming bowl|bar|pub|tavern|inn|beer:a beer mug|barber|hairdresser:a pair of scissors|tailor:a needle and thread|" \
         r"book|bookshop|bookstore:an open book|fish|fishmonger:a fish|flower|florist:a flower|jewell?er|jewell?ery:a diamond|shoe|shoemaker|cobbler:a shoe|toy:a teddy bear|pet:a paw print|" \
         r"ice[- ]cream:an ice cream cone|pizza|pizzeria:a slice of pizza|hotel|motel|hostel:a crescent moon|optician:a pair of glasses|clock|watchmaker:a clock face|" \
         r"music|record:a musical note|gas|petrol|fuel:a fuel pump"
_TABELA_RESMI = [(re.compile(rf"(?:{a})(?:['’]?s)?", re.I), r) for a, r in re.findall(r"([^:]+):([^|]+)\|?", _RESIM)]
_BELLI_TABELA = r"(?!\s+(?:of|that|which|with|in the shapes?|shaped|reading|saying|showing|reads|says|shows|marked|painted with|bearing)\b)"
_DUKKAN_TABELASI = re.compile(rf"\b(an?\s+(?:[\w-]+\s+){{0,4}}?)((?:ice[- ]|first[- ])?[\w'’é]+)(\s+(?:shop\s+|store\s+|house\s+)?sign(?:board)?)\b{_BELLI_TABELA}", re.I)
# Bozuk harfler boyalı tabelada, yön levhasında ve afişte de çıktı; resimli ve boş yazım üç tohumda da temiz.
_YAZILI = r"(?![^,.;]*\b(?:show|depict|advertis|read|say|writ|letter|portrait|picture|photo|draw|blank)\w*)"
_BOYALI_TABELALAR = re.compile(rf"(?<!neon )\b((?:shop|store)\s+signs)\b{_BELLI_TABELA}{_YAZILI}", re.I)
_YON_LEVHASI = re.compile(rf"\b(an?\s+(?:[\w-]+\s+){{0,3}}?signpost)\b{_BELLI_TABELA}{_YAZILI}", re.I)
# "Posters that show only ..." üçüncü tohumda yine başlık yazdırdı, "covered edge to edge by" üçünde de; "pictures of ..." üçünde de temiz
_AFIS_TURU = r"(?:(?:movie|film|cinema|concert|circus|theat(?:er|re)|travel|tourism|advertising|event|festival|music|propaganda)\s+)?"
_AFIS = re.compile(rf"\b(?<!wanted )(?<!missing )(?:(an?\s+(?:(?!wanted\b|missing\b)[\w-]+\s+){{0,3}}?){_AFIS_TURU}poster|{_AFIS_TURU}posters)\b(?!-|\s+(?:frames?|beds?|paints?|boards?|girls?|child|boy|tubes?|paste|stands?|columns?|pillars?|shops?|artists?|designers?)\b){_BELLI_TABELA}{_YAZILI}", re.I)
_NEON_TABELALAR = re.compile(rf"\bneon\s+(?:(?:shop|store|street|bar|advertising|city)\s+)?signs\b{_BELLI_TABELA}", re.I)
_TAKSI = re.compile(r"\ban?\s+(?:(?!the\b|and\b|with\b|of\b|in\b)[\w-]+\s+){0,3}?(?:taxi(?:\s?cab)?|cab)\b(?!\s+(?:driver|stand|rank|stop|door|station|meter|sign|with)\b|['’])", re.I)


# Atın alnındaki akıtmaya "star" denir; model "a white star on its forehead" yazan taya beş köşeli yıldız çizdi, öteki yazım doğal leke verdi (28 Aralık).
_AKITMA = re.compile(r"\b(an?|the|one|its|his|her)\s+(?:(?:small|tiny|little|single|bright|pure|faint|perfect|snow-white)\s+)*(?:white\s+)?star(?:\s+marking)?(?=\s+(?:on|between|in the (?:middle|center) of)\s+(?:its|his|her|the|their)\s+(?:\w+\s+)?(?:forehead|brow|face|eyes|head)\b)", re.I)
_AKITMALI = re.compile(r"\b(?:foal|colt|filly|horse|mare|stallion|pony|donkey|mule|cow|calf|bull|ox|goat|kid|lamb|deer|fawn|dog|puppy|cat|kitten)\b(?![\s-]+(?:rider|trainer|keeper|breeder)\b)", re.I)


def tabela_resmi(metin: str) -> str:
    """Tabelalarında harf yerine resim olan metin; ne göstereceği yazılmış tabelaya dokunulmaz. Yalnız çizilen metinde."""
    def tek(m: re.Match) -> str:
        resim = next((r for a, r in _TABELA_RESMI if a.fullmatch(m[2])), "")
        return f"{m[0]} that shows only {resim}{' symbol' if resim == 'a cross' else ''}" if resim else m[0]

    metin = _DUKKAN_TABELASI.sub(tek, metin)
    metin = _NEON_TABELALAR.sub("neon pictures of a fish, a star and a teacup on the shopfronts", metin, count=1)
    metin = _BOYALI_TABELALAR.sub(r"\1 that show only a loaf of bread, a key and a boot", metin, count=1)
    metin = _YON_LEVHASI.sub(r"\1 with blank arrow boards", metin, count=1)
    if _AKITMALI.search(metin):
        metin = _AKITMA.sub(lambda m: f"{'a' if m[1].lower() == 'an' else m[1]} small irregular patch of white hair", metin)
    metin = _AFIS.sub(lambda m: f"{m[1]}picture of a mountain" if m[1] else "pictures of a mountain and a ship", metin)
    return _TAKSI.sub(lambda m: f'{m[0]} with a roof light that reads "TAXI"', metin, count=1)


_KIR_SAKAL = re.compile(r"\b(?:an?\s+)?(?:(?:short|long|thick|full|trimmed|neat|rough|scruffy|bushy|close-cropped|light)(?:,\s+|\s+)){0,2}(?:grey|gray|greying|graying|silver|salt[- ]and[- ]pepper|grizzled)"
                        r"(?:[- ](?:flecked|streaked|speckled|tinged))?\s+(?:beard|stubble|goatee)\b", re.I)
_OTUZ_KIRK = re.compile(r"\bin (?:his|their) (?:\w+[- ])?(?:thirties|forties|[34]0s)\b|\b(?:early|mid|late)[- ][34]0s\b|\b[34]\d[- ]years?[- ]old\b|\baged? [34]\d\b", re.I)
_SACI_YAZILI = re.compile(r"\b(?:\w*hair(?:ed|line)?|bald\w*|shav(?:ed|en) head|curls|locks|dreadlocks|braids?|ponytail|bun|mohawk|afro|crew cut|buzz cut)\b", re.I)


def kir_sakalli_sac(metin: str) -> str:
    """Saçının rengi yazmayan, kır sakallı otuzluk ya da kırklık adam: "in his early forties with a short salt-and-pepper beard" ak saçlı bir altmışlık çizdirdi,
    "dark brown hair" yazılınca iki kahramanın dört karesinde de yaşı tuttu (28 Aralık). Yaşı sayıyla yazmak ayrıca bir şey katmadı."""
    cumleler = _cumleler(metin)
    kisiler = [cumleler[:3]] + [[c] for c in cumleler if c.startswith(KISI_ETIKETI)]
    for kisi in kisiler:
        kisi = [c for i, c in enumerate(kisi) if i == 0 or not c.startswith(KISI_ETIKETI)]
        tarif = " ".join(kisi)
        if _OTUZ_KIRK.search(tarif) and not _SACI_YAZILI.search(tarif) and (c := next((c for c in kisi if _KIR_SAKAL.search(c)), "")):
            metin = metin.replace(c, _KIR_SAKAL.sub(lambda m: f"dark brown hair, {m[0]}", c, count=1), 1)
    return metin


_YARA = re.compile(r"\b(an?|one)\s+((?:(?:small|tiny|thin|long|short|single|deep|jagged|fine|slight|visible|noticeable|prominent|diagonal|vertical|curved|old)\s+){0,2})scar\b(?!\s*(?:,\s*)?(?:shaped|like|that|which|glow\w*|tissue))"
                   r"(?=[^.;,]*\b(?:face|cheeks?|cheekbone|chin|jaw(?:line)?|(?:eye)?brows?|eyes?|eyelid|forehead|temple|nose|lips?|mouth|ears?|neck|throat|hands?|arms?|forearm|wrist|shoulder|knuckles?)\b)", re.I)


def yara_yaz(metin: str) -> str:
    """"A scar on her chin" iki tohumda da kalemle çizilmiş gibi kara, taze bir yarık oldu; "a thin pale healed scar" ince, soluk bir iz verdi (28 Aralık).
    Yalnız insanın tarifinde: penguenin ak karnındaki yara soluk yazılınca görünmez olurdu."""
    from otonom_denetci import _insan
    for n, c in enumerate(_cumleler(metin)):
        ikinci = c.startswith(KISI_ETIKETI)
        if ikinci and _insan(c.rpartition("character:")[2].strip()) or not ikinci and n < 4 and _insan(metin):
            metin = metin.replace(c, _YARA.sub(lambda m: f"{m[1] if m[2] else 'a'} {m[2] or 'thin '}pale healed scar", c), 1)
    return metin


_SAKALLI = re.compile(r"\b(?:beard(?:ed)?|goatee|stubble|stubbly|sideburns|whiskers|unshaven|(?:clean|freshly)[- ]shav(?:en|ed))\b", re.I)


def yalniz_biyik(metin: str) -> str:
    """Tarifinde yalnız bıyık yazan adamın çenesi tıraşlıdır: "with a bushy white mustache" çiftçiye ak sakal da çizdirdi (28 Aralık). Bıyıklı mors ve
    robot insan değildir, ona çene yazılmaz."""
    from otonom_denetci import _insan
    for n, c in enumerate(_cumleler(metin)):
        if (n == 0 or c.startswith(KISI_ETIKETI)) and re.search(r"\bmo?ustache\b", c, re.I) and not _SAKALLI.search(c) and _insan(c.rpartition("character:")[2].strip()):
            metin = metin.replace(c, re.sub(r"\bmo?ustache\b(?=\s*(?:,|\.|$)|\s+and\b)", lambda m: f"{m[0]}, a clean-shaven chin", c, count=1, flags=re.I), 1)
    return metin


def cinsini_yaz(sahneler: list[str]) -> list[str]:
    """Tarifi cinsini söylemeyen kahramanın sahneleri, cinsi zamirlerden alınıp yazılmış: "A retired tram driver of seventy-eight ..." hep "he" diye anılıyorsa
    "A male retired tram driver ...". Ana görsel yalnız tariften çizilir, orada yazmayan cinsi model kendisi seçer."""
    from otonom_denetci import _insan

    _, bas, ozel, *_ = yerlere_ayir(sahneler)
    ad = _ad_obegi(bas)
    if _insan(bas) != 1 or _CINSI_YAZILI.search(_cumleler(bas)[0]) or not re.match(r"an?\s", ad, re.I):
        return sahneler
    zamir = {z.lower() in ("she", "her") for o, t in zip(ozel, ikinci_ayir(sahneler)[1]) if not t for z in re.findall(r"\b(?:she|her|he|his|him)\b", o, re.I)}
    # "The navigator shakes his head" (yıldız okuyan kılavuz, 1 Ocak): her sahnede torunu da olunca cinsi yazılmıyordu. "The physician wipes her brow" hastanınki olabilir: yan kişilerde olmayan
    # cinsin zamiri ya da yalnız insanın kendine yaptığı hareket sayılır
    if not zamir and not re.search(r"\b(?:\w*beard(?:ed)?|mo?ustached?|goatee|sideburns|whiskers)\b", _cumleler(bas)[0], re.I):
        yanlar = {y for s in sahneler for y in re.findall(r"(?:Second|Third)\s+character:\s+([^.]+)", s, re.I)}
        yan = "|".join(re.escape(re.sub(r"^the\s+", "", y.split(",")[0], flags=re.I)) for y in yanlar)
        for o in ozel:
            for x in _cumleler(o):
                if re.match(rf"The\s+(?:old\s+|young\s+)?(?:{'|'.join(map(re.escape, adlari(bas)))})\s", x) and not (yan and re.search(rf"\b(?:{yan})\b", x, re.I)):
                    for z in re.findall(r"\b(?:his|her|himself|herself)\b(?!\s+to\b)", x, re.I):
                        kadin = z.lower() in ("her", "herself")
                        # "takes off her clogs" (gece hemşiresi, 1 Ocak): giydiği yalnız kendi tarifinde yazıyorsa onundur
                        giydigi = re.search(rf"\b{z}\s+(?:own\s+)?(?:[a-z]+\s+)?([a-z]{{3,}})\b", x, re.I)
                        giysisi = giydigi and re.search(rf"\bwearing\b.*\b{giydigi[1]}\b", _cumleler(bas)[0], re.I) and not re.search(rf"\b{giydigi[1]}\b", " ".join(yanlar), re.I)
                        if giysisi or yanlar and all((_ERIL if kadin else _DISIL).search(y) and not (_DISIL if kadin else _ERIL).search(y) for y in yanlar) or re.search(
                                rf"\b(?:(?:shakes|nods|bows|tilts|scratches|clenches|raises|lowers|puts)\s+{z}\s+(?:head|hands?|arms?|chin|fists?)|holds\s+{z}\s+breath|with\s+{z}\s+(?:mouth|eyes)\s+"
                                rf"(?:open|closed|shut)|(?:onto|on|to)\s+{z}\s+(?:knees|back))\b", x, re.I):
                            zamir.add(kadin)
    if len(zamir) != 1:
        return sahneler
    yeni = re.sub(r"^an?\s", f"{ad[0]} {'fe' if zamir.pop() else ''}male ", ad, flags=re.I)
    return [s.replace(ad, yeni, 1) for s in sahneler]


# İlk sahne atölyede, sonraki ikisi "Elsewhere, on the muddy lake shore" (226. prova, 1 Ocak): atölye tek sahnede geçtiği için ortak çıkmıyor, ana kare yersiz çiziliyor,
# denetçi olayın yerine "Interior of a rustic wooden workshop" cümlesini soruyordu. Dünya, kişiyi anan ilk cümleye kadar olan baştır.
_DUNYA_BITER = re.compile(r"\b(?:he|she|they|his|her|him|their|them)\b|^(?:it|its)\b", re.I)


def _tek_sahnenin_dunyasi(ozel: str, kahraman: str, *kisiler: str) -> str:
    c = _cumleler(ozel)
    adlar = "|".join(re.escape(a) for a in adlari(kahraman) if a)
    son = next((i for i, x in enumerate(c) if _DUNYA_BITER.search(x) or adlar and re.search(rf"\b(?:{adlar})\b", x, re.I) or any(_gecer(k, x) for k in kisiler if k)), 0)
    return " ".join(c[:son])


# "The dancer bows" balerinin filminde (1 Ocak): ikinci bir dansçı çizdirebilir, denetçi de kişileri saymaz. Aynı işi anlatan söz kahramanın tarifteki adına döner.
_MESLEK_ESI = [x.split() for x in ("ballerina dancer", "chef cook", "doctor physician surgeon medic", "physician doctor healer", "policeman policewoman cop officer constable bobby patrolman",
                                   "astronaut cosmonaut spacewoman spaceman", "pilot aviator airman balloonist", "painter artist",
                                   "astronomer scholar stargazer", "griot musician singer storyteller bard", "envoy diplomat ambassador emissary",
                                   "sculptor artist", "artist mosaicist painter", "courier cyclist rider messenger biker motorcyclist", "carpenter craftsman woodworker joiner",
                                   "blacksmith smith craftsman", "soldier veteran warrior fighter", "janissary soldier guardsman warrior", "legionary soldier legionnaire", "musketeer soldier swordsman",
                                   "king ruler monarch sovereign", "queen ruler monarch sovereign", "pupil student schoolboy schoolgirl apprentice",
                                   "emperor ruler monarch sovereign", "sultan ruler", "scholar academic",
                                   "pasha nobleman governor ruler lord", "vizier nobleman minister", "lord nobleman", "noble lord nobleman", "nobleman lord noble", "senator politician statesman",
                                   "charioteer soldier driver warrior", "ronin swordsman warrior samurai", "smuggler criminal outlaw crook", "thief crook", "governor nobleman ruler official", "duke nobleman aristocrat noble",
                                   "count nobleman aristocrat", "baron nobleman aristocrat", "marquis nobleman aristocrat", "earl nobleman aristocrat",
                                   "lord aristocrat", "warrior fighter samurai swordsman", 
                                   "gladiator fighter warrior", "guard sentry watchman guardsman soldier warrior", "architect builder", "slave rower oarsman prisoner captive", "messenger runner courier",
                                   "leader caravaneer caravanner guide",
                                   "monk friar abbot scribe brother churchman clergyman cleric novice", "overseer foreman supervisor official", "butler servant valet footman",
                                   "abbot churchman clergyman", "potter artisan craftsman", "merchant trader dealer", "trader merchant dealer", "master craftsman builder", "maker craftsman artisan craftswoman artist",
                                   "singer vocalist performer songstress diva", "fisherman angler sailor seaman", "shepherd herdsman",
                                   "teacher professor coach instructor", "boxer fighter champ champion veteran pugilist",
                                   "knight warrior swordsman", "samurai warrior swordsman", "explorer adventurer caver", "postman mailman courier", "firefighter fireman firewoman rescuer", "sailor seaman",
                                   "captain sailor seaman skipper commander officer seafarer mariner",
                                   "bishop clergyman cleric priest prelate churchman", "calligrapher scribe", "biologist scientist researcher", "bookbinder binder", "angler fisherman",
                                   # 85. tur (1 Ocak): kule bekçisi "The veteran", komutan "The commander", başrahibe "The nun", nehir kılavuzu "The boatman", dağ kurtarıcısı "The climber"
                                   "watchman guard sentry lookout soldier veteran",
                                   "general commander warlord soldier warrior officer fighter", "abbess nun sister", "abbot monk priest", "guide boatman ferryman climber mountaineer", "rescuer climber mountaineer",
                                   "founder bellmaker metalworker craftsman", "restorer watchmaker clockmaker craftswoman", "photographer cameraman camerawoman reporter",
                                   "baker cook", "jester fool clown", "stonemason mason carver sculptor stonecutter builder",
                                   "violinist musician busker fiddler", "pianist musician", "guitarist musician busker", "musician busker", "accordionist musician busker",
                                   "jarl chieftain warlord chief nobleman", "chieftain chief warlord jarl", "chief chieftain warlord", "farmer farmwoman countrywoman villager", "clown performer entertainer", "acrobat performer",
                                   "magician illusionist performer conjurer entertainer trickster", "researcher scientist biologist", "scientist researcher",
                                   "veterinarian vet doctor",
                                   "navigator wayfinder steersman helmsman", "nun sister", "ranger warden gamekeeper boatman",
                                   "prince ruler highness", "princess ruler highness", "dancer performer ballerina", "thief burglar robber", "pickpocket thief",
                                   "detective inspector investigator", "lumberjack woodcutter logger",
                                   "surgeon doctor", "hiker wanderer", "climber mountaineer", "mountaineer climber", "biker rider motorcyclist", "cyclist rider", "jockey rider", "welder worker",
                                   "miner worker collier pitman coalman", "seamstress tailor dressmaker", "tailor dressmaker", "zookeeper keeper", "handler rescuer trainer", "coach trainer", "rescuer handler",
                                   # "The showman lifts her into the saddle" (atlıkarıncacı), "The shipwright swings the blade" (Viking gemi ustası), "The scribe clasps his tonsured head" (keşiş, 1 Ocak)
                                   "operator showman", "shipbuilder shipwright boatbuilder", "shipwright shipbuilder boatbuilder", "boatbuilder shipwright shipbuilder", "walker acrobat performer", "driver racer trucker",
                                   "fishmonger seller vendor trader merchant", "trainee rookie apprentice recruit novice cadet", "robber thief burglar looter", "cartographer mapmaker",
                                   "greengrocer seller vendor trader", "grocer seller vendor shopkeeper", "racer driver",
                                   "conductor railwayman stationmaster official trainman", "officer official", "inspector official", "stationmaster official railwayman",
                                   "mechanic technician repairman", "cook chef", "nurse medic caregiver carer", "conductor maestro", "judge magistrate", "librarian archivist", "witch sorceress enchantress", "wizard sorcerer magician mage",
                                   "sorcerer wizard magician mage", "pirate buccaneer corsair rogue",
                                   "hunter trapper huntsman", "barber hairdresser stylist", "hairdresser stylist barber", "diver frogman", "runner sprinter athlete messenger courier",
                                   "gymnast athlete", "envoy official emissary ambassador messenger courier", "centurion officer soldier legionary commander", "whaler sailor seaman",
                                   "storyteller bard minstrel narrator poet", "recruit apprentice trainee cadet conscript private novice", "carver stonecutter stonemason mason engraver sculptor", "player athlete sportswoman sportsman",
                                   "medic paramedic", "musician busker",
                                   "vet veterinarian doctor", "intern trainee assistant", "goalkeeper keeper goalie goaltender",
                                   "striker forward footballer opponent rival", "geologist scientist researcher", "archaeologist scientist researcher", "botanist scientist researcher",
                                   "zoologist scientist researcher", "chemist scientist researcher",
                                   "archeologist scientist researcher",
                                   "weightlifter lifter athlete strongman", "wrestler fighter grappler athlete", "swordsmith bladesmith smith blacksmith craftsman", "luthier craftsman", "watchmaker clockmaker "
                                   "craftsman", "clockmaker watchmaker craftsman", "goldsmith jeweler craftsman", "jeweler goldsmith craftsman", "cobbler shoemaker craftsman", "shoemaker cobbler craftsman", "glassblower craftsman "
                                   "artisan", "weaver artisan craftswoman", "mason stonemason builder", "builder craftsman", "archer bowman marksman", "waiter server", "waitress server", "bartender barman", "astronomer stargazer scientist",
                                   "alchemist scholar", "inventor tinkerer birdman flyer aviator",
                                   "engineer technician builder", "collector official officer taxman", "admiral commander seaman captain officer sailor",
                                   "shieldmaiden warrior fighter", "eunuch courtier official chamberlain attendant", "cowboy wrangler",
                                   "sheriff lawman", "viking norseman warrior", "juggler performer entertainer", "puppeteer performer", "photographer "
                                   "cameraman", "journalist reporter", "reporter journalist", "writer author novelist", "author writer novelist", "composer musician maestro", "drummer musician percussionist", "trumpeter musician", "saxophonist "
                                   "musician", "cellist musician", "accordionist musician", "falconer handler", "priest clergyman cleric", "paramedic medic", "pharmacist apothecary", "fisherwoman angler", "stuntman daredevil",
                                   "bagpiper piper musician", "clown joker jester comedian buffoon", "colleague workmate coworker teammate", "bride fiancee newlywed", "student pupil learner trainee", "apprentice pupil student novice trainee disciple", "uncle relative", "aunt relative", "cousin relative", "constable policeman officer bobby")]


# sıfatı ve tarifteki izi: "the blind man" bulanık gözlü, "the bald man" kazınmış başlı kişidir
_SAC_IZI = (("blond", r"blonde?"), ("blonde", r"blonde?"), ("bald", r"bald|shaved\s+head"), ("bearded", r"beard"), ("red-haired", r"red\s+hair"), ("uniformed", r"uniform"), ("hooded", r"hood|hoodie"),
            ("tattooed", r"tattoo\w*"), ("mustached", r"mo?ustache"), ("turbaned", r"turban"), ("masked", r"mask"), ("scarred", r"scar(?:red|s)?"),
            ("blind", r"blind|sightless|(?:cloudy|clouded|milky|unseeing)\s+(?:[\w-]+\s+)?eyes"), ("grey-haired", r"grey\s+(?:hair|crew\s+cut|ponytail|bob|braids?|bun)"),
            ("one-legged", r"(?:wooden|missing|false|prosthetic|iron|peg)\s+leg|one\s+leg|one-legged"), ("one-armed", r"(?:missing|wooden|prosthetic)\s+arm|one\s+arm|one-armed|hook\s+for\s+a\s+hand"),
            ("one-eyed", r"eye\s*patch|one\s+eye|one-eyed|missing\s+eye"), ("silver-haired", r"silver\s+(?:hair|bob|braids?|bun|ponytail)"), ("white-haired", r"white\s+(?:hair|bob|braids?|bun|ponytail)"))


def _kahraman_esi(metin: str, yanlar: str = "") -> str:
    """yanlar: filmdeki öteki kişilerin tarifleri. Kaptanın filmindeki "the sailor" yan kişinin adıysa kaptana dönmez."""
    c = _cumleler(metin)
    ad = _ad(c[0]) if c else ""
    # "A Hittite messenger boy of about twelve ... The runner points at the wedge marks" (ulak çocuk, 1 Ocak): işi adının önünde yazan kahraman
    if ad in ("boy", "girl", "man", "woman") and (m := re.match(r"(?:an?|the)\s+(?:[\w-]+,?\s+){0,3}?([a-z]+)\s+(?:boy|girl|man|woman)\b", c[0], re.I)) and any(x[0] == m[1].lower() for x in _MESLEK_ESI):
        ad = m[1].lower()
    sozler = [y for x in _MESLEK_ESI if x[0] == ad for y in x[1:] if not re.search(rf"\b{y}s?\b", yanlar, re.I)]
    # "The redbeard stands waist-deep in the icy water" (Viking gemi ustası, 1 Ocak)
    sozler += [f"{y}beard" for y in ("red", "grey", "gray", "white", "black") if c and ad and re.search(rf"\b{y}\s+(?:[\w-]+\s+)?beard\b", c[0], re.I) and not re.search(rf"\b{y}\s+(?:[\w-]+\s+)?beard\b", yanlar, re.I)]
    if not sozler or cogul(c[0]):
        return metin
    ad = m[0].lower() if ad == "walker" and (m := re.search(r"\b(?:stilt|tightrope|high-wire|wire|rope|space)[ -]walker\b", c[0], re.I)) else ad
    govde = metin[len(c[0]):]
    for soz in sozler:
        belirli = rf"\b(the\s+(?:(?:young|old|elderly|tired|weary|exhausted|big|proud|brave|poor|weathered)\s+)?){soz}\b"
        # "A stonecutter's yard under a corrugated roof": avlunun adıdır, ayrı bir taşçı yoktur (mezar taşı ustası, 1 Ocak)
        sayilan = re.sub(rf"\ban?\s+(?:[\w-]+\s+)?{soz}['’]s\b", " ", govde, flags=re.I)
        if re.search(rf"\b{soz}s?\b", c[0], re.I) or not re.search(belirli, govde, re.I) or len(re.findall(belirli, sayilan, re.I)) != len(re.findall(rf"\b{soz}s?\b", sayilan, re.I)):
            continue
        govde = re.sub(belirli, lambda m: f"{m[1]}{ad}", govde, flags=re.I)
    return c[0] + govde if metin.startswith(c[0]) else metin


def yerlere_ayir(sahneler: list[str]) -> tuple[str, str, list[str], str, list[str]]:
    """(kahraman, ortak baş, özel kısımlar, ortak son, yerler). Yer: ana mekânda "", başka yerde sahnenin yer cümlesi.
    Ortak baş yalnız ana mekândaki sahnelerden çıkar; başka yerdeki sahne dünya tarifini taşımaz. İkinci kişinin ve
    ana nesnenin tarifi hiçbir kısımda yer almaz: her sahnede geçerse ortak başa, oradan da ana görsele sızardı."""
    cizim = _cizim_filmi(sahneler)
    yanlar = " ".join(re.findall(r"(?:Second|Third) character:[^.!?]*", " ".join(sahneler)))
    sahneler = [_kahraman_esi(s, yanlar) for s in sahneler]
    kisiler = [*ikinci_ayir(sahneler)[1], *ucuncu_ayir(sahneler)[1]]
    sahneler = [dumansiz(gurlemesiz(simseksiz(benzetmesiz(s, cizim)))) for s in nesne_ayir(ikinci_ayir(ucuncu_ayir(sahneler)[0])[0])[0]]
    kahraman, ozel, son = ortak_ayir(sahneler)
    yerler = [_cumleler(o)[0] if kahraman and BASKA_YER.match(o) else "" for o in ozel]
    ana = [i for i, y in enumerate(yerler) if not y]
    ek, kisa, _ = ortak_ayir([ozel[i] for i in ana])
    if len(ana) == 1 and all(y.startswith("Elsewhere") for y in yerler if y) and len(yerler) > 1 and (ek := _tek_sahnenin_dunyasi(ozel[ana[0]], kahraman, *kisiler)):
        kisa = [ozel[ana[0]][len(ek):].strip()]
    # Dünya tarifi bütün sahnelerde varsa ek boş çıkar: "Inside" ile başlayan sahne metni yer cümlesi değil, eylemdir.
    # Ana mekânda en az iki sahne yoksa dünya tarifi eylemden ayrılamaz. İkisinde de ayrım yapılmaz.
    if len(ana) == len(ozel) or not ek:
        return kahraman, kahraman, ozel, son, [""] * len(ozel)
    for i, o in zip(ana, kisa):
        ozel[i] = o
    return kahraman, f"{kahraman} {ek}", ozel, son, yerler


# Kahramanın adı bunlardan önce biter: "a boy about ten years old", "a robot made of brass", "a mouse the size of a thumb", "a wolf howling at"
_AD_BITER = re.compile(
    r"[,;:(]|(?<![-\u2011])\b(?:with|without|in|on|of|at|to|from|by|for|under|over|near|behind|beside|past|like|no|as|about|around|roughly|nearly|"
    r"almost|barely|just|only|approximately|aged|who|whose|that|which|is|are|has|have|wears?|wearing|named|called|standing|made|built|clad|covered|"
    r"an?|the|his|her|its|their|[\w-]+\s+years\s+old)\b(?![-\u2011])"
    r"|\b(?!(?:1[5-9]|20)\d\ds?\s)\d[\d.,]*(?![\d.,]|[-\u2011 ]?(?:year|month)[-\u2011 ]old\b)"
    r"|\b(?!(?:steed|king|viking|being|thing|\w*sibling|duckling|gosling|hatchling|starling|earthling|changeling|halfling|fledgling)\b)\w+(?:ed|ing)\s+"
    r"(?=(?:an?|the|his|her|its|half|in|on|from|of|with|by|into|at|over|together|up|out)\b|\d)", re.I)


# "A compact, silver-copper robot", "a small, red fox": virgül sıfatları ayırır, ad sonra gelir. Virgülde kesilince kahramanın adı "compact" sanılıyor,
# tilkiye kendi bedeni, robota tarifteki yapısı istenmiyor, denetçi türünü hiç sormuyordu. Bot 25 Aralık'tan beri bu virgülleri kendisi kaldırır; elle
# yazılan, /tekrar ile gelen iş, ikinci kişi ve eşya buradan geçer. Yalnız sıfat olduğu kesin sözler: "A postwoman, tall and slim" bozulmaz.
_SIFATLAR = (
    r"(?:(?:very|slightly|rather)\s+)?(?:small|tiny|little|miniature|compact|large|big|huge|giant|enormous|massive|towering|tall|short|squat|lean|slim|slender|thin|skinny|lanky|wiry|gaunt|bony|"
    r"stout|stocky|sturdy|burly|bulky|chubby|plump|round|petite|hefty|muscular|athletic|strong|powerful|mighty|agile|nimble|swift|young|old|elderly|ancient|aging|ageing|teenage|"
    r"rugged|scruffy|scrawny|fluffy|furry|shaggy|sleek|glossy|shiny|smooth|soft|rusty|dusty|worn|lone|lonely|solitary|weary|brave|bold|curious|clever|wise|kind|gentle|stern|stoic|"
    r"fierce|wild|stray|proud|noble|regal|elegant|graceful|delicate|frail|fragile|cute|adorable|friendly|cheerful|shy|timid|nervous|pale|dark|bright|vibrant|colou?rful|translucent|"
    r"golden|silver|copper|bronze|white|black|gr[ae]y|brown|red|orange|yellow|green|blue|purple|pink|beautiful|handsome|striking|happy|sad|angry|grumpy|sleepy|hungry|lazy|dirty|muddy|hairy|wet|bald|blind|loyal|humble|quiet|silent|calm|fat|thick|heavy|wide|narrow|long|flat|sharp|"
    r"majestic|fantastic|rustic|(?!\w*(?:fish|dish)\b)[a-z]+(?:ous|ful|less|ish)|(?!red\b|seed\b|breed\b|steed\b)[a-z]{3,}ed|[\w-]+[-\u2011](?:[a-z]+ed|old|like|worn|bound|copper|silver|gold|white|black|gr[ae]y|brown|red|green|blue))")
_VIRGULLU = re.compile(rf"(?:(?:an?|the|one|two|three|his|her)\s+)?{_SIFATLAR}(?:\s+(?:(?:and|but|yet)\s+)?{_SIFATLAR})*", re.I)


def _virgulsuz(tarif: str) -> str:
    """Addan önceki sıfatları ayıran virgüller çıkmış tarif: "A tiny, rusty, one-eyed robot" -> "A tiny rusty one-eyed robot". Virgülden sonra
    da yalnız sıfat geliyorsa ad baştadır: "A giant, bearded and angry, wearing a hat" değişmez."""
    parcalar = re.split(r",\s+(?:(?:and|but|yet)\s+)?", tarif)
    for i, x in enumerate(parcalar):
        if i and (m := _AD_BITER.search(x)) and not re.match(r"\d+[-\u2011]year[-\u2011]old\b", x):
            x = x[:m.start()].strip()
        x = x.rstrip(".!? ")
        if not x or not _VIRGULLU.fullmatch(x):
            return tarif if not i or not x or re.search(rf"(?:^|\s){_SIFATLAR}$", x, re.I) else " ".join(parcalar[:i + 1]) + "".join(f", {y}" for y in parcalar[i + 1:])
    return tarif


# "The captain, an old grey cat with one eye": işiyle anılan hayvan insan sayılıyordu; denetçi iki eldeki parmağı, "tek kişi"yi soruyor, metin hayvanın
# gerçek bedenini istemiyordu. "The young man, a wolf at heart" insandır.
_ISIYLE = re.compile(r"^(?:an?|the)\s+(?:(?!(?:and|with|in|of)\b)[\w'’-]+\s+){0,3}?([\w'’-]+),\s+(?=an?\s)", re.I)
# Bot adlı hayvanı "the Luna, small white cat with blue eyes" diye yazar: "a" yok. Kedi ne hayvan ne insan sayılıyor, "the Rex, German shepherd dog" insan sayılıyordu (31 Aralık)
_ADLI_HAYVAN = re.compile(r"^(?:the\s+)?([A-ZÇĞİÖŞÜ][\w'’-]+),\s+(?=(?!(?:an?|the|his|her)\s)[^,.;]*?\b([a-z]+)(?:\s+(?:with|wearing|in|on\s+a|whose|who|that|of)\s|\s*[,.;]|\s*$))")
_YARATIKLAR = set("dragon unicorn griffin gryphon phoenix pegasus golem yeti robot android droid automaton snowman scarecrow frog toad octopus whale dolphin shark fish seahorse seal walrus "
                  "crab lobster snail bee bumblebee beetle ladybug butterfly moth dragonfly ant spider snake dinosaur elephant rhino rhinoceros hippo hippopotamus monkey gorilla chimpanzee "
                  "orangutan lemur sloth giraffe zebra kangaroo koala panda pig piglet boar mole bat porcupine armadillo carp koi goldfish trout salmon tuna clownfish angelfish pufferfish "
                  "swordfish piranha eel stingray jellyfish squid starfish shrimp narwhal orca manatee salamander newt cobra python viper cricket grasshopper mantis wasp firefly "
                  "caterpillar worm scorpion mammoth baboon gibbon marmoset tarsier macaque chimp pangolin echidna dugong axolotl octopus manta "
                  "mandrill colobus langur bonobo siamang beluga porpoise catfish rattlesnake anaconda crayfish prawn tarantula slug bullfrog terrapin".split())


def _isiyle_anilan(ilk: str) -> tuple[str, str]:
    """("captain", "an old grey cat with one eye") ya da ("", "")."""
    if (m := _ISIYLE.match(ilk)) and (isi := m[1].lower()) not in _HAYVAN_ADI | YAVRU | _YARATIKLAR | {"man", "woman", "boy", "girl", "child", "kid"}:
        if _ad(ilk[m.end():]) in _HAYVAN_ADI | _YARATIKLAR:
            return isi, ilk[m.end():]
    if (m := re.match(r"(?:the|an?)\s+(?:[\w-]+\s+)?kid,\s+(?=an?\s)", ilk, re.I)) and _ad(ilk[m.end():]) in ("goat", "ibex"):       # "the kid, a tiny white baby goat" çocuk değildir
        return "kid", ilk[m.end():]
    if (m := _ADLI_HAYVAN.match(ilk)) and (m[2] in _HAYVAN_ADI | _YARATIKLAR or m[2] in YAVRU and _ad(f"a {ilk[m.end():]}") == m[2]):
        return m[1].lower(), f"a {ilk[m.end():]}"
    return "", ""


def adlari(tarif: str) -> list[str]:
    """Tarif edilenin türü ya da mesleği, işiyle anılıyorsa işi de: "The captain, an old grey cat" -> ["cat", "captain"]."""
    return [x for x in (_ad(tarif), _isiyle_anilan((_cumleler(tarif) or [""])[0])[0]) if x]


def _ad_obegi(kahraman: str) -> str:
    """Tarifin ilk cümlesinde kahramanın ne olduğunu söyleyen baş kısım: "A small copper robot made of ..." -> "A small copper robot". Ölçü
    ad değildir: "a grey wolf one metre tall at the shoulder" kurttur."""
    ilk = re.sub(r"^((?:an?|the)\b)?[\s,]+", r"\1 ", OLCU.sub(" ", (_cumleler(kahraman) or [""])[0]), flags=re.I).strip()
    # "Selin is a young android ...", "Pıt, a small copper robot ...": ne olduğu özel addan sonra yazar
    ilk = re.sub(r"^(?!(?:An?|The)\b)[A-ZÇĞİÖŞÜ][\w'’-]*(?:\s+[A-ZÇĞİÖŞÜ][\w'’-]*){0,3}(?:\s+is\s+|(?:\s*\(\d+\))?,\s+(?:(?:aged\s+)?\d+(?:\s+years\s+old)?,\s+)?)(?=an?\s)", "", ilk)
    ilk = _isiyle_anilan(ilk)[1] or ilk
    ilk = re.sub(r"^(?:an?|the)\s+(?:[\w-]+\s+)?(?:pair|couple|trio|group|family|pack)\s+of\s+", "", ilk, flags=re.I)
    ilk = _virgulsuz(ilk)
    # "A toy maker's grandson, seven years old" (1 Ocak): oyuncak ustanın işidir; torun oyuncak sanılıp ona da insan bedeni değil "tarif edilen parçalar" isteniyordu
    if (m := re.match(r"((?:an?|the|his|her)\s+)?(?:[\w-]+\s+){0,3}?[\w-]+(?=['’]s\s)", ilk, re.I)) and MAKINELER.search(m[0]) and MAKINE_ISI.search(m[0]):
        ilk = (m[1] or "") + ilk[m.end() + 2:].lstrip()
    bas = re.match(r"\s*(?:(?:an?|the|one|two|three)\s+)?[\w-]+", ilk, re.I)
    son = _AD_BITER.search(ilk, bas.end()) if bas else None
    return re.sub(r"\s+(?:and|or)$", "", (ilk[:son.start()] if son else ilk).strip(" .!?"))


# Yarı insan yarı hayvan kahraman: yanında ikinci kişi varken Şahmeran'ın yılan bedeni düştü, üç karede oduncunun pantolonu ve bacaklarıyla,
# kendi kuyruğunun halkası içinde ayakta çizildi. Tarifi uzun metnin sonunda kalıyor, "every limb clearly visible" ise bacak istiyordu.
_MELEZ_ASAGI = re.compile(r"\bfrom (?:the|her|his|its) (waist|hips?|shoulders?|chest|ribs|neck|torso) down(?:wards?)?,?\s+(?:(?:she|he|it)\s+)?"
                          r"(?:(?:is|has|with|becomes?|turns? into)\s+)?((?:an?|one|the|her|his|its)\s+[^,.;]+)", re.I)
_MELEZ_KUYRUK = re.compile(r"\b((?:an?|one|her|his|its)\s+(?:(?!(?:and|with|of|in|on)\b)[\w'’-]+\s+){0,5}(?:tail|(?:snake|serpent|fish|horse)(?:['’]s|-like)?\s+body)\b[^,.;]*)", re.I)
_MELEZ_HAYVAN = re.compile(r"\b(?:snake|serpent\w*|fish|eel|dolphin|horse|stallion|mare|goat|deer|stag|lion\w*|spider|scorpion|bird|octopus|dragon)(?:['’]s|-like)?\b|\btail\b", re.I)
MELEZ = ("The main character is one single creature with {bas}, and from the {ust} down {alt}: that is its only "
         "lower body and it moves on it.")


_HAYVAN_COGULU = {"wolf": "wolves", "goose": "geese", "mouse": "mice", "sheep": "sheep", "deer": "deer", "bison": "bison", "fox": "foxes", "pony": "ponies",
                  "puppy": "puppies", "ox": "oxen", "finch": "finches", "fish": "fish", "elk": "elk", "moose": "moose"}


def _ad(kahraman: str) -> str:
    """Kahramanın türü ya da adı: baş kısmın son sözcüğü."""
    return (re.findall(r"\w+", _ad_obegi(kahraman).lower()) or [""])[-1]


# "An old toy maker", "a drone pilot": sözcük robotu değil insanın işini söyler
MAKINE_ISI = re.compile(r"\b(?:makers?|sellers?|vendors?|masters?|pilots?|operators?|engineers?|scientists?|inventors?|mechanics?|technicians?|"
                        r"builders?|designers?|repair(?:er|man|woman)|restorers?|collectors?|carvers?|owners?|shopkeepers?|painters?|artists?|"
                        r"(?<!gingerbread\s)(?:man|woman|boy|girl)|child)\s*$", re.I)


def _tarifteki_beden(metin: str) -> str:
    return metin.replace(ANATOMI, MAKINE).replace("with an anatomically correct body", "with a body built exactly as described")


# "A paper crane", "a plush dog", "a porcelain cat": metin "a real living dog photographed in nature, covered in fur" istiyordu (29 Aralık)
_METAL_RENGI = r"(?!-|\s+(?:blue|gr[ae]y|red|brown|gold|golden|green|black|white|orange|turkey|gobbler|pheasant)\b)"           # "an iron grey horse", "a big bronze turkey" gerçek hayvandır
_YAPMA = re.compile(r"\b(?:(?:paper|origami|cardboard|papier[- ]m[aâ]ch[eé]|wooden|carved|whittled|ceramic|glass(?!\s+frog)|crystal|plush|stuffed|knitted|crocheted|woollen|felt|cloth|rag|patchwork|"
                    r"clay|terracotta|tin|lego|plastic|rubber|balloon|teddy|rocking|gummy|gingerbread|sock|(?:spun[- ])?sugar(?!\s+glider)|marzipan|caramel|candy|dough|butter|chocolate(?!\s+(?:lab|labrador|retriever|poodle|dachshund|point|brown|colou?red))|"
                    r"alabaster|soapstone|obsidian|plaster|jade(?!\s+green)|granite|stone(?=\s+(?:lion|dragon|horse|eagle|cat|dog|bull|elephant|owl|wolf|bear|bird|turtle|frog|fish|ram|snake|griffin|gargoyle)\b)|"
                    r"(?:ice|sand|snow)(?=\s+(?:swan|eagle|dragon|horse|bird|dolphin|lion|turtle|unicorn)\b)|toy(?!\s+(?:poodle|terrier|spaniel|fox|schnauzer|breed)))\b(?!-)|"
                    rf"(?:porcelain|bronze|brass|copper|iron|steel|metal|marble)\b{_METAL_RENGI})", re.I)


_HEYKEL_ADI = re.compile(r"\b(?:statue|statuette|figurine|sculpture|carving|figurehead|idol)$", re.I)          # "the cat, a small striped cat statue" (246. tur)
_YAPMA_INSAN = re.compile(r"\b(?:(?:wooden|tin|clay|straw|rag|glass|iron|clockwork|mechanical|porcelain)\s+(?:puppet\s+)?(?:boy|girl|man|woman|soldier|child|knight)|puppet\s+(?:boy|girl))$", re.I)      # Pinokyo


def _yapma(kahraman: str) -> bool:
    """Kahraman kâğıttan, tahtadan, kumaştan yapılmış bir hayvan mı ("A carved wooden owl", "the teddy bear, a brown teddy bear", "the bear, a stuffed bear")."""
    ne = re.match(r"the\s[^,]+,\s+(an?\s[^,.]*)", kahraman, re.I)
    # "the swan, a life-sized swan carved from clear ice" (buz heykelcisi, 1 Ocak): canlı kuğu sanılıyordu
    if (m := re.search(r"^[^,.]*?\b(?:carved|sculpted|chisell?ed|folded|mou?lded|woven|sewn|made)\s+(?:entirely\s+|completely\s+)?(?:from|out\s+of|of)\s+(?:[a-z]+\s+){0,2}?(?:ice|snow|stone|wood|marble|paper|clay|straw|"
                       r"glass|metal|wire|cloth|soap|wax|sugar|chocolate|bronze|sand|napkins?|towels?|leaf|leaves|foil|banknotes?|marzipan|dough|butter)\b", ne[1] if ne else kahraman, re.I)) and not re.search(r"\b(?:with|wearing|and|on|in)\b", m[0], re.I):
        return bool((_HAYVAN_ADI | YAVRU | _YARATIKLAR) & set(re.findall(r"[a-z]+", m[0].lower())))
    return any(_YAPMA_INSAN.search(obek) or (_YAPMA.search(obek) or _HEYKEL_ADI.search(obek)) and (_HAYVAN_ADI | YAVRU | _YARATIKLAR) & set(re.findall(r"[a-z]+", obek.lower())) and not _hayvanci(obek)
               for obek in (_ad_obegi(kahraman), *([_ad_obegi(ne[1])] if ne else [])))


def _makine(metin: str, kahraman: str) -> str:
    """Kahraman robot, oyuncak ya da heykelse canlı bedeni isteyen cümlenin yerine tarifteki yapıyı isteyen cümle; tek göz yeriyle."""
    ilk = _ad_obegi(kahraman)
    if (not MAKINELER.search(ilk) or MAKINE_ISI.search(ilk)) and not _yapma(kahraman):
        return metin
    metin = _tarifteki_beden(metin)
    # "one blue eye and one green eye" iki gözdür; tek düğme gözlü oyuncak ayının öteki gözü düşmüştür, alnının ortasında tek göz istenmez
    tek = len(re.findall(r"\beyes?\b", kahraman, re.I)) == 1 and not re.search(r"\bbutton\s+eye\b", kahraman, re.I)
    return TEK_GOZ.sub(lambda m: m[0] if m[2] else f"one single{m[1]} eye in the middle of its face", metin) if tek else metin


def _ozel_ad(kahraman: str) -> set[str]:
    """Tarifin ilk cümlesindeki özel adlar; en baştaki sözcük yalnız ad gibi kullanıldıysa ("Selin is a ...", "Selin, a ...")."""
    ilk = (_cumleler(kahraman) or [""])[0]
    bastaki = re.match(r"(?!(?:He|She|It|They|This|There|A|An|The)\b)([A-ZÇĞİÖŞÜ]\w+)(?=,\s+(?:an?|the|who)\b|\s+(?:is|has|wears|stands)\b|['’]s\b)", ilk)
    return {w.lower() for w in re.findall(r"(?<=\s)[A-ZÇĞİÖŞÜ]\w+", ilk)} | ({bastaki[1].lower()} if bastaki else set()) | {_isiyle_anilan(ilk)[0]} - {""}


_HAL_SOZU = set("tiny small lone lonely tired exhausted weary wounded injured frightened scared determined curious brave".split())
_GENC = re.compile(r"\b(?:young|boy|girl|child|kid|teen\w*|twent(?:y|ies)[\w-]*|(?:1\d|2\d)[- ]years?[- ]old|20s)\b")
_YASLI = re.compile(r"\b(?:old (?:wo)?man|elderly|aged|(?:sixt|sevent|eight)(?:y|ies)[\w-]*|(?:[6-8]\d)[- ]years?[- ]old|[6-8]0s)\b")


def _ozne_isi(kahraman: str, fiil: str, olay: str) -> re.Match | None:
    """Olayın öznesi kahramansa ve ilk işi bu fiillerden biriyse eşleşme."""
    tur = {*_HAYVAN_ADI, "kit", "cub", "pup", "hatchling"} & set(re.findall(r"\w+", _ad_obegi(kahraman).lower()))  # "A small fox kit": "The fox crouches" de odur
    adlar = "|".join(re.escape(a) for a in {_ad(kahraman), *tur, *_ozel_ad(kahraman), "man", "woman", "boy", "girl"} if a)
    m = re.match(rf"(?:[^,]{{1,60}},\s+)?(?:he|she|they|it|(?!(?:an|the|a)?\s*(?:other|second|third|dead)\b)(?:(?P<tanim>the|an?)\s+)?(?P<kim>(?:[\w-]+\s+){{0,3}}?(?:{adlar})))\s+(?:\w+ly\s+|still\s+|now\s+)?{fiil}", olay, re.I)
    if not m or not m["kim"]:       # adamın sahnesinde "She lies on the sofa, his jacket over her": yatan kızdır
        kiz, oglan, zamir = bool(_DISIL.search(kahraman)), bool(_ERIL.search(kahraman)), m and re.search(r"\b(?:he|she|they|it)\b", m[0], re.I)[0].lower()
        return None if m and (zamir == "she" and oglan and not kiz or zamir == "he" and kiz and not oglan) else m
    # Genç kadının sahnesinde "An old woman lies on the bed" başka biridir: belirsiz özne ancak bütün sözleri kahramanın tarifinde geçiyorsa odur
    kim, tarif = m["kim"].lower().split(), kahraman.lower()
    yeni = set(kim) - set(re.findall(r"[\w-]+", tarif)) - _HAL_SOZU
    baska_cins = kim[-1] not in tarif and ((kim[-1] in ("woman", "girl") and re.search(r"\bhis\b", tarif) and not re.search(r"\bhers?\b", tarif))
                                           or (kim[-1] in ("man", "boy") and re.search(r"\bher\b", tarif) and not re.search(r"\bhis\b", tarif)))
    if baska_cins:      # taksi şoförünün (his forties) sahnesinde "The old woman sits in the back seat": başkasıdır
        return None
    yas = {"old", "elderly"} & set(kim) and _GENC.search(tarif) or {"young", "little", "teenage"} & set(kim) and _YASLI.search(tarif)
    return None if yas or (m["tanim"] or "").lower() in ("a", "an") and yeni else m


def yatan_olay(kahraman: str, ozel: str) -> str:
    """Sahnenin ilk olayında kahraman yerde yatıyor ya da yere yığılıyorsa o olay, değilse ""."""
    olay = next(iter(olaylar(ozel)), "")
    if COGUL.match(kahraman) or not _ozne_isi(kahraman, _YATAN, olay) or _KALKAR.search(olay):
        return ""
    # Kuş dalda, yarasa baş aşağı, at ayakta uyur
    obek = _ad_obegi(kahraman)
    tunekte = not _hayvanci(obek) and re.search(rf"\b(?:{'|'.join(HAYVANLAR[0][2].split())}|bird|bat|horse|stallion|mare|foal)\b", obek, re.I)
    return "" if tunekte and _ozne_isi(kahraman, r"sleeps?\b", olay) else olay


_TOKEZLER = re.compile(r"\b(?:trip|stumble|slip|stagger|lose)s?\s+(?:(?:his|her|its|their)\s+(?:balance|footing)\s+|over\s+(?:[\w-]+\s+){1,4}?)?and\s+"
                       r"(?=(?:collapse|crumple|fall|topple)s?\b)|\b(?:\w+ly)\s+(?=(?:collapse|crumple|slump|fall|topple|faint)s?\b)", re.I)
_DUSER = re.compile(r"\b(?:collapse|crumple|slump|fall|topple|faint)(?P<cogul>s?)\s+(?:(?P<yer>on|onto|to|in(?:to)?)\b|(?=face\b))|"
                    r"\b(?:collapse(?P<tek>s?)|fall(?P<asagi>s?)\s+down)(?=\s*[.,])", re.I)


def yatan_ikinci(ozel: str, ikinci: str) -> str:
    """Yan karakter yere düşüyorsa düşmüş hâli: "The rival collapses on the slick track" -> "The rival lies on the slick track". Düşmeden önceki
    ve sonraki hâli aynı karede iki ayrı kişi oluyordu, iki kadrajda da (31 Aralık, film 29). Kahramanınki yatan_olay ile zaten tek."""
    def yatar(m: re.Match) -> str:
        if not (m["yer"] or m[0].lower().startswith(("collapse", "fall")) and m["cogul"] is None):
            return f"lie{m['cogul']} "
        ek = m["cogul"] if m["yer"] else m["tek"] or m["asagi"] or ""
        return f"lie{ek} " + (("in" if m["yer"].lower().startswith("in") else "on") if m["yer"] else "on the ground")

    kisi = ikinci[:1].upper() + ikinci[1:]
    for olay in olaylar(ozel) if ikinci else ():
        for bas in re.finditer(r"^|(?:\b(?:as|while|when|and)|[,;])\s+(?=(?:the|an?)\s)", olay, re.I):
            parca = olay[bas.end():]
            yalin = re.sub(r"\b((?:collapse|fall|topple)s?)\s+down\s+(?=(?:on|onto|to|in(?:to)?)\b)", r"\1 ", _TOKEZLER.sub("", parca), flags=re.I)
            yatik = _DUSER.sub(yatar, yalin, count=1)
            if yatik != yalin and not re.match(rf"{_ZAMIR}\b", parca, re.I) and (yatan_olay(kisi, yalin) or yatan_olay(kisi, yatik) and _DUSER.search(yalin)["asagi"] is not None):
                ozel = ozel.replace(olay, olay[:bas.end()] + yatik, 1)
                break
    return ozel


# "She sets a tiny brass gear into the open watch with a pair of tweezers": saati tutan el yazılmayınca model onu ya masaya koyup bir saat daha çizdi ya da
# üçüncü bir ele tutturdu (31 Aralık, saatçi provası). İki elin işi ayrı yazılınca tek saat, iki el.
_ALET = (r"(?:(?:an?|his|her|the)\s+)?(?:pair\s+of\s+)?(?:(?!(?:and|in|on|of)\b)[\w-]+\s+){0,3}?(?:tweezers|pliers|screwdriver|needle|(?:paint)?brush|knife|scalpel|file|chisel|tool|cloth|"
         r"rag|awl|key|pen|quill|stylus)")
_ELDE_ISLENEN = re.compile(r"\b(?:watch|locket|medallion|compass|ring|bracelet|necklace|brooch|pendant|amulet|music box|figurine|toy|puppet|doll|shoe|mask|cup|bowl|mug|egg|ornament|flute|"
                           r"harmonica|camera|radio|phone|coin|seashell|shell)$", re.I)
_ALETLE = [re.compile(rf"^(?P<kim>He|She|The\s[^,.;]{{2,40}}?)\s+(?P<is>(?:\w+ly\s+)?(?:{isler})(?:e?s)?{ne})\s+(?P<esya>(?:the|his|her)\s+[^,.;]{{2,35}}?)\s+(?P<alet>with\s+{_ALET})(?P<son>[.!]?|[,;].*)$", re.I)
           for isler, ne in ((r"set|place|put|drop|fit|slide|slip|lower|insert|guide|return|fix|press", r"\s+(?:an?|the|one|another|his|her)\s+[^,.;]{2,45}?\s+(?:into|in|inside|onto|on)"),
                             (r"repair|fix|mend|clean|polish|open|paint|carve|engrave|scrape|wipe|brush|adjust|scratch|sand|decorate", ""))]
_YERI_BELLI = re.compile(r"\b(?:hands?|fingers?|hold\w*|grip\w*|clutch\w*|table|desk|bench|workbench|counter|lap|knees?|stand|vise|wall|floor|ground)\b", re.I)
ELLER_KADRAJ = "Close-up, the face and both working hands, raised in front of the chest, fill the frame together and everything below them is outside the frame."
# Bot kamerasız sahneye "Close-up shot, ..., the whole face and both hands in the frame" yazar (#891): "göğsün altı kadraj dışında" sözü masadaki eli dışarıda bırakır.
ELLER_KADRAJDA = {2: "Medium shot, the head, the chest and both working hands fill the frame together and everything below the waist is outside the frame.",
                  YAKIN_YUZ: "Close shot, the face, the shoulders and both working hands fill the frame together and everything below the waist is outside the frame."}
_IKI_ELIN_ISI = re.compile(r"\bin one hand and\b[^.;]*\bin (?:his|her) other hand\b|\bboth hands in the frame\b", re.I)
# Bot iki kişinin sahnesini "Waist-up medium shot, both faces in the frame" diye yazar (#921): "göğsün altı kadraj dışında" sözü uzatılan eşyayı, elleri ve boyu kısa çocuğu keser.
IKILI_KADRAJ = "Medium two-shot from the waist up: exactly two characters in the frame, each of them only once, both whole heads and all their hands visible, everything below the waist is outside the frame."
_IKI_YUZ = re.compile(r"\bboth faces in the frame\b", re.I)


def iki_elle(bas: str, ozel: str) -> str:
    """Avuçta duran eşyaya aletle iş yapan kişinin iki eli: "She holds the open watch in one hand and sets a tiny brass gear into it with a pair of tweezers
    in her other hand". Eşyanın durduğu yer ya da bir el zaten yazılıysa, kahraman insan değilse ya da tek kolluysa dokunulmaz."""
    from otonom_denetci import _insan, adindan_cinsi

    if _insan(bas) != 1 or any(x.search(bas) for x in _TEK_KOL):
        return ozel

    def yaz(c: str) -> str:
        m = next((m for x in _ALETLE if (m := x.match(c))), None)
        if not m or _YERI_BELLI.search(c) or not _ELDE_ISLENEN.search(m["esya"]):
            return c
        kim = m["kim"].lower()
        cins = kim.split()[-1] if kim.split()[-1] in ("man", "boy", "woman", "girl") else adindan_cinsi(bas) if kim.split()[-1] in adlari(bas) else kim
        onun = "his" if cins in ("he", "man", "boy") else "her" if cins in ("she", "woman", "girl") else ""
        return f"{m['kim']} holds {m['esya']} in one hand and {m['is']} it {m['alet']} in {onun} other hand{m['son']}" if onun else c
    return " ".join(map(yaz, _cumleler(ozel)))


def alcak_olay(kahraman: str, ozel: str) -> str:
    """Hayvan kahramanın yere yakın ilerlediği ya da çömeldiği ilk olay, değilse ""."""
    olay = next(iter(olaylar(ozel)), "")
    return olay if _hayvan(kahraman) and not COGUL.match(kahraman) and _ozne_isi(kahraman, _ALCAK, olay) and not re.search(
        r"\b(?:then|before|and|but)\s+(?:\w+ly\s+)?(?:rises?|stands?|leaps?|jumps?|springs?|pounces?|runs?|flies|takes?\s+off)\b|"
        r"\b(?:up|along|across|on|onto|in|into)\s+(?:an?|the|its|his|her)\s+(?:[\w'’-]+\s+){0,3}(?:branch|wall|trunk|tree|ceiling|rope|wire|shoulder|arm|hand|finger|lap|back|"
        r"roof|rooftop|ridge|ledge|(?:window)?sill|shelf|beam|rafter)s?\b", olay, re.I) else ""


# "The robin rises into the air": portresinde duran kuş havada da kanatları kapalı, asılı gibi çizildi. Tarifteki "wings folded against its body" de
# (senaryoda ejderhaya ve kartala yazılıyor) uçan karede kalıyordu (27 Aralık).
_KANATLI = re.compile(rf"\b({'|'.join(sorted(set(HAYVANLAR[0][2].split()) - {'penguin', 'rooster', 'hen', 'peacock', 'chicken', 'chick', 'duckling', 'ostrich', 'emu'}))}|bird|finch|swallow|wren|canary|nightingale|"
                      r"kingfisher|jay|bat|dragon|phoenix|griffin|pegasus)(?:\s+(?:hatchling|fledgling|chick|mother|father|king|queen|guardian|spirit))?$", re.I)
_UCUS = (r"(?:fl(?:y|ies|ying)|soar(?:s|ing)?|glid(?:es?|ing)|hover(?:s|ing)?|swoop(?:s|ing)?|circl(?:es?|ing)\s+(?:\w+\s+)?(?:above|over|overhead|high|in the (?:air|sky))|"
         r"(?:beats?|beating|flaps?|flapping)\s+(?:its|his|her|both)\s+(?:\w+\s+)?wings|(?:takes?|taking)\s+(?:off|flight|wing|to the (?:air|sky))|lifts?\s+off|"
         r"(?:rises?|rising|lifts?|climbs?|climbing|shoots?|bursts?|springs?|leaps?|launch(?:es)?|flutters?|fluttering)\s+(?:itself\s+)?(?:up\s+|high\s+|straight\s+)?"
         r"(?:into|through|in)\s+the\s+(?:[\w-]+\s+){0,2}(?:air|sky|wind|mist|clouds?|rain))\b")
UCAN = " The {} is in full flight, both wings spread wide open."
# "The diver swims toward the ship": dalgıç ana görseldeki gibi ayakta durdu, paletinin biri kumda kaldı. Bu cümleyle iki tohumda da gerçekten yüzdü (28 Aralık)
YUZEN = "The {} is swimming, seen from the side: the body lies level in the open water, high above the bottom, both legs stretched out behind."
_YUZUS = r"(?:swims?|is swimming|dives?|is diving|kicks (?:up|down|toward|towards|through)|glides?)\b"
_AYAKTA = re.compile(r",?\s*\bstanding on (?:its |his |her )?(?:two |both )?(?:[\w-]+ ){0,2}(?:feet|legs|talons|claws)\b", re.I)
_KAPALI_KANAT = re.compile(r"\bwings\s+(?:folded|tucked|closed|pressed)(?:\s+(?:\w+ly\s+)?(?:against|along|on|over|at|to)\s+(?:its|his|her)\s+(?:body|back|sides?))?", re.I)


def yuzen_insan(bas: str, ozel: str) -> str:
    """Suyun altındaki insan sahnenin ilk olayında yüzüyorsa adı, değilse "". Yüzeyde yüzen ve denizkızı sayılmaz."""
    from otonom_denetci import _insan
    if COGUL.match(bas) or _insan(bas) != 1 or not re.search(r"\b(?:underwater|undersea|seabed|sea ?floor|ocean floor|coral|reef|kelp|sunken|(?:beneath|below|under) the (?:surface|waves|water|sea|ocean))\b", f"{bas} {ozel}", re.I):
        return ""
    return _ad(bas) if _ozne_isi(bas, _YUZUS, next(iter(olaylar(ozel)), "")) else ""


# "He runs up the steep wooden stairs": merdiven arkada yükseliyor, kişi kameraya doğru iniyordu (kurye, fener bekçisi). "Seen from the side:
# the steps rise ..." ikide bir tuttu, kamerayı tepeye koymak hiç tutmadı; merdivenin kareyi çaprazlama kestiği yazılınca iki filmde de
# yüzü yandan görünerek çıktı (28 Aralık).
MERDIVEN = ("Side view of the staircase: it rises as a diagonal from the lower {0} corner to the upper {1} corner of the frame. The {2} climbs it toward the "
            "upper {1}, the face in profile, the front foot on a higher step.")
_CIKIS = (r"(?:[^.;]{1,60}?,?\s+(?:and|then)\s+(?:\w+ly\s+)?)?(?:(?:runs?|climbs?|walks?|sprints?|races?|rushes|trudges?|hurries|staggers?|stumbles?|"
          r"dashes|bounds?|strides?|charges?|march(?:es)?|scrambles?|leaps?|goes|creeps?|sneaks?|tiptoes?|plods?|limps?|jogs?|storms?|heads?)\s+"
          r"(?:\w+ly\s+|back\s+|straight\s+)?up(?!\s+to\b)|climbs|ascends|(?:carries|hauls|drags|lugs|brings)\s+[^.;,]{1,40}?\s+up(?!\s+to\b))\s+"
          r"(?:(?:the|a|an|his|her|its|those|these|some)\s+)?(?:(?!(?:down|spiral|winding|to|toward|towards|from|over|past|onto|into)\b)[\w-]+,?\s+){0,4}?"
          r"(?:stairs|steps|stairway|staircase|stairwell)\b")
_ARDINDAN = re.compile(r"\bspiral\b|\b(?:from|follow\w*|camera|moving|tracking|close) behind\b|\bover[- ]the[- ]shoulder\b|\bfollow(?:s|ing)? (?:him|her)\b", re.I)
_ONUNDEN = re.compile(r"\b(?:moving|tracking|pulling|dollying|gliding|retreating|travell?ing|walking)\s+(?:back(?:wards?)?\s+)?(?:in front|ahead)\s+of\s+(him|her|it)\b", re.I)


def merdiven_cikan(bas: str, ozel: str, son: str = "", ikinci: str = "") -> str:
    """Tek başına merdiven çıkan insan kahramanın adı; geniş ya da boydan planda değilse, arkadan ya da tepeden çekiliyorsa,
    merdiven sarmalsa ya da sudan çıkıyorsa ""."""
    from otonom_denetci import _insan
    if ikinci or COGUL.match(bas) or _insan(bas) != 1 or not _ozne_isi(bas, _CIKIS, next(iter(olaylar(ozel)), "")):
        return ""
    no = _kadraj_no(tek_olcek(ozel, bas), bas)
    if no is not None and no < TAM_BOY or _ARDINDAN.search(ozel) or GIZLI_ALT.search(ozel) or yuksek_aci(bas, ozel, son) or _kalabalik(ozel, bas)[0]:
        return ""
    return _ad(bas)


def merdiven_kamerasi(bas: str, ozel: str, son: str = "", ikinci: str = "") -> str:
    """Merdiveni yandan çizilen sahnede kamera kişinin önünde geri gitmez, yanında yükselir."""
    return _ONUNDEN.sub(r"moving up beside \1", ozel) if merdiven_cikan(bas, ozel, son, ikinci) else ozel


def ucan_kus(bas: str, ozel: str, ikinci: str = "") -> str:
    """Sahnenin ilk olayında uçan kuşun ya da ejderhanın adı, uçan yoksa ""."""
    olay = next(iter(olaylar(ozel)), "")
    for tarif in (bas, ikinci):
        # "the messenger, a white pigeon": ne olduğu virgülden sonra yazar
        if COGUL.match(tarif) or not (tur := _KANATLI.search(_ad_obegi(tarif)) or _KANATLI.search(_ad_obegi(re.sub(r"^the\s[^,]+,\s+(?=an?\s)", "", tarif)))):
            continue
        adlar = "|".join(re.escape(x) for x in {_ad(tarif), tur[1].lower(), *_ozel_ad(tarif)} if x)
        if (m := re.search(rf"\b({adlar})\s+(?:\w+ly\s+)?{_UCUS}", olay, re.I)) or tarif == bas and _ozne_isi(bas, _UCUS, olay):
            return m[1].lower() if tarif != bas and m[1].lower() in adlari(tarif) else _ad(tarif)
    return ""


# "The owl pulls the rope", "touching the mirror": kuşun göğsünden tüylü bir kol ve el çıktı (baykuş ve kartal, on karede on). "It holds things only in
# its beak" ya da "uses only its beak to pull the rope" yetmedi, eli çizdiren fiilin kendisi; eşyanın gagada durduğu yazılınca çıkmadı (28 Aralık).
_KUS_ISI = {"dokun": "touch tap stroke knock ring", "tut": "hold grip grasp clutch grab pick lift raise carry offer take catch dig", "cek": "pull tug drag haul", "koy": "place lay put", "it": "push press"}
_KUS_ISI = {f: (tur, kok, f.endswith("ing")) for tur, kokler in _KUS_ISI.items() for kok in kokler.split() for f in (
    "carries" if kok == "carry" else kok + ("es" if kok.endswith(("h", "ss")) else "s"),
    (kok[:-1] if kok[-1] == "e" else kok + kok[-1] if kok in ("grip", "tug", "drag", "put", "grab", "tap", "dig") else kok) + "ing")}
_KENDI_KANADI = re.compile(r"\b(?:steadies|holds|cradles|supports|clutches|grips|presses)\s+(?:its|his|her)\s+(?:[\w-]+\s+){0,2}wings?\b(?!\s+(?:out|wide|open|up|toward|towards|over|around|against|to)\b)", re.I)
_KUS_NESNESI = (r"(?!(?:and|on|onto|in|into|to|toward|towards|from|with|at|out|over|across|through|against|up|down|(?<!his )(?<!her )(?<!['’]s )back|open|shut|closed|loose|free|off|away|under|beside|near|"
                r"before|one|again|until|for)\b)[\w'’-]+")
_KUSUN_ISI = re.compile(
    rf"(?P<nasil>\b\w+ly\s+)?\b(?P<fiil>{'|'.join(_KUS_ISI)})\s+(?:up\s+|(?<!lays )(?<!laying )(?:at|on)\s+)?(?P<nesne>(?:the|an?|one|two|both|his|her|another|its(?!\s+(?:own\s+)?(?:[\w-]+\s+){{0,2}}{_UZVU}\b))(?!\s+(?:own\s+)?(?:[\w-]+\s+){{0,2}}"
    # "raises one wing", "places a foot on the stone": kuşun kendi uzvu eşya değildir ("treasure chest" ve "silver feather" eşyadır)
    r"(?:wings?|wingtips?|foot|feet|legs?|paws?|forepaws?|claws?|talons?|tail|ears?|head|neck|beak|bill|muzzle|snout)\b)\s+"
    # Sözler arasındaki boşluk zorunlu: "\s*" iken "carries the extraordinarily beautiful letter!" cümlesinde arama hiç bitmiyordu
    rf"{_KUS_NESNESI}(?:\s+{_KUS_NESNESI})*?"
    r"(?:\s+of\s+(?:the|an?|its|his|her)\s+(?:[\w-]+\s+){0,2}?[\w-]+)?|it|them)(?=\s*[,.;:!?]|\s*$|\s+" rf"(?!{_KUS_NESNESI})" r"(?:and|on|onto|in|into|to|toward|towards|from|with|at|out|over|across|through|against|up|"
    r"down|back|open|shut|closed|loose|free|off|away|under|beside|near|before|one|again|until|for)\b)", re.I)
_TUNEK = re.compile(r"\b(?:branch|bark|trunk|ledge|edge|rock|stone|cliff|rail|railing|fence|beam|girder|roof|perch|wall|post|pole|mast|wire|cable|ground)\s*$", re.I)     # pençeyle tutunulan yer
_IPLE = re.compile(r"\b(sled|sledge|sleigh|toboggan|cart|wagon|wheelbarrow|boat|rowboat|raft|canoe|crate|trunk|barrel|log|suitcase)\s*$", re.I)     # gagaya sığmaz: kızak hiç çizilmedi
_YOKUS = re.compile(r"\s*(?:up|down|into|through)\s+(?:the|a|an|its)\s+(?:[\w-]+\s+){0,2}?(?:hill|slope|path|road|street|trail|ramp|stairs?|steps|staircase|beach|bank|dune|mountain|snow|forest|woods)\b", re.I)
# "The tip of its beak touching his shoulder": baykuş dört karenin ikisinde oğlanın elini tüylü bir elle tuttu; başını omzuna koyunca çıkmadı (28 Aralık).
_KISININ = re.compile(r"(?P<kim>his|her|the\s+(?:[\w-]+\s+){0,2}?[\w-]+(?=['’]s))(?:['’]s)?\s+(?:(?!and\b)[\w-]+\s+)?(?:(?P<ust>shoulder|arm|hand|knee|lap|back)|cheek|face|head|forehead|chin|hair|chest|neck)$", re.I)
_OMZUNA = re.compile(r"\b(?:touch(?:es|ing)|tap(?:s|ping)|strok(?:es|ing))\s+(?P<kim>him|her|the\s+(?:[\w-]+\s+){0,2}?[\w-]+)\s+on\s+(?:the|his|her)\s+"
                     r"(?P<yer>(?:left\s+|right\s+)?(?:shoulder|arm|hand|knee|back|cheek|face|head|forehead|chest|neck))\b", re.I)
# "The owl opens the heavy wooden door": kapıya insan kolu uzandı. Kitap ve kutu kapağı açarken kol çıkmadı (28 Aralık).
_KAPIYI = re.compile(r"\b(?:(?P<ac>open)|clos|shut)(?P<ek>e?s|t?ing)\s+(?P<ne>(?:the|an?|one|his|her|its)\s+(?:(?!(?:and|to|of|with|in|on)\b)[\w'’-]+\s+){0,4}?(?:doors?|gates?|hatch|shutters?|windows?)"
                     r"(?!\s+(?:handle|knob|latch|bell|key)\b)(?:\s+of\s+(?:(?:the|an?|its|his|her)\s+)?(?:[\w-]+\s+){0,2}?[\w-]+(?=\s*[,.;]|\s*$|\s+(?:and|to|as|with|while|for)\b))?)", re.I)
_UZERINDE = re.compile(r"\b(?:perch|sit|land|settl|rest|ride|riding|stand|alight)\w*\b[^.,;]*\b(?:on|onto)\s+(?:his|her|the\s+(?:[\w-]+\s+){0,3}?[\w-]+['’]s)\s+(?:[\w-]+\s+){0,2}?"
                       r"(?:shoulder|arm|forearm|hand|glove|wrist|fist|lap|knee|back|head)\b", re.I)
_SOYUT = re.compile(r"\b(?:gaze|breath|attention|balance|pose|position|alarm|cry|call|silence|moment|line|scent|ground|floor|earth|air|sky|horizon|light|sunlight|moonlight|shadows?|wind|mist|pace|speed|chase|watch|song|tune|weight|promise|secret|hope|courage|"
                    r"fog|snow|water|dust|flight)\s*(?:$|of\b)", re.I)                      # "holds the pose", "touches the ground": gagaya bir şey konmaz
_ALINMAZ = re.compile(r"\b(?:steps?|turns?|place|seat|cover|shelter|shape|rest|break|chance|risk|care|part|side|eyes?|glimpse|sight|look|glance|lead|aim|notice|stand|bow|nap|dive|leap|hop|dip|bath|sip|time|form|"
                      r"path|route|road|way|current|breeze|draft|updraft|thermal|hint|sound|smell|drift|corner|stairs|spot|post|perch|control|charge)\b", re.I)         # "takes a step", "catches his eye"
_BASKA_OZNE = re.compile(r";|,?\s+(?:(?:while|as|when|until|because|so|where|who|which|that)\b|and\s+(?:the|an?|his|her|its|he|she|they|it)\b)", re.I)
# "The owl watches the boy holding a key": iş oğlanındır, anahtar baykuşun gagasına geçiyordu (28 Aralık).
_ING_ADI = (r"(?:(?:\w*thing|(?:ear|sp|st|her|offsp|shoest)?ring|bring|king|viking|wing|swing|sing|sling|cling|fling|sting|(?:duck|gos|sib|sap|dar|ster|hatch|nest|fledg|dwel)ling|dwelling|morning|evening|ceiling|railing|clothing|lightning|wedding|"
            r"stocking|pudding|feeling|awning|clearing|lining|coating)\b|(?:building|painting|drawing|opening|landing|crossing|carving|engraving|marking|writing|warning|meeting|covering)\b(?!\s+(?:the|an?|his|her|its|their)\b))")
_ISI_VAR = rf"\s+(?:\w+ly\s+)?(?!{_ING_ADI}\b)[a-z]+ing\b"
_KIM = rf"(?:the|an?|his|her|their|one|two|three|another)(?:\s+(?!(?:the|an?|his|her|its|their|and|or|of|to|in|on|at|with|from|by|for)\b)(?!(?!{_ING_ADI}\b)[\w-]+ing\b)[\w'’-]+){{1,5}}?"
_BASKASININ = re.compile(rf"\s(?P<gorur>(?:watch|see|hear|notice|spot|follow|find|spi)(?:e?s|ing)\s+|(?:look|star|gaz|listen|glanc|peer)(?:e?s|ing)\s+(?:\w+\s+)?(?:at|to|toward|towards)\s+)?"
                         rf"(?P<kim>him|her|them|(?:some|any|every|no)(?:one|body)|{_KIM})(?={_ISI_VAR})", re.I)
# "Keeps holding the key", "starts to pull the rope": yüklem değişince "The owl keeps with both wings folded" kalıyordu.
_CEKIM = {f: s for kok in [*dict.fromkeys(kok for _, kok, _ in _KUS_ISI.values()), *"give hand pass deliver bring offer throw toss show open close shut point wave".split()] for s in [
    "carries" if kok == "carry" else kok + ("es" if kok.endswith(("h", "ss")) else "s")] for f in (
    kok, (kok[:-1] if kok[-1] == "e" else kok + kok[-1] if kok in ("grip", "tug", "drag", "put", "grab", "tap", "dig", "shut") else kok) + "ing")}
_BASLAR = re.compile(rf"\b(?:(?:keeps|starts|begins|continues|is)\s+(?P<nasil>(?:\w+ly|still)\s+)?(?P<f>{'|'.join(f for f in _CEKIM if f.endswith('ing') and f != 'bring')})|"
                     rf"(?:starts|begins|continues)\s+to\s+(?P<nasil2>\w+ly\s+)?(?P<f2>{'|'.join(f for f in _CEKIM if not f.endswith('ing') or f == 'bring')}))\b", re.I)
_UZVUYLA = re.compile(r"\bits\s+feathered\s+shoulder\b|\b(?:with|in|of|by|between|on|onto|under|against)\s+(?:its|his|her|both|two|one)\s+(?:[\w-]+\s+){0,3}(?:beak|bill|talons?|claws?|feet|foot|legs?|head|chest|breast|body|belly|"
                      r"wings?|wingtips?|back|neck|shoulders?)\b", re.I)
# "The eagle gently places the boy on a ledge": kartal çocuğun elini insan koluyla tuttu; çocuk zaten orada, yanında durunca iki tohumda da düzeldi.
_KUS_KISIYI = re.compile(r"\b(?:(?P<koyar>places|puts|lays|sets|lowers)|steadies|supports|shelters)\s+(?P<kim>him|her|(?:the|his|her|a)\s+(?:[\w-]+\s+){0,2}?[\w-]+)(?:\s+down)?"
                         r"(?P<yer>\s+(?:on|onto|in|into|at|near|beside)\s+(?:the|a|an|his|her|its)\s+[^,;.]+)?(?=\s*(?:[,;.]|$))", re.I)
# "The owl gives the letter to the boy": baykuş mektubu göğsünden çıkan iki tüylü elle uzattı; yanında durup gagasında tutunca çıkmadı (28 Aralık).
_VERILEN = (rf"(?:the|an?|one|two|another|his|her|its(?!\s+(?:own\s+)?(?:[\w-]+\s+){{0,2}}{_UZVU}\b))(?:\s+(?!(?:and|to|from|with|in|into|on|onto|at|over|as|back|while|before|after|for|through|"
            r"nod|look|glance|stare|gaze|cry|call|hoot|screech|squawk|croak|caw|chirp|shake|wink|blink|nudge|push|pull|tug|smile|sigh|start|shudder|shiver|peck|tap|jump|leap|flap|flutter|wave|hint|sign|"
            r"signal|time|life|name|chance|way|shove|kiss|hug|bow|warning|news|strength|comfort|warmth|order|command|salute|tilt|answer|reply|idea|direction|ride|lift)\b)[\w'’-]+){1,6}?")
_ALAN = r"(?:him|her|them|(?:the|his|her|an?)(?:\s+(?!(?:to|of|back|over|with|in|on|from|and|the|an?|his|her|its)\b)[\w-]+){1,4}?)"
# "The owl points at the watchtower": göğsünden parmağını uzatan bir kol çıktı (28 Aralık).
_GOSTERIR = re.compile(r"\b(?:\w+ly\s+)?point(?:s|(?P<ek>ing))\s+(?:at|to|toward|towards)\s+(?P<ne>(?:the|an?|his|her|its|their|one)\s+[^,.;]+?)(?=\s*(?:[,.;]|$)|\s+(?:and|as|while)\b)", re.I)
# "Waves goodbye to the boy": baykuş insan avucunu kaldırdı (28 Aralık).
_EL_SALLAR = re.compile(r"\b(?:\w+ly\s+)?wav(?:es|(?P<ek>ing))(?=\s*(?:[,.;]|$)|\s+(?:and|at|to|as|while|back|goodbye|good-bye|hello|farewell|once|twice)\b)[^,.;]*?(?=\s*(?:[,.;]|$)|\s+(?:and|as|while)\b)", re.I)
_TASINIR = re.compile(r"\b(?:maps?|letters?|scrolls?|photo(?:graph)?s?|pictures?|drawings?|keys?|rings?|coins?|books?|pages?|cards?|notes?|tickets?|feathers?|shells?|compass|medallion|amulet|necklace|pebbles?|gems?|flowers?)$", re.I)
_KUS_VERIR = re.compile(rf"\b(?:\w+ly\s+)?(?:gives|giving|hands|handing|passes|passing|delivers|delivering|brings|bringing|offers|offering|throws|throwing|tosses|tossing|(?P<gosterir>shows|showing))\s+(?:(?P<kime>{_ALAN})\s+(?:back\s+)?(?P<ne>{_VERILEN})(?:\s+back)?|"
                        rf"(?P<sey>{_VERILEN}|it|them)\s+(?:back\s+|over\s+)?to\s+(?P<kisi>{_ALAN}))(?=\s*[,.;]|\s*$|\s+(?:and|as|while|before|then|on|in|at|from|with|near|by|under|beside|through|across)\b)", re.I)
_UCUYOR = re.compile(r"\b(?:flight|mid-?air|airborne|fl(?:ies|ying)|soar\w*|glid(?:es|ing)|swoop\w*|hover\w*|in the (?:air|sky))\b", re.I)


def _gagayla(m: re.Match, cumle: str, once: str, kapali: str, kendi: bool, uzerinde: bool = False) -> str:
    """Kuşun eşyaya yaptığı işin yeni yazımı. once: cümlenin fiilden önceki kısmı; kendi: kanatlarının kapalı olduğu orada yazıyor; kapali: boşsa
    cümle kanatlarını açtırıyor, kapalı yazılmaz; uzerinde: kuş dokunduğu kişinin omzunda, kolunda."""
    from otonom_denetci import _insan

    tur, kok, surer = _KUS_ISI[m["fiil"].lower()]
    kalan, nesne = cumle[m.end():].rstrip(" ."), re.sub(r"\s+(?:tight|hard|\w+ly)$", "", m["nesne"].strip())
    if tur == "tut" and _KISININ.match(nesne):                              # "holds his hand": elini gagasına almaz, başını koyar
        tur, kalan = "dokun", ""
    if tur == "tut" and re.match(r"\s*(?:off|from|out of)\b", kalan) or tur in ("cek", "tut") and kalan.strip() in ("up", "down", "free", "loose") or tur == "cek" and kalan.strip() in ("away", "back"):
        kalan = ""                                                          # "picks up the key from the stone": anahtar artık gagada
    if tur == "cek" and (m := re.match(r"\s*(?:up|down|into|through)\b", kalan)) and not _YOKUS.match(kalan):
        kalan = ""                                                          # "pulls the bucket up the well": çıkan kova, kuş değil
    zamir, kapi = nesne.lower() in ("it", "them"), nesne.partition(" of ")[0].split()[-1]
    yari = (tur in ("it", "cek") or re.search(r"\b(?:door|gate|hatch|shutters?)$", nesne, re.I)) and (m := re.match(r"\s*(open|shut|closed)\b", kalan)) and (
        f"{nesne if zamir else f'the {kapi}'} {'standing half open' if m[1].lower() == 'open' else 'closed'}{kalan[m.end():]}")
    if tur == "tut" and not yari:
        kalan = re.sub(r"^\s*(?:open|shut|closed)\b", "", kalan)
    agizda = f"holding {nesne} in its beak" if zamir else f"{nesne} held in its beak"
    if tur == "cek" and (buyuk := _IPLE.search(nesne)):
        agizda = f"{nesne} in front of it, the pull rope of the {buyuk[1]} held in its beak"
    isi = {"dokun": f"the tip of its beak touching {nesne}{kalan}", "tut": f"{agizda}{kalan}",
           "cek": f"{agizda}{kalan}", "it": f"the tip of its beak touching {nesne}{f' as it slides{kalan}' if kalan else ''}",
           "koy": f"laying {nesne}{kalan} with its beak"}[tur]
    kisi = _KISININ.match(nesne) if tur == "dokun" and not kalan else None
    if kisi and kisi["kim"].lower() not in ("his", "her") and not _insan(kisi["kim"]):
        kisi = None                                                         # atın sırtına başını koyamaz
    if kisi:
        isi = f"its head {'lowered onto' if kisi['ust'] else 'resting against'} {nesne}"
    if yari:                                                                # alnını dayayınca ön ayak, kapının kenarını gagasına alınca kol çıktı
        isi = f"its feathered shoulder against {nesne}, {yari}"
    ile, ek = (f" with {kapali}", f", {kapali}") if kapali else ("", "")
    egilir = f"{'steps backward' if tur == 'cek' else 'leans forward'}{ile}"
    if kendi:                                                               # "It steadies its broken wing, touching the mirror"
        once = once.replace(f"keeps {kapali}", f"bends down with {kapali}" if tur == "koy" else egilir if tur != "tut" else f"stands with {kapali}", 1)
    if surer or once.split()[-1:] == ["and"]:
        return f"{re.sub(r',?( and)?,?$', '', once.rstrip())}{'' if kendi else ile}, {isi}"
    yol = re.match(r"\s*(?:(?:across|along|to|toward|towards|into|down|up|past|through)\s(?!\s*(?:the\s+(?:air|sky|clouds?)|over)\b)|(?:away|back)\b)", kalan)
    if (kok in ("carry", "take") or tur == "cek") and yol:                             # "carries the lantern" zırhlı kartala iki insan kolu taktı
        return f"{once}{'walks' if tur == 'tut' else 'steps backward'}{kalan}{'' if kendi else ile}, {agizda}"
    if tur == "tut":
        return f"{once}stands{ile}, {isi}" if ek else f"{once}holds {nesne} in its beak{kalan}"
    if tur == "koy":
        return f"{once}bends down{ile} and lays {nesne}{kalan} with its beak"
    if yari:
        return f"{once}leans its feathered shoulder against {nesne}{ile}, {yari}"
    if kisi and not kendi and not uzerinde:
        return f"{once}stands beside {dict(his='him', her='her').get(kisi['kim'].lower(), kisi['kim'])}{ile}, {isi}"
    return f"{once}{egilir}, {isi}"


def _calar(m: re.Match) -> bool:
    """"Knocks on the door", "rings the bell", "digs the key out of the snow" gagayla yapılır; "knocks the glass over", "rings the alarm", "digs a hole" değil."""
    kok, ara = _KUS_ISI[m["fiil"].lower()][1], m.string[m.end("fiil"):m.start("nesne")]
    return {"knock": re.search(r"\b(?:on|at)\s+$", ara), "ring": re.search(r"\b(?:door)?bells?\b", m["nesne"], re.I),
            "dig": re.search(r"\bup\b", ara) or re.match(r"\s*(?:out|from|up|free|loose)\b", m.string[m.end():])}.get(kok, True)


def _kapiyi_iter(cumle: str) -> str:
    """"Opens the door" yerine "pushes the door open": eli olmayan hayvan kapıyı iter."""
    return _KAPIYI.sub(lambda m: f"push{'ing' if m['ek'].endswith('ing') else 'es'} {m['ne']} {'open' if m['ac'] else 'closed'}", cumle, count=1)


def _obek_sonu(cumle: str, bas: int) -> int:
    """Yan cümle ("..., sealing the new destiny") yerinde kalsın diye işin bittiği yer."""
    return bas + m.start() if (m := re.search(r"[,.]|\s+and\b", cumle[bas:])) else len(cumle)


def _gagayla_verir(cumle: str, kapali: str, kendi: bool, alan: str = "", agiz: str = "beak") -> str:
    """Hayvan bir şeyi birine veriyorsa işin yeni yazımı, vermiyorsa "". alan: sahnedeki öteki karakterin adı; ötekiler _gagayla ile aynı."""
    from otonom_denetci import _insan

    if not (m := _KUS_VERIR.search(cumle)):
        return ""
    kime, ne, bas = m["kime"] or m["kisi"], m["ne"] or m["sey"], m.start()
    if m["gosterir"] and not _TASINIR.search(ne):                           # "shows him the hidden door": gagaya alınmaz
        return ""
    if kime.lower() not in ("him", "her", "them") and not _insan(kime) and kime.lower() != f"the {alan}" or _SOYUT.search(ne) or _insan(re.sub(r".*['’]s\s", "", ne)):
        return ""
    if ne.lower() in ("it", "them") and (alir := _KUSUN_ISI.search(cumle[:bas])) and _KUS_ISI[alir["fiil"].lower()][0] == "tut":
        ne, bas = alir["nesne"].strip(), alir.start()                       # "picks up the key and gives it to the boy"
    once, kalan = cumle[:bas], cumle[m.end():].rstrip(" .")
    if m["kime"] and re.match(r"\s*(?:(?:from|with)|(?:in|on)\s+an?)\b", kalan):
        ne, kalan = ne + kalan, ""                                          # "a letter from the king", "a key on a string"
    agizda = f"holding {ne} in its {agiz}" if ne.lower() in ("it", "them") else f"{ne} held in its {agiz}"
    if kendi:
        return f"{re.sub(r',?( and)?,?$', '', once.rstrip()).replace(f'keeps {kapali}', f'stands with {kapali}', 1)}, {agizda}{kalan}"
    ile = f" with {kapali}" if kapali else ""
    if once.split()[-1:] == ["and"] or once.rstrip().endswith(","):         # "hops closer and gives him the letter"
        return f"{re.sub(r',?( and)?,?$', '', once.rstrip())}{ile if agiz == 'beak' else ''}, {agizda}{'' if m['kisi'] else kalan}"
    yer, son = (kalan, "") if m["kisi"] else ("", kalan)
    return f"{once}stands beside {kime}{yer}{ile}, {agizda}{son}"


def _kendi_isleri(bas: str, ozel: str, ikinci: str = "", yanda: bool = False) -> list[tuple[str, str, str]]:
    """Hayvanın (bas) öznesi olduğu olaylar: (cümle, ondan önceki baş, hayvanın yaptığı). yanda: hayvan ikinci karakter, `ikinci` kahraman."""
    from otonom_denetci import _insan

    # "The boy holds the owl": hayvanın adından önceki sözler sıfattır; başka tanımlık varsa özne odur, yoksa çocuğun kanatları olur, baykuşu gagasıyla tutardı
    # "The bird holds a key", "the animal pulls the rope": yanında başka hayvan yoksa odur, varsa yalnız kuşa "the bird" denir
    genel = ({"bird"} if _KUS_ADI & {_ad(bas)} and not _KUS_ADI & {_ad(ikinci)} else set()) | (set() if canli_hayvan(ikinci) else {"animal", "creature"})
    adi = rf"(?:the\s+)?(?:(?!(?:the|an?|his|her|their|its|one|two|both)\b)[\w-]+\s+){{0,3}}?(?:{'|'.join(re.escape(x) for x in {_ad(bas), *adlari(bas), *_ozel_ad(bas), *genel} if x)})"
    zamir = "" if yanda and not _insan(ikinci) else "it|" if ikinci else "it|he|she|"         # köpeğin yanındaki kuşta "it" köpektir
    ozne, isler = re.compile(rf"(?:[^,]{{1,60}},\s+)?(?:{zamir}{adi})\s+", re.I), []
    for cumle in olaylar(ozel):
        # "The boy kneels and the owl touches his shoulder": hayvanın işi yan cümlede
        yan = None if ozne.match(cumle) else re.search(rf"\b(?:and|while|as|when|then|but|until)\s+(?={adi}\s+\w)", cumle, re.I)
        on, c = (cumle[:yan.end()], cumle[yan.end():]) if yan else ("", cumle)
        # "She crouches and holds her hand out, the duckling climbs onto her palm": virgülden önceki iş insanındır, kızın kolları kanat oluyordu (1 Ocak)
        if _insan(ikinci) and (b := re.match(rf"((?:he|she|they|(?:the|an?)\s+(?:[\w-]+\s+){{0,2}}?(?:{'|'.join(re.escape(x) for x in {_ad(ikinci), *adlari(ikinci)} if x)}))\s+[^,]+,\s+)(?={adi}\s+\w)", c, re.I)):
            on, c = on + b[1], c[b.end():]
        if ozne.match(c):
            isler.append((cumle, on, c))
    return isler


_KAC_KEZ = re.compile(r"(\b(?:knock|tap|ring)(?:s|p?ing)\b[^,.;]*?)\s+(?:once|twice|again|(?:two|three|four|five|several|many|a\s+few)\s+times)(?=\s+(?:on|at|and)\b|\s*(?:[,.;]|$))", re.I)


def _kendi_sozu(c: str, insan: str = "") -> tuple[str, str]:
    """Cümlenin hayvana ait yarısı ile kalanı: "The owl watches the boy" + " holding a key". insan: sahnedeki öteki karakterin tarifi."""
    from otonom_denetci import _insan

    sinir = m.start() if (m := _BASKA_OZNE.search(c)) else len(c)
    # "The lion leaps at him, he holds it off with his round shield": virgülden sonraki özne insandır, adam dört ayak üstüne inip kalkanı ağzıyla tutuyordu (1 Ocak)
    if _insan(insan) and (m := re.search(rf",\s+(?:he|she|they|the\s+(?:[\w-]+\s+){{0,2}}?(?:{'|'.join(re.escape(x) for x in {_ad(insan), *adlari(insan)} if x)}|man|woman|boy|girl|child))\s+[a-z]", c[:sinir], re.I)):
        sinir = m.start()
    baska = next((m.end() for m in _BASKASININ.finditer(c, 0, sinir) if m["gorur"] or not re.match(r"(?:the|an?|his|her|their|one|two|three|another)\s", m["kim"], re.I) or _insan(m["kim"])), 0)
    kalan = c[baska or sinir:]          # "knocks three times on the door": karede sayı olmaz, gagası kapıdadır
    return (_BASLAR.sub(lambda m: (m["nasil"] or m["nasil2"] or "") + _CEKIM[(m["f"] or m["f2"]).lower()], _KAC_KEZ.sub(r"\1", c[:baska or sinir])),
            kalan if baska or kalan[:1] in ("", ",", ";") else f",{kalan}")


def kusun_isi(bas: str, ozel: str, son: str = "", ikinci: str = "", yanda: bool = False) -> str:
    """Gerçekçi filmde kuş kahraman dokunduğunu, tuttuğunu, çektiğini gagasıyla yapar, kanatları kapalı durur. Uçan, işini pençesiyle yapan ve
    birini taşıyan kuşun sahnesi aynen döner. yanda: kuş (bas) sahnenin ikinci karakteri, `ikinci` kahraman."""
    from otonom_denetci import _insan

    if COGUL.match(bas) or not re.search(r"\bfeathers\b", gercek_beden(bas, son)) or ucan_kus(bas, ozel, ikinci) or any(
            _UCUYOR.search(c) and not re.search(r"\b(?:camera|shot|drone|lens)\b", c, re.I) for c in _cumleler(ozel)):
        return ozel
    ad = _ad(bas)
    kapali = f"both {'flippers' if ad == 'penguin' else 'wings folded'} at its sides"
    for cumle, on, c in _kendi_isleri(bas, ozel, ikinci, yanda):
        if _UZVUYLA.search(c):
            continue
        sade, kalan = _kendi_sozu(c, ikinci)
        ilk = _KENDI_KANADI.sub(f"keeps {kapali}", sade, count=1)
        kendi = ilk != sade
        if m := _OMZUNA.search(ilk):                                        # "taps him on the shoulder"
            kimin = {"him": "his", "her": "her"}.get(m["kim"].lower(), f"{m['kim']}'s")
            ilk = f"{ilk[:m.start('kim')]}{kimin} {m['yer']}{ilk[m.end():]}"
        ilk = _kapiyi_iter(ilk)
        kisi = (m := _KUS_KISIYI.search(ilk)) and (f"the {_ad(ikinci)}" if m["kim"].lower() in ("him", "her") and _insan(ikinci) else m["kim"] if _insan(m["kim"]) else "")
        if kisi and (m["yer"] or not m["koyar"]):
            yer = re.sub(r"^\s*onto\b", " on", re.sub(r"^\s*into\b", " in", m["yer"] or "")) if m["koyar"] else ""
            yeni = f"{kisi[0] if on else kisi[0].upper()}{kisi[1:]} stands{yer or ' close'} beside the {ad}, both wings of the {ad} folded at its sides"
        elif (m := _KUS_VERIR.search(ilk)) and (yeni := _gagayla_verir(ilk[:(uc := _obek_sonu(ilk, m.end()))], kapali if kendi or not re.search(r"\bwings?\b", c) else "", kendi,
                                                                       _ad(ikinci) if ikinci else "")):
            yeni += ("," if ilk[uc:uc + 1].isspace() else "") + ilk[uc:].rstrip(".")
        elif (m := _EL_SALLAR.search(ilk)) and re.search(rf"(?:,|\b(?:it|he|she|and|{'|'.join(map(re.escape, {ad, *adlari(bas)}))}))\s*$", ilk[:m.start()], re.I):      # "rides the waves" değil
            uc, once, acar = m.end(), ilk[:m.start()], "out to the side, its long flight feathers spread"
            yeni = (re.sub(r",?( and)?,?$", "", once.rstrip()) + ("" if re.search(r"\bwings?\b", once) else f", one wide wing stretched {acar}") if m["ek"] or once.split()[-1:] == ["and"]
                    else f"{once}stretches one wide wing {acar}") + (
                "," if ilk[uc:uc + 1].isspace() else "") + ilk[uc:].rstrip(".")
        elif (m := _GOSTERIR.search(ilk)) and not re.search(rf"\b(?:{_UZVU})\s*$", ilk[:m.start()], re.I):
            uc, once, bakar = m.end(), ilk[:m.start()], f"its head and beak turned toward {m['ne']}"
            ile = f" with {kapali}" if not re.search(r"\bwings?\b", c) else ""
            yeni = (f"{re.sub(r',?( and)?,?$', '', once.rstrip())}{ile}, {bakar}" if m["ek"] or once.split()[-1:] == ["and"] else f"{once}stands{ile}, {bakar}") + ("," if ilk[uc:uc + 1].isspace() else "") + ilk[uc:].rstrip(".")
        elif (m := _KUSUN_ISI.search(ilk)) and _calar(m) and not _SOYUT.search(m["nesne"]) and not (m["fiil"][:3].lower() in ("tak", "cat") and _ALINMAZ.search(m["nesne"])) and ((tur := _KUS_ISI[m["fiil"].lower()][0]) == "dokun" or not _insan(re.sub(r".*['’]s\s", "", m["nesne"])) or tur == "tut" and _KISININ.match(m["nesne"].strip())) and not (
                tur == "tut" and _TUNEK.search(m["nesne"]) and re.match("hold|grip|grasp|clutch", m["fiil"], re.I)):
            uc = _obek_sonu(ilk, m.end())
            yeni = _gagayla(m, ilk[:uc], ilk[:m.start()], kapali if kendi or not re.search(r"\bwings?\b", c) else "", kendi, bool(_UZERINDE.search(ozel))) + ("," if ilk[uc:uc + 1].isspace() else "") + ilk[uc:].rstrip(".")
        elif kendi:
            yeni = ilk.rstrip(".")
        else:
            continue
        ozel = ozel.replace(cumle, on + yeni.rstrip(" .!?") + (kalan or "."), 1)
    return ozel


# "The fox holds a lit brass lantern", "pulls the thick rope": tilki feneri ve ipi insan gibi ön patisiyle tuttu. Ağzında durduğu yazılınca dört
# ayağının üstünde kaldı. Kutu açarken ve aynaya dokunurken patisi zaten doğal çıktı (28 Aralık).
_AGZIYLA = set("wolf fox dog puppy cat kitten lion lioness tiger tigress leopard panther cheetah lynx hyena jackal coyote husky jaguar cougar puma dingo poodle terrier corgi".split())
_DISIYLE = re.compile(r"\b(?:with|in|between|by|from)\s+(?:its|his|her|both|two|one)\s+(?:[\w-]+\s+){0,3}(?:teeth|jaws?|mouth|muzzle|snout|nose|paws?|claws?|feet|foot|legs?|head|chest|body|back|neck|tail)\b|"
                      r"\bon\s+(?:its|his|her)\s+(?:[\w-]+\s+)?back\b|\b(?:bit(?:es|ing)|chew(?:s|ing)|gnaw(?:s|ing))\b", re.I)       # "bites the strap and pulls it" zaten ağzıyla
_AGZA_GITMEZ = re.compile(r"\b(?:lid|latch|handle|knob|doors?|gates?|hatch|shutters?|windows?|leash|lead|collar|harness|reins|chain|trail|tracks?|trap|cage|curtains?|table|chair|bed|ladder|tree|stairs?)\s*(?:$|of\b)", re.I)
_AGZIYLA_GIDER = re.compile(r"\s+and\s+(?:then\s+)?((?:\w+ly\s+)?(?:runs?|trots?|walks?|leaps?|jumps?|races?|darts?|flees|bolts?|dashes|sprints?|gallops?|bounds?|hurries|rushes|escapes|disappears|swims?|heads?|returns?|"
                            r"goes|climbs?|creeps?|sneaks?|slips?|turns?|backs)\b[^,.;]*)", re.I)
# "Pushes the wooden cabin door open": tilki kameraya döndü, yüzü gözsüz çıktı; burnunu kapıya dayayınca doğal çıktı (28 Aralık).
_BURNUYLA = re.compile(r"\b(?:\w+ly\s+)?push(?:es|(?P<ek>ing))\s+(?P<ne>(?:the|an?|one|his|her|its)\s+(?:(?!(?:and|to|of|with|in|on)\b)[\w'’-]+\s+){0,4}?(?:doors?|gates?|hatch|shutters?|windows?)"
                       r"(?:\s+of\s+(?:(?:the|an?|its|his|her)\s+)?(?:[\w-]+\s+){0,2}?[\w-]+)?)\s+(?P<hal>open|shut|closed)\b", re.I)
_SAPLI = re.compile(r"\b(?:lantern|lamp|bucket|pail|basket)\s*$", re.I)


def agzinin_isi(bas: str, ozel: str, son: str = "", ikinci: str = "", yanda: bool = False) -> str:
    """Gerçekçi filmde köpek, kedi, tilki gibi hayvan eşyayı ağzıyla tutar, çeker, getirir. yanda: hayvan (bas) ikinci karakter, `ikinci` kahraman."""
    from otonom_denetci import _insan

    if COGUL.match(bas) or not (beden := gercek_beden(bas, son)) or not re.search(rf"\ba true (?:[\w-]+ )?(?:{'|'.join(_AGZIYLA)})\b", beden):
        return ozel
    for cumle, on, c in _kendi_isleri(bas, ozel, ikinci, yanda):
        if _DISIYLE.search(c) or _UCUYOR.search(c):
            continue
        (sade, sonra), ayakta = _kendi_sozu(c, ikinci), "all four paws on the ground"
        ilk = _kapiyi_iter(sade)
        if m := _BURNUYLA.search(ilk):
            uc, once, kapi = _obek_sonu(ilk, m.end()), ilk[:m.start()], m["ne"].partition(" of ")[0].split()[-1]
            isi = f"its nose pressed against {m['ne']}, the {kapi} {'standing half open' if m['hal'].lower() == 'open' else 'closed'}{ilk[m.end():uc].rstrip(' .')}"
            yeni = f"{re.sub(r',?( and)?,?$', '', once.rstrip())}, {isi}" if m["ek"] or once.split()[-1:] == ["and"] else f"{once}leans forward, {isi}"
        elif (m := _KUS_VERIR.search(ilk)) and (yeni := _gagayla_verir(ilk[:(uc := _obek_sonu(ilk, m.end()))], ayakta, False, _ad(ikinci) if ikinci else "", "mouth")):
            pass
        elif (m := _KUSUN_ISI.search(ilk)) and (tur := _KUS_ISI[m["fiil"].lower()][0]) in ("tut", "cek"):
            nesne, uc = re.sub(r"\s+(?:tight|hard|\w+ly)$", "", m["nesne"].strip()), _obek_sonu(ilk, m.end())
            if m["fiil"][:3].lower() in ("cat", "dig") or _SOYUT.search(nesne) or _ALINMAZ.search(nesne) or _AGZA_GITMEZ.search(nesne) or _insan(re.sub(r".*['’]s\s", "", nesne)) or _KISININ.match(nesne) or tur == "cek" and _IPLE.search(nesne) or (
                    _TUNEK.search(nesne) and re.match("hold|grip|grasp|clutch", m["fiil"], re.I)):
                continue
            once, kalan = ilk[:m.start()], ilk[m.end():uc].rstrip(" .")
            if re.match(r"\s*(?:off|from|out of|open|shut|closed)\b", kalan) or kalan.strip() in ("up", "down", "free", "loose", "away", "back"):
                kalan = ""
            agizda = (f"holding {nesne} in its mouth" if nesne.lower() in ("it", "them") else f"{nesne} hanging from its mouth by the handle" if _SAPLI.search(nesne)
                      else f"{nesne} held in its {'teeth' if tur == 'cek' else 'mouth'}")
            if gider := _AGZIYLA_GIDER.match(ilk[uc:]):                                 # "takes the fish and runs away"
                yeni, uc = f"{once}{gider[1]}, {agizda}", uc + gider.end()
            elif _KUS_ISI[m["fiil"].lower()][2] or once.split()[-1:] == ["and"]:        # "trots closer and picks up the glove"
                yeni = f"{re.sub(r',?( and)?,?$', '', once.rstrip())}, {agizda}{kalan}"
            elif re.match(r"\s*(?:across|along|to|toward|towards|into|down|up|past|through)\s", kalan) and (tur == "cek" or m["fiil"][:3].lower() in ("car", "tak")):
                yeni = f"{once}{'walks' if tur == 'tut' else 'steps backward'}{kalan}, {agizda}"
            else:
                yeni = f"{once}{'stands' if tur == 'tut' else 'leans back'} with {ayakta}, {agizda}{kalan}"
        else:
            continue
        yeni += ("," if ilk[uc:uc + 1].isspace() else "") + ilk[uc:].rstrip(".")
        ozel = ozel.replace(cumle, on + yeni.rstrip(" .!?") + (sonra or "."), 1)
    return ozel


def kuslarin_isi(bas: str, ozel: str, son: str = "", ikinci: str = "") -> str:
    """Kahramanın ve ikinci karakterin gagayla ya da ağızla yapılan işi. Çocuğun yanındaki baykuş ipi çekince yerine ikinci bir çocuk çizildi, anahtarı tutunca
    göğsünden yumruk çıktı, omza dokununca bacakları insan oldu (28 Aralık)."""
    ozel = kusun_isi(bas, ozel, son, ikinci)
    if ikinci:
        ozel = yemege_uzanan(bas, kusun_isi(ikinci, ozel, son, bas, True), son, ikinci)
        ozel = agzinin_isi(ikinci, ozel, son, bas, True)
    return agzinin_isi(bas, ozel, son, ikinci)


# "Breaks a bread roll in half for the grey cat. The cat stretches its neck and sniffs his fingers": kedi ekmeği insan gibi iki koluyla tuttu, balığı da
# koluyla aldı. Kimliğe ya da olaya "all four paws on the ground" yazmak altı karede yetmedi; oturup burnunu uzatması yazılınca patisi yerde kaldı
# (28 Aralık). Sosis uzatılan köpek böyle yazılmadan da doğru çizildi.
_YIYECEK = (r"(?:bread|roll|bun|loaf|crust|crumbs?|toast|sandwich|fish|sardines?|salmon|tuna|meat|sausage|ham|bacon|chicken|steak|jerky|cheese|biscuits?|cookies?|crackers?|cakes?|treats?|"
            r"snacks?|kibble|food|meal|scraps?|pastry|croissant|pie)(?!-)(?!\s+of\s+(?!bread))")
_UZATIR = re.compile(rf"\b(?:(?:hold|reach|stretch)(?:s|es|ing)?\s+out|offer(?:s|ing)?|giv(?:es|ing)|feed(?:s|ing)?|hand(?:s|ing)|extend(?:s|ing)?|break(?:s|ing)?|tear(?:s|ing)?|shar(?:es|ing)|split(?:s|ting)?)"
                     rf"\s+(?:[^.;]*?[\s-])??(?P<ne>{_YIYECEK})\b", re.I)
# "Breaks a bread roll in half for the grey cat", "feeds the cat": yiyecek kedinin iki elinde çizildi; "holds out a small piece of bread to the grey cat" yazınca oğlanın elinde kaldı
_VERIR = (rf"(?<!\bhis )(?<!\bher )(?<!\bboth )\b(?P<fiil>break|tear|split|shar|feed|offer|giv|hand)(?:e?s|(?P<ing>t?ing))\s+(?:(?P<kime>{{kedi}})\s+)?"
          rf"(?P<yem>(?:(?:an?|the|his|her|some|one|two|half|another)\s+)?(?:(?!(?:an?|the|his|her|and|or|to|for|with|from|into|onto|in|on|at|as|while)\b)[\w'-]+\s+(?:of\s+(?:(?:an?|the|his|her)\s+)?)?){{{{0,3}}}}?{_YIYECEK}(?:\s+(?:legs?|wings?|thighs?|bones?|heads?|tails?|strips?|slices?|fillets?|bits?))?)\b(?!\s+(?:legs?|wings?|thighs?|bones?|heads?|tails?|strips?|slices?|fillets?|bits?)\b)"
          rf"(?:\s+(?:of\s+)?{_YIYECEK}\b)?" r"(?:\s+(?:in\s+(?:half|two)|apart|(?:in|into)\s+(?:small\s+)?(?:pieces|halves)))?(?:\s+(?:for|to|with)\s+(?P<alan>{kedi}))?"
          r"(?:,?\s+and\s+(?:feed|offer|giv|hand)(?:e?s|ing)\s+(?:(?:it|them|one|some|(?:a|one)\s+(?:small\s+)?(?:piece|half))\s+to\s+(?P<sonra>{kedi})|(?P<sona>{kedi})(?:\s+(?:it|them|one|some|(?:a|one)\s+(?:small\s+)?(?:piece|half)))?(?=\s*[,;.]|\s+(?:with|while|as)\b|$)))?"
          r"(?!\s+(?:for|to|with|between)\b)")
_EKMEK = set("roll bun loaf crust".split())
_YAKLASIR = (r"(?:(?:stretches|cranes|extends|lowers|lifts|raises|tilts|dips)\s+its\s+(?:neck|head|nose|muzzle)(?:\s+(?:out|forward|down|up|closer))?(?:\s+(?:to|toward|towards|at)\s+(?:it|him|her|(?:the|his)\s+(?:[\w-]+\s+){0,2}?[\w-]+))?|"
             r"(?:leans|steps|creeps|inches|comes|moves|pads|walks|edges)\s+(?:in|forward|closer|nearer|near|up)(?:\s+to\s+(?:him|her|them|it))?)")
_TADAR = r"(?:(?:cautiously|gently|carefully|slowly|hungrily|eagerly|softly)\s+)?(?:sniffs|smells|licks|eats|takes|nibbles|tastes|bites|chews|accepts|grabs|devours|munches)\b(?!\s+a\s+(?:nap|step|seat|look))(?:(?!\s+(?:and|while|as|when|until|because|so)\b)[^,;.])*"
_SONRASI = r"(?=\s*(?:[,;.]|$)|\s+(?:while|as|when|until|because|so)\b|\s+and\s+(?:(?:the|an?|his|her|he|she|they)\b|(?:purrs|meows|barks|wags|blinks|closes|looks)\b))"


def yemege_uzanan(bas: str, ozel: str, son: str, ikinci: str) -> str:
    """Gerçekçi filmde birinin uzattığı yiyeceği koklayan ya da yiyen kedi oturur, patileri yerde, burnunu uzatır. "Lifts its nose to the bread" yazınca
    ekmek iki kez anıldı, kedinin patisinde ikinci bir dilim çıktı; "to his hand" yazınca çıkmadı."""
    from otonom_denetci import _cinsi, _insan

    for kim, oteki in ((ikinci, bas), (bas, ikinci)):
        ad = _ad(kim)
        if ad not in ("cat", "kitten") or COGUL.match(kim) or not gercek_beden(kim, son) or gercek_beden(oteki, son):
            continue
        olay = olaylar(ozel)
        veren = next((n for n, c in enumerate(olay) if (m := _UZATIR.search(c))), None)
        if veren is None or re.search(r"\bpaws?\b", " ".join(olay), re.I) or kucaktaki(oteki, ozel, kim):
            return ozel
        adi = rf"(?:the|a|an)\s+(?:(?!(?:and|the|an?|his|her|their|its)\b)[\w-]+\s+){{0,3}}?(?:{'|'.join(re.escape(x) for x in {ad, *adlari(kim)} if x)})"
        ne = "bread" if m["ne"].lower() in _EKMEK else m["ne"].lower()
        el = {"man": "his", "boy": "his", "woman": "her", "girl": "her"}.get(_cinsi(oteki))
        if _insan(re.sub(adi, " ", olay[veren][m.start():], flags=re.I)):       # "gives the girl a biscuit": yiyecek artık başkasında
            el = None
        yeni = f"{{}} sits with both front paws on the ground, its tail curled around them, and lifts its nose to {f'{el} hand' if el else f'the {ne}'}"

        def uzat(v):
            yem = f"a small piece of {ne}" if v["fiil"].lower() in ("break", "tear", "split", "shar") else v["yem"]
            return f"{'holding' if v['ing'] else 'holds'} out {yem} to {v['alan'] or v['kime'] or v['sonra'] or v['sona'] or f'the {ad}'}"

        def yaz(yeni_ozel):
            return re.sub(_VERIR.format(kedi=adi), uzat, yeni_ozel, count=1, flags=re.I)
        isi = re.compile(rf"(?P<ozne>\b(?:{adi}|it))\s+(?:{_YAKLASIR}(?:(?:,|\s+and|,\s+and)\s+{_TADAR})?|{_TADAR}){_SONRASI}", re.I)
        for c in olay:
            if x := next((x for x in isi.finditer(c) if not x.start() or re.search(r"\b(?:and|while|as)\s+$|[,;]\s+$", c[:x.start()])), None):
                ozne = x["ozne"] if x["ozne"].lower() != "it" else f"{'T' if not x.start() else 't'}he {ad}"
                return yaz(ozel.replace(c, c[:x.start()] + yeni.format(ozne) + c[x.end():], 1))
        anan = re.findall(rf"(\w+)\s+{adi}\b", " ".join(olay), re.I)
        if any(re.match(rf"(?:{adi}|it)\b", x, re.I) for x in olay[veren + 1:]):       # kedinin kendi işi var: "The cat runs away."
            return ozel
        if len(anan) == 1 and re.match(r"(?:to|for|feed|giv|offer|hand)", anan[0], re.I):                       # "feeds the cat a piece of bread."
            return yaz(ozel.replace(olay[veren], f"{olay[veren]} {yeni.format(f'The {ad}')}.", 1))
        return ozel
    return ozel


# "A fox hunter", "a horse rider": sözcük hayvanı değil insanın işini söyler
_HAYVANCI = re.compile(r"\b(?:hunters?|trainers?|tamers?|riders?|walkers?|keepers?|breeders?|watchers?|handlers?|catchers?|groomers?|rescuers?|whisperers?|lovers?|slayers?|"
                       r"rowers?|farmers?|herders?|charmers?|racers?|jockeys?|merchants?|dealers?|photographers?|experts?|vets?|doctors?|veterinarians?|warriors?|knights?|"
                       r"princess|prince|priestess|priest|shaman|scholars?|researchers?|biologists?|smugglers?|poachers?|sculptors?|fighters?|drivers?|burglars?|soldiers?|captains?|"
                       r"commanders?|sailors?|fisherm[ae]n|divers?)\s*$", re.I)


def _hayvanci(obek: str) -> bool:
    return bool(_HAYVANCI.search(obek) or MAKINE_ISI.search(obek))


# Sudan sıçrayan sazana insan bacağı ve eli çizildi, yan portresi de insan gibi dik durdu (28 Aralık): "every limb clearly visible", "correct number of
# limbs" sözleri kol ve bacak istiyordu. Yılan aynı sözlerle doğru çıktı, yine de uzvu olmayan hiçbir canlıya yazılmaz.
_YUZER = set("fish carp koi goldfish trout salmon tuna clownfish angelfish pufferfish swordfish piranha eel seahorse shark whale orca dolphin narwhal manatee stingray jellyfish squid".split())
_UZUVSUZ = _YUZER | set("snake cobra python viper worm caterpillar snail".split())


def _uzuvsuz(kahraman: str, turler: set[str] = _UZUVSUZ) -> bool:
    return _ad(kahraman) in turler and not re.search(r"\b(?:humanoid|anthropomorphic|half[- ]human|(?:arms?|hands?|legs?|feet))\b", (_cumleler(kahraman) or [""])[0], re.I)


# "A clear garden pond" yazan ana karede sazan suyun üstünde, havada durdu (28 Aralık). "Underwater view: ... water surrounds the whole body" dört tohumun
# ikisinde yetmedi, gölgesi taşa düştü; bu cümle metnin başında durunca kamera gerçekten suyun altına indi. Gökte uçan balinaya, tekneli ya da kıyılı
# dünyaya yazılmaz.
# "Standing on all fours" yazan farenin ve sincabın ana karesi de portresi de insan gibi arka ayakları üstünde doğruldu, fare taşa atlarken de öyle kaldı
# (28 Aralık). Bu iki duruşla üç ana karenin üçü ve portre dört ayak üstünde çıktı. Su samuru da doğruldu; tavşan, rakun, ayı yavrusu ve kedi doğal.
_DOGRULAN = set("mouse rat hamster gerbil chipmunk squirrel otter beaver weasel ferret".split())
DORT_AYAK_YAN = "walking on all fours, seen exactly from the side"
DORT_AYAK_ANA = ", walking on all fours, seen from the side, its back level and all four paws on the ground"
_DIK_DURAN = re.compile(r"\b(?:hind (?:legs|feet|paws)|upright|sit(?:s|ting)?)\b", re.I)
YUZER_DURUS = "seen exactly from the side, its body level as if swimming"         # kameraya bakan sazan insan gibi dik çizildi
SUDA = "Underwater {tur} taken inside the {su}, below the surface: {isik}water surrounds the whole body of the {ad}."
_SU_DUNYASI = re.compile(r"\b(?:underwater|undersea|water|sea|ocean|lagoon|pond|lake|river|stream|reef|seabed|sea ?floor|coral|kelp|seaweed)\b", re.I)
_SU_DISI = re.compile(r"\b(?:sky|skies|clouds?|air|space|stars|galaxy|city|streets?|desert|forest|dunes?|(?:sail|row|motor|fishing|tug|speed)?boats?|(?:steam|sail|war)?ships?|"
                      r"steamers?|funnel|masts?|sails|raft|hills?|mountains?|deck|shore|beach|pier|dock|harbou?r|lighthouse|nets?|hook|market|kitchen|"
                      r"table|bowl|tank|aquarium|glass|ice|icebergs?|waterfall)\b", re.I)


# Niagara'nın üstüne gerili ipte yürüyen cambaz ana karede ipin yanında havada duruyordu; sahneler onu olduğu gibi kopyaladı, denge sırığı bile çizilmedi
# (29 Aralık). Ayakların ipe bastığı yazılınca iki denemenin ikisinde de ipin üstündeydi. "Both arms spread wide" sahnelere de geçti, üçüncü kol çizdirdi.
IPTE = "The character stands on the {0} with both feet, the {0} running straight under the soles."
_IPTE_IS = (r"(?:walks?|steps?|stands?|balances|sits?|dances|inches|edges|shuffles|moves|creeps|strides|runs|kneels|crouches|lies|wobbles|sways|pauses|stops|crosses|"
            r"is (?:walking|standing|balancing|sitting|dancing))\b(?:,?\s+(?!(?:off|from|to|toward|towards|onto|down|beside|under|the|an?)\b)[\w'-]+){0,6}?,?"
            rf"(?:\s+(?:on|along|across|in the middle of)(?:\s+top\s+of)?|(?<=crosses))\s+(?:the|an?|his|her)\s+(?:(?!(?:of|on|in|with|and|to|toward|towards|from|by|near|beside|under|the|an?)\b)[\w-]+,?\s+){{0,3}}{_IP}\b")
_GERGIN = re.compile(rf"\b{_IP}\s+(?:is\s+|hangs\s+|runs\s+)?(?:tightly\s+)?(?:stretched|stretches|strung|stretching|tied|spanning|spans|taut|pulled tight|hangs?|hanging|runs?|running|"
                     r"rigged)\s+(?:high\s+|tightly\s+|straight\s+|tight\s+|taut\s+)*(?:across|over|between|above|from)\b", re.I)


# Okyanusun ortasındaki lastik botun kahramanı ana karede botun yanında, diz boyu suda ayakta duruyordu; Manş'ı geçen yüzücü de öyle. Bu iki cümleyle biri
# botun içinde, öteki omzuna kadar suda çıktı (29 Aralık). "Floats upright ... up to the chest" yine diz boyu suda bıraktı.
SANDALDA = "The character stands inside the {0}, both feet on its floor."
_SANDALDA = {"raft": "The character stands on the {0}, both feet on it.", **dict.fromkeys(("canoe", "kayak"), "The character sits inside the {0}.")}
YUZUYOR = "The character swims in the open {0}, the head and shoulders above the water and the rest of the body under the surface."
_SANDAL = r"(?:(?:row(?:ing)?|sail(?:ing)?|life|motor|fishing|inflatable|rubber|wooden)?[ -]?boat|raft|dinghy|canoe|kayak|skiff|rowboat|sailboat|lifeboat)"
_SANDAL_YERI = re.compile(rf"^(?:the|an?|his|her)\s+(?:(?!(?:over|above|beside|near|by|along|facing|of|on|in|with|and)\b)[\w-]+,?\s+){{0,5}}?({_SANDAL})\b", re.I)
_SANDAL_ISI = (r"(?:(?:rows|paddles|steers|sits|stands|lies|kneels|leans|sleeps|wakes|stays|drifts|sails|pulls|holds|grips)\b[^.;]{0,50}?\b"
               rf"(?:in|inside|aboard|on|of)\s+(?:the|his|her|a|an)\s+(?:[\w-]+\s+){{0,2}}?({_SANDAL})\b"
               rf"|(?:rows|paddles|steers|sails)\s+(?:the|his|her|a|an)\s+(?:[\w-]+\s+){{0,2}}?({_SANDAL})\b)")
_KARA = re.compile(r"\b(?:beach|shore\w*|coast|pier|dock|quay|jetty|harbou?r|port|marina|village|town|city|bridge|canal|street|island|sand|bank|garden|deck|ship|house|hut|cabin|room|table|kitchen|paper|toy|model|ice|frozen)\b", re.I)
_YUZEN_IS = r"(?:swims?|is swimming|keeps? swimming|treads water|strokes)\b"


def suyun_ustunde(kahraman: str, ozel: list[str]) -> str:
    """İnsan kahraman kıyısız bir suyun ortasındaysa onu sandalın içine ya da yüzer hâlde koyan ana kare cümlesi, değilse ""."""
    from otonom_denetci import _insan
    dunya = _cumleler(kahraman)[1:]
    su = _YUZEY_SUYU.search(" ".join(dunya)) or re.search(r"\b(?:lake|river|atlantic|pacific)\b", " ".join(dunya), re.I)
    if not dunya or not su or COGUL.match(kahraman) or _insan(kahraman) != 1:
        return ""
    yuzen = sum(bool(_ozne_isi(kahraman, _YUZEN_IS, next(iter(olaylar(s)), ""))) for s in ozel)
    if yuzen * 2 >= len(ozel) and _ACIK_SU.search(dunya[0]) and not re.search(r"\b(?:under|sunken|below|beneath|seabed|reef|coral)\b", " ".join(dunya), re.I):
        return YUZUYOR.format("lake" if re.search(r"\blake\b", dunya[0], re.I) else "sea")
    if yuzen or _KARA.search(dunya[0]):
        return ""
    bot = _SANDAL_YERI.search(dunya[0]) or next((m for s in ozel for c in olaylar(s) if (m := _ozne_isi(kahraman, _SANDAL_ISI, c))), None)
    ad = re.sub(r"^\S+ (?=boat)", "", next(x for x in reversed(bot.groups()) if x and re.fullmatch(_SANDAL, x, re.I)).strip().lower()) if bot else ""
    return _SANDALDA.get(ad, SANDALDA).format(ad) if ad else ""


# "The top of a high diving tower above a blue pool": atlayıcı havuzun suyunun üstünde ayakta durdu. İki cümleyle de yere bastı (29 Aralık).
_HAVUZ = re.compile(r"\b(?:swimming|diving|indoor|outdoor|olympic|public|hotel|training|municipal|blue|turquoise|heated|tiled)\s+(?:[\w-]+\s+)?pool\b(?!\s+(?:of|table|hall|noodle|cue))", re.I)
_ATLAMA = re.compile(r"\b(?:diving\s+(?:tower|platform|board)|springboard|high\s+board|(?:ten|five)[- ]met(?:er|re)\s+(?:platform|tower|board))\b", re.I)
HAVUZ_KENARI = "The character stands on the tiled edge of the pool, both feet on the tiles."
ATLAMA_KULESI = "The character stands on the high diving platform, both feet on its floor, the pool far below."


def havuzda(kahraman: str, ozel: list[str]) -> str:
    """Havuzlu bir yerde, filmin çoğunda yüzmeyen insan kahramanı suyun üstünden kenara ya da atlama kulesine alan ana kare cümlesi, değilse ""."""
    from otonom_denetci import _insan
    yer = next(iter(_cumleler(kahraman)[1:]), "")
    if not _HAVUZ.search(yer) or COGUL.match(kahraman) or _insan(kahraman) != 1 or re.search(r"\b(?:empty|drained|abandoned|underwater|under the water|bottom of)\b", yer, re.I):
        return ""
    if 2 * sum(bool(_ozne_isi(kahraman, _YUZEN_IS, next(iter(olaylar(s)), ""))) for s in ozel) >= max(len(ozel), 1):
        return ""
    return ATLAMA_KULESI if _ATLAMA.search(yer) else HAVUZ_KENARI


def ip_ustunde(kahraman: str, ozel: list[str]) -> str:
    """Kahraman yere değil, gerili bir ipe basıyorsa ipin adı, değilse "". İp yerin tarifinde gerili olmalı: güvertedeki halata basan denizci sayılmaz."""
    from otonom_denetci import _insan
    m = _GERGIN.search(" ".join(_cumleler(kahraman)[1:]))
    if not m or COGUL.match(kahraman) or _insan(kahraman) != 1 or not any(_ozne_isi(kahraman, _IPTE_IS, c) for s in ozel for c in olaylar(s)):
        return ""
    return re.match(_IP, m[0], re.I)[0].lower()


# Trapezci ana karede hem iplere tutundu hem iki kolunu yana indirdi: dört kol. Bu cümleyle iki tohumda da iki eliyle bara asılı durdu; duruşu
# sahnelere geçtiği için yalnız filmin en az yarısında havadaysa yazılır (29 Aralık).
TRAPEZDE = "The character hangs from one trapeze bar high in the air, both hands on the bar above the head."
_TRAPEZ_ISI = r"(?:swings?|hangs?|dangles?|flies|soars|sails|somersaults|flips|spins|twists|leaps|lets go|catches|grips|releases|falls|drops)\b"


def trapezde(kahraman: str, ozel: list[str]) -> str:
    """Tek insan kahraman filmin en az yarısında trapezdeyse ana karenin duruş cümlesi, değilse ""."""
    from otonom_denetci import _insan
    if COGUL.match(kahraman) or _insan(kahraman) != 1 or not re.search(r"\btrapezes?\b", " ".join([*_cumleler(kahraman)[1:], *ozel]), re.I):
        return ""
    havada = sum(any(_ozne_isi(kahraman, _TRAPEZ_ISI, c) for c in olaylar(s)) for s in ozel)
    return TRAPEZDE if havada * 2 >= len(ozel) else ""


# Fok ana karede akvaryum havuzunun suyunun üstünde duruyordu, sahne oradan kopyalandığı için onu kucağında taşıyan balıkçı da suyun üstünde yürüdü (29 Aralık).
_KIYI_YATAN = {*"seal walrus crocodile alligator turtle".split(), "sea lion"}
_KIYI_DURAN = set("hippo hippopotamus otter beaver capybara".split())
_KIYI_SUYU = re.compile(r"\b(?:pool|pond|lake|river|stream|canal|lagoon|bay|sea|ocean|fjord|waves?|water)\b(?!\s*(?:falls?|colou?rs?|tower|bottle|tank|pipe)\b)", re.I)
_KIYI_ZEMINI = re.compile(r"\b((?:(?:wet|dark|grey|gray|black|brown|flat|smooth|mossy|muddy|sandy|stony|pebbled?|pebbly|rocky|icy|snowy|frozen|wooden|grassy|green|low|wide)\s+){0,2}"
                          r"(?:rocks|boulders|stones|bank|riverbank|beach|shore|shoreline|sand|ice floes?|floes|ice|pier|dock|jetty|mud))\b", re.I)
KIYIDA = "The {ad} rests on the {yer} at the edge of the water, its whole belly on the {zemin}."
KIYIDA_AYAKTA = "The {ad} stands on the {yer} at the edge of the water, all four feet on the {zemin}."


def kiyida(kahraman: str, ozel: list[str]) -> str:
    """Suya girip çıkan hayvanı (fok, su aygırı) suyun yüzeyinden kıyıya alan ana kare cümlesi; dünyasında su ve basılacak yer yoksa ya da film çoğunlukla sudaysa ""."""
    ad, dunya = "sea lion" if re.search(r"\bsea lion\b", kahraman.split(".")[0], re.I) else _ad(kahraman), " ".join(_cumleler(kahraman)[1:])
    if ad not in _KIYI_YATAN | _KIYI_DURAN or COGUL.match(kahraman) or not _KIYI_SUYU.search(dunya) or not (yer := _KIYI_ZEMINI.search(dunya)):
        return ""
    if re.search(r"\b(?:underwater|undersea|seabed|sea ?floor|(?:beneath|below|under) the (?:surface|waves|water|sea|ocean|ice))\b", dunya, re.I):
        return ""
    yuzen = sum(bool(_ozne_isi(kahraman, r"(?:swims?|floats?|dives?|paddles?|glides?|is (?:swimming|floating|diving))\b", c)) for c in (next(iter(olaylar(s)), "") for s in ozel))
    if yuzen * 2 > len(ozel):
        return ""
    yer = re.sub(r"\bfloes\b", "floe", yer[1].lower())
    return (KIYIDA if ad in _KIYI_YATAN else KIYIDA_AYAKTA).format(ad=ad, yer=yer, zemin="ice" if "floe" in yer else yer.split()[-1])


# Gemili, tepeli denizde yunus suyun üstünde yatan şişmiş bir balon gibi çizildi, kumsalda karaya vurdu. Bu cümleyle iki filmde de yüzen gerçek bir yunus oldu;
# "leaps out of the sea" birinde ikinci sırt yüzgeci çizdirdi (29 Aralık).
# Balinada yalnız sırt yazılınca başı suyun altında kaldı, "head and back" iki tohumda da başını gösterdi; bu cümlesiz mavi balina kumda ayaklı bir yaratık oldu.
YUZEYDE = "The {ad} swims at the surface of the {su}, its {ustte} above the water, the rest of its body under the water."
_YUZEYDEKI = {**dict.fromkeys(("dolphin", "orca", "shark"), "back and dorsal fin"), **dict.fromkeys(("whale", "narwhal"), "head and back")}
_YUZEY_SUYU = re.compile(r"\b(sea|ocean|bay|lagoon|harbou?r|strait|fjord|channel|gulf|waves?|water)\b(?!\s+of\b|falls?\b)", re.I)


def _suda(kahraman: str, son: str = "") -> str:
    """Suda yaşayan kahramanın ana karesinde onu suyun içine koyan cümle; dünyası su değilse "". """
    dunya = " ".join(_cumleler(kahraman)[1:])
    su_alti = re.search(r"\b(?:underwater|undersea|seabed|sea ?floor|ocean floor|(?:beneath|below|under) the (?:surface|waves|water|sea|ocean))\b", dunya, re.I)
    if not _uzuvsuz(kahraman, _YUZER) or not (su_alti or _SU_DUNYASI.search(dunya) and not _SU_DISI.search(dunya)):
        su, ad = _YUZEY_SUYU.search(dunya), _ad(kahraman)
        if not su or ad not in _YUZEYDEKI or not _uzuvsuz(kahraman, _YUZER) or re.search(r"\b(?:bowl|tank|aquarium|nets?|market|table|frozen|ice)\b", dunya, re.I):
            return ""
        yuzey = next((x for x in ("sea", "ocean", "lagoon", "bay", "fjord") if re.search(rf"\b{x}\b(?!\s+of\b)", dunya, re.I)), "sea")
        return YUZEYDE.format(ad=ad, su=yuzey, ustte=_YUZEYDEKI[ad])
    su = re.search(r"\b(?:ocean|sea|lagoon|pond|lake|river|stream)\b", dunya, re.I)
    karanlik = re.search(r"\b(?:deep|dark\w*|night|midnight|abyss|trench|black|dim|gloom\w*|murky|floor|seabed)\b", dunya, re.I)
    return SUDA.format(tur="scene" if CIZIM.search(son) else "photograph", su=su[0].lower() if su else "water", ad=_ad(kahraman),
                       isik="" if karanlik else "the bright surface shimmers overhead and ")


def uzuvsuz_yaz(metin: str, kahraman: str) -> str:
    """Balık, balina, yılan kahramanın kare metni: kol ve bacak isteyen sözler çıkar."""
    if not _uzuvsuz(kahraman):
        return metin
    for eski, yeni in ((", shoulders and chest fill the frame and everything below the chest is", " and the front of the body fill the frame and the tail is"),
                       (", neck and chest fill the frame and everything below the chest is", " and the front of the body fill the frame and the tail is"),
                       ("the head and shoulders fill the frame and everything below the chest is", "the head fills the frame and the tail is"),
                       ("the head and neck fill the frame and everything below the chest is", "the head fills the frame and the tail is"),
                       ("the whole figure fills most of the height of the frame", "the whole body from head to tail fills most of the frame"),
                       ("body turned toward the action, weight shifting, ", "")):
        metin = metin.replace(eski, yeni)
    return re.sub(r",? every limb clearly visible(?: and separate in mid-motion)?|, with the correct number of limbs, each growing from the body", "", metin)


# Kahramanı eşya olan film: "anatomically correct body", "every limb", "same face, age, clothes" kâğıt geminin ucuna kuş başı çizdirdi (28 Aralık). Yalnız
# listedeki eşya, yüzü ya da kolu yazılmamışsa.
_ESYALAR = set("""boat ship sailboat canoe submarine balloon kite tram train locomotive car truck van bus taxi bicycle motorcycle scooter plane airplane aeroplane rocket spaceship lantern lamp
    candle teapot kettle cup mug jar bottle umbrella key clock watch locket compass book notebook letter envelope map pencil paintbrush leaf feather snowflake seed acorn pumpkin
    apple coin ring ball marble button shoe boot sock glove scarf hat suitcase backpack chair piano violin guitar drum bell anchor stone pebble
    bar block cube slab slice sheet layer stack row pile soap slime sponge foam wax clay dough loaf bread cake cupcake cookie pastry pie chocolate honey syrup jelly cheese butter ice
    vase bowl plate pot glass tile brick plank log board gemstone domino dominoes bead beads ribbon rope thread yarn carpet rug paper sand paint ink wheel gear pendulum top""".split())
_ESYA_KIMLIK = "shape, size, parts, colors, materials and wear"


# Kelebeğin yan portresi de insan gibi ayakta durdu, kanatlarının altı ten rengi çıktı
_BOCEKLER = set("butterfly moth bee bumblebee wasp hornet dragonfly firefly ladybug ladybird beetle ant spider grasshopper cricket mosquito fly mantis cicada".split())


# "A pile of kittens", "a row of children": yığın ve sıra eşya listesindedir ama kahraman canlıdır
_CANLI_YIGINI = re.compile(rf"\b(?:row|stack|pile|line|block|layer)\s+of\s+(?:[\w-]+\s+){{0,3}}?(?:(?:{_CANLI}|girl|boy|soldier|dancer|monk|nun)s|"
                           r"puppies|babies|butterflies|ponies|mice|foxes|children|people|men|women)\b(?!['’])", re.I)


def _esya_mi(kahraman: str) -> bool:
    """Kahraman yüzü, kolu, giysisi yazılmamış bir eşya ya da böcek mi."""
    ad, ilk = _ad(kahraman), (_cumleler(kahraman) or [""])[0]
    if _CANLI_YIGINI.search(ilk):
        return False
    return (ad in _BOCEKLER or ad in _ESYALAR and not re.search(r"\b(?:eyes?|eyed|legs?|feet)\b", ilk, re.I)) and not re.search(
        r"\b(?:humanoid|anthropomorphic|living|talking|faces?|mouth|smil\w*|arms?|hands?|wear(?:s|ing))\b", ilk, re.I)


def esya_yaz(metin: str, kahraman: str) -> str:
    """Kahramanı eşya olan karenin metni: canlının bedenini, yüzünü ve giysisini isteyen sözlerin yerine eşyanın biçimi."""
    if not _esya_mi(kahraman):
        return metin
    ad = f"the {_kisa_ad(kahraman)}"
    metin = _tarifteki_beden(metin)
    for eski, yeni in (("the whole body of the character is visible", f"{ad} is visible as a whole"), ("the whole body visible", f"the whole {ad[4:]} visible"),
                       ("The body is built", f"The {ad[4:]} is built"), (DURGUN, f"The {ad[4:]} rests in place."), (DOGAL, f"The {ad[4:]} is caught in the middle of its motion."),
                       ("The character is caught unposed in mid-action, weight shifting, gaze on what is happening", f"The {ad[4:]} is caught in the middle of its motion"),
                       ("the whole figure fills most of the height of the frame, every limb clearly visible and separate in mid-motion", f"{ad} is visible as a whole and fills most of the frame"),
                       ("Medium close-up, the head, shoulders and chest fill the frame and everything below the chest is outside the frame", f"Close view, {ad} fills the frame"),
                       ("Close-up, the head and shoulders fill the frame and everything below the chest is outside the frame", f"Close-up, {ad} fills the frame from edge to edge"),
                       ("caught unposed in mid-action, gaze on what is happening", "caught in the middle of its motion"), ("the main character", ad), ("the same character", f"the same {ad[4:]}"),
                       ("Only the character", f"Only {ad}"), (", with the same colors and materials", "")):
        metin = metin.replace(eski, yeni)
    metin = re.sub(r"\bface, age, body(?: proportions)?, clothes and hair\b", _ESYA_KIMLIK, metin)
    return re.sub(r"\b(f)ull[- ](?:body|length)( frame\b|(?:[\s-]+\w+){0,2}[\s-]+shot\b)", r"\1ull\2", metin, flags=re.I)


def _hayvan(kahraman: str) -> bool:
    obek = _ad_obegi(kahraman)
    return bool(_HAYVAN_ADI & set(re.findall(r"\w+", obek.lower()))) and not _hayvanci(obek)


def _yattigi(yatan: str, ozel: str) -> str:
    """"the character lies ..." sözünün devamı. Suda, eşyada ya da nerede yattığı yazmıyorsa yalnız "down": yatak odasına toprak zemin çizilmesin."""
    if re.search(rf"\b(?:bed|couch|sofa|hammock|mattress|bunk|cot|crib|cradle|lap|arms|(?:arm)?chair|bench|table|(?:window)?sill|branch|nest|basket|boat|raft|roof|"
                 rf"shelf|blanket|pillow|cushion|{_SUDA})\b", ozel, re.I):
        return "down"
    if m := re.search(r"\b(?:floor|deck|pier|platform|pavement)\b", yatan, re.I):
        return f"on the {m[0].lower()}"
    return "on the ground" if re.search(rf"\b{_YATILAN}|\b(?:collaps|crumpl|fall|toppl|drop|pass|faint)\w*", yatan, re.I) else "down"


def duruyor(kahraman: str, ozel: str) -> bool:
    """Sahnenin ilk olayında kahraman yalnız duruyor, oturuyor, sarılıyor ya da bakıyor mu. Kuşkuda hayır: hareketli cümle kalır."""
    olay = next(iter(olaylar(ozel)), "")
    m = _ozne_isi(kahraman, _DURAN, olay)
    if not m or _BASKA_IS.search(_BAS_OYNAR.sub("looks", olay)):
        return False
    # Çoğul öznede ikinci fiil ek almaz ("they hug and run"): bağlaç varsa sahne hareketli sayılır
    return m[0].endswith("s") or not re.search(r"\b(?:and|then|but)\b", olay[m.end():], re.I)


def _agziyla_tutar(ozel: str) -> bool:
    """Sahnede hayvan bir şeyi ağzıyla ya da gagasıyla tutuyor, çekiyor ya da taşıyor mu?"""
    return any(not _AYAKLA_TUTAR.search(c) and any(not _TUTAN_BASKA.search(c[:m.start()]) and not _TUTULAN_YOK.match(c[m.end():])
                                                  for m in TUTUS.finditer(c)) for c in _cumleler(ozel))


# Son sözcüğü başka bir hayvanın adı olan türler: "A young sea lion" için "a true lion ... standing on all fours" yazılıyordu (29 Aralık). İlk küme bu bedenlerin
# hiçbirine uymaz ve fok gibi kendi adıyla, kuralsız çizilir; ikincisi dört ayaklıdır, tam adıyla yazılır.
_ADI_YANILTAN = re.compile(r"\b(?:sea[ -](?:lion|horse|cow|elephant|hare|mouse|robin|swallow)|flying[ -](?:fox|squirrel|lemur)|bush[ -]baby|bearded[ -]pig)s?\s*$", re.I)
_IKI_SOZLU = re.compile(r"\b(?:mountain[ -]lion|prairie[ -]dog|raccoon[ -]dog|snow[ -]leopard|clouded[ -]leopard|water[ -]buffalo|mouse[ -]deer|musk[ -]ox|mountain[ -]goat)\s*$", re.I)


def _yavru_tarifi(tarif: str) -> str:
    """"the cub, a tiny tiger cub" -> "a tiny tiger cub": türü virgülden sonra yazar. Annesiyle çizilen yavruda gerçek hayvan bedeni istenmiyor, karede olduğu sorulmuyordu (1 Ocak)."""
    return re.sub(rf"^the\s+(?:{'|'.join(YAVRU)}|baby|little\s+one),\s+(?=an?\s[^,.]*\b(?:{'|'.join(YAVRU)}|baby|newborn)\b)", "", tarif, flags=re.I)


def gercek_beden(kahraman: str, son: str = "", yakin: bool = False, tutar: bool = False, ana: bool = False) -> str:
    """Kahraman gerçek bir hayvansa ve görsel stil (son) gerçekçiyse kendi türünün bedenini isteyen cümle, değilse "".
    yakin: bel altı kadraj dışında; tutar: sahnede bir şeyi çekiyor ya da tutuyor; ana: ana kare, kahraman yerde durur."""
    if CIZIM.search(son) or _yapma(kahraman) or re.search(r"\b(?:humanoid|anthropomorphic|robot\w*|mechanical|clockwork|toy|statue|half[- ]human)\b",
                                                          kahraman, re.I):
        return ""
    kahraman = _yavru_tarifi(kahraman)
    obek = re.sub(rf"\s+(?:{'|'.join(YAVRU)})\s*$", "", _ad_obegi(kahraman), flags=re.I)          # "a sea lion pup"
    if _ADI_YANILTAN.search(obek):
        return ""
    tur = ad = _ad(kahraman)
    if m := _IKI_SOZLU.search(obek):
        tur = re.findall(r"\w+", m[0].lower())[-1]
        ad = f"{m[0].strip().lower()}{f' {ad}' if ad in YAVRU else ''}"
    elif ad in YAVRU and (m := re.search(rf"(\w+)\s+{ad}\b", kahraman, re.I)) and (m[1].lower() in _HAYVAN_ADI | _YARATIKLAR or ad not in _HAYVAN_ADI):       # "tiger cub"
        tur = m[1].lower()
        ad = f"{tur} {ad}"
    elif m := re.search(r"\b(?:hatchling|newborn|infant|baby)\b(?!-)", _ad_obegi(kahraman), re.I):
        ad = f"{m[0].lower()} {ad}"
    if tur in ("turtle", "tortoise") and ad != tur:
        deniz = tur == "turtle" and re.search(r"\b(?:sea|ocean|flippers?|leatherback|loggerhead)\b", kahraman, re.I)
        return YENI_KAPLUMBAGA.format(
            tur=f"sea {tur}" if deniz else tur, yuzgec=", thin paddle flippers as long as its body" if deniz else "",
            kum=", coarse grains of sand as big as its eyes" if re.search(r"\b(?:sand|sandy|beach|dunes?)\b", kahraman, re.I) else "")
    for ortu, durus, adlar in HAYVANLAR:
        if tur in adlar.split():
            # Giysi ilk cümlede ya da "The wolf wears a red scarf" cümlesinde; dünya tarifindeki asılı atkı onun değildir
            c = _cumleler(kahraman)
            if ana and tur in _DOGRULAN and not _DIK_DURAN.search(c[0]):
                durus = DORT_AYAK_ANA
            giysi = " ".join(x for x in c[:1] + [x for x in c[1:] if re.search(r"\b(?:wears|wearing)\b", x, re.I)] if GIYINIK.search(x))
            return (GERCEK + (GIYSI if giysi and not yakin else "")).format(
                ad=ad, doga="" if tur == "dragon" else " photographed in nature", ortu=ortu,
                durus=durus + (TUTAR.get(ortu, "") if yakin and tutar else KUS_DURUSU if ana and ortu == "feathers" and tur != "penguin" and BAGLI.search(giysi) else ""), bag=" and strapped" if BAGLI.search(giysi) else "")
    return ""


def melez_beden(kahraman: str, ikinci: str = "") -> str:
    """Kahraman yarı insan yarı hayvansa (Şahmeran, deniz kızı, at adam) iki yarısını tek beden diye anlatan cümle, değilse "". ikinci: karedeki
    insanın tarifi; giysisi ve bacakları kahramana geçmesin diye yalnız onun olduğu söylenir."""
    if MAKINELER.search(_ad_obegi(kahraman)) or gercek_beden(kahraman):
        return ""
    if m := _MELEZ_ASAGI.search(kahraman):
        ust, alt = m[1].lower(), m[2]
    elif (m := _MELEZ_KUYRUK.search(kahraman)) and re.search(r"\b(?:mermaid|merman|naga|nagini|lamia|gorgon|siren)\b", _ad_obegi(kahraman), re.I):
        ust, alt = "waist", m[1]
    else:
        return ""
    if not _MELEZ_HAYVAN.search(alt):       # "from the waist down a long red skirt" giysidir
        return ""
    bas = "a human head and face" if ust.startswith(("shoulder", "neck")) else "a human head, arms and chest"
    metin = MELEZ.format(bas=bas, ust=ust, alt=alt[:1].lower() + alt[1:])
    adi = re.split(r",|\b(?:is|with|has)\b", ikinci)[0].strip().rstrip(".")
    if not adi or cogul(ikinci) or canli_hayvan(ikinci) or melez_beden(ikinci) or _makine(ANATOMI, ikinci) != ANATOMI:
        return metin
    giyinik = GIYINIK.search(re.sub(r"\b(?:crown|necklace|pendant|anklet|ribbon)\b", " ", kahraman)) or re.search(r"\b(?:shirt|top|tunic|robe|dress|gown|armou?r)\b", kahraman, re.I)
    return f"{metin} Only {adi[:1].lower() + adi[1:]} {'' if giyinik else 'wears clothes and '}walks on two legs."


def _adi(tarif: str) -> str:
    return (re.split(r"[,.;!?]|\b(?:is|with|made|of|in|on|has)\b", _virgulsuz(tarif))[0].lower().split() or [""])[-1]


def _gecer(tarif: str, metin: str) -> bool:
    """Tarifin adı ("the scratched bank card, with ..." -> card) metinde geçiyor mu?"""
    ad = _adi(tarif)
    return bool(ad and re.search(rf"\b{re.escape(ad)}(?:e?s)?\b", metin, re.I))


def _kalabalik(ozel: str, bas: str, ikinci: str = "") -> tuple[str, str]:
    """(sahnede kahramandan başkalarını anlatan ilk cümle, onların adı), yoksa ("", ""). Dünya tarifinde de geçiyorlarsa ana görselde
    zaten vardırlar; kahraman ya da ikinci kişi çoğulsa ("Two brothers", "the village children") onu anan sözcük kalabalık sayılmaz."""
    kendileri = {_ad(bas), _ad(ikinci)}
    # Penguen filminde "the warm breath of the crowd" penguen sürüsüdür, "many other people" insan çizdirirdi. Pazardaki tilkinin çevresi insandır.
    cogulu = _HAYVAN_COGULU.get(_ad(bas), f"{_ad(bas)}s")
    kendi_turu = cogulu if _ad(bas) in _HAYVAN_ADI and re.search(rf"\b{cogulu}\b", f"{' '.join(_cumleler(bas)[1:])} {ozel}", re.I) else ""

    def baskasi(m: re.Match, x: str) -> bool:
        ad, once = m[0].lower(), x[:m.start()]
        if _KISI_FIILI.match(x, m.start()):
            return False
        if ikinci and ad in ("men", "women", "children", "kids", "people") and re.search(r"\bthe\s+$", once, re.I) and not canli_hayvan(ikinci) and _ad(ikinci) not in ("robot", "android", "droid"):
            return False                # "the men shake hands": kahraman ve ikinci kişi
        if ad == "crowd" and re.search(r"(?:\w[^\Ws]s|people|men|women|children)\s+$", once, re.I):
            # "Boats crowd the harbor": fiildir. Kalabalık ancak "faces crowd" ya da "dark bodies crowd" gibi canlıların kendisiyse vardır.
            bedenler = r"|bodies|backs|heads|shoulders" if kendi_turu or _ad(bas) not in _HAYVAN_ADI else ""
            return bool(re.search(rf"\b(?:faces|figures|hands{bedenler}{'|' + kendi_turu if kendi_turu else ''})\s+$", once, re.I))
        return ad not in kendileri and not _KALABALIK_ONU.search(once) and not _KALABALIK_ARDI.match(x[m.end():])

    def turu(x: str) -> str:
        if BULANIK.search(x):
            return ""
        for m in INSANLAR.finditer(x):
            if baskasi(m, x):
                if kendi_turu and re.fullmatch("crowds?|mobs?|hordes?|arm(?:y|ies)", m[0], re.I):
                    return f"other {kendi_turu}"
                return f"other {m[0].lower()}" if re.fullmatch("robots|zombies|demons|monsters", m[0], re.I) else "other people"
        # "Thousands of tiny glowing birds" (207. prova, 1 Ocak): "many other animals" çocuğun çevresine koyun ve dana doldurdu. Sürü kendi adıyla istenir
        suru = next((m[0].lower() for m in SURU.finditer(x) if baskasi(m, x)), "") if BUYUK_KALABALIK.search(x) else ""
        return f"other {suru}" if suru and suru == cogulu else suru

    if turu(" ".join(_cumleler(bas)[1:])):
        return "", ""
    return next(((c, turu(c)) for c in _cumleler(ozel) if turu(c) and _kadraj_no(c, bas) is None and not BASKA_YER.match(c)), ("", ""))


def _gemideki(bas: str, ozel: str, kalabalik: str) -> str:
    """Kahraman suda yüzerken anılan kalabalık bir gemideyse geminin adı, değilse ""."""
    gemi = _GEMIDE.search(kalabalik)
    yuzer = r"(?:swims?|swimming|treads water|treading water)\b(?!\s+(?:cap|goggles|suit|trunks))"
    return gemi[1].lower() if gemi and (re.search(rf"\b(?:as|while)\s+(?:he|she)\s+(?:is\s+)?{yuzer}", ozel, re.I) or any(_ozne_isi(bas, rf"(?:[^.;]*?\s)?{yuzer}", c) for c in olaylar(ozel))) else ""


def _kalabalik_kimligi(kimlik: str, kimler: str) -> str:
    """Kimlik cümlesinin, kalabalığın çizilmesini engelleyen "aynı eşyalar" ve "her şey bir kez" istekleri çıkmış hâli."""
    yeni_yer = kimlik in (YER_KIMLIK, KISA_YER_KIMLIK)
    kimlik = re.sub(r"\s*Every object exists only once(?: in the image)?\.", "" if yeni_yer else " " + KALABALIK_KIMLIK.format(kimler), kimlik)
    return kimlik.replace("Same objects, location,", "Same location,")


def kucaktaki(bas: str, ozel: str, ikinci: str) -> str:
    """Tek bir insan kahramanın bu sahnede kucakladığı ya da taşıdığı ikinci kişinin adı ("the brown puppy"), yoksa ""."""
    adi = re.split(r",|\b(?:is|with|has)\b", ikinci)[0].strip().rstrip(".")
    if not adi or COGUL.match(bas) or canli_hayvan(bas) or _makine(ANATOMI, bas) != ANATOMI:
        return ""
    # Fiilin doğrudan nesnesi ikinci kişi olmalı: "carries the lantern while the boy runs" kucaklama değildir
    nesnesi = (rf"\s+(?:(?:up|over)\s+)?(?:(?:the|a|an|his|her|their)\s+)?(?:(?!(?:the|an?|and|while|as|but|with|for|to|past)\b)[\w-]+\s+){{0,3}}"
               rf"{re.escape(adi.split()[-1])}\b(?!['’]s)")
    kucak = re.search(rf"\b(?:{_SARILIR}|{_TASIR}){nesnesi}|\b{_SARILIR}\s+(?:it|him|her)\b", ozel, re.I)
    # "The son hugs her": saran ikinci kişidir, kahramanın kolları değil
    if kucak and re.search(rf"\b{re.escape(adi.split()[-1])}\s+(?:\w+ly\s+|then\s+)?$", ozel[:kucak.start()], re.I):
        return ""
    # "The girl picks it up and hugs it" (kukla, uydurma film, 1 Ocak): saran kızdır; kahramana "iki kolu kızı tutuyor" yazılıyor, denetçi de onu soruyordu
    bu = re.split(r"(?<=[.!?])\s+", ozel[:kucak.start()])[-1] if kucak else ""
    if re.match(rf"(?:the\s+)?(?:[\w-]+\s+){{0,2}}?{re.escape(adi.split()[-1])}\b(?!['’])", bu, re.I) and not re.search(r"\b(?:and|while|as|but|then|until|before)\s+(?:he|she|it)\b|,\s+(?:he|she)\b", bu, re.I):
        return ""
    # Sırt çantasında ya da sepette taşınanı kollar tutmaz
    kapta = kucak and re.match(r"[^.;]{0,20}\b(?:in|inside)\s+(?:his|her|a|an|the)\s+(?:[\w-]+\s+){0,2}(?:\w*pack|bag|basket|sack|sling|crate|"
                               r"box|cage|cart|bucket|pocket|hood|wheelbarrow)\b", ozel[kucak.end():], re.I)
    # "Hold the Deniz" kimi tuttuğunu söylemez, "the boy Deniz" söyler
    return (yan if (yan := _yan_adi(ikinci)).endswith(f" {adi.split()[-1]}") else adi[:1].lower() + adi[1:]) if kucak and not kapta else ""


# "He lifts the lost boy up to the platform clock" çocuğu iki kez çizdirdi: biri yerde ayakta, öteki başsız havada (28 Aralık). "Lifts ... off the ground with
# both arms" yerde bıraktı, "holds ... high in his arms, ... feet far off the ground" ve "sits on his shoulders" tek çocuk çizdirdi.
_KALDIRIR = r"\b(?:lifts|hoists|picks|scoops|swings)"
_KALKAN_YER = (r"(?:\s+(?:up|high))*(?:\s+(?:off|from)\s+(?:the\s+)?(?:ground|floor|snow|grass|sand|street|pavement|deck)|\s+(?:up\s+)?(?:in|into|with|in\s+between)\s+(?:both\s+(?:of\s+)?)?(?:his|her|both)\s+(?:strong\s+)?arms|"
               r"\s+(?:in|into)\s+the\s+air)*(?:\s+(?:up|high|again))*")


def kaldirdigi_yaz(bas: str, ozel: str, ikinci: str, yakin: bool = False) -> str:
    """Kahramanın kaldırdığı kişi havada ve bir kez görünsün diye sahne cümlesinin yeni yazımı; kaldırma yoksa sahne aynen döner.
    yakin: bel altı kadraj dışında, ayaklar yazılmaz."""
    from otonom_denetci import _insan

    if not ikinci or COGUL.match(bas) or _insan(bas) != 1 or _insan(ikinci) != 1:
        return ozel
    ad = "|".join(re.escape(x) for x in {*adlari(ikinci), *_ozel_ad(ikinci)})
    kalip = re.compile(rf"{_KALDIRIR}(?P<once>\s+up)?\s+(?P<kim>(?:(?:the|his|her)\s+(?:(?!(?:and|from|of)\b)[\w-]+\s+){{0,3}}?)?(?:{ad})|him|her)\b(?!['’])(?P<yer>{_KALKAN_YER})"
                       r"(?P<omuz>\s+(?:up\s+)?(?:onto|on|to)\s+(?:his|her)\s+(?:broad\s+|own\s+)?shoulders)?(?P<hedef>\s+(?:to|toward|towards)\s+(?:the|a|an|his|her)(?:\s+(?!(?:and|so|while|as|until|who|that)\b)[\w-]+){1,4})?"
                       r"(?=\s*(?:[,.;]|$|(?:and|so|while|as|until|to\s+(?!(?:the|an?|his|her|its)\b)\w+)\b))", re.I)

    def yaz(m: re.Match) -> str:
        if not (m["once"] or m["yer"] or m["omuz"] or m["hedef"]):       # "lifts her": saçını, elini de kaldırıyor olabilir
            return m[0]
        kim = m["kim"]
        ayak = {"him": "his", "her": "her"}.get(kim.lower(), f"{kim}'s")
        if m["omuz"]:
            return f"carries {kim} sitting high on {'her' if re.search(r'her', m['omuz'], re.I) else 'his'} shoulders"
        hedef = f", next to {re.sub(r'^ *(?:to|towards?) +', '', m['hedef'], flags=re.I).strip()}" if m["hedef"] else ""
        return f"holds {kim} high in both arms{'' if yakin else f', {ayak} feet far off the ground'}{hedef},"

    return re.sub(r",(?=\s*[,.;]|$)", "", kalip.sub(yaz, ozel, count=1))


# "A fisherwoman, 35 years old" (uydurma film, 1 Ocak) cinsiyetsiz sayılınca kurtardığı oğlan iki sahnede yoktu
_ERIL, _DISIL = (re.compile(rf"\b(?:{x})\b(?!(?<!\bhe)(?<!\bshe)['’]s\b)", re.I) for x in (          # "An old fisherman's widow", "the king's daughter" (1 Ocak): cinsiyeti tamlayan söylemez
r"(?:fisher|fire|police|post|mail|business|sales|sports|cave|crafts|horse|boat|ferry|milk|camera|gentle|herds|hunts|lumber|mountain|noble|sea|swords|"
                                                            r"watch|work|trades|guards|rifle|"
                                                            r"night\s*watch)?m[ae]n|(?:cow|school|stable|shepherd|paper|altar)?boys?|(?:step|grand)?(?:brother|father|son)|uncle|nephew|grandpa|husband|king|prince|"
                                                            r"(?:bride)?groom|emperor|sultan|monk|waiter|wizard|duke|"
                                                            r"he|his|him|bearded?|moustache|mustache",
                                                            r"\w*wom[ae]n|(?:cow|school|flower|shepherd|paper)?girls?|(?:step|grand)?(?:sister|mother|daughter)|aunt|niece|grandma|wife|queen|princess|bride|empress|"
                                                            r"nun|waitress|actress|witch|ballerina|duchess|lady|mermaid|"
                                                            r"seamstress|midwife|she|hers?"))


_ERKEK_YAKIN = "grandfather|grandpa|granddad|father|dad|papa|uncle|husband|brother|son|grandson"
_KADIN_YAKIN = "grandmother|grandma|granny|mother|mom|mum|mama|aunt|wife|sister|daughter|granddaughter"


def _yakinligi(bas: str, ikinci: str) -> list[str]:
    """İkinci kişinin ağzından kahramanın adı olabilecek yakınlık sözleri: dedenin yanındaki torun için "her grandfather" kahramandır."""
    yakin = _ERKEK_YAKIN * (not _DISIL.search(bas)) + "|" + _KADIN_YAKIN * (not _ERIL.search(bas))
    if _COCUK_SOZU.search(ilk := (_cumleler(bas) or [""])[0]):          # on iki yaşındaki kızın sahnesinde "Her mother waves from a small island" kızın kendisi değildir
        yakin = "|".join({*yakin.split("|")} & {"brother", "son", "grandson", "sister", "daughter", "granddaughter"})
    elif _YASLI_SOZU.search(ilk):
        yakin = "|".join(a for a in yakin.split("|") if a not in ("grandson", "granddaughter"))
    return [a for a in yakin.split("|") if a and ikinci and not canli_hayvan(bas) and not re.search(rf"\b{a}\b", ikinci, re.I)]


def _genel_ad(bas: str, ikinci: str) -> list[str]:
    """Tarifte işiyle geçen kahramanı sahnede anan genel adların kalıpları: "A retired tram driver of seventy-eight" için "the old man", torununun
    ağzından "her grandfather". İkinci kişinin tarifinde geçen ad onundur, yaşı ayırmıyorsa. "Whispers into the old man's ear"de adam sayılmayınca
    torunun yanında hiç çizilmiyordu (29 Aralık)."""
    if canli_hayvan(bas):
        return [rf"\b{a}\b" for a in ("animal", "creature", "beast") if not re.search(rf"\b{a}\b", ikinci, re.I)]
    adlar = ["child", "kid"] + ["man", "boy"] * (not _DISIL.search(bas)) + ["woman", "girl", "lady"] * (not _ERIL.search(bas))
    yas = r"(?:young|younger|little|small)" if _GENC.search(bas.lower()) else r"(?:old|older|elderly|aged)"
    onun = [a for a in adlar if re.search(rf"\b{a}\b", ikinci, re.I)]
    yakin = _yakinligi(bas, ikinci)
    return ([rf"\b{a}\b" for a in adlar if a not in onun] + [rf"\b{yas} {a}\b" for a in onun if not re.search(rf"\b{yas}\b", ikinci, re.I)]
            + ([rf"\b(?:his|her|its|their|the) (?:[\w-]+ )?(?:{'|'.join(yakin)})\b"] if yakin else []))


def yalniz_ikinci(bas: str, ozel: str, ikinci: str) -> bool:
    """Yakın planda yalnız ikinci kişi mi görünüyor: "The younger brother looks upward from the darkness. ... Close-up of the face." Kahramanın tarifi
    ve görseli verilince aynı yakın plana iki yüz sığdırılır ya da kardeşe kahramanın montu giydirilir."""
    if not ikinci or cogul(ikinci) or re.search(r"\b(?:both|two|their|the) faces\b", ozel, re.I):
        return False
    ozel = tek_olcek(ozel, bas)
    return "outside the frame" in kadraj(ozel, bas) and ikincinin_isi(bas, ozel, ikinci)


def ikincinin_isi(bas: str, ozel: str, ikinci: str) -> bool:
    """Sahnenin olayını ikinci kişi mi yapıyor, kahraman hiç anılmıyor mu ("The rival lies on the slick track, clutching his knee.")."""
    adi, olay = re.sub(r"^(?:an?|the)\s+", "", re.split(r",|\b(?:is|with|has)\b", ikinci)[0].strip().rstrip("."), flags=re.I), olaylar(ozel)
    # "He halts abruptly, the assistant and son walking closely beside him": baştaki "He" kahramandır. Yardımcının işi sayılınca kahraman kendi yakın planından
    # bütünüyle düştü, sahne "başka bir yer" diye yazıldı (31 Aralık, yaşlı arıcı).
    if not adi or not olay or not re.match(rf"(?!(?:he|she|it|they|both)\b|(?:his|her|its)\b.*\b(?:him|her|it)\b)(?:[A-Z][a-z]+(?:ing|ed)?\b[^,]{{0,50}},\s+)?(?:the\s+)?{re.escape(adi)}\b(?!['’])", olay[0], re.I):
        return False
    kahraman = [rf"\b{re.escape(a)}\b" for a in {_ad(bas), *_ozel_ad(bas)} if a and a not in adi.lower().split()] + _genel_ad(bas, ikinci)
    kadin, erkek = (re.search(p, ikinci, re.I) for p in (r"\b(?:woman|girl|sister|mother|grandmother|wife|daughter|queen|princess|she|her)\b",
                                                        r"\b(?:man|boy|brother|father|grandfather|husband|son|king|prince|he|his)\b"))
    # "The rival kneels in the snow and he lowers the sword": bağlaçtan sonraki yeni özne kahramandır. Düello finalinde samuray kareden düşüyor, sahne başka bir yer sayılıyordu
    from otonom_denetci import _cinsi
    cins = _cinsi(bas) or ("woman" if re.search(r"\bwearing\b[^.]*\b(?:dress|blouse|skirt|gown|sari)\b", bas, re.I) else "man" if re.search(r"\b(?:\w*beard(?:ed)?|stubble|goatee|mo?ustache)\b", bas, re.I) else "")
    if re.search(rf"[\w,]\s+(?:and|but)\s+(?:{'he' if cins in ('man', 'boy') else 'she' if cins in ('woman', 'girl') else 'he|she|it'})\s+(?!(?:is|was)\b)\w+", olay[0], re.I):
        return False
    # "In a dark chapel, the monk shelters the flame with his palm. He is smiling" (mumcu kadın ve keşiş, 2 Ocak): tarifinde cinsi yazmayan keşişe "he" denir, kahraman kadındır
    baskasinin = r"\b(?:he|him|his)\b" if kadin or not erkek and cins in ("man", "boy") else r"\b(?:she|her|hers)\b" if erkek or cins in ("woman", "girl") else r"\b(?:he|him|his|she|her|hers)\b"
    birlikte = (r"\b(?:them|they|their|both|together|each other|one another|two|embrac\w*|hug\w*)\b|\b(?:in|into) (?:his|her) arms\b|"
                r"\b(?:on|onto) (?:his|her) (?:lap|back|shoulders?)\b|\b(?:his|her|its) (?:rescuer|savio(?:u)?r|friend|companion|partner|owner|master)\b|"
                # "clings to his back", "whispers in his ear", "licks its face": dokunulan kahramandır
                r"\b(?:cling|lean|whisper|hold|grab|grip|clutch|lick|nuzzl|kiss|touch|strok|pat|tug|bit|sniff|nudg)\w*\b[^.;]{0,30}?\b(?:his|her|its) "
                r"(?:face|cheeks?|ears?|neck|back|chest|shoulders?|arms?|hands?|sleeves?|side|fur|muzzle|nose|head)\b"
                + (r"|\b(?:while|as|and|when|before|until) it\b" if canli_hayvan(ikinci) else ""))
    # "The younger brother grips him": öteki kişi. "The ice walls press in around him": yer bildiren sözün ardındaki zamir ikinci kişinin kendisidir
    nesne = (r"(?<!\baround )(?<!\babove )(?<!\bbehind )(?<!\bbeside )(?<!\bbelow )(?<!\bover )(?<!\bnear )(?<!\bof )(?<!\bbeneath )\b(?:him\b|her\b(?=\s*(?:[,.;]|$|"
             r"(?:and|as|with|in|on|at|to|from|by|for|while|into|towards?|through|over)\b)))")
    # Omzunun üstünden ya da arkasından bakılan kahraman da kadrajdadır
    return not re.search("|".join([birlikte, baskasinin, nesne, *kahraman]), " ".join(olay), re.I) and not re.search(
        "|".join([r"over[- ]the[- ]shoulder|\btwo[- ]shot", *(rf"\b(?:behind|beside|past|over) (?:the )?{x[2:]}" for x in kahraman)]), ozel, re.I)


# "He looks up and sees the old woman ... Close-up of the face": kadının görseli de verilince kadın adamın arkasında durdu, adam ona sırtı dönük bakıyordu.
_BAKAR = (r"(?:(?:sees?|seeing|spots?|notices?|recogni[sz](?:es?|ing)|watch(?:es|ing)?|fac(?:es?|ing))|"
          r"\b(?:looks?|looking|star(?:es?|ing)|gaz(?:es?|ing)|glanc(?:es?|ing)|turn(?:s|ing)?(?!\s+(?:the|an?)\b)|"
          r"(?:lift|rais|tilt)(?:e?s|ing)\s+(?:his|her|its|their)\s+(?:[\w-]+\s+)?(?:face|head|eyes|gaze|chin)|(?:his|her|its|their)\s+(?:[\w-]+\s+)?(?:eyes|gaze))\b"
          r"[^.;]{0,60}?\s(?:at|towards?|to))")

DISARIDA = "just outside the frame"
# "the old woman at the top of the stairs": uzaktaki yeri de kadrajın dışındadır, yazılı kalırsa merdiven yüzün önüne çizilir
_UZAKTA = r"(?:\s+(?:at|across|down|over|above|below|behind|near|under|by|in|on)\s+the\s+(?!(?:mirror|reflection|glass|window|water|puddle|photo\w*|picture|screen)\b)[^,.;]*?(?=[,.;]|\s+(?:and|while|as|but|then)\b|$))?"


def bakilan_ikinci(bas: str, ozel: str, ikinci: str) -> str:
    """Yüzün yakın planında ikinci kişi yalnız bakılan kişiyse sahnenin onu kadrajın dışında bırakan yazımı, değilse ""."""
    ozel = tek_olcek(ozel, bas)
    if not ikinci or COGUL.match(bas) or _kadraj_no(ozel, bas) != YAKIN_YUZ or re.search(r"\b(?:both|two|together|each other|one another|faces)\b", ozel, re.I):
        return ""
    ad = "|".join(re.escape(x) for x in {_ad(ikinci), *_ozel_ad(ikinci)} if x)
    yeni = re.sub(rf"\b({_BAKAR})\s+(?:(?:the|her|his|its|their)\s+(?:[\w-]+\s+){{0,3}}?)?(?:{ad})\b(?!['’]s){_UZAKTA}",
                  rf"\1 {'something' if canli_hayvan(ikinci) else 'someone'} {DISARIDA}", ozel, flags=re.I)
    # "He turns to the old woman and she strokes his cheek", "... the dog on his shoulder", "... the old woman in the mirror": kadrajın içinde
    icerde = re.search(rf"{DISARIDA}(?:,?\s+(?:(?:and|while|as|who|which|that|whose)\s+(?:he|she|it|they|her|its|their|the)\b|who\b|which\b|that\b|whose\b)|\s+(?!(?:and|as|while|but|then|before|after|until)\b)\w)", yeni, re.I)
    iki_cins = re.search(r"\b(?:he|his|him)\b", yeni, re.I) and re.search(r"\b(?:she|her|hers)\b", yeni, re.I)
    baska = [x for x in re.findall(r"\bthe\s+(?:[\w-]+\s+){0,2}?(man|woman|boy|girl|child|animal|creature|bird)\b", yeni, re.I) if x.lower() != _ad(bas)]
    return yeni if yeni != ozel and not (icerde or iki_cins or baska or re.search(rf"\b(?:{ad})\b", yeni, re.I)) else ""


def _iki_kol(bas: str, ozel: str, ikinci: str) -> str:
    """Kucaklayan kahramanın kollarının sayısını ve işini söyleyen cümle; sahne kollarını zaten anlatıyorsa ""."""
    adi = kucaktaki(bas, ozel, ikinci)
    return (BEBEK_KOL if bebek(ikinci) else IKI_KOL).format(adi) if adi and not KOLLAR_YAZILI.search(ozel) else ""


# Yerdeki iz, gölge, çatlak eşya değildir: "the camel hoofprints" gri masada tek başına çizilince parmaklı bir kum kalıbı çıktı, referansı da
# sahnenin metninden 300 harf yedi (29 Aralık). Bunlar eşya diye çizilmez, sahnenin kendi cümlesinden çizilir. "The blueprint" kâğıttır, kalır.
_ESYA_DEGIL = re.compile(r"\b(?:(?:foot|hoof|paw|boot|shoe|claw|hand|palm|finger|t[iy]re|wheel)[\s-]?prints?|tracks|trails?|shadows?|reflections?|cracks?|stains?|puddles?)$", re.I)


def _bakilan_nesne(tarif: str, ozel: str) -> str:
    """Ana nesnenin tarifi, sahnenin eylemi onu gerçekten anıyorsa; anmıyorsa "": referansı verilen nesne kareye girer."""
    # "The loaf is already broken in two", "hands one half of the bread": bütün ekmeğin fotoğrafı yarımların yanına bir de bütününü çizdirir
    if tarif and re.search(rf"\balready\s+broken\s+in\s+two\b|\b(?:one|other|each)\s+half\s+of\s+(?:the|his|her)\s+(?:[\w-]+\s+){{0,3}}?{re.escape(_adi(tarif) or '-')}\b", ozel, re.I):
        return ""
    return tarif if _gecer(tarif, ozel) and not _ESYA_DEGIL.search(_ad_obegi(tarif)) else ""


# "Real live-action adventure film frame, sweeping natural landscape": ilaç kesesinin düz gri zemindeki fotoğrafı dağ manzarasının önünde çizildi (223. deneme, 1 Ocak).
# Eşyanın ve ikinci kişinin tek başına görselinde filmin görünümünden manzara, sokak ve hava düşer; ışık, renk ve doku kalır.
_MANZARA_SOZU = re.compile(r",\s*(?!\s*(?:[\w-]+\s+){0,7}?(?:colou?rs?|palette)\b)[^,.;|]*\b(?:landscapes?|scenery|vistas?|horizon|scale|streets?|ruins|desert|rain|snow|mist|smoke|fog|city|skyline)\b[^,.;|]*(?=[,.;|]|$)", re.I)


def mekansiz_stil(son: str) -> str:
    return son if CIZIM.search(son) else re.sub(r"\b(?:neon-lit\s+night\s+city|post-apocalyptic|monumental)\s+(?=film\b)", "", _MANZARA_SOZU.sub("", son), flags=re.I)


_UZATILAN = re.compile(r"\b(?:ladder|plank|board|stretcher)s?$", re.I)


def ustune_yatilir(nesne: str, ozel: list[str]) -> bool:
    """Kişinin üstüne yattığı ya da üstünde süründüğü merdiven, kalas, sedye: yerde yatar."""
    ad = _adi(nesne) if nesne else ""
    return bool(ad and _UZATILAN.search(ad)) and any(re.search(
        r"\b(?:l(?:ies|ying)|crawl(?:s|ing)|inch(?:es|ing))\b[^.;]{0,60}?\b(?:on|along|across|over)\s+(?:top\s+of\s+)?(?:the|his|her|its)\s+"
        rf"(?:(?!(?:and|beside|near|with|to|towards?|from|by|under|behind|at|in|on|against)\b)[\w-]+\s+){{0,4}}?{re.escape(ad)}\b", o, re.I) for o in ozel)


# "Gentle handheld movement, ..., natural skin tones, visible skin pores": gerçek fotoğraf modeli eşyayı bir elin içinde çizdi. Arşivdeki üç eşya görselinden bu sözler yazan
# ikisinde el var (clbi6f7x, e0r6w7s4), yazmayan üçüncüsünde yok. Eşyanın tenle işi yoktur.
_TEN_SOZU = re.compile(r",\s*(?:(?!and\b)[\w-]+\s+){0,3}?skin(?:\s+(?:and\s+)?[\w-]+)*(?=\s*(?:[,.;]|$))", re.I)


def tensiz_stil(son: str) -> str:
    """Filmin görünüm sözü, eşyanın tek başına fotoğrafı için: kamera aleti ve ten çıkar, ışık, renk ve gren kalır."""
    from otonom_gercek import aletsiz

    return son if CIZIM.search(son) else _TEN_SOZU.sub("", aletsiz(son, True))


def nesne_prompt(tarif: str, son: str, yatik: bool = False) -> str:
    son = tensiz_stil(mekansiz_stil(son))
    if yatik:       # duvara dayalı çizilen merdiven buzda da dik durdu
        return f"{'Picture' if CIZIM.search(son) else 'Product photograph'} of {tarif} It lies flat on the floor, full length, seen whole from a low side angle, alone on a plain gray floor. {son}".strip()
    return f"{'Picture' if CIZIM.search(son) else 'Product photograph'} of {tarif} The object alone, seen whole from a slight angle, on a plain gray surface. {son}".strip()


# Önden çizilen köpeğin gövdesi görünmüyordu: tarifi yalnız gözünün üstünde kara leke olan beyaz köpeğe bir sahnede böğründe ikinci bir leke geldi, ötekilerde yoktu
# (31 Aralık provası). Yandan duran portre postunu bütün sahnelere gösterir. "its body seen from the side ... from the nose to the tail visible" kedinin arkasını kareden taşırdı;
# başı söylenmeyen köpek yana baktı, lekesi öbür gözüne geçti.
YANDAN_PORTRE = "turned three-quarters to the side so that its whole flank shows, its head turned toward the camera, small in the frame with empty space on both sides, the whole body visible"


# Filmin ülkesi, kenti ya da çağı. Yan karakterin portresi düz duvar önünde, filmi bilmeden çiziliyordu: ortaçağ dökümhanesinin keşişi ("a man of forty with a
# shaved face and short black hair, wearing a black wool habit") kimonolu bir Zen keşişi oldu, ana karedeki ustanın yanında durmadı (31 Aralık provası).
_CAG = re.compile(r"\b(?:medieval|prehistoric|feudal|renaissance|colonial|victorian|edwardian|(?:\d+(?:th|st|nd|rd)|[a-z]+teenth|twentieth|twelfth|eleventh|tenth)[- ]century)\b", re.I)
_ULKENIN = re.compile(r"\b(?:Ottoman|Roman|Viking|Byzantine|French|Dutch|Greek|Swiss|Czech|Thai|Turkish|Arab|Welsh|Iraqi|Pakistani|Inuit|Maya|Aztec|Inca|Berber|Mongol|Celtic|Slavic|Nordic|"
                      r"Balkan|(?<!^)(?!Christian|Martian|Human|Corinthian)[A-Z][a-z]{2,}(?:ese|ish|ian|ean|[a-z]an))\b(?!\s+(?:rugs?|carpets?|kilims?|blinds?|masks?|lanterns?|windows?|doors?|vases?|screens?|garden|restaurant|"
                      r"caf[eé]|bakery|marble|leather|tiles?|style|teas?|coffee|baths?|cat|shepherd|market)\b(?!\s+hall))")
_KENTTE = re.compile(r"\b(?:Istanbul|Ankara|Izmir|Bursa|Cappadocia|Tokyo|Kyoto|Paris|London|Venice|Rome|Berlin|Vienna|Prague|Moscow|Cairo|Delhi|Mumbai|Beijing|Shanghai|Seoul|Lisbon|Madrid|"
                     r"Naples|Amsterdam|Athens|Marrakech|Havana|Dublin|Edinburgh|New York|Chicago|Brooklyn|Manhattan|Texas|Alaska)\b|"
                     r"(?<=\bin )(?!(?:January|February|March|April|June|July|August|September|October|November|December|Christmas|Easter|Ramadan|Autumn|Winter|Spring|Summer)\b)"
                     r"[A-Z][a-z]{3,}\b(?!\s+(?:style|colou?rs?|fashion)\b)")
_ON_YILDA = re.compile(r"\b(?:in|of) (?:the )?((?:eighteen|nineteen|twenty|seventeen|sixteen|fifteen)[- ]\w+s|1[0-9]\d0s)\b", re.I)


# Kalede ya da antik harabede dolaşan bugünün insanına çağ yazılmaz
_BUGUNDEN = re.compile(r"\b(?:jeans|denim|sneakers|trainers|hoodie|sweatshirt|backpack|t-shirt|sunglasses|(?:smart)?phones?|headphones|baseball cap|tracksuit|jersey|parka|windbreaker|"
                       r"zip\w*|nylon|modern|high-visibility|hi-vis|laptop|drone)\b", re.I)


# Kimonolu kahramanın tapınak avlusundaki haydutlar Avrupalı gladyatörler gibi çizildi (216. prova, 1 Ocak): ülke yazmıyordu ama giysi söylüyordu
_GIYSININ_ULKESI = [(re.compile(rf"\b(?:{x})\b", re.I), y) for x, y in (
    (r"kimonos?|hakama|yukata|obi|geta|haori|samurai|geisha|ronin", "Japanese"), (r"hanfu|qipao|cheongsam", "Chinese"), (r"hanbok|jeogori", "Korean"),
    (r"sar(?:i|ee)s?|sherwani|dhoti|kurta|salwar", "Indian"), (r"fez|kaftan|caftan|janissary|bork", "Ottoman"), (r"keffiyeh|thobe|thawb|bisht", "Arab"), (r"toga|centurion|legionary", "Roman"))]


def filmin_yeri(bas: str, ikinciler: str = "") -> str:
    """Dünya cümlesinde ülke, kent ya da çağ yazıyorsa filmin adı: "Interior of a dim 17th-century Ottoman tavern, stone floors ..." -> "a 17th-century
    Ottoman film". Yazmıyorsa boş. Yapının adı yazılmaz: "a film set in a wooden railway station" portrenin düz duvarının yerine istasyonu çizdirdi."""
    ilk = next(iter(_dunya(_cumleler(bas))), "")
    kent, yil = _KENTTE.search(ilk), _ON_YILDA.search(ilk)
    sifat = list(dict.fromkeys(m[0] for x in (_CAG, _ULKENIN) for m in x.finditer(ilk) if not (kent and m.start() >= kent.start() and m.end() <= kent.end())))[:3]
    if not (sifat or kent):
        kendisi = " ".join(x for x in _cumleler(bas) if x not in _dunya(_cumleler(bas)))
        sifat = [y for x, y in _GIYSININ_ULKESI if x.search(kendisi) and not _ULKENIN.search(kendisi)][:1]
    if _BUGUNDEN.search(f"{bas} {ikinciler}"):
        sifat = [x for x in sifat if not _CAG.fullmatch(x) and x not in ("Roman", "Viking", "Ottoman", "Byzantine", "Maya", "Aztec", "Inca")]
    if not (sifat or kent or yil):
        return ""
    ad = " ".join([*(x.lower() if x.lower() in ("medieval", "prehistoric", "feudal", "colonial") else x for x in sifat), "film"])
    return (f"{'an' if ad[0].lower() in 'aeio' else 'a'} {ad}" + " set" * bool(kent or yil) + (f" in {kent[0]}" if kent else "") + (f" in the {yil[1]}" if yil else ""))


_BEBEK = re.compile(r"\b(?:bab(?:y|e)|infant|newborn)(?:\s+(?:baby|boy|girl|son|daughter|brother|sister|grandson|granddaughter))?$", re.I)


def bebek(tarif: str) -> bool:
    """Tek bir insan bebeği mi: "the baby, a 6-month-old baby wrapped in a yellow blanket". Yavru hayvan ("the baby, a newborn elephant calf", "a baby seal"),
    emekleme çağını geçen çocuk ve bebekli anne değildir."""
    obekler = [re.split(r",|\s(?:with|wearing|in|on|of|wrapped|swaddled|bundled|dressed|asleep|sleeping(?=\s+(?:in|on|under)\b)|who|whose|that)\b", x)[0].strip()
               for x in re.split(r",\s*(?=an?\s|\w+-)", (_cumleler(tarif) or [""])[0].rstrip(" ."), maxsplit=1)]
    baskasinin = re.search(r"\b(?:her|his|their|and|\w+ing\s+(?:an?|the))\b", obekler[-1], re.I)
    return bool(_BEBEK.search(obekler[-1])) and not baskasinin and not gercek_beden(tarif) and not cogul(tarif) and not (_HAYVAN_ADI | _YARATIKLAR | {"doll", "robot"}) & set(" ".join(obekler).lower().split())


def ikinci_prompt(tarif: str, son: str, yer: str = "") -> str:
    """yer: filmin_yeri. Yalnız insanın portresine yazılır; hayvanın cinsi zaten adındadır."""
    from otonom_denetci import _insan

    son = mekansiz_stil(son)
    if yer and _insan(tarif) and not CIZIM.search(son):
        tarif = f"{tarif.rstrip(' .')}, {'characters' if cogul(tarif) else 'a character'} of {yer}."
    if (n := cogul(tarif)) and not CIZIM.search(son):
        return f"Full-body group portrait of {tarif} {'The two of them' if n == 2 else 'They'} stand side by side in front of a plain gray wall, everyone visible from head to toe. {son}".strip()
    if bebek(tarif):         # "Standing alone": altı aylık bebek ayakta çiziliyordu
        return f"Full-body portrait of {tarif} Lying alone on its back on a plain light gray blanket, the whole body visible. {son}".strip()
    durus = f"Alone in front of a plain gray wall, {YUZER_DURUS}" if _uzuvsuz(tarif, _YUZER) else "Standing alone in front of a plain gray wall"
    dort_ayak = _ikinci_hayvan(tarif, son).get("ortu") == "fur" and not _DIK_DURAN.search(tarif)
    return f"Full-body portrait of {tarif} {durus}, {YANDAN_PORTRE if dort_ayak else 'the whole body visible'}. {son}".strip()


# Bir hayvanın ağzında ya da pençesinde taşıyabileceği eşya. "small" yalnız eşyanın kendisi için: "a tall tower with a small window" küçük değildir.
ELDE = re.compile(r"^[^.]*\b(?:palm|hand|fist|paw|finger(?:tip|nail)?|thumb|coin|walnut|egg|apple)-(?:sized|long|wide)\b|"
                  r"^(?:(?!\b(?:with|in|on|from|around|inside|of)\b)[^.])*\b(?:small|tiny|little)\b", re.I)
# Takılan, asılı ya da gömülü eşya, yapı, taşıt ve ateş yere bırakılmaz
_YERE_KONMAZ = re.compile(r"\b(?:hang(?:s|ing)|embedded|attached|mounted|tied|fixed|worn|wrapped|floating|hovering|flying|growing|carved|around (?:its|his|her|the|a) (?:\w+ )?(?:neck|leg|paw|wrist|ankle|waist|tail|ear)|"
                          r"collar|necklace|pendant|scarf|cape|cloak|hat|cap|backpack|harness|saddle|"
                          r"(?:light)?house|tower|cabin|hut|cottage|castle|door|gate|bridge|boat|ship|car|truck|train|tree|pond|well|island|cave|mountain|(?:camp|bon)?fire|flame)\b", re.I)


# Elde, kolda, ağızda taşınan eşya. "pulls" ve "pushes" sayılmaz: kol, araba, kapı da çekilir.
_ELINE_ALIR = (r"(?:holds?|holding|carr(?:y|ies|ying)|(?:clutch|snatch|toss)(?:es|ing)?|(?:grasp|clasp|lift|hoist|throw|hurl|thrust|swing|fling|wield)(?:s|ing)?|(?:grip|grab)(?:s|[pb]ing)?|"
               r"(?:cradl|rais|wav|squeez|tak|giv)(?:es|ing)|pick(?:s|ing)\s+up|brandish(?:es|ing)|wrapped\s+(?:tightly\s+|firmly\s+)?around)")
# Elin değdiği öteki işler; "studies", "examines" bakmaktır, "the clean stone" fiil değildir
_ITER = (r"(?:(?:push|press|touch|pull|turn|tuck|pocket)(?:es|s|ing)?|(?:strok|wip|clench|squash|plac|slid|wedg|shov|forc|heav|yank)(?:es|e|s|ing)|"
         r"(?:rubs?|rubbing|cleans|cleaning|sets|setting|drops?|dropping|lowers?|lowering|tugs?|tugging|drags?|dragging))")
_ELINDE = r"(?:in|between|from|inside)\s+(?:(?:his|her|its|both|one|the)\s+)+(?:[\w-]+\s+){0,2}(?:hands?|arms?|fists?|palms?|fingers|jaws|mouth|beak|teeth|paws?|claws|talons|grip|grasp)\b"
_ACAR = r"(?:open|unfold|unroll)(?:s|ing)?"  # sandık, kutu açılınca yerinde kalır
# "She kneads the bread dough on the wooden table" (201. deneme, 1 Ocak): yoğrulan hamur ana karede arkadaki masada da durdu, ilk sahnede iki hamur çizildi. İki elle işlenen eşya elde tutulan gibidir.
_ELDE_ISLER = (r"(?:(?:knead|mend|knit|braid|mold|mould|sew|stitch|embroider|fold|peel|whittle|weave|knot|untie|tie|polish|darn|crochet|carve|shape|shake|wrap|haul|hug|spread|play|hide|tuck|slip|drop|seal)(?:e?s)?|"
               r"(?:knead|mend|knitt|braid|mold|mould|sew|stitch|embroider|fold|peel|whittl|weav|knott|unty|ty|polish|darn|crochet|carv|shap|shak|wrapp|haul|hugg|spread|play|hid|tuck|slipp|dropp|seal)ing)")
# "He plays a gentle lullaby, the violin tucked under his chin" (221. deneme): fiil eşyanın önünde değil, keman yine eldedir
_ELINDE_DURUR = (r"(?:(?:is\s+)?(?:tucked|held|cradled|clutched|gripped|clasped|pressed|balanced|nestled|squeezed)\s+(?:\w+ly\s+)?(?:under|in|against|between|on|at|to)\s+(?:his|her|their|both|one)\s+"
                 r"(?:\w+\s+)?(?:chin|arms?|hands?|palms?|fingers?|fingertips|lap|chest|fists?|knees|teeth|lips|cheek|ear)\b"
                 r"|(?:raised|lifted|drawn|aimed|ready|poised)(?=\s*(?:[,.;]|$|above\b|over\b|high\b|in\b|like\b)|\s+and\b))")
_ACILAN = {"umbrella", "parasol", "fan", "letter", "envelope", "note", "map", "scroll", "locket", "book", "diary", "notebook", "newspaper"}
_GIYILI = re.compile(r"\b(?:around|on|over|across|in)\s+(?:his|her|its|their)\s+(?:neck|fingers?|wrists?|head|back|shoulders?|chest|waist|ears?|hair|feet)\b", re.I)
# Elle tutulur ama yerinden oynamaz; büyük eşya da taşınmaz
_SABIT = re.compile(r"\b(?:doors?|gate|window|curtains?|shutters?|wheel|lever|handle|crank|valve|switch|button|rail(?:ing)?|ladder|rudder|tiller|reins|lid|chest|trunk|wardrobe|piano|table|desk|chair|"
                    r"throne|statue|boat|ship|raft|rowboat|canoe|kayak|car|truck|cart|wagon|sled|sleigh|bicycle|bike|motorcycle|train|plane|balloon|tent|bridge|tree|branch|rock|boulder|wall|machine|"
                    r"engine|(?:light)?house|tower|cabin|hut|castle|fire|campfire|bonfire)\b", re.I)


# Oyuncak boyu ve ipli balon elde taşınır: kırmızı balon ana karede robotun kafasına bağlı çizildi, yalnız yürüdüğü sahneye ve portresine de geçti (28 Aralık)
_OYUNCAK_BOY = re.compile(r"\b(?:toy|paper|origami|miniature|(?:palm|hand|fist|finger|thumb|matchbox)-(?:sized|long|wide))\b|\bmodel\s+(?:[\w-]+\s+)?(?:boat|ship|car|truck|train|plane|house)\b|"
                          r"\bballoon\b.*\b(?:string|ribbon|helium|party|birthday|rubber|foil)\b|\b(?:helium|party|birthday|rubber|foil)\b.*\bballoon\b", re.I)


# Avuç içi kadar da olsa takılı olduğu yerde durur: "the brass lever, a hand-sized lever"
_TAKILI_PARCA = re.compile(r"\b(?:doors?|gate|window|curtains?|shutters?|wheel|lever|handle|crank|valve|switch|button|rail(?:ing)?|ladder|rudder|tiller|reins|lid|bridge|wall)\b", re.I)


def _sabit_esya(nesne: str) -> bool:
    ad = _ad_obegi(nesne)
    return bool(_SABIT.search(ad)) and (bool(_TAKILI_PARCA.search(ad) or re.search(r"\bhot[\s-]air\b", nesne, re.I)) or not (_OYUNCAK_BOY.search(nesne) or _AVUC.search(nesne)))


def _ele_alinir(nesne: str, ozel: list[str], alir: str) -> bool:
    """Sahnelerin birinde kahraman eşyayı eline alıyor mu ya da ona alir fiillerinden biriyle dokunuyor mu?"""
    ad = re.escape(_adi(nesne))
    return any(re.search(rf"\b{alir}\s+(?:(?!(?:and|while|as|with|near|beside|towards?|to|at|on|over|past|under|behind|from|into|in|inside|through|across|against|around|before|after|until|when|then)\b)[\w'-]+\s+){{0,6}}{ad}\b(?!-)|\b{ad}\b[^.;]{{0,40}}?\s{_ELINDE}", c, re.I)
               for o in ozel for c in olaylar(o))


# "He brushes glue onto the broken end of the cane", "stuffs cotton into the torn side of the doll": fiilin nesnesi tutkaldır ama iş eşyanın üstünde, ellerin arasında yapılır. Ekmek hamurunda olduğu gibi
# ana karede duran ikincisi sahneye kopyalanmasın diye o da elde sayılır. Yalnız kucağa ya da tezgâha sığan eşya; halı, yelken, duvar saati yerinde kalır.
_USTUNDE_ISLER = (r"(?:(?:glue|brush|dab|smear|spread|rub|stuff|thread|stitch|sew|sand|oil|trim|wipe|unscrew|screw|wind|pinch|push|pull|wrap|tie|knot|poke|punch|insert|slide|fasten|attach|tape|patch|solder|file|scrape|"
           r"scrub|varnish|paint|appl|fit|nail|hammer|press|work|mend|repair|fix|cut|snip|knit|darn|sharpen|grind|engrave|"
           r"find|discover|try)(?:e?s|ies)?|tries|(?:glu|brush|dabb|smear|spread|rubb|stuff|thread|stitch|sew|sand|oil|trimm|wip|unscrew|screw|wind|pinch|push|pull|wrapp|ty|"
           r"knott|pok|punch|insert|slid|fasten|attach|tap|patch|solder|fil|scrap|scrubb|varnish|paint|apply|fitt|nail|hammer|press|work|mend|repair|fix|cutt|snipp|knitt|darn|sharpen|grind|engrav|find|discover|try)ing)")
_TEZGAH_ESYASI = re.compile(r"\b(?:cane|walking stick|crutch|umbrella|parasol|kite|doll|toy|rocking horse|teddy bear|puppet|drum|guitar|violin|fiddle|lute|flute|accordion|trumpet|basket|samovar|teapot|kettle|jug|vase|bowl|cup|plate|"
                            r"lantern|lamp|flashlight|torch|clock|watch|music box|radio|camera|shoe|sandal|boot|slipper|sword|dagger|knife|axe|hatchet|hammer|shovel|bow|fishing rod|bucket|pail|box|frame|photograph|"
                            r"picture|mirror|mask|hat|glove|coat|dress|scarf|sweater|bag|satchel|purse|book|necklace|bracelet|locket|figurine|ornament|birdhouse|slingshot|broom|comb|model|helmet|shield|"
                            r"razor|scissors|saw|chisel|pen|pencil|saddle|flag|quilt|cushion|pillow|blanket|whistle|pipe|spoon|pot|pan|ring|crown|medal|suit|jacket|shirt|uniform|veil|glasses|binoculars|"
                            r"compass|typewriter|marionette|(?:toy|model)\s+[\w-]+)s?$", re.I)
# "He shaves the old man's cheek with the razor", "She puts the lamp on the sill": alet eldedir, yeri değişen eşya da ana karedeki yerinde durmaz
_ALET_ESYA = re.compile(r"\b(?:knife|dagger|razor|shovel|spade|hoe|rake|pickaxe|axe|hatchet|hammer|mallet|saw|chisel|file|scissors|shears|pliers|wrench|screwdriver|needle|(?:paint)?brush|pen|pencil|quill|broom|"
                        r"comb|spoon|ladle|key|cane|stick|flashlight|torch|lantern|oar|paddle|fishing rod|whip|sword|bow|hose|bucket|cloth|towel|rag)$", re.I)
_YERI_DEGISIR = r"(?:(?:put|plac|lay|hang|bring|hand|offer|deliver|set|serv|wav|kick)(?:e?s|ing)|putting|setting)"
# "Pours green tea from the teapot": kap adı anılmadan eldedir
_KAPTAN_DOKER = r"\b(?:pour|drink|sip|drip|spill|scoop)(?:s|ing|ping|ped)?\b[^.;]*?\b(?:from|out of)\s+(?:the|his|her)\s+(?:[\w-]+\s+){0,3}?"
_EL_KABI = re.compile(r"\b(?:teapot|kettle|jug|pitcher|bottle|cup|mug|flask|glass|jar|can|canteen|ladle|bowl|waterskin|goblet|vial|bucket|pail)s?$", re.I)
_KINDAN = re.compile(r"\b(?:sword|sabre|saber|katana|dagger|knife|blade|cutlass|rapier|pistol|revolver|gun|wand)s?$", re.I)       # "He draws the sword from his back"
_ASILI_ESYA = re.compile(r"\b(?:wall|grandfather|longcase|tower|station|hanging|street|ceiling|floor|mounted|phone|sand|window|post|mail|letter)\b", re.I)


def _elinde_islenir(nesne: str, ozel: list[str]) -> bool:
    """Kahraman eşyanın bir yerini elleriyle işliyor mu: tutkal sürer, ip bağlar, vida söker."""
    if not _TEZGAH_ESYASI.search(_ad_obegi(nesne)) or _ASILI_ESYA.search(re.split(r"\b(?:with|in|on|from)\b", nesne)[0]):
        return False
    ad = re.escape(_adi(nesne))
    isler = re.compile(rf"^(?:He|She)\b(?:[^.,;]*?\b(?:and|then))?\s+(?:[\w-]+ly\s+)?{_USTUNDE_ISLER}\s+(?!(?:the|his|her|an?)\s+(?:[\w-]+\s+)?(?:man|woman|boy|girl|child|baby|dog|cat|horse)\b)"
                       rf"(?P<ara>(?:(?!(?:and|while|as|near|beside|towards?|past|under|behind|before|after|until|when|then)\b)[\w'’-]+\s+){{0,10}}?)(?:the|his|her)\s+(?:[\w-]+\s+){{0,3}}?{ad}\b(?!-)", re.I)
    return any((m := isler.search(c)) and (m["ara"] or not re.search(r"\b(?:push|pull|press|slid)\w*\s+(?:the|his|her)\s", m[0], re.I)) for o in ozel for c in olaylar(o))


_GIYSI_ESYA = re.compile(r"\b(?:gloves?|mittens?|gauntlets?|shoes?|boots?|slippers?|sandals?|skates?|socks?|rings?|bracelets?|necklaces?|hats?|caps?|helmets?|masks?|crowns?|tiaras?|scar(?:f|ves)|"
                         r"cloaks?|capes?|coats?|jackets?|glasses|goggles|wristwatch|medals?|sash|wig|veil)$", re.I)


# Yeşil elbiseli terzinin diktiği gelinlik, ustanın onardığı çocuk ayakkabısı kendi üstündeki elbise, ayakkabı değildir
_BASKASI_ICIN = re.compile(r"\b(?:wedding|bridal|baby|(?:child(?:ren)?|boy|girl|doll|father|mother|grand\w+|husband|wife|son|daughter|brother|sister|soldier)['’]s)\b", re.I)


def elde_tasinir(bas: str, ozel: list[str], nesne: str) -> bool:
    """Eşya bir sahnede ele alınıyorsa ana kareye konmaz: dağcının ipi ana karede bacaklarının arasından sarktı, sonraki sahne onu kopyalayıp
    eline ikinci bir ip verdi. Eşyanın görünüşünü zaten her sahnede kendi portresi taşır. Giyilen, sabit ve büyük eşya ana karede kalır."""
    # Sonradan giyilen eşya: ikinci sahnede takılan kırmızı eldiven ana karede iki elde birden çizildi, boksör bütün filmde (ip atlarken bile) onunla kaldı
    if nesne and bas and ozel and _GIYSI_ESYA.search(_ad_obegi(nesne)) and not _GIYILI.search(nesne) and not _gecer(nesne, f"{bas} {ozel[0]}"):
        return True
    if ustune_yatilir(nesne, ozel):      # merdiven ana karede ayakta çizildi: sahnede de ayakta kaldı, adam sürüneceğine üstünden aştı (1 Ocak)
        return True
    # "a small square of teal fabric, sewn onto the kite's sail": uçurtmasız ana karede yama gömleğin göğsüne cep gibi dikildi (18:00 videosu, 2 Ocak)
    if nesne and (ustu := re.search(r"\b(?:sewn|stitched|glued|ironed)\s+(?:on|onto|to|into|over|across)\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}?([a-z]+?)s?(?=['’]s\b|[,.;]|$|\s+(?:with|and|by|in|of)\b)", nesne, re.I)) and not re.search(rf"\b{ustu[1]}", bas, re.I):
        return True
    ortak = _cumleler(bas)
    dunya = _dunya(ortak)
    # "A newspaper boy", "a fish seller": işin adındaki söz kahramanın üstündeki eşya değildir
    kendi = re.sub(rf"\b{re.escape(_adi(nesne) or '-')}[\s-]+(?={re.escape(_ad(bas) or '-')}\b)", "", " ".join(c for c in ortak if c not in dunya), flags=re.I)
    if not nesne or not bas or (_gecer(nesne, kendi) and not _BASKASI_ICIN.search(nesne)) or _sabit_esya(nesne) \
            or _GIYILI.search(nesne) or re.search(r"\b(?:embedded|mounted|fixed|bolted|growing|carved)\s+(?:in|into|on|to|from)\b", nesne, re.I):
        return False
    if _elinde_islenir(nesne, ozel):
        return True
    if _ALET_ESYA.search(_ad_obegi(nesne)) and any(re.search(rf"^(?:He|She)\b[^.;]*?\bwith\s+(?:the|his|her)\s+(?:[\w-]+\s+){{0,3}}?{re.escape(_adi(nesne))}\b(?!-)", c, re.I) for o in ozel for c in olaylar(o)):
        return True
    # "Both arms pressing the soaked cloth into the crack" (1 Ocak 09:00): bez ana karede tulumun göğüs cebine yapıştı, ilk sahnede de önlükte kaldı
    if _ALET_ESYA.search(_ad_obegi(nesne)) and _ele_alinir(nesne, ozel, _ITER):
        return True
    if _EL_KABI.search(_ad_obegi(nesne)) and any(re.search(_KAPTAN_DOKER + rf"{re.escape(_adi(nesne))}\b", c, re.I) for o in ozel for c in olaylar(o)):
        return True
    if (_TEZGAH_ESYASI.search(_ad_obegi(nesne)) or _ALET_ESYA.search(_ad_obegi(nesne))) and any(
            re.search(rf"\b(?:pull|tak|draw|fish|dig)(?:s|es|ing)\s+(?:the|his|her|its)\s+(?:[\w-]+\s+){{0,3}}?{re.escape(_adi(nesne))}\s+(?:out|from|free|up)\b", c, re.I) for o in ozel for c in olaylar(o)):
        return True
    if _KINDAN.search(_ad_obegi(nesne)) and _ele_alinir(nesne, ozel, r"(?:draw|unsheath?e?|sheathe?)(?:s|ing)"):
        return True
    # "He blows on the dice and throws them on the table": eşyayı alan fiil ona zamirle bağlı
    if any(re.search(rf"\b{re.escape(_adi(nesne))}\b(?![-'’])[^.;]*?\b(?:and|then)\s+(?:{_ELINE_ALIR}|{_YERI_DEGISIR})\s+(?:it|them)\b", c, re.I) for o in ozel for c in olaylar(o)):
        return True
    if re.search(r"\bwatering can\b", _ad_obegi(nesne), re.I) and any(re.search(r"\bwater(?:s|ing)\b(?!\s+can\b)", c, re.I) for o in ozel for c in olaylar(o)):
        return True
    ad = _adi(nesne)
    tekil = re.sub(rf"\b{re.escape(ad)}\b", ad[:-1], nesne) if re.search(r"[^s]s$", ad) else ""       # "the newspapers, a bundle ...": "He waves a newspaper"
    return any(re.search(rf"\b{re.escape(ad)}\s+{_ELINDE_DURUR}", o, re.I) for o in ozel) \
        or any(_ele_alinir(n, ozel, f"(?:{_ELINE_ALIR}|{_ELDE_ISLER}|{_YERI_DEGISIR}{f'|{_ACAR}' if _adi(n) in _ACILAN else ''})") for n in (nesne, tekil) if n)


# "The hanging stone, ... dangling from the bridge's central arch": taşın portresi ipte asılı çizildi, onu eline alan adamın karelerinde ip ve
# taş elin üstüne yapıştı, parmaklar taşın içine girdi (3fx2t8g5, 25 Aralık). Söz çıkınca aynı metinle elde tutulan taş bütün karelerde doğru
# durdu. Halat, çan gibi yeri asılı olan eşya hep kalır; fener, ayna gibi asılabilen eşya ancak ele alınınca iner. Eşyanın kendi bağı (kordon,
# kurdele, boyundaki zincir) tarifte kalır.
_ASILI = r"(?:hanging|dangling|suspended|swinging|swaying|floating|hovering|levitating)"
_HEP_ASILI = re.compile(r"\b(?:ropes?|chains?|cords?|cables?|vines?|bells?|curtains?|drapes|swings?|chandeliers?|signs?|bridges?|gardens?|hammocks?|pendulums?|scales?|nooses?)$", re.I)
_ASILABILIR = re.compile(r"\b(?:lamps?|lanterns?|lights?|bulbs?|candles?|baskets?|cages?|plants?|mirrors?|mobiles?)$", re.I)
_ASILI_AD = re.compile(rf"^((?:an?|the)\s+){_ASILI}\s+", re.I)
_ASILI_YER = re.compile(rf",?\s*(?:(?:still|now|loosely|slowly|gently)\s+)?\b{_ASILI}\s+(?:(?:down|high|freely|loosely|low|motionless|alone)\s+)?(?:from|by|in|on|above|over|at|under|beneath|below|between)\s+"
                        r"(?!(?:[\w'’-]+\s+){0,4}?(?:ropes?|chains?|cords?|strings?|ribbons?|straps?|laces?|threads?|twine|leash|necklace|neck|wrist|belt|ears?|keyrings?|rings?)\b)[^,.;]*", re.I)


def asilisiz(tarifler: list[str], ozel: list[str]) -> list[str]:
    """Kahramanın eline aldığı ya da ittiği eşyanın tarifinden, havada asılı durduğunu söyleyen söz çıkmış hâli."""
    def sade(tarif: str) -> str:
        ad = _adi(tarif)
        if not re.search(rf"\b{_ASILI}\b", tarif, re.I) or _HEP_ASILI.search(ad):
            return tarif
        asilabilir = _ASILABILIR.search(ad)
        if not _ele_alinir(tarif, ozel, _ELINE_ALIR if asilabilir else rf"(?:{_ELINE_ALIR}|(?:push|shov)(?:es|ing))"):
            return tarif
        return _ASILI_YER.sub("", tarif if asilabilir else _ASILI_AD.sub(r"\1", tarif)).rstrip(" ,.") + "."
    return [sade(t) for t in tarifler]


# "About the size of a palm" yazan taş bir sahnede yarım metrelik, ötekinde bir metrelik kaya çizildi. Boyu elle kıyaslayan cümle iki sahnenin dört
# karesinde de taşı bir elin tuttuğu boya indirdi. Eli olmayan kahramana, ayrıntı planına ve eşyaya dokunulmayan sahneye yazılmaz: dokunulmayan
# sahnede (aynı tohum) üçüncü kol çizdirdi.
_AVUC = re.compile(r"\b(?:palm|hand|fist|thumb|finger(?:tip|nail)?|coin|walnut|egg|plum|apple)-sized\b|\bsize of (?:an?|his|her|the) (?:[\w-]+\s+)?(?:palm|hand|fist|thumb(?:nail)?|fingernail|coin|walnut|egg|plum|apple)\b|"
                   r"\b(?:as (?:small|big|large) as|no (?:bigger|larger) than|smaller than) (?:an?|his|her) (?:palm|hand|fist|thumb|coin|walnut|egg|plum|apple)\b", re.I)
AVUC_BOYU = " It is small, no bigger than the hand of the character."


def _avuca_sigar(bas: str, nesne: str) -> bool:
    ilk = _ad_obegi(bas)
    return bool(_AVUC.search(nesne)) and not _hayvan(bas) and not (MAKINELER.search(ilk) and not MAKINE_ISI.search(ilk))


def _avuc_boyu(bas: str, ozel: str, nesne: str) -> str:
    """Ana nesne avuca sığıyorsa ve kahraman bu sahnede ona dokunuyorsa boyunu söyleyen cümle, yoksa ""."""
    if not _avuca_sigar(bas, nesne):
        return ""
    return AVUC_BOYU if _ele_alinir(nesne, [ozel], f"(?:{_ELINE_ALIR}|{_ITER})") else ""


# Minyatür filmde parmak boyundaki fırıncı, fincanın yanında normal boyda bir adam gibi çizildi; tarifteki "finger-high" yetmedi. Bu cümleyle iki tohumda
# da fincanın boyunda kaldı; "stands among objects bigger than he is" diyen iki cümle ölçeği düzeltti ama bıyığını sakala çevirdi (26 Aralık denemesi).
_MINIK_OLCU = (r"finger|thumb|thimble|matchstick|match|pencil|toothpick|needle|teaspoon|spoon|fork|button|coin|teacup|cup|mug|acorn|walnut|chess piece|"
               r"lipstick|cork|clothespin|paperclip")
MINIK = re.compile(rf"\b({_MINIK_OLCU}|palm|hand|inch)[- ](?:high|tall|sized?|length|long)\b|\bno (?:taller|bigger|larger) than (?:an?|his|her|your|my) (?:[\w-]+ )?({_MINIK_OLCU})\b|"
                   r"\b(?:as (?:tall|big|small) as) an? (?:[\w-]+ )?(" + _MINIK_OLCU + r")\b|"
                   r"\b(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|1?\d)(?:\.\d)?[\s-]*(?:cm|centimet(?:er|re)s?)[\s-](?:tall|high)\b|"
                   r"\b(?:one|two|three|four|five|[1-5])[\s-]inch(?:es)?[\s-](?:tall|high)\b", re.I)
_MASA_USTU = re.compile(r"\b(?:table\w*|counter\w*|desk\w*|shel(?:f|ves)|kitchen|workbench|windowsill|sill|cupboard|drawer|nightstand|dresser|piano|sink|stove|tray|"
                        r"plate|bookcase|bookshelf|mantel\w*)\b", re.I)
# Evleri de kendi boyunda olan minyatür köyde çevresi dev değildir
_MINIK_DUNYA = re.compile(r"\b(?:miniature|tiny|toy|dollhouse|model|matchbox|scale)\s+(?:[\w-]+\s+){0,2}(?:village|town|city|street|houses|world|forest|harbou?r|station)\b", re.I)


def minik_olcek(bas: str, son: str = "") -> str:
    """Kahraman parmak boyundaysa çevresindeki gerçek eşyaların ondan büyük olduğunu söyleyen cümle, değilse "". Dünyası yazmayan sahnede de ""."""
    ilk, dunya = (_cumleler(bas) or [""])[0], " ".join(_dunya(_cumleler(bas)))
    if not (m := MINIK.search(ilk.split(" wearing ")[0])) or not dunya or _MINIK_DUNYA.search(dunya) or gercek_beden(bas, son):
        return ""
    # "Holding a thumb-sized lantern": ölçü başka bir eşyanındır
    if re.search(r"\b(?:with|holding|carrying|has|and|of|in)\s+(?:an?\s+)?(?:[\w-]+\s+)*$", ilk[:m.start()], re.I):
        return ""
    olcu = next((x for x in m.groups() if x), "finger").lower().replace("inch", "finger").replace("palm", "hand")
    kim = "tiny" if _makine(ANATOMI, bas) != ANATOMI or _ad(bas) in _HAYVAN_ADI else "tiny people" if COGUL.match(bas) else "a tiny person"
    z = re.search(r"\b(?:(he|his|man|boy)|(she|her|woman|girl))\b", ilk, re.I)
    nesne, iyelik = (("them", "their") if COGUL.match(bas) else ("him", "his") if z and z[1] else ("her", "her") if z else
                     ("it", "its") if kim == "tiny" else ("them", "their"))
    return (f"Macro {'view' if re.search('animat', son, re.I) else 'photograph taken'} from {'tabletop' if _MASA_USTU.search(dunya) else 'ground'} level: the {_ad(bas)} {'are' if COGUL.match(bas) else 'is'} {kim}"
            f"{',' if kim == 'tiny' else ''} only as tall as {'an' if olcu[0] in 'aeiou' else 'a'} {olcu}, and the everyday objects around {nesne} are huge and tower far above "
            f"{iyelik} {'heads' if COGUL.match(bas) else 'head'}.")


# "Interior of a small stone village library on a rainy evening" iki tohumda da avluda, yağmurun altında çizildi; "corner café on a snowy night" içeriye kar
# yağdırdı, taburelerin altı karla kaplandı (28 Aralık). Hava pencerenin dışına yazılınca ikisi de kuru ve kapalı çıktı.
_IC_ODA = r"(?:attic|loft|basement|cellar|kitchen|pantry|bedroom|nursery|bathroom|hallway|corridor|apartment|classroom|office|library|(?:living|dining|waiting|engine|control|hotel|hospital|reading|break) room)"
_IC_YAPI = (rf"(?:{_IC_ODA}|room|flat|studio|\w*shop|\w*store|bakery|caf[eé]|coffee ?house|diner|restaurant|tavern|inn|pub|bar|tea ?house|school|hospital|clinic|museum|gallery|theat(?:re|er)|cinema|"
            r"church|chapel|temple|mosque|\w*house|cottage|cabin|hut|mansion|palace|castle|barn|stable|garage|forge|smithy|laboratory|lab|mill|observatory|station|hotel|lobby|hall)")
_IC_ESYA = re.compile(r"\b(?:\w*shel(?:f|ves)|counter|stools?|table|desk|bed|sofa|armchairs?|cupboards?|cabinets?|ceiling|chandelier|carpet|rug|wallpaper|fireplace|stove|oven|workbench|floorboards|"
                      r"wooden floor|tiled floor|hanging lamps?|staircase)\b", re.I)
_DISARISI = re.compile(r"\b(?:streets?|road|alley|lane|courtyard|garden|yard|square|pavement|sidewalk|cobble\w*|roof(?:top)?s?|sky|trees?|forest|field|meadow|beach|pier|harbou?r|shore|porch|terrace|balcony|"
                       r"facade|front of|outside|exterior|mountain|hills?|market|platform|train|tent|cave|cavern|ship|boat)\b", re.I)
# Yapı adından sonra yer cümlesi sürer; "an office worker", "a bookshop window" yapının içi değildir
_YER_SURER = r"(?=\s*(?:[,.;:]|$)|\s+(?:on|in|at|by|with|of|during|under|full|filled|lined|lit|crowded|bathed|packed|glowing|where|inside|above|near|late|just|deep)\b)"
_DISARIDA_HAVA = {"rain": "rain running down the closed window", "snow": "snow falling outside the closed window", "storm": "a storm raging outside the closed window"}
_HAVALI_VAKIT = re.compile(r",?\s+(?:on|during|in)\s+an?\s+(?P<once>(?:[\w-]+,?\s+){0,2}?)(?P<hava>rain|snow|storm)y\s+(?P<ara>(?:[\w-]+\s+){0,2}?)(?P<vakit>night|evening|morning|afternoon|day|dusk|dawn|midnight)\b", re.I)
_HAVADA = re.compile(r",?\s+(?:during|in|under)\s+(?:an?\s+|the\s+)?(?:(?:heavy|light|pouring|falling|fierce|violent|wild|thick|steady)\s+)?(?:thunder)?(?P<hava>rain|snow|storm)(?:storm|fall)?\b(?!\s+\w)", re.I)
_HAVA_SOZU = re.compile(r"^(?:[\w-]+\s+){0,3}?(?:rain|snow|snowflakes|raindrops|drizzle|downpour|blizzard|sleet|hail)(?:\s+fall(?:s|ing))?$", re.I)

# "Late afternoon, soft grey rain light and a warm lamp glow": saatçi dükkânının içinde, kadının önünde yağmur çizgileri vardı (31 Aralık)
_HAVALI_ISIK = re.compile(r"\b(?P<hava>rain|snow|storm)y?(?:-(?:filtered|soaked|washed|lit))?\s+(?=(?:(?:soft|dim|pale|cold|cool|grey|gray|blue|late|early|diffused?|winter|autumn)\s+){0,2}"
                          r"(?:(?:evening|morning|afternoon|night|day|dusk|dawn)\b|(?:day)?light\b(?!\s+(?:bulb|switch)))|gloom\b)", re.I)


def _isigin_havasi(cumle: str) -> str:
    parcalar = cumle.rstrip(".").split(", ")
    i, m = next(((i, m) for i, x in enumerate(parcalar) if (m := _HAVALI_ISIK.search(x))), (0, None))
    # "She steps out into the rainy night": ışığın tarifi değil, dışarıdaki havadır
    if not m or re.search(r"\b(?:he|she|they|it|his|hers?|their|the|into|onto|out|through|to|from|toward|towards|outside|past)\b", parcalar[i][:m.start()], re.I):
        return cumle
    yalin = _HAVALI_ISIK.sub("", parcalar[i], count=1)
    yalin = "overcast light" if yalin.lower() == "light" else yalin
    parcalar[i] = yalin[:1].upper() + yalin[1:] if not i else yalin
    if not re.search(r"\b(?:windows?|glass|panes?|outside)\b", cumle, re.I):
        parcalar.insert(i + 1, _DISARIDA_HAVA[m["hava"].lower()])
    return ", ".join(parcalar) + "."


def _ic_mekan(cumle: str) -> bool:
    """Yer cümlesi bir yapının içini mi anlatıyor: "Interior of a ...", "Inside a small café ...", "An old attic room ..."."""
    tasit = r"(?:car|taxi|cab|bus|tram|train|truck|van|carriage|compartment|cockpit|caravan)"
    if re.match(rf"(?:Interior of|Inside)\s+(?:an?|the)\s+(?:[\w'’-]+\s+){{0,5}}?(?:{_IC_YAPI}|{tasit})\b{_YER_SURER}", cumle, re.I):
        return True
    m = re.match(rf"(?:An?|The)\s+(?:[\w'’-]+\s+){{0,5}}?(?:(?P<oda>{_IC_ODA})|{_IC_YAPI})\b{_YER_SURER}", cumle, re.I)
    return bool(m and not _DISARISI.search(cumle) and (m["oda"] or _IC_ESYA.search(cumle)))


def ic_hava(sahne: str) -> str:
    """İç mekândaki yağmuru, karı, fırtınayı pencerenin dışına taşıyan yazım; dışarıda geçen sahne aynen döner."""
    cumleler = _cumleler(sahne)
    n = next((i for i, c in enumerate(cumleler) if _ic_mekan(c)), None)
    if n is None:
        return sahne
    hava = ""

    def vakit(m: re.Match) -> str:
        nonlocal hava
        hava, sifat = m["hava"].lower(), f"{m['once']}{m['ara']}".strip(" ,")
        if sifat:
            return f" on {'an' if sifat[0].lower() in 'aeiou' else 'a'} {sifat} {m['vakit']}"
        return {"day": " by day"}.get(m["vakit"].lower(), f" {'in the' if m['vakit'].lower() in ('evening', 'morning', 'afternoon') else 'at'} {m['vakit']}")

    def altinda(m: re.Match) -> str:
        nonlocal hava
        hava = m["hava"].lower()
        return ""

    yeni = _HAVADA.sub(altinda, _HAVALI_VAKIT.sub(vakit, cumleler[n], count=1), count=1)
    if hava:
        yeni = f"{yeni.rstrip('.!? ')}, {_DISARIDA_HAVA[hava]}."
    # "Steady rain, grey and gold palette.": dünya tarifinin hava sözü de dışarıdadır
    cumleler[n] = yeni
    for i in range(n + 1, min(n + 4, len(cumleler))):
        parcalar = cumleler[i].rstrip(".").split(", ")
        if len(parcalar) > 1 and any(map(_HAVA_SOZU.match, parcalar)) and re.search(r"\bpalette\b", cumleler[i], re.I):
            cumleler[i] = ", ".join(f"{x} outside the closed window" if _HAVA_SOZU.match(x) else x for x in parcalar) + "."
        cumleler[i] = _isigin_havasi(cumleler[i])
    sonuc = " ".join(cumleler)
    return sonuc if sonuc != " ".join(_cumleler(sahne)) else sahne


def _dunyadan_cikar(bas: str, nesne: str) -> str:
    """Elde taşınacak eşyayı tam adıyla anan dünya sözü çıkmış hâli: "The cavern is dim, the only light pulsing from the crystal fragment." ->
    "The cavern is dim." O söz kalınca kristal ana karede yere çizildi, onu eline alan ejderhanın karesinde iki kristal oldu (2tzx9lmn,
    25 Aralık). Tek sözcüklü ad ("the stone") dünyada malzeme de olur: taş köprü silinmez."""
    ad = re.sub(r"^(?:an?|the)\s+", "", nesne.split(",")[0].strip(), flags=re.I)
    if " " not in ad:
        return bas
    aranan, dunya = re.compile(rf"\b{re.escape(ad)}\b", re.I), _dunya(ortak := _cumleler(bas))
    kalan = [", ".join(x for x in re.split(r"[,;]\s+", c.rstrip(".")) if not aranan.search(x)) if c in dunya and aranan.search(c) else c for c in ortak]
    return " ".join(c if c.endswith((".", "!", "?")) else f"{c[:1].upper()}{c[1:]}." for c in kalan if c)


def _yerde_durur(bas: str, nesne: str) -> bool:
    canli = _HAYVAN_ADI | YAVRU | _YARATIKLAR - {"robot", "android", "droid", "automaton", "snowman", "scarecrow", "golem", "starfish"} | {"bird"}
    return bool(_hayvan(bas) and ELDE.search(nesne) and not canli & set(re.findall(r"\w+", _ad_obegi(nesne).lower()))
                and (not _YERE_KONMAZ.search(nesne) or re.search(r"\b(?:toy|model|miniature|paper)\b", nesne, re.I) and not re.search(r"\bhang|\bfloat|\bfl(?:y|ies)", nesne, re.I))
                and not re.search(r"\bsea turtle\b|\b(?:underwater|undersea|seabed|sea ?floor|ocean floor|coral|reef)\b", bas, re.I))


def ana_prompt(bas: str, ozel: list[str], son: str, nesne: str = "", sira: str = "") -> str:
    """nesne: ana nesnenin tarifi; sira: görselinin referanslar arasındaki yeri ("" tek referans)."""
    if elde_tasinir(bas, ozel, nesne):
        bas, nesne = _dunyadan_cikar(bas, nesne), ""
    bas = elindeki_esya(bas, " ".join(ozel), True) if bas else bas
    nesne_tarifi = nesne
    nesne = NESNE_KIMLIK.format(sira=sira, tarif=nesne).replace("  ", " ") if nesne else ""
    if not bas:
        return " ".join(x for x in (nesne, ozel[0], son) if x)
    beden = gercek_beden(bas, son, ana=True)
    # Yavru tilkinin ağzındaki yaprak ana karede sırtına pelerin gibi yapıştı, sonraki sahnelere öyle kopyalandı: elsiz kahramanın eşyası yerde durur
    yerde = (f"{_ad_obegi(nesne_tarifi)[:1].upper()}{_ad_obegi(nesne_tarifi)[1:]} lies on the ground beside the {_ad_obegi(bas).split(' ', 1)[-1]} and does not touch its body."
             if nesne and _yerde_durur(bas, nesne_tarifi) else "")
    ip = ip_ustunde(bas, ozel)
    ipte = IPTE.format(ip) if ip else trapezde(bas, ozel) or aracta(bas, ozel) or havuzda(bas, ozel) or suyun_ustunde(bas, ozel) or kiyida(bas, ozel)
    return esya_yaz(uzuvsuz_yaz(_makine(" ".join(x for x in (
        _suda(bas, son), minik_olcek(bas, son), beden, nesne, bas, yerde, ipte, "Wide master shot of this single scene: the whole body of the character is visible, "
        # Ana eşyası olmayan senaryoda (43 gerçek filmin 9'u) var olmayan bir "key object" istenmez
        f"{'the key object is clearly visible exactly once, ' if nesne else ''}and the location is recognizable behind it.", ANATOMI, son) if x), bas), bas), bas)


def _esya_cekimi(ozel: str, kahraman: str) -> re.Match | None:
    """ "Close-up of X" çekimi, X yüz ya da kahramanın kendisi değilse: lamba istenirken kahramanın yüzü çizilmesin."""
    m = re.search(r"\bclose-?ups?(?: shot)? (?:of|on)\s+([^.,;]*)", ozel, re.I)
    if not m:
        return None
    x = re.sub(r"\ba couple of\b", "two", _EK.split(m[1].lower())[0])       # "a couple of coins" çift değildir
    if ESYA_YUZU.search(x):
        return m
    kisi = KISI | {_ad(kahraman)} | _ozel_ad(kahraman)
    # "man's lamp" ve "the hands of the man" ayrıntıdır; "man's face", "the lips of the man" ve "the two of them" kişinin kendisidir
    sozcukler = re.findall(r"\w+(?:['’]s?)?", x)
    asil = set(re.findall(r"\w+(?:['’]s?)?", re.split(r"\bof\b", x)[0]))
    birinin = bool({"his", "her", "its", "their", *kisi} & {re.sub(r"['’]s?$", "", s) for s in sozcukler})
    yuz = YUZ & set(sozcukler) or (birinin and YUZ_PARCASI & asil)
    butun = kisi & set(sozcukler) and KISI_BUTUNU & asil
    return None if yuz or butun or kisi & asil or sozcukler[-1:] in (["him"], ["her"], ["them"], ["both"]) else m


# "The kit leaps joyfully into the splashing stream ... Close-up of the splashing water": su ayrıntısı sanılınca suya atlayan tilkinin tarifi
# hiç yazılmıyordu (26 Aralık). Kahraman o suyun içindeyse çekim onu da gösterir, kare onun ölçeğini taşır.
_SU = r"(?:water|splash(?:es)?|spray|streams?|waves?|surf|foam|droplets|bubbles|river|sea|spring)"
_SUYA = (r"(?:leap|jump|div|plung|swim|splash|fall|paddl|wad|burst|emerg|danc|roll|tumbl|slid|glid|spin|run|charg|crash)(?:e?s|ing)?\b[^.;]*?"
         rf"\b(?:in|into|through|under|from|across|beneath)\s+(?:the\s+|an?\s+)?(?:[\w-]+,?\s+){{0,3}}{_SU}\b")


def _suyun_icinde(ozel: str, kahraman: str) -> bool:
    return bool(kahraman and re.search(rf"\bclose-?ups?(?: shot)? (?:of|on)\s+(?:the\s+)?(?:[\w-]+\s+){{0,2}}{_SU}\b(?=\s*[.,;]|$)", ozel, re.I)
                and any(_ozne_isi(kahraman, _SUYA, c) for c in _cumleler(ozel)))


def _kadraj_no(ozel: str, kahraman: str = "") -> int | None:
    """Sahnenin KADRAJLAR'daki ölçeği. Kare sahnenin başıdır: metinde önce geçen ölçek sayılır, "geniş başlar, yüzünde
    biter" diyen sahne geniş çizilir."""
    if _suyun_icinde(ozel, kahraman):
        return None
    bulunan = [(m.start(), no) for no, (kalip, _) in enumerate(KADRAJLAR) if (m := re.search(kalip, ozel, re.I))]
    if m := _esya_cekimi(ozel, kahraman):
        bulunan.append((m.start(), AYRINTI))
    return min(bulunan)[1] if bulunan else None


def kadraj(ozel: str, kahraman: str = "") -> str:
    """Sahne metni yakın bir ölçek istiyorsa kadrajı açıkça anlatan cümle, yoksa ""."""
    no = _kadraj_no(ozel, kahraman)
    if no != AYRINTI:
        return "" if no is None else KADRAJLAR[no][1]
    # Kareyi dolduran şey adıyla söylenir: "Macro insert shot of the bank card pinched between ..." -> "the bank card"
    m = re.search(r"\b(?:close-?ups?|shot) (?:of|on)\s+((?:the|an?|his|her|its|their)\s+[^.,;]*)", ozel, re.I)
    x = _AD_SONU.split(m[1])[0].split() if m else []
    adi_var = 2 <= len(x) <= 7 and x[-1].lower() not in ("work", "action", "task", "moment")
    return KADRAJLAR[no][1].format(" ".join(x) if adi_var else "the point where the action happens")


# Göz hizası dışında tutan tek açı: altı karenin altısında yer gerçekten yukarıdan çizildi. "Just above head height, looks steeply down" iki kez
# göz hizasında kaldı, "from a first-floor window" pencerenin çerçevesini çizdi (27 Aralık). Uzakta kalan kişi kesilerek büyütülür (boydan_yaklastir).
YUKSEK = re.compile(r"\bhigh[- ]angle\b|\bbird['’]?s[- ]eye\b|\boverhead (?:[\w-]+ )?(?:shot|view)\b", re.I)
YUKSEK_KADRAJ = ("High-angle shot: the camera is high above, at roof height, and looks steeply down at the {}, who stays large in the frame. "
                 "The {} fills the whole background.")
# Açık denizdeki yunusa, sandaldaki adama tepeden bakan karede "the ground" istenmez
_ACIK_SU = re.compile(r"(?:^(?:the|an?)|\bin the middle of(?: the| an?)?|\bon (?:the|an?))\s+(?:(?!(?:over|above|beside|near|by|along|facing|of|on|in|with)\b)[\w-]+,?\s+){0,3}"
                      r"(?:sea|ocean|atlantic|pacific|channel|lake|lagoon|water)\b", re.I)


def _tepeden_zemin(bas: str, ozel: str) -> str:
    yer = next(iter(_cumleler(bas)[1:]), "")
    return "water" if _uzuvsuz(bas, _YUZER) or _ozne_isi(bas, r"(?:swims?|is swimming|treads water|rows)\b", next(iter(olaylar(ozel)), "")) or (_ACIK_SU.search(yer) and not re.search(
        r"\b(?:beach|shore|cliffs?|street|village|town|harbou?r|dunes?|deck|room|house|hut|ice)\b", yer, re.I)) else "ground"


def yuksek_aci(bas: str, ozel: str, son: str = "") -> bool:
    """Sahne yukarıdan mı çekiliyor? Yalnız geniş ve boydan planda; minik kahramanın büyük eşyalar arasındaki boyu göz hizasından anlaşılır."""
    no = _kadraj_no(ozel, bas)
    return bool(YUKSEK.search(ozel) and (no is None or no >= TAM_BOY) and not minik_olcek(bas, son))


def _yan_adi(tarif: str) -> str:
    """Yan karakterin çizene söylenen adı. "The Mira" kim olduğunu söylemez, "the girl Mira" hem resimdeki kişiyi hem olaydaki adı söyler (31 Aralık, b5t229ac)."""
    from otonom_denetci import isinden

    ad = _ad_obegi(tarif)
    ozel = re.fullmatch(r"(?:the\s+)?([A-ZÇĞİÖŞÜ][\w'’-]+)", ad)
    return f"the {kim} {ozel[1]}" if ozel and (kim := isinden(tarif)) else ad.lower()


def _kisa_ad(bas: str) -> str:
    """Kahramanın adı, başında "a" olmadan: "adult emperor penguin"."""
    return re.sub(r"^(?:an?|the)\s+", "", _ad_obegi(bas), flags=re.I)


# "The red cloth hangs in front, her face fills the middle, the grey yard lies behind": yüzün yakın planında ön plandaki kumaş kıza kırmızı yelek oldu.
_ON_PLANDA = re.compile(
    r"^(?!in (?:the )?(?:near )?foreground\b)(?:(?!,|\b(?:face|eyes|head|he|she|it)\b)[^.;])+?\s(?:in|across|at|into|cross(?:es)?|fills?|occup(?:y|ies)|frames?)\s+(?:the\s+)?"
    r"(?:near\s+|immediate\s+|very\s+)?(?:front|foreground)\s*(?:[,;]\s*(?:and\s+|while\s+)?|[.!]?$)|"
    r"^in\s+the\s+(?:near\s+)?foreground,\s+(?:(?!\b(?:face|eyes|head|he|she|it)\b)[^.,;])+(?:[,;]\s*(?:and\s+|while\s+)?|[.!]?$)", re.I)


def on_plansiz(ozel: str, nesne: str = "") -> str:
    """Yalnız önde duran eşyayı anlatan söz çıkmış hâli; o eşya ana nesneyse kalır."""
    cumleler = []
    for c in _cumleler(ozel):
        m = _ON_PLANDA.match(c)
        c = c[m.end():] if m and not (nesne and _gecer(nesne, m[0])) else c
        cumleler.append(c[:1].upper() + c[1:])
    return " ".join(x for x in cumleler if x)


_DURUR = r"(?:(?:lies?|stands?|spreads?|rises?|sits?|looms?|hangs?|stretch(?:es)?|waits?|runs?|extends?|towers?|glows?|rests?|is|are)\s+)?"
_YANLAR = re.compile(rf"\b((?:the|an?)\s[^.,;]*?)\s+{_DURUR}on the left\b[^.;]*?\b((?:the|an?)\s[^.,;]*?)\s+{_DURUR}on the right\b", re.I)


# "The ring stands in the middle, the metal lockers stand on the left": yalnız bir yanı yazılan ya da sıfatları virgülle ayrılan düzen
_TEK_YAN = rf"(?:^|(?<=[.,;])\s*)(?:(?:and|while)\s+)?((?:the|an?)\s(?:(?!,\s+(?:and\s+|while\s+)?(?:the|an?)\s)[^.;])*?)\s+{_DURUR}on the {{}}\b"
_YUKSELIR = {"climbs", "climb", "leads", "lead", "winds", "curves", "opens", "leans", "slopes", "spirals", "begins", "burns", "shines"}


def _yan_adlari(bas: str) -> tuple[str, str]:
    """Dünya tarifinde solda ve sağda duran şeyler, yazmıyorsa ""."""
    dunya = " ".join(_cumleler(bas)[1:])
    if m := _YANLAR.search(dunya):
        return m[1], m[2]
    sol, sag = (re.search(_TEK_YAN.format(yan), dunya, re.I) for yan in ("left", "right"))
    return sol[1] if sol else "", sag[1] if sag else ""


def _yan_ozu(yan: str) -> str:
    """Yandaki şeyin asıl adı: "the grandfather clock" -> "clock", "the staircase climbs" -> "staircase"."""
    sozler = [x for x in re.findall(r"[a-z]+", re.split(r"\b(?:with|of|in|from)\b", yan, maxsplit=1)[0].lower()) if x not in _YUKSELIR]
    return sozler[-1] if sozler else ""


def arkada_ayni(bas: str, ozel: str) -> str:
    """Ana görselde solda ya da sağda duran şeyin bu sahnede arkada durduğunu söyleyen söz çıkmış hâli. "The grandfather clock stands dark behind her"
    soldaki saatin yanında ikinci bir saat çizdirdi; söz çıkınca tek kaldı (27 Aralık)."""
    adlar = {_yan_ozu(yan) for yan in _yan_adlari(bas)} - {"", "row", "line", "cluster", "group", "wall", "side", "edge", "huddle", "crowd", "herd", "flock", "colony", "people"}
    if not adlar:
        return ozel
    # "The clock keeper walks behind her" saat değil kişidir
    soz = re.compile(rf"(?:the|an?)\s+(?:(?!(?:he|she|it|they|and|while)\b)[\w-]+\s+){{0,3}}?(?:{'|'.join(sorted(adlar))})\s+(?:(?:face|hands|doors?|towers?|walls?|steps|roofs?|windows?|"
                     r"entrance|gates?)\s+)?(?:(?:is|are|stand|rise|lie|loom|hang|glow|tower|climb|wait|stretch|run|fade|shine|(?!guards|keepers)[a-z]+s)\s+(?:(?!(?:he|she|it|they|and|while)\b)"
                     r"[\w-]+\s+){0,2}?)?behind(?:\s+(?:him|her|it|them))?", re.I)
    cumleler = []
    for c in _cumleler(ozel):
        parcalar = re.split(r"(?:,\s+(?:and\s+|while\s+)?|;\s*)", c.rstrip(".!?"))
        kalan = [x for x in parcalar if not soz.fullmatch(x.strip())]
        if len(kalan) == len(parcalar):
            cumleler.append(c)
        elif kalan:
            cumleler.append(f"{kalan[0][:1].upper()}{', '.join(kalan)[1:]}.")
    return " ".join(cumleler)


_TEK_ESYA = set("clock door gate window statue fountain fireplace stove oven altar throne piano desk table bed mirror cabinet wardrobe bookcase shelf locker machine console "
                "tree well car truck boat tent cart wagon lamp lamppost sign counter safe jukebox telescope tomb coffin portal".split())
# İçine binilen eşya. "She sits behind the steering wheel inside the red mail truck": altı sahnenin üçünde aynı kamyon bir de arkada durdu (28 Aralık).
_ARAC = set("car truck boat cart wagon van bus taxi jeep train tram sled sleigh carriage helicopter plane ship tractor ambulance caravan canoe rowboat pickup".split())
_ICINDE = _ARAC | {"tent", "wardrobe"}
_PARCASI = r"(?:mirror|door|window|windshield|windscreen|hood|seat|wheel|handle|bumper|roof|cab|deck|bow|stern|side|edge|back|dial|key|lid|frame)"


def onundeki(bas: str, ozel: str) -> str:
    """Kahraman yakından çekilirken yanda duran tek eşyanın önünde ya da ona dokunuyorsa o eşyanın adı. "She kneels in front of the grandfather clock":
    yerin saatli yanı da verilince arkada ikinci bir saat çizildi; öbür yan verilip saat dünya tarifinden çıkınca saat tek kaldı."""
    no = _kadraj_no(tek_olcek(ozel, bas), bas)
    if no is None or no >= TAM_BOY or no == AYRINTI:
        return ""
    olay = next(iter(olaylar(ozel)), "")
    ara = r"(?:the|an?|its|his|her)\s+(?:(?!(?:of|and|with|by|from|at|to|near|under|behind|beyond|beside)\b)[\w-]+\s+){0,4}?"
    # "In the train station" trenin içi değildir: addan sonra yalnız cümleyi sürdüren bir söz gelir
    son = r"(?=[,.;:]|$|\s+(?:and|with|as|while|at|to|from|on|in|into|under|through|where|when|that|by|for|off|over|near|beside|behind|again|towards?|against|\w+ing|\w+ly)\b)"
    for ad in map(_yan_ozu, _yan_adlari(bas)):
        # "inside the red mail truck", "the side mirror of the truck", "the truck's back door", "the truck window"
        if ad in _ICINDE and re.search(rf"\b(?:inside|in|into|aboard|on board|wheel of)\s+{ara}{ad}{son}", olay, re.I) or ad in _TEK_ESYA | _ARAC and re.search(
                rf"\b{_PARCASI}s?\s+of\s+{ara}{ad}{son}|\b{ad}(?:['’]s\s+(?:[\w-]+\s+){{0,2}}?|\s+){_PARCASI}s?\b", olay, re.I):
            return ad
    return next((ad for ad in map(_yan_ozu, _yan_adlari(bas)) if ad in _TEK_ESYA | _ARAC and re.search(
        rf"\b(?:in front of|against|beside|next to|(?:stand|kneel|sit|stop|wait|crouch|work|bend|lean)\w*\s+(?:\w+\s+)?(?:at|before|over|on|by|near)|open\w*|push\w*|pull\w*|touch\w*)\s+"
        rf"{ara}{ad}\b", olay, re.I)), "")


def esyasiz_yer(bas: str, ad: str) -> str:
    """Dünya tarifinde sayılan eşyalardan bu ad çıkmış hâli: "a wide staircase, a tall grandfather clock." -> "a wide staircase." """
    kahraman, *dunya = _cumleler(bas)
    aranan = re.compile(rf"(?:,\s*(?:and\s+)?|\s+and\s+)an?\s+(?:(?!(?:and|with|of|in|on)\b)[\w-]+\s+){{0,5}}{ad}\b(?:\s+with(?:\s+(?!and\b)[^\s,.]+)+)?(?=[,.]|\s+and\b|$)", re.I)
    return " ".join([kahraman, *(aranan.sub("", c) for c in dunya)]) if ad else bas


def esyali_olay(bas: str, ozel: str, ad: str) -> str:
    """Eşya dünya tarifinden çıkınca rengini ve biçimini olay cümlesi söyler: "the side mirror of the truck" -> "the side mirror of the small old red mail
    truck"."""
    tanim = ad and re.search(rf"\ban?\s+((?:(?!(?:and|with|of|in|on|an?|the)\b)[\w-]+\s+){{1,5}}){ad}\b", " ".join(_dunya(_cumleler(bas))), re.I)
    olay = next(iter(olaylar(ozel)), "")
    ek = r"the|an?|and|with|of|in|on|to|from|at|by|inside|into|under|over|near|behind|beside|before|against"
    yeni = re.sub(rf"\bthe\s+(?:(?!(?:{ek})\b)[\w-]+\s+){{0,3}}?{ad}\b", lambda m: f"{m[0][:3]} {tanim[1]}{ad}", olay, count=1, flags=re.I) if tanim else olay
    return ozel.replace(olay, yeni, 1) if olay else ozel


def yan_bakislar(bas: str, ozel: list[str], uygun: list[bool]) -> list[str]:
    """Her sahnede kamera ana görselin hangi yanına dönük: "sol", "sag" ya da "" (karşıdan). Sahnenin andığı yana bakılır ("toward the school steps"),
    kaçtığı ya da önünde durduğu şeyin karşısına; ikisini de anmıyorsa önceki dönük sahnenin karşısına."""
    ters = {"sol": "sag", "sag": "sol"}
    ozler = [_yan_ozu(x) for x in _yan_adlari(bas)]
    adlar = [set(re.findall(r"[a-z]{4,}", x.lower())) for x in _yan_adlari(bas)]
    adlar = [adlar[0] - adlar[1], adlar[1] - adlar[0]]
    sonuc, onceki = [], "sol"
    for o, olur in zip(ozel, uygun):
        if not olur:
            sonuc.append("")
            continue
        # "She runs down the hallway away from the staircase": merdivene bakan karede kadın merdivene doğru koştu
        on = onundeki(bas, o)
        uzak = [bool(x) and (x == on or bool(re.search(rf"\baway from\s+(?:the|an?|its)\s+(?:[\w-]+\s+){{0,3}}?{x}\b", o, re.I))) for x in ozler]
        if uzak[0] != uzak[1]:
            onceki = "sag" if uzak[0] else "sol"
        else:
            sozler = set(re.findall(r"[a-z]{4,}", o.lower()))
            sol, sag = (bool(sozler & x) for x in adlar)
            onceki = "sol" if sol and not sag else "sag" if sag and not sol else ters[onceki]
        sonuc.append(onceki)
    return sonuc


# Yana dönük karenin metninde yerin düzeni ve gökteki ay kalırsa model onları yeniden çizip eski açıya döndü, ay da her sahnede başka biçim aldı
_GOKTEKI = re.compile(r"(?:^|,?\s+)(?:(?:and|with|under|beneath|below)\s+)?(?:(?:a|an|the|one)\s+)?(?:(?!and\b|with\b)[\w-]+\s+){0,3}(?:moon(?![\w-]|\s*(?:light|lit))"
                      r"(?:\s+(?:hangs?|sits?|stands?|shines?|glows?|floats?|rises?)\b[^,.;]*)?|sun\s+(?:hangs?|sits?|stands?|floats?)\b[^,.;]*)", re.I)


# "Moonlight strikes from the left" de ay çizdirdi
_AY_ISIGI = re.compile(r"\b(?:the )?(?:(?:cold|cool|pale|silver|silvery|white|blue|bright|soft) )?moonlight\b", re.I)


def _gece_isigi(m: re.Match) -> str:
    return ("P" if m[0][:1].isupper() else "p") + "ale blue night light"


_YAN_SOZU = re.compile(r"\b(?:on|along|to|at) the (?:far )?(?:left|right)\b(?: side)?", re.I)
_YERDE_DURAN = re.compile(r"\b(?:lies?|stands?|spreads?|rises?|sits?|looms?|hangs?|stretch(?:es)?|waits?|runs?|extends?|towers?|glows?|rests?|leads?|opens?|is|are)\b", re.I)


def _yansiz_yer(cumle: str) -> str:
    """Yerin adı, düzeni ve ışığı tek cümledeyse yalnız "on the left / right" parçaları çıkar: "A muddy mountain road, an ox cart stands on the left, cold morning light." ->
    "A muddy mountain road, cold morning light." Cümle baştan sona düzeni anlatıyorsa ("The hoop stands on the right, ...") ""."""
    ilk, *kalan = re.split(r"\s*[,;]\s+", cumle.rstrip(" .!?"))
    if _YAN_SOZU.search(ilk):          # "A small village bakery with a stone oven on the left"
        ilk = re.sub(r"\s+with\s.*", "", ilk)
    if not kalan or _YAN_SOZU.search(ilk) or _YERDE_DURAN.search(ilk):
        return ""
    for x in filter(_YAN_SOZU.search, kalan):
        if (m := _YERDE_DURAN.search(x)) and not re.match(r"(?:(?:and|while|with)\s+)?(?:the|an?|one|two|three|rows? of|several|some)\s", x[:m.start()], re.I):
            return ""               # "The goal, a safe crossing, lies on the left", "a floor of flat, cracked clay sits on the left": öznesi önceki parçadadır
    return ", ".join([ilk, *(x for x in kalan if not _YAN_SOZU.search(x))]) + "."


def yana_donuk_yer(bas: str) -> str:
    """Kahramanın ve dünyanın tarifi, yana dönük sahne için: neyin solda, neyin sağda durduğu ve gökteki ay ile güneş çıkar."""
    ilk, *dunya = _cumleler(bas)
    kalan = []
    for c in dunya:
        ikisi = _YANLAR.search(c)
        if not ikisi and any(re.search(_TEK_YAN.format(yan), c, re.I) for yan in ("left", "right")) or ikisi and not ikisi.start():
            # Düzeni baştan sona bu cümle anlatıyorsa düşer. Dağ yolunun adı, dorukları ve ışığı da onunla düşünce arka plan beton duvar çizildi (31 Aralık provası)
            yalin = _yansiz_yer(c)
            if not yalin and not ikisi:
                continue
            c = yalin or c
        y = re.sub(r"^[\s,;]+", "", re.sub(r"(?:\s*[,;])+\s*(?=[.!?]?$)", "", _GOKTEKI.sub("", _YANLAR.sub("", c)))).strip()
        y = re.sub(r"([,;])(?:\s*[,;])+", r"\1", y)          # "wooden shutters; ; late afternoon"
        if y == c:
            kalan.append(c)
        elif len(re.findall(r"\w+", y)) > 1:
            kalan.append(y[:1].upper() + y[1:])
    return " ".join([ilk, *kalan])


# Yer hem resimle hem yazıyla anlatılınca model yazıdan yeni bir yer çizdi: "The ancient stone-paved courtyard of the old town stretches beneath a pale blue sky" kum rengi yıkık avluyu dört
# çizimin dördünde gri taş evli bir kasabaya çevirdi. Dünya cümlesi çıkınca duvarın taşı, kemeri ve rengi resimdekiyle aynı kaldı (31 Aralık).
_HAVA_VAKIT = re.compile(
    r"(?:^|(?<=[,;.])\s*|\b(?:and|under|beneath|in|with|at)\s+)(?:(?:and|with|in|under|at|the|an?)\s+)*((?:(?:early|late|deep|warm|cold|cool|low|soft|pale|bright|harsh|golden|gr[ae]y|dim|thick|thin|light|heavy|dense|"
    r"gentle|strong|steady|driving|pouring|fine|falling|swirling|blowing|winter|summer|autumn|spring|morning|midday|noon|afternoon|evening|night|sunset|dawn|dusk|orange|blue|silver|white|natural|clear|overcast|stormy|"
    r"starlit|moonless|rainy|snowy|foggy|misty),?\s+){0,4}(?:rain|drizzle|snow|snowfall|sleet|hail|fog|mist|haze|blizzard|sandstorm|dust\s+storm|night|dusk|dawn|twilight|sunset|sunrise|morning|evening|afternoon|noon|midday|"
    r"sunlight|daylight|lamplight|candlelight|firelight|light))(?=\s*(?:[,;.]|$)|\s+(?:falls|falling|casting|drifting|drifts|and|after|before|from|through|over|on|in|with|as|fills?|pours?|spills?|slants?|streams?)\b)", re.I)


# Suyu, yağışı, yangını ve dumanı kesim göstermeyebilir ("the whole house flooded waist-deep"): öyle yer yazıyla da anlatılır
_YERDE_OLAN = re.compile(r"\b(?:flood\w*|water\w*|waves?|rain\w*|downpour|drizzl\w*|puddles?|snow\w*|blizzard|ice|icy|frozen|storm\w*|fires?|flam\w*|burning|smok\w*|fog\w*|mist\w*|reef|mars|crowd\w*|seat|wheel)\b", re.I)


# Yalnız duvarlı açık yer: kapısı açık atölyede dünya cümlesi çıkınca içerisi dış duvarlı bir sokağa döndü; kırda "walls, buildings" sözü bina çizdirir. İlk yer adı bakılır: "a workshop on a narrow street" içeridir
_DUVARLI_ACIK = re.compile(r"^[^,.;]*?\b(?P<yer>(?:court)?yard|streets?|alley(?:way)?s?|lanes?|square|plaza|market\s?place)\b(?!\s+(?:lamps?|lights?|signs?|food|corner\s+\w+)\b)", re.I)


AYNI_DUVAR = "The walls, buildings, ground, materials and colors are exactly those of the last reference image."


def yeri_resimde(bas: str) -> str:
    """Yana dönük sahnede yeri son referans gösterir: tarifte yalnız kahraman, vakit ve ışık kalır."""
    ilk, *dunya = _cumleler(bas)
    acik = _DUVARLI_ACIK.match(dunya[0]) if dunya else None
    if not acik or _YERDE_OLAN.search(" ".join(dunya)) or re.search(rf"\b(?:interior|inside|indoors?|{_IC_YAPI})\b", acik[0], re.I):
        return bas
    sozler = dict.fromkeys(re.sub(r"\s+", " ", m[1]).strip().lower() for c in dunya for m in _HAVA_VAKIT.finditer(re.sub(r"\bsun\b", "sunlight", c)))
    sozler = [x for x in sozler if x != "light"][:3]
    return " ".join([ilk, AYNI_DUVAR, *([f"{', '.join(sozler).capitalize()}."] if sozler else [])])


def yan_kesim(yer, yan: str):
    """Boş ana görselin sol ya da sağ parçası, kare boyunda."""
    from PIL import Image

    w, h = yer.size
    en, boy, ust = round(YAN_PAY * w), round(YAN_PAY * h), round(YAN_UST * h)
    sol = 0 if yan == "sol" else w - en
    return yer.crop((sol, ust, sol + en, ust + boy)).resize((w, h), Image.LANCZOS)


# Model ikinci kişinin boyunu sözden değil örnek görseldeki büyüklüğünden alıyor: portresi kareyi dolduran serçe güvercin kadar, yeni doğmuş penguen
# annesinin yarısı kadar çizildi, "no bigger than the penguin's head" yetmedi. Portre gerçek orana göre küçültülünce ikisi de düzeldi (27 Aralık).
OLCEK_ACIK = os.environ.get("MERT_OLCEK", "1") != "0"
PORTRE_ALTI = 0.80                      # küçültülen portrenin alt kenarı
# Eşya da böyle: kahramanın önünde duran "palm-sized" taş başı kadar çizildi, küçültülen görselle yarısına indi, üstündeki çatlak kaldı.
AVUC_ORANI = 0.26


def esya_orani(bas: str, nesne: str) -> float:
    """Avuca sığan ana nesnenin örnek görselde kaplayacağı pay, büyük nesnede ve parmak boyundaki kahramanda 1.0."""
    return AVUC_ORANI if _avuca_sigar(bas, nesne) and not MINIK.search(_ad_obegi(bas)) and not minik_olcek(bas) else 1.0


def kucult(portre, oran: float):
    """Portre aynı düz duvarın önünde, karenin oran kadarını kaplayacak biçimde küçülmüş olarak; duvar kenar sütunlarından uzatılır."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    g = portre.convert("RGB")
    a = np.asarray(g, dtype=np.float32)
    h, w = a.shape[:2]
    kenar = max(1, w // 60)
    gecis = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
    duvar = a[:, :kenar].mean(1)[:, None] * (1 - gecis) + a[:, -kenar:].mean(1)[:, None] * gecis
    ust = round((PORTRE_ALTI - oran) * h)
    satir = np.clip((np.arange(h) - ust) / oran, 0, h - 1).astype(int)
    tuval = Image.fromarray(duvar[satir].clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2))
    kisi = g.resize((max(1, round(w * oran)), max(1, round(h * oran))), Image.LANCZOS)
    maske = Image.new("L", kisi.size, 0)
    ImageDraw.Draw(maske).rectangle((kenar, kenar, max(kenar, kisi.width - kenar - 1), max(kenar, kisi.height - kenar - 1)), fill=255)
    tuval.paste(kisi, ((w - kisi.width) // 2, ust), maske.filter(ImageFilter.GaussianBlur(3)))
    return tuval


def tek_olcek(ozel: str, kahraman: str = "") -> str:
    """Kare tek çekim ölçeği taşır. "Kartal atılır ... Close-up of the eye ... Over-the-shoulder tracking shot" yazan sahnede
    model ölçekleri birden çizip kadraja ikinci bir kartal koydu. Ölçekler çelişiyorsa eylemden sonra gelen kamera cümleleri
    düşer: kare eylemle başlar."""
    cumleler = _cumleler(ozel)
    kamera = {}
    for i, c in enumerate(cumleler):
        yerler = [m.start() for kalip, _ in KADRAJLAR if (m := re.search(kalip, c, re.I))]
        if yerler and len(c[:min(yerler)].split()) <= 3:
            kamera[i] = min(_kadraj_no(c, kahraman), TAM_BOY)       # "wide" ile "full-body" çelişmez
    if len(set(kamera.values())) < 2:
        return ozel
    return " ".join(c for i, c in enumerate(cumleler) if i == 0 or i not in kamera)


_IKI_OZNE = re.compile(r"((?:He|She|They|(?:The|His|Her)\s+(?:[\w-]+\s+){0,2}?[\w-]+))\s+and\s+((?:the|his|her|an?)\s)", re.I)


# "swaddled in a yellow blanket that covers both legs and feet": göğsü de saran battaniye yakın planda bebeğin üstünde kalır
_BACAGI_ORTEN = re.compile(r"\s+that\s+covers?\s+(?:(?:both|his|her|its|the)\s+)?(?:legs|feet|knees)(?:\s+and\s+(?:feet|toes))?\b", re.I)


def _ustu(cumle: str) -> str:
    """Yakın kadraj için cümlenin bel altını ve zemini anlatan parçaları çıkmış hâli. Cümlenin tamamı atılınca aynı cümledeki
    gömlek de, ıslak zeminde duran kart da kayboluyordu (24 Aralık denetimi)."""
    def alt(x: str) -> bool:
        return bool(ALT_KISIM.search(OLCU.sub(" ", x)))         # "six feet tall" ayak değildir

    cumle = _BACAGI_ORTEN.sub("", cumle)
    if not alt(cumle):
        return cumle
    kalan, giyer = [], ""
    for i, x in enumerate(filter(None, _PARCA.split(cumle.rstrip(".!? ")))):
        if alt(x):
            kisa = _ALT_KUYRUK.sub("", _ZEMINLI.sub(lambda m: " with" if m[1] else "", x))
            if alt(kisa) or len(kisa.split()) < 2:
                # "wears leather boots, a green cloak": fiil sonraki parçaya geçer
                m = re.match(r"(?:.*\s)?(?:wears?|wearing|dressed in|in)(?=\s)", x, re.I)
                giyer = m[0] if m and not alt(m[0]) else ""
                continue
            x = kisa
        elif i and not kalan and not giyer and re.match(r"(?:\w+(?:ing|ed)|with|its|their)\b|[a-z-]+(?:\s+and\s+[a-z-]+)?$", x):
            continue            # atılan zeminin sıfatı: "asphalt covers the ground, glowing with neon", "the water laps at his boots, cold and relentless, urging him on"
        kalan.append(f"{giyer} {x}".strip())
        giyer = ""
    if not kalan and len(giyer.split()) > 3:
        kalan = [re.sub(r"\s+(?:wears?|wearing|dressed in|in)$", "", giyer, flags=re.I)]
    metin = ", ".join(kalan)
    if ikili := _IKI_OZNE.match(cumle):         # "He and the girl strain ..., legs digging into the stone" -> "He, the girl strain ..." olmaz
        metin = re.sub(rf"^{re.escape(ikili[1])}, (?={re.escape(ikili[2])})", f"{ikili[1]} and ", metin)
    return metin[:1].upper() + metin[1:] + (cumle[-1] if metin and cumle[-1] in ".!?" else "")


def _ustu_dunya(cumle: str) -> str:
    """"The unraveled sweater lies on the floor by the hearth." bel üstü karede "The unraveled sweater." diye kalıyordu (228. prova, 1 Ocak): yerde duran eşya o kadrajda görünmez, yazılmaz."""
    y = _ustu(cumle)
    kalan = y.rstrip(".!? ")
    return "" if y != cumle and cumle.startswith(kalan) and re.match(r"\s+(?:lies|lying|stands?|standing|rests?|resting|sits|sitting)\b", cumle[len(kalan):], re.I) else y


_BEDENI = (r"crown|heads?|necks?|backs?|chests?|bell(?:y|ies)|shoulders?|eyes?|ears?|horns?|tails?|wings?|paws?|claws?|muzzle|snout|beak|fur|hide|scales|hips?|"
           r"waists?|wrists?")


def _dunya(ortak: list[str]) -> list[str]:
    """Ortak cümlelerden kahramanı anlatanlar çıkmış hâli: ilk cümle, zamirle ya da kahramanın adıyla başlayanlar, giysisi."""
    ad = "|".join(map(re.escape, {_ad(ortak[0]), *_ozel_ad(ortak[0])} - {""})) if ortak else ""
    o = re.compile(rf"{_ZAMIR}|(?:The )?(?:{ad or '-'})\b|.*\b(?:he|she|his|her|wears|wearing)\b|"
                   rf".*\b(?:its|their)\s+(?:\w+\s+)?(?:{_BEDENI})\b", re.I)        # "A single feather rests on its crown" ara plana tüy çizdirdi
    return [c for c in ortak[1:] if not o.match(c)]


# "The wooden plank lies across the gap" mekân sözü, "He steadies the rough brown plank" olay: karede iki kalas çizildi, biri elinde, biri yerde. Klipte ikincisi
# havada belirdi (15:00 videosu, 31 Aralık). Kahramanın elindeki eşyanın yerini söyleyen mekân cümlesi o sahnede yazılmaz.
_ELDEKI_ESYA = (r"(?:plank|board|beam|log|ladder|basket|bucket|pail|lantern|crate|box|chest|rope|sack|suitcase|barrel|broom|shovel|spade|axe|hammer|net|umbrella|chair|stool|book|map|candle|"
            r"torch|kettle|pot|jug|jar|tray|cart|wheelbarrow|bicycle|sled|kite|drum|guitar|violin|oar|anchor|flag|sword|shield|spear|bow|letter|key|toolbox|trunk|bench|table|door|gate)")
_MEKANDA_DURAN = re.compile(rf"The\s+(?:(?!(?:the|an?)\b)[\w-]+\s+|(?!(?:the|an?)\b)[\w-]+,\s+(?!(?:the|an?|and)\b)){{0,3}}?({_ELDEKI_ESYA})\s+(lies|rests|stands|sits|leans|waits|spans|stretches|hangs|"
                            r"is\s+(?:lying|resting|standing|leaning|set|placed|propped|hanging))\b(.*)", re.I | re.S)
# Asılı duran kapı, bayrak ya da ip yerinde tutulur: "He pulls the rope", "The rope hangs from the beam" aynı iptir
_ASILI_KALIR = {"door", "gate", "flag", "rope", "net", "table", "bench", "map"}
# "The wooden bucket hangs from a rope at the mouth, the rope lies coiled on the left, the stone steps lead up on the right.": her virgülden sonrası ayrı bir cümledir
_YENI_YER = re.compile(r",\s+(?:and\s+)?(?=(?:the|an?)\s+(?:[\w-]+\s+){1,4}?(?:lies?|leads?|stands?|rests?|sits?|hangs?|leans?|rises?|waits?|glows?|burns?|stretch(?:es)?|spans?|is|are)\b)", re.I)
_ELINDE_IS = (r"\b(?:steadi|steady|hold|grip|grasp|clutch|carr[iy]|lift|rais|push|pull|drag|shov|set|plac|lay|lower|heav|turn|swing|slid|adjust|position|balanc|roll|hoist|haul|shift|mov|grab|"
          r"pick|catch|clasp|cradl|hug|tak|bring|wield|lean|prop|guid|tip|tilt|pour|empt|dip|dump|dangl)[a-z]{0,4}\s+"
          r"(?:(?:up|down|on|onto|at|against|out)\s+)?(?:the|his|her|its|their|a|an)\s+(?:(?!(?:and|with|of|to|from|on|in|at|over|by|near|beside|under|across)\b)"
          r"[\w-]+,?\s+){0,3}?%s\b(?!['’-])")
_BOSLUK = r"\b(?:gap|ravine|chasm|gorge|canyon|crevasse|crevice|abyss|ditch|trench|pit|stream|river|creek|brook)\b"


def elindeki_esya(bas: str, ozel: str, ana: bool = False) -> str:
    """"The wooden plank lies across the gap, its rough surface gleaming." -> "" ("He steadies the rough brown plank across the dark ravine."). Olay uçurumu anmıyorsa o kalır:
    "A deep gap splits the ground under the plank.". ana: ana görselde yalnız uçurumun üstündeki kalas düşer, uçurum kalır; avluyu boydan boya kaplayan bir tahta yol
    çizilmiş, boş yerin karesine ve sonraki sahnelere geçmişti (31 Aralık, 15:00 filminin yerel çizimi)."""
    def yeni(x: str) -> str | None:
        """Yerini söyleyen parçanın yeni hâli; değişmiyorsa None."""
        m = _MEKANDA_DURAN.match(x)
        ad = m[1].lower() if m else ""
        # "the bucket now empty, and lets it descend": ipinden salınan kova da eldedir
        if (not m or "hang" in m[2].lower() and ad in _ASILI_KALIR
                or not re.search(rf"{_ELINDE_IS % ad}|\b{ad}\b[^.!?]*\blets?\s+it\s+(?:\w+ly\s+)?(?:descend|down|drop|fall|go|slide)\b", ozel, re.I)
                or re.search(rf"\b(?:another|second|other)\s+(?:[\w-]+\s+){{0,2}}?{ad}\b", ozel, re.I)):
            return None
        bosluk = re.search(rf"\b(?:across|over|above)\s+(?:the|an?)\s+(?:[\w-]+\s+){{0,2}}?({_BOSLUK})", m[3], re.I)
        if not bosluk or not ana and re.search(_BOSLUK, ozel, re.I):
            return None if ana else ""
        ne = bosluk[1].lower()
        return f"A deep {ne} {'flows' if re.match('stream|river|creek|brook', ne) else 'splits the ground'}{' across the place' if ana else f' under the {ad}'}"

    def yaz(m: re.Match) -> str:
        parcalar = _YENI_YER.split(m[2])
        olan = [(x, yeni(x)) for x in parcalar]
        if all(y is None for _, y in olan):
            return m[0]
        duran, acilan = ", ".join(x for x, y in olan if y is None), [y for _, y in olan if y]
        return "".join(f"{m[1]}{x[:1].upper()}{x[1:]}{m[3]}" for x in ([duran] if duran else []) + acilan)
    ilk, *kalan = re.split(r"(?<=[.!?])(?=\s)", bas, maxsplit=1)
    return ilk + re.sub(r"(\s*)([^.!?]+)([.!?])", yaz, kalan[0]) if kalan else bas


def askidan_alinan(bas: str, kalan: str, ozel: str) -> str:
    """Asılı durduğu yerden ele geçen eşya karede bir tanedir. Mekân cümlesi düşse de örnek görselde asılı duran kova çizilmeye devam etti; bu sözle üç çizimin üçünde tek
    kova kaldı, poddaki ana karenin yerdeki fazla kovası da silindi (21:00 videosu, 1 Ocak; Tutarlılık'ın denemesi). kalan: yeri söylenmeyen ortak metin."""
    from otonom_denetci import adindan_cinsi

    inen = [m[1].lower() for m in re.finditer(rf"\bthe\s+((?:(?!(?:and|of|in|on|at|to|from|with)\b)[\w-]+\s+){{0,3}}?{_ELDEKI_ESYA})\s+(?:hangs|dangles|is\s+hanging)\b", bas, re.I) if m[0].lower() not in kalan.lower()]
    cumleler = _cumleler(ozel) if inen else []
    if not cumleler:
        return ozel
    onun = {"man": "his", "boy": "his", "woman": "her", "girl": "her"}.get(adindan_cinsi(bas), "the character's")
    return " ".join([cumleler[0], f"The frame shows one single {inen[0]}, the one in {onun} hands; the place where it hung is empty.", *cumleler[1:]])


def _dusecek(ortak: list[str], ozel: str, yerin_basi: str = "") -> tuple[int, bool]:
    """Sınırı aşan metinden ilk düşecek ortak cümle (ilk ve son cümle hiç) ve önemli olup olmadığı. Sıra: kahramanın genel
    tarifi, mekânın bu sahnede anılmayan ayrıntısı, anılan ayrıntısı, en son göz, saç ve giysi: o düşünce mavi gözler sahnedeki
    altın ışıkla altın rengi oldu. Son ikisi önemlidir, sahnenin doku cümlelerinden sonra düşer."""
    def sozcukler(x: str) -> set[str]:
        return set(re.findall(r"\w{4,}", x.lower())) - {"with", "from", "into", "over", "under", "that", "this", "while", "through"}

    sahnede = sozcukler(ozel)

    def sira(i: int) -> tuple[int, int]:
        c = ortak[i]
        if c == yerin_basi:          # mekânın adı: "Interior of a vast, ancient sand-filled cavern." düşüp yüzdeki ışık cümlesi kalıyordu (217. prova, 1 Ocak)
            return 1, 99
        oz = sozcukler(c) - {"lies", "stands", "rests", "sits", "hangs"}
        tur = 2 if YUZ_TARIFI.search(c) else 0 if re.match(_ZAMIR, c) or oz and oz <= sahnede else 1         # sahnenin aynen söylediği cümle boşuna durur
        return tur, len(sahnede & sozcukler(c))

    i = min(range(1, len(ortak) - 1), key=sira)
    tur, ortusen = sira(i)
    return i, tur == 2 or (tur == 1 and ortusen > 0)


def _isini_soyler(cumle: str, bas: str) -> bool:
    """Cümlenin öznesi kahraman ya da onun eli mi: "He bends, cupping the water", "Slowly, the nomad kneels", "Her fingers close around the rope"."""
    adlar = "|".join(map(re.escape, {_ad(bas), *_ozel_ad(bas)} - {""})) or "-"
    once = r"(?:(?:\w+ly|\w+ing|with|as|while|when|after|before|then|now|at last|in one)\b[^,;:]{0,60},\s+)?"
    ozne = rf"(?:he|she|they|it|(?:the\s+)?(?:{adlar}))\s+(?!(?:is|are|was|were|has|have|wears?|seems?|looks\s+like|remains?)\b)"
    eli = r"(?:his|her|their|its)\s+(?:(?:left|right|both|two|bare|gloved|wet|trembling|shaking)\s+)*(?:hands?|fingers|fingertips|arms?|paws?|beak|trunk)\s+"
    return bool(re.match(rf"{once}(?:{ozne}|{eli})(?:\w+ly\s+)?[a-z]+", cumle, re.I))


# "Interior of a vast, ancient sand-filled cavern, floor covered in ..." ilk virgülden kesilince "Interior of a vast." kaldı (217. prova, 1 Ocak): mekânın adı düştü.
_MEKAN_SIFATI = (rf"(?:{_SIFATLAR}|\w+ing(?<!building)(?<!clearing)(?<!landing)|vast|dim|dimly lit|cozy|cosy|grand|ornate|modest|busy|sunlit|moonlit|damp|cold|warm|humid|deep|low|high|steep|misty|foggy|snowy|barren|bare|open|empty|"
                 r"remote|simple|spacious|airy|bleak|lush|rocky|sandy|windy|rainy|stormy|frozen|icy|shadowy|gloomy|murky|tidy|messy|modern|medieval|victorian|rural|urban|coastal|industrial|underground)")
_SIFATTA_BITEN = re.compile(rf"\b(?:an?|the|one|his|her)\s+{_MEKAN_SIFATI}(?:,?\s+{_MEKAN_SIFATI})*$", re.I)


def _mekan_basi(cumle: str) -> str:
    """Yer cümlesinin mekânı adıyla söyleyen ilk parçası; cümle yalnız ondan oluşuyorsa sıfatları da düşer."""
    parcalar = re.split(r",\s+", cumle.rstrip("."))
    for i in range(1, len(parcalar) + 1):
        bas = ", ".join(parcalar[:i])
        if not _SIFATTA_BITEN.search(bas):
            break
    if i == len(parcalar) and i > 1 and _SIFATTA_BITEN.search(parcalar[0]):
        bas = re.sub(r"\b(an?|the|one|his|her)\s+[\w'’-]+(?:\s+[\w'’-]+)*,\s.*?([\w'’-]+)$",
                     lambda m: f"{m[1] if m[1].lower() not in ('a', 'an') else ('An' if m[2][0].lower() in 'aeiou' else 'A') if m[1][0] == 'A' else 'an' if m[2][0].lower() in 'aeiou' else 'a'} {m[2]}", bas, count=1, flags=re.I)
    return f"{bas}."


def _dusecek_sahne(cumleler: list[str], bas: str, tarifler: list[str]) -> int | None:
    """Sınırı aşan sahnenin ilk düşecek cümlesi: sondan başa ön plan ve doku, sonra ışık, en son kahramanın ikinci işi. Yer, ilk eylem, kamera cümlesi ve
    ikinci kişiyi ya da ana nesneyi anan cümle hiç düşmez. Susuz Göçebe'nin finalinde "He bends, cupping the clear water in his hands" düşmüş, "The raincoat is
    soaked at the hem" kalmıştı: göçebe suyun başında elleri boş durdu (29 Aralık)."""
    ilk = 2 if cumleler and BASKA_YER.match(cumleler[0]) else 1
    olur = [i for i in range(len(cumleler) - 1, ilk - 1, -1)
            if not KAMERA.search(cumleler[i]) and _kadraj_no(cumleler[i], bas) is None
            and not any(_gecer(t, cumleler[i]) for t in tarifler)]
    return min(olur, key=lambda i: (_isini_soyler(cumleler[i], bas), bool(ISIK.search(cumleler[i]))), default=None)


# Müfettişin ceketi ve kravatı balıkçının önlüğünün altına çizildi, bir sahnede müfettiş hiç çıkmadı: eski metinle dört karenin dördü kusurlu. İki kişiyi
# kendi giysisiyle anan cümle EN BAŞTA durunca dört karenin dördünde ikisi de vardı ve giysiler karışmadı; ikinci kişinin tarifinden sonra durunca biri bozuktu.
# Kadınla erkekte de yazılır: cümlesiz karede hasta doktorun arkasında kayboldu, doktor onun şalını ve geceliğini giydi; aynı tohum ve referanslarla cümle ikisini de
# düzeltti. Boksörün kazınmış başına eklenen saç, baş cümlede _basi ile anılınca gelmedi (29 Aralık).
IKI_KISILIK = "{} act in this shot, each only in {} own clothes: {}{} in {}, {}{} in {}."
_GIYER = re.compile(r"\b(?:wearing|wears|dressed in)\s+(.+?)(?=[.;]|$|,?\s+(?:and\s+)?(?:holding|carrying|gripping|clutching|leaning|standing|sitting)\b)", re.I)
# "Wind pulls at her coat", "his hands grip the jacket", "lays her palm on his jacket", "she pulls her coat tighter": giysi sahibinin üstünde kalır (29 Aralık)
_GIYSI_DEGISIR = (r"\b(?:takes?|taking|puts?|putting|pull(?:s|ing)?|wrap(?:s|ping)?|drap(?:es|ing)|(?<!\bhis )(?<!\bher )(?<!\btheir )(?<!\bboth )(?<!\bthe )(?<!\bwhose )hand(?:s|ing)|giv(?:es|ing)|"
                  r"lend(?:s|ing)|remov(?:es|ing)|slip(?:s|ping)?|wear(?:s|ing)|tie(?:s|d)|button(?:s|ing)|throw(?:s|ing)|tear(?:s|ing)|lay(?:s|ing)|chang(?:es|ing)|swap(?:s|ping)?|"
                  r"trad(?:es|ing))\b(?!\s+(?:at|(?:his|her|their|the|both|one|an?)\s+(?:[\w-]+\s+){{0,2}}?(?:hands?|palms?|arms?|head|cheek|forehead|fingers?|fists?|thumbs?))\b)[^.;]*\b{}\b"
                  r"(?!\s+(?:tight(?:er|ly)?|closer|closed|shut|straight)\b(?!\s+(?:around|over|on)\s+(?!(?:him|her|them)sel(?:f|ves)\b)))")


# Denetçinin sormadığı seyrek giysiler: "a white judogi" iki kişilik cümlede yine geçer
_NADIR_UST = re.compile(r"\b((?:an?\s+)?(?:(?!(?:and|or|with|of|in|his|her|the|a|an|wearing)\b)[\w-]+,?\s+){0,3}(?:peacoat|sundress|nightshirt|nightdress|cassock|habit(?!\s+of)|tutu|thobe|djellaba|burqa|yukata|hakama|"
                        r"vestments|entari|jubbah|bisht|cepken|costume|outfit|clothes|rags|romper|onesie|bodice|sarong|shawl|"
                        r"qipao|cheongsam|ao dai|tabard|fleece|bolero|karategi|judogi|gi|polo|"
                        r"(?:cloth|sheet|hide|pelt|fur|skin|blanket)(?=\s+(?:(?:wrapped|draped|tied|slung)\s+)?(?:around|over|about)\s+(?:his|her)\b)))\b(?!\s+(?:lining|collar|shirt|hat|pattern|player|ball|blanket|rug|mat|throw|bag)\b)", re.I)


# "A sand-colored, knee-length raincoat" virgülden bölününce rengi düşüyor, cümle "knee-length raincoat" diyordu (Susuz Göçebe, 29 Aralık)
_SIFATLA_BITER = re.compile(
    r"^(?:an?\s+)?(?:[\w-]+\s+){0,2}(?:[\w-]+-(?:colou?red|length|worn|fitting|knit|\w+ed)|long|short|heavy|light|thick|thin|loose|faded|worn|torn|old|new|simple|plain|tattered|tailored|fitted|patched|"
    r"dusty|muddy|dirty|oversized|battered|padded|quilted|ragged|soft|rough|crisp|clean|bulky|sleeveless|dark|bright|pale|black|white|gr[ea]y|brown|beige|tan|khaki|olive|cream|red|crimson|"
    r"scarlet|maroon|burgundy|orange|yellow|mustard|gold|golden|green|teal|turquoise|blue|navy|indigo|purple|violet|pink|silver)$", re.I)


# Yürüyen kahraman "close-up" yazsa da boydan çiziliyor: pantolonu ve çizmesi yakın plan diye metinden çıkınca göçebe çıplak bacakla, yalın ayak yürüdü.
# Aynı tohumda ikisi yazılınca doğru giyindi, kadraj değişmedi (29 Aralık). Suya eğilen de öyle: çömelince ayağı kadraja girdi, çizmesi yoktu (30 Aralık).
_YURUR = re.compile(r"(?:^|\b(?:and|then|he|she|they)\s+|,\s+)(?:(?:\w+ly|then)\s+)?(?:walks?|follows?(?![^.;]*\b(?:eyes|gaze|finger)\b)|trudges?|strides?|marches|hurr(?:y|ies)|jogs?|sprints?|"
                    r"strolls?|wanders?|limps?|hikes?|staggers?|plods?|treks?|dash(?:es)?|rush(?:es)?|runs?(?!\s+(?:his|her|their|an?|the|one|two)\b)|"
                    r"kneels?|crouch(?:es)?|squats?|stoops?|bends?(?:\s+(?:his|her|both|their)\s+knees|(?!\s+(?:his|her|their|its|an?|the|over)\b)))\b", re.I)


def _yurur(bas: str, ozel: str) -> bool:
    """Sahnenin ilk işi kahramanın yürümesi, koşması ya da yere çömelmesi mi? Yan cümledeki ("while she runs toward him") sayılmaz."""
    c = _cumleler(ozel)
    if len(c) > 1 and BASKA_YER.match(c[0]):
        c.pop(0)
    if not c or not (_isini_soyler(c[0], bas) or re.match(r"\w+,\s+(?:he|she|they)\b", c[0], re.I)):
        return False
    ad = "|".join(map(re.escape, {_ad(bas), *_ozel_ad(bas)} - {""})) or "-"
    ana = re.split(r"\b(?:while|as|when|until|before|after)\b", c[0])[0]
    return bool(_YURUR.search(re.sub(rf"^(?:the\s+)?(?:{ad})\s+", "he ", ana, flags=re.I)))


# "He sits on the sand with the kite across his knees" (uçurtma denemesi, 2 Ocak): bel üstü istendi, bağdaş kuran adam ayağıyla çizildi; botu metinden düştüğü için çıplak ayaklı çıktı
_YERE_OTURAN = re.compile(r"^(?:He|She|The\s+[\w\s-]{2,40}?)\s+(?:now\s+)?(?:sits|is\s+sitting|is\s+seated)\s+(?:down\s+)?(?:cross-legged\b|(?:cross-legged\s+)?(?:on|in)\s+the\s+(?:[\w-]+\s+){0,2}?(?:ground|sand|floor|grass|snow|rug|carpet|deck|rocks?|dirt|pier|dock)\b)", re.I)


def bacagi_gorunur(bas: str, ozel: str) -> bool:
    """Yakın kadraj istense de bacağı ve ayağı çizilen insan mı? Belinden aşağısı suyun, arabanın içindeyse değil."""
    from otonom_denetci import _insan

    return bool(_insan(bas)) and not GIZLI_ALT.search(ozel) and (_yurur(bas, ozel) or bool((c := _cumleler(ozel)) and _isini_soyler(c[0], bas) and _YERE_OTURAN.match(c[0])))


def belden_yukari(eylem: list[str]) -> str:
    """Yakın kadrajın olay metni; ilk cümlenin atılan parçası işi yapanı da götürüyorsa ("He sits on the sand with the kite across his knees, both hands steady") o cümle bütün kalır."""
    ilk = _ustu(eylem[0])
    ilk = ilk if ilk and ilk.split()[0].lower() == eylem[0].split()[0].lower() else eylem[0]
    return " ".join(y for y in [ilk, *map(_ustu, eylem[1:])] if y)


# "A single bright crimson scarf hangs loosely around his neck": giyer fiili olmayan cümledeki eşya
_TAKTIGI = re.compile(rf"\b((?:an?|one)\s+(?:(?!(?:and|or|with|of|in|on|from|to)\b)[\w-]+,?\s+){{0,5}}(?:{_UST_AKSESUAR}))\s+(?:hangs|is|rests|sits|lies|wrapped|tied|knotted|slung|around|on)\b", re.I)


# "a faded charcoal work shirt with a bright green leather strap across his chest": gömleğin eki sayılıp düşünce iki kişilik karenin özetinde kayış hiç geçmedi, finalde
# yarım çizildi, klipte kayboldu (b5t229ac, 31 Aralık). Kişiyi sahneden sahneye tanıtan tek parlak renk budur.
_PARLAK_EK = re.compile(rf"\s(?:with|and|over)\s+((?:an?|one)\s+(?:(?!(?:and|or|with|of|in|on|from|to)\b)[\w-]+,?\s+){{0,2}}?(?:bright|vivid|neon)\s+(?:(?!(?:and|or|with|of|in|on|from|to)\b)[\w-]+,?\s+){{1,3}}?"
                        rf"(?:straps?|sash|armband|patch|bandolier|ribbon|rosette|suspenders|belt|{_UST_AKSESUAR}))\b", re.I)


def _giydikleri(tarif: str, yakin: bool, hepsi: bool = False) -> list[str]:
    """Tarifte yazan giysiler; uzunsa yalnız üst giysi ve en sonuncusu ("white gloves"), yakın planda bel altı yok. hepsi: uzunu da kısalmaz ve
    ayrı cümledeki atkı da yazılır. Boydan portrede göçebenin pantolonu listede yoktu: paçası dizinde bitti, sonraki sahne çıplak ayaklı çıktı."""
    from otonom_denetci import _RENK, _gorunum

    ortak = _cumleler(tarif)
    kendi = " ".join(c for c in ortak if c not in _dunya(ortak))
    m, ust = _GIYER.search(kendi), _gorunum(kendi).get("ust", "") or ((n := _NADIR_UST.search(kendi)) and n[1])
    if not ust:
        return []
    if not m:
        return [ust]
    giyer = re.sub(r"^wearing\s+", "", _ustu(f"wearing {m[1]}") if yakin else m[1], flags=re.I)
    parca, onceki = [], ""          # "a long, worn coat" ve "a red and white striped sweater" tek giysidir
    for x in re.split(r"(,\s+(?:and\s+)?|\s+and\s+)", giyer):
        if re.fullmatch(r"(?:,\s+(?:and\s+)?|\s+and\s+)?", x):
            onceki = x
        elif parca and onceki.strip() == "," and _SIFATLA_BITER.match(parca[-1].split(', ')[-1]) and not re.match(r"(?:an?|the|his|her|its)\b", x, re.I):
            parca[-1] += f", {x}"
        elif parca and onceki.strip() == "and" and re.fullmatch(rf"(?:an?\s+)?(?:[\w-]+\s+)?(?:{_RENK})", parca[-1].strip(), re.I) and not re.match(r"an?\s", x, re.I):
            parca[-1] += f" and {x}"
        else:
            parca.append(x)
    p = [re.sub(r"^with\s+|\s+(?:(?:pulled|draped)\s+over|over|with|tied|buttoned|pinned|across|around|on)\s.*", "", x.strip(" ."), flags=re.I) for x in parca if x.strip(" .") and not re.match(r"its\b", x, re.I)]
    p = [re.sub(r"^An?(?=\s)", lambda m: m[0].lower(), x) for x in p]         # ayrı cümledeki "An orange life vest" listeye büyük harfle giriyordu
    if hepsi:
        return p + [t for t in _TAKTIGI.findall(kendi.replace(m[0], "")) if t.split()[-1].lower() not in " ".join(p).lower()]
    if len(" ".join(p)) > 80:
        esas = next((x for x in p if ust.split()[-1] in x.lower()), ust)
        p = [esas] + [x for x in p[-1:] if x != esas]
    return p + [x for x in _PARLAK_EK.findall(f" {giyer}")[:1] if x.split()[-1].lower() not in " ".join(p).lower()]


# "a dark blue wool shawl over a long grey dress": şalın, önlüğün, hırkanın altındaki elbise bacakları örter; özetten düşünce üç kişilik karede hiç yazılmıyordu (31 Aralık provası).
_ETEKLI = r"\s+over\s+(?:an?|her|his)\s+(?:[\w-]+,?\s+){0,4}?(?:dress|gown|robe|skirt|kaftan|caftan)\b"


def _etegiyle(tarif: str, giydikleri: list[str], altiyla: bool = False) -> list[str]:
    """Kişinin giysileri, altındaki uzun elbisesiyle; elbise ayrıca sayılıyorsa eklenmez. altiyla: yeleğin, önlüğün altındaki gömlek de yazılır (tek başına boydan portre)."""
    hepsi, alti = ", ".join(giydikleri), _ETEKLI.replace("(?:dress|", "(?:t-shirt|shirt|blouse|sweater|turtleneck|tunic|dress|") if altiyla else _ETEKLI
    return [x + m[0] if (m := re.search(rf"(?<={re.escape(x)}){alti}", tarif)) and m[0].split()[-1] not in hepsi else x for x in giydikleri]


_KEL = re.compile(r"\b(?:(shaved|shaven|bald)\s+(?:head|scalp)|head\s+(?:is\s+)?(?:\w+ly\s+)?(shaved|bald)|(bald)(?!\s+(?:eagle|spot|patch|vulture|ibis))|(buzz) ?cut)\b", re.I)


# "A samurai of forty, stocky, black topknot": "the samurai with stocky, black topknot" yazılıyordu
_BOY_POS = re.compile(r"^(?:(?:stocky|lean|thin|slim|slender|tall|muscular|athletic|heavyset|broad-shouldered|plump|petite|chubby|wiry|burly|sturdy|small|freckled|tanned|sunburnt|sunburned|weathered|wrinkled|gaunt|frail|skinny|lanky|stooped),\s+)+", re.I)
_TOPLU_SAC = re.compile(r"(?:\bwith|\band|,)\s+((?:(?:an?|two|twin)\s+)?(?:(?!(?:and|or|with|of|in|his|her|the|a|an|girl|boy|woman|man|child|kid|face|skin|eyes|build|cheeks|nose|freckles|"
                        r"[\w-]+[- ]old)\b)[\w-]+,?\s+){0,4}?"
                        r"(?:braids?|plaits?|pigtails|ponytail|bun|topknot|bob|mohawk|afro|dreadlocks|cornrows|curls|mullet|(?:crew|pixie|bowl|pageboy|boy)[- ]cut))\b"
                        r"(?!\s+of\b|\s+(?:in|on)\s+(?!(?:his|her)\s+(?:head|hair)\b))", re.I)


def _giyerek(tarif: str) -> str:
    """"two black braids, a red sweater, blue jeans and white sneakers" -> "two black braids, wearing a red sweater, blue jeans and white sneakers": üç kişilik karede
    yan kişinin giysisi yalnız ilk cümlede yazar, "wearing" denmeyen tarifin pantolonu orada yoktu."""
    from otonom_denetci import _BASTA, _UST, _insan

    if _insan(tarif) != 1 or _GIYER.search(tarif) or len(ust := _giydikleri(tarif, False)) != 1:
        return tarif
    giysi, ogeler = re.compile(rf"\b(?:{_UST}|{_ALT_GIYSI}|{_BASTA}|gloves|mittens|tie|belt)\b", re.I), _ogeler(tarif)
    n = next((i for i, x in enumerate(ogeler) if ust[0].split()[-1].lower() in x.lower()), 0)
    if not n:
        return tarif
    m = re.fullmatch(r"(.*?)\s+(?:with|in)\s+(an?\s(?:(?!\b(?:with|in)\b).)*)", ogeler[n])         # "a woman of forty in a white uniform"
    return f"{', '.join([*ogeler[:n], *([m[1]] if m else [])])}, wearing {_sirala([m[2] if m else ogeler[n], *(x for x in ogeler[n + 1:] if giysi.search(x))])}."


def _basi(tarif: str) -> str:
    """" with a shaved head", " with slicked blond hair", " with two brown braids": yazılmayınca kazınmış başlı boksöre dört karenin üçünde saç çizildi.
    Sakal ve bıyık yazılmaz: yazılmadan da doğru çizildi, cümleyi uzatıyordu (29 Aralık)."""
    from otonom_denetci import _gorunum

    ortak = _cumleler(tarif)
    kendi = " ".join(c for c in ortak if c not in _dunya(ortak))
    if m := _KEL.search(kendi):
        return " with a buzz cut" if m[4] else f" with a {(m[1] or m[2] or m[3]).lower()} head"
    sac = _gorunum(kendi).get("sac", "") or ((m := _TOPLU_SAC.search(kendi)) and _BOY_POS.sub("", m[1]))
    # "a thin elderly man with a long tangled gray beard" (Diyojen provası, 31 Aralık): adı yalnız "old man" olan, saçı yazmayan ihtiyarı komutandan ayıran tek söz sakalıdır
    sakal = "" if sac or not re.fullmatch(r"(?:(?:old|young|elderly|tall|thin)\s+)*man", _kisa_ad(tarif), re.I) else (m := re.search(r"\ban?\s+(?:(?!(?:no|and|with|of)\b)[\w-]+,?\s+){0,4}?(?:beard|mo?ustache)\b", kendi, re.I)) and m[0]
    if re.match(r"(?!an?\b|two\b|twin\b|one\b)[\w-]+(?:\s+[\w-]+)*?\s*(?:braid|plait|ponytail|bun|topknot|bob|mohawk|afro|mullet|cut)$", sac or "", re.I):
        sac = f"{'an' if sac[0].lower() in 'aeiou' else 'a'} {sac}"           # "freckled face, red braid" -> "with a red braid"
    return f" with {sac or sakal}" if sac or sakal else ""


def _ogeler(tarif: str) -> list[str]:
    """Tarifin virgülle ve "and" ile ayrılan parçaları; "a long, worn coat" ve "a red and white sweater" bölünmez."""
    from otonom_denetci import _RENK

    parcalar: list[str] = []
    for ara, x in zip([",", *(y.strip() for y in re.findall(r",\s+(?:and\s+)?|\s+and\s+", tarif))], re.split(r",\s+(?:and\s+)?|\s+and\s+", tarif.strip().rstrip("."))):
        son = re.split(r"\b(?:wearing|in|with)\s+", parcalar[-1])[-1] if parcalar else ""
        surer = son and not re.match(r"(?:an?|the|his|her|its)\b", x, re.I)
        if surer and ara == "and" and re.fullmatch(rf"(?:an?\s+)?(?:[\w-]+\s+)?(?:{_RENK})", son, re.I):
            parcalar[-1] += f" and {x}"
        elif surer and _SIFATLA_BITER.match(son):
            parcalar[-1] += f", {x}"
        else:
            parcalar.append(x)
    return parcalar


def giysileri_dusen(tarif: str) -> str:
    """Kişinin yüzünü anlatan sözleri kalmış, giysileri çıkmış tarifi: "the son, a thin boy with black hair, wearing an orange vest and jeans." -> "the son, a thin boy with
    black hair.". Gözlük ve şapka kalır: büyükannenin gözlüğü portresinde vardı, metinden düşünce karede gözlüksüz çizildi (29 Aralık)."""
    from otonom_denetci import _BASTA, _UST, _insan

    giysi, kalan = re.compile(rf"\b(?:{_UST}|{_ALT_GIYSI}|collar|sleeves|buttons|belt)\b", re.I), re.compile(rf"\b(?:{_BASTA}|hair|beard|eyes|face|skin)\b", re.I)
    if not giysi.search(tarif) or _insan(tarif) != 1:          # köpeğin tasması giysi değildir
        return tarif
    yeni = []
    for n, x in enumerate(_ogeler(tarif)):
        if giysi.search(x) and not (n and kalan.search(x)):
            x = re.split(r"\s*\b(?:wearing|dressed in|clad in|(?:in|with)\s+(?=(?:an?|his|her)\b))\s*", x)[0] if n < 2 else ""
        if x:
            yeni.append(x)
    return ", ".join(x for x in (yeni[0], _sirala(yeni[1:]) if yeni[1:] else "") if x) + "."


def _ucunden_kimi(bas: str, ikinci: str, ucuncu: str):
    """Sözde ilk anılanın sırasını (0 kahraman, 1 ikinci, 2 üçüncü) veren işlev; üçü de anılmıyorsa None verir."""
    from otonom_denetci import _insan

    adlar = [rf"\b{re.escape(_ad(x))}\b" for x in (bas, ikinci, ucuncu)]
    if _insan(bas) == 1:
        adlar[0] = rf"{adlar[0]}|\b(?:he|she|him|her)\b(?!\s+\w)|\bs?he\b"
    return lambda x: min(((m.start(), n) for n, ad in enumerate(adlar) if (m := re.search(ad, x, re.I))), default=(0, None))[1]


def ortadaki(bas: str, ozel: str, ikinci: str, ucuncu: str) -> int | None:
    """Üç kişiden ortada duranın sırası (0 kahraman): "She sits between the son and the grandmother" -> 0. İkisinin elinden tutan ya da ikisine sarılan da
    ortadadır: "one holds the hand of the son, the other the grandmother" yazan karede ortada çocuk yürüdü (29 Aralık). Söylenmiyorsa None."""
    kim = _ucunden_kimi(bas, ikinci, ucuncu)
    for c in _cumleler(ozel):
        if not (m := re.search(r"\bbetween\s+(?:(them|the two)\b|((?:[\w'’-]+\s+){0,3}?[\w'’-]+)\s+and\s+((?:[\w'’-]+\s+){0,3}?[\w'’-]+)(?=[,.;]|$|\s))", c, re.I)):
            continue
        if m[1]:                # "the dog sits between them": aradaki, işi yapan
            return kim(re.split(r",|;|\b(?:while|as|and)\b", c[:m.start()])[-1])
        a, b = kim(m[2]), kim(c[m.start(3):])
        if None not in (a, b) and a != b:
            return 3 - a - b
    return _ikisini_tutan(bas, ozel, ikinci, ucuncu)[0]


UC_KOL = "{} has only two arms: one lies around {}, the other lies around {}."
UC_EL = "{} has only two hands: one holds the hand of {}, the other holds the hand of {}."


def ikisini_tutan(bas: str, ozel: str, ikinci: str, ucuncu: str) -> str:
    return _ikisini_tutan(bas, ozel, ikinci, ucuncu)[1]


def _ikisini_tutan(bas: str, ozel: str, ikinci: str, ucuncu: str) -> tuple[int | None, str]:
    """(tutanın sırası, cümle). Yanındaki ikisine birden sarılan ya da ikisinin elinden tutan kişinin kollarını sayan cümle, yoksa (None, ""). "One arm around each of them" yazan karede kaptanın iki kolu
    omuzlardaydı, iki eli daha kucağında duruyordu (29 Aralık)."""
    from otonom_denetci import _insan

    kim = _ucunden_kimi(bas, ikinci, ucuncu)
    adlar = ["the main character", *(re.split(r",|\b(?:is|with|has)\b", x)[0].strip().rstrip(".") for x in (ikinci, ucuncu))]
    ikili = r"(?:them(?! (?:to|away|off)\b)|both|the two|(?:(?:the|her|his)\s+)?(?:[\w'’-]+\s+){1,3}?and\s+(?:(?:the|her|his)\s+)?(?:[\w'’-]+\s+){0,2}[\w'’-]+)"
    sarilir = re.compile(rf"\b(?:one|an) arm around (?:each|both)\b|\barms\s+(?:\w+\s+)?(?:around|about)\s+{ikili}|\b{_SARILIR}\s+{ikili}", re.I)
    tutar = re.compile(rf"\b(?:hold|tak)(?:s|es|ing)\s+(?:both\s+)?(?:of\s+)?(?:their|both)\s+hands\b|\b(?:hold|tak)(?:s|es|ing)\s+(?:{ikili})\s+by the hands?\b|\b(?:a|one) hand (?:in|of) each\b", re.I)
    for c in _cumleler(ozel):
        for kalip, cumle in ((sarilir, UC_KOL), (tutar, UC_EL)):
            if not (m := kalip.search(c)) or (yapan := kim(re.split(r"\b(?:while|as)\b", c[:m.start()])[-1])) is None:
                continue
            otekiler = [n for n in range(3) if n != yapan]
            if cumle == UC_EL and not all(_insan(x) == 1 for x in (bas, ikinci, ucuncu)):        # "holds the hand of the dog" köpeğe insan eli çizdirir
                continue
            # "hugs the son and smiles": sarıldığı ikisi değildir
            if re.search(r"\band\b", m[0]) and {kim(x) for x in re.split(r"\band\b", re.sub(rf"^.*?(?:{_SARILIR}|around|about|\w+ing|\w+s)\s", "", m[0], count=1, flags=re.I))} != {*otekiler}:
                continue
            return yapan, cumle.format(adlar[yapan][:1].upper() + adlar[yapan][1:], *(adlar[n] for n in otekiler))
    return None, ""


def _uclu_iki_kol(bas: str, ozel: str, ikinci: str, ucuncu: str) -> str:
    """_iki_kol, kucaklayan gerçekten kahramansa: "The grandmother hugs the son" yazan sahnede çocuğu tutan kahramanın kolları değildir."""
    kim = _ucunden_kimi(bas, ikinci, ucuncu)
    benim = " ".join(c for c in _cumleler(ozel) if (m := re.search(rf"\b(?:{_SARILIR}|{_TASIR})", c, re.I)) and kim(re.split(r"\b(?:while|as)\b", c[:m.start()])[-1]) in (0, None))
    return next((x for x in (_iki_kol(bas, benim, y) for y in (ikinci, ucuncu)) if x), "") if benim and not KOLLAR_YAZILI.search(ozel) else ""


def iki_kisilik(bas: str, ozel: str, ikinci: str, yakin: bool, ucuncu: str = "") -> str:
    """İki ya da üç kişinin olduğu sahnenin ilk cümlesi: hepsi karede ve herkes kendi giysisinde. Giysi el değiştiriyorsa ya da biri yazılmamışsa ""."""
    from otonom_denetci import _BIRI, _insan, _yalniz_yonu, adindan_cinsi

    if ucuncu and _insan(ikinci) != 1 and _insan(ucuncu) == 1:          # adam, köpeği ve kızı: giysisiyle anılan ikinci kişi kızdır
        ikinci, ucuncu = ucuncu, ikinci
    if ikinci and not ucuncu and _insan(bas) == 1 and _insan(ikinci) == 2 and not _yalniz_yonu(bas, ozel, ikinci) and not _BIRI.search(ozel):          # hamal ve iki çırak
        return f"Three people act in this shot: the {_kisa_ad(bas)} and the {re.sub(r'^(?:two )?(?!.*(?:twins|couple|pair|duo)$)', 'two ', _kisa_ad(ikinci), flags=re.I)}."
    if not ikinci or _insan(bas) != 1 or _insan(ikinci) != 1 or _yalniz_yonu(bas, ozel, ikinci):
        return ""
    # "Two people act in this shot: ... the baby in a white onesie" kucağa ikinci bir bebek çizdirdi, cümle çıkınca aynı tohumla tek bebek kaldı (31 Aralık)
    if not ucuncu and bebek(ikinci):
        return ""
    if not ucuncu and any(map(ONSUZ.match, _cumleler(ozel))):           # el değiştiren giysi yeni sahibinindir
        bas, ozel, ikinci = cikani_yaz(bas, ozel, ikinci)
    biz, onun = _giydikleri(bas, yakin), _giydikleri(_giyerek(ikinci) if ucuncu else ikinci, yakin)
    for m in filter(None, map(GIYDIGI.match, _cumleler(ozel))):
        (biz if m["kim"].lower() == _ad(bas) else onun).insert(0, f"the {m['giysi']}")
    digeri = _giydikleri(_giyerek(ucuncu), yakin) if ucuncu and _insan(ucuncu) == 1 else []
    degisen = any(re.search(_GIYSI_DEGISIR.format(re.escape(x.split()[-1])), ozel, re.I) for x in biz + onun + digeri)
    # "The soldier stands in the doorway, his fez crushed in his hands" (Kapadokya, 257. tur): başı açık deniyor, bu cümle fesi yine başına giydiriyordu
    if not degisen:
        biz, onun, digeri = ([x for x in liste if x.split()[-1].lower() not in cikan] or liste if (cikan := [y.lower() for y in cikardigi(kim, oteki, ozel) if re.fullmatch(_BASLIK_ADI, y, re.I)]) else liste
                             for liste, kim, oteki in ((biz, bas, ikinci), (onun, ikinci, bas), (digeri, ucuncu, bas)))
    # Keşişin "wool habit"i tanınmayınca cümle bütünüyle düştü, halatı çeken üç kişiden torun hiç çizilmedi (31 Aralık): giysi yazılamıyorsa kişiler yine sayılır.
    ucu_de, giysisiz = bool(ucuncu) and _insan(ucuncu) == 1, degisen or not biz or not onun
    sayilir = giysisiz or ucu_de and not digeri
    biz, onun, digeri = _etegiyle(bas, biz), _etegiyle(ikinci, onun), _etegiyle(ucuncu, digeri)
    if giysisiz and ucuncu and not (ucu_de or canli_hayvan(ucuncu)):
        return ""
    a, b = adindan_cinsi(bas), adindan_cinsi(ikinci)

    def adi(tarif: str) -> str:
        ad = _kisa_ad(tarif)
        if ad[:1].isupper() and (yan := _yan_adi(tarif)).endswith(f" {ad}"):
            return yan
        return ad if re.match(r"(?:his|her|their|its|my)\s", ad, re.I) else f"the {ad}"        # "the his mother" değil

    if ucuncu:
        sira = [(bas, biz), (ikinci, onun), (ucuncu, digeri)]
        # Model kişileri sayıldıkları sırayla soldan sağa dizdi: "between the son and the grandmother" oturan kaptan en solda, ortada çocuk vardı (29 Aralık)
        if ucu_de and (orta := ortadaki(bas, ozel, ikinci, ucuncu)) is not None:
            sira.insert(1, sira.pop(orta))
        uclu = [f"{adi(x)}{'' if sayilir else f'{_basi(x)} in {_sirala(y)}'}" for x, y in sira if y or sayilir]
        # "the ferry captain with short curly red hair" kadını söylemiyor: iki denemenin birinde kaptan erkek yüzlü çizildi (29 Aralık)
        cins = [adindan_cinsi(x) for x, _ in ((bas, biz), (ikinci, onun), (ucuncu, digeri))[:3 if ucu_de else 2]]
        coklari = {"woman": "women", "man": "men"}
        adet = [f"{('', 'one', 'two', 'three')[cins.count(c)]} {c if cins.count(c) == 1 else coklari.get(c, c + 's')}" for c in dict.fromkeys(cins)]
        kac = "Three people" if ucu_de else "Two people"
        kimler = f"{kac}, {_sirala(adet)}," if all(cins) and len(adet) > 1 else adet[0].capitalize() if all(cins) else kac
        if sayilir:
            return "" if not all(cins) else UC_KISI_SAY.format(kimler, *uclu) if ucu_de else f"{kimler} and one real living {yavru_adi(ucuncu)} act in this shot."
        return UC_KISILIK.format(kimler, *uclu) if ucu_de else IKI_KISI_VE_HAYVAN.format(kimler, yavru_adi(ucuncu), *uclu) if canli_hayvan(ucuncu) else ""
    # "A nurse of thirty": cinsi yazılmayan kişi de ötekinin giysisini giymesin
    kim = "Two people" if not a or not b else f"Two {'women' if a == 'woman' else 'men' if a == 'man' else a + 's'}" if a == b else f"A {a} and a {b}"
    if sayilir:
        return f"{kim} act in this shot: {adi(bas)} and {adi(ikinci)}." if a and b else ""
    onlarin = {(True, True): "his", (False, False): "her"}.get((a in ("man", "boy"), b in ("man", "boy")), "their") if a and b else "their"
    return IKI_KISILIK.format(kim, onlarin, adi(bas), _basi(bas), _sirala(biz), adi(ikinci), _basi(ikinci), _sirala(onun))


def yatanin_yaninda(bas: str, ozel: str, ikinci: str) -> tuple[str, str]:
    """Yan karakterin yerde yattığı geniş sahnenin ilk olayı ve kahramanın duruşu. Olay metnin sonunda kalınca "The rival lies on the slick track"
    yazıldığı hâlde bir rakip koşarken biri yatarken çizildi; başa alınıp kahraman da yazılınca iki tohumda da bir kişi yattı (31 Aralık, film 29)."""
    from otonom_denetci import _baskasi, _insan, adindan_cinsi

    a, b = adindan_cinsi(bas), adindan_cinsi(ikinci) if ikinci else ""
    olay = yatan_olay(ikinci[:1].upper() + ikinci[1:], ozel) if a and b and _insan(bas) == 1 and _insan(ikinci) == 1 else ""
    # "He kneels beside him": aynı cinsten iki kişide "he" kahramandır ve ayakta değildir
    hepsi = " ".join(olaylar(ozel))
    if not olay or re.search(r"\b(?:wheelchair|crutch\w*|legless|bedridden|baby|infant|toddler)\b", bas, re.I) or not ikincinin_isi(bas, ozel, ikinci) or _baskasi(bas, hepsi, ikinci, yer=False) or re.search(
            rf"\b(?:hero|protagonist|main character|alone|one another|each other)\b|\b(?:beside|over|above|near|by|at|to|towards?|behind|past|with|for|around) (?:him|her)\b|"
            rf"(?<!^)\b(?:{'|'.join(map(re.escape, adlari(ikinci)))})\b", re.sub(r"^the\s+", "", hepsi, flags=re.I), re.I):
        return olay, ""
    return olay, f"The {_kisa_ad(bas)}{_basi(bas)} is on {'his' if a in ('man', 'boy') else 'her'} feet beside {'him' if b in ('man', 'boy') else 'her'}."


def once_kahraman(bas: str, ozel: str, ikinci: str) -> tuple[str, str, str]:
    """"He stops and looks back over his shoulder. The rival lies on the slick track.": kahramanın işi önce yazılınca yan karakter yine iki kez çizildi
    (31 Aralık, film 29). Dönen: (yatan olay, kahramanın cümlesi, onun ardına yazılacak hâli); ikisi bu sırayla başa alınınca tek kişi yattı."""
    from otonom_denetci import _insan, adindan_cinsi

    isler, kisi = olaylar(ozel), ikinci[:1].upper() + ikinci[1:]
    if len(isler) < 2 or not (a := adindan_cinsi(bas)) or not adindan_cinsi(ikinci) or _insan(bas) != 1 or _insan(ikinci) != 1 or not yatan_olay(kisi, isler[1]):
        return "", "", ""
    ozne = re.match(rf"(?:{'he' if a in ('man', 'boy') else 'she'}|the\s+{re.escape(_kisa_ad(bas))})\s+(?=[a-z])(?!(?:and|with|in|of|who)\b)", isler[0], re.I)
    # "He carries the grandmother to the bed": taşınan kişi hem kucakta hem yatakta çizilir, sırayı değiştirmek düzeltmez
    adi = rf"(?:the\s+|his\s+|her\s+)?(?:{'|'.join(map(re.escape, adlari(ikinci)))})\b"
    if not ozne or not re.match(adi, isler[1], re.I) or re.search(rf"\b{adi}", re.sub(rf"\b(?:past|beside|towards?|at|over|to|behind|around|near|from|for)\s+{adi}", "", isler[0], flags=re.I), re.I):
        return "", "", ""
    return isler[1], isler[0], f"The {_kisa_ad(bas)}{_basi(bas)} {isler[0][ozne.end():]}"


def kahramani_adiyla(bas: str, ozel: str, ikinci: str) -> str:
    """İki kadın ya da iki erkek birlikteyken "She kneels in front of the grandmother" -> "The ferry captain kneels ...". İkincinin tarifinden hemen sonra gelen
    "She" büyükanne sanıldı: kaptan ayakta kaldı, büyükanne diz çöktü (29 Aralık). İkincinin özne olduğu cümleden sonraki zamir kime ait belli değildir, kalır."""
    from otonom_denetci import _insan, adindan_cinsi

    ilk = re.match(r"(?:\w+ly\s+)?(s?he)\b", ozel, re.I)         # "A young doctor": kadın mı erkek mi, sahnedeki zamir söyler
    a, b, erkek = adindan_cinsi(bas) or (ilk and ("man" if ilk[1].lower() == "he" else "woman")), adindan_cinsi(ikinci) if ikinci else "", ("man", "boy")
    ad, onun = _kisa_ad(bas), _kisa_ad(ikinci) if ikinci else ""
    if not a or not b or (a in erkek) != (b in erkek) or _insan(bas) != 1 or _insan(ikinci) != 1 or ad.lower() == onun.lower() or not re.match(r"(?:an?|the)\s", bas, re.I):
        return ozel
    o, yeni = "he" if a in erkek else "she", _cumleler(ozel)
    for i, c in enumerate(yeni):
        if re.match(rf"(?:\w+ly,?\s+|then,?\s+|now,?\s+)?(?:the\s+)?(?:[\w-]+\s+){{0,2}}?{re.escape(onun)}\b", c, re.I):
            break
        yeni[i] = re.sub(rf"^((?:\w+ly|then|now),?\s+)?{o}\b(?=\s)", lambda m: f"{m[1]}the {ad}" if m[1] else f"The {ad}", c, count=1, flags=re.I)
    return " ".join(yeni)


# _YARATIKLAR'ın doğada yaşayanları
def canli_hayvan(tarif: str) -> bool:
    """Tür bedeni cümlesi olmayan hayvan da (fil, maymun, yarasa, yunus) hayvandır: yanda fil olunca "Two people and one real living elephant" yazılmıyor, kişi sayısı hiç sorulmuyordu (1 Ocak)."""
    if _ad(tarif) in ("swallow", "kite", "jay", "lark"):
        tarif = turunu_yaz(tarif)
    return bool(gercek_beden(tarif) or _ad(tarif) in _GERCEK_YARATIK and not _yapma(tarif) and not re.search(r"\b(?:humanoid|anthropomorphic|robot\w*|mechanical|clockwork|toy|statue|plush|stuffed|half[- ]human)\b", tarif, re.I))


_GERCEK_YARATIK = _YARATIKLAR - set("dragon unicorn griffin gryphon phoenix pegasus golem yeti robot android droid automaton snowman scarecrow dinosaur".split()) | {
    # "the pup, a small dark pup" (kurt ve yavrusu, 1 Ocak): türü yazmayan yavru da hayvandır
    "calf", "pup", "cub", "joey", "hatchling", "fledgling", "nestling", "eaglet", "owlet"}


def _ortusuz(metin: str) -> str:
    return metin.replace(", covered in ;", ";").replace(", covered in ,", ",")


_YAVRU_SOZU = r"(?:calf|pup|cub|kit|kid|chick|joey|hatchling|fledgling|nestling|foal|baby|fawn|infant)"
_TUR_DEGIL = re.compile(r"(?:the|an?|his|her|small|little|tiny|young|old|new|newborn|baby|infant|orphan(?:ed)?|lost|wet|sleepy|white|black|gray|grey|brown|golden|red|orange|yellow|cream|silver|spotted|striped|fluffy|downy|furry|wounded|injured|stranded|"
                        r"trapped|scared|frightened|playful|curious|wild|tame|chubby|plump|fat|thin|weak|hungry|month-old|week-old|day-old|old|dark|pale|light|chestnut|bay|speckled|dappled)", re.I)


def yavru_adi(tarif: str) -> str:
    """"the hippo calf, a baby hippopotamus with pink ears" (nehir deltası, 267. tur): "one real living calf" inek buzağısı çizdirir, "seal pup"un "pup"ı köpek yavrusudur. Yavru türüyle anılır: "hippo calf"."""
    ad = _ad(tarif)
    if not re.fullmatch(_YAVRU_SOZU, ad, re.I):
        return ad
    bas = re.split(r"\s(?:with|wearing|in|whose|that|who)\s", tarif)[0]
    for m in re.finditer(rf"\b([a-z]{{3,}})\s+{ad}\b", bas, re.I):
        if not _TUR_DEGIL.fullmatch(m[1]):
            return f"{m[1].lower()} {ad}"
    m = re.search(r"\b(?:baby|newborn|infant|young)\s+(?:([a-z]{3,})\s+)??([a-z]{4,})(?=\s*(?:$|[,.]))", bas, re.I)
    return f"baby {m[2].lower()}" if m and not re.fullmatch(_YAVRU_SOZU, m[2], re.I) and not _TUR_DEGIL.fullmatch(m[2]) else ad


def _ikinci_hayvan(ikinci: str, son: str) -> dict[str, str]:
    """İkinci karakter gerçek bir hayvansa türü ve örtüsü ({"ad": "owl", "ortu": "feathers"}), değilse {}."""
    if not ikinci or cogul(ikinci):
        return {}
    if not (m := re.match(r"A real living ([^,]+?)(?: photographed in nature)?, a true .+? covered in ([^.]+)", gercek_beden(ikinci, son))):
        # Domuz yavrusu, maymun, fil, yılan: örtüsü ölçülmedi, yazılmaz; ama onlardan da insan yüzü, saçı ve giysisi istenmez (31 Aralık, metin provası)
        obek = re.split(r"\s(?:with|wearing|in|whose|that|who)\s", ikinci)[0].lower()
        gercek = not (CIZIM.search(son) or MAKINELER.search(obek) or _yapma(ikinci) or re.search(r"\b(?:human|humanoid|half)\b", obek))
        return {"ad": yavru_adi(ikinci), "ortu": ""} if gercek and _ad(ikinci) in _GERCEK_YARATIK else {}
    ad, ortu = m.groups()
    turu = _ad(ikinci.split(",", 1)[-1].strip())        # "the chick, a tiny newly hatched penguin": tür yazılmazsa civciv çizilir
    return {"ad": f"{turu} {ad}" if ad in YAVRU and turu in _HAYVAN_ADI and turu not in YAVRU and turu != ad else ad, "ortu": ortu}


def makine_mi(tarif: str) -> bool:
    """Yan karakter tek bir robot, oyuncak ya da yapma bir hayvan mı. "the monkey, a toy monkey" adıyla değil, ne olduğuyla tanınır."""
    from otonom_denetci import _insan

    ne = re.match(r"the\s[^,]+,\s+(an?\s[^,.]*?)(?=\s(?:with|wearing|in|on|made)\b|[,.]|$)", tarif or "")
    return bool(tarif) and not cogul(tarif) and any(_makine(ANATOMI, x) != ANATOMI for x in (tarif, *([f"{ne[1]}."] if ne and not _insan(tarif) else [])))


def insan_ve_hayvan(bas: str, hayvan: dict[str, str], ikinci: str = "") -> str:
    """Bir insanla bir hayvanın ya da robotun sahnesinin ilk cümlesi; insan tek kişi değilse ya da cinsi yazılmamışsa ""."""
    from otonom_denetci import _cinsi, _insan

    if _insan(bas) != 1 or not _cinsi(bas) or not (hayvan or makine_mi(ikinci)):
        return ""
    return INSAN_VE_HAYVAN.format(_cinsi(bas), hayvan["ad"]) if hayvan else INSAN_VE_MAKINE.format(_cinsi(bas), re.sub(r"^(?:an?|the)\s+", "", _ad_obegi(ikinci), flags=re.I))


def _sirala(x: list[str]) -> str:
    return " and ".join(filter(None, (", ".join(x[:-1]), x[-1])))


# "He sits behind the steering wheel inside the truck" geniş çekimde adamı kamyonun tamponuna oturttu, "turns the steering wheel" elinde direksiyonla yolda yürüttü,
# "drives the old truck" kapının önünde bıraktı. Yan camdan göründüğü ve kapının bacakları örttüğü yazılınca iki yazımda da koltuğundaydı (29 Aralık).
_KAPALI_ARAC = r"(?:car|truck|van|bus|taxi|cab(?!\s+of\b)|lorry|pickup|ambulance|minibus|limousine|minivan)"
_KAPALI_ADI = rf"(?:the|an?|his|her)\s+(?:(?!(?:and|of|in|on|to|with|past|over|up|down|into|toy|model|open|cable|side)\b)[\w-]+,?\s+){{0,4}}?{_KAPALI_ARAC}\b(?!\s+(?:keys?|doors?|wheels?|windows?|engine|horn|seat|radio)\b|['’]s\b)"
_CAMDAN = "seen through the open side window"
_SOFOR = (
    re.compile(rf"(?:sits|is\s+sitting|slumps|waits|sleeps|relaxes|leans\s+back)\s+(?:\w+ly\s+|alone\s+|back\s+)?(?:behind\s+the\s+(?:steering\s+)?wheel|at\s+the\s+wheel|in\s+the\s+(?:driver['’]?s?|front|passenger['’]?s?|back)\s+seat)"
               rf"(?:\s+(?:inside|in|of)\s+(?P<a>{_KAPALI_ADI}))?", re.I),
    re.compile(rf"(?:drives|is\s+driving|steers)\s+(?P<a>{_KAPALI_ADI})", re.I),
    re.compile(r"(?:turns|grips|holds|spins|clutches|squeezes|jerks|taps|hits|yanks|twists|clings\s+to)\s+(?:on\s+)?the\s+(?:[\w-]+\s+)?steering\s+wheel\b", re.I))


def sofor_yaz(bas: str, ozel: str) -> tuple[str, str]:
    """(kahramanı aracın içine koyan sahne metni, aracın türü); kahraman bu sahnede kapalı bir aracın içinde değilse (ozel, "")."""
    from otonom_denetci import _insan
    if COGUL.match(bas) or _insan(bas) != 1 or re.search(r"\b(?:convertible|cabriolet|open-top\w*|roofless|seen from inside|toy)\b", f"{bas} {ozel}", re.I):
        return ozel, ""
    for i, kalip in enumerate(_SOFOR):
        for c in olaylar(ozel):
            if not (m := _ozne_isi(bas, f"(?P<is>{kalip.pattern})", c)):
                continue
            arac = m.groupdict().get("a") or (x[0] if (x := re.search(_KAPALI_ADI, " ".join([ozel, *_cumleler(bas)[1:]]), re.I)) else "")
            if not arac:        # "A taxi driver ... grips the steering wheel"
                is_araci = re.search(rf"\b({_KAPALI_ARAC})\s+driver\b", _cumleler(bas)[0], re.I)
                if not is_araci and "steering wheel" not in m[0].lower():
                    return ozel, ""         # çömlekçinin çarkı, geminin dümeni
                arac = f"the {is_araci[1] if is_araci else 'car'}"
            arac = re.sub(r"^(?:an?|the)\b", "the", arac, flags=re.I)
            yeni = (f"{m['is']}{'' if m.groupdict().get('a') else f' inside {arac}'}, {_CAMDAN}," if i == 0 else f"sits in the driver's seat inside {arac}, {_CAMDAN}, and " + ("drives it" if i == 1 else m["is"]))
            yeni_olay = c[:m.start("is")] + yeni + c[m.end("is"):]
            return (ozel.replace(c, re.sub(r",(?=[.,;]|$)", "", yeni_olay), 1), arac.split()[-1].lower()) if c in ozel else (ozel, "")
    return ozel, ""


# "He climbs into the yellow taxi": adam taksinin yanından yürüyüp geçti, "sits sideways on the front seat" onu çamurluğa oturttu. Koltukta oturduğu yazılıp
# sofor_yaz'ın yan cam sözü ve kapı kadrajı eklenince iki tohumda da kapısı açık taksinin içindeydi (29 Aralık).
_BINIS = re.compile(rf"(?:climbs|gets|hops|jumps|slides|slips|steps|scrambles)\s+(?:(?:back|up)\s+)?(?:into|inside|in)\s+(?:the\s+cab\s+of\s+)?(?P<a>{_KAPALI_ADI})"
                    r"(?=[,.;!?]|\s+(?:with|as|while|at|beside|outside)\b|$)", re.I)


def araca_biner(bas: str, ozel: str, boydan: bool) -> str:
    """Kapalı araca binen kahramanı kapısı açık aracın koltuğuna oturtur; hayvan, kalabalık ve başkası olduğu gibi kalır. boydan: ayakları da görünen çekim."""
    from otonom_denetci import _insan
    if COGUL.match(bas) or _insan(bas) != 1 or "toy" in f"{bas} {ozel}".lower():
        return ozel
    for c in olaylar(ozel):
        if c in ozel and (m := _ozne_isi(bas, f"(?P<is>{_BINIS.pattern})", c)):
            koltuk = "driver's" if re.search(r"\bdrivers?\b", _cumleler(bas)[0], re.I) else "front"
            kisi = {"he": "him", "she": "her"}.get(x[0].lower() if (x := re.search(r"\bs?he\b", ozel, re.I)) else "", "the seat")
            yeni = f"sits in the {koltuk} seat of {m['a']}, the door beside {kisi} wide open{', one foot on the ground' if boydan else ''}"
            return ozel.replace(c, c[:m.start("is")] + yeni + c[m.end("is"):], 1)
    return ozel


def aractaki(bas: str, ozel: str, no: int | None, yakin: bool) -> tuple[str, str]:
    """(çizilen sahne metni, bacakları örten kapının aracı ya da ""). Denetçi de bu metni sorar: "He climbs into the yellow taxi" sorulunca koltuğunda oturan
    doğru kare 0,30 alıp eleniyordu, çizilen cümleyle 0,95; taksinin yanından yürüyen altı yanlış kare 0,00-0,09."""
    if no == AYRINTI:
        return ozel, ""
    boydan = not yakin and no in (None, *range(TAM_BOY, len(KADRAJLAR)))
    ozel = araca_biner(bas, ozel, boydan)
    if not boydan or re.search(rf"\b{_KABIN}", next(iter(_cumleler(bas)[1:]), ""), re.I):      # kabinin içinde geçen filmde ana kare zaten içeridedir
        return ozel, ""
    return sofor_yaz(bas, ozel)


# "The open cockpit of a small red biplane high above green fields": pilot dev gibi, uçağın dışında, pervanenin yanında oturdu; "a hot air balloon basket": çocuk sepetin
# önünde, dışarıdaydı; "the cab of an old truck": adam kamyonun önünde yolda durdu. Ana kareye içeride olduğu yazılınca üçü de içerideydi, sahneler öyle kopyaladı (29 Aralık).
_KABIN = rf"(?:(?:driver['’]?s\s+)?cab(?:in)?|front\s+seat|driver['’]?s\s+seat|inside|interior)\s+of\s+(?:the|an?|his|her)\s+(?:(?!(?:and|of|in|on|at|toy|model)\b)[\w-]+,?\s+){{0,4}}?{_KAPALI_ARAC}\b"
ARACTA = (
    (re.compile(r"^(?:(?:the|an?)\s+)?(?:[\w-]+,?\s+){0,3}?open\s+cockpit\b", re.I),
     "The character sits inside the open cockpit of the plane, only the head, the shoulders and the arms above its edge."),
    # Yolcu uçağında ve uzay gemisinde pilot kokpitin ortasında ayakta duruyordu; bununla koltuğunda oturdu
    (re.compile(r"^(?:(?:the|an?)\s+)?(?:[\w-]+,?\s+){0,3}?cockpit\s+of\b", re.I), "The character sits in the pilot's seat inside the cockpit, the control panel in front of the chest."),
    (re.compile(r"^(?:(?:the|an?)\s+)?(?:[\w-]+,?\s+){0,4}?(?:balloon(?:['’]s)?\s+basket|basket\s+of\s+(?:the|an?)\s+(?:[\w-]+,?\s+){0,4}?balloon)\b", re.I),
     "The character stands inside the basket, its wicker edge at waist height in front of the body, the legs hidden inside."),
    (re.compile(rf"^(?:(?:the|an?)\s+)?(?:[\w-]+,?\s+){{0,3}}?{_KABIN}", re.I),
     "The character sits in the driver's seat inside the {}, seen from the passenger side, the steering wheel in front of the chest."),
)


def aracta(bas: str, ozel: list[str] | None = None) -> str:
    """Filmin yeri bir uçağın açık kokpiti, balon sepeti ya da kamyon kabiniyse kahramanı içine koyan ana kare cümlesi, değilse ""."""
    from otonom_denetci import _insan
    yer = next(iter(_cumleler(bas)[1:]), "")
    cumle = next((c for kalip, c in ARACTA if kalip.search(yer)), "")
    if not cumle or COGUL.match(bas) or _insan(bas) != 1:
        return ""
    # Arka koltuktaki çocuk şoför koltuğuna oturtulmaz
    if "pilot's seat" in cumle and not re.search(r"\b(?:\w*pilot|captain|aviator|astronaut|cosmonaut|navigator|commander)\b", _cumleler(bas)[0], re.I):
        return ""
    surucu = "steering wheel" not in cumle or re.search(r"\b(?:drivers?|chauffeur|trucker|courier)\b", _cumleler(bas)[0], re.I) or any(kalip.search(c) for s in ozel or [] for c in olaylar(s) for kalip in _SOFOR[1:])
    arac = m[0].lower() if (m := re.search(_KAPALI_ARAC, yer, re.I)) else ""
    return cumle.format("cab" if arac in ("truck", "lorry", "pickup", "van") else arac) if surucu else ""


# "Every limb clearly visible and separate in mid-motion" insan içindir: kediye beşinci bacak (ikinci bir ön pati) ve ikinci kuyruk çizdirdi, bir denemede onu insan gibi
# ayağa kaldırdı. Bu cümleyle aynı tohumlarda dört bacaklı ve tek kuyrukluydu (29 Aralık).
DORT_AYAK_KADRAJ = "Full-body frame: the whole animal from the nose to the tail is in the frame, its body longer than it is tall, every leg clearly visible and separate."
_SAHLANAN = re.compile(r"\b(?:hind\s+(?:legs?|feet|paws)|upright|rears?(?:\s+up)?|on\s+two\s+legs)\b", re.I)


# Kedi kahramanın yanına diz çöken adam: kadraj cümlesi kareyi kediyle doldurttuğu için kedi adam kadar, kaplan gibi çizildi; boyunu söylemek de adamın portresini
# büyütmek de değiştirmedi. "Two-shot" kadrajıyla iki tohumda da ev kedisi boyuna indi (29 Aralık, Tama). Serçe de doğru boya indi, ama eski yerine ikinci bir serçe
# çizildi (iki tohum, boy cümlesi olmadan da): avuca sığan hayvanda kural yok.
KUCUK_IKILI = "Medium two-shot: the whole small {} and the upper body of the {} fit in the frame together."
KUCUK_IKILI_TAM = "Full two-shot: the small {} and the whole figure of the {} fit in the frame together, every limb clearly visible and separate."
_AVUCLUK = 13        # cm
_YANINDA_BOYU = ((22, "no bigger than the two hands"), (45, "only as tall as the {}"))


def kucuk_ikili(bas: str, ozel: str, ikinci: str, yakin: bool) -> tuple[str, str]:
    """Avuçtan büyük, en çok kedi boyunda hayvan kahraman bir insanla aynı sahnedeyse (kadraj, boy cümlesi), değilse ("", "")."""
    from otonom_denetci import _BOYU_BASKA, _boyu, _insan
    boy = _boyu(bas) if ikinci and _insan(ikinci) == 1 and gercek_beden(bas) and not COGUL.match(bas) and not _BOYU_BASKA.search(_ad_obegi(bas)) and not minik_olcek(bas) else 0
    if not _AVUCLUK < boy <= _YANINDA_BOYU[-1][0]:
        return "", ""
    ad, kisi = _ad(bas), re.sub(r"^(?:the|an?)\s+", "", ikinci.split(",")[0].strip(), flags=re.I)        # "the railway man, a man in his fifties ..."
    kisi = kisi if len(kisi.split()) <= 3 else _ad(ikinci)
    olcu = next(x[1] for x in _YANINDA_BOYU if boy <= x[0])
    return (KUCUK_IKILI if yakin else KUCUK_IKILI_TAM).format(ad, kisi), f"The {ad} is small: it is {olcu.format('forearm' if yakin else 'shin')} of the {kisi}."


def _esya_cumlesi(nesne: str) -> str:
    """Ana nesnenin düz tarifi: "the watch, a round silver pocket watch." -> "The watch is a round silver pocket watch." """
    ad, _, tarif = nesne.strip().partition(",")
    ad, tarif = ad[:1].upper() + ad[1:], tarif.strip()
    return f"{ad} is {tarif}" if re.match(r"(?:an?|one)\s(?!pair\b)", tarif, re.I) and not re.search(r"[^s]s$", ad) else nesne[:1].upper() + nesne[1:]


EL_AYRINTISI = "Detail close-up from very near: only the hands and forearms are in the frame, the head and the body stay outside it. They belong to"


_ELDE_BAS = r"(?:an?\s+|his\s+|her\s+)?(?:(?!(?:and|with|in|wearing)\b)[\w-]+\s+){0,3}(?:hat|cap|beanie|beret|helmet|hood|headscarf|turban|headlamp|crown|tiara|goggles|mask|veil|bandana|headband|earrings?)\b"
_BASTA_TAKILI = re.compile(rf"\bwearing\s+{_ELDE_BAS}\s*(?:,\s+and|,|and)\s+(?=\w)|(?:\s+(?:with|in|under)|,?\s+and|,)\s+{_ELDE_BAS}(?=\s*(?:[,.]|(?:and|with|wearing)\b))", re.I)


def _yalniz_eli(bas: str, ozel: str) -> bool:
    """Ayrıntı çekimindeki el kahramanın mı? Ötekinin eli ("the baby's hand", kadın kahramanda "his hands") ve iki kişinin elleri sayılmaz."""
    from otonom_denetci import _insan, adindan_cinsi

    if _insan(bas) != 1 or not re.search(r"\bhands?\b", ozel, re.I):
        return False
    oteki = {"man": "her", "boy": "her", "woman": "his", "girl": "his"}.get(adindan_cinsi(bas), "")
    return not any(x[1].lower() in ("their", oteki) or x[1][-2:].lower() in ("'s", "’s") and x[1][:-2].lower() not in _ad(bas).lower().split()
                   for x in re.finditer(r"\b(their|his|her|[\w-]+['’]s)\s+(?:[\w-]+\s+){0,2}hands?\b", ozel, re.I))


def gercek_sozu(bas: str, ozel: str, son: str, ikinci: str = "", ucuncu: str = "", nesne: str = "") -> str:
    """Gerçek fotoğraf modeline (otonom_gercek) giden düz tarif. Kadrajda görünmeyen giysi, zemin ve çıkarılan şapka klein'in metninde de yazılmaz: beline
    kadar suda duran balıkçının tarifindeki "brown leather boots" suyun üstüne bir bot, "brick warehouse on the right" ufka bir depo çizdirdi (29 Aralık)."""
    import otonom_gercek

    ozel = tek_olcek(ozel, bas)
    nesne = onarilmis(nesne, ozel)
    no, yakin = _kadraj_no(ozel, bas), "outside the frame" in kadraj(ozel, bas)
    if no != AYRINTI:
        bas, ozel, ikinci = cikani_yaz(bas, ozel, ikinci)
    ortak = _cumleler(bas)
    dunya, kendi = _dunya(ortak), [c for c in ortak if c not in _dunya(ortak)]
    if no == AYRINTI:               # kişi yalnız eli, kolu görünüyorsa anılır
        # "An old man ..., bald with a white mustache" çaydanlığı döken elin karesinin köşesine şapkalı bir baş çizdirdi (31 Aralık, bebek provası)
        kendi = [y for y in map(otonom_gercek.yuzsuz, filter(None, map(_ustu, kendi))) if y] if KISININ.search(ozel) else []
        if kendi and _yalniz_eli(bas, ozel):
            kendi = [_BASTA_TAKILI.sub(lambda m: "wearing " if m[0].lower().startswith("wearing") else "", x) for x in kendi]
            kendi[0] = f"{EL_AYRINTISI} {kendi[0][:1].lower()}{kendi[0][1:]}"
    elif yakin:
        eylem = _cumleler(ozel)
        ozel = belden_yukari(eylem)
        if not bacagi_gorunur(bas, " ".join(eylem)):
            kendi = [y for y in map(_ustu, kendi) if y] or kendi
        dunya, ikinci, ucuncu = [y for y in map(_ustu_dunya, dunya) if y], _ustu(ikinci) or ikinci, _ustu(ucuncu) or ucuncu
    elif GIZLI_ALT.search(ozel) or aractaki(bas, ozel, no, yakin)[1]:
        kendi = [y for y in map(_ustu, kendi) if y] or kendi
    # "a snowstorm outside the window on the left": pencere kadrajda yokken kar odanın içine, adamın yüzünün önüne yağdı (31 Aralık, bebek provası)
    if yakin or no == AYRINTI:
        dunya = [y for y in map(otonom_gercek.camin_ici, dunya) if y]
    # Tarifi yazılmayınca kadının elindeki cep saati kaşığa ve telefona benzer bir levhaya döndü (31 Aralık, saatçi provası)
    if nesne and _gecer(nesne, ozel):
        ilk = next((c for c in _cumleler(ozel) if _gecer(nesne, c)), "")
        ozel = ozel.replace(ilk, f"{ilk} {_esya_cumlesi(nesne)}", 1) if ilk else ozel
    return tabela_resmi(otonom_gercek.sahne_metni(" ".join(kendi + dunya), ozel, son, ikinci, ucuncu))


HAYVAN_PAYI = 0.15          # elin kırpığının bu kadarını doldurmayan hayvan metinde anılmaz: kuyruğunun ucu görünen köpeğin yüzü kızın eteğine çizildi (31 Aralık)


def hayvansiz(ozel: str, hayvanlar: list[str]) -> str:
    """Olaydan hayvanı anlatan parçalar çıkar. İki avcı provasında (31 Aralık) tüfeği tutan elin kırpığı "The fox darts between the shadows" da diyen
    metinle çizildi, üç denemenin üçünde de tüfeklerin arkasına ikinci bir tilki geldi."""
    def onlu(x: str) -> bool:
        return any(_gecer(y, x) for y in hayvanlar)

    kalan, onda = [], False
    for c in _cumleler(ozel):
        if onda and re.match(r"(?:It|Its)\b", c):
            continue
        onda = onlu(c)
        if not onda:
            kalan.append(c)
            continue
        ilk, *parca = re.split(r"(,\s+|\s+(?=(?:while|as)\s)|\s+and\s+(?=[a-z]+s\s))", c.rstrip(".!? "))
        parca = [(bag, x) for bag, x in zip(parca[::2], parca[1::2]) if not onlu(x)]
        if onlu(ilk):               # "He kneels beside the dog and ties the knot": elin işi kalır
            ozne = re.match(r"(?:He|She)\b(?!\s+and\b)", ilk)
            if not parca or not (re.match(r"(?:As|While|When)\b", ilk) or ozne and re.match(r"(?!(?:his|its|this)\b)[a-z]+(?:s|ing)\s", parca[0][1])):
                continue
            ilk = parca.pop(0)[1]
            ilk = f"{ozne[0]} {'is ' if re.match(r'[a-z]+ing ', ilk) else ''}{ilk}" if ozne else ilk[:1].upper() + ilk[1:]
        kalan.append(f"{ilk}{''.join(bag + x for bag, x in parca)}.")
    return " ".join(kalan)


# "the coat, a small red wool child's coat with one missing button": düğmesi dikilip "the finished red coat" diye kaldırılan mont final karesinde yine eksik düğmeliydi,
# "the mended fishing net" ortası delik çizildi (1 Ocak, d2 ve 200. prova). Eşyanın fotoğrafı ilk hâlidir; onarıldığını söyleyen sahnede hasarı tarifinden düşer, bütün olduğu yazılır.
_ONARIK = r"(?:mended|repaired|fixed|restored|finished|completed|healed|patched(?:-up)?|rebuilt|reassembled|renewed)"
_HASARLI = r"(?:missing|broken|cracked|torn|ripped|chipped|shattered|split|snapped|bent|frayed|loose|lost|detached|dented|half-(?:knitted|finished|built|carved|painted|sewn|woven|made)|unfinished|incomplete|unglazed|unpainted|wet)"
_HASAR_EKI = re.compile(rf",?\s+with\s+(?:(?:an?|one|two|its|some|several)\s+)?(?:(?:single|small|thin|long|deep|large|jagged|big|fine|tiny|visible|slightly|badly|partly|heavily|deeply)\s+)*(?:{_HASARLI}(?:\s+[\w-]+){{1,2}}|(?:hole|tear|crack|rip|gash|chip|split)s?\b[^,.;]*|"
                        rf"one\s+(?:ear|eye|arm|leg|wing|wheel|sleeve|handle))(?=[,.;]|\s+and\b|$)|,\s+{_HASARLI}\s+(?:in|at|on|along|down|near|across|right)\b[^,.;]*|(?<=\s)(?:(?:slightly|badly|partly|a\s+little|a\s+bit|heavily|deeply)\s+)?(?:{_HASARLI},?\s+)(?=[a-z])|"
                        rf"\s+without\s+(?:its\s+|any\s+)?(?:strings|wheels?|a\s+handle|a\s+lid|legs|paint|glaze|sleeves|buttons|sails?|wings|ears|eyes)\b", re.I)


def onarilmis(tarif: str, ozel: str) -> str:
    """Ana eşyanın bu sahnedeki tarifi: sahne onarılmış anlatıyorsa hasarı düşmüş, "now mended, whole and complete" eklenmiş, değilse olduğu gibi."""
    ad, _, geri = tarif.partition(",")
    son_soz = re.escape(ad.strip().split()[-1]) if ad.strip() else ""
    calinan = re.fullmatch(r"violin|cello|viola|fiddle|guitar|lute|banjo|ukulele|saz|oud|flute|trumpet|accordion|harp|piano", son_soz, re.I) and re.search(
        rf"\b(?:plays?|strums?|tunes?)\b[^.]*\b{son_soz}\b|\bdraws\s+the\s+bow\b|\bplays\s+(?:on|faster|softly|"
        rf"louder)\b|\blays\s+the\s+bow\s+on\b|\btightens\s+the\s+last\s+string\b", ozel, re.I)          # "an unfinished violin without strings": son sahnede çalınıyorsa telleri takılıdır (uydurma film, 1 Ocak)
    # "a wooden king puppet with a missing arm ... The puppet lifts his new arm" (Praglı kuklacı, 1 Ocak)
    eksigi = re.search(r"\b(?:missing|broken|lost|torn(?:-off)?|cracked|snapped)\s+([a-z]{3,})\b", geri, re.I)
    takildi = eksigi and re.search(rf"\b(?:his|her|its|the)\s+new\s+{eksigi[1]}\b(?!\s+(?:lies|waits|is\s+(?:still|not))\b)", ozel, re.I)
    if not son_soz or not geri or not _HASAR_EKI.search(f",{geri}") or not calinan and not takildi and not re.search(
            rf"(?<![\w-]){_ONARIK}\s+(?:[\w-]+\s+){{0,3}}?{son_soz}\b|\b(?:whole|complete|intact)\s+again\b|\bgood\s+as\s+new\b|"
            rf"\b{son_soz}\s+(?:is|looks|hangs|stands|lies)\s+(?:(?:now|finally|already|once\s+more)\s+)?(?:whole|complete|{_ONARIK})\b", ozel, re.I):
        return tarif
    geri = " " + geri.strip()
    geri = _HASAR_EKI.sub(lambda m: " with" if re.match(r",?\s+with\b", m[0]) and re.match(r"\s+and\s", geri[m.end():]) else "", geri)
    geri = re.sub(r"\bwith\s+and\s", "with ", geri).strip().rstrip(" .,")
    ad = re.sub(rf"(?<=\w)\s+{_HASARLI}(?=\s)", "", ad.strip(), count=1, flags=re.I)
    geri = re.sub(r"^(an?)\s+(?=[a-z])", lambda m: ("an " if re.match(r"[aeiou](?!ni|se)", geri[m.end():], re.I) else "a ") if m[1].islower() else m[0], geri)          # "an unfinished violin" -> "a violin"
    return f"{ad}, {geri}, now mended, whole and complete."


_SUYA_INEN = re.compile(r"\b(?:the|his|her|their)\s+(?:now\s+)?(?:(?:finished|completed|new|great|proud|painted)\s+)+(?:(?!(?:and|or|with|of|in|on)\b)[\w-]+\s+){0,2}?(galley|ship|boat|longship|vessel|canoe|raft|dhow|junk|schooner|sailboat|rowboat|caravel|galleon)\s+"
                        r"(?:\w+ly\s+)?(?:slides?|glides?|floats?|sails?|rolls?|slips?|plunges?|rides?|drifts?|launches|splashes)\b", re.I)
_BITMIS = re.compile(r"\b(?:the|his|her|their|its)\s+(?:now\s+)?(finished|completed|restored|repaired|rebuilt|mended)\s+(?:(?!(?:and|or|with|of|in|on)\b)[\w-]+\s+){0,2}?([a-z]{3,})\b(?=\s*[.,;!]|\s+(?:and|with|in|"
                     r"on|at|as|while|before|behind|under|over|above|beside|"
                     r"against|from|to|toward|towards|stands?|rises?|glows?|shines?|gleams?|towers?|catch(?:es)?)\b)", re.I)


def biten_yapi(bas: str, ozel: str) -> str:
    """"They stand under the finished arch" finalinde dünya cümlesi hâlâ "the unfinished pointed arch rises on the right" diyordu (yapı ustası ve çırağı, 1 Ocak provası): biten yapı o sahnede bitmiş yazılır."""
    # "the ribs of a half-built galley on the left ... as the finished galley slides into the harbor behind them" (Osmanlı tersanesi, 265. tur): denize inen geminin yeri boş kızaktır, yoksa iki gemi çizilir
    if m := _SUYA_INEN.search(ozel):
        bas = re.sub(rf"\b(?:the\s+(?:(?:bare|curved|wooden|towering|tall|great|massive|oak)\s+)*(?:ribs|frame|hull|skeleton|timbers|keel)\s+of\s+)?(?:an?|the|his|her|their)\s+(?:unfinished|half-finished|half-built|half-completed|incomplete)\s+(?:(?!(?:and|or|with|of|in|on)\b)[\w-]+\s+){{0,2}}?{m[1]}\b",
                     lambda y: "An empty wooden slipway" if y[0][0].isupper() else "an empty wooden slipway", bas, flags=re.I)
    for m in _BITMIS.finditer(ozel):
        bas = re.sub(rf"\b(an?|the)\s+(?:unfinished|half-finished|half-built|half-completed|incomplete|broken|collapsed|ruined|crumbling|cracked)\s+((?:(?!(?:and|or|with|of|in|on)\b)[\w-]+,?\s+){{0,2}}?{m[2]})\b",
                     lambda y: f"{y[1][0]}{'' if y[1].lower() != 'the' else 'he'} {m[1].lower()} {y[2]}", bas, flags=re.I)
    return bas


# "He tears the dough in two and shapes one half into a small braided loaf. He wipes his eyes with the back of his wrist" (fırıncı, 2 Ocak): iki iş aynı karede çizilince adamın üç eli oldu; ikinci cümle
# çıkınca aynı tohumda iki el ve yüzün tamamı geldi. İlk kare ilk işin anıdır, yüze giden eli klip gösterir.
_YUZ_YERI = r"(?:eyes?|face|brow|forehead|nose|cheeks?|mouth|lips|chin|head|beard|mo?ustache|neck|temples?|ears?|hair|glasses)"
_YUZE_EL = re.compile(rf"^(?:(?:Then|Now|Finally|And|Slowly|At\s+last),?\s+)?(?P<kim>He|She|The\s[^,.;]{{2,40}}?)\s+(?:\w+ly\s+)?(?:(?:wipes|rubs|covers|scratches|dries|shields|pinches|mops|dabs|hides|touches|strokes|cleans)\s+(?:(?:the\s+)?(?:sweat|tears?|"
                      rf"flour|dust|snow|rain|mud|soot|grease|dirt|blood|paint)\s+(?:from|off)\s+)?(?:his|her)\s+(?:own\s+)?(?:[\w-]+\s+)?{_YUZ_YERI}\b|(?:runs|puts|presses|raises|lifts|lays|claps|holds)\s+(?:a|one|his|her|both)\s+(?:[\w-]+\s+)?"
                      rf"hands?\s+(?:to|over|through|on|across|against|in\s+front\s+of)\s+(?:his|her)\s+(?:[\w-]+\s+)?{_YUZ_YERI}\b|pushes\s+(?:his|her)\s+(?:[\w-]+\s+)?glasses\s+(?:up|back))", re.I)
_ELLE_IS = re.compile(r"^(?:[^,.;]{0,40},\s+)?(?P<kim>He|She|The\s[^,.;]{2,40}?)\s+(?:\w+ly\s+)?(?:tears|kneads|shapes|folds|unfolds|sews|stitches|carves|cuts|slices|peels|chops|ties|unties|knots|weaves|braids|digs|plants|paints|polishes|sands|files|saws|"
                      r"hammers|screws|unscrews|glues|stirs|rolls|wraps|unwraps|lifts|carries|holds|hauls|pulls|pushes|rows|drags|turns|opens|closes|winds|pours|fills|assembles|builds|squeezes|wrings|scrubs|washes|presses|grinds|plays|writes|draws|types|"
                      r"cradles|hugs|grips|grabs)\s+(?!back\b|away\b|around\b|over\b|off\b)(?:both\s+|a\s+|an\s+|the\s+|his\s+|her\s+|one\s+|two\s+|it\b|them\b)", re.I)


# "He tears the dough in two, shapes one half into a small braided loaf" (fırıncı, 2 Ocak): dört çizimin dördünde de eldeki hamur fırından çıkmış, kızarmış ekmekti
_HAMUR_ISI = re.compile(r"(\b(?:shapes|forms|rolls|braids|twists|molds|moulds|turns|presses|works|divides|cuts|plaits|knots)\s+(?:[\w-]+\s+){1,6}?into\s+(?:an?|one|two|three|four|five|six|small|little|neat|round|long|tiny)\s+(?:[\w-]+\s+){0,3}?"
                        r"(?:loaf|loaves|buns?|rolls|braids?|breads?|rings?|pretzels?|baguettes?|cookies|croissants?|balls?|flatbreads?|pies?|dumplings?|noodles|knots?))\b(?!\s+of\b|['’-])", re.I)


def cig_hamur(ozel: str) -> str:
    """Hamurdan biçimlenen ekmek daha pişmemiştir."""
    return _HAMUR_ISI.sub(r"\1 of raw pale dough", ozel) if re.search(r"\bdough\b", ozel, re.I) and not re.search(r"\b(?:baked|golden|crusty|crust|out\s+of\s+the\s+oven|clay|clays)\b(?!-)", ozel, re.I) else ozel


def tek_is(ozel: str) -> str:
    """Elleriyle iş gören kişinin aynı sahnede sonradan yüzüne giden eli ilk kareye yazılmaz."""
    cumle = _cumleler(ozel)
    isler = [m["kim"].lower() for x in cumle if not KAMERA.search(x) and (m := _ELLE_IS.match(x)) and not _YUZE_EL.match(x) and "one hand" not in x]
    return " ".join(x for n, x in enumerate(cumle) if not (n and (m := _YUZE_EL.match(x)) and m["kim"].lower() in isler and any(
        _ELLE_IS.match(y) and _ELLE_IS.match(y)["kim"].lower() == m["kim"].lower() for y in cumle[:n])))


# "She sets the small clay bird on the windowsill": ilk karede pencerede bir kuş, elinde bir kuş daha; "lays the sleeping grey kitten into the straw basket": iki yavru; "lowers the heavy copper pot onto the table": tencere
# çoktan masada. "just above ..., lowering it" yazınca altı çizimin altısında tek eşya, iki elinde, konacağı yerin hemen üstünde (2 Ocak, aynı tohum). Klip metni olduğu gibi kalır: elindekini klip bırakır.
_KONAN_YER = (r"table|tabletop|counter|countertop|shelf|windowsill|sill|bench|workbench|desk|tray|basket|box|crib|cradle|bed|cot|stand|stool|chair|altar|rack|crate|case|suitcase|cart|wagon|anvil|nest|cushion|pillow|pedestal|barrel|"
              r"mantel|mantelpiece|ledge|stump|log|drawer|sink|stove|plinth|step|rock|stone|tomb|grave|gravestone|slab|plate|saucer|pan|bowl|jar|vase|pot|teapot|kettle|cup|mug|glass|bucket|scale|scales|saddle|boat|raft|piano|lid|trunk|tablecloth|napkin")
_KONAN = re.compile(
    rf"^(?P<kim>He|She|The\s+[\w-]+(?:\s+[\w-]+)?)\s+(?:\w+ly\s+)?(?:lowers|sets|lays|places|puts)\s+(?P<esya>(?:the|a|an|his|her|one)\s+(?:(?!(?:on|onto|in|into|inside|and|down|back|two|three|four|both|pair|other|last\s+of)\b)[\w'’-]+\s+){{0,4}}?(?P<ad>[\w-]+))\s+"
    rf"(?:back\s+|down\s+|gently\s+|carefully\s+)?(?:onto|on|in|into|inside)\s+(?P<yer>(?:the|a|an|his|her|its)\s+(?:(?!(?:on|in|and|of)\b)[\w'’-]+\s+){{0,3}}?(?:{_KONAN_YER}))(?P<son>\.|,?\s+and\s+(?:smiles|nods|sighs|looks|watches|listens|waits)\b[^.]*\.|,\s+(?:its|his|her|a)\s+(?![^.]*\b(?:fingers?|hands?|palms?|arms?|thumbs?)\b)[^.]*\.)$")
_KONMAYAN = re.compile(r"^(?:hands?|palms?|fingers?|fingertips?|fists?|thumbs?|heads?|foreheads?|face|cheeks?|chin|ears?|foot|feet|knees?|elbows?|arms?|lips|nose|paws?|shoulders?|wrists?|legs?|mouth|boy|girl|child|kid|man|woman|son|daughter|brother|sister|"
                       r"cloth|tablecloth|blankets?|sheets?|quilt|rug|towel|net|ladder|table|chair|bench|door|plank|planks|boards?|beam|things|tools|coins|stones|flowers|ears|needle|stylus|bow|brush|coat|jacket|scarf|hose|rope|wire|cable|tape)$", re.I)
_PARMAK_UCUNDA = re.compile(r"^(?:ring|coin|key|button|seed|petal|leaf|bead|pebble|pearl|pin|stamp|screw|gear|feather|daisy|letter|note|photograph|photo|postcard|card|ticket|envelope|telegram|acorn|marble|tooth|shell|badge|medal|earring|brooch)$", re.I)
_BAKAR_DURUR = re.compile(r"\b(?:smiles?|looks?|watch(?:es)?|stares?|gazes?|listens?|waits?|breathes?|blinks?|nods?|laughs?|sighs?|hums?|sings?|whispers?|does\s+not|eyes|face|brow|lips|tears?)\b", re.I)


def birakma_ani(ozel: str, bas: str, *yanlar: str) -> str:
    """İnsanın bir yere koyduğu eşya ilk karede daha elindedir. Aynı sahnede aynı kişi başka iş de görüyorsa ya da konan eşya sonra anılıyorsa cümle olduğu gibi kalır."""
    from otonom_denetci import _insan, adindan_cinsi

    isler = olaylar(ozel)
    for n, x in enumerate(isler):
        if not (m := _KONAN.match(x)):
            continue
        oznesi, ad = m["kim"].split()[-1].lower(), m["ad"]
        kisi = bas if oznesi in ("he", "she") else next((t for t in (bas, *yanlar) if t and oznesi in {y.lower() for y in adlari(t)}), "")
        bebek_mi = ad.lower() in ("baby", "newborn", "infant")
        if not kisi or _insan(kisi) != 1 or _KONMAYAN.match(ad) or re.match(r"(?:his|her)\s.*\b(?:shoe|boot|sandal|slipper|skate)$", m["esya"], re.I) or ad.endswith("s") and not ad.endswith("ss"):
            return ozel
        for j, y in enumerate(isler):
            kendi = re.match(rf"(?:{re.escape(m['kim'])}|He|She|They)\b" if kisi is bas else rf"(?:{re.escape(m['kim'])}|They)\b", y)
            if j != n and (kendi and not _BAKAR_DURUR.search(y) or re.search(rf"\b{re.escape(ad)}\b", y, re.I) or re.match(r"It\b", y)):
                return ozel
        nasil = "in both arms" if bebek_mi else "between two fingers" if _PARMAK_UCUNDA.match(ad) else "in both hands"
        # "places the fledgling into the basket, its tiny claws gripping the white cloth" (e0r6w7s): sepetteki hâli ilk karede daha yok
        son = "." if re.match(r",\s+its\b", m["son"]) else m["son"] if m["son"][0] in ".," else "," + m["son"]
        # "just above the wooden cradle" (2 Ocak provası): bebek tek çizildi ama beşik hiç çizilmedi; "leans over the cradle in front of her" ile beşik de, içine inen bebek de tamdı
        if bebek_mi and re.search(r"\b(?:cradle|crib|bassinet|cot|basket)$", m["yer"], re.I) and (onun := {"woman": "her", "girl": "her", "man": "his", "boy": "his"}.get(adindan_cinsi(kisi))):
            o, kabi = "him" if onun == "his" else "her", m["yer"].split()[-1].lower()
            return ozel.replace(x, f"{m['kim']} leans over {m['yer']} in front of {o}, {m['esya']} in both {onun} arms, just above the white blanket inside the {kabi}{son}", 1)
        return ozel.replace(x, f"{m['kim']} holds {m['esya']} {nasil} just above {m['yer']}, lowering {'the baby' if bebek_mi else 'it'}{son}", 1)
    return ozel


_KUCAKTA = (r"(?:\w+ly\s+)?(?:draped|pinned|tucked|cradled|held|curled(?:\s+up)?|perched|sitting|asleep|sleeping|nestled|wrapped|resting|hanging)\s+(?:\w+ly\s+)?(?:over|under|in|on|against|inside|across)\s+(?:his|her|their|one|both)\s+(?:own\s+)?(?:\w+\s+)?"
            r"(?:arms?|shoulders?|lap|hands?|chest|palms?|coat|jacket|knees?|neck|elbow)\b")
_KUCAGINA_ALIR = r"\b(?:holds?|holding|carr(?:y|ies|ying)|cradl(?:es?|ing)|hugs?|hugging|lifts?|lifting)\s+(?:the|his|her)\s+(?:\w+\s+)?"
_AYRILAN = re.compile(r"\b(?:leaps?|jumps?|hops?|springs?|flaps?|fl(?:y|ies)|runs?|darts?|bolts?|scampers?|bounds?|trots?|slips?|wriggles?|squirms?|dashes|races|soars?|glides?|scurries|slithers?|swims?)\s+(?:\w+ly\s+)?"
                      r"(?:down|away|off|out|free|up|into|onto|to|toward|towards|across|back|past|ahead)\b", re.I)


def kucaktan_inen(ozel: str, *yanlar: str) -> str:
    """"with the cat draped over her arm ... The cat leaps down and rolls in the grass" (taş merdivenler), "the pelican pinned under one arm ... It steals a fish and flaps away" (266. tur): ilk karede hayvan daha kucaktadır,
    ikinci cümle karede ikinci bir hayvan çizdirir. Gidişini klip gösterir."""
    isler = olaylar(ozel)
    for ad in [re.escape(_ad(t)) for t in yanlar if t and _ad(t) and canli_hayvan(t)]:
        i = next((i for i, x in enumerate(isler) if re.search(rf"\b(?:the|his|her)\s+(?:\w+\s+)?{ad}\s+{_KUCAKTA}|{_KUCAGINA_ALIR}{ad}\b(?!['’])", x, re.I) and not _AYRILAN.search(x)), None)
        for x in isler[i + 1:] if i is not None else []:
            if (re.match(rf"The\s+(?:\w+\s+)?{ad}\b(?!['’])", x, re.I) or x is isler[i + 1] and re.match(r"It\b", x)) and _AYRILAN.search(x):
                ozel = ozel.replace(x, "", 1)
    return re.sub(r"\s{2,}", " ", ozel).strip()


def sahne_promptu(bas: str, ozel: str, son: str, kimlik: str = KIMLIK, ikinci: str = "", nesne: str = "", yuzler: tuple[str, ...] = (), ucuncu: str = "") -> str:
    """yuzler: yüz portresi referans verilen kişilerin adları, kişi ve eşya portrelerinden sonraki sırayla ("the main character", "the old woman").
    Model sınırı aşan metnin sonunu, yani stili keser; onun yerine burada sırayla kısalır: kimlik cümleleri kısa hâline geçer,
    kahramanın genel tarifi ve anılmayan mekân ayrıntısı düşer (referans görsel gösteriyor), sahnenin doku ve ön plan cümleleri
    düşer, en son kahramanın göz, saç ve giysisi."""
    ozel = kucaktan_inen(birakma_ani(ozel, bas, ikinci, ucuncu), ikinci, ucuncu)
    ozel, asil = tek_olcek(cig_hamur(tek_is(ozel)), bas), biten_yapi(bas, ozel)
    bas = elindeki_esya(asil, ozel)
    ozel = askidan_alinan(asil, bas, ozel)
    nesne = onarilmis(nesne, ozel)
    no, olcek = _kadraj_no(ozel, bas), kadraj(ozel, bas)
    if no == 0:
        olcek = EKRAN_KADRAJI.format(kim=_kisa_ad(ikinci), cihaz=cihaz) if ikinci and (cihaz := ekrandaki(ozel, ikinci)) else OMUZ_IKILI if ikinci else olcek
        if COGUL.match(bas):        # "the only character" iki kardeşle çelişir
            olcek = f"The {_ad(bas)} are seen from behind at a three-quarter angle{', the second character from the front' if ikinci else ''}."
        ozel = re.sub(r"\b(an? )?over[- ]the[- ]shoulder\b", lambda m: "a rear three-quarter" if m[1] else "rear three-quarter",
                      ozel, flags=re.I)
        if ikinci and ekrandaki(ozel, ikinci):          # "the side of her face in the foreground" görüntülü aramada kadını ikiye katlıyordu: aynı tohumda sözle iki, sözsüz bir kadın çizildi (2 Ocak)
            ozel = re.sub(r",\s+the side of (?:his|her|its|their) (?:face|head) in the foreground\b", "", ozel)
    from otonom_denetci import _insan

    giyinik = bas, ozel, ikinci         # el değiştiren şapka tariften düşünce "each only in his own clothes" yazılıyordu
    if no != AYRINTI:
        bas, ozel, ikinci = cikani_yaz(bas, ozel, ikinci)
        ozel = kaldirdigi_yaz(bas, ozel, ikinci, "outside the frame" in olcek)
        ozel = kuslarin_isi(bas, ozel, son, ikinci)
    yakin, insan = "outside the frame" in olcek, bool(_insan(bas))
    if no == YAKIN_YUZ:
        ozel = on_plansiz(ozel, nesne)
    if no in ELLER_KADRAJDA and insan and (iki_el := _IKI_ELIN_ISI.search(ozel)):
        olcek = ELLER_KADRAJDA[no] if "the frame" in iki_el[0].lower() else ELLER_KADRAJ if no == YAKIN_YUZ else olcek
    elif no in ELLER_KADRAJDA and insan and ikinci and _insan(ikinci) and _IKI_YUZ.search(ozel):
        olcek = IKILI_KADRAJ
        if ucuncu:
            olcek = olcek.replace("two-shot", "group shot").replace("exactly two", "exactly three").replace("both whole heads", "all three whole heads")
            ozel = _IKI_YUZ.sub("all three faces in the frame", ozel)
    ozel, arac = aractaki(bas, ozel, no, yakin)
    gizli = arac or (GIZLI_ALT.search(ozel) if no is not None and no >= TAM_BOY else None)
    if arac:
        olcek = GIZLI_KADRAJ.format(f"door of the {arac}", "waist")
    elif gizli:
        derin = re.search(r"\b(chest|shoulder|neck)-deep\b", ozel, re.I)
        olcek = GIZLI_KADRAJ.format((gizli[1] or gizli[2] or "water").lower(), derin[1].lower() if derin else "waist")
    beden, ortak = gercek_beden(bas, son, yakin, _agziyla_tutar(ozel)), _cumleler(bas)
    if beden:
        olcek = olcek.replace("shoulders", "neck")      # omuz istenen kartal insan gibi oturup teli pençeleriyle tuttu
    if no == TAM_BOY and not gizli and "standing on all fours" in beden and not COGUL.match(bas) and not _SAHLANAN.search(ozel):
        olcek = DORT_AYAK_KADRAJ
    ufak = kucuk_ikili(bas, ozel, ikinci, yakin) if no not in (0, AYRINTI) and not gizli else ("", "")
    if ufak[0] and (yakin or no == TAM_BOY):
        olcek = ufak[0]
    if no == AYRINTI:
        # Kahramanın tarifi burada durunca kartı tutan dev parmakların arkasında aynı adam bir daha çizildi
        beden, ortak, kimlik = "", _dunya(ortak), AYRINTI_KIMLIK.format(AYRI_YER if kimlik == YER_KIMLIK else AYNI_YER)
        if not KISININ.search(ozel):        # el görünmeyen ayrıntıda bu söz kristali kahramanın pelerinine sardı
            kimlik = kimlik.replace(", clothes", "", 1)
        elif cocuk_mu(bas) and not ikinci and (el := _ELI.search(ozel)):
            kimlik += " " + (COCUK_ELI.format("hands", "are") if el[1].lower() in ("hands", "palms", "fists") else COCUK_ELI.format("hand", "is"))
    kalabalik, kimler = _kalabalik(ozel, bas, ikinci) if no != AYRINTI else ("", "")
    yatan = yatan_olay(bas, ozel) if no not in (0, AYRINTI) and not gizli and not kalabalik else ""
    yerde = _yattigi(yatan, ozel) if yatan else ""
    alcak = alcak_olay(bas, ozel) if not yatan and no not in (0, AYRINTI) and not gizli and not kalabalik else ""
    if yuksek_aci(bas, ozel, son) and not (yatan or alcak or gizli):
        olcek = f"{YUKSEK_KADRAJ.format('characters' if COGUL.match(bas) else _kisa_ad(bas), _tepeden_zemin(bas, ozel))} {olcek}".strip()
    if (yatan or alcak) and not yakin:
        olcek = YATAN_KADRAJ.format(yerde) if yatan else ALCAK_KADRAJ
    altli: list[str] = []
    if yakin:
        dunya, tam = _dunya(ortak), ortak
        ortak = [y for c in ortak if (y := (_ustu_dunya if c in dunya else _ustu)(c))] or ortak
        if not arac and bacagi_gorunur(bas, ozel):
            altli = [y for y in (_ustu_dunya(c) if c in dunya else c for c in tam) if y]
        # Eylem cümlesi hiç düşmez: "one boot after another" gidince bel üstü istenen tırmanış gerçekten yakından çizildi
        eylem = _cumleler(ozel)
        ozel = belden_yukari(eylem)
    elif gizli:         # suyun altındaki pantolon ve bot anılınca bacaklar suyun üstüne çıkar
        dunya = _dunya(ortak)
        ortak = [y for y in (c if c in dunya else _ustu(c) for c in ortak) if y] or ortak

    def ek_metni(ikinci_kalip: str, nesne_kalip: str, yuz_kalibi: str, kisi=lambda tarif: tarif) -> str:
        return " ".join(x for x in (ikinci_kalip.format(tarif=kisi(ikinci)) if ikinci else "",
                                    ucler[yuz_kalibi != YUZ_KIMLIK].format(tarif=kisi(ucuncu)) if ucuncu else "",
                                    nesne_kalip.format(sira=_SIRA[1 + bool(ikinci) + bool(ucuncu)], tarif=nesne) if nesne else "",
                                    yuz_kalibi.format(sira=yuz_sira[0], kim=yuzler[0], ikinci="".join(
                                        YUZ_KIMLIK_2.format(sira=s, kim=x) for s, x in zip(yuz_sira[1:], yuzler[1:]))) if yuzler else "") if x)

    yuz_sira = _SIRA[1 + bool(ikinci) + bool(ucuncu) + bool(nesne):]

    kollar = "" if not ikinci or no == AYRINTI else ikisini_tutan(bas, ozel, ikinci, ucuncu) or _uclu_iki_kol(bas, ozel, ikinci, ucuncu) if ucuncu else _iki_kol(bas, ozel, ikinci)
    ucan = ucan_kus(bas, ozel, ikinci) if no != AYRINTI else ""
    if ucan == _ad(bas):
        beden, ortak = beden.replace(", both wings at its sides", ""), [_AYAKTA.sub("", _KAPALI_KANAT.sub("wings spread wide", y)) for y in ortak]
        ucan = "" if yakin else ucan
    yuzen = yuzen_insan(bas, ozel) if not (yakin or gizli or kalabalik or yatan or alcak or yuksek_aci(bas, ozel, son)) and no != AYRINTI else ""
    cikan = merdiven_cikan(bas, ozel, son, ikinci) if not (yatan or alcak) else ""
    yon = ("right", "left") if re.search(r"\bfrom right to left\b", ozel, re.I) else ("left", "right")
    boyu = _avuc_boyu(bas, ozel, nesne) if nesne and no != AYRINTI else ""
    hayvan = _ikinci_hayvan(ikinci, son)
    uzun, kisa = (_ortusuz(x.format(tarif="{tarif}", **hayvan)) for x in (IKINCI_HAYVAN, KISA_IKINCI_HAYVAN)) if hayvan else (
        IKINCI_MAKINE, KISA_IKINCI_MAKINE) if makine_mi(ikinci) else (IKINCI_KIMLIK, KISA_IKINCI)
    if ikinci and (cihaz := ekrandaki(ozel, ikinci)):
        uzun = kisa = EKRAN_KIMLIK.format(cihaz=cihaz)
        ikinci = _ustu(ikinci) or ikinci
    if cogul(ikinci):
        uzun, kisa = (x.replace("another character", "the other characters").replace("Same face, hair, age, body and clothes", "Same faces, hair, ages, bodies and clothes") for x in (uzun, kisa))
    if any(map(GIYDIGI.match, _cumleler(ozel))):        # paltoyu çocuk giyiyor: "wearing nothing of the main character" ile çelişmesin
        uzun, kisa = (x.replace(", wearing nothing of the main character", "") for x in (uzun, kisa))
    ucler = tuple(_ortusuz(x.format(tarif="{tarif}", **y)) for x in (UCUNCU_HAYVAN, KISA_UCUNCU_HAYVAN)) if (y := _ikinci_hayvan(ucuncu, son)) else (
        UCUNCU_MAKINE, KISA_UCUNCU_MAKINE) if makine_mi(ucuncu) else (UCUNCU_KIMLIK, KISA_UCUNCU)
    if ucuncu and no not in (0, AYRINTI, YAKIN_YUZ) and not yakin:
        dort = []
        for i, y in enumerate((hayvan, _ikinci_hayvan(ucuncu, son))):
            # Yalnız hayvanı anan cümlelere bakılır: "Dust trails behind their feet" onu saklamaz
            turu = re.escape(y["ad"].split()[-1]) if y and y["ortu"] == "fur" else ""
            olay = " ".join(c for c in olaylar(ozel) if re.search(rf"\b{turu}\b", c, re.I)) if turu else ""
            if olay and re.search(_HAYVANLA_IS % turu, olay, re.I) and not _BASI_GORUNMEZ.search(olay):
                dort.append((i, y["ad"]))
        if len(dort) == 1:          # iki hayvandan hangisinin öne geçeceği belli değildir
            ucler, (uzun, kisa) = (tuple(x + HAYVANIN_BASI.format(ad=dort[0][1]) for x in ucler), (uzun, kisa)) if dort[0][0] else (
                ucler, (x + HAYVANIN_BASI.format(ad=dort[0][1]) for x in (uzun, kisa)))
    ek, kisa_ek, uclu_ek = (" ".join(x for x in (y, kollar, UCAN.format(ucan).strip() if ucan else "", YUZEN.format(yuzen) if yuzen else "",
                                      MERDIVEN.format(*yon, cikan) if cikan else "") if x)
                     for y in (ek_metni(uzun, NESNE_KIMLIK + boyu, YUZ_KIMLIK), ek_metni(kisa, KISA_NESNE + boyu, KISA_YUZ), ek_metni(kisa, KISA_NESNE + boyu, KISA_YUZ, giysileri_dusen)))
    sozler = [x.split("{tarif}")[1] for x in (KISA_IKINCI, KISA_UCUNCU)]
    if ucuncu and all(x in uclu_ek for x in sozler):
        uclu_ek = uclu_ek.replace(sozler[0], "", 1).replace(sozler[1], IKISININ_KIMLIGI, 1)
    # Ana karede yazılmaz: orada beden zaten doğruydu, bu cümle yüzü maskeye çevirdi
    melez = "" if (yakin and not ikinci) or gizli or no == AYRINTI else melez_beden(bas, ikinci)
    # Yüzün yakın planında ölçeği referans görsel gösterir; başka bir yerin içinde (kibrit kutusundaki fırın) eşyalar onun boyundadır
    minik = "" if no in (AYRINTI, YAKIN_YUZ) or kimlik in (YER_KIMLIK, KISA_YER_KIMLIK) else minik_olcek(bas, son)
    # Yüz çekiminde de: sayılmayınca kedi iki gövdeli, kadının mavi koluyla çizildi (197. deneme, 31 Aralık)
    ikili = (not ucuncu and insan_ve_hayvan(bas, hayvan, ikinci) or iki_kisilik(*giyinik, yakin, ucuncu)) if (no not in (0, AYRINTI, YAKIN_YUZ) or no == YAKIN_YUZ and hayvan) and not (kalabalik or gizli or minik or melez) else ""
    sahne, one, durgun = _cumleler(merdiven_kamerasi(bas, ozel, son) if cikan else ozel), " ".join(x for x in (ikili, minik, melez) if x), duruyor(bas, ozel)
    if kalabalik:
        gemi = _gemideki(bas, ozel, kalabalik)
        one += " " * bool(one) + (GEMIDE_BASI.format(gemi) if gemi else (BUYUK_BASI if BUYUK_KALABALIK.search(kalabalik) else KALABALIK_BASI).format(kimler)) + (
            _ustu(kalabalik) or kalabalik if yakin else kalabalik)
        sahne = [c for c in sahne if c not in (kalabalik, _ustu(kalabalik))]
        if no == 0:         # "the only character", "exactly two characters" kalabalıkla çelişir
            olcek = f"The main character is seen from behind at a three-quarter angle{', the second character from the front' if ikinci else ''}."
    if ufak[1]:
        sahne.insert(1, ufak[1])
    if (yatan or alcak) and (olay := next((c for c in (yatan or alcak, _ustu(yatan or alcak)) if c in sahne), "")):
        one = f"{olay} {one}".strip()
        sahne.remove(olay)
    yandaki = yatanin_yaninda(bas, " ".join(sahne), ikinci) if ikili and not (ucuncu or yatan or alcak) else ("", "")
    if yandaki[0] in sahne:
        one = " ".join(x for x in (one, *yandaki) if x)
        sahne.remove(yandaki[0])
    elif ikili and not (ucuncu or yatan or alcak) and (once := once_kahraman(bas, " ".join(sahne), ikinci))[0] in sahne and once[1] in sahne:
        one = f"{one} {once[0]} {once[2]}"
        sahne = [c for c in sahne if c not in once[:2]]

    def kur() -> str:
        metin = _makine(" ".join(x for x in (
            one, olcek, beden, _kalabalik_kimligi(kimlik, kimler) if kalabalik else kimlik, ek, *sahne, *ortak, son) if x), bas)
        metin = uzuvsuz_yaz(metin, bas)
        if melez:
            metin = _tarifteki_beden(metin).replace(", every limb clearly visible and separate in mid-motion", "")
        if yatan:
            metin = (metin.replace(DOGAL, YATAN_DOGAL.format(yerde)).replace("caught unposed in mid-action, weight shifting, gaze on what is happening", f"lying {yerde}")
                     .replace("caught unposed in mid-action,", f"lying {yerde},").replace(", standing on all fours", ""))
            if ikinci:          # "the character lies on the ground": iki erkekli sahnede yatanla ayakta duran yer değiştirdi (Diyojen provası, 31 Aralık)
                metin = re.sub(r"\b(t)he character (lies|is lying) ", lambda m: f"{m[1]}he {_kisa_ad(bas)} {m[2]} ", metin, flags=re.I)
        elif alcak:
            metin = metin.replace(DOGAL, ALCAK_DOGAL).replace("in mid-action, weight shifting,", "in mid-action, its body low and close to the ground,")
        elif durgun:
            metin = (metin.replace(DOGAL, DURGUN).replace("in mid-action, weight shifting,", "in a quiet moment, settled in place,")
                     .replace("in mid-action,", "in a quiet moment, settled in place,").replace(" and separate in mid-motion", ""))
            if insan and not _OTURUR.search(" ".join((one, *sahne))):          # uzaktaki atlılara bakan bekçi iki tohumda da yolun ortasına oturdu; "still" yazınca ikisinde de ayakta baktı
                metin = metin.replace("settled in place", "still")
        if COGUL.match(bas):          # "Exactly the same character: same face" iki kişilik kahramanda ikisine tek yüz istiyordu (yaşlı çift, 2 Ocak)
            metin = re.sub(r"\bThe character is\b", "The characters are", re.sub(r"\bsame character(?=\b[^.]{0,30}: same face)", "same characters", metin)).replace("same face, age, body,", "same faces, ages, bodies,").replace("same face, age, body proportions,", "same faces, ages, body proportions,")
        metin = esya_yaz(metin, bas)
        return metin

    def sigar(metin: str) -> bool:
        return len(cizim_dili(tabela_resmi(postlu(yas_sayisi(metin), insan)), son)) <= PROMPT_HARF

    sirasi, dusen, yeri = {c: i for i, c in enumerate([*sahne, *ortak])}, [], next(iter(_dunya(ortak)), "")
    yerin_basi = _mekan_basi(yeri) if yeri else ""
    sirasi.setdefault(yerin_basi, sirasi.get(yeri, 0))
    if altli:
        ortak, ustlu = altli, ortak
    while not sigar(metin := kur()):
        ortak_no, onemli = _dusecek(ortak, ozel, yerin_basi) if len(ortak) > 2 else (None, False)
        if kimlik in KISA:
            kimlik = KISA[kimlik]
        elif ek not in (kisa_ek, uclu_ek):
            ek = kisa_ek
        elif ucuncu and ikili and ek != uclu_ek:        # giysileri ilk cümlede, görünüşleri portrelerinde: yer ve ışık cümlesi kalsın
            ek = uclu_ek
        elif ucuncu and ikili and ortak and (acik := giysileri_dusen(ortak[0])) != ortak[0]:
            ortak[0] = acik
        elif altli:         # pantolon sığmıyorsa hiçbir cümlenin yerini almaz
            ortak, altli = ustlu, []
        elif ortak_no is not None and not onemli and ortak[ortak_no] == yeri:
            ortak[ortak_no] = yerin_basi
        elif ortak_no is not None and not onemli:
            dusen.append((ortak, ortak.pop(ortak_no)))
        elif (sahne_no := _dusecek_sahne(sahne, bas, [ikinci, ucuncu, nesne])) is not None:
            dusen.append((sahne, sahne.pop(sahne_no)))
        elif ortak_no is not None:
            dusen.append((ortak, ortak.pop(ortak_no)))
        elif ortak and (kisa := _mekan_basi(ortak[0])) != ortak[0]:
            ortak[0] = kisa     # dünya tarifi kalır: o düşünce sahnelerin ışığı ve renkleri ana görselden ayrıldı
        elif (eteksiz := re.sub(_ETEKLI, "", one)) != one:
            one = eteksiz
        else:
            return metin
    # Son düşen uzun cümle yer açtıysa ondan önce boşuna düşen kısa cümle geri gelir: önce en önemlisi
    for liste, cumle in reversed(dusen):
        yer = sum(sirasi.get(x, -1) < sirasi[cumle] for x in liste)
        # Yerin cümlesi bütün sığmazsa ilk parçası yazılır: "The wet deck of an old white river ferry at night in heavy rain."
        ilk = [_mekan_basi(cumle)] if cumle == yeri else []
        for soz in dict.fromkeys([cumle, *ilk]):
            liste.insert(yer, soz)
            if sigar(aday := kur()):
                metin = aday
                break
            liste.pop(yer)
    if yerin_basi != yeri and yerin_basi in ortak:
        ortak[ortak.index(yerin_basi)] = yeri
        metin = aday if sigar(aday := kur()) else metin
    return metin


def kabul(puan: float, sinir: tuple[float, float] = KABUL) -> bool:
    return sinir[0] <= puan < sinir[1]


def giren_hayvan(bas: str, ozel: str) -> bool:
    """Ana karede olmayan, sahnede adı geçen hayvan var mı?"""
    def sozler(x: str) -> set[str]:
        return {s.removesuffix("s") for s in re.findall(r"\w+", x.lower())} & {*_HAYVAN_ADI, "pup"}
    return bool(sozler(" ".join(olaylar(ozel))) - sozler(bas))


def en_iyi(puanlar: list[float], ust: float = KABUL[1]) -> int:
    """Hiçbir aday kabul sınırına girmediyse: kopya olmayanların en benzeri, hepsi kopyaysa ana görselden en farklısı."""
    kopya_degil = [i for i, p in enumerate(puanlar) if p < ust]
    return max(kopya_degil, key=lambda i: puanlar[i]) if kopya_degil else min(range(len(puanlar)), key=lambda i: puanlar[i])


# Yakın planlar dizden ya da belden çiziliyor: 40 karede (26 Aralık) "close-up" yüzü kare boyunun 0,14-0,28'i, bel üstü plandaki 0,05-0,21'i
# kadardı. Klip 468x832 çizildiği için o yüz 40-150 piksele düşüyor ve hareketle eriyor. 704x1280 kareden 0,62 oranında kesilen parça klibin
# boyuna yakındır: yüz 1,6 kata kadar büyür, ayrıntı eksilmez. Yatay karede ölçülmedi, dokunulmaz.
YUZ_PAYI = {2: 0.195, YAKIN_YUZ: 0.30}          # KADRAJLAR'daki yer: yüz boyu / kare boyu
YUZ_YERI = {2: 0.32, YAKIN_YUZ: 0.40}           # yüzün ortası yukarıdan ne kadar aşağıda
EN_DAR, DEGMEZ = 0.62, 0.92                     # kesilen parça / kare: daha küçüğü bulanıklaşır, daha büyüğü fark edilmez
INSAN_YUZU, IKI_KISI = "a human face.", "a person"           # bulucuya sorulan söz
KADRAJ_ACIK = os.environ.get("MERT_KADRAJ", "1") != "0"


def _merkezi_icinde(b: list[float], dis: list[float]) -> bool:
    return dis[0] < (b[0] + b[2]) / 2 < dis[2] and dis[1] < (b[1] + b[3]) / 2 < dis[3]


def _alan(b: list[float]) -> float:
    return (b[2] - b[0]) * (b[3] - b[1])


def ayri_kutular(bulunan: list[tuple[float, list[float]]], esik: float) -> list[list[float]]:
    """Bulunan her şeyin tek kutusu, puanı yüksekten düşüğe. Aynı şeyin ikinci kutusu sayılmaz."""
    secilen: list[list[float]] = []
    for p, b in sorted(bulunan, key=lambda x: -x[0]):
        if p >= esik and not any(_merkezi_icinde(b, s) or _merkezi_icinde(s, b) for s in secilen):
            secilen.append(b)
    return secilen


def yuz_kutulari(bulunan: list[tuple[float, list[float]]], h: int) -> list[list[float]]:
    """Karedeki yüzler, ilki en belirgini. Bulucu gövdenin tamamına da "yüz" der: içinde daha küçük bir yüz olan kutu yüz değildir."""
    yuzler = [(p, b) for p, b in bulunan if b[3] - b[1] < 0.45 * h]
    yuzler = [(p, b) for p, b in yuzler if not any(q >= 0.35 and _alan(b) > 2.5 * _alan(c) and _merkezi_icinde(c, b) for q, c in yuzler)]
    return ayri_kutular(yuzler, 0.25) if yuzler and max(p for p, _ in yuzler) >= 0.4 else []


def yaklasma_kutusu(w: int, h: int, no: int | None, yuz: list[float], kalacak: list[list[float]],
                    kisiler: list[list[float]] | tuple = (), eller: list[list[float]] | tuple = ()) -> tuple[int, int, int, int] | None:
    """Yüzü istenen plana getiren kesim (sol, üst, sağ, alt); gerek yoksa ya da ana eşya (kalacak), öteki kişiler ve çalışan eller sığmıyorsa None."""
    if no not in YUZ_PAYI or h <= w:
        return None
    orta_x, orta_y, boy = (yuz[0] + yuz[2]) / 2, (yuz[1] + yuz[3]) / 2, yuz[3] - yuz[1]
    # Kareyi boydan boya geçen halatın hepsi zaten görünmüyor: yarısı yeter. Öbür eşya kenara yapışmasın diye çevresinde pay kalır.
    pay = 0.02 * h
    parca = [((b, True) if min(b[0], b[1]) <= 0.015 * w or b[2] >= 0.985 * w or b[3] >= 0.985 * h else
              ([b[0] - pay, b[1] - pay, b[2] + pay, b[3] + pay], False)) for b in kalacak]
    # Dökümhane provasında (31 Aralık) omzu kare kenarına değen torun halat gibi sayıldı: yarısı yetti, yüzü kesik kaldı. Kişi kenara değse de bütündür.
    parca += [([max(b[0] - pay, 0.0), max(b[1] - pay, 0.0), min(b[2] + pay, w), min(b[3] + pay, h)], False) for b in kisiler]
    # Fırıncı provası (31 Aralık): hamur yoğuran ellerin altı kesildi, hamurun yarısı kadrajdan çıktı. Çalışan elin altında ve yanında işlediği şey durur.
    parca += [([max(b[0] - 3 * pay, 0.0), max(b[1] - pay, 0.0), min(b[2] + 3 * pay, w), min(b[3] + 3 * pay, h)], False) for b in eller]
    oran = max(EN_DAR, boy / h / YUZ_PAYI[no])
    while oran <= DEGMEZ:
        en, yuk = oran * w, oran * h
        sol = orta_x - (0.5 + 0.6 * (orta_x / w - 0.5)) * en          # yandaki yüz biraz ortaya gelir, baktığı yön boş kalır
        ust = min(orta_y - YUZ_YERI[no] * yuk, yuz[1] - 0.9 * boy)    # şapka ve miğfer kesilmez
        for b, tasan in parca:
            if not tasan:
                sol, ust = min(max(sol, b[2] - en), b[0]), min(max(ust, b[3] - yuk), b[1])
        sol, ust = min(max(sol, 0.0), w - en), min(max(ust, 0.0), h - yuk)
        gorunen = [max(0.0, min(b[2], sol + en) - max(b[0], sol)) * max(0.0, min(b[3], ust + yuk) - max(b[1], ust)) / max(1.0, _alan(b))
                   for b, _ in parca]
        if (all(g >= (0.5 if tasan else 0.95) for g, (_, tasan) in zip(gorunen, parca)) and yuz[1] - ust >= min(yuz[1], 0.7 * boy) - 1
                and sol <= yuz[0] and yuz[2] <= sol + en and 0.15 <= (orta_y - ust) / yuk <= 0.55):
            return round(sol), round(ust), round(sol + en), round(ust + yuk)
        oran += 0.02
    return None


_EL_ISINDE = re.compile(r"\b(?:both|his|her)\s+(?:[\w-]+\s+)?(?:hands?|fingers?|fingertips|palms?|thumbs?)\b|\b(?:grip|clutch|cradl|squeez|braid|plait|weav|thread)(?:e?s|ing)\b|"
                        r"\bhold(?:s|ing)\b(?!\s+(?:back|still|on|out|(?:his|her|its)\s+(?:breath|gaze|ground|head|chin)))", re.I)


def eliyle_calisir(ozel: str) -> bool:
    """Olay ellerde mi geçiyor: "She kneads a ball of dough", "He holds the old key in his palm"."""
    from otonom_hareket import _EL_ISI

    return bool(_IKI_ELIN_ISI.search(ozel)) or any(_EL_ISI.search(c) or _EL_ISINDE.search(c) for c in olaylar(ozel))


def yaklastir(kare, no: int | None, kutular, yuz_sozu: str, kalacak: list[str], eller=None):
    """Yakın planda istenenden uzak çizilen kareyi yüze doğru keser; gerekmiyorsa ya da güvenli değilse None.
    kutular: denetçinin bulucusu, (görsel, söz) -> [(puan, kutu)]. kalacak: kesilmemesi gerekenlerin adları ("the brass lantern").
    eller: iş ellerde geçiyorsa görseldeki ellerin kutularını veren işlev."""
    w, h = kare.size
    if no not in YUZ_PAYI or h <= w or not (yuzler := yuz_kutulari(kutular(kare, yuz_sozu), h)):
        return None
    asil = max(yuzler, key=_alan) if IKI_KISI in kalacak else yuzler[0]
    if len([b for b in yuzler if b[3] - b[1] > 0.3 * (asil[3] - asil[1])]) > (2 if IKI_KISI in kalacak else 1):
        return None             # metinde olmayan biri daha görünüyor
    yerler, kisiler = [], []
    for ad in kalacak:
        bulunan = ayri_kutular(kutular(kare, f"{ad.lower()}."), 0.28 if ad == IKI_KISI else 0.35)
        if ad == IKI_KISI:
            if len(bulunan) != 2:
                return None
            kisiler += [[b[0], b[1], b[2], b[1] + 0.55 * (b[3] - b[1])] for b in bulunan]        # bacaklar kesilebilir
        elif not bulunan:
            return None         # nerede olduğu bilinmeyen eşya kesilip atılabilir
        else:
            (kisiler if ad.startswith("a ") else yerler).append(bulunan[0])         # "a dog" kahramanın yanındaki hayvandır, "the rope" eşya
    from PIL import Image

    kutu = yaklasma_kutusu(w, h, no, asil, yerler, kisiler, eller(kare) if eller else ())
    return kare.crop(kutu).resize((w, h), Image.LANCZOS) if kutu else None


BOY_PAYI, BOY_YERI = 0.62, 0.54         # yukarıdan çekilen kişinin boyu / kesilen karenin boyu, ortasının yukarıdan yeri


def boydan_kutu(w: int, h: int, kutular: list[list[float]]) -> tuple[int, int, int, int] | None:
    """Yukarıdan çekilmiş karede kişileri ve ana eşyayı bütünüyle içine alıp büyüten kesim; zaten büyükseler None."""
    pay = 0.03 * h
    sol, ust = min(b[0] for b in kutular) - pay, min(b[1] for b in kutular) - pay
    sag, alt = max(b[2] for b in kutular) + pay, max(b[3] for b in kutular) + pay
    oran = max(EN_DAR, (alt - ust - 2 * pay) / h / BOY_PAYI, (alt - ust) / h, (sag - sol) / w)
    if oran > DEGMEZ or h <= w:
        return None
    en, yuk = oran * w, oran * h
    x = min(max((sol + sag) / 2 - en / 2, 0), w - en)
    y = min(max((ust + alt) / 2 - BOY_YERI * yuk, 0), h - yuk)
    y = min(max(y, min(alt, h) - yuk), max(ust, 0))
    return round(x), round(y), round(x + en), round(y + yuk)


def boydan_yaklastir(kare, kutular, kisiler: list[tuple[str, int]], esya: list[str]):
    """Yukarıdan çekilen karede uzakta kalan kişileri büyütür; sayıları metne uymuyorsa ya da eşya bulunamıyorsa None."""
    from PIL import Image

    w, h = kare.size
    yerler = []
    for soz, sayi in [*kisiler, *((f"{x.lower()}.", 1) for x in esya)]:
        bulunan = ayri_kutular(kutular(kare, soz), 0.35)
        if len(bulunan) < sayi or len(bulunan) > sayi and (soz, sayi) in kisiler:
            return None
        yerler += bulunan[:sayi]
    kutu = boydan_kutu(w, h, yerler)
    return kare.crop(kutu).resize((w, h), Image.LANCZOS) if kutu else None


# Yüzü bütünüyle örten başlık: portresi yüzü açık çizilir, sahnede maskesini çıkarmış olurdu
_YUZ_ORTULU = re.compile(r"\b(?:masks?|masked|balaclava|visor|space ?suit|spacesuit|astronaut|cosmonaut|diving helmet|(?:closed|full-face|great) helm(?:et)?|veil(?:ed)?|faceless)\b", re.I)
# Sırtı dönük kişinin yüzü örnek verilirse model onu kameraya çevirir
_SIRTI_DONUK = re.compile(r"\b(?:seen|viewed|shot|filmed|framed|follow\w*|him|her|them) from behind\b|\bback view\b|\b(?:his|her|their|the) backs? (?:turned )?(?:to(?:ward)?s? |facing )?(?:the camera|us)\b|"
                          r"\baway from (?:the camera|us)\b|\b(?:walk|run|rid|strid|hurr|wander|gallop|sail|driv|disappear)\w* (?:slowly |quickly |off )?(?:away|into the distance)\b", re.I)


def yuzu_olan(tarif: str, son: str) -> bool:
    """Yüz portresi çizilecek kişi mi: gerçekçi filmde, yüzü açık, tek bir insan."""
    from otonom_denetci import _insan
    return bool(tarif) and _insan(tarif) == 1 and not (cogul(tarif) or CIZIM.search(son) or melez_beden(tarif) or _YUZ_ORTULU.search(tarif))


_YUZDE_OLAN = re.compile(
    r"\b(?:hair\w*|curls?|dreadlocks|afro|braid(?:s|ed)?|ponytails?|pigtails?|bun|beards?|bearded|mo?usta(?:che|ches|ched|chioed)|stubble\w*|goatee|sideburns|clean-shaven|bald\w*|shaved|eyes?|eyed|"
    r"eyebrows?|brows?|lashes|face|faced|cheeks?|cheekbones|jaw\w*|chin|nose|lips?|forehead|skin\w*|complexion|scars?|freckle\w*|wrinkle\w*|moles?|dimples?|ears?|glasses|"
    r"spectacles|years?|months?|weeks?|in (?:his|her|their) \w+|aged?|elderly|teenage\w*)\b", re.I)
_SAC_BOYU = re.compile(r"\b(?:to|down|past|over|at) (?:his|her|the) (?:waist|hips?|knees?|back)\b.*", re.I)


def yuz_tarifi(tarif: str) -> str:
    """Tarifin kişiyi ve yüzünü anlatan parçaları. Giysi kırpılmış referansta zaten görünür; elindeki eşya yazılınca omuzlarında iki baston, "gold tooth"
    yazılınca kapalı dudağında altın bir leke çizildi."""
    ilk, *kalan = re.split(r",\s+(?:and\s+)?|\s+and\s+(?!(?:pepper|white|gr[ae]y|silver)\b)", _cumleler(tarif)[0].rstrip("."))
    kisi = next((i for i, x in enumerate([ilk, *kalan]) if re.search(rf"\b(?:{'|'.join(KISI)})\b", x, re.I)), 0)
    parcalar = [ilk, *(_SAC_BOYU.sub("", x).strip() for i, x in enumerate(kalan, 1) if i <= kisi or _YUZDE_OLAN.search(x))]
    # "with a lean, weathered build" ortasından bölünür
    return ", ".join(re.sub(r"\s+with an? [\w-]+$", lambda m: m[0] if _YUZDE_OLAN.search(m[0]) else "", x) for x in parcalar) + "."


def basi_acik(tarif: str) -> str:
    """Şapkası çıkmış kişinin portre metnine eklenen cümle."""
    sac = re.search(r"\b(?:(?!(?:with|and|an?|the|his|her|has|of|under|in)\b)(?:[\w'’-]+|(?:long|short|thick|thin|curly|wavy|straight|messy|wild|neat|soft),|salt[- ]and[- ]pepper)\s+){1,4}hair\b", tarif, re.I)
    return BASI_ACIK.format(sac=f": {sac[0]} covers the top of the head" if sac and not re.search(r"\b(?:bald\w*|shaved)\b", tarif, re.I) else " and the top of the head is visible")


def promptlari_kodla(promptlar: list[str], cihaz: str) -> list:
    """Metin kodlayıcı yalnız kodlama sırasında bellekte durur."""
    import torch
    from diffusers import Flux2KleinPipeline

    p = Flux2KleinPipeline.from_pretrained(MODEL, revision=MODEL_SURUM, transformer=None, vae=None, torch_dtype=torch.bfloat16)
    p.text_encoder.to(cihaz)
    with torch.inference_mode():
        return [p.encode_prompt(prompt=x, device=cihaz)[0].cpu() for x in promptlar]


def cizici_yukle(cihaz: str):
    import torch
    from diffusers import Flux2KleinPipeline

    p = Flux2KleinPipeline.from_pretrained(MODEL, revision=MODEL_SURUM, text_encoder=None, tokenizer=None,
                                           torch_dtype=torch.bfloat16).to(cihaz)
    p.set_progress_bar_config(disable=True)
    return p


def ciz(pipe, kod, w: int, h: int, tohum: int, cihaz: str, referanslar=None):
    import torch

    with torch.inference_mode():
        return pipe(image=referanslar or None, prompt_embeds=kod.to(cihaz), width=w, height=h, num_inference_steps=ADIM,
                    guidance_scale=1.0, generator=torch.Generator("cpu").manual_seed(tohum)).images[0]


# Sağlam 100 sahnede renk yayılımı ana karenin en çok 1,87 katıydı; kayaları yeşile, gölgesi mora dönen karede 3,14 katı (25 Aralık, ilk gerçek
# üretim). Patlama düzeltme turunda birikiyor: "walls glowing like molten gold" diyen sahne ilk çizimde 1,68 kat, bir düzeltmeden sonra bunun da
# 1,50 katı oldu; çanta silen düzeltmede artış 1,13. İlki ana kareye, ikincisi düzeltilen kareye göre sınırdır.
RENK_KABUL, RENK_ONARIM = 2.4, 1.4


def rengi_koru(yeni, eski):
    """Düzeltilen karenin renklerini kaynağınınkine döndürür. Model yalnız kusuru değiştirirken bütün kareyi de 8-16 basamak açıp sarartıyordu.
    Kazanç ve kayma her renkte yalnız az değişen yarıdan ölçülür: yeni gelen gemi ya da ışık ölçüyü bozmaz."""
    import numpy as np
    from PIL import Image

    x, y = (np.asarray(g.convert("RGB").resize((44, 80), Image.BOX), np.float32).reshape(-1, 3) for g in (yeni, eski))
    ayni = np.ones(len(x), bool)
    for _ in range(6):
        kazanc = np.array([np.polyfit(x[ayni, c], y[ayni, c], 1)[0] if np.ptp(x[ayni, c]) > 8 else 1.0 for c in range(3)], np.float32)
        kazanc = kazanc.clip(0.85, 1.18)
        kayma = np.median(y[ayni] - kazanc * x[ayni], axis=0)
        fark = np.abs(kazanc * x + kayma - y).max(axis=1)
        ayni = fark <= np.median(fark)
    return Image.fromarray((np.asarray(yeni.convert("RGB"), np.float32) * kazanc + kayma.clip(-24, 24)).clip(0, 255).round().astype(np.uint8))


def renk_yayilimi(kare) -> float:
    """Karedeki renklerin ortancadan ortalama uzaklığı: gün batımında bütün kare birlikte kayar, yayılım az artar; patlayan karede her renk ayrı
    yöne taşar."""
    import numpy as np
    from PIL import Image

    x = np.asarray(kare.convert("RGB").resize((44, 80), Image.BOX), np.float32).reshape(-1, 3)
    renk = np.stack([x[:, 0] - x[:, 1], (x[:, 0] + x[:, 1]) / 2 - x[:, 2]], axis=1)
    return float(np.linalg.norm(renk - np.median(renk, axis=0), axis=1).mean())


def renk_orani(yeni, eski) -> float:
    """Renkler kaynak kareye göre kaç kat yayıldı. Neredeyse renksiz kaynakta küçük fark büyük oran vermesin diye payda 12'den küçük olmaz."""
    return renk_yayilimi(yeni) / max(renk_yayilimi(eski), 12.0)


def olcer_yukle(cihaz: str):
    """Görsel benzerlik ölçer: (ana, adaylar) -> [0..1]. Kimliği garanti etmez, adaylar arasında seçim yapar."""
    import torch
    from transformers import AutoImageProcessor, AutoModel

    isle = AutoImageProcessor.from_pretrained(OLCER, revision=OLCER_SURUM)
    model = AutoModel.from_pretrained(OLCER, revision=OLCER_SURUM).to(cihaz).eval()

    def benzerlik(ana, adaylar) -> list[float]:
        with torch.inference_mode():
            # Kare değil tam kadraj: varsayılan ortadan kırpma dikey videoda kafayı ve zemini atıyor
            g = isle(images=[ana, *adaylar], return_tensors="pt", do_center_crop=False, size={"height": 448, "width": 448}).to(cihaz)
            v = torch.nn.functional.normalize(model(**g).last_hidden_state[:, 0].float(), dim=-1)
        return (v[1:] @ v[0]).clamp(0, 1).tolist()

    return benzerlik


def _parcalar(ilk, son) -> dict:
    """(sütun, satır) -> (kadrajdaki yeri x, y; ilk ve son karedeki dokusu; benzerlik). 240 piksel ende 24 piksellik parçalar; her parça son
    karede iki piksel öteye kadar aranır, ışık farkı sayılmaz."""
    import numpy as np
    from PIL import Image

    en, p, r = 240, 24, 2                       # r: 240 pikselde 2 piksel, genişliğin binde sekizi
    boy = round(en * ilk.height / ilk.width)
    a, b = (np.asarray(g.convert("L").resize((en, boy), Image.LANCZOS), np.float32) for g in (ilk, son))

    def normal(x):
        x = x - x.mean()
        return x / (np.sqrt((x * x).sum()) + 1e-6)
    parcalar = {}
    for y in range(r, boy - p - r + 1, p // 2):
        for x in range(r, en - p - r + 1, p // 2):
            t = normal(a[y:y + p, x:x + p])
            parcalar[x // (p // 2), y // (p // 2)] = (
                (x + p / 2) / en, (y + p / 2) / boy, float(a[y:y + p, x:x + p].std()), float(b[y:y + p, x:x + p].std()),
                max(float((t * normal(b[y + dy:y + dy + p, x + dx:x + dx + p])).sum()) for dy in range(-r, r + 1) for dx in range(-r, r + 1)))
    return parcalar


def _yanda(x: float) -> bool:
    return not 0.2 <= x <= 0.8


def yerinde(ilk, son) -> float:
    """İlk karenin kenarlarındaki (üst üçte bir, iki yan) dokulu parçaların kaçı son karede de aynı pikselde: 0-1. Kişi çoğunlukla ortadadır,
    kenar arka plandır. Düz gökyüzü sayılmaz; dokulu parça çok azsa karşılaştıracak bina da yoktur, 1 döner. İlk karede olmayan bina ya da
    eşya yanlarda belirmişse 0 döner: Kandinsky onu da klip boyunca kadraja sürükler."""
    parcalar = _parcalar(ilk, son)
    duz = [b >= 10 for x, _, a, b, _ in parcalar.values() if _yanda(x) and a < 5]
    ayni = [n >= 0.8 for x, y, a, _, n in parcalar.values() if a >= 5 and (_yanda(x) or y < 0.35)]
    if sum(duz) > max(2, YENI_DOKU * len(duz)):
        return 0.0
    # Yanda değişen yer kişinin değişen yerine bağlanmıyorsa onun kolu değildir: saat ustasının masasında ikinci bir saat belirmişti
    kalan = {k for k, (_, _, a, _, n) in parcalar.items() if a >= 5 and n < 0.9}
    for k in [k for k in kalan if _yanda(parcalar[k][0]) and parcalar[k][4] < 0.7]:
        ada, sira = {k}, [k]
        while sira:
            s, t = sira.pop()
            komsu = {(s + i, t + j) for i in (-1, 0, 1) for j in (-1, 0, 1)} & kalan - ada
            ada |= komsu
            sira += komsu
        if all(_yanda(parcalar[k][0]) for k in ada):
            return 0.0
    return sum(ayni) / len(ayni) if len(ayni) >= 12 else 1.0


def degisen(ilk, son) -> float:
    """Kadrajın ortasındaki, yani kişideki dokulu parçaların kaçı son karede değişmiş: 0-1. Kopyada 0'a yakındır."""
    orta = [n < 0.8 for x, _, a, _, n in _parcalar(ilk, son).values() if a >= 5 and not _yanda(x)]
    return sum(orta) / len(orta) if orta else 0.0


def kareleri_uret(sahneler: list[str], w: int, h: int, tohum: int, deneme: int, klasor: str, cihaz: str,
                   referans: str = "", denetci=None, son_kare: bool = False, foto: bool = False, yalniz=None,
                   eski: dict | None = None, sure: float = 0, kiyas: bool = False) -> dict:
    """denetci: otonom_denetci.denetci_yukle; metnine uymayan karenin önce yalnız kusuru düzeltilir, olmazsa kare baştan çizilir.
    None: yalnız benzerliğe bakılır. son_kare: yakın planların birkaç saniye sonrası da çizilir ("sonlar"); klip
    ikisinin arasını doldurur. foto: referans dizinin görseli değil, kahramanın fotoğrafıdır.
    yalniz: yalnız bu sahne ya da sahneler (0'dan sayılır) çizilir (otonom_yeniden, otonom_sadelestir). Ana görsel, portreler ve öteki sahneler
    eski'den, o videonun kare kaydından gelir: kahramanın yüzü ve giysisi değişmez.
    kiyas: tarifi sadeleşen sahnede eski kare de adaydır. Yeni tarife uyuyorsa hiç çizilmez; çizilen kare ancak bütün soruları geçer ve eski tarifin
    sorularında (yüz, el, kişi sayısı, ana nesne) eskisinden geri kalmazsa alınır. Hangi sahnenin nasıl bittiği "kiyas"ta döner.
    sure: programın açılışından sayılan, dışarıdan kesileceği saniye; 0 ise sınır yok."""
    import otonom_el
    import otonom_gercek
    import otonom_kimlik as kimlik
    import otonom_yazi
    from otonom_acik import acik_sorulari
    from otonom_kirik import kirik_sorulari
    from otonom_netlik import dokmeden
    from otonom_denetci import (GIYSILI, TEN, _anilan, _insan, _tarifi, ana_sorulari, boy_plani, cekim_sorusu, cift_sorulari, cok_gorunen, gerileyen, kayma_sorulari, kesince_bozulan, kusur, lamba_sorusu, notu,
                                elsiz_sorusu, onarim_metni, portre_orani, portre_sorulari, sahne_sorulari, son_kare_metinleri, yakin_plan, yerinde_duruyor, yan_portre_sorulari, yuz_onarim_metni,
                                yuz_kusur_sorulari, yuz_portre_sorulari)

    denet = None

    def yer_acarak(is_, birak: bool = True):
        """Kart doluysa önce boşta tutulan yer geri verilir; yetmezse gerçek fotoğraf modeli (7 GB) indirilir ve iş klein'in kareleriyle sürer. Klein'in
        bellek hatasını tutan yoktu, o ana kadar çizilen bütün kareler giderdi."""
        for tur in range(3):
            try:
                return is_()
            except Exception as exc:
                if not otonom_gercek.bellek_doldu(exc) or tur == 2 or tur == 1 and not (birak and gercek and not gercek.dustu):
                    raise
                print(f"[otonom_kareler] kart doldu{', gerçek fotoğraf modeli indiriliyor' if tur else ''}: {str(exc)[:160]}", flush=True)
            if tur:                     # hatanın tuttuğu ara sonuçlar ancak except'ten çıkınca silinir
                gercek.birak("kart belleği")
            otonom_gercek._bosalt(cihaz)

    def klein(*a):
        return yer_acarak(lambda: Sureli(ciz, "klein")(pipe, *a))

    def sor(gorsel, soru) -> list[float] | None:
        """Her sorunun puanı; soru yoksa ya da denetçi düştüyse None."""
        nonlocal denet
        if denet and soru:
            try:
                return yer_acarak(lambda: denet(gorsel, soru), birak=False)          # yarısı gerçek, yarısı klein'in kareleri olmasın
            except Exception as exc:        # kart belleği gibi bir hata işi durdurmaz: kalan kareler denetlenmeden çizilir
                print(f"[otonom_kareler] denetim durdu: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
                denet = None
        return None

    ikilenen = [False]                  # son incelenen karede ilk bakışta görünen bir kusur var mı (cok_gorunen)

    def incele(gorsel, soru) -> tuple[float, int | None]:
        """(karenin notu, geçemediği sorunun sırası ya da None)."""
        dogru = sor(gorsel, soru)
        ikilenen[0] = dogru is not None and cok_gorunen(dogru, soru)
        return (1.0, None) if dogru is None else (notu(dogru, soru)[0], kusur(dogru, soru))

    def geri_kalan(kare, i: int) -> str:
        """Yeni karenin eski tarifin sorularında eski kareden geri kaldığı yer; kalmıyorsa ""."""
        soru = [tuple(x) for x in eski["sorular"][i]]
        once, sonra = sor(eski_kareler[i], soru), sor(kare, soru)
        return "denetim" if once is None or sonra is None else gerileyen(once, sonra, soru)

    def yuze_getir(kare, i: int):
        """Yakın planda ya da yukarıdan çekimde uzak çizilmiş karenin kişiye doğru kesilmişi; gerekmiyorsa ya da kesince metne uymaz oluyorsa kendisi."""
        yukaridan = yuksek_aci(baslar[i], ozel[i], son)
        plan = ((boy_plani if yukaridan else yakin_plan)(baslar[i], ozel[i], ikinciler[i], nesneler[i])
                if getattr(denet, "kutular", None) and KADRAJ_ACIK and not ucunculer[i] else None)
        if plan is None:
            return kare
        try:
            yakin = (boydan_yaklastir(kare, denet.kutular, *plan) if yukaridan else
                     yaklastir(kare, _kadraj_no(tek_olcek(ozel[i], baslar[i]), baslar[i]), denet.kutular, *plan,
                               eller=getattr(denet, "eller", None) if eliyle_calisir(ozel[i]) else None))
            if yakin is None:
                return kare
            # "She walks from left to right" bacaklar kadrajdan çıkınca 0,80'den 0,05'e düşüyor: yürüyenin işi kesilmiş karede sorulmaz
            duran = yerinde_duruyor(baslar[i], ozel[i], ikinciler[i])
            bozulan = kesince_bozulan(denet, kare, yakin, [x for x in sorular[i + 1] if duran or x[0] != "eylem"])
        except Exception as exc:        # kart belleği gibi bir hata işi durdurmaz, kare çizildiği gibi kalır
            print(f"[otonom_kareler] Sahne {i + 1} yüze yaklaştırılamadı: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
            return kare
        print(f"[otonom_kareler] Sahne {i + 1} yüze yaklaştırıldı{f', vazgeçildi: {bozulan}' if bozulan else ''}", flush=True)
        return kare if bozulan else yakin

    os.makedirs(klasor, exist_ok=True)
    eski = eski or {}
    yalniz = {yalniz} if isinstance(yalniz, int) else set(yalniz or ())

    def sakli(yol: str, ad: str):
        """Eski videonun çizimi; yenisinin klasörüne de konur ki yeni kayıt tek başına yetsin."""
        from PIL import Image

        gorsel = Image.open(yol).convert("RGB")
        gorsel.save(os.path.join(klasor, f"{ad}.png"))
        return gorsel

    sahneler = cinsini_yaz([kir_sakalli_sac(yara_yaz(yalniz_biyik(tek_orgu(ic_hava(s))))) for s in sahneler])
    kahraman_metni, bas, ozel, son, yerler = yerlere_ayir(sahneler)
    ucunculer = ucuncu_ayir(sahneler)[1]
    ozel = [dokmeden(tek_an(o)) for o in ozel]
    ayrinti = [_kadraj_no(tek_olcek(o, bas), bas) == AYRINTI for o in ozel]
    # İkinci kişinin ve ana nesnenin tek görseli çizilir, geçtikleri sahnelere referans olur
    ikinciler = ikinci_ayir(sahneler)[1]
    ozel = [sayisini_yaz(yatan_ikinci(yatan_ikinci(o, i), u), i, u) for o, i, u in zip(ozel, ikinciler, ucunculer)]
    # Her sahnenin başında duran tarif. Yakın planda yalnız ikinci kişi varsa kahramanın yerine o geçer, referansı da kendi portresidir.
    baslar = [kahraman_metni if y else bas for y in yerler]
    tek_ikinci = [t if yalniz_ikinci(b, o, t) and not u else "" for b, o, t, u in zip(baslar, ozel, ikinciler, ucunculer)]
    disarida = [bakilan_ikinci(b, o, "" if t or u else i) for b, o, t, i, u in zip(baslar, ozel, tek_ikinci, ikinciler, ucunculer)]
    ozel, ikinciler = [x or o for x, o in zip(disarida, ozel)], ["" if x else i for x, i in zip(disarida, ikinciler)]
    baslar = [" ".join([t[:1].upper() + t[1:], *(_dunya(_cumleler(b)))]) if t else b for b, t in zip(baslar, tek_ikinci)]
    ozel = [iki_elle(b, o) for b, o in zip(baslar, ozel)]
    portreler, ikinciler = ikinciler, ["" if t else x for t, x in zip(tek_ikinci, ikinciler)]
    ucunculer = [u if i and not a else "" for u, i, a in zip(ucunculer, ikinciler, ayrinti)]
    for kisi in (ikinciler, ucunculer):
        ozel = [kahramani_adiyla(b, o, i) if i else o for b, o, i in zip(baslar, ozel, kisi)]
    # Başka yerin ilk sahnesi yeni yer olarak çizilir; aynı yerdeki sonraki sahneler o kareye bakar. Ayrıntı planı ve yalnız ikinci kişinin
    # göründüğü sahne sayılmaz: kahraman onda görünmez, ona bakan sonraki sahnede başka bir adam çizilirdi.
    kahramansiz = [a or bool(t) for a, t in zip(ayrinti, tek_ikinci)]
    # Sonradan yeniden çizilen sahne, aynı yerdeki sonraki sahneye de bakar: o yer videoda zaten görünüyor
    ilk_kez = [bool(y) and y not in {y2 for j, (y2, a) in enumerate(zip(yerler, kahramansiz)) if not a and (j < i or i in yalniz and j not in yalniz)}
               for i, y in enumerate(yerler)]
    yeni_yer = [ilk and not a for ilk, a in zip(ilk_kez, kahramansiz)]
    kalabalik = [bool(_kalabalik(o, b, t)[0]) for o, b, t in zip(ozel, baslar, ikinciler)]
    tarifler = nesne_ayir(sahneler)[1]
    nesneler = [_bakilan_nesne(t, o) for t, o in zip(asilisiz(tarifler, ozel), ozel)]
    ek = {t: ("ikinci", ikinci_prompt(t, son, filmin_yeri(bas, " ".join([*portreler, *ucunculer])))) for t in [*portreler, *ucunculer] if t} | {t: ("nesne", nesne_prompt(t, son, ustune_yatilir(t, ozel))) for t in nesneler if t}
    ana_nesne = next(filter(None, nesneler), "")
    ana_metin = ana_prompt(bas, ozel, son, ana_nesne, "second" if referans else "")
    ana_esya = ana_nesne if ana_nesne and not elde_tasinir(bas, ozel, ana_nesne) else ""
    sorular = [ana_sorulari(bas) + cift_sorulari(bas, "", ana_esya) + lamba_sorusu(bas) + cekim_sorusu(bas)] + [
        sahne_sorulari(b, o, t, n, son, u) + x + y + (lamba_sorusu(f"{b} {o}") + cekim_sorusu(" ".join(filter(None, (b, o, t, u, n)))) if _kadraj_no(o, b) != AYRINTI else [])
        for o, b, t, n, u, x, y in zip(ozel, baslar, ikinciler, nesneler, ucunculer, kirik_sorulari(ozel, tarifler, f"{bas} {son}"), acik_sorulari(nesneler, ozel))]
    # Son kare yalnız kişinin yakından göründüğü sahnede: yerin azı görünür, kamera dönünce gerisini model uydurur. Geniş planda yer zaten
    # kareyi doldurur ve son kare ilk karenin kopyası çıktı. Kalabalığın yüzleri iki karede tutmaz.
    bitis = {(i, j): m for i, (o, b, t) in enumerate(zip(ozel, baslar, ikinciler)) if son_kare and not kalabalik[i] and not tek_ikinci[i] and not ucunculer[i]
             and not _AKAN.search(" ".join(_cumleler(sahneler[i])[:-1])) and "outside the frame" in kadraj(tek_olcek(f"{o} {son}", bas), bas)
             for j, m in enumerate(son_kare_metinleri(b, o, son, t))}
    # Montlu ana görsele bakılınca mont adamın üstünde kalıyordu (28 Aralık): montu çıkan kişinin görseli bir kez de montsuz çizilir, o sahneler ona bakar.
    # montu_yok[i]: {tarifi: montsuz tarifi}
    # Yakın planda tek başına görünen ikinci kişi için de: "The shepherd boy takes off his parka ... Medium shot" parkalı portresine bakıyordu.
    montu_yok = [{} if a or kal else {x: acik for x, oteki in ([(y, "")] if y else [(_tarifi(b), i), (i, _tarifi(b))]) if x and (acik := montunu_al(x, oteki, o)) != x}
                 for a, kal, y, b, o, i in zip(ayrinti, kalabalik, tek_ikinci, baslar, ozel, ikinciler)]
    # Ana mekânın ilk sahnesi yeri karşıdan tanıtır, sonrakilerde kamera bir yana döner; aracın içinde başlayan film dönük başlar. Birkaç kişilik, melez ve minik kahraman denenmedi.
    dunyada = [not y for y in yerler]
    uygun = [YAN_ACIK and h > w and d and (any(dunyada[:i]) or onundeki(b, o) in _ARAC or bool(_HALATTA.search(o))) and not (a or t or kal or montu_yok[i] or yuksek_aci(b, o, son)) for i, (d, a, t, kal, b, o) in
             enumerate(zip(dunyada, ayrinti, tek_ikinci, kalabalik, baslar, ozel))]
    if not bas or COGUL.match(bas) or minik_olcek(bas, son) or melez_beden(bas):
        uygun = [False] * len(ozel)
    bakis = yan_bakislar(bas, ozel, uygun)
    onde = [onundeki(bas, o) if y else "" for o, y in zip(ozel, bakis)]
    # Sahnede yüzü görünenler, referans sırasıyla: {tarifi: metindeki adı}. Arkadan çekimde ve el ayrıntısında yüz yoktur; insan başlı melezin
    # uzun tarifi yüz cümlesine yer bırakmaz.
    kisiler = [{} if not kimlik.acik() or melez_beden(bas) or a or kal or _kadraj_no(tek_olcek(o, b), b) == 0 or _SIRTI_DONUK.search(o) else
               {x: ad for x, ad in ((t or _tarifi(bas), "the main character"), *((x, _yan_adi(x) if x else "") for x in (i, u))) if yuzu_olan(x, son)}
               for a, kal, o, b, t, i, u in zip(ayrinti, kalabalik, ozel, baslar, tek_ikinci, ikinciler, ucunculer)]
    # Şapkası ya da montu üstünden çıkan kişi o sahnede onsuz tarifiyle geçer, ayrı bir portre alır. sapkasiz: {onsuz tarifi: (tarifi, şapkanın adı, montsuz tarifi)}
    sapkasiz: dict[str, tuple[str, str, str]] = {}
    for n, (gorunen, o, i) in enumerate(zip(kisiler, ozel, ikinciler)):
        kisiler[n] = {}
        for x, ad in gorunen.items():
            acik = montu_yok[n].get(x, x)
            if (baslik := cikan_baslik(x, _tarifi(bas) if x == i else i, o)) and giysisiz(acik, baslik) == acik:
                baslik = ""
            if (acik := giysisiz(acik, baslik) if baslik else acik) != x:
                sapkasiz[acik] = x, baslik, montu_yok[n].get(x, "")
            kisiler[n][acik] = ad

    def yan_metni(i: int, yuzler=()) -> str:
        return postlu(sahne_promptu(yeri_resimde(esyasiz_yer(yana_donuk_yer(baslar[i]), onde[i])), _AY_ISIGI.sub(_gece_isigi, esyali_olay(bas, ozel[i], onde[i])), son, YAN_KIMLIK,
                                    ikinciler[i], nesneler[i], tuple(yuzler), ucunculer[i]), bool(_insan(baslar[i])))

    def sahne_metni(i: int, yuzler=()) -> str:
        yalniz, b, o = tek_ikinci[i], baslar[i], ozel[i]
        return postlu(sahne_promptu(b, o if yerler[i] or yalniz else arkada_ayni(b, o), son, YER_KIMLIK if ilk_kez[i] or yalniz else KIMLIK, ikinciler[i], nesneler[i],
                                    tuple(yuzler), ucunculer[i]), bool(_insan(b)))

    yan_metin = {i: yan_metni(i) for i, y in enumerate(bakis) if y}
    if yan_metin:
        # "Remove the clock restorer" kadını bırakıp duvardaki saati sildi: insan mesleğiyle değil "person" diye anılır
        silinen = "person" if _insan(bas) and _ad(bas) not in KISI else _kisa_ad(bas)
        durus = YUZER_DURUS if _uzuvsuz(bas, _YUZER) else DORT_AYAK_YAN if gercek_beden(bas) and _ad(bas) in _DOGRULAN and not _DIK_DURAN.search(_cumleler(bas)[0]) else "standing at a three-quarter angle" if gercek_beden(bas) else "facing the camera"        # karşıdan çizilen penguenin yüzü bozuktu
        portre = esya_yaz(YAN_PORTRE.format(_kisa_ad(bas), "seen at a three-quarter angle" if _esya_mi(bas) else durus), bas)
        # Giysinin adı yazılmayınca yağmurda ıslanan düz lacivert mayoya çizgi geldi, sonraki üç sahne de çizgili çıktı (29 Aralık)
        if _insan(bas) and (giydigi := _etegiyle(bas, _giydikleri(bas, False, True), True)):
            portre = portre.replace("the same colors and materials.", f"the same colors and materials: {_sirala(giydigi)}.")
        if _esya_mi(bas):           # tarif yazılmayınca kâğıt geminin kırmızı bayrağı portrede kayboldu
            portre = f"{portre} {_cumleler(bas)[0]}"
        yan_metin |= {"portre": postlu(portre, bool(_insan(bas))), "yer": BOS_YER.format(silinen)}
    onarim = {(i, n): m for i, soru in enumerate(sorular) for n, x in enumerate(soru)
              if denetci and not (i and (ucunculer[i - 1] or cogul(ikinciler[i - 1]))) and (m := onarim_metni(baslar[i - 1] if i else bas, x, ikinciler[i - 1] if i else ""))}
    fotodaki = (_cumleler(bas) or ["The main character"])[0]
    yuz_metin = {("portre", x): YUZ_PORTRE.format(tarif=yuz_tarifi(x[:1].upper() + x[1:]) + (basi_acik(x) if x in sapkasiz and sapkasiz[x][1] else "")) for y in kisiler for x in y}
    yuz_metin |= {("sahne", i): sahne_metni(i, y.values()) for i, y in enumerate(kisiler) if y} | {("yan", i): yan_metni(i, kisiler[i].values()) for i, y in enumerate(bakis) if y and kisiler[i]}
    yuz_metin |= {("onar", i, x): yuz_onarim_metni(x) for i, y in enumerate(kisiler) for x in y}
    yuz_metin |= {("montsuz", acik): montsuz_prompt(x, acik) for y in montu_yok for x, acik in y.items()}
    yuz_metin |= {("yazisiz",): otonom_yazi.SILME} if denetci and os.environ.get("MERT_YAZI_SIL", "1") != "0" else {}
    # Sonrakiler çizilmiş karenin düzeltmesidir, görünümü o kareden alır
    metinler = ([cizim_dili(m, son) for m in [postlu(f"{DIZI_KIMLIK} {ana_metin}", bool(_insan(bas))) if referans else ana_metin,
                                              *map(sahne_metni, range(len(ozel))), *[p for _, p in ek.values()]]]
        + list(bitis.values()) + list(yan_metin.values()) + list(onarim.values())
        + ([FOTO_PORTRE.format(fotodaki.rstrip("."), son)] if foto else []))
    SURELER["açılış"] = time.monotonic() - BASLADI
    kodlar = Sureli(promptlari_kodla, "modeller")([tabela_resmi(yas_sayisi(m)) for m in [*metinler, *yuz_metin.values()]], cihaz)
    kodlar, yuz_kod = kodlar[:len(metinler)], dict(zip(yuz_metin, kodlar[len(metinler):]))
    foto_kod = kodlar.pop() if foto else None
    onarim = dict(zip(onarim, kodlar[len(kodlar) - len(onarim):])) | {(k[1] + 1, ("yuz", k[2])): x for k, x in yuz_kod.items() if k[0] == "onar"}
    bitis = dict(zip(bitis, kodlar[1 + len(ozel) + len(ek):]))
    yan_kod = dict(zip(yan_metin, kodlar[1 + len(ozel) + len(ek) + len(bitis):]))
    gc.collect()
    duz = [gercek_sozu(*x) for x in zip(baslar, ozel, [son] * len(ozel), ikinciler, ucunculer, nesneler)]
    hayvanlar = [[y for y in (ikinciler[i], ucunculer[i]) if y and not _insan(y)] if _insan(x) else [] for i, x in enumerate(baslar)]
    # Hayvanın görünmediği el kırpığı onu anmayan metinle çizilir
    elde_yok = {i: gercek_sozu(baslar[i], hayvansiz(ozel[i], x), son, *("" if y in x else y for y in (ikinciler[i], ucunculer[i])), nesneler[i])
                for i, x in enumerate(hayvanlar) if x}
    # Gerçekçi tarzda referanssız kareleri baştan, ötekileri klein'den sonra bir kez daha çizen model (otonom_gercek)
    aletsiz_son = otonom_gercek.aletsiz(son, True)
    gercek = Sureli(otonom_gercek.hazirla, "modeller")(son, {"ana": tabela_resmi(otonom_gercek.aletsiz(ana_metin.replace(son, aletsiz_son))), "yuz": otonom_gercek.YUZ_METNI.format(tarif="", son=aletsiz_son)}
                                   | {("ek", t): tabela_resmi(p) for t, (_, p) in ek.items()}
                                   | {("portre", x): YUZ_FOTO.format(tarif=yuz_tarifi(x[:1].upper() + x[1:])) for y in kisiler for x in y}
                                   | {("kisi", x): otonom_gercek.YUZ_METNI.format(tarif=yuz_tarifi(x[:1].upper() + x[1:]), son=aletsiz_son) for y in kisiler for x in y}
                                   | {("el", i): otonom_gercek.el_metni(x, son) for i, x in enumerate(duz) if any(y and _insan(y) for y in (tek_ikinci[i] or baslar[i], ikinciler[i], ucunculer[i]))}
                                   | {("el_yalniz", i): otonom_gercek.el_metni(x, son) for i, x in elde_yok.items()}
                                   | {("sahne", i): x for i, x in enumerate(duz)}, cihaz)
    pipe = Sureli(cizici_yukle, "modeller")(cihaz)
    olcer = Sureli(olcer_yukle, "modeller")(cihaz)
    if hasattr(gercek, "_ciz"):
        gercek._ciz = Sureli(gercek._ciz, "gerçek fotoğraf")

    def olc(*a):
        return yer_acarak(lambda: olcer(*a))

    denet = Sureli(denetci, "modeller")(cihaz) if denetci else None
    denet = denet and Sureli(denet, "denetçi")
    yazi_bul, silinen_yazi = None, [0, 0]
    if denet and ("yazisiz",) in yuz_kod:
        try:
            yazi_bul = otonom_yazi.bulucu_yukle()
        except Exception as exc:        # inmediyse kareler eskisi gibi kalır
            print(f"[otonom_kareler] uydurma yazı aranmayacak: {type(exc).__name__}: {str(exc)[:160]}", flush=True)

    def yazisiz(kare, metin: str, ad: str, tohumu: int):
        """Kare, modelin kendiliğinden yazdığı harfler olmadan (otonom_yazi); yazı isteyen sahnede olduğu gibi."""
        if not yazi_bul or otonom_yazi.istenir(metin):
            return kare
        try:
            yeni, silindi, kalan = otonom_yazi.sil(kare, yazi_bul, lambda g: sor(g, otonom_yazi.SORULAR),
                                                        lambda parca, j: rengi_koru(klein(yuz_kod["yazisiz",], *parca.size, tohumu + j, cihaz, [parca]), parca))
        except Exception as exc:
            print(f"[otonom_kareler] {ad}: uydurma yazı silinemedi: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
            return kare
        if silindi or kalan:
            silinen_yazi[:] = silinen_yazi[0] + silindi, silinen_yazi[1] + kalan
            print(f"[otonom_kareler] {ad}: {silindi} uydurma yazı silindi{f', {kalan} kaldı' if kalan else ''}", flush=True)
        return yeni

    def portre_ciz(kod, tarif: str, soru: list, ad: str, bakilan=None):
        """Tohum tariften: aynı kişi ve aynı nesne dizinin sonraki bölümünde de aynı çizilir. Kusuru geçtiği bütün sahnelere kopyalanır,
        kusurluysa sıradaki tohumla baştan çizilir."""
        gorsel, en = None, -1.0
        for j in range(deneme):
            aday = (gercek and not bakilan and gercek.ciz(("ek", tarif), w, h, zlib.crc32(tarif.encode()) + j)
                    or klein(kod, w, h, zlib.crc32(tarif.encode()) + j, cihaz, bakilan))
            puan, kusurlu = incele(aday, soru)
            if gorsel is None or kusurlu is None or puan > en:
                gorsel, en = aday, puan
            if kusurlu is None:
                break
            print(f"[otonom_kareler] Portre {ad}, {j + 1}. deneme: not {puan:.2f}, kusur: {soru[kusurlu][0]}", flush=True)
        gorsel.save(os.path.join(klasor, f"{ad}.png"))
        return gorsel

    def yuz_portresi(kod, tarif: str, kaynak, ad: str) -> dict | None:
        """{"gorsel", "yol", "yuz": yüzün izi, "plastik": teni düzelmedi mi}. Kaynaktaki yüze benzeyen ve tarifine uyan ilk çizim, yoksa benzeyenlerin en iyisi; hiçbiri benzemiyorsa None."""
        if not (asil := next(iter(yuz_puani(kaynak)), None)):
            return None
        en, soru = None, yuz_portre_sorulari(tarif) + ([("cikan", GIYSILI.format(_anilan(tarif), f"a {sapkasiz[tarif][1]}"), False)] if tarif in sapkasiz and sapkasiz[tarif][1] else [])
        for j in range(deneme):
            aday = klein(kod, kimlik.PORTRE, kimlik.PORTRE, zlib.crc32(tarif.encode()) + 40 + j, cihaz, [kimlik.yuz_kirp(kaynak, asil)])
            if gercek and not foto:         # Mert'in fotoğrafındaki kişinin yüzü yalnız fotoğrafından gelir
                aday = gercek.dokun(aday, ("portre", tarif), 40 + j)
            yuz = next(iter(yuz_puani(aday)), None)
            benzer = kimlik.benzerlik(yuz, asil) if yuz and yuz["boy"] >= 0.2 else -1.0
            puan, kusurlu = incele(aday, soru)
            print(f"[otonom_kareler] Yüz portresi {ad}, {j + 1}. deneme: asıl yüze benzerlik {benzer:.2f}, not {puan:.2f}, kusur: {soru[kusurlu][0] if kusurlu is not None else 'yok'}", flush=True)
            if benzer < kimlik.PORTRE_KABUL or kusurlu is not None and soru[kusurlu][0] == "cikan":
                continue
            if en is None or (kusurlu is None, benzer) > en[0]:
                en = (kusurlu is None, benzer), aday, yuz, kusurlu is not None and soru[kusurlu][0] == "ten"
            if kusurlu is None:
                break
        if en is None:
            return None
        yol = os.path.join(klasor, f"yuz_{ad}.png")
        en[1].save(yol)
        return {"gorsel": en[1], "yol": yol, "yuz": en[2], "plastik": en[3]}

    def sakli_yuz(x: dict, ad: str) -> dict | None:
        gorsel = sakli(x["yol"], f"yuz_{ad}")
        yuz = next(iter(yuz_puani(gorsel)), None)
        return yuz and {"gorsel": gorsel, "yol": os.path.join(klasor, f"yuz_{ad}.png"), "yuz": yuz, "plastik": bool(x.get("plastik"))}

    def gorunen_yuzler(kare, en_kucuk: float) -> list[dict]:
        try:
            return [y for y in yuz_puani(kare) if y["boy"] >= en_kucuk]
        except Exception as exc:
            print(f"[otonom_kareler] yüz ölçülemedi: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
            return []

    def gercege(kare, ad, tohumu: int):
        """Karenin gerçek fotoğraf hâli. Mert'in fotoğrafıyla oynayan filmde kişinin yüzü fotoğraftan gelen hâliyle kalır."""
        yeni = gercek.dokun(kare, ad, tohumu)
        for y in gorunen_yuzler(kare, otonom_gercek.YUZ_OKUNUR)[:otonom_gercek.YUZ_EN_COK] if foto and yuz_puani and yeni is not kare else []:
            yer = otonom_gercek.yuz_yeri(y["kutu"], *kare.size)
            yeni = otonom_gercek.yuzu_koy(yeni, kare.crop(yer), yer, y["kutu"])
        return yeni

    def yakin_yuzler(kare, i: int) -> list[tuple[dict, object]]:
        """Yakından çizilecek yüzler, her biri kendi kişisinin metniyle. Karede sahnenin kişilerinden çok yüz varsa yalnız portresine benzeyen o kişidir,
        ötekiler geçenlerdir. Yüz bulucu köpeği, tilkiyi insanla aynı puanla yüz sayar: hayvanlı sahnede yüzün insan olup olmadığı denetçiye sorulur,
        sorulamazsa tanınmayan yüze dokunulmaz."""
        gorunen, sahnede = gorunen_yuzler(kare, otonom_gercek.YUZ_OKUNUR), list(kisiler[i])
        hayvan = bool((_HAYVAN_ADI | YAVRU | _YARATIKLAR | {"animal", "creature"}) & {
            x.removesuffix("s") for x in re.findall(r"[a-z]+", " ".join((baslar[i], ozel[i], ikinciler[i], ucunculer[i])).lower())})
        if hayvan and denet:
            try:
                gorunen = [y for y in gorunen if yer_acarak(lambda y=y: denet(kimlik.yuz_kirp(kare, y), [("insan", INSAN_MI, True)]), birak=False)[0] >= INSAN_ESIK]
                hayvan = False
            except Exception as exc:
                print(f"[otonom_kareler] yüzün insan olduğu sorulamadı: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
        yalniz_onlar = not hayvan and len(gorunen) <= len(sahnede)
        portreli = [x for x in sahnede if x in yuzler] or list(yuzler)
        kim = {id(e[0]): x for x, e in zip(portreli, kimlik.eslestir(gorunen, [yuzler[x]["yuz"] for x in portreli])) if e and (yalniz_onlar or e[1] >= otonom_gercek.TANIDIK)}
        kalan, adsiz = [y for y in gorunen if id(y) not in kim], [x for x in sahnede if x not in yuzler]
        if yalniz_onlar and len(kalan) == len(adsiz) == 1:          # portresi çizilemeyen kişi
            kim[id(kalan[0])] = adsiz[0]
        fotolu = {x for x, ad in adlar.items() if foto and ad.startswith("kahraman")}
        return [(y, ("kisi", kim[id(y)]) if id(y) in kim else "yuz") for y in gorunen if (id(y) in kim or not hayvan) and kim.get(id(y)) not in fotolu]

    yargicsiz = False

    def yakin_eller(kare, i: int, tohumu: int):
        """Düzgün olmayan eller yakından, düzelene kadar yeniden çizilir: Susuz Göçebe'nin on eli de yapışık parmaklıydı (Mert, 29 Aralık: "her an
        bakılsın düzgün değilse gene yapılsın"). Çizilen karede el eskisi kadar sayılmıyorsa eski kare kalır. Yargıç inemediyse ele
        dokunulmaz: bir denemede yatakta duran yumruğun üstüne yüz çizildi, onu yalnız yargıç eledi."""
        nonlocal yargicsiz
        if ("el", i) not in gercek.kod or not (bul := getattr(denet, "eller", None)) or (yargicsiz := not otonom_el.hazir()):
            return kare
        onceki = gercek.el
        try:
            eller, yerler = bul(kare), None

            def metni(yer):
                """Hayvan kırpıkta yoksa ya da yalnız ucu görünüyorsa metni onu anmaz; nerede olduğu bilinmiyorsa anar."""
                nonlocal yerler
                if ("el_yalniz", i) not in gercek.kod or not getattr(denet, "kutular", None):
                    return "el", i
                if yerler is None:
                    yerler = [k for x in hayvanlar[i] for p, k in denet.kutular(kare, f"a {_adi(x)}.") if p >= 0.25]
                kirpik = (yer[2] - yer[0]) * (yer[3] - yer[1])
                payi = max((max(0, min(k[2], yer[2]) - max(k[0], yer[0])) * max(0, min(k[3], yer[3]) - max(k[1], yer[1])) / kirpik for k in yerler), default=1)
                return "el" if payi >= HAYVAN_PAYI else "el_yalniz", i

            yeni = gercek.elleri_ciz(kare, eller, metni, tohumu, olc, otonom_el.puan)
            if yeni is kare or len(bul(yeni)) == len(eller):
                return yeni
        except Exception as exc:        # el düzeltmesi düşerse kare eskisi gibi sürer
            print(f"[otonom_kareler] eller yakından çizilemedi: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
        gercek.el = onceki
        return kare

    def yuz_farki(kare, kimler) -> tuple[str, float]:
        """(portresine en az benzeyen kişinin tarifi, benzerliğinin sınırdan ne kadar aşağıda olduğu); hepsi tutuyorsa ya da yüz okunmuyorsa ("", 0)."""
        gorunen = gorunen_yuzler(kare, kimlik.EN_KUCUK)
        if len(kimler) == 1:            # yandan görünen kahramanın yerine arkadan geçenin yüzü ölçülmesin
            gorunen = gorunen[:1]
        eslesen = kimlik.eslestir([y for y in gorunen if y["donuk"] <= kimlik.DONUK], [yuzler[x]["yuz"] for x in kimler])
        fark, kim = max(((kimlik.KABUL - y[1], x) for x, y in zip(kimler, eslesen) if y), default=(0.0, ""))
        return (kim, fark) if fark > 0 else ("", 0.0)

    def taninan(kare, kimler) -> bool:
        """Kahramanın yüzü okunuyor ve portresine benziyor mu? Yandan ya da eğik yüz okunmaz, tanınmış sayılmaz."""
        gorunen = [y for y in gorunen_yuzler(kare, kimlik.EN_KUCUK) if y["donuk"] <= kimlik.DONUK]
        eslesen = kimlik.eslestir(gorunen, [yuzler[x]["yuz"] for x in kimler])
        return bool(eslesen and eslesen[0] and eslesen[0][1] >= kimlik.KABUL)

    def oyuncak_ten(kare, kimler) -> bool:
        """Büyük görünen yüzlerden birinin teni oyuncak gibi parlak ve pürüzsüz mü? Kişilerden birinin tarifi öylesini istiyorsa ya da
        portresi hiçbir denemede düzelmediyse bakılmaz: aynı portreye bakan yeni deneme de öyle çıkar."""
        if not denet or any(TEN not in yuz_kusur_sorulari(x) or yuzler[x]["plastik"] for x in kimler):
            return False
        return any(incele(kimlik.yuz_kirp(kare, y, 1.7), [TEN])[1] is not None for y in gorunen_yuzler(kare, kimlik.TEN_OKUNUR)[:len(kimler)])

    eski_ek, eski_yuz = {x["tarif"]: x["yol"] for x in eski.get("portreler") or []}, {x["tarif"]: x for x in eski.get("yuzler") or []}
    ek_gorsel = {tarif: sakli(eski_ek[tarif], f"{tur}_{n:02d}") if tarif in eski_ek else
                 portre_ciz(kod, tarif, ana_sorulari(tarif) if tur == "ikinci" else portre_sorulari(tarif) + elsiz_sorusu(tarif), f"{tur}_{n:02d}")
                 for n, ((tarif, (tur, _)), kod) in enumerate(zip(ek.items(), kodlar[1 + len(ozel):]))}
    for n, (tarif, (tur, _)) in enumerate(ek.items()):         # şişenin etiketindeki uydurma harfler referansla bütün sahnelere geçer
        if tur != "ikinci" and tarif not in eski_ek and (temiz := yazisiz(ek_gorsel[tarif], tarif, f"{tur} görseli", tohum + 70 + n)) is not ek_gorsel[tarif]:
            ek_gorsel[tarif] = temiz
            temiz.save(os.path.join(klasor, f"{tur}_{n:02d}.png"))
    nesne_ref = [ek_gorsel[ana_esya]] if ana_esya else []
    kahraman = None
    if referans and not eski:
        from PIL import Image, ImageOps

        kahraman = ImageOps.exif_transpose(Image.open(referans)).convert("RGB")     # belge olarak gelen telefon fotoğrafı yan durur
        if foto:
            kahraman = portre_ciz(foto_kod, fotodaki, ana_sorulari(fotodaki), "kahraman", [kahraman])
    yuzler, yuz_puani = {}, None
    adlar: dict[str, str] = {}
    for x in sorted(dict.fromkeys(x for y in kisiler for x in y), key=lambda x: x in sapkasiz):       # başı açık portre asıl portresinden sonra çizilir
        asil = sapkasiz[x][0] if x in sapkasiz else x
        adlar[x] = ("kahraman" if asil == _tarifi(bas) else adlar.get(asil, f"ikinci_{len(adlar):02d}")) + "_acik" * (x in sapkasiz)
    if adlar:
        try:
            yuz_puani = kimlik.kiyas_yukle()
        except Exception as exc:        # dosyası inmediyse kareler yüz portresi olmadan, eskisi gibi çizilir
            print(f"[otonom_kareler] yüzler ölçülmeyecek: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
    ana, en, bozuk = sakli(eski["ana"], "ana") if eski else None, -1.0, None
    for j in range(0 if eski else deneme):
        # Çizilen kare kusurluysa sıradaki deneme onu düzeltir, o da olmazsa kare başka tohumla baştan çizilir
        kaynak = ana if j % 2 and (0, bozuk) in onarim else None
        bakilan = [kahraman, *nesne_ref] if kahraman else nesne_ref
        aday = gercek.ciz("ana", w, h, tohum + j) if gercek and not (kaynak or bakilan) else None
        if aday is None:
            aday = (rengi_koru(klein(onarim[0, bozuk], w, h, tohum + j, cihaz, [kaynak]), kaynak) if kaynak else
                    klein(kodlar[0], w, h, tohum + j, cihaz, bakilan or None))
            aday = gercege(aday, "ana", tohum + j) if gercek else aday
        if kaynak and (renk := renk_orani(aday, kaynak)) > RENK_ONARIM:
            print(f"[otonom_kareler] Ana kare, {j + 1}. deneme (düzeltme): renk {renk:.2f} kat yayıldı, elendi", flush=True)
            continue
        # Dizide mekân değiştiği için alt sınır aranmaz; yalnız eski görselin kopyası yeniden çizilir
        if kahraman is not None and olc(kahraman, [aday])[0] >= KABUL[1]:
            ana = ana or aday
            continue
        puan, kusurlu = incele(aday, sorular[0])
        puan -= 1.01 * ikilenen[0]
        if bozuk is None or kusurlu is None or puan > en:
            ana, en, bozuk = aday, puan, kusurlu
        if kusurlu is None:
            break
    ana = ana if eski else yazisiz(ana, bas, "Ana kare", tohum + 80)
    ana_yol, bozuk_ana = os.path.join(klasor, "ana.png"), bozuk
    ana.save(ana_yol)
    montsuz: dict[tuple[str, str], object] = {}

    def montsuz_gorsel(x: str, acik: str):
        """Kişinin montunu çıkarmış görseli; montu bütün denemelerde üstünde kalırsa None, sahne eskisi gibi montlu görsele bakar."""
        if (x, acik) not in montsuz:
            montsuz[x, acik], kaynak = None, ek_gorsel.get(x, ana)
            giysi = next((m for m in re.findall(r"\b(?:jacket|parka|blazer|cardigan|cloak|cape)\b", x, re.I) if not re.search(rf"\b{m}\b", acik, re.I)), "coat")
            soru = [("cikan", GIYSILI.format(_anilan(x) or _ad(x), f"a {giysi}"), False)]
            for j in range(deneme):
                aday = rengi_koru(klein(yuz_kod["montsuz", acik], w, h, tohum + 80 + j, cihaz, [kaynak]), kaynak)
                puan, kusurlu = incele(aday, soru)
                if kusurlu is None:
                    montsuz[x, acik] = aday
                    aday.save(os.path.join(klasor, f"montsuz_{len(montsuz) - 1:02d}.png"))
                    break
                print(f"[otonom_kareler] Montsuz görsel, {j + 1}. deneme: mont üstünde kaldı ({puan:.2f})", flush=True)
        return montsuz[x, acik]

    if adlar and yuz_puani:
        try:
            for x, ad in adlar.items():
                asil = sapkasiz[x][0] if x in sapkasiz else x
                kaynak = yuzler[asil]["gorsel"] if asil in yuzler else ek_gorsel.get(asil, ana)
                if x in sapkasiz and sapkasiz[x][2]:
                    kaynak = montsuz_gorsel(asil, sapkasiz[x][2]) or kaynak
                if gercek and not eski and asil not in yuzler and not (foto and ad == "kahraman"):
                    # Portre bu yüzden kırpılır: karede 80 piksel olan yüz önce yakından çizilir. Sahneler de bu görsele bakar
                    kaynak = gercek.yuzleri_ciz(kaynak, [(y, ("kisi", x)) for y in yuz_puani(kaynak)[:1]], tohum)
                    if asil in ek_gorsel:
                        ek_gorsel[asil] = kaynak
                        kaynak.save(os.path.join(klasor, f"{ek[asil][0]}_{list(ek).index(asil):02d}.png"))
                    else:
                        ana = kaynak
                        ana.save(ana_yol)
                if portre := (sakli_yuz(eski_yuz[x], ad) if x in eski_yuz else yuz_portresi(yuz_kod["portre", x], x, kaynak, ad)):
                    yuzler[x] = portre
        except Exception as exc:        # indirme ya da kart belleği hatası işi durdurmaz: kareler yüz portresi olmadan, eskisi gibi çizilir
            print(f"[otonom_kareler] yüz portresi çizilemedi: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
            yuzler = {}
    yanlar = {}
    if yan_kod:
        # Boş yerde kahraman kalmışsa ya da portre başkasıysa sahneler eskisi gibi ana görselden çizilir
        kim = _ad_obegi(bas)
        kim = "a person" if silinen == "person" else kim[:1].lower() + kim[1:]
        yanlar = {ad: sakli(yol, f"yan_{ad}") for ad, yol in (eski.get("yanlar") or {}).items()}
        for ad, soru in (("portre", sorular[0] + yan_portre_sorulari(bas)), ("yer", [("bos", f"Can you see {kim} in this image?", False)])):
            for j in range(0 if eski else YAN_DENEME):
                aday = klein(yan_kod[ad], w, h, tohum + 60 + j, cihaz, [ana])
                puan, kusurlu = incele(aday, soru)
                if kusurlu is None:
                    yanlar[ad] = rengi_koru(aday, ana) if ad == "yer" else aday
                    yanlar[ad].save(os.path.join(klasor, f"yan_{ad}.png"))
                    break
                print(f"[otonom_kareler] Yan bakışın {ad} görseli, {j + 1}. deneme: not {puan:.2f}, kusur: {soru[kusurlu][0]}", flush=True)
        if len(yanlar) < 2:
            bakis = [""] * len(ozel)
    en_uzun, sigmayan, videoda = 0.0, set(), [0] * 4

    def sonraki(i: int) -> int:
        """Bu sahneden sonra çizilecek sahne sayısı."""
        return sum(n > i for n in yalniz) if yalniz else len(ozel) - i - 1

    def yetisir(kalan: int) -> bool:
        return not sure or time.monotonic() - BASLADI + en_uzun * kalan < sure - SURE_PAYI

    def vakit_var(i: int) -> bool:
        """En uzun süren deneme kadar bir deneme daha yapılırsa kalan sahnelerin her birine de bir deneme kalıyor mu? Süre dolunca program dışarıdan
        kesiliyor ve çizilmiş bütün kareler çöpe gidiyordu: video o zaman kareleri olmadan, her klibi öncekinin son karesinden sürerek çizilir."""
        kalan = 1 + sonraki(i)
        if yetisir(kalan):
            return True
        if i not in sigmayan:
            print(f"[otonom_kareler] Sahne {i + 1}: süre daralıyor, kalan {kalan} sahneye yer bırakılıyor", flush=True)
        sigmayan.add(i)
        return False

    kareler, sonlar, puanlar, notlar, yaklasan, donuk, gecmeyen, adresler = [], [], [], [], [], [], [], {}
    if yalniz:
        for i in (i for i, x in enumerate(yeni_yer) if x and i not in yalniz):
            adresler[yerler[i]] = sakli(eski["kareler"][i], f"sahne_{i:02d}")
        for yer in {yerler[n] for n in yalniz} - {"", *adresler}:           # bu sahneyle tanıtılan yer sonrakilerde de var
            ayni_yer = next((i for i, y in enumerate(yerler) if y == yer and i not in yalniz and not kahramansiz[i]), None)
            if ayni_yer is not None:
                adresler[yer] = sakli(eski["kareler"][ayni_yer], f"sahne_{ayni_yer:02d}")
    eski_kareler = {i: sakli(eski["kareler"][i], f"eski_{i:02d}") for i in sorted(yalniz) if kiyas}
    kiyaslar: dict[int, str] = {}

    def eskisi_kalsin(i: int, **degisen) -> None:
        kare = sakli(eski["kareler"][i], f"sahne_{i:02d}")
        kareler.append(os.path.join(klasor, f"sahne_{i:02d}.png"))
        for liste, ad in ((sonlar, "sonlar"), (puanlar, "benzerlik"), (yaklasan, "yaklasan"), (donuk, "donuk"), (gecmeyen, "gecmeyen"), (notlar, "uyum")):
            liste.append(degisen.get(ad, eski[ad][i]) if ad != "sonlar" else None)
        if i in yalniz and yeni_yer[i]:
            adresler[yerler[i]] = kare

    for i, kod in enumerate(kodlar[1:1 + len(ozel)]):
        if yalniz and i not in yalniz:
            eskisi_kalsin(i)
            continue
        adaylar, yandan, p, n, kusurlar, bozuk, islem = [], [], [], [], [], None, []
        montlar = {x: g for x, acik in montu_yok[i].items() if (g := montsuz_gorsel(x, acik)) is not None}
        bakilan = montlar.get(tek_ikinci[i], ek_gorsel[tek_ikinci[i]]) if tek_ikinci[i] else adresler.get(yerler[i]) or montlar.get(_tarifi(baslar[i]), ana)
        kisi_gorsel = ek_gorsel | {x: g for x, g in montlar.items() if x in ek_gorsel}
        oranlar = [(t, o(baslar[i], t)) for t, o in ((ikinciler[i], portre_orani), (ucunculer[i], portre_orani), (nesneler[i], esya_orani)) if t]
        referanslar = [bakilan] + [kucult(kisi_gorsel[t], o) if o < 1 and OLCEK_ACIK and not ayrinti[i] else kisi_gorsel[t] for t, o in oranlar]
        # Yer değişince, ikinci kişi ya da kalabalık kadraja girince tam kadraj benzerliği kahraman aynıyken de düşer (0,14-0,21 ve
        # 0,10-0,27): alt sınır aranmaz. Aranınca kucağında köpek olan doğru kare dört kez çizildi ve köpeğin en az göründüğü aday öne
        # geçiyordu. Tarifi olmayan hayvanın portresi de yoktur: köpeğe su döken çocuğun dört doğru karesi 0,13-0,24 ile elendi (dazzpn08, 1 Ocak).
        sinir = AYRINTI_KABUL if ayrinti[i] else (0.0, KABUL[1]) if yeni_yer[i] or portreler[i] or kalabalik[i] or giren_hayvan(bas, ozel[i]) else KABUL
        benzer = [bakilan] + [kisi_gorsel[t] for t in (ikinciler[i], ucunculer[i]) if t and not ayrinti[i]]
        gecti = False
        # Portrelerden biri eksikse hiçbiri verilmez: metin hepsini sırasıyla anar
        portreli = [yuzler[x] for x in kisiler[i]] if kisiler[i] and all(x in yuzler for x in kisiler[i]) else []
        referanslar += [x["gorsel"] for x in portreli]
        kod, yan = (yuz_kod["sahne", i], yuz_kod.get(("yan", i))) if portreli else (kod, yan_kod.get(i))
        yan_ref = [yanlar["portre"], *referanslar[1:], yan_kesim(yanlar["yer"], bakis[i])] if bakis[i] else []
        if kiyas:
            # Geçmeyen iş ya da eşya sade tarifte hiç sorulmuyorsa kapanmış sayılmaz: soruyu tariften düşürmek kareyi düzeltmez
            if (takilan := eski["gecmeyen"][i]) in ("eylem", "nesne", "cift") and not any(x[0] == takilan for x in sorular[i + 1]):
                print(f"[otonom_kareler] Sahne {i + 1}: sade tarif {takilan} sorusunu düşürüyor, eski kare kaldı", flush=True)
                eskisi_kalsin(i)
                kiyaslar[i] = "sorulmuyor"
                continue
            puan, kusurlu = incele(eski_kareler[i], sorular[i + 1])
            if (denet and kusurlu is None and not (portreli and yuz_farki(eski_kareler[i], kisiler[i])[0])
                    and (yeni_yer[i] or kahramansiz[i] or renk_orani(eski_kareler[i], bakilan) <= RENK_KABUL)):
                print(f"[otonom_kareler] Sahne {i + 1}: eski kare sade tarife uyuyor (not {puan:.2f}), yeniden çizilmedi", flush=True)
                eskisi_kalsin(i, gecmeyen="", uyum=round(puan, 3))
                kiyaslar[i] = "ayni"
                continue
        t_deneme = time.monotonic()
        for j in range(deneme):
            en_uzun = max(en_uzun, time.monotonic() - t_deneme)
            if j and not vakit_var(i):
                break
            t_deneme = time.monotonic()
            en, tohumu = n.index(max(n)) if n else 0, tohum + 100 * i + j
            # Yüzü düzeltmek kimliği tutturur ama bakışı kameraya çevirir, ağlayan ya da bağıran yüzü dondurur: önce başka tohumlar denenir
            sira = j == deneme - 1 if isinstance(bozuk, tuple) else j % 2
            kaynak = adaylar[en] if sira and (i + 1, bozuk) in onarim else None
            yandan.append(yandan[en] if kaynak else bool(yan_ref) and j < YAN_DENEME)
            asil = [yuzler[bozuk[1]]["gorsel"]] if kaynak and isinstance(bozuk, tuple) else []
            adaylar.append(rengi_koru(klein(onarim[i + 1, bozuk], w, h, tohumu, cihaz, [kaynak, *asil]), kaynak) if kaynak
                           else klein(yan if yandan[-1] else kod, w, h, tohumu, cihaz, yan_ref if yandan[-1] else referanslar))
            if gercek:
                once, ham = gercek.sayilar(), adaylar[-1]
                adaylar[-1] = elsiz = gercege(ham, ("sahne", i), tohumu)
                if vakit_var(i):
                    adaylar[-1] = yakin_eller(elsiz, i, tohumu)
                if yuz_puani:
                    adaylar[-1] = gercek.yuzleri_ciz(adaylar[-1], yakin_yuzler(adaylar[-1], i), tohumu, ilk=otonom_gercek.degiseni_tasi(ham, elsiz, adaylar[-1]))
                islem.append([x - y for x, y in zip(gercek.sayilar(), once)])
            p.append(max(olc(g, adaylar[-1:])[0] for g in benzer))
            # Yeni yerin ve ayrıntının rengi ana kareninkine benzemek zorunda değildir
            renk = 0.0 if yeni_yer[i] or kahramansiz[i] else renk_orani(adaylar[-1], bakilan)
            artis = renk_orani(adaylar[-1], kaynak) if kaynak else 0.0
            iz = (f"[otonom_kareler] Sahne {i + 1}, {j + 1}. deneme{f' (düzeltme, renk {artis:.2f} kat)' if kaynak else ''}: benzerlik {p[-1]:.2f}, "
                  f"ana kareye göre renk {renk:.2f}")
            # Benzerliği düşük kare de sorulur: elenince hepsi denetlenmeden kalıyor, videoya "metne uyum -1.0" ile biri giriyordu (1 Ocak)
            dusuk = p[-1] < sinir[0]
            if not dusuk and not kabul(p[-1], sinir) or artis > RENK_ONARIM:
                n.append(-9.0)
                kusurlar.append("benzerlik")
                print(f"{iz}, elendi", flush=True)
                continue
            puan, kusurlu = incele(adaylar[-1], sorular[i + 1])
            kaba = ikilenen[0]
            benzemeyen, fark = yuz_farki(adaylar[-1], kisiler[i]) if portreli else ("", 0.0)
            oyuncak = bool(portreli) and kusurlu is None and not benzemeyen and renk <= RENK_KABUL and oyuncak_ten(adaylar[-1], kisiler[i])
            kusurlar.append(sorular[i + 1][kusurlu][0] if kusurlu is not None else "renk" if renk > RENK_KABUL else "yuz" if benzemeyen else "ten" if oyuncak else "")
            print(f"{iz}, not {puan:.2f}, kusur: {kusurlar[-1] or 'yok'}{f', yüz sınırın {fark:.2f} altında' if benzemeyen else ''}", flush=True)
            puan = max(0.0, puan - (0.3 if oyuncak else fark))
            if kusurlu is None and (benzemeyen or oyuncak):
                kusurlu = ("yuz", benzemeyen) if benzemeyen else "ten"          # oyuncak gibi yüz düzeltilmez, başka tohumla çizilir
            if dusuk and (kusurlu is not None or renk > RENK_KABUL or not (portreli and taninan(adaylar[-1], kisiler[i]))):
                kusurlar[-1] = kusurlar[-1] or "benzerlik"
                # Benzerliği tutan her kareden sonra gelir; aralarından metne en çok uyan, eşitlikte ana kareye en çok benzeyen seçilir
                n.append(puan - 3.03 + max(0.0, p[-1]) / 1000)
                continue
            if renk > RENK_KABUL:
                # Havai fişek ya da neon rengi gerçekten yayabilir: hiçbir deneme sınırı tutmazsa yine de metne en çok uyan seçilsin, benzerliğe
                # kalmasın. Düzeltmeye kaynak olmaz.
                n.append(puan - 2.02)
                continue
            # İki köpekli, üç kollu kare notu yüksek olsa da yalnız işi eksik olan karenin önüne geçmez (edlce93w, 2 Ocak)
            deger = puan - 1.01 * kaba
            bozuk = kusurlu if deger > max(n, default=-9.0) else bozuk
            n.append(deger)
            if gecti := kusurlu is None:
                break
        en_uzun = max(en_uzun, time.monotonic() - t_deneme)
        # Geçen aday yoksa benzerliği tutanlardan metne en çok uyanı, o da yoksa benzerliği en yüksek olanı
        sec = len(p) - 1 if gecti else n.index(max(n)) if max(n) > -9 else en_iyi(p, sinir[1])
        if islem:                       # atılan denemeler ve portreler sayılmaz: üç sahnede on iki düzelmeyen el yazılıyordu
            videoda = [x + y for x, y in zip(videoda, islem[sec])]
            # Kalabalığın geri kalan yüzleri yalnız videoya giren karede çizilir: her denemede çizilse kareyi dört kat uzatırdı
            if (yuz_puani and yetisir(sonraki(i))
                    and len(gorunen_yuzler(adaylar[sec], otonom_gercek.YUZ_OKUNUR)) > otonom_gercek.YUZ_EN_COK):
                once = gercek.yuz
                adaylar[sec] = gercek.yuzleri_ciz(adaylar[sec], yakin_yuzler(adaylar[sec], i)[otonom_gercek.YUZ_EN_COK:], tohum + 100 * i + 40, otonom_gercek.KALABALIK - otonom_gercek.YUZ_EN_COK)
                videoda[1] += gercek.yuz - once
        adaylar[sec] = yazisiz(adaylar[sec], f"{baslar[i]} {ozel[i]}", f"Sahne {i + 1}", tohum + 100 * i + 90)
        secilen = yuze_getir(adaylar[sec], i)        # sonraki sahneler kesilmemiş kareye bakar
        if kiyas:
            geri = "" if gecti and denet else kusurlar[sec] or "denetim"
            kiyaslar[i] = geri or geri_kalan(secilen, i) or "yeni"
            if kiyaslar[i] != "yeni":
                print(f"[otonom_kareler] Sahne {i + 1}: yeni kare {'geçemedi' if geri else 'eskisinden geri'} ({kiyaslar[i]}), eski kare kaldı", flush=True)
                eskisi_kalsin(i)
                continue
        if yeni_yer[i]:
            adresler[yerler[i]] = adaylar[sec]
        yol = os.path.join(klasor, f"sahne_{i:02d}.png")
        yaklasan.append(secilen is not adaylar[sec])
        donuk.append(yandan[sec] or yuksek_aci(baslar[i], ozel[i], son))
        secilen.save(yol)
        kareler.append(yol)
        sonlar.append(None)
        for j in (j for s, j in bitis if s == i):
            kare = secilen
            aday = rengi_koru(klein(bitis[i, j], w, h, tohum + 100 * i + 50 + j, cihaz, [kare]), kare)
            yer, degisim, benzer = yerinde(kare, aday), degisen(kare, aday), olc(kare, [aday])[0]
            print(f"[otonom_kareler] Sahne {i + 1} son karesi: arka plan {yer:.2f}, kişide değişim {degisim:.2f}, benzerlik {benzer:.2f}", flush=True)
            if yer >= YER_KABUL and degisim >= DEGISIM and benzer >= SON_KABUL and incele(aday, sorular[i + 1] + kayma_sorulari(bas))[1] is None:
                sonlar[i] = yol.replace(".png", "_son.png")
                aday.save(sonlar[i])
                break
        puanlar.append(round(p[sec], 3))
        gecmeyen.append(kusurlar[sec])
        notlar.append((round(n[sec] % 1.01, 3) if n[sec] > -9 else -1.0) if denet and sorular[i + 1] else None)
        print(f"[otonom_kareler] Sahne {i + 1}/{len(ozel)} ilk karesi hazır (benzerlik {p[sec]:.2f}, metne uyum {notlar[-1]}, "
              f"{sec + 1}/{len(p)}. deneme)", flush=True)
    return {"ana": ana_yol, "kareler": kareler, "sonlar": sonlar, "benzerlik": puanlar, "yeni_yer": yeni_yer, "ayrinti": ayrinti, "uyum": notlar,
            "yaklasan": yaklasan, "donuk": donuk, "denetim_dustu": bool(denetci and not denet),
            # Klip yolu da bakar: kimin portresi nerede, hangi sahnede kimlerin yüzü görünüyor
            "yuzler": [{"kim": adlar[x], "tarif": x, "yol": y["yol"], "plastik": y["plastik"]} for x, y in yuzler.items()],
            # Tek sahnesi sonradan değişen video aynı portrelerle sürer (yalniz)
            "portreler": [{"tarif": t, "yol": os.path.join(klasor, f"{tur}_{n:02d}.png")} for n, (t, (tur, _)) in enumerate(ek.items())],
            "yanlar": {ad: os.path.join(klasor, f"yan_{ad}.png") for ad in yanlar} if len(yanlar) == 2 else {},
            "gercek": {**dict(zip(("kare", "yuz", "el", "supheli_el"), videoda)), "dustu": gercek.dustu} if gercek else {},
            "gercek_hata": otonom_gercek.hata, "yargicsiz": yargicsiz, "sigmayan": len(sigmayan), "yazi": silinen_yazi,
            "son": son, "metinler": duz,        # klip yolu bitmiş videonun yüzünü ve bütün karesini bu sözlerle gerçek fotoğraf modelinden geçirir
            "kisiler": [[adlar[x] for x in y if x in yuzler] for y in kisiler],
            "gecmeyen": gecmeyen, "ana_gecmeyen": eski["ana_gecmeyen"] if eski else "" if bozuk_ana is None else sorular[0][bozuk_ana][0],
            "sorular": sorular[1:], **({"kiyas": {str(i): x for i, x in kiyaslar.items()}} if kiyas else {})}         # sade tarifle çizilen kare eski sorularla da ölçülür


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt", required=True, help="Sahneler ' ||| ' ile ayrılır")
    p.add_argument("--en", type=int, required=True)
    p.add_argument("--boy", type=int, required=True)
    p.add_argument("--tohum", type=int, default=42)
    p.add_argument("--deneme", type=int, default=4, help="Tutmayan sahne karesi en çok kaç kez çizilir")
    p.add_argument("--klasor", required=True)
    p.add_argument("--sonuc", required=True)
    p.add_argument("--son-kare", action="store_true", help="Yakın planların son karesini de çizer")
    p.add_argument("--referans", default="", help="Dizinin kahramanını gösteren görsel: yeni ana görsel ona bakılarak çizilir")
    p.add_argument("--foto", default="", help="Kahramanın Mert'in gönderdiği fotoğrafı; --referans yerine verilir")
    p.add_argument("--yalniz", default="", help="Yalnız bu sahneleri çizer (1'den sayılır, virgülle ayrılır); gerisi --eski kaydından gelir")
    p.add_argument("--kiyas", action="store_true", help="--yalniz sahnelerinde yeni kare ancak eskisinden iyiyse alınır")
    p.add_argument("--eski", default="", help="Biten videonun kare kaydı (--sonuc ile yazılan)")
    p.add_argument("--sure", type=float, default=0, help="Programın kesileceği saniye: yaklaşınca yeni deneme yapılmaz, her sahnenin karesi yetişir")
    a = p.parse_args()

    import torch

    cihaz = "cuda" if torch.cuda.is_available() else "cpu"
    sahneler = [s.strip() for s in a.prompt.split("|||") if s.strip()]
    from otonom_denetci import denetci_yukle

    eski = None
    if a.yalniz:
        with open(a.eski, encoding="utf-8") as f:
            eski = json.load(f)
    sonuc = kareleri_uret(sahneler, a.en, a.boy, a.tohum, max(1, a.deneme), a.klasor, cihaz, a.foto or a.referans, denetci_yukle, a.son_kare, bool(a.foto),
                          {int(n) - 1 for n in a.yalniz.split(",") if n}, eski, a.sure, a.kiyas)
    gecen = round(time.monotonic() - BASLADI)
    with open(a.sonuc, "w", encoding="utf-8") as f:
        json.dump({**sonuc, "sn": gecen, "sureler": (dokum := sure_dokumu(gecen))}, f, ensure_ascii=False)
    print(f"[otonom_kareler] ÖZET: {len(sahneler)} sahne tek ana görselden, {gecen}s ({', '.join(f'{ad} {x}' for ad, x in dokum.items())})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
