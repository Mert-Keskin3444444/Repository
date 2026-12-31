"""Mert Engine — sahne sahne seslendirme, telifsiz müzik ve yayın seviyesinde miks.

Akış: seslendirme_hazirla (metin -> satır wav'ları) -> yerlesim_hesapla (hangi satır ne zaman, video uzasın mı)
-> miks_yaz (konuşma + kısılan müzik + sahne geçişi, stereo, -14 LUFS). Konuşma hiçbir yolda ortadan kesilmez.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import wave
from pathlib import Path
from typing import NamedTuple

import numpy as np

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "runpod"))

SR = 48000
ILK_PAY = 0.6           # videonun ilk sözü: oynatıcı sesi açarken ilk hece kaybolmasın, müzik önce duyulsun
ONCU_PAY = 0.6          # cümle sahnesine sığmıyorsa sahneden en çok bu kadar önce başlayabilir
PARCA_SN = 5.0           # görüntü parçasının boyu (sn)
KESME_PAY = 0.08        # sığıyorsa: kaydın başındaki 0,12 sn sessizlikle ilk hece kesmenin hemen ardına düşer
KONUSAN_PAY, KONUSAN_SON = 0.15, 0.1        # ekrandaki kişinin sözü kesmeden bu kadar sonra başlar, sonraki kesmeden bu kadar önce biter
ARA_PAY = 0.25          # iki satır arasında en az bu kadar nefes
SON_PAY = 0.9           # son sözden sonra videonun kendiliğinden bitmesi için
MUZIK_PAYI = {"kisik": (10 ** (-7 / 20), " kısık"), "yok": (0.0, "")}      # Mert'in bottan seçtiği düzey (işteki "muzik"); boşsa olduğu gibi
MUZIK_ARA_DB = -9.0     # uzun boşlukta müzik sözün bu kadar altına yükselir; söz sürerken seviye değişmez (-20)
# Son sözün ardında SON_PAY kadar yer var: müzik ve ortam sesi hemen geri gelir, görüntüyle birlikte (son_kodla) söner; video sessizce bitmez
SON_DONUS, SON_SONME = (0.1, 0.12), 0.45
NEFES_SN, NEFES_EN_AZ, NEFES_DB = 0.6, 0.35, -18.0      # son sahneden önceki müzik nefesi (bkz. son_nefes)
MAKS_TEMPO = 1.12       # bunun üstü duyulur biçimde hızlanır
MAKS_UZATMA = 1.03      # görüntü anlatıma uysun diye fark edilir biçimde yavaşlatılmaz (Mert, 24 Aralık: "hep yavaşlama görüyorum")
KELIME_SN = 3.2         # tempo + uzatma ile bile sığmayacak metin eşiği

VOXCPM_PY = "/workspace/envs/voxcpm/bin/python"
CHATTERBOX_PY = "/workspace/envs/tts/bin/python"

# Senaryo yazarı tonu seçmediyse metinden bulunur. Türkçe ekleri kapsasın diye kelime BAŞINDAN eşleşir
# ("için" içindeki "cin", "dair" içindeki "ai" sayılmaz).
_RUH_IPUCU = {
    "korku": r"kork(?!ulu[kğ])|cinayet|karanl[ıi][kğ]|hayalet|mezar|k[aâ]bus|lanet|cin(?:ler|i|in)?\b|gizem|deh[sş]et|gerilim|[uü]rk[uü]t|horror|haunted|ghost|eerie|creepy",
    "huzun": r"h[uü]z[uü]n|ayr[ıi]l[ıi]k|veda(?!t)|yaln[ıi]z|[oö]zle[md]|g[oö]zya[sş]|a[gğ]la(?:[dmy]|rken|rsa)|a[gğ]l[ıi]yor|yas\b|kaybett|sad\b|lonely|grief|farewell|tears",
    "eglence": r"komik|e[gğ]lence|ne[sş]eli|mizah|[sş]aka\b|[sş]akac|funny|playful|comedy|cheerful",
    "belgesel": r"uzay|galaksi|y[ıi]ld[ıi]z|evren|gezegen|astronot|siber|robot|gelece[kğ]|bilim|tarih[iît]|imparator|antik|belgesel|space|galaxy|planet|astronaut|cyberpunk|futuristic|nebula|documentary|ancient",
    "huzur": r"huzur|dingin|sakin(?!e\b)|meditasyon|rahatla|nefes al(?!d|m)|serene|peaceful|calm\b|tranquil|meditat",
    "macera": r"macera|sava[sş]|kovala|ka[cç][ıi][sş]|patlama|yar[ıi]ş|yaris(?:ma|c|t)|kahraman|ejderha|adventure|battle|chase|explosion|epic\b|warrior",
    "masal": r"masal|peri\b|periler|minik|tav[sş]an|[cç]ocuk|prenses|pixar|[cç]izgi film|fairy|storybook|cartoon|bunny",
}
# Kişi adı duygu değildir: "Yıldız Hanım", "Savaş Bey", "Evren'in" (cins ad kesme işareti almaz).
_AD_DEGIL = r"(?!\w*(?:['’]|\s+(?:bey|han[ıi]m)\b))"
# Filmde kimin olduğunu, nerede ve hangi ışıkta geçtiğini söyleyen sözler duygusunu söylemez: macera filmindeki çocuk filmi masal, antik kent belgesel,
# karanlık kuyu korku yapmaz. Yalnız kısa metinde sayılırlar.
_ZAYIF = re.compile(r"minik|tav[sş]an|[cç]ocuk|bunny|antik|ancient|tarih[iît]|robot|kahraman|sava[sş]|warrior|karanl|korkun[cç]|calm", re.I)
KISA_METIN = 12         # bu kadar sözcükte tek ipucu tonu belirler; uzun anlatımda en az iki tane gerekir
# Telegram'daki görsel tarz anahtarlarının duygusu (listede olmayanlar konuşmaz).
_TARZ_RUHU = {
    "korku": "korku", "duygu": "huzun", "pixar": "masal", "fener": "masal", "mini": "masal", "viral": "eglence", "doga": "belgesel",
    "bilimkurgu": "belgesel", "tarih": "belgesel", "mitoloji": "macera", "fantastik": "macera", "asmr": "huzur", "noir": "korku", "seksen": "huzun",
    **dict.fromkeys(("macera", "western", "kiyamet", "neon", "neoncizgi", "cizgiroman"), "macera"), **dict.fromkeys(("baski", "lowpoly", "kum"), "huzur"),
    **dict.fromkeys(("kil", "kece", "ahsap", "izometrik", "suluboya", "kagit", "golge", "minyatur", "origami", "nakis", "tebesir"), "masal"),
    **dict.fromkeys(("cizgi", "retro", "popart", "tugla", "balon", "piksel", "pikselfilm", "gameboy", "kup"), "eglence"),
}


class Ruh(NamedTuple):
    muzik: tuple[str, ...]      # bu duyguya uyan parçalar (video/muzik altında); uygunluk CLAP ile 32 tarife karşı ölçüldü
    soz: str                    # anlaticilar/<ad>.wav kaydında söylenen sözün birebir yazısı


# Her tonun biri kadın, biri erkek iki anlatıcısı var (bkz. anlatici_kaydi). Anlatım bu kaydın devamı olarak okunur: ses, ton ve duygu
# kayıttan gelir, videodan videoya değişmez (bkz. otonom_tts). Kayıtlar VoxCPM2 ile tariften üretildi, gerçek bir kişinin sesi değildir.
ANLATICILAR = KOK / "anlaticilar"
CINSLER = {"erkek": "erkek", "kadin": "kadın"}
ASIL_CINS = {"korku": "erkek", "huzun": "kadin", "eglence": "erkek", "belgesel": "erkek", "huzur": "kadin", "macera": "erkek",
             "masal": "kadin", "sinematik": "erkek"}
RUHLAR = {
    "korku": Ruh(("gerilim_gizem/0001", "gerilim_gizem/0002", "gerilim_gizem/0003", "gerilim_gizem/0004", "gerilim_gizem/0005",
                  "gerilim_gizem/0006"),
                 "Bu anlatacaklarım geceleri uykunuzu kaçırabilir. Sessiz olun, sakın kıpırdamayın! Siz de duydunuz mu? İşte, yine geldi."),
    "huzun": Ruh(("sakin_ambiyans/0006", "sakin_ambiyans/0007", "sakin_ambiyans/0008", "sakin_ambiyans/0009", "sakin_ambiyans/0019",
                  "sakin_ambiyans/0030", "sakin_ambiyans/0031"),
                 "Ona söyleyemediğim o kadar çok şey vardı ki. Keşke bir kez daha sarılabilseydim! Şimdi beni duyuyor mudur? Bilmiyorum, ama hâlâ bekliyorum."),
    "eglence": Ruh(("komik_neseli/0001", "komik_neseli/0002", "komik_neseli/0009", "komik_neseli/0010", "komik_neseli/0011",
                    "komik_neseli/0012", "komik_neseli/0013"),
                   "Arkadaşlar, buna inanamayacaksınız! O kadar komik ki, anlatırken bile gülüyorum. Hazır mısınız? O zaman başlıyoruz!"),
    "belgesel": Ruh(("sakin_ambiyans/0013", "sakin_ambiyans/0014", "sakin_ambiyans/0022", "sinematik_epik/0003", "sakin_ambiyans/0026",
                     "sakin_ambiyans/0028", "sakin_ambiyans/0029"),
                    "Gökyüzüne hiç gerçekten baktınız mı? Orada akıl almaz bir şey var! Ve her şey, işte o gece, tek bir ışıkla başladı."),
    "huzur": Ruh(("sakin_ambiyans/0001", "sakin_ambiyans/0003", "sakin_ambiyans/0016", "sakin_ambiyans/0020", "sakin_ambiyans/0021",
                  "sakin_ambiyans/0032", "sakin_ambiyans/0033", "sakin_ambiyans/0034"),
                 "Şimdi derin bir nefes alın. Rüzgârın sesini duyuyor musunuz? Acele etmeyin, bugün hiçbir yere yetişmemiz gerekmiyor."),
    "macera": Ruh(("sinematik_epik/0006", "sinematik_epik/0008", "sinematik_epik/0010", "sinematik_epik/0012",
                   "sinematik_epik/0013", "sinematik_epik/0014"),
                  "Artık geri dönüş yoktu! Arkamızda alevler, önümüzde uçurum. Atlayacak mıydık? Bir an bile düşünmeden koşmaya başladık!"),
    "masal": Ruh(("sakin_ambiyans/0010", "sakin_ambiyans/0011", "sakin_ambiyans/0017", "sakin_ambiyans/0018", "sakin_ambiyans/0023",
                  "sakin_ambiyans/0024", "sakin_ambiyans/0025"),
                 "Bir varmış, bir yokmuş. Uzak bir ormanda minicik bir tavşan yaşarmış! Peki, bu tavşanın sırrı neymiş? Gelin, birlikte öğrenelim."),
    "sinematik": Ruh(("sinematik_epik/0002", "sinematik_epik/0003", "sinematik_epik/0007", "sinematik_epik/0011", "sinematik_epik/0015",
                      "sinematik_epik/0016", "sinematik_epik/0017", "sinematik_epik/0018"),
                     "Bazı hikâyeler vardır, insanın yüreğine dokunur. İşte bu da onlardan biri! Peki, dinlemeye hazır mısınız?"),
}


def _ipucu(metin: str, siki: bool = False) -> str | None:
    """Metnin sözlerinden okunan ton. siki: ton başka yerden de biliniyor (seçilen tarz); uzun metinde tek söz onu değiştirmez."""
    metin = " ".join(dict.fromkeys(re.split(r"(?<=[.!?])\s+", (metin or "").replace("İ", "i"))))          # her sahnede yinelenen tarif bir kez sayılır
    siki, puan = siki and len(metin.split()) > KISA_METIN, dict.fromkeys(_RUH_IPUCU, 0)
    for r, d in _RUH_IPUCU.items():
        desen = re.compile(r"\b(?:" + d + ")" + _AD_DEGIL)
        # Türkçe ve İngilizce küçük harf ayrıdır (KARANLIK, INSIDE); aynı söz iki okumada iki kez sayılmaz
        bulunan = {m.start(): m[0] for t in (metin.lower(), metin.replace("I", "ı").lower()) for m in desen.finditer(t)}
        puan[r] = sum(not (siki and _ZAYIF.match(b)) for b in bulunan.values())
    en = max(puan, key=puan.get)
    return en if puan[en] >= (2 if siki else 1) else None


def ruh_bul(soz: str, prompt: str = "", anlatici: str = "", tarz: str = "") -> str:
    """Videonun tonu: senaryo yazarının seçimi, yoksa sözlerdeki ipuçları, yoksa görsel tarz, yoksa görüntü promptu."""
    secim = os.environ.get("MERT_ANLATICI", "").strip() or anlatici
    if secim in RUHLAR:
        return secim
    return _ipucu(soz, bool(tarz)) or _TARZ_RUHU.get(tarz) or _ipucu(prompt, True) or "sinematik"


# Birinci ağızdan sözün kanıtı: "ben" ya da birinci tekil çekim ("bekliyorum", "kaçtım", "yakmak zorundayım"). Sert ünsüzden sonra -tım, ötekilerden
# sonra -dım gelir: "eğitim" ve "ritim" çekim değildir.
_BEN = re.compile(r"\b(?:ben|beni|bana|bende|benden|benim|benimle|kendimi?|zorundayım|(?!(?:adım|yardım|kadim|gıdım|tadım|ardım|dostum|üstüm|tamam|hamam)\b)"
                  r"\w+(?:[çfhkpsşt]t[ıiuü]m|[^\Wçfhkpsşt]d[ıiuü]m|[ıiuü]yor(?:d?um)|[ae]ca[ğg][ıi]m|[ae]ce[ğg][ıi]m|m[ıiuü]ş[ıiuü]m|m[ae]l[ıi]y[ıi]m|d[ıiuü]ğ[ıiuü]m(?:d[ae]n?)?|[ae]m[ae]m|mem))\b", re.I)


def birinci_agiz(satirlar: list[str]) -> bool:
    """Hikâyeyi kahramanın kendisi mi anlatıyor? Tek bir cümle yetmez: "Kâğıtta şu yazıyordu: beni bekleme." üçüncü ağızdır."""
    dolu = [re.sub(r":.*", "", s).replace("I", "ı").replace("İ", "i").lower() for s in satirlar if s]
    ben = sum(bool(_BEN.search(s)) for s in dolu)
    return ben >= min(2, len(dolu)) and ben >= 0.4 * len(dolu) > 0


# Tarif "man" ya da "woman" demiyorsa ("A weathered fisherman, 60, with a grey beard"): önce tarifin zamiri, sonra sakal ve unvan, en son
# filmdeki cümlelerin başı ("Elif, a 34-year-old baker" ... "She kneads"). İkisi birden geçiyorsa o kanıt sayılmaz.
_CINS_KANITI = tuple((yer, re.compile(rf"{on}\b(?:{e})\b", bayrak), re.compile(rf"{on}\b(?:{k})\b", bayrak)) for yer, on, e, k, bayrak in (
    ("kahraman", "", "he|his|him|himself", "she|her|hers|herself", re.I),
    ("kahraman", "", r"(?:white-|grey-|gray-|long-)?beard(?:ed)?|moustached?|mustached?|stubble|bald|fisherman|(?:king|emperor)(?! (?:penguin|cobra|crab|tamarin))|prince|wizard|monk|father|grandfather|grandpa|uncle|brothers?|sons?|widower",
     r"queen|princess|empress|witch|nun|mother|grandmother|grandma|aunt|sisters?|daughter|widow|ballerina|bride", re.I),
    ("film", r"(?:^|(?<=[.!?|]\s))", "He|His", "She|Her", 0)))


def _kahramanin_cinsi(prompt: str) -> str:
    from otonom_denetci import _cinsi
    from otonom_hareket import sahneleri_ayir
    from otonom_render import sahnelere_ayir

    kahraman = sahneleri_ayir(list(dict.fromkeys(sahnelere_ayir(prompt))))[0] or ""
    if bilinen := {"woman": "kadin", "girl": "kadin", "man": "erkek", "boy": "erkek"}.get(_cinsi(kahraman) if kahraman else ""):
        return bilinen
    for yer, erkek, kadin in _CINS_KANITI:
        e, k = (bool(d.search(prompt if yer == "film" else kahraman)) for d in (erkek, kadin))
        if e != k:
            return "erkek" if e else "kadin"
    return ""


def cins_bul(satirlar: list[str], prompt: str, ruh: str, secim: str = "") -> str:
    """Anlatıcının cinsi: elle seçilen; yoksa hikâyeyi kahraman kendi ağzından anlatıyorsa onunki; yoksa tonun asıl anlatıcısı."""
    if secim in CINSLER:
        return secim
    return birinci_agiz(satirlar) and _kahramanin_cinsi(prompt) or ASIL_CINS[ruh]


def anlatici_kaydi(ruh: str, cins: str = "") -> Path:
    """Tonun asıl anlatıcısı <ton>.wav, öteki cinsten olanı <ton>_<cins>.wav; ikisi de RUHLAR'daki sözü söyler."""
    oteki = ANLATICILAR / f"{ruh}_{cins}.wav"
    return oteki if cins in CINSLER and cins != ASIL_CINS[ruh] and oteki.is_file() else ANLATICILAR / f"{ruh}.wav"


# Kayıt sözden bu kadar sonra (sn) biter. Model kaydı sürdürür: sonunda 0,36 sn sessizlik kalınca duraklamayı yapılmış sayıp söze sıfırdan
# giriyor, ilk hece yutuluyordu (21 okumanın 7'sinde). Sözün hemen ardında biten kayıtta nefes payını kendisi bırakıyor (42 okumanın 40'ında).
SON_BOSLUK = 0.03


def gurultuyu_sil(x: np.ndarray, kat: float = 2.5, taban: float = 0.1) -> np.ndarray:
    """Odanın gürültüsünü kaydın en sessiz anlarından ölçüp her bantta onun kat katını düşer (en çok taban'a kadar kısar). ffmpeg'in afftdn'i
    gürültüyü ölçmüyor, tertemiz kaydın bile tizini pesine göre 4-8 dB kısıyordu. Bu, sessiz yerde okunan kayda dokunmaz."""
    n, adim = 2048, 512
    pencere = np.sqrt(np.hanning(n + 1)[:-1])
    bant = np.fft.rfft(np.lib.stride_tricks.sliding_window_view(np.pad(x, (n, n + adim)), n)[::adim] * pencere, axis=1)
    guc = np.abs(bant) ** 2
    ic = guc[n // adim:max(n // adim + 1, len(x) // adim)]                  # baştaki ve sondaki boş dolgu gürültü ölçüsüne girmesin
    toplam = ic.sum(axis=1)
    gurultu = ic[toplam <= np.percentile(toplam, 12)].mean(axis=0)

    def yay(a):                                                              # tek tek bantlar açılıp kapanmasın: çınlama duyulur
        b = np.pad(a, 1, mode="edge")
        return sum(b[i:i + a.shape[0], j:j + a.shape[1]] for i in range(3) for j in range(3)) / 9

    kazanc = yay(np.maximum(np.sqrt(np.maximum(1 - kat * gurultu / np.maximum(yay(guc), 1e-12), 0)), taban))
    y = np.zeros(len(bant) * adim + n)
    for i, k in enumerate(np.fft.irfft(bant * kazanc, n, axis=1) * pencere):
        y[i * adim:i * adim + n] += k / 2                                    # dörtte bir adımlı Hann pencerelerinin toplamı 2
    return y[n:n + len(x)].astype(np.float32)


def soz_araligi(olcu: np.ndarray) -> tuple[int, int]:
    """Sözün başladığı ve bittiği örnek; baştaki ve sondaki kısa tıkırtı (telefona dokunma, oda sesi) söz sayılmaz."""
    pen = SR // 100
    guc = np.sqrt(np.mean(olcu[:len(olcu) // pen * pen].reshape(-1, pen).astype(np.float64) ** 2, axis=1) + 1e-12)
    sesli = np.flatnonzero(20 * np.log10(guc / guc.max()) > -35.0)
    obekler = [k for k in np.split(sesli, np.flatnonzero(np.diff(sesli) > 20) + 1) if len(k) >= 15] or [sesli]
    return max(0, obekler[0][0] * pen - SR // 20), min(len(olcu), (obekler[-1][-1] + 1) * pen + SR * 3 // 100)


def duraklari_sustur(x: np.ndarray, olcu: np.ndarray | None = None) -> np.ndarray:
    """Anlatıcı kaydının cümle aralarındaki dip gürültüsünü ve soluğu siler. Model kaydın zeminini de sürdürür: aralarında hışırtı kalan
    kayıtla okunan hikâyede durak tam susmuyor, hikâye satırlarına ayrılamıyordu. olcu: durakların arandığı, gürültüsü sert silinmiş eşi."""
    olcu = x if olcu is None else olcu
    pen, kare = SR // 100, len(x) // (SR // 100)
    if kare < 20:
        return x
    guc = np.sqrt(np.mean(olcu[:kare * pen].reshape(kare, pen).astype(np.float64) ** 2, axis=1) + 1e-12)
    db, acik = 20 * np.log10(guc / np.percentile(guc, 99)), np.ones(len(x), np.float32)
    for esik, en_az in ((-36.0, 6), (-27.0, 20)):                           # uzun boşlukta soluk da silinir; kısa boşluk sözün kendi kapanışıdır
        sesli = np.flatnonzero(db > esik)
        for a, b in zip(sesli[:-1], sesli[1:]):
            if b - a > en_az:
                acik[(a + 3) * pen:(b - 2) * pen] = 0
    return x * np.convolve(acik, np.ones(pen, np.float32) / pen, "same")


def kendi_kaydi(kayit, klasor: str) -> tuple[str, str]:
    """Klonlanacak sesin sahibinin okuduğu (dosya, söz), anlatıcı kayıtlarının biçiminde: 48 kHz tek kanal, gürültüsüz, aynı düzeyde, sonu
    sözün hemen ardında (bkz. SON_BOSLUK). Kullanılamayacak kayıtta ValueError."""
    dosya, soz = kayit
    if not str(soz or "").strip():
        raise ValueError("kayıtta okunan söz yazmıyor")
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(dosya), "-t", "40", "-af", "highpass=f=70", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"],
                       capture_output=True)
    ham = np.frombuffer(r.stdout if r.returncode == 0 else b"", np.float32)
    if len(ham) < SR or not np.any(ham):
        raise ValueError("kayıt okunamadı ya da okunan sözle uyuşmuyor")
    olcu = gurultuyu_sil(ham, 6.0, 0.01)
    kes = slice(*soz_araligi(olcu))
    x, olcu = gurultuyu_sil(ham)[kes], olcu[kes]
    duzey = float(np.sqrt(np.mean(x ** 2)))
    if duzey < 1e-3 or not 7 <= len(soz) / (len(x) / SR) <= 24:             # sessiz, yarım kalmış ya da sözüne uymayan kayıt
        raise ValueError("kayıt okunamadı ya da okunan sözle uyuşmuyor")
    x = duraklari_sustur(x, olcu) * np.float32(10 ** (-22 / 20) / duzey)
    x = np.concatenate([np.zeros(SR // 20, np.float32), x, np.zeros(int(SON_BOSLUK * SR), np.float32)])
    yol = os.path.join(klasor, "kendi_sesi.wav")
    with wave.open(yol, "wb") as f:
        f.setparams((1, 2, SR, 0, "NONE", ""))
        f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return yol, str(soz)


# ---------------------------------------------------------------------------
# Metin
# ---------------------------------------------------------------------------
# Sözü yarıda bırakan bağlaç: "Kenan baltayı savuruyor, zaman daralıyor ve" (b5t229ac). Yalnız Türkçede: "ve" ve "ama" İspanyolcada fiildir
_YARIM_BAGLAC = re.compile(r"[\s,;:–—-]+(?:ve|veya|ya da|yahut|ama|fakat|ancak|çünkü|hatta|üstelik)[\s,;:–—-]*$", re.I)


def satirlari_ayir(metin: str, turkce: bool = True) -> list[str]:
    """" ||| " ile ayrılmış sahne sözleri; sahne notları, emoji ve etiketler okunmaz, her satır noktayla biter, bağlaçta kalmaz."""
    satirlar = []
    for ham in (metin or "").split("|||"):
        s = re.sub(r"\([^)]*\)|\[[^\]]*\]|#\w+|[*_`~\"“”«»]", " ", ham)
        s = re.sub(r"^\s*(?:anlatıcı|anlatici|dış ses|dis ses|sahne\s*\d+)\s*:\s*", "", s, flags=re.I)
        s = re.sub(r"[^\w\s.,!?…:;'’%&/+\-–—₺$€£°²³¿¡]", " ", s.replace("−", "-"))       # simgeler okunur ve altyazıda yazar
        s = re.sub(r"\s+([.,!?…:;])", r"\1", " ".join(s.split())).rstrip(" -–—,;:")
        s = re.sub(r"^(?:[\s–—,;:]|-(?!\d))+", "", s)          # konuşma çizgisi gider, "-40 derece" eksi kalır
        if turkce:                                  # noktayla biten "Korkuyordu çünkü." devrik cümledir, "ve." hiçbir zaman
            s = _YARIM_BAGLAC.sub("", re.sub(r"(?<=\s)(ve|veya)\.$", r"\1", s, flags=re.I))
        if s and s[-1] not in ".!?…":
            s += "."
        satirlar.append(s if re.search(r"\w", s) else "")
    return satirlar


def sigdir(satirlar: list[str], sure: float) -> list[str]:
    """Metin süreye hiçbir şekilde sığmıyorsa en uzun satırın son CÜMLESİNİ atar; cümle ortasından kesmez."""
    satirlar = list(satirlar)
    while sum(len(s.split()) for s in satirlar) > KELIME_SN * sure:
        cok = [(len(s.split()), i) for i, s in enumerate(satirlar) if len(re.findall(r"[.!?…]+(?:\s|$)", s)) > 1]
        if not cok:
            break
        i = max(cok)[1]
        satirlar[i] = " ".join(re.split(r"(?<=[.!?…])\s+", satirlar[i])[:-1])
    return satirlar


# ---------------------------------------------------------------------------
# Seslendirme
# ---------------------------------------------------------------------------
def motor_sirasi(secim: str) -> list[str]:
    ilk = secim if secim in ("voxcpm2", "trendyol", "chatterbox") else "voxcpm2"
    return [ilk] + [m for m in ("voxcpm2", "chatterbox") if m != ilk]


def seslendirme_hazirla(satirlar: list[str], ruh: str, motor: str, klasor: str, calistir, tohum: int = 1, kayitlar=(), cins: str = "", kendi=None, dil: str = "tr"):
    """[(satır no, wav yolu, süre)] ve notlar. Hiçbir motor üretemezse ilk değer boş listedir. kayitlar: satır başına, o satırı söyleyen
    kişinin (ses kaydı, kayıttaki söz) ikilisi ya da None (anlatıcı). Kişili okuma saklanır: çizilmiş dudaklar o okumaya uyar.
    cins: anlatıcınınki (bkz. cins_bul); boşsa tonun asıl anlatıcısı okur. kendi: anlatıcının yerine geçecek (dosya, söz); kullanılamıyorsa
    hikâyeyi yine tonun anlatıcısı okur."""
    dolu = [(i, s) for i, s in enumerate(satirlar) if s]
    notlar: list[str] = []
    if not dolu:
        return [], ["seslendirme metni boş"]
    kayit, soz = anlatici_kaydi(ruh, cins), RUHLAR[ruh].soz
    okuyan = f"{ruh} ({CINSLER[cins if kayit.stem != ruh else ASIL_CINS[ruh]]})"
    if kendi:
        try:
            (kayit, soz), okuyan = kendi_kaydi(kendi, os.path.dirname(kendi[0])), "klonladığın ses"  # kaydın geçici klasörü: videonunki kalıcı diskte
        except (OSError, ValueError, TypeError) as e:
            notlar.append(f"klonladığın ses kullanılamadı ({str(e)[:80]}), hikâyeyi hazır anlatıcı okudu")
    for m in motor_sirasi(motor):
        py = CHATTERBOX_PY if m == "chatterbox" else VOXCPM_PY
        if not os.path.exists(py):
            notlar.append(f"{m} ortamı yok ({py})")
            continue
        is_yolu, sonuc_yolu = os.path.join(klasor, f"tts_{m}.json"), os.path.join(klasor, f"tts_{m}_sonuc.json")
        yollar = [os.path.join(klasor, f"tts_{m}_{i:02d}.wav") for i, _ in dolu]
        kisi = {i: dict(zip(("kayit", "kayit_sozu"), k)) for i, k in enumerate(kayitlar) if k}
        is_ = json.dumps({"motor": m, "tohum": tohum, "kayit": str(kayit), "kayit_sozu": soz,
                          "satirlar": [{"metin": s, "out": y, **kisi.get(i, {})} for (i, s), y in zip(dolu, yollar)],
                          **({} if dil == "tr" else {"dil": dil})}, ensure_ascii=False)
        rc, cikti = 0, ""
        if not (kisi and all(map(os.path.isfile, [is_yolu, sonuc_yolu, *yollar])) and Path(is_yolu).read_text(encoding="utf-8") == is_):
            Path(sonuc_yolu).unlink(missing_ok=True)
            Path(is_yolu).write_text(is_, encoding="utf-8")
            rc, cikti = calistir([py, str(KOK / "otonom_tts.py"), "--is", is_yolu, "--sonuc", sonuc_yolu], 900 + 300 * bool(kisi),
                                 {"HF_HOME": "/workspace/hf", "MODELSCOPE_CACHE": "/workspace/cache/modelscope"})
        if rc == 0 and os.path.isfile(sonuc_yolu):
            with open(sonuc_yolu, encoding="utf-8") as f:
                sonuc = json.load(f)
            notlar.append(f"seslendirme {m}, anlatıcı {okuyan}, {len(dolu)} satır" + (f", {len(kisi)} satırı ekrandaki kişiler söylüyor" if kisi else ""))
            notlar += sonuc["uyarilar"]
            return [(i, y, d) for (i, _), y, d in zip(dolu, yollar, sonuc["sureler"])], notlar
        notlar.append(f"{m} seslendirmesi başarısız: {cikti[-200:]}")
    return [], notlar


class Yerlesim(NamedTuple):
    baslar: list[float]     # her satırın başladığı an (sn)
    tempo: float            # konuşma hızlandırma
    uzatma: float           # video yavaşlatma çarpanı
    kuyruk: float           # son karenin tutulacağı ek süre (sn)
    sure: float             # sonuç video süresi (sn)


def _sahnesine_al(sahne_baslari, sureler, tempo, uzatma, video_sn, konusan):
    """Her sözü kendi sahnesinin başına koyar; yalnız sonraki söze ya da videonun sonuna yer açmak için, gerektiği kadar öne alır."""
    d = [x / tempo for x in sureler]
    en_gec, son = [0.0] * len(d), video_sn - SON_PAY
    for i in reversed(range(len(d))):
        en_gec[i] = son - d[i]
        son = en_gec[i] - ARA_PAY
    baslar, t = [], 0.0
    for i, sb in enumerate(sahne_baslari):
        b = ILK_PAY + sb * uzatma
        if konusan[i]:
            b = _agzin_ani(sahne_baslari, d, uzatma, i, t)
        elif i:
            b = sb * uzatma - KESME_PAY
            if i + 1 < len(d):          # sonraki sahneye taşmasın
                b = min(b, sahne_baslari[i + 1] * uzatma - KESME_PAY - ARA_PAY - d[i])
            b = max(min(b, en_gec[i]), sb * uzatma - ONCU_PAY, t)
        baslar.append(b)
        t = b + d[i] + ARA_PAY
    return baslar


def _agzin_ani(sahne_baslari, d, uzatma, i, t):
    """Ekrandaki kişinin sözü hep kendi yüzüyle duyulur: kesmeden önce başlamaz. Videonun ilk sözü ILK_PAY kadar bekler, sığmıyorsa daha az."""
    sb = sahne_baslari[i] * uzatma
    bekle = ILK_PAY if not i else 0
    if not i and len(d) > 1:
        bekle = min(bekle, sahne_baslari[1] * uzatma - d[0] - KONUSAN_SON)
    return max(sb + max(bekle, KONUSAN_PAY), t)


def _yerlestir(sahne_baslari, sureler, tempo, uzatma, konusan):
    """Sözlerin en erken başlayabileceği anlar ve son sözün bitişi: sığıp sığmadığı buna göre bulunur."""
    baslar, t, d = [], 0.0, [x / tempo for x in sureler]
    for i, sb in enumerate(sahne_baslari):
        b = _agzin_ani(sahne_baslari, d, uzatma, i, t) if konusan[i] else max(sb * uzatma - ONCU_PAY, t) if i else sb * uzatma + ILK_PAY
        baslar.append(b)
        t = b + d[i] + ARA_PAY
    return baslar, (t - ARA_PAY if sureler else 0.0)


def yerlesim_hesapla(sahne_baslari: list[float], sureler: list[float], video_sn: float, konusan=()) -> Yerlesim:
    """Son sözün SON_PAY kadar önce bitmesini garanti eder. Sıra: hafif tempo, hafif yavaşlatma, son kareyi tutma.
    konusan: satır başına, sözü ekrandaki kişi mi söylüyor? Onun sözü sonraki kişinin yüzüne taşmasın diye de tempo artar."""
    konusan = list(konusan) or [False] * len(sureler)

    def sigar(baslar, son, tempo, uzatma):
        tasan = any(k and b + d / tempo > s * uzatma for k, b, d, s in zip(konusan, baslar, sureler, sahne_baslari[1:]))
        return son + SON_PAY <= video_sn * uzatma and not (siki and tasan)

    for siki in (True, False) if any(konusan) else (False,):
        for tempo in np.linspace(1.0, MAKS_TEMPO, 7) if siki or not any(konusan) else [MAKS_TEMPO]:
            if sigar(*_yerlestir(sahne_baslari, sureler, tempo, 1.0, konusan), tempo, 1.0):
                return Yerlesim(_sahnesine_al(sahne_baslari, sureler, tempo, 1.0, video_sn, konusan), float(tempo), 1.0, 0.0, video_sn)
        for uzatma in np.linspace(1.0, MAKS_UZATMA, 13)[1:]:
            baslar, son = _yerlestir(sahne_baslari, sureler, MAKS_TEMPO, uzatma, konusan)
            if sigar(baslar, son, MAKS_TEMPO, uzatma):
                sure = video_sn * float(uzatma)
                return Yerlesim(_sahnesine_al(sahne_baslari, sureler, MAKS_TEMPO, uzatma, sure, konusan), MAKS_TEMPO, float(uzatma), 0.0, sure)
    kuyruk = son + SON_PAY - video_sn * MAKS_UZATMA
    return Yerlesim(baslar, MAKS_TEMPO, MAKS_UZATMA, kuyruk, video_sn * MAKS_UZATMA + kuyruk)


def yerlesim_uydur(sahne_baslari: list[float], sureler: list[float], video_sn: float, uzatma: float) -> Yerlesim:
    """İkinci dilin okuması, uzatması belli hazır görüntüye: görüntü yeniden yavaşlatılmaz, sığmayan sözde son kare bekler."""
    konusan, sure = [False] * len(sureler), video_sn * uzatma
    for tempo in np.linspace(1.0, MAKS_TEMPO, 7):
        baslar, son = _yerlestir(sahne_baslari, sureler, tempo, uzatma, konusan)
        if son + SON_PAY <= sure:
            return Yerlesim(_sahnesine_al(sahne_baslari, sureler, tempo, uzatma, sure, konusan), float(tempo), uzatma, 0.0, sure)
    kuyruk = son + SON_PAY - sure
    return Yerlesim(baslar, MAKS_TEMPO, uzatma, kuyruk, sure + kuyruk)


# ---------------------------------------------------------------------------
# Müzik ve miks
# ---------------------------------------------------------------------------
DUYULAN_DB, PES_EN_COK_DB = -6.0, -18.0       # müziğin telefonda duyulan yanı, toplamının en çok bu kadar altında kalsın; pes en çok bu kadar kısılır
MUZIK_DIZIN = str(KOK / "muzik")        # repoda gelen küçük CC0 seçki: pod'da indirme beklenmez


def muzik_tohumu(ruh: str, tohum: int, dizi: dict | None, klasor: str) -> int:
    """Kütüphaneden bu tonda en uzun süredir çalmamış parçayı seçtiren tohum: peş peşe videolarda aynı müzik duyulmasın. Dizinin her
    bölümünde ilk bölümün müziği çalar. Çalanlar `klasor`da durur; aynı iş yeniden denenirse parçası değişmez."""
    yol, secenek = os.path.join(klasor, "muzik_gecmisi.json"), RUHLAR[ruh].muzik
    kimlik = f"dizi {dizi['id']}" if dizi and dizi.get("id") else str(tohum)
    try:
        gecmis = {}                     # iş ya da dizi -> parça, en son çalan en sonda
        if os.path.isfile(yol):
            try:
                gecmis = dict(json.loads(Path(yol).read_text(encoding="utf-8")))
            except (ValueError, TypeError):     # bozulmuş dosya: baştan başlar
                pass
        parca = gecmis.pop(kimlik, None)
        if parca not in secenek:
            sira = {p: i for i, p in enumerate(gecmis.values())}
            parca = min(secenek, key=lambda p: (sira.get(p, -1), (secenek.index(p) - tohum) % len(secenek)))
        gecmis[kimlik] = parca
        Path(yol + ".yeni").write_text(json.dumps(dict(list(gecmis.items())[-300:])), encoding="utf-8")
        os.replace(yol + ".yeni", yol)
    except Exception as exc:            # müziğin çeşidi için video düşmez
        print(f"[ses] müzik geçmişi kullanılamadı: {type(exc).__name__}: {exc}", flush=True)
        return tohum
    return tohum + (secenek.index(parca) - tohum) % len(secenek)


KENDI_MUZIK_SN = 300                    # yüklenen müziğin yalnız başı okunur: saatlik kayıt belleği doldurmasın


def kendi_muzigi(yol: str) -> np.ndarray:
    """Mert'in botta (/muzigim) yüklediği müzik [n, 2]; çalınamayacak dosyada nedeniyle hata yükselir."""
    import muzik_kutuphanesi as mk
    import sfx_miks as sm

    x = mk.oku(yol, 2, KENDI_MUZIK_SN)
    if len(x) < 3 * SR:
        raise ValueError("3 saniyeden kısa")
    if sm.rms(x) < 1e-3:
        raise ValueError("içinde ses yok")
    return x


def muzik_sec(ruh: str, sure: float, tohum: int, kesmeler: list[float] = (), dikis: float = 0.0, kendi: str = ""):
    """(videonun boyunda müzik [n, 2], not). kendi: Mert'in yüklediği müziğin dosyası; kullanılamazsa kütüphane müziği çalar."""
    import muzik_kutuphanesi as mk

    uyari = ""
    if kendi:
        try:
            return duyulur(mk.kurguya_uydur(kendi_muzigi(kendi), sure, kesmeler, tohum, dikis)), "müzik senin yüklediğin"
        except Exception as exc:
            uyari = f"UYARI: yüklediğin müzik açılamadı, hazır müzik çaldı ({str(exc)[:80]}), "
    katalog, _ = mk.katalog_yukle(MUZIK_DIZIN)
    klipler = {k["dosya"]: k for tur in katalog.values() for k in tur}
    secenek = RUHLAR[ruh].muzik
    k = klipler[secenek[tohum % len(secenek)] + ".opus"]
    return duyulur(mk.kurguya_uydur(mk.oku(k["yol"], 2), sure, kesmeler, tohum // len(secenek), dikis)), f"{uyari}müzik {k['dosya']} ({k['lisans']})"


def duyulur(x: np.ndarray) -> np.ndarray:
    """Pesi baskın parçanın pesini kısar. Müziğin düzeyi bütün banda göre ayarlanır: enerjisi 250 Hz'in altında toplanan gerilim parçası
    telefonda hiç duyulmuyor, kulaklıkta uğulduyordu. Üstü zaten yeterli olan parçaya dokunulmaz.
    Duyulan yan, iki kanalın toplamıdır: telefon tek ses çalar, iki kanala yayılmış ezgi orada kısılır (8j963kz3'te müzik rüzgârın altında kaldı)."""
    F, f = np.fft.rfft(x, axis=0), np.fft.rfftfreq(len(x), 1 / SR)
    F2 = F.reshape(len(f), -1)
    guc, ust_mu = (np.abs(F2) ** 2).sum(1), f >= 250
    pes, ust = float(guc[~ust_mu].sum()), float(guc[ust_mu].sum())
    duyulan, pay = float((np.abs(F2[ust_mu].mean(1)) ** 2).sum()) * F2.shape[1], 10 ** (DUYULAN_DB / 10)
    if duyulan < pay * ust:         # kanalları birbirini götüren kayıt: pesini kısmak telefonda ezgiyi geri getirmez, kulaklıkta inceltir
        duyulan = ust
    if ust <= 0 or duyulan >= pay * (pes + ust):
        return x
    kis = max(10 ** (PES_EN_COK_DB / 20), ((duyulan / pay - ust) / pes) ** 0.5)
    gecis = np.clip(np.log2(np.maximum(f, 1) / 200) / np.log2(350 / 200), 0, 1)
    return np.fft.irfft(F * (kis + (1 - kis) * gecis).reshape(-1, *[1] * (x.ndim - 1)), len(x), axis=0).astype(np.float32)


def _wav_oku(yol: str, tempo: float = 1.0, hiz: int = SR) -> np.ndarray:
    af = ["-af", f"atempo={tempo:.4f}"] if tempo > 1.001 else []
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, *af, "-f", "f32le", "-ar", str(hiz), "-ac", "1", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


def konusma_anlari(x: np.ndarray) -> np.ndarray:
    """Konuşma olan 10 ms'lik karelerin başlangıç anları (sn); 120 ms'den kısa boşluklar konuşma sayılır."""
    k = len(x) // (SR // 100)
    guc = np.sqrt(np.mean(np.square(x[:k * (SR // 100)], dtype=np.float64).reshape(k, -1), axis=1) + 1e-12)
    sesli = np.flatnonzero(guc > guc.max() * 10 ** (-38 / 20))
    dolu = [np.arange(a, b if b - a <= 12 else a + 1) for a, b in zip(sesli[:-1], sesli[1:])]
    return np.concatenate([*dolu, sesli[-1:]]) / 100


# YouTube -14 LUFS'tan yüksek sesi kısar, alçak sesi yükseltmez: -16'da videomuz akışta yanındakilerden kısık kalıyordu.
HEDEF_LUFS, TAVAN_DBTP = -14.0, -1.5


def satirlari_dengele(parcalar: list[np.ndarray]) -> list[np.ndarray]:
    """Konuşmayı ortak seviyeye getirir. Satırlar arası fark 2 dB'e kadar korunur: fısıltı ile haykırış aynı
    yükseklikte olursa duygu kaybolur, daha büyük fark ise seviye tutarsızlığı gibi duyulur."""
    import sfx_miks as sm

    def aktif_rms(x):
        a, adim = sm.konusma_zarfi(x)
        return sm.rms(x[:len(a) * adim].reshape(len(a), adim)[a]) if a.any() else sm.rms(x)
    db = np.array([20 * np.log10(aktif_rms(x) + 1e-9) for x in parcalar])
    orta = np.median(db) if len(db) else 0.0
    return [x * np.float32(10 ** ((-20 + np.clip(d - orta, -2, 2) - d) / 20)) for x, d in zip(parcalar, db)]


def _sinirla(x: np.ndarray, kazanc_db: float) -> np.ndarray:
    tavan = 10 ** ((TAVAN_DBTP - 0.5) / 20)
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[1]), "-i", "-", "-af",
                        f"volume={kazanc_db:.2f}dB,alimiter=limit={tavan:.4f}:attack=5:release=80:level=disabled",
                        "-f", "f32le", "-"], input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    y = np.frombuffer(r.stdout, np.float32).reshape(-1, x.shape[1])
    return np.pad(y, ((0, max(0, len(x) - len(y))), (0, 0)))[:len(x)]


def yayin_seviyesi(mix: np.ndarray, olc=None) -> np.ndarray:
    """Karışımı [n, kanal] HEDEF_LUFS'a getirir, yalnız tepeleri sınırlar. Tek geçişli loudnorm hedefin ~4 dB altında kalıyor
    ve kazancı zaman içinde oynatıyordu; burada kazanç sabittir."""
    import sfx_miks as sm

    olc = olc or sm.ses_olc
    olcum = olc(mix)
    if olcum is None:
        print("[otonom_audio] UYARI: ses seviyesi ölçülemedi, ayarlanmadan geçildi", flush=True)
        return mix
    kazanc, y = HEDEF_LUFS - olcum[0], mix
    for _ in range(4):
        y = _sinirla(mix, kazanc)
        son = olc(y)
        if son is None or abs(HEDEF_LUFS - son[0]) < 0.3:
            break
        kazanc += HEDEF_LUFS - son[0]
    return y


def son_nefes(ses: np.ndarray, kesmeler: list[float]) -> np.ndarray | None:
    """Son sahneden önceki sessizlikte müziği kısan kazanç eğrisi: dönüş cümlesi bir nefeslik boşluğun ardından, müziğin
    kesmeyle geri gelişiyle duyulur. En az üç sahne ve NEFES_EN_AZ kadar boşluk yoksa None."""
    if len(kesmeler) < 2:
        return None
    k = int(kesmeler[-1] * SR)
    dolu = np.flatnonzero(np.abs(ses[:k]) > 0.01)
    bas = max(int(dolu[-1]) + SR // 20 if len(dolu) else 0, k - int(NEFES_SN * SR))
    if k - bas < NEFES_EN_AZ * SR:
        return None
    kazanc = np.ones(len(ses), np.float32)
    in_, cik = SR // 8, SR // 100
    kazanc[bas:k] = 10 ** (NEFES_DB / 20)
    kazanc[bas:bas + in_] = np.geomspace(1, 10 ** (NEFES_DB / 20), in_)
    kazanc[k - cik:k] = np.geomspace(10 ** (NEFES_DB / 20), 1, cik)
    return kazanc


def miks_yaz(satirlar, yer: Yerlesim, ruh: str, sahne_kesmeleri: list[float], out_wav: str, tohum: int = 0,
             parca_promptlari: list[str] = (), klipler: list[str] = (), muzik_duzeyi: str = "",
             basa_don: bool = False, kendi_muzik: str = "") -> str:
    """satirlar: [(no, wav, süre)]. Tam `yer.sure` uzunlukta, stereo, HEDEF_LUFS düzeyinde wav yazar; kullanılan müziği ve ortam sesini döndürür.
    parca_promptlari: 5 sn'lik parçaların promptları; sahnenin yerine uyan ortam sesi bunlardan seçilir.
    klipler: parça başına görüntü; yürüyen insanın adım sesleri görüntüyle aynı anda konur (otonom_ayak); çarpan kapı, düşen taş,
    çatlayan duvar ve kırılan camın sesi de (otonom_olay). Anlatıcının söz ettiği ses cümlenin ardından duyulur (otonom_anlatilan). muzik_duzeyi: MUZIK_PAYI'ndaki ad; ortam ve olay sesleri ondan etkilenmez.
    basa_don: bitince kendiliğinden başa dönen Short. Müzik ve ortam sönmez, sonları başlarına bağlanır: dönüşte sessizlik duyulmaz.
    kendi_muzik: Mert'in yüklediği müzik dosyası; boşsa ya da açılamazsa kütüphane müziği çalar."""
    import muzik_kutuphanesi as mk
    import sfx_miks as sm

    n = int(round(yer.sure * SR))
    ses = np.zeros(n, np.float32)
    for x, bas in zip(satirlari_dengele([_wav_oku(yol, yer.tempo) for _, yol, _ in satirlar]), yer.baslar):
        b = int(bas * SR)
        x = x[:n - b]
        ses[b:b + len(x)] += x
    pay, not_ = MUZIK_PAYI.get(muzik_duzeyi, (1.0, ""))
    try:
        muzik, bilgi = muzik_sec(ruh, yer.sure, tohum, sahne_kesmeleri, SON_SONME * basa_don, kendi_muzik if pay else "")
        bilgi = "müziksiz" if not pay else bilgi + not_
        # Müzik vuruşla girer ve kesmedeki vuruşu duyulsun diye sözden ancak 0,1 sn önce kısılmaya başlar
        muzik = sm.muzik_izi(ses, n, bool(satirlar), muzik, MUZIK_ARA_DB, giris=0.01, once=0.1, son=SON_DONUS,
                             cikis=SON_SONME * (not basa_don)) * np.float32(pay)
    except Exception as exc:        # ortam sesi gibi: bozuk kayıt, bir saatte çizilmiş videoyu düşürmez
        muzik, bilgi = np.zeros((n, 2), np.float32), f"UYARI: müzik konamadı ({type(exc).__name__}: {str(exc)[:80]})"
    nefes = son_nefes(ses, sahne_kesmeleri) if satirlar else None
    if nefes is not None:
        muzik *= nefes[:, None]
    mix = ses[:, None] + muzik          # söz ortada; müzik, ortam ve geçiş sesi stereo
    try:
        import otonom_ortam
        ortam = otonom_ortam.plan(list(parca_promptlari)) if parca_promptlari else []
        if any(ortam):
            mix = mix + otonom_ortam.iz(ses, ortam, [i * PARCA_SN * yer.uzatma for i in range(len(ortam))], SR, lambda yol: mk.oku(yol, 2), tohum, basa_don)
            bilgi += ", ortam " + "+".join(dict.fromkeys(a for s in ortam for a, _, _ in s))
    except Exception as exc:        # ortam sesi süstür: kayıt eksik ya da bozuksa video onsuz çıkar
        bilgi += f", ortam sesi atlandı ({type(exc).__name__}: {str(exc)[:80]})"
    try:
        import otonom_ayak
        adim, ozet = otonom_ayak.adimlar(list(parca_promptlari), list(klipler), yer.uzatma, PARCA_SN, lambda yol: (mk.oku(yol), SR))
        if adim:
            mix = mix + otonom_ayak.iz(ses, adim, SR, mk.oku, tohum)
        bilgi += f", ayak sesi: {ozet}" if ozet else ""
    except Exception as exc:        # ortam sesi gibi: hatası videoyu düşürmez
        bilgi += f", adım sesi atlandı ({type(exc).__name__}: {str(exc)[:80]})"
    olay = []
    try:
        import otonom_olay
        olay, ozet = otonom_olay.plan(list(parca_promptlari), list(klipler), yer.uzatma, PARCA_SN, lambda yol: (mk.oku(yol), SR), str(Path(out_wav).parent))
        if olay:
            mix = mix + otonom_olay.iz(ses, olay, SR, mk.oku)
        bilgi += f", olay sesi: {ozet}" if ozet else ""
    except Exception as exc:
        bilgi += f", olay sesi atlandı ({type(exc).__name__}: {str(exc)[:80]})"
    try:
        import otonom_anlatilan
        import otonom_olay
        anlatilan, ozet = otonom_anlatilan.plan(satirlar, yer.baslar, yer.tempo, yer.sure, list(parca_promptlari)) if parca_promptlari else ([], "")
        if anlatilan:
            mix = mix + otonom_olay.iz(ses, anlatilan, SR, mk.oku, otonom_anlatilan.DUZEY_DB)
            olay = olay + anlatilan
        bilgi += f", anlatılan ses: {ozet}" if ozet else ""
    except Exception as exc:
        bilgi += f", anlatılan ses atlandı ({type(exc).__name__}: {str(exc)[:80]})"
    # Söz sürerken geçiş sesi konmaz: hece hışırtının altında kalmasın (sesin kesmeden 0,3 sn öncesine kadarki başı duyulmayacak kadar kısık)
    # Kesmede eşya kırılıyorsa da konmaz: hışırtı kırılmayı örter
    sessiz = [k for k in (sahne_kesmeleri if nefes is None else sahne_kesmeleri[:-1])
              if not any(abs(t - k) < 0.3 for t, _ in olay) and not np.any(np.abs(ses[int(max(0, k - 0.3) * SR):int((k + sm.GECIS_SON) * SR)]) > 0.01)]
    if sessiz:
        mix = mix + sm.gecis_izi(ses, n, sessiz, bool(satirlar))
    mix = yayin_seviyesi(mix)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
                    "-c:a", "pcm_s24le", out_wav], input=mix.astype(np.float32).tobytes(), check=True)
    return bilgi
