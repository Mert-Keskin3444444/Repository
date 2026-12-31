"""Cosmos3 denemesi: iki yarımda koşan ağ modelin kendi hattıyla aynı klibi verir; deneme videoyu düşürmez, bir kez koşar."""
import json
import os
import re
import shutil
import subprocess
import sys
import time
import types
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video" / "runpod")]
import cosmos  # noqa: E402

AG = {"hidden_size": 32, "head_dim": 16, "num_attention_heads": 4, "num_key_value_heads": 2, "intermediate_size": 48, "num_hidden_layers": 3, "vocab_size": 128,
      "rope_axes_dim": [4, 2, 2], "base_fps": 16, "patch_latent_dim": 192, "latent_channel": 48}
VAE = {"base_dim": 8, "decoder_base_dim": 8, "z_dim": 48, "num_res_blocks": 1, "is_residual": True, "patch_size": 2, "in_channels": 12, "out_channels": 12,
       "scale_factor_spatial": 16, "dim_mult": [1, 2, 4, 4], "temperal_downsample": [False, True, True], "latents_mean": [0.1] * 48, "latents_std": [0.5] * 48}
CIZELGE = {"stochastic_sampling": True, "shift": 1.0}


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    """Gerçek modelin dosya düzeninde, rastgele ağırlıklı küçük kopya."""
    torch, d = pytest.importorskip("torch"), pytest.importorskip("diffusers")
    if not hasattr(d, "Cosmos3DistilledModularPipeline"):
        pytest.skip("diffusers eski")
    from tokenizers import Regex, Tokenizer, models, pre_tokenizers
    from transformers import PreTrainedTokenizerFast
    yer = tmp_path_factory.mktemp("cosmos")
    torch.manual_seed(0)
    ag = d.Cosmos3OmniTransformer(**AG).to(torch.bfloat16)
    ag.time_embedder.float()
    for ad, p in ag.named_parameters():                     # metnin çizime etkisi küçük kopyada da görünsün
        if "norm" not in ad:
            p.data.mul_(3)
    ag.save_pretrained(yer / "transformer", max_shard_size="80KB")
    assert len(list((yer / "transformer").glob("*.safetensors"))) > 1
    d.AutoencoderKLWan(**VAE).save_pretrained(yer / "vae")
    d.FlowMatchEulerDiscreteScheduler(**CIZELGE).save_pretrained(yer / "scheduler")
    harfler = {c: i for i, c in enumerate(["?", "<|vision_start|>", "<|im_end|>", *map(chr, range(32, 127))])}
    t = Tokenizer(models.WordLevel(harfler, unk_token="?"))
    t.pre_tokenizer = pre_tokenizers.Split(Regex("."), "isolated")
    t = PreTrainedTokenizerFast(tokenizer_object=t, eos_token="<|im_end|>", unk_token="?", additional_special_tokens=["<|vision_start|>"])
    t.chat_template = "{% for m in messages %}{{ m['content'] }}{% endfor %}"
    t.save_pretrained(yer / "text_tokenizer")
    parca = lambda kitaplik, sinif, alt: [kitaplik, sinif, {"pretrained_model_name_or_path": str(yer), "subfolder": alt, "type_hint": [kitaplik, sinif], "variant": None}]
    (yer / "modular_model_index.json").write_text(json.dumps({
        "_blocks_class_name": "Cosmos3DistilledBlocks", "_class_name": "Cosmos3DistilledModularPipeline", "_diffusers_version": d.__version__,
        "is_distilled": True, "distilled_sigmas": [1.0, 0.9375, 0.8333333333333334, 0.625], "scheduler": parca("diffusers", "FlowMatchEulerDiscreteScheduler", "scheduler"),
        "text_tokenizer": parca("transformers", "PreTrainedTokenizerFast", "text_tokenizer"), "transformer": parca("diffusers", "Cosmos3OmniTransformer", "transformer"),
        "vae": parca("diffusers", "AutoencoderKLWan", "vae")}))
    return str(yer)


def _klipler():
    from PIL import Image
    r = np.random.default_rng(0)
    return [{"metin": cosmos.metin_yap(m, w, h, n), "resim": Image.fromarray(r.integers(0, 255, (h, w, 3), dtype=np.uint8)), "w": w, "h": h, "kare": n, "tohum": 7 + i}
            for i, (m, w, h, n) in enumerate([("A man lifts an axe.", 32, 64, 9), ("A dog runs along the wet pier.", 64, 32, 5)])]


def _asil(model, klipler):
    import torch
    from diffusers import Cosmos3DistilledModularPipeline
    hat = Cosmos3DistilledModularPipeline.from_pretrained(model, local_files_only=True)
    hat.load_components(torch_dtype=torch.bfloat16)
    hat.disable_safety_checker()
    cikti = [hat(prompt=k["metin"], image=k["resim"], num_frames=k["kare"], height=k["h"], width=k["w"], fps=24.0, add_resolution_template=False,
                 add_duration_template=False, generator=torch.Generator("cpu").manual_seed(k["tohum"]), output=["latents", "videos"], output_type="pt") for k in klipler]
    return [c["latents"] for c in cikti], [(c["videos"].float().permute(0, 2, 3, 1) * 255).round().clamp(0, 255).byte().numpy() for c in cikti]


def test_iki_yarim_modelin_kendi_hattiyla_ayni_klibi_verir(model):
    import torch
    klipler = _klipler()
    gizli, asil = _asil(model, klipler)
    hat = cosmos.Hat(model, "cpu", torch.bfloat16)
    adim, bizim = hat.hat.blocks.sub_blocks["decode"], []

    class Dinleyen:
        def __call__(self, hat, durum):
            bizim.append(durum.get("latents"))
            return adim(hat, durum)
    hat.hat.blocks.sub_blocks["decode"] = Dinleyen()
    biz = list(hat.ciz(klipler))
    for a, b, x, y in zip(asil, biz, gizli, bizim):
        assert a.shape == b.shape and a.std() > 1 and np.array_equal(a, b) and torch.equal(x, y)
    baska = _asil(model, [{**klipler[0], "metin": klipler[1]["metin"]}])[0][0]
    assert not torch.equal(baska, gizli[0])                 # metin çizimi gerçekten etkiliyor: karşılaştırma boş değil


def test_kartta_yalniz_o_asamanin_yarimi_durur(model):
    import torch
    hat = cosmos.Hat(model, "cpu", torch.bfloat16)
    y, adlar = hat.yarim, set(dict(hat.yarim.ag.named_parameters()))
    dolu = lambda: {a for a, p in y.ag.named_parameters() if p.device.type != "meta"}
    metin = {a for a in adlar if cosmos._METIN.search(a)}
    cizen = {a for a in adlar if a.startswith("layers.")} - metin
    boy = lambda grup: sum(p.numel() for a, p in y.ag.named_parameters() if a in grup)
    assert boy(metin) == boy(cizen) and all("add" in a or "moe_gen" in a for a in cizen) and not any("add" in a or "moe_gen" in a for a in metin)
    gorulen = []
    asil, asil2 = y.metni_isle, y.cizeni_yukle
    y.metni_isle = lambda: (gorulen.append(dolu()), asil(), gorulen.append(dolu()))
    y.cizeni_yukle = lambda: (asil2(), gorulen.append(dolu()))
    list(hat.ciz(_klipler()[:1]))
    bastaki, sonra, cizimde = gorulen
    assert not bastaki & (metin | cizen) and sonra == bastaki and cizimde == bastaki | cizen
    assert not dolu() and not y.kasa


def test_yarim_dosya_yakalanir(tmp_path):
    torch = pytest.importorskip("torch")
    from safetensors.torch import save_file
    yol, x = str(tmp_path / "a.safetensors"), {"a": torch.arange(12, dtype=torch.bfloat16).reshape(3, 4), "b": torch.rand(5)}
    save_file(x, yol)
    assert all(torch.equal(cosmos._agirlik(yol, ad), x[ad]) for ad in x)
    son = max(x, key=lambda ad: cosmos._baslik(yol)[1][ad]["data_offsets"][1])
    os.truncate(yol, os.path.getsize(yol) - 3)
    with pytest.raises(RuntimeError, match="yarım"):
        cosmos._agirlik(yol, son)


def test_metin_modelin_bicimine_doner():
    m = json.loads(cosmos.metin_yap("He lifts  the axe.\n <AUDCAP>Only the wind.<ENDAUDCAP>", 720, 1280))
    assert m == {"temporal_caption": "He lifts the axe.", "duration": "5s", "fps": 24.0, "resolution": {"H": 1280, "W": 720}, "aspect_ratio": "9,16"}
    assert json.loads(cosmos.metin_yap("x", 832, 480))["aspect_ratio"] == "16,9"


@pytest.fixture
def deney(tmp_path, monkeypatch):
    """Denemenin klasörü ve saklanmış son video; python hazır, ağırlıklar inmiş."""
    monkeypatch.setattr(cosmos, "DENEY", str(tmp_path / "deney"))
    monkeypatch.setattr(cosmos, "EV", str(tmp_path / "hf"))
    monkeypatch.setattr(cosmos, "CIKTI", str(tmp_path / "cikti"))
    (tmp_path / "cikti").mkdir()
    monkeypatch.setattr(cosmos.kandinsky, "python", lambda: sys.executable)
    monkeypatch.delenv("MERT_COSMOS", raising=False)
    (tmp_path / "hf").mkdir()
    (tmp_path / "hf" / ".cosmos_hazir").write_text(cosmos.SURUM)
    isler = []
    for i in range(6):
        for ek in ("png", "mp4"):
            (tmp_path / f"{i}.{ek}").write_bytes(b"%d" % i)
        isler.append({"metin": f"m{i}", "kare": None if i == 1 else str(tmp_path / f"{i}.png"), "tohum": i, "yol": str(tmp_path / f"{i}.mp4"), **({"ses": "s"} if i == 2 else {})})
    return types.SimpleNamespace(yer=tmp_path / "deney", cikti=tmp_path / "cikti", hf=tmp_path / "hf", isler=isler)


def test_son_videonun_klipleri_ayrilir(deney):
    cosmos.sakla(deney.isler[:1])
    cosmos.sakla(deney.isler)                               # yeni video öncekinin yerine geçer
    x = json.loads((deney.yer / "son" / "isler.json").read_text())
    assert [i["metin"] for i in x] == ["m0", "m3", "m4", "m5"]      # süren parçanın karesi yok, konuşanı başka model çizdi
    assert [Path(i["klip"]).read_bytes() for i in x] == [b"0", b"3", b"4", b"5"] and all(Path(i["kare"]).is_file() for i in x)
    cosmos.sakla([{"kare": "/yok.png", "yol": "/yok.mp4", "metin": "", "tohum": 1}])       # eksik dosya videoyu düşürmez


def test_deneme_bir_kez_kosar(deney, monkeypatch):
    komutlar, sonuc = [], 1

    def kos(komut, sure, ortam):
        komutlar.append((komut[2], ortam["HF_HUB_OFFLINE"]))
        return sonuc
    assert cosmos.yan_yana("7", kos) == 0 and not komutlar              # saklanan klip yok
    cosmos.sakla(deney.isler)
    (deney.hf / ".cosmos_hazir").unlink()
    assert cosmos.yan_yana("7", kos) == 1 and komutlar == [("indir", "0")]
    (deney.hf / ".cosmos_hazir").write_text(cosmos.SURUM)               # başka adım düşerse sayaç baştan başlar
    komutlar.clear()
    assert cosmos.yan_yana("7", kos) == 1 and komutlar == [("ciz", "1")]
    monkeypatch.setenv("MERT_COSMOS", "0")
    assert cosmos.yan_yana("7", kos) == 0 and len(komutlar) == 1
    monkeypatch.delenv("MERT_COSMOS")
    sonuc = 0
    assert cosmos.yan_yana("7", kos) == 0 and len(komutlar) == 2
    assert cosmos.yan_yana("7", kos) == 0 and len(komutlar) == 2        # çizildi, bir daha pod süresi harcamaz


def test_inme_uzun_surerse_cizim_sonraki_denemeye_kalir(deney, monkeypatch, capsys):
    saat, komutlar = [0.0], []
    monkeypatch.setattr(cosmos.time, "monotonic", lambda: saat[0])

    def kos(komut, sure, ortam):
        komutlar.append((komut[2], sure))
        saat[0] += inme
        if komut[2] == "indir":
            (deney.hf / ".cosmos_hazir").write_text(cosmos.SURUM)
        return 0
    cosmos.sakla(deney.isler)
    (deney.hf / ".cosmos_hazir").unlink()
    inme = 1300
    assert cosmos.yan_yana("7", kos) == 0 and [k for k, _ in komutlar] == ["indir"] and "sonraki denemede" in capsys.readouterr().out
    assert not (deney.yer / "bitti").exists()
    komutlar.clear()
    (deney.hf / ".cosmos_hazir").unlink()
    inme = 900
    assert cosmos.yan_yana("7", kos) == 0 and komutlar == [("indir", 2300), ("ciz", 1400)]        # tavandan 1300 sn düştü
    assert (deney.yer / "bitti").exists() and cosmos.SURE_SN < 2400     # daemon 40 dakikada öldürür


@pytest.mark.parametrize("adim", ["indir", "ciz"])
def test_ayni_adim_iki_kez_duserse_ucuncu_baslamaz(deney, adim):
    komutlar = []
    cosmos.sakla(deney.isler)
    if adim == "indir":
        (deney.hf / ".cosmos_hazir").unlink()
    for beklenen in (1, 1, 0):
        assert cosmos.yan_yana("7", lambda komut, sure, ortam: komutlar.append(komut[2]) or 1) == beklenen
    assert komutlar == [adim] * 2 and "2 kez düştü" in (deney.yer / "bitti").read_text()


def test_toplam_sure_tavani_asilmaz(deney, monkeypatch, capsys):
    """Yarıda öldürülen koşu da sayılır: yoksa her denemenin podu 40 dakika fazladan açık kalırdı."""
    saat, sureler = [0.0], []
    monkeypatch.setattr(cosmos.time, "monotonic", lambda: saat[0])

    def oldurulen(komut, sure, ortam):
        sureler.append(sure)
        saat[0] += 1500
        raise KeyboardInterrupt
    cosmos.sakla(deney.isler)
    (deney.yer / "sure").write_text(json.dumps({"sn": 1000}))
    with pytest.raises(KeyboardInterrupt):
        cosmos.yan_yana("7", oldurulen)
    assert sureler == [2340] and cosmos._sayac()["sn"] > 1000
    (deney.yer / "sure").write_text(json.dumps({"sn": 2500}))
    assert cosmos.yan_yana("7", oldurulen) == 0 and len(sureler) == 1 and "42 dakika harcandı" in (deney.yer / "bitti").read_text()
    (deney.yer / "bitti").unlink()
    (deney.yer / "sure").write_text("{yarım")                           # ne harcandığı bilinmiyorsa harcanmaz
    assert cosmos.yan_yana("7", oldurulen) == 0 and len(sureler) == 1


def test_sigkill_ile_oldurulen_kosunun_suresi_dosyada_kalir(deney):
    cosmos.sakla(deney.isler)
    kod = (f"import sys, time; sys.path[:0] = {[str(KOK / 'video'), str(KOK / 'video' / 'runpod')]!r}; import cosmos; cosmos.DENEY, cosmos.EV, cosmos.NABIZ_SN = {str(deney.yer)!r}, {str(deney.hf)!r}, 0.2\n"
           "cosmos.kandinsky.python = lambda: sys.executable\ncosmos.yan_yana('7', lambda *a: time.sleep(60))")
    p = subprocess.Popen([sys.executable, "-c", kod])
    try:
        son = time.time() + 30
        while cosmos._sayac()["sn"] < 1.5 and time.time() < son:
            time.sleep(0.1)
    finally:
        p.kill()
        p.wait()
    assert 1.5 <= cosmos._sayac()["sn"] < 30 and not (deney.yer / "bitti").exists()


def test_secilmezse_agirliklar_silinir_kendiliginden_silinmez(deney, monkeypatch):
    kok = deney.hf / "hub" / ("models--" + cosmos.MODEL.replace("/", "--"))
    (kok / "snapshots" / cosmos.SURUM).mkdir(parents=True)
    (kok / "blobs").mkdir()
    (kok / "blobs" / "a").write_bytes(b"x")
    baska = deney.hf / "hub" / "models--baska"
    baska.mkdir()
    cosmos.sakla(deney.isler)
    assert cosmos.yan_yana("7", lambda *a: 0) == 0 and kok.exists()
    monkeypatch.setattr(cosmos, "VAZGECILDI", True)
    assert cosmos.yan_yana("7", lambda *a: pytest.fail("koştu")) == 0
    assert not kok.exists() and baska.exists() and not (deney.hf / ".cosmos_hazir").exists() and not cosmos.acik()
    assert cosmos.yan_yana("7") == 0                                    # ikinci kez silecek bir şey yok


def test_adim_suresi_dolunca_durur(tmp_path, capfd):
    bas = time.time()
    assert cosmos._kos([sys.executable, "-c", "import time; time.sleep(60)", "ciz"], 2, {}) == 1 and time.time() - bas < 30
    assert cosmos._kos(["/yok/python", "cosmos.py", "ciz"], 2, {}) == 1
    assert cosmos._kos([sys.executable, "-c", "import os; print(os.getpgid(0), os.environ['X'])"], 30, {"X": "x"}) == 0
    assert f"{os.getpgid(0)} x" in capfd.readouterr().out               # aynı süreç grubu: daemon öldürünce kart tutan süreç kalmaz


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_ayrilan_klipler_iki_boyda_cizilir_ve_arsive_uc_dosya_duser(model, deney, monkeypatch):
    from PIL import Image
    ad, degerler = lambda y: re.sub(r"\d{6,}", "Z", y.name), {"KARE": 9, "CIHAZ": "cpu", "_yer": lambda: model, "_karti_bekle": lambda gb: None}
    [monkeypatch.setattr(cosmos, a, d) for a, d in degerler.items()]
    klasor = deney.yer / "son"
    klasor.mkdir(parents=True)
    isler = []
    for i in range(2):
        Image.fromarray(np.random.default_rng(i).integers(0, 255, (120, 70, 3), dtype=np.uint8)).save(klasor / f"{i}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=36x64:r=24", "-frames:v", "8", str(klasor / f"k{i}.mp4")], check=True)
        isler.append({"metin": f"A man lifts axe {i}.", "kare": str(klasor / f"{i}.png"), "tohum": i, "klip": str(klasor / f"k{i}.mp4")})
    (klasor / "isler.json").write_text(json.dumps(isler))
    yollar = [Path(y) for y in cosmos.dene(str(klasor), ["32x64", "64x128"])]
    assert [ad(y) for y in yollar] == [f"otonom_kiyas_Z_{x}_720p60.mp4" for x in ("kandinsky", "cosmos32", "cosmos64")]
    assert sorted(deney.cikti.iterdir()) == sorted(yollar)              # yarım dosya kalmadı
    for y, w in zip(yollar, (36, 32, 64)):
        o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=width,nb_read_frames", "-of", "json", str(y)],
                                      capture_output=True, check=True).stdout)["streams"][0]
        assert int(o["nb_read_frames"]) == 16 and 0 < o["width"] <= w


def test_diske_sigmazsa_yalniz_kucuk_dosyalar_iner(deney, monkeypatch, capsys):
    """Ağ diskinde 30 GB boş kaldı (31 Aralık): iki yarım internetten doğrudan karta okunur, diske yazılmaz."""
    inen, komutlar = [], []
    (deney.hf / ".cosmos_hazir").unlink()
    monkeypatch.setitem(sys.modules, "huggingface_hub", types.SimpleNamespace(snapshot_download=lambda *a, allow_patterns, **k: inen.append(allow_patterns)))
    monkeypatch.setattr(cosmos.shutil, "disk_usage", lambda _: types.SimpleNamespace(free=30e9))
    assert cosmos.indir() == "" and not cosmos._indi() and "30 GB boş" in capsys.readouterr().out
    assert "transformer/*.json" in inen[0] and "transformer/*" not in inen[0] and "vae/*" in inen[0]
    monkeypatch.setattr(cosmos.shutil, "disk_usage", lambda _: types.SimpleNamespace(free=6e9))
    assert "6 GB boş" in cosmos.indir() and len(inen) == 1
    cosmos.sakla(deney.isler)
    assert cosmos.yan_yana("7", lambda komut, sure, ortam: komutlar.append(komut[2:]) or 0) == 0
    assert [k[0] for k in komutlar] == ["indir", "ciz"] and 2300 < float(komutlar[1][komutlar[1].index("--sure") + 1]) <= cosmos.SURE_SN


@pytest.fixture
def internet(model, tmp_path, monkeypatch):
    """Ağırlık dosyaları yalnız bir sunucuda: adres imzalı adrese yönlenir, her üçüncü parça yarıda kopar."""
    import http.server
    import threading
    sunulan, sayac = Path(model) / "transformer", {"n": 0, "kopan": 0}
    yer = tmp_path / "snapshots"
    shutil.copytree(model, yer)
    [y.unlink() for y in (yer / "transformer").glob("*.safetensors")]

    class Sunucu(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            on = f"/{cosmos.MODEL}/resolve/{cosmos.SURUM}/transformer/"
            if self.path.startswith(on):
                self.send_response(302)
                self.send_header("Location", "/imzali/" + self.path.removeprefix(on))
                self.end_headers()
                return
            veri = (sunulan / self.path.removeprefix("/imzali/")).read_bytes()
            b, e = map(int, self.headers["Range"].removeprefix("bytes=").split("-"))
            parca = veri[b:e + 1]
            self.send_response(206)
            self.send_header("Content-Length", str(len(parca)))
            self.end_headers()
            sayac["n"] += 1
            if len(parca) > 1 and sayac["n"] % 3 == 0:
                parca = parca[:len(parca) // 2]
                sayac["kopan"] += 1
            self.wfile.write(parca)

        def log_message(self, *a):
            pass
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sunucu)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setattr(cosmos, "UC", f"http://127.0.0.1:{s.server_port}")
    monkeypatch.setattr(cosmos, "LOKMA", 5000)
    monkeypatch.setattr(cosmos, "_yer", lambda: str(yer))
    monkeypatch.setattr(cosmos.time, "sleep", lambda sn: None)
    monkeypatch.setattr(cosmos, "_adresler", {})
    yield types.SimpleNamespace(yer=str(yer), sayac=sayac)
    s.shutdown()


def test_internetten_okunan_agirlikla_da_ayni_klip_cikar(model, internet):
    import torch
    assert not list(Path(internet.yer, "transformer").glob("*.safetensors"))
    asil, uzak = (list(cosmos.Hat(y, "cpu", torch.bfloat16).ciz(_klipler())) for y in (model, internet.yer))
    assert all(np.array_equal(a, b) for a, b in zip(asil, uzak)) and internet.sayac["kopan"] > 5
    assert not list(Path(internet.yer, "transformer").glob("*.safetensors"))       # diske yazılmadı


def test_ag_yavassa_bastan_vazgecilir(deney, internet, monkeypatch):
    klasor = deney.yer / "son"
    klasor.mkdir(parents=True)
    (klasor / "isler.json").write_text("[]")
    monkeypatch.setattr(cosmos, "ag_hizi", lambda yol: 0.05)
    with pytest.raises(RuntimeError, match="ağ yavaş"):
        cosmos.dene(str(klasor), ["32x64"], 2300)
    monkeypatch.undo()


def test_sure_dolarken_kalan_klip_cizilmez(model):
    import torch
    sorulan = []
    cikan = list(cosmos.Hat(model, "cpu", torch.bfloat16).ciz(_klipler(), yeter=lambda: sorulan.append(1) or True))
    assert len(cikan) == 1 and len(sorulan) == 1                        # ilk klip her durumda çizilir


def test_diskte_ne_oldugu_gunluge_yazilir(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(cosmos.subprocess, "run", lambda komut, **k: types.SimpleNamespace(stdout=b"21G\t/workspace/hf/hub\n600G\t/workspace\n"))
    cosmos._diskte_ne_var()
    assert capsys.readouterr().out == "[disk] 600G toplam | 21G hf/hub\n"

    def dolan(komut, **k):
        raise subprocess.TimeoutExpired(komut, 1, output=b"21G\t/workspace/hf/hub\n")
    monkeypatch.setattr(cosmos.subprocess, "run", dolan)
    cosmos._diskte_ne_var()
    assert capsys.readouterr().out == "[disk] 21G hf/hub\n"


@pytest.mark.parametrize("bozuk", [False, True])
def test_bozuk_inen_dosya_kullanilmaz(deney, monkeypatch, bozuk):
    import hashlib
    (deney.hf / ".cosmos_hazir").unlink()
    depo, yer = deney.hf / "depo", deney.hf / "yer"
    depo.mkdir(), yer.mkdir()
    asil = depo / hashlib.sha256(b"agirlik").hexdigest()
    asil.write_bytes(b"agirli" if bozuk else b"agirlik")
    (yer / "a.safetensors").symlink_to(asil)
    monkeypatch.setitem(sys.modules, "huggingface_hub", types.SimpleNamespace(snapshot_download=lambda *a, **k: str(yer)))
    monkeypatch.setattr(cosmos.shutil, "disk_usage", lambda _: types.SimpleNamespace(free=400e9))
    assert bool(cosmos.indir()) == bozuk and cosmos._indi() != bozuk and asil.exists() != bozuk
