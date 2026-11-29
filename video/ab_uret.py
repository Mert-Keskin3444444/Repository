#!/usr/bin/env python3
"""
A/B test videoları üret — Wan2.1 14B, aynı seed, kör etiket.

Çalıştır (pod'da):
  cd /workspace/video
  python ab_uret.py

Her çift için eski/yeni promptu rastgele A veya B olarak atar,
gizli eşleşmeyi ab_gizli_eslesme.json'a yazar, sonra her iki videoyu üretir.

Çıktı:
  /workspace/video/out_prompt/ab01_A.mp4   (hangisi olduğu gizli)
  /workspace/video/out_prompt/ab01_B.mp4
  ...
  /workspace/video/out_prompt/ab_gizli_eslesme.json  (değerlendirme sonrası açılır)
"""
import json
import os
import random
import subprocess
import sys

LISTE = os.path.join(os.path.dirname(__file__), "promptlar", "ab_test_listesi.json")
CIKTI = "/workspace/video/out_prompt"
SEED = 42          # her video aynı seed
STEPS = 4          # LightX2V 4-adım LoRA
GUIDANCE = 1.0     # Wan 4-adım fast mode


def uret(prompt, cikti_yolu):
    cmd = [
        sys.executable, os.path.join(os.path.dirname(__file__), "generate.py"),
        "--turbo",
        "--prompt", prompt,
        "--output", cikti_yolu,
        "--seed", str(SEED),
        "--num-inference-steps", str(STEPS),
        "--guidance-scale", str(GUIDANCE),
    ]
    print(f"  → {os.path.basename(cikti_yolu)}")
    result = subprocess.run(cmd, check=False)
    if result.returncode != 0:
        print(f"  [UYARI] üretim başarısız: {cikti_yolu}")
        return False
    return True


def main():
    os.makedirs(CIKTI, exist_ok=True)

    with open(LISTE, encoding="utf-8") as f:
        veri = json.load(f)

    eslesme = {}  # ab01 -> {"A": "yeni", "B": "eski"} veya tersi

    for test in veri["testler"]:
        tid = test["id"]
        rastgele = random.random() < 0.5
        A_etiket = "yeni" if rastgele else "eski"
        B_etiket = "eski" if rastgele else "yeni"
        A_prompt = test[A_etiket]
        B_prompt = test[B_etiket]

        eslesme[tid] = {"A": A_etiket, "B": B_etiket, "baslik": test["baslik"]}

        print(f"\n[{tid}] {test['baslik']}")
        yol_A = os.path.join(CIKTI, f"{tid}_A.mp4")
        yol_B = os.path.join(CIKTI, f"{tid}_B.mp4")

        if os.path.exists(yol_A):
            print(f"  → {tid}_A.mp4 zaten var, atlanıyor")
        else:
            uret(A_prompt, yol_A)

        if os.path.exists(yol_B):
            print(f"  → {tid}_B.mp4 zaten var, atlanıyor")
        else:
            uret(B_prompt, yol_B)

    gizli_yol = os.path.join(CIKTI, "ab_gizli_eslesme.json")
    with open(gizli_yol, "w", encoding="utf-8") as f:
        json.dump(eslesme, f, ensure_ascii=False, indent=2)

    print(f"\nTamamlandı. Gizli eşleşme: {gizli_yol}")
    print("Değerlendirici bunu değerlendirme bitmeden AÇMASIN.")


if __name__ == "__main__":
    random.seed(None)  # rastgele A/B ataması için OS entropisini kullan
    main()
