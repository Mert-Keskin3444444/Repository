#!/usr/bin/env python3
"""bench.py sonuçlarını tek sayfada karşılaştırır: süre/VRAM tablosu + aynı prompt için yan yana videolar.

  python bench/rapor.py                          # sonuclar/ altındaki tüm ölçümler, ilk (en eski) = temel
  python bench/rapor.py sonuclar/temel_* sonuclar/sage_*   --temel temel
  python bench/rapor.py --clip                   # + CLIP metin-görüntü uyumu (transformers, ~600 MB model)

Kalite ölçütleri (CPU, ffmpeg ile yarım çözünürlükte gri tonlu kareler):
  keskinlik  : Laplace varyansı (yüksek = daha net detay; aşırı gürültü de yükseltir)
  degisim    : ardışık kareler arası ortalama fark, 0-255 (çok yüksek = titreme, ~0 = donuk video)
  psnr_temel : aynı prompt + seed'de temel ölçümle fark, dB (yalnızca aynı çıktıyı vermesi beklenen hız
               değişiklikleri için anlamlı: >35 dB neredeyse aynı, <25 dB belirgin farklı)
  tekrar_psnr: aynı ölçümde soğuk ve sıcak üretim arasındaki fark (sonsuz/çok yüksek = tekrarlanabilir)
Yazılan: <out>/rapor.html ve <out>/rapor.json
"""
import argparse
import glob
import html
import json
import os
import subprocess

import numpy as np

BURASI = os.path.dirname(os.path.abspath(__file__))


def kareler(yol):
    """mp4 -> (n, h, w) uint8 gri, yarım çözünürlük."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", yol], capture_output=True, text=True, check=True)
    w, h = (int(x) for x in r.stdout.strip().split(",")[:2])
    w, h = w // 2 // 2 * 2, h // 2 // 2 * 2
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vf", f"scale={w}:{h},format=gray", "-f", "rawvideo",
                          "-"], capture_output=True, check=True).stdout
    return np.frombuffer(ham, np.uint8).reshape(-1, h, w)


def keskinlik(k):
    f = k[::4].astype(np.float32)
    lap = -4 * f[:, 1:-1, 1:-1] + f[:, :-2, 1:-1] + f[:, 2:, 1:-1] + f[:, 1:-1, :-2] + f[:, 1:-1, 2:]
    return float(lap.var(axis=(1, 2)).mean())


def degisim(k):
    return float(np.abs(np.diff(k.astype(np.int16), axis=0)).mean()) if len(k) > 1 else 0.0


def psnr(a, b):
    if a.shape != b.shape:
        return None
    mse = float(((a.astype(np.float32) - b.astype(np.float32)) ** 2).mean())
    return 99.0 if mse == 0 else round(10 * np.log10(255 ** 2 / mse), 2)


class Clip:
    def __init__(self):
        import torch
        from transformers import CLIPModel, CLIPProcessor

        self.torch = torch
        self.dev = "cuda" if torch.cuda.is_available() else "cpu"
        ad = "openai/clip-vit-base-patch32"
        self.m = CLIPModel.from_pretrained(ad).to(self.dev).eval()
        self.p = CLIPProcessor.from_pretrained(ad)

    def puan(self, yol, metin):
        from PIL import Image

        r = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vf", "fps=2,scale=224:-2", "-f", "rawvideo",
                            "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
        w, h = 224, None
        pr = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                             "-of", "csv=p=0", yol], capture_output=True, text=True, check=True).stdout
        W, H = (int(x) for x in pr.strip().split(",")[:2])
        h = round(H * 224 / W / 2) * 2
        k = np.frombuffer(r, np.uint8).reshape(-1, h, w, 3)
        g = self.p(text=[metin], images=[Image.fromarray(x) for x in k], return_tensors="pt", padding=True,
                   truncation=True).to(self.dev)
        with self.torch.no_grad():
            o = self.m(**g)
        ti = o.image_embeds / o.image_embeds.norm(dim=-1, keepdim=True)
        tt = o.text_embeds / o.text_embeds.norm(dim=-1, keepdim=True)
        return round(float((ti @ tt.T).mean()) * 100, 2)


def ort(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return round(sum(xs) / len(xs), 3) if xs else None


def bicim(x, n=1):
    if x is None:
        return "–"
    if isinstance(x, float):
        return f"{x:.{n}f}"
    return html.escape(str(x))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("klasorler", nargs="*", help="bench.py ölçüm klasörleri (boş = sonuclar/*)")
    p.add_argument("--temel", default="", help="Temel alınacak ölçümün etiketi veya klasörü (boş = en eski)")
    p.add_argument("--clip", action="store_true")
    p.add_argument("--out", default=os.path.join(BURASI, "sonuclar"))
    a = p.parse_args()

    klasorler = a.klasorler or sorted(glob.glob(os.path.join(a.out, "*", "sonuc.json")))
    olcumler = []
    for k in klasorler:
        j = k if k.endswith(".json") else os.path.join(k, "sonuc.json")
        if os.path.exists(j):
            with open(j, encoding="utf-8") as f:
                d = json.load(f)
            d["klasor"] = os.path.dirname(os.path.abspath(j))
            olcumler.append(d)
    if not olcumler:
        raise SystemExit("[!] Ölçüm bulunamadı. Önce: python bench/bench.py")
    olcumler.sort(key=lambda d: d["meta"]["zaman"])
    temel = next((d for d in olcumler if a.temel and (d["meta"]["etiket"] == a.temel or
                                                      os.path.abspath(a.temel) == d["klasor"])), olcumler[0])
    farkli = [d for d in olcumler if d["meta"].get("surum") != temel["meta"].get("surum")]
    if farkli:  # farklı iş yükü (ör. 480p SURUM 1 ile 720p SURUM 2) aynı tabloda karşılaştırılmaz
        print(f"[i] İş yükü sürümü farklı {len(farkli)} ölçüm atlandı: " + ", ".join(d["meta"]["etiket"] for d in farkli))
        olcumler = [d for d in olcumler if d not in farkli]
    clip = Clip() if a.clip else None
    promptlar = {x["id"]: x["prompt"] for x in temel["meta"]["promptlar"]}

    onbellek = {}

    def kare_al(d, s):
        yol = os.path.join(d["klasor"], s["cikti"])
        if yol not in onbellek:
            onbellek[yol] = kareler(yol)
        return onbellek[yol]

    def ilk(d, pid):
        return next((s for s in d["uretimler"] if s.get("prompt_id") == pid and s.get("durum") == "tamam"), None)

    for d in olcumler:
        for s in d["uretimler"]:
            if s.get("durum") != "tamam":
                continue
            k = kare_al(d, s)
            s["keskinlik"] = round(keskinlik(k), 1)
            s["degisim"] = round(degisim(k), 2)
            t = ilk(temel, s["prompt_id"])
            s["psnr_temel"] = psnr(k, kare_al(temel, t)) if (t and d is not temel) else None
            if clip:
                s["clip"] = clip.puan(os.path.join(d["klasor"], s["cikti"]), promptlar.get(s["prompt_id"], ""))
        soguk = next((s for s in d["uretimler"] if s.get("tur") == "soguk" and s.get("durum") == "tamam"), None)
        sicak = next((s for s in d["uretimler"] if s.get("tur") == "sicak" and s.get("durum") == "tamam"), None)
        u = [s for s in d["uretimler"] if s.get("durum") == "tamam"]
        kesik = [s for s in d["uretimler"] if str(s.get("durum", "")).startswith("kesildi")]
        sicaklar = [s for s in u if s.get("tur") != "soguk"]
        d["ozet"] = dict(
            yukleme_sn=d["meta"].get("yukleme_sn"),
            soguk_sn=soguk and soguk["toplam_sn"], sicak_sn=sicak and sicak["toplam_sn"],
            sicak_ort_sn=ort([s["toplam_sn"] for s in sicaklar]),
            medyan_adim_sn=ort([s["medyan_adim_sn"] for s in sicaklar] or [s.get("medyan_adim_sn") for s in kesik]),
            tahmini_sn=ort([s.get("tahmini_toplam_sn") for s in kesik]),
            vae_sn=ort([s["vae_cozme_sn"] for s in sicaklar]),
            metin_sn=ort([s["metin_kodlama_sn"] for s in sicaklar]),
            tepe_gb=max([s["tepe_ayrilmis_gb"] for s in u if s.get("tepe_ayrilmis_gb") is not None], default=None),
            smi_gb=max([s["smi_tepe_gb"] for s in u if s.get("smi_tepe_gb") is not None], default=None),
            keskinlik=ort([s["keskinlik"] for s in u]), degisim=ort([s["degisim"] for s in u]),
            psnr_temel=ort([s["psnr_temel"] for s in u]), clip=ort([s.get("clip") for s in u]),
            tekrar_psnr=psnr(kare_al(d, soguk), kare_al(d, sicak)) if (soguk and sicak) else None,
            tamam=f"{len(u)}/{len(d['uretimler'])}",
        )
    tb = temel["ozet"]["sicak_ort_sn"]
    for d in olcumler:
        s = d["ozet"]["sicak_ort_sn"]
        d["ozet"]["hiz_kat"] = round(tb / s, 2) if (tb and s) else None

    with open(os.path.join(a.out, "rapor.json"), "w", encoding="utf-8") as f:
        json.dump([{"etiket": d["meta"]["etiket"], "klasor": d["klasor"], "meta": d["meta"], "ozet": d["ozet"],
                    "uretimler": d["uretimler"]} for d in olcumler], f, ensure_ascii=False, indent=2)

    # ---------------------------------------------------------------- HTML
    sutun = [("Ölçüm", None), ("Ayarlar", None), ("Kod", None), ("Tamam", "tamam"), ("Yükleme sn", "yukleme_sn"),
             ("1. üretim (soğuk) sn", "soguk_sn"), ("Sıcak ort. sn", "sicak_ort_sn"), ("Hız (temel=1)", "hiz_kat"),
             ("Medyan adım sn", "medyan_adim_sn"), ("Kesik: tahmini sn", "tahmini_sn"), ("Metin kod. sn", "metin_sn"), ("VAE sn", "vae_sn"),
             ("Tepe VRAM GB (torch)", "tepe_gb"), ("Tepe GB (nvidia-smi)", "smi_gb"), ("Keskinlik", "keskinlik"),
             ("Değişim", "degisim"), ("PSNR temel dB", "psnr_temel"), ("Tekrar PSNR dB", "tekrar_psnr")]
    if clip:
        sutun.append(("CLIP", "clip"))
    satirlar = []
    for d in olcumler:
        m = d["meta"]
        ay = m["ayarlar"]
        ayar = f"{ay['model']} · offload {ay['offload']} · {ay['attn']}" + (" · derle" if ay.get("derle") else "") + \
               (f" · VAE {ay['vae']}" if ay.get("vae", "tam") != "tam" else "") + (" · karosuz" if ay.get("karo") == "kapali" else "") + \
               (f" · {os.path.basename(ay['eklenti'])}" if ay.get("eklenti") else "") + (" · DRY-RUN" if ay.get("dry_run") else "")
        hucre = [f"<b>{html.escape(m['etiket'])}</b>{' <span class=rozet>temel</span>' if d is temel else ''}"
                 f"<br><small>{html.escape(m['zaman'])} · {html.escape(m['gpu'])}</small>",
                 html.escape(ayar), html.escape(str(m.get("kod")))]
        for _, k in sutun[3:]:
            v = d["ozet"].get(k)
            hucre.append(bicim(v, 2 if k in ("hiz_kat", "medyan_adim_sn") else 1))
        hata = m.get("yukleme_hatasi") or "; ".join(s["durum"] for s in d["uretimler"] if s.get("durum") != "tamam")
        satirlar.append("<tr>" + "".join(f"<td>{c}</td>" for c in hucre) + "</tr>" +
                        (f"<tr class=hata><td colspan={len(sutun)}>{html.escape(hata[:400])}</td></tr>" if hata else ""))

    bloklar = []
    for pid, metin in promptlar.items():
        hucreler = []
        for d in olcumler:
            s = ilk(d, pid)
            if s:
                src = html.escape(os.path.relpath(os.path.join(d["klasor"], s["cikti"]), a.out))
                bilgi = (f"{bicim(s['toplam_sn'])} sn · adım {bicim(s['medyan_adim_sn'], 2)} sn · "
                         f"{bicim(s.get('tepe_ayrilmis_gb'))} GB<br>keskinlik {bicim(s['keskinlik'])} · değişim "
                         f"{bicim(s['degisim'], 2)} · PSNR {bicim(s['psnr_temel'])}"
                         + (f" · CLIP {bicim(s.get('clip'))}" if clip else ""))
                kp = next((x for x in d["meta"]["promptlar"] if x["id"] == pid), {})
                if kp.get("prompt", metin) != metin:
                    bilgi += f"<br><i>prompt: {html.escape(kp['prompt'])}</i>"
                if kp.get("yontem"):
                    bilgi += f"<br>geliştirme yöntemi: {html.escape(kp['yontem'])}"
                icerik = f"<video src='{src}' muted loop playsinline preload=metadata></video><p>{bilgi}</p>"
            else:
                icerik = "<div class=yok>üretim yok</div>"
            hucreler.append(f"<figure><figcaption>{html.escape(d['meta']['etiket'])}</figcaption>{icerik}</figure>")
        bloklar.append(f"<section><h2>{html.escape(pid)}</h2><p class=prompt>{html.escape(metin)}</p>"
                       f"<div class=izgara style='--n:{len(olcumler)}'>{''.join(hucreler)}</div></section>")

    sayfa = f"""<!doctype html><html lang=tr><head><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1"><title>Video hız ölçümü</title><style>
:root{{--bg:#fafaf9;--fg:#1c1917;--muted:#78716c;--line:#e7e5e4;--card:#fff;--accent:#2563eb;--bad:#b91c1c}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0c0a09;--fg:#f5f5f4;--muted:#a8a29e;--line:#292524;--card:#1c1917;--accent:#60a5fa;--bad:#f87171}}}}
body{{margin:0;padding:24px 16px;background:var(--bg);color:var(--fg);font:14px/1.45 system-ui,sans-serif}}
h1{{font-size:20px;margin:0 0 4px}} h2{{font-size:16px;margin:28px 0 4px}} .muted,small,.prompt{{color:var(--muted)}}
.tablo{{overflow-x:auto;border:1px solid var(--line);border-radius:8px;background:var(--card)}}
table{{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}}
th,td{{padding:6px 10px;border-bottom:1px solid var(--line);text-align:right;white-space:nowrap}}
th:nth-child(-n+3),td:nth-child(-n+3){{text-align:left}} th{{font-weight:600;font-size:12px}}
tr.hata td{{color:var(--bad);text-align:left;white-space:normal;font-size:12px}}
.rozet{{background:var(--accent);color:#fff;border-radius:4px;padding:0 5px;font-size:11px}}
.izgara{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px}}
figure{{margin:0;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:8px}}
figcaption{{font-weight:600;margin-bottom:6px}} video{{width:100%;border-radius:4px;background:#000}}
figure p{{margin:6px 0 0;font-size:12px;color:var(--muted)}} .yok{{padding:40px;text-align:center;color:var(--muted)}}
button{{font:inherit;padding:6px 12px;border-radius:6px;border:1px solid var(--line);background:var(--card);color:var(--fg);cursor:pointer}}
</style></head><body>
<h1>Video hız ve kalite ölçümü</h1>
<p class=muted>Sabit iş yükü: 3 prompt, seed {temel['meta']['seed']}, {temel['meta']['cozunurluk']}, {temel['meta']['kare']} kare, {temel['meta']['ayarlar']['adim']} adım. Temel: <b>{html.escape(temel['meta']['etiket'])}</b>.
“Sıcak ort.” ilk (soğuk) üretim hariç ortalamadır; hız katı buna göre hesaplanır. Ölçütlerin anlamı rapor.py başındadır.</p>
<div class=tablo><table><thead><tr>{''.join(f'<th>{html.escape(b)}</th>' for b, _ in sutun)}</tr></thead>
<tbody>{''.join(satirlar)}</tbody></table></div>
<p><button onclick="document.querySelectorAll('video').forEach(v=>{{v.currentTime=0;v.play()}})">Hepsini baştan birlikte oynat</button>
<button onclick="document.querySelectorAll('video').forEach(v=>v.pause())">Durdur</button></p>
{''.join(bloklar)}
</body></html>"""
    yol = os.path.join(a.out, "rapor.html")
    with open(yol, "w", encoding="utf-8") as f:
        f.write(sayfa)
    print(f"[✓] {len(olcumler)} ölçüm karşılaştırıldı -> {yol}")


if __name__ == "__main__":
    main()
