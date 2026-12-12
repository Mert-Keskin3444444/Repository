"""#214 _hd60_worker'ı (yol, upscaler) döndürür yaptı; senkron /generate tuple'ı path'e yazıyordu
(os.path.isfile(tuple) -> TypeError, 1080p/4K senkron istek çöküyordu). Her çağrı açılmalı."""
import ast
from pathlib import Path

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


def test_hd60_worker_donusu_her_cagrida_acilir():
    agac = ast.parse((RUNPOD / "server_main.py").read_text(encoding="utf-8"))
    cagrilar = 0
    for dugum in ast.walk(agac):
        if isinstance(dugum, ast.Assign) and "_hd60_worker" in ast.dump(dugum.value):
            cagrilar += 1
            assert isinstance(dugum.targets[0], ast.Tuple), f"satır {dugum.lineno}: dönüş açılmıyor"
    assert cagrilar == 2  # /jobs/generate + senkron /generate
