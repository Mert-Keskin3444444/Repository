"""Python sözdizimi: video/ altındaki tüm .py dosyaları AST parse edilebilmeli."""
import pytest
from conftest import VIDEO_ROOT, FIXTURES
from helpers import check_python_syntax


def _py_files():
    return [
        p for p in VIDEO_ROOT.rglob("*.py")
        if FIXTURES not in p.parents
    ]


@pytest.mark.parametrize(
    "path", _py_files(),
    ids=lambda p: str(p.relative_to(VIDEO_ROOT.parent)),
)
def test_python_syntax(path):
    err = check_python_syntax(path)
    if err:
        pytest.fail(f"{path.name}: {err}")
