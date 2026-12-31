#!/usr/bin/env python3
"""Yeni çizilen klibe gören modelle bakar: kişi işini bırakıp kameraya mı bakıyor, sahnenin ana eşyası başka bir şeye mi dönüşüyor?

31 Aralık'ta yayınlanan videoda (b5t229ac) balta savuran adam kirişe değil kameraya baktı, elindeki balta da beş saniyede kancaya döndü.
otonom_klip_denetimi'nin ölçüleri görüntünün kendisine bakar, ne olduğunu bilmez; bu yüzden ikisini de geçirdi. Sorular klibin kendi
metninden çıkar, sınırlar arşivdeki videoların sahnelerinde ölçüldü (bkz. BAKIS, ESYA).

bak() Kandinsky'nin python'unda çağrılır, gören model üretimin python'undadır: ilk klipte ayrı süreçte açılır, video bitene dek açık kalır.
Açılamazsa ya da susarsa bir kez hata verir, sonraki kliplere bakılmaz; üretim hiçbir durumda durmaz.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import threading

import numpy as np

ANLAR = (.03, .2, .4, .6, .8, .96)      # klibin bakılan anları (sürenin payı)
BAKIS = 1.5                             # son beş anın toplamı buna ulaşırsa kusur: ~2 saniye bakış. Kısa bir göz kayması kusur değildir.
#                                         Son beş filmde kameraya bakan beş klip 1,64-3,87, öteki on iki klip en çok 1,00
ESYA = (.75, .45)                       # başta en az, sonda en çok bu kadar görünen eşya başka şeye dönmüştür (ya da yitmiştir)
YER_GB = 14                             # kartta boş yer: model 9 GB
SURE = 150                              # ilk soru modelin açılışını da bekler, sn
BAKIYOR = "Is a person in this image looking straight into the camera?"
# Kameraya bakması istenen kişi: konuşan, el sallayan, kameraya gülümseyen
_ISTENEN = re.compile(r"\bspeaks? to\b|\bselfie\b|\bfac(?:es|ing) the (?:camera|viewers?|lens|audience)\b|\b(?:look|star|gaz|glanc|smil|wav|wink|nod|grin|turn|point|talk|bow)\w*\s+(?:[\w-]+\s+){0,3}?"
                      r"(?:at|into|to|towards?)\s+(?:the\s+)?(?:camera|viewers?|lens|audience)\b", re.I)
_ESYA = re.compile(r"\bKey object:\s*(?:(?:the|an?|his|her|its|their)\s+)?([^,.;:|]{2,60})", re.I)
_BAGLAC = re.compile(r"\s+(?:of|with|in|on|from|to|for|that|which|made)\s.*$", re.I)


def sorular(metin: str) -> list[tuple[str, str]]:
    """Klibin metninden sorulacaklar: (kusurun adı, soru)."""
    s = [] if _ISTENEN.search(metin) else [("bakis", BAKIYOR)]
    if m := _ESYA.search(metin):
        ad = _BAGLAC.sub("", m[1]).split()[-1].lower()      # "the sulfur bottle" değil "bottle": model kükürdü göremez, şişeyi görür
        s.append(("esya", f"Can you see {ad if ad.endswith('s') and not ad.endswith('ss') else ('an ' if ad[0] in 'aeiou' else 'a ') + ad} in this image?"))
    return s


def karar(olculen: dict[str, list[float]]) -> list[str]:
    """Her soruya ANLAR'da verilen olasılıklardan kusurlar."""
    bakis, esya = olculen.get("bakis") or [], olculen.get("esya") or []
    return (["esya"] if esya and max(esya[:2]) >= ESYA[0] and max(esya[-2:]) <= ESYA[1] else []) + \
           (["bakis"] if sum(bakis[1:]) >= BAKIS else [])


class _Goz:
    """Gören modelin süreci: satır başına bir JSON istek, bir JSON yanıt."""

    def __init__(self):
        self.surec, self.kapali, self.bakis = None, False, 0.

    def sor(self, kareler: np.ndarray, soru: list[str]) -> list[list[float]]:
        ilk = self.surec is None
        if ilk:
            self.surec = subprocess.Popen([os.environ["MERT_ANA_PYTHON"], os.path.abspath(__file__)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                          env={**{a: d for a, d in os.environ.items() if a != "PYTHONPATH"}, "HF_HUB_OFFLINE": "1"})
        bekci = threading.Timer(SURE if ilk else SURE / 5, self.surec.kill)
        bekci.start()
        try:
            with tempfile.TemporaryDirectory() as klasor:
                yol = os.path.join(klasor, "kareler.npy")
                np.save(yol, kareler)
                self.surec.stdin.write(json.dumps({"kareler": yol, "sorular": soru}) + "\n")
                self.surec.stdin.flush()
                satir = self.surec.stdout.readline()
        finally:
            bekci.cancel()
        yanit = json.loads(satir) if satir else {"hata": "yanıt gelmedi"}
        if "hata" in yanit:
            raise RuntimeError(f"klip gözü: {yanit['hata']}")
        return yanit["p"]

    def kapat(self) -> None:
        self.kapali = True
        if self.surec:
            self.surec.kill()


_GOZ = _Goz()


def son_bakis() -> float:
    """En son bakılan klipte kameraya bakış ne kadar sürdü (0-5; BAKIS ve üstü kusur). İki çizim de kusurluysa az bakanı seçmek için."""
    return _GOZ.bakis


def bak(c: np.ndarray, metin: str) -> list[str]:
    """Klibin (T, H, W, 3) uint8 kusurları: "esya", "bakis". Göz ilk hatada kapanır, sonraki klipler sorulmadan geçer."""
    s, _GOZ.bakis = sorular(metin), 0.
    if not s or _GOZ.kapali or not os.environ.get("MERT_ANA_PYTHON") or os.environ.get("MERT_KLIP_GOZ") == "0":
        return []
    try:
        p = _GOZ.sor(np.stack([c[int(a * (len(c) - 1))] for a in ANLAR]), [x for _, x in s])
    except Exception:
        _GOZ.kapat()
        raise
    olculen = {ad: satir for (ad, _), satir in zip(s, p)}
    _GOZ.bakis = sum(olculen.get("bakis", [])[1:])
    print("[klip_goz] " + " | ".join(f"{ad} {' '.join(f'{x:.2f}' for x in y)}" for ad, y in olculen.items()), flush=True)
    return karar(olculen)


def _yanitla(evet_mi, istek: dict) -> list[list[float]]:
    from PIL import Image

    kareler = [Image.fromarray(x) for x in np.load(istek["kareler"])]
    return [[round(evet_mi(g, s), 3) for g in kareler] for s in istek["sorular"]]


def _servis() -> None:
    """Üretimin python'unda: istekleri stdin'den okur. Kitaplıkların yazdıkları yanıta karışmasın diye stdout onlara kapalıdır."""
    yanit = os.fdopen(os.dup(1), "w")
    os.dup2(2, 1)
    evet_mi = None
    for satir in sys.stdin:
        try:
            if evet_mi is None:
                import otonom_denetci
                import torch

                if torch.cuda.is_available() and torch.cuda.mem_get_info()[0] < YER_GB << 30:
                    raise RuntimeError(f"kartta {torch.cuda.mem_get_info()[0] >> 30} GB boş, {YER_GB} GB gerekir")
                evet_mi = otonom_denetci.goz_yukle("cuda" if torch.cuda.is_available() else "cpu")
            y = {"p": _yanitla(evet_mi, json.loads(satir))}
        except Exception as exc:
            y = {"hata": f"{type(exc).__name__}: {exc}"[:200]}
        yanit.write(json.dumps(y) + "\n")
        yanit.flush()


if __name__ == "__main__":
    _servis()
