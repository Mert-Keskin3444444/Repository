"""Reklam videosu şablonu (video/runpod/reklam.py; mert_engine ince kütüphane kararı gereği burada): Hook → Ürün yakın çekim → Kullanım → Logo/Slogan (4 sahne, Sinema modu).

Sunucu (video/runpod/server_main.py, POST /jobs/reklam) bu modülden bir GenerateRequest gövdesi kurar:
  * her sahne ayrı klip olsun diye süre 4 klibe yetecek kadar (REKLAM_SURE_SN) seçilir;
  * sahneler zaman çizelgesi olarak verilir (0-1, 1-2, ...); sunucu bunu video süresine ölçekler;
  * metinler İngilizce yazılır: çeviri katmanı ürün adı dışında hiçbir şeye dokunmaz;
  * ürün fotoğrafı verilirse (I2V sunucu) kare zincirleme KAPATILIR: her klip ürün fotoğrafından
    başlar, ürünün biçimi/rengi/etiketi klipler boyunca kaymaz (ürün kilidi).

Wan yazıyı güvenilir çizemediği için son sahne logo/slogan için boş alan bırakır; slogan metni
istek gövdesinde ve iş sonucunda taşınır (yazı bindirme ayrı adım).
"""
from typing import Dict, List, Optional

REKLAM_SURE_SN = 20.0   # 81 kare / 16 fps = 5.06 sn klip; 20 sn -> 4 klip, her sahne kendi klibinde
METIN_SINIRI = 120

# (ad, İngilizce sahne kalıbı). {urun} ürün tarifi, {kullanim} kullanım bağlamı.
REKLAM_SAHNELERI = (
    ("hook",
     "Attention-grabbing opening shot: {urun} revealed in a dramatic light sweep, bold composition, "
     "energetic camera move toward the product"),
    ("urun_yakin",
     "Extreme close-up product shot of {urun}, slow orbiting camera, crisp macro detail of materials "
     "and texture, studio softbox lighting, clean controlled reflections"),
    ("kullanim",
     "A person using {urun} {kullanim}, authentic natural hand interaction with the product, "
     "lifestyle commercial look, warm natural light"),
    ("logo_slogan",
     "Final hero shot of {urun} centered on a clean minimal background, generous empty space above "
     "the product for logo and slogan, soft gradient light, calm slow push-in"),
)
VARSAYILAN_KULLANIM = "in a bright modern everyday setting"
ORTAK_GORSEL = ("High-end commercial advertisement, premium product cinematography, the same product "
                "identical in every shot, consistent color palette, sharp focus, smooth stable motion.")
KACINILACAKLAR = ("text, letters, watermark, subtitles, extra logos, distorted product, deformed hands, "
                  "warped label, cluttered background")

SABLONLAR: Dict[str, dict] = {
    "reklam": {
        "ad": "Reklam (4 sahne)",
        "sahneler": [ad for ad, _ in REKLAM_SAHNELERI],
        "mod": "sinema",
        "sure_sn": REKLAM_SURE_SN,
        "alanlar": {"urun": "zorunlu: ürün tarifi (ör. 'a matte black stainless steel water bottle')",
                    "kullanim": "isteğe bağlı: kullanım bağlamı (ör. 'on a mountain hike')",
                    "slogan": "isteğe bağlı: slogan metni (videoya çizilmez, sonuçta taşınır)",
                    "marka": "isteğe bağlı: marka adı",
                    "reference_image_b64": "isteğe bağlı (USE_I2V=1): ürün fotoğrafı; her klip bundan başlar"},
    },
}


class SablonHatasi(ValueError):
    """Geçersiz şablon girdisi (sunucu 400'e çevirir)."""


def _temiz(deger: Optional[str], alan: str, zorunlu: bool = False) -> str:
    d = " ".join((deger or "").split())
    if zorunlu and not d:
        raise SablonHatasi(f"{alan} boş olamaz")
    if len(d) > METIN_SINIRI:
        raise SablonHatasi(f"{alan} en fazla {METIN_SINIRI} karakter olabilir")
    if any(c in d for c in "{}|"):
        raise SablonHatasi(f"{alan} '{{', '}}' ya da '|' içeremez")
    return d


def reklam_sahneleri(urun: str, kullanim: Optional[str] = None, marka: Optional[str] = None) -> List[list]:
    """4 sahne: [[başlangıç, bitiş, metin], ...] (göreli zaman; sunucu süreye ölçekler)."""
    urun = _temiz(urun, "urun", zorunlu=True)
    marka = _temiz(marka, "marka")
    kullanim = _temiz(kullanim, "kullanim") or VARSAYILAN_KULLANIM
    ad = f"the {marka} {urun}" if marka else urun
    return [[float(i), float(i + 1), kalip.format(urun=ad, kullanim=kullanim)]
            for i, (_, kalip) in enumerate(REKLAM_SAHNELERI)]


def slogan_temizle(slogan: Optional[str]) -> str:
    return _temiz(slogan, "slogan")


def reklam_istegi(urun: str, kullanim: Optional[str] = None, marka: Optional[str] = None,
                  urun_gorseli: bool = False) -> dict:
    """GenerateRequest'e verilecek alanlar (sunucunun kendi alanlarıyla birleştirilir)."""
    sahneler = reklam_sahneleri(urun, kullanim, marka)
    govde = {
        "prompt": " ".join(s[2] for s in sahneler),
        "scenes": sahneler,
        "shared_visual": ORTAK_GORSEL,
        "avoid": KACINILACAKLAR,
        "mod": "sinema",
        "duration": REKLAM_SURE_SN,
        "enhance": False,  # sahneler zaten sinematik İngilizce; geliştirici tür kalıbı eklemesin
    }
    if urun_gorseli:
        govde["zincir"] = False  # ürün kilidi: her klip ürün fotoğrafından başlar
    return govde
