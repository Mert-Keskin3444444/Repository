"""Son sahnede arkadaki bina neden değişiyor: aynı kare ve tohumla dört yol yan yana. Üretime dokunmaz.
Podda (depo güncel, önce export KANDINSKY_HOME=/workspace/hf/kandinsky HF_HOME=/workspace/hf HF_HUB_OFFLINE=1):
  /workspace/apps/kandinsky-6/.venv/bin/python son_sahne.py <depo/video> <son kare.png | -> <çıktı klasörü>
Klip başına ~8 dk (A40). Eski klip zaten var: .../kandinsky2/otonom_chunk_deneme24f_63b225fe_03.mp4 (karşılaştırma için yeniden çizilmez)."""
import json, os, sys, time
from pathlib import Path

video, son, cik = sys.argv[1:4]
sys.path.append(video)
import otonom_kandinsky as k, otonom_kandinsky_hiz as hiz, otonom_render as render

KAYIT = "/workspace/deney/deneme/kandinsky2/ara_deneme24f/kandinsky.json"
KISA = "A narrow stone harbor pier of bare wet granite slabs with broad stone steps leading down into the water."
# Bugün modele yalnız KISA gidiyor: depo binasını ve denizin hangi yanda olduğunu hiç duymuyor
TAM = KISA + (" Rough gray sea with steep choppy waves and white foam fills the whole left side, the blue rowboat floating out on it. "
              "One old brick warehouse with a single dark green arched door stands on the right.")
is_ = json.load(open(KAYIT))[3]
assert KISA in is_["metin"], "kayıt beklenen sahne değil"
tam = is_["metin"].replace(KISA, TAM)
yollar = {"b_tam_mekan": (tam, None)}
if son != "-":
    yollar |= {"c_son_kare": (is_["metin"], son), "d_ikisi": (tam, son)}
Path(cik).mkdir(parents=True, exist_ok=True)
yollar = {a: v for a, v in yollar.items() if not Path(cik, a + ".mp4").exists()}
if yollar:
    pipe = k.boru_hatti()
    hiz.metinleri_kodla(pipe, [m for m, _ in yollar.values()])
    for ad, (metin, son_kare) in yollar.items():
        t = time.time()
        kaynak = {"image": [[is_["kare"], son_kare]]} if son_kare else {"image": is_["kare"], "visual_cond_scheme": k.RESIM_YOLU}
        c = pipe(text=metin, seed=is_["tohum"], **kaynak).frames[0].permute(1, 2, 3, 0).cpu().numpy()
        render.video_yaz(c[:k.KARE - 1], os.path.join(cik, ad + ".mp4"), k.FPS)
        import torch
        print(ad, len(c), "kare", f"{time.time() - t:.0f} sn, tepe {torch.cuda.max_memory_allocated() / 2**30:.1f} GB", flush=True)
