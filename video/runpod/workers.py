"""
Senkron (thread'de calisan) agir is fonksiyonlari ve yardimci araclari.
Tüm fonksiyonlar event loop'u bloke etmemek icin _in_thread() ile calistirilir.
"""
import asyncio
import gc
import json as _json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time

import torch
import torch.nn.functional as F
from PIL import Image

import config

# hizlandir.py video/ altında (pod: /workspace/video). Sunucu /root'tan çalışır ve
# server_main.py sys.path'e /workspace/video'yu bu modül import edildikten SONRA ekliyordu:
# yeni pod'da "ModuleNotFoundError: No module named 'hizlandir'" ile sunucu hiç açılmıyordu.
# append: /root'taki güncel modüller /workspace/video'daki eski kopyaları gölgelemesin.
for _d in (os.environ.get("MERT_VIDEO_DIR", "/workspace/video"),
           os.path.dirname(os.path.dirname(os.path.abspath(__file__)))):
    if os.path.isfile(os.path.join(_d, "hizlandir.py")) and _d not in sys.path:
        sys.path.append(_d)
import hizlandir  # noqa: E402
import model_loader
import state


# ---------------------------------------------------------------------------
# Async yardimci
# ---------------------------------------------------------------------------

async def _in_thread(func, *args, **kwargs):
    """Senkron fonksiyonu thread pool'da çalıştırır; event loop serbest kalır."""
    loop = asyncio.get_running_loop()
    if kwargs:
        import functools
        func = functools.partial(func, **kwargs)
    return await loop.run_in_executor(None, func, *args)


# ---------------------------------------------------------------------------
# In-process RIFE yardimci fonksiyonlari (PR #39: hiz optimizasyonu)
# ---------------------------------------------------------------------------

# Ara (ve 720p'de son) kodlama kalitesi. Üretim kareleri bu MP4'e yazılır; 1080p/4K'da ESRGAN/SeedVR2
# bu dosyayı okuyup büyütür, yani buradaki sıkıştırma kusuru büyütmede de büyür. crf 18/fast yerine
# crf 12/medium: wan14b örnek klibinde (1280x720, 81 kare) PSNR 45.9 -> 49.0 dB, SSIM 0.9917 -> 0.9949,
# kodlama süresi aynı (2.2 s -> 2.4 s, 4 çekirdek), dosya ~1.6 kat.
ARA_CRF = "12"
ARA_PRESET = "medium"


def _to_arr(frame):
    """PIL Image veya numpy array'i uint8 HWC numpy array'e donusturur."""
    import numpy as _np
    if hasattr(frame, 'save'):
        return _np.array(frame)
    arr = _np.array(frame)
    if arr.dtype != _np.uint8:
        arr = (arr.clip(0, 1) * 255).astype(_np.uint8)
    return arr


def _rife_plani(n: int, dst_fps: int, ilk_atla: bool = False) -> list:
    """n kaynak kareden (SRC_FPS) dst_fps çıkışın planı: çıkış başına (i, t). t == 0 ise kaynak kare i
    olduğu gibi, değilse i ile i+1 arasında t konumunda RIFE ara karesi. ilk_atla: ilk çıkış karesi
    (kaynak kare 0) yazılmaz; zincirde kare 0 bir önceki klibin son karesidir, zaten yazıldı."""
    total_out = math.ceil((n - 1) * dst_fps / config.SRC_FPS) + 1
    plan = []
    for j in range(1 if ilk_atla else 0, total_out):
        p = j * config.SRC_FPS / dst_fps
        i = int(p + 1e-6)
        if i >= n - 1:
            plan.append((n - 1, 0.0))
            continue
        t = p - i
        plan.append((i, 0.0 if t < 1e-6 else t))
    return plan


def _kucuk_gri(x):
    """(H, W, 3) uint8 tensör -> (36, 64) gri küçük kare (rife_interp.sahne_farki ile aynı ölçek)."""
    g = x.float().permute(2, 0, 1)
    g = (0.299 * g[0] + 0.587 * g[1] + 0.114 * g[2])[None, None]
    return F.adaptive_avg_pool2d(g, (36, 64))[0, 0] / 255.


def _sahne_kesmeleri(fr, plan, esik):
    """Ara kare istenen (i, i+1) çiftlerinden sahne farkı esik'i aşanların i kümesi (bkz. config.RIFE_SAHNE_ESIGI)."""
    if esik <= 0:
        return set()
    gerekli = sorted({i for i, t in plan if t})
    kucuk = {}
    for i in gerekli:
        for k in (i, i + 1):
            if k not in kucuk:
                kucuk[k] = _kucuk_gri(torch.from_numpy(fr[k]).cuda())
    return {i for i in gerekli if float((kucuk[i] - kucuk[i + 1]).abs().mean()) > esik}


def _clip_to_60fps(frames_data, path_out: str, width: int, height: int, dst_fps: int = 60,
                   ilk_atla: bool = False) -> bool:
    """
    In-process RIFE ile kareler -> 60fps MP4 (rawvideo pipe, PNG yok, tek ffmpeg gecisi).
    state.RIFE_NET None ise False doner (subprocess fallback'e gecer).
    ilk_atla: bkz. _rife_plani (zincirde klip sınırı boyunca ara kare üretmek için).
    """
    if state.RIFE_NET is None:
        return False
    al = 64
    ph = math.ceil(height / al) * al
    pw = math.ceil(width  / al) * al
    sl = [16.0, 8.0, 4.0, 2.0, 1.0]
    fr = [_to_arr(f) for f in frames_data]
    plan = _rife_plani(len(fr), dst_fps, ilk_atla)
    kesmeler = _sahne_kesmeleri(fr, plan, config.RIFE_SAHNE_ESIGI)
    if kesmeler:
        print(f"[rife] {len(kesmeler)} sahne kesmesi: bu aralıklarda ara kare yerine en yakın kaynak kare")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{width}x{height}", "-r", str(dst_fps), "-i", "-",
         "-c:v", "libx264", "-preset", ARA_PRESET, "-crf", ARA_CRF,
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", path_out],
        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )

    def to_t(arr):
        x = torch.from_numpy(arr).cuda().permute(2, 0, 1).unsqueeze(0).float() / 255.
        return F.pad(x, (0, pw - width, 0, ph - height))

    try:
        with torch.no_grad():
            onceki_i, pair = None, None
            for i, t_val in plan:
                if t_val == 0.0:
                    ff.stdin.write(fr[i].tobytes())
                    continue
                if i in kesmeler:  # kesme boyunca biçim dönüşümü (morph) yerine temiz kesme
                    ff.stdin.write((fr[i] if t_val < 0.5 else fr[i + 1]).tobytes())
                    continue
                if i != onceki_i:
                    pair = torch.cat([to_t(fr[i]), to_t(fr[i + 1])], 1)  # [1, 6, ph, pw]
                    onceki_i = i
                tt_s = torch.tensor([[[[t_val]]]], device="cuda")
                with torch.autocast("cuda", dtype=torch.float16, enabled=state.RIFE_HALF):
                    out = state.RIFE_NET(pair, tt_s, sl)[2][-1]
                fm = (
                    out[0, :, :height, :width].clamp(0, 1) * 255
                ).round().byte().permute(1, 2, 0).cpu().numpy()
                ff.stdin.write(fm.tobytes())
    except (BrokenPipeError, OSError):
        pass
    except Exception as _rife_err:
        print(f"[rife] in-process hata: {_rife_err!r}, subprocess fallback'e geciliyor")
        try:
            ff.stdin.close()
        except Exception:
            pass
        try:
            ff.kill()
            ff.wait()
        except Exception:
            pass
        if os.path.exists(path_out):
            os.remove(path_out)
        return False
    finally:
        try:
            ff.stdin.close()
        except (BrokenPipeError, OSError):
            pass
    if ff.wait() == 0:
        return True
    # ffmpeg düştü (boru kırıldı vb.): yarım dosya geri dönüş yoluna karışmasın
    try:
        os.remove(path_out)
    except OSError:
        pass
    return False


def _frames_to_mp4_pipe(frames_data, path_out: str, width: int, height: int):
    """Kareler -> 16fps MP4 (rawvideo pipe, PNG dosyasi yok). Subprocess RIFE fallback icin."""
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(config.SRC_FPS), "-i", "-",
        "-c:v", "libx264", "-preset", ARA_PRESET, "-crf", ARA_CRF, "-pix_fmt", "yuv420p", path_out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for fr in frames_data:
            proc.stdin.write(_to_arr(fr).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg pipe encode basarisiz: {path_out}")


# ---------------------------------------------------------------------------
# Ortak yardimci fonksiyonlar
# ---------------------------------------------------------------------------

def _frames_to_mp4(frames_data, path_out: str, tmpdir: str):
    for i, fr in enumerate(frames_data):
        if hasattr(fr, 'save'):
            img = fr
        else:
            import numpy as _np
            arr = _np.array(fr)
            if arr.dtype != _np.uint8:
                arr = (arr.clip(0, 1) * 255).astype(_np.uint8)
            img = Image.fromarray(arr)
        img.save(os.path.join(tmpdir, f"{i:05d}.png"))
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(config.SRC_FPS),
             "-i", os.path.join(tmpdir, "%05d.png"),
             "-c:v", "libx264", "-preset", ARA_PRESET, "-crf", ARA_CRF, "-pix_fmt", "yuv420p", path_out],
            check=True, capture_output=True
        )
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode(errors="replace")[-500:]
        print(f"[frames_to_mp4] ffmpeg hatasi: {stderr}")
        raise RuntimeError(f"ffmpeg MP4 yazma hatasi: {stderr}") from e


_ILK_KARE_AT = "trim=start_frame=1,setpts=PTS-STARTPTS"


def _kirp_filtresi(ilk_atla: bool = False, kuyruk_kare=None):
    """Yedek yollar için klip sınırı kırpması (ffmpeg -vf), gerek yoksa None.

    ilk_atla: ilk çıkış karesi (önceki klibin son karesi, zaten yazıldı) atılır.
    kuyruk_kare: klip bu çıkış karesinde (son kaynak karenin tam anı) biter. ffmpeg fps filtresi ve
    rife_interp süreyi kaynakla eşitlemek için son kaynak kareyi ~4 kare (1/16 sn) tutar; zincirde
    sonraki klip o kareden devam ettiği için bu tutma geçişte 3 karelik donma olurdu."""
    if kuyruk_kare:
        bas = ":start_frame=1" if ilk_atla else ""
        return f"trim=end_frame={int(kuyruk_kare)}{bas},setpts=PTS-STARTPTS"
    return _ILK_KARE_AT if ilk_atla else None


def _kuyruk_karesi(n: int, dst_fps: int) -> int:
    """n kaynak karelik klipte son kaynak karenin çıkış indeksi + 1 (in-process plan ile aynı uzunluk)."""
    return math.ceil((n - 1) * dst_fps / config.SRC_FPS) + 1


def _rife_to_60(path_raw: str, path_32: str, path_60: str, dst_fps: int = 60, ilk_atla: bool = False,
                kuyruk_kare=None) -> bool:
    """Subprocess RIFE geri dönüşü: 16 fps klip -> dst_fps (1080p: 60, 4K: 24).

    Eskiden 2x RIFE (32 fps) + ffmpeg fps=60 ile kare KOPYALIYORDU (32->60 düzensiz tekrar = takılma) ve
    dst_fps'i yok sayıp 4K'da da 60 fps veriyordu; birleştirmede klipler arası fps uyuşmazlığı doğar.
    rife_interp.py --fps hedefe tek geçişte gerçek ara kare üretir. path_32 artık kullanılmıyor (uyumluluk)."""
    if not os.path.exists(config.RIFE_SCRIPT):
        print(f"[rife] Script bulunamadi: {config.RIFE_SCRIPT}")
        return False
    vf = _kirp_filtresi(ilk_atla, kuyruk_kare)
    try:
        subprocess.run(
            [sys.executable, config.RIFE_SCRIPT,
             "--video", path_raw, "--fps", str(dst_fps), "--out", path_60,
             "--crf", ARA_CRF, "--preset", ARA_PRESET, *(["--vf", vf] if vf else [])],
            check=True, capture_output=True
        )
        return os.path.isfile(path_60) and os.path.getsize(path_60) > 0
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode(errors="replace")[-400:]
        print(f"[rife] Hata: {stderr}")
        return False


def _fps_kopyala(path_in: str, path_out: str, dst_fps: int, ilk_atla: bool = False, kuyruk_kare=None) -> None:
    """RIFE hiç çalışmazsa son çare: kare tekrarıyla dst_fps'e çevirir. Birleştirilen tüm klipler aynı fps'te
    olmalı (concat -c copy farklı fps'li klipleri bozuk zamanlamayla birleştirir)."""
    subprocess.run(
        ["ffmpeg", "-y", "-i", path_in, "-vf", ",".join(filter(None, [f"fps={dst_fps}",
                                                                       _kirp_filtresi(ilk_atla, kuyruk_kare)])),
         "-c:v", "libx264", "-preset", ARA_PRESET, "-crf", ARA_CRF, "-pix_fmt", "yuv420p",
         "-movflags", "+faststart", path_out],
        check=True, capture_output=True,
    )


def _audio_duration(path: str) -> float:
    """WAV/MP4 dosyasindaki ses suresini saniye olarak dondurur."""
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", path],
        capture_output=True, text=True
    )
    try:
        for s in _json.loads(r.stdout).get("streams", []):
            if s.get("codec_type") == "audio":
                return float(s.get("duration", 0))
    except Exception:
        pass
    return 0.0


def _video_duration(path: str) -> float:
    """Video/container dosyasının toplam süresini saniye olarak döndürür."""
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path],
        capture_output=True, text=True
    )
    try:
        data = _json.loads(r.stdout)
        return float(data.get("format", {}).get("duration", 0))
    except Exception:
        pass
    return 0.0


def _video_frame_count(path: str) -> int:
    """Video akışındaki gerçek kare sayısı (-count_frames: nb_frames metadata'sı çoğu mp4'te yanlış/boş)."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
         "-show_entries", "stream=nb_read_frames", "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True,
    )
    try:
        return int((r.stdout or "").strip())
    except ValueError:
        return 0


def _sure_kilitle_worker(path: str, hedef_sure: float, fps: int = 60) -> str:
    """Teslimden hemen önceki son güvenlik kilidi (FAZ H Madde 4a): hedef_sure*fps'ten FAZLA kare varsa
    -frames:v + -t ile tam o sayıya/süreye kırpar (stream copy, GPU yok, yeniden kodlama yok).

    Kök sebep: zincirleme (chain) + RIFE örnekleme (_rife_plani'daki dahil uç nokta) ve hd60/lipsync
    adımlarındaki kümülatif yuvarlama, 10 sn istekte 602 kare/10.034 sn gibi küçük taşmalar biriktirebilir
    (FAZ F ölçümü, Y1 kanıtı). Her ara adımı tek tek düzeltmek yerine teslimden önce TEK noktada kilitlenir:
    kare sayısı hedefin altındaysa dokunulmaz (üretilmeyen kareyi uydurmaz; QC bunu ayrıca yakalar)."""
    if hedef_sure <= 0 or fps <= 0:
        return path
    hedef_kare = round(hedef_sure * fps)
    if hedef_kare <= 0:
        return path
    n = _video_frame_count(path)
    if n <= 0 or n <= hedef_kare:
        return path
    kilitli = path.replace(".mp4", "_kilitli.mp4")
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", path,
             "-map", "0:v:0", "-map", "0:a?",
             "-frames:v", str(hedef_kare), "-t", f"{hedef_kare / fps:.6f}",
             "-c", "copy", "-movflags", "+faststart", kilitli],
            check=True, capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode(errors="replace")[-300:]
        print(f"[kilitle] kare kilidi basarisiz ({n} -> {hedef_kare}), kirpilmamis video teslim: {stderr}")
        return path
    if not (os.path.isfile(kilitli) and os.path.getsize(kilitli) > 0):
        return path
    print(f"[kilitle] kare sayisi kilitlendi: {n} -> {hedef_kare} kare ({hedef_kare / fps:.3f} sn)")
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    return kilitli


# ---------------------------------------------------------------------------
# GPU uretim is fonksiyonlari
# ---------------------------------------------------------------------------

_WAN_MAX_TOKENS = 512  # WanPipeline max_sequence_length varsayilani; fazlasi sessizce kesilir


def _prompt_kesilme_uyarisi(prompt: str):
    """Prompt metin kodlayicinin sinirini asiyorsa uyari metni, yoksa None."""
    tok = getattr(state.PIPE, "tokenizer", None)
    if tok is None:
        return None
    try:
        n = len(tok(prompt, add_special_tokens=True)["input_ids"])
    except Exception:
        return None
    if n <= _WAN_MAX_TOKENS:
        return None
    return f"Prompt {n} token; metin kodlayici ilk {_WAN_MAX_TOKENS} tokeni kullanir, sonu dikkate alinmadi"


def _wan_latent_decode(pipe, latents):
    """output_type="latent" sonucunu WanPipeline ile birebir aynı şekilde PIL karelere çevirir.

    Wan VAE'de scaling_factor yoktur; latentler kanal başına latents_mean/latents_std ile
    normalize edilir. Bu adım atlanırsa renkler/içerik bozulur (976c01a'daki manuel decode).
    """
    vae = pipe.vae
    latents = latents.to(device=next(vae.parameters()).device, dtype=vae.dtype)
    z = vae.config.z_dim
    mean = torch.tensor(vae.config.latents_mean).view(1, z, 1, 1, 1).to(latents.device, latents.dtype)
    std = torch.tensor(vae.config.latents_std).view(1, z, 1, 1, 1).to(latents.device, latents.dtype)
    latents = latents * std + mean
    with torch.no_grad():
        video = vae.decode(latents, return_dict=False)[0]
    return pipe.video_processor.postprocess_video(video, output_type="pil")[0]


_TURBO_NORM_ANAHTARI = None  # derlenmiş regex (tembel)


def _turbo_norm_farklari(lora_path: str) -> dict:
    """LightX2V LoRA'sındaki dikkat RMSNorm farkları -> {diffusers parametre adı: fark}.
    Bunlar adaptör değil: diffusers 0.36 yüklerken atar, ama wan_snaps anlık görüntüsü onları fuse edilmiş
    içeriyor (pod ölçümü: snap - temel = diff, ~0.002). -1 adaptör bunları iptal etmez; ayrıca çıkarılmalı."""
    import re
    from safetensors import safe_open
    global _TURBO_NORM_ANAHTARI
    if _TURBO_NORM_ANAHTARI is None:
        _TURBO_NORM_ANAHTARI = re.compile(
            r"^diffusion_model\.blocks\.(\d+)\.(self_attn|cross_attn)\.(norm_q|norm_k)\.diff$")
    out = {}
    with safe_open(lora_path, "pt") as f:
        for k in f.keys():
            m = _TURBO_NORM_ANAHTARI.match(k)
            if m:
                attn = "attn1" if m.group(2) == "self_attn" else "attn2"
                out[f"blocks.{m.group(1)}.{attn}.{m.group(3)}.weight"] = f.get_tensor(k)
    return out


def _turbo_norm_cikar(pipe, lora_path: str) -> dict:
    """Fuse edilmiş norm farklarını çıkarır; birebir geri yükleme için orijinallerin kopyasını döner."""
    try:
        params = dict(pipe.transformer.named_parameters())
        yedek = {}
        with torch.no_grad():
            for ad, fark in _turbo_norm_farklari(lora_path).items():
                p = params.get(ad)
                if p is None or tuple(p.shape) != tuple(fark.shape):
                    continue
                yedek[ad] = p.data.clone()
                p.data.sub_(fark.to(device=p.device, dtype=p.dtype))
        print(f"[generate] Sinema modu: {len(yedek)} norm farkı çıkarıldı")
        return yedek
    except Exception as exc:
        print(f"[generate] Norm farkları çıkarılamadı (yalnız adaptör iptali): {exc}")
        return {}


def _turbo_norm_geri(pipe, yedek: dict) -> None:
    try:
        params = dict(pipe.transformer.named_parameters())
        with torch.no_grad():
            for ad, orj in yedek.items():
                params[ad].data.copy_(orj)
    except Exception as exc:
        print(f"[generate] HATA: norm ağırlıkları geri yüklenemedi: {exc}")


def _sil(*yollar) -> None:
    for p in yollar:
        try:
            os.remove(p)
        except (FileNotFoundError, TypeError):
            pass
        except OSError as exc:
            print(f"[temizlik] silinemedi: {p}: {exc}")


RIFE_YEDEK_UYARISI = ("RIFE ara kare üretilemedi: klip {klip} kare tekrarıyla {fps} fps'e çevrildi "
                      "(gerçek {fps} fps hareket değil, {kaynak} fps akıcılığında)")


def _rife_yedek_isaretle(job, clip_idx, dst_fps) -> None:
    """RIFE düşüp kare tekrarına geçildiğini işe yazar: 60 fps kuralı (Mert) kare tekrarıyla sağlanmış
    sayılmaz ve QC bunu göremez (check_stutter yalnız PTS düzenine, freezedetect >= 0.15 sn donmaya bakar)."""
    uyari = RIFE_YEDEK_UYARISI.format(klip=clip_idx + 1, fps=dst_fps, kaynak=config.SRC_FPS)
    print(f"[generate] UYARI: {uyari}")
    if job is None:
        return
    job["rife_yedek"] = sorted({*job.get("rife_yedek", []), clip_idx + 1})
    job["warning"] = "; ".join(filter(None, [job.get("warning"), uyari]))


def _zincir_ham_sakla() -> bool:
    return os.environ.get("ZINCIR_HAM_SAKLA", "0").strip().lower() in ("1", "true", "acik", "açık")


def _ham_klip_sakla(frames_data, pfx, width, height, clip_idx, job=None) -> None:
    """ZINCIR_HAM_SAKLA=1: ham 16 fps klibi (in-process RIFE başarılı olsa da) kalıcı çıktı olarak
    yazar. workers.py B4/H4 bulgusu: _clip_to_60fps başarılı olduğunda path_raw hiç üretilmiyordu,
    yalnız RIFE düştüğü yedek yolda üretiliyordu — "silme" yetmez, başarı yolunda hiç yazılmıyordu.
    Varsayılan kapalı: çağrılmazsa davranış/çıktı bit-bit aynı kalır. Yazma hatası işi düşürmez,
    log + iş uyarısı üretir (sessiz başarısızlık yasağı, KK deseni)."""
    if not _zincir_ham_sakla():
        return
    path_ham = pfx + "_ham16fps.mp4"
    try:
        _frames_to_mp4_pipe(frames_data, path_ham, width, height)
    except Exception as exc:
        uyari = f"ZINCIR_HAM_SAKLA: klip {clip_idx + 1} ham kare yazılamadı: {exc}"[:300]
        print(f"[generate] UYARI: {uyari}")
        if job is not None:
            job["warning"] = "; ".join(filter(None, [job.get("warning"), uyari]))


def _klip_yaz(frames_data, clip_idx, n_clips, ts, uid, width, height, dst_fps, clip_60_paths, intermediates,
              onceki_kare=None, kuyruk_kes=False, job=None):
    """Tek klibin karelerini 60 fps MP4'e yazar; listeleri yerinde günceller.

    onceki_kare: zincirde bir önceki klibin son karesi. Klip başına eklenip RIFE sınır boyunca da ara
    kare üretir, sonra bu kare (zaten önceki klipte yazıldı) çıkıştan atılır. Eskiden her klip ayrı
    ara karelendiği için sınırda 1/16 sn'lik hareket tek 1/60 sn'lik adıma sıkışıyordu (her geçişte
    3.75 kat hız sıçraması = takılma) ve her geçişte ~0.046 sn kayboluyordu.
    kuyruk_kes: zincirde arkasından klip gelecekse yedek yollarda (RIFE'sız / subprocess RIFE) klip son
    kaynak karede biter (bkz. _kirp_filtresi). In-process plan zaten orada biter."""
    pfx     = os.path.join(config.OUTPUT_DIR, f"wan_{ts}_{uid}_c{clip_idx}")
    path_60 = pfx + "_60fps.mp4"
    t_clip  = time.time()
    ilk_atla = onceki_kare is not None
    if ilk_atla:
        frames_data = [onceki_kare, *frames_data]
    kuyruk = _kuyruk_karesi(len(frames_data), dst_fps) if kuyruk_kes else None

    _ham_klip_sakla(frames_data, pfx, width, height, clip_idx, job=job)
    if _clip_to_60fps(frames_data, path_60, width, height, dst_fps=dst_fps, ilk_atla=ilk_atla):
        clip_60_paths.append(path_60)
    else:
        path_raw = pfx + "_raw16.mp4"
        path_32  = pfx + "_32fps.mp4"
        intermediates.extend([path_raw, path_32])
        _frames_to_mp4_pipe(frames_data, path_raw, width, height)
        rife_ok = _rife_to_60(path_raw, path_32, path_60, dst_fps=dst_fps, ilk_atla=ilk_atla, kuyruk_kare=kuyruk)
        if not rife_ok and os.path.exists(config.RIFE_SCRIPT):
            # Geçici hata (çoğunlukla CUDA belleği): önbelleği boşaltıp bir kez daha dene. Kare tekrarı
            # 60 fps kuralını çiğner; tek ek deneme klip başına birkaç saniye.
            print(f"[generate] RIFE klip {clip_idx+1} başarısız, bellek boşaltılıp bir kez yeniden deneniyor")
            _sil(path_60)
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
            rife_ok = _rife_to_60(path_raw, path_32, path_60, dst_fps=dst_fps, ilk_atla=ilk_atla,
                                  kuyruk_kare=kuyruk)
        if not rife_ok:
            _rife_yedek_isaretle(job, clip_idx, dst_fps)
            try:
                _fps_kopyala(path_raw, path_60, dst_fps, ilk_atla=ilk_atla, kuyruk_kare=kuyruk)
            except BaseException:
                _sil(path_60)
                raise
        clip_60_paths.append(path_60)

    print(f"[generate] Clip {clip_idx+1}/{n_clips} hazir ({time.time()-t_clip:.1f}s)")


def _zincir_klipleri(klip_promptlari, negative, width, height, clip_frames, n_clips,
                     steps, guidance, seed, ref_image, job=None, turbo=False):
    """Kare zincirleme (zincir.zincir_uret) ile I2V klipleri. -> klip başına uint8 kare listesi.

    Klip 0 karakter görselinden (çapa), sonraki her klip bir öncekinin kayıpsız son karesinden başlar.
    Her klip yazılmadan önce görsel QC'den geçer (bozuk/kesik baş/prompta uymayan); re-roll derse aynı
    başlangıç karesiyle farklı tohumla yeniden üretilir, böylece kusur sonraki kliplere taşınmaz.
    """
    import zincir as _zincir

    is_wan22 = _moe_mu()
    tek_prompt = len(klip_promptlari) == 1

    def uret_klip(k, bas, deneme):
        if job is not None:
            job["stage"] = f"klip {k + 1}/{n_clips} uretiliyor (zincir" + (f", deneme {deneme + 1})" if deneme else ")")
            job["progress"] = 10 + int(60 * k / n_clips)
        prompt = klip_promptlari[min(k, len(klip_promptlari) - 1)]
        tohum = (seed + k if tek_prompt else seed) + REROLL_SEED_ADIMI * deneme
        gc.collect()
        torch.cuda.empty_cache()
        kw = {
            **hizlandir.metin_kodla(state.PIPE, prompt, negative, cfg_var=guidance > 1.0),
            "image": Image.fromarray(_zincir.kareye(bas)),
            "height": height, "width": width,
            "num_frames": clip_frames,
            "num_inference_steps": steps,
            "guidance_scale": guidance,
            "generator": torch.Generator("cpu").manual_seed(tohum),
        }
        if is_wan22:
            kw["guidance_scale_2"] = 1.0
        kareler = hizlandir.calistir(state.PIPE, kw, vae_turu="bf16")
        gc.collect()
        torch.cuda.empty_cache()
        return kareler

    def qc(k, kareler, prompt=None):
        # prompt: zincir_uret scene_prompts verirse sahne prompt'u; yoksa klibin kendi prompt'u
        with tempfile.NamedTemporaryFile(prefix=f"zincir_qc_k{k}_", suffix=".mp4", delete=False) as f:
            yol = f.name
        try:
            _frames_to_mp4_pipe(kareler, yol, width, height)
            sonuc = _vision_qc_worker(yol, prompt or klip_promptlari[min(k, len(klip_promptlari) - 1)])
            if turbo and sonuc.get("reroll"):
                # Turbo: yalnız kritik hata (kırık/siyah/beyaz) re-roll ettirir; diğerleri uyarıyla geçer
                import qc_kapisi
                sonuc = {**sonuc, "reroll": qc_kapisi.kritik_hata_var(sonuc)}
            return sonuc
        except Exception as exc:  # QC üretimi durdurmaz
            print(f"[zincir] klip {k + 1} QC atlandı: {exc}")
            return {"pass": True, "reroll": False, "skipped": True, "errors": []}
        finally:
            if os.path.exists(yol):
                os.remove(yol)

    import qc_kapisi
    max_deneme = min(vision_max_deneme(), 1 + qc_kapisi.TURBO_MAX_RETRY) if turbo else vision_max_deneme()
    return _zincir.zincir_uret(uret_klip, n_clips, capa=lambda k: ref_image, qc=qc,
                               max_deneme=max_deneme, log=print)


def _moe_mu() -> bool:
    """Yüklü model iki transformerlı Wan2.2-A14B mi? 5B de "Wan2.2" adını taşır ama tek transformerlıdır;
    diffusers ona guidance_scale_2 verilince ValueError fırlatır."""
    return "wan2.2" in (state.ACTIVE_MODEL or "").lower() and "5b" not in (state.ACTIVE_MODEL or "").lower()


def _model_boyutu(width: int, height: int) -> tuple:
    """Modelin kabul ettiği üretim boyutu. 5B 32'nin katını ister (1280x720 -> 1280x704)."""
    return (width // 32 * 32, height // 32 * 32) if config.SUNUCU_5B else (width, height)


def _boyuta_getir(kareler, width: int, height: int) -> list:
    """Kareleri istenen boyuta getirir: oranı bozmadan ortadan kırpar, sonra ölçekler. Boyut zaten
    doğruysa dokunmaz. MP4 yazıcıları ham bayt basar, boyut tutmazsa görüntü kayar."""
    sonuc = []
    for k in kareler:
        im = k if hasattr(k, "save") else Image.fromarray(_to_arr(k))
        if im.size != (width, height):
            w, h = im.size
            kw, kh = min(w, h * width / height), min(h, w * height / width)
            x, y = (w - kw) / 2, (h - kh) / 2
            im = im.resize((width, height), Image.LANCZOS, box=(x, y, x + kw, y + kh))
        sonuc.append(im)
    return sonuc


def _flow_shift_uygula(pipe, width, height):
    """WAN_FLOW_SHIFT verildiyse zamanlayıcının flow_shift'ini bu üretimin boyutuna göre ayarla
    (config.flow_shift_sec). Değer aynıysa zamanlayıcı yeniden kurulmaz. Varsayılan: dokunulmaz."""
    x = config.flow_shift_sec(width, height)
    if x is None or pipe is None or getattr(pipe, "scheduler", None) is None:
        return None
    if float(pipe.scheduler.config.get("flow_shift", -1)) != x:
        pipe.scheduler = type(pipe.scheduler).from_config(pipe.scheduler.config, flow_shift=x)
        print(f"[generate] flow_shift={x} ({width}x{height}, WAN_FLOW_SHIFT)")
    return x


def _generate_clips_worker(
    final_prompt: str, negative: str,
    width: int, height: int, clip_frames: int, n_clips: int,
    steps: int, guidance: float, seed: int, ts: str, uid: str,
    job=None,
    lora_path: str = None,
    lora_scale: float = 1.0,
    reference_image_b64: str = None,  # USE_I2V=1 ile karakter tutarlılığı için karakter görseli
    dst_fps: int = 60,
    turbo_kapali: bool = False,
    zincir: bool = False,
):
    """GPU uretim dongusu + RIFE. Event loop'u bloke etmemek icin thread'de calisir.
    dst_fps: RIFE hedefi (16 fps kaynaktan). Tüm çözünürlüklerde 60 fps.
    doğrudan 16->24 (kare başına en çok 1 ara kare).
    zincir: I2V sunucuda (USE_I2V=1) çok klipli üretimde kare zincirleme (zincir.py): her klip bir
    öncekinin son karesinden başlar, klip bazlı görsel QC kusurlu klibi sonraki klip başlamadan yeniden
    üretir, bağlantı noktasında renk eşlenir. T2V sunucuda başlangıç karesi verilemediği için yok sayılır."""
    clip_60_paths: list = []
    intermediates: list = []
    if job is not None:
        job.pop("rife_yedek", None)  # re-roll: önceki denemenin işareti bu denemeye taşınmasın
    _wan_hazirla()  # tembel bırakılan Wan'ı geri getir (WAN_TEMBEL_YUKLEME)

    # final_prompt: tek metin (tüm klipler) ya da klip başına liste (sahne akışı)
    if isinstance(final_prompt, (list, tuple)):
        klip_promptlari = [p for p in final_prompt if p] or [""]
    else:
        klip_promptlari = [final_prompt]

    _flow_shift_uygula(state.PIPE, width, height)
    for _p in dict.fromkeys(klip_promptlari):
        _kesilme = _prompt_kesilme_uyarisi(_p)
        if _kesilme:
            print(f"[generate] UYARI: {_kesilme}")
            if job is not None:
                job["warning"] = "; ".join(filter(None, [job.get("warning"), _kesilme]))

    # İstek bazlı özel LoRA yükle (GPU kilidi içinde çalışır, thread-safe)
    _custom_lora_loaded = False
    if lora_path and os.path.isfile(lora_path):
        try:
            state.PIPE.load_lora_weights(
                os.path.dirname(lora_path),
                weight_name=os.path.basename(lora_path),
                adapter_name="req_custom",
            )
            state.PIPE.set_adapters(["req_custom"], adapter_weights=[lora_scale])
            _custom_lora_loaded = True
            print(f"[generate] Özel LoRA yüklendi: {lora_path}  scale={lora_scale}")
        except Exception as _le:
            print(f"[generate] Özel LoRA yüklenemedi, standart devam: {_le}")
            if job is not None:
                job["warning"] = "; ".join(filter(None, [job.get("warning"), f"LoRA yüklenemedi: {_le}"]))
            # Stale adapter varsa temizle; sonraki isteklerin bozulmasını önler
            try:
                if hasattr(state.PIPE, "delete_adapters"):
                    state.PIPE.delete_adapters(["req_custom"])
            except Exception:
                pass

    # Sinema modu: ağırlıklara fuse edilmiş LightX2V turbo LoRA'sını bu istek için iptal et. Aynı LoRA
    # -1 ağırlıkla adaptör olarak eklenir: W_fuse + (-1)·BA = W (temel ağırlık). Fuse geri alınamadığı
    # (unload sonrası adaptör yok) ve temel modeli ikinci kez yüklemek 28 GB VRAM istediği için bu yol.
    _turbo_iptal = False
    _norm_yedek = None
    _fuse_lora = getattr(state, "FUSED_LORA_PATH", None)
    if turbo_kapali and state.USING_LORA and _fuse_lora and os.path.isfile(_fuse_lora):
        try:
            state.PIPE.load_lora_weights(
                os.path.dirname(_fuse_lora),
                weight_name=os.path.basename(_fuse_lora),
                adapter_name="turbo_iptal",
            )
            adlar, agirliklar = ["turbo_iptal"], [-1.0]
            if _custom_lora_loaded:
                adlar, agirliklar = ["req_custom", "turbo_iptal"], [lora_scale, -1.0]
            state.PIPE.set_adapters(adlar, adapter_weights=agirliklar)
            _turbo_iptal = True
            if getattr(state, "FUSED_LORA_NORM", False):
                _norm_yedek = _turbo_norm_cikar(state.PIPE, _fuse_lora)
            print("[generate] Sinema modu: turbo LoRA bu istek için iptal edildi (-1 adaptör)")
        except Exception as _te:
            print(f"[generate] Turbo LoRA iptal edilemedi, turbo ağırlıklarla devam: {_te}")
            if job is not None:
                job["warning"] = "; ".join(filter(None, [job.get("warning"), "sinema modu: turbo LoRA kapatılamadı"]))
            try:
                if hasattr(state.PIPE, "delete_adapters"):
                    state.PIPE.delete_adapters(["turbo_iptal"])
            except Exception:
                pass
    elif turbo_kapali and state.USING_LORA:
        print("[generate] UYARI: sinema modu istendi ama fuse edilmiş LoRA dosyası bilinmiyor; turbo ağırlıklarla")

    # Karakter tutarlılığı: I2V modu için referans görsel hazırla
    _ref_image = None
    if reference_image_b64 and state.PIPE_IS_I2V:
        import base64, io as _io
        raw = base64.b64decode(reference_image_b64)
        _ref_image = Image.open(_io.BytesIO(raw)).convert("RGB")
        rw, rh = model_loader._i2v_size(_ref_image)
        _ref_image = _ref_image.resize((rw, rh))
        width, height = rw, rh
        print(f"[generate] I2V karakter görseli: {rw}×{rh}")

    u_w, u_h = _model_boyutu(width, height)
    _zincir_aktif = bool(zincir) and n_clips > 1 and _ref_image is not None
    if zincir and not _zincir_aktif:
        print("[generate] zincir istendi ama I2V karakter görseli yok ya da tek klip; normal üretim")

    # Çok adımlı modda First Block Cache: sinemada varsayılan dengeli eşik, LoRA'sızda yalnız HIZ_ONBELLEK
    # ile. Turbo (4 adım < ONBELLEK_MIN_ADIM) hiç dokunulmaz.
    _onbellek = hizlandir.adim_onbellegi_ac(
        state.PIPE, steps,
        esik=hizlandir.onbellek_esigi(hizlandir.SINEMA_ONBELLEK_ESIGI if turbo_kapali else None))
    try:
        if _zincir_aktif:
            klipler = _zincir_klipleri(klip_promptlari, negative, width, height, clip_frames, n_clips,
                                       steps, guidance, seed, _ref_image, job, turbo=not turbo_kapali)
            for clip_idx, frames_data in enumerate(klipler):
                # zincirde klip k, k-1'in son karesinden devam eder (kesim yok): sınır da ara karelenir
                _klip_yaz(frames_data, clip_idx, n_clips, ts, uid, width, height, dst_fps,
                          clip_60_paths, intermediates,
                          onceki_kare=klipler[clip_idx - 1][-1] if clip_idx else None,
                          kuyruk_kes=clip_idx < len(klipler) - 1, job=job)
        else:
            for clip_idx in range(n_clips):
                if job is not None:
                    job["stage"]    = f"klip {clip_idx+1}/{n_clips} uretiliyor"
                    job["progress"] = 10 + int(60 * clip_idx / n_clips)
                # Klip başına prompt (sahne akışı) varsa aynı tohum: kompozisyon/renk klipler arasında
                # tutarlı kalır, içerik farkını prompt verir. Tek promptta klipler aynı olmasın diye +idx.
                gen = torch.Generator("cpu").manual_seed(seed if len(klip_promptlari) > 1 else seed + clip_idx)
                # Üretim öncesi VRAM parçalanmasını temizle
                gc.collect()
                torch.cuda.empty_cache()

                # Wan2.2 MoE: ikinci transformer (düşük gürültü adımları) bağımsız rehberlik ister.
                # guidance_scale_2=1.0 varsayılanı daha doğal harekete yol açar.
                _pipe_kwargs = {}
                if _moe_mu():
                    _pipe_kwargs["guidance_scale_2"] = 1.0
                if _ref_image is not None:
                    _pipe_kwargs["image"] = _ref_image

                _klip_prompt = klip_promptlari[min(clip_idx, len(klip_promptlari) - 1)]
                _metin_kw = hizlandir.metin_kodla(state.PIPE, _klip_prompt, negative, cfg_var=guidance > 1.0)

                # 720p + 14B dar VRAM: latent modda çalıştır (VAE decode ayrı adımda yapılır).
                # Denoising sırasında VAE CPU'ya alınır (~1.5 GB VRAM kazanımı); sonra CUDA'ya
                # geri alınarak decode edilir. Normal modda (480p) hizlandir.calistir devam eder.
                # 5B dikeyde de bu yoldan geçer: VAE float32 kalır ve kareler tek yerden çözülür.
                _use_latent_mode = ((width >= 1280 or config.SUNUCU_5B) and hasattr(state.PIPE, "vae")
                                    and state.PIPE.vae is not None and not state.PIPE_IS_I2V)
                if _use_latent_mode:
                    try:
                        state.PIPE.vae.to("cpu")
                        gc.collect()
                        torch.cuda.empty_cache()
                        print(f"[generate] VAE CPU offload ({width}x{height}) — latent mod")
                        lat_result = state.PIPE(
                            **_metin_kw,
                            height=u_h, width=u_w,
                            num_frames=clip_frames,
                            num_inference_steps=steps,
                            guidance_scale=guidance,
                            generator=gen,
                            output_type="latent",
                            **_pipe_kwargs,
                        )
                        latents = lat_result.frames  # latent tensor
                        del lat_result
                        gc.collect()
                        torch.cuda.empty_cache()
                        state.PIPE.vae.to("cuda")
                        frames_data = _wan_latent_decode(state.PIPE, latents)
                        del latents
                        gc.collect()
                        torch.cuda.empty_cache()
                    except Exception as _lm_err:
                        print(f"[generate] Latent mod başarısız ({_lm_err!r}), hizlandir fallback deneniyor")
                        try:
                            state.PIPE.vae.to("cuda")
                        except Exception:
                            pass
                        gc.collect()
                        torch.cuda.empty_cache()
                        _kw = {
                            **_metin_kw,
                            "height": u_h, "width": u_w,
                            "num_frames": clip_frames,
                            "num_inference_steps": steps,
                            "guidance_scale": guidance,
                            "generator": gen,
                            **_pipe_kwargs,
                        }
                        frames_data = hizlandir.calistir(state.PIPE, _kw, vae_turu="bf16")
                        del _kw
                else:
                    _kw = {
                        **_metin_kw,
                        "height": u_h, "width": u_w,
                        "num_frames": clip_frames,
                        "num_inference_steps": steps,
                        "guidance_scale": guidance,
                        "generator": gen,
                        **_pipe_kwargs,
                    }
                    frames_data = hizlandir.calistir(state.PIPE, _kw, vae_turu="bf16")
                    del _kw
                gc.collect()
                torch.cuda.empty_cache()
                if (u_w, u_h) != (width, height):
                    frames_data = _boyuta_getir(frames_data, width, height)
                _klip_yaz(frames_data, clip_idx, n_clips, ts, uid, width, height, dst_fps,
                          clip_60_paths, intermediates, job=job)
    except BaseException:
        # Klip 3/4'te OOM vb.: önceki kliplerin MP4'leri çağırana hiç dönmüyor, burada silinmezse
        # /workspace/outputs'ta birikiyordu (ağ diski 600 GB, faturalı).
        _sil(*clip_60_paths, *intermediates)
        raise
    finally:
        hizlandir.adim_onbellegi_kapat(_onbellek)
        if _norm_yedek:
            _turbo_norm_geri(state.PIPE, _norm_yedek)
        if _turbo_iptal:
            try:
                state.PIPE.delete_adapters(["turbo_iptal"])
                print("[generate] Turbo LoRA iptali kaldırıldı")
            except Exception as _tde:
                # Kalırsa sonraki hızlı istekler turbo'suz (4 adımda bulanık) üretir: yüksek sesle logla
                print(f"[generate] HATA: turbo_iptal adaptörü kaldırılamadı: {_tde}")
        # İstek bazlı LoRA kaldır; fused base LoRA'ya dokunulmaz
        if _custom_lora_loaded:
            try:
                # delete_adapters: yalnızca req_custom'ı kaldırır, fused base LoRA'ya dokunmaz
                if hasattr(state.PIPE, "delete_adapters"):
                    state.PIPE.delete_adapters(["req_custom"])
                else:
                    state.PIPE.unload_lora_weights()
                print("[generate] Özel LoRA kaldırıldı")
            except Exception as _ule:
                print(f"[generate] Özel LoRA kaldırılamadı: {_ule}")

    return clip_60_paths, intermediates


def _video_fps(path: str) -> float:
    """İlk video akışının kare hızı (r_frame_rate); okunamazsa 0."""
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True,
    )
    try:
        pay, _, payda = (r.stdout or "").strip().partition("/")
        return float(pay) / float(payda or 1)
    except (ValueError, ZeroDivisionError):
        return 0.0


def _concat_satiri(p: str) -> str:
    """ffmpeg concat listesi satırı; yoldaki tek tırnak '\\'' ile kaçırılır (yoksa liste bozulur)."""
    return "file '" + p.replace("'", "'\\''") + "'\n"


def _concat_and_postprocess_worker(
    clip_60_paths: list, intermediates: list,
    path: str, duration: float, ts: str, uid: str, resolution: str,
):
    """Concat (GPU kullanmaz). Thread'de çalışır. 1080p büyütme ayrı: _hd60_worker (GPU kilidi içinde).

    Süre kesimi kare sayısıyla yapılır (-frames:v): "-t süre -c copy" paket sınırına yuvarlıyor ve
    istenenden fazla kare bırakıyordu (2x3.5 s klip, -t 6 -> 362 kare / 6.033 s; -frames:v 360 -> 6.000 s)."""
    if len(clip_60_paths) == 1:
        shutil.move(clip_60_paths[0], path)
        _sil(*intermediates)
        return path

    concat_txt = os.path.join(config.OUTPUT_DIR, f"wan_{ts}_{uid}_list.txt")
    all_intermediates = list(intermediates) + [concat_txt] + list(clip_60_paths)
    try:
        with open(concat_txt, 'w') as f:
            for p in clip_60_paths:
                f.write(_concat_satiri(p))

        concat_cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt]
        if duration > 0:
            fps = _video_fps(clip_60_paths[0])
            if fps > 0:
                concat_cmd += ["-frames:v", str(int(round(duration * fps)))]
            else:
                concat_cmd += ["-t", str(duration)]
        concat_cmd += ["-c", "copy", "-movflags", "+faststart", path]
        try:
            subprocess.run(concat_cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            _sil(path)
            stderr = (e.stderr or b"").decode(errors="replace")[-400:]
            raise RuntimeError(f"Video birlestirme hatasi: {stderr}")
    finally:
        _sil(*all_intermediates)
    return path


# Büyütme hedefleri: çözünürlük -> (hd60.py --hedef, --fps). Tüm çözünürlükler 60 fps.
BUYUTME_HEDEFI = {"1080p": ("1080p", 60), "4k": ("4k", 60)}


def uretim_fps(resolution: str) -> int:
    """Üretim sonrası RIFE hedefi: büyütme hedefinin fps'i, yoksa 60."""
    return BUYUTME_HEDEFI.get(resolution, (None, 60))[1]


def _hd60_worker(path: str, resolution: str = "1080p", baslik: str = None, baslik_sure: float = 3.0,
                 altyazi_metin: str = None, altyazi_ses: str = None, baslik_listesi: list = None) -> tuple:
    """1080p/60 ya da 4K/60 büyütme (Real-ESRGAN/SeedVR2 + RIFE). İKİSİ DE GPU kullanır: GPU kilidi İÇİNDE çağrılmalı.
    ERR-FOX-05 paralel ses+mux analizi: hd60 (ESRGAN/RIFE GPU) ve TTS/SFX aynı GPU'yu paylaşır;
    paralel çalıştırma VRAM OOM riskini (A40 48 GB dolu) artırır, bu nedenle SIRAYLA (sequential) bırakıldı.
    Ses üretimi (Chatterbox/VoxCPM2) CPU tabanlıysa ileride paralele alınabilir.

    baslik/baslik_sure/altyazi_metin/altyazi_ses (FAZ I Madde 2): üst başlık + dinamik altyazı, hd60.py'nin
    TEK NVENC son kodlama geçişine eklenir (ayrı bir kodlama turu AÇILMAZ, 60/1 fps korunur). altyazi_ses
    TTS'in önceden üretilmiş ses dosyası (süresi hd60.py'de ffprobe ile ölçülüp kelime zamanlarına bölünür).
    baslik_listesi (FAZ I Madde 4): [[başlangıç_sn, "metin", süre_sn], ...] çoklu zamanlanmış başlık;
    verilirse baslik/baslik_sure YOK SAYILIR (hd60.py tarafında, ikisi birden basılmasın diye).
    Döner: (hd60_out_path, upscaler_name, uyari|None) — uyari, ESRGAN x4plus ve/veya RIFE model
    yedek düşmelerini "; " ile birleştirir (ikisi de olmayabilir, biri ya da ikisi birden olabilir)."""
    hedef, fps = BUYUTME_HEDEFI[resolution]
    hd60_out = path.replace(".mp4", f"_{hedef}{fps}.mp4")
    print(f"[generate] {hedef}/{fps} pipeline basliyor: {path} -> {hd60_out}")
    ek_args = []
    if baslik_listesi:
        ek_args += ["--baslik-listesi", _json.dumps(baslik_listesi, ensure_ascii=False)]
    elif baslik:
        ek_args += ["--baslik", baslik, "--baslik-sure", str(baslik_sure)]
    if altyazi_metin and altyazi_ses:
        ek_args += ["--altyazi-metin", altyazi_metin, "--altyazi-ses", altyazi_ses]
    try:
        result = subprocess.run(
            [sys.executable, config.HD60_PY, "--video", path, "--out", hd60_out,
             "--hedef", hedef, "--fps", str(fps), *ek_args],
            check=True, capture_output=True
        )
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode(errors="replace")[-500:]
        raise RuntimeError(f"{hedef} upscale hatasi: {stderr}")
    _upscaler_name = "esrgan"
    _esrgan_uyari = None
    _rife_uyari = None
    _stdout = getattr(result, "stdout", None)
    for line in (_stdout or b"").decode(errors="replace").splitlines():
        if line.startswith("UPSCALER="):
            _upscaler_name = line.split("=", 1)[1].strip()
        elif line.startswith("ESRGAN_YEDEK="):
            _esrgan_uyari = line.split("=", 1)[1].strip()
        elif line.startswith("RIFE_MODEL_YEDEK="):
            _rife_uyari = line.split("=", 1)[1].strip()
    _esrgan_uyari = "; ".join(filter(None, [_esrgan_uyari, _rife_uyari])) or None
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    return hd60_out, _upscaler_name, _esrgan_uyari


def _shorts_inference_worker(
    prompt: str, negative: str,
    width: int, height: int, n_frames: int, steps: int, guidance: float, seed: int,
):
    """Shorts icin GPU uretimi. Thread'de calisir."""
    _wan_hazirla()  # tembel bırakılan Wan'ı geri getir (WAN_TEMBEL_YUKLEME)
    _flow_shift_uygula(state.PIPE, width, height)
    gen = torch.Generator("cpu").manual_seed(seed)
    _metin_kw = hizlandir.metin_kodla(state.PIPE, prompt, negative, cfg_var=guidance > 1.0)
    u_w, u_h = _model_boyutu(width, height)
    _kw = {
        **_metin_kw,
        "height": u_h, "width": u_w,
        "num_frames": n_frames,
        "num_inference_steps": steps,
        "guidance_scale": guidance,
        "generator": gen,
    }
    frames = hizlandir.calistir(state.PIPE, _kw, vae_turu="bf16")
    del _kw
    if (u_w, u_h) != (width, height):
        frames = _boyuta_getir(frames, width, height)
    gc.collect()
    torch.cuda.empty_cache()
    return frames


SHORTS_YEDEK_UYARISI = ("RIFE ara kare üretilemedi: shorts ffmpeg minterpolate ile 60 fps'e çevrildi "
                        "(hareket kenarlarında bükülme olabilir)")


def _shorts_minterpolate(frames, path: str):
    """Son çare: ffmpeg minterpolate (hareket telafili ara kare; RIFE'tan belirgin kötü, bükülme yapar)."""
    tmpdir = tempfile.mkdtemp()
    try:
        for i, fr in enumerate(frames):
            Image.fromarray(_to_arr(fr)).save(os.path.join(tmpdir, f"{i:05d}.png"))
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-framerate", str(config.SRC_FPS),
                 "-i", os.path.join(tmpdir, "%05d.png"),
                 "-vf", "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
                 "-c:v", "libx264", "-preset", ARA_PRESET, "-pix_fmt", "yuv420p", "-crf", ARA_CRF, path],
                check=True, capture_output=True
            )
        except subprocess.CalledProcessError as e:
            stderr = (e.stderr or b"").decode(errors="replace")[-400:]
            raise RuntimeError(f"Shorts ffmpeg hatasi: {stderr}")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def _shorts_encode_worker(frames, path: str):
    """Kare listesini 60 fps MP4'e kodlar (GPU kilidi İÇİNDE çağrılmalı: RIFE GPU kullanır).

    Ana üretimle aynı ara kare: önce in-process RIFE, olmazsa subprocess RIFE (+1 yeniden deneme).
    Eskiden doğrudan ffmpeg minterpolate kullanılıyordu (H4 bulgu 5): hareket kenarlarında bükülme/
    hayalet. O artık yalnız son çare. Döner: None ya da yedeğe düşüldüyse uyarı metni."""
    if not frames:
        raise RuntimeError("Shorts uretimi basarisiz: kare yok")
    h, w = _to_arr(frames[0]).shape[:2]
    if _clip_to_60fps(frames, path, w, h, dst_fps=60):
        return None
    raw = os.path.splitext(path)[0] + "_raw16.mp4"
    try:
        _frames_to_mp4_pipe(frames, raw, w, h)
        for deneme in range(2):
            if _rife_to_60(raw, None, path, dst_fps=60):
                return None
            _sil(path)
            if deneme == 0 and os.path.exists(config.RIFE_SCRIPT):
                print("[shorts] RIFE başarısız, bellek boşaltılıp bir kez yeniden deneniyor")
                gc.collect()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            else:
                break
    finally:
        _sil(raw)
    print(f"[shorts] UYARI: {SHORTS_YEDEK_UYARISI}")
    _shorts_minterpolate(frames, path)
    return SHORTS_YEDEK_UYARISI


def _upscale_worker(input_path: str, output_path: str, seedvr2_ready: bool):
    """SeedVR2 veya ESRGAN upscale. Thread'de çalışır."""
    cmd = [sys.executable, config.HD60_PY, "--video", input_path, "--out", output_path,
           "--upscaler", "seedvr2" if seedvr2_ready else "esrgan"]
    print(f"[upscale] hd60.py ({cmd[-1]}) ile buyutuluyor: {input_path}")
    try:
        r = subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"Upscale hatasi: {(exc.stderr or '')[-500:]}")
    upscaler = "esrgan"
    for line in (r.stdout or "").splitlines():
        if line.startswith("UPSCALER="):
            upscaler = line.split("=", 1)[1].strip()
    return upscaler


def _tts_worker_ham(
    text: str, out_path: str, lang: str, exaggeration: float, cfg: float,
    tts_script: str, tts_py: str = None, ref_path: str = None, stil: str = None,
    motor: str = "oto", profil: str = None,
):
    """TTS subprocess. Thread'de çalışır.

    profil: ses_profilleri.PROFILLER adı (ince/kalın, akıcı, huzurlu, ASMR). None -> bugünkü komut birebir.

    motor="oto": ref_path varsa VoxCPM2'yi dener; kurulu değil/başarısız olursa Chatterbox yedeği.
    motor="voxcpm2"/"trendyol": sadece o motoru dener, başarısız olursa hata döner.
    motor="chatterbox": doğrudan Chatterbox.
    """
    use_voxcpm = (
        motor in ("oto", "voxcpm2", "trendyol")
        and os.path.exists(config.VOXCPM_PYTHON)
    )
    if use_voxcpm:
        secilen_motor = motor if motor != "oto" else "voxcpm2"
        cmd = [config.VOXCPM_PYTHON, tts_script, "--text", text, "--out", out_path,
               "--lang", lang, "--motor", secilen_motor]
        if profil:   # profil kendi referansını seçer (voice referansının yerine geçer)
            cmd += ["--profil", profil]
        elif ref_path and os.path.exists(ref_path):
            cmd += ["--ses", ref_path]
        if stil:
            cmd += ["--stil", stil]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode == 0 and os.path.exists(out_path) and os.path.getsize(out_path) > 0:
            label = f"VoxCPM2/{secilen_motor} (48 kHz)"
            print("[tts]", label + (f" ref={os.path.basename(ref_path)}" if ref_path else ""))
            return r
        if motor in ("voxcpm2", "trendyol"):
            # Kullanıcı açıkça bu motoru seçti; fallback yok
            return r
        print(f"[tts] VoxCPM2 başarısız, Chatterbox'a düşülüyor: {(r.stderr or '')[-200:]}")
    exe = tts_py if (tts_py and os.path.exists(tts_py)) else (
        config.TTS_PYTHON if os.path.exists(config.TTS_PYTHON) else sys.executable
    )
    cmd = [
        exe, tts_script,
        "--text", text, "--out", out_path,
        "--lang", lang,
        "--exaggeration", str(exaggeration),
        "--cfg", str(cfg),
        "--motor", "chatterbox",
    ]
    if profil:   # profil kendi referansını seçer (--ref ile birlikte verilemez)
        cmd += ["--profil", profil]
    elif ref_path and os.path.exists(ref_path):
        cmd += ["--ses" if os.path.basename(ref_path).endswith(".wav") else "--ref", ref_path]
    return subprocess.run(cmd, capture_output=True, text=True)


# TTS çıktı seviyesi: motor/profil değişince çıktı seviyesi 6-7 dB oynuyordu (ses_profilleri RAPOR.md: varsayılan erkek
# -18.4, kadın -24.6, ASMR kadın -27.2 LUFS). Sonraki adımların (lipsync, gömme, /tts) hepsi aynı seviyeyi görsün diye
# her TTS çıktısı aynı hedefe doğrusal kazançla çekilir; son yayın seviyesi (-16 LUFS) ayrıca gömmede ayarlanır.
TTS_HEDEF_LUFS = float(os.environ.get("MERT_TTS_HEDEF_LUFS", "-18.0"))
TTS_KAZANC_ARALIK_DB = 12.0   # bundan fazlası ölçüm hatası/bozuk üretim sayılır, uygulanmaz
TTS_TAVAN_DBTP = -1.5


def _tts_kazanci(olcum, hedef=None):
    """Ölçüme (lufs, tp) göre dB kazanç; ölçüm yoksa ya da kazanç makul aralık dışındaysa 0.0.
    Tepe -1.5 dBTP'yi geçmeyecek biçimde sınırlanır."""
    if olcum is None:
        return 0.0
    lufs, tp = olcum
    kazanc = min((TTS_HEDEF_LUFS if hedef is None else hedef) - lufs, TTS_TAVAN_DBTP - tp)
    return kazanc if abs(kazanc) <= TTS_KAZANC_ARALIK_DB else 0.0


def _tts_seviye_esitle(out_path: str):
    """out_path'teki TTS wav'ını TTS_HEDEF_LUFS'a doğrusal kazançla getirir (yerinde). (once, sonra) LUFS ya da None."""
    olcum = _ses_olc_dosya(out_path)
    kazanc = _tts_kazanci(olcum)
    if olcum is None or abs(kazanc) < 0.3:
        return None
    tmp = out_path + ".seviye.wav"
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", out_path, "-af", f"volume={kazanc:.2f}dB",
                        "-c:a", "pcm_s16le", tmp], capture_output=True)
    if r.returncode != 0 or not os.path.exists(tmp):
        try:
            os.remove(tmp)
        except OSError:
            pass
        return None
    os.replace(tmp, out_path)
    print(f"[tts] seviye eşitlendi: {olcum[0]:.1f} -> {olcum[0] + kazanc:.1f} LUFS ({kazanc:+.1f} dB)")
    return olcum[0], olcum[0] + kazanc


def _tts_worker(*args, **kw):
    """_tts_worker_ham + çıktı seviyesi eşitleme (başarılıysa)."""
    r = _tts_worker_ham(*args, **kw)
    out_path = args[1] if len(args) > 1 else kw.get("out_path")
    if getattr(r, "returncode", 1) == 0 and out_path and os.path.exists(out_path):
        try:
            _tts_seviye_esitle(out_path)
        except Exception as exc:  # seviye eşitleme TTS'i asla düşürmemeli
            print(f"[tts] seviye eşitleme atlandı: {exc}")
    return r


# Yayın seviyesi (sfx_miks.py ile aynı değerler; test eşitliği denetler). Efekt eklenmeyen işler de
# (yalnız TTS/lipsync) -16 LUFS / <= -1.5 dBTP çıksın: QC kapısı -23..-9 LUFS ve <= -1 dBTP ister.
SES_HEDEF_LUFS = -16.0
SES_TAVAN_DBTP = -1.5
SES_QC_MIN_LUFS = -23.0


def _ses_olc_dosya(audio_path: str):
    """Ses dosyasının entegre loudness'ı (LUFS) ve true peak'i (dBTP). Ölçülemez/sessizse None."""
    try:
        r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", audio_path, "-vn",
                            "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                           capture_output=True, timeout=300)
    except (subprocess.TimeoutExpired, OSError):
        return None
    metin = r.stderr.decode(errors="replace")
    try:
        js = _json.loads(metin[metin.rindex("{"):metin.rindex("}") + 1])
        lufs, tp = float(js["input_i"]), float(js["input_tp"])
    except (ValueError, KeyError):
        return None
    if not (math.isfinite(lufs) and math.isfinite(tp)) or lufs < -70:
        return None
    return lufs, tp


def _ses_seviye_filtresi(olcum) -> str:
    """Ölçüme göre ffmpeg ses filtresi: önce doğrusal kazanç (dinamik bozulmaz), tepe sınırı yüzünden
    QC alt sınırına ulaşılamıyorsa true-peak limitli loudnorm. Ölçüm yoksa boş."""
    if olcum is None:
        return ""
    lufs, tp = olcum
    kazanc = min(SES_HEDEF_LUFS - lufs, SES_TAVAN_DBTP - tp)
    if lufs + kazanc < SES_QC_MIN_LUFS + 0.5:
        return f"loudnorm=I={SES_HEDEF_LUFS}:TP={SES_TAVAN_DBTP}:LRA=11,aresample=48000"
    return f"volume={kazanc:.2f}dB"


def _audio_embed_worker(video_path: str, audio_path: str, out_path: str):
    """ffmpeg ile ses gömer — video süresi korunur, kısa ses apad ile uzatılır. GPU gerektirmez.
    Ses yayın seviyesine (-16 LUFS, <= -1.5 dBTP) getirilir."""
    video_dur = _video_duration(video_path)
    olcum = _ses_olc_dosya(audio_path)
    seviye = _ses_seviye_filtresi(olcum)
    if olcum is not None:
        print(f"[ses] seviye {olcum[0]:.1f} LUFS, tepe {olcum[1]:.1f} dBTP -> {seviye}")
    cmd = ["ffmpeg", "-y", "-i", video_path, "-i", audio_path,
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
           "-af", f"{seviye},apad" if seviye else "apad",
           "-movflags", "+faststart"]
    if video_dur > 0:
        cmd += ["-t", str(video_dur)]
    cmd.append(out_path)
    return subprocess.run(cmd, capture_output=True)


LATENTSYNC_PY = "/workspace/envs/latentsync/bin/python"
SFX_PY = "/workspace/pyenv/bin/python"


def _sfx_worker(video_path: str, olaylar: list, out_path: str, kaynak: str = None, muzik_turu: str = None,
                gecis_sn=None):
    """Prompttaki ses tarifinden efekt üretip (AudioLDM2) videoya karıştırır. Betik yoksa None."""
    betik = os.path.join(config.RUNPOD_DIR, "sfx_miks.py")
    py = SFX_PY if os.path.exists(SFX_PY) else sys.executable
    if not os.path.exists(betik):
        return None
    try:
        r = subprocess.run([py, betik, "--video", video_path, "--olaylar", _json.dumps(olaylar, ensure_ascii=False),
                            "--out", out_path] + (["--kaynak", kaynak] if kaynak else [])
                           + (["--muzik-turu", muzik_turu] if muzik_turu else [])
                           + (["--gecis", ",".join(f"{float(g):.3f}" for g in gecis_sn)] if gecis_sn else []),
                           capture_output=True, text=True, timeout=900)
    except (subprocess.TimeoutExpired, OSError) as exc:
        return subprocess.CompletedProcess([betik], 1, "", f"sfx_miks çalıştırılamadı: {exc}")
    # Efektin hangi saniyeye kondu ve neye göre (parlama/pencere) bilgisi sunucu günlüğünde görünsün.
    for satir in (r.stdout or "").splitlines():
        if satir.startswith("[sfx]"):
            print(satir)
    return r


def _yuz_kontrol_worker(video_path: str):
    """LatentSync'in kendi yüz algılayıcısıyla örnek karelerde yüz var mı?
    True: var, False: hiçbir örnek karede yok (lipsync kesin düşer), None: kontrol yapılamadı."""
    betik = os.path.join(config.RUNPOD_DIR, "yuz_kontrol.py")
    if not (os.path.exists(betik) and os.path.exists(LATENTSYNC_PY)):
        return None
    try:
        r = subprocess.run([LATENTSYNC_PY, betik, video_path], capture_output=True, text=True, timeout=180)
    except (subprocess.TimeoutExpired, OSError) as exc:
        print(f"[lipsync] yüz kontrolü yapılamadı: {exc}")
        return None
    sonuc = next((s for s in reversed((r.stdout or "").splitlines()) if s.startswith("YUZ=")), f"çıkış {r.returncode}")
    print(f"[lipsync] yüz kontrolü: {sonuc}")
    return {0: True, 2: False}.get(r.returncode)


def _lipsync_worker(video_path: str, audio_path: str, out_path: str, lipsync_script: str):
    """Lipsync subprocess. Thread'de çalışır."""
    return subprocess.run(
        ["bash", lipsync_script, video_path, audio_path, out_path],
        capture_output=True, text=True,
    )


# /upscale ve 1080p büyütmede Wan CPU'ya taşınırken alt süreç (hd60 → SeedVR2/ESRGAN + RIFE)
# için RAM'de bırakılması gereken pay. A40 pod'unda konteyner sınırı 50 GB: Wan (~28 GB GPU'dan
# gelen + ~11 GB zaten CPU'daki metin kodlayıcı) + SeedVR2 bu sınırı aşıp sunucuyu OOM-kill
# ediyordu (cgroup memory.events oom_kill, memory.peak = memory.max).
ALT_SUREC_RAM_PAYI = int(float(os.environ.get("MERT_ALT_SUREC_RAM_GB", "20")) * 2**30)


def _dosya_oku(yol: str):
    try:
        with open(yol) as f:
            return f.read()
    except OSError:
        return None


def _kullanilabilir_ram():
    """Bu süreç için gerçekten kullanılabilir RAM (bayt): konteyner (cgroup v2/v1) sınırına kalan
    ile makinenin MemAvailable'ının küçüğü. Geri kazanılabilir sayfa önbelleği (inactive_file)
    kullanılabilir sayılır. Ölçülemezse None."""
    adaylar = []
    for sinir_f, kullanim_f, stat_f, anahtar in (
        ("/sys/fs/cgroup/memory.max", "/sys/fs/cgroup/memory.current",
         "/sys/fs/cgroup/memory.stat", "inactive_file"),
        ("/sys/fs/cgroup/memory/memory.limit_in_bytes", "/sys/fs/cgroup/memory/memory.usage_in_bytes",
         "/sys/fs/cgroup/memory/memory.stat", "total_inactive_file"),
    ):
        sinir, kullanim = _dosya_oku(sinir_f), _dosya_oku(kullanim_f)
        if sinir is None or kullanim is None:
            continue
        sinir = sinir.strip()
        try:
            if sinir == "max" or int(sinir) >= 1 << 60:  # v2 "max" / v1 sınırsız (~2^63)
                break
            atil = 0
            for satir in (_dosya_oku(stat_f) or "").splitlines():
                ad, _, deger = satir.partition(" ")
                if ad == anahtar:
                    atil = int(deger)
                    break
            adaylar.append(int(sinir) - (int(kullanim) - atil))
        except ValueError:
            continue
        break
    for satir in (_dosya_oku("/proc/meminfo") or "").splitlines():
        if satir.startswith("MemAvailable:"):
            try:
                adaylar.append(int(satir.split()[1]) * 1024)
            except (IndexError, ValueError):
                pass
            break
    return min(adaylar) if adaylar else None


def _pipe_gpu_bayt(pipe) -> int:
    """PIPE'ın GPU'daki parametre + buffer boyutu (CPU'ya taşınınca RAM'de kaplayacağı yer)."""
    toplam = 0
    for m in (getattr(pipe, "components", None) or {}).values():
        if not isinstance(m, torch.nn.Module):
            continue
        for t in list(m.parameters()) + list(m.buffers()):
            if t.is_cuda:
                toplam += t.numel() * t.element_size()
    return toplam


def _wan_cpu_offload_worker():
    """Wan pipeline'i CPU'ya tasir; hd60/upscale icin VRAM bosaltir (~39 GiB).
    I2V modunda atlanır: enable_model_cpu_offload() hook'ları .to() çağrısıyla bozulur.
    RAM, Wan + alt süreç payını (ALT_SUREC_RAM_PAYI) karşılamıyorsa CPU'ya taşımak sunucuyu
    OOM-kill ettirir: bu durumda PIPE tamamen boşaltılır, _wan_gpu_reload_worker diskten yükler."""
    if _offload_hook_var(state.PIPE):
        print("[vram] CPU offload hook'ları aktif: cpu offload atlandı")
        return
    gerek = _pipe_gpu_bayt(state.PIPE)
    bos = _kullanilabilir_ram()
    if bos is not None and bos - gerek < ALT_SUREC_RAM_PAYI:
        print(f"[vram] RAM yetersiz (kullanılabilir {bos / 2**30:.1f} GB, Wan {gerek / 2**30:.1f} GB "
              f"+ alt süreç payı {ALT_SUREC_RAM_PAYI / 2**30:.0f} GB): CPU'ya taşımak yerine PIPE boşaltılıyor")
        _wan_lipsync_offload_worker()
        return
    t0 = time.time()
    state.PIPE.to("cpu")
    torch.cuda.empty_cache()
    print(f"[vram] Wan pipeline CPU'ya offload edildi ({time.time()-t0:.1f}s)")


def _wan_gpu_reload_worker():
    """Wan pipeline'i GPU'ya yeniden yukler.
    I2V modunda atlanır: .to('cuda') enable_model_cpu_offload hook'larını devre dışı bırakır (diffusers pipeline_utils:514)."""
    if state.PIPE is None:
        # _wan_cpu_offload_worker RAM yetmediği için PIPE'ı boşalttı: diskten (snapshot) yükle
        _wan_lipsync_reload_worker()
        return
    if _offload_hook_var(state.PIPE):
        # hizlandir.calistir OOM sonrası enable_model_cpu_offload'a geçmiş olabilir: .to('cuda')
        # hook'ları etkisizleştirip metin kodlayıcı dahil her şeyi GPU'ya yığar, sonraki her
        # istek OOM olur (calistir ikinci kez geri düşmez). Hook'lar zaten gerekeni taşır.
        print("[vram] CPU offload hook'ları aktif: gpu reload atlandı")
        return
    t0 = time.time()
    if getattr(state.PIPE, "_metin_mekik", False):
        # hizlandir.yerlestir("gpu") düzeni: metin kodlayıcı CPU'da durur, yalnızca prompt
        # kodlanırken GPU'ya gelir. PIPE.to('cuda') onu da (~11 GB) taşırdı; geçici tepe
        # bile olmasın diye bileşenler tek tek taşınıyor, metin kodlayıcı CPU'da kalıyor.
        for ad, m in (getattr(state.PIPE, "components", None) or {}).items():
            if ad != "text_encoder" and isinstance(m, torch.nn.Module):
                m.to("cuda")
    else:
        state.PIPE.to("cuda")
    print(f"[vram] Wan pipeline GPU'ya yeniden yuklendi ({time.time()-t0:.1f}s)")


def _offload_hook_var(pipe) -> bool:
    """enable_model_cpu_offload / sequential offload accelerate hook'u takılı mı?"""
    bilesenler = getattr(pipe, "components", None) or {}
    return any(isinstance(m, torch.nn.Module) and hasattr(m, "_hf_hook") for m in bilesenler.values())


def _wan_lipsync_offload_worker():
    """Lipsync icin tam VRAM bosaltir: del+gc. .to('cpu') yeterli degil — LatentSync 28 GiB gerektirir."""
    t0 = time.time()
    # Snapshot thread PIPE'a referans tutar; bitmeden del etmek VRAM'i bosaltmaz.
    if state._SNAP_THREAD is not None and state._SNAP_THREAD.is_alive():
        print("[vram] Snapshot thread bitmesi bekleniyor (LatentSync icin VRAM)...")
        state._SNAP_THREAD.join()
    if state.PIPE is not None:
        del state.PIPE
        state.PIPE = None
    # torch.compile (hizlandir.derle) sonrası dynamo önbelleği derlenmiş blokların modüllerine
    # güçlü referans tutar (torch 2.4'te pod'da doğrulandı): reset olmadan del sonrası Wan
    # VRAM'de ~38 GB kalıyor, diskten yeniden yükleme CUDA OOM verip sunucu "loading"de
    # takılıyordu. Yeniden yüklemede hizlandir.derle tekrar uygulanır (ilk istek yeniden derler).
    _dynamo = sys.modules.get("torch._dynamo")
    if _dynamo is not None:
        try:
            _dynamo.reset()
        except Exception as exc:  # reset başarısızsa da silmeye devam
            print(f"[vram] UYARI: torch._dynamo.reset başarısız: {exc}")
    gc.collect()
    torch.cuda.empty_cache()
    kalan = torch.cuda.memory_allocated() if torch.cuda.is_available() else 0
    print(f"[vram] Wan PIPE silindi, VRAM bosaltildi ({time.time()-t0:.1f}s, "
          f"kalan ayrilmis {kalan / 2**30:.1f} GB)")
    if kalan > 4 * 2**30:
        print("[vram] UYARI: PIPE silindi ama VRAM boşalmadı; bir yer hâlâ Wan'a referans tutuyor")


def _wan_lipsync_reload_worker():
    """Lipsync sonrasi Wan'i diskten yeniden yukler. Hata olursa loglanir; sonraki istek yeniden dener."""
    t0 = time.time()
    try:
        model_loader.load_model_tracked()
        state._PIPE_RELOAD_FAILED = False
        print(f"[vram] Wan diskten yeniden yuklendi ({time.time()-t0:.1f}s)")
    except Exception as exc:
        state._PIPE_RELOAD_FAILED = True
        print(f"[vram] HATA: Wan diskten yeniden yukleme basarisiz: {exc}; sonraki istek yeniden deneyecek")


def tembel_yukleme() -> bool:
    """WAN_TEMBEL_YUKLEME (varsayılan açık): büyütme/lipsync/SFX için VRAM'den çıkarılan Wan iş bitmeden
    geri yüklenmez; bir sonraki üretim (_wan_hazirla) yükler. Eskiden tek işte 3 kez yükleniyordu
    (büyütme sonrası GPU'ya, lipsync sonrası diskten ~100 sn, SFX sonrası GPU'ya). 0 = eski davranış."""
    return os.environ.get("WAN_TEMBEL_YUKLEME", "1").strip().lower() not in ("0", "false", "hayir", "hayır", "off")


def _wan_gpuda_mi(pipe) -> bool:
    """Wan'ın ağır bileşeni (transformer) GPU'da mı? (metin kodlayıcı mekik düzeninde CPU'da durabilir)"""
    m = getattr(pipe, "transformer", None)
    if not isinstance(m, torch.nn.Module):
        return True  # bilinmiyorsa dokunma
    for t in m.parameters():
        return bool(t.is_cuda)
    return True


def _wan_is_sonu_worker():
    """Büyütme/SFX sonrası (_wan_cpu_offload_worker'ın karşılığı): tembel modda yükleme bir sonraki üretime kalır."""
    if tembel_yukleme():
        state._WAN_TEMBEL_BIRAKILDI = True
        print("[vram] Wan VRAM dışında bırakıldı (tembel yükleme): bir sonraki üretimde yüklenecek")
        return
    _wan_gpu_reload_worker()


def _wan_lipsync_is_sonu_worker():
    """Lipsync sonrası (_wan_lipsync_offload_worker'ın karşılığı): tembel modda diskten yükleme sonraki üretime kalır."""
    if tembel_yukleme():
        state._WAN_TEMBEL_BIRAKILDI = True
        print("[vram] Wan silindi, diskten yükleme bir sonraki üretime bırakıldı (tembel yükleme)")
        return
    _wan_lipsync_reload_worker()


def _wan_hazirla():
    """Üretimden hemen önce (GPU kilidi içinde, iş parçacığında): tembel bırakılan Wan'ı geri getirir.
    PIPE yoksa diskten, CPU'daysa GPU'ya taşır. Wan zaten GPU'daysa hiçbir şey yapmaz."""
    if state.PIPE is None:
        if not (state._WAN_TEMBEL_BIRAKILDI or state._PIPE_RELOAD_FAILED):
            return  # başlangıç yüklemesi sürüyor/başarısız: çağıran 503 yolunu zaten ele alır
        _wan_lipsync_reload_worker()
        if state.PIPE is None:
            raise RuntimeError("Wan diskten yeniden yüklenemedi (bkz. günlük); sonraki istek yeniden dener")
    elif not _offload_hook_var(state.PIPE) and not _wan_gpuda_mi(state.PIPE):
        _wan_gpu_reload_worker()
    state._WAN_TEMBEL_BIRAKILDI = False


# ---------------------------------------------------------------------------
# Görsel QC (2. katman) + re-roll kararı — Wan üretiminden SONRA, büyütmeden (ESRGAN/SeedVR2) ÖNCE.
# Bozuk/bulanık/prompta uymayan klip pahalı büyütmeye girmeden farklı seed ile yeniden üretilir.
# MERT_VISION_QC=0 kapatır; MERT_VISION_MAX_DENEME toplam üretim sayısı (varsayılan 2 = en çok 1 re-roll);
# MERT_VISION_CLIP=0 CLIP prompt uyumunu kapatır (titreme/bulanıklık yine bakılır).
# ---------------------------------------------------------------------------
REROLL_SEED_ADIMI = 1000003  # re-roll seed'i: seed + adım*(deneme-1); küçük adım komşu, benzer gürültü verir
_VISION_SKORLAYICI = None    # None: denenmedi; False: yüklenemedi (bir daha denenmez); aksi halde fonksiyon
_VISION_CLIP_DENEME = 0      # geçici hatalarda (meta tensör yarışı) en çok 3 deneme
_VISION_POZ = None           # MediaPipe poz çıkarıcı (kadraj + anatomi QC); aynı önbellek kuralı


def _ortam_acik(ad: str, varsayilan: str = "1") -> bool:
    return os.environ.get(ad, varsayilan).strip().lower() not in ("0", "false", "hayir", "hayır", "off", "")


# Toplam üretim sayısı = qc_kapisi.MAX_RETRY (Mert kararı, 12 Ara: sabit sınır 2 = ilk üretim + 1 re-roll;
# eskiden 4'tü, 2-3 dk hedefinde re-roll başına ~1-2 dk GPU). Hiçbiri geçmezse best-of-N (server_main).
# MERT_VISION_MAX_DENEME ile hâlâ değiştirilebilir.
VISION_MAX_DENEME = 2


def vision_max_deneme() -> int:
    try:
        return max(1, int(os.environ.get("MERT_VISION_MAX_DENEME", str(VISION_MAX_DENEME))))
    except ValueError:
        return VISION_MAX_DENEME


def _vision_skorlayici():
    """CLIP skorlayıcı (CPU; VRAM Wan'a ayrılı). Bir kez yüklenir; yüklenemezse uyum kontrolü atlanır."""
    global _VISION_SKORLAYICI, _VISION_CLIP_DENEME
    if _VISION_SKORLAYICI is None:
        if not _ortam_acik("MERT_VISION_CLIP"):
            _VISION_SKORLAYICI = False
        else:
            try:
                import qc_kapisi
                _VISION_SKORLAYICI = qc_kapisi.clip_skorlayici(device="cpu")
                print("[vision-qc] CLIP skorlayıcı hazır (CPU)")
            except Exception as exc:
                _VISION_CLIP_DENEME += 1
                # meta tensör hatası eşzamanlı yüklemeden kaynaklanır (geçici): sonraki klipte yeniden dene
                gecici = "meta tensor" in str(exc) and _VISION_CLIP_DENEME < 3
                _VISION_SKORLAYICI = None if gecici else False
                print(f"[vision-qc] CLIP yüklenemedi{' (yeniden denenecek)' if gecici else ''}, "
                      f"prompt uyumu bu klipte atlanacak: {str(exc)[:200]}")
    return _VISION_SKORLAYICI or None


def _vision_poz():
    """MediaPipe Pose (CPU). Bir kez yüklenir; mediapipe yoksa kadraj/anatomi kontrolleri atlanır."""
    global _VISION_POZ
    if _VISION_POZ is None:
        if not _ortam_acik("MERT_VISION_POZ"):
            _VISION_POZ = False
        else:
            try:
                import qc_kapisi
                _VISION_POZ = qc_kapisi.poz_skorlayici()
                print("[vision-qc] poz çıkarıcı hazır (CPU): kadraj + anatomi kontrolü açık")
            except Exception as exc:
                _VISION_POZ = False
                print(f"[vision-qc] poz çıkarıcı yüklenemedi, kadraj/anatomi atlanacak: {str(exc)[:200]}")
    return _VISION_POZ or None


def _vision_qc_metni(prompt) -> str:
    """Klip başına prompt listesi gelirse ilki (CLIP 77 token ile keser; ilk klip açılış sahnesi)."""
    if isinstance(prompt, (list, tuple)):
        prompt = next((p for p in prompt if p), "")
    return str(prompt or "")


def _vision_qc_worker(path: str, prompt=None, ses_bekleniyor=None) -> dict:
    """qc_kapisi.run_vision_qc sarmalayıcısı. ASLA istisna fırlatmaz: QC hatası üretimi durdurmamalı
    (sonuç {"pass": True, "reroll": False, "skipped": True, ...} olur)."""
    if not _ortam_acik("MERT_VISION_QC"):
        return {"pass": True, "reroll": False, "skipped": True, "reason": "kapali", "errors": []}
    try:
        import qc_kapisi
        sonuc = qc_kapisi.run_vision_qc(path, prompt=_vision_qc_metni(prompt) or None,
                                        ses_bekleniyor=ses_bekleniyor,
                                        scorer=_vision_skorlayici(), poz=_vision_poz())
    except Exception as exc:   # Mert kararı (V3.1): QC hatası sessizce geçmez -> RED + reroll
        print(f"[vision-qc] beklenmedik hata: {exc}")
        return {"pass": False, "reroll": True, "reason": f"hata: {exc}"[:200],
                "errors": [f"vision_qc_error: {type(exc).__name__}: {exc}"[:200]]}
    print(f"[vision-qc] {'GEÇTİ' if sonuc.get('pass') else 'KALDI'} {sonuc.get('errors') or ''} "
          f"({sonuc.get('elapsed_secs')} sn)")
    if sonuc.get("uyarilar"):
        print(f"[vision-qc] UYARI: {'; '.join(sonuc['uyarilar'])}")
    return sonuc


def vision_reroll(vision: dict, deneme: int, turbo: bool = False) -> bool:
    """Bu sonuçla yeniden üretilsin mi? deneme: şu ana kadarki üretim sayısı (1'den).

    turbo=True: yalnız kritik hatada (kırık dosya / siyah-beyaz ekran) ve en çok 1 re-roll
    (qc_kapisi.TURBO_MAX_RETRY); sinema modu (turbo=False) eskisi gibi her QC hatasında re-roll."""
    try:
        import qc_kapisi
        return qc_kapisi.reroll_karari(vision, deneme, max_deneme=vision_max_deneme(), turbo=turbo)
    except Exception:
        return False


def vision_ozet(vision: dict, deneme: int) -> dict:
    """/status için kısa özet."""
    return {"pass": bool(vision.get("pass", True)), "errors": list(vision.get("errors") or []),
            "deneme": deneme, "skipped": bool(vision.get("skipped")),
            "elapsed_secs": vision.get("elapsed_secs"),
            "uyarilar": list(vision.get("uyarilar") or []),
            "ses_icerigi_denetlendi": vision.get("ses_icerigi_denetlendi")}
