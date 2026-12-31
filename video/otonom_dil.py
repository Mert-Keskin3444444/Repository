"""Öteki dillerde sesli sürüm: Türkçesi yayınlanan video, aynı görüntüyle İngilizce, İspanyolca ya da Almanca anlatım, altyazı ve kapakla
yeniden kurgulanır.

Mert'in dilini seçtiği bağlı hesap varsa bot kuyruk yanıtına "diller": ["en", "es"] koyar (video/telegram/dil.js). Sözler Türkçesi
yayınlandıktan sonra bottan çevrilmiş gelir, dosya paylaşım kopyası olarak yalnız o dilin hesaplarına gider (paylasim_gonder.py). Görüntü
yeniden çizilmez. Diller sırayla yapılır, süreye sığmayan atlanır; görüntüsü saklı videonunki sonradan da yapılır (dil.js surumKomutu).
Türkçe video, kuyruk ve yayın bundan etkilenmez: olmayan sürümün nedeni bota ve günlüğe yazılır.
"""
from __future__ import annotations

import json
import os
import shutil
import time
import urllib.request

import otonom_yeniden
import paylasim_gonder

DILLER = {"en": "İngilizce", "es": "İspanyolca", "de": "Almanca"}
SINIR_SEC = 10 * 60         # tek sürümün süresi; sürüm yapılırken bot podu kapatmaz (dil.js surumSuruyor)
EK_DIL_SEC = 5 * 60         # her ek dil için eklenen süre; bir sürüm yaklaşık 4 dakika sürüyor
EN_AZ_KALAN = 5 * 60        # işin süre sınırına bundan az kaldıysa başlanmaz (sn)
EN_COK_BEKLEME = 1.5        # sözler görüntüden bundan uzunsa son kare göze batacak kadar donar (sn)
ALANLAR = ("baslik", "aciklama", "ilk_yorum", "kapak")


def istenen(diller, job: dict) -> list[str]:
    """Yapılacak sürümler. Ekranda konuşan kişinin dudağı Türkçeye uyar, seçmeli bölümün sorusu Türkçe izleyiciye sorulur: ikisi de tek
    dilde kalır."""
    if any(job.get("konusanlar") or []) or job.get("secim") or job.get("bolumler"):
        return []
    return [d for d in DILLER if d in diller]


def sinir(kac_dil: int) -> int:
    return SINIR_SEC + EK_DIL_SEC * (kac_dil - 1)


def _bota(veri: dict, sure: int) -> dict:
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    istek = urllib.request.Request(f"{kok}/kuyruk_api/dil", data=json.dumps(veri, ensure_ascii=False).encode(), method="POST", headers={
        "x-mert-key": os.environ["RUNPOD_API_KEY"].strip(), "User-Agent": "MertEngineDil/1.0", "Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=sure) as r:
        return json.loads(r.read())


def cevir(kurgu, metin: dict, dil: str) -> dict:
    """Bottan çevrilmiş metin: ALANLAR, etiketler ve Türkçeyle aynı sayıda satır. Olmazsa RuntimeError."""
    import otonom_audio as oa

    sahne_sn = kurgu.parca * oa.PARCA_SN / len(kurgu.baslar)
    merak = {"merak": True} if len(kurgu.metinler) > len(kurgu.baslar) else {}      # son satır sahnenin değil, başa konan parçanın kısa sözü (otonom_basta)
    yanit = _bota({"dil": dil, **{a: metin[a] for a in (*ALANLAR, "etiketler")}, "satirlar": kurgu.metinler, "sahne_sn": sahne_sn, **merak}, 150)
    yeni = yanit.get("metin") or {}
    satirlar = oa.satirlari_ayir(" ||| ".join(map(str, yeni.get("satirlar") or [])), turkce=False)
    if not all(yeni.get(a) for a in ALANLAR) or [bool(s) for s in satirlar] != [bool(s) for s in kurgu.metinler]:
        raise RuntimeError(str(yanit.get("hata") or "çeviri eksik geldi"))
    return {**{a: str(yeni[a]) for a in ALANLAR}, "etiketler": [str(x) for x in yeni.get("etiketler") or []], "satirlar": satirlar}


def kur(kurgu, ad: str, metin: dict, tts: str, kendi_ses, calistir, notlar: list[str], dil: str) -> str:
    """O dildeki sürümün dosyası. Olmazsa RuntimeError."""
    import otonom_audio as oa
    import otonom_basta
    import otonom_uretim as u

    klasor = os.path.join(kurgu.klasor, dil)                # Türkçe okumanın dosyaları ezilmesin
    os.makedirs(klasor, exist_ok=True)
    satirlar, ses_notlari = oa.seslendirme_hazirla(metin["satirlar"], kurgu.ruh, tts, klasor, calistir, kurgu.tohum, (), kurgu.cins, kendi_ses, dil)
    notlar += ses_notlari
    if not satirlar:
        raise RuntimeError(f"{DILLER[dil]} anlatım okunamadı")
    sozler, _ = otonom_basta.ayir(satirlar, len(kurgu.baslar))
    yer = oa.yerlesim_uydur([kurgu.baslar[no] for no, _, _ in sozler], [sn for _, _, sn in sozler], kurgu.parca * oa.PARCA_SN, kurgu.uzatma)
    if yer.kuyruk > EN_COK_BEKLEME:
        raise RuntimeError(f"{DILLER[dil]} anlatım görüntüye sığmadı ({yer.kuyruk:.1f} sn taştı)")
    out = kurgu.cikti(ad)          # adı "otonom_" ile başlamaz: arşive yalnız Türkçesi gider
    hizalar = u.kelime_hizalari(satirlar, metin["satirlar"], klasor, calistir, notlar, dil)
    if not u.kurgula(kurgu, satirlar, metin["satirlar"], yer, lambda: hizalar, out, calistir, notlar, dil):
        raise RuntimeError("son kodlama başarısız")
    u.kapakla(kurgu, metin["kapak"], metin["satirlar"], yer, out, notlar, dil)
    return out


def surumleri_yap(diller: list[str], job: dict, metin: dict, kurgu, dikey: bool, youtube_id: str, kendi_ses, calistir, bitis: float) -> None:
    """Sürümleri sırayla yapıp paylaşım sırasına koyar, her birinin sonucunu bota bildirir. Hiçbir hata dışarı çıkmaz."""
    kim = str((job.get("yeniden") or {}).get("kim") or job.get("asil_id") or job["id"])      # "Yeniden Dene" bu videonun ekranını açar
    for dil in diller:
        t0, notlar, sonuc = time.time(), [], {"dil": dil, "baslik": metin["baslik"], "is": kim}
        try:
            if bitis - t0 < EN_AZ_KALAN:
                raise RuntimeError("işin süre sınırına az kalmıştı")
            yeni = cevir(kurgu, metin, dil)
            yol = kur(kurgu, f"{dil}_{job['id']}", yeni, str(job.get("tts", "oto")), kendi_ses, calistir, notlar, dil)
            paylasim_gonder.siraya_koy(job, {**yeni, "gercekci": metin.get("gercekci", True)}, yol, dikey, youtube_id, dil, len(diller))
            paylasim_gonder.arkada_gonder()
            sonuc["sn"] = round(time.time() - t0)
        except Exception as exc:        # Türkçe video çoktan yayında: öteki sürüm hiçbir şeyi düşürmez
            sonuc["neden"] = str(exc)[:200] if type(exc) is RuntimeError else f"{type(exc).__name__}: {exc}"[:200]
        _bildir(sonuc, notlar)


def _bildir(sonuc: dict, notlar: list[str]) -> None:
    print(f"[dil] {json.dumps(sonuc, ensure_ascii=False)} {' | '.join(notlar)}", flush=True)
    try:
        _bota({"sonuc": sonuc}, 20)
    except Exception as exc:
        print(f"[dil] sonuç bota yazılamadı: {type(exc).__name__}: {exc}", flush=True)


def sonradan_yap(diller: list[str], job: dict, metin: dict, dikey: bool, kendi_ses, calistir, bitis: float, muzik_dosya: str = "") -> None:
    """Biten videonun saklanan görüntüsünden o dillerdeki sürümler. YouTube'a yeni video yüklenmez. Hiçbir hata dışarı çıkmaz."""
    asil = str(job["yeniden"]["asil"])
    try:
        kurgu = otonom_yeniden.ac(job, calistir, muzik_dosya)
    except Exception as exc:
        for dil in diller:
            _bildir({"dil": dil, "baslik": metin["baslik"], "is": str(job["yeniden"].get("kim") or asil), "neden": f"{exc}"[:200]}, [])
        return
    surumleri_yap(diller, {**job, "asil_id": asil}, metin, kurgu, dikey, str(job["yeniden"].get("eski") or ""), kendi_ses, calistir, bitis)


def sil(kurgu) -> None:
    if kurgu:
        shutil.rmtree(kurgu.klasor, ignore_errors=True)
