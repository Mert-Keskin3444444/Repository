#!/usr/bin/env python3
"""Prompttaki ses tarifinden efektleri üretir (AudioLDM2) ve videonun sesine zamanlı karıştırır.

Kullanım:
  python sfx_miks.py --video in.mp4 --olaylar '[{"sfx":"wind","mod":"ortam","hafif":true}]' --out out.mp4

Olay biçimi (mert_engine.prompt.parser.sfx_olaylari):
  sfx     : kanonik efekt adı (thunder, wind, rain ...)
  mod     : "ortam" -> video boyunca arka plan; "an" -> tek seferlik ses
  hafif   : kısık/uzak tarif edildiyse daha düşük seviye
  pencere : [bas, son] sn, "an" olayının görsel karşılığının geçtiği sahne. Ses, bu aralıktaki
            en güçlü parlama karesine (ör. şimşeğin indiği an) hizalanır.

Motor: MMAudio (videodan ses, kurulu ise) varsayılan; görüntüyü kare kare görerek ortam sesini
ve olayları (şimşek, adım, kapı) kendi anında üretir. MMAudio yoksa ya da hata verirse AudioLDM2
ile olay olay üretim + parlama karesine hizalama (eski yol).

Motor katmanı modülerdir (MOTORLAR kaydı, her motorun lisansıyla):
  MERT_SFX_MOTOR : sıralı virgüllü liste, ilk çalışan kullanılır (varsayılan "mmaudio,audioldm2").
                   Ör. "audioldm2" yalnızca eski yolu zorlar; "yok" efekti tamamen kapatır.
  MERT_SFX_TICARI: 1 ise ticari kullanıma uygun olmayan motorlar (MMAudio, AudioLDM2: CC-BY-NC)
                   atlanır; MERT_SFX_MOTOR verilmemişse sıra "stable_audio,kutuphane" olur.
                   Stable Audio Open (Stability AI Community License) ve CC0 kütüphane + CLAP
                   seçimi ticari motorlardır. Lisans koşulları: docs/ticari_ses_lisanslari.md.
                   Uygun motor kalmazsa betik net bir mesajla çıkar, sunucu videoyu efektsiz teslim eder.
  Metinden ses motorları (audioldm2, stable_audio, kutuphane) sırayla denenir: biri yüklenemez ya
  da sonuç vermezse sıradaki kullanılır ve kırmızı uyarı işe yazılır.

Seviyeler (dinamik miks / ducking): arka plan konuşma yokken anlatıcının ~6 dB (hafifse ~12 dB)
altında; anlatıcı konuşurken 18 dB daha kısılır (30 ms atak, 150 ms tutma, 400 ms bırakma), konuşma
bitince eski seviyesine döner. Ortam yatağı videonun tamamına döşenir: 50 ms'de girer (baştaki tık
olmasın, sessiz giriş olmasın), son 0.5 sn'de söner. Tek seferlik olaylar ("an") kısılmaz. Son karışım doğrusal kazançla
-16 LUFS'a (tepe <= -1.5 dBTP) getirilir (QC: -23..-9 LUFS). Çıktı 48 kHz AAC 192k; görüntü yeniden
kodlanmaz.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time

import numpy as np

SR = 48000
MODEL = os.environ.get("MERT_SFX_MODEL", "cvssp/audioldm2")
# MMAudio torch>=2.5.1 istiyor (sunucu venv'i 2.4.1): ayrı venv'de, alt süreçle çalışır.
MMAUDIO_PY = os.environ.get("MERT_MMAUDIO_PY", "/workspace/envs/mmaudio/bin/python")
MMAUDIO_BETIK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mmaudio_v2a.py")
# Konuşma halüsinasyonu engeli (FAZ D Madde 1): MMAudio görüntüde insan görünce anlamsız konuşma/mırıltı
# üretebiliyor; konuşma yalnız TTS'ten gelir.
MMAUDIO_NEGATIF = ("speech, talking, voice, human voice, narration, singing, vocals, dialogue, whispering, "
                   "gibberish, chatter, radio, crowd talking, music, low quality, distorted")
# MMAudio kareleri zaten 384 px / 8 fps (CLIP) ve 224 px / 25 fps (senkron) okur: 4K60 vermek yalnız
# çözme süresi ve RAM harcar. Kaynak bu yüksekliği aşıyorsa 720p/25 fps vekil kopya verilir (Madde 4).
MMAUDIO_KAYNAK_YUKSEKLIK = 720
MMAUDIO_KAYNAK_FPS = 25
# Kapalı mekân (olay "mekan": "ic", parser.mekan_bul): dış ortam sesi yasak (ab17: stüdyoda dans
# eden kadına kuş ve çimen sesi). Prompt açıkça istediyse (ör. pencereden yağmur) yasaktan çıkar.
IC_MEKAN_NEGATIF = ("birds", "bird chirping", "insects", "crickets", "outdoor ambience", "nature sounds",
                    "wind", "rain", "grass rustling", "leaves rustling", "water", "waves", "traffic",
                    "distant city", "animals")

# Ses motoru kaydı. Lisans ağırlıklar içindir (kod lisansı ayrı); ticari=False olanlar
# MERT_SFX_TICARI=1 iken kullanılmaz.
MOTORLAR = {
    "mmaudio": {"tur": "videodan ses", "lisans": "CC-BY-NC-4.0", "ticari": False},
    "audioldm2": {"tur": "metinden ses", "lisans": "CC-BY-NC-SA-4.0", "ticari": False},
    "stable_audio": {"tur": "metinden ses", "ticari": True,
                     "lisans": "Stability AI Community License (yıllık gelir < 1M $)"},
    "kutuphane": {"tur": "hazır kayıt + CLAP seçimi", "ticari": True,
                  "lisans": "CC0 / kendi kaydımız (CLAP: Apache-2.0)"},
}
METIN_MOTORLARI = ("audioldm2", "stable_audio", "kutuphane")
VARSAYILAN_MOTOR = "mmaudio,audioldm2"
VARSAYILAN_TICARI_MOTOR = "stable_audio,kutuphane"
SA_MODEL = os.environ.get("MERT_SFX_SA_MODEL", "stabilityai/stable-audio-open-1.0")
SA_ADIM = int(os.environ.get("MERT_SFX_SA_ADIM", "200"))
KUTUPHANE = os.environ.get("MERT_SFX_KUTUPHANE", "/workspace/sfx_kutuphane")
KUTUPHANE_LISANSLAR = {"cc0", "cc0-1.0", "kendi"}


def motor_sirasi():
    """MERT_SFX_MOTOR'dan denenecek motorlar (sırayla); bilinmeyenler ve ticari modda ticari
    olmayanlar uyarıyla atlanır. "yok"/"none"/"" -> boş liste (efekt kapalı)."""
    ticari = os.environ.get("MERT_SFX_TICARI", "").strip().lower() in ("1", "true", "evet", "yes")
    ham = os.environ.get("MERT_SFX_MOTOR", VARSAYILAN_TICARI_MOTOR if ticari else VARSAYILAN_MOTOR)
    sira = []
    for ad in (a.strip().lower() for a in ham.split(",")):
        if not ad or ad in ("yok", "none") or ad in sira:
            continue
        if ad not in MOTORLAR:
            print(f"[sfx] bilinmeyen ses motoru '{ad}' atlandı (bilinenler: {', '.join(MOTORLAR)})")
        elif ticari and not MOTORLAR[ad]["ticari"]:
            print(f"[sfx] {ad} ticari modda atlandı (ağırlık lisansı {MOTORLAR[ad]['lisans']})")
        else:
            sira.append(ad)
    return sira

# Ducking: arka plan konuşma altında bu kadar kısılır; konuşmasız taban seviyeleri (anlatıcı RMS'ine göre)
DUCK_DB = -18.0   # FAZ C (12 Ara): -10 dB'de ortam konuşmanın altında hâlâ belirgindi
YATAK_GIRIS_SN = 0.05   # ortam yatağının girişi: tık olmasın, ama ilk yarım saniye sessiz kalmasın
YATAK_SOLMA_SN = 0.5    # ortam yatağı videonun son 0.5 sn'sinde söner
# Konuşma bitince ortam en çok anlatıcının 12 dB altında (FAZ D Madde 1; eskiden -6 dB konuşmayla yarışıyordu)
TABAN_DB = {False: -12.0, True: -18.0}   # hafif değil / hafif

# Kanonik ad -> AudioLDM2 tarifi (mert_engine.audio.sfx.SFX_CATALOG varsa o kullanılır)
_TARIF = {
    "thunder": "low rolling thunder rumbling far away in a storm",
    "wind": "wind blowing steadily over an open field",
    "rain": "rain falling steadily",
    "storm": "thunderstorm with strong wind",
    "snow_wind": "cold wind blowing over a snowy landscape, soft crunch of snow",
    "ocean_waves": "ocean waves washing onto a sandy shore",
    "forest_ambience": "calm forest ambience with rustling leaves",
}
_AN_TARIF = {
    "thunder": "a single loud thunder clap, sharp crack of a nearby lightning strike followed by a short rumble",
    "explosion": "a single loud explosion boom",
    "glass_break": "glass shattering once",
    "door_knock": "three knocks on a wooden door",
    "gunshot": "a single gunshot",
}


def tarif(sfx, mod, hafif, baglam=""):
    t = _AN_TARIF.get(sfx) if mod == "an" else None
    if t is None and mod != "an" and sfx in _ADIM:
        t = etiket_tarifi(sfx, baglam or sfx)       # adım sesi: zemin ipucuyla betimlenir
    if t is None:
        t = _TARIF.get(sfx)
    if t is None:
        t = sfx_katalogu().get(sfx, (None,))[0]
        t = t or saf_ortam_metni(sfx.replace("_", " ")) or "ambient background"
    if hafif and mod != "an":
        t = f"soft distant {t}, quiet background ambience"
    return f"{t}, high quality, realistic field recording"


def ffprobe_sure(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", yol],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def video_sesi(yol, sure):
    """Videodaki mevcut ses (anlatıcı) 48 kHz mono; ses akışı yoksa sessizlik."""
    n = int(round(sure * SR))
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                       capture_output=True)
    x = np.frombuffer(r.stdout, dtype=np.float32).copy() if r.returncode == 0 else np.zeros(0, np.float32)
    out = np.zeros(n, np.float32)
    out[:min(n, len(x))] = x[:n]
    return out


def parlama_ani(yol, bas, son, sure, kesim=False):
    """[bas, son] aralığında görsel olayın (şimşek, patlama) başladığı an (sn); bulunamazsa None.

    1) Ani parlama: ortalama/tepe parlaklıkta kare-kare büyük sıçrama.
    2) Yavaş beliren parlak iz: Wan şimşeği çoğunlukla bir anda çakmaz, birkaç karede belirir.
       Alt yarıdaki neredeyse beyaz piksel sayısının pencere başına göre kalıcı artışı aranır.
    kesim=True: pencere başı klip geçişi; geçişin kendi parlaklık sıçraması sayılmaz.
    """
    bas, son = max(0.0, bas), min(sure, son)
    if kesim:
        bas = min(son, bas + 0.2)
    if son - bas < 0.2:
        return None
    w, h = 160, 90
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{bas:.3f}", "-t", f"{son - bas:.3f}", "-i", yol,
                        "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True)
    kare = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(kare) // (w * h)
    if n < 8:
        return None
    luma = kare[:n * w * h].reshape(n, h, w).astype(np.float32)
    adim = (son - bas) / n
    duz = luma.reshape(n, -1)
    ort = duz.mean(1)
    tepe = np.percentile(duz, 99, axis=1)   # küçük ama parlak şimşek kanalı ortalamada kaybolmasın
    skor = np.maximum(np.diff(ort), 0) + 0.5 * np.maximum(np.diff(tepe), 0)
    i = int(np.argmax(skor))
    if skor[i] >= 4.0:
        return bas + (i + 1) * adim
    beyaz = (luma[:, h // 2:, :] >= 245).sum(axis=(1, 2)).astype(np.float32)
    taban = float(np.median(beyaz[:6]))
    esik = taban + max(5.0, 0.25 * taban)
    ust = beyaz > esik
    for j in range(6, n - 2):
        if ust[j] and ust[j + 1] and ust[j + 2]:
            return bas + j * adim
    return ince_parlak_iz(yol, bas, son)


def ince_parlak_iz(yol, bas, son, w=320, h=180):
    """3) Yavaş beliren ince şimşek kanalı: 60 fps'e ara karelenmiş Wan şimşeği ~1 sn'de belirir
    ve küçültülmüş karede neredeyse beyaza ulaşmaz (şimşek testi 5: yöntem 1 ve 2 None, efekt
    pencere başına düştü, gök gürültüsü şimşekten ~0,5 sn önce geldi). Alt yarıda yatay
    komşularından belirgin parlak (ince, dikey) piksel sayısı izlenir; geniş ufuk ışığı sayılmaz.
    Sayı, tabandan tepeye yükselişin %30'unu geçtiği ilk an şimşeğin göründüğü an sayılır."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{bas:.3f}", "-t", f"{son - bas:.3f}", "-i", yol,
                        "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo", "-"], capture_output=True)
    kare = np.frombuffer(r.stdout, dtype=np.uint8)
    n = len(kare) // (w * h)
    if n < 8:
        return None
    alt = kare[:n * w * h].reshape(n, h, w)[:, h // 2:, :].astype(np.float32)
    k = 8  # 17 piksellik yatay komşuluk ortalaması
    dolgu = np.pad(alt, ((0, 0), (0, 0), (k, k)), mode="edge")
    birikim = np.cumsum(dolgu, axis=2)
    birikim = np.concatenate([np.zeros_like(birikim[:, :, :1]), birikim], axis=2)
    komsu = (birikim[:, :, 2 * k + 1:] - birikim[:, :, :-(2 * k + 1)]) / (2 * k + 1)
    sayi = ((alt - komsu) > 35).sum(axis=(1, 2)).astype(np.float32)
    sayi = np.convolve(sayi, np.ones(5) / 5, mode="same")
    tepe_i = int(np.argmax(sayi))
    taban_i = int(np.argmin(sayi[:tepe_i + 1]))
    taban, tepe = float(sayi[taban_i]), float(sayi[tepe_i])
    if tepe < max(2.0 * taban, taban + 60.0):
        return None
    esik = taban + 0.3 * (tepe - taban)
    for j in range(taban_i, tepe_i + 1):
        if sayi[j] >= esik:
            return bas + j * (son - bas) / n
    return None


def rms(x):
    return float(np.sqrt(np.mean(np.square(x)) + 1e-12))


_KATALOG_UYARILDI = []


def sfx_katalogu():
    """mert_engine ses kataloğu; yüklenemezse boş sözlük ve TEK SEFERLİK uyarı (eskiden her çağrıda
    sessizce etiket adına düşülüyordu, kimse kataloğun yüklenmediğini bilmiyordu)."""
    try:
        from mert_engine.audio.sfx import SFX_CATALOG
        return SFX_CATALOG
    except Exception as exc:
        if not _KATALOG_UYARILDI:
            _KATALOG_UYARILDI.append(True)
            uyar(f"ses kataloğu yüklenemedi ({type(exc).__name__}: {str(exc)[:120]}); etiket adları ham "
                 f"kullanılacak, tarif ve CLAP hedefleri zayıflayacak")
        return {}


# Başarısız (neredeyse sessiz) bir üretimi tam seviyeye yükseltmeyi önleyen sağlık eşikleri.
# Faz F ölçümü (10 sn, 2 sahne): sağlıklı sahnede 250 Hz üstü enerji payı %37-58 ve tayf tavanı
# 16,6 kHz; bozuk sahnede %0,13-0,63, tayf ağırlık merkezi 48-69 Hz. İki küme arasında üç kat
# büyüklük var; sınır ikisinin arasına, %5'e çizildi. Kazanç tavanı mutlak bir emniyet sınırıdır:
# sağlıklı üretimde bağlamaz (tipik kazanç 1-10), yalnız sessizliği yükseltmeye çalışan yolu keser.
SES_TABAN_RMS = float(os.environ.get("MERT_SFX_TABAN_RMS", "1e-4"))
SES_UST_BANT_ESIK = float(os.environ.get("MERT_SFX_UST_BANT", "0.05"))
NORMALIZE_TAVANI = float(os.environ.get("MERT_SFX_KAZANC_TAVANI", "20.0"))
UST_BANT_KESIM = 250.0


def ust_bant_payi(x, kesim=UST_BANT_KESIM):
    """Toplam enerjinin kesim (Hz) üstünde kalan oranı: uğultudan ibaret yatağı ayırt eder."""
    x = np.asarray(x, dtype=np.float64)
    if len(x) < 64:
        return 0.0
    P = np.abs(np.fft.rfft(x - x.mean())) ** 2
    toplam = float(P.sum())
    if toplam <= 0.0:
        return 0.0
    f = np.fft.rfftfreq(len(x), 1.0 / SR)
    return float(P[f >= kesim].sum() / toplam)


def ses_sagligi(x):
    """(saglikli, rms, ust_bant_payi). Sessiz ya da yalnız DC/infrases taşıyan üretim sağlıksızdır:
    normalize edilirse gürültü tabanı tam seviyeye çıkar (Faz F sahne 2: %99,4 enerji 150 Hz altında)."""
    r = rms(x)
    pay = ust_bant_payi(x)
    return bool(r >= SES_TABAN_RMS and pay >= SES_UST_BANT_ESIK), r, pay


def olcekle(x, hedef):
    """RMS'i hedefe çeker, kazanca NORMALIZE_TAVANI sınırını koyarak: hiçbir yol sessizliği
    yükseltemez (yedek metin motoru yolu da dahil)."""
    r = rms(x)
    kazanc = min(hedef / r, NORMALIZE_TAVANI) if r > 0 else 0.0
    if r > 0 and hedef / r > NORMALIZE_TAVANI:
        uyar(f"kazanç tavana takıldı: rms={r:.5f} -> hedef {hedef:.4f} için x{hedef / r:.1f} gerekirdi, "
             f"x{NORMALIZE_TAVANI:g} uygulandı; bu ses hedef seviyenin altında kalıyor")
    return np.asarray(x, dtype=np.float32) * np.float32(kazanc)


def ses_sagligi_uyarisi(ad, x):
    """Sağlıksız üretimi sessizce yutma: günlüğe ve işin uyarısına yaz, True dön."""
    saglikli, r, pay = ses_sagligi(x)
    if saglikli:
        return False
    uyar(f"{ad} sesi üretilemedi (sessiz ya da yalnız uğultu): rms={r:.6f} (taban {SES_TABAN_RMS:g}), "
         f"{UST_BANT_KESIM:.0f} Hz üstü enerji %{pay * 100:.2f} (eşik %{SES_UST_BANT_ESIK * 100:g}); "
         f"yatak yükseltilmiyor, yedek metin motoruna düşülüyor")
    return True


# Efekt türüne göre bant: AudioLDM2 (16 kHz) çıktısının üst bandı doğal rüzgar/gök gürültüsü değil,
# tıslama ("cızırtı") olarak duyuluyordu (test 1: konuşma sonrası boşlukta 4-12 kHz baskın).
_BANT = {"wind": (60, 3500), "wind_light": (60, 3500), "wind_storm": (50, 4000),
         "thunder": (30, 2500), "storm": (30, 3500), "earthquake_rumble": (20, 1000)}
_AN_BANT = {"thunder": (25, 7000)}


def yeniden_ornekle(x, sr_in, bant=None):
    """sr_in -> 48 kHz, ffmpeg'in kaliteli yeniden örnekleyicisiyle (doğrusal enterpolasyon
    üst bantta yansıma/tıslama üretiyordu); bant=(alt, üst) Hz verilirse süzülür."""
    if sr_in == SR and not bant:
        return x.astype(np.float32)
    filtre = [f"aresample={SR}:filter_size=64:cutoff=0.97"]
    if bant:
        filtre += [f"highpass=f={bant[0]}:poles=2", f"lowpass=f={bant[1]}:poles=2", f"lowpass=f={bant[1]}:poles=2"]
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr_in), "-ac", "1", "-i", "pipe:0",
                        "-af", ",".join(filtre), "-f", "f32le", "-ar", str(SR), "-ac", "1", "pipe:1"],
                       input=np.ascontiguousarray(x, dtype=np.float32).tobytes(), capture_output=True)
    if r.returncode != 0:
        t_out = np.arange(int(len(x) * SR / sr_in)) / SR
        return np.interp(t_out, np.arange(len(x)) / sr_in, x).astype(np.float32)
    return np.frombuffer(r.stdout, np.float32).copy()


def _dil_modeli_uret(self, inputs_embeds=None, max_new_tokens=8, **model_kwargs):
    """diffusers AudioLDM2.generate_language_model'in önbelleksiz eşdeğeri.

    transformers >= 4.5x'te GPT2Model artık GenerationMixin değil (_get_initial_cache_position
    yok) ve diffusers'ın yolu AttributeError veriyor. 8 adımlık üretimde önbellek gereksiz:
    her adımda tüm dizi yeniden işlenir, sonuç aynıdır.
    """
    import torch
    max_new_tokens = max_new_tokens or getattr(self.language_model.config, "max_new_tokens", None) or 8
    maske = model_kwargs.get("attention_mask")
    for _ in range(max_new_tokens):
        cikti = self.language_model(inputs_embeds=inputs_embeds, attention_mask=maske,
                                    output_hidden_states=True, return_dict=True)
        inputs_embeds = torch.cat([inputs_embeds, cikti.hidden_states[-1][:, -1:, :]], dim=1)
        if maske is not None:
            maske = torch.cat([maske, maske.new_ones((maske.shape[0], 1))], dim=1)
    return inputs_embeds[:, -max_new_tokens:, :]


class Uretici:
    def __init__(self):
        import torch
        from diffusers import AudioLDM2Pipeline
        self.torch = torch
        cihaz = "cuda" if torch.cuda.is_available() else "cpu"
        tip = torch.float16 if cihaz == "cuda" else torch.float32
        self.pipe = AudioLDM2Pipeline.from_pretrained(MODEL, torch_dtype=tip).to(cihaz)
        self.pipe.set_progress_bar_config(disable=True)
        if not hasattr(self.pipe.language_model, "_get_initial_cache_position"):
            self.pipe.generate_language_model = _dil_modeli_uret.__get__(self.pipe)
        self.cihaz = cihaz
        self.sr = 16000

    def uret(self, metin, saniye, tohum, bant=None):
        g = self.torch.Generator(self.cihaz).manual_seed(tohum)
        # AudioLDM2 en iyi ~10 sn'de; daha uzun ortam sesleri döngüyle uzatılır
        uzunluk = float(min(max(saniye, 2.5), 10.24))
        ses = self.pipe(metin, negative_prompt="low quality, distorted, music, speech, voice, talking",
                        num_inference_steps=100, audio_length_in_s=uzunluk, num_waveforms_per_prompt=1,
                        guidance_scale=3.5, generator=g).audios[0]
        return yeniden_ornekle(np.asarray(ses, dtype=np.float32), self.sr, bant)


class StableAudioUretici:
    """Stable Audio Open (diffusers StableAudioPipeline): 44.1 kHz stereo, en çok 47 sn. Ağırlıklar
    gated: HF hesabında lisans kabul edilmiş olmalı (HF_TOKEN)."""

    def __init__(self):
        import torch
        from diffusers import StableAudioPipeline
        self.torch = torch
        cihaz = "cuda" if torch.cuda.is_available() else "cpu"
        tip = torch.float16 if cihaz == "cuda" else torch.float32
        self.pipe = StableAudioPipeline.from_pretrained(SA_MODEL, torch_dtype=tip).to(cihaz)
        self.pipe.set_progress_bar_config(disable=True)
        self.cihaz = cihaz
        self.sr = int(getattr(self.pipe.vae, "sampling_rate", 44100))

    def uret(self, metin, saniye, tohum, bant=None):
        g = self.torch.Generator(self.cihaz).manual_seed(tohum)
        uzunluk = float(min(max(saniye, 2.0), 47.0))
        ses = self.pipe(metin, negative_prompt="low quality, distorted, music, speech, voice, talking",
                        num_inference_steps=SA_ADIM, audio_end_in_s=uzunluk, num_waveforms_per_prompt=1,
                        guidance_scale=7.0, generator=g).audios[0]
        x = ses.detach().float().cpu().numpy() if hasattr(ses, "detach") else np.asarray(ses, np.float32)
        if x.ndim == 2:                       # (kanal, örnek) -> mono
            x = x.mean(axis=0)
        return yeniden_ornekle(x.astype(np.float32), self.sr, bant)


def _ses_dosyasi_oku(yol, saniye=None):
    """Herhangi bir ses dosyasını 48 kHz mono float32 olarak okur (ffmpeg)."""
    cmd = ["ffmpeg", "-v", "error", "-i", yol]
    if saniye:
        cmd += ["-t", f"{saniye:.3f}"]
    r = subprocess.run(cmd + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"], capture_output=True)
    if r.returncode != 0:
        return None
    return np.frombuffer(r.stdout, np.float32).copy()


class KutuphaneUretici:
    """Hazır kayıt motoru: KUTUPHANE/kutuphane.json'daki yalnız CC0 / kendi kaydımız lisanslı
    kliplerden, tarife en uygun olanı CLAP ile (yoksa etiket kelime eşleşmesiyle) seçer.
    kutuphane.json: [{"dosya": "ruzgar.wav", "lisans": "CC0", "kaynak": "...", "etiket": "wind ..."}]"""

    def __init__(self, dizin=None, skorla=None):
        dizin = dizin or KUTUPHANE
        manifest = os.path.join(dizin, "kutuphane.json")
        if not os.path.exists(manifest):
            raise RuntimeError(f"kütüphane yok ({manifest})")
        with open(manifest, encoding="utf-8") as f:
            kayitlar = json.load(f)
        self.klipler = []
        for k in kayitlar:
            yol = os.path.join(dizin, str(k.get("dosya", "")))
            if str(k.get("lisans", "")).strip().lower() not in KUTUPHANE_LISANSLAR:
                print(f"[sfx] kütüphane: {k.get('dosya')} lisansı ({k.get('lisans')}) ticari değil, atlandı")
                continue
            if os.path.isfile(yol):
                self.klipler.append({"yol": yol, "etiket": str(k.get("etiket", "")).lower()})
        if not self.klipler:
            raise RuntimeError(f"kütüphanede kullanılabilir (CC0) klip yok ({dizin})")
        self.skorla = skorla if skorla is not None else self._clap()
        self._wav = None

    @staticmethod
    def _clap():
        try:
            import qc_kapisi
            import torch
            return qc_kapisi.clap_skorlayici(device="cuda" if torch.cuda.is_available() else "cpu")
        except Exception as exc:
            print(f"[sfx] kütüphane: CLAP yok ({str(exc)[:150]}); etiket eşleşmesiyle seçiliyor")
            return False

    def _clap_wavlari(self, d):
        import wave
        yollar = []
        for i, k in enumerate(self.klipler):
            x = _ses_dosyasi_oku(k["yol"], 10.0)
            x = np.zeros(SR, np.float32) if x is None or not len(x) else x
            yol = os.path.join(d, f"k{i:03d}.wav")
            with wave.open(yol, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(SR)
                w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
            yollar.append(yol)
        return yollar

    def sec(self, metin):
        if self.skorla:
            import tempfile
            try:
                with tempfile.TemporaryDirectory() as d:
                    skor = self.skorla(self._clap_wavlari(d), metin)
                return self.klipler[int(np.argmax(skor))], "CLAP"
            except Exception as exc:
                print(f"[sfx] kütüphane: CLAP hatası ({str(exc)[:150]}); etiket eşleşmesine geçiliyor")
        kelimeler = {w.strip(",.") for w in metin.lower().split() if len(w) > 2}
        skor = [len(kelimeler & set(k["etiket"].replace(",", " ").split())) for k in self.klipler]
        if max(skor) == 0:
            return None, "eşleşme yok"
        return self.klipler[int(np.argmax(skor))], "etiket"

    def uret(self, metin, saniye, tohum, bant=None):
        klip, yontem = self.sec(metin)
        if klip is None:
            return None
        x = _ses_dosyasi_oku(klip["yol"])
        if x is None or not len(x):
            return None
        print(f"[sfx] kütüphane ({yontem}): {os.path.basename(klip['yol'])} <- {metin}")
        return yeniden_ornekle(x, SR, bant) if bant else x


class KatalogUretici:
    """`kutuphane` motorunun yeni yolu: ses_kutuphanesi modülünü kullanır (önceden
    hesaplanmış CLAP gömmeleri, tohumlu top-k seçimi, ölçülmüş LUFS'a göre seviye,
    döngüleme). Modülün ürettiği KUT_* uyarıları `uyar()` ile işin uyarısına taşınır,
    böylece hiçbir eksik sessizce geçmez.

    Katalog (`katalog.json`) yoksa yüklenmez ve motor zinciri eski `kutuphane.json`
    yoluna (KutuphaneUretici) düşer."""

    kategori_alir = True      # MotorZinciri kanonik sfx adını bu motora geçirebilir

    def __init__(self, dizin=None):
        import ses_kutuphanesi
        self._sk = ses_kutuphanesi
        self._kut = ses_kutuphanesi.Kutuphane.yukle(dizin or KUTUPHANE)
        self._bildirilen = 0
        self._uyarilari_tasi()

    def _uyarilari_tasi(self):
        for u in self._kut.uyarilar[self._bildirilen:]:
            uyar(f"ses kütüphanesi: {u}")
        self._bildirilen = len(self._kut.uyarilar)

    def uret(self, metin, saniye, tohum, bant=None, kategori=None, tip=None):
        try:
            x = self._kut.uret(metin, saniye, tohum=tohum, kategori=kategori, tip=tip)
        finally:
            self._uyarilari_tasi()
        if x is None or bant is None:
            return x
        return yeniden_ornekle(x, self._sk.SR, bant)


def _kutuphane_motoru():
    """Yeni katalog varsa onu, yoksa eski kutuphane.json yolunu kullanır.

    KK'nin şartı: katalog hiç ÜRETİLMEMİŞSE (KUT_KATALOG_YOK) bu normaldir, yalnız
    günlüğe yazılır. Ama katalog ÜRETİLMİŞ de BOZUKSA (gömme uyumsuz, CLAP patlamış,
    tamamı elenmiş...) eski yola sessizce düşmek, argmax tekrarını ve eşiksizliği
    geri getirir ve kimse bilmez — tam bu modülün kapatmaya çalıştığı sessiz hata.
    O yüzden KOD_KATALOG_YOK dışındaki her sebepte iş uyarısına da yazılır."""
    try:
        return KatalogUretici()
    except Exception as exc:
        import ses_kutuphanesi
        kod = getattr(exc, "kod", None)
        mesaj = f"[sfx] yeni ses kütüphanesi kataloğu kullanılamadı ({str(exc)[:200]}); eski kutuphane.json yolu deneniyor"
        if kod == ses_kutuphanesi.KOD_KATALOG_YOK:
            print(mesaj)                 # henüz üretilmemiş katalog: normal durum
        else:
            uyar(mesaj)                  # üretilmiş ama BOZUK katalog: sessizce geçme
        return KutuphaneUretici()


_URETICI_SINIFLARI = {"audioldm2": lambda: Uretici(), "stable_audio": lambda: StableAudioUretici(),
                      "kutuphane": _kutuphane_motoru}


class MotorZinciri:
    """Metinden ses motorlarını sırayla dener: yüklenemeyen ya da sonuç vermeyen motordan sonrakine
    geçer (kırmızı uyarıyla). Motorlar ilk ihtiyaçta yüklenir."""

    kategori_alir = True      # kanonik sfx adını kabul eder, destekleyen motora iletir

    def __init__(self, adlar, siniflar=None):
        self.adlar = list(adlar)
        self.siniflar = siniflar or _URETICI_SINIFLARI
        self.yuklu = {}
        self.kullanilan = []

    def _motor(self, ad):
        if ad not in self.yuklu:
            try:
                self.yuklu[ad] = self.siniflar[ad]()
            except Exception as exc:
                uyar(f"ses motoru {ad} yüklenemedi ({str(exc)[:200]}); sıradaki motor deneniyor")
                self.yuklu[ad] = None
        return self.yuklu[ad]

    def uret(self, metin, saniye, tohum, bant=None, kategori=None, tip=None):
        """`kategori` parser'ın kanonik sfx adıdır. Yalnız onu kullanabilen motora
        (kategori_alir=True) geçirilir; diğer motorların imzası değişmez."""
        for ad in self.adlar:
            m = self._motor(ad)
            if m is None:
                continue
            try:
                x = (m.uret(metin, saniye, tohum, bant, kategori=kategori, tip=tip)
                     if getattr(m, "kategori_alir", False) else m.uret(metin, saniye, tohum, bant))
            except Exception as exc:
                uyar(f"ses motoru {ad} üretemedi ({str(exc)[:200]}); sıradaki motor deneniyor")
                x = None
            if x is not None and len(x) and np.isfinite(x).all():
                if ad not in self.kullanilan:
                    self.kullanilan.append(ad)
                return x
        raise SystemExit(f"[x] hiçbir ses motoru efekt üretemedi ({', '.join(self.adlar)}): {metin}")


def _uret(uretici, metin, saniye, tohum, bant, kategori, tip):
    """Kanonik kategoriyi yalnız kabul eden üreticiye geçirir. `karistir` dışarıdan
    enjekte edilen üreticileri de alıyor (testler, eski çağrılar); onların imzası
    (metin, saniye, tohum, bant) olduğu gibi kalır."""
    if getattr(uretici, "kategori_alir", False):
        return uretici.uret(metin, saniye, tohum, bant, kategori=kategori, tip=tip)
    return uretici.uret(metin, saniye, tohum, bant)


def dongu(x, n, capraz=SR // 2):
    """x'i ([n] ya da stereo [n, 2]) çapraz geçişli döngüyle n örneğe uzatır."""
    if len(x) >= n:
        return x[:n]
    capraz = min(capraz, len(x) // 4)
    out = x.copy()
    rampa = np.linspace(0, 1, capraz, dtype=np.float32).reshape(-1, *[1] * (x.ndim - 1))
    while len(out) < n:
        out[-capraz:] = out[-capraz:] * (1 - rampa) + x[:capraz] * rampa
        out = np.concatenate([out, x[capraz:]])
    return out[:n]


def vurus_bul(x, on_pay=0.08):
    """Tek seferlik sesin asıl vuruşu: zarfın tepe değerinin yarısına ilk ulaştığı örnek.
    AudioLDM2 'thunder clap' çıktısında asıl çatırtıdan önce ~1 sn'lik hafif gürleme olabiliyor;
    yalnızca %12 eşik geçişine hizalanınca çatırtı şimşekten 1,4 sn sonra duyuldu
    (şimşek testi 6). (kırpma_başı, vuruş) döndürür: vuruştan `on_pay` sn öncesinden kırpılır."""
    pencere = max(1, int(0.01 * SR))
    zarf = np.convolve(np.abs(x), np.ones(pencere) / pencere, mode="same")
    tepe = float(np.max(zarf)) or 1.0
    vurus = int(np.argmax(zarf >= 0.5 * tepe))
    return max(0, vurus - int(on_pay * SR)), vurus


def konusma_zarfi(ses, cerceve=0.02, esik_db=-20.0):
    """Anlatıcının konuştuğu çerçeveler (bool, `cerceve` sn'lik). Eşik konuşmanın yüksek
    kısmına göre (%95'lik çerçeve RMS'inin `esik_db` altı): sessizlikteki gürültü konuşma sayılmaz."""
    adim = max(1, int(cerceve * SR))
    m = len(ses) // adim
    if m == 0:
        return np.zeros(0, bool), adim
    c = np.sqrt(np.mean(np.square(ses[:m * adim].reshape(m, adim)), axis=1) + 1e-12)
    yuksek = float(np.percentile(c, 95))
    if yuksek < 1e-3:
        return np.zeros(m, bool), adim
    return c > yuksek * 10 ** (esik_db / 20), adim


def ducking_kazanci(ses, n, azalt_db=DUCK_DB, atak=0.03, tutma=0.15, birakma=0.4, once=None, son=None):
    """Arka plan için örnek başına kazanç: konuşma varken 10^(azalt_db/20), yokken 1.
    Kelime aralarında pompalamasın diye konuşma `tutma` sn uzatılır; iniş `atak`, dönüş
    `birakma` sn'lik tek kutuplu yumuşatmayla. (ffmpeg sidechaincompress yerine: kısma miktarı
    seviyeden bağımsız tam azalt_db olur ve test edilebilir.) once: konuşmadan kaç sn önce inmeye başlar (yoksa `tutma`).
    son: son sözün ardındaki (tutma, birakma); ardından söz gelmeyeceği bilindiği için dönüş hızlı olabilir."""
    aktif, adim = konusma_zarfi(ses)
    kazanc = np.ones(n, np.float32)
    if not aktif.any():
        return kazanc
    cer = adim / SR
    uzat = int(round(tutma / cer))
    if uzat:
        cekirdek = np.ones(2 * uzat + 1)
        if once is not None:            # np.convolve çekirdeği ters çevirir: ilk yarı konuşmadan önceye uzatır
            cekirdek[:max(0, uzat - int(round(once / cer)))] = 0
        aktif = np.convolve(aktif.astype(np.float32), cekirdek, mode="same") > 0
    kuyruk = len(aktif)
    if son is not None:
        duyulan = np.flatnonzero(np.abs(ses) > min(0.01, 0.05 * np.abs(ses).max()))[-1] // adim        # son hecenin kısık kuyruğu da sözdür
        kuyruk = int(duyulan) + 1 + int(round(son[0] / cer))
        aktif[kuyruk:] = False
    hedef = np.where(aktif, 10 ** (azalt_db / 20), 1.0)
    a_in, a_out = np.exp(-cer / atak), np.exp(-cer / birakma)
    a_son = a_out if son is None else np.exp(-cer / son[1])
    g = np.empty_like(hedef)
    y = 1.0
    for i, h in enumerate(hedef):
        a = a_in if h < y else a_out if i < kuyruk else a_son
        y = a * y + (1 - a) * h
        g[i] = y
    t_cer = (np.arange(len(g)) + 0.5) * cer
    kazanc[:] = np.interp(np.arange(n) / SR, t_cer, g).astype(np.float32)
    return kazanc


def arka_plan_hedefi(ses, konusma_var, hafif):
    """Konuşmasız anlardaki arka plan RMS hedefi (anlatıcının konuştuğu kısmın RMS'ine göre)."""
    if not konusma_var:
        return 0.1 * 10 ** (TABAN_DB[hafif] / 20)
    aktif, adim = konusma_zarfi(ses)
    parca = ses[:len(aktif) * adim].reshape(len(aktif), adim)[aktif] if aktif.any() else ses
    return rms(parca) * 10 ** (TABAN_DB[hafif] / 20)


def mmaudio_hazir():
    return ("mmaudio" in motor_sirasi()
            and os.path.exists(MMAUDIO_PY) and os.path.exists(MMAUDIO_BETIK))


_TIRNAKLI = re.compile(r'"[^"]*"|“[^”]*”|«[^»]*»|„[^“”]*[“”]')


def saf_ortam_metni(metin):
    """Ses tarifinden tırnaklı konuşma metnini atar: konuşma (TTS metni) MMAudio/AudioLDM2 tarifine
    girerse model onu seslendirmeye çalışıp anlamsız konuşma üretir."""
    return " ".join(_TIRNAKLI.sub(" ", metin or "").split()).strip(" ,.;:-")


# Sesi olmayan görsel tarif ("sunset over the sea", "still mountain landscape"): MMAudio'ya duyulabilir
# bir ortam ipucu verilir, yoksa model sessizliği ya da rastgele sesi seçiyordu.
# İngilizce: tam kelime + yaygın ekler (carpet/cathedral/steppe/icelandic eşleşmesin); Türkçe: kök + ek.
_SESLI = re.compile(
    r"\b(?:(?:wind|gust|water|wave|ocean|surf|river|stream|rain|storm|thunder|fire|footstep|step|walk|run|"
    r"traffic|car|engine|crowd|voice|bird|insect|cricket|dog|bark|cat|horse|bell|music|splash|leaf|city|"
    r"street|market|cafe|kitchen|machine|clock|knock|door|snow|ice|applause|cheer|laugh|talk|speak|sing|"
    r"drum|guitar|piano|motor|train|plane|helicopter|boat|ship)(?:s|es|ing|ed|y)?|running|people|leaves|"
    r"breez(?:e|es|y)|crackl(?:e|es|ing)|rustl(?:e|es|ing))\b"
    r"|(?<!\w)(?:rüzg[aâ]r|dalga|yağmur|şimşek|ateş|adım|kalabalık|kuş|köpek|trafik|müzik)\w*|(?<!\w)su\b", re.I)
# Zaman/su varsaymayan tarif ("evening" öğlen sahnesine, "water" dağ sahnesine yanlış ses yükler). Pozitifte
# olumsuzluk ("no music") yok: MMAudio'yu tersine iter, MMAUDIO_NEGATIF zaten müzik/konuşmayı dışlıyor.
SESSIZ_GORSEL_IPUCU = "gentle breeze, peaceful nature ambience"


def sesli_tarif_mi(metin):
    return bool(_SESLI.search(metin or ""))


# Görsel tariften türetilen ses etiketleri (server_main "etiket" alanı, parser.ses_etiketleri): görsel cümle
# ("a man walking in the park") MMAudio'ya ne duyulacağını söylemiyordu, model adıma kilitli ayak sesi yerine
# ortam uğultusu üretiyordu (KK ölçümü: görsel yürüyüş periyoduyla ses onset zarfı korelasyonu r=0,037).
# Zemin ipucu varsa adım sesi ona göre betimlenir (asfaltta tiz, karda boğuk).
_ZEMIN = (
    ("on wet pavement", r"(?:\b(?:wet|rain\w*|puddle)\b|ıslak|yağmur\w*)[^.]*?"
                        r"(?:\b(?:pavement|asphalt|sidewalk|street|road)\b|asfalt|kaldırım|cadde|sokak)"),
    # "parke zemin" (ahşap) kaldırım desenine düşmesin: ahşap/karo önce denenir, TR "park" tokenı dar.
    ("on a wooden floor", r"\b(?:wooden|wood|parquet|deck|stage)\b|ahşap|parke\b|parkede|parkeden|sahne\w*"),
    ("on a tile floor", r"\b(?:tile|marble|corridor|hallway|lobby)\b|mermer|karo|koridor\w*"),
    ("on pavement", r"\b(?:pavement|asphalt|sidewalk|street|road|city|urban|crosswalk|park|boardwalk|"
                    r"promenade|plaza)\b|asfalt|kaldırım|cadde|sokak|park(?:ta|tan|ın|a|ı|lar\w*)?(?!\w)"),
    ("in snow", r"\b(?:snow|snowy|blizzard)\b|\bkar(?:da|lı|ın)?\b|tipi"),
    ("on sand", r"\b(?:sand|sandy|beach|shore|dune)\b|kum\w*|sahil\w*|plaj\w*"),
    ("on dry leaves", r"\b(?:leaves|leaf|forest|woods|woodland)\b|orman\w*|yaprak\w*"),
    ("on grass", r"\b(?:grass|meadow|lawn|field)\b|çim\w*|çayır\w*"),
    ("on gravel", r"\b(?:gravel|pebble|trail|path)\b|çakıl\w*|patika\w*"),
)
_ADIM = {"footsteps": "footsteps", "footsteps_running": "running footsteps"}


def _zemin(metin):
    for ad, desen in _ZEMIN:
        if re.search(desen, metin or "", re.I):
            return ad
    return ""


def etiket_tarifi(etiket, metin=""):
    """Bir ses etiketinin MMAudio metni. Adım sesinde zemin ipucu eklenir ("footsteps on pavement,
    shoe steps"), diğerlerinde katalog betimlemesi kullanılır."""
    if etiket in _ADIM:
        zemin = _zemin(metin)
        return f"{_ADIM[etiket]}{' ' + zemin if zemin else ''}, shoe steps, clear step transients"
    t = _TARIF.get(etiket)
    if t is None:
        t = sfx_katalogu().get(etiket, (None,))[0]
    return t or etiket.replace("_", " ")


def etiket_clap_adi(etiket):
    """CLAP hedef metni: kanonik etiketin kısa ses adı ("footsteps"), görsel cümle değil."""
    if etiket in _CLAP_AD:
        return _CLAP_AD[etiket]
    ad = sfx_katalogu().get(etiket, (None, None))[1]
    return ad or etiket.replace("_", " ")


def olay_etiketleri(olay):
    """Olaydan türetilen ses etiketleri (yalnız otomatik görsel tarifli yataklarda doludur)."""
    return [t for t in (olay.get("etiket") or []) if t]


def mmaudio_tarifi(olaylar):
    """Olaylardan MMAudio metin koşulu: görüntü zamanlamayı verir, metin hangi seslerin
    beklendiğini söyler ("thunder clap, wind ...")."""
    parcalar = []
    etiketli = False
    baglam = " ".join(o.get("sfx") or "" for o in olaylar)
    for o in olaylar:
        t = _AN_TARIF.get(o["sfx"]) if o.get("mod") == "an" else _TARIF.get(o["sfx"])
        if t is None and o.get("mod") != "an" and o["sfx"] in _ADIM:
            t = etiket_tarifi(o["sfx"], baglam)
        if o.get("adim_ayri") and o["sfx"] in _ADIM:
            t = None       # adım sesi görüntüdeki temas anlarına kilitli ayrı izden gelir, yatakta olmaz
        elif t is None:
            t = saf_ortam_metni(o["sfx"].replace("_", " "))
        if not t:
            continue
        if o.get("hafif") and o.get("mod") != "an":
            t = f"soft distant {t}"
        if t not in parcalar:
            parcalar.append(t)
        # görsel tarifin yanına ne duyulacağını söyleyen açık ses terimleri
        for e in olay_etiketleri(o):
            if o.get("adim_ayri") and e in _ADIM:
                continue
            etiketli = True
            et = etiket_tarifi(e, baglam)
            if et not in parcalar:
                parcalar.append(et)
    if not parcalar and any(o.get("adim_ayri") for o in olaylar):
        parcalar.append("quiet subtle ambience, no footsteps")
    # "natural ambience" eki MMAudio'yu açık hava ortamına (kuş, rüzgâr) itiyordu: iç mekânda oda sesi
    son = "quiet indoor room acoustics, realistic" if ic_mekan(olaylar) else "realistic, high quality"
    # yalnız sesi olmayan görsel tarif varsa (batan güneş) açık havada duyulabilir hafif ortam ipucu
    if (not ic_mekan(olaylar) and parcalar and not etiketli and all(o.get("oto") for o in olaylar)
            and not any(sesli_tarif_mi(p) for p in parcalar)):
        parcalar.append(SESSIZ_GORSEL_IPUCU)
    return ", ".join(parcalar + [son])


def ic_mekan(olaylar):
    return any(o.get("mekan") == "ic" for o in olaylar)


# Sahne kilidi: sahnenin sesine ait olmayan, MMAudio'nun görüntüden yanlış çıkardığı sesler (Mert'in
# A/B denetimi: karda tilkiye ateş çıtırtısı + metal çıngırak, sahile orman kuşu/böcek).
SAHNE_YASAK = {
    "snow_wind": ("fire crackling", "metallic clanking", "jingling bells", "chains", "rain", "birds",
                  "insects", "crickets", "water"),
    "ocean_waves": ("forest birds", "insects", "crickets", "leaves rustling", "fire crackling", "traffic"),
    "forest_ambience": ("ocean waves", "traffic", "sirens", "crowd"),
    "river_stream": ("ocean waves", "traffic", "fire crackling"),
    "rain": ("fire crackling", "birds chirping"),
    "heavy_rain": ("fire crackling", "birds chirping"),
    "storm": ("birds chirping", "insects", "crickets"),
}


ADIM_NEGATIFI = "footsteps, footstep sounds, walking sounds, shoe steps, stepping"


def mmaudio_negatifi(olaylar):
    """Temel negatif + kapalı mekânda dış ortam sesleri + sahne kilidi + prompt yasağı (açıkça istenenler hariç)."""
    ek = [ADIM_NEGATIFI] if any(o.get("adim_ayri") for o in olaylar) else []
    return ", ".join([MMAUDIO_NEGATIF, *ek, *yasak_sesler(olaylar)])


# İstenen sesin doğal parçası olan sesler yasaklanmaz: yağmur sudur, dalga sudur (kapalı mekânda
# "yağmur sesi" isteyince "water" yasağı CLAP denetiminde yağmuru yasak ses sayıyordu).
_ESDEGER = {
    "rain": ("water",), "heavy_rain": ("water",), "storm": ("water", "rain", "wind"),
    "ocean_waves": ("water", "waves", "ocean"), "river_stream": ("water", "river", "stream"),
    "waterfall": ("water",), "snow_wind": ("wind", "snow"), "wind_storm": ("wind",),
    "wind_light": ("wind",), "forest_ambience": ("forest", "leaves", "birds", "bird"),
}


def _kok(w):
    w = w.split()[0].lower()
    return w[:-1] if w.endswith("s") and len(w) > 3 else w


def yasak_sesler(olaylar):
    """Sahnede duyulmaması gereken sesler: prompt yasağı + sahne kilidi + iç mekân; açıkça istenenler
    ve onların doğal parçaları hariç. Sıra önemli: MMAudio'nun metin kodlayıcısı (CLIP) 77 token'dan
    sonrasını keser, kullanıcının açık yasağı başta kalmalı. Aynı kökten tek terim (birds / bird chirping)."""
    # prompttan gelen ses yasağı (parser ses_yasak): parser istenenleri zaten çıkardı, muafiyet uygulanmaz
    acik = [str(w) for o in olaylar for w in (o.get("yasak") or [])]
    otomatik = [w for o in olaylar for w in SAHNE_YASAK.get(o["sfx"], ())]
    if ic_mekan(olaylar):
        otomatik += IC_MEKAN_NEGATIF
    istenen = mmaudio_tarifi(olaylar).lower()
    muaf = {_kok(w) for o in olaylar for w in _ESDEGER.get(o["sfx"], ())}
    ek, kokler = [], set()
    for w, kullanici in [(w, True) for w in acik] + [(w, False) for w in otomatik]:
        k = _kok(w) if w.strip() else ""
        if not k or k in kokler:
            continue
        if not kullanici and (w.split()[0] in istenen or k in muaf):
            continue
        kokler.add(k)
        ek.append(w)
    return ek


# CLAP denetimi için kısa ses adları ("the sound of X"): uzun tarif CLAP metin kodlayıcısını sulandırır.
_CLAP_AD = {
    "thunder": "thunder", "wind": "wind", "wind_light": "light wind", "wind_storm": "strong wind",
    "rain": "rain", "storm": "a thunderstorm", "snow_wind": "cold wind", "ocean_waves": "ocean waves",
    "forest_ambience": "forest ambience", "explosion": "an explosion", "glass_break": "glass breaking",
    "door_knock": "knocking on a door", "gunshot": "a gunshot",
}


def ses_qc_listeleri(olaylar):
    """(gerekli, yasak): istenen her efektin kısa adı ve sahnede olmaması gereken sesler.
    Otomatik ortam yatağının tarifi ("oto") görsel prompttur, ses etiketi değil: "the sound of sunset over the
    sea" CLAP'ta hiçbir yatakla eşleşmez, her deneme "eksik" düşüp sfx süresini 3 katına çıkarıyordu (Faz E
    testi: 168 -> 463 sn). Bu olaylar gerekli listesine girmez; yasak ses denetimi sürer."""
    gerekli = []
    for o in olaylar:
        if o.get("oto"):
            # Görsel cümle CLAP'ta hiçbir sesle eşleşmez; yalnız ondan türetilen ses etiketleri aranır.
            for e in olay_etiketleri(o):
                if o.get("adim_ayri") and e in _ADIM:
                    continue
                ad = etiket_clap_adi(e)
                if ad not in gerekli:
                    gerekli.append(ad)
            continue
        if o.get("adim_ayri") and o["sfx"] in _ADIM:
            continue
        ad = _CLAP_AD.get(o["sfx"], o["sfx"].replace("_", " "))
        if ad not in gerekli:
            gerekli.append(ad)
    return gerekli, yasak_sesler(olaylar)


_CLAP = {}


def ses_denetleyici():
    """CLAP tabanlı ses içerik denetimi: f(x, olaylar) -> qc_kapisi.check_audio_content sonucu.
    MERT_SFX_CLAP=0 ya da qc_kapisi/CLAP yüklenemezse None (denetim atlanır, üretim durmaz)."""
    if os.environ.get("MERT_SFX_CLAP", "1") == "0":
        return None
    try:
        import qc_kapisi
        kontrol, yukle = qc_kapisi.check_audio_content, qc_kapisi.clap_skorlayici
        esik = dict(qc_kapisi.DEFAULT_THRESHOLDS)
    except (ImportError, AttributeError) as exc:
        uyar(f"CLAP ses denetimi yüklenemedi ({exc}); ses içerik denetimi bu işte hiç yapılmayacak")
        return None

    def denetle(x, olaylar):
        gerekli, yasak = ses_qc_listeleri(olaylar)
        if "skorla" not in _CLAP:
            try:
                import torch
                _CLAP["skorla"] = yukle(device="cuda" if torch.cuda.is_available() else "cpu")
            except Exception as exc:     # model inemezse üretim sürer, denetim atlanır
                uyar(f"CLAP yüklenemedi ({str(exc)[:200]}); ses içerik denetimi bu işte hiç yapılmayacak")
                _CLAP["skorla"] = None
        if _CLAP["skorla"] is None:
            return {"pass": True, "skipped": True, "reason": "clap_yok"}
        import tempfile
        import wave
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "yatak.wav")
            with wave.open(yol, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(SR)
                tepe = float(np.max(np.abs(x))) or 1.0
                w.writeframes((np.clip(x / tepe * 0.9, -1, 1) * 32767).astype(np.int16).tobytes())
            return kontrol(yol, esik, _CLAP["skorla"], gerekli=gerekli, yasak=yasak)
    return denetle


def _qc_cezasi(sonuc):
    """Küçük daha iyi: önce yasak ses sayısı, sonra eksik ses sayısı, sonra yasak/gerekli marjları."""
    if not sonuc or sonuc.get("skipped"):
        return (0, 0, 0.0)
    yasak = sonuc.get("yasak") or {}
    gerekli = sonuc.get("gerekli") or {}
    return (len(sonuc.get("fazla") or ()), len(sonuc.get("eksik") or ()),
            max(yasak.values(), default=0.0) - min(gerekli.values(), default=0.0))


# Faz F: CLAP düşerse en çok 1 ek deneme (eskiden 2: sahne başına 3 MMAudio koşusu, +5 dk). Env ile değişir.
MAX_SFX_RETRY = 1
SES_QC_DENEME = int(os.environ.get("MERT_SFX_QC_DENEME", str(MAX_SFX_RETRY)))   # QC düşerse yeni seed ile ek deneme
SES_QC_SEED_ADIMI = 101


def video_yuksekligi(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height",
                        "-of", "csv=p=0", video], capture_output=True, text=True)
    try:
        return int(r.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        return None


def video_fps(video):
    """Video akışının kare hızı (r_frame_rate); okunamazsa None."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                        "-of", "csv=p=0", video], capture_output=True, text=True)
    try:
        pay, bol = (r.stdout.strip().splitlines()[0].split("/") + ["1"])[:2]
        return float(pay) / float(bol or 1)
    except (ValueError, IndexError, ZeroDivisionError):
        return None


def mmaudio_kaynagi(video, dizin):
    """MMAudio'ya verilecek video: 720p/25 fps sessiz vekil kopya. Yükseklik ve kare hızı zaten hedefteyse
    videonun kendisi kullanılır. Vekil yapılamazsa asıl video (yavaş ama doğru).

    Vekil eskiden YALNIZ yükseklik 720'yi aşarsa üretiliyordu, fps normalizasyonu da o dalın içindeydi:
    workers.uretim_fps tüm çözünürlüklerde 60 döndüğü için 480p/720p işlerinde MMAudio 60 fps, 1080p/4K
    işlerinde 25 fps görüyordu — koşullandırma kare hızı çözünürlüğe göre sessizce değişiyordu (ölçüldü).
    Ses yalnız üretimde kullanılır: karışım asıl videoya görüntü yeniden kodlanmadan (-c:v copy) eklenir."""
    y = video_yuksekligi(video)
    f = video_fps(video)
    if y is None or f is None:
        uyar(f"MMAudio kaynağı ölçülemedi (yükseklik={y}, fps={f}); video olduğu gibi koşullandırmaya "
             f"veriliyor (çözünürlük/kare hızı normalize edilmedi)")
        return video
    if y <= MMAUDIO_KAYNAK_YUKSEKLIK and abs(f - MMAUDIO_KAYNAK_FPS) < 0.05:
        return video
    olcek = (f"scale=-2:{MMAUDIO_KAYNAK_YUKSEKLIK}:flags=area," if y > MMAUDIO_KAYNAK_YUKSEKLIK else "")
    vekil = os.path.join(dizin, "mmaudio_kaynak.mp4")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video, "-an",
                        "-vf", f"setpts=PTS-STARTPTS,{olcek}fps={MMAUDIO_KAYNAK_FPS}",
                        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", vekil],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.isfile(vekil):
        uyar(f"MMAudio vekil kaynağı yapılamadı ({(r.stderr or '')[-200:]}); asıl video ({y}p/{f:.0f} fps) "
             f"koşullandırmaya veriliyor")
        return video
    print(f"[sfx] MMAudio kaynağı: {y}p/{f:.0f} fps -> "
          f"{min(y, MMAUDIO_KAYNAK_YUKSEKLIK)}p/{MMAUDIO_KAYNAK_FPS} fps vekil")
    return vekil


def denetimli_v2a(mmaudio, video, olaylar, sure, denetle, ek_deneme=None):
    """MMAudio yatağını CLAP ile denetler; sahneye uymayan (yasak) ya da eksik ses varsa yeni seed ile
    yeniden üretir, geçen ilk yatağı ya da en az kusurluyu döner. denetle None ise tek üretim."""
    if not denetle:
        return mmaudio(video, olaylar, sure)
    ek_deneme = SES_QC_DENEME if ek_deneme is None else ek_deneme
    en_iyi = None
    for k in range(1 + max(0, ek_deneme)):
        tohum = 42 + k * SES_QC_SEED_ADIMI
        x = mmaudio(video, olaylar, sure) if k == 0 else mmaudio(video, olaylar, sure, tohum=tohum)
        if x is None:
            if k == 0:
                return None               # MMAudio çalışmadı: çağıran yedek motora geçer
            continue
        try:
            sonuc = denetle(x, olaylar)
        except Exception as exc:          # denetim hatası üretimi düşürmez
            print(f"[sfx] ses denetimi hatası ({str(exc)[:200]}); yatak denetimsiz kullanılıyor")
            return x
        ceza = _qc_cezasi(sonuc)
        if sonuc.get("skipped"):
            # Kapı hiçbir şey denetlemediği hâlde "geçti" yazıyordu: Faz F raporundaki "CLAP her iki
            # sahnede de tek denemede geçti" satırı gerçekte liste_yok'tu (hiçbir ses aranmadı).
            sebep = sonuc.get("reason") or "bilinmiyor"
            durum = f"ATLANDI ({sebep})"
            if sebep != "liste_yok":        # boş liste kasıtlı olabilir (salt görsel sahne); diğerleri arıza
                uyar(f"CLAP ses denetimi yapılamadı ({sebep}): yatak denetimsiz kullanılıyor")
        else:
            durum = "geçti" if sonuc.get("pass", True) else sonuc.get("error", "düştü")
        print(f"[sfx] CLAP ses denetimi (deneme {k + 1}, tohum {tohum}): {durum}"
              f" gerekli={sonuc.get('gerekli')} yasak={sonuc.get('yasak')}")
        if en_iyi is None or ceza < en_iyi[0]:
            en_iyi = (ceza, x, sonuc, k + 1)
        if sonuc.get("pass", True):
            break
    if en_iyi is None:
        return None
    ceza, x, sonuc, k = en_iyi
    if not sonuc.get("pass", True):
        uyar(f"ses denetimi {k}. denemeyi seçti ama kusur kaldı: {sonuc.get('error')}")
    return x


def uyar(metin):
    """Kırmızı uyarı: sunucu günlüğünde görünür ve SFX_UYARI satırıyla işin uyarısına taşınır."""
    print(f"[sfx] \u26a0 UYARI: {metin}")
    print(f"SFX_UYARI={metin}")


def mmaudio_uret(video, olaylar, sure, calistir=subprocess.run, tohum=42):
    """MMAudio ile videodan ses yatağı (48 kHz mono float32, n örnek); olmazsa None."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        cikti = os.path.join(d, "yatak.f32")
        try:
            r = calistir([MMAUDIO_PY, MMAUDIO_BETIK, "--video", video, "--prompt", mmaudio_tarifi(olaylar),
                          "--negative", mmaudio_negatifi(olaylar), "--sure", f"{sure:.3f}", "--tohum", str(tohum),
                          "--out", cikti], capture_output=True, text=True, timeout=600)
        except (subprocess.TimeoutExpired, OSError) as exc:
            print(f"[sfx] MMAudio çalıştırılamadı ({exc}); sıradaki motora geçiliyor")
            return None
        if r.returncode != 0 or not os.path.exists(cikti):
            print(f"[sfx] MMAudio hata (çıkış {r.returncode}): {(r.stderr or '')[-300:]}; sıradaki motora geçiliyor")
            return None
        x = np.fromfile(cikti, dtype=np.float32)
    n = int(round(sure * SR))
    if len(x) < n * 0.9 or not np.isfinite(x).all() or rms(x) < 1e-5:
        print(f"[sfx] MMAudio çıktısı geçersiz ({len(x)} örnek); sıradaki motora geçiliyor")
        return None
    out = np.zeros(n, np.float32)
    out[:min(n, len(x))] = x[:n]
    return out


# Yayın seviyesi: QC kapısı -23..-9 LUFS ve <= -1 dBTP ister. -16 LUFS web/sosyal medya hedefi.
HEDEF_LUFS = -16.0
TAVAN_DBTP = -1.5      # AAC kodlaması tepeyi ~0.5 dB artırabilir; QC -1 dBTP için pay
QC_MIN_LUFS = -23.0
# Faz F ölçümü (H4): çıktı -20.0 LUFS geldi, hedef -16.0. Doğrusal kazanç tepe tavanında kesilmişti ve
# limitli loudnorm'a düşme koşulu QC alt sınırına (-22.5) bağlı olduğu için 4.0 LU eksik seviye sessizce
# yayına gitti; QC de -23..-9 aralığını istediği için "geçti" dedi. Hedeften bu kadar sapma kabul edilmez.
SEVIYE_TOLERANS = 1.0  # hedefin bu kadar LU altına düşülürse limitli loudnorm devreye girer
DC_KESIM_HZ = 25.0     # DC + bu frekansın altındaki gürültü süzgeci (yüksek geçiren)


def ses_olc(x):
    """Entegre loudness (LUFS) ve true peak (dBTP); ffmpeg loudnorm ölçümü. Sessizse None."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-f", "f32le", "-ar", str(SR), "-ac", str(1 if np.ndim(x) < 2 else np.shape(x)[1]),
                        "-i", "pipe:0", "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       input=np.ascontiguousarray(x, np.float32).tobytes(), capture_output=True)
    metin = r.stderr.decode(errors="replace")
    try:
        js = json.loads(metin[metin.rindex("{"):metin.rindex("}") + 1])
        i, tp = float(js["input_i"]), float(js["input_tp"])
    except (ValueError, KeyError):
        return None
    return None if i < -70 else (i, tp)


def dc_rumble_temizle(x, kesim=DC_KESIM_HZ):
    """DC ofsetini ve kesim frekansının (25 Hz) altını alır: birinci derece yüksek geçiren.
    Faz F ölçümü (H4, S6): yatak 3. saniyeden sonra -0.013'e varan DC taşıyordu ve en güçlü bant
    0-100 Hz'di; ikisi de tepe payını yiyip seviye kazancını erken kesiyordu.
    scipy yok, hareketli ortalama çıkarmak ise tarak etkisiyle 300 Hz'i +0.5 dB bozuyor (ölçüldü),
    bu yüzden klasik tek kutuplu özyineleme: y[n] = a*(y[n-1] + x[n] - x[n-1]). 10 sn ses ~0.2 sn."""
    x = np.asarray(x, np.float32)
    if x.ndim != 1 or len(x) < 2:
        return x
    a = float(1.0 / (1.0 + 2.0 * np.pi * float(kesim) / SR))
    y = np.empty(len(x), np.float32)
    onceki_x = float(x[0])
    onceki_y = 0.0
    y[0] = 0.0
    for i in range(1, len(x)):
        simdiki = float(x[i])
        onceki_y = a * (onceki_y + simdiki - onceki_x)
        onceki_x = simdiki
        y[i] = onceki_y
    return y


def yayin_seviyesi(mix, olc=ses_olc):
    """Karışımı doğrusal kazançla HEDEF_LUFS'a getirir (dinamik bozulmaz, ducking oranı korunur).
    Tepe sınırı doğrusal kazanca izin vermiyor ve sonuç hedefin SEVIYE_TOLERANS LU altına düşüyorsa
    ffmpeg loudnorm (true peak limitli) devreye girer: hedefe varmak için sert kırpma değil limitleme.
    -> (mix, ek ffmpeg -af argümanları)"""
    olcum = olc(mix)
    if olcum is None:
        # Ölçüm ayrıştırılamadıysa ya da karışım -70 LUFS altındaysa seviye hiç ayarlanmıyordu ve bu
        # hiçbir yere yazılmıyordu: çıktı hedefin altında kalıyor, kimse fark etmiyordu.
        uyar(f"yayın seviyesi ölçülemedi (karışım rms={rms(mix):.6f}); seviye ayarlanmadan geçiliyor, "
             f"çıktı {HEDEF_LUFS:.0f} LUFS hedefinin altında kalabilir")
        return mix, []
    lufs, tp = olcum
    kazanc = min(HEDEF_LUFS - lufs, TAVAN_DBTP - tp)
    mix = mix * np.float32(10 ** (kazanc / 20))
    sonuc = lufs + kazanc
    if sonuc < HEDEF_LUFS - SEVIYE_TOLERANS:
        print(f"[sfx] seviye {lufs:.1f} LUFS, tepe {tp:.1f} dBTP: doğrusal kazanç hedefe yetmiyor "
              f"({sonuc:.1f} LUFS), limitli loudnorm")
        return mix, ["-af", f"loudnorm=I={HEDEF_LUFS}:TP={TAVAN_DBTP}:LRA=11,aresample={SR}"]
    print(f"[sfx] seviye {lufs:.1f} -> {sonuc:.1f} LUFS ({kazanc:+.1f} dB), tepe {tp + kazanc:.1f} dBTP")
    return mix, []


SES_HIZALAMA = "aresample=async=1:first_pts=0"   # ses ilk örneği 0'da, zaman damgası boşlukları doldurulur


def ses_filtresi(af):
    """Mux ses filtresi: yayın seviyesi filtresi (varsa) + 0'dan hizalama (tek -af)."""
    zincir = [af[1]] if len(af) == 2 and af[0] == "-af" else []
    return ["-af", ",".join(zincir + [SES_HIZALAMA])]


def video_baslangici(video):
    """Video akışının start_time'ı (sn); okunamazsa 0 ama sessizce değil: "hizalı" varsayımı ölçüme
    değil okunamayan bir değere dayanıyorsa bunu bilmek gerekir."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=start_time",
                        "-of", "csv=p=0", video], capture_output=True, text=True)
    try:
        return float(r.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        uyar(f"video başlangıç zamanı okunamadı ({os.path.basename(video)}); ses 0'dan hizalanıyor, "
             f"görüntüyle kayma varsa yakalanamaz")
        return 0.0


def yatak_rampalari(x):
    """Ortam yatağı: DC/gürültü süzgecinden geçer, YATAK_GIRIS_SN'de girer, son YATAK_SOLMA_SN'de söner
    (kısa videoda çeyreğini aşmaz). Süzgeç yalnız yatağa uygulanır: konuşma ve tek seferlik efektler
    dokunulmadan kalır (Faz F S6: DC yatakla birlikte 3. saniyeden sonra geliyordu)."""
    x = np.array(dc_rumble_temizle(x), dtype=np.float32, copy=True)
    n = len(x)
    giris, solma = min(n // 4, int(YATAK_GIRIS_SN * SR)), min(n // 4, int(YATAK_SOLMA_SN * SR))
    if giris:
        x[:giris] *= np.linspace(0, 1, giris, dtype=np.float32)
    if solma:
        x[-solma:] *= np.linspace(1, 0, solma, dtype=np.float32)
    return x


# Sahne bazlı ortam (Faz E PR-A): çok sahneli videoda tek MMAudio yatağı tüm süreye tek tarifle üretiliyordu;
# 1. sahnenin ayak sesi 2. sahneye sızıyordu. Sunucu her sahne (klip grubu) için ayrı "sahne" ortam olayı
# gönderir; her sahnenin sesi kendi video parçasından kendi tarifiyle üretilir, sınırlarda 0.3 sn eşit güçlü
# çapraz geçişle birleşir.
SAHNE_GECIS_SN = 0.3


def sahne_olaylari(olaylar):
    """Pencereli sahne ortam olayları (başlangıca göre sıralı); 2'den azsa sahne modu yok ([])."""
    s = [o for o in olaylar if o.get("mod", "ortam") == "ortam" and o.get("sahne") is not None
         and o.get("pencere")]
    return sorted(s, key=lambda o: float(o["pencere"][0])) if len(s) >= 2 else []


def sahne_sinirlari(sahne, sure):
    """[0, g1, ..., sure]: ardışık sahnelerin geçiş anları. Pencereler videonun gerçek süresine ölçeklenir
    (TTS videoyu uzatmış olabilir); boşluk/örtüşme varsa geçiş ortadadır."""
    son_max = max(float(o["pencere"][1]) for o in sahne)
    olcek = sure / son_max if son_max > 0 else 1.0
    sinir = [0.0]
    for a, b in zip(sahne, sahne[1:]):
        g = (float(a["pencere"][1]) + float(b["pencere"][0])) / 2 * olcek
        sinir.append(min(sure, max(sinir[-1], g)))
    return sinir + [sure]


def sahne_araligi(sinir, i, sure, gecis=SAHNE_GECIS_SN):
    """i. sahne parçasının üretileceği aralık: geçişin yarısı kadar komşuya taşar (çapraz geçiş payı)."""
    return max(0.0, sinir[i] - gecis / 2), min(sure, sinir[i + 1] + gecis / 2)


def sahne_birlestir(parcalar, sinir, n, gecis=SAHNE_GECIS_SN):
    """parcalar[i] sahne_araligi(i) uzunluğunda; sınırlarda eşit güçlü (sin/cos) çapraz geçiş.
    İlintisiz ortam seslerinde güç sabit kalır: geçişte çukur ya da tümsek olmaz."""
    sure = n / SR
    out = np.zeros(n, np.float32)
    for i, x in enumerate(parcalar):
        a, b = sahne_araligi(sinir, i, sure, gecis)
        ia, ib = int(round(a * SR)), min(n, int(round(b * SR)))
        m = ib - ia
        if m <= 0:
            continue
        x = np.asarray(x, np.float32)[:m]
        if len(x) < m:
            # Faz F ölçümü (H4, S4): kısa gelen son parça sıfırla doldurulunca videonun son 60 ms'i
            # birebir dijital sessizlik oluyordu (içerik 9.9400 s'de -29 dBFS'ten tek örnekte sıfıra
            # düşüyordu). Yansımalı dolgu ortamı sürdürür; parça çok kısaysa sıfıra düşülür.
            eksik = m - len(x)
            x = np.pad(x, (0, eksik), mode="reflect" if len(x) > eksik else "constant")
        t = np.arange(ia, ib) / SR
        w = np.ones(m, np.float32)
        if i > 0:
            w *= np.sin(np.clip((t - (sinir[i] - gecis / 2)) / gecis, 0, 1) * np.pi / 2)
        if i < len(parcalar) - 1:
            w *= np.cos(np.clip((t - (sinir[i + 1] - gecis / 2)) / gecis, 0, 1) * np.pi / 2)
        out[ia:ib] += x * w
    return out


def _araliga_duser(o, a, b):
    p = o.get("pencere")
    return not p or (float(p[0]) < b and float(p[1]) > a)


def sahne_parcasi(kaynak, a, b, yol):
    """Videonun [a, b] aralığı sessiz ayrı dosya (MMAudio girdisi); olmazsa None."""
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", kaynak, "-an",
                        "-vf", "setpts=PTS-STARTPTS", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20", "-pix_fmt", "yuv420p", yol],
                       capture_output=True, text=True)
    if r.returncode != 0 or not os.path.isfile(yol):
        print(f"[sfx] sahne parçası kesilemedi ({(r.stderr or '')[-200:]})")
        return None
    return yol


def sahne_v2a(mmaudio, kaynak, olaylar, sahne, sure, denetle, dizin):
    """Her sahne için ayrı MMAudio yatağı (kendi video parçası + kendi tarifi), çapraz geçişle tek yatak.
    Sahneler eşit RMS'e çekilir (seviyeyi çağıran ayarlar). Bir sahne bile üretilemezse None."""
    sinir = sahne_sinirlari(sahne, sure)
    genel = [o for o in olaylar if not any(o is s for s in sahne)]
    ham = []
    for i, o in enumerate(sahne):
        a, b = sahne_araligi(sinir, i, sure)
        parca = sahne_parcasi(kaynak, a, b, os.path.join(dizin, f"sahne_{i}.mp4"))
        if parca is None:
            return None
        s_olaylar = [o] + [e for e in genel if _araliga_duser(e, a, b)]
        x = denetimli_v2a(mmaudio, parca, s_olaylar, b - a, denetle)
        if x is None:
            return None
        print(f"[sfx] sahne {i + 1}/{len(sahne)} ({a:.2f}-{b:.2f} sn): {mmaudio_tarifi(s_olaylar)}")
        if ses_sagligi_uyarisi(f"sahne {i + 1}/{len(sahne)} ({a:.2f}-{b:.2f} sn)", x):
            return None
        ham.append(x)
    # Sahneler birbirine eşitlenir: hedef sabit 1.0 değil, sahnelerin ortanca RMS'i. Sabit hedefte sessize
    # yakın bir sahne (rms<1/tavan) kazanç tavanına takılıp diğerlerinden sessiz kalıyordu.
    hedef = float(np.median([rms(x) for x in ham]))
    parcalar = [olcekle(x, hedef) for x in ham]
    return sahne_birlestir(parcalar, sinir, int(round(sure * SR)))


MUZIK_ARA_DB = float(os.environ.get("MERT_MUZIK_ARA_DB", "-14"))         # konuşma yokken müzik, konuşma RMS'inin altında
MUZIK_KONUSMA_DB = float(os.environ.get("MERT_MUZIK_KONUSMA_DB", "-20"))  # konuşurken müzik, konuşma RMS'inin altında
MUZIK_SON_FADE_SN = 0.8
MUZIK_GIRIS_FADE_SN = 0.3


def muzik_izi(ses, n, konusma_var, ham, ara_db=MUZIK_ARA_DB, giris=MUZIK_GIRIS_FADE_SN, once=None, son=None, cikis=MUZIK_SON_FADE_SN):
    """Fon müziği katmanı (n örnek). Seviyeler konuşmanın etkin-çerçeve RMS'ine göre (ortam yatağıyla aynı
    kural, konuşma yoksa 0.1 referans): konuşma yokken ara_db (-14 dB), konuşurken KONUŞMA (-20 dB). Aradaki
    fark ducking derinliğidir (6 dB); iniş hızlı, yükseliş yavaş ("doğal yükselme"; son sözden sonra `son`). Son `cikis` sn'de fade-out,
    girişte `giris` sn fade-in (tık yok). ham stereo [n, 2] ise iz de stereodur."""
    if konusma_var:
        aktif, adim = konusma_zarfi(ses)
        parca = ses[:len(aktif) * adim].reshape(len(aktif), adim)[aktif] if aktif.any() else ses
        ref = rms(parca)
    else:
        ref = 0.1
    iz = olcekle(ham[:n], ref * 10 ** (ara_db / 20))
    kazanc = ducking_kazanci(ses, n, azalt_db=MUZIK_KONUSMA_DB - ara_db, atak=0.05, tutma=0.25, birakma=0.8, once=once, son=son)
    g, f = min(n, int(giris * SR)), min(n, int(cikis * SR))
    if g:
        kazanc[:g] *= np.linspace(0.0, 1.0, g, dtype=np.float32)
    if f:
        kazanc[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)
    return iz * (kazanc if iz.ndim == 1 else kazanc[:, None])


def muzik_hazirla(muzik_turu, sure, uretici=None):
    """(ham müzik | None): seçilen türden klip. Kütüphane/klip yoksa None + GÖRÜNÜR uyarı (video müziksiz
    teslim edilir, iş düşmez)."""
    if not muzik_turu:
        return None
    try:
        if uretici is None:
            import muzik_kutuphanesi
            uretici = muzik_kutuphanesi.parca_uret
        x, bilgi, uyarilar = uretici(muzik_turu, sure, 0)
    except Exception as exc:
        uyar(f"fon müziği eklenemedi ({muzik_turu}: {type(exc).__name__}: {str(exc)[:160]}); video müziksiz "
             f"teslim ediliyor")
        return None
    for u in uyarilar or []:
        uyar(u)
    if x is None or len(x) == 0 or rms(x) < SES_TABAN_RMS:
        uyar(f"fon müziği boş/sessiz çıktı ({muzik_turu}); video müziksiz teslim ediliyor")
        return None
    print(f"[sfx] MUZIK: {bilgi.get('tur')} | {bilgi.get('dosya')} | {bilgi.get('lisans')} | "
          f"{bilgi.get('kaynak_url')} | klip {bilgi.get('klip_sure')} sn -> {sure:.2f} sn")
    return x


MUZIK_KORELASYON_ESIGI = float(os.environ.get("MERT_MUZIK_KORELASYON_ESIGI", "0.05"))


def muzik_korelasyonu(cikti_ses, ref, sr=SR, kaydirma_sn=0.25):
    """Teslim edilen sesin içinde müzik referansının VARLIĞINI ölçer: normalleştirilmiş çapraz korelasyonun
    tepesi (kodek gecikmesi için ±kaydirma_sn). Müzik karışımda payı f ise ~sqrt(f); müzik yoksa ~0.
    Karışım ölçeğinden (kazanç, loudnorm) bağımsızdır. (korelasyon, müzik payı dB) döner."""
    n = min(len(cikti_ses), len(ref))
    if n < sr // 2:
        return 0.0, -120.0
    y = np.asarray(cikti_ses[:n], np.float64)
    m = np.asarray(ref[:n], np.float64)
    ey, em = float(np.dot(y, y)), float(np.dot(m, m))
    if ey < 1e-12 or em < 1e-12:
        return 0.0, -120.0
    nfft = 1 << int(np.ceil(np.log2(2 * n)))
    xc = np.fft.irfft(np.fft.rfft(y, nfft) * np.conj(np.fft.rfft(m, nfft)), nfft)
    k = int(kaydirma_sn * sr)
    pencere = np.concatenate([xc[:k + 1], xc[-k:]]) if k else xc[:1]
    c = float(np.max(np.abs(pencere)) / np.sqrt(ey * em))
    return c, 20 * float(np.log10(max(c, 1e-6)))


def muzik_dogrula_bildir(out, muzik_ref, muzik_turu):
    """Teslim dosyasında istenen fon müziğini ÖLÇER ve sonucu MUZIK_DOGRULA=OK|YOK satırıyla bildirir
    (sunucu, istenen müzik yoksa işi reddeder: "sessiz pass" sınıfı hata, Keko v2). Müzik üretilemediyse
    (kütüphane/klip yok) doğrulama yapılmadan YOK döner."""
    if muzik_ref is None:
        print(f"MUZIK_DOGRULA=YOK {muzik_turu}: fon müziği miks'e hiç girmedi (kütüphane/klip yok)")
        return False
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", out, "-vn", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"],
                           capture_output=True)
        y = np.frombuffer(r.stdout, np.float32)
        c, db = muzik_korelasyonu(y, muzik_ref)
    except Exception as exc:
        print(f"MUZIK_DOGRULA=YOK {muzik_turu}: ölçülemedi ({type(exc).__name__}: {str(exc)[:100]})")
        return False
    ok = c >= MUZIK_KORELASYON_ESIGI
    print(f"[sfx] MUZIK doğrulama: korelasyon {c:.3f} (eşik {MUZIK_KORELASYON_ESIGI:g}), "
          f"çıktıda müzik payı ~{db:.0f} dB -> {'VAR' if ok else 'YOK'}")
    print(f"MUZIK_DOGRULA={'OK' if ok else 'YOK'} {muzik_turu}: korelasyon {c:.3f}")
    return ok


ADIM_SENKRON = os.environ.get("MERT_ADIM_SENKRON", "1") != "0"
# Adım sesi tek seferlik dramatik olay (patlama) değil, sık ve periyodik: konuşmanın üstüne binmesin diye
# konuşma sırasında kısılır (ortam yatağı kadar derin değil: yürüyüş duyulur kalsın, söz maskelenmesin).
ADIM_DUCK_DB = float(os.environ.get("MERT_ADIM_DUCK_DB", "-9"))
# Basma tepesi, adımsız karışımın RMS'inin en fazla bu kadar üstünde: sabit tepe (0.5) sessiz bir yatak+konuşma
# üstünde karışımı +20 dB tepe/RMS'e çıkarıyordu; yayın seviyesi doğrusal kazanca izin vermeyip dinamik
# loudnorm'a düşüyor ve ducking oranını eziyordu (ölçüldü: -9 dB kısma -1,6 dB'ye düşüyordu).
ADIM_TEPE_ARTI_DB = float(os.environ.get("MERT_ADIM_TEPE_ARTI_DB", "14"))
ADIM_TEPE_ASGARI_DB = 8.0     # tepe tavanı daha az pay bırakırsa bile adım karışım RMS'inin bu kadar üstünde kalır


def adim_olayi_mi(o):
    return o.get("mod", "ortam") == "ortam" and (
        o.get("sfx") in _ADIM or any(e in _ADIM for e in olay_etiketleri(o)))


def adim_hazirla(video, olaylar, sure, uretici=None):
    """Adım/yürüyüş sahnelerinde 'rastgele döngü' yok: görüntüdeki gerçek ayak temas anlarını (kalkış/basma)
    bulur, adım sesini o anlara kilitler ve MMAudio yatağından çıkarır. İz (n örnek) ya da None döner.
    Güvenilir temas bulunamazsa/örnek üretilemezse None + GÖRÜNÜR uyarı: olaylara dokunulmaz, adım sesi
    eskisi gibi MMAudio'dan gelir (senkron garantisi yok, günlükte yazar)."""
    adimli = [o for o in olaylar if adim_olayi_mi(o)]
    if not adimli or not ADIM_SENKRON:
        return None
    import adim_senkron as AS
    t0 = time.time()
    temaslar, guven, fps = AS.adim_temaslari(video, sure)
    if not temaslar:
        uyar(f"adım temasları görüntüden çıkarılamadı (güven {guven:.2f}, taban {AS.GUVEN_TABAN:g}, "
             f"fps {fps}); adım sesi MMAudio'nun çıkarımına bırakıldı, adım-ses senkronu GARANTİ DEĞİL")
        return None
    sahne = sahne_olaylari(olaylar)
    sinir = sahne_sinirlari(sahne, sure) if sahne else None
    pencereler = []
    for o in adimli:
        if any(o is s for s in sahne):
            pencereler.append(sahne_araligi(sinir, next(j for j, s in enumerate(sahne) if s is o), sure))
        else:
            pencereler.append((0.0, sure))
    baglam = " ".join(o.get("sfx") or "" for o in olaylar)
    try:
        ur = uretici
        if ur is None:
            motorlar = [m for m in motor_sirasi() if m in METIN_MOTORLARI]
            if not motorlar:
                raise RuntimeError("adım örneği için kullanılabilir metin motoru yok")
            ur = MotorZinciri(motorlar)
        ornekler = []
        for j in range(3):
            x = _uret(ur, etiket_tarifi("footsteps", baglam), 3.0, 4000 + j, None, "footsteps", "nokta")
            if x is None or len(x) < SR // 10 or rms(x) < SES_TABAN_RMS:
                continue
            ornekler.append(AS.tek_adim(x))
        if not ornekler:
            raise RuntimeError("adım örneği üretilemedi (sessiz/boş çıktı)")
    except Exception as exc:
        uyar(f"adım örneği üretilemedi ({type(exc).__name__}: {str(exc)[:150]}); adım sesi MMAudio'nun "
             f"çıkarımına bırakıldı, adım-ses senkronu GARANTİ DEĞİL")
        return None
    iz, yazilan = AS.adim_izi(int(round(sure * SR)), temaslar, ornekler, pencereler)
    if len(yazilan) < AS.EN_AZ_ADIM:
        uyar(f"adım penceresinde yalnız {len(yazilan)} temas var; adım sesi MMAudio'ya bırakıldı")
        return None
    for o in adimli:
        o["adim_ayri"] = True
    basmalar = ", ".join("%.3f" % t["basma"] for t in yazilan)
    kalkislar = ", ".join("%.3f" % t["kalkis"] for t in yazilan)
    print(f"[sfx] ADIM_SENKRON: {len(yazilan)} temas, güven {guven:.2f}, {fps:g} fps, "
          f"{time.time() - t0:.1f} s | basma sn: {basmalar} | kalkış sn: {kalkislar}")
    return iz


# Sahne geçiş SFX'i (Faz K M5): çok sahneli Shorts'ta her sahne kesim anına kısa, yumuşak bir "whoosh".
# Üretici model gerekmez: tohumlu gürültü + tizleşerek kayan bant + kesmeye doğru yükselen zarf + soldan sağa (sıradaki
# kesmede sağdan sola) geçiş. Seviye konuşmanın RMS'ine göre GECIS_DB; konuşma yoksa sabit referans. Tek seferlik olay
# gibi kısılmaz. AudioSet dinleyicisi (AST) bunu 0,54 güvenle "whoosh" diye duyuyor; önceki 0,28 sn'lik mono ses 0,16'ydı.
GECIS_SN = 0.5
GECIS_TEPE = 0.8                # sesin en güçlü anı, sürenin payı olarak
GECIS_SON = 0.04                # kesmeden sonra kalan kuyruk (sn)
GECIS_DB = -12.0
GECIS_REF_RMS = 0.08


def gecis_sesi(sr=SR, sure=GECIS_SN, tohum=77):
    """Birim RMS'li yumuşak stereo geçiş sesi [sure*sr, 2]. Başı ve sonu sıfıra iner (tık yok); tohum tekse sağdan sola geçer."""
    n, pencere = int(round(sure * sr)), 1024
    g = np.random.RandomState(tohum).standard_normal(n + 2 * pencere)
    w = np.hanning(pencere + 1)[:pencere]
    f = np.maximum(np.fft.rfftfreq(pencere, 1 / sr), 20.0)
    y = np.zeros(len(g))
    for b in range(0, n + pencere, pencere // 4):
        t = np.clip((b - pencere / 2) / n / GECIS_TEPE, 0.0, 1.15)
        fc = 300.0 * (1600.0 / 300.0) ** min(t, 2 - t)      # 300 Hz -> 1,6 kHz -> tepeden sonra az iner
        suz = np.exp(-0.5 * np.log2(f / fc) ** 2) + 0.3 * (f < fc) * np.sqrt(f / fc)
        y[b:b + pencere] += np.fft.irfft(np.fft.rfft(g[b:b + pencere] * w) * suz, pencere) * w
    t = np.arange(n) / n
    zarf = np.where(t < GECIS_TEPE, np.expm1(3.2 * t / GECIS_TEPE) / np.expm1(3.2),
                    np.cos(np.pi / 2 * np.clip((t - GECIS_TEPE) / (1 - GECIS_TEPE), 0, 1)) ** 2)
    yer = np.clip(t / GECIS_TEPE, 0, 1)
    aci = np.pi / 2 * (0.18 + 0.64 * (1 - yer if tohum % 2 else yer))
    y = (y[pencere:pencere + n] * zarf)[:, None] * np.stack([np.cos(aci), np.sin(aci)], 1)
    return (y / (np.sqrt(np.mean(y ** 2)) or 1.0)).astype(np.float32)


def gecis_izi(ses, n, gecis_sn, konusma_var, sr=SR):
    """Her kesim anına (sn) geçiş sesini yerleştirir: ses kesmeye doğru yükselir, kesmeden GECIS_SON sonra biter; her kesmenin
    sesi başkadır. Seviye: konuşma RMS'i + GECIS_DB (konuşma yoksa GECIS_REF_RMS + GECIS_DB). Çıktı stereo [n, 2]."""
    iz = np.zeros((n, 2), np.float32)
    ref = rms(ses) if konusma_var else GECIS_REF_RMS
    hedef = ref * 10 ** (GECIS_DB / 20)
    for i, an in enumerate(sorted({round(float(a), 3) for a in gecis_sn if GECIS_SN <= float(a) < n / sr - 0.1})):
        w = gecis_sesi(sr, tohum=76 + i) * hedef
        bas = max(0, int(round((an + GECIS_SON - GECIS_SN) * sr)))
        m = min(len(w), n - bas)
        iz[bas:bas + m] += w[:m]
        print(f"[sfx] geçiş SFX {an:.2f} sn (whoosh {GECIS_SN:.2f} sn, {GECIS_DB:g} dB re konuşma)")
    return iz


def karistir(video, olaylar, out, uretici=None, mmaudio=None, denetle=None, kaynak=None,
             muzik_turu=None, muzik_uretici=None, gecis_sn=None):
    """video: sesin karıştırılacağı (teslim edilen) dosya. kaynak: MMAudio'ya koşullandırma olarak
    verilecek video; verilmezse video'nun kendisi. Büyütülmüş 4K çıktıyı koşullandırmaya vermek
    720p -> 4K -> 720p turu demekti: model büyütme ve NVENC artefaktlarından geçmiş görüntü görüyordu."""
    t_bas = time.time()
    sure = ffprobe_sure(video)
    if sure <= 0:
        raise SystemExit("[x] video süresi okunamadı")
    if kaynak and kaynak != video:
        k_sure = ffprobe_sure(kaynak)
        if k_sure <= 0 or abs(k_sure - sure) > 0.25:
            uyar(f"koşullandırma kaynağı kullanılamadı ({kaynak}: süre {k_sure:.2f} sn, video {sure:.2f} sn); "
                 f"teslim edilen video koşullandırma olarak kullanılıyor")
            kaynak = None
        else:
            print(f"[sfx] koşullandırma kaynağı: {os.path.basename(kaynak)} ({k_sure:.2f} sn, büyütme öncesi)")
    kosullandirma = kaynak or video
    n = int(round(sure * SR))
    ses = video_sesi(video, sure)
    konusma_var = rms(ses) > 1e-3
    efekt = np.zeros(n, np.float32)     # tek seferlik olaylar (kısılmaz)
    yatak = np.zeros(n, np.float32)     # arka plan (konuşma altında kısılır)
    # mmaudio: None -> kuruluysa kullan; False -> kullanma; çağrılabilir -> (video, olaylar, sure) -> dizi|None
    mmaudio_isteniyor = "mmaudio" in motor_sirasi()
    if mmaudio is None:
        mmaudio = mmaudio_uret if (uretici is None and mmaudio_hazir()) else False
        if not mmaudio and uretici is None and mmaudio_isteniyor and olaylar:
            uyar(f"MMAudio kurulu değil ({MMAUDIO_PY}); efektler yedek metin motoruyla üretiliyor")
    # denetle: None -> üretimde (enjekte motor yoksa) CLAP denetimi; False -> kapalı; çağrılabilir -> (x, olaylar)
    if denetle is None:
        denetle = ses_denetleyici() if (mmaudio is mmaudio_uret) else False
    adim_izi = adim_hazirla(video, olaylar, sure, uretici)
    muzik_ham = muzik_hazirla(muzik_turu, sure, muzik_uretici)
    v2a = None
    if mmaudio and olaylar:       # yalnız müzik istenmişse MMAudio'ya boş tarif gönderilmez
        import tempfile
        with tempfile.TemporaryDirectory(prefix="mmaudio_kaynak_") as _d:
            t_v2a = time.time()
            kaynak = mmaudio_kaynagi(kosullandirma, _d)
            sahne = sahne_olaylari(olaylar)
            if sahne:
                v2a = sahne_v2a(mmaudio, kaynak, olaylar, sahne, sure, denetle, _d)
            else:
                v2a = denetimli_v2a(mmaudio, kaynak, olaylar, sure, denetle)
                if v2a is not None and ses_sagligi_uyarisi("MMAudio yatağı", v2a):
                    v2a = None
            print(f"[sfx] TIMING sfx_mux: v2a={time.time() - t_v2a:.1f} s")
    if mmaudio and v2a is None and olaylar:
        uyar("MMAudio çalışmadı; efektler yedek metin motoruyla üretiliyor (günlükte neden yazıyor)")
    if v2a is not None:
        hafif = all(o.get("hafif") for o in olaylar if o.get("mod", "ortam") == "ortam") and \
            any(o.get("mod", "ortam") == "ortam" for o in olaylar)
        # tepe/RMS oranını koru: gök gürültüsü vuruşu ortamdan baskın kalsın, RMS hedefe çekilir
        yatak = yatak_rampalari(olcekle(v2a, arka_plan_hedefi(ses, konusma_var, hafif)))
        mekan = "iç mekân" if ic_mekan(olaylar) else "mekân açık/belirsiz"
        print(f"[sfx] MMAudio (videodan ses, {sure:.2f} sn, {mekan}): {mmaudio_tarifi(olaylar)}")
        olaylar_audioldm = []
    else:
        olaylar_audioldm = olaylar
        # enjekte üretici (testler) her zaman kullanılır; yoksa sırada bir metin motoru olmalı
        metin_motorlari = [m for m in motor_sirasi() if m in METIN_MOTORLARI]
        if olaylar and uretici is None and not metin_motorlari:
            raise SystemExit("[x] kullanılabilir ses motoru yok (MERT_SFX_MOTOR="
                             f"{os.environ.get('MERT_SFX_MOTOR', VARSAYILAN_MOTOR)!r}, MERT_SFX_TICARI="
                             f"{os.environ.get('MERT_SFX_TICARI', '0')!r}); efekt eklenmedi")
    if olaylar_audioldm and uretici is None:
        uretici = MotorZinciri(metin_motorlari)
    sahne = sahne_olaylari(olaylar_audioldm)
    sinir = sahne_sinirlari(sahne, sure) if sahne else None
    sahne_parcalari = {}
    for k, o in enumerate(olaylar_audioldm):
        if o.get("adim_ayri") and o["sfx"] in _ADIM:
            continue       # adım sesi temas anlarına kilitli ayrı izden geliyor, döngüyle üretilmez
        sfx, mod, hafif = o["sfx"], o.get("mod", "ortam"), bool(o.get("hafif"))
        metin = tarif(sfx, mod, hafif)
        if mod == "an":
            pencere = o.get("pencere") or [0.0, sure]
            kesim = bool(o.get("kesim"))
            an = parlama_ani(video, float(pencere[0]), float(pencere[1]), sure, kesim)
            if an is not None:
                kaynak = "parlama karesi"
            elif kesim:
                # olay, kendisini anlatan klibin ilk karesinden itibaren ekranda
                an, kaynak = float(pencere[0]), "olayın göründüğü klip başı"
            else:
                an, kaynak = (float(pencere[0]) + min(sure, float(pencere[1]))) / 2, "sahne ortası"
            # gök gürültüsü yakın düşen şimşekte parlamadan ~0.15 sn sonra duyulur
            an = min(max(0.0, an + (0.15 if sfx == "thunder" else 0.0)), sure - 0.1)
            x = _uret(uretici, metin, 5.0, 1000 + k, _AN_BANT.get(sfx), sfx, "nokta")
            kirp, vurus = vurus_bul(x)
            x = x[kirp:].copy()
            giris = min(len(x), int(0.03 * SR))  # kırpılan baştaki tık olmasın
            x[:giris] *= np.linspace(0, 1, giris, dtype=np.float32)
            x = x / (np.max(np.abs(x)) or 1.0) * (0.35 if hafif else 0.7)
            # asıl vuruş 'an'a denk gelsin (kırpma payı kadar önce başlar)
            bas = max(0, int(an * SR) - (vurus - kirp))
            m = min(len(x), n - bas)
            sonma = np.ones(m, np.float32)
            sonma[-min(m, SR // 4):] = np.linspace(1, 0, min(m, SR // 4))
            efekt[bas:bas + m] += x[:m] * sonma
            print(f"[sfx] {sfx} (an) {an:.2f} sn ({kaynak}): {metin}")
        elif any(o is s for s in sahne):
            i = next(j for j, s in enumerate(sahne) if s is o)
            a, b = sahne_araligi(sinir, i, sure)
            m = int(round((b - a) * SR))
            x = dongu(_uret(uretici, metin, b - a + 0.5, 2000 + k, _BANT.get(sfx), sfx, "ortam"), m)
            sahne_parcalari[i] = olcekle(x, arka_plan_hedefi(ses, konusma_var, hafif))
            print(f"[sfx] {sfx} (sahne {i + 1}/{len(sahne)}, {a:.2f}-{b:.2f} sn): {metin}")
        else:
            x = dongu(_uret(uretici, metin, sure + 0.5, 2000 + k, _BANT.get(sfx), sfx, "ortam"), n)
            yatak += yatak_rampalari(olcekle(x, arka_plan_hedefi(ses, konusma_var, hafif)))
            print(f"[sfx] {sfx} (ortam, {'hafif' if hafif else 'normal'}): {metin}")
    if sahne_parcalari:
        # Eksik sahne: yalnız ayrı izdeki adım sesi vardı, yatağı sessiz kalır
        yatak += yatak_rampalari(sahne_birlestir([sahne_parcalari.get(i, np.zeros(1, np.float32)) for i in range(len(sahne))], sinir, n))
    if gecis_sn:
        efekt = efekt + gecis_izi(ses, n, gecis_sn, konusma_var).sum(1) / np.sqrt(2)
    t_mux = time.time()
    mix = ses + efekt + yatak * ducking_kazanci(ses, n)
    muzik_ref = None
    if muzik_ham is not None:
        muzik_ref = muzik_izi(ses, n, konusma_var, muzik_ham)
        mix = mix + muzik_ref
    if adim_izi is not None:
        ref = rms(mix)
        tepe = float(np.max(np.abs(adim_izi))) or 1.0
        hedef_tepe = min(tepe, 0.3)
        if ref > 1e-4:
            hedef_tepe = min(tepe, ref * 10 ** (ADIM_TEPE_ARTI_DB / 20))
            # doğrusal kazancın tepe tavanına (TAVAN_DBTP) çarpmayacağı en yüksek adım tepesi: aksi halde
            # yayın seviyesi dinamik loudnorm'a düşer ve konuşma altındaki kısmayı eziyordu
            olcum = ses_olc(mix)
            if olcum is not None:
                izin = 10 ** ((TAVAN_DBTP - (HEDEF_LUFS - olcum[0])) / 20) - float(np.max(np.abs(mix)))
                hedef_tepe = min(hedef_tepe, max(izin, ref * 10 ** (ADIM_TEPE_ASGARI_DB / 20)))
        print(f"[sfx] adım izi tepesi {tepe:.2f} -> {hedef_tepe:.3f} (adımsız karışım rms {ref:.4f}), "
              f"konuşma altında {ADIM_DUCK_DB:g} dB")
        mix = mix + adim_izi * (hedef_tepe / tepe) * ducking_kazanci(ses, n, azalt_db=ADIM_DUCK_DB)
    mix, af = yayin_seviyesi(mix)
    # karışım ffmpeg'e ham float olarak verilir (soundfile bağımlılığı yok, ara dosya yok)
    bas_pts = video_baslangici(video)
    if bas_pts:
        print(f"[sfx] \u26a0 video akışı {bas_pts:.3f} sn'den başlıyor (edit list / B-frame kayması); "
              "ses 0'dan hizalanıyor")
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", video,
                        "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0",
                        "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", *ses_filtresi(af), "-ac", "1", "-c:a", "aac", "-b:a", "192k",
                        "-ar", str(SR), "-t", f"{sure:.3f}", "-movflags", "+faststart", out],
                       input=mix.astype(np.float32).tobytes(), capture_output=True)
    r.stderr = r.stderr.decode(errors="replace")
    if r.returncode != 0:
        raise SystemExit(f"[x] ffmpeg: {r.stderr[-300:]}")
    if muzik_turu:
        muzik_dogrula_bildir(out, muzik_ref, muzik_turu)
    motor = "MMAudio" if v2a is not None else \
        ("+".join(getattr(uretici, "kullanilan", None) or []) or "metin motoru")
    print(f"[sfx] tamam: {out}  ({len(olaylar)} efekt, {motor}, ducking {DUCK_DB:.0f} dB, {sure:.2f} sn)")
    print(f"[sfx] TIMING sfx_mux: mux={time.time() - t_mux:.1f} s | toplam={time.time() - t_bas:.1f} s")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--video", required=True)
    p.add_argument("--olaylar", required=True, help="JSON liste")
    p.add_argument("--out", required=True)
    p.add_argument("--kaynak", default=None, help="MMAudio koşullandırma videosu (büyütme öncesi kopya)")
    p.add_argument("--muzik-turu", default=None, help="fon müziği türü (komik_neseli, sinematik_epik, "
                                                      "gerilim_gizem, sakin_ambiyans); boşsa müzik yok")
    p.add_argument("--gecis", default=None, help="sahne kesim anları (sn, virgülle): her birine hafif geçiş SFX'i konur")
    a = p.parse_args()
    olaylar = json.loads(a.olaylar)
    gecis = [float(v) for v in a.gecis.split(",") if v.strip()] if a.gecis else None
    if not olaylar and not a.muzik_turu and not gecis:
        raise SystemExit("[x] olay yok")
    karistir(a.video, olaylar, a.out, kaynak=a.kaynak, muzik_turu=a.muzik_turu, gecis_sn=gecis)


if __name__ == "__main__":
    sys.exit(main())
