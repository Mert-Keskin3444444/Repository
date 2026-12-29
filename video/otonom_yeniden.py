"""Bitmiş videoyu yeniden çizmeden düzeltir: anlatan ses, müziğin düzeyi, altyazı stili ya da kapak yazısı değişir, görüntü aynı kalır.

Yayınlanan videonun yazısız görüntüsü ve okuması SAKLI klasöründe durur: en çok 10 video, 7 gün. Mert botta seçip sıraya koyunca
(video/telegram/cizmeden.js) kuyruğa asıl işin kopyası girer: "hazir_video": "kurgu:<asıl iş>" ve "yeniden": {"asil", "ses", "ton",
"muzik", "paylas"}. Yenisi YouTube'a hep gizli yüklenir, herkese açmak Mert'in dokunuşuna kalır. Yalnız kapak değiştiyse ("kapak": YouTube'daki video)
yeni video yüklenmez, o videonun kapağı yenilenir. "diller" yazılıysa yeni video değil, o dillerdeki sürüm yapılır (otonom_dil.sonradan_yap).
Saklama asıl üretimi hiçbir durumda düşürmez.
"""
from __future__ import annotations

import json
import os
import shutil
import time
import zlib

CIKTI = os.environ.get("MERT_OUT_DIR", "/workspace/outputs")
SAKLI = os.path.join(CIKTI, "kurgu")
EN_COK_VIDEO, EN_COK_GUN = 10, 7
EN_COK_BAYT = 15 * 10**9        # saklananların toplamı
EN_AZ_BOS = 20 * 10**9          # diskte bundan az yer kaldıysa saklanmaz
EN_COK_BEKLEME = 1.5            # sözler görüntüden bundan uzunsa son kare göze batacak kadar donar (sn)
ISARET = "kurgu:"
_YERLER = {"klasor", "goruntu", "birlesik", "parcalar", "yuzler", "muzik_dosya"}      # Kurgu'nun ayrı saklanan alanları; ötekiler, sonradan eklenen de, olduğu gibi yazılır


def _boyut(klasor: str) -> int:
    return sum(g.stat().st_size for g in os.scandir(klasor) if g.is_file())


def temizle() -> list[dict]:
    """Eskiyen, sayıyı ya da yeri aşan ve yarım kalan kayıtları siler; kalanları yeniden eskiye döner; bot şimdiki sesi ve tonu buradan yazar."""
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
                kalan.append({"id": os.path.basename(yol), "ts": round(ts * 1000), "cins": x.get("cins"), "ruh": x.get("ruh")})
                continue
        except (OSError, ValueError, KeyError, TypeError):
            pass
        shutil.rmtree(yol, ignore_errors=True)
    return kalan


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
    adlar = {yol: ad for yol, ad in adlar.items() if os.path.isfile(yol)}
    if sum(map(os.path.getsize, adlar)) > EN_COK_BAYT / 3 or shutil.disk_usage(CIKTI).free < EN_AZ_BOS:
        print("[yeniden] diskte yer az, görüntü saklanmadı", flush=True)
        return
    kayit = {"ts": time.time(), **{a: x for a, x in k._asdict().items() if a not in _YERLER}, "parcalar": [adlar[p] for p in k.parcalar], "yuzler": k.yuzler() if k.yuzler else None,
             "satirlar": [(no, adlar[yol], sn) for no, yol, sn in okuma["satirlar"]], "yer": okuma["yer"], "hizalar": okuma["hizalar"]}
    yazi = json.dumps(kayit, ensure_ascii=False)
    shutil.rmtree(hedef, ignore_errors=True)
    os.makedirs(hedef)
    for yol, ad in adlar.items():
        os.replace(yol, os.path.join(hedef, ad))
    with open(os.path.join(hedef, "kurgu.json"), "w", encoding="utf-8") as f:       # en son: yarım kalan kaydı temizle() siler
        f.write(yazi)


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
                      yuzler=lambda: u.kapak_yuzleri(k.birlesik, k.klasor, calistir) if yuzler is None else yuzler)


def ac(job: dict, calistir, muzik_dosya: str = ""):
    """Saklanan videonun Kurgu'su, işin seçimleriyle; öteki dildeki sürüm bundan yapılır (otonom_dil.sonradan_yap)."""
    k, yuzler, *_ = _ac(str(job["yeniden"]["asil"]), calisma(job))
    return _secimle(k, yuzler, job, calistir, muzik_dosya)


def kur(job: dict, metin: dict, kendi_ses, calistir, notlar: list[str], muzik_dosya: str = "") -> str:
    """Düzeltilmiş videonun dosyası; yalnız kapak isteniyorsa kapağın yanında duracağı ad. Olmazsa RuntimeError."""
    import otonom_audio as oa
    import otonom_uretim as u

    istek, klasor = job["yeniden"], calisma(job)
    os.makedirs(klasor, exist_ok=True)
    k, yuzler, satirlar, yer, hizalar = _ac(str(istek["asil"]), klasor)
    k = _secimle(k, yuzler, job, calistir, muzik_dosya)
    if istek.get("kapak"):
        out = os.path.join(klasor, "kapak.mp4")
        u.kapakla(k, metin["kapak"], k.metinler, yer, out, notlar)
        if not os.path.isfile(out + ".kapak.jpg"):
            raise RuntimeError("kapak çizilemedi")
        return out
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
        yer = oa.yerlesim_uydur([k.baslar[no] for no, _, _ in satirlar], [sn for _, _, sn in satirlar], k.parca * oa.PARCA_SN, k.uzatma)
        if yer.kuyruk > EN_COK_BEKLEME:
            raise RuntimeError(f"yeni ses görüntüye sığmadı ({yer.kuyruk:.1f} sn taştı), başka bir ses seç")
        hizalar = u.kelime_hizalari(satirlar, k.metinler, klasor, calistir, notlar) if hizalar is not None else None
    out = k.cikti(f"otonom_{os.path.basename(str(job['id']))}")
    if not u.kurgula(k, satirlar, k.metinler, yer, (lambda: hizalar) if hizalar is not None else None, out, calistir, notlar):
        raise RuntimeError("son kodlama başarısız")
    u.kapakla(k, metin["kapak"], k.metinler, yer, out, notlar)
    return out


def calisma(job: dict) -> str:
    """Bu işin geçici dosyaları; iş bitince silinir, saklanan görüntüye dokunulmaz."""
    return os.path.join(CIKTI, f"ara_{os.path.basename(str(job['id']))}")
