"""NAG (Normalized Attention Guidance) birim testleri.

Tüm testler mock tabanlıdır — gerçek GPU, model veya CUDA gerektirmez.
Doğrulanan kurallar:
  1. NAG, sage_ac'dan ÖNCE kurulmalıdır (sıra kilidi).
  2. NAG_ACIK=False (varsayılan) iken işlemci çıktısı birebir aynıdır.
  3. NAG_ACIK=True iken dispatch_attention_fn kullanılır, F.sdpa DEĞİL.
  4. set_attention_backend NAG işlemcisine ulaşır (sage uyumu).
  5. NAG kapalıyken nag_kur hiçbir işlemciyi değiştirmez.
"""
import ast
import os
import pathlib
import sys
import types
import unittest.mock as mock

import pytest

_REPO = pathlib.Path(__file__).parent.parent
_VIDEO = _REPO / "video"


def _nag_ns(monkeypatch=None):
    """hizlandir.py'nin NAG bölümünü + bağımlılıklarını exec eder."""
    src = (_VIDEO / "hizlandir.py").read_text()
    # _parcalar fonksiyonu NAG kodunun bağımlılığıdır
    parcalar_start = src.index("def _parcalar(")
    parcalar_end = src.index("\n\n", parcalar_start) + 1
    nag_start = src.index("NAG_ALPHA =")
    nag_end = src.index("\n# ----" + "-" * 60 + "-- dikkat")
    kod = src[parcalar_start:parcalar_end] + "\n" + src[nag_start:nag_end]
    ns = {"os": os, "contextlib": __import__("contextlib"), "torch": sys.modules.get("torch")}
    exec(compile(kod, "hizlandir_nag.py", "exec"), ns)
    return ns


# ───────────────────────────── stub torch / diffusers ──────────────────────────
@pytest.fixture(autouse=True)
def _stub_torch(monkeypatch):
    """GPU'suz ortamda torch stub'ı."""
    try:
        import torch  # noqa: F401
    except ImportError:
        pass
    if "torch" not in sys.modules:
        stub = types.ModuleType("torch")
        stub.cuda = types.SimpleNamespace(
            is_available=lambda: False,
            get_device_properties=lambda x: types.SimpleNamespace(total_memory=0),
            empty_cache=lambda: None,
            memory_allocated=lambda: 0,
        )
        stub.device = type("device", (), {"__init__": lambda s, *a: None})
        stub.no_grad = lambda: mock.MagicMock(__enter__=lambda s: s, __exit__=lambda *a: None)
        stub.Tensor = type("Tensor", (), {})
        stub.nn = types.ModuleType("torch.nn")
        stub.nn.Module = type("Module", (), {})
        stub.nn.functional = types.ModuleType("torch.nn.functional")
        stub.nn.functional.scaled_dot_product_attention = lambda *a, **kw: None
        stub.__version__ = "2.5.0"
        stub.bfloat16 = "bfloat16"
        stub.float32 = "float32"
        stub.float16 = "float16"
        monkeypatch.setitem(sys.modules, "torch", stub)
        monkeypatch.setitem(sys.modules, "torch.nn", stub.nn)
        monkeypatch.setitem(sys.modules, "torch.nn.functional", stub.nn.functional)


# ───────────────────────────── TEST 1: Sıra kilidi ────────────────────────────
def test_model_loader_nag_sage_sirasi():
    """model_loader.py'de nag_kur, sage_ac'dan ÖNCE çağrılmalıdır (her iki yolda da)."""
    src = (_REPO / "video" / "runpod" / "model_loader.py").read_text()
    tree = ast.parse(src)

    for func in ast.walk(tree):
        if not isinstance(func, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        cagrilar = []
        for node in ast.walk(func):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                ad = node.func.attr
                if ad in ("nag_kur", "sage_ac"):
                    cagrilar.append((ad, node.lineno))
        if not cagrilar:
            continue
        nag_satirlar = [s for ad, s in cagrilar if ad == "nag_kur"]
        sage_satirlar = [s for ad, s in cagrilar if ad == "sage_ac"]
        for n in nag_satirlar:
            for s in sage_satirlar:
                assert n < s, (
                    f"{func.name}: nag_kur (satır {n}) sage_ac'dan (satır {s}) SONRA çağrılıyor — "
                    f"NAG, Sage'den ÖNCE kurulmalıdır"
                )


def test_app_nag_sage_sirasi():
    """app.py'de nag_kur, sage_ac'dan ÖNCE çağrılmalıdır."""
    src = (_REPO / "video" / "runpod" / "app.py").read_text()
    tree = ast.parse(src)

    nag_satirlar = []
    sage_satirlar = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            if node.func.attr == "nag_kur":
                nag_satirlar.append(node.lineno)
            elif node.func.attr == "sage_ac":
                sage_satirlar.append(node.lineno)

    assert nag_satirlar, "app.py'de nag_kur çağrısı bulunamadı"
    assert sage_satirlar, "app.py'de sage_ac çağrısı bulunamadı"
    assert min(nag_satirlar) < min(sage_satirlar), (
        f"app.py: nag_kur (satır {min(nag_satirlar)}) sage_ac'dan (satır {min(sage_satirlar)}) SONRA"
    )


def test_generate_nag_sage_sirasi():
    """generate.py'de nag_kur, sage_ac'dan ÖNCE çağrılmalıdır."""
    src = (_REPO / "video" / "generate.py").read_text()
    tree = ast.parse(src)

    for func in ast.walk(tree):
        if not isinstance(func, ast.FunctionDef) or func.name != "apply_speedups":
            continue
        cagrilar = []
        for node in ast.walk(func):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                ad = node.func.attr
                if ad in ("nag_kur", "sage_ac"):
                    cagrilar.append((ad, node.lineno))
        assert any(ad == "nag_kur" for ad, _ in cagrilar), "apply_speedups'ta nag_kur yok"
        nag_s = min(s for ad, s in cagrilar if ad == "nag_kur")
        sage_s = min(s for ad, s in cagrilar if ad == "sage_ac")
        assert nag_s < sage_s


# ───────────────────────────── TEST 2: Flag kapalı → bit-identical ───────────
def test_nag_kapali_islemci_degismez(monkeypatch):
    """NAG_ACIK ayarlanmamışken nag_kur hiçbir işlemciyi değiştirmez."""
    monkeypatch.delenv("NAG_ACIK", raising=False)
    ns = _nag_ns()

    assert ns["nag_acik_mi"]() is False

    sahte_processor = mock.MagicMock()
    sahte_attn2 = mock.MagicMock()
    sahte_attn2.processor = sahte_processor
    sahte_blok = mock.MagicMock()
    sahte_blok.attn2 = sahte_attn2
    sahte_transformer = mock.MagicMock()
    sahte_transformer.blocks = [sahte_blok]

    sahte_pipe = mock.MagicMock()
    sahte_pipe.transformer = sahte_transformer
    sahte_pipe.transformer_2 = None

    sonuc = ns["nag_kur"](sahte_pipe)
    assert sonuc is False
    assert sahte_pipe._nag_kurulu is False
    sahte_attn2.set_processor.assert_not_called()


# ───────────────────────────── TEST 3: Flag açık → işlemci takılır ────────────
def test_nag_acik_islemci_takilir(monkeypatch):
    """NAG_ACIK=1 iken nag_kur tüm attn2 katmanlarına NAGAttnProcessor takar."""
    monkeypatch.setenv("NAG_ACIK", "1")
    ns = _nag_ns()

    assert ns["nag_acik_mi"]() is True

    sahte_processor = mock.MagicMock()
    sahte_processor._attention_backend = None
    sahte_processor._parallel_config = None
    sahte_attn2 = mock.MagicMock()
    sahte_attn2.processor = sahte_processor

    sahte_blok = mock.MagicMock()
    sahte_blok.attn2 = sahte_attn2
    sahte_transformer = mock.MagicMock()
    sahte_transformer.blocks = [sahte_blok, mock.MagicMock(attn2=mock.MagicMock(processor=mock.MagicMock(_attention_backend=None, _parallel_config=None)))]

    sahte_pipe = mock.MagicMock()
    sahte_pipe.transformer = sahte_transformer
    sahte_pipe.transformer_2 = None

    sonuc = ns["nag_kur"](sahte_pipe)
    assert sonuc is True
    assert sahte_pipe._nag_kurulu is True
    assert sahte_attn2.set_processor.call_count == 1
    takilmis = sahte_attn2.set_processor.call_args[0][0]
    assert type(takilmis).__name__ == "NAGAttnProcessor"
    assert takilmis._asil is sahte_processor


# ───────────────────────────── TEST 4: Backend propagation ───────────────────
def test_nag_backend_senkron(monkeypatch):
    """NAGAttnProcessor çağrıldığında _attention_backend iç işlemciye senkronlanır."""
    monkeypatch.setenv("NAG_ACIK", "1")
    ns = _nag_ns()

    NAGAttnProcessor = ns["NAGAttnProcessor"]
    asil = mock.MagicMock()
    asil._attention_backend = None
    asil._parallel_config = None
    asil.return_value = "cikti"

    nag = NAGAttnProcessor(asil, alpha=3.0)
    nag._attention_backend = "sage"
    nag._parallel_config = "test_config"

    sahte_attn = mock.MagicMock()
    nag(sahte_attn, "hidden", encoder_hidden_states=None)

    assert asil._attention_backend == "sage"
    assert asil._parallel_config == "test_config"


# ───────────────────────────── TEST 5: dispatch_attention_fn kullanımı ────────
def test_nag_dispatch_attention_fn_kullanir():
    """NAGAttnProcessor, F.sdpa yerine dispatch_attention_fn çağırır
    (WanAttnProcessor'ı sarmaladığı için dolaylı olarak)."""
    src = (_VIDEO / "hizlandir.py").read_text()
    assert "F.scaled_dot_product_attention" not in src.split("# --- NAG")[0] if "# --- NAG" in src else True

    kaynak = src[src.index("class NAGAttnProcessor"):src.index("\ndef nag_kur")]
    assert "F.scaled_dot_product_attention" not in kaynak
    assert "F.sdpa" not in kaynak
    assert "self._asil(" in kaynak


# ───────────────────────────── TEST 6: _attention_backend hasattr ─────────────
def test_nag_processor_attention_backend_mevcut():
    """NAGAttnProcessor'ın _attention_backend özelliği set_attention_backend ile uyumludur."""
    ns = _nag_ns()

    NAGAttnProcessor = ns["NAGAttnProcessor"]
    asil = mock.MagicMock()
    nag = NAGAttnProcessor(asil)
    assert hasattr(nag, "_attention_backend")
    assert hasattr(nag, "_parallel_config")
    nag._attention_backend = "sage"
    assert nag._attention_backend == "sage"


# ───────────────────────────── TEST 7: NAG_ACIK=False varsayılan ──────────────
def test_nag_acik_varsayilan_kapali(monkeypatch):
    """NAG_ACIK ortam değişkeni hiç ayarlanmamışsa nag_acik_mi() False döner."""
    monkeypatch.delenv("NAG_ACIK", raising=False)
    ns = _nag_ns()
    assert ns["nag_acik_mi"]() is False


# ───────────────────────────── TEST 8: NAG context manager ────────────────────
def test_nag_baglam_temizlik(monkeypatch):
    """nag_baglam context manager'ı çıkışta negatif embeddingleri temizler."""
    monkeypatch.setenv("NAG_ACIK", "1")
    ns = _nag_ns()

    NAGAttnProcessor = ns["NAGAttnProcessor"]
    asil = mock.MagicMock()
    nag_p = NAGAttnProcessor(asil)

    sahte_attn2 = mock.MagicMock()
    sahte_attn2.processor = nag_p
    sahte_blok = mock.MagicMock()
    sahte_blok.attn2 = sahte_attn2
    sahte_transformer = mock.MagicMock()
    sahte_transformer.blocks = [sahte_blok]
    sahte_pipe = mock.MagicMock()
    sahte_pipe.transformer = sahte_transformer
    sahte_pipe.transformer_2 = None

    neg_embeds = mock.MagicMock()
    with ns["nag_baglam"](sahte_pipe, neg_embeds):
        assert nag_p._negatif_embeds is neg_embeds
    assert nag_p._negatif_embeds is None


# ───────────────────────────── TEST 11-13: matematik + sessiz düşme yasağı ────
def _sahte_asil(torch, z_pos, z_neg):
    def asil(attn, hs, enc, mask=None, rot=None):
        return z_pos if enc is not None and enc == "pos" else z_neg
    return asil


def test_nag_referans_formulu(monkeypatch):
    torch = pytest.importorskip("torch")
    if not hasattr(torch, "randn"):
        pytest.skip("gerçek torch yok")
    monkeypatch.setenv("NAG_ACIK", "1")
    ns = _nag_ns()
    zp, zn = torch.randn(1, 4, 8), torch.randn(1, 4, 8)
    nag = ns["NAGAttnProcessor"](_sahte_asil(torch, zp, zn), alpha=0.25)
    nag._negatif_embeds = "neg"
    cikti = nag(None, None, "pos")
    s, tau = ns["NAG_SCALE"], ns["NAG_TAU"]
    zg = zp * s - zn * (s - 1)
    oran = zg.abs().sum(-1, keepdim=True) / zp.abs().sum(-1, keepdim=True)
    zg = zg * (oran.clamp(max=tau) / oran)
    assert torch.allclose(cikti, zg * 0.25 + zp * 0.75, atol=1e-5)
    assert (cikti.abs().sum(-1) <= (0.25 * tau + 0.75) * zp.abs().sum(-1) + 1e-4).all()


def test_nag_negatif_yokken_birebir_pozitif(monkeypatch):
    torch = pytest.importorskip("torch")
    if not hasattr(torch, "randn"):
        pytest.skip("gerçek torch yok")
    ns = _nag_ns()
    zp = torch.randn(1, 4, 8)
    nag = ns["NAGAttnProcessor"](lambda *a, **k: zp, alpha=0.25)
    assert nag(None, None, "pos") is zp


def test_nag_acik_ama_katman_yoksa_patlar(monkeypatch):
    monkeypatch.setenv("NAG_ACIK", "1")
    ns = _nag_ns()
    ns["_parcalar"] = lambda pipe: []
    with pytest.raises(RuntimeError, match="NAG_ACIK"):
        ns["nag_kur"](types.SimpleNamespace())


def test_nag_i2v_yukleyicisine_takilmaz():
    """I2V attn2'si görüntü bağlamı da taşır; negatif gömme onu içermez, NAG yalnız T2V'de."""
    src = (_VIDEO / "runpod" / "model_loader.py").read_text()
    i2v = src[src.index("def _load_i2v_model"):src.index("def load_model")]
    assert "nag_kur" not in i2v


def test_nag_varsayilan_alpha_tutarli(monkeypatch):
    ns = _nag_ns()
    import inspect
    assert inspect.signature(ns["NAGAttnProcessor"].__init__).parameters["alpha"].default == ns["NAG_ALPHA"]


def test_nag_acik_negatif_bossa_uyarir():
    src = (_VIDEO / "hizlandir.py").read_text()
    govde = src[src.index("def metin_kodla"):src.index("# ---", src.index("def metin_kodla"))]
    assert "NAG UYGULANMIYOR" in govde


# ──────────────────── TEST: negatif gömme, transformer'ın metin projeksiyonundan geçmeli ────────────
def test_nag_negatif_kodla_projekte_eder(monkeypatch):
    """_nag_negatif_kodla, encode_prompt'un ham çıktısını condition_embedder.text_embedder'dan
    geçirmeden döndürmemeli — aksi halde attn2.to_k/to_v boyut uyumsuzluğuyla çöker
    (H4, pod ölçümünde bulundu: "mat1 and mat2 shapes cannot be multiplied (512x4096 and 5120x5120)")."""
    ns = _nag_ns()

    ham_ne = mock.MagicMock(name="ham_negatif_gomme")
    projekte_ne = mock.MagicMock(name="projekte_negatif_gomme")

    sahte_text_embedder = mock.MagicMock(return_value=projekte_ne)
    sahte_condition_embedder = mock.MagicMock()
    sahte_condition_embedder.text_embedder = sahte_text_embedder
    sahte_transformer = mock.MagicMock()
    sahte_transformer.condition_embedder = sahte_condition_embedder

    sahte_pipe = mock.MagicMock()
    sahte_pipe.transformer = sahte_transformer
    sahte_pipe._metin_mekik = False
    sahte_pipe.text_encoder = mock.MagicMock()
    sahte_pipe.encode_prompt.return_value = (mock.MagicMock(name="pozitif"), ham_ne)

    sonuc = ns["_nag_negatif_kodla"](sahte_pipe, "kötü kalite", 512)

    sahte_text_embedder.assert_called_once_with(ham_ne)
    assert sonuc is projekte_ne


def test_nag_metin_projektoru_yoksa_hata():
    """transformer.condition_embedder.text_embedder bulunamazsa sessizce devam edilmez,
    RuntimeError fırlatılır (projesinin 'sessiz bozulma yok' kuralı)."""
    ns = _nag_ns()

    sahte_condition_embedder = mock.MagicMock()
    sahte_condition_embedder.text_embedder = None
    sahte_transformer = mock.MagicMock()
    sahte_transformer.condition_embedder = sahte_condition_embedder

    sahte_pipe = mock.MagicMock()
    sahte_pipe.transformer = sahte_transformer

    with pytest.raises(RuntimeError, match="text_embedder"):
        ns["_nag_metin_projektoru"](sahte_pipe)


def test_nag_negatif_kodla_projektor_yoksa_hatayi_yutmaz():
    """_nag_negatif_kodla, projeksiyon katmanı yoksa hatayı yutup ham gömmeyi döndürmemeli."""
    ns = _nag_ns()

    sahte_transformer = mock.MagicMock()
    sahte_transformer.condition_embedder.text_embedder = None

    sahte_pipe = mock.MagicMock()
    sahte_pipe.transformer = sahte_transformer
    sahte_pipe._metin_mekik = False
    sahte_pipe.text_encoder = mock.MagicMock()
    sahte_pipe.encode_prompt.return_value = (mock.MagicMock(), mock.MagicMock())

    with pytest.raises(RuntimeError, match="text_embedder"):
        ns["_nag_negatif_kodla"](sahte_pipe, "kötü kalite", 512)
