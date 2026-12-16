#!/usr/bin/env python3
"""Planlayici: tek cumlelik konudan ~60 sn'lik Shorts bolum plani uretir.

Cikti (plan klasoru):
  prompts.json   12 klip (4 plan x 3 klip x 5 sn). Her planin 1. klibi T2V,
                 2. ve 3. klibi bir oncekinin son karesinden I2V (batch.py).
  captions.json  Turkce anlatici replikleri + acilis basligi + "Mert Engine" kapanisi
                 (assemble.py ve anlatim.py'nin okudugu bicim).
  youtube.json   Shorts basligi, aciklama, hashtag'ler, etiketler.
  plan.md        insan icin ozet.

Icerik kaynagi:
  - Yerel vLLM (OpenAI uyumlu /v1) ayaktaysa hikaye ayrintilarini o yazar.
  - Yoksa (ya da cevabi gecersizse) DETERMINISTIK sablon: ayni girdi -> ayni plan.
Zamanlama, negatif promptlar ve yavas cekim engelleyiciler HER IKI modda da
koddan gelir; LLM bunlari bozamaz.
"""
import hashlib, json, os, random, re, unicodedata, urllib.error, urllib.request

# --- Pit/isik kanonu: TEK KAYNAK --------------------------------------------
# Karakter tarifi, govde katiligi, yuz ifadesi ve ayin yumusakligi
# video/son_fener/kanon.py'de BIR KEZ tanimlanir.  Burada elle tekrar
# yazilmaz, oradan alinir; iki yerde farkli tarif kalmasin (mert'in kurali).
# sys.path kirletmemek icin dosya yolundan yuklenir.
import importlib.util as _ilu

_KANON_YOL = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                          'son_fener', 'kanon.py')


def _kanonu_yukle(yol=_KANON_YOL):
    spec = _ilu.spec_from_file_location('son_fener_kanon', yol)
    if spec is None or spec.loader is None:          # pragma: no cover
        raise ImportError('kanon.py yuklenemedi: %s' % yol)
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


kanon = _kanonu_yukle()


def _cumle(parca):
    """Kanondaki sifat yan cumlesini bagimsiz cumleye cevirir.

    kanon parcalari PIT_TARIFI'nin icine girecek sekilde yazilmistir
    ("eyes THAT ARE always wide..."); planlayici bunlari kendi basina
    cumle olarak kullanir ("Pit's eyes ARE always wide...").  Tek fark
    baglac oldugu icin metni kopyalamak yerine baglaci dusuruyoruz --
    boylece kanon degisince burasi da kendiliginden degisir.
    """
    if ' that ' not in parca:
        raise ValueError('kanon parcasi beklenen bicimde degil: %r' % parca)
    return parca.replace(' that ', ' ', 1)


def _ifade_varyanti(sifatlar, ruh):
    """Kanonun ifade kuralini temayla degisen iki sozcukte turetir."""
    metin = _cumle(kanon.IFADE_KURALI)
    for eski, yeni in (('wide, round and friendly', sifatlar),
                       ('cheerful curious', ruh)):
        if eski not in metin:
            raise ValueError('kanon IFADE_KURALI degismis, %r bulunamadi' % eski)
        metin = metin.replace(eski, yeni, 1)
    return metin


# --- sabit yapi -------------------------------------------------------------
PLAN_SAYISI = 4
KLIP_PLAN = 3
KLIP_SN = 5.0
TOPLAM_SN = PLAN_SAYISI * KLIP_PLAN * KLIP_SN          # 60.0

# batch.py'deki HIZ_IPUCU ile BIREBIR ayni: batch.py bu metin promptta varsa
# tekrar eklemiyor (cift ekleme olmasin diye aynen kopyalandi).
HIZ_IPUCU = (' The motion is continuous and plays at natural real-time speed, '
             'never slow motion, never a frozen still.')
# Turbo modda CFG=1 oldugu icin negatif prompt etkisiz kalabiliyor; yavas
# cekime karsi asil engel POZITIF prompttaki bu ifadeler.
HIZ_POZITIF = ('Brisk, lively, energetic movement with clear visible action in every '
               'second, natural real-time pacing.')
# --- studyo tutarlilik kurallari ---------------------------------------------
# Son Fener 1. bolumde gorulen gercek hatalardan cikarildi (s1_01 / s2_01):
#  - plan degisince gece -> parlak gunduz + duz "mobil oyun" gorunumu
#  - karakterin bosluktan firlamasi, 5 sn'nin ikinci yarisinda hareketin sonmesi
#  - on planda kopuk zemin, arkada ayri yuzen ada (perspektif hatasi)
# Isik/zaman BOLUM BOYU kilitlidir: plan basina yalnizca zamandan bagimsiz vurgu degisir.
ISIK_KILIDI = {
    'masal': {
        'gunduz': 'warm golden late-afternoon sunlight with soft volumetric haze, rich cinematic '
                  'Pixar-like 3D shading and soft rim lighting',
        'gece': 'dark midnight indigo sky, ' + kanon.AY_KURALI + ', warm golden lantern '
                'glow as the main light casting long shadows, moody cinematic Pixar-like 3D film '
                'lighting with soft rim light'},
    'komedi': {
        'gunduz': 'bright warm cheerful daylight with soft shadows, rich Pixar-like 3D shading and '
                  'soft rim lighting',
        'gece': 'dark midnight indigo sky, ' + kanon.AY_KURALI + ', warm cozy lamp glow as '
                'the main light casting long shadows, rich Pixar-like 3D film lighting with soft rim light'},
    'korku': {
        'gece': 'dark midnight sky, ' + kanon.AY_KURALI + ' behind thin clouds, thick fog and warm flashlight '
                'beams as the main light casting long shadows, deep moody cinematic 3D film lighting'},
    'bilimkurgu': {
        'uzay': 'deep black space lit by cool blue starlight, teal neon and warm orange highlights, '
                'rich cinematic 3D film lighting with soft rim light'},
}
SABIT_ZAMAN = {'korku': 'gece', 'bilimkurgu': 'uzay'}
# Turbo/hizli modda CFG=1 ve NEGATIF PROMPT ETKISIZ (generate.py uyarisi; Son Fener'de
# canli goruldu). Bu yuzden butun kisitlar POZITIF cumleler olarak ve isik kilidi
# promptun EN BASINDA yazilir; "no/never X" yazmak X'i cagirir, kullanilmaz.
ZAMAN_BASI = {'gece': 'Strictly a night scene from the first frame to the last:',
              'gunduz': 'Strictly a daytime scene from the first frame to the last:',
              'uzay': 'Strictly a deep-space scene from the first frame to the last:'}
KILIT_KURALI = ('Every shot of this episode shares this exact same lighting, time of day and rich '
                'cinematic 3D film look.')
ZEMIN_KURALI = ('The ground is one single continuous connected surface running unbroken from the '
                "hero's feet to the foot of the main landmark.")
ZEMIN_UZAK = 'The whole landscape is one single continuous connected place.'
GIRIS_KURALI = ('At the first frame the hero is already standing on the ground inside the scene, or '
                'walks straight forward on foot from the edge of the frame or out through a doorway '
                'during the first half of the clip, then keeps walking fully in view for the second half.')
GOVDE_KURALI = "The hero's %s." % _cumle(kanon.GOVDE_KURALI)
# Zincirleme I2V klipleri bir oncekinin son karesinden basladigi icin yuz ifadesi
# her klipte AYNI pozitif tarifle kilitlenir (bozuk ifade zincire yayilmasin).
IFADE = {
    'masal': _cumle(kanon.IFADE_KURALI),
    'komedi': _ifade_varyanti('wide, round and friendly', 'cheerful playful'),
    'korku': _ifade_varyanti('wide, round and alert', 'worried but brave'),
    'bilimkurgu': _ifade_varyanti('bright, round and friendly', 'focused curious'),
}
ABARTILI_ISIK = kanon.ABARTILI_AY.pattern
HAREKET_KURALI = ('The action and the forward camera movement keep flowing steadily through all five '
                  'seconds, from the first frame to the last frame.')
# KAMERA HAREKETI promptun ORTASINA gomulmez: isik kilidinden hemen sonra, en basta durur.
# Wan 2.1 metin kodlayicisi basa yakin sozcuklere daha fazla agirlik veriyor; Son Fener
# 1. bolumde "kamera iniyor" cumlesi eylem metninin icinde kaldigi icin uygulanmadi
# (kamera sabit genis plan cikti).  Eylem cumlelerinden kamera iceren cumleler cekilip
# KILIT_KURALI'ndan hemen sonraya tasinir; hic yoksa cekim tipine gore varsayilan eklenir.
KAMERA_DESENI = (r'\b(camera|drone|push-in|pushes in|tracking shot|orbit\w*|dolly|crane shot|'
                 r'zoom\w*|aerial|over-the-shoulder|close-up|wide shot)\b')
KAMERA_VARSAYILAN = {
    'uzak': 'The camera makes a slow aerial drone descent toward the scene.',
    'genis': 'The camera makes a slow steady push-in toward the hero.',
    'yakin': 'The camera makes a slow tracking orbit around the hero.',
}


def kamera_one_al(eylem, kadraj):
    """Eylem metnini (kamera_cumleleri, kalan_eylem) olarak boler.

    Kamera iceren cumleler basa tasinir; icermiyorsa cekim tipine gore varsayilan
    kamera cumlesi verilir.  Cumle sirasi korunur, hicbir cumle kaybolmaz."""
    cumleler = [c for c in re.split(r'(?<=[.!?])\s+', (eylem or '').strip()) if c]
    kamera = [c for c in cumleler if re.search(KAMERA_DESENI, c, re.I)]
    kalan = [c for c in cumleler if c not in kamera]
    if not kamera:
        kamera = [KAMERA_VARSAYILAN.get(kadraj, KAMERA_VARSAYILAN['yakin'])]
    return ' '.join(kamera), ' '.join(kalan)


# CFG>1 kullanilirsa yine de ise yarar; turbo modda zararsiz.
NEGATIF_SUREKLILIK = ('day-night switch, bright daylight at night, sudden lighting change, flat lighting, '
                      'plastic mobile game look, bright green cartoon grass, floating island, second '
                      'island, disconnected ground, character popping out of nowhere, teleporting, '
                      'motion stopping, static ending')
EN_FAZLA_KELIME = 380    # umT5 512 token sinirini asmasin

NEGATIF_TEMEL = ('text, letters, watermark, logo, subtitles, signature, blurry, low quality, '
                 'jpeg artifacts, flicker, morphing, fast cuts, scene change, horizontal '
                 'letterbox, oversaturated, ugly, cropped head, '
                 'slow motion, sluggish motion, stalled motion, frozen frame, static image, '
                 'still photo, time-lapse')
NEGATIF_KARAKTER = ('deformed character, extra limbs, extra fingers, missing limbs, fused hands, '
                    'extra heads, duplicate character, twin, clone, inconsistent outfit, '
                    'changing clothes, changing face, face swap, inconsistent proportions, '
                    'disfigured, mutated, bad anatomy')

KAPANIS_METNI = 'Mert Engine'

# Altyazi/anlatim pencereleri (sn). Her plana 2 replik; ilk replik 0.4 sn'de
# baslar (Shorts'ta ilk saniye kanca), son replik kapanis basligindan once biter.
PENCERELER = [(0.4, 6.8), (7.4, 14.2),
              (15.4, 22.6), (23.2, 29.4),
              (30.4, 36.8), (37.4, 44.2),
              (45.4, 51.6), (52.2, 56.6)]
ACILIS = (0.2, 3.0)
KAPANIS = (56.8, 60.0)
ATEMPO_MAX = 1.25        # anlatim.py ile ayni: pencereye sigdirmak icin en cok bu kadar hizlanir
HECE_SN = 4.6            # sicak anlatici icin tahmini hece/sn (Turkcede hece ~ unlu sayisi)

# --- temalar ----------------------------------------------------------------
TEMALAR = {
    'masal': dict(
        ad='Fındık',
        karakter_en=('Findik, a small cheerful fox cub with big curious amber eyes, fluffy '
                     'bright orange fur, a white chest, a bushy white-tipped tail and a tiny '
                     'red knitted scarf'),
        dunya_en='an enchanted meadow beside a sparkling stream, giant colorful flowers and drifting fireflies',
        stil=('Stylized 3D animated fairy-tale short film, soft clay-like Pixar-quality render, '
              'rich saturated colors, '
              'shallow depth of field, vertical 9:16 composition, smooth stable camera motion'),
        isik=['soft magical sparkle accents', 'glowing golden magical light accents',
              'dramatic magical glow accents', 'warm triumphant magical glow accents'],
        neg_ek='scary, horror, gore, blood, dark grim mood, weapon',
        muzik='sakin_ambiyans', profil='huzurlu_kadin',
        tts_stil='warm, gentle fairy-tale storyteller with a soft smile in the voice, lively but tender',
        hashtag=['#masal', '#çocukmasalı', '#animasyon', '#hikaye', '#uykuöncesi'],
        planlar=[
            ['Wide establishing shot pushing in smoothly over {dunya}; the hero appears small in the '
             'frame, walking happily and looking around with wonder.',
             'Medium shot: the hero skips forward along a winding path, swinging its arms '
             'cheerfully while flowers and leaves sway in the breeze.',
             'Close-up: the hero keeps walking, smiles and looks up with big curious eyes as glowing '
             'magic sparkles drift quickly past its face.'],
            ['A sudden magical event: a bright swirl of golden light bursts open in front of the '
             'hero, who jumps back in surprise.',
             'Medium shot: the hero leans in, examines the glowing mystery closely, then turns '
             'toward the camera with an excited expression.',
             'The hero starts running quickly after the drifting light, the camera tracking '
             'alongside at the same speed.'],
            ['A strong magical wind rises; the hero bravely pushes forward against it, '
             'leaves whipping past.',
             'Dynamic low-angle shot: the hero climbs over a big mossy rock, slips once, then '
             'pulls itself up with determination.',
             "Close-up on the hero's determined face as it reaches out with both hands toward "
             'the bright magical light.'],
            ['Colorful flowers bloom all around the hero in a quick rippling wave of magic sparkles '
             'as the hero spins happily.',
             'Medium shot: the hero dances happily in a circle while friendly little animals hop '
             'around it.',
             'Final wide shot: the camera rises smoothly while the hero waves goodbye toward the '
             'camera.'],
        ],
        anlatim=[
            ['Bir varmış, bir yokmuş; uzak bir diyarda {ad} adında {tanim} yaşarmış.',
             'Evvel zaman içinde, {ad} adında {tanim} varmış.'],
            ['Her sabah güneşle uyanır, dünyayı merakla izlermiş.',
             'Kalbi iyilikle, gözleri merakla doluymuş.'],
            None,   # konu cumlesi
            ['İşte o gün her şey değişmiş.',
             'Ve büyük macera böylece başlamış.'],
            ['Yol uzun, engeller büyükmüş; ama {ad} hiç vazgeçmemiş.',
             'Karanlık çöktüğünde bile {ad} cesaretini kaybetmemiş.'],
            ['Çünkü cesaret, korkuya rağmen yürümekmiş.',
             'Bir adım daha atmış, sonra bir adım daha.'],
            ['Sonunda iyilik kazanmış, her yer ışıkla dolmuş.',
             'Ve {ad}, aradığını en sonunda bulmuş.'],
            ['Gökten üç elma düşmüş; devamı bir sonraki bölümde!',
             'Masalımız burada bitmedi; devamı bir sonraki bölümde!'],
        ],
    ),
    'komedi': dict(
        ad='Bobi',
        karakter_en=('Bobi, a clumsy chubby orange tabby cat with a round belly, big green eyes, '
                     'oversized ears and a tiny blue bow tie'),
        dunya_en='a messy cartoon kitchen full of stacked pots, pans and rolling fruit',
        stil=('Stylized 3D cartoon comedy short, bright playful Pixar-quality render, punchy '
              'saturated colors, lively expressive cartoon acting, '
              'vertical 9:16 composition, smooth stable camera motion'),
        isik=['cheerful soft highlights', 'a sudden comic spotlight accent',
              'playful colorful bounce-light accents', 'confetti sparkle accents'],
        neg_ek='scary, horror, gore, blood, violence, sad mood',
        muzik='komik_neseli', profil='enerjik_erkek',
        tts_stil='energetic, playful comedy narrator with perfect comic timing and a grin in the voice',
        hashtag=['#komedi', '#komik', '#mizah', '#animasyon', '#eğlence'],
        planlar=[
            ['Wide shot of {dunya}; the hero struts proudly into frame with an exaggerated '
             'confident walk.',
             'Medium shot: the hero shows off a silly trick, spinning around quickly and striking '
             'a funny pose.',
             'Close-up: the hero winks at the camera with a big smug grin while bouncing on its feet.'],
            ['Suddenly something goes wrong: a bouncing object flies into frame and bonks the hero, '
             'who wobbles comically.',
             'The hero looks around in confusion with wide eyes, then shrugs with an exaggerated '
             'cartoon expression.',
             'The hero tries to fix things quickly and trips over its own feet in a slapstick tumble.'],
            ['Chaos escalates: objects bounce and spin all around the hero, who dodges left and right '
             'in fast cartoon motion.',
             'The hero runs in a frantic circle with arms flailing, a little cloud of dust behind it.',
             "Close-up: the hero's jaw drops in a big comic double-take, eyes popping wide."],
            ['Everything lands perfectly by accident; the hero blinks, then throws both arms up in '
             'victory.',
             'The hero does a goofy happy dance, bouncing energetically from side to side.',
             'Final shot: the hero gives a big thumbs-up to the camera as colorful confetti bursts '
             'around it.'],
        ],
        anlatim=[
            ['Tanışın, bu gördüğünüz {ad}; kendine göre çok ciddi biri.',
             'İşte karşınızda {ad}, planları hep mükemmel; ama sadece kâğıt üstünde.'],
            ['Ama evren her zaman başka fikirdedir.',
             'Sizce ne ters gidebilir ki, değil mi?'],
            None,
            ['Tabii ki hiçbir şey planlandığı gibi gitmedi.',
             'Ve işler tam burada karıştı.'],
            ['{ad} sakin kalmaya çalıştı; evet, sadece çalıştı diyoruz.',
             'Plan B devreye girdi. Plan B de çöktü.'],
            ['Bir saniye, bu da neydi şimdi?',
             'Ortalık bir anda resmen tam gaz kaosa döndü!'],
            ['Sonunda her şey bir şekilde yoluna girdi.',
             'Ve {ad}, kazara da olsa kahraman oldu.'],
            ['Takipte kal, yarın daha da karışık!',
             'Devamı bir sonraki bölümde, sakın kaçırma!'],
        ],
    ),
    'korku': dict(
        ad='Ece',
        karakter_en=('Ece, a twelve-year-old girl with short dark bob hair, a bright yellow '
                     'raincoat, red rubber boots and a small silver flashlight'),
        dunya_en='an old abandoned wooden house at the edge of a foggy village',
        stil=('Stylized 3D animated horror short, moody cinematic render, deep shadows, cold '
              'blue-green color grading with warm flashlight accents, volumetric fog, film grain, '
              'vertical 9:16 composition, smooth stable camera motion'),
        isik=['thick rolling fog accents', 'flickering flashlight beam accents',
              'rapidly flickering light bulb accents', 'steadying warm flashlight accents'],
        neg_ek='gore, blood, wounds, cute cartoon, bright cheerful colors',
        muzik='gerilim_gizem', profil='kalin_erkek',
        tts_stil='low, hushed and suspenseful storyteller, tense pauses, chilling but clear',
        hashtag=['#korku', '#korkuhikayesi', '#gerilim', '#gizem', '#animasyon'],
        planlar=[
            ['Wide shot of {dunya} at night, thick fog rolling quickly along the ground; the hero '
             'walks forward carefully holding a flashlight.',
             'Medium tracking shot: the hero glances over the shoulder nervously as shadows shift '
             'all around.',
             "Close-up: the hero's wide worried eyes, the flashlight beam flickering across the face."],
            ['A dark shadow darts across the background behind the hero, who spins around quickly.',
             'The hero steps back breathing fast, the flashlight beam sweeping across empty darkness.',
             'A door creaks open by itself and cold mist pours out quickly toward the hero.'],
            ['The hero runs fast through a narrow dark corridor, the camera tracking right behind.',
             'Lights flicker rapidly; a tall dark silhouette appears at the end of the hall and the '
             'hero skids, turns and sprints the other way.',
             'Close-up: the hero edges quickly sideways along a wall, chest heaving, eyes darting around.'],
            ['The flickering lights steady and the fog retreats quickly; the hero exhales in relief '
             'and starts walking.',
             'The hero walks briskly toward the exit door, looking back once.',
             'Final shot: behind the hero, unnoticed, a pair of glowing eyes blinks in the darkness.'],
        ],
        anlatim=[
            ['Kasabada herkes o yerden uzak durur.',
             '{ad} o gece eve tek başına dönüyordu.'],
            ['Ama {ad} uyarıları hiç dinlemedi.',
             'Rüzgâr bir anda sustu, sokak lambaları titremeye başladı.'],
            None,
            ['Ve o andan sonra hiçbir şey eskisi gibi olmadı.',
             'Arkasından bir ses geldi. Ama orada kimse yoktu.'],
            ['{ad} var gücüyle koşmaya başladı, ama gölgeler daha hızlıydı.',
             'Kapı kendiliğinden kapandı ve bütün ışıklar bir anda söndü.'],
            ['Nefesini tuttu, çünkü karanlıkta bir şey ona yaklaşıyordu.',
             'Kalbi göğsünde deli gibi çarpıyordu.'],
            ['Sonunda her şey sustu, hem de fazlasıyla sessiz.',
             '{ad} kurtulduğunu sandı, ama çok yanılıyordu.'],
            ['Devamı bir sonraki bölümde; eğer cesaretin varsa.',
             'Sakın ışıkları kapatma, çünkü devamı çok yakında.'],
        ],
    ),
    'bilimkurgu': dict(
        ad='Nova',
        karakter_en=('Nova, a sleek small white explorer robot with a glowing blue visor, slim '
                     'jointed silver arms, magnetic boots and a single thin antenna'),
        dunya_en='a futuristic space station orbiting a giant ringed planet, glittering stars and nebula',
        stil=('Cinematic 3D animated science-fiction short, high-end Pixar-quality render, sleek '
              'futuristic design, teal and orange color grading, glowing holograms, volumetric '
              'light beams, vertical 9:16 composition, smooth stable camera motion'),
        isik=['teal neon accents', 'pulsing cyan signal glow accents',
              'flashing red alarm light and spark accents', 'calm blue glow accents'],
        neg_ek='medieval, fantasy castle, gore, blood, cartoonish flat style',
        muzik='sinematik_epik', profil='akici_erkek',
        tts_stil='confident cinematic sci-fi trailer narrator, crisp and dramatic',
        hashtag=['#bilimkurgu', '#uzay', '#scifi', '#animasyon', '#gelecek'],
        planlar=[
            ['Wide shot of {dunya}; the hero walks briskly out of an airlock door onto a glass-walled '
             'observation deck while a sleek spacecraft streaks past outside trailing blue light.',
             'On the same deck, the hero works quickly at glowing holographic screens.',
             'Close-up: the hero turns sharply as a red alert light starts pulsing.'],
            ['On the observation deck, a pulsing wave of cyan energy ripples across space outside the '
             'window toward the hero, who leans in quickly.',
             'The hero swipes through floating holograms rapidly, scanning the strange signal.',
             'The hero rushes down a bright corridor as automatic doors slide open ahead.'],
            ['Intense action: sparks fly from consoles as the hero dodges and races to the main reactor.',
             'The hero grabs a glowing energy core with both hands and slams it into place; energy surges.',
             "Close-up: the hero's visor reflects flashing red lights as power returns."],
            ['The station lights settle to calm blue; the hero strolls along a large window, gazing '
             'out at the stars.',
             'The camera pushes past the hero toward the window as the spacecraft glides away past '
             'a glowing nebula outside.',
             'Final shot: far away, the mysterious cyan signal pulses again as the camera pushes in.'],
        ],
        anlatim=[
            ['Yıl iki bin yüz kırk yedi; insanlık çoktan yıldızlara yayılmıştı.',
             '{ad}, galaksinin en ücra köşesinde nöbetteydi.'],
            ['Her şey sakindi; sensörler bir sinyal yakalayana dek.',
             'Bütün sistemler kusursuz çalışıyordu, en azından şimdilik.'],
            None,
            ['Ama hiçbir şey göründüğü gibi değildi.',
             'Ve tam o anda geri sayım başladı.'],
            ['Enerji hızla azalırken {ad} son bir hamle yaptı.',
             'Alarm sesleri arasında {ad} kararını verdi.'],
            ['Ya şimdi başaracaktı, ya da asla.',
             'Tek bir hata, her şeyin sonu demekti.'],
            ['Ve ekranda tek bir kelime belirdi: başarı.',
             'Yıldızlar bir kez daha sessizliğe gömüldü.'],
            ['Ama bu sadece başlangıçtı. Devamı bir sonraki bölümde!',
             'Sinyal yeniden geliyor; devamı çok yakında burada!'],
        ],
    ),
}
TEMA_ADLARI = tuple(TEMALAR)

# Mekan ipucu -> (Ingilizce dunya tarifi, Turkce bulunma hali).  Desenler
# KATLANMIS metinde aranir (kucuk harf, Turkce harfler ASCII: "cıksın" ->
# "ciksin"), boylece Turkce karaktersiz/yazim hatali girdi de eslesir.
# Sira onemli: ozel olan once ("uzay gemisi" "uzay"dan once).
MEKANLAR = [
    (r'uzay gemi|roket', 'the bright interior of a futuristic spaceship with glowing control panels', 'bir uzay gemisinde'),
    (r'uzay|gezegen|galaksi|yildiz', 'deep outer space near a colorful ringed planet, glittering stars and nebula', 'uzayın derinliklerinde'),
    (r'\bay(da|a|i|in)\b|\bay yuzey', 'the silvery surface of the moon with soft craters and the blue Earth in the sky', "Ay'ın yüzeyinde"),
    (r'deniz fener|\bfener', 'a white lighthouse on a rocky island above the sea', 'bir deniz fenerinde'),
    (r'deniz|okyanus|sahil|kiyi|plaj', 'a sparkling turquoise sea coast with gentle rolling waves and golden sand', 'deniz kıyısında'),
    (r'mezarlik', 'a misty old graveyard with crooked tombstones and bare trees', 'eski bir mezarlıkta'),
    (r'terk ?edil|perili|konak|\bkosk|tavan arasi|bodrum', 'an old abandoned wooden house with creaking floors and dusty furniture', 'terk edilmiş bir evde'),
    (r'hastane', 'an empty dim hospital corridor with flickering lights', 'boş bir hastanede'),
    (r'orman|agac', 'an enchanted deep green forest with tall mossy trees and drifting fireflies', 'ormanda'),
    (r'sehir|kent\b|sokak|cadde', 'a cozy city street with warm shop windows and string lights', 'şehrin sokaklarında'),
    (r'\bkoy(de|un|e|u|ler)?\b|ciftlik', 'a peaceful village with red-roofed cottages, green hills and a little farm', 'bir köyde'),
    (r'\bdag(da|a|i|in|lar)?\b|zirve', 'majestic snowy mountain peaks', 'karlı dağlarda'),
    (r'\bcol(de|e|un|u)?\b|\bkum\b', 'golden desert dunes with rippling sand and a distant oasis', 'çölde'),
    (r'\bkar\b|kar yag|kardan|\bkis(in|ın)?\b|\bbuz', 'a snowy winter landscape with soft falling snowflakes and frosted pines', 'karlı bir kış gününde'),
    (r'okul|sinif', 'a colorful school classroom with big windows', 'okulda'),
    (r'mutfak|yemek|pasta|\bkek', 'a cozy kitchen full of pots, pans and baking ingredients', 'mutfakta'),
    (r'\bkale|saray|sato|prenses|\bkral', 'a grand fairy-tale castle with tall towers and colorful flags', 'bir masal şatosunda'),
    (r'nehir|irmak|\bgol(de|e|un|u)?\b', 'a calm blue river winding through green meadows', 'nehir kenarında'),
    (r'magara', 'a glowing crystal cave with shimmering blue stalactites', 'bir mağarada'),
    (r'gemi|korsan', 'the wooden deck of a pirate ship sailing on the open sea', 'bir korsan gemisinde'),
    (r'laboratuvar|bilim insan|deney', 'a futuristic science laboratory full of glowing machines', 'bir laboratuvarda'),
    (r'bulut|gokyuzu|\bgok\b', 'high above a soft sea of fluffy clouds', 'bulutların üstünde'),
    (r'\bada(da|ya|si|nin)?\b', 'a small tropical island with palm trees and turquoise water', 'ıssız bir adada'),
    (r'park|bahce', 'a flower garden with a little fountain and butterflies', 'bir bahçede'),
    (r'kutuphane|kitap', 'a cozy old library with towering bookshelves and floating dust motes', 'eski bir kütüphanede'),
    (r'\bev(de|e|i|ine)?\b|\boda(da|ya|si|nin)?\b', 'a cozy wooden house interior with warm lamps', 'evde'),
]

# Yakin/orta planlarda UZAK mekan tarifi tekrarlanmaz (model on plana ikinci bir
# ada/zemin ciziyordu); onun yerine karakterin bastigi YEREL zemin yazilir.
YAKIN_ZEMIN = {
    'the bright interior of a futuristic spaceship with glowing control panels': 'the metal floor of the spaceship corridor right beside the glowing control panels',
    'deep outer space near a colorful ringed planet, glittering stars and nebula': 'the metal walkway of a small space platform with the ringed planet behind it',
    'the silvery surface of the moon with soft craters and the blue Earth in the sky': 'the dusty grey moon ground right beside a small crater',
    'a white lighthouse on a rocky island above the sea': 'the rocky grassy ground directly in front of the white lighthouse base',
    'a sparkling turquoise sea coast with gentle rolling waves and golden sand': "the wet golden sand right at the water's edge",
    'a misty old graveyard with crooked tombstones and bare trees': 'the damp grassy path right between the crooked tombstones',
    'an old abandoned wooden house with creaking floors and dusty furniture': 'the creaking wooden floorboards of the dusty hallway',
    'an empty dim hospital corridor with flickering lights': 'the tiled floor of the dim hospital corridor',
    'an enchanted deep green forest with tall mossy trees and drifting fireflies': 'the mossy forest floor right at the foot of the tall trees',
    'a cozy city street with warm shop windows and string lights': 'the cobblestone sidewalk right in front of the warm shop windows',
    'a peaceful village with red-roofed cottages, green hills and a little farm': 'the grassy dirt path right in front of a red-roofed cottage',
    'majestic snowy mountain peaks': 'the snowy rocky ledge right at the foot of the mountain peak',
    'golden desert dunes with rippling sand and a distant oasis': 'the rippling sand on the crest of a dune',
    'a snowy winter landscape with soft falling snowflakes and frosted pines': 'the soft snowy ground right beside the frosted pines',
    'a colorful school classroom with big windows': 'the classroom floor right between the desks',
    'a cozy kitchen full of pots, pans and baking ingredients': 'the kitchen floor right in front of the counters',
    'a grand fairy-tale castle with tall towers and colorful flags': 'the stone courtyard right at the foot of the castle tower',
    'a calm blue river winding through green meadows': "the grassy riverbank right at the water's edge",
    'a glowing crystal cave with shimmering blue stalactites': 'the rocky cave floor right beside the glowing crystals',
    'the wooden deck of a pirate ship sailing on the open sea': 'the wooden deck of the pirate ship right beside the main mast',
    'a futuristic science laboratory full of glowing machines': 'the laboratory floor right beside the glowing machines',
    'high above a soft sea of fluffy clouds': 'the soft top of a thick fluffy cloud bank',
    'a small tropical island with palm trees and turquoise water': 'the sandy ground right under the palm trees',
    'a flower garden with a little fountain and butterflies': 'the garden path right beside the little fountain',
    'a cozy old library with towering bookshelves and floating dust motes': 'the wooden library floor right between the tall bookshelves',
    'a cozy wooden house interior with warm lamps': 'the wooden floor of the cozy living room',
    'an enchanted meadow beside a sparkling stream, giant colorful flowers and drifting fireflies': 'the flowery meadow ground right beside the sparkling stream',
    'a messy cartoon kitchen full of stacked pots, pans and rolling fruit': 'the kitchen floor right in front of the stacked pots and pans',
    'an old abandoned wooden house at the edge of a foggy village': 'the creaking porch boards right at the front door of the old house',
    'a futuristic space station orbiting a giant ringed planet, glittering stars and nebula': 'the metal deck of the space station right beside a large window',
}


def kadraj_bul(eylem, adlar=()):
    """'uzak': karakter yok (hava/genel cekim) | 'genis': karakter kucuk | 'yakin'."""
    t = eylem.lower()
    karakter_var = 'hero' in t or any(a and a.lower() in t for a in adlar)
    if not karakter_var and re.search(r'aerial|far away|establishing|wide|landscape|skyline|exterior|camera', t):
        return 'uzak'
    if re.match(r'\s*(continuous follow-up[^.]*\.\s*)?(epic |final |extreme )?(wide|aerial|establishing)', t):
        return 'genis'
    return 'yakin'



# --- yardimcilar ------------------------------------------------------------
def tr_kucuk(s):
    return s.replace('I', 'ı').replace('İ', 'i').lower()


def slug(s, n=40):
    t = tr_kucuk(s)
    for a, b in (('ı', 'i'), ('ğ', 'g'), ('ü', 'u'), ('ş', 's'), ('ö', 'o'), ('ç', 'c')):
        t = t.replace(a, b)
    t = unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()
    t = re.sub(r'[^a-z0-9]+', '_', t).strip('_')
    return (t[:n].rstrip('_') or 'bolum')


def hece_say(s):
    return max(1, len(re.findall(r'[aeıioöuüâîûAEIİOÖUÜÂÎÛ]', s)))


def konusma_sn(s):
    """Replik icin kaba konusma suresi tahmini (Turkcede hece ~ unlu)."""
    return hece_say(s) / HECE_SN + 0.25 * len(re.findall(r'[.,;:!?]', s))


def cumle(s):
    s = re.sub(r'\s+', ' ', s or '').strip()
    if s and s[-1] not in '.!?':
        s += '.'
    return s[:1].upper() + s[1:] if s else s


def ad_coz(karakter, varsayilan):
    """'Pıt, turuncu küçük robot' -> 'Pıt'.  Ad cikmazsa tema varsayilani."""
    if not karakter:
        return varsayilan
    bas = re.split(r'[,;:(\-–]', karakter, 1)[0].strip()
    if 0 < len(bas.split()) <= 3 and len(bas) <= 24:
        return bas
    return 'Kahramanımız'


def katla(s):
    """Kucuk harf + Turkce harfleri ASCII'ye indirir: 'Çıksın' -> 'ciksin'."""
    t = tr_kucuk(s or '')
    for x, y in (('ı', 'i'), ('ğ', 'g'), ('ü', 'u'), ('ş', 's'), ('ö', 'o'), ('ç', 'c'),
                 ('â', 'a'), ('î', 'i'), ('û', 'u')):
        t = t.replace(x, y)
    return t


def mekan_bul(metin):
    k = katla(metin)
    for desen, en, tr in MEKANLAR:
        if re.search(desen, k):
            return en, tr
    return None, None


def dunya_bul(konu, varsayilan):
    return mekan_bul(konu)[0] or varsayilan


MIN_KELIME = 4   # TTS cok kisa cumlelerde kekeliyor/tekrarliyor (1. bolumde "Adi Pit'ti." gibi)


def kisa_cumle(s, en_az=MIN_KELIME):
    """Replik ya da icindeki herhangi bir cumle en_az kelimeden kisaysa True."""
    cumleler = [c for c in re.split(r'(?<=[.!?…])\s+', (s or '').strip()) if c.strip()]
    return not cumleler or any(len(re.findall(KELIME_TR, c)) < en_az for c in cumleler)


KELIME_TR = r"[0-9A-Za-zÇĞİÖŞÜçğıöşüÂâÎîÛû']+"


def konu_bol(konu, p1, p2):
    """Konu cumlesi tek pencereye sigmazsa ikiye boler (iki replik olur)."""
    if konusma_sn(konu) <= (p1[1] - p1[0]) * ATEMPO_MAX * 0.95:
        return [konu]
    kel = konu.rstrip('.!?').split()
    toplam = len(' '.join(kel))
    # once ortaya yakin (%20-%80) bir virgulden bol, yoksa ortadaki kelimeden
    adaylar, poz = [], 0
    for i, w in enumerate(kel[:-1]):
        poz += len(w) + 1
        adaylar.append((i + 1, poz / float(toplam), w.endswith(',')))
    # her iki parca da en az MIN_KELIME kelime olsun (kisa replik TTS'te kekeler)
    adaylar = [x for x in adaylar if x[0] >= MIN_KELIME and len(kel) - x[0] >= MIN_KELIME]
    if not adaylar:
        return [konu]
    virgul = [x for x in adaylar if x[2] and 0.2 <= x[1] <= 0.8]
    havuz = virgul or adaylar or [(max(1, len(kel) // 2), 0.5, False)]
    en_iyi = min(havuz, key=lambda x: abs(x[1] - 0.5))[0]
    return [cumle(' '.join(kel[:en_iyi]).rstrip(',')), cumle(' '.join(kel[en_iyi:]))]


def kisa_baslik(konu, n=58):
    t = konu.rstrip('.!?')
    if len(t) <= n:
        return t
    t = t[:n].rsplit(' ', 1)[0]
    return t.rstrip(',;:') + '…'


# --- akilli konu cozumleyici ---------------------------------------------------
# Kullanici bayrak bilmek zorunda degil: "bi kedi uzaya cıksın komik olsun" ya da
# "karanlik ormanda kayip cocuk" gibi devrik, kisa, Turkce karaktersiz girdiden
# tema, karakter, mekan, duygu ve olay cikarilir.  Tum desenler katla() ile
# ASCII'ye indirilmis metinde, kelime BASINDAN (ek almis hali de tutsun diye)
# aranir; 5+ harfli koklerde tek harflik yazim hatasi da tolere edilir.

# (kok deseni, Turkce tur, varsayilan ad, Ingilizce gorsel tarif, tema ipucu)
KARAKTERLER = [
    (r'kedi|pisi|kedicik|tekir', 'kedi', 'Pamuk',
     'a fluffy little cat with big round eyes, soft fur, pink nose and a tiny bell collar', None),
    (r'kopek|kucu\b|kucucuk kopek|enik', 'köpek', 'Karabaş',
     'a playful little puppy with floppy ears, a wagging tail and a red collar', None),
    (r'tilki', 'tilki', 'Fındık',
     'a small fox cub with big amber eyes, fluffy bright orange fur and a white-tipped tail', 'masal'),
    (r'tavsan', 'tavşan', 'Ponpon',
     'a small white bunny with long floppy ears, a pink nose and a fluffy round tail', 'masal'),
    (r'sincap', 'sincap', 'Fıstık',
     'a tiny red squirrel with a huge bushy tail, bright black eyes and little paws', 'masal'),
    (r'\bayi(cik|lar|ya)?\b', 'ayı', 'Boncuk',
     'a chubby brown bear cub with round ears and a honey-colored belly', 'masal'),
    (r'baykus', 'baykuş', 'Bilge',
     'a small round owl with huge golden eyes, soft brown feathers and tiny round glasses', 'masal'),
    (r'\bkus(cuk|u|lar)?\b|serce', 'kuş', 'Cıvıl',
     'a tiny round blue songbird with a yellow beak and fluffy feathers', 'masal'),
    (r'ejder', 'ejderha', 'Alev',
     'a small friendly green dragon with tiny wings, big shiny eyes and soft rounded horns', 'masal'),
    (r'robot', 'robot', 'Vida',
     'a small cute round robot with a glossy white body, a black glass visor, two glowing cyan '
     'eyes and a thin antenna', 'bilimkurgu'),
    (r'uzayli|alien', 'uzaylı', 'Zorp',
     'a small friendly green alien with three big eyes, two bobbing antennae and a silver suit',
     'bilimkurgu'),
    (r'astronot', 'astronot', 'Deniz',
     'a young astronaut in a bulky white spacesuit with an orange stripe and a round reflective '
     'helmet', 'bilimkurgu'),
    (r'prenses', 'prenses', 'Lale',
     'a young princess with long wavy hair, a small golden crown and a flowing lilac dress', 'masal'),
    (r'sovalye', 'şövalye', 'Cesur',
     'a small brave knight in shiny silver armor with a red cape and a wooden shield', 'masal'),
    (r'cadi', 'cadı', 'Zümrüt',
     'a mischievous little witch with a tall crooked purple hat, a striped scarf and a broomstick',
     'masal'),
    (r'hayalet', 'hayalet', 'Fısıltı',
     'a small translucent glowing white ghost with hollow dark eyes and a wispy tail', 'korku'),
    (r'canavar|yaratik', 'yaratık', 'Gölge',
     'a tall shadowy creature with glowing red eyes and long thin arms, mostly hidden in darkness',
     'korku'),
    (r'dinozor', 'dinozor', 'Dino',
     'a small cute green baby dinosaur with big eyes, tiny arms and orange back spikes', None),
    (r'penguen', 'penguen', 'Paytak',
     'a chubby little penguin with a round white belly, an orange beak and a tiny blue scarf', None),
    (r'kaplumbaga', 'kaplumbağa', 'Tosbik',
     'a small green turtle with a shiny patterned shell and a friendly smile', None),
    (r'aslan', 'aslan', 'Yeleli', 'a young lion cub with a fluffy golden mane and big amber eyes', None),
    (r'kurbaga', 'kurbağa', 'Vırak', 'a small bright green frog with huge eyes and a wide grin', None),
    (r'\bbalik', 'balık', 'Pulcuk', 'a small shiny orange fish with flowing fins and big round eyes', None),
    (r'\bfil(ler|cik)?\b', 'fil', 'Hortum',
     'a baby elephant with big floppy ears, soft grey skin and a curly trunk', None),
    (r'\bfare|\bsican', 'fare', 'Peynir',
     'a tiny grey mouse with big pink ears, long whiskers and a thin tail', None),
    (r'civciv|tavuk', 'civciv', 'Cik', 'a tiny fluffy yellow chick with an orange beak and little wings', None),
    (r'ahtapot', 'ahtapot', 'Mürekkep',
     'a small purple octopus with big friendly eyes and curly tentacles', None),
    (r'\bucak', 'uçak', 'Pırpır',
     'a small cute yellow propeller airplane with big friendly eyes on the cockpit window', None),
    (r'araba|otomobil', 'araba', 'Vınn',
     'a small cute red cartoon car with big headlight eyes and a smiling grille', None),
    (r'dedektif', 'dedektif', 'Kaan',
     'a sharp young detective in a brown trench coat and hat holding a magnifying glass', None),
    (r'bilim insan|bilim adam|profesor', 'bilim insanı', 'Profesör Işık',
     'a quirky scientist with wild white hair, round goggles and a white lab coat', 'bilimkurgu'),
    (r'korsan', 'korsan', 'Kaptan Tuzlu',
     'a cheerful little pirate with an eye patch, a red bandana and a striped shirt', 'masal'),
    (r'\bdede|ihtiyar', 'dede', 'Hasan Dede',
     'a kind old grandpa with a white beard, round glasses, a flat cap and a knitted vest', None),
    (r'\bnine|babaanne|anneanne|\bnene', 'nine', 'Fatma Nine',
     'a sweet old grandma with a silver bun, round glasses and a flowery apron', None),
    (r'\bkiz(cagiz|cik|i)?\b', 'kız', 'Elif',
     'a ten-year-old girl with two dark braids, freckles, a yellow raincoat and red boots', None),
    (r'cocuk|\bogl(an|u)\b|\bbebek', 'çocuk', 'Can',
     'a ten-year-old boy with messy brown hair, big curious eyes, a green hoodie and sneakers', None),
    (r'\badam\b', 'adam', 'Ali', 'a friendly young man with short dark hair, a denim jacket and sneakers', None),
    (r'\bkadin', 'kadın', 'Zeynep', 'a friendly young woman with long dark hair, a red coat and boots', None),
]

# temanin hazir karakteri icin Turkce tur (anlatimda "... adinda kucuk bir X")
TEMA_TUR = {'masal': 'tilki yavrusu', 'komedi': 'kedi', 'korku': 'kız', 'bilimkurgu': 'robot'}

# (desen, Turkce sifat, Ingilizce ozellik, tur: renk | boy | huy)
SIFATLAR = [
    (r'turuncu', 'turuncu', 'orange', 'renk'), (r'kirmizi', 'kırmızı', 'red', 'renk'),
    (r'\bmavi', 'mavi', 'blue', 'renk'), (r'yesil', 'yeşil', 'green', 'renk'),
    (r'\bsari\b', 'sarı', 'yellow', 'renk'), (r'\bmor\b', 'mor', 'purple', 'renk'),
    (r'pembe', 'pembe', 'pink', 'renk'), (r'siyah|kara\b', 'siyah', 'black', 'renk'),
    (r'beyaz|\bak\b', 'beyaz', 'white', 'renk'), (r'\bgri\b', 'gri', 'grey', 'renk'),
    (r'kahverengi', 'kahverengi', 'brown', 'renk'), (r'altin', 'altın renkli', 'golden', 'renk'),
    (r'kucuk|minik|ufak|minnak', 'küçük', 'small', 'boy'),
    (r'\bdev\b|kocaman|buyuk', 'kocaman', 'giant', 'boy'),
    (r'sevimli|tatli|sirin', 'sevimli', 'adorable', 'huy'), (r'sakar', 'sakar', 'clumsy', 'huy'),
    (r'cesur', 'cesur', 'brave', 'huy'), (r'tembel', 'tembel', 'lazy', 'huy'),
    (r'korkak', 'korkak', 'timid', 'huy'), (r'akilli|zeki', 'akıllı', 'clever', 'huy'),
    (r'tombul|sisko|sisman', 'tombul', 'chubby', 'huy'), (r'uykucu', 'uykucu', 'sleepy', 'huy'),
    (r'yasli', 'yaşlı', 'old', 'huy'), (r'yavru', 'yavru', 'baby', 'huy'),
    (r'meraklı|merakli', 'meraklı', 'curious', 'huy'), (r'yalniz', 'yalnız', 'lonely', 'huy'),
]

# (desen, Turkce olay [3. tekil, simdiki genis zaman], Ingilizce olay, baslik, tema ipucu)
NIYETLER = [
    (r'uzay\w*\s+(cik|git|gid|uc)|roket|uzaya', 'uzaya çıkmanın hayalini kurar ve kendi roketini yapar',
     'dreams of going to outer space, builds a homemade rocket and blasts off into the stars',
     '{ad} Uzaya Çıkıyor!', 'bilimkurgu'),
    (r'kayb|kayip|kaybol', 'yolunu kaybeder ve eve dönüş yolunu arar',
     'gets lost and searches anxiously for the way home', '{ad} Kayboldu!', None),
    (r'zaman makine|gecmise|gelecege', 'bir zaman makinesiyle yolculuğa çıkar',
     'travels through time in a homemade time machine', '{ad} Zamanda Yolculukta', 'bilimkurgu'),
    (r'\buc(mak|may|sun|tu|ar|abil|an)|kanat', 'uçmayı öğrenmeye karar verir',
     'tries again and again to learn how to fly', '{ad} Uçmayı Öğreniyor', None),
    (r'hazine|define', 'gizli bir hazinenin peşine düşer',
     'follows an old treasure map to find a hidden treasure', '{ad} ve Kayıp Hazine', 'masal'),
    (r'kurtar', 'başı dertte olan bir dostunu kurtarmaya koşar',
     'rushes to rescue a friend in trouble', '{ad} Kurtarmaya Koşuyor', None),
    (r'arkadas|dost', 'yeni bir arkadaş arar',
     'sets out to make a new friend', '{ad} Yeni Bir Arkadaş Arıyor', None),
    (r'\byaris(a|ta|ir|iyor|mak|maya)?\b|yarisma', 'büyük bir yarışa katılır', 'enters a big exciting race', '{ad} Büyük Yarışta', None),
    (r'pasta|\bkek|pisir|yemek yap|asci', 'dev bir pasta yapmaya kalkışır',
     'attempts to bake a giant cake', '{ad} ve Dev Pasta', 'komedi'),
    (r'\bkac(ar|iyor|sin|mak|is)|kovala', 'peşindeki gizemli gölgeden kaçar',
     'runs away from a mysterious shadow chasing it', '{ad} Kaçıyor!', 'korku'),
    (r'\bdans', 'dans yarışmasında sahneye çıkar', 'performs on stage in a dance contest',
     '{ad} Sahnede!', 'komedi'),
    (r'uyuyam|uyku', 'bir türlü uyuyamaz ve geceyi maceraya çevirir',
     'cannot fall asleep and turns the night into an adventure', '{ad} Uyuyamıyor', 'masal'),
    (r'\bses(ler|i)?\b|fisilti|ciglik', 'gece yarısı tuhaf sesler duyar',
     'hears strange whispers in the middle of the night', '{ad} ve Gece Yarısı Sesleri', 'korku'),
    (r'sinyal|mesaj', 'gizemli bir sinyal yakalar', 'picks up a mysterious signal',
     '{ad} ve Gizemli Sinyal', 'bilimkurgu'),
    (r'dogum gun', 'unutulan doğum gününü kutlamaya çalışır',
     'tries to throw a surprise birthday party', '{ad} ve Doğum Günü Sürprizi', 'komedi'),
    (r'kardan adam|kar yag', 'ilk kez kar görür ve kardan adam yapar',
     'sees snow for the first time and builds a snowman', '{ad} ve İlk Kar', 'masal'),
    (r'fener|isik|\byak', 'sönen ışığı yeniden yakmak ister',
     'wants to relight a light that has gone out', '{ad} ve Sönen Işık', 'masal'),
]
TEMA_NIYET = {
    'masal': ('büyük bir maceraya atılır', 'sets off on a big magical adventure',
              '{ad} ve Büyük Macera'),
    'komedi': ('kendini bir anda komik bir karmaşanın ortasında bulur',
               'suddenly finds itself in the middle of a hilarious mess',
               '{ad} Yine Ortalığı Karıştırdı'),
    'korku': ('karanlıktan gelen tuhaf seslerin peşine düşer',
              'follows strange sounds into the dark', '{ad} ve Karanlıktaki Ses'),
    'bilimkurgu': ('yıldızlardan gelen gizemli bir sinyal yakalar',
                   'picks up a mysterious signal from deep space',
                   '{ad} ve Yıldızlardan Gelen Sinyal'),
}

# Tema ipuclari: (acik tarz istegi -> 3 puan, konu kelimesi -> 1 puan)
TEMA_ACIK = {
    'komedi': r'komik|komedi|eglenceli|guldur|gulunc|mizah|kahkaha|espri|\bsaka|absurt|komiklik',
    'korku': r'korku|korkunc|gerilim|urkutucu|dehset|tekinsiz|kabus',
    'bilimkurgu': r'bilim ?kurgu|sci-?fi|fantastik bilim|futuristik',
    'masal': r'masal|evvel zaman|bir varmis',
}
TEMA_KONU = {
    'komedi': r'sakar|sacma|beceriksiz|tembel|sisko|tombul|pasta|dans|haha|hihi',
    'korku': r'karanlik|hayalet|canavar|lanet|zombi|vampir|mezar|terk ?edil|perili|golge|ciglik|'
             r'geceyarisi|kayip|kaybol|yaratik|bodrum|tavan arasi',
    'bilimkurgu': r'uzay|robot|gelecek|uzayli|gezegen|roket|yapay zeka|zaman makine|lazer|siber|'
                  r'android|galaksi|astronot|teknoloji|yildiz gemi',
    'masal': r'prenses|peri\b|perisi|ejder|sihir|buyu|kral|sovalye|cadi|tavsan|tilki|cuce|padisah|'
             r'sato|orman|hazine',
}
TEMA_SIRA = ('masal', 'komedi', 'korku', 'bilimkurgu')     # beraberlikte oncelik

# (desen, Turkce duygu, Ingilizce ruh hali)
DUYGULAR = [
    (r'huzun|uzgun|agla|yalniz|ozle', 'hüzünlü', 'bittersweet, emotional, gentle melancholy that turns hopeful'),
    (r'heyecan|aksiyon|hizli|macera', 'heyecanlı', 'thrilling, high-energy, adventurous'),
    (r'korku|gerilim|karanlik|urkutucu', 'gerilimli', 'tense, suspenseful, eerie'),
    (r'komik|eglenceli|neseli|mutlu|sevin|guldur', 'neşeli', 'joyful, upbeat, playful'),
    (r'huzur|sakin|uyku|dingin', 'huzurlu', 'calm, cozy, peaceful'),
    (r'romantik|\bask\b|sevgi', 'sıcak', 'warm, tender, heartfelt'),
]
TEMA_DUYGU = {'masal': ('sıcak', 'warm, heartwarming, magical'),
              'komedi': ('neşeli', 'joyful, upbeat, playful'),
              'korku': ('gerilimli', 'tense, suspenseful, eerie'),
              'bilimkurgu': ('heyecanlı', 'thrilling, epic, awe-inspiring')}

ISTEK_KALIBI = r'\b(olsun|olsn|olsun|yap|yapsana|yapalim|istiyorum|isterim|lutfen|bi)\b|' \
               r'\w+(sin|sın|sun|sün)\b'
KELIME = r"[0-9A-Za-zÇĞİÖŞÜçğıöşüÂâÎîÛû']+"


def _tek_hata(a, b):
    """a ile b arasinda en fazla 1 duzenleme (ekleme/silme/degistirme) var mi."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    if len(a) > len(b):
        a, b = b, a
    for i in range(len(b)):
        if b[:i] + b[i + 1:] == a:
            return True
    return False


def _konum(desen, k, kelimeler):
    """Desenin metindeki ilk konumu (tek harf hatasi toleransiyla) ya da None."""
    m = re.search(desen, k)
    if m:
        return m.start()
    if _bul(desen, ' ', kelimeler):
        for kok in desen.split('|'):
            if re.fullmatch(r'[a-z]{5,}', kok):
                for w in kelimeler:
                    if _bul(kok, ' ', [w]):
                        return k.find(' %s' % w) + 1
    return None


def _bul(desen, k, kelimeler=None):
    """Katlanmis metinde desen; yoksa 5+ harfli duz koklerde tek harf hatasi."""
    if re.search(desen, k):
        return True
    if kelimeler is None:
        return False
    for kok in desen.split('|'):
        if not re.fullmatch(r'[a-z]{5,}', kok):
            continue
        for w in kelimeler:
            if len(w) >= len(kok) - 1 and (_tek_hata(w[:len(kok)], kok)
                                            or _tek_hata(w[:len(kok) + 1], kok)
                                            or _tek_hata(w[:len(kok) - 1], kok)):
                return True
    return False


def daginik_mi(ham):
    """Girdi 'konu cumlesi' olarak dogrudan kullanilamayacak kadar daginik mi?"""
    kel = re.findall(KELIME, ham)
    if len(kel) < 6:
        return True
    if re.search(ISTEK_KALIBI, katla(ham)):
        return True
    return not re.search(r'[.!?]\s*$', ham.strip()) and len(kel) < 10


def cozumle(ham):
    """Daginik Turkce girdiden tema/karakter/mekan/duygu/olay cikarir (LLM'siz)."""
    k = ' ' + re.sub(r'\s+', ' ', katla(ham)) + ' '
    k = k.replace('gece yarisi', 'geceyarisi')      # "yaris" ile karismasin
    kel = re.findall(r'[a-z]+', k)
    sonuc = dict(ham=ham.strip(), daginik=daginik_mi(ham), nedenler=[])

    # karakter
    # ozne genelde once gelir: "prenses ejderhayi kurtarsin" -> prenses
    kar, kar_poz = None, 10 ** 9
    for desen, tur, ad, en, ipucu in KARAKTERLER:
        poz = _konum(desen, k, kel)
        if poz is not None and poz < kar_poz:
            kar, kar_poz = dict(tur=tur, ad=ad, en=en, ipucu=ipucu), poz
    # ozel ad: "adi Mavis" / "ismi ..." ya da cumle icinde Buyuk harfle baslayan kelime
    ozgun = re.findall(KELIME, ham)
    ad_ozel = ''
    for i, w in enumerate(ozgun):
        wk = katla(w)
        if wk in ('adi', 'ismi', 'adli', 'isimli') and i + 1 < len(ozgun) and wk in ('adi', 'ismi'):
            ad_ozel = ozgun[i + 1]
            break
        if wk in ('adli', 'isimli') and i > 0:
            ad_ozel = ozgun[i - 1]
            break
    if not ad_ozel:
        for i, w in enumerate(ozgun):
            if i > 0 and w[:1].isupper() and not w.isupper() and len(w) > 2:
                ad_ozel = w
                break
    if ad_ozel:
        ad_ozel = re.split(r"'", ad_ozel)[0]
        ad_ozel = ad_ozel[:1].upper() + ad_ozel[1:]
    sonuc['karakter'] = kar
    sonuc['ad'] = ad_ozel or (kar['ad'] if kar else '')

    # sifatlar (ozel ad sifat sayilmasin: "Mavi adli balik")
    ks = k.replace(' %s ' % katla(ad_ozel), ' ') if ad_ozel else k
    sif = [(tr, en, t) for d, tr, en, t in SIFATLAR if _bul(d, ks)]
    sonuc['sifatlar'] = sif

    # mekan + zaman
    sonuc['mekan_en'], sonuc['mekan_tr'] = mekan_bul(ham)
    sonuc['gece'] = bool(re.search(r'karanlik|\bgece|zifiri|ay isig', k))
    sonuc['karanlik'] = bool(re.search(r'karanlik|zifiri', k))

    # olay / niyet
    niy = None
    for d, tr, en, bas, ipucu in NIYETLER:
        if _bul(d, k):
            niy = dict(tr=tr, en=en, baslik=bas, ipucu=ipucu)
            break
    sonuc['niyet'] = niy

    # tema puanlama
    puan = dict((t, 0) for t in TEMA_SIRA)
    for t in TEMA_SIRA:
        for m in re.finditer(TEMA_ACIK[t], k):
            puan[t] += 5
            sonuc['nedenler'].append('%s:"%s"' % (t, m.group(0)))
        for m in re.finditer(TEMA_KONU[t], k):
            puan[t] += 1
            sonuc['nedenler'].append('%s:%s' % (t, m.group(0)))
    if kar and kar['ipucu']:
        puan[kar['ipucu']] += 1
    if niy and niy['ipucu']:
        puan[niy['ipucu']] += 1
    en_iyi = max(TEMA_SIRA, key=lambda t: (puan[t], -TEMA_SIRA.index(t)))
    sonuc['tema'] = en_iyi if puan[en_iyi] > 0 else 'masal'
    sonuc['tema_puan'] = puan

    # duygu
    duy = None
    for d, tr, en in DUYGULAR:
        if re.search(d, k):
            duy = (tr, en)
            break
    sonuc['duygu'] = duy
    return sonuc


def _tanim(sifatlar, tur):
    """'kucuk turuncu bir kedi'.  Boy sifati yoksa 'kucuk' eklenir."""
    yetiskin = tur in ('dede', 'nine', 'adam', 'kadın', 'bilim insanı', 'dedektif', 'korsan') \
        or any(s == 'yaşlı' for s, _, _ in sifatlar)
    boy = [s for s, _, t in sifatlar if t == 'boy'][:1] or ([] if yetiskin else ['küçük'])
    huy = [s for s, _, t in sifatlar if t == 'huy'][:1]
    renk = [s for s, _, t in sifatlar if t == 'renk'][:1]
    return ' '.join(boy + huy + renk + ['bir', tur])


def _loc(coz):
    loc = coz.get('mekan_tr') or ''
    if loc and coz.get('gece') and not coz.get('karanlik'):
        if not loc.startswith(('uzay', "Ay'")):
            loc = 'bir gece ' + loc
    elif loc and coz.get('gece') and not loc.startswith(('karanlık', 'uzay', "Ay'", 'bulut')):
        if loc.startswith('bir ') or ' bir ' in loc:
            loc = re.sub(r'(^|\s)bir ', r'\1karanlık bir ', loc, count=1)
        elif re.search(r'(lar|ler)(da|de|ta|te)$', loc):
            loc = 'karanlık ' + loc
        else:
            loc = 'karanlık bir ' + loc
    elif not loc and coz.get('gece'):
        loc = 'karanlık bir gecede' if coz.get('karanlik') else 'bir gece'
    return loc


def konu_cumleleri(coz, tema, ad, tur):
    """(konu cumlesi, anlatim repligi, youtube basligi) - duzgun Turkce."""
    niy = coz.get('niyet') or dict(zip(('tr', 'en', 'baslik'), TEMA_NIYET[tema]))
    c2 = dict(coz)
    olay = katla(niy['tr'])
    # olay mekani/zamani zaten iceriyorsa tekrarlama: "uzayin derinliklerinde ... uzaya cikar"
    if c2.get('mekan_tr') and any(w[:4] in olay for w in katla(c2['mekan_tr']).split()
                                  if len(w) >= 4):
        c2['mekan_tr'] = None
    if 'gece' in olay:
        c2['gece'] = c2['karanlik'] = False
    loc = _loc(c2)
    tanim = _tanim(coz.get('sifatlar', []), tur)
    if loc:
        konu = '%s, %s adında %s %s.' % (loc[:1].upper() + loc[1:], ad, tanim, niy['tr'])
        on = '' if (re.search(r'gece|gün', loc) or 'gece' in olay) else 'Bir gün '
        replik = '%s%s %s %s.' % (on, loc, ad, niy['tr'])
        replik = replik[:1].upper() + replik[1:]
    else:
        konu = '%s adında %s %s.' % (ad, tanim, niy['tr'])
        replik = '%s %s %s.' % ('Bir gece' if 'gece' in olay else 'Bir gün', ad, niy['tr'])
    return konu, replik, niy['baslik'].format(ad=ad), niy['en']


def _ascii_ad(ad):
    return ' '.join(w[:1].upper() + w[1:] for w in slug(ad, 40).split('_') if w) or 'Hero'


# --- yerel vLLM -------------------------------------------------------------
VLLM_VARSAYILAN = os.environ.get('OTONOM_VLLM_URL') or os.environ.get('VLLM_URL') \
    or 'http://127.0.0.1:8000/v1'

LLM_SISTEM = (
    'Sen YouTube Shorts icin kisa animasyon bolumleri planlayan bir senaristsin. '
    'Yalnizca gecerli JSON dondur, aciklama yazma.')
LLM_SABLON = """Kullanicinin ham istegi (devrik, kisa ya da yazim hatali olabilir): {konu}
Tema: {tema}
Karakter: {karakter}
Yerel cozumleyicinin tahmini: {ipucu}
Bolum no: {bolum}

Once istegi anla (yazim hatalarini kendin duzelt), sonra 60 saniyelik dikey bir Shorts bolumu
planla: 4 plan, her planda 3 ardisik 5 saniyelik klip (ilk klip sahneyi kurar, sonraki ikisi ayni
cekimin devamidir; kamera ayni mekanda kalir). Dort plan sirasiyla: giris, olay, doruk, cozum.

JSON semasi:
{{
 "tema": "masal | komedi | korku | bilimkurgu (Tema sabitse aynen yaz)",
 "konu_tr": "istegin duzgun, akici, tek cumlelik Turkce hali",
 "ad": "ana karakterin kisa Turkce adi",
 "baslik": "en fazla 55 karakterlik merak uyandiran Turkce baslik",
 "karakter_en": "karakterin INGILIZCE gorsel tarifi (renkler, kiyafet, oran) tek cumle",
 "planlar": [
   {{"yer_en": "INGILIZCE sinematik mekan tarifi (genis plan)",
     "zemin_en": "INGILIZCE: yakin planda karakterin bastigi YEREL zemin, or. 'the rocky grassy ground directly in front of the lighthouse base'",
     "klipler_en": ["INGILIZCE eylem 1", "eylem 2", "eylem 3"]}}
   ... toplam 4 plan
 ],
 "anlatim": ["8 adet akici Turkce anlatici repligi, her biri en fazla 12 kelime, rakam yok"],
 "hashtagler": ["#...", "... en fazla 6 adet, Turkce"]
}}
Kurallar: eylemler hizli ve gorunur hareket icersin (yavas cekim yok), ekranda yazi olmasin,
karakter her klipte ayni gorunsun. Anlatim dogru imlali, sicak ve tema tonunda olsun; 3. replik
konuyu anlatsin, son replik "devami bir sonraki bolumde" anlaminda bitsin."""


def _http_json(url, veri=None, sure=2.0):
    data = json.dumps(veri).encode() if veri is not None else None
    req = urllib.request.Request(url, data=data,
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=sure) as r:
        return json.loads(r.read().decode('utf-8'))


def vllm_yokla(url, model=''):
    """vLLM ayaktaysa kullanilacak model adini, degilse '' dondurur."""
    try:
        j = _http_json(url.rstrip('/') + '/models', sure=2.0)
        ids = [m.get('id') for m in j.get('data', []) if m.get('id')]
    except Exception:
        return ''
    if model:
        return model if (model in ids or not ids) else ''
    return ids[0] if ids else ''


def _json_ayikla(metin):
    metin = re.sub(r'^```(?:json)?|```$', '', metin.strip(), flags=re.M)
    i, j = metin.find('{'), metin.rfind('}')
    if i < 0 or j <= i:
        raise ValueError('JSON bulunamadi')
    return json.loads(metin[i:j + 1])


def vllm_icerik(url, model, konu, tema, karakter, bolum, tohum, log=print, ipucu=''):
    """LLM'den hikaye ayrintilarini ister; gecerli alanlari dondurur.
    Gecersiz alanlar dondurulmez (sablona duser), hata durumunda {}."""
    istek = dict(model=model, temperature=0.7, max_tokens=2200, seed=tohum,
                 messages=[{'role': 'system', 'content': LLM_SISTEM},
                           {'role': 'user', 'content': LLM_SABLON.format(
                               konu=konu, tema=tema or '(sen sec)',
                               karakter=karakter or '(istekten cikar ya da sen sec)',
                               ipucu=ipucu or '-', bolum=bolum)}])
    try:
        j = _http_json(url.rstrip('/') + '/chat/completions', istek, sure=180.0)
        ham = _json_ayikla(j['choices'][0]['message']['content'])
    except Exception as e:
        log('[planlayici] vLLM cevabi kullanilamadi (%s); sablona dusuluyor' % e)
        return {}
    out = {}
    t = ham.get('tema')
    if isinstance(t, str) and katla(t).strip() in TEMALAR:
        out['tema'] = katla(t).strip()
    kt = ham.get('konu_tr')
    if isinstance(kt, str) and 8 <= len(kt.strip()) <= 220:
        out['konu_tr'] = cumle(kt)
    ad = ham.get('ad')
    if isinstance(ad, str) and 0 < len(ad.strip()) <= 24 and len(ad.split()) <= 3:
        out['ad'] = ad.strip()
    b = ham.get('baslik')
    if isinstance(b, str) and 3 <= len(b.strip()) <= 70:
        out['baslik'] = b.strip()
    k = ham.get('karakter_en')
    if isinstance(k, str) and 10 <= len(k) <= 400:
        out['karakter_en'] = k.strip()
    p = ham.get('planlar')
    if (isinstance(p, list) and len(p) == PLAN_SAYISI and all(
            isinstance(x, dict) and isinstance(x.get('yer_en'), str)
            and isinstance(x.get('klipler_en'), list) and len(x['klipler_en']) == KLIP_PLAN
            and all(isinstance(c, str) and 10 <= len(c) <= 400 for c in x['klipler_en'])
            for x in p)):
        out['planlar'] = [dict(yer_en=x['yer_en'].strip(),
                               zemin_en=(x.get('zemin_en') or '').strip()
                               if isinstance(x.get('zemin_en'), str) else '',
                               klipler_en=[c.strip() for c in x['klipler_en']]) for x in p]
    a = ham.get('anlatim')
    if isinstance(a, list) and len(a) == len(PENCERELER) and all(isinstance(x, str) for x in a):
        out['anlatim'] = [cumle(x) for x in a]
    h = ham.get('hashtagler')
    if isinstance(h, list):
        hs = ['#' + re.sub(r'[^\wçğıöşüÇĞİÖŞÜ]', '', str(x).lstrip('#')) for x in h]
        out['hashtagler'] = [x for x in hs if len(x) > 2][:6]
    eksik = {'tema', 'konu_tr', 'ad', 'baslik', 'karakter_en', 'planlar', 'anlatim',
             'hashtagler'} - set(out)
    log('[planlayici] vLLM (%s) alanlari: %s%s' % (
        model, ', '.join(sorted(out)) or '-',
        ('  | sablondan: ' + ', '.join(sorted(eksik))) if eksik else ''))
    return out


# --- plan -------------------------------------------------------------------
def tohum_hesapla(konu, tema, bolum):
    h = hashlib.sha1(('%s|%s|%d' % (konu.strip(), tema, bolum)).encode('utf-8')).hexdigest()
    return int(h[:8], 16) % 900000 + 1000


def planla(konu, tema=None, karakter='', bolum_no=1, karakter_en='', llm='oto',
           vllm_url=VLLM_VARSAYILAN, vllm_model='', tohum=None, log=print):
    """Bellekte plan uretir: dict(prompts, captions, youtube, meta).

    tema ve karakter OPSIYONEL: verilmezse girdiden akilli konu cozumleyiciyle
    (ya da yerel vLLM ile) cikarilir.  Daginik girdi ("bi kedi uzaya cıksın")
    duzgun bir konu cumlesine ve anlatim repligine cevrilir."""
    ham = re.sub(r'\s+', ' ', konu or '').strip()
    if len(re.findall(KELIME, ham)) < 1 or len(ham) < 3:
        raise ValueError('konu bos ya da cok kisa')
    if tema in (None, '', 'oto'):
        tema = None
    elif tema not in TEMALAR:
        raise ValueError('bilinmeyen tema %r (gecerli: %s)' % (tema, ', '.join(TEMA_ADLARI)))

    coz = cozumle(ham)
    tema_kaynak = 'kullanici' if tema else 'cozumleyici'
    tema = tema or coz['tema']
    tohum = tohum_hesapla(ham, tema, bolum_no) if tohum is None else int(tohum)
    ipucu = 'tema=%s, karakter=%s, mekan=%s, duygu=%s, olay=%s' % (
        tema, coz['karakter']['tur'] if coz['karakter'] else '-', coz['mekan_tr'] or '-',
        coz['duygu'][0] if coz['duygu'] else '-', coz['niyet']['tr'] if coz['niyet'] else '-')

    kaynak, llm_out = 'sablon', {}
    if llm != 'kapali':
        model = vllm_yokla(vllm_url, vllm_model)
        if model:
            llm_out = vllm_icerik(vllm_url, model, ham, tema if tema_kaynak == 'kullanici' else '',
                                  karakter, bolum_no, tohum, log, ipucu=ipucu)
            if llm_out:
                kaynak = 'vllm:' + model
        else:
            log('[planlayici] yerel vLLM yok (%s); akilli Turkce cozumleyici + sablon' % vllm_url)
        if llm == 'zorunlu' and not llm_out:
            raise RuntimeError('--llm zorunlu verildi ama vLLM kullanilamadi (%s)' % vllm_url)
    if tema_kaynak != 'kullanici' and llm_out.get('tema'):
        tema, tema_kaynak = llm_out['tema'], 'vllm'
    T = TEMALAR[tema]
    rnd = random.Random(tohum)

    # --- karakter: kullanici > vLLM > cozumleyici > temanin hazir karakteri
    kar = coz['karakter']
    if karakter:
        ad = ad_coz(karakter, T['ad'])
        tur = kar['tur'] if kar else 'kahraman'
        # Wan'in umT5 metin kodlayicisi cok dilli; Turkce tarif de calisir,
        # ama Ingilizce tarif (--karakter-en ya da vLLM) daha tutarli sonuc verir.
        kar_en = karakter.strip()
    elif kar:
        ad = coz['ad'] or kar['ad']
        tur = kar['tur']
        ozellik = [en for _, en, t in coz['sifatlar'] if t in ('boy', 'huy')]
        renk = [en for _, en, t in coz['sifatlar'] if t == 'renk']
        tarif = kar['en'][2:] if kar['en'].startswith('a ') else kar['en']
        if renk:
            # tarifteki ilk rengi kullanicinin rengiyle degistir (celiskili "white ... orange" olmasin)
            renkler = (r'\b(white|orange|brown|green|blue|yellow|red|grey|purple|pink|black|golden)\b'
                       r'(?= (body|fur|feathers|shell|skin|coat|suit|hoodie))')
            tarif, n = re.subn(renkler, renk[0], tarif, count=1)
            if not n:
                tarif = '%s %s' % (renk[0], tarif)
        kar_en = '%s, a %s%s' % (_ascii_ad(ad), (' '.join(ozellik) + ' ') if ozellik else '', tarif)
    else:
        ad = coz['ad'] or T['ad']
        tur = TEMA_TUR[tema]
        kar_en = T['karakter_en']
    if llm_out.get('ad') and not karakter:
        ad = llm_out['ad']
    if karakter_en:
        kar_en = karakter_en.strip()
    elif 'karakter_en' in llm_out:
        kar_en = llm_out['karakter_en']
    elif karakter:
        log('[planlayici] ipucu: --karakter-en ile Ingilizce gorsel tarif verirseniz '
            'karakter kliplerde daha tutarli kalir')

    # --- konu cumlesi: daginik girdi duzgun Turkceye cevrilir
    konu_tr, konu_replik, baslik_tr, olay_en = konu_cumleleri(coz, tema, ad, tur)
    if llm_out.get('konu_tr'):
        konu, konu_replik = llm_out['konu_tr'], llm_out['konu_tr']
    elif coz['daginik']:
        konu = konu_tr
    else:
        konu = cumle(ham)            # zaten duzgun cumle: kullanicinin sozu korunur
        baslik_tr = ''
        if not kisa_cumle(konu):
            konu_replik = konu       # (kisa cumle iceriyorsa uretilmis replik kalir)
    duygu_tr, duygu_en = coz['duygu'] or TEMA_DUYGU[tema]
    log('[planlayici] cozumleme: tema=%s (%s) | karakter=%s (%s) | mekan=%s | duygu=%s%s'
        % (tema, tema_kaynak, ad, tur, coz['mekan_tr'] or '(tema varsayilani)', duygu_tr,
           ' | girdi duzeltildi' if konu != cumle(ham) else ''))
    log('[planlayici] konu: %s' % konu)

    dunya = coz['mekan_en'] or T['dunya_en']
    # bolum boyu isik/zaman kilidi: gece<->gunduz planlar arasinda asla degismez
    zaman = SABIT_ZAMAN.get(tema) or ('gece' if coz['gece'] else 'gunduz')
    kilit = ISIK_KILIDI[tema][zaman]
    vurgu = list(T['isik'])
    ifade = "%s's %s." % (_ascii_ad(ad), IFADE[tema])
    neg = ', '.join([NEGATIF_TEMEL, NEGATIF_KARAKTER, NEGATIF_SUREKLILIK, T['neg_ek']])

    # --- prompts.json
    klipler = []
    for pi in range(PLAN_SAYISI):
        if 'planlar' in llm_out:
            yer = re.sub(ABARTILI_ISIK, kanon.AY_KURALI,
                         llm_out['planlar'][pi]['yer_en'], flags=re.I)
            eylemler = [re.sub(ABARTILI_ISIK, kanon.AY_KURALI, e, flags=re.I)
                        for e in llm_out['planlar'][pi]['klipler_en']]
        else:
            yer = dunya
            # mekan ayrica 'Setting:' olarak yaziliyor; eylemde tekrarlama
            eylemler = [e.format(dunya='the setting') for e in T['planlar'][pi]]
        for ki in range(KLIP_PLAN):
            no = pi * KLIP_PLAN + ki
            eylem = eylemler[ki]
            kadraj = kadraj_bul(eylem, (ad, _ascii_ad(ad)))
            devam = '' if ki == 0 else ('Continuous follow-up of the same shot, same place%s. '
                                        % ('' if kadraj == 'uzak' else ', same character'))
            hikaye = '' if ('planlar' in llm_out or kadraj == 'uzak') else 'Story: the hero %s. ' % olay_en
            giris = (GIRIS_KURALI + ' ') if (ki == 0 and kadraj != 'uzak') else ''
            # cekim tipine gore: uzak -> karakter tarifi YOK; yakin -> uzak mekan YOK, yerel zemin
            if kadraj == 'yakin':
                yerel = YAKIN_ZEMIN.get(yer, '')
                if 'planlar' in llm_out:
                    yerel = llm_out['planlar'][pi].get('zemin_en', '')
                if not yerel or re.search(r'floating|hovering|island above', yerel):
                    yerel = 'the ground right in front of the main landmark'
                mekan = 'Setting: %s.' % yerel.rstrip('.')
            else:
                mekan = 'Setting: %s.' % yer.rstrip('.')
            if kadraj == 'uzak':
                karakter_metni, zemin = '', ZEMIN_UZAK
            elif kadraj == 'genis':
                # genis planda da kimlik kurulur (sonraki I2V klipleri bundan devam eder):
                # tarifin kisa hali, ilk iki ozellik
                kisa = ','.join(kar_en.split(',')[:3]).rstrip('.')
                karakter_metni = 'The hero, small in the frame: %s. %s %s' % (kisa, ifade, GOVDE_KURALI)
                zemin = ZEMIN_KURALI
            else:
                karakter_metni = 'Main character (keep identical in every frame): %s. %s %s' % (
                    kar_en.rstrip('.'), ifade, GOVDE_KURALI)
                zemin = ZEMIN_KURALI
            kamera, eylem_kalan = kamera_one_al(eylem, kadraj)
            prompt = ' '.join(x for x in [
                ZAMAN_BASI[zaman], '%s; accents: %s.' % (kilit, vurgu[pi]), KILIT_KURALI,
                kamera, zemin,
                devam + eylem_kalan, giris + hikaye + mekan, 'Mood: %s.' % duygu_en, karakter_metni,
                T['stil'] + '.', HIZ_POZITIF, HAREKET_KURALI, 'Clean uncluttered frame.' + HIZ_IPUCU,
            ] if x)
            klipler.append(dict(
                id='s%d_%02d' % (pi + 1, ki + 1), shot='s%d' % (pi + 1), part=ki + 1,
                parts=KLIP_PLAN, start=round(no * KLIP_SN, 3), dur=KLIP_SN,
                mod='t2v' if ki == 0 else 'i2v', kadraj=kadraj,
                prompt=re.sub(r'\s+', ' ', prompt).strip(), negative=neg,
                seed=tohum + (pi + 1) * 101 + (ki + 1) * 7, caption_tr=[]))

    # --- anlatim replikleri
    if 'anlatim' in llm_out:
        satirlar = list(llm_out['anlatim'])
        for i, slot in enumerate(T['anlatim']):
            if kisa_cumle(satirlar[i]):
                yedek = konu_replik if slot is None else \
                    rnd.choice(slot).format(ad=ad, tanim=_tanim(coz['sifatlar'], tur))
                log('[planlayici] vLLM repligi cok kisa (TTS kekeler), sablonla degisti: %r -> %r'
                    % (satirlar[i], yedek))
                satirlar[i] = yedek
    else:
        satirlar = []
        for slot in T['anlatim']:
            satirlar.append(None if slot is None else
                            rnd.choice(slot).format(ad=ad, tanim=_tanim(coz['sifatlar'], tur)))
        # konu: 3. ve gerekirse 4. pencere
        parcalar = konu_bol(konu_replik, PENCERELER[2], PENCERELER[3])
        satirlar[2] = parcalar[0]
        if len(parcalar) > 1:
            satirlar[3] = parcalar[1]
    uyarilar = []
    captions = []
    for (t0, t1), s in zip(PENCERELER, satirlar):
        s = cumle(s)
        tah = konusma_sn(s)
        if tah > (t1 - t0) * ATEMPO_MAX:
            uyarilar.append('replik pencereye sigmayabilir (%.1f sn tahmin, %.1f sn pencere): %s'
                            % (tah, t1 - t0, s))
        captions.append(dict(t0=t0, t1=t1, text=s))
        # klibe de isle (insan okumasi icin; assemble captions.json'u okur)
        for c in klipler:
            if c['start'] <= t0 < c['start'] + c['dur']:
                c['caption_tr'].append(s)
    baslik = llm_out.get('baslik') or baslik_tr or kisa_baslik(konu)
    titles = [dict(t0=ACILIS[0], t1=ACILIS[1], text=baslik, sub='Bölüm %d' % bolum_no),
              dict(t0=KAPANIS[0], t1=KAPANIS[1], text=KAPANIS_METNI, sub='Bölüm %d' % bolum_no)]
    caps = dict(captions=captions, titles=titles)

    # --- youtube.json
    etiketler = T['hashtag'] + llm_out.get('hashtagler', [])
    hs = []
    for h in ['#Shorts'] + etiketler + ['#MertEngine', '#Bölüm%d' % bolum_no]:
        if h.lower() not in [x.lower() for x in hs]:
            hs.append(h)
    hs = hs[:12]                       # YouTube 15'ten fazlasinda hepsini yok sayar
    yt_baslik = '%s | Bölüm %d #Shorts' % (baslik, bolum_no)
    if len(yt_baslik) > 100:
        yt_baslik = '%s… | Bölüm %d #Shorts' % (baslik[:100 - 20].rstrip(), bolum_no)
    aciklama = '\n'.join([
        konu, '',
        ' '.join(c['text'] for c in captions[:2]), '',
        'Bölüm %d · %s serisi' % (bolum_no, tema), 'Mert Engine ile üretildi.', '',
        ' '.join(hs)])
    youtube = dict(
        baslik=yt_baslik, aciklama=aciklama[:4900], hashtagler=hs,
        etiketler=[h.lstrip('#') for h in hs if h != '#Shorts'][:15],
        kategori_id='1', dil='tr', cocuklara_ozel=False,
        kapak_saniyesi=16.0, sure_sn=TOPLAM_SN, bolum_no=bolum_no, tema=tema)

    meta = dict(konu=konu, ham_girdi=ham, tema=tema, tema_kaynak=tema_kaynak, tur=tur,
                duygu=duygu_tr, mekan_tr=coz['mekan_tr'], daginik_girdi=coz['daginik'],
                tema_puan=coz['tema_puan'], karakter=karakter, ad=ad, karakter_en=kar_en,
                bolum_no=bolum_no, tohum=tohum, kaynak=kaynak, dunya_en=dunya,
                zaman=zaman, isik_kilidi=kilit, muzik_turu=T['muzik'], tts_profil=T['profil'], tts_stil=T['tts_stil'],
                sure_sn=TOPLAM_SN, uyarilar=uyarilar)
    return dict(prompts=klipler, captions=caps, youtube=youtube, meta=meta)


def dogrula(plan):
    """Plan semasini dogrular; hata listesini dondurur (bos = gecerli)."""
    h = []
    ps = plan['prompts']
    if len(ps) != PLAN_SAYISI * KLIP_PLAN:
        h.append('klip sayisi %d, beklenen %d' % (len(ps), PLAN_SAYISI * KLIP_PLAN))
    if len({c['id'] for c in ps}) != len(ps):
        h.append('klip id tekrari var')
    if abs(sum(c['dur'] for c in ps) - TOPLAM_SN) > 1e-6:
        h.append('toplam sure %.2f sn, beklenen %.0f' % (sum(c['dur'] for c in ps), TOPLAM_SN))
    t = 0.0
    for c in ps:
        for k in ('id', 'shot', 'part', 'start', 'dur', 'prompt', 'negative', 'seed'):
            if k not in c:
                h.append('%s: %s alani yok' % (c.get('id'), k))
        if abs(c['start'] - t) > 1e-6:
            h.append('%s: baslangic %.2f, beklenen %.2f' % (c['id'], c['start'], t))
        t += c['dur']
        if HIZ_IPUCU.strip() not in c['prompt'] or 'slow motion' not in c['negative']:
            h.append('%s: yavas cekim engelleyici eksik' % c['id'])
        if 'duplicate character' not in c['negative']:
            h.append('%s: karakter negatifi eksik' % c['id'])
        if 'day-night switch' not in c['negative']:
            h.append('%s: sureklilik negatifi eksik' % c['id'])
        if not any(c['prompt'].startswith(z) for z in ZAMAN_BASI.values()):
            h.append('%s: isik/zaman kilidi promptun basinda degil' % c['id'])
        for ad, kural in (('hareket', HAREKET_KURALI), ('isik/stil kilidi', KILIT_KURALI)):
            if kural not in c['prompt']:
                h.append('%s: %s kurali eksik' % (c['id'], ad))
        kd = c.get('kadraj', 'yakin')
        # kamera hareketi isik kilidinden hemen sonra, en basta olmali (ortada gomulu degil)
        kilit_sonrasi = c['prompt'].split(KILIT_KURALI, 1)[-1][:300]
        if KILIT_KURALI not in c['prompt'] or not re.search(KAMERA_DESENI, kilit_sonrasi, re.I):
            h.append('%s: kamera hareketi isik kilidinden hemen sonra degil (ortaya gomulmus)' % c['id'])
        if kd != 'uzak' and ZEMIN_KURALI not in c['prompt']:
            h.append('%s: bagli zemin kurali eksik' % c['id'])
        if c['part'] == 1 and kd != 'uzak' and GIRIS_KURALI not in c['prompt']:
            h.append('%s: mantikli giris kurali eksik' % c['id'])
        if kd != 'uzak' and (GOVDE_KURALI not in c['prompt']
                             or not any(v in c['prompt'] for v in IFADE.values())):
            h.append('%s: govde/yuz ifadesi kilidi eksik' % c['id'])
        if re.search(ABARTILI_ISIK, c['prompt'], re.I):
            h.append('%s: abartili parlak ay tarifi var (yumusak ay olmali)' % c['id'])
        if kd == 'uzak' and 'Main character' in c['prompt']:
            h.append('%s: uzak cekimde karakter tarifi var (bosluktan firlatir)' % c['id'])
        if kd == 'yakin' and re.search(r'floating|hovering|island above', c['prompt'].split('Setting:')[-1].split('Mood:')[0]):
            h.append('%s: yakin cekimde uzak/yuzen mekan tarifi var' % c['id'])
        if re.search(r'\b(never|no|without)\b', c['prompt'].replace(HIZ_IPUCU, '')):
            h.append('%s: pozitif promptta olumsuz kisit var (CFG=1de ters teper)' % c['id'])
        if len(c['prompt'].split()) > EN_FAZLA_KELIME:
            h.append('%s: prompt %d kelime (metin kodlayici siniri ~%d)'
                     % (c['id'], len(c['prompt'].split()), EN_FAZLA_KELIME))
        if c['part'] == 1 and c.get('mod') != 't2v' or c['part'] > 1 and c.get('mod') != 'i2v':
            h.append('%s: T2V/I2V zinciri yanlis' % c['id'])
    kilitler = {c['prompt'].split('; accents:', 1)[0] for c in ps}
    if len(kilitler) != 1 or None in kilitler:
        h.append('isik kilidi bolum boyunca tek degil: %d farkli' % len(kilitler))
    caps = plan['captions']
    son = 0.0
    for c in caps['captions']:
        if not (0 <= c['t0'] < c['t1'] <= TOPLAM_SN):
            h.append('altyazi zamani aralik disi: %s' % c)
        if c['t0'] < son - 1e-6:
            h.append('altyazilar ust uste biniyor: %s' % c['text'][:30])
        if not c['text'].strip():
            h.append('bos altyazi')
        elif kisa_cumle(c['text']):
            h.append('replik ya da icindeki bir cumle %d kelimeden kisa (TTS kekeler): %s'
                     % (MIN_KELIME, c['text']))
        son = c['t1']
    if not any(KAPANIS_METNI in (x.get('text', '') + x.get('sub', '')) for x in caps['titles']):
        h.append('"%s" kapanisi yok' % KAPANIS_METNI)
    yt = plan['youtube']
    if not (0 < len(yt['baslik']) <= 100):
        h.append('youtube basligi %d karakter (1-100 olmali)' % len(yt['baslik']))
    if len(yt['hashtagler']) > 15 or '#Shorts' not in yt['hashtagler']:
        h.append('hashtag listesi gecersiz')
    return h


def plan_md(plan):
    m = plan['meta']
    sat = ['# Bölüm %d: %s' % (m['bolum_no'], plan['youtube']['baslik']), '',
           '- Ham istek: %s' % m['ham_girdi'], '- Konu: %s' % m['konu'],
           '- Tema: %s (%s, puanlar %s)' % (m['tema'], m['tema_kaynak'], m['tema_puan']),
           '- Duygu: %s · Mekan: %s' % (m['duygu'], m['mekan_tr'] or 'tema varsayılanı'),
           '- Karakter: %s (%s)' % (m['ad'], m['karakter_en']),
           '- İçerik kaynağı: %s' % m['kaynak'], '- Tohum: %d' % m['tohum'],
           '- Müzik türü: %s · Anlatıcı profili: %s' % (m['muzik_turu'], m['tts_profil']), '',
           '## Anlatım', '']
    for c in plan['captions']['captions']:
        sat.append('- `%5.1f-%5.1f` %s' % (c['t0'], c['t1'], c['text']))
    sat += ['', '## Klipler', '']
    for c in plan['prompts']:
        sat.append('- **%s** (%s, %.0f-%.0f sn, tohum %d): %s'
                   % (c['id'], c['mod'].upper(), c['start'], c['start'] + c['dur'], c['seed'],
                      c['prompt'][:160] + '…'))
    if m['uyarilar']:
        sat += ['', '## Uyarılar', ''] + ['- ' + u for u in m['uyarilar']]
    return '\n'.join(sat) + '\n'


def yaz(plan, klasor):
    os.makedirs(klasor, exist_ok=True)
    yollar = {}
    for ad, veri in (('prompts.json', plan['prompts']), ('captions.json', plan['captions']),
                     ('youtube.json', plan['youtube']), ('meta.json', plan['meta'])):
        p = os.path.join(klasor, ad)
        with open(p, 'w', encoding='utf-8') as f:
            json.dump(veri, f, ensure_ascii=False, indent=1)
            f.write('\n')
        yollar[ad] = p
    p = os.path.join(klasor, 'plan.md')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(plan_md(plan))
    yollar['plan.md'] = p
    return yollar


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='Yalnizca plan dosyalarini uretir')
    ap.add_argument('--konu', required=True)
    ap.add_argument('--tema', choices=TEMA_ADLARI, default=None)
    ap.add_argument('--karakter', default='')
    ap.add_argument('--bolum-no', type=int, default=1)
    ap.add_argument('--llm', choices=('oto', 'kapali', 'zorunlu'), default='oto')
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    pl = planla(a.konu, a.tema, a.karakter, a.bolum_no, llm=a.llm)
    hatalar = dogrula(pl)
    for p in yaz(pl, a.out).values():
        print(p)
    for x in hatalar:
        print('! ' + x)
    raise SystemExit(1 if hatalar else 0)
