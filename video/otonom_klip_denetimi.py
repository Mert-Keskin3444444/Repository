#!/usr/bin/env python3
"""Yeni çizilen klibi daha üretim sürerken denetler: kusurluysa bir kez başka tohumla yeniden çizilir, ikisinden iyisi videoya girer.

Bakılanlar: klibin ortasında başka görüntüye atlama, hiç kıpırdamayan görüntü, renklerin patlaması, ekranın kararması ve sırtı dönük
kahramanın kameraya dönüp uydurma bir yüz göstermesi. Sınırlar 28 Aralık'ta 25 ham klipte ve arşivdeki 9 videonun 51 sahnesinde ölçüldü:
hiçbiri takılmıyor, videolardaki 42 sahne geçişinin hepsi atlama diye bulunuyor. El, parmak ve yüz bozukluğu burada aranmaz: onu kareleri
çizerken otonom_denetci görür.

ciz() Kandinsky'nin python'unda çalışır, orada yüz bulucu yoktur: yüz denetimi üretimin python'uyla bu dosyayı çalıştırarak yapılır.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time

import numpy as np

FPS = 24
EN_COK = 2                  # bir videoda en çok bu kadar yeniden çizim: her biri A40'ta ~6 dk
TOHUM_KAY = 1000
# Komşu iki karenin farkı (0-255), yapı benzerliği ve çevredeki en büyük farka oranı. Gerçek atlamada fark 24-86, benzerlik en çok .71, oran
# 3'ün üstünde. Kamerayla birlikte takla atan robotta fark 20'ye çıkıyor, benzerlik .65'e iniyor ama çevresi de öyle: oran 1,1.
# Şimşekte görüntü hemen geri geldiği için ardışık iki fark da büyüktür, oran yine düşük kalır.
ATLAMA, BENZER, CEVRE = 20, .75, 2.5
KIPIRTI = 6                 # yarım saniyede en çok değişen onda birlik alanın farkı; en durgun sağlam sahnede 24
KARANLIK = 5                # ortalama ışık; en karanlık gece sahnesinde 22
ADLAR = {"atlama": "ortasında başka görüntüye atlıyor", "karanlik": "ekran kararıyor", "renk": "renkler patlıyor",
         "yuz": "sırtı dönük kahraman kameraya dönüyor", "donuk": "görüntü hiç kıpırdamıyor"}      # ağırdan hafife


def gri(c: np.ndarray, n: int = 4) -> np.ndarray:
    """(T, H, W, 3) uint8 klibin n'de birine küçültülmüş ışığı."""
    t, h, w = c.shape[0], c.shape[1] // n, c.shape[2] // n
    return np.stack([k[:h * n, :w * n].mean(-1, dtype=np.float32).reshape(h, n, w, n).mean((1, 3)) for k in c]) if t else np.zeros((0, h, w), np.float32)


def _benzerlik(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / max(1e-6, np.sqrt((a * a).sum() * (b * b).sum())))


def atlama_yeri(g: np.ndarray) -> int | None:
    """Görüntünün bir karede bambaşka bir görüntüye geçtiği yer; yoksa None."""
    fark = np.abs(np.diff(g, axis=0)).mean((1, 2))
    for i in np.flatnonzero(fark >= ATLAMA):
        cevre = np.concatenate([fark[max(0, i - 3):i], fark[i + 1:i + 4]])
        if fark[i] >= CEVRE * cevre.max(initial=0) and _benzerlik(g[i], g[i + 1]) < BENZER:
            return int(i) + 1
    return None


def kipirti(g: np.ndarray) -> float:
    """Yarım saniye arayla karelerin en çok değişen onda birlik alanının farkı, klip boyunca ortanca."""
    ara, b = FPS // 2, 6
    fark = np.abs(g[ara:] - g[:-ara])[::4]
    h, w = fark.shape[1] // b, fark.shape[2] // b
    alan = np.sort(fark[:, :h * b, :w * b].reshape(len(fark), h, b, w, b).mean((2, 4)).reshape(len(fark), -1), axis=1)
    return float(np.median(alan[:, int(.9 * alan.shape[1]):].mean(1)))


def denetle(c: np.ndarray) -> list[str]:
    """Klibin (T, H, W, 3) uint8 kusurları, ADLAR'daki adlarla."""
    from PIL import Image

    import otonom_kareler as k

    g, kusur = gri(c), []
    isik = g.mean((1, 2))
    if atlama_yeri(g) is not None:
        kusur.append("atlama")
    if isik[0] > 3 * KARANLIK and np.median(isik[-FPS // 2:]) < KARANLIK:
        kusur.append("karanlik")
    ilk = Image.fromarray(c[0])
    if max(k.renk_orani(Image.fromarray(x), ilk) for x in c[FPS // 2::FPS // 2]) > k.RENK_KABUL:
        kusur.append("renk")
    if kipirti(g) < KIPIRTI:
        kusur.append("donuk")
    return kusur


def yuz_dondu(yol: str, sure: float) -> bool:
    """Sırttan başlayan parçada kahraman kameraya döndü mü? Ölçü, biten videodaki uyarınınkiyle aynıdır (otonom_kandinsky.uydurulan_yuzler)."""
    import otonom_kandinsky
    import otonom_kapak

    return bool(otonom_kandinsky.uydurulan_yuzler(otonom_kapak.yuzleri_olc(yol), sure, [True]))


def _yuz_sor(c: np.ndarray) -> bool:
    """yuz_dondu'yu üretimin python'unda çalıştırır; yanıt gelmezse klip sağlam sayılır."""
    import otonom_render as render

    py = os.environ.get("MERT_ANA_PYTHON", "")
    if not py:
        return False
    with tempfile.TemporaryDirectory() as klasor:
        yol = os.path.join(klasor, "klip.mp4")
        render.video_yaz(c, yol, FPS)
        r = subprocess.run([py, os.path.abspath(__file__), yol, str(len(c) / FPS)], capture_output=True, text=True, timeout=90,
                           env={a: d for a, d in os.environ.items() if a != "PYTHONPATH"})
    if r.returncode:
        raise RuntimeError(r.stderr.strip()[-200:])
    return r.stdout.strip().endswith("DÖNDÜ")


def _kusurlar(c: np.ndarray, sirttan: bool, hatalar: list[str]) -> list[str]:
    """Denetimin kendi hatası klibi bozuk saymaz ve üretimi durdurmaz; hatalar'a eklenir."""
    kusur = []
    for bak in (lambda: denetle(c), lambda: ["yuz"] if sirttan and _yuz_sor(c) else []):
        try:
            kusur += bak()
        except Exception as exc:
            hatalar.append(f"{type(exc).__name__}: {exc}")
            print(f"[klip_denetimi] bakılamadı: {hatalar[-1]}", flush=True)
    return kusur


def _agirlik(kusur: list[str]) -> int:
    sira = list(ADLAR)[::-1]
    return sum(2 ** sira.index(k) for k in kusur)


class Denetim:
    """Bir videonun bütün parçaları için: yeniden çizim hakkını ve notları tutar."""

    def __init__(self, bildir=lambda yazi: None):
        self.kalan, self.notlar, self.bildir = EN_COK, [], bildir
        self.klip, self.sure, self.hatalar = 0, 0.0, []

    def _bak(self, c: np.ndarray, sirttan: bool) -> list[str]:
        t0 = time.time()
        kusur = _kusurlar(c, sirttan, self.hatalar)
        self.sure += time.time() - t0
        return kusur

    def ozet(self) -> str:
        """Videonun notlarına her zaman düşen satır: denetimin çalıştığı pod günlüğüne bakmadan görülür. Hiç bakılmadıysa boş."""
        if not self.klip:
            return ""
        return (f"klip denetimi: {self.klip} klibe bakıldı, {EN_COK - self.kalan} yeniden çizim, {self.sure:.0f} sn" +
                (f"; {len(self.hatalar)} bakış çalışmadı ({self.hatalar[-1][:120]})" if self.hatalar else ""))

    def en_iyi(self, ciz, tohum: int, ad: str, sirttan: bool = False):
        """ciz(tohum) -> (kareler, ses). Kusurlu klip bir kez yeniden çizilir; ikinci çizim daha iyi değilse ya da düşerse ilki kalır."""
        ilk = ciz(tohum)
        if os.environ.get("MERT_KLIP_DENETIMI", "1") == "0":        # aynı tohumla kıyas koşularında kapatılır
            return ilk
        self.klip += 1
        kusur = self._bak(ilk[0], sirttan)
        if not kusur:
            return ilk
        neden = ", ".join(ADLAR[k] for k in kusur)
        print(f"[klip_denetimi] {ad}: {neden}", flush=True)
        if self.kalan <= 0:
            self.notlar.append(f"DİKKAT: {ad} kusurlu kaldı ({neden}), yeniden çizim hakkı bitmişti")
            return ilk
        self.kalan -= 1
        self.bildir(f"{ad} yeniden çiziliyor, {neden}")
        try:
            yeni = ciz(tohum + TOHUM_KAY)
            yeni_kusur = self._bak(yeni[0], sirttan)
        except Exception as exc:
            self.notlar.append(f"DİKKAT: {ad} kusurlu kaldı ({neden}), ikinci çizim düştü: {type(exc).__name__}: {exc}"[:200])
            return ilk
        if _agirlik(yeni_kusur) >= _agirlik(kusur):
            self.notlar.append(f"DİKKAT: {ad} kusurlu kaldı ({neden}), ikinci çizim de düzeltmedi")
            return ilk
        self.notlar.append(f"{ad} üretim sırasında yeniden çizildi ({neden})" +
                           (f", kalan kusur: {', '.join(ADLAR[k] for k in yeni_kusur)}" if yeni_kusur else ", düzeldi"))
        return yeni


if __name__ == "__main__":
    print("DÖNDÜ" if yuz_dondu(sys.argv[1], float(sys.argv[2])) else "DÖNMEDİ")
