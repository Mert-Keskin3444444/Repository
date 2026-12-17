#!/usr/bin/env python3
"""Komut satiri.  python video/yayinla.py <komut> ...

  kanallar                         ayarli kanallari listele
  dogrula  --kanal K               ayar + kimlik durumu (ag yok)
  tara     --kanal K               bitmis bolumleri bul, kuyruga ekle
  ekle     --kanal K VIDEO.mp4     tek videoyu kuyruga ekle
  liste    [--kanal K]             kuyruk
  onayla ID | reddet ID            onay modunda yayin izni
  calistir [--kanal K] [--dry-run] vadesi gelenleri yukle
  zamanla  --kanal K               cron satiri uret (kurmaz)
  kimlik   durum|giris|instagram   hesap baglama (en son adim)
"""
import argparse, datetime, getpass, glob, os, sys

from . import __version__, ayar as A, hat, kimlik, metin, yedek
from .ag import Ag, KuruAg
from .kuyruk import Kuyruk, UTC, VARSAYILAN_YOL, _zd


def _yerel(z, ayar):
    return datetime.datetime.fromisoformat(z).astimezone(_zd(ayar['saat_dilimi'])).strftime('%d.%m.%Y %H:%M')


def parser():
    ap = argparse.ArgumentParser(prog='yayinla.py', description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--version', action='version', version=__version__)
    ap.add_argument('--kuyruk', default=VARSAYILAN_YOL)
    ap.add_argument('--kanal-dizini', default=None, help=argparse.SUPPRESS)
    sp = ap.add_subparsers(dest='komut', required=True)
    sp.add_parser('kanallar')
    for ad in ('dogrula', 'tara', 'zamanla'):
        sp.add_parser(ad).add_argument('--kanal', required=True)
    e = sp.add_parser('ekle')
    e.add_argument('--kanal', required=True)
    e.add_argument('video')
    e.add_argument('--zaman', help='ISO, or. 2026-12-20T18:00+03:00 (varsayilan: kanalin sonraki saati)')
    e.add_argument('--bolum-no', type=int)
    sp.add_parser('liste').add_argument('--kanal')
    for ad in ('onayla', 'reddet'):
        sp.add_parser(ad).add_argument('id')
    c = sp.add_parser('calistir')
    c.add_argument('--kanal')
    c.add_argument('--dry-run', dest='dry_run', action='store_true',
                   help='hicbir istek gonderme; onay bekleyenler dahil ne olacagini goster')
    c.add_argument('--onceden', type=int, default=0, help='vadeden kac dk once yukle (YouTube publishAt icin: 60)')
    k = sp.add_parser('kimlik')
    k.add_argument('islem', choices=('durum', 'giris', 'instagram'))
    k.add_argument('platform', nargs='?', choices=('youtube', 'tiktok'))
    k.add_argument('--kanal', required=True)
    k.add_argument('--elle', action='store_true', help='adresi elle yapistir (yerel sunucu acilmasin)')
    k.add_argument('--port', type=int, default=8765)
    k.add_argument('--yonlendirme', help='uygulama panelinde kayitli redirect URI')
    return ap


def _ayar(a, kanal):
    return A.yukle(kanal, a.kanal_dizini)


def main(argv=None, log=print, ag=None):
    a = parser().parse_args(argv)
    try:
        return _calistir(a, log, ag)
    except (A.AyarHatasi, KeyError, kimlik.KimlikHatasi) as e:
        log('HATA: %s' % e)
        return 2


def _calistir(a, log, ag):
    q = Kuyruk(a.kuyruk)
    if a.komut == 'kanallar':
        for k in A.kanallar(a.kanal_dizini):
            ay = _ayar(a, k)
            log('%-12s %-14s %s  onay=%s  %s' % (k, ay['gorunen_ad'], ay['saat'], 'evet' if ay['onay'] else 'HAYIR',
                                                 ','.join(p for p, x in ay['platformlar'].items() if x['acik'])))
        return 0
    if a.komut == 'dogrula':
        ay = _ayar(a, a.kanal)
        log('ayar: tamam (%s, her gun %s, onay=%s)' % (ay['gorunen_ad'], ay['saat'], ay['onay']))
        for p, d in kimlik.durum(a.kanal).items():
            log('  %-10s %s%s' % (p, d, '' if ay['platformlar'][p]['acik'] else '  (kapali)'))
        if os.path.isdir('/workspace'):
            for ad, yol in (('kuyruk', os.path.abspath(a.kuyruk)), ('bolum_klasoru', os.path.abspath(ay['bolum_klasoru']))):
                if not yol.startswith('/workspace/'):
                    log('  UYARI %s /workspace disinda (%s): pod yeniden baslayinca silinebilir' % (ad, yol))
        ig = ay['platformlar']['instagram']
        if ig['acik'] and not ig['video_url_taban']:
            log('  UYARI instagram.video_url_taban bos: videoyu herkese acik URL\'ye koymak gerekir')
        return 0
    if a.komut in ('tara', 'ekle'):
        ay = _ayar(a, a.kanal)
        if a.komut == 'ekle':
            dosyalar = [a.video]
        else:
            kok = os.path.abspath(ay['bolum_klasoru'])
            dosyalar = sorted(glob.glob(os.path.join(kok, '*', 'bolum_*_1080p60.mp4')))
        yeni = 0
        for f in dosyalar:
            if not os.path.isfile(f):
                raise KeyError('video yok: %s' % f)
            z = datetime.datetime.fromisoformat(a.zaman) if getattr(a, 'zaman', None) else None
            yedek.kopyala(f, ay, log)
            o = q.ekle(ay, f, metin.uret(f, ay, getattr(a, 'bolum_no', None)), zaman=z)
            if o:
                yeni += 1
                log('+ %s  %s  -> %s  [%s]' % (o['id'], o['metin']['baslik'], _yerel(o['zaman'], ay), o['durum']))
        q.kaydet()
        log('%d yeni, %d zaten kuyrukta' % (yeni, len(dosyalar) - yeni))
        return 0
    if a.komut == 'liste':
        for o in q.ogeler:
            if a.kanal and o['kanal'] != a.kanal:
                continue
            log('%s %-12s %-14s %s  %s %s' % (o['id'], o['kanal'], o['durum'], o['zaman'][:16], o['metin']['baslik'][:50],
                                              ' '.join('%s=%s' % (p, r.get('url') or r.get('durum') or r['id'])
                                                       for p, r in o['sonuclar'].items())))
            for p, h in o['hatalar'].items():
                log('     hata %s: %s' % (p, h[:120]))
        return 0
    if a.komut in ('onayla', 'reddet'):
        o = q.bul(a.id)
        if o['durum'] not in ('bekliyor_onay', 'reddedildi', 'onaylandi'):
            raise KeyError('%s su an %s, degistirilemez' % (o['id'], o['durum']))
        o['durum'] = 'onaylandi' if a.komut == 'onayla' else 'reddedildi'
        q.kaydet()
        log('%s -> %s' % (o['id'], o['durum']))
        return 0
    if a.komut == 'zamanla':
        ay = _ayar(a, a.kanal)
        log('# 15 dakikada bir vadesi gelen onayli videolari yukler (YouTube 1 saat once publishAt ile yuklenir):')
        log('*/15 * * * * cd %s && python3 video/yayinla.py calistir --kanal %s --onceden 60 >> video/outputs/yayin/calistir.log 2>&1'
            % (os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')), a.kanal))
        log('# Uretim icin: her gun %s oncesi bolum hazir olmali: `yayinla.py tara --kanal %s` once calissin.'
            % (ay['saat'], a.kanal))
        return 0
    if a.komut == 'kimlik':
        return _kimlik(a, log, ag)
    if a.komut == 'calistir':
        return _yukle(a, q, log, ag)
    return 1


def _yukle(a, q, log, ag):
    kuru = a.dry_run
    ag = ag or (KuruAg(log) if kuru else Ag(log=log))
    simdi = datetime.datetime.now(UTC)
    if kuru:
        import copy
        oge = [copy.deepcopy(o) for o in q.ogeler if o['durum'] in ('bekliyor_onay', 'onaylandi')]
        for o in oge:
            if o['durum'] == 'bekliyor_onay':
                log('(kuru: %s onay bekliyor - gercek calistirmada ATLANIR)' % o['id'])
                o['durum'] = 'onaylandi'
    else:
        oge = q.vadesi_gelen(simdi, a.onceden)
    oge = [o for o in oge if not a.kanal or o['kanal'] == a.kanal]
    if not oge:
        log('yuklenecek bir sey yok (onayli + vadesi gelmis oge yok)')
        return 0
    hata = 0
    for o in oge:
        ok = hat.isle(ag, o, A.yukle(o['kanal'], a.kanal_dizini), log, None if kuru else q)
        hata += 0 if ok else 1
        if not kuru:
            q.kaydet()
    return 1 if hata and not kuru else 0


def _kimlik(a, log, ag):
    if a.islem == 'durum':
        for p, d in kimlik.durum(a.kanal).items():
            log('%-10s %s' % (p, d))
        return 0
    if a.islem == 'instagram':
        log('Instagram uzun omurlu erisim jetonu (Meta uygulama panelinden "Generate token") ve Instagram kullanici ID:')
        kimlik.instagram_ayarla(a.kanal, getpass.getpass('jeton (gorunmez): '), input('ig_user_id: '))
        log('kaydedildi')
        return 0
    if not a.platform:
        raise KeyError('platform sec: youtube | tiktok')
    kimlik.giris(ag or Ag(log=log), a.platform, a.kanal, port=a.port, elle=a.elle, yonlendirme=a.yonlendirme, log=log)
    return 0


if __name__ == '__main__':
    sys.exit(main())
