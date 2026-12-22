#!/usr/bin/env python3
"""Mert Engine — sahne sahne Türkçe seslendirme (motor ortamında alt süreç olarak çalışır).

Kullanım: <motor python> video/otonom_tts.py --is is.json --sonuc sonuc.json
is.json   : {"motor": "voxcpm2|trendyol|chatterbox", "profil": "akici_erkek", "tohum": 1,
             "satirlar": [{"metin": "...", "stil": "...", "out": "/yol/0.wav"}]}
sonuc.json: {"sureler": [sn, ...], "uyarilar": [...]}

Model bir kez yüklenir. Her satır kalite kapısından geçer; bozuk, yarıda kesilmiş ya da aşırı hızlı/yavaş
okunan satır başka tohumla yeniden üretilir. Referans sesi sabittir: anlatıcı videodan videoya değişmez.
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

DENEME = 4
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


def referans_sec(motor: str, profil, a) -> str | None:
    """Profil referansı; ses dosyası yoksa VoxCPM kendi tasarladığı (diske kilitlenen) sese düşer."""
    try:
        return sp.ref_referansi(profil, tts.SES_KLASORU)
    except FileNotFoundError as exc:
        if motor == "chatterbox":
            raise
        print(f"[otonom_tts] {exc}; tasarlanmış ses kullanılacak", file=sys.stderr)
        yol = sp.tasarim_yolu(profil, tts.SES_KLASORU)
        if sp.tasarim_onbellek_gecerli(yol, profil):
            a.ref_metin = sp.tasarim_metni(yol)
            return yol
        a._tasarim_profili = profil
        return None


def _chatterbox_onbellegi() -> None:
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS as M
    asil, depo = M.from_pretrained, {}

    def onbellekli(**k):
        if "model" not in depo:
            depo["model"] = asil(**k)
        return depo["model"]
    M.from_pretrained = staticmethod(onbellekli)


def uret(is_: dict) -> dict:
    import soundfile as sf

    motor, profil = is_["motor"], sp.profil_al(is_["profil"])
    a = SimpleNamespace(temizle=False, derle=False, adim=profil.adim or 0, cfg=profil.cfg, stil=None, ref_metin=None,
                        ara=profil.ara or 0.25, dogal=True, lang="tr", exaggeration=0.65, _tasarim_profili=None)
    if motor == "chatterbox":
        # 0.92 yoğunluk konuşmayı hızlandırıp bozuyordu; ifadeli okuma için önerilen çift: ~0.7 / cfg ~0.3-0.4
        a.cfg = 0.4
        _chatterbox_onbellegi()
    else:
        sp._model_onbellegi()
    ref = referans_sec(motor, profil, a)

    uyarilar, sureler = [], []
    for no, satir in enumerate(is_["satirlar"]):
        metin = tts.metni_hazirla(satir["metin"])
        a.stil = sp.stil_birlestir(profil, satir.get("stil"))
        parcalar = tts.parcala(metin)
        a.dogal = len(parcalar) > 1     # tek parçada ham ses gerekir: kırpma, kesik son heceyi gizler
        en_iyi, kusur = None, None
        for d in range(DENEME):
            sp._tohumla(int(is_.get("tohum", 1)) * 100 + no * 10 + d)
            if motor == "chatterbox":
                wav, sr = tts.chatterbox_uret(parcalar, ref, a)
            else:
                wav, sr = tts.voxcpm_uret(motor, parcalar, ref, a)
            kusur = satir_kusuru(wav, sr, metin)
            if en_iyi is None or kusur is None:
                en_iyi = wav
            if kusur is None:
                break
            print(f"[otonom_tts] satır {no + 1} deneme {d + 1}: {kusur}", file=sys.stderr)
        if kusur in ("boş ya da geçersiz ses", "sessiz"):
            raise RuntimeError(f"satır {no + 1} üretilemedi: {kusur}")
        if kusur:
            uyarilar.append(f"satır {no + 1}: {kusur}")
        wav = sp.parca_kirp(en_iyi, sr)
        sf.write(satir["out"], wav / max(1.0, float(np.max(np.abs(wav))) / 0.95), sr)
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
