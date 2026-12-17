#!/usr/bin/env python3
"""Kisayol: gunluk otomatik yayin hatti. Ayrintilar: video/yayin/ ve video/yayin/KURULUM.md

    python video/yayinla.py kanallar
    python video/yayinla.py tara --kanal son_fener
    python video/yayinla.py calistir --dry-run
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from video.yayin.cli import main  # noqa: E402

if __name__ == '__main__':
    sys.exit(main())
