"""Sahne içi kurgu: 5 saniyelik ana planın ortasına aynı anın yakın planını (ara plan) keser.

24 Aralık 2026'da yedi yapay zeka filminin kesmeleri ölçüldü. Bol planlı filmlerde (Runway birincisi, Kling 4.0'ın "Monsters"ı)
planların ortancası 1,75-2 sn; aynı an geniş plan, ele, eşyaya ya da yüze yakın plan ve yine geniş planla anlatılıyor. Bizde her sahne
5 sn'lik tek plandı. Ara planın altında ana plan ve söz akmaya devam eder: videonun süresi, sözün, altyazının ve müziğin yeri değişmez.

Ara plan ana plandan kırpılmaz (netlik düşerdi); öteki sahneler gibi aynı ana görselden çizilir ve kendi Wan klibinden alınır.
"""
from __future__ import annotations

import subprocess

import numpy as np

from otonom_kareler import yerlere_ayir

SAHNE_BASINA = 3        # her 3 sahneye 1 ara plan: her biri A40'ta ~8 dk ek üretim
BAS_SN = 1.7            # ana plan önce olayı ve yeri tanıtır
SURE_SN = 1.8
KLIP_BAS_SN = 0.5       # Wan klibi ilk kareden durağan başlar; hareketin oturduğu yerden alınır
CANLI_ORAN = 0.9        # hareketi klibin en canlı yerinin bu kadarına ulaşan yer onunla denk sayılır


def ara_sec(ara_cekimler, sahne: int, kurgu: str = "") -> list[tuple[int, str]]:
    """[(sahne no, prompt)], sıralı. Açılış sahnesine, art arda iki sahneye ve sınırdan fazlasına konmaz; bozuk kayıt atlanır."""
    if kurgu == "sade" or not isinstance(ara_cekimler, list):
        return []
    secilen: dict[int, str] = {}
    for a in ara_cekimler:
        try:
            no, prompt = int(a["sahne"]) - 1, " ".join(str(a["prompt"] or "").replace("|||", " ").split())
        except (KeyError, TypeError, ValueError):
            continue
        if prompt and 0 < no < sahne and not {no - 1, no, no + 1} & set(secilen) and len(secilen) < sahne // SAHNE_BASINA:
            secilen[no] = prompt
    return sorted(secilen.items())


def bozmayan(sahneler: list[str], aralar: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Ana sahnelerin ayrımını değiştirmeyen ara planlar. Kare ve hareket kodu kahramanı, dünyayı ve stili bütün promptların ortak
    başından ve sonundan ayırır: kahramanla başlamayan ya da stille bitmeyen tek bir ara plan, bütün sahnelerin metnini bozardı."""
    def ayrim(liste):
        kahraman, bas, ozel, son, yerler = yerlere_ayir(liste)
        return kahraman, bas, ozel[:len(sahneler)], son, yerler[:len(sahneler)]
    kalan: list[tuple[int, str]] = []
    for a in aralar:
        if ayrim([*sahneler, *(p for _, p in kalan), a[1]]) == ayrim(sahneler):
            kalan.append(a)
    return kalan


def en_canli(yol: str, fps: float) -> int | None:
    """Ara klibin kesileceği ilk kare: en hareketli SURE_SN saniyenin başı (denk yerlerden en erkeni:
    klip ilerledikçe görüntü ilk kareden uzaklaşır). 24 Aralık denemesinde halata çarpan dalga klibin ilk 0,75
    saniyesindeydi (kare farkı 7, sonrasında 1,5); sabit 0,5. saniyeden kesince videoya dalganın yalnız sonu girdi.
    Klip okunamazsa ya da KLIP_BAS_SN zaten yeterince canlıysa None."""
    try:
        ham = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vf", "scale=120:120,format=gray", "-f", "rawvideo", "-"],
                             capture_output=True, check=True, timeout=120).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    kareler = np.frombuffer(ham[:len(ham) // 14400 * 14400], np.uint8).reshape(-1, 14400).astype(np.int16)
    boy, klip = round(SURE_SN * fps), round(KLIP_BAS_SN * fps)
    if len(kareler) < klip + boy:
        return None
    fark = np.abs(np.diff(kareler, axis=0)).mean(axis=1)
    fark = np.minimum(fark, np.percentile(fark, 90))        # tek karelik bozulma ya da parlama hareket sayılmaz
    puan = np.convolve(fark, np.ones(boy - 1), "valid")     # boy karelik parçanın içindeki boy - 1 geçiş
    return None if puan[klip] >= CANLI_ORAN * puan.max() else int(np.argmax(puan >= CANLI_ORAN * puan.max()))


def kesim(kare: int, ara_kare: int, fps: float, klip: int | None = None) -> tuple[int, int, int] | None:
    """(ana planda ilk kare, ana planda bitiş karesi, ara klipte ilk kare); klip kesmeye yetmiyorsa None."""
    bas, boy = round(BAS_SN * fps), round(SURE_SN * fps)
    klip = round(KLIP_BAS_SN * fps) if klip is None else klip
    return (bas, bas + boy, klip) if bas + boy < kare and klip + boy <= ara_kare else None
