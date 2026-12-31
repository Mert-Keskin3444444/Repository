"""Otonom üretim hattı: parça süresi, sahne eşleme, sözün kesilmemesi, müzik, gerçek 60 fps ve son video."""
import json
import os
import hashlib
import re
import shutil
import subprocess
import sys
import threading
import time
import types
import wave
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]

import otonom_audio as oa  # noqa: E402
import otonom_render as r  # noqa: E402
import otonom_uretim as u  # noqa: E402

FFMPEG = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")


@pytest.fixture(autouse=True)
def _denetimsiz(monkeypatch):
    """Buradaki videolar sahtedir; büyütme denetimi test_buyutme_denetimi.py'de sınanır."""
    monkeypatch.setattr(u, "_buyutme_sapmasi", lambda *a: (0, ""))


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
    diffusers = pytest.importorskip("diffusers")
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


@FFMPEG
def test_kosan_insanda_ilk_kare_yalniz_ilk_adimlarda_yumusar(tmp_path):
    """Keskin ilk kare Wan'ı ağır çekime itiyor: hareketin kararlaştığı adımlarda ayrıntısı saklanır, sonra aynen verilir."""
    Image = pytest.importorskip("PIL.Image")
    pipe, giren = _minik_pipe(False), []
    kare = str(tmp_path / "ilk.png")
    Image.fromarray(np.random.RandomState(0).randint(0, 255, (64, 128, 3), np.uint8)).save(kare)
    pipe.transformer.patch_embedding.register_forward_pre_hook(lambda m, a: giren.append(a[0].detach().float().numpy().copy()))
    r.uret(pipe, r.Profil(24, 9, 32, 20, 5.0, None), ["a man runs", "a man runs", "a man walks"], "bad", 128, 64, 1,
           [str(tmp_path / f"p{i}.mp4") for i in range(3)], 20, 5.0, None, "cpu", 0, kareler_ilk=[kare] * 3)
    giren = giren[-120:]                                    # parça başına 20 adım x 2 (metinli ve metinsiz)
    puruz = lambda x: float(np.abs(np.diff(x[:, :, 0], axis=-1)).mean())  # noqa: E731
    ilk, suren, yuruyen = giren[:40], giren[40:80], giren[80:]
    assert all(puruz(x) < 0.6 * puruz(ilk[-1]) for x in ilk[:4])                    # %10: iki adım
    assert all(np.array_equal(x[:, :, 0], ilk[-1][:, :, 0]) for x in ilk[4:])       # sonra asıl kare, bit bit
    for kalan in (suren, yuruyen):                            # süren sahnede dikiş, koşmayan sahnede ayrıntı kaybı olmasın
        assert all(np.array_equal(x[:, :, 0], kalan[-1][:, :, 0]) for x in kalan)


KOSAN = ("The young man sprints up the wet stone steps of the lighthouse, his boots slamming against the slick surface.", "The tall man runs down the street.",
         "Breathing hard, she runs through the rain.", "The woman in red dashes across the road.", "The old postman sprints toward the gate.",
         "The man, breathing hard, runs up the hill.", "Deniz runs across the bridge.", "He is running along the shore.", "He grabs the rope and runs.",
         "He races along the pier.", "She breaks into a run.", "The boy chases the kite.",
         "The nurse runs down the corridor.", "The young lighthouse keeper sprints up the stairs.", "The guard chases the thief.", "The two brothers run across the field.",
         "The children run.", "They run through the forest.")
KOSMAYAN = ("The man walks briskly across the break room to the door, one step after another.", "He hurls his shoulder against the heavy iron door.",
            "The engine is running and the man climbs in.", "Water runs along the gutter beside the man.", "A train runs past the woman.",
            "The dog runs beside the boy.", "The dog chases the boy.", "The man's dog runs along the beach.", "A crack runs across the wall behind him.",
            "He opens the tap and water runs down.", "He is running out of time.", "He runs his fingers along the wall.", "The man races his motorcycle.",
            "The guard rail runs along the cliff.", "Two dogs run past the children.", "The baker's oven is running.",
            "He waits as the soldiers march past, watching the children running.", "Droplets tap against the glass, forming a thin stream that runs down.")


@pytest.mark.parametrize("cumle", KOSAN + KOSMAYAN)
def test_ilk_kare_yalniz_gercekci_kosan_insanda_yumusar(cumle):
    kalan = " Natural motion at real-time speed. Real live-action film footage. A rugged young man in his twenties. Deniz is a tall woman with red hair."
    assert r.kosuyor(cumle + kalan) is (cumle in KOSAN)
    assert not r.kosuyor(cumle + kalan.replace("Real live-action film footage", "Hand-painted anime film look"))      # arka plan değişti
    assert not r.kosuyor(cumle + " Close-up on his face." + kalan)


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
    assert oa.ruh_bul("Yıldızların ötesinde bir gezegen") == "belgesel"
    # Kişi adı ve benzer kelime tonu belirlemez
    for soz in ("Vedat sabah erkenden denize açıldı", "Evren Bey dükkânını kapattı", "Yıldız Hanım pastayı fırına verdi",
                "Savaş'ın çayı soğudu", "Sakine kapıyı çaldı", "Köprünün korkuluğuna tutundu"):
        assert oa.ruh_bul(soz) == "sinematik", soz
    assert oa.ruh_bul("Cinayet gecesi kimse konuşmadı") == "korku"
    assert oa.ruh_bul("Yalnız dede sakince veda etti, yine yalnızdı") == "huzun"
    assert oa.ruh_bul("Komik bir kedi") == "eglence"


def test_ton_once_senaryonun_seciminden_sonra_sozden_sonra_tarzdan_gelir():
    assert oa.ruh_bul("Karanlık bir evde", "epic battle", "huzur", "korku") == "huzur"
    assert oa.ruh_bul("Karanlık bir evde", "epic battle", "bilinmeyen", "pixar") == "korku"
    assert oa.ruh_bul("Eski bir mektup", "epic battle", "", "duygu") == "huzun"
    assert oa.ruh_bul("Eski bir mektup", "epic battle", "", "sinematik") == "macera"


def test_buyutme_calismazsa_sebep_nota_yazilir_ve_kesmeler_iletilir(tmp_path, monkeypatch):
    komutlar, notlar = [], []
    monkeypatch.setattr(u, "GPU_PYTHONLARI", (sys.executable,))
    monkeypatch.setattr(u, "ESRGAN_KLASOR", str(tmp_path))
    monkeypatch.setattr(u, "olc", lambda y: {"sure": 5.0, "fps": 60.0})

    def calistir(cmd, zaman, ortam):
        komutlar.append(cmd)
        return (1, "CUDA yok") if any("hd60.py" in str(c) for c in cmd) else (1, "") if cmd[0] == "curl" else (0, "")
    assert u.altmis_fps("k.mp4", "1080p", str(tmp_path), calistir, notlar, [120, 240])
    assert notlar[0].startswith("ESRGAN ağırlığı RealESRGAN_x2plus.pth yoktu, indirilemedi")
    assert "CUDA yok" in notlar[1] and notlar[1].startswith("DİKKAT") and notlar[2] == "60 fps RIFE"
    assert {c[c.index("--crf") + 1] for c in komutlar if any(str(x).endswith("hd60.py") for x in c)} == {"4"}     # bir kez daha kodlanacak
    assert {c[c.index("--preset") + 1] for c in komutlar if any(str(x).endswith("hd60.py") for x in c)} == {"ultrafast"}
    komutlar.clear()
    monkeypatch.setattr(u.kodlayici, "nvenc_var", lambda *_: True)      # A40: kartın kendi kodlayıcısı, eski ayar
    u.altmis_fps("k.mp4", "1080p", str(tmp_path), calistir, notlar, [120, 240])
    assert {(c[c.index("--crf") + 1], c[c.index("--preset") + 1]) for c in komutlar if any(str(x).endswith("hd60.py") for x in c)} == {("8", "slow")}
    assert all(c[c.index("--kesmeler") + 1] == "120,240" for c in komutlar if any(str(x).endswith(("hd60.py", "rife_interp.py")) for x in c))


def test_kucuk_yuz_yalniz_gercekci_videoda_netlestirilir(tmp_path, monkeypatch):
    """Ağ gerçek insan yüzüyle eğitildi: çizgi film kahramanına gerçek deri ve kırışık ekler."""
    monkeypatch.setattr(u, "GPU_PYTHONLARI", (sys.executable,))
    monkeypatch.setattr(u, "_buyutme_hazirla", lambda *a: None)
    monkeypatch.setattr(u, "olc", lambda y: {"sure": 5.0, "fps": 60.0, "w": 468, "h": 832})

    def kos(gercekci, cikti=""):
        komutlar, notlar = [], []
        u.altmis_fps("k.mp4", "1080p", str(tmp_path), lambda cmd, *_: (komutlar.append(cmd), (0, cikti))[1], notlar, [120], gercekci)
        return "--yuz-net" in komutlar[0], notlar[1:]
    assert kos(False) == (False, []) and kos(True, "YUZ_NET=118\n") == (True, ["küçük yüz netleştirildi: 118 kare"])
    assert kos(True, "YUZ_NET=-1") == (True, ["DİKKAT: küçük yüz netleştirme çalışmadı"])
    monkeypatch.setenv("MERT_YUZ_NET", "0")
    assert kos(True) == (False, [])


def test_hareket_bulanikligi_yalniz_gercekci_videoda_giderilir(tmp_path, monkeypatch):
    monkeypatch.setattr(u, "GPU_PYTHONLARI", (sys.executable,))
    monkeypatch.setattr(u, "_buyutme_hazirla", lambda *a: None)
    monkeypatch.setattr(u, "olc", lambda y: {"sure": 5.0, "fps": 60.0, "w": 468, "h": 832})

    def kos(gercekci, cikti=""):
        komutlar, notlar = [], []
        u.altmis_fps("k.mp4", "1080p", str(tmp_path), lambda cmd, *_: (komutlar.append(cmd), (0, cikti))[1], notlar, [120], gercekci)
        return "--hareket-net" in komutlar[0], notlar[1:]
    assert kos(False) == (False, []) and kos(True, "HAREKET_NET=480,0\n") == (True, ["hareket bulanıklığı giderildi: 480 kare"])
    assert kos(True, "HAREKET_NET=240,2")[1] == ["hareket bulanıklığı giderildi: 240 kare (süreye sığmayan 2 sahne olduğu gibi)"]
    assert kos(True, "HAREKET_NET=-1,0") == (True, ["DİKKAT: hareket netleştirme çalışmadı"])
    monkeypatch.setenv("MERT_HAREKET_NET", "0")
    assert kos(True) == (False, [])


@pytest.fixture
def yeniden(tmp_path, monkeypatch):
    """altmis_fps'i sahte komutlarla koşar: (çalışan adımlar, notlar, komutlar)."""
    env = tmp_path / "gorsel"
    (env / "bin").mkdir(parents=True)
    (env / "bin/python").touch()
    monkeypatch.setattr(u, "GPU_PYTHONLARI", (sys.executable,))
    monkeypatch.setattr(u, "GORSEL_ENV", str(env))
    monkeypatch.setattr(u, "_buyutme_hazirla", lambda *a: None)
    monkeypatch.setattr(u, "olc", lambda y: {"sure": 5.0, "fps": 60.0, "w": 468, "h": 832})

    def kos(gercekci=True, hizli=12, doku=40, ciz=0, cikan="HIZLI_CIZIM=1,0\nDOKU_CIZIM=40,0", sonuc='{"kare": 12, "atilan": 0}',
            net="HAREKET_NET=240,0\nDOKU=600", dusen=(), coz="1080p"):
        komutlar, notlar = {}, []

        def calistir(cmd, sure, ortam):
            ad = "hizli" if "hizli_ciz.py" in cmd[1] else "doku"
            if "planla" in cmd:
                assert not Path(tmp_path, ad).exists()             # önceki işin çizimleri kullanılmaz
                assert cmd[cmd.index("--kesmeler") + 1] == "120,240"
                Path(tmp_path, ad).mkdir()
                komutlar["planla " + ad] = cmd
                return 0, {"hizli": f"HIZLI_KARE={hizli}\n", "doku": f"DOKU_KARE={doku}\n"}[ad]
            if "ciz" in cmd:
                assert cmd[0] == str(env / "bin/python") and ortam["HF_HUB_OFFLINE"] == "1"
                komutlar["ciz"] = cmd
                son, dosya = time.time() + 10, Path(cmd[cmd.index("--plan-dosyasi") + 1])      # gerçek program gibi: model yüklüyken planları bekler
                while not dosya.exists():
                    assert time.time() < son
                    time.sleep(.005)
                komutlar["planı biten"] = json.loads(dosya.read_text())
                return (ciz, cikan) if komutlar["planı biten"] else (0, "")
            komutlar[Path(cmd[1]).name] = cmd
            if "--hizli-yama" in cmd:
                Path(cmd[cmd.index("--hizli-yama") + 1], "sonuc.json").write_text(sonuc)
            return int(Path(cmd[1]).stem in dusen), net if "hd60.py" in cmd[1] else ""
        u.altmis_fps("k.mp4", coz, str(tmp_path), calistir, notlar, [120, 240], gercekci)
        return sorted(set(komutlar) - {"planı biten"}), [n for n in notlar if "60 fps" not in n and "giderildi" not in n], komutlar
    return kos


HEPSI = ["ciz", "hd60.py", "planla doku", "planla hizli"]


def test_en_hizli_yerler_ve_doku_tek_yuklemede_yeniden_cizdirilir(yeniden, tmp_path, monkeypatch):
    okunan, bitti = [], threading.Event()
    monkeypatch.setattr(u.render, "on_oku", lambda m, ev: okunan.append(m) or (len(okunan) == 6 and bitti.set()))
    adimlar, notlar, k = yeniden()
    assert bitti.wait(5) and okunan[:2] == [u.otonom_kareler.MODEL, u.otonom_gercek.AGIRLIK]        # planlar çıkarken ağırlıklar belleğe alınır
    assert adimlar == HEPSI and notlar == ["en hızlı yerler yeniden çizildi: 12 kare", "ten ve kumaş dokusu tazelendi: 600 kare"]
    yer = lambda komut, ek: komut[komut.index(ek) + 1]            # noqa: E731
    assert (yer(k["ciz"], "--hizli"), yer(k["ciz"], "--klasor")) == (str(tmp_path / "hizli"), str(tmp_path / "doku"))
    assert (yer(k["hd60.py"], "--hizli-yama"), yer(k["hd60.py"], "--doku")) == (str(tmp_path / "hizli"), str(tmp_path / "doku"))
    assert yeniden(sonuc='{"kare": 6, "atilan": 2}')[1][0] == "en hızlı yerler yeniden çizildi: 6 kare (tutmayan 2 çizim atıldı)"
    assert yeniden(sonuc='{"kare": 0, "atilan": 0, "hata": "error: x"}')[1][0] == "DİKKAT: en hızlı yerlerin çizimi videoya konulamadı: error: x"
    _, _, k = yeniden(hizli=0)                                      # hızlı yer yok: yalnız doku çizilir
    assert k["planı biten"] == ["doku"] and "--hizli-yama" not in k["hd60.py"] and "--doku" in k["hd60.py"]
    adimlar, notlar, k = yeniden(hizli=0, doku=0, net="HAREKET_NET=0,0")
    assert (adimlar, notlar, k["planı biten"]) == (HEPSI, [], []) and "--doku" not in k["hd60.py"]     # çizecek yer yoksa program çizmeden kapanır


def test_yuzler_kare_adiminin_portrelerine_dondurulur(yeniden, tmp_path, monkeypatch):
    """Doku planı kare adımının kaydını okur; düzelen başın yeri büyütme denetiminde renk sapması sayılmaz, videoya düzelen yüz sayısı yazılır."""
    serbest = []
    monkeypatch.setattr(u, "_buyutme_sapmasi", lambda *a: serbest.append(a[5]) or (0, ""))
    assert "--kareler" not in yeniden()[2]["planla doku"] and serbest.pop() == {}
    (tmp_path / "kareler.json").write_text("{}")
    asil = u._serbest_yerler
    monkeypatch.setattr(u, "_serbest_yerler", lambda k: Path(k, "doku", "plan.json").write_text('{"kutular": {"7": [[0.1, 0.2, 0.3, 0.4]]}}') and asil(k))
    _, notlar, k = yeniden(net="HAREKET_NET=240,0\nDOKU=600\nKIMLIK=9,2")
    assert k["planla doku"][-2:] == ["--kareler", str(tmp_path / "kareler.json")] and "--kareler" not in k["planla hizli"]
    assert "yüz portresine döndürüldü: 9 baş (tutmayan 2 başta videodaki yüz kaldı)" in notlar and serbest == [{7: [[0.1, 0.2, 0.3, 0.4]]}]
    serbest.clear()
    yeniden(ciz=1)                                                  # doku çizilemedi: istisna da yok
    assert serbest == [None]


def test_yeniden_cizim_duserse_video_onsuz_cikar(yeniden):
    adimlar, notlar, k = yeniden(ciz=1, net="HAREKET_NET=240,0")
    assert adimlar == HEPSI and "--doku" not in k["hd60.py"] and "--hizli-yama" not in k["hd60.py"]
    assert [n.split(":")[0] for n in notlar] == ["DİKKAT", "DİKKAT"] and "yeniden çizilemedi" in notlar[0] and "tazelenemedi" in notlar[1]
    _, notlar, k = yeniden(cikan="[!] HIZLI_CIZIM çizilemedi (OSError: x)\nDOKU_CIZIM=40,2")
    assert "--hizli-yama" not in k["hd60.py"] and "--doku" in k["hd60.py"] and "yeniden çizilemedi" in notlar[0]
    assert notlar[1] == "doku tazeleme: süreye sığmayan 2 sahne olduğu gibi"
    assert yeniden(cikan="HIZLI_CIZIM=9,4\nDOKU_CIZIM=40,0")[1][0] == "en hızlı yerler: süreye sığmayan 4 bölüm çizilmedi"
    assert "DİKKAT: doku tazeleme çalışmadı" in yeniden(net="HAREKET_NET=240,0\nDOKU=-1")[1]
    assert "ten ve kumaş dokusu tazelendi: 600 kare (tutmayan 3 çizim kullanılmadı)" in yeniden(net="HAREKET_NET=240,0\nDOKU=600,3")[1]
    # Yüzler portrelerine döndürülemezse doku yine konur, neden notlarda durur
    _, notlar, k = yeniden(cikan="[!] yüzler portresine döndürülemedi (RuntimeError: x)\nDOKU_CIZIM=40,0")
    assert "--doku" in k["hd60.py"] and "DİKKAT: yüzler portresine döndürülemedi (RuntimeError: x)" in notlar
    assert "DİKKAT: yüzler portresiyle kıyaslanamadı (OSError: y)" in yeniden(net="[!] yüzler portresiyle kıyaslanamadı (OSError: y)\nDOKU=600")[1]
    notlar = yeniden(cikan="[otonom_gercek] açılamadı, kareler olduğu gibi kalacak: OSError: z\n[!] eller ayrıca çizilemedi (RuntimeError: t)\n[!] insanlar ayrıca çizilemedi (OSError: y)\nDOKU_CIZIM=40,0")[1]
    assert {"DİKKAT: eller ayrıca çizilemedi (RuntimeError: t)", "DİKKAT: insanlar ayrıca çizilemedi (OSError: y)", "DİKKAT: klipte gerçek fotoğraf modeli açılamadı, kareler olduğu gibi kalacak: OSError: z"} <= {*notlar}
    # Podun günlüğüne girilmez: neden ve süre videonun notlarına yazılır
    _, notlar, _ = yeniden(cikan="[zaman] hızlı yer çizimi: 4 resim 9.0 sn\n[zaman] doku çizimi: 40 kare 70.0 sn\nHIZLI_CIZIM=1,0\nDOKU_CIZIM=40,0",
                           net="DOKU=-1\nATLANAN=Doku tazeleme atlandı: KeyError 'x'\nADIM_SN=hareket 9, büyütme 8, en çok 20 GB")
    assert "yeniden çizim adımı (0 sn, planı 0 sn): hızlı yer çizimi: 4 resim 9.0 sn, doku çizimi: 40 kare 70.0 sn" in notlar
    assert "büyütme adımında atlanan: Doku tazeleme atlandı: KeyError 'x'" in notlar
    assert "büyütme adımı (0 sn, denetimi 0 sn): hareket 9, büyütme 8, en çok 20 GB" in notlar
    assert not any("çizildi" in n for n in yeniden(net="HAREKET_NET=-1,0")[1])          # netleştirme düştü: çizim videoda yok
    adimlar, notlar, _ = yeniden(dusen=("hd60",))                                       # büyütme düştü, yalnız RIFE çalıştı
    assert adimlar == sorted([*HEPSI, "rife_interp.py"]) and not any("çizildi" in n or "tazelendi" in n for n in notlar)


def test_cizgi_film_ve_kapali_ayar_yeniden_cizdirmez_4k_cizdirir(yeniden, monkeypatch):
    assert yeniden(gercekci=False)[0] == ["hd60.py"]
    adimlar, _, k = yeniden(coz="4k")
    assert adimlar == HEPSI and {"--hizli-yama", "--doku"} <= {*k["hd60.py"]}
    k2 = yeniden()[2]                                                # çizim büyütmeden önce, kaynağın boyunda: 4K'da da aynı komutlar
    assert all(k[x] == k2[x] for x in HEPSI if x != "hd60.py")
    monkeypatch.setenv("MERT_HIZLI_CIZ", "0")
    assert "planla hizli" not in yeniden()[0]
    monkeypatch.setenv("MERT_DOKU", "0")
    assert yeniden(net="HAREKET_NET=240,0")[:2] == (["hd60.py"], [])


def test_en_uzun_4k_video_isin_suresine_sigar():
    """Botun en uzun videosu 30 saniye. Görüntüsü 29 Aralık'ta kartta saniye başına 130 sn sürdü; 4K büyütmenin sınırı adımınkidir (3600 sn)."""
    sys.path.insert(0, str(u.KOK / "runpod"))
    import doku_tazele
    import otonom_daemon
    ayar = (u.KOK / "telegram/ayar.js").read_text(encoding="utf-8")
    en_uzun = max(int(x) for x in re.search(r"sure: \{.*?\[([\d, ]+)\]", ayar)[1].split(","))
    yukleme = 300
    assert en_uzun == 30 and en_uzun * (130 + doku_tazele.SURE_KAT) + yukleme + 3600 + u.SON_ADIMLAR_SN < otonom_daemon.IS_SINIRI_SEC


@pytest.mark.parametrize("w,h,buyutulur", [(468, 832, True), (832, 468, True), (704, 1280, False), (1280, 704, False)])
def test_720p_siparis_kucuk_cizildiyse_esrgandan_gecer(tmp_path, monkeypatch, w, h, buyutulur):
    """Kandinsky 468x832 çizer: 720p'de yalnız düz büyütülünce yüz ve tüy yumuşak kalıyordu. Wan 704x1280 çizer, büyütülmez."""
    komutlar, notlar = [], []
    monkeypatch.setattr(u, "GPU_PYTHONLARI", (sys.executable,))
    monkeypatch.setattr(u, "_buyutme_hazirla", lambda *a: None)
    monkeypatch.setattr(u, "olc", lambda y: {"sure": 5.0, "fps": 60.0, "w": w, "h": h})
    assert u.altmis_fps("k.mp4", "720p", str(tmp_path), lambda cmd, *_: (komutlar.append(cmd), (0, ""))[1], notlar, [120])
    betik = [Path(c[1]).name for c in komutlar]
    assert betik == (["hd60.py"] if buyutulur else ["rife_interp.py"])
    assert not buyutulur or komutlar[0][komutlar[0].index("--hedef") + 1] == "720p"
    assert notlar == ["60 fps ESRGAN+RIFE 720p" if buyutulur else "60 fps RIFE"]


def test_bozuk_esrgan_agirligi_yenilenir_saglami_ellenmez(tmp_path, monkeypatch):
    iyi, notlar, inen = b"agirlik", [], []
    monkeypatch.setattr(u, "ESRGAN_KLASOR", str(tmp_path))
    monkeypatch.setitem(u.ESRGAN, "1080p", ("x2.pth", "https://ornek/x2.pth", hashlib.sha256(iyi).hexdigest()))
    (tmp_path / "x2.pth").write_bytes(b"yarim")

    def calistir(cmd, zaman, ortam):
        inen.append(cmd)
        Path(cmd[cmd.index("-o") + 1]).write_bytes(b"bozuk" if len(inen) == 1 else iyi)
        return 0, ""
    u._buyutme_hazirla("1080p", calistir, notlar)
    assert not list(tmp_path.iterdir()) and "bozuktu, indirilemedi" in notlar[-1]
    u._buyutme_hazirla("1080p", calistir, notlar)
    assert (tmp_path / "x2.pth").read_bytes() == iyi and "yoktu, yeniden indirildi" in notlar[-1]
    u._buyutme_hazirla("1080p", calistir, notlar)
    assert len(inen) == 2 and sorted(p.name for p in tmp_path.iterdir()) == ["x2.pth"]


def test_4k_agirligi_gelmezse_x2_hazirlanir_disk_hatasi_isi_dusurmez(tmp_path, monkeypatch):
    iyi, notlar = b"x2", []
    monkeypatch.setattr(u, "ESRGAN_KLASOR", str(tmp_path))
    monkeypatch.setitem(u.ESRGAN, "1080p", ("x2.pth", "https://ornek/x2.pth", hashlib.sha256(iyi).hexdigest()))
    monkeypatch.setitem(u.ESRGAN, "4k", ("x4.pth", "https://ornek/x4.pth", "0"))
    (tmp_path / "x4.pth").write_bytes(b"yarim")

    def calistir(cmd, zaman, ortam):
        if cmd[-1].endswith("x4.pth"):
            return 22, "404"
        Path(cmd[cmd.index("-o") + 1]).write_bytes(iyi)
        return 0, ""
    u._buyutme_hazirla("4k", calistir, notlar)
    assert [p.name for p in tmp_path.iterdir()] == ["x2.pth"]

    def dolu(*a):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(u.os, "replace", dolu)
    (tmp_path / "x2.pth").unlink()
    u._buyutme_hazirla("1080p", calistir, notlar)
    assert "No space left" in notlar[-1]


def test_her_tonun_anlaticisi_ve_muzigi_var():
    import muzik_kutuphanesi as mk
    worker = (Path(oa.__file__).parent / "telegram" / "cloudflare_worker.js").read_text(encoding="utf-8")
    blok = re.search(r"const ANLATICILAR = \{(.*?)\n\};", worker, re.S).group(1)
    assert set(re.findall(r"^\s*(\w+):", blok, re.M)) == set(oa.RUHLAR)               # senaryo yazarının listesiyle aynı
    assert set(oa._TARZ_RUHU.values()) | set(oa._RUH_IPUCU) <= set(oa.RUHLAR)
    katalog, uyarilar = mk.katalog_yukle(oa.MUZIK_DIZIN)
    var = {k["dosya"] for tur in katalog.values() for k in tur}
    assert not uyarilar
    for ad, ruh in oa.RUHLAR.items():
        assert len(ruh.muzik) >= 3 and {m + ".opus" for m in ruh.muzik} <= var, ad
        assert (oa.ANLATICILAR / f"{ad}.wav").stat().st_size > 100_000, ad
    assert {m + ".opus" for ruh in oa.RUHLAR.values() for m in ruh.muzik} == var           # depoda hiç çalınmayan parça durmaz


def test_anlaticinin_cinsi_hikayeyi_kim_anlatiyorsa_ondan(tmp_path, monkeypatch):
    kadin = "A woman in her thirties with short black hair. She wears a red coat. {} Real live-action film frame shot on 35mm."
    film = " ||| ".join(kadin.format(x) for x in ("A dark hall. She locks the door.", "A dark hall. She looks up.", "A dark hall. She runs."))
    ben = ["Gece yarısı kapıyı kilitledim.", "Sabah onu açık buldum.", "Peki bu evde benden başka kim var?"]
    uc = ["Kadın gece yarısı kapıyı kilitledi.", "Sabah masada bir not buldu: beni sakın bekleme, eve dönmeyeceğim.", "Bir adım attı, eğitim salonu tamamen boştu."]
    assert oa.cins_bul(ben, film, "korku") == "kadin" and oa.cins_bul(uc, film, "korku") == "erkek"
    assert oa.cins_bul(ben, film.replace("woman", "man").replace("She", "He"), "masal") == "erkek"
    assert oa.cins_bul(ben, "A silver robot. It walks. ||| A silver robot. It stops.", "masal") == "kadin"       # cinsi yazmıyor: tonun kendi sesi
    for kim, giyer, sonuc in (("A 70-year-old fisherman with a grey beard.", "Wearing a navy raincoat.", "erkek"), ("A weathered fisherman, 60.", "He wears a cap.", "erkek"),
                              ("A knight in dented silver armor.", "The visor hides everything.", "erkek"), ("Elif, a 34-year-old baker.", "A white apron.", "kadin"),
                              ("A queen with a silver crown.", "A long red dress.", "kadin"), ("A king's daughter.", "A blue dress.", "kadin")):
        zamir = "She" if sonuc == "kadin" else "He"
        p = " ||| ".join(f"{kim} {giyer} {x} Real live-action film frame shot on 35mm." for x in (f"A dark hall. {zamir} locks the door.", f"A dark hall. {zamir} looks up.", f"A dark hall. {zamir} runs."))
        assert {oa.cins_bul(ben, p, ton) for ton in oa.RUHLAR} == {sonuc}, kim
        assert oa.cins_bul(uc, p, "korku") == "erkek" and oa.cins_bul(uc, p, "huzun") == "kadin"          # üçüncü ağızda ton
    assert oa.cins_bul(uc, film, "korku", "kadin") == "kadin" and oa.cins_bul(ben, film, "korku", "erkek") == "erkek"       # elle seçim önde
    assert oa.cins_bul([], film, "huzun") == "kadin" and oa.cins_bul(uc, "", "korku", "bilinmeyen") == "erkek"


def test_her_tonun_iki_anlaticisi_var_eski_is_degismez(tmp_path, monkeypatch):
    for ad, asil in oa.ASIL_CINS.items():
        oteki = {"kadin": "erkek", "erkek": "kadin"}[asil]
        assert oa.anlatici_kaydi(ad) == oa.anlatici_kaydi(ad, asil) == oa.ANLATICILAR / f"{ad}.wav"
        assert oa.anlatici_kaydi(ad, oteki) == oa.ANLATICILAR / f"{ad}_{oteki}.wav", ad
        with wave.open(str(oa.anlatici_kaydi(ad, oteki))) as f:
            assert f.getframerate() == 48000 and f.getnchannels() == 1 and 5 < f.getnframes() / 48000 < 13, ad
            x = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float)
        kare = np.abs(x[:len(x) // 480 * 480]).reshape(-1, 480).max(1)
        assert (kare[20:-10] == 0).sum() >= 5, ad                 # araları tam sessiz: hışırtı okumaya da geçer, satırlar ayrılmaz
    assert set(oa.ASIL_CINS) == set(oa.RUHLAR)
    monkeypatch.setattr(oa.os.path, "exists", lambda y: True)
    isler = []

    def calistir(cmd, sure, ortam):
        isler.append(json.loads(Path(cmd[3]).read_text(encoding="utf-8")))
        Path(cmd[5]).write_text(json.dumps({"sureler": [2.0, 2.0], "uyarilar": []}))
        return 0, ""
    notlar = [oa.seslendirme_hazirla(["Kapı açıldı.", "Işık söndü."], "korku", "voxcpm2", str(tmp_path), calistir, 1, **k)[1][0]
              for k in ({}, {"cins": "kadin"})]
    assert [Path(x["kayit"]).name for x in isler] == ["korku.wav", "korku_kadin.wav"] and all("kayit" not in s for x in isler for s in x["satirlar"])
    assert "korku (erkek)" in notlar[0] and "korku (kadın)" in notlar[1]


def test_kendi_sesiyle_anlatim_bozuk_kayitta_hazir_anlaticiya_doner(tmp_path, monkeypatch):
    soz = oa.RUHLAR["masal"].soz
    kayit, sessiz, bos = tmp_path / "telefon.ogg", tmp_path / "sessiz.wav", tmp_path / "bos.ogg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(oa.ANLATICILAR / "masal.wav"), "-af", "volume=-15dB,adelay=1500,apad=pad_dur=2", "-c:a", "libopus",
                    "-ar", "48000", str(kayit)], check=True)                              # Telegram'ın ses mesajı: kısık, başı sonu boş
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono", "-t", "9", str(sessiz)], check=True)
    bos.write_bytes(b"")
    yol, okunan = oa.kendi_kaydi((str(kayit), soz), str(tmp_path))
    with wave.open(yol) as f:
        x = np.frombuffer(f.readframes(f.getnframes()), "<i2") / 32768
        assert (f.getframerate(), f.getnchannels()) == (48000, 1) and okunan == soz
    with wave.open(str(oa.ANLATICILAR / "masal.wav")) as f:
        assert abs(len(x) - f.getnframes()) / 48000 < 0.4                                   # baştaki ve sondaki boşluk gitti
    assert abs(20 * np.log10(np.sqrt(np.mean(x ** 2))) + 22) < 0.6
    assert not x[-int(0.02 * 48000):].any() and np.abs(x[-int(0.15 * 48000):]).max() > 0.005             # kayıt sözün hemen ardında biter
    t = np.arange(48000) / 48000
    soz_ = np.sin(2 * np.pi * 200 * t).astype(np.float32) * 0.3
    zemin = np.random.default_rng(1).normal(0, 0.002, 4 * 48000).astype(np.float32)
    x = zemin + np.concatenate([soz_, soz_ * 0, soz_, soz_ * 0])
    y = oa.duraklari_sustur(x)
    assert not y[int(1.1 * 48000):int(1.9 * 48000)].any() and np.allclose(y[4800:43200], x[4800:43200])     # yalnız sözün arası susar
    monkeypatch.setattr(oa.os.path, "exists", lambda y: True)
    isler = []

    def calistir(cmd, sure, ortam):
        isler.append(json.loads(Path(cmd[3]).read_text(encoding="utf-8")))
        Path(cmd[5]).write_text(json.dumps({"sureler": [2.0], "uyarilar": []}))
        return 0, ""

    klasor = tmp_path / "video"                                                             # podda kalıcı diskte durur
    klasor.mkdir()

    def okut(kendi):
        return oa.seslendirme_hazirla(["Kapı açıldı."], "korku", "voxcpm2", str(klasor), calistir, 1, kendi=kendi)[1]
    assert "anlatıcı klonladığın ses" in okut((str(kayit), "Kısa söz " + soz))[0] and isler[-1]["kayit"] == yol and isler[-1]["kayit_sozu"].startswith("Kısa söz")
    assert not (klasor / "kendi_sesi.wav").exists()                                         # düşen işten ses kalmasın
    for bozuk in ((str(sessiz), soz), (str(bos), soz), (str(tmp_path / "yok.ogg"), soz), (str(kayit), ""), (str(kayit), "Kısa."), ("tek",)):
        notlar = okut(bozuk)
        assert "klonladığın ses kullanılamadı" in notlar[0] and "korku (erkek)" in notlar[1], bozuk
        assert Path(isler[-1]["kayit"]).name == "korku.wav" and isler[-1]["kayit_sozu"] == oa.RUHLAR["korku"].soz


def test_klonlanacak_kaydin_gurultusu_silinir_sesin_rengi_kalir(tmp_path):
    with wave.open(str(oa.ANLATICILAR / "masal.wav")) as f:
        asil = np.frombuffer(f.readframes(f.getnframes()), "<i2") / 32768
    bosluk, soz = np.zeros(oa.SR), oa.RUHLAR["masal"].soz

    def kayit(x):
        yol = tmp_path / "ham.wav"
        with wave.open(str(yol), "wb") as f:
            f.setparams((1, 2, oa.SR, 0, "NONE", ""))
            f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        with wave.open(oa.kendi_kaydi((str(yol), soz), str(tmp_path))[0]) as f:
            return np.frombuffer(f.readframes(f.getnframes()), "<i2") / 32768

    def bantlar(x):                                                                      # 200 Hz - 10 kHz, düzeyden bağımsız
        guc, f = np.abs(np.fft.rfft(x)) ** 2, np.fft.rfftfreq(len(x), 1 / oa.SR)
        db = np.array([10 * np.log10(guc[(f >= a) & (f < 1.6 * a)].sum()) for a in 200 * 1.6 ** np.arange(8)])
        return db - np.median(db)

    # Sessiz yerde okunan kaydın sesi aynı kalır: afftdn tizini 4 dB kısıyordu.
    assert np.abs(bantlar(kayit(np.concatenate([bosluk, asil, bosluk]))) - bantlar(asil)).max() < 0.7
    # Vantilatörlü oda, sözden 15 dB kısık; sondan önce telefona dokunuş: kırpma ve duraklar yine sözü bulur.
    r = np.random.default_rng(2)
    n = len(asil) + 2 * oa.SR
    pembe = np.fft.irfft(np.fft.rfft(r.standard_normal(n)) / np.sqrt(np.maximum(np.fft.rfftfreq(n, 1 / oa.SR), 30)), n)
    x = np.concatenate([bosluk, asil, bosluk]) + pembe / pembe.std() * np.sqrt(np.mean(asil ** 2)) * 10 ** (-15 / 20)
    x[-oa.SR // 3:-oa.SR // 3 + 1500] += 0.2 * r.standard_normal(1500)
    y = kayit(x)
    assert abs(len(y) - len(asil)) / oa.SR < 0.4 and np.abs(bantlar(y) - bantlar(asil)).max() < 3
    assert np.count_nonzero(np.convolve(y != 0, np.ones(oa.SR // 5), "valid") == 0) > 0       # cümle arası tam susar


def test_satirlar_okunabilir_hale_gelir():
    assert oa.satirlari_ayir('Anlatıcı: "Merhaba dünya" (fısıltıyla) 🎬 #shorts ||| Gerçek mi?  ||| 🔥') == ["Merhaba dünya.", "Gerçek mi?", ""]
    # Para, derece ve eksi işareti silinmez: altyazıda yazar, anlatıcı okur ("50₺ kalmıştı" -> "elli lira kalmıştı")
    assert oa.satirlari_ayir("Cebinde 50₺ vardı|||100$, 20€ ve £5|||Hava 10°C, ev 20 m²|||−40°C'de bekledi|||- Merhaba, dedi –") == [
        "Cebinde 50₺ vardı.", "100$, 20€ ve £5.", "Hava 10°C, ev 20 m².", "-40°C'de bekledi.", "Merhaba, dedi."]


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


def test_ilk_soz_basta_pay_birakir_ve_her_soz_kendi_sahnesinde_baslar():
    sureler, sahne = [3.1, 2.9, 3.0, 2.7, 2.8, 2.7], [0, 5, 10, 15, 20, 25]       # fener videosunun cümle boyları
    y = oa.yerlesim_hesapla(sahne, sureler, 30)
    assert y.baslar[0] == oa.ILK_PAY >= 0.5 and y.tempo == y.uzatma == 1
    for b, s in zip(y.baslar[1:], sahne[1:]):
        assert s < b + 0.12 < s + 0.1                       # kaydın başında 0,12 sn sessizlik var: ses kesmeden sonra


def test_uzun_soz_yalniz_gerektigi_kadar_one_alinir():
    y = oa.yerlesim_hesapla([0, 5, 10], [3.7, 4.95, 2.7], 15)
    assert 5 - oa.ONCU_PAY <= y.baslar[1] < 4.8             # sığmıyor: öne alındı, sonraki sahneye taşmadı
    assert abs(y.baslar[2] - (10 - oa.KESME_PAY)) < 1e-6 and y.baslar[2] >= y.baslar[1] + 4.95 + oa.ARA_PAY - 1e-6
    y = oa.yerlesim_hesapla([0, 5], [3.9, 4.3], 10)         # son söz videonun sonuna yer açmak için öne alınır
    assert abs(y.baslar[1] + 4.3 + oa.SON_PAY - 10) < 1e-6 and y.tempo == 1


def test_tts_kesik_son_heceyi_yakalar():
    import otonom_tts as t
    sr = 16000
    x = 0.3 * np.sin(2 * np.pi * 180 * np.arange(2 * sr) / sr)
    assert t.satir_kusuru(x, sr, "yirmi karakterlik bir metin") == "son hece yarıda kesilmiş"
    x[-sr // 4:] *= np.linspace(1, 0, sr // 4)
    assert t.satir_kusuru(x, sr, "yirmi karakterlik bir metin") is None
    assert "hızı" in t.satir_kusuru(x, sr, "a" * 200)


def _soz(sr, *bolumler):
    """(süre, konuşma mı) bölümlerinden hece zarflı yapay konuşma."""
    out = []
    for d, sesli in bolumler:
        t = np.arange(int(d * sr)) / sr
        zarf = np.minimum(1, np.minimum(t, d - t) / 0.03) * (0.75 + 0.25 * np.sin(2 * np.pi * 4 * t))
        out.append(0.3 * zarf * np.sin(2 * np.pi * 140 * t) if sesli else np.zeros(len(t)))
    return np.concatenate(out).astype(np.float32)


CUMLELER = ["Kuklacının pusulası kırıldı, gökyüzü sustu.", "Yıllarca aynı kıyıda bekledi.", "Peki ya kaybolan kendisiyse?"]
HIKAYE = [(.4, 0), (1.3, 1), (.35, 0), (1.2, 1), (.6, 0), (1.9, 1), (.7, 0), (1.8, 1), (.3, 0)]   # virgül durağı sınır sanılmamalı


def _model(sr, metin, bolumler=None, yarim=False):
    """Sahte ses modeli: metinde kapanış cümlesi varsa onu da okur. yarim: okuduğunun son hecesini bitirmeden durur."""
    import otonom_tts as t
    b = [*(bolumler or HIKAYE), *([(.4, 0), (1.5, 1), (.3, 0)] if metin.endswith(" " + t.KUYRUK) else [])]
    x = _soz(sr, *b)
    return x[:-int(.45 * sr)] if yarim else x


def test_tek_nefes_anlatim_cumle_sinirindan_bolunur():
    import otonom_tts as t
    sr = 16000
    p = t.satirlara_bol(_soz(sr, *HIKAYE), sr, CUMLELER)
    assert np.allclose(np.cumsum([len(x) / sr for x in p]), [3.55, 6.1, 8.55], atol=0.03)
    assert t.satirlara_bol(_soz(sr, (.4, 0), (6, 1), (.3, 0)), sr, CUMLELER) is None      # hiç durak yok


def test_kalin_sesin_pesi_kisilir_acik_sese_dokunulmaz():
    """Gücü 300 Hz'in altında toplanan anlatıcı telefonda boğuk ve müziğin gerisinde kalıyordu."""
    import otonom_tts as t
    sr = 24000

    def ses(sn, tiz):
        z = np.arange(int(sn * sr)) / sr
        return (.3 * np.sin(2 * np.pi * 120 * z) + tiz * np.sin(2 * np.pi * 1000 * z)).astype(np.float32)

    def guc(x, f):
        return np.abs(np.fft.rfft(x))[int(round(f * len(x) / sr))] * 2 / len(x)
    kalin = [ses(2, .1), ses(3, .1)]
    acilan = t.pesi_kis(kalin, sr)
    assert [len(x) for x in acilan] == [len(x) for x in kalin] and all(x.dtype == np.float32 for x in acilan)
    for x in acilan:                                        # söz aynen kalır, pes bütün satırlarda aynı ölçüde iner
        assert guc(x, 1000) == pytest.approx(.1, rel=.01) and guc(x, 120) == pytest.approx(.3 * 10 ** (-6.5 / 20), rel=.02)
    en_kalin = t.pesi_kis([ses(2, .01)], sr)[0]
    assert guc(en_kalin, 120) == pytest.approx(.3 * 10 ** (t.PES_EN_COK_DB / 20), rel=.02)      # ses incelmesin diye sınırı var
    acik = [ses(2, .3)]
    assert t.pesi_kis(acik, sr) is acik


def test_butun_anlaticilar_telefonda_da_duyulur():
    import otonom_tts as t
    for yol in sorted((oa.KOK / "anlaticilar").glob("*.wav")):
        x = oa._wav_oku(str(yol))
        guc = np.abs(np.fft.rfft(t.pesi_kis([x], oa.SR)[0])) ** 2
        ust = guc[np.fft.rfftfreq(len(x), 1 / oa.SR) >= 300].sum() / guc.sum()
        assert 10 * np.log10(ust) >= t.ACIK_DB - .1, yol.name


def test_sifirdan_baslayan_ilk_hece_yeniden_okutulur():
    import otonom_tts as t
    sr, istenen = 16000, []

    def uret_(m):
        istenen.append(m)
        return _model(sr, m, HIKAYE[1:] if len(istenen) == 1 else None)
    p, uyari = t.anlat(uret_, CUMLELER, sr, 1, True)
    assert len(istenen) == 2 and istenen[0] == " ".join([*CUMLELER, t.KUYRUK]) and not uyari and len(p) == 3


def test_son_hece_hic_yutulmaz_kapanis_cumlesi_duyulmaz():
    import otonom_tts as t
    sr, istenen = 16000, []

    def uret_(m):
        istenen.append(m)
        return _model(sr, m, yarim=True)                                                      # model hep son heceyi bitirmeden duruyor
    p, uyari = t.anlat(uret_, CUMLELER, sr, 1, True)
    assert len(istenen) == 1 and not uyari and len(p) == 3
    hikaye = sum(d for d, _ in HIKAYE)
    assert hikaye - .3 < sum(map(len, p)) / sr < hikaye + .4                                  # son söz tam, ardındaki cümle yok
    p, uyari = t.anlat(uret_, CUMLELER, sr, 1, False)                                         # yedek motorda cümle eklenmez
    assert t.KUYRUK not in istenen[-1] and "yarıda" in uyari[0]


@pytest.mark.parametrize("soz,hiz", [("Ama geç kalmıştı.", 14), ("Bir varmış bir yokmuş, minik bir tavşan.", 9)])
def test_kisa_soz_kapanis_cumlesiyle_reddedilmez(soz, hiz):
    import otonom_tts as t
    sr, istenen = 16000, []

    def uret_(m):
        istenen.append(m)
        return _model(sr, m, [(.3, 0), (len(soz) / hiz, 1), (.3, 0)])
    p, uyari = t.anlat(uret_, [soz], sr, 1, True)
    assert len(istenen) == 1 and not uyari and abs(len(p[0]) / sr - len(soz) / hiz - .6) < .3


def test_kapanis_cumlesi_ayrilamiyorsa_son_denemeler_onsuz_okunur():
    import otonom_tts as t
    sr, istenen = 16000, []

    def uret_(m):
        istenen.append(m)
        return _soz(sr, *HIKAYE)
    p, uyari = t.anlat(uret_, CUMLELER, sr, 1, True)
    assert [t.KUYRUK in m for m in istenen] == [True] * (t.DENEME - 3) + [False] and not uyari and len(p) == 3


def test_bolunemeyen_anlatim_satir_satir_okunur():
    import otonom_tts as t
    sr = 16000
    p, uyari = t.anlat(lambda m: _soz(sr, (.3, 0), (len(m) / 14, 1), (.3, 0)), CUMLELER, sr, 1, True)
    assert len(p) == 3 and "satır satır" in uyari[0]


def test_en_dogal_ve_anlasilir_okuma_secilir(capsys):
    import otonom_tts as t
    sr, okuma = 16000, []

    def uret_(m):
        okuma.append(_model(sr, m) * (1 - .1 * len(okuma)))
        return okuma[-1]

    class Dinleyici:
        def puan(self, parcalar, sr_, metinler):
            assert sr_ == sr and metinler == CUMLELER and len(parcalar) == 3
            i = [np.array_equal(np.concatenate(parcalar)[:len(x)], x[:sum(map(len, parcalar))]) for x in okuma].index(True)
            return [t.puanla([4.2, 4.0, 4.1], .95), t.puanla([4.8, 4.8, 4.8], .4), t.puanla([4.5, 4.4, 4.5], .97)][i], str(i)
    p, uyari = t.anlat(uret_, CUMLELER, sr, 1, True, aday=3, dinleyici=Dinleyici)
    assert len(okuma) == 3 and not uyari and np.array_equal(p[0], okuma[2][:len(p[0])])      # en doğalında kelime yutulmuş
    assert t.puanla([4.5, 4.5, 3.2], 1) < t.puanla([4.2, 4.2, 4.2], 1)                       # tek kötü cümle ortalamada gizlenmez

    def bozuk():
        raise OSError("ağ yok")
    p, uyari = t.anlat(uret_, CUMLELER, sr, 1, True, aday=2, dinleyici=bozuk)                 # puanlama düşerse ses yine çıkar
    assert len(okuma) == 5 and np.array_equal(p[0], okuma[3][:len(p[0])]) and "ağ yok" in capsys.readouterr().err
    assert len(uyari) == 1 and "ağ yok" in uyari[0] and "başarısız" not in uyari[0]           # videonun notunda görünür, sesi yeniden okutmaz


def test_dinleyici_podda_bulunan_kurucuyla_kurulur(monkeypatch):
    """Pod imajında uv yok: kurulum sessizce düşüyor, her videoda ilk okuma kullanılıyordu."""
    pytest.importorskip("torch")
    import otonom_tts as t
    komut = []

    def calis(cmd, **_):
        komut.append((cmd, Path(cmd[-1]).read_text()))
        raise InterruptedError
    monkeypatch.setitem(sys.modules, "distillmos", None)
    monkeypatch.setattr(t.subprocess, "run", calis)
    with pytest.raises(InterruptedError):
        t.Dinleyici()
    (cmd, paketler), = komut
    assert cmd[:5] == ["python3", "-m", "pip", "--python", sys.executable] and "--require-hashes" in cmd and paketler == t.DINLEYICI_PAKET


def test_anlatim_anlatici_kaydinin_devami_olarak_okunur(tmp_path, monkeypatch):
    import types
    sf = pytest.importorskip("soundfile")
    import otonom_tts as t
    sr, cagri = 16000, []

    class Model:
        tts_model = types.SimpleNamespace(sample_rate=sr)

        def generate(self, **k):
            cagri.append(k)
            return _model(sr, k["text"])
    monkeypatch.setitem(sys.modules, "voxcpm", types.SimpleNamespace(VoxCPM=types.SimpleNamespace(from_pretrained=lambda **k: Model())))
    is_ = {"motor": "voxcpm2", "tohum": 1, "kayit": "korku.wav", "kayit_sozu": "Sessiz olun!",
           "satirlar": [{"metin": m, "out": str(tmp_path / f"{i}.wav")} for i, m in enumerate(CUMLELER)]}
    puanlanan = []
    monkeypatch.setattr(t, "Dinleyici", lambda: types.SimpleNamespace(puan=lambda p, sr, m: (puanlanan.append(m) or 0, "")))
    s = t.uret(is_)
    assert not s["uyarilar"] and len(cagri) == len(puanlanan) == t.ADAY
    assert cagri[-1]["prompt_text"] == "Sessiz olun!" and cagri[-1]["prompt_wav_path"] == cagri[-1]["reference_wav_path"] == "korku.wav"
    assert cagri[-1]["text"] == " ".join([*CUMLELER, t.KUYRUK])          # stil tarifi hikâyeye karışmaz, sesli okunmaz
    x, _ = sf.read(tmp_path / "0.wav")
    assert np.max(np.abs(x[:int(.08 * sr)])) < 0.01 < np.max(np.abs(x[int(.1 * sr):int(.2 * sr)]))   # ilk heceden önce pay


@FFMPEG
def test_miks_hedef_seviyede_ve_ilk_soz_gecis_altinda_kalmaz(tmp_path, monkeypatch):
    import muzik_kutuphanesi as mk
    import sfx_miks as sm
    yollar = []
    for i, k in enumerate((1.0, 0.2)):
        yollar.append(str(tmp_path / f"{i}.wav"))
        x = _soz(oa.SR, (.12, 0), (3.9, 1)) * k
        x[oa.SR // 2::oa.SR // 3] = 0.95 * k                             # sivri tepeler: doğrusal kazanç hedefe yetmez
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "1", "-i", "-", yollar[-1]],
                       input=x.tobytes(), check=True)
    satirlar = [(i, y, 4.02) for i, y in enumerate(yollar)]
    yer = oa.yerlesim_hesapla([0, 5], [4.02, 4.02], 10)
    kesmeler = []
    monkeypatch.setattr(sm, "gecis_izi", lambda ses, n, k, v: kesmeler.extend(k) or np.zeros((n, 2), np.float32))
    oa.miks_yaz(satirlar, yer, "sinematik", [5.0], str(tmp_path / "m.wav"))
    lufs, tepe = sm.ses_olc(mk.oku(str(tmp_path / "m.wav"), 2))
    assert abs(lufs - oa.HEDEF_LUFS) < 0.5 and tepe <= -1.0
    assert kesmeler == [5.0] and yer.baslar[1] + 0.12 >= 5.0 + 0.04 - 1e-6     # söz geçiş sesi bitince başlar
    kesmeler.clear()
    oa.miks_yaz(satirlar, yer._replace(baslar=[0.6, 4.75]), "sinematik", [5.0], str(tmp_path / "m.wav"))
    assert kesmeler == []                                                            # öne alınan sözün altına geçiş konmaz
    oa.miks_yaz(satirlar, yer, "sinematik", [5.0, 9.6], str(tmp_path / "m.wav"))
    assert kesmeler == [5.0]                                                         # son sahneden önce müzik nefesi var, geçiş sesi yok


def test_muzik_kisilir_ya_da_hic_konmaz(tmp_path):
    import muzik_kutuphanesi as mk
    import sfx_miks as sm
    soz = str(tmp_path / "s.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "1", "-i", "-", soz],
                   input=_soz(oa.SR, (.12, 0), (3.9, 1)).tobytes(), check=True)
    yer, duzey = oa.yerlesim_hesapla([0], [4.02], 10), {}
    for ad in ("", "kisik", "yok"):
        bilgi = oa.miks_yaz([(0, soz, 4.02)], yer, "sinematik", [], str(tmp_path / "m.wav"), 1, muzik_duzeyi=ad)
        x = mk.oku(str(tmp_path / "m.wav"), 2)
        duzey[ad] = 20 * np.log10([sm.rms(x[int(a * oa.SR):int(b * oa.SR)]) + 1e-9 for a, b in ((1.0, 4.0), (6.5, 8.5))])      # söz, sözsüz yer
        assert ("müziksiz" in bilgi, "kısık" in bilgi) == (ad == "yok", ad == "kisik")
    fark = {ad: s - m for ad, (s, m) in duzey.items()}                               # müzik sözün kaç dB altında
    assert 6 < fark["kisik"] - fark[""] < 8 and duzey["yok"][1] < -100, duzey
    oa.miks_yaz([], yer, "sinematik", [], str(tmp_path / "m.wav"), 1, muzik_duzeyi="yok")          # sözsüz ve müziksiz: sessiz, ama düşmez
    assert len(mk.oku(str(tmp_path / "m.wav"), 2)) == round(yer.sure * oa.SR)


def test_son_sahneden_once_muzik_nefes_alir():
    ses = _soz(oa.SR, (.7, 0), (3.6, 1), (.8, 0), (4, 1), (.9, 0), (4, 1), (1, 0))        # sözler 4,3 ve 9,1. sn'de biter
    k = oa.son_nefes(ses, [5.0, 10.0])
    son = int(9.1 * oa.SR)
    assert np.all(k[:son] == 1) and np.all(k[10 * oa.SR:] == 1)                            # yalnız son boşlukta
    assert np.all(k[int(9.6 * oa.SR):int(9.98 * oa.SR)] < 0.13) and np.abs(np.diff(k)).max() < 0.01
    assert oa.son_nefes(ses, [5.0]) is None                                               # iki sahnelik videoda yok
    assert oa.son_nefes(_soz(oa.SR, (.7, 0), (9.1, 1), (.3, 0), (4, 1)), [5.0, 10.0]) is None    # söz kesmeye kadar sürüyor


def test_muzik_kesmedeki_vurustan_sonra_kisilir_soz_ortasinda_yukselmez():
    import sfx_miks as sm
    ses = _soz(oa.SR, (2, 0), (1, 1), (.3, 0), (1, 1), (2, 0))
    k = sm.ducking_kazanci(ses, len(ses), azalt_db=-11, atak=0.05, tutma=0.25, birakma=0.8, once=0.1)
    esit = sm.ducking_kazanci(ses, len(ses), azalt_db=-11, atak=0.05, tutma=0.25, birakma=0.8)
    assert k[int(1.8 * oa.SR)] > 0.99 > esit[int(1.9 * oa.SR)] and k[int(2.1 * oa.SR)] < 0.35
    assert k[int(3.0 * oa.SR):int(3.4 * oa.SR)].max() < 0.35


@pytest.mark.parametrize("tepe", [0.5, 0.009, 0.002])
def test_cok_kisik_soz_miksi_dusurmez(tepe):
    import sfx_miks as sm
    ses = _soz(oa.SR, (1, 0), (1, 1), (.9, 0))
    k = sm.ducking_kazanci(ses * tepe / np.abs(ses).max(), len(ses), azalt_db=-11, son=oa.SON_DONUS)
    assert k[int(1.5 * oa.SR)] < 0.35 and k[int(2.6 * oa.SR)] > 0.9


def test_video_sessizce_bitmez_muzik_son_sozden_sonra_geri_gelir():
    """Son sözden sonra yalnız SON_PAY kadar yer var: müzik 0,8 sn'lik dönüşünü bitirmeden sönüyordu, video neredeyse sessiz kapanıyordu."""
    import sfx_miks as sm
    ses = _soz(oa.SR, (.6, 0), (3, 1), (.4, 0), (3, 1), (oa.SON_PAY, 0))
    ham, son = np.random.default_rng(0).normal(0, .1, len(ses)).astype(np.float32), int(7 * oa.SR)
    db = lambda x, a, b: 20 * np.log10(np.sqrt(np.mean(x[son + int(a * oa.SR):son + int(b * oa.SR)] ** 2)) + 1e-9)  # noqa: E731
    yeni = sm.muzik_izi(ses, len(ses), True, ham, oa.MUZIK_ARA_DB, giris=.01, once=.1, son=oa.SON_DONUS, cikis=oa.SON_SONME)
    eski = sm.muzik_izi(ses, len(ses), True, ham, oa.MUZIK_ARA_DB, giris=.01, once=.1)
    assert db(yeni, .3, .6) > db(eski, .3, .6) + 6
    assert np.allclose(yeni[:son], eski[:son]) and db(yeni, 0, .08) < db(yeni, .35, .45) - 8      # sözün altı ve son hecenin kuyruğu aynı
    assert db(yeni, .85, .9) < db(yeni, .3, .45) - 12                                              # görüntüyle birlikte söner


def test_muzik_pes_pese_tekrar_etmez_dizinin_muzigi_degismez(tmp_path):
    def parca(ruh, tohum, dizi=None):
        yeni = oa.muzik_tohumu(ruh, tohum, dizi, str(tmp_path))
        secenek = oa.RUHLAR[ruh].muzik
        assert 0 <= yeni - tohum < len(secenek)
        return secenek[yeni % len(secenek)]              # miks_yaz'ın seçtiği
    n = len(oa.RUHLAR["korku"].muzik)
    ilk = [parca("korku", 7 * i) for i in range(n)]
    assert sorted(ilk) == sorted(oa.RUHLAR["korku"].muzik) and ilk[0] == oa.RUHLAR["korku"].muzik[0]      # hepsi çalmadan hiçbiri yinelenmez
    assert [parca("korku", 1000 + 13 * i) for i in range(n)] == ilk                                       # sonra en eskisinden
    assert parca("korku", 1000) == ilk[0]                                                                 # yeniden denenen iş aynı parçayı alır
    ortak = "sinematik_epik/0003"                                                                         # iki tonda da var: ötekinde çalınca burada sıraya düşer
    while parca("belgesel", len(json.loads((tmp_path / "muzik_gecmisi.json").read_text())) * 101 + 5) != ortak:
        pass
    assert ortak not in [parca("sinematik", 50000 + i) for i in range(len(oa.RUHLAR["sinematik"].muzik) - 1)]

    tema = parca("macera", 3, {"id": "d1", "bolum": 1})
    assert [parca("macera", 77 * i, None) for i in range(1, 9)].count(tema) <= 2
    assert {parca("macera", 900 + i, {"id": "d1", "bolum": i}) for i in range(2, 9)} == {tema}
    assert parca("macera", 4, {"id": "d2", "bolum": 1}) != tema
    assert len({oa.muzik_tohumu("macera", 900 + i, {"id": "d1"}, str(tmp_path)) // 6 for i in range(0, 60, 6)}) > 5     # aynı parçanın başka yerleri

    (tmp_path / "muzik_gecmisi.json").write_text("{yarım")
    assert parca("huzur", 12) in oa.RUHLAR["huzur"].muzik and json.loads((tmp_path / "muzik_gecmisi.json").read_text())
    assert oa.muzik_tohumu("huzur", 12, None, str(tmp_path / "yok")) == 12                                # yazılamazsa eskisi gibi seçilir


@FFMPEG
def test_yuklenen_muzik_kutuphanenin_yerine_ayni_kuralla_calar(tmp_path, monkeypatch):
    """Kısa müzik eksiz uzar, söz altında kısılır, sonda söner; açılamayan dosyada kütüphane müziği çalar ve nedeni nota geçer."""
    import muzik_kutuphanesi as mk
    soz, kisa, bozuk, m = (str(tmp_path / ad) for ad in ("s.wav", "k.mp3", "b.mp3", "m.wav"))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "1", "-i", "-", soz],
                   input=_soz(oa.SR, (.12, 0), (3.9, 1)).tobytes(), check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=1000:r=44100:d=6", kisa], check=True)
    Path(bozuk).write_bytes(b"ID3" * 500)
    yer = oa.yerlesim_hesapla([0], [4.02], 15)

    def binlik(x):                                      # yalnız 1000 Hz'in saniye saniye düzeyi (dB)
        p = x.mean(1)[:len(x) // oa.SR * oa.SR].reshape(-1, oa.SR)
        return 20 * np.log10(np.abs(np.fft.rfft(p, axis=1))[:, 995:1006].max(1) + 1e-9)
    bilgi = oa.miks_yaz([(0, soz, 4.02)], yer, "sinematik", [], m, 1, kendi_muzik=kisa)
    x = mk.oku(m, 2)
    db = binlik(x)
    assert bilgi == "müzik senin yüklediğin" and len(x) == round(yer.sure * oa.SR)
    assert np.ptp(db[7:14]) < 5 and 8 < db[7:14].mean() - db[2] < 13         # 6 sn'lik dosya 15 sn boyunca boşluksuz, söz altında kısık
    assert np.sqrt(np.mean(x[-960:] ** 2)) < 0.1 * np.sqrt(np.mean(x[8 * oa.SR:9 * oa.SR] ** 2))
    assert oa.miks_yaz([(0, soz, 4.02)], yer, "sinematik", [], m, 1, muzik_duzeyi="yok", kendi_muzik=kisa) == "müziksiz"
    asil = oa.miks_yaz([(0, soz, 4.02)], yer, "sinematik", [], m, 1)
    kutuphane = mk.oku(m, 2)
    assert db[8] > binlik(kutuphane)[8] + 10
    for dosya in (bozuk, str(tmp_path / "yok.mp3"), soz):
        if dosya == soz:
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000", "-t", "9", dosya := str(tmp_path / "sus.wav")], check=True)
        bilgi = oa.miks_yaz([(0, soz, 4.02)], yer, "sinematik", [], m, 1, kendi_muzik=dosya)
        assert bilgi.startswith("UYARI: yüklediğin müzik açılamadı, hazır müzik çaldı (") and bilgi.endswith(asil)
        assert np.allclose(mk.oku(m, 2), kutuphane, atol=1e-6)
    uzun = str(tmp_path / "u.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anoisesrc=r=8000:d=20:a=0.3", uzun], check=True)
    monkeypatch.setattr(oa, "KENDI_MUZIK_SN", 12)
    assert len(oa.kendi_muzigi(uzun)) == 12 * oa.SR


@FFMPEG
def test_short_basa_donerken_ses_kesilmez(tmp_path):
    """Müzik son 0,45 sn'de sönüyordu: Short kararmadan başa dönse de dönüşte sessizlik duyuluyordu."""
    import muzik_kutuphanesi as mk
    yol, donus, m = str(tmp_path / "s.wav"), {}, str(tmp_path / "m.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "1", "-i", "-", yol],
                   input=_soz(oa.SR, (.12, 0), (3.9, 1)).tobytes(), check=True)
    yer = oa.yerlesim_hesapla([0], [4.02], 10)
    for b in (False, True):
        oa.miks_yaz([(0, yol, 4.02)], yer, "macera", [], m, 1, basa_don=b)
        x = mk.oku(m, 2)
        assert len(x) == round(yer.sure * oa.SR)
        kare = np.concatenate([x[-oa.SR // 2:], x[:oa.SR // 4]]).reshape(15, -1)
        donus[b] = 20 * np.log10(np.sqrt((kare ** 2).mean(1)) + 1e-9) - 20 * np.log10(np.sqrt((x[6 * oa.SR:9 * oa.SR] ** 2).mean()))
    assert donus[False].min() < -20 and donus[True].min() > -8, donus


@FFMPEG
def test_miks_stereo_soz_ortada(tmp_path, monkeypatch):
    import muzik_kutuphanesi as mk
    yol = str(tmp_path / "s.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "1", "-i", "-", yol],
                   input=_soz(oa.SR, (.1, 0), (3, 1)).tobytes(), check=True)
    rng = np.random.default_rng(0)
    monkeypatch.setattr(oa, "muzik_sec", lambda r, sure, t, k, d, *_: (rng.normal(0, .1, (int(sure * oa.SR), 2)).astype(np.float32), "müzik"))
    oa.miks_yaz([(0, yol, 3.1)], oa.yerlesim_hesapla([0], [3.1], 5), "huzur", [], str(tmp_path / "m.wav"))
    x = mk.oku(str(tmp_path / "m.wav"), 2)
    yan, orta = (x[:, 0] - x[:, 1]) / 2, x.mean(1)
    s = slice(int(1.5 * oa.SR), int(2.5 * oa.SR))
    assert x.shape == (5 * oa.SR, 2) and np.std(yan[s]) > 1e-3 and np.std(orta[s]) > 5 * np.std(yan[s])


def test_satir_dengesi_duyguyu_korur_ucurumu_kapatir():
    x = _soz(oa.SR, (2, 1))
    a, b, c = (float(np.sqrt(np.mean(y ** 2))) for y in oa.satirlari_dengele([x, x * 0.84, x * 0.1]))
    assert 20 * np.log10(b / a) == pytest.approx(-1.5, abs=0.1) and 20 * np.log10(c / a) > -4


@FFMPEG
def test_altyazi_durakta_bekler(tmp_path):
    yol = str(tmp_path / "s.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "1", "-i", "-", yol],
                   input=_soz(oa.SR, (.12, 0), (1, 1), (.8, 0), (1, 1)).tobytes(), check=True)
    yer = oa.Yerlesim([0.5], 1.0, 1.0, 0.0, 5.0)
    k = u.altyazi_kelimeleri([(0, yol, 2.92)], ["Aaaa bbbb, cccc dddd"], yer)
    assert k[0][0] == pytest.approx(0.62, abs=0.05)                      # ses başlayınca
    assert k[1][1] <= 1.7 and k[2][0] >= 2.3                             # duraktan önce biter, sonra başlar


@FFMPEG
def test_altyazi_sesin_kendisinden_olculen_anda_yanar(tmp_path, monkeypatch):
    satirlar, metinler, yer = [(0, "a.wav", 2.0), (1, str(tmp_path / "s.wav"), 2.0)], ["Kapı paslı.", "Aaaa bbbb"], oa.Yerlesim([0.5, 5.0], 1.1, 1.0, 0.0, 8.0)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "1", "-i", "-", satirlar[1][1]],
                   input=_soz(oa.SR, (.12, 0), (1.5, 1)).tobytes(), check=True)
    monkeypatch.setattr(u, "GORSEL_ENV", str(tmp_path))
    notlar = []
    assert u.kelime_hizalari(satirlar, metinler, str(tmp_path), None, notlar) == [None, None] and not notlar      # ortam kurulmamış
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin/python").touch()

    def calistir(cmd, zaman, ortam):
        is_ = json.loads(Path(cmd[cmd.index("--is") + 1]).read_text(encoding="utf-8"))
        assert [s["metin"] for s in is_["satirlar"]] == metinler and ortam["HF_HUB_OFFLINE"] == "0"
        Path(cmd[cmd.index("--sonuc") + 1]).write_text("[[[0.22, 0.6], [0.55, 1.1]], null]")
        return 0, ""
    hiza = u.kelime_hizalari(satirlar, metinler, str(tmp_path), calistir, notlar)
    assert notlar == ["altyazı sese hizalandı: 1/2 satır"]
    k = u.altyazi_kelimeleri(satirlar, metinler, yer, hiza)
    assert [w[2] for w in k] == ["Kapı", "paslı.", "Aaaa", "bbbb"]
    assert k[0][0] == pytest.approx(.5 + .22 / 1.1) and k[1][0] == pytest.approx(.5 + .55 / 1.1)    # tempo da hesaba katılır
    assert k[2][0] == pytest.approx(5.11, abs=.05)                                                   # güvenilmeyen satır eski yolla
    assert u.kelime_hizalari(satirlar, metinler, str(tmp_path), lambda *_: (1, "ağ yok"), notlar) == [None, None]
    assert "ağ yok" in notlar[-1]

    def dolu(*_):
        raise OSError("disk dolu")
    assert u.kelime_hizalari(satirlar, metinler, str(tmp_path), dolu, notlar) == [None, None] and "disk dolu" in notlar[-1]


@FFMPEG
def test_hizalama_60_fps_adimini_bekletmez(tmp_path, monkeypatch):
    basladi, birlikte, gercek = threading.Event(), [], u.altmis_fps

    def hizala(satirlar, *_):
        basladi.set()
        return [None] * len(satirlar)

    def altmis(*a):
        birlikte.append(basladi.wait(20))
        return gercek(*a)
    monkeypatch.setattr(u, "kelime_hizalari", hizala)
    monkeypatch.setattr(u, "altmis_fps", altmis)
    assert _kostur(tmp_path, monkeypatch, [3, 3])["yol"] and birlikte == [True]


@FFMPEG
def test_adimlar_60_fps_adimini_bekletmeden_olculur(tmp_path, monkeypatch):
    """Miks adımları ararken görsel modeli beklemesin: ölçüm 60 fps başlamadan, filmin kendi parçalarıyla istenir."""
    istenen, geldi, gercek = [], threading.Event(), u.altmis_fps

    def olc(promptlar, klipler, parca_sn):
        istenen.append((len(promptlar), len(klipler), parca_sn))
        geldi.set()

    def altmis(*a):
        assert geldi.wait(20)
        return gercek(*a)
    monkeypatch.setattr(u.otonom_ayak, "onden_olc", olc)
    monkeypatch.setattr(u, "altmis_fps", altmis)
    assert _kostur(tmp_path, monkeypatch, [3, 3])["yol"]
    (n, k, sn), = istenen
    assert n == k and sn == u.PARCA_SN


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
        if "gorsel_kurulum.sh" in cmd[1]:
            return 1, "görsel modeli yok"        # gerçek kurulum 20 GB indirir; bu yol test_otonom_tutarlilik'te sınanıyor
        p = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **(ortam or {})})
        return p.returncode, (p.stdout + p.stderr)[-700:]
    return f


def _kostur(tmp_path, monkeypatch, sureler, tts_rc=0):
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u, "GPU_PYTHONLARI", ())
    monkeypatch.setattr(oa, "VOXCPM_PY", sys.executable)
    monkeypatch.setattr(u, "hedef_boyut", lambda coz, dikey: (144, 256))
    return u.uret_video("42", "a ||| b", "İlk sahne. ||| Son sahne.", 10, "720p60", "oto", True, "Deniz", sys.executable,
                        _calistir(sureler, tts_rc), lambda _: None, kapak="Bak Şuna!", dizi={"id": "d1", "bolum": 2}, imza="Yeni Ad", abone=True, yorum="robot gelsin")


@FFMPEG
def test_uctan_uca_60fps_ve_kesilmeyen_son(tmp_path, monkeypatch):
    for ek in ("", ".kapak.jpg", ".srt"):                      # işin önceki senaryosundan kalan video
        (tmp_path / f"otonom_42_720p60.mp4{ek}").write_bytes(b"eski" + ek.encode())
    imzalar, yaz = [], u.altyazi_stili.yaz
    monkeypatch.setattr(u.altyazi_stili, "yaz", lambda *a, **k: imzalar.append((a[3], *a[9:])) or yaz(*a, **k))
    s = _kostur(tmp_path, monkeypatch, [5.2, 5.4])
    assert s["ses_ok"], s["notlar"]
    eski, = tmp_path.glob("otonom_42-eski-*_720p60.mp4")
    assert eski.read_bytes() == b"eski" and Path(f"{eski}.kapak.jpg").read_bytes() == b"eski.kapak.jpg"
    assert Path(f"{eski}.srt").read_bytes() == b"eski.srt"
    srt = Path(s["yol"] + ".srt").read_text(encoding="utf-8")
    assert "İlk sahne." in srt and "Son sahne." in srt and srt.count("-->") == 2
    kapak = Path(s["yol"] + ".kapak.jpg").read_bytes()
    assert kapak[:2] == b"\xff\xd8" and "altyazı: parlak" in s["notlar"]
    assert imzalar == [("Yeni Ad", True, "robot gelsin")]
    assert "ses" in s["notlar"][-1] and "son kurgu" in s["notlar"][-1]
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


@FFMPEG
@pytest.mark.parametrize("ilk_rc", [0, 1, "istisna"])
def test_ses_goruntuyle_ayni_anda_uretilir_duserse_yeniden_okunur(tmp_path, monkeypatch, ilk_rc):
    olay, ortamlar, gercek = [], [], _calistir([3, 3])
    ses_basladi = threading.Event()

    def calistir(cmd, sure, ortam=None):
        if "otonom_tts.py" in cmd[1]:
            ortamlar.append(ortam)
            ses_basladi.set()
            if len(ortamlar) == 1 and ilk_rc == "istisna":
                raise OSError("disk dolu")
            if len(ortamlar) == 1 and ilk_rc:
                return 1, "CUDA out of memory"
        elif "otonom_render.py" in cmd[1]:
            olay.append(ses_basladi.wait(20))         # görüntü bitmeden ses başlamış olmalı
        return gercek(cmd, sure, ortam)

    monkeypatch.setattr(u, "_paralel_ses_olur", lambda: True)
    monkeypatch.setattr(u, "gpu_sayisi", lambda: 1)
    monkeypatch.setattr(sys.modules[__name__], "_calistir", lambda *_: calistir)
    s = _kostur(tmp_path, monkeypatch, [3, 3])
    assert s["ses_ok"], s["notlar"]
    assert olay == [True] and len(ortamlar) == 1 + bool(ilk_rc)
    assert ortamlar[0]["MERT_SES_BELLEK_GB"] == "9" and ortamlar[0]["CUDA_VISIBLE_DEVICES"] == "0"
    if ilk_rc:
        assert "MERT_SES_BELLEK_GB" not in ortamlar[1]


@pytest.mark.parametrize("cikti,olur", [("46068\n", True), ("46068\n46068\n", True), ("24564\n", False), ("", False)])
def test_paralel_ses_yalniz_buyuk_kartta(monkeypatch, cikti, olur):
    monkeypatch.setattr(u.subprocess, "check_output", lambda *a, **k: cikti)
    assert u._paralel_ses_olur() is olur


@pytest.mark.parametrize("hata,karolu", [(0, False), (1, False), (2, True)])
def test_bellek_yetmezse_once_ses_beklenir_karo_son_care(monkeypatch, hata, karolu):
    torch = pytest.importorskip("torch")
    vae = types.SimpleNamespace(use_tiling=False, clear_cache=lambda: None, kalan=hata)
    vae.enable_tiling = lambda: setattr(vae, "use_tiling", True)

    def decode(z):
        if vae.kalan and not vae.use_tiling:
            vae.kalan -= 1
            raise torch.cuda.OutOfMemoryError("dolu")
        return z
    vae.decode = decode
    gb, uyku = 1024 ** 3, []
    dolu = iter([9, 9, 1, 1])                           # ses iki ölçüm boyunca kartta
    monkeypatch.setattr(torch.cuda, "mem_get_info", lambda: ((48 - 30 - next(dolu)) * gb, 48 * gb))
    monkeypatch.setattr(torch.cuda, "memory_reserved", lambda: 30 * gb)
    monkeypatch.setattr(torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setattr(r.time, "sleep", uyku.append)
    r.karosuz_coz(vae)
    assert vae.decode("z") == "z" and vae.use_tiling is karolu
    assert len(uyku) == (2 if hata else 0)


def test_ses_bellek_siniri_butun_motorlardan_once(monkeypatch):
    torch = pytest.importorskip("torch")
    import otonom_tts
    pay = []
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "get_device_properties", lambda _: types.SimpleNamespace(total_memory=45 * 2 ** 30))
    monkeypatch.setattr(torch.cuda, "set_per_process_memory_fraction", pay.append)
    monkeypatch.delenv("MERT_SES_BELLEK_GB", raising=False)
    otonom_tts.bellek_siniri()
    monkeypatch.setenv("MERT_SES_BELLEK_GB", "9")
    otonom_tts.bellek_siniri()
    assert pay == [0.2]


def test_kapak_yuzleri_hicbir_hatada_kapagi_dusurmez(tmp_path, monkeypatch):
    """Yüz ölçümü süstür: cv2 yoksa öbür python denenir, takılırsa beklenmez, bozuk sonuç ya da beklenmeyen hata boş listeye döner."""
    monkeypatch.setattr(u, "GPU_PYTHONLARI", (sys.executable, os.path.realpath("/bin/sh")))
    cagri = []

    def kos(cevap):
        def calistir(cmd, sure, ortam):
            cagri.append(cmd[0])
            return cevap(Path(cmd[-1]), len(cagri))
        cagri.clear()
        return u.kapak_yuzleri("v.mp4", str(tmp_path), calistir)

    def yaz(metin):
        return lambda yol, _: (yol.write_text(metin), (0, "ok"))[1]
    assert kos(yaz("[[[0.5, 0.3, 0.2, 0.9, 1.0]], []]")) == [[[.5, .3, .2, .9, 1.0]], []] and len(cagri) == 1
    assert kos(lambda yol, n: (1, "No module named cv2") if n == 1 else yaz("[[]]")(yol, n)) == [[]] and len(cagri) == 2
    assert kos(lambda *_: (1, "TimeoutExpired: süre sınırı aşıldı")) == [] and len(cagri) == 1
    assert kos(yaz("bozuk")) == [] == kos(yaz('{"a": 1}'))
    assert kos(lambda *_: 1 / 0) == []


@FFMPEG
@pytest.mark.parametrize("w,h,bolum,kuyruk,kararir", [(180, 320, None, 0, False), (180, 320, 2, 0, True), (320, 180, None, 0, True),
                                                      (180, 320, None, .4, True)])
def test_short_basa_donerken_kararmaz(tmp_path, monkeypatch, w, h, bolum, kuyruk, kararir):
    """Tek başına duran Short sahne kesmesi gibi başa döner, sesi de kesilmez; dizi bölümü, yatay film ve bekletilen son kare siyaha kararır."""
    goruntu, out = str(tmp_path / "g.mp4"), str(tmp_path / "son.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=0x808080:s={w}x{h}:r=60:d=1", goruntu], check=True)

    def miks(satirlar, yer, ruh, kesmeler, ses, *oteki):
        assert oteki[-2] is not kararir                 # ses görüntüyle birlikte ya söner ya başa bağlanır
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(yer.sure), ses], check=True)
        return "miks"

    def calistir(cmd, *_):
        s = subprocess.run(cmd, capture_output=True, text=True)
        return s.returncode, s.stderr
    monkeypatch.setattr(oa, "miks_yaz", miks)
    k = u.Kurgu(*[None] * len(u.Kurgu._fields))._replace(klasor=str(tmp_path), goruntu=goruntu, prompt="a", parca=1, boyut=(w, h), imza="",
                                                       stil="klasik", bolum=bolum)
    yer, notlar = oa.Yerlesim([0], 1.0, 1.0, kuyruk, 1.0 + kuyruk), []
    assert u.kurgula(k, [], [], yer, None, out, calistir, notlar), notlar
    son = subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-0.05", "-i", out, "-vf", "scale=1:1", "-pix_fmt", "gray", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    assert (son[-1] < 40) == kararir and (kararir or son[-1] > 110), list(son)


@FFMPEG
def test_muzik_ya_da_altyazi_dusse_de_video_cikar(tmp_path, monkeypatch):
    """Süs hatası, bir saatte çizilmiş videoyu düşürmez: sözü kalır, nedeni notlarda yazar."""
    import muzik_kutuphanesi as mk
    goruntu, soz, out = (str(tmp_path / ad) for ad in ("g.mp4", "s.wav", "son.mp4"))
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=0x808080:s=180x320:r=60:d=4", goruntu], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(oa.SR), "-ac", "1", "-i", "-", soz], input=_soz(oa.SR, (.12, 0), (2, 1)).tobytes(), check=True)

    def calistir(cmd, *_):
        s = subprocess.run(cmd, capture_output=True, text=True)
        return s.returncode, s.stderr

    def dus(*_):
        raise ValueError("bozuk kayıt")
    monkeypatch.setattr(oa, "muzik_sec", dus)
    k = u.Kurgu(*[None] * len(u.Kurgu._fields))._replace(klasor=str(tmp_path), goruntu=goruntu, prompt="a", parca=1, boyut=(180, 320), imza="", stil="klasik",
                                                       ruh="sinematik", tohum=1, parcalar=[], muzik="")
    yer, notlar = oa.yerlesim_hesapla([0], [2.12], 4), []
    assert u.kurgula(k, [(0, soz, 2.12)], ["Bir iki üç"], yer, dus, out, calistir, notlar), notlar
    assert any("UYARI: müzik konamadı" in n for n in notlar) and any("UYARI: altyazı yazılamadı" in n for n in notlar)
    assert np.abs(mk.oku(out)).max() > .05 and not os.path.exists(out + ".srt")


@FFMPEG
def test_piksel_sanati_son_videoda_gercek_izgaraya_oturur(tmp_path):
    """Yumuşak gelen piksel görüntüsü: her kare tek renktir, altyazı ızgaraya girmez, gerçekçi videonun yolu değişmez."""
    piksel = "A fox. It runs. Animated 16-bit pixel art scene from a retro adventure game"
    assert [u.piksel_birimi(piksel, *u.hedef_boyut(c, True)) for c in ("720p", "1080p", "4k")] == [4, 5, 10]
    for w, h in (u.hedef_boyut(c, d) for c in ("720p", "1080p", "4k") for d in (True, False)):
        b = u.piksel_birimi(piksel, w, h)
        assert w % b == h % b == 0 and w // b % 2 == h // b % 2 == 0
    assert u.piksel_birimi("A man taps a pixelated screen. Real live-action film frame shot on 35mm.", 1080, 1920) == 0
    kaynak, ses, ass = str(tmp_path / "k.mp4"), str(tmp_path / "s.wav"), str(tmp_path / "a.ass")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=468x832:r=60:d=1.5,gblur=1", "-pix_fmt", "yuv420p", "-crf", "4", kaynak], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", "1", ses], check=True)
    yer = u.oa.Yerlesim(*[0] * len(u.oa.Yerlesim._fields))._replace(sure=1.5, kuyruk=0)

    def calistir(cmd, *_):
        r = subprocess.run(cmd, capture_output=True, text=True)
        return r.returncode, r.stderr

    sapma = {}
    for ad, gorunum, sozler in (("duz", "Real film.", []), ("piksel", piksel, []), ("yazili", piksel, [(0.0, 1.0, "deneme")])):
        u.altyazi_stili.yaz(sozler, 720, 1280, "", 1.0, ass)
        son = str(tmp_path / f"{ad}.mp4")
        tamam, cikti = u.son_kodla(kaynak, ses, ass, 720, 1280, yer, son, calistir, u.gorunum_suzgeci(gorunum, 720, 1280))
        assert tamam, cikti
        ham = subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.3", "-i", son, "-frames:v", "1", "-pix_fmt", "gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        kare = np.frombuffer(ham, np.uint8).reshape(320, 4, 180, 4).astype(float)
        sapma[ad] = kare.std(axis=(1, 3)).mean()
    assert sapma["piksel"] < 1.5 and sapma["duz"] > 2 * sapma["piksel"] and sapma["yazili"] > sapma["piksel"], sapma


@FFMPEG
def test_tek_tonlu_gorunumde_son_videoda_renk_kalmaz(tmp_path):
    """Renkli çizilmiş kare: siyah beyaz film gri çıkar, yeşil el oyunu dört ton olur; öteki görünümün rengi kalır."""
    tarzlar = {k: re.search(rf"^  {k}: .*gorsel: \"([^\"]+)\"", (KOK / "video/telegram/tarz.js").read_text(encoding="utf-8"), re.M)[1] for k in ("noir", "retro", "gameboy", "pixar")}
    kaynak = str(tmp_path / "k.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=468x832:r=30:d=0.2", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-crf", "4", kaynak], check=True)

    def kare(ad):
        suzgec = u.gorunum_suzgeci(f"A black and white cat. It runs. {tarzlar[ad]}.", 720, 1280)
        ham = subprocess.run(["ffmpeg", "-v", "error", "-i", kaynak, "-frames:v", "1", "-vf", f"{suzgec},scale=in_color_matrix=bt709,format=rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
        return np.frombuffer(ham, np.uint8).reshape(1280, 720, 3).astype(int)

    renk = {ad: np.ptp(kare(ad), axis=2).mean() for ad in ("noir", "retro", "pixar")}
    assert renk["noir"] < 3 and renk["retro"] < 3 and renk["pixar"] > 40, renk
    yesil = kare("gameboy")[2::4, 2::4].reshape(-1, 3)
    tonlar = np.array([(15, 56, 15), (48, 98, 48), (139, 160, 20), (190, 205, 60)])
    uzak = np.abs(yesil[:, None] - tonlar).max(2)
    assert np.percentile(uzak.min(1), 95) < 12 and len(set(uzak.argmin(1))) == 4, np.percentile(uzak.min(1), [50, 95, 99])
