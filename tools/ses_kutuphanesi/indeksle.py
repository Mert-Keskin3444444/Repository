#!/usr/bin/env python3
"""Kütüphane kataloğunu ölçer ve CLAP gömme indeksini üretir.

İki iş yapar:
  1. Ölçüm (GPU gerekmez): her klip için entegre LUFS, tepe seviye, süre, kanal ve
     döngülenebilirlik tahmini kataloğa yazılır. LUFS ölçülemeyen ya da
     EN_AZ_LUFS'tan sessiz klip `elendi` işaretiyle katalogdan ÇIKARILIR —
     çalışma anında seviye tahmin edilmesin diye (sessiz klibin uğultusunu
     yükseltmek Faz F'deki hatanın ta kendisiydi).
  2. Gömme (GPU'da hızlı, CPU'da yavaş ama çalışır): her klibin CLAP ses gömmesi
     hesaplanıp `gomme.npy` içine yazılır, katalogdaki `gomme` alanı satır
     numarasını tutar. Çalışma anında yalnız metin gömmesi hesaplanır.

Kullanım:
  python tools/ses_kutuphanesi/indeksle.py --dizin /workspace/sfx_kutuphane
  python tools/ses_kutuphanesi/indeksle.py --dizin /tmp/kut --yalniz-olcum
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys

import numpy as np

RUNPOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "video", "runpod")
sys.path.insert(0, os.path.abspath(RUNPOD))

SR = 48000
EN_AZ_LUFS = -45.0


def _oku(yol, saniye=None):
    cmd = ["ffmpeg", "-v", "error", "-i", yol]
    if saniye:
        cmd += ["-t", f"{float(saniye):.3f}"]
    r = subprocess.run(cmd + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "pipe:1"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    return np.frombuffer(r.stdout, np.float32).copy()


def olc(yol):
    """ffmpeg ebur128: (lufs, doruk_dbtp) ya da (None, None)."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", yol,
                        "-af", "ebur128=peak=true:framelog=quiet", "-f", "null", "-"],
                       capture_output=True, text=True, errors="replace")
    lufs = doruk = None
    satirlar = [s.strip() for s in r.stderr.splitlines()]
    for i, s in enumerate(satirlar):
        if s.startswith("I:") and "LUFS" in s:
            try:
                lufs = float(s.split("I:")[1].split("LUFS")[0].strip())
            except ValueError:
                pass
        if s.startswith("Peak:") and "dBFS" in s:
            try:
                doruk = float(s.split("Peak:")[1].split("dBFS")[0].strip())
            except ValueError:
                pass
    if lufs is not None and not np.isfinite(lufs):
        lufs = None
    return lufs, doruk


def donguluk(x):
    """0 = dikişsiz döngülenir, 1 = döngülenince belirgin sıçrama.
    Klibin başı ile sonundaki 0,2 sn'lik pencerelerin RMS farkı ölçülür; ortam
    yataklarında bu farkın küçük olması beklenir."""
    n = int(0.2 * SR)
    if x is None or len(x) < 2 * n:
        return 1.0
    bas = float(np.sqrt(np.mean(x[:n] ** 2))) + 1e-9
    son = float(np.sqrt(np.mean(x[-n:] ** 2))) + 1e-9
    return float(min(1.0, abs(np.log10(son / bas))))


def olcum_gec(dizin, katalog):
    kalan, elenen = [], []
    for i, k in enumerate(katalog, 1):
        yol = os.path.join(dizin, k["dosya"])
        if not os.path.isfile(yol):
            elenen.append((k["dosya"], "dosya yok"))
            continue
        lufs, doruk = olc(yol)
        if lufs is None:
            elenen.append((k["dosya"], "LUFS ölçülemedi"))
            continue
        if lufs < EN_AZ_LUFS:
            elenen.append((k["dosya"], f"sessiz ({lufs:.1f} LUFS)"))
            continue
        x = _oku(yol)
        if x is None or not len(x):
            elenen.append((k["dosya"], "çözülemedi"))
            continue
        k["lufs"] = round(float(lufs), 2)
        if doruk is not None:
            k["doruk_dbtp"] = round(float(doruk), 2)
        k["sure"] = round(len(x) / SR, 3)
        k["donguluk"] = round(donguluk(x), 3)
        kalan.append(k)
        if i % 100 == 0:
            print(f"  ölçüm {i}/{len(katalog)}")
    for dosya, sebep in elenen:
        print(f"  - elendi: {dosya} ({sebep})")
    print(f"ölçüm bitti: {len(kalan)} kaldı, {len(elenen)} elendi")
    return kalan


def gomme_gec(dizin, katalog, parti=16, device=None):
    import torch
    from transformers import ClapModel, ClapProcessor
    model_id = "laion/clap-htsat-unfused"
    rev = {}
    try:
        import qc_kapisi
        r = getattr(qc_kapisi, "_CLAP_SAFETENSORS", {}).get(model_id)
        if r:
            rev = {"revision": r, "use_safetensors": True}
    except Exception:
        pass
    dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
    print(f"CLAP yükleniyor ({dev})")
    model = ClapModel.from_pretrained(model_id, **rev).to(dev).eval()
    islemci = ClapProcessor.from_pretrained(model_id,
                                            **({"revision": rev["revision"]} if rev else {}))

    gommeler = []
    for bas in range(0, len(katalog), parti):
        kume = katalog[bas:bas + parti]
        sesler = []
        for k in kume:
            x = _oku(os.path.join(dizin, k["dosya"]), 10.0)   # CLAP 10 sn pencere kullanır
            sesler.append(np.zeros(SR, np.float32) if x is None or not len(x) else x)
        girdi = islemci(audios=sesler, sampling_rate=SR, return_tensors="pt", padding=True).to(dev)
        with torch.no_grad():
            a = model.get_audio_features(input_features=girdi["input_features"],
                                         is_longer=girdi.get("is_longer"))
        a = a / a.norm(dim=-1, keepdim=True)
        gommeler.append(a.float().cpu().numpy())
        print(f"  gömme {min(bas + parti, len(katalog))}/{len(katalog)}")
    g = np.concatenate(gommeler, axis=0).astype(np.float32)
    for i, k in enumerate(katalog):
        k["gomme"] = i
    np.save(os.path.join(dizin, "gomme.npy"), g)
    print(f"gomme.npy yazıldı: {g.shape}")
    return g


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--dizin", required=True)
    a.add_argument("--yalniz-olcum", action="store_true", help="CLAP gömmesi üretme")
    a.add_argument("--parti", type=int, default=16)
    n = a.parse_args(argv)

    yol = os.path.join(n.dizin, "katalog.json")
    with open(yol, encoding="utf-8") as f:
        katalog = json.load(f)
    if isinstance(katalog, dict):
        katalog = katalog.get("klipler", [])

    katalog = olcum_gec(n.dizin, katalog)
    if not katalog:
        raise SystemExit("ölçümden geçen klip kalmadı")
    if not n.yalniz_olcum:
        gomme_gec(n.dizin, katalog, parti=n.parti)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(katalog, f, ensure_ascii=False, indent=1)
    print(f"katalog güncellendi: {yol} ({len(katalog)} klip)")


if __name__ == "__main__":
    main()
