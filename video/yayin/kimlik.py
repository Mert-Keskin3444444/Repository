"""Kimlik/OAuth. Sifre HICBIR ZAMAN istenmez; yalnizca kullanicinin kendi tarayicisinda verdigi izinle gelen jeton saklanir.

Jetonlar depoya GIRMEZ: /workspace/.mert_yayin (pod'da) ya da ~/.mert_yayin /<kanal>/<platform>.json (chmod 600), ya da $YAYIN_KIMLIK_DIZIN.
Uygulama anahtarlari (client id/secret) ayni dizinde uygulama_<platform>.json ya da ortam degiskenlerinde:
  YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET, TIKTOK_CLIENT_KEY / TIKTOK_CLIENT_SECRET.
"""
import base64, hashlib, http.server, json, os, secrets, threading, time, urllib.parse, webbrowser

YT_YETKI = 'https://accounts.google.com/o/oauth2/v2/auth'
YT_JETON = 'https://oauth2.googleapis.com/token'
YT_KAPSAM = 'https://www.googleapis.com/auth/youtube.upload'
TT_YETKI = 'https://www.tiktok.com/v2/auth/authorize/'
TT_JETON = 'https://open.tiktokapis.com/v2/oauth/token/'
TT_KAPSAM = 'user.info.basic,video.upload,video.publish'
IG_YENILE = 'https://graph.instagram.com/refresh_access_token'


class KimlikHatasi(RuntimeError):
    pass


def dizin(kanal):
    kok = os.environ.get('YAYIN_KIMLIK_DIZIN')
    if not kok:     # pod'da /root silinir; /workspace kalir
        kok = '/workspace/.mert_yayin' if os.path.isdir('/workspace') else os.path.join(os.path.expanduser('~'), '.mert_yayin')
    return os.path.join(kok, kanal)


def _yol(kanal, ad):
    return os.path.join(dizin(kanal), ad + '.json')


def oku(kanal, ad):
    try:
        with open(_yol(kanal, ad), encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def yaz(kanal, ad, veri):
    os.makedirs(dizin(kanal), mode=0o700, exist_ok=True)
    yol = _yol(kanal, ad)
    fd = os.open(yol, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(veri, f, indent=1)
    os.chmod(yol, 0o600)


def uygulama(kanal, platform):
    """(id, secret) - ortam degiskeni ya da uygulama_<platform>.json."""
    on = {'youtube': 'YOUTUBE_CLIENT', 'tiktok': 'TIKTOK_CLIENT'}[platform]
    k = 'KEY' if platform == 'tiktok' else 'ID'
    i, s = os.environ.get(on + '_' + k), os.environ.get(on + '_SECRET')
    if not (i and s):
        d = oku(kanal, 'uygulama_' + platform) or {}
        i, s = d.get('client_id') or d.get('client_key'), d.get('client_secret')
    if not (i and s):
        raise KimlikHatasi('%s uygulama anahtari yok: %s_%s ve %s_SECRET ayarlayin ya da %s dosyasina yazin'
                           % (platform, on, k, on, _yol(kanal, 'uygulama_' + platform)))
    return i, s


def durum(kanal):
    """{platform: 'hazir'|'eksik: ...'} - ag kullanmaz."""
    cikti = {}
    for p in ('youtube', 'tiktok'):
        try:
            uygulama(kanal, p)
            cikti[p] = 'hazir' if (oku(kanal, p) or {}).get('refresh_token') else 'giris gerekli (kimlik giris %s)' % p
        except KimlikHatasi:
            cikti[p] = 'eksik: uygulama anahtari'
    ig = oku(kanal, 'instagram') or {}
    cikti['instagram'] = 'hazir' if ig.get('access_token') and ig.get('ig_user_id') else 'eksik: jeton (kimlik instagram)'
    return cikti


# ---------- OAuth (yetki kodu + PKCE) ----------
def pkce(tiktok=False):
    v = secrets.token_urlsafe(64)[:96]
    d = hashlib.sha256(v.encode()).digest()
    c = d.hex() if tiktok else base64.urlsafe_b64encode(d).rstrip(b'=').decode()   # TikTok: hex SHA256
    return v, c


def yetki_adresi(platform, kanal, yonlendirme, durum_s, challenge):
    cid, _ = uygulama(kanal, platform)
    if platform == 'youtube':
        q = dict(client_id=cid, redirect_uri=yonlendirme, response_type='code', scope=YT_KAPSAM,
                 access_type='offline', prompt='consent', state=durum_s,
                 code_challenge=challenge, code_challenge_method='S256')
        return YT_YETKI + '?' + urllib.parse.urlencode(q)
    q = dict(client_key=cid, redirect_uri=yonlendirme, response_type='code', scope=TT_KAPSAM, state=durum_s,
             code_challenge=challenge, code_challenge_method='S256')
    return TT_YETKI + '?' + urllib.parse.urlencode(q)


def _yonlendirme_bekle(port, durum_s, sn=300):
    sonuc = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            sonuc['q'] = {k: v[0] for k, v in q.items()}
            self.send_response(200)
            self.send_header('Content-Type', 'text/html; charset=utf-8')
            self.end_headers()
            self.wfile.write('<h3>Tamam, bu sekmeyi kapatabilirsin.</h3>'.encode())

        def log_message(self, *a):
            pass

    sunucu = http.server.HTTPServer(('127.0.0.1', port), H)
    sunucu.timeout = 1
    bit = time.time() + sn
    while 'q' not in sonuc and time.time() < bit:
        sunucu.handle_request()
    sunucu.server_close()
    return sonuc.get('q')


def kod_ayikla(yapistirilan, durum_s):
    q = dict(urllib.parse.parse_qsl(urllib.parse.urlparse(yapistirilan.strip()).query))
    if q.get('state') and q['state'] != durum_s:
        raise KimlikHatasi('state uyusmuyor (baska bir giris denemesi?)')
    if 'code' not in q:
        raise KimlikHatasi('adreste code yok: %s' % q.get('error_description', q.get('error', '?')))
    return q['code']


def jeton_degistir(ag, platform, kanal, kod, yonlendirme, verifier):
    cid, sec = uygulama(kanal, platform)
    if platform == 'youtube':
        form = dict(client_id=cid, client_secret=sec, code=kod, redirect_uri=yonlendirme,
                    grant_type='authorization_code', code_verifier=verifier)
        url = YT_JETON
    else:
        form = dict(client_key=cid, client_secret=sec, code=kod, redirect_uri=yonlendirme,
                    grant_type='authorization_code', code_verifier=verifier)
        url = TT_JETON
    _, _, g = ag.istek('POST', url, form=form)
    if not isinstance(g, dict) or 'access_token' not in g:
        raise KimlikHatasi('jeton alinamadi: %s' % str(g)[:200])
    g['alinma'] = int(time.time())
    yaz(kanal, platform, g)
    return g


def giris(ag, platform, kanal, port=8765, elle=False, yonlendirme=None, girdi=input, log=print):
    """Kullanici tarayicida izin verir. Sifre bize hic gelmez."""
    yonlendirme = yonlendirme or 'http://127.0.0.1:%d/' % port
    ver, ch = pkce(tiktok=(platform == 'tiktok'))
    st = secrets.token_urlsafe(16)
    adres = yetki_adresi(platform, kanal, yonlendirme, st, ch)
    log('\n1) Bu adresi kendi tarayicinda ac ve izin ver:\n\n   %s\n' % adres)
    if elle:
        kod = kod_ayikla(girdi('2) Izinden sonra acilan adresin TAMAMINI buraya yapistir: '), st)
    else:
        try:
            webbrowser.open(adres)
        except Exception:
            pass
        q = _yonlendirme_bekle(port, st)
        if not q:
            raise KimlikHatasi('izin gelmedi (zaman asimi); --elle ile tekrar dene')
        kod = kod_ayikla('?' + urllib.parse.urlencode(q), st)
    jeton_degistir(ag, platform, kanal, kod, yonlendirme, ver)
    log('Giris kaydedildi: %s' % _yol(kanal, platform))


def erisim_jetonu(ag, platform, kanal):
    """Gecerli access_token; suresi dolduysa refresh_token ile yeniler."""
    j = oku(kanal, platform)
    if not j or not j.get('refresh_token'):
        raise KimlikHatasi('%s icin giris yapilmamis: python video/yayinla.py kimlik giris %s --kanal %s'
                           % (platform, platform, kanal))
    if j.get('access_token') and time.time() < j.get('alinma', 0) + int(j.get('expires_in', 0)) - 120:
        return j['access_token']
    cid, sec = uygulama(kanal, platform)
    if platform == 'youtube':
        form = dict(client_id=cid, client_secret=sec, refresh_token=j['refresh_token'], grant_type='refresh_token')
        url = YT_JETON
    else:
        form = dict(client_key=cid, client_secret=sec, refresh_token=j['refresh_token'], grant_type='refresh_token')
        url = TT_JETON
    _, _, g = ag.istek('POST', url, form=form)
    if not isinstance(g, dict) or 'access_token' not in g:
        raise KimlikHatasi('%s jetonu yenilenemedi: %s' % (platform, str(g)[:200]))
    j.update({k: v for k, v in g.items() if v}, alinma=int(time.time()))
    yaz(kanal, platform, j)
    return j['access_token']


def instagram_ayarla(kanal, jeton, ig_user_id):
    yaz(kanal, 'instagram', dict(access_token=jeton.strip(), ig_user_id=str(ig_user_id).strip(), alinma=int(time.time())))


def instagram_jetonu(ag, kanal, yenile_gun=30):
    """Uzun omurlu jeton (60 gun); 30 gunden eskiyse yeniler."""
    j = oku(kanal, 'instagram')
    if not j or not j.get('access_token'):
        raise KimlikHatasi('instagram jetonu yok: kimlik instagram --kanal %s' % kanal)
    if time.time() - j.get('alinma', 0) > yenile_gun * 86400 and not ag.kuru:
        _, _, g = ag.istek('GET', IG_YENILE + '?' + urllib.parse.urlencode(
            dict(grant_type='ig_refresh_token', access_token=j['access_token'])))
        if isinstance(g, dict) and g.get('access_token'):
            j.update(access_token=g['access_token'], alinma=int(time.time()))
            yaz(kanal, 'instagram', j)
    return j['access_token'], j['ig_user_id']
