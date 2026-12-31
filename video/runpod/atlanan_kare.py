"""Video modelinin saniyede bir kare atladığı adımları bulur ve 60 fps'e çevrilirken onları iki kat uzun gösterir.

Kandinsky 25 kareden 24'e indirilmiş videolarla da eğitilmiş: bazı kliplerde hareket her 24 karede bir, tek adımda iki kat ilerliyor (1,45'ten 2,86
piksele). Göz bunu saniyede bir takılma olarak görür. 24 Aralık'ın üç ham klibinden ikisinde ve 30 Aralık alz5c0g9'un son sahnesinde beş kezin
beşinde aynı yerde ölçüldü. Yalnız numpy ve ffmpeg ister: üretim, 60 fps adımı ve büyütme denetimi aynı ölçüyü kullanır."""
from __future__ import annotations

import subprocess
from fractions import Fraction

import numpy as np

DONGU = 24                      # döngü, kare
KAT, HER, FARK = 1.4, 1.2, 0.25     # döngünün o adımında hareketin komşularına oranı: ortancası, en azı ve öteki adımlardan üstünlüğü
EN, BOY = 234, 416


def farklar(yol: str) -> list[float]:
    """Art arda karelerin ortalama ışık farkı, küçük boyda."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", yol, "-an", "-vf", f"scale={EN}:{BOY}:flags=area,format=gray", "-vsync", "0", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    onceki, cikan = None, []
    while len(ham := p.stdout.read(EN * BOY)) == EN * BOY:
        k = np.frombuffer(ham, np.uint8).astype(np.float32)
        if onceki is not None:
            cikan.append(float(np.abs(k - onceki).mean()))
        onceki = k
    p.stdout.close()
    p.wait()
    return cikan


def sahnede(fark, bas: int, son: int) -> list[int]:
    """[bas, son) sahnesinde içinden bir kare eksik adımlar (i: i ile i + 1 arası). fark[i]: i ile i + 1'in farkı."""
    d = np.asarray(fark[bas:son - 1], float)
    if len(d) < 3 * DONGU - 4:
        return []
    oran = np.array([d[i] / max(np.median(np.r_[d[max(0, i - 3):i], d[i + 1:i + 4]]), 0.05) for i in range(len(d))])
    evreler = [oran[e or DONGU::DONGU] for e in range(DONGU)]        # ilk adım sayılmaz: klibin ilk iki karesi neredeyse aynıdır
    orta = np.array([np.median(x) for x in evreler])
    e = int(orta.argmax())
    otekiler = np.delete(orta, [(e - 1) % DONGU, e, (e + 1) % DONGU])
    if len(evreler[e]) < 3 or orta[e] < KAT or evreler[e].min() < HER or otekiler.max() > orta[e] - FARK:
        return []
    return [bas + i for i in range(e or DONGU, len(d), DONGU)]


def _sahneler(n: int, kesmeler) -> list[tuple[int, int]]:
    sinir = [0, *sorted({k for k in kesmeler if 0 < k < n}), n]
    return [*zip(sinir, sinir[1:])]


def bul(yol: str, kesmeler=()) -> list[int]:
    """Videodaki atlanan adımlar. kesmeler: sahnelerin başladığı kareler; her sahne ayrı klip olduğu için ayrı bakılır."""
    fark = farklar(yol)
    return [i for a, b in _sahneler(len(fark) + 1, kesmeler) for i in sahnede(fark, a, b)] if fark else []


def anlar(n: int, atlanan=(), kesmeler=()) -> list:
    """Her kaynak karesinin videodaki anı (kaynak karesi cinsinden, n + 1 değer). Atlanan adım iki kat uzun sürer, sahnenin süresi değişmez."""
    atlanan, cikan = set(atlanan), []
    for a, b in _sahneler(n, kesmeler):
        katlar = [2 if i in atlanan else 1 for i in range(a, b)]
        kat, t = Fraction(b - a, max(1, sum(katlar))), Fraction(a)
        for k in katlar:
            cikan.append(t)
            t += k * kat
    return [*cikan, Fraction(n)]
