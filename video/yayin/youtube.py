"""YouTube Data API v3 - videos.insert (resumable). Kota: dogrulanmamis projede gunde ~100 yukleme."""
import datetime, os

from . import kimlik
from .ag import AgHatasi

UPLOAD = 'https://www.googleapis.com/upload/youtube/v3/videos'


def _rfc3339(dt):
    return dt.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def govde(m, pa, yayin_zamani=None):
    """videos.insert JSON govdesi. pa: platform ayari. yayin_zamani: aware datetime ya da None."""
    st = {'privacyStatus': pa['gizlilik'], 'selfDeclaredMadeForKids': bool(pa['cocuklara_ozel']),
          'embeddable': True}
    if yayin_zamani and pa.get('zamanli_yayin') and pa['gizlilik'] == 'public':
        st['privacyStatus'] = 'private'       # YouTube: publishAt icin onceden private olmali
        st['publishAt'] = _rfc3339(yayin_zamani)
    return {'snippet': {'title': m['baslik'], 'description': m['aciklama'], 'tags': m['etiketler'],
                        'categoryId': str(pa['kategori_id']), 'defaultLanguage': 'tr',
                        'defaultAudioLanguage': 'tr'}, 'status': st}


def yukle(ag, kanal, mp4, m, pa, yayin_zamani=None, log=print):
    boyut = os.path.getsize(mp4)
    jeton = 'KURU' if ag.kuru else kimlik.erisim_jetonu(ag, 'youtube', kanal)
    b = {'Authorization': 'Bearer ' + jeton, 'X-Upload-Content-Type': 'video/mp4',
         'X-Upload-Content-Length': str(boyut)}
    _, h, _ = ag.istek('POST', UPLOAD + '?uploadType=resumable&part=snippet,status', basliklar=b,
                       json_govde=govde(m, pa, yayin_zamani))
    url = {k.lower(): v for k, v in h.items()}.get('location')
    if not url:
        raise AgHatasi('YouTube yukleme adresi (Location) donmedi')
    with open(mp4, 'rb') as f:
        veri = f.read()
    _, _, g = ag.istek('PUT', url, basliklar={'Authorization': 'Bearer ' + jeton, 'Content-Type': 'video/mp4'},
                       ham=veri, zaman_asimi=1800)
    vid = g.get('id') if isinstance(g, dict) else None
    if not vid:
        raise AgHatasi('YouTube video id donmedi: %s' % str(g)[:200])
    log('   youtube: https://youtube.com/shorts/%s' % vid)
    return {'platform': 'youtube', 'id': vid, 'url': 'https://youtube.com/shorts/%s' % vid,
            'gizlilik': (g.get('status') or {}).get('privacyStatus') if isinstance(g, dict) else None}
