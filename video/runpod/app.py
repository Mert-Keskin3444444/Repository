#!/usr/bin/env python3
"""Video Stüdyosu: tarayıcıdan yaz -> video al.

Wan2.1-14B (4 adım hızlı mod) + RIFE akıcılaştırma + 1080p/60 fps + Türkçe seslendirme
(Chatterbox, isteğe bağlı ses klonlama) + dudak senkronu (LatentSync) tek sayfada.

RunPod'da çalıştırma:   arayuz   (ya da bash /workspace/video/arayuz.sh)  ->  Connect > HTTP 7860
GPU'suz deneme modu:    STUDYO_DEMO=1 python app.py               (gerçek model yerine ffmpeg ile sahte video)

Model ilk açılışta arka planda bir kez yüklenir; sonraki videolar beklemeden başlar.
Aynı anda tek iş çalışır (GPU belleği taşmasın diye); diğer istekler sıraya girer.
Güvenlik: STUDYO_SIFRE ortam değişkeni yoksa (deneme modu hariç) arayüz açılmaz.
Tasarruf: son işten STUDYO_BOSTA_DK dakika (varsayılan 20, 0 = kapalı) sonra pod kendini durdurur.
Hız: STUDYO_HIZ ortam değişkeni (varsayılan "eski" = CPU offload, fp32 VAE; ölçülene kadar değişmez).
"turbo" = dönüştürücü GPU'da kalır + SageAttention + bf16 VAE. Virgülle ek: "turbo,derle"
(torch.compile), "turbo,hizlivae" (LightTAE, önizleme kalitesi). Ayrıntı: hizlandir.py
Gradio 6 gerekir (launch(css=, theme=) sözdizimi).
"""
import glob
import math
import re
import os
import shutil
import subprocess
import sys
import threading
import time
import traceback

import gradio as gr
try:
    from konu_genislet import genislet as _genislet_konu
except Exception as _ke:
    print(f"[app] konu_genislet yuklenemedi: {_ke}")
    def _genislet_konu(konu, **_):  # noqa: E302
        return konu

if int(gr.__version__.split(".")[0]) < 6:
    sys.exit(f"[!] Gradio 6 gerekli (kurulu: {gr.__version__}). Kur: pip install 'gradio>=6,<7'")

# ---------------------------------------------------------------- ayarlar
_D = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_D, os.path.dirname(_D)]  # pod: /workspace/video, depo: video/runpod + video/
try:
    from generate import FAST_LORA, MODELS, WAN_NEGATIVE
except ImportError:  # deneme modu: torch kurulu değilse generate.py içe aktarılamaz, sabitler gerekmez
    FAST_LORA, MODELS, WAN_NEGATIVE = "", {"wan14b": ""}, ""

# Yardımcı betikler (rife_interp.py, hd60.py, tts.py, lipsync.sh) bu dosyanın yanında durur
VIDEO_DIR = os.environ.get("VIDEO_DIR", _D)
ENVS = os.environ.get("ENVS_DIR", "/workspace/envs")
OUT = os.environ.get("STUDYO_OUT", "/workspace/video/outputs")
PORT = int(os.environ.get("STUDYO_PORT", "7860"))
WAN_ID = MODELS["wan14b"]
PY_VIDEO = os.path.join(ENVS, "video/bin/python") if os.path.exists(os.path.join(ENVS, "video/bin/python")) else sys.executable
PY_TTS = os.path.join(ENVS, "tts/bin/python")
SESLER = os.environ.get("SESLER_DIR", "/workspace/video/sesler")   # tts.py --kaydet buraya yazar
HAZIR_SES = "Hazır ses (Chatterbox)"
HIZ = {x.strip() for x in os.environ.get("STUDYO_HIZ", "eski").split(",") if x.strip()}

RES = {"720p yatay (1280x720)": (1280, 720), "720p dikey / Shorts (720x1280)": (720, 1280)}  # en düşük 720p
KALITE = ["Standart (16 fps, en hızlı)", "Akıcı (32 fps, ek süre)", "1080p · 60 fps (720p üretim + büyütme, ek süre)",
          "1080p · 60 fps · maksimum kalite (720p üretim + SeedVR2, en yavaş)"]

ORNEKLER = [
    ["A red fox running through a snowy forest at sunrise, golden light, cinematic tracking shot, shallow depth of field"],
    ["Aerial drone shot over Istanbul Bosphorus at sunset, ships sailing, warm light, ultra realistic, 4k"],
    ["Close-up of a barista pouring latte art in a cozy cafe, steam rising, soft window light, slow motion"],
    ["A young woman smiling and talking to the camera in a bright modern living room, natural light, realistic"],
]


def gpu_var():
    try:
        import torch
        return torch.cuda.is_available()
    except Exception:
        return False


DEMO = os.environ.get("STUDYO_DEMO") == "1" or not gpu_var()
os.makedirs(OUT, exist_ok=True)


def sh(cmd, **kw):
    """Komutu çalıştırır; hata olursa son satırları kullanıcıya gösterir."""
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        kuyruk = "\n".join((r.stderr or r.stdout or "").strip().splitlines()[-8:])
        # python/bash betik çalıştırıyorsa betiğin adı, değilse programın adı (eskiden ffmpeg için "-y" yazıyordu)
        ad = cmd[1] if len(cmd) > 1 and os.path.basename(str(cmd[0])).startswith(("python", "bash")) else cmd[0]
        raise gr.Error(f"Adım başarısız: {os.path.basename(str(ad))}\n{kuyruk}", duration=None)
    return r


def ffmpeg(*args):
    return sh(["ffmpeg", "-y", "-loglevel", "error", *args])


def sure(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", yol],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


# ---------------------------------------------------------------- model (gerçek mod)
_pipe, _pipe_err = None, None
_pipe_lock = threading.Lock()


def model_yukle():
    """Wan2.1-14B + lightx2v 4 adım LoRA. Bir kez yüklenir, bellekte kalır."""
    global _pipe, _pipe_err
    with _pipe_lock:
        if _pipe is not None or DEMO:
            return _pipe
        try:
            import torch
            from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline
            print("[+] Wan2.1-14B yükleniyor (yalnızca bir kez, ~3-4 dk) ...", flush=True)
            import hizlandir
            turbo = "turbo" in HIZ
            vae = AutoencoderKLWan.from_pretrained(WAN_ID, subfolder="vae",
                                                   torch_dtype=torch.bfloat16 if turbo else torch.float32)
            pipe = WanPipeline.from_pretrained(WAN_ID, vae=vae, torch_dtype=torch.bfloat16)
            if os.path.exists(FAST_LORA):
                pipe.load_lora_weights(os.path.dirname(FAST_LORA), weight_name=os.path.basename(FAST_LORA),
                                       adapter_name="lightx2v")
                pipe.fuse_lora(lora_scale=1.0)
                pipe.unload_lora_weights()
            pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=5.0)
            hizlandir.yerlestir(pipe, "auto" if turbo else "offload")
            if turbo:
                hizlandir.nag_kur(pipe)
                hizlandir.sage_ac(pipe)
            if "derle" in HIZ:
                hizlandir.derle(pipe)
            pipe.vae.enable_tiling()
            _pipe, _pipe_err = pipe, None
            print("[✓] Model hazır", flush=True)
        except Exception as e:  # arayüz açık kalsın, hata ekranda görünsün
            _pipe_err = f"{type(e).__name__}: {e}"
            traceback.print_exc()
        return _pipe


def durum():
    if DEMO:
        return "🧪 **Deneme modu** (GPU yok): gerçek model yerine renkli test videosu üretilir. Akış aynıdır."
    if _pipe is not None:
        return "🟢 **Model hazır.** Bir video birkaç dakika ile ~10 dk arası sürebilir (720p, ölçüm bench ile yapılacak)."
    if _pipe_err:
        return f"🔴 **Model yüklenemedi:** `{_pipe_err}`"
    return "🟡 **Model yükleniyor** (yalnızca ilk açılışta, birkaç dakika). Bu arada istek gönderebilirsin; sıraya girer."


# ---------------------------------------------------------------- adımlar
_MAX_KARE = 81   # Wan2.1 tek seferde en çok 4*20+1 kare (~5.06 sn @ 16 fps)
_SRC_FPS  = 16
# Uzun videoda 2. klipten itibaren Wan2.1-I2V önceki klibin son karesinden devam eder (zincir.py).
# T2V ile aynı metin kodlayıcı ve VAE paylaşılır; yalnız I2V transformer + görüntü kodlayıcı ek yüklenir.
I2V_ID = os.environ.get("STUDYO_I2V_ID", "Wan-AI/Wan2.1-I2V-14B-480P-Diffusers")
I2V_LORA = os.environ.get("LORA_I2V_PATH", "/workspace/loras/wan2.1_i2v_lora_rank64_lightx2v_4step.safetensors")
_i2v, _i2v_err = None, None


def kare_plani(saniye, zincir=True):
    """-> (hedef_kare, klip başına kare listesi). Her klip Wan'ın 4k+1 kuralına uyar, en çok 81 kare.
    Kareler kliplere EŞİT dağıtılır: eskiden her klip 81 kareydi, 6 sn isteyince 10.1 sn üretilip 4.1 sn
    atılıyordu. Zincirde 2. klipten itibaren ilk kare önceki son kareyle aynı olduğu için atılır."""
    hedef = int(round(float(saniye) * _SRC_FPS))
    if hedef <= _MAX_KARE:  # tek klip: eski davranış (ör. 5 sn -> 81 kare)
        k = int(float(saniye) * _SRC_FPS) // 4 * 4 + 1
        return k, [k]
    if zincir:  # toplam = 1 + n*(k-1)
        n = math.ceil((hedef - 1) / (_MAX_KARE - 1))
        k = math.ceil((hedef - 1) / n / 4) * 4 + 1
    else:       # bağımsız klipler: toplam = n*k
        n = math.ceil(hedef / _MAX_KARE)
        k = math.ceil((math.ceil(hedef / n) - 1) / 4) * 4 + 1
    return hedef, [k] * n


def meta_gom(yol, meta):
    """mp4'e genel etiket (title/comment ...) gömer; yerinde, yeniden kodlamadan (-c copy).
    Başarısızlık videoyu ASLA silmez: etiketsiz video kalır, False döner (eskiden RuntimeError fırlatıp
    dakikalarca GPU ile üretilmiş videoyu siliyordu)."""
    if not meta or not os.path.isfile(yol):
        return False
    meta_args = [x for k, v in meta.items() for x in ("-metadata:g", f"{k}={str(v)[:1024]}")]
    gecici = os.path.splitext(yol)[0] + ".meta.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", yol, "-map", "0", "-c", "copy",
                        "-map_metadata", "-1", "-movflags", "+faststart", *meta_args, gecici],
                       capture_output=True)
    if r.returncode == 0 and os.path.isfile(gecici) and os.path.getsize(gecici) > 0:
        os.replace(gecici, yol)
        return True
    if os.path.exists(gecici):
        os.remove(gecici)
    print(f"[meta] etiket gömülemedi, video etiketsiz teslim: {r.stderr.decode(errors='replace')[-300:]}",
          flush=True)
    return False


def kareleri_yaz(kareler, yol, fps=_SRC_FPS, meta=None):
    """uint8 RGB kareleri tek geçişte mp4'e yazar (kare sayısı tam; ffmpeg concat + "-t -c copy" anahtar
    kareye yuvarlayıp 6 sn yerine 6.125 sn veriyordu). Önce geçici dosyaya, başarıda yerine.
    meta verilirse ayrı remux geçişiyle gömülür (meta_gom; başarısızlık videoyu kaybettirmez)."""
    import numpy as np
    h, w = kareler[0].shape[:2]
    gecici = os.path.splitext(yol)[0] + ".yarim.mp4"
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", gecici],
                          stdin=subprocess.PIPE)
    try:
        for f in kareler:
            ff.stdin.write(np.ascontiguousarray(f[..., :3]).tobytes())
    except (BrokenPipeError, OSError):
        pass  # ffmpeg erken kapandı: asıl hata aşağıda çıkış koduyla bildirilir (ham BrokenPipe değil)
    finally:
        try:
            ff.stdin.close()
        except (BrokenPipeError, OSError):
            pass
        rc = ff.wait()
    if rc != 0:
        if os.path.exists(gecici):
            os.remove(gecici)
        raise RuntimeError(f"ffmpeg kare yazma hatası (kod {rc})")
    os.replace(gecici, yol)
    if meta:
        meta_gom(yol, meta)


def _demo_klip(k, bas, n_kare, w, h, seed):
    """Deneme modu (GPU yok): başlangıç karesinden süren hareketli sahte klip; zincir akışı aynen çalışır."""
    import numpy as np
    if bas is None:  # ilk klip: renkli gradyan
        y, x = np.mgrid[0:h, 0:w]
        r = (seed * 37) % 255
        bas = np.stack([(x * 255 // max(w - 1, 1) + r) % 256, y * 255 // max(h - 1, 1),
                        np.full_like(x, (seed * 91) % 256)], -1).astype(np.uint8)
    return [np.roll(bas, 2 * i, axis=1) for i in range(n_kare)]


def i2v_yukle(t2v_pipe):
    """Wan2.1-I2V (zincir için). T2V'nin metin kodlayıcı ve VAE'si paylaşılır. Yüklenemezse None."""
    global _i2v, _i2v_err
    with _pipe_lock:
        if _i2v is not None or _i2v_err:
            return _i2v
        try:
            import torch
            from diffusers import UniPCMultistepScheduler, WanImageToVideoPipeline
            import hizlandir
            print(f"[+] {I2V_ID} yükleniyor (uzun video zinciri, yalnızca bir kez) ...", flush=True)
            p = WanImageToVideoPipeline.from_pretrained(
                I2V_ID, vae=t2v_pipe.vae, text_encoder=t2v_pipe.text_encoder, tokenizer=t2v_pipe.tokenizer,
                torch_dtype=torch.bfloat16)
            if os.path.exists(I2V_LORA):
                p.load_lora_weights(os.path.dirname(I2V_LORA), weight_name=os.path.basename(I2V_LORA),
                                    adapter_name="lightx2v")
                p.fuse_lora(lora_scale=1.0)
                p.unload_lora_weights()
            p.scheduler = UniPCMultistepScheduler.from_config(p.scheduler.config, flow_shift=5.0)
            # İki 14B transformer aynı anda GPU'ya sığmaz: I2V her zaman offload kancalarıyla çalışır
            hizlandir.yerlestir(p, "offload")
            _i2v = p
        except Exception as e:
            _i2v_err = f"{type(e).__name__}: {e}"
            traceback.print_exc()
        return _i2v


def t2v(prompt, negatif, w, h, saniye, seed, adim, yol, progress_cb=None):
    """Videoyu üretir; kullanıcıya gösterilecek uyarıyı (yoksa "") döndürür.
    5 sn'den uzun videoda klip 1 T2V, sonraki her klip bir öncekinin son karesinden I2V ile devam eder
    (zincir.zincir_uret + bağlantı noktası renk eşleme). Eskiden her klip bağımsız T2V'ydi ve "son kare
    hash'i -> seed" yalnız gürültüyü değiştiriyordu: her ~5 sn'de sahne/karakter sıçraması oluyordu."""
    import zincir as _zincir
    uyari = ""
    if DEMO:
        hedef, plan = kare_plani(saniye, zincir=True)
        def demo_uret_klip(k, bas, d):
            out = _demo_klip(k, None if k == 0 else bas, plan[k], w, h, seed)
            if progress_cb:
                progress_cb(k + 1, len(plan))
            return out

        klipler = _zincir.zincir_uret(demo_uret_klip,
                                      len(plan), capa=lambda k: _demo_klip(0, None, 1, w, h, seed)[0], log=print)
        _meta = {"title": prompt[:200], "comment": f"seed={seed} dim={w}x{h} saniye={saniye} demo=1"}
        kareleri_yaz([f for kl in klipler for f in kl][:hedef], yol, meta=_meta)
        time.sleep(0.3)
        return uyari

    import torch
    pipe = model_yukle()
    if pipe is None:
        raise gr.Error(f"Model yüklenemedi: {_pipe_err}", duration=None)
    import hizlandir
    hizli = os.path.exists(FAST_LORA)
    cfg = 1.0 if hizli else 5.0
    vae_turu = "hizli" if "hizlivae" in HIZ else "tam"
    neg = negatif or WAN_NEGATIVE
    hizlandir.karo_ayarla(pipe, w, h)

    i2v = None
    if kare_plani(saniye)[0] > _MAX_KARE:
        i2v = i2v_yukle(pipe)
        if i2v is None:
            uyari = (f"⚠️ Uzun video zinciri için I2V modeli yüklenemedi ({_i2v_err}); klipler bağımsız üretildi, "
                     "her ~5 sn'de sahne geçişi olabilir.\n\n")
    hedef, plan = kare_plani(saniye, zincir=i2v is not None)
    # Metin bir kez kodlanır (önbellekli); eskiden her klipte yeniden kodlanıyordu
    metin = hizlandir.metin_kodla(pipe, prompt, neg, cfg_var=cfg > 1.0)
    if i2v is not None:
        i2v_hizli = os.path.exists(I2V_LORA)
        i2v_cfg = 1.0 if i2v_hizli else 5.0
        i2v_metin = hizlandir.metin_kodla(i2v, prompt, neg, cfg_var=i2v_cfg > 1.0)
        hizlandir.karo_ayarla(i2v, w, h)

    # turbo düzeninde T2V transformer GPU'da kalır (~28 GB); I2V transformer'ı da gelince A40 dolar.
    # Zincirin I2V kısmında T2V transformer CPU'ya alınır, sonunda geri konur.
    tasindi = []

    def uret_klip(k, bas, deneme):
        if k > 0 and i2v is not None and getattr(pipe, "_metin_mekik", False) and not tasindi:
            pipe.transformer.to("cpu"); torch.cuda.empty_cache(); tasindi.append(True)
        tohum = seed + k + 1000003 * deneme
        gen = torch.Generator("cpu").manual_seed(tohum)
        if k == 0 or i2v is None:
            kw = dict(**metin, height=h, width=w, num_frames=plan[k],
                      num_inference_steps=adim if hizli else 30, guidance_scale=cfg, generator=gen)
            out = hizlandir.calistir(pipe, kw, vae_turu)
        else:
            from PIL import Image
            kw = dict(**i2v_metin, image=Image.fromarray(_zincir.kareye(bas)), height=h, width=w,
                      num_frames=plan[k], num_inference_steps=adim if i2v_hizli else 30,
                      guidance_scale=i2v_cfg, generator=gen)
            out = hizlandir.calistir(i2v, kw, vae_turu)
        print(f"[t2v] klip {k + 1}/{len(plan)} hazır ({plan[k]} kare, "
              f"{'T2V' if k == 0 or i2v is None else 'I2V zincir'}, seed {tohum})", flush=True)
        if progress_cb:
            progress_cb(k + 1, len(plan))
        return out

    # Zincir yoksa her klip "kesim": zincir_uret ilk kareyi atmaz, renk eşlemez (bağımsız klip)
    kesimler = None if i2v is not None else [True] * len(plan)
    try:
        klipler = _zincir.zincir_uret(uret_klip, len(plan), capa=lambda k: _zincir.kareye([[[0, 0, 0]]]),
                                      kesimler=kesimler, log=print)
    finally:
        if tasindi:
            torch.cuda.empty_cache(); pipe.transformer.to("cuda")
    _meta = {"title": prompt[:200], "comment": f"seed={seed} dim={w}x{h} saniye={saniye}"}
    kareleri_yaz([f for kl in klipler for f in kl][:hedef], yol, meta=_meta)
    return uyari


def akicilastir(src, dst):
    if DEMO:
        return ffmpeg("-i", src, "-vf", "fps=32", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "copy", dst)
    sh([PY_VIDEO, os.path.join(VIDEO_DIR, "rife_interp.py"), "--video", src, "--out", dst, "--multi", "2"])


def hd60(src, dst, upscaler="esrgan"):
    """1080p + 60 fps yapar; gerçekte kullanılan büyütücüyü döndürür (SeedVR2 düşerse "esrgan")."""
    if DEMO:  # hd60.py ile aynı hedef: yatay 1920x1080, dikey 1080x1920
        ffmpeg("-i", src, "-vf", "scale='if(gte(iw,ih),1920,1080)':'if(gte(iw,ih),1080,1920)':flags=lanczos,fps=60",
               "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", dst)
        return "esrgan"
    r = sh([PY_VIDEO, os.path.join(VIDEO_DIR, "hd60.py"), "--video", src, "--out", dst, "--upscaler", upscaler])
    m = re.findall(r"^UPSCALER=(\w+)", r.stdout or "", re.M)
    return m[-1] if m else upscaler


def kayitli_sesler():
    return sorted(f[:-4] for f in os.listdir(SESLER) if f.endswith(".wav")) if os.path.isdir(SESLER) else []


def seslendir(metin, dst, ref=None, dil="tr", ses_adi=None, exaggeration=0.5, motor="oto", stil=""):
    if DEMO:
        sn = max(1.5, len(metin) / 14)            # ~14 harf/sn konuşma hızı
        return ffmpeg("-f", "lavfi", "-i", f"sine=frequency=330:duration={sn:.1f}", "-ar", "24000", dst)
    cmd = [PY_TTS, os.path.join(VIDEO_DIR, "tts.py"), "--text", metin, "--out", dst, "--lang", dil,
           "--exaggeration", str(exaggeration), "--motor", motor]
    if stil:
        cmd += ["--stil", stil]
    if ref:                                         # yüklenen kayıt her zaman önceliklidir
        cmd += ["--ref", ref]
    elif ses_adi and ses_adi != HAZIR_SES:          # kayıtlı kendi sesiniz (VoxCPM2)
        cmd += ["--ses", ses_adi]
    sh(cmd)


def birlestir(video, ses, dst):
    """Sesi videoya ekler. Ses kısaysa sessizlikle uzatılır, uzunsa video süresinde kesilir."""
    ffmpeg("-i", video, "-i", ses, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "apad",
           "-c:a", "aac", "-b:a", "192k", "-shortest", dst)


def dudak(video, ses, dst):
    if DEMO:
        return birlestir(video, ses, dst)
    sh(["bash", os.path.join(VIDEO_DIR, "lipsync.sh"), video, ses, dst])


# ---------------------------------------------------------------- boşta otomatik kapanma
BOSTA_DK = float(os.environ.get("STUDYO_BOSTA_DK", "20"))
_son_is = time.time()
_aktif = 0
_aktif_kilit = threading.Lock()


def bekci():
    """Son işten BOSTA_DK dakika sonra pod'u durdurur (disk kalır, yalnızca GPU ücreti durur)."""
    pod = os.environ.get("RUNPOD_POD_ID")
    if DEMO or BOSTA_DK <= 0 or not pod or not shutil.which("runpodctl"):
        print("[i] Boşta otomatik kapanma kapalı (deneme modu, STUDYO_BOSTA_DK=0 ya da runpodctl/RUNPOD_POD_ID yok)", flush=True)
        return
    print(f"[i] Boşta otomatik kapanma: son işten {BOSTA_DK:.0f} dk sonra pod durdurulur", flush=True)
    while True:
        time.sleep(60)
        if _aktif == 0 and time.time() - _son_is > BOSTA_DK * 60:
            print("[i] Boşta süre doldu, pod durduruluyor ...", flush=True)
            if subprocess.run(["runpodctl", "stop", "pod", pod]).returncode == 0:
                return
            print("[!] Pod durdurulamadı, 1 dk sonra yeniden denenecek", flush=True)


def izle(fn):
    """İş sayacını tutar: iş sürerken pod kapanmaz, iş bitince boşta sayacı sıfırlanır."""
    import functools

    @functools.wraps(fn)
    def sar(*a, **k):
        global _aktif, _son_is
        with _aktif_kilit:
            _aktif += 1
        try:
            return fn(*a, **k)
        finally:
            with _aktif_kilit:
                _aktif -= 1
                _son_is = time.time()
    return sar


# ---------------------------------------------------------------- prompt geliştirici
GELISTIR_LLM = os.environ.get("STUDYO_GELISTIR_LLM") == "1"   # 1 = küçük yerel LLM de kullan (~3 GB, CPU)


def gelistir_ui(prompt, cozunurluk):
    """Kısa (Türkçe olabilir) fikri ayrıntılı İngilizce Wan promptuna çevirir. CPU'da çalışır, VRAM'e dokunmaz."""
    from prompt_gelistir import gelistir, kelime_sayisi
    if not (prompt or "").strip():
        raise gr.Error("Önce kısa bir fikir yaz. Örn: karda koşan kırmızı tilki")
    # LLM ~3 GB CPU RAM ister; video işi sürerken (model CPU offload ile RAM'de) çalıştırılmaz, çeviri + kurala düşülür
    llm = GELISTIR_LLM and _aktif == 0
    s = gelistir(prompt, dikey="dikey" in cozunurluk, llm=llm)
    not_ = " · video işi sürdüğü için LLM atlandı (RAM)" if GELISTIR_LLM and not llm else ""
    return s["prompt"], (f"✨ Geliştirildi ({s['yontem']}, {kelime_sayisi(s['prompt'])} kelime{not_}). "
                         f"İstersen düzenle, sonra **Video üret**.")


# ---------------------------------------------------------------- arayüz işlevleri
@izle
def uret(prompt, negatif, cozunurluk, saniye, kalite, konu, ref_ses, ses_adi,
         exaggeration, ses_motoru, ses_stil, seed, adim,
         progress=gr.Progress()):
    prompt, negatif, konu = (x or "" for x in (prompt, negatif, konu))  # boş kutular None gelebilir
    if not prompt.strip():
        raise gr.Error("Lütfen videonun açıklamasını yaz (İngilizce en iyi sonucu verir).")
    # Kısa konuyu TTS metnine genişlet
    seslendirme = _genislet_konu(konu) if konu.strip() else ""
    t0 = time.time()
    seed = int(seed) if seed is not None and seed >= 0 else int(time.time() * 1000) % 1_000_000
    w, h = RES[cozunurluk]
    ad = os.path.join(OUT, f"studyo_{time.strftime('%Y%m%d_%H%M%S')}_seed{seed}")
    adimlar = ["video"] + (["akış"] if kalite != KALITE[0] else []) + (["ses", "dudak"] if seslendirme.strip() else [])
    n = len(adimlar)
    i = 0

    n_clips_tahmin = len(kare_plani(saniye)[1])
    clip_bilgi = f" ({n_clips_tahmin} klip, zincirli)" if n_clips_tahmin > 1 else ""
    progress((i, n), desc=f"🎬 Video üretiliyor{clip_bilgi} (Wan2.1-14B)..." if not DEMO else f"🎬 Deneme videosu üretiliyor{clip_bilgi}...")
    yol = ad + ".mp4"

    def per_klip_progress(k_bitti, n_klip):
        pct = (i + k_bitti / n_klip) / n
        kalan = n_klip - k_bitti
        desc = (f"🎬 Klip {k_bitti}/{n_klip} hazır{', ' + str(kalan) + ' klip kaldı' if kalan else ', tüm klipler tamam'}..."
                if not DEMO else f"🎬 Deneme klip {k_bitti}/{n_klip}...")
        progress(pct, desc=desc)

    zincir_uyari = t2v(prompt.strip(), negatif.strip(), w, h, saniye, seed, int(adim), yol,
                       progress_cb=per_klip_progress)
    i += 1

    ses = None
    dudak_uyari = zincir_uyari or ""
    if seslendirme.strip():
        progress((i, n), desc="🗣️ Türkçe seslendirme hazırlanıyor...")
        ses = ad + ".wav"
        seslendir(seslendirme.strip(), ses, ref_ses, ses_adi=ses_adi,
                  exaggeration=float(exaggeration), motor=ses_motoru, stil=ses_stil or "")
        i += 1
        # dudak senkronu her zaman açık; yüz yoksa veya LatentSync kurulu değilse ses gömülür
        progress((i, n), desc="👄 Dudak senkronu (LatentSync)...")
        ls = ad + "_dudak.mp4"
        try:
            dudak(yol, ses, ls)
            yol = ls
        except Exception:
            dudak_uyari = "⚠️ Dudak senkronu atlandı (yüz algılanamadı ya da LatentSync kurulu değil), ses videoya eklendi.\n\n"
            dst = ad + "_sesli.mp4"
            birlestir(yol, ses, dst)
            yol = dst
        i += 1

    uyari, kullanilan = "", ""
    if kalite == KALITE[1]:
        progress((i, n), desc="✨ Akıcılaştırılıyor (RIFE, 32 fps)...")
        dst = ad + "_32fps.mp4"; akicilastir(yol, dst); yol = dst
    elif kalite in (KALITE[2], KALITE[3]):
        sv = kalite == KALITE[3]  # SeedVR2 kurulu değilse ya da bellek yetmezse hd60.py Real-ESRGAN'a düşer
        progress((i, n), desc="✨ 1080p'ye büyütülüyor (SeedVR2, birkaç dakika) ve 60 fps yapılıyor..." if sv
                 else "✨ 1080p'ye büyütülüyor ve 60 fps yapılıyor...")
        dst = ad + "_1080p60.mp4"; kullanilan = hd60(yol, dst, "seedvr2" if sv else "esrgan"); yol = dst
        if sv and kullanilan != "seedvr2":
            uyari = "⚠️ SeedVR2 kullanılamadı (kurulu değil ya da bellek yetmedi), Real-ESRGAN ile büyütüldü.\n\n"

    final = ad + "_SON.mp4"
    shutil.copy(yol, final)
    # Etiket son dosyaya yeniden gömülür: hd60/RIFE kareleri stdin'den kodladığı için ffmpeg genel etiketi
    # ilk girdiden (boru) alır ve ilk klipte gömülen title/comment 1080p/60 ve 32 fps'te düşüyordu.
    meta_gom(final, {"title": prompt[:200],
                     "comment": f"seed={seed} dim={w}x{h} saniye={saniye} kalite={kalite}"
                                + (f" büyütücü={kullanilan}" if kullanilan else "")})
    with open(ad + ".txt", "w", encoding="utf-8") as f:
        f.write(f"prompt: {prompt}\nseed: {seed}\nçözünürlük: {cozunurluk}\nkalite: {kalite}\nbüyütücü: {kullanilan or '-'}\nseslendirme: {seslendirme}\n")
    bilgi = dudak_uyari + uyari + (f"✅ **Hazır** · {time.time() - t0:.0f} sn · seed `{seed}` · {sure(final):.1f} sn video\n\n"
             f"Aynı videoyu tekrar almak için seed'i `{seed}` yap."
             + (f"\n\nBüyütücü: `{kullanilan}`" if kullanilan else ""))
    return final, final, bilgi, gecmis()


@izle
def konusan_yuz(yuz_video, ses_dosyasi, metin, ref_ses, ses_adi, progress=gr.Progress()):
    if not yuz_video:
        raise gr.Error("Yüzün göründüğü bir video yükle.")
    metin = metin or ""
    if not ses_dosyasi and not metin.strip():
        raise gr.Error("Bir ses dosyası yükle ya da söylenecek metni yaz.")
    t0 = time.time()
    ad = os.path.join(OUT, f"konusan_{time.strftime('%Y%m%d_%H%M%S')}")
    ses = ses_dosyasi
    if not ses:
        progress((0, 2), desc="🗣️ Seslendirme hazırlanıyor...")
        ses = ad + ".wav"; seslendir(metin.strip(), ses, ref_ses, ses_adi=ses_adi)
    progress((1, 2), desc="👄 Dudak senkronu yapılıyor (LatentSync, birkaç dk)...")
    dst = ad + "_SON.mp4"
    dudak(yuz_video, ses, dst)
    return dst, f"✅ **Hazır** · {time.time() - t0:.0f} sn", gecmis()


def gecmis():
    dosyalar = sorted(glob.glob(os.path.join(OUT, "*_SON.mp4")), key=os.path.getmtime, reverse=True)[:30]
    return [(d, os.path.basename(d).replace("_SON.mp4", "")) for d in dosyalar]


# ---------------------------------------------------------------- sayfa
CSS = """
#baslik h1 {margin-bottom: 0}
.uret-btn {min-height: 56px; font-size: 1.1rem !important}
footer {display: none !important}
"""

with gr.Blocks(title="Video Stüdyosu") as ui:
    gr.Markdown("# 🎬 Video Stüdyosu\nYaz, bekle, videon hazır. Wan2.1-14B · Chatterbox · LatentSync · RIFE",
                elem_id="baslik")
    durum_md = gr.Markdown(durum())

    with gr.Tab("🎬 Yazıdan video"):
        with gr.Row():
            with gr.Column(scale=5):
                prompt = gr.Textbox(label="Videoda ne olsun? (Türkçe kısa fikir yaz, ✨ ile İngilizce ayrıntılı prompta çevir)",
                                    lines=4,
                                    placeholder="Örn: karda koşan kırmızı tilki  ->  ✨ Fikrimi geliştir  ->  Video üret")
                with gr.Row():
                    gelistir_btn = gr.Button("✨ Fikrimi geliştir", size="sm")
                    gelistir_md = gr.Markdown()
                gr.Examples(ORNEKLER, inputs=[prompt], label="Örnek fikirler")
                with gr.Row():
                    cozunurluk = gr.Dropdown(list(RES), value="720p yatay (1280x720)", label="Boyut")
                    kalite = gr.Dropdown(KALITE, value=KALITE[0], label="Kalite")
                saniye = gr.Slider(2, 30, value=5, step=1, label="Süre (saniye · 5 s üstü = çoklu clip)")
                with gr.Accordion("🗣️ Seslendirme (isteğe bağlı)", open=False):
                    konu = gr.Textbox(label="Konuşma konusu / teması (kısa bir cümle yeter, sistem genişletir)",
                                      lines=2,
                                      placeholder="Örn: kekonun 1 gününü anlatan   |   Boş bırakırsan video sessiz olur.")
                    ref_ses = gr.Audio(label="Kendi sesin (5-10 sn temiz kayıt, isteğe bağlı: ses klonlanır)",
                                       type="filepath", sources=["upload", "microphone"])
                    ses_adi = gr.Dropdown([HAZIR_SES] + kayitli_sesler(), value=HAZIR_SES,
                                          label="Kayıtlı ses (eklemek için: seslendir --ref kayit.m4a --kaydet adiniz)")
                    exaggeration = gr.Slider(0.0, 2.0, value=0.5, step=0.1,
                                             label="Duygu yoğunluğu (0=sakin · 1=doğal · 2=aşırı ifadeli)")
                    with gr.Row():
                        ses_motoru = gr.Dropdown(["oto", "chatterbox", "voxcpm2", "trendyol"], value="oto",
                                                 label="Ses motoru (erkek/kadın için kayıtlı ses veya ref yükle)")
                        ses_stil = gr.Textbox(label="Konuşma tarzı (VoxCPM için, isteğe bağlı)",
                                              placeholder="örn: neşeli, hızlı / sakin belgesel anlatıcısı")
                with gr.Accordion("⚙️ Gelişmiş", open=False):
                    negatif = gr.Textbox(label="İstenmeyenler (negatif prompt)", lines=2,
                                         info="Hızlı 4 adım modunda (guidance 1.0) model bunu kullanmaz; yalnızca hızlı mod LoRA'sı yoksa etkilidir.")
                    with gr.Row():
                        seed = gr.Number(-1, label="Seed (-1 = rastgele)", precision=0)
                        adim = gr.Slider(4, 8, value=4, step=1, label="Adım sayısı (4 = hızlı, 8 = biraz daha detaylı)")
                btn = gr.Button("🎬 Video üret", variant="primary", elem_classes="uret-btn")
            with gr.Column(scale=4):
                video = gr.Video(label="Sonuç", autoplay=True)
                indir = gr.File(label="İndir")
                bilgi = gr.Markdown()

    with gr.Tab("👄 Konuşan yüz"):
        gr.Markdown("Yüzün göründüğü bir video yükle, ses ver ya da metni yaz: dudaklar sese uyar.")
        with gr.Row():
            with gr.Column():
                yuz = gr.Video(label="Yüz videosu", sources=["upload"])
                ses_d = gr.Audio(label="Ses dosyası (ya da aşağıya metin yaz)", type="filepath")
                metin = gr.Textbox(label="Söylenecek Türkçe metin", lines=3)
                ref2 = gr.Audio(label="Kendi sesin (isteğe bağlı, klonlama)", type="filepath",
                                sources=["upload", "microphone"])
                ses_adi2 = gr.Dropdown([HAZIR_SES] + kayitli_sesler(), value=HAZIR_SES, label="Kayıtlı ses")
                btn2 = gr.Button("👄 Konuştur", variant="primary")
            with gr.Column():
                video2 = gr.Video(label="Sonuç", autoplay=True)
                bilgi2 = gr.Markdown()

    with gr.Tab("🗂️ Geçmiş"):
        gal = gr.Gallery(value=gecmis, label="Son videolar (tıkla, oynat, indir)", columns=3, height="auto")
        yenile = gr.Button("🔄 Yenile")

    btn.click(uret, [prompt, negatif, cozunurluk, saniye, kalite, konu, ref_ses, ses_adi,
                     exaggeration, ses_motoru, ses_stil, seed, adim],
              [video, indir, bilgi, gal], concurrency_id="gpu")
    gelistir_btn.click(gelistir_ui, [prompt, cozunurluk], [prompt, gelistir_md], api_name="gelistir",
                       concurrency_id="gelistir", concurrency_limit=2)   # CPU işi: video kuyruğunu beklemez
    # Video üretimi ve konuşan yüz aynı GPU kuyruğunu paylaşır: Gradio 4+ eşzamanlılık sınırı olay başınadır,
    # ayrı kuyrukta Wan2.1-14B ile LatentSync aynı anda çalışıp GPU belleğini taşırıyordu.
    btn2.click(konusan_yuz, [yuz, ses_d, metin, ref2, ses_adi2], [video2, bilgi2, gal], concurrency_id="gpu")
    yenile.click(gecmis, None, gal)
    gr.Timer(10).tick(durum, None, durum_md)

if __name__ == "__main__":
    sifre = os.environ.get("STUDYO_SIFRE")
    if not sifre and not DEMO:
        sys.exit("[!] STUDYO_SIFRE ayarlı değil: adres herkese açık olduğu için şifresiz başlatılmaz. "
                 "arayuz.sh ile başlatın (şifreyi kendisi üretir).")
    if not DEMO:
        threading.Thread(target=model_yukle, daemon=True).start()   # arayüz hemen açılır, model arkada yüklenir
        threading.Thread(target=bekci, daemon=True).start()
    ui.queue(default_concurrency_limit=1, max_size=20).launch(
        server_name="0.0.0.0", server_port=PORT, allowed_paths=[OUT], css=CSS,
        theme=gr.themes.Soft(primary_hue="orange"), auth=("mert", sifre) if sifre else None,
        auth_message="Video Stüdyosu: kullanıcı adı mert")
