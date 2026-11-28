#!/usr/bin/env python3
"""
GPU üretim maliyeti kaydedici.

Her video üretiminden sonra `kaydet()` çağırın; süreye göre maliyet hesaplanır
ve outputs/maliyet.csv'ye eklenir.

Ortam değişkeni:
  RUNPOD_SAAT_USD  — saatlik pod ücreti (örn. "1.89").
                     Tanımlanmazsa maliyet_usd sütunu boş bırakılır (ölçülmedi).

Kullanım (Python):
  import maliyet
  maliyet.kaydet(sure_sn=142.3, model="wan14b", cozunurluk="720p")

Kullanım (CLI):
  python maliyet.py --sure-sn 142.3 --model wan14b --cozunurluk 720p
  python maliyet.py --sure-sn 142.3 --model wan14b --cozunurluk 720p --out /tmp/out
"""

import csv
import os
import time
from pathlib import Path

ALAN_ADLARI = ["timestamp", "sure_sn", "maliyet_usd", "model", "cozunurluk"]


def kaydet(
    sure_sn: float,
    model: str,
    cozunurluk: str,
    out_dir: str | None = None,
) -> str:
    """Üretim maliyetini CSV'ye yazar; CSV dosya yolunu döndürür.

    Args:
        sure_sn: Toplam üretim süresi (saniye).
        model: Model anahtarı (örn. "wan14b").
        cozunurluk: Çıktı çözünürlüğü (örn. "720p", "480p").
        out_dir: CSV dosyasının yazılacağı klasör. None → "outputs" (CWD'ye göre).

    Returns:
        Yazılan CSV dosyasının tam yolu.
    """
    saat_usd_str = os.environ.get("RUNPOD_SAAT_USD", "")
    if saat_usd_str:
        try:
            saat_usd = float(saat_usd_str)
            maliyet_usd = f"{sure_sn * saat_usd / 3600:.6f}"
        except ValueError:
            maliyet_usd = ""
    else:
        maliyet_usd = ""

    hedef = Path(out_dir) if out_dir else Path("outputs")
    hedef.mkdir(parents=True, exist_ok=True)
    csv_yolu = hedef / "maliyet.csv"

    yeni = not csv_yolu.exists()
    with csv_yolu.open("a", newline="", encoding="utf-8") as f:
        yazar = csv.DictWriter(f, fieldnames=ALAN_ADLARI)
        if yeni:
            yazar.writeheader()
        yazar.writerow(
            {
                "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
                "sure_sn": f"{sure_sn:.2f}",
                "maliyet_usd": maliyet_usd,
                "model": model,
                "cozunurluk": cozunurluk,
            }
        )
    return str(csv_yolu)


def _cli():
    import argparse

    p = argparse.ArgumentParser(description="Üretim maliyetini CSV'ye kaydet")
    p.add_argument("--sure-sn", type=float, required=True, metavar="SN", help="Üretim süresi (saniye)")
    p.add_argument("--model", required=True, help="Model anahtarı (örn. wan14b)")
    p.add_argument("--cozunurluk", required=True, help="Çözünürlük (örn. 720p)")
    p.add_argument("--out", default=None, help="Çıktı klasörü (varsayılan: outputs/)")
    a = p.parse_args()
    yol = kaydet(sure_sn=a.sure_sn, model=a.model, cozunurluk=a.cozunurluk, out_dir=a.out)
    print(f"[✓] Maliyet kaydedildi: {yol}")


if __name__ == "__main__":
    _cli()
