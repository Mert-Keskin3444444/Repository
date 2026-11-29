"""
Kural denetimleri:
  - Kural 16: başlatma betikleri geçici dal adı içermemeli ('main' kullanılmalı)
  - Çözünürlük: width/height 16'ya tam bölünmeli (Wan2.1 gereksinimi)
  - Geçici dosya: mkdtemp() her zaman try/finally ile korunmalı
"""
import pytest
from conftest import VIDEO_ROOT, RUNPOD_DIR
from helpers import (
    extract_branch_refs, is_temp_branch,
    find_bad_resolutions,
    find_temp_leaks,
)

# ---------------------------------------------------------------------------
# Kural 16: Geçici dal adları
# ---------------------------------------------------------------------------

_STARTUP_SCRIPTS = [
    RUNPOD_DIR / "on_start.sh",
    RUNPOD_DIR / "sunucu_baslat.sh",
    RUNPOD_DIR / "arayuz.sh",
    RUNPOD_DIR / "bekci.sh",
]

# Bilinen önceden mevcut hatalar (düzeltme PR'ları bekleniyor)
_KNOWN_BRANCH_BUGS: dict[str, str] = {
    "on_start.sh": "geçici dal adı (Kural 16) — düzeltme PR'ları bekleniyor",
}


@pytest.mark.parametrize(
    "script",
    [s for s in _STARTUP_SCRIPTS if s.exists()],
    ids=lambda p: p.name,
)
def test_no_temp_branch_in_startup(script):
    """Başlatma betikleri geçici dal adı içermemeli; 'main' kullanılmalı."""
    bad = [ref for ref in extract_branch_refs(script) if is_temp_branch(ref.name)]
    if not bad:
        return
    lines = [f"  Satır {r.lineno}: '{r.name}'" for r in bad]
    msg = f"{script.name}: geçici dal adları bulundu:\n" + "\n".join(lines) + "\n  Düzeltme: 'main' kullan."
    reason = _KNOWN_BRANCH_BUGS.get(script.name)
    if reason:
        pytest.xfail(msg + f"\n  ({reason})")
    pytest.fail(msg)


# ---------------------------------------------------------------------------
# 16x Çözünürlük
# ---------------------------------------------------------------------------

_RES_CHECK_FILES = [
    RUNPOD_DIR / "generate.py",
    RUNPOD_DIR / "hd60.py",
    RUNPOD_DIR / "shorts.py",
    RUNPOD_DIR / "server.py",   # bilinen: /shorts 540x960 hatasi
    VIDEO_ROOT / "generate.py",
]

_KNOWN_RES_BUGS: dict[str, str] = {
    "server.py": "/shorts endpoint'inde 540x960 (540 % 16 ≠ 0) — PR #51 bekleniyor",
}


@pytest.mark.parametrize(
    "path",
    [p for p in _RES_CHECK_FILES if p.exists()],
    ids=lambda p: p.name,
)
def test_resolution_divisible_by_16(path):
    """width, height çiftleri 16'ya tam bölünmeli (ML modeli zorunluluğu)."""
    bugs = find_bad_resolutions(path)
    if not bugs:
        return
    lines = [
        f"  Satır {b.lineno}: {b.width}x{b.height}  "
        f"({b.width}%16={b.width % 16}, {b.height}%16={b.height % 16})"
        for b in bugs
    ]
    msg = f"{path.name}: 16'ya bölünemeyen çözünürlükler:\n" + "\n".join(lines)
    reason = _KNOWN_RES_BUGS.get(path.name)
    if reason:
        pytest.xfail(msg + f"\n  ({reason})")
    pytest.fail(msg)


# ---------------------------------------------------------------------------
# Geçici dosya sızıntısı
# ---------------------------------------------------------------------------

_LEAK_CHECK_FILES = [
    RUNPOD_DIR / "server.py",
    RUNPOD_DIR / "generate.py",
    VIDEO_ROOT / "generate.py",
]


@pytest.mark.parametrize(
    "path",
    [p for p in _LEAK_CHECK_FILES if p.exists()],
    ids=lambda p: p.name,
)
def test_no_temp_file_leak(path):
    """mkdtemp()/mkstemp() çağrıları try/finally ile korunmalı."""
    leaks = find_temp_leaks(path)
    if leaks:
        lines = [f"  Satır {lk.lineno} ({lk.function}): try/finally yok" for lk in leaks]
        pytest.fail(f"{path.name}: Korumasız geçici dosya:\n" + "\n".join(lines))
