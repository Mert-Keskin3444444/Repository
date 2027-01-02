"""Mert Engine — altyazı stilleri: söylenen kelimeyle birlikte parlayan, büyüyen, renklenen yazılar (ASS üretir).

Kelime zamanları dışarıdan gelir (otonom_uretim.altyazi_kelimeleri). Burada yalnız görünüm vardır; yazı ve filigran
videoya son kodlamada bir kez basılır. Stil adları Telegram'daki gorunum.js listesiyle aynıdır.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path
from typing import NamedTuple

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "runpod"))

import otonom_altyazi_yeri as yeri  # noqa: E402

FONT = "Montserrat ExtraBold"
IMZA = "SessizKazanç"   # köşedeki kanal adı; Mert botta (/imza) değiştirir
BEYAZ, SIYAH = "&HFFFFFF&", "&H000000&"
EN_AZ_ARA = .06         # iki kelimenin yanması arasındaki en kısa süre (sn)
# Videonun sonunda beliren kırmızı etiket; Mert bottan (/imza abone) açar
ABONE = {"tr": "ABONE OL", "en": "SUBSCRIBE", "es": "SUSCRÍBETE", "de": "ABONNIEREN"}
ABONE_SN, ABONE_EN_AZ_SN = 2.4, 8.0     # ekranda kaldığı süre; bundan kısa videoda çıkmaz
YORUM_SN, YORUM_HARF = 3.2, 90          # baştaki yorum balonu; daha uzun yorum bottan gelmez (yorum.js)
GENISLIK = .74          # dikeyde: sağdaki beğen, yorum ve paylaş düğmeleri (yaklaşık son 150 piksel) yazıyı örtmesin


class Stil(NamedTuple):
    grup: int           # ekranda aynı anda en çok kaç kelime
    boy: float          # harf boyu / ekranın kısa kenarı (yatayda 0,9 katı)
    kontur: float       # siyah kontur / kısa kenar
    girisler: tuple     # satır girişindeki büyüme: ((yüzde, ms), ...) ilk değer başlangıç, sonraki geçişler


STILLER = {
    "klasik": Stil(3, .082, .0065, ((108, 0), (100, 90))),
    "parlak": Stil(3, .100, .0075, ((112, 0), (100, 110))),
    "etiket": Stil(3, .094, .0040, ((106, 0), (100, 90))),
    "neon": Stil(3, .096, .0030, ((104, 0), (100, 120))),
    "karaoke": Stil(4, .092, .0070, ((104, 0), (100, 120))),
    "tek": Stil(1, .150, .0100, ((70, 0), (112, 70), (100, 130))),
    "yok": Stil(1, .1, 0, ((100, 0),)),
}
# Videonun tonu -> (kendiliğinden seçilen stil, vurgu rengi &HBBGGRR&)
TONLAR = {
    "korku": ("neon", "&H3A3AFF&"), "huzun": ("karaoke", "&HFFC27A&"), "eglence": ("tek", "&H00E5FF&"),
    "belgesel": ("parlak", "&HFFE04A&"), "huzur": ("karaoke", "&HB4F078&"), "macera": ("tek", "&H1E8CFF&"),
    "masal": ("etiket", "&HB45AFF&"), "sinematik": ("parlak", "&H00D7FF&"),
}


def stil_sec(istek: str, ruh: str) -> tuple[str, str]:
    """(stil adı, vurgu rengi). Bilinmeyen ya da "oto" istekte stil videonun tonuna göre seçilir."""
    oto, renk = TONLAR.get(ruh, TONLAR["sinematik"])
    return (istek if istek in STILLER else oto), renk


def _olcer():
    """Yazının genişliği / harf boyu. PIL yoksa büyük harfte ölçülen ortalamanın biraz üstü."""
    try:
        from PIL import ImageFont
        font = ImageFont.truetype(str(KOK / "fonts" / "Montserrat-ExtraBold.ttf"), 100)
    except ImportError:
        return lambda s: .62 * len(s)
    return lambda s: font.getlength(s) / sum(font.getmetrics())


# Türkçede kendinden sonrakine bağlanan sözcükler satır sonunda, öncekine bağlananlar satır başında kalmaz ("SON ANI BEKLEYİP O").
ONE_BAGLI = set("ve veya ya ama fakat ancak çünkü oysa eğer sanki bir bu şu o her hiç en çok daha pek tam son ilk iki üç tek ne hangi bütün tüm".split())
ARDA_BAGLI = set("de da ki mi mı mu mü ile için gibi kadar göre diye bile ise doğru karşı rağmen beri sonra önce üzere değil var yok".split())

# Adını bekleyen sıfat: "ISLAK | PİSTTE", "BOŞ | SANDALIYLA". Yüklem de olabildikleri için cezası bağlı sözcüklerden azdır ("yolu dar değil").
SIFAT = set("küçük küçücük büyük kocaman yaşlı genç dar geniş ağır hafif eski yeni kırık kopuk yırtık yıkık çatlak dev devasa vahşi kuru sıcak soğuk ıslak donmuş "
            "boş ölümcül karanlık aydınlık minik minicik incecik garip tuhaf gizli derin yüksek alçak paslı güçlü beyaz siyah kırmızı mavi yeşil sarı altın gümüş "
            "demir ahşap taş antik kutsal korkunç parlak keskin uzun kısa ince kalın sert yavru yabancı asıl öbür diğer başka aynı imkansız imkânsız pahalı sıradan basit "
            "yalnız sadık yaralı kayıp unlu tozlu çamurlu yanan yarı yokuş sadece birkaç üçüncü birinci ikinci on beş altı yedi sekiz dokuz yüz bin".split())
# Önündeki adla tek anlam kuran yardımcı fiil: "inşa EDİYORDU", "sönmek üzere OLAN", "terk ETTİ", "mahsur KALAN"
YARDIMCI = re.compile(r"(?:ol(?:an|up|arak|du(?!kça)\w*|mak\w*|mu[şs]\w*|acak\w*|uyor\w*)|ed(?:en|er|ip|erek|ecek\w*|iyor\w*)|et(?:ti|mek|mi[şs])\w*|kalan|kaldı|kalmış\w*)$")
# Yan cümleyi bitiren fiil: "uyurken", "bırakıp", "koşarak", "donmadan", "çözülünce", "durmazsa", "koyduklarında". Yazı burada bölünür, ortasında kalmaz.
YAN_CUMLE = re.compile(r"(?!(?:yelken|garip|sahip|takip|rakip|galip|katip|hatip|nasip|tertip|kayıp|kulüp|mektup|düşünce|yeterince|boyunca|olarak|bursa|gerek|gereken|tarak|grup)$)"
                       r"\w+(?:\w\wken|[^\Waeıioöuü][ıiuü]p|[ae]r[ae]k|m[ae]d[ae]n|[ıiuü]nc[ae]|(?:[aeıiuü]r|m[ae]z?)s[ae]|[dt][ıiuü][ğk]\w*nd[ae])$")

# Öteki dillerde satır sonunda kalmayanlar: tanımlık, edat, bağlaç, yardımcı fiil
YABANCI_ONE_BAGLI = {"en": set("a an the and or but nor so if as at by for from in into of on onto to with without over under than that this these those my your his her its "
              "our their no every each some any is are was were be been has have had do does did will would could should can may might must not i he she it we they who".split()),
    "es": set("a al ante bajo con contra de del desde durante el en entre es era esa ese esta este fue ha había hacia hasta la las lo los le les me mi mis más muy "
              "ni no nos o para pero por porque que quien se si sin sobre su sus tan te tu tus un una unas unos y ya como cuando donde cada todo toda".split()),
    "de": set("aber als am an auf aus bei bis das dass dem den der des die diese diesem diesen dieser dieses du durch ein eine einem einen einer eines er es für "
              "gegen hat hatte ich ihr ihre ihrem ihren ihrer im in ins ist jede jeden jeder kein keine mein meine mit nach nicht noch nur ob oder ohne sein seine "
              "seinem seinen seiner sich sie sind so über um und unter vom von vor war waren was wenn wer wie wir wo zu zum zur zwischen".split())}

# Adını bekleyen tamlayan ve sıfat-fiil: dalganın, çıkan, üstündeki, kanatlı. "-dan, -den" hâli (camdan) bunlardan değildir.
TAMLAYAN = re.compile(r"(?:[ıiuü]n|(?<![dt])[ae]n|[dt][ae]ki|l[ıiuü])$")


def buyut(metin: str, dil: str = "tr") -> str:
    import shorts
    return shorts.tr_upper(metin) if dil == "tr" else metin.upper()


def _yalin(kelime: str) -> str:
    return re.sub(r"\W", "", kelime.replace("İ", "i").replace("I", "ı").lower())


def _kopar(once: str, sonra: str, dil: str = "tr") -> float:
    """Araya satır ya da ekran sonu girerse anlam ne kadar kopar (0-4)? Virgülden sonra kopmaz."""
    if once[-1:] in ",;:":
        return 0
    if dil != "tr":
        return 4 if re.sub(r"\W", "", once).lower() in YABANCI_ONE_BAGLI[dil] else .8
    x, y = _yalin(once), _yalin(sonra)
    if x in ONE_BAGLI or y in ARDA_BAGLI:
        return 4
    if YARDIMCI.match(y):
        return 2.6
    if YAN_CUMLE.match(x) or x in ARDA_BAGLI:
        return .3
    return 2.6 if x in SIFAT else 1.7 if len(x) > 3 and TAMLAYAN.search(x) else .8


def satir_bol(kelimeler: list[str], boy: int, en: float, buyume: float, dil: str = "tr") -> tuple[int, int]:
    """(kaçıncı kelimeden sonra alt satıra geçilir ya da 0, harf boyu). Genişlik yazının EN BÜYÜK anına göre ölçülür: libass
    kendi bölünce kelime büyürken satır atlayıp yazı zıplıyordu. Tek başına sığmayan uzun kelimede harf küçülür."""
    olcu = _olcer()
    uzun = lambda d: olcu(" ".join(d)) * boy * buyume
    k = 0
    if uzun(kelimeler) > en and len(kelimeler) > 1:
        def sira(k):
            ust, alt = uzun(kelimeler[:k]), uzun(kelimeler[k:])     # dengeli, altı geniş, bağlı sözcükleri ayırmayan bölüş
            return max(ust, alt) > en, max(ust, alt) / en + .05 * _kopar(kelimeler[k - 1], kelimeler[k], dil) + .15 * (ust > alt)
        k = min(range(1, len(kelimeler)), key=sira)
    enuzun = max(uzun(kelimeler[:k] or kelimeler), uzun(kelimeler[k:]))
    return k, boy if enuzun <= en else int(boy * en / enuzun)


def _cumle_bol(c: list, en_cok: int, dar, dil: str = "tr") -> list[list]:
    """Cümleyi en az kusurlu gruplara böler: virgülde biter, bağlı sözcükleri ayırmaz, tek sözcüğü yalnız bırakmaz, harfi
    küçültmek gerektirmez (yazının boyu gruptan gruba değişmesin)."""
    def kusur(i: int, j: int) -> float:
        g, n = c[i:j], j - i
        x = .6 * (en_cok - n) + (2.5 if j < len(c) or len(_yalin(g[0][2])) < 5 else 2.0) * (n == 1 < min(en_cok, len(c)))         # sondaki uzun fiil tek başına durabilir
        # yan cümle grubun ortasında bitiyor: virgülle ("çökerken, defineciler") ya da virgülsüz ("çıkarırken herkes")
        x += sum(2.5 if a[2][-1:] in ",;:" else 1.5 if dil == "tr" and YAN_CUMLE.match(_yalin(a[2])) and _yalin(b[2]) not in ARDA_BAGLI else 0 for a, b in zip(g, g[1:]))
        x += 2.5 if n > 1 and dar(g) else 0
        if j < len(c):
            x += _kopar(g[-1][2], c[j][2], dil) + (1.5 if c[j][0] - g[0][0] < .45 else 0)     # okunmadan geçer
        return x
    en_iyi = [(0.0, 0)] + [(float("inf"), 0)] * len(c)
    for j in range(1, len(c) + 1):
        en_iyi[j] = min((en_iyi[i][0] + kusur(i, j), i) for i in range(max(0, j - en_cok), j))
    out, j = [], len(c)
    while j:
        i = en_iyi[j][1]
        out.insert(0, c[i:j])
        j = i
    return out


def gruplar(kelimeler, en_cok: int, dar=lambda g: False, dil: str = "tr") -> list[list[tuple[float, float, str]]]:
    """Birlikte görünen kelimeler; cümle sonu ve uzun sessizlik grubu bitirir, arası anlamlı yerden bölünür.
    dar(grup): bu grup iki satıra kendi boyunda sığmıyor mu."""
    out, c = [], []
    for i, w in enumerate(kelimeler):
        c.append(w)
        bosluk = kelimeler[i + 1][0] - w[1] if i + 1 < len(kelimeler) else 99
        if w[2].rstrip("'\"’”»)")[-1:] in {*".?!…"} or bosluk > .6:
            out += _cumle_bol(c, en_cok, dar, dil)
            c = []
    return out


def aralikli(kelimeler) -> list[tuple[float, float, str]]:
    """Tek başına duran çizgi ya da simge okunmaz, önceki kelimeyle yanar. Kelimeler en az EN_AZ_ARA arayla başlar: aynı ana
    düşen iki yazı birkaç kare üst üste basılıyordu."""
    out: list[tuple[float, float, str]] = []
    for t0, t1, k in kelimeler:
        if out and not re.search(r"\w", k):
            out[-1] = (out[-1][0], max(out[-1][1], t1), f"{out[-1][2]} {k}")
            continue
        t0 = max(t0, out[-1][0] + EN_AZ_ARA) if out else t0
        out.append((t0, max(t1, t0 + .01), k))
    return out


def _giris(stil: Stil) -> str:
    (ilk, _), *gecis = stil.girisler
    etiket, t = f"\\fscx{ilk}\\fscy{ilk}", 0
    for yuzde, sure in gecis:
        etiket += f"\\t({t},{t + sure},\\fscx{yuzde}\\fscy{yuzde})"
        t += sure
    return etiket


def olaylar(kelimeler, ad: str, renk: str, boy: int, en: float, kisa: int, dil: str = "tr", kesmeler=(), yer=None) -> list[str]:
    """Stilin Dialogue satırları. Işıma ayrı ve alttaki katmandadır; iki katmanın yazısı aynı olduğu için üst üste oturur. kesmeler: görüntünün değiştiği
    anlar; sözü biten yazı yeni sahnenin üstünde kalmaz (30 Aralık, alz5c0g9: "KURTARMAK İÇİNDİ!" 0,2 sn sarktı).
    yer: [(başı, sonu, eni, boyu)] piksel -> her yazının alttan payı (otonom_altyazi_yeri); yoksa hepsi stilin yerinde durur."""
    import shorts
    if ad == "yok":
        return []
    stil, buyume, px = STILLER[ad], max(y for y, _ in STILLER[ad].girisler) / 100, lambda x: max(1, round(kisa * x))
    buyuk = lambda g: [shorts.esc(buyut(w[2], dil)) for w in g]
    kelimeler = aralikli(kelimeler)
    out, grp = [], gruplar(kelimeler, stil.grup, lambda g: satir_bol(buyuk(g), boy, en, buyume, dil)[1] < boy, dil)
    ekran = []
    for gi, g in enumerate(grp):
        son = grp[gi + 1][0][0] if gi + 1 < len(grp) else g[-1][1] + .5
        son = min([son, g[-1][1] + .5, *(k for k in kesmeler if k >= g[-1][1] - .05)])
        son = max(son, g[-1][0] + .05)
        yazilar = buyuk(g)
        ekran.append((g, son, yazilar, *satir_bol(yazilar, boy, en, buyume, dil)))
    olcu = _olcer()
    paylar = [0] * len(ekran)
    if yer:             # .78: libass harfi yazı tipinin Windows yüksekliğine göre çizer (yorum_olaylari)
        paylar = yer([(g[0][0], son, .78 * fs * max(olcu(" ".join(s)) for s in (y[:k] or y, y[k:])), fs * (2 if k else 1)) for g, son, y, k, fs in ekran])
    for (g, son, yazilar, k, fs), pay in zip(ekran, paylar):
        bas = f"\\fs{fs}" if fs != boy else ""

        def yaz(katman, t0, t1, parcalar, etiket=""):
            metin = "".join(("" if not i else "\\N" if i == k else " ") + p for i, p in enumerate(parcalar))
            on = "{" + bas + etiket + "}" if bas + etiket else ""
            out.append(f"Dialogue: {katman},{shorts.ass_time(t0)},{shorts.ass_time(t1)},Alt,,0,0,{pay},,{on}{metin}")

        if ad == "karaoke":         # söylenen kelime soldan sağa dolar, renkli kalır
            kf = [round(100 * ((g[i + 1][0] if i + 1 < len(g) else w[1]) - w[0])) for i, w in enumerate(g)]
            yaz(1, g[0][0], son, [f"{{\\kf{max(1, s)}}}{y}" for s, y in zip(kf, yazilar)], f"\\1c{renk}\\2c{BEYAZ}" + _giris(stil))
            continue
        for wi, (t0, _, ham) in enumerate(g):
            t1 = max(g[wi + 1][0] if wi + 1 < len(g) else son, t0 + .05)
            giris = _giris(stil) if wi == 0 else ""

            def boya(aktif, digeri):
                return [f"{{{aktif if j == wi else digeri}}}{y}" for j, y in enumerate(yazilar)]

            gizli = "\\alpha&HFF&"
            if ad in ("parlak", "neon", "tek"):
                # önce parlar, sonra söner: kelime söylendiği an göze çarpsın
                b0, b1 = (.030, .018) if ad != "neon" else (.034, .024)
                isik = (f"\\1a&HFF&\\3a&H20&\\4a&HFF&\\3c{renk}\\bord{px(b0)}\\blur{px(.016)}"
                        f"\\t(0,220,\\bord{px(b1)}\\3a&H50&)")
                yaz(0, t0, t1, boya(isik, gizli), giris)
            if ad == "etiket":      # kelimenin arkasında renkli, köşesi yuvarlak zemin
                yaz(0, t0, t1, boya(f"\\1a&HFF&\\3a&H00&\\4a&HFF&\\3c{renk}\\bord{px(.022)}", gizli), giris)
                govde = boya(f"\\1c{BEYAZ}\\3c{renk}\\bord{px(.002)}\\4a&HFF&", f"\\1c{BEYAZ}\\3c{SIYAH}\\bord{px(.0065)}")
            elif ad == "neon":      # beyaz çekirdek, renkli tüp; sırası gelmeyen kelime sönük durur
                govde = boya(f"\\1c{BEYAZ}\\1a&H00&\\3c{renk}\\bord{px(.004)}\\blur{px(.0012)}",
                             f"\\1c{BEYAZ}\\1a&H50&\\3c{SIYAH}\\bord{px(.0055)}\\blur0")
            elif ad == "tek":       # uzun ve vurgulu kelimeler renkli
                vurgu = len(re.sub(r"\W", "", ham)) >= 7 or ham[-1:] in "!?"
                govde = boya(f"\\1c{renk if vurgu else BEYAZ}", "")
            else:
                govde = boya(f"\\1c{renk}", f"\\1c{BEYAZ}")
            yaz(1, t0, t1, govde, giris)
    return out


def srt(kelimeler, dil: str = "tr") -> str:
    """YouTube'un altyazı düğmesi için ayrı dosya: ekrandaki yazıyla aynı sözler ve anlar, okunacak uzunlukta parçalar.
    Yüklenmezse YouTube sözü kendi duyduğu gibi, yanlışlarıyla yazar."""
    def an(t: float) -> str:
        ms = round(t * 1000)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    grp = gruplar(aralikli(kelimeler), 8, dil=dil)
    sonlar = [g[-1][1] + .5 for g in grp]
    return "".join(f"{i + 1}\n{an(g[0][0])} --> {an(max(g[0][0] + .05, min(son, grp[i + 1][0][0] if i + 1 < len(grp) else son)))}\n"
                   f"{' '.join(w[2] for w in g)}\n\n" for i, (g, son) in enumerate(zip(grp, sonlar)))


def imza_yaz(x) -> str:
    """Köşeye yazılacak kanal imzası. None: Mert hiç seçmedi. Yazı tipinde olmayan harf ve ASS'i bozacak işaret girmez
    (video/telegram/gorunum.js imzaYaz ile aynı kural)."""
    if x is None:
        return IMZA
    return " ".join(re.sub(r"[^0-9A-Za-zÀ-ſ @._&!#+-]+", " ", unicodedata.normalize("NFC", str(x))).split())[:24].strip()


def yorum_yaz(x) -> str:
    """Videoda gösterilecek izleyici yorumu; yazı tipinde olmayan harf (emoji) ve ASS'i bozacak işaret girmez."""
    soz = " ".join(re.sub(r"[^0-9A-Za-zÀ-ſ .,!?'’:%&+-]+", " ", unicodedata.normalize("NFC", str(x or ""))).split())
    soz = re.sub(r" +(?=[.,!?:])", "", soz).lstrip(" .,!?:")     # silinen emojiden boşta kalan boşluk ve noktalama ("vardı , onu da")
    return soz[:YORUM_HARF].rstrip(" ,:")


def yorum_olaylari(w: int, h: int, sure: float, soz: str, kayma: float = 0) -> list[str]:
    """İlk saniyelerde üstte duran yorum balonu: video hangi izleyici isteğine çekildiyse o sorar. İlk karede hazırdır, küçük resimde de görünür.
    kayma: hikâyenin başladığı an; başa konan parçanın (otonom_basta) kendi sözü vardır, balon hikâyeyle gelir."""
    soz = yorum_yaz(soz)
    if not soz or sure < ABONE_EN_AZ_SN:
        return []
    import shorts
    kisa, olcu = min(w, h), _olcer()
    olc = lambda s: .78 * olcu(s)      # libass harfi yazı tipinin Windows yüksekliğine göre çizer: ekrandaki en, ölçülenin 0,78'idir
    boy, bas, pay = round(kisa * .056), round(kisa * .034), round(kisa * .04)
    en_cok, satirlar = kisa * (.66 if h > w else .9), [""]
    for kelime in soz.split():
        aday = f"{satirlar[-1]} {kelime}".strip()
        if satirlar[-1] and olc(aday) * boy > en_cok:
            satirlar.append(kelime)
        else:
            satirlar[-1] = aday
    baslik = "İZLEYİCİ YORUMU"
    en = round(max(olc(baslik) * bas, *(olc(x) * boy for x in satirlar))) + 2 * pay
    ara, r = round(bas * .45), round(kisa * .03)
    yuk, k, u = 2 * pay + bas + ara + boy * len(satirlar), round(r * .448), round(kisa * .035)
    # Köşesi yuvarlak kutu, sol altta konuşma balonunun ucu
    kutu = (f"m {r} 0 l {en - r} 0 b {en - k} 0 {en} {k} {en} {r} l {en} {yuk - r} b {en} {yuk - k} {en - k} {yuk} {en - r} {yuk} "
            f"l {r + 3 * u} {yuk} l {r + u} {yuk + u} l {r + u} {yuk} l {r} {yuk} b {k} {yuk} 0 {yuk - k} 0 {yuk - r} l 0 {r} b 0 {k} {k} 0 {r} 0")
    x, y = (round((w - en) / 2) if h > w else round(w * .04)), round(h * (.1 if h > w else .07))
    satir, zaman = "Dialogue: {},{},{},Alt,,0,0,0,,{{\\an7\\pos({},{})\\fad(0,250)\\bord0{}}}{}", (shorts.ass_time(kayma), shorts.ass_time(kayma + YORUM_SN))
    return [satir.format(3, *zaman, x, y, f"\\shad{max(1, round(kisa * .004))}\\1c{BEYAZ}\\p1", kutu),
            satir.format(4, *zaman, x + pay, y + pay, f"\\shad0\\fs{bas}\\1c&H1F1FE6&", baslik),
            satir.format(4, *zaman, x + pay, y + pay + bas + ara, f"\\shad0\\fs{boy}\\1c&H201A18&", "\\N".join(shorts.esc(x) for x in satirlar))]


def abone_olaylari(w: int, h: int, sure: float, dil: str = "tr") -> list[str]:
    """Son saniyelerde üst ortada beliren "Abone Ol" etiketi: altyazının, kanal imzasının ve uygulama düğmelerinin değmediği yer."""
    if sure < ABONE_EN_AZ_SN:
        return []
    import shorts
    kisa, yazi = min(w, h), ABONE.get(dil, ABONE["tr"])
    boy, bas = round(kisa * .058), sure - ABONE_SN
    en, yuk = round(_olcer()(yazi) * boy + kisa * .09), round(kisa * .105)
    r = yuk // 2
    k = round(r * .448)     # çeyrek dairenin bezier kolu, r - 0,552r
    kutu = (f"m {r} 0 l {en - r} 0 b {en - k} 0 {en} {k} {en} {r} b {en} {yuk - k} {en - k} {yuk} {en - r} {yuk} "
            f"l {r} {yuk} b {k} {yuk} 0 {yuk - k} 0 {r} b 0 {k} {k} 0 {r} 0")
    yer = f"\\an5\\pos({w // 2},{round(h * (.17 if h > w else .15))})"
    # Zıplayarak gelir, bir saniye sonra basılmış gibi küçülüp büyür
    hareket = "\\fscx0\\fscy0" + "".join(f"\\t({a},{b},\\fscx{y}\\fscy{y})" for a, b, y in ((0, 160, 112), (160, 260, 100), (1100, 1200, 90), (1200, 1340, 106), (1340, 1440, 100)))
    satir = "Dialogue: {},{},{},Alt,,0,0,0,,{{{}{}{}}}{}"
    zaman = shorts.ass_time(bas), shorts.ass_time(sure)
    return [satir.format(3, *zaman, yer, hareket, f"\\bord0\\shad{max(1, round(kisa * .004))}\\1c&H1F1FE6&\\p1", kutu),
            satir.format(4, *zaman, yer, hareket, f"\\fs{boy}\\bord0\\shad0\\1c{BEYAZ}", yazi)]


def yaz(kelimeler, w: int, h: int, filigran: str, sure: float, yol: str, stil: str = "klasik", renk: str = TONLAR["sinematik"][1],
        dil: str = "tr", abone: bool = False, yorum: str = "", kayma: float = 0, kesmeler=(), kutular=()) -> str:
    """Altyazı, filigran ve varsa baştaki izleyici yorumunu, sondaki abone etiketini w x h video için ASS dosyasına yazar.
    Ölçüler kısa kenara göredir: iki yönde de aynı görünür. kutular: otonom_altyazi_yeri.kutular; dikeyde yazı yüzün, hayvanın ve ana eşyanın üstüne
    gelmeyen yere kayar. Döner: iş notuna yazılacak yer bilgisi ya da ""."""
    import shorts
    dikey, kisa, s = h > w, min(w, h), STILLER[stil]
    boy, kenar = round(kisa * s.boy * (1 if dikey else .915)), round(h * (yeri.VARSAYILAN if dikey else .09))
    yan, bicim = round(w * .07), "Style: {},{},{},&H00FFFFFF,&H00FFFFFF,{},0,0,0,0,100,100,0,0,1,{},{},{},{},{},{},1"
    secilen = []

    def yer(yazilar) -> list[int]:
        uzun = sure >= ABONE_EN_AZ_SN
        dolu = yeri.etiketle(kutular, sure - ABONE_SN if abone and uzun else None, (kayma, kayma + YORUM_SN) if yorum and dil == "tr" and uzun else None)
        secilen[:] = yeri.sec([(t0, t1, x / w, y / h) for t0, t1, x, y in yazilar], dolu, [*kesmeler, *([kayma] if kayma else [])], sure)
        return [0 if a == yeri.VARSAYILAN else round(h * a) for a in secilen]
    satirlar = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {w}", f"PlayResY: {h}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        bicim.format("Alt", FONT, boy, "&H00000000,&H80000000", max(2, round(kisa * s.kontur)), max(1, round(kisa * .003)), 2, yan, yan, kenar),
        f"Style: Filigran,{FONT},{round(kisa * .03)},&H80FFFFFF,&H80FFFFFF,&HA0000000,&HFF000000,0,0,0,0,100,100,0,0,1,"
        f"{max(1, round(kisa * .002))},0,9,{round(w * .04)},{round(w * .04)},{round(h * .045)},1",
        "", "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        *olaylar(kelimeler, stil, renk, boy, (GENISLIK if dikey else .84) * w, kisa, dil, kesmeler, yer if dikey and kutular else None),
    ]
    if filigran:
        satirlar.append(f"Dialogue: 2,{shorts.ass_time(0)},{shorts.ass_time(sure)},Filigran,,0,0,0,,{shorts.esc(filigran)}")
    if abone:
        satirlar += abone_olaylari(w, h, sure, dil)
    if yorum and dil == "tr":      # yorum Türkçedir, öteki dildeki sürümde gösterilmez
        satirlar += yorum_olaylari(w, h, sure, yorum, kayma)
    Path(yol).write_text("\n".join(satirlar) + "\n", encoding="utf-8")
    kayan = sum(a != yeri.VARSAYILAN for a in secilen)
    return f"{kayan}/{len(secilen)} yazı görüntüyü örtmesin diye kaydı" if kayan else ""
