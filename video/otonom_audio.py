"""Mert Engine — sahne sahne seslendirme, telifsiz müzik ve yayın seviyesinde miks.

Akış: seslendirme_hazirla (metin -> satır wav'ları) -> yerlesim_hesapla (hangi satır ne zaman, video uzasın mı)
-> miks_yaz (konuşma + kısılan müzik + sahne geçişi, -16 LUFS). Konuşma hiçbir yolda ortadan kesilmez.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

import numpy as np

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "runpod"))

SR = 48000
BAS_PAY = 0.15          # sahne başlayınca ilk söze kadar
ARA_PAY = 0.18          # taşan satırdan sonra nefes
SON_PAY = 0.9           # son sözden sonra videonun kendiliğinden bitmesi için
MAKS_TEMPO = 1.12       # bunun üstü duyulur biçimde hızlanır
MAKS_UZATMA = 1.12      # kareler 24->60 aradeğerlenirken %12 yavaşlama göze görünmez
KELIME_SN = 3.2         # tempo + uzatma ile bile sığmayacak metin eşiği

VOXCPM_PY = "/workspace/envs/voxcpm/bin/python"
CHATTERBOX_PY = "/workspace/envs/tts/bin/python"

# Türkçe ekleri kapsasın diye kelime BAŞINDAN eşleşir ("için" içindeki "cin", "dair" içindeki "ai" sayılmaz).
_RUH_IPUCU = {
    "korku": r"kork|karanl[ıi][kğ]|hayalet|mezar|k[aâ]bus|lanet|cin(?:ler|i|in)?\b|gizem|deh[sş]et|gerilim|[uü]rk[uü]t|horror|haunted|ghost|eerie|creepy",
    "eglence": r"komik|e[gğ]lence|ne[sş]eli|mizah|[sş]aka\b|[sş]akac|pixar|[cç]izgi film|funny|playful|comedy|cheerful|cartoon",
    "uzay": r"uzay|galaksi|y[ıi]ld[ıi]z|evren|gezegen|astronot|siber|robot|gelece[kğ]|bilim|space|galaxy|planet|astronaut|cyberpunk|futuristic|nebula",
}


class Ruh(NamedTuple):
    profil: str
    muzik: str
    stil: str


RUHLAR = {
    "korku": Ruh("kalin_erkek", "gerilim_gizem", "suspenseful storyteller, low and tense, slow with meaningful pauses"),
    "eglence": Ruh("enerjik_erkek", "komik_neseli", "joyful and playful, smiling voice, talking to a friend"),
    "uzay": Ruh("akici_erkek", "sakin_ambiyans", "awe-struck documentary narrator, full of wonder"),
    "sinematik": Ruh("akici_erkek", "sinematik_epik", "heartfelt cinematic storyteller, emotional and sincere"),
}


def ruh_bul(metin: str) -> str:
    t = (metin or "").replace("İ", "i").replace("I", "ı").lower() + " " + (metin or "").lower()
    puan = {r: len(re.findall(r"\b(?:" + d + ")", t)) for r, d in _RUH_IPUCU.items()}
    en = max(puan, key=puan.get)
    return en if puan[en] else "sinematik"


# ---------------------------------------------------------------------------
# Metin
# ---------------------------------------------------------------------------
def satirlari_ayir(metin: str) -> list[str]:
    """" ||| " ile ayrılmış sahne sözleri; sahne notları, emoji ve etiketler okunmaz, her satır noktayla biter."""
    satirlar = []
    for ham in (metin or "").split("|||"):
        s = re.sub(r"\([^)]*\)|\[[^\]]*\]|#\w+|[*_`~\"“”«»]", " ", ham)
        s = re.sub(r"^\s*(?:anlatıcı|anlatici|dış ses|dis ses|sahne\s*\d+)\s*:\s*", "", s, flags=re.I)
        s = re.sub(r"[^\w\s.,!?…:;'’%&/+\-–—]", " ", s)
        s = re.sub(r"\s+([.,!?…:;])", r"\1", " ".join(s.split())).strip(" -–—,;:")
        if s and s[-1] not in ".!?…":
            s += "."
        satirlar.append(s if re.search(r"\w", s) else "")
    return satirlar


def sigdir(satirlar: list[str], sure: float) -> list[str]:
    """Metin süreye hiçbir şekilde sığmıyorsa en uzun satırın son CÜMLESİNİ atar; cümle ortasından kesmez."""
    satirlar = list(satirlar)
    while sum(len(s.split()) for s in satirlar) > KELIME_SN * sure:
        cok = [(len(s.split()), i) for i, s in enumerate(satirlar) if len(re.findall(r"[.!?…]+(?:\s|$)", s)) > 1]
        if not cok:
            break
        i = max(cok)[1]
        satirlar[i] = " ".join(re.split(r"(?<=[.!?…])\s+", satirlar[i])[:-1])
    return satirlar


def satir_stili(ruh: str, satir: str, son: bool) -> str:
    """Ruh hâline satırın kendi duygusunu ekler: soru, ünlem ve kapanış aynı tonda okunmasın."""
    ek = []
    if satir.endswith("?"):
        ek.append("curious questioning intonation")
    elif satir.endswith("!"):
        ek.append("excited emphasis")
    if son:
        ek.append("concluding the story with a settled falling intonation")
    return ", ".join([RUHLAR[ruh].stil, *ek])


# ---------------------------------------------------------------------------
# Seslendirme
# ---------------------------------------------------------------------------
def motor_sirasi(secim: str) -> list[str]:
    ilk = secim if secim in ("voxcpm2", "trendyol", "chatterbox") else "voxcpm2"
    return [ilk] + [m for m in ("voxcpm2", "chatterbox") if m != ilk]


def seslendirme_hazirla(satirlar: list[str], ruh: str, motor: str, klasor: str, calistir, tohum: int = 1):
    """[(satır no, wav yolu, süre)] ve notlar. Hiçbir motor üretemezse ilk değer boş listedir."""
    dolu = [(i, s) for i, s in enumerate(satirlar) if s]
    notlar: list[str] = []
    if not dolu:
        return [], ["seslendirme metni boş"]
    for m in motor_sirasi(motor):
        py = CHATTERBOX_PY if m == "chatterbox" else VOXCPM_PY
        if not os.path.exists(py):
            notlar.append(f"{m} ortamı yok ({py})")
            continue
        is_yolu, sonuc_yolu = os.path.join(klasor, f"tts_{m}.json"), os.path.join(klasor, f"tts_{m}_sonuc.json")
        yollar = [os.path.join(klasor, f"tts_{m}_{i:02d}.wav") for i, _ in dolu]
        with open(is_yolu, "w", encoding="utf-8") as f:
            json.dump({"motor": m, "profil": os.environ.get("MERT_SES_PROFILI") or RUHLAR[ruh].profil, "tohum": tohum,
                       "satirlar": [{"metin": s, "out": y, "stil": satir_stili(ruh, s, k == len(dolu) - 1)}
                                    for k, ((_, s), y) in enumerate(zip(dolu, yollar))]}, f, ensure_ascii=False)
        Path(sonuc_yolu).unlink(missing_ok=True)
        rc, cikti = calistir([py, str(KOK / "otonom_tts.py"), "--is", is_yolu, "--sonuc", sonuc_yolu], 900,
                             {"HF_HOME": "/workspace/hf", "MODELSCOPE_CACHE": "/workspace/cache/modelscope"})
        if rc == 0 and os.path.isfile(sonuc_yolu):
            with open(sonuc_yolu, encoding="utf-8") as f:
                sonuc = json.load(f)
            notlar.append(f"seslendirme {m}/{RUHLAR[ruh].profil}, {len(dolu)} satır")
            notlar += sonuc["uyarilar"]
            return [(i, y, d) for (i, _), y, d in zip(dolu, yollar, sonuc["sureler"])], notlar
        notlar.append(f"{m} seslendirmesi başarısız: {cikti[-200:]}")
    return [], notlar


class Yerlesim(NamedTuple):
    baslar: list[float]     # her satırın başladığı an (sn)
    tempo: float            # konuşma hızlandırma
    uzatma: float           # video yavaşlatma çarpanı
    kuyruk: float           # son karenin tutulacağı ek süre (sn)
    sure: float             # sonuç video süresi (sn)


def _yerlestir(sahne_baslari, sureler, tempo, uzatma):
    baslar, t = [], 0.0
    for sb, d in zip(sahne_baslari, sureler):
        b = max(sb * uzatma + BAS_PAY, t)
        baslar.append(b)
        t = b + d / tempo + ARA_PAY
    return baslar, (t - ARA_PAY if sureler else 0.0)


def yerlesim_hesapla(sahne_baslari: list[float], sureler: list[float], video_sn: float) -> Yerlesim:
    """Son sözün SON_PAY kadar önce bitmesini garanti eder. Sıra: hafif tempo, hafif yavaşlatma, son kareyi tutma."""
    for tempo in np.linspace(1.0, MAKS_TEMPO, 7):
        baslar, son = _yerlestir(sahne_baslari, sureler, tempo, 1.0)
        if son + SON_PAY <= video_sn:
            return Yerlesim(baslar, float(tempo), 1.0, 0.0, video_sn)
    for uzatma in np.linspace(1.0, MAKS_UZATMA, 13)[1:]:
        baslar, son = _yerlestir(sahne_baslari, sureler, MAKS_TEMPO, uzatma)
        if son + SON_PAY <= video_sn * uzatma:
            return Yerlesim(baslar, MAKS_TEMPO, float(uzatma), 0.0, video_sn * float(uzatma))
    kuyruk = son + SON_PAY - video_sn * MAKS_UZATMA
    return Yerlesim(baslar, MAKS_TEMPO, MAKS_UZATMA, kuyruk, video_sn * MAKS_UZATMA + kuyruk)


# ---------------------------------------------------------------------------
# Müzik ve miks
# ---------------------------------------------------------------------------
MUZIK_DIZIN = str(KOK / "muzik")        # repoda gelen küçük CC0 seçki: pod'da indirme beklenmez
_GERILIM_AKORLARI = [(38, 45, 50, 53), (36, 43, 48, 51), (34, 41, 46, 50), (33, 40, 45, 49)]   # MIDI, 4 sn'lik ölçüler


def gerilim_sentezi(sure: float, tohum: int = 0) -> np.ndarray:
    """Gerilim yatağı: minör pad + seyrek çan + yankı (48 kHz mono). Seçkide bu türde güvenli CC0 parça yok."""
    rng = np.random.RandomState(tohum)
    n, olcu = int(round(sure * SR)), 4.0
    x = np.zeros(n + 2 * SR, np.float64)
    for k in range(int(np.ceil(sure / olcu))):
        akor, bas = _GERILIM_AKORLARI[k % 4], int(k * olcu * SR)
        m = min(int((olcu + 1.2) * SR), len(x) - bas)
        t = np.arange(m) / SR
        zarf = np.minimum(1, t / 0.9) * np.clip((olcu + 1.2 - t) / 1.2, 0, 1)
        for nota in akor:
            for ayar in (0.997, 1.0, 1.003):
                f, faz = 440 * 2 ** ((nota - 69) / 12) * ayar, rng.uniform(0, 2 * np.pi, 4)
                x[bas:bas + m] += zarf * sum(np.sin(2 * np.pi * f * h * t + faz[h - 1]) / h ** 2 for h in range(1, 5)) / 12
        b = bas + int(rng.uniform(1, 3) * SR)
        t = np.arange(min(2 * SR, len(x) - b)) / SR
        f = 440 * 2 ** ((akor[rng.randint(4)] + 24 - 69) / 12)
        x[b:b + len(t)] += 0.3 * np.minimum(1, t / 0.005) * np.exp(-2.5 * t) * np.sin(2 * np.pi * f * t)
    ir_n = int(1.6 * SR)
    ir = rng.standard_normal(ir_n) * np.exp(-4 * np.arange(ir_n) / SR)
    boy = 1 << int(np.ceil(np.log2(len(x) + ir_n)))
    yanki = np.fft.irfft(np.fft.rfft(x, boy) * np.fft.rfft(ir / np.sqrt(np.sum(ir ** 2)), boy), boy)[:len(x)]
    x = (x + 0.35 * yanki)[:n]
    return (0.3 * x / np.max(np.abs(x))).astype(np.float32)


def muzik_sec(ruh: str, sure: float, tohum: int):
    if ruh == "korku":
        return gerilim_sentezi(sure, tohum), "müzik: gerilim yatağı (sentez)"
    import muzik_kutuphanesi as mk

    x, bilgi, _ = mk.parca_uret(RUHLAR[ruh].muzik, sure, tohum, MUZIK_DIZIN)
    return x, f"müzik {bilgi['dosya']} ({bilgi['lisans']})"


def _wav_oku(yol: str, tempo: float = 1.0) -> np.ndarray:
    af = ["-af", f"atempo={tempo:.4f}"] if tempo > 1.001 else []
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, *af, "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def miks_yaz(satirlar, yer: Yerlesim, ruh: str, sahne_kesmeleri: list[float], out_wav: str, tohum: int = 0) -> str:
    """satirlar: [(no, wav, süre)]. Tam `yer.sure` uzunlukta, -16 LUFS wav yazar; kullanılan müziği döndürür."""
    import sfx_miks as sm

    n = int(round(yer.sure * SR))
    ses = np.zeros(n, np.float32)
    for (_, yol, _), bas in zip(satirlar, yer.baslar):
        x = _wav_oku(yol, yer.tempo)
        r = sm.rms(x)
        x = x * np.float32(0.1 / r if r > 1e-6 else 1.0)       # satırlar arası seviye farkı kalmasın
        b = int(bas * SR)
        x = x[:n - b]
        ses[b:b + len(x)] += x
    muzik, bilgi = muzik_sec(ruh, yer.sure, tohum)
    muzik = np.pad(muzik, (0, max(0, n - len(muzik))))[:n]
    mix = ses + sm.muzik_izi(ses, n, bool(satirlar), muzik)
    if sahne_kesmeleri:
        mix = mix + sm.gecis_izi(ses, n, sahne_kesmeleri, bool(satirlar))
    mix, af = sm.yayin_seviyesi(mix)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", *af,
                    "-ac", "2", "-c:a", "pcm_s24le", out_wav], input=mix.astype(np.float32).tobytes(), check=True)
    return bilgi
