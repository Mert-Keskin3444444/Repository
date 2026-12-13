"""Repo kalıcı private (Mert, 13 Ara): kimliksiz raw.githubusercontent.com/codeload.github.com
çağrıları 404 döner. sunucu_baslat.sh artık modülleri pod'daki yerel git klonundan (LOCAL_REPO)
kopyalar; RealESRGAN_x4plus.pth indirmesi (xinntao/Real-ESRGAN, kamuya açık) buna dahil değil."""
import os

RUNPOD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "video", "runpod")


def _oku():
    return open(os.path.join(RUNPOD, "sunucu_baslat.sh"), encoding="utf-8").read()


def test_repo_icerigi_artik_raw_github_cekmiyor():
    sh = _oku()
    assert "raw.githubusercontent.com/Mert-Keskin3444444/Repository" not in sh
    assert "codeload.github.com/Mert-Keskin3444444/Repository" not in sh


def test_local_repo_degiskeni_tanimli_ve_kontrol_edilir():
    sh = _oku()
    assert 'LOCAL_REPO="${LOCAL_REPO:-/workspace/Repository}"' in sh
    assert '[ ! -d "$LOCAL_REPO/.git" ]' in sh


def test_moduller_yerel_klondan_kopyalanir():
    sh = _oku()
    satir = next(x for x in sh.splitlines() if x.startswith("for MODULE in server_main.py"))
    assert "bosta_bekci.py" in satir and "reklam.py" in satir
    assert 'cp "$LOCAL_REPO/video/runpod/$MODULE" "$DEST/$MODULE"' in sh


def test_mert_engine_ve_qc_kapisi_yerel_kopyalanir():
    sh = _oku()
    assert 'cp -r "$LOCAL_REPO/mert_engine" "$DEST/mert_engine"' in sh
    assert 'QC_KAYNAK="$LOCAL_REPO/video/runpod/qc_kapisi.py"' in sh


def test_esrgan_x4plus_indirmesi_dokunulmadi():
    """Bu, GitHub'ın kamuya açık bir sürüm varlığıdır (bizim repo değil); dokunulmamalı."""
    sh = _oku()
    assert "xinntao/Real-ESRGAN/releases" in sh
