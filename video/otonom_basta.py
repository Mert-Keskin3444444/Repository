"""Sonu başta gösteren açılış: video, çözümden hemen önceki sahnenin en hareketli iki saniyesiyle açılır, sonra hikâye başından başlar.

Parça zaten çizilmiş görüntüden kesilir, hiçbir şey yeniden çizilmez. Son sahne hiç gösterilmez: dönüş sondan bir önceki, sonuç son sahnededir.
Parçanın müziği ve ortamı filmin o andaki kendi sesidir; üstüne senaryonun merak sözü okunur, geçiş yükselen bir sesle ve kesmeyle belli olur.
Hikâyenin kendi zamanları değişmez, son kodlamada hepsi parçanın boyu kadar kayar. Videonun dışında o kaymayı bilmesi gerekenler (kapağın anı,
sahne incelemesi, film birleştirme) boyu videonun yanındaki .basta dosyasından okur; dosya yoksa parça da yoktur.

Kapalıysa bu dosyanın hiçbir işlevi çalışmaz. Açan: işin "sonu_basta" alanı (video/telegram/ayar.js "acilis").
"""
from __future__ import annotations

import os
import re
import subprocess
from pathlib import Path
from typing import NamedTuple

import numpy as np

FPS = 60
EN_AZ_SN, EN_COK_SN = 2.0, 2.8      # kısası anlaşılmaz, uzunu hikâyenin başını bekletir
SOZSUZ_SN = 2.3
SOZ_BAS, SOZ_SON = 0.05, 0.35       # kaydın başında 0,12 sn sessizlik var; sözden sonra geçişin sesi duyulsun
SOZ_HARF = 60                       # uzunu iki saniyede ne okunur ne okunabilir
KENAR_SN = 0.6                      # içine düşen kesme uçlarından en az bu kadar uzakta: yarım saniyeden kısa plan göz kırpması gibi görünür
UC_KARE = 3                         # kesmenin tam karesi ölçülen andan bir iki kare kayabilir: komşu plandan kare sızmasın
DENK = 0.9                          # hareketi en canlı yerin bu kadarına ulaşan yerlerden en sonuncusu: çözüme en yakın an
OLCUM_FPS = 12
GECIS_DB = -5.0                     # sahne arasındaki hışırtı -12 dB'dir; burada zaman geri sarar, belirgin olsun


class Bas(NamedTuple):
    an: float           # parçanın görüntüdeki başı (sn)
    kare: int           # boyu, 60 fps kare
    kelimeler: list     # parçada görünen sözün altyazısı

    @property
    def sn(self) -> float:
        return self.kare / FPS


def soz(istek, metinler: list[str]) -> str:
    """Okunacak merak sözü. Boş, uzun ya da hikâyenin zaten söylediği bir söz ikinci kez okunmaz."""
    sade = lambda x: re.sub(r"\W+", " ", x.replace("I", "ı").replace("İ", "i").lower()).strip()
    x = " ".join(istek.split()) if isinstance(istek, str) else ""
    if not 0 < len(x) <= SOZ_HARF or not sade(x) or any(sade(x) in sade(m) for m in metinler):
        return ""
    return x if x[-1] in ".!?…" else x + "."       # altyazı ve ses, sözü hikâyenin ilk cümlesine bağlamasın


def ayir(satirlar, sahne: int) -> tuple[list, list]:
    """Okunan satırlar: (hikâyeninkiler, başa konan söz). Hikâyenin sahne satırlarından sonraki satır başa konan sözdür."""
    return [x for x in satirlar if x[0] < sahne], [x for x in satirlar if x[0] >= sahne]


def boy(sn: float | None, en_hizli: float) -> tuple[int, float]:
    """(kare, okuma hızı); söz yoksa ya da sığmıyorsa hız 0: yalnız yazılır."""
    for tempo in np.linspace(1.0, en_hizli, 7) if sn else ():
        if (t := SOZ_BAS + sn / tempo + SOZ_SON) <= EN_COK_SN:
            return round(max(t, EN_AZ_SN) * FPS), float(tempo)
    return round(SOZSUZ_SN * FPS), 0.0


def yerler(bas: float, son: float, kare: int, kesmeler=()) -> list[int]:
    """Parçanın sahne içinde başlayabileceği kareler; bir kesme yalnız parçanın ucunda ya da ucundan KENAR_SN uzakta olabilir."""
    ilk, sinir, pay = round(bas * FPS) + UC_KARE, round(son * FPS) - UC_KARE - kare, round(KENAR_SN * FPS)
    k = [round(x * FPS) for x in kesmeler]
    uygun = [i for i in range(ilk, sinir + 1) if all(x <= i - UC_KARE or x >= i + kare + UC_KARE or i + pay <= x <= i + kare - pay for x in k)]
    return uygun or list(range(ilk, sinir + 1))


def hareket(video: str, bas: float, son: float) -> np.ndarray:
    """Sahnenin karesinden karesine değişimi, saniyede OLCUM_FPS ölçüm. Kesme ve parlama hareket sayılmaz."""
    ham = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{bas:.3f}", "-t", f"{son - bas:.3f}", "-i", video, "-vf",
                          f"fps={OLCUM_FPS},scale=120:120,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=120).stdout
    kareler = np.frombuffer(ham[:len(ham) // 14400 * 14400], np.uint8).reshape(-1, 14400).astype(np.int16)
    fark = np.abs(np.diff(kareler, axis=0)).mean(axis=1)
    return np.minimum(fark, np.percentile(fark, 90)) if len(fark) else fark


def sec(video: str, sahneler: list[float], kare: int, kesmeler=()) -> float | None:
    """Parçanın görüntüdeki başı. sahneler: sahnelerin başladığı anlar (ilki hariç); üç sahneden azında gösterilecek ayrı bir an yoktur."""
    if len(sahneler) < 2 or not (aday := yerler(sahneler[-2], sahneler[-1], kare, kesmeler)):
        return None
    fark = hareket(video, sahneler[-2], sahneler[-1])
    if not len(fark):
        return aday[-1] / FPS
    canli = lambda i: fark[(a := round((i / FPS - sahneler[-2]) * OLCUM_FPS)):a + round(kare / FPS * OLCUM_FPS)].mean()
    puan = np.nan_to_num([canli(i) for i in aday])
    return aday[int(np.flatnonzero(puan >= DENK * puan.max())[-1])] / FPS


def sesi_ekle(hikaye_wav: str, film_wav: str, an: float, kare: int, donsun: bool) -> None:
    """Parçanın sesini hikâyenin sesinin başına ekler (hikaye_wav değişir). film_wav: hikâyenin sözleri yerine yalnız merak sözünün, görüntüdeki
    yerinde okunduğu aynı karışım; müziği, ortamı ve adım sesleri böylece görüntüye uyar. donsun: Short bitince başa döner; sonu, parçanın
    hemen öncesindeki müziğe bağlanır ki dönüşte sessizlik duyulmasın."""
    import muzik_kutuphanesi as mk
    import otonom_audio as oa
    import sfx_miks as sm

    film, hikaye = mk.oku(film_wav, 2), mk.oku(hikaye_wav, 2).copy()
    a, n, m = round(an * oa.SR), kare * oa.SR // FPS, round(oa.SON_SONME * oa.SR)
    ham = film[a:a + n]
    parca = oa.yayin_seviyesi(ham).copy()
    kazanc = sm.rms(parca) / max(sm.rms(ham), 1e-9)
    if donsun and a >= m and len(hikaye) >= m:
        hikaye[-m:] += film[a - m:a] * np.float32(kazanc) * np.linspace(0, 1, m, dtype=np.float32)[:, None]
    uc = oa.SR // 100
    parca[-uc:] *= np.linspace(1, 0, uc, dtype=np.float32)[:, None]
    gecis = sm.gecis_sesi(oa.SR, tohum=75) * np.float32(sm.rms(parca) * 10 ** (GECIS_DB / 20))
    kuyruk = round(sm.GECIS_SON * oa.SR)                    # geçiş sesinin kesmeden sonraya sarkan ucu
    parca[-(len(gecis) - kuyruk):] += gecis[:-kuyruk]
    hikaye[:kuyruk] += gecis[-kuyruk:]
    # Hikâyenin sesi yeniden sınırlayıcıdan geçmez, o sesi 5 ms geciktirirdi: yalnız eklenenin taştığı yer kırpılır.
    tavan = 10 ** ((oa.TAVAN_DBTP - 0.5) / 20)
    ses = np.clip(np.concatenate([oa._sinirla(parca, 0.0), hikaye]), -tavan, tavan)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", hikaye_wav + ".yeni.wav"],
                   input=ses.astype(np.float32).tobytes(), check=True)
    os.replace(hikaye_wav + ".yeni.wav", hikaye_wav)


def yazi(metin: str, kare: int) -> list[tuple[float, float, str]]:
    """Okunamayan sözün altyazısı: kelimeler parçaya harf sayısına göre yayılır."""
    k = metin.split()
    sinir = np.cumsum([0] + [len(x) + 1 for x in k], dtype=float)
    t = SOZ_BAS + sinir / sinir[-1] * (kare / FPS - SOZ_BAS - SOZ_SON)
    return [(float(t[i]), float(t[i + 1]), x) for i, x in enumerate(k)]


def kirp(kelimeler: list, kare: int) -> list[tuple[float, float, str]]:
    """Altyazı son kelimeden sonra yarım saniye daha durur (otonom_altyazi.olaylar): söz hikâyenin ilk karesinde görünmesin."""
    return [(a, max(a, min(b, kare / FPS - .5)), x) for a, b, x in kelimeler]


def isaretle(video: str, sn: float) -> None:
    yol = Path(video + ".basta")
    yol.write_text(f"{sn:.3f}", encoding="utf-8") if sn else yol.unlink(missing_ok=True)


def suresi(video: str) -> float:
    """Videonun başındaki parçanın boyu (sn); parça yoksa 0."""
    try:
        return float(Path(video + ".basta").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return 0.0
