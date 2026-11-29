# KASITLI BOZUK — test_runpod_paths.py::test_server_py_runpod_dir_value tarafından yakalanir
# Hata: '/workspace/video2' yazim hatasi — tum turetilen yollar yanlis olur
RUNPOD_DIR = "/workspace/video2"           # dogru: "/workspace/video"
HD60_PY    = "/workspace/video2/hd60.py"   # bu dosya asla var olmaz
RIFE_SCRIPT = "/workspace/video2/rife_interp.py"
# Sonuc: sunucu baslar, /generate istegi geldiginde subprocess.CalledProcessError
