"""Thread worker fonksiyonları ve yardımcı araçlar."""
import asyncio
import gc
import os
import shutil
import subprocess
import sys
import tempfile
import time

import torch
from PIL import Image

import config
import state


async def _in_thread(func, *args):
    """Senkron fonksiyonu thread pool'da calistirir; event loop serbest kalir."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, func, *args)


def _frames_to_mp4(frames_data, path_out: str, tmpdir: str):
    """PIL/numpy karelerini 16fps MP4'e yazar."""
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
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path_out],
            check=True, capture_output=True
        )
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode(errors="replace")[-500:]
        print(f"[frames_to_mp4] ffmpeg hatasi: {stderr}")
        raise RuntimeError(f"ffmpeg MP4 yazma hatasi: {stderr}") from e


def _rife_to_60(path_raw: str, path_32: str, path_60: str) -> bool:
    """16fps ham MP4'u RIFE x2 + ffmpeg ile 60fps'e donusturur. Basarisizsa False."""
    if not os.path.exists(config.RIFE_SCRIPT):
        print(f"[rife] Script bulunamadi: {config.RIFE_SCRIPT}")
        return False
    try:
        subprocess.run(
            [sys.executable, config.RIFE_SCRIPT,
             "--video", path_raw, "--multi", "2", "--out", path_32],
            check=True, capture_output=True
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", path_32,
             "-vf", "fps=60",
             "-c:v", "libx264", "-preset", "fast",
             "-crf", "18", "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", path_60],
            check=True, capture_output=True
        )
        return True
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode(errors="replace")[-400:]
        print(f"[rife] Hata: {stderr}")
        return False


def generate_clips_worker(
    final_prompt: str, negative: str,
    width: int, height: int, clip_frames: int, n_clips: int,
    steps: int, guidance: float, seed: int, ts: str, uid: str,
    job=None,
):
    """GPU uretim dongusu + RIFE. Event loop'u bloke etmemek icin thread'de calisir."""
    clip_60_paths: list = []
    intermediates: list = []

    for clip_idx in range(n_clips):
        if job is not None:
            job["stage"]    = f"klip {clip_idx+1}/{n_clips} uretiliyor"
            job["progress"] = 10 + int(60 * clip_idx / n_clips)
        gen = torch.Generator("cpu").manual_seed(seed + clip_idx)
        result = state.PIPE(
            prompt=final_prompt,
            negative_prompt=negative,
            height=height, width=width,
            num_frames=clip_frames,
            num_inference_steps=steps,
            guidance_scale=guidance,
            generator=gen,
        )
        frames_data = result.frames[0]
        del result
        gc.collect()
        torch.cuda.empty_cache()

        pfx      = os.path.join(config.OUTPUT_DIR, f"wan_{ts}_{uid}_c{clip_idx}")
        path_raw = pfx + "_raw16.mp4"
        path_32  = pfx + "_32fps.mp4"
        path_60  = pfx + "_60fps.mp4"
        intermediates.extend([path_raw, path_32])

        tmpdir = tempfile.mkdtemp()
        try:
            _frames_to_mp4(frames_data, path_raw, tmpdir)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

        if _rife_to_60(path_raw, path_32, path_60):
            clip_60_paths.append(path_60)
        else:
            shutil.move(path_raw, path_60)
            clip_60_paths.append(path_60)

        print(f"[generate] Clip {clip_idx+1}/{n_clips} hazir")

    return clip_60_paths, intermediates


def concat_and_postprocess_worker(
    clip_60_paths: list, intermediates: list,
    path: str, duration: float, ts: str, uid: str, resolution: str,
):
    """Concat (GPU kullanmaz). Thread'de çalışır. 1080p büyütme ayrı: hd60_worker (GPU kilidi içinde)."""
    if len(clip_60_paths) == 1:
        shutil.move(clip_60_paths[0], path)
        # BUG-3 FIX: tek clip'te de ara dosyaları temizle
        for p in intermediates:
            try:
                os.remove(p)
            except FileNotFoundError:
                pass
    else:
        concat_txt = os.path.join(config.OUTPUT_DIR, f"wan_{ts}_{uid}_list.txt")
        with open(concat_txt, 'w') as f:
            for p in clip_60_paths:
                f.write(f"file '{p}'\n")
        all_intermediates = list(intermediates) + [concat_txt] + list(clip_60_paths)

        concat_cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt]
        if duration > 0:
            concat_cmd += ["-t", str(duration)]
        concat_cmd += ["-c", "copy", "-movflags", "+faststart", path]
        try:
            subprocess.run(concat_cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            stderr = (e.stderr or b"").decode(errors="replace")[-400:]
            raise RuntimeError(f"Video birlestirme hatasi: {stderr}")

        for p in all_intermediates:
            try:
                os.remove(p)
            except FileNotFoundError:
                pass
    return path


def hd60_worker(path: str) -> str:
    """1080p 60fps büyütme (Real-ESRGAN + RIFE). İKİSİ DE GPU kullanır: GPU kilidi İÇİNDE çağrılmalı."""
    hd60_out = path.replace(".mp4", "_1080p60.mp4")
    print(f"[generate] 1080p pipeline basliyor: {path} -> {hd60_out}")
    try:
        subprocess.run(
            [sys.executable, config.HD60_PY, "--video", path, "--out", hd60_out],
            check=True, capture_output=True
        )
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode(errors="replace")[-500:]
        raise RuntimeError(f"1080p upscale hatasi: {stderr}")
    # 480p ara çıktıyı sil (her 1080p isteğinde disk sızıntısı oluyordu)
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    return hd60_out


def shorts_inference_worker(
    prompt: str, negative: str,
    width: int, height: int, n_frames: int, steps: int, guidance: float, seed: int,
):
    """Shorts icin GPU uretimi. Thread'de calisir."""
    gen = torch.Generator("cpu").manual_seed(seed)
    result = state.PIPE(
        prompt=prompt, negative_prompt=negative,
        height=height, width=width,
        num_frames=n_frames, num_inference_steps=steps,
        guidance_scale=guidance, generator=gen,
    )
    frames = result.frames[0]
    del result
    gc.collect()
    torch.cuda.empty_cache()
    return frames


def shorts_encode_worker(frames, path: str):
    """Kare listesini 60fps MP4'e kodlar. Thread'de calisir."""
    tmpdir = tempfile.mkdtemp()
    try:
        for i, fr in enumerate(frames):
            if hasattr(fr, 'save'):
                img = fr
            else:
                # BUG-15 FIX: Wan2.1 float32 [0,1] döndürür; fromarray uint8 bekler
                import numpy as _np
                arr = _np.array(fr)
                if arr.dtype != _np.uint8:
                    arr = (arr.clip(0, 1) * 255).astype(_np.uint8)
                img = Image.fromarray(arr)
            img.save(os.path.join(tmpdir, f"{i:05d}.png"))
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-framerate", "16",
                 "-i", os.path.join(tmpdir, "%05d.png"),
                 "-vf", "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path],
                check=True, capture_output=True
            )
        except subprocess.CalledProcessError as e:
            stderr = (e.stderr or b"").decode(errors="replace")[-400:]
            raise RuntimeError(f"Shorts ffmpeg hatasi: {stderr}")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def upscale_worker(input_path: str, output_path: str, seedvr2_ready: bool):
    """SeedVR2 veya ESRGAN upscale. Thread'de çalışır.
    SeedVR2, hd60.py üzerinden çağrılır: inference_cli.py'nin gerçek argümanları (konumsal video, --model_dir,
    --dit_model ...) orada doğru; eski doğrudan çağrı (--input/--model_path/--upscale) her seferinde hata verip
    sessizce ESRGAN'a düşüyordu. hd60.py SeedVR2 OOM olursa kendisi ESRGAN'a düşer ve UPSCALER= satırı basar."""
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


def tts_worker(text: str, out_path: str, lang: str, exaggeration: float, cfg: float, tts_script: str):
    """TTS subprocess. Thread'de çalışır."""
    # Chatterbox yalnızca /workspace/envs/tts ortamında kurulu; sunucunun python'unda yok
    exe = config.TTS_PYTHON if os.path.exists(config.TTS_PYTHON) else sys.executable
    result = subprocess.run(
        [exe, tts_script,
         "--text", text, "--out", out_path,
         "--lang", lang,
         "--exaggeration", str(exaggeration),
         "--cfg", str(cfg)],
        capture_output=True, text=True,
    )
    return result


def lipsync_worker(video_path: str, audio_path: str, out_path: str, lipsync_script: str):
    """Lipsync subprocess. Thread'de calisir."""
    result = subprocess.run(
        ["bash", lipsync_script, video_path, audio_path, out_path],
        capture_output=True, text=True,
    )
    return result


def audio_embed_worker(video_path: str, audio_path: str, out_path: str):
    """ffmpeg AAC ses gome -- LatentSync basarisiz oldugunda fallback. Thread'de calisir."""
    result = subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-i", audio_path,
         "-c:v", "copy", "-c:a", "aac", "-shortest", out_path],
        capture_output=True, text=True,
    )
    return result
