#!/usr/bin/env python3
"""Son Fener karakter/isik kanonu: TEK KAYNAK.

Pit'in gorunusu, goz ifadesi, govde katiligi ve ayin yumusakligi burada
BIR KEZ tanimlanir.  prompts.json ve video/otonom/planlayici.py ayni metni
buradan alir; iki yerde farkli tarif kalmasin diye `dogrula()` bunu kontrol
eder ve CI'da sifir disi kodla duser.

Neden pozitif ve promptun BASINDA: hizli/turbo modda CFG=1.0 ve CFG<=1 iken
negatif prompt etkisizdir (generate.py bunu her koşuda uyariyor).  Bu yuzden
"no angry eyes" gibi olumsuz yazmak ise yaramaz, hatta istenmeyeni cagirir;
kisit olumlu cumleyle ve basta yazilir.

Kullanim:
    python3 kanon.py                 # prompts.json'u dogrula
    python3 kanon.py --dry-run       # ayni dogrulama, hicbir dosyayi yazmaz
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

# --- TEK SABIT: Pit'in birebir tarifi -------------------------------------
# prompts.json'da Pit'in GORUNDUGU her klipte bu metin birebir ayni gecer.
# Pit'in gorunmedigi klipler (uzak hava cekimleri vb.) tarifi ICERMEZ --
# yoksa model bos goge ikinci bir robot cizmeye calisiyor.
PIT_TARIFI = (
    'Pit, a small round orange robot: glossy burnt-orange egg-shaped body '
    'that always stays rigid and intact with no squashing or stretching, '
    'matte black visor face, two glowing cyan triangular eyes that are '
    'always wide, round and friendly with a cheerful curious expression, '
    'never narrowed and never angry, short orange arms and feet, no antenna. '
)

# --- Kanonun parcalari (planlayici.py gibi genel ureticiler icin) ----------
# Pit'e ozel olmayan projelerde ayni kurallar bu parcalarla kurulur.
GOVDE_KURALI = ('body that always stays rigid and intact with no squashing or '
                'stretching')
IFADE_KURALI = ('eyes that are always wide, round and friendly with a cheerful '
                'curious expression, never narrowed and never angry')
AY_KURALI = 'a soft pale moon of gentle glow'

# Yasak: cizgi film gibi parlak ay.  Kanonu bozan eski ifadeler.
ABARTILI_AY = re.compile(
    r'glowing full moon|bright full moon|huge full moon|giant moon|blazing moon',
    re.I)

# Pit'in adi gectigi halde tarifin eksik oldugu klipleri yakalamak icin.
PIT_ADI = re.compile(r'\bPit\b')

VARSAYILAN_PROMPTS = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                  'prompts.json')


def klipleri_oku(yol: str) -> list[dict]:
    with open(yol, encoding='utf-8') as f:
        veri = json.load(f)
    return veri['klipler'] if isinstance(veri, dict) else veri


def dogrula(yol: str = VARSAYILAN_PROMPTS, yaz=print) -> int:
    """prompts.json kanona uyuyor mu?  0 = tamam, 1 = bozuk."""
    klipler = klipleri_oku(yol)
    tam, pitli, tarifsiz = [], [], []
    varyantlar: dict[str, list[str]] = {}
    abartili_ay = []

    for k in klipler:
        cid, p = k['id'], k['prompt']
        if PIT_TARIFI.strip() in p:
            tam.append(cid)
        if PIT_ADI.search(p):
            pitli.append(cid)
        else:
            tarifsiz.append(cid)
        # Tarif benzeri her blogu topla: birden fazla varyant cikmamali.
        for m in re.finditer(r'Pit, a small round orange robot.*?(?:antenna|feet)\.',
                             p, re.S):
            varyantlar.setdefault(m.group(0), []).append(cid)
        if ABARTILI_AY.search(p):
            abartili_ay.append(cid)

    eksik = sorted(set(pitli) - set(tam))
    hata = 0

    yaz('klip sayisi            : %d' % len(klipler))
    yaz('Pit gorunen klip       : %d' % len(pitli))
    yaz('tam kanon iceren       : %d' % len(tam))
    yaz('Pit gecmeyen (tarifsiz): %d' % len(tarifsiz))
    yaz('farkli tarif varyanti  : %d (1 olmali)' % len(varyantlar))

    if len(varyantlar) > 1:
        hata = 1
        yaz('[X] Birden fazla Pit tarifi var:')
        for v, idler in varyantlar.items():
            yaz('    %2d klip -> %s...' % (len(idler), v[:72]))
    if eksik:
        hata = 1
        yaz('[X] Pit geciyor ama tarif eksik: %s' % ', '.join(eksik))
    if abartili_ay:
        hata = 1
        yaz('[X] Abartili/cizgi film ay ifadesi kalmis: %s'
            % ', '.join(abartili_ay))

    if not hata:
        yaz('[OK] Kanon tek ve butun: tarif 1 varyant, eksik yok, ay yumusak.')
    return hata


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--prompts', default=VARSAYILAN_PROMPTS)
    ap.add_argument('--dry-run', action='store_true',
                    help='Hicbir dosya yazilmaz (zaten salt okunur; CI icin).')
    a = ap.parse_args(argv)
    return dogrula(a.prompts)


if __name__ == '__main__':
    sys.exit(main())
