#!/usr/bin/env python3
"""VoxCPM2 üzerinde LoRA ince ayarı — kendi sesinizle ElevenLabs kalitesine yakın klon.

Anında klon (--ref): 20-30 sn referansta ~0.88 konuşmacı benzerliği
LoRA ince ayarı (bu betik): 5-10 dk ses + ~2 dk eğitim → belirgin daha yüksek benzerlik

Kullanım:
  # 1) Seslerinizi hazırlayın (bir kez)
  python ses_lora.py --hazirla --ses-klasoru /yol/kayitlar/ --cikti /workspace/lora_veri/mert/

  # 2) LoRA'yı eğitin (~2 dk A40'ta)
  python ses_lora.py --egit --veri /workspace/lora_veri/mert/ --isim mert --adim 300

  # 3) LoRA'yla seslendirin
  python ses_lora.py --seslendir --lora /workspace/video/sesler/mert_lora.pt \\
    --text "Merhaba, bugün size yeni projemi anlatacağım." --out outputs/anlatim.wav

  # Tek adımda (hazırla + eğit + test): ilk kurulumda
  python ses_lora.py --kurulum --ses-klasoru /yol/kayitlar/ --isim mert

Gereksinimler (ses_kurulum.sh ile kurulur):
  - voxcpm >= 2.0.3
  - VoxCPM2 modeli (~4 GB VRAM eğitimde, ~8 GB çıkarımda)
  - GPU önerilir (A40 ideal, RTX 4090 de çalışır); CPU'da çok yavaş
"""
import argparse
import glob
import os
import subprocess
import sys
import time

W = os.environ.get("VIDEO_KOK", "/workspace")
VOXCPM_PY = f"{W}/envs/voxcpm/bin/python"
SES_KLASORU = os.environ.get("SES_KLASORU", f"{W}/video/sesler")
LORA_KLASORU = f"{W}/video/sesler"
os.environ.setdefault("HF_HOME", f"{W}/hf")


def _kontrol_voxcpm():
    if not os.path.exists(VOXCPM_PY):
        sys.exit(f"[x] VoxCPM ortamı kurulu değil. Çalıştır: bash {W}/video/ses_kurulum.sh")


def hazirla(ses_klasoru: str, cikti_klasoru: str, sessizlik_db: float = 35.0):
    """Ses dosyalarını LoRA eğitimine hazırlar: kırp, normalize, liste oluştur."""
    _kontrol_voxcpm()
    if not os.path.isdir(ses_klasoru):
        sys.exit(f"[x] Ses klasörü bulunamadı: {ses_klasoru}")

    destekli = (".wav", ".mp3", ".m4a", ".ogg", ".flac")
    dosyalar = [f for f in glob.glob(os.path.join(ses_klasoru, "**", "*"), recursive=True)
                if os.path.splitext(f)[1].lower() in destekli]
    if not dosyalar:
        sys.exit(f"[x] {ses_klasoru} içinde ses dosyası bulunamadı.")

    os.makedirs(cikti_klasoru, exist_ok=True)
    liste_yolu = os.path.join(cikti_klasoru, "liste.txt")
    hazir = []
    print(f"[hazırla] {len(dosyalar)} dosya işleniyor → {cikti_klasoru}")

    for i, kaynak in enumerate(sorted(dosyalar), 1):
        cikti_wav = os.path.join(cikti_klasoru, f"parca_{i:04d}.wav")
        # ffmpeg: mono 22050 Hz, -20 dBFS normalize, sessizlikleri kırp
        r = subprocess.run([
            "ffmpeg", "-y", "-loglevel", "error", "-i", kaynak,
            "-ac", "1", "-ar", "22050",
            "-af", f"silenceremove=1:0:-{sessizlik_db}dB,loudnorm=I=-20:TP=-2",
            cikti_wav,
        ], capture_output=True)
        if r.returncode == 0 and os.path.exists(cikti_wav) and os.path.getsize(cikti_wav) > 1000:
            hazir.append(cikti_wav)
            print(f"  [{i}/{len(dosyalar)}] ✓ {os.path.basename(kaynak)}")
        else:
            print(f"  [{i}/{len(dosyalar)}] ✗ {os.path.basename(kaynak)} (atlandı)")

    with open(liste_yolu, "w", encoding="utf-8") as f:
        for yol in hazir:
            f.write(yol + "\n")

    print(f"\n[hazırla] {len(hazir)}/{len(dosyalar)} dosya hazır → {liste_yolu}")
    if len(hazir) < 3:
        print("[!] LoRA eğitimi için en az 3 kayıt önerilir; idealinde 20+ parça (5-10 dk toplam).")
    return liste_yolu


def egit(veri_klasoru: str, isim: str, adim: int = 300, rank: int = 8):
    """VoxCPM2 üzerinde LoRA ince ayarı başlatır (voxcpm kütüphanesi gerekli)."""
    _kontrol_voxcpm()
    liste_yolu = os.path.join(veri_klasoru, "liste.txt")
    if not os.path.exists(liste_yolu):
        sys.exit(f"[x] {liste_yolu} bulunamadı. Önce --hazirla çalıştırın.")

    lora_cikti = os.path.join(LORA_KLASORU, f"{isim}_lora.pt")
    os.makedirs(LORA_KLASORU, exist_ok=True)

    egitim_kodu = f"""
import os, torch, json
from voxcpm import VoxCPM
os.environ.setdefault("HF_HOME", "{os.environ['HF_HOME']}")

model = VoxCPM.from_pretrained("openbmb/VoxCPM2")
dosyalar = [l.strip() for l in open("{liste_yolu}") if l.strip()]
print(f"[egit] {{len(dosyalar)}} ses parçası, rank={rank}, adim={adim}")
t0 = __import__("time").time()

try:
    model.finetune_lora(
        wav_paths=dosyalar,
        output_path="{lora_cikti}",
        num_steps={adim},
        rank={rank},
        learning_rate=2e-4,
        save_every=100,
        verbose=True,
    )
    sure = __import__("time").time() - t0
    print(f"[egit] ✓ LoRA hazır: {lora_cikti}  ({{sure:.0f}} sn)")
except AttributeError:
    # voxcpm sürümü finetune_lora desteklemiyorsa klasik ince ayar
    print("[egit] finetune_lora bulunamadı; voxcpm>=2.0.3 gerekli")
    print("       Kurmak için: bash /workspace/video/ses_kurulum.sh")
    raise SystemExit(1)
"""
    print(f"[egit] LoRA eğitimi başlıyor ({adim} adım, rank {rank})...")
    print(f"[egit] Çıktı: {lora_cikti}")
    t0 = time.time()
    r = subprocess.run([VOXCPM_PY, "-c", egitim_kodu], text=True)
    if r.returncode != 0:
        sys.exit(f"[x] LoRA eğitimi başarısız. Hata kodu: {r.returncode}")
    print(f"[egit] Toplam süre: {time.time() - t0:.0f} sn")
    return lora_cikti


def seslendir(lora_yolu: str, text: str, out_yolu: str, ref_yolu: str = None):
    """LoRA ile seslendir."""
    _kontrol_voxcpm()
    if not os.path.exists(lora_yolu):
        sys.exit(f"[x] LoRA dosyası bulunamadı: {lora_yolu}")

    cikis_kodu = f"""
import os, torch, soundfile as sf
from voxcpm import VoxCPM
os.environ.setdefault("HF_HOME", "{os.environ['HF_HOME']}")

model = VoxCPM.from_pretrained("openbmb/VoxCPM2")
model.load_lora("{lora_yolu}")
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
    mod.add_argument("--egit",      action="store_true", help="LoRA ince ayarı başlat")
    mod.add_argument("--seslendir", action="store_true", help="LoRA ile seslendir")
    mod.add_argument("--kurulum",   action="store_true", help="Hazırla + eğit + kısa test (ilk kurulum)")

    p.add_argument("--ses-klasoru", help="Ham ses kayıtlarının klasörü (--hazirla/--kurulum için)")
    p.add_argument("--veri",        help="Hazırlanmış veri klasörü (--egit için)")
    p.add_argument("--cikti",       help="Hazırlanmış veri çıktı klasörü")
    p.add_argument("--isim",        help="Profil adı (mert, ozge vb.)")
    p.add_argument("--adim",        type=int, default=300, help="LoRA eğitim adımı (varsayılan: 300)")
    p.add_argument("--rank",        type=int, default=8,   help="LoRA rank (varsayılan: 8; yüksek = fazla VRAM)")
    p.add_argument("--lora",        help="LoRA dosya yolu (--seslendir için)")
    p.add_argument("--text",        help="Seslendirilecek metin")
    p.add_argument("--ref",         help="Ek referans ses (--seslendir için, isteğe bağlı)")
    p.add_argument("--out",         default="outputs/ses_lora.wav")
    a = p.parse_args()

    if a.hazirla:
        if not a.ses_klasoru:
            p.error("--hazirla için --ses-klasoru gerekli")
        cikti = a.cikti or os.path.join(W, "lora_veri", a.isim or "ses")
        hazirla(a.ses_klasoru, cikti)

    elif a.egit:
        if not a.veri or not a.isim:
            p.error("--egit için --veri ve --isim gerekli")
        lora = egit(a.veri, a.isim, a.adim, a.rank)
        print(f"\n[✓] Kullanım: seslendir --ses {a.isim}_lora --text \"...\"")
        print(f"    ya da: python ses_lora.py --seslendir --lora {lora} --text \"...\"")

    elif a.seslendir:
        if not a.lora or not a.text:
            p.error("--seslendir için --lora ve --text gerekli")
        seslendir(a.lora, a.text, a.out, a.ref)

    elif a.kurulum:
        if not a.ses_klasoru or not a.isim:
            p.error("--kurulum için --ses-klasoru ve --isim gerekli")
        cikti = a.cikti or os.path.join(W, "lora_veri", a.isim)
        liste = hazirla(a.ses_klasoru, cikti)
        lora  = egit(cikti, a.isim, a.adim, a.rank)
        test_metin = "Merhaba, bu bir ses klonlama testidir."
        test_cikti = os.path.join(W, "video/outputs", f"lora_test_{a.isim}.wav")
        seslendir(lora, test_metin, test_cikti)
        print(f"\n[✓] Kurulum tamamlandı.")
        print(f"    Test sesi: {test_cikti}")
        print(f"    Kullanım: seslendir --ses {a.isim} --text \"...\"")
        print(f"    API:       POST /tts {{\"text\": \"...\", \"voice\": \"{a.isim}\"}}")


if __name__ == "__main__":
    main()
