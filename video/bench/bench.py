#!/usr/bin/env python3
"""Hız + VRAM ölçümü (benchmark). Takımın her hız/kalite değişikliği aynı koşullarda ölçülsün diye.

Sabit iş yükü: 3 prompt (doğa, insan yüzü, hızlı hareket), seed 42, 720p (1280x720), 81 kare, 4 adım
(lightx2v LoRA). Model BİR kez yüklenir, sonra sırayla üretilir:
  1) doga  (soğuk: ilk üretim, torch.compile / önbellek ısınması dahil)
  2) doga  (sıcak: aynı iş tekrar; gerçek hız + tekrarlanabilirlik kontrolü)
  3) yuz, 4) hareket
Her üretim için: metin kodlama, denoise (adım adım), VAE çözme, kaydetme süreleri,
torch.cuda.max_memory_allocated / max_memory_reserved ve nvidia-smi tepe bellek.

Örnekler (pod'da, source /workspace/video/ortam.sh sonrası):
  bench --etiket temel                               # mevcut varsayılan: model offload + sdpa
  bench --etiket sage --attn sage
  bench --etiket offloadsiz --offload none
  bench --etiket grup --offload group
  bench --etiket gpu --offload gpu --vae bf16          # hizlandir.py (PR #15) yerleşimi + bf16 VAE
  bench --etiket deneme --eklenti benim_hizlandirmam.py   # dosyadaki uygula(pipe, args) çağrılır
  bench --dry-run                                     # GPU'suz: sahte pipeline ile akış testi (CI)
Sonra:  python bench/rapor.py   -> bench/sonuclar/rapor.html (yan yana videolar + tablo)

Çıktılar: bench/sonuclar/<etiket>_<zaman>/ altında sonuc.json, sonuc.csv ve mp4'ler;
ayrıca bench/sonuclar/ozet.csv dosyasına her üretim bir satır eklenir.
Süre sınırı: --sure-siniri-dk (varsayılan 25). Sınır bir üretimin ortasında dolarsa üretim adım arasında kesilir
("kesildi: k/N adım", o ana kadarki adım süreleri ve tahmini_toplam_sn kaydedilir); sıradaki üretim aşacaksa atlanır.
"""
import argparse
import csv
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import threading
import time
import traceback
from types import SimpleNamespace

BURASI = os.path.dirname(os.path.abspath(__file__))
VIDEO_DIR = os.path.dirname(BURASI)  # generate.py burada (depo: video/, pod: /workspace/video)
sys.path.insert(0, VIDEO_DIR)

# Değiştirmeyin: değişirse eski ölçümlerle karşılaştırma anlamsızlaşır. Yeni set gerekirse SURUM'u artırın.
SURUM = 2  # 2: 720p (en düşük çözünürlük 720p oldu); 1: 832x480
SEED = 42
PROMPTLAR = [
    {"id": "doga", "prompt": "Slow aerial drone shot over a misty pine forest at sunrise, golden light rays through "
                             "the fog, a river winding through the valley, cinematic, highly detailed"},
    {"id": "yuz", "prompt": "Close-up portrait of a middle-aged woman with freckles smiling softly at the camera, "
                            "natural window light, shallow depth of field, realistic skin texture, subtle head movement"},
    {"id": "hareket", "prompt": "A red sports car drifting fast around a corner on a wet city street at night, water "
                                "spraying from the tires, neon reflections, dynamic tracking shot, motion blur"},
]
# --prompt-kaynagi ham/gelistir için aynı sahnelerin kısa Türkçe fikirleri (prompt geliştirici önce/sonra)
FIKIRLER = {"doga": "gün doğarken sisli çam ormanı ve vadide kıvrılan nehir, havadan çekim",
            "yuz": "pencere ışığında kameraya gülümseyen çilli orta yaşlı kadın, yakın çekim",
            "hareket": "gece ıslak şehir sokağında hızla drift atan kırmızı spor araba"}


def promptlari_hazirla(kaynak):
    if kaynak == "sabit":
        return PROMPTLAR
    if kaynak == "ham":
        return [dict(id=i, prompt=FIKIRLER[i]) for i in FIKIRLER]
    from prompt_gelistir import gelistir  # PR #18: video/prompt_gelistir.py

    sonuc = []
    for i, fikir in FIKIRLER.items():
        g = gelistir(fikir)
        sonuc.append(dict(id=i, prompt=g["prompt"], fikir=fikir, yontem=g.get("yontem")))  # opus-mt mi sözlük mü
    return sonuc


# (prompt id, tur): ilk üretim soğuk, aynı prompt tekrar sıcak
SIRA = [("doga", "soguk"), ("doga", "sicak"), ("yuz", "normal"), ("hareket", "normal")]

ALANLAR = ["etiket", "zaman", "kod", "gpu", "model", "offload", "attn", "vae", "karo", "derle", "eklenti", "cozunurluk", "kare",
           "adim", "sira", "prompt_id", "tur", "yukleme_sn", "toplam_sn", "metin_kodlama_sn", "denoise_sn",
           "ilk_adim_sn", "medyan_adim_sn", "vae_cozme_sn", "diger_sn", "kaydetme_sn", "tepe_ayrilmis_gb",
           "tepe_rezerve_gb", "smi_tepe_gb", "tahmini_toplam_sn", "cikti", "durum"]

try:
    import torch
except Exception:  # dry-run CI'da torch olmadan da çalışır
    torch = None


def cuda():
    return torch is not None and torch.cuda.is_available()


def senk():
    if cuda():
        torch.cuda.synchronize()


def tepe_sifirla():
    if cuda():
        torch.cuda.reset_peak_memory_stats()


def tepe():
    if not cuda():
        return None, None
    g = 1024 ** 3
    return round(torch.cuda.max_memory_allocated() / g, 2), round(torch.cuda.max_memory_reserved() / g, 2)


class SmiOrnekleyici(threading.Thread):
    """nvidia-smi ile 0,5 sn'de bir kartın toplam kullanılan belleğini örnekler (offload ve CUDA bağlamı dahil)."""

    def __init__(self):
        super().__init__(daemon=True)
        self.dur = threading.Event()
        self.kilit = threading.Lock()
        self.pencere = 0
        self.calisiyor = True

    def run(self):
        while not self.dur.is_set():
            try:
                r = subprocess.run(["nvidia-smi", "--query-gpu=memory.used", "--format=csv,noheader,nounits", "-i", "0"],
                                   capture_output=True, text=True, timeout=5)
                mb = int(r.stdout.strip().splitlines()[0])
            except Exception:
                self.calisiyor = False
                return
            with self.kilit:
                self.pencere = max(self.pencere, mb)
            self.dur.wait(0.5)

    def al_ve_sifirla(self):
        with self.kilit:
            v, self.pencere = self.pencere, 0
        return round(v / 1024, 2) if (self.calisiyor and v) else None


def kod_surumu():
    try:
        return subprocess.run(["git", "-C", VIDEO_DIR, "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, timeout=5, check=True).stdout.strip()
    except Exception:  # pod'da dosyalar curl ile gelir, git yok: generate.py özeti
        try:
            with open(os.path.join(VIDEO_DIR, "generate.py"), "rb") as f:
                return "gen-" + hashlib.sha256(f.read()).hexdigest()[:10]
        except OSError:
            return "?"


def surumler():
    s = {"python": platform.python_version()}
    for m in ("torch", "diffusers", "transformers", "accelerate", "sageattention", "numpy"):
        try:
            s[m] = __import__(m).__version__
        except Exception:
            s[m] = None
    if cuda():
        s["cuda"] = torch.version.cuda
    return s


# ---------------------------------------------------------------- pipeline kurulumu
def on_kontrol(a):
    """İstenen hızlandırmaların ön koşulları model yüklenmeden ÖNCE: eksikse GPU parası boşa gitmesin."""
    from diffusers import ModelMixin

    eksik = []
    if a.attn == "sage":
        try:
            import sageattention  # noqa: F401
        except Exception as e:
            eksik.append(f"--attn sage: sageattention içe aktarılamadı ({e})")
        if not hasattr(ModelMixin, "set_attention_backend"):
            eksik.append("--attn sage: diffusers'ta set_attention_backend yok (diffusers güncellenmeli)")
    if a.derle and not hasattr(ModelMixin, "compile_repeated_blocks"):
        eksik.append("--derle: diffusers'ta compile_repeated_blocks yok")
    if a.offload == "group":
        try:
            from diffusers.hooks import apply_group_offloading  # noqa: F401
        except Exception as e:
            eksik.append(f"--offload group: diffusers.hooks.apply_group_offloading yok ({e})")
    if a.offload == "gpu" or a.vae == "hizli":
        try:
            import hizlandir  # noqa: F401  (PR #15: video/hizlandir.py)
        except Exception as e:
            eksik.append(f"--offload gpu / --vae hizli: hizlandir.py içe aktarılamadı ({e})")
    if a.prompt_kaynagi == "gelistir":
        try:
            import prompt_gelistir  # noqa: F401
        except Exception as e:
            eksik.append(f"--prompt-kaynagi gelistir: prompt_gelistir.py içe aktarılamadı ({e})")
    if a.eklenti and not os.path.isfile(a.eklenti):
        eksik.append(f"--eklenti: dosya yok ({a.eklenti})")
    return eksik


def gercek_pipeline(a):
    import generate as G
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

    dtype = G.half_dtype()
    a.model_yolu = G.MODELS[a.model]  # yerel bf16 kopya mı HF deposu mu: yükleme süresini etkiler
    if a.model in ("wan14b", "wan1.3b"):
        mid = G.MODELS[a.model]
        vae = AutoencoderKLWan.from_pretrained(mid, subfolder="vae", torch_dtype=torch.float32)
        pipe = WanPipeline.from_pretrained(mid, vae=vae, torch_dtype=dtype)
    else:
        pipe = G.build_wan_pipe(a.model, SimpleNamespace(resolution="720p"), dtype)
    fast = a.adim <= 8
    if fast and not G.apply_fast_lora(pipe, a.model):
        raise SystemExit(f"[!] {a.adim} adım için lightx2v LoRA bulunamadı ({a.model}). LoRA olmadan 4 adım "
                         "anlamsız görüntü verir; ölçüm yapılmadı.")
    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=5.0 if fast else 3.0)

    if a.vae == "bf16":
        pipe.vae.to(torch.bfloat16)
    if a.offload == "gpu":  # hizlandir.py: dönüştürücü + VAE GPU'da, metin kodlayıcı yalnızca kodlarken GPU'ya
        import hizlandir

        hizlandir.yerlestir(pipe, "gpu")
    elif a.offload == "none":
        pipe.to("cuda")
    elif a.offload == "model":
        pipe.enable_model_cpu_offload()
    else:  # group: katman katman CPU<->GPU, ayrı CUDA akışıyla aktarım hesapla örtüşür
        from diffusers.hooks import apply_group_offloading

        gpu, cpu = torch.device("cuda"), torch.device("cpu")
        for ad in ("transformer", "transformer_2", "text_encoder"):
            m = getattr(pipe, ad, None)
            if m is not None:
                apply_group_offloading(m, onload_device=gpu, offload_device=cpu, offload_type="leaf_level",
                                       use_stream=True)
        pipe.vae.to(gpu)
    try:
        pipe.vae.enable_tiling() if a.karo == "acik" else pipe.vae.disable_tiling()
    except Exception:
        pass

    bloklar = [t for t in (getattr(pipe, "transformer", None), getattr(pipe, "transformer_2", None)) if t is not None]
    if a.attn == "sage":
        for t in bloklar:
            t.set_attention_backend("sage")
    if a.derle:
        for t in bloklar:
            t.compile_repeated_blocks(fullgraph=True)
    is22 = a.model.startswith("wan22")
    cfg = a.guidance or (1.0 if fast else 4.0 if is22 else 5.0)
    ek = {"guidance_scale_2": a.guidance or (1.0 if fast else 3.0)} if is22 else {}
    return pipe, cfg, ek, G.WAN_NEGATIVE


class SahtePipeline:
    """--dry-run: GPU/torch olmadan aynı ölçüm kodunu çalıştırır (adım callback'i, kodlama, VAE çözme)."""

    def __init__(self, a):
        import numpy as np

        self.np, self.a = np, a
        self.vae = SimpleNamespace(decode=self._decode)
        time.sleep(a.sahte_sn * 2)  # "yükleme"

    def encode_prompt(self, prompt, **_):
        time.sleep(self.a.sahte_sn)
        return sum(map(ord, prompt)) % 255

    def _decode(self, z, h, w, n):
        time.sleep(self.a.sahte_sn)
        np = self.np
        y, x = np.mgrid[0:h, 0:w]
        kareler = [np.stack([(x + 8 * i + z) % 256, (y + 4 * i) % 256, np.full_like(x, (z * 3 + i) % 256)], -1)
                   for i in range(n)]
        return np.stack(kareler).astype(np.uint8)

    def __call__(self, prompt, height, width, num_frames, num_inference_steps, callback_on_step_end, **_):
        z = self.encode_prompt(prompt)
        for i in range(num_inference_steps):
            time.sleep(self.a.sahte_sn)
            callback_on_step_end(self, i, None, {})
        return SimpleNamespace(frames=[self.vae.decode(z, height, width, num_frames)])


# ---------------------------------------------------------------- ölçüm
class SureAsimi(Exception):
    """Süre sınırı bir üretimin ortasında doldu: üretim adım arasında kesilir."""


def olcumlu(pipe, son_an):
    """encode_prompt ve vae.decode'u saran zamanlayıcılar; her üretimden önce sifirla() çağrılır."""
    o = {}

    def sifirla():
        o.clear()
        o.update(metin=0.0, vae=0.0, kod_bitis=None, adimlar=[])

    def sar(nesne, ad, anahtar):
        asil = getattr(nesne, ad)

        def sarili(*x, **k):
            senk()
            t = time.perf_counter()
            r = asil(*x, **k)
            senk()
            o[anahtar] += time.perf_counter() - t
            if anahtar == "metin":
                o["kod_bitis"] = time.perf_counter()
            return r

        setattr(nesne, ad, sarili)

    sar(pipe, "encode_prompt", "metin")
    sar(pipe.vae, "decode", "vae")

    def cb(_p, _i, _t, _k):
        senk()
        o["adimlar"].append(time.perf_counter())
        if o["adimlar"][-1] > son_an:
            raise SureAsimi()
        return {}

    sifirla()
    return o, sifirla, cb


def kaydet_mp4(kareler, yol, fps=16):
    import numpy as np

    k = np.asarray(kareler)
    if k.dtype != np.uint8:
        k = (np.clip(k, 0, 1) * 255).round().astype(np.uint8)
    n, h, w, _ = k.shape
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                          f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                          "-pix_fmt", "yuv420p", yol], stdin=subprocess.PIPE)
    p.communicate(np.ascontiguousarray(k).tobytes())
    if p.returncode:
        raise RuntimeError(f"ffmpeg mp4 yazamadı: {yol}")


def r3(x):
    return None if x is None else round(x, 3)


def main():
    p = argparse.ArgumentParser(description="Sabit iş yüküyle hız + VRAM ölçümü")
    p.add_argument("--etiket", default="", help="Bu denemenin adı (rapor sütun başlığı). Boş = ayarlardan üretilir")
    p.add_argument("--model", default="wan14b", choices=["wan14b", "wan1.3b", "wan22"])
    p.add_argument("--offload", default="model", choices=["model", "none", "group", "gpu"],
                   help="model = generate.py'nin bugünkü A40 davranışı (enable_model_cpu_offload); "
                        "gpu = hizlandir.yerlestir(pipe, 'gpu')")
    p.add_argument("--vae", default="tam", choices=["tam", "bf16", "hizli"],
                   help="tam = fp32 Wan VAE (bugünkü), bf16, hizli = LightTAE (hizlandir.py)")
    p.add_argument("--karo", default="acik", choices=["acik", "kapali"], help="VAE karolama (bugün açık)")
    p.add_argument("--attn", default="sdpa", choices=["sdpa", "sage"])
    p.add_argument("--derle", action="store_true", help="torch.compile (compile_repeated_blocks)")
    p.add_argument("--eklenti", default="", help="uygula(pipe, args) fonksiyonu olan .py; pipeline kurulduktan sonra çağrılır")
    p.add_argument("--adim", type=int, default=4)
    p.add_argument("--kare", type=int, default=81)
    p.add_argument("--guidance", type=float, default=0.0)
    p.add_argument("--prompt-kaynagi", default="sabit", choices=["sabit", "ham", "gelistir"],
                   help="sabit = hız ölçümü için sabit İngilizce promptlar; ham = kısa Türkçe fikir olduğu gibi; "
                        "gelistir = aynı fikir prompt_gelistir.py'den geçmiş (kalite önce/sonra)")
    p.add_argument("--tek", action="store_true", help="Sıcak tekrar yok: her prompt bir kez (doga soğuk, yuz, hareket)")
    p.add_argument("--prompt-sayisi", type=int, default=3, help="1-3: kısa deneme için azaltın")
    p.add_argument("--sure-siniri-dk", type=float, default=25.0, help="Toplam süre sınırı (yükleme dahil)")
    p.add_argument("--out", default=os.path.join(BURASI, "sonuclar"))
    p.add_argument("--dry-run", action="store_true", help="GPU'suz sahte pipeline (akış testi, CI)")
    p.add_argument("--sahte-sn", type=float, default=0.02, help="dry-run: her sahte adımın süresi")
    a = p.parse_args()
    if a.dry_run and a.kare == 81:
        a.kare = 9  # CI'da hızlı ve hafif

    t_bas = time.perf_counter()
    if a.dry_run and a.prompt_kaynagi == "gelistir":
        try:
            import prompt_gelistir  # noqa: F401
        except Exception as e:
            raise SystemExit(f"[!] prompt_gelistir.py yok ({e})")
    promptlar = promptlari_hazirla(a.prompt_kaynagi)
    zaman = time.strftime("%Y%m%d_%H%M%S")
    etiket = a.etiket or "_".join([a.model, a.offload, a.attn] + (["derle"] if a.derle else []) +
                                  ([f"vae{a.vae}"] if a.vae != "tam" else []) + (["karosuz"] if a.karo == "kapali" else []) +
                                  ([os.path.splitext(os.path.basename(a.eklenti))[0]] if a.eklenti else []) +
                                  ([a.prompt_kaynagi] if a.prompt_kaynagi != "sabit" else []) +
                                  (["dry"] if a.dry_run else []))
    klasor = os.path.join(a.out, f"{etiket}_{zaman}")
    os.makedirs(klasor, exist_ok=True)
    w, h, kare = 1280, 720, ((a.kare - 1) // 4) * 4 + 1

    if not a.dry_run and not cuda():
        raise SystemExit("[!] GPU yok. GPU'suz akış testi için: --dry-run")
    gpu = torch.cuda.get_device_name(0) if cuda() else "yok (dry-run)"
    meta = dict(surum=SURUM, etiket=etiket, zaman=zaman, kod=kod_surumu(), gpu=gpu, surumler=surumler(),
                ayarlar=vars(a), cozunurluk=f"{w}x{h}", kare=kare, seed=SEED, promptlar=promptlar)
    print(f"[i] {etiket} | GPU: {gpu} | kod: {meta['kod']} | {w}x{h} {kare} kare {a.adim} adım")

    if not a.dry_run:
        eksik = on_kontrol(a)
        if eksik:
            meta["yukleme_hatasi"] = "Ön kontrol (model yüklenmedi): " + " | ".join(eksik)
            with open(os.path.join(klasor, "sonuc.json"), "w", encoding="utf-8") as f:
                json.dump({"meta": meta, "uretimler": []}, f, ensure_ascii=False, indent=2)
            raise SystemExit("[!] " + meta["yukleme_hatasi"])

    smi = SmiOrnekleyici()
    if not a.dry_run:
        smi.start()
    ortak = dict(etiket=etiket, zaman=zaman, kod=meta["kod"], gpu=gpu, model=a.model, offload=a.offload, attn=a.attn, vae=a.vae, karo=a.karo,
                 derle=a.derle, eklenti=os.path.basename(a.eklenti), cozunurluk=f"{w}x{h}", kare=kare, adim=a.adim)
    satirlar = []

    def yaz():
        meta["toplam_oturum_sn"] = round(time.perf_counter() - t_bas, 1)
        with open(os.path.join(klasor, "sonuc.json"), "w", encoding="utf-8") as f:
            json.dump({"meta": meta, "uretimler": satirlar}, f, ensure_ascii=False, indent=2)
        with open(os.path.join(klasor, "sonuc.csv"), "w", newline="", encoding="utf-8") as f:
            cw = csv.DictWriter(f, ALANLAR, extrasaction="ignore")
            cw.writeheader()
            cw.writerows(satirlar)

    # --- yükleme
    tepe_sifirla()
    t = time.perf_counter()
    try:
        if a.dry_run:
            pipe, cfg, ek, neg = SahtePipeline(a), 1.0, {}, ""
        else:
            pipe, cfg, ek, neg = gercek_pipeline(a)
        if a.eklenti:
            import importlib.util

            spec = importlib.util.spec_from_file_location("bench_eklenti", a.eklenti)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.uygula(pipe, a)
    except SystemExit:
        raise
    except Exception:
        meta["yukleme_hatasi"] = traceback.format_exc()
        yaz()
        print(meta["yukleme_hatasi"])
        raise SystemExit(f"[!] Pipeline kurulamadı; ayrıntı: {klasor}/sonuc.json")
    senk()
    yukleme = time.perf_counter() - t
    meta["yukleme_sn"] = r3(yukleme)
    meta["yukleme_tepe_ayrilmis_gb"], meta["yukleme_tepe_rezerve_gb"] = tepe()
    meta["yukleme_smi_tepe_gb"] = smi.al_ve_sifirla()
    print(f"[i] Yükleme: {yukleme:.1f} sn")

    o, sifirla, cb = olcumlu(pipe, t_bas + a.sure_siniri_dk * 60)
    sira = [s for s in SIRA if not (a.tek and s[1] == "sicak") and s[0] in [x["id"] for x in promptlar[: max(1, min(3, a.prompt_sayisi))]]]
    son_sure = 0.0
    for n, (pid, tur) in enumerate(sira, 1):
        satir = dict(ortak, sira=n, prompt_id=pid, tur=tur, yukleme_sn=r3(yukleme))
        gecen = time.perf_counter() - t_bas
        if gecen + son_sure > a.sure_siniri_dk * 60:
            satir["durum"] = f"atlandı: süre sınırı ({gecen / 60:.1f} dk geçti, son üretim {son_sure:.0f} sn)"
            satirlar.append(satir)
            print(f"[!] {pid}/{tur} {satir['durum']}")
            continue
        prompt = next(x["prompt"] for x in promptlar if x["id"] == pid)
        sifirla()
        tepe_sifirla()
        smi.al_ve_sifirla()
        try:
            gen = torch.Generator("cpu").manual_seed(SEED) if torch is not None else None
            senk()
            t0 = time.perf_counter()
            metin = {"prompt": prompt, "negative_prompt": neg}
            if getattr(pipe, "_metin_mekik", False):  # --offload gpu: kodlayıcı GPU'ya gelip gider (süre metin_kodlama'da)
                import hizlandir

                metin = hizlandir.metin_kodla(pipe, prompt, neg, cfg > 1.0)
            cikti = pipe(**metin, height=h, width=w, num_frames=kare, num_inference_steps=a.adim,
                         guidance_scale=cfg, generator=gen, output_type="latent" if a.vae == "hizli" else "np",
                         callback_on_step_end=cb, **ek)
            if a.vae == "hizli":
                import hizlandir

                senk()
                tv = time.perf_counter()
                kareler = hizlandir.hizli_coz(cikti.frames)
                senk()
                o["vae"] += time.perf_counter() - tv
            else:
                kareler = cikti.frames[0]
            senk()
            t1 = time.perf_counter()
            yol = os.path.join(klasor, f"{n}_{pid}_{tur}.mp4")
            kaydet_mp4(kareler, yol)
            t2 = time.perf_counter()
            ad = o["adimlar"]
            bas = o["kod_bitis"] or t0
            adim_sureleri = [y - x for x, y in zip([bas] + ad[:-1], ad)]
            denoise = (ad[-1] - bas) if ad else None
            satir.update(
                toplam_sn=r3(t1 - t0), metin_kodlama_sn=r3(o["metin"]), denoise_sn=r3(denoise),
                ilk_adim_sn=r3(adim_sureleri[0] if adim_sureleri else None),
                medyan_adim_sn=r3(statistics.median(adim_sureleri) if adim_sureleri else None),
                vae_cozme_sn=r3(o["vae"]), diger_sn=r3((t1 - t0) - o["metin"] - (denoise or 0) - o["vae"]),
                kaydetme_sn=r3(t2 - t1), cikti=os.path.relpath(yol, klasor), durum="tamam",
                adim_sureleri=[r3(x) for x in adim_sureleri])
            satir["tepe_ayrilmis_gb"], satir["tepe_rezerve_gb"] = tepe()
            son_sure = t1 - t0
            print(f"[✓] {n}/{len(sira)} {pid}/{tur}: {t1 - t0:.1f} sn (denoise {denoise or 0:.1f}, "
                  f"VAE {o['vae']:.1f}), tepe {satir['tepe_ayrilmis_gb']} GB")
        except SureAsimi:
            # Kesilse de adım başı süre karşılaştırılabilsin: o ana kadarki adımlar + tahmini toplam
            ad = o["adimlar"]
            bas = o["kod_bitis"] or t0
            adim_sureleri = [y - x for x, y in zip([bas] + ad[:-1], ad)]
            medyan = statistics.median(adim_sureleri) if adim_sureleri else None
            satir.update(
                durum=f"kesildi: süre sınırı, {len(ad)}/{a.adim} adım", metin_kodlama_sn=r3(o["metin"]),
                ilk_adim_sn=r3(adim_sureleri[0] if adim_sureleri else None), medyan_adim_sn=r3(medyan),
                adim_sureleri=[r3(x) for x in adim_sureleri],
                # VAE çözme ölçülmediği için dahil değil: alt sınır tahmini
                tahmini_toplam_sn=r3(o["metin"] + medyan * a.adim) if medyan is not None else None)
            satir["tepe_ayrilmis_gb"], satir["tepe_rezerve_gb"] = tepe()
            print(f"[!] {pid}/{tur} {satir['durum']} (medyan adım {medyan or 0:.1f} sn)")
            if cuda():
                torch.cuda.empty_cache()
        except Exception as e:
            satir["durum"] = f"hata: {type(e).__name__}: {e}"[:500]
            satir["hata_ayrinti"] = traceback.format_exc()
            print(satir["hata_ayrinti"])
            if cuda():
                torch.cuda.empty_cache()
        satir["smi_tepe_gb"] = smi.al_ve_sifirla()
        satirlar.append(satir)
        yaz()  # her üretimden sonra: oturum yarıda kalsa da ölçüm kaybolmasın

    smi.dur.set()
    yaz()
    ozet = os.path.join(a.out, "ozet.csv")
    yeni = not os.path.exists(ozet)
    with open(ozet, "a", newline="", encoding="utf-8") as f:
        cw = csv.DictWriter(f, ALANLAR, extrasaction="ignore")
        if yeni:
            cw.writeheader()
        cw.writerows(satirlar)
    tamam = sum(s.get("durum") == "tamam" for s in satirlar)
    print(f"[✓] {tamam}/{len(satirlar)} üretim ölçüldü, oturum {meta['toplam_oturum_sn']:.0f} sn -> {klasor}")
    print(f"    Rapor: python {os.path.join(BURASI, 'rapor.py')}")
    return 0 if tamam == len(satirlar) else 1


if __name__ == "__main__":
    sys.exit(main())
