#!/usr/bin/env python3
"""Eşleştirme eşiğini ÖLÇÜMLE belirler: eşleşen ve eşleşmeyen klip kümelerinin
kosinüs dağılımını çıkarır.

Neden: `ses_kutuphanesi.VARSAYILAN_ESIK` bir tahmindir ve öyle kalmamalı. Bu betik
kataloğun kendi etiketlerini gerçek referans alarak iki küme üretir:

  * EŞLEŞEN   : klibin kendi kategorisinin tarifi ile kendi gömmesi arasındaki kosinüs
  * EŞLEŞMEYEN: klibin BAŞKA kategorilerin tarifleri ile kosinüsü

Eşik, iki kümenin arasına, ikisine de uzak düşmelidir (H1'in normalizasyon eşiğinde
kullandığı ölçüt). Betik önerilen eşiği yazar; sayı elle `ses_kutuphanesi.py`
içindeki VARSAYILAN_ESIK satırına işlenir ve PR'da bu rapora atıf verilir.

Kullanım:
  python tools/ses_kutuphanesi/kalibre.py --dizin /workspace/sfx_kutuphane \
      --rapor /mnt/project-files/ses_kutuphanesi/ESIK_KALIBRASYON.md
"""

from __future__ import annotations

import argparse
import json
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.abspath(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "..", "video", "runpod")))


def yuzdelik(x, p):
    return float(np.percentile(np.asarray(x, dtype=np.float64), p)) if len(x) else float("nan")


def kalibre(dizin, ornek=400, tohum=0):
    from ses_kutuphanesi import clap_metin_gommeleyici
    from taksonomi import kategori_haritasi

    with open(os.path.join(dizin, "katalog.json"), encoding="utf-8") as f:
        katalog = json.load(f)
    if isinstance(katalog, dict):
        katalog = katalog.get("klipler", [])
    gomme = np.load(os.path.join(dizin, "gomme.npy")).astype(np.float32)
    gomme = gomme / np.maximum(np.linalg.norm(gomme, axis=1, keepdims=True), 1e-9)

    harita = kategori_haritasi()
    tarif = {k: " ".join(v[0][:2]) for k, v in harita.items()}
    gommele = clap_metin_gommeleyici()
    metin_gomme = {}
    for kat, t in tarif.items():
        m = np.asarray(gommele(t), dtype=np.float32)
        metin_gomme[kat] = m / max(float(np.linalg.norm(m)), 1e-9)

    rastgele = random.Random(tohum)
    kayitlar = [k for k in katalog if isinstance(k.get("gomme"), int)
                and k.get("kategori") in metin_gomme]
    rastgele.shuffle(kayitlar)
    kayitlar = kayitlar[:ornek]
    kategoriler = sorted(metin_gomme)

    eslesen, eslesmeyen = [], []
    for k in kayitlar:
        g = gomme[k["gomme"]]
        eslesen.append(float(g @ metin_gomme[k["kategori"]]))
        for baska in rastgele.sample([c for c in kategoriler if c != k["kategori"]],
                                     min(5, len(kategoriler) - 1)):
            eslesmeyen.append(float(g @ metin_gomme[baska]))

    oneri = (yuzdelik(eslesen, 5) + yuzdelik(eslesmeyen, 95)) / 2.0
    return {"klip": len(kayitlar), "kategori": len(kategoriler),
            "eslesen": {"n": len(eslesen), "p5": yuzdelik(eslesen, 5),
                        "medyan": yuzdelik(eslesen, 50), "p95": yuzdelik(eslesen, 95),
                        "min": float(min(eslesen)) if eslesen else float("nan")},
            "eslesmeyen": {"n": len(eslesmeyen), "p5": yuzdelik(eslesmeyen, 5),
                           "medyan": yuzdelik(eslesmeyen, 50), "p95": yuzdelik(eslesmeyen, 95),
                           "max": float(max(eslesmeyen)) if eslesmeyen else float("nan")},
            "onerilen_esik": round(oneri, 4),
            "ayrisma": round(yuzdelik(eslesen, 5) - yuzdelik(eslesmeyen, 95), 4)}


def rapor_yaz(sonuc, yol):
    e, y = sonuc["eslesen"], sonuc["eslesmeyen"]
    metin = f"""# Eşleştirme eşiği kalibrasyonu

Örneklem: {sonuc['klip']} klip, {sonuc['kategori']} kategori.
Ölçüt: eşik iki kümenin ARASINA, ikisine de uzak düşmeli.

| Küme | n | p5 | medyan | p95 | uç |
|---|---|---|---|---|---|
| Eşleşen (kendi kategorisinin tarifi) | {e['n']} | {e['p5']:.3f} | {e['medyan']:.3f} | {e['p95']:.3f} | min {e['min']:.3f} |
| Eşleşmeyen (başka kategorilerin tarifi) | {y['n']} | {y['p5']:.3f} | {y['medyan']:.3f} | {y['p95']:.3f} | maks {y['max']:.3f} |

Ayrışma (eşleşen p5 − eşleşmeyen p95): **{sonuc['ayrisma']:.3f}**
Önerilen eşik: **{sonuc['onerilen_esik']:.3f}**

Ayrışma 0'ın altındaysa iki küme çakışıyor demektir: eşik tek başına yetmez,
kategori süzgeci (parser'ın kanonik adı) zorunlu tutulmalı.
"""
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        f.write(metin)
    print(metin)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--dizin", required=True)
    a.add_argument("--ornek", type=int, default=400)
    a.add_argument("--rapor", default="")
    n = a.parse_args(argv)
    sonuc = kalibre(n.dizin, n.ornek)
    print(json.dumps(sonuc, indent=1))
    if n.rapor:
        rapor_yaz(sonuc, n.rapor)


if __name__ == "__main__":
    main()
