"""Kuyruk ogesini platformlara yukler (cift yayin korumali)."""
import datetime, os

from . import instagram, metin, tiktok, youtube
from .ag import AgHatasi
from .kimlik import KimlikHatasi

MODULLER = {'youtube': youtube, 'tiktok': tiktok, 'instagram': instagram}
UTC = datetime.timezone.utc


def platform_yukle(ag, ad, o, ayar, log=print):
    mod, pa = MODULLER[ad], ayar['platformlar'][ad]
    m = metin.platform_icin(o['metin'], ad)
    m = {**o['metin'], **m}
    z = datetime.datetime.fromisoformat(o['zaman'])
    if ad == 'youtube':
        return mod.yukle(ag, o['kanal'], o['mp4'], m, pa, yayin_zamani=z if z > datetime.datetime.now(UTC) else None, log=log)
    return mod.yukle(ag, o['kanal'], o['mp4'], m, pa, log=log)


def isle(ag, o, ayar, log=print, kuyruk=None):
    """Tek ogeyi dener; basarili platformlari atlar. Durumu gunceller, True = hepsi tamam."""
    if not os.path.isfile(o['mp4']):
        o['durum'], o['hatalar']['dosya'] = 'hata', 'mp4 bulunamadi: %s' % o['mp4']
        return False
    acik = [p for p, a in ayar['platformlar'].items() if a['acik']]
    o['deneme'] += 1
    for p in acik:
        if p in o['sonuclar']:
            continue
        log('-> %s [%s] %s' % (p, o['id'], o['metin']['baslik'][:60]))
        try:
            o['sonuclar'][p] = platform_yukle(ag, p, o, ayar, log)
            o['hatalar'].pop(p, None)
        except (AgHatasi, KimlikHatasi, OSError) as e:
            o['hatalar'][p] = str(e)[:500]
            log('   HATA %s: %s' % (p, o['hatalar'][p]))
        if kuyruk and not ag.kuru:
            kuyruk.kaydet()                 # her platformdan sonra kaydet: cokerse tekrar yuklenmez
    tamam = all(p in o['sonuclar'] for p in acik)
    o['durum'] = 'yuklendi' if tamam else ('hata' if o['deneme'] >= 3 else 'onaylandi')
    return tamam
