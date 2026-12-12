"""Video Stüdyosu (app.py) 5 sn'den uzun video: klip zinciri, kare planı, tam süre (#206 denetimi).

Bulgular (#206): her klip bağımsız T2V'ydi ("son kare hash'i -> seed" yalnız gürültüyü değiştirir, her
~5 sn sahne sıçraması), her klip hep 81 kare (6 sn için 10.1 sn üretip 4.1 sn atma), ffmpeg concat +
"-t -c copy" anahtar kareye yuvarlıyordu (6 sn -> 6.125 sn).
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("gradio")
pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    mp.setenv("STUDYO_DEMO", "1")
    # app.py içe aktarılırken STUDYO_OUT'u (varsayılan /workspace/...) oluşturur; CI'da /workspace yazılamaz
    mp.setenv("STUDYO_OUT", str(tmp_path_factory.mktemp("studyo_out")))
    mp.syspath_prepend(str(RUNPOD.parent))
    mp.syspath_prepend(str(RUNPOD))
    import importlib.util
    spec = importlib.util.spec_from_file_location("_t_studyo_app", RUNPOD / "app.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    mp.undo()


def _toplam(plan, zincir):
    return plan[0] + sum(k - 1 for k in plan[1:]) if zincir else sum(plan)


@pytest.mark.parametrize("saniye", list(range(2, 31)))
@pytest.mark.parametrize("zincir", [True, False])
def test_kare_plani_kurallari(app, saniye, zincir):
    hedef, plan = app.kare_plani(saniye, zincir=zincir)
    assert all(k % 4 == 1 and 1 < k <= 81 for k in plan)         # Wan 4k+1, en çok 81
    assert len(set(plan)) == 1                                    # eşit dağıtım
    uretilen = _toplam(plan, zincir)
    assert uretilen >= hedef
    if len(plan) > 1:
        assert uretilen - hedef < 4 * len(plan) + 1               # klip başına en çok 4 kare fazla
        assert hedef == saniye * 16


def test_kisa_video_eski_davranis(app):
    assert app.kare_plani(5) == (81, [81])
    assert app.kare_plani(2) == (33, [33])


def test_6_saniye_bosa_uretim_yok(app):
    hedef, plan = app.kare_plani(6)
    assert hedef == 96 and plan == [49, 49]   # 49 + 48 = 97 kare (eski: 2x81 = 162, 66 kare çöp)


def _probe(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames",
                        "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames",
                        "-show_entries", "format=duration",
                        "-show_entries", "format_tags",
                        "-of", "json", str(yol)],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


@pytest.mark.parametrize("saniye", [6, 11])
def test_demo_uzun_video_tam_sure_ve_zincir(app, tmp_path, saniye):
    yol = tmp_path / "v.mp4"
    assert app.t2v("fox", "", 64, 48, saniye, 7, 4, str(yol)) == ""
    p = _probe(yol)
    v = p["streams"][0]
    assert (v["width"], v["height"], v["r_frame_rate"]) == (64, 48, "16/1")
    assert int(v["nb_read_frames"]) == saniye * 16                 # tam kare sayısı
    assert abs(float(p["format"]["duration"]) - saniye) < 1e-3       # 6.125 değil, 6.000
    assert not list(tmp_path.glob("*.yarim.mp4")) and not list(tmp_path.glob("*_c*.mp4"))


def test_zincir_klip_gecisinde_sicrama_yok(app):
    """Zincirli klip önceki son kareden başlar: geçişteki fark, klip içi ardışık kare farkı kadar."""
    import zincir
    hedef, plan = app.kare_plani(11)
    klipler = zincir.zincir_uret(lambda k, bas, d: app._demo_klip(k, None if k == 0 else bas, plan[k], 64, 48, 7),
                                 len(plan), capa=lambda k: app._demo_klip(0, None, 1, 64, 48, 7)[0], log=lambda m: None)
    duz = [f for kl in klipler for f in kl]
    fark = [float(np.abs(a.astype(int) - b.astype(int)).mean()) for a, b in zip(duz, duz[1:])]
    gecis = [len(klipler[0]) - 1, len(klipler[0]) + len(klipler[1]) - 1]
    ic = max(f for i, f in enumerate(fark) if i not in gecis)
    assert all(fark[g] <= ic * 1.01 for g in gecis), (fark[gecis[0]], ic)


def test_gercek_yol_zincir_ve_tek_metin_kodlama(monkeypatch, app, tmp_path):
    """GPU'suz sahte boru hatlarıyla gerçek yol: klip 1 T2V, sonrakiler I2V'ye önceki son kare verilir;
    metin her boru hattı için bir kez kodlanır; I2V yoksa uyarı + bağımsız klipler."""
    import types
    torch = pytest.importorskip("torch")
    cagri = []

    class _Boru:
        def __init__(self, ad):
            self.ad, self.transformer = ad, torch.nn.Linear(1, 1)

    t2v, i2v = _Boru("t2v"), _Boru("i2v")
    kodla = []
    hiz = types.SimpleNamespace(
        karo_ayarla=lambda p, w, h: None,
        metin_kodla=lambda p, pr, ng, cfg_var: kodla.append(p.ad) or {"prompt": pr},
        calistir=lambda p, kw, v: cagri.append((p.ad, kw.get("image"), kw["num_frames"])) or
        [np.full((48, 64, 3), len(cagri) * 10, np.uint8)] * kw["num_frames"])
    monkeypatch.setitem(sys.modules, "hizlandir", hiz)
    monkeypatch.setattr(app, "DEMO", False)
    monkeypatch.setattr(app, "model_yukle", lambda: t2v)
    monkeypatch.setattr(app, "i2v_yukle", lambda p: i2v)
    yol = tmp_path / "g.mp4"
    assert app.t2v("fox", "", 64, 48, 11, 7, 4, str(yol)) == ""
    assert [c[0] for c in cagri] == ["t2v", "i2v", "i2v"]
    assert cagri[0][1] is None and np.asarray(cagri[1][1])[0, 0, 0] == 10   # klip 2 = klip 1'in son karesi
    assert kodla == ["t2v", "i2v"]                                           # metin bir kez kodlandı
    assert int(_probe(yol)["streams"][0]["nb_read_frames"]) == 176

    cagri.clear()
    monkeypatch.setattr(app, "i2v_yukle", lambda p: None)
    monkeypatch.setattr(app, "_i2v_err", "yok")
    uyari = app.t2v("fox", "", 64, 48, 11, 7, 4, str(yol))
    assert "I2V" in uyari and [c[0] for c in cagri] == ["t2v", "t2v", "t2v"]
    assert int(_probe(yol)["streams"][0]["nb_read_frames"]) == 176


def test_demo_video_meta_gomulu(app, tmp_path):
    """t2v() DEMO modunda title ve comment meta-etiketlerini mp4'e gömer."""
    yol = tmp_path / "m.mp4"
    app.t2v("red fox running", "", 64, 48, 6, 42, 4, str(yol))
    p = _probe(yol)
    tags = p.get("format", {}).get("tags", {})
    # ffmpeg büyük harf de yazabilir; büyük/küçük harf yok say
    tags_lower = {k.lower(): v for k, v in tags.items()}
    assert "title" in tags_lower and "red fox" in tags_lower["title"]
    comment = tags_lower.get("comment", "")
    assert "seed=42" in comment and "dim=64x48" in comment and "saniye=6" in comment


@pytest.mark.parametrize("saniye", [6, 11])
def test_per_klip_progress_cb_cagrilir(app, tmp_path, saniye):
    """t2v() progress_cb'yi her klip bittikten sonra (k_bitti, n_klip) ile çağırmalı."""
    yol = tmp_path / "v.mp4"
    cagrilar = []
    app.t2v("fox", "", 64, 48, saniye, 7, 4, str(yol),
            progress_cb=lambda k, n: cagrilar.append((k, n)))
    _, plan = app.kare_plani(saniye, zincir=True)
    n_klip = len(plan)
    assert len(cagrilar) == n_klip
    assert cagrilar == [(k + 1, n_klip) for k in range(n_klip)]
