"""Mert Engine — tıklatan kapak: videonun en net ve canlı karesi + iri, renkli, az sözcüklü yazı.

Kare, yazı basılmamış görüntüden alınır (altyazı kapağa karışmaz) ve kahramanın yüzünün göründüğü andan seçilir. Yazı yüzü kapatmayan bölgeye konur.
Yalnız ffmpeg ve numpy ister; PIL varsa yazı ölçüsü kesinleşir. Yüzler ayrı komutla, cv2 olan python'da ölçülür: otonom_kapak.py --yuz <video> <sonuç.json>
"""
from __future__ import annotations

import itertools
import json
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
SECENEK = 3             # Mert'in önüne konan kapak sayısı
UZAK_SN = 2.5           # iki kapak arasında en az bu kadar süre: ikisi aynı anın karesi olmasın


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


YAZI_USTU = .56         # dikey kapakta yazı bandının üst kenarı
YUZ_ESIK = .8           # YuNet puanı: çizme, kaya gibi yanlış bulgular 0,5-0,7 alıyor (otonom_yuz)
EN_KUCUK_YUZ = .07      # yüz boyu / kare boyu: altında yüz telefondaki küçük kapakta seçilmez
_ARKADAN = re.compile(r"\b(?:back|rear) view\b|\bfrom the (?:back|rear)\b|\b(?:camera|follow\w*|track\w*|trail\w*)(?: (?:\w+ly|stays?|is|sits|held|positioned|placed|"
                      r"mov\w+|glid\w+|close|closely|right|directly|just|low|tight|from|him|her|it|them))* behind (?:him|her|it|them)\b", re.I)
_ARDINDAN = re.compile(r"\bfrom (?:directly |right |just )?behind\b(?: (the|an?|some|two) ([\w'’-]+(?: [\w'’-]+)?))?", re.I)
_ISIK = re.compile(r"\b(?:back)?(?:lit|light\w*|glow\w*|shin\w+|sun\w*|moon\w*|illuminat\w+|silhouett\w+)\s+$", re.I)


def _arkadan(cumle: str, adlar: list[str]) -> bool:
    """Kamera kahramanın arkasında mı? "lit from behind" ışıktır, "from behind the glass" camın ardından önden çekimdir."""
    return bool(_ARKADAN.search(cumle)) or any(
        not _ISIK.search(cumle[:m.start()]) and (not m[1] or m[1].lower() == "the" and any(ad in m[2].lower() for ad in adlar))
        for m in _ARDINDAN.finditer(cumle))


def yuzleri_olc(video: str) -> list[list[list[float]]]:
    """Saniyede ORNEK_FPS karede yüzler: [x, y, boy, puan, öndenlik]; ilk üçü karenin enine ve boyuna oranla, öndenlik 0 yandan - 1 karşıdan."""
    import cv2

    from otonom_yuz import bulucu_yolu
    cv2.setNumThreads(4)        # pod 96 çekirdek gösterir, payı 7,65: aynı anda çalışan 60 fps adımını boğmasın
    o = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", video],
                                text=True, timeout=30).strip().splitlines()[0]
    g, y = map(int, o.split("x")[:2])
    w, h = (max(2, round(k * min(1, 960 / max(g, y)) / 2) * 2) for k in (g, y))
    bulucu, sonuc = cv2.FaceDetectorYN.create(bulucu_yolu(), "", (w, h), YUZ_ESIK, .3, 20), []
    for kare in _kareler(video, w, h):
        b = bulucu.detect(kare[..., ::-1].copy())[1]
        sonuc.append([[float((k[0] + k[2] / 2) / w), float((k[1] + k[3] / 2) / h), float(k[3] / h), float(k[14]),
                       max(0.0, 1 - abs(float(k[8] - (k[4] + k[6]) / 2)) / max(1.0, abs(float(k[4] - k[6]))))] for k in ([] if b is None else b)])
    return sonuc


def yuz_puani(yuzler, dikey: bool) -> float:
    """0: yüz yok, çok küçük ya da yazının altında kalır; .5-1: görünüyor, iri ve karşıdan oldukça artar."""
    x = max(yuzler, key=lambda k: k[2], default=None)
    if x is None or x[2] < EN_KUCUK_YUZ or dikey and x[1] + x[2] / 2 > YAZI_USTU:
        return 0.0
    return .5 + .3 * min(1.0, x[2] / .25) + .2 * x[4]


def cekim_puani(promptlar: list[str]) -> list[float]:
    """Yüz bulucunun tanımadığı kahraman (hayvan, robot) için: sahnenin kamera cümlesine göre yüzü ne kadar görünür (0-1). İlk sahne çoğu kez
    omuz üstünden çekilir; kapak yazısının sözü de çoğu kez oradadır, bu yüzden kapakta kahramanın sırtı çıkıyordu (0x158io7, 2tzx9lmn)."""
    import otonom_kareler as ok

    farkli = list(dict.fromkeys(promptlar))         # bir sahne iki parçaya yayılabilir
    _, bas, ozel, _, _ = ok.yerlere_ayir(farkli)
    adlar = ok.adlari(bas) if bas else []
    olcek = {None: .4, 0: 0.0, ok.AYRINTI: 0.0, 2: .8, 3: 1.0, ok.TAM_BOY: .6}        # KADRAJLAR: omuz üstü, ayrıntı, bel üstü, yakın, tam boy, geniş

    def puan(o: str) -> float:
        if any(ok.KAMERA.search(c) and _arkadan(c, adlar) for c in ok._cumleler(o)):
            return 0.0
        return olcek.get(ok._kadraj_no(ok.tek_olcek(o, bas), bas), .3) * (.75 if re.search(r"\bprofile\b", o, re.I) else 1)
    sonuc = dict(zip(farkli, map(puan, ozel)))
    return [sonuc[x] for x in promptlar]


def yazi_yeri(kare: np.ndarray, yuz=None) -> tuple[float, float, float, float]:
    """Yazı kutusu (sol, üst, sağ, alt; 0-1). Dikeyde hep alt bant, yatayda sol ya da sağ yarı: yüzün olmadığı, eşitse sakin olan."""
    h, w = kare.shape[:2]
    # Dikeyde baş hemen her karede üst banttadır ve koyu saç "sakin" ölçülür: Selin videosunda (0x158io7) yazı başı örttü.
    # Alt uç boş kalır, orada arayüz vardır.
    if h > w:
        return .06, YAZI_USTU, .94, .85
    # Yatayda sağ alt köşe boş kalır: YouTube oraya süreyi basar.
    kutular = ((.04, .12, .53, .84), (.47, .12, .96, .84))
    a = _ayrinti(kare.astype(np.float32).mean(2))
    def orten(k) -> float:          # kutunun yatayda yüzün üstüne taşan payı
        yari = yuz[2] * h / w / 2 if yuz else 0
        return round(max(0.0, min(k[2], yuz[0] + yari) - max(k[0], yuz[0] - yari)), 2) if yuz else 0.0
    return min(kutular, key=lambda k: (orten(k), a[int(k[1] * h):int(k[3] * h), int(k[0] * w):int(k[2] * w)].mean()))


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


def kapak_ass(yazi: str, kutu, w: int, h: int, renk: str, rozet: str = "", dil: str = "tr") -> str:
    import shorts
    sol, ust, sag, alt = kutu[0] * w, kutu[1] * h, kutu[2] * w, kutu[3] * h
    satirlar = dizgi(shorts.esc(oy.buyut(yazi, dil)), sag - sol, alt - ust)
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
                           f"\\1c{oy.SIYAH}\\3c{renk}\\bord{b // 3}\\shad0}}{shorts.esc(oy.buyut(rozet, dil))}"))
    return "\n".join([
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {w}", f"PlayResY: {h}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: K,{oy.FONT},80,&H00FFFFFF,&H00FFFFFF,&H00000000,&H60000000,0,0,0,0,100,100,0,0,1,4,2,5,0,0,0,1", "",
        "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text", *out]) + "\n"


def secenek_yolu(cikti: str, no: int) -> str:
    """<ad>.kapak.jpg → <ad>.kapak2.jpg"""
    return f"{cikti.removesuffix('.jpg')}{no}.jpg"


def pano_yolu(cikti: str) -> str:
    """<ad>.kapak.jpg → <ad>.kapaklar.jpg"""
    return f"{cikti.removesuffix('.jpg')}lar.jpg"


def pano(kapaklar: list[str], cikti: str, dikey: bool) -> None:
    """Kapakları tek resimde yan yana (yatayda alt alta) koyar, her birinin köşesine numarasını yazar."""
    w, h = (400, 712) if dikey else (800, 450)
    girdi = [x for k in kapaklar for x in ("-i", k)]
    yazi = f"drawtext=fontfile={KOK / 'fonts' / 'Montserrat-ExtraBold.ttf'}:fontsize=60:fontcolor=white:box=1:boxcolor=black@0.8:boxborderw=16:x=22:y=22:text="
    parca = [f"[{i}:v]scale={w}:{h}:flags=lanczos,setsar=1,{yazi}{i + 1}[k{i}]" for i in range(len(kapaklar))]
    birlesim = "".join(f"[k{i}]" for i in range(len(kapaklar))) + f"{'hstack' if dikey else 'vstack'}=inputs={len(kapaklar)}[v]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *girdi, "-filter_complex", ";".join([*parca, birlesim]), "-map", "[v]", "-frames:v", "1", "-q:v", "4", cikti],
                   check=True, capture_output=True, timeout=60)


def uret(video: str, yazi: str, cikti: str, renk: str = "", rozet: str = "", olcum: str = "", sahneler=(), disla=(),
         yuzler=(), cekimler=(), dil: str = "tr", secenek: int = 1, suzgec=None) -> bool:
    """Kapağı JPEG olarak yazar. secenek: birden çoksa başka anlardan kapaklar da secenek_yolu'na, hepsi numaralı tek resim olarak pano_yolu'na
    yazılır; bunların hatası asıl kapağı düşürmez. olcum: aynı sürenin küçük boy kopyası; varsa kareler ondan puanlanır (4K çözmek yavaş).
    sahneler: [(başlangıç, bitiş, söz)]; yazının sözünü ettiği sahne varsa kare oradan seçilir.
    disla: [(başlangıç, bitiş)]; kahramanın görünmediği ara planlar kapak olmaz.
    yuzler: yuzleri_olc'ün aynı videodan bulduğu yüzler; cekimler: [(başlangıç, bitiş, cekim_puani)], insan yüzü bulunmayan videoda kullanılır.
    Yüzün göründüğü kare hep öne geçer; ikisi de varsa yazının sahnesinden seçilir.
    suzgec: (en, boy) -> ffmpeg süzgeci; kapak videonun son görünümünü taşır (otonom_uretim.gorunum_suzgeci)."""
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
    gorunen = np.array([yuz_puani(x, y > g) for x in yuzler[:len(kareler)]] + [0.0] * (len(kareler) - len(yuzler)))
    if (gorunen > 0).sum() < 3:         # insan yüzü yok ya da tek tük yanlış bulgu
        yuzler, gorunen = (), np.zeros(len(kareler))
        for bas, son, p in cekimler:
            m = (an >= bas + .25) & (an < son - .25)
            gorunen[m] = p * (1 - .08 * (an[m] - bas))          # kahraman sahne içinde sırtını dönebilir, başı çizilen ilk karedir (2tzx9lmn 3. sahne)
    acik = np.ones(len(kareler), bool)
    for bas, son in disla:
        acik &= ~((an > bas - .25) & (an < son + .25))

    def kare_sec(acik) -> int:
        m = next((m for m in (acik & uygun & (gorunen >= .5), acik & (gorunen >= .5), acik & uygun, acik) if m.any()), ~acik)
        m &= gorunen >= gorunen[m].max() - .15          # önce yüzün en iyi göründüğü anlar, onların içinde en net ve canlı kare
        return int(np.argmax(np.where(m, puan, -np.inf)))

    def yaz(sec: int, yol: str) -> None:
        """Kapağı ve videodaki anını yazar: TikTok kapak resmi almaz, o anı ister (paylasim_gonder.py)."""
        yuz = max(yuzler[sec], key=lambda k: k[2], default=None) if sec < len(yuzler) else None
        Path(yol).write_bytes(_ciz(video, sec / ORNEK_FPS, kapak_ass(yazi, yazi_yeri(kareler[sec], yuz), w, h, renk or oy.TONLAR["sinematik"][1], rozet, dil), w, h, goruntu))
        Path(yol + ".an").write_text(f"{sec / ORNEK_FPS:.3f}")

    w, h = boyut(KENAR)
    goruntu = suzgec(w, h) if suzgec else f"scale={w}:{h}:flags=lanczos"
    sec = kare_sec(acik)
    yaz(sec, cikti)
    try:
        yollar = [cikti]
        for no in range(2, secenek + 1):
            acik &= np.abs(an - an[sec]) >= UZAK_SN
            if not acik.any():
                break
            sec = kare_sec(acik)
            yaz(sec, secenek_yolu(cikti, no))
            yollar.append(secenek_yolu(cikti, no))
        if len(yollar) > 1:
            pano(yollar, pano_yolu(cikti), y > g)
    except (OSError, subprocess.SubprocessError) as exc:
        print(f"[kapak] öteki kapaklar çizilemedi: {type(exc).__name__}: {exc}"[:300], flush=True)
    return True


def _ciz(video: str, an: float, ass_metni: str, w: int, h: int, suzgec: str) -> bytes:
    """Videonun o andaki karesi, üstünde yazısıyla; JPEG."""
    with tempfile.TemporaryDirectory() as d:
        ass = os.path.join(d, "k.ass")
        Path(ass).write_text(ass_metni, encoding="utf-8")
        gecici = os.path.join(d, "k.jpg")
        # setpts: -ss sonrası kare yazının göründüğü 0-10 sn aralığında olsun
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{an:.3f}", "-i", video, "-frames:v", "1", "-vf",
                        f"setpts=0,{suzgec},eq=contrast=1.06:saturation=1.22,unsharp=5:5:0.5,"
                        f"ass={ass}:fontsdir={KOK / 'fonts'}", "-q:v", "3", gecici], check=True, capture_output=True, timeout=120)
        return Path(gecici).read_bytes()


if __name__ == "__main__":
    if len(sys.argv) != 4 or sys.argv[1] != "--yuz":
        sys.exit("kullanım: otonom_kapak.py --yuz <video> <sonuç.json>")
    Path(sys.argv[3]).write_text(json.dumps(yuzleri_olc(sys.argv[2])), encoding="utf-8")
