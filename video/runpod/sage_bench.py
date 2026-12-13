#!/usr/bin/env python3
"""SageAttention çekirdek ölçümü (Faz C Görev 4): bu GPU'da Wan dikkatinin en hızlı DOĞRU çekirdeği.

  /workspace/envs/video/bin/python /workspace/video/runpod/sage_bench.py   (~1-2 dk, sunucu kapalıyken)

diffusers "sage" -> sageattn; v2.2.0'da sm86 (A40) Triton çekirdeğine gider, derlenen CUDA çekirdeği
kullanılmaz. Burada Wan 14B 720p'nin gerçek dikkat şekli (81 kare -> 21x45x80 = 75600 belirteç, 40 kafa,
d=128, bf16, NHD) ile SDPA (referans), Triton, CUDA (fp32 birikim) ve CUDA (fp16+fp32) ölçülür.
Doğruluk: SDPA'ya kosinüs benzerliği >= ESIK_KOS olmayan çekirdek seçilmez. Sonuç SAGE_SECIM'e yazılır;
hizlandir.sage_cekirdegi() aynı GPU adı için onu kullanır (HIZ_SAGE_CEKIRDEK elle ezer).
"""
import json
import os
import sys
import time

import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, "/workspace/video")
import hizlandir  # noqa: E402

ESIK_KOS = 0.998
SEKILLER = {"720p": 21 * 45 * 80, "480p": 21 * 30 * 52}


def _veri(L, kafa=40, d=128, tohum=0):
    g = torch.Generator(device="cuda").manual_seed(tohum)
    q = torch.randn(1, L, kafa, d, device="cuda", dtype=torch.bfloat16, generator=g)
    # Gerçek modellerde K kanal ortalaması kaydırılmış olur (Sage'in smooth_k'sı bunun için): onu da taklit et
    k = torch.randn(1, L, kafa, d, device="cuda", dtype=torch.bfloat16, generator=g) + \
        torch.randn(1, 1, kafa, d, device="cuda", dtype=torch.bfloat16, generator=g) * 2
    v = torch.randn(1, L, kafa, d, device="cuda", dtype=torch.bfloat16, generator=g)
    return q, k, v


def _cekirdekler():
    import sageattention as sa

    c = {"sdpa": lambda q, k, v: F.scaled_dot_product_attention(
        q.transpose(1, 2), k.transpose(1, 2), v.transpose(1, 2)).transpose(1, 2)}
    c["triton"] = lambda q, k, v: sa.sageattn_qk_int8_pv_fp16_triton(q, k, v, tensor_layout="NHD")
    for ad, pv in (("cuda", "fp32"), ("cuda_fp16fp32", "fp16+fp32")):
        c[ad] = (lambda pv: lambda q, k, v: sa.sageattn_qk_int8_pv_fp16_cuda(
            q, k, v, tensor_layout="NHD", pv_accum_dtype=pv))(pv)
    return c


def _sure(f, q, k, v, tekrar=5):
    f(q, k, v); torch.cuda.synchronize()
    t = time.time()
    for _ in range(tekrar):
        f(q, k, v)
    torch.cuda.synchronize()
    return (time.time() - t) / tekrar * 1000


def main():
    gpu = torch.cuda.get_device_name(0)
    sonuc = {"gpu": gpu, "torch": torch.__version__, "sekiller": {}}
    try:
        from importlib.metadata import version
        sonuc["sageattention"] = version("sageattention")
    except Exception:
        pass
    cek = _cekirdekler()
    for sad, L in SEKILLER.items():
        q, k, v = _veri(L)
        ref = cek["sdpa"](q, k, v).float()
        satir = {}
        for ad, f in cek.items():
            try:
                ms = _sure(f, q, k, v)
                o = f(q, k, v).float()
                kos = float(F.cosine_similarity(o.flatten(), ref.flatten(), dim=0))
                satir[ad] = {"ms": round(ms, 1), "kos": round(kos, 5)}
            except Exception as e:
                satir[ad] = {"hata": f"{type(e).__name__}: {e}"[:200]}
            print(f"[{sad} L={L}] {ad:14s} {satir[ad]}", flush=True)
        sonuc["sekiller"][sad] = satir
        del q, k, v, ref
        torch.cuda.empty_cache()
    s720 = sonuc["sekiller"]["720p"]
    adaylar = [(r["ms"], ad) for ad, r in s720.items()
               if ad != "sdpa" and "ms" in r and r["kos"] >= ESIK_KOS]
    sonuc["secim"] = min(adaylar)[1] if adaylar else "sage"
    # Wan 14B'de adım başına 40 blok x 1 öz-dikkat: dikkatin adım süresine payı kabaca
    if "ms" in s720.get("triton", {}) and sonuc["secim"] in s720:
        fark = (s720["triton"]["ms"] - s720[sonuc["secim"]]["ms"]) * 40 / 1000
        sonuc["adim_basina_kazanc_sn"] = round(fark, 1)
    os.makedirs(os.path.dirname(hizlandir.SAGE_SECIM), exist_ok=True)
    with open(hizlandir.SAGE_SECIM, "w") as f:
        json.dump(sonuc, f, indent=1)
    print(f"SAGE_SECIM={sonuc['secim']} -> {hizlandir.SAGE_SECIM}  "
          f"(adım başına ~{sonuc.get('adim_basina_kazanc_sn', 0)} sn kazanç, Triton'a göre)")


if __name__ == "__main__":
    main()
