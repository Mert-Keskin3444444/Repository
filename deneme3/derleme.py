"""Derlenmiş çizim (torch.compile) gözle ayırt edilebiliyor mu ve gerçekte kaç saniye kazandırıyor? Üretime dokunmaz, ~20 dk (A40).
Herhangi bir python3 ile koşar, gereken ortamları kendisi açar:
  python3 derleme.py <çıktı klasörü> [<depo/video>, varsayılan /workspace/Repository/video]
Depo feat/evrim-motoru'nun güncel hâli olsun. Kart boş olmalı: süre ölçülüyor. Biten adım yeniden koşulmaz.

1. Koşu (0) ve halat (1) klipleri diskteki derlemesiz klipler ile aynı kare, metin ve tohumdan, üretimin kendi çizim yoluyla çizilir.
2. eski0+yeni0+eski1+yeni1 (20 sn) üretimin 1080p60 adımından geçer: bu adımın gerçek süresi de ölçülür (#455'ten önce 158 sn).
3. yan_yana_0.mp4 ve yan_yana_1.mp4: solda bugünkü, sağda derlenmiş. Sonuç satırları sonuc.txt'de."""
import json, os, subprocess, sys, time
from pathlib import Path

KAYIT = "/workspace/deney/deneme/kandinsky2/ara_deneme24f/kandinsky.json"
KLIPLER = (0, 1)
cik = Path(sys.argv[1]).resolve()
video = Path(sys.argv[2] if len(sys.argv) > 2 else "/workspace/Repository/video").resolve()


def yaz(*a):
    satir = " ".join(map(str, ("[derleme]", time.strftime("%H:%M:%S"), *a)))
    print(satir, flush=True)
    with open(cik / "sonuc.txt", "a", encoding="utf-8") as f:
        f.write(satir + "\n")


def isler():
    """Diskteki işlerin aynısı, yalnız çıktı yolu başka."""
    kayit = json.loads(Path(KAYIT).read_text(encoding="utf-8"))
    return [{**kayit[n], "kare": kayit[n]["kare"] or kayit[n - 1]["yol"] + ".son.png", "yol": str(cik / f"yeni_{n}.mp4")} for n in KLIPLER], \
           [kayit[n]["yol"] for n in KLIPLER]


def ciz():
    """Kandinsky'nin kendi ortamında koşar."""
    sys.path.append(str(video))         # sona: tts, renk gibi adlar modelin paketlerini gölgelemesin
    import otonom_kandinsky as k
    import torch
    import torch._inductor.config as ayar
    from kandinsky.runtime.compile import apply_dit_compile

    ayar.emulate_precision_casts = True     # derlenen işlemler ara değerleri derlemesizdeki gibi yuvarlasın

    def yukle():
        pipe = k.boru_hatti()
        dit, sureler = pipe.raw_dit, []
        ileri = dit.forward

        def adim(*a, **kw):
            if not sureler:
                apply_dit_compile(dit, "torch")
            torch.cuda.synchronize()
            t = time.time()
            y = ileri(*a, **kw)
            torch.cuda.synchronize()
            sureler.append(time.time() - t)
            yaz(f"adım {len(sureler)}: {sureler[-1]:.1f} sn, tepe {torch.cuda.max_memory_allocated() / 2**30:.1f} GB")
            return y

        dit.forward = adim
        return pipe

    # İkinci klibin ilk adımı da uzunsa ağ, karttan inip çıkınca yeniden derleniyor demektir
    yaz("torch", torch.__version__, "|", k.ciz(isler()[0], yukle=yukle), "| derlemesiz adım 37,1 sn, klip 458 sn")


def kos(cmd, **ortam):
    t = time.time()
    subprocess.run(cmd, check=True, env={**{a: d for a, d in os.environ.items() if a != "MERT_IS_ID"}, **ortam})
    return time.time() - t


def altmis(kaynak, hedef):
    """otonom_uretim.altmis_fps'in ilk yolu, onun gibi podun kendi diskindeki ortamla."""
    sys.path.append(str(video))
    import otonom_yerel as yerel

    py = next(p for p in ("/workspace/pyenv/bin/python", "/workspace/envs/video/bin/python", sys.executable) if os.path.exists(p))
    yerel.basla([os.path.dirname(os.path.dirname(py))]).join()
    return kos([yerel.python(py), str(video / "runpod/hd60.py"), "--video", str(kaynak), "--hedef", "1080p", "--fps", "60",
                "--kesmeler", ",".join(str(120 * n) for n in range(2 * len(KLIPLER))), "--out", str(hedef)])


def main():
    cik.mkdir(parents=True, exist_ok=True)
    yeniler, eskiler = isler()
    if not all(os.path.isfile(i["yol"]) for i in yeniler):
        os.makedirs("/workspace/cache/inductor_kandinsky", exist_ok=True)
        t = kos(["/workspace/apps/kandinsky-6/.venv/bin/python", os.path.abspath(__file__), str(cik), str(video)], DERLEME_CIZ="1",
                KANDINSKY_HOME="/workspace/hf/kandinsky", HF_HOME="/workspace/hf", HF_HUB_OFFLINE="1",
                TORCHINDUCTOR_CACHE_DIR="/workspace/cache/inductor_kandinsky")
        yaz(f"iki klip, yükleme dahil: {t:.0f} sn")
    sira = [y for e, i in zip(eskiler, yeniler) for y in (e, i["yol"])]
    for n, e, i in zip(KLIPLER, eskiler, yeniler):
        r = subprocess.run(["ffmpeg", "-hide_banner", "-i", e, "-i", i["yol"], "-lavfi", "[0:v][1:v]ssim", "-f", "null", "-"], capture_output=True, text=True)
        yaz(f"klip {n} benzerlik:", next((s.split("] ", 1)[-1] for s in r.stderr.splitlines() if "SSIM" in s), r.stderr[-300:]))
    liste, birlesik, buyuk = cik / "liste.txt", cik / "birlesik.mp4", cik / "birlesik_1080p60.mp4"
    if not buyuk.is_file():
        liste.write_text("".join(f"file '{y}'\n" for y in sira), encoding="utf-8")
        kos(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(liste), "-c", "copy", str(birlesik)])
        yaz(f"1080p60 adımı, 20 sn'lik video: {altmis(birlesik, buyuk):.0f} sn (#455'ten önce 158)")
    for s, n in enumerate(KLIPLER):
        b = 10 * s
        kos(["ffmpeg", "-y", "-v", "error", "-i", str(buyuk), "-filter_complex",
             f"[0:v]split[a][b];[a]trim={b}:{b + 5},setpts=PTS-STARTPTS[x];[b]trim={b + 5}:{b + 10},setpts=PTS-STARTPTS[y];[x][y]hstack",
             "-c:v", "libx264", "-preset", "fast", "-crf", "14", "-pix_fmt", "yuv420p", str(cik / f"yan_yana_{n}.mp4")])
    yaz("BİTTİ")


if __name__ == "__main__":
    ciz() if os.environ.get("DERLEME_CIZ") else main()
