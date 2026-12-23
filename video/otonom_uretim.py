"""Mert Engine — otonom işin üretim hattı: Wan parçaları -> seslendirme -> 60 fps -> tek son kodlama.

Görüntü yalnız bir kez kayıplı kodlanır (altyazı, filigran, ölçek, kararma ve ses aynı geçişte). Eskiden
60 fps, 4K, altyazı ve filigran ayrı ayrı yeniden kodlanıyordu.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK / "runpod")]

import numpy as np  # noqa: E402

import otonom_audio as oa  # noqa: E402
import otonom_render as render  # noqa: E402
import otonom_renk as renk  # noqa: E402

CIKTI = os.environ.get("MERT_OUT_DIR", "/workspace/outputs")
PARCA_SN = 5.0
FPS = 60
GORSEL_ENV = os.environ.get("MERT_GORSEL_ENV", "/workspace/envs/gorsel")
GPU_PYTHONLARI = ("/workspace/pyenv/bin/python", "/workspace/envs/video/bin/python", sys.executable)
HF_ORTAM = {
    "HF_HOME": "/workspace/hf", "MODELSCOPE_CACHE": "/workspace/cache/modelscope", "HF_HUB_OFFLINE": "1",
    "HF_HUB_DISABLE_XET": "1", "TRANSFORMERS_OFFLINE": "1", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
}


def cozunurluk_bul(res: str) -> str:
    r = res.lower()
    return "4k" if "4k" in r or "2160" in r else "1080p" if "1080" in r else "720p"


def hedef_boyut(coz: str, dikey: bool) -> tuple[int, int]:
    uzun, kisa = {"720p": (1280, 720), "1080p": (1920, 1080), "4k": (3840, 2160)}[coz]
    return (kisa, uzun) if dikey else (uzun, kisa)


def olc(yol: str) -> dict:
    """ffprobe: süre (sn), fps, en, boy, kare."""
    veri = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=avg_frame_rate,width,height,nb_frames,duration", "-of", "json", yol], text=True, timeout=60))["streams"][0]
    pay, payda = map(int, veri["avg_frame_rate"].split("/"))
    return {"sure": float(veri["duration"]), "fps": pay / payda, "w": veri["width"], "h": veri["height"], "kare": int(veri["nb_frames"])}


def sahne_baslari(satir_sayisi: int, parca: int) -> list[float]:
    """Seslendirme satırının ait olduğu sahnenin başlangıcı; sahneler parçalara render ile aynı kuralla yayılır."""
    if satir_sayisi > parca:
        return [i * parca * PARCA_SN / satir_sayisi for i in range(satir_sayisi)]
    return [next(j for j in range(parca) if j * satir_sayisi // parca == i) * PARCA_SN for i in range(satir_sayisi)]


def kesme_anlari(prompt: str, parca: int) -> list[float]:
    p = render.parca_promptlari(prompt, parca)
    return [i * PARCA_SN for i in range(1, parca) if p[i] != p[i - 1]]


def gpu_sayisi() -> int:
    try:
        return max(1, subprocess.check_output(["nvidia-smi", "-L"], text=True, timeout=20).count("GPU "))
    except (OSError, subprocess.SubprocessError):
        return 1


def sahne_kareleri(prompt, dikey, tohum, klasor, calistir, notlar) -> str | None:
    """Bütün sahnelerin ilk karesini tek ana görselden çizer; sonuç JSON'unun yolu. Olmazsa None: iş düşmez."""
    sonuc = os.path.join(klasor, "kareler.json")
    if os.path.isfile(sonuc):                       # yarım kalan işin devamı: aynı kareler, aynı kahraman
        return sonuc
    rc, cikti = calistir(["bash", str(KOK / "runpod/gorsel_kurulum.sh")], 1500, {"GORSEL_ENV": GORSEL_ENV})
    if rc == 0:
        w, h = render.boyutlar("720p", dikey, render.PROFIL_5B.kat)
        gecici = sonuc + ".yarim"
        rc, cikti = calistir([os.path.join(GORSEL_ENV, "bin/python"), str(KOK / "otonom_kareler.py"), "--prompt", prompt,
                              "--en", str(w), "--boy", str(h), "--tohum", str(tohum), "--klasor", os.path.join(klasor, "kareler"),
                              "--sonuc", gecici], 900, HF_ORTAM)
        if rc == 0 and os.path.isfile(gecici):
            os.replace(gecici, sonuc)
            puan = json.loads(Path(sonuc).read_text(encoding="utf-8"))["benzerlik"]
            notlar.append(f"{len(puan)} sahne tek ana görselden (benzerlik {min(puan):.2f}-{max(puan):.2f})")
            return sonuc
    notlar.append(f"UYARI: ortak ana görsel çizilemedi, sahneler birbirinin son karesinden sürdü: {cikti[-200:]}")
    return None


def renk_esitle(parcalar, prompt, kareler: str | None, notlar) -> None:
    """Her çekime tek bir sabit LUT yazar (<parça>.cube); birlestir uygular. Hata üretimi durdurmaz."""
    for p in parcalar:
        Path(p + ".cube").unlink(missing_ok=True)
    try:
        no = render.cekim_gruplari(render.parca_promptlari(prompt, len(parcalar)))
        if no[-1] == 0:
            return
        olcum = [renk.olc(p) for p in parcalar]
        cekimler = [np.mean([o for o, k in zip(olcum, no) if k == c], axis=0) for c in range(no[-1] + 1)]
        ilkler = None
        if kareler:
            yollar = json.loads(Path(kareler).read_text(encoding="utf-8"))["kareler"]
            sahne = render.parca_sahneleri(len(yollar), len(parcalar))
            ilkler = [renk.olc(yollar[sahne[no.index(c)]]) for c in range(no[-1] + 1)]
        donusumler = [renk.donusum(s, h) for s, h in zip(cekimler, renk.hedefler(cekimler, ilkler))]
        for p, c in zip(parcalar, no):
            renk.lut_yaz(donusumler[c], p + ".cube")
        sonra = [np.stack([s[0] + d[2], s[1]]) for s, d in zip(cekimler, donusumler)]
        notlar.append(f"sahneler arası renk farkı {renk.fark(cekimler):.1f} -> {renk.fark(sonra):.1f}")
    except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError) as exc:
        for p in parcalar:
            Path(p + ".cube").unlink(missing_ok=True)
        notlar.append(f"renk eşitleme atlandı: {type(exc).__name__}: {exc}"[:200])


def goruntu_uret(prompt, parca, dikey, is_id, tohum, py, klasor, calistir, notlar) -> list[str]:
    """Sahne kareleri + Wan parçaları; ilk deneme düşerse ikinci deneme yalnız eksik parçaları üretir. Olmazsa boş liste."""
    # Wan dosyaları, kareler çizilirken diskten belleğe alınır
    threading.Thread(target=render.on_oku, args=(os.environ.get("MERT_WAN_MODEL", "").strip() or render.VARSAYILAN_MODEL,
                                                 HF_ORTAM["HF_HOME"]), daemon=True).start()
    cok_sahneli = len(set(render.parca_promptlari(prompt, parca))) > 1
    kareler = None
    if cok_sahneli:
        render.ilerleme_bildir("1/2 Görüntü: ortak ana görsel ve sahne kareleri çiziliyor")
        kareler = sahne_kareleri(prompt, dikey, tohum, klasor, calistir, notlar)
    cmd = [py, str(KOK / "otonom_render.py"), "--prompt", prompt, "--chunks", str(parca), "--seed", str(tohum),
           "--etiket", is_id, "--out-dir", CIKTI] + (["--dikey"] if dikey else [])
    cmd += ["--kareler", kareler] if kareler else ["--zincir"] if cok_sahneli else []
    # Zincirde her sahne öncekini bekler; ortak görselden başlayan sahneler GPU'lara bölünebilir
    n = min(gpu_sayisi(), len(set(render.parca_promptlari(prompt, parca)))) if kareler else 1
    listeler = [os.path.join(klasor, f"parcalar{i or ''}.json") for i in range(n)]

    def pay_uret(i: int) -> tuple[int, str]:
        Path(listeler[i]).unlink(missing_ok=True)
        ortam = {**HF_ORTAM, "CUDA_VISIBLE_DEVICES": str(i)} if n > 1 else HF_ORTAM
        return calistir([*cmd, "--pay", f"{i}/{n}", "--liste", listeler[i]], 1200 + 1500 * parca, ortam)

    for deneme in (1, 2):
        with ThreadPoolExecutor(n) as havuz:
            sonuclar = list(havuz.map(pay_uret, range(n)))
        if all(rc == 0 for rc, _ in sonuclar) and all(map(os.path.isfile, listeler)):
            with open(listeler[0], encoding="utf-8") as f:
                parcalar = json.load(f)
            ozet = re.search(r"ÖZET: (.+)", sonuclar[0][1])
            notlar.append(f"görüntü {len(parcalar)}x5 sn" + (f", {n} GPU" if n > 1 else "") + (f" ({ozet.group(1)})" if ozet else ""))
            renk_esitle(parcalar, prompt, kareler, notlar)
            return parcalar
        rc, cikti = next((x for x in sonuclar if x[0]), sonuclar[0])
        notlar.append(f"görüntü denemesi {deneme} başarısız (rc={rc}): {cikti[-300:]}")
        if deneme == 1:
            time.sleep(10)
    return []


def birlestir(parcalar: list[str], uzatma: float, out: str) -> None:
    """Parçaları kayıpsız birleştirir; <parça>.cube varsa sahnenin renk eşitlemesi de burada uygulanır. uzatma > 1 kare hızını düşürür; ara kareleri sonra RIFE doldurur."""
    fps = olc(parcalar[0])["fps"] / uzatma
    girdiler = [a for p in parcalar for a in ("-i", p)]
    renkli = [f"[{i}:v]{renk.suzgec(p + '.cube')}[r{i}];" if os.path.isfile(p + ".cube") else "" for i, p in enumerate(parcalar)]
    zincir = ("".join(renkli) + "".join(f"[r{i}]" if r else f"[{i}:v]" for i, r in enumerate(renkli)) + f"concat=n={len(parcalar)}:v=1,settb=1/90000,"
              f"setpts=N/({fps:.6f}*TB)[v]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", *girdiler, "-filter_complex", zincir, "-map", "[v]", "-r", f"{fps:.6f}",
                    "-video_track_timescale", "90000", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "0", out],
                   check=True, timeout=600)
    beklenen = sum(olc(p)["kare"] for p in parcalar)
    if abs(olc(out)["kare"] - beklenen) > 1:
        raise RuntimeError(f"birleştirme kare kaybetti: {olc(out)['kare']} / {beklenen}")


def _altmis_mi(yol: str, sure: float) -> bool:
    try:
        o = olc(yol)
    except (subprocess.SubprocessError, ValueError, KeyError, IndexError, ZeroDivisionError):
        return False
    return abs(o["fps"] - FPS) < 0.05 and abs(o["sure"] - sure) < 0.15


def _ncnn_rife(kaynak: str, out: str, sure: float, klasor: str, calistir) -> bool:
    """rife-ncnn-vulkan mp4 okumaz; kare klasörüyle çalışır. Sahne kesmesini tanımadığı için ikinci tercihtir."""
    if not shutil.which("rife-ncnn-vulkan"):
        return False
    gir, cik = os.path.join(klasor, "kare_gir"), os.path.join(klasor, "kare_cik")
    for d in (gir, cik):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    rc, _ = calistir(["ffmpeg", "-y", "-v", "error", "-i", kaynak, os.path.join(gir, "%08d.png")], 600, None)
    if rc == 0:
        rc, _ = calistir(["rife-ncnn-vulkan", "-i", gir, "-o", cik, "-n", str(round(sure * FPS)), "-m", "rife-v4.6",
                          "-f", "%08d.png"], 1800, None)
    if rc == 0:
        rc, _ = calistir(["ffmpeg", "-y", "-v", "error", "-r", str(FPS), "-i", os.path.join(cik, "%08d.png"),
                          "-c:v", "libx264", "-preset", "fast", "-crf", "10", "-pix_fmt", "yuv420p", out], 900, None)
    for d in (gir, cik):
        shutil.rmtree(d, ignore_errors=True)
    return rc == 0


ESRGAN_KLASOR = "/workspace/loras"
_ESRGAN_URL = "https://github.com/xinntao/Real-ESRGAN/releases/download"
ESRGAN = {      # çözünürlük: (ağırlık, adres, sha256)
    "1080p": ("RealESRGAN_x2plus.pth", f"{_ESRGAN_URL}/v0.2.1/RealESRGAN_x2plus.pth",
              "49fafd45f8fd7aa8d31ab2a22d14d91b536c34494a5cfe31eb5d89c2fa266abb"),
    "4k": ("RealESRGAN_x4plus.pth", f"{_ESRGAN_URL}/v0.1.0/RealESRGAN_x4plus.pth",
           "4fa0d38905f75ac06eb49a7951b426670021be3018265fd191d2125df9d682f1"),
}


def _buyutme_hazirla(coz: str, calistir, notlar) -> None:
    """ESRGAN ağırlığı eksik ya da yarım inmişse yeniden indirir; dosya sha256 tutmadan yerine konmaz. 4K ağırlığı
    hazırlanamazsa hd60'ın geçeceği x2plus hazırlanır. Disk hatası üretilmiş sahneleri düşürmez, nota yazılır."""
    for ad, adres, ozet in dict.fromkeys((ESRGAN[coz], ESRGAN["1080p"])):
        yol = Path(ESRGAN_KLASOR, ad)
        gecici = yol.with_name(ad + ".tmp")
        saglam = lambda y: y.is_file() and hashlib.sha256(y.read_bytes()).hexdigest() == ozet
        try:
            if saglam(yol):
                return
            durum = "bozuktu" if yol.is_file() else "yoktu"
            yol.unlink(missing_ok=True)         # bozuk dosya kalırsa hd60 onu var sayar, yedeğe geçmez
            yol.parent.mkdir(parents=True, exist_ok=True)
            rc, cikti = calistir(["curl", "-fsSL", "--retry", "3", "-o", str(gecici), adres], 300, None)
            if rc == 0 and saglam(gecici):
                os.replace(gecici, yol)
                notlar.append(f"ESRGAN ağırlığı {ad} {durum}, yeniden indirildi")
                return
            gecici.unlink(missing_ok=True)
            notlar.append(f"ESRGAN ağırlığı {ad} {durum}, indirilemedi: {cikti[-120:]}")
        except OSError as exc:
            notlar.append(f"ESRGAN ağırlığı {ad} hazırlanamadı: {exc}")


def altmis_fps(kaynak: str, coz: str, klasor: str, calistir, notlar, kesmeler=()) -> str | None:
    """Gerçek ara karelerle 60 fps (kare TEKRARI değil). 1080p/4K'da ESRGAN büyütme de burada yapılır.
    kesmeler: sahnelerin başladığı kare numaraları; iki sahne arasında ara kare uydurulmaz."""
    kes = ["--kesmeler", ",".join(map(str, kesmeler))]
    sure, out = olc(kaynak)["sure"], os.path.join(klasor, "altmis.mp4")
    pyler = [p for p in dict.fromkeys(GPU_PYTHONLARI) if os.path.exists(p)]
    adaylar = []
    if coz != "720p":
        _buyutme_hazirla(coz, calistir, notlar)
        adaylar += [(f"ESRGAN+RIFE {coz}", [py, str(KOK / "runpod/hd60.py"), "--video", kaynak, "--hedef", coz,
                                            "--fps", str(FPS), *kes, "--out", out]) for py in pyler]
    adaylar += [("RIFE", [py, str(KOK / "runpod/rife_interp.py"), "--video", kaynak, "--fps", str(FPS), "--crf", "10",
                          "--preset", "fast", *kes, "--out", out]) for py in pyler]
    hatalar = []
    for ad, cmd in adaylar:
        Path(out).unlink(missing_ok=True)
        rc, cikti = calistir(cmd, 3600, None)
        if rc == 0 and _altmis_mi(out, sure):
            if hatalar and coz != "720p" and ad == "RIFE":
                notlar.append(f"DİKKAT: {coz} ESRGAN büyütme çalışmadı, düz büyütüldü (" + " / ".join(hatalar)[-400:] + ")")
            notlar.append(f"60 fps {ad}")
            return out
        hatalar.append(f"{ad}: {cikti[-120:]}")
    notlar.append("RIFE kullanılamadı (" + " / ".join(hatalar)[-300:] + ")")
    Path(out).unlink(missing_ok=True)
    if _ncnn_rife(kaynak, out, sure, klasor, calistir) and _altmis_mi(out, sure):
        notlar.append("60 fps RIFE (ncnn)")
        return out
    # tpad: minterpolate son kaynak karesinden sonrasını üretmez, süre bir kare kısalmasın
    rc, cikti = calistir(["ffmpeg", "-y", "-v", "error", "-i", kaynak, "-vf",
                          f"tpad=stop_mode=clone:stop=4,minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=fdiff",
                          "-t", f"{sure:.4f}", "-c:v", "libx264", "-preset", "fast", "-crf", "10", out], 3600, None)
    if rc == 0 and _altmis_mi(out, sure):
        notlar.append("60 fps ffmpeg hareket tahmini (yedek)")
        return out
    notlar.append(f"60 fps üretilemedi: {cikti[-200:]}")
    return None


def altyazi_kelimeleri(satirlar, metinler, yer: oa.Yerlesim) -> list[tuple[float, float, str]]:
    """Bilinen metinden kelime zamanları (Whisper'ın yanlış duyduğu kelimeler ekrana yazılmasın). Harfler yalnız
    satırın gerçekten konuşulan anlarına yayılır: anlatıcı susunca yazı da bekler, ileri kaçmaz."""
    out = []
    for (no, yol, _), bas in zip(satirlar, yer.baslar):
        anlar = oa.konusma_anlari(oa._wav_oku(yol, yer.tempo))
        kelimeler = metinler[no].split()
        # len + 1: kelime arası; rakamlar okununca uzar (1974 -> bin dokuz yüz...)
        sinir = np.cumsum([0] + [len(k) + 1 + 5 * sum(c.isdigit() for c in k) for k in kelimeler], dtype=float)
        sira = sinir / sinir[-1] * (len(anlar) - 1)
        for d in np.flatnonzero(np.diff(anlar) > 0.12) + 1:     # yakındaki kelime sınırı (önce noktalama) durağa oturur
            uzak = [abs(sira[i + 1] - d) - 15 * (k[-1] in ",;:.!?…") for i, k in enumerate(kelimeler[:-1])]
            if uzak and min(uzak) < 25:
                sira[int(np.argmin(uzak)) + 1] = d
        sira = np.maximum.accumulate(sira)
        for i, k in enumerate(kelimeler):
            t0, t1 = anlar[int(round(sira[i]))], anlar[max(0, int(round(sira[i + 1])) - 1)]
            out.append((bas + t0, bas + max(t1, t0) + 0.01, k))
    return out


def _satir_kir(yazi: str, boy: int, en: float) -> str:
    """Sığmayan altyazıyı elle böler. libass kendi bölünce ilk kelimenin %108 büyüme anında iki satıra çıkıp
    90 ms sonra tek satıra dönüyor, yazı zıplıyordu; artık bölme büyümüş hâle göre ve hep aynı."""
    try:
        from PIL import ImageFont
        font = ImageFont.truetype(str(KOK / "fonts" / "Montserrat-ExtraBold.ttf"), 100)
        olcu = lambda s: font.getlength(s) / sum(font.getmetrics())
    except ImportError:
        olcu = lambda s: 0.62 * len(s)          # büyük harfte ölçülen ortalamanın biraz üstü
    uzun = lambda s: olcu(re.sub(r"\{[^}]*\}", "", s)) * boy * 1.08
    kelimeler = yazi.split(" ")
    if uzun(yazi) <= en or len(kelimeler) < 2:
        return yazi
    k = min(range(1, len(kelimeler)), key=lambda k: max(uzun(" ".join(kelimeler[:k])), uzun(" ".join(kelimeler[k:]))))
    return " ".join(kelimeler[:k]) + "\\N" + " ".join(kelimeler[k:])


def ustyazi_yaz(kelimeler, w: int, h: int, filigran: str, sure: float, yol: str) -> None:
    import shorts

    shorts.build_ass(kelimeler, yol, 3, True, None, 0, "Montserrat ExtraBold", "sari", width=w, height=h)
    metin = Path(yol).read_text(encoding="utf-8")
    kisa = min(w, h)
    # Yatay videoda ölçek yüksekliğe göre küçülüyor ve yazı ortada kalıyor: iki yönde de kısa kenara göre kur.
    boy, kenar = round(kisa * (0.082 if h > w else 0.075)), round(h * (0.27 if h > w else 0.09))
    metin = re.sub(r"^Style: Alt,.*$", f"Style: Alt,Montserrat ExtraBold,{boy},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,"
                   f"100,100,0,0,1,{max(2, round(kisa * .0065))},{max(1, round(kisa * .003))},2,{round(w * .07)},{round(w * .07)},{kenar},1",
                   metin, flags=re.M)
    if filigran:
        stil = (f"Style: Filigran,Montserrat ExtraBold,{round(kisa * .03)},&H80FFFFFF,&H80FFFFFF,&HA0000000,&HFF000000,0,0,0,0,100,100,0,0,1,"
                f"{max(1, round(kisa * .002))},0,9,{round(w * .04)},{round(w * .04)},{round(h * .045)},1")
        metin = metin.replace("\n[Events]", stil + "\n\n[Events]", 1)
        bitis = f"{int(sure // 3600)}:{int(sure % 3600 // 60):02d}:{sure % 60:05.2f}"
        metin += f"Dialogue: 2,0:00:00.00,{bitis},Filigran,,0,0,0,,{shorts.esc(filigran)}\n"
    metin = re.sub(r"^(Dialogue: 0,.*?,Alt,,0,0,0,,)(.*)$", lambda m: m[1] + _satir_kir(m[2], boy, .84 * w), metin, flags=re.M)
    Path(yol).write_text(metin.replace("WrapStyle: 0", "WrapStyle: 2"), encoding="utf-8")


def son_kodla(goruntu: str, ses: str, ass: str, w: int, h: int, yer: oa.Yerlesim, out: str, calistir) -> tuple[bool, str]:
    import kodlayici

    zincir = [f"scale={w}:{h}:flags=lanczos", "setsar=1"]
    if yer.kuyruk > 0:
        zincir.append(f"tpad=stop_mode=clone:stop_duration={yer.kuyruk + .1:.3f}")
    zincir += [f"ass={ass}:fontsdir={KOK / 'fonts'}", f"fade=t=out:st={yer.sure - .45:.3f}:d=0.45", f"fps={FPS}", "format=yuv420p"]
    son = ["-map", "0:v:0", "-map", "1:a:0", "-t", f"{yer.sure:.3f}", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    gecici = out + ".yarim.mp4"
    ff = kodlayici.kodlama_ffmpeg()
    for ikili, kodlayici_args in ((ff, kodlayici.video_kodlayici(17, "slow", ff)),
                                  ("ffmpeg", ["-c:v", "libx264", "-preset", "medium", "-crf", "17"])):
        rc, cikti = calistir([ikili, "-y", "-v", "error", "-i", goruntu, "-i", ses, "-vf", ",".join(zincir),
                              *kodlayici_args, *son, gecici], 3600, None)
        if rc == 0:
            os.replace(gecici, out)
            return True, "ok"
    Path(gecici).unlink(missing_ok=True)
    return False, cikti[-300:]


def uret_video(is_id: str, prompt: str, seslendirme: str, sure: int, res: str, tts: str, dikey: bool, konu: str,
               py: str, calistir, asama, anlatici: str = "", tarz: str = "") -> dict:
    """{"yol": son mp4 | None, "ses_ok": bool, "parcalar": [...], "notlar": [...]}

    calistir(cmd, zaman_asimi, ek_ortam) -> (rc, çıktı kuyruğu). ses_ok yalnız anlatım gerçekten videodaysa True."""
    notlar: list[str] = []
    is_id = re.sub(r"\W", "", is_id) or str(int(time.time()))
    tohum = zlib.crc32(is_id.encode()) % 100000
    parca = max(1, min(6, -(-sure // int(PARCA_SN))))
    klasor = os.path.join(CIKTI, f"ara_{is_id}")
    os.makedirs(klasor, exist_ok=True)
    sonuc = {"yol": None, "ses_ok": False, "parcalar": [], "notlar": notlar}

    anlar = [("", time.time())]         # aşama süreleri nota yazılır: hız işinde darboğaz ölçümle seçilsin
    parcalar = goruntu_uret(prompt, parca, dikey, is_id, tohum, py, klasor, calistir, notlar)
    if not parcalar:
        return sonuc
    sonuc["parcalar"] = parcalar + [p + ek for p in parcalar for ek in (".son.png", ".cube")]

    anlar.append(("görüntü", time.time()))
    asama("1/2 Görüntü bitti, seslendirme yapılıyor")
    video_sn = parca * PARCA_SN
    metinler = oa.sigdir(oa.satirlari_ayir(seslendirme), video_sn)
    ruh = oa.ruh_bul(f"{konu} {seslendirme}", prompt, anlatici, tarz)
    satirlar, ses_notlari = oa.seslendirme_hazirla(metinler, ruh, tts, klasor, calistir, tohum)
    notlar += ses_notlari
    baslar = sahne_baslari(len(metinler), parca)
    yer = oa.yerlesim_hesapla([baslar[no] for no, _, _ in satirlar], [d for _, _, d in satirlar], video_sn)
    if yer.sure > video_sn:
        notlar.append(f"son söz tamamlansın diye video {video_sn:.0f} -> {yer.sure:.1f} sn")

    anlar.append(("ses", time.time()))
    asama("1/2 60 fps ve son kurgu yapılıyor")
    birlesik = os.path.join(klasor, "birlesik.mp4")
    birlestir(parcalar, yer.uzatma, birlesik)
    coz = cozunurluk_bul(res)
    kesmeler = np.cumsum([olc(p)["kare"] for p in parcalar])[:-1]
    goruntu = altmis_fps(birlesik, coz, klasor, calistir, notlar, kesmeler)
    if goruntu is None:
        return sonuc
    anlar.append(("60 fps", time.time()))
    w, h = hedef_boyut(coz, dikey)
    ses_wav, ass = os.path.join(klasor, "miks.wav"), os.path.join(klasor, "ustyazi.ass")
    kesmeler = [k * yer.uzatma for k in kesme_anlari(prompt, parca)]
    notlar.append(oa.miks_yaz(satirlar, yer, ruh, kesmeler, ses_wav, tohum))
    kelimeler = altyazi_kelimeleri(satirlar, metinler, yer) if os.environ.get("MERT_BURNED_SUBS", "1") == "1" else []
    ustyazi_yaz(kelimeler, w, h, os.environ.get("MERT_WATERMARK", "SessizKazanç").strip(), yer.sure, ass)
    out = os.path.abspath(os.path.join(CIKTI, f"otonom_{is_id}_{coz}60.mp4"))
    ok, bilgi = son_kodla(goruntu, ses_wav, ass, w, h, yer, out, calistir)
    if not ok:
        notlar.append(f"son kodlama başarısız: {bilgi}")
        return sonuc
    anlar.append(("son kurgu", time.time()))
    o = olc(out)
    notlar.append(f"{o['w']}x{o['h']} {o['fps']:.0f} fps {o['sure']:.1f} sn")
    notlar.append("süreler: " + ", ".join(f"{ad} {t - onceki:.0f} sn" for (_, onceki), (ad, t) in zip(anlar, anlar[1:])))
    shutil.rmtree(klasor, ignore_errors=True)
    sonuc.update(yol=out, ses_ok=bool(satirlar))
    return sonuc
