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

KUTUPHANE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "promptlar", "kutuphane.json")
CEVIRI_MODELI = os.environ.get("GELISTIR_CEVIRI", "Helsinki-NLP/opus-mt-tr-en")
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
    desen = rf"(?<!\w){a}(?!\w)" if tam else rf"(?<!\w){a}"
    return re.search(desen, metin) is not None


def herhangi(metin, anahtarlar):
    return any(eslesir(metin, a) for a in anahtarlar)


def kelime_sayisi(metin):
    return len(re.findall(r"[A-Za-z0-9'-]+", metin))


def ingilizce_mi(metin):
    """Türkçe harf yoksa ve ASCII ağırlıklıysa İngilizce say."""
    if re.search(r"[çğıöşüÇĞİÖŞÜ]", metin):
        return False
    harf = [c for c in metin if c.isalpha()]
    return bool(harf) and sum(c.isascii() for c in harf) / len(harf) > 0.97


def cumle(metin):
    metin = metin.strip().rstrip(".").strip()
    return metin[:1].upper() + metin[1:] + "." if metin else ""


def olumlu_yap(metin):
    """Olumsuz ifadeleri olumlu karşılıklarına çevirir ya da siler (CFG 1.0'da negatif çalışmaz)."""
    for olumsuz, olumlu in kutuphane()["gelistirici"]["olumlu"].items():
        metin = re.sub(rf"\b{re.escape(olumsuz)}\b", olumlu, metin, flags=re.I)
    # kalan "no X" / "without X" kalıplarını cümleden çıkar (virgüle ya da noktaya kadar)
    metin = re.sub(r"(,\s*)?\b(no|without|never|avoid|don't|do not)\b[^,.]*", "", metin, flags=re.I)
    metin = re.sub(r"\s+,", ",", metin)
    metin = re.sub(r",\s*,+", ",", metin)
    metin = re.sub(r",\s*\.", ".", metin)
    metin = re.sub(r"\.\s*\.", ".", metin)
    return re.sub(r"\s{2,}", " ", metin).strip(" ,")


# ---------------------------------------------------------------- çeviri
def cevir(metin, cihaz="cpu"):
    """Türkçe -> İngilizce. Model yoksa sözlükle kaba çeviri. (çeviri, yöntem) döndürür."""
    if ingilizce_mi(metin):
        return metin, "yok (zaten İngilizce)"
    global _ceviri
    try:
        if _ceviri is None:
            from transformers import MarianMTModel, MarianTokenizer

            tok = MarianTokenizer.from_pretrained(CEVIRI_MODELI)
            model = MarianMTModel.from_pretrained(CEVIRI_MODELI).eval()
            _ceviri = (tok, model)
        tok, model = _ceviri
        import torch

        with torch.inference_mode():
            girdi = tok([metin], return_tensors="pt", truncation=True, max_length=256)
            cikti = model.generate(**girdi, num_beams=4, max_new_tokens=200)
        return tok.decode(cikti[0], skip_special_tokens=True), "opus-mt"
    except Exception as e:  # model indirilmemiş / torch yok: sözlüğe düş
        print(f"[i] Çeviri modeli kullanılamadı ({type(e).__name__}); sözlükle devam ediliyor.")
        return sozluk_cevir(metin), "sözlük"


def sozluk_cevir(metin):
    """Kaba kelime kelime çeviri (en uzun eşleşme önce). Tanınmayan kelimeler olduğu gibi kalır:
    Wan'ın metin kodlayıcısı (umT5) çok dilli olduğu için yine de anlam taşır."""
    sozluk = kutuphane()["gelistirici"]["sozluk"]

    desen = re.compile(r"(?<!\w)(" + "|".join(re.escape(k) for k in sorted(sozluk, key=len, reverse=True)) + r")(?!\w)")

    def kelimeler(parca):  # tek geçişte değiştir: çevrilen İngilizce kelime yeniden çevrilmesin ("at")
        return desen.sub(lambda m: sozluk[m.group(1)], " ".join(parca))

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
        if i > 0 and f"{w[i - 1]} {w[i]}" in sozluk:  # "dans eden", "dumanı tüten" gibi iki kelimelik
            j = i - 1
        bas = kelimeler(w[i + 1:])
        sonuc = f"{'an' if bas[:1] in 'aeiou' else 'a'} {bas} {kelimeler(w[j:i + 1])} {kelimeler(w[:j])}"
    else:
        sonuc = kelimeler(w)
    sonuc = re.sub(r"(\s*,)+", ",", re.sub(r"\s{2,}", " ", sonuc)).strip(" ,")
    # çoğu kelime çevrilemediyse Türkçe/İngilizce karışık bozuk cümle yerine fikrin aslı kalır
    # (Wan'ın umT5 metin kodlayıcısı çok dillidir, düzgün Türkçe karışık cümleden iyidir)
    kalan = [k for k in re.findall(r"\w+", sonuc) if re.search(r"[çğıöşü]", k) or k in w and k not in sozluk.values()]
    if len(kalan) > 0.3 * max(1, len(re.findall(r"\w+", sonuc))):
        return re.sub(r"(\s*,)+", ",", " ".join(w)).strip(" ,") or metin.strip(" .")
    return sonuc


# ---------------------------------------------------------------- kural tabanlı geliştirme
def tur_bul(tr_kucuk):
    for ad, t in kutuphane()["gelistirici"]["turler"].items():
        if t["anahtar"] and herhangi(tr_kucuk, t["anahtar"]):
            return ad
    return "genel"


def kural_gelistir(fikir, dikey=False, cihaz="cpu"):
    """Fikri kurallara göre genişletir. Sözlük döndürür: prompt, negatif_turu, tur, ceviri, yontem."""
    g = kutuphane()["gelistirici"]
    tr = " " + kucuk(fikir) + " "
    tur_adi = tur_bul(tr)
    t = dict(g["turler"][tur_adi])
    ezilen = set()
    for istek in g["kamera_istekleri"]:  # kullanıcının açıkça istediği kamera/çekim varsayılanı ezer (ilk eşleşen)
        if herhangi(tr, istek["anahtar"]):
            for k in ("cekim", "kamera", "hareket"):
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

    parcalar = [
        f"{t['cekim']}, {ozne}",
        t["hareket"],
        t["kamera"],
        *hava,
        isik,
        t["lens"],
        t["doku"],
        g["ortak_son"],
    ]
    if dikey:
        parcalar.insert(3, g["dikey_kadraj"])
    prompt = " ".join(cumle(p) for p in parcalar if p)
    if dikey:
        prompt = f"{g['dikey_on']} {prompt[:1].lower()}{prompt[1:]}"
    negatif = "dikey" if dikey else t["negatif"]
    return {"prompt": olumlu_yap(prompt), "negatif_turu": negatif, "tur": tur_adi, "ceviri": ozne,
            "yontem": f"kural + çeviri: {yontem}"}


# ---------------------------------------------------------------- isteğe bağlı küçük LLM
SISTEM = """You write prompts for the Wan2.1 text-to-video model. The user gives a short video idea, often in Turkish.
Rewrite it as ONE English paragraph of 80-120 words in this order:
shot type and angle, the subject with concrete visual details, ONE clear action (at most "first X, then Y"),
ONE camera movement sentence, the environment, the light (direction, time of day, color), camera/lens language
(e.g. 35mm or 85mm lens, shallow depth of field, film grain), texture and atmosphere.
Rules: keep the user's subject and action exactly; 1-2 subjects; use physical details instead of empty adjectives;
use only positive descriptions (write "sharp focus", never "no blur"); never ask for text, logos or screens;
no contradictory moods. Output only the paragraph, nothing else."""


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


def gelistir(fikir, dikey=False, llm=False, cihaz="cpu", seed=0):
    """Ana giriş. llm=True ise önce LLM denenir; çıktı uygun değilse kural tabanlı sonuç kullanılır."""
    fikir = (fikir or "").strip()
    if not fikir:
        raise ValueError("Boş fikir geliştirilemez.")
    sonuc = kural_gelistir(fikir, dikey, cihaz)
    if not llm:
        return sonuc
    try:
        metin = olumlu_yap(llm_gelistir(fikir, dikey, cihaz, seed, sonuc["ceviri"]).strip().strip('"'))
        if dikey and not metin.lower().startswith("vertical video"):
            metin = "Vertical video, " + metin[:1].lower() + metin[1:]
        n = kelime_sayisi(metin)
        if ingilizce_mi(metin) and 50 <= n <= 170:
            sonuc.update(prompt=metin, yontem=f"LLM ({LLM_MODELI})")
        else:
            print(f"[i] LLM çıktısı uygun değil ({n} kelime); kural tabanlı sonuç kullanılıyor.")
    except Exception as e:
        print(f"[i] LLM kullanılamadı ({type(e).__name__}: {e}); kural tabanlı sonuç kullanılıyor.")
    return sonuc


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
        print(f"[i] Tür: {s['tur']} · negatif seti: {s['negatif_turu']} · yöntem: {s['yontem']} · "
              f"{kelime_sayisi(s['prompt'])} kelime\n")
        print(s["prompt"])


if __name__ == "__main__":
    main()
