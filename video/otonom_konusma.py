"""Konuşmalı sahne: anlatıcı yerine ekrandaki kişi kendi sesiyle konuşur, ağzı söze uyar.

Konuşan yakın planları Kandinsky S2V 1.0 çizer (MIT lisansı): sahnenin karesini ve kişinin okunmuş sözünü alır, yüzünü ve bedenini o sese
göre oynatır. Öteki sahneler Kandinsky 6'da kalır (otonom_kandinsky): ikisi aynı karelerden başlar, aynı boy ve hızda parça yazar. S2V
inmediyse ya da düştüyse parçayı Kandinsky 6 çizer: kişi yine kendi sesiyle duyulur, yalnız dudağı söze tam uymaz.

Ağzın sesi takip ettiği SyncNet ile ölçüldü (25 Aralık, küçük model, işlemcide, Türkçe söz, tek tohum): güven 5,44, kayma 1 kare; aynı
görüntüye başka anın ya da ters çevrilmiş ses konunca 0,7-1,6. Kandinsky 6'nın ses kanalına temiz ses verilince 2,63.

İşin "konusanlar" alanı sahne başına bir kayıttır: {"kim": "kahraman" | "ikinci", "ses": SESLER anahtarı, "ad": "the old woman"} ya da null
(o sahneyi anlatıcı okur).
"""
from __future__ import annotations

import gc
import json
import math
import os
import re
import sys
import time
import wave
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent
GORSEL_ENV = os.environ.get("MERT_GORSEL_ENV", "/workspace/envs/gorsel")
ORTAM = {"HF_HOME": "/workspace/hf", "HF_HUB_OFFLINE": "1"}
KAYITLAR = KOK / "kisi_sesleri"
# Kişinin bütün sözleri bu kaydın devamı olarak okunur (otonom_tts): ses bölümden bölüme değişmez. Değer, kayıtta söylenen sözün birebir
# yazısıdır. Kayıtlar VoxCPM2 ile tariften üretildi, gerçek bir kişinin sesi değildir.
SESLER: dict[str, str] = {
    "kadin_genc1": "Sen gerçekten geldin mi? Seni bir daha göremem sanıyordum! Otur şöyle, yüzüme bak, bana her şeyi en baştan anlat.",
    "kadin_genc2": "Sen gerçekten geldin mi? Seni bir daha göremem sanıyordum! Otur şöyle, yüzüme bak, bana her şeyi en baştan anlat.",
    "kadin_olgun1": "Bu evde neler olduğunu bilmiyor muyum sanıyorsun? Yıllarca sustum. Ama artık bitti! Yarın sabah herkes gerçeği öğrenecek.",
    "kadin_olgun2": "Gel yavrum, üşümüşsün sen. Kim üzdü seni böyle? Korkma, ben yanındayım! Ne olursa olsun, bu kapı sana hep açık.",
    "kadin_yasli1": "Bu evde neler olduğunu bilmiyor muyum sanıyorsun? Yıllarca sustum. Ama artık bitti! Yarın sabah herkes gerçeği öğrenecek.",
    "erkek_genc1": "Kızım, bana bak. Ben hayatımda çok hata yaptım. Ama seni bırakmak mı? Asla! Şimdi eve gidelim, annen merak eder.",
    "erkek_genc2": "Bekle, gitme! Sana söylemem gereken bir şey var. O gece orada olan bendim. Beni affedebilecek misin?",
    "erkek_olgun1": "Otur. Kim olduğunu biliyorum. Buraya kadar tek başına geldin, cesaretine hayran kaldım! Peki, bunun bedelini de biliyor musun?",
    "erkek_olgun2": "Bekle, gitme! Sana söylemem gereken bir şey var. O gece orada olan bendim. Beni affedebilecek misin?",
    "erkek_yasli1": "Otuz yıl önce bu denize bir söz verdim. Kimse inanmadı bana! Şimdi sen soruyorsun, öyle mi? Gel o zaman, otur yanıma, dinle.",
    "cocuk_kiz1": "Anne, bak ne buldum! Bu kutu neden kilitli? İçinde ne var, sen biliyor musun? Lütfen açalım, söz, kimseye söylemem.",
    "cocuk_erkek1": "Ben korkmuyorum ki! Dedem bana her şeyi öğretti. Sen de gelecek misin? Hadi, çabuk ol, hava kararmadan dönmemiz lazım.",
}

# Küçük modelin deposu tam iner (24 GB): metin, ses ve kare ağları büyükle aynıdır. Büyüğün yalnız çizim ağı eklenir (43 GB); insanların
# yan yana seçtiği odur, dudak uyumunda %44'e %4 (arXiv 2610.19290). Büyük inmediyse ya da düşerse küçük çizer.
KUCUK = ("kandinskylab/Kandinsky-S2V-1.0-Lite-distill-Diffusers", "ed1a9b2cd3c61e967d590df3897e6c43a7487bf6")
BUYUK = ("kandinskylab/Kandinsky-S2V-1.0-Pro-distill-Diffusers", "80c7440ba6ff1b70223989772e300c4ab9bfbe3a")
CIZIM_PAYI = 9 * 2 ** 30                    # 480x864x125 karelik bir adımın kartta istediği yer; ağın sığmayan son blokları bellekte bekler
PARCA_EN_COK = 1200                         # büyük model parça başına bundan uzun sürerse (sn) kalanı küçük çizer: iş 3 saatte kesilir
KISA, UZUN = 480, 864                       # Kandinsky 6 ile aynı boy: parçalar yan yana birleşir
KARE, MODEL_FPS = 125, 25                   # S2V'nin bir seferde çizdiği
PARCA_KARE, FPS = 120, 24                   # videoya giren
SES_HIZI = 16000


def kisiler(konusanlar, n: int) -> list[dict | None]:
    """İşten gelen listeyi n sahneye uydurur; tanınmayan ses ya da kişi o sahneyi anlatıcıya bırakır."""
    liste = konusanlar if isinstance(konusanlar, list) and len(konusanlar) == n else [None] * n
    return [{"kim": str(k["kim"]), "ses": str(k["ses"]), "ad": " ".join(str(k.get("ad") or "").split())[:60]}
            if isinstance(k, dict) and k.get("kim") in ("kahraman", "ikinci") and k.get("ses") in SESLER and (KAYITLAR / f"{k['ses']}.wav").is_file()
            else None for k in liste]


def kayit(kisi: dict | None) -> tuple[str, str] | None:
    """Kişinin (ses kaydı, kayıtta söylenen söz) ikilisi; anlatıcıda None."""
    return (str(KAYITLAR / f"{kisi['ses']}.wav"), SESLER[kisi["ses"]]) if kisi else None


def _zamir(kisi: dict) -> str:
    return "She" if kisi["ses"].startswith(("kadin", "cocuk_kiz")) else "He"


def _ses_tarifi(ses: str) -> str:
    yas = "child's" if ses.startswith("cocuk") else "elderly" if "yasli" in ses else "young" if "genc" in ses else "mature"
    return f"{yas} voice" if yas == "child's" else f"{yas} {'female' if ses.startswith('kadin') else 'male'} voice"


def metne_ekle(metin: str, kisi: dict, soz: str) -> str:
    """Kandinsky'nin konuşma yazımı: söz <S>…<E>, duyulan <AUDCAP>…<ENDAUDCAP> arasında. İkinci kişi konuşurken kahramanın ağzı kapalı kalsın
    diye kimin konuştuğu adıyla yazılır."""
    kim = kisi["ad"] if kisi["kim"] == "ikinci" and kisi["ad"] else _zamir(kisi)
    dinleyen = " Nobody else speaks, everyone else keeps their lips closed." if kisi["kim"] == "ikinci" else ""
    return (f"{metin} {kim[0].upper()}{kim[1:]} speaks in Turkish, lips and jaw clearly shaping every word, and closes the mouth in the pauses: "
            f"<S>{soz}<E>{dinleyen} <AUDCAP>A {_ses_tarifi(kisi['ses'])} speaking Turkish, close and clear, no music.<ENDAUDCAP>")


def anlatim(sahne: str, kisi: dict) -> str:
    """S2V'nin metni. Model, konuşmanın dudakta, yüzde ve bedende nasıl göründüğünü anlatan altyazılarla eğitildi; söz metne yazılmaz.
    Kendi örnek metninden farkı: kişi kameraya değil karşısındakine bakar ve sustuğunda ağzı kapanır."""
    adlar = {"cocuk_kiz": "girl", "cocuk_erkek": "boy", "kadin": "woman", "erkek": "man"}
    kim = kisi["ad"] if kisi["kim"] == "ikinci" and kisi["ad"] else "the " + next(ad for bas, ad in adlar.items() if kisi["ses"].startswith(bas))
    return ("The video presents a stable medium close-up filmed by a static camera locked on a tripod. "
            f"{kim[0].upper()}{kim[1:]} speaks to the person standing beside the camera, keeps looking at that person and never looks into the "
            "lens. The head and shoulders move fluidly with the rhythm of speech. The lips move in a rhythmic, natural pattern with precise, "
            "high-fidelity articulation: alternating between brief firm closures and relaxed openings, and resting closed in the pauses. The "
            "tips of the upper teeth are momentarily and realistically visible, exhibiting natural enamel texture, while the jaw performs "
            "small vertical oscillations synchronized with the speech cadence. The emotion of the words shows in the eyebrows, the eyelids "
            f"and the corners of the mouth, with minute asymmetry, punctuated by smooth, deliberate blinks. {sahne}")


def klip_sesi(satirlar, yer, satir: int, bas: float, sira: int) -> np.ndarray:
    """bas anında (sn, kurgudan önce) başlayan satırın sira'ıncı çizimini süren ses; bir çizim KARE karedir. Model saniyede 25 kare sayar,
    parçamız 24 oynar ve kurgu onu yer.uzatma kadar yavaşlatır: ses o kadar hızlandırılır ki sonunda dudakla söz aynı ana gelsin."""
    import otonom_audio as oa

    bas += sira * KARE / FPS
    hiz = yer.uzatma * MODEL_FPS / FPS
    ses = np.zeros(KARE * SES_HIZI // MODEL_FPS, np.float32)
    for (s, yol, _), b in zip(satirlar, yer.baslar):
        if s == satir:
            x, ilk = oa._wav_oku(yol, yer.tempo * hiz, SES_HIZI), round((b - bas * yer.uzatma) / hiz * SES_HIZI)
            x, ilk = x[max(0, -ilk):], max(0, ilk)
            ses[ilk:ilk + len(x)] = x[:max(0, len(ses) - ilk)]
    tepe = float(np.max(np.abs(ses)))
    return ses / tepe * 0.8 if tepe > 1e-3 else ses


def klip_sesi_yaz(ses: np.ndarray, yol: str) -> None:
    gecici = yol + ".yarim"
    with wave.open(gecici, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SES_HIZI)
        f.writeframes((np.clip(ses, -1, 1) * 32767).astype("<i2").tobytes())
    os.replace(gecici, yol)


def gruplar(isler: list[dict]) -> list[list[dict]]:
    """Eksik konuşan parçalar; uzun sahnenin parçaları birlikte çizilir: model ikinciyi birincinin devamı olarak sürdürür.
    Sözü okunmamış ya da söz ortasında sahnesi değişen parçalar Kandinsky 6'ya kalır."""
    liste: list[list[dict]] = []
    for i in isler:
        if i.get("ses"):
            if i["sira"]:
                liste[-1].append(i)
            else:
                liste.append([i])
    return [g for g in liste if not all(os.path.isfile(i["yol"]) for i in g) and all(os.path.isfile(i["ses"]) for i in g)
            and g[0]["kare"] and not any(i["kare"] for i in g[1:])]


def uret(isler: list[dict], liste: str, ses_bitti: str, calistir, notlar: list[str]) -> None:
    """Konuşan parçaları S2V ile çizdirir: önce büyük, düşerse küçük model. Çizilemeyen parça dosyasız kalır, Kandinsky 6 tamamlar."""
    konusan = [i for i in isler if i.get("ses")]
    rc, cikti = calistir(["bash", str(KOK / "runpod/konusma_kurulum.sh")], 3600, {**ORTAM, "GORSEL_ENV": GORSEL_ENV})
    if rc:
        notlar.append(f"UYARI: konuşma modeli kurulamadı: {cikti[-200:]}")
    else:
        kucuk = os.environ.get("MERT_KONUSMA_MODEL", "").strip() == "kucuk" or "büyük model yok" in cikti
        for boy in ("kucuk",) if kucuk else ("buyuk", "kucuk"):
            rc, cikti = calistir([os.path.join(GORSEL_ENV, "bin/python"), str(KOK / "otonom_konusma.py"), "--isler", liste, "--ses-bitti", ses_bitti,
                                  "--boy", boy], 1800 + 1800 * len(konusan), ORTAM)
            if rc == 0:
                ozet = re.search(r"ÖZET: (.+)", cikti)
                notlar.append("konuşan sahneler Kandinsky S2V" + (f" ({ozet[1]})" if ozet else ""))
                break
            notlar.append(f"UYARI: {'büyük' if boy == 'buyuk' else 'küçük'} konuşma modeli düştü (rc={rc}): {cikti[-300:]}")
    if kalan := sum(not os.path.isfile(i["yol"]) for i in konusan):
        notlar.append(f"UYARI: {kalan} konuşan parçayı Kandinsky 6 çizdi, ses kişinin ama dudağı söze tam uymuyor")


# ---------------------------------------------------------------------------
# Görsel ortamında (runpod/konusma_kurulum.sh) çalışan taraf
# ---------------------------------------------------------------------------
def _oku(yol: str) -> np.ndarray:
    with wave.open(yol) as f:
        return np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(np.float32) / 32768


def _al(sinif, alt: str, depo=KUCUK, **k):
    return sinif.from_pretrained(depo[0], revision=depo[1], subfolder=alt, **k)


def girdiler(isler: list[list[dict]], cihaz: str = "cuda") -> list[dict]:
    """Her grubun metin, ses ve kare gizlileri. Metin ve ses ağı (17 GB) işi bitince bırakılır."""
    import torch
    from diffusers import AutoencoderKLHunyuanVideo
    from diffusers.modular_pipelines.kandinsky_s2v.encoders import KandinskyS2VVaeEncoderStep, encode_prompt_and_speech
    from PIL import Image
    from transformers import CLIPTextModel, CLIPTokenizer, Qwen2_5OmniProcessor, Qwen2_5OmniThinkerForConditionalGeneration

    omni = _al(Qwen2_5OmniThinkerForConditionalGeneration, "text_encoder", dtype=torch.bfloat16, device_map=cihaz).eval()
    clip = _al(CLIPTextModel, "text_encoder_2", dtype=torch.bfloat16, device_map=cihaz).eval()
    islemci, clip_isle = _al(Qwen2_5OmniProcessor, "tokenizer"), _al(CLIPTokenizer, "tokenizer_2")
    kare_ag = KandinskyS2VVaeEncoderStep().init_pipeline()
    kare_ag.update_components(vae=_al(AutoencoderKLHunyuanVideo, "vae", torch_dtype=torch.float16).to(cihaz))
    cikti = []
    with torch.no_grad():
        for g in isler:
            ses = np.concatenate([_oku(i["ses"]) for i in g])
            metin, havuz, ses_gizli, adet, _ = encode_prompt_and_speech(islemci, omni, clip_isle, clip, g[0]["anlatim"], ses, (KARE - 1) // 4 + 1,
                                                                       MODEL_FPS, len(g), cihaz)
            kare = Image.open(g[0]["kare"]).convert("RGB")
            en, boy = (KISA, UZUN) if kare.height > kare.width else (UZUN, KISA)
            uretec = torch.Generator(cihaz).manual_seed(g[0]["tohum"])
            cikti.append({"prompt_embeds": metin, "pooled_prompt_embeds": havuz, "audio_embeds": ses_gizli, "num_chunks": adet, "generator": uretec,
                          "reference_latents": kare_ag(image=kare, height=boy, width=en, generator=uretec, output="reference_latents")})
    return cikti


def cihaz_haritasi(ag, boy: int, bos: int) -> dict[str, str]:
    """Ağın hangi parçası kartta durur? Sığmayan son bloklar bellekte bekler, sırası gelince karta geçer: 0,7 GB'lık blok saniyenin
    onda birinde taşınır, bir adım ise dakikaya yakın sürer."""
    n = len(ag.visual_transformer_blocks)
    tasan = min(n, max(0, math.ceil((boy - bos) / (boy / n))))
    harita = {ad: "cuda" for ad, _ in ag.named_children() if ad != "visual_transformer_blocks"}
    return harita | {f"visual_transformer_blocks.{i}": "cpu" if i >= n - tasan else "cuda" for i in range(n)}


def cizim_agi(buyuk: bool):
    import torch
    from accelerate import init_empty_weights
    from diffusers import KandinskyS2VTransformer3DModel as Ag
    from huggingface_hub import hf_hub_download

    depo = BUYUK if buyuk else KUCUK
    boy = os.path.getsize(hf_hub_download(depo[0], "transformer/diffusion_pytorch_model.safetensors", revision=depo[1], local_files_only=True))
    with init_empty_weights():
        bos_ag = Ag.from_config(Ag.load_config(depo[0], revision=depo[1], subfolder="transformer"))
    harita = cihaz_haritasi(bos_ag, boy, torch.cuda.mem_get_info()[0] - CIZIM_PAYI)
    return _al(Ag, "transformer", depo, torch_dtype=torch.bfloat16, device_map=harita).eval()


def bosalt() -> None:
    import torch

    gc.collect()
    torch.cuda.empty_cache()


def ciz(isler: list[dict], buyuk: bool, girdi=girdiler, ag=cizim_agi, cihaz: str = "cuda") -> str:
    """Eksik konuşan parçaları çizer. Önce bütün gizliler, sonra kareler: çizim ağı (40 GB) ile kareleri çözen ağ karta birlikte sığmaz.
    Gizli, dosyada da durur: kart yarıda giderse çizilmiş parça yeniden çizilmez. Döner: süre özeti."""
    import otonom_render as render
    import torch
    from diffusers import AutoencoderKLHunyuanVideo, PiflowScheduler
    from diffusers.modular_pipelines.kandinsky_s2v.decoders import decode_latents
    from diffusers.modular_pipelines.kandinsky_s2v.modular_blocks_kandinsky_s2v_distilled import KandinskyS2VDistilledCoreDenoiseStep
    from PIL import Image

    liste = gruplar(isler)
    if not liste:
        return "konuşan parçalar hazırdı"
    gizli = [g[0]["yol"] + ".gizli.pt" for g in liste]
    eksik = [n for n, y in enumerate(gizli) if not os.path.isfile(y)]
    t0, yukleme = time.time(), 0.0
    if eksik:
        hazir = girdi([liste[n] for n in eksik])
        bosalt()
        hat = KandinskyS2VDistilledCoreDenoiseStep().init_pipeline()
        hat.update_components(transformer=ag(buyuk), scheduler=_al(PiflowScheduler, "scheduler"))
        yukleme, t0 = time.time() - t0, time.time()
        for s, (n, g) in enumerate(zip(eksik, hazir), 1):
            torch.save([x.cpu() for x in hat(**g, output="latent_chunks")], gizli[n] + ".yarim")
            os.replace(gizli[n] + ".yarim", gizli[n])
            kalan = (time.time() - t0) / s * (len(eksik) - s) / 60
            if buyuk and kalan and time.time() - t0 > PARCA_EN_COK * sum(len(liste[i]) for i in eksik[:s]):
                raise RuntimeError(f"parça başına {PARCA_EN_COK // 60} dakikadan uzun sürüyor, kalan {len(eksik) - s} sahne küçük modele bırakıldı")
            print(f"[otonom_konusma] konuşan sahne {s}/{len(eksik)} çizildi", flush=True)
            render.ilerleme_bildir(f"1/2 Görüntü: konuşan sahne {s}/{len(eksik)} çizildi" + (f", ~{kalan:.0f} dk kaldı" if kalan >= 1 else ""))
        del hat, hazir
        bosalt()
    cizim, t0 = time.time() - t0, time.time()
    vae = _al(AutoencoderKLHunyuanVideo, "vae", torch_dtype=torch.float16 if cihaz == "cuda" else torch.float32).to(cihaz)

    @torch.no_grad()
    def coz(x):
        try:
            return decode_latents(vae, x.to(cihaz))[0].cpu()
        except torch.cuda.OutOfMemoryError:             # 16'şar karelik dilim karta sığar; başka süreç kartı doldurduysa karolar da bölünür
            vae.enable_tiling()
        bosalt()
        return decode_latents(vae, x.to(cihaz))[0].cpu()
    for g, y in zip(liste, gizli):
        c = [coz(x) for x in torch.load(y)]
        c = ((torch.cat(c, 1).clamp(-1, 1) + 1) * 127.5).round().byte().permute(1, 2, 3, 0).numpy()
        for i in g:
            ilk = i["sira"] * PARCA_KARE
            Image.fromarray(c[ilk + PARCA_KARE]).save(i["yol"] + ".son.png")
            render.video_yaz(c[ilk:ilk + PARCA_KARE], i["yol"], FPS)
        os.remove(y)
    return f"{'büyük' if buyuk else 'küçük'} model, {len(liste)} sahne, yükleme={yukleme:.0f}s çizim={cizim:.0f}s kareler={time.time() - t0:.0f}s"


if __name__ == "__main__":
    from otonom_kandinsky import sesi_bekle

    isler_, ses_, boy_ = (sys.argv[sys.argv.index(ad) + 1] for ad in ("--isler", "--ses-bitti", "--boy"))
    sesi_bekle(ses_)
    print("[otonom_konusma] ÖZET:", ciz(json.loads(Path(isler_).read_text(encoding="utf-8")), boy_ == "buyuk"), flush=True)
