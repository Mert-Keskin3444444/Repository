"""Mert Engine — otonom işin üretim hattı: Wan parçaları -> seslendirme -> 60 fps -> tek son kodlama.

Görüntü yalnız bir kez kayıplı kodlanır (altyazı, filigran, ölçek, kararma ve ses aynı geçişte). Eskiden
60 fps, 4K, altyazı ve filigran ayrı ayrı yeniden kodlanıyordu.
"""
from __future__ import annotations

import functools
import hashlib
import itertools
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import zlib
from concurrent.futures import ThreadPoolExecutor, wait
from pathlib import Path
from typing import NamedTuple

import numpy as np

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK / "runpod")]

import arsiv_gonder  # noqa: E402
import atlanan_kare  # noqa: E402
import buyutme_denetimi  # noqa: E402
import klip_buyut  # noqa: E402
import kodlayici  # noqa: E402
import otonom_altyazi as altyazi_stili  # noqa: E402
import otonom_altyazi_yeri as yazi_yeri  # noqa: E402
import otonom_audio as oa  # noqa: E402
import otonom_ayak  # noqa: E402
import otonom_basta  # noqa: E402
import otonom_denetci  # noqa: E402
import otonom_gercek  # noqa: E402
import otonom_kandinsky as kandinsky  # noqa: E402
import otonom_kapak  # noqa: E402
import otonom_kareler  # noqa: E402
import otonom_konusma  # noqa: E402
import otonom_kurgu as kurgu_  # noqa: E402
import otonom_render as render  # noqa: E402
import otonom_renk as renk  # noqa: E402
import otonom_sadelestir  # noqa: E402
import otonom_yerel as yerel  # noqa: E402
from otonom_ayni import giysi_hafizasi  # noqa: E402
from otonom_acik import acik_hafizasi  # noqa: E402
from otonom_islak import islak_hafizasi  # noqa: E402
from otonom_kirik import kirik_hafizasi  # noqa: E402
from otonom_yarim import yarim_hafizasi  # noqa: E402
from otonom_netlik import cizilir, netlestir  # noqa: E402
from otonom_noktala import noktala  # noqa: E402

CIKTI = os.environ.get("MERT_OUT_DIR", "/workspace/outputs")
PARCA_SN = oa.PARCA_SN
FPS = 60
KAPAKLAR = (".kapak.jpg", ".kapak2.jpg", ".kapak3.jpg")
DIZILER = os.environ.get("MERT_DIZI_DIR", "/workspace/diziler")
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


def konusan_parcalar(kisiler: list, metinler: list[str], parca: int, klasor: str) -> list[dict | None]:
    """Parça başına, o parçada ekranda konuşanın {kisi, soz, satir, sira, ses} kaydı ya da None. sira: satırın kaçıncı parçası;
    ses: dudağı süren wav, okuma bitince yazılır. Bir parçaya birden çok satır düşüyorsa yüzler sabit kalmaz: sesler yine kişilerindir, dudak uyumu aranmaz."""
    n = len(metinler)
    satirlar = [i * n // parca if n <= parca else -1 for i in range(parca)]
    return [{"kisi": kisiler[s], "soz": metinler[s], "satir": s, "sira": i - satirlar.index(s),
             "ses": os.path.join(klasor, f"dudak_{i:02d}.wav")}
            if s >= 0 and kisiler[s] and metinler[s] else None for i, s in enumerate(satirlar)]


def kesme_anlari(prompt: str, parca: int) -> list[float]:
    p = render.parca_promptlari(prompt, parca)
    return [i * PARCA_SN for i in range(1, parca) if p[i] != p[i - 1]]


def gpu_sayisi() -> int:
    try:
        return max(1, subprocess.check_output(["nvidia-smi", "-L"], text=True, timeout=20).count("GPU "))
    except (OSError, subprocess.SubprocessError):
        return 1


def dizi_gorseli(dizi: dict | None) -> str:
    """Dizinin kahramanını gösteren, ilk bölümden saklanan ana görselin yolu; iş bir dizinin bölümü değilse boş."""
    kimlik = re.sub(r"[^\w-]", "", str((dizi or {}).get("id") or ""))
    return os.path.join(DIZILER, kimlik, "ana.png") if kimlik else ""


def dizi_gorselini_sakla(dizi: dict | None, klasor: str, notlar) -> None:
    """Hep İLK bölümün görseli saklanır: her bölüm öncekine bakarsa küçük sapmalar birikir, kahraman yavaş yavaş değişir."""
    hedef, kaynak = dizi_gorseli(dizi), _kare_kaydi(klasor).get("ana", "")      # kayıt yoksa bu video o görselden çizilmedi
    if not hedef or os.path.isfile(hedef) or not os.path.isfile(kaynak):
        return
    try:
        os.makedirs(os.path.dirname(hedef), exist_ok=True)
        shutil.copyfile(kaynak, hedef + ".tmp")
        os.replace(hedef + ".tmp", hedef)
        notlar.append("dizinin kahraman görseli saklandı")
    except OSError as exc:
        notlar.append(f"UYARI: dizinin kahraman görseli saklanamadı: {exc}")


def kahraman_resmi(klasor: str) -> bytes:
    """Kahramanı gösteren ana görselin küçük JPEG'i: Mert onu saklayıp başka filmde de oynatır (foto.js). Denetçinin geçirmediği görsel verilmez."""
    kayit = _kare_kaydi(klasor)
    if kayit.get("ana_gecmeyen") or not os.path.isfile(kayit.get("ana", "")):
        return b""
    try:
        return subprocess.check_output(["ffmpeg", "-v", "error", "-i", kayit["ana"], "-vf", "scale='min(900,iw)':-2", "-q:v", "3", "-frames:v", "1", "-f", "mjpeg", "-"],
                                       timeout=30)
    except (OSError, subprocess.SubprocessError):
        return b""


def _kare_kaydi(klasor: str) -> dict:
    try:
        return json.loads(Path(klasor, "kareler.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def gercek_kur(calistir, notlar) -> None:
    """Kareyi gerçek fotoğrafa çeviren modelin ağırlıkları (otonom_gercek). İnmezse kareler eskisi gibi çizilir."""
    if calistir(["bash", str(KOK / "runpod/gercek_kurulum.sh")], 900, {"GORSEL_ENV": GORSEL_ENV})[0]:
        notlar.append("UYARI: gerçek fotoğraf modeli kurulamadı, kareler ondan geçmeden çizildi")


def kareleri_cizdir(cmd: list[str], sonuc: str, sure: int, calistir, notlar) -> tuple[bool, str]:
    """(kareler çizildi mi, programın son satırları). Program düşerse bir kez de gerçek fotoğraf modeli olmadan çizilir: karesiz iş Kandinsky ile
    çizilemez, bütün video Wan'a kalırdı."""
    for ek in ({}, {"MERT_GERCEK": "0"}):
        Path(sonuc).unlink(missing_ok=True)
        rc, cikti = calistir([*cmd, "--sonuc", sonuc, "--sure", str(sure)], sure, {**HF_ORTAM, **ek})
        if rc == 0 and os.path.isfile(sonuc):
            return True, cikti
        if not ek:
            print(f"[otonom_uretim] kareler çizilemedi, gerçek fotoğraf modeli olmadan bir daha: {cikti[-300:]}", flush=True)
            notlar.append(f"UYARI: kareler ilk seferde çizilemedi, gerçek fotoğraf modeli olmadan yeniden denendi: {cikti[-120:]}")
    return False, cikti


def sahne_kareleri(prompt, dikey, tohum, klasor, calistir, notlar, referans: str = "", foto: str = "", sozler=None, ana: int | None = None, atla=()) -> str | None:
    """Bütün sahnelerin ilk karesini tek ana görselden çizer; sonuç JSON'unun yolu. Olmazsa None: iş düşmez.
    referans: dizinin saklanan kahraman görseli; varsa ana görsel ona bakılarak çizilir. Yoksa Mert'in gönderdiği fotoğrafa (foto) bakılır.
    sozler: sahnelerin anlatımı; verilirse geçmeyen kare botun sade tarifiyle bir daha denenir (otonom_sadelestir; ana ve atla da onundur)."""
    if not os.path.isfile(referans):
        referans = foto
    sonuc = os.path.join(klasor, "kareler.json")
    kahraman = hashlib.sha1(Path(referans).read_bytes()).hexdigest() if os.path.isfile(referans) else ""
    son_kare = ["--son-kare"] if os.environ.get("MERT_SON_KARE", "").strip() == "1" else []     # Kandinsky ile denenene kadar kapalı
    iz = hashlib.sha1(json.dumps([prompt, dikey, tohum, kahraman, *son_kare]).encode()).hexdigest()
    if _kare_kaydi(klasor).get("iz") == iz:         # yarım kalan işin devamı: aynı kareler, aynı kahraman
        return sonuc
    Path(sonuc).unlink(missing_ok=True)             # senaryo ya da yön bu arada değişmiş: eski hikâyenin kareleri kullanılmaz
    rc, cikti = calistir(["bash", str(KOK / "runpod/gorsel_kurulum.sh")], 1500, {"GORSEL_ENV": GORSEL_ENV})
    if rc == 0:
        if calistir(["bash", str(KOK / "runpod/denetci_kurulum.sh")], 900, {"GORSEL_ENV": GORSEL_ENV})[0]:
            notlar.append("UYARI: kare denetçisi kurulamadı, kareler metinle karşılaştırılmadan çizildi")
        gercek_kur(calistir, notlar)
        w, h = render.boyutlar("720p", dikey, render.PROFIL_5B.kat)
        # Gerçek fotoğraf modeli, yakından çizilen yüzler ve eller sahne başına süreyi uzattı. Kesilen adımın bütün kareleri gider; --sure ile
        # program sınıra yaklaşınca yeni deneme yapmaz.
        gecici, sure = sonuc + ".yarim", 1200 + 150 * len(prompt.split("|||"))
        komut = [os.path.join(GORSEL_ENV, "bin/python"), str(KOK / "otonom_kareler.py"), "--en", str(w), "--boy", str(h)]
        cizildi, cikti = kareleri_cizdir([*komut, "--prompt", prompt, "--tohum", str(tohum), "--klasor", os.path.join(klasor, "kareler"), *son_kare,
                                          *(["--foto" if referans == foto else "--referans", referans] if os.path.isfile(referans) else [])],
                                         gecici, sure, calistir, notlar)
        if cizildi:
            cizim = json.loads(Path(gecici).read_text(encoding="utf-8"))
            Path(gecici).write_text(json.dumps({**cizim, "iz": iz}), encoding="utf-8")
            os.replace(gecici, sonuc)
            if sozler is not None:
                cizim = otonom_sadelestir.kapat(sonuc, prompt, komut, tohum, calistir, notlar, HF_ORTAM, sozler, ana, atla) or cizim
            puan, yeni = cizim["benzerlik"], cizim.get("yeni_yer") or []
            ayrinti = cizim.get("ayrinti") or []
            ayni = [p for i, p in enumerate(puan) if not any(yeni[i:i + 1] + ayrinti[i:i + 1])]     # yeni yerde ve ayrıntıda tam kadraj puanı ölçü değil
            notlar.append(f"{len(puan)} sahne tek ana görselden" + (f" (benzerlik {min(ayni):.2f}-{max(ayni):.2f})" if ayni else "")
                          + (f", {sum(yeni)} yeni yer" if any(yeni) else "") + (f", {cizim['sn']} sn" if cizim.get("sn") else "")
                          + (f" ({', '.join(f'{ad} {x}' for ad, x in cizim['sureler'].items())})" if cizim.get("sureler") else "")
                          + (f", süre daraldığı için {cizim['sigmayan']} sahnede daha az deneme" if cizim.get("sigmayan") else ""))
            if son_kare:
                notlar.append(f"{sum(map(bool, cizim.get('sonlar') or []))} sahnenin son karesi de çizildi")
            if yakin := sum(cizim.get("yaklasan") or []):
                notlar.append(f"{yakin} yakın plan yüze yaklaştırıldı")
            if yuzler := cizim.get("yuzler"):
                kisi = len({x["kim"].removesuffix("_acik") for x in yuzler})        # şapkası çıkan kişinin iki portresi olur
                notlar.append(f"{kisi} kişinin yüz portresi sahnelere örnek verildi")
            if gercek := cizim.get("gercek"):
                notlar.append(f"{gercek['kare']} kare gerçek fotoğraf modelinden geçti" + (f", {gercek['yuz']} küçük yüz yakından çizildi" if gercek.get("yuz") else "")
                              + (f", {gercek['el']} el yakından düzeltildi" if gercek.get("el") else "")
                              + (f", {gercek['supheli_el']} el düzgün çıkmadı" if gercek.get("supheli_el") else "")
                              + (", UYARI: el yargıcı açılamadı, ellere bakılmadı" if cizim.get("yargicsiz") else "")
                              + (f", UYARI: model yarıda düştü ({cizim.get('gercek_hata')})" if gercek.get("dustu") else ""))
            elif cizim.get("gercek_hata"):
                notlar.append(f"UYARI: gerçek fotoğraf modeli açılamadı ({cizim['gercek_hata']}), kareler ondan geçmeden çizildi")
            if any(yazi := cizim.get("yazi") or []):
                notlar.append(f"karelerde {yazi[0]} uydurma yazı silindi" + (f", {yazi[1]} silinemedi" if yazi[1] else ""))
            if uyum := [x for x in cizim.get("uyum") or [] if x is not None]:
                notlar.append(f"kareler metinle denetlendi (uyum {min(uyum):.2f}-{max(uyum):.2f})")
            # Bot sonraki senaryoyu buna göre kurar (inceleme.js): biçimi ondan habersiz değişmez
            if kusurlu := [f"{ad} {k}" for ad, k in [("ana görsel", cizim.get("ana_gecmeyen")),
                                                     *((f"{i + 1}. sahne", k) for i, k in enumerate(cizim.get("gecmeyen") or []))] if k]:
                notlar.append("denetçinin geçiremediği: " + ", ".join(kusurlu))
            if cizim.get("denetim_dustu") and not any("kare denetçisi" in n for n in notlar):       # model açılamadı ya da kartta düştü
                notlar.append("UYARI: kare denetçisi çalışmadı, kareler yalnız benzerlikle seçildi")
            return sonuc
    notlar.append(f"UYARI: ortak ana görsel çizilemedi, sahneler birbirinin son karesinden sürdü: {cikti[-200:]}")
    return None


def renk_esitle(parcalar, prompt, kareler: str | None, notlar, ana: int | None = None) -> None:
    """Her çekime tek bir sabit LUT yazar (<parça>.cube); birlestir uygular. Hata üretimi durdurmaz. ana: ana planların sayısı;
    sonrakiler ara plandır. Tek bir eşyayla dolan kadrajın rengi sahnelerin ortak rengine katılmaz, yalnız kendi ilk karesine bağlanır."""
    for p in parcalar:
        Path(p + ".cube").unlink(missing_ok=True)
    try:
        no = render.cekim_gruplari(render.parca_promptlari(prompt, len(parcalar)))
        if no[-1] == 0:
            return
        pikseller = [renk.oku(p) for p in parcalar]
        cekimler = [np.concatenate([x for x, k in zip(pikseller, no) if k == c]) for c in range(no[-1] + 1)]
        ilkler = None
        if kareler:
            yollar = json.loads(Path(kareler).read_text(encoding="utf-8"))["kareler"]
            sahne = render.parca_sahneleri(len(yollar), len(parcalar))
            ilkler = [renk.oku(yollar[sahne[no.index(c)]]) for c in range(no[-1] + 1)]
        a = no[(ana or len(no)) - 1] + 1
        farklar = [*(renk.sahne_farklari((ilkler or cekimler)[:a]) if a > 1 else [0]), *[0] * (len(cekimler) - a)]
        donusumler = [renk.donusum(x, ilkler and ilkler[c], farklar[c]) for c, x in enumerate(cekimler)]
        for p, c in zip(parcalar, no):
            renk.lut_yaz(donusumler[c], p + ".cube")
        if a > 1:
            sonra = [(x - m) * k + m + d for x, (m, k, d) in zip(cekimler[:a], donusumler)]
            notlar.append(f"sahneler arası renk farkı {renk.fark(cekimler[:a]):.1f} -> {renk.fark(sonra):.1f}")
    except (OSError, ValueError, KeyError, IndexError, subprocess.SubprocessError) as exc:
        for p in parcalar:
            Path(p + ".cube").unlink(missing_ok=True)
        notlar.append(f"renk eşitleme atlandı: {type(exc).__name__}: {exc}"[:200])


def _modelleri_onden_oku(kareler: str, bitti: threading.Event, sonraki) -> None:
    """Ağ diskindeki modelleri gerekecekleri sırayla belleğe alır: kareleri çizen model, sesin modeli, kareleri denetleyen
    model, sonra görüntü modeli. kareler: sahne karelerinin klasörü. Görüntü modeli (~30 GB), kare modeli karta geçmeden okunursa
    50 GB'lık podda onu bellekten atar; bu yüzden ilk karenin diske düşmesi ya da bitti beklenir."""
    def cizilen() -> set:
        return {(y.name, y.stat().st_mtime_ns) for y in Path(kareler).glob("*.png")}

    eski = cizilen()
    bitti.wait(1)                       # kareler önceki denemeden hazırsa kare modeli hiç gerekmez
    for model in (otonom_kareler.MODEL, otonom_gercek.AGIRLIK, otonom_kareler.OLCER, "openbmb/VoxCPM2", otonom_denetci.MODEL, otonom_denetci.EL_MODEL, otonom_denetci.POZ_MODEL):
        if not bitti.is_set():
            render.on_oku(model, HF_ORTAM["HF_HOME"])
    while not bitti.is_set() and cizilen() <= eski:
        bitti.wait(1)
    sonraki()


def goruntu_uret(prompt, parca, dikey, is_id, tohum, py, klasor, calistir, notlar, dizi=None, ana=None, sesi_bekle=lambda: None,
                 konusma=(), foto: str = "", sozler=()) -> list[str]:
    """Sahne kareleri + video parçaları; ilk deneme düşerse ikinci deneme yalnız eksik parçaları üretir. Olmazsa boş liste.
    Parçaları Kandinsky çizer (MERT_VIDEO_MODEL=wan kapatır); kurulu değilse, kart küçükse, sahne karesi yoksa ya da düşerse iş Wan ile sürer.
    sesi_bekle: aynı anda okunan sesin bitmesini bekler; Kandinsky (tepe 44 GB) ses modeliyle aynı karta sığmaz, çizime ses bitince başlar.
    konusma: ekranda konuşulan parçalar (otonom_kandinsky.isler_yap). foto: kahramanın fotoğrafı (otonom_foto). sozler: ana sahnelerin anlatımı."""
    baska = kandinsky.acik() and kandinsky.hazir()
    cok_sahneli = len(set(render.parca_promptlari(prompt, parca))) > 1
    kare_ister = cok_sahneli or baska or bool(foto) # 5 sn'lik videoda ortak görsel gerekmez, ama Kandinsky karesiz başlayamaz, fotoğraftaki kahraman da yalnız kareyle taşınır
    wan = os.environ.get("MERT_WAN_MODEL", "").strip() or render.VARSAYILAN_MODEL
    cizer = kandinsky.python() if baska else py
    yerel.basla([GORSEL_ENV] * kare_ister + [os.path.dirname(os.path.dirname(cizer))])
    calistir, kareler_bitti = yerel.sar(calistir), threading.Event()
    erkenler, kilit = [], threading.Lock()

    def goruntu_modeli() -> None:
        """İlk kare çizilince. Bol kartta program da açılır; konuşan kişi varsa açılmaz, önce S2V çizer ve kartı o ister."""
        if not baska:
            render.on_oku(wan, HF_ORTAM["HF_HOME"])
        elif any(konusma) or not kandinsky.bol_yer():
            kandinsky.onden_oku(False)
        else:
            with kilit:
                if not kareler_bitti.is_set():
                    erkenler.append(kandinsky.Erken(klasor, parca, calistir))

    threading.Thread(target=_modelleri_onden_oku, daemon=True, args=(os.path.join(klasor, "kareler"), kareler_bitti, goruntu_modeli)).start()
    kareler, t0 = None, time.time()
    if kare_ister:
        render.ilerleme_bildir("1/2 Görüntü: ortak ana görsel ve sahne kareleri çiziliyor")
        try:
            # Konuşan kişinin sahnesi sadeleşmez: dudağı sürülecek yüz bu tarifle kadraja geliyor
            konusulan = {s for s, x in zip(render.parca_sahneleri(len(render.sahnelere_ayir(prompt)[:ana]), len(konusma)), konusma) if x}
            kareler = sahne_kareleri(prompt, dikey, tohum, klasor, calistir, notlar, dizi_gorseli(dizi), foto, sozler, ana, konusulan)
            prompt = otonom_sadelestir.sade_metin(prompt, _kare_kaydi(klasor) if kareler else {})
        finally:
            kareler_bitti.set()
            with kilit:
                erken = erkenler[0] if erkenler else None
            if erken and not kareler:
                erken.birak()
        if not kareler and ana and ana < parca:         # zincirde ara plan yakından değil, önceki sahnenin son karesinden başlardı
            prompt, parca = " ||| ".join(render.sahnelere_ayir(prompt)[:ana]), ana
            notlar.append("ortak görsel olmadığı için ara plan çizilmedi")
    else:
        kareler_bitti.set()
        erken = None
    if kareler and baska:
        t1 = time.time()
        try:
            parcalar = kandinsky.uret(prompt, parca, kareler, tohum, is_id, CIKTI, klasor, calistir, notlar, sesi_bekle=sesi_bekle, konusma=konusma, erken=erken)
        finally:
            if erken:
                erken.birak()
        if parcalar:
            t2 = time.time()
            renk_esitle(parcalar, prompt, kareler, notlar, ana)
            # Programların kendi yazdığı sürelerle farkı, kurulum denetimlerinin ve programların açılıp kapanmasının süresidir
            notlar.append(f"görüntü adımı: kareler {t1 - t0:.0f} sn, klipler {t2 - t1:.0f} sn, renk {time.time() - t2:.0f} sn")
            return parcalar
    if kandinsky.acik():
        notlar.append("UYARI: Kandinsky " + ("kurulu değil ya da kart küçük" if not baska else "çizemedi" if kareler else "sahne karesi olmadan başlayamaz")
                      + ", görüntü Wan ile çizildi" + (", konuşan kişilerin dudağı söze uymuyor" if any(konusma) else ""))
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
            renk_esitle(parcalar, prompt, kareler, notlar, ana)
            return parcalar
        rc, cikti = next((x for x in sonuclar if x[0]), sonuclar[0])
        notlar.append(f"görüntü denemesi {deneme} başarısız (rc={rc}): {cikti[-300:]}")
        if deneme == 1:
            time.sleep(10)
    return []


def birlestir(parcalar: list[str], uzatma: float, out: str, aralar=()) -> list[int]:
    """Parçaları kayıpsız birleştirir; <parça>.cube varsa sahnenin renk eşitlemesi de burada uygulanır. uzatma > 1 kare hızını düşürür;
    ara kareleri sonra RIFE doldurur. aralar: [(parça no, ara planın dosyası)]; ara plan o parçanın ortasındaki karelerin yerine geçer,
    toplam kare değişmez. Döner: bütün kesmelerin kare numaraları."""
    olculer = [olc(p) for p in parcalar]
    fps, ara = olculer[0]["fps"], dict(aralar)
    dilimler, kesmeler, bas = [], [], 0             # dilim: (dosya, ilk kare, bitiş karesi)
    for i, (p, o) in enumerate(zip(parcalar, olculer)):
        n = o["kare"]
        k = kurgu_.kesim(n, olc(ara[i])["kare"], fps, kurgu_.en_canli(ara[i], fps)) if i in ara else None
        yeni = [(p, 0, k[0]), (ara[i], k[2], k[2] + k[1] - k[0]), (p, k[1], n)] if k else [(p, 0, n)]
        for d in yeni:
            kesmeler.append(bas)
            bas += d[2] - d[1]
        dilimler += yeni
    fps /= uzatma
    zincir = ""
    for j, (p, b, s) in enumerate(dilimler):
        lut = "," + renk.suzgec(p + ".cube") if os.path.isfile(p + ".cube") else ""
        zincir += f"[{j}:v]trim=start_frame={b}:end_frame={s},setpts=PTS-STARTPTS{lut}[d{j}];"
    zincir += "".join(f"[d{j}]" for j in range(len(dilimler))) + f"concat=n={len(dilimler)}:v=1,settb=1/90000,setpts=N/({fps:.6f}*TB)[v]"
    subprocess.run(["ffmpeg", "-y", "-v", "error", *[a for p, *_ in dilimler for a in ("-i", p)], "-filter_complex", zincir, "-map", "[v]",
                    "-r", f"{fps:.6f}", "-video_track_timescale", "90000", "-c:v", "libx264", "-preset", "ultrafast", "-qp", "0",
                    *kodlayici.BT709_ETIKET, out],      # poddaki ffmpeg 4.4 LUT'tan sonra etiketi düşürür; 60 fps adımı ona bakar
                   check=True, timeout=600)
    if abs(olc(out)["kare"] - bas) > 1:
        raise RuntimeError(f"birleştirme kare kaybetti: {olc(out)['kare']} / {bas}")
    return kesmeler[1:]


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
                          "-vf", kodlayici.bt709_suzgeci(), "-c:v", "libx264", "-preset", "fast", "-crf", "10",
                          *kodlayici.BT709_ETIKET, out], 900, None)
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
ESRGAN["720p"] = ESRGAN["1080p"]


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


def yuz_netlik_acik() -> bool:
    return os.environ.get("MERT_YUZ_NET", "1") != "0"


def hareket_netlik_acik() -> bool:
    return os.environ.get("MERT_HAREKET_NET", "1") != "0"


def doku_acik() -> bool:
    return os.environ.get("MERT_DOKU", "1") != "0"


def _yuz_hatasi(cikti: str) -> list[str]:
    """doku_tazele'nin yüzleri portrelerinde tutamadığı, elleri çizemediği ya da gerçek fotoğraf modelini açamadığı iş için not: doku yine tazelenir,
    yüz ve el videodaki gibi kalır, kareyi klein çizer."""
    return [f"DİKKAT: {x[:160]}" for x in re.findall(r"^\[\S+\] ((?:yüzler portre\w+ \w+|(?:eller|insanlar) ayrıca çizilemedi) \(.+)", cikti, re.M)] + \
        [f"DİKKAT: klipte gerçek fotoğraf modeli {x[:140]}" for x in re.findall(r"^\[otonom_gercek\] (.+)", cikti, re.M)]


def yeniden_ciz(kaynak: str, klasor: str, calistir, notlar, kesmeler=()) -> list[str]:
    """Kare çizen modele yeniden çizdirir: hareketten lekeye dönen el ve yüz (runpod/hizli_ciz.py), gerçek ten ve kumaş dokusu için her sahneden
    birkaç kare (runpod/doku_tazele.py). hd60'a verilecek seçenekler; çizilen yoksa boş. Planlar işlemcide aynı anda çıkar, o sırada çizen
    program açılıp modeli karta yükler; model bir kez yüklenir. Planlar boş çıkarsa program çizmeden kapanır."""
    bulan, cizen = next((p for p in GPU_PYTHONLARI if os.path.exists(p)), None), os.path.join(GORSEL_ENV, "bin/python")
    isler = {"hizli": os.environ.get("MERT_HIZLI_CIZ", "1") != "0" and hareket_netlik_acik(), "doku": doku_acik()}
    yerler = {ad: os.path.join(klasor, ad) for ad in isler}
    for yer in yerler.values():
        shutil.rmtree(yer, ignore_errors=True)
    if not bulan or not os.path.exists(cizen):
        return []
    betikler = {"hizli": str(KOK / "runpod/hizli_ciz.py"), "doku": str(KOK / "runpod/doku_tazele.py")}
    ne = {"hizli": "en hızlı yerler yeniden çizilemedi", "doku": "ten ve kumaş dokusu tazelenemedi"}

    # Doku, sahnenin çizilen asıl karesinden başlar ve yüzleri portrelerindeki kişide tutar: ikisi de kare adımının sonucundan okunur
    kare_kaydi = ["--kareler", x] if os.path.isfile(x := os.path.join(klasor, "kareler.json")) else []

    def planla(ad: str) -> bool:
        rc, cikti = calistir([bulan, betikler[ad], "planla", "--video", kaynak, "--klasor", yerler[ad], "--kesmeler", ",".join(map(str, kesmeler)),
                              *(kare_kaydi if ad == "doku" else [])], 900, None)
        if rc:
            notlar.append(f"DİKKAT: {ne[ad]}: {cikti[-120:]}")
        notlar.extend(_yuz_hatasi(cikti))
        return rc == 0 and bool(re.search(r"_KARE=[1-9]", cikti))
    bas = time.time()
    if any(isler.values()):
        # Çizen modeller (~25 GB) planlar işlemcide çıkarken belleğe alınır: ağ diski tek okuyucuya 0,6, sekiz okuyucuya 2,5 GB/sn veriyor
        threading.Thread(target=lambda: [render.on_oku(m, HF_ORTAM["HF_HOME"]) for m in (
            otonom_kareler.MODEL, otonom_gercek.AGIRLIK, otonom_denetci.EL_MODEL, otonom_denetci.INSAN_MODEL, otonom_denetci.POZ_MODEL, otonom_kareler.OLCER)], daemon=True).start()
    acik, var, plan_dosyasi = [ad for ad, x in isler.items() if x], [], Path(klasor, "planlar.json")
    if not acik:
        return []
    plan_dosyasi.unlink(missing_ok=True)
    with ThreadPoolExecutor(3) as havuz:
        cizim = havuz.submit(calistir, [cizen, betikler["doku"], "ciz", *(["--hizli", yerler["hizli"]] if "hizli" in acik else []),
                                        *(["--klasor", yerler["doku"]] if "doku" in acik else []), "--plan-dosyasi", str(plan_dosyasi)], 3600, HF_ORTAM)
        try:
            var = [ad for ad, x in zip(acik, havuz.map(planla, acik)) if x]
        finally:                                              # plan düşse de çizen program beklemede kalmasın
            plan_dosyasi.with_suffix(".tmp").write_text(json.dumps(var), encoding="utf-8")
            os.replace(plan_dosyasi.with_suffix(".tmp"), plan_dosyasi)
        plan_sn = time.time() - bas
        if var:
            render.ilerleme_bildir("1/2 60 fps: hızlı hareketler ve doku yeniden çiziliyor")
        rc, cikti = cizim.result()
    if not var:
        return []
    if sureler := re.findall(r"^\[zaman\] (.+)", cikti, re.M):
        notlar.append(f"yeniden çizim adımı ({time.time() - bas:.0f} sn, planı {plan_sn:.0f} sn): " + ", ".join(sureler))
    notlar.extend(_yuz_hatasi(cikti))
    secenek = {"hizli": "--hizli-yama", "doku": "--doku"}
    cizilen = {ad: re.search(rf"{ad.upper()}_CIZIM=([1-9]\d*),(\d+)", cikti) for ad in var} if rc == 0 else {}
    for ad in var:
        if not cizilen.get(ad):
            notlar.append(f"DİKKAT: {ne[ad]}: {cikti[-120:]}")
    for ad, metin in (("hizli", "en hızlı yerler: süreye sığmayan {} bölüm çizilmedi"), ("doku", "doku tazeleme: süreye sığmayan {} sahne olduğu gibi")):
        if (m := cizilen.get(ad)) and int(m[2]):
            notlar.append(metin.format(m[2]))
    return [x for ad in var if cizilen.get(ad) for x in (secenek[ad], yerler[ad])]


# Bu dosya son_kodla'da bir kez daha kodlanır, boyu önemsizdir. crf 16 iken son videodan ~1 dB götürüyordu (24 Aralık, aynı son boyut)
ARA_CRF = {"720p": "8", "1080p": "8", "4k": "12"}
SON_ADIMLAR_SN = 1200       # 60 fps'ten sonra kalan ses, son kurgu ve yüklemeye bırakılan süre


def _serbest_yerler(klasor: str) -> dict[int, list]:
    """Kimliği portresine döndürülen başların yeri (doku_tazele planı); yoksa boş."""
    try:
        return {int(i): x for i, x in json.loads(Path(klasor, "doku", "plan.json").read_text(encoding="utf-8")).get("kutular", {}).items()}
    except (OSError, ValueError):
        return {}


def _buyutme_sapmasi(kaynak: str, cikan: str, o: dict, ad: str, notlar, serbest=None, anlar=None) -> tuple[int, str]:
    """(derece, ölçüm): buyutme_denetimi'nin gördüğü; denetim çalışmazsa video durmaz."""
    try:
        derece, olcum = buyutme_denetimi.denetle(kaynak, cikan, o["fps"], FPS, o["w"] > o["h"], serbest, anlar)
    except Exception as exc:
        notlar.append(f"büyütme denetimi çalışmadı: {type(exc).__name__}: {exc}"[:200])
        return 0, ""
    if not derece:
        notlar.append(f"büyütme denetimi: {ad} kaynağıyla aynı ({olcum})")
    return derece, olcum


def _buyutme_notlari(cikti: str, klasor: str, notlar) -> None:
    """hd60'ın son satırlarından: hangi ek adım kaç karede çalıştı, ne atlandı, ne kadar sürdü."""
    if m := re.search(r"YUZ_NET=(-?\d+)", cikti):
        notlar.append(f"küçük yüz netleştirildi: {m[1]} kare" if int(m[1]) >= 0 else "DİKKAT: küçük yüz netleştirme çalışmadı")
    if m := re.search(r"HAREKET_NET=(-?\d+),(\d+)", cikti):
        notlar.append("DİKKAT: hareket netleştirme çalışmadı" if int(m[1]) < 0 else f"hareket bulanıklığı giderildi: {m[1]} kare"
                      + (f" (süreye sığmayan {m[2]} sahne olduğu gibi)" if int(m[2]) else ""))
    if m and int(m[1]) > 0 and (c := Path(klasor, "hizli", "sonuc.json")).is_file():       # netleştirme düştüyse çizim de konmadı
        c = json.loads(c.read_text(encoding="utf-8"))
        notlar.append(f"DİKKAT: en hızlı yerlerin çizimi videoya konulamadı: {c['hata']}" if c.get("hata") else
                      f"en hızlı yerler yeniden çizildi: {c['kare']} kare" + (f" (tutmayan {c['atilan']} çizim atıldı)" if c["atilan"] else ""))
    if m := re.search(r"\bDOKU=(-?\d+)(?:,(\d+))?", cikti):
        notlar.append("DİKKAT: doku tazeleme çalışmadı" if int(m[1]) < 0 else f"ten ve kumaş dokusu tazelendi: {m[1]} kare"
                      + (f" (tutmayan {m[2]} çizim kullanılmadı)" if int(m[2] or 0) else ""))
    notlar.extend(_yuz_hatasi(cikti))
    if m := re.search(r"^KIMLIK=(\d+),(\d+)", cikti, re.M):
        notlar.append(f"yüz portresine döndürüldü: {m[1]} baş" + (f" (tutmayan {m[2]} başta videodaki yüz kaldı)" if int(m[2]) else ""))
    if m := re.search(r"^ATLANAN=(.+)", cikti, re.M):
        notlar.append(f"büyütme adımında atlanan: {m[1]}")
    if m := re.search(r"^ADIM_SN=(.+)", cikti, re.M):
        s = re.search(r"^BUYUTME_SN=(\d+),(\d+)", cikti, re.M)
        notlar.append(f"büyütme adımı{f' ({s[1]} sn, denetimi {s[2]} sn)' if s else ''}: {m[1]}")


def altmis_fps(kaynak: str, coz: str, klasor: str, calistir, notlar, kesmeler=(), gercekci: bool = False) -> str | None:
    """Gerçek ara karelerle 60 fps (kare TEKRARI değil). Hedeften küçük görüntünün ESRGAN büyütmesi de burada yapılır: Kandinsky 468x832
    çizer, 720p siparişte de büyütülmezse son kodlamadaki düz büyütme görüntüyü yumuşak bırakır. Wan 720p'yi 704x1280 çizer, büyütülmez.
    kesmeler: sahnelerin başladığı kare numaraları; iki sahne arasında ara kare uydurulmaz.
    gercekci: uzaktaki küçük insan yüzleri büyütülürken netleştirilir (yuz_netlik); çizgi filmde ağ gerçek deri ekler, istenmez.
    Hareket bulanıklığı da yalnız gerçekçi görüntüde giderilir (hareket_netlik): ağ gerçek kamera görüntüsüyle eğitildi.
    Çıkan görüntü kaynağıyla kıyaslanır (buyutme_denetimi): saparsa önce ek adımlar olmadan yeniden büyütülür, yine saparsa düz 60 fps yapılır."""
    kes = ["--kesmeler", ",".join(map(str, kesmeler))]
    o, out, yedek = olc(kaynak), os.path.join(klasor, "altmis.mp4"), os.path.join(klasor, "altmis_sapan.mp4")
    sure, buyut = o["sure"], coz != "720p" or min(o["w"], o["h"]) < 0.9 * 720
    pyler = [p for p in dict.fromkeys(GPU_PYTHONLARI) if os.path.exists(p)]
    anlar = None
    if pyler and round(o["fps"]) == atlanan_kare.DONGU:
        try:                            # süs: ölçülemezse kareler eskisi gibi eşit aralıklı gösterilir
            if atlanan := atlanan_kare.bul(kaynak, kesmeler):
                kes += ["--atlanan", ",".join(map(str, atlanan))]
                anlar = atlanan_kare.anlar(o["kare"], atlanan, kesmeler)
                notlar.append(f"saniyede bir takılma düzeltildi: {len(atlanan)} adım")
        except (OSError, ValueError) as exc:
            notlar.append(f"atlanan kareler aranamadı: {type(exc).__name__}: {exc}"[:160])
    netlik = (["--yuz-net"] if yuz_netlik_acik() else []) + (["--hareket-net"] if hareket_netlik_acik() else []) if gercekci else []
    adaylar = []                    # (ad, ek adımları var mı, komut)
    ara = (ARA_CRF[coz], "medium") if coz == "4k" else kodlayici.ara_kodlayici(ARA_CRF[coz])
    if buyut:
        _buyutme_hazirla(coz, calistir, notlar)
        # Klibin bütününe bakan model kareleri birbirine benzetir (klip_buyut); hazır değilse ya da çıkanı tutmazsa kareler tek tek yeniden çizilir
        netlik += (klip_buyut.sec(kaynak, klasor, coz, hedef_boyut(coz, o["h"] > o["w"]), kesmeler, calistir, notlar, pyler[0] if hareket_netlik_acik() else "")
                   or yeniden_ciz(kaynak, klasor, calistir, notlar, kesmeler)) if gercekci and pyler else []
        adaylar += [(f"ESRGAN+RIFE {coz}", bool(ek), [py, str(KOK / "runpod/hd60.py"), "--video", kaynak, "--hedef", coz,
                                                      "--fps", str(FPS), "--crf", ara[0], "--preset", ara[1], *kes, *ek, "--out", out])
                    for ek in ([netlik, []] if netlik else [[]]) for py in pyler]
    adaylar += [("RIFE", False, [py, str(KOK / "runpod/rife_interp.py"), "--video", kaynak, "--fps", str(FPS), "--crf", "10",
                                 "--preset", "fast", *kes, "--out", out]) for py in pyler]
    hatalar, sapan, ilk, gecen = [], None, None, 0.0
    yeter = lambda: float(os.environ.get("MERT_IS_BITIS", "inf")) - time.time() > 2 * gecen + SON_ADIMLAR_SN       # noqa: E731
    for ad, ekli, cmd in adaylar:
        # Aynı iş başka python'da da aynı görüntüyü verir. İkinci büyütme işin süresini doldurup videoyu düşürmesin
        if sapan == (ad, ekli) or hatalar and ad != "RIFE" and not yeter():
            continue
        Path(out).unlink(missing_ok=True)
        bas = time.time()
        rc, cikti = calistir(cmd, 3600, None)
        gecen = time.time() - bas
        if rc == 0 and _altmis_mi(out, sure):
            derece, olcum = _buyutme_sapmasi(kaynak, out, o, ad, notlar, _serbest_yerler(klasor) if "--doku" in cmd else None, anlar)
            cikti += f"\nBUYUTME_SN={gecen:.0f},{time.time() - bas - gecen:.0f}"
            if derece > (0 if ekli and yeter() else 1):         # yalnız ayrıntı değiştiyse düz büyütmeye düşmek daha da bulanık yapardı
                sapan = ad, ekli
                hatalar.append(f"{ad}: görüntü kaynağından saptı, {olcum}")
                if not ilk:
                    ilk = ad, cikti
                    os.replace(out, yedek)
                continue
            Path(yedek).unlink(missing_ok=True)
            if hatalar and buyut and ad == "RIFE":
                notlar.append(f"DİKKAT: {coz} ESRGAN büyütme çalışmadı, düz büyütüldü (" + " / ".join(hatalar)[-400:] + ")")
            elif hatalar and netlik and not ekli:
                notlar.append("DİKKAT: yüz, hareket ve doku adımları bırakıldı, görüntü onlarsız yeniden büyütüldü (" + " / ".join(hatalar)[-400:] + ")")
            if derece:
                notlar.append(f"DİKKAT: büyütme ince ayrıntıları değiştirmiş olabilir (büyütme denetimi, {ad}: {olcum})")
            notlar.append(f"60 fps {ad}")
            _buyutme_notlari(cikti, klasor, notlar)
            return out
        hatalar.append(f"{ad}: {cikti[-120:]}")
    if ilk:         # hangi yoldan gidilse sapma görülüyor: denetim yanılıyordur, en iyi yolun çıktısı kullanılır
        os.replace(yedek, out)
        notlar += ["DİKKAT: büyütme denetimi her yolda sapma gördü, ilk çıktı kullanıldı (" + " / ".join(hatalar)[:400] + ")", f"60 fps {ilk[0]}"]
        _buyutme_notlari(ilk[1], klasor, notlar)
        return out
    notlar.append("DİKKAT: büyütme ve 60 fps adımı kartta çalışmadı, görüntü yedek yolla hazırlandı (" + " / ".join(hatalar)[-300:] + ")")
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


def kelime_hizalari(satirlar, metinler, klasor, calistir, notlar, dil: str = "tr") -> list:
    """Her satır için kelimelerin sesin kendisinden ölçülen anları (otonom_hizala.py); ölçülemeyen satır None.
    Altyazı süsü videoyu düşürmesin: model inmezse ya da çalışmazsa altyazi_kelimeleri harf uzunluğuna döner."""
    py, sonuc = os.path.join(GORSEL_ENV, "bin/python"), os.path.join(klasor, "hiza_sonuc.json")
    bos = [None] * len(satirlar)
    if not satirlar or not os.path.exists(py):
        return bos
    is_, hiza, cikti = Path(klasor, "hiza.json"), None, ""
    try:
        is_.write_text(json.dumps({"dil": dil, "satirlar": [{"wav": yol, "metin": metinler[no]} for no, yol, _ in satirlar]}, ensure_ascii=False), encoding="utf-8")
        rc, cikti = calistir([py, str(KOK / "otonom_hizala.py"), "--is", str(is_), "--sonuc", sonuc], 600,
                             {**HF_ORTAM, "HF_HUB_OFFLINE": "0", "TRANSFORMERS_OFFLINE": "0", "CUDA_VISIBLE_DEVICES": ""})
        hiza = json.loads(Path(sonuc).read_text(encoding="utf-8")) if rc == 0 else None
    except (OSError, ValueError) as exc:
        cikti = f"{type(exc).__name__}: {exc}"
    if not hiza:
        notlar.append(f"altyazı sese hizalanamadı, harf uzunluğuna göre yazıldı: {cikti[-200:]}")
        return bos
    notlar.append(f"altyazı sese hizalandı: {sum(map(bool, hiza))}/{len(hiza)} satır")
    return hiza


def kapak_yuzleri(video: str, klasor: str, calistir) -> list:
    """Kapak kahramanın yüzünün göründüğü kareden seçilsin diye yüzleri ölçer (otonom_kapak.yuzleri_olc). Ölçülemezse boş: kapak sahnelerin
    kamera cümlesine göre seçilir. Hiçbir hata dışarı çıkmaz: kapak süsü videoyu da kapağın kendisini de düşürmez."""
    sonuc, cikti = Path(klasor, "kapak_yuz.json"), ""
    try:
        for py in dict.fromkeys(p for p in GPU_PYTHONLARI if os.path.exists(p)):         # hepsinde cv2 olmayabilir
            rc, cikti = calistir([py, str(KOK / "otonom_kapak.py"), "--yuz", video, str(sonuc)], 120, {"CUDA_VISIBLE_DEVICES": ""})
            if rc == 0:
                yuzler = json.loads(sonuc.read_text(encoding="utf-8"))
                return yuzler if isinstance(yuzler, list) else []
            if "TimeoutExpired" in cikti:        # takılan ölçüm öbür python'da da takılır, video bekletilmez
                break
    except Exception as exc:
        cikti = f"{type(exc).__name__}: {exc}"
    print(f"[kapak] yüzler ölçülemedi: {cikti[-200:]}", flush=True)
    return []


def altyazi_kelimeleri(satirlar, metinler, yer: oa.Yerlesim, hizalar=()) -> list[tuple[float, float, str]]:
    """Bilinen metinden kelime zamanları (Whisper'ın yanlış duyduğu kelimeler ekrana yazılmasın). hizalar: kelime_hizalari.
    Hizalanamayan satırda harfler yalnız gerçekten konuşulan anlara yayılır: anlatıcı susunca yazı da bekler, ileri kaçmaz."""
    out = []
    for (no, yol, _), bas, hiza in itertools.zip_longest(satirlar, yer.baslar, hizalar):
        if hiza and len(hiza) == len(metinler[no].split()):
            out += [(bas + a / yer.tempo, bas + b / yer.tempo + 0.01, k) for (a, b), k in zip(hiza, metinler[no].split())]
            continue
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


def eski_videoyu_ayir(yol: str) -> None:
    """Senaryosu değişen iş aynı adla yeniden üretilir. Önceki video yanındaki dosyalarla başka ada taşınır, üstüne yazılmaz:
    bitmiş videoyu yalnız Mert siler. Yeni ad arşive ve video listesine uyar, işin kendi videosu sanılmaz."""
    if os.path.isfile(yol):
        yeni = re.sub(r"(_[^_/]+\.mp4)$", rf"-eski-{int(os.path.getmtime(yol))}\1", yol)
        for ek in ("", *KAPAKLAR, *(x + ".an" for x in KAPAKLAR), ".kapaklar.jpg", ".notlar.json", ".kusur.json", ".sesler.json", ".kareler.json", ".srt", ".basta"):
            if os.path.isfile(yol + ek):
                os.replace(yol + ek, yeni + ek)
        arsiv_gonder.adi_degisti(yol, yeni)


def _gorunum(prompt: str) -> str:
    """Görünüm prompt'un son cümlesidir: "a pixelated screen" gösteren film piksel sanatı sayılmaz."""
    return re.split(r"(?<=[.!?])\s+", prompt.strip())[-1]


def piksel_birimi(prompt: str, w: int, h: int) -> int:
    """Piksel sanatında tek karenin ekrandaki boyu, başka görünümde 0."""
    return {720: 4, 1080: 5, 2160: 10}.get(min(w, h), 0) if re.search(r"\bpixel", _gorunum(prompt), re.I) else 0


# Eski el oyununun ekranı: parlaklık dört yeşil tona iner. Görüntü modeli tarifte istense de göğü mavi, yeleği siyah çiziyor.
_YESIL = "format=gbrp,lutrgb=" + ":".join(
    f"{kanal}='if(lt(val,56),{a},if(lt(val,112),{b},if(lt(val,176),{c},{d})))'" for kanal, a, b, c, d in (("r", 15, 48, 139, 190), ("g", 56, 98, 160, 205), ("b", 15, 48, 20, 60)))


def gorunum_suzgeci(prompt: str, w: int, h: int) -> str:
    """Görüntüyü w x h yapan ffmpeg süzgeci. Video modeli ve büyütme piksellerin kenarını yumuşatır, kaydırır: piksel sanatı gerçek ızgaraya oturtulur.
    Siyah beyaz ve dört yeşil tonlu görünümde araya giren renk silinir."""
    birim = piksel_birimi(prompt, w, h)
    son = f"scale={w}:{h}:flags={'neighbor' if birim else 'lanczos'}"
    adim = [f"scale={w // birim}:{h // birim}:flags=area"] if birim else []
    if re.search(r"four shades of olive green", _gorunum(prompt), re.I):
        adim += ["hue=s=0", _YESIL]
        son += ":out_color_matrix=bt709:out_range=tv,format=yuv420p"
    elif re.search(r"black and white", _gorunum(prompt), re.I):
        adim.append("hue=s=0")
    return ",".join([*adim, son])


def son_kodla(goruntu: str, ses: str, ass: str, w: int, h: int, yer: oa.Yerlesim, out: str, calistir, suzgec: str = "",
              basa_don: bool = False, bas: otonom_basta.Bas | None = None) -> tuple[bool, str]:
    """suzgec: gorunum_suzgeci; altyazıdan önce gelir, yazının rengi ve kenarı değişmez.
    basa_don: Short bitince kendiliğinden başa döner. Siyaha kararma sonu haber verip dönüşü bozar; kesme ise sahneler arasındaki kesmenin
    aynısıdır. Son kare bekletiliyorsa (yer.kuyruk) donukluğu yine kararma örter.
    bas: başa konan parça (otonom_basta); aynı görüntüden kesilir, ses ve ass onu zaten içerir."""
    sure = yer.sure + (bas.sn if bas else 0.0)
    zincir = [suzgec or f"scale={w}:{h}:flags=lanczos", "setsar=1"]
    karar = max(oa.SON_SONME, yer.kuyruk + 0.1)     # beklenen son kare donmuş görünmesin, kararmanın altında kalsın
    if yer.kuyruk > 0:
        zincir.append(f"tpad=stop_mode=clone:stop_duration={yer.kuyruk + .1:.3f}")
    zincir.append(f"ass={ass}:fontsdir={KOK / 'fonts'}")
    if not basa_don or yer.kuyruk > 0:
        zincir.append(f"fade=t=out:st={sure - karar:.3f}:d={karar:.3f}")
    zincir += [f"fps={FPS}", "format=yuv420p"]
    girdi, harita = ["-i", goruntu, "-i", ses, "-vf", ",".join(zincir)], ["-map", "0:v:0", "-map", "1:a:0"]
    if bas:
        girdi = ["-ss", f"{max(0.0, bas.an - .004):.3f}", "-t", f"{bas.sn + .1:.3f}", "-i", goruntu, "-i", goruntu, "-i", ses, "-filter_complex",
                 f"[0:v:0]trim=end_frame={bas.kare},setpts=N/{FPS}/TB[bas];[1:v:0]setpts=PTS-STARTPTS[film];[bas][film]concat=n=2:v=1:a=0,settb=1/90000,"
                 f"setpts=N/({FPS}*TB),{','.join(zincir)},tpad=stop_mode=clone:stop=2[v]"]
        # Podun ffmpeg'i (4.4) birleştirmede bir kare düşürüyor: kareler baştan numaralanır, sondaki yedek kareyi de süre sınırı keser
        harita, sure = ["-map", "[v]", "-map", "2:a:0"], sure - .004
    son = [*harita, "-t", f"{sure:.3f}", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
           "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
    gecici = out + ".yarim.mp4"
    ff = kodlayici.kodlama_ffmpeg()
    for ikili, kodlayici_args in ((ff, kodlayici.video_kodlayici(17, "slow", ff)),
                                  ("ffmpeg", ["-c:v", "libx264", "-preset", "medium", "-crf", "17"])):
        rc, cikti = calistir([ikili, "-y", "-v", "error", *girdi, *kodlayici_args, *son, gecici], 3600, None)
        if rc == 0:
            eski_videoyu_ayir(out)
            os.replace(gecici, out)
            return True, "ok"
    Path(gecici).unlink(missing_ok=True)
    return False, cikti[-300:]


def _paralel_ses_olur() -> bool:
    """Ses modeli (~8 GB) Wan ile (tepe 32 GB) aynı karta ancak 40 GB ve üstünde güvenle sığar. Kandinsky (tepe 44 GB) yer bırakmaz:
    ses sahne kareleri ve Kandinsky'nin yüklenmesiyle örtüşür, çizim ses bitince başlar (otonom_kandinsky.sesi_bekle)."""
    try:
        cikti = subprocess.check_output(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"], text=True, timeout=20)
        return min(map(int, cikti.split())) >= 40000
    except (OSError, ValueError, subprocess.SubprocessError):
        return False


class Kurgu(NamedTuple):
    """Görüntüsü biten video: ikinci dildeki (otonom_dil.py) ve sonradan düzeltilen (otonom_yeniden.py) sürüm de yeniden çizilmeden
    bundan kurgulanır."""
    klasor: str
    goruntu: str                    # 60 fps, sessiz, yazısız
    birlesik: str                   # aynı sürenin küçük kopyası
    prompt: str
    parca: int
    parcalar: list
    metinler: list                  # satır satır Türkçe anlatım
    baslar: list                    # satır başına, sahnesinin başladığı an (uzatmadan önce)
    uzatma: float
    coz: str
    boyut: tuple
    ruh: str
    cins: str
    tohum: int
    stil: str
    renk: str
    imza: str
    bolum: object                   # dizinin kaçıncı bölümü
    ara_anlari: list
    yuzler: object                  # kapak_yuzleri'nin sonucu
    muzik: str = ""                 # "kisik", "yok" ya da "" (otonom_audio.MUZIK_PAYI)
    muzik_dosya: str = ""           # Mert'in yüklediği müzik (/muzigim); boşsa kütüphane müziği
    abone: bool = False             # sonda "Abone Ol" etiketi
    yorum: str = ""                 # başta gösterilen izleyici yorumu
    basta: bool = False             # sonu başta gösteren açılış (otonom_basta); metinler'in son satırı, varsa, orada okunan sözdür

    def cikti(self, ad: str) -> str:
        return os.path.abspath(os.path.join(CIKTI, f"{ad}_{self.coz}60.mp4"))


def _basa_koy(k: Kurgu, merak, metinler, yer: oa.Yerlesim, kesmeler, hiza, ses_wav: str, karistir, basa_don: bool) -> otonom_basta.Bas:
    """Çözümden hemen önceki anı seçer, sesini hikâyenin sesinin başına ekler. merak: başa konan sözün okunuşu (yoksa boş)."""
    kare, tempo = otonom_basta.boy(merak[0][2] if merak else None, oa.MAKS_TEMPO)
    an = otonom_basta.sec(k.birlesik, kesmeler, kare, [x * yer.uzatma for a in k.ara_anlari for x in a])
    if an is None:
        raise ValueError("videoda sonundan önce gösterilecek ayrı bir sahne yok")
    if tempo:
        kelimeler = altyazi_kelimeleri(merak, metinler, oa.Yerlesim([otonom_basta.SOZ_BAS], tempo, 1.0, 0.0, kare / FPS), hiza or [])
    else:
        kelimeler = otonom_basta.yazi(metinler[len(k.baslar)], kare) if len(metinler) > len(k.baslar) else []
    film = os.path.join(k.klasor, "basta.wav")
    karistir(merak if tempo else [], yer._replace(baslar=[an + otonom_basta.SOZ_BAS], tempo=tempo or 1.0), film, False)
    otonom_basta.sesi_ekle(ses_wav, film, an, kare, basa_don)
    return otonom_basta.Bas(an, kare, otonom_basta.kirp(kelimeler, kare))


def kurgula(k: Kurgu, satirlar, metinler, yer: oa.Yerlesim, hizalar, out: str, calistir, notlar, dil: str = "tr") -> bool:
    """Anlatımı müzik ve ortam sesiyle karıştırır, altyazıyla birlikte görüntüye basar. hizalar(): kelimelerin ölçülen anları."""
    (w, h), ses_wav, ass = k.boyut, os.path.join(k.klasor, "miks.wav"), os.path.join(k.klasor, "ustyazi.ass")
    kesmeler = [x * yer.uzatma for x in kesme_anlari(k.prompt, k.parca)]
    basa_don = h > w and not k.bolum and yer.kuyruk <= 0
    satirlar, merak = otonom_basta.ayir(satirlar, len(k.baslar)) if k.basta else (satirlar, [])

    def karistir(satirlar, yer, wav: str, basa_don: bool) -> str:
        return oa.miks_yaz(satirlar, yer, k.ruh, kesmeler, wav, k.tohum, render.parca_promptlari(k.prompt, k.parca), k.parcalar, k.muzik, basa_don, k.muzik_dosya)
    notlar.append(karistir(satirlar, yer, ses_wav, basa_don and not k.basta))
    olculen, bas = [], None
    try:
        olculen = hizalar() if hizalar else []
        kelimeler = altyazi_kelimeleri(satirlar, metinler, yer, olculen[:len(satirlar)]) if hizalar else []
    except Exception as exc:            # yazısı eksik video, bir saatte çizilip hiç çıkmayan videodan iyidir
        kelimeler = []
        notlar.append(f"UYARI: altyazı yazılamadı ({type(exc).__name__}: {str(exc)[:120]})")
    if k.basta:
        try:
            bas = _basa_koy(k, merak, metinler, yer, kesmeler, kelimeler and olculen[len(satirlar):], ses_wav, karistir, basa_don)
            kelimeler = [*bas.kelimeler, *((a + bas.sn, b + bas.sn, x) for a, b, x in kelimeler)] if kelimeler else []
            notlar.append(f"sonu başta: {bas.an:.1f}. saniyeden {bas.sn:.1f} sn")
        except Exception as exc:        # açılış süstür: video başından başlayarak çıkar
            bas = None
            notlar.append(f"UYARI: sonu başta gösteren açılış yapılamadı ({type(exc).__name__}: {str(exc)[:120]})")
    degisen = [*kesmeler, *(x * yer.uzatma for a in k.ara_anlari or () for x in a)]     # sahne kesmeleri, ara çekimin başı ve sonu
    dolu = yazi_yeri.kutular(k.birlesik, render.parca_promptlari(k.prompt, k.parca), degisen, yer.sure, k.klasor, calistir) if kelimeler and h > w else []
    kayan = altyazi_stili.yaz(kelimeler, w, h, k.imza, yer.sure + (bas.sn if bas else 0), ass, k.stil, k.renk, dil, k.abone, k.yorum,
                              kesmeler=[x + (bas.sn if bas else 0) for x in degisen], kutular=yazi_yeri.kaydir(dolu, bas.an, bas.sn) if bas else dolu,
                              **({"kayma": bas.sn} if bas else {}))
    notlar.append(f"altyazı: {k.stil}" + (f", {kayan}" if kayan else ""))
    ok, bilgi = son_kodla(k.goruntu, ses_wav, ass, w, h, yer, out, calistir, gorunum_suzgeci(k.prompt, w, h), basa_don, bas)
    if not ok:
        notlar.append(f"son kodlama başarısız: {bilgi}")
        return False
    otonom_basta.isaretle(out, bas.sn if bas else 0)
    if kelimeler:       # yayında ayrı altyazı olarak da yüklenir (otonom_yayin.altyazi_ekle)
        Path(out + ".srt").write_text(altyazi_stili.srt(kelimeler, dil), encoding="utf-8")
    return True


def kapakla(k: Kurgu, yazi: str, metinler, yer: oa.Yerlesim, out: str, notlar, dil: str = "tr") -> None:
    try:                                # yazısız görüntüden: altyazı kapağa karışmaz. Kapak hatası videoyu düşürmez.
        rozet = {"tr": "{}. Bölüm", "en": "Part {}", "es": "Parte {}", "de": "Teil {}"}[dil].format(int(k.bolum)) if k.bolum else ""
        anlar = [b * yer.uzatma for b in k.baslar] + [yer.sure]
        cekim = otonom_kapak.cekim_puani(render.parca_promptlari(k.prompt, k.parca))
        otonom_kapak.uret(k.goruntu, yazi, out + ".kapak.jpg", k.renk, rozet, olcum=k.birlesik,
                          sahneler=list(zip(anlar, anlar[1:], metinler)), disla=[(a * yer.uzatma, b * yer.uzatma) for a, b in k.ara_anlari],
                          yuzler=k.yuzler() if k.yuzler else (),
                          cekimler=[(i * PARCA_SN * yer.uzatma, (i + 1) * PARCA_SN * yer.uzatma, p) for i, p in enumerate(cekim)], dil=dil,
                          secenek=otonom_kapak.SECENEK if dil == "tr" else 1,          # Mert yalnız asıl videonun kapağını seçer
                          suzgec=functools.partial(gorunum_suzgeci, k.prompt))
        for an in (out + ek + ".an" for ek in KAPAKLAR):        # kapağın anı videonun kendisinde aranır
            if (kayma := otonom_basta.suresi(out)) and os.path.isfile(an):
                Path(an).write_text(f"{float(Path(an).read_text()) + kayma:.3f}")
    except Exception as exc:
        notlar.append(f"UYARI: yazılı kapak üretilemedi: {type(exc).__name__}: {exc}"[:200])


def uret_video(is_id: str, prompt: str, seslendirme: str, sure: int, res: str, tts: str, dikey: bool, konu: str,
               py: str, calistir, asama, anlatici: str = "", tarz: str = "", altyazi: str = "oto", kapak: str = "",
               dizi: dict | None = None, ara_cekimler: list | None = None, kurgu: str = "", konusanlar: list | None = None,
               imza: str | None = None, anlatici_cins: str = "", anlatici_kayit: tuple[str, str] | None = None, foto: str = "", kurgu_kalsin: bool = False, muzik: str = "", muzik_dosya: str = "",
               abone: bool = False, yorum: str = "", basta: str | bool = "") -> dict:
    """{"yol": son mp4 | None, "ses_ok": bool, "parcalar": [...], "notlar": [...], "kurgu": Kurgu | None, "okuma": otonom_yeniden için}

    calistir(cmd, zaman_asimi, ek_ortam) -> (rc, çıktı kuyruğu). ses_ok yalnız anlatım gerçekten videodaysa True.
    altyazi: otonom_altyazi.STILLER anahtarı ya da "oto". kapak: kapak yazısı; kapak <yol>.kapak.jpg dosyasına yazılır.
    dizi: {"id", "bolum"}; aynı dizinin bölümleri aynı kahraman görselinden çizilir.
    ara_cekimler: [{"sahne": 1'den sayılır, "prompt"}], kurgu: "sade" ise hiçbiri çizilmez (otonom_kurgu).
    konusanlar: seslendirme satırı başına, sözü ekranda söyleyen kişi ya da null (otonom_konusma).
    imza: köşedeki kanal adı; None ise otonom_altyazi.IMZA, boşsa imzasız.
    anlatici_cins: "kadin", "erkek" ya da "" (otonom_audio.cins_bul). anlatici_kayit: klonlanacak ses, (ses dosyası, okuduğu söz); muzik: otonom_audio.MUZIK_PAYI; muzik_dosya: Mert'in yüklediği müzik;
    verilince ton yalnız müziği seçer (otonom_audio.kendi_kaydi). foto: kahramanın fotoğrafı; ortak ana görsel ona bakılarak çizilir.
    abone: videonun son saniyelerinde "Abone Ol" etiketi belirir. yorum: videoyu isteyen izleyicinin sözü, ilk saniyelerde balonda durur.
    basta: sonu başta gösteren açılış; orada okunacak söz ya da True (otonom_basta). Üç sahneden kısa ve konuşmalı videoda yapılmaz.
    kurgu_kalsin: ara klasör silinmez, "kurgu" ile döner; onu çağıran siler."""
    notlar: list[str] = []
    if (noktali := noktala(prompt)) != prompt:
        prompt = noktali
        notlar.append("senaryonun noktalı virgülle bağladığı cümleler ayrıldı")
    prompt = cizilir(prompt)
    if (net := netlestir(prompt)) != prompt:
        prompt = net
        notlar.append("sahne metnindeki bulanıklık isteği net görüntüye çevrildi")
    if (giysili := giysi_hafizasi(prompt)) != prompt:
        prompt = giysili
        notlar.append("bir sahnede çıkan ya da verilen giysi sonraki sahnelerde de öyle kaldı")
    if (islak := islak_hafizasi(prompt)) != prompt:
        prompt = islak
        notlar.append("ıslanan kişi kuruyana kadar ıslak çizildi")
    is_id = re.sub(r"\W", "", is_id) or str(int(time.time()))
    tohum = zlib.crc32(is_id.encode()) % 100000
    parca = max(1, min(6, -(-sure // int(PARCA_SN))))
    klasor = os.path.join(CIKTI, f"ara_{is_id}")
    os.makedirs(klasor, exist_ok=True)
    video_sn = parca * PARCA_SN
    metinler = oa.sigdir(oa.satirlari_ayir(seslendirme), video_sn)
    kisiler = otonom_konusma.kisiler(konusanlar, len(metinler))
    konusma = konusan_parcalar(kisiler, metinler, parca, klasor)
    if konusanlar and not any(kisiler):
        notlar.append("UYARI: konuşan kişiler tanınmadı, sözleri anlatıcı okudu")
    # Sahne bir parçadan uzunsa ara planın hangi parçaya gireceği belirsizdir. Konuşan yüzün üstüne ara plan girmez.
    sahneler = render.sahnelere_ayir(prompt)
    secilen = kurgu_.ara_sec(ara_cekimler, parca, kurgu) if len(sahneler) == parca else []
    secilen = [(no, netlestir(cizilir(noktala(p)))) for no, p in secilen if not konusma[no]]
    kirik, secilen = kirik_hafizasi(prompt, secilen)
    if kirik != prompt:
        prompt, sahneler = kirik, render.sahnelere_ayir(kirik)
        notlar.append("kırılan eşya kırıldığı sahnede ve sonrasında kırık çizildi")
    yapilan, secilen = yarim_hafizasi(prompt, secilen)
    if yapilan != prompt:
        prompt, sahneler = yapilan, render.sahnelere_ayir(yapilan)
        notlar.append("yapılan eşya bitene kadar yarım çizildi")
    acilan, secilen = acik_hafizasi(prompt, secilen)
    if acilan != prompt:
        prompt, sahneler = acilan, render.sahnelere_ayir(acilan)
        notlar.append("açılan eşya sonraki sahnelerde açık çizildi")
    aralar = kurgu_.bozmayan(sahneler, secilen)
    if len(aralar) < len(secilen):
        notlar.append("UYARI: tarifi sahnelerin düzenine uymayan ara plan çizilmedi: " +
                      ", ".join(f"{no + 1}. sahne" for no, _ in secilen if no not in dict(aralar)))
    basta_mi = bool(basta) and not any(kisiler) and len(kesme_anlari(prompt, parca)) > 1
    okunan = [*metinler, *filter(None, [otonom_basta.soz(basta, metinler) if basta_mi else ""])]        # hikâyenin satırları, sonra başa konan söz
    if basta and not basta_mi:
        notlar.append("sonu başta gösteren açılış bu videoda yapılmaz (konuşmalı ya da üç sahneden kısa)")
    sonuc = {"yol": None, "ses_ok": False, "parcalar": [], "notlar": notlar, "kurgu": None, "okuma": None}

    anlar = [("", time.time())]         # aşama süreleri nota yazılır: hız işinde darboğaz ölçümle seçilsin
    ruh = oa.ruh_bul(f"{konu} {seslendirme}", prompt, anlatici, tarz)
    # Dizinin bölümleri tek sesle sürsün: bir bölüm birinci, öteki üçüncü ağızdan yazılınca anlatıcı değişmesin
    cins = oa.cins_bul([] if dizi else metinler, prompt, ruh, anlatici_cins)
    baslar = sahne_baslari(len(metinler), parca)

    def seslendir(kart: int | None = None):
        ortam = {} if kart is None else {"CUDA_VISIBLE_DEVICES": str(kart), "MERT_SES_BELLEK_GB": "9"}
        return oa.seslendirme_hazirla(okunan, ruh, tts, klasor, lambda c, z, o: calistir(c, z, {**(o or {}), **ortam}), tohum,
                                      [otonom_konusma.kayit(k) for k in kisiler], cins, anlatici_kayit)

    def yerlestir(satirlar) -> oa.Yerlesim:
        satirlar, _ = otonom_basta.ayir(satirlar, len(baslar))
        return oa.yerlesim_hesapla([baslar[no] for no, _, _ in satirlar], [d for _, _, d in satirlar], video_sn,
                                   [bool(kisiler[no]) for no, _, _ in satirlar])

    def sesi_bekle() -> None:
        """Okuma bitince konuşan parçaların dudağını sürecek sesler yazılır; Kandinsky çizime bundan sonra başlar."""
        if not ses_isi:
            return
        wait([ses_isi], 1200 if any(kisiler) else 900)
        try:
            if any(konusma) and ses_isi.done() and (satirlar := ses_isi.result()[0]):
                yer = yerlestir(satirlar)
                for no, k in enumerate(konusma):
                    if k:
                        otonom_konusma.klip_sesi_yaz(otonom_konusma.klip_sesi(satirlar, yer, k["satir"], (no - k["sira"]) * PARCA_SN, k["sira"]), k["ses"])
                        dudaklar.append(no)
        except Exception as exc:        # dudak söze uymasa da görüntü çizilsin
            notlar.append(f"UYARI: konuşan sahnelerin sesi hazırlanamadı: {type(exc).__name__}: {exc}"[:200])

    dudaklar: list[int] = []            # dudağı bu okumaya göre çizilen parçalar
    # Ses görüntüye bağlı değil: görüntü çizilirken üretilir (son kartta; ilk kartta sahne kareleri çiziliyor)
    with ThreadPoolExecutor(1) as havuz:
        ses_isi = havuz.submit(seslendir, max(0, gpu_sayisi() - 1)) if _paralel_ses_olur() else None
        parcalar = goruntu_uret(" ||| ".join([prompt, *(p for _, p in aralar)]), parca + len(aralar), dikey, is_id, tohum, py, klasor,
                                calistir, notlar, dizi, parca, sesi_bekle, konusma, foto, metinler)
    if not parcalar:
        return sonuc
    prompt = otonom_sadelestir.sade_metin(prompt, _kare_kaydi(klasor))
    sonuc["parcalar"] = parcalar + [p + ek for p in parcalar for ek in (".son.png", ".cube", ".ses.wav")]
    parcalar, aralar = parcalar[:parca], [(no, p) for (no, _), p in zip(aralar, parcalar[parca:])]
    if aralar:
        notlar.append("ara plan: " + ", ".join(f"{no + 1}. sahne" for no, _ in aralar))

    anlar.append(("görüntü", time.time()))
    asama("1/2 Görüntü bitti, seslendirme yapılıyor")
    try:
        satirlar, ses_notlari = ses_isi.result() if ses_isi else ([], [])
    except Exception as exc:        # disk ya da bozuk sonuç dosyası, hazır görüntüyü düşürmesin
        print(f"[ses] eşzamanlı okuma düştü: {type(exc).__name__}: {exc}", flush=True)
        satirlar, ses_notlari = [], []
    # Kart doluyken düştüyse boş kartta yeniden; dudaklar bir okumaya göre çizildiyse o okuma kalır
    if not satirlar or (any("başarısız" in n for n in ses_notlari) and not dudaklar):
        satirlar, ses_notlari = seslendir()
    notlar += ses_notlari
    yer = yerlestir(satirlar)
    if yer.sure > video_sn:
        notlar.append(f"son söz tamamlansın diye video {video_sn:.0f} -> {yer.sure:.1f} sn")

    # İşlemcide çalışır: kart 60 fps karelerini üretirken aynı anda ölçülür, kartı bekletmez
    hiza_isi = (ThreadPoolExecutor(1).submit(kelime_hizalari, satirlar, okunan, klasor, calistir, notlar)
                if os.environ.get("MERT_BURNED_SUBS", "1") == "1" else None)
    # Yürüyen insanın adımları da şimdi ölçülür (saniyeler sürer), miks beklemez; hatası filmi düşürmez, yürüyen yoksa hiçbir şey açılmaz
    ThreadPoolExecutor(1).submit(otonom_ayak.onden_olc, render.parca_promptlari(prompt, parca), parcalar, PARCA_SN)

    anlar.append(("ses", time.time()))
    asama("1/2 60 fps yapılıyor")
    birlesik = os.path.join(klasor, "birlesik.mp4")
    kesmeler = birlestir(parcalar, yer.uzatma, birlesik, aralar)
    yuz_isi = ThreadPoolExecutor(1).submit(kapak_yuzleri, birlesik, klasor, calistir) if kapak else None      # işlemcide, kartı bekletmez
    ara_anlari = [(no * PARCA_SN + kurgu_.BAS_SN, no * PARCA_SN + kurgu_.BAS_SN + kurgu_.SURE_SN) for no, _ in aralar]
    if hiza_isi and dikey:          # yazı yüzün, hayvanın ve ana eşyanın üstüne gelmesin; o da işlemcide, 60 fps ile aynı anda ölçülür
        yazi_yeri.onden_olc(birlesik, render.parca_promptlari(prompt, parca), [x * yer.uzatma for x in [*kesme_anlari(prompt, parca), *(x for a in ara_anlari for x in a)]],
                            yer.sure, klasor, calistir)
    coz = cozunurluk_bul(res)
    goruntu = altmis_fps(birlesik, coz, klasor, calistir, notlar, kesmeler,
                         not otonom_kareler.CIZIM.search(prompt))
    if goruntu is None:
        return sonuc
    anlar.append(("60 fps", time.time()))
    asama("1/2 Son kurgu yapılıyor")
    k = Kurgu(klasor, goruntu, birlesik, prompt, parca, parcalar, okunan, baslar, yer.uzatma, coz, hedef_boyut(coz, dikey), ruh, cins,
              tohum if muzik_dosya or muzik == "yok" else oa.muzik_tohumu(ruh, tohum, dizi, CIKTI),
              *altyazi_stili.stil_sec(altyazi, ruh), altyazi_stili.imza_yaz(imza), dizi.get("bolum") if dizi else None, ara_anlari,
              yuz_isi.result if yuz_isi else None, muzik, muzik_dosya, abone, yorum, basta_mi)
    out = k.cikti(f"otonom_{is_id}")
    if not kurgula(k, satirlar, okunan, yer, hiza_isi.result if hiza_isi else None, out, calistir, notlar):
        return sonuc
    anlar.append(("son kurgu", time.time()))
    o = olc(out)
    notlar.append(f"{o['w']}x{o['h']} {o['fps']:.0f} fps {o['sure']:.1f} sn")
    notlar.append("süreler: " + ", ".join(f"{ad} {t - onceki:.0f} sn" for (_, onceki), (ad, t) in zip(anlar, anlar[1:])))
    kapakla(k, kapak, okunan, yer, out, notlar)
    try:
        sahneler_ = render.parca_promptlari(prompt, parca)
        arkadan = kandinsky.sirttan(sahneler_)
        if donen := kandinsky.uydurulan_yuzler(yuz_isi.result() if yuz_isi else [], PARCA_SN * yer.uzatma,
                                               [p in arkadan and not k for p, k in zip(sahneler_, konusma)]):
            notlar.append(f"DİKKAT: sırtı dönük kahraman kameraya döndü, yüzünü model uydurdu: parça {', '.join(map(str, donen))}")
    except Exception as exc:
        print(f"[kandinsky] sırt dönüşü ölçülemedi: {type(exc).__name__}: {exc}", flush=True)
    dizi_gorselini_sakla(dizi, klasor, notlar)
    sonuc["kahraman"] = kahraman_resmi(klasor)
    if not kurgu_kalsin:
        shutil.rmtree(klasor, ignore_errors=True)
    sonuc.update(yol=out, ses_ok=bool(satirlar))
    if kurgu_kalsin:
        sonuc.update(kurgu=k, okuma={"satirlar": satirlar, "yer": yer, "hizalar": hiza_isi.result() if hiza_isi else None})
    return sonuc
