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
_SESSIZ = re.compile(r"(?:Who|What|Where|Why|How|When|Will|Is|Are|Can|Could|Does|Do|Did|Has)\b[^.!?]*\?|"          # "Who keeps stealing the fish?"
                     r"(?:(?:The\s+)?(?:Days|Weeks|Months|Years|Hours|Seasons|Winters)\s+(?:pass|go|fly|slip)(?:\s+by)?(?:\s+(?:in|with|like|to)\b[^.!?|]*)?|[\w-]+\s+(?:hundred\s+|thousand\s+)?(?:days|weeks|months|years|hours|minutes)\s+(?:later|pass|go\s+by))[.!]|"
                     r"[^.!?|]*\b(?:did\s+not|didn['’]t)\s+(?:survive|make\s+it|come\s+back|return|wake\s+up)\b[^.!?]*[.!]|"          # "The mare did not survive the night": kareye ikinci bir at çiziyordu
                     r"(?:Inside|Somewhere)\s+[^.!?|]*?\bsomething\s+(?:[a-z]+\s+)?(?:clinks|rattles|knocks|scratches|ticks|creaks|clicks|thumps)[.!]|"          # "Inside the belly something metallic clinks" (Truva atı, 263. tur)
                     r"(?:Mallets|Hammers|Bells|Drums|Axes|Chisels|Voices|Footsteps|Engines|Horns|Cartwheels)\s+(?:knock|ring|clang|echo|tap|pound|thud|beat|murmur|sound|hum|blare|rattle|chime)\s+(?:out\s+)?(?:somewhere|in\s+the\s+distance|far\s+(?:off|away))\b[^.!?|]*[.!]|"          # "Mallets knock somewhere behind them" (tersane, 265. tur)
                     r"(?:The|His|Her|Their)\s+(?:[a-z]+['’]s?\s+)?(?:shouts?|voices?|cry|cries|screams?|words?|calls?|footsteps|laughter|answers?|songs?)\s+(?:is|are|gets?|disappears?|vanish(?:es)?|drowns?)\s+(?:lost|drowned(?:\s+out)?|swallowed|carried\s+(?:away|off)|in|under)\b[^.!?|]*[.!]|"          # "The captain's shout is lost in the creak of timber" (Haliç 1453, 268. tur)
                     r"(?:A|The|One|Somewhere\s+a)\s+(?:(?:distant|faint|far-off|lone|single|low|thin)\s+)?(?:bugle|horn|trumpet|siren|whistle|bell|drum|gong|foghorn)\s+(?:(?:sounds?|calls?|blows?|echo(?:es)?|wails?|moans?|cries|answers?|beats?|tolls?)\s+)(?:\w+ly\s+)?(?:from|in|across|over|far|somewhere|behind|beyond|down|up|through|out)\b[^.!?|]*[.!]|"          # "A bugle sounds thinly from the valley" (1915, 268. tur)
                     r"(?:The|A)\s+(?:(?:distant|faint|far-off|muffled|soft|low)\s+)?(?:calls?|cry|cries|songs?|laughter|shouts?|shouting|voices?|sounds?|music|hum|murmur|clatter|clang|ringing|barking|chatter|singing)\s+of\s+[^.!?|]*?\b(?:drifts?|floats?|rises?|echo(?:es)?|carries|carry|rings?|comes?|fades?|reach(?:es)?|spills?)\b[^.!?|]*[.!]|"          # "The call of a street vendor drifts up" (çarşının damı, 267. tur): satıcı kareye girerdi
                     r"(?:A|An|Some|Another)\s+(?:[a-z]+\s+)?(?:child|children|baby|babies|dog|dogs|man|woman|men|women|cow|rooster|owl|wolf|goat|horse)\s+(?:coughs?|cr(?:y|ies)|sobs?|barks?|howls?|calls?|laughs?|sings?|whimpers?|wails?|crows?|hoots?|bleats?|whinn(?:y|ies)|moos?|shouts?|snores?)\s+(?:inside|outside|somewhere|upstairs|downstairs|next\s+door|far\s+(?:off|away)|in\s+the\s+(?:distance|next\s+room|dark))(?:\s+[^.!?|]*)?[.!]|"          # "A child coughs inside" (kanyon kliniği, 266. tur): duyulan çocuk kareye girerdi
                     r"(?:The|Its|Her|His)\s+(?:(?:long|deep|low|great)\s+)?blast\s+(?:rolls|echoes|rings|carries|booms|travels|sweeps|fades|dies)\b[^.!?|]*[.!]|"          # "The blast rolls down the valley" (boruyu çalan nine, 265. tur): patlama çiziliyor, duyulan borunun sesidir
                     r"(?:The\s+)?(?:Seagulls|Gulls|Dogs|A\s+dog|Crows|(?:Church\s+)?[Bb]ells)\s+(?:cry|barks?|call|caw|ring|toll)\s+(?:out\s+)?somewhere\b[^.!?|]*[.!]|"          # "Seagulls cry somewhere beyond the open door" (kayıkhane, 262. tur)
                     r"Sparks\s+[^.!?]*\b(?:from|off)\s+(?:the|his|her)\s+(?:whetstone|sharpening\s+stone|(?:hand\s+|wood\s+)?plane|sandpaper|chisel|wood|planks?)[.!]|"          # elde bilenen keski kıvılcım saçmaz; oğlan ejderha başına kıvılcım saçan demir tutuyordu (Viking tersanesi, 2 Ocak provası)
                     r"(?:What\s+comes\s+out|It|That|The\s+(?:[\w-]+\s+)?(?:sound|noise|note|voice|melody|song|tune|music))\s+(?:sounds?|smells?|tastes?)\s+like\s+[^.!?]+[.!]|"          # "What comes out sounds like a cat in a washing machine"
                     r"(?:He|She|It|They|Nobody|(?:The|His|Her)\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:has|have|hasn['’]t|haven['’]t)\s+(?:not\s+|never\s+)?(?:eaten|slept|spoken|drunk|heard|seen|left|been|trusted|smiled|laughed|cried|played|visited|called|sung|danced|rested)\b"
                     r"(?=[^.!?]*\b(?:for|since|in)\s+(?:(?:about|almost|nearly|over|the\s+last)\s+)?(?:[\w-]+\s+){0,3}?(?:days?|nights?|weeks?|months?|years?|hours|decades|war|childhood|winter|summer)\b|[^.!?]*\bthat\b)[^.!?]*[.!]|"          # "The king has not eaten for nine days"
                     r"(?:Then\s+)?(?:Silence|Stillness|Quiet|Nothing|A\s+(?:long\s+|brief\s+|short\s+)?(?:pause|beat|silence)|Here|There|(?:Then\s+)?[Ss]omething\s+(?:knocks|taps|answers|whispers|calls|shouts|growls)(?:\s+back)?|(?:Everything|All|The\s+(?:room|world|screen))\s+(?:goes|turns|is)\s+(?:completely\s+|suddenly\s+|pitch\s+)?(?:black|dark))[.!]|"
                     r"The\s+(?:king|queen|sultan|emperor|empress|pharaoh|tsar|boss|gods?)\s+(?:does\s+not|doesn['’]t|never|hates\s+to)\s+(?:like|likes|waits?|forgives?|forgets?|sleeps?)\b[^.!?,;]*[.!]|"          # "The king does not like to wait" (Benin, 222. tur): saraydaki kral kareye giriyordu
                     r"Not\s+a\s+(?:single\s+)?[a-z]+[.!]|"          # "Not a single hole."
                     r"(?:He|She)\s+lets\s+(?:it|him|her|them)\.|It\s+goes\s+where\s+it\s+likes\.|(?:One|Two|Three)\s+fingers?,\s+a\s+turn,\s+(?:one|two|three)\s+fingers?\.|Nobody\s+(?:says|knows|asks)\s+[^.]*\.|"          # 226. tur
                     r"One\s+never\s+knows\.|(?:And\s+)?[Tt]here\s+it\s+comes\s+back,\s+[^.]*\.|The\s+[a-z]+\s+is\s+not\s+allowed\s+to\s+[^.]*\.|[A-Z][a-z]+\s+years\s+sit\s+down\s+[^.]*\.|It\s+walks\s+through\s+all\s+the\s+empty\s+[^.]*\.|"          # 229. tur
                     r"It\s+could\s+be\s+[^.,]+,\s+it\s+could\s+be\s+[^.]+\.|(?:He|She)\s+has\s+counted\s+(?:them|it)\s+[^.]*\.|By\s+the\s+[a-z]+\s+[a-z]+\s+they\s+have\s+come\s+to\s+an\s+agreement\.|Nobody\s+is\s+allowed\s+to\s+[^.]*\.|"          # 228. tur
                     r"For\s+[a-z]+\s+(?:days|weeks|months|years|hours|nights)\s+(?:they|he|she)\s+(?:have|has)\s+[^.]*\.|The\s+splash\s+is\s+(?:small|big|tiny|huge|loud|quiet)\.|"
                     r"Nobody\s+(?:on|in|at|from)\s+(?:this|the)\s+[a-z]+\s+[^.]*\.|(?:He|She)\s+(?:sees|knows|feels)\s+it\s+a\s+(?:second|moment|heartbeat)\s+before\s+it\s+happens\.|Too\s+[a-z]+\.|"          # 227. tur
                     r"The\s+(?:fire|rain|wind|clock|sea)\s+does\s+(?:all\s+)?the\s+talking\.|[A-Z][a-z]+,\s+[^.]*\bwhere\s+(?:everybody|everyone|they)\s+(?:all\s+)?said\.|"
                     r"(?:He|She|They)\s+ha(?:s|ve)\s+[a-z]+\s+(?:seconds|minutes|heartbeats),\s+(?:perhaps|maybe|no\s+more|at\s+most)\b[^.]*\.|(?:Everyone|Everybody)\s+is\s+in\s+a\s+hurry\b[^.]*\.|(?:He|She)\s+counts\s+the\s+(?:finger|word|silence)\.|"          # 230. tur
                     r"(?:The\s+)?[Mm]usic\s+is\s+only\s+in\s+(?:his|her)\s+head\.|This\s+time\s+it\s+does\s+not\s+come\s+(?:down|back)\.|One\s+(?:finger|hand|word|step|look|breath)\s+is\s+enough\.|(?:Nobody|No\s+one)\s+is\s+watching\b[^.]*\.|"          # 231. tur
                     r"All\s+of\s+them\s+have\s+come\s+home\s+but\s+one\.|This\s+time\s+(?:he|she)\s+is\s+right\.|Somebody\s+is\s+at\s+home:[^.]*\.|Too\s+(?:thick|thin|long|short),\s+here,[^.]*\.|[A-Z][a-z]+\s+(?:days|weeks|years)\s+(?:he|she)\s+has\s+not\s+been\s+allowed\b[^.]*\.|It\s+is\s+(?:darker|colder|quieter)\s+than\s+that\.|"
                     r"[A-Z][^.]*,\s+(?:his|her)\s+(?:mother|father|grandmother|grandfather|master|teacher)\s+used\s+to\s+say\b[^.]*\.|Nothing\s+has\s+happened\s+(?:for|since)\b[^.]*\.|One\s+does\.|"
                     r"[A-Z][^.,]*,\s+says\s+the\s+(?:strip|nose|wind|river|sea)\.|"          # 243. tur
                     r"(?:Gold|Red|Blue|Green|White|Black|Silver|Yellow)(?:\s+again)?\.|"          # "names the colors. Gold. Red. Gold again." (dokumacı, 252. tur): söylenen renk, resme boya olarak giriyordu
                     r"For\s+this\s+(?:he|she)\s+was\s+offered\b[^.]*\.|Something\s+creaks,\s+and\s+it\s+is\s+not\s+[^.]*\.|"          # 242. tur
                     r"[A-Z][^.,]*,\s+says\s+the\s+one\s+in\s+[^.]*\.|(?:Somebody|Someone)\s+has\s+(?:read|played|loved|worn|used|opened)\s+(?:this|it)\b[^.]*\.|Nobody\s+has\s+told\s+(?:it|him|her|them)\s+that\b[^.]*\.|(?:His|Her)\s+hands\s+have\s+been\s+(?:having|doing)\s+this\b[^.]*\.|"          # 241. tur
                     r"Pale,\s+as\s+long\s+as\s+a\s+[a-z]+,\s+it\s+has\s+never\b[^.]*\.|(?:Two|Three|Four|Five)\s+lines,[^.]*\.|The\s+machine\s+hums\s+(?:him|her)\b[^.]*\.|[A-Z]\s+is\s+for\s+the\s+[a-z]+,[^.]*\.|It\s+has\s+taken\s+[a-z]+\s+(?:nights|days|weeks),\s+and\s+it\s+will\s+live\b[^.]*\.|It\s+has\s+chosen\s+an?\s+[A-Z][a-z]+,[^.]*\.|"          # 240. tur
                     r"The\s+[a-z]+\s+has\s+read\s+the\s+situation\b[^.]*\.|The\s+last\s+(?:bus|train|boat|tram)\s+is\s+an?\s+[a-z]+\s+late\b[^.]*\.|(?:He|She)\s+has\s+told\s+the\s+worm\b[^.]*\.|No\s+[a-z]+\s+for\s+(?:two|three|four|five|six|seven)\s+(?:days|weeks|months)\.|"
                     r"(?:Nobody|No\s+one)\s+asks\s+for\s+a\s+name\b[^.]*\.|The\s+(?:horn|cup|bottle|bowl)\s+goes\s+round\.|Green,\s+(?:he|she)\s+says,\s+wait\.|Then\s+the\s+air\s+does\s+its\s+work\.|"          # 239. tur
                     r"[^.:]*:\s+(?:his|her)\s+knees\s+have\s+already\s+voted\.|Something\s+rings,[^.]*\.|The\s+(?:biggest|oldest|last|smallest)\s+[a-z]+\s+has\s+been\s+holding\s+its\s+breath\b[^.]*\.|The\s+[a-z]+\s+note\s+is\s+the\s+right\s+one\.|(?:[A-Z][a-z]+\s+)?[a-z]+\s+(?:a\s+)?chair\s+scrapes,\s+and\s+someone\s+[^.]*\.|"
                     r"(?:He|She)\s+(?:calls|tells)\s+nobody\.|Foam,\s+then\s+silence\.|(?:He|She)\s+does\s+not\s+ask\s+where\b[^.]*\.|(?:He|She)\s+says\s+the\s+[a-z]+\s+is\s+not\s+(?:ready|finished|done)\.|The\s+[a-z]+\s+changes\s+hands\s+[^.]*\.|"          # 238. tur
                     r"[A-Z][a-z]+\s+is\s+the\s+one\s+that\s+matters\.|When\s+the\s+tape\s+runs\s+out\s+(?:he|she)\s+is\s+only\s+at\s+the\s+beginning\.|The\s+wood\s+wants\s+to\s+[^.]*\.|Nothing\s+(?:cracks|breaks|happens)\.|(?:He|She)\s+hears\s+(?:himself|herself)\s+[^.]*\.|"
                     r"Into\s+the\s+[a-z]+,\s+out\s+of\s+the\s+[a-z]+\b[^.]*\.|(?:First|Second|Third|Fourth|Last)\s+try\.|[A-Z][a-z]+(?:-[a-z]+)?\s+of\s+them\s+agree\b[^.]*\.|The\s+lie\s+is\s+[^.]*\.|Gone\.|The\s+(?:emperor|king|queen|sultan|pope)\s+would\s+like\s+[^.]*\.|"          # 237. tur
                     r"(?:The\s+(?:sound|echo)\s+goes\s+out\s+over|[A-Z][a-z-]+\s+bars\s+(?:he|she)\s+has\s+to\s+wait)\s*[^.]*\.|At\s+[a-z-]+\s+(?:he|she)\s+gets\s+lost\.|Now\.|(?:He|She|It)\s+is\s+(?:not\s+in\s+a|in\s+no)\s+hurry\.|"
                     r"The\s+(?:sun|moon|train|bus|rain)\s+has\s+been\s+late\s+before\.|Under\s+the\s+(?:floor|stairs|roof|bed)\s+(?:somebody|someone)\s+[^.]*\.|"          # 236. tur
                     r"The\s+(?:sea|river|desert|sand|earth|ice|forest)\s+has\s+(?:kept|hidden|held)\s+it\s+for\s+[^.]*\.|It\s+sighs\.|The\s+letter\s+[A-Z]\s+has\s+[^.]*\.|(?:It|The\s+[a-z]+)\s+has\s+(?:come|gone|been)\s+with\s+(?:him|her)\s+to\s+[^.]*\.|It\s+answers\s+from\s+[^.]*\.|"
                     r"(?:Two|Three|Four)\s+languages\s+[^.]*\.|(?:He|She)\s+has\s+(?:run|walked|ridden|climbed)\s+since\s+[^.]*\.|The\s+(?:mountains|hills|stars|trees|river|sea|city|road)\s+waits?\.|Somewhere\s+(?:below|above),\s+without\s+knowing\s+it,\s+[^.]*\.|"          # 235. tur
                     r"(?:He|She)\s+(?:does\s+not\s+reach\s+for|could\s+leave)\s+it\.|The\s+other\s+(?:twenty|thirty|forty|fifty|sixty|ninety)[a-z-]*\s+[^.]*\.|The\s+(?:custard|dough|tea|snow|river|night)\s+takes\s+its\s+time\.|It\s+does\s+not\s+(?:even\s+)?notice\.|"
                     r"(?:His|Her)\s+(?:hair|coat|hands|clothes|apron)\s+smells?\s+of\s+[^.]*\.|"          # 234. tur
                     r"The\s+(?:river|sea|wind|rain|snow|mountain|ice|desert|forest)\s+has\s+never\s+(?:read|heard|learned|seen|asked|signed)\s+[^.]*\.|The\s+(?:ice|house|wind|river|sea|forest|city|ship)\s+(?:talks|mumbles|mutters|sighs|murmurs)\s+in\s+its\s+sleep\.|"
                     r"[A-Z][a-z]+\s+years\s+they\s+have\s+[^.]*\.|It\s+answers\s+with\s+an?\s+(?:click|creak|squeak|groan|sigh|crack|pop)\.|(?:He|She)\s+has\s+[a-z]+\s+(?:breaths|seconds|heartbeats|minutes)\s+before\s+[^.]*\.|"
                     r"The\s+(?:door|wall|clock|house|mirror|sea|moon|stone|window)\s+looks\s+(?:back\s+)?at\s+(?:him|her|them)\.|"          # 233. tur
                     r"(?:He|She)\s+calls\s+it\s+(?:a\s+name|names)\.|Between\s+the\s+(?:crackling|static|noise|hiss(?:ing)?)\s+there\s+is\s+[^.]*\.|One\s+word\.|"          # 232. tur
                     r"(?:Twenty|Thirty|Forty|Fifty|Sixty|Seventy|Eighty|Ninety)(?:-[a-z]+)?\.|(?:He|She)\s+does\s+not\s+run\.|"
                     r"The\s+(?:boy|girl|man|woman)\s+does\s+not\s+(?:shout|scream|cry|speak|answer)\.|It\s+has\s+never\s+been\s+an?\s+[^.,]*\.|"
                     r"The\s+(?:wind|clock|silence)\s+keeps\s+score\.|Neither\s+of\s+(?:them|the\s+two)\s+(?:is\s+going\s+to|will|wants\s+to|means\s+to|dares\s+to)\s+[^.]*\.|It\s+answers\.|It\s+does\s+not\s+take\s+(?:him|her|them)\s+seriously\.|"          # 225. tur
                     r"The\s+(?:last\s+|first\s+)?note\s+(?:hangs|floats|stays|lingers|trembles)\s+in\s+the\s+[a-z]+\.|The\s+dent\s+has\s+the\s+shape\s+of\s+[^.]*\.|The\s+(?:[a-z]+\s+){1,5}gets\s+it\s+back,\s+plus\s+[^.]*\.|"
                     r"(?:One|Two|Three|Four|A\s+few)\s+(?:moves|beats|seconds|minutes|heartbeats)\.|"
                     r"(?:It|He|She)\s+gets\s+there\s+first\.|That\s+leaves\s+no\s+[a-z]+\s+for\s+[^.]*\.|(?:One|A)\s+[a-z]+\s+(?:too\s+many|more|less),?\s+and\s+[^.]*\bwould\b[^.]*\.|"
                     r"No\s+[a-z]+\s+has\s+(?:come|passed|stopped|been|arrived)\s+[^.]*\b(?:years|months|weeks)\.|Left\s+over\s+right,\s+under(?:,\s+pull)?\.|(?:Then\s+)?(?:he|she)\s+counts\s+again\s+and\s+[^.]*\.|"          # 224. tur
                     r"(?:Down|Up|Out|Over|Far)\s+(?:there|below|away|in\s+the\s+dark),?\s+(?:somebody|someone)\s+[^.!?]*[.!]|"          # "Down there somebody lifts an arm" (fener, 223. tur): uzaktaki kişi denetçiye kişi saydırmıyordu
                     r"It\s+says\s+nothing(?:\s+(?:either|at\s+all|back))?[.!]|"          # "He points at the clock. It says nothing either." (Prag'daki saat, 221. tur)
                     r"No\s+(?:[a-z-]+\s+){0,2}[a-z]+[.!]|"          # "No rabbit." (sihirbazın şapkası, 2 Ocak): adı geçen tavşan kareye çiziliyordu
                     r"(?:Nobody|No\s+one)\s+(?:has|had)\s+(?:\w+ed|seen|heard|come|been|done|gone|known|spoken|sat|stood|worn|won|found|made|taken)\b[^.!?]*[.!]|"
                     r"(?:Nothing|No\s+words?|Not\s+a\s+(?:single\s+)?word|Nothing\s+else)\s+(?:is|are|needs?\s+to\s+be)\s+(?:said|spoken|exchanged|uttered)(?:\s+between\s+them)?[.!]|"
                     r"(?:For\s+(?:a|one|several)\s+(?:[\w-]+\s+)?(?:moments?|seconds?|while),?\s+)?(?:Nobody|No\s+one|Neither(?:\s+of\s+them)?)\s+(?:speaks|talks|breathes|moves|stirs|answers|laughs|smiles|blinks|notices(?:\s+[^.!?,;]+)?|"
                     r"says\s+(?:a\s+(?:single\s+)?word|anything))[.!]|"
                     r"(?:It|This|That)\s+(?:is\s+not|isn['’]t|was\s+not|wasn['’]t)\s+(?:an?|the)\s+[^.!?,;]+[.!]|"          # "It is not a child": model çocuğu çizer
                     # "Somewhere outside a child stops walking" (kukla oymacısı, 2 Ocak): karede olmayan çocuk çiziliyordu
                     r"Somewhere(?:\s+[\w-]+){0,4}?,?\s+a\s+(?:man|woman|child|boy|girl|neighbou?r|stranger)\s+(?:stops|listens|waits|walks|runs|turns|wakes|sleeps|dances|looks\s+up|smiles)\b[^.!?]*[.!]|"
                     # "Across the river somebody answers on a pot" (radyolu kız, 2 Ocak): yalnız duyulur; model ırmağın karşısına birini koyar, denetçi kişi sayamaz
                     r"(?:(?:Across|Beyond|Behind|Outside|Below|Above|From\s+(?:behind|across|beyond))\s+(?:(?:the|his|her|their)\s+[\w-]+(?:\s+[\w-]+)?|him|her|them|it)|Somewhere(?:\s+[\w-]+){0,4}?|Far\s+away|In\s+the\s+distance|Outside|Upstairs|Downstairs|Next\s+door),?\s+"
                     r"(?:somebody|someone|a\s+(?:man|woman|child|neighbou?r|voice))\s+(?:\w+ly\s+)?(?:(?:answers|calls|shouts|laughs|sings|whistles|cries|screams|coughs|claps|plays|hums|knocks|applauds)\b|(?:is|keeps)\s+(?:answering|calling|shouting|laughing|singing|whistling|crying|screaming|coughing|clapping|humming|knocking)\b)[^.!?]*[.!]", re.I)


def hayaletsiz(metin: str) -> str:
    """"one ghost light burning on a stand" (boş operada sahne lambası, 217. tur): adı hayalet olan gerçek şey karede hayalet çizdiriyor, "ghost" kişi sayısı sorusunu da düşürüyordu. "A shell bursts outside": kabuk değil top mermisidir."""
    metin = re.sub(r"\bghost\s+(light)(s?)\b", r"bare bulb\2", metin, flags=re.I)
    metin = re.sub(r"\b(an?|the|this)\s+ghost\s+(town|village|city|station)\b", lambda m: f"{ {'a': 'an', 'A': 'An'}.get(m[1], m[1])} abandoned {m[2]}", metin, flags=re.I)
    return re.sub(r"\b(an?|the|another)\s+(shells?)(?=\s+(?:\w+ly\s+)?(?:bursts?|explodes?|screams?|howls?)\b(?!\s+open\b))", lambda m: f"{ {'a': 'an', 'A': 'An'}.get(m[1], m[1])} artillery {m[2]}", metin, flags=re.I)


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
    kesin: set[str] = set()
    for c in sahneler:
        once = ""
        for x in [x for x in c if _olay_mi(x, ortak)]:
            if z := re.match(r"(He|His|She|Her)\b", x):
                g = "E" if z[1][1] == "i" or z[1] == "He" else "D"
                if not any(y in (g, "") and re.search(rf"\b{re.escape(re.sub(r'^(?:the|an?|his|her)[ ]', '', a)).split()[-1]}\b", once, re.I) for a, y in yan_cinsi.items()):
                    oylar.add(g)
                    if not any(y in (g, "") for y in yan_cinsi.values()):
                        kesin.add(g)          # filmde o cinsten yan kişi yoksa zamir kahramanındır: "She lets go. ||| His grip slips from her wrists" (trapezci ve eşi)
                break
            once += " " + x
    return next(iter(oylar)) if len(oylar) == 1 else next(iter(kesin)) if len(kesin) == 1 else ""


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
            # "Old eyes follow them, squinting into the sun" (Ağrı'da çoban kız ve ninesi, 2 Ocak)
            if z := re.match(r"(Old|Aged|Wrinkled|Ancient)\s+eyes\s+(?=[a-z]+\b)", c[n]):
                yaslilar = [k for k in kisiler if _yasi_kac(k[3]) >= 55]
                if len(yaslilar) == 1:
                    k = yaslilar[0]
                    c[n] = f"The {k[1]}'s {z[1].lower()} eyes {c[n][z.end():]}"
                    if k[0] and _tarifi_gelsin(c, k[0], k[3], ortak):
                        break
                continue
            # "The thief crawls under the table, and a small hand feels its way over the edge" (balıkçı kadın, 2 Ocak): saklananın kendi elidir
            if (z := re.match(r"(?P<kim>He|She|(?:The|His|Her)\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:crawls|hides|ducks|slips|disappears|dives|creeps|squeezes|crouches|vanishes|sinks|kneels|lies|rolls|slides|climbs)\b[^.;,]*,\s+and\s+(?P<bir>an?)\s+(?P<sifat>(?:[a-z-]+\s+)?)"
                              r"(?P<kol>hand|arm|fist|finger)\s+(?=[a-z]+s\b)", c[n])) and (sahip := [k for k in kisiler if z["kim"] in ("He", "She") and k[2] == ("E" if z["kim"] == "He" else "D") or z["kim"].lower().split()[-1] in {k[1].split()[-1], *re.findall(r"[a-z]+", re.split(r" with | of |\bwearing\b", k[3])[0].lower())}]) and len(sahip) == 1:
                c[n] = f"{c[n][:z.start('bir')]}{'her' if sahip[0][2] == 'D' else 'his'} {c[n][z.start('sifat'):]}"
                continue
            if not (m := _SAHIPSIZ.match(c[n])):
                continue
            # "A hand breaks through moss. She drags herself out into the sunshine" (mağaracı, 2 Ocak): dışarı çıkanın elidir
            if n + 1 < len(c) and (z := re.match(r"(He|She)\s+(?:drags|pulls|hauls|heaves|squeezes|pushes|forces|works|digs)\s+(?:himself|herself)\b|(He|She)\s+(?:climbs|crawls|scrambles|struggles|emerges|wriggles)\s+(?:out|up|free|into)\b", c[n + 1])):
                cikan = [k for k in kisiler if k[2] == ("E" if (z[1] or z[2]) == "He" else "D")]
                if len(cikan) == 1:
                    c[n] = re.sub(r"^((?:Suddenly,?\s+)?)An?\b", lambda b: f"{b[1]}{'his' if cikan[0][2] == 'E' else 'her'}" if b[1] else "His" if cikan[0][2] == "E" else "Her", c[n])
                    continue
            burada = [k for k in kisiler if k[0] and any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(k[0])}\b", x, re.I) for x in c)]
            # "A pale hand waves weakly from behind the broken rock" (mağaracı, 2 Ocak): göçüğün altındakinin elidir, kahramanın değil
            adaylar = burada or ([k for k in kisiler if not k[0]] if len(kisiler) == 1 and not re.search(
                r"\b(?:from\s+(?:behind|between|under|underneath|beneath|below|inside|within|the)|out\s+of|through|on\s+(?:his|her)|waves?|grabs|reaches\s+(?:out|up|for|toward))\b", c[n], re.I) else [])
            s = m["sifat"].lower()
            if re.search(r"\b(?:small|tiny|little)\b", s):
                adaylar = [k for k in kisiler if k[0] and _yasi_kac(k[3]) <= 13] or [k for k in kisiler if _yasi_kac(k[3]) <= 13]
            elif re.search(r"\b(?:wrinkled|old|bony|withered|gnarled|aged|veined)\b", s):
                adaylar = [k for k in burada if _yasi_kac(k[3]) >= 55] or ([k for k in kisiler if k[0] and _yasi_kac(k[3]) >= 55] if all(k[0] or _yasi_kac(k[3]) < 55 for k in kisiler) else [])
            # "A hand takes the spoon out of his" (aşçı ile bulaşıkçı, 2 Ocak): kaşığı alınan kişi bulaşıkçıdır, uzanan el ötekinindir
            if len(kisiler) == 2 and {k[2] for k in kisiler} == {"E", "D"} and (z := re.search(r"\b(?:out\s+of|from|off|on|onto|over|around|against|in)\s+(his|her|him)\b(?!\s+own)", c[n], re.I)):
                adaylar = [k for k in kisiler if k[2] != ("D" if z[1].lower() == "her" else "E") and (not k[0] or k in burada)] or adaylar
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

    if not re.search(r"\bthe\s+(?:older|elder|younger|(?:young|old)\s+one)\b", metin, re.I):
        return metin
    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    # "The young one films with her phone" (Rizeli nine ve torunu, 2 Ocak): iki kişilik filmde biri genç, öteki yaşlıysa kim olduğu bellidir
    yaslar = sorted((_yasi_kac(k[3]), k[1]) for k in kisiler)
    if len(kisiler) == 2 == len(yanlar) + 1 and 0 < yaslar[0][0] <= 35 and yaslar[1][0] >= 50 and not any(re.fullmatch(r"man|woman|boy|girl", y) for _, y in yaslar):
        for c in sahneler:
            c[:] = [re.sub(r"\b(the)\s+(young|old)\s+one\b(?!['’-]|\s+of\b)", lambda m: f"{m[1]} {yaslar[m[2].lower() == 'old'][1]}", x, flags=re.I) if _olay_mi(x, ortak) else x for x in c]
    for c in sahneler:
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak)]:
            def adi(m: re.Match) -> str:
                cins = {"man": "E", "gentleman": "E", "brother": "E", "woman": "D", "lady": "D", "sister": "D"}.get((m[3] or "").lower(), "")
                uyan = sorted(((_yasi_kac(k[3]), k[1]) for k in kisiler if not cins or k[2] in (cins, "")), key=lambda z: z[0])
                if len(uyan) < 2:
                    return m[0]
                i, j = (0, 1) if m[2].lower() == "younger" else (-1, -2)
                if re.fullmatch(r"man|woman|boy|girl", uyan[i][1]):          # "The younger man lowers his fists" (boksör ve antrenör, 2 Ocak): "the man" ikisinden hangisi olduğunu söylemez
                    return m[0]
                return f"{m[1]} {uyan[i][1]}" if abs(uyan[i][0] - uyan[j][0]) >= 5 else m[0]
            c[n] = re.sub(r"\b(the)\s+(older|elder|younger)\s+(man|woman|lady|gentleman|one|brother|sister)\b(?!['’-])", adi, c[n], flags=re.I)
    return " ||| ".join(" ".join(c) for c in sahneler)


_HAYVAN_EBEVEYNI = r"mother|father|mom|mum|mama|dad|papa|grandmother|grandfather|grandma|grandpa|matriarch|patriarch"


def hayvan_ebeveyni(metin: str) -> str:
    """"An elephant mother with wrinkled grey skin" (bataktaki yavru, 2 Ocak): son sözcük "mother" olunca fil insan sayılıyor, üç filli karede "tam bir kişi var mı" diye soruluyordu. Tür sona yazılır: "A mother elephant".
    Yaşı yazılan ("a dog dad of thirty") insandır."""
    if not re.search(rf"\b(?:{_HAYVAN_EBEVEYNI})\b", metin, re.I):
        return metin
    from otonom_denetci import _TUM_HAYVAN

    def yaz(m: re.Match) -> str:
        if m[3].lower() not in _TUM_HAYVAN or m[2] and {*m[2].lower().split()} & {"of", "and", "the", "a", "an", "with", "in", "on", "to", "his", "her", "its"}:
            return m[0]
        ilk = m[1] if m[2] or m[1].lower() == "the" else m[1][0]
        return f"{ilk} {m[2]}{m[4]} {m[3]}"

    return re.sub(rf"\b(an?|the)\s+((?:[a-z-]+\s+){{0,3}}?)([a-z]+)\s+({_HAYVAN_EBEVEYNI})\b(?!-|[^.]*\b(?:of|aged|in\s+(?:his|her))\s+(?:twenty|thirty|forty|fifty|sixty|seventy|eighty|[2-8]\d)\b)", yaz, metin, flags=re.I)


_KUCUK_HAYVAN = re.compile(r"\b(?:cub|pup|puppy|calf|foal|kitten|chick|duckling|gosling|cygnet|fawn|lamb|kid|joey|hatchling|piglet|owlet|eaglet|baby|newborn)\b", re.I)


def yavrunun_annesi(metin: str) -> str:
    """"She slides the other end over the mother's horns", "Its mother licks the mud from its ears" (çamura batan manda yavrusu, 2 Ocak): anne filmin adıyla anılan mandasıdır; adı geçmeyince tarifi gelmiyor,
    karede ya başka bir manda ya da bir kadın çiziliyordu."""
    from otonom_denetci import _INSANLAR
    from otonom_kareler import KAMERA, canli_hayvan
    from otonom_kim import _filmi, _olay_mi

    if not re.search(r"\b(?:its|the)\s+(?:mother|father)\b", metin, re.I):
        return metin
    sahneler, yanlar, ortak = _filmi(metin)
    hayvanlar = {a: t for a, t in yanlar.items() if canli_hayvan(t)}
    bas = sahneler[0][0]
    kucuk = [t for t in [*hayvanlar.values(), *([bas] if canli_hayvan(bas) else [])] if _KUCUK_HAYVAN.search(t.split(" with ")[0])]
    buyuk = [(a, t) for a, t in hayvanlar.items() if t not in kucuk]
    if len(kucuk) != 1 or len(buyuk) != 1 or any(re.search(r"\b(?:mother|father)\b", t, re.I) for t in [bas, *yanlar.values()] if t != buyuk[0][1]):
        return metin
    ad, tarif = buyuk[0]
    for c in sahneler:
        yeni = [re.sub(r"\b(the|its)\s+(?:mother|father)\b(?!-|\s+(?:of|who|and\s+(?:father|mother))\b)", lambda m: ad[0].upper() + ad[1:] if m[1][0].isupper() else ad, x, flags=re.I)
                if _olay_mi(x, ortak) and not KAMERA.search(x) and not re.search(rf"\b(?:{_INSANLAR})['’]s\s+(?:mother|father)\b", x, re.I) else x for x in c]
        if yeni != c:
            c[:] = yeni
            if not any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(ad)},", x, re.I) for x in c):
                sira = "Third" if any(x.startswith("Second character:") for x in c) else "Second"
                c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{sira} character: {tarif.rstrip('.')}.")
    return " ||| ".join(" ".join(c) for c in sahneler)


_GITTI = re.compile(r"^(?:But\s+|Then\s+|Now\s+)?(?P<kim>she|he|the\s+[a-z][\w' -]*?)\s+(?:is\s+(?:already\s+|long\s+)?gone|has\s+(?:already\s+)?(?:left|gone|vanished|disappeared)|is\s+no\s+longer\s+there)"
                    r"(?:\s*[.!;]+$|(?:,\s*(?:but|and|only)?|\s+(?:but|and)|;)\s+(?P<kalan>(?:the|an?|his|her|only)\s[^.]+[.!]?)$)", re.I)


def giden_kisi(metin: str) -> str:
    """"She is gone, but the case is still on the seat" (otobüs şoförü ve uyuyan öğrenci, 2 Ocak): inen kızın tarifi sahnede kalıyor, boş koltukta yeniden çiziliyordu."""
    from otonom_denetci import _insan
    from otonom_kareler import _DISIL, _ERIL, _ad

    if not re.search(r"\b(?:gone|left|vanished|disappeared|no\s+longer\s+there)\b", metin, re.I):
        return metin
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    bas = sahneler[0][0]
    for c in sahneler if len(sahneler) > 1 else ():
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak) or not (m := _GITTI.match(x)):
                continue
            kim, kiz = m["kim"].lower(), m["kim"].lower() == "she"
            zamir = kim in ("she", "he")
            burada = [a for a, t in yanlar.items() if any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(a)},", y, re.I) for y in c) and (
                _insan(t) == 1 and bool((_DISIL if kiz else _ERIL).search(t)) and not (_ERIL if kiz else _DISIL).search(t) if zamir else kim.split()[-1] == _ad(t) or kim == a)]
            # Zamir kahramanı da gösterebiliyorsa ya da giden az sonra dönüyorsa dokunulmaz
            if len(burada) != 1 or zamir and not (_ERIL if kiz else _DISIL).search(bas) or re.search(
                    rf"\b{re.escape(_ad(yanlar[burada[0]]))}\b" + (rf"|\b{kim}\b" if zamir else ""), " ".join(y for y in c[n + 1:] if _olay_mi(y, ortak)), re.I):
                continue
            kalan = m["kalan"] or ""
            if not kalan and not any(_olay_mi(y, ortak) for y in (*c[:n], *c[n + 1:])):
                continue          # sahnenin tek olayı buysa sahne boş kalmasın
            c[n] = kalan[:1].upper() + kalan[1:]
            c[:] = [re.sub(r"^Third(?=\s+character:)", "Second", y) for y in c if y and not re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(burada[0])},", y, re.I)]
            break
    return " ||| ".join(" ".join(c) for c in sahneler)


def yalniz_ikisi_kadrajda(metin: str) -> str:
    """"The car climbs. They hold hands ... both sisters in the frame" (lunaparktaki ikiz nineler, 2 Ocak): gişedeki oğlan hız treninde çiziliyordu. Kahraman iki kişiyse ve kadraj yalnız onları sayıyorsa
    olayda anılmayan yan kişi o sahnede değildir."""
    from otonom_kareler import KAMERA, _ad, cogul

    ikili = re.compile(r"\bboth\s+(?:the\s+)?(?:(?:old|young|little|twin)\s+)?(?:sisters|brothers|twins|friends|boys|girls|men|women|children|siblings|dancers|robots|dogs|cats)\s+(?:\w+\s+)?(?:whole\s+)?in\s+the\s+(?:frame|shot)\b", re.I)
    if not ikili.search(metin):
        return metin
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    if cogul(sahneler[0][0]) != 2 or not yanlar:
        return metin
    for c in sahneler:
        kadraj = [x for x in c if KAMERA.search(x) and ikili.search(x) and x not in ortak]
        olay = " ".join(x for x in c if _olay_mi(x, ortak) and not KAMERA.search(x))
        for a, t in yanlar.items() if kadraj else ():
            if not re.search(rf"\b{re.escape(_ad(t))}\b|\b(?:he|she|him|his|her|someone|somebody|man|woman|boy|girl|it|its)\b", olay, re.I):
                c[:] = [x for x in c if not re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(a)},", x, re.I)]
    return " ||| ".join(" ".join(c) for c in sahneler)


_OYUNCAK_SOZU = r"teddy|toy|doll|plush|stuffed|puppet|marionette|ragdoll|rocking|figurine|nutcracker"
_KUCUK_SIFAT = r"(?:little|small|tiny|poor|furry|fluffy|brave|wooden|painted|tin|old)"


def hasta_oyuncak(metin: str) -> str:
    """"She pulls down her mask and holds up the patient" (oyuncak ayıyı ameliyat eden cerrah), "The little sailor lifts its new hand" (denizci kuklası, 2 Ocak): söz filmin oyuncağınındır, kareye yatan bir insan
    ya da gerçek bir denizci çizdiriyordu."""
    if not re.search(rf"Key object:[^.|]*\b(?:{_OYUNCAK_SOZU})\b", metin, re.I):
        return metin
    from otonom_denetci import _INSANLAR, _MESLEK
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    esyalar = {m[1].lower(): x for c in sahneler for x in c if (m := re.match(r"Key object:\s+the\s+([^,]+),", x, re.I))}
    tarifler = " ".join([sahneler[0][0], *yanlar.values()])
    if len(esyalar) != 1:
        return metin
    ad, tarif = next(iter(esyalar.items()))
    if not re.search(rf"\b(?:{_OYUNCAK_SOZU})\b", tarif, re.I):
        return metin
    sozler = ["patient", *((m[1] or m[2]).lower() for m in re.finditer(rf"\b({_MESLEK}|{_INSANLAR}|bear|rabbit|bunny|cat|dog|horse|elephant)\s+(?:{_OYUNCAK_SOZU})\b|\b(?:toy|tin|wooden|stuffed|plush|teddy)\s+({_MESLEK}|bear|rabbit|bunny|cat|dog|horse|elephant)\b", tarif, re.I))]
    sozler = [y for y in dict.fromkeys(sozler) if not re.search(rf"\b{re.escape(y)}s?\b", f"{tarifler} {ad}", re.I)]
    for c in sahneler if sozler else ():
        yeni = [re.sub(rf"\b(the)\s+(?:{_KUCUK_SIFAT}\s+)?(?:{'|'.join(map(re.escape, sozler))})\b(?!-|\s+(?:who|with|in|{_OYUNCAK_SOZU})\b)", rf"\1 {ad}", x, flags=re.I) if _olay_mi(x, ortak) else x for x in c]
        if yeni != c:
            c[:] = yeni
            if tarif not in c:
                c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


def ikisi_kadrajda(metin: str) -> str:
    """"They shoot down the corridor … both of them whole in the frame" (huzurevindeki denizci, 2 Ocak): kadraj ikisini istiyor, yaşlı kadının tarifi o sahnede yoktu; arabada tek başına denizci çiziliyordu."""
    from otonom_kareler import KAMERA, cogul
    from otonom_kim import _filmi, _olay_mi

    if not re.search(r"\b(?:both|all\s+three)\s+of\s+them\b", metin, re.I):
        return metin
    sahneler, yanlar, ortak = _filmi(metin)
    # "the last drops fall into the merchant's brass cup ... all three of them whole in the frame" (Kudüs'teki sucu, 2 Ocak): tüccarın tarifi yoktu, susuz çocuğun karşısında kimse çizilmiyordu
    if len(yanlar) == 2 and not cogul(sahneler[0][0]):
        for no, c in enumerate(sahneler):
            olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
            eksik = [a for a, t in yanlar.items() if not any(t.rstrip(".") in x for x in c)]
            # "Her hammer falls twice ... all three of them whole in the frame" (demirci kız, 2 Ocak): şövalye ile yamağı önceki sahnede tanıtılmıştı
            tanidik = all(re.search(rf"\b{re.escape(a)}\b", " ".join(c[n] for n in olay), re.I) or any(yanlar[a].rstrip(".") in x for o in sahneler[:no] for x in o) for a in eksik)
            if olay and eksik and tanidik and any(re.search(r"\ball\s+three\s+of\s+them\b[^.]*\bframe\b", x, re.I) for x in c):
                c[olay[0]:olay[0]] = [f"{sira} character: {yanlar[a].rstrip('.')}." for sira, a in zip(("Second", "Third")[2 - len(eksik):], eksik)]
        return " ||| ".join(" ".join(c) for c in sahneler)
    if len(yanlar) != 1 or cogul(sahneler[0][0]):
        return metin
    tarif = next(iter(yanlar.values())).rstrip(".")
    for no, c in enumerate(sahneler):
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        if olay and any(tarif in x for o in sahneler[:no] for x in o) and not any(tarif in x for x in c) and (any(re.search(r"\ball\s+three\s+of\s+them\b[^.]*\bframe\b", x, re.I) for x in c) or any(
                re.search(r"\bboth\s+of\s+them\b[^.]*\bframe\b", x, re.I) for x in c) and any(re.search(r"(?:^|,\s+|\band\s+)they\b", c[n], re.I) for n in olay)):
            c.insert(olay[0], f"Second character: {tarif}.")
    return " ||| ".join(" ".join(c) for c in sahneler)


_ALTINDAKI = re.compile(r"\b(Underneath|Beneath|Under|Behind)((?:\s+(?:it|the\s+(?:mask|helmet|visor|hood|veil|hat|scarf|beard|wig|costume)))?)\s+(?:is|sits|hides|waits|there\s+is)\s+(?:only\s+|just\s+|nothing\s+but\s+)?"
                        r"an?\s+((?:[\w-]+,?\s+){0,3}?)(?:man|woman|boy|girl|person|human|face)\b(?=\s*[.,])", re.I)


def altindaki_yuz(metin: str) -> str:
    """"He lifts off the mask ... Underneath is only a tired man" (veba hekimi, 2 Ocak): maskenin altından çıkan yorgun yüz kendisinindir; kareye ikinci bir adam giriyor, kişi soruları susuyordu."""
    def yaz(m: re.Match) -> str:
        once = re.split(r"\|\|\|", metin[:m.start()])[-1]
        kim = re.findall(r"(?:^|[.!?]\s+)(He|She)\b(?=[^.]*\b(?:mask|helmet|visor|hood|veil|hat|scarf|beard|wig|costume|straps?)\b)", once)
        return f"{m[1]}{m[2]} is only {'his' if kim[-1] == 'He' else 'her'} own {m[3]}face" if kim else m[0]
    return _ALTINDAKI.sub(yaz, metin)


def resmin_icinde(metin: str) -> str:
    """"He takes an old photograph from inside his robe. In it, a boy with a shaved head stands in the same spot" (yargıç ve çocuk, 2 Ocak): resimdeki oğlan odada duran üçüncü kişi oluyordu."""
    return re.sub(r"\b((?:photograph|photo|picture|snapshot|postcard|portrait|drawing|sketch|painting)\b[^.|]*[.]\s+)In\s+it,", lambda m: f"{m[1]}In the {re.match(r'[a-z]+', m[1], re.I)[0].lower()},", metin, flags=re.I)


_CIZEN = re.compile(r"\b(On|Inside|In|Across|Along|Under|Beneath|Behind)\s+([^,.|]{3,60}),\s+(?:(?:an?|the|some)\s+)?(child|kid|little\s+(?:girl|boy)|someone|somebody)\s+has\s+(?:once\s+|carefully\s+)?(?:drawn|sketched|scribbled|doodled|painted)\s+"
                    r"(an?\s+[^,.|]{2,40})(?=\s*[.,])")


def cizeni_gorunmeyen(metin: str) -> str:
    """"On the back of the last page, a child has drawn a house" (ciltçi, 2 Ocak): çizen karede değildir, yalnız çizim görünür; sayfanın başında ev çizen bir çocuk beliriyordu."""
    return _CIZEN.sub(lambda m: f"{m[1]} {m[2]} there is {'a small' if m[3].lower().startswith('some') else 'a ' + m[3].lower() + chr(39) + 's'} drawing of {m[4]}", metin)


def sozsuz(metin: str) -> str:
    """"Nothing is said": çizilecek bir şey söylemeyen cümle çıkar."""
    from otonom_kareler import KAMERA
    from otonom_kim import _filmi, _olay_mi

    if not _SESSIZ.search(metin):
        return metin
    sahneler, yanlar, ortak = _filmi(metin)
    for c in sahneler:
        if not any(_SESSIZ.fullmatch(x) for x in c) or not any(_olay_mi(x, ortak) and not KAMERA.search(x) and not _SESSIZ.fullmatch(x) for x in c):          # sahnenin tek cümlesiyse kalır
            continue
        kalan = " ".join(x for x in c if _olay_mi(x, ortak) and not _SESSIZ.fullmatch(x))
        # "The prince has not laughed for a year": prensin sahnede anıldığı tek cümleyse kalır, yoksa tarifi de düşer
        yalniz = [re.escape(a.split()[-1]) for a in yanlar if not re.search(rf"\b{re.escape(a.split()[-1])}\b", kalan, re.I)]
        # "No rabbit.": o sahnede olmayanın tarifi de çıkar
        yok = [y for y in yalniz if any(re.fullmatch(rf"No\s+(?:[a-z-]+\s+){{0,2}}{y}[.!]", x, re.I) for x in c)]
        c[:] = [x for x in c if not (_SESSIZ.fullmatch(x) and not any(re.search(rf"\b{y}\b(?!['’]s\s+(?:shouts?|voice|cry|cries|screams?|calls?|footsteps|laughter)\b)", x, re.I) for y in yalniz if y not in yok)
                                     or any(re.match(rf"(?:Second|Third)\s+character:\s+the\s+(?:[\w-]+\s+)*?{y},", x, re.I) for y in yok))]
    return " ||| ".join(" ".join(c) for c in sahneler)


# Görüntü modeli "yapmadı", "yapabilirdi", "yapmadan önce" demeyi bilmez, sözdeki işi çizer: "He could simply climb out" kürekçiyi dışarı tırmandırır (123. tur, 2 Ocak)
_OLMAMIS = tuple((re.compile(x), y) for x, y in (
    # 263. tur: "Dust explodes from under their feet", "hooves sparking on the stone" (taş merdivende eşek)
    (r"\b(Dust|Snow|Sand|Gravel|Mud|Water|Spray|Foam)\s+explodes\s+(from|up|under|beneath|around)\b", lambda m: f"{m[1]} flies up {m[2]}".replace("up up", "up")),
    (r"\b(hooves|hoofs|boots|heels)\s+sparking\s+(on|against|across|over)\b", r"\1 sliding \2"),
    # 262. tur: "The sandstorm howls through the narrowing gap" (kervansaray): uğultu çizilmez, kapanan kapıda aralık da yok
    (r"^(?:The|A)\s+(sandstorm|dust\s+storm|blizzard|snowstorm)\s+(?:howls|roars|screams|rages|wails)\s+(?:through|around|across|over|past|outside|against|behind)\b[^.]*(?=\.)", lambda m: f"Thick {'snow' if m[1] in ('blizzard', 'snowstorm') else 'sand'} blows through the air"),
    # 257. tur: "crossing his arms, daring anyone to ask" (Timbuktu), "counts his face with her fingertips: forehead, nose, chin" (Kapadokya)
    (r",\s+(?:as\s+if\s+)?daring\s+(?:anyone|anybody|someone|the\s+(?:world|others?))\s+to\s+[^.,;]+(?=[.,;])", ""),
    (r"\bcounts\s+(his|her)\s+face\s+with\b", r"touches \1 face with"),
    # 245. tur: "a thousand hands are waving white handkerchiefs" (Viyana 1824): kareye kopuk eller giriyordu
    (r"\b(?:an?\s+(?:hundred|thousand|dozen|sea\s+of|forest\s+of)|(?:hundreds|thousands|dozens)\s+of|countless)\s+hands\s+(?=(?:are\s+)?(?:wav|clap|ris|reach|applaud)(?:e|ing)?\b)", "people in the crowd "),
    # 243. tur (enkazda köpek, demiryolunda kız, Viyana'da hamur, sörf tahtası, org borusu, parfümcü, Ren 1350, balina gemisi 1840)
    (r"\bthe\s+((?:[a-z]+\s+)?(?:lamp|torch|flashlight|lantern|knife))\s+between\s+(his|her)\s+teeth\b", r"the \1 in one of \2 hands"),
    (r"^(?:Somewhere\s+in\s+there,\s+)?something\s+that\s+is\s+not\s+an?\s+[a-z]+\s+moves\s+a\s+finger(?=\.)", "A small dusty hand shows between the slabs"),
    (r"\b(the\s+far\s+end\s+of\s+the\s+bridge)\b,\s+and\s+the\s+[a-z]+-[a-z]+\s+does\s+not\s+know\s+it(?=\.)", r"\1"),
    (r"^The\s+(stream|river|flood|sea)\s+has\s+eaten\s+(the\s+far\s+end\s+of\s+the\s+bridge)\b", lambda m: f"{m[2][0].upper()}{m[2][1:]} has fallen into the {m[1]}"),
    (r"\bIt\s+stops\s+(?:two|three|four|five|ten)\s+sleepers\s+away(?=\.)", "The train stands still a few steps away"),          # "sleeper" uyuyan kişi çizilir
    (r",?\s+and\s+makes\s+(?:him|her)\s+(?:look\s+)?(?:sixty|seventy|eighty|ninety|a\s+hundred|old)(?=[.,])", ""),
    (r"\bwith\s+something\s+that\s+looks\s+like\s+an?\s+dentist['’]s\s+tool\b[^.]*(?=\.)", "with a small metal hook"),
    (r"\bputs\s+it\s+back\s+among\s+its\s+(?:brothers|sisters)\b", "puts it back among the others"),
    (r",?\s+since\s+there\s+are\s+no\s+others(?=\.)", ""),
    (r",?\s+and\s+(?:for\s+no\s+reason\s+at\s+all|suddenly|for\s+a\s+moment|for\s+one\s+breath)\s+(?:he|she)\s+is\s+(?:[a-z]+|\d+)\s+years\s+old(?:\s+again)?(?=\.)", ""),          # kareye çocuk giriyordu
    # 242. tur (selde keçi, bataklıkta tay, Anadolu'da fırıncı, neon, zeytinlik, davul, Echizen 1640, Leiden 1637)
    (r"(,\s+(?:talking|speaking|whispering|singing)(?:\s+nonsense)?)\s+in\s+the\s+voice\s+one\s+[^.]*(?=\.)", r"\1"),
    (r"^(?:At\s+[a-z]+\s+in\s+the\s+(?:morning|evening),?\s+)?there\s+is\s+only\s+(him|her)\s+and\s+(the\s+[a-z]+)\b[^.]*(?=\.)", lambda m: f"{'He' if m[1] == 'him' else 'She'} stands alone over {m[2]}"),
    (r",?\s+and\s+for\s+a\s+while\s+they\s+go\s+on\s+talking\s+among\s+themselves\b[^.]*(?=\.)", ""),
    (r",?\s+and\s+in\s+the\s+corner\s+[^.,]*\bsomebody\s+seems\s+to\s+have\s+[^.]*(?=\.)", ""),
    (r"^(His|Her)\s+(?:grandfather|grandmother|father|mother)\s+planted\s+this\s+one\b[^.]*(?=\.)", lambda m: f"{'He' if m[1] == 'His' else 'She'} lays one hand on the trunk of the old tree"),
    (r"\bup\s+to\s+(?:the|his|her)\s+elbows\s+in\s+winter\b", "up to the elbows in cold water"),
    (r"^(His|Her)\s+knee\s+against\s+(the\s+[a-z]+),\s+(?:his|her)\s+whole\s+weight\s+in\s+the\s+knot(?=\.)", lambda m: f"{'He' if m[1] == 'His' else 'She'} presses {m[1].lower()} knee against {m[2]} and pulls the knot tight"),
    # 241. tur (İzlanda'da kuzu, Sicilya'da çan, mine kadran, balık ağı, ciltçi, peynir, Lyme Regis 1811, Semerkant 1428)
    (r"^((?:The|His|Her)\s+[a-z]+)\s+says\s+(?!nothing\b|so\b|little\b|much\b|it\b|goodbye\b|hello\b|yes\b|no\b|grace\b)[a-z]+(?=\.)", r"\1 speaks"),          # "Her brother says crocodile": timsah çizilmez
    (r",?\s+and\s+finds\s+out\s+what\s+[^.]*?\s+thinks\s+of\s+[^.]*(?=\.)", ""),
    (r"\b(the\s+(?:donkey|mule|horse|camel|ox|dog|goat))\s+(?:resigns|goes\s+on\s+strike)(?=[.,])", r"\1 stops and does not move"),
    (r"\b(?:discovers|finds|claims|says)\s+that\s+something\s+(?:has\s+(?:got|gotten)|got|is)\s+in(?:to)?\s+(his|her)\s+eye\b", r"wipes \1 eye"),
    (r"\b(?:negotiates|argues|bargains)\s+with\s+(an?\s+(?:pear|apple|carrot|biscuit|cookie|sugar\s+lump))\b", r"holds out \1"),
    (r"\bdives\s+in\s+with\s+(the\s+[a-z]+)\s+up\s+to\s+(his|her)\s+elbows\b", r"reaches in with \1, \2 arms wet to the elbows"),
    # 240. tur (gece treninde kaz, Delhi'de güvercin, çellocu, gül aşısı, mağara, hastane koridoru, Kartaca MÖ 260, Roma 1570)
    (r"^Something\s+without\s+eyes\s+looks\s+at\s+(?:him|her)\s+from\s+([^.]*)(?=\.)", r"A small pale cave salamander without eyes lies at \1"),
    (r"^[A-Z]\s+is\s+for\s+the\s+[a-z]+,\s+(?:his|her|the)\s+(daughter|son|boy|girl|child)\s+knows\s+that\b[^.]*(?=\.)", r"The \1 runs one finger over the painted red letter"),
    (r"\bwas\s+meant\s+for\s+the\s+[a-z]+,\s+but\s+it\s+has\s+been\s+getting\s+smaller\b[^.]*(?=\.)", "is soft and wrinkled and has lost half its air"),
    (r"\bhas\s+been\s+breathing\s+since\s+[A-Z][a-z]+(?=\.)", "bulges and moves a little"),
    (r"\s+(?:twice\s+)?because\s+(?:he|she)\s+is\s+listening(?=\.)", ""),
    (r",\s+the\s+way\s+(?:he|she)\s+[a-z]+(?:\s+[a-z]+)?\s+(?:at\s+)?everything\b[^.]*(?=\.)", ""),
    (r",\s+and\s+together\s+they\s+are\s+exactly\s+as\s+[^.]*(?=\.)", ", and he reaches up"),
    (r",?\s+as\s+(?:on\s+the\s+door\s+of|around|beside|before)\s+(?:an?|the)\s+(?:sleeping\s+[a-z]+|old\s+friend|friend)(?=[.,])", ""),
    (r",\s+to\s+see\s+how\s+(?:dark|cold|deep|quiet|bright)\s+it\s+really\s+is(?=\.)", ""),
    (r"\s+so\s+that\s+at\s+least\s+it\s+does\s+not\s+(?:leave|go|fly\s+away)(?=\.)", ""),
    (r",\s+and\s+they\s+have\s+stopped\s+trying(?=\.)", ""),
    (r"^(?:His|Her)\s+feet\s+do\s+not\s+reach\s+the\s+floor(?=\.)", lambda m: ("He sits on a chair, and his" if m[0].startswith("His") else "She sits on a chair, and her") + " feet hang above the floor"),
    (r"^Somebody\s+in\s+there\s+lifts\s+a\s+thumb,\s+and\s+(the\s+[a-z]+),\s+which\s+[^,]*,\s+gives\s+it\s+to\s+the\s+ceiling(?=\.)", lambda m: f"{m[1][0].upper()}{m[1][1:]} floats up to the ceiling"),
    (r",\s+and\s+then\s+at\s+(his|her)\s+hands,\s+and\s+begins\s+to\s+count\s+both(?=\.)", r", and then at \1 hands"),
    (r"\bOne\s+piece\s+is\s+missing,\s+and\s+(the\s+[a-z]+)\s+has\s+it\s+in\s+(?:his|her)\s+shadow(?=\.)", r"One gap is still open in the side, and \1 stands beside it"),
    (r"\.\s*War,\s+(?:he|she)\s+says,\s+wipes\b", ", wipes"),
    (r"^War,\s+(he|she)\s+says,\s+wipes\s+(his|her)\s+fingers,\s+and\s+sends\s+[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} wipes {m[2]} fingers"),
    # 239. tur (Palermo'da ahtapot, Kars'ta tilki, yorgan, cam üfleyen, Mali'de çivit, göl iskelesi, Spitsbergen 1630, İzlanda 1000)
    (r"^He\s+shouts\s+the\s+price,\s+the\s+price\s+shouts\s+back\s+from\s+the\s+walls\b", "He shouts with one hand beside his mouth"),
    (r"^They\s+run,\s+the\s+[a-z]+\s+in\s+front,\s+the\s+[a-z]+\s+behind,\s+and\s+at\s+the\s+([a-z ]+?)\s+all\s+they\s+can\s+do\s+is\s+wave(?=\.)", r"They run to the \1 and wave"),
    (r"\s+(?:politely\s+|as\s+politely\s+as\s+an?\s+[a-z]+\s+)?and\s+is\s+gone\s+before\s+(?:he|she|they)\s+(?:has|have)\s+finished\b[^.]*(?=\.)", " and runs off"),
    (r"\bThe\s+needle\s+goes\s+from\s+one\s+to\s+the\s+next\b[^.]*(?=\.)", "The needle goes through the cloth"),
    (r"\bUnder\s+(his|her)\s+hand\s+it\s+has\s+become\s+heavy\b[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} hand rests on it"),
    (r"\bFrom\s+the\s+edges\s+inwards\s+the\s+evening\s+comes\s+over\s+it\b[^.]*(?=\.)", "From the edges inwards it turns dark blue"),
    (r",\s+and\s+the\s+page\s+stays\s+empty\b[^.]*(?=\.)", ""),
    (r",\s+which\s+(?:helps|does\s+not\s+help|is\s+enough)(?=\.)", ""),
    (r"^(The\s+[a-z]+)\s+has\s+made\s+soup\s+from\s+something\s+and\s+will\s+not\s+say\s+what(?=\.)", r"\1 ladles hot soup into a bowl"),
    (r"^A\s+breath\s+out\s+there,\s+as\s+high\s+as\s+an?\s+[a-z]+(?=\.)", "Far out on the water a whale blows a tall white spray into the air"),
    (r"\bAll\s+three\s+are\s+on\s+their\s+feet,\s+the\s+soup\s+is\s+on\s+the\s+ground\b", "All three of them stand up, and the soup bowl lies spilled on the ground"),
    (r"\bsays\s+the\s+name\s+of\s+an?\s+[a-z]+(?=\.)", "speaks"),
    (r"\b(he|she)\s+is\s+suddenly\s+standing\b", r"\1 stands"),
    (r"\bHeadlights,\s+at\s+last(?=\.)", "Two yellow headlights light up the snow"),
    # 238. tur (Valparaiso'da füniküler, Faroe'de koç, küreci, tohum bankası, berber, tavan arasında akordeon, Palos 1492, Teb MÖ 1350)
    (r"\bBetween\s+two\s+[a-z]+\s+there\s+is\s+nothing\s+to\s+do\s+but\b[^.,]*,\s+and\s+(the\s+[a-z]+)\b", lambda m: f"{m[1][0].upper()}{m[1][1:]}"),
    (r",\s+who\s+(?:has|have|had)\s+not\s+been\s+[a-z]+,(?=\s)", ""),
    (r",\s+who\s+knows\s+(?:more|less|nothing|everything|all)\b[^,.]*,(?=\s)", ""),
    (r",\s+and\s+nobody\s+(?:in\s+(?:there|here)\s+)?has\s+an\s+appetite\b[^.]*(?=\.)", ""),
    (r"\bwith\s+the\s+(?:schedule|timetable)(?=\.)", "with a folded sheet of paper"),
    (r"\bruns\s+the\s+whole\s+([a-z]+)\s+with\s+one\s+finger(?=\.)", r"points at the \1 with one finger"),
    (r"\bgoes\s+where\s+it\s+points,\s+and\s+the\s+fog\s+goes\s+there\s+too(?=\.)", "walks up the path into the fog"),
    (r",?\s+as\s+one\s+(?:puts|folds|tucks|lifts)\s+an?\s+(?:child|baby|cat|bird)\b[^.,;]*(?=[.,;])", ""),
    (r"\bstudies\s+(his|her)\s+fingernails(?=\.)", r"looks down at \1 fingernails"),
    (r"\bhas\s+found\s+the\s+only\s+ledge\b[^.]*(?=\.)", "stands on a narrow rock ledge of the cliff"),
    (r",\s+for\s+(?:lack|want)\s+of\s+(?:a|an|any)\s+(?:better|other)\s+[a-z]+(?=\.)", ""),
    (r"\b(his|her)\s+own\s+middle(?=\.|,)", r"\1 own waist"),
    (r",\s+and\s+(?:then\s+)?there\s+is\s+only\s+waiting\b[^.]*(?=\.)", ""),
    (r",\s+and\s+it\s+is\s+still\s+there(?=\.)", ""),
    (r"\s+so\s+that\s+it\s+has\s+somewhere\s+to\s+go(?=\.)", ""),
    (r"\bIn\s+the\s+empty\s+chair\s+the\s+(warm|hot|wet)\s+towel\s+is\s+still\s+breathing(?=\.)", r"The \1 towel still steams in the empty chair"),
    (r",\s+more\s+(?:politely|gently|carefully|patiently|humbly)(?=\.)", ""),
    (r"^(He|She)\s+asks\s+for\s+how\s+long\b", r"\1 speaks"),
    (r"^(He|She)\s+stays\s+until\s+the\s+sails\s+are\s+[^.,]*,\s+and\s+then\s+(?:he|she)\s+stays\s+a\s+little\s+longer\b", r"\1 stands on the quay and looks at three small sails far out at sea"),
    (r"\s+and\s+apologizes\s+to\s+(?:both|them|everyone|everybody)(?=\.)", ""),
    (r"\s+that\s+will\s+not\s+(?:get|grow)\s+older(?=\.)", ""),
    (r"\bgets\s+up,\s+and\s+it\s+is\s+the\s+one\s+[^.]*\bthat\s+stays(?=\.)", "gets up"),
    # 237. tur (Napoli'de dönme dolap, Senegal'de masalcı, yaycı, erişteci, gazete uçurtma, piyano akortçusu, Brugge 1433, Pekin 1279)
    (r"\s+since\s+(?:somebody|someone)['’]s\s+[a-z]+(?=\.)", ""),
    (r"\bhas\s+given\s+every\s+(?:piece|one|part)(?:\s+of\s+them)?\s+a\s+name(?=\.)", "points at the pieces one by one"),
    (r"\s+at\s+(?:two|three|four)\s+different\s+speeds(?=\.)", ""),
    (r"\bgroans,\s+thinks\s+about\s+it,\s+and\s+goes(?=\.)", "begins to turn"),
    (r"^(?:He|She)\s+has\s+come\s+for\s+the\s+[^.,]*,\s+and\s+(?:he|she)\s+has\s+come\s+for\s+the\s+[^.]*(?=\.)", "They sit facing each other"),
    (r"\btalks\s+about\s+the\s+weather(?=\.)", "talks"),
    (r"^At\s+the\s+word\s+[a-z]+\s+(the\s+[a-z]+)\b", lambda m: f"{m[1][0].upper()}{m[1][1:]}"),
    (r"\bmakes\s+the\s+([a-z]+)\s+with\s+two\s+hands\b[^.,]*,\s+and\s+the\s+shadow\s+of\s+it\s+is\s+bigger\s+than\s+the\s+([a-z]+)(?=\.)", r"raises both hands, and a huge shadow of a \1 falls on the \2"),
    (r",?\s+and\s+for\s+a\s+(?:second|moment)\s+the\s+whole\s+[a-z]+\s+(?:leans|holds|breathes|listens|waits)\b[^.]*(?=\.)", ""),
    (r"\s+and\s+takes\s+its\s+time\s+coming\s+down(?=\.)", ""),
    (r",?\s+and\s+they\s+(?:go|keep)\s+on\s+(?:arriving|coming)(?=\.)", ""),
    (r",?\s+and\s+the\s+wind\s+would\s+like\s+to\s+[^.]*(?=\.)", ""),
    (r",?\s+and\s+(?:somebody|someone)\s+[^.,]*\bto\s+have\s+taken\s+the\s+other\s+end(?=\.)", " and pulls upward"),
    (r"\s+that\s+(?:he|she)\s+has\s+(?:played|sung|said|made)\s+at\s+the\s+end\s+of\s+[^,.]*(?=[,.])", ""),
    (r"^(The\s+[a-z]+)\s+has\s+come\s+to\s+tell\s+(her|him|them)\s+that\s+[^,.]*,\s+and\s+has\s+brought\s+(his|her)\s+own\s+([a-z]+)\b[^.]*(?=\.)", r"\1 stands in front of \2 with \3 own \4 in one hand"),
    (r",?\s+for\s+the\s+(?:second|third|fourth|tenth|hundredth)\s+time\s+(?:this|today|that)\b[^,.]*(?=[,.])", ""),
    (r",\s+so\s+that\s+it\s+has\s+time\s+to\s+[^.]*(?=\.)", ""),
    (r",\s+and\s+the\s+(?:sermon|speech|lecture|list)\s+gets\s+(?:shorter|longer)(?=\.)", ""),
    (r"\bthe\s+[a-z]+\s+is\s+a\s+little\s+lighter\s+and\s+heaven\s+a\s+little\s+nearer,\s+and\s+", ""),
    (r"^(The\s+[a-z]+)\s+says\s+it\s+(?:politely|softly|quietly)(?=\.)", r"\1 bows and speaks"),
    (r",?\s+as\s+one\s+(?:looks|knocks|waits|nods|smiles|bows|greets|listens|speaks|talks)\s+[^.,;]*(?=[.,;])", ""),
    (r",\s+(?:on\s+time,\s+)?as\s+it\s+(?:was|did)\s+before\s+there\s+were\s+[a-z]+(?=\.)", ""),
    (r"^[A-Z][^.]*,\s+it\s+says,\s+and\s+(the\s+[a-z]+),\s+who\s+cannot\s+read,\s+can\s+see\s+[^.]*(?=\.)", lambda m: f"{m[1][0].upper()}{m[1][1:]} looks at it"),
    # 236. tur (Hive'de kırık kâse, İrlanda'da çan, dantel, sörf tahtası, üçgen zil, tuzcu, Kilwa'da terazi, 1944'te fener)
    (r",?\s+and\s+the\s+(?:price|anger|silence|fear|question|doubt)\s+leaves\s+the\s+room(?=\.)", ""),
    (r"\s+to\s+see\s+who\s+is\s+[a-z]+(?=\.)", ""),
    (r"\bis\s+of\s+a\s+(?:third|second|different)\s+opinion(?=\.)", "looks down"),
    (r",?\s+and\s+(?:he|she)\s+knows\s+each\s+(?:one|of\s+them)\s+by\s+[^.]*(?=\.)", ""),
    (r"\s+so\s+fast\s+(?:now\s+)?that\s+only\s+the\s+[a-z]+\s+can\s+follow(?:\s+them)?(?=\.)", " very fast"),
    (r"^(It|The\s+[a-z ]+?)\s+is\s+still\s+an?\s+([a-z]+),\s+an?\s+very\s+[a-z]+\s+\2,\s+and\b[^.]*(?=\.)", r"\1 lies there unfinished"),
    (r"\blets\s+(his|her)\s+(palms|hands|fingers|fingertips)\s+do\s+the\s+(?:looking|seeing|reading|thinking)(?=\.)", r"runs \1 \2 over it"),
    (r",\s+as\s+(?:he|she)\s+(?:once\s+)?(?:nodded|smiled|waved|bowed|looked)\s+at\s+[^,.]*(?=[,.])", ""),
    (r"\b(looks|stares)\s+at\s+(the\s+[a-z]+)\s+until\s+it\s+goes\s+away(?=\.)", r"\1 at \2"),
    (r"\bhas\s+understood\s+the\s+(?:principle|rules?|game|idea)\s+and\s+", ""),
    (r"^The\s+gold\s+goes\s+up,\s+(?:and\s+)?the\s+([a-z]+)['’]s\s+eyebrows\s+go\s+up\s+with\s+it(?=\.)", r"The pan with the gold goes up, and the \1 raises both eyebrows"),
    (r"^A\s+gust\b[^:.]*:\s+for\s+a\s+moment\s+", "A gust of wind blows the dust up, and "),
    (r",\s+and\s+is,\s+for\s+as\s+long\s+as\s+it\s+lasts,\s+[^.]*(?=\.)", ""),
    (r"\s+and\s+there\s+should\s+(?:only\s+)?be\s+(?:only\s+)?(?:one|none|two)(?=\.)", ""),
    (r",\s+and\s+then,\s+for\s+good\s+measure,\s+[^.]*(?=\.)", ""),
    (r"^When\s+the\s+boots\s+have\s+gone\b[^,.]*,\s+(he|she)\b", lambda m: m[1].capitalize()),
    (r",\s+not\s+in\s+slices,\s+(?:but\s+)?in\s+halves(?=\.)", " into two halves"),
    (r"\btakes\s+its\s+half,\s+and\s+then\b[^.]*\bfingers(?=\.)", "takes one half"),
    # 235. tur (Umman'da sandık, Gent'te atlıkarınca, Girit'te hamur, tabelacı, kesilen örgü, peynir mahzeni, Toledo çevirmenleri, And Dağları'nda kipu)
    (r"\bhas\s+rusted\s+into\s+a\s+single\s+[a-z]+(?=\.)", "is rusted shut"),
    (r",\s+who\s+(?:only\s+)?came\s+for\s+the\s+[a-z]+,\s+sits\s+down\s+instead(?=\.)", " sits down"),
    (r",?\s+but\s+it\s+has\s+forgotten\s+(?:what|how|why)\s+[^.]*(?=\.)", ""),
    (r"^The\s+horses\s+go\s+round,\s+one,\s+two,\s+an?\s+[a-z]+\s+one,", "The wooden horses of the carousel go round,"),
    (r"\s+to\s+(?:somebody|someone)\s+who\s+is\s+(?:not|no\s+longer)\s+there(?=\.)", ""),
    (r"\bhas\s+doubled\s+its\s+opinion\s+of\s+itself\b", "has doubled in size"),
    (r",?\s+and\s+with\s+every\s+[a-z]+\s+it\s+forgives\s+(?:him|her)\b[^.]*(?=\.)", ""),
    (r",?\s+and\s+the\s+whole\s+(?:yard|garden|street|sky|room|village)\s+is\s+in\s+it\b[^.]*(?=\.)", ""),
    (r"\bdoes\s+the\s+steering\s+on\b", "rests on"),
    (r"\s+and\s+has\s+the\s+(window|sky|lamp|moon)\s+in\s+it(?=\.)", r" and shines in the light of the \1"),
    (r"\bsees\s+the\s+fly(?=\.)", "sees a fly on the wet paint"),
    (r",?\s+and\s+the\s+[a-z]+\s+looks?\s+at\s+(?:nobody|no\s+one)(?=\.)", ""),
    # "Pigeons explode from the rafters" (buharlı makine, 260. tur): patlama çiziliyordu; "both of them freeze" (Masai köyü): buz kesmiş insan
    (r"\b((?:[Pp]igeons|[Dd]oves|[Bb]irds|[Ss]parrows|[Cc]rows|[Rr]avens|[Gg]ulls|[Ss]eagulls|[Dd]ucks|[Gg]eese|[Ss]tarlings|[Ss]wallows|[Bb]ats)\s+)(?:explode|burst)\s+(?=(?:from|off|out\s+of|into|up)\b)", r"\1fly up "),
    # "They collapse in a tangle of limbs" (buzdaki koç, 265. tur): yığın hâlinde fazladan kol bacak çiziliyor; tek kişide söz düşer
    (r"^((?:They|(?:Both|All|The\s+two|The\s+three)(?:\s+of\s+them)?|(?:The\s+)?[\w-]+\s+and\s+(?:the\s+|his\s+|her\s+)?[\w-]+)\b[^.]*?)\s+(?:in|into)\s+an?\s+(?:[a-z]+\s+)?(?:tangle|heap|knot|jumble|pile|mess)\s+of\s+(?:[a-z]+\s+)?(?:limbs|arms\s+and\s+legs|legs\s+and\s+arms|arms|legs|elbows)(?:\s+and\s+[a-z]+)?\b", r"\1 side by side"),
    (r",?\s+(?:in|into)\s+an?\s+(?:[a-z]+\s+)?(?:tangle|heap|knot|jumble|pile|mess)\s+of\s+(?:[a-z]+\s+)?(?:limbs|arms\s+and\s+legs|legs\s+and\s+arms|elbows)(?:\s+and\s+[a-z]+)?\b", ""),
    # "all three of them black with tallow" (Haliç 1453, 268. tur): ten siyaha boyanır; "For a heartbeat the ship hangs on nothing": gemi havada durur; "walk off the far end of the bridge": köprüden atlarlar
    (r"\bblack\s+with\s+(tallow|grease|oil|soot|coal(?:\s+dust)?|mud|dirt|ink|ash|tar|smoke)\b", r"streaked with dark \1"),
    (r"^(?:For\s+(?:a|one|an)\s+(?:\w+\s+)?(?:heartbeat|moment|second|instant|breath),?\s+)[^,.;]*\b(?:hangs?|hovers?|floats?|dangles?)\s+(?:on|over|above|in)\s+(?:nothing|nothingness|empty\s+air|thin\s+air)[.]", ""),
    (r"\b(walks?|walking|steps?|stepping)\s+off\s+the\s+(?:far|other|opposite)\s+(?:end|side)\s+of\s+the\s+((?:[a-z]+\s+)?bridge)\b", r"\1 onto the road at the far end of the \2"),
    # "A single gear glints, one tooth missing" (saatçi, 268. tur): eksik diş adamın ağzında çizilir
    (r"\b((?:gear|cog|cogwheel|wheel|sprocket)\b[^.;]*?,\s+)one\s+tooth\s+(?:missing|gone|broken)\b", r"\1a small gap in its toothed edge"),
    # "He chalks a smaller statue inside the broken half of the stone" (Nil taş ocağı, 268. tur): tebeşirle çizilen heykel gerçek heykel olurdu
    (r"\b(H|h|Sh|sh)e\s+(?:chalks|scratches|sketches)\s+(an?)\s+((?:(?!of\b)[a-z]+\s+){0,2}?(?:statue|figure|face|bird|lion|fish|boat|ship|horse|sun|eye|hand|column|door))\s+(?:inside|in|on|onto|into|across)\s+", r"\1e draws the white chalk outline of \2 \3 on "),
    (r"\b(crust|bread|loaf)\s+sings\b", r"\1 crackles"),
    # "with a thin bone folder, easing it up a hair at a time" (ciltçi, 267. tur): dosya ve saç çiziliyor; "tucked under his arm like a loaf of bread": elinde ekmek
    (r"\bbone\s+folder\b", "flat bone tool"),
    (r"\b(?:a|one)\s+hair(?:['’]s\s+(?:breadth|width))?\s+at\s+a\s+time\b", "little by little"),
    (r"\b((?:tucked|held|carried|clutched|cradled|pressed|balanced)\s+(?:under|against|in|on)\s+(?:his|her|one|both)\s+(?:[a-z]+\s+)?[a-z]+)\s+like\s+an?\s+[^,.;]+(?=[,.;])", r"\1"),
    # "The sun is a pale coin" (Sahra kervanı, 266. tur): gökte madeni para; "slots the hammer back between its neighbors" (piyano ustası): komşu insan; "taps it home" (katedral): ev
    (r"^The\s+(sun|moon)\s+is\s+(?:only\s+|just\s+)?an?\s+((?:pale|dull|white|silver|red|thin|small|weak|dim|cold|copper|gold|golden|blood-red)\s+)?(?:coin|disc|disk|plate|button|wafer)\b", lambda m: f"The {m[1]} is {(m[2] or 'pale ').strip()} and round in the sky"),
    (r"\b(the|his|her)\s+((?:[a-z]+\s+)?)([a-z]{3,})\s+(back\s+)?(between|among|beside|next\s+to)\s+its\s+neighbou?rs\b", lambda m: f"{m[1]} {m[2]}{m[3]} {m[4] or ''}{m[5]} the other {m[3]}{'' if m[3].endswith('s') else 's'}"),
    (r"\b((?:taps|hammers|knocks|pounds|slams)\s+(?:it|them)|(?:taps|hammers|drives|knocks|pounds|strikes|slams|pushes|presses)\s+(?:the|an?|his|her|each|another)\s+(?:[a-z]+\s+){0,2}?(?:pegs?|wedges?|nails?|bolts?|spikes?|pins?|stakes?|rivets?|keys?|plugs?|keystone|stones?|beams?|latch|dowels?|cork|screws?|tenons?|joints?))\s+home\b(?!\s+(?:to|from|with|on|in|again|safe)\b)", r"\1 into place"),
    (r"\b(tumble|fall|drop|roll|plunge|disappear|vanish|spin|crumble)(s?)\s+into\s+the\s+(?:black\s+|dark\s+|empty\s+)?void\b", r"\1\2 into the depths far below"),
    (r"\b(lights|lamps|windows)\s+blur\s+(?=(?:behind|beyond|below|outside|past|around)\b)", r"\1 glow "),
    # "the ram whose hind legs have broken through" (buz, 265. tur): kırık bacak çiziliyordu, buza batan bacaktır
    (r"(\b(?:ice|ground|crust|snow)\b[^.]*?\b(?:legs?|hoof|hooves|feet|foot|paws?|boots?)\s+(?:has|have))\s+broken\s+through(?!\s+(?:the|it)\b)", r"\1 sunk through it"),
    (r"\bthe\s+lens\s+of\s+(the|his|her)\s+((?:[a-z]+\s+)?(?:lantern|lamp))\b", r"the glass of \1 \2"),
    (r"\b(fly\s+up)\s+up\b", r"\1"),
    (r"\b((?:both|all|the\s+(?:two|three))\s+of\s+them|they|They)\s+freeze(?=\.|,|\s+(?:in\s+place|where|at\s+once|mid))", r"\1 stand still"),
    (r"^The\s+(grass|brush|reeds|bushes)\s+closes?,\s+and\s+nothing\s+moves(?=\.)", r"The tall \1 is still"),
    # "He explodes forward" (koşucu, 261. tur): patlama; "flies out of it": havada uçan koşucu; "stand black against a red glow" (Pompeii); "Water answers from below" (çöl kalesi)
    (r"\b(He|She|he|she)\s+explodes\s+(forward|ahead|out\s+of\s+the\s+blocks|off\s+the\s+line|into\s+a\s+(?:run|sprint))(?=[.,;]|\s+and\b)", lambda m: f"{m[1]} sprints {m[2] if not m[2].startswith('into') else 'forward'}"),
    (r"\b(leans\s+into\s+the\s+(?:bend|curve|turn|corner)\s+and)\s+flies\s+out\s+of\s+it\b", r"\1 races out of it"),
    (r"\b(stand|stands|standing)\s+black\s+against\b", r"\1 dark against"),
    (r"^Water\s+(?:answers|replies|whispers)\s+(?:from\s+)?(?:far\s+)?(?:below|down\s+there|underneath)(?=\.)", "Dark water glints far below in the hole"),
    (r"\b(They|they)\s+push\s+down\s+the\s+((?:[a-z]+\s+)?(?:street|lane|road|alley|path|corridor))\b", r"\1 hurry down the \2"),
    (r"\bpulling\s+until\s+the\s+(buckle|strap|belt)\s+bites\b", r"pulling the \1 tight"),
    (r"\buntil\s+an?\s+((?:orange|yellow|red)\s+life\s+(?:jacket|vest))\s+breaks\s+the\s+surface\b", r"until a person in an \1 comes up out of the water"),
    (r"\ban\s+(yellow|red)\s+(life\s+(?:jacket|vest)\s+comes)\b", r"a \1 \2"),
    (r",?\s+instead\s+of\s+(?:an?|the|his|her)\s+(?:[a-z]+\s+)?[a-z]+(?=[.,;]|\s+and\b)", ""),          # "lifts out a bundle of letters instead of a violin" (Venedik): keman da çiziliyordu
    (r",\s+and\s+(?:nobody|no\s+one)\s+(?:moves|stops|touches|disturbs|notices|answers|claps|speaks|minds|objects|wakes)\b(?!\s+(?:but|except))[^.,;]*(?=\.)", ""),
    (r",\s+and\s+(?:nobody|no\s+one)\s+(?:comes|walks|steps|is)\s+(?:in|there|inside)(?=\.)", ""),          # "looks up at the door as the bell rings, and nobody comes in" (berber, 259. tur)
    (r"^On\s+the\s+(front|back|cover|label)\s+(he|she)\s+has\s+written\b[^.]*(?=\.)", lambda m: f"{m[2].capitalize()} has written a few words on the {m[1]}"),
    (r",\s+as\s+(?:he|she)\s+has\s+done\s+(?:every|since|for|all)\s+[^,.]*(?=[,.])", ""),
    (r"\bthe\s+(?:face|side)\s+(?:that\s+)?it\s+(?:does\s+not|never)\s+shows?\s+[^,.]*(?=[,.])", "its lower side"),
    (r",?\s+so\s+that\s+(?:nobody|no\s+one)\s+will\s+(?:ever\s+)?(?:know|notice|see|guess)\b[^.]*(?=\.)", ""),
    (r"\b(he|she)\s+catches\s+it\s+in\s+(?:Latin|Greek|Arabic|Spanish|French|English|Hebrew)\b", r"\1 writes it down"),
    (r"^At\s+the\s+(?:word|sign)\s+for\s+[a-z]+\s+they\s+stop(?=\.)", "They stop reading"),
    (r"\bdraws\s+it\s+(in\s+the\s+[^,.]*),\s+(an?\s+(?:[a-z]+\s+)?[a-z]+),", r"draws \2 \1,"),
    (r"\bthe\s+middle\s+of\s+the\s+nothing\b", "the middle of the ring"),
    (r",\s+just\s+as\s+it\s+is,\s+with\s+the\s+hole(?=\.)", ""),
    (r"\band\s+then\s+(his|her)\s+knees\s+hold\s+a\s+meeting\b[^.]*(?=\.)", r"and \1 knees shake"),
    (r"\breads\s+over\s+(his|her)\s+shoulder\b", r"looks over \1 shoulder"),
    # 234. tur (Venedik'te su baskını, İsfahan damları, tartçı, atkı, saatçi, bostanda balkabağı, Berlin 1989, Lizbon tersanesi)
    (r"^The\s+(city|town|village|street)\s+has\s+gone\s+down\s+to\s+(?:the|its)\s+knees\b[^.]*(?=\.)", r"The \1 stands knee-deep in water"),
    (r"\bshows\s+(?:her|him|them)\s+(two|three|four)\s+fingers,\s+then\b[^.]*(?=\.)", r"holds up \1 fingers"),
    (r"\b(rope|string|cord|strap|handle|zipper|button)(\s+of\s+the\s+(?:[a-z]+\s+)?[a-z]+)?\s+gives\s+up(?=\.)", r"\1\2 snaps"),
    (r"\s+and\s+swears\s+in\s+an?\s+[^.]*\blanguage(?=\.)", " and shouts"),
    (r",?\s+(?:and|but)\s+will\s+not\s+(?:discuss|explain|talk\s+about)\s+it(?=\.)", ""),
    (r"\s+until\s+the\s+[a-z]+\s+laughs\s+back(?=\.)", ""),
    (r"^Two\s+pairs\s+of\s+feet\b[^.]*\bacross\s+(the\s+[a-z]+)(?=\.)", r"They run across \1"),
    (r"^(He|She)\s+measures\s+it,\s+and\s+(?:his|her)\s+stomach\s+[^.]*(?=\.)", r"\1 stops at the edge and looks down into the gap"),
    (r"\b(he|she)\s+has\s+run\s+out\s+of\s+(roof|road|street|bridge)(?=\.)", r"\1 stands at the end of the \2"),
    (r",\s+who\s+has\s+(?:an?|his|her|its)\s+(?:own\s+)?opinion\s+(?:about|on|of)\s+[^,.]*,", ""),
    (r"^When\s+(he|she)\s+looks\s+up\s+again,\s+\1\s+is\s+holding\s+nothing,\s+and\s+", lambda m: f"{m[1].capitalize()} looks up, and "),
    (r"\bthe\s+(steam|smell|smoke)\s+tells\s+(him|her)\s+everything\b[^.]*(?=\.)", lambda m: f"the {m[1]} rises into {'his' if m[2] == 'him' else 'her'} face"),
    (r",\s+where\s+the\s+(?:second|other)\s+chair\s+has\s+been\s+empty\s+(?:since|for)\s+[^.]*(?=\.)", " beside an empty chair"),
    (r",?\s+and\s+now\s+it\s+is\s+starting\s+to\s+look\s+for\s+the\s+door(?=\.)", " and lies in folds toward the door"),
    (r"^(?:It|The\s+(?:[a-z]+\s+)?(watch|clock))\s+stopped\s+at\s+([a-z -]+?)\s+on\s+an?\s+(?:day|night|morning|evening)\b[^.]*(?=\.)", lambda m: f"The hands of the {m[1] or 'watch'} stand still at {m[2]}"),
    (r"\bputs\s+the\s+(?:glass|loupe)\s+to\s+(his|her)\s+eye\s+and\s+goes\s+in(?=\.)", r"puts the loupe to \1 eye and bends over the workbench"),
    (r",?\s+and\s+(his|her)\s+hands,\s+which\s+[^,.]*,\s+do\s+not\s+[^.]*(?=\.)", r", and \1 hands are steady"),
    (r"\bbreathes\s+out\s+through\s+(his|her)\s+nose,\s+away\s+from\s+(?:it|them)(?=\.)", r"holds \1 breath"),
    (r"^All\s+(?:summer|year|spring|autumn)\s+(it|the\s+[a-z ]+?)\s+has\s+been\s+eating\s+the\s+sun,\s+and\s+now\s+it\s+", lambda m: f"{m[1][0].upper()}{m[1][1:]} "),
    (r"\bwill\s+not\s+fit\s+through\s+the\s+(gate|door|doorway|window)(?=\.)", r"is wider than the \1"),
    (r"^(He|She)\s+gets\s+both\s+arms\s+around\s+(it|the\s+[a-z ]+?),\s+and\s+(his|her)\s+cheek\b[^.]*(?=\.)", r"\1 wraps both arms around \2 and presses \3 cheek against it"),
    (r"^For\s+[a-z-]+\s+years\s+(he|she)\s+has\s+known\s+the\s+other\s+side\b[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} looks up at the wall"),
    (r"\bholds\s+the\s+(lamp|lantern|torch|flashlight)\s+a\s+little\s+lower,\s+where\s+[^.]*(?=\.)", r"lowers the \1 a little"),
    (r"^(The\s+[a-z]+)\s+knows\s+the\s+([a-z]+)\s+before\s+(?:he|she)\s+knows\s+the\s+[a-z]+(?=\.)", r"\1 stares at the \2"),
    (r"\bis\s+very\s+busy\s+with\s+the\s+(tower|sky|clouds|ceiling)(?=\.)", r"looks up at the \1"),
    (r"^[A-Z][^.\"]*,\s+says\s+the\s+([a-z]+),\s+and\s+(?=[a-z]+s\b)", r"The \1 "),
    (r"^At\s+noon\s+they\s+let\s+the\s+(?:river|sea|water)\s+in\b[^.]*(?=\.)", "At noon the ship stands in the water"),
    (r"^One\s+drop\s+has\s+found\s+a\s+way(?:\s+in)?(?=[,.])", "One drop of water comes through the planks"),
    (r"\bknocks\s+on\s+the\s+(wall|door|gate)\s+with\s+(his|her)\s+knuckles,\s+politely,\s+as\s+one\s+[^.]*(?=\.)", r"knocks on the \1 with \2 knuckles"),
    # 233. tur (Vietnam'da mağara, İzlanda'da buzul, kuklacı, gelinlikçi, süt dişi, demirci, Ninova kitaplığı, Britanya'da Roma kampı)
    (r"^The\s+(ceiling|roof)\s+comes\s+down\s+to\s+meet\s+(them|him|her)(?=\.)", r"The low \1 hangs just above \2"),
    (r"\bpush\s+the\s+(?:stone|rock|ceiling)\s+along\s+with\s+their\s+hands(?=\.)", "push against the low ceiling with their hands"),
    (r"\s+from\s+so\s+(high\s+up|far\s+(?:up|away|off))\s+that\s+it\s+[^.]*(?=\.)", lambda m: " from far away" if re.search("away|off", m[1]) else " from high above"),
    (r"^(The\s+[a-z]+)\s+has\s+(?:his|her)\s+own\s+opinion\s+(?:about|on|of)\s+[^.]*(?=\.)", r"\1 frowns"),
    (r",\s+which\s+(?:still\s+)?owes\s+(?:him|her|them)\s+[^.,]*(?=\.)", ""),
    (r"\ba\s+piece\s+of\s+the\s+bridge\s+lets\s+go\s+and\s+is\s+(?:not|never)\s+(?:heard|seen)(?:\s+of)?\s+again(?=\.)", "a piece of the bridge breaks off and drops into the depth"),
    (r"^Everything\s+turns\s+(red|orange|green|blue|golden|pink),\s+(?=the\s)", lambda m: f"{m[1].capitalize()} light lies on "),
    (r"\b(a|the)\s+dot\s+grows\s+(blades|rotors|wings)(?=\.)", lambda m: f"{m[1]} small {'plane' if m[2] == 'wings' else 'helicopter'} comes closer in the sky"),
    (r",\s+looks\s+around,\s+and\s+finds\s+(him|her|them)(?=\.)", r" and turns to \1"),
    (r",?\s+and\s+(?:the\s+[a-z ]+['’]s|his|her|its)\s+[a-z]+\s+is\s+the\s+one\s+that\s+(?:clicks|creaks|cracks|squeaks|groans|pops)(?=\.)", ""),
    (r",?\s+and\s+only\s+the\s+[a-z]+\s+knows?(?:\s+it)?(?=\.)", ""),
    (r",?\s+and\s+it\s+(?:goes|keeps)\s+on\s+coming(?:,\s+[a-z]+\s+after\s+[a-z]+)?(?=\.)", " and pulls out its whole length"),
    (r"^(He|She)\s+turns\s+once,\s+and\s+(the\s+(?:[a-z]+\s+)?[a-z]+)\s+takes\s+an?\s+(?:second|moment|breath|heartbeat)\s+longer(?:\s+to\s+[a-z]+)?(?=\.)", lambda m: f"{m[1]} turns once, and {m[2]} swings after {'him' if m[1] == 'He' else 'her'}"),
    (r"\bswitches\s+off\s+the\s+(mannequins|statues|puppets|dolls|paintings)\s+one\s+by\s+one(?=\.)", r"switches off the lamps above the \1 one by one"),
    (r"\b(and\s+)(his|her)\s+whole\s+(?:face|smile|grin)\s+is\s+(?:a|one)\s+(?:big\s+)?gap(?=\.)", lambda m: f"{m[1]}{'he' if m[2] == 'his' else 'she'} grins with a gap in {m[2]} front teeth"),
    (r"\b(goes|slides|comes)\s+(into\s+the\s+fire|out)\s+black\s+and\s+(?:sullen|silent|cold|stubborn)\b", r"\1 \2 black"),
    (r"\bcomes\s+out\s+the\s+colou?r\s+of\s+(?:an?\s+|the\s+)?(tangerine|orange|sunset|pumpkin|cherry|cherries|blood|honey|butter|sun)(?=[.,])",
     lambda m: f"comes out glowing {dict(cherry='red', cherries='red', blood='red', honey='golden', butter='yellow', sun='yellow').get(m[1], 'orange')}"),
    (r"^The\s+hammer\s+(?:talks|speaks|sings),\s+(?:and\s+)?the\s+anvil\s+answers\b[^.]*(?=\.)", "The hammer strikes the anvil, and sparks fly"),
    (r"^(Under\s+(?:each|every)\s+blow)\s+(it|the\s+[a-z]+)\s+gives\s+in\b", r"\1 \2 bends"),
    (r"^The\s+water\s+(?:screams|shrieks|yells)\b[^.]*(?=\.)", "The water boils up in a cloud of steam"),
    (r"\blays\s+(a|one)\s+finger\s+on\s+(his|her)\s+lips,?\s+and\s+then\s+the\s+(?:same\s+)?finger\s+on\s+the\s+", r"lays \1 finger on \2 lips and then points at the "),
    (r"^It\s+has\s+(rained|snowed)\s+since\s+[^.]*(?=\.)", lambda m: f"It {m[1][:-2]}s"),
    (r",?\s+and\s+when\s+(?:he|she)\s+wants\s+to\s+put\s+it\s+(?:back\s+)?on(?:\s+again)?,\s+(?:somebody|someone)\s+has\s+moved\s+in(?=\.)", ""),
    # 232. tur (Kapalıçarşı, savanada tren, mektup yazan, sufle, yoga, şeftali kavanozu, Hattuşa, Varşova'da bodrum)
    (r"^It\s+holds\s+(her|him),\s+it\s+holds\s+\1,\s+and\s+then\s+[^.]*(?=\.)", lambda m: f"{'She' if m[1] == 'her' else 'He'} slips"),
    (r"\bcomes\s+up\s+with\s+the\s+(fountain|river|sea|pond|lake|pool)\s+in\s+(?:both|her|his)\s+(?:shoes|boots|pockets)\s+and\s+", r"climbs out of the \1 soaking wet with "),
    (r"\bconsiders\s+(the\s+[a-z]+),\s+considers\s+(the\s+[a-z]+)(?=\.)", r"looks at \1, then at \2"),
    (r"^(?:He|She)\s+has\s+written\s+([a-z]+)\s+letters\b[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} sealed letters lie on the desk"),
    (r"^The\s+(?:[a-z]+\s+)?(sheet|page|canvas)\s+is\s+as\s+(?:white|blank|empty)\s+as\s+[^.]*(?=\.)", r"The \1 is still blank"),
    (r"^The\s+(nib(?:\s+of\s+the\s+(?:[a-z]+\s+)?pen)?|pen|quill)\s+touches\s+down(?=\.)", r"The \1 touches the paper"),
    (r"\b(the)\s+rain\s+is\s+(?:writing|typing|talking|drumming)\s+(?:much\s+)?(?:faster|louder|more)(?=\.)", r"\1 rain runs down the window"),
    (r",?\s+and\s+there\s+is\s+no\s+(?:address|name)\s+on\s+the\s+envelope(?=\.)", " and slips it into a blank envelope"),
    (r"(?<=\bbreath)\s+for\s+(?:both|all)\s+of\s+them(?=\.)", ""),
    (r"\bwalks\s+as\s+(?:if|though)\s+the\s+(?:floor|ground|house|hall)\s+(?:were|was)\s+asleep(?=\.)", "walks on tiptoe"),
    (r",?\s+because\s+that\s+is\s+what\s+(?:it\s+is|they\s+are)\s+for(?=\.)", ""),
    (r"^The\s+(city|town|village|street|harbou?r)\s+is\s+(?:still\s+)?(?:turning\s+over\s+in\s+its\s+sleep|fast\s+asleep)(?=\.)", r"The \1 is still quiet"),
    (r",\s+where\s+there\s+has\s+never\s+been\s+(?:any|one)(?=[,.])", ""),
    (r",?\s+and\s+(?:he|she)\s+lets\s+(?:it|them)(?=\.)", ""),
    (r",?\s+and\s+the\s+[a-z]+(?:th|second|third|first)\s+has\s+made\s+up\s+its\s+mind(?=\.)", ""),
    (r"^Nothing\s+moves\s+except\s+(one|an?)\s+(eyebrow|finger|ear|whisker|toe)(?=\.)", r"Only one \2 moves"),
    (r"\bthe\s+summer\s+runs\s+down\s+(?=(?:his|her)\b)", "the sweet juice drips down "),
    (r",?\s+and\s+(?:the\s+[a-z]+|he|she)\s+has\s+(?:already\s+)?dropped\s+it\s+(?:once|twice)(?:\s+already)?(?=\.)", ""),
    (r",?\s+and\s+the\s+[a-z]+\s+ha(?:ve|s)\s+sat\s+down\s+with\s+(?:it|him|her)(?=\.)", ""),
    (r",\s+left,\s+right(?:,\s+left,\s+right)?,\s+(?=and\b)", " "),
    (r",\s+left,\s+right(?:,\s+left,\s+right)?(?=\.)", ""),
    (r"\s*,?\s+and\s+take\s+the\s+light\s+with\s+them(?:\s+each\s+time)?(?=\.)", ""),
    (r"\ban?\s+([a-z]+)\s+(?:that\s+is\s+)?(?:thinner|finer)\s+than\s+(?:the\s+)?(?:silence|an?\s+hair|an?\s+breath)(?=[,.])", r"a very thin \1"),
    (r"\s+as\s+one\s+(?:closes|shuts|holds|lifts|covers|carries|strokes|touches)\s+[^.,;]*(?=[.,;])", ""),
    # 231. tur (Zanzibar'da ayna, fiyortta çan, kurdele, pizzacı, Kyoto'da kâse, pota, Haarlem'de lale soğanı, Kitty Hawk)
    (r"\bcomes\s+(up|down)\s+and\s+comes\s+\1\b", r"comes \1"),
    (r"^It\s+answers\s+with\s+(water|dust|smoke|sand)(?=\.)", lambda m: f"{m[1].capitalize()} runs out of it" if m[1] in ("water", "sand") else f"{m[1].capitalize()} rises from it"),
    (r",?\s+and\s+that\s+is\s+the\s+end\s+of\s+(?:the|it|that)\b[^.]*(?=\.)", ""),
    (r"\s+from\s+the\s+(?:year|day|time)\s+(?:he|she)\s+(?:started|began|came)\b[^.]*(?=\.)", ""),
    (r",\s+(?:thinks\s+better\s+of\s+it|changes\s+(?:his|her)\s+mind),\s+and\s+", " and "),
    (r"\b(crack|hole|mark|pattern|handle)((?:\s+(?:in|on)\s+the\s+[a-z]+)?)\s+looks\s+at\s+(her|him)(?=[.,])", r"\1\2 faces \3"),
    (r"^There\s+is\s+(?:nobody|no\s+one)\s+(?:on|in|at)\s+the\s+((?:other|second)\s+)?(cushion|chair|bench|seat|pillow|stool|bed|sofa)(?=\.)", lambda m: f"The {m[1] or ''}{m[2]} is empty"),
    (r"\s+all\s+the\s+same(?=[,.])", ""),
    (r",\s+waits\s+as\s+long\s+as\s+[^,.]*(?=,)", ""),
    (r",\s+makes\s+up\s+its\s+mind,\s+and\s+goes\s+the\s+wrong\s+way(?=\.)", " and drops off the wrong side"),
    (r",?\s+and\s+(his|her)\s+(shirt|vest|dress|coat|sleeve|apron|trousers)\s+pays\s+for\s+it(?=\.)", r", and muddy water splashes \1 \2"),
    (r"\ba\s+(plate|bowl|pot)\s+is\s+(?:put|set)\s+(?:down\s+)?on\s+(a|the)\s+table\b", r"a \1 of food is on \2 table"),
    (r"^For\s+(?:this|it|that)\s+(the\s+[a-z]+|he|she)\s+would\s+give\s+[^.]*?,\s+and\s+(?:he|she)\s+says\s+so\s+(?=with\s)", lambda m: f"{m[1][0].upper()}{m[1][1:]} pleads "),
    (r"\s+until\s+there\s+is\s+no\s+more\s+[a-z]+\s+to\s+[a-z]+(?:\s+on)?(?=\.)", ""),
    (r"^(?:One|Two|Three|Ten|Twelve|Twenty|Thirty|Sixty)\s+(?:seconds|minutes):\s+([a-z])", lambda m: m[1].upper()),
    (r"\s+because\s+it\s+can\s+reach\s+(?:that|it)(?=\.)", ""),
    (r"\bhas\s+been\s+listening(?=\.)", "pricks up its ears"),
    # 230. tur (fener kayası, Napoli'de trompet, neon ustası, Racastan'da şemsiye, salyangoz, hastane, Kartaca, Prag)
    (r"^The\s+(wind|storm)\s+takes\s+the\s+words\s+out\s+of\s+(?:his|her|their|the\s+[a-z]+['’]s)\s+mouths?,?\s+so\s+(?=the\s|he\s|she\s)", r"The \1 blows hard, and "),
    (r"^The\s+(?:sea|water|tide|river)\s+puts\s+a\s+hand\s+on\s+([^.]+?)\s+and\s+takes\s+it\s+away(?:\s+again)?(?=\.)", r"A wave washes over \1 and runs back"),
    (r"\s+with\s+everything\s+(?:it|he|she)\s+has(?:,\s+which\s+is\s+[^.]*)?(?=\.)", ""),
    (r"\band\s+hates\s+them\s+(?:both|all)(?=\.)", "and looks up at them"),
    (r",\s+although\s+(?:nobody|no\s+one)\s+is\s+(?:out\s+)?there(?:\s+any\s*more)?(?=\.)", ""),
    (r"\bThe\s+laundry\s+fills(?:\s+like\s+(?:sails|a\s+sail))?(?=\.)", "The laundry billows in the wind"),
    (r"^When\s+(he|she|the\s+[a-z]+)\s+gives\s+([^.,]*?)\s+back,?\s+it\s+is\s+(?:still\s+)?[a-z]+(?=\.)", lambda m: f"{m[1][0].upper()}{m[1][1:]} gives {m[2]} back"),
    (r"\s+and\s+forgets\s+that\s+(?:it|he|she)\s+(?:was|is|has|had)\s+[^.]*(?=\.)", ""),
    (r"^(Her|His)\s+(wrists|hands|fingers)\s+do\s+(?:all\s+)?the\s+(?:thinking|talking|counting)(?=\.)", r"\1 hands move quickly"),
    (r"^First\s+nothing,\s+then\s+(?:an?\s+[a-z]+,\s+then\s+)?(an?)\s+([^.,]+?)\s+that\s+(?=[a-z]+s\b)", lambda m: f"{m[1].capitalize()} {m[2]} "),
    (r",\s+only\s+for\s+(?:himself|herself|themselves)(?=\.)", ""),
    (r"^There\s+has\s+been\s+no\s+(?:cloud|rain)\s+(?:for|in)\s+[^,.]+,\s+and\s+(he|she)\s+looks\s+[^.]*(?=\.)", lambda m: f"{m[1].capitalize()} looks up at the cloudless sky"),
    (r",?\s+and\s+(?:his|her|their)\s+shadows?\s+(?:sits?\s+down|gets?\s+up|stands?\s+up|lies?\s+down)\s+(?:with|beside|next\s+to)\s+(?:him|her|them)(?=\.)", ""),
    (r",?\s+as\s+(?:if|though)\s+(?:it|they)\s+belong(?:ed|s)?\s+to\s+(?:somebody|someone|another)\b[^.,]*(?=[.,])", ""),          # "as if it belonged to somebody else": kişi sorusu düşüyordu
    (r"\bthinks\s+about\s+the\s+(bridge|stick|stone|wall|door|step|puddle|gap|rope)(?=\.)", r"stops in front of the \1"),
    (r"^By\s+the\s+time\s+([^.,]+?)\s+has\s+reached\s+(the\s+[a-z]+),?\s+the\s+street\s*(?:lamps|lights)\s+are\s+(?:on|lit)(?=\.)", lambda m: f"{m[1][0].upper()}{m[1][1:]} is at {m[2]} under the lit street lamps"),
    (r"^(He|She)\s+has\s+(?:moved|walked|gone|come)\s+with\s+(it|the\s+[a-z]+)\s+the\s+whole\s+way,\s+(squatting|crawling|crouching|kneeling)\b[^.]*(?=\.)", r"\1 is \3 next to \2"),
    (r"^[A-Z][a-z]+\s+(?:hours|years|days|nights)\s+are\s+in\s+(his|her)\s+(?:shoulders|back|legs|knees|arms)(?=\.)", lambda m: f"{m[1].capitalize()} shoulders sag"),
    (r",?\s+for\s+no\s+reason(?:\s+at\s+all)?,?\s+(?=an?\s|the\s)", " "),
    (r"\b(a\s+(?:[a-z]+\s+){0,3}?stream)\s+finds\s+(it|the\s+[a-z]+)(?=\.)", r"\1 pours into \2"),
    (r"^(?:Behind|Beyond|Outside)\b[^,.]*?\s(?:somebody|someone)\s+very\s+(?:new|small|young)\s+begins\s+to\s+(?:scream|cry),\s+and\s+(he|she)\b", lambda m: m[1].capitalize()),
    (r"^The\s+(plank|ice|bridge|ladder|branch|rope|board)\s+holds\s+for\s+the\s+first\b[^.]*(?=\.)", r"The \1 bends"),
    (r",\s+(?:one|two|three)\s+(?:short|long),\s+(?:and\s+)?(?:one|two|three)\s+(?:short|long)(?=[,.])", ""),
    (r"\b(ship|boat|galley|barge|raft)\s+sinks\s+by\s+an?\s+(?:hand|foot|finger)(?=[.,])", r"\1 sinks a little deeper into the water"),
    (r",?\s+(?:and|but)\s+(the\s+(?:[a-z]+['’]s\s+)?trunk)\s+gets\s+(?:to\s+it|there)\s+first(?=\.)", r", and \1 catches it"),
    (r"^Somewhere\s+between\s+[^.]*?\b(he|she)\s+has\s+lost\s+an?\s+(?:whole\s+)?(?:week|day|year|hour|night|month)(?=\.)", lambda m: f"{m[1].capitalize()} bends over the paper"),
    (r"\bwalks\s+across\s+the\s+year\s+\d+\s+and\s+leaves\s+[^.]*(?=\.)", "walks across the paper and leaves small black footprints on it"),
    (r"\s+and\s+the\s+word\s+[a-z]+\s+(?:written\s+)?(?:on|all\s+over)\s+(?:his|her)\s+face(?=\.)", " and a stern look"),
    (r",\s+(?:candle|hat|coat|boots|apron|bucket|tray|lantern)\s+and\s+all(?:,(?=\s)|(?=\.))", ""),
    (r"\b(raven|crow|parrot|magpie|starling|jackdaw|parakeet)\s+says\s+the\s+only\s+word\s+(?:it|he|she)\s+knows(?=\.)", r"\1 opens its beak wide"),
    # 229. tur (Arizona, Siçuan'da panda, hangar, Alplerde boru, oyuncak robot, piyano, Truva, manastırda kedi)
    (r"\s+and\s+changes\s+sides(?=\.)", ""),
    (r",\s+with\s+the\s+(?:good\s+|best\s+)?manners\s+of\s+[^.]*(?=\.)", ""),          # "with the good manners of somebody who has all day": kişi sorusu düşüyordu
    (r",?\s+and\s+the\s+(?:plane|car|house|truck|boat|van|tractor|robot|moon)\s+gives\s+(?:him|her)\s+a\s+look\b[^.]*(?=\.)", ""),
    (r"\bis\s+softer\s+than\s+the\s+(?:right|left|other)\s+one(?=\.)", "is half flat"),
    (r",?\s+and\s+for\s+a\s+while\s+there\s+is\s+an?\s+(?:discussion|argument|negotiation)(?=\.)", ""),
    (r",\s+and\s+(?:he|she)\s+(?:runs|looks|goes)\s+after\s+none\s+of\s+them(?=\.)", ""),
    (r"\s+is\s+longer\s+than\s+(?:his|her)\s+day\s+has\s+been(?=\.)", " is very long"),
    (r",\s+fills\s+(?:himself|herself)\s+with\s+air\b[^.,]*(?=\.)", r" and takes a deep breath"),
    (r"\s+out\s+of\s+(?:respect|politeness|principle|pity|spite)(?=\.)", ""),
    (r"\btakes\s+off\s+(his|her)\s+hat\s+to\s+it(?=\.)", r"takes off \1 hat"),
    (r"\s+and\s+lets\s+the\s+[a-z]+\s+have\s+the\s+last\s+word(?=\.)", ""),
    (r"\blights\s+open\s+like\s+the\s+eyes\s+of\s+[^.]*(?=\.)", "lights glow"),
    (r"\blets\s+out\s+all\s+the\s+air\s+(?:he|she)\s+has\s+been\s+[^.]*?\s+and\s+(?=[a-z]+s\b)", "breathes out and "),
    (r",\s+stops,\s+and\s+thinks(?=\.)", " and stops"),
    (r"\s+until\s+(?:he|she)\s+sees\s+that\s+(?:nobody|no\s+one)\s+else\s+does(?=\.)", ""),
    (r"^The\s+smile\s+leaves\s+(his|her|the\s+[a-z]+['’]s)\s+face\b[^.]*(?=\.)", lambda m: f"{m[1][0].upper()}{m[1][1:]} face turns serious"),
    (r"^By\s+(?:evening|morning|noon|nightfall)\s+it\s+looks\s+as\s+(?:if|though)\s+[^,.]*,\s+and\s+the\s+([a-z]+)\s+has\s+been\s+given\s+a\s+place\s+in\s+the\s+margin(?=\.)", r"The same \1 is painted in the margin of the page"),
    # 228. tur (Moğolistan, Gana, gökdelen, havuz, Lahor'da güvercin, fırın, Moskova'da çan, Tenoçtitlan)
    (r"^The\s+radio\s+has\s+found\s+an?\s+(?:voice|station|song|melody)\b[^,.]*(?=[,.])", "The radio is playing"),
    (r"^(Her|His)\s+(boots|shoes|feet)\s+have\s+their\s+own\s+(?:opinion|ideas?|plans?|mind)\b[^.]*(?=\.)", r"\1 \2 slip"),
    (r"\bstands\s+in\s+the\s+only\s+place\s+where\s+there\s+is\s+[^.,;]+(?=[.,;])", "stands still"),
    (r"\s+and\s+looks\s+(?:over|at|down\s+at)\s+[^.,;]+\s+that\s+(?:is|are)\s+not\s+there(?:\s+yet)?(?=\.)", ""),          # "looks over the crowd that is not there yet": olmayan kalabalık kişi saydırmıyordu
    (r"\bbegins\s+to\s+go\s+along\s+with\s+(?:it|the\s+rhythm|the\s+beat)(?=\.)", "nods in time"),
    (r"\bover\s+(?:[a-z-]+\s+)?(?:floors|stories|storeys|metres|meters|feet)\s+of\s+nothing\b", "high above the ground"),
    (r"^Steam\s+comes\s+out\s+and\s+joins\s+[^.]+(?=\.)", "Steam rises out of it"),
    (r"^The\s+water\s+has\s+not\s+been\s+touched\b[^.]*(?=\.)", "The water is perfectly smooth"),
    (r"^(?:Then\s+)?[Tt]here\s+is\s+no\s+more\s+(girl|boy|man|woman),\s+only\s+a\s+line\s+of\s+bubbles\b[^.]*(?=\.)", lambda m: f"{'She' if m[1] in ('girl', 'woman') else 'He'} swims under the water with a line of bubbles behind {'her' if m[1] in ('girl', 'woman') else 'him'}"),
    (r"^The\s+wall\s+comes,\s+and\s+(he|she)\s+is\s+already\s+going\s+the\s+other\s+way(?=\.)", lambda m: f"{m[1].capitalize()} turns at the wall of the pool"),
    (r",?\s+and\s+the\s+(?:sky|sea|road|street|forest|river)\s+has\s+nothing\s+to\s+say(?=\.)", ""),
    (r"^A\s+speck(?=\.)", "A tiny dark speck hangs far away in the sky"),
    (r"\s+and\s+(?:it|he|she)\s+does\s+not\s+want\s+to\s+talk\s+about\s+it(?=\.)", ""),
    (r",\s+next\s+to\s+the\s+other\s+heart(?=\.)", ""),
    (r"\bhas\s+lifted\s+its\s+cloth\s+in\s+the\s+night\s+and\s+is\s+looking\s+out(?=\.)", "has risen and lifts the cloth"),          # hamura göz çiziliyordu
    (r"\b(He|She)\s+says\s+good\s+(?:morning|evening|night)\s+to\s+it,\s+(?=[a-z]+s\b)", r"\1 "),
    (r"\b(pushes|presses|punches|sinks)\s+(his|her)\s+(fists?|hands?|knuckles)\s+into\s+its\s+belly,\s+and\s+it\s+sighs(?=\.)", r"\1 \2 \3 deep into it, and it sinks"),
    (r"^(Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten|Twelve|Twenty)\s+(rolls|loaves|buns|cakes|cookies|pies),\s+all\s+but\s+one\s+of\s+them\s+[a-z]+(?=\.)", r"\1 \2 lie on the baking tray"),
    (r"\s+as\s+others\s+(?:watch|look|listen|wait|read|pray|sleep)\b[^.,;]*(?=[.,;])", ""),
    (r"\bspeaks\s+anyway,\s+under\s+(?:his|her)\s+breath(?=\.)", "murmurs a prayer"),
    (r"\bmay\s+(strike|ring|begin)\s+first\b(?:,\s+because\b[^.]*)?(?=\.)", r"\1s first"),
    (r"\bhas\s+(his|her)\s+whole\s+ear\s+against\b", r"presses \1 ear against"),
    (r",?\s+as\s+(slow|careful|quiet|gent)ly\s+as\s+if\s+[^.,;]+(?=[.,;])", r" \1ly"),          # "as slowly as if it were one of his teeth"
    (r"\bhas\s+seen\s+something\s+else:\s+(?=an?\b)", "sees "),
    (r"\b(He|She)\s+has\s+jumped\s+before\s+[^.,;]+,\s+and\s+comes\s+up\b", r"\1 comes up out of the water"),
    (r"\s+and\s+(?:nobody|no\s+one)\s+(?:looks|asks|waits|reaches|cares)\s+(?:for|about)\s+it(?=\.)", ""),
    # 227. tur (Nepal'de yak, İstanbul vapuru, saatçi, çömlekçi, pasta kuryesi, Karadeniz'de çay, Viking limanı, Pompeii hamamı)
    (r"\b([Tt]he\s+[a-z]+)\s+has\s+changed\s+its\s+mind(?=[.,;])", r"\1 stands still"),
    (r"\bthe\s+(?:only|first|nearest)\s+thing\s+(?:within\s+(?:his\s+|her\s+)?reach|he\s+can\s+reach|she\s+can\s+reach|at\s+hand),\s+which\s+is\s+an?\s+([a-z]+)(?=[.,;])", r"the \1"),
    (r"\b([Tt]he\s+[a-z]+)\s+thinks\s+(?:it\s+over|about\s+it)\s+with\s+its\s+whole\s+face(?=[.,;])", r"\1 turns its head"),
    (r"\bbreathes\s+out,\s+and\s+(he|she)\s+(?:disappears|vanishes)\s+in(?:to)?\s+the\s+(?:cloud|steam)(?=\.)", lambda m: f"breathes out a cloud of white steam around {'him' if m[1] == 'he' else 'her'}"),
    (r"^(Half\s+an?\s+[a-z ]+?),\s+in\s+((?:two|three|four|five)\s+pieces)(?=\.)", r"\1 lies in \2"),
    (r"\bcloses\s+the\s+eye\s+(?:it|he|she)\s+has(?=\.)", "closes its one eye"),          # tek gözlü kedi
    (r",?\s+and\s+something\s+looks\s+(?:out|back)\s+at\s+(?:him|her)\s+that\s+is\s+only\s+([a-z]+)(?=\.)", r", and there is only \1 inside"),
    (r",?\s+longer\s+than\s+an?\s+(?:man|woman|person|boy|girl|child)\s+of\s+(?:his|her|that)\s+age\s+(?:should|can|could|ought\s+to)(?=[.,;])", " for a long time"),
    (r",?\s+sits\s+down\s+on\s+its\s+own\s+shoulders?(?=[.,;]|\s)", ", sinks down"),
    (r"\s+as\s+it\s+is,\s+(crooked|broken|wet|half-finished)(?=,)", r", still \1"),
    (r"\s+and\s+(?:his|her)\s+face,\s+in\s+that\s+order(?=\.)", ""),          # "straightens his cap and the ribbon and his face, in that order"
    (r",\s+in\s+that\s+order(?=\.)", ""),
    (r",\s+which\s+(?:is|are)\s+(?:not|no\s+longer)\s+there(?=[.,;])", ""),          # "nods at the valley, which is not there"
    (r",\s+making\s+teeth(?=\.)", " with bared teeth"),
    (r"\s+until\s+the\s+(?:whole\s+)?(?:pier|house|room|hall|street|ship|table|tent|village|building|boat)\s+(?:shakes|trembles|rings)(?=\.)", ""),
    (r",\s+and\s+(?:nobody|no\s+one)\s+has\s+[^.,;]+(?=\.)", ""),          # "Rings run across the water, and nobody has thrown anything in"
    (r",\s+because\s+that\s+is\s+what\s+(?:he|she|they)\s+(?:does|do)\b[^.;]*(?=\.)", ""),
    (r"\b(?:stands|rises|grows)\s+a\s+(?:huge\s+|great\s+|black\s+|tall\s+)?tree\s+of\s+(smoke|ash)\b", r"rises a tall column of \1"),          # Vezüv'ün dumanı: göğe ağaç çiziliyordu
    (r"\s+before\s+(?:anyone|anybody)\s+has\s+(?:given\s+an\s+order|said\s+(?:a\s+word|anything)|asked|noticed|blinked|moved)(?=[.,;]|\s+and\b)", ""),
    # 226. tur (Marakeş, Amsterdam, suşi, terzi, top sahası, gözlemevi, Asvan, İskoçya)
    (r"\s+and\s+now\s+has\s+an?\s+(?:beard|mo?ustache)(?=\.)", ""),          # köşesi çiğnenen fotoğraf: kadına sakal çiziliyordu
    (r"^The\s+ice\s+has\s+(?:taken|caught|got)\s+the\s+([a-z]+)\s+by\s+(?:one|the)\s+(foot|leg|wing|paw|tail)\b(?:\s+during\s+the\s+night)?", r"One \2 of the \1 is frozen fast in the ice"),
    (r"\s+without\s+asking\s+(?:anyone|anybody|permission)(?=[.,;])", ""),
    (r",\s+an?\s+[a-z]+\s+of\s+nothing(?=[.,;])", ""),
    (r",\s+never\s+[^.,;]+(?=,)", ""),          # "wipes the knife from the back, never from the edge, and hangs it up"
    (r"\s+and\s+a\s+(?:great|good)\s+deal\s+of\s+(?:patience|pride|courage|time|hope|dignity|history)(?=[.,;])", ""),
    (r"\s+and\s+tells\s+(?:the\s+[a-z]+|it)\s+what\s+(?:he|she)\s+thinks\s+of\s+it(?=[.,;])", ""),
    (r"\b(machine)\s+eats\s+(?:its\s+way\s+)?along\b", r"\1 stitches along"),
    (r",\s+(?:just\s+)?as\s+in\s+an?\s+[a-z]+(?:\s+[a-z]+)?(?=\.)", ""),          # "lifts her foot just before the corner, as in a car"
    (r"\bthe\s+neighbou?r['’]s\s+(cat|dog|hen|rooster|parrot)\b", r"a \1"),          # karede komşu yok; adı geçince kişi sorusu düşüyordu
    (r"\bwith\s+everything\s+(?:he|she)\s+(?:had\s+for\s+[a-z]+|has|had|owns)(?=[.,;])", "with full force"),
    (r"^The\s+(crossbar|post|goalpost)\s+says\s+[^.]*\.", r"The ball hits the \1 of the goal."),
    (r",\s+(?:very\s+)?(quietly|slowly|gently|softly),\s+so\s+as\s+not\s+to\s+(?:frighten|scare|startle|wake)\s+(?:it|them)(?:\s+away)?(?=\.)", r" \1"),
    (r",\s+so\s+as\s+not\s+to\s+(?:frighten|scare|startle)\s+(?:it|them)(?:\s+away)?(?=[.,;])", ""),
    (r"\b(writes|takes|holds|reads|picks\s+up)\s+(?:an?|the)\s+([a-z]+),\s+looks\s+at\s+the\s+([a-z]+),\s+and\s+(tears|crumples|folds|throws|burns|hides)\s+it\b", r"\1 a \2, looks at the \3, and \4 the \2"),
    # 225. tur (İzlanda, su parkı, yay, balkabağı, el gölgesi, dalgıç, İskenderiye, Grönland)
    (r"\s+with\s+the\s+(?:face|interest|patience|dignity|calm|air|look|seriousness|care|pride|expression)\s+of\s+an?\s+[a-z]+(?:\s+[a-z]+)?(?=[.,;])", ""),          # "considers the offer with the face of a banker"
    (r"\bbehaves\s+like\s+[a-z]+:\s+it\s+", ""),
    (r"\s+and\s+has\s+it\s+in\s+(?:his|her)\s+mouth(?=\.)", ""),
    (r",?\s+and\s+has\s+an\s+idea(?=\.)", ""),
    (r"\b([Tt]he\s+(?:light|sky|lamp|torch))\s+goes\s+[a-z]+,\s+then\s+[a-z]+,\s+then\s+(out|dark|black)\b", r"\1 goes \2"),
    (r"\b([Hh]is|[Hh]er)\s+hands\s+go\s+on\s+talking\b", r"\1 hands are still raised"),
    (r"\bthe\s+sea\s+(runs|pours|streams|drips|flows)\s+(?:out\s+)?(?:of|from)\b", r"sea water \1 out of"),          # "the sea runs out of it": başlıktan deniz değil deniz suyu akar
    (r"^(An?\s+(?:[a-z]+\s+)?[a-z]+)\s+is\s+the\s+last\s+to\s+(?:leave|go|come\s+out)\.", r"\1 drops out."),
    (r"\s+until\s+it\s+shows\s+(?:a|the)\s+(sky|sea|sun|moon)(?=[.,;])", r" until the \1 shines in it"),
    (r"^The\s+(roof|sail|curtain|barn|house|wall|deck|hull|tent|ceiling)\s+has\s+caught\.", r"The \1 is on fire."),
    (r"\bthe\s+contents\s+of\s+an?\s+(?=(?:flower\s+)?(?:vase|bucket|jug|pitcher)\b)", "the water from a "),
    (r",\s+not\s+to\s+[a-z]+\s+but\s+to\s+(?=[a-z])", " to "),
    (r",\s+where\s+(?:it|he|she|they)\s+(?:has|have)\s+been\s+(?:the\s+whole\s+time|all\s+along|all\s+the\s+time)(?:,\s+[a-z]+\s+[a-z]+)?(?=\.)", ""),
    (r"\b(column|tower|tree|wall|mast|pillar|chimney)\s+lies\s+down\b", r"\1 topples over"),
    (r"\bwith\s+the\s+(?:one\s+)?eye\s+(he|she)\s+has(?:\s+left)?\b", lambda m: f"with {'his' if m[1] == 'he' else 'her'} one eye"),
    # 224. tur (Venedik'te maske, çölde istasyon, makarna, kuşak, maket tren, orkide, Mainz, Tibet)
    (r"\b(sits|stands|rides|perches)\s+(there|on\s+top|up\s+there),\s+(?:the\s+)?(?:captain|king|queen|ruler|master|lord|emperor)\s+of\s+[^.,;]+", r"\1 \2"),
    (r"\b(his|her)\s+(glasses|hat|cap|slippers?|shoes?|wig|scarf)\s+leaves?\s+(?:him|her)\b", lambda m: f"{m[1]} {m[2]} {'slip' if m[2].endswith('s') else 'slips'} off"),
    (r"\b(an?|the|his|her)\s+face\s+that\s+has\s+(?:clearly\s+|obviously\s+)?been\s+(?:expecting|waiting|hoping)\b[^.,;]*", r"\1 face"),
    (r"\s+(?:exactly\s+|just\s+|right\s+)?where\s+(?:the|an?|his|her)\s+[^.,;]*?\bwould\s+(?:be|stop|stand|open|have\s+been)(?=[.,;])", ""),
    (r",\s+an?\s+[a-z]+\s+(?:nobody|no\s+one)\s+(?:will|would|can|could|has|had)\s+(?:ever\s+)?[a-z]+(?=[.,;])", ""),          # "folds it, once, twice, a book nobody will read"
    (r"\b([Ss]team|[Ff]og|[Mm]ist|[Ff]rost)\s+(?:takes|swallows|claims|eats|steals)\s+the\s+(window|glass|mirror|pane)s?\b", r"\1 covers the \2"),
    (r"\b(his|her)\s+shoulders\s+come\s+down\b", r"\1 shoulders relax"),
    (r"\s+and\s+(?:will|does)\s+not\s+(?:listen|obey|care|cooperate)(?=[.,;])", ""),
    (r",\s+[a-z]+\s+years\s+in\s+the\s+same\s+place(?=[.,;])", ""),
    (r",\s+so\s+as\s+not\s+to\s+(?:put\s+[^.,;]*\bunder\s+pressure|jinx|offend|hurry|rush|embarrass)\b[^.,;]*", ""),
    (r",?\s+where\s+no\s+[a-z]+\s+has\s+ever\s+[a-z]+(?=[.,;])", ""),          # "looks at the ceiling, where no letter has ever been"
    (r",\s+(?:two|three|four)\s+heads(?:\s+together)?(?=[,.])", ", their heads close together"),
    (r"^The\s+(path|road|trail|track)\s+(?:has|is)\s+gone\.", r"The \1 breaks off at the edge of the drop."),
    (r"^Where\s+(?:it|the\s+[a-z]+)\s+(?:was|stood|used\s+to\s+be),?\s+there\s+is\s+(?:only\s+|just\s+)?(?:air|nothing|emptiness),?\s+and\s+(\w)", lambda m: m[1].upper()),
    (r"\bcounts:\s+one\s+[^.]*(?=\.)", "counts on the fingers of one hand"),          # "On the other side he counts: one old man, one yak, one book"
    (r",?\s+and\s+the\s+(?:wind|rain|cold|snow|night)\s+has\s+to\s+(?:go|wait|find|look)\b[^.,;]*", ""),
    (r"\s+where\s+(?:he|she)\s+(?:once\s+)?(?:sat|learned|learnt|worked|lived|grew\s+up|studied|was\s+born|used\s+to\s+[a-z]+)\b[^.,;]*(?=[.,;])", ""),          # "the school where he sat in the third row"
    (r",\s+(folded|wrapped|packed|rolled)\s+the\s+way\s+it\s+came(?=[.,;])", r", neatly \1"),
    # 223. tur (Halep'te sabun, berber, fener, Japon kalesi, Copan)
    (r"\b(tower|pile|stack|wall|mast|ladder|lamp|tree)\s+(?:bows|nods|curtsies)(?:\s+(?:politely|slowly|gently|deeply))?(?:\s+to\s+(?:the\s+(?:two|three)\s+of\s+them|him|her|them))?(?=\s+and\b|[.,;])", r"\1 tips over"),
    (r"\bworks\s+the\s+brush\s+until\s+(his|her)\s+face\s+(?:disappears|vanishes|is\s+gone)\b", r"brushes white foam over \1 cheeks and chin"),
    (r"^Only\s+(?:(?:his|her)\s+)?(?:two\s+)?eyes\s+are\s+left\b[^.]*\.", "The eyes laugh above the white foam."),
    (r"\b(?:an?|the)\s+(?:younger|different|older|stranger|cleaner|smoother)\s+man\s+looks\s+back\s+at\s+him(?:\s+for\s+a\s+(?:second|moment))?", "his own clean-shaven face looks back from the mirror"),
    (r"\bhas\s+an\s+opinion\s+but\s+keeps\s+it\s+to\s+(?:him|her|it)self\b", "watches in silence"),
    (r",?\s+and\s+(?:his|her|its|the)\s+[a-z]+\s+makes\s+(?:the|a)\s+(?:[a-z]+\s+)?(?:sound|noise)\s+(?:of|like)\s+[^.,;]+(?=[.;])", ""),
    (r",\s+where\s+[^.,;]*\bshould\s+(?:be|have\s+been)(?=[.;])", ""),          # "Her own name is on it, where a king's should be"
    (r"\bcomes\s+out\s+(?:of\s+[^,.;]*?\s+)?with\s+an?\s+(white|brown|milk|milky|foamy|foam|chocolate)\s+(?:beard|mo?ustache)\b", r"lifts a face with \1 foam around the lips"),          # beş yaşındaki çocuğa sakal çiziliyordu
    # 222. tur (Jaisalmer, Ani, piyano, Strasbourg, Benin)
    (r"^One\s+moment\s+(the\s+[a-z]+)\s+(?:is|was)\s+[^,.]+,\s+the\s+next\s+(?:moment\s+)?it\s+is\b", lambda m: f"{m[1][0].upper()}{m[1][1:]} is"),
    (r",\s+(one|two|three)\s+(tooth|teeth)\s+in\s+the\s+whole\s+(?:laugh|smile|grin)\b", r", showing only \1 \2"),
    (r"\b(fallen|broken|carved|ancient)\s+capital\b(?!\s+(?:of|letter|city))", r"\1 stone column top"),
    (r"\b(?:an?)\s+door\s+the\s+size\s+of\s+an?\s+(?:tray|plate|book|window|table|pillow|suitcase|hatch)\b", "a small trapdoor"),
    (r"\bnext\s+to\s+its\s+neighbou?rs?\b", "next to the other ones"),
    (r"^The\s+(gull|seagull|crow|magpie|raven|parrot|pigeon|goose|duck|stork|pelican)\s+(?:has|has\s+got)\s+(his|her|the)\s+(sandwich|bread|fish|hat|cap|glove|letter|key|ring|biscuit|cookie|sausage)\.", r"The \1 holds \2 \3 in its beak."),
    (r"\b(?:by\s+)?an?\s+hair(?:['’]s\s+breadth)?\s+(to\s+the\s+(?:left|right)|higher|lower|closer|further|farther|up|down)\b", r"slightly \1"),
    (r":\s+the\s+(?:clay|fire|sea|wind|wood|stone|metal|bread|dough|river|clock)\s+(?:decides|knows|says\s+when)(?=\.)", ""),
    (r"\b(a\s+(?:fallen|missing|lost|broken|tiny))\s+([b-hj-z]|e)\b(?=\s+(?:among|in|on|under|from|between)\b)", r"\1 lead letter"),
    (r"\b(reads\s+the\s+(?:[a-z]+\s+)?[a-z]+)\s+aloud\s+without\s+(?:a\s+)?(?:voice|sound)\b", r"\1 with moving lips"),
    (r",\s+and\s+a\s+(black|red|white|blue|green|dirty|sooty|floury|dusty|wet)\s+nose\s+bows\b", r", and bows his \1 nose"),
    # 221. tur (dükkân ve dam filmleri): deyim ve karede olmayan ses
    (r"^For\s+(?:a|one)\s+(?:heartbeat|moment|second|breath)\s+(he|she)\s+belongs\s+to\s+(?:no|nobody|nothing)\b[^.]*\.", lambda m: f"{m[1].capitalize()} is in the air in mid-leap."),
    (r"\bfinds\s+(?:its|their)\s+neighbou?rs?\b(?:\s+again)?", "falls into place"),          # "Page after page finds its neighbor again": komşu sözü kişi sayımını da susturuyordu
    (r"\b(?:somebody|someone)['’]s\s+(?=(?:[a-z]+\s+)?(?:marks|handwriting|notes?|initials|writing|scribbles|signature|fingerprints?)\b)", "faded "),
    (r",\s+the\s+(?:smell|taste|sound)\s+of\s+(?:it|them)(?=\.)", ""),
    (r"\bforgets\s+to\s+close\s+(his|her)\s+mouth\b", r"lets \1 mouth hang open"),
    (r",\s+and\s+(?:somewhere(?:\s+(?:upstairs|outside|below|above|far\s+away|down\s+the\s+(?:street|hall)|in\s+the\s+(?:dark|distance|house|city)))?|upstairs|outside|far\s+away|in\s+the\s+distance|next\s+door|down\s+the\s+street)\s+an?\s+(?:[a-z]+\s+)?"
     r"(?:window|door|dog|bell|phone|telephone|clock|siren|train|horn|rooster|owl|wolf|ship|shutter|car|radio|baby)\s+(?:slams|bangs|barks|rings|howls|whistles|honks|tolls|crows|calls|hoots|sounds|chimes|wails|plays|cries)(?=[.;])", ""),
    # 220. tur: "swings the axe, and the ice only laughs" buza ağız, "something like snow stays behind" (kâğıt kalıbı) kar, "A long scar." (yaş kâğıtta) yüze yara, "turns purple" mor deri çiziyordu
    (r",\s+(?:and|but)\s+the\s+(?:ice|stone|rock|wall|mountain|sea|wind|lock|door|log|wood|metal|rope|river|knot|machine|engine)\s+(?:only\s+|just\s+)?(?:laughs|smiles|grins|mocks\s+(?:him|her|them))(?=[.;])", ""),
    (r"\bsomething\s+(?:like|white\s+as)\s+snow\b", "a thin white layer"),
    (r"^A\s+((?:long|deep|ugly|thin|jagged)\s+)(?:scar|wound|gash)\.", r"It leaves a \1tear."),
    (r"\b(turns|goes|flushes)\s+(?:purple|crimson|scarlet|beet\s+red|beetroot)(?=\s*[.,;]|\s+(?:with|and|in\s+the\s+face)\b)(?:\s+in\s+the\s+face)?", r"frowns, red in the face"),
    # "turns down the flame until only her eyes can be seen" (sisli ormandaki korucu, 219. tur): yalnız iki göz görünen kare simsiyah çıkıyor, yüz tutmuyordu
    (r",?\s+(?:until|so\s+(?:low\s+)?that)\s+only\s+(his|her)\s+eyes\s+(?:can\s+be\s+seen|are\s+(?:visible|left)|show|shine|glow|gleam)\b", r", the light dim on \1 face"),
    # "finds the old coat of his grandfather on its hanger" (çatı katındaki çocuk, 219. tur): dede karede yoktur, paltosu vardır
    (r"\b([Tt])he\s+((?:(?:old|worn|torn|faded|dusty|heavy|small|little|big)\s+){0,2}(?:coat|overcoat|jacket|hat|cap|shirt|dress|scarf|apron|sweater|uniform|boots|shoes|gloves|glasses|watch|pocket\s+watch|ring|medal|violin|accordion|chair|tools|toolbox))\s+of\s+(his|her)\s+"
     r"((?:late\s+|dead\s+)?(?:grand(?:father|mother|pa|ma)|father|mother|husband|wife|brother|sister|uncle|aunt|son|daughter))\b(?!['’])", lambda m: f"{m[3].capitalize() if m[1] == 'T' else m[3]} {m[4]}'s {m[2]}"),
    # "A streetlight slides across her face and is gone" (gece otobüsü, 212. tur): direk otobüsün içine çiziliyordu; kayan ışıktır
    (r"\b(?:A|The)\s+(streetlight|street\s+lamp|headlight|lighthouse)\s+(slides|sweeps|passes|glides|flashes|flickers|moves)\s+(across|over)\s+((?:his|her|their|the)\s+(?:[\w-]+\s+)?[\w-]+)(?:\s+and\s+(?:is|are)\s+gone)?(?=[,.;])", r"The light of a \1 outside \2 \3 \4"),
    # "The child marches through first with her claws raised" (kaplan davulu, 212. tur): çocuğa pençe çiziliyordu
    (r"\b([Tt]he\s+(?:little\s+|small\s+)?(?:child|girl|boy|kid|man|woman|toddler)\b[^.;]*?\bwith\s+(?:his|her))\s+claws\s+(?:raised|up|out)\b", r"\1 hands raised like claws"),
    # "The sailor begins to laugh, then she does too" (eczacı, 213. tur): kadının ne yaptığı karede görünmüyordu
    (r"\b((?:begins|starts)\s+to\s+(laugh|smile|cry|sing|dance|clap|run)\b[^.;]*?,\s+(?:and\s+)?then\s+(?:she|he|the\s+[a-z]+))\s+does,?\s+too\b", r"\1 \2s too"),
    # "the miller's clogs climb the ladder" (yel değirmeni, 216. tur): merdivenden sahipsiz iki takunya çıkmasın
    (r"\b([Tt]he\s+(?:old\s+|young\s+|little\s+)?[a-z]+)['’]s\s+(?:heavy\s+|wooden\s+)?(?:clogs|boots|shoes|slippers|footsteps|steps)\s+(climb|descend|march|cross|come|go|run|walk|approach|stomp)(?=\s+(?:up|down|across|along|through|toward|towards|into|out|over|closer|past|the|from)\b)",
     lambda m: f"{m[1]} {m[2]}{'es' if re.search(r'(?:ch|ss|go)$', m[2]) else 's'}"),
    (r"\bThe\s+neck\s+(snaps|cracks|breaks)(?=[^.]*\b(?:glass|vase|bottle)\b)", r"The thin glass neck \1"),          # "The neck snaps, and the glass bursts on the table" (cam ustası, 216. tur)
    # "In the window the pink light goes out, and the morning finds her asleep" (dövmeci, 218. tur): kare iki ayrı vakti birden çizemez
    (r",\s+(?:and\s+)?(?:the\s+)?(?:morning|dawn|sunrise|daylight|first\s+light)\s+finds\s+(?:him|her|them)\s+(?:still\s+)?(?:asleep|sleeping)\b[^.;]*", ""),
    # "holds the other out to nobody, and waltzes" (radyo tamircisi, 218. tur): karşısına bir eş çiziliyordu
    (r"\b(holds|stretches|reaches|extends|offers|talks|speaks|sings|whispers|bows)((?:\s+(?:the|his|her|one|an?)\s+(?:[a-z]+\s+){0,2}?[a-z]+)?(?:\s+out)?)\s+to\s+(?:nobody|no\s+one)\b(?!\s+(?:in|but|else)\b)", r"\1\2 into the empty air"),
    # "a cold tongue of water licks over her boots" (ters şemsiyedeki kız, 218. tur)
    (r"\b([Aa])\s+(?:(cold|warm|dark|thin|brown)\s+)?tongue\s+of\s+(water|foam|surf)\s+(?:licks|laps)\b", lambda m: f"{m[1]} {m[2] + ' ' if m[2] else ''}splash of {m[3]} washes"),
    # "He touches a wire with the tip of the iron" (radyo tamircisi, 218. tur): ütü değil havyadır
    (r"\b([Tt]he|[Hh]is|[Hh]er|[Aa]n|[Aa])\s+(?:hot\s+)?iron\b(?=[^.]*\b(?:smoke|solder|wires?|circuit|tin)\b)(?<=\btip\sof\sthe\siron)", lambda m: f"{m[1]} soldering iron"),
    (r"\bthe\s+face\s+of\s+(the|a|an)\s+((?:[a-z]+\s+){0,2}wave)\b", r"the steep front of \1 \2"),          # "leaps to her feet on the face of the wave" (sörfçü kız, 215. tur)
    (r"\b([Tt])he\s+(rails|wires|cables|tracks)\s+(?:(?:begin|start)\s+to\s+)?(?:sing|hum)\b", r"\1he \2 tremble"),
    # "A child's mitten waves from the last carriage" (istasyon, 215. tur): eldiven havada tek başına çizilmesin
    (r"\b(An?|The|a|the)\s+((?:little\s+|small\s+|old\s+|young\s+)?(?:child|boy|girl|man|woman|passenger))['’]s\s+(mitten|glove|handkerchief|scarf|cap|hat|hand)\s+waves\s+(?=(?:from|out\s+of|at|behind|above|goodbye)\b)", lambda m: f"{m[1]} {m[2]} waves {'a' if m[3] != 'hand' else 'one'} {m[3]} "),
    (r"\b(?:a|one|half\s+a|two)\s+body['’]?s?\s+lengths?\b", "a short way"),          # "she drops a body's length before the rope snaps tight" (kaya tırmanışı, 214. tur)
    # "He lifts the razor to his own cheek ... A bead of foam slides down" (berber, 212. tur): köpüksüz kuru yanak çiziliyordu
    (r"\b(the\s+(?:straight\s+)?razor\s+to\s+his\s+(?:own\s+)?(?:cheek|chin|jaw|throat))\b(?=[,.;])(?![^.]*\bfoam\b)", r"\1 covered in white shaving foam"),
    (r"\b(shaves\s+(?![^.;]*\bfoam\b)(?:a|one|another)\s+(?:[a-z]+\s+)?(?:line|stripe|path|strip)\b[^.,;]*)(?=[.;])", r"\1 through the white shaving foam on his face"),
    (r"\b([Tt])he\s+(?:steam\s+)?pressure\s+needle\b", r"\1he needle of the pressure gauge"),          # "The pressure needle trembles" (buhar atölyesi, 210. tur): dikiş iğnesi değil göstergenin ibresi
    (r"^(?:Before|Until)\s+(?:(?:he|she|it|they)|(?:the|his|her)\s+(?:[\w-]+\s+){1,2}?)\s*(?:can|could)\s+[^,.;]{2,60},\s+", ""),          # "Before she can scream, his hand closes around her wrist"
    (r"(,?)\s+and\s+instead\s+of\s+[a-z]+ing\b[^,.;]{0,40}?,?\s+(?=(?:he|she|they|it)\s+[a-z]+s?\b)", r"\1 and "),          # "with trembling fingers, and instead of shouting she presses a warm flatbread into the boy's hands" (baharat çarşısı, 264. tur): asıl iş de siliniyordu
    (r",?\s+instead\s+of\s+[a-z]+ing\b(?![^,.;]*\b(?:he|she|they)\s+[a-z]+s\b)[^,.;]{0,60}(?=[,.;])", ""),          # "hands the man a lamp instead of calling the guards" (Timbuktu kütüphanesi, 2 Ocak): çağrılmayan muhafız çizilir
    (r",\s+not\s+(?:(?:at|to|on|in|for|from|towards?|with)\s+)?(?:the|his|her|their|an?)\s+[a-z]+(?:\s+[a-z]+)?(?=[.;])", ""),          # "the crooked wing faces him, not the guests" (şekerci, 2 Ocak): bakmadığı konuklar çizilir
    (r"^Instead\s+of\s+[^,.;]{2,60},\s+", ""), (r"^Instead,?\s+(?=(?:he|she|it|they|the|a|an|his|her)\b)", ""),          # "Instead of shouting, he slides a roll across the counter"
    (r",?\s+(?:and|but|yet)\s+(?:still\s+)?(?:(?:he|she|it)\s+)?(?:doesn['’]t|does\s+not|cannot|can['’]t)\s+(?:quite\s+)?(?:understand|know|believe|remember|recogni[sz]e|reali[sz]e)\b[^,.;]*(?=[,.;])", ""),
    (r",?\s+because\s+(?:his|her|their)\s+(?:late\s+|dead\s+|old\s+)?[\w-]+\s+(?:used\s+to|once|always|never|had|loved|told|taught)\b[^.;]*(?=[.;])", ""),          # "because her husband used to stand exactly like that"
    (r",?\s+(?:before|until)\s+(?:(?:he|she|it|they|anyone)|(?:the|his|her)\s+(?:[\w-]+\s+){1,2}?)\s*(?:can|could)\s+(?:even\s+)?(?:ask|say|speak|scream|shout|answer|react|move|protest|stop|thank|object|reply|blink)\b[^,.;]*(?=[,.;])", ""),
    (r",?\s+before\s+(?:he|she|it|they)\s+(?:can|could)\s+[a-z]+\b[^,.;]*(?=[,.;])", ""),          # "his eyes fill before he can turn away from the window" (keman ustası)
    (r",?\s+(?:just\s+ahead,?\s+)?(?:exactly\s+|right\s+|just\s+)?where\s+[^,.;]{2,50}\bwould\s+have\b[^,.;]*(?=[,.;])", ""),          # "comes down exactly where the bus would have been"
    (r"\b(?:searches|gropes|feels|fumbles|reaches)\s+for\s+((?:the|his|her|its|an?)\s+(?:[\w-]+\s+){0,3}?[\w-]+)\s+and\s+(finds|grabs|clings\s+to|catches|grips|closes\s+around|holds)\s+(?:it|him|them)\b", r"\2 \1"),          # "His hand searches for the white fur and clings to it"
    (r"^(?i:(?:the\s+)?(?:leaves|snow|rain|blossoms?|flowers|seasons?)\s+(?:falls?|melts?|blooms?|changes?|turns?)(?:,\s+(?:and\s+|then\s+)?|\s+and\s+))+(?=(?:the|his|her)\s+[\w-]+\s+[a-z]+s\b)", "@mevsim"),
    (r"\b(?:[Nn]ow\s+)?(?:it\s+is|it['’]s)\s+(the\s+(?:[\w-]+\s+)?[\w-]+)\s+who\s+(?=cannot|can['’]t|[a-z]+s\b)", r"now \1 "),          # "Now it is the clown who cannot stop laughing"
    # "The villagers have closed their shutters. Only the girl stands on the road" (golem, 2 Ocak): kapatanlar içeridedir, yol boştur
    (r"^(?i:(?:all\s+)?(?:the|his|her)\s+)?(?i:villagers|neighbou?rs|townspeople|townsfolk|people|shopkeepers|families|everyone|everybody)\s+(?:have|has|had)\s+(?:already\s+|long\s+since\s+)?(closed|shut|locked|barred|bolted|drawn)\s+(?:their|the|all\s+the|every)\s+(shutters?|doors?|windows?|curtains?)\b",
     lambda m: f"All the {m[2] if m[2].endswith('s') else m[2] + 's'} are {m[1].lower()}"),
    (r"\b(talk|speak|chat|mumbl|mutter|whisper)(s|es|ing)\s+to\s+(?:nobody|no\s+one)(?:\s+in\s+particular)?\b", r"\1\2 to the air"),
    (r"\b(?:cannot|can['’]t)\s+(?:help|stop)\s+(?:but\s+)?(\w+ing)\b", r"is \1"),
    (r"\b(?:does\s+not|doesn['’]t)\s+dare\s+(?:to\s+)?look\s+(?:down|up|back|away|around)\b", "stares straight ahead"),
    (r"\b(?:do\s+not|don['’]t)\s+dare\s+(?:to\s+)?look\s+(?:down|up|back|away|around)\b", "stare straight ahead"),
    (r"\b(?:does\s+not|doesn['’]t)\s+dare\s+(?:to\s+)?(?:breathe|move|speak|stir)\b", "stays completely still"),
    # "the strap has the same buckle he once sewed on for his own daughter" (ayakkabıcı, 2 Ocak): eskiden olan karede değildir, kızı sahnede sanılıyordu
    (r"\b(?!(?:as|and|but|when|because|if|then|like|than|so|or|while|though)\b)([a-z]+)\s+(?:(?:that|which|where)\s+)?(?:he|she|they)\s+(?:had\s+)?once\s+(?!more\b|again\b|[a-z]+s\b)[a-z]+\b[^.,;!?]*", r"\1"),
    (r"\bpretends?\s+to\s+(?:be\s+(?:fast\s+)?asleep|sleep)\b", "@kapali"),
    # "holds out his arms to an invisible partner" (radyo tamircisi, 204. tur): eş ya çiziliyor ya da ikinci kişi sanılıp kişi sorusu düşüyordu
    (r"\b(dances|dancing|waltzes|waltzing|sways|swaying|spins|spinning|twirls|twirling)\s+with\s+(?:an?|his|her|the)\s+(?:invisible|imaginary|unseen)\s+(?:\w+\s+)?partner\b", r"\1 all alone"),
    (r"\b(?:to|around|for|towards?|with)\s+(?:an?|his|her|the)\s+(?:invisible|imaginary|unseen)\s+(?:\w+\s+)?partner\b", "in a waltz pose, dancing all alone"),
    (r"\b(?:to|for|before|at|towards?)\s+(?:an?|his|her|the)\s+(?:invisible|imaginary|unseen|absent)\s+(?:audience|crowd|friends?|guests?|listeners?|person|king|queen)\b", "all alone"),
    (r"^(?:Nobody|No\s+one|None)\b[^,.;]*,\s+except\s+(?:for\s+)?((?:the|his|her)\s+[^,.;]{2,40}?),\s+who\s+(is\s+\w+ing\b|\w+s\b)", r"\1 \2"),          # "Nobody on the bench dares to breathe, except the little sister, who is chewing a mango"
    (r"^(He|She)\s+wants\s+to\s+(?:warn|stop|tell|ask|thank|comfort)\s+(him|her|them|the\s+[\w-]+)\b,?\s+(?:but|yet)\b[^.;]*(?=[.;])", r"\1 looks at \2 with parted lips")))
_KIMSE = re.compile(r"(?:Nobody|No\s+one)\s+(laughs|smiles|claps|cheers|moves|speaks|sings|dances|cries|eats|drinks|bows|nods|kneels|stands|waves|jumps|runs)[.!]")
# Çizilecek bir şey söylemeyen cümle, sahnede başka olay varsa çıkar
_CIZILMEZ = re.compile(
    # "Three seconds.", "Day four hundred.", "Shhh, shhh." (basketbolcu, istasyon robotu, çöpçü, 2 Ocak): süre, gün ve ses sözü çizilmez, kareye yazı diye geçebilir
    r"(?:(?:Only|Just|Exactly|About|Almost|Another)\s+)?(?:[Oo]ne|[Tt]wo|[Tt]hree|[Ff]our|[Ff]ive|[Ss]ix|[Ss]even|[Ee]ight|[Nn]ine|[Tt]en|[Tt]welve|[Ff]ifteen|[Tt]wenty|[Tt]hirty|[Ff]orty|[Ff]ifty|[Ss]ixty|[Aa]\s+hundred|[Aa]n?|\d+)\s+(?:more\s+)?"
    r"(?:seconds?|minutes?|hours?|days?|nights?|weeks?|months?|years?)(?:\s+(?:left|to\s+go|later|remain|pass))?[.!]|(?:Day|Night|Year|Week|Hour|Month)\s+(?:\d+|(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|a|hundred|thousand|and|[\s-])+)[.!]|"
    r"(?:Sh+|Tick|Tock|Boom|Bang|Click|Clack|Crack|Whoosh|Thud|Ding|Dong|Tap|Knock|Snap|Pop|Thump|Ssh+|Psst|Swish|Hiss|Clang|Drip|Plop|Beep)(?:,?\s+(?:sh+|tick|tock|boom|bang|click|clack|crack|whoosh|thud|ding|dong|tap|knock|snap|pop|thump|ssh+|psst|swish|hiss|clang|drip|plop|beep)){0,4}[.!]|"
    r"[A-Z][a-z]+!|"          # "Pull! The hooves slip" (fırtınadaki kayık, 2 Ocak): haykırış çizilmez, harf olarak karaya yazılabilir
    r"(?:For\s+(?:a|one|several)\s+(?:[\w-]+\s+)?(?:moments?|seconds?|minutes?|while),?\s+|At\s+first,?\s+|Still,?\s+|Then,?\s+)?[Nn]othing\s+(?:happens|changes)(?:\s+(?:at\s+all|at\s+first|for\s+[^,.;]+))?[.!]|"
    r"(?:It|He|She|They)\s+(?:never\s+(?:was|were|did|is)|(?:isn['’]t|is\s+not|was\s+not|wasn['’]t)\s+for\s+sale)[.!]|"
    r"(?:He|She|They|It)\s+could\s+(?:simply|just|easily|still|now)\s+[^.!?]+[.!]|"
    r"(?:He|She|They)\s+(?:doesn['’]t|does\s+not|don['’]t|do\s+not)\s+(?:want|need|like|know|understand|care|believe|remember|mind|realize|realise)\b(?![^.!?]*\b(?:but|and|so|until|instead|as|while|when)\b)[^.!?]*[.!]|"
    # "Behind the water tank somebody chews" (robot bahçıvan ve domates hırsızı, 2 Ocak): yalnız duyulan kişi sonraki sahnede görünür
    r"(?:(?:Somewhere|Behind|Inside|Under|Beneath|Beyond|From|Above|Below|Outside|Upstairs|Downstairs|Next\s+door)\b[^.!?,]{0,40},?\s+)?(?:somebody|someone|something)\s+(?:is\s+)?(?:chew|cough|laugh|breath|whisper|humm?|sneez|sob|snor|whistl|giggl|groan|sigh|sniff|"
    r"yawn|scream|shout|cr[yi]|knock|scratch)(?:e?s|ing)(?:\s+(?:softly|loudly|quietly|again|twice|back|in\s+the\s+dark))?[.!]|"
    r"(?:Nobody|No\s+one)\s+can\s+(?:see|hear|tell|say|find|believe|remember|explain)\s+[^.!?,]+[.!]|"          # "Nobody can see the end of his own oar" (sisteki gemi, 2 Ocak)
    # "His foot finds the platform. The tent explodes" (ip cambazı, 2 Ocak): alkıştır, çadır patlatılıyordu
    r"The\s+(?:whole\s+|entire\s+)?(?:tent|hall|stadium|arena|audience|room|theat(?:er|re)|auditorium|stands|pub|classroom|court|square)\s+(?:explodes|erupts|goes\s+(?:wild|mad|crazy|insane))[.!]|"
    r"(?:Nobody|No\s+one)\s+(?:has|had)\s+ever\s+[^.!?]+[.!]|"          # "Nobody has ever seen her smile": model gülüşü çizer
    r"(?:Its|His|Her)\s+(?:stare|look|silence|face|eyes?)\s+says?\s+(?:everything|it\s+all|enough)[.!]")


_OYMA_MALZEME = "wooden|clay|glass|paper|tin|brass|bronze|stone|marble|ivory|porcelain|ceramic|plastic|felt|cloth|knitted|stuffed|toy|origami|carved"


def gerceklesmeyen(metin: str) -> str:
    """"Before she can scream, his hand closes around her wrist", "He could simply climb out. Instead he wades back" (fener boyacısı, kürekçi köle, 2 Ocak): olmayan iş kareden çıkar, olan iş kalır."""
    from otonom_kareler import KAMERA
    from otonom_kim import _filmi, _olay_mi, tam_adi

    sahneler, yanlar, ortak = _filmi(metin)
    resimli = re.search(r"\b(?:murals?|frescoe?s?|wall\s+paintings?)\b", " ".join(sahneler[0][:4]), re.I)
    makineli = re.search(r"\b(?:locomotive|boiler|steam\s+engine|engine\s+room|cockpit|submarine|furnace)\b", metin, re.I) and not re.search(r"\b(?:compass|sew\w*|stitch\w*|thread|embroider\w*|knit\w*|syringe|gramophone|record\s+player|gauge)\b", metin, re.I)
    denizde = re.search(r"\bfish(?:ing|erman|erwoman|es)?\b|\btrawler\b", metin, re.I)
    butun = " ".join(x for c in sahneler for x in c)
    # "The red bow slides onto the sand" (fırtınadaki kayık, 2 Ocak): kurdele ya da yay değil, teknenin burnudur
    tekne = (re.search(r"\b(boat|ship|canoe|ferry|yacht|trawler|kayak|barge|galley|sailboat|rowboat|schooner|longship)\b", butun, re.I) or [""])[0].lower() if not re.search(
        r"\b(?:violin|viola|cello|fiddle|kemen[cç]e|rebab|archer\w*|arrows?|quiver|ribbons?|strings?|present|gift|hunter|hair\s+bow|bow\s+tie|bows?\s+(?:and|of)\s+(?:arrows?|silk|satin))\b", butun, re.I) else ""
    # "Draws a bird on the white cloth around his own arm ... the bird waves" (Çanakkale, 2 Ocak): kolundaki resmin yerine havada canlı bir kuş çiziliyordu
    cizilen = {m[2].lower(): "painted" if m[1].startswith("paint") else "embroidered" if m[1].startswith("embr") else "carved" if m[1].startswith("carv") else "drawn" for m in re.finditer(
        r"\b(draws|paints|sketches|scratches|embroiders|carves)\s+an?\s+(?:[a-z]+\s+){0,2}?(bird|fish|cat|dog|horse|butterfly|dragon|lion|wolf|whale|fox|rabbit|owl|star|sun|flower)\b", butun)}
    cizilen = {a: y for a, y in cizilen.items() if not any(re.search(rf"\b{a}s?\b", t, re.I) for t in (sahneler[0][0], *yanlar.values())) and not re.search(
        rf"\b(?:an?|another|two|three|real|live|living)\s+(?:[a-z]+\s+){{0,2}}?{a}s?\b", re.sub(rf"\b(?:draws|paints|sketches|scratches|embroiders|carves)\s+an?\s+(?:[a-z]+\s+){{0,2}}?{a}\b", "", butun), re.I)}
    # "his fingers find a small wooden fish woven into the mesh ... the little fish dangling at its center" (ağ onaran balıkçı, 244. tur): sonraki sahnede canlı balık çiziliyordu
    for m in re.finditer(rf"\ban?\s+(?:(?:small|little|tiny|old|worn|round)\s+)*({_OYMA_MALZEME})\s+(fish|bird|cat|dog|horse|butterfly|dragon|lion|wolf|whale|fox|rabbit|owl|elephant|bear|duck|swan|turtle|camel|deer|frog|mouse|lamb)\b(?!\s+(?:bowl|tank|cage|cart|house|head|feeder)\b)", butun):
        if m[2] not in cizilen and not any(re.search(rf"\b{m[2]}s?\b", t, re.I) for t in (sahneler[0][0], *yanlar.values(), *re.findall(r"Key object:[^.]*", butun))) and not re.search(
                rf"\b(?:an?|another|two|three|real|live|living)\s+(?:[a-z]+\s+){{0,2}}?{m[2]}s?\b", re.sub(rf"\b(?:an?|another|two|three)\s+(?:[a-z]+\s+){{0,3}}?(?:{_OYMA_MALZEME})\s+{m[2]}s?\b", "", butun), re.I):
            cizilen[m[2]] = m[1]
    silahli = re.search(r"\b(gun|rifle|shotgun|musket|pistol|revolver)\b", butun, re.I) if not re.search(r"\b(?:an?|wooden|oak|iron|empty|wine|water|rain|powder|old|heavy|two|three)\s+(?:[\w-]+\s+)?barrels?\b|\bbarrels\b", butun, re.I) else None
    herkes = [(re.sub(r"^(?:the|an?|his|her)\s+", "", a) if a else tam_adi(t), _yan_cinsi(t) or ("" if a else kahramanin_cinsi(sahneler, yanlar, ortak))) for a, t in (("", sahneler[0][0]), *yanlar.items())]
    haritali = re.search(r"Key object:\s+the\s+(?:[\w-]+\s+)?(map|chart|globe|atlas)\b", butun, re.I)
    for c in sahneler:
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]:
            if tekne:
                c[n] = re.sub(r"\b([Tt]he\s+(?:(?:red|blue|green|white|black|yellow|brown|grey|gray|wooden|iron|old|broken|sharp|high|tall|heavy)\s+)?bow)\b(?!\s+(?:of|tie|wave)\b|['’-])", rf"\1 of the {tekne}", c[n])
            for a, y in cizilen.items():
                c[n] = re.sub(rf"\b([Tt]he)\s+(?=(?:(?:little|small|tiny)\s+)?{a}\b(?!['’-]|\s+(?:carved|drawn|painted|sewn|embroidered|sketched|scratched)\b))", rf"\1 {y} ", c[n])
            if re.search(r"\bpaw\s*prints?\b", butun, re.I):          # "He turns the first paw into an island" (haritacı ile kedisi, 2 Ocak): patinin kendisi değil izidir
                c[n] = re.sub(r"\b(the\s+(?:first|second|third|fourth|last|other|next)\s+paw)\b(?!\s*print|['’-])", r"\1 print", c[n], flags=re.I)
            if haritali and re.search(r"\b(?:ink|paw\s*prints?|brush|pen|stains?|paints?|draws)\b", c[n], re.I):          # "four paw prints in the middle of the ocean"
                c[n] = re.sub(r"\b(the\s+(?:middle|corner|edge|heart|centre|center)\s+of\s+the)\s+(ocean|sea|desert|mountains|island)\b(?!\s+on\b)", rf"\1 painted \2 on the {haritali[1].lower()}", c[n], flags=re.I)
            if silahli:          # "He lowers the barrel" (kurt ile çoban, 2 Ocak): fıçı değil, tüfeğin namlusudur
                c[n] = re.sub(r"\b(the|his|her)\s+barrel\b(?!\s+of\b|['’-])", rf"\1 {silahli[1].lower()}", c[n], flags=re.I)
            # "Something red and round is held out to him" (istasyon robotu, 2 Ocak): uzatan, iki kişilik filmin ötekisidir
            if len(herkes) == 2 and (m := re.search(r"(?P<once>^|,\s+(?:and\s+)?)(?P<ne>(?:something|an?)\s+[^,.;]{2,50}?)\s+is\s+(?:being\s+)?(?P<is>held\s+out|offered|handed)\s+to\s+(?P<kime>him|her)\b", c[n], re.I)):
                veren = [h for h in herkes if h[1] != ("E" if m["kime"].lower() == "him" else "D")]
                if len(veren) == 1:
                    isi = {"o": "offers", "ha": "hands"}.get(m["is"].lower()[:1 if m["is"].lower().startswith("o") else 2], "holds")
                    c[n] = f"{c[n][:m.start()]}{m['once'] or ''}{'the' if m['once'] else 'The'} {veren[0][0]} {isi} {m['ne'][0].lower()}{m['ne'][1:]} {'out ' if isi == 'holds' else ''}to {m['kime']}{c[n][m.end():]}"
            # "Nobody laughs. Then he does." (demirci ile kabile reisi, 2 Ocak): ilk cümle düşünce "Then he does" neyi yaptığını söylemiyordu
            if n and (ilk := _KIMSE.fullmatch(c[n - 1])) and (m := re.match(r"((?:But\s+)?[Tt]hen\s+(?:he|she|it|they|(?:the|his|her)\s+(?:[\w-]+\s+){1,2}?))\s*\b(does|do)(?=[.!,])", c[n])):
                c[n] = f"{m[1].rstrip()} {ilk[1] if m[2] == 'does' else re.sub(r'(?<=sh|ch)es$|(?<!s)s$', '', ilk[1])}{c[n][m.end():]}"
            # "The beam wanders over a whale, a boat, a girl at the bow" (metro tünelindeki ressam, 2 Ocak): ışığın gezdiği, duvardaki resmin balinasıdır
            # "The needle climbs. A hiss, a jolt" (donmuş lokomotif, 2 Ocak): dikiş iğnesi değil, basınç göstergesinin ibresidir
            if makineli:
                c[n] = re.sub(r"^The\s+needle\s+(?=(?:\w+ly\s+)?(?:climbs|rises|jumps|trembles|swings|creeps|drops|falls|quivers|moves|sinks|shakes)\b)", "The needle of the round pressure gauge ", c[n])
            if resimli and (m := re.search(r"\b(?:beam|light|flashlight|lamp|torch|lantern|eyes|gaze)\s+(?:wanders?|moves?|glides?|slides?|travels?|sweeps?|passes|creeps?|runs?)\s+(?:slowly\s+)?(?:over|across|along)\s+an?\s+[^.!?]*(?=[.!?]$)", c[n], re.I)
                            ) and not re.search(r"\b(?:paint\w*|mural|drawn|wall|picture)\b", c[n], re.I):
                c[n] = f"{c[n][:m.end()]}, all painted on the wall{c[n][m.end():]}"
            if denizde:          # "Something big thrashes among the silver bodies" (balıkçı ile yeğeni, 2 Ocak): ağdaki balıktır
                c[n] = re.sub(r"\b(silver|silvery|slippery|shiny|shining|glittering|wriggling|flapping|writhing)\s+bodies\b", r"\1 fish", c[n], flags=re.I)
            for kalip, yerine in _OLMAMIS:
                if yerine == "@mevsim":          # "Weeks pass. Leaves fall, snow falls, the bandage disappears": müzik odasına kar yağıyordu
                    yeni = kalip.sub("", c[n]) if re.search(r"\b(?:days|weeks|months|years|seasons)\b", " ".join(c[max(0, n - 1):n]), re.I) else c[n]
                elif yerine == "@kapali":
                    tek = re.search(r"\bone\s+(?:eye|ear)\s+(?:is|stays|remains)\b|\bopens\s+one\s+eye\b", " ".join(c[n:n + 2]), re.I)          # "He pretends to sleep. One eye is open" (fenerin kedisi, 2 Ocak)
                    yeni = kalip.sub("lies curled up", c[n]) if tek else kalip.sub(lambda m: f"keeps {'her' if re.match(r'She', c[n]) else 'his' if re.match(r'He', c[n]) else 'its' if not re.search(r'(?:man|boy|father|woman|girl|mother|sister|brother)', c[n][:m.start()], re.I) else 'the'} eyes closed", c[n])
                else:
                    yeni = kalip.sub(yerine, c[n])
                if yeni != c[n]:
                    c[n] = yeni[:1].upper() + yeni[1:]
        kalan = [x for x in c if not (_olay_mi(x, ortak) and _CIZILMEZ.fullmatch(x))]
        if len(kalan) < len(c) and any(_olay_mi(x, ortak) and not KAMERA.search(x) for x in kalan):
            c[:] = kalan
    return " ||| ".join(" ".join(c) for c in sahneler)


_HAYVAN_EYLEMI = (r"eats|drinks|nibbles|chews|barks|purrs|growls|snarls|chirps|meows|mews|howls|neighs|whinnies|brays|bleats|caws|hoots|hisses|wags|flaps|pecks|sniffs|licks|gallops|trots|"
                 r"whimpers|pounces|swoops|roars|squeaks|croaks|snorts|paws")


_UFAK, _IRI = ("small", "little", "tiny"), ("huge", "large", "big", "giant", "enormous", "massive")
_BIR_SEY = re.compile(r"\b(something)\s+(?:(?:small|little|tiny|huge|big|large|soft|furry|wet|fluffy)\s+(?:and\s+)?){0,2}(white|black|brown|gr[ae]y|orange|ginger|red|golden|yellow|green|blue|spotted|striped|small|little|tiny|huge|big|large)"
                      r"(?=\s+(?:\w+ly\s+)?(?:is\s+(?:push|pull|drag|carry|gnaw|nibbl|chew|eat|stand|sit|mov|breath|watch|star|crawl|creep|climb|sleep|ly|snor|run|hid|sniff|scratch|wait|look)ing|pushes|pulls|drags|carries|gnaws|nibbles|stands|hisses|stirs|moves|breathes|growls|meows|jumps|lands|runs|leaps|darts|creeps|crawls|sneaks|scurries|slips|dives|swims|rises|looks|stares|blinks|watches|waits|barks|snorts|"
                      r"howls|circles|shoots|flits|sleeps|lies|sits|trembles|peeks|peers|whimpers)\b)", re.I)


def gelen_hayvan(metin: str) -> str:
    """"A huge black bird glides past her wing. ||| The bird tilts its wings" (pilot ve akbaba, 2 Ocak): filmin tek hayvanı ilk kez türüyle ve tarifindeki sıfatla gelince tarifi yazılmıyor, iki sahnede iki ayrı kuş çiziliyordu."""
    from otonom_kareler import _CINSI, _KUS_ADI, _ad, canli_hayvan
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    hayvanlar = [a for a, t in yanlar.items() if canli_hayvan(t)]
    kahraman_hayvan = canli_hayvan(sahneler[0][0])
    if len(sahneler) < 2 or len(hayvanlar) != 1 or kahraman_hayvan and _ad(sahneler[0][0]) == _ad(yanlar[hayvanlar[0]]):
        return metin
    ad, tarif = hayvanlar[0], yanlar[hayvanlar[0]].lower()
    turu = "bird" if _ad(tarif) in _KUS_ADI else "dog" if re.fullmatch(_CINSI, _ad(tarif), re.I) else _ad(tarif)
    kalip = re.compile(rf"\b(an?)\s+((?:(?!of\b|with\b|and\b|in\b|on\b)[\w-]+,?\s+){{1,3}})(?:{re.escape(turu)}|animal|creature|beast)\b(?!['’-])", re.I)
    for c in sahneler:
        if any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(ad)}\b", z, re.I) for z in c):
            continue
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak)]:
            # "Something white stands behind them", "On the windowsill something orange hisses at them" (kutup ayısı, yangından kurtulan kedi, 2 Ocak)
            # "Across the floor something small is pushing a crust of bread" (fenerin kedisi ve fare, 2 Ocak): boyu tutan da odur
            if (m := _BIR_SEY.search(c[n])) and re.search(rf"\b(?:{'gr[ae]y' if re.fullmatch('gr[ae]y', m[2], re.I) else '|'.join(next((y for y in (_UFAK, _IRI) if m[2].lower() in y), (m[2],)))})\b", re.split(r"\bwith\b", tarif)[0], re.I) and (
                    _tarifi_gelsin(c, ad, yanlar[ad], ortak)):
                c[n + 1] = f"{c[n + 1][:m.start()]}{'The' if m[1][0] == 'S' else 'the'} {re.sub(r'^(?:the|an?|his|her)[ ]', '', ad)}{c[n + 1][m.end():]}"
                break
            if kahraman_hayvan or not (m := kalip.search(c[n])):
                continue
            sifatlar, kendisi = re.findall(r"[a-z-]+", m[2].lower()), re.split(r"\bwith\b|,", tarif.split(",", 1)[-1].strip())[0]          # "with a white collar" kuşun rengi değildir
            # sıfatların biri tarifte yazmalı, öteki boyunu söyleyebilir: "a huge black bird" akbabadır, "a small white bird" değildir
            if not any(re.search(rf"\b{re.escape(y)}\b", kendisi) for y in sifatlar) or any(not re.search(rf"\b{re.escape(y)}\b", kendisi) and y not in ("huge", "large", "big", "giant", "enormous", "small", "little", "tiny", "strange", "single", "lone") for y in sifatlar) or any(
                    {*sifatlar} & set(x) and re.search(rf"\b(?:{'|'.join(y)})\b", kendisi) for x, y in ((_UFAK, _IRI), (_IRI, _UFAK))):          # "a small black bird" dev akbaba değildir
                continue
            if _tarifi_gelsin(c, ad, yanlar[ad], ortak):
                c[n + 1] = f"{c[n + 1][:m.start()]}{'The' if m[1][0] == 'A' else 'the'} {re.sub(r'^(?:the|an?|his|her)[ ]', '', ad)}{c[n + 1][m.end():]}"
            break
    return " ||| ".join(" ".join(c) for c in sahneler)


def tanisan(metin: str) -> str:
    """"At the gate stands a soldier with snow on his shoulders" (Rus köyünde nine, 2 Ocak): filme ilk kez giren yan kişi "a" ile yazılınca tarifinin yanında ikinci bir asker daha isteniyor, kişi ve el soruları da düşüyordu."""
    from otonom_kareler import canli_hayvan
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    for ad, tarif in yanlar.items():
        yalin = re.escape(re.sub(r"^(?:the|an?|his|her)\s+", "", ad))
        if not ad.startswith("the ") or canli_hayvan(tarif) or re.search(rf"\b{yalin}s?\b", sahneler[0][0], re.I):
            continue
        for c in sahneler:
            if not (n := next((n for n, x in enumerate(c) if _olay_mi(x, ortak) and re.search(rf"\b{yalin}s?\b", x, re.I)), None)) and n != 0:
                continue
            m = re.search(rf"(?<!like )(?<!as )(?<!for )(?<!of )\b(an?)(?=\s+(?:(?!(?:second|new|different|toy|tin|wooden|dead|stone|bronze|painted|of|with|and|or)\b)[\w-]+,?\s+){{0,2}}?{yalin}\b(?!['’-])(?!\s+(?:of|made)\b))", c[n], re.I)
            if m and not re.search(rf"\b{yalin}s?\b", c[n][:m.start()], re.I) and any(x.startswith(("Second character:", "Third character:")) and re.search(rf":\s+the\s+{yalin}\b", x, re.I) for x in c):
                c[n] = f"{c[n][:m.start()]}{'The' if m[1][0] == 'A' else 'the'}{c[n][m.end():]}"
            break
    return " ||| ".join(" ".join(c) for c in sahneler)


_YAPMASI = r"painted|carved|stone|bronze|wooden|stuffed|clay|paper|embroidered|knitted|porcelain|glass|iron|snow|tin|marble|wax|plaster|chalk|plush"


def boyali_kalan(metin: str) -> str:
    """"In front of his nose a painted goose has no eye. ||| The goose looks back at him" (firavun mezarındaki çırak, 2 Ocak): duvardaki kaz sonraki sahnede canlı çiziliyordu."""
    from otonom_denetci import _TUM_HAYVAN
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    tarifler = " ".join([sahneler[0][0], *yanlar.values(), *(x for x in sahneler[0] if x in ortak or x.startswith("Key object:"))])
    olayi = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
    for m in re.finditer(rf"\b(?:an?|the|one|his|her)\s+(?:(?:small|little|big|large|huge|old|tiny)\s+)?({_YAPMASI})\s+(?:(?:small|little|big|large|white|black|red|blue|green|golden|brown)\s+)?([a-z]+)\b(?!['’-]|\s+(?!(?:has|is|looks|stands|hangs|lies|sits|on|"
                         r"with|above|over|in|at|and)\b)[a-z]+\b(?<!s))", olayi, re.I):
        ad = m[2].lower()
        if (ad not in _TUM_HAYVAN or re.search(rf"\b{ad}s?\b", tarifler, re.I) or re.search(rf"\b(?:an?|real|live|another|two|three)\s+(?:(?!(?:{_YAPMASI})\b)[a-z]+\s+)?{ad}s?\b", olayi[:m.start()] + olayi[m.end():], re.I)
                or re.search(rf"\b{ad}\b[^.]*\b(?:alive|(?:steps|climbs|flies|leaps|jumps|crawls|walks)\s+(?:out|off|down)|peels|breaks\s+free)\b", olayi, re.I)):
            continue
        goruldu = False
        for c in sahneler:
            for n, x in enumerate(c):
                if _olay_mi(x, ortak):
                    if goruldu:
                        c[n] = re.sub(rf"\b(the)\s+(?={ad}\b)", lambda y: f"{y[1]} {m[1].lower()} ", x, flags=re.I)
                    goruldu = goruldu or bool(re.search(rf"\b{m[1]}\s+(?:[a-z]+\s+)?{ad}\b", x, re.I))
    return " ||| ".join(" ".join(c) for c in sahneler)


_MECHUL = (r"^Something(?:\s+(?:small|big|huge|tiny|little|black|white|brown|gr[ea]y|red|golden|wet|warm|soft|furry|feathered|quick|fast|heavy|angry|furious|hungry|striped|spotted)(?:,?\s+(?:and\s+)?(?:\w+))?)?\b(?=\s+(?:\w+ly\s+)?(?:slides|jumps|leaps|runs|darts|creeps|crawls|climbs|lands|swims|dives|slips|snatches|grabs|steals|takes|rushes|flies|swoops|pounces|sneaks|scurries|scampers|hops|licks|bites|nibbles|tugs|sniffs)\b)")
_MECHUL_KAPAR = r"\b(?:snatches|grabs|steals|takes|licks|bites|nibbles|sniffs)\b"


_ONUN_UZVU = re.compile(r"(?:\b(?:under|beneath|behind|around|from|between|against|on|over|slaps|pats|strokes|grabs|rubs|brushes|scratches|holds|hugs|touches)\s+|^)(its)\s+(?:[a-z]+\s+)?(?:feet|hooves|hoof|paws?|hindquarters|flanks?|mane|snout|muzzle|"
                        r"fur|whiskers|wings?|beak|horns?|tail|trunk|tusks?|belly|ribs|ears?)\b", re.I)


_YAVRUSUYLA = (r"\b(finds?|sees?|spots?|discovers?)\s+it\b(?=[^.]*\bwith\s+(?:its|two|three|four|five|a\s+litter\s+of)\s+(?:(?:small|tiny|little|hungry|sleeping)\s+)?(?:cubs|pups|puppies|kittens|chicks|foals|lambs|calves|ducklings|goslings|babies|young)\b)")


def yalniz_zamirli(metin: str) -> str:
    """"The boy offers the meat with trembling fingers. At last it eats" (kartal, 2 Ocak): filmin tek hayvanı sahnede yalnız "it" diye geçince tarifi yazılmıyor, kare iki kişiyle bir et parçası oluyordu."""
    from otonom_denetci import _TUM_HAYVAN
    from otonom_kareler import KAMERA, canli_hayvan
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    hayvanlar = [a for a, t in yanlar.items() if canli_hayvan(t)]
    if len(sahneler) < 2 or len(hayvanlar) != 1 or canli_hayvan(sahneler[0][0]):
        return metin
    ad, yalin = hayvanlar[0], re.sub(r"^(?:the|an?|his|her)\s+", "", hayvanlar[0])
    kalip = re.compile(rf"(?:(?<=^)|(?<=,\s)|(?<=\band\s)|(?<=\blast\s)|(?<=Finally\s)|(?<=Then\s))(it)\s+(?=(?:\w+ly\s+)?(?:{_HAYVAN_EYLEMI})\b)", re.I)
    esyali = any(x.startswith("Key object:") for c in sahneler for x in c)
    for i, c in enumerate(sahneler):
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        # "On four legs that do not agree with each other, the small thing takes three steps" (çiftçi ve yeni doğan buzağı, 2 Ocak)
        for n in olay:
            c[n] = re.sub(rf"\b(the)\s+(?:(?:poor|wet|shivering|trembling|wobbly|frightened|sleepy|furry)\s+)?(?:small|little|tiny|poor|furry|wobbly|shivering|trembling)\s+thing\b(?=\s+(?:\w+ly\s+)?(?:{_HAYVAN_EYLEMI}|takes|stands|walks|runs|jumps|"
                          r"climbs|crawls|looks|lifts|shakes|trembles|shivers|sneezes|yawns|sleeps|falls|bumps|follows|leans|presses|curls|hides|opens|closes|blinks|stares|tries|gets|stumbles|hops|slides)\b)", rf"\1 {yalin}", c[n], flags=re.I)
        # "Only the newborn is left, a wet white heap in the grass" (bozkırdaki kız ve tayı, 2 Ocak): tarifinde yeni doğan yazan tek hayvandır
        if re.search(r"\bnewborn\b", yanlar[ad], re.I) and not re.search(r"\b(?:newborn|baby|infant)\b", " ".join([sahneler[0][0], *(t for a, t in yanlar.items() if a != ad)]), re.I):
            for n in olay:
                c[n] = re.sub(r"\b(the)\s+newborn\b(?!\s+[a-z]*(?:calf|foal|lamb|kid|cub|pup|chick|animal|baby|horse|goat|elephant)|['’-])", rf"\1 {yalin}", c[n], flags=re.I)
            # "The little one drinks, and the girl sleeps with her cheek on its back": çocuk aynı cümlede kendi adıyla geçiyorsa küçük olan hayvandır
            for n in olay if not re.search(r"\b(?:little|small|tiny)\b", sahneler[0][0].split(",")[0], re.I) else ():
                if re.search(r"\bthe\s+(?:girl|boy|child|kid)\b", c[n], re.I):
                    c[n] = re.sub(r"\b(the)\s+little\s+one\b(?!['’-]|\s+of\b)", rf"\1 {yalin}", c[n], flags=re.I)
        # "the old one pulls in its head" (Efes'te kaplumbağa, 218. tur): başını içeri çeken, tarifinde yaşlı yazan tek hayvandır
        for n in olay if re.search(r"\bold\b", yanlar[ad], re.I) else ():
            c[n] = re.sub(r"\b([Tt]he)\s+old\s+one\b(?=\s+(?:\w+ly\s+)?[a-z]+s\b[^.;]*\bits\b)", rf"\1 {yalin}", c[n])
        # "It stands on the bank, shaking, icicles in its mane" (buzdan çekilen at, 218. tur): ana eşya davulken "it" ona bağlanıyordu
        if olay and (m := re.match(r"It\s+(?=(?:\w+ly\s+)?(?:stands|lies|sits|trembles|shivers|limps|walks|runs|sleeps|rests|waits|lifts|lowers|shakes|blinks|stares)\b[^.]*\bits\s+(?:[a-z]+\s+)?(?:mane|fur|paws?|hooves|whiskers|tail|beak|snout|muzzle|trunk|feathers|nostrils)\b)", c[olay[0]])) and any(
                x.startswith(("Second", "Third")) and f"character: {ad}," in x for x in c) and not re.search(r"Key object:[^.|]*\b(?:kite|plane|puppet|toy|robot|dragon|statue|figurine|mask|horse|bird|fish)\b", " ".join(c), re.I):
            c[olay[0]] = f"The {yalin} {c[olay[0]][m.end():]}"
        # "His companion raises the big claw" (ıssız adadaki adam ve yengeç, 2 Ocak): iki kişilik filmde arkadaşı yanındaki hayvandır
        if len(yanlar) == 1:
            for n in olay:
                c[n] = re.sub(r"\b(his|her)\s+(?:(?:little|small|only|faithful|loyal|silent|new|strange|tiny)\s+)?(?:companion|friend|buddy|roommate|partner|guest)\b(?!['’-]s?\s+(?:house|room|name))",
                              lambda m: f"{'The' if m[1][0].isupper() else 'the'} {yalin}", c[n], flags=re.I) if not re.search(r"\b(?:his|her)\s+(?:old|best|dead|lost|childhood|girl|boy)", c[n], re.I) else c[n]
        # "The patient snores. Its big head rests on the ranger's lap" (bayıltılan gergedan, 2 Ocak): bakılan, filmin tek hayvanıdır
        if (m := next((n for n in olay if re.match(r"The\s+patient\b(?!['’])", c[n])), None)) is not None and re.match(r"Its\b", c[m + 1] if m + 1 < len(c) else "") and not re.search(r"\bpatient\b", " ".join([sahneler[0][0], *yanlar.values()]), re.I):
            c[m] = re.sub(r"^The\s+patient\b", f"The {yalin}", c[m])
            _tarifi_gelsin(c, ad, yanlar[ad], ortak)
            olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        # "Something slides out of the water and takes the pencil. The thief sits on the walkway and bites it in two" (sarnıçtaki su samuru, 2 Ocak): adı o sahnede hiç geçmeyen tek hayvandır
        if not any(y in _TUM_HAYVAN for n in olay for y in re.findall(r"[a-z]+", c[n].lower())) and (gelen := [n for n in olay if re.match(_MECHUL, c[n])]) and (
                any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(ad)}\b", x, re.I) for x in c) or re.search(_MECHUL_KAPAR, c[gelen[0]], re.I) and _tarifi_gelsin(c, ad, yanlar[ad], ortak)):
            olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
            for n in olay:
                c[n] = re.sub(rf"(?:{_MECHUL}|\b([Tt]he)\s+(?:(?:little|small|furry|wet|sleek|feathered|tiny)\s+)?(?:thief|culprit|intruder|robber|rascal)\b(?!['’-]))", lambda m: f"{m[1] or 'The'} {yalin}", c[n])
        # "The stones under its feet begin to slide. She slaps its hindquarters" (köprüdeki katır, 2 Ocak): yalnız ayağıyla sırtı anılan, filmin tek hayvanıdır
        if olay and not esyali and not any(y in _TUM_HAYVAN for n in olay for y in re.findall(r"[a-z]+", c[n].lower())) and (m := _ONUN_UZVU.search(c[olay[0]])) and any(
                f"character: {ad}," in x for y in sahneler[max(0, i - 1):i + 2] for x in y) and _tarifi_gelsin(c, ad, yanlar[ad], ortak):
            n = olay[0] + 1
            c[n] = f"{c[n][:m.start(1)]}{'The' if m[1][0] == 'I' else 'the'} {yalin}'s{c[n][m.end(1):]}"
            continue
        # "The octopus lifts the lid and climbs over the rim. ||| It slides down the steps, one by one" (Valletta'da ahtapot, 2 Ocak): önceki sahnede yürüyen hayvandır, kaçan karede yoktu
        if i and olay and re.match(r"It\s+(?:\w+ly\s+)?(?:slides|crawls|climbs|glides|slips|hops|scurries|creeps|races|runs|jumps|darts|leaps)\s+(?:down|up|over|across|along|through|out|away|off)\b", c[olay[0]]) and (
                onceki := [x for x in sahneler[i - 1] if _olay_mi(x, ortak) and not KAMERA.search(x)]) and re.match(rf"The\s+(?:[a-z]+\s+)?{re.escape(yalin.split()[-1])}\s+(?:\w+ly\s+)?(?:\w+\s+)?[^.]*\b(?:climbs|crawls|jumps|slips|runs|leaps|escapes|hops|creeps|slides)\b", onceki[0], re.I):
            n = olay[0] + _tarifi_gelsin(c, ad, yanlar[ad], ortak)
            if any(f"character: {ad}," in x for x in c):
                c[n] = f"The {yalin}{c[n][2:]}"
                continue
        # "They find it on the cathedral steps with three cubs" (Edinburgh'da tilki, 2 Ocak): yavrusuyla bulunan, filmin tek hayvanıdır
        if (n := next((n for n in olay if re.search(_YAVRUSUYLA, c[n], re.I)), None)) is not None:
            n += _tarifi_gelsin(c, ad, yanlar[ad], ortak)
            c[n] = re.sub(_YAVRUSUYLA, rf"\1 the {yalin}", c[n], count=1, flags=re.I)
            continue
        # "The boy sits on the overturned crate and feeds it with the last one" (Bergen'de fok, 2 Ocak): beslenen sandık değil filmin tek hayvanıdır
        if (n := next((n for n in olay if re.search(r"\bfeeds\s+it\b(?!\s+(?:into|through|to|back)\b)", c[n], re.I) and not re.search(rf"\b{re.escape(yalin)}\b", c[n], re.I)), None)) is not None:
            n += _tarifi_gelsin(c, ad, yanlar[ad], ortak)
            balik = re.search(r"\b(fish|carrots?|apples?|bread|figs?|nuts?|bananas?|berries|cookies?)\b", " ".join([*(x for x in (sahneler[i - 1] if i else []) if _olay_mi(x, ortak)), *c[:n]]), re.I)
            c[n] = re.sub(r"\bfeeds\s+it\b(\s+with\s+the\s+last\s+one\b)?", lambda m: f"feeds the {yalin}" + (f" with the last {balik[1].lower()}" if m[1] and balik else m[1] or ""), c[n], count=1, flags=re.I)
            continue
        # "Then something nudges his mitten. The pup lies on the lowest step, its whiskers dripping" (Bergen'de fok, 217. tur): dokunan, hemen ardından görünen hayvandır
        for n, sonra in zip(olay, olay[1:]):
            if (m := re.match(r"(?:(?:Then|Suddenly|At\s+last),?\s+)?something(?=\s+(?:\w+ly\s+)?(?:nudges|bumps|brushes|touches|tickles|tugs|licks|pulls|prods|pokes|butts|nibbles)\b)", c[n], re.I)) and re.match(
                    rf"The\s+(?:[a-z]+\s+)?(?:{re.escape(yalin.split()[-1])}|pup|cub|kitten|puppy|chick|calf|foal)\b(?!['’])", c[sonra], re.I) and any(x.startswith(("Second", "Third")) and f"character: {ad}," in x for x in c):
                c[n] = f"The {yalin}{c[n][m.end():]}"
        # başka bir hayvan anılıyorsa "it" odur
        if any(y in _TUM_HAYVAN for n in olay for y in re.findall(r"[a-z]+", c[n].lower())):
            continue
        # "The calf slides out of the ditch. ||| She rubs it dry with her own flannel shirt. Its first breath is a sneeze": önceki sahnede anılan hayvandır
        if i and olay and not esyali and re.search(rf"\b{re.escape(yalin)}\b", sahneler[i - 1][-1] if len(sahneler[i - 1]) == 1 else " ".join(x for x in sahneler[i - 1] if _olay_mi(x, ortak)), re.I) and (m := re.match(
                r"(?:He|She|The\s+[a-z]+)\s+(?:\w+ly\s+)?(?:rubs|dries|lifts|carries|hugs|strokes|pets|feeds|washes|wraps|cradles|brushes|warms|covers|scoops|catches|picks|holds|cuddles|calms|tickles|scratches|kisses|follows|chases)\s+(it)\b", c[olay[0]])) \
                and _tarifi_gelsin(c, ad, yanlar[ad], ortak):
            n = olay[0] + 1
            c[n] = f"{c[n][:m.start(1)]}the {yalin}{c[n][m.end(1):]}"
            continue
        for n in olay:
            if (m := kalip.search(c[n])) and _tarifi_gelsin(c, ad, yanlar[ad], ortak):
                n += 1
                c[n] = f"{c[n][:m.start(1)]}{'The' if m.start(1) == 0 else 'the'} {yalin}{c[n][m.end(1):]}"
                break
    return " ||| ".join(" ".join(c) for c in sahneler)


_BASLI_ESYA = re.compile(r"\b(?:an?\s+)?(?:carved\s+|silver\s+|brass\s+|wooden\s+|ivory\s+|golden\s+|bronze\s+)*([a-z]+)(?:['’]s)?[- ]head(?:ed)?\s+(handle|hilt|knob|grip|pommel|top)\b", re.I)


def basli_sap(metin: str) -> str:
    """"She is asleep with the duck's beak against her cheek" (ördek başlı saplı şemsiye, 2 Ocak): gaga şemsiyenin sapıdır; karede canlı ördek çiziliyordu."""
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    esyalar = {x for c in sahneler for x in c if x.startswith("Key object:")}
    if len(esyalar) != 1 or not (m := _BASLI_ESYA.search(esya := next(iter(esyalar)))) or not (ad := re.match(r"Key object:\s+(?:the|an?|his|her)\s+([^,.]+)", esya, re.I)):
        return metin
    tur = m[1].lower()
    if re.search(rf"\b{tur}s?\b", " ".join([sahneler[0][0], *yanlar.values()]), re.I):
        return metin
    for c in sahneler:
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak) or not (g := re.search(rf"\b(the)\s+(?:(?:silver|brass|wooden|carved|golden|ivory)\s+)?{tur}(?:['’]s\s+(?:beak|bill|head|mouth|nose|snout|muzzle|jaws|face|neck))?\b(?!['’-]|\s+(?:head|handle)\b)", x, re.I)):
                continue
            yeni = f"{g[1]} {tur}-head {m[2].lower()}" + ("" if re.search(rf"\b{re.escape(ad[1].split()[-1])}\b", x, re.I) else f" of the {ad[1]}")
            c[n] = x[:g.start()] + yeni + x[g.end():]
            if esya not in c:
                c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), esya)
            break
    return " ||| ".join(" ".join(c) for c in sahneler)


def parcali_robot(metin: str) -> str:
    """"One of its wheels is stuck between two stones" (Ay'daki gezgin araç, 2 Ocak): tarifinde o parça yazan tek yan robot ya da araç, sahnede yalnız parçasıyla anılınca karede yoktu."""
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    adaylar = [a for a, t in yanlar.items() if a.startswith("the ") and re.search(r"\b(?:robot|rover|drone|android|droid|automaton|machine|probe|vehicle|car|truck|cart|train|tractor)\b", t, re.I)]
    if len(adaylar) != 1:
        return metin
    ad = adaylar[0]
    for c in sahneler:
        ilk = next((n for n, x in enumerate(c) if _olay_mi(x, ortak)), None)
        if ilk is None or any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(ad)}\b", x, re.I) for x in c):
            continue
        m = re.match(r"(One\s+of\s+)?(its)\s+(?:[a-z]+\s+){0,2}?(wheel|lens|eye|antenna|gripper|arm|propeller|screen|track|light|sensor|camera|panel|door|headlight)s?\b", c[ilk], re.I)
        # esyanın parçası değilse: tarifinde aynı parça yazan ana eşya "its" in sahibi olabilir
        if m and re.search(rf"\b(?:\w+-)?{m[3]}", yanlar[ad], re.I) and not any(x.startswith("Key object:") and re.search(rf"\b{m[3]}", x, re.I) for x in c) and _tarifi_gelsin(c, ad, yanlar[ad], ortak):
            x = c[ilk + 1]
            c[ilk + 1] = f"{x[:m.start(2)]}{'the' if m[1] else 'The'} {ad[4:]}'s{x[m.end(2):]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_SEKIL_SOZU = re.compile(r"\b(an?)\s+(?:(?!of\b)[\w-]+,?\s+){0,2}?(?:shape|figure|silhouette|form|shadow)\b(?=(?:\s+(?:on|in|with|under|behind)\s+[^.,;]{2,30}?)?\s+(?:stops|stands|appears|steps|comes|walks|waits|limps|emerges|approaches|sits|leans|enters|"
                         r"staggers|stumbles|moves\s+(?:toward|closer)|kneels|bends)\b)", re.I)
_IZ_SOZU = r"bandage|crutch|beard|mo?ustache|eye\s*patch|cane|veil|cloak|hood|helmet|turban|scar|braid|ponytail|glasses|crown|uniform|greatcoat|lantern|cap|hat|shawl|scarf|apron|robe|wheelchair"


def sekli_kim(metin: str) -> str:
    """"A tall shape on crutches stops before her. She looks at the bandage" (gardaki büyükanne ve tek gözü sargılı er, 2 Ocak): sahneye bir karaltı gibi giren, tarifinde o sargı yazan yan kişidir; kare onsuz isteniyordu."""
    from otonom_denetci import _insan
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    insanlar = [a for a, t in yanlar.items() if a.startswith("the ") and _insan(t) == 1]
    for i, c in enumerate(sahneler):
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        if not insanlar or any(re.match(r"(?:Second|Third)\s+character:", x) for x in c) or not (bulunan := next(((n, m) for n in olay if (m := _SEKIL_SOZU.search(c[n]))), None)):
            continue
        n, m = bulunan
        izler = {y.lower() for z in olay if n <= z <= n + 2 for y in re.findall(rf"\b(?:{_IZ_SOZU})(?=(?:e?s|e?d)?\b)", c[z], re.I)}
        uyan = [a for a in insanlar if any(re.search(rf"\b{y}(?:e?s|e?d)?\b", yanlar[a], re.I) for y in izler)] if not re.search(rf"\b(?:{'|'.join(izler) or '@'})(?:e?s|e?d)?\b", sahneler[0][0], re.I) else []
        # izi yazmıyorsa: filmin tek yan kişisi, daha önce görünmediyse ve sonraki sahnede varsa
        if not izler and re.search(r"(?:figure|silhouette)$", m[0], re.I) and len(insanlar) == 1 and not any(f"character: {insanlar[0]}," in y for z in sahneler[:i] for y in z) and any(f"character: {insanlar[0]}," in y for z in sahneler[i + 1:i + 2] for y in z):
            uyan = insanlar
        if len(uyan) == 1 and _tarifi_gelsin(c, uyan[0], yanlar[uyan[0]], ortak):
            c[n + 1] = f"{c[n + 1][:m.start()]}{'The' if m[1][0] == 'A' else 'the'} {uyan[0][4:]}{c[n + 1][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_OYUN_SANI = re.compile(r"^(?:(?:I\s+am|I['’]m)\s+(?:the\s+)?)?(?:The\s+)?(King|Queen|Captain|Champion|Ruler|Lord|Prince|Princess)\s+of\s+[^.!?]{3,40}!$", re.I)
_OYUN_CANAVARI = r"dragon|monster|giant|ogre|troll|bear|lion|horse|beast|sea\s+monster"


def oyunda_anilan(metin: str) -> str:
    """"King of the mountain! ... The dragon crawls out from under the blanket, and its glasses are crooked ... the king has put his crown on his little sister" (yastık kalesindeki çocuk, 2 Ocak): oyunda
    kral çocuğun, ejderha gözlüğünü takan babanın kendisidir; kareye gerçek kral ile ejderha isteniyordu."""
    from otonom_denetci import _insan, adindan_cinsi
    from otonom_kareler import _ad, canli_hayvan
    from otonom_kim import _filmi, _olay_mi, _yasi_kac

    sahneler, yanlar, ortak = _filmi(metin)
    bas = sahneler[0][0]
    if _insan(bas) != 1 or canli_hayvan(bas) or _yasi_kac(bas) > 14:
        return metin
    tarifler = " ".join([bas, *yanlar.values()])
    san = {m[1].lower() for c in sahneler for x in c if (m := _OYUN_SANI.match(x))}
    san = {y for y in san if not re.search(rf"\b{y}\b", tarifler, re.I)}
    for c in sahneler if san else ():
        kalan = [x for x in c if not _OYUN_SANI.match(x)]
        c[:] = kalan if any(_olay_mi(x, ortak) for x in kalan) else c
        c[:] = [re.sub(rf"\b(the)\s+(?:{'|'.join(san)})\b(?!['’-]|\s+of\b)", rf"\1 {_ad(bas)}", x, flags=re.I) if _olay_mi(x, ortak) else x for x in c]
    if re.search(rf"\b(?:{_OYUN_CANAVARI})\b", tarifler, re.I):
        return " ||| ".join(" ".join(c) for c in sahneler)
    for c in sahneler:
        for n, x in enumerate(c):
            if not _olay_mi(x, ortak) or not (m := re.search(rf"\b(the)\s+(?:{_OYUN_CANAVARI})\b(?!['’-])", x, re.I)) or not (g := re.search(r"\bits\s+(?:[a-z]+\s+)?(glasses|spectacles|slippers?|tie|watch|beard|mo?ustache|hat|cap|shirt|socks?|pajamas|robe|apron)\b", x, re.I)):
                continue
            giyen = [a for a, t in yanlar.items() if a.startswith("the ") and _insan(t) == 1 and _yasi_kac(t) >= 16 and re.search(rf"\b{g[1]}", t, re.I)]
            if len(giyen) != 1:
                continue
            o = ("his", "him") if adindan_cinsi(yanlar[giyen[0]]) in ("man", "boy") else ("her", "her")
            c[n] = re.sub(r"\bits\b", o[0], f"{x[:m.start()]}{m[1]} {giyen[0][4:]}{x[m.end():]}")
            if n + 1 < len(c) and _olay_mi(c[n + 1], ortak):
                c[n + 1] = re.sub(r"(?<=[a-z]s\s)it\b", o[1], c[n + 1], count=1)
            _tarifi_gelsin(c, giyen[0], yanlar[giyen[0]], ortak)
            break
    return " ||| ".join(" ".join(c) for c in sahneler)


_GIYILEN_SEY = r"suit|coat|jacket|hoodie|sweater|cardigan|shirt|blouse|dress|gown|skirt|robe|tunic|cloak|cape|vest|apron|kimono|sari|uniform|overalls|jeans|shorts|leotard|costume|tie|scarf|shawl|hat|cap|beret|turban|helmet|boots|sandals|sneakers|slippers"
_OBUR_ISI = (r"lean|fall|put|turn|look|star|run|jump|climb|reach|hold|lift|pull|push|throw|catch(?:e)?|stand|sit|kneel|nod|shake|smile|laugh|cry(?:ie)?|weep|scream|shout|whisper|wave|point|raise|lower|open|close|take|"
             r"give|hand|bow|step|walk|follow|wait|watch(?:e)?|listen|shrug|freeze|faint|stumble|slip|trip|drop|grab|clap|dance|sing|sleep|wake|eat|drink|stare|glance|blush(?:e)?|tremble|hesitate|refuse|back|crouch(?:e)?|"
             r"hug|kiss(?:e)?|wipe|rub|scratch(?:e)?|whistle|blink|wink|grin|frown|pale|stop|keep|clutch(?:e)?|squeeze|press(?:e)?|lay|rest|hide|duck|flinch(?:e)?|gasp|sigh|yawn|tear|cut|dig|paint|write|read|swing|spin|rush(?:e)?|march(?:e)?")
_ONA_DOKUNUR = (r"(?:stands|sits|kneels|stops|walks|steps|crouches|leans|squats|waits|appears)\s+(?:\w+\s+)?(?:behind|beside|next\s+to|in\s+front\s+of|up\s+to|toward|towards|against|opposite)|"
                r"hugs|kisses|embraces|catches|lifts|carries|helps|thanks|follows|tickles|scolds|comforts|rescues|chases|pushes|nods\s+(?:at|to)|smiles\s+(?:at|to)|looks\s+at|stares\s+at|glances\s+at|bows\s+to|waves\s+(?:at|to)|winks\s+at")
_YABANCI_BIRI = (r"\b(?:an?|another|two|three|some|several|the\s+other)\s+(?:[\w-]+\s+){0,2}?(?:man|men|woman|women|boys?|girls?|child|children|stranger|strangers|guard|guards|soldiers?|people|person|customers?|"
                 r"passengers?|visitors?|neighbou?rs?|figure|figures|shadow|police\s?m[ae]n|policeman|waiter|nurse|doctor|lady|ladies|gentleman)\b")


def obur_kisi(metin: str) -> str:
    """"He makes his move. The other leans forward" (satranç ustası ve çocuk, 2 Ocak): filmin tek yan kişisi "the other", "him", kadrajdaki "both of them" ya da yalnız kendi giysisiyle anılınca kareye gelmiyordu."""
    from otonom_denetci import _TUM_HAYVAN, _baskasi, _insan
    from otonom_kareler import KAMERA, canli_hayvan, cogul
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    yan = [k for k in kisiler if k[0]]
    # üç kişilik filmde "the other" ve "both" hangisi, belli değil
    if len(sahneler) < 2 or len(yan) != 1 or len(kisiler) != 2 or any(cogul(t) or not _insan(t) and not canli_hayvan(t) for t in (sahneler[0][0], *yanlar.values())):
        return metin
    (_, kahraman, kcins, bas), (ad, yalin, ycins, tarif) = kisiler
    zamir = {"E": ("He", "his", "him"), "D": ("She", "her", "her")}.get(ycins) if ycins == kcins else None
    giysisi = [g for g in re.findall(r"[a-z]+", tarif.lower()) if re.fullmatch(_GIYILEN_SEY, g) and not re.search(rf"\b{g}\b", bas, re.I)] if "wearing" in tarif else []
    once, hayvan = "", any(canli_hayvan(t) for t in yanlar.values())
    # "The old keeper picks up the pieces ... both of them" (Hattuşa'daki kâtibin kızı ve babası): filmde tarifi olmayan biri daha varsa "both" odur, elçi değil
    tarifsiz = any(_baskasi(bas, re.sub(r"\b(?:reflection|mirror)\b", "hands", " ".join(x for x in c if _olay_mi(x, ortak) and not KAMERA.search(x) and not re.search(r"\b(?:crowd|audience|(?:hundreds?|thousands?)\s+(?:of\s+)?(?:\w+\s+)?people)\b", x, re.I)), flags=re.I), tarif) for c in sahneler)
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        metni = " ".join(c[n] for n in olay)
        burada = any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(ad)}\b", x, re.I) for x in c)
        # "Below them, two thousand people begin to breathe again" (trapezci, 2 Ocak): kalabalık, yan kişinin yerine geçen biri değildir
        yabanci = bool(re.search(_YABANCI_BIRI, re.sub(r"\bthe\s+other\b|\b(?:\w+\s+)?(?:hundreds?|thousands?)\s+(?:of\s+)?(?:\w+\s+)?people\b", "", metni, flags=re.I), re.I))
        baska = yabanci or not hayvan and any(y in _TUM_HAYVAN for y in re.findall(r"[a-z]+", metni.lower()))
        adli, gelsin = bool(re.search(rf"\b{re.escape(yalin)}\b", metni, re.I)), False
        for n in olay:
            x = c[n]
            # "The other leans forward": bir önceki cümlenin öznesi olmayandır; "One is smiling. The other has turned pale" ikisinden biridir, adı yazılmaz
            if (m := re.match(rf"The\s+other(?=\s+(?:\w+ly\s+)?(?:{_OBUR_ISI})(?:s|es)\b(?!\s+(?:is|are|was|were)\b))", x)) and n != olay[0] and not baska and not re.search(r"\b(?:one|half)\b", metni[:metni.find(x)], re.I):
                onceki = c[olay[olay.index(n) - 1]]
                if not re.search(rf"\b{re.escape(yalin)}\b", onceki, re.I) and re.match(rf"(?:He|She|The\s+(?:[\w-]+\s+)?{re.escape(kahraman)})\b", onceki):
                    c[n], gelsin = f"The {yalin}{x[m.end():]}", True
                elif re.match(rf"The\s+{re.escape(yalin)}\b", onceki) and not re.search(rf"\b{re.escape(kahraman)}\b", onceki, re.I):
                    c[n] = f"The {kahraman}{x[m.end():]}"
            elif zamir and not adli and not baska and giysisi and (m := re.match(rf"{zamir[0]}(?=\s+(?:\w+ly\s+)?[a-z]+s\b[^.]*\b{zamir[1]}\s+(?:[\w-]+\s+){{0,2}}?(?:{'|'.join(giysisi)})\b)", x)) and n == olay[0]:
                c[n], gelsin, adli = f"The {yalin}{x[m.end():]}", True, True          # "He slips, his suit brown to the knees": takım elbiseli olan oğludur
            # "She stands behind her and rests her cheek on her hair": ikinci bir kadın vardır
            elif zamir and not adli and not baska and not hayvan and re.search(rf"\b{zamir[0]}\s+(?:\w+ly\s+)?(?:{_ONA_DOKUNUR})\s+{zamir[2]}(?=[.,;!?]|\s+(?:and|as|while|with|from|by|until|before|when|in|on|again)\b)", x, re.I):
                gelsin = True
        # "His grip slips from her wrists", "Aputik lays his hand on her hood": kahramanın cinsinden olmayan zamir, öteki cinsten tek yan kişinindir
        if kcins and ycins in ("E", "D") and ycins != kcins and not (yabanci or tarifsiz or burada or adli) and (z := re.search(r"\b(?:he|him|his)\b" if ycins == "E" else r"\b(?:she|hers?)\b", re.sub(r"\b(?:when|once|after|since)\s+(?:he|she)\s+(?:is|has|had)\s+(?:finally\s+)?(?:gone|left|disappeared|vanished|away)\b", lambda y: "-" * len(y[0]), metni, flags=re.I), re.I)):          # "When she is gone": artık orada değil
            gelsin = True
            if (m := re.match(r"(?:His|Her)(?=\s+(?:[\w-]+\s+)?[\w-]+\s+[a-z]+s\b)", c[olay[0]])) and z.start() == 0:
                c[olay[0]] = f"The {yalin}'s{c[olay[0]][m.end():]}"
        gec_gelir = canli_hayvan(bas) and not canli_hayvan(tarif) and _sonra_gelir(sahneler, c, yalin, ortak)
        gelsin = gelsin or not (baska or tarifsiz or gec_gelir) and any(KAMERA.search(x) and re.search(r"\bboth\s+of\s+them\b|\bthe\s+two\s+of\s+them\b", x, re.I) for x in c) and not (hayvan and re.search(rf"\b(?:it|its|{'|'.join(re.escape(a.split()[-1]) for a, t in yanlar.items() if canli_hayvan(t)) or 'its'})\b", metni, re.I))
        # "He marches up and down. ... then the king laughs": kahraman sonra adıyla geliyorsa baştaki "he" ötekidir
        if zamir and not adli and not baska and (burada or gelsin) and len(olay) > 1 and (m := re.match(rf"{zamir[0]}(?=\s+(?:\w+ly\s+)?[a-z]+s\b)", c[olay[0]])) and not re.search(rf"\b{re.escape(kahraman)}\b", c[olay[0]], re.I) and re.search(
                rf"\bthe\s+(?:[\w-]+\s+)?{re.escape(kahraman)}\b", metni, re.I) and re.search(rf"\b{re.escape(yalin)}\b|\bhand\s+reaches\b", once, re.I):
            c[olay[0]] = f"The {yalin}{c[olay[0]][m.end():]}"
        once = metni
        if gelsin and not burada:
            _tarifi_gelsin(c, ad, tarif, ortak)
    return " ||| ".join(" ".join(c) for c in sahneler)


_SOYLER = {**dict.fromkeys(("says", "said", "asks", "asked", "answers", "answered", "replies", "replied", "adds", "explains", "tells", "announces", "declares", "jokes", "continues", "repeats", "promises", "states", "remarks"), "speaks"),
           **dict.fromkeys(("whispers", "whispered", "murmurs", "mutters", "breathes", "mumbles"), "whispers"), **dict.fromkeys(("shouts", "shouted", "yells", "calls", "cries", "screams", "orders", "commands", "exclaims", "bellows", "roars", "barks"), "shouts"),
           **{x: x for x in ("sighs", "laughs", "grins", "smiles", "growls", "sobs", "begs", "pleads", "gasps", "groans", "chuckles", "giggles", "hisses", "snaps", "sings")}}
_REPLIK = r"(?:\"[^\"|]{1,300}?[,.!?…—-]\"|“[^”|]{1,300}?[,.!?…—-]”|(?<!\S)['‘](?=\S)(?:[^'’|]|(?<=\w)['’](?=\w)){1,300}?[,.!?…—-]['’](?!\w))"
_SOYLEYEN = (r"(?:(?:the|his|her|an?)\s+(?:(?!(?:and|with|as|to|in|at|from|into|while|without|through|over)\b)[\w-]+\s+){0,3}?[\w-]+|(?:Mr|Mrs|Ms|Dr)\.\s+[A-ZÇĞİÖŞÜ][\w'’-]+|[A-ZÇĞİÖŞÜ][\w-]+(?:\s+[A-ZÇĞİÖŞÜ][\w-]+)?|he|she|it|they)"
             r"(?=\s*[,.;!]|\s+(?:with|and|as|to|in|at|from|into|while|without|through|over|softly|quietly|[a-z]+ly)\b)")
# "a sign that says 'OPEN!'" yazıdır, söz değil: yazısını otonom_yazi bilir
_YAZI_YERI = re.compile(r"\b(?:sign|label|poster|note|letter|card|paper|book|banner|screen|tag|board|plaque|shirt|cover|title|inscription|message|display|reads?|reading|written|labell?ed|titled|named|printed|engraved|words?)\b[^.!?]{0,40}$", re.I)


def repligi_sil(metin: str) -> str:
    """"\"One coffee, without sugar,\" whispers the spy" (126. tur, 2 Ocak): tırnak içindeki sözü görüntü modeli kareye yazı diye çiziyor; seslendirme zaten ayrı okunuyor. Kalan: "The spy whispers"."""
    if not re.search(_REPLIK, metin):
        return metin
    fiil = "|".join(_SOYLER)
    # "\"Go,\" says his chin" (İskenderiye'deki asker, 221. tur): konuşan çene değildir, başıyla yolu gösterir
    metin = re.sub(r"[\"“][^\"“”|]{1,80}[,.!?][\"”]\s+(?:says?|said|tells?)\s+(his|her)\s+(chin|eyes|look|face|finger|hand)\s*\.",
                   lambda m: f"{'He' if m[1].lower() == 'his' else 'She'} " + {"chin": f"lifts {m[1]} chin", "finger": f"points with {m[1]} finger", "hand": f"points with {m[1]} hand"}.get(m[2].lower(), "looks up") + ".", metin)

    def buyut(x: str) -> str:
        return x[:1].upper() + x[1:]

    def tekil(ozne: str, f: str) -> str:
        return re.sub(r"s$", "", _SOYLER[f.lower()]) if ozne.lower() == "they" else _SOYLER[f.lower()]

    sahneler = []
    for s in metin.split("|||"):
        ham = s
        yerler = [m for m in re.finditer(_REPLIK, s) if not _YAZI_YERI.search(s[:m.start()])]
        for m in yerler[::-1]:
            once, sonra = s[:m.start()], s[m.end():]
            if y := re.match(rf"\s*(?P<f>{fiil})\s+(?P<kim>{_SOYLEYEN})", sonra):          # "...," whispers the spy
                s = f"{once}{buyut(y['kim'])} {tekil(y['kim'], y['f'])}{sonra[y.end():]}"
            elif y := re.match(rf"\s*(?P<kim>{_SOYLEYEN.split('(?=')[0]})\s+(?P<nasil>\w+ly\s+)?(?P<f>{fiil})\b", sonra):          # "...," she whispers, and
                s = f"{once}{buyut(y['kim'])} {y['nasil'] or ''}{tekil(y['kim'], y['f'])}{sonra[y.end():]}"
            elif y := re.search(rf"\b(?P<f>{fiil})(?P<kime>\s+(?:to\s+)?(?:him|her|them|the\s+[\w-]+))?\s*[,:]?\s*$", once):          # He says: "..."
                soz = _SOYLER[y["f"].lower()]
                kime = f" to {re.sub(r'^to ', '', y['kime'].strip())}" if y["kime"] else ""
                bitti = not re.match(r"\s*(?:and|as|while|then|but|with|,)", sonra)
                s = f"{once[:y.start()]}{soz}{kime}{'.' if bitti and not re.match(r'[.!?]', sonra) else ''}{sonra}"
            elif re.search(r"(?:^|[.!?])\s*$", once) and re.match(r"\s*(?:$|[A-ZÇĞİÖŞÜ\"“'‘])", sonra):          # tek başına duran söz
                s = f"{once.rstrip()} {sonra.lstrip()}"
            else:
                s = f"{once.rstrip(' ,:')}{'' if re.match(r'[ ,.!?]', sonra) else ' '}{sonra}"
        s = re.sub(r"\s{2,}", " ", s) if s != ham else s
        sahneler.append(re.sub(r"([.!?])\s*\.(?=\s|$)", r"\1", s) if s != ham else s)
    return "|||".join(sahneler)


_HAYVAN_USTUNDE = (r"blanket|saddle|reins?|bridle|halter|harness|collar|leash|rope|bell|stirrups?|mane|fur|coat|feathers|back|neck|head|ears?|eyes?|nose|breath|side|flank|belly|chest|shoulders?|legs?|feet|"
                   r"tongue|muzzle|snout|paws?|claws?|hoof|hooves|wings?|beak|tail|trunk|flippers?|horns?|antlers")
_HAYVAN_PARCASI = r"tongue|muzzle|snout|paws?|claws?|hoof|hooves|wings?|beak|tail|trunk|flippers?|whiskers|horns?|antlers|fins?|tentacles?|talons"


def adi_konan(ham: str, metin: str) -> str:
    """"His hand searches for the white fur" -> "the goat" (Himalaya otobüsü ve keçi, 2 Ocak): adını bizim koyduğumuz yan kişi ya da hayvanın tarifi de sahneye gelir; bot tarifi yalnız ada bakarak ekliyor."""
    from otonom_kareler import KAMERA
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    once, _, ham_ortak = _filmi(ham)
    if not yanlar or len(once) != len(sahneler) or len(sahneler) < 2:
        return metin
    for c, h in zip(sahneler, once):
        olay, eski = (" ".join(x for x in s if _olay_mi(x, o) and not KAMERA.search(x)) for s, o in ((c, ortak), (h, ham_ortak)))
        for a, t in yanlar.items():
            yalin = re.escape(re.sub(r"^(?:the|an?|his|her)\s+", "", a))
            if re.search(rf"\bthe\s+{yalin}\b(?!\s+(?:photo|portrait|statue|costume|mask))", olay, re.I) and not re.search(rf"\b{yalin}\b", eski, re.I) and not re.search(
                    rf"\b(?:thinks?|dreams?|thoughts?|memor\w+|photo\w*|portrait|pictures?|paintings?|statue|letters?|voice|waits?|waiting|miss(?:es|ing)|remember\w*|without|like|as)\s+(?:\w+\s+){{0,2}}?the\s+{yalin}\b", olay, re.I):
                _tarifi_gelsin(c, a, t, ortak)
    return " ||| ".join(" ".join(c) for c in sahneler)


def _sonra_gelir(sahneler: list[list[str]], c: list[str], yalin: str, ortak: set[str]) -> bool:
    """"Something bleats under the snow. The wolf digs ... both of them"; çoban ancak son sahnede kapıya çıkıyor (kurt ile kuzu, 2 Ocak): "both" denen ikinci, tarifi gelmemiş kuzudur, çoban değil."""
    from otonom_kim import _olay_mi

    sonra = sahneler[next(i for i, y in enumerate(sahneler) if y is c) + 1:]
    return any(re.search(rf"\b(?:an?\s+(?:[\w-]+\s+)?[\w-]+|the\s+(?:[\w-]+\s+)?{re.escape(yalin)})\s+(?:steps|comes|walks|runs|rushes|hurries|stumbles|appears|arrives|enters|emerges|bursts)\b", x, re.I)
               for y in sonra for x in y if _olay_mi(x, ortak))


def hayvan_da_kadrajda(metin: str) -> str:
    """"He slides one across the deck, and the thief claps with both flippers ... both of them whole in the frame" (Viking aşçı ve fok, 2 Ocak): filmin tek yan kişisi hayvansa ve kadraj ikisini de istiyorsa tarifi gelir.
    "All three" denen sahnede eksik olan hayvan, parçasıyla anılınca ("a rough tongue finds them") eklenir ve parçanın sahibi yazılır."""
    from otonom_denetci import _TUM_HAYVAN, _insan
    from otonom_kareler import KAMERA, _ad, canli_hayvan, cogul
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    hayvan = [a for a, t in yanlar.items() if canli_hayvan(t)]
    # "Huge paw prints lead into the trees ... both of them" (arıcının ikizleri ve ayı, 2 Ocak): kadrajdaki ikisi ikizlerdir, ayının yalnız izi vardır
    if len(sahneler) >= 2 and len(yanlar) == 1 and not _insan(sahneler[0][0]) and not cogul(sahneler[0][0]):
        # "Two heads bend over the same puddle ... The smaller one drinks first ... both of them" (yaşlı aslan ve tavşan, 2 Ocak): kahramanı da hayvan olan filmde
        (ad, tarif), bas = next(iter(yanlar.items())), sahneler[0][0]
        boy = [bool(re.search(r"\b(?:small|tiny|little|baby|thumb-sized)\b", x.split(" with ")[0], re.I)) for x in (bas, tarif)]
        for c in sahneler:
            olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
            metni, kadraj = " ".join(c[n] for n in olay), " ".join(x for x in c if KAMERA.search(x))
            burada = any(re.match(r"(?:Second|Third)\s+character:", x) for x in c)
            if burada or re.search(_YABANCI_BIRI, metni, re.I) or not re.search(r"\b(?:both|the\s+two)\s+of\s+them\b", kadraj, re.I) and not re.search(r"\bTwo\s+(?:heads|noses|tails|shadows)\b", metni):
                continue
            if not canli_hayvan(tarif) and _sonra_gelir(sahneler, c, re.sub(r"^(?:the|an?|his|her)\s+", "", ad), ortak):
                continue
            if boy[0] != boy[1]:
                kucuk, buyuk = (re.sub(r"^(?:the|an?|his|her)\s+", "", ad), _ad(bas))[::1 if boy[1] else -1]
                for n in olay:
                    c[n] = re.sub(r"\b(the)\s+(smaller|larger|bigger)\s+(?:one|animal|creature)\b", lambda m: f"{m[1]} {kucuk if m[2].lower() == 'smaller' else buyuk}", c[n], flags=re.I)
            _tarifi_gelsin(c, ad, tarif, ortak)
        return " ||| ".join(" ".join(c) for c in sahneler)
    if len(sahneler) < 2 or len(hayvan) != 1 or _insan(sahneler[0][0]) != 1:
        return metin
    ad, yalin = hayvan[0], re.sub(r"^(?:the|an?|his|her)\s+", "", hayvan[0])
    insanlar = [a for a in yanlar if a != ad]
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        metni, kadraj = " ".join(c[n] for n in olay), " ".join(x for x in c if KAMERA.search(x))
        # "one hand gripping the yak's blanket for balance" (manastıra tırmanan kadın, 2 Ocak): bot sahip ekini eşya sayıyor; tutulan yular, örtü ya da yele hayvanın üstündedir
        if re.search(rf"\b(?:the|his|her)\s+{re.escape(yalin)}['’]s\s+(?:[\w-]+\s+){{0,2}}?(?:{_HAYVAN_USTUNDE})\b", metni, re.I) and not re.search(r"\b(?:hangs?|folds?|washes|mends?|sews|packs?|finds?|empty|photo\w*|portrait|paintings?|drawing)\b", metni, re.I):
            _tarifi_gelsin(c, ad, yanlar[ad], ortak)
            continue
        if any(re.match(rf"(?:Second|Third)\s+character:\s+{re.escape(ad)}\b", x, re.I) for x in c) or any(y in _TUM_HAYVAN for y in re.findall(r"[a-z]+", metni.lower())) or re.search(_YABANCI_BIRI, metni, re.I):
            continue
        # "A rough tongue finds them": parçanın sahibi, filmin tek hayvanıdır
        parca = next(((n, m) for n in olay if (m := re.match(rf"An?\s+((?:[a-z-]+\s+){{1,2}})({_HAYVAN_PARCASI})\s+(?=[a-z]+s\b)", c[n])) and re.search(r"rough|wet|warm|soft|cold|pink|long|small|tiny|big|huge|furry|white|black|brown|gr[ae]y", m[1])), None)
        var = not any(re.search(rf"\b{re.escape(a.split()[-1])}\b", metni, re.I) for a in insanlar)
        if parca:
            n, m = parca
            c[n] = f"The {yalin}'s {m[1]}{m[2]} {c[n][m.end():]}"
            _tarifi_gelsin(c, ad, yanlar[ad], ortak)
        elif re.search(r"\b(?:both|the\s+two)\s+of\s+them\b", kadraj, re.I) and var and not any(re.match(r"(?:Second|Third)\s+character:", x) for x in c):
            _tarifi_gelsin(c, ad, yanlar[ad], ortak)
    return " ||| ".join(" ".join(c) for c in sahneler)


def artikelsiz_ikili(metin: str) -> str:
    """"Cook and thief look at each other" (Viking aşçı ve fok, 2 Ocak): artikelsiz iki ad kişi sayılmıyordu."""
    from otonom_denetci import _MESLEK
    from otonom_kim import _LAKAP_ADI, _filmi, _olay_mi, tam_adi

    sahneler, yanlar, ortak = _filmi(metin)
    adlar = "|".join(re.escape(a.split()[-1]) for a in (*yanlar, tam_adi(sahneler[0][0]), "-") if a)
    for c in sahneler:
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak)]:
            if (m := re.match(r"([A-Z][a-z]+)\s+and\s+([a-z]+)(?=\s+[a-z]+\b)", c[n])) and all(re.fullmatch(rf"(?:{_MESLEK}|{_LAKAP_ADI}|{adlar}|man|woman|boy|girl|child|father|mother|son|daughter|master|pupil)", y, re.I) for y in m.groups()):
                c[n] = f"The {m[1].lower()} and the {m[2]}{c[n][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


_GELIR = r"(?:comes?|appears?|enters?|arrives?|steps?|walks?|runs?|rushes|approaches|emerges|stumbles|climbs|bursts|knocks|rides|waits?|watches|stands?\s+(?:in\s+the\s+door|at\s+the\s+door|behind|outside)|sits?\s+(?:next|beside|down|across|opposite))"


def uzaktan_gorunen(metin: str) -> str:
    """"Up in the tower a small girl swings a lamp back and forth" (fener bekçisinin kızı, 2 Ocak): yazar kahramanı uzaktan "a small girl" diye anınca başka bir kız sanılıyor, kişi soruları düşüyordu. Sahnede kahraman başka
    sözle geçmiyorsa, yaşı ve cinsi uyan yan kişi de yoksa ve "gelen" biri değilse odur."""
    from otonom_denetci import adindan_cinsi
    from otonom_kareler import KAMERA
    from otonom_kim import _filmi, _olay_mi, _yasi_kac, tam_adi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or not kisiler or kisiler[0][0]:
        return metin
    bas = sahneler[0][0]
    ozel = [m[1] for m in [re.search(r"\bnamed\s+(?:(?:Mr|Mrs|Ms|Dr)\.\s+)?([A-ZÇĞİÖŞÜ][\w'’-]+)", bas)] if m]

    def uyar(ad: str, sifat: str, cins: str, tarif: str) -> bool:
        yas = _yasi_kac(tarif)
        return cins in ({"girl": "D", "woman": "D", "lady": "D", "boy": "E", "man": "E"}.get(ad, cins), "") and (yas <= 17 if ad in ("girl", "boy", "child") else yas >= 16) and (
            yas >= 55 if re.search(r"\b(?:old|elderly)\b", sifat) else yas <= 35 if re.search(r"\byoung\b", sifat) else True)

    for c in sahneler[1:]:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        metni = " ".join(c[n] for n in olay)
        if re.search(rf"\b(?:the|his|her)\s+(?:[\w-]+\s+)?{re.escape(tam_adi(bas).split()[-1])}\b", metni, re.I) or any(re.search(rf"\b{re.escape(y)}\b", metni) for y in ozel):
            continue
        bulunan = [(n, m) for n in olay for m in re.finditer(rf"\b(an?)\s+(?P<sifat>(?:small|little|tiny|old|elderly|young|lone|lonely|single|solitary)\s+(?:old\s+|young\s+)?)(?P<ad>girl|boy|man|woman|child|lady)\b(?=\s+(?!(?:with|in|who|whose|of|from|and)\b)(?!{_GELIR}\b)[a-z]+s\b)", c[n], re.I)]
        if len(bulunan) != 1 or len(re.findall(r"\b(?:he|she)\b", metni[:metni.find(c[bulunan[0][0]])], re.I)):
            continue
        n, m = bulunan[0]
        uyan = [k for k in kisiler if uyar(m["ad"].lower(), m["sifat"].lower(), k[2] or {"man": "E", "boy": "E", "woman": "D", "girl": "D"}.get(adindan_cinsi(k[3]), ""), k[3])]
        if len(uyan) == 1 and not uyan[0][0]:
            c[n] = f"{c[n][:m.start()]}{'The' if m.start() == 0 else 'the'} {uyan[0][1]}{c[n][m.end():]}"
    return " ||| ".join(" ".join(c) for c in sahneler)


def esya_canlanan(metin: str) -> str:
    """"Two hundred wings explode into the red sky. ||| One comes back, circles twice and lands on her head" (Mardinli kuşçu): ana eşya bir kuşsa dönen odur. "The truck has a third passenger, tied to the grille" (çöp kamyonu ve
    oyuncak ayı, 2 Ocak): bağlanan bir insan çiziliyordu; filmin oyuncağıdır."""
    from otonom_denetci import _TUM_HAYVAN
    from otonom_kareler import KAMERA
    from otonom_kim import _filmi, _olay_mi

    esyalar = {m[0] for m in re.finditer(r"\bKey object:\s+[^.!?|]+[.!?]", metin)}
    if len(esyalar) != 1 or not (ad := re.match(r"Key object:\s+(?:the|an?|his|her)\s+([^,.!?|]+)", tarif := next(iter(esyalar)), re.I)):
        return metin
    ad = ad[1].strip()
    kus, oyuncak = ad.split()[-1].lower() in _TUM_HAYVAN, bool(re.search(r"\b(?:teddy|doll|toy|puppet|figure|figurine|mannequin|scarecrow|dummy|plush|snowman|gnome)\b", tarif, re.I))
    kus = kus and not oyuncak          # "the teddy bear"
    if not (kus or oyuncak):
        return metin
    sahneler, _, ortak = _filmi(metin)
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        metni = " ".join(c[n] for n in olay)
        if not olay or re.search(rf"\b{re.escape(ad.split()[-1])}\b", metni, re.I):
            continue
        for n in olay:
            yeni = c[n]
            if kus and n == olay[0]:
                yeni = re.sub(r"^One(?=\s+(?:comes|returns|flies|lands|circles|turns|stays|flutters|glides|dives)\b)", f"The {ad}", yeni)
            elif oyuncak:
                yeni = re.sub(r"\ba\s+(?:third|fourth|new|extra|silent)\s+(?:passenger|colleague|crew\s+member|guest|companion|member|friend)\b(?=\s*,?\s+(?:tied|strapped|sitting|hanging|buckled|fastened|propped|wedged|attached)\b)", f"the {ad}", yeni, flags=re.I)
            if yeni != c[n]:
                c[n] = yeni
                if not any(x.startswith("Key object:") for x in c):
                    c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), tarif)
                break
    return " ||| ".join(" ".join(c) for c in sahneler)


_KOPAN_SEY = r"ropes?|strings?|threads?|cords?|wires?|cables?|chains?|branch|ladder|ice|plank|rail|railing|bridge|strap|belt|needle|blade|glass|vase|cup|bulb|shelf|pipe|dam|hose"


def onceki_kopan(metin: str) -> str:
    """"He has never trusted that rope. ||| It snaps" (güçlü adam ve ip cambazı, 2 Ocak): sahne "it" ile başlıyor, kopan ip kareye yazılmıyordu."""
    from otonom_kareler import KAMERA
    from otonom_kim import _filmi, _olay_mi

    sahneler, _, ortak = _filmi(metin)
    once = ""
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak) and not KAMERA.search(x)]
        if olay and (m := re.match(r"It(?=\s+(?:\w+ly\s+)?(?:snaps|breaks|tears|cracks|shatters|bursts|splits|rips|collapses|gives\s+way)\b)", c[olay[0]])) and (o := re.search(rf"\b(?:the|that|this|his|her|their|an?)\s+(?:[\w-]+\s+){{0,2}}?({_KOPAN_SEY})\b[^,;]*[.!]$", once, re.I)):
            c[olay[0]] = f"The {o[1].lower()}{c[olay[0]][m.end():]}" if not re.search(r"[^s]s$", o[1]) or o[1].lower() == "glass" else c[olay[0]]
        once = c[olay[-1]] if olay else once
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


def buyugun_evladi(metin: str) -> str:
    """"The mother presses a knife into her daughter's palm" (dalgıç kadın ve annesi, 2 Ocak): annenin kızı filmin kahramanıdır; kareye üçüncü bir kadın giriyordu."""
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or len(kisiler) != 2 or kisiler[0][0] or kisiler[0][2] not in ("E", "D"):
        return metin
    ad, buyuk = kisiler[0][1], kisiler[1][1].split()[-1].lower()
    evlat = [e for e, sozler in _BUYUGU.items() if e in (("son", "grandson", "nephew") if kisiler[0][2] == "E" else ("daughter", "granddaughter", "niece")) and re.fullmatch("|".join(sozler), buyuk)]
    if len(evlat) != 1 or re.search(rf"\b{evlat[0]}$", ad) or any(re.search(rf"\b{evlat[0]}\b", t, re.I) for t in yanlar.values()):
        return metin
    kalip = re.compile(rf"\b(?:his|her)\s+(?:own\s+)?(?:(?:only|little|grown|young|eldest|youngest)\s+)?{evlat[0]}\b(?!\s+(?:and|once|had|used)\b)", re.I)
    for c in sahneler:
        for n in [n for n, x in enumerate(c) if _olay_mi(x, ortak) and re.match(rf"The\s+(?:old\s+)?{re.escape(kisiler[1][1])}\b(?!['’])", x, re.I)]:
            c[n] = kalip.sub(f"the {ad}", c[n], count=1) if not re.search(rf"\bthe\s+{re.escape(ad)}\b", c[n], re.I) else c[n]
    return " ||| ".join(" ".join(c) for c in sahneler)


_KABI = r"cylinder|jar|pot|flowerpot|planter|teacup|cup|mug|basin|barrel|eggshell|ramekin|saucer|dish|skillet|box|case|bottle|vase|bowl|dome|vial|tube|capsule|flask|tin|crate|basket|cage|chest|pouch|bag|sack|bucket|tank|glass"


_FIGUR = (r"ballerina|dancer|angel|sailor|soldier|knight|horseman|rider|king|queen|prince|princess|sultan|shepherd|saint|mermaid|bride|groom|skater|fisherman|clown|acrobat|goddess|couple|lady|girl|boy|man|woman")


def esyadaki_figur(metin: str) -> str:
    """"the music box, a small walnut music box with a tiny brass ballerina on the lid ... The ballerina turns" (müzik kutusunu onaran usta, 2 Ocak): dönen kutunun üstündeki figürdür, kareye gerçek bir balerin giriyor,
    kişi ve el soruları susuyordu."""
    from otonom_kareler import _DISIL, _ERIL
    from otonom_kim import _filmi, _olay_mi

    tarifler = {m[0] for m in re.finditer(r"\bKey object:\s+[^.!?|]+[.!?]", metin)}
    if len(tarifler) != 1:
        return metin
    tarif = next(iter(tarifler))
    m = re.match(rf"Key object:\s+(?:the|an?|his|her)\s+([^,]+),[^.]*?\bwith\s+[^.]*?\ban?\s+((?:(?!with\b|and\b)[a-z-]+\s+){{0,3}}?)({_FIGUR})\s+(?:\w+ing\s+)?(?:on|inside|in|at|under|beneath)\b", tarif, re.I)
    sahneler, yanlar, ortak = _filmi(metin)
    if not m or re.search(rf"\b{m[3]}s?\b", " ".join([m[1], *yanlar.values(), *(x for x in sahneler[0] if not _olay_mi(x, ortak) and x != tarif)]), re.I):
        return metin
    figur = re.compile(rf"\b(the)\s+(?:(?:little|small|tiny|{'|'.join(map(re.escape, m[2].lower().split())) or 'brass'})\s+)*{m[3]}\b(?!-|['’]|\s+(?:on|of|inside|in\s+the|from|who|with)\b)", re.I)
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        n = next((n for n in olay if figur.search(c[n])), None)
        if n is not None:
            c[n] = figur.sub(lambda y: f"{y[1]} {m[2].lower()}{m[3].lower()} on the {m[1].strip()}", c[n], count=1)
            # "The ballerina turns, her shadow circling slowly": ustanın değil figürün gölgesi
            kadin = bool(re.fullmatch(r"ballerina|dancer|queen|princess|mermaid|bride|goddess|lady|girl|woman", m[3], re.I))
            if (_ERIL if kadin else _DISIL).search(sahneler[0][0]):
                onun = re.compile(r"\bher\b" if kadin else r"\bhis\b", re.I)
                on, _, arka = c[n].partition(f"{m[3].lower()} on the {m[1].strip()}")
                c[n] = f"{on}{m[3].lower()} on the {m[1].strip()}{onun.sub('its', arka)}"
            if tarif not in c:
                c.insert(olay[0], tarif)
    return " ||| ".join(" ".join(c) for c in sahneler)


def emeklinin_adi(metin: str) -> str:
    """"A retired tram driver of seventy-eight ... The pensioner polishes the bell" (109. tur, 2 Ocak): filmin tek kişisi kendisidir."""
    from otonom_denetci import _insan
    from otonom_kareler import _ad
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    bas = sahneler[0][0]
    if yanlar or not re.search(r"\b(?:retired|former)\b", bas, re.I) or _insan(bas) != 1:
        return metin
    sozler = [y for y in ("pensioner", "retiree", "old-timer", *(("motorman",) if re.search(r"\b(?:tram|streetcar)\b", bas) else ())) if not re.search(rf"\b(?:an?|another|two)\s+(?:[\w-]+\s+)?{y}s?\b|\b{y}s\b", metin, re.I)]
    for c in sahneler if sozler else ():
        c[:] = [re.sub(rf"\b(the)\s+(?:old\s+|retired\s+)?(?:{'|'.join(sozler)})\b", rf"\1 {_ad(bas)}", x, flags=re.I) if _olay_mi(x, ortak) else x for x in c]
    return " ||| ".join(" ".join(c) for c in sahneler)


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
    c.insert(next(j for j, z in enumerate(c) if _olay_mi(z, ortak)), f"{'Third' if var and var[0][:3].lower() == 'sec' else 'Second'} character: {tarif}")
    return True


def sahibi_gorunen(metin: str) -> str:
    """"The senator's anger drains away. He kneels beside them" (mozaik ustası, köle kız ve senatör, 2 Ocak): yalnız öfkesi, gülüşü ya da çizmesi anılan kişi sahneye yazılmıyordu; ardından gelen "he" de odur."""
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or not kisiler:
        return metin
    for a, ad, cins, t in [k for k in kisiler if k[0]]:
        # "the key that swings from the drummer's belt" (kürekçi köle, 2 Ocak): kemer havada durmaz, sahibi de karededir
        kalip = re.compile(rf"(?:.*\b(?:from|on|around|onto|into|in|at|over|against)\s+the\s+{re.escape(ad)}['’]s\s+(?:[\w-]+\s+)?(?:belt|neck|waist|hands?|wrist|shoulders?|back|lap|pocket|arms?|chest|head)\b|^The\s+{re.escape(ad)}['’]s\s+(?:[\w-]+\s+){{0,2}}?(?:{_GORUNEN_YERI}|(?:\w+\s+)?shadow\s+(?:falls|slides|moves|creeps|stretches|spills|lands|settles|passes)\s+(?:across|over|on|onto))\b)", re.I)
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
                # "A street child named Tomi ... The boy climbs onto the old man's shoulders" (fenerci, 2 Ocak): oğlan, tarifinde yalnız "child" yazan kahramandır
                if len(uyan) == 1 and not uyan[0][0] and re.search(r"(?:child|kid|orphan|urchin|waif)$", uyan[0][1]) and m[3].lower() in ("boy", "girl", "lad"):
                    c[n] = f"{c[n][:m.start()]}{m[1]} {uyan[0][1]}{c[n][m.end():]}"
                    continue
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


# Tarifinde olmayan, olayda birdenbire beliren giysi (143. tur, 2 Ocak): 1.030 filmin 50'sinde kişi şapkasını ya da eldivenini son sahnede çıkarıyor, öncekilerde başı açık çiziliyordu.
# (ad, tarifte varsa yazılmayan eşleri, rengi yazılan hâli)
_USTUNDEKI = ((r"glasses|spectacles", r"glasses|spectacles|goggles|monocle|visor|sunglasses"), (r"hat|cap", r"\w*hat|\w*cap|helmet|hood|beret|turban|\w*scarf|crown|veil|fez|beanie|bonnet|wig|kerchief|bandana|headdress|tiara|visor"),
              (r"gloves?", r"gloves?|mittens?|gauntlets?|(?:space|diving|hazmat|beekeep\w+)[\s-]*suit"), (r"scarf", r"\w*scarf|shawl|kerchief|bandana"), (r"apron", r"apron"))
_GIYSI_CINSI = r"straw|felt|wool|woolen|woollen|knitted|leather|fur|rubber|work|flat|peaked|top|bowler|round|thick|thin|reading|wire-rimmed|horn-rimmed|wide-brimmed|black|white|brown|grey|gray|red|blue|green|yellow|orange|purple|navy"
_USTUNDE = (r"(?:\b(?:takes?|pulls?|tears?|bites?|slips?|yanks?|peels?|whips?|sweeps?)\s+off|\b(?:removes?|tips|lifts|raises|doffs|adjusts|straightens|tilts|loosens|unwinds|unties|unwraps|wipes|polishes|loses|cleans|pushes|pulls|tugs(?:\s+at)?|touches|clutches|grips))\s+%s\b(?!\s+(?:on\b|out\b|from\b|over\s+the\s+pole))|"
            r"\b(?:grabs|snatches|steals|knocks|blows|tears|plucks|nips)\s+(?:at\s+)?%s\b|^%s\s+(?:\w+ly\s+)?(?:flies|falls|slides?|slips?|sails|blows|tumbles|rolls|fogs?|glints?|flash(?:es)?|mists?|gleams?|shines?|tilts|is\s+(?:gone|crooked|soaked|white\s+with))\b|"
            r"\b(?:lands?|settles?|drips?|drums?|patters?|falls?|melts?|perches?|gathers?|nibbles?|beads?|hits?|covers?|coats?|freezes?|shines?|glints?)\s+(?:\w+\s+)?(?:(?:on|onto|off|from|in|at)\s+)?(?:the\s+(?:brim|edge|lenses|rim|top)\s+of\s+)?%s\b(?!\s+(?:on|lying)\s+the\b)|"
            r"\b(?:under|beneath|behind|over\s+the\s+rims?\s+of|brim\s+of|corner\s+of|hem\s+of|edge\s+of|lenses\s+of)\s+%s\b|\bwipes?\s+(?:(?:his|her|the\s+[a-z]+['’]s)\s+(?:[\w-]+\s+){0,2}?[a-z]+|it|them)\s+(?:with|on|in)\s+%s\b")


_KALAN_ESYA = (r"apron|scarf|shawl|cardigan|coat|hat|ring|cup|teacup|mug|chair|armchair|photo(?:graph)?|dress|letter|recipe|handkerchief|comb|purse|handbag|pillow|blanket|umbrella|notebook|diary|necklace|bracelet|brooch|sweater|nightgown|robe|"
               r"jacket|cap|pipe|cane|watch|guitar|violin|cookbook|hairbrush|rocking\s+chair")


def olmayanin_esyasi(metin: str) -> str:
    """"He has tied her flowered apron over his cardigan" (eşi ölen yaşlı adam, 2 Ocak): filmde hiç kadın yokken "her" kareye bir kadın sokuyor, kişi ve el sorularını düşürüyordu; eşya kalır, sahibi yazılmaz."""
    from otonom_denetci import _insan
    from otonom_kareler import canli_hayvan
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = _kisileri(sahneler, yanlar, ortak)
    if len(sahneler) < 2 or not kisiler or any(k[2] not in ("E", "D") or _insan(k[3]) != 1 for k in kisiler) or len({k[2] for k in kisiler}) != 1 or any(canli_hayvan(t) for t in yanlar.values()):
        return metin
    iye, o = ("her", r"she|hers?(?:elf)?") if kisiler[0][2] == "E" else ("his", r"he|him(?:self)?")
    olay = " ".join(x for c in sahneler for x in c if _olay_mi(x, ortak))
    kalip = re.compile(rf"\b{iye}\s+((?:(?!own\b)[a-z-]+\s+){{0,2}}?(?:{_KALAN_ESYA}))\b(?!['’-])", re.I)
    if re.search(rf"\b(?:{o})\b", kalip.sub("", olay), re.I):          # "She waves from the gate": filmde gerçekten biri var
        return metin
    for c in sahneler:
        c[:] = [kalip.sub(lambda m: f"{'A' if m[0][0].isupper() else 'a'}{'n' if m[1][0].lower() in 'aeiou' else ''} {m[1]}", x) if _olay_mi(x, ortak) else x for x in c]
    return " ||| ".join(" ".join(c) for c in sahneler)


def tarife_yazilan(metin: str) -> str:
    """"Her glasses fog" (tohum deposundaki bilim insanı), "The driver takes off his cap" (minibüsçü, 2 Ocak): kişinin üstünde olduğu olaydan belli olan gözlük, şapka, eldiven, atkı ve önlük tarifine
    de yazılır; yoksa yalnız o sahnede beliriyor, kişi sahneden sahneye değişiyordu."""
    from otonom_denetci import _insan
    from otonom_kareler import canli_hayvan
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    if len(sahneler) < 2 or not re.search(r"\b(?:his|her|an?)\s+(?:[\w-]+\s+){0,2}?(?:glasses|spectacles|hat|cap|gloves?|scarf|apron|shawl)\b", metin, re.I):
        return metin
    kisiler = [y for y in _kisileri(sahneler, yanlar, ortak) if y[2] in ("E", "D") and _insan(y[3]) == 1 and not canli_hayvan(y[3])]
    # "He has tied a flowered apron over his cardigan" (yaşlı adam ve omlet, 2 Ocak): film önlüklü başlıyor, sonraki sahnelerde önlük yoktu
    for n, x in enumerate(sahneler[0]):
        m = _olay_mi(x, ortak) and re.match(r"(He|She|The\s+(?:[\w-]+\s+)?[\w-]+)\s+(?:has\s+(?:tied|put\s+on|pulled\s+on|wrapped|slipped\s+on)|wears|is\s+wearing)\s+(an?\s+(?:[a-z-]+\s+){0,2}?(?:apron|scarf|shawl|hat|cap))\b", x)
        sahibi = [y for y in kisiler if (y[2] == ("E" if m[1] == "He" else "D") if m[1] in ("He", "She") else m[1].lower().split()[-1] == y[1].split()[-1])] if m else []
        if len(sahibi) == 1 and not re.search(rf"\b{m[2].split()[-1]}\b", sahibi[0][3], re.I) and len(re.findall(r"\bwearing\b", sahibi[0][3])) == 1 and not re.search(r"\b(?:takes?|pulls?|unties)\s+off|\bunties\b", " ".join(sahneler[0][n:]), re.I):
            tarif, yeni = sahibi[0][3], re.sub(r"\bwearing\s+", lambda b: f"{b[0]}{m[2]}, ", sahibi[0][3], count=1)
            for c in sahneler:
                c[:] = [z.replace(tarif, yeni) if z == tarif or re.match(r"(?:Second|Third)\s+character:", z) else z for z in c]
            kisiler = [(a, b, g, yeni if t == tarif else t) for a, b, g, t in kisiler]
    esya = " ".join(re.findall(r"Key object:\s+[^.!?|]+", metin))
    for ad, esleri in _USTUNDEKI:
        ilk = next(((i, x, m) for i, c in enumerate(sahneler) for x in c if _olay_mi(x, ortak) and (m := re.search(rf"\b(?P<belirtec>his|her|the|an?|[a-z]+['’]s)\s+(?:own\s+)?(?P<cins>(?:[a-z-]+\s+){{0,2}}?)(?P<ad>{ad})\b(?!['’-])", x, re.I))), None)
        if not ilk or ilk[2]["belirtec"].lower() not in ("his", "her") or re.search(rf"\b(?:{ad})\b", esya, re.I):
            continue
        i, x, m = ilk
        # Önceki sahnede çıplak elle iş gören kişinin eldiveni yoktu, sonradan giymiştir
        if re.search({"gl": r"\bbare\s+(?:hands?|fingers?|palms?)\b|\bfinger(?:nails?|tips?)\b", "ha": r"\bbare(?:headed|\s+head)\b", "ca": r"\bbare(?:headed|\s+head)\b"}.get(m["ad"][:2].lower() if not m["ad"].lower().startswith("glass") else "", r"(?!)"),
                     " ".join(z for c in sahneler[:i] for z in c if _olay_mi(z, ortak)), re.I):
            continue
        if not re.search(_USTUNDE.replace("%s", rf"(?:his|her)\s+(?:own\s+)?(?:[a-z-]+\s+){{0,2}}?(?:{ad})"), x, re.I):
            continue
        cins, sahnesi = "E" if m["belirtec"].lower() == "his" else "D", " ".join(sahneler[i])
        orada = [y for y in kisiler if y[2] == cins and (not y[0] or re.search(rf"\b{re.escape(y[1])}\b", sahnesi, re.I))]
        ozne = next((y for y in kisiler if re.match(rf"(?:The|An?)\s+(?:old\s+|young\s+)?(?:{re.escape(y[1])}|{re.escape(y[1].split()[-1])})\s", x)), None)
        if ozne and ozne[2] == cins and not re.search(r"\b(?:grabs|snatches|steals|knocks|plucks)\b", x):
            sahibi = ozne
        elif len(orada) == 1 and orada[0] is not ozne:
            sahibi = orada[0]
        else:
            continue
        tarif = sahibi[3]
        # "The boy clutches his apron": önlüklü madencininkine yapışmıştır, çocuğunki değildir
        if re.search(r"\b(?:clutch|grab|grip|hold|tug|pull|cling|catch|seiz|grasp)\w*\b", x) and any(y[3] != tarif and y[2] == cins and re.search(rf"\b(?:{esleri})\b", y[3], re.I) for y in kisiler):
            continue
        if re.search(rf"\b(?:{esleri})\b", tarif, re.I) or len(re.findall(r"\bwearing\b", tarif)) != 1:
            continue
        soz, resmi = " ".join(z for z in m["cins"].lower().split() if re.fullmatch(_GIYSI_CINSI, z)), re.search(r"\b(?:uniform|driver|conductor|officer|captain|soldier|guard|police\w*|pilot|postman|station\s*master|chauffeur|sailor)\b", tarif, re.I)
        uniforma = re.search(r"\b((?:dark\s+|light\s+|olive\s+)?(?:khaki|gr[ae]y|green|brown|black|white|blue|navy|red))\s+uniform\b(?!\s+shirt)", tarif, re.I)       # haki üniformaya lacivert şapka yakışmaz
        renkli = re.search(r"black|white|brown|gr[ae]y|red|blue|green|yellow|orange|purple|navy", soz)
        giysi = {"glasses": f"{soz or 'thin-framed'} glasses", "spectacles": f"{soz or 'thin-framed'} spectacles", "hat": f"a {soz if renkli else f'brown {soz}' if soz else 'brown felt'} hat",
                 "cap": f"a {soz if renkli else f'dark grey {soz}' if soz else (uniforma[1].lower() if uniforma else 'dark blue') + ' peaked' if resmi else 'dark grey wool'} cap", "scarf": f"a {soz if renkli else f'grey {soz}' if soz else 'plain grey'} scarf",
                 "apron": f"a {soz if renkli else 'brown leather' if 'leather' in soz else 'plain white'} apron"}.get(m["ad"].lower(), f"{soz if renkli else f'brown {soz}' if 'leather' in soz else f'yellow {soz}' if 'rubber' in soz else f'dark grey {soz}' if soz else 'dark grey'} gloves")
        yeni = re.sub(r"\bwearing\s+", lambda b: f"{b[0]}{giysi}, ", tarif, count=1)
        for c in sahneler:
            c[:] = [z.replace(tarif, yeni) if z == tarif or re.match(r"(?:Second|Third)\s+character:", z) else z for z in c]
        kisiler = [(a, b, g, yeni if t == tarif else t) for a, b, g, t in kisiler]
    return " ||| ".join(" ".join(c) for c in sahneler)


def kilidin_kapisi(metin: str) -> str:
    """"She wrenches the bronze key in the ancient lock. ||| The doorway grinds open" (çöldeki tapınak, 2 Ocak, yerel çizim): kapısı anılmayan kilit karede yoktu, anahtar iki kişinin arasında havada döndü.
    Filmde bir kapı geçiyorsa kilit onundur; kilitli sandığı, kutusu, kasası olan filme dokunulmaz."""
    from otonom_kim import _filmi, _olay_mi

    sahneler, _, ortak = _filmi(metin)
    kapi = re.search(r"\b(door|gate|hatch|trapdoor)(?:way)?\b", metin, re.I)
    if not kapi or re.search(r"\b(?:chests?|box|boxes|trunk|padlock|handcuffs|safe|vault|cage|lockers?|cabinet|drawer|casket|diary|book|suitcase|case|car|bicycle|shackles?|collar)\b", metin, re.I):
        return metin
    for c in sahneler:
        olay = [n for n, x in enumerate(c) if _olay_mi(x, ortak)]
        if any(re.search(r"\b(?:door|gate|hatch|trapdoor)", c[n], re.I) for n in olay):
            continue
        for n in olay:
            yeni = re.sub(r"\b((?:in|into|inside|to)\s+the\s+(?:[a-z]+\s+)?(?:lock|keyhole))\b(?!\s+(?:of|on|in)\b|['’-])", rf"\1 of the heavy closed {kapi[1].lower()}", c[n], count=1, flags=re.I)
            if yeni != c[n]:
                c[n] = yeni
                break
    return " ||| ".join(" ".join(c) for c in sahneler)


_GECMISTE = re.compile(r"(?:\s+of\s+something)?\s+(?:(?:that|which)\s+)?(?:his|her|their)\s+(?:late\s+|dead\s+|own\s+)?(mother|father|grandmother|grandfather|wife|husband|brother|sister|teacher|son|daughter|mom|dad)\s+"
                       r"(?:once\s+|always\s+|had\s+|used\s+to\s+|never\s+)*(?:hummed|sang|sung|made|taught|gave|left|wrote|written|built|sewed|sewn|knitted|baked|loved|played|carved|wore|worn|told|bought|painted|planted|hum|sing|make|play|tell|wear|bake)\b"
                       r"(?:\s+(?:him|her|them|behind|for\s+(?:him|her|them)))?(?=\s*(?:[.,;!]|$)|\s+(?:and|as|while|when|until)\b)", re.I)


def gecmisteki_kisi(metin: str) -> str:
    """"She plays three notes of something her mother hummed" (arp onaran İrlandalı nine, 2 Ocak): eskiden mırıldanan anne karede değildir, adı geçince yanına bir kadın çiziliyor ve kişi sorusu düşüyordu."""
    from otonom_kim import _filmi, _olay_mi

    sahneler, yanlar, ortak = _filmi(metin)
    kisiler = " ".join([sahneler[0][0].split(",")[0], *yanlar]).lower()
    for c in sahneler:
        for n, x in enumerate(c):
            if _olay_mi(x, ortak):
                c[n] = _GECMISTE.sub(lambda m: m[0] if re.search(rf"\b{m[1].lower()}\b", kisiler) else "", x)
    return " ||| ".join(" ".join(c) for c in sahneler)
