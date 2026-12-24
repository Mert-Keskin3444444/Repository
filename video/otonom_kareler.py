"""Mert Engine — sahnelerin ilk karelerini TEK bir ana görselden türetir (FLUX.2 klein 4B, Apache 2.0).

Wan her sahneyi yalnız metinden üretince aynı tarif bile her seferinde başka yer, başka nesne ve başka ışık
veriyor. Burada önce kahramanı, ana nesneyi ve mekânı birlikte gösteren bir ana görsel çizilir; her sahnenin ilk
karesi bu görsele BAKILARAK yeni bir çekim olarak üretilir. otonom_render her sahneyi kendi karesinden başlatır.

Kendi Python ortamında çalışır (gorsel_kurulum.sh): Wan ortamının paket sürümlerine dokunmaz.
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import re
import time

MODEL = "black-forest-labs/FLUX.2-klein-4B"
MODEL_SURUM = "e7b7dc27f91deacad38e78976d1f2b499d76a294"
OLCER = "facebook/dinov2-base"
OLCER_SURUM = "f9e44c814b77203eaa57a6bdbbd535f21ede1415"
ADIM = 4                    # model 4 adıma damıtılmış
# DINOv2 benzerliği (ana görsel - sahne). Birbirini tutmayan eski test videosu 0,21-0,33. Doğru çizilmiş yüz yakını 0,48,
# arkasında dalga yükselen sahne 0,39-0,42 çıktı: sınır 0,55 iken bunlar elenip ana görselin duruşunu kopyalayan kare seçiliyordu.
# Üst sınır: ana görselin kopyası, yeni çekim sayılmaz. Aynı cepheden duruşu tekrarlayan kareler 0,94-0,99, duruşu
# gerçekten değişenler (ana görselde duran, sahnede koşan kurt dahil) en çok 0,92 çıktı (24 Aralık ölçümü).
KABUL = (0.35, 0.93)

# Burada el, kol gibi uzuv adı GEÇMESİN, olumsuz kalıpta bile: "nesne elinde" ve "no human hands" yazınca model baykuşa insan
# eli çizdi, uzuv adı geçmeyen bu olumlu tarifte iki kanat ve iki pençe çıktı (23 Aralık denemeleri).
ANATOMI = ("Anatomically correct body exactly as this species exists in nature, in its natural posture, with the correct number "
           "of limbs, each growing from the body.")
# Eylemin "ilk anı" istenince kahraman ana görseldeki dik duruşu kopyalıyor, poz veriyordu: kare eylemin ortasından.
DOGAL = ("The character is caught unposed in mid-action: body turned toward the action, weight shifting, gaze on what is happening "
         "in the scene.")
# Hayvan kahraman: "muscular body, chest covered in armor" yazan kartal insan gövdeli ve kollu çizildi, ANATOMI bunu önlemedi.
# Bu cümle promptun BAŞINDA olunca aynı tarifle, aynı tohumla gerçek kuş bedeni çıktı (24 Aralık denemesi).
GERCEK = ("A real living {ad} photographed in nature, a true {ad}: the body, proportions and posture of a living {ad}{durus}, covered in "
          "{ortu}.")
GIYSI = " Everything it wears is clearly visible, small and strapped over the {ortu}."
GIYINIK = re.compile(r"\b(?:wear\w*|armou?r\w*|scar[fv]\w*|cloak|cape|(?<!glossy )(?<!thick )(?<!winter )(?<!fur )coat|jacket|vest|collar|harness|saddle|necklace|pendant|anklet|"
                     r"hat|helmet|crown|goggles|bandana|ribbon|bag|satchel|strap\w*|belt|plates?)\b", re.I)
# Bu tarzlarda hayvan çizgi film kahramanıdır, giyinik ve insansı olabilir: gerçek beden istenmez.
CIZIM = re.compile(r"animat|anime|miniature|cartoon|claymation|pixar", re.I)
YAVRU = {"cub", "pup", "chick", "calf", "kit", "kid", "duckling", "owlet", "eaglet"}
HAYVANLAR = (
    ("feathers", "", "eagle hawk falcon owl raven crow parrot swan pigeon dove sparrow seagull gull crane heron stork penguin robin "
     "vulture magpie rooster hen duck goose peacock hummingbird"),
    ("fur", ", standing on all fours", "wolf fox dog puppy cat kitten lion lioness tiger tigress bear horse stallion mare foal deer stag "
     "doe fawn rabbit hare mouse rat squirrel hedgehog leopard panther cheetah lynx badger otter raccoon goat sheep ram lamb cow bull "
     "bison camel donkey hyena jackal coyote husky moose elk"),
)

KIMLIK = ("Candid frame from the middle of a take of the same film, from a clearly different camera position and angle than the "
          f"reference image. {DOGAL} Exactly the same character: same face, age, body, clothes, hair, fur or feathers. {ANATOMI} Same "
          "objects, location, weather, time of day, light direction and color palette. Every object exists only once in the image.")

# Dizinin yeni bölümü: yalnız kahraman taşınır, mekân ve ışık yeni metinden gelir (KIMLIK eski mekânı da taşırdı).
DIZI_KIMLIK = ("New episode of the same film series, set in a completely new location. Exactly the same character as in the reference "
               "image: same face, age, body proportions, clothes, hair, fur or feathers, with the same colors and materials. Only the "
               "character comes from the reference image; the location, objects, weather, light and background are new, as described here.")

# Aynı filmde başka yerde geçen sahne. KIMLIK burada işe yaramıyor: "fenerin lamba odasında" diyen sahne, dünya tarifi ve
# "same location" yüzünden hep rıhtımda çizildi; yer açıkça yazılıp dünya tarifi çıkarılınca oda çizildi (23 Aralık denemesi).
YER_KIMLIK = ("Next shot of the same film, now in a completely different place. Exactly the same character as in the reference image: "
              "same face, age, body, clothes, hair, fur or feathers, with the same colors and materials. Only the character, the color "
              "palette and the time of day come from the reference image; the place and everything in the background are new, as described "
              f"here. {DOGAL} {ANATOMI} Every object exists only once in the image.")
# Başka yerde geçen sahnenin düzeni: "kahraman. yer cümlesi. sahne. stil." Dünya tarifi yazılmaz, yer cümlesi bunlardan biriyle başlar.
BASKA_YER = re.compile(r"(Inside|Elsewhere)\b")

# Sahnelerdeki ikinci kişi: worker geçtiği her sahnede dünya ya da yer cümlesinden sonra birebir aynı "Second character: ..."
# cümlesini yazar. Tek bir portresi çizilip ikinci referans olarak verilir; yoksa her sahnede başka biri çıkıyor ve kahramanın
# zırhını giyiyordu (24 Aralık kartal videosu).
IKINCI = re.compile(r"\bSecond character:\s*(.+?[.!?])(?=\s|$)\s*")
IKINCI_KIMLIK = ("The second reference image shows another character: {tarif} Same face, hair, age, body and clothes as in that image, "
                 "wearing nothing of the main character; its plain wall is not in this shot.")

# Çekim ölçeği. Yalnız "waist-up shot" ya da "over-the-shoulder shot" yazınca model ana görselin tam boy kadrajını kopyalıyor;
# neyin kadraj dışında kaldığı promptun başında söylenince gerçekten yaklaşıyor. Ölçek yazılmamışsa hiçbir şey eklenmez.
YUZ = {"face", "eye", "eyes", "gaze", "expression", "head", "beak", "muzzle", "snout"}
KISI = {"man", "woman", "boy", "girl", "child", "character", "hero"}
KADRAJLAR = (
    (r"\bover[- ]the[- ]shoulder\b", "The only character in the frame is seen from behind at a three-quarter angle."),
    (r"\b(?:insert|macro)\b[^.,;]*\bshot\b",
     "Detail close-up from very near: the point where the action happens fills the frame."),
    (r"\bmedium close-?up\b|\bwaist[- ]up\b|\bmedium(?![- ](?:wide|long|full))\b[^.,;]*\bshot\b|\bprofile shot\b"
     # "The camera pushes in slowly on her face": kare hareketin başıdır, yaklaşacak pay kalır
     r"|\b(?:push|mov|zoom|doll|track|creep)\w*\b[^.,;]{0,20}\b(?:in|into|closer|towards?)\b[^.,;]{0,20}\b(?:face|eyes?|gaze|expression)\b",
     "Medium close-up, the head, shoulders and chest fill the frame and everything below the chest is outside the frame."),
    (r"\bclose-?ups?\b|\b(?:tight|close) shot\b", "Close-up, the head and shoulders fill the frame and everything below the chest is "
     "outside the frame."),
    (r"\b(?:wide|establishing|full[- ](?:body|length))(?![- ](?:angle|aperture|lens|open|eyed))\b(?:[\s-]+\w+){0,2}[\s-]+shot\b|\blong shot\b"
     r"|\b(?:starts?|starting|opens?|opening|begins?|beginning)\s+(?:on\s+a\s+|with\s+a\s+)?wide\b", ""),
)

# İki kişilik omuz üstü çekim. Tek kişilik sahnede bu tarif kadraja omzundan bakılan ikinci bir kahraman koyuyordu; orada
# KADRAJLAR'daki arkadan çapraz açı kullanılır, dört denemenin dördünde tek kahraman çıktı (24 Aralık, Selin videosu).
OMUZ_IKILI = ("Over-the-shoulder shot, camera close behind the character: the back of the head and one shoulder fill the near side of the "
              "frame, everything below the chest is outside the frame.")
# Bel altı kadraj dışındayken bunları anlatan ortak cümle modeli yine tam boya itiyor.
ALT_KISIM = re.compile(r"\b(?:ground|floor|pavement|feet|foot|legs?|boots?|shoes?|sandals|trousers|pants)\b", re.I)
YUZ_TARIFI = re.compile(r"\b(?:eyes?|eyed|face|hair|beard|wears?|wearing|dressed)\b", re.I)

# Modelin metin sınırı 512 token; bu metinlerde bir token en az 4,5 harf ölçüldü.
PROMPT_HARF = 2300


def _cumleler(metin: str) -> list[str]:
    return [c for c in re.split(r"(?<=[.!?])\s+", metin.strip()) if c]


def ortak_ayir(sahneler: list[str]) -> tuple[str, list[str], str]:
    """(ortak baş, sahneye özel kısımlar, ortak son). Worker her sahnenin başına kahramanı ve dünyayı, sonuna görsel
    stili birebir aynı cümlelerle koyar; ayrım bu yüzden metinden güvenle çıkar."""
    c = [_cumleler(s) for s in sahneler]
    if len(c) < 2:
        return "", list(sahneler), ""
    en_az = min(map(len, c)) - 1        # her sahnede en az bir özel cümle kalsın
    bas = 0
    while bas < en_az and len({x[bas] for x in c}) == 1:
        bas += 1
    son = 0
    while son < en_az - bas and len({x[-1 - son] for x in c}) == 1:
        son += 1
    return " ".join(c[0][:bas]), [" ".join(x[bas:len(x) - son]) for x in c], " ".join(c[0][len(c[0]) - son:])


def ikinci_ayir(sahneler: list[str]) -> tuple[list[str], list[str]]:
    """(ikinci kişinin cümlesi çıkarılmış sahneler, her sahnedeki ikinci kişinin tarifi ya da "")."""
    kisiler = [m[1] if (m := IKINCI.search(s)) else "" for s in sahneler]
    return [IKINCI.sub("", s).strip() for s in sahneler], kisiler


def yerlere_ayir(sahneler: list[str]) -> tuple[str, str, list[str], str, list[str]]:
    """(kahraman, ortak baş, özel kısımlar, ortak son, yerler). Yer: ana mekânda "", başka yerde sahnenin yer cümlesi.
    Ortak baş yalnız ana mekândaki sahnelerden çıkar; başka yerdeki sahne dünya tarifini taşımaz. İkinci kişinin tarifi
    hiçbir kısımda yer almaz: her sahnede geçerse ortak başa, oradan da ana görsele sızardı."""
    sahneler = ikinci_ayir(sahneler)[0]
    kahraman, ozel, son = ortak_ayir(sahneler)
    yerler = [_cumleler(o)[0] if kahraman and BASKA_YER.match(o) else "" for o in ozel]
    ana = [i for i, y in enumerate(yerler) if not y]
    ek, kisa, _ = ortak_ayir([ozel[i] for i in ana])
    # Dünya tarifi bütün sahnelerde varsa ek boş çıkar: "Inside" ile başlayan sahne metni yer cümlesi değil, eylemdir.
    # Ana mekânda en az iki sahne yoksa dünya tarifi eylemden ayrılamaz. İkisinde de ayrım yapılmaz.
    if len(ana) == len(ozel) or not ek:
        return kahraman, kahraman, ozel, son, [""] * len(ozel)
    for i, o in zip(ana, kisa):
        ozel[i] = o
    return kahraman, f"{kahraman} {ek}", ozel, son, yerler


def _ad(kahraman: str) -> str:
    """Kahramanın türü ya da adı: tarifin ilk cümlesinde "with", "in" gibi eklerden önceki son sözcük."""
    ilk = (_cumleler(kahraman) or [""])[0]
    return (re.findall(r"\w+", re.split(r",|\b(?:with|in|of|wearing|who|named|called|standing)\b", ilk)[0].lower()) or [""])[-1]


def gercek_beden(kahraman: str, son: str = "") -> str:
    """Kahraman gerçek bir hayvansa ve görsel stil (son) gerçekçiyse kendi türünün bedenini isteyen cümle, değilse ""."""
    if CIZIM.search(son) or re.search(r"\b(?:humanoid|anthropomorphic|robot\w*|mechanical|clockwork|toy|statue|half[- ]human)\b",
                                      kahraman, re.I):
        return ""
    tur = ad = _ad(kahraman)
    if ad in YAVRU and (m := re.search(rf"(\w+)\s+{ad}\b", kahraman, re.I)):       # "tiger cub"
        tur = m[1].lower()
        ad = f"{tur} {ad}"
    for ortu, durus, adlar in HAYVANLAR:
        if tur in adlar.split():
            return (GERCEK + (GIYSI if GIYINIK.search(_cumleler(kahraman)[0]) else "")).format(ad=ad, durus=durus, ortu=ortu)
    return ""


def ikinci_prompt(tarif: str, son: str) -> str:
    return f"Full-body portrait of {tarif} Standing alone in front of a plain gray wall, the whole body visible. {son}".strip()


def ana_prompt(bas: str, ozel: list[str], son: str) -> str:
    if not bas:
        return " ".join(x for x in (ozel[0], son) if x)
    beden = gercek_beden(bas, son)
    return (f"{beden + ' ' if beden else ''}{bas} Wide master shot of this single scene: the whole body of the "
            f"character is visible, the key object is clearly visible exactly once, and the location is recognizable behind it. {ANATOMI} {son}").strip()


def _esya_cekimi(ozel: str, kahraman: str) -> re.Match | None:
    """ "Close-up of X" çekimi, X yüz ya da kahramanın kendisi değilse: lamba istenirken kahramanın yüzü çizilmesin."""
    m = re.search(r"\bclose-?ups?(?: shot)? (?:of|on)\s+([^.,;]*)", ozel, re.I)
    if not m:
        return None
    x = re.split(r"\b(?:as|while|in|on|at|by|near|beside|behind|before|under|over|from|with|and)\b", m[1].lower())[0]
    # Kahramanın adı ve tarifin ilk cümlesindeki büyük harfli özel adlar
    ilk = (_cumleler(kahraman) or [""])[0]
    kisi = KISI | {_ad(kahraman)} | {w.lower() for w in re.findall(r"(?<=\s)[A-Z]\w+", ilk)}
    sozcukler = re.findall(r"\w+(?:['’]s?)?", x)       # "man's lamp" lambadır, "man's face" yüzdür
    return None if YUZ & set(sozcukler) or kisi & set(sozcukler) or sozcukler[-1:] in (["him"], ["her"]) else m


def kadraj(ozel: str, kahraman: str = "") -> str:
    """Sahne metni yakın bir ölçek istiyorsa kadrajı açıkça anlatan cümle, yoksa "". Kare sahnenin başıdır: metinde önce
    geçen ölçek sayılır, "geniş başlar, yüzünde biter" diyen sahne geniş çizilir."""
    bulunan = [(m.start(), no) for no, (kalip, _) in enumerate(KADRAJLAR) if (m := re.search(kalip, ozel, re.I))]
    if m := _esya_cekimi(ozel, kahraman):
        bulunan.append((m.start(), 1))
    return KADRAJLAR[min(bulunan)[1]][1] if bulunan else ""


def tek_olcek(ozel: str, kahraman: str = "") -> str:
    """Kare tek çekim ölçeği taşır. "Kartal atılır ... Close-up of the eye ... Over-the-shoulder tracking shot" yazan sahnede
    model ölçekleri birden çizip kadraja ikinci bir kartal koydu. Ölçekler çelişiyorsa eylemden sonra gelen kamera cümleleri
    düşer: kare eylemle başlar."""
    cumleler = _cumleler(ozel)
    kamera = {}
    for i, c in enumerate(cumleler):
        yerler = [m.start() for kalip, _ in KADRAJLAR if (m := re.search(kalip, c, re.I))]
        if yerler and len(c[:min(yerler)].split()) <= 3:
            kamera[i] = kadraj(c, kahraman)
    if len(set(kamera.values())) < 2:
        return ozel
    return " ".join(c for i, c in enumerate(cumleler) if i == 0 or i not in kamera)


def sahne_promptu(bas: str, ozel: str, son: str, kimlik: str = KIMLIK, ikinci: str = "") -> str:
    """Sınırı aşan metinde kahraman ayrıntıları sondan değil baştan düşer: onları referans görsel zaten gösteriyor.
    Model sonu kestiği için aksi hâlde stil ve ışık kaybolurdu."""
    ozel = tek_olcek(ozel, bas)
    olcek = kadraj(ozel, bas)
    if olcek == KADRAJLAR[0][1]:
        if ikinci:
            olcek = OMUZ_IKILI
        else:
            ozel = re.sub(r"\b(an? )?over[- ]the[- ]shoulder\b", lambda m: "a rear three-quarter" if m[1] else "rear three-quarter",
                          ozel, flags=re.I)
    ortak = _cumleler(bas)
    if "outside the frame" in olcek:
        ortak = ortak[:1] + [c for c in ortak[1:] if len(ortak) < 4 or not ALT_KISIM.search(c)]
    kisi = IKINCI_KIMLIK.format(tarif=ikinci) if ikinci else ""
    while True:
        metin = " ".join(x for x in (olcek, gercek_beden(bas, son), kimlik, kisi, ozel, *ortak, son) if x)
        if len(metin) <= PROMPT_HARF or not ortak:
            return metin
        if len(ortak) > 2:
            # Göz, saç ve giysiyi söyleyen cümle en son düşer: o düşünce mavi gözler, sahnedeki altın ışıkla altın rengi oldu
            ortak.pop(next((i for i, c in enumerate(ortak[1:-1], 1) if not YUZ_TARIFI.search(c)), 1))
        elif (kisa := re.split(r",\s", ortak[0])[0].rstrip(".") + ".") != ortak[0]:
            ortak[0] = kisa     # dünya tarifi kalır: o düşünce sahnelerin ışığı ve renkleri ana görselden ayrıldı
        else:
            return metin


def kabul(puan: float) -> bool:
    return KABUL[0] <= puan < KABUL[1]


def en_iyi(puanlar: list[float]) -> int:
    """Hiçbir aday kabul sınırına girmediyse: kopya olmayanların en benzeri, hepsi kopyaysa ana görselden en farklısı."""
    kopya_degil = [i for i, p in enumerate(puanlar) if p < KABUL[1]]
    return max(kopya_degil, key=lambda i: puanlar[i]) if kopya_degil else min(range(len(puanlar)), key=lambda i: puanlar[i])


def promptlari_kodla(promptlar: list[str], cihaz: str) -> list:
    """Metin kodlayıcı yalnız kodlama sırasında bellekte durur."""
    import torch
    from diffusers import Flux2KleinPipeline

    p = Flux2KleinPipeline.from_pretrained(MODEL, revision=MODEL_SURUM, transformer=None, vae=None, torch_dtype=torch.bfloat16)
    p.text_encoder.to(cihaz)
    with torch.inference_mode():
        return [p.encode_prompt(prompt=x, device=cihaz)[0].cpu() for x in promptlar]


def cizici_yukle(cihaz: str):
    import torch
    from diffusers import Flux2KleinPipeline

    p = Flux2KleinPipeline.from_pretrained(MODEL, revision=MODEL_SURUM, text_encoder=None, tokenizer=None,
                                           torch_dtype=torch.bfloat16).to(cihaz)
    p.set_progress_bar_config(disable=True)
    return p


def ciz(pipe, kod, w: int, h: int, tohum: int, cihaz: str, referanslar=None):
    import torch

    with torch.inference_mode():
        return pipe(image=referanslar or None, prompt_embeds=kod.to(cihaz), width=w, height=h, num_inference_steps=ADIM,
                    guidance_scale=1.0, generator=torch.Generator("cpu").manual_seed(tohum)).images[0]


def olcer_yukle(cihaz: str):
    """Görsel benzerlik ölçer: (ana, adaylar) -> [0..1]. Kimliği garanti etmez, adaylar arasında seçim yapar."""
    import torch
    from transformers import AutoImageProcessor, AutoModel

    isle = AutoImageProcessor.from_pretrained(OLCER, revision=OLCER_SURUM)
    model = AutoModel.from_pretrained(OLCER, revision=OLCER_SURUM).to(cihaz).eval()

    def benzerlik(ana, adaylar) -> list[float]:
        with torch.inference_mode():
            # Kare değil tam kadraj: varsayılan ortadan kırpma dikey videoda kafayı ve zemini atıyor
            g = isle(images=[ana, *adaylar], return_tensors="pt", do_center_crop=False, size={"height": 448, "width": 448}).to(cihaz)
            v = torch.nn.functional.normalize(model(**g).last_hidden_state[:, 0].float(), dim=-1)
        return (v[1:] @ v[0]).clamp(0, 1).tolist()

    return benzerlik


def kareleri_uret(sahneler: list[str], w: int, h: int, tohum: int, deneme: int, klasor: str, cihaz: str,
                   referans: str = "") -> dict:
    os.makedirs(klasor, exist_ok=True)
    kahraman_metni, bas, ozel, son, yerler = yerlere_ayir(sahneler)
    # Başka yerin ilk sahnesi yeni yer olarak çizilir; aynı yerdeki sonraki sahneler o kareye bakar
    yeni_yer = [bool(y) and y not in yerler[:i] for i, y in enumerate(yerler)]
    ikinciler = ikinci_ayir(sahneler)[1]
    portre_metinleri = list(dict.fromkeys(filter(None, ikinciler)))
    ana_metin = ana_prompt(bas, ozel, son)
    kodlar = promptlari_kodla([f"{DIZI_KIMLIK} {ana_metin}" if referans else ana_metin] + [
        sahne_promptu(kahraman_metni if y else bas, o, son, YER_KIMLIK if yeni else KIMLIK, ikinci)
        for o, y, yeni, ikinci in zip(ozel, yerler, yeni_yer, ikinciler)] + [ikinci_prompt(t, son) for t in portre_metinleri], cihaz)
    gc.collect()
    pipe = cizici_yukle(cihaz)
    olc = olcer_yukle(cihaz)
    if referans:
        from PIL import Image

        kahraman = Image.open(referans).convert("RGB")
        for j in range(deneme):         # mekân değiştiği için alt sınır aranmaz; yalnız eski görselin kopyası yeniden çizilir
            ana = ciz(pipe, kodlar[0], w, h, tohum + j, cihaz, [kahraman])
            if olc(kahraman, [ana])[0] < KABUL[1]:
                break
    else:
        ana = ciz(pipe, kodlar[0], w, h, tohum, cihaz)
    ana_yol = os.path.join(klasor, "ana.png")
    ana.save(ana_yol)
    portreler = {}
    for n, tarif in enumerate(portre_metinleri):
        portreler[tarif] = ciz(pipe, kodlar[1 + len(ozel) + n], w, h, tohum + n, cihaz)
        portreler[tarif].save(os.path.join(klasor, f"ikinci_{n:02d}.png"))
    kareler, puanlar, adresler = [], [], {}
    for i, kod in enumerate(kodlar[1:1 + len(ozel)]):
        adaylar, p = [], []
        bakilan = adresler.get(yerler[i], ana)
        referanslar = [bakilan] + ([portreler[ikinciler[i]]] if ikinciler[i] else [])
        for j in range(deneme):
            adaylar.append(ciz(pipe, kod, w, h, tohum + 100 * i + j, cihaz, referanslar))
            p += olc(bakilan, adaylar[-1:])
            # Yer değişince tam kadraj benzerliği kahraman aynıyken de düşer (0,14-0,21): alt sınır aranmaz
            if tamam := p[-1] < KABUL[1] if yeni_yer[i] else kabul(p[-1]):
                break
        sec = len(p) - 1 if tamam else en_iyi(p)
        if yeni_yer[i]:
            adresler[yerler[i]] = adaylar[sec]
        yol = os.path.join(klasor, f"sahne_{i:02d}.png")
        adaylar[sec].save(yol)
        kareler.append(yol)
        puanlar.append(round(p[sec], 3))
        print(f"[otonom_kareler] Sahne {i + 1}/{len(ozel)} ilk karesi hazır (benzerlik {p[sec]:.2f}, {len(p)}. deneme)", flush=True)
    return {"ana": ana_yol, "kareler": kareler, "benzerlik": puanlar, "yeni_yer": yeni_yer}


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt", required=True, help="Sahneler ' ||| ' ile ayrılır")
    p.add_argument("--en", type=int, required=True)
    p.add_argument("--boy", type=int, required=True)
    p.add_argument("--tohum", type=int, default=42)
    p.add_argument("--deneme", type=int, default=4, help="Tutmayan sahne karesi en çok kaç kez çizilir")
    p.add_argument("--klasor", required=True)
    p.add_argument("--sonuc", required=True)
    p.add_argument("--referans", default="", help="Dizinin kahramanını gösteren görsel: yeni ana görsel ona bakılarak çizilir")
    a = p.parse_args()

    import torch

    t0 = time.time()
    cihaz = "cuda" if torch.cuda.is_available() else "cpu"
    sahneler = [s.strip() for s in a.prompt.split("|||") if s.strip()]
    sonuc = kareleri_uret(sahneler, a.en, a.boy, a.tohum, max(1, a.deneme), a.klasor, cihaz, a.referans)
    with open(a.sonuc, "w", encoding="utf-8") as f:
        json.dump(sonuc, f)
    print(f"[otonom_kareler] ÖZET: {len(sahneler)} sahne tek ana görselden, {time.time() - t0:.0f}s", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
