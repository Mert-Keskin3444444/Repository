"""Mert Engine — Wan 2.2 ile sahne sahne 5 sn'lik parça üretici (model tek kez yüklenir).

--prompt parçaları " ||| " ile ayrılır, her öğe bir parçadır. Ardışık AYNI prompt "sahnenin devamı"
demektir: TI2V-5B'de yeni parça öncekinin son karesinden (görüntüden videoya) sürer, dikiş görünmez.
Farklı prompt yeni sahnedir. --kareler verilirse her sahne kendi ilk karesinden başlar (otonom_kareler bu kareleri tek
bir ana görselden türetir: aynı kahraman, nesne ve mekân) ve sahneler birbirinden bağımsız olduğu için birden çok GPU'ya
bölünebilir. --zincir kareler çizilemediğinde kullanılır: yeni sahne de öncekinin son karesinden sürer.

Kare sayısı ve fps modele bağlıdır; model eğitildiği uzunluğun dışına çıkarılmaz:
  TI2V-5B  : 121 kare @24 fps, boyutlar 32'nin katı (VAE 16x + 2x yama)
  A14B     :  81 kare @16 fps, boyutlar 16'nın katı
İkisi de n+1 kare üretir; son kare diske yazılmaz, bir sonraki parçanın ilk karesidir. Böylece her
parça tam 5,000 sn'dir ve birleştirmede kare tekrarı olmaz.
"""
from __future__ import annotations

import argparse
import gc
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import NamedTuple

import otonom_dit_hiz
import otonom_hareket
import otonom_yuz
from otonom_kareler import CIZIM

VARSAYILAN_MODEL = "Wan-AI/Wan2.2-TI2V-5B-Diffusers"
LORA_KLASORLERI = ("/workspace/hf/loras", "/workspace/loras")
# Wan ekibinin kendi negatif promptu; metin kodlayıcı en iyi bunu tanıyor.
WAN_NEGATIF = (
    "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，"
    "丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的，形态畸形的肢体，手指融合，"
    "静止不动的画面，杂乱的背景，三条腿，背景人很多，倒着走"
)


# Wan'ın kendi değeri. encode_prompt'un varsayılanı (226) uzun promptun sonunu, yani görsel stili sessizce kesiyordu.
METIN_SINIRI = 512


class Profil(NamedTuple):
    fps: int
    kare: int
    kat: int
    adim: int
    cfg: float
    cfg_2: float | None


PROFIL_5B = Profil(fps=24, kare=121, kat=32, adim=30, cfg=5.0, cfg_2=None)
PROFIL_A14B = Profil(fps=16, kare=81, kat=16, adim=30, cfg=4.0, cfg_2=3.0)


def model_profili(model_id: str) -> Profil:
    return PROFIL_5B if "5b" in model_id.lower() else PROFIL_A14B


def boyutlar(cozunurluk: str, dikey: bool, kat: int) -> tuple[int, int]:
    """Üretim boyutu (en, boy); modelin istediği katlara aşağı yuvarlanır."""
    uzun, kisa = (832, 480) if "480" in cozunurluk else (1280, 720)
    uzun, kisa = uzun // kat * kat, kisa // kat * kat
    return (kisa, uzun) if dikey else (uzun, kisa)


def kirpma_kutusu(w: int, h: int) -> tuple[int, int, int, int]:
    """Kareyi bozmadan tam 16:9 (9:16) yapan ortalanmış (x, y, w, h). 1280x704 -> 1248x702."""
    uzun, kisa = max(w, h), min(w, h)
    k = min(uzun // 32, kisa // 18) * 2
    cw, ch = (16 * k, 9 * k) if w >= h else (9 * k, 16 * k)
    return (w - cw) // 2, (h - ch) // 2, cw, ch


def sahnelere_ayir(metin: str) -> list[str]:
    return [s.strip() for s in metin.split("|||") if s.strip()] or [metin.strip()]


def parca_sahneleri(sahne: int, adet: int) -> list[int]:
    """Her parçanın sahne numarası; sayı tutmazsa sahneler sırayla yayılır (2 sahne, 3 parça: 0 0 1)."""
    return [i * sahne // adet for i in range(adet)]


def parca_promptlari(metin: str, adet: int) -> list[str]:
    sahneler = sahnelere_ayir(metin)
    return [sahneler[j] for j in parca_sahneleri(len(sahneler), adet)]


def cekim_gruplari(promptlar: list[str]) -> list[int]:
    """Kesintisiz çekim numarası: ardışık aynı prompt aynı çekimdir ve aynı GPU'da sırayla üretilir."""
    no = [0]
    for i in range(1, len(promptlar)):
        no.append(no[-1] + (promptlar[i] != promptlar[i - 1]))
    return no


def on_oku(model_id: str, hf_home: str | None = None) -> int:
    """Modelin dosyalarını önbelleğe alır; dosya sayısını döndürür."""
    kok = os.path.join(hf_home or os.environ.get("HF_HOME", "/workspace/hf"), "hub", "models--" + model_id.replace("/", "--"))
    return dosyalari_oku(sorted({os.path.realpath(y) for tur in ("safetensors", "gguf") for y in glob.glob(f"{kok}/snapshots/*/**/*.{tur}", recursive=True)}))


def dosyalari_oku(dosyalar: list[str]) -> int:
    """Dosyaları paralel okuyup işletim sistemi önbelleğine alır; yalnız okur, üretilen görüntüye etkisi yoktur. Ağ diski tek okuyucuya
    0,6, sekiz okuyucuya 2,5 GB/sn veriyor (24 Aralık ölçümü); model dosyaları kendiliğinden tek okuyucuyla açılır."""
    dilim = 256 << 20

    def oku(is_: tuple[str, int]) -> None:
        with open(is_[0], "rb", buffering=0) as f:
            f.seek(is_[1])
            tampon, kalan = bytearray(16 << 20), dilim
            while kalan > 0 and (n := f.readinto(tampon)):
                kalan -= n

    try:
        isler = [(y, bas) for y in dosyalar for bas in range(0, os.path.getsize(y), dilim)]
        with ThreadPoolExecutor(8) as havuz:
            list(havuz.map(oku, isler))
        return len(dosyalar)
    except OSError as exc:
        print(f"[otonom_render] ön okuma yarım kaldı: {exc}", flush=True)
        return 0


def lora_ciftini_bul(klasorler=LORA_KLASORLERI) -> tuple[str, str] | None:
    """A14B T2V için (yüksek gürültü, düşük gürültü) LightX2V LoRA dosyaları."""
    ayar = os.environ.get("MERT_WAN_LORA", "").strip()
    if ayar:
        yollar = [y.strip() for y in ayar.split(",")]
        return (yollar[0], yollar[1]) if len(yollar) == 2 and all(map(os.path.isfile, yollar)) else None
    yuksek, dusuk = [], []
    for k in klasorler:
        for yol in sorted(Path(k).rglob("*.safetensors")) if os.path.isdir(k) else []:
            ad = str(yol).lower()
            if "t2v" in ad and "2.2" in ad:
                if "high" in ad:
                    yuksek.append(str(yol))
                elif "low" in ad:
                    dusuk.append(str(yol))
    return (yuksek[-1], dusuk[-1]) if yuksek and dusuk else None


def loralari_tak(pipe, cift: tuple[str, str]) -> None:
    """A14B iki uzmanlıdır: her LoRA kendi uzmanına takılır (tek dosyayı ikisine takmak yanlıştır)."""
    for yol, ad, ikinci in ((cift[0], "yuksek", False), (cift[1], "dusuk", True)):
        pipe.load_lora_weights(os.path.dirname(yol), weight_name=os.path.basename(yol), adapter_name=ad,
                               load_into_transformer_2=ikinci)
    pipe.set_adapters(["yuksek", "dusuk"], adapter_weights=[1.0, 1.0])


def hizli_dikkat(pipe, cihaz: str = "cuda") -> str:
    """Kartta gerçekten çalışan ilk hızlı dikkat çekirdeği. Ağ diskindeki SageAttention 2 yalnız A40 için derlidir (hiz_kurulum.sh): H100'de
    sorunsuz yüklenir ama ilk çağrısında düşer. Bu yüzden önce küçük bir denemeden geçer; düşen çekirdek bırakılır, düz yolla çizilir."""
    import torch

    for ad, paket in (("sage", "sageattention"), ("flash", "flash_attn")):
        try:
            __import__(paket)
            from diffusers.models.attention_dispatch import dispatch_attention_fn

            for tr in (pipe.transformer, getattr(pipe, "transformer_2", None)):
                if tr is not None:
                    tr.set_attention_backend(ad)
            q = torch.randn(1, 256, 2, 128, dtype=torch.bfloat16, device=cihaz)
            if not torch.isfinite(dispatch_attention_fn(q, q, q, backend=ad)).all():
                raise RuntimeError("deneme sonucu bozuk")
            return paket
        except Exception as exc:
            print(f"[otonom_render] {paket} kullanılamadı: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
            for tr in (pipe.transformer, getattr(pipe, "transformer_2", None)):
                if tr is not None and hasattr(tr, "reset_attention_backend"):
                    tr.reset_attention_backend()
    return "sdpa"


def promptlari_kodla(pipe, promptlar: list[str], negatif: str, cfg: float, cihaz) -> dict:
    """Her FARKLI promptu bir kez kodlar: {prompt: (pozitif, negatif | None)}."""
    import torch

    sonuc: dict = {}
    neg = None
    with torch.inference_mode():
        for p in dict.fromkeys(promptlar):
            poz, n = pipe.encode_prompt(prompt=p, negative_prompt=negatif,
                                        do_classifier_free_guidance=cfg > 1.0 and neg is None, device=cihaz,
                                        max_sequence_length=METIN_SINIRI)
            if poz[0, -1].any():        # kısa metnin sonu sıfırla doldurulur; son sıra doluysa metin sınıra dayanmıştır
                print(f"[otonom_render] UYARI: prompt {METIN_SINIRI} token sınırında, sonu kesilmiş olabilir: ...{p[-60:]}", flush=True)
            neg = n if n is not None else neg
            sonuc[p] = (poz, neg)
    return sonuc


def video_yaz(kareler, yol: str, fps: int) -> None:
    """Kareleri 16:9 kırpıp neredeyse kayıpsız yazar. Dosya ancak tamamlanınca yerine konur."""
    import numpy as np

    kareler = np.asarray(kareler)
    if kareler.dtype != np.uint8:
        kareler = (np.clip(kareler, 0, 1) * 255).round().astype(np.uint8)
    h, w = kareler.shape[1:3]
    x, y, cw, ch = kirpma_kutusu(w, h)
    kareler = kareler[:, y:y + ch, x:x + cw]
    gecici = yol + ".yarim.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{cw}x{ch}", "-r", str(fps),
         "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "fast",
         "-crf", "10", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
         "-color_trc", "bt709", gecici],
        input=np.ascontiguousarray(kareler).tobytes(), check=True,
    )
    os.replace(gecici, yol)


def ilerleme_bildir(yazi: str) -> None:
    """Telegram'daki tek ilerleme mesajını günceller; hata üretimi asla durdurmaz."""
    anahtar, is_id = os.environ.get("RUNPOD_API_KEY", "").strip(), os.environ.get("MERT_IS_ID", "").strip()
    if not (anahtar and is_id):
        return
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    veri = {"ilerleme": {"is_id": is_id, "baslik": os.environ.get("MERT_IS_BASLIK", ""), "asama": yazi}}
    try:
        istek = urllib.request.Request(f"{kok}/kuyruk_api/done", data=json.dumps(veri).encode(), method="POST", headers={
            "Content-Type": "application/json", "User-Agent": "MertEngineRender/1.0", "x-mert-key": anahtar})
        urllib.request.urlopen(istek, timeout=8).close()
    except Exception as exc:
        print(f"[otonom_render] ilerleme gönderilemedi: {type(exc).__name__}", flush=True)


def boru_hatti_yukle(model_id: str):
    import torch
    from diffusers import AutoencoderKLWan, WanPipeline

    # VAE float32: bf16'da kod çözme bantlanma ve renk kayması üretiyor (Wan'ın kendi örneği de fp32).
    vae = AutoencoderKLWan.from_pretrained(model_id, subfolder="vae", torch_dtype=torch.float32)
    return WanPipeline.from_pretrained(model_id, vae=vae, torch_dtype=torch.bfloat16)


def karti_bekle(en_cok: float = 900, ara: float = 5) -> None:
    """Aynı karttaki başka süreç (anlatım sesi) bitene kadar bekler."""
    import torch

    bitis = time.time() + en_cok
    while time.time() < bitis:
        bos, toplam = torch.cuda.mem_get_info()
        if toplam - bos - torch.cuda.memory_reserved() < 2 * 1024 ** 3:     # kalan: CUDA'nın kendi payı
            return
        time.sleep(ara)


def karosuz_coz(vae) -> None:
    """Kareyi bütün olarak çözer. Karolu çözme örtüşen parçaları iki kez hesaplar ve yaklaşık birleştirir: aynı latentte
    aslına daha uzak ve daha yavaştır (PSNR 29,89 / 29,98 dB). Bellek yetmezse karttaki ses süreci beklenir ve aynı latent yeniden denenir; karolu çözme son çaredir."""
    import torch

    asil = vae.decode

    def coz(z, *a, **k):
        if not vae.use_tiling:
            for sonraki in ("kart boşalınca yeniden deneniyor", "karolu çözülüyor"):
                try:
                    return asil(z, *a, **k)
                except torch.cuda.OutOfMemoryError:
                    print(f"[otonom_render] UYARI: bellek bütün kareye yetmedi, {sonraki}", flush=True)
                vae.clear_cache()
                torch.cuda.empty_cache()
                if "yeniden" in sonraki:
                    karti_bekle()
            vae.enable_tiling()
        return asil(z, *a, **k)

    vae.decode = coz


# Wan, jilet gibi keskin ve donuk bir ilk kare görünce onu ağır çekimin karesi sayıp videoyu yavaş sürdürüyor. Hareketin hızı
# çizimin ilk adımlarında kararlaşır: o adımlarda ilk kare yumuşatılmış, sonrakilerde asıl keskin hâliyle verilir (ALG
# yöntemi). Süre ve adım sayısı değişmez. 24 Aralık 2026, aynı kare ve metinle 30 adım: koşan adam yaklaşık 1,5 kat hızlandı, yüzü
# ve giysisi aynı kaldı, görüntü hızlı anlarda biraz yumuşadı; animede uzanan kadının arka planı ve kolu değişti, üstelik yöntemsiz
# hâli zaten doğal hızdaydı. Bu yüzden yalnız gerçekçi görüntüde koşan insana uygulanır.
YUMUSAK_PAY, YUMUSAK_KAT = 0.1, 2.5
_YONE = r"(?:across|along|through|toward\w*|down|up|out|past|after|away|forward|for|into|to|back)"
_KOSU = (r"(?:(?:runs?|sprints?|dash(?:es)?|jogs?)\b(?!\s+(?:the|an?|his|her|their)\b(?!\s+(?:length|last|final)\b))"
         rf"|(?:races?|bolts?|charges?)\s+{_YONE}\b|chases?\b|breaks? into a (?:run|sprint)\b"
         r"|(?:is|are|keeps?|starts?)\s+(?:\w+ly\s+)?(?:running|sprinting|dashing|jogging)\b)")
# Özne: "He", "The old postman", "The woman in red"; "The man's dog" değil. Fiille arasında yalnız niteleme, zarf ya da "... and" olabilir
_KISI = (r"(?:he|she|they|(?:(?:the|an?|one|two|three|another)\s+)?(?:(?!(?:the|an?|his|her|its|their|and|or|as|to|of|in|on|at|by|with|\w+ing)\b)[\w'’-]+,?\s+){0,4}?"
         r"(?:\w*(?:man|woman|men|women)|children|people|couple|princess|witch|(?:\w*(?:boy|girl)|child|kid|son|daughter|brother|sister|friend|twin|person|guy|lady|ladies|teenager|"
         r"father|mother|grandfather|grandmother|\w*keeper|worker|soldier|knight|king|queen|prince|astronaut|captain|sailor|pilot|doctor|nurse|chef|farmer|detective|explorer|"
         r"scientist|wizard|engineer|teacher|student|mechanic|electrician|technician|baker|driver|guard|artist|musician|builder|carpenter|writer|courier|officer|firefighter|"
         r"programmer|waiter|waitress|watchmaker|librarian|miner|diver|runner|athlete|thief|hero|heroine)s?))\b(?!['’])")


def insan_yapiyor(metin: str, fiil: str) -> bool:
    """Wan metninin ilk cümlesinde işi (fiil deseni) yapan bir insan mı? Koşan suysa, köpekse ya da trense hayır."""
    h = otonom_hareket
    adlar = [re.escape(m[1]) + r"\b" for m in re.finditer(r"\b([A-ZÇĞİÖŞÜ]\w+) is an? ([^.]*)", metin) if h._INSAN.search(m[2])]     # "Selin is a young woman"
    ozne = "(?:" + "|".join([_KISI, *adlar]) + ")"
    ilk = h._YAN.split(h._SAHTE_HIZ.sub(" ", (h._cumleler(metin) or [""])[0]))[0]
    return bool(re.match(rf"(?:[^,]*,\s*|(?:suddenly|then|now|finally)\s+)?{ozne}(?:\s+(?:in|with|from|wearing|carrying|holding)\b[^,]*?|,[^,]*,|[^,]*,?\s(?:and|then))?(?:\s+(?:\w+ly|then|now|still))?\s+(?:{fiil})",
                         ilk, re.I))


def kosuyor(metin: str) -> bool:
    """İlk cümlede gerçekçi bir insan koşuyor mu? Plan yakınsa veya görüntü çizimse hayır."""
    return not (CIZIM.search(metin) or re.search(r"\bclose-up", metin, re.I)) and insan_yapiyor(metin, _KOSU)


def ilk_kare_yumusatici(transformer) -> dict:
    """transformer'a takılır; dönen sözlükteki "adim" sayısı kadar adımda ilk karenin ince ayrıntısını modelden saklar."""
    import torch.nn.functional as F

    durum = {"adim": 0}

    def once(_modul, args, kw):
        if durum["adim"] <= 0:
            return None
        h = kw["hidden_states"].clone()
        z = h[:, :, 0].float()
        kucuk = F.interpolate(z, size=[max(1, round(n / YUMUSAK_KAT)) for n in z.shape[-2:]], mode="bilinear", antialias=True)
        h[:, :, 0] = F.interpolate(kucuk, size=z.shape[-2:], mode="bilinear").to(h.dtype)
        return args, {**kw, "hidden_states": h}

    transformer.register_forward_pre_hook(once, with_kwargs=True)
    return durum


def ilk_kare(i: int, promptlar, yollar, kareler_ilk, zincir: bool) -> tuple[str | None, str]:
    """(parçanın başlayacağı resim, açıklama). Aynı çekimin devamı > sahnenin kendi karesi > zincir > metin."""
    son = yollar[i - 1] + ".son.png" if i else ""
    if i and promptlar[i - 1] == promptlar[i] and os.path.isfile(son):
        return son, "devam"
    if kareler_ilk:
        return kareler_ilk[i], "ortak görselden"
    if zincir and i and os.path.isfile(son):
        return son, "önceki sahneden"
    return None, "metinden"


def uret(pipe, profil: Profil, promptlar: list[str], negatif: str, w: int, h: int, seed: int, yollar: list[str],
         adim: int, cfg: float, cfg_2: float | None, cihaz: str, kart_gb: float, kareler_ilk: list[str] | None = None,
         zincir: bool = False, pay: tuple[int, int] = (0, 1), yuz: str = "") -> None:
    """Eksik parçaları üretir; diskte tamamlanmış parça varsa atlar (yeniden denemede baştan başlamaz).

    kareler_ilk: parça başına sahnenin ilk karesi. pay (i, n): yalnız i'inci GPU'ya düşen çekimler üretilir.
    yuz: yakın yüz metni; doluysa hareket sırasında eriyen yüzler onarılır (otonom_yuz)."""
    import torch
    from diffusers import WanImageToVideoPipeline
    from PIL import Image

    cekim = cekim_gruplari(promptlar)
    benim = [i for i in range(len(yollar)) if cekim[i] % pay[1] == pay[0]]
    if all(os.path.isfile(yollar[i]) for i in benim):
        return
    devam_edebilir = bool(getattr(pipe.config, "expand_timesteps", False))
    yerlesik = cihaz == "cpu" or (devam_edebilir and kart_gb >= 40)
    if yerlesik:
        pipe.text_encoder.to(cihaz)
    else:
        pipe.enable_model_cpu_offload()
    yuz = yuz if yerlesik and devam_edebilir else ""
    kodlar = promptlari_kodla(pipe, [*promptlar, *([yuz] if yuz else [])], negatif, cfg, cihaz)
    if yerlesik:
        pipe.text_encoder = None        # T5 (~11 GB) artık gereksiz
        gc.collect()
        if cihaz == "cuda":
            torch.cuda.empty_cache()
        pipe.to(cihaz)
        if devam_edebilir:
            print(f"[otonom_render] çizim hız eki: {'açık' if otonom_dit_hiz.hizlandir(getattr(pipe, 'transformer', None)) else 'kapalı'}", flush=True)
    i2v = None
    if devam_edebilir:
        try:
            i2v = WanImageToVideoPipeline(**pipe.components, expand_timesteps=True)
            i2v.set_progress_bar_config(disable=True)
            yumusak = ilk_kare_yumusatici(i2v.transformer)
        except TypeError as exc:        # eski diffusers: parçalar bağımsız üretilir, iş düşmez
            print(f"[otonom_render] UYARI: sahne devamı kapalı, diffusers güncel değil: {exc}", flush=True)
    if i2v is None and (kareler_ilk or zincir):
        print("[otonom_render] UYARI: bu model ilk kareden başlayamıyor, sahneler yalnız metinden üretiliyor", flush=True)
    pipe.set_progress_bar_config(disable=True)

    t0, uretilen, kalan = time.time(), 0, sum(not os.path.isfile(yollar[i]) for i in benim)
    # Dosya yazımı arka planda: GPU sıradaki parçaya hemen başlar. Tek işçi, sıra ve içerik değişmez.
    with ThreadPoolExecutor(1) as yazici:
        bekleyen = []
        for i in benim:
            prompt, yol = promptlar[i], yollar[i]
            if os.path.isfile(yol):
                print(f"[otonom_render] Parça {i + 1}/{len(yollar)} hazır, atlandı", flush=True)
                continue
            poz, neg = kodlar[prompt]
            kw = dict(prompt_embeds=poz, negative_prompt_embeds=neg, height=h, width=w, num_frames=profil.kare,
                      num_inference_steps=adim, guidance_scale=cfg,
                      generator=torch.Generator(device=cihaz).manual_seed(seed + i))
            if cfg_2 is not None and getattr(pipe.config, "boundary_ratio", None) is not None:
                kw["guidance_scale_2"] = cfg_2
            baslangic, tur = ilk_kare(i, promptlar, yollar, kareler_ilk, zincir) if i2v is not None else (None, "metinden")
            with torch.inference_mode():
                if baslangic:
                    # Süren sahnenin son karesinde hareket zaten var: orası yumuşatılırsa dikiş görünür
                    yumusak["adim"] = max(1, round(YUMUSAK_PAY * adim)) if tur != "devam" and kosuyor(prompt) else 0

                    def adim_bitti(_pipe, _no, _t, geri):
                        yumusak["adim"] -= 1
                        return geri
                    kareler = i2v(image=Image.open(baslangic).convert("RGB"), callback_on_step_end=adim_bitti, **kw).frames[0]
                else:
                    kareler = pipe(**kw).frames[0]
            if len(kareler) != profil.kare:
                raise RuntimeError(f"{profil.kare} kare beklenirken {len(kareler)} kare üretildi")
            if yuz:
                if os.environ.get("MERT_YUZ_ONCESI"):       # kalite_kiyas: aynı çizimin onarımsız hâli de saklanır
                    video_yaz(kareler[:-1], os.path.join(os.environ["MERT_YUZ_ONCESI"], f"{i:02d}.mp4"), profil.fps)
                kareler, durum = otonom_yuz.onar(pipe, kareler, kodlar[yuz], seed + i, cihaz)
                print(f"[otonom_render] Parça {i + 1} yüz: {durum}", flush=True)
            # Son kare KIRPILMADAN saklanır: devam parçası modelin ürettiği kadrajla başlamalı.
            son = kareler[-1]
            Image.fromarray(son if son.dtype == "uint8" else (son.clip(0, 1) * 255).round().astype("uint8")).save(yol + ".son.png")
            for b in bekleyen:
                b.result()              # yazım hatası sessizce yutulmaz
            bekleyen = [yazici.submit(video_yaz, kareler[:-1], yol, profil.fps)]
            uretilen += 1
            eta = (time.time() - t0) / uretilen * (kalan - uretilen) / 60
            print(f"[otonom_render] Parça {i + 1}/{len(yollar)} tamam ({tur})", flush=True)
            ilerleme_bildir(f"1/2 Görüntü: parça {i + 1}/{len(yollar)} bitti" + (f", ~{eta:.0f} dk kaldı" if eta >= 1 else ""))
        for b in bekleyen:
            b.result()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt", required=True)
    p.add_argument("--negative", default="")
    p.add_argument("--resolution", default="720p")
    p.add_argument("--chunks", type=int, default=1)
    p.add_argument("--dikey", action="store_true")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out-dir", default="/workspace/outputs")
    p.add_argument("--etiket", default="", help="Aynı etiket + aynı ayarlar: yarım kalan iş kaldığı parçadan sürer")
    p.add_argument("--model", default="")
    p.add_argument("--kareler", default="", help="otonom_kareler çıktısı (JSON): sahne başına ilk kare")
    p.add_argument("--zincir", action="store_true", help="Kare yoksa yeni sahneyi öncekinin son karesinden sürdür")
    p.add_argument("--pay", default="0/1", help="i/n: n GPU'dan i'incisinin payı")
    p.add_argument("--liste", default="", help="Biten parçaların yolları bu JSON dosyasına yazılır")
    a = p.parse_args()

    model_id = (a.model or os.environ.get("MERT_WAN_MODEL", "")).strip() or VARSAYILAN_MODEL
    profil = model_profili(model_id)
    w, h = boyutlar(a.resolution, a.dikey, profil.kat)
    promptlar = parca_promptlari(a.prompt, max(1, a.chunks))
    negatif = "，".join(x for x in (WAN_NEGATIF, otonom_hareket.NEGATIF, a.negative.strip()) if x)
    lora = lora_ciftini_bul() if profil is PROFIL_A14B else None

    adim = int(os.environ.get("MERT_WAN_STEPS") or (8 if lora else profil.adim))
    cfg = float(os.environ.get("MERT_WAN_CFG") or (1.0 if lora else profil.cfg))
    cfg_2 = cfg if lora else profil.cfg_2

    yuz = otonom_yuz.yuz_metni(promptlar) if otonom_yuz.acik() else ""
    kareler_ilk = None
    if a.kareler:
        with open(a.kareler, encoding="utf-8") as f:
            sahne_kareleri = json.load(f)["kareler"]
        kareler_ilk = [sahne_kareleri[j] for j in parca_sahneleri(len(sahnelere_ayir(a.prompt)), len(promptlar))]
    metin = otonom_hareket.hareket_metni(promptlar, bool(kareler_ilk))      # görünüm ilk karede varsa Wan'a kısa eylem metni gider
    promptlar = [metin[p] for p in promptlar]
    kaynak = [hashlib.sha1(Path(k).read_bytes()).hexdigest() for k in kareler_ilk] if kareler_ilk else a.zincir
    ozet = hashlib.sha1(json.dumps([model_id, promptlar, negatif, w, h, a.seed, adim, cfg, kaynak, YUMUSAK_PAY, YUMUSAK_KAT,
                                   *([yuz] if yuz else [])]).encode()).hexdigest()[:8]
    os.makedirs(a.out_dir, exist_ok=True)
    kok = f"otonom_chunk_{a.etiket or int(time.time())}_{ozet}"
    yollar = [os.path.abspath(os.path.join(a.out_dir, f"{kok}_{i:02d}.mp4")) for i in range(len(promptlar))]

    import torch

    if not torch.cuda.is_available():
        print("[otonom_render] CUDA yok: GPU görünmüyor, üretim başlatılmadı", file=sys.stderr)
        return 3
    torch.backends.cuda.matmul.allow_tf32 = True
    kart_gb = torch.cuda.get_device_properties(0).total_memory / 1024 ** 3

    t0 = time.time()
    print(f"[otonom_render] {model_id} | {w}x{h} | {len(promptlar)}x{profil.kare} kare @{profil.fps} | "
          f"adım={adim} cfg={cfg} lora={'açık' if lora else 'yok'}", flush=True)
    pipe = boru_hatti_yukle(model_id)
    if lora:
        loralari_tak(pipe, lora)
    karosuz_coz(pipe.vae)
    dikkat = hizli_dikkat(pipe)
    yukleme = time.time() - t0
    uret(pipe, profil, promptlar, negatif, w, h, a.seed, yollar, adim, cfg, cfg_2, "cuda", kart_gb,
         kareler_ilk, a.zincir, tuple(map(int, a.pay.split("/"))), yuz)
    tepe = torch.cuda.max_memory_allocated() / 1024 ** 3
    print(f"[otonom_render] ÖZET: yükleme={yukleme:.0f}s üretim={time.time() - t0 - yukleme:.0f}s dikkat={dikkat} tepe_vram={tepe:.1f}GB ayrılan={torch.cuda.max_memory_reserved() / 1024 ** 3:.1f}GB")
    if a.liste:
        with open(a.liste, "w", encoding="utf-8") as f:
            json.dump(yollar, f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
