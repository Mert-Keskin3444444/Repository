"""
Smart prompt parser — extracts three things from ONE prompt:
  1. visual_prompt : what to generate in the video
  2. speech_text   : what someone says / narration (Turkish)
  3. sfx_triggers  : list of sound-effect keywords to mix in

Turkish and English both understood. No GPU needed (pure regex + rules).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class ParsedPrompt:
    visual_prompt: str
    speech_text: str
    sfx_triggers: List[str]
    raw: str
    # Bölümlü promptlar (SAHNE AKIŞI / GÖRSEL STİL / KAMERA / SES / KAÇINILACAKLAR) için:
    scenes: List[Tuple[float, float, str]] = field(default_factory=list)  # (başlangıç sn, bitiş sn, görsel metin)
    # Faz I Madde 3: sahne başına [BASLIK: ...] etiketi (scenes ile aynı indeks, yoksa None).
    # Sunucu/overlay (hd60/shorts) şu an TEK global başlık uyguluyor; çoklu zamanlanmış başlık
    # henüz desteklenmiyor — ilk eleman mevcut `baslik` alanına otomatik düşer (bkz. server_main).
    scene_titles: List[Optional[str]] = field(default_factory=list)
    # Faz J Madde 5: sahnenin KENDİ konuşması [(başlangıç sn, metin), ...] (yalnız konuşması olan sahneler).
    scene_speech: List[Tuple[float, str]] = field(default_factory=list)
    shared_visual: str = ""        # her sahneye eklenecek ortak görsel metin (stil + kamera)
    avoid_text: str = ""           # kaçınılacaklar (negatif prompt adayı)
    voice_gender: Optional[str] = None   # "kadın" / "erkek" / None (belirtilmemiş)
    on_camera_speaker: bool = False      # konuşan kişi ekranda mı (dudak senkronu gerekir mi)
    sections: Dict[str, str] = field(default_factory=dict)
    # Zamanlı efekt olayları: {"sfx", "mod": "ortam"|"an", "hafif": bool, "pencere": (bas, son)|None}
    # "an": tek seferlik ses (ör. şimşek indiği anda gök gürültüsü); pencere, olayın görsel
    # karşılığının geçtiği sahne aralığıdır (miks, o aralıktaki gerçek parlama karesine hizalar).
    sfx_events: List[dict] = field(default_factory=list)
    # Üretilmeyecek sesler (İngilizce kısa tarif): kullanıcının olumsuzladıkları ("rüzgârsız",
    # "müzik olmasın", KAÇINILACAKLAR) + kapalı mekânda açık hava sesleri. MMAudio negatifi ve
    # ses QC'si (qc_kapisi.check_audio_content yasak=) aynı listeyi kullanır (Anayasa md. 2).
    ses_yasak: List[str] = field(default_factory=list)
    sessiz: bool = False  # kullanıcı "sessiz/silent" dedi: hiç efekt/ortam sesi üretilmez
    ses_bekleniyor: bool = False  # sfx_triggers boş değilken True; sessiz mux fallback yasağı


# ─── Narration / speech markers ─────────────────────────────────────────────
# Konuşma yalnızca iki biçimde kabul edilir (yanlış pozitif önlemek için):
#   1) tırnak içi metin:            adam "Merhaba dünya" diyor
#   2) konuşma fiili + iki nokta:   anlatıcı der: Bu bir hikâye
# Eski desen fiili kelime sınırı olmadan ve ardından boşlukla eşliyordu:
# "gider ve kapıyı açar" -> konuşma "ve kapıyı açar", görsel "adam eve gi";
# "ender bir manzara" -> görsel "en". Türkçede fiil sondadır, fiilden sonra
# gelen metin konuşma değildir.
_SPEECH_VERB = (
    r'(?:diyor(?:lar)?|diye|der(?:ler)?|söylüyor|söyler|bağırıyor|bağırır|fısıldıyor|fısıldar'
    r'|says?|said|shouts?|whispers?|tells?)'
)
_QUOTE_RE = re.compile(r'["“”«»]([^"“”«»]+)["“”«»]')
_COLON_SPEECH_RE = re.compile(rf'(?<!\w){_SPEECH_VERB}\s*:\s*([^"“”«».\n]+)', re.IGNORECASE)
_BARE_VERB_RE = re.compile(rf'(?<!\w){_SPEECH_VERB}(?!\w)', re.IGNORECASE)

# ─── SFX keyword catalog ─────────────────────────────────────────────────────
# Maps Turkish AND English keywords to canonical SFX names.
# Canonical name must match a key in sfx.SFX_CATALOG.
SFX_KEYWORDS: dict[str, str] = {
    # Animals — Turkish
    "köpek": "dog_bark",
    "köpek havlaması": "dog_bark",
    "köpek sesi": "dog_bark",
    "havlama": "dog_bark",
    "havlıyor": "dog_bark",
    "havlayan": "dog_bark",
    "havladı": "dog_bark",
    "kedi": "cat_meow",
    "miyavlama": "cat_meow",
    "at": "horse_neigh",
    "at kişnemesi": "horse_neigh",
    "kuş": "birds_chirping",
    "kuş sesi": "birds_chirping",
    "horoz": "rooster",
    "inek": "cow_moo",
    "kurbağa": "frog",
    "kurt": "wolf_howl",
    "kurt uluması": "wolf_howl",
    "aslan": "lion_roar",
    "aslan kükreyişi": "lion_roar",
    "arı": "bee_buzz",
    "cırcır böceği": "cricket",
    "kartal": "eagle_cry",
    "baykuş": "owl_hoot",
    "domuz": "pig_oink",
    "tavuk": "chicken",
    "eşek": "donkey_bray",
    "balık": "water_splash",
    "yunus": "dolphin",
    "fil": "elephant_trumpet",
    # Animals — English
    "dog": "dog_bark",
    "dog bark": "dog_bark",
    "barking": "dog_bark",
    "cat": "cat_meow",
    "meow": "cat_meow",
    "horse": "horse_neigh",
    "neigh": "horse_neigh",
    "bird": "birds_chirping",
    "birds": "birds_chirping",
    "chirping": "birds_chirping",
    "rooster": "rooster",
    "cow": "cow_moo",
    "moo": "cow_moo",
    "frog": "frog",
    "wolf": "wolf_howl",
    "howl": "wolf_howl",
    "lion": "lion_roar",
    "roar": "lion_roar",
    "bee": "bee_buzz",
    "cricket": "cricket",
    "eagle": "eagle_cry",
    "owl": "owl_hoot",
    "pig": "pig_oink",
    "elephant": "elephant_trumpet",
    "dolphin": "dolphin",
    # Nature — Turkish
    "yağmur": "rain",
    "sağanak": "heavy_rain",
    "fırtına": "storm",
    "gök gürültüsü": "thunder",
    "gürlüyor": "thunder",
    "gürledi": "thunder",
    "gürleyen": "thunder",
    "şimşek": "thunder",
    "rüzgar": "wind",
    "esen rüzgar": "wind_light",
    "bora": "wind_storm",
    "deniz": "ocean_waves",
    "dalgalar": "ocean_waves",
    "nehir": "river_stream",
    "dere": "river_stream",
    "şelale": "waterfall",
    "ateş": "fire_crackling",
    "yangın": "fire_crackling",
    "şömine": "fire_crackling",
    "kamp ateşi": "fire_crackling",
    "yaprak": "leaves_rustle",
    "orman": "forest_ambience",
    "kar": "snow_wind",
    "deprem": "earthquake_rumble",
    "volkan": "volcano_rumble",
    # Nature — English
    "rain": "rain",
    "heavy rain": "heavy_rain",
    "storm": "storm",
    "thunder": "thunder",
    "lightning": "thunder",
    "wind": "wind",
    "ocean": "ocean_waves",
    "waves": "ocean_waves",
    "river": "river_stream",
    "waterfall": "waterfall",
    "fire": "fire_crackling",
    "forest": "forest_ambience",
    "snow": "snow_wind",
    "earthquake": "earthquake_rumble",
    # Urban / environment — Turkish
    "trafik": "city_traffic",
    "araba": "car_engine",
    "araba kornası": "car_horn",
    "korna": "car_horn",
    "ambulans": "ambulance_siren",
    "siren": "police_siren",
    "metro": "subway_train",
    "tren": "train",
    "uçak": "airplane",
    "helikopter": "helicopter",
    "kalabalık": "crowd_chatter",
    "alkış": "applause",
    "kapı": "door_knock",
    "kapı zili": "doorbell",
    "telefon": "phone_ring",
    "klavye": "keyboard_typing",
    "kahkaha": "laughter",
    "gülüyor": "laughter",
    "gülen": "laughter",
    "güldü": "laughter",
    "gülüşme": "laughter",
    "ağlama": "crying",
    "ağlıyor": "crying",
    "ağlayan": "crying",
    "ağladı": "crying",
    "hıçkır": "crying",
    "çocuk sesi": "children_playing",
    "çocuklar oynuyor": "children_playing",
    "oynayan çocuklar": "children_playing",
    "tik tak": "clock_tick",
    "para": "coins_jingle",
    "cam": "glass_break",
    "patlatma": "explosion",
    "patlama": "explosion",
    "patlıyor": "explosion",
    "patladı": "explosion",
    "bomba": "explosion",
    "silah": "gunshot",
    "silahlı çatışma": "gunshots_multiple",
    "bıçak": "knife_slice",
    "yumruk": "punch_hit",
    "ayak sesi": "footsteps",
    "ayak sesleri": "footsteps",
    "adım": "footsteps",
    "adımlar": "footsteps",
    "adımla": "footsteps",
    # Yürüme (Faz F): "yürüyen adam" hiç ses olayı üretmiyordu, MMAudio'ya yalnız görsel cümle gidiyor ve
    # adıma kilitli ayak sesi yerine ortam uğultusu üretiliyordu (KK ölçümü: 4-10 kHz payı %4).
    "yürüyor": "footsteps",
    "yürüyen": "footsteps",
    "yürüyerek": "footsteps",
    "yürüdü": "footsteps",
    "yürüme": "footsteps",
    "yürüyüş": "footsteps",
    "adımlıyor": "footsteps",
    "koşma": "footsteps_running",
    "koşuyor": "footsteps_running",
    "koşan": "footsteps_running",
    "koşarak": "footsteps_running",
    # İnsan hareketi (Mert, 7 Ara: kapalı mekânda yalnız hareket sesi, ortam sesi yok)
    "dans": "dance_steps",
    "dansçı": "dance_steps",
    "trambolin": "trampoline_bounce",
    "bale": "dance_steps",
    "balerin": "dance_steps",
    # Urban / environment — English
    "traffic": "city_traffic",
    "car": "car_engine",
    "horn": "car_horn",
    "siren": "police_siren",
    "ambulance": "ambulance_siren",
    "train": "train",
    "subway": "subway_train",
    "airplane": "airplane",
    "helicopter": "helicopter",
    "crowd": "crowd_chatter",
    "applause": "applause",
    "clapping": "applause",
    "door": "door_knock",
    "doorbell": "doorbell",
    "phone": "phone_ring",
    "keyboard": "keyboard_typing",
    "laughter": "laughter",
    "laughing": "laughter",
    "laughs": "laughter",
    "fireplace": "fire_crackling",
    "campfire": "fire_crackling",
    "honking": "car_horn",
    "shatter": "glass_break",
    "clock ticking": "clock_tick",
    "ticking clock": "clock_tick",
    "crying": "crying",
    "children": "children_playing",
    "coins": "coins_jingle",
    "glass break": "glass_break",
    "explosion": "explosion",
    "gunshot": "gunshot",
    "footsteps": "footsteps",
    "walk": "footsteps",
    "walking": "footsteps",
    "walks": "footsteps",
    "stroll": "footsteps",
    "strolling": "footsteps",
    "running": "footsteps_running",
    "runs": "footsteps_running",
    "dance": "dance_steps",
    "dancing": "dance_steps",
    "dancer": "dance_steps",
    "breakdance": "dance_steps",
    "ballet": "dance_steps",
    "ballerina": "dance_steps",
    "trampoline": "trampoline_bounce",
    # Action / cinematic
    "kılıç": "sword_clash",
    "ok": "arrow_whoosh",
    "büyü": "magic_spell",
    "lazer": "laser_zap",
    "uzay": "space_ambience",
    "robot": "robot_beep",
    "bilgisayar": "computer_beep",
    "sword": "sword_clash",
    "arrow": "arrow_whoosh",
    "magic": "magic_spell",
    "laser": "laser_zap",
    "space": "space_ambience",
    "robot": "robot_beep",
    # Music moods (ambient underscore)
    "dramatik": "music_dramatic",
    "neşeli": "music_upbeat",
    "hüzünlü": "music_sad",
    "gerilim": "music_tension",
    "macera": "music_adventure",
    "dramatic": "music_dramatic",
    "upbeat": "music_upbeat",
    "sad": "music_sad",
    "tension": "music_tension",
    "adventure": "music_adventure",
}

# Yalnızca Türkçe olan anahtarlar: İngilizce metinde aranmaz (dil-duyarlı eşleme).
# "at eye level" -> at (horse), "ok" -> ok (arrow) gibi edat/ünlem çakışmalarını önler.
_TURKCE_ANAHTARLAR = frozenset({
    "ayak sesi", "ayak sesleri", "adım", "adımlar", "adımla", "adımlıyor", "yürüyor", "yürüyen", "yürüyerek", "yürüdü",
    "yürüme", "yürüyüş", "koşuyor", "koşan", "koşarak", "alkış", "ambulans", "araba", "araba kornası", "arı", "aslan", "aslan kükreyişi", "at",
    "at kişnemesi", "ateş", "ağlama", "bomba", "dere", "gülüyor", "gülen", "güldü", "gülüşme", "gürlüyor", "gürledi", "gürleyen", "kamp ateşi", "patlıyor", "patladı", "şömine", "tik tak", "çocuklar oynuyor", "oynayan çocuklar", "ağlıyor", "ağlayan", "ağladı", "hıçkır", "balık", "baykuş", "bilgisayar", "bora", "büyü", "bıçak",
    "bale", "balerin", "cam", "cırcır böceği", "dalgalar", "dans", "dansçı", "deniz", "deprem", "domuz", "dramatik", "esen rüzgar",
    "eşek", "fil", "fırtına", "gerilim", "gök gürültüsü", "havlama", "havlıyor", "havlayan", "havladı", "helikopter", "horoz",
    "hüzünlü", "inek", "kahkaha", "kalabalık", "kapı", "kapı zili", "kar", "kartal", "kedi",
    "klavye", "korna", "koşma", "kurbağa", "kurt", "kurt uluması", "kuş", "kuş sesi", "köpek",
    "köpek havlaması", "köpek sesi", "kılıç", "lazer", "macera", "metro", "miyavlama", "nehir",
    "neşeli", "ok", "orman", "para", "patlama", "patlatma", "rüzgar", "sağanak", "silah",
    "silahlı çatışma", "siren", "tavuk", "telefon", "trafik", "trambolin", "tren", "uzay", "uçak", "volkan",
    "yangın", "yaprak", "yağmur", "yumruk", "yunus", "çocuk sesi", "şelale", "şimşek",
})

# Sort by length desc so longer phrases match before subwords
_SORTED_KEYWORDS = sorted(SFX_KEYWORDS.keys(), key=len, reverse=True)

# Eşleme kelime başından yapılır. Eskiden düz alt dize aranıyordu: "film"->fil
# (elephant), "yatakta"->at (horse), "smooth"->moo (cow), "window"->wind,
# "karanlık"->kar (snow), "ağaçları"->arı (bee): SFX miksine alakasız sesler giriyordu.
# Uzun (>=5) anahtarlar Türkçe ek alabilir (önek eşleme: "köpekler", "yağmurlu");
# kısa anahtarlar yalnızca tam kelime ya da yaygın çekim/çoğul ekiyle eşleşir.
_KISA_EKLER = (r'(?:s|es|ing|ed|lar|ler|ları|leri|ı|i|u|ü|a|e|ya|ye|yı|yi|yu|yü'
               r'|da|de|ta|te|dan|den|tan|ten|ın|in|un|ün|nın|nin|nun|nün)?')
# Kısa anahtar + ek kalıbına uyan ama başka anlama gelen yaygın Türkçe kelimeler:
# "kare" (kar+e -> snow), "sade" (sad+e -> sad music), "oku" (ok+u -> arrow) ...
_KISA_HARIC = {"cami", "camii", "camiye", "camide", "kara", "karada", "ata", "ate", "fili",
               "kare", "kareler", "karı", "sade", "sada", "oku", "oka", "okun", "ata", "atı",
               "ati", "arıa", "cate", "kurtu"}


# Hareket fiilinden türeyen adım sesi yalnız insanlı cümlede üretilir: "köpek koşuyor" ya da "karda koşan
# tilki" ayakkabı sesi almasın (KK şartı 4). Açıkça istenen "adım"/"footsteps" anahtarı bu kapıya takılmaz.
_HAREKET_ANAHTARLARI = frozenset({
    "yürüyor", "yürüyen", "yürüyerek", "yürüdü", "yürüme", "yürüyüş", "adımlıyor",
    "koşuyor", "koşan", "koşarak", "koşma",
    "walk", "walking", "walks", "stroll", "strolling", "running", "runs",
})
# "kız\w*" gibi açık uçlu gövdeler sıfatları yutuyordu: "kızıl tilki koşuyor", "kızgın boğa koşuyor" ve
# "yaşlı ağacın altında koşan köpek" hayvan olmasına rağmen ayak sesi alıyordu (KK, #278 incelemesi).
# Kısa gövdeler sınırlı Türkçe ek kümesiyle yazıldı; "genç"/"yaşlı" sıfat olarak insan dışını da niteleyebildiği
# için listeden çıkarıldı (insan sahnesi zaten adı geçen ismi taşır: "yaşlı adam").
# Bilinen sınır: kapı cümle bazlıdır, Türkçede özne düşmesinde ("Bir adam parkta. Yürüyor.") tetiklenmez.
_EK = r'(?:[ıiuü]|[ae]|[ıiuü]n|d[ae]|t[ae]|d[ae]n|t[ae]n|l[ae]|yl[ae]|l[ae]r\w*)?(?!\w)'
_INSAN_SOZ = re.compile(
    r'(?<!\w)(?:adam' + _EK + r'|kadın' + _EK + r'|kız' + _EK + r'|oğlan\w*|çocuk\w*|bebek\w*|insan\w*|kişi\w*|'
    r'asker\w*|işçi\w*|öğrenci\w*|anne\w*|baba\w*|turist\w*|yolcu\w*|sporcu\w*|dansçı\w*|koşucu\w*|'
    r'man|men|woman|women|girl|girls|boy|boys|child|children|kid|kids|person|people|human|humans|'
    r'guy|lady|teen\w*|hiker|hikers|runner|runners|jogger|joggers|athlete|athletes|dancer|dancers|'
    r'soldier|soldiers|worker|workers|student|students|tourist|tourists|couple|crowd|pedestrian\w*)(?!\w)',
    re.IGNORECASE)


def _sfx_desen(kw: str) -> "re.Pattern[str]":
    k = re.escape(kw)
    if len(kw) >= 5:
        return re.compile(rf'(?<!\w){k}')
    return re.compile(rf'(?<!\w){k}{_KISA_EKLER}(?!\w)')


_SFX_DESENLERI = [(kw, _sfx_desen(kw)) for kw in _SORTED_KEYWORDS]

# Words / phrases to strip from visual prompt after SFX extraction
_VISUAL_STRIP_PATTERNS = [
    r'\b(?:ses efekti|sound effect|ses?leri?|sesi?)\b',
]


# ─── Bölümlü prompt desteği ──────────────────────────────────────────────────
# Uzun, başlıklı promptlarda (SAHNE AKIŞI / GÖRSEL STİL / KAMERA / SES / KAÇINILACAKLAR)
# eskiden metnin tamamı görsel prompta gidiyordu: SES bölümündeki "anlatıcı" kelimesi
# dudak senkronu (portre) modunu açıp ekrana insan yüzü getiriyor, KAÇINILACAKLAR'daki
# "yağmur perdesi olmasın" yağmur efekti, "kalabalık arka plan olmasın" kalabalık sesi
# ekliyordu; sahne zamanlamaları da yok sayılıyordu.
_BOLUMLER = {
    "sahne": ("sahne akışı", "sahne akisi", "sahneler", "sahne", "akış", "senaryo",
              "scene flow", "scenes", "scene", "storyboard", "shots", "shot list"),
    "stil": ("görsel stil", "gorsel stil", "görsel", "stil", "görünüm", "visual style", "style", "look"),
    "kamera": ("kamera", "çekim", "camera", "camera work", "cinematography"),
    "ses": ("ses", "sesler", "ses tasarımı", "ses ve müzik", "seslendirme", "anlatım", "müzik",
            "audio", "sound", "sound design", "narration", "voice", "voice over", "voiceover", "music"),
    "kacin": ("kaçınılacaklar", "kacinilacaklar", "kaçınılacak", "yasaklar", "istenmeyenler",
              "olmaması gerekenler", "negatif", "avoid", "negative", "negatives", "do not", "don'ts"),
}
_BASLIK = {ad: bolum for bolum, adlar in _BOLUMLER.items() for ad in adlar}


def _tr_kucuk(metin: str) -> str:
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _baslik_mi(satir: str):
    """Satır bir bölüm başlığıysa (bölüm, aynı satırdaki içerik) döndürür, değilse None."""
    m = re.match(r'^\s*(?:#+\s*|\d+[.)]\s*|[-*•]\s*)?([^\W\d_][\w\s\'’]{0,30}?)\s*(?::\s*(.*))?$', satir)
    if not m:
        return None
    ham = re.sub(r'\s+', " ", m.group(1)).strip()
    # İngilizce büyük harfli başlık ("VISUAL STYLE", "AUDIO", "AVOID") Türkçe küçültmede "vısual style" olur
    ad = next((a for a in (_tr_kucuk(ham), ham.lower()) if a in _BASLIK), None)
    if ad is None:
        return None
    icerik = (m.group(2) or "").strip()
    # "Ses: ..." gibi satır içi başlık ya da tek başına başlık satırı (büyük harf ya da kısa)
    if icerik or satir.strip().rstrip(":").isupper() or satir.strip().endswith(":") or len(satir.split()) <= 3:
        return _BASLIK[ad], icerik
    return None


def bolumlere_ayir(metin: str) -> Dict[str, str]:
    """Başlıklı promptu bölümlere ayırır. Başlık yoksa {} döner. Başlık öncesi metin 'giris'."""
    bolumler: Dict[str, List[str]] = {}
    gecerli = "giris"
    baslik_var = False
    for satir in metin.splitlines():
        b = _baslik_mi(satir) if satir.strip() else None
        if b:
            baslik_var = True
            gecerli = b[0]
            if b[1]:
                bolumler.setdefault(gecerli, []).append(b[1])
            continue
        if satir.strip():
            bolumler.setdefault(gecerli, []).append(satir.strip())
    if not baslik_var:
        return {}
    return {k: "\n".join(v).strip() for k, v in bolumler.items()}


# Olumsuz cümle/yan cümle işaretleri: bu cümlelerdeki nesneler videoda/ses miksinde OLMAMALI.
_OLUMSUZ = re.compile(
    r'(?<!\w)(?:olmasın|olmamalı(?:dır)?|olmayacak|olmadan|bulunmasın|bulunmamalı|görünmesin|'
    r'gözükmesin|duyulmasın|yer almasın|kullanılmasın|eklenmesin|istemiyorum|istenmiyor|'
    # Sahnedeki olay ya da nitelik, yasak değil: "yok eden meteor", "kaçınılmaz son", "asla durmayan at", "not yazan kadın"
    r'yok(?!\s+(?:ol|ed|et)\w)|yoktur|hariç|kaçın(?!ılmaz)\w*|asla(?![^.,;!?]*m[ae]y[ae]n)|'
    r'no|not(?!\s+(?:al|yaz|tut|düş|bırak|defter|kağıt|kâğıt)\w*)|without|avoid|never|don\'t|do not|none|'
    r'(?!(?:elmas|temas|tomas)[ıi]n(?!\w))\w+m[ae]s[ıi]n(?:lar|ler)?|\w+m[ae]m[ae]l[ıi](?:d[ıi]r)?)(?!\w)',
    re.IGNORECASE,
)
# Teknik çıktı ayarları görsel prompta yazılmaz (modele anlam taşımaz, token harcar)
_TEKNIK = re.compile(
    r'(?<!\w)(?:\d+\s*k(?!\w)|\d{3,4}p(?!\w)|\d+\s*fps|saniyede\s+\d+\s*kare|kare\s*hızı|'
    r'çözünürlük|en\s*boy\s*oranı|\d+\s*:\s*\d+(?!\w)|resolution|frame\s*rate|aspect\s*ratio)',
    re.IGNORECASE,
)


def _cumleler(metin: str) -> List[str]:
    return [c.strip() for c in re.split(r'(?<=[.!?;])\s+|\n+', metin) if c.strip()]


# Olumsuzluğun kapsamı yan cümledir, cümle değil: "rüzgar esiyor, kuş sesi olmasın" rüzgârı
# yasaklamaz (eskiden tüm cümle olumsuz sayılıyor, rüzgâr isteği düşüp rüzgâr yasaklanıyordu).
_YAN_AYRAC = re.compile(r'\s*[,;:]\s*|\s+(?:ama|fakat|ancak|but|however|whereas)\s+', re.I)
_LISTE_DOLGU = frozenset({"ve", "veya", "ya", "da", "de", "ile", "ses", "sesi", "sesleri", "and", "or",
                          "nor", "sound", "sounds", "of", "the", "a", "any"})


def _liste_ogesi(parca: str) -> bool:
    """Yalnız ses adı + dolgu sözcüğü: bir listenin öğesi ("kuş", "wind or rain"); kendi yüklemi yok."""
    sozcukler = re.findall(r"\w+", _tr_kucuk(parca))
    return bool(sozcukler) and all(
        w in _LISTE_DOLGU or (not w.endswith("ing") and _anahtar_bul(w)) for w in sozcukler)


# Görsel liste öğesi: kendi yüklemi olmayan 1-2 sözcüklük isim öbeği ("şapka", "gözlük ve çanta",
# "sunglasses"). Özne öbekleri İngilizcede tanımlıkla başlar ("a woman walks"), Türkçede yüklemlidir.
_TR_YUKLEM_EKI = re.compile(r'(?:[ıiuü]?yor|m[ıiuü]ş|[ae]cak|[ae]cek|m[ae]l[ıi]|[dt][ıiuü]|[ae]r|[ıiuü]r)(?:[ıiuü]?[mnz]\w*)?$')
_EN_TANIMLIK = frozenset({"a", "an", "the", "this", "that", "his", "her", "their", "its"})


def _gorsel_liste_ogesi(parca: str) -> bool:
    sozcukler = [w for w in re.findall(r"\w+", _tr_kucuk(parca)) if w not in _LISTE_DOLGU]
    if not sozcukler or len(sozcukler) > 2 or sozcukler[0] in _EN_TANIMLIK:
        return False
    # Türkçe yüklem eki taşıyan son sözcük öbeği yan cümle yapar ("kadın yürüyor"); kısa isimler
    # ("kar", "kır") eke benzediği için yalnız 4+ harfli sözcüklerde aranır.
    son = sozcukler[-1]
    return not (len(son) > 4 and _TR_YUKLEM_EKI.search(son))


def _yan_cumleler(cumle: str, ogesi=None) -> List[Tuple[str, bool]]:
    """Cümlenin yan cümleleri ve her birinin olumsuz olup olmadığı. Liste öğeleri olumsuzluğu yüklemden
    alır: Türkçede yüklem sonda ("kuş, rüzgar ve yağmur sesi olmasın"), İngilizcede başta
    ("no birds, wind or rain")."""
    parcalar = [p for p in _YAN_AYRAC.split(cumle) if p and p.strip()]
    if len(parcalar) <= 1:
        return [(cumle, bool(_OLUMSUZ.search(cumle)))]
    olumsuz = [bool(_OLUMSUZ.search(p)) for p in parcalar]
    liste = [(ogesi or _liste_ogesi)(p) for p in parcalar]
    sira = range(len(parcalar) - 1, -1, -1) if _TURKCE_CUMLE.search(cumle) else range(len(parcalar))
    kalitim = None
    for i in sira:
        if liste[i] and not olumsuz[i]:
            if kalitim is not None:
                olumsuz[i] = kalitim
        else:
            kalitim = olumsuz[i]
    return list(zip(parcalar, olumsuz))


def _olumlu_kisim(cumle: str) -> str:
    return ", ".join(p for p, o in _yan_cumleler(cumle) if not o)


def _gorsel_yan(cumle: str) -> List[Tuple[str, bool]]:
    # "X olmadan Y" / "Y without X": olumsuzluk yalnız X'i kapsar -> ayrı yan cümle
    cumle = re.sub(r'(?<!\w)(olmadan)\s+', r'\1, ', cumle, flags=re.I)
    cumle = re.sub(r'\s+(without)(?!\w)', r', \1', cumle, flags=re.I)
    cumle = re.sub(r'\s+and\s+(?=(?:the|a|an|it|there|this|they)\s)', ', ', cumle, flags=re.I)  # "and the air is dry"
    return _yan_cumleler(cumle, ogesi=lambda p: _liste_ogesi(p) or _gorsel_liste_ogesi(p))


def _olumlu_cumleler(metin: str) -> str:
    """Teknik cümleleri ve olumsuz YAN cümleleri çıkarır. Olumsuzluk kapsamı yan cümledir: önceden
    "Kadın sahilde yürüyor, şapka yok." tümüyle düşüp ana özne görselden kayboluyordu (Anayasa md.1)."""
    kalan = []
    for c in _cumleler(metin):
        if _TEKNIK.search(c):
            continue
        parcalar = _gorsel_yan(c)
        olumlu = ", ".join(p.strip() for p, o in parcalar if not o and p.strip())
        if olumlu:
            # cümle sonu noktalaması korunur (olumsuz son yan cümleyle birlikte düşmesin)
            son = c.rstrip()[-1:] if c.rstrip()[-1:] in ".!?" and parcalar[-1][1] else ""
            kalan.append(olumlu + son)
    return " ".join(kalan)


def _gorsel_olumsuzlar(metin: str) -> List[str]:
    """Görsel bölümlerdeki olumsuz yan cümleler ("şapka yok") -> kaçınılacaklara (negatif prompt)."""
    return [p.strip(" .") for c in _cumleler(metin) if not _TEKNIK.search(c)
            for p, o in _gorsel_yan(c) if o and p.strip(" .")]


_SAHNE_SATIRI = re.compile(
    r'^\s*[-*•]?\s*(\d+(?:[.,]\d+)?)\s*(?:sn|s|saniye)?\s*[-–—]\s*(\d+(?:[.,]\d+)?)\s*\.?\s*'
    r'(?:saniye(?:ler)?|sn|sec(?:onds?)?|s)?\s*[:)\]–—-]\s*(.+)$',
    re.IGNORECASE,
)


# "Sahne 1 manzara | Sahne 2 yakın çekim": zamansız, dikey çizgiyle ayrılmış sahneler. Eskiden tek
# prompt olarak (çizgi ve "Sahne 1" etiketiyle) modele gidiyordu; her sahne ayrı klip olmalı.
_SAHNE_AYRAC = "|"
_SAHNE_ETIKETI = re.compile(r'^\s*(?:sahne|scene|shot|çekim|plan)\s*\d+\s*[:.)\-–—]?\s*', re.IGNORECASE)


def ayracli_sahneler(metin: str) -> List[str]:
    """'|' ile ayrılmış sahne metinleri (etiketsiz). En az 2 anlamlı parça yoksa []."""
    if _SAHNE_AYRAC not in metin:
        return []
    parcalar = [_SAHNE_ETIKETI.sub("", p).strip(" \t\n,.;") for p in metin.split(_SAHNE_AYRAC)]
    parcalar = [p for p in parcalar if p]
    if len(parcalar) < 2 or any(len(p) < 3 for p in parcalar):
        return []
    return parcalar


def _ayracli_gorsel(parca: str) -> str:
    """Sahne parçasından konuşma (tırnak / 'der: ...') ve artık konuşma fiilini çıkarır."""
    g = _COLON_SPEECH_RE.sub("", parca)
    if _QUOTE_RE.search(g):
        g = _BARE_VERB_RE.sub("", _QUOTE_RE.sub("", g))
    return re.sub(r'\s{2,}', " ", g).strip(" ,.") or parca


# Faz I Madde 3: çok sahneli skeçte her sahne kendi üst başlığıyla gelebilir
# ("[BASLIK: SABAH 08:00] bir adam..."). Etiket video modeline GÖRSEL olarak gitmemeli
# (köşeli parantezli literal metni Wan'a göndermek prompt'u bozar) — bu yüzden her koşulda
# sahne metninden çıkarılır; sunucu tarafı (hd60/shorts) çoklu zamanlanmış başlığı henüz
# desteklemiyorsa bile en azından kirlenme önlenmiş olur.
_BASLIK_ETIKETI = re.compile(r'\[\s*ba[şs]l[ıi]k\s*:\s*([^\]]+)\]', re.IGNORECASE)


def _sahne_basligini_ayikla(metin: str) -> Tuple[str, Optional[str]]:
    """Metinden [BASLIK: ...] etiketini çıkarır. (temiz_metin, başlık_veya_None) döner."""
    m = _BASLIK_ETIKETI.search(metin)
    if not m:
        return metin, None
    temiz = re.sub(r'\s{2,}', " ", _BASLIK_ETIKETI.sub("", metin)).strip(" ,.")
    return temiz, m.group(1).strip()


def sahneleri_ayir(metin: str) -> List[Tuple[float, float, str]]:
    """'0-3. saniye: ...' biçimindeki satırları (başlangıç, bitiş, metin) listesine çevirir.
    Zamanlı satır yoksa '|' ile ayrılmış sahneler eşit süreli (i, i+1) sahnelere çevrilir;
    sunucu zaman çizelgesini video süresine ölçekler. Sahne başına [BASLIK: ...] etiketi varsa
    (bkz. sahne_basliklariyla_ayir) görsel metinden çıkarılmıştır."""
    return [(b, e, t) for b, e, t, _ in _sahneleri_basliklariyla_ayir(metin)]


def sahne_basliklariyla_ayir(metin: str) -> Tuple[List[Tuple[float, float, str]], List[Optional[str]]]:
    """sahneleri_ayir ile aynı ama her sahnenin [BASLIK: ...] etiketini de (sahneler, başlıklar)
    olarak ayrıca döner — başlık yoksa ilgili indekste None."""
    tam = _sahneleri_basliklariyla_ayir(metin)
    return [(b, e, t) for b, e, t, _ in tam], [bl for _, _, _, bl in tam]


def _ham_sahneler(metin: str, konusmayi_cikar: bool = True) -> List[List]:
    """[[başlangıç, bitiş, metin], ...] sahne parçaları. konusmayi_cikar=False: '|' ayracında konuşma
    tırnakları yerinde bırakılır (sahne konuşmasını ayıklamak için)."""
    sahneler: List[List] = []
    for satir in metin.splitlines():
        m = _SAHNE_SATIRI.match(satir)
        if m:
            bas, son = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
            if son > bas:
                sahneler.append([bas, son, m.group(3).strip()])
                continue
        if sahneler and satir.strip():
            sahneler[-1][2] += " " + satir.strip()
    if not sahneler:
        sahneler = [[float(i), float(i + 1), _ayracli_gorsel(p) if konusmayi_cikar else p]
                    for i, p in enumerate(ayracli_sahneler(metin))]
    return sahneler


def sahne_konusmalari(metin: str) -> List[Tuple[float, str]]:
    """Her sahnenin KENDİ konuşması: [(başlangıç sn, konuşma metni), ...] (konuşması olmayan sahne atlanır).
    Faz J Madde 5: TTS tek parça üretilip 0. sn'den çalınca 1. sahnenin repliği 2. sahnenin görüntüsüne taşıyordu."""
    sonuc = []
    for bas, _son, ham in _ham_sahneler(metin, konusmayi_cikar=False):
        parcalar = _konusma_ayikla(ham)
        if parcalar:
            sonuc.append((bas, " ".join(parcalar)))
    return sonuc


def _sahneleri_basliklariyla_ayir(metin: str) -> List[Tuple[float, float, str, Optional[str]]]:
    sahneler = _ham_sahneler(metin)
    basliksiz_ve_basliklar = [_sahne_basligini_ayikla(t) for _, _, t in sahneler]
    sonuc = [(b, e, _olumlu_cumleler(temiz) or temiz, baslik)
             for (b, e, _), (temiz, baslik) in zip(sahneler, basliksiz_ve_basliklar)]
    tasindi = kiyafet_devamliligini_tasi([(b, e, t) for b, e, t, _ in sonuc])
    return [(b, e, t, baslik) for (b, e, t), (_, _, _, baslik) in zip(tasindi, sonuc)]


# Kıyafet/aksesuar devamlılığı (Faz H Madde 3): çok sahneli ('|') tek-karakter videolarda bir sahnede
# açıkça geçen giysi/ayakkabı/aksesuar tarifi, kendi tarifi olmayan sonraki sahnelerde model tarafından
# unutuluyor ve rastgele değişiyor (Mert'in bulgusu: 1. sahne siyah spor ayakkabı + kargo pantolon,
# 2. sahne aniden kahverengi deri bot + kot). Kıyafet UYDURMAZ: yalnız ÖNCEDEN GEÇEN tarifi, kendi
# tarifi olmayan sonraki sahnelere aynen taşır. Çok kişili sahnede kilitlenmez (yanlış kişiye
# yapıştırma riski) — _COK_KISI eşleşirse dokunulmaz.
_COK_KISI = re.compile(
    r'(?<!\w)(?:iki(?:si)?\s+(?:kişi|kadın|erkek|adam|çocuk)|birkaç\s+kişi|birden\s+fazla\s+kişi|'
    r'grup\w*|kalabalık\w*|insanlar\w*|ikili\w*|çift(?:ler)?\w*|'
    r'\btwo\s+people\b|\bgroup\b|\bcrowd\b|\bthey\b|\bthem\b|\bcouple\b)',
    re.IGNORECASE)
_GIYIM_RENK = (r'siyah|beyaz|k[ıi]rm[ıi]z[ıi]|mavi|yeşil|sarı|kahverengi|gri|lacivert|pembe|mor|'
               r'turuncu|bej|bordo|altın\w*|gümüş\w*|black|white|red|blue|green|yellow|brown|gray|grey|'
               r'navy|pink|purple|orange|beige|golden|silver')
#   olmuyordu: "tren hattı"->hat (şapka), "arabanın bagajını"->bag (çanta), "capture"->cap (şapka),
#   "video montajı"->mont (ceket), "botanik bahçesi"->bot (ayakkabı), "kota aşan"->kot (pantolon),
#   "kemerde tatil"->kemer (kemer), "kabanada oturan"->kaban (kaban) — hepsi gerçek, farklı anlamlı
#   Türkçe/İngilizce sözcükler, kısa kök + açık uçlu \w* yüzünden yutuluyordu (SFX anahtar kelime
#   çakışmasıyla aynı hata sınıfı, bkz. _KISA_HARIC). Kısa/çok anlamlı kökler burada \b ile TAM KELİME
#   eşleşir (yalnız bilinen, güvenli çekim ekleri eklendi), açık uçlu \w* yalnız uzun/tekil-anlamlı
#   köklerde kalır.
_GIYIM_ESYA = (r'ayakkab[ıi]\w*|spor\s*ayakkab[ıi]\w*|sneaker\w*|çizme\w*|terlik\w*|'
               r'pantolon\w*|şort\w*|kargo\s*pantolon\w*|jean\w*|trouser\w*|'
               r'palto\w*|hırka\w*|jacket\w*|'
               r'gömlek\w*|tişört\w*|t-?shirt\w*|kazak\w*|sweater\w*|elbise\w*|dress\w*|'
               r'e[şs]ofman\w*|sweatshirt\w*|hoodie\w*|tracksuit\w*|'
               r'şapka\w*|gözlük\w*|glasses\w*|sunglasses\w*|çanta\w*|'
               r'eldiven\w*|glove\w*|atkı\w*|scarf\w*|'
               r'bot(?:u(?:n[ua]|dan)?|lar[ıi]?[nm]?[ıi]?|lu|tan)?\b|'
               r'kot(?:u(?:n[ua]|dan)?|lar[ıi]?[nm]?[ıi]?|lu|tan)?\b|'
               r'mont(?:u(?:n[ua]|dan)?|lar[ıi]?[nm]?[ıi]?|lu|tan)?\b|'
               r'kaban(?:ı(?:n[ıa])?|lar[ıi]?[nm]?[ıi]?|dan)?\b|'
               r'kemer(?:i(?:n[ie])?|ler[ıi]?[nm]?[ıi]?|den)?\b|'
               r'hat\b|cap\b|bag\b|coat\b|coats\b|shoe\b|shoes\b|boot\b|boots\b|belt\b|belts\b')
# Faz J Madde 3 (Mert, Keko Shorts): "sahne 1 sade siyah 3 çizgili eşofman, sahne 2 zebra/hapishane
# çizgili takıma dönmüş" — desenli giysiler modelin en çok kaydığı yer. Desen sözcüğü (çizgili say.) +
# isteğe bağlı önündeki sayı (ör. "3 çizgili") yakalanır; _cizgili_mi() ile tespit edilip gerçekçilik
# çıpası eklenir (bkz. kiyafet_devamliligini_tasi).
_GIYIM_DESEN = r'(?:\d+\s+)?(?:çizgili\w*|kareli\w*|desenli\w*|noktal[ıi]\w*|d[üu]z\w*|'\
               r'striped\w*|plaid\w*|checkered\w*|plain\w*)'
_GIYIM_IFADE = re.compile(
    rf'(?<!\w)(?:(?:{_GIYIM_RENK})\s+)?(?:{_GIYIM_DESEN}\s+)?(?:{_GIYIM_ESYA})'
    rf'(?:\s+(?:ve|and)\s+(?:(?:{_GIYIM_RENK})\s+)?(?:{_GIYIM_DESEN}\s+)?(?:{_GIYIM_ESYA}))*',
    re.IGNORECASE)
_CIZGILI = re.compile(r'çizgili\w*|striped\w*', re.IGNORECASE)

# Faz I Madde 3 genişlemesi: "TEK karakter kıyafet/YÜZ devamlılığı" — kıyafetle aynı sorun yüz/kimlik
# tarifinde de var (sahne 1 sarışın+mavi gözlü, sahne 2 sebepsizce esmer+yeşil gözlü). Aynı mekanizma:
# yalnız önceden GEÇEN tarifi, kendi tarifi olmayan sonraki sahnelere taşır, uydurmaz. Uzun/tekil-anlamlı
# kökler (saçlı/gözlü/sakallı/tenli) açık \w* ile, "kel"/"bald" gibi kısa kökler \b ile sınırlı.
# "bald eagle"/"bearded dragon" (tür adı)/"bıyıklı balina" (baleen whale) gibi hayvan türü
# adlarıyla çakışmaması için o belirli ikili kalıplar negatif lookahead ile hariç tutulur
# (kıyafet düzeltmesindeki "hat"/"cap"/"bag" hayvan-değil ama gerçek-kelime çakışmasıyla aynı sınıf).
_YUZ_RENK = _GIYIM_RENK + r'|kumral\w*|kızıl\w*|auburn\w*|ginger\w*'
_YUZ_OZELLIK = (r'saçl[ıi]\w*|saçs[ıi]z\w*|gözl[üu]\w*|sakall[ıi]\w*|sakals[ıi]z\w*|'
                r'b[ıi]y[ıi]kl[ıi]\w*(?!\s+(?:balina\w*|whale\w*))|tenli\w*|sar[ıi]ş[ıi]n\w*|esmer\w*|'
                r'blonde\w*|brunette\w*|bearded\w*(?!\s+dragon\w*)|kel\b(?!\s+kedi\w*)|bald\b(?!\s+eagle\w*)')
_YUZ_IFADE = re.compile(
    rf'(?<!\w)(?:(?:{_YUZ_RENK})\s+)?(?:{_YUZ_OZELLIK})'
    rf'(?:\s+(?:ve|and)\s+(?:(?:{_YUZ_RENK})\s+)?(?:{_YUZ_OZELLIK}))*',
    re.IGNORECASE)


def kiyafet_devamliligini_tasi(sahneler: List[Tuple[float, float, str]]) -> List[Tuple[float, float, str]]:
    """Bir sahnede geçen kıyafet/ayakkabı/aksesuar VE yüz/saç/göz tarifini, kendi tarifi olmayan
    sonraki sahnelere taşır.

    Tek karakterli (çok kişi ifadesi geçmeyen) çok sahneli videoda geçerli. Hiçbir şey uydurmaz, yalnız
    daha önce geçen tarifi aynen taşır (Faz H Madde 3: kıyafet; Faz I Madde 3: yüz/kimlik genişlemesi)."""
    if len(sahneler) < 2:
        return sahneler
    if _COK_KISI.search(" ".join(s[2] for s in sahneler)):
        return sahneler
    sonuc = []
    son_giyim: Optional[str] = None
    son_yuz: Optional[str] = None
    for bas, son, metin in sahneler:
        giyim_bulunan = [m.group(0) for m in _GIYIM_IFADE.finditer(metin)]
        yuz_bulunan = [m.group(0) for m in _YUZ_IFADE.finditer(metin)]
        if giyim_bulunan:
            son_giyim = ", ".join(giyim_bulunan)
        if yuz_bulunan:
            son_yuz = ", ".join(yuz_bulunan)
        ekler = []
        if not giyim_bulunan and son_giyim:
            ekler.append(f"hâlâ {son_giyim} giyiyor")
        if not yuz_bulunan and son_yuz:
            ekler.append(f"hâlâ {son_yuz}")
        # Faz J Madde 3 (Mert): desenli/çizgili giysi modelin en çok kaydığı yer (sade 3 çizgili
        # eşofman -> zebra/hapishane deseni). Desen geçen HER sahnede (kendi tarifi ya da taşınmış
        # fark etmez) kısa bir gerçekçilik çıpası eklenir.
        # Faz J takip (Mert, Keko Shorts ccccc.mp4 kare-kare incelemesi, 14 Ara): çapraz-sahne
        # deseni değişmese bile TEK sahne İÇİNDE (kesme yok) yatan/kıvrılan vücutta çizgi deseni
        # kumaş kıvrımını fiziksel takip etmek yerine kırılıp bulanık lekeye dönüşüyordu (kanıt:
        # /mnt/project-files/video/fazJ_analiz/shirt_bed.jpg, t=2.0s — 15 ardışık native kare
        # incelendi, bozulma kare kare SABİT/akmıyordu, yani RIFE/upscale kaynaklı değil, difüzyon
        # modelinin desenin kumaş yüzeyini doğru haritalamaması). Ayrı bir kıvrım-tutarlılığı
        # ipucu eklenir — sade "gerçekçi kumaş" çıpası bunu zaten kapsamıyordu.
        if son_giyim and _CIZGILI.search(son_giyim):
            ekler.append("gerçekçi kumaş dokusu, hayvan deseni değil")
            ekler.append("çizgiler kumaş kıvrımını doğal takip ediyor, düz baskı desen")
            # Faz K Madde 1 (Mert, Keko v2 viralite incelemesi sonrası): "sade 3 çizgili eşofman"
            # istendiğinde model çizgiyi gövdenin TAMAMINA yayıp zebra/hakem forması deseni üretiyordu
            # (yalnız çapraz-sahne/kumaş-kıvrım sınırının dışında, ayrı bir aşırı-yayılma kusuru).
            # Gövdenin düz/mat kalıp çizginin yalnız kol/yan şeritlerle sınırlı kalacağı açıkça belirtilir.
            ekler.append(
                "realistic everyday Turkish streetwear fabric, solid matte torso with subtle thin "
                "stripes only along sleeves and sides, clean stitched pockets and zipper, "
                "zero zebra/referee stripes, zero smeared ink/paint artifacts"
            )
        if ekler:
            sonuc.append((bas, son, f"{metin.rstrip(' .')}, " + ", ".join(ekler)))
        else:
            sonuc.append((bas, son, metin))
    return sonuc


# ─── Ses cinsiyeti / ekranda konuşan ─────────────────────────────────────────
_KADIN = re.compile(r'(?<!\w)(?:kadın\w*|kız\w*|bayan\w*|anne\w*|teyze\w*|hanım\w*|woman|women|female|girl|lady|she)(?!\w)', re.I)
_ERKEK = re.compile(r'(?<!\w)(?:erkek\w*|adam(?:ın|ı|a|lar\w*)?|oğlan\w*|bay(?:ın|ı|a)?|baba\w*|amca\w*|dede\w*|man|men|male|boy|guy|he)(?!\w)', re.I)
_SES_SOZCUK = r'(?:ses\w*|anlatıcı\w*|seslendir\w*|voice|narrat\w*|speaker)'
_KADIN_SES = re.compile(rf'(?:{_KADIN.pattern})[^.\n]{{0,25}}?{_SES_SOZCUK}|{_SES_SOZCUK}[^.\n]{{0,15}}?(?:{_KADIN.pattern})', re.I)
_ERKEK_SES = re.compile(rf'(?:{_ERKEK.pattern})[^.\n]{{0,25}}?{_SES_SOZCUK}|{_SES_SOZCUK}[^.\n]{{0,15}}?(?:{_ERKEK.pattern})', re.I)
# Ekran dışı anlatım: konuşanın yüzü videoda yok, dudak senkronu yapılmaz
_EKRAN_DISI = re.compile(r'(?<!\w)(?:anlatıcı\w*|dış ses|seslendirme\w*|sesli anlatım|voice[- ]?over|narrator\w*|off[- ]screen)', re.I)


def _cinsiyet(metin: str, konusan_cumleler: List[str]) -> Optional[str]:
    """Önce açık ses tarifi ("kadın anlatıcı sesi"), sonra konuşanın kendisi ("kadın ... diyor")."""
    k, e = bool(_KADIN_SES.search(metin)), bool(_ERKEK_SES.search(metin))
    if k != e:
        return "kadın" if k else "erkek"
    for c in konusan_cumleler:
        k, e = bool(_KADIN.search(c)), bool(_ERKEK.search(c))
        if k != e:
            return "kadın" if k else "erkek"
    return None


def _konusma_ayikla(text: str):
    parts = [m.group(1).strip() for m in _QUOTE_RE.finditer(text)]
    parts += [m.group(1).strip() for m in _COLON_SPEECH_RE.finditer(text)]
    return [p for p in parts if p]


# İngilizce metinde Türkçe anahtarlar aranmaz: "at eye level", "at chest height" -> horse_neigh
# gibi çakışmalar zenginleştirilmiş (İngilizce) promptta her videoya at kişnemesi ekliyordu
# (6 Ara, A/B v3: stüdyoda dans eden kadına at + doğa ambiyansı). Türkçe metinde İngilizce
# anahtarlar aranmaya devam eder (kullanıcılar "robot", "laser" gibi sözcükleri karıştırır).
_EN_IPUCU = re.compile(r'(?<!\w)(?:the|and|with|of|is|are|in|on|from|into|while)(?!\w)', re.I)
_TR_HARF = re.compile(r'[çğıöşüÇĞİÖŞÜ]')
# ASCII Türkçe tespiti: Türkçe işlev sözcükleri ve güçlü Türkçe ekler (P0, 7 Ara)
_TR_ISLEV_PARSER = frozenset({
    "ve", "bir", "ile", "gibi", "cok", "bu", "su", "icin", "icinde", "uzerinde", "altinda",
    "yaninda", "onunde", "arkasinda", "dogru", "sonra", "once", "kadar", "hem", "ya", "veya",
    "ama", "fakat", "cunku", "olan", "olarak", "eden", "yapan", "giden", "gelen",
})
_TR_GUCLU_EK_PARSER = re.compile(
    r"(?:[iu]yor(?:lar|du|dum|sun|uz|um)?|yor(?:lar|du)?|[ae]rken|[iu]yordu|m[ae]y[ae]|"
    r"l[ae]r[iu](?:n|nda|nde)?|s[iu]nd[ae]|[iu]nd[ae]|[iu]nd[ae]n|y[ae]r[ae]k|[ae]r[ae]k|m[iu]s)$"
)


def _ascii_turkce_mi_parser(metin: str) -> bool:
    """ASCII Türkçe tespiti: Türkçe harf yok ama Türkçe sözcük/ek içeriyor."""
    if _TR_HARF.search(metin):
        return False
    kelimeler = [w for w in re.findall(r"[a-z]+", metin.lower()) if len(w) >= 2]
    if not kelimeler:
        return False
    tr = sum(1 for w in kelimeler if w in _TR_ISLEV_PARSER or (len(w) >= 5 and _TR_GUCLU_EK_PARSER.search(w)))
    return tr >= 2 or (len(kelimeler) <= 3 and tr >= 1 and tr * 2 >= len(kelimeler))


def _ingilizce_mi(metin: str) -> bool:
    """Dil tespiti: Türkçe harf varsa, ya da ASCII Türkçe ise False; en az iki İngilizce işlev sözcüğü varsa True."""
    if _TR_HARF.search(metin) or _ascii_turkce_mi_parser(metin):
        return False
    return len(_EN_IPUCU.findall(metin)) >= 2


# Türkçe kısa anahtar olup yaygın bir İngilizce kelimeyle aynı yazılanlar: yalnızca Türkçe cümlede
# eşlenir. "Fixed camera at chest height" -> "at" (horse) -> kapalı stüdyo sahnesinde at kişnemesi
# ve MMAudio'da kuş/çimen sesi (ab17); "ok" (arrow), "cam" (camera).
_TR_KISA_CAKISAN = {"at", "ok", "cam"}
_TURKCE_CUMLE = re.compile(r'[çğıöşüÇĞÖŞÜİ]|(?<!\w)(?:bir|ve|ile|bu|şu|çok|gibi|için|olan|olarak|'
                           r'doğru|üzerinde|içinde|yanında|sonra|önce|ama|veya)(?!\w)')
# Görüntü/sinema terimi olup ses değil: "magic hour" (ışık), "negative space" (kadraj) ...
_IFADE_HARIC = re.compile(r'(?<!\w)(?:magic hour|golden hour|blue hour|negative space|color space|'
                          r'colour space|digital space|open space|empty space|screen space|'
                          r'living space|work ?space|office space|dramatic (?:light\w*|shadow\w*|'
                          r'contrast|sky|clouds?|angle|composition|framing|pose)|dramatik (?:ışık\w*|'
                          r'gölge\w*|kontrast\w*|gökyüzü\w*|açı\w*)|'
                          # müzik türü olarak 'dance' hareket sesi değildir (müzik sözcüğü kalır)
                          r'dans\w*(?=\s+müzi)|danc\w*(?=\s+(?:music|track|beat|song|tune|pop))|'
                          # 'ağlamaklı' sıfattır (hüzünlü); 'ağlıyor gibi' benzetmesi ses istemez
                          r'ağlamaklı\w*|\w+(?:[ıiuü]?yor|[ay][ae]n|[ae]n)\s+gibi(?!\w)|'
                          # ad benzetmesi ses kaynağı değil: "Köpek kurt gibi uluyor" (kurt yok)
                          r'\w+\s+gibi(?=\s+\w)|(?<=\w\s)like\s+an?\s+\w+|'
                          r'gül[ae][nr] yüz\w*)', re.I)   # "gülen yüzlü" gülümsemedir, kahkaha değil
_RUZGAR_ULUMA = re.compile(r'(?<!\w)(wind\w*)\s+howl\w*|(?<!\w)howl\w*\s+(?=wind)')
# Müzik ruh hâli anahtarları (dramatik, neşeli ...) yalnızca müzik açıkça istenmişse
_MUZIK_ISTEK = re.compile(r'(?<!\w)(?:müzi\w*|music\w*|soundtrack|score|melodi\w*|melody|şarkı\w*|song)',
                          re.I)


# Türkçe olumsuz fiil çekimi (-mıyor/-miyor/-muyor/-müyor, -maz/-mez, -madı/-medi, değil). Yalnız SFX
# eşlemesinde kullanılır: görsel prompttaki olumsuzluk kapsamı (_OLUMSUZ) değişmez.
_FIIL_OLUMSUZ = re.compile(r'(?<!\w)(?:\w{2,}m[ıiuü]yor\w*|\w{2,}m[ae]d[ıi](?:lar|ler)?|'
                           r'\w{2,}m[ae]m[ıi]ş\w*|değil\w*|'
                           # olumsuz sıfat-fiil: "dans etmeyen", "zıplamayan", "havlamadığı"
                           r'\w{2,}m[ae]y[ae]n(?:lar|ler)?\w*|\w{2,}m[ae]d[ıi]ğ\w*)(?!\w)', re.I)
# -maz/-mez bilerek yok: "Yılmaz", "Sönmez", "bitmez tükenmez" ad/sıfat olarak çok yaygın
# Durmayı olumsuzlamak sesi sürdürür: "yağmur dinmedi", "köpek susmuyor", "alkış kesilmiyor"
_DURMA_KOKU = re.compile(r'(?:din|dur|kesil|bit|sus|azal|yatış|sön|dindi|hafifle)', re.I)


def _fiil_olumsuz_mu(parca: str) -> bool:
    return any(not _DURMA_KOKU.match(m.group(0)) for m in _FIIL_OLUMSUZ.finditer(parca))


# Sıfat-fiil ("dans eden", "zıplayan", "koşan"): öncesi öznenin niteliğidir, yüklemin olumsuzluğu onu kapsamaz
_SIFAT_FIIL = re.compile(r'(?<!\w)(?!(?:neden|beden|zaman|insan|orman|meydan|bazen|aslan|yılan|tavan|liman)(?!\w))'
                         r'\w{2,}(?:[ae]n|y[ae]n)(?!\w)', re.I)


def _olumsuz_fiil_kapsami_disi(parca: str) -> str:
    """Olumsuz fiilin kapsamı dışında kalan kısım: kapsam, son sıfat-fiilden sonra başlayıp olumsuz
    fiilde biter. "Dans eden kadın hiç gülmüyor" -> "Dans eden"; "Köpek havlamıyor" -> ""."""
    kalan, bas = [], 0
    for m in _FIIL_OLUMSUZ.finditer(parca):
        if _DURMA_KOKU.match(m.group(0)):
            continue
        onek = parca[bas:m.start()]
        sf = list(_SIFAT_FIIL.finditer(onek))
        if sf:
            kalan.append(onek[:sf[-1].end()])
        bas = m.end()
        if re.search(r'(?:y[ae]n(?:lar|ler)?|ğ\w*)$', m.group(0), re.I):
            # olumsuz sıfat-fiil nitelediği adı da kapsar: "havlamayan köpek"
            sonraki = re.match(r'\W*\w+', parca[bas:])
            bas += sonraki.end() if sonraki else 0
    kalan.append(parca[bas:])
    return " ".join(k for k in kalan if k.strip())


def _anahtar_bul(metin: str, olumsuzlari_atla: bool = False) -> List[str]:
    """Metindeki SFX anahtarları, cümle cümle (dil-duyarlı, #157/#158).
    Metin bütünü İngilizceyse Türkçe anahtarlar hiç aranmaz; Türkçe kısa çakışan anahtarlar
    (at/ok/cam) yalnızca Türkçe cümlede eşlenir; müzik ruh hâli yalnız müzik istenen cümlede."""
    atla = _TURKCE_ANAHTARLAR if _ingilizce_mi(metin) else frozenset()
    found_sfx: List[str] = []
    for cumle in _cumleler(metin):
        if olumsuzlari_atla and _OLUMSUZ.search(cumle):
            cumle = _olumlu_kisim(cumle)
            if not cumle:
                continue
        if olumsuzlari_atla and _fiil_olumsuz_mu(cumle):
            # "Köpek havlamıyor, sadece yatıyor": olumsuz fiilli yan cümle ses istemez
            cumle = ", ".join(_olumsuz_fiil_kapsami_disi(p) for p in _YAN_AYRAC.split(cumle) if p and p.strip())
            cumle = re.sub(r'(?:,\s*)+', ', ', cumle).strip(" ,")
            if not cumle:
                continue
        turkce = bool(_TURKCE_CUMLE.search(cumle))
        muzik = bool(_MUZIK_ISTEK.search(cumle))
        lower_text = _tr_kucuk(_IFADE_HARIC.sub(" ", cumle)).replace("â", "a").replace("î", "i").replace("û", "u")
        lower_text = _RUZGAR_ULUMA.sub(r"\1", lower_text)   # "wind howling": rüzgâr, kurt değil
        haric_temiz = " ".join(w for w in re.findall(r"\w+", lower_text) if w not in _KISA_HARIC)
        for kw, desen in _SFX_DESENLERI:
            if kw in atla or (kw in _TR_KISA_CAKISAN and not turkce):
                continue
            canon = SFX_KEYWORDS[kw]
            if canon.startswith("music_") and not muzik:
                continue
            if kw in _HAREKET_ANAHTARLARI and not _INSAN_SOZ.search(cumle):
                continue      # hayvan/araç sahnesinde hareket fiilinden adım sesi türetilmez
            if desen.search(haric_temiz):
                if canon not in found_sfx:
                    found_sfx.append(canon)
                if " " in kw:   # "kapı zili", "araba kornası": içindeki kısa anahtar ayrıca sayılmaz
                    haric_temiz = desen.sub(" ", haric_temiz)
    if "ambulance_siren" in found_sfx and "police_siren" in found_sfx:   # "ambulans sireni" tek sirendir
        found_sfx.remove("police_siren")
    return found_sfx


# Sahnenin iç/dış mekân bağlamı: kapalı mekânda MMAudio'ya doğa/dış ortam sesi yasaklanır
_IC_MEKAN = re.compile(r'(?<!\w)(?:stüdyo\w*|studio\w*|oda(?:sı|sın\w*|da|dan|ya|nın|lar\w*)?(?!\w)|room\w*|ofis\w*|office\w*|iç mekân\w*|'
                       r'iç mekan\w*|indoors?|interior|salon\w*|mutfa\w*|kitchen|bedroom|living room|'
                       r'sınıf\w*|classroom|koridor\w*|hallway|corridor|restoran\w*|restaurant|kafe\w*|'
                       r'cafe|café|spor salonu\w*|gym|müze\w*|museum|kütüphane\w*|library|banyo\w*|'
                       r'bathroom|ev içi\w*|evin içi\w*|apartman dairesi\w*|apartment|garaj\w*|garage|'
                       r'sahne\w* (?:üstü|üzeri)|on stage|dans pisti\w*|dance floor|atölye\w*|workshop)', re.I)
_DIS_MEKAN = re.compile(r'(?<!\w)(?:dış mekân\w*|dış mekan\w*|outdoors?|outside|dışarı\w*|sokak\w*|street\w*|'
                        r'park(?:ta|tan|a|ı|ın|ında|s)?(?!\w)|plaj\w*|beach\w*|sahil\w*|orman\w*|forest\w*|dağ(?:da|dan|a|ı|ın|ında|lar\w*)?(?!\w)|mountain\w*|'
                        r'tarla\w*|(?<!depth of )fields?(?!\w)|çayır\w*|meadow\w*|bahçe\w*|garden\w*|deniz\w*|ocean\w*|'
                        r'sea\b|göl(?:de|den|e|ü|ün\w*|ler\w*)?(?!\w)|lake\w*|nehir\w*|river\w*|çöl\w*|desert\w*|çatı\w*|rooftop\w*|'
                        r'city\w*|şehir\w*|köy\w*|'
                        r'village\w*|harbor\w*|harbour\w*|liman\w*)', re.I)


def mekan_bul(metin: str) -> Optional[str]:
    """'ic' (yalnızca kapalı mekân izi), 'dis' (açık mekân izi) ya da None (belirsiz).
    Hava durumu (yağmur, kar) yer belirtmez: içeriden de duyulur/görülür."""
    ic, dis = bool(_IC_MEKAN.search(metin or "")), bool(_DIS_MEKAN.search(metin or ""))
    if ic and not dis:
        return "ic"
    return "dis" if dis else None


def _siz_temizle(metin: str) -> str:
    """'rüzgârsız', 'yağmursuz' gibi yokluk sözcüklerini atar: eskiden önek eşleme yüzünden
    'rüzgârsız' rüzgâr sesi, 'yağmursuz' yağmur sesi istiyordu."""
    def _degistir(m):
        kok = _tr_kucuk(m.group(1)).replace("â", "a").replace("î", "i").replace("û", "u")
        return " " if kok in SFX_KEYWORDS or kok in ("ses", "müzik", "muzik") else m.group(0)
    return _SIZ_EKI.sub(_degistir, metin)


def _sfx_bul(metin: str) -> List[str]:
    """Olumsuz cümleler, yokluk sözcükleri ve konuşma metni dışında kalan kısımlarda SFX anahtarları."""
    return _anahtar_bul(_siz_temizle(_QUOTE_RE.sub(" ", metin)), olumsuzlari_atla=True)


def ses_etiketleri(metin: str) -> List[str]:
    """Metindeki kanonik ses etiketleri (footsteps, ocean_waves ...). Sunucu, otomatik ortam yatağının
    görsel tarifinden duyulabilir ses etiketi türetmek ve CLAP denetimini bu etiketlere dayandırmak için
    kullanır: görsel cümlenin kendisi ("a man walking in the park") CLAP'ta hiçbir sesle eşleşmez."""
    return _sfx_bul(metin or "")


# ─── Ses yasakları (Mert, 6 Ara): görüntüye ait doğal ses açık; sahneyle alakasız ses ve
# kullanıcının kapattığı ses üretilmez ────────────────────────────────────────────────────
# ERR-FOX-01 düzeltmesi: tekil (?<!başka ) lookbehind silindi; bağlamsal _sessiz_mi() ile değiştirildi.
# Mutlak sessizlik ifadeleri (istisna bağlamı gerekmez):
_SESSIZ_MUTLAK = re.compile(
    r'(?<!\w)(?:sessiz|sessizce|tamamen sessiz|silent|soundless|mute|no audio|no sound|without sound'
    r'|ses(?:siz)? olsun)(?!\w)',
    re.I,
)
# "ses olmasın / sesli olmasın / hiç ses olmasın / ses istemiyorum" için bağlamsal analiz:
_SES_OLMASIN_RE = re.compile(
    r'(?<!\w)(?:hiç ses olmasın|ses(?:li)? olmasın|ses istemiyorum|hiç ses(?!\w))',
    re.I,
)
# İstisna kelime kümeleri (büyük/küçük harf bağımsız karşılaştırma için küçük harf):
_SES_ISTISNA_KELIMELERI = frozenset({
    "başka", "diğer", "ek", "fazladan", "harici", "yabancı", "ekstra", "ayrıca",
    "other", "extra", "additional", "another", "foreign", "external",
})
_SES_HARIC_KELIMELER = frozenset({"dışında", "hariç", "except", "excluding", "besides"})
_HAYVAN_SES_LISTESI = frozenset({
    "kuş", "bird", "ateş", "fire", "yağmur", "rain", "müzik", "music",
    "araba", "car", "insan", "human", "rüzgar", "su", "water",
    "dere", "nehir", "deniz", "okyanus", "kar",
})


_CUMLE_SINIRI = re.compile(r'[.!?;:\n—–]')
_KELIME = re.compile(r'\w+')


def _sessiz_mi(metin: str) -> bool:
    """Kullanıcı tam sessizlik mi istedi? (ERR-FOX-01 bağlamsal analiz)

    "ses olmasın" yalnız AYNI cümlecik içinde ve hemen önündeki sözcüklerle istisnalaşır:
    "başka/ek/diğer (bir) ses olmasın", "kuş ses olmasın", "X dışında/hariç ... ses olmasın".
    Alt dize değil sözcük karşılaştırması: "erkek" içindeki "ek", "karanlık" içindeki "kar",
    önceki cümledeki "kuş" istisna sayılmaz (eskiden "Bir erkek koşuyor, ses olmasın" sessiz değildi).
    """
    if _SESSIZ_MUTLAK.search(metin):
        return True
    tr = metin.lower()
    for m in _SES_OLMASIN_RE.finditer(tr):
        once = tr[:m.start()]
        sinirlar = list(_CUMLE_SINIRI.finditer(once))
        cumlecik = once[sinirlar[-1].end():] if sinirlar else once
        kelimeler = _KELIME.findall(cumlecik)
        # "başka bir ses", "kuş sesi"nden farklı olarak "kuş ses": son 2 sözcük ("bir" dolgu)
        son = [k for k in kelimeler[-2:] if k not in ("bir", "a", "any", "hiçbir")]
        if any(k in _SES_ISTISNA_KELIMELERI or k in _HAYVAN_SES_LISTESI for k in son[-1:]):
            continue
        if any(k in _SES_HARIC_KELIMELER for k in kelimeler):
            continue
        return True
    return False


_SIZ_EKI = re.compile(r'(?<!\w)(\w+?)(?:s[ıiuü]z)(?:l[ıiuü]k)?(?:\w{0,3})(?!\w)')
_MUZIK = re.compile(r'(?<!\w)(?:müzik\w*|muzik\w*|music)(?!\w)', re.I)
# Açık hava ambiyansı: kapalı mekânda, kullanıcı açıkça istemedikçe üretilmez.
_ACIK_HAVA = ("birds_chirping", "wind", "wind_light", "wind_storm", "forest_ambience", "leaves_rustle",
              "ocean_waves", "river_stream", "waterfall", "snow_wind", "cricket", "rooster", "cow_moo",
              "frog", "horse_neigh")


def _tarif(canon: str) -> str:
    return canon.replace("_", " ")


def _kullanici_yasaklari(metin: str, kacin: str = "") -> Tuple[List[str], bool]:
    """Kullanıcının açıkça kapattığı sesler (kanonik adlar) ve müzik yasağı."""
    olumsuz = [p for c in _cumleler(_QUOTE_RE.sub(" ", metin)) if _OLUMSUZ.search(c)
               for p, o in _yan_cumleler(c) if o]
    if kacin:
        olumsuz.append(kacin)
    yasak: List[str] = []
    for c in olumsuz:
        yasak += [k for k in _anahtar_bul(c) if k not in yasak]
    kucuk = _tr_kucuk(metin).replace("â", "a").replace("î", "i").replace("û", "u")
    for kok in _SIZ_EKI.findall(kucuk):  # rüzgarsız, yağmursuz, kuşsuz
        if kok in SFX_KEYWORDS and SFX_KEYWORDS[kok] not in yasak:
            yasak.append(SFX_KEYWORDS[kok])
    muzik = any(_MUZIK.search(c) for c in olumsuz) or bool(re.search(r'(?<!\w)m[uü]ziksiz', kucuk))
    return yasak, muzik


def ses_yasaklari(metin: str, istenen: List[str], kacin: str = "") -> Tuple[List[str], bool]:
    """(yasak ses tarifleri, sessiz mi). istenen: olumlu metinden bulunan SFX (mekân kuralı bunları
    yasaklamaz; kullanıcı açıkça kapattıysa yasaklanır)."""
    kullanici, muzik = _kullanici_yasaklari(metin, kacin)
    # Aynı promptta açıkça istenen ses yasaklanmaz (ör. KAÇINILACAKLAR "birden fazla şimşek
    # olmasın" görsel kısıttır; SES bölümündeki "gök gürültüsü" isteği geçerlidir).
    canon = [c for c in kullanici if c not in istenen]
    kapali = mekan_bul(metin) == "ic"
    if kapali:
        canon += [c for c in _ACIK_HAVA if c not in istenen and c not in canon]
    yasak = [_tarif(c) for c in canon]
    if muzik:
        yasak.append("music")
    if kapali and not any(c in istenen for c in _ACIK_HAVA):
        yasak.append("outdoor ambience")
    return yasak, _sessiz_mi(metin)


def _aileden(canon: str, yasak_canon: List[str], muzik: bool) -> bool:
    """Kanonik efekt, kullanıcının kapattığı bir sesin ailesinden mi? ('wind' -> snow_wind, wind_light)."""
    parca = set(canon.split("_"))
    if muzik and "music" in parca:
        return True
    return any(set(y.split("_")) <= parca for y in yasak_canon)


def _ses_kurallari(pp: "ParsedPrompt", metin: str) -> "ParsedPrompt":
    """Yasak/sessiz kurallarını uygular. Yalnız kullanıcının kapattıkları efekt listesinden düşer;
    mekân kuralı yalnız yasak listesine (MMAudio negatifi + ses QC) yazar."""
    pp.ses_yasak, pp.sessiz = ses_yasaklari(metin, pp.sfx_triggers, pp.avoid_text)
    if pp.sessiz:
        pp.sfx_triggers, pp.sfx_events = [], []
        pp.ses_bekleniyor = False
        return pp
    kullanici, muzik = _kullanici_yasaklari(metin, pp.avoid_text)
    # Yalnız AİLE düşer: "rüzgârsız" + "kar" -> snow_wind düşer; açıkça istenen sesin kendisi kalır.
    aile = [y for y in kullanici if y not in pp.sfx_triggers]
    pp.sfx_triggers = [c for c in pp.sfx_triggers if not _aileden(c, aile, muzik)]
    pp.sfx_events = [o for o in pp.sfx_events if not _aileden(o["sfx"], aile, muzik)]
    # sfx_miks (PR #161) her olayın "yasak" listesini MMAudio negatifine ekler (en fazla 12 öğe).
    if pp.ses_yasak:
        for o in pp.sfx_events:
            o["yasak"] = list(pp.ses_yasak[:12])
    # Sessiz mux fallback yasağı: ses niyeti varsa ses_bekleniyor=True (Anayasa md. FOX-01)
    pp.ses_bekleniyor = bool(pp.sfx_triggers or pp.sfx_events)
    return pp


# 'an' yalnız 'o/bu/şu an' olarak: tek başına İngilizce tanımlığıyla ('an energetic') çakışıyordu
_AN_ISARET = re.compile(r'(?<!\w)(?:anında|anda|(?:o|bu|şu)\s+an\b|sırasında|ile birlikte|indiği|çaktığı|düştüğü|'
                        r'patladığı|vurduğu|tek bir|bir kez|at the moment|when|as soon as|single|once)', re.I)
_HAFIF = re.compile(r'(?<!\w)(?:kısık|hafif|uzak\w*|alçak|yumuşak|soft|faint|distant|quiet|subtle|gentle)', re.I)
# Tek seferlik sesin görselde hangi olayla eşleşeceği (sahne metninde aranır)
_GORSEL_OLAY = {
    "thunder": r'(?:şimşek|yıldırım|lightning|bolt)',
    "explosion": r'(?:patla\w*|explo\w*)',
    "glass_break": r'(?:cam\w* kır\w*|glass)',
    "door_knock": r'(?:kapı\w*|door)',
    "gunshot": r'(?:ateş\w*|silah\w*|shot|gun)',
}


def sfx_olaylari(ses_metni: str, sahneler: List[Tuple[float, float, str]],
                 mekan: Optional[str] = None) -> List[dict]:
    """Ses tarifini cümle cümle zamanlı efekt olaylarına çevirir (olumsuz cümleler hariç).
    mekan ("ic"/"dis"/None) her olaya eklenir: sfx_miks kapalı mekânda dış ortam sesini yasaklar."""
    olaylar: List[dict] = []
    for c in _cumleler(_QUOTE_RE.sub(" ", ses_metni)):
        if _OLUMSUZ.search(c):
            c = _olumlu_kisim(c)
            if not c:
                continue
        for sfx in _sfx_bul(c):
            mod = "an" if _AN_ISARET.search(c) else "ortam"
            pencere = None
            if mod == "an" and sahneler and sfx in _GORSEL_OLAY:
                eslesen = [(b, e) for b, e, t in sahneler if re.search(_GORSEL_OLAY[sfx], t, re.I)]
                pencere = eslesen[-1] if eslesen else None
            olay = {"sfx": sfx, "mod": mod, "hafif": bool(_HAFIF.search(c)), "pencere": pencere}
            if mekan:
                olay["mekan"] = mekan
            if olay not in olaylar:
                olaylar.append(olay)
    return olaylar


def _gorsel_temizle(visual: str) -> str:
    for pat in _VISUAL_STRIP_PATTERNS:
        visual = re.sub(pat, "", visual, flags=re.IGNORECASE)
    return re.sub(r'\s+([,.])', r'\1', re.sub(r'\s{2,}', " ", visual)).strip(" ,.")


def parse(raw_prompt: str) -> ParsedPrompt:
    """
    Parse a single mixed prompt into visual, speech and SFX components.
    """
    text = raw_prompt.strip()
    bolumler = bolumlere_ayir(text)
    if not bolumler and ayracli_sahneler(text):
        bolumler = {"sahne": text}  # başlıksız "Sahne 1 ... | Sahne 2 ...": sahne akışı gibi işlenir
    if bolumler:
        return _bolumlu_parse(text, bolumler, raw_prompt)

    # 1. Extract speech (yalnızca tırnak içi ya da "fiil: metin")
    speech_parts = _konusma_ayikla(text)
    speech_text = " ".join(speech_parts)

    # Remove speech (ve konuşma varsa artık anlamsız kalan konuşma fiillerini) görselden çıkar
    visual = _COLON_SPEECH_RE.sub("", text)
    visual = _QUOTE_RE.sub("", visual)
    if speech_parts:
        visual = _BARE_VERB_RE.sub("", visual)
    visual = visual.strip()

    # 2. SFX: olumsuz cümleler ("yağmur olmasın") ve konuşma metni hariç
    found_sfx = _sfx_bul(text)

    # 3. Clean visual prompt
    visual = _gorsel_temizle(visual)

    konusan = [c for c in _cumleler(text) if _QUOTE_RE.search(c) or _BARE_VERB_RE.search(c)]
    return _ses_kurallari(ParsedPrompt(
        visual_prompt=visual if visual else text,
        speech_text=speech_text,
        sfx_triggers=found_sfx,
        raw=raw_prompt,
        voice_gender=_cinsiyet(text, konusan) if speech_text else None,
        on_camera_speaker=bool(speech_text) and not _EKRAN_DISI.search(text),
        sfx_events=sfx_olaylari(text, [], mekan_bul(text)),
    ), text)


# Günün saati: klipler ayrı üretildiği için yalnızca ilk sahnede yazan "alacakaranlık" ikinci
# klibe geçmiyordu (şimşek videosu: 1. klip alacakaranlık, 2. klip gündüz). Ortak metne eklenir.
_ZAMANLAR = ("alacakaranlık", "mavi saat", "gün batımı", "günbatımı", "gün doğumu", "şafak",
             "gece", "sabah", "öğle", "akşam", "dusk", "twilight", "sunset", "sunrise", "dawn", "night")


def _zaman(metin: str) -> Optional[str]:
    k = _tr_kucuk(metin)
    bulunan = [(m.start(), z) for z in _ZAMANLAR for m in [re.search(rf'(?<!\w){re.escape(z)}', k)] if m]
    return min(bulunan)[1] if bulunan else None


# KAÇINILACAKLAR'ın olumlu karşılıkları. LoRA'lı hızlı modda CFG 1 olduğu için negatif prompt
# hiç kullanılmıyor; yasak yalnızca pozitif metinde karşılığı yazılırsa etki eder
# (şimşek testi 2: "yağmur perdesi olmasın" denmesine rağmen bulutun altında yağmur sütunları).
_KACIN_OLUMLU = (
    (r'yağmur|yağış|rain', "Hava kuru ve berraktır."),
    (r'titreme|bulanık|flicker|blur', "Görüntü keskin, net ve kararlıdır."),
    (r'birden fazla şimşek|çok sayıda şimşek|multiple (?:lightning|bolts)', "Gökyüzünde yalnızca tek bir şimşek vardır."),
    (r'insan|kişi|people|person', "Manzara tamamen ıssızdır."),
)


# Fırtına/şimşek sahnesinde "yağmur olmasın" için genel "Hava kuru" yetmiyor: Wan fırtına
# bulutunun altına yağmur sütunları çiziyor (şimşek testi 3, 2. klip). Kuru fırtınayı açıkça
# tarif et; opus-mt çıktısı pod'da doğrulandı ("A dry storm without rain; ..." -> olumlu_yap
# "without rain"ı siler).
_FIRTINA_GORSEL = r'fırtına|şimşek|yıldırım|bulut|storm|lightning|cloud'
_KURU_FIRTINA = ("Yağmursuz kuru bir fırtına; hava kuru ve berraktır. "
                 "Yerle bulut arasındaki hava tamamen kurudur.")


def _kacin_olumlu(kacin: str, gorsel: str) -> str:
    k, g = _tr_kucuk(kacin), _tr_kucuk(gorsel)
    cumleler = []
    for desen, cumle in _KACIN_OLUMLU:
        if re.search(desen, k) and not re.search(desen, g):
            if desen.startswith("yağmur") and re.search(_FIRTINA_GORSEL, g):
                cumle = _KURU_FIRTINA
            cumleler.append(cumle)
    return " ".join(cumleler)


def _bolumlu_parse(text: str, bolumler: Dict[str, str], raw_prompt: str) -> ParsedPrompt:
    ses = bolumler.get("ses", "")
    # Konuşma önce SES bölümünden; orada yoksa tüm metinden (ör. sahne içinde "der: ...")
    speech_parts = _konusma_ayikla(ses) or _konusma_ayikla(text)
    speech_text = " ".join(speech_parts)

    sahne_metni = bolumler.get("sahne", "")
    sahneler, sahne_basliklari = sahne_basliklariyla_ayir(sahne_metni)
    ortak = " ".join(filter(None, (_olumlu_cumleler(bolumler.get("stil", "")),
                                   _olumlu_cumleler(bolumler.get("kamera", "")))))
    ortak = " ".join(filter(None, (ortak, _kacin_olumlu(bolumler.get("kacin", ""), " ".join(
        [sahne_metni, bolumler.get("stil", ""), bolumler.get("giris", "")])))))
    zaman = _zaman(" ".join([bolumler.get("giris", ""), sahne_metni, bolumler.get("stil", "")]))
    if zaman and sahneler and not all(_zaman(t) for _, _, t in sahneler):
        ortak = " ".join(filter(None, (f"Tüm sahnelerde zaman ve ışık aynı: {zaman}.", ortak)))
    if sahneler:
        govde = " ".join(t for _, _, t in sahneler)
    else:
        govde = _olumlu_cumleler(_QUOTE_RE.sub("", sahne_metni)) or _olumlu_cumleler(bolumler.get("giris", ""))
    visual = _gorsel_temizle(" ".join(filter(None, (govde, ortak))))
    if not visual:  # yalnızca SES/KAÇIN bölümü yazılmış: giriş metni görseldir
        visual = _gorsel_temizle(_olumlu_cumleler(_QUOTE_RE.sub("", bolumler.get("giris", ""))))

    # SFX yalnızca SES bölümünden (yoksa görsel bölümlerin olumlu cümlelerinden);
    # KAÇINILACAKLAR hiçbir zaman taranmaz.
    sfx_kaynak = ses if ses else " ".join(v for k, v in bolumler.items() if k not in ("kacin",))
    found_sfx = _sfx_bul(sfx_kaynak)

    konusan = [c for c in _cumleler(ses or text) if _QUOTE_RE.search(c) or _BARE_VERB_RE.search(c)]
    ekran_disi = bool(_EKRAN_DISI.search(ses or text))
    # Sahne başına konuşma yalnız TÜM konuşma sahnelerin içindeyse güvenilir (SES bölümündeki ayrı bir
    # konuşma metniyle çelişirse eski tek parça davranışına dönülür).
    sahne_konusma = sahne_konusmalari(sahne_metni) if len(sahneler) >= 2 else []
    if sahne_konusma and " ".join(t for _, t in sahne_konusma) != speech_text:
        sahne_konusma = []
    return _ses_kurallari(ParsedPrompt(
        visual_prompt=visual or text,
        speech_text=speech_text,
        sfx_triggers=found_sfx,
        raw=raw_prompt,
        scenes=sahneler,
        scene_titles=sahne_basliklari,
        scene_speech=sahne_konusma,
        shared_visual=ortak,
        avoid_text=". ".join(filter(None, [bolumler.get("kacin", "").strip(" ."), *_gorsel_olumsuzlar(
            " ".join(bolumler.get(k, "") for k in ("sahne", "giris", "stil", "kamera")))])),
        voice_gender=_cinsiyet(ses or text, konusan) if speech_text else None,
        on_camera_speaker=bool(speech_text) and not ekran_disi,
        sections=bolumler,
        sfx_events=sfx_olaylari(sfx_kaynak, sahneler, mekan_bul(text)),
    ), text)
