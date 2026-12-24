"""Kandinsky'nin koşu klibindeki yumuşak uzak yüz, Wan'la yüz onarımından geçince düzeliyor mu? Klip yeniden çizilmez, ~4 dk.
  HF_HOME=/workspace/hf HF_HUB_OFFLINE=1 /workspace/envs/video/bin/python uzak_yuz.py <depo/video> <çıktı klasörü>
Çıktı: a_onceki.mp4 ve b_onarilmis.mp4 (480x864). İkisi de 1080p60 adımından geçirilip yan yana bakılır; kimlik ve bakış değişmemeli."""
import json, subprocess, sys
from pathlib import Path

video, cik = sys.argv[1], Path(sys.argv[2])
sys.path.insert(0, video)
import numpy as np, torch
from PIL import Image
import otonom_hareket, otonom_render as r, otonom_yuz as y

K = Path("/workspace/deney/deneme/kandinsky2")
klip = str(K / "otonom_chunk_deneme24f_63b225fe_00.mp4")
is_ = json.load(open("/workspace/deney/deneme/betikler/is_son.json")); is_ = is_.get("is", is_)
cik.mkdir(parents=True, exist_ok=True)
son = np.asarray(Image.open(klip + ".son.png").convert("RGB"))
x0, y0, w, h = r.kirpma_kutusu(son.shape[1], son.shape[0])        # klip yazılırken kırpıldı, .son.png kırpılmadı
son = son[y0:y0 + h, x0:x0 + w]
ham = subprocess.run(["ffmpeg", "-v", "error", "-i", klip, "-vf", f"scale={w}:{h}:in_color_matrix=bt709:in_range=tv", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                     capture_output=True, check=True).stdout
kareler = np.concatenate([np.frombuffer(ham, np.uint8).reshape(-1, h, w, 3), son[None]])      # 121: Wan'ın VAE'si 4n+1 kare ister
assert len(kareler) == 121, len(kareler)
metin = y.yuz_metni(is_["sahne_promptlari"])
print("yüz metni:", metin, flush=True)
pipe = r.boru_hatti_yukle(r.VARSAYILAN_MODEL)
pipe.text_encoder.to("cuda")
kod = r.promptlari_kodla(pipe, [metin], "，".join((r.WAN_NEGATIF, otonom_hareket.NEGATIF)), y.CFG, "cuda")[metin]
pipe.text_encoder = None
torch.cuda.empty_cache()
pipe.to("cuda")
yeni, durum = y.onar(pipe, kareler.astype(np.float32) / 255, kod, 15105, "cuda")
print(durum, f"tepe {torch.cuda.max_memory_allocated() / 2**30:.1f} GB", flush=True)
r.video_yaz(kareler[:-1], str(cik / "a_onceki.mp4"), 24)
r.video_yaz(yeni[:-1], str(cik / "b_onarilmis.mp4"), 24)
