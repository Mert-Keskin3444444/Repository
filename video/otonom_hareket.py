"""Wan'a giden metni gerçek zamanlı harekete çevirir.

24 Aralık 2026: 7 videonun 34 sahnesinde hareket ağır çekim gibiydi (koşan adam 5 saniyede 4 adım). 60 fps ve kurgu süreyi
bozmuyor; yavaşlık çizimde oluşuyor. İlk kareyi çizen model ile kareyi oynatan model aynı metni okuyordu: eylem uzun görünüm
tarifinin arkasında kalıyor, "film still", "film frame" ve "slowly" gibi sözler durağanlık istiyordu.
Kareleri çizen model (otonom_kareler) worker'ın metnini değişmeden almaya devam eder.
"""
from __future__ import annotations

import re

from otonom_kareler import yerlere_ayir

NEGATIF = "慢动作，慢镜头，升格镜头，动作迟缓，slow motion"
TEMPO = ("Everything happens at natural real-time speed: quick, decisive movement with real weight and momentum, "
         "already under way in the first frame and never pausing.")
_YAVAS = re.compile(r",?\s*\b(?:in|with)\s+(?:super |extreme )?slow[- ]motion\b|\b(?:slow[- ]motion|slowly|slow|gradually|unhurriedly)\b(?:,(?=\s+\w+\s))?", re.I)
_DURAGAN = re.compile(r"\bfilm (?:still|frame)\b", re.I)


def _temizle(metin: str) -> str:
    metin = re.sub(r"\s{2,}", " ", _YAVAS.sub("", metin))
    metin = re.sub(r"\s+([,.;!?])", r"\1", metin)
    metin = re.sub(r"\ban(?= [bcdfgjklmnpqrstvwxyz])", "a", metin)
    metin = re.sub(r"\ba(?= [aeio])", "an", metin)
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m[1] + m[2].upper(), metin.strip())


def hareket_metni(sahneler: list[str]) -> dict[str, str]:
    """{worker'ın sahne metni: Wan'a gidecek metin}. Eylem başa alınır, ardından tempo, stil, kahraman ve yer gelir:
    görünüm zaten ilk karede var. Metin parçalara ayrılamazsa yalnız yavaşlatan sözler çıkarılır."""
    farkli = list(dict.fromkeys(sahneler))
    _, _, ozel, son, _ = yerlere_ayir(farkli)
    sonuc = {}
    for s, o in zip(farkli, ozel):
        bas, ayrildi, kuyruk = s.partition(o) if o else (s, "", "")
        if not ayrildi or not bas.strip():
            bas, o, kuyruk = "", s[:len(s) - len(son)] if son and s.endswith(son) else s, son if s.endswith(son) else ""
        stil = _DURAGAN.sub("film footage", kuyruk.strip())
        sonuc[s] = " ".join(x for x in (_temizle(o), TEMPO, stil, bas.strip()) if x)
    return sonuc
