"""İngilizce sesli sürüm: Türkçesi yayınlanan video, aynı görüntüyle İngilizce anlatım, altyazı ve kapakla ikinci kez kurgulanır.

Mert'in dilini İngilizce seçtiği bağlı hesap varsa bot kuyruk yanıtına "dil": "en" koyar (video/telegram/dil.js). Sözler Türkçesi yayınlandıktan
sonra bottan çevrilmiş gelir, dosya paylaşım kopyası olarak yalnız o hesaplara gider (paylasim_gonder.py). Görüntü yeniden çizilmez. Türkçe
video, kuyruk ve yayın bundan etkilenmez: olmayan sürüm atlanır, nedeni bota ve günlüğe yazılır.
"""
from __future__ import annotations

import json
import os
import shutil
import time
import urllib.request

import paylasim_gonder

SINIR_SEC = 10 * 60         # üretimi bitmiş podu bot en erken 13 dakika sonra kapatır (kapanma.js), sürüm ondan önce bitsin
EN_AZ_KALAN = 5 * 60        # işin süre sınırına bundan az kaldıysa başlanmaz (sn)
EN_COK_BEKLEME = 1.5        # sözler görüntüden bundan uzunsa son kare göze batacak kadar donar (sn)
ALANLAR = ("baslik", "aciklama", "ilk_yorum", "kapak")


def istenir(dil: str, job: dict) -> bool:
    """Ekranda konuşan kişinin dudağı Türkçeye uyar, seçmeli bölümün sorusu Türkçe izleyiciye sorulur: ikisi de tek dilde kalır."""
    return dil == "en" and not any(job.get("konusanlar") or []) and not job.get("secim") and not job.get("bolumler")


def _bota(veri: dict, sure: int) -> dict:
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    istek = urllib.request.Request(f"{kok}/kuyruk_api/dil", data=json.dumps(veri, ensure_ascii=False).encode(), method="POST", headers={
        "x-mert-key": os.environ["RUNPOD_API_KEY"].strip(), "User-Agent": "MertEngineDil/1.0", "Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=sure) as r:
        return json.loads(r.read())


def cevir(kurgu, metin: dict) -> dict:
    """Bottan İngilizce metin: ALANLAR, etiketler ve Türkçeyle aynı sayıda satır. Olmazsa RuntimeError."""
    import otonom_audio as oa

    sahne_sn = kurgu.parca * oa.PARCA_SN / len(kurgu.baslar)
    merak = {"merak": True} if len(kurgu.metinler) > len(kurgu.baslar) else {}      # son satır sahnenin değil, başa konan parçanın kısa sözü (otonom_basta)
    yanit = _bota({**{a: metin[a] for a in (*ALANLAR, "etiketler")}, "satirlar": kurgu.metinler, "sahne_sn": sahne_sn, **merak}, 150)
    en = yanit.get("metin") or {}
    satirlar = oa.satirlari_ayir(" ||| ".join(map(str, en.get("satirlar") or [])))
    if not all(en.get(a) for a in ALANLAR) or [bool(s) for s in satirlar] != [bool(s) for s in kurgu.metinler]:
        raise RuntimeError(str(yanit.get("hata") or "çeviri eksik geldi"))
    return {**{a: str(en[a]) for a in ALANLAR}, "etiketler": [str(x) for x in en.get("etiketler") or []], "satirlar": satirlar}


def kur(kurgu, ad: str, en: dict, tts: str, kendi_ses, calistir, notlar: list[str]) -> str:
    """İngilizce sürümün dosyası. Olmazsa RuntimeError."""
    import otonom_audio as oa
    import otonom_basta
    import otonom_uretim as u

    klasor = os.path.join(kurgu.klasor, "en")               # Türkçe okumanın dosyaları ezilmesin
    os.makedirs(klasor, exist_ok=True)
    satirlar, ses_notlari = oa.seslendirme_hazirla(en["satirlar"], kurgu.ruh, tts, klasor, calistir, kurgu.tohum, (), kurgu.cins, kendi_ses, "en")
    notlar += ses_notlari
    if not satirlar:
        raise RuntimeError("İngilizce anlatım okunamadı")
    sozler, _ = otonom_basta.ayir(satirlar, len(kurgu.baslar))
    yer = oa.yerlesim_uydur([kurgu.baslar[no] for no, _, _ in sozler], [sn for _, _, sn in sozler], kurgu.parca * oa.PARCA_SN, kurgu.uzatma)
    if yer.kuyruk > EN_COK_BEKLEME:
        raise RuntimeError(f"İngilizce anlatım görüntüye sığmadı ({yer.kuyruk:.1f} sn taştı)")
    out = kurgu.cikti(ad)          # adı "otonom_" ile başlamaz: arşive yalnız Türkçesi gider
    hizalar = u.kelime_hizalari(satirlar, en["satirlar"], klasor, calistir, notlar, "en")
    if not u.kurgula(kurgu, satirlar, en["satirlar"], yer, lambda: hizalar, out, calistir, notlar, "en"):
        raise RuntimeError("son kodlama başarısız")
    u.kapakla(kurgu, en["kapak"], en["satirlar"], yer, out, notlar, "en")
    return out


def surum_yap(job: dict, metin: dict, kurgu, dikey: bool, youtube_id: str, kendi_ses, calistir, bitis: float) -> None:
    """Sürümü yapıp paylaşım sırasına koyar, sonucu bota bildirir. Hiçbir hata dışarı çıkmaz."""
    t0, notlar, sonuc = time.time(), [], {"baslik": metin["baslik"]}
    try:
        if bitis - t0 < EN_AZ_KALAN:
            raise RuntimeError("işin süre sınırına az kalmıştı")
        en = cevir(kurgu, metin)
        yol = kur(kurgu, f"en_{job['id']}", en, str(job.get("tts", "oto")), kendi_ses, calistir, notlar)
        paylasim_gonder.siraya_koy(job, {**en, "gercekci": metin.get("gercekci", True)}, yol, dikey, youtube_id, "en")
        paylasim_gonder.arkada_gonder()
        sonuc["sn"] = round(time.time() - t0)
    except Exception as exc:        # Türkçe video çoktan yayında: ikinci sürüm hiçbir şeyi düşürmez
        sonuc["neden"] = str(exc)[:200] if type(exc) is RuntimeError else f"{type(exc).__name__}: {exc}"[:200]
    print(f"[dil] {json.dumps(sonuc, ensure_ascii=False)} {' | '.join(notlar)}", flush=True)
    try:
        _bota({"sonuc": sonuc}, 20)
    except Exception as exc:
        print(f"[dil] sonuç bota yazılamadı: {type(exc).__name__}: {exc}", flush=True)


def sil(kurgu) -> None:
    if kurgu:
        shutil.rmtree(kurgu.klasor, ignore_errors=True)
