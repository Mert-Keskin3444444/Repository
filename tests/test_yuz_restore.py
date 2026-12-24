"""yuz_restore.py: CodeFormer çıktısı kaynak çözünürlükte kalmalı."""

import importlib.util
import os
import subprocess
from pathlib import Path

YOL = Path(__file__).resolve().parents[1] / "video" / "runpod" / "yuz_restore.py"


def _yukle():
    spec = importlib.util.spec_from_file_location("yuz_restore", YOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_olcek_filtresi_kaynak_boyut_ve_cift_sayi():
    m = _yukle()
    assert m.olcek_filtresi((832, 480)) == "scale=832:480:flags=lanczos"
    assert m.olcek_filtresi((887, 513)) == "scale=886:512:flags=lanczos"
    assert "trunc(iw/2)*2" in m.olcek_filtresi(None)


def test_restore_codeformer_buyutmez_ve_kaynak_boyuta_doner(tmp_path, monkeypatch):
    m = _yukle()
    cf_dir = tmp_path / "CodeFormer"
    cf_dir.mkdir()
    (cf_dir / "inference_codeformer.py").write_text("")
    monkeypatch.setattr(m, "CODEFORMER_DIR", str(cf_dir))

    def sahte_check_output(cmd, text=True):
        if "stream=r_frame_rate" in cmd:
            return "16/1\n"
        if "stream=width,height" in cmd:
            return "832,480\n"
        raise AssertionError(cmd)

    komutlar = []

    def sahte_run(cmd, **kw):
        komutlar.append(cmd)
        if cmd[0] == "ffmpeg" and "-vsync" in cmd:
            Path(cmd[-1].replace("%06d", "000001")).write_bytes(b"x")
        elif cmd[1].endswith("inference_codeformer.py"):
            out = Path(cmd[cmd.index("--output_path") + 1]) / "final_results"
            out.mkdir(parents=True)
            (out / "000001.png").write_bytes(b"x")
        return subprocess.CompletedProcess(cmd, 0, stdout="")

    monkeypatch.setattr(m.subprocess, "check_output", sahte_check_output)
    monkeypatch.setattr(m.subprocess, "run", sahte_run)
    m.restore("girdi.mp4", os.fspath(tmp_path / "c.mp4"), 0.5, False)

    cf = next(c for c in komutlar if c[1].endswith("inference_codeformer.py"))
    assert cf[cf.index("-s") + 1] == "1"
    son = komutlar[-1]
    assert son[0] == "ffmpeg"
    assert son[son.index("-vf") + 1] == "scale=832:480:flags=lanczos"
