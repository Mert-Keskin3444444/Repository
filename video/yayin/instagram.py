"""Instagram Reels (Instagram Login ile Graph API).

Video ASLA silinmez/tasinmaz: yalnizca KOPYALANIR (yukle_komutu da kopyalayan olmali: rclone copy, tasiyan "move"/"sync" degil).
Kisit: video dosyasi yuklenmez; Instagram videoyu HERKESE ACIK bir URL'den kendisi ceker
(resumable upload yalnizca Facebook Login'de var). Bu yuzden video once herkese acik bir yere konur:
  ayar: video_url_taban (or. https://cdn.ornek.com/shorts/)  +  kopya_dizin (yerel senkron klasoru)
        ya da yukle_komutu (argv listesi, {dosya} yer tutucu; or. ["rclone","copy","{dosya}","r2:shorts"]).
"""
import os, shutil, subprocess, time, urllib.parse

from . import kimlik
from .ag import AgHatasi

GRAPH = 'https://graph.instagram.com/v23.0'


def genel_url(mp4, pa):
    """(url, hazirlayici) - dosyayi herkese acik konuma koyar. Ayar eksikse hata verir."""
    taban = (pa.get('video_url_taban') or '').strip()
    if not taban:
        raise AgHatasi('instagram.video_url_taban ayarsiz: Instagram videoyu herkese acik URL\'den ceker')
    ad = os.path.basename(mp4)
    return taban.rstrip('/') + '/' + urllib.parse.quote(ad)


def yerlestir(mp4, pa, log=print, kuru=False):
    if kuru:
        return
    if pa.get('kopya_dizin'):
        os.makedirs(pa['kopya_dizin'], exist_ok=True)
        hedef = os.path.join(pa['kopya_dizin'], os.path.basename(mp4))
        if os.path.exists(hedef):       # asla uzerine yazma: farkli bir video silinmis olurdu
            if os.path.getsize(hedef) == os.path.getsize(mp4):
                return
            raise AgHatasi('%s zaten var ve farkli bir video; ustune yazilmadi, dosyayi yeniden adlandirin' % hedef)
        shutil.copy2(mp4, hedef)
    elif pa.get('yukle_komutu'):
        subprocess.run([a.replace('{dosya}', mp4) for a in pa['yukle_komutu']], check=True, timeout=1800)
    else:
        log('   not: video_url_taban altina dosyayi kendiniz koyun (kopya_dizin/yukle_komutu yok)')


def yukle(ag, kanal, mp4, m, pa, log=print, bekle=time.sleep):
    url = genel_url(mp4, pa)
    yerlestir(mp4, pa, log, ag.kuru)
    jeton, uid = ('KURU', '0') if ag.kuru else kimlik.instagram_jetonu(ag, kanal)
    _, _, c = ag.istek('POST', '%s/%s/media' % (GRAPH, uid), form=dict(
        media_type='REELS', video_url=url, caption=m['baslik'], share_to_feed='true', access_token=jeton))
    cid = (c or {}).get('id')
    if not cid:
        raise AgHatasi('Instagram container olusmadi: %s' % str(c)[:300])
    durum = 'FINISHED' if ag.kuru else None
    for _ in range(0 if ag.kuru else 40):
        _, _, s = ag.istek('GET', '%s/%s?%s' % (GRAPH, cid, urllib.parse.urlencode(
            dict(fields='status_code,status', access_token=jeton))))
        durum = (s or {}).get('status_code')
        if durum in ('FINISHED', 'ERROR', 'EXPIRED'):
            break
        bekle(15)
    if durum != 'FINISHED':
        raise AgHatasi('Instagram video islenemedi (%s): %s' % (durum, str(s)[:200]))
    _, _, p = ag.istek('POST', '%s/%s/media_publish' % (GRAPH, uid), form=dict(creation_id=cid, access_token=jeton))
    pid = (p or {}).get('id')
    if not pid:
        raise AgHatasi('Instagram yayinlanamadi: %s' % str(p)[:300])
    log('   instagram: reels id %s' % pid)
    return {'platform': 'instagram', 'id': pid, 'video_url': url}
