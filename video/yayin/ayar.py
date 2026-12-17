"""Kanal ayari: kanallar/<kanal>.json okur ve dogrular."""
import json, os, re

KOK = os.path.dirname(os.path.abspath(__file__))
KANAL_DIZIN = os.path.join(KOK, 'kanallar')
PLATFORMLAR = ('youtube', 'tiktok', 'instagram')

VARSAYILAN = {
    'gorunen_ad': '', 'dil': 'tr', 'onay': True,           # onay=True: Mert onaylamadan hicbir sey yayinlanmaz
    'saat': '18:00', 'saat_dilimi': 'Europe/Istanbul', 'gunluk_adet': 1,
    'bolum_klasoru': 'video/outputs/otonom',
    'yedek_dizin': '/mnt/project-files/yayin',   # her bitmis videonun 2. kopyasi; '' = kapali
    'baslik_sablonu': '{baslik}',
    'aciklama_sablonu': '{ozet}\n\n{hashtagler}',
    'sabit_etiketler': [], 'sabit_hashtagler': [],
    'platformlar': {},
}
PLATFORM_VARSAYILAN = {
    'youtube': {'acik': False, 'gizlilik': 'public', 'kategori_id': '1', 'cocuklara_ozel': False,
                'zamanli_yayin': True},   # private yukle + publishAt (saatte kendi yayinlanir)
    'tiktok': {'acik': False, 'mod': 'taslak'},   # taslak = TikTok gelen kutusu; 'dogrudan' denetimli uygulama ister
    'instagram': {'acik': False, 'video_url_taban': ''},  # Instagram videoyu herkese acik URL'den ceker
}


class AyarHatasi(ValueError):
    pass


def yukle(kanal, dizin=None):
    dizin = dizin or KANAL_DIZIN
    yol = kanal if kanal.endswith('.json') else os.path.join(dizin, kanal + '.json')
    if not os.path.isfile(yol):
        mevcut = ', '.join(kanallar(dizin)) or '-'
        raise AyarHatasi('kanal ayari yok: %s (mevcut: %s)' % (yol, mevcut))
    with open(yol, encoding='utf-8') as f:
        ham = json.load(f)
    a = {**VARSAYILAN, **ham}
    a['platformlar'] = {p: {**PLATFORM_VARSAYILAN[p], **(ham.get('platformlar', {}).get(p) or {})}
                        for p in PLATFORMLAR}
    a['kanal'] = os.path.splitext(os.path.basename(yol))[0]
    hatalar = dogrula(a)
    if hatalar:
        raise AyarHatasi('%s: %s' % (a['kanal'], '; '.join(hatalar)))
    return a


def kanallar(dizin=None):
    dizin = dizin or KANAL_DIZIN
    if not os.path.isdir(dizin):
        return []
    return sorted(f[:-5] for f in os.listdir(dizin) if f.endswith('.json') and not f.startswith('_'))


def dogrula(a):
    h = []
    if not re.fullmatch(r'([01]\d|2[0-3]):[0-5]\d', str(a['saat'])):
        h.append('saat HH:MM olmali')
    if not isinstance(a['gunluk_adet'], int) or not 1 <= a['gunluk_adet'] <= 10:
        h.append('gunluk_adet 1-10 olmali')
    if not any(p['acik'] for p in a['platformlar'].values()):
        h.append('en az bir platform "acik": true olmali')
    y = a['platformlar']['youtube']
    if y['gizlilik'] not in ('public', 'unlisted', 'private'):
        h.append('youtube.gizlilik public|unlisted|private')
    if a['platformlar']['tiktok']['mod'] not in ('taslak', 'dogrudan'):
        h.append('tiktok.mod taslak|dogrudan')
    for s in ('baslik_sablonu', 'aciklama_sablonu'):
        if not isinstance(a[s], str) or not a[s]:
            h.append('%s bos olamaz' % s)
    return h
