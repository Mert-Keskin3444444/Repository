#!/usr/bin/env python3
"""MMAudio ile videodan ses (Video-to-Audio): görüntüyü görerek ortam sesini ve olayları
(şimşek, adım, kapı ...) kendi karesinde üretir. Ayrı venv'de çalışır (torch >= 2.5.1).

Kullanım (sfx_miks.py çağırır):
  python mmaudio_v2a.py --video in.mp4 --prompt "thunder clap, wind" --negative "speech, music" \
      --sure 10.03 --tohum 42 --out yatak.f32

Çıktı: 48 kHz mono float32 ham ses (f32le), `--sure` uzunluğunda.

MMAudio 8 sn'lik kliplerle eğitildi; daha uzun videolar en çok 8 sn'lik, 1 sn örtüşen parçalara
bölünür ve eşit güçlü çapraz geçişle birleştirilir. Model: large_44k_v2 (MERT_MMAUDIO_VARIANT).
Ağırlıklar CC-BY-NC 4.0 (ticari olmayan kullanım); ilk çalıştırmada HF'den indirilir
(~3.9 GB ağ + ~3 GB yardımcı: VAE, Synchformer, CLIP).
"""
import argparse
import os
import subprocess
import sys
import tempfile

import numpy as np

SR = 48000
# Ağırlık yolları MMAudio'da depo köküne göreli (weights/, ext_weights/): model orada yüklenir
MMAUDIO_DIR = os.environ.get("MERT_MMAUDIO_DIR", "/workspace/apps/MMAudio")
PARCA = 8.0      # eğitim süresi
ORTUSME = 1.0


def parcalara_bol(sure, parca=PARCA, ortusme=ORTUSME):
    """[(bas, uzunluk)]: sure <= parca ise tek parça; değilse `ortusme` sn örtüşen parçalar."""
    if sure <= parca + 0.5:
        return [(0.0, sure)]
    adim = parca - ortusme
    out, bas = [], 0.0
    while bas + parca < sure:
        out.append((bas, parca))
        bas += adim
    out.append((max(0.0, sure - parca), min(parca, sure)))
    return out


def birlestir(parcalar, sure):
    """[(bas_sn, ses)] -> tek dizi; örtüşmelerde eşit güçlü (sin/cos) çapraz geçiş."""
    n = int(round(sure * SR))
    out = np.zeros(n, np.float32)
    agirlik = np.zeros(n, np.float32)
    for bas, x in parcalar:
        i = int(round(bas * SR))
        m = min(len(x), n - i)
        if m <= 0:
            continue
        w = np.ones(m, np.float32)
        r = min(m // 2, int(ORTUSME * SR))
        if bas > 0 and r:
            w[:r] = np.sin(np.linspace(0, np.pi / 2, r)) ** 2
        if i + m < n and r:
            w[-r:] = np.cos(np.linspace(0, np.pi / 2, r)) ** 2
        out[i:i + m] += x[:m] * w
        agirlik[i:i + m] += w
    return out / np.maximum(agirlik, 1e-6)


def yeniden_ornekle(x, sr_in):
    if sr_in == SR:
        return x.astype(np.float32)
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr_in), "-ac", "1", "-i", "pipe:0",
                        "-af", f"aresample={SR}:filter_size=64:cutoff=0.97", "-f", "f32le", "-ar", str(SR),
                        "-ac", "1", "pipe:1"], input=np.ascontiguousarray(x, np.float32).tobytes(),
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).copy()


class Model:
    def __init__(self, variant):
        import torch
        from mmaudio.eval_utils import all_model_cfg
        from mmaudio.model.flow_matching import FlowMatching
        from mmaudio.model.networks import get_my_mmaudio
        from mmaudio.model.utils.features_utils import FeaturesUtils

        self.torch = torch
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
        self.cihaz = "cuda" if torch.cuda.is_available() else "cpu"
        self.tip = torch.bfloat16 if self.cihaz == "cuda" else torch.float32
        cfg = all_model_cfg[variant]
        cfg.download_if_needed()
        self.seq_cfg = cfg.seq_cfg
        self.net = get_my_mmaudio(cfg.model_name).to(self.cihaz, self.tip).eval()
        self.net.load_weights(torch.load(cfg.model_path, map_location=self.cihaz, weights_only=True))
        self.FlowMatching = FlowMatching
        self.features = FeaturesUtils(tod_vae_ckpt=cfg.vae_path, synchformer_ckpt=cfg.synchformer_ckpt,
                                      enable_conditions=True, mode=cfg.mode,
                                      bigvgan_vocoder_ckpt=cfg.bigvgan_16k_path,
                                      need_vae_encoder=False).to(self.cihaz, self.tip).eval()

    def uret(self, video, prompt, negatif, sure, tohum, adim=25, cfg_gucu=4.5):
        from mmaudio.eval_utils import generate, load_video
        torch = self.torch
        with torch.inference_mode():
            bilgi = load_video(video, sure)
            clip = bilgi.clip_frames.unsqueeze(0)
            sync = bilgi.sync_frames.unsqueeze(0)
            self.seq_cfg.duration = bilgi.duration_sec
            self.net.update_seq_lengths(self.seq_cfg.latent_seq_len, self.seq_cfg.clip_seq_len,
                                        self.seq_cfg.sync_seq_len)
            rng = torch.Generator(device=self.cihaz)
            rng.manual_seed(tohum)
            fm = self.FlowMatching(min_sigma=0, inference_mode="euler", num_steps=adim)
            ses = generate(clip, sync, [prompt], negative_text=[negatif], feature_utils=self.features,
                           net=self.net, fm=fm, rng=rng, cfg_strength=cfg_gucu)
        x = ses.float().cpu().numpy()[0]
        if x.ndim > 1:          # (kanal, örnek) -> mono
            x = x.mean(axis=0)
        return yeniden_ornekle(x, self.seq_cfg.sampling_rate)


def parca_videosu(video, bas, uzunluk, klasor):
    yol = os.path.join(klasor, f"p_{bas:.2f}.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{bas:.3f}", "-t", f"{uzunluk:.3f}", "-i", video,
                    "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", yol], check=True)
    return yol


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--video", required=True)
    p.add_argument("--prompt", default="")
    p.add_argument("--negative", default="")
    p.add_argument("--sure", type=float, required=True)
    p.add_argument("--tohum", type=int, default=42)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    a.video, a.out = os.path.abspath(a.video), os.path.abspath(a.out)
    if os.path.isdir(MMAUDIO_DIR):
        os.chdir(MMAUDIO_DIR)

    model = Model(os.environ.get("MERT_MMAUDIO_VARIANT", "large_44k_v2"))
    sonuc = []
    with tempfile.TemporaryDirectory() as d:
        for k, (bas, uzunluk) in enumerate(parcalara_bol(a.sure)):
            kaynak = a.video if (bas == 0 and uzunluk >= a.sure) else parca_videosu(a.video, bas, uzunluk, d)
            x = model.uret(kaynak, a.prompt, a.negative, uzunluk, a.tohum + k)
            print(f"[mmaudio] parça {k}: {bas:.2f}-{bas + uzunluk:.2f} sn, {len(x) / SR:.2f} sn ses", flush=True)
            sonuc.append((bas, x))
    y = birlestir(sonuc, a.sure)
    y.astype(np.float32).tofile(a.out)
    print(f"[mmaudio] tamam: {a.out} ({len(y) / SR:.2f} sn)")


if __name__ == "__main__":
    sys.exit(main())
