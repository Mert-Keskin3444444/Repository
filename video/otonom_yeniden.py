"""Bitmiş videoyu yeniden çizmeden düzeltir: anlatan ses, müziğin düzeyi, altyazı stili ya da kapak yazısı değişir, görüntü aynı kalır.

Yayınlanan videonun yazısız görüntüsü ve okuması SAKLI klasöründe durur: en çok 10 video, 7 gün. Mert botta seçip sıraya koyunca
(video/telegram/cizmeden.js) kuyruğa asıl işin kopyası girer: "hazir_video": "kurgu:<asıl iş>" ve "yeniden": {"asil", "ses", "ton",
"muzik", "paylas"}. Yenisi YouTube'a hep gizli yüklenir, herkese açmak Mert'in dokunuşuna kalır. Yalnız kapak değiştiyse ("kapak": YouTube'daki video)
yeni video yüklenmez, o videonun kapağı yenilenir. "diller" yazılıysa yeni video değil, o dillerdeki sürüm yapılır (otonom_dil.sonradan_yap).
Saklama asıl üretimi hiçbir durumda düşürmez.

"yeniden"de "sahne" (1'den sayılır) varsa yalnız o sahne baştan çizilir: karesi saklanan ana görselden ve yüz portrelerinden, klibi o kareden. Yeni
klip görüntünün kopyasında eskisinin yerine geçer, anlatım, müzik ve altyazı aynı yerleşimle yeniden kurgulanır. Çıkan video kendi adıyla saklanır,
ikinci bir sahnesi ondan değiştirilir; asıl videonun kaydına dokunulmaz.
"""
from __future__ import annotations

import functools
import json
import os
import re
import shutil
import subprocess
import threading
import time
import zlib

CIKTI = os.environ.get("MERT_OUT_DIR", "/workspace/outputs")
SAKLI = os.path.join(CIKTI, "kurgu")
EN_COK_VIDEO, EN_COK_GUN = 10, 7
EN_COK_BAYT = 15 * 10**9        # saklananların toplamı
EN_AZ_BOS = 20 * 10**9          # diskte bundan az yer kaldıysa önce en eski kayıtlar silinir; yetmezse saklanmaz
EN_COK_BEKLEME = 1.5            # sözler görüntüden bundan uzunsa son kare göze batacak kadar donar (sn)
ISARET = "kurgu:"
KARELER = "kareler.json"        # sahne kareleri, ana görsel ve yüz portreleri; yoksa tek sahne değiştirilemez
_KARE = "kare_"                 # o resimlerin adı böyle başlar
_YERLER = {"klasor", "goruntu", "birlesik", "parcalar", "yuzler", "muzik_dosya"}      # Kurgu'nun ayrı saklanan alanları; ötekiler, sonradan eklenen de, olduğu gibi yazılır


def _boyut(klasor: str) -> int:
    return sum(g.stat().st_size for g in os.scandir(klasor) if g.is_file())


def temizle() -> list[dict]:
    """Eskiyen, sayıyı ya da yeri aşan ve yarım kalan kayıtları siler; kalanları yeniden eskiye döner; bot şimdiki sesi ve tonu buradan yazar,
    "Sahneyi Değiştir" düğmesini yalnız "sahne" işaretlilerde gösterir."""
    kalan, toplam = [], 0
    try:
        klasorler = sorted((g.path for g in os.scandir(SAKLI) if g.is_dir()), key=os.path.getmtime, reverse=True)
    except OSError:
        return []
    for yol in klasorler:
        try:
            with open(os.path.join(yol, "kurgu.json"), encoding="utf-8") as f:
                x = json.load(f)
            ts = float(x["ts"])
            toplam += _boyut(yol)
            if len(kalan) < EN_COK_VIDEO and toplam <= EN_COK_BAYT and time.time() - ts < EN_COK_GUN * 86400:
                kalan.append({"id": os.path.basename(yol), "ts": round(ts * 1000), "cins": x.get("cins"), "ruh": x.get("ruh"),
                              **({"sahne": True} if os.path.isfile(os.path.join(yol, KARELER)) else {})})
                continue
        except (OSError, ValueError, KeyError, TypeError):
            pass
        shutil.rmtree(yol, ignore_errors=True)
    return kalan


def _yer_ac() -> float:
    """Disk azalınca en eski düzeltme kaydından başlayıp yer açar: yoksa yeni videonun "Sahneyi Değiştir" kaydı tutulmaz, eskilerinki bir hafta dururdu.
    Yalnız bu klasördeki kayıtlar silinir; biten videoya ve arşive dokunulmaz. Hepsi birden yetmeyecekse hiçbiri silinmez.
    Boş yeri (bayt) döner: ağ diski silineni geç gösterdiğinden silinenin boyu eklenmiştir."""
    bos = shutil.disk_usage(CIKTI).free
    if bos >= EN_AZ_BOS:
        return bos
    kayitlar = [(x["id"], _boyut(os.path.join(SAKLI, x["id"]))) for x in reversed(temizle())]                # en eskiden
    print(f"[yeniden] diskte {bos / 1e9:.0f} GB boş, düzeltme kayıtları {sum(b for _, b in kayitlar) / 1e9:.1f} GB", flush=True)
    if bos + sum(b for _, b in kayitlar) < EN_AZ_BOS:
        return bos
    for ad, boyut in kayitlar:
        if bos >= EN_AZ_BOS:
            break
        shutil.rmtree(os.path.join(SAKLI, ad), ignore_errors=True)
        bos += boyut
        print(f"[yeniden] en eski düzeltme kaydı silindi: {ad}", flush=True)
    return bos


def sakla(is_id: str, kurgu, okuma: dict | None) -> list[dict]:
    """Yayınlanan videonun görüntüsünü ve okumasını saklar (dosyalar taşınır, kopyalanmaz) ve duranların listesini döner. Hiçbir hata dışarı çıkmaz."""
    try:
        if kurgu and okuma and okuma["satirlar"]:
            _sakla(os.path.join(SAKLI, os.path.basename(is_id)), kurgu, okuma)
    except Exception as exc:
        print(f"[yeniden] görüntü saklanamadı: {type(exc).__name__}: {exc}", flush=True)
    try:
        return temizle()
    except Exception as exc:
        print(f"[yeniden] eski kayıtlar silinemedi: {type(exc).__name__}: {exc}", flush=True)
        return []


def _sakla(hedef: str, k, okuma: dict) -> None:
    adlar = {k.goruntu: "goruntu.mp4", k.birlesik: "birlesik.mp4"}
    for i, p in enumerate(k.parcalar):              # adım ve kapı sesleri parçaların kendi sesinden ölçülür (otonom_ayak, otonom_olay)
        adlar |= {p: f"parca_{i}.mp4", p + ".ses.wav": f"parca_{i}.mp4.ses.wav"}
    adlar |= {yol: f"soz_{no:02d}.wav" for no, yol, _ in okuma["satirlar"]}
    kareler = _kare_kaydi(k.klasor)
    adlar |= {yol: _KARE + os.path.basename(yol) for yol in _resimleri(kareler)}
    adlar = {yol: ad for yol, ad in adlar.items() if os.path.isfile(yol)}
    if sum(map(os.path.getsize, adlar)) > EN_COK_BAYT / 3 or _yer_ac() < EN_AZ_BOS:
        print("[yeniden] diskte yer az, görüntü saklanmadı", flush=True)
        return
    kayit = {"ts": time.time(), **{a: x for a, x in k._asdict().items() if a not in _YERLER}, "parcalar": [adlar[p] for p in k.parcalar], "yuzler": k.yuzler() if k.yuzler else None,
             "satirlar": [(no, adlar[yol], sn) for no, yol, sn in okuma["satirlar"]], "yer": okuma["yer"], "hizalar": okuma["hizalar"]}
    yazi = json.dumps(kayit, ensure_ascii=False)
    shutil.rmtree(hedef, ignore_errors=True)
    os.makedirs(hedef)
    for yol, ad in adlar.items():
        os.replace(yol, os.path.join(hedef, ad))
    if kareler:
        with open(os.path.join(hedef, KARELER), "w", encoding="utf-8") as f:
            json.dump(_cevir(kareler, lambda x: adlar.get(x, x)), f, ensure_ascii=False)
    with open(os.path.join(hedef, "kurgu.json"), "w", encoding="utf-8") as f:       # en son: yarım kalan kaydı temizle() siler
        f.write(yazi)


def _cevir(x, f):
    """JSON'daki bütün yazılara f uygular."""
    if isinstance(x, dict):
        return {a: _cevir(y, f) for a, y in x.items()}
    return [_cevir(y, f) for y in x] if isinstance(x, list) else f(x) if isinstance(x, str) else x


def _resimleri(kareler: dict) -> list[str]:
    return [y for y in (kareler.get("ana"), *(kareler.get("kareler") or []), *(x["yol"] for ad in ("yuzler", "portreler") for x in kareler.get(ad) or []),
                        *(kareler.get("yanlar") or {}).values()) if y]


def _kare_kaydi(klasor: str) -> dict:
    """Kare adımının kaydı, resimleri tam yoluyla; kayıt yoksa ya da bir resmi eksikse boş: yarım kayıttan çizilen sahne ötekilere uymaz."""
    try:
        with open(os.path.join(klasor, KARELER), encoding="utf-8") as f:
            x = _cevir(json.load(f), lambda y: os.path.join(klasor, y) if y.startswith(_KARE) else y)
        return x if "portreler" in x and all(map(os.path.isfile, _resimleri(x))) else {}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def _kopya(yol: str, klasor: str) -> str:
    """Saklanan dosyanın iş klasöründeki eşi. Aynı diskte bağlanır, yer tutmaz; üstüne hiç yazılmaz, yalnız taşınır ya da silinir."""
    hedef = os.path.join(klasor, os.path.basename(yol))
    if os.path.isfile(yol) and not os.path.isfile(hedef):
        os.makedirs(klasor, exist_ok=True)
        try:
            os.link(yol, hedef)
        except OSError:
            shutil.copyfile(yol, hedef + ".tmp")
            os.replace(hedef + ".tmp", hedef)
    return hedef


def _kucuk_kareler(yol: str, ilk: int, adet: int):
    """ilk'ten başlayan karelerin küçük gri hâli, kare başına bir satır."""
    import numpy as np

    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vf", f"select=between(n\\,{ilk}\\,{ilk + adet - 1}),scale=54:96:flags=area,format=gray", "-vsync", "0",
                          "-f", "rawvideo", "-"], capture_output=True, check=True, timeout=600).stdout
    return np.frombuffer(ham, np.uint8).reshape(-1, 54 * 96).astype(np.float32)


def _kesme(goruntu: str, birlesik: str, kare: int, toplam: tuple[int, int], fps: float) -> int:
    """birlesik'te `kare`de başlayan sahnenin 60 fps görüntüdeki ilk karesi. Ara kare adımı kesmeyi kendi kuralıyla yuvarlar; hesapla bulmak bir kare
    kayınca eski sahne tek karelik çakma bırakırdı. toplam: (birlesik, goruntu) kare sayıları."""
    import numpy as np

    if kare <= 0 or kare >= toplam[0]:
        return 0 if kare <= 0 else toplam[1]
    pay, orta = 5, round(kare * 60 / fps)
    once, sonra = _kucuk_kareler(birlesik, kare - 1, 2)
    g = _kucuk_kareler(goruntu, orta - pay, 2 * pay)
    eski, yeni = (np.abs(g - x).mean(1) for x in (once, sonra))
    return orta - pay + int(np.argmin([eski[:n].sum() + yeni[n:].sum() for n in range(len(g) + 1)]))


def _yerine_koy(asil: str, yeni: str, bas: int, son: int, out: str, kayipsiz: bool) -> None:
    """asil'in [bas, son) karelerinin yerine yeni'yi koyar; kare sayısı ve süre değişmez, bir iki kare kısa gelen yeni klibin son karesi uzar."""
    import kodlayici
    import otonom_uretim as u

    o, renk = u.olc(asil), subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt", "-of", "csv=p=0", asil], text=True).strip()
    dilimler = [f"[1:v]tpad=stop_mode=clone:stop=8,trim=end_frame={son - bas},setpts=PTS-STARTPTS,scale={o['w']}:{o['h']}:flags=lanczos,setsar=1,format={renk}[y]"]
    sira = "[y]"
    if bas > 0:
        dilimler.append(f"[0:v]trim=end_frame={bas},setpts=PTS-STARTPTS,setsar=1[a]")
        sira = "[a]" + sira
    if son < o["kare"]:
        dilimler.append(f"[0:v]trim=start_frame={son},setpts=PTS-STARTPTS,setsar=1[b]")
        sira += "[b]"
    dilimler.append(f"{sira}concat=n={sira.count('[')}:v=1,settb=1/90000,setpts=N/({o['fps']:.6f}*TB)[v]")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", asil, "-i", yeni, "-filter_complex", ";".join(dilimler), "-map", "[v]", "-r", f"{o['fps']:.6f}", "-video_track_timescale", "90000",
                    # 60 fps görüntü sonda bir kez daha kodlanır; crf 4 onu 52 dB'nin altına düşürmüyor (29 Aralık ölçümü)
                    "-c:v", "libx264", *(["-preset", "ultrafast", "-qp", "0"] if kayipsiz else ["-preset", "veryfast", "-crf", "4"]), *kodlayici.BT709_ETIKET, out],
                   check=True, timeout=1800)
    if u.olc(out)["kare"] != o["kare"]:
        raise RuntimeError(f"yeni sahne yerine oturmadı ({u.olc(out)['kare']} / {o['kare']} kare)")


def _sahneyi_degistir(k, depo: str, no: int, metin: dict, is_id: str, calistir, notlar: list[str]):
    """no. sahnesi (0'dan sayılır) baştan çizilmiş Kurgu; bütün dosyaları iş klasöründedir."""
    import otonom_kandinsky as kandinsky
    import otonom_kareler
    import otonom_render as render
    import otonom_uretim as u
    import otonom_yerel as yerel
    from otonom_acik import acik_hafizasi
    from otonom_ayni import giysi_hafizasi
    from otonom_islak import islak_hafizasi
    from otonom_kirik import kirik_hafizasi
    from otonom_netlik import cizilir, su_halkasi

    sahneler, yeni = render.sahnelere_ayir(k.prompt), render.sahnelere_ayir(metin["prompt"])
    parcalar = [i for i, s in enumerate(render.parca_sahneleri(len(sahneler), k.parca)) if s == no]
    eski = _kare_kaydi(depo)
    if len(yeni) != len(sahneler) or not parcalar:
        raise RuntimeError(f"{no + 1}. sahne bu videoda bulunamadı")
    if not eski:
        raise RuntimeError("videonun kareleri ve yüz portreleri saklı değil, sahnesi tek başına değişemiyor")
    if not (kandinsky.acik() and kandinsky.hazir()):
        raise RuntimeError("görüntü modeli kurulu değil, sahne çizilemedi")
    # Eski kurallarla çizilmiş videonun kahramanı eski tarifiyle kalır: tarifi yalnız bu sahnede değişirse sahne ötekilerden kopar
    sahneler[no] = yeni[no]
    if cizilir(k.prompt) == k.prompt:           # film bütün hâlinde: feneri başka sahnede yanan filmde "unlit" sözüne dokunulmaz
        sahneler = render.sahnelere_ayir(cizilir(" ||| ".join(sahneler)))
    sahneler[no] = u.netlestir(su_halkasi(sahneler[no]))
    prompt, klasor, tohum = acik_hafizasi(kirik_hafizasi(islak_hafizasi(giysi_hafizasi(" ||| ".join(sahneler))))[0])[0], k.klasor, zlib.crc32(is_id.encode()) % 100000
    dikey, kareler, resimler = k.boyut[1] > k.boyut[0], os.path.join(klasor, KARELER), os.path.join(klasor, "kareler")
    with open(os.path.join(klasor, "parcalar.json"), "w", encoding="utf-8") as f:       # pod kapanır da iş yarım kalırsa klasörü daemon'un temizliği siler
        json.dump([], f)

    yerel.basla([u.GORSEL_ENV, os.path.dirname(os.path.dirname(kandinsky.python()))])
    calistir, bitti = yerel.sar(calistir), threading.Event()
    threading.Thread(target=u._modelleri_onden_oku, daemon=True, args=(resimler, bitti, lambda: kandinsky.onden_oku(False))).start()
    try:
        if not os.path.isfile(kareler):         # yarım kalan işin devamında kare hazırdır
            render.ilerleme_bildir(f"1/2 Görüntü: {no + 1}. sahnenin ilk karesi çiziliyor")
            asil, gecici = os.path.join(klasor, "asil_kareler.json"), kareler + ".yarim"
            with open(asil, "w", encoding="utf-8") as f:
                json.dump(eski, f)
            w, h = render.boyutlar("720p", dikey, render.PROFIL_5B.kat)
            rc, cikti = calistir(["bash", str(u.KOK / "runpod/gorsel_kurulum.sh")], 1500, {"GORSEL_ENV": u.GORSEL_ENV})
            if rc == 0:
                if calistir(["bash", str(u.KOK / "runpod/denetci_kurulum.sh")], 900, {"GORSEL_ENV": u.GORSEL_ENV})[0]:
                    notlar.append("UYARI: kare denetçisi kurulamadı, kare metinle karşılaştırılmadan çizildi")
                u.gercek_kur(calistir, notlar)
                cizildi, cikti = u.kareleri_cizdir([os.path.join(u.GORSEL_ENV, "bin/python"), str(u.KOK / "otonom_kareler.py"), "--prompt", prompt, "--en", str(w), "--boy", str(h),
                                                    "--tohum", str(tohum), "--klasor", resimler, "--yalniz", str(no + 1), "--eski", asil], gecici, 1200, calistir, notlar)
            if rc or not cizildi:
                raise RuntimeError(f"{no + 1}. sahnenin karesi çizilemedi: {cikti[-160:]}")
            os.replace(gecici, kareler)
    finally:
        bitti.set()
    with open(kareler, encoding="utf-8") as f:
        kusur = json.load(f)["gecmeyen"][no]
    notlar += [f"yalnız {no + 1}. sahne yeniden çizildi", *([f"denetçinin geçiremediği: {no + 1}. sahne {kusur}"] if kusur else [])]
    ilk_not = len(notlar)
    klipler = kandinsky.uret(prompt, k.parca, kareler, tohum, is_id, klasor, klasor, calistir, notlar, yalniz=parcalar)
    # Klip denetimi çizdiklerini 1'den sayar; kusuru sahnesine bağlayan otonom_kalite videodaki parça numarasını okur
    notlar[ilk_not:] = [re.sub(r"\bparça (\d+)/\d+", lambda m: f"parça {parcalar[int(m[1]) - 1] + 1}/{k.parca}", n) for n in notlar[ilk_not:]]
    if not klipler:
        raise RuntimeError(f"{no + 1}. sahne çizilemedi: {notlar[-1][-160:]}")

    kopya = os.path.join(klasor, "asil")
    for yol in k.parcalar:
        _kopya(yol + ".ses.wav", kopya)
    hepsi = [klipler[parcalar.index(i)] if i in parcalar else _kopya(yol, kopya) for i, yol in enumerate(k.parcalar)]
    u.renk_esitle(hepsi, prompt, kareler, notlar)
    klip = os.path.join(klasor, "yeni.mp4")
    kesmeler = u.birlestir(klipler, k.uzatma, klip)
    render.ilerleme_bildir("1/2 60 fps yapılıyor")
    altmis = u.altmis_fps(klip, k.coz, klasor, calistir, notlar, kesmeler, not otonom_kareler.CIZIM.search(prompt))
    if altmis is None:
        raise RuntimeError(f"{no + 1}. sahne 60 fps yapılamadı")
    render.ilerleme_bildir("1/2 Son kurgu yapılıyor, yeni sahne yerine konuyor")
    o, kareler_n = u.olc(k.birlesik), [u.olc(yol)["kare"] for yol in k.parcalar]
    bas, son = sum(kareler_n[:parcalar[0]]), sum(kareler_n[:parcalar[-1] + 1])
    toplam = o["kare"], u.olc(k.goruntu)["kare"]
    birlesik, goruntu = (os.path.join(klasor, ad) for ad in ("birlesik.mp4", "goruntu.mp4"))
    _yerine_koy(k.goruntu, altmis, *(_kesme(k.goruntu, k.birlesik, x, toplam, o["fps"]) for x in (bas, son)), goruntu, False)
    _yerine_koy(k.birlesik, klip, bas, son, birlesik, True)
    # Eski sahnenin ortasındaki ara plan yeni sahneyi anlatmaz, onunla birlikte çıkar
    aralar = [a for a in k.ara_anlari if int(a[0] // u.PARCA_SN) not in parcalar]
    return k._replace(prompt=prompt, goruntu=goruntu, birlesik=birlesik, parcalar=hepsi, ara_anlari=aralar)


def _ac(asil: str, klasor: str):
    """(Kurgu, satırlar, yerleşim, hizalar). Görüntü saklı değilse RuntimeError."""
    import otonom_audio as oa
    import otonom_uretim as u

    depo = os.path.join(SAKLI, os.path.basename(asil))
    try:
        with open(os.path.join(depo, "kurgu.json"), encoding="utf-8") as f:
            x = json.load(f)
    except (OSError, ValueError) as exc:
        raise RuntimeError(f"videonun görüntüsü artık saklı değil (en çok {EN_COK_VIDEO} video, {EN_COK_GUN} gün durur)") from exc
    k = u.Kurgu(klasor=klasor, goruntu=os.path.join(depo, "goruntu.mp4"), birlesik=os.path.join(depo, "birlesik.mp4"),
                parcalar=[os.path.join(depo, p) for p in x["parcalar"]], yuzler=None, **{a: x[a] for a in u.Kurgu._fields if a in x and a not in _YERLER})
    return k._replace(boyut=tuple(x["boyut"])), x["yuzler"], [(no, os.path.join(depo, ad), sn) for no, ad, sn in x["satirlar"]], oa.Yerlesim(*x["yer"]), x["hizalar"]


def _secimle(k, yuzler, job: dict, calistir, muzik_dosya: str):
    """Kurgu, işte seçilen ses, ton, altyazı ve müzikle."""
    import otonom_altyazi
    import otonom_audio as oa
    import otonom_uretim as u

    istek = job["yeniden"]
    ruh = str(job.get("anlatici")) if istek.get("ton") and job.get("anlatici") in oa.RUHLAR else k.ruh
    cins = str(job.get("anlatici_cins")) if istek.get("ses") and job.get("anlatici_cins") in oa.CINSLER else k.cins
    stil, renk = otonom_altyazi.stil_sec(str(job.get("altyazi") or "oto"), ruh)
    return k._replace(ruh=ruh, cins=cins, stil=stil, renk=renk, muzik=str(job.get("muzik") or ""), muzik_dosya=muzik_dosya,
                      yuzler=functools.cache(lambda: u.kapak_yuzleri(k.birlesik, k.klasor, calistir) if yuzler is None else yuzler))


def ac(job: dict, calistir, muzik_dosya: str = ""):
    """Saklanan videonun Kurgu'su, işin seçimleriyle; öteki dildeki sürüm bundan yapılır (otonom_dil.sonradan_yap)."""
    k, yuzler, *_ = _ac(str(job["yeniden"]["asil"]), calisma(job))
    return _secimle(k, yuzler, job, calistir, muzik_dosya)


def kur(job: dict, metin: dict, kendi_ses, calistir, notlar: list[str], muzik_dosya: str = "") -> tuple:
    """(düzeltilmiş videonun dosyası, Kurgu, okuma); yalnız kapak isteniyorsa (kapağın yanında duracağı ad, None, None). Olmazsa RuntimeError.
    Sahnesi değişenin Kurgu'su sakla() ile kendi adıyla saklanır; ötekilerin görüntüsü asılın kaydındadır, yalnız okunur."""
    import otonom_audio as oa
    import otonom_basta
    import otonom_uretim as u

    istek, klasor = job["yeniden"], calisma(job)
    os.makedirs(klasor, exist_ok=True)
    k, yuzler, satirlar, yer, hizalar = _ac(str(istek["asil"]), klasor)
    if istek.get("sahne"):
        depo = os.path.dirname(k.goruntu)
        k, yuzler = _sahneyi_degistir(k, depo, int(istek["sahne"]) - 1, metin, str(job["id"]), calistir, notlar), None
        satirlar = [(no, _kopya(yol, os.path.join(klasor, "asil")), sn) for no, yol, sn in satirlar]
    k = _secimle(k, yuzler, job, calistir, muzik_dosya)
    if istek.get("kapak"):
        out = os.path.join(klasor, "kapak.mp4")
        u.kapakla(k, metin["kapak"], k.metinler, yer, out, notlar)
        if not os.path.isfile(out + ".kapak.jpg"):
            raise RuntimeError("kapak çizilemedi")
        return out, None, None
    if istek.get("muzik"):              # istenen müzik çalınamıyorsa eskisinin aynısı yeniden yüklenmesin
        try:
            oa.kendi_muzigi(muzik_dosya)
        except Exception as exc:
            raise RuntimeError(f"yüklediğin müzik açılamadı ({str(exc)[:80]})") from exc
    if istek.get("ses") or istek.get("ton"):
        klon = bool(job.get("anlatici_kayit"))
        if klon and not kendi_ses:
            raise RuntimeError("klonlanan sesin kaydı alınamadı")
        tohum = k.tohum + 1 + zlib.crc32(str(job["id"]).encode()) % 9999            # aynı sesle baştan okutulan söz birebir aynı çıkmasın
        satirlar, ses_notlari = oa.seslendirme_hazirla(k.metinler, k.ruh, str(job.get("tts", "oto")), klasor, calistir, tohum, (), k.cins, kendi_ses)
        if klon and satirlar and not any("anlatıcı klonladığın ses," in n for n in ses_notlari):     # hazır anlatıcı okudu, istenen o değildi
            raise RuntimeError(next((n.split(", hikâyeyi")[0] for n in ses_notlari if n.startswith("klonladığın ses kullanılamadı")), "klonladığın ses kullanılamadı"))
        notlar += ses_notlari
        if not satirlar:
            raise RuntimeError("yeni ses okunamadı")
        sozler, _ = otonom_basta.ayir(satirlar, len(k.baslar))
        yer = oa.yerlesim_uydur([k.baslar[no] for no, _, _ in sozler], [sn for _, _, sn in sozler], k.parca * oa.PARCA_SN, k.uzatma)
        if yer.kuyruk > EN_COK_BEKLEME:
            raise RuntimeError(f"yeni ses görüntüye sığmadı ({yer.kuyruk:.1f} sn taştı), başka bir ses seç")
        hizalar = u.kelime_hizalari(satirlar, k.metinler, klasor, calistir, notlar) if hizalar is not None else None
    out = k.cikti(f"otonom_{os.path.basename(str(job['id']))}")
    if not u.kurgula(k, satirlar, k.metinler, yer, (lambda: hizalar) if hizalar is not None else None, out, calistir, notlar):
        raise RuntimeError("son kodlama başarısız")
    u.kapakla(k, metin["kapak"], k.metinler, yer, out, notlar)
    return out, k, {"satirlar": satirlar, "yer": yer, "hizalar": hizalar}


def calisma(job: dict) -> str:
    """Bu işin geçici dosyaları; iş bitince silinir, saklanan görüntüye dokunulmaz."""
    return os.path.join(CIKTI, f"ara_{os.path.basename(str(job['id']))}")
