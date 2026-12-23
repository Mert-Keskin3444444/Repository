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
# DINOv2 benzerliği (ana görsel - sahne). Ölçüm: birbirini tutmayan eski test videosunun sahneleri 0,21-0,33;
# bu yöntemin kabul edilen kareleri 0,68-0,92. Üst sınır: ana görselin kopyası, yeni çekim sayılmaz.
KABUL = (0.55, 0.97)

# Burada el, kol gibi uzuv adı GEÇMESİN, olumsuz kalıpta bile: "nesne elinde" ve "no human hands" yazınca model baykuşa insan
# eli çizdi, uzuv adı geçmeyen bu olumlu tarifte iki kanat ve iki pençe çıktı (23 Aralık denemeleri).
ANATOMI = ("Anatomically correct body exactly as this species exists in nature, in its natural posture, with the correct number "
           "of limbs, each growing from the body.")
KIMLIK = ("Next shot of the same film scene from a clearly different camera position, distance and angle than the reference image, "
          "at the very first instant of the action below. Exactly the same character: same face, age, body, clothes, hair, fur or "
          f"feathers. {ANATOMI} Same objects with the same shape, size and material, same location, weather, time of day, light "
          "direction and color palette. Every object exists only once in the image.")

# Dizinin yeni bölümü: yalnız kahraman taşınır, mekân ve ışık yeni metinden gelir (KIMLIK eski mekânı da taşırdı).
DIZI_KIMLIK = ("New episode of the same film series, set in a completely new location. Exactly the same character as in the reference "
               "image: same face, age, body proportions, clothes, hair, fur or feathers, with the same colors and materials. Only the "
               "character comes from the reference image; the location, objects, weather, light and background are new, as described here.")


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


def ana_prompt(bas: str, ozel: list[str], son: str) -> str:
    if not bas:
        return " ".join(x for x in (ozel[0], son) if x)
    return (f"{bas} Wide master shot of this single scene: the whole body of the character is visible, the key object is "
            f"clearly visible exactly once, and the location is recognizable behind it. {ANATOMI} {son}").strip()


def sahne_promptu(bas: str, ozel: str, son: str) -> str:
    return " ".join(x for x in (KIMLIK, ozel, bas, son) if x)


def kabul(puan: float) -> bool:
    return KABUL[0] <= puan < KABUL[1]


def en_iyi(puanlar: list[float]) -> int:
    """Hiçbir aday kabul sınırına girmediyse: kopya olmayanların en benzeri, hepsi kopyaysa herhangi biri."""
    return max(range(len(puanlar)), key=lambda i: (puanlar[i] < KABUL[1], puanlar[i]))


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
    bas, ozel, son = ortak_ayir(sahneler)
    ana_metin = ana_prompt(bas, ozel, son)
    kodlar = promptlari_kodla([f"{DIZI_KIMLIK} {ana_metin}" if referans else ana_metin] + [sahne_promptu(bas, o, son) for o in ozel], cihaz)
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
    kareler, puanlar = [], []
    for i, kod in enumerate(kodlar[1:]):
        adaylar, p = [], []
        for j in range(deneme):
            adaylar.append(ciz(pipe, kod, w, h, tohum + 100 * i + j, cihaz, [ana]))
            p += olc(ana, adaylar[-1:])
            if kabul(p[-1]):
                break
        sec = len(p) - 1 if kabul(p[-1]) else en_iyi(p)
        yol = os.path.join(klasor, f"sahne_{i:02d}.png")
        adaylar[sec].save(yol)
        kareler.append(yol)
        puanlar.append(round(p[sec], 3))
        print(f"[otonom_kareler] Sahne {i + 1}/{len(ozel)} ilk karesi hazır (benzerlik {p[sec]:.2f}, {len(p)}. deneme)", flush=True)
    return {"ana": ana_yol, "kareler": kareler, "benzerlik": puanlar}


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
