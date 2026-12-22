"""Otonom üretim hattı: parça süresi, sahne eşleme, sözün kesilmemesi, müzik, gerçek 60 fps ve son video."""
import json
import os
import shutil
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]

import otonom_audio as oa  # noqa: E402
import otonom_render as r  # noqa: E402
import otonom_uretim as u  # noqa: E402

FFMPEG = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")


# --- render -----------------------------------------------------------------
@pytest.mark.parametrize("model", ["Wan-AI/Wan2.2-TI2V-5B-Diffusers", "Wan-AI/Wan2.2-T2V-A14B-Diffusers"])
def test_her_modelde_parca_tam_5_saniye(model):
    p = r.model_profili(model)
    assert (p.kare - 1) / p.fps == 5.0 and (p.kare - 1) % 4 == 0
    w, h = r.boyutlar("720p", True, p.kat)
    assert w % p.kat == h % p.kat == 0


@pytest.mark.parametrize("w,h", [(1280, 704), (704, 1280), (1280, 720), (832, 480)])
def test_kirpma_oranı_bozmaz(w, h):
    x, y, cw, ch = r.kirpma_kutusu(w, h)
    assert max(cw, ch) * 9 == min(cw, ch) * 16 and cw % 2 == ch % 2 == 0
    assert x >= 0 and y >= 0 and x + cw <= w and y + ch <= h and cw * ch > 0.95 * w * h


def test_sahneler_parcalara_yayilir():
    assert r.parca_promptlari("a ||| b", 3) == ["a", "a", "b"]
    assert u.sahne_baslari(2, 3) == [0.0, 10.0]
    assert u.kesme_anlari("a ||| b", 3) == [10.0]
    assert u.kesme_anlari("a ||| a ||| a", 3) == []


def test_lora_cifti_uzmanlara_ayrilir(tmp_path, monkeypatch):
    monkeypatch.delenv("MERT_WAN_LORA", raising=False)
    for ad in ("t2v_high", "t2v_low", "i2v_high", "i2v_low"):
        (tmp_path / f"wan2.2_{ad}_noise.safetensors").touch()
    yuksek, dusuk = r.lora_ciftini_bul((str(tmp_path),))
    assert "t2v_high" in yuksek and "t2v_low" in dusuk
    (tmp_path / "wan2.2_t2v_low_noise.safetensors").unlink()
    assert r.lora_ciftini_bul((str(tmp_path),)) is None      # tek LoRA iki uzmana birden takılmaz


class _Tok:
    def __call__(self, metinler, max_length, **_):
        import torch
        ids = torch.zeros(len(metinler), max_length, dtype=torch.long)
        maske = torch.zeros_like(ids)
        for i, m in enumerate(metinler):
            b = [1 + ord(c) % 99 for c in m][:max_length]
            ids[i, :len(b)] = torch.tensor(b)
            maske[i, :len(b)] = 1
        return types.SimpleNamespace(input_ids=ids, attention_mask=maske)


def _minik_pipe(iki_uzman):
    torch = pytest.importorskip("torch")
    pytest.importorskip("diffusers")
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline, WanTransformer3DModel
    from transformers import UMT5Config, UMT5EncoderModel

    torch.manual_seed(0)
    def tr():
        return WanTransformer3DModel(patch_size=(1, 2, 2), num_attention_heads=2, attention_head_dim=12, in_channels=16,
                                     out_channels=16, text_dim=32, freq_dim=32, ffn_dim=32, num_layers=1, rope_max_seq_len=32)
    ek = {"transformer_2": tr(), "boundary_ratio": 0.875} if iki_uzman else {"expand_timesteps": True}
    return WanPipeline(
        tokenizer=_Tok(), text_encoder=UMT5EncoderModel(UMT5Config(vocab_size=128, d_model=32, d_ff=37, num_layers=1, num_heads=4, d_kv=8)),
        vae=AutoencoderKLWan(base_dim=8, z_dim=16, dim_mult=[1, 1, 1, 1], num_res_blocks=1, temperal_downsample=[False, True, True]),
        scheduler=UniPCMultistepScheduler(prediction_type="flow_prediction", use_flow_sigmas=True, flow_shift=5.0),
        transformer=tr(), **ek)


@FFMPEG
def test_render_sahneyi_surdurur_ve_kaldigi_yerden_devam_eder(tmp_path, monkeypatch):
    import diffusers
    pipe, profil = _minik_pipe(False), r.Profil(24, 9, 32, 2, 5.0, None)
    yollar = [str(tmp_path / f"p{i}.mp4") for i in range(3)]
    i2v_baslangic = []
    asil = diffusers.WanImageToVideoPipeline.__call__
    monkeypatch.setattr(diffusers.WanImageToVideoPipeline, "__call__",
                        lambda s, image, **k: i2v_baslangic.append(np.asarray(image)) or asil(s, image=image, **k))
    r.uret(pipe, profil, ["a cat", "a cat", "a dog"], "bad", 128, 64, 1, yollar, 2, 5.0, None, "cpu", 0)
    assert [u.olc(y)["kare"] for y in yollar] == [8, 8, 8]
    assert len(i2v_baslangic) == 1 and i2v_baslangic[0].shape == (64, 128, 3)   # yalnız aynı sahnenin devamı

    os.remove(yollar[2])
    eski = os.stat(yollar[0]).st_mtime_ns
    r.uret(_minik_pipe(False), profil, ["a cat", "a cat", "a dog"], "bad", 128, 64, 1, yollar, 2, 5.0, None, "cpu", 0)
    assert os.path.isfile(yollar[2]) and os.stat(yollar[0]).st_mtime_ns == eski


def test_her_sahne_ve_negatif_ayri_kodlanir():
    pipe = _minik_pipe(False)
    k = r.promptlari_kodla(pipe, ["a cat", "a dog", "a cat"], "bad hands", 5.0, "cpu")
    (kedi, neg), (kopek, neg2) = k["a cat"], k["a dog"]
    assert not np.allclose(kedi, kopek) and neg is not None and neg2 is neg
    assert not np.allclose(neg, r.promptlari_kodla(pipe, ["a cat"], "", 5.0, "cpu")["a cat"][1])


@FFMPEG
def test_a14b_iki_uzmana_ayri_lora(tmp_path):
    pytest.importorskip("peft")
    import torch
    from safetensors.torch import save_file
    pipe = _minik_pipe(True)
    cift = []
    for ad, deger in (("high", 1.0), ("low", 2.0)):
        yol = str(tmp_path / f"wan2.2_t2v_{ad}.safetensors")
        save_file({"diffusion_model.blocks.0.self_attn.q.lora_down.weight": torch.full((4, 24), deger),
                   "diffusion_model.blocks.0.self_attn.q.lora_up.weight": torch.full((24, 4), 0.01)}, yol)
        cift.append(yol)
    r.loralari_tak(pipe, tuple(cift))
    assert float(pipe.transformer.blocks[0].attn1.to_q.lora_A["yuksek"].weight.mean()) == 1.0
    assert float(pipe.transformer_2.blocks[0].attn1.to_q.lora_A["dusuk"].weight.mean()) == 2.0
    assert "dusuk" not in pipe.transformer.blocks[0].attn1.to_q.lora_A


# --- seslendirme ------------------------------------------------------------
def test_ruh_kelime_parcasina_takilmaz():
    # "için" -> cin(korku), "dair" -> ai(uzay) sayılıyordu
    assert oa.ruh_bul("Annesi için yazdığı son mektuba dair bir hikâye") == "sinematik"
    assert oa.ruh_bul("KARANLIK bir ormanda hayaletler") == "korku"
    assert oa.ruh_bul("Yıldızların ötesinde bir gezegen") == "uzay"
    assert oa.ruh_bul("Komik bir kedi") == "eglence"


def test_satirlar_okunabilir_hale_gelir():
    assert oa.satirlari_ayir('Anlatıcı: "Merhaba dünya" (fısıltıyla) 🎬 #shorts ||| Gerçek mi?  ||| 🔥') == ["Merhaba dünya.", "Gerçek mi?", ""]


def test_uzun_metin_cumle_ortasindan_kesilmez():
    s = oa.sigdir(["Bir iki üç dört beş altı. Yedi sekiz dokuz on. On bir on iki.", "Son söz."], 4)
    assert s[-1] == "Son söz." and all(x.endswith(".") for x in s) and sum(len(x.split()) for x in s) <= 4 * oa.KELIME_SN


@pytest.mark.parametrize("sureler", [[3, 3, 3], [4.8, 4.9, 4.7], [5.5, 5.2, 5.6], [8, 8, 9]])
def test_son_soz_videodan_once_biter(sureler):
    y = oa.yerlesim_hesapla([0, 5, 10], sureler, 15)
    son = y.baslar[-1] + sureler[-1] / y.tempo
    assert son + oa.SON_PAY <= y.sure + 1e-6
    assert 1 <= y.tempo <= oa.MAKS_TEMPO and 1 <= y.uzatma <= oa.MAKS_UZATMA
    for i in range(2):                                      # cümleler üst üste binmez
        assert y.baslar[i] + sureler[i] / y.tempo < y.baslar[i + 1]
    if max(sureler) < 4:
        assert (y.tempo, y.uzatma, y.kuyruk) == (1.0, 1.0, 0.0)


def test_kapanis_ve_soru_farkli_tonda():
    assert "questioning" in oa.satir_stili("sinematik", "Neden?", False)
    assert "falling" in oa.satir_stili("sinematik", "Bitti.", True)


def test_tts_kesik_son_heceyi_yakalar():
    import otonom_tts as t
    sr = 16000
    x = 0.3 * np.sin(2 * np.pi * 180 * np.arange(2 * sr) / sr)
    assert t.satir_kusuru(x, sr, "yirmi karakterlik bir metin") == "son hece yarıda kesilmiş"
    x[-sr // 4:] *= np.linspace(1, 0, sr // 4)
    assert t.satir_kusuru(x, sr, "yirmi karakterlik bir metin") is None
    assert "hızı" in t.satir_kusuru(x, sr, "a" * 200)


def test_muzik_seckisi_lisansli_ve_eksiksiz():
    import muzik_kutuphanesi as mk
    katalog, uyarilar = mk.katalog_yukle(oa.MUZIK_DIZIN)
    assert not uyarilar
    for ruh in ("eglence", "uzay", "sinematik"):
        assert len(katalog[oa.RUHLAR[ruh].muzik]) >= 3


# --- uçtan uca (sahte Wan ve TTS, gerçek ffmpeg) -------------------------------
def _calistir(sureler, tts_rc=0):
    def f(cmd, zaman, ortam):
        if "otonom_render.py" in cmd[1]:
            n, yollar = int(cmd[cmd.index("--chunks") + 1]), []
            for i in range(n):
                y = os.path.join(cmd[cmd.index("--out-dir") + 1], f"otonom_chunk_t_{i:02d}.mp4")
                kareler = np.zeros((120, 128, 72, 3), np.uint8)
                for k in range(120):
                    kareler[k, 10:40, k % 60:k % 60 + 10] = 60 + 60 * i
                r.video_yaz(kareler, y, 24)
                yollar.append(y)
            Path(cmd[cmd.index("--liste") + 1]).write_text(json.dumps(yollar))
            return 0, "ok"
        if "otonom_tts.py" in cmd[1]:
            if tts_rc:
                return tts_rc, "model yok"
            is_ = json.loads(Path(cmd[cmd.index("--is") + 1]).read_text())
            for s, d in zip(is_["satirlar"], sureler):
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"sine=f=180:d={d}", s["out"]], check=True)
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"sureler": sureler, "uyarilar": []}))
            return 0, "ok"
        p = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **(ortam or {})})
        return p.returncode, (p.stdout + p.stderr)[-700:]
    return f


def _kostur(tmp_path, monkeypatch, sureler, tts_rc=0):
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u, "GPU_PYTHONLARI", ())
    monkeypatch.setattr(oa, "VOXCPM_PY", sys.executable)
    monkeypatch.setattr(u, "hedef_boyut", lambda coz, dikey: (144, 256))
    return u.uret_video("42", "a ||| b", "İlk sahne. ||| Son sahne.", 10, "720p60", "oto", True, "Deniz", sys.executable,
                        _calistir(sureler, tts_rc), lambda _: None)


@FFMPEG
def test_uctan_uca_60fps_ve_kesilmeyen_son(tmp_path, monkeypatch):
    s = _kostur(tmp_path, monkeypatch, [5.2, 5.4])
    assert s["ses_ok"], s["notlar"]
    o = u.olc(s["yol"])
    assert o["fps"] == 60 and o["sure"] > 10 and (o["w"], o["h"]) == (144, 256)
    x = oa._wav_oku(s["yol"])
    assert abs(len(x) / oa.SR - o["sure"]) < 0.1
    assert np.sqrt(np.mean(x[-oa.SR // 10:] ** 2)) < 0.1 * np.sqrt(np.mean(x ** 2))      # kendiliğinden söner
    # ara kareler gerçek: 24 -> 60'ta kare tekrarı olsaydı ardışık karelerin %60'ı aynı olurdu
    kare = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", s["yol"], "-t", "2", "-vf", "crop=iw:80:0:0", "-f", "rawvideo",
                                         "-pix_fmt", "gray", "-"], capture_output=True).stdout, np.uint8).reshape(120, -1).astype(int)
    assert np.mean(np.abs(np.diff(kare, axis=0)).mean(1) < 0.05) < 0.3


@FFMPEG
def test_seslendirme_yoksa_ses_ok_false(tmp_path, monkeypatch):
    s = _kostur(tmp_path, monkeypatch, [3, 3], tts_rc=1)
    assert s["yol"] and s["ses_ok"] is False                  # video durur, ama anlatımsız yayınlanmaz
    assert any("başarısız" in n for n in s["notlar"])
