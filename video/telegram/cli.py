"""Telegram uzaktan kumanda CLI giriş noktası."""

from __future__ import annotations

import argparse
import os
import sys

from .bot import VARSAYILAN_POD_ID, dongu_calistir, komut_isle


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Mert Engine Telegram Uzaktan Kumanda Botu")
    ap.add_argument("--token", default=os.environ.get("TELEGRAM_BOT_TOKEN", ""), help="BotFather token")
    ap.add_argument("--izinli-id", type=int, default=int(os.environ.get("TELEGRAM_USER_ID", "0")), help="Yetkili Telegram kullanıcı ID")
    ap.add_argument("--pod-id", default=os.environ.get("RUNPOD_POD_ID", VARSAYILAN_POD_ID), help="Varsayılan RunPod pod ID")
    ap.add_argument("--test-komut", default="", help="Bot başlatmadan tek bir komutu yerel test et")
    a = ap.parse_args(argv)

    if a.test_komut:
        print(komut_isle(a.test_komut, varsayilan_pod=a.pod_id))
        return 0

    if not a.token or not a.izinli_id:
        print("Hata: TELEGRAM_BOT_TOKEN ve TELEGRAM_USER_ID gerekli.", file=sys.stderr)
        return 2

    dongu_calistir(a.token, a.izinli_id, varsayilan_pod=a.pod_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
