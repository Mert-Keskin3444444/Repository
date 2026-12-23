"""ses_lora: eğitim listesi VoxCPM'in biçiminde yazılır, LoRA paketin gerçek arayüzüyle yüklenir."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "video" / "runpod"))
import ses_lora  # noqa: E402


def test_hazirla_metni_olan_kaydi_egitim_listesine_yazar(tmp_path):
    kayit = tmp_path / "kayit"
    kayit.mkdir()
    for ad in ("a.wav", "b.wav"):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=300:d=2", str(kayit / ad)], check=True)
    (kayit / "a.txt").write_text("Merhaba\ndünya.\n", encoding="utf-8")
    liste = ses_lora.hazirla(str(kayit), str(tmp_path / "cikti"))
    satirlar = [json.loads(x) for x in Path(liste).read_text(encoding="utf-8").splitlines()]
    assert [x["text"] for x in satirlar] == ["Merhaba dünya."] and Path(satirlar[0]["audio"]).exists()


def test_seslendir_loray_model_kurulurken_verir(tmp_path, monkeypatch):
    kodlar = []
    monkeypatch.setattr(ses_lora, "_kontrol_voxcpm", lambda: None)
    monkeypatch.setattr(ses_lora.subprocess, "run", lambda k, **_: kodlar.append(k[-1]) or subprocess.CompletedProcess(k, 0))
    ses_lora.seslendir(str(tmp_path), "O'nun \"sözü\"", str(tmp_path / "x.wav"))
    compile(kodlar[0], "seslendir", "exec")
    assert "lora_weights_path=lora" in kodlar[0]
    eski = tmp_path / "mert_lora.pt"
    eski.write_bytes(b"x")
    with pytest.raises(SystemExit):
        ses_lora.seslendir(str(eski), "a", "b.wav")
