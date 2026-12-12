"""Kare zincirleme (Sprint 2): her klip bir öncekinin son karesinden başlar, klip geçişlerinde
sahne/ışık/karakter sıçraması olmaz. Saf numpy; GPU'suz test edilir. Boru hattına bağlı değil:
klip üretimi `uret_klip` geri çağrısıyla dışarıdan verilir (Wan2.2-I2V-A14B, sahte boru hattı ...).

Akış (klip k):
  1. Başlangıç karesi: k=0 ya da kesim olan klipte `capa(k)` (kullanıcı görseli / Z-Image-Turbo);
     aksi halde klip k-1'in çözülmüş, kayıpsız son karesi.
  2. Üretim + klip bazlı QC: kusurlu klip, sonraki klip başlamadan yeniden üretilir; yoksa kusurlu
     son kare sonraki tüm kliplere taşınır.
  3. Bağlantı noktası renk eşleme: LAB ortalama/sapması yalnızca ilk karede önceki son kareye
     tam eşlenir, `RENK_GECIS` karede sıfıra iner. Klibin geri kalanı ve prompttaki bilinçli ışık
     değişimi (gün batımı, lamba yanması) korunur. Kesimde kapalı.
  4. Tekrar kare: zincirli klibin ilk karesi önceki son kareyle aynı sahne; atılır (geçişte donma yok).
"""
from __future__ import annotations

from typing import Callable, Optional, Sequence

import numpy as np

RENK_GECIS = 16          # kare (16 fps'te ~1 sn)
SAPMA_SINIR = (0.5, 2.0)  # LAB sapma oranı sınırı: aşırı düzeltme olmasın


def kareye(frame) -> np.ndarray:
    """PIL / float [0,1] / uint8 kare -> uint8 HWC."""
    arr = np.asarray(frame)
    if arr.dtype != np.uint8:
        arr = (np.clip(arr, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)
    if arr.ndim == 2:
        arr = np.repeat(arr[..., None], 3, axis=2)
    return arr[..., :3]


def kareler(frames) -> list:
    """Boru hattı çıktısı (liste ya da (F,H,W,3) dizi) -> uint8 kare listesi."""
    return [kareye(f) for f in frames]


def son_kare(frames) -> np.ndarray:
    return kareye(frames[-1])


# --- sRGB <-> CIELAB (D65), vektörel ---
_M = np.array([[0.4124564, 0.3575761, 0.1804375],
               [0.2126729, 0.7151522, 0.0721750],
               [0.0193339, 0.1191920, 0.9503041]])
_M_INV = np.linalg.inv(_M)
_BEYAZ = np.array([0.95047, 1.0, 1.08883])


def rgb_lab(rgb_u8: np.ndarray) -> np.ndarray:
    c = rgb_u8.astype(np.float64) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    xyz = c @ _M.T / _BEYAZ
    d = 6 / 29
    f = np.where(xyz > d ** 3, np.cbrt(xyz), xyz / (3 * d * d) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def lab_rgb(lab: np.ndarray) -> np.ndarray:
    fy = (lab[..., 0] + 16) / 116
    f = np.stack([fy + lab[..., 1] / 500, fy, fy - lab[..., 2] / 200], -1)
    d = 6 / 29
    xyz = np.where(f > d, f ** 3, 3 * d * d * (f - 4 / 29)) * _BEYAZ
    c = xyz @ _M_INV.T
    c = np.clip(c, 0.0, 1.0)
    c = np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
    return (np.clip(c, 0.0, 1.0) * 255.0 + 0.5).astype(np.uint8)


def renk_esle(frames: Sequence, ref, gecis: int = RENK_GECIS) -> list:
    """Bağlantı noktasında renk eşleme: düzeltme klibin ilk karesinden hesaplanır, ilk karede tam
    uygulanır ve `gecis` karede doğrusal olarak sıfıra iner. -> uint8 kare listesi."""
    out = kareler(frames)
    if not out or gecis <= 0:
        return out
    lab_ref, lab0 = rgb_lab(kareye(ref)), rgb_lab(out[0])
    mu_r, sd_r = lab_ref.reshape(-1, 3).mean(0), lab_ref.reshape(-1, 3).std(0)
    mu_0, sd_0 = lab0.reshape(-1, 3).mean(0), lab0.reshape(-1, 3).std(0)
    oran = np.clip(sd_r / np.maximum(sd_0, 1e-6), *SAPMA_SINIR)
    for k in range(min(gecis, len(out))):
        w = 1.0 - k / gecis
        lab = rgb_lab(out[k]) if k else lab0
        esli = (lab - mu_0) * oran + mu_r
        out[k] = lab_rgb(lab + w * (esli - lab))
    return out


def _alignment_skoru(karar: dict) -> Optional[float]:
    """QC sonucundan CLIP alignment skorunu çıkarır (yoksa None)."""
    return karar.get("checks", {}).get("alignment", {}).get("score")


def zincir_uret(
    uret_klip: Callable[[int, np.ndarray, int], Sequence],
    n_klip: int,
    capa: Callable[[int], np.ndarray],
    kesimler: Optional[Sequence[bool]] = None,
    qc: Optional[Callable[[int, list], dict]] = None,
    max_deneme: int = 2,
    renk: bool = True,
    log: Callable[[str], None] = print,
    scene_prompts: Optional[Sequence[Optional[str]]] = None,
) -> list:
    """Klipleri zincirleme üretir. -> her klip için uint8 kare listesi (zincirli kliplerde ilk kare atılmış).

    uret_klip(k, baslangic_karesi, deneme) -> kareler   (deneme 0'dan; tohumu değiştirmek için)
    capa(k) -> başlangıç karesi (k=0 ve kesim olan klipler)
    qc(k, kareler, **kwargs) -> {"reroll": bool, ...}  (qc_kapisi.run_vision_qc sonucu biçiminde)
    scene_prompts: her klip için sahne-bazlı CLIP prompt'u (None ise global prompt kullanılır).
                   qc callable'ı keyword arg olarak `prompt` almayı desteklemelidir.
    """
    # qc_kapisi.LOW_QUALITY_MIN_SCORE ile senkron tutulmalı
    _LOW_QUALITY_MIN_SCORE = 0.12

    kesimler = list(kesimler or [])
    max_deneme = max(1, int(max_deneme))   # 0/negatif: klip hiç üretilmeyip UnboundLocalError veriyordu
    scene_prompts = list(scene_prompts) if scene_prompts else []
    sonuc: list = []
    onceki = None
    for k in range(n_klip):
        zincirli = k > 0 and not (k < len(kesimler) and kesimler[k])
        bas = son_kare(onceki) if zincirli else kareye(capa(k))
        en_iyi_skor: Optional[float] = None
        en_iyi_frames = None
        en_iyi_karar: dict = {}
        sahne_prompt = scene_prompts[k] if k < len(scene_prompts) else None
        for deneme in range(max_deneme):
            frames = kareler(uret_klip(k, bas, deneme))
            if len(frames) < 2:
                raise RuntimeError(f"klip {k + 1}: boru hattı {len(frames)} kare döndürdü (en az 2 gerekir)")
            try:
                qc_kwargs = {}
                if sahne_prompt is not None:
                    qc_kwargs["prompt"] = sahne_prompt
                karar = (qc(k, frames, **qc_kwargs) if qc else {}) or {}
            except Exception as exc:  # QC üretimi durdurmaz (workers sarmalayıcısı da böyle; diğer çağıranlar için)
                log(f"[zincir] klip {k + 1} QC hatası, atlandı: {exc}")
                karar = {}
            # best-of-N: en yüksek CLIP skorlu denemeyi takip et
            skor = _alignment_skoru(karar)
            if skor is not None and (en_iyi_skor is None or skor > en_iyi_skor):
                en_iyi_skor = skor
                en_iyi_frames = frames
                en_iyi_karar = karar
            if not karar.get("reroll") or deneme == max_deneme - 1:
                break
            log(f"[zincir] klip {k + 1} QC reddetti ({', '.join(karar.get('errors', [])) or 'neden yok'}); "
                f"yeniden üretiliyor ({deneme + 2}/{max_deneme})")
        if karar.get("reroll"):
            # best-of-N fallback: tüm denemeler başarısız → en yüksek skorlu denemeyi kullan (eşik altı)
            # Net kural (server_main._uret_birlestir_vision ile aynı): skor varsa her zaman en iyi deneme;
            # eşik üstü low_quality_warning, altı qc_failed. Skor yoksa son deneme (qc_failed).
            if en_iyi_skor is not None and en_iyi_frames is not None:
                frames = en_iyi_frames
                durum = "low_quality_warning" if en_iyi_skor >= _LOW_QUALITY_MIN_SCORE else "qc_failed"
                karar = {**en_iyi_karar, "status": durum, "best_score": round(en_iyi_skor, 4)}
                log(f"[zincir] klip {k + 1} QC'den {max_deneme} denemede geçemedi; "
                    f"best-of-N: en iyi deneme skor={en_iyi_skor:.3f} ({durum}, uyarı ile teslim)")
            else:
                karar = {**karar, "status": "qc_failed"}
                log(f"[zincir] klip {k + 1} QC'den {max_deneme} denemede geçemedi; uyum skoru yok, "
                    f"en son üretimle devam (qc_failed)")
        if zincirli:
            if renk:
                frames = renk_esle(frames, bas)
            frames = frames[1:]
        log(f"[zincir] klip {k + 1}/{n_klip}: {'önceki son kareden' if zincirli else 'çapa kareden'}, "
            f"{len(frames)} kare")
        sonuc.append(frames)
        onceki = frames
    return sonuc
