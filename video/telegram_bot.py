#!/usr/bin/env python3
"""Mert Engine — Telegram uzaktan kumanda botu kısayolu."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from video.telegram.cli import main

if __name__ == "__main__":
    sys.exit(main())
