#!/usr/bin/env python3
"""
tts_duygu.py — Türkçe TTS Duygu Katmanı (çok-motorlu)

Desteklenen duygular (--duygu):
  sinirli   neşeli    üzgün    sakin     korkmuş
  alaycı    fısıltı   bağıran  gülen     ağlamaklı
  heyecanlı yorgun    normal

Motor seçimi (--motor oto|orpheus|voxcpm2|chatterbox):
  oto      — her duygu için en iyi mevcut motor otomatik seçilir
  voxcpm2  — VoxCPM2/Trendyol-TTS (stil metni talimatı) — temel duygular
  orpheus  — Orpheus-TTS Türkçe (<chuckle>, <sigh>, <gasp>…) — paralinguistik sesler
  chatterbox — Chatterbox Multilingual (exaggeration + cfg_weight) — yedek

NOT: Fish-Speech 1.5 Türkçe desteklemiyor (13 dil içinde yok) ve lisansı
CC-BY-NC-SA (ticari yasak). Bu nedenle fish motoru çıkarıldı.

Kullanım:
  python tts_duygu.py --text "Bunu sana söylemek zorundayım." --duygu sinirli --out ses.wav
  python tts_duygu.py --text "..." --duygu neşeli --ref sesim.wav --out ses.wav
  python tts_duygu.py --test --out /tmp/duygu_test/   # 13 duygu için test sesleri üretir
  python tts_duygu.py --karsilastir --duygu üzgün --text "..." --out /tmp/

Kurulum: bash /workspace/video/duygu_kurulum.sh
"""
import argparse
import os
import re
import subprocess
import sys
import shutil
import tempfile
import threading
import time

import numpy as np

W = os.environ.get("VIDEO_KOK", "/workspace")
SES_KLASORU = os.environ.get("SES_KLASORU", f"{W}/video/sesler")
ORPHEUS_PY = f"{W}/envs/orpheus/bin/python"
VOXCPM_PY = f"{W}/envs/voxcpm/bin/python"
os.environ.setdefault("HF_HOME", f"{W}/hf")

# ---------------------------------------------------------------------------
# Duygu haritası
# Her duygu için motor başına ayarlar.
# ---------------------------------------------------------------------------
# Fish-Speech 1.5 Türkçe desteklemiyor; "fish_etiket" alanları gelecekte
# Türkçe destekli bir model için yer tutucu olarak bırakıldı.
DUYGULAR = {
    "sinirli": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "çok sinirli ve öfkeli, sert, hızlı ve vurgulu",
        "chatterbox_exaggeration": 0.9,
        "chatterbox_cfg": 0.25,
        "post_fx": ["harshEQ"],
        "tercih": "voxcpm2",
    },
    "neşeli": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "neşeli ve canlı, enerjik ve hızlı",
        "chatterbox_exaggeration": 0.75,
        "chatterbox_cfg": 0.5,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "üzgün": {
        "orpheus_etiketler": ["<sniffle>"],
        "voxcpm_stil": "üzgün ve kederli, yavaş, düşük enerjili",
        "chatterbox_exaggeration": 0.65,
        "chatterbox_cfg": 0.6,
        "post_fx": ["lowpass_warm"],
        "tercih": "voxcpm2",
    },
    "sakin": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "sakin ve huzurlu, net ve yavaş",
        "chatterbox_exaggeration": 0.3,
        "chatterbox_cfg": 0.5,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "korkmuş": {
        "orpheus_etiketler": ["<gasp>"],
        "voxcpm_stil": "korkmuş ve telaşlı, titreyen ses, hızlı ve dağınık",
        "chatterbox_exaggeration": 0.85,
        "chatterbox_cfg": 0.3,
        "post_fx": ["tremolo_fast"],
        "tercih": "voxcpm2",
    },
    "alaycı": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "alaycı ve küçümseyen, monoton ama vurgulu, tiyatral",
        "chatterbox_exaggeration": 0.7,
        "chatterbox_cfg": 0.4,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "fısıltı": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "fısıltıyla konuşan, çok sessiz ve yakın",
        "chatterbox_exaggeration": 0.4,
        "chatterbox_cfg": 0.5,
        "post_fx": ["whisper"],
        "tercih": "voxcpm2",
    },
    "bağıran": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "bağırarak konuşan, çok yüksek ve güçlü ses",
        "chatterbox_exaggeration": 1.0,
        "chatterbox_cfg": 0.2,
        "post_fx": ["shout_boost"],
        "tercih": "voxcpm2",
    },
    "gülen": {
        # Orpheus Türkçe: <chuckle> gülen sesin en doğal yolu
        "orpheus_etiketler": ["<chuckle>"],
        "voxcpm_stil": "gülerek konuşan, neşeli ve keyifli, gülen nefesler arasında",
        "chatterbox_exaggeration": 0.8,
        "chatterbox_cfg": 0.45,
        "post_fx": [],
        "tercih": "orpheus",
    },
    "ağlamaklı": {
        "orpheus_etiketler": ["<sniffle>", "<sob>"],
        "voxcpm_stil": "ağlamaklı ve titreyen, boğuk ve kırık ses",
        "chatterbox_exaggeration": 0.75,
        "chatterbox_cfg": 0.55,
        "post_fx": ["tremolo_soft", "lowpass_warm"],
        "tercih": "orpheus",
    },
    "heyecanlı": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "çok heyecanlı ve coşkulu, hızlı ve yükselen tonlama",
        "chatterbox_exaggeration": 0.85,
        "chatterbox_cfg": 0.35,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "yorgun": {
        "orpheus_etiketler": ["<yawn>"],
        "voxcpm_stil": "yorgun ve bitkin, yavaş ve düşük enerjili, iç çekiyor",
        "chatterbox_exaggeration": 0.4,
        "chatterbox_cfg": 0.65,
        "post_fx": ["slow_down"],
        "tercih": "voxcpm2",
    },
    "normal": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "",
        "chatterbox_exaggeration": 0.5,
        "chatterbox_cfg": 0.5,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    # --- Genişletilmiş duygular (toplam 22) ---
    "şaşkın": {
        "orpheus_etiketler": ["<gasp>"],
        "voxcpm_stil": "şaşkın ve hayrete düşmüş, yükselen tonlama, duraklayan söyleyiş",
        "chatterbox_exaggeration": 0.8,
        "chatterbox_cfg": 0.35,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "iğneleyici": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "iğneleyici ve kışkırtıcı, düz ve bıçak gibi keskin tonlama",
        "chatterbox_exaggeration": 0.65,
        "chatterbox_cfg": 0.4,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "romantik": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "romantik ve yumuşak, sıcak, yavaş ve derin nefesli",
        "chatterbox_exaggeration": 0.55,
        "chatterbox_cfg": 0.55,
        "post_fx": ["lowpass_warm"],
        "tercih": "voxcpm2",
    },
    "kararlı": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "kararlı ve güçlü, net vurgular, yavaş ama otoriter",
        "chatterbox_exaggeration": 0.7,
        "chatterbox_cfg": 0.45,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "isteksiz": {
        "orpheus_etiketler": ["<sigh>"],
        "voxcpm_stil": "isteksiz ve sıkılmış, düşük enerji, monoton ve çekingen",
        "chatterbox_exaggeration": 0.35,
        "chatterbox_cfg": 0.65,
        "post_fx": ["slow_down"],
        "tercih": "voxcpm2",
    },
    "gurur": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "gururlu ve kendinden emin, yüksek ve onurlu tonlama",
        "chatterbox_exaggeration": 0.75,
        "chatterbox_cfg": 0.45,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "mahcup": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "mahcup ve utangaç, titreyen ve düşük ses, duraksayan",
        "chatterbox_exaggeration": 0.4,
        "chatterbox_cfg": 0.6,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "tarafsız_haber": {
        "orpheus_etiketler": [],
        "voxcpm_stil": "tarafsız haberci sesi, net, resmi ve düz tonlama",
        "chatterbox_exaggeration": 0.3,
        "chatterbox_cfg": 0.5,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
    "çocuksu": {
        "orpheus_etiketler": ["<laugh>"],
        "voxcpm_stil": "çocuksu ve masum, yüksek tiz ses, cıvıl cıvıl ve neşeli",
        "chatterbox_exaggeration": 0.8,
        "chatterbox_cfg": 0.4,
        "post_fx": [],
        "tercih": "voxcpm2",
    },
}

TEST_CUMLELER = {
    "sinirli":    "Bunu daha kaç kez söylemem gerekiyor? Seni dinlemekten bıktım!",
    "neşeli":     "Bugün harika bir gün, her şey yolunda gidiyor!",
    "üzgün":      "O günden sonra hiçbir şey eskisi gibi olmadı.",
    "sakin":      "Derin bir nefes al ve şu anki ana odaklan.",
    "korkmuş":    "Kapıdan bir ses geldi, ne olduğunu anlamaya çalıştım.",
    "alaycı":     "Tabii ki haklısın, sen her zaman en iyisini bilirsin.",
    "fısıltı":    "Bunu kimseye söyleme, sadece sen biliyorsun.",
    "bağıran":    "Dur! Oraya gitme, tehlikeli!",
    "gülen":      "Bu kadar komik bir şey daha önce hiç duymamıştım.",
    "ağlamaklı":  "Artık yok ya, bir daha göremeyeceğim onu.",
    "heyecanlı":  "İnanamıyorum, çok güzel bir haber bu!",
    "yorgun":          "Tamam tamam, bakacağım şimdi, biraz zaman ver bana.",
    "normal":          "Merhaba, bugün nasılsınız?",
    # Genişletilmiş duygular
    "şaşkın":          "Ne? Bu gerçek olamaz, inanamıyorum buna!",
    "iğneleyici":      "Oh çok zekice, bunu kendiliğinden mi buldun?",
    "romantik":        "Bu akşam sadece sen ve ben, başka kimse yok.",
    "kararlı":         "Bu işi bitireceğim, ne olursa olsun.",
    "isteksiz":        "Tamam işte, yapacağım ama mecbur kaldım.",
    "gurur":           "Biz bunu başardık, kimse yapamaz dedi ama başardık.",
    "mahcup":          "Yani… ben sadece… bilmiyorum nasıl söylesem.",
    "tarafsız_haber":  "Bugün Ankara'da hava sıcaklığı on iki derece olarak ölçüldü.",
    "çocuksu":         "Yeyyy! Dondurma yiyeceğiz, harika harika harika!",
}


# ---------------------------------------------------------------------------
# Yardımcı: ses yükleme / kaydetme
# ---------------------------------------------------------------------------
def _yukle_numpy(yol: str):
    import soundfile as sf
    wav, sr = sf.read(yol, dtype="float32")
    if wav.ndim > 1:
        wav = wav.mean(axis=1)
    return wav, sr


def _kaydet(wav: np.ndarray, sr: int, yol: str):
    import soundfile as sf
    os.makedirs(os.path.dirname(yol) or ".", exist_ok=True)
    tepe = float(np.max(np.abs(wav))) or 1.0
    if tepe > 0.95:
        wav = wav * (0.95 / tepe)
    sf.write(yol, wav, sr)


# ---------------------------------------------------------------------------
# Post-processing efektleri (FFmpeg tabanlı)
# ---------------------------------------------------------------------------
def _ornek_hizi(yol: str) -> str | None:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a:0",
         "-show_entries", "stream=sample_rate", "-of", "csv=p=0", yol],
        capture_output=True, text=True
    )
    sr = r.stdout.strip()
    return sr if r.returncode == 0 and sr.isdigit() else None


def _ffmpeg_efekt(giris: str, cikti: str, efekt: str):
    """Girdi wav'a FFmpeg ses efekti uygular."""
    filtre_map = {
        # Fısıltı: bandpass (1–4 kHz) + ses kısma
        "whisper": "highpass=f=300,lowpass=f=5000,volume=0.4",
        # Bağırma: normalize + hafif doyum (saturator)
        "shout_boost": "loudnorm=I=-6:TP=-1.5:LRA=5,aeval='if(between(t\\,0\\,999),tanh(val(0)*1.5),0)'",
        # Korkmuş/ağlamaklı: hızlı tremolo
        "tremolo_fast": "tremolo=f=6:d=0.4",
        # Üzgün/ağlamaklı: yavaş ve yumuşak tremolo
        "tremolo_soft": "tremolo=f=3.5:d=0.25",
        # Üzgün/ağlamaklı: sıcak alçak-geçiren filtre
        "lowpass_warm": "lowpass=f=4500",
        # Sinirli: hafif yüksek frekans vurgusu
        "harshEQ": "equalizer=f=3000:width_type=o:width=2:g=4",
        # Yorgun: %10 yavaşlat
        "slow_down": "atempo=0.9",
    }
    if efekt not in filtre_map:
        return giris
    gecici = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    # loudnorm çıkışı 192 kHz'e yükseltir; giriş örnekleme hızı korunmalı
    sr = _ornek_hizi(giris)
    r = subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-i", giris, "-af", filtre_map[efekt], *(["-ar", sr] if sr else []), gecici],
        capture_output=True
    )
    if r.returncode == 0:
        os.replace(gecici, cikti)
        return cikti
    # Başarısız olursa orijinali kullan, sessizce geç
    try:
        os.unlink(gecici)
    except OSError:
        pass
    return giris


def efekt_uygula(yol: str, efektler: list) -> str:
    """Verilen efektleri sırayla uygular, her adımda dosyayı günceller."""
    ilk = yol
    for efekt in efektler:
        gecici = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
        sonuc = _ffmpeg_efekt(yol, gecici, efekt)
        if sonuc == gecici:
            if yol != ilk:
                try:
                    os.unlink(yol)
                except OSError:
                    pass
            yol = gecici
        else:
            try:
                os.unlink(gecici)
            except OSError:
                pass
    return yol


# ---------------------------------------------------------------------------
# Motor kontrolü
# ---------------------------------------------------------------------------
def _motor_var(motor: str) -> bool:
    if motor == "orpheus":
        # Çalıştırıcı SNAC olmadan ses çözemez; yalnızca transformers yetmez
        return os.path.isfile(ORPHEUS_PY) or (_paket_var("transformers") and _paket_var("snac"))
    if motor == "voxcpm2":
        return os.path.isfile(VOXCPM_PY) or _paket_var("voxcpm")
    if motor == "chatterbox":
        return _paket_var("chatterbox")
    return False


def _paket_var(paket: str) -> bool:
    import importlib.util
    return importlib.util.find_spec(paket) is not None


def motor_sec(duygu: str) -> str:
    """Duygu için en iyi mevcut motoru seçer."""
    ayar = DUYGULAR.get(duygu, DUYGULAR["normal"])
    sira = [ayar["tercih"], "voxcpm2", "orpheus", "chatterbox"]
    for m in sira:
        if _motor_var(m):
            return m
    raise RuntimeError(
        f"Hiçbir TTS motoru kurulu değil. Kurmak için:\n"
        f"  bash {W}/video/duygu_kurulum.sh\n"
        f"  bash {W}/video/ses_kurulum.sh  (VoxCPM2 için)"
    )


# ---------------------------------------------------------------------------
# Orpheus etiket enjeksiyonu
# ---------------------------------------------------------------------------
def _orpheus_metin(metin: str, etiketler: list) -> str:
    """Orpheus paralinguistik etiketlerini metne yerleştirir.
    İlk etiket başa, sonrakiler cümle ortalarna serpiştirilir."""
    if not etiketler:
        return metin
    cumleler = re.split(r'(?<=[.!?…,;])\s+', metin)
    if len(etiketler) == 1 and len(cumleler) > 1:
        # Tek etiket: ilk cümlenin sonrasına
        cumleler.insert(1, etiketler[0])
    else:
        for i, et in enumerate(etiketler):
            pos = min(i * max(1, len(cumleler) // len(etiketler)), len(cumleler))
            cumleler.insert(pos, et)
    return " ".join(cumleler)


# ---------------------------------------------------------------------------
# Orpheus üretici
# ---------------------------------------------------------------------------
def _orpheus_uret(metin: str, duygu: str, ref: str | None, cikti: str, a):
    ayar = DUYGULAR.get(duygu, DUYGULAR["normal"])
    metin_etiketli = _orpheus_metin(metin, ayar["orpheus_etiketler"])

    # Orpheus, transformers üzerinden çalışır; betik olarak çağrılır
    # Her çağrıda yeniden yazılır: pod'da kalmış eski (hatalı çözücülü) runner kullanılmasın
    betik = _orpheus_runner_olustur()

    py = ORPHEUS_PY if os.path.isfile(ORPHEUS_PY) else sys.executable
    komut = [py, betik, "--text", metin_etiketli, "--out", cikti]
    if ref and os.path.isfile(ref):
        komut += ["--ref", ref]
    print(f"[orpheus] duygu={duygu}  metin={metin_etiketli[:70]}…")
    r = subprocess.run(komut, env={**os.environ, "HF_HOME": f"{W}/hf"})
    if r.returncode != 0:
        raise RuntimeError(f"Orpheus başarısız (kod {r.returncode})")


SNAC_OFS = 128266   # Orpheus ses tokenlerinin başladığı yer
SNAC_K = 4096       # codebook boyutu


def snac_katmanlari(tokenlar):
    """Orpheus çıktı tokenlerini SNAC 24 kHz'in 3 katmanına ayırır.

    Orpheus her kareyi 7 tokenle yazar; j. konumdaki token
    SNAC_OFS + j*4096 + kod değerini taşır. Konum→katman sırası:
    0→L1, 1→L2, 2→L3, 3→L3, 4→L2, 5→L3, 6→L3 (Canopy Orpheus düzeni).
    Konum token değerinden çıkarıldığı için arada bozuk/eksik token olursa
    yalnızca o kare atılır, sonraki kareler kaymaz."""
    l1, l2, l3 = [], [], []
    kare = []
    for t in tokenlar:
        v = int(t) - SNAC_OFS
        if not 0 <= v < 7 * SNAC_K:
            continue  # kontrol / metin tokeni
        konum, kod = divmod(v, SNAC_K)
        if konum == 0:
            kare = [kod]
        elif konum == len(kare):
            kare.append(kod)
        else:
            kare = []  # sıra bozuk: bu kareyi at
            continue
        if len(kare) == 7:
            l1.append(kare[0])
            l2 += [kare[1], kare[4]]
            l3 += [kare[2], kare[3], kare[5], kare[6]]
            kare = []
    return l1, l2, l3


def _orpheus_runner_olustur() -> str:
    """Orpheus çalıştırıcı betiği yoksa oluşturur."""
    yol = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_orpheus_runner.py")
    kod = '''#!/usr/bin/env python3
"""Orpheus Türkçe TTS çalıştırıcı (tts_duygu.py tarafından çağrılır)."""
import argparse, os, sys, numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tts_duygu import snac_katmanlari
MODEL_ID = os.environ.get("ORPHEUS_MODEL", "AbDhumal/orpheus-3b-turkish-tts-v2")
p = argparse.ArgumentParser()
p.add_argument("--text", required=True)
p.add_argument("--out", default="orpheus_cikti.wav")
p.add_argument("--ref", default=None)
a = p.parse_args()
from transformers import AutoModelForCausalLM, AutoTokenizer
import torch
hf_home = os.environ.get("HF_HOME", "/workspace/hf")
TOK_SOH=128259; TOK_EOT=128265; TOK_EOH=128260
TOK_SOA=128261; TOK_SOS=128257; TOK_EOA=128262
print(f"[orpheus] model yükleniyor: {MODEL_ID}")
tok = AutoTokenizer.from_pretrained(MODEL_ID, cache_dir=hf_home)
use_cuda = torch.cuda.is_available()
model = None
if use_cuda:
    free_gb = torch.cuda.mem_get_info()[0] / 1024**3
    print(f"[orpheus] serbest VRAM: {free_gb:.1f} GB")
    if free_gb >= 5.5:
        try:
            model = AutoModelForCausalLM.from_pretrained(
                MODEL_ID, dtype=torch.float16, cache_dir=hf_home).to("cuda")
        except torch.cuda.OutOfMemoryError:
            model = None
    else:
        print(f"[orpheus] VRAM yetersiz ({free_gb:.1f} GB), CPU moduna geçiliyor")
if model is None:
    print("[orpheus] CPU float32 modu")
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, dtype=torch.float32, cache_dir=hf_home, device_map="cpu")
device = next(model.parameters()).device
try:
    from snac import SNAC
    snac_device = "cuda" if use_cuda else "cpu"
    snac = SNAC.from_pretrained("hubertsiuzdak/snac_24khz").to(snac_device)
    has_snac = True
except ImportError:
    has_snac = False
text_ids = tok.encode(a.text, add_special_tokens=False) + [TOK_EOT]
prompt_ids = [TOK_SOH] + text_ids + [TOK_EOH, TOK_SOA, TOK_SOS]
input_tensor = torch.tensor([prompt_ids], dtype=torch.long).to(device)
min_new = max(80, len(a.text) * 7)
print(f"[orpheus] üretiliyor device={device} min_new={min_new}...")
with torch.inference_mode():
    cikti = model.generate(
        input_tensor,
        max_new_tokens=2000,
        min_new_tokens=min_new,
        do_sample=True,
        temperature=0.3,
        top_p=0.9,
        repetition_penalty=1.15,
        eos_token_id=TOK_EOA,
    )
token_listesi = cikti[0][len(prompt_ids):].tolist()
print(f"[orpheus] {len(token_listesi)} token üretildi")
if has_snac:
    t1, t2, t3 = snac_katmanlari(token_listesi)
    n = min(len(t1), len(t2) // 2, len(t3) // 4)
    print(f"[orpheus] SNAC t1={len(t1)} t2={len(t2)} t3={len(t3)} n={n}")
    if n > 0:
        snac_dev = next(snac.parameters()).device
        with torch.inference_mode():
            wav = snac.decode(
                [torch.tensor(t1[:n]).unsqueeze(0).to(snac_dev),
                 torch.tensor(t2[:n*2]).unsqueeze(0).to(snac_dev),
                 torch.tensor(t3[:n*4]).unsqueeze(0).to(snac_dev)]
            ).squeeze().cpu().numpy()
        sf.write(a.out, wav, 24000)
        print(f"[✓] Orpheus ses: {a.out}")
    else:
        print(f"[!] Orpheus: ses tokeni üretilemedi (t1={len(t1)},t2={len(t2)},t3={len(t3)})", file=sys.stderr)
        sys.exit(1)
else:
    print("[!] SNAC kurulu değil; pip install snac", file=sys.stderr); sys.exit(1)
'''
    # Atomik yaz: eşzamanlı başka bir istek yarım yazılmış runner'ı okumasın
    gecici = f"{yol}.tmp.{os.getpid()}.{threading.get_ident()}"
    with open(gecici, "w", encoding="utf-8") as f:
        f.write(kod)
    os.replace(gecici, yol)
    return yol


# ---------------------------------------------------------------------------
# VoxCPM2 üretici (mevcut tts.py üzerinden)
# ---------------------------------------------------------------------------
def _voxcpm_uret(metin: str, duygu: str, ref: str | None, cikti: str, a):
    ayar = DUYGULAR.get(duygu, DUYGULAR["normal"])
    stil = ayar["voxcpm_stil"]
    tts_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts.py")
    py = VOXCPM_PY if os.path.isfile(VOXCPM_PY) else sys.executable
    komut = [py, tts_py, "--text", metin, "--out", cikti, "--motor", "voxcpm2"]
    if stil:
        komut += ["--stil", stil]
    if ref and os.path.isfile(ref):
        komut += ["--ref", ref]
    print(f"[voxcpm2] duygu={duygu}  stil={stil!r}  metin={metin[:70]}…")
    r = subprocess.run(komut, env={**os.environ, "HF_HOME": f"{W}/hf"})
    if r.returncode != 0:
        raise RuntimeError(f"VoxCPM2 başarısız (kod {r.returncode})")


# ---------------------------------------------------------------------------
# Chatterbox üretici
# ---------------------------------------------------------------------------
def _chatterbox_uret(metin: str, duygu: str, ref: str | None, cikti: str, a):
    ayar = DUYGULAR.get(duygu, DUYGULAR["normal"])
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    m = ChatterboxMultilingualTTS.from_pretrained(device="cuda" if torch.cuda.is_available() else "cpu")
    print(f"[chatterbox] duygu={duygu}  exag={ayar['chatterbox_exaggeration']}  cfg={ayar['chatterbox_cfg']}")
    wav = m.generate(
        metin,
        language_id=getattr(a, "lang", "tr"),
        audio_prompt_path=ref,
        exaggeration=ayar["chatterbox_exaggeration"],
        cfg_weight=ayar["chatterbox_cfg"],
    )
    os.makedirs(os.path.dirname(cikti) or ".", exist_ok=True)
    import torchaudio as ta
    ta.save(cikti, wav, m.sr)


# ---------------------------------------------------------------------------
# Ana üretim fonksiyonu
# ---------------------------------------------------------------------------
_URET_FN = {
    "orpheus": _orpheus_uret,
    "voxcpm2": _voxcpm_uret,
    "chatterbox": _chatterbox_uret,
}


def duyguyu_uret(metin: str, duygu: str = "normal", ref: str | None = None,
                 cikti: str = "cikti.wav", motor: str = "oto", a=None) -> str:
    """Verilen metni istenen duyguyla seslendirir. Üretilen dosya yolunu döner."""
    if duygu not in DUYGULAR:
        raise ValueError(f"Bilinmeyen duygu: {duygu!r}. Seçenekler: {', '.join(DUYGULAR)}")

    secilen_motor = motor if motor != "oto" else motor_sec(duygu)
    if secilen_motor not in _URET_FN:
        raise ValueError(f"Bilinmeyen motor: {secilen_motor!r}")
    if not _motor_var(secilen_motor):
        raise RuntimeError(
            f"Motor '{secilen_motor}' kurulu değil.\n"
            f"Kurmak için: bash {W}/video/duygu_kurulum.sh"
        )

    gecici = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    t0 = time.time()

    class _A:
        lang = "tr"
    _a = a or _A()

    _URET_FN[secilen_motor](metin, duygu, ref, gecici, _a)

    # Post-processing efektleri
    ayar = DUYGULAR[duygu]
    sonuc = gecici
    if ayar["post_fx"]:
        sonuc = efekt_uygula(gecici, ayar["post_fx"])

    os.makedirs(os.path.dirname(cikti) or ".", exist_ok=True)
    shutil.move(sonuc, cikti)
    if sonuc != gecici:
        try:
            os.unlink(gecici)
        except FileNotFoundError:
            pass
    print(f"[✓] Duygu={duygu!r}  motor={secilen_motor}  ({time.time()-t0:.0f} sn)  →  {cikti}")
    return cikti


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main():
    p = argparse.ArgumentParser(
        description="Türkçe TTS Duygu Katmanı",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Duygular: " + ", ".join(DUYGULAR),
    )
    p.add_argument("--text", help="Seslendirilecek metin")
    p.add_argument("--duygu", choices=list(DUYGULAR), default="normal",
                   help="Duygu türü (varsayılan: normal)")
    p.add_argument("--motor", choices=["oto", "orpheus", "voxcpm2", "chatterbox"],
                   default="oto", help="Motor seçimi (varsayılan: oto)")
    p.add_argument("--ref", default=None,
                   help="Referans ses dosyası — klon benzerliği için (wav/mp3/m4a)")
    p.add_argument("--out", default="outputs/duygu_ses.wav",
                   help="Çıktı dosyası veya --test modunda klasör")
    p.add_argument("--lang", default="tr", help="Dil kodu (Chatterbox için)")
    p.add_argument("--test", action="store_true",
                   help="Tüm duygular için test sesleri üretir (--out klasör olmalı)")
    p.add_argument("--karsilastir", action="store_true",
                   help="--text ve --duygu için tüm motorlarla üretim yapar")
    p.add_argument("--liste", action="store_true",
                   help="Desteklenen duygular ve motor tercihleri")
    a = p.parse_args()

    if a.liste:
        print(f"{'DUYGU':<14} {'TERCİH':<12} {'POST FX'}")
        print("-" * 42)
        for d, ayar in DUYGULAR.items():
            fx = "+".join(ayar["post_fx"]) if ayar["post_fx"] else "-"
            print(f"{d:<14} {ayar['tercih']:<12} {fx}")
        return

    if a.test:
        klasor = a.out if a.out else "/tmp/duygu_test"
        os.makedirs(klasor, exist_ok=True)
        basarili, basarisiz = [], []
        for duygu, cumle in TEST_CUMLELER.items():
            cikti = os.path.join(klasor, f"test_{duygu}.wav")
            try:
                duyguyu_uret(cumle, duygu, a.ref, cikti, a.motor, a)
                basarili.append(duygu)
            except Exception as e:
                print(f"[!] {duygu}: {e}", file=sys.stderr)
                basarisiz.append(duygu)
        print(f"\n[Özet] ✓ {len(basarili)} duygu  ✗ {len(basarisiz)} duygu")
        if basarisiz:
            print(f"[!] Başarısız: {', '.join(basarisiz)}")
            print(f"[i] bash {W}/video/duygu_kurulum.sh ile gerekli motorları kurun")
        return

    if a.karsilastir:
        if not a.text:
            p.error("--karsilastir için --text gerekli")
        kok, uz = os.path.splitext(a.out)
        for motor in ["orpheus", "voxcpm2", "chatterbox"]:
            if not _motor_var(motor):
                print(f"[atlandi] {motor}: kurulu değil")
                continue
            cikti = f"{kok}_{motor}{uz or '.wav'}"
            try:
                duyguyu_uret(a.text, a.duygu, a.ref, cikti, motor, a)
            except Exception as e:
                print(f"[!] {motor}: {e}", file=sys.stderr)
        return

    if not a.text:
        p.error("--text veya --test gerekli")

    duyguyu_uret(a.text, a.duygu, a.ref, a.out, a.motor, a)


if __name__ == "__main__":
    main()
