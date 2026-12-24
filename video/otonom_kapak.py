"""Mert Engine — tıklatan kapak: videonun en net ve canlı karesi + iri, renkli, az sözcüklü yazı.

Kare, yazı basılmamış görüntüden alınır (altyazı kapağa karışmaz). Yazı kahramanın yüzünü kapatmayan bölgeye konur. Yalnız ffmpeg ve numpy ister; PIL varsa yazı ölçüsü kesinleşir.
"""
from __future__ import annotations

import itertools
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK / "runpod")]

import otonom_altyazi as oy  # noqa: E402

KENAR = 1280
KUCUK = 160             # kareler puanlanırken uzun kenar
ORNEK_FPS = 4
SONU_GOSTERME = .75     # kapak videonun sonunu ele vermesin: yalnız ilk %75'ten seçilir


def _kareler(video: str, w: int, h: int) -> np.ndarray:
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-vf", f"fps={ORNEK_FPS},scale={w}:{h}:flags=area", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True, check=True, timeout=300).stdout
    return np.frombuffer(ham, np.uint8).reshape(-1, h, w, 3)


def _ayrinti(gri: np.ndarray) -> np.ndarray:
    g = np.zeros_like(gri)
    g[:-1, :-1] = np.abs(np.diff(gri, axis=0))[:, :-1] + np.abs(np.diff(gri, axis=1))[:-1]
    return g


def puanla(kareler: np.ndarray) -> np.ndarray:
    """Her karenin çekiciliği: netlik, kontrast ve renk canlılığı; çok karanlık ya da patlamış kare geriye düşer."""
    olcum = []
    for k in kareler:
        x = k.astype(np.float32)
        gri = x.mean(2)
        olcum.append((np.log1p(_ayrinti(gri).mean()), gri.std(), (x.max(2) - x.min(2)).mean(), -abs(gri.mean() - 115)))
    o = np.array(olcum)
    z = (o - o.mean(0)) / (o.std(0) + 1e-6)
    return z @ np.array([1.0, .6, .6, .5])


BOS_SOZ = set("bunu buna bunun bunlar şunu onun onu onlar kimse neden nasıl niçin için gibi daha sonra önce şimdi kadar hiçbir sadece yalnız bile".split())


def _kokler(metin: str) -> list[str]:
    return [k for k in re.findall(r"\w+", metin.replace("İ", "i").replace("I", "ı").lower()) if len(k) >= 4 and k not in BOS_SOZ]


def ilgili_anlar(yazi: str, sahneler) -> list[tuple[float, float]]:
    """Sözü kapak yazısıyla en çok ortak kök taşıyan sahnelerin (başlangıç, bitiş) aralıkları. "DALGAYI DURDUR" yazan
    kapakta dalgasız kapı sahnesi çıkmıştı. sahneler: [(başlangıç, bitiş, söz)]. Ortak kök yoksa boş."""
    def ortak(a: str, b: str) -> bool:      # dalgayı ~ dalganın: ek değişir, kök aynı kalır
        n = len(os.path.commonprefix((a, b)))
        return n >= 4 and n >= .6 * min(len(a), len(b))
    kok = _kokler(yazi)
    puan = [sum(any(ortak(k, s) for s in _kokler(soz)) for k in kok) for _, _, soz in sahneler]
    return [(a, b) for (a, b, _), p in zip(sahneler, puan) if p and p == max(puan)]


def yazi_yeri(kare: np.ndarray) -> tuple[float, float, float, float]:
    """Yazı kutusu (sol, üst, sağ, alt; 0-1). Dikeyde hep alt bant, yatayda sol ya da sağ yarı: hangisi sakinse."""
    h, w = kare.shape[:2]
    # Dikeyde baş hemen her karede üst banttadır ve koyu saç "sakin" ölçülür: Selin videosunda (0x158io7) yazı başı örttü.
    # Alt uç boş kalır, orada arayüz vardır.
    if h > w:
        return .06, .56, .94, .85
    # Yatayda sağ alt köşe boş kalır: YouTube oraya süreyi basar.
    kutular = ((.04, .12, .53, .84), (.47, .12, .96, .84))
    a = _ayrinti(kare.astype(np.float32).mean(2))
    return min(kutular, key=lambda k: a[int(k[1] * h):int(k[3] * h), int(k[0] * w):int(k[2] * w)].mean())


def dizgi(yazi: str, en: float, boy: float) -> list[tuple[str, int]]:
    """Yazıyı kutuyu en çok dolduran satırlara böler: [(satır, harf boyu)]. Her satır kendi enine göre büyür."""
    olcu, k = oy._olcer(), yazi.split()
    en_iyi, alan = [], 0.0
    for n in range(1, min(4, len(k)) + 1):
        for kes in itertools.combinations(range(1, len(k)), n - 1):
            satir = [" ".join(k[a:b]) for a, b in zip((0, *kes), (*kes, len(k)))]
            fs = [min(en / olcu(s), boy * .5) for s in satir]
            fs = [min(f, 1.9 * min(fs)) for f in fs]                    # satırlar arasında uçurum olmasın
            oran = min(1.0, boy / (sum(fs) * .92))
            a = sum((f * oran) ** 2 * olcu(s) for f, s in zip(fs, satir))
            if a > alan:
                en_iyi, alan = [(s, int(f * oran)) for f, s in zip(fs, satir)], a
    return en_iyi


def kapak_ass(yazi: str, kutu, w: int, h: int, renk: str, rozet: str = "") -> str:
    import shorts
    sol, ust, sag, alt = kutu[0] * w, kutu[1] * h, kutu[2] * w, kutu[3] * h
    satirlar = dizgi(shorts.esc(shorts.tr_upper(yazi)), sag - sol, alt - ust)
    toplam = sum(f for _, f in satirlar) * .92
    x, y = (sol + sag) / 2, (ust + alt) / 2 - toplam / 2
    olay = lambda katman, metin: f"Dialogue: {katman},0:00:00.00,0:00:10.00,K,,0,0,0,,{metin}"
    pay = .05 * h
    out = [olay(0, f"{{\\an7\\pos(0,0)\\1c&H000000&\\1a&H78&\\bord0\\blur{round(min(w, h) * .09)}\\p1}}"
                   f"m {sol - pay:.0f} {y - pay:.0f} l {sag + pay:.0f} {y - pay:.0f} {sag + pay:.0f} {y + toplam + pay:.0f} {sol - pay:.0f} {y + toplam + pay:.0f}")]
    vurgu = max(range(len(satirlar)), key=lambda i: (satirlar[i][1], i))        # en iri satır renkli
    for i, (s, f) in enumerate(satirlar):
        y += f * .46
        yer = f"\\an5\\pos({x:.0f},{y:.0f})\\frz2.5\\fs{f}"
        if i == vurgu:
            out.append(olay(1, f"{{{yer}\\1a&HFF&\\3c{renk}\\3a&H30&\\bord{max(3, f // 9)}\\blur{max(2, f // 9)}}}{s}"))
        out.append(olay(2, f"{{{yer}\\1c{renk if i == vurgu else oy.BEYAZ}\\3c&H000000&\\bord{max(2, f // 14)}\\shad{max(1, f // 28)}}}{s}"))
        y += f * .46
    if rozet:
        b = round(min(w, h) * .062)
        # Kanal sayfası dikey kapağı 2:3 kırpar: üstten ve alttan yüzde 8 gider, rozet onun içinde kalır.
        out.append(olay(3, f"{{\\an{7 if kutu[1] > .5 else 1}\\pos({round(w * .05)},{round(h * (.105 if kutu[1] > .5 else .955))})\\fs{b}"
                           f"\\1c{oy.SIYAH}\\3c{renk}\\bord{b // 3}\\shad0}}{shorts.esc(shorts.tr_upper(rozet))}"))
    return "\n".join([
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {w}", f"PlayResY: {h}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: K,{oy.FONT},80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H60000000,0,0,0,0,100,100,0,0,1,4,2,5,0,0,0,1", "",
        "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text", *out]) + "\n"


def uret(video: str, yazi: str, cikti: str, renk: str = "", rozet: str = "", olcum: str = "", sahneler=(), disla=()) -> bool:
    """Kapağı JPEG olarak yazar. olcum: aynı sürenin küçük boy kopyası; varsa kareler ondan puanlanır (4K çözmek yavaş).
    sahneler: [(başlangıç, bitiş, söz)]; yazının sözünü ettiği sahne varsa kare oradan seçilir.
    disla: [(başlangıç, bitiş)]; kahramanın görünmediği ara planlar kapak olmaz."""
    yazi = " ".join(re.sub(r"[^\w\s.,!?…:'’%&+\-–]", " ", yazi).split()).strip(" .,:-–")
    if not yazi:
        return False
    olcu = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                                    "-of", "csv=p=0:s=x", video], text=True, timeout=30).strip().splitlines()[0]
    g, y = map(int, olcu.split("x")[:2])
    boyut = lambda uzun: tuple(max(2, round(k * uzun / max(g, y) / 2) * 2) for k in (g, y))
    kareler = _kareler(olcum or video, *boyut(KUCUK))
    kareler = kareler[:max(1, int(len(kareler) * SONU_GOSTERME))]
    puan, an = puanla(kareler), np.arange(len(kareler)) / ORNEK_FPS
    uygun = np.zeros(len(kareler), bool)
    for bas, son in ilgili_anlar(yazi, sahneler):
        uygun |= (an >= bas + .25) & (an < son - .25)       # kesmenin hemen yanındaki kare komşu sahneden gelebilir
    if uygun.any():
        puan = np.where(uygun, puan, -np.inf)
    for bas, son in disla:
        puan = np.where((an > bas - .25) & (an < son + .25), -np.inf, puan)
    sec = int(np.argmax(puan))
    w, h = boyut(KENAR)
    with tempfile.TemporaryDirectory() as d:
        ass = os.path.join(d, "k.ass")
        Path(ass).write_text(kapak_ass(yazi, yazi_yeri(kareler[sec]), w, h, renk or oy.TONLAR["sinematik"][1], rozet), encoding="utf-8")
        gecici = os.path.join(d, "k.jpg")
        # setpts: -ss sonrası kare yazının göründüğü 0-10 sn aralığında olsun
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{sec / ORNEK_FPS:.3f}", "-i", video, "-frames:v", "1", "-vf",
                        f"setpts=0,scale={w}:{h}:flags=lanczos,eq=contrast=1.06:saturation=1.22,unsharp=5:5:0.5,"
                        f"ass={ass}:fontsdir={KOK / 'fonts'}", "-q:v", "3", gecici], check=True, capture_output=True, timeout=120)
        veri = Path(gecici).read_bytes()
    Path(cikti).write_bytes(veri)
    return True
