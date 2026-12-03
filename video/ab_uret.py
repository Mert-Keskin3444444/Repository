#!/usr/bin/env python3
"""
A/B test videoları üret — çalışan sunucunun /generate ucunu kullanır.

Pod'da zaten yüklü olan model bu script tarafından TEKRAR yüklenmez;
bunun yerine localhost:7860/generate'e HTTP POST atılır (GPU kilidi sunucu tarafında).

Çalıştır (pod'da, arka planda):
  cd /workspace/video
  nohup python ab_uret.py > /workspace/video/out_prompt/ab_uret.log 2>&1 &

Her çift için:
  - eski/yeni promptu rastgele A veya B olarak atar
  - aynı seed=42 ile iki videoyu üretir (sıralı — GPU kilidi çakışmaz)
  - gizli eşleşmeyi ab_gizli_eslesme.json'a yazar

Çıktı:
  /workspace/video/out_prompt/ab01_A.mp4
  /workspace/video/out_prompt/ab01_B.mp4
  ...
  /workspace/video/out_prompt/ab_gizli_eslesme.json
"""
import json
import os
import random
import time
import urllib.request
import urllib.error

LISTE   = os.path.join(os.path.dirname(__file__), "promptlar", "ab_test_listesi.json")
CIKTI   = "/workspace/video/out_prompt"
SERVER  = "http://localhost:7860"
SEED    = 42
STEPS   = 4
GUIDANCE = 1.0
RESOLUTION = "480p"   # 832×480, 5 sn
DURATION   = 5.0      # saniye


def uret(prompt, cikti_yolu, deneme=3):
    """Sunucuya POST at, gelen MP4'ü kaydet. Başarısız olursa `deneme` kez tekrar dene."""
    payload = json.dumps({
        "prompt":     prompt,
        "enhance":    False,     # prompt zaten hazırlanmış, otomatik geliştirme istemiyoruz
        "resolution": RESOLUTION,
        "duration":   DURATION,
        "steps":      STEPS,
        "guidance":   GUIDANCE,
        "seed":       SEED,
    }).encode()

    for girisi in range(1, deneme + 1):
        try:
            req = urllib.request.Request(
                f"{SERVER}/generate",
                data=payload,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            # Üretim süresi: A40'ta ~3-4 dk/video; timeout=600s yeterli
            with urllib.request.urlopen(req, timeout=600) as resp:
                with open(cikti_yolu, "wb") as f:
                    f.write(resp.read())
            boyut = os.path.getsize(cikti_yolu)
            print(f"    OK  {os.path.basename(cikti_yolu)}  ({boyut//1024} KB)")
            return True
        except urllib.error.HTTPError as e:
            mesaj = e.read().decode()[:200]
            print(f"    HTTP {e.code}: {mesaj}  [deneme {girisi}/{deneme}]")
        except Exception as e:
            print(f"    Hata: {e}  [deneme {girisi}/{deneme}]")
        if girisi < deneme:
            time.sleep(10)
    return False


def main():
    os.makedirs(CIKTI, exist_ok=True)

    # Sunucu hazır mı?
    try:
        urllib.request.urlopen(f"{SERVER}/estimate?duration=1", timeout=10)
    except Exception as e:
        print(f"[HATA] Sunucu erişilemiyor ({SERVER}): {e}")
        print("Server.py çalışıyor mu? 'ps aux | grep server.py' ile kontrol edin.")
        return

    with open(LISTE, encoding="utf-8") as f:
        veri = json.load(f)

    eslesme = {}
    gizli_yol = os.path.join(CIKTI, "ab_gizli_eslesme.json")

    for test in veri["testler"]:
        tid = test["id"]
        rastgele = random.random() < 0.5
        A_etiket = "yeni" if rastgele else "eski"
        B_etiket = "eski" if rastgele else "yeni"

        eslesme[tid] = {"A": A_etiket, "B": B_etiket, "baslik": test["baslik"]}

        print(f"\n[{tid}] {test['baslik']}")

        yol_A = os.path.join(CIKTI, f"{tid}_A.mp4")
        yol_B = os.path.join(CIKTI, f"{tid}_B.mp4")

        if os.path.exists(yol_A) and os.path.getsize(yol_A) > 10_000:
            print(f"    {tid}_A.mp4 zaten var, atlanıyor")
        else:
            uret(test[A_etiket], yol_A)

        if os.path.exists(yol_B) and os.path.getsize(yol_B) > 10_000:
            print(f"    {tid}_B.mp4 zaten var, atlanıyor")
        else:
            uret(test[B_etiket], yol_B)

        # Gizli eşleşmeyi her çiftten sonra güncelle (yarıda kalırsa kurtarılabilir)
        gizli_yol = os.path.join(CIKTI, "ab_gizli_eslesme.json")
        with open(gizli_yol, "w", encoding="utf-8") as f:
            json.dump(eslesme, f, ensure_ascii=False, indent=2)

    print(f"\nTamamlandı. Gizli eşleşme: {gizli_yol}")
    print("Değerlendirici bunu değerlendirme bitmeden AÇMASIN.")


if __name__ == "__main__":
    random.seed(None)
    main()
