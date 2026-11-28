#!/usr/bin/env python3
"""Wan2.1-T2V-14B'yi bf16 yerel kopyaya çevirir (76 GB -> 39 GB, yükleme ~2 kat hızlı).
Adım 1: metin kodlayıcı doğrudan hedefe, transformer konteyner diskine (/root/stage_tr) yazılır.
Adım 2 (--tasi): güvenli sırayla taşır (bkz. tasi()); fp32 transformer, bf16 kopya doğrulanmadan silinmez."""
import glob, os, shutil, sys, time
import torch
SRC = glob.glob("/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-14B-Diffusers/snapshots/*")
DST = "/workspace/models/Wan2.1-T2V-14B-bf16"; STAGE = "/root/stage_tr"
t0 = time.time()
HF_REPO = "/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-14B-Diffusers"


def boyutlar(kok):
    """Göreli yol -> bayt (sembolik bağlantılar izlenir)."""
    out = {}
    for d, _, fs in os.walk(kok):
        for f in fs:
            y = os.path.join(d, f)
            out[os.path.relpath(y, kok)] = os.path.getsize(y)
    return out


def tasi():
    """Güvenli sıra: hiçbir anda iki kopya birden kaybolmaz.
    1) fp32 text_encoder silinir (bf16 kopyası DST'de zaten var) -> ~22 GB yer açılır
    2) bf16 transformer DST/transformer.tmp'ye kopyalanır, dosya boyutları doğrulanır, sonra yeniden adlandırılır
    3) ancak bundan sonra fp32 HF önbelleği (transformer dahil) silinir
    Yarıda kesilirse tekrar çalıştırmak güvenlidir; fp32 transformer 3. adıma kadar yerinde kalır."""
    hedef = DST + "/transformer"
    assert os.path.exists(DST + "/text_encoder/config.json"), "bf16 text_encoder yok, hiçbir şey silinmedi"
    if not os.path.exists(hedef + "/config.json"):
        assert os.path.exists(STAGE + "/config.json"), "stage yok, hiçbir şey silinmedi"
        # 1) yalnızca fp32 text_encoder blob'ları
        for snap in glob.glob(HF_REPO + "/snapshots/*"):
            for l in glob.glob(snap + "/text_encoder/*"):
                gercek = os.path.realpath(l)
                if gercek.startswith(HF_REPO + "/blobs/") and os.path.exists(gercek):
                    os.remove(gercek)
                os.remove(l)
        gerek = sum(boyutlar(STAGE).values()) + 2 * 1024**3
        bos = shutil.disk_usage("/workspace").free
        if bos < gerek:
            sys.exit(f"[x] Yer yetmiyor: {bos/1e9:.1f} GB boş, {gerek/1e9:.1f} GB gerekli. fp32 transformer SİLİNMEDİ.")
        # 2) kopyala + doğrula + atomik ad değiştir
        tmp = hedef + ".tmp"
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.copytree(STAGE, tmp)
        a, b = boyutlar(STAGE), boyutlar(tmp)
        if a != b:
            shutil.rmtree(tmp, ignore_errors=True)
            sys.exit("[x] Kopya doğrulanamadı (dosya/boyut farkı). fp32 transformer SİLİNMEDİ.")
        os.replace(tmp, hedef)
        print(f"bf16 transformer yerinde, {len(b)} dosya doğrulandı ({time.time()-t0:.0f} sn)", flush=True)
    # 3) artık güvenli: fp32 önbelleği ve stage silinir
    shutil.rmtree(HF_REPO, ignore_errors=True)
    shutil.rmtree(STAGE, ignore_errors=True)
    print(f"TASINDI ({time.time()-t0:.0f} sn)")


if "--tasi" in sys.argv:
    tasi(); sys.exit()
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
