#!/usr/bin/env python3
"""Arşive gelen videoları projenin kalıcı klasörüne indirir (Claude oturumu çalıştırır; pod gerekmez).

  python3 video/arsiv_al.py [--klasor /mnt/project-files/videolar]

Her işin pod günlüğü de gelir: <gün>_otonom_<iş>_<saat>_gunluk-<özet>.txt.gz (zcat ile okunur). Video hiç çıkmadıysa nedeni yalnız oradadır.

Yetki: bu depoya yazabilmek. Tek kullanımlık rastgele bir değer üretilir, özeti şu anki claude/ dalına konur;
hiçbir yerde saklanan şifre yoktur (bkz. video/telegram/arsiv.js). İndirilen kopya sha256 ile doğrulanmadan geçici
depodan silinmez. Kalıcı klasördeki hiçbir dosya silinmez, üzerine de yazılmaz.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import secrets
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

KOK = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")


def git(*arg: str, girdi: str | None = None, ortam: dict | None = None) -> str:
    return subprocess.run(["git", *arg], input=girdi, text=True, capture_output=True, check=True,
                          env={**os.environ, **(ortam or {})}).stdout.strip()


def izin_al(sure_sn: int = 7200) -> str:
    """Uzak claude/ dalının ucuna izin dosyasını ekler; çalışma ağacına ve yerel dala dokunmaz."""
    dal = git("branch", "--show-current")
    if not re.fullmatch(r"claude/[\w-]{1,80}", dal):
        raise SystemExit(f"claude/ dalında çalıştırın (şu an: {dal or 'dal yok'})")
    try:
        git("fetch", "-q", "origin", dal)
        taban = git("rev-parse", "FETCH_HEAD")
    except subprocess.CalledProcessError:       # dal daha itilmemiş ya da birleşince silinmiş
        taban = git("merge-base", "HEAD", "origin/feat/evrim-motoru")
    r = secrets.token_hex(32)
    blob = git("hash-object", "-w", "--stdin", girdi=str(int(time.time()) + sure_sn))
    with tempfile.TemporaryDirectory() as d:
        ortam = {"GIT_INDEX_FILE": os.path.join(d, "index")}
        git("read-tree", taban, ortam=ortam)
        eskiler = git("ls-files", ".arsiv", ortam=ortam).split()
        if eskiler:
            git("update-index", "--force-remove", *eskiler, ortam=ortam)
        git("update-index", "--add", "--cacheinfo", f"100644,{blob},.arsiv/{hashlib.sha256(r.encode()).hexdigest()}.txt", ortam=ortam)
        agac = git("write-tree", ortam=ortam)
    kayit = git("commit-tree", agac, "-p", taban, "-m", "arsiv: gecici okuma izni [skip ci]")
    git("push", "-q", "origin", f"{kayit}:refs/heads/{dal}")
    return f"Bearer {dal}:{r}"


def iste(yol: str, izin: str, metod: str = "GET"):
    return urllib.request.urlopen(urllib.request.Request(
        f"{KOK}/arsiv{yol}", method=metod, headers={"Authorization": izin, "User-Agent": "MertEngineArsiv/1.0"}), timeout=180)


def indir(kimlik: str, izin: str, klasor: str) -> str:
    """Videoyu ve notlarını (ya da işin pod günlüğünü) indirir, doğrular, sonra geçici depodaki kopyayı kaldırır."""
    bilgi = json.load(iste(f"/{kimlik}", izin))
    uzanti = ".txt.gz" if str(bilgi.get("ad", "")).endswith(".txt.gz") else ".mp4"
    kok = os.path.join(klasor, time.strftime("%Y-%m-%d", time.gmtime(bilgi.get("uretim_zamani", time.time()))) + "_" + kimlik)
    hedef = kok + uzanti
    if not (os.path.isfile(hedef) and _sha(hedef) == bilgi["sha256"]):
        if os.path.exists(hedef):
            kok += f"_{int(time.time())}"
            hedef = kok + uzanti
        with open(hedef + ".yarim", "wb") as f:
            for no in range(bilgi["parca"]):
                f.write(iste(f"/{kimlik}/{no}", izin).read())
        if _sha(hedef + ".yarim") != bilgi["sha256"]:
            raise RuntimeError(f"{kimlik}: indirilen dosya bozuk, geçici depodaki kopya duruyor")
        os.replace(hedef + ".yarim", hedef)
    sesler = bilgi.pop("klip_sesleri", None) or {}        # görüntü modelinin parça sesleri: <video>_sesler/00.opus
    for no, veri in sesler.items():
        os.makedirs(kok + "_sesler", exist_ok=True)
        with open(os.path.join(kok + "_sesler", f"{int(no):02d}.opus"), "wb") as f:
            f.write(base64.b64decode(veri))
    kareler = bilgi.pop("kareler", None) or {}            # ana görsel, boş yer, portreler, sahnelerin ilk kareleri: <video>_kareler/ana.jpg
    for ad, veri in kareler.items():
        if re.fullmatch(r"\w{1,60}", ad):
            os.makedirs(kok + "_kareler", exist_ok=True)
            with open(os.path.join(kok + "_kareler", ad + ".jpg"), "wb") as f:
                f.write(base64.b64decode(veri))
    if uzanti == ".mp4":
        with open(kok + ".json", "w", encoding="utf-8") as f:
            json.dump(bilgi, f, ensure_ascii=False, indent=1)
    if _sha(hedef) != bilgi["sha256"]:
        raise RuntimeError(f"{kimlik}: kalıcı klasördeki kopya doğrulanamadı")
    iste(f"/{kimlik}", izin, "DELETE").close()
    return hedef


def _sha(yol: str) -> str:
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--klasor", default="/mnt/project-files/videolar")
    a = p.parse_args()
    izin = izin_al()
    for i in range(6):          # GitHub yeni dosyayı birkaç saniye geç gösterebilir
        try:
            videolar = json.load(iste("", izin))["videolar"]
            break
        except urllib.error.HTTPError as exc:
            if exc.code != 401 or i == 5:
                raise
            time.sleep(10)
    os.makedirs(a.klasor, exist_ok=True)
    hata = 0
    for v in videolar:
        if not v.get("tamam"):
            print(f"yarım (pod sonraki açılışta tamamlar): {v['id']}")
            continue
        try:
            print("indirildi:", indir(v["id"], izin, a.klasor))
        except (OSError, RuntimeError, ValueError) as exc:
            hata = 1
            print(f"indirilemedi: {v['id']}: {exc}")
    print(f"{len(videolar)} kayıt bakıldı")
    return hata


if __name__ == "__main__":
    raise SystemExit(main())
