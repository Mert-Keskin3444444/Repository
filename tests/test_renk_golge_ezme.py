"""renk_duzenle: kontrast eq=contrast ile değil S-eğrisiyle uygulanır (gölge ezme düzeltmesi).

eq=contrast orta griden doğrusal gerdiği için koyu tonları tam siyaha kırpıyordu: gerçek videoda
tam siyah piksel %0.24 iken "orta" profil sonrası ~%7 idi. Eğride 0/0-1/1 uçları ve taban/omuz
noktaları sabit; kontrast yalnız orta tonlara uygulanır.
"""
import importlib.util
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.fixture(scope="module")
def renk():
    spec = importlib.util.spec_from_file_location("_t_renk_golge", RUNPOD / "renk_duzenle.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _noktalar(s):
    return [tuple(float(v) for v in p.split("/")) for p in s.split()]


@pytest.mark.parametrize("ad", ["hafif", "orta", "güçlü", "seedance"])
def test_egri_uclari_ve_taban_omuz_sabit(renk, ad):
    p = renk.PROFILLER[ad]
    n = _noktalar(renk.egri_kontrast(p["egri"], p["kontrast"]))
    assert n[0] == (0.0, 0.0) and n[-1] == (1.0, 1.0)
    assert renk.TABAN in n and renk.OMUZ in n
    xs = [x for x, _ in n]
    assert xs == sorted(xs) and len(set(xs)) == len(xs)  # ffmpeg curves: x kesin artan
    ys = [y for _, y in n]
    assert ys == sorted(ys)  # monoton: ton sırası bozulmaz


def test_kontrast_orta_tonlari_gerer(renk):
    egri = "0/0 0.25/0.27 0.5/0.53 0.75/0.78 1/1"
    n = dict(_noktalar(renk.egri_kontrast(egri, 1.10)))
    assert n[0.25] == pytest.approx(0.5 + (0.27 - 0.5) * 1.10, abs=1e-3)
    assert n[0.75] == pytest.approx(0.5 + (0.78 - 0.5) * 1.10, abs=1e-3)
    # kontrast 1.0 ise profil eğrisi aynen kalır
    n1 = dict(_noktalar(renk.egri_kontrast(egri, 1.0)))
    assert n1[0.25] == pytest.approx(0.27, abs=1e-3) and n1[0.5] == pytest.approx(0.53, abs=1e-3)


def test_asiri_kontrast_tabana_omuza_sinirlanir(renk):
    n = _noktalar(renk.egri_kontrast("0/0 0.1/0.1 0.9/0.9 1/1", 5.0))
    ara = [y for x, y in n if renk.TABAN[0] < x < renk.OMUZ[0]]
    assert min(ara) >= renk.TABAN[1] and max(ara) <= renk.OMUZ[1]


def test_eq_contrast_kullanilmaz(renk, monkeypatch):
    cmd = []
    monkeypatch.setattr(renk.subprocess, "run", lambda c, **kw: cmd.append(c) or subprocess.CompletedProcess(c, 0, "", ""))
    for ad, p in renk.PROFILLER.items():
        cmd.clear()
        renk._ffmpeg_renk("a.mp4", "b.mp4", p, 16)
        vf = cmd[-1][cmd[-1].index("-vf") + 1]      # ilk komut kaynağın renk etiketini okur
        assert "contrast=" not in vf, ad
        assert f"saturation={p['tokluk']:.3f}" in vf
        assert renk.egri_kontrast(p["egri"], p["kontrast"]) in vf


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")
@pytest.mark.parametrize("ad", ["orta", "güçlü"])
def test_koyu_tonlar_siyaha_kirpilmaz(renk, ad, tmp_path):
    """Gölge rampası (Y 20..90): eski eq=contrast ile alt uç siyaha ezilirdi; artık ezilmemeli."""
    giris, cikis = tmp_path / "g.mp4", tmp_path / "c.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "nullsrc=s=256x32:d=0.3:r=10",
                    "-vf", "geq=lum='20+X*70/255':cb=128:cr=128,format=yuv420p", "-crf", "0", str(giris)], check=True)
    renk.duzenle(str(giris), str(cikis), ad, 0)
    y = np.frombuffer(subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(cikis), "-frames:v", "1",
                                      "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout,
                      np.uint8)
    assert y.size == 256 * 32
    # girişte en koyu ton ~5 (tam aralık); eski eq=contrast "orta"da alt ucun ~%13'ünü <=2'ye (siyaha) itiyordu
    assert (y <= 2).mean() < 0.01
