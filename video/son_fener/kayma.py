#!/usr/bin/env python3
"""Gorunum kaymasi taramasi: hangi kliplere GOZLE bakmali, onu siralar.

Neden: Pit'in gorunusu (uzuv rengi, govde paneli, goz bicimi) ve fenerin
korkulugu, prompt metni BIREBIR ayniyken bile klipten klibe degisiyor --
olculdu: Asama A'nin dort klibi uzuv rengi icin turuncu 2 / siyah 1 /
karisik 1 verdi.  Dahasi s1_02'de kayma PLAN ICINDE oldu: klibin ilk
karesinde gozler dolu oval, son karesinde halka.  qc.py bunlari olcmuyor;
tek yontem gozle bakmak, o da 131 klipte olceklenmiyor.

Bu arac hukum VERMEZ, SIRALAR: "131 klibe bak" yerine "en dusuk 15'ine bak".

Iki sutun hesaplanir, cunku ikisinin de kirliligi farkli yerden gelir:
  ic   = klibin ilk karesi <-> son karesi.  Plan ICI kaymayi olcer,
         ama kamera hareketi de benzerligi dusurur.
  ref  = klibin son karesi <-> sabit kanon referansi.  Kanondan
         uzaklasmayi olcer, ama planlarin kompozisyon farki da dusurur.
Bilinen vakalarla (s1_02 kaydi, s2_02 kaymadi, s3_01 beyaz panel,
s4_01 altin panel) hangi sutunun dogru siraladigi gorulur.

Varsayilan cihaz CPU: tarama, GPU'da uretim surerken calisabilsin.

    python kayma.py bolum1/*.mp4 --referans olcut/s1_01_son.png
    python kayma.py bolum1/s1_02.mp4 --json
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile

# qc_kapisi.py ile ayni sabit revizyon: pod'un torch 2.4'u .bin agirligi
# reddediyor (CVE-2025-32434), openai deposunun main'inde safetensors yok.
MODEL_ID = 'openai/clip-vit-base-patch32'
SAFETENSORS_REV = {'openai/clip-vit-base-patch32':
                   'c237dc49a33fc61debc9276459120b7eac67e7ef'}


def kare_cikar(klip: str, hedef_dizin: str) -> tuple[str, str]:
    """Klibin ilk ve son karesini PNG olarak yazar, yollarini doner."""
    ad = os.path.splitext(os.path.basename(klip))[0]
    ilk = os.path.join(hedef_dizin, ad + '_ilk.png')
    son = os.path.join(hedef_dizin, ad + '_son.png')
    # -vsync FFmpeg 7/8'de kaldirildi ("Unrecognized option 'vsync'"), kullanilmaz:
    # -frames:v 1 zaten tek kare aliyor, -update 1 da ayni dosyanin ustune yaziyor.
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', klip,
                    '-vf', 'select=eq(n\\,0)', '-update', '1',
                    '-frames:v', '1', ilk], check=True)
    # -sseof: sondan geriye sar, kalan kareleri ayni dosyaya yaz; -update 1
    # ustune yazdigi icin geriye SON kare kalir.  -frames:v 1 BURADA
    # KULLANILMAZ: pencereye iki kare dusebilir ve ilki secilirdi.
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-sseof', '-0.08', '-i', klip,
                    '-update', '1', son], check=True)
    if not os.path.exists(son):
        # cok kisa kliplerde -sseof bos donebilir: tum kareleri yaz, son kare kalir
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', klip,
                        '-update', '1', son], check=True)
    return ilk, son


def clip_gomucu(model_id: str = MODEL_ID, cihaz: str = 'cpu'):
    """Goruntu gomusu ureten cagrilabilir doner (model YALNIZCA burada yuklenir)."""
    import torch
    from PIL import Image
    from transformers import CLIPModel, CLIPProcessor

    rev = SAFETENSORS_REV.get(model_id)
    kw = {'revision': rev, 'use_safetensors': True} if rev else {}
    model = CLIPModel.from_pretrained(model_id, **kw).to(cihaz).eval()
    islemci = CLIPProcessor.from_pretrained(model_id,
                                            **({'revision': rev} if rev else {}))

    def gom(yollar):
        resimler = [Image.open(y).convert('RGB') for y in yollar]
        girdi = islemci(images=resimler, return_tensors='pt').to(cihaz)
        with torch.no_grad():
            v = model.get_image_features(pixel_values=girdi['pixel_values'])
        v = v / v.norm(dim=-1, keepdim=True)
        return [[float(x) for x in satir] for satir in v]

    return gom


def kosinus(a, b) -> float:
    """Birim uzunluga getirilmis vektorlerde bile guvenli olsun diye tam formul."""
    nokta = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(x * x for x in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return nokta / (na * nb)


def tara(klipler, referans=None, gomucu=None, cihaz='cpu'):
    """Her klip icin ic ve ref benzerliklerini doner (siralanmamis)."""
    if gomucu is None:
        gomucu = clip_gomucu(cihaz=cihaz)
    satirlar = []
    with tempfile.TemporaryDirectory() as d:
        yollar, isimler = [], []
        for k in klipler:
            ilk, son = kare_cikar(k, d)
            yollar += [ilk, son]
            isimler.append(os.path.splitext(os.path.basename(k))[0])
        if referans:
            yollar.append(referans)
        v = gomucu(yollar)
        ref_v = v[-1] if referans else None
        for i, ad in enumerate(isimler):
            ilk_v, son_v = v[2 * i], v[2 * i + 1]
            satirlar.append({
                'id': ad,
                'ic': round(kosinus(ilk_v, son_v), 4),
                'ref': round(kosinus(son_v, ref_v), 4) if ref_v else None,
            })
    return satirlar


def yazdir(satirlar, yaz=print):
    """En cok kayandan en aza dogru siralar; dusuk deger = cok kaymis."""
    sirali = sorted(satirlar, key=lambda s: s['ic'])
    yaz('%-10s %8s %8s   (dusuk = cok kaymis; hukum degil, siralama)'
        % ('klip', 'ic', 'ref'))
    for s in sirali:
        yaz('%-10s %8.4f %8s' % (s['id'], s['ic'],
                                 '-' if s['ref'] is None else '%.4f' % s['ref']))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('klipler', nargs='+')
    ap.add_argument('--referans', help='sabit kanon karesi (PNG/JPG)')
    ap.add_argument('--cihaz', default='cpu',
                    help='cpu (varsayilan; GPU uretim sirasinda da calisir) ya da cuda')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args(argv)
    satirlar = tara(a.klipler, a.referans, cihaz=a.cihaz)
    if a.json:
        print(json.dumps(satirlar, ensure_ascii=False))
    else:
        yazdir(satirlar)
    return 0


if __name__ == '__main__':
    sys.exit(main())
