#!/usr/bin/env python3
"""Komut satiri: tek cumle -> hazir 1080p60 Shorts bolumu.

En kisa hali (tema/karakter otomatik cikarilir, daginik Turkce de olur):
    python video/otonom_bolum.py "bi kedi uzaya cıksın komik olsun"

Tam hali:
    python video/otonom_bolum.py --konu "Kucuk bir robot sonen feneri yeniden yakmak ister." \\
        --tema masal --karakter "Pit, turuncu kucuk robot" --bolum-no 1 --dry-run
"""
import argparse, sys

from . import __version__
from . import planlayici as P
from .hat import Hat, HatHatasi


def parser():
    ap = argparse.ArgumentParser(
        prog='otonom_bolum.py',
        description='Tek cumlelik konudan tam otonom ~60 sn 1080p60 YouTube Shorts bolumu.')
    ap.add_argument('istek', nargs='*',
                    help='serbest Turkce istek, or. "karanlik ormanda kayip cocuk" (--konu yerine)')
    ap.add_argument('--konu', default='', help='tek cumlelik hikaye fikri (istege esdeger)')
    ap.add_argument('--tema', default='oto', choices=('oto',) + P.TEMA_ADLARI,
                    help='oto (varsayilan): istekten cikarilir')
    ap.add_argument('--karakter', default='',
                    help='ana karakter: "Ad, gorsel tarif". Bos ise istekten cikarilir')
    ap.add_argument('--karakter-en', dest='karakter_en', default='',
                    help='karakterin Ingilizce gorsel tarifi (video promptu icin; daha tutarli)')
    ap.add_argument('--bolum-no', dest='bolum_no', type=int, default=1)
    ap.add_argument('--dry-run', dest='dry_run', action='store_true',
                    help="GPU kullanmadan plan dosyalarini uret ve tum komut zincirini dogrula")
    ap.add_argument('--cikti', default='',
                    help='bolum klasoru (varsayilan video/outputs/otonom/bolum_NN_<konu>)')
    ap.add_argument('--asamalar', default='1,2,3,4',
                    help='calisacak asamalar, or. "3,4" (plan her zaman yazilir)')
    ap.add_argument('--llm', choices=('oto', 'kapali', 'zorunlu'), default='oto',
                    help='oto: yerel vLLM varsa kullan, yoksa sablon')
    ap.add_argument('--vllm-url', dest='vllm_url', default=P.VLLM_VARSAYILAN)
    ap.add_argument('--vllm-model', dest='vllm_model', default='')
    ap.add_argument('--tohum', type=int, default=None, help='varsayilan: konudan turetilir')
    ap.add_argument('--anlatici-profil', dest='anlatici_profil', default='',
                    help='tts.py --profil degeri (varsayilan temaya gore)')
    ap.add_argument('--retry', type=int, default=1, help='qc reddinde yeniden uretim sayisi')
    ap.add_argument('--ham-final', dest='ham_final', action='store_true',
                    help='buyutmeyi atla, finali ham 480p kliplerden kur (hizli onizleme)')
    ap.add_argument('--derlemesiz', action='store_true', help='batch.py --derle verme')
    ap.add_argument('--kilit', default=None,
                    help='GPU kuyruk betigi (varsayilan /workspace/son_fener/gpu_kilit.sh varsa); '
                         '"" kapatir')
    ap.add_argument('--python', default='', help='alt surecler icin python yolu')
    ap.add_argument('--yeniden', action='store_true', help='var olan ciktilari da bastan uret')
    ap.add_argument('--version', action='version', version='%(prog)s ' + __version__)
    return ap


def main(argv=None):
    ap = parser()
    a = ap.parse_args(argv)
    a.konu = (a.konu or ' '.join(a.istek)).strip()
    if not a.konu:
        ap.error('bir istek yazin, or. otonom_bolum.py "bi kedi uzaya cıksın komik olsun"')
    if a.tema == 'oto':
        a.tema = None
    try:
        a.asamalar = sorted({int(x) for x in a.asamalar.split(',') if x.strip()})
    except ValueError:
        ap.error('--asamalar virgulle ayrilmis sayilar olmali, or. 1,2,3,4')
    if not set(a.asamalar) <= {1, 2, 3, 4}:
        ap.error('--asamalar yalnizca 1-4 icerebilir')
    if a.bolum_no < 1:
        ap.error('--bolum-no 1 ya da daha buyuk olmali')

    hat = Hat(a)
    print('== Otonom bolum hatti v%s | bolum %d | tema %s%s'
          % (__version__, a.bolum_no, a.tema or 'oto', ' | DRY-RUN' if a.dry_run else ''),
          flush=True)
    print('   klasor: %s' % hat.kok, flush=True)
    try:
        if a.dry_run:
            hatalar, uyarilar = hat.dogrula()
            for u in uyarilar:
                print('    ? ' + u)
            if hatalar:
                print('\n[x] dogrulama BASARISIZ (%d):' % len(hatalar))
                for h in hatalar:
                    print('    ! ' + h)
                return 1
            print('\n[✓] dry-run temiz: plan dosyalari %s altinda, zincir dogrulandi.' % hat.d['plan'])
            print('    Gercek uretim icin ayni komutu --dry-run olmadan podda calistirin.')
            return 0
        return hat.calistir()
    except (HatHatasi, ValueError, RuntimeError) as e:
        print('\n[x] %s' % e, file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print('\n[x] kullanici durdurdu; ayni komutla kaldigi yerden devam eder', file=sys.stderr)
        return 130


if __name__ == '__main__':
    sys.exit(main())
