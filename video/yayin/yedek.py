"""Her videonun ikinci kopyasi (proje klasoru). Yalnizca KOPYALAR; hicbir seyi silmez/ustune yazmaz."""
import os, shutil


def kopyala(mp4, ayar, log=print):
    """-> yedek yolu | None (kapali / proje klasoru yok). Ayni ad+boyut varsa atlar."""
    kok = (ayar.get('yedek_dizin') or '').rstrip('/')
    if not kok:
        return None
    if not os.path.isdir(os.path.dirname(kok)):
        log('   uyari: yedek dizini yok (%s), kopya atlandi' % os.path.dirname(kok))
        return None
    hedef = os.path.join(kok, ayar['kanal'], os.path.basename(mp4))
    if os.path.exists(hedef):
        if os.path.getsize(hedef) == os.path.getsize(mp4):
            return hedef
        base, uz = os.path.splitext(hedef)          # farkli icerik: eskisini ezme, yeni ad ver
        i = 2
        while os.path.exists('%s_%d%s' % (base, i, uz)):
            i += 1
        hedef = '%s_%d%s' % (base, i, uz)
    os.makedirs(os.path.dirname(hedef), exist_ok=True)
    shutil.copy2(mp4, hedef)
    log('   yedek: %s' % hedef)
    return hedef
