"""Çizilen kareyi gerçek fotoğraf gibi yapar (Z-Image-Turbo 6B, Apache 2.0). Yalnız gerçekçi tarzlarda çalışır.

29 Aralık 2026, Mert: "yüzler çok salak saçma canavara benziyo", "yüz ten görünüş çizgi film kalitesinde". Kareleri çizen klein 4B referansa bakmayı biliyor ama teni
parlak, kenarı sert, uzaktaki yüzü bozuk çiziyor. Aynı metinle Z-Image'ın çizdiği bebek ve yaşlı kadın gerçek fotoğraftan ayırt edilmiyor, elleri de doğru; fakat
referansa bakamıyor. Bu yüzden iş bölünür:
  - Ana kareyi ve ikinci kişinin portresini (referanssız çizilenleri) baştan o çizer; sahneler onlara baktığı için görünüm oradan gelir.
  - klein'in referansa bakarak çizdiği her kare onun elinden bir kez daha geçer (dokun): duruş, kişi ve yer aynı kalır, ten, kumaş, el ve ışık gerçek olur.
  - Karede küçük kalan yüz kırpılıp büyütülür, kendi kişisinin tarifiyle yakından çizilip yerine konur (yuzleri_ciz).

Model yoksa, inmezse ya da kartta düşerse kareler eskisi gibi klein'in çizdiği hâliyle kalır. MERT_GERCEK=0 bütünüyle kapatır.
"""
from __future__ import annotations

import gc
import os
import re

import otonom_el

MODEL = "Tongyi-MAI/Z-Image-Turbo"
MODEL_SURUM = "f332072aa78be7aecdf3ee76d5c247082da564a6"
# Asıl ağırlık 32 bitle 24,6 GB; işlemcide denenen 8 bitlik hâli 7,2 GB. Metin kodlayıcısı klein'inkiyle aynı (Qwen3-4B), ayrıca inmez.
AGIRLIK = "unsloth/Z-Image-Turbo-GGUF"
AGIRLIK_SURUM = "b40f712c569ecfff42f2307dcc43399ae1d71318"
AGIRLIK_DOSYA = "z-image-turbo-Q8_0.gguf"
PARCALAR = ["transformer/config.json", "vae/*", "scheduler/*"]
ADIM = 9                    # model kartındaki sayı: 8 çizim adımı
# Dokunuşun gücü: 0 aynı kare, 1 yepyeni kare. 9 adımda kademelidir: 0,23-0,33 son üç, 0,34-0,44 son dört, 0,45-0,55 son beş adımı çizer
GUC = 0.3                   # 0,35 fırtınalı denizin ufkunu silip yerine tarifteki depoyu koydu, tekneyi öne çekti; 0,3 yalnız teni, kumaşı, suyu gerçekleştirdi
YUZ_GUC = 0.35              # 0,5 de aynı kişiyi çiziyor (portreye benzerlik 0,41-0,52, burada 0,43-0,51) ama ifadeyi ve konuşan ağzı değiştiriyor
# Kahramanın yüzü klein'in kendi karesinden alınır: bütün kare geçişinden alınınca güneşte yanık, kızarmış ve yaşlı çıkıyordu (30 Aralık, "Susuz Göçebe").
# Klein'inki portreye bakarak çizilmiştir, teni doğaldır; 0,3 ağzı ve bakışı da korur
YUZ_ILK_GUC = 0.3
YUZ_BOY = 640               # kırpılan yüzün çizildiği kenar (piksel)
YUZ_PAY = 2.2               # kırpığın kenarı / yüzün boyu: saç ve boyun da içinde
YUZ_IC, YUZ_DIS = 0.62, 0.95     # yüz kutusunun kaç katına kadar bütünüyle yeni, kaç katından sonra bütünüyle eski
YUZ_EN_COK = 4              # her denemede yakından çizilen yüz sayısı
KALABALIK = 12              # seçilen karede yakından çizilen yüz sayısı: ringin çevresindeki seyircilerin ağzı burnu kaymıştı
YUZ_OKUNUR = 0.03           # bundan küçük yüz (1280 piksellik karede 38 piksel) izleyene de ulaşmaz
TANIDIK = 0.2               # karede kişi sayısından çok yüz varsa ya da hayvan varsa yüzün o kişi sayılması için portresine en az benzerliği
# 0,45 kucaktaki köpeği silip yerine boş bir avuç, 0,35 yatakta duran sağlam elin yerine kapalı bir yumruk çizdi; 0,3 yapışık parmağı yine de ayırıyor
EL_GUC = 0.3
EL_GUCLER = (EL_GUC, EL_GUC, 0.4)       # el yargıcı (otonom_el) çizileni de beğenmezse sıradaki deneme başka tohumla; sonuncusu biraz daha serbest
EL_FARK = 0.1               # yeni elin puanı eskisinden en az bu kadar yüksek olmalı
EL_PAY = 3.2                # dar kırpıkta (2,2) kol görünmediği için bütün kırpık ellerle doldu
EL_BENZER = 0.35            # kırpığın eskisine en az benzerliği (kareleri seçen ölçer): düzelen eller 0,50-0,80, köpeği silinen 0,06
EL_EN_COK = 6               # üç kişinin elleri
EL_HAK = 8                  # bir karede en çok bu kadar el çizimi
EL_OKUNUR, EL_KUCUK, EL_BUYUK = 0.03, 0.2, 0.4      # elin uzun kenarı / kare boyu; klip yolu (doku_tazele) EL_KUCUK'ten büyük ele dokunmaz
YUZ_KUCUK = 0.16            # yüz boyu / kare boyu: bundan büyük yüz karenin kendi çiziminde de ayrıntılıdır


def acik(son: str) -> bool:
    """Çizgi film, kil, suluboya gibi tarzlar olduğu gibi kalır."""
    from otonom_kareler import CIZIM

    return os.environ.get("MERT_GERCEK", "1") != "0" and not CIZIM.search(son)


FOTOGRAF = "Real unretouched photograph."
# Kim olduğu yazılmayınca kızıl saçlı kadın kaptanın yüzü erkek çizildi (29 Aralık): tanınan her yüz kendi kişisinin tarifiyle çizilir
YUZ_METNI = ("Real unretouched close-up photograph of a real person. {tarif} Natural, well proportioned features, both eyes clear and looking the same way, "
             "true skin with fine pores and small irregularities, realistic hair, the same expression and light. {son}")


# Yalnız "a person's hand" yazınca esmer göçebenin eli bembeyaz, tuttuğu köpek boş avuç çizildi: el sahnenin kendi sözleriyle çizilir (29 Aralık)
EL_METNI = ("Real unretouched photograph, a close cropped view of the arms and hands in this moment. {sahne} Every hand has five natural fingers, each separate, {eli}, "
            "joined to its sleeve by the wrist, in the same pose, holding exactly what it already holds. {son}")
_ELDIVEN = re.compile(r"\b(?<!fingerless )(?:gloves?|gloved|mittens?|gauntlets?)\b", re.I)
_GIYEN = re.compile(r"\bwear(?:s|ing)\b", re.I)
_KADRAJ_CUMLESI = re.compile(r"\b(?:shot|close-up|closeup|lens|camera)\b", re.I)
# "a deeply wrinkled face, bushy white eyebrows, thin white hair" yatakta duran yumruğun üstüne yaşlı bir yüz çizdirdi (29 Aralık): yüzü anlatan söz ele
# yazılmaz, yüze değen elin işi kalır ("lays his palm on her forehead")
_YUZ_SOZU = re.compile(r"\b(?:faces?|faced|features|foreheads?|brows?|eyebrows?|eyelids?|eyelashes|lashes|eyes?|eyed|gaze|stares?|nose|nostrils?|cheeks?|cheekbones?|dimples?|"
                       r"freckles?|mouth|lips?|smil\w+|grin\w*|frown\w*|laugh\w*|teeth|tooth|toothless|chin|jaws?|jawline|beards?|bearded|stubble|stubbled|goatee|sideburns|"
                       r"m(?:o)?ustaches?|hair|haired|braids?|ponytail|bun|curls|bald|shaved head|glasses|spectacles|eyeglasses|head|expression)\b", re.I)
_EL_ISI = re.compile(r"\b(?:hands?|palms?|fingers?|fingertips?|thumbs?|fists?|knuckles?|sleeves?|hold\w*|wip\w+|touch\w*|rub\w*|cover\w*|strok\w+|cup\w*|press\w*|brush\w*|"
                     r"adjust\w*|scratch\w*|combs|lift\w*|puts?|lays?|places|cleans|dries)\b", re.I)
_YUZ_SIFATI = re.compile(r"\b(short|long|thick|thin|messy|curly|straight|wavy|dark|light|deep|wide|round|large|small|bright|pale),\s+(?=(?:[\w-]+,?\s+){0,3}(?:hair|beard|eyes?|face|eyebrows|mustache)\b)", re.I)


def _temiz(x: str) -> str:
    return " ".join(x.split())


# Macera provasında (31 Aralık) çeşmenin taş başlığı bu geçişte üç ayaklı bir film kamerasına döndü: model kareyi yeniden kurmaz, "tracking shot" ile
# "long telephoto lens" ona yalnız çekim aletini anlatır. Filmin eşyası olan makine ("She lifts her old camera") işin cümlesindedir, orada kalır.
_ALET = re.compile(r"\b(?:camera(?!man|s\b)|(?:\d+ ?mm|telephoto|wide|angle|anamorphic|prime|macro|vintage|fast)\s+(?:\w+\s+)?lens(?:es)?|lens\s+at|tracking|handheld|dolly|steadicam|"
                   r"gimbal|(?:crane|drone)(?=\s+(?:shot|view|move|up|down)|\W*$)|push(?:es|ing)?[- ]in|pull(?:s|ing)?[- ](?:back|out)|zoom\w*|"
                   r"slow\s+(?:pan|tilt)|(?:pan|tilt)(?:s|ning|ing)?\s+(?:left|right|across|up|down)|orbiting|arc\s+shot)\b", re.I)
_ALETLI_CEKIM = re.compile(r"\b(?:slow\s+)?(?:tracking|handheld|dolly|steadicam|gimbal|drone|crane|push-in|panning)\s+(?=(?:close-?up|shot)\b)", re.I)
_CEKIM = re.compile(r"(?:\w+[ -]){0,6}?(?:close-?up\b|shot\b(?!\s+(?:out|up|toward|at\s+(?!(?:an?\s+)?(?:eye|low|waist|chest|head|ground)\b)))|look(?=[,.]|$))", re.I)
_KAMERA_ISI = re.compile(r"(?:the\s+)?camera\s+(?:\w+ly\s+)?(?:push|pull|track|follow|mov|pan|tilt|orbit|glid|hold|stay|remain|circl|ris|drift|doll|zoom|is\s+static|static)", re.I)


def aletsiz(metin: str, gorunum: bool = False) -> str:
    """Çekimi anlatan cümlelerden kamera ve mercek çıkar: "Wide shot, tracking shot." -> "Wide shot.". gorunum: metin filmin görünüm sözüdür, her cümlesine
    bakılır ("Real live-action drama film frame, 50mm lens, gentle handheld movement, soft warm light")."""
    cumleler = []
    for c in re.split(r"(?<=[.!?])\s+", metin.strip()):
        if _KAMERA_ISI.match(c):
            continue
        if (gorunum or _CEKIM.match(c)) and _ALET.search(c):         # ilk parça çekimin ölçeğidir: "Extreme close-up of the lens of the lighthouse" kalır
            ilk, *parca = re.split(r",\s+", c.rstrip(".!? "))
            ilk = _ALETLI_CEKIM.sub("", ilk)
            c = f"{', '.join([ilk[:1].upper() + ilk[1:], *(x for x in parca if not _ALET.search(x))])}."
        cumleler.append(c)
    return " ".join(cumleler)


def sahne_metni(bas: str, ozel: str, son: str, *yanlar: str) -> str:
    """Karenin düz tarifi. klein'e giden metin referans görselleri anlatır; Z-Image referans görmez."""
    return _temiz(f"{FOTOGRAF} {bas} {' '.join(x[:1].upper() + x[1:] for x in yanlar if x)} {aletsiz(ozel)} {aletsiz(son, True)}")


def yuzsuz(cumle: str) -> str:
    """Cümlenin yüzü ve saçı anlatan parçaları çıkmış hâli; hepsi öyleyse ""."""
    parca, kalan, ile = re.split(r"([,;]\s+(?:and\s+)?|\s+and\s+|\s+with\s+)", _YUZ_SIFATI.sub(r"\1 ", cumle).rstrip(".!? ")), "", False
    for bag, x in zip(["", *parca[1::2]], parca[::2]):
        if _YUZ_SOZU.search(x) and not _EL_ISI.search(x):
            ile = ile or "with" in bag
            continue
        if ile and not re.match(r"(?:wear|dress|in|on)", x, re.I):
            bag = " with "
        kalan, ile = f"{kalan}{bag if kalan else ''}{x}", False
    return f"{kalan[:1].upper()}{kalan[1:]}." if len(kalan.split()) > 1 else ""


# "A small wooden cabin at night, a snowstorm outside the window on the left": elin yakın çiziminde kar odanın içine, hırkanın koluna yağdı (31 Aralık, bebek provası).
# Camın ötesindeki hava ele yazılmaz; açıkta yağan kar ve pencereden uzanan el kalır.
_CAMIN_DISI = re.compile(r"(?:^|[,;]|\b(?:while|as|and|with)\b)\s*(?:(?:and|with|while|as)\s+)*(?:(?!(?:he|she|they|his|her|with|and|while|as|of|in|on|at)\b)[\w-]+\s+){0,4}?"
                         r"(?:snow\w*|blizzard|rain\w*|(?:thunder)?storm|hail|sleet|sandstorm|lightning)\b(?:(?!\b(?:he|she|they|his|her|hands?|arms?)\b)[^,;.]){0,40}?"
                         r"\b(?:outside|beyond|behind|(?<!in )through|against|on|down)\s+(?:the|a|an)\s+(?:[\w-]+\s+){0,3}?(?:window(?:s|panes?)?|glass(?!\s+of\b)|panes?|porthole|windshield)\b"
                         r"(?:(?!\b(?:he|she|they|while|as|and|with)\b)[^,;.])*", re.I)


def camin_ici(cumle: str) -> str:
    kalan = _CAMIN_DISI.sub(" ", cumle)
    kalan = re.sub(r"\s+(?=[,;.])", "", re.sub(r"^[\s,;]*(?:(?:while|as|and|with)\s+)?", "", kalan)) if kalan != cumle else cumle
    return f"{kalan[:1].upper()}{kalan[1:]}" if re.search(r"\w", kalan) else ""


def el_metni(sahne: str, son: str) -> str:
    """sahne: sahne_metni'nin çıktısı (kareler.json'daki "metinler" de odur). Kadraj cümleleri ve yüz tarifi çıkar: kırpıkta bütün beden, elin üstünde
    yüz çizilmesin."""
    cumleler = re.split(r"(?<=[.!?])\s+", _temiz(sahne).removeprefix(FOTOGRAF).removesuffix(_temiz(son := aletsiz(son, True))).strip())
    sahne = " ".join(filter(None, (yuzsuz(camin_ici(x)) for x in cumleler if not _KADRAJ_CUMLESI.search(x))))
    # Birkaç kişiden yalnız biri eldivenliyse ötekinin çıplak eline eldiven yazılmaz
    eli = ("bare, with knuckles and nails" if not _ELDIVEN.search(sahne) else "in the same gloves" if len(_GIYEN.findall(sahne)) < 2 else
           "gloved or bare exactly as it already is")
    return _temiz(EL_METNI.format(sahne=sahne, son=son, eli=eli))


def kodla(metinler: list[str], cihaz: str) -> list:
    """Metinlerin Z-Image girdisi: klein'in metin kodlayıcısının sondan bir önceki katmanı, sohbet kalıbıyla."""
    import torch
    from diffusers import Flux2KleinPipeline

    import otonom_kareler as k

    p = Flux2KleinPipeline.from_pretrained(k.MODEL, revision=k.MODEL_SURUM, transformer=None, vae=None, torch_dtype=torch.bfloat16)
    p.text_encoder.to(cihaz)
    kodlar = []
    with torch.inference_mode():
        for m in metinler:
            yazi = p.tokenizer.apply_chat_template([{"role": "user", "content": m}], tokenize=False, add_generation_prompt=True, enable_thinking=True)
            x = p.tokenizer([yazi], return_tensors="pt", max_length=512, truncation=True).to(cihaz)
            kodlar.append(p.text_encoder(input_ids=x.input_ids, attention_mask=x.attention_mask, output_hidden_states=True).hidden_states[-2][0].cpu())
    return kodlar


def bellek_doldu(exc: Exception) -> bool:
    return "OutOfMemory" in type(exc).__name__


def _bosalt(cihaz: str) -> None:
    """Artık kullanılmayan ağların yeri karta döner."""
    import torch

    gc.collect()
    if cihaz == "cuda":
        torch.cuda.empty_cache()


class Gercek:
    """metinler: {ad: metin}. Çizen ağ ancak bütün metinler kodlanıp kodlayıcı bellekten çıkınca yüklenir. Kartta düşerse o andan sonra hiçbir kareye
    dokunmaz, iş klein'in kareleriyle sürer."""

    def __init__(self, metinler: dict, cihaz: str):
        self.cihaz, self.dustu, self.dokunulan, self.yuz, self.el, self.supheli = cihaz, False, 0, 0, 0, 0
        self.kod = dict(zip(metinler, kodla([_temiz(x) for x in metinler.values()], cihaz)))
        _bosalt(cihaz)
        self.metinden, self.kareden = cizici_yukle(cihaz)

    def _ciz(self, boru: str, ad, w: int, h: int, tohum: int, **ek):
        """Çizilen kare; model düştüyse None."""
        for tur in range(2):
            if self.dustu:
                return None
            try:
                return cizdir(getattr(self, boru), self.kod[ad], w, h, tohum, self.cihaz, **ek)
            except Exception as exc:        # kart belleği gibi bir hata işi durdurmaz
                son, neden = tur or not bellek_doldu(exc), type(exc).__name__
                print(f"[otonom_gercek] {'durdu, kareler olduğu gibi kalacak' if son else 'kart doldu, bir kez daha denenecek'}: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
            if son:
                self.birak(neden)
            else:
                _bosalt(self.cihaz)
        return None

    def sayilar(self) -> tuple[int, int, int, int]:
        return self.dokunulan, self.yuz, self.el, self.supheli

    def birak(self, neden: str) -> None:
        """Bundan sonra hiçbir kareye dokunulmaz. 7 GB'lık ağ kartta kalırsa bellek hatası sıradaki kareyi çizen klein'e geçer, bütün kare adımı düşerdi."""
        global hata
        self.dustu, self.metinden, self.kareden, hata = True, None, None, neden
        _bosalt(self.cihaz)

    def ciz(self, ad, w: int, h: int, tohum: int):
        """Metinden baştan çizilen kare ya da None."""
        return self._ciz("metinden", ad, w, h, tohum)

    def dokun(self, kare, ad, tohum: int, guc: float = GUC):
        """Karenin gerçek fotoğraf hâli; olmazsa kendisi."""
        yeni = self._ciz("kareden", ad, *kare.size, tohum, image=kare.convert("RGB"), strength=guc)
        self.dokunulan += yeni is not None
        return yeni or kare

    def yuzleri_ciz(self, kare, yuzler: list[tuple[dict, object]], tohum: int, en_cok: int = YUZ_EN_COK, ilk=None):
        """Karede küçük kalan yüzler tek tek kırpılıp yakından çizilir. yuzler: [(otonom_kimlik.kiyas_yukle()'nin bulduğu yüz, metninin adı)].
        ilk: karenin bu modelden geçmemiş hâli; sahnenin kişilerinin yüzü oradan alınır, portresi olmayan geçenlerin yüzü kareden."""
        for n, (y, ad) in enumerate(x for x in yuzler[:en_cok] if YUZ_OKUNUR <= x[0]["boy"] < YUZ_KUCUK):
            kisi = ilk is not None and ad != "yuz"
            yeni = self._yakindan(kare, y["kutu"], ad, tohum + n, YUZ_ILK_GUC if kisi else YUZ_GUC, kaynak=ilk if kisi else None)
            if yeni is None:
                break
            kare, self.yuz = yeni, self.yuz + 1
        return kare

    def _yakindan(self, kare, kutu, ad, tohum: int, guc: float, pay: float = YUZ_PAY, olur=lambda eski, yeni: True, kaynak=None):
        """kutu'nun (sol, üst, en, boy) çevresi büyütülüp çizilir ve yerine konur; model düştüyse ya da çizim olur'dan geçmediyse None.
        kaynak: çizimin başladığı kare, verilmezse karenin kendisi."""
        from PIL import Image

        yer = yuz_yeri(kutu, *kare.size, pay)
        boy = max(YUZ_BOY, (yer[2] - yer[0]) // 16 * 16)
        eski = (kaynak or kare).convert("RGB").crop(yer).resize((boy, boy), Image.LANCZOS)
        yakin = self._ciz("kareden", ad, boy, boy, tohum, image=eski, strength=guc)
        return yuzu_koy(kare, yakin, yer, kutu) if yakin is not None and olur(eski, yakin) else None

    def elleri_ciz(self, kare, eller: list[list[float]], ad, tohum: int, olc, yargic):
        """Düzgün olmayan eller de yüz gibi yakından çizilir. eller: [(sol, üst, sağ, alt)], olc: (kare, [kareler]) -> [benzerlik], yargic: (kare, el) ->
        puan (otonom_el.puan). Sağlam el olduğu gibi kalır; düzelmeyen el sonraki turda bir daha çizilir, puanı artmayan çizim atılır.
        ad: metnin adı ya da kırpığın (sol, üst, sağ, alt) yerine bakıp onu seçen işlev."""
        eller = [x for x in eller[:EL_EN_COK] if EL_OKUNUR <= max(x[2] - x[0], x[3] - x[1]) / kare.height < EL_BUYUK]
        puan, duzelen, hak = [yargic(kare, x) for x in eller], set(), EL_HAK
        for tur, guc in enumerate(EL_GUCLER):
            for n, el in enumerate(eller):
                if puan[n] >= otonom_el.SAGLAM or self.dustu or not hak:
                    continue
                hak -= 1
                kutu = el[0], el[1], el[2] - el[0], el[3] - el[1]
                yeni = self._yakindan(kare, kutu, ad(yuz_yeri(kutu, *kare.size, EL_PAY)) if callable(ad) else ad, tohum + 20 + n + 50 * tur, guc, EL_PAY,
                                      lambda eski, parca: olc(eski, [parca])[0] >= EL_BENZER)
                if yeni and (yeni_puan := yargic(yeni, el)) >= puan[n] + EL_FARK:
                    kare, puan[n] = yeni, yeni_puan
                    duzelen.add(n)
        self.el += len(duzelen)
        self.supheli += sum(x < otonom_el.SAGLAM / 2 for x in puan)
        return kare


def cizici_yukle(cihaz: str):
    """(metinden çizen, kareden çizen): aynı ağırlıklar."""
    import torch
    from diffusers import AutoencoderKL, FlowMatchEulerDiscreteScheduler, GGUFQuantizationConfig, ZImageImg2ImgPipeline, ZImagePipeline, ZImageTransformer2DModel
    from huggingface_hub import hf_hub_download, snapshot_download

    kok = snapshot_download(MODEL, revision=MODEL_SURUM, allow_patterns=PARCALAR)
    ag = ZImageTransformer2DModel.from_single_file(hf_hub_download(AGIRLIK, AGIRLIK_DOSYA, revision=AGIRLIK_SURUM), config=os.path.join(kok, "transformer"),
                                                   quantization_config=GGUFQuantizationConfig(compute_dtype=torch.bfloat16), torch_dtype=torch.bfloat16)
    vae = AutoencoderKL.from_pretrained(kok, subfolder="vae", torch_dtype=torch.bfloat16)
    borular = [sinif(transformer=ag.to(cihaz), vae=vae.to(cihaz), scheduler=FlowMatchEulerDiscreteScheduler.from_pretrained(kok, subfolder="scheduler"),
                     text_encoder=None, tokenizer=None) for sinif in (ZImagePipeline, ZImageImg2ImgPipeline)]
    for boru in borular:
        boru.set_progress_bar_config(disable=True)
    return borular


def cizdir(boru, kod, w: int, h: int, tohum: int, cihaz: str, **ek):
    import torch

    with torch.inference_mode():
        return boru(prompt_embeds=[kod.to(cihaz, torch.bfloat16)], width=w, height=h, num_inference_steps=ADIM, guidance_scale=0.0,
                    generator=torch.Generator("cpu").manual_seed(tohum), **ek).images[0]


hata = ""                   # model açılamadıysa ya da yarıda düştüyse türü: podun günlüğüne giren yok, neden üretim notuna yazılır


def hazirla(son: str, metinler: dict, cihaz: str) -> Gercek | None:
    """Tarz gerçekçiyse ve model hazırsa çizen; yoksa None: kareler eskisi gibi çizilir."""
    global hata
    hata = ""
    if not acik(son):
        return None
    try:
        return Gercek(metinler, cihaz)
    except Exception as exc:
        hata = type(exc).__name__
        print(f"[otonom_gercek] açılamadı, kareler olduğu gibi kalacak: {type(exc).__name__}: {str(exc)[:200]}", flush=True)
    _bosalt(cihaz)
    return None


def yuz_yeri(kutu, en: int, boy: int, pay: float = YUZ_PAY) -> tuple[int, int, int, int]:
    """Yüzün çevresindeki karenin (sol, üst, sağ, alt) yeri; karenin dışına taşmaz."""
    x, y, w, h = kutu
    kenar = round(min(max(w, h) * pay, en, boy))
    sol, ust = (round(min(max(orta - kenar / 2, 0), sinir - kenar)) for orta, sinir in ((x + w / 2, en), (y + h * 0.5, boy)))
    return sol, ust, sol + kenar, ust + kenar


def degiseni_tasi(ilk, once, sonra):
    """ilk karenin, once ile sonra arasında değişen yerleri (düzeltilen eller) sonra'dan alınmış hâli: yanağa yaslanan düzelmiş el geri bozulmaz."""
    from PIL import Image, ImageChops

    if sonra is once:
        return ilk
    fark = ImageChops.difference(once.convert("RGB"), sonra.convert("RGB")).convert("L").point(lambda x: 255 if x else 0)
    return Image.composite(sonra.convert("RGB"), ilk.convert("RGB"), fark)


def yuzu_koy(kare, parca, yer, kutu):
    """Yakından çizilen yüzü yerine koyar: yüzün kendisi bütünüyle yeni, saça ve boyna doğru yumuşak geçişle eski. Yanındaki kişiye değmez."""
    import numpy as np
    from PIL import Image

    sol, ust, sag, alt = yer
    x, y, w, h = kutu
    yy, xx = np.mgrid[ust:alt, sol:sag] + 0.5
    r = np.hypot((xx - (x + w / 2)) / (YUZ_DIS * w), (yy - (y + h * 0.47)) / (YUZ_DIS * h))
    pay = np.clip((1 - r) / (1 - YUZ_IC / YUZ_DIS), 0, 1)
    pay = pay * pay * (3 - 2 * pay)
    # Kırpığın kenarı karenin kenarı değilse orada eski karede biter
    yeni = kare.convert("RGB")
    yeni.paste(parca.convert("RGB").resize((sag - sol, alt - ust), Image.LANCZOS), (sol, ust), Image.fromarray((pay * 255).round().astype(np.uint8), "L"))
    return yeni
