#!/usr/bin/env python3
"""Kandinsky 6.0 Pro Distill (29B, MIT) ile sahne parçaları. Üretimin varsayılan modeli; MERT_VIDEO_MODEL=wan Wan 2.2'ye döner.

A40'ta aynı kareler ve tohumla Wan'a karşı ölçüldü (24 Aralık): koşu gerçek hızda, beden ve yüz dağılmıyor; parça başına ~500 sn,
kartta tepe 44 GB, 480x864 çizim. Tam deneme videosunda da öyle: aynı kareden Wan'da iskelenin taşları eridi, koşan adamın yüzü
değişti ve halat çekilmedi; Kandinsky'de üçü de sağlamdı.
Kendi ürettiği ses videoya girmez, parçanın yanına <parça>.ses.wav olarak yazılır: söz, müzik ve ortam sesi otonom_audio'nun
mikserinden gelir.

uret() üretim hattında çalışır; bu dosyayı --isler ile Kandinsky'nin kendi python'u çalıştırır ve model bir kez yüklenir.
Kurulum: runpod/kandinsky_kurulum.sh. Üretim hiçbir şey indirmez; kurulu değilse ya da kart küçükse iş Wan ile sürer.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DIZIN = os.environ.get("KANDINSKY_DIZIN", "/workspace/apps/kandinsky-6")
EV = os.environ.get("KANDINSKY_HOME", "/workspace/hf/kandinsky")
ORTAM = {"KANDINSKY_HOME": EV, "HF_HOME": "/workspace/hf", "TORCHINDUCTOR_CACHE_DIR": "/workspace/cache/inductor_kandinsky"}
AYAR = tuple((os.environ.get("MERT_KANDINSKY_AYAR") or "rtx-4090,pro-distill,int8").split(","))     # başkasını yalnız kalite_kiyas verir
# Resimden video için eğitilen yol. Varsayılanında damıtılmış model resmi yok sayıp metinden çizer.
RESIM_YOLU = "tail_cond_first_frame"
# Kandinsky zaten gerçek hızda oynar. Wan için yazılan "kamera eylemle gider" sözü onda kamerayı gezdirip mekânı yeniden çizdiriyordu.
# Bu sözde eşya adı geçmez: "every building, door and object" yazınca boş buğday tarlasının iki kenarından evler girdi. Söz çıkıp
# dünya tarifi tam yazılınca aynı kare ve tohumla ev kalmadı (25 Aralık).
MEKAN = " The place never changes: everything in the background stays exactly where it is and looks the same from start to end."
# O sahnede kapı açılıyor, taş kayıyor, köprü çöküyorsa bu söz olayın tersini söylüyordu: omuzla itilen kapı iki sahnede de, boşalan kiriş son sahnede hiç
# kıpırdamadı (1 Ocak, cy4ya4ut; 31 Aralık, b5t229ac). Kıpırdayan şey ayrı tutulur; adı olayda zaten geçtiği için kareye yeni eşya girmez.
OYNAYAN = " The place never changes: only the {}, everything else in the background stays exactly where it is and looks the same from start to end."
# İlk kare kapıyı açılmış çizmiş olabilir ("The gate now stands ajar, revealing ...": cy4ya4ut'un son karesi): orada yeniden açılması istenmez, yalnız sabit sayılmaz
AYRI = " The place never changes: everything in the background except the {} stays exactly where it is and looks the same from start to end."
_ACILMIS = re.compile(r"\b(?:reveal(?:s|ing)?|expos(?:es|ing)|(?:stands?|is|are|now|lies|hangs?) (?:now |slightly |half[- ]|wide )?(?:open|ajar)|(?:through|past|into) the (?:now[- ]|half[- ])?open)\b", re.I)
_KAPI = r"(?:gates?|doors?|hatch(?:es)?|trapdoors?|shutters?|windows?|drawbridge|portcullis|curtains)"
_YAPI = (rf"(?:{_KAPI}|boulders?|rocks?|stones?|slabs?|walls?|ceiling|roof|bridge|pillars?|columns?|beams?|planks?|logs?|trees?|branch(?:es)?|ice|cliff|ledge|scaffold(?:ing)?|fence|statues?|tower|lighthouse|house|building|"
         r"barricade|panel|vault|portal|dam)")
_OYNAR = re.compile(rf"(?<![\w’'-])(?<!storm )(?<!dust )(?<!sand )(?<!fire )(?<!water )({_YAPI}) (?:(?:now|then|\w+ly) )?(?:(?:groan|creak|rumble)s? and )?((?:(?:begins?|starts?) to )?(?:(?:shudder|swing|open|move|slide|shift|crack|crumble|collapse|fall|budge|split|burst|shatter|roll|"
                    r"rise|tilt|topple|part|snap|break|splinter|close|slam|shake|tremble|vibrate|rattle|cave)s?|gives? way)(?: (?:open|aside|apart|away|inward|outward|shut|loose|down|upward|slightly|slowly))?)(?![\w’'-])", re.I)
_OYNATIR = re.compile(rf"\b(?:(?:opens?|closes|shuts|slams|unlatches|unbars) (?:the|an?|his|her|their) (?:[\w’'-]+ ){{0,4}}?({_KAPI})(?![\w’'-]| (?:handle|knob|frame|lock|latch|lever))|"
                      rf"(?:push|pull|shove|heave|force|prie|pry|drag|roll|swing|slide|kick|lift|haul|wrench|lever|throw|crank|winch)(?:s|es)? (?:the|an?|his|her|their) (?:[\w’'-]+ ){{0,4}}({_YAPI}) (?:of the \w+ )?(?:\w+ly |wide |halfway )?(?:open|shut|aside|apart|away|back|over|up|upward|upright|down|loose|closed)\b)", re.I)
_ISIK = re.compile(r"\b(?:lights?|lamps?|lanterns?|flames?|candles?|bulbs?|torch(?:es)?|sunlight|moonlight) (?:\w+ly |then |now |finally )?(?:(?:begins?|starts?) to )?(?:go(?:es)? (?:out|on)|turns? o(?:n|ff)|comes? on|flickers? (?:on|out|off)(?! (?:the|his|her|an?)\b)|dies?|fades?|dims?|"
                   r"brightens?|flares?|spreads?|floods?|fills?)\b", re.I)
# Her klip net başlayıp hareket edince kenarlarının yarısını yitiriyordu (Çakıl: 83'ten 34'e, 26 Aralık). Beden parçası adı geçmez: olmayan
# eli çizdirmesin.
NET = " Every movement stays crisp and finely detailed from frame to frame."
# Sırttan çizilen ilk karede yüz yoktur, model tarifteki gözü sakalı göstermek için kahramanı kameraya döndürüyordu: omuz üstü üç sahnenin
# üçünde oldu, birinde dönen yüz uyduruldu ve başka bir adam çıktı (25 Aralık, 3fx2t8g5 ve 2tzx9lmn).
SIRTTAN = " The viewpoint stays behind the main character from start to end: the character keeps facing away from the viewer, toward what lies ahead."
# Yakın planda kadrajın içinde ne kaldığı söylenir. "Static camera locked on a tripod" yazdığı hâlde, metin kadrajda olmayan pantolonu ve botları anlattığı
# için görüntü 1,2 saniyede yüzden bacaklara indi (31 Aralık, b5t229ac): alt giysi metinden çıktı, yerine kalan yazıldı.
KADRAJDA = " The framing never changes: {} stay in view from start to end."
# Kamera "waist-up" derken ilk kare kişiyi çoğu kez ayağına kadar gösteriyor: 24 Aralık - 1 Ocak arası 15 yakın sahnenin 14'ünde öyleydi. Pantolonu ve botu
# metinden düşünce model onları uydurdu: bot giyen çocuğun kovanın altından çıplak ayağı çıktı (1 Ocak, dazzpn08, 12,2. saniye). Çeneden karenin altına
# belden yukarı çekimde en çok 3 yüz boyu kalır, diz 6, ayak 8 yüz boyu aşağıdadır.
BACAK = 4.5
# Kadraj sonradan açılıyorsa alt giysi yazılır; kişi dönüyor, uzaklaşıyor ya da eğiliyorsa yüzünün kalacağı söylenmez
_ACILAN = re.compile(r"\b(?:pull(?:s|ing)?[- ](?:back|out|away)|zoom(?:s|ing)?[- ]out|widen\w*|reveal\w*|tilt\w* (?:down|up)|crane\w* (?:up|down)|pan(?:s|ning)?\b|orbit\w*|circl\w*)\b", re.I)
_AYRILIR = re.compile(r"\b(?:turn(?:s|ing)? (?:away|a?round|back)|(?:walk|run|sprint|swim|rid|driv|march|stride|rush|rac|sail|fly|crawl|climb)\w* (?:away|off|out|past)|out of (?:the )?(?:frame|shot|view|sight)|"
                      r"(?:he|she|they) (?:leaves?|exits?)|disappears?|vanish\w*|div(?:es?|ing)|plung\w*|submerg\w*|ducks?|collaps\w*|falls?|kneels?|bends?|crouch\w*|stoops?|lies? down|"
                      r"covers? (?:his|her|their) face|buries (?:his|her|their) face|from behind)\b", re.I)
# Bu model görüntüyle birlikte ses de üretir: metin sesi anlatmayınca kişi konuşuyor sanıp dudağını oynattı, videoda ise yalnız anlatıcı var (31 Aralık,
# b5t229ac, 2-5. saniye). Sesi kendi yazımıyla (<AUDCAP>) anlatılır. Sahnede ses çıkaran biri varsa eklenmez.
SESSIZ = " <AUDCAP>Only the natural sounds of the place and of the movement, no voices, no music.<ENDAUDCAP>"
_SES_CIKARIR = re.compile(r"\b(?:(?:speak|say|talk|tell|shout|scream|yell|cry|call|sing|hum|whisper|laugh|giggl|chuckl|sob|moan|groan|grunt|gasp|pray|chant|cheer|argu|answer|mutter|murmur|whistl|beg|plead|"
                          r"announc|greet|roar|bark|howl|growl|meow|neigh|chirp)(?:s|es|ed|ing|ging|ming)?|said|told|sang|sung|cries|cried|repl(?:y|ies|ied|ying)|reads? aloud|voices?|words?)\b(?!-)", re.I)
# Yakından gösterilen tahta su gibi aktı, üstünde yapraklar belirdi (31 Aralık, bvjcs0b9, 7,6. saniye): kişisiz ara planın sert eşyasının biçimini
# koruyacağı söylenir. Olayda kırılan, eriyen, açılan ya da yontulan bir şey varsa söylenmez.
KATI = " The solid shape and the surface of {} stay exactly the same from start to end."
_KATI = re.compile(r"\binsert shot of (the (?:(?!(?!(?:ring|string|spring|king|wing|railing|ceiling)\b)\w+ing\b|(?:on|in|with|under|against|beside|over|as|while|at|near|behind|between|covered|filled|full)\b)[\w'’-]+ ?){1,8})", re.I)
_SERT = re.compile(r"\b(?:wood(?:en)?|oak|pine|walnut|timbers?|planks?|boards?|logs?|beams?|hull|deck|crates?|stones?|rocks?|granite|marble|bricks?|cobble(?:stone)?s?|steel|iron|brass|bronze|copper|silver|gold(?:en)?|tin|metal|"
                   r"anvil|hammer|bell|blade|chain|wheel|gears?|lock|key|hinge|lantern|clock|compass|glass|clay|ceramic|porcelain)\b(?! (?:light|glow|dust|sparks?|chips?|shavings?|honey|oil|juice|liquid))", re.I)
_BOZULUR = re.compile(r"\b(?:break|crack|split|splinter|snap|shatter|smash|burst|explod|crumbl|crush|melt|bend|twist|warp|fold|unfold|open|clos|carv|chisel|saw|cut|slic|chop|peel|tear|burn|char|collaps|mould|mold|bloom|grow)"
                      r"(?:s|es|ing|ning|ping|ting)?\b(?!-)|\bblows? up\b", re.I)      # "the dented lip", "one bent rib" eşyanın kendi hâlidir
# Elde tutulan bez klibin içinde ikiye, sonra üçe ayrıldı (1 Ocak, clbi6f7x, 2,7-4,7. ve 12-14,7. saniye): elle tutulan kumaşın tek parça kaldığı
# söylenir. Kesilen, yırtılan ya da birden çok olan kumaşta söylenmez.
TEK_PARCA = " The {} stays one single piece from start to end."
_KUMAS_ADI = r"((?:(?!of\b)[\w’'-]+\s+){0,4}?(?:cloth|rag|blanket|towel|shawl|scarf|napkin|handkerchief|tarp|quilt|fabric|silk))"
_KUMAS = re.compile(r"\b(?:press|push|pull|lift|rais|hold|grip|clutch|grab|squeez|wring|stuff|jam|wedg|lay|plac|spread|drap|tuck|wrap|shak|fold|unfold|drag|gather|rub|wip|wav|stitch|sew|seal|slid|over|under|lower|remov|dip|soak)"
                    r"(?:s|es|ing|ging|ping|ming|ting)?\s+(?:(?:up|down|away|back|off|out|on|over|around|in|into|with|from)\s+)?(?:the|his|her|its|their|an?)\s+" + _KUMAS_ADI +
                    r"(?=[.,;:]|\s+(?:to|into|in|on|onto|over|under|against|around|from|with|while|as|and|deep\w*|down|up|through|across|toward|tight\w*|close\w*|away|back|off|out|at|near|by|between|above|below|behind|beneath|inside|aside|\w+ing)\b|$)"
                    r"|\b(?:the|his|her|its|their)\s+" + _KUMAS_ADI + r"\s+(?:shift|slip|slid|mov|lift|com)(?:s|es|ing|ping)\b", re.I)
_COK_PARCA = re.compile(r"\b(?:tear|tore|torn|rip|rips|ripped|ripping|cut|cuts|cutting|slic|split|shred|divid|strips?|pieces?|half|halves|second|two|three|another|both (?:cloths|rags)|unravel|sever|burn|scraps?)\w*", re.I)
# Sahnenin kendisi dönmesini istiyorsa söylenmez; "turns the key" dönmek değildir
_DONER = re.compile(r"\b(?:turn(?:s|ing|ed)?\b(?! (?:the|an?|its|this|that) )|(?:spin(?:s|ning)?|(?:whirl|pivot|swivel)(?:s|ing)?)\b|wheel(?:s|ing) (?:a?round|about)|"
                    r"(?:look|glanc|star|peer|gaz|smil)\w* (?:back\b|over (?:his|her|its|their|one) shoulder|(?:in)?to the (?:camera|lens)|at the (?:camera|viewer|lens))|"
                    r"fac(?:es|ing) (?:the )?(?:camera|viewer|lens))", re.I)
# Kilitli kamerada çekim cümlesinden yalnız ölçek, mercek, açı ve netlik kalır. Kamera hareketinin sözleri sayılıp bitmez ("slow arc
# around him", "creep closer"); bu yüzden silinecekler değil kalacaklar yazılı.
KILIT = "static camera locked on a tripod"
_OLCEK = re.compile(r"\b(?:(?:extreme|tight|full|body|length|waist|chest|knee|up|head|and|shoulders?|medium|wide|long|close|macro|insert|profile|side|two|low|high|"
                    r"over|the|angle|establishing)[ -]+)*(?:close-up|shot)\b(?:(?<=up) shot\b)?(?: of (?:(?!(?:as|while|from|with|slowly|gently|shows?|(?!(?:ring|string|spring|king|wing)\b)\w+ing)\b)[\w'’-]+ ?){1,12})?", re.I)
_AKAN = re.compile(r"\b(?:handheld|tracking|follow(?:ing)?|steadicam|dolly|crane|orbit(?:al|ing)?|panning|moving|gliding|floating)\s+(?=(?:[\w-]+\s+){0,2}(?:shot|close-up)\b)", re.I)
_KADRAJ = re.compile(r"(?:\d+ ?mm\b(?: \w+)? lens|(?:low |high )?eye[- ]level|(?:low|high)[- ]angle|over[- ]the[- ]shoulder|(?:at )?(?:chest|waist|knee|ground)[- ](?:height|level)"
                     r"|(?:\w+ )?focus\b.*|(?:\w+ )?depth of field|(?:in )?sharp\b.*)$", re.I)
# Çekim cümlesi: ölçeği ya da türü yazılı bir çekim, ya da öznesi kameranın kendisi. "A shot rings out", "He raises the old camera" eylemdir.
_CEKIM = re.compile(r"(?!(?:he|she|it|they|his|her|its|their)\b)(?:.*\b(?:extreme|tight|full|body|length|waist-up|chest-up|knee-up|medium|wide|long|close|macro|insert|profile|two|"
                    r"angle|shoulder|establishing|tracking|handheld|follow(?:ing)?|steadicam|dolly|crane|static|locked-off|tripod|push-in)[ -]+(?:[\w-]+ )?shot\b|.*\bclose-up\b"
                    r"|(?:(?:the|an?|static|fixed|locked(?:-off)?|handheld|slow|steady|smooth|gentle|moving|tracking)\s+)*(?:camera|steadicam)\b)", re.I)
# Tarzın kendi cümlesindeki kamera hareketi ("gentle handheld movement", duygusal tarz) kilitli sahnede tripoda ters düşer. "Handheld game" ve
# "smooth continuous motion" kamera değildir, kalır. "... drama look, 40mm lens, handheld camera": içinde "film" geçmeyen tarzda kalıyordu, 91 filmin kilitli
# 81 sahnesinin 27'sinde (2 Ocak)
_TARZ_CUMLESI = re.compile(r"\b(?:footage|film)\b|\blook,", re.I)
_TARZ_KAMERASI = re.compile(r",\s*(?:(?:gentle|subtle|slight|soft|slow|smooth|natural|light|loose|steady|intimate|close|lively)\s+)*(?:(?:handheld|hand-held)(?=\s*[,.])|(?:handheld|hand-held) camera(?=\s*[,.])|"
                            r"(?:handheld|hand-held|camera|steadicam)\s+(?:camera\s+)?(?:movements?|motions?|sway|shake|drift|work|feel|energy)\b(?=\s*[,.]))", re.I)
KART_MIB = 45000                # tepe 44 GB: A40 (46068) yeter, 24 GB'lık kart yetmez
BOL_KART_MIB, BOL_BELLEK = 70000, 100 << 30     # H100 (81559 MiB, podunda en az 125 GB bellek): bkz. bol_yer
ERKEN_BEKLE = 5400              # erken açılan program iş gelmezse en çok bu kadar bekler (sn)
KARE, FPS = 121, 24             # Wan parçalarıyla aynı: son kare devam için ayrılır, 120 kare = 5 sn


def acik() -> bool:
    return (os.environ.get("MERT_VIDEO_MODEL", "").strip().lower() or "kandinsky") == "kandinsky"


def python() -> str:
    return os.path.join(DIZIN, ".venv/bin/python")


def hazir() -> bool:
    """Ortam kurulu, ağırlıklar tam indi ve kart yeterli mi?"""
    depo = glob.glob(os.path.join(EV, "weights/models--kandinskylab--Kandinsky-6.0-Pro-distill-5s-INT8*"))
    return (os.path.isfile(os.path.join(DIZIN, ".hazir")) and os.path.exists(python())
            and any(glob.glob(d + "/snapshots/*/transformer/*.safetensors") and not glob.glob(d + "/blobs/*.incomplete") for d in depo)
            and kart_yeter())


def kart_yeter() -> bool:
    """Küçük kartta iki deneme de bellekten düşer, iş dakikalarca boşa bekler. Kart okunamazsa engel sayılmaz."""
    try:
        cikti = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                               capture_output=True, text=True, timeout=20).stdout.split()
        return not cikti or int(cikti[0]) >= KART_MIB
    except (OSError, ValueError, subprocess.SubprocessError):
        return True


def cizim_alani() -> int:
    """Modelin çizdiği alan, piksel; 0: kendi boyu (480x864). Yalnız kalite_kiyas'ın büyük boy kolları verir, üretimde ayarlanmaz."""
    return int(os.environ.get("MERT_KANDINSKY_ALAN") or 0)


def bol_yer() -> bool:
    """Kart ve podun belleği H100'deki kadar bol mu? O zaman çizim ağı parçalar arasında kartta kalır, model kareler çizilirken açılır ve
    bütün dosyaları birden okunur. A40'ta (48 GB, podu 50 GB) üçü de taşar. MERT_BOL_YER=0 kapatır. Okunamazsa dar sayılır."""
    if os.environ.get("MERT_BOL_YER", "1") == "0":
        return False
    try:
        kart = subprocess.run(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"],
                              capture_output=True, text=True, timeout=20).stdout.split()
        return bool(kart) and min(map(int, kart)) >= BOL_KART_MIB and pod_bellegi() >= BOL_BELLEK
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


def pod_bellegi(kok: str = "/sys/fs/cgroup", sistem: str = "/proc/meminfo") -> int:
    """Podun kullanabileceği bellek, bayt. /proc/meminfo bütün makineyi gösterir, podun sınırı cgroup'tadır."""
    toplam = int(re.search(r"MemTotal:\s+(\d+)", Path(sistem).read_text(encoding="utf-8"))[1]) << 10
    for ad in ("memory.max", "memory/memory.limit_in_bytes"):             # cgroup v2, v1
        try:
            return min(toplam, int(Path(kok, ad).read_text(encoding="utf-8")))
        except (OSError, ValueError):                                     # v2'de sınır yoksa "max" yazar
            continue
    return toplam


def mekani_sabitle(metin: str) -> str:
    """Wan'a giden metindeki kamera sözünün yerine mekânın değişmediğini söyler; o söz yoksa tempo cümlesinin ardına ekler."""
    import otonom_hareket as h

    if h.KAMERA_TEMPO in metin:
        return metin.replace(h.KAMERA_TEMPO, MEKAN)
    tempo = next((t for t in (h.SAKIN_TEMPO, h.TEMPO.removesuffix(h.KAMERA_TEMPO)) if t in metin), "")
    return metin.replace(tempo, tempo + MEKAN) if tempo else metin + MEKAN


def kamerayi_kilitle(metin: str) -> str:
    """Kameranın hareketi metinden düşer, yerine sabit kamera yazılır. Kamera gezince arkadaki bina kadrajda kayıyor: aynı kare ve tohumla
    45 piksel (son kareyle 75), kilitliyken 0; kişi, köpek ve dalga yine oynuyor (25 Aralık test podu)."""
    import otonom_hareket as h

    c = h._cumleler(metin)
    cekim = [i for i, x in enumerate(c) if i and _CEKIM.match(x.split(",")[0]) and not re.search(r"\b(?:footage|film)\b", x)]
    parca = [x.strip() for i in cekim for x in _AKAN.sub("", c[i]).rstrip(".").split(",")]
    olcek = next((m[0].strip() for x in parca if (m := _OLCEK.search(x)) and m[0].lower() != "shot"), "")
    kadraj = [x for x in dict.fromkeys(parca) if _KADRAJ.match(x)]
    kilitli = ", ".join(x for x in (olcek, *kadraj, KILIT) if x) + "."
    yer = cekim[0] if cekim else len(c)
    c = [_TARZ_KAMERASI.sub("", x) if _TARZ_CUMLESI.search(x) else x for x in c]
    return " ".join([*c[:yer], kilitli[0].upper() + kilitli[1:], *(x for i, x in enumerate(c) if i >= yer and i not in cekim)])


_IZLER = re.compile(r"\b(?:tracking|follow(?:s|ing)?|keeps pace|moves alongside|tracks)\b", re.I)
# "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame": bot yerinde iş yapan kişiye bunu yazar. Model hafif
# yaklaşmayı bilmiyor: 1,2 saniyede boydan bele indi, başın üstü kesildi, ufukta beyaz bir direk belirdi (1 Ocak, clbi6f7x, ilk sahne)
_YAKLASIR = re.compile(r"\b(?:push|dolly|zoom)(?:es|ing|s)?[- ]in\b(?=.*\bwhole\b.*\bin the (?:frame|sky)\b)", re.I)
# Yalnız ellerin göründüğü yakın çekim: "Close-up of his hands and the tiny basket as he secures it". Kilitlenmeyen kamera aşağı kayıp sepeti kadrajdan
# çıkardı, altından ikinci bir sepet çıktı (2 Ocak, e0r6w7s4, 5-10. saniye)
_ELLER = re.compile(r"\bclose-up(?: shot)? of ((?:his|her|their|both|two|the [\w-]+['’]s) (?:(?!(?:and|on|in|with)\b)[\w-]+ ){0,3}?(?:hands?|fingers?|fingertips?|thumbs?|palms?|fists?)\b"
                    r"(?: and (?:the|his|her|its|their|an?) (?:(?!(?:as|while|from|with|on|in|into|at|under|over|against|slowly|gently|and|that|which)\b)[\w'’-]+ ?){1,8})?)", re.I)
_ONE_EGILIR = re.compile(r"\blean(s|ing) forward(?=,)", re.I)                     # elleri işin başında öne eğilen yürümez
_YERINE_KOYAR = re.compile(r"\b(?:push|slid|lower|eas|press|fit|set|guid)(?:es|s|ts) (it|them|(?:the|his|her|its|their|an?) (?:[\w-]+ ){1,4}?)(?: ?(?:in|down) ?)?(?:to|into|in) (?:place|position)\b", re.I)


def duran_yakin(sahneler: list[str]) -> set[str]:
    """Kişinin yakından göründüğü ve yerinde durduğu sahneler: kamera kilitlenir. Koşan, yürüyen kişiyi kamera izler; geniş planda kalır.
    Yerinde durup aletle vuran kişide geniş planda da kilitlenir: izleyen kamera onu baltanın ardından bacaklarına kadar yaklaştırmıştı (31 Aralık).
    Yerinde duranı izleyen kamera da kilitlenir: izlenecek yürüyüş olmayınca model yürüyüş uyduruyor. Kalası yerine iten adam "tracking shot" ile
    ayağını çukurun üstüne attı (31 Aralık, bipddbg3). Yüzün ve iki elin kadrajda kalması istenmişse yaklaşan kamera da kilitlenir."""
    import otonom_denetci as denetci
    import otonom_hareket as h
    import otonom_kareler as k

    farkli = list(dict.fromkeys(sahneler))
    kahraman, bas, ozel, son, yerler = h.sahneleri_ayir(farkli)
    sonuc = set()
    for s, o, y, ikinci in zip(farkli, ozel, yerler, h.ikinci_ayir(farkli)[1]):
        vurur = bool(h.vurulan((h._cumleler(o[len(y):]) or [""])[0]))
        o = _ONE_EGILIR.sub(r"lean\1", h._HAMLE.sub(r"lean\1", _YERINE_KOYAR.sub(r"holds \1", o)))         # klip metni de eğildiğini yazar
        if vurur or any(_IZLER.search(c) or _YAKLASIR.search(c) for c in h._cumleler(f"{o} {son}") if h._KAMERA.search(c)) or "outside the frame" in k.kadraj(k.tek_olcek(f"{o} {son}", bas), bas):
            o = h.VURMA_FIILI.sub("holds", o) if vurur else o               # baltayı savurmak yer değiştirmek değildir
            if denetci.yerinde_duruyor(kahraman if y else bas, o, ikinci):
                sonuc.add(s)
    return sonuc | set(el_kalan(farkli))


def el_kalan(sahneler: list[str]) -> dict[str, str]:
    """{yalnız ellerin göründüğü yakın çekim: kadrajda ellerin ve işledikleri eşyanın kaldığını söyleyen cümle}. Kişi yürüyorsa ya da kamera açılıyorsa sayılmaz."""
    import otonom_denetci as denetci
    import otonom_hareket as h
    import otonom_kareler as k

    farkli = list(dict.fromkeys(sahneler))
    kahraman, bas, ozel, _, yerler = h.sahneleri_ayir(farkli)
    sonuc = {}
    for s, o, y, ikinci in zip(farkli, ozel, yerler, h.ikinci_ayir(farkli)[1]):
        ortak = kahraman if y else bas
        cekim = [c for c in h._cumleler(o) if h._KAMERA.search(c)]
        m = next((m for c in cekim if (m := _ELLER.search(c))), None)
        if m and k._kadraj_no(k.tek_olcek(o, ortak), ortak) == k.AYRINTI and not any(_ACILAN.search(c) for c in cekim) and denetci.yerinde_duruyor(ortak, o, ikinci):
            tek = re.search(r"\b(?:hand|finger|fingertip|thumb|palm|fist)$", m[1].strip(), re.I)
            sonuc[s] = KADRAJDA.format(m[1].strip()).replace(" stay ", " stays " if tek else " stay ")
    return sonuc


_KULAK = re.compile(r"\bears (?:perk|prick) up\b", re.I)       # sarkık kulaklı Labrador'un kulakları dikildi, bir saniye başka cins köpek oldu (2 Ocak, edlce93w, 7. saniye)
# Kişiyi yerinden götüren iş. "leans forward" yürümek değildir; kayığı kuma, kızağı yokuşa çeken yürür
_GIDEN = re.compile(r"(?<!lean )(?<!leans )(?<!leaning )\bforward\b|\b(?:pull|drag|push|haul)\w* (?:the|his|her|their|an?) (?:[\w-]+ )?(?:boat|canoe|raft|sled|sleigh|cart|wagon|bike|bicycle)\b(?! door)|"
                    r"\b(?:(?:walk|run|sprint|jog|step|stride|march|climb|jump|leap|hop|rid(?:e|ing)|driv|cross|enter|exit|leav(?:e|ing)|approach|rush|sail|swim|fl(?:y|ies)|crawl|creep|wad(?:e|ing)|stumbl|stagger|"
                    r"trudg|limp|wander|follow|chas|flee|escap|descend|ascend|skat(?:e|ing)|ski|slid|glid|danc|spin|whirl|float|drift|swing|fall|collaps|circl|return|arriv|advanc|retreat|dash|dart|bolt|charg|"
                    r"paddl|pedal|cycl|tiptoe|shuffl|div(?:e|ing)|plung|tumbl|roll|ris(?:e|ing)|kneel)\w*|(?:head|mov|rac|pac)(?:e?s|ing)|row(?:s|ing)|(?:stands?|standing|sits?) (?:up|down))\b", re.I)


def isini_izler(sahneler: list[str], metinler: list[str]) -> list[str]:
    """Cosmos metni: olduğu yerde elindeki işi yapan kişinin olayı, yaptığına bakmasıyla biter. İş klipten önce bitince Cosmos kişiyi kadrajdan çıkarıyordu:
    sepeti dala bağlayan adam dördüncü saniyede yürüyüp gitti. Aynı kare ve tohumla beş metin çizildi; "stays in the same spot" diyenler de tutmadı, yalnız
    sonuna yapılacak iş yazılan tuttu (2 Ocak, e0r6w7s4'ün 3. klibi)."""
    import otonom_denetci as denetci
    import otonom_hareket as h

    farkli = list(dict.fromkeys(sahneler))
    kahraman, bas, ozel, _, yerler = h.sahneleri_ayir(farkli)
    duran = {s for s, o, y, ikinci in zip(farkli, ozel, yerler, h.ikinci_ayir(farkli)[1])
             if not _AYRILIR.search(o) and (not _GIDEN.search(o) or denetci.yerinde_duruyor(kahraman if y else bas, o, ikinci))}
    sonuc = []
    for s, m in zip(sahneler, metinler):
        isi = re.search(r"\beyes stay on what (his|her|their) hands are doing\.", m) if s in duran else None
        if isi:
            kim, s_ = {"his": ("he", "s"), "her": ("she", "s"), "their": ("they", "")}[isi[1]]
            m = m.replace(f" {h.SAKIN_TEMPO}", f" Then {kim} stay{s_} right where {kim} {'is' if s_ else 'are'} and keep{s_} watching it. {h.SAKIN_TEMPO}", 1)
        sonuc.append(m)
    return sonuc


# Klip boyunca yol alan: {fiil: süren hâli}. "runs his hand", "climbs onto the roof" yol almak değildir
_YOL_ALIR = {"walks": "walking", "climbs": "climbing", "runs": "running", "sprints": "sprinting", "jogs": "jogging", "strides": "striding", "marches": "marching", "trudges": "trudging",
             "strolls": "strolling", "trots": "trotting", "wades": "wading", "hikes": "hiking", "gallops": "", "rides": "", "pedals": "", "cycles": ""}
_YOLCU = re.compile(rf"(?:^|, |\band )(?P<kim>he|she|they|(?:the|an?) (?:(?!(?:with|in|on|at|of|and|as|while|toward)\b)[\w'’-]+ ){{0,3}}?(?!(?:water|milk|sweat|blood|rain|tears?|stairs|road|path|drops?)\b)[\w'’-]+)"
                    rf"(?: (?:slowly|quickly|steadily|carefully|calmly|briskly|wearily|then|now))? (?P<fiil>{'|'.join(f'{f[:-2]}(?:es)?' if f.endswith('ches') else f[:-1] + 's?' for f in _YOL_ALIR)})\b"
                    r"(?! (?:(?:his|her|their|an?|one) (?:\w+ )?(?:hands?|fingers?|thumb|palm)|onto|into|over|out|aboard|through the (?:door|gate)|(?:up |down )?to (?:him|her|them)|toward (?:him|her|them))\b)", re.I)
_KOSARAK = re.compile(rf"^(?P<kim>he|she|they|(?:the|an?) (?:[\w'’-]+ ){{0,2}}?[\w'’-]+) [^.]*?, (?P<suren>{'|'.join(filter(None, _YOL_ALIR.values()))}) "
                      r"(?:toward|along|up|down|across|through|past|beside|alongside|ahead|forward)\b(?! (?:him|her|them)\b)", re.I)        # "He lifts the repaired kite, running toward the open sky"
# Varınca, tutunca, oturunca yol biter: öyle sahnede "sonuna kadar yürür" yazılmaz. Ağaca, sapa, merdiven direğine tırmanan da ileri gitmez
_VARIR = re.compile(r"\b(?:reach|arriv|stop|halt|paus|enter|sit|kneel|open(?!\b)|opens?\b (?:the|a|his|her)|clos(?:es|ing)|grab|catch|throw|hug|embrac|jump|leap|land(?:s|ing)\b|knock|pick|plac(?:es|ing)|put|lay|lower|bend|crouch|push|"
                    r"shov|pull|fall|stumbl|collaps|turn|leav(?:es|ing)|exit|squeez|ladder|stem|trunk|tree|mast|(?:final|last) (?:\w+ )?steps?|toward (?:him|her|them|each other))\w*", re.I)
_RUZGAR = re.compile(r"\b(?:the|a) (?:\w+ )?(?:wind|breeze|gust)\b[^,.;]*", re.I)
_YAKLASMA = re.compile(r"\b(?:(?:slow|gentle|steady|smooth|subtle|slight)(?:ly)? )*(?:push|dolly|zoom)(?:es|ing|s)?[- ]in\b", re.I)


def yuruyen(metin: str) -> str:
    """Cosmos metni: kameranın izlediği kişi klip boyunca yol alır, arkadaki yer de geride kalır. Model metne harfiyen uyar: "arkadaki her şey olduğu yerde
    kalır" ve "hareket bir iki saniyede biter" yazınca yokuşu çıkan adam iki adımda durdu, sağ alttan uydurma siyah bir ayaklık girdi. Aynı kare ve tohumla bu
    anlam çizilince beş saniye boyunca yürüdü, ayaklık çıkmadı (2 Ocak, edlce93w, ilk sahne). Yol alana yaklaşan kamera onu izler: uçurtmayla koşan adamın yüzü
    beş saniyede üç kat büyüdü, uçurtma kadrajdan çıktı (ek0jwjvo, son sahne)."""
    import otonom_hareket as h

    tempo = next((t for t in (h.SAKIN_TEMPO, h.TEMPO.removesuffix(h.KAMERA_TEMPO)) if t in metin), "")
    c = h._cumleler(metin.split(tempo)[0]) if tempo else []
    cekim = next((x for x in c if h._KAMERA.search(x)), "")
    olay = [x for x in c if not h._KAMERA.search(x)]
    yolda, m = next(((x, m) for x in olay if (m := _YOLCU.search(x) or _KOSARAK.search(x))), ("", None))
    if not m or not (_IZLER.search(cekim) or _YAKLASMA.search(cekim)):
        return metin
    if not _IZLER.search(cekim):
        metin = metin.replace(cekim, _YAKLASMA.sub("tracking shot", cekim, count=1), 1)
    if MEKAN not in metin or _VARIR.search(_RUZGAR.sub("", " ".join(x for x in olay if x == yolda or re.search(r"\b(?:he|she|they)\b", x, re.I)))):        # "dust falls between the steps": düşen o değil
        return metin
    kim, fiil = m["kim"], m.groupdict().get("fiil") or ""
    cok = kim.lower() == "they"
    suren = m.groupdict().get("suren") or next(v for f, v in _YOL_ALIR.items() if f.startswith(fiil.lower()))
    o = kim[0].lower() + kim[1:]
    surer = f"{o[0].upper()}{o[1:]} keep{'' if cok else 's'} {suren.lower()} without a pause until the very end, one steady step after another. " if suren else ""
    return (metin.replace(tempo, surer + h.SAKIN_TEMPO, 1)
            .replace(MEKAN, f" The place never changes from start to end, and its background passes by steadily as {o} move{'' if cok else 's'} forward through it.", 1))


def yakin_kalan(sahneler: list[str], kilitli=()) -> dict[str, str]:
    """{göğüsten aşağısı klip boyunca kadraj dışında kalan sahne: kadrajda neyin kaldığını söyleyen cümle ya da ""}. Kamerası açılan sahne, kilitli değilse, sayılmaz."""
    import otonom_hareket as h
    import otonom_kareler as k
    from otonom_denetci import _insan

    farkli = list(dict.fromkeys(sahneler))
    kahraman, bas, ozel, son, yerler = h.sahneleri_ayir(farkli)
    sonuc = {}
    for s, o, y, ikinci in zip(farkli, ozel, yerler, h.ikinci_ayir(farkli)[1]):
        ortak = kahraman if y else bas
        metin = k.tek_olcek(f"{o} {son}", ortak)
        if "outside the frame" not in k.kadraj(metin, ortak) or s not in kilitli and any(_ACILAN.search(c) for c in h._cumleler(metin) if h._KAMERA.search(c)):
            continue
        eylem = " ".join(c for c in h._cumleler(o) if not h._KAMERA.search(c))
        yalniz = k.yalniz_ikinci(ortak, o, ikinci)
        insan = _insan(ikinci if yalniz else h._cumleler(ortak)[0]) if ortak else 0
        olcek = k._kadraj_no(metin, ortak)
        kalan = ("" if not insan or _AYRILIR.search(eylem) or _DONER.search(o) else "both faces" if ikinci and not yalniz and _insan(ikinci) else
                 "the face and both working hands" if olcek in k.ELLER_KADRAJDA and k._IKI_ELIN_ISI.search(k.iki_elle(ortak, o)) else
                 "the face and the shoulders" if olcek == k.YAKIN_YUZ else "the face and the chest")
        sonuc[s] = KADRAJDA.format(kalan) if kalan else ""
    return sonuc


def bacagi_gorunen(kareler: list[str]) -> set[str]:
    """İlk karesinde bacakları da görünen resimler: yüzün altında en az BACAK yüz boyu yer var. Ölçülemezse boş."""
    return {k for k, x in yuz_altlari(kareler).items() if x is not None and x >= BACAK}


def yuz_altlari(kareler: list[str]) -> dict[str, float | None]:
    """{resim: otonom_yuz.yuz_alti ölçüsü, yüz görünmüyorsa None}. Ölçülemezse boş."""
    import otonom_yuz

    if not kareler:
        return {}
    try:
        r = subprocess.run([goren_python(), os.path.abspath(otonom_yuz.__file__), *kareler], capture_output=True, text=True, timeout=120)
        if r.returncode:
            raise RuntimeError((r.stderr.strip().splitlines() or [f"{r.returncode} koduyla düştü"])[-1][:200])
        return dict(zip(kareler, json.loads(r.stdout.strip().splitlines()[-1])))
    except Exception as exc:
        print(f"[otonom_kandinsky] ilk karedeki yüz ölçülemedi: {type(exc).__name__}: {exc}", flush=True)
        return {}


_YUZ_ISI = re.compile(r"\b(?:(?:his|her|their|the (?:\w+ )?(?!(?:watch|clock|rock|cliff|mountain|coin|card|stone|moon|wall)['’])[\w-]+['’]s) (?:[\w-]+ ){0,3}?(?:eyes?|gaze|face|facial|expression|lips?|mouth|brows?|eyebrows?|jaw|cheeks?|forehead|smile)"
                      r"|(?:he|she|they) (?:\w+ly )?(?:smiles?|frowns?|grins?|squints?|blinks?))\b", re.I)
_GULUP = re.compile(r"^(He|She|They) (?:\w+ly )?(?:smiles?|frowns?|grins?|squints?|blinks?)(?:,? and then |, then |,? and )(?=\w+s?\b)")


_EK_PARCA = re.compile(r"[,\s]*(?:and|then|with|as|while|before|until|his|her|their|the|an?|\w+ing|\w+ed)\b", re.I)


def yuzsuz_olay(metin: str) -> str:
    """Yüzü karede olmayan el planının metni: gözü, bakışı, yüz ifadesini anlatan cümle ve parçalar düşer. Cosmos metni harfiyen çizer: "His determined eyes
    fixed on the cloth" yazan sepet planında kadraja başka bir adamın yüzünü getirdi (2 Ocak, e0r6w7s4); kim olduğu bu planın metninde yazmaz."""
    import otonom_hareket as h

    olay, ayrac, kalan = metin.partition(MEKAN)
    cumleler, yeni = h._cumleler(olay), []
    for c in cumleler:
        c = _GULUP.sub(r"\1 ", c)
        ilk, *ek = re.split(r"(?=,\s|\s(?:as|while) (?:his|her|their)\b)", c.rstrip("."))
        if h._KAMERA.search(c) or not _YUZ_ISI.search(c) or any(_YUZ_ISI.search(x) and not _EK_PARCA.match(x) for x in ek):
            yeni.append(c)                      # "The girl's hand, small and cold, lies on his cheek": yüklem yüz sözüyle aynı parçada
        elif not _YUZ_ISI.search(ilk) and len(ilk.split()) > 2:
            yeni.append("".join([ilk, *(x for x in ek if not _YUZ_ISI.search(x))]) + ".")
    return " ".join(yeni if any(not h._KAMERA.search(c) for c in yeni) else cumleler) + ayrac + kalan


def genis_kalan(sahneler: list[str], kilitli: set[str]) -> dict[str, str]:
    """{kamerası yaklaşmasın diye kilitlenen geniş sahne: kadrajda neyin kaldığı}. Kilit, botun "the whole face and both hands in the frame" sözünü de siler."""
    import otonom_hareket as h

    sonuc = {}
    for s in kilitli:
        eylem = " ".join(c for c in h._cumleler(s) if not h._KAMERA.search(c))
        m = next((m for c in h._cumleler(s) if _YAKLASIR.search(c) and (m := re.search(r"\bthe whole ((?:face|head) and (?:both hands|body)) in the frame\b", c, re.I))), None)
        if m and not _AYRILIR.search(eylem) and not _DONER.search(eylem):
            sonuc[s] = KADRAJDA.format(f"the {m[1]}")
    return sonuc


def oynayan(eylem: str) -> str:
    """Olayda yerinden oynayan kapı, taş, köprü: "gate gives way", "shutters swing open", "door moves", sönen ya da yayılan ışık; yoksa "". Kişinin elinde taşıdığı eşya yerin parçası değildir."""
    import otonom_hareket as h

    for c in h._cumleler(eylem):
        if h._KAMERA.search(c):
            continue
        for m in _OYNAR.finditer(c):
            if not re.search(r"\b(?:as if|as though|like|no|not|never|whether|before|until)\b[^,;]*$", c[:m.start()], re.I):
                ad, oynar = m[1].lower(), m[2].lower()
                if re.fullmatch("gives? way", oynar) and re.fullmatch(_KAPI, ad):
                    oynar = "swing open"
                if not ad.endswith("s"):                    # "feels the gate give way", "pushes the door open": yalın fiil çekimlenir
                    oynar = re.sub(r"^(\w*[^\Ws])(?= |$)", r"\1s", oynar)
                return f"{ad} {oynar}"
        if m := _OYNATIR.search(c):
            ad = (m[1] or m[2]).lower()
            return f"{ad} move{'' if ad.endswith('s') else 's'}"
        if _ISIK.search(c):
            return "light changes"
    return ""


def bakisli(kadraj: str, eylem: str) -> str:
    """Kadraj cümlesine yüzün döndüğü yer: "His eyes stay on ..." yazan 9 sahnenin 5'inde kişi yine de 3 saniyeden uzun kameraya baktı (31 Aralık, denetimin ölçümü).
    Kadraj cümlesi olmayan (kamerası yürüyen, geniş) sahnede yüzün yönü ayrı cümledir: kalası uzatan adam orada da üç saniye kameraya baktı (bipddbg3)."""
    import otonom_hareket as h

    m = re.search(r"\b(?:(the [\w -]+?['’]s) )?eyes stay on (what (his|her|their|the) hands are doing|[^.,;]+)", eylem, re.I)
    bakilan, kimin = (m[2], m[1] or m[3] or (h.baktigi(eylem) or ("", ""))[1]) if m else h.baktigi(eylem) or ("", "")
    if not bakilan or len(bakilan.split()) > 8 or re.search(r"\b(?:camera|lens|viewer|reflection|mirror|own\s+(?:\w+\s+)?(?:eyes|face))\b", bakilan, re.I):
        return kadraj
    # Kamera önden çekerken "the narrow gap ahead" kameranın olduğu yerdir; "the goat's progress" değil keçinin kendisi görünür
    yer = f"{'' if h._ELIYLE.search(eylem) and not h._EL_ISI.search(eylem) else 'down '}toward the work" if bakilan.startswith("what ") else "toward " + re.sub(r"\s+(?:up |just |straight |right )?ahead$|['’]s?\s+(?:every\s+)?(?:progress|movements?|moves?|motion|path|course|steps?|descent|approach)$", "", bakilan)
    if ": the face and" not in kadraj:
        return f"{kadraj} {kimin[:1].upper()}{kimin[1:] or 'The'} face stays turned {yer} from start to end."
    return re.sub(r": the face and\b", f": the face, turned {yer}, and", kadraj, count=1)


def kati(eylem: str) -> str:
    """Kişisiz ara planda ("Macro insert shot of the oak planks") sert eşyanın biçimini, elde tutulan kumaşın tek parça kaldığını söyleyen cümle ya da ""."""
    m = _KATI.search(eylem)
    if m:
        return KATI.format(m[1].strip()) if _SERT.search(m[1]) and not _BOZULUR.search(eylem[:m.start()]) else ""
    m = _KUMAS.search(eylem)
    return TEK_PARCA.format(m[1] or m[2]) if m and not _COK_PARCA.search(eylem) else ""


def sirttan(sahneler: list[str]) -> set[str]:
    """Kahramanın sırttan göründüğü (omuz üstü ya da arkadan çekilen) ve sahnede dönmesi istenmeyen sahneler."""
    import otonom_hareket as h
    import otonom_kapak as kapak
    import otonom_kareler as k

    farkli = list(dict.fromkeys(sahneler))
    kahraman, bas, ozel, _, _ = h.sahneleri_ayir(farkli)
    adlar = k.adlari(kahraman) if kahraman else []
    return {s for s, o, ikinci in zip(farkli, ozel, h.ikinci_ayir(farkli)[1])
            if kahraman and not _DONER.search(o) and not k.yalniz_ikinci(bas, o, ikinci)
            and ("seen from behind" in k.kadraj(k.tek_olcek(o, bas), bas) or any(k.KAMERA.search(c) and kapak._arkadan(c, adlar) for c in k._cumleler(o)))}


def uydurulan_yuzler(yuzler: list, parca_sn: float, arkadan: list[bool]) -> list[int]:
    """Sırttan başlayıp kahramanı kameraya dönen parçalar (1'den sayılır): ilk karede olmayan yüzü model kendisi uydurur.
    yuzler: birleşik videonun otonom_kapak.yuzleri_olc ölçümü; bir saniyeden uzun görünen, karşıdan ve iri yüz sayılır."""
    from otonom_kapak import ORNEK_FPS as hiz

    donen = []
    for n, a in enumerate(arkadan):
        parca = yuzler[round(n * parca_sn * hiz) + 1:round((n + 1) * parca_sn * hiz)]           # kesmedeki örnek önceki parçadan olabilir
        if a and parca and not parca[0] and sum(any(y[2] > .1 and y[4] > .5 for y in k) for k in parca) > hiz:
            donen.append(n + 1)
    return donen


def onden_oku(cizim_agi: bool | None) -> None:
    """Çizim ağının (33 GB) ya da ondan önce gereken modellerin (19 GB) dosyalarını arka planda belleğe alır. İkisi birden 50 GB'lık
    poda sığmaz: çizim ağı, metin modeli işini bitirince okunur. None (bol_yer): hepsi, önce gereken önce."""
    import otonom_render

    dosyalar = glob.glob(os.path.join(EV, "weights/models--kandinskylab--Kandinsky-6.0-Pro-distill-5s-INT8*/snapshots/*/*/*.safetensors"))
    threading.Thread(target=otonom_render.dosyalari_oku, args=([y for y in sorted(dosyalar, key=lambda y: "/transformer/" in y)
                                                                   if cizim_agi in (None, "/transformer/" in y)],),
                     daemon=True).start()


def cosmos():
    """Kliplerin birinci motoru (runpod/cosmos.py), ağırlıkları inmiş ve kart yetiyorsa; yoksa None ve Kandinsky çizer. Kandinsky'nin kendi
    ayarları elle verildiyse (kalite_kiyas) istenen odur."""
    if os.environ.get("MERT_KANDINSKY_AYAR") or cizim_alani():
        return None
    try:
        sys.path.append(str(Path(__file__).resolve().parent / "runpod"))
        import cosmos as motor
        return motor if motor.hazir() else None
    except Exception as exc:
        print(f"[otonom_kandinsky] Cosmos açılamadı: {type(exc).__name__}: {exc}", flush=True)
        return None


def isler_yap(prompt: str, parca: int, kareler: str, tohum: int, etiket: str, out_dir: str, konusma=(), motor=None) -> list[dict]:
    """Parça başına {metin, kare, son, tohum, bitis, yol}. Yol model adını ve bütün girdileri taşır: yarım kalan iş Wan parçasıyla karışmaz.
    kare None ise parça bir önceki parçanın son karesinden sürer. son: sahnenin son parçası bu karede biter; yoksa None.
    konusma: parça başına, ekranda konuşan kişinin kaydı ya da None (otonom_uretim.konusan_parcalar). O parçalar "ses", "sira" ve "anlatim"
    taşır: önce S2V dener (otonom_konusma), çizemediğini buradaki metinle Kandinsky 6 çizer.
    motor: cosmos(); yalnız ilk kareden çizer, son kare verilmez. Boyu başka olduğu için iki motorun parçaları karışmaz, yolları ayrıdır."""
    import otonom_hareket
    import otonom_konusma
    import otonom_render as render

    promptlar = render.parca_promptlari(prompt, parca)
    # Kamera ilk karede görünmeyen yere dönünce model orayı uydurur: son kareli parçada ve duran yakın sahnede kamera kilitlenir. Son kareli
    # parçada yer kısa, ötekilerde tam yazılır; son kareyle tam tarif birlikte verilince elde fazladan parça çıktı.
    konusan = [*konusma, *[None] * (len(promptlar) - len(konusma))]
    arkadan = sirttan(promptlar) - {p for p, k in zip(promptlar, konusan) if k}         # konuşanın yüzü görünür
    cizim = json.loads(Path(kareler).read_text(encoding="utf-8"))
    sahne = render.parca_sahneleri(len(render.sahnelere_ayir(prompt)), parca)
    donuk = cizim.get("donuk") or [False] * len(cizim["kareler"])
    donuk = {p for p, s in zip(promptlar, sahne) if donuk[s]}
    duran = duran_yakin(promptlar)
    yakin = yakin_kalan(promptlar, duran)
    eller = el_kalan(promptlar)
    kadrajda = {**genis_kalan(promptlar, duran), **yakin, **eller}
    kare = {p: cizim["kareler"][s] for p, s in zip(promptlar, sahne)}
    gorunen = bacagi_gorunen([kare[p] for p in yakin])
    yakin = {p: x for p, x in yakin.items() if kare[p] not in gorunen}
    yuzler = yuz_altlari([kare[p] for p in eller])
    yuzsuz = {p for p in eller if kare[p] in yuzler and yuzler[kare[p]] is None}            # karede olmayan yüzün yönü yazılmaz: model onu çizmeye kalkar
    kisa, tam = (otonom_hareket.hareket_metni(promptlar, tam_yer=t, sirttan=arkadan, donuk=donuk, konusan={p for p, k in zip(promptlar, konusan) if k}, yakin=yakin, kilitli=duran)
                 for t in (False, True))
    ilk = [cizim["kareler"][s] for s in sahne]
    sonlar = not motor and cizim.get("sonlar") or [None] * len(cizim["kareler"])
    son = [sonlar[s] if sahne[i + 1:i + 2] != [s] else None for i, s in enumerate(sahne)]
    metin = [mekani_sabitle((kisa if s else tam)[p]).replace(MEKAN, NET + MEKAN, 1) for p, s in zip(promptlar, son)]
    metin = [kamerayi_kilitle(m) if s or k or p in duran else m for m, p, s, k in zip(metin, promptlar, son, konusan)]
    metin = [yuzsuz_olay(m) if p in yuzsuz and not k else m for m, p, k in zip(metin, promptlar, konusan)]
    yandaki = otonom_hareket.yandakilerin_yuzu(promptlar)
    metin = [m.replace(MEKAN, (SIRTTAN if p in arkadan else bakisli(kadrajda.get(p, ""), "" if k or p in yuzsuz else m.split(MEKAN)[0]) + ("" if k else yandaki.get(p, ""))
                       + kati(m.split(MEKAN)[0])) + MEKAN, 1)
             for m, p, k in zip(metin, promptlar, konusan)]       # konuşanın bakışını konuşma metni yazar
    olay = [" ".join(otonom_hareket._cumleler(m.split(MEKAN)[0])) for m in metin]
    metin = [m.replace(MEKAN, AYRI.format(x.split()[0]) if _ACILMIS.search(o) else OYNAYAN.format(x), 1) if (x := oynayan(o)) else m for m, o in zip(metin, olay)]
    anlatim = [otonom_konusma.anlatim(m, k["kisi"]) if k else "" for m, k in zip(metin, konusan)]
    metin = [otonom_konusma.metne_ekle(m, k["kisi"], k["soz"]) if k else m if _SES_CIKARIR.search(o) else m + SESSIZ for m, k, o in zip(metin, konusan, olay)]
    if motor:                                   # aynı sekiz klipte (2 Ocak, e0r6w7s4) kamera cümlesi başta olunca kamera durdu, kişi kadrajda kaldı
        metin = [motor.kamera_basta(_KULAK.sub("head lifts", yuruyen(m))) for m in isini_izler(promptlar, metin)]
    kaynak = [hashlib.sha1(Path(k).read_bytes()).hexdigest() for k in ilk + [k for k in son if k]]
    sesler = [[[k["kisi"]["ses"], a] if k else None for k, a in zip(konusan, anlatim)]] if any(konusan) else []
    ozet = hashlib.sha1(json.dumps(["kandinsky", AYAR, RESIM_YOLU, metin, kaynak, tohum, *sesler, *filter(None, [cizim_alani()]), *([motor.SURUM] if motor else [])]).encode()).hexdigest()[:8]
    # Ara planlar sahnelerin arkasına yazılır ama filmin ortasında gösterilir: filmi bitiren klip, kişisiz ayrıntı olmayan son parçadır
    ayrinti = cizim.get("ayrinti") or [False] * len(cizim["kareler"])
    bitis = max((i for i, s in enumerate(sahne) if not ayrinti[s]), default=len(sahne) - 1)
    return [{"metin": metin[i], "kare": None if i and promptlar[i - 1] == p else k, "son": son[i], "tohum": tohum + i, "bitis": i == bitis,
             **({"sirttan": True} if p in arkadan else {}),
             **({"ses": konusan[i]["ses"], "sira": konusan[i]["sira"], "anlatim": anlatim[i]} if konusan[i] else {}),
             "yol": os.path.abspath(os.path.join(out_dir, f"otonom_chunk_{etiket}_{ozet}_{i:02d}.mp4"))}
            for i, (p, k) in enumerate(zip(promptlar, ilk))]


def goren_python() -> str:
    """Çizilen klibe bakan programların python'u (otonom_klip_denetimi, otonom_klip_goz): yüz bulucunun cv2'si de gören modelin transformers'ı da kare
    ortamındadır. sys.executable podda imajın çıplak python3'üdür: 31 Aralık'a kadar hiçbir klibe bakılamamıştı ("No module named 'cv2'")."""
    import otonom_yerel
    py = os.path.join(os.environ.get("MERT_GORSEL_ENV", "/workspace/envs/gorsel"), "bin/python")
    return otonom_yerel.python(py) if os.path.exists(py) else sys.executable


def _program(liste: str, ses_bitti, *ek: str, indir: bool = False, derle: bool = True, motor=None) -> tuple[list[str], dict]:
    if motor:
        return ([python(), motor.__file__, "ciz", "--isler", liste, "--ses-bitti", str(ses_bitti), *ek], {**motor.ORTAM, "MERT_ANA_PYTHON": goren_python(), "HF_HUB_OFFLINE": "1"})
    return ([python(), str(Path(__file__).resolve()), "--isler", liste, "--ses-bitti", str(ses_bitti), *ek],
            {**ORTAM, "MERT_ANA_PYTHON": goren_python(), "HF_HUB_OFFLINE": "0" if indir else "1", "KANDINSKY_DERLE": "1" if derle else "0"})


class Erken:
    """Sahne kareleri çizilirken açılan program: modeli yükler ve işini bekler. H100'deki ilk videoda kareler bittikten sonra açılması
    54 sn sürmüştü (30 Aralık). Yalnız bol_yer'de: metin modeli (16 GB) kareleri çizen modellerle ve sesle aynı kartta durur.
    Açılan her program sonunda birak ya da uret ile serbest kalmalı, yoksa pod boşa açık kalır."""

    def __init__(self, klasor: str, parca: int, calistir):
        self.liste, self._basla = os.path.join(klasor, "kandinsky.json"), Path(klasor, "kandinsky.basla")
        for eski in (Path(self.liste), self._basla):              # yarım kalan işin dosyaları programı erken başlatmasın
            eski.unlink(missing_ok=True)
        self.motor = cosmos()
        cmd, ortam = _program(self.liste, Path(klasor, "ses_bitti"), "--basla", str(self._basla), motor=self.motor)
        self._son: list = []
        self._is = threading.Thread(target=lambda: self._son.append(calistir(cmd, ERKEN_BEKLE + 1200 + 1500 * parca, ortam)), daemon=True)
        self._is.start()

    def birak(self) -> None:
        """İş listesi yazılmadıysa program çizmeden kapanır; yazıldıysa çizmeye başlar."""
        self._basla.touch()

    def ciz(self) -> tuple[int, str] | None:
        """İş listesi yazıldıktan sonra: (kod, çıktı). Program iş gelmeden düştüyse None, o deneme sayılmaz."""
        dustu = not self._is.is_alive()
        self.birak()
        self._is.join()
        return None if dustu else self._son[0] if self._son else (1, "program açılamadı")


def _cosmos_ciz(motor, isler: list[dict], liste: str, ses_bitti, calistir, notlar: list, erken: Erken | None) -> bool:
    """Parçaları Cosmos'a çizdirir. İkinci deneme yalnız ilki en az bir parça bitirdiyse yapılır (kalanı çizer); hiç çizememişse Kandinsky beklenmez."""
    yollar = [i["yol"] for i in isler]
    Path(liste).write_text(json.dumps(isler), encoding="utf-8")
    for deneme in (1, 2):
        sonuc = erken.ciz() if erken and deneme == 1 else None
        if sonuc is None:
            cmd, ortam = _program(liste, ses_bitti, motor=motor)
            sonuc = calistir(cmd, 1200 + 600 * len(isler), ortam)
        rc, cikti = sonuc
        if rc == 0 and all(map(os.path.isfile, yollar)):
            ozet = re.search(r"ÖZET: (.+)", cikti)
            notlar.append(f"görüntü {len(isler)}x5 sn Cosmos3" + (f" ({ozet.group(1)})" if ozet else ""))
            notlar += re.findall(r"^\[klip_denetimi\] NOT: (.+)", cikti, re.M)
            return True
        notlar.append(f"Cosmos3 denemesi {deneme} başarısız (rc={rc}): {cikti[-300:]}")
        if not any(map(os.path.isfile, yollar)):
            break
    notlar.append("UYARI: Cosmos3 çizemedi, görüntü Kandinsky ile çizildi")
    return False


def uret(prompt: str, parca: int, kareler: str, tohum: int, etiket: str, out_dir: str, klasor: str, calistir, notlar,
         indir: bool = False, sesi_bekle=lambda: None, konusma=(), yalniz=None, erken: Erken | None = None) -> list[str]:
    """Bütün parçaları çizer, yollarını döndürür. Konuşan parçaları önce S2V çizer; kalanları Kandinsky 6 tamamlar. İkinci deneme yalnız eksikleri, son kare vermeden ve çizim ağını
    derlemeden çizer; yine olmazsa boş liste (iş Wan ile sürer).
    indir: eksik ağırlık insin mi? Üretimde inmez: eksikse hemen düşer, kart onlarca GB'ı beklemez.
    sesi_bekle: aynı kartta okunan sesin bitmesini bekler. Metin modeli (16 GB) sesle (9 GB) karta sığar, onun işi ses sürerken biter;
    çizim ağıyla tepe 44 GB'tır, çizim ses bitince başlar. konusma: bkz. isler_yap; ses dosyalarını sesi_bekle yazar.
    yalniz: tek sahnenin parça numaraları (0'dan, art arda). Metin bütün sahnelere bakılarak kurulur, yalnız bu parçalar çizilir (otonom_yeniden).
    erken: kareler çizilirken açılmış program; ilk denemeyi o yapar.
    Önce Cosmos çizer (cosmos()); kurulu değilse, düşerse ya da ekranda konuşan varsa Kandinsky."""
    import otonom_konusma

    motor = erken.motor if erken else None if any(konusma) else cosmos()

    def listele(motor) -> list[dict]:
        isler = isler_yap(prompt, parca, kareler, tohum, etiket, out_dir, konusma, motor)
        return isler if yalniz is None else [isler[i] for i in yalniz]
    isler, liste = listele(motor), os.path.join(klasor, "kandinsky.json")
    try:                                        # büyütme adımının modeli: klipler çizilirken arkada iner, videoyu bekletmez
        sys.path.append(str(Path(__file__).resolve().parent / "runpod"))
        import klip_buyut
        klip_buyut.indirmeyi_baslat()
    except Exception as exc:
        print(f"[otonom_kandinsky] büyütme modelinin indirilmesi başlamadı: {type(exc).__name__}: {exc}", flush=True)
    ses_bitti = Path(klasor, "ses_bitti")
    ses_bitti.unlink(missing_ok=True)
    bekleyen = threading.Thread(target=lambda: (sesi_bekle(), ses_bitti.touch()), daemon=True)
    bekleyen.start()
    if motor:
        if _cosmos_ciz(motor, isler, liste, ses_bitti, calistir, notlar, erken):
            return [i["yol"] for i in isler]
        erken, isler = None, listele(None)
    yollar = [i["yol"] for i in isler]
    Path(liste).write_text(json.dumps(isler), encoding="utf-8")
    if any(konusma):
        otonom_konusma.uret(isler, liste, str(ses_bitti), calistir, notlar)
    for deneme in (1, 2):
        sonuc = erken.ciz() if erken and deneme == 1 else None
        if sonuc is None:
            cmd, ortam = _program(liste, ses_bitti, indir=indir, derle=deneme == 1)
            sonuc = calistir(cmd, 1200 + 1500 * len(isler), ortam)
        rc, cikti = sonuc
        if rc == 0 and all(map(os.path.isfile, yollar)):
            ozet = re.search(r"ÖZET: (.+)", cikti)
            notlar.append(f"görüntü {len(isler)}x5 sn Kandinsky" + (f" ({ozet.group(1)})" if ozet else ""))
            notlar += re.findall(r"^\[klip_denetimi\] NOT: (.+)", cikti, re.M)
            return yollar
        notlar.append(f"Kandinsky denemesi {deneme} başarısız (rc={rc}): {cikti[-300:]}")
        if deneme == 1:
            Path(liste).write_text(json.dumps([{**i, "son": None} for i in isler]), encoding="utf-8")
            bekleyen.join()             # sesle yan yana sığmadıysa ikinci deneme kartı boş bulsun
            time.sleep(10)
    return []


def boru_hatti():
    """Hazır yerleşimler 44-50 GB'lık podda bellekten taşar: bellek sabitlenmez, metin modeli işi bitince bırakılır, çizim ağı geri yazılmaz.
    Modelin metin güzelleştiricisi kapalıdır: metne "kamera geri çekilip bütün limanı gösterir" gibi sözler ekliyor, kapı çoğalıyor ve arkada
    ikinci bir fener kulesi beliriyordu. Kapalıyken aynı kare ve tohumla mekân sabit kaldı (24 Aralık)."""
    import otonom_kandinsky_hiz
    from kandinsky.pipeline import factory
    from kandinsky.pipeline.config import load_config

    cfg = load_config(list(AYAR))
    cfg = cfg.model_copy(update={"offload": cfg.offload.model_copy(update={"strategy": "module", "pin_memory": False}),
                                 "text_embedder": cfg.text_embedder.model_copy(update={"release_after_encode": True}),
                                 "beautifier": cfg.beautifier.model_copy(update={"name": "none"})})
    pipe = factory._build_pipeline(cfg, "cuda", None, offload_strategy="module")
    pipe.max_area = cizim_alani() or pipe.max_area
    # İkinci deneme (derlemesiz) belleği en az kullanan yoldur: orada bol kartta da her ağ işi bitince iner. 16 bitlik ağ (58 GB) hep iner.
    otonom_kandinsky_hiz.geri_yazma(pipe, kartta_kal="int8" in AYAR and os.environ.get("KANDINSKY_DERLE", "1") != "0" and bol_yer())
    return pipe


def sesi_bekle(bitti: str, en_cok: float = 900) -> None:
    """Çizim ağı karta anlatım sesi bitince sığar. Ses programları arka arkaya açılırken kart bir an boş görünür: önce bitti dosyası beklenir."""
    import otonom_render

    son = time.time() + en_cok
    while not os.path.exists(bitti) and time.time() < son:
        time.sleep(.5)
    otonom_render.karti_bekle()


def ses_yaz(ornekler, hiz: int, yol: str) -> None:
    """int16 mono; görüntüyle aynı yerden, 120. karenin sonunda kesilir."""
    with wave.open(yol, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(hiz)
        f.writeframes(ornekler.reshape(-1)[:round((KARE - 1) / FPS * hiz)].tobytes())


def ciz(isler: list[dict], yukle=boru_hatti, karti_bekle=lambda: None) -> str:
    """Eksik parçaları çizer; bitmiş parça atlanır. karti_bekle: çizim ağı karta geçmeden çağrılır. Döner: süre özeti."""
    import otonom_kandinsky_hiz
    import otonom_klip_denetimi
    import otonom_render as render
    from PIL import Image

    eksik = [i for i in isler if not os.path.isfile(i["yol"])]
    if not eksik:
        return "bütün parçalar hazırdı"
    t0, bol = time.time(), bol_yer()
    onden_oku(cizim_agi=None if bol else False)
    pipe = yukle()
    acilis = time.time() - t0           # programın kendisi (kitaplıklar, ağların kuruluşu); kalanı metin modelinin yüklenmesi ve işi
    # Kameraya bakılan klibin ikinci çizimi, bakacağı yer yazılmış metinle yapılır; o metin de şimdi kodlanır, metin modeli bir daha yüklenmesin
    duzelten = getattr(otonom_klip_denetimi, "bakisli_metin", lambda metin: metin)
    onceden = otonom_kandinsky_hiz.metinleri_kodla(pipe, [m for i in eksik for m in (i["metin"], duzelten(i["metin"]))])
    ag = otonom_kandinsky_hiz.derle(pipe) if os.environ.get("KANDINSKY_DERLE", "1") != "0" else {"durum": "derlemesiz"}
    if not bol:
        onden_oku(cizim_agi=True)
    yukleme, t0 = time.time() - t0, time.time()
    karti_bekle()
    bekleme, t0 = time.time() - t0, time.time()
    # Dosya yazımı Wan'daki gibi arkada: kart sıradaki klibe hemen başlar. Tek işçi, sıra ve içerik aynı
    yazici, yazilan = ThreadPoolExecutor(1), []
    cizim, denetim = [], otonom_klip_denetimi.Denetim(lambda yazi: render.ilerleme_bildir(f"1/2 Görüntü: {yazi}"), len(isler))
    for n, i in enumerate(eksik, 1):
        no = isler.index(i)
        kare = i["kare"] or isler[no - 1]["yol"] + ".son.png"
        # İki kareyle model kendi yolunu seçer (ilk ve son kare); RESIM_YOLU yalnız ilk kare içindir
        kaynak = {"image": [[kare, i["son"]]]} if i.get("son") else {"image": kare, "visual_cond_scheme": RESIM_YOLU}

        def klip(tohum, i=i, kaynak=kaynak, metin=None):
            cizim.append(tohum)
            cikti = pipe(text=metin or i["metin"], seed=tohum, **kaynak)
            c = cikti.frames[0].permute(1, 2, 3, 0).cpu().numpy()     # (3, T, H, W) -> (T, H, W, 3), uint8
            if len(c) != KARE:
                raise RuntimeError(f"{KARE} kare beklenirken {len(c)} kare üretildi")
            return c, cikti.audio

        c, ses = denetim.en_iyi(klip, i["tohum"], f"parça {no + 1}/{len(isler)}", i.get("sirttan", False), i["metin"], son=i.get("bitis"))
        # Son kare kırpılmadan saklanır: devam parçası modelin ürettiği kadrajla başlar
        Image.fromarray(c[-1]).save(i["yol"] + ".son.png")
        try:
            if ses is not None and not i.get("ses"):                # konuşan parçada modelin ses çıkışı kullanılmaz, anlamsızdır
                ses_yaz(ses[0], pipe.audio_fps, i["yol"] + ".ses.wav")
        except Exception as exc:        # ses videoya girmiyor: hatası çizilmiş parçayı düşürmesin
            print(f"[otonom_kandinsky] parça sesi yazılamadı: {type(exc).__name__}: {exc}", flush=True)
        for y in yazilan:               # yazım hatası yutulmaz
            y.result()
        yazilan = [yazici.submit(render.video_yaz, c[:-1], i["yol"], FPS)]
        kalan = (time.time() - t0) / len(cizim) * (len(eksik) - n) / 60
        print(f"[otonom_kandinsky] Parça {no + 1}/{len(isler)} tamam", flush=True)
        render.ilerleme_bildir(f"1/2 Görüntü: parça {no + 1}/{len(isler)} bitti" + (f", ~{kalan:.0f} dk kaldı" if kalan >= 1 else ""))
    for y in yazilan:
        y.result()
    yazici.shutdown()
    for yazi in filter(None, [*denetim.notlar, denetim.ozet()]):
        print("[klip_denetimi] NOT:", yazi, flush=True)
    return f"yükleme={yukleme:.0f}s (kuruluş {acilis:.0f}s) sesi bekleme={bekleme:.0f}s üretim={time.time() - t0:.0f}s metinler={'bir kez' if onceden else 'her parçada'} kodlandı"\
           f" çizim ağı {ag['durum']}"


def isi_bekle(liste: str, basla: str, en_cok: float = ERKEN_BEKLE) -> str:
    """Erken açılan program işini bekler. Döner: "" (iş listesi hazır) ya da neden çizilmeyeceği."""
    t0 = time.time()
    while not os.path.exists(basla):
        if time.time() - t0 > en_cok:
            return "iş gelmedi"
        time.sleep(.2)
    return "" if os.path.isfile(liste) else "iş yok"


def erken_ciz(liste: str, basla: str, karti_bekle=lambda: None, yukle=boru_hatti, en_cok: float = ERKEN_BEKLE) -> str:
    """Modeli yükler, sonra basla dosyasını bekler (Erken). O gelince iş listesi yoksa çizmeden biter."""
    t0 = time.time()
    onden_oku(cizim_agi=None)
    pipe = yukle()
    print(f"[otonom_kandinsky] model kareler çizilirken açıldı: {time.time() - t0:.0f} sn", flush=True)
    return isi_bekle(liste, basla, en_cok) or ciz(json.loads(Path(liste).read_text(encoding="utf-8")), yukle=lambda: pipe, karti_bekle=karti_bekle)


if __name__ == "__main__":
    # Bu klasördeki adlar (tts, renk...) modelin kendi paketlerini gölgelemesin: klasör aramada sona alınır
    sys.path.append(sys.path.pop(0))
    isler_, ses_ = (sys.argv[sys.argv.index(ad) + 1] for ad in ("--isler", "--ses-bitti"))
    basla_ = sys.argv[sys.argv.index("--basla") + 1] if "--basla" in sys.argv else ""
    print("[otonom_kandinsky] ÖZET:", erken_ciz(isler_, basla_, lambda: sesi_bekle(ses_)) if basla_ else
          ciz(json.loads(Path(isler_).read_text(encoding="utf-8")), karti_bekle=lambda: sesi_bekle(ses_)), flush=True)
