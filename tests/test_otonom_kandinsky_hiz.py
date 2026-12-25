"""Kandinsky'nin metin modeli bir kez yüklenir, parçalar aynı kodlarla çizilir; çizim ağı belleğe geri yazılmaz."""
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


class Tasiyici:
    """Kandinsky'nin ModuleOffload'u gibi. Kart yerine kopya: karta geçen ağırlığın yeri değişir, geri dönen yeni yer tutar.
    Taşınan ağın kendisi değil, onu saran modüldür (CacheDiT)."""
    def __init__(self, ag):
        self._modules, self._on_compute, self.birakilan = {"dit": torch.nn.Sequential(ag), "vae": torch.nn.Linear(2, 2)}, set(), []

    @staticmethod
    def tasi(modul):
        modul._apply(torch.clone)

    def kullan(self, ad):
        self.tasi(self._modules[ad])
        self._on_compute.add(ad)

    def release(self, *adlar):
        self.birakilan.append(adlar)
        self._on_compute -= set(adlar)


class Agirlikli(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.katman = torch.nn.Linear(4, 4)
        self.register_buffer("int8", torch.arange(8, dtype=torch.int8))
        self.register_buffer("gecici", torch.zeros(2), persistent=False)

    def yerler(self):
        return {ad: t.data_ptr() for ad, t in self.state_dict().items()}


def test_cizim_agi_bellege_geri_yazilmaz(monkeypatch):
    beklenen = []
    monkeypatch.setattr(torch.cuda, "synchronize", lambda: beklenen.append("kart"))
    ag = Agirlikli()
    tasiyici, agirlik = Tasiyici(ag), ag.katman.weight
    ilk, veri = ag.yerler(), {ad: t.clone() for ad, t in ag.state_dict().items()}
    assert h.geri_yazma(types.SimpleNamespace(raw_dit=ag, offload=tasiyici))
    for tur in range(1, 3):
        tasiyici.kullan("dit")
        ag.gecici += 1
        assert not set(ag.yerler().values()) & set(ilk.values())
        tasiyici.release("dit")
        assert ag.yerler() == ilk and ag.katman.weight is agirlik and beklenen == ["kart"] * tur      # aynı nesne: derlenmiş ağ yeniden derlenmez
        assert all(torch.equal(t, veri[ad]) for ad, t in ag.state_dict().items()) and ag.gecici[0] == tur
    tasiyici.release("vae"), tasiyici.release("dit")            # karta geçmemiş ağ için kart beklenmez
    assert beklenen == ["kart"] * 2 and tasiyici.birakilan == [("dit",), ("dit",), ("vae",), ("dit",)]


def test_tasiyicisi_degisen_kandinsky_eski_yoluyla_surer(capsys):
    ag = Agirlikli()
    baska = Tasiyici(Agirlikli())
    asil = baska.release
    assert not h.geri_yazma(types.SimpleNamespace(raw_dit=ag, offload=baska)) and baska.release == asil
    assert not h.geri_yazma(types.SimpleNamespace(raw_dit=ag, offload=object())) and "geri yazılacak" in capsys.readouterr().out
