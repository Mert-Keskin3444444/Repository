"""Kıyas betiği: kollar aynı karelerden başlar, düşen kol ötekileri durdurmaz, biten kol yeniden çalışmaz."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1] / "video"
sys.path[:0] = [str(KOK), str(KOK / "runpod")]
import kalite_kiyas as kk  # noqa: E402


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_kiyas_akisi(tmp_path, monkeypatch, capsys):
    metin = tmp_path / "p.txt"
    metin.write_text("A man. He runs. Film. ||| A man. He stops. Film.", encoding="utf-8")
    cagrilar = []

    def calistir(cmd, sinir, ortam=None, log=None):
        cagrilar.append((cmd, ortam or {}))
        if "--sonuc" in cmd:
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["a.png", "b.png"], "benzerlik": [.8, .7]}))
        elif "--liste" in cmd:
            hedef = Path(cmd[cmd.index("--out-dir") + 1])
            yollar = [str(hedef / f"{i}.mp4") for i in range(2)]
            ham = ortam.get("MERT_YUZ_ONCESI")
            for y in yollar + ([f"{ham}/{i:02d}.mp4" for i in range(2)] if ham else []):
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=90x160:r=24:d=0.5", y], check=True)
            Path(cmd[cmd.index("--liste") + 1]).write_text(json.dumps(yollar))
            return 0, "ÖZET: üretim=5s tepe_vram=30.0GB"
        elif "kandinsky_kurulum" in cmd[-1]:
            return 1, "diskte yer yok"
        return 0, ""

    monkeypatch.setattr(kk, "calistir", calistir)
    monkeypatch.setattr(sys, "argv", ["x", "--prompt", str(metin), "--klasor", str(tmp_path / "k"), "--dikey", "--py", "py"])
    assert kk.main() == 1
    s = json.loads((tmp_path / "k/sonuc.json").read_text(encoding="utf-8"))
    assert s["kandinsky"]["rc"] == 1 and all(s[k]["rc"] == 0 for k in ("wan30", "yuz", "wan50"))
    wan = [(c, o) for c, o in cagrilar if "--liste" in c]
    assert [(o["MERT_YUZ_ONAR"], o["MERT_WAN_STEPS"]) for _, o in wan] == [("1", "30"), ("0", "50")]
    assert len({(c[c.index("--kareler") + 1], c[c.index("--seed") + 1]) for c, _ in wan}) == 1
    assert (tmp_path / "k/yanyana_1.mp4").stat().st_size > 1000

    cagrilar.clear()
    kk.main()
    assert not [c for c, _ in cagrilar if "--liste" in c]          # biten kollar yeniden çizilmez


def test_kandinsky_kollari_ayni_kareyi_kendi_boyu_ve_ayariyla_cizer(tmp_path, monkeypatch):
    metin, alanlar = tmp_path / "p.txt", []
    metin.write_text("A man. He runs. Film. ||| A man. He stops. Film.", encoding="utf-8")
    monkeypatch.delenv("MERT_KANDINSKY_ALAN", raising=False)
    monkeypatch.setattr(kk.uretim, "sahne_kareleri", lambda *_: "kareler.json")
    monkeypatch.setattr(kk, "calistir", lambda *_: (0, ""))
    monkeypatch.setattr(kk, "yan_yana", lambda *_: None)
    monkeypatch.setattr(kk.otonom_kandinsky, "uret",
                        lambda *a, **_: alanlar.append((a[4], Path(a[5]).name, kk.otonom_kandinsky.cizim_alani(), "int8" in kk.otonom_kandinsky.AYAR, Path(kk.otonom_kandinsky.DIZIN).name)) or ["x.mp4"])
    monkeypatch.setattr(sys, "argv", ["x", "--prompt", str(metin), "--klasor", str(tmp_path / "k"), "--dikey", "--kollar", "kandinsky,kandinsky16,kandinsky576,kandinsky720"])
    monkeypatch.setattr(kk.otonom_kandinsky, "AYAR", kk.INT8)
    monkeypatch.setattr(kk.otonom_kandinsky, "DIZIN", kk.DIZIN)
    ad = Path(kk.DIZIN).name
    monkeypatch.setattr(kk.os, "environ", dict(kk.os.environ))
    assert kk.main() == 0
    assert alanlar == [("kandinsky", "kandinsky", 0, True, ad), ("kandinsky16", "kandinsky16", 0, False, ad + "-h100"),
                       ("kandinsky576", "kandinsky576", 589824, True, ad), ("kandinsky720", "kandinsky720", 921600, True, ad)]
