#!/usr/bin/env python3
"""Görüntü kalitesi kıyası: aynı sahne kareleri ve tohumla birkaç ayar/model, tek komut. YALNIZ test podunda, elle çalışır.

  python video/runpod/kalite_kiyas.py --prompt prompt.txt --klasor /workspace/deney/kiyas --dikey

Kollar: wan30 (bugünkü üretim), yuz (wan30 + yüz onarımı), wan50 (Wan'ın kendi adım sayısı), kandinsky (Kandinsky 6.0 Pro Distill).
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
import otonom_hareket  # noqa: E402
import otonom_render as render  # noqa: E402
import otonom_uretim as uretim  # noqa: E402

KOLLAR = ("wan30", "yuz", "wan50", "kandinsky")
KANDINSKY = os.environ.get("KANDINSKY_DIZIN", "/workspace/apps/kandinsky-6")
# Model bir kez yüklenir, sahneler sırayla çizilir. Resmin en boy oranını kendisi korur (dikeyde 480x864).
# tail_cond_first_frame: resimden video için eğitilen yol; varsayılanı damıtılmış model resmi yok sayıp metinden çizer (24 Aralık'ta görüldü).
# Metin modeli işi bitince bırakılır, bellek sabitlenmez: hazır yerleşimler 50 GB'lık podda bellekten taşıyor. Kartta tepe 44 GB.
KANDINSKY_BETIK = """
import json, sys, time
from kandinsky.pipeline import factory
from kandinsky.pipeline.config import load_config
isler = json.load(open(sys.argv[1]))
cfg = load_config(["rtx-4090", "pro-distill", "int8"])
cfg = cfg.model_copy(update={"offload": cfg.offload.model_copy(update={"strategy": "module", "pin_memory": False}),
                             "text_embedder": cfg.text_embedder.model_copy(update={"release_after_encode": True})})
t = time.time(); pipe = factory._build_pipeline(cfg, "cuda", None, offload_strategy="module"); print("YUKLEME", round(time.time() - t), flush=True)
for i in isler:
    t = time.time(); pipe(text=i["metin"], image=i["kare"], seed=i["tohum"], save_path=i["yol"], visual_cond_scheme="tail_cond_first_frame")
    print("PARCA", round(time.time() - t), flush=True)
"""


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


def kandinsky(prompt: str, kareler: str, a) -> dict:
    hedef = a.klasor / "kandinsky"
    hedef.mkdir(exist_ok=True)
    ortam = {"KANDINSKY_HOME": os.environ.get("KANDINSKY_HOME", "/workspace/hf/kandinsky"), "HF_HOME": uretim.HF_ORTAM["HF_HOME"]}
    rc, cikti = calistir(["bash", str(BURASI / "kandinsky_kurulum.sh")], 5400, ortam, hedef / "kurulum.txt")
    if rc:
        return {"rc": rc, "ozet": f"kurulum: {cikti[-400:]}", "parcalar": []}
    sahneler = render.sahnelere_ayir(prompt)
    metin = otonom_hareket.hareket_metni(sahneler)
    yollar = json.loads(Path(kareler).read_text(encoding="utf-8"))["kareler"]
    isler = [{"metin": metin[s], "kare": k, "tohum": a.tohum + i, "yol": str(hedef / f"{i:02d}.mp4")}
             for i, (s, k) in enumerate(zip(sahneler, yollar))]
    (hedef / "isler.json").write_text(json.dumps(isler), encoding="utf-8")
    rc, cikti = calistir([f"{KANDINSKY}/.venv/bin/python", "-c", KANDINSKY_BETIK, str(hedef / "isler.json")], 7200, ortam, hedef / "log.txt")
    sureler = re.findall(r"^(?:YUKLEME|PARCA) \d+", cikti, re.M)
    return {"rc": rc, "ozet": ", ".join(sureler) if rc == 0 else cikti[-400:],
            "parcalar": [i["yol"] for i in isler] if rc == 0 else []}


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
    p.add_argument("--kollar", default=",".join(KOLLAR))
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
        sonuc[kol] = kandinsky(prompt, kareler, a) if kol == "kandinsky" else wan(kol, prompt, kareler, a)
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
