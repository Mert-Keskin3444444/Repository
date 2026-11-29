"""Shell sözdizimi: video/ altındaki tüm .sh dosyaları bash -n geçmeli."""
import pytest
from conftest import VIDEO_ROOT, FIXTURES
from helpers import check_shell_syntax


def _sh_files():
    return [
        p for p in VIDEO_ROOT.rglob("*.sh")
        if FIXTURES not in p.parents
    ]


@pytest.mark.parametrize(
    "path", _sh_files(),
    ids=lambda p: str(p.relative_to(VIDEO_ROOT.parent)),
)
def test_shell_syntax(path):
    err = check_shell_syntax(path)
    if err:
        pytest.fail(f"{path.name}: {err}")
