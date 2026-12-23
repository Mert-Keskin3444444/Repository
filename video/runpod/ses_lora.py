#!/usr/bin/env python3
"""VoxCPM2 LoRA: kayıtları eğitime hazırlar ve eğitilmiş LoRA ile seslendirir.

Eğitimin kendisi burada YOK: voxcpm paketinde eğitim çağrısı bulunmaz, VoxCPM deposunun kendi betiğiyle
yapılır (scripts/train_voxcpm_finetune.py, conf/voxcpm_v2/voxcpm_finetune_lora.yaml). O betik her kaydın
yazılı metnini de ister. Adımlar: SES_KLONLAMA.md, 4. bölüm.

  python ses_lora.py --hazirla --ses-klasoru /yol/kayitlar/ --cikti /workspace/lora_veri/mert/
  python ses_lora.py --seslendir --lora /yol/checkpoint_klasoru \\
    --text "Merhaba, bugün size yeni projemi anlatacağım." --out outputs/anlatim.wav
"""
import argparse
import glob
import json
import os
import subprocess
import sys

W = os.environ.get("VIDEO_KOK", "/workspace")
VOXCPM_PY = f"{W}/envs/voxcpm/bin/python"
os.environ.setdefault("HF_HOME", f"{W}/hf")


def _kontrol_voxcpm():
    if not os.path.exists(VOXCPM_PY):
        sys.exit(f"[x] VoxCPM ortamı kurulu değil. Çalıştır: bash {W}/video/ses_kurulum.sh")


def hazirla(ses_klasoru: str, cikti_klasoru: str, sessizlik_db: float = 35.0):
    """Ses dosyalarını LoRA eğitimine hazırlar: kırp, normalize, VoxCPM'in istediği train.jsonl'i yaz."""
    if not os.path.isdir(ses_klasoru):
        sys.exit(f"[x] Ses klasörü bulunamadı: {ses_klasoru}")

    destekli = (".wav", ".mp3", ".m4a", ".ogg", ".flac")
    dosyalar = [f for f in glob.glob(os.path.join(ses_klasoru, "**", "*"), recursive=True)
                if os.path.splitext(f)[1].lower() in destekli]
    if not dosyalar:
        sys.exit(f"[x] {ses_klasoru} içinde ses dosyası bulunamadı.")

    os.makedirs(cikti_klasoru, exist_ok=True)
    liste_yolu = os.path.join(cikti_klasoru, "train.jsonl")
    hazir = []
    print(f"[hazırla] {len(dosyalar)} dosya işleniyor → {cikti_klasoru}")

    for i, kaynak in enumerate(sorted(dosyalar), 1):
        metin_yolu = os.path.splitext(kaynak)[0] + ".txt"
        metin = ""
        if os.path.exists(metin_yolu):
            with open(metin_yolu, encoding="utf-8-sig") as f:
                metin = " ".join(f.read().split())
        if not metin:
            print(f"  [{i}/{len(dosyalar)}] ✗ {os.path.basename(kaynak)} (yanında {os.path.basename(metin_yolu)} yok ya da boş, atlandı)")
            continue
        cikti_wav = os.path.abspath(os.path.join(cikti_klasoru, f"parca_{i:04d}.wav"))
        # ffmpeg: mono 16000 Hz (VoxCPM2 eğitiminin giriş hızı), -20 dBFS normalize, sessizlikleri kırp
        r = subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", kaynak,
            "-ac", "1", "-ar", "16000",
            "-af", f"silenceremove=1:0:-{sessizlik_db}dB,loudnorm=I=-20:TP=-2",
            cikti_wav,
        ], capture_output=True)
        if r.returncode == 0 and os.path.exists(cikti_wav) and os.path.getsize(cikti_wav) > 1000:
            hazir.append({"audio": cikti_wav, "text": metin})
            print(f"  [{i}/{len(dosyalar)}] ✓ {os.path.basename(kaynak)}")
        else:
            print(f"  [{i}/{len(dosyalar)}] ✗ {os.path.basename(kaynak)} (atlandı)")

    with open(liste_yolu, "w", encoding="utf-8") as f:
        for kayit in hazir:
            f.write(json.dumps(kayit, ensure_ascii=False) + "\n")

    print(f"\n[hazırla] {len(hazir)}/{len(dosyalar)} dosya hazır → {liste_yolu}")
    if len(hazir) < 3:
        print("[!] LoRA eğitimi için en az 3 kayıt önerilir; idealinde 20+ parça (5-10 dk toplam).")
    return liste_yolu


def seslendir(lora_yolu: str, text: str, out_yolu: str, ref_yolu: str = None):
    """LoRA ile seslendir."""
    _kontrol_voxcpm()
    if not os.path.exists(lora_yolu):
        sys.exit(f"[x] LoRA bulunamadı: {lora_yolu}")
    if not os.path.isdir(lora_yolu) and not lora_yolu.endswith((".safetensors", ".ckpt", ".pth")):
        sys.exit("[x] --lora eğitimin checkpoint klasörü ya da .safetensors/.ckpt/.pth dosyası olmalı")

    cikis_kodu = f"""
import json, os, soundfile as sf
from voxcpm import VoxCPM
from voxcpm.model.voxcpm2 import LoRAConfig

lora = {repr(lora_yolu)}
# Eğitim r/alpha değerlerini ağırlığın yanına yazar; varsayılanla yüklenirse boyutlar tutmaz
ayar_yolu = os.path.join(lora if os.path.isdir(lora) else os.path.dirname(lora), "lora_config.json")
ayar = LoRAConfig(**json.load(open(ayar_yolu))["lora_config"]) if os.path.exists(ayar_yolu) else None
model = VoxCPM.from_pretrained("openbmb/VoxCPM2", lora_config=ayar, lora_weights_path=lora)
ref = {repr(ref_yolu)}
kw = dict(text={repr(text)}, cfg_value=2.0, inference_timesteps=10, retry_badcase=True)
if ref and os.path.exists(ref):
    kw["reference_wav_path"] = ref
wav = model.generate(**kw)
os.makedirs(os.path.dirname({repr(out_yolu)}) or ".", exist_ok=True)
sf.write({repr(out_yolu)}, wav, model.tts_model.sample_rate)
print("[✓] Ses hazır:", {repr(out_yolu)})
"""
    r = subprocess.run([VOXCPM_PY, "-c", cikis_kodu], text=True)
    if r.returncode != 0:
        sys.exit("[x] Seslendirme başarısız.")


def main():
    p = argparse.ArgumentParser(description="VoxCPM2 LoRA ses klonlama")
    mod = p.add_mutually_exclusive_group(required=True)
    mod.add_argument("--hazirla",   action="store_true", help="Ses dosyalarını eğitime hazırla")
    mod.add_argument("--seslendir", action="store_true", help="LoRA ile seslendir")

    p.add_argument("--ses-klasoru", help="Ham kayıtlar; her kaydın yanında aynı adlı .txt içinde söylenen metin")
    p.add_argument("--cikti",       help="Hazırlanmış veri çıktı klasörü")
    p.add_argument("--isim",        help="Profil adı (mert, ozge vb.)")
    p.add_argument("--lora",        help="Eğitimin checkpoint klasörü (--seslendir için)")
    p.add_argument("--text",        help="Seslendirilecek metin")
    p.add_argument("--ref",         help="Ek referans ses (--seslendir için, isteğe bağlı)")
    p.add_argument("--out",         default="outputs/ses_lora.wav")
    a = p.parse_args()

    if a.hazirla:
        if not a.ses_klasoru:
            p.error("--hazirla için --ses-klasoru gerekli")
        hazirla(a.ses_klasoru, a.cikti or os.path.join(W, "lora_veri", a.isim or "ses"))
    else:
        if not a.lora or not a.text:
            p.error("--seslendir için --lora ve --text gerekli")
        seslendir(a.lora, a.text, a.out, a.ref)


if __name__ == "__main__":
    main()
