"""Sahnenin yerine uyan ortam sesi (fırtına, dalga, dere, orman...), sözün ve müziğin altında.

Kayıtlar repodadır (video/ortam, hepsi CC0 ya da kaydedenin kamu malı bıraktığı kayıtlar, kaynakları katalog.json'da). Seçim sahnenin KENDİ yerine bakar: başka yerde
geçen sahnede ("Inside ..." / "Elsewhere, ...") ana mekânın tarifi zaten yoktur. İçeride hava sesi boğuk ve kısıktır.
Emin olunmayan sahneye ses konmaz. Kahramanın tarifi ve görsel stil cümlesi eşleşmeye girmez."""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

DIZIN = Path(__file__).resolve().parent / "ortam"
LISANSLAR = {"CC0-1.0", "PDM-1.0"}  # PDM: kaydeden kendi kaydını yüklerken "public domain" seçmiş, beyanı katalogda
SOZ_DB, ARA_DB = -25.0, -17.0       # ortamın, sözün etkin seviyesine göre düzeyi: söz sürerken / boşlukta
IKINCI_DB, IC_DB = -5.0, -6.0       # aynı sahnedeki ikinci ses / içeriden duyulan hava
IC_KESIM_HZ = 500.0
IC_YAGMUR_DB = -3.0                 # duvarın ardında kalan fırtınada yağmurun gürlemeye göre düzeyi
DUYULAN_HZ, DUYULAN_EN_COK_DB = 250.0, 5.0    # telefon hoparlörünün ve kısık seste kulağın duymaya başladığı yer
GECIS_SN = 0.6                      # sahneler arası yumuşak geçiş (kesmenin iki yanına yayılır)

# Yağmayan yağmur, esmeyen fırtına: eşya adları, benzetmeler, bitmiş ya da uzaktaki hava, renk adları, fiiller
_YAGMUR_SIFATI = (r"heavy|hard|light|cold|warm|steady|soft|gentle|torrential|pouring|driving|freezing|thin|fine|thick|dark|icy|fierce|lashing|relentless|endless"
                  r"|constant|tropical|monsoon|summer|spring|autumn|winter|night|evening|morning|the|of|in|and|with|by|as|while|through|under")
_UZAK = r"approach\w*|brew\w*|gather\w*|loom\w*|coming|arriv\w*|building|on the horizon|in the distance|far away"
_BITTI = r"stopp?\w*|end(?:s|ed|ing)|clear(?:s|ed|ing)|pass(?:es|ed|ing)|fad(?:es|ed|ing)|over\b"
_DINDI = re.compile(rf"\b(?:storm|rain|thunder|sky|clouds?|downpour)\b[^.;]{{0,30}}\b(?:{_BITTI}|calm\w*|part(?:s|ed)|ceas\w*)|\bafter the (?:storm|rain)\b|\brainbow\b", re.I)
# Dinen hava: yerin tarifi "in heavy rain" dese de "The rain has stopped" ya da "the sun breaks through the clouds" yazan sahneden sonra yağmaz.
# "The storm passes over the village", "before the rain stops" ve hâlâ yağan ya da çakan gök dinmiş sayılmaz
_HAVA_SON = r"(?= *(?:$|[.,;]|(?:and|as|at|behind|over the|above|leaving|while|when|outside|now|to reveal|revealing)\b))"
_HAVA_BITTI = re.compile(
    r"(?<!before )(?<!until )(?<!till )(?<!if )\bthe (?:[\w-]+ )?(?:(?:thunder|rain)?storm|rain(?:fall)?|downpour|thunder|shower|drizzle)(?: (?:has|had|is|finally|slowly|suddenly|now|at last|just|already|outside))*"
    r" (?:stop(?:s|ped)?|end(?:s|ed)?|ceas(?:es|ed)|pass(?:es|ed)(?! over)|over(?! the)|clear(?:s|ed)|calm(?:s|ed)|gone|subsid(?:es|ed)|eas(?:es|ed) off|lets up|d(?:ies|ied) (?:down|away)|fad(?:es|ed)(?: away| out)?)" + _HAVA_SON
    + r"|\bsun(?:light|shine)? (?:(?:finally|slowly|suddenly|gently) )?(?:(?:breaks?|bursts?|comes?|peeks?) out\b(?! of)|(?:breaks?|bursts?|comes?|peeks?|pushes|shines?|pours?|streams?|falls?|spills?) through (?:(?:a|the) (?:gap|break|crack|hole) in )?(?:the )?(?:[\w-]+ )?clouds?\b)"
    r"|\b(?:clouds?|sky) (?:(?:\w+ly|begins? to|starts? to|has|have) )?(?:part(?:s|ed)?|clear(?:s|ed)?|breaks? (?:apart|open|up)|opens? up)" + _HAVA_SON
    + r"|\bafter the (?:[\w-]+ )?(?:storm|rain|downpour)\b", re.I)
_HALA_YAGAN = re.compile(r"\blightning\b|\bthunder (?:\w+ly )?(?:rolls|roars|cracks|claps|booms|rumbles)\b|\brain (?:\w+ly )?(?:falls|pours|lashes|hammers|drums|beats|pounds|hits|runs|streams|soaks|still)\b|\braining\b"
                         r"|\b(?:in|into|through|against|under) (?:the|a) (?:[\w-]+ )?(?:rain|storm|downpour)(?! (?:clouds?|puddles?))\b", re.I)
_SAHTE = re.compile("|".join((
    r"\b(?:no|without|not|never|after(?: the| a)?|before(?: the| a)?)\s+(?:\w+\s+)?(?:thunder|rain|snow)?(?:storms?|rain|wind|traffic|fire|flames|waves|birds?)\b",
    # Kıvrılan yol, kurulan saat, rüzgâr çanı ve dinen rüzgâr
    r"\bwinds? (?:through|around|along|up|down|its|the|his|her|their|between|past|toward\w*|chimes?|instruments?|tunnels?|(?:has |had )?(?:died|dies|drops|dropped|stills|stops|stopped))\b"
    r"|\bwind-?up\b|\b(?:paths?|roads?|trails?|rivers?|stairs|staircase|stairway|street|track) wind\b",
    r"\b(?:storm|rain|fire|thunder|lightning)[ -](?:lanterns?|lamps?|doors?|drains?|shutters?|barrels?|boots|coats?|gutters?|soaked|slicked|slick|washed|streaked"
    r"|trucks?|engines?|escapes?|extinguishers?|hydrants?|stations?|chas\w+|gr[ae]y|blue|clouds?|troopers?|shaped|bugs?|fast|speed|quick|bolt (?:logo|tattoo|emblem|symbol))\b",
    r"\b(?:solar|magnetic|meteor|ice|fire)[ -]storms?\b|\b(?<=dust )storms?\b|\b(?<=sand )storms?\b|\b(?<=snow )storms?\b", r"\bstorms? of (?!rain|thunder|lightning)\w+", r"\bstormy (?:eyes|gaze|face|mood|expression|look|temper)\b",
    # Yağan şey yağmur değil: "sparks rain down", "dust rains from the ceiling", "a rain of petals"
    r"\brains? of \w+", r"(?<!\bthe )(?<!\bmonsoon )\brains\b", r"\b\w*[^\Ws]s rain\b(?!-)",
    rf"\b(?!(?:{_YAGMUR_SIFATI})\b)\w+ rain (?:down|from)\b",
    # Fiil olan storm ve thunder: "he storms out", "they storm the gate", "hooves thunder past", "the thunder of hooves"
    r"\bstorm (?:the|out|into|through|past|toward\w*|his|her|their|an?)\b", r"\bthunder of (?!the storm|a storm)\w+(?: \w+)?",
    r"\b\w*[^\Ws]s thunder\b", r"\bthunder (?:past|down|across|along|through|toward\w*|by|over)\b",
    # Uzaktaki, yaklaşan ya da bitmiş hava duyulmaz
    rf"\b(?:thunder|rain)?(?:storms?|thunder|lightning|rain) (?:(?:is|was|has|had|just|finally|slowly|now|already|been) )*(?:{_UZAK}|{_BITTI})",
    r"\b(?:approaching|distant|faraway|far-?off|gathering|coming|looming|brewing|passing|recent)[ ,](?:\w+ )?(?:(?:thunder|rain)?storms?|thunder|lightning|rain)\b",
    # Elden, kılıçtan çıkan şimşek
    r"\blightning (?:\w+ ){0,4}(?:hands?|fingers?|fingertips|fists?|palms?|sword|blade|eyes)\b", r"\b(?:hands?|fingers?|fingertips|fists?|palms?|sword|blade|eyes)\b[^.,;]{0,30}\blightning\b",
    r"\btraffic (?:lights?|cones?|signs?|control\w*)\b", r"\b(?:air|data|network|internet|web) traffic\b", r"\b(?:jungle gyms?|concrete jungle|kelp forests?|live[ -]?streams?)\b",
    r"\b(?:thin|tiny|steady) (?:\w+ )?streams?\b",
    # Kovadan, testiden dökülen su dere değildir (dazzpn08: "letting a cool stream flow over the animal")
    r"\b(?:let(?:s|ting)?|pour(?:s|ing)?|send(?:s|ing)?|releas(?:es|ing)|spill(?:s|ing)?) (?:a|the) (?:[\w-]+ )?stream\b"
    r"|\bstreams? (?:\w+ ){0,2}(?:from|out of) (?:the|a|his|her) (?:[\w-]+ )?(?:bucket|jug|jar|kettle|hose|tap|faucet|pipe|pitcher|can|bottle|cup|bowl|spout|barrel|hand|palm|roof|gutter)s?\b",
    r"\b(?:sea|ocean|forest|river)[ -](?:of|green|blue|foam green|salt|glass|shells?)\b(?: \w+)?", r"\b(?:streams?|rivers?|waves?) of (?!water)\w+",
    r"\b(?:sea|ocean|beach|forest|jungle|river)[ -](?:levels?|captains?|themed|wallpapers?|murals?|paintings?|posters?|prints?|towels?|balls?|umbrellas?|houses?|beds?|views?)\b",
    r"\bdeep[ -]sea \w+", r"\bcoast guards?\b", r"\b(?:sea|ocean) ice\b", r"\bhair\b[^.;]{0,40}\bwaves\b|\bwaves\b[^.;]{0,20}\bhair\b", r"\bcaves? in\b", r"\bdr(?:y|ied)[ -](?:up )?(?:river|creek|stream|brook|waterfall)s?\b",
    # Camdan, duvardan ya da yüzden süzülen su dere değildir (0x5t4fmc: "a thin stream that runs down the glass")
    r"\bstreams?\b[^.,;]{0,40}\b(?:down (?:(?:the|a|an|its) (?:(?!canyon|cliff|rock|mountain)[\w-]+ )?(?:glass|windows?|windowpanes?|windshield|panes?|walls?|desk|table|mirror|screen)"
    r"|(?:his|her|its|their) (?:[\w-]+ )?(?:face|cheeks?|forehead|skin|chin|neck|arms?|back|coat|sleeves?|helmet|visor))|from (?:the|a) (?:[\w-]+ )?(?:faucet|tap|pipe|kettle|bottle))\b",
    # Kalabalık olmayan kalabalık, meyhane olmayan bar, yolcusuz tren
    r"\bcrowds? of (?!(?:\w+ )?(?:people|onlookers|shoppers|commuters|tourists|men|women|children|kids|villagers|townspeople|passengers|fans|students|workers|strangers)\b)\w+",
    r"\b(?:stock|flea|black|job|housing) markets?\b|\btoy (?:trains?|trams?)\b|\bsteam (?:trains?|engines?|locomotives?)\b|\b(?:candy|chocolate|gold|iron|metal|steel|snack|health|progress|handle) bars?\b",
    r"\b(?:riverbeds?|bird(?:house|cage|bath| house| cage| bath)s?|cave paintings?)\b",
    r"\b(?:paintings?|pictures?|photos?|photographs?|posters?|drawings?|sketch(?:es)?|illustrations?|models?|maps?|murals?|statues?|toys?) of [^.,;]+",
    r"\b(?:like|as if) [^.,;]+")), re.I)
# Yanan ateş: kamp ateşi kendiliğinden, şömine ancak yandığı yazıyorsa. Mum, lamba ve şömine rafı ateş değildir
_OCAK = r"(?:fire ?places?|hearths?|wood ?stoves?|fire ?pits?|braziers?|(?:brick|stone|clay|earthen|mud|wood-?fired|wood-?burning|bread|baker'?s) ovens?|tandoors?)(?! (?:mantel\w*|shelf|tools?|pokers?|screens?)\b)"
_YANAR = (r"(?:crackl\w*|roar(?:s|ing)|blaz(?:es|ing)|glow(?:s|ing)|flames?|flaming|fire|burn(?:s|ing)|embers|flicker(?:s|ing))\b"
          r"(?! (?:[\w-]+ ){0,2}(?:candle\w*|lamps?|lanterns?|lights?|screens?|tv|television|by (?:a|the|one) \w+))")
_ISIK = r"(?:candle\w*|lamps?|lanterns?|lights?|torch\w*|cigar\w*|sun\w*|neon|screens?|windows?|moon\w*|eyes)"
_YAPI = (r"(?:houses?|homes?|buildings?|barns?|cabins?|cottages?|huts?|villages?|town|city|streets?|forests?|woods|trees|fields?|castle|towers?|ships?|boats?|wreck\w*|warehouse|factory|rooftops?|roofs?"
         r"|kitchen|rooms?|theat(?:er|re)|bridges?|cars?|trucks?|bus|school|church|library|hotel|tavern|shop|store|mansion|palace|temple|tent|wagon)")
# Gözündeki, damarındaki ateş ve renkten yanan gök ateş değildir
_MECAZ = r"(?!(?:\W+[\w'-]+){0,5}\W+(?:eyes?|veins?|hearts?|chest|blood|body|mind|soul|belly|candles?|lamp|sky|sun)\b)"
_RENK = r"(?! (?:with|rubber|fuel|gas|oil|through|under|red|gold|orange|in the (?:[\w-]+ )?(?:sun\w*|heat|light))\b)"
_BUYUK_YANGIN = (rf"wildfires?|(?:forest|bush|brush|house) fires?|burning (?:(?!{_ISIK}\b|(?:in|on|over|through|across|with|down)\b)[\w-]+ ){{0,2}}{_YAPI}"
                 rf"|{_YAPI} (?:(?:is|are|was|were|still|now) )*(?:on fire|ablaze|in flames|burns|burning)\b{_RENK}"
                 rf"|{_YAPI} (?:(?!(?:sky|sunset|horizon|leaves|hair|eyes|cheeks)\b)[\w'-]+ ){{0,3}}(?:is|are|was|were) (?:\w+ )?(?:on fire|ablaze|in flames)\b{_RENK}"
                 rf"|(?:fire|flames) (?:\w+ly )?(?:spread|climb|sweep|tear|rip|rag|rac|engulf|consum|devour)\w*{_MECAZ}"
                 r"|engulfed (?:in|by) (?:[\w-]+ )?(?:flames|fire)|(?:raging|blazing) (?:fire|inferno)")
_OCAKTAN = re.compile(r"[^,.;]*\b(?:hearths?|fire ?places?)\b[^,.;]*", re.I)
_DISARIDA = re.compile(r"\b(?:exterior|outdoors|outside|streets?|alleys?|(?:court|barn|farm|back)?yards?|gardens?|rivers?|river ?banks?|lakes?|shores?|beach|sea|harbou?rs?|fields?|meadows?|forests?|woods|roads?|squares?|sky)\b", re.I)
_SONUK_ATES = re.compile(r"\b(?:(?:unlit|cold|empty|dead|dying|extinguished|abandoned|burn(?:ed|t)[- ]out|smou?ldering) (?:[\w-]+ )?(?:(?:camp|bon)?fires?|fire ?places?|hearths?|wood ?stoves?|fire ?pits?|braziers?)"
                         r"|(?:(?:camp|bon)?fire|fire ?place|hearth|stove) (?:(?:is|was|has|had|just|finally|slowly|now|lies|sits|stands|gone|long) )*(?:out|dead|cold|unlit|empty|extinguished|dies|died|dying|goes out|burn(?:s|ed|t) (?:out|down))"
                         r"|(?:put(?:s|ting)?|stamp(?:s|ed|ing)?|snuff(?:s|ed|ing)?) out (?:the|a|his|her|their)|(?:extinguish|dous|smother)(?:e?s|ed|ing)?|(?:ashes|remains) of)\b", re.I)
_ESINTI = (r"winds?|windy|windswept|gusts?|blizzard|sandstorm|dust storm|(?:blowing|driving|drifting|swirling|whirling|wind-?blown) snow|snow (?:\w+ly )?(?:blows|whips|swirls|lashes)")
# Bu sözlerden biri araya girerse ad başka bir şeyindir: "in the shadow of the clock tower", "a giant robot with gears"
_ARA_SOZ = r"(?:the|an?|his|her|their|its|this|that|of|with|and|by|near|beside|behind|below|beneath|under|across|from|to|at|on|in)"
_RAYLI = r"(?:train|railway|railroad|metro|subway)"
# Raydaki tren: "she trains hard on the platform", "a train of ants" tren değildir; hayvan, ses ve veri izi (tracks), havuz korkuluğu (rails) ray değildir
_TREN_ADI = (r"(?<!camel )(?<!mule )(?<!wagon )(?:train(?! of\b)|"
             r"trains(?= (?:\w+ly )?(?:pull|roll|rush|speed|arriv|depart|pass|rumbl|roar|screech|thunder|wait|stand|com|go|run|beyond|behind|in\b|at\b|and\b|beside)|\W*(?:$|[.,;])))")
_RAY_ADI = rf"(?:{_RAYLI} tracks|(?:{_RAYLI}|rusty|rusted|gleaming|shining|iron|empty|parallel) rails|railway)"
_RAY = rf"(?:{_TREN_ADI}|{_RAY_ADI}|(?:beside|along|above|between|onto|over|off|across|toward|down|near|from|by) the (?:empty |dark |rusty |wet )?(?:tracks|rails))"
_DERIN = r"(?:ankle|shin|knee|thigh|hip|waist|chest|shoulder|neck)[- ]deep"
_KELIME = {
    # Su basmış oda: yalnız içeride çalar (sahne_sesleri). Işığın, anıların bastığı oda su basmış değildir
    "su": rf"flood ?waters?(?! (?:stains?|marks?|lines?|levels?|damage)\b)|{_DERIN} (?:in |into |through )?(?:the |a )?(?:[\w-]+ ){{0,3}}(?:sea)?water|(?:sea)?water (?:is |now |already |rises )?{_DERIN}"
          r"|wad(?:es?|ing) (?:\w+ly )?(?:through|across|in) (?:the |a )?(?:[\w-]+ ){0,3}water|(?:rising|rushing|surging|churning) (?:[\w-]+ )?(?:sea)?water(?! (?:bottle|glass|pipe)s?\b)"
          r"|(?:sea)?water (?:\w+ly )?(?:pour(?:s|ing)?|gush\w*|rush\w*|burst\w*|surg\w*|flood(?:s|ing)?) (?:in\b(?! (?:a|an|the|his|her|their)\b)|against the (?:[\w-]+ ){0,2}walls?|(?:into|through|across|over|under|down) (?:the|a) (?:[\w-]+ ){0,2}"
          r"(?:\w*room|house|cabin|cellar|basement|hallway|corridor|attic|kitchen|floor\w*|door\w*|windows?|walls?|hull|ceiling|roof|cracks?|gap|hole|breach|hatch|seam|stairs|staircase|steps|threshold))"
          r"|(?:sea)?water (?:\w+ly )?(?:rises?|rising|climbs?|creeps?) (?:\w+ly |up |past |over |around |above |to |toward ){0,3}(?:the|his|her|their) "
          r"(?:[\w-]+ )?(?:floor\w*|room|walls?|stairs|staircase|steps|door|ceiling|ankles?|knees?|legs?|thighs?|waist|chest|shoulders?|neck|chin)",
    "saat": rf"(?:inside|in|into|within|through|up) (?:a|an|the) (?:(?!{_ARA_SOZ}\b)[\w-]+ ){{0,3}}clock ?tower(?! (?:square|street|plaza|district)\b)|clock ?tower(?:'s)? (?:interior|mechanism|gears|works?|machinery)|clockworks?(?: (?:mechanism|machinery|gears))"
            r"|(?<!front of a )(?<!front of the )(?<!front of an old )(?:clock|watch)(?:maker|smith)(?:'?s'?)? (?:[\w-]+ )?(?:workshop|shop|studio|bench)|clock (?:shop|workshop|room)|(?:ticking|chiming) clocks|clocks (?:\w+ )?tick(?:s|ing)?"
            rf"|(?:giant|huge|massive|enormous|colossal|great|turning|rotating|grinding|clock) (?:(?!(?:{_ARA_SOZ}|robots?)\b)[\w-]+ ){{0,2}}(?:gears|cogs|cogwheels)",
    "tren": rf"(?:(?:inside|aboard|on|in) (?:a|an|the) |on (?:the )?(?:roof|top) of (?:a|an|the) |^(?:elsewhere,? )?(?:the |an? )?(?:(?!{_ARA_SOZ}\b)[\w-]+ ){{0,3}}roof of (?:a|an|the) )(?:(?!{_ARA_SOZ}\b)[\w-]+ ){{0,3}}(?:train|subway|metro|tram)(?! (?:station|platform|tracks?|depot|yard|bridge|tunnel|entrance|stairs|steps?|stop|ticket|workshop|market))"
            r"|(?:car|carriage|compartment|cabin|corridor)s? of (?:a|an|the) (?:[\w-]+ ){0,2}(?:train|subway|metro|tram)"
            r"|(?:jump|leap|climb|clamber|scrambl|crawl|sprint|cling|clung|r[au]n|sw[iu]ng|haul|pull)\w* (?:[\w-]+ ){0,5}?(?:onto|to|along|across) (?:the )?(?:roof|top) of (?:a|an|the) (?:[\w-]+ ){0,3}(?:train|subway|metro|tram)(?! (?:station|platform|tracks?|depot|yard|bridge|tunnel|entrance|stairs|workshop|market))"
            r"|(?:train|subway|metro|tram|railway) (?:cars?|carriages?|compartments?|cabins?|interior|seats?)",
    "lokanta": r"restaurants?|caf(?:e|é)s?|coffee ?(?:shop|house)s?|diners?|taverns?|pubs?|bistros?|canteens?|cafeterias?"
               r"|(?:in|at|inside|into|behind) (?:a|the) (?:[\w-]+ ){0,2}bar(?! of\b)|(?:crowded|busy|dimly lit|smoky|cocktail|hotel|jazz|beach) bar(?! of\b)",
    "kalabalik": r"crowds?(?! (?:the|a|an|his|her|its|their|him|them|it|around|into|onto|against|together)\b)|crowded (?:\w+ )?(?:market|square|hall|street|station|plaza|bazaar|room|platform)s?|bazaars?|marketplaces?|market (?:stalls?|squares?|streets?)"
                 r"|(?:busy|bustling|street|open-air|covered|night|fish|food|farmers'?) markets?|(?:busy|bustling|crowded) (?:(?!in\b|on\b|of\b|with\b|and\b|near\b)[\w-]+ ){1,2}market(?: ?(?:hall|place|square|street))?s?\b(?! ?price)|bystanders|onlookers",
    "gar": rf"{_RAYLI} (?:station|terminal|platform)s?(?! (?:entrance|exit|square|forecourt|parking|sign|clock|roof|master|wall ?paper)s?\b)"
           rf"|platforms?\b[^.;]{{0,60}}\b{_RAY}|\b(?:{_TREN_ADI}|{_RAY_ADI})\b[^.;]{{0,60}}\bplatforms?"
           r"|(?<!space )(?<!gas )(?<!bus )(?<!fire )(?<!police )(?<!weather )(?<!docking )station platforms?"
           rf"|(?:{_TREN_ADI}|subways?|metros?) (?:\w+ly )?(?:pull|roll|rush|speed|arriv|depart|pass|rumbl|roar|screech|thunder)\w* (?:in|into|out of|past|by|away|through|along|toward\w*|off|from)",
    "sualti": r"underwater|undersea|sea ?floor|ocean floor|seabed|coral reefs?|(?:sea|ocean) bottom|bottom of (?:the|a) (?:[\w-]+ )?(?:sea|ocean)"
              r"|(?<!tunnel )(?<!tunnels )(?:beneath|under|below) the (?:waves|(?:sea|ocean)(?=\W*(?:$|[.,;]|(?:and|with|where|at|in|full|covered|lit|made)\b))|surface of the (?:sea|ocean))",
    "firtina": r"thunder(?:storms?|claps?)?|lightning|storm|stormy|rainstorms?|hurricane|typhoon|tempest",
    "yagmur": r"rain(?:s|y|fall|drops?)?|it(?:'s| is| was) (?:still |now )?raining|downpour|drizzl\w+",
    "dalga": r"sea|seas|bosph?orus|ocean|seaside|seashore|shoreline|surf|beach|harbou?r|coast|coastal (?:\w+ )?(?:village|town|cliffs?|rocks|waters|path)"
             r"|seaports?|(?:busy|old|ancient|medieval|fishing|trading|bustling|stone|wooden|small|foggy) ports?(?! (?:hole|authority|wine|city councils?)\b)|port of (?!(?:call|entry)\b)\w+|(?<!river )wharf|(?<!river )wharves"
             r"|tidal waves?|(?:crashing|massive|giant|huge|towering) waves?|english channel"
             r"|(?:high|gr[ae]y|dark|black|cold|icy|foam(?:y|ing)|choppy|rolling|rough|stormy),? (?:(?:high|gr[ae]y|dark|black|cold|icy|foam(?:y|ing)|choppy|rolling|rough|stormy|green|blue|and) ){0,2}waves(?! (?:hair|on (?:his|her|their|its) (?:head|shoulders?))\b)"
             r"|(?<!heat )(?<!sound )(?<!shock )(?<!radio )(?<!light )(?<!energy )waves (?:\w+ly )?(?:(?:crash|lap|slap|slam|pound|batter|toss|splash|smash)\w*|(?:break|roll|rise|swell|surge)\w* (?:in|on|onto|over|under|beneath|around|against|along|above|toward\w*)\b(?! (?:his|her|their) (?:[\w-]+ )?(?:hair|shoulders?|forehead|face|back|neck)\b))"
             r"|(?:choppy|churning|foaming|foamy|heaving|open|stormy|raging) (?:[\w-]+ ){0,2}(?:water|foam) (?:(?:just )?(?:off|below|beneath|under|around|beside|near) (?:the|a|an) (?:[\w-]+ ){0,2}(?:ships?|boats?|hull|galley|vessel|piers?|jetty|docks?|cliffs?|ice|floes?|icebergs?|breakwater|lighthouse|harbou?r|bay|beach|reef))",
    "dere": r"rivers?(?! (?:street|road|avenue)\b)|river ?banks?|(?:a|the|mountain|forest|rushing|babbling|shallow|narrow|small|clear) (?:\w+ )?(?:stream|brook)|creek|waterfalls?|rapids",
    "magara": r"caves?|caverns?|dungeons?|catacombs?|sewers?|(?:underground|subterranean|abandoned|flooded|damp|mine) (?:[\w-]+ )?tunnels?(?! of\b)|mine ?shafts?|(?:abandoned|coal|gold|silver|old|deep) mines?(?! (?:fields?|carts?|craft|of)\b)"
              r"|(?:flooded|half-flooded|submerged) (?:(?!gas\b)[\w-]+ ){0,2}(?:palace|halls?|basement|cellar|crypt|corridors?|library|cathedral|station|chamber|ballroom|vault)",
    "trafik": r"traffic|highway|freeway|taxis?|downtown|busy (?:\w+ )?(?:street|avenue|road)s?",
    "kus": r"(?:rain)?forests?|woods|woodlands?|jungle|meadows?|birdsong|(?:singing|chirping) birds?",
    "gece": r"crickets",
    "ates": rf"(?:camp|bon)fires?(?! (?:stor(?:y|ies)|songs?|tales?|rings?|circles?)\b)|(?:crackling|roaring|log|wood|cooking) fires?(?! of\b)|firel(?:ight|it)"
            r"|(?:glow|light|warmth|crackle) of (?:the|a) (?:[\w-]+ )?(?:fire ?place|hearth)\b(?! mantel)|(?:(?:glow|light|warmth|crackle) of|by|beside|around|over) (?:the|a) (?:[\w-]+ )?fire(?! (?:exits?|sales?|alarms?|poles?|hoses?|brigade|chief|department|drill|box|axe|dancer|sprinkler|curtain)\b)"
            rf"|(?:roaring|crackling|blazing|(?<!ly )lit|glowing|burning) (?:[\w-]+ )?{_OCAK}|{_OCAK}(?: (?:is|was|already|freshly|now))* lit(?! by\b)|{_OCAK}(?:(?!\b{_ISIK}\b)[^.;]){{0,40}}?\b{_YANAR}"
            rf"|(?:fire|flames?|logs|embers) (?:[\w-]+ ){{0,4}}in (?:the|a|his|her|their) (?:[\w-]+ ){{0,2}}{_OCAK}"
            rf"|(?:fire|flames|logs) (?:\w+ly )?(?:burns?|crackles?|roars?|blazes?|glows?|flickers?){_MECAZ}|(?:glowing|burning) (?:coals|embers)"
            rf"|(?:glowing|burning|blazing|roaring) (?:forge|furnace)|(?:a|an|the|his|her|their|old|stone|smith's|small|iron|brick|coal|open|village|blacksmith's) forge(?:(?!\b{_ISIK}\b)[^.;]){{0,40}}?\b(?:{_YANAR}|coals)|{_BUYUK_YANGIN}",
    "ruzgar": _ESINTI + r"|mountain (?:pass|peak|ridge|summit|slope|top|path|trail|ledge)s?|mountainside|mountaintop|cliffs?|canyon|gorge|chasm|ravine|deserts?|dunes"
              r"|steppe|tundra|glaciers?|above the clouds|free[- ]?fall\w*|sky ?div\w*|parachut(?:e|ist)s? (?:\w+ )?(?:opens?|drifts?|floats?|glides?|descends?)|high in the open (?:[\w-]+ )?sky|(?:through|across) the (?:open )?sky|hot[- ]air balloon(?:'s)? (?:basket|flight|flies|drifts|floats|rises|high|above|over)",
}
_KELIME = {ad: re.compile(rf"\b(?:{k})\b", re.I) for ad, k in _KELIME.items()}
# Denizin ardında batan güneşe kıyıdan bakılır
_BATAN = re.compile(r"\b(?:sun|moon|sunset|(?:day|sun)?light|glow) (?:(?:\w+ly|is|has|begins to|starts to) )*(?:s[iau]nk\w*|set\w*|dip\w*|slip\w*|drop\w*|disappear\w*|vanish\w*|fad\w*|melt\w*|fall\w*|go\w*|div\w*)\b[^.;]{0,40}?\bthe (?:waves|sea|ocean)\b", re.I)
_ESINTI = re.compile(rf"\b(?:{_ESINTI})\b", re.I)
_ESEN_YER = re.compile(r"\b(?:windy|windswept|stormy,? (?:[\w-]+,? ){0,2}(?:seas?|ocean)|(?:(?:strong|high|howling|fierce|cold|icy|bitter|biting|harsh|sharp|constant|steady|sea) ){1,2}winds?\b|winds? (?:\w+ly )?(?:whipp?|howl|blow|sweep|tugg?|tear|rush|gust|roar|batter)(?:s|es|ing)?)\b", re.I)
# Giden arabanın içi: kayıt, içeriden duyulan motor ve yol sesidir. İki kanıt ister, içerisi ve gidiş; duran, bozuk ya da oyuncak arabada çalmaz
_ARABA = r"(?:car|taxi|cab|van|truck|lorry|jeep|pickup|minivan|limousine|hatchback|sedan|minibus)"
_KOLTUK = r"(?:(?:back|rear) ?seat|(?:front|passenger|driver'?s) seat)"
_ARACTA = re.compile(rf"\b(?:(?:inside|(?:interior|inside|cabin|cab|dashboard|{_KOLTUK}) of) (?:a|an|the|his|her|their) (?:[\w-]+ ){{0,3}}{_ARABA}|(?:in|on|from) the {_KOLTUK}|behind the (?:steering )?wheel(?! of (?:a|an|the) (?:[\w-]+ )?(?:boat|ship|yacht))"
                     rf"|(?:hands?|fingers?) (?:[\w-]+ ){{0,3}}(?:on|around) (?:the|a) steering wheel|{_ARABA}(?:'s)? (?:interior|cabin|dashboard))\b", re.I)
_GIDEN = re.compile(rf"\b(?:driv(?:es?|ing)(?! (?:rain|snow|wind))|(?:speed(?:s|ing)?|rac(?:es?|ing)|cruis(?:es?|ing)|roll(?:s|ing)?|mov(?:es?|ing)|hurtl(?:es?|ing)|swerv(?:es?|ing)|bounc(?:es?|ing)|glid(?:es?|ing))"
                    r" (?:\w+ly )?(?:down|along|through|across|over|past|toward\w*|forward|on)"
                    rf"|(?:moving|speeding|racing) {_ARABA}|{_ARABA} (?:\w+ly )?(?:speeds up|accelerates|(?:picks up|gathers|gains) speed)"
                    r"|(?:street ?lights?|city lights?|trees|buildings|fields|road|lamps?|headlights) (?:\w+ly )?(?:slid(?:es?|ing)|rush(?:es|ing)?|pass(?:es|ing)?|streak(?:s|ing)?|blur(?:s|ring)?|flash(?:es|ing)?|stream(?:s|ing)?|sweep(?:s|ing)?|flow(?:s|ing)?)"
                    r" (?:\w+ly )?(?:by|past|outside|across|along)"
                    r"|(?:presses|slams|steps|stamps) (?:[\w-]+ ){0,4}(?:gas|accelerator)(?: pedal)?|steers|(?:open|empty|winding) (?:road|highway) (?:ahead|stretches|unrolls))", re.I)
_YOLSUZ = re.compile(r"\b(?:park(?:s|ed|ing)|abandoned|wreck\w*|rust\w*|broken|stopped|stops|stationary|crashed|toy|miniature|model|museum|scrap ?yard|garage|showroom|dealership|car ?wash|(?:repair|body) ?shop|traffic jam|stuck|flying|(?:sail|motor|speed|fishing |row)?boat|ship|yacht|vessel|harbou?r|helm|coaster|carriage|wagon|sleigh|cockpit|aircraft|airplane|kart|arcade|simulator|(?:cable|elevator|dining|sleeping|subway|metro|tram|train|rail\w*|street|bumper) ?car"
                          r"|pull(?:s|ed)? (?:over|up)|brak(?:es?|ing)|(?:step|climb|get|jump)s? (?:\w+ )?out|engine (?:is |goes |falls )?(?:off|dead|silent|dies))\b", re.I)
# Tarla, bahçe, park ve kır: gündüz kuş, gece cırcır böceği. "football field", "field of view" ya da "battlefield" tarla değildir
_TARLA = re.compile(r"\b(?:"
    r"(?:(?:wheat|corn|barley|rye|rice|hay|grass|flower|wildflower|lavender|sunflower|poppy|tulip|cotton|farm|crop) ?|(?:open|golden|grassy|plowed|harvested) )fields?(?! of\b)"
    r"|fields? of (?:[\w-]+ ){0,2}(?:wheat|corn|barley|rye|grain|grass|flowers|wildflowers|sunflowers|lavender|poppies|tulips|crops)"
    r"|cornfields?|farmlands?|countryside|orchards?|vineyards?|prairies?|grasslands?|pastures?|savannah?s?"
    r"|gardens?(?! (?:hoses?|gnomes?|sheds?|tools?|shears|gloves?|center|centre|salad|variety)\b)|backyards?|farmyards?|barnyards?|lawns?(?! (?:mowers?|chairs?|darts)\b)"
    r"|(?<!wind )(?<!server )(?<!solar )(?<!fish )(?<!ant )(?<!click )farm(?! (?:boy|girl|hand)\b)"
    r"|(?<!car )(?<!theme )(?<!amusement )(?<!water )(?<!skate )(?<!trailer )(?<!industrial )(?<!business )(?<!ball )(?<!to )park(?! (?:his|her|their|its|the|an?|outside|inside|near|next|rangers?)\b)"
    r"|groves?|glades?|threshing (?:floor|yard)s?|(?:a|the) (?:(?!storms?|rain|sky|skies|clouds?|fog|smoke|dust|mist|snow)[\w-]+ ){0,2}clearing(?! (?:(?:in|between|through|of) the )?(?:[\w-]+ )?(?:sk(?:y|ies)|clouds?|storms?|rain|fog|smoke|mist|haze|dust|weather)\b)|swamps?(?![- ]green)|marsh(?:es|lands?)?|wetlands?|bayous?"
    r"|(?:country|dirt|rural|village) roads?|(?:mountain|hillside|rural|farming) (?:village|hamlet)s?|cemeter(?:y|ies)|graveyards?|churchyards?"
    r"|(?:on|across|by|beside|near|at|around) (?:a|the) (?:[\w-]+ ){0,2}(?:lake|pond)|lakeside|lakeshore|(?:grassy|green|rolling|wooded) hills?|hillside|campsites?|campfires?(?! (?:stor(?:y|ies)|songs?)\b)"
    r")\b", re.I)
_KOY = re.compile(r"\b(?:villages?(?! (?:halls?|shops?|stores?|school|church|pubs?|inns?|library|museum|elders?|chiefs?|people|girls?|boys?|wom[ae]n|m[ae]n|doctor|baker|fair|festival)\b)|(?:castle|palace|monastery|fortress|temple|stone|inner|walled) courtyards?)\b", re.I)
_SERT = re.compile(r"\b(?:howl\w*|fierce\w*|strong|violent\w*|gales?|gusts?|roar\w*|whip\w*|lash\w*|batter\w*|biting|bitter|blizzard|sandstorm|dust storm|hurl\w*|tear(?:s|ing) (?:at|off))\b", re.I)      # kuşu bastıran rüzgâr
# Kendi trafiği yazılmamış şehir sokağı ve çatı: trafik uzaktan, boğuk ve kısık duyulur. Eski çağın şehrinde araba yoktur
_SEHIR = re.compile(r"\A(?=.*\b(?:city|urban|metropolis|neon(?:-lit)?|skyscrapers?)\b).*\b(?:streets?|alley(?:way)?s?|avenues?|boulevards?|sidewalks?|crosswalks?|intersections?|rooftops?)\b", re.I | re.S)
_ESKI_SEHIR = re.compile(r"\b(?:medieval|ancient|old town|old city|cobble\w*|victorian|roman|ottoman|viking|feudal|renaissance|kingdom|castle|carriages?|horse-drawn|village|1[0-8]\d\ds?"
                         r"|century|sunken|flooded|submerged|ruins|war-torn|apocalyp\w*|zombies?|floating|sky-city|cloud city|miniature|tiny|toy|alien|elven|fantasy)\b", re.I)
# Eski kentin gündüz sokağı: taş evlerin arasında güvercin ve uzaktan kuş. Yalnız yerin tarifinden okunur; "an old car on the street" eski kent değildir
_KENT_ADI = (r"(?:streets?|alley(?:way)?s?|lanes?|(?:town|city|market|main|central|stone|paved|old|public|village) squares?|plazas?|piazzas?|city|town|medina|kasbah|citadel|quarters?|neighbou?rhoods?)"
             r"(?! (?:halls?|council|car|bus|hotel|hospital|office|apartment|map|model|guard)\b)")
_KENT = re.compile(rf"\b(?:old|ancient|medieval|historic(?:al)?|walled|fortified|ottoman|roman|byzantine|renaissance)(?:,? (?!(?:on|in|at|by|of|with|near|and|across|down|along|from|the|an?)\b)[\w-]+){{0,3}} {_KENT_ADI}\b"
                   rf"|\bcaravanserais?\b|\bstone (?:[\w-]+ )?(?:streets?|alley(?:way)?s?|lanes?|city|town|quarter)\b|\A(?=.*\b(?:cobble\w*|(?:stone|sandstone|limestone|whitewashed|adobe|mud-?brick|half-timbered) (?:[\w-]+ )?houses)\b).*\b{_KENT_ADI}\b", re.I | re.S)
# Yalnız yerin tarifinde anlamlı: "dust floating in the light", "pigeons flying", "face buried in his hands" sokağı susturmaz (yerel_73, son sahne)
_KENTSIZ_YER = re.compile(r"\b(?:ruin\w*|(?:floating|flying)(?! (?:[\w-]+ )?(?:dust|motes?|particles?|embers?|ash(?:es)?|sparks?|petals?|leaves|lea(?:f|ves)|snowflakes?|feathers?|clouds?|birds?|pollen|debris|sand)\b)|buried|abandoned|desert)\b", re.I)
_KENTSIZ = re.compile(r"\b(?:neon\w*|skyscrapers?|high-rises?|traffic|cars?|taxis?|tram\w*|modern|futuristic|cyberpunk|sunken|flooded|submerged|war-torn|apocalyp\w*|zombies?|sky-city|cloud city|alien|elven"
                      r"|underground|subterranean|burn\w*|storm\w*|battle|siege|ghost|graves?|tombs?)\b"
                      # sokağa bakan dükkân ya da eve giren kişi: sahne artık içeridedir
                      r"|^\s*(?:an?|the) (?:[\w-]+ ){0,3}(?:\w*shop|store|caf(?:e|é)|house|bakery|tavern|inn|church|mosque|restaurant)\b"
                      r"|\b(?:steps?|walks?|goes|slips?|runs?|hurries|climbs?|comes) (?:in|into|inside) (?:the|an?|his|her|their) (?:[\w-]+ ){0,2}"
                      r"(?:house|\w*shop|room|hall|hallway|kitchen|cellar|church|mosque|tower|caf(?:e|é)|building|bakery|store|tavern|inn|library|tunnel|cave|well)\b", re.I)
# Sakin mahalle sokağında da gündüz kuş ve güvercin duyulur (yerel_84: camı kıran çocukların sokağı sessizdi). Büyük şehrin sokağında uzak trafik kalır
_MAHALLE = re.compile(r"\b(?:(?:suburban|residential|leafy|tree-lined|small-town|neighbou?rhood) (?:(?!in\b|on\b|of\b|with\b|and\b)[\w-]+ ){0,2}(?:streets?|alley(?:way)?s?|lanes?|cul-de-sac|sidewalks?|yards?|playgrounds?)"
                      r"|(?:front|back) ?yards?|schoolyards?|(?:playgrounds?|suburbs?|suburbia))\b(?! (?:shed|shop|office|model|map|painting|poster)\b)", re.I)
_DURAN_ARABA = re.compile(r"\bparked (?:[\w-]+ )?cars?\b|\bcars? (?:is |are )?parked\b", re.I)
# Kendi sesi olmayan açık, yüksek ve ıssız yerde hafif rüzgâr eser; ıssız ada, fener ve açık denizdeki gemide dalga duyulur
_ACIKLIK = re.compile(r"\b(?:(?<!silicon )(?<!uncanny )valleys?(?! (?:girls?|of the shadow)\b)|volcano(?:es)?(?! (?:lair|model|project)\b)|(?<!paper )(?<!toy )windmills?(?!-)|plateaus?|wastelands?|salt flats?|badlands"
    r"|(?:vast|endless|open|flat|frozen|snowy|icy|barren|grassy|green|empty|windmill|desolate) (?:[\w-]+ )?plains?(?!-)(?! (?!(?:at|with|under|in|on|where|full|beneath|below|covered|dotted|near|by|of|and|that|as|during|stretch\w*)\b)\w)|(?:snow|ice) ?fields?(?! of\b)|(?:snowy|snow-covered|icy|frozen) (?:[\w-]+ )?(?:fields?|hills?|hilltops?|mountains?|landscape|wilderness)"
    r"|(?:frozen|icy) (?:[\w-]+ )?(?:sea|ocean|bay)(?! (?:food|water)\b)|ice floes?|pack ice|icebergs?|(?:sky|cloud)[- ]city|city (?:in|above|among) the (?:sky|clouds)"
    r"|(?:ant)?arctic|(?:floating|flying|sky) (?:[\w-]+ )?islands?|islands? (?:floating|hovering|drifting) (?:[\w-]+ )?(?:in|above|over|among)|(?:northern|polar|southern) lights|aurora"
    r"|dunes?|(?:great |half-built |unfinished |stepped )?pyramids?(?! (?:schemes?|charts?|of (?:boxes|cans|cups|books|crates|glasses|oranges|fruit)|scale|scales)\b)|sphinx"
    r"|(?:city|fortress|fortification|castle|citadel) walls?(?! (?:art|paper|clock|lamp|map|calendar)\b)"
    r"|hilltops?|(?:on|atop) (?:top of )?(?:a|an|the) (?:(?!grassy|green)[\w-]+ )?(?:hill|mountain)(?! (?:of|bikes?|goats?|lions?)\b)|ruins of (?:a|an|the) (?:[\w-]+ ){0,2}(?:temple|castle|city|fortress|monastery|palace|village|town|kingdom)"
    r"|(?:western|frontier) (?:[\w-]+ )?(?:towns?|streets?)|(?:wild|old) west (?:towns?|streets?)|tumbleweeds?|battlements?|ramparts?"
    # Yıkık kentin meydanı: eski kentin güvercinleri orada çalmaz, taşların arasında hafif rüzgâr eser
    r"|(?:ruined|crumbling) (?:(?!in\b|on\b|of\b|with\b|and\b)[\w-]+ ){0,3}(?:plaza|square|courtyard|amphitheat(?:er|re)|colosseum)|(?:plaza|square|courtyard) of (?:a|an|the) (?:[\w-]+ )?(?:ruined|crumbling|abandoned|deserted) [\w-]+"
    r"|(?:top of|atop) (?:a|an|the) (?:[\w-]+ ){0,3}(?:towers?|walls?|crane|mast|bridge|dam|skyscraper|building)(?! of\b)|(?:suspension|rope|hanging) bridges?|viaducts?"
    r"|rooftops?(?! (?:bars?|pools?|part(?:y|ies)|restaurants?|caf(?:e|é)s?|terraces?|gardens?)\b)|edge of (?:a|an|the) (?:[\w-]+ )?(?:roof|skyscraper)|high above the (?:city|town|ground|streets?|site|valley|canyon|sea|forest|trees)"
    r"|(?:plane|airplane|aircraft|biplane) wing|wing of (?:a|an|the) (?:[\w-]+ )?(?:plane|airplane|aircraft|biplane)|ghost towns?|(?:abandoned|deserted) (?:[\w-]+ )?(?:town|village|amusement park|theme park|fairground|carnival|playground)|(?:rust(?:y|ed|ing)|abandoned|still|motionless) (?:ferris wheel|roller ?coaster|carousel))\b", re.I)
_KURU = re.compile(r"\b(?:dried(?:[- ]up)?|dry|parched|empty|waterless|cracked) (?:[\w-]+ )?(?:rivers?|streams?|brooks?|creeks?)\b|\b(?:river|stream|creek)s? (?:bed )?(?:(?:is|has|had|was|lies|been|run|now|long|completely) )+(?:dried|dry)\b", re.I)      # içinde su akmaz
_DERE_YATAGI = re.compile(r"\b(?:river|creek|stream) ?beds?\b", re.I)
_DENIZ = re.compile(r"\b(?:seas?|ocean\w*|beach\w*|harbou?rs?|coast\w*|sea(?:side|shore|water|gulls?|ports?)|shoreline|surf|ports?|whar(?:f|ves)|strait|bosph?orus|channel|tides?|tidal|lighthouse|ships?|galley|galleon)\b", re.I)
_YATAK = re.compile(r"\b(?:dried(?:[- ]up)?|dry|cracked|parched|sun-baked) (?:[\w-]+ )?(?:(?:river|lake|creek|stream|sea) ?beds?|earth|mudflats?)\b", re.I)      # _SAHTE "riverbed" sözünü siler
_ADA = re.compile(r"\b(?:(?:rocky|tropical|desert|deserted|remote|sandy|palm|lonely|uninhabited|volcanic) (?:(?!kitchen|traffic|floating|flying|sky|safety)[\w-]+ )?islands?(?! (?:resort|hotel|lobby)\b)|lighthouses?(?! (?:keeper|lamp|model|painting)\b)"
    r"|(?:pirate|sailing|cargo|cruise|viking|tall) ships?|galleons?|ship'?s (?:deck|bow|mast|helm|railing)|(?:fishing|sailing|lobster) boats?|sailboats?|trawlers?|yachts?|deck of (?:a|an|the) (?:[\w-]+ )?(?:ship|yacht|ferry|galleon|schooner))\b", re.I)
_ADA_ADI = r"(?:islands?|lighthouses?|ships?|galleons?|decks?|(?:sail)?boats?|yachts?)"
# Uçan ada, çölde kalmış gemi, hangar, müze. Adanın üstündeki mavi gök, uçan martı ve arkadaki dağ denizi susturmaz
_KARADA = re.compile(rf"\b(?:(?:floating|flying|hovering|sky) (?:[\w-]+ )?{_ADA_ADI}|{_ADA_ADI} (?:(?!with|under|beneath|beside|near|and)[\w-]+ ){{0,3}}(?:in|through|across|above|among|over|into) the (?:sky|clouds|air)|airships?|hangar|dry ?dock|museum|bottle"
    r"|(?:theme|amusement|water) park|scrap ?yard|(?:sand )?dunes|lakes?|lakeside|ponds?|canals?|pools?|bathtub|puddle|garage|trailer|boat ?(?:yard|shed|house)|(?:ships?|galleons?|(?:sail)?boats?|yachts?)\b[^.;]{0,30}\b(?:in|on|atop|across|into|of|through) (?:a|an|the) (?:[\w-]+ )?(?:deserts?|field|forest|mountain|hill|street|warehouse))\b", re.I)
_PATLAYAN = r"^(?=[\s\S]*\b(?:volcan\w*|lava|magma|crater|flames?|fire|ash|smoke)\b)[\s\S]*\berupt\w*|\beruptions?\b"      # sandıktan çıkan gölge ve küreden çıkan ışık da "erupts" ile yazılır
_DURGUN = re.compile(rf"{_PATLAYAN}|\b(?:windless|breezeless|(?:still|calm|motionless|stagnant) (?:[\w-]+ )?(?:air|night|morning|evening|day|weather)|no (?:breeze|wind)|not a (?:breath|leaf))\b", re.I)
_MINIK = re.compile(r"\b(?:miniature|tiny(?! (?:[\w-]+ )?(?:legs?|paws?|feet|hands?|fingers?|claws?|wings?|flippers?|hoo(?:f|ves)|eyes?|nose|mouth|chest|body|steps?|smile|figure|scarf|plumes?|grains?|specks?|drops?|droplets?|particles?|beads?|tears?|cracks?|fragments?|shards?|splinters?|pieces|chips?|crumbs?|sparks?|bubbles?|ripples?|pebbles?|petals?|flakes?|feathers?|chick|scratch(?:es)?|dents?|marks?|holes?|gaps?|fib(?:er|re)s?|threads?|flames?|flowers?|le(?:af|aves)|stars?|crystals?|loa(?:f|ves)|kittens?|pupp(?:y|ies)|birds?|mouse|snail|(?:[\w-]+ )?bells?)\b)|toy|dollhouse|diorama|snow ?globes?|tea ?(?:glass|cup)|teacup|bottle|tabletop|(?:screen|poster|billboard|mural|projection)s?|on (?:a|the) (?:[\w-]+ )?(?:wall|table|desk|shelf|map))\b", re.I)
HAFIF_DB = -3.0
UZAK_DB = -4.0
ZIL_DB = -8.0       # seyrek ve sivri ses: tepesi etkin değerinin 28 dB üstündedir
_SAHA = re.compile(r"\b(?:stadium|goalposts?|football|soccer|baseball|rugby)\b", re.I)      # çimi tarla sanılmasın
_UZAY = re.compile(r"\b(?:space ?(?:stations?|ships?|craft)|spacecraft|starships?|(?:outer|interstellar|(?<!a )deep) space|through space(?! (?:of|between|under|behind|beside|left)\b)|(?:void|vastness|emptiness|blackness|darkness|depths|edge) of (?:open )?space|planets?|asteroids?|galax(?:y|ies)|mars|lunar|moon(?:'s)? surface|surface of the moon"
                   # "slow orbit" kameranın kişinin çevresinde dönmesidir
                   r"|(?:earth|lunar|martian|planetary) orbit\b|(?:into|from|above|out of|reach\w*|leav\w*) orbit\b(?! (?:shot|camera|around (?:him|her|them|it|the (?:man|woman|boy|girl|couple)))\b)"
                   r"|(?<!moves )(?<!glides )(?<!drifts )in orbit\b(?! around (?:him|her|them|it|the (?:man|woman|boy|girl|couple))\b)|orbital (?:station|platform|dock|lab\w*|outpost)|(?<!camera )orbit(?:s|ing) (?:[\w-]+ ){0,3}(?:earth|planet|moon|sun|star|world)"
                   # Aya bakılan ya da önünden bulut geçen gece yeryüzündedir
                   r"|(?<!eyes )(?<!gaze )(?<!fixed )(?<!focused )(?<!trained )(?<!locked )on the moon|(?:walk|step|bound|driv|roll|trudg|hik)\w* (?:across|over) the moon"
                   r"|(?:astronauts?|cosmonauts?|rovers?|landers?|buggy)\b[^.;]{0,60}\b(?:across|over) the moon)\b", re.I)
# Yalnız yerin kendi tarifinde: düşteki uzay yeri değiştirmez, "he crawls through the dark space" bir boşluktur
_UZAYDA = re.compile(r"\b(?:in|through) (?:open |empty |dark |silent )?space(?=\W*(?:$|[.,;]|(?:with|above|near|at|and(?! time\b)|(?:under|beneath)(?! the (?:deck|floor|stairs|roof)\b)|among|far|full|filled|beside|around|surrounded|toward\w*|past|beyond|lit)\b))", re.I)
_AFET = re.compile(rf"\b(?:{_BUYUK_YANGIN}|explosions?|battle(?!ment)\w*)\b", re.I)      # kamp ateşinin yanında cırcır böceği öter, yanan ormanda ötmez
_YANGIN = re.compile(rf"{_PATLAYAN}|\b(?:fires?|wildfires?|flames|ablaze|burn(?:t|ed|ing)|charred|explosions?|battle(?!ment)\w*)\b", re.I)     # kuş ve böcek susar
_ISSIZ = re.compile(r"\b(?:abandoned|deserted|empty|ruined|post-apocalyptic)\b", re.I)
_ELDEKI = r"(?! (?:spaces?|air|hands?|eyes|mouth|pockets?|(?:[\w-]+ )?(?:cups?|mugs?|glass(?:es)?|bottles?|plates?|bowls?|bags?|box(?:es)?|baskets?|wallets?|purses?|chairs?|umbrellas?|books?|fists?|hats?|caps?|cases?|crates?|sacks?|jars?|vases?|buckets?|drawers?|frames?|cages?|lanterns?|sleeves?|pages?|trays?|shell|hook|holster)|seats?)\b)"
_SUSKUN = re.compile(rf"\b(?:abandoned|deserted|empty{_ELDEKI}|ruined|post-apocalyptic|(?<!eyes )closed{_ELDEKI}|silent|quiet|hushed|motionless|frozen in place|after closing|not a soul)\b", re.I)
# Dolu tribün uğuldar: binlerce seyircinin önünde güreşen pehlivanın sahnesinde yalnız kuş duyuluyordu. Tiyatronun, konserin, mahkemenin seyircisi susar
_SEYIRCI = re.compile(r"\b(?:(?:cheering|roaring|excited|rowdy|shouting) (?:\w+ )?(?:fans|spectators|audience|people)|(?:full of|filled with|packed with|surrounded by|lined with|thousands of|hundreds of) (?:[\w-]+ ){0,2}(?:spectators|people)|(?:packed|crowded|full) (?:grand)?(?:stands|stadium|arena))\b", re.I)
_SUSAN_SEYIRCI = re.compile(r"\b(?:theat(?:er|re)s?|operas?|concert|recital|orchestra|court ?rooms?|church|cathedral|mosque|synagogue|cinema|lecture|funeral|chess|photo(?:graph)?s?|paintings?|posters?|screens?|miniature|toy)\b", re.I)
_DURAN_SAAT = re.compile(r"^(?!.*\b(?:gears|cogs|cogwheels|clockwork|clocks|mechanism|machinery) (?:\w+ly )?(?:turn|spin|rotat|grind|tick|click|mov|whir)).*\b(?:abandoned|derelict|ruined|rust(?:ed|y)|broken|stopped|frozen|motionless|silent|still)\b", re.I | re.S)
# Garın önü, çatısı, uzaktan görünen peron: orada tren duyulmaz. Terk edilmiş, su basmış ya da buharlı trenli garda bugünün treni geçmez
_GAR_DISI = re.compile(rf"\b(?:front of|across from|outside|roof of|views? of|overlook(?:s|ing)|near|behind|opposite|past|toward\w*|to|leaves|leaving|model of|above) (?:a|an|the) (?:[\w-]+ ){{0,2}}{_RAYLI} (?:station|terminal|platform)s?\b", re.I)
_GARSIZ = re.compile(r"\b(?:abandoned|derelict|disused|overgrown|ruined|post-apocalyptic|silent|hushed|motionless|frozen in (?:time|place)|museum|diorama|flooded|submerged|sunken|closed (?:[\w-]+ ){0,2}station|station (?:is |was )?closed"
                     r"|(?:model|toy|miniature|tiny) (?:[\w-]+ )?(?:trains?|railway|station|platform|world|city|village)|steam (?:trains?|engines?|locomotives?)|victorian|(?:18|19)th[- ]century|18\d\ds?|19[0-4]\ds?|(?:seventeen|eighteen)[- ](?:hundreds?|tens|(?:twen|thir|for|fif|six|seven|eigh|nine)t(?:y|ies))|nineteen[- ](?:hundreds|tens|twenties|thirties|forties)|wild west|old west|cinema|movie theater|on (?:a|the) (?:[\w-]+ )?screen|dream(?:s|ing)? (?:of|about))\b", re.I)
_GELINLIK = re.compile(r"\b(?:brides?|bridal|gowns?|dress|wedding|veil|lace|silk|satin|velvet|ballroom|palace|throne)\b", re.I)     # "her long train rolls along the floor"
_DURAN_TREN = re.compile(r"\b(?:abandoned|derelict|wrecked|rust(?:ed|ing|y)|overgrown|parked|stationary|stopped|motionless|derailed|museum|model)\b", re.I)
_AKVARYUM = re.compile(r"\b(?:aquariums?|fish ?(?:tanks?|bowls?))\b", re.I)
_GECE = re.compile(r"\b(?:night|midnight|moonlit|moonlight|nighttime|starlit|starry (?:sky|skies)|full moon|(?:under|beneath|below) the (?:[\w-]+ )?(?:stars|moon))\b"
                   r"|^(?!.*\b(?:day(?:light|time)?|morning|dawn|sunrise|noon|midday|afternoon|sunny|sunset|sunlight|sunlit)\b).*\bcampfires?\b", re.I | re.S)      # kamp ateşi, gündüz denmediyse gecedir
_ACIK = re.compile(r"\b(?:clear|cloudless|sunny|bright blue) (?:\w+ )?sk(?:y|ies)\b|\bbright sun(?:ny|light|shine)?\b|\bsunny\b", re.I)
_KIS = re.compile(r"\b(?:snow\w*|winter\w*|frozen|icy|blizzard)\b", re.I)
_IC = re.compile(r"\b(?:(?!mush|broom|groom|bridegroom)\w*rooms?|studio|indoors?|interior|attic|basement|cellar|kitchen|library|laboratory|cabin|cockpit|workshop|museum|temple|hall|hallway"
                 r"|corridor|lobby|office|bakery|factory|hospital|apartment|spaceship|spacecraft|submarine|warehouse|theat(?:er|re)|church|prison|cell|(?:train|railway|mail|freight|passenger|dining|sleeping|subway|metro|box) ?cars?|compartment)\b", re.I)
# Tepedeki tapınağa ve yıkıntıya dışarıdan bakılır
# Uzaktaki şimşek kuru havada duyulmaz, ama yağmur sahnenin üstündeyse gök de gürler. Yaklaşan ve dinen fırtına buraya girmez.
_UZAK_SIMSEK = re.compile(r"\b(?:distant|faraway|far-?off)[ ,](?:\w+ )?(?:lightning|thunder(?:storms?)?)\b(?! of\b)(?! (?:\w+ )?(?:fad|stopp|end(?:s|ed|ing)|pass|silent|clear))"
                          r"|\b(?:lightning|thunder)\b(?: (?!(?:from|in) (?:his|her|the) (?:hands?|sword|eyes)|silent)\w+){0,3} (?:in the distance|on the horizon|far away)\b", re.I)
_DIS_YAPI = re.compile(r"^(?!.*\b(?:interior|inside|indoors?|\w*rooms?|lobby|kitchen|office|attic|basement|cellar|library|laboratory|workshop|studio|hallway|corridor|cell|apartment|hospital|museum|factory|warehouse|bakery)\b).*\b(?:ruins of|(?:on|atop) (?:top of )?(?:a|an|the) (?:[\w-]+ )?(?:hill|hilltop|mountain|mountaintop|cliff)(?! (?:of|bikes?)\b))\b", re.I)
_KAHRAMAN = re.compile(r"\b(?:he|she|they|his|her|him|their)\b|^its?\b", re.I)
_HAVA, _MEKAN = ("firtina", "yagmur"), ("saat", "tren", "su", "lokanta", "kalabalik", "gar", "kiyi", "dalga", "dere", "magara", "trafik", "kus", "gece", "ruzgar")
_ICERIDE_NET = {"magara", "su", "sualti", "saat", "tren", "gar", "lokanta", "kalabalik", "ates"}         # sesin kendisi içeride
_YOLCULU = {"saat", "tren", "gar", "lokanta", "kalabalik", "ates"}
_DISARISI = re.compile(r"[^,.;]*\b(?:outside|(?:beyond|through|past|out) the [^,.;]*window\w*|far below|in the distance)\b[^,.;]*", re.I)
_INSAN = {"lokanta", "kalabalik"}
# Penguenlerin "crowd"u insan uğultusu değildir
_SURU = re.compile(r"\b(?:penguins?|seals?|walrus\w*|sheep|lambs?|goats?|cattle|cows|geese|ducks?|pigeons|gulls|birds|ants|bees|fish|herd|flock|huddle|colony|swarm)\b", re.I)
_KISILER = re.compile(r"\b(?:people|onlookers|shoppers|vendors?|merchants?|townspeople|villagers|passengers|fans|tourists|commuters|spectators|bystanders|audience|m[ae]n|wom[ae]n|market\w*|bazaar|stalls?|street|station|stadium|square)\b", re.I)
_KAR_KUM = re.compile(r"\b(?:snow(?![- ]?white)\w*|blizzard|icy|glaciers?|(?:sand|dust) ?storms?|dunes|sahara|(?:arctic|antarctic|polar) (?!bears?\b))\b", re.I)
_GURLER = re.compile(r"\b(?:thunder\w*|lightning|rain\w*|downpour|drizzl\w*)\b", re.I)
_TREN_PARCASI = re.compile(r"\b(?:train|subway|metro|tram|railway) (?:cars?|carriages?|compartments?|cabins?|interior|seats?)\b", re.I)
_ESKI_CAG = re.compile(r"\b(?:1[0-8]th[- ]century|1[0-8]\d\ds?|(?:tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth|sixteenth|seventeenth|eighteenth|nineteenth)[- ]century|medieval|ancient|ottoman|roman|byzantine|viking|renaissance)\b", re.I)
_KONUKLAR = re.compile(r"\b(?:busy|bustling|crowd\w*|packed|lively|noisy|patrons?|customers?|guests?|drinkers?|diners|travell?ers|merchants|sailors|soldiers|people|villagers|chatter\w*|laugh(?:ter|ing))\b", re.I)
_SES_DB = {"kiyi": -2.0, "lokanta": -4.0, "kalabalik": -4.0, "saat": -3.0, "gar": -3.0, "araba": -2.0}       # konuşma uğultusu ve çark vuruşu, anlatıcıyı aynı düzeydeki yağmurdan çok örter


# Odadaki ses artık bilinmiyor: kahraman dışarı çıkıyor ya da ertesi sabah. Ateş ayrıca küle dönmüş, oda su altında kalmış olabilir
_ODA_BITER = (r"outside|outdoors|(?:out|through|past|beyond) (?:of |into |onto |to |through )?(?:the|a|an|his|her|their) (?:[\w-]+ ){0,3}(?:door|doorway|gate|threshold|street|yard|courtyard|night|snow|rain|storm|room|house|hut|cabin|forge)"
              r"|(?:steps?|walks?|runs?|rush(?:es)?|bursts?|storms?|climbs?|leaps?) out(?! of (?:the )?(?:shadows?|dark\w*)\b)|morning|dawn|sunrise|(?:next|following) day|(?:hours|days|weeks|months|years) later")
_ATES_BITER = re.compile(rf"\b(?:{_ODA_BITER}|ashes|charred|flood\w*|pitch[- ]black|(?:complete|total|utter) darkness)\b", re.I)
_ODA_BITER = re.compile(rf"\b(?:{_ODA_BITER})\b", re.I)


# Küvetin, havuzun, tepsinin suyu odayı basmaz; çekilmiş, donmuş ya da ayna gibi duran su akmaz
_SU_BASMAZ = re.compile(r"\b(?:bath ?tubs?|bath ?water|hot tubs?|(?:swimming|thermal|indoor) pools?|(?:a|the) (?:[\w-]+ )?(?:pool|sink|basin)|hammam|hamam|sauna|shower (?:stall|cabin|curtain|head)|kettle|fountains?|aquariums?|fish tanks?|miniature|toy|dollhouse|diorama|snow ?globes?"
                        r"|water (?:[\w-]+ ){0,3}(?:in|inside|into|on) (?:a|an|the|his|her) (?:[\w-]+ )?(?:glass|bowl|cup|pot|pan|tank|tub|jar|barrel|bottle|flask|vat|beaker|turbine|pipes?|screen|monitor|painting|photo(?:graph)?)"
                        r"|(?:still|stagnant|calm|motionless|glassy|mirror[- ]like|frozen) (?:[\w-]+ ){0,2}water"
                        r"|(?:flood ?)?waters? (?:(?:has|have|had|is|are|finally|slowly|now|already|quickly) )*(?:reced\w*|drain\w*|subsid\w*|retreat\w*|gone|dried|dries|froz\w*|freez\w*)|(?:receding|receded|drained) (?:flood ?)?waters?|after the flood)\b", re.I)


# "Inside the narrow alley" açık havadır. Geçit (passage, archway) kapalı da olabilir: ancak filmin dış mekânında adı geçiyorsa dışarıdadır (plan)
_SOKAK_ICI = r"\s*Inside (?:(?!(?:of|secret|hidden|underground|covered|indoor|subterranean|dollhouse)\b)[\w'-]+ ){1,4}"
_SOKAK_SONU = r"\b(?=\s*(?:$|[,.;]|(?:of|with|where|between|behind|near|beside|at|outside|in)\b))"
_SOKAKTA = re.compile(rf"{_SOKAK_ICI}(?:alley(?:way)?s?|lanes?|streets?|(?:town |city |village )?squares?|courtyards?|back ?yards?){_SOKAK_SONU}", re.I)
_GECIT = re.compile(rf"{_SOKAK_ICI}(?:interior of (?:the |an? )?(?:[\w'-]+ ){{0,3}})?(passage(?:way)?|archway|gateway|gate){_SOKAK_SONU}", re.I)      # açılan kent kapısının içi de sokağa açıktır (cy4ya4ut)


# Üstü açık tekne de öyle (yerel_30: "Inside the small round wooden boat" sahnesinde deniz susuyordu). Kamarası, ambarı olan tekne içeridir
_SANDALDA = re.compile(r"\s*(?:Elsewhere, )?(?:Inside|in|on|aboard) (?:a|an|the|his|her|their) (?:(?!toy|paper|model|cabin|of|houseboat|submarine)[\w-]+ ){0,4}(?:(?<!fishing )(?<!motor )(?<!house )(?<!patrol )(?<!cargo )boat|rowboat|dinghy|canoe|raft|skiff|kayak|gondola)"
                       r"(?= *(?:$|[,.;]|(?:on|at|under|with|beside|near|between|drifting|adrift|rocking|floating|out)\b))(?!.*\b(?:cabin|below deck|hold|wheelhouse|galley|engine|berth|bunk|garage|shed|museum|workshop|warehouse|ceiling)\b)", re.I | re.S)


# Odadan dışarı çıkan kahraman: yerin tarifi hâlâ odayı anlatsa da o sahnede ocağın, lokantanın sesi duyulmaz ("She walks out into the deep snow")
_CIKTIGI = (r"(?:the|a|an|his|her|their) (?:[\w-]+ ){0,3}(?:snow\w*|rain|storm|night|fog|mist|wind|cold|dawn|(?:sun|day|moon)light|street|yard|court ?yard|garden|field|meadow|forest|road|lane|alley|square|porch|deck|terrace|balcony|hill(?:side)?|beach|village|(?:open|cold|fresh|morning|night) air)"
            r"(?= *(?:$|[.,;]|(?:and|as|at|with|while|carrying|holding|under|beside|where|to)\b))")
_CIKTI = re.compile(rf"\b(?:steps?|walks?|runs?|rush(?:es)?|goes|heads?|bursts?|hurr(?:y|ies)|strides?|stumbles?|carries (?:[\w-]+ ){{1,6}}?)"
                    rf"(?: (?:back|straight|slowly|quickly|barefoot))? ?(?:(?:out|outside|outdoors)(?: of (?:the|his|her|their) (?!shadow|dark)[\w-]+| the door)?(?: (?:and )?(?:in|into|onto|to|on|across) {_CIKTIGI}|(?<=outside)(?= *(?:$|[.,;]|(?:and|with|as|under)\b))|(?<=outdoors)\b)"
                    rf"|(?:into|onto|across) {_CIKTIGI})", re.I)


def _icerde(yer: str) -> bool:
    ilk = yer.split(",")[0]
    return bool(re.match(r"\s*Inside\b", yer) and not _SOKAKTA.match(yer) and not _SANDALDA.match(yer) or (not re.match(r"\s*Elsewhere\b", yer) and _IC.search(ilk) and not _DIS_YAPI.search(ilk)))


# Kapısı, kırık penceresi sokağa açık duran iç mekân: kent sokağından oraya girince sokak birden susmaz, uzaktan sürer (edlce93w)
_SOKAGA_ACIK = re.compile(r"\b(?:doors?|doorway|gates?|windows?|shutters)\b(?! (?:frames?|handles?|knobs?)\b)(?: (?!closed\b|shut\b|closes\b|shuts\b|and\b|as\b|while\b)[\w-]+){0,4} (?:open|ajar)\b"
                          r"|\b(?:open|broken|shattered|glassless) (?:[\w-]+ )?(?:doors?|doorway|gates?|windows?|shutters)\b"
                          r"|\b(?:streets?|alley(?:way)?|lane|square) (?:is |lies |stretches |can be seen |visible )?(?:behind|beyond|outside|below) (?:him|her|them)?|\b(?:onto|across) the (?:[\w-]+ )?(?:cobbles|cobblestones|street|alley|square)\b", re.I)
_KAPANAN = re.compile(r"\b(?:doors?|gates?|shutters) (?:\w+ )?(?:slams?|closes?|shuts?|is (?:closed|shut|bolted|locked))\b|\b(?:closes?|shuts?|slams?|bolts?) (?:the|his|her|their) (?:[\w-]+ ){0,2}(?:doors?|gates?|shutters)\b", re.I)


# "Elsewhere" ile geçilen yer açık havadaysa filmin açık havasının sesi orada da sürer. Oda, kuyu dibi ve mağara açık hava değildir
_YANINDA = re.compile(r"\b(?:outside|below|beside|behind|beyond|near|around|above|off|beneath|under|in front of|just off|on the (?:edge|roof|steps|wall) of) (?:the|a|an) [^,.;]*", re.I)
_YERALTI = re.compile(r"\b(?:bottom of|well shaft|tunnels?|caves?|caverns?|crypts?|vaults?|bunkers?|sewers?|mines?|under(?:ground|water)|subterranean|beneath the (?:surface|water|waves|ground))\b", re.I)
_YAPIDA = re.compile(r"\b(?:greenhouse|tents?|palace|chamber|tavern|inn|shop|store|house|barn|stables?|car|bus|train|plane)\b", re.I)
_IC_KARA = re.compile(r"\b(?:mountains?|forest|woods|desert|dunes|roads?|fields?|hills?|hillside|city|town|village|streets?|square|garden|meadow|valley|river|lake)\b", re.I)        # denizden uzak yer
_UCURUM = re.compile(r"\b(?:cliffs?|canyon|gorge|chasm|ravine)\b", re.I)
_BASKA_HAVA = re.compile(r"\b(?:dry|dusty|desert|dunes|sun(?:ny|lit|light|shine)?|blue sky|starry|stars|snow\w*|moonli(?:t|ght)|planet|mars|space)\b", re.I)       # orada yağmur yağmıyor
_KIYIDA = re.compile(r"\b(?:shores?|rocks?|waves?|foam|surf|(?:open|sea|choppy|dark|deep|cold|grey|gray) (?:[\w-]+ )?water|cliffs?|piers?|docks?|jetty|quay|breakwater|reef|sand(?:y|bank)?|ships?|boats?|rowboat|dinghy|raft|deck|hull)\b", re.I)


# Durgun nehir, göl ve koy: kayığa ve kıyıya hafifçe çarpan su. Çağlayan dere kaydı sisli, düz suda yağmur gibi duyuluyordu (bvjcs0b9)
_DURGUN_SU = re.compile(r"\b(?:calm|gentle|gently|quiet|still|glassy|peaceful|serene|placid|tranquil|slow|slow-moving|smooth|misty|foggy|mirror-like)(?:,? (?!(?:of|on|in|at|by|and|the|an?|over|beside|near)\b)[\w-]+){0,3} "
                        r"(?:river(?:bank|side)?s?|canals?|lakes?|lake(?:side|shore)|lagoons?|harbou?rs?|bay|cove|marina|seas?|waters?)\b"
                        r"|\b(?:mist|fog|haze) (?:\w+ )?(?:rises?|rising|drifts?|drifting|hangs?|hanging|hovers?|hovering|curls?|curling|floats?|floating|lies|lying|settles?) (?:\w+ )?(?:from|over|above|off|on|across) (?:the |its )?(?:[\w-]+ ){0,2}(?:surface|water|river|lake|sea)\b"
                        r"|\b(?:water|river|lake|sea|surface) (?:is |lies |stays |remains )?(?:perfectly |completely )?(?:calm|still|glassy|motionless|like (?:glass|a mirror))\b", re.I)
_KAYIKLI = re.compile(r"\b(?:row ?boats?|boats?|ferry|raft|barges?|canoes?|piers?|jetty|jetties|docks?|landing stage|oars?)\b", re.I)
_NEHIR = re.compile(r"\b(?:river(?:bank|side)?s?|river banks?|canals?)\b", re.I)
_GOL = re.compile(r"\b(?:lakes?|lakeside|lakeshore)\b(?! (?:monster|house))", re.I)
# Denizi, gölü, nehri söylemeden "wooden dock over gentle rippling water": iki sahne sessizdi, sonuncusunda okyanus dalgası çalıyordu (clbi6f7x)
_SUYUN_USTU = re.compile(r"\b(?:over|on|in|above|beside|across|into|beneath|toward|against) (?:the |a )?(?:(?!of\b|a\b|the\b)[\w-]+ ){0,3}waters?\b(?!-| (?:bottle|bucket|barrel|tank|jug|pipe|pump|mill|tower|colou?r|park|bowl|trough)s?\b)|\bwater (?:\w+ly )?(?:reflects|glistens|glitters|ripples|laps|shimmers|lies|stretches)\b", re.I)
# Kuyunun içi: nemli taş, damlayan su. Sahnenin yeri orasıysa; bahçedeki kuyuya eğilen kişi dışarıdadır (dazzpn08: ilk iki sahne sessizdi, kovadan dökülen "cool stream" duvar ardında nehir sanıldı)
_FIRTINALI_DENIZ = re.compile(r"\b(?:stormy|storm-tossed|tempestuous),? (?:[\w-]+,? ){0,2}(?:seas?|oceans?|waters?|waves?|coast|shore|bay)\b", re.I)
_KUYUDA = re.compile(r"\s*(?:Elsewhere,? )?(?:(?:the )?(?:dim |dark |damp )?interior of|inside|in|deep inside|(?:at |near )?(?:the )?bottom of) (?:a|an|the) (?:(?!(?:dry|dried|empty|sand-filled|waterless|of)\b)[\w-]+,? ){0,4}well(?:[- ](?:chamber|room|house|shaft))?(?![\w-]| (?:lit|kept|worn)\b)", re.I)
_AKAN = re.compile(r"\b(?:rushing|raging|roaring|rapids?|waterfalls?|torrents?|swift|fast|wild|churning|turbulent|flood\w*|currents?|cascad\w*|white[- ]?water|rafting|swollen|foam\w*|froth\w*|crash\w*|storm\w*|surg\w*|surf|whirlpools?|(?:mountain|forest|small|narrow|shallow) (?:stream|river|brook)|streams?|brooks?|creeks?|waves|dam)\b", re.I)


def _durgun(yer: str, metin: str) -> bool:
    """Su durgun mu. Yerin tarifi söylüyorsa bütün sahnelerde öyledir; söylemiyorsa nehirde ve gölde kayık, iskele de yeter."""
    if _DURGUN_SU.search(yer) and not _AKAN.search(yer):
        return not re.search(r"\b(?:raging|roaring|rapids|waterfalls?|torrents?|storm\w*|crash\w* waves?|waves? crash\w*)\b", metin, re.I)
    return not _AKAN.search(metin) and bool(_DURGUN_SU.search(metin) or _KAYIKLI.search(metin) and (_NEHIR.search(yer) or _GOL.search(yer) or _iskelede(yer)))


def _iskelede(yer: str) -> bool:
    """İskele ya da kayık adı konmamış bir suyun üstünde mi. Deniz yazıyorsa dalgayı denizin kendisi belirler."""
    return bool(_KAYIKLI.search(yer) and _SUYUN_USTU.search(yer)) and not (_DENIZ.search(yer) or _YATAK.search(yer))


# Duvarla çevrili avlunun taşlarındaki yarık uçurum değildir (bipddbg3: güneşli eski kent avlusunda rüzgâr uğulduyordu)
def _avluda(yer: str) -> bool:
    return bool(re.search(r"\bcourtyards?\b", yer, re.I)) and not _UCURUM.search(yer)


# Yıkık, terk edilmiş dünyanın istasyonunda tren, çarşısında uğultu olmaz (yerel_18)
_YIKIK_DUNYA = re.compile(r"\b(?:post-apocalyptic|apocalyptic|ruined|abandoned|deserted|derelict|war-torn|destroyed) (?:[\w-]+ ){0,2}(?:city|cities|metropol\w*|town|world|streets?|district|skyline|suburbs?)\b", re.I)
_YAGMURDAN = re.compile(r"\b(?:soaked|drenched|rain-?soaked|dripping|sodden)\b", re.I)


def _baska_acik(yer: str) -> bool:
    if _SANDALDA.match(yer):
        return True
    ilk = _YANINDA.sub(" ", re.sub(r"^\s*Elsewhere,?\s*", "", yer).split(",")[0])
    return bool(re.match(r"\s*Elsewhere\b", yer)) and not any(k.search(ilk) for k in (_IC, _YERALTI, _YAPIDA))


def sahne_sesleri(yer: str, eylem: str = "", dindi: bool = False) -> list[tuple[str, bool, float]]:
    """[(kayıt, boğuk mu, ek dB)], en çok iki ses. yer: sahnenin geçtiği yerin tarifi, eylem: o sahnede olan, dindi: yerin yağmuru bitmiş."""
    metin = _SAHTE.sub(" ", f"{yer} . {eylem}")
    icinde = _DISARISI.sub(" ", metin)              # pencereden görünen çarşı odanın içindeymiş gibi uğuldamaz
    yeri = _DISARISI.sub(" ", _SAHTE.sub(" ", yer))         # adanın düşü, Aurora adı ya da kutup tilkisi yeri değiştirmez
    var = {ad for ad, k in _KELIME.items() if k.search(icinde if ad in _YOLCULU else _BATAN.sub(" ", metin) if ad == "sualti" else metin)}
    if _UZAY.search(metin) or _UZAYDA.search(yeri):
        return []
    if _KUYUDA.match(yer) and not (_KIS.search(metin) or _KURU.search(f"{yer} . {eylem}")):
        var |= {"magara"}
    if dindi:
        var -= {*_HAVA, "ruzgar"}
    # "The stormy sea churns": dalgalı denizdir, yağmur ve gök gürültüsü değil (ağındaki fotoğrafı bulan balıkçının yalnız son sahnesinde gök gürlüyordu)
    if "firtina" in var and not (_KELIME["firtina"].search(_FIRTINALI_DENIZ.sub(" ", metin)) or _GURLER.search(metin)):
        var = var - {"firtina"} | {"dalga"}
    if _SONUK_ATES.search(metin):
        var -= {"ates"}
    yangin = (_AFET if "ates" in var else _YANGIN).search(metin)
    if _AKVARYUM.search(metin):
        var -= {"sualti", "dalga"}
    if "ates" in var and _DISARIDA.search(yeri) and not _icerde(yer) and not _KELIME["ates"].search(_OCAKTAN.sub(" ", metin)):       # evin ocağı dışarıdan duyulmaz, yalnız ışığı görünür
        var -= {"ates"}
    if _ISSIZ.search(metin):
        var -= {"trafik"}
    if _SEYIRCI.search(icinde) and not _SUSAN_SEYIRCI.search(metin):
        var |= {"kalabalik"}
    if _SUSKUN.search(metin) or yangin:          # boş lokantada uğultu, yangında sohbet olmaz
        var -= _INSAN
    if _SURU.search(metin) and not _KISILER.search(metin):
        var -= _INSAN
    if _ESKI_CAG.search(yer) and not _KONUKLAR.search(metin):       # kayıt bugünün lokantasıdır: eski çağın hanında ancak müşteri görünüyorsa uğuldar
        var -= {"lokanta"}
    if _DURAN_TREN.search(metin):
        var.discard("tren")
    if "gar" in var and (_GARSIZ.search(f"{yer} . {eylem}") or _GELINLIK.search(f"{yer} . {eylem}") and not re.search(r"\b(?:station|platform)s?\b", yer, re.I) or not _KELIME["gar"].search(_GAR_DISI.sub(" ", icinde))):
        var.discard("gar")
    if _DURAN_SAAT.search(metin):
        var.discard("saat")
    # Kar ve kum fırtınasında gök gürlemez, yağmur yağmaz: yalnız rüzgâr uğuldar (karda kuzusunu arayan çobanın son sahnesinde gök gürlüyordu)
    if "firtina" in var and _KAR_KUM.search(metin) and not _GURLER.search(metin):
        var = var - {"firtina"} | {"ruzgar"}
    # Perona yanaşan trenin ışığı ve kapısı görünür, kamera trenin içinde değildir
    if "tren" in var and _KELIME["gar"].search(yer) and not _KELIME["tren"].search(yer) and not _KELIME["tren"].search(_TREN_PARCASI.sub(" ", icinde)):
        var = var - {"tren"} | {"gar"}
    if _ACIK.search(yer):                           # açık havada "thunder" bir benzetme ya da ayak sesidir
        var -= set(_HAVA)
    if "yagmur" in var and _UZAK_SIMSEK.search(f"{yer} . {eylem}"):
        var |= {"firtina"}
    if var & set(_HAVA):                            # fırtınanın ve yağmurun kendi rüzgârı var
        var -= {"ruzgar"}
    if "sualti" in var:
        return [("sualti", False, 0.0)]
    icerde = _icerde(yer)
    if icerde and not _KELIME["dere"].search(yeri):       # odanın içinde dökülen su nehir değildir
        var -= {"dere"}
    if not icerde or _SU_BASMAZ.search(metin):
        var -= {"su"}
    if "kus" in var and _GECE.search(metin):        # gece ormanında kuş değil böcek öter
        var = var - {"kus"} | {"gece"}
    if not icerde and not var & (set(_MEKAN) - {"kus", "gece", "ruzgar"}) and _ADA.search(yeri) and not _KARADA.search(metin) and not _MINIK.search(metin):
        var = var | {"dalga"}
    if not icerde and not var & set(_MEKAN) and (_TARLA.search(icinde) or _KOY.search(yeri) and not (_MINIK.search(metin) or _ACIKLIK.search(yeri))) and not _SAHA.search(metin):       # yerin başka sesi varsa o kalır
        var = var | {"gece" if _GECE.search(metin) else "kus"}
    if _KIS.search(metin) or yangin or var & set(_HAVA):      # karda, yangında ve yağmurda ikisi de susar
        var -= {"kus", "gece"}
    kuru = _KURU.search(f"{yer} . {eylem}")         # _SAHTE "dry creek" sözünü sildiği için ham metinde aranır; "the creek bed" aynı kuru yataktır
    if _KIS.search(metin) or kuru and not _KELIME["dere"].search(_DERE_YATAGI.sub(" ", _KURU.sub(" ", metin))):      # donmuş ya da kurumuş dere akmaz
        var -= {"dere"}
    if {"dere", "dalga"} <= var and not _DENIZ.search(metin):       # nehrin köpüklü dalgası deniz değildir (yerel_23)
        var -= {"dalga"}
    if not icerde and (var & {"dere", "dalga"} or _GOL.search(yeri) or _iskelede(yeri)) and not var & set(_HAVA) and not (_KIS.search(metin) or kuru or _MINIK.search(yeri)) and _durgun(yeri, metin):
        var = var - {"dere", "dalga"} | {"kiyi"}
    if re.search(r"\bfrozen\b", metin, re.I):
        var -= {"dalga"}
    if icerde and not _ESINTI.search(metin):        # odadan görünen uçurum esmez
        var -= {"ruzgar"}
    if _ARACTA.search(icinde) and _GIDEN.search(metin) and not _YOLSUZ.search(metin):       # yağmur ve fırtına camın ardından duyulur
        return [("araba", False, _SES_DB["araba"])] + [(a, True, IKINCI_DB + IC_DB) for a in _HAVA if a in var][:1]
    sec = [next((a for a in _HAVA if a in var), None), next((a for a in _MEKAN if a in var), None)]
    if sec == [None, "kalabalik"] and "gar" in var:         # kalabalık garda yolcuların ardından tren geçer
        sec = ["kalabalik", "gar"]
    if "ates" in var:                               # ateş önde, yerin sesi arkada; dışarıda yağmur ateşi bastırır
        sec = [sec[0], "ates"] if sec[0] and not icerde else ["ates", sec[0] or sec[1]]
        if sec == ["ates", "kiyi"] and not re.search(r"\b(?:camp|bon)fires?\b", metin, re.I):      # durgun suyun başındaki küçük ateş arkada kalır
            sec.reverse()
    if sec == [None, "kiyi"] and not yangin and (var & {"kus", "gece"} or _GOL.search(yeri) or _TARLA.search(icinde)):      # gölün kıyısında kuş, gece böcek
        sec = ["kiyi", "gece" if _GECE.search(metin) else "kus"]
    if not icerde and sec[0] is None and sec[1] in ("kus", "gece", "dalga") and (esen := _ESEN_YER.search(yeri)):      # rüzgârlı tepede yalnız kuş, rüzgârın dövdüğü kulede yalnız deniz duyuluyordu
        sec = ["ruzgar", None] if sec[1] != "dalga" and _SERT.search(esen[0]) else [sec[1], "ruzgar"]
    mahalle = not _SEHIR.search(icinde) and _MAHALLE.search(yeri)
    kent = not (icerde or any(sec) or yangin) and (_KENT.search(yeri) or mahalle) and not _KENTSIZ_YER.search(yer) and not any(k.search(_DURAN_ARABA.sub(" ", metin) if mahalle else metin) for k in (_KENTSIZ, _GECE, _KIS, _MINIK))
    if (not icerde and not any(sec) and not kent and _SEHIR.search(icinde)
            and not yangin and not any(k.search(metin) for k in (_ESKI_SEHIR, _SUSKUN))):
        return [("trafik", True, UZAK_DB)]
    if not icerde and not any(sec) and not yangin and (_ACIKLIK.search(yeri) or _YATAK.search(yer)) and not any(k.search(metin) for k in (_DURGUN, _MINIK)):
        return [("ruzgar", False, HAFIF_DB)]
    if kent:
        return [("kent", False, HAFIF_DB)]
    net = _ICERIDE_NET if _KELIME["gar"].search(yer) else _ICERIDE_NET - {"gar"}      # kulübenin yanından geçen tren duvarın ardındadır
    if icerde:                                      # önce odanın kendi sesi
        sec.sort(key=lambda a: a not in net)
    return [(a, icerde and a not in net, IKINCI_DB * i + _SES_DB.get(a, 0.0) + (IC_DB if icerde and a not in net else 0.0))
            for i, a in enumerate(x for x in sec if x)]


# Görünen arılar ya da vızıldayan kovan duyulur. Saç modeli, benzetme, süs, ölü arı ve boş kovan sayılmaz; arı yağmurda, karda ve gece uçmaz
_KOVAN = r"(?:bee ?hives?|bee[- ]box(?:es)?|apiar(?:y|ies))(?! (?:hair\w*|bun|updo|style\w*|shape\w*|oven|tomb|pattern))"
_ARI = re.compile(r"(?<!spelling )\b(?:honey|bumble)?bees\b(?!['’]? ?wax)", re.I)
_VIZILTI = re.compile(rf"\bbuzz(?:es|ing)?\b[^.;]*\b{_KOVAN}|\b{_KOVAN}[^.;]*\b(?:buzz|hum)(?:s|es|ming|zing|ing)?\b|(?:buzz|hum)(?:ming|zing|ing)? (?:sound )?(?:of|from|inside|within|from inside|from within) (?:the|a|his|her) (?:[\w-]+ ){{0,2}}{_KOVAN}", re.I)
_ARISIZ = re.compile(rf"\b(?:(?:like|as) (?:[\w-]+ ){{0,4}}bees|(?:no|without|dead|lifeless|frozen|sleeping|missing|painted|carved|embroidered|printed|drawn|engraved|toy|paper|plastic|robot\w*|mechanical|clockwork|golden|metal|giant|enormous) (?:[\w-]+ )?(?:\w+)?bees"
                     rf"|bees (?:\w+ )?(?:gone|dead|still|silent|sleep\w*|left|vanish\w*|disappear\w*|on (?:his|her|the|a) (?:shirt|dress|apron|label|jar|scarf|sweater|page|wall\w*|\w*screen|television))"
                     rf"|(?:empty|abandoned|deserted|dead|silent|burn\w*|broken|toy|miniature) (?:[\w-]+ )?{_KOVAN}|{_KOVAN} (?:is|are|stands?|lies?) (?:\w+ )?(?:empty|silent|dead|abandoned)"
                     r"|(?:photo\w*|pictures?|paintings?|drawings?|posters?|jars?|mural) of (?:[\w-]+ ){0,3}\w*bees)\b", re.I)


def _arili(metinler: list[str]) -> list[bool]:
    """Sahne başına arı vızıltısı. Kovanın canlı olduğu bir sahnede anlaşıldıysa kovanın göründüğü öteki sahnelerde de vızıldar."""
    if any(_ARISIZ.search(m) for m in metinler):
        return [False] * len(metinler)
    acik = [bool(_ARI.search(m) or _VIZILTI.search(m) or re.search(rf"\b{_KOVAN}", m, re.I) and re.search(r"\bbuzzing\b", m, re.I)) for m in metinler]
    return [a or any(acik) and bool(re.search(rf"\b{_KOVAN}", m, re.I)) for a, m in zip(acik, metinler)]


# Hayvanın boynundaki küçük zil: "the goat's bell jingles softly". Kayıt tek bir keçinin zilidir; ineğin kalın çanı, kapı ve bisiklet zili o değildir
_ZIL_TAKAN = r"\b(?:goats?|sheep|lambs?|rams?|ewes?|cats?|kittens?|dogs?|pupp(?:y|ies)|donkeys?|mules?|pony|ponies|foals?|llamas?|alpacas?|fox(?:es)?|rabbits?|collar|neck)\b"
_ZILSIZ = r"\b(?:door|bicycle|bike|shop|sleigh|wind|church|tower|school|temple|alarm|cow|cattle|hand|ship|boat|phone|counter|muffled|silent|broken)['’]?s? ?(?:[\w-]+ )?bells?\b|\b(?:no|not|never|without|stops?|stopped|silent|still(?=[.,;])|quiet|instead|imagines?|remembers?)\b|n['’]t\b"
_ZIL = re.compile(r"\bbells?\b(?! (?:tower|rope|pepper|jar))[^.,;]*?\b(?:jingl|tinkl|jangl|chim|clink)(?:e|es|ing|s)\b|\bbells? (?:\w+ly )?(?:rings?|ringing)\b|\b(?:jingl|tinkl|jangl)(?:e|es|ing) (?:(?:sound )?of )?(?:the|a|its|his|her) (?:[\w'’-]+ ){0,4}bells?\b", re.I)


def _zilli(metin: str) -> bool:
    """Sahnede hayvanın zili çalıyor mu. Zil, onu çaldıran söz ve hayvan aynı cümlede aranır."""
    return any(_ZIL.search(c) and re.search(_ZIL_TAKAN, c, re.I) and not re.search(_ZILSIZ, c, re.I) for c in re.split(r"(?<=[.!?])\s+", metin))


def _katalog() -> list[dict]:
    return json.loads((DIZIN / "katalog.json").read_text(encoding="utf-8"))


def _gok_sesi(sahne: str, kahraman: str) -> list[str]:
    """Şimşeği ya da gök gürültüsünü anlatan cümleler. Kare metninden çıkarılırlar (çizilen şimşek gökte asılı kalıyordu), sesin kanıtı ise onlardır."""
    from otonom_kareler import benzetmesiz

    if re.search(r"(?<=[\w,;]\s)Thunder\b|\bThunder(?:['’]s\b|,?\s+(?:is\s+)?an?\b)", sahne):      # atın adı
        return []
    return [c for c in re.split(r"(?<=[.!?])\s+", benzetmesiz(sahne)) if re.search(r"\b(?:thunder\w*|lightning)\b", c, re.I) and c not in kahraman]


_DUZ = str.maketrans("\u2010\u2011\u2019", "--'")        # yazar "knee\u2011deep" ve "it\u2019s raining" da yazar, kalıplar düz işareti arar


def dunya_tarifi(kahraman: str, bas: str) -> str:
    """Ana mekânın tarifi. Film hiç yer değiştirmediyse ortak başta, kahramanın ardındadır."""
    if dunya := bas[len(kahraman):].strip():
        return dunya
    c = re.split(r"(?<=[.!?])\s+", bas)[1:]
    while c and _KAHRAMAN.search(c[0]):
        c.pop(0)
    return " ".join(c)


def plan(parca_promptlari: list[str]) -> list[list[tuple[str, bool, float]]]:
    """Parça başına ortam sesleri. Prompt düzeni: "kahraman. dünya ya da yer. sahne. stil." """
    from otonom_hareket import sahneleri_ayir

    parca_promptlari = [p.translate(_DUZ) for p in parca_promptlari]
    sahneler = list(dict.fromkeys(parca_promptlari))
    kahraman, bas, ozel, _, yerler = sahneleri_ayir(sahneler)
    ozel = [" ".join([o, *_gok_sesi(s, kahraman)]) for s, o in zip(sahneler, ozel)]
    if not kahraman:                                # kahraman, yer ve stil birbirinden ayrılamadı
        return [[] for _ in parca_promptlari]
    dunya = dunya_tarifi(kahraman, bas)
    kayitli = {k["tur"] for k in _katalog()}        # kaydı kaldırılan ses atlanır, sahnenin öbür sesi sürer
    bul = {s: [x for x in sahne_sesleri(y or dunya, o) if x[0] in kayitli] for s, y, o in zip(sahneler, yerler, ozel)}
    # Meydandan dar sokağa ya da geçide giren kahraman hâlâ açık havadadır, meydanın sesi kesilmez (yerel_73: tilkinin sıkıştığı geçit)
    for s, y, o in zip(sahneler, yerler, ozel):
        gecit = y and _GECIT.match(y)
        if y and not bul[s] and not _icerde(dunya) and (_SOKAKTA.match(y) or gecit and re.search(rf"\b{gecit[1]}\b", dunya, re.I)):
            bul[s] = [x for x in sahne_sesleri(dunya, o) if x[0] in kayitli]
    # Aynı açık havada başka bir köşeye geçilince çevrenin sesi susmaz (yerel_12: taş merdivene çıkılınca kuşlar kesiliyordu). Deniz ancak su, kıyı ya da tekne anılıyorsa sürer
    deniz = not _icerde(dunya) and any(x[0] == "dalga" for x in sahne_sesleri(dunya))
    for i, (s, y, o) in enumerate(zip(sahneler, yerler, ozel)):
        if not y or _icerde(dunya) or not _baska_acik(y):
            continue
        if deniz and _KIYIDA.search(y) and not _IC_KARA.search(y) and not {x[0] for x in bul[s]} & {"dalga", "sualti", "dere", "araba"}:
            ozel[i] = f"{o} The ocean waves roll."
            bul[s] = [x for x in sahne_sesleri(y, ozel[i]) if x[0] in kayitli]
        elif not bul[s]:
            bul[s] = [x for x in sahne_sesleri(dunya, f"{y} {o}") if x[0] in kayitli and (x[0] in ("kus", "gece", "kent", "ruzgar") or x[0] == "kiyi" and _KIYIDA.search(y))]
    # Mağaradan açılan kaya tüneli de mağaradır
    for s, y, o in zip(sahneler, yerler, ozel):
        if y and not bul[s] and re.match(r"\s*Inside\b[^,.;]*\b(?:rock|stone|narrow|limestone|ice)\b[^,.;]*\b(?:tunnel|passage(?:way)?|crevice|shaft)\b", y, re.I) and any(x[0] == "magara" for x in sahne_sesleri(dunya)):
            bul[s] = [x for x in sahne_sesleri(dunya, o) if x[0] in kayitli]
    if _YIKIK_DUNYA.search(dunya):
        bul = {s: v if _KONUKLAR.search(o) else [x for x in v if x[0] not in {*_INSAN, "gar", "tren", "trafik"}] for (s, v), o in zip(bul.items(), ozel)}
    # Hava filmin ortak havasıdır: bir sahnede gök gürlüyorsa öteki yağmurlu sahneler de aynı fırtınadadır
    if any(x[0] == "firtina" for v in bul.values() for x in v):
        bul = {s: [("firtina", *x[1:]) if x[0] == "yagmur" else x for x in v] for s, v in bul.items()}
        # Filmde gerçekten fırtına varsa penceredeki "stormy sea" de o fırtınadır (yelkenini diken denizci)
        for s, y, o in zip(sahneler, yerler, ozel):
            if _FIRTINALI_DENIZ.search(f"{y or dunya} {o}") and not any(x[0] == "firtina" for x in bul[s]):
                bul[s] = [x for x in sahne_sesleri(y or dunya, f"{o} A thunderstorm rages.") if x[0] in kayitli]
    # Fırtına iki sahne arasında susmaz: önünde de ardında da yağan sahnede söz edilmese de sürer, içerideyse duvarın ardından duyulur
    yagan = [any(x[0] in _HAVA for x in bul[s]) for s in sahneler]
    hava = ". A thunderstorm rages." if any(x[0] == "firtina" for v in bul.values() for x in v) else ". Rain falls."
    islak = {y for s, y, v in zip(sahneler, yerler, yagan) if v}
    for i, (s, y, o) in enumerate(zip(sahneler, yerler, ozel)):
        ayri = y and y not in islak and re.match(r"\s*Elsewhere\b", y) and (not _baska_acik(y) or _BASKA_HAVA.search(y))      # aynı sokağın çatısı ıslanır, başka yerdeki mutfak ıslanmaz
        if not yagan[i] and any(yagan[:i]) and any(yagan[i + 1:]) and not ayri and not (_ACIK.search(f"{y or dunya} {o}") or _DINDI.search(o)):
            bul[s] = [x for x in sahne_sesleri(y or dunya, o + hava) if x[0] in kayitli]
    # Önündeki ve ardındaki sahnede uğuldayan kalabalık aradaki yakın planda susmaz (yerel_40: gardaki çocuğun yüzüne yaklaşınca insanlar kesiliyordu)
    for i in range(1, len(sahneler) - 1):
        s, y, o = sahneler[i], yerler[i] or dunya, ozel[i]
        yanlar = [k for k in (i - 1, i + 1) if (yerler[k] or dunya) == y and any(x[0] == "kalabalik" for x in bul[sahneler[k]])]
        if len(yanlar) == 2 and not any(x[0] == "kalabalik" for x in bul[s]):
            bul[s] = [x for x in sahne_sesleri(y, f"{o} The crowd of people moves past.") if x[0] in kayitli]
    # Yağmurdan içeri giren kahramanın ardından yağmur duvarın dışında sürer (yerel_37: sırılsıklam koşan kız saatçiye girince yağmur bıçakla kesiliyordu)
    iceri = set()
    for i in range(1, len(sahneler)):
        (once, y0, o0), (s, y, o) = ((sahneler[k], yerler[k], ozel[k]) for k in (i - 1, i))
        simdi, onceki = f"{y or dunya} {o}", f"{y0 or dunya} {o0}"
        if (y and any(x[0] in _HAVA for x in bul[once]) and not any(x[0] in _HAVA for x in bul[s]) and _icerde(y) and (once in iceri or not _icerde(y0 or dunya) and _YAGMURDAN.search(f"{onceki} {o}"))
                and bool(_GECE.search(simdi)) == bool(_GECE.search(onceki)) and not (_YERALTI.search(y) or _BASKA_HAVA.search(y) or _ACIK.search(simdi) or _DINDI.search(o))):
            bul[s] = [x for x in sahne_sesleri(y, o + hava) if x[0] in kayitli]
            iceri.add(s)
    for once, s, y, o in zip(sahneler, sahneler[1:], yerler[1:], ozel[1:]):
        metin = f"{y} {o}"
        if (y and not bul[s] and any(x[:2] == ("kent", False) for x in bul[once]) and _icerde(y) and _SOKAGA_ACIK.search(metin)
                and not any(k.search(metin) for k in (_KAPANAN, _YERALTI, _KENTSIZ, _GECE, _KIS, _YANGIN, _UZAY, _MINIK))):
            bul[s] = [("kent", False, HAFIF_DB + IC_DB)]
    # Giden araba bir sonraki sahnede de gider: yol sözü geçmese de kahraman hâlâ içindeyse ve araba durmadıysa sürer
    for once, s, y, o in zip(sahneler, sahneler[1:], yerler[1:], ozel[1:]):
        if any(x[0] == "araba" for x in bul[once]) and not any(x[0] == "araba" for x in bul[s]):
            suren = [x for x in sahne_sesleri(y or dunya, f"{o} The car drives on.") if x[0] in kayitli]
            bul[s] = suren if any(x[0] == "araba" for x in suren) else bul[s]
    # Odadaki ocak ikinci sahnede susmaz: aynı odada kalındıkça ve söndüğü yazmadıkça yanar (alz5c0g9: demirci ocağının sesi ilk sahnede kesildi)
    for (once, y0), (s, y, o) in zip(zip(sahneler, yerler), list(zip(sahneler, yerler, ozel))[1:]):
        if (any(x[0] == "ates" for x in bul[once]) and not any(x[0] == "ates" for x in bul[s]) and (y or dunya) == (y0 or dunya)
                and _icerde(y or dunya) and not _ATES_BITER.search(o)):
            suren = [x for x in sahne_sesleri(y or dunya, f"{o} The fire crackles.") if x[0] in kayitli]
            bul[s] = suren if any(x[0] == "ates" for x in suren) else bul[s]
    # Su basmış odada kalındıkça su da susmaz (b5t229ac: ev su altındaydı, hiç su sesi yoktu)
    for (once, y0), (s, y, o) in zip(zip(sahneler, yerler), list(zip(sahneler, yerler, ozel))[1:]):
        if any(x[0] == "su" for x in bul[once]) and not any(x[0] == "su" for x in bul[s]) and (y or dunya) == (y0 or dunya) and not _ODA_BITER.search(o):
            suren = [x for x in sahne_sesleri(y or dunya, f"{o} The floodwater rises.") if x[0] in kayitli]
            bul[s] = suren if any(x[0] == "su" for x in suren) else bul[s]
    # Aynı açık yerde ses sahneden sahneye değişmez: bir sahnede "the grass moves in the wind" diye kuşlar susmaz, bir sahnede esen rüzgâr ötekinde kesilmez
    for s, y, o in zip(sahneler, yerler, ozel):
        ayni = [bul[z] for z, v in zip(sahneler, yerler) if z != s and (v or dunya) == (y or dunya) and not _icerde(y or dunya)]
        kus = next((v for v in ayni if v and v[0][0] in ("kus", "gece", "kent")), None)
        if kus and kus[0][0] == "kent" and _UCURUM.search(f"{y or dunya} {o}") and not _avluda(y or dunya):         # uçurumun başında kent sokağının güvercinleri değil rüzgâr duyulur
            bul.update({z: [("ruzgar", False, HAFIF_DB)] for z, v in zip(sahneler, yerler) if (v or dunya) == (y or dunya) and [x[0] for x in bul[z]] == ["kent"]})
        elif [x[0] for x in bul[s]] == ["ruzgar"] and kus and not _SERT.search(o):
            bul[s] = kus
        elif (not bul[s] or bul[s] == [("trafik", True, UZAK_DB)]) and any(v and v[0][0] == "ruzgar" for v in ayni) and not _DURGUN.search(o) and not _YANGIN.search(o):
            bul[s] = [("ruzgar", False, HAFIF_DB)]
    # Yağmur dindiyse, yeniden yağdığı yazılana dek öteki sahnelerde de yağmaz
    dindi = False
    for s, y, o in zip(sahneler, yerler, ozel):
        yagiyor = bool(_HALA_YAGAN.search(o))
        dindi = not yagiyor and (dindi or bool(_HAVA_BITTI.search(o)))
        if dindi and any(x[0] in _HAVA for x in bul[s]):
            kalan, yeni = [x for x in bul[s] if x[0] not in _HAVA], [x for x in sahne_sesleri(y or dunya, o, dindi=True) if x[0] in kayitli]
            bul[s] = yeni if len(yeni) >= len(kalan) else kalan
    for s, y, o in zip(sahneler, yerler, ozel):
        if _icerde(y or dunya) and _CIKTI.search(o):
            disari = o + hava if any(x[0] in _HAVA for x in bul[s]) and not re.search(r"\b(?:calm|sun\w*|dawn|clear|blue)\b", o, re.I) else o
            bul[s] = [x for x in sahne_sesleri("Outdoors.", disari) if x[0] in kayitli]
    # Arılar yerin sesine eklenir, yerin kendi sesi değişmez
    metinler = [_DISARISI.sub(" ", f"{y or dunya} . {o}") for y, o in zip(yerler, ozel)]
    for s, m, var in zip(sahneler, metinler, _arili(metinler) if "ari" in kayitli else []):
        if var and not {x[0] for x in bul[s]} & {*_HAVA, "sualti", "araba", "gece"} and not any(k.search(m) for k in (_GECE, _KIS, _YANGIN, _UZAY)):
            bul[s] = [*bul[s], ("ari", False, 0.0)]
    # Yakından görünen keçinin zili sallanıyor, hiç duyulmuyordu (bipddbg3)
    for s, y, o in zip(sahneler, yerler, ozel):
        if "zil" in kayitli and _zilli(o) and not {x[0] for x in bul[s]} & {"sualti", "araba"} and not _UZAY.search(f"{y or dunya} . {o}"):
            bul[s] = [*bul[s], ("zil", False, ZIL_DB)]
    return [bul[p] for p in parca_promptlari]


def _duyulan(x: np.ndarray, sr: int) -> float:
    """Kaydın duyulan bölümünün etkin değeri: gök gürlemesi ve motor uğultusu düzeyi doldurup yağmuru aşağı itmesin."""
    import sfx_miks as sm

    f = np.fft.rfftfreq(len(x), 1 / sr)
    ust = np.fft.irfft(np.fft.rfft(x, axis=0) * (f >= DUYULAN_HZ)[:, None], len(x), axis=0)
    return max(sm.rms(ust), sm.rms(x) * 10 ** (-DUYULAN_EN_COK_DB / 20))


def _bogukla(x: np.ndarray, sr: int) -> np.ndarray:
    f = np.fft.rfftfreq(len(x), 1 / sr)
    return np.fft.irfft(np.fft.rfft(x, axis=0) / np.sqrt(1 + (f / IC_KESIM_HZ) ** 4)[:, None], len(x), axis=0).astype(np.float32)


def iz(ses: np.ndarray, sahneler: list[list[tuple[str, bool, float]]], baslar: list[float], sr: int, oku, tohum: int = 0,
       basa_don: bool = False) -> np.ndarray:
    """Stereo ortam katmanı [n, 2], `ses` uzunluğunda. Aynı ses süren sahnelerde kayıt kesilmeden akar; yalnız düzeyi değişir.
    oku(yol) -> [n, 2]. basa_don: son sahneden ilk sahneye de öteki sahneler gibi geçilir, kayıt başa dönerken de kesilmez."""
    import sfx_miks as sm
    from muzik_kutuphanesi import basa_bagla
    from otonom_audio import SON_DONUS, SON_SONME

    n = len(ses)
    f = min(n, int(SON_SONME * sr))
    katalog = {k["tur"]: k for k in _katalog()}
    aktif, adim = sm.konusma_zarfi(ses)
    ref = sm.rms(ses[:len(aktif) * adim].reshape(len(aktif), adim)[aktif]) if aktif.any() else 0.1
    t = np.arange(0, n + sr // 100, sr // 100)      # düzey eğrisi 10 ms'lik adımlarla kurulur
    cikti = np.zeros((n, 2), np.float32)
    kenarlar = [*baslar, n / sr + 1]

    def kayit(ad, boguk):
        if katalog[ad]["lisans"] not in LISANSLAR:
            raise ValueError(f"{ad}: lisans {katalog[ad]['lisans']}")
        ham = oku(str(DIZIN / katalog[ad]["dosya"]))
        duyulan = 1.0 if boguk else sm.rms(ham) / (_duyulan(ham, sr) + 1e-9)      # içeriden duyulan boğuk ses kısık kalır
        kay = tohum % 7 * sr                        # her video kaydın başka yerinden başlar
        ek = f * basa_don
        ham = sm.dongu(ham, n + kay + ek)[kay:]
        ham = basa_bagla(ham[ek:], ham[:ek]) if ek else ham
        if boguk:
            seviye = sm.rms(ham)
            ham = _bogukla(ham, sr)
            ham = ham * np.float32(min(4.0, seviye / (sm.rms(ham) + 1e-9)))
        return ham, duyulan

    for ad, boguk in dict.fromkeys((a, b) for s in sahneler for a, b, _ in s):
        duzey = np.zeros(len(t))
        for s, x, y in zip(sahneler, kenarlar, kenarlar[1:]):
            db = next((d for a, b, d in s if (a, b) == (ad, boguk)), None)
            if db is not None:
                duzey[(t >= x * sr) & (t < y * sr)] = 10 ** (db / 20)
        k = int(GECIS_SN * 100)
        duzey = np.convolve(np.pad(duzey, k, mode="wrap" if basa_don else "edge"), np.hanning(k + 2)[1:-1] / np.hanning(k + 2).sum(), "same")[k:-k]
        ham, duyulan = kayit(ad, boguk)
        if (ad, boguk) == ("firtina", True) and "yagmur" in katalog:      # duvar fırtınanın yağmurunu silip yalnız gürlemeyi bırakıyordu
            y, _ = kayit("yagmur", True)
            ham = ham + y * np.float32(sm.rms(ham) * 10 ** (IC_YAGMUR_DB / 20) / (sm.rms(y) + 1e-9))
        ham = ham * np.float32(duyulan * ref * 10 ** (ARA_DB / 20) / (sm.rms(ham) + 1e-9))
        cikti += ham * np.interp(np.arange(n), t, duzey).astype(np.float32)[:, None]
    cikti *= sm.ducking_kazanci(ses, n, azalt_db=SOZ_DB - ARA_DB, atak=0.08, tutma=0.25, birakma=0.6, son=SON_DONUS)[:, None]
    g = min(n, int((0.01 if basa_don else 0.4) * sr))
    cikti[:g] *= np.linspace(0, 1, g, dtype=np.float32)[:, None]
    if not basa_don:
        cikti[n - f:] *= np.linspace(1, 0, f, dtype=np.float32)[:, None]
    return cikti
