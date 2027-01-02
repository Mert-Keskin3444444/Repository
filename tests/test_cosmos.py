"""Cosmos3: iki yarımda koşan ağ modelin kendi hattıyla aynı klibi verir; ağırlıklar bir kez ve eksiksiz iner; yarım kalan iş sürer."""
import json
import os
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


def _yap(hat, klipler):
    hat.hazirla(klipler)
    return hat.ciz([(n, k["tohum"], None) for n, k in enumerate(klipler)])


def test_iki_yarim_modelin_kendi_hattiyla_ayni_klibi_verir(model):
    import torch
    klipler = _klipler()
    gizli, asil = _asil(model, klipler)
    hat = cosmos.Hat(model, "cpu", torch.bfloat16)
    cizim = _yap(hat, klipler)
    for a, x, d in zip(asil, gizli, cizim):
        b = hat.coz(d)
        assert a.shape == b.shape and a.std() > 1 and np.array_equal(a, b) and torch.equal(x, d.get("latents"))
    baska = _asil(model, [{**klipler[0], "metin": klipler[1]["metin"]}])[0][0]
    assert not torch.equal(baska, gizli[0])                 # metin çizimi gerçekten etkiliyor: karşılaştırma boş değil


def test_klip_baska_tohumla_ve_baska_ilk_kareyle_yeniden_cizilir(model):
    """Kusurlu klip başka tohumla bir daha çizilir; süren klibin ilk karesi ancak önceki klip bitince belli olur. Metin yarımı ikisinde de yeniden koşmaz."""
    import torch
    klipler = _klipler()
    hat = cosmos.Hat(model, "cpu", torch.bfloat16)
    ilk = _yap(hat, klipler)
    hat.yarim.metni_isle = lambda: pytest.fail("metin yarımı yeniden koştu")
    (ayni,), (baska,) = hat.ciz([(0, klipler[0]["tohum"], None)]), hat.ciz([(0, 99, None)])
    assert torch.equal(ayni.get("latents"), ilk[0].get("latents")) and not torch.equal(baska.get("latents"), ilk[0].get("latents"))
    assert torch.equal(baska.get("latents"), _asil(model, [{**klipler[0], "tohum": 99}])[0][0])
    kare = klipler[0]["resim"].transpose(0)
    (suren,) = hat.ciz([(0, 7, kare)])
    assert torch.equal(suren.get("latents"), _asil(model, [{**klipler[0], "resim": kare}])[0][0])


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
    cizim = _yap(hat, _klipler()[:1])
    bastaki, sonra, cizimde = gorulen
    assert not bastaki & (metin | cizen) and sonra == bastaki == dolu() and cizimde == bastaki | cizen       # görüntüye açılırken iki yarım da kartta değil
    assert hat.coz(cizim[0]).shape == (9, 64, 32, 3)
    y.ag._run_decoder_stack = lambda *a: 1 / 0
    with pytest.raises(ZeroDivisionError):                  # çizim düşerse de kart boşalır: Kandinsky aynı karta sığar
        y.cizeni_yukle = lambda: y._yukle([a for i in range(3) for a in y._katman(i, False)])
        hat.ciz([(0, 7, None)])
    assert dolu() == bastaki


@pytest.mark.parametrize("sigan, akan", [(0, [0, 1, 2]), (1, [0, 1]), (2, [0, 1]), (3, [])])
def test_cizen_yarim_karta_sigmazsa_katmanlari_akar_klip_aynidir(model, sigan, akan):
    """A40'ta çizen yarımın sığan kadarı kartta kalır, kalanı her adımda arkadan gelir; görüntü bire bir aynıdır, kart hiçbir an taşmaz."""
    import torch
    klipler = _klipler()
    hat = cosmos.Hat(model, "cpu", torch.bfloat16)
    asil = _yap(hat, klipler)
    assert hat.yarim.akan == []                             # yer bolken hepsi kartta: H100'deki yol
    y, en_cok, yukle = hat.yarim, [0], hat.yarim._yukle
    boy = sum(cosmos._agirlik(y.yerler[a], a).nbytes for a in y._katman(0, False))
    y._bos = lambda: cosmos.CIZIM_PAYI + boy * sigan + 1
    y._yukle = lambda adlar, akis=None: (yukle(adlar, akis), en_cok.append(len({a.split(".")[1] for a, p in y.ag.named_parameters() if a.startswith("layers.") and p.device.type != "meta"})))
    cizim = hat.ciz([(n, k["tohum"], None) for n, k in enumerate(klipler)])
    assert all(torch.equal(x.get("latents"), z.get("latents")) for x, z in zip(cizim, asil))
    assert y.akan == akan and max(en_cok) <= max(3 - len(akan) + 2 * bool(akan), 1) and len(en_cok) == 2 + bool(akan) + len(akan) * 4 * 2     # dört adım, iki klip, bir fazla okuma
    assert all(p.device.type == "meta" for a, p in y.ag.named_parameters() if a.startswith("layers."))


def test_akan_katman_okunamazsa_cizim_durur_kart_bosalir(model):
    """Ağ diski çizimin ortasında koparsa yarım ağırlıkla çizilmez; kart boşalır, Kandinsky aynı karta sığar."""
    import torch
    hat = cosmos.Hat(model, "cpu", torch.bfloat16)
    hat.hazirla(_klipler()[:1])
    y, yukle = hat.yarim, hat.yarim._yukle
    sayac = []

    def kopan(adlar, akis=None):
        sayac.append(1)
        if len(sayac) == 6:
            raise OSError("disk koptu")
        yukle(adlar, akis)
    y._bos, y._yukle = lambda: 0, kopan
    with pytest.raises(OSError, match="disk koptu"):
        hat.ciz([(0, 7, None)])
    assert all(p.device.type == "meta" for a, p in y.ag.named_parameters() if a.startswith("layers."))


def test_inen_agirliklar_ucuz_kartta_sinanir(model, kurulum, monkeypatch, capsys):
    import torch
    from PIL import Image
    monkeypatch.setattr(cosmos, "KISA", 32)
    monkeypatch.setattr(cosmos, "UZUN", 64)
    assert cosmos.sina(hat=object()) == 1 and "ağırlıklar inmemiş" in capsys.readouterr().out
    Path(cosmos._isaret()).write_text(cosmos.SURUM)
    hat = cosmos.Hat(model, "cpu", torch.bfloat16)
    assert cosmos.sina(hat, 9) == 1 and "GEÇMEDİ: 9 kare" in capsys.readouterr().out        # rastgele ağırlık verilen kareyi çizemez
    yer = Path(cosmos.DENEY, "son")
    yer.mkdir(parents=True)
    Image.linear_gradient("L").resize((64, 32)).convert("RGB").save(yer / "00.png")
    (yer / "deneme.json").write_text(json.dumps([{"metin": "A boat.", "kare": str(yer / "00.png")}]))
    asil, kare = hat.coz, np.asarray(Image.open(yer / "00.png"))
    hat.coz = lambda d: np.stack([kare] * len(asil(d)))
    assert cosmos.sina(hat, 9) == 0 and "SINAMA geçti" in capsys.readouterr().out
    assert Image.open(Path(cosmos.DENEY, "sina.jpg")).size == (4 * 32, 16)


def test_agirliklar_onden_kullanim_sirasiyla_ve_sinirla_okunur(model, monkeypatch):
    hat = cosmos.Hat(model, "cpu")
    okunan, asil = [], cosmos._oku
    monkeypatch.setattr(cosmos, "OKUYAN", 1)
    monkeypatch.setattr(cosmos, "LOKMA", 1000)
    monkeypatch.setattr(cosmos, "_oku", lambda yol, b, hedef: (okunan.append((os.path.basename(yol), b, len(hedef))), asil(yol, b, hedef)))
    hat.yarim.onden_oku(10 ** 9)
    hepsi, boy = list(okunan), sum(n for *_, n in okunan)
    sira = [a for metin in (True, False) for i in range(3) for a in hat.yarim._katman(i, metin)]
    beklenen = []
    for a in sira:
        bas, bilgi = cosmos._baslik(hat.yarim.yerler[a])
        b, e = bilgi[a]["data_offsets"]
        beklenen += [(os.path.basename(hat.yarim.yerler[a]), bas + x, min(1000, e - x)) for x in range(b, e, 1000)]
    assert hepsi == beklenen                                # önce metin yarımı, kat kat; sonra çizen
    okunan.clear()
    hat.yarim.onden_oku(boy // 2)
    assert boy * 0.3 < sum(n for *_, n in okunan) <= boy // 2
    okunan.clear()
    hat.yarim._oku_dur.set()                                # ağırlıklar yüklenirken ön okuma diski paylaşmaz
    hat.yarim.onden_oku(10 ** 9)
    assert not okunan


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
def kurulum(tmp_path, monkeypatch):
    """Python hazır, ağırlıklar inmemiş, sayaç boş."""
    monkeypatch.setattr(cosmos, "DENEY", str(tmp_path / "deney"))
    monkeypatch.setattr(cosmos, "EV", str(tmp_path / "hf"))
    monkeypatch.setattr(cosmos.kandinsky, "python", lambda: sys.executable)
    monkeypatch.setattr(cosmos.kandinsky, "bol_yer", lambda: True)
    monkeypatch.setattr(cosmos.kandinsky, "kart_yeter", lambda: True)
    monkeypatch.delenv("MERT_COSMOS", raising=False)
    (tmp_path / "hf").mkdir()
    return types.SimpleNamespace(yer=tmp_path / "deney", hf=tmp_path / "hf", isaret=tmp_path / "hf" / ".cosmos_hazir")


def test_kurulum_bir_kez_kosar(kurulum, monkeypatch):
    komutlar = []

    def kos(komut, sure, ortam):
        komutlar.append((komut[2], ortam["HF_HUB_OFFLINE"], sure))
        kurulum.isaret.write_text(cosmos.SURUM)
        return 0
    assert not cosmos.hazir()
    monkeypatch.setenv("MERT_COSMOS", "0")
    assert cosmos.kur("7", kos) == 0 and not komutlar
    monkeypatch.delenv("MERT_COSMOS")
    assert cosmos.kur("7", kos) == 0 and komutlar == [("indir", "0", 2340)] and cosmos.hazir()
    assert cosmos.kur("7", kos) == 0 and len(komutlar) == 1
    monkeypatch.setenv("MERT_COSMOS", "0")
    assert not cosmos.hazir()
    monkeypatch.delenv("MERT_COSMOS")
    monkeypatch.setattr(cosmos.kandinsky, "bol_yer", lambda: False)     # A40: Cosmos yine çizer
    assert cosmos.hazir()
    monkeypatch.setattr(cosmos.kandinsky, "kart_yeter", lambda: False)
    assert not cosmos.hazir()


CEKIM = "Waist-up medium shot, handheld, following his final pull."
OLAY = "He pulls the boat onto the sand. His eyes stay on the boat."
KALAN = "The place never changes: everything stays. Real period film footage, handheld shot, natural light."
KADRAJ = "The framing never changes: the face and the chest stay in view from start to end."


@pytest.mark.parametrize("cekim, bakis", [
    (CEKIM, " The viewpoint keeps pace at the same distance: the subject stays the same size in the frame from start to end."),
    ("Medium wide shot, eye-level, gentle push-in, both of them in the frame.", " The viewpoint glides slowly and smoothly a little closer from start to end."),
    ("Close-up, static camera locked on a tripod.", " The viewpoint stays completely still from start to end."),
    ("Medium wide shot from the knees up.", "")])
def test_kamera_basa_alinir_baska_cumle_degismez(cekim, bakis):
    assert cosmos.kamera_basta(f"{OLAY} {cekim} {KADRAJ} {KALAN}") == f"{cekim}{bakis} {KADRAJ} {OLAY} {KALAN}"
    assert cosmos.kamera_basta(f"{OLAY} {KADRAJ} {KALAN}") == f"{OLAY} {KADRAJ} {KALAN}"           # kamera sözü yoksa metin aynı


@pytest.fixture
def denenecek(kurulum, tmp_path, monkeypatch):
    """Üç metinlik deneme listesi; biten videonun iki karesi saklı."""
    import otonom_yeniden
    monkeypatch.setattr(otonom_yeniden, "SAKLI", str(tmp_path / "kurgu"))
    monkeypatch.setattr(cosmos, "CIKTI", str(tmp_path))
    monkeypatch.setattr(cosmos, "DENEMELER", tmp_path / "liste.json")
    sakli = tmp_path / "kurgu" / "abcd1234"
    sakli.mkdir(parents=True)
    [(sakli / f"kare_{n}.png").write_bytes(bytes([n])) for n in range(2)]
    (sakli / "kareler.json").write_text(json.dumps({"kareler": ["kare_0.png", "kare_1.png"], "portreler": []}))
    cosmos.DENEMELER.write_text(json.dumps([{"ad": ad, "is": is_, "sahne": n, "tohum": 7 + n, "metin": f"{ad} {OLAY}"} for ad, is_, n in (
        ("yer", "abcd1234", 1), ("eski", "yok00000", 0), ("fazla", "abcd1234", 2), ("tempo", "abcd1234", 0))]))
    return kurulum


def test_denenecek_metinler_sakli_kareden_bir_kez_cizilir(denenecek, tmp_path, capsys):
    """Metin üretime alınmadan önce biten videonun karesiyle denenir; karesi silinmiş olan atlanır, liste değişmedikçe bir daha koşmaz."""
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg yok")
    komutlar = []

    def kos(komut, sure, ortam):
        komutlar.append(komut[2])
        if komut[2] == "indir":
            denenecek.isaret.write_text(cosmos.SURUM)
            return 0
        isler = json.loads(Path(komut[4]).read_text())
        assert sure == cosmos.DENEME_SN and os.path.exists(komut[-1]) and ortam["MERT_KLIP_DENETIMI"] == "0"       # ses bekletmez, kusurlu klip yeniden çizilmez
        assert [(i["metin"].split()[0], i["tohum"], Path(i["kare"]).read_bytes()) for i in isler] == [("yer", 8, b"\1"), ("tempo", 7, b"\0")]
        for i, renk in zip(isler, ("red", "blue")):
            subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color={renk}:s=36x64:r=24:d=0.25", i["yol"]], check=True)
        return 0
    assert cosmos.kur("7", kos) == 0 and komutlar == ["indir", "ciz"] and "eski denenmiyor" in (cikti := capsys.readouterr().out) and "fazla denenmiyor" in cikti
    video, = tmp_path.glob("otonom_kiyas_*_metin_720p60.mp4")
    kare = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    kare = np.frombuffer(kare, np.uint8).reshape(-1, 64, 36, 3)
    assert len(kare) == 12 and (kare[:6, :, :, 0] > 200).all() and (kare[6:, :, :, 2] > 200).all()          # listedeki sırayla
    assert not (denenecek.yer / "son").exists() and not list(tmp_path.glob("*.yarim*"))
    assert cosmos.kur("7", kos) == 0 and len(komutlar) == 2
    liste = json.loads(cosmos.DENEMELER.read_text())
    cosmos.DENEMELER.write_text(json.dumps(liste[1:2]))
    assert cosmos.kur("8", kos) == 0 and len(komutlar) == 2 and not cosmos._liste_ozeti()                   # hiçbirinin karesi yok: kart açılmaz, bir daha sorulmaz
    for bos in ("[]", "bozuk"):
        cosmos.DENEMELER.write_text(bos)
        assert cosmos.kur("9", kos) == 0 and len(komutlar) == 2


def test_deneme_sureye_sigmazsa_sonrakine_kalir_iki_kez_duserse_birakilir(denenecek, monkeypatch, capsys):
    komutlar, saat = [], [0.0]
    monkeypatch.setattr(cosmos.time, "monotonic", lambda: saat[0])

    def kos(komut, sure, ortam):
        komutlar.append(komut[2])
        saat[0] += 1500 if komut[2] == "indir" else 100
        denenecek.isaret.write_text(cosmos.SURUM)
        return int(komut[2] == "ciz" and len(komutlar) < 3)
    assert cosmos.kur("7", kos) == 0 and komutlar == ["indir"]
    assert cosmos.kur("8", kos) == 1 and komutlar == ["indir", "ciz"] and cosmos.hazir()
    assert cosmos.kur("9", kos) == 1 and "deneme videosu birleşmedi" in capsys.readouterr().out          # klip çıkmadı
    assert cosmos.kur("10", kos) == 0 and len(komutlar) == 3 and "2 kez düştü" in capsys.readouterr().out


def test_depodaki_deneme_listesi_gecerli():
    liste = json.loads(cosmos.DENEMELER.read_text(encoding="utf-8"))
    assert len(liste) <= 6 and all({"ad", "is", "sahne", "tohum", "metin"} == set(x) and "<AUDCAP>" in x["metin"] for x in liste)        # altı klip ~5 dakika


def test_kurulum_iki_kez_duserse_ucuncu_baslamaz(kurulum, capsys):
    komutlar = []
    for beklenen in (1, 1, 0):
        assert cosmos.kur("7", lambda komut, sure, ortam: komutlar.append(komut[2]) or 1) == beklenen
    assert komutlar == ["indir"] * 2 and "2 kez düştü" in capsys.readouterr().out


def test_diskte_yer_yoksa_kurulum_dusmus_sayilmaz(kurulum, monkeypatch):
    """Yer açılmasını Mert'in izni bekliyor: o güne kadarki koşular saniyeler sürer, izin gelince kurulum hâlâ denenebilmeli."""
    monkeypatch.setattr(cosmos, "indir", lambda: "diskte yer yok: 27 GB boş, 140 GB gerekli")
    monkeypatch.setattr(sys, "argv", ["cosmos.py", "indir"])
    for _ in range(4):
        assert cosmos.kur("7", lambda *a: cosmos.main()) == cosmos.YER_YOK
    assert cosmos.kur("7", lambda *a: 0) == 0 and cosmos._sayac()["dusen"] == 0 and cosmos._sayac()["sn"] < 60


def test_kurulumun_toplam_suresi_asilmaz(kurulum, monkeypatch, capsys):
    """Yarıda öldürülen koşu da sayılır: yoksa her denemenin podu 40 dakika fazladan açık kalırdı."""
    saat, sureler = [0.0], []
    monkeypatch.setattr(cosmos.time, "monotonic", lambda: saat[0])

    def oldurulen(komut, sure, ortam):
        sureler.append(sure)
        saat[0] += 1500
        raise KeyboardInterrupt
    for toplam in (1500, 3000, 4500):
        with pytest.raises(KeyboardInterrupt):
            cosmos.kur("7", oldurulen)
        assert cosmos._sayac()["sn"] == toplam
        cosmos._sayaci_yaz({"sn": toplam, "dusen": 0})
    assert sureler == [2340, 2340, 2340] and cosmos.SURE_SN < 2400      # daemon 40 dakikada öldürür
    with pytest.raises(KeyboardInterrupt):
        cosmos.kur("7", oldurulen)
    assert sureler[3:] == [900]
    cosmos._sayaci_yaz({"sn": 5300, "dusen": 0})
    assert cosmos.kur("7", oldurulen) == 0 and len(sureler) == 4 and "88 dakika" in capsys.readouterr().out
    (kurulum.yer / "kurulum").write_text("{yarım")          # ne harcandığı bilinmiyorsa harcanmaz
    assert cosmos.kur("7", oldurulen) == 0 and len(sureler) == 4


def test_sigkill_ile_oldurulen_kurulumun_suresi_dosyada_kalir(kurulum):
    kod = (f"import sys, time; sys.path[:0] = {[str(KOK / 'video'), str(KOK / 'video' / 'runpod')]!r}; import cosmos; cosmos.DENEY, cosmos.EV, cosmos.NABIZ_SN = {str(kurulum.yer)!r}, {str(kurulum.hf)!r}, 0.2\n"
           "cosmos.kandinsky.python = lambda: sys.executable\ncosmos.kur('7', lambda *a: time.sleep(60))")
    p = subprocess.Popen([sys.executable, "-c", kod])
    try:
        son = time.time() + 30
        while cosmos._sayac()["sn"] < 1.5 and time.time() < son:
            time.sleep(0.1)
    finally:
        p.kill()
        p.wait()
    assert 1.5 <= cosmos._sayac()["sn"] < 30


def test_agirliklar_yalniz_istenince_silinir(kurulum):
    kok, baska = Path(cosmos._depo()), kurulum.hf / "hub" / "models--baska"
    (kok / "snapshots" / cosmos.SURUM).mkdir(parents=True)
    baska.mkdir()
    kurulum.isaret.write_text(cosmos.SURUM)
    assert cosmos.kur("7", lambda *a: pytest.fail("koştu")) == 0 and kok.exists()
    assert cosmos.sil() == 0 and not kok.exists() and baska.exists() and not cosmos.hazir() and cosmos.sil() == 0


def test_adim_suresi_dolunca_durur(capfd):
    bas = time.time()
    assert cosmos._kos([sys.executable, "-c", "import time; time.sleep(60)", "indir"], 2, {}) == 1 and time.time() - bas < 30
    assert cosmos._kos(["/yok/python", "cosmos.py", "indir"], 2, {}) == 1
    assert cosmos._kos([sys.executable, "-c", "import os; print(os.getpgid(0), os.environ['X'])"], 30, {"X": "x"}) == 0
    assert f"{os.getpgid(0)} x" in capfd.readouterr().out               # aynı süreç grubu: daemon öldürünce geride süreç kalmaz


@pytest.fixture
def internet(model, kurulum, monkeypatch):
    """Ağırlıkların sunucusu: adres imzalı adrese yönlenir, her üçüncü parça yarıda kopar. Küçük dosyaları snapshot_download koyar."""
    import hashlib
    import http.server
    import threading
    sunulan, durum = Path(model) / "transformer", types.SimpleNamespace(n=0, kopan=0, inen=[], bozuk="", bos=400e9)
    dosyalar = sorted(sunulan.glob("*.safetensors"))
    liste = [{"path": f"transformer/{y.name}", "size": y.stat().st_size, "lfs": {"oid": hashlib.sha256(y.read_bytes()).hexdigest()}} for y in dosyalar]
    liste.append({"path": "transformer/config.json", "size": 5})

    class Sunucu(http.server.BaseHTTPRequestHandler):
        def _yaz(self, veri, kod=200):
            self.send_response(kod)
            self.send_header("Content-Length", str(len(veri)))
            self.end_headers()
            return veri

        def do_GET(self):
            on = f"/{cosmos.MODEL}/resolve/{cosmos.SURUM}/transformer/"
            if self.path == f"/api/models/{cosmos.MODEL}/tree/{cosmos.SURUM}/transformer":
                self.wfile.write(self._yaz(json.dumps(liste).encode()))
                return
            if self.path.startswith(on):
                self.send_response(302)
                self.send_header("Location", "/imzali/" + self.path.removeprefix(on))
                self.end_headers()
                return
            ad = self.path.removeprefix("/imzali/")
            veri = (sunulan / ad).read_bytes()
            if ad == durum.bozuk:
                veri = bytes(len(veri))
            b, e = map(int, self.headers["Range"].removeprefix("bytes=").split("-"))
            parca = self._yaz(veri[b:e + 1], 206)
            durum.n += 1
            if len(parca) > 1:
                durum.inen.append(ad)
                if durum.n % 3 == 0:
                    parca = parca[:len(parca) // 2]
                    durum.kopan += 1
            self.wfile.write(parca)

        def log_message(self, *a):
            pass

    def kucukler(model_, revision, allow_patterns, max_workers):
        assert not any(p.endswith(".safetensors") or p == "transformer/*" for p in allow_patterns)
        os.makedirs(os.path.join(cosmos._yer(), "transformer"), exist_ok=True)
        for y in sunulan.glob("*.json"):
            shutil.copy(y, os.path.join(cosmos._yer(), "transformer"))
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sunucu)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setitem(sys.modules, "huggingface_hub", types.SimpleNamespace(snapshot_download=kucukler))
    monkeypatch.setattr(cosmos, "UC", f"http://127.0.0.1:{s.server_port}")
    monkeypatch.setattr(cosmos, "LOKMA", 5000)
    monkeypatch.setattr(cosmos, "_adresler", {})
    monkeypatch.setattr(cosmos.time, "sleep", lambda sn: None)
    monkeypatch.setattr(cosmos.shutil, "disk_usage", lambda _: types.SimpleNamespace(free=durum.bos))
    durum.dosyalar, durum.yer = dosyalar, Path(cosmos._yer(), "transformer")
    yield durum
    s.shutdown()
    s.server_close()


def test_agirliklar_iner_kopan_baglanti_ve_yarim_inme_kaldigi_yerden_surer(kurulum, internet):
    ilk = internet.dosyalar[0]
    internet.bozuk = internet.dosyalar[-1].name
    with pytest.raises(RuntimeError, match="bozuk"):
        cosmos.indir()
    assert not kurulum.isaret.exists() and (internet.yer / ilk.name).read_bytes() == ilk.read_bytes()
    assert not (internet.yer / internet.bozuk).exists() and not list(internet.yer.glob("*.yarim"))
    internet.bozuk = ""
    internet.inen.clear()
    assert cosmos.indir() == "" and cosmos._indi() and set(internet.inen) == {internet.dosyalar[-1].name} and internet.kopan > 5
    assert all((internet.yer / y.name).read_bytes() == y.read_bytes() for y in internet.dosyalar)
    internet.inen.clear()
    assert cosmos.indir() == "" and not internet.inen


def test_diske_sigmazsa_yalniz_izinli_eski_model_silinir(kurulum, internet, monkeypatch, capsys):
    """Ağ diskinde 27 GB boş var (31 Aralık). İzinli model listede değilse hiçbir şey silinmez, hiçbir şey inmez."""
    eski, baska = (kurulum.hf / "hub" / ad for ad in ("models--A--eski", "models--A--baska"))
    [(y / "blobs").mkdir(parents=True) for y in (eski, baska)]
    monkeypatch.setattr(cosmos.shutil, "disk_usage", lambda _: types.SimpleNamespace(free=27e9 if eski.exists() else 145e9))
    monkeypatch.setattr(cosmos, "SILINIR", ())
    assert "27 GB boş" in cosmos.indir() and eski.exists() and baska.exists() and not internet.inen and not cosmos._indi()
    monkeypatch.setattr(cosmos, "SILINIR", ("A/eski",))
    assert cosmos.indir() == "" and cosmos._indi() and not eski.exists() and baska.exists()
    assert "A/eski silindi, 118 GB yer açıldı" in capsys.readouterr().out


def test_yer_varken_eski_model_silinmez(kurulum, internet, monkeypatch):
    eski = kurulum.hf / "hub" / "models--A--eski"
    eski.mkdir(parents=True)
    monkeypatch.setattr(cosmos, "SILINIR", ("A/eski",))
    assert cosmos.indir() == "" and eski.exists()


# --- üretim ---
@pytest.fixture
def uretim(model, tmp_path, monkeypatch):
    """Dört parça: ikincisi birincinin son karesinden sürer. Küçük model işlemcide; denetim yerine istenen tohumu yeniden çizdiren sahte."""
    import torch
    from PIL import Image
    import otonom_klip_denetimi
    for ad, deger in {"KARE": 9, "KISA": 32, "UZUN": 64}.items():
        monkeypatch.setattr(cosmos, ad, deger)
    isler = []
    for i in range(4):
        Image.fromarray(np.random.default_rng(i).integers(0, 255, (120, 70, 3), dtype=np.uint8)).save(tmp_path / f"{i}.png")
        isler.append({"metin": f"A man lifts axe {i}. <AUDCAP>wind<ENDAUDCAP>", "kare": None if i == 1 else str(tmp_path / f"{i}.png"), "tohum": i, "yol": str(tmp_path / f"{i}.mp4")})
    olay, kusurlu, duzgun = [], set(), {}              # duzgun: tohum -> ikinci çizime verilen metin

    class Denetim:
        notlar = ["parça 3/4 üretim sırasında yeniden çizildi (el), düzeldi"]

        def __init__(self, bildir, parca):
            assert parca == 4

        def en_iyi(self, ciz, tohum, ad, sirttan, metin, son=None):
            c = ciz(tohum)
            olay.append(ad)
            return ciz(tohum + 50, **({"metin": duzgun[tohum]} if tohum in duzgun else {})) if tohum in kusurlu else c

        def ozet(self):
            return "klip denetimi: 4 klibe bakıldı"
    monkeypatch.setattr(otonom_klip_denetimi, "Denetim", Denetim)
    monkeypatch.setattr(cosmos, "_gozu_birak", lambda: olay.append("göz"))
    hat = cosmos.Hat(model, "cpu", torch.bfloat16)
    asil = hat.ciz
    hat.ciz = lambda istekler, anlat: (olay.append([(n, t, r is not None) for n, t, r in istekler]), asil(istekler, anlat))[1]
    ciz = lambda **ek: cosmos.ciz(isler, hat, yer_bekle=lambda gb: olay.append(gb), **ek)
    return types.SimpleNamespace(isler=isler, olay=olay, kusurlu=kusurlu, duzgun=duzgun, ciz=ciz, hat=hat)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_parcalar_birlikte_suren_parca_sonraki_turda_cizilir(uretim, model, monkeypatch, capsys):
    from PIL import Image
    import otonom_render
    yazilan = {}
    asil = otonom_render.video_yaz
    monkeypatch.setattr(otonom_render, "video_yaz", lambda kareler, yol, fps: (yazilan.__setitem__(Path(yol).stem, kareler.copy()), asil(kareler, yol, fps))[1])
    uretim.kusurlu.add(2)
    ozet = uretim.ciz(karti_bekle=lambda: uretim.olay.append("ses bitti"))
    # Metinler ses okunurken hazırlanır; çizim ses bitince. Gören model her çizimden önce karttan iner
    assert uretim.olay == ["ses bitti", "göz", 70, [(0, 0, False), (2, 2, False), (3, 3, False)], "parça 1/4", "parça 3/4", "göz", 70, [(2, 52, False)], "parça 4/4",
                           "göz", 70, [(1, 1, True)], "parça 2/4"]
    assert "5 çizim, 2 tur" in ozet and "[klip_denetimi] NOT: klip denetimi: 4 klibe bakıldı" in capsys.readouterr().out
    # Süren parça birincinin yazılmayan son karesinden başlar; hepsi modelin kendi hattının çizdiğiyle aynıdır
    son = np.array(Image.open(uretim.isler[0]["yol"] + ".son.png"))
    girdi = lambda i, resim, tohum: {"metin": cosmos.metin_yap(uretim.isler[i]["metin"], 32, 64), "resim": resim, "w": 32, "h": 64, "kare": 9, "tohum": tohum}
    ac = lambda i: Image.open(uretim.isler[i]["kare"]).convert("RGB")
    asillar = _asil(model, [girdi(0, ac(0), 0), girdi(1, Image.fromarray(son), 1), girdi(2, ac(2), 52)])[1]
    assert np.array_equal(asillar[0][-1], son)
    for i, a in enumerate(asillar):
        assert np.array_equal(yazilan[str(i)], a[:-1])
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=width,height,nb_read_frames", "-of", "json", uretim.isler[3]["yol"]],
                                  capture_output=True, check=True).stdout)["streams"][0]
    assert (o["width"], o["height"], int(o["nb_read_frames"])) == (18, 32, 8)        # tam 9:16'ya kırpılır, fazladan çizilen son kare düşer


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_ikinci_cizim_bakacagi_yer_yazilmis_metinle_yapilir(uretim, model, monkeypatch):
    """Metinde bakacağı yer yokken tohumu değiştirmek yetmedi, iki çizim de kameraya baktı (1 Ocak, cy4ya4ut). Yeni metin baştan işlenir."""
    from PIL import Image
    import otonom_klip_denetimi
    import otonom_render
    yazilan, yeni = {}, uretim.isler[2]["metin"].replace(" <", " His face stays turned toward the axe. <")
    monkeypatch.setattr(otonom_render, "video_yaz", lambda kareler, yol, fps: yazilan.__setitem__(Path(yol).stem, kareler.copy()))
    monkeypatch.setattr(otonom_klip_denetimi, "bakisli_metin", lambda m: yeni if m == uretim.isler[2]["metin"] else m, raising=False)
    uretim.isler[1]["kare"] = uretim.isler[0]["kare"]
    uretim.kusurlu.add(2)
    uretim.duzgun[2] = yeni
    uretim.ciz()
    assert [o for o in uretim.olay if isinstance(o, list)] == [[(0, 0, False), (1, 1, False), (2, 2, False), (3, 3, False)], [(4, 52, False)]]
    asil = _asil(model, [{"metin": cosmos.metin_yap(yeni, 32, 64), "resim": Image.open(uretim.isler[2]["kare"]).convert("RGB"), "w": 32, "h": 64, "kare": 9, "tohum": 52}])[1][0]
    assert np.array_equal(yazilan["2"], asil[:-1])


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_yarim_kalan_is_kaldigi_yerden_surer(uretim):
    asil, uretim.hat.coz = uretim.hat.coz, lambda d: 1 / 0 if len([o for o in uretim.olay if str(o).startswith("parça")]) else asil(d)
    with pytest.raises(ZeroDivisionError):
        uretim.ciz()
    assert [os.path.isfile(i["yol"]) for i in uretim.isler] == [True, False, False, False]
    uretim.hat.coz = asil
    uretim.olay.clear()
    uretim.hat.yarim._bos = lambda: 0                       # A40: katmanlar akar, kaçının aktığı videonun notuna yazılır
    assert "1 tur, 3 katman akıyor (" in uretim.ciz() and [o for o in uretim.olay if isinstance(o, list)] == [[(0, 1, True), (1, 2, False), (2, 3, False)]]
    uretim.olay.clear()
    assert uretim.ciz() == "bütün parçalar hazırdı" and not uretim.olay


def test_goren_model_kapatilir_sonra_kendiliginden_acilir(monkeypatch):
    import otonom_klip_goz
    p = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    monkeypatch.setattr(otonom_klip_goz._GOZ, "surec", p)
    cosmos._gozu_birak()
    assert p.poll() is not None and otonom_klip_goz._GOZ.surec is None
    cosmos._gozu_birak()


def test_kart_dolu_kalirsa_cizim_baslamaz(monkeypatch):
    torch = pytest.importorskip("torch")
    bos = [20e9, 40e9, 75e9]
    monkeypatch.setattr(cosmos.time, "sleep", lambda sn: None)
    monkeypatch.setattr(torch.cuda, "mem_get_info", lambda: (bos.pop(0) if len(bos) > 1 else bos[0], 80e9))
    cosmos._karti_bekle(70)
    assert bos == [75e9]
    bos[:] = [20e9]
    with pytest.raises(RuntimeError, match="20 GB boş, 70 GB gerekli"):
        cosmos._karti_bekle(70, 0.05)
    bos[:] = [20e9, 42e9]
    monkeypatch.setattr(torch.cuda, "mem_get_info", lambda: (bos.pop(0) if len(bos) > 1 else bos[0], 48.3e9))       # A40: 70 GB hiç boşalmaz
    cosmos._karti_bekle(70, 0.05)


def test_program_acilirken_okur_is_gelmezse_cizmez(monkeypatch, tmp_path):
    olay, liste, basla = [], tmp_path / "l.json", tmp_path / "b"
    yarim = types.SimpleNamespace(onden_oku=lambda sinir: olay.append(("oku", sinir)))
    monkeypatch.setattr(cosmos, "Hat", lambda yer, cihaz: types.SimpleNamespace(yarim=yarim))
    monkeypatch.setattr(cosmos.kandinsky, "pod_bellegi", lambda: 100 << 30)
    monkeypatch.setattr(cosmos, "ciz", lambda isler, hat, karti_bekle: olay.append(isler) or "çizildi")
    basla.touch()
    assert cosmos.program(str(liste), "s", str(basla)) == "iş yok"
    liste.write_text("[1]")
    assert cosmos.program(str(liste), "s", str(basla)) == cosmos.program(str(liste), "s") == "çizildi"
    assert olay == [("oku", 55 << 30), ("oku", 55 << 30), [1], ("oku", 55 << 30), [1]]
