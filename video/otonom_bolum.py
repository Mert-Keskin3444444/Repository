#!/usr/bin/env python3
"""Kisayol: tek cumle -> hazir 1080p60 Shorts bolumu.

    python video/otonom_bolum.py "bi kedi uzaya cıksın komik olsun"      # hepsi otomatik
    python video/otonom_bolum.py --konu "Tek cumlelik hikaye fikri" \\
        [--tema masal|komedi|korku|bilimkurgu] [--karakter "..."] --bolum-no 1 [--dry-run]

Ayrintilar: video/otonom/ (planlayici.py, hat.py, cli.py)
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from otonom.cli import main  # noqa: E402

if __name__ == '__main__':
    sys.exit(main())
