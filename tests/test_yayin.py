import datetime, json, os, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from video.yayin import ayar, cli, hat, kimlik, metin, tiktok, youtube  # noqa: E402
from video.yayin.ag import AgHatasi, KuruAg  # noqa: E402
from video.yayin.kuyruk import Kuyruk, sonraki_zaman, UTC  # noqa: E402

KANAL_DIZIN = os.path.join(os.path.dirname(__file__), '..', 'video', 'yayin', 'kanallar')


@pytest.fixture
def bolum(tmp_path):
    d = tmp_path / 'otonom' / 'bolum_01_kedi'
    d.mkdir(parents=True)
    (d / 'youtube.json').write_text(json.dumps(dict(
        baslik='Kedi Uzaya Çıkıyor | Bölüm 1 #Shorts', hashtagler=['#Shorts', '#Kedi', '#Komik'],
        etiketler=['kedi', 'uzay'], bolum_no=1, tema='komedi', kapak_saniyesi=16.0)))
    (d / 'meta.json').write_text(json.dumps(dict(konu='Bir kedi uzaya çıkar.', bolum_no=1)))
    mp4 = d / 'bolum_01_kedi_1080p60.mp4'
    mp4.write_bytes(b'\0' * 2048)
    return str(mp4)


def test_kanal_ayarlari_gecerli():
    assert {'son_fener', 'keko'} <= set(ayar.kanallar())
    for k in ('son_fener', 'keko'):
        a = ayar.yukle(k)
        assert a['onay'] is True            # varsayilan: once Mert'e onaya gider


def test_ayar_hatalari(tmp_path):
    (tmp_path / 'x.json').write_text(json.dumps({'saat': '25:00', 'platformlar': {}}))
    with pytest.raises(ayar.AyarHatasi) as e:
        ayar.yukle('x', str(tmp_path))
    assert 'saat' in str(e.value) and 'platform' in str(e.value)


def test_metin_sablon_ve_sinir(bolum):
    a = ayar.yukle('son_fener')
    m = metin.uret(bolum, a)
    assert m['kaynak'] == 'youtube.json' and 'Bölüm 1' in m['aciklama'] and '#SonFener' in m['aciklama']
    assert '#Shorts' in m['hashtagler']
    uzun = dict(m, baslik='x' * 300, etiketler=['e' * 100] * 20)
    y = metin.platform_icin(uzun, 'youtube')
    assert len(y['baslik']) <= 100 and sum(len(e) + 1 for e in y['etiketler']) <= 480
    ig = metin.platform_icin(dict(m, hashtagler=['#h%d' % i for i in range(40)]), 'instagram')
    assert len(ig['hashtagler']) == 30
    uzun = metin.platform_icin(dict(m, aciklama='#denizalti #son #deniz', hashtagler=['#h%d' % i for i in range(30)] + ['#deniz']), 'instagram')
    assert uzun['baslik'] == '#denizalti #son'        # atilan etiket uzun etiketin icinden silinmez


def test_metin_dosya_adindan(tmp_path):
    f = tmp_path / 'bolum_02_orman.mp4'
    f.write_bytes(b'x')
    m = metin.uret(str(f), ayar.yukle('keko'))
    assert m['kaynak'] == 'dosya_adi' and 'bolum 02 orman' in m['baslik']


def test_sonraki_zaman_gunluk_adet():
    a = dict(ayar.yukle('son_fener'))
    simdi = datetime.datetime(2026, 12, 17, 10, 0, tzinfo=UTC)          # 13:00 Istanbul
    z1 = sonraki_zaman(a, simdi)
    assert z1 == datetime.datetime(2026, 12, 17, 15, 0, tzinfo=UTC)    # 18:00 Istanbul bugun
    z2 = sonraki_zaman(a, simdi, dolu=[z1])
    assert z2 - z1 == datetime.timedelta(days=1)                        # gunde 1: ertesi gun


def test_kuyruk_ekle_onay_ve_tekrar(bolum, tmp_path):
    q = Kuyruk(str(tmp_path / 'k.json'))
    a = ayar.yukle('son_fener')
    o = q.ekle(a, bolum, metin.uret(bolum, a))
    assert o['durum'] == 'bekliyor_onay'
    assert q.ekle(a, bolum, o['metin']) is None
    far = datetime.datetime(2099, 1, 1, tzinfo=UTC)
    assert q.vadesi_gelen(far) == []          # onaysiz asla yuklenmez
    o['durum'] = 'onaylandi'
    assert q.vadesi_gelen(far) == [o]
    q.kaydet()
    assert Kuyruk(str(tmp_path / 'k.json')).ogeler[0]['id'] == o['id']


def test_youtube_govde_zamanli():
    pa = ayar.PLATFORM_VARSAYILAN['youtube']
    z = datetime.datetime(2026, 12, 18, 15, 0, tzinfo=UTC)
    g = youtube.govde(dict(baslik='b', aciklama='a', etiketler=['t']), pa, z)
    assert g['status']['privacyStatus'] == 'private' and g['status']['publishAt'] == '2026-12-18T15:00:00Z'
    assert g['status']['selfDeclaredMadeForKids'] is False


def test_tiktok_parcalar_ve_govde():
    mb = 1024 * 1024
    assert tiktok.parcalar(10 * mb) == [(0, 10 * mb - 1)]
    p = tiktok.parcalar(100 * mb)
    assert p[0][0] == 0 and p[-1][1] == 100 * mb - 1
    assert all(p[i][1] + 1 == p[i + 1][0] for i in range(len(p) - 1))
    assert 'post_info' not in tiktok.init_govdesi('taslak', 5, {'baslik': 'x'})
    assert tiktok.init_govdesi('dogrudan', 5, {'baslik': 'x'})['post_info']['privacy_level'] == 'SELF_ONLY'


def test_kuru_calistirma_hic_ag_kullanmaz(bolum, tmp_path):
    kd = str(tmp_path / 'k.json')
    cikti = []
    ay = ayar.yukle('son_fener')
    q = Kuyruk(kd)
    q.ekle(ay, bolum, metin.uret(bolum, ay))
    q.kaydet()
    onceki = open(kd).read()
    # instagram kapali; youtube+tiktok kuru
    rc = cli.main(['--kuyruk', kd, 'calistir', '--dry-run'], log=cikti.append)
    assert rc == 0
    s = '\n'.join(cikti)
    assert '[kuru]' in s and 'youtube' in s and 'tiktok' in s and 'onay bekliyor' in s
    assert open(kd).read() == onceki           # kuru calistirma kuyrugu degistirmez


def test_hat_cift_yayin_korumasi(bolum):
    ay = ayar.yukle('son_fener')
    o = dict(id='a', kanal='son_fener', mp4=bolum, metin=metin.uret(bolum, ay),
             zaman=datetime.datetime(2099, 1, 1, tzinfo=UTC).isoformat(), durum='onaylandi', sonuclar={}, hatalar={}, deneme=0)

    class Bozuk(KuruAg):
        def istek(self, y, url, **k):
            if 'tiktokapis' in url:
                raise AgHatasi('boom', 500)
            return super().istek(y, url, **k)
    ag = Bozuk(log=lambda *_: None)
    assert hat.isle(ag, o, ay, log=lambda *_: None) is False
    assert 'youtube' in o['sonuclar'] and 'tiktok' in o['hatalar'] and o['durum'] == 'onaylandi'
    n = len(ag.kayit)
    ag2 = KuruAg(log=lambda *_: None)
    assert hat.isle(ag2, o, ay, log=lambda *_: None) is True      # yalnizca tiktok tekrar denenir
    assert not any('googleapis' in u for _, u in ag2.kayit) and o['durum'] == 'yuklendi'


def test_kimlik_dosya_izni_ve_pkce(tmp_path, monkeypatch):
    monkeypatch.setenv('YAYIN_KIMLIK_DIZIN', str(tmp_path))
    kimlik.yaz('k', 'youtube', {'refresh_token': 'r'})
    assert oct(os.stat(tmp_path / 'k' / 'youtube.json').st_mode & 0o777) == '0o600'
    v, c = kimlik.pkce(tiktok=True)
    assert len(c) == 64                                   # TikTok: hex sha256
    with pytest.raises(kimlik.KimlikHatasi):
        kimlik.kod_ayikla('http://x/?code=1&state=yanlis', 'dogru')
    assert kimlik.durum('k')['youtube'].startswith('eksik')


def test_instagram_url_zorunlu():
    from video.yayin import instagram
    with pytest.raises(AgHatasi):
        instagram.genel_url('/a/b.mp4', {'video_url_taban': ''})
    assert instagram.genel_url('/a/b c.mp4', {'video_url_taban': 'https://x.com/s/'}) == 'https://x.com/s/b%20c.mp4'
