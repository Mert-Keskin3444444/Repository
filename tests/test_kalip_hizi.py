"""Metin kalıpları uzun ya da garip noktalamalı cümlede kilitlenmemeli.

"The owl carries the extraordinarily beautiful letter!" cümlesinde `(?:[\\w'-]+\\s*)+` biçimli bir kalıp hiç bitmiyordu: boşluk zorunlu olmayınca uzun söz
her yerinden bölünebilir (29 Aralık). Burada modüllerin bütün kalıplarındaki yinelenen öbekler tek tek, kendi sözcüklerinden kurulan on iki sözlük dizilerle denenir."""
import importlib
import random
import re
import signal
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "video"), str(Path(__file__).resolve().parent.parent / "video" / "runpod")]
SURE = 0.5


class _Kilitlendi(Exception):
    pass


def _dur(*_):
    raise _Kilitlendi


def _kaliplar(x, derin=0):
    if isinstance(x, re.Pattern):
        yield x.pattern
    elif derin < 5 and isinstance(x, (list, tuple, set, frozenset)):
        for y in x:
            yield from _kaliplar(y, derin + 1)
    elif derin < 5 and isinstance(x, dict):
        for y in x.values():
            yield from _kaliplar(y, derin + 1)


def _yinelenenler(kalip: str):
    """Ardında *, + ya da sınırsız {n,} olan parantezler."""
    acik, i, sinif = [], 0, False
    while i < len(kalip):
        c = kalip[i]
        if c == "\\":
            i += 2
            continue
        if sinif:
            sinif = c != "]"
        elif c == "[":
            sinif = True
        elif c == "(":
            acik.append(i)
        elif c == ")" and acik:
            bas = acik.pop()
            if re.match(r"[*+]|\{\d*,\}", kalip[i + 1:]):
                yield kalip[bas:i + 1]
        i += 1


def _kilitlenir(obek: str, zar: random.Random) -> str:
    """Öbeği kilitleyen metin, yoksa ""."""
    try:
        o = re.compile(rf"^(?:{re.sub(r'[(][?]P<[a-z_0-9]+>', '(?:', obek)})+\Z", re.I)
    except re.error:        # dışarıdaki bir gruba bağlı öbek tek başına derlenmez
        return ""
    sozler = [*dict.fromkeys(re.findall(r"[a-zçğıöşü]{2,}", re.sub(r"\\[a-zA-Z]", " ", obek))), "word", "extraordinarily"]
    for _ in range(120):
        i = zar.randrange(len(sozler))
        q = [zar.choice(sozler[max(0, i - 5):i + 6]) for _ in range(zar.choice((1, 2, 12)))]
        metin = zar.choice(("", " ")) + zar.choice((" ", " ", ", ", " and ", "-", "")).join((q * 12)[:12]) + zar.choice((" ", "")) + "\x01"
        signal.setitimer(signal.ITIMER_REAL, SURE)
        try:
            o.match(metin)
        except _Kilitlendi:
            return metin
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)
    return ""


@pytest.fixture
def alarm():
    eski = signal.signal(signal.SIGALRM, _dur)
    yield
    signal.signal(signal.SIGALRM, eski)


@pytest.mark.parametrize("modul", ["otonom_kareler", "otonom_denetci", "otonom_hareket", "otonom_ortam", "otonom_kurgu", "otonom_netlik", "otonom_ayni", "otonom_kirik", "otonom_acik", "otonom_islak", "otonom_kim", "otonom_edilgen"])
def test_kalip_kilitlenmez(modul, alarm):
    zar = random.Random(29)
    kaliplar = {p for ad, x in vars(importlib.import_module(modul)).items() if not ad.startswith("__") for p in _kaliplar(x)}
    obekler = sorted({o for p in kaliplar for o in _yinelenenler(p)})
    assert {o: m for o in obekler if (m := _kilitlenir(o, zar))} == {}


def test_deneme_kilitlenen_kalibi_yakalar(alarm):
    assert _kilitlenir(r"(?:(?!(?:and|on)\b)[\w'’-]+\s*)", random.Random(1))
    assert _kilitlenir(r"(?:[^\s,.]+(?: (?=\w))?)", random.Random(1))
    assert not _kilitlenir(r"(?:[\w'’-]+\s+)", random.Random(1))
