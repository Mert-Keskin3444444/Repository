"""Aynı dosyada iki kez verilen ad ilkini sessizce ezer.

"INSAN_YUZU" önce denetçiye sorulan soruydu, aşağıda bulucuya verilen "a human face." sözü oldu: hayvanlı her sahnede kişinin yüzü denetçiye soru değil bu sözle
soruldu, bozuk yüz yakından çizilmeden geçebildi (31 Aralık). Python bunu söylemez, burada dosyalar tek tek okunur."""
import ast
import collections
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
DOSYALAR = sorted([*KOK.glob("video/**/*.py"), *KOK.glob("tests/*.py")])


def _ezilenler(metin: str) -> list[str]:
    """Dosyanın en üst düzeyinde ikinci kez verilen sabit, işlev ve sınıf adları. Kendi eski değerinden kurulan ("_X = re.compile(_X)") ezme sayılmaz."""
    gorulen, ezilen = collections.Counter(), []
    for n in ast.parse(metin).body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            adlar, deger = [n.name], None
        elif isinstance(n, (ast.Assign, ast.AnnAssign)) and n.value:
            hedef = n.targets if isinstance(n, ast.Assign) else [n.target]
            adlar, deger = [y.id for x in hedef for y in ([x] if isinstance(x, ast.Name) else getattr(x, "elts", [])) if isinstance(y, ast.Name) and (y.id[0] == "_" or y.id.isupper())], n.value
        else:
            continue
        kendi = {y.id for y in ast.walk(deger) if isinstance(y, ast.Name)} if deger else set()
        ezilen += [a for a in adlar if a != "_" and gorulen[a] and a not in kendi]
        gorulen.update(adlar)
    return ezilen


def test_ezilen_ad_yakalanir():
    assert _ezilenler("A = 1\nB, A = 2, 3") == ["A"] and _ezilenler("def f(): pass\ndef f(): pass") == ["f"]
    assert _ezilenler("_X = 'a'\n_X = f'{_X}b'\nkare = 1\nkare = 2") == []


@pytest.mark.parametrize("dosya", DOSYALAR, ids=lambda p: str(p.relative_to(KOK)))
def test_ust_duzey_ad_iki_kez_verilmez(dosya):
    assert _ezilenler(dosya.read_text(encoding="utf-8")) == []
