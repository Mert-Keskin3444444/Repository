"""Ag katmani: tek yerden HTTP. --dry-run'da hicbir istek gonderilmez, sahte cevap doner."""
import json, time, urllib.error, urllib.parse, urllib.request


class AgHatasi(RuntimeError):
    def __init__(self, mesaj, kod=None, govde=None):
        super().__init__(mesaj)
        self.kod, self.govde = kod, govde


def _maskele(basliklar):
    return {k: ('***' if k.lower() == 'authorization' else v) for k, v in (basliklar or {}).items()}


class Ag:
    """Gercek HTTP. 429/5xx'te ussel bekleyerek 3 kez dener."""
    kuru = False

    def __init__(self, bekle=time.sleep, log=print):
        self.bekle, self.log = bekle, log

    def istek(self, yontem, url, basliklar=None, json_govde=None, form=None, ham=None, zaman_asimi=120):
        basliklar = dict(basliklar or {})
        veri = ham
        if json_govde is not None:
            veri = json.dumps(json_govde).encode()
            basliklar.setdefault('Content-Type', 'application/json; charset=UTF-8')
        elif form is not None:
            veri = urllib.parse.urlencode(form).encode()
            basliklar.setdefault('Content-Type', 'application/x-www-form-urlencoded')
        son = None
        for deneme in range(3):
            req = urllib.request.Request(url, data=veri, headers=basliklar, method=yontem)
            try:
                with urllib.request.urlopen(req, timeout=zaman_asimi) as r:
                    govde = r.read()
                    return r.status, dict(r.headers), _json_ya_da_ham(govde)
            except urllib.error.HTTPError as e:
                govde = _json_ya_da_ham(e.read())
                if e.code in (429, 500, 502, 503, 504) and deneme < 2:
                    self.bekle(2 ** (deneme + 1))
                    son = e
                    continue
                raise AgHatasi('%s %s -> HTTP %d: %s' % (yontem, url.split('?')[0], e.code, str(govde)[:300]),
                               e.code, govde)
            except urllib.error.URLError as e:
                if deneme < 2:
                    self.bekle(2 ** (deneme + 1))
                    son = e
                    continue
                raise AgHatasi('%s %s -> ag hatasi: %s' % (yontem, url.split('?')[0], e))
        raise AgHatasi('istek basarisiz: %s' % son)


def _json_ya_da_ham(b):
    try:
        return json.loads(b.decode('utf-8')) if b else {}
    except ValueError:
        return b.decode('utf-8', 'replace')


class KuruAg:
    """--dry-run: istegi yazar, platforma gitmez. `cevaplar` {url_parcasi: (status, basliklar, govde)}."""
    kuru = True

    def __init__(self, log=print, cevaplar=None):
        self.log, self.kayit, self.cevaplar = log, [], cevaplar or {}

    def istek(self, yontem, url, basliklar=None, json_govde=None, form=None, ham=None, zaman_asimi=120):
        self.kayit.append((yontem, url))
        self.log('   [kuru] %s %s %s%s' % (yontem, url.split('?')[0], _maskele(basliklar) if basliklar else '',
                                         ' (%d bayt)' % len(ham) if ham else ''))
        for parca, cevap in self.cevaplar.items():
            if parca in url:
                return cevap
        return 200, {'Location': 'https://kuru.invalid/yukle/1'}, {'id': 'KURU', 'data': {'publish_id': 'KURU'},
                                                                  'status_code': 'FINISHED'}
