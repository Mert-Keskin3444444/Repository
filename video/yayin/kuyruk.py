"""Yayin kuyrugu (tek JSON dosya). Durumlar: bekliyor_onay -> onaylandi -> yuklendi | hata; reddedildi.

Her platformun sonucu ayri tutulur: bir platform patlarsa digerleri tekrar yuklenmez (cift yayin yok).
"""
import datetime, hashlib, json, os, tempfile

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CALISMA = '/workspace'      # Runpod: yalnizca burasi pod yeniden baslayinca kalir; kok disk (/root, /tmp) silinir


def varsayilan_yol():
    if os.environ.get('YAYIN_KUYRUK_YOLU'):
        return os.environ['YAYIN_KUYRUK_YOLU']
    if os.path.isdir(CALISMA):
        return os.path.join(CALISMA, 'yayin', 'kuyruk.json')
    return os.path.join(KOK, 'video', 'outputs', 'yayin', 'kuyruk.json')


VARSAYILAN_YOL = varsayilan_yol()
UTC = datetime.timezone.utc
EN_COK_DENEME = 3


def _zd(ad):
    import zoneinfo
    try:
        return zoneinfo.ZoneInfo(ad)
    except Exception:       # tzdata yoksa: Turkiye sabit UTC+3
        return datetime.timezone(datetime.timedelta(hours=3))


def sonraki_zaman(ayar, simdi=None, dolu=()):
    """Kanalin bir sonraki bos yayin saati (UTC aware). dolu: o kanalda zaten planli zamanlar."""
    tz = _zd(ayar['saat_dilimi'])
    simdi = (simdi or datetime.datetime.now(UTC)).astimezone(tz)
    s, d = map(int, ayar['saat'].split(':'))
    gun = simdi.replace(hour=s, minute=d, second=0, microsecond=0)
    sayac = {}
    for z in dolu:
        k = z.astimezone(tz).date()
        sayac[k] = sayac.get(k, 0) + 1
    while gun <= simdi or sayac.get(gun.date(), 0) >= ayar['gunluk_adet']:
        gun += datetime.timedelta(days=1)
    return gun.astimezone(UTC)


class Kuyruk:
    def __init__(self, yol=None):
        self.yol = yol or VARSAYILAN_YOL
        self.ogeler = []
        if os.path.isfile(self.yol):
            with open(self.yol, encoding='utf-8') as f:
                self.ogeler = json.load(f).get('ogeler', [])

    def kaydet(self):
        os.makedirs(os.path.dirname(self.yol), exist_ok=True)
        fd, gecici = tempfile.mkstemp(dir=os.path.dirname(self.yol), suffix='.tmp')
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump({'ogeler': self.ogeler}, f, ensure_ascii=False, indent=1)
        os.replace(gecici, self.yol)        # yarim yazilmis kuyruk dosyasi olmaz

    @staticmethod
    def kimlik(kanal, mp4):
        return hashlib.sha1(('%s|%s' % (kanal, os.path.abspath(mp4))).encode()).hexdigest()[:8]

    def bul(self, oid):
        eslesen = [o for o in self.ogeler if o['id'].startswith(oid)]
        if len(eslesen) != 1:
            raise KeyError('kuyrukta %s: %d eslesme' % (oid, len(eslesen)))
        return eslesen[0]

    def ekle(self, ayar, mp4, metin, simdi=None, zaman=None):
        oid = self.kimlik(ayar['kanal'], mp4)
        if any(o['id'] == oid for o in self.ogeler):
            return None                      # ayni video iki kez eklenmez
        dolu = [datetime.datetime.fromisoformat(o['zaman']) for o in self.ogeler
                if o['kanal'] == ayar['kanal'] and o['durum'] in ('bekliyor_onay', 'onaylandi')]
        z = zaman or sonraki_zaman(ayar, simdi, dolu)
        o = dict(id=oid, kanal=ayar['kanal'], mp4=os.path.abspath(mp4), metin=metin, zaman=z.isoformat(),
                 durum='bekliyor_onay' if ayar['onay'] else 'onaylandi', sonuclar={}, hatalar={}, deneme=0)
        self.ogeler.append(o)
        return o

    def vadesi_gelen(self, simdi=None, onceden_dk=0):
        simdi = simdi or datetime.datetime.now(UTC)
        sinir = simdi + datetime.timedelta(minutes=onceden_dk)
        return [o for o in self.ogeler if o['durum'] == 'onaylandi' and o['deneme'] < EN_COK_DENEME
                and datetime.datetime.fromisoformat(o['zaman']) <= sinir]
