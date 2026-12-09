"""config import edilince HF_HOME, huggingface_hub'tan önce /workspace/hf'e sabitlenmeli.

Olay: sunucu pod ortamındaki HF_HOME=/workspace/.cache/huggingface ile başlatılınca
model önbellekte bulunamadı ve site kapandı. Bu test, config'in yanlış bir ön
ayara rağmen huggingface_hub'ın doğru önbelleği görmesini sağladığını doğrular.
"""
import os
import subprocess
import sys

RUNPOD = os.path.join(os.path.dirname(__file__), "..", "video", "runpod")


def test_config_yanlis_ortam_hf_home_u_ezer():
    kod = (
        "import sys; sys.path.insert(0, %r); import config; "
        "import huggingface_hub.constants as c; print(c.HF_HUB_CACHE)" % os.path.abspath(RUNPOD)
    )
    env = dict(os.environ, HF_HOME="/tmp/yanlis_onbellek", HF_HUB_CACHE="/tmp/yanlis_onbellek/hub")
    try:
        import huggingface_hub  # noqa: F401
    except ImportError:
        import pytest
        pytest.skip("huggingface_hub yok")
    out = subprocess.check_output([sys.executable, "-c", kod], env=env, text=True).strip()
    assert out == "/workspace/hf/hub", out
