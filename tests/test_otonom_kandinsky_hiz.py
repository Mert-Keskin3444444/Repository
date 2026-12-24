"""Kandinsky'nin metin modeli bir kez yüklenir; parçalar aynı kodlarla çizilir."""
import contextlib
import sys
import types
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
KOK = Path(__file__).resolve().parents[1] / "video"
sys.path[:0] = [str(KOK), str(KOK / "runpod")]
import otonom_kandinsky_hiz as h  # noqa: E402


class Metin:
    """Kandinsky6TextEmbedder gibi: yüklenmeden kodlayamaz, iş bitince bırakılır."""
    def __init__(self):
        self.yuklu, self.yukleme, self.kodlanan = True, 0, []

    def ensure_loaded(self):
        self.yukleme += not self.yuklu
        self.yuklu = True

    def encode(self, metinler):
        assert self.yuklu
        self.kodlanan.append(list(metinler))
        return {"text_embeds": torch.full((2, 3), float(len(metinler[0])))}, torch.tensor([0, 2]), None


class Boru:
    def __init__(self, duzeltici="none"):
        self.beautifier = types.SimpleNamespace(name=duzeltici)
        self.text_embedder, self.offload = Metin(), types.SimpleNamespace(use=self.use)

    @contextlib.contextmanager
    def use(self, ad):
        self.text_embedder.ensure_loaded()
        yield
        self.text_embedder.yuklu = False

    def __call__(self, text):
        with self.offload.use("text_embedder"):
            veri, _, _ = self.text_embedder.encode([text])
        return veri["text_embeds"].mul_(2).clone()          # çağıran, aldığı tensörü değiştirse de saklanan bozulmaz


def test_metin_modeli_bir_kez_yuklenir_sonuc_ayni():
    eski, yeni, metinler = Boru(), Boru(), ["a", "bb", "a", "cccc"]
    beklenen = [eski(m) for m in metinler]
    assert eski.text_embedder.yukleme == 3
    assert h.metinleri_kodla(yeni, metinler)
    assert all(map(torch.equal, [yeni(m) for m in metinler], beklenen))
    assert yeni.text_embedder.yukleme == 0 and yeni.text_embedder.kodlanan == [["a"], ["bb"], ["cccc"]]
    assert torch.equal(yeni("beklenmeyen"), eski("beklenmeyen")) and yeni.text_embedder.yukleme == 1       # listede olmayan metin de doğru çizilir


def test_duzeltici_acikken_metin_modeline_dokunulmaz():
    b = Boru("qwen25")
    assert not h.metinleri_kodla(b, ["a", "b"]) and b.text_embedder.kodlanan == []
    b("a"), b("b")
    assert b.text_embedder.yukleme == 1 and b.text_embedder.kodlanan == [["a"], ["b"]]


def test_kandinskynin_ici_degisirse_uretim_eski_yoluyla_surer(capsys):
    b = Boru()
    b.text_embedder.encode = lambda metinler: [torch.zeros(1)]          # sözlük yerine liste
    asil = b.text_embedder.encode
    assert not h.metinleri_kodla(b, ["a"]) and b.text_embedder.encode is asil and "önden kodlanamadı" in capsys.readouterr().out
    assert not h.metinleri_kodla(object(), ["a"])
