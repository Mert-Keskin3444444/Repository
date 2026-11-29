# KASITLI BOZUK — test_rules.py::test_no_temp_file_leak tarafından yakalanir
# Hata: mkdtemp() try/finally koruması yok; exception veya erken donuşte dosyalar silinmez
import tempfile
import os

def encode_frames(frames: list) -> str:
    tmpdir = tempfile.mkdtemp()       # korumasız — exception olursa /tmp'de kalir
    for i, frame in enumerate(frames):
        frame.save(os.path.join(tmpdir, f"{i:05d}.png"))
    return tmpdir                     # temizlik caller'a birakiliyor (guarantee yok)
    # Duzeltme:
    # try:
    #     ...
    # finally:
    #     shutil.rmtree(tmpdir, ignore_errors=True)
