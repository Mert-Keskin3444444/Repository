"""
Chatterbox TTS Yerel Test
- Erkek ve kadin sesi (referans ses ile)
- 4 duygu: duygulu, sinirli, sakin, rahat
- Turkce cumle
"""

import sys
import os
import time

print("=== Chatterbox TTS Test ===")
print(f"Python: {sys.version}")

# Step 1: Import test
try:
    import torch
    print(f"PyTorch: {torch.__version__}")
    print(f"CUDA available: {torch.cuda.is_available()}")
    if torch.cuda.is_available():
        print(f"GPU: {torch.cuda.get_device_name(0)}")
        print(f"VRAM: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")
except Exception as e:
    print(f"PyTorch import error: {e}")
    sys.exit(1)

try:
    from chatterbox.tts import ChatterboxTTS
    print("Chatterbox import: OK")
except Exception as e:
    print(f"Chatterbox import error: {e}")
    sys.exit(1)

# Step 2: Load model
print("\n=== Model Yukleniyor ===")
device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Device: {device}")

try:
    t0 = time.time()
    model = ChatterboxTTS.from_pretrained(device=device)
    print(f"Model yuklendi: {time.time()-t0:.1f}s")
except Exception as e:
    print(f"Model yukleme hatasi: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test metni (Turkce)
test_text = "Merhaba, bu bir ses testi. Yapay zeka ile Turkce konusma uretiyoruz."

# Duygu parametreleri (Chatterbox: exaggeration 0-1, cfg_weight 0-1)
emotions = {
    "notr":    {"exaggeration": 0.5, "cfg_weight": 0.5},
    "duygulu": {"exaggeration": 0.9, "cfg_weight": 0.3},
    "sinirli": {"exaggeration": 0.95, "cfg_weight": 0.8},
    "sakin":   {"exaggeration": 0.1, "cfg_weight": 0.3},
    "rahat":   {"exaggeration": 0.3, "cfg_weight": 0.2},
}

results = {}

print("\n=== Duygu Testleri (referans ses olmadan - varsayilan ses) ===")
for emotion_name, params in emotions.items():
    print(f"\nDuygu: {emotion_name} (exaggeration={params['exaggeration']}, cfg_weight={params['cfg_weight']})")
    try:
        t0 = time.time()
        wav = model.generate(
            test_text,
            exaggeration=params["exaggeration"],
            cfg_weight=params["cfg_weight"]
        )
        elapsed = time.time() - t0

        # Save
        import torchaudio
        filename = f"output_{emotion_name}.wav"
        torchaudio.save(filename, wav, model.sr)

        # Check file
        import soundfile as sf
        data, sr = sf.read(filename)
        duration = len(data) / sr

        print(f"  OK: {filename}, {duration:.2f}s, sr={sr}Hz, uretim_suresi={elapsed:.1f}s")
        results[emotion_name] = {"status": "OK", "duration": duration, "file": filename}
    except Exception as e:
        print(f"  HATA: {e}")
        import traceback
        traceback.print_exc()
        results[emotion_name] = {"status": "HATA", "error": str(e)}

# Summary
print("\n=== OZET ===")
for name, r in results.items():
    status = r["status"]
    if status == "OK":
        print(f"  {name}: OK ({r['duration']:.2f}s)")
    else:
        print(f"  {name}: HATA - {r.get('error', '?')}")

print("\nTest tamamlandi.")
