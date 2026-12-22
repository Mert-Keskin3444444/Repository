"""Mert Engine — otonom işin üretim hattı: Wan parçaları -> seslendirme -> 60 fps -> tek son kodlama.

Görüntü yalnız bir kez kayıplı kodlanır (altyazı, filigran, ölçek, kararma ve ses aynı geçişte). Eskiden
60 fps, 4K, altyazı ve filigran ayrı ayrı yeniden kodlanıyordu.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import zlib
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK / "runpod")]

import otonom_audio as oa  # noqa: E402

CIKTI = os.environ.get("MERT_OUT_DIR", "/workspace/outputs")
PARCA_SN = 5.0
FPS = 60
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
    from otonom_render import parca_promptlari

    p = parca_promptlari(prompt, parca)
    return [i * PARCA_SN for i in range(1, parca) if p[i] != p[i - 1]]


def goruntu_uret(prompt, parca, dikey, is_id, tohum, py, klasor, calistir, notlar) -> list[str]:
    """Wan parçaları; ilk deneme düşerse ikinci deneme yalnız eksik parçaları üretir. Olmazsa boş liste."""
    liste = os.path.join(klasor, "parcalar.json")
    cmd = [py, str(KOK / "otonom_render.py"), "--prompt", prompt, "--chunks", str(parca), "--seed", str(tohum),
           "--etiket", is_id, "--out-dir", CIKTI, "--liste", liste] + (["--dikey"] if dikey else [])
    Path(liste).unlink(missing_ok=True)
    for deneme in (1, 2):
        rc, cikti = calistir(cmd, 1200 + 1500 * parca, HF_ORTAM)
        if rc == 0 and os.path.isfile(liste):
            with open(liste, encoding="utf-8") as f:
                parcalar = json.load(f)
            ozet = re.search(r"ÖZET: (.+)", cikti)
            notlar.append(f"görüntü {len(parcalar)}x5 sn" + (f" ({ozet.group(1)})" if ozet else ""))
            return parcalar
        notlar.append(f"görüntü denemesi {deneme} başarısız (rc={rc}): {cikti[-300:]}")
        if deneme == 1:
            time.sleep(10)
    return []


def birlestir(parcalar: list[str], uzatma: float, out: str) -> None:
    """Parçaları kayıpsız birleştirir. uzatma > 1 kare hızını düşürür; ara kareleri sonra RIFE doldurur."""
    fps = olc(parcalar[0])["fps"] / uzatma
    girdiler = [a for p in parcalar for a in ("-i", p)]
    zincir = ("".join(f"[{i}:v]" for i in range(len(parcalar))) + f"concat=n={len(parcalar)}:v=1,settb=1/90000,"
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


def altmis_fps(kaynak: str, coz: str, klasor: str, calistir, notlar) -> str | None:
    """Gerçek ara karelerle 60 fps (kare TEKRARI değil). 1080p/4K'da ESRGAN büyütme de burada yapılır."""
    sure, out = olc(kaynak)["sure"], os.path.join(klasor, "altmis.mp4")
    pyler = [p for p in dict.fromkeys(GPU_PYTHONLARI) if os.path.exists(p)]
    adaylar = []
    if coz != "720p":
        adaylar += [(f"ESRGAN+RIFE {coz}", [py, str(KOK / "runpod/hd60.py"), "--video", kaynak, "--hedef", coz,
                                            "--fps", str(FPS), "--out", out]) for py in pyler]
    adaylar += [("RIFE", [py, str(KOK / "runpod/rife_interp.py"), "--video", kaynak, "--fps", str(FPS), "--crf", "10",
                          "--preset", "fast", "--out", out]) for py in pyler]
    hatalar = []
    for ad, cmd in adaylar:
        Path(out).unlink(missing_ok=True)
        rc, cikti = calistir(cmd, 3600, None)
        if rc == 0 and _altmis_mi(out, sure):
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
    """Bilinen metinden kelime zamanları (Whisper'ın yanlış duyduğu kelimeler ekrana yazılmasın). Virgül ve
    nokta duraklarına pay verilir."""
    out = []
    for (no, _, sure), bas in zip(satirlar, yer.baslar):
        kelimeler = metinler[no].split()
        agirlik = [len(k) + 1 + (4 if k[-1] in ".!?…" and i < len(kelimeler) - 1 else 2 if k[-1] in ",;:" else 0)
                   for i, k in enumerate(kelimeler)]
        t, birim = bas, sure / yer.tempo / sum(agirlik)
        for k, a in zip(kelimeler, agirlik):
            durak = 4 if a == len(k) + 5 else 2 if a == len(k) + 3 else 0
            out.append((t, t + (a - durak) * birim, k))
            t += a * birim
    return out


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
    Path(yol).write_text(metin, encoding="utf-8")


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
               py: str, calistir, asama) -> dict:
    """{"yol": son mp4 | None, "ses_ok": bool, "parcalar": [...], "notlar": [...]}

    calistir(cmd, zaman_asimi, ek_ortam) -> (rc, çıktı kuyruğu). ses_ok yalnız anlatım gerçekten videodaysa True."""
    notlar: list[str] = []
    is_id = re.sub(r"\W", "", is_id) or str(int(time.time()))
    tohum = zlib.crc32(is_id.encode()) % 100000
    parca = max(1, min(6, -(-sure // int(PARCA_SN))))
    klasor = os.path.join(CIKTI, f"ara_{is_id}")
    os.makedirs(klasor, exist_ok=True)
    sonuc = {"yol": None, "ses_ok": False, "parcalar": [], "notlar": notlar}

    parcalar = goruntu_uret(prompt, parca, dikey, is_id, tohum, py, klasor, calistir, notlar)
    if not parcalar:
        return sonuc
    sonuc["parcalar"] = parcalar + [p + ".son.png" for p in parcalar]

    asama("1/2 Görüntü bitti, seslendirme yapılıyor")
    video_sn = parca * PARCA_SN
    metinler = oa.sigdir(oa.satirlari_ayir(seslendirme), video_sn)
    ruh = oa.ruh_bul(f"{konu} {seslendirme} {prompt}")
    satirlar, ses_notlari = oa.seslendirme_hazirla(metinler, ruh, tts, klasor, calistir, tohum)
    notlar += ses_notlari
    baslar = sahne_baslari(len(metinler), parca)
    yer = oa.yerlesim_hesapla([baslar[no] for no, _, _ in satirlar], [d for _, _, d in satirlar], video_sn)
    if yer.sure > video_sn:
        notlar.append(f"son söz tamamlansın diye video {video_sn:.0f} -> {yer.sure:.1f} sn")

    asama("1/2 60 fps ve son kurgu yapılıyor")
    birlesik = os.path.join(klasor, "birlesik.mp4")
    birlestir(parcalar, yer.uzatma, birlesik)
    coz = cozunurluk_bul(res)
    goruntu = altmis_fps(birlesik, coz, klasor, calistir, notlar)
    if goruntu is None:
        return sonuc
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
    o = olc(out)
    notlar.append(f"{o['w']}x{o['h']} {o['fps']:.0f} fps {o['sure']:.1f} sn")
    shutil.rmtree(klasor, ignore_errors=True)
    sonuc.update(yol=out, ses_ok=bool(satirlar))
    return sonuc
