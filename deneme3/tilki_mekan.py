"""Tilki koşarken kenarlardan tarifte olmayan evler giriyor. Şüpheli: metne eklenen "every building, door" sözü. Aynı kare ve tohum.
  python tilki_mekan.py <depo/video> <çıktı klasörü> <ad>...     adlar: e_yapisiz, f_yapisiz_tam, g_son_kare (yanındaki son_tilki_00.png ile)"""
import json, os, sys, time
from pathlib import Path

video, cik, *adlar = sys.argv[1:]
sys.path.append(video)
import torch
import otonom_kandinsky as k, otonom_kandinsky_hiz as hiz, otonom_render as render

is_ = json.load(open("/workspace/deney/deneme3/yatay/ara_24fc7jls/kandinsky.json"))[0]
yapili, sade = "every building, door and object in the background stays", "everything in the background stays"
assert yapili in is_["metin"]
metin = is_["metin"].replace(yapili, sade)
TAM = (" A round wooden windmill with four white sails stands on the left, a low hill with a single oak tree on the right. "
       "Clear summer night, a big pale moon, deep blue sky.")
metinler = {a: {"e_yapisiz": metin, "f_yapisiz_tam": metin + TAM, "g_son_kare": metin + TAM}[a] for a in adlar if not Path(cik, a + ".mp4").exists()}
Path(cik).mkdir(parents=True, exist_ok=True)
if metinler:
    pipe = k.boru_hatti()
    hiz.metinleri_kodla(pipe, list(metinler.values()))
    for ad, m in metinler.items():
        t = time.time()
        kaynak = {"image": is_["kare"], "visual_cond_scheme": k.RESIM_YOLU}
        if ad == "g_son_kare":
            kaynak = {"image": [[is_["kare"], str(Path(__file__).with_name("son_tilki_00.png"))]]}
        c = pipe(text=m, seed=is_["tohum"], **kaynak).frames[0].permute(1, 2, 3, 0).cpu().numpy()
        render.video_yaz(c[:k.KARE - 1], os.path.join(cik, ad + ".mp4"), k.FPS)
        print(ad, len(c), f"{time.time() - t:.0f} sn, tepe {torch.cuda.max_memory_allocated() / 2**30:.1f} GB", flush=True)
