"""TikTok Content Posting API (v2).

mod 'taslak'   : video TikTok uygulamasindaki gelen kutusuna duser, Mert son "Yayinla"ya basar. Denetimsiz
                 uygulamada da calisir (video.upload kapsami).
mod 'dogrudan' : /video/init/ ile dogrudan paylasim; denetimsiz uygulamada YALNIZCA SELF_ONLY (yalnizca ben).
                 Herkese acik icin TikTok'un uygulama denetimi (audit) gerekir.
"""
import os, time

from . import kimlik
from .ag import AgHatasi

API = 'https://open.tiktokapis.com'
MB = 1024 * 1024


def parcalar(boyut):
    """TikTok kurali: parca 5-64 MB (son parca 128 MB'a kadar); <=64 MB tek parca."""
    if boyut <= 64 * MB:
        return [(0, boyut - 1)]
    p = 32 * MB
    n = boyut // p
    return [(i * p, (i + 1) * p - 1 if i < n - 1 else boyut - 1) for i in range(n)]


def init_govdesi(mod, boyut, m, privacy='SELF_ONLY'):
    pr = parcalar(boyut)
    src = {'source': 'FILE_UPLOAD', 'video_size': boyut,
           'chunk_size': (pr[0][1] - pr[0][0] + 1), 'total_chunk_count': len(pr)}
    if mod == 'taslak':
        return {'source_info': src}
    return {'post_info': {'title': m['baslik'][:2200], 'privacy_level': privacy, 'disable_duet': False,
                          'disable_comment': False, 'disable_stitch': False},
            'source_info': src}


def yukle(ag, kanal, mp4, m, pa, log=print, bekle=time.sleep):
    boyut = os.path.getsize(mp4)
    jeton = 'KURU' if ag.kuru else kimlik.erisim_jetonu(ag, 'tiktok', kanal)
    b = {'Authorization': 'Bearer ' + jeton, 'Content-Type': 'application/json; charset=UTF-8'}
    privacy = 'SELF_ONLY'
    if pa['mod'] == 'dogrudan':
        _, _, ci = ag.istek('POST', API + '/v2/post/publish/creator_info/query/', basliklar=b)
        secenek = ((ci or {}).get('data') or {}).get('privacy_level_options') or ['SELF_ONLY']
        privacy = pa.get('gizlilik') if pa.get('gizlilik') in secenek else secenek[0]
        if privacy == 'SELF_ONLY':
            log('   UYARI: tiktok hesabi yalnizca SELF_ONLY izin veriyor (uygulama denetimsiz); video herkese acik OLMAYACAK')
    yol = '/v2/post/publish/inbox/video/init/' if pa['mod'] == 'taslak' else '/v2/post/publish/video/init/'
    _, _, g = ag.istek('POST', API + yol, basliklar=b, json_govde=init_govdesi(pa['mod'], boyut, m, privacy))
    d = (g or {}).get('data') or {}
    if not d.get('upload_url'):
        if ag.kuru:
            d = {'upload_url': 'https://kuru.invalid/tiktok', 'publish_id': 'KURU'}
        else:
            raise AgHatasi('TikTok init basarisiz: %s' % str(g)[:300])
    with open(mp4, 'rb') as f:
        for bas, son in parcalar(boyut):
            f.seek(bas)
            ag.istek('PUT', d['upload_url'], ham=f.read(son - bas + 1), zaman_asimi=1800,
                     basliklar={'Content-Type': 'video/mp4', 'Content-Range': 'bytes %d-%d/%d' % (bas, son, boyut)})
    durum = 'FINISHED' if ag.kuru else None
    for _ in range(0 if ag.kuru else 30):
        _, _, s = ag.istek('POST', API + '/v2/post/publish/status/fetch/', basliklar=b,
                           json_govde={'publish_id': d['publish_id']})
        durum = ((s or {}).get('data') or {}).get('status')
        if durum in ('PUBLISH_COMPLETE', 'SEND_TO_USER_INBOX', 'FAILED'):
            break
        bekle(10)
    if durum == 'FAILED':
        raise AgHatasi('TikTok isleme hatasi: %s' % str(s)[:300])
    log('   tiktok: %s (%s)' % (durum, pa['mod']))
    return {'platform': 'tiktok', 'id': d['publish_id'], 'durum': durum, 'mod': pa['mod'], 'gizlilik': privacy,
            'not': 'TikTok uygulamasinda gelen kutusundan yayinla' if pa['mod'] == 'taslak' else ''}
