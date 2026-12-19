"""Evrim motoru komut satırı arayüzü."""

from __future__ import annotations

import argparse
import os
import sys

from .analiz import analiz_et
from .hafiza import ders_cikar, hafizaya_yaz
from .rapor import rapor_kaydet, rapor_metni


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Mert Engine — Video sonrası otomatik hata analizi ve evrim hafızası"
    )
    ap.add_argument("--klasor", required=True, help="Bölüm klasörü (qc.jsonl, prompts.json, captions.json)")
    ap.add_argument("--video", default="", help="Opsiyonel final .mp4 yolu")
    ap.add_argument("--hafiza", default="", help="JSONL hafıza dosyası (varsayılan: <klasor>/evrim_hafiza.jsonl)")
    ap.add_argument("--rapor-out", default="", help="Markdown rapor çıktısı (varsayılan: <klasor>/evrim_raporu.md)")
    ap.add_argument("--dry-run", action="store_true", help="Hafızaya yazmadan sadece ekrana rapor bas")
    a = ap.parse_args(argv)

    sonuc = analiz_et(a.klasor, video_yolu=a.video)
    hafiza_yolu = a.hafiza or os.path.join(os.path.abspath(a.klasor), "evrim_hafiza.jsonl")
    rapor_yolu = a.rapor_out or os.path.join(os.path.abspath(a.klasor), "evrim_raporu.md")

    dersler = None
    if not a.dry_run:
        hafizaya_yaz(sonuc, hafiza_yolu)
        dersler = ders_cikar(hafiza_yolu)
        metin = rapor_metni(sonuc, dersler)
        rapor_kaydet(metin, rapor_yolu)
    else:
        metin = rapor_metni(sonuc)

    print(metin)
    return 0


if __name__ == "__main__":
    sys.exit(main())
