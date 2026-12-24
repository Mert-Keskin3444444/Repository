"""Bitmis bolumden baslik / aciklama / etiket uretir ve kanal sablonuna oturtur.

Kaynak onceligi: bolum klasorundeki youtube.json (planlayici yazar) -> meta.json -> dosya adi.
Platform sinirlari burada uygulanir (YouTube baslik 100, TikTok 2200, Instagram 2200 / 30 hashtag).
"""
import json, os, re

SINIR = {'youtube': dict(baslik=100, aciklama=4900, etiket_toplam=480),
         'tiktok': dict(baslik=2200, aciklama=2200),
         'instagram': dict(baslik=2200, aciklama=2200, hashtag=30)}


class _Guvenli(dict):
    def __missing__(self, k):
        return ''


def _oku(yol):
    try:
        with open(yol, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _hashtag(s):
    s = re.sub(r'[^\wçğıöşüÇĞİÖŞÜ]', '', str(s).lstrip('#'))
    return '#' + s if s else ''


def _uniq(liste):
    gor, cikti = set(), []
    for x in liste:
        if x and x.lower() not in gor:
            gor.add(x.lower())
            cikti.append(x)
    return cikti


def uret(mp4, ayar, bolum_no=None):
    """-> dict(baslik, aciklama, hashtagler, etiketler, kapak_sn, kaynak). Ag/GPU kullanmaz."""
    klasor = os.path.dirname(os.path.abspath(mp4))
    yt, meta = _oku(os.path.join(klasor, 'youtube.json')), _oku(os.path.join(klasor, 'meta.json'))
    stem = os.path.splitext(os.path.basename(mp4))[0]
    kaynak = 'youtube.json' if yt else ('meta.json' if meta else 'dosya_adi')
    baslik = (yt.get('baslik') or meta.get('konu') or re.sub(r'[_\-]+', ' ', stem)).strip()
    # sablonda {baslik} ham basligi ister; planlayicinin "| Bolum N #Shorts" kuyrugunu koru.
    ozet = meta.get('konu') or (yt.get('aciklama') or '').split('\n\n')[0] or baslik
    bno = bolum_no or yt.get('bolum_no') or meta.get('bolum_no') or ''
    hs = [_hashtag(h) for h in (yt.get('hashtagler') or [])] + [_hashtag(h) for h in ayar['sabit_hashtagler']]
    hs = _uniq([h for h in hs if h])
    etiket = _uniq([str(e) for e in (yt.get('etiketler') or [])] + list(ayar['sabit_etiketler']))
    d = _Guvenli(baslik=baslik, ozet=ozet, bolum=bno, kanal=ayar.get('gorunen_ad', ''),
                 hashtagler=' '.join(hs), tema=yt.get('tema') or meta.get('tema') or '')
    b = ayar['baslik_sablonu'].format_map(d).strip()
    a = re.sub(r'\n{3,}', '\n\n', ayar['aciklama_sablonu'].format_map(d)).strip()
    return dict(baslik=b, aciklama=a, hashtagler=hs, etiketler=etiket,
                kapak_sn=float(yt.get('kapak_saniyesi') or 1.0), kaynak=kaynak)


def _kes(s, n):
    return s if len(s) <= n else s[:n - 1].rstrip() + '…'


def platform_icin(m, platform):
    """Platform sinirlarina sigdirilmis kopya."""
    s = SINIR[platform]
    b, a, hs = m['baslik'], m['aciklama'], m['hashtagler']
    if platform == 'youtube':
        et, top = [], 0
        for e in m['etiketler']:
            if top + len(e) + 1 > s['etiket_toplam']:
                break
            et.append(e)
            top += len(e) + 1
        return dict(baslik=_kes(b, s['baslik']), aciklama=_kes(a, s['aciklama']), etiketler=et)
    if platform == 'instagram':
        govde = a
        if len(hs) > s['hashtag']:      # fazla hashtag'i at: Instagram 30'dan fazlada reddeder
            for h in hs[s['hashtag']:]:
                govde = re.sub(re.escape(h) + r'(?!\w)', '', govde)    # "#deniz" atilirken "#denizalti" bozulmasin
        return dict(baslik=_kes(govde.strip(), s['aciklama']), hashtagler=hs[:s['hashtag']])
    return dict(baslik=_kes(a if a else b, s['aciklama']), hashtagler=hs)   # tiktok: tek metin alani
