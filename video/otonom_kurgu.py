"""Sahne içi kurgu: 5 saniyelik ana planın ortasına aynı anın yakın planını (ara plan) keser.

24 Aralık 2026'da yedi yapay zeka filminin kesmeleri ölçüldü. Bol planlı filmlerde (Runway birincisi, Kling 4.0'ın "Monsters"ı)
planların ortancası 1,75-2 sn; aynı an geniş plan, ele, eşyaya ya da yüze yakın plan ve yine geniş planla anlatılıyor. Bizde her sahne
5 sn'lik tek plandı. Ara planın altında ana plan ve söz akmaya devam eder: videonun süresi, sözün, altyazının ve müziğin yeri değişmez.

Ara plan ana plandan kırpılmaz (netlik düşerdi); öteki sahneler gibi aynı ana görselden çizilir ve kendi Wan klibinden alınır.
"""
from __future__ import annotations

from otonom_kareler import yerlere_ayir

SAHNE_BASINA = 3        # her 3 sahneye 1 ara plan: her biri A40'ta ~8 dk ek üretim
BAS_SN = 1.7            # ana plan önce olayı ve yeri tanıtır
SURE_SN = 1.8
KLIP_BAS_SN = 0.5       # Wan klibi ilk kareden durağan başlar; hareketin oturduğu yerden alınır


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


def kesim(kare: int, ara_kare: int, fps: float) -> tuple[int, int, int] | None:
    """(ana planda ilk kare, ana planda bitiş karesi, ara klipte ilk kare); klip kesmeye yetmiyorsa None."""
    bas, boy, klip = (round(x * fps) for x in (BAS_SN, SURE_SN, KLIP_BAS_SN))
    return (bas, bas + boy, klip) if bas + boy < kare and klip + boy <= ara_kare else None
