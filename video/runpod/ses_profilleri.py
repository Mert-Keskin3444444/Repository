#!/usr/bin/env python3
"""Ses profilleri: mevcut VoxCPM2 klon yolunu BOZMADAN ses çeşitliliği (ince/kalın, akıcı, huzurlu, ASMR).

Tasarım ilkesi — "varsayılan yol birebir aynı kalır":
  * Profil verilmezse tts.py hiçbir şeyi farklı yapmaz (aynı referans, aynı cfg/adım/ara, DSP yok).
  * Profil, VoxCPM2'nin ZATEN kullandığı üç düğmeyle çalışır: referans ses (tını), stil talimatı
    "(…)metin" (hız/duygu/ton) ve cfg/adım/ara. Model, ağırlık ya da üretim kodu değişmez.
  * Profil sesi parça parça kaymasın diye HER profil sabit bir referansa bağlanır:
      - yontem="ref": mevcut erkek.wav / kadin.wav referansı, gerekiyorsa ±4 yarım tonu aşmayan perde
        kaydırmasıyla (sesler/profiller/<ad>.wav, önbellekli) — ince/kalın tını.
      - yontem="tasarim": VoxCPM2 "voice design" ile tariften (referanssız) SABİT tohumla BİR kez
        kısa bir referans üretilir, diske kilitlenir; sonraki tüm parçalar/videolar onu klonlar.
  * ASMR/huzurlu profillerinde isteğe bağlı yumuşak son işlem (asmr_isle): 70 Hz altı kesme, sibilan
    (5-9 kHz) dinamik yumuşatma, hafif tiz rafı ve yavaş 2:1 sıkıştırma; çıkış ÖNCEKİ yüksekliğe
    (LUFS) eşitlenir, böylece aşağı akış miksi (ducking/LUFS hedefi) aynı seviyeyi görür.

Komutlar:
  python ses_profilleri.py liste
  python ses_profilleri.py olc a.wav b.wav ...           # LUFS, tepe, F0 medyanı, spektral merkez, tiz oranı
  python ses_profilleri.py ornekler --out /workspace/outputs/ses_profilleri_ab/
        # Varsayılan (profilsiz) + her profil aynı metinle üretilir, rapor.json + RAPOR.md yazılır.
        # Regresyon kanıtı: "varsayilan" satırı bugünkü yolla birebir aynı komuttur.
  /workspace/envs/voxcpm/bin/python ses_profilleri.py ornekler --uzun --out /workspace/outputs/ses_profilleri_ab_uzun/
        # Çok parçalı metin: doğal birleştirmenin parça arası etkisi (durak std/maks) burada ölçülür.

Bağımlılık: yalnız numpy (CI'da sınanır). Perde kaydırma librosa ister (voxcpm ortamında var).
"""
from __future__ import annotations

import argparse
import dataclasses
import inspect
import json
import os
import subprocess
import sys
import unicodedata

import numpy as np

PERDE_SINIR = 4.0          # ±yarım ton; ötesinde faz-vokoder izi klona taşınır (kalite koruması)
TASARIM_TOHUM = 1234       # tasarım referansı hep aynı tohumla üretilir (profil sesi sabit kalsın)
TASARIM_METNI = ("Merhaba, bugün size kısa ve sakin bir hikâye anlatacağım. "
                 "Arkanıza yaslanın, derin bir nefes alın ve dinlemeye hazır olun.")


@dataclasses.dataclass(frozen=True)
class SesProfili:
    ad: str
    etiket: str                  # arayüzde görünen Türkçe ad
    taban: str                   # "erkek" | "kadin" — sesler/ altındaki mevcut referans
    stil: str                    # VoxCPM2 stil talimatı (İngilizce: config.EMOTION_STIL ile aynı dil)
    tasarim: str                 # yontem="tasarim" için ses tarifi
    perde: float = 0.0           # yontem="ref" için referans perde kaydırması (yarım ton)
    cfg: float | None = None     # None: tts.py varsayılanı (2.0)
    adim: int | None = None      # None: tts.py varsayılanı (voxcpm2=10)
    ara: float | None = None     # None: tts.py varsayılanı (0.25 sn)
    dsp: str | None = None       # None | "asmr"
    stil_kilit: bool = False     # True: kullanıcı/duygu stili eklenmez (ör. ASMR'ye "angry" karışmasın)
    dogal: bool = True           # dogal_birlestir: kırpılmış parçalar + noktalamaya göre ara (ara = GERÇEK sessizlik)
    yontem: str = "ref"          # varsayılan kaynak: "ref" | "tasarim"


PROFILLER: dict[str, SesProfili] = {p.ad: p for p in [
    SesProfili("kalin_erkek", "Kalın erkek", "erkek",
               "deep, low-pitched and resonant male voice, calm and clear",
               "A middle-aged man with a deep, low and resonant voice, calm and clear", perde=-2.5),
    SesProfili("ince_erkek", "İnce erkek", "erkek",
               "light, higher-pitched young male voice, clear and friendly",
               "A young man with a light, slightly high-pitched, clear and friendly voice", perde=2.5),
    SesProfili("kalin_kadin", "Kalın kadın", "kadin",
               "warm, low and husky mature female voice, calm and clear",
               "A mature woman with a warm, low and slightly husky voice, calm and clear", perde=-2.0),
    SesProfili("ince_kadin", "İnce kadın", "kadin",
               "bright, light and higher-pitched young female voice, clear",
               "A young woman with a bright, light and higher-pitched clear voice", perde=2.0),
    SesProfili("akici_kadin", "Akıcı kadın", "kadin",
               "fluent, smooth and natural female voice, warm conversational intonation like a real person talking, "
               "steady pace, connected phrasing without hesitation",
               "A young woman with a smooth, fluent and natural voice, steady and confident",
               cfg=1.8, ara=0.3),
    SesProfili("akici_erkek", "Akıcı erkek", "erkek",
               "fluent, smooth and natural male voice, warm conversational intonation like a real person talking, "
               "steady pace, connected phrasing without hesitation",
               "A young man with a smooth, fluent and natural voice, steady and confident",
               cfg=1.8, ara=0.3),
    SesProfili("huzurlu_kadin", "Huzurlu anlatıcı (kadın)", "kadin",
               "very calm, peaceful and steady female narrator, slow even pace, soft and warm",
               "A woman with a very calm, peaceful, soft and warm narrator voice, slow and steady",
               cfg=1.8, adim=12, ara=0.5, stil_kilit=True),
    SesProfili("huzurlu_erkek", "Huzurlu anlatıcı (erkek)", "erkek",
               "very calm, peaceful and steady male narrator, slow even pace, soft and warm",
               "A man with a very calm, peaceful, soft and warm narrator voice, slow and steady",
               cfg=1.8, adim=12, ara=0.5, stil_kilit=True),
    SesProfili("asmr_kadin", "ASMR (kadın)", "kadin",
               "soft-spoken ASMR, gentle and quiet close-mic voice, slow, relaxing, stable and soothing",
               "A young woman speaking softly and gently in a quiet, intimate ASMR style, slow and soothing",
               cfg=1.8, adim=12, ara=0.6, dsp="asmr", stil_kilit=True),
    SesProfili("asmr_erkek", "ASMR (erkek)", "erkek",
               "soft-spoken ASMR, gentle and quiet close-mic voice, slow, relaxing, stable and soothing",
               "A man speaking softly and gently in a quiet, intimate ASMR style, slow and soothing",
               cfg=1.8, adim=12, ara=0.6, dsp="asmr", stil_kilit=True),
    # Faz K M6: komedi/Shorts anlatıcısı. Canlı, tempolu, vurgulu; cfg biraz yüksek (daha ifadeli), ara kısa (nefes
    # payı küçük: kısa videoda tempo). stil_kilit=False: duygu stili (excited/…) üstüne eklenebilir.
    SesProfili("enerjik_erkek", "Enerjik komedi anlatıcı (erkek)", "erkek",
               "energetic, lively and upbeat comedic male narrator, fast-paced with expressive emphasis and playful "
               "intonation, like a viral short-video storyteller, punchy delivery, smiling voice",
               "A young man with an energetic, lively and playful comedic storyteller voice, upbeat and expressive",
               perde=1.0, cfg=2.2, ara=0.15),
    SesProfili("enerjik_kadin", "Enerjik komedi anlatıcı (kadın)", "kadin",
               "energetic, lively and upbeat comedic female narrator, fast-paced with expressive emphasis and playful "
               "intonation, like a viral short-video storyteller, punchy delivery, smiling voice",
               "A young woman with an energetic, lively and playful comedic storyteller voice, upbeat and expressive",
               perde=1.0, cfg=2.2, ara=0.15),
]}

YONTEMLER = ("ref", "tasarim")


def _sade(s: str) -> str:
    s = s.strip().lower().replace("ı", "i").replace(" ", "_").replace("-", "_")
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def profil_al(ad: str | None) -> SesProfili | None:
    """None/""/"yok"/"varsayilan" -> None (bugünkü yol). Bilinmeyen ad ValueError (sessiz düşüş yok)."""
    if ad is None:
        return None
    a = _sade(ad)
    if a in ("", "yok", "varsayilan", "none", "default"):
        return None
    if a not in PROFILLER:
        raise ValueError(f"bilinmeyen ses profili '{ad}'. Geçerli: {', '.join(PROFILLER)}")
    return PROFILLER[a]


def stil_birlestir(profil: SesProfili, stil: str | None) -> str:
    """Profil stili önce gelir; kilitli değilse ek (duygu/kullanıcı) stili virgülle eklenir."""
    if profil.stil_kilit or not stil:
        return profil.stil
    return f"{profil.stil}, {stil}"


# ---------------------------------------------------------------------------
# Referans: mevcut dosyadan perde kaydırma ya da tasarım kilidi
# ---------------------------------------------------------------------------
def _profil_klasoru(ses_klasoru: str) -> str:
    return os.path.join(ses_klasoru, "profiller")


def taban_referans(profil: SesProfili, ses_klasoru: str) -> str:
    yol = os.path.join(ses_klasoru, profil.taban + ".wav")
    if not os.path.isfile(yol):
        raise FileNotFoundError(f"'{profil.ad}' profilinin taban referansı yok: {yol}")
    return yol


def perde_kaydir(y: np.ndarray, sr: int, yari_ton: float) -> np.ndarray:
    import librosa  # voxcpm ortamında kurulu; yalnız perde gerektiğinde yüklenir
    if abs(yari_ton) > PERDE_SINIR:
        raise ValueError(f"perde {yari_ton} yarım ton sınırı (±{PERDE_SINIR}) aşıyor")
    z = librosa.effects.pitch_shift(y.astype(np.float32), sr=sr, n_steps=float(yari_ton))
    # Seviye korunur: klonlanan referansın yüksekliği değişmesin
    z = z * (np.sqrt(np.mean(y ** 2)) / (np.sqrt(np.mean(z ** 2)) + 1e-9))
    return np.clip(z, -0.98, 0.98).astype(np.float32)


def _guncel(hedef: str, kaynak: str) -> bool:
    return os.path.isfile(hedef) and os.path.getmtime(hedef) >= os.path.getmtime(kaynak)


def ref_referansi(profil: SesProfili, ses_klasoru: str, kaydirici=perde_kaydir) -> str:
    """yontem="ref": perde 0 ise taban dosya aynen; değilse önbellekli kaydırılmış kopya."""
    taban = taban_referans(profil, ses_klasoru)
    if not profil.perde:
        return taban
    hedef = os.path.join(_profil_klasoru(ses_klasoru), f"{profil.ad}.wav")
    if _guncel(hedef, taban):
        return hedef
    import soundfile as sf
    y, sr = sf.read(taban, dtype="float32", always_2d=False)
    if y.ndim > 1:
        y = y.mean(axis=1)
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    gecici = hedef + ".tmp.wav"
    sf.write(gecici, kaydirici(y, sr, profil.perde), sr)
    os.replace(gecici, hedef)   # yarım yazılmış dosya önbellekte kalmasın
    print(f"[profil] {profil.ad}: referans {profil.perde:+.1f} yarım ton kaydırıldı -> {hedef}")
    return hedef


def tasarim_yolu(profil: SesProfili, ses_klasoru: str) -> str:
    return os.path.join(_profil_klasoru(ses_klasoru), f"{profil.ad}_tasarim.wav")


def _destekli(fn, kw: dict) -> dict:
    """Kurulu voxcpm sürümünün generate() imzasında olmayan argümanları (ör. eski sürümde seed) atar."""
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return kw
    if any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values()):
        return kw
    return {k: v for k, v in kw.items() if k in params}


def _tohumla(tohum: int) -> None:
    import random
    random.seed(tohum)
    np.random.seed(tohum)
    try:
        import torch
        torch.manual_seed(tohum)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(tohum)
    except ImportError:
        pass


# Tasarım referansı kalite kapısı (14 Ara pod A/B'si): ince erkek tasarımı F0 201 Hz ile kadın aralığına
# kaçtı, kalın kadın tasarımından klonlanan ses 0,92 sn duraklar ve 67 sn'lik (ref yolunda ~40 sn) çıktı
# verdi. Model tarifi her tohumda farklı yorumluyor; kapıdan geçmeyen referans KİLİTLENMEZ.
F0_ARALIK = {"erkek": (70.0, 165.0), "kadin": (150.0, 330.0)}   # konuşma F0 medyanı (Hz)
TASARIM_SURE = (4.0, 14.0)            # TASARIM_METNI (~37 hece) için makul okuma süresi (sn)
TASARIM_DURAK_MAKS = 0.7              # referanstaki en uzun iç durak (sn); uzun duraklar klona taşınıyor
TASARIM_DENEME = 3                    # TASARIM_TOHUM, +1, +2


class TasarimReddedildi(RuntimeError):
    """Hiçbir tohum kalite kapısından geçmedi; çağıran ref yöntemine düşmeli."""


def tasarim_denetle(wav: np.ndarray, sr: int, profil: SesProfili) -> str | None:
    """Tasarım referansını denetler; sorun varsa Türkçe sebep, yoksa None."""
    wav = np.asarray(wav, dtype=np.float64)
    if wav.size == 0 or not np.all(np.isfinite(wav)) or float(np.sqrt(np.mean(wav ** 2))) < 1e-3:
        return "boş/sessiz ya da geçersiz örnek"
    sure = len(wav) / sr
    if not TASARIM_SURE[0] <= sure <= TASARIM_SURE[1]:
        return f"süre {sure:.1f} sn ({TASARIM_SURE[0]:.0f}-{TASARIM_SURE[1]:.0f} dışında)"
    f0 = _f0_medyan(wav, sr)
    alt, ust = F0_ARALIK[profil.taban]
    if not np.isfinite(f0) or not alt <= f0 <= ust:
        return f"F0 medyanı {f0:.0f} Hz ({profil.taban} aralığı {alt:.0f}-{ust:.0f} Hz dışında)"
    d = duraksama_olc(wav, sr)
    if d.get("durak_maks_sn", 0.0) > TASARIM_DURAK_MAKS:
        return f"en uzun durak {d['durak_maks_sn']:.2f} sn (> {TASARIM_DURAK_MAKS} sn)"
    return None


def _tasarim_uret(model, profil: SesProfili, tohum: int):
    kw = _destekli(model.generate, dict(text=f"({profil.tasarim}){TASARIM_METNI}", cfg_value=2.0,
                                       inference_timesteps=10, seed=tohum, retry_badcase=True))
    try:
        return model.generate(**kw)
    except TypeError as e:
        # Pod'daki voxcpm: generate(**kwargs) imzası seed'i kabul ediyor görünüp iç _generate()'e
        # geçirince TypeError veriyor (14 Ara pod A/B'si). Tohumu torch'a verip seed'siz tekrar dene.
        if "seed" not in str(e) or "seed" not in kw:
            raise
        kw.pop("seed")
        _tohumla(tohum)
        return model.generate(**kw)


def tasarim_onbellek_gecerli(yol: str, profil: SesProfili) -> bool:
    """Diskteki kilitli tasarım referansı kapıdan geçiyor mu? Kapı öncesi kilitlenmiş kötü dosyalar
    (ör. 14 Ara'daki 201 Hz ince erkek) böylece kendiliğinden yenilenir."""
    if not os.path.isfile(yol):
        return False
    try:
        import soundfile as sf
        y, sr = sf.read(yol, dtype="float32", always_2d=False)
    except Exception as e:   # okunamayan dosya da geçersiz: yeniden üretilsin, sessizce kullanılmasın
        print(f"[profil] {profil.ad}: kilitli tasarım okunamadı ({type(e).__name__}); yenilenecek", file=sys.stderr)
        return False
    if y.ndim > 1:
        y = y.mean(axis=1)
    sebep = tasarim_denetle(y, sr, profil)
    if sebep:
        print(f"[profil] {profil.ad}: kilitli tasarım referansı kapıdan geçmiyor ({sebep}); yenilenecek",
              file=sys.stderr)
    return sebep is None


def tasarim_referansi_uret(model, profil: SesProfili, ses_klasoru: str, sr: int) -> str:
    """VoxCPM2 voice design: tariften referans üretir, KALİTE KAPISINDAN geçeni diske kilitler.
    Tohumlar sırayla denenir (TASARIM_DENEME); hiçbiri geçmezse TasarimReddedildi (çağıran ref'e düşer).
    Sonraki çağrılar geçerli kilidi yeniden kullanır (profil sesi videodan videoya aynı kalır)."""
    hedef = tasarim_yolu(profil, ses_klasoru)
    if tasarim_onbellek_gecerli(hedef, profil):
        return hedef
    import soundfile as sf
    sebepler = []
    for k in range(TASARIM_DENEME):
        tohum = TASARIM_TOHUM + k
        wav = np.asarray(_tasarim_uret(model, profil, tohum), dtype=np.float32)
        sebep = tasarim_denetle(wav, sr, profil)
        if sebep:
            sebepler.append(f"tohum {tohum}: {sebep}")
            print(f"[profil] {profil.ad}: tasarım reddedildi ({sebepler[-1]})", file=sys.stderr)
            continue
        sure = len(wav) / sr
        wav = wav * (10 ** (-20 / 20) / (np.sqrt(np.mean(wav ** 2)) + 1e-9))   # tts.referansi_hazirla ile aynı -20 dBFS
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        gecici = hedef + ".tmp.wav"
        sf.write(gecici, np.clip(wav, -0.98, 0.98), sr)
        os.replace(gecici, hedef)
        with open(hedef[:-4] + ".txt", "w", encoding="utf-8") as f:
            f.write(TASARIM_METNI)
        print(f"[profil] {profil.ad}: tasarım referansı kilitlendi (tohum {tohum}, {sure:.1f} sn) -> {hedef}")
        return hedef
    raise TasarimReddedildi(f"'{profil.ad}' tasarımı {TASARIM_DENEME} tohumda da kapıdan geçmedi: "
                            + "; ".join(sebepler))


def tasarim_metni(ref_yolu: str) -> str | None:
    """Kilitli tasarım referansının birebir metni ("tam klon" için prompt_text)."""
    txt = ref_yolu[:-4] + ".txt"
    return open(txt, encoding="utf-8").read().strip() if os.path.isfile(txt) else None


# ---------------------------------------------------------------------------
# Son işlem (yalnız dsp="asmr" profillerinde) — saf numpy STFT
# ---------------------------------------------------------------------------
def _stft(x, n, h):
    w = np.sqrt(np.hanning(n + 1)[:-1]).astype(np.float64)    # √Hann analiz+sentez = %50'de tam geri çatım
    pad = np.concatenate([np.zeros(n), x, np.zeros(n + h)])
    kare = 1 + (len(pad) - n) // h
    idx = np.arange(n)[None, :] + h * np.arange(kare)[:, None]
    return np.fft.rfft(pad[idx] * w, axis=1), w, len(pad)


def _istft(S, w, n, h, uzunluk, cikti_len):
    kareler = np.fft.irfft(S, n=n, axis=1) * w
    y = np.zeros(uzunluk)
    for i, k in enumerate(kareler):
        y[i * h:i * h + n] += k
    return y[n:n + cikti_len]


def yukseklik_lufs(x: np.ndarray, sr: int) -> float:
    """ITU-R BS.1770-4 entegre yükseklik (mono, K-ağırlık + 400 ms kapılı). Saf numpy, FFT ile filtre."""
    x = np.asarray(x, dtype=np.float64)
    if x.size < sr * 0.4:
        return float("-inf")
    # K-ağırlık eğrisi (yüksek raf + RLB yüksek geçiren) büyüklük yanıtı; faz enerjiyi değiştirmez
    f = np.fft.rfftfreq(len(x), 1 / sr)
    s = 1j * 2 * np.pi * np.maximum(f, 1e-3)
    f0, q, g = 1681.974450955533, 0.7071752369554196, 3.999843853973347
    w0 = 2 * np.pi * f0
    raf = (10 ** (g / 20) * s ** 2 + np.sqrt(10 ** (g / 20)) * w0 / q * s + w0 ** 2) / (s ** 2 + w0 / q * s + w0 ** 2)
    w1 = 2 * np.pi * 38.13547087602444
    hp = s ** 2 / (s ** 2 + w1 / 0.5003270373238773 * s + w1 ** 2)
    y = np.fft.irfft(np.fft.rfft(x) * np.abs(raf * hp), n=len(x))
    blok, adim = int(0.4 * sr), int(0.1 * sr)
    z = np.array([np.mean(y[i:i + blok] ** 2) for i in range(0, len(y) - blok + 1, adim)])
    z = z[z > 10 ** ((-70 + 0.691) / 10)]                       # mutlak kapı -70 LUFS
    if not z.size:
        return float("-inf")
    z = z[z > np.mean(z) * 10 ** (-10 / 10)]                    # göreli kapı -10 LU
    return float(-0.691 + 10 * np.log10(np.mean(z)))


def asmr_isle(x: np.ndarray, sr: int) -> np.ndarray:
    """Yumuşak ASMR son işlemi. Ses değişmez (perde/tını yok), sadece sert kenarlar yumuşar:
    70 Hz altı uğultu kesme, 5-9 kHz sibilan dinamik bastırma (en çok -6 dB), 10 kHz üstü -3 dB raf,
    yavaş 2:1 sıkıştırma (tepeler düzleşir = 'sabit/stabil' algı). Çıkış giriş LUFS'una eşitlenir."""
    x = np.asarray(x, dtype=np.float64)
    if x.size < sr // 10 or not np.any(x):
        return x.astype(np.float32)
    n = 2048 if sr >= 32000 else 1024
    h = n // 2
    S, w, L = _stft(x, n, h)
    f = np.fft.rfftfreq(n, 1 / sr)
    statik = np.ones_like(f)
    statik[f < 70] = (f[f < 70] / 70.0) ** 2                       # yumuşak alçak kesme
    raf = f > 10000
    statik[raf] = 10 ** (-3 / 20)
    S = S * statik
    # Sibilan dinamik: bant enerjisi tüm enerjinin %35'ini aşan karelerde bant kısılır
    bant = (f >= 5000) & (f <= 9000)
    if bant.any():
        e_bant = np.sum(np.abs(S[:, bant]) ** 2, axis=1)
        e_top = np.sum(np.abs(S) ** 2, axis=1) + 1e-12
        oran = e_bant / e_top
        kis = np.clip((oran - 0.35) / 0.35, 0, 1) * 6.0          # 0..6 dB
        kis = np.convolve(kis, np.ones(3) / 3, mode="same")       # kare arası pompalama olmasın
        S[:, bant] *= (10 ** (-kis / 20))[:, None]
    y = _istft(S, w, n, h, L, len(x))
    # Yavaş 2:1 sıkıştırıcı (eşik: 90. yüzdelik RMS'in 6 dB altı), 30 ms atak / 300 ms bırakma
    pen = max(1, int(0.01 * sr))
    k = len(y) // pen
    if k > 4:
        rms = np.sqrt(np.mean(y[:k * pen].reshape(k, pen) ** 2, axis=1) + 1e-12)
        db = 20 * np.log10(rms)
        esik = np.percentile(db, 90) - 6
        hedef_kazanc = np.minimum(0.0, -(db - esik) / 2.0)        # 2:1
        g = np.empty_like(hedef_kazanc)
        a_atak, a_birak = np.exp(-1 / 3.0), np.exp(-1 / 30.0)     # 10 ms adımlarla 30/300 ms
        cur = 0.0
        for i, t in enumerate(hedef_kazanc):
            a = a_atak if t < cur else a_birak
            cur = a * cur + (1 - a) * t
            g[i] = cur
        kazanc = np.interp(np.arange(len(y)), np.arange(k) * pen + pen / 2, 10 ** (g / 20))
        y = y * kazanc
    once, sonra = yukseklik_lufs(x, sr), yukseklik_lufs(y, sr)
    if np.isfinite(once) and np.isfinite(sonra):
        y = y * 10 ** ((once - sonra) / 20)
    tepe = float(np.max(np.abs(y))) or 1.0
    if tepe > 0.95:
        y = y * (0.95 / tepe)
    return y.astype(np.float32)


DSP = {"asmr": asmr_isle}


def son_islem(profil: SesProfili | None, wav: np.ndarray, sr: int) -> np.ndarray:
    if profil is None or not profil.dsp:
        return wav
    return DSP[profil.dsp](wav, sr)


# ---------------------------------------------------------------------------
# Doğal birleştirme: parça sınırlarında sert kesik / düzensiz boşluk olmasın
# ---------------------------------------------------------------------------
KENAR_PAY_SN = 0.03       # kırpmada konuşmanın önünde/arkasında bırakılan pay (nefes/ünsüz kuyruğu kesilmesin)
YUMUSAK_SN = 0.015        # parça kenarlarında yükseltilmiş kosinüs geçişi (tık/kesik sesi olmasın)
DURAK_KATSAYI = {"son": 1.0, "virgul": 0.6, "yok": 0.5}   # noktalama -> ara çarpanı


def parca_kirp(x: np.ndarray, sr: int, esik_db: float = -45.0, on_pay_sn: float = KENAR_PAY_SN) -> np.ndarray:
    """Parçanın baş/son sessizliğini (tepeye göre esik_db altı) kırpar; önde on_pay_sn, arkada KENAR_PAY_SN bırakır.
    VoxCPM parçaları farklı uzunlukta sessizlikle başlayıp bitebiliyor: kırpılmazsa cümle arası
    boşluklar düzensizleşir (yapay duraksama)."""
    x = np.asarray(x, dtype=np.float32)
    if not x.size or not np.any(x):
        return x
    pen = max(1, int(0.01 * sr))
    k = len(x) // pen
    if k < 3:
        return x
    rms = np.sqrt(np.mean(x[:k * pen].reshape(k, pen).astype(np.float64) ** 2, axis=1) + 1e-12)
    aktif = np.where(20 * np.log10(rms / (rms.max() + 1e-12)) > esik_db)[0]
    if not aktif.size:
        return x
    pay = int(KENAR_PAY_SN * sr)
    bas = max(0, aktif[0] * pen - int(on_pay_sn * sr))
    son = min(len(x), (aktif[-1] + 1) * pen + pay)
    return x[bas:son]


def _durak_turu(metin: str) -> str:
    m = (metin or "").rstrip().rstrip("\"')»”")
    if m.endswith((".", "!", "?", "…")):
        return "son"
    if m.endswith((",", ";", ":")):
        return "virgul"
    return "yok"


def dogal_birlestir(parcalar: list, metinler: list, sr: int, ara: float) -> np.ndarray:
    """Parçaları kırpar, kenarlarını YUMUSAK_SN ile yumuşatır ve noktalamaya göre ara koyar:
    cümle sonu = ara, virgül = 0,6×ara, noktalamasız kesik = 0,5×ara. Böylece her cümle arası aynı
    uzunlukta olur ve virgülde nefes kadar durulur (sabit 'ara' + ham parça yerine)."""
    if not parcalar:
        return np.zeros(0, dtype=np.float32)
    yum = max(1, int(YUMUSAK_SN * sr))
    rampa = (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, yum))).astype(np.float32)
    cikti = []
    for i, (p, m) in enumerate(zip(parcalar, metinler)):
        p = parca_kirp(p, sr).copy()
        if len(p) > 2 * yum:
            p[:yum] *= rampa
            p[-yum:] *= rampa[::-1]
        cikti.append(p)
        if i < len(parcalar) - 1:
            cikti.append(np.zeros(int(sr * ara * DURAK_KATSAYI[_durak_turu(m)]), dtype=np.float32))
    return np.concatenate(cikti).astype(np.float32)


def duraksama_olc(x: np.ndarray, sr: int, metin: str | None = None) -> dict:
    """Konuşma içi duraksamalar (>=120 ms, tepeye göre -40 dB altı) ve konuşma hızı.
    hece_sn: Türkçede hece sayısı = ünlü sayısı; yalnız aktif konuşma süresine bölünür."""
    x = np.asarray(x, dtype=np.float64)
    pen = max(1, int(0.01 * sr))
    k = len(x) // pen
    if k < 3:
        return {}
    rms = np.sqrt(np.mean(x[:k * pen].reshape(k, pen) ** 2, axis=1) + 1e-12)
    aktif = 20 * np.log10(rms / (rms.max() + 1e-12)) > -40
    idx = np.where(aktif)[0]
    if not idx.size:
        return {}
    ic = aktif[idx[0]:idx[-1] + 1]
    duraklar, say = [], 0
    for a in ic:
        if not a:
            say += 1
        else:
            if say >= 12:
                duraklar.append(say / 100)
            say = 0
    konusma_sn = float(np.sum(ic)) / 100
    r = {"durak_sayisi": len(duraklar),
         "durak_ort_sn": round(float(np.mean(duraklar)), 3) if duraklar else 0.0,
         "durak_maks_sn": round(float(np.max(duraklar)), 3) if duraklar else 0.0,
         "durak_std_sn": round(float(np.std(duraklar)), 3) if duraklar else 0.0,
         "konusma_sn": round(konusma_sn, 2)}
    if metin:
        hece = sum(ch in "aeıioöuüâîûAEIİOÖUÜ" for ch in metin)
        r["hece_sn"] = round(hece / konusma_sn, 2) if konusma_sn else 0.0
    return r


# ---------------------------------------------------------------------------
# Ölçüm (regresyon kanıtı)
# ---------------------------------------------------------------------------
def f0_izi(x, sr) -> np.ndarray:
    """Sesli karelerin F0'ı (otokorelasyon, 60-500 Hz)."""
    n = int(0.04 * sr)
    h = n // 2
    lo, hi = int(sr / 500), int(sr / 60)
    esik = np.percentile(np.abs(x), 90) * 0.1
    f0 = []
    for i in range(0, len(x) - n, h):
        k = x[i:i + n] - np.mean(x[i:i + n])
        if np.sqrt(np.mean(k ** 2)) < esik:
            continue
        ac = np.fft.irfft(np.abs(np.fft.rfft(k, 2 * n)) ** 2)[:n]
        if ac[0] <= 0:
            continue
        seg = ac[lo:hi]
        j = int(np.argmax(seg))
        if seg[j] / ac[0] > 0.45:
            f0.append(sr / (lo + j))
    return np.array(f0)


def _f0_medyan(x, sr):
    f0 = f0_izi(x, sr)
    return float(np.median(f0)) if f0.size else float("nan")


def olc(x: np.ndarray, sr: int, metin: str | None = None) -> dict:
    x = np.asarray(x, dtype=np.float64)
    if x.ndim > 1:
        x = x.mean(axis=1)
    sp = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1 / sr)
    top = float(np.sum(sp)) + 1e-12
    return {
        "sure_sn": round(len(x) / sr, 2),
        "lufs": round(yukseklik_lufs(x, sr), 2),
        "tepe_dbfs": round(20 * np.log10(float(np.max(np.abs(x))) + 1e-12), 2),
        "kirpilma_orani": round(float(np.mean(np.abs(x) >= 0.999)), 5),
        "f0_medyan_hz": round(_f0_medyan(x, sr), 1),
        "spektral_merkez_hz": round(float(np.sum(f * sp) / top), 0),
        "tiz_orani_5k": round(float(np.sum(sp[f >= 5000]) / top), 4),
        "sessizlik_orani": round(float(np.mean(np.abs(x) < 10 ** (-50 / 20))), 3),
        **duraksama_olc(x, sr, metin),
    }


def _oku(yol):
    import soundfile as sf
    y, sr = sf.read(yol, dtype="float32", always_2d=False)
    return y, sr


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
AB_METNI = ("Bugün sizlere küçük bir kasabanın hikâyesini anlatacağım. Sabahları sokaklarda taze ekmek "
            "kokusu yayılır, insanlar birbirine gülümseyerek selam verirdi. 2026 yılında her şey değişti.")


# Çok parçalı (tts.parcala 250 karakter sınırı) metin: doğal birleştirmenin parça-arası etkisi ancak
# bununla ölçülür (14 Ara pod A/B'sinde AB_METNI tek parçaydı, --dogal kolu ölçülemedi).
UZUN_AB_METNI = (
    "Yıllar önce, dağların eteğinde küçük bir köy vardı. Köyün insanları sabah erkenden kalkar, tarlalarına "
    "gider, akşam olunca da meydandaki çınarın altında toplanırdı. Yaşlılar hikâyeler anlatır, çocuklar "
    "gülerek koşuşturur, kadınlar ise sıcak çaylarını yudumlayarak günün yorgunluğunu atardı. "
    "Bir gün köye uzaklardan bir yolcu geldi. Üzerinde eski bir palto, elinde de tahta bir sandık vardı. "
    "Kimse onun kim olduğunu bilmiyordu, ama gözlerindeki sakinlik herkese güven veriyordu. "
    "Yolcu, çınarın altına oturdu ve sandığını yavaşça açtı. İçinden çıkan şey, köyün kaderini "
    "sonsuza dek değiştirecekti. Derin bir nefes aldı, gülümsedi ve anlatmaya başladı.")


def _kol_no(grup: int, i: int) -> str:
    """A/B kol numarası: ilk 10 profil eski adlarını korur (1x ref, 2x tasarım: pod'daki mevcut sonuçlar/--devam bozulmaz);
    10. profilden sonrası 3x (ref) / 4x (tasarım) ile iki haneli ve benzersiz kalır."""
    return f"{grup}{i}" if i < 10 else f"{grup + 2}{i - 10}"


def ab_kollari(yontemler=("ref", "tasarim"), sadece=None):
    """(ad, tts.py ek argümanları). Sıra no'lu adlar: dinlerken dosyalar aynı sırada dizilir."""
    kollar = [("00_varsayilan_erkek", ["--ses", "erkek"]), ("00_varsayilan_kadin", ["--ses", "kadin"]),
              ("01_varsayilan_erkek_dogal", ["--ses", "erkek", "--dogal"]),
              ("01_varsayilan_kadin_dogal", ["--ses", "kadin", "--dogal"])]
    kollar += [(f"{_kol_no(1, i)}_{ad}", ["--profil", ad]) for i, ad in enumerate(PROFILLER)]
    if "tasarim" in yontemler:
        kollar += [(f"{_kol_no(2, i)}_{ad}_tasarim", ["--profil", ad, "--profil-yontem", "tasarim"])
                   for i, (ad, p) in enumerate(PROFILLER.items()) if p.yontem != "tasarim"]
    if sadece:
        kollar = [k for k in kollar if any(s in k[0] for s in sadece)]
    return kollar


AB_ALANLAR = ["parca", "sure_sn", "lufs", "tepe_dbfs", "f0_medyan_hz", "spektral_merkez_hz", "tiz_orani_5k",
              "durak_sayisi", "durak_ort_sn", "durak_maks_sn", "durak_std_sn", "hece_sn", "uretim_sn"]


def rapor_md(rapor: dict, metin: str) -> str:
    satir = ["| kol | " + " | ".join(AB_ALANLAR) + " |", "|" + "---|" * (len(AB_ALANLAR) + 1)]
    for ad, m in rapor.items():
        if "hata" in m:
            satir.append(f"| {ad} | HATA: {m['hata']} |")
        else:
            satir.append(f"| {ad} | " + " | ".join(str(m.get(k, "")) for k in AB_ALANLAR) + " |")
    return f"# Ses profilleri A/B (VoxCPM2)\n\nMetin: {metin}\n\n" + "\n".join(satir) + "\n"


def _model_onbellegi():
    """tts.main()'i aynı süreçte kol kol çağırırken VoxCPM2'nin her kolda yeniden yüklenmemesi için
    from_pretrained'i önbelleğe sarar (16 kol: ~16×35 sn yükleme yerine bir kez)."""
    import voxcpm
    asil, depo = voxcpm.VoxCPM.from_pretrained, {}

    def onbellekli(**k):
        anahtar = (k.get("hf_model_id"), k.get("load_denoiser"), k.get("optimize"))
        if anahtar not in depo:
            depo[anahtar] = asil(**k)
        return depo[anahtar]
    voxcpm.VoxCPM.from_pretrained = staticmethod(onbellekli)


def _mp3(wav: str) -> None:
    """Dinleme kopyası (mp3/ alt klasörü, 96 kbps); ffmpeg yoksa sessizce atlanmaz, uyarır."""
    hedef = os.path.join(os.path.dirname(wav), "mp3", os.path.basename(wav)[:-4] + ".mp3")
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    ff = "/usr/bin/ffmpeg" if os.path.isfile("/usr/bin/ffmpeg") else "ffmpeg"   # pod: conda ffmpeg'de lame yok olabilir
    r = subprocess.run([ff, "-v", "error", "-y", "-i", wav, "-c:a", "libmp3lame", "-b:a", "96k", hedef],
                       capture_output=True, text=True)
    if r.returncode:
        print(f"[!] mp3 kopyası yazılamadı ({os.path.basename(wav)}): {r.stderr[-200:]}", file=sys.stderr)


def _ornekler(a):
    import time
    metin = UZUN_AB_METNI if a.uzun else a.text
    os.makedirs(a.out, exist_ok=True)
    tts_yolu = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts.py")
    tek_surec = not a.python
    if tek_surec:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        _model_onbellegi()
        import tts as tts_mod
    parca = len(tts_mod.parcala(tts_mod.metni_hazirla(metin))) if tek_surec else None
    rj = os.path.join(a.out, "rapor.json")
    rapor = json.load(open(rj, encoding="utf-8")) if a.devam and os.path.isfile(rj) else {}
    for ad, ek in ab_kollari(a.yontemler, a.sadece):
        if a.devam and ad in rapor and "hata" not in rapor[ad]:
            continue
        cikti = os.path.join(a.out, ad + ".wav")
        arg = ["--motor", "voxcpm2", "--text", metin, "--out", cikti] + ek
        print("[ab]", ad, " ".join(ek), flush=True)
        t0 = time.time()
        try:
            if tek_surec:
                eski = sys.argv
                sys.argv = ["tts.py"] + arg
                try:
                    tts_mod.main()
                finally:
                    sys.argv = eski
            else:
                r = subprocess.run([a.python, tts_yolu] + arg)
                if r.returncode:
                    raise RuntimeError(f"çıkış kodu {r.returncode}")
            m = olc(*_oku(cikti), metin=metin)
            m.update(parca=parca, uretim_sn=round(time.time() - t0, 1))
            rapor[ad] = {k: (float(v) if isinstance(v, np.floating) else v) for k, v in m.items()}
            _mp3(cikti)
        except BaseException as e:   # SystemExit dahil: bir kol düşse de diğerleri koşsun
            if isinstance(e, KeyboardInterrupt):
                raise
            rapor[ad] = {"hata": repr(e)[:200]}
        print("[ab]", ad, rapor[ad], flush=True)
        with open(rj, "w", encoding="utf-8") as f:            # her koldan sonra: yarıda kalırsa --devam
            json.dump(rapor, f, ensure_ascii=False, indent=1)
        with open(os.path.join(a.out, "RAPOR.md"), "w", encoding="utf-8") as f:
            f.write(rapor_md(rapor, metin))
    print(rapor_md(rapor, metin))


def main(argv=None):
    p = argparse.ArgumentParser(description="VoxCPM2 ses profilleri (ince/kalın, akıcı, huzurlu, ASMR)")
    alt = p.add_subparsers(dest="komut", required=True)
    alt.add_parser("liste")
    o = alt.add_parser("olc")
    o.add_argument("dosyalar", nargs="+")
    e = alt.add_parser("ornekler")
    e.add_argument("--out", required=True)
    e.add_argument("--text", default=AB_METNI)
    e.add_argument("--python", help="kolları bu python'la ayrı süreçte koştur (yavaş: her kol modeli yeniden "
                   "yükler). Verilmezse bu süreçte, model bir kez yüklenerek koşar (voxcpm ortamından çalıştırın)")
    e.add_argument("--uzun", action="store_true", help="çok parçalı uzun metin (doğal birleştirme A/B'si)")
    e.add_argument("--devam", action="store_true", help="rapor.json'da başarılı kolları atla, kalanları koş")
    e.add_argument("--yontemler", nargs="+", default=["ref", "tasarim"], choices=YONTEMLER)
    e.add_argument("--sadece", nargs="*", help="yalnız adında bu parçalar geçen kollar")
    a = p.parse_args(argv)
    if a.komut == "liste":
        for pr in PROFILLER.values():
            print(f"{pr.ad:15s} {pr.etiket:26s} taban={pr.taban:5s} perde={pr.perde:+.1f} "
                  f"dsp={pr.dsp or '-':4s} stil={pr.stil}")
    elif a.komut == "olc":
        for d in a.dosyalar:
            print(d, json.dumps(olc(*_oku(d)), ensure_ascii=False))
    else:
        _ornekler(a)


if __name__ == "__main__":
    main()
