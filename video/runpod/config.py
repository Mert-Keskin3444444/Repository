import os
import re

MODEL_14B_ID  = "Wan-AI/Wan2.1-T2V-14B-Diffusers"
MODEL_1B3_ID  = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
MODEL_22B_ID  = "Wan-AI/Wan2.2-T2V-A14B-Diffusers"   # Wan 2.2 MoE (en yüksek kalite)
MODEL_5B_ID   = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"    # Telegram hattının modeli; Wan 2.1 yoksa sunucu da bunu kullanır
MODEL_I2V_ID  = "Wan-AI/Wan2.1-I2V-14B-480P-Diffusers"  # USE_I2V=1 ile karakter tutarlılığı
LORA_DIR     = "/workspace/loras"
LORA_14B     = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"
LORA_1B3     = "/workspace/loras/wan2.1_t2v_1.3b_lora_rank64_lightx2v_4step.safetensors"
LORA_I2V     = os.getenv("LORA_I2V_PATH", "/workspace/loras/wan2.1_i2v_lora_rank64_lightx2v_4step.safetensors")
# Çıktılar network volume'da (kalıcı): /root konteyner diskidir, pod kapanınca/yeniden yaratılınca
# videolar kayboluyordu. OUTPUT_DIR ortam değişkeniyle değiştirilebilir.
OUTPUT_DIR   = os.getenv("OUTPUT_DIR", "/workspace/outputs")
HF_HOME      = "/workspace/hf"
# HF_HOME, huggingface_hub İLK import edildiğinde sabitlenir (constants.HF_HUB_CACHE).
# load_model() içinde ayarlamak geç kalıyordu: server_main daha önce transformers'ı
# (prompt_gelistir vb.) yüklüyor. Sunucu sunucu_baslat.sh dışında, pod ortamındaki
# HF_HOME=/workspace/.cache/huggingface ile başlatılınca 14B önbellekte bulunamıyor
# ve site kapanıyordu (02:16 olayı). config, server_main'de proje modüllerinden önce
# import edildiği için burada ayarlamak her başlatma yolunda doğru önbelleği garanti eder.
os.environ["HF_HOME"] = HF_HOME
os.environ.pop("HF_HUB_CACHE", None)
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
TTS_PYTHON   = "/workspace/envs/tts/bin/python"
VOXCPM_PYTHON = "/workspace/envs/voxcpm/bin/python"
# Konuşma motoru: VoxCPM2 48 kHz, temiz (gürültü tabanı -83 dB); Chatterbox 24 kHz, -66 dB ve
# 99% enerji 5.8 kHz'in altında ("bozuk hoparlör" şikâyeti). VoxCPM kurulu değilse Chatterbox.
TTS_MOTOR = os.environ.get("MERT_TTS_MOTOR", "voxcpm2")

# BUG-11 FIX: pod'da betikler /workspace/video/runpod/ altinda; /upscale ve /tts burada
RUNPOD_DIR        = "/workspace/video/runpod"
HD60_PY           = os.path.join(RUNPOD_DIR, "hd60.py")
SEEDVR2_CLI       = "/workspace/apps/SeedVR2/inference_cli.py"
SEEDVR2_MODEL_DIR = "/workspace/models/SEEDVR2"
SES_KLASORU       = "/workspace/video/sesler"

# Erkek/kadin referans ses yollari (kurulum.sh tarafindan olusturulan dizine yerlestirilir)
# "nötr" (cinsiyet belirtilmemiş) da sabit bir anlatıcıya bağlanır: referanssız TTS her seferinde
# farklı/rastgele bir ses veriyordu.
VOICE_REFS = {
    "erkek": os.path.join(SES_KLASORU, "erkek.wav"),
    "kadın": os.path.join(SES_KLASORU, "kadin.wav"),
    "kadin": os.path.join(SES_KLASORU, "kadin.wav"),
    "nötr":  os.path.join(SES_KLASORU, "erkek.wav"),
    "notr":  os.path.join(SES_KLASORU, "erkek.wav"),
}

# Duygu -> VoxCPM2 konuşma tarzı tarifi (Chatterbox'ın exaggeration/cfg karşılığı)
EMOTION_STIL: dict = {
    "nötr":    "calm, clear and natural speaking voice",
    "notr":    "calm, clear and natural speaking voice",
    "duygulu": "warm, emotional and expressive voice",
    "sinirli": "tense, angry and forceful voice",
    "sakin":   "very calm, soft and soothing voice",
    "rahat":   "relaxed, easygoing and friendly voice",
    "relax":   "relaxed, easygoing and friendly voice",
}

# Duygu -> Chatterbox exaggeration / cfg_weight eslesmesi
EMOTION_PARAMS: dict = {
    "nötr":    {"exaggeration": 0.5, "cfg": 0.5},
    "notr":    {"exaggeration": 0.5, "cfg": 0.5},
    "duygulu": {"exaggeration": 0.8, "cfg": 0.3},
    "sinirli": {"exaggeration": 1.0, "cfg": 0.3},
    "sakin":   {"exaggeration": 0.3, "cfg": 0.7},
    "rahat":   {"exaggeration": 0.2, "cfg": 0.8},
    "relax":   {"exaggeration": 0.2, "cfg": 0.8},
}

RIFE_SCRIPT = os.path.join(RUNPOD_DIR, "rife_interp.py")
# In-process RIFE repo (PR #39: startup'ta bir kez yuklenir)
RIFE_REPO   = "/workspace/apps/Practical-RIFE"
# Sahne kesmesi eşiği (Faz C Görev 6c): iki kaynak kare arasındaki küçültülmüş gri ortalama mutlak fark
# (0-1) bunu aşarsa RIFE ara kare SENTEZLEMEZ, en yakın kaynak kare kullanılır (kesme boyunca biçim
# eriyerek birbirine dönüşmesin). rife_interp.py --sahne varsayılanıyla aynı (0.2); in-process yolda yoktu.
# Ölçüm (16 fps Wan klipleri): normal hareket en çok 0.013, şimşek çakması 0.22-0.29. 0 kapatır.
RIFE_SAHNE_ESIGI = float(os.environ.get("RIFE_SAHNE_ESIGI", "0.2"))


def model_indirilmis(model_id: str) -> bool:
    """Model HF önbelleğinde gerçekten var mı? Silinen modelden kalan boş klasör sayılmaz."""
    snap = os.path.join(HF_HOME, "hub", "models--" + model_id.replace("/", "--"), "snapshots")
    try:
        return any(os.path.isfile(os.path.join(snap, s, "model_index.json")) for s in os.listdir(snap))
    except OSError:
        return False


def _sunucu_5b_mi() -> bool:
    """Wan 2.1-14B diskten silindiyse ve Wan2.2-TI2V-5B duruyorsa sunucu 5B ile çalışır.

    Eskiden 14B bulunamayınca açılış betiği Wan 2.1-1.3B'yi indiriyor, web arayüzü de hiçbir uyarı
    vermeden en düşük kaliteli modelle üretiyordu. WAN_SERVER_MODEL=wan21 / wan22 ve USE_I2V=1 bilinçli
    seçimdir, dokunulmaz."""
    if os.environ.get("WAN_SERVER_MODEL", "").strip().lower() in ("wan21", "wan22"):
        return False
    if os.environ.get("USE_I2V", "").strip() not in ("", "0", "false", "False"):
        return False
    return model_indirilmis(MODEL_5B_ID) and not model_indirilmis(MODEL_14B_ID)


# Açılışta bir kez karar verilir: süre planı (SRC_FPS/MAX_FRAMES) istek doğrulanırken, model yüklenmeden
# önce de okunuyor; ikisi farklı modeli varsayarsa video kısalır ya da ağır çekim olur.
SUNUCU_5B   = _sunucu_5b_mi()
SRC_FPS     = 24 if SUNUCU_5B else 16
MAX_FRAMES  = 121 if SUNUCU_5B else 81
# Turbo LoRA'sı olmayan modelde istemci adım vermediyse kullanılan adım (5B: Telegram hattıyla aynı)
LORASIZ_ADIM = 30 if SUNUCU_5B else 50

# UYARI — BU NEGATİF VARSAYILAN MODDA (Turbo) HİÇ UYGULANMAZ.
# workers.py hizlandir.metin_kodla(..., cfg_var=guidance > 1.0) çağırır; Turbo'da guidance=1.0 olduğu için
# cfg_var False olur ve hizlandir.py encode_prompt'a negative_prompt=None, do_classifier_free_guidance=False
# geçer, negative_prompt_embeds hiç kurulmaz. _metin_mekik kapalı yolda negatif pipe'a gitse bile
# guidance_scale=1.0'da CFG matematiksel olarak kapalıdır: sonuç aynı.
# Yani buraya terim eklemek Turbo'da HİÇBİR ŞEY yapmaz — yalnız Sinema'da (CFG 5) çalışır.
# Faz F kanıtı: "Bright tones, overexposed" en başta duruyor olmasına rağmen tek çekim içinde parlaklık
# 83.9 -> 142.5 çıktı. Gerçek etki isteyen her kural prompt_gelistir.py'de OLUMLU tarafa yazılmalı.
WAN_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards, "
    # El/kol/eklem bozulmaları (Mert denetimi). Not: yalnız CFG > 1'de etkili; hızlı modda
    # (LightX2V, CFG 1.0) negatif prompt kullanılmaz, orada anatomi QC + re-roll devrede.
    "twisted wrists, backwards elbows, unnaturally bent arms, extra joints, melting hands, "
    "morphing limbs, stiff straight legs, extra arms, missing hands, "
    # Fizik/zemin (Faz C Görev 6b): araç/bina/nesne zemine gömülme, tekerlek bozulması, yazı bozulması.
    # Yalnız CFG > 1'de (Sinema modu) etkili; Turbo'da (CFG 1) karşılığı pozitif prompttaki fizik ekleri.
    "sinking into ground, clipping through surface, morphing wheels, floating objects, sliding in place, "
    "unnatural physics, distorted geometry, warping architecture, gibberish text, deformed signs, "
    "melting textures, "
    # Arka plan titreşimi (Faz E PR-C): pencere/jaluzi ışığı kareden kareye kıpırdıyor, sahnede olmayan
    # asılı kumaş beliriyordu. Yalnız CFG > 1'de (Sinema modu) etkili.
    "background window shimmer, flickering blinds, random hanging cloth, "
    # Köşe artefaktı (Faz F Görev 2): kenardan sızan siyah gölge, koyu köşeler, havada süzülen kumaş.
    "dark corner artifacts, black shadow creeping from edge, heavy vignetting, phantom dark shapes, "
    "random floating cloth"
)

# Fizik negatifleri istenen sahneyle çelişmesin: "balon havada süzülüyor" isteğinde "floating objects",
# kayak/kaykayda "sliding in place", batan gemide "sinking into ground" negatifte kalırsa CFG 5 (Sinema)
# tam istenen hareketi bastırır. Prompt (Türkçe ya da İngilizce) bu sahneleri anıyorsa o terim çıkarılır.
_FIZIK_CELISKI = {
    "floating objects": re.compile(
        r"(?<!\w)(?:s[üu]z[üu]l|u[çc](?:uyor|u[şs]|an|ak|ar\b|arak|tu|ma)|havada|balon|uzay|astronot|yer[çc]ekimsiz|"
        r"su\s?alt|y[üu]z(?:[üu]yor|en\b|erek)|float|hover|levitat|fl(?:y|ies|ying|ew)\b|glid|drift|balloon|"
        r"space|astronaut|zero.gravity|underwater|swim|bubble|kite|u[çc]urtma)", re.I),
    "sliding in place": re.compile(
        r"(?<!\w)(?:kay(?:ak|kay|[ıi]yor|an\b|arak)|patin|s[öo]rf|k[ıi]zak|ski|skat|slid|surf|sled)", re.I),
    "sinking into ground": re.compile(
        r"(?<!\w)(?:bat(?:[ıi]yor|an\b|arak|t[ıi])|batakl|sink|sank|sunk|quicksand|swamp)", re.I),
    # Perde/çamaşır/bayrak istenen sahnede asılı kumaş negatifi istenen öğeyi bastırır
    "random hanging cloth": re.compile(
        r"(?<!\w)(?:perde|[çc]ama[şs][ıi]r|bayrak|k[uü]ma[şs]|[çc]ar[şs]af|kilim|havlu|"
        r"curtain|drape|laundry|flag|banner|cloth(?!ing|e)|fabric|bedsheet|tapestr|towel)", re.I),
    "random floating cloth": re.compile(
        r"(?<!\w)(?:perde|[çc]ama[şs][ıi]r|bayrak|k[uü]ma[şs]|[çc]ar[şs]af|kilim|havlu|"
        r"curtain|drape|laundry|flag|banner|cloth(?!ing|e)|fabric|bedsheet|tapestr|towel)", re.I),
}
# Korku/gerilim/noir: karanlık köşe ve vinyet istenen görünümdür (korku stili "deep blacks", "vignette" ister);
# köşe artefaktı negatifi Sinema'da (CFG 5) bunu bastırır. TR fikir ya da EN son prompt.
_KARANLIK_STIL = re.compile(
    r"(?<!\w)(?:korku|gerilim|kabus|karanl[ıi]k|korkun[çc]|deh[şs]et|[üu]rperti|vinyet|horror|eerie|creepy|haunted|"
    r"nightmare|thriller|noir|vignett?e|deep blacks|harsh shadows)", re.I)
_FIZIK_CELISKI.update({t: _KARANLIK_STIL for t in (
    "dark corner artifacts", "black shadow creeping from edge", "heavy vignetting", "phantom dark shapes")})


def varsayilan_negatif(prompt=""):
    """WAN_NEGATIVE; prompt bilerek süzülme/kayma/batma istiyorsa çelişen fizik terimi çıkarılmış hâli."""
    neg = WAN_NEGATIVE
    for terim, desen in _FIZIK_CELISKI.items():
        if prompt and desen.search(prompt):
            neg = neg.replace(f", {terim}", "")
    return neg

MAX_UPLOAD_BYTES   = 500 * 1024 * 1024
# API şemasında (kullanıcı çözünürlük seçimi) yalnız bu dördü geçerli. "480p" kullanıcıya KAPALI
# (GM, 13 Ara, Faz G) — arayüzde kart yok, /generate ve /jobs/generate buna HTTP 400 döner
# (server_main.py _VALID_RESOLUTIONS kontrolü). Sinema modunun kendi iç üretim boyutu bu şemanın
# DIŞINDA, ayrı `SINEMA_URETIM_BOYUTU` anahtarıyla tutulur — aşağıya bakınız.
_VALID_RESOLUTIONS = {"720p", "1080p", "4k"}

# Üretim boyutu (genişlik, yükseklik), Wan 16'nın katı ister. 1080p/4k düşük çözünürlükte üretilip
# hd60 ile büyütülür; hd60 yönü kaynaktan alır (dikeyde 720x1280 -> 1080x1920 / 2160x3840).
# A/B v3: "dikey" istenen videolar 832x480 yatay üretiliyordu (ab07, ab17), çünkü boyut hep yataydı.
# 1080p 832x480'den 1280x720'ye çıkarıldı (Mert, 13 Ara): eskiden ESRGAN x2 -> 1664x960 çıkıyor,
# oradan 1920x1080'e 1,15x BÜYÜTÜLÜYORDU (bicubic gerdirme, yumuşak çıktı). Artık x2 -> 2560x1440,
# oradan 1920x1080'e 0,75x KÜÇÜLTME (antialias'lı) — büyütme yönü tersine döndü, kalite ödünü yok.
# VRAM tavanı artmaz: 1280x720 üretim ve 2560x1440 ESRGAN ara boyutu 720p/4k yollarında zaten var.
_URETIM_BOYUTU = {"720p": (1280, 720), "1080p": (1280, 720), "4k": (1280, 720)}

# Sinema modunun kendi üretim boyutu: 20 adım + CFG 5, 1280x720'de çok yavaş olduğu için kullanıcının
# seçtiği çözünürlükten BAĞIMSIZ her zaman bu boyutta üretilip hd60 ile büyütülür (server_main.py,
# "sinema: ... üretim + büyütme" yorumu). KASITLI karar, unutulmuş miras DEĞİL — iki çağrı noktasında
# (server_main.py:595, :1452) tutarlı ve kodda belgeli. ÖLÇÜLMEMİŞ olan: 1280x720'de 20 adım/CFG 5'in
# A40'ta gerçekten "çok yavaş" mı yoksa artık kabul edilebilir mi olduğu — bunu söylemek için pod'da
# A/B gerekir, burada iddia edilmez. Eskiden `_URETIM_BOYUTU["480p"]` ile aynı sözlükteydi; kullanıcı
# API şemasından "480p" kaldırılınca (Faz G) o anahtar bu şemanın dışına, kendi sabitine taşındı.
SINEMA_URETIM_BOYUTU = (832, 480)
_DIKEY_RE = re.compile(
    r"(?<!\w)(?:dikey\s+(?:video|format\w*|çekim\w*|kadraj\w*)|\(\s*dikey\b|9\s*:\s*16|"
    r"vertical\s+(?:video|format)|portrait\s+(?:video|format)|shorts|reels|tiktok)(?!\w)",
    re.IGNORECASE,
)


def dikey_mi(metin: str) -> bool:
    """Prompt açıkça dikey (9:16) format istiyor mu? ("dikey bir uçurum" gibi sahne tarifleri sayılmaz.)"""
    return bool(_DIKEY_RE.search(metin or ""))


def uretim_boyutu(resolution: str, dikey: bool = False) -> tuple:
    """Çözünürlük + yön -> Wan üretim boyutu (genişlik, yükseklik). Dikeyde kenarlar yer değiştirir.

    `resolution="sinema"` Sinema modunun kendi sabit üretim boyutunu döndürür (kullanıcının seçtiği
    çözünürlükten bağımsız); `_VALID_RESOLUTIONS` şemasının dışındadır, server_main bunu kullanıcıdan
    almaz, yalnız sinema dalında kendi geçer.
    """
    if SUNUCU_5B and resolution == "sinema":
        resolution = "720p"  # 5B yalnız 720p için eğitildi; 480p'de görüntü belirgin bozulur
    w, h = SINEMA_URETIM_BOYUTU if resolution == "sinema" else _URETIM_BOYUTU.get(resolution, _URETIM_BOYUTU["4k"])
    if dikey and (w, h) == SINEMA_URETIM_BOYUTU:
        return 480, 848  # 832x480'in dikeyi 480x832 değil: Shorts'ta test edilmiş 480x848 (BUG-13)
    return (h, w) if dikey else (w, h)
_QUEUE_MAX         = 8


# --- Wan örnekleyici flow_shift (FAZ C Görev 6d, 12 Ara) -------------------------------------------
# Yükleme 3.0 kurar (model_loader). Wan önerisi: 480p -> 3.0, 720p -> 5.0. 4K/720p turbo 720p ürettiği
# halde 3.0 kullanıyor; görsel etkisi pod'da A/B ile kanıtlanmadan varsayılan DEĞİŞMEZ.
#   WAN_FLOW_SHIFT boş/yok : dokunulmaz (yüklemedeki 3.0)
#   WAN_FLOW_SHIFT=oto     : kısa kenar >= 720 -> 5.0, değilse 3.0
#   WAN_FLOW_SHIFT=<sayı>  : her üretimde o değer (0.5-20)
FLOW_SHIFT_480P, FLOW_SHIFT_720P = 3.0, 5.0


def flow_shift_sec(width: int, height: int):
    """Bu üretim için flow_shift; None = değiştirme. Geçersiz değer uyarıyla yok sayılır."""
    deger = os.environ.get("WAN_FLOW_SHIFT", "").strip().lower()
    if not deger:
        return None
    if deger == "oto":
        return FLOW_SHIFT_720P if min(int(width), int(height)) >= 720 else FLOW_SHIFT_480P
    try:
        x = float(deger)
    except ValueError:
        print(f"[config] UYARI: WAN_FLOW_SHIFT={deger!r} geçersiz (boş, 'oto' ya da sayı); yok sayıldı")
        return None
    if not 0.5 <= x <= 20.0:
        print(f"[config] UYARI: WAN_FLOW_SHIFT={x} 0.5-20 dışında; yok sayıldı")
        return None
    return x
