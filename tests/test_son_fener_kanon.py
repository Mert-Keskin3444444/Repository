"""Son Fener karakter kanonu CI kapisi.

prompts.json'da Pit'in tarifi TEK varyant olmali ve Pit'in gectigi hicbir
klipte eksik kalmamali; abartili/cizgi film gibi parlak ay ifadesi
kalmamali.  Hizli modda CFG=1 oldugu icin negatif prompt etkisiz; kanon
sadece pozitif metinle tutuluyor, bu yuzden metnin birebir ayni olmasi sart.
"""
import importlib.util
import json
import os
import re

import pytest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KANON_YOLU = os.path.join(KOK, 'video', 'son_fener', 'kanon.py')
PROMPTS_YOLU = os.path.join(KOK, 'video', 'son_fener', 'prompts.json')


def _kanon():
    spec = importlib.util.spec_from_file_location('sf_kanon', KANON_YOLU)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope='module')
def kanon():
    if not os.path.exists(KANON_YOLU):
        pytest.skip('kanon.py yok')
    return _kanon()


@pytest.fixture(scope='module')
def klipler(kanon):
    if not os.path.exists(PROMPTS_YOLU):
        pytest.skip('prompts.json yok')
    return kanon.klipleri_oku(PROMPTS_YOLU)


def test_tarif_tek_varyant(kanon, klipler):
    varyantlar = set()
    for k in klipler:
        for m in kanon.TARIF_DESENI.finditer(k['prompt']):
            varyantlar.add(m.group(0))
    assert len(varyantlar) == 1, (
        'Pit icin %d farkli tarif var, 1 olmali' % len(varyantlar))


def test_pit_gecen_her_klipte_tarif_var(kanon, klipler):
    eksik = [k['id'] for k in klipler
             if kanon.PIT_ADI.search(k['prompt'])
             and kanon.PIT_TARIFI.strip() not in k['prompt']]
    assert not eksik, 'tarifi eksik klipler: %s' % ', '.join(eksik)


def test_pozitif_promptta_olumsuz_sozcuk_yok(kanon, klipler):
    """CFG=1'de "no antenna" modele "antenna", "never angry" ise "angry" diye
    okunuyor; kanonun tamami bu yuzden olumlu yazilir."""
    kotu = [k['id'] for k in klipler
            if kanon.OLUMSUZ_SOZCUK.search(k['prompt'])]
    assert not kotu, ('pozitif promptta olumsuz sozcuk var: %s'
                      % ', '.join(kotu[:10]))


def test_anten_sozcugu_gecmiyor(kanon, klipler):
    """Kanonda anten yok; sozcuk prompta girdigi anda model anteni ciziyor."""
    kotu = [k['id'] for k in klipler if kanon.ANTEN_SOZCUGU.search(k['prompt'])]
    assert not kotu, 'anten gecen klipler: %s' % ', '.join(kotu)


def test_kafa_ve_govde_ayni_turuncu_kubbe_tepe(kanon):
    """s1_02 son karede kafa krem/beyaza kaydi, s4_02'de kafa ustunde top cikti."""
    assert kanon.BAS_GOVDE_RENGI in kanon.PIT_TARIFI
    assert kanon.KAFA_KURALI in kanon.PIT_TARIFI


def test_fener_isigi_kompakt_ve_ince_isin(kanon, klipler):
    """s3_01-s3_02'de fener isigi ay gibi devlesti; 'volumetric light pouring' yasak."""
    kotu = [k['id'] for k in klipler if kanon.ESKI_FENER.search(k['prompt'])]
    assert not kotu, 'genis fener isigi ifadesi kalmis: %s' % ', '.join(kotu)
    # acik gece kilidi (yumusak ay) tasiyan klipler: fener isigi kompakt tariflenmeli
    gece = [k for k in klipler if kanon.AY_KURALI in k['prompt']]
    assert gece
    eksik = [k['id'] for k in gece if kanon.FENER_ODASI not in k['prompt']]
    assert not eksik, 'kompakt fener isigi eksik: %s' % ', '.join(eksik)


def test_abartili_ay_yok(kanon, klipler):
    kotu = [k['id'] for k in klipler if kanon.ABARTILI_AY.search(k['prompt'])]
    assert not kotu, 'parlak/cizgi film ay ifadesi kalmis: %s' % ', '.join(kotu)


def test_kanon_parcalari_tarifin_icinde(kanon):
    """planlayici.py bu parcalari kullaniyor; metin kaymasin."""
    for parca in (kanon.GOVDE_KURALI, kanon.IFADE_KURALI):
        assert parca in kanon.PIT_TARIFI, '%r tarifle uyusmuyor' % parca[:40]


def test_dogrula_bozuk_dosyayi_yakalar(kanon, klipler, tmp_path):
    """Kapi bos degil: tarifi bozunca dusmeli."""
    bozuk = json.loads(json.dumps(klipler))
    for k in bozuk:
        if kanon.PIT_TARIFI.strip() in k['prompt']:
            k['prompt'] = k['prompt'].replace(
                'a completely smooth round orange dome top', 'a thin antenna')
            break
    yol = tmp_path / 'bozuk.json'
    yol.write_text(json.dumps(bozuk), encoding='utf-8')
    assert kanon.dogrula(str(yol), yaz=lambda *a, **k: None) == 1
