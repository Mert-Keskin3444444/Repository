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
  - aynı seed ile (testte "seed" yoksa 42) iki videoyu üretir (sıralı — GPU kilidi çakışmaz)
  - gizli eşleşmeyi ab_gizli_eslesme.json'a yazar

Çıktı:
  /workspace/video/out_prompt/ab01_A.mp4
  /workspace/video/out_prompt/ab01_B.mp4
  ...
  /workspace/video/out_prompt/ab_gizli_eslesme.json
"""
import hashlib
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
RESOLUTION = "720p"   # 1280×720 (dikeyde 720×1280); sunucu 480p isteğini 400 ile reddediyor
DURATION   = 5.0      # saniye


def uret(prompt, cikti_yolu, deneme=3, seed=SEED):
    """Sunucuya POST at, gelen MP4'ü kaydet. Başarısız olursa `deneme` kez tekrar dene."""
    payload = json.dumps({
        "prompt":     prompt,
        "enhance":    False,     # prompt zaten hazırlanmış, otomatik geliştirme istemiyoruz
        "resolution": RESOLUTION,
        "duration":   DURATION,
        "steps":      STEPS,
        "guidance":   GUIDANCE,
        "seed":       seed,
        # A/B v3: "Vertical video" promptları 832x480 yatay üretiliyordu (ab07, ab17)
        "dikey":      "vertical video" in prompt.lower(),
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


def _ozet(test):
    seed = test.get("seed", SEED)
    return hashlib.sha256(f"{seed}\n{test['eski']}\n{test['yeni']}".encode()).hexdigest()[:16]


def cift_uret(test, eslesme, uret_fn):
    """Bir A/B çiftini üretir; eslesme sözlüğünü yerinde günceller.

    Yarıda kalmış bir çalıştırma tekrar başlatılınca eski A/B ataması korunur: önceden yeni
    bir rastgele atama yapılıp var olan videolar atlanıyordu, gizli eşleşme videolarla
    uyuşmaz hale gelebiliyordu. Prompt ya da seed değiştiyse çift yeniden atanır ve üretilir."""
    tid = test["id"]
    seed = test.get("seed", SEED)
    ozet = _ozet(test)
    onceki = eslesme.get(tid)
    if onceki and "ozet" not in onceki:
        # Özetsiz (v3 öncesi) kayıt: prompt değişikliği bilinemez; listede "revizyon" ile
        # işaretlenmemişse eski atama ve videolar geçerli sayılır (20 videoyu baştan üretmemek için).
        yeniden = "revizyon" in test
    else:
        yeniden = not onceki or onceki.get("ozet") != ozet
    if yeniden:
        rastgele = random.random() < 0.5
        A_etiket = "yeni" if rastgele else "eski"
        B_etiket = "eski" if rastgele else "yeni"
    else:
        A_etiket, B_etiket = onceki["A"], onceki["B"]
    eslesme[tid] = {"A": A_etiket, "B": B_etiket, "baslik": test["baslik"], "seed": seed, "ozet": ozet}

    print(f"\n[{tid}] {test['baslik']}  (seed {seed})")
    for harf, etiket in (("A", A_etiket), ("B", B_etiket)):
        yol = os.path.join(CIKTI, f"{tid}_{harf}.mp4")
        if yeniden and os.path.exists(yol):   # üretim başarısız olursa eski promptun videosu yeni atamayla kalmasın
            os.remove(yol)
        if not yeniden and os.path.exists(yol) and os.path.getsize(yol) > 10_000:
            print(f"    {tid}_{harf}.mp4 zaten var, atlanıyor")
        else:
            uret_fn(test[etiket], yol, seed=seed)


def main():
    os.makedirs(CIKTI, exist_ok=True)

    # Sunucu hazır mı?
    try:
        urllib.request.urlopen(f"{SERVER}/estimate?duration=1", timeout=10)
    except Exception as e:
        print(f"[HATA] Sunucu erişilemiyor ({SERVER}): {e}")
        print("Sunucu çalışıyor mu? 'ps aux | grep server_main.py' ile kontrol edin.")
        return

    with open(LISTE, encoding="utf-8") as f:
        veri = json.load(f)

    gizli_yol = os.path.join(CIKTI, "ab_gizli_eslesme.json")
    eslesme = {}
    if os.path.exists(gizli_yol):
        with open(gizli_yol, encoding="utf-8") as f:
            eslesme = json.load(f)

    for test in veri["testler"]:
        cift_uret(test, eslesme, uret)
        # Gizli eşleşmeyi her çiftten sonra güncelle (yarıda kalırsa kurtarılabilir)
        with open(gizli_yol, "w", encoding="utf-8") as f:
            json.dump(eslesme, f, ensure_ascii=False, indent=2)

    print(f"\nTamamlandı. Gizli eşleşme: {gizli_yol}")
    print("Değerlendirici bunu değerlendirme bitmeden AÇMASIN.")


if __name__ == "__main__":
    random.seed(None)
    main()
