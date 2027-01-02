"""Mert Engine — biten videonun kesin kusurları (pod tarafı). Yalnız üretimin kendi ölçtüğü ya da düşürdüğü adım kusurdur: denetçinin geçiremediği
kare, portresine dönmeyen yüz, kusurlu kalan klip, düşen gerçek fotoğraf modeli, müzik, altyazı, okuma. Görsel modelin sonradan gördükleri (inceleme.js) sayılmaz.

Mert Kalite Kapısı'nı açtıysa (kalite_kapisi.js) böyle bir video kendiliğinden herkese açılmaz: gizli yüklenir, kusuru ve kareleriyle ona gelir.
Kapı kapalıyken üretim ve yayın aynen sürer. Hiçbir hata dışarı çıkmaz: okunamayan not kusur sayılmaz, video yolunda gider.
"""
from __future__ import annotations

import json
import os
import re

import otonom_basta
import otonom_inceleme

EK = ".kusur.json"          # videonun yanında durur: yalnız yüklemesi yinelenen videonun üretim notu elde yoktur
AN = .5                     # Mert'in açacağı an, sahnenin ortası (otonom_inceleme.ANLAR)

# Notları yazan yerler: otonom_klip_denetimi.ADLAR, otonom_uretim, otonom_audio, otonom_konusma, otonom_film (test sözlerini oralardan okur)
KLIP = {"atlama": "başka görüntüye atlıyor", "karanlik": "ekran kararıyor", "renk": "renkler patlıyor", "kadraj": "başı kadrajdan çık", "donen": "kameraya dön", "donuk": "hiç kıpırdamıyor", "esya": "başka bir şeye dönüş", "bakis": "bırakıp kameraya bak", "alet": "çekim aleti giriyor", "yiten": "gereken şey kadrajdan çık"}
VIDEO = (
    ("yuz", re.compile(r"yüzler portre\w+ \w+ \(")),
    ("ana", re.compile(r"ortak ana görsel çizilemedi")),
    # İnsanı gerçek gösteren adım: karede de klipte de düşerse ten çizgi film gibi kalır. "kart doldu, bir kez daha denenecek" kusur değildir
    ("gercek", re.compile(r"gerçek fotoğraf modeli (?:kurulamadı|açılamadı|durdu|olmadan yeniden)|model yarıda düştü|insanlar ayrıca çizilemedi"
                          r"|doku(?:su)? tazele(?:nemedi|me çalışmadı)|doku adımları bırakıldı")),
    ("muzik", re.compile(r"müzik konamadı")),
    ("altyazi", re.compile(r"altyazı yazılamadı")),
    ("okuma", re.compile(r"^satır \d+: ")),
    ("baska_ses", re.compile(r"anlatıcı okudu")),
    ("dudak", re.compile(r"dudağı söze")),
    ("bolum", re.compile(r"^bölüm atlandı")),
)


def kapi_acik() -> bool:
    """Kapının son okunan hâli; otonom_daemon.fetch_queue bottan alıp ortama yazar."""
    return os.environ.get("MERT_KALITE_KAPISI") == "1"


def kusurlar(notlar: list[str], sahne: int, parca: int) -> list[dict]:
    """[{"kod", "sahne": [1'den sayılan numaralar]}]; sahnesi belli olmayanın listesi boştur. sahne ve parca: videonun sahne ve 5 saniyelik parça
    sayısı. Ara planlar ikisinin de sonuna eklenir, notta girdikleri sahne yazar."""
    ara = [int(x) for n in notlar if n.startswith("ara plan: ") for x in re.findall(r"(\d+)\. sahne", n)]
    bulunan: dict[str, set[int]] = {}

    def ekle(kod: str, no: int = 0, son: int = 0) -> None:
        """no: üretimdeki sıra, son: ara planlardan önceki sayı."""
        yeri = (no - 1) * sahne // son + 1 if 0 < no <= son else ara[no - son - 1] if 0 < no - son <= len(ara) else 0
        bulunan.setdefault(kod, set()).update({yeri} - {0})

    for n in notlar:
        if "denetçinin geçiremediği: " in n:            # ana görsel yalnız örnektir, videoda görünmez
            for no, ad in re.findall(r"(\d+)\. sahne (\w+)", n):
                ekle(f"kare_{ad}", int(no), sahne)
            continue
        if m := re.search(r"yüz portresine döndürüldü: (\d+) baş \(tutmayan (\d+) ", n):
            if int(m[2]) > int(m[1]):                   # tek tük tutmayan baş her videoda olur; çoğu tutmadıysa yüz portredeki değildir
                ekle("yuz")
            continue
        kalan = re.search(r"kusurlu kaldı \((.+?)\), |kalan kusur: (.+)|(kahraman kameraya döndü)", n)      # yeniden çizimde giden kusur sayılmaz
        if kalan:
            nolar = [int(x) for x in re.findall(r"\d+", (re.search(r"parça ([\d, ]+)", n) or [""])[0])]
            for kod in (k for k, soz in KLIP.items() if soz in (kalan[1] or kalan[2] or kalan[3])):
                for no in nolar or [0]:
                    ekle(kod, no, parca)
            continue
        for kod, desen in VIDEO:
            if desen.search(n):
                ekle(kod)
    return [{"kod": k, "sahne": sorted(v)} for k, v in bulunan.items()]


def oku(video: str) -> list[dict]:
    try:
        with open(video + EK, encoding="utf-8") as f:
            return list(json.load(f))
    except (OSError, ValueError, TypeError):
        return []


def bul(job: dict, metin: dict, video: str, notlar: list[str]) -> list[dict]:
    """Videonun kusurları; bulunursa yanına yazılır. Sahnesi belli olana "an" da eklenir: o sahnenin ortası, saniye."""
    try:
        if not notlar:
            return oku(video)
        sahne = len(str(metin.get("prompt") or "").split("|||"))
        liste = kusurlar([str(n) for n in notlar], sahne, max(1, min(6, -(-int(job.get("sure") or 15) // 5))))
        if any(k["sahne"] for k in liste):
            try:
                bas = otonom_basta.suresi(video)        # hikâye, başa konan parçadan sonra başlar
                sure = otonom_inceleme.sure_olc(video) - bas
                liste = [{**k, "an": round(bas + (k["sahne"][0] - 1 + AN) * sure / sahne)} if k["sahne"] else k for k in liste]
            except Exception as exc:
                print(f"[kalite] süre ölçülemedi: {type(exc).__name__}: {exc}", flush=True)
        if liste:
            print(f"[kalite] #{job.get('id')} kesin kusurlar: {json.dumps(liste, ensure_ascii=False)}", flush=True)
            with open(video + EK, "w", encoding="utf-8") as f:
                json.dump(liste, f, ensure_ascii=False)
        return liste
    except Exception as exc:
        print(f"[kalite] kusurlara bakılamadı: {type(exc).__name__}: {exc}", flush=True)
        return []


def tutulur(video: str) -> bool:
    """Bu video Mert'in kararını mı bekliyor? Öteki hesaplara giden kopyaya da yazılır (paylasim_gonder.py)."""
    return kapi_acik() and bool(oku(video))
