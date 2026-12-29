"""Fon müziği kütüphanesi: kategorili, yalnız CC0 lisanslı müzik; çalışma anı seçici + süreye uydurucu.

Dizin düzeni (MERT_MUZIK_DIZIN, varsayılan /workspace/muzik):
  katalog.json                       [{"dosya": "sakin_ambiyans/0001.flac", "tur": "sakin_ambiyans",
                                       "lisans": "CC0-1.0", "kaynak_url": "...", "id": "archive:...",
                                       "sure": 143.2}, ...]
  komik_neseli/ sinematik_epik/ gerilim_gizem/ sakin_ambiyans/   (48 kHz mono FLAC)

LİSANS KURALI: katalogda lisansı açıkça CC0 olmayan ya da kaynak URL'si/id'si olmayan kayıt yüklenmez
(Freesound/Sonniss/BBC yok; PDM bile müzikte kabul edilmez). Dosyayı olmayan kayıt da atlanır ve
uyarı olarak döner: hiçbir şey sessizce yutulmaz.

Bu modül yalnız seçim ve süreye uydurmayı yapar; seviye/ducking/fade karışımı sfx_miks.karistir'dedir."""
import json
import os
import re
import subprocess

import numpy as np

SR = 48000
TURLER = ("komik_neseli", "sinematik_epik", "gerilim_gizem", "sakin_ambiyans")
# API değerleri (server_main/config): "yok" = müzik yok, "oto" = prompttan türet, ya da bir tür
DEGERLER = ("yok", "oto") + TURLER
VARSAYILAN_TUR = "sakin_ambiyans"          # "oto" hiçbir ipucu bulamazsa nötr zemin
VARSAYILAN_DIZIN = os.environ.get("MERT_MUZIK_DIZIN", "/workspace/muzik")
KATALOG_ADI = "katalog.json"
KABUL_LISANS = {"cc0-1.0", "cc0"}
EN_KISA_KLIP_SN = 15.0                     # bundan kısa klip döngüde belirgin tekrar yapar
CAPRAZ_SN = 2.0                            # döngü dikişi: eşit güçlü çapraz geçiş

_IPUCLARI = {
    "komik_neseli": r"komik|eğlenceli|eglenceli|neşeli|nesheli|neseli|şen\b|mizah|funny|cheerful|playful|comedy|"
                    r"comic|çocuk|cocuk|oyuncu|dans\w*|party|parti|kutlama|happy|joyful",
    "sinematik_epik": r"epik|destans|savaş|savas|kahraman|epic|cinematic|sinematik|dramatik|dramatic|battle|hero|"
                      r"görkemli|gorkemli|ordu|zafer|victory|trailer|fragman",
    "gerilim_gizem": r"gerilim|gizem|korku|karanlık|karanlik|tehlike|dedektif|suspense|mystery|horror|dark\b|"
                     r"thriller|ürkütücü|urkutucu|cinayet|tekinsiz|haunted|eerie|stalk|takip",
    "sakin_ambiyans": r"sakin|huzur|dinlendirici|meditasyon|doğa|doga\b|calm|peaceful|relax|ambient|serene|"
                      r"gün batımı|gun batimi|sunset|deniz|sahil|orman|göl\b|gol\b|yağmur|yagmur",
}
_DUYGU = {"mutlu": "komik_neseli", "neşeli": "komik_neseli", "heyecanlı": "komik_neseli",
          "korku": "gerilim_gizem", "gergin": "gerilim_gizem", "üzgün": "sakin_ambiyans",
          "sakin": "sakin_ambiyans", "kızgın": "sinematik_epik", "öfke": "sinematik_epik"}


class MuzikHatasi(Exception):
    def __init__(self, kod, mesaj):
        super().__init__(f"{kod}: {mesaj}")
        self.kod = kod


def gecerli_deger(deger):
    return deger is None or str(deger).strip().lower() in DEGERLER


def tur_coz(muzik_turu, metin="", duygu=None):
    """API değerini somut türe çevirir. "yok"/None/boş -> None (müzik yok). "oto": prompt metnindeki
    tür ipuçlarının en çoğuna göre; eşitlik ya da ipucu yoksa duygudan, o da yoksa VARSAYILAN_TUR."""
    v = (muzik_turu or "").strip().lower() if muzik_turu is not None else ""
    if v in ("", "yok"):
        return None
    if v in TURLER:
        return v
    if v != "oto":
        raise ValueError(f"geçersiz muzik_turu: {muzik_turu!r} (geçerli: {', '.join(DEGERLER)})")
    # yalnız sözcük başında: "düşen" -> şen, "koşuyordu" -> ordu, "performans" -> orman yanlış müzik seçtiriyordu
    puan = {t: len(re.findall(rf"(?<!\w)(?:{d})", metin or "", re.I)) for t, d in _IPUCLARI.items()}
    en = max(puan.values())
    if en > 0:
        adaylar = [t for t in TURLER if puan[t] == en]
        if len(adaylar) == 1:
            return adaylar[0]
    d = (duygu or "").strip().lower()
    return _DUYGU.get(d, VARSAYILAN_TUR)


def katalog_yukle(dizin=None):
    """({tur: [kayıt]}, [uyarı]). Lisansı CC0 olmayan / kaynağı belgesiz / dosyası olmayan kayıt atlanır ve
    uyarıya yazılır. Katalog hiç yoksa MuzikHatasi('MUZ_KATALOG_YOK')."""
    dizin = dizin or VARSAYILAN_DIZIN
    yol = os.path.join(dizin, KATALOG_ADI)
    try:
        with open(yol, encoding="utf-8") as f:
            ham = json.load(f)
    except (OSError, ValueError) as exc:
        raise MuzikHatasi("MUZ_KATALOG_YOK", f"{yol} okunamadı ({type(exc).__name__})")
    sonuc, uyarilar, elenen = {t: [] for t in TURLER}, [], {"lisans": 0, "kaynak": 0, "dosya": 0, "tur": 0, "sure": 0}
    for k in ham if isinstance(ham, list) else []:
        if k.get("tur") not in sonuc:
            elenen["tur"] += 1
        elif str(k.get("lisans", "")).strip().lower() not in KABUL_LISANS:
            elenen["lisans"] += 1
        elif not (k.get("kaynak_url") and k.get("id")):
            elenen["kaynak"] += 1
        elif not os.path.isfile(os.path.join(dizin, k.get("dosya", ""))):
            elenen["dosya"] += 1
        elif float(k.get("sure") or 0) < EN_KISA_KLIP_SN:
            elenen["sure"] += 1
        else:
            sonuc[k["tur"]].append({**k, "yol": os.path.join(dizin, k["dosya"])})
    if any(elenen.values()):
        uyarilar.append("müzik kataloğunda elenen kayıtlar: " + ", ".join(
            f"{n} {s}" for s, n in elenen.items() if n))
    return sonuc, uyarilar


def sec(katalog, tur, tohum=0):
    """Türden deterministik bir klip (aynı tohum aynı klip). Tür boşsa MuzikHatasi('MUZ_TUR_BOS')."""
    adaylar = sorted(katalog.get(tur) or [], key=lambda k: k["dosya"])
    if not adaylar:
        raise MuzikHatasi("MUZ_TUR_BOS", f"'{tur}' türünde kullanılabilir CC0 klip yok")
    return adaylar[int(tohum) % len(adaylar)]


def oku(yol, kanal=1, en_cok_sn=None):
    """48 kHz float32 (ffmpeg): tek kanalda [n], stereoda [n, 2]. en_cok_sn: yalnız baştaki bu kadar saniye."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, *(["-t", str(en_cok_sn)] if en_cok_sn else []), "-f", "f32le", "-ar", str(SR), "-ac", str(kanal), "-"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise MuzikHatasi("MUZ_KLIP_OKUNAMADI", f"{os.path.basename(yol)}: {r.stderr.decode(errors='replace')[:120]}")
    x = np.frombuffer(r.stdout, np.float32).copy()
    return x if kanal == 1 else x[:len(x) // kanal * kanal].reshape(-1, kanal)


def sureye_uydur(x, sure, tohum=0, capraz=CAPRAZ_SN):
    """Klibi `sure` saniyeye getirir: uzunsa tohumdan türeyen bir başlangıçtan keser, kısaysa eşit güçlü
    çapraz geçişle döngüler. Başlangıç kırpması yalnız klip süreden uzunsa yapılır (kısa klibi bozmaz)."""
    n = int(round(sure * SR))
    x = np.asarray(x, np.float32)
    if len(x) == 0 or n <= 0:
        return np.zeros((max(n, 0), *x.shape[1:]), np.float32)
    if len(x) >= n:
        pay = len(x) - n
        bas = int((int(tohum) * 2654435761) % (pay + 1)) if pay else 0
        return x[bas:bas + n].copy()
    c = min(int(capraz * SR), len(x) // 3)
    t = np.linspace(0.0, 1.0, c, dtype=np.float32).reshape(-1, *[1] * (x.ndim - 1))
    cik, gir = np.cos(t * np.pi / 2), np.sin(t * np.pi / 2)       # eşit güç
    out = x.copy()
    while len(out) < n:
        out[-c:] = out[-c:] * cik + x[:c] * gir
        out = np.concatenate([out, x[c:]])
    return out[:n]


_ADIM = SR // 100          # çözümleme karesi: 10 ms


def vuruslar(x):
    """10 ms'lik karelerde (vuruş gücü, düzey dB). Güç: bantlardaki ani enerji artışı, parçanın belirgin vuruşu ~1."""
    x = x if x.ndim == 1 else x.mean(1)
    k = max(1, (len(x) - 1024) // _ADIM + 1)
    kare = np.lib.stride_tricks.sliding_window_view(np.pad(x, (0, max(0, 1024 - len(x)))), 1024)[::_ADIM][:k]
    enerji = np.abs(np.fft.rfft(kare * np.hanning(1024).astype(np.float32), axis=1)) ** 2
    sinir = np.unique(np.geomspace(2, 512, 17).astype(int))
    bant = np.log10(np.add.reduceat(enerji, sinir[:-1], axis=1) + 1e-4)
    guc = np.zeros(k)
    guc[1:-1] = np.maximum(0, bant[2:] - bant[:-2]).sum(1)
    return guc / (np.percentile(guc, 95) + 1e-9), 10 * np.log10(np.mean(np.square(kare), axis=1) + 1e-9)


def _yumusat(db, kare):
    return 10 * np.log10(np.convolve(10 ** (db / 10), np.ones(kare) / kare, "same") + 1e-9)


def _vurusta_dongu(x, n):
    """Kısa parçayı uzatır; dikişte parçanın sonundaki ve başındaki vuruşlar üst üste gelir, ritim aksamaz."""
    guc = vuruslar(x)[0]
    c = min(int(CAPRAZ_SN * SR), len(x) // 3) // _ADIM
    bas = guc[:c] - guc[:c].mean()
    # Parçanın son 1,5 dikişlik bölümünde başın vuruş dizisine en çok uyan yer
    yer = max(range(len(guc) - c - c // 2, len(guc) - c), key=lambda i: float(np.dot(guc[i:i + c] - guc[i:i + c].mean(), bas)))
    return sureye_uydur(x[:(yer + c) * _ADIM], n / SR, capraz=c * _ADIM / SR)


def basa_bagla(x, onceki):
    """x'in sonunu, kayıtta başından hemen önce çalan bölüme (`onceki`) eşit güçle geçirir: x bitip başa dönünce kayıt kesilmeden akar."""
    f = len(onceki)
    t = np.linspace(0.0, np.pi / 2, f, dtype=np.float32).reshape(-1, *[1] * (x.ndim - 1))
    return np.concatenate([x[:-f], x[-f:] * np.cos(t) + onceki * np.sin(t)])


def kurguya_uydur(x, sure, kesmeler=(), tohum=0, dikis=0.0):
    """Parçanın videoya en iyi oturan `sure` saniyesi: bir vuruşla girer, sahne kesmeleri (sn) vuruşlara denk gelir, ortasında
    boşluk kalmaz, sonunda parça sönmüş olmaz. Rastgele yerden kesmek müziği ezginin ortasından, bazen de sönerken başlatıyordu.
    Tohum birbirine yakın puanlı yerler arasında seçer: aynı parça her videoda aynı yerden başlamaz.
    dikis: başa dönen videoda sonun başa bağlandığı süre (sn); bitiş de bir vuruşa denk getirilir ki dönüşte ritim aksamasın."""
    n = int(round(sure * SR))
    x = np.asarray(x, np.float32)
    if n <= 0 or len(x) < 4 * 1024:
        return sureye_uydur(x, sure, tohum)
    duzey = _yumusat(vuruslar(x)[1], 50)
    dolu = np.flatnonzero(duzey > np.median(duzey) - 12)
    x = x[dolu[0] * _ADIM:(dolu[-1] + 1) * _ADIM]                   # baştaki ve sondaki sönük bölüm
    if len(x) < n + 4 * SR:
        x = _vurusta_dongu(x, n + min(8 * SR, len(x)))
    guc, db = vuruslar(x)
    duzey = _yumusat(db, 50) - np.median(db)
    m, son = n // _ADIM, len(guc) - n // _ADIM
    tepe = np.max([np.r_[guc[k:], np.zeros(k)] if k >= 0 else np.r_[np.zeros(-k), guc[:k]] for k in range(-3, 4)], axis=0)       # +-30 ms
    kes = [int(round(k * 100)) for k in kesmeler if 0 < k < sure - 0.5]
    agirlik = np.r_[np.ones(max(0, len(kes) - 1)), [2.0] * bool(kes)]                   # son sahne iki kat önemli
    f = int(dikis * SR)
    ilk = -(-f // _ADIM)                                                                # başından önce dikiş kadar kayıt kalsın
    if f:
        kes, agirlik = [*kes, m], np.r_[agirlik, 0.5]

    def puan(b):
        bolum = duzey[b:b + m]
        return (min(guc[b + 1:b + 3].max(), 1.5) + float(np.clip(bolum[10:60].mean() / 3, -3, 1)) + min(0.0, bolum[-200:].mean() + 6) / 3
                + (2 * float(np.average([min(tepe[b + k], 1.5) for k in kes], weights=agirlik)) if kes else 0.0)
                + 0.5 * float(np.clip((bolum[-2 * m // 5:].mean() - bolum[:2 * m // 5].mean()) / 6, -1, 1)) - 5 * float(np.mean(bolum < -18)))

    adaylar = sorted(((puan(b), -b) for b in range(ilk, max(ilk + 1, son - 2)) if b == ilk or guc[b + 1:b + 3].max() > 0.5), reverse=True)
    secilen = []
    for p, b in adaylar:
        if p < adaylar[0][0] - 0.35 or len(secilen) == 4:
            break
        if all(abs(b - y) > 50 for y in secilen):
            secilen.append(b)
    bas = -secilen[int(tohum) % len(secilen)] * _ADIM
    y = x[bas:bas + n].copy()
    return basa_bagla(y, x[bas - f:bas]) if f else y


def parca_uret(tur, sure, tohum=0, dizin=None):
    """(ses, bilgi, uyarılar): türden klip seçip süreye uydurur. Hata MuzikHatasi olarak yükselir."""
    katalog, uyarilar = katalog_yukle(dizin)
    k = sec(katalog, tur, tohum)
    x = sureye_uydur(oku(k["yol"]), sure, tohum)
    return x, {"tur": tur, "dosya": k["dosya"], "lisans": k["lisans"], "kaynak_url": k["kaynak_url"],
               "klip_sure": k.get("sure")}, uyarilar
