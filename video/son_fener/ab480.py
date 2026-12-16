#!/usr/bin/env python3
"""I2V A/B: ayni tohum ve ayni ilk kare ile 480p ve 720p uretim.

Wan2.1-I2V-14B-480P agirligi 480p'de egitildi; generate.py'nin yardim metni de
720p ciktida kalite kaybi olabilecegini soyluyor. Bu olcum hem hizi hem de
kaliteyi karsilastirmak icin iki klibi de birakir.
"""
import os, sys, time, types, subprocess

# Parcalanmayi azaltir, kaliteyi etkilemez
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')

VIDEO_DIR = '/workspace/video'
OUT = '/workspace/son_fener/ab480'
SRC = sys.argv[1]
PROMPT = ("A small low-poly orange egg-shaped robot lighthouse keeper with a black visor and two "
          "glowing cyan eyes turns its head and raises one simple arm, pointing out to a stormy "
          "night sea. The white stone lighthouse tower behind it sweeps a twin beam of light "
          "across the rain. Continuous real-time motion, cinematic, photorealistic lighting.")
NEG = "blurry, low quality, distorted, watermark, text, static, frozen frame, slow motion"

os.makedirs(OUT, exist_ok=True)
png = os.path.join(OUT, 'ilk_kare.png')
if not os.path.exists(png):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-sseof', '-0.2', '-i', SRC,
                    '-update', '1', '-q:v', '2', png], check=True)
print('[+] ilk kare:', png, os.path.getsize(png), 'byte', flush=True)

def mkargs(**kw):
    a = types.SimpleNamespace(
        prompt='', sablon='', ek='', negatif_turu='', dikey=True, liste=False,
        negative='', model='auto', resolution='720p', frames=0, steps=0,
        guidance=0.0, seed=42, kalite_lora='', kalite_scale=0.0, fast=True,
        i2v_720p=False, hd60=False, hd60s=False, maks=False, akici=False,
        image='', ilk_kare=False, ilk_kare_prompt='', gelistir=False,
        gelistir_llm=False, sage=False, derle=True, yerlesim='auto',
        fp8=False, vae='bf16', karo='oto', degisken_cfg=False, sinir_orani=0.0,
        turbo=False, toplu='', out=OUT)
    for k, v in kw.items():
        setattr(a, k, v)
    return a

sys.path.insert(0, VIDEO_DIR)
os.chdir(VIDEO_DIR)
import generate as gen
import torch
torch.backends.cuda.matmul.allow_tf32 = True
torch.backends.cudnn.allow_tf32 = True
torch.backends.cudnn.benchmark = True

sonuc = []
for res in ('480p', '720p'):
    print('\n===== I2V %s =====' % res, flush=True)
    a = mkargs(prompt=PROMPT, negative=NEG, resolution=res, frames=81,
               seed=42, image=png)
    t0 = time.time()
    p = gen.uret_ve_kaydet('wan14b-i2v', a)
    sn = time.time() - t0
    hedef = os.path.join(OUT, 'i2v_%s.mp4' % res)
    os.replace(p, hedef)
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                            '-show_entries', 'stream=width,height,nb_frames',
                            '-of', 'csv=p=0', hedef], capture_output=True, text=True).stdout.strip()
    print('[=] %s: %.0f sn, %s' % (res, sn, probe), flush=True)
    sonuc.append((res, sn, probe))

print('\n--- I2V A/B SONUC ---', flush=True)
for res, sn, probe in sonuc:
    print('  %-5s %6.0f sn  (adim basina %.0f sn)  %s' % (res, sn, sn / 4, probe), flush=True)
if len(sonuc) == 2:
    print('  480p hizlanma: %.2f kat' % (sonuc[1][1] / sonuc[0][1]), flush=True)
