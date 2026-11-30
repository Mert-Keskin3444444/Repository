#!/usr/bin/env python3
"""
Patches musubi-tuner's wan/modules/model.py for Diffusers format compatibility.

Wan 2.1 Diffusers format uses different key names than the original WanModel.
This patch adds:
  1. _get_first_shard_path() - finds first shard in a sharded Diffusers checkpoint
  2. _remap_diffusers_to_wan() - remaps Diffusers key names to WanModel key names
  3. Patches detect_wan_sd_dtype() to handle Diffusers format
  4. Patches load_wan_model() to use shard detection, key remapping, and fp32->bf16 cast

Usage: python patch_musubi.py /path/to/musubi-tuner
"""

import sys
import os
import re

def apply(musubi_dir):
    model_path = os.path.join(musubi_dir, "src/musubi_tuner/wan/modules/model.py")
    if not os.path.exists(model_path):
        print(f"[HATA] model.py bulunamadı: {model_path}")
        sys.exit(1)

    with open(model_path, "r") as f:
        content = f.read()

    # --- 1. Add helper functions before detect_wan_sd_dtype ---
    helpers = '''

def _get_first_shard_path(path):
    import os, glob
    if os.path.isdir(path):
        shards = sorted(glob.glob(os.path.join(path, "diffusion_pytorch_model-00001-of-*.safetensors")))
        if not shards:
            shards = sorted(glob.glob(os.path.join(path, "*.safetensors")))
        if shards:
            return shards[0]
    return path


def _remap_diffusers_to_wan(sd):
    import re as _re
    if not any(k.startswith("blocks.") and "attn1" in k for k in sd):
        return sd
    logger.info("Remapping Diffusers keys to WanModel format...")
    new_sd = {}
    for key, val in sd.items():
        k = key
        k = k.replace("condition_embedder.text_embedder.linear_1.", "text_embedding.0.")
        k = k.replace("condition_embedder.text_embedder.linear_2.", "text_embedding.2.")
        k = k.replace("condition_embedder.time_embedder.linear_1.", "time_embedding.0.")
        k = k.replace("condition_embedder.time_embedder.linear_2.", "time_embedding.2.")
        k = k.replace("condition_embedder.time_proj.", "time_projection.1.")
        k = k.replace("proj_out.bias", "head.head.bias").replace("proj_out.weight", "head.head.weight")
        if k == "scale_shift_table": k = "head.modulation"
        for src, dst in [("attn1.to_k.","self_attn.k."),("attn1.to_q.","self_attn.q."),("attn1.to_v.","self_attn.v."),
                         ("attn1.to_out.0.","self_attn.o."),("attn1.norm_k.","self_attn.norm_k."),("attn1.norm_q.","self_attn.norm_q."),
                         ("attn2.to_k.","cross_attn.k."),("attn2.to_q.","cross_attn.q."),("attn2.to_v.","cross_attn.v."),
                         ("attn2.to_out.0.","cross_attn.o."),("attn2.norm_k.","cross_attn.norm_k."),("attn2.norm_q.","cross_attn.norm_q."),
                         ("ffn.net.0.proj.","ffn.0."),("ffn.net.2.","ffn.2."),("norm2.","norm3.")]:
            k = k.replace(src, dst)
        k = _re.sub(r"(blocks\\.\\d+\\.)scale_shift_table$", r"\\1modulation", k)
        new_sd[k] = val
    return new_sd

'''

    # Patch detect_wan_sd_dtype to handle Diffusers format
    old_detect = '''def detect_wan_sd_dtype(path: str) -> torch.dtype:
    # get dtype from model weights
    with MemoryEfficientSafeOpen(path) as f:
        keys = set(f.keys())
        key1 = "model.diffusion_model.blocks.0.cross_attn.k.weight"  # 1.3B
        key2 = "blocks.0.cross_attn.k.weight"
        if key1 in keys:
            dit_dtype = f.get_tensor(key1).dtype
        elif key2 in keys:
            dit_dtype = f.get_tensor(key2).dtype
        else:
            raise ValueError(f"Could not find the dtype in the model weights: {path}")
    logger.info(f"Detected DiT dtype: {dit_dtype}")
    return dit_dtype'''

    new_detect = '''def detect_wan_sd_dtype(path: str) -> torch.dtype:
    # get dtype from model weights
    _shard = _get_first_shard_path(path)
    with MemoryEfficientSafeOpen(_shard) as f:
        keys = set(f.keys())
        key1 = "model.diffusion_model.blocks.0.cross_attn.k.weight"  # 1.3B
        key2 = "blocks.0.cross_attn.k.weight"  # 14B original
        key3 = "blocks.0.attn1.to_k.weight"     # Diffusers
        if key1 in keys:
            dit_dtype = f.get_tensor(key1).dtype
        elif key2 in keys:
            dit_dtype = f.get_tensor(key2).dtype
        elif key3 in keys:
            dit_dtype = f.get_tensor(key3).dtype
        else:
            raise ValueError(f"Could not find the dtype in the model weights: {path}")
    logger.info(f"Detected DiT dtype: {dit_dtype}")
    return dit_dtype'''

    # Patch load_wan_model to use shard detection
    old_load_line = '    logger.info(f"Loading DiT model from {dit_path}, device={loading_device}")\n\n    sd = load_safetensors_with_lora_and_fp8('
    new_load_line = '    logger.info(f"Loading DiT model from {dit_path}, device={loading_device}")\n\n    import os as _os\n    _dit_load_path = _get_first_shard_path(dit_path)\n    _is_diffusers = _os.path.isdir(dit_path)\n    sd = load_safetensors_with_lora_and_fp8('

    old_model_files = '        model_files=dit_path,'
    new_model_files = '        model_files=_dit_load_path,'

    old_move_to_device = '        move_to_device=(loading_device == device),'
    new_move_to_device = '        move_to_device=(loading_device == device) and not _is_diffusers,'

    # Patch: add remap + bf16 cast + device move after prefix removal
    old_prefix_block = '''    # remove "model.diffusion_model." prefix: 1.3B model has this prefix
    for key in list(sd.keys()):
        if key.startswith("model.diffusion_model."):
            sd[key[22:]] = sd.pop(key)

    if fp8_scaled:'''

    new_prefix_block = '''    # Remap Diffusers keys to WanModel keys if needed
    sd = _remap_diffusers_to_wan(sd)

    # remove "model.diffusion_model." prefix: 1.3B model has this prefix
    for key in list(sd.keys()):
        if key.startswith("model.diffusion_model."):
            sd[key[22:]] = sd.pop(key)

    # Diffusers format: cast fp32->bf16 on CPU before moving to VRAM
    # (fp32 ~55 GB overflows A40 44 GB; bf16 ~27.5 GB fits fine)
    if _is_diffusers and sd and next(iter(sd.values())).dtype == torch.float32:
        logger.info("Casting Diffusers float32 state dict -> bfloat16 (CPU)...")
        sd = {k: v.to(torch.bfloat16) for k, v in sd.items()}

    if fp8_scaled:'''

    old_loaded_line = '    logger.info(f"Loaded DiT model from {dit_path}, info={info}")'
    new_loaded_line = '''    if _is_diffusers and not fp8_scaled:
        logger.info(f"Moving Diffusers model to {device} (bf16)...")
        model = model.to(device)
    logger.info(f"Loaded DiT model from {dit_path}, info={info}")'''

    changes = []

    # Apply helpers before detect_wan_sd_dtype
    if "_get_first_shard_path" not in content:
        insert_before = "def detect_wan_sd_dtype"
        idx = content.find(insert_before)
        if idx == -1:
            print("[HATA] detect_wan_sd_dtype bulunamadı")
            sys.exit(1)
        content = content[:idx] + helpers + content[idx:]
        changes.append("helper functions")
    else:
        changes.append("helper functions (already present)")

    # Patch detect_wan_sd_dtype
    if old_detect in content:
        content = content.replace(old_detect, new_detect, 1)
        changes.append("detect_wan_sd_dtype")
    elif new_detect in content:
        changes.append("detect_wan_sd_dtype (already patched)")
    else:
        print("[UYARI] detect_wan_sd_dtype orijinal formu bulunamadı, atlanıyor")

    # Patch load_wan_model: use _dit_load_path
    if old_load_line in content:
        content = content.replace(old_load_line, new_load_line, 1)
        changes.append("load_wan_model shard detection")
    elif new_load_line in content:
        changes.append("load_wan_model shard detection (already patched)")
    else:
        print("[UYARI] load_wan_model logging line bulunamadı, atlanıyor")

    if old_model_files in content:
        content = content.replace(old_model_files, new_model_files, 1)
        changes.append("model_files arg")
    elif new_model_files in content:
        changes.append("model_files arg (already patched)")

    if old_move_to_device in content:
        content = content.replace(old_move_to_device, new_move_to_device, 1)
        changes.append("move_to_device CPU override")
    elif new_move_to_device in content:
        changes.append("move_to_device CPU override (already patched)")

    # Patch remap + bf16 cast + device move
    if old_prefix_block in content:
        content = content.replace(old_prefix_block, new_prefix_block, 1)
        changes.append("remap + bf16 cast")
    elif "_remap_diffusers_to_wan" in content and "bfloat16" in content:
        changes.append("remap + bf16 cast (already patched)")
    else:
        print("[UYARI] prefix removal block bulunamadı, atlanıyor")

    if old_loaded_line in content:
        content = content.replace(old_loaded_line, new_loaded_line, 1)
        changes.append("device move after load_state_dict")
    elif "Moving Diffusers model" in content:
        changes.append("device move (already patched)")
    else:
        print("[UYARI] loaded_line bulunamadı, atlanıyor")

    with open(model_path, "w") as f:
        f.write(content)

    print(f"[OK] model.py yamalandı: {', '.join(changes)}")


if __name__ == "__main__":
    musubi_dir = sys.argv[1] if len(sys.argv) > 1 else "/workspace/musubi-tuner"
    apply(musubi_dir)
