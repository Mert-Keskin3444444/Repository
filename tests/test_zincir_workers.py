"""Kare zincirleme (zincir.py) sunucu üretimine bağlı: workers._generate_clips_worker(zincir=True).

GPU'suz: Wan boru hattı sahte. Her klibin bir önceki klibin son karesinden başladığı, klip bazlı
görsel QC'nin kusurlu klibi aynı başlangıç karesiyle farklı tohumla yeniden ürettiği, zincirde
tekrar karenin atıldığı ve T2V sunucuda zincirin devreye girmediği doğrulanır.
"""
import ast
import base64
import io
from pathlib import Path
from types import SimpleNamespace

import pytest

np = pytest.importorskip("numpy")
torch = pytest.importorskip("torch")
Image = pytest.importorskip("PIL.Image")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
W, H, F = 32, 16, 5


def _kare(deger):
    return np.full((H, W, 3), deger, dtype=np.uint8)


class _SahteUretim:
    """hizlandir.calistir yerine: klibin karelerini başlangıç karesinin değerinden türetir.
    Kare i = (başlangıç + 10*i) % 250, böylece son kare bir sonraki klibin başlangıcını belirler."""

    def __init__(self):
        self.cagri = []

    def __call__(self, pipe, kw, vae_turu="tam"):
        bas = int(np.asarray(kw["image"])[0, 0, 0])
        self.cagri.append({"bas": bas, "tohum": kw["generator"].initial_seed(), "kw": kw})
        return [_kare((bas + 10 * i) % 250) for i in range(kw["num_frames"])]


@pytest.fixture
def workers(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent.parent / "video"))
    monkeypatch.syspath_prepend(str(RUNPOD))
    import workers as w
    monkeypatch.setattr(w.torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setattr(w.state, "PIPE", object(), raising=False)
    monkeypatch.setattr(w.state, "PIPE_IS_I2V", True, raising=False)
    monkeypatch.setattr(w.state, "ACTIVE_MODEL", "Wan-AI/Wan2.1-I2V-14B-480P-Diffusers", raising=False)
    monkeypatch.setattr(w.state, "USING_LORA", False, raising=False)
    monkeypatch.setattr(w.config, "OUTPUT_DIR", str(tmp_path), raising=False)
    monkeypatch.setattr(w.hizlandir, "metin_kodla", lambda pipe, p, n, cfg_var=False: {"prompt": p})
    uretim = _SahteUretim()
    monkeypatch.setattr(w.hizlandir, "calistir", uretim)
    monkeypatch.setattr(w, "_frames_to_mp4_pipe", lambda kareler, yol, w_, h_: Path(yol).write_bytes(b"x"))
    w._test_uretim = uretim
    return w


def _ref_b64(deger=40):
    buf = io.BytesIO()
    Image.fromarray(_kare(deger)).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def test_her_klip_oncekinin_son_karesinden_baslar(workers, monkeypatch):
    monkeypatch.setattr(workers, "_vision_qc_worker", lambda yol, p=None: {"pass": True, "reroll": False})
    ref = Image.fromarray(_kare(40))
    klipler = workers._zincir_klipleri(["bir"], "neg", W, H, F, 3, 4, 1.0, 7, ref)
    bas = [c["bas"] for c in workers._test_uretim.cagri]
    assert bas[0] == 40
    # klip 0'ın son karesi 40+40=80; zincirli kliplerde bağlantı renk eşlemesi kareleri değiştirdiği için
    # sonraki başlangıç, teslim edilen (eşlenmiş) son kare olmalı
    assert bas[1] == 80
    assert bas[2] == int(klipler[1][-1][0, 0, 0])
    assert [len(k) for k in klipler] == [F, F - 1, F - 1]  # zincirde tekrar kare atılır
    assert [c["tohum"] for c in workers._test_uretim.cagri] == [7, 8, 9]  # tek prompt: seed + k


def test_qc_reddi_ayni_baslangic_karesiyle_yeni_tohum(workers, monkeypatch):
    kararlar = iter([{"reroll": False}, {"reroll": True, "errors": ["head_cropped"]}, {"reroll": False}])
    monkeypatch.setattr(workers, "_vision_qc_worker", lambda yol, p=None: next(kararlar))
    monkeypatch.setattr(workers, "vision_max_deneme", lambda: 4)
    workers._zincir_klipleri(["a", "b"], "neg", W, H, F, 2, 4, 1.0, 100, Image.fromarray(_kare(40)))
    c = workers._test_uretim.cagri
    assert len(c) == 3
    assert c[1]["bas"] == c[2]["bas"] == 80  # yeniden üretim aynı son kareden
    assert c[1]["tohum"] == 100 and c[2]["tohum"] == 100 + workers.REROLL_SEED_ADIMI
    assert c[1]["kw"]["prompt"] == c[2]["kw"]["prompt"] == "b"  # sahne akışı: klip başına prompt


def test_qc_hatasi_uretimi_durdurmaz(workers, monkeypatch):
    def patla(yol, p=None):
        raise RuntimeError("ffmpeg yok")
    monkeypatch.setattr(workers, "_vision_qc_worker", patla)
    klipler = workers._zincir_klipleri(["a"], "n", W, H, F, 2, 4, 1.0, 1, Image.fromarray(_kare(40)))
    assert len(klipler) == 2 and len(workers._test_uretim.cagri) == 2


def test_wan22_ikinci_rehberlik(workers, monkeypatch):
    monkeypatch.setattr(workers.state, "ACTIVE_MODEL", "Wan-AI/Wan2.2-I2V-A14B-Diffusers")
    monkeypatch.setattr(workers, "_vision_qc_worker", lambda yol, p=None: {"reroll": False})
    workers._zincir_klipleri(["a"], "n", W, H, F, 2, 4, 1.0, 1, Image.fromarray(_kare(40)))
    assert all(c["kw"]["guidance_scale_2"] == 1.0 for c in workers._test_uretim.cagri)


def _yazilanlar(workers, monkeypatch):
    yazilan = []
    monkeypatch.setattr(workers, "_klip_yaz", lambda kareler, i, n, *a, **k: yazilan.append((i, len(kareler))))
    monkeypatch.setattr(workers.model_loader, "_i2v_size", lambda img: (W, H), raising=False)
    return yazilan


def test_generate_clips_worker_zincir_yolunu_kullanir(workers, monkeypatch):
    yazilan = _yazilanlar(workers, monkeypatch)
    monkeypatch.setattr(workers, "_vision_qc_worker", lambda yol, p=None: {"reroll": False})
    workers._generate_clips_worker("p", "n", W, H, F, 3, 4, 1.0, 5, "ts", "uid",
                                   reference_image_b64=_ref_b64(), zincir=True)
    assert yazilan == [(0, F), (1, F - 1), (2, F - 1)]
    bas = [c["bas"] for c in workers._test_uretim.cagri]
    assert bas[1] != bas[0]  # eski yol: her klip aynı karakter görselinden başlıyordu


def test_zincir_kapali_ya_da_tek_klipte_eski_dongu(workers, monkeypatch):
    yazilan = _yazilanlar(workers, monkeypatch)
    monkeypatch.setattr(workers, "_zincir_klipleri", lambda *a, **k: pytest.fail("zincir çağrılmamalı"))
    workers._generate_clips_worker("p", "n", W, H, F, 2, 4, 1.0, 5, "ts", "u1",
                                   reference_image_b64=_ref_b64(), zincir=False)
    workers._generate_clips_worker("p", "n", W, H, F, 1, 4, 1.0, 5, "ts", "u2",
                                   reference_image_b64=_ref_b64(), zincir=True)
    assert [b for b, _ in yazilan] == [0, 1, 0]
    assert {c["bas"] for c in workers._test_uretim.cagri} == {40}  # hepsi karakter görselinden


def test_t2v_sunucuda_zincir_devreye_girmez(workers, monkeypatch):
    monkeypatch.setattr(workers.state, "PIPE_IS_I2V", False)
    yazilan = _yazilanlar(workers, monkeypatch)
    monkeypatch.setattr(workers, "_zincir_klipleri", lambda *a, **k: pytest.fail("T2V'de zincir yok"))
    monkeypatch.setattr(workers.hizlandir, "calistir", lambda pipe, kw, vae_turu="tam": [_kare(9)] * F)
    workers._generate_clips_worker("p", "n", W, H, F, 2, 4, 1.0, 5, "ts", "u", zincir=True)
    assert [b for b, _ in yazilan] == [0, 1]


# ------------------------------------------------------------------ server_main (AST, torch/fastapi'siz)
KAYNAK = RUNPOD / "server_main.py"


def _zincir_istek(i2v):
    agac = ast.parse(KAYNAK.read_text(encoding="utf-8"))
    dugum = next(n for n in agac.body if isinstance(n, ast.FunctionDef) and n.name == "_zincir_istek")
    ns = {"state": SimpleNamespace(PIPE_IS_I2V=i2v)}
    exec(compile(ast.Module(body=[dugum], type_ignores=[]), str(KAYNAK), "exec"), ns)
    return ns["_zincir_istek"]


def test_zincir_istegi_varsayilani_i2vde_acik():
    assert _zincir_istek(True)(SimpleNamespace(zincir=None)) is True
    assert _zincir_istek(True)(SimpleNamespace(zincir=False)) is False
    assert _zincir_istek(False)(SimpleNamespace(zincir=None)) is False
    assert _zincir_istek(False)(SimpleNamespace(zincir=True)) is False


def test_sunucu_baglantisi_ve_dagitim():
    s = KAYNAK.read_text(encoding="utf-8")
    assert "zincir:        Optional[bool] = None" in s
    assert "zincir=_zincir_istek(req)," in s
    assert 'if getattr(req, "zincir", None) and not state.PIPE_IS_I2V:' in s
    # Dinamik kopya (13 Ara, Mert kuralı): tek tek isim yazılmıyor, video/runpod/*.py glob'u
    # zincir.py'yi otomatik kapsar — dosyanın o dizinde olduğunu doğrulamak yeterli.
    sh = (RUNPOD / "sunucu_baslat.sh").read_text(encoding="utf-8")
    assert 'for SRC in "$LOCAL_REPO"/video/runpod/*.py' in sh
    assert (RUNPOD / "zincir.py").is_file()


def test_zincir_sahne_promptu_qc_ye_ulasir(workers, monkeypatch):
    """zincir_uret qc'yi prompt= ile çağırırsa (scene_prompts) workers sarmalayıcısı TypeError ile QC'yi
    sessizce atlamamalı; sahne prompt'u CLIP'e gitmeli."""
    gelen = []
    monkeypatch.setattr(workers, "_vision_qc_worker",
                        lambda yol, p=None: gelen.append(p) or {"pass": True, "reroll": False})
    import zincir
    asil = zincir.zincir_uret

    def sahneli(*a, **k):
        return asil(*a, **{**k, "scene_prompts": ["sahne bir", None]})
    monkeypatch.setattr(zincir, "zincir_uret", sahneli)
    workers._zincir_klipleri(["a", "b"], "neg", W, H, F, 2, 4, 1.0, 1, Image.fromarray(_kare(40)))
    assert gelen == ["sahne bir", "b"]  # verilen sahne prompt'u; None ise klibin kendi prompt'u
