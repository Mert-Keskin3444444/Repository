"""Mert'in kurali: yayin hatti hicbir video dosyasini silmez, tasimaz, ustune yazmaz."""
import ast, glob, os, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from video.yayin import instagram  # noqa: E402
from video.yayin.ag import AgHatasi  # noqa: E402

YASAK = {'remove', 'unlink', 'rmtree', 'rmdir', 'move', 'rename', 'removedirs', 'truncate'}
KOD = glob.glob(os.path.join(os.path.dirname(__file__), '..', 'video', 'yayin', '*.py'))


def test_kodda_silme_tasima_cagrisi_yok():
    bulunan = []
    for yol in KOD:
        for n in ast.walk(ast.parse(open(yol, encoding='utf-8').read())):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in YASAK:
                bulunan.append('%s:%d %s' % (os.path.basename(yol), n.lineno, n.func.attr))
    assert not bulunan, bulunan


def test_instagram_kopyalar_orijinal_kalir_ustune_yazmaz(tmp_path):
    kaynak = tmp_path / 'a.mp4'
    kaynak.write_bytes(b'1' * 10)
    hedef = tmp_path / 'pub'
    pa = {'kopya_dizin': str(hedef)}
    instagram.yerlestir(str(kaynak), pa)
    assert kaynak.exists() and (hedef / 'a.mp4').read_bytes() == b'1' * 10
    instagram.yerlestir(str(kaynak), pa)                       # ayni dosya: sorun yok
    (hedef / 'a.mp4').write_bytes(b'baska video')              # ayni ad, farkli video
    with pytest.raises(AgHatasi):
        instagram.yerlestir(str(kaynak), pa)
    assert (hedef / 'a.mp4').read_bytes() == b'baska video'
