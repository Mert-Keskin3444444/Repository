"""sunucu_baslat.sh: imajda ffmpeg/ffprobe yoksa açılışta kurulmalı.

runpod/pytorch:2.4.0 imajında ffmpeg yok; A40 pod'unda her üretim isteği
"[Errno 2] No such file or directory: 'ffprobe'" ile düşüyordu (6 Ara).
"""
import os
import re
import subprocess
from pathlib import Path

SH = Path(__file__).resolve().parents[1] / "video" / "runpod" / "sunucu_baslat.sh"


def _blok():
    metin = SH.read_text(encoding="utf-8")
    m = re.search(r"^if ! command -v ffmpeg .*?^fi\n", metin, re.S | re.M)
    assert m, "ffmpeg kurulum bloğu yok"
    return m.group(0)


def _calistir(tmp_path, apt_kurar):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    kayit = tmp_path / "apt.log"
    govde = f'echo "$@" >> {kayit}\n'
    if apt_kurar:
        govde += (f'if [ "$1" = install ]; then for b in ffmpeg ffprobe; do '
                  f'printf "#!/bin/sh\\n" > {bin_}/$b; chmod +x {bin_}/$b; done; fi\n')
    (bin_ / "apt-get").write_text("#!/bin/bash\n" + govde)
    (bin_ / "apt-get").chmod(0o755)
    betik = tmp_path / "b.sh"
    betik.write_text(_blok() + 'echo SONRA\n')
    env = dict(os.environ, PATH=f"{bin_}:/usr/bin/env-yok")
    r = subprocess.run(["/bin/bash", str(betik)], env=env, capture_output=True, text=True, timeout=30)
    return r, (kayit.read_text() if kayit.exists() else "")


def test_ffprobe_yoksa_apt_ile_kurulur(tmp_path):
    r, log = _calistir(tmp_path, apt_kurar=True)
    assert "install" in log and "ffmpeg" in log
    assert "SONRA" in r.stdout and "HATA" not in r.stderr


def test_kurulamazsa_acik_hata_verir_ama_betik_devam_eder(tmp_path):
    r, _ = _calistir(tmp_path, apt_kurar=False)
    assert "ffprobe kurulamadi" in r.stderr
    assert "SONRA" in r.stdout
