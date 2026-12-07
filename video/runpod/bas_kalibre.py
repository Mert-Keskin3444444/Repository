"""Baş-kesik (head-crop) eşik kalibrasyonu: qc_kapisi.check_head_crop eşiklerini gerçek A/B videolarıyla ayarlar.

İki aşama, pod süresini kısaltmak için ayrı:
  1) cikar  (pod'da, CPU yeter): her videodan kare örnekler, MediaPipe poz çıkarır, JSON önbelleğe yazar.
       python bas_kalibre.py cikar /workspace/video/out_prompt --cikti /workspace/bas_pozlar.json
  2) tara   (her yerde, mediapipe gerekmez): önbellekteki pozlarla eşik ızgarasını tarar, etiketlere
            göre en iyi eşikleri önerir. Pod kapandıktan sonra JSON kopyalanıp yerelde çalıştırılabilir.
       python bas_kalibre.py tara /workspace/bas_pozlar.json

Etiket: A/B v3'te başı kadraj dışı görülen videolar (varsayılan: ab02_A, ab11_B, ab12_A, ab12_B,
ab16_A) pozitif, önbellekteki diğer tüm videolar negatif sayılır. --kesik ile değiştirilebilir.
"""
import argparse
import itertools
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import qc_kapisi as q

VARSAYILAN_KESIK = ("ab02_A", "ab11_B", "ab12_A", "ab12_B", "ab16_A")

# Taranan eşikler. Varsayılan değerler (qc_kapisi.DEFAULT_THRESHOLDS) ızgaranın içinde olmalı.
IZGARA = {
    "poz_gorunurluk":   (0.3, 0.4, 0.5, 0.6, 0.7),
    "bas_ust_tolerans": (0.0, 0.01, 0.02, 0.03, 0.05, 0.08),
    "bas_kesik_oran":   (0.15, 0.25, 0.34, 0.5, 0.67),
}
ANAHTARLAR = tuple(IZGARA)


def video_adi(yol):
    return os.path.splitext(os.path.basename(yol))[0]


def pozlari_cikar(videolar, kare_sayisi, poz=None):
    """{video_adi: {"kareler": [...]} | {"hata": sebep}}. poz verilmezse MediaPipe yüklenir."""
    if poz is None:
        poz = q.poz_skorlayici()
    thr = dict(q.DEFAULT_THRESHOLDS, poz_frames=kare_sayisi)
    sonuc = {}
    for yol in videolar:
        kareler, sebep = q._poz_kareleri(yol, thr, poz)
        sonuc[video_adi(yol)] = {"kareler": kareler} if kareler is not None else {"hata": sebep}
        print(f"  {video_adi(yol)}: " + (f"{len(kareler)} kare" if kareler is not None else sebep))
    return sonuc


def tahmin(kareler, thr):
    """True: head_cropped, False: geçti, None: karar yok (insan görülmedi / poz yok)."""
    r = q.check_head_crop("", thr, poz_sonucu=(kareler, None))
    return None if r.get("skipped") else not r["pass"]


def degerlendir(onbellek, kesikler, thr):
    """Bir eşik setinin karışıklık sayıları ve hatalı videolar."""
    s = {"tp": 0, "fp": 0, "fn": 0, "tn": 0, "kararsiz": 0, "yanlis": []}
    for ad, kayit in sorted(onbellek.items()):
        t = tahmin(kayit["kareler"], thr) if "kareler" in kayit else None
        gercek = ad in kesikler
        if t is None:
            s["kararsiz"] += 1
            if gercek:  # kesik videoda insan bulunamaması kaçırma sayılır
                s["fn"] += 1
                s["yanlis"].append(f"{ad} (karar yok)")
            continue
        anahtar = ("tp" if t else "fn") if gercek else ("fp" if t else "tn")
        s[anahtar] += 1
        if anahtar in ("fp", "fn"):
            s["yanlis"].append(f"{ad} ({anahtar.upper()})")
    pay = 2 * s["tp"] + s["fp"] + s["fn"]
    s["f1"] = round(2 * s["tp"] / pay, 3) if pay else 0.0
    return s


def _varsayilana_uzaklik(thr):
    return sum(abs(thr[k] - q.DEFAULT_THRESHOLDS[k]) / (max(IZGARA[k]) - min(IZGARA[k]))
               for k in ANAHTARLAR)


def tara(onbellek, kesikler, izgara=None):
    """Tüm ızgarayı dener. Sıra: F1 büyük, FP az (yanlış re-roll pahalı), varsayılana yakın."""
    izgara = izgara or IZGARA
    sonuclar = []
    for degerler in itertools.product(*(izgara[k] for k in ANAHTARLAR)):
        thr = dict(q.DEFAULT_THRESHOLDS, **dict(zip(ANAHTARLAR, degerler)))
        s = degerlendir(onbellek, kesikler, thr)
        s["esikler"] = {k: thr[k] for k in ANAHTARLAR}
        sonuclar.append(s)
    sonuclar.sort(key=lambda s: (-s["f1"], s["fp"], _varsayilana_uzaklik(s["esikler"])))
    return sonuclar


def _satir(s):
    e = s["esikler"]
    return (f"gor={e['poz_gorunurluk']:<4} tol={e['bas_ust_tolerans']:<5} oran={e['bas_kesik_oran']:<5}"
            f" F1={s['f1']:<5} TP={s['tp']} FP={s['fp']} FN={s['fn']} TN={s['tn']}"
            f" kararsız={s['kararsiz']}" + (f"  hatalı: {', '.join(s['yanlis'])}" if s["yanlis"] else ""))


def rapor(onbellek, kesikler, ilk=10):
    eksik = sorted(set(kesikler) - set(onbellek))
    if eksik:
        print(f"[!] Etiketli ama önbellekte olmayan videolar: {', '.join(eksik)}")
    varsayilan = degerlendir(onbellek, kesikler, dict(q.DEFAULT_THRESHOLDS))
    varsayilan["esikler"] = {k: q.DEFAULT_THRESHOLDS[k] for k in ANAHTARLAR}
    sonuclar = tara(onbellek, kesikler)
    print(f"{len(onbellek)} video, {len(set(kesikler) & set(onbellek))} etiketli kesik.")
    print("Şu anki eşikler:\n  " + _satir(varsayilan))
    print(f"En iyi {ilk}:")
    for s in sonuclar[:ilk]:
        print("  " + _satir(s))
    return {"varsayilan": varsayilan, "en_iyi": sonuclar[0], "ilk": sonuclar[:ilk]}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    alt = p.add_subparsers(dest="komut", required=True)
    c = alt.add_parser("cikar", help="videolardan poz çıkar, JSON'a yaz (mediapipe gerekir)")
    c.add_argument("dizin")
    c.add_argument("--cikti", default="bas_pozlar.json")
    c.add_argument("--kare", type=int, default=12, help="video başına örneklenen kare (QC 6 kullanır)")
    t = alt.add_parser("tara", help="önbellekteki pozlarla eşik ızgarasını tara")
    t.add_argument("onbellek")
    t.add_argument("--kesik", default=",".join(VARSAYILAN_KESIK),
                   help="başı kesik video adları, virgülle (uzantısız)")
    t.add_argument("--ilk", type=int, default=10)
    t.add_argument("--json", help="sonucu bu dosyaya da yaz")
    a = p.parse_args(argv)

    if a.komut == "cikar":
        videolar = sorted(os.path.join(a.dizin, f) for f in os.listdir(a.dizin) if f.endswith(".mp4"))
        if not videolar:
            p.error(f"{a.dizin} içinde .mp4 yok")
        onbellek = pozlari_cikar(videolar, a.kare)
        with open(a.cikti, "w", encoding="utf-8") as f:
            json.dump(onbellek, f)
        print(f"[OK] {len(onbellek)} video -> {a.cikti}")
        return 0

    with open(a.onbellek, encoding="utf-8") as f:
        onbellek = json.load(f)
    kesikler = {k.strip() for k in a.kesik.split(",") if k.strip()}
    sonuc = rapor(onbellek, kesikler, a.ilk)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(sonuc, f, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
