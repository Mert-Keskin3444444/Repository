#!/usr/bin/env python3
"""Tarayıcıdan video üretim arayüzü. Model bir kez yüklenir, sonraki videolar hızlı çıkar.
Çalıştır: bash /workspace/video/arayuz.sh   ->  RunPod'da Connect > HTTP 7860"""
import os, subprocess, sys, time
import gradio as gr
import torch
from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline
from diffusers.utils import export_to_video

_D = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_D, os.path.dirname(_D)]  # pod: /workspace/video, depo: video/
from generate import FAST_LORA, MODELS, WAN_NEGATIVE

OUT = "/workspace/video/outputs"; os.makedirs(OUT, exist_ok=True)
SESLER = "/workspace/video/sesler"; HAZIR_SES = "Hazır ses (Chatterbox)"


def kayitli_sesler():
    return sorted(f[:-4] for f in os.listdir(SESLER) if f.endswith(".wav")) if os.path.isdir(SESLER) else []
MID = MODELS["wan14b"]
print("[+] Model yükleniyor (yalnızca bir kez, ~3 dk) ...")
vae = AutoencoderKLWan.from_pretrained(MID, subfolder="vae", torch_dtype=torch.float32)
pipe = WanPipeline.from_pretrained(MID, vae=vae, torch_dtype=torch.bfloat16)
pipe.load_lora_weights(os.path.dirname(FAST_LORA), weight_name=os.path.basename(FAST_LORA), adapter_name="lightx2v"); pipe.fuse_lora(lora_scale=1.0); pipe.unload_lora_weights()
pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=5.0)
pipe.enable_model_cpu_offload(); pipe.vae.enable_tiling()
print("[✓] Model hazır")


def uret(prompt, cozunurluk, saniye, akici, seslendirme, ses_adi, seed, progress=gr.Progress(track_tqdm=True)):
    if not prompt.strip():
        raise gr.Error("Lütfen bir açıklama yazın (İngilizce en iyi sonucu verir).")
    t0 = time.time()
    w, h = (1280, 720) if cozunurluk == "720p" else (832, 480)
    frames = int(saniye * 16) // 4 * 4 + 1
    seed = int(seed) if seed >= 0 else int(time.time()) % 100000
    kare = pipe(prompt=prompt, negative_prompt=WAN_NEGATIVE, height=h, width=w, num_frames=frames,
                num_inference_steps=4, guidance_scale=1.0,
                generator=torch.Generator("cpu").manual_seed(seed)).frames[0]
    ad = f"{OUT}/arayuz_{time.strftime('%Y%m%d_%H%M%S')}_{cozunurluk}_seed{seed}"
    yol = ad + ".mp4"; export_to_video(kare, yol, fps=16)
    if akici:
        subprocess.run([sys.executable, "/workspace/video/rife_interp.py", "--video", yol, "--out", ad + "_akici.mp4"], check=True)
        yol = ad + "_akici.mp4"
    if seslendirme.strip():
        wav = ad + ".wav"
        komut = ["/workspace/envs/tts/bin/python", "/workspace/video/tts.py", "--text", seslendirme, "--out", wav]
        if ses_adi and ses_adi != HAZIR_SES:
            komut += ["--ses", ses_adi]          # kendi klonlanmış sesiniz (VoxCPM2)
        subprocess.run(komut, check=True)
        sesli = ad + "_sesli.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", yol, "-i", wav, "-c:v", "copy", "-c:a", "aac", sesli], check=True)
        yol = sesli
    return yol, f"Hazır: {time.time() - t0:.0f} sn · seed {seed} · {os.path.basename(yol)}"


with gr.Blocks(title="Video Üretici") as ui:
    gr.Markdown("## 🎬 Video Üretici (Wan2.1-14B, hızlı mod)")
    with gr.Row():
        with gr.Column():
            p = gr.Textbox(label="Video açıklaması (İngilizce)", lines=4,
                           value="A red fox running through a snowy forest at sunrise, cinematic lighting")
            c = gr.Radio(["480p", "720p"], value="720p", label="Çözünürlük")
            s = gr.Slider(2, 5, value=5, step=1, label="Süre (saniye)")
            a = gr.Checkbox(value=True, label="Akıcılaştır (32 fps)")
            v = gr.Textbox(label="Türkçe seslendirme (boş bırakılabilir)", lines=2)
            sa = gr.Dropdown([HAZIR_SES] + kayitli_sesler(), value=HAZIR_SES, label="Ses (kaydetmek için: seslendir --ref kayit.m4a --kaydet adiniz)")
            sd = gr.Number(value=-1, label="Seed (-1 = rastgele)")
            b = gr.Button("Video üret", variant="primary")
        with gr.Column():
            o = gr.Video(label="Sonuç"); i = gr.Markdown()
    b.click(uret, [p, c, s, a, v, sa, sd], [o, i])

ui.queue().launch(server_name="0.0.0.0", server_port=7860, allowed_paths=[OUT])
