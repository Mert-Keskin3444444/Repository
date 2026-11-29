"""
Yeniden kullanılabilir denetim fonksiyonları.
Test dosyaları ve fixture doğrulayici (test_fixtures_verify.py) buradan içe aktarır.
Büyük değişiklik yok: pytest olmadan import edilebilir.
"""
import ast
import pathlib
import re
import subprocess
import sys
from typing import NamedTuple

# ---------------------------------------------------------------------------
# stdlib modül isimleri
# ---------------------------------------------------------------------------
try:
    _STDLIB: frozenset[str] = sys.stdlib_module_names  # type: ignore[attr-defined]
except AttributeError:
    _STDLIB = frozenset({
        "asyncio", "functools", "gc", "math", "os", "shutil", "subprocess",
        "sys", "tempfile", "time", "uuid", "contextlib", "typing", "re",
        "json", "pathlib", "argparse", "collections", "itertools", "io",
        "logging", "threading", "copy", "hashlib", "base64", "struct",
        "socket", "http", "urllib", "email", "html", "xml", "csv",
        "datetime", "calendar", "decimal", "fractions", "numbers", "random",
        "statistics", "string", "textwrap", "difflib", "pprint", "dataclasses",
        "enum", "abc", "warnings", "traceback", "inspect", "importlib",
        "pkgutil", "weakref", "signal", "atexit", "unittest", "zipfile",
        "tarfile", "gzip", "bz2", "lzma", "zlib", "pickle", "shelve",
        "sqlite3", "ftplib", "smtplib", "ssl", "select", "selectors",
        "queue", "multiprocessing", "concurrent", "ctypes", "platform",
        "site", "builtins", "ast", "dis", "token", "tokenize", "abc",
    })

# import adı -> pip paket adı
_IMPORT_TO_PKG: dict[str, str] = {
    "PIL":           "pillow",
    "cv2":           "opencv-python-headless",
    "sklearn":       "scikit-learn",
    "yaml":          "pyyaml",
    "pkg_resources": "setuptools",
    "dotenv":        "python-dotenv",
    "fastapi":       "fastapi",
    "uvicorn":       "uvicorn",
    "pydantic":      "pydantic",
    "diffusers":     "diffusers",
    "transformers":  "transformers",
    "accelerate":    "accelerate",
    "peft":          "peft",
    "torch":         "torch",
    "numpy":         "numpy",
    "imageio":       "imageio",
    "tqdm":          "tqdm",
    "sentencepiece": "sentencepiece",
    "ftfy":          "ftfy",
    "gguf":          "gguf",
    "spandrel":      "spandrel",
    "whisper":       "openai-whisper",
    "chatterbox":    "chatterbox-tts",
}

# RunPod base image'da zaten kurulu (ayrıca pip install etmeye gerek yok)
_PRE_INSTALLED: frozenset[str] = frozenset({"torch", "numpy", "torchvision", "torchaudio"})

# Bu repodaki local modüller: pip paketi değil, runpod_setup.sh ile pod'a kopyalanıyor
_LOCAL_MODULES: frozenset[str] = frozenset({
    "prompt_gelistir",  # video/runpod/prompt_gelistir.py -> /workspace/video/
})

def _is_repo_module(name: str) -> bool:
    """Depodaki yerel modül mü? (video/ veya video/runpod/ altında <name>.py) -> pip paketi değil.
    Örn. qc_kapisi, prompt_gelistir: sunucu_baslat.sh / runpod_setup.sh ile curl'lenir, pip'le kurulmaz.
    Elle liste tutmak her yeni modülde yanlış alarm üretiyordu."""
    root = pathlib.Path(__file__).resolve().parent.parent / "video"
    return (root / f"{name}.py").exists() or (root / "runpod" / f"{name}.py").exists()


# Dolaylı bağımlılıklar: bir paketi kurmak bu paketleri de getirir
# (pip install fastapi -> pydantic + starlette otomatik gelir)
_TRANSITIVE_DEPS: dict[str, frozenset[str]] = {
    "fastapi": frozenset({"pydantic", "starlette", "anyio", "typing-extensions"}),
    "uvicorn": frozenset({"h11", "click", "httptools", "websockets"}),
    "diffusers": frozenset({"huggingface-hub", "regex", "filelock", "requests", "safetensors"}),
    "transformers": frozenset({
        "huggingface-hub", "tokenizers", "safetensors", "regex",
        "filelock", "requests", "packaging", "pyyaml", "tqdm",
    }),
    "accelerate": frozenset({"huggingface-hub", "safetensors", "pyyaml", "psutil", "packaging"}),
    "peft": frozenset({"huggingface-hub", "safetensors", "packaging"}),
}

# İzin verilen kalıcı dal adları
_ALLOWED_BRANCHES: frozenset[str] = frozenset({"main", "master", "HEAD"})

# Geçici dal deseni
_TEMP_BRANCH_PREFIX = re.compile(r"^(claude|feature|fix|hotfix|temp|dev|experiment|wip)/")
_HASH_SUFFIX        = re.compile(r"[a-f0-9]{5,}")


class BranchRef(NamedTuple):
    name: str
    lineno: int


class ResolutionBug(NamedTuple):
    width: int
    height: int
    lineno: int


class TempLeak(NamedTuple):
    lineno: int
    function: str


# ---------------------------------------------------------------------------
# Python sözdizimi
# ---------------------------------------------------------------------------

def check_python_syntax(path: pathlib.Path) -> str | None:
    """SyntaxError varsa mesaj döndür, yoksa None."""
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        ast.parse(source, filename=str(path))
        return None
    except SyntaxError as exc:
        return str(exc)


# ---------------------------------------------------------------------------
# Shell sözdizimi
# ---------------------------------------------------------------------------

def check_shell_syntax(path: pathlib.Path) -> str | None:
    """bash -n başarısızsa hata mesajı döndür, yoksa None."""
    result = subprocess.run(
        ["bash", "-n", str(path)],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        return result.stderr.strip() or f"bash -n hata kodu: {result.returncode}"
    return None


# ---------------------------------------------------------------------------
# import çıkarma
# ---------------------------------------------------------------------------

def extract_imports(path: pathlib.Path) -> set[str]:
    """Python dosyasından en üst seviye import köklerini çıkar."""
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                names.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names


def third_party_packages(imports: set[str]) -> set[str]:
    """stdlib, local modüller ve pre-installed filtrelendikten sonra pip paket adlarını döndür."""
    pkgs: set[str] = set()
    for name in imports:
        if name in _STDLIB or name in _LOCAL_MODULES or _is_repo_module(name):
            continue
        pkg = _IMPORT_TO_PKG.get(name, name.lower())
        if pkg not in _PRE_INSTALLED:
            pkgs.add(pkg)
    return pkgs


def expand_with_transitive(packages: set[str]) -> set[str]:
    """Kurulu paket setini dolaydan gelen bağimlılıklarla genişlet.

    Örn: {fastapi} -> {fastapi, pydantic, starlette, anyio, typing-extensions}
    """
    expanded = set(packages)
    for pkg in packages:
        expanded.update(_TRANSITIVE_DEPS.get(pkg, frozenset()))
    return expanded


# ---------------------------------------------------------------------------
# pip install ayrıştırma
# ---------------------------------------------------------------------------

def extract_pip_packages(path: pathlib.Path) -> set[str]:
    """bash betiğindeki pip install satırlarından paket kök adlarını çıkar."""
    text = path.read_text(encoding="utf-8", errors="replace")
    # \ satır devamını birleştir: her çok satırlı pip install tek satır olarak işlenir
    text = re.sub(r'\\\n', ' ', text)
    packages: set[str] = set()
    for line in text.splitlines():
        if "pip install" not in line:
            continue
        after = re.split(r"pip install", line, maxsplit=1)[1]
        for tok in re.split(r"\s+", after.strip()):
            tok = tok.strip("\"'\\\\")   # strip quotes and backslash
            if not tok or tok.startswith("-") or tok.startswith("$"):
                continue
            # paket[extra]>=1.0  ->  paket   (normalize _ to -)
            base = re.split(r"[\[>=<!@]", tok)[0].lower().replace("_", "-")
            if base:
                packages.add(base)
    return packages


# ---------------------------------------------------------------------------
# Dal adı çıkarma
# ---------------------------------------------------------------------------

def extract_branch_refs(path: pathlib.Path) -> list[BranchRef]:
    """BRANCH= atamalarından ve raw.githubusercontent.com URL'lerinden dal adlarını çıkar."""
    text = path.read_text(encoding="utf-8", errors="replace")
    refs: list[BranchRef] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        # BRANCH="some-name"
        for m in re.finditer(r'\bBRANCH\s*=\s*["\']([\.\.\-\w/]+)["\']', line):
            refs.append(BranchRef(m.group(1), lineno))
        # raw.githubusercontent.com/owner/repo/BRANCH/...
        for m in re.finditer(
            r"raw\.githubusercontent\.com/[^/\s]+/[^/\s]+/([^\s/]+)/", line
        ):
            branch = m.group(1)
            # commit SHA (40 hex) değil ise dal adı sayılır
            if not re.fullmatch(r"[0-9a-f]{40}", branch):
                refs.append(BranchRef(branch, lineno))
    return refs


def is_temp_branch(name: str) -> bool:
    """Geçici (kalıcı olmayan) dal adı mı?"""
    if name in _ALLOWED_BRANCHES:
        return False
    if _TEMP_BRANCH_PREFIX.match(name):
        return True
    # hash benzeri kısaltılmış oturum son eki (örn. claude/project-thread-gu5zbw)
    if "/" in name and _HASH_SUFFIX.search(name.split("/")[-1]):
        return True
    return False


# ---------------------------------------------------------------------------
# 16x çözünürlük
# ---------------------------------------------------------------------------

def find_bad_resolutions(path: pathlib.Path) -> list[ResolutionBug]:
    """16'ya bölünemeyen width, height çiftlerini döndür."""
    source = path.read_text(encoding="utf-8", errors="replace")
    bugs: list[ResolutionBug] = []
    for lineno, line in enumerate(source.splitlines(), 1):
        m = re.search(r"\bwidth\s*,\s*height\s*=\s*(\d+)\s*,\s*(\d+)", line)
        if m:
            w, h = int(m.group(1)), int(m.group(2))
            if w % 16 != 0 or h % 16 != 0:
                bugs.append(ResolutionBug(w, h, lineno))
        m2 = re.search(r"\bheight\s*,\s*width\s*=\s*(\d+)\s*,\s*(\d+)", line)
        if m2:
            h, w = int(m2.group(1)), int(m2.group(2))
            if w % 16 != 0 or h % 16 != 0:
                bugs.append(ResolutionBug(w, h, lineno))
    return bugs


# ---------------------------------------------------------------------------
# Geçici dosya sızıntısı
# ---------------------------------------------------------------------------

class _LeakVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.leaks: list[TempLeak] = []

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._check(node)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._check(node)
        self.generic_visit(node)

    def _check(self, fn: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        tmpdir_lines: list[int] = []
        for n in ast.walk(fn):
            if not isinstance(n, ast.Call):
                continue
            fname = ""
            if isinstance(n.func, ast.Attribute):
                fname = n.func.attr
            elif isinstance(n.func, ast.Name):
                fname = n.func.id
            if fname in ("mkdtemp", "mkstemp"):
                tmpdir_lines.append(n.lineno)

        if not tmpdir_lines:
            return

        protected = False
        for n in ast.walk(fn):
            # (1) try/finally içinde rmtree/unlink/cleanup
            if isinstance(n, ast.Try) and n.finalbody:
                for stmt in n.finalbody:
                    for inner in ast.walk(stmt):
                        if isinstance(inner, ast.Call):
                            attr = ""
                            if isinstance(inner.func, ast.Attribute):
                                attr = inner.func.attr
                            elif isinstance(inner.func, ast.Name):
                                attr = inner.func.id
                            if attr in ("rmtree", "unlink", "cleanup", "close"):
                                protected = True
            # (2) with TemporaryDirectory() as ...
            elif isinstance(n, ast.With):
                for item in n.items:
                    if isinstance(item.context_expr, ast.Call):
                        func = item.context_expr.func
                        cname = ""
                        if isinstance(func, ast.Attribute):
                            cname = func.attr
                        elif isinstance(func, ast.Name):
                            cname = func.id
                        if cname == "TemporaryDirectory":
                            protected = True

        if not protected:
            for ln in tmpdir_lines:
                self.leaks.append(TempLeak(ln, fn.name))


def find_temp_leaks(path: pathlib.Path) -> list[TempLeak]:
    """Korumasız mkdtemp()/mkstemp() çağrılarını (lineno, function) listesi olarak döndür."""
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    v = _LeakVisitor()
    v.visit(tree)
    return v.leaks
