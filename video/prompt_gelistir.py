#!/usr/bin/env python3
"""
Otomatik prompt geliştirici: kısa Türkçe fikir -> Wan'ın sevdiği 80-120 kelimelik İngilizce paragraf.

  python prompt_gelistir.py "yağmurda yürüyen yaşlı adam"
  python prompt_gelistir.py "çatıda dans eden kız" --dikey
  python prompt_gelistir.py "sisli dağlarda drone çekimi" --llm      # küçük yerel LLM ile yeniden yazım
  python generate.py --gelistir --prompt "karda koşan tilki"         # üretimden önce otomatik

Üç katman, hepsi ücretsiz ve yerel:
  1. Çeviri: Helsinki-NLP/opus-mt-tr-en (~300 MB, CPU). Yoksa kutuphane.json'daki küçük sözlük.
  2. Kurallar: promptlar/kutuphane.json -> "gelistirici". Tür (insan/hayvan/araç/ürün/manzara),
     ışık, hava, kamera isteği algılanır; formül: çekim + özne + hareket + kamera + ortam + ışık + lens + doku.
  3. İsteğe bağlı --llm: Qwen2.5-1.5B-Instruct (~3 GB, Apache 2.0). Kütüphanedeki şablonlar örnek
     olarak verilir; çıktı beğenilmezse kural tabanlı sonuca dönülür.

GPU kullanılmaz (varsayılan CPU), bu yüzden video modelinin VRAM'ine dokunmaz. --cihaz cuda seçilirse
model iş bitince bellekten silinir. Hızlı modda (guidance 1.0) negatif prompt çalışmadığı için
çıktıda yalnızca olumlu ifadeler kalır ("no blur" -> "sharp focus").
"""
import argparse
import gc
import json
import os
import re

# Türkçe karakter normalizasyon — yazım toleransı için (ç→c, ğ→g, ı→i, ö→o, ş→s, ü→u)
_TR_ASCII_MAP = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosucgiosu")


def tr_normalize(metin: str) -> str:
    return metin.translate(_TR_ASCII_MAP)

KUTUPHANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "promptlar", "kutuphane.json")
CEVIRI_MODELI = os.environ.get("GELISTIR_CEVIRI", "Helsinki-NLP/opus-mt-tr-en")
# Varsayılan modelin ana dalında yalnızca pytorch_model.bin var. transformers >= 4.50, torch < 2.6'da
# .bin yüklemeyi reddediyor (CVE-2025-32434): A40 pod'unda (torch 2.4.1) her istekte ValueError ->
# kaba sözlük çevirisi. HF'nin SFconvertbot'unun safetensors dönüşümü (refs/pr/3) ana daldaki .bin ile
# birebir aynı ağırlıklar (259/259 tensör, fark 0.0); commit'e sabitlendi.
_CEVIRI_SAFETENSORS = {"Helsinki-NLP/opus-mt-tr-en": "a01ed04b0bd6624fb4f699e3a8d8880a7004e00f"}
LLM_MODELI = os.environ.get("GELISTIR_LLM", "Qwen/Qwen2.5-1.5B-Instruct")

_kut = None
_ceviri = None  # (tokenizer, model) önbelleği; CPU'da ~300 MB, arayüzde bir kez yüklenir


def kutuphane():
    global _kut
    if _kut is None:
        with open(KUTUPHANE, encoding="utf-8") as f:
            _kut = json.load(f)
    return _kut


# ---------------------------------------------------------------- metin yardımcıları
def kucuk(metin):
    """Türkçe'ye uygun küçük harf (İ -> i, I -> ı)."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def eslesir(metin, anahtar):
    """Anahtar bir kelimenin başında geçiyor mu? "=" ile başlayan anahtar tam kelime olmalı ("=at" atlet'i tutmaz)."""
    tam = anahtar.startswith("=")
    a = re.escape(kucuk(anahtar.lstrip("=")).strip())
    # Yokluk eki (-sız/-siz/-suz/-süz) anlamı tersine çevirir: "yağmursuz" yağmur şablonunu,
    # "sessiz" ses şablonunu tetiklememeli (şimşek testi 4'te "Yağmursuz kuru bir fırtına"
    # yağmur damlası şablonu ekletti).
    desen = rf"(?<!\w){a}(?!\w)" if tam else rf"(?<!\w){a}(?!s[ıiuü]z)"
    return re.search(desen, metin) is not None


def herhangi(metin, anahtarlar):
    return any(eslesir(metin, a) for a in anahtarlar)


def kelime_sayisi(metin):
    return len(re.findall(r"[A-Za-z0-9'-]+", metin))


# ---------------------------------------------------------------- ASCII Türkçe (P0, 7 Ara)
# "kutup tilkisi karda kosarken" Türkçe harf içermediği için "zaten İngilizce" sayılıyor, çeviri
# atlanıyor ve Wan'a ham Türkçe gidiyordu (pod: kutup AYISI üretti). Türkçe sözcük/ek tabanlı tespit +
# sözlükten harf onarımı ("kosarken" -> "koşarken"); onarılan metin kurallara ve çeviriye girer.
_TR_GUCLU_EK = re.compile(
    r"(?:[iu]yor(?:lar|du|dum|sun|uz|um)?|yor(?:lar|du)?|[ae]rken|[iu]yordu|m[ae]y[ae]|"
    r"l[ae]r[iu](?:n|nda|nde)?|s[iu]nd[ae]|[iu]nd[ae]|[iu]nd[ae]n|y[ae]r[ae]k|[ae]r[ae]k|m[iu]s)$")
_TR_KISA_EK = frozenset({"", "a", "e", "i", "u", "da", "de", "ta", "te", "dan", "den", "tan", "ten", "in", "un",
                         "nin", "nun", "si", "su", "yi", "yu", "ya", "ye", "la", "le", "lar", "ler", "li", "lu",
                         "sin", "sun", "ni", "nu", "na", "ne", "nda", "nde", "isi", "usu", "inda", "inde",
                         "ki", "dir", "dur", "tir", "tur", "dan", "yla", "yle", "ndan", "nden"})
_TR_ISLEV = frozenset({"ve", "bir", "ile", "gibi", "cok", "bu", "su", "icinde", "uzerinde", "altinda",
                       "yaninda", "onunde", "arkasinda", "dogru", "sonra", "once", "kadar", "hem", "ya", "veya",
                       "ama", "fakat", "cunku", "olan", "olarak", "eden", "yapan", "giden", "gelen"})
_EN_ORTAK = frozenset({"a", "an", "the", "of", "in", "on", "at", "with", "and", "or", "to", "by", "for", "from",
                       "is", "are", "shot", "cinematic", "4k", "8k", "hd", "slow", "motion", "close", "up",
                       "wide", "angle", "camera", "light", "golden", "hour", "night", "day", "film", "style",
                       "video", "scene", "background", "portrait", "landscape", "aerial", "drone", "view",
                       "realistic", "photorealistic", "detailed", "lens", "focus", "sharp", "soft"})
_tr_sozcuk = None


def _tr_sozcukleri():
    """{ascii_bicim: türkçe_bicim} — sözlük anahtarları ve kütüphanedeki Türkçe harfli sözcükler.
    Aynı ASCII biçimine birden çok Türkçe sözcük düşerse (cam/çam) belirsiz sayılır ve eklenmez."""
    global _tr_sozcuk
    if _tr_sozcuk is None:
        g = kutuphane()["gelistirici"]
        kaynak = set()
        for k in g.get("sozluk", {}):
            kaynak.update(re.findall(r"[a-zçğıöşü]+", kucuk(k)))
        kaynak.update(w for w in re.findall(r"[a-zçğıöşü]+", kucuk(json.dumps(kutuphane(), ensure_ascii=False)))
                      if re.search(r"[çğıöşü]", w))
        harita, belirsiz = {}, set()
        for w in kaynak:
            a = tr_normalize(w)
            if a in harita and harita[a] != w:
                belirsiz.add(a)
            harita.setdefault(a, w)
        for a in belirsiz:
            harita.pop(a, None)
        _tr_sozcuk = harita
    return _tr_sozcuk


def _tr_kok(sozcuk):
    """ASCII sözcüğün bilinen Türkçe kök/sözcükle eşleşmesi: (türkçe_önek, kalan_ek) ya da None."""
    harita = _tr_sozcukleri()
    if sozcuk in harita:
        return harita[sozcuk], ""
    for L in range(len(sozcuk) - 1, 2, -1):
        on = sozcuk[:L]
        if on in harita and sozcuk[L:] in _TR_KISA_EK | {"m", "n", "k"} | set() or (
                on in harita and _TR_GUCLU_EK.search(sozcuk[L:] or "-") and L >= 3):
            return harita[on], sozcuk[L:]
    # sözlükte yalnız çekimli biçim varsa ("koşan"): en uzun ortak önek (>= 3, Türkçe harfi önekte)
    en_iyi = None
    for a, w in harita.items():
        L = 0
        while L < min(len(a), len(sozcuk)) and a[L] == sozcuk[L]:
            L += 1
        if L >= 3 and re.search(r"[çğıöşü]", w[:L]) and (en_iyi is None or L > en_iyi[0]):
            en_iyi = (L, w)
    if en_iyi and (_TR_GUCLU_EK.search(sozcuk) or sozcuk[en_iyi[0]:] in _TR_KISA_EK):
        return en_iyi[1][:en_iyi[0]], sozcuk[en_iyi[0]:]
    return None


def _tr_ek_uyumu(on, ek):
    """ASCII ekteki dar ünlüleri (i/u) büyük ünlü uyumuna göre ı/i/u/ü yapar: yüz+uyor -> yüzüyor."""
    son = next((c for c in reversed(on) if c in "aeıioöuü"), "e")
    cikti = []
    for c in ek:
        if c in "iu":
            c = {"a": "ı", "ı": "ı", "e": "i", "i": "i", "o": "u", "u": "u", "ö": "ü", "ü": "ü"}[son]
        cikti.append(c)
        if c in "aeıioöuü":
            son = c
    return "".join(cikti)


def _ascii_turkce_sozcuk_mu(sozcuk):
    if sozcuk in _EN_ORTAK or len(sozcuk) < 2 or sozcuk in _en_sozcukleri():
        return False
    if sozcuk in _TR_ISLEV:
        return True
    if len(sozcuk) >= 5 and _TR_GUCLU_EK.search(sozcuk):
        return True
    # sözlükteki (elle seçilmiş) Türkçe sözcük birebir: "kedi", "tilki", "kiz"; İngilizceyle çakışanlar hariç
    if sozcuk in _tr_sozluk_ascii():
        return True
    # kısa sözcükler İngilizceyle çakışır (ice->içe, car->çar, top): tespitte sayılmaz, onarımda kullanılır
    return len(sozcuk) >= 5 and _tr_kok(sozcuk) is not None


_EN_CAKISAN = frozenset({"at", "top", "can", "son", "ice", "car", "bat", "pet", "set", "bar", "ben", "kim",
                         "hat", "pan", "pin", "tan", "ton", "tin", "ek", "her", "on", "the", "bin", "dan"})
_tr_sozluk_ascii_k = None


def _tr_sozluk_ascii():
    global _tr_sozluk_ascii_k
    if _tr_sozluk_ascii_k is None:
        _tr_sozluk_ascii_k = frozenset(
            tr_normalize(w) for k in kutuphane()["gelistirici"].get("sozluk", {})
            for w in re.findall(r"[a-zçğıöşü]+", kucuk(k))) - _EN_ORTAK - _EN_CAKISAN - _en_sozcukleri()
    return _tr_sozluk_ascii_k


_en_sozcuk_k = None


def _en_sozcukleri():
    """Kütüphanenin İngilizce metinlerindeki sözcükler (sözlük karşılıkları + Türkçe harfsiz uzun
    şablon cümleleri): "uniform", "neon", "open" gibi iki dilde de geçen sözcük Türkçe sayılmasın."""
    global _en_sozcuk_k
    if _en_sozcuk_k is None:
        metinler = list(kutuphane()["gelistirici"].get("sozluk", {}).values())

        def gez(o):
            if isinstance(o, str):
                if len(o.split()) >= 5 and not re.search(r"[çğıöşüÇĞİÖŞÜ]", o):
                    metinler.append(o)
            elif isinstance(o, dict):
                for v in o.values():
                    gez(v)
            elif isinstance(o, list):
                for v in o:
                    gez(v)
        gez(kutuphane())
        _en_sozcuk_k = frozenset(w for m in metinler for w in re.findall(r"[a-z]+", str(m).lower()))
    return _en_sozcuk_k


def ascii_turkce_mi(metin):
    """Türkçe harf kullanılmadan yazılmış Türkçe mi? (sözcük/ek tabanlı)"""
    if re.search(r"[çğıöşüÇĞİÖŞÜ]", metin):
        return False
    sozcukler = [w for w in re.findall(r"[a-z]+", kucuk(metin)) if len(w) >= 2]
    if not sozcukler:
        return False
    tr = sum(_ascii_turkce_sozcuk_mu(w) for w in sozcukler)
    return tr >= 2 and tr / len(sozcukler) >= 0.3 or (len(sozcukler) <= 3 and tr >= 1 and tr * 2 >= len(sozcukler))


def turkce_harf_onar(metin):
    """ASCII Türkçe metinde bilinen sözcüklerin Türkçe harflerini geri koyar; değilse metni aynen döndürür."""
    if not ascii_turkce_mi(metin):
        return metin

    def onar(m):
        w = m.group(0)
        k = kucuk(w)
        if k in _EN_ORTAK:
            return w
        bul = _tr_kok(k)
        if not bul:
            return w
        on, ek = bul
        yeni = on + _tr_ek_uyumu(on, ek)
        return yeni[:1].upper() + yeni[1:] if w[:1].isupper() else yeni
    return re.sub(r"[A-Za-z]+", onar, metin)


def ingilizce_mi(metin):
    """Türkçe harf yoksa, ASCII ağırlıklıysa ve ASCII Türkçe sözcük/ek taşımıyorsa İngilizce say."""
    if re.search(r"[çğıöşüÇĞİÖŞÜ]", metin):
        return False
    harf = [c for c in metin if c.isalpha()]
    if not (bool(harf) and sum(c.isascii() for c in harf) / len(harf) > 0.97):
        return False
    return not ascii_turkce_mi(metin)


def cumle(metin):
    metin = metin.strip().rstrip(".").strip()
    return metin[:1].upper() + metin[1:] + "." if metin else ""


# Olumsuz yüklem -> olumlu karşılık. "The cloud does not change" kalıbı aşağıdaki genel
# "no/do not ..." silmesine kalırsa cümle "The shape of the cloud ." diye yüklemsiz kalıyordu.
_OLUMSUZ_YUKLEM = [
    (r"\b(?:does not|doesn't|never) (?:change|changes)\b", "remains unchanged"),
    (r"\b(?:do not|don't|never) change\b", "remain unchanged"),
    (r"\b(?:does not|doesn't|never) moves?\b", "remains still"),
    (r"\b(?:do not|don't) move\b", "remain still"),
    (r"\b(?:is|are) not changing\b", "stay constant"),
]
# "no/without X" öbeği bir sonraki ", ; :" ya da " and/but/while" bağlacında biter; yoksa
# "A dry storm without rain and the air is dry" cümlesinin devamını da silerdi (şimşek testi 5).
_OLUMSUZ_KALIP = re.compile(
    r"\b(?:(no|without)\b[^,.;:!?]*?(?=\s+(?:and|but|while)\b|[,.;:!?]|$)"
    r"|(never|avoid|don't|do not|does not|doesn't)\b[^,.;:!?]*)", re.I)
# "no/without X" bir isim öbeğini niteler ("A dry storm without rain" -> "A dry storm"); önünde
# bu fiiller varsa öbek yüklemin parçasıdır ("There are no people") ve silinince cümle yarım kalır.
_YUKLEM_SONU = re.compile(r"\b(is|are|was|were|be|been|has|have|had|there's|contains?|shows?|includes?)\s*$", re.I)


def _olumsuz_temizle(cumle_metni):
    """Kalan olumsuz kalıpları cümleden çıkarır. "no/without X" niteleyicisi ve virgülle ayrılmış
    öğeler yalnızca kendi kısmıyla silinir; olumsuzluk cümlenin yüklemiyse (önünde ayırıcı yok ya
    da "there are no ...") yarım cümle bırakmamak için cümle tümden atılır."""
    while True:
        m = _OLUMSUZ_KALIP.search(cumle_metni)
        if not m:
            cumle_metni = cumle_metni.lstrip(" ,;:")
            return cumle_metni[:1].upper() + cumle_metni[1:]
        once = cumle_metni[:m.start()].rstrip()
        w = re.search(r"\bwith\s*$", once, re.I)
        if w:
            once = once[:w.start()].rstrip()
        elif once and not once.endswith((",", ";", ":")):
            if not m.group(1) or _YUKLEM_SONU.search(once):
                return ""
        sonra = cumle_metni[m.end():].lstrip()
        if m.group(1):  # öbek silinince baştaki bağlaç kalmasın: "A storm and the air" -> "A storm, the air"
            sonra = re.sub(r"^(?:and|but|while)\b\s*", ", " if once else "", sonra, flags=re.I)
        cumle_metni = (once + " " + sonra).strip()


def olumlu_yap(metin):
    """Olumsuz ifadeleri olumlu karşılıklarına çevirir ya da siler (CFG 1.0'da negatif çalışmaz)."""
    for olumsuz, olumlu in kutuphane()["gelistirici"]["olumlu"].items():
        metin = re.sub(rf"\b{re.escape(olumsuz)}\b", olumlu, metin, flags=re.I)
    for desen, olumlu in _OLUMSUZ_YUKLEM:
        metin = re.sub(desen, olumlu, metin, flags=re.I)
    cumleler = [_olumsuz_temizle(c) for c in re.split(r"(?<=[.!?])\s+", metin.strip())]
    metin = " ".join(c for c in cumleler if c.strip(" ,.;:"))
    metin = re.sub(r"\s+([,;:])", r"\1", metin)
    metin = re.sub(r"([,;:])(?:\s*[,;:])+", r"\1", metin)
    metin = re.sub(r"[,;:]\s*\.", ".", metin)
    metin = re.sub(r"\s+([.!?])", r"\1", metin)
    metin = re.sub(r"\.\s*\.", ".", metin)
    metin = re.sub(r"(^|[.!?]\s+)[,;:]\s*", r"\1", metin)
    return re.sub(r"\s{2,}", " ", metin).strip(" ,")


# ---------------------------------------------------------------- çeviri
# opus-mt'nin bozduğu kelimeler -> anlamı koruyan, doğru çevrilen karşılıklar (pod'da ölçüldü:
# "zengin ama abartısız renkler" -> "rich but non-existent colors", "Abartısız bir ışık" ->
# "Literally a light"; "doğal" ile "rich but natural colors").
_CEVIRI_ONCESI = {
    "abartısız": "doğal",
    "abartısızca": "doğal biçimde",
}


def ceviri_oncesi_duzelt(metin):
    def degistir(m):
        k = m.group(0)
        yeni = _CEVIRI_ONCESI[kucuk(k)]
        return yeni[:1].upper() + yeni[1:] if k[:1].isupper() else yeni
    desen = r"(?<!\w)(" + "|".join(sorted(map(re.escape, _CEVIRI_ONCESI), key=len, reverse=True)) + r")(?!\w)"
    return re.sub(desen, degistir, metin, flags=re.I)


# opus-mt-tr-en altyazı verisiyle eğitilmiş: "süzülmek" fiilini bağlamdan bağımsız hep "float" diye
# çeviriyor (pod dışı ölçüm, 12 Ara): "kartal süzülüyor" -> "eagle floats", "ışık ağaçların arasından
# süzülüyor" -> "light is floating through the trees", "bal kaşıktan süzülüyor" -> "honey floats".
# Wan "float"u havada asılı/suda yüzen nesne olarak çiziyor. Doğru fiil kaynaktaki özneye göre seçilir.
_SUZUL = re.compile(r"(?<!\w)süzül\w*", re.I)
_SUZUL_SINIFLARI = (  # (kaynakta geçen özne, İngilizce fiil kökü); ilk eşleşen kazanır
    (re.compile(r"(?<!\w)(?:ışı\w*|ışık\w*|huzme\w*|güneş\w*|gün ışığı\w*|ay ışığı\w*)", re.I), "filter"),
    (re.compile(r"(?<!\w)(?:damla\w*|gözyaş\w*|yaş(?:lar)?ı?\b|bal\b|balı\b|su(?:yu|lar\w*)?\b|yağmur\w*|"
                r"ter\b|teri\b|kan\b|kanı\b|şarap\w*|yağ\b|yağı\b)", re.I), "trickle"),
    (re.compile(r"(?<!\w)(?:sis\w*|duman\w*|bulut\w*|buhar\w*|pus\w*|toz\w*|kar tane\w*)", re.I), "drift"),
)
_FLOAT = re.compile(r"\b(float)(s|ing|ed)?\b", re.I)
_FIIL_EKLERI = {"filter": ("filters", "filtering", "filtered"), "trickle": ("trickles", "trickling", "trickled"),
                "drift": ("drifts", "drifting", "drifted"), "glide": ("glides", "gliding", "glided")}
# "Kelebek çiçeğe konuyor" -> "The butterfly is placed on the flower" (konmak = to land)
_KONMAK = re.compile(r"(?<!\w)kon(?:uyor\w*|ar\b|du\w*|muş\w*|acak\w*|an\b|arken\b)", re.I)
_PLACED_ON = ((re.compile(r"\bis being placed on\b|\bis placed on\b", re.I), "lands on"),
              (re.compile(r"\bare being placed on\b|\bare placed on\b", re.I), "land on"))


def _suzul_fiili(kaynak):
    for desen, fiil in _SUZUL_SINIFLARI:
        if desen.search(kaynak):
            return fiil
    return "glide"  # kuş, planör, drone, kamera, dansçı, kayık, kuğu, yaprak...


def _cumle_bol(metin):
    return [c for c in re.split(r"(?<=[.!?;])\s+", metin.strip()) if c.strip()]


def _cumle_duzelt(kaynak, ceviri):
    if _SUZUL.search(kaynak):
        # Her "süzül-" geçişinin fiili kendi kaynak cümlesinin öznesinden; opus-mt iki cümleyi tek
        # cümlede birleştirse de "float" geçişleri kaynaktaki sırayla eşlenir.
        kokler = [_suzul_fiili(c) for c in _cumle_bol(kaynak) if _SUZUL.search(c)] or ["glide"]
        sira = iter(range(10 ** 6))

        def degistir(m):
            kok = kokler[min(next(sira), len(kokler) - 1)]
            ekler = dict(zip(("s", "ing", "ed"), _FIIL_EKLERI[kok]))
            yeni = ekler.get((m.group(2) or "").lower(), kok)
            return yeni[:1].upper() + yeni[1:] if m.group(1)[:1].isupper() else yeni
        ceviri = _FLOAT.sub(degistir, ceviri)
    # "Kamera yukarıdan aşağı(ya) süzülüyor/kayıyor" -> "... down the stairs": kaynakta merdiven yoksa uydurma
    if not re.search(r"(?<!\w)merdiven\w*|(?<!\w)basamak\w*", kaynak, re.I):
        ceviri = re.sub(r"\b(down|up) the stairs\b", lambda m: m.group(1) + "ward", ceviri, flags=re.I)
    if _KONMAK.search(kaynak):
        for desen, yeni in _PLACED_ON:
            ceviri = desen.sub(yeni, ceviri)
    return ceviri


def ceviri_sonrasi_duzelt(kaynak, ceviri):
    """opus-mt çıktısındaki bilinen bağlam hatalarını kaynak Türkçe cümleye bakarak düzeltir;
    altyazı kalıntısı nota işaretlerini (♪) siler. Cümle sayıları tutarsa cümle cümle eşler."""
    ceviri = re.sub(r"\s{2,}", " ", re.sub(r"[♪♫]", "", ceviri)).strip()
    kc, ec = _cumle_bol(kaynak), _cumle_bol(ceviri)
    if len(kc) == len(ec) and len(kc) > 1:
        return " ".join(_cumle_duzelt(k, e) for k, e in zip(kc, ec))
    return _cumle_duzelt(kaynak, ceviri)


def cevir(metin, cihaz="cpu"):
    """Türkçe -> İngilizce. Model yoksa sözlükle kaba çeviri. (çeviri, yöntem) döndürür."""
    metin = turkce_harf_onar(metin)  # ASCII Türkçe ("kosarken") -> Türkçe harfli; opus-mt Türkçe harf bekler
    if ingilizce_mi(metin):
        return metin, "yok (zaten İngilizce)"
    metin = ceviri_oncesi_duzelt(metin)
    global _ceviri
    try:
        if _ceviri is None:
            from transformers import MarianMTModel, MarianTokenizer

            rev = _CEVIRI_SAFETENSORS.get(CEVIRI_MODELI)
            ek = {"revision": rev, "use_safetensors": True} if rev else {}
            tok = MarianTokenizer.from_pretrained(CEVIRI_MODELI, **({"revision": rev} if rev else {}))
            model = MarianMTModel.from_pretrained(CEVIRI_MODELI, **ek).eval()
            _ceviri = (tok, model)
        tok, model = _ceviri
        import torch

        # Uzun metin tek seferde çevrilince 256 token'da kesiliyordu (sahne akışlı promptların
        # sonu kayboluyordu): cümle gruplarına bölüp ayrı ayrı çevir.
        parcalar = _ceviri_parcalari(metin, lambda t: len(tok(t)["input_ids"]))
        with torch.inference_mode():
            girdi = tok(parcalar, return_tensors="pt", padding=True, truncation=True, max_length=256)
            cikti = model.generate(**girdi, num_beams=4, max_new_tokens=256)
        return " ".join(ceviri_sonrasi_duzelt(p, tok.decode(c, skip_special_tokens=True).strip())
                        for p, c in zip(parcalar, cikti)), "opus-mt"
    except Exception as e:  # model indirilmemiş / torch yok: sözlüğe düş
        print(f"[i] Çeviri modeli kullanılamadı ({type(e).__name__}); sözlükle devam ediliyor.")
        return sozluk_cevir(metin), "sözlük"


def _ceviri_parcalari(metin, token_say, sinir=60):
    """Metni cümle sınırlarından, her parça `sinir` token'ı aşmayacak şekilde gruplar.
    opus-mt uzun, çok cümleli girdide cümleleri karıştırıyor ("The photo is real, but the natural
    storm, but ..."); kısa parçalar (çoğunlukla tek cümle) çok daha doğru çevriliyor."""
    cumleler = [c for c in re.split(r"(?<=[.!?;])\s+|\n+", metin.strip()) if c.strip()]
    parcalar, simdiki = [], ""
    for c in cumleler:
        aday = f"{simdiki} {c}".strip()
        if simdiki and token_say(aday) > sinir:
            parcalar.append(simdiki)
            simdiki = c
        else:
            simdiki = aday
    if simdiki:
        parcalar.append(simdiki)
    return parcalar or [metin]


def sozluk_cevir(metin):
    """Kaba kelime kelime çeviri (en uzun eşleşme önce). Tanınmayan kelimeler olduğu gibi kalır:
    Wan'ın metin kodlayıcısı (umT5) çok dilli olduğu için yine de anlam taşır."""
    sozluk = kutuphane()["gelistirici"]["sozluk"]
    # Türkçe-özel harf içeren anahtarların ASCII kopyalarını ekle (yazım toleransı)
    # Yalnızca sosyük'te karşılığı olmayan normalized varyantları ekle (çam/cam çakışmasını önler)
    sozluk_ekstra = {tr_normalize(k): v for k, v in sozluk.items()
                     if tr_normalize(k) != k and tr_normalize(k) not in sozluk}
    sozluk_tam = {**sozluk_ekstra, **sozluk}  # orijinal anahtarlar öncelikli

    desen = re.compile(r"(?<!\w)(" + "|".join(re.escape(k) for k in sorted(sozluk_tam, key=len, reverse=True)) + r")(?!\w)")

    def kelimeler(parca):  # tek geçişte değiştir: çevrilen İngilizce kelime yeniden çevrilmesin ("at")
        return desen.sub(lambda m: sozluk_tam[m.group(1)], " ".join(parca))

    t = kucuk(metin)
    # kamera istekleri kurallarla ayrıca yazılıyor: "havadan çekim", "yakın çekim" gibi ifadeleri özneden çıkar
    for istek in kutuphane()["gelistirici"]["kamera_istekleri"]:
        for a in istek["anahtar"]:
            if " " in a or a in ("drone", "havadan"):
                t = re.sub(rf"(?<!\w){re.escape(a.lstrip('='))}(\w*)(\s+çekim\w*)?", " ", t)
    t = re.sub(r"(?<!\w)çekim\w*", " ", t)
    w = t.replace(",", " , ").strip(" .,").split()
    # Türkçe sıfat-fiil kalıbı: "[yer] [yürüyen] [sıfat] [isim]" -> "a [sıfat] [isim] [walking] [yer]"
    sifatfiil = [i for i, k in enumerate(w[:-1]) if re.search(r"(y?[ae]n)$", k) and len(k) > 3]
    if sifatfiil:
        i = j = sifatfiil[-1]
        if i > 0 and f"{w[i - 1]} {w[i]}" in sozluk_tam:  # "dans eden", "dumanı tüten" gibi iki kelimelik
            j = i - 1
        fiil_kismi = kelimeler(w[j:i + 1])
        if fiil_kismi == " ".join(w[j:i + 1]):  # fiil çevrilemediyse yeniden sıralama atlanır
            sonuc = kelimeler(w)
        else:
            bas = kelimeler(w[i + 1:])
            sonuc = f"{'an' if bas[:1] in 'aeiou' else 'a'} {bas} {fiil_kismi} {kelimeler(w[:j])}"
    else:
        sonuc = kelimeler(w)
    sonuc = re.sub(r"(\s*,)+", ",", re.sub(r"\s{2,}", " ", sonuc)).strip(" ,")
    # çoğu kelime çevrilemediyse Türkçe/İngilizce karışık bozuk cümle yerine fikrin aslı kalır
    # (Wan'ın umT5 metin kodlayıcısı çok dillidir, düzgün Türkçe karışık cümleden iyidir)
    kalan = [k for k in re.findall(r"\w+", sonuc) if re.search(r"[çğıöşü]", k) or k in w and k not in sozluk.values()]
    if len(kalan) > 0.3 * max(1, len(re.findall(r"\w+", sonuc))):
        return re.sub(r"(\s*,)+", ",", " ".join(w)).strip(" ,") or metin.strip(" .")
    return sonuc


# ---------------------------------------------------------------- olumsuzluk kilidi (Anayasa md.2)
# Kullanıcının istemediği öğe pozitif prompta HİÇ girmemeli: önceden "yağmur olmasın" çeviride
# "rain olmasın" olarak pozitifte kalıyor, "insan veya hayvan olmasın" sahneyi insan türüne
# sokup insan hareketi/kadraj kalıbı ekliyordu. Olumsuz öbek fikirden ayıklanır, öğeleri negatife gider.
_TR_OLUMSUZ_FIIL = (r"olmasın|olmamalı\w*|bulunmasın|görünmesin|gözükmesin|yer almasın|istemiyorum|"
                    r"istemem|olmayacak|yoktur|yok(?!\s+(?:ol|ed|et)\w)")   # "yok olan/eden": sahnedeki olay, yasak değil
_TR_BAGLAC = r"(?:\s*,\s*|\s+(?:ve|veya|ya da|ile|yahut)\s+)"
_TR_OLUMSUZ_RE = re.compile(
    rf"(?P<oge>[^\s,.;:!?]+(?:\s+[^\s,.;:!?]+)?(?:{_TR_BAGLAC}[^\s,.;:!?]+(?:\s+[^\s,.;:!?]+)?)*)"
    rf"\s+(?:{_TR_OLUMSUZ_FIIL})(?!\w)", re.IGNORECASE)
_EN_OLUMSUZ_RE = re.compile(r"\b(?:no|without)\s+(?P<oge>[^,.;:!?]+?)(?=\s+(?:and|but|while|in|on|at)\b|[,.;:!?]|$)",
                            re.IGNORECASE)
# "-sız/-siz/-suz/-süz" yokluk eki: "yağmursuz gökyüzü" -> yasak "yağmur". Yalnız gözle görülen öğelerde: hırsız, Fransız,
# acımasız, hareketsiz gibi sözcükler yokluk değil kişi ya da nitelik bildirir, silinince sahnenin kahramanı kayboluyordu.
_SIZ_RE = re.compile(r"(?<!\w)(?P<kok>\w{3,}?)(?:sız|siz|suz|süz)(?!\w)", re.IGNORECASE)
_SIZ_OGELER = frozenset("""
    yağmur bulut sis kar duman toz rüzgar rüzgâr fırtına şimşek yıldız ağaç yaprak çiçek çimen bitki dalga kum buz köpük
    insan çocuk kadın erkek hayvan kuş araç araba bina tabela yazı logo reklam altyazı filigran müzik kalabalık
    şapka gözlük sakal bıyık maske kask eldiven ceket gömlek kravat ayakkabı çorap çanta kolye küpe şemsiye makyaj dövme
    mobilya perde pencere kapı gölge süt şeker
""".split())


def _ogeleri_bol(oge):
    """Olumsuz öbeği sağdan sola okur -> (önceki tümceye kalan kısım, yasak öğeler).
    Bağlaçla ("ve/veya/ya da/ile") bağlı öğeler ve bağlaçlı bir listenin virgüllü tek-sözcük öğeleri
    yasaklanır; düz virgül ("ormanda yürüyen adam, yağmur olmasın") önceki tümceyi yasaklamaz."""
    parca = re.split(rf"({_TR_BAGLAC})", oge)
    ogeler, ayiricilar = parca[0::2], parca[1::2]
    baglacli = any(a.strip(" ,") for a in ayiricilar)
    sec = [ogeler[-1].strip()]
    k = len(ogeler) - 1
    while k > 0:
        ayr, onceki = ayiricilar[k - 1], ogeler[k - 1].strip()
        if ayr.strip(" ,") or (baglacli and len(onceki.split()) == 1):
            sec.insert(0, onceki)
            k -= 1
        else:
            break
    kalan = "".join(p for p in parca[:2 * k]).rstrip() if k else ""
    return kalan, sec


def olumsuzlari_ayikla(fikir):
    """(olumsuzsuz fikir, yasak öğeler). Olumsuz öbek fikirden tümüyle çıkar."""
    yasak = []

    def tr(m):
        kalan, ogeler = _ogeleri_bol(m.group("oge"))
        yasak.extend(ogeler)
        return kalan

    temiz = _TR_OLUMSUZ_RE.sub(tr, fikir)

    def en(m):
        yasak.extend(x.strip() for x in re.split(r"\s*,\s*|\s+or\s+|\s+and\s+", m.group("oge")) if x.strip())
        return ""

    temiz = _EN_OLUMSUZ_RE.sub(en, temiz)

    def siz(m):
        kok = m.group("kok")
        if kucuk(kok) not in _SIZ_OGELER:
            return m.group(0)
        yasak.append(kok)
        return ""

    temiz = _SIZ_RE.sub(siz, temiz)
    temiz = re.sub(r"\s+([,.;:!?])", r"\1", re.sub(r"\s{2,}", " ", temiz))
    temiz = re.sub(r"([,;:])\s*(?=[,.;:!?]|$)", "", temiz).strip(" ,;:").lstrip(".!? ")
    gorulen = []
    for y in yasak:
        if y and kucuk(y) not in (kucuk(g) for g in gorulen):
            gorulen.append(y)
    return temiz or fikir, gorulen


# Sık yasaklanan öğeler: çeviri modeli yokken (CPU sözlük yolu) de negatif İngilizce kalsın
_INSAN_SOZCUK = {"kimse": "people", "insan": "people", "insanlar": "people", "kişi": "people",
                 "hayvan": "animals", "hayvanlar": "animals", "araç": "vehicles", "araba": "cars",
                 "bina": "buildings", "yazı": "text", "logo": "logos", "yağmur": "rain", "kar": "snow",
                 "müzik": "music", "kalabalık": "crowd"}


def yasaklari_cevir(yasak, cihaz="cpu"):
    """Yasak öğeleri İngilizce negatif listeye çevirir (Wan'ın negatif kodlayıcısı İngilizce iyi anlar)."""
    sonuc = []
    for y in yasak:
        y_k = kucuk(y)
        if y_k in _INSAN_SOZCUK:
            en = _INSAN_SOZCUK[y_k]
        elif ingilizce_mi(y) or not re.search(r"[çğıöşü]|[a-z]", y_k):
            en = y
        else:
            en = cevir(y, cihaz)[0]
        en = kucuk(en.strip(" .,"))
        en = re.sub(r"^(?:an?|the)\s+", "", en)
        if en and en not in sonuc:
            sonuc.append(en)
    return sonuc


# ---------------------------------------------------------------- kural tabanlı geliştirme
_TR_KISA_CAKISAN = {"at", "ok", "cam", "kat", "set", "ton", "fan"}


def tur_bul(tr_kucuk):
    # "haric": türü tetikleyen kelimeyi içeren ama o türe ait olmayan ifadeler
    # ("köpek balığı" evcil değil, "mavi saat" ürün değil). Eşleşirse o tür atlanır.
    turler = kutuphane()["gelistirici"]["turler"]
    tr_norm = tr_normalize(tr_kucuk)
    # İngilizce fikirde Türkçe kısa anahtarlar İngilizce sözcükle çakışır: "street at night" -> at (horse)
    # sahneyi hayvan türüne sokuyordu (PR #157'deki SFX hatasının tür karşılığı).
    ing = ingilizce_mi(tr_kucuk)

    def anahtarlar(t):
        return [a for a in t["anahtar"] if not (ing and a.lstrip("=") in _TR_KISA_CAKISAN)]

    for ad, t in turler.items():
        if anahtarlar(t) and herhangi(tr_kucuk, anahtarlar(t)) and not herhangi(tr_kucuk, t.get("haric", [])):
            return ad
    # Fuzzy fallback: normalize both input and keywords for typo tolerance
    for ad, t in turler.items():
        if not t["anahtar"] or any(eslesir(tr_norm, tr_normalize(a)) for a in t.get("haric", [])):
            continue
        if any(eslesir(tr_norm, tr_normalize(a)) for a in anahtarlar(t)):
            return ad
    return "genel"


LIPSYNC_ANAHTARLAR = [
    "kameraya konuş", "kameraya bak", "kameraya konuşan", "seslendirme",
    "lipsync", "lip sync", "dudak senkron", "konuşan kişi", "anlatıcı",
    "röportaj", "sunum yapan", "sunum yapıyor",
]

KACIN_ANAHTARLAR = [
    ("kalabalık", "crowds", "Show 1-2 foreground subjects; keep the crowd blurred in the background."),
    ("yazı", "in-scene text/logos", "Remove text from the prompt; add titles as a post-processing overlay."),
    ("metin", "in-scene text/logos", "Remove text from the prompt; add titles as a post-processing overlay."),
    ("çok hızlı hareket", "very fast motion", "Use 'steady rhythmic movement' at natural real-time speed instead."),
    ("el detayı", "hand close-up", "Keep hands in peripheral frame; show only simple gestures."),
    ("parmaklar", "finger detail", "Keep hands in peripheral frame; show only simple gestures."),
    ("hızlı pan", "fast camera pan", "Use a steady measured pan or a static establishing shot instead."),
]


# Ekran dışı anlatım ifadeleri: konuşanın yüzü görünmez, portre/dudak senkronu modu açılmaz.
# (Şimşek videosunda "Türkçe anlatıcı sesi" portre kalıbını açıp ekrana kadın yüzü getirmişti.)
EKRAN_DISI_SES = ["anlatıcı sesi", "anlatıcının sesi", "dış ses", "seslendirme", "sesli anlatım",
                  "voice-over", "voice over", "voiceover", "narrator voice", "off-screen", "ekran dışı"]
# "İnsan, hayvan, bina veya araç olmasın" / "kimse olmasın" / "no humans": insan istenmiyor
_INSAN_YASAK = re.compile(
    r"(?<!\w)(?:insan\w*|kişi\w*|kimse|people|humans?|persons?)"
    r"(?:\s*(?:,|ve|veya|ya da|ile|or|and)\s*\w+)*\s+"
    r"(?:olmasın|olmamalı\w*|bulunmasın|görünmesin|gözükmesin|yer almasın|yok|yoktur|istemiyorum)"
    r"|(?<!\w)(?:no|without)\s+(?:humans?|people|persons?|faces?)(?!\w)",
    re.IGNORECASE,
)


def _lipsync_mi(tr_kucuk):
    if _INSAN_YASAK.search(tr_kucuk):
        return False
    if any(a in tr_kucuk for a in LIPSYNC_ANAHTARLAR if a not in ("anlatıcı", "seslendirme")):
        return True
    # "anlatıcı" tek başına ekranda anlatan kişi olabilir; "anlatıcı sesi"/"dış ses" ise ekran dışıdır
    return "anlatıcı" in tr_kucuk and not any(e in tr_kucuk for e in EKRAN_DISI_SES)


def _risk_uyanisi(tr_kucuk):
    """Wan'ın zayıf kaldığı durumları algıla; (risk_etiketi, öneri) listesi döndür."""
    uyarilar = []
    goren_etiketler = set()
    for anahtar, etiket, oneri in KACIN_ANAHTARLAR:
        if etiket in goren_etiketler:
            continue
        # tek kelimeli anahtarlar için tam kelime eşleşmesi; çok kelimeli için alt dize
        if " " in anahtar:
            eslesti = anahtar in tr_kucuk
        else:
            eslesti = eslesir(" " + tr_kucuk + " ", "=" + anahtar)
        if eslesti:
            uyarilar.append((etiket, oneri))
            goren_etiketler.add(etiket)
    return uyarilar


def _fizik_zenginlestir(tr_kucuk, tur_adi, ozne_en):
    """ERR-FOX-02: Özne + zemin temas → ikincil fizik tanımcısı ekler (kar tozu, çamur sıçraması vb.).
    tr_kucuk: küçük harfli Türkçe fikir. tur_adi: 'hayvan'|'insan'|... ozne_en: çevrilmiş İngilizce özne.
    Döner: ek fizik cümlesi (str) ya da ''.
    """
    kurallar = kutuphane()["gelistirici"].get("fizik_zeminler", [])
    for kural in kurallar:
        if herhangi(tr_kucuk, kural["zemin_anahtar"]) and herhangi(tr_kucuk, kural["hareket_anahtar"]):
            return kural["fizik_ek"]
    return ""


# Araç/sürücü ölçek tutarlılığı: model araçları minyatür oyuncak araba boyutunda, insanları da
# araç tavanına oturmuş şekilde üretiyordu. Pozitif ipucu şart: hızlı modda (CFG 1.0) negatif yok sayılır.
ARAC_OLCEK = {
    "pozitif": "full-size realistic vehicle with accurate real-world scale, driver properly seated inside the enclosed cabin behind the windshield, realistic human-to-car size ratio",
    "negatif": "miniature toy car, RC car scale, tiny vehicle, giant people on small car, people sitting on car roof or hood, driver outside cabin, tilt-shift miniature effect, unreadable gibberish license plate",
}


def _arac_olcek(tur_adi, g):
    return (g.get("arac_olcek") or ARAC_OLCEK) if tur_adi == "arac" else {}


def _nesne_fizigi(tr_kucuk):
    """Faz C Görev 6a: araç/yapı/nesne fizik ipuçları (liste, 0-2 öğe).
    Tekerlekli araç + hareket bağlamı -> tekerlek dönüşü/çekiş; araç ya da nesne + durma bağlamı, ya da
    sahnede yapı -> zemine oturma + temas gölgesi. Bağlam yoksa (yalnız "araba") ek yok: yanlış ipucu
    (hareket eden araca "stationary") vermektense hiç vermemek güvenli.
    """
    k = kutuphane()["gelistirici"].get("nesne_fizigi")
    if not k:
        return []
    ekler = []
    tekerlekli = herhangi(tr_kucuk, k["tekerlekli"])
    if tekerlekli and herhangi(tr_kucuk, k["hareket"]):
        ekler.append(k["hareket_ek"])
    duran = (tekerlekli or herhangi(tr_kucuk, k["nesne"])) and herhangi(tr_kucuk, k["duran"])
    if duran or herhangi(tr_kucuk, k["yapi"]):
        ekler.append(k["duran_ek"])
    return ekler


def _duran_arac_uygula(t, tur_adi, tr_kucuk):
    """Araç türü şablonu hep "ilerliyor + tekerlekte hareket bulanıklığı + kamera yanında izliyor" diyordu;
    "park etmiş duruyor" isteğinde bu, 6a'nın "stationary" ekiyle çelişir ve aracı kaydırır. Araç duruyorsa
    (durma bağlamı var, hareket bağlamı yok) çekim/hareket/kamera duran araç önayarıyla değişir. t yerinde."""
    k = kutuphane()["gelistirici"].get("nesne_fizigi")
    if (k and tur_adi == "arac" and herhangi(tr_kucuk, k["duran"])
            and not herhangi(tr_kucuk, k["hareket"]) and "duran_arac" in k):
        t.update(k["duran_arac"])


# ERR-FOX-03: Türkçe hareket fiillerinin İngilizce çeviride yumuşamamasını engelle.
# Türkçe kökler çekimli ve çoğul biçimleriyle (koşuyorlar, zıplayarak...) tanınır. İngilizce değişim
# biçimi korur (walks->runs, walking->running, walked->ran): "The person walks" -> "The person runs",
# "The person running forward" gibi bozuk cümle olmaz.
# Kök + her çekim eki (koşarken, koşuyordu, koşup, atlarken, zıplıyorlardı ...; H1 denetimi 7 Ara).
# koşul/koşum, atlar (= horses)/atlas/atlı hariç.
_TR_KOS = re.compile(r"(?<!\w)koş(?!ul|um)\w*", re.I)
_TR_YAVAS_KOS = re.compile(r"(?<!\w)yavaş(?:ça)?\s+koş(?!ul|um)\w*", re.I)
_TR_YURU = re.compile(r"(?<!\w)yürü(?:yor(?:lar)?|yen(?:ler)?|dü|yerek|r(?:ler)?|mek|meye)(?!\w)", re.I)
# "atlar" bilerek yok: Türkçede çoğunlukla "at"ın çoğulu (atlar koşuyor = horses running)
_TR_ATL = re.compile(r"(?<!\w)atl(?:a(?!r(?!ken)|s)|ıy)\w*", re.I)
_TR_ZIPL = re.compile(r"(?<!\w)zıpl[aı]\w*", re.I)
_TR_DON = re.compile(r"(?<!\w)dön(?:üyor(?:lar)?|en(?:ler)?|dü(?:ler)?|erek)(?!\w)", re.I)
# "geri dönen asker", "eve dönüyor": dönmek burada geri gelmek, kendi ekseninde dönmek değil
_TR_DON_GERI = re.compile(r"(?<!\w)(?:geri|eve|evine|yuvaya|yuvasına|başa)\s+dön", re.I)
_TR_HIZLAN = re.compile(r"(?<!\w)hızlan(?:ıyor(?:lar)?|an(?:lar)?|dı(?:lar)?|arak)(?!\w)", re.I)

_EN_YURUME = {"walk": "run", "walks": "runs", "walking": "running", "walked": "ran",
              "stroll": "run", "strolls": "runs", "strolling": "running", "strolled": "ran",
              "amble": "run", "ambles": "runs", "ambling": "running", "ambled": "ran"}
_EN_ZIPLAMA_YUMUSAK = {"step": "jump", "steps": "jumps", "stepping": "jumping", "stepped": "jumped",
                       "hop": "jump", "hops": "jumps", "hopping": "jumping", "hopped": "jumped"}
_EN_ATLAMA = {"jump": "leap", "jumps": "leaps", "jumping": "leaping", "jumped": "leaped",
              "hop": "leap", "hops": "leaps", "hopping": "leaping", "hopped": "leaped"}
_EN_DONME = {"turn": "spin", "turns": "spins", "turning": "spinning", "turned": "spun"}


def _fiil_degistir(metin, harita):
    """İngilizce fiilleri biçimini koruyarak değiştirir; büyük harfle başlayan sözcük büyük kalır."""
    desen = re.compile(r"\b(" + "|".join(sorted(harita, key=len, reverse=True)) + r")\b", re.I)

    def degis(m):
        yeni = harita[m.group(1).lower()]
        return yeni[:1].upper() + yeni[1:] if m.group(1)[:1].isupper() else yeni
    return desen.sub(degis, metin)


def _hareket_fiili_koru(tr_kucuk: str, en_prompt: str) -> str:
    """ERR-FOX-03: Türkçe hareket fiillerinin İngilizce çeviride yumuşamamasını engelle.
    - koş- → run/running (walk/stroll yumuşaması düzeltilir); aynı cümlede yürü- da varsa (köpek koşuyor,
      adam yürüyor) yürüme dokunulmaz, yoksa yürüyen özne de koşturulur (uydurma)
    - yavaşça koş- → slow-motion running gait
    - atl- → leap/leaping (jump/hop)
    - zıpl- → yalnız yumuşama (step/hop) jump'a döner; doğru çeviri "jump" korunur (trambolin şablonu)
    - dön- → spin/spinning (geri/eve dönmek hariç)
    - hızlan- → accelerating into a sprint
    """
    if _TR_KOS.search(tr_kucuk) and not _TR_YURU.search(tr_kucuk):
        en_prompt = _fiil_degistir(en_prompt, _EN_YURUME)
    if _TR_YAVAS_KOS.search(tr_kucuk) and "slow-motion" not in en_prompt.lower():
        en_prompt, n = re.subn(r"\b(?:slowly\s+)?running\b", "moving in a slow-motion running gait",
                               en_prompt, count=1, flags=re.I)
        if not n:
            en_prompt = re.sub(r"\bruns\b", "moves in a slow-motion running gait", en_prompt, count=1, flags=re.I)
    if _TR_ATL.search(tr_kucuk):
        en_prompt = _fiil_degistir(en_prompt, _EN_ATLAMA)
    if _TR_ZIPL.search(tr_kucuk):
        en_prompt = _fiil_degistir(en_prompt, _EN_ZIPLAMA_YUMUSAK)
    if _TR_DON.search(tr_kucuk) and not _TR_DON_GERI.search(tr_kucuk):
        en_prompt = _fiil_degistir(en_prompt, _EN_DONME)
    if _TR_HIZLAN.search(tr_kucuk):
        en_prompt = re.sub(r"\b(speed(?:ing|s)?\s+up|picks?\s+up\s+speed|moving\s+faster)\b",
                           "accelerating into a sprint", en_prompt, flags=re.I)
    return en_prompt


# Gerçek zamanlı hız (FAZ E PR-B, Faz H Madde 2 ile daraltıldı): şablonlardaki "slowly/slow" (kamera ve
# doğa hareketi) Wan'da tüm sahneyi ağır çekime çekiyordu (test videolarında yürüme/koşma 0.5x hissi).
# Kullanıcı açıkça AĞIR ÇEKİM istemedikçe bu sözcükler "steady" olur ve pozitif 1x hız ipucu eklenir
# (hızlı modda CFG 1.0: negatif yok sayılır, pozitif şart). "yavaşla-" (hızını düşürmek) ağır çekim
# isteği değildir. FAZ H bulgusu (Mert): bare "yavaş" da (örn. "yavaş yürüyen adam") bu regex'e
# yakalanıp ağır çekim sayılıyordu — model "yavaş yürüyen"i 0.5x slow-motion'a çevirip adamı yerinde
# sektiriyordu. Artık yalnız AÇIKÇA ağır çekim/slow-motion isteyen kalıplar sayılır; bare "yavaş/sakin
# yürüyen" _SAKIN_YURUME_ISTEK'e düşer (aşağıda), gerçek zamanlı ama sakin yürüyüş ipucu alır.
HIZ_IPUCU = "Real-time 1x speed, brisk natural motion"
_CIFT_HAREKET = re.compile(r",\s*lively natural motion\b", re.I)  # ipucuyla aynı anlam; kelime bütçesi
_YAVAS_ISTEK = re.compile(
    r"(?<!\w)(?:yava[şs]\s*[çc]ekim\w*|a[ğg][ıi]r\s*[çc]ekim\w*|slow[- ]?mo(?:tion)?\b|slo[- ]?mo\b|0\.5x|"
    r"yava[şs](?:ça)?\s+ko[şs](?!ul|um)\w*)",  # "yavaşça koşan": koşuyu yavaşlatmak fiziksel değil, zaten
    re.IGNORECASE)  # ağır çekim demek (_TR_YAVAS_KOS ile aynı kalıp) — "yavaş yürüyen" bu kapıya girmez.
# "not slow motion" (HIZ_IPUCU_YAVAS_YURUYUS'un kendi olumsuzlaması) burada kazara temizlenmesin diye
# negatif lookbehind: bilerek eklenen olumsuzlama, şablondan kaçan istenmeyen "slow motion" değildir.
_SLOW_MOTION = re.compile(r"(?<!not\s)(?<!never\s)\b(?:in\s+)?(?:(?:a|smooth|slight)\s+)*slow[- ]?mo(?:tion)?(?:\s+feel)?\b", re.I)
_SLOWLY = re.compile(r"(?<!not\s)(?<!never\s)\bslowly\b", re.I)
_SLOW = re.compile(r"(?<!not\s)(?<!never\s)\bslow\b", re.I)
# Ağır çekim DEĞİL, yalnız sakin tempolu yürüyüş isteği ("yavaş yürüyen", "sakin yürüyor"). _YAVAS_ISTEK
# yukarıda daraltıldığı için "yavaş çekim/ağır çekim" ile çakışmaz (o zaten kendi dalında ele alınır).
_SAKIN_YURUME_ISTEK = re.compile(r"(?<!\w)(?:yava[şs]\w*|sakin\w*|a[ğg][ıi]r\s+a[ğg][ıi]r)", re.IGNORECASE)
HIZ_IPUCU_YAVAS_YURUYUS = ("real-time 1x camera speed, natural fluid relaxed strolling gait, "
                           "continuous forward stride, not slow motion")


HIZ_IPUCU_SAKIN = "Real-time 1x speed"   # manzara / duran özne: "brisk" çelişir (H2 review)


def _duran_sahne(tr_kucuk):
    """Araç ya da nesne durma bağlamında (park etmiş, duruyor) ve hareket bağlamı yok: hız ipucu çelişir."""
    k = kutuphane()["gelistirici"].get("nesne_fizigi")
    if not k:
        return False
    ozne = herhangi(tr_kucuk, k["tekerlekli"]) or herhangi(tr_kucuk, k["nesne"])
    return bool(ozne and herhangi(tr_kucuk, k["duran"]) and not herhangi(tr_kucuk, k["hareket"]))


# Lipsync moduna girmeyen konuşma sahnesi de ("yakın plan konuşan kadın") hız ipucu almaz (H2 review)
_KONUSAN = re.compile(r"(?<!\w)(?:konuş\w*|anlat(?:an|ıyor|ır)\w*|sunum\w*|röportaj\w*|talking|speaking|speaks)",
                      re.IGNORECASE)


def hiz_ipucu(tr_kucuk, tur_adi, hareket_metni="", lipsync=False, yavas=False):
    """Sahneye uygun 1x hız ipucu ya da None: ağır çekim istenmiş, lipsync portre ya da duran araç/nesne
    sahnesinde yok; manzara ve kıpırtısız duran/oturan özneyde yalnız "Real-time 1x speed". Sakin tempolu
    yürüyüş isteğinde ("yavaş yürüyen") AĞIR ÇEKİM değil, gerçek zamanlı sakin yürüyüş ipucu (Faz H M2)."""
    if yavas or lipsync or _duran_sahne(tr_kucuk) or _KONUSAN.search(tr_kucuk):
        return None
    if _YURUYUS.search(tr_kucuk) and not _DURAGAN.search(tr_kucuk) and _SAKIN_YURUME_ISTEK.search(tr_kucuk):
        return HIZ_IPUCU_YAVAS_YURUYUS
    if tur_adi == "manzara" or re.search(r"\bstill\b|motionless", hareket_metni or "", re.I):
        return HIZ_IPUCU_SAKIN
    return HIZ_IPUCU


def yavas_istendi(fikir: str) -> bool:
    """Kullanıcı açıkça yavaş hareket / ağır çekim istedi mi (Türkçe ya da İngilizce)."""
    return bool(_YAVAS_ISTEK.search(kucuk(fikir or "")))


def _buyuk_harf_koru(kaynak: str, yeni: str) -> str:
    return yeni[:1].upper() + yeni[1:] if kaynak[:1].isupper() else yeni


def gercek_zaman_hizi(metin: str, fikir: str, ipucu=True) -> str:
    """Kullanıcı yavaşlık istemediyse şablon/LLM kaynaklı ağır çekim sözcüklerini kaldırır ve 1x hız
    ipucunu (yoksa) ekler; ipucu metinse o ipucu eklenir. Kullanıcı istediyse metne dokunmaz."""
    if not metin or yavas_istendi(fikir):
        return metin
    metin = _SLOW_MOTION.sub(lambda m: _buyuk_harf_koru(m.group(0), "at natural real-time speed"), metin)
    metin = _SLOWLY.sub(lambda m: _buyuk_harf_koru(m.group(0), "steadily"), metin)
    metin = _SLOW.sub(lambda m: _buyuk_harf_koru(m.group(0), "steady"), metin)
    if ipucu and "real-time 1x" not in metin.lower():
        metin = f"{metin.rstrip(' .')}. {ipucu if isinstance(ipucu, str) else HIZ_IPUCU}."
    if HIZ_IPUCU in metin:
        metin = _CIFT_HAREKET.sub("", metin)
    return metin


# Kıyafet tutarlılığı (FAZ D Madde 5): insan sahnelerinde kareler arası ayakkabı/kıyafet rengi değişiyordu
# (sol-sağ ayakkabı farklı renk). Pozitif ipucu şart: hızlı modda (CFG 1.0) negatif yok sayılır.
# Kıyafet UYDURMAZ: yalnız tutarlılık ister. kutuphane.json'da "kiyafet_tutarliligi" varsa o geçer.
KIYAFET_TUTARLILIGI = {
    "pozitif": "consistent clothing and matching shoe colors throughout",
    "negatif": "mismatched shoes, changing clothing colors",
}
# Yakın/orta plan / lipsync (baş-omuz, bel ya da diz üstü kadraj; ayak görünmez): ayakkabı istemek modeli kadrajı genişletmeye iter, LatentSync'in
# yüz boyutu küçülür. Bu çekimlerde yalnız kıyafet rengi istenir.
KIYAFET_YAKIN = {
    "pozitif": "consistent clothing colors throughout",
    "negatif": "changing clothing colors",
}
_YAKIN_CEKIM = re.compile(r"close[- ]?up|portrait|head and shoulders|headshot|medium", re.IGNORECASE)


# Anatomi (Faz F Görev 2): insan sahnelerinde üç kol / fazla el görülüyordu. Pozitif ipucu her modda
# (Turbo CFG 1'de negatif yok sayılır), negatif Sinema'da. Yakın plan/lipsync'te bacak görünmez: "two legs"
# ipucu kadrajı genişletmesin diye kısa sürüm.
ANATOMI = {
    "pozitif": "strictly two arms and two legs, anatomically correct human body",
    "negatif": "extra arms, three arms, extra limbs, duplicate limbs, extra hands, mutated anatomy, fused limbs",
}
# Orta plan (bel/diz üstü): kollar kadrajda, üç kol en sık burada görülüyor; bacak istemek kadrajı genişletir.
ANATOMI_ORTA = {
    "pozitif": "strictly two arms, anatomically correct human body",
    "negatif": ANATOMI["negatif"],
}
ANATOMI_YAKIN = {
    "pozitif": "anatomically correct human body",
    "negatif": ANATOMI["negatif"],
}
_YAKIN_PLAN = re.compile(r"close[- ]?up|portrait|head and shoulders|headshot", re.IGNORECASE)

# Netlik/el anatomisi (Faz J Madde 4, Keko Shorts final izleme): modelde yumuşak/bulanık kareler ve
# bozuk parmak/el görülüyordu. Pozitif her modda etki eder (CFG 1'de negatif yok sayılır), negatif
# yalnız Sinema'da (CFG>1). El ipuçları yakın plan DIŞINDA eklenir (YURUYUS_POZITIF ile aynı mantık):
# yakın planda eller kadraj dışında kalabilir, "sharp hands" istemek kadrajı genişletip yüzü küçültür.
KESKINLIK_POZITIF = "crisp sharp focus, zero motion blur"
KESKINLIK_NEGATIF = "motion blur, soft focus, hazy, blurry"
# Faz K Madde 3 (Mert, Keko v2 viralite incelemesi sonrası): el/parmak hareketi sırasında (el
# sallama, selam verme vb.) sahnenin geri kalanı net kalırken eller motion-blur'a giriyordu —
# EL_POZITIF yalnız statik keskinlik diyordu, hızlı hareket sırasında netliği açıkça istemiyordu.
# Kısa tutuldu (bütçe sıfır toplamlı, Y2 #270): "even during fast movement" eski metne eklendi,
# ayrı cümle değil.
EL_POZITIF = "sharp well-defined hands and fingers even during fast movement, zero hand motion blur"
EL_NEGATIF = "blurry hands, morphing fingers, fused fingers, mutated hands"
# Faz J takip (KK, Keko Shorts ccccc.mp4 kare 370+ kanıtı): EL_POZITIF açık el/parmak pozları için
# yazılmıştı, kapalı yumruk pozuna özgü değil — aynı karede açık el (işaret parmağı) doğru render
# olurken kapalı yumruk boğum/parmak ayrımı olmayan düz "blob" oluyordu. Yalnız yumruk geçince eklenir.
# Mert #307 onay notu (14 Ara): "fist\w*" açık \w* "fistül/fistula" kelimesini de yakalıyordu;
# yalnız "fist(s)" kelimesini kelime sınırıyla eşleştirecek şekilde daraltıldı.
_YUMRUK_ISTEK = re.compile(r"(?<!\w)(?:yumru[kğ]\w*|fists?\b)", re.I)
YUMRUK_POZITIF = "clenched fist with visible knuckle creases and separated fingers"

# İnsansı doğal hareket (Faz F Görev 3): robotik/kukla gibi sert yürüyüş. Türün hareket cümlesi ve HIZ_IPUCU
# zaten "natural/fluid motion" diyor; kelime bütçesi için yalnız yeni bilgi (duruş, ağırlık aktarımı) eklenir.
DOGAL_HAREKET = {
    "pozitif": "lifelike posture and weight shift",
    "negatif": "robotic movement, stiff gait, unnatural puppet motion, jittery limbs",
}
# Yalnız yürüyüşte; koşu/dansa "walking" yazmak hareketi yürüyüşe çevirir (ERR-FOX-03), oturan/duran
# özneyi yürütür, yakın plan ve lipsync'te kadrajı genişletir. Faz H M2: "continuous forward stride"
# eklendi — model yerinde sekme/topallama kalıbına (yavaş yürüyüşü ağır çekimle karıştırınca görülen
# "ayakları öne gitmiyor" hissi) karşı güçlendirilmiş kalıp. "natural weight transfer"/"smooth" eklenmedi:
# DOGAL_HAREKET zaten "weight shift" diyor, kelime bütçesi ışık/hava cümlesini sondan kırptırıyordu
# (bkz. _butce_denetle, Y2 #270 regresyon testi) — yalnız yeni bilgi (ileri adım) eklenir.
YURUYUS_POZITIF = "realistic walking kinetics, natural arm swing, continuous forward stride"
_YURUYUS = re.compile(r"(?<!\w)(?:y[üu]r[üu]|walk|stroll)", re.IGNORECASE)
_DURAGAN = re.compile(r"(?<!\w)(?:otur|uzan|yat[ıi]yor|ayakta\s+duran|hareketsiz|sit|seated|lying|standing\s+still)",
                      re.IGNORECASE)
# Robot/kukla/mekanik dans istenirse "robotic movement" ve "puppet motion" istenen hareketi bastırır.
_ROBOTIK_ISTEK = re.compile(r"(?<!\w)(?:robot|android|kukla|puppet|marionet|mekanik|mechanical)", re.IGNORECASE)

# Köşe gölgesi (Faz F Görev 3, tüm sahneler): negatif yalnız CFG > 1'de; Turbo'da etki bu pozitiften.
KOSE_POZITIF = "clean frame corners"
# Korku/gerilim/noir: karanlık köşe ve vinyet istenen görünüm, köşe ipucu çelişir (config._KARANLIK_STIL ile aynı).
_KARANLIK_STIL = re.compile(
    r"(?<!\w)(?:korku|gerilim|kabus|karanl[ıi]k|korkun[çc]|deh[şs]et|[üu]rperti|vinyet|horror|eerie|creepy|"
    r"haunted|nightmare|thriller|noir|vignett?e|deep blacks|harsh shadows)", re.I)
# Kelime bütçesi aşılırsa sondan değil bu sırayla atılır: ışık/hava/anatomi en son kalır (Y2 review #270).
_ATILABILIR = ("son", "sfx", "doku", "lens")
KURAL_MAX_KELIME = 150  # Wan umT5 512 token; 150 kelime ≈ 200 token


# Pozlama kayması (Faz F P1, KK ölçümü): parlaklık tek çekim içinde monoton yükseliyor (sahne 1 ortalama
# 83.9 -> 142.5, kırık beyaz %0.4 -> %7.0; sahne 2 106.0 -> 144.4), klip sınırında sıfırlanıyor — sahneye
# özgü değil sistematik. WAN_NEGATIVE'in başındaki "Bright tones, overexposed" bunu engellemeliydi ama
# Turbo'da negatif hiç uygulanmıyor, bu yüzden olumlu karşılık şart.
POZLAMA_KARARLI = "steady exposure throughout"   # kısa tutuldu: bütçe sıfır toplamlı (Y2 review)
# Işığın bilerek değiştiği sahnede (şimşek, havai fişek, yanıp sönen ışık) kararlılık ifadesi çelişir.
_DEGISEN_ISIK = re.compile(
    r"(?<!\w)(?:[şs]im[şs]ek|y[ıi]ld[ıi]r[ıi]m|havai\s?fi[şs]ek|yan[ıi]p\s?s[öo]n|strobo|lightning|firework|"
    r"strobe|flicker|flash(?:ing)?|blinking|pulsing)", re.I)

# Mekan/tabela gerçekçiliği (Faz J Madde 6, Keko Shorts final izleme): tabela/yazı geçen sahnelerde
# model okunaksız/bozuk "AI harfleri" üretiyordu (dönerci tabelası örneği). Yalnız tetikleyici kelime
# geçince eklenir — her sahneye yazmak kelime bütçesini boşuna tüketir.
_TABELA_ISTEK = re.compile(
    r"(?<!\w)(?:tabela\w*|levha\w*|d[üu]kkan\w*|ma[ğg]aza\w*|d[üu]kk[aâ]n\w*|"
    r"sign\w*|storefront\w*|shopfront\w*|signage\w*)", re.I)
# "no gibberish text" yazılmaz: olumlu_yap() CFG 1'de "no X" kalıplarını siliyor (proje kuralı,
# bkz. olumlu_yap/_olumsuz_temizle) — saf olumlu ifade gerekir.
TABELA_POZITIF = "clean legible shop signage, crisp readable lettering, sharp well-formed text"

# Döner/kebap sahnesi (aynı bulgu): model döner eti kulesini soyut bir "sebze kulesi" şekline
# benzetiyordu. Yalnız bu tetikleyiciler geçince eklenir.
_DONER_ISTEK = re.compile(r"(?<!\w)(?:d[öo]ner\w*|kebap\w*|[şs]avurma\w*|gyro\w*)", re.I)
DONER_POZITIF = "authentic stacked vertical doner meat spit, realistic shop background, clean lighting"


def _netlik_ipucu(anatomi, tr=""):
    """Faz J Madde 4: netlik + (insanlıysa) el ipucu — "doku" etiketiyle, bütçe zorlarsa diğer
    doku öğeleriyle birlikte düşer (bütçe sıfır toplamlı, bkz. _ek_ipucu notu)."""
    parcalar = [KESKINLIK_POZITIF]
    if anatomi.get("eller"):
        parcalar.append(EL_POZITIF)
        if _YUMRUK_ISTEK.search(tr or ""):
            parcalar.append(YUMRUK_POZITIF)
    return ", ".join(parcalar)


def _mekan_ipucu(tr):
    """Tabela/yazı ve döner/kebap tetikleyicileri geçince gerçekçilik ipucu (Faz J Madde 6)."""
    parcalar = []
    if _TABELA_ISTEK.search(tr or ""):
        parcalar.append(TABELA_POZITIF)
    if _DONER_ISTEK.search(tr or ""):
        parcalar.append(DONER_POZITIF)
    return ", ".join(parcalar) or None


# Faz K Madde 2 (Mert, Keko v2 viralite incelemesi sonrası): kütüphanedeki "sabah/şafak" ışık tarifi
# "gentle warm haze" ifadesini içeriyor — bu kelime kare 0'dan itibaren ~0.8sn tül/toz/sis
# bulanıklığına dönüşüyordu. Yalnız ışık tarifi haze/mist içerdiğinde karşı-ipucu eklenir, her ışıkta
# değil (ör. "bulutlu gün"deki diffused light haze değildir, gereksiz yere eklenmez).
_ISIK_BULANIK = re.compile(r"\bhaze\b|\bmist\b", re.I)
LENS_NETLIK_POZITIF = ("crystal clear unobstructed camera lens from the very first frame, "
                       "zero foreground haze, zero floating dust/veil/fog blur, "
                       "instant razor-sharp focus on subject from frame 0")


def _isik_netlik_ipucu(isik_metni):
    """Işık tarifi haze/mist içeriyorsa kare-0 netlik karşı-ipucu döndürür, aksi halde None."""
    if isik_metni and _ISIK_BULANIK.search(isik_metni):
        return LENS_NETLIK_POZITIF
    return None


def _ek_ipucu(anatomi, fikir="", karanlik=False):
    """Anatomi + doğal hareket + köşe + pozlama ipuçları tek cümlede (kelime/cümle bütçesi).

    KESKINLIK_POZITIF/EL_POZITIF burada DEĞİL — bütçe sıfır toplamlı (Y2 #270), bu yüzden
    "doku" etiketiyle ayrı eklenir: _netlik_ipucu() çağıran yer, bütçe zorlarsa doğal olarak
    diğer doku öğeleriyle birlikte düşer (ışık/hava cümlesi sondan kırpılmaz)."""
    parcalar = [anatomi.get("pozitif")]
    if not (karanlik or _KARANLIK_STIL.search(fikir or "")):
        parcalar.append(KOSE_POZITIF)
    if not _DEGISEN_ISIK.search(fikir or ""):
        parcalar.append(POZLAMA_KARARLI)
    return ", ".join(x for x in parcalar if x) or None


def _oncelikli_derle(parcalar, kur, max_k):
    """parcalar: (anahtar, metin) listesi; kur(metinler) -> prompt. Bütçe aşılırsa _ATILABILIR sırasıyla atar."""
    for at in (None, *_ATILABILIR):
        if at:
            parcalar = [(k, m) for k, m in parcalar if k != at]
        prompt = kur([m for _, m in parcalar if m])
        if kelime_sayisi(prompt) <= max_k:
            break
    return prompt


def _anatomi(insanli, cekim="", lipsync=False, fikir=""):
    """İnsanlı sahnede anatomi + doğal hareket ipucu. fikir: kullanıcı isteği (Türkçe ya da İngilizce)."""
    if not insanli:
        return {}
    if lipsync or _YAKIN_PLAN.search(cekim or ""):
        a = ANATOMI_YAKIN
    elif _YAKIN_CEKIM.search(cekim or ""):
        a = ANATOMI_ORTA
    else:
        a = ANATOMI
    pozitif, negatif = [a["pozitif"]], [a["negatif"], EL_NEGATIF, KESKINLIK_NEGATIF]
    if not _ROBOTIK_ISTEK.search(fikir or ""):
        if not lipsync:  # lipsync baş-omuz: gövde hareketi istemek LatentSync yüz kadrajını oynatır
            pozitif.append(DOGAL_HAREKET["pozitif"])
        negatif.append(DOGAL_HAREKET["negatif"])
        if a is not ANATOMI_YAKIN and _YURUYUS.search(fikir or "") and not _DURAGAN.search(fikir or ""):
            pozitif.append(YURUYUS_POZITIF)
    return {"pozitif": ", ".join(pozitif), "negatif": ", ".join(negatif),
            "eller": a is not ANATOMI_YAKIN}  # yakın planda eller kadraj dışında kalabilir


def _kiyafet(g, insanli, cekim="", lipsync=False):
    """İnsanlı sahnede kıyafet tutarlılığı ipucu; yakın plan/lipsync'te ayakkabısız sürüm."""
    if not insanli:
        return {}
    if lipsync or _YAKIN_CEKIM.search(cekim or ""):
        return g.get("kiyafet_tutarliligi_yakin") or KIYAFET_YAKIN
    return g.get("kiyafet_tutarliligi") or KIYAFET_TUTARLILIGI


def kural_gelistir(fikir, dikey=False, cihaz="cpu"):
    """Fikri kurallara göre genişletir. Sözlük döndürür: prompt, negatif_turu, tur, ceviri, yontem, uyarilar."""
    g = kutuphane()["gelistirici"]
    # Olumsuzluk kilidi: istenmeyen öğeler tür/ışık/hava seçimine ve pozitif prompta girmez
    insan_yasak = bool(_INSAN_YASAK.search(kucuk(fikir)))  # ayıklamadan önce: "insan olmasın" portreyi kapatır
    fikir, yasak = olumsuzlari_ayikla(fikir)
    tr = " " + kucuk(fikir) + " "
    yavas = yavas_istendi(fikir)  # "ağır çekim olmasın" ayıklandıktan sonra: istek sayılmaz
    tur_adi = tur_bul(tr)
    t = dict(g["turler"][tur_adi])
    # aktivite: harekete özgü önayar. Tüm vücut hareketlerinde (dans, koşu) türün 85mm sığ
    # alan derinliği + yüze odak varsayılanı hareketli bedeni bulandırıyordu (A/B ab07);
    # aktivite çekim/kamera/lens de verebilir. Kullanıcının açık kamera isteği yine de ezer.
    for akt in g.get("aktivite", []):
        if tur_adi in akt.get("turler", ["insan"]) and herhangi(tr, akt["anahtar"]):
            for k in ("cekim", "kamera", "lens", "son"):
                if k in akt:
                    t[k] = akt[k]
            # Tür-özgü hareket anahtarı (ör. hareket_hayvan) varsa onu kullan, yoksa genel hareket
            hareket_key = f"hareket_{tur_adi}"
            if hareket_key in akt:
                t["hareket"] = akt[hareket_key]
            elif "hareket" in akt:
                t["hareket"] = akt["hareket"]
            break
    _duran_arac_uygula(t, tur_adi, tr)
    ezilen = set()
    for istek in g["kamera_istekleri"]:  # kullanıcının açıkça istediği kamera/çekim varsayılanı ezer (ilk eşleşen)
        if herhangi(tr, istek["anahtar"]):
            for k in ("cekim", "kamera", "hareket", "lens", "doku"):
                if k in istek and k not in ezilen:
                    t[k] = istek[k]
                    ezilen.add(k)

    ozne, yontem = cevir(fikir.strip(), cihaz)
    ozne = ozne.strip().rstrip(".")
    # çekim tipi zaten başta yazılıyor: çeviride tekrar eden "drone shot", "close-up" ifadelerini çıkar
    ozne = re.sub(r"\b(an? )?(aerial )?drone (shot|footage|view)( of)?\s*", "", ozne, flags=re.I)
    ozne = re.sub(r",?\s*\b(the |an )?aerial( pull| shot| view| footage| filming| shooting)?\b", "", ozne, flags=re.I)
    ozne = re.sub(r",?\s*\b(in )?(a )?close[- ]?up( shot)?\b", "", ozne, flags=re.I).strip(" ,") or fikir
    ilk = ozne.split(" ", 1)[0]
    if not (len(ilk) > 1 and ilk.isupper()):  # "A man" -> "a man"; "POV", "NYC" gibi kısaltmalar kalır
        ozne = kucuk(ozne[:1]) + ozne[1:]

    isik = next((i["metin"] for i in g["isik"] if herhangi(tr, i["anahtar"])), None)
    if isik is None:
        isik = g["ic_mekan"]["isik"] if herhangi(tr, g["ic_mekan"]["anahtar"]) else g["varsayilan_isik"]
    hava = [h["metin"] for h in g["hava"] if herhangi(tr, h["anahtar"])]

    lipsync_mod = _lipsync_mi(tr) and not dikey and not insan_yasak  # dikey mod lipsync'i ezer
    # Kadraj güvenliği: insan sahnelerinde baş kadrajda kalsın (A/B v3'te 5/40 videoda baş kesikti).
    # Pozitif ipucu şart: hızlı modda (CFG 1.0) negatif prompt yok sayılır.
    kadraj = g.get("kadraj_guvenligi", {}) if (tur_adi == "insan" or lipsync_mod) else {}
    kiyafet = _kiyafet(g, tur_adi == "insan" or lipsync_mod,
                       g["lipsync"]["cekim"] if lipsync_mod else t.get("cekim", ""), lipsync_mod)
    anatomi = _anatomi(tur_adi == "insan" or lipsync_mod,
                       g["lipsync"]["cekim"] if lipsync_mod else t.get("cekim", ""), lipsync_mod, tr)
    arac_olcek = _arac_olcek(tur_adi, g)
    if lipsync_mod:
        ls = g["lipsync"]
        parcalar = [
            f"{ls['cekim']}, {ozne}",
            ls["kamera"],
            kadraj.get("pozitif"),
            _ek_ipucu(anatomi, tr),
            kiyafet.get("pozitif"),
            ls["isik"],
            ("son", _mekan_ipucu(tr)),
            ("lens", ls["lens"]),
            ("lens", _isik_netlik_ipucu(ls["isik"])),
            ("doku", ls["doku"]),
            ("doku", _netlik_ipucu(anatomi, tr)),
        ]
        negatif = ls["negatif"]
    else:
        # ERR-FOX-03: hareket fiili koruma — 'koş-' çeviride 'walking'e dönüşmemeli
        hareket_en = _hareket_fiili_koru(tr, t["hareket"])
        # ERR-FOX-02: ikincil fizik zenginleştirmesi (kar tozu, çamur sıçraması vb.)
        fizik_ek = _fizik_zenginlestir(tr, tur_adi, ozne)
        nesne_ek = _nesne_fizigi(tr)
        parcalar = [
            f"{t['cekim']}, {ozne}",
            hareket_en,
            hiz_ipucu(tr, tur_adi, hareket_en, yavas=yavas),
            fizik_ek or None,
            *nesne_ek,
            t["kamera"],
            kadraj.get("pozitif"),
            _ek_ipucu(anatomi, tr),
            kiyafet.get("pozitif"),
            arac_olcek.get("pozitif"),
            *hava,
            isik,
            ("lens", t["lens"]),
            ("lens", _isik_netlik_ipucu(isik)),
            ("doku", t["doku"]),
            ("doku", _netlik_ipucu(anatomi, tr)),
            ("son", t.get("son", g["ortak_son"])),
            ("son", _mekan_ipucu(tr)),
        ]
        if dikey:
            parcalar.insert(4 + len(nesne_ek), g["dikey_kadraj"])  # kameranın önüne (eskisi gibi)
        negatif = "dikey" if dikey else t["negatif"]

    def kur(metinler):
        p = gercek_zaman_hizi(" ".join(cumle(m) for m in metinler), fikir, ipucu=False)
        return f"{g['dikey_on']} {p[:1].lower()}{p[1:]}" if dikey and not lipsync_mod else p

    prompt = _oncelikli_derle([x if isinstance(x, tuple) else (None, x) for x in parcalar], kur, KURAL_MAX_KELIME)
    uyarilar = _risk_uyanisi(tr)
    return {"prompt": olumlu_yap(prompt), "negatif_turu": negatif, "tur": tur_adi, "ceviri": ozne,
            "yontem": f"kural + çeviri: {yontem}", "lipsync": lipsync_mod, "uyarilar": uyarilar,
            "negatif_ek": ", ".join(x for x in [kadraj.get("negatif", ""), anatomi.get("negatif", ""),
                                                 kiyafet.get("negatif", ""),
                                                 arac_olcek.get("negatif", ""),
                                                 *yasaklari_cevir(yasak, cihaz)] if x),
            "yasak": yasak}


# ---------------------------------------------------------------- isteğe bağlı küçük LLM
SISTEM = """You write prompts for the Wan2.1 14B text-to-video model (4-step LoRA, guidance 1.0).
The user gives a short video idea, often in Turkish. Rewrite it as ONE English paragraph of 80-120 words.

Wan2.1 official prompt structure (follow in this order):
1. Shot type and angle (e.g. "Cinematic wide shot", "Medium close-up portrait")
2. Subject exactly as the user describes it (age, clothing, features ONLY if the user wrote them)
3. ONE clear action (at most "first X, then Y"; no two simultaneous actions)
4. ONE camera movement sentence (e.g. "The camera steadily pushes in at eye level")
5. Environment with specific props or landmarks
6. Light: direction, time of day, color temperature, contrast
7. Lens and depth of field (e.g. "85mm lens, shallow depth of field")
8. Texture and atmosphere (film grain, color grade, mood)

Rules:
- Keep the user's subject and action exactly; 1-2 subjects maximum
- Motion plays at natural real-time 1x speed; never write "slow motion" or "slowly" unless the user asks
- NEVER invent clothing, accessories, extra people or animals, actions or props the user did not
  mention; add only camera, light, lens, color and atmosphere beyond the user's words
- If the user says something must NOT appear, leave it out entirely (do not mention it at all)
- Use physical/sensory details instead of empty adjectives ("deep wrinkles and grey stubble" not "old-looking")
- Use only positive descriptions ("sharp focus", never "no blur"; guidance 1.0 ignores negative prompts)
- Never request text, logos, screens or legible writing in the scene
- No contradictory moods in the same shot
- Wan2.1 weak spots to avoid: crowds of more than 3 people, rapid camera pans, hand close-ups with complex finger movement
- For talking/speaking subjects: fix the camera, use 85mm at eye level, light the mouth area evenly

Output only the paragraph, nothing else."""


def ornekler(dikey, adet=3):
    """Kütüphaneden az sayıda örnek: Türkçe başlık -> İngilizce prompt (yeni kütüphane yazmadan)."""
    p = kutuphane()["promptlar"]
    secim = [s for s in p if s["dikey"] == dikey][:2] + [s for s in p if s["kategori"] == "karakter"][:1]
    return secim[:adet]


def llm_gelistir(fikir, dikey=False, cihaz="cpu", seed=0, ceviri=""):
    """Küçük yerel LLM ile yeniden yazım. Küçük model Türkçeyi iyi anlamadığı için çeviri de verilir.
    Bellek iş bitince boşaltılır."""
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(LLM_MODELI)
    dtype = torch.bfloat16 if cihaz == "cuda" else torch.float32
    model = AutoModelForCausalLM.from_pretrained(LLM_MODELI, dtype=dtype).to(cihaz).eval()
    try:
        mesajlar = [{"role": "system", "content": SISTEM}]
        for s in ornekler(dikey):
            mesajlar += [{"role": "user", "content": s["baslik"]}, {"role": "assistant", "content": s["prompt"]}]
        istek = fikir if not ceviri or ceviri == fikir else f"{ceviri}  (Turkish original: {fikir})"
        istek += " (vertical 9:16 video, start with 'Vertical video,')" if dikey else ""
        mesajlar.append({"role": "user", "content": istek})
        girdi = tok.apply_chat_template(mesajlar, add_generation_prompt=True, return_tensors="pt").to(cihaz)
        torch.manual_seed(seed)
        with torch.inference_mode():
            cikti = model.generate(girdi, attention_mask=torch.ones_like(girdi), max_new_tokens=220, do_sample=True, temperature=0.6, top_p=0.9,
                                   repetition_penalty=1.05, pad_token_id=tok.eos_token_id)
        return tok.decode(cikti[0][girdi.shape[1]:], skip_special_tokens=True).strip()
    finally:
        del model
        gc.collect()
        if cihaz == "cuda":
            torch.cuda.empty_cache()


# LLM'in kullanıcı yazmadan eklediği kıyafet/aksesuar/karakter (A/B v3: ab07 "white oversized t-shirt
# and wide-leg black jeans", ab08 çıplak gövde). Kaynakta (fikir + çevirisi) yoksa çıktı reddedilir.
_UYDURMA_SOZCUK = re.compile(
    r"(?<!\w)(t-shirts?|shirts?|shirtless|bare[- ]chested|topless|jeans|trousers|pants|shorts|dress(?:es)?|"
    r"skirts?|jackets?|coats?|hoodies?|sweaters?|suits?|uniforms?|bikinis?|swimsuits?|hats?|caps?|"
    r"scarf|scarves|glasses|sunglasses|sneakers|boots|heels|necklaces?|earrings?|bracelets?|"
    r"wristwatch|backpacks?|handbags?|umbrellas?|headphones|tattoos?|beard|mustache|"
    r"dogs?|cats?|horses?|birds?|crowds?|companions?|friends?|partners?|carafe|kettle|pouring|pours)(?!\w)",
    re.IGNORECASE)


def uydurmalar(kaynak, metin):
    """Çıktıda olup kaynakta (kullanıcı fikri + çevirisi) geçmeyen uydurma öğeler."""
    kaynak_k = kucuk(kaynak)
    bulunan = []
    for m in _UYDURMA_SOZCUK.finditer(metin):
        kok = kucuk(m.group(1)).rstrip("s")
        if kok[:4] not in kaynak_k and kucuk(m.group(1)) not in bulunan:
            bulunan.append(kucuk(m.group(1)))
    return bulunan


def gelistir(fikir, dikey=False, llm=False, cihaz="cpu", seed=0):
    """Ana giriş. llm=True ise önce LLM denenir; çıktı uygun değilse kural tabanlı sonuç kullanılır."""
    fikir = (fikir or "").strip()
    if not fikir:
        raise ValueError("Boş fikir geliştirilemez.")
    # ASCII Türkçe fikir: tür/kamera/fizik kuralları Türkçe harfli anahtarlarla eşleşsin diye önce onar
    fikir = turkce_harf_onar(fikir)
    sonuc = kural_gelistir(fikir, dikey, cihaz)
    if not llm:
        return sonuc
    try:
        metin = olumlu_yap(llm_gelistir(fikir, dikey, cihaz, seed, sonuc["ceviri"]).strip().strip('"'))
        # LLM de ağır çekim eklemesin (kullanıcı istemediyse); konuşan portrede hız ipucu yok
        hiz_fikri = olumsuzlari_ayikla(fikir)[0]
        ipucu = hiz_ipucu(" " + kucuk(hiz_fikri) + " ", sonuc.get("tur", ""), "", bool(sonuc.get("lipsync")),
                          yavas_istendi(hiz_fikri))
        metin = gercek_zaman_hizi(metin, hiz_fikri, ipucu=ipucu or False)
        if dikey and not metin.lower().startswith("vertical video"):
            metin = "Vertical video, " + metin[:1].lower() + metin[1:]
        poz = kutuphane()["gelistirici"].get("kadraj_guvenligi", {}).get("pozitif", "")
        if sonuc.get("negatif_ek") and poz and "headroom" not in metin.lower():  # LLM de kadrajı korusun
            metin = f"{metin.rstrip(' .')}. {poz}."
        n = kelime_sayisi(metin)
        uydurma = uydurmalar(f"{fikir} {sonuc['ceviri']}", metin)
        yasakli = [y for y in yasaklari_cevir(sonuc.get("yasak", []), cihaz) if re.search(rf"(?<!\w){re.escape(y)}", metin, re.I)]
        if uydurma or yasakli:  # Anayasa md.1-2: uydurma ya da yasaklı öğe -> kural tabanlı sonuç
            print(f"[i] LLM çıktısı reddedildi (uydurma: {uydurma}, yasaklı: {yasakli}); kural tabanlı sonuç kullanılıyor.")
        elif ingilizce_mi(metin) and 50 <= n <= 170:
            kiy = _kiyafet(kutuphane()["gelistirici"], sonuc.get("tur") == "insan" or sonuc.get("lipsync"),
                           metin.split(",")[0], bool(sonuc.get("lipsync")))
            if kiy.get("pozitif") and "consistent clothing" not in metin.lower():  # LLM de kıyafeti sabit tutsun
                metin = f"{metin.rstrip(' .')}. {kiy['pozitif'][:1].upper()}{kiy['pozitif'][1:]}."
            ana = _anatomi(sonuc.get("tur") == "insan" or sonuc.get("lipsync"), metin.split(",")[0],
                           bool(sonuc.get("lipsync")), hiz_fikri)
            if ana.get("pozitif") and "anatomically correct" not in metin.lower():  # LLM de üç kol üretmesin
                metin = f"{metin.rstrip(' .')}. {ana['pozitif'][:1].upper()}{ana['pozitif'][1:]}."
            sonuc.update(prompt=metin, yontem=f"LLM ({LLM_MODELI})")
        else:
            print(f"[i] LLM çıktısı uygun değil ({n} kelime); kural tabanlı sonuç kullanılıyor.")
    except Exception as e:
        print(f"[i] LLM kullanılamadı ({type(e).__name__}: {e}); kural tabanlı sonuç kullanılıyor.")
    return sonuc


def _genre_bul(tr_kucuk: str) -> str:
    """12 genre profilinden en iyi eşleşeni döndür; bulunamazsa 'genel'."""
    kut = kutuphane()
    profiller = kut.get("genre_profilleri", {})
    for ad, profil in profiller.items():
        if herhangi(tr_kucuk, profil.get("anahtar", [])):
            return ad
    return "genel"


def _butce_denetle(metin: str, min_k: int = 80, max_k: int = 120) -> str:
    """80-120 kelime T2V bütçe denetleyicisi — uzunsa soner, kısaysa zenginleştirir."""
    n = kelime_sayisi(metin)
    if n > max_k:
        # Cümle bazlı kısaltma: noktalama yoksa kelime bazlı kes
        cumleler = re.split(r"(?<=[.!?])\s+", metin.strip())
        if len(cumleler) > 1:
            while kelime_sayisi(" ".join(cumleler)) > max_k and len(cumleler) > 1:
                cumleler.pop()
            metin = " ".join(cumleler)
        else:
            # Noktalama yok — kelime bazlı kırp
            kelimeler = metin.split()
            metin = " ".join(kelimeler[:max_k])
    elif n < min_k:
        # Eksik kelime sayısı kadar zenginleştirme ekleri ekle
        ekler = [
            "Photorealistic rendering with natural motion and fluid movement throughout the scene.",
            "Cinematic color grading with rich tonal depth, vivid contrast, and carefully balanced exposure.",
            "Sharp focus throughout the entire frame, with stunning fine detail visible in every element.",
            "Authentic atmosphere with organic textures, believable surface materials, and natural imperfections.",
            "Professional cinematography with intentional composition, strong visual hierarchy, and balanced framing.",
            "Smooth temporal consistency with stable motion, no flicker, and seamless frame transitions.",
            "High dynamic range lighting that reveals both highlight detail and deep shadow texture.",
        ]
        i = 0
        while kelime_sayisi(metin) < min_k and i < len(ekler):
            metin = f"{metin.rstrip('.')}. {ekler[i]}"
            i += 1
    return metin.strip()


def v40_derle(fikir: str, mod: str = "t2v", dikey: bool = False,
              genre: str = "", cihaz: str = "cpu") -> dict:
    """V4.0 6 Katmanlı Evrensel Derleyici.

    mod: 't2v' (metin→video) veya 'i2v' (görüntü→video). genre: boş=otomatik algıla.
    Returns: prompt, negatif_turu, tur, genre, mod, kelime_sayisi, katmanlar, ...
    """
    fikir = (fikir or "").strip()
    if not fikir:
        raise ValueError("Boş fikir geliştirilemez.")

    kut = kutuphane()
    profiller = kut.get("genre_profilleri", {})

    temel = kural_gelistir(fikir, dikey, cihaz)
    tr = " " + kucuk(fikir) + " "

    genre_adi = genre if genre in profiller else _genre_bul(tr)
    profil = profiller.get(genre_adi, {})

    # K1: Özne/Kimlik
    ozne = temel["ceviri"]
    if mod == "i2v":
        # i2v: özne zaten görüntüde var — başlangıç tanımlamasını kısalt
        ozne = re.sub(r"^(A|An|The)\s+\w+\s+", "", ozne, count=1).strip() or temel["ceviri"]

    # K2: Sinematografi/Lens
    g = kut["gelistirici"]
    tur_adi = temel["tur"]
    t = dict(g["turler"].get(tur_adi, g["turler"].get("genel", {})))
    _duran_arac_uygula(t, tur_adi, tr)
    lens_k2 = profil.get("lens") or t.get("lens", "")
    cekim_k2 = profil.get("cekim") or t.get("cekim", "")

    # K3: Kamera Vektörü — i2v için ayrı anahtar
    kamera_k3 = profil.get("kamera_i2v" if mod == "i2v" else "kamera") or t.get("kamera", "")

    # K4: Işık/Atmosfer
    isik_k4 = next(
        (i["metin"] for i in g.get("isik", []) if herhangi(tr, i.get("anahtar", []))),
        None
    ) or profil.get("isik") or g.get("varsayilan_isik", "")
    hava_k4 = [h["metin"] for h in g.get("hava", []) if herhangi(tr, h.get("anahtar", []))]

    # K5: Fizik/Malzeme
    hareket_k5 = _hareket_fiili_koru(tr, t.get("hareket", ""))
    hiz_fikri = olumsuzlari_ayikla(fikir)[0]
    hiz_k5 = hiz_ipucu(tr, tur_adi, hareket_k5, bool(temel.get("lipsync")), yavas_istendi(hiz_fikri))
    fizik_k5 = _fizik_zenginlestir(tr, tur_adi, ozne)
    nesne_k5 = _nesne_fizigi(tr)
    doku_k5 = profil.get("doku") or t.get("doku", "")

    # K6: Ses Tasarımı/Negasyon
    sfx_ipucu = profil.get("sfx_ipucu", "")
    negatif_ek = temel.get("negatif_ek", "")
    negatif_turu = profil.get("negatif") or temel["negatif_turu"]

    kadraj = g.get("kadraj_guvenligi", {}) if tur_adi == "insan" else {}
    kiyafet = _kiyafet(g, tur_adi == "insan" or temel.get("lipsync"), cekim_k2, bool(temel.get("lipsync")))
    anatomi = _anatomi(tur_adi == "insan" or temel.get("lipsync"), cekim_k2, bool(temel.get("lipsync")), hiz_fikri)
    arac_olcek = _arac_olcek(tur_adi, g)

    parcalar = [
        f"{cekim_k2}, {ozne}",
        hareket_k5 or None,
        hiz_k5,
        fizik_k5 or None,
        *nesne_k5,
        kamera_k3 or None,
        kadraj.get("pozitif") or None,
        _ek_ipucu(anatomi, hiz_fikri, genre_adi == "korku"),
        kiyafet.get("pozitif") or None,
        arac_olcek.get("pozitif") or None,
        *hava_k4,
        isik_k4 or None,
        ("lens", lens_k2 or None),
        ("lens", _isik_netlik_ipucu(isik_k4)),
        ("doku", doku_k5 or None),
        ("doku", _netlik_ipucu(anatomi, tr)),
        ("sfx", sfx_ipucu or None),
        ("son", t.get("son") or g.get("ortak_son", "") or None),
        ("son", _mekan_ipucu(tr)),
    ]

    if dikey:
        parcalar.insert(4 + len(nesne_k5), g.get("dikey_kadraj", ""))  # kameranın önüne (eskisi gibi)

    def kur(metinler):
        p = gercek_zaman_hizi(" ".join(cumle(m) for m in metinler), hiz_fikri, ipucu=False)
        on = g.get("dikey_on", "")
        if dikey and not temel.get("lipsync") and on:
            p = f"{on} {p[:1].lower()}{p[1:]}"
        return olumlu_yap(p)

    # 120 hedef: önce lens/doku/sfx/son atılır. Yine aşarsa ışık/hava cümleleri sondan kırpılmasın diye
    # tavan KURAL_MAX_KELIME (insan sahnesinde anatomi + hareket ipuçları ~20 kelime ekliyor).
    prompt = _oncelikli_derle([x if isinstance(x, tuple) else (None, x) for x in parcalar], kur, 120)
    prompt = _butce_denetle(prompt, max_k=KURAL_MAX_KELIME)

    return {
        "prompt": prompt,
        "negatif_turu": negatif_turu,
        "negatif_ek": negatif_ek,
        "tur": tur_adi,
        "genre": genre_adi,
        "mod": mod,
        "kelime_sayisi": kelime_sayisi(prompt),
        "ceviri": temel["ceviri"],
        "yontem": f"v40-6katman + çeviri: {temel['yontem'].split(': ')[-1]}",
        "lipsync": temel.get("lipsync", False),
        "uyarilar": temel.get("uyarilar", []),
        "yasak": temel.get("yasak", []),
        "katmanlar": {
            "k1_ozne": ozne,
            "k2_sinematografi": f"{cekim_k2} / {lens_k2}",
            "k3_kamera": kamera_k3,
            "k4_isik": isik_k4,
            "k5_fizik": hareket_k5,
            "k6_sfx": sfx_ipucu,
        },
    }


def main():
    p = argparse.ArgumentParser(description="Kısa Türkçe fikri Wan için ayrıntılı İngilizce prompta çevirir")
    p.add_argument("fikir", help='Örn: "yağmurda yürüyen yaşlı adam"')
    p.add_argument("--dikey", action="store_true", help="9:16 Shorts için")
    p.add_argument("--llm", action="store_true", help=f"Küçük yerel LLM ile yeniden yaz ({LLM_MODELI}, ~3 GB)")
    p.add_argument("--cihaz", default="cpu", choices=["cpu", "cuda"], help="Varsayılan CPU (video VRAM'ine dokunmaz)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--json", action="store_true", help="Sonucu JSON olarak yaz")
    a = p.parse_args()
    s = gelistir(a.fikir, a.dikey, a.llm, a.cihaz, a.seed)
    if a.json:
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        lipsync_etiket = " · [lipsync modu]" if s.get("lipsync") else ""
        print(f"[i] Tür: {s['tur']} · negatif seti: {s['negatif_turu']} · yöntem: {s['yontem']} · "
              f"{kelime_sayisi(s['prompt'])} kelime{lipsync_etiket}\n")
        for risk, oneri in s.get("uyarilar", []):
            print(f"[!] Wan uyarısı — {risk}: {oneri}")
        if s.get("uyarilar"):
            print()
        print(s["prompt"])


if __name__ == "__main__":
    main()
