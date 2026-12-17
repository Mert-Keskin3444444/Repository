import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from video.yayin import kimlik, kuyruk, yedek  # noqa: E402


def test_yedek_kopyalar_ve_ezmez(tmp_path):
    (tmp_path / 'proje').mkdir()
    ay = {'kanal': 'k', 'yedek_dizin': str(tmp_path / 'proje' / 'yayin')}
    src = tmp_path / 'a.mp4'
    src.write_bytes(b'1' * 5)
    h = yedek.kopyala(str(src), ay, log=lambda *_: None)
    assert os.path.exists(src) and open(h, 'rb').read() == b'1' * 5
    assert yedek.kopyala(str(src), ay, log=lambda *_: None) == h          # ayni: tekrar kopyalama yok
    src.write_bytes(b'2' * 9)                                            # ayni ad, farkli video
    h2 = yedek.kopyala(str(src), ay, log=lambda *_: None)
    assert h2 != h and open(h, 'rb').read() == b'1' * 5                  # eskisi korundu


def test_yedek_kapali_ve_dizin_yok(tmp_path):
    f = tmp_path / 'a.mp4'
    f.write_bytes(b'x')
    assert yedek.kopyala(str(f), {'kanal': 'k', 'yedek_dizin': ''}) is None
    assert yedek.kopyala(str(f), {'kanal': 'k', 'yedek_dizin': '/yok/yok/y'}, log=lambda *_: None) is None


def test_workspace_varsa_kuyruk_ve_kimlik_orada(monkeypatch):
    monkeypatch.delenv('YAYIN_KUYRUK_YOLU', raising=False)
    monkeypatch.delenv('YAYIN_KIMLIK_DIZIN', raising=False)
    monkeypatch.setattr(os.path, 'isdir', lambda p: p == '/workspace')
    assert kuyruk.varsayilan_yol() == '/workspace/yayin/kuyruk.json'
    assert kimlik.dizin('k') == '/workspace/.mert_yayin/k'
