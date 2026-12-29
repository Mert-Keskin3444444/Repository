#!/usr/bin/env python3
"""Mert Engine — sahne sahne Türkçe seslendirme (motor ortamında alt süreç olarak çalışır).

Kullanım: <motor python> video/otonom_tts.py --is is.json --sonuc sonuc.json
is.json   : {"motor": "voxcpm2|trendyol|chatterbox", "tohum": 1, "kayit": "anlatıcı.wav",
             "kayit_sozu": "kayıtta söylenen söz", "satirlar": [{"metin": "...", "out": "/yol/0.wav"}]}
             Satırda "kayit" ve "kayit_sozu" varsa o satırı o ses okur (konuşmalı sahnedeki kişi).
             "dil": sözler başka dildeyse "en", "es" ya da "de" (otonom_dil.py), yoksa Türkçe.
sonuc.json: {"sureler": [sn, ...], "uyarilar": [...]}

Hikâye tek nefeste, anlatıcının duygulu kaydının devamı olarak okunur, sonra satırlara bölünür: satır satır okuyunca
anlatıcının tonu cümleden cümleye 5-6 yarım ton sıçrıyordu. Kalite kapısından geçmeyen okuma (yarıda kesilmiş, aşırı
hızlı/yavaş, ilk hecesi sıfırdan başlayan) başka tohumla yenilenir. Kayıt sabittir. Hikâye birkaç kez okutulur; en doğal
duyulan ve her kelimesi anlaşılan okuma seçilir (bkz. Dinleyici).
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "runpod"))
import ses_profilleri as sp  # noqa: E402
import tts  # noqa: E402

DENEME = 8
ADAY, ADAY_SN = 4, 90.0        # hikâye en çok bu kadar kez okutulur; ilk okumadan bu kadar sn sonra yenisi başlatılmaz
NET = 0.9                      # en zayıf kelimenin harfleri bu olasılığın altındaysa kelime yutulmuş ya da bozulmuştur ("bıyığındaki" -> "bıyıldaki")
ADIM, CFG = 10, 2.0
TEK_NEFES = 600                # tek seferde okutulacak en uzun metin (karakter)
ILK_SES_EN_AZ = 0.1            # devam okumasında ilk heceden önce kalması gereken sessizlik (sn)
ON_PAY = 0.12                  # kırpmada ilk heceden önce bırakılan pay: yumuşak ünsüzler (s, f, h) kesilmesin
DURAK_DB, DURAK_KARE = -38.0, 8     # satır sınırı olabilecek durak: tepenin 38 dB altında, en az 80 ms
ACIK_DB, PES_EN_COK_DB = -5.0, -9.0        # sesin 300 Hz üstü, toplamının en çok bu kadar altında kalsın; pes en çok bu kadar kısılır
OLU = ("boş ya da geçersiz ses", "sessiz")
# Model metnin sonuna gelince son heceyi bitirmeden durabiliyor (macera ve eğlence tonunda okumaların çoğu). Hikâyenin ardına
# bu cümle eklenir ve duraktan kesilip atılır: yarıda kalan o olur, hikâyenin son hecesi hep tam çıkar.
KUYRUK = "Ve hikâye burada bitti."
KUYRUKLAR = {"en": "And that is where the story ends.", "es": "Y aquí termina la historia.", "de": "Und hier endet die Geschichte."}
KARAKTER_SN = (7.0, 24.0)      # Türkçe anlatımda makul okuma hızı (boşluk dahil karakter/sn)


def satir_kusuru(wav: np.ndarray, sr: int, metin: str, sonu: bool = True) -> str | None:
    """Üretilen satırda duyulur bir kusur varsa sebebi, yoksa None. sonu: son hecenin tamlığına da bakılır."""
    wav = np.asarray(wav, np.float64)
    if wav.size < sr // 5 or not np.all(np.isfinite(wav)):
        return "boş ya da geçersiz ses"
    tepe = float(np.max(np.abs(wav)))
    if tepe < 0.01:
        return "sessiz"
    konusma = sp.parca_kirp(wav, sr)
    sure = len(konusma) / sr
    if len(metin) >= 15:
        hiz = len(metin) / sure
        if not KARAKTER_SN[0] <= hiz <= KARAKTER_SN[1]:
            return f"okuma hızı {hiz:.0f} karakter/sn"
    # Ham sesin son 20 ms'si hâlâ yüksekse model son heceyi bitirmeden durmuştur.
    son = float(np.sqrt(np.mean(wav[-int(0.02 * sr):] ** 2)))
    genel = float(np.sqrt(np.mean(konusma ** 2)))
    if sonu and son > 0.35 * genel:
        return "son hece yarıda kesilmiş"
    return None


DINLEYICI_PAKET = """distillmos==0.9.1 --hash=sha256:f82e5326ed963ddc28a3e079ded4dbb1bd072ad54be5bdc4380290a9bce3536a
xls-r-sqa==0.1.0 --hash=sha256:7ed4587df6f46879bc4ad8773cc58fef80169d809edd5dab63bd9021b1355f0f
"""


class Dinleyici:
    """Okumayı dinleyici gibi puanlar: doğallığı (DistillMOS, MIT; 1-5) ve en zayıf kelimesinin anlaşılırlığı (altyazıyı
    hizalayan harf modeli). Aynı sözün aynı kayıtla okumaları birbirinden 0,3-0,7 puan ayrılabiliyor."""

    def __init__(self, dil: str = "tr") -> None:
        import torch
        try:
            import distillmos
        except ImportError:
            with tempfile.NamedTemporaryFile("w", suffix=".txt") as f:
                f.write(DINLEYICI_PAKET)
                f.flush()
                # pod imajında uv, ses ortamında pip yok: sistemin pip'i bu ortama kurar
                subprocess.run(["python3", "-m", "pip", "--python", sys.executable, "install", "-q", "--no-deps", "--require-hashes",
                                "-r", f.name], check=True, capture_output=True, timeout=180)
            import distillmos
        import otonom_hizala as oh
        from huggingface_hub import hf_hub_download
        from transformers import Wav2Vec2ForCTC

        self.kart = "cuda" if torch.cuda.is_available() else "cpu"
        self.mos = distillmos.ConvTransformerSQAModel().eval().to(self.kart)
        self.dil, (model, surum) = dil, oh.model_adi(dil)
        yol = os.path.dirname([hf_hub_download(model, d, revision=surum) for d in ("config.json", "vocab.json", "pytorch_model.bin")][-1])
        with open(os.path.join(yol, "vocab.json"), encoding="utf-8") as f:
            self.sozluk = json.load(f)
        self.harf = Wav2Vec2ForCTC.from_pretrained(yol).eval().to(self.kart)

    def netlik(self, x: np.ndarray, metin: str) -> float:
        """En zayıf kelimenin harflerinin seste duyulma olasılığı."""
        import otonom_hizala as oh
        import torch

        bos, harfler, kimin = self.harf.config.pad_token_id, [], []
        for i, soz in enumerate(filter(None, oh.okunuslar(metin, self.dil))):
            if harfler:
                harfler.append(self.sozluk["|"])
                kimin.append(-1)
            yeni = [self.sozluk[c] for c in soz if c in self.sozluk]
            harfler += yeni
            kimin += [i] * len(yeni)
        x = np.pad((x - x.mean()) / (x.std() + 1e-7), 3200)
        with torch.inference_mode():
            p = self.harf(torch.from_numpy(x.astype(np.float32))[None].to(self.kart)).logits[0].log_softmax(-1).float().cpu().numpy()
        yer = oh.oturt(p, harfler, bos)
        if yer is None:
            return 0.0
        artan = p[yer[1][-1] + 1:].argmax(-1)                          # son harften sonra duyulan fazladan söz (KUYRUK'un başı)
        if np.count_nonzero((artan != bos) & (artan != np.r_[bos, artan[:-1]])) > 2:
            return 0.0
        guven = np.array([np.exp(p[a:b + 1, h].max()) for a, b, h in zip(*yer, harfler)])
        return min(float(guven[np.array(kimin) == i].mean()) for i in set(kimin) - {-1})

    def puan(self, parcalar: list[np.ndarray], sr: int, metinler: list[str]) -> tuple[float, str]:
        import librosa
        import torch

        sesler = [librosa.resample(sp.parca_kirp(np.asarray(p, np.float32), sr), orig_sr=sr, target_sr=16000) for p in parcalar]
        with torch.inference_mode():
            mos = [float(self.mos(torch.from_numpy(x)[None].to(self.kart))) for x in sesler]
        net = min(self.netlik(x, m) for x, m in zip(sesler, metinler))
        return puanla(mos, net), f"doğallık {np.mean(mos):.2f} (en az {min(mos):.2f}), en zayıf kelime {net:.2f}"


def puanla(mos: list[float], net: float) -> float:
    """Ortalama kadar en zayıf cümle de sayılır; yutulmuş kelime doğal duyulsa da geri düşürür."""
    return (float(np.mean(mos)) + min(mos)) / 2 - 2 * max(0.0, NET - net)


def _chatterbox_onbellegi() -> None:
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS as M
    asil, depo = M.from_pretrained, {}

    def onbellekli(**k):
        if "model" not in depo:
            depo["model"] = asil(**k)
        return depo["model"]
    M.from_pretrained = staticmethod(onbellekli)


def sesli_kareler(wav: np.ndarray, sr: int, esik_db: float) -> np.ndarray:
    """Konuşma olan 10 ms'lik karelerin numaraları (tepeye göre esik_db üstü)."""
    pen = sr // 100
    k = len(wav) // pen
    guc = np.sqrt(np.mean(np.asarray(wav[:k * pen], np.float64).reshape(k, pen) ** 2, axis=1) + 1e-12)
    return np.flatnonzero(20 * np.log10(guc / guc.max()) > esik_db)


def satirlara_bol(wav: np.ndarray, sr: int, metinler: list[str], kuyruk: bool = False) -> list[np.ndarray] | None:
    """Tek nefeste okunmuş anlatımı satırlarına ayırır: her sınır, harf sayısından beklenen ana yakın ve uzun olan
    durağın ortasıdır. Güvenle ayrılamazsa None. kuyruk: son metin KUYRUK'tur, atılır."""
    wav = np.asarray(wav, np.float32)
    if len(metinler) == 1:
        return [wav]
    pen, sesli = sr // 100, sesli_kareler(wav, sr, DURAK_DB)
    bos = [(int(x) + 1, int(y)) for x, y in zip(sesli[:-1], sesli[1:]) if y - x > DURAK_KARE]     # [başı, sonu) kare
    boylar = np.cumsum([len(m) + 3 for m in metinler], dtype=float)
    beklenen = sesli[0] + (sesli[-1] - sesli[0]) * boylar[:-1] / boylar[-1]
    if len(bos) < len(beklenen):
        return None
    # Sıralı en iyi eşleme: maliyet = beklenen andan sapma - 2 x durak uzunluğu
    maliyet = np.array([[abs((x + y) / 2 - b) - 2 * (y - x) for x, y in bos] for b in beklenen])
    en, iz = maliyet[0].copy(), []
    for satir in maliyet[1:]:
        onceki = np.r_[np.inf, np.minimum.accumulate(en)[:-1]]
        iz.append([int(np.argmin(en[:j])) if j else 0 for j in range(len(bos))])
        en = onceki + satir
    if not np.isfinite(en.min()):
        return None
    secim = [int(np.argmin(en))]
    for geri in reversed(iz):
        secim.insert(0, geri[secim[0]])
    kesim = [0] + [(bos[j][0] + bos[j][1]) // 2 * pen for j in secim] + [len(wav)]
    parcalar = [wav[x:y] for x, y in zip(kesim, kesim[1:])][:-1 if kuyruk else None]
    return None if any(satir_kusuru(p, sr, m) for p, m in zip(parcalar, metinler)) else parcalar


def _uret_vox(model, metin: str, onceki: tuple[str, str], adim: int, cfg: float) -> np.ndarray:
    """Metni, anlatıcının kaydının (wav yolu, söylediği söz) devamı olarak okutur.

    VoxCPM yalnız referansla çağrılınca ilk karede, sessizlik bırakmadan konuşmaya başlıyor ve ilk hece bazen
    bozuk çıkıyor ("Kuklacının" yerine "Tuklacının"). Gerçek bir konuşmanın DEVAMI olarak okuyunca önce nefes payı
    bırakıyor, ilk hece temiz geliyor; ton ve duygu da kayıttan taşınıyor."""
    return np.asarray(model.generate(text=metin, reference_wav_path=onceki[0], prompt_wav_path=onceki[0], prompt_text=onceki[1],
                                     cfg_value=cfg, inference_timesteps=adim, retry_badcase=True), np.float32)


def en_iyisi(adaylar: list[list[np.ndarray]], sr: int, metinler: list[str], uyari: list[str], dinleyici=None) -> list[np.ndarray]:
    """Okumalardan en yüksek puanlısı. Dinleyici kurulamazsa ya da çalışmazsa ilk okuma: ses hiç yoktan iyidir; uyarı videonun
    notlarına düşer."""
    if len(adaylar) > 1:
        try:
            dinle = (dinleyici or Dinleyici)()
            puanlar = [dinle.puan(p, sr, metinler) for p in adaylar]
            secilen = max(range(len(adaylar)), key=lambda i: puanlar[i][0])
            print(f"[otonom_tts] {len(adaylar)} okumadan {secilen + 1}. seçildi: " + "; ".join(b for _, b in puanlar), file=sys.stderr)
            return adaylar[secilen]
        except Exception as exc:
            uyari.append(f"okumalar puanlanamadı, ilki kullanıldı: {type(exc).__name__}: {str(exc)[:200]}")
            print(f"[otonom_tts] {uyari[-1]}", file=sys.stderr)
    return adaylar[0]


def anlat(uret_, metinler: list[str], sr: int, tohum: int, devam: bool, aday: int = 1, dinleyici=None, kuyruk: str = KUYRUK) -> tuple[list[np.ndarray], list[str]]:
    """Hikâyeyi tek nefeste okutup satırlara böler; bölünemezse satır satır okutur. uret_(metin) -> wav
    aday: kusursuz çıkan okumalardan kaçı toplanıp içlerinden en iyisi seçilecek."""
    def dene(satirlar, no, aday):
        metin = " ".join(satirlar)
        en_iyi, kusur, iyiler, ilk = None, None, [], None
        for d in range(DENEME):
            if iyiler and (len(iyiler) >= aday or time.monotonic() - ilk > ADAY_SN):
                break
            sp._tohumla(tohum * 100 + no * 10 + d)
            ek = [kuyruk] if devam and d < DENEME - 3 else []           # olmuyorsa son denemeler cümlesiz
            okunan = " ".join([metin, *ek])
            wav = uret_(okunan)
            kusur = satir_kusuru(wav, sr, okunan, not ek)
            if not kusur and devam and sesli_kareler(wav, sr, -45.0)[0] / 100 < ILK_SES_EN_AZ:
                kusur = "ilk hece sıfırdan başlamış"
            parcalar = satirlara_bol(wav, sr, [*satirlar, *ek], bool(ek)) if not kusur else None
            if not kusur and parcalar is None:
                kusur = "satırlara ayrılamadı"
            if not kusur:
                iyiler.append(parcalar)
                ilk = ilk or time.monotonic()
                continue
            print(f"[otonom_tts] deneme {d + 1}: {kusur}", file=sys.stderr)
            if kusur not in OLU and not ek:
                en_iyi = wav if en_iyi is None else en_iyi
        if iyiler:
            return iyiler, None
        return en_iyi, kusur

    uyari: list[str] = []
    if len(metinler) > 1 and sum(map(len, metinler)) <= TEK_NEFES:
        parcalar, kusur = dene(metinler, 0, aday)
        if not kusur:
            return en_iyisi(parcalar, sr, metinler, uyari, dinleyici), uyari
        uyari.append(f"tek nefeste okunamadı ({kusur}), satır satır okundu")
    sonuc = []
    for no, m in enumerate(metinler):
        wav, kusur = dene([m], no + 1, aday if len(metinler) == 1 else 1)
        if wav is None:
            raise RuntimeError(f"satır {no + 1} üretilemedi: {kusur}")
        if kusur:
            uyari.append(f"satır {no + 1}: {kusur}")
        sonuc.append(wav if kusur else en_iyisi(wav, sr, [m], uyari, dinleyici)[0])
    return sonuc, uyari


def bellek_siniri() -> None:
    """Görüntü modeliyle aynı kartta çalışırken: sınır aşılırsa ses düşer (sonra yeniden okunur), görüntü asla."""
    if sinir := float(os.environ.get("MERT_SES_BELLEK_GB") or 0):
        import torch
        if torch.cuda.is_available():
            torch.cuda.set_per_process_memory_fraction(min(1.0, sinir * 2**30 / torch.cuda.get_device_properties(0).total_memory))


def sese_gore(satirlar: list[dict], anlatici: tuple[str, str]) -> dict[tuple[str, str], list[int]]:
    """{(kayıt, kayıtta söylenen söz): satır numaraları}. Bir kişinin bütün sözleri birlikte, tek nefeste okunur: sesi ve tonu sahneden
    sahneye kaymaz."""
    gruplar: dict[tuple[str, str], list[int]] = {}
    for i, s in enumerate(satirlar):
        gruplar.setdefault((s["kayit"], s["kayit_sozu"]) if s.get("kayit") else anlatici, []).append(i)
    return gruplar


def pesi_kis(parcalar: list[np.ndarray], sr: int) -> list[np.ndarray]:
    """Göğüsten gelen kalın sesin pesini kısar. Düzey bütün banda göre ayarlanır: gücünün onda dokuzu 300 Hz'in altında kalan anlatıcı
    telefonda boğuk ve müziğin gerisinde kalıyordu. Kazanç sesin bütün satırlarında aynıdır; zaten açık olan sese dokunulmaz."""
    def egri(n, db):                # 200 Hz'e kadar `db`, 400 Hz'den sonra aynen
        gecis = np.clip(np.log2(np.maximum(np.fft.rfftfreq(n, 1 / sr), 1) / 200), 0, 1)
        return 10 ** (db / 20 * (1 - gecis))

    x = np.concatenate(parcalar)
    guc, ustte = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / sr) >= 300
    for db in np.arange(0, PES_EN_COK_DB - 0.1, -0.5):
        y = guc * egri(len(x), db) ** 2
        if y[ustte].sum() >= 10 ** (ACIK_DB / 10) * y.sum():
            break
    return [np.fft.irfft(np.fft.rfft(p) * egri(len(p), db), len(p)).astype(np.float32) for p in parcalar] if db else parcalar


def uret(is_: dict) -> dict:
    import soundfile as sf

    motor, anlatici, dil = is_["motor"], (is_["kayit"], is_["kayit_sozu"]), is_.get("dil", "tr")
    metinler = [s["metin"] if dil in KUYRUKLAR else tts.metni_hazirla(s["metin"]) for s in is_["satirlar"]]
    bellek_siniri()
    if motor == "chatterbox":
        # 0.92 yoğunluk konuşmayı hızlandırıp bozuyordu; ifadeli okuma için önerilen çift: ~0.7 / cfg ~0.3-0.4
        a = SimpleNamespace(ara=0.25, dogal=False, lang=dil, exaggeration=0.65, cfg=0.4)
        _chatterbox_onbellegi()
        from chatterbox.mtl_tts import S3GEN_SR as sr

        def uret_(m, onceki):
            return tts.chatterbox_uret([m], onceki[0], a)[0]
    else:
        from voxcpm import VoxCPM
        model = VoxCPM.from_pretrained(hf_model_id=tts.MOTORLAR[motor], load_denoiser=False, optimize=False)
        sr = model.tts_model.sample_rate

        def uret_(m, onceki):
            return _uret_vox(model, m, onceki, ADIM, CFG)

    parcalar, uyarilar = [None] * len(metinler), []
    for onceki, nolar in sese_gore(is_["satirlar"], anlatici).items():
        okunan, uyari = anlat(lambda m: uret_(m, onceki), [metinler[i] for i in nolar], sr, int(is_.get("tohum", 1)), motor != "chatterbox",
                              int(is_.get("aday", ADAY)), *((lambda: Dinleyici(dil), KUYRUKLAR[dil]) if dil in KUYRUKLAR else ()))
        for i, p in zip(nolar, pesi_kis(okunan, sr)):
            parcalar[i] = p
        uyarilar += uyari
    sureler = []
    rampa = np.linspace(0, 1, sr // 100, dtype=np.float32)
    tepe = max(0.95, max(float(np.max(np.abs(p))) for p in parcalar)) / 0.95       # tek kazanç: satırların dengesi korunur
    for satir, p in zip(is_["satirlar"], parcalar):
        wav = sp.parca_kirp(p, sr, on_pay_sn=ON_PAY).copy() / tepe
        wav[:len(rampa)] *= rampa
        wav[-len(rampa):] *= rampa[::-1]
        sf.write(satir["out"], wav, sr)
        sureler.append(len(wav) / sr)
    return {"sureler": sureler, "uyarilar": uyarilar}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--is", dest="is_", required=True)
    p.add_argument("--sonuc", required=True)
    a = p.parse_args()
    with open(a.is_, encoding="utf-8") as f:
        sonuc = uret(json.load(f))
    with open(a.sonuc, "w", encoding="utf-8") as f:
        json.dump(sonuc, f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
