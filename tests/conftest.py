import os
import pathlib

REPO_ROOT = pathlib.Path(__file__).parent.parent
VIDEO_ROOT = REPO_ROOT / "video"
RUNPOD_DIR = VIDEO_ROOT / "runpod"
FIXTURES   = pathlib.Path(__file__).parent / "fixtures"
os.environ.setdefault("MERT_GERCEK", "0")            # 7 GB'lık gerçek fotoğraf modeli; tests/test_otonom_gercek.py açar ve sahtesini takar
os.environ.setdefault("MERT_YUZ_KIMLIK", "0")       # 37 MB'lık yüz modeli testte inmesin; yüz testleri kendisi açar ve sahtesini takar
os.environ.setdefault("MERT_YAZI_SIL", "0")         # 2 MB'lık yazı bulucu da inmesin; tests/test_otonom_yazi.py açar ve sahtesini takar


def pytest_collection_modifyitems(config, items):
    """CI testleri yan yana koşan parçalara böler (ci.yml): PARCA=2/4 her dört testten ikincisini koşar, dört parçanın toplamı bütün
    testlerdir. Ağır video testleri aynı dosyada toplandığı için dosya dosya değil test test bölünür; makineler aynı sırayı görsün diye
    adlara göre sıralanır. PARCA yoksa hepsi koşar."""
    if parca := os.environ.get("PARCA"):
        no, kac = map(int, parca.split("/"))
        assert 1 <= no <= kac, f"PARCA={parca} geçersiz"
        benim = set(sorted(x.nodeid for x in items)[no - 1::kac])
        config.hook.pytest_deselected(items=[x for x in items if x.nodeid not in benim])
        items[:] = [x for x in items if x.nodeid in benim]
