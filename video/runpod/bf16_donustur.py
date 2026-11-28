#!/usr/bin/env python3
"""Wan2.1-T2V-14B'yi bf16 yerel kopyaya çevirir (76 GB -> 39 GB, yükleme ~2 kat hızlı).
Adım 1: metin kodlayıcı doğrudan hedefe, transformer konteyner diskine (/root/stage_tr) yazılır.
Adım 2 (--tasi): fp32 HF önbelleği silinir, transformer hedefe taşınır."""
import glob, os, shutil, sys, time
import torch
SRC = glob.glob("/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-14B-Diffusers/snapshots/*")
DST = "/workspace/models/Wan2.1-T2V-14B-bf16"; STAGE = "/root/stage_tr"
t0 = time.time()
if "--tasi" in sys.argv:
    assert os.path.exists(STAGE + "/config.json") and os.path.exists(DST + "/text_encoder/config.json")
    shutil.rmtree("/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-14B-Diffusers")
    shutil.copytree(STAGE, DST + "/transformer"); shutil.rmtree(STAGE)
    print(f"TASINDI ({time.time()-t0:.0f} sn)"); sys.exit()
src = SRC[0]; os.makedirs(DST, exist_ok=True)
for d in ["scheduler", "tokenizer", "vae"]:
    if not os.path.exists(f"{DST}/{d}"): shutil.copytree(f"{src}/{d}", f"{DST}/{d}")
shutil.copy(f"{src}/model_index.json", DST)
from transformers import UMT5EncoderModel
from diffusers import WanTransformer3DModel
if not os.path.exists(DST + "/text_encoder/config.json"):
    te = UMT5EncoderModel.from_pretrained(src, subfolder="text_encoder", torch_dtype=torch.bfloat16)
    te.save_pretrained(DST + "/text_encoder", max_shard_size="5GB"); del te
    print(f"text_encoder ok ({time.time()-t0:.0f} sn)", flush=True)
tr = WanTransformer3DModel.from_pretrained(src, subfolder="transformer", torch_dtype=torch.bfloat16)
tr.save_pretrained(STAGE, max_shard_size="5GB")
print(f"STAGED ({time.time()-t0:.0f} sn)")
