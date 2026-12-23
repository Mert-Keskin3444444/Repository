#!/usr/bin/env python3
"""Mert Engine — sahne sahne Türkçe seslendirme (motor ortamında alt süreç olarak çalışır).

Kullanım: <motor python> video/otonom_tts.py --is is.json --sonuc sonuc.json
is.json   : {"motor": "voxcpm2|trendyol|chatterbox", "tohum": 1, "kayit": "anlatıcı.wav",
             "kayit_sozu": "kayıtta söylenen söz", "satirlar": [{"metin": "...", "out": "/yol/0.wav"}]}
sonuc.json: {"sureler": [sn, ...], "uyarilar": [...]}

Hikâye tek nefeste, anlatıcının duygulu kaydının devamı olarak okunur, sonra satırlara bölünür: satır satır okuyunca
anlatıcının tonu cümleden cümleye 5-6 yarım ton sıçrıyordu. Kalite kapısından geçmeyen okuma (yarıda kesilmiş, aşırı
hızlı/yavaş, ilk hecesi sıfırdan başlayan) başka tohumla yenilenir. Kayıt sabittir.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "runpod"))
import ses_profilleri as sp  # noqa: E402
import tts  # noqa: E402

DENEME = 8
ADIM, CFG = 10, 2.0
TEK_NEFES = 600                # tek seferde okutulacak en uzun metin (karakter)
ILK_SES_EN_AZ = 0.1            # devam okumasında ilk heceden önce kalması gereken sessizlik (sn)
ON_PAY = 0.12                  # kırpmada ilk heceden önce bırakılan pay: yumuşak ünsüzler (s, f, h) kesilmesin
DURAK_DB, DURAK_KARE = -38.0, 8     # satır sınırı olabilecek durak: tepenin 38 dB altında, en az 80 ms
OLU = ("boş ya da geçersiz ses", "sessiz")
KARAKTER_SN = (7.0, 24.0)      # Türkçe anlatımda makul okuma hızı (boşluk dahil karakter/sn)


def satir_kusuru(wav: np.ndarray, sr: int, metin: str) -> str | None:
    """Üretilen satırda duyulur bir kusur varsa sebebi, yoksa None."""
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
    if son > 0.35 * genel:
        return "son hece yarıda kesilmiş"
    return None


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


def satirlara_bol(wav: np.ndarray, sr: int, metinler: list[str]) -> list[np.ndarray] | None:
    """Tek nefeste okunmuş anlatımı satırlarına ayırır: her sınır, harf sayısından beklenen ana yakın ve uzun olan
    durağın ortasıdır. Güvenle ayrılamazsa None."""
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
    parcalar = [wav[x:y] for x, y in zip(kesim, kesim[1:])]
    return None if any(satir_kusuru(p, sr, m) for p, m in zip(parcalar, metinler)) else parcalar


def _uret_vox(model, metin: str, onceki: tuple[str, str], adim: int, cfg: float) -> np.ndarray:
    """Metni, anlatıcının kaydının (wav yolu, söylediği söz) devamı olarak okutur.

    VoxCPM yalnız referansla çağrılınca ilk karede, sessizlik bırakmadan konuşmaya başlıyor ve ilk hece bazen
    bozuk çıkıyor ("Kuklacının" yerine "Tuklacının"). Gerçek bir konuşmanın DEVAMI olarak okuyunca önce nefes payı
    bırakıyor, ilk hece temiz geliyor; ton ve duygu da kayıttan taşınıyor."""
    return np.asarray(model.generate(text=metin, reference_wav_path=onceki[0], prompt_wav_path=onceki[0], prompt_text=onceki[1],
                                     cfg_value=cfg, inference_timesteps=adim, retry_badcase=True), np.float32)


def anlat(uret_, metinler: list[str], sr: int, tohum: int, devam: bool) -> tuple[list[np.ndarray], list[str]]:
    """Hikâyeyi tek nefeste okutup satırlara böler; bölünemezse satır satır okutur. uret_(metin) -> wav"""
    def dene(metin, no, bol):
        en_iyi, kusur = None, None
        for d in range(DENEME):
            sp._tohumla(tohum * 100 + no * 10 + d)
            wav = uret_(metin)
            kusur = satir_kusuru(wav, sr, metin)
            if not kusur and devam and sesli_kareler(wav, sr, -45.0)[0] / 100 < ILK_SES_EN_AZ:
                kusur = "ilk hece sıfırdan başlamış"
            parcalar = bol(wav) if not kusur else None
            if not kusur and parcalar is None:
                kusur = "satırlara ayrılamadı"
            if not kusur:
                return parcalar, None
            print(f"[otonom_tts] deneme {d + 1}: {kusur}", file=sys.stderr)
            if kusur not in OLU:
                en_iyi = wav if en_iyi is None else en_iyi
        return en_iyi, kusur

    if len(metinler) > 1 and sum(map(len, metinler)) <= TEK_NEFES:
        parcalar, kusur = dene(" ".join(metinler), 0, lambda w: satirlara_bol(w, sr, metinler))
        if not kusur:
            return parcalar, []
        uyari = [f"tek nefeste okunamadı ({kusur}), satır satır okundu"]
    else:
        uyari = []
    sonuc = []
    for no, m in enumerate(metinler):
        wav, kusur = dene(m, no + 1, lambda w: w)
        if wav is None:
            raise RuntimeError(f"satır {no + 1} üretilemedi: {kusur}")
        if kusur:
            uyari.append(f"satır {no + 1}: {kusur}")
        sonuc.append(wav)
    return sonuc, uyari


def bellek_siniri() -> None:
    """Görüntü modeliyle aynı kartta çalışırken: sınır aşılırsa ses düşer (sonra yeniden okunur), görüntü asla."""
    if sinir := float(os.environ.get("MERT_SES_BELLEK_GB") or 0):
        import torch
        if torch.cuda.is_available():
            torch.cuda.set_per_process_memory_fraction(min(1.0, sinir * 2**30 / torch.cuda.get_device_properties(0).total_memory))


def uret(is_: dict) -> dict:
    import soundfile as sf

    motor, onceki = is_["motor"], (is_["kayit"], is_["kayit_sozu"])
    metinler = [tts.metni_hazirla(s["metin"]) for s in is_["satirlar"]]
    bellek_siniri()
    if motor == "chatterbox":
        # 0.92 yoğunluk konuşmayı hızlandırıp bozuyordu; ifadeli okuma için önerilen çift: ~0.7 / cfg ~0.3-0.4
        a = SimpleNamespace(ara=0.25, dogal=False, lang="tr", exaggeration=0.65, cfg=0.4)
        _chatterbox_onbellegi()
        from chatterbox.mtl_tts import S3GEN_SR as sr

        def uret_(m):
            return tts.chatterbox_uret([m], onceki[0], a)[0]
    else:
        from voxcpm import VoxCPM
        model = VoxCPM.from_pretrained(hf_model_id=tts.MOTORLAR[motor], load_denoiser=False, optimize=False)
        sr = model.tts_model.sample_rate

        def uret_(m):
            return _uret_vox(model, m, onceki, ADIM, CFG)

    parcalar, uyarilar = anlat(uret_, metinler, sr, int(is_.get("tohum", 1)), motor != "chatterbox")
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
