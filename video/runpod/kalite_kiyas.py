#!/usr/bin/env python3
"""Görüntü kalitesi kıyası: aynı sahne kareleri ve tohumla birkaç ayar/model, tek komut. YALNIZ test podunda, elle çalışır.

  python video/runpod/kalite_kiyas.py --prompt prompt.txt --klasor /workspace/deney/kiyas --dikey

Kollar: kandinsky (Kandinsky 6.0 Pro Distill, bugünkü üretim), kandinsky576 ve kandinsky720 (aynı model, 1,4 ve 2,2 kat piksel; süresi ve yüzlerin
netliği için), kandinsky16 (aynı model 16 bitlik ağ ve FlashAttention 3 ile, yalnız H100: yapımcısı parçayı 88 sn'de çiziyor; ayrı ortam ve
~58 GB ağırlık indirir). Son üçü yalnız istenince: --kollar kandinsky,kandinsky16,kandinsky576,kandinsky720. wan30 (yedek model), yuz (wan30 + yüz onarımı), wan50 (Wan'ın kendi adım sayısı).
wan30 ile yuz tek çizimden çıkar. Biten kol atlanır, düşen kol ötekileri durdurmaz. Süreler ve bellek <klasor>/sonuc.json'da, yan yana videolar
<klasor>/yanyana_N.mp4'tedir. Kuyruğa, yayına ve üretim ayarlarına dokunmaz.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

BURASI = Path(__file__).resolve().parent
sys.path.insert(0, str(BURASI.parent))
import otonom_kandinsky  # noqa: E402
import otonom_uretim as uretim  # noqa: E402

ALAN = {"kandinsky": 0, "kandinsky16": 0, "kandinsky576": 576 * 1024, "kandinsky720": 720 * 1280}
INT8, DIZIN = otonom_kandinsky.AYAR, otonom_kandinsky.DIZIN          # üretimin ayarı ve ortamı
KOLLAR = ("wan30", "yuz", "wan50", *ALAN)


def calistir(cmd, sinir: int, ortam: dict | None = None, log: Path | None = None) -> tuple[int, str]:
    try:
        s = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=sinir,
                           env={**os.environ, **(ortam or {})})
        rc, cikti = s.returncode, s.stdout
    except subprocess.TimeoutExpired as exc:
        rc, cikti = 124, (exc.stdout or b"").decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else str(exc.stdout or "")
    if log:
        log.write_text(cikti, encoding="utf-8")
    return rc, cikti


def wan(kol: str, prompt: str, kareler: str, a) -> dict:
    hedef = a.klasor / kol
    hedef.mkdir(exist_ok=True)
    ortam = {**uretim.HF_ORTAM, "MERT_YUZ_ONAR": "1" if kol == "yuz" else "0", "MERT_WAN_STEPS": "50" if kol == "wan50" else "30"}
    cmd = [a.py, str(BURASI.parent / "otonom_render.py"), "--prompt", prompt, "--chunks", str(prompt.count("|||") + 1),
           "--seed", str(a.tohum), "--etiket", kol, "--out-dir", str(hedef), "--kareler", kareler, "--liste", str(hedef / "liste.json")]
    if kol == "yuz":                # aynı çizimin onarımsız hâli wan30 koludur: ikinci kez çizilmez
        ham = a.klasor / "wan30"
        ham.mkdir(exist_ok=True)
        ortam["MERT_YUZ_ONCESI"] = str(ham)
    rc, cikti = calistir(cmd + (["--dikey"] if a.dikey else []), 7200, ortam, hedef / "log.txt")
    ozet = re.search(r"ÖZET: (.+)", cikti)
    return {"rc": rc, "ozet": ozet.group(1) if ozet else cikti[-400:],
            "parcalar": json.loads((hedef / "liste.json").read_text()) if rc == 0 else []}


def kandinsky(prompt: str, kareler: str, a, kol: str = "kandinsky") -> dict:
    hedef = a.klasor / kol
    hedef.mkdir(exist_ok=True)
    onalti = kol == "kandinsky16"
    # Alan ve ayar parçaların adına da girer; çizen program ortamı devralır
    os.environ |= {"MERT_KANDINSKY_ALAN": str(ALAN[kol]), "MERT_KANDINSKY_AYAR": "h100,pro-distill" if onalti else ",".join(INT8),
                   "KANDINSKY_EKLER": "hopper" if onalti else "consumer int8", "KANDINSKY_DIZIN": DIZIN + "-h100" * onalti}
    otonom_kandinsky.AYAR, otonom_kandinsky.DIZIN = tuple(os.environ["MERT_KANDINSKY_AYAR"].split(",")), os.environ["KANDINSKY_DIZIN"]
    rc, cikti = calistir(["bash", str(BURASI / "kandinsky_kurulum.sh")], 5400, otonom_kandinsky.ORTAM, hedef / "kurulum.txt")
    if rc:
        return {"rc": rc, "ozet": f"kurulum: {cikti[-400:]}", "parcalar": []}
    notlar: list[str] = []
    parcalar = otonom_kandinsky.uret(prompt, prompt.count("|||") + 1, kareler, a.tohum, kol, str(hedef), str(hedef),
                                     lambda c, z, o: calistir(c, z, o, hedef / "log.txt"), notlar, indir=True)
    return {"rc": 0 if parcalar else 1, "ozet": " | ".join(notlar), "parcalar": parcalar}


def yan_yana(sonuc: dict, klasor: Path, dikey: bool) -> None:
    """Sahne başına bütün kolları soldan sağa dizer (sıra sonuc.json'daki sıradır)."""
    kollar = [k for k in KOLLAR if sonuc.get(k, {}).get("parcalar")]
    w, h = (540, 960) if dikey else (960, 540)
    for i in range(min((len(sonuc[k]["parcalar"]) for k in kollar), default=0)):
        girdi = [x for k in kollar for x in ("-i", sonuc[k]["parcalar"][i])]
        suz = "".join(f"[{n}:v]fps=24,scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[v{n}];" for n in range(len(kollar)))
        dizi = "".join(f"[v{n}]" for n in range(len(kollar)))
        suz += f"{dizi}hstack={len(kollar)}:shortest=1[v]" if len(kollar) > 1 else "[v0]null[v]"
        subprocess.run(["ffmpeg", "-y", "-v", "error", *girdi, "-filter_complex", suz, "-map", "[v]", "-c:v", "libx264", "-crf", "16",
                        "-pix_fmt", "yuv420p", str(klasor / f"yanyana_{i}.mp4")], check=True)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--prompt", type=Path, required=True, help="Sahneler ' ||| ' ile ayrılmış metin dosyası (en az iki sahne)")
    p.add_argument("--klasor", type=Path, default=Path("/workspace/deney/kiyas"))
    p.add_argument("--dikey", action="store_true")
    p.add_argument("--tohum", type=int, default=42)
    p.add_argument("--kollar", default="wan30,yuz,wan50,kandinsky")
    p.add_argument("--py", default="/workspace/envs/video/bin/python", help="Wan ortamının python'u")
    a = p.parse_args()
    a.klasor = a.klasor.resolve()
    a.klasor.mkdir(parents=True, exist_ok=True)
    secilen = a.kollar.split(",")
    if set(secilen) - set(KOLLAR):
        p.error(f"kollar: {', '.join(KOLLAR)}")
    prompt, dosya = a.prompt.read_text(encoding="utf-8").strip(), a.klasor / "sonuc.json"
    notlar: list[str] = []
    kareler = uretim.sahne_kareleri(prompt, a.dikey, a.tohum, str(a.klasor), lambda c, z, o: calistir(c, z, o), notlar)
    print("\n".join(notlar), flush=True)
    if not kareler:
        return 1
    sonuc = json.loads(dosya.read_text(encoding="utf-8")) if dosya.is_file() else {}
    for kol in sorted(secilen, key=lambda k: (k != "yuz", KOLLAR.index(k))):
        if sonuc.get(kol, {}).get("rc") == 0:
            continue
        t0 = time.time()
        sonuc[kol] = kandinsky(prompt, kareler, a, kol) if kol in ALAN else wan(kol, prompt, kareler, a)
        sonuc[kol]["toplam_sn"] = round(time.time() - t0)
        if kol == "yuz" and sonuc[kol]["rc"] == 0:
            sonuc["wan30"] = {"rc": 0, "ozet": "yuz koluyla aynı çizim, onarımsız",
                              "parcalar": [str(a.klasor / "wan30" / f"{i:02d}.mp4") for i in range(len(sonuc[kol]["parcalar"]))]}
        dosya.write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"[kiyas] {kol}: rc={sonuc[kol]['rc']} {sonuc[kol]['toplam_sn']} sn | {sonuc[kol]['ozet'][:300]}", flush=True)
    yan_yana(sonuc, a.klasor, a.dikey)
    return 0 if all(sonuc[k]["rc"] == 0 for k in secilen) else 1


if __name__ == "__main__":
    raise SystemExit(main())
