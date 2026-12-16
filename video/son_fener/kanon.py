#!/usr/bin/env python3
"""Son Fener karakter/isik kanonu: TEK KAYNAK.

Pit'in gorunusu, goz ifadesi, govde katiligi ve ayin yumusakligi burada
BIR KEZ tanimlanir.  prompts.json ve video/otonom/planlayici.py ayni metni
buradan alir; iki yerde farkli tarif kalmasin diye `dogrula()` bunu kontrol
eder ve CI'da sifir disi kodla duser.

Neden pozitif ve promptun BASINDA: hizli/turbo modda CFG=1.0 ve CFG<=1 iken
negatif prompt etkisizdir (generate.py bunu her koşuda uyariyor).  Bu yuzden
"no angry eyes" gibi olumsuz yazmak ise yaramaz, hatta istenmeyeni cagirir;
kisit olumlu cumleyle ve basta yazilir.  Bu kural kanonun KENDISI icin de
gecerli: tarifte tek bir "no/never/not/without" bile bulunmamali, cunku metin
kodlayici olumsuzlugu tasimiyor, yalnizca yanindaki sozcugu tasiyor.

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
    'that always keeps its exact shape and proportions, solid, rigid and '
    'intact in every frame, with head and body in the same single bright '
    'glossy orange from top to bottom, matte black visor face, two glowing '
    'cyan rounded eyes that are always wide, round and friendly with a '
    'cheerful curious expression, short arms and feet in the same glossy '
    'burnt-orange as the body, and a completely smooth round orange dome top. '
)

# --- Kanonun parcalari (planlayici.py gibi genel ureticiler icin) ----------
# Pit'e ozel olmayan projelerde ayni kurallar bu parcalarla kurulur.
GOVDE_KURALI = ('body that always keeps its exact shape and proportions, solid, '
                'rigid and intact in every frame')
IFADE_KURALI = ('eyes that are always wide, round and friendly with a cheerful '
                'curious expression')
# Anten sapmasini "no antenna" diye yazmak CFG=1'de tam tersini cagiriyor
# (metin kodlayici "no"yu tasimiyor, "antenna"yi tasiyor).  Istenmeyeni hic
# adlandirmadan, olumlu bir tarifle disarida birakiyoruz.
KAFA_KURALI = 'a completely smooth round orange dome top'
# Kafa kabugu krem/beyaza kayiyordu (s1_02 son kare) ve kafa ustunde kucuk top/anten
# cikintisi olusuyordu (s4_02).  Kafa ve govde ayni tek parlak turuncu olarak, kafa tepesi
# de pozitif bir "kubbe" tarifiyle sabitlenir; bu da tarifin icinde gecer.
BAS_GOVDE_RENGI = ('with head and body in the same single bright glossy orange from top '
                   'to bottom')
# Fener isigi ay gibi devlesiyordu (s3_01-s3_02: fener arkasinda buyuk dokulu disk).
# Isik camli odanin icinde kompakt bir parilti + ince keskin bir isin olarak sinirlanir.
FENER_ODASI = ('a compact warm lantern glow inside the glass room with a thin crisp '
               'light beam')
FENER_GENEL = 'a compact warm lantern glow with a thin crisp light beam'
ESKI_FENER = re.compile(r'volumetric light pouring', re.I)
# Uzuv rengi kayiyor: s2_01'de kollar/bacaklar SIYAH cikti, s1_01'de turuncu.
# DIKKAT, sebep metin DEGIL: iki klip de birebir ayni tarifi kullandi, yani
# fark ornekleme varyansindan geliyor.  Rengi govdenin rengine birebir
# baglamak belirsizligi azaltir ama sorunu cozdugu kanitlanmis degil --
# uzuv rengini klip klip saymaya devam edin.
UZUV_KURALI = 'arms and feet in the same glossy burnt-orange as the body'

# Kanonda anten YOK.  Eski tasarimdan kalma "antenna bulb pulsing" gibi eylem
# cumleleri 3 klipte duruyordu; sozcugun kendisi prompta girdigi anda model
# anteni ciziyor.  Isik vurgusu goze tasindi ("its cyan eyes pulsing brighter").
ANTEN_SOZCUGU = re.compile(r'\bantenna\b|\bantennae\b', re.I)
AY_KURALI = 'a soft pale moon of gentle glow'

# Yasak: cizgi film gibi parlak ay.  Kanonu bozan eski ifadeler.
ABARTILI_AY = re.compile(
    r'glowing full moon|bright full moon|huge full moon|giant moon|blazing moon',
    re.I)

# Hizli modda CFG=1 oldugu icin pozitif promptta olumsuz sozcuk ARAMIYORUZ,
# YASAKLIYORUZ: "no antenna" yazmak modele "antenna" diye okutuyor, "never
# angry" ise "angry" diye.  Kanonun tamami bu yuzden olumlu yazilir.
OLUMSUZ_SOZCUK = re.compile(r'\b(never|no|not|without)\b', re.I)

# Pit'in adi gectigi halde tarifin eksik oldugu klipleri yakalamak icin.
PIT_ADI = re.compile(r'\bPit\b')

# Tarif benzeri her blogu yakalar; birden fazla varyant cikarsa kanon catlamis
# demektir.  Bitis sozcukleri tarifin su anki ve eski sonlarini kapsar.
TARIF_DESENI = re.compile(
    r'Pit, a small round orange robot.*?(?:dome top|head top|antenna|feet)\.', re.S)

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
    olumsuz = []
    antenli = []
    eski_fener = []

    for k in klipler:
        cid, p = k['id'], k['prompt']
        if PIT_TARIFI.strip() in p:
            tam.append(cid)
        if PIT_ADI.search(p):
            pitli.append(cid)
        else:
            tarifsiz.append(cid)
        # Tarif benzeri her blogu topla: birden fazla varyant cikmamali.
        for m in TARIF_DESENI.finditer(p):
            varyantlar.setdefault(m.group(0), []).append(cid)
        if ABARTILI_AY.search(p):
            abartili_ay.append(cid)
        if OLUMSUZ_SOZCUK.search(p):
            olumsuz.append(cid)
        if ANTEN_SOZCUGU.search(p):
            antenli.append(cid)
        if ESKI_FENER.search(p):
            eski_fener.append(cid)

    eksik = sorted(set(pitli) - set(tam))
    hata = 0

    yaz('klip sayisi            : %d' % len(klipler))
    yaz('Pit gorunen klip       : %d' % len(pitli))
    yaz('tam kanon iceren       : %d' % len(tam))
    yaz('Pit gecmeyen (tarifsiz): %d' % len(tarifsiz))
    yaz('farkli tarif varyanti  : %d (1 olmali)' % len(varyantlar))
    yaz('olumsuz sozcuklu klip  : %d (0 olmali)' % len(olumsuz))
    yaz('anten gecen klip       : %d (0 olmali)' % len(antenli))
    yaz('genis fener isigi      : %d (0 olmali)' % len(eski_fener))

    if pitli and len(varyantlar) != 1:
        hata = 1
        yaz('[X] Pit tarifi tam 1 varyant olmali, %d var:' % len(varyantlar))
        for v, idler in varyantlar.items():
            yaz('    %2d klip -> %s...' % (len(idler), v[:72]))
    if eksik:
        hata = 1
        yaz('[X] Pit geciyor ama tarif eksik: %s' % ', '.join(eksik))
    if abartili_ay:
        hata = 1
        yaz('[X] Abartili/cizgi film ay ifadesi kalmis: %s'
            % ', '.join(abartili_ay))
    if olumsuz:
        hata = 1
        yaz('[X] Pozitif promptta olumsuz sozcuk (CFG=1 iken ters teper): %s'
            % ', '.join(olumsuz))
    if eski_fener:
        hata = 1
        yaz('[X] Genis fener isigi ifadesi var (ay gibi devlesiyor): %s'
            % ', '.join(eski_fener))
    if antenli:
        hata = 1
        yaz('[X] "antenna" sozcugu geciyor (kanonda anten yok): %s'
            % ', '.join(antenli))

    if not hata:
        yaz('[OK] Kanon tek ve butun: tarif 1 varyant, eksik yok, ay yumusak, '
            'olumsuz sozcuk yok, anten yok.')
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
