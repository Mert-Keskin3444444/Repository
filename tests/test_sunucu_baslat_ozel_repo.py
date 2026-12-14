"""Repo kalıcı private (Mert, 13 Ara): kimliksiz raw.githubusercontent.com/codeload.github.com
çağrıları 404 döner. sunucu_baslat.sh artık modülleri pod'daki yerel git klonundan (LOCAL_REPO)
kopyalar; RealESRGAN_x4plus.pth indirmesi (xinntao/Real-ESRGAN, kamuya açık) buna dahil değil.

KK bulgusu (#287, 2. tur): klon bir kere yapılıp hiç güncellenmezse "kodu ceker" vaadi tutulmaz,
pod sessizce bayat koda döner. Düzeltme: LOCAL_REPO kontrolünden sonra git pull --ff-only,
başarısızlık script'i durdurmaz (set -e altında bile), görünür UYARI basar."""
import os
import subprocess
import tempfile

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
    """13 Ara 2026, Mert'in kalıcı kuralı: tek tek dosya adı yazmak YASAK — video/runpod/*.py
    dinamik glob ile hem $DEST'e hem /workspace/video/runpod'a kopyalanır (bkz. aşağıdaki
    test_yeni_modul_dosyasi_script_degismeden_kopyalanir — gerçek davranışı kanıtlar)."""
    sh = _oku()
    assert 'for SRC in "$LOCAL_REPO"/video/runpod/*.py' in sh
    assert 'cp "$SRC" "$DEST/$AD"' in sh
    assert 'for SRC in "$LOCAL_REPO"/video/*.py' in sh


def test_mert_engine_ve_qc_kapisi_yerel_kopyalanir():
    sh = _oku()
    assert 'cp -r "$LOCAL_REPO/mert_engine" "$DEST/mert_engine"' in sh
    assert 'QC_KAYNAK="$LOCAL_REPO/video/runpod/qc_kapisi.py"' in sh


def test_muzik_kutuphanesi_ve_adim_senkron_ve_shorts_ve_ses_kutuphanesi_mevcut():
    """Y1 bulgusu (13 Ara, #298 sonrası, enumerasyon döneminde): server_main.py "import
    muzik_kutuphanesi" (düz/bare), sfx_miks.py "import muzik_kutuphanesi" + "import adim_senkron
    as AS" + "import ses_kutuphanesi", hd60.py "import shorts" yapıyor — dördü de o zamanki
    MODULE/YARDIMCI listelerinde yoktu (ModuleNotFoundError). Artık dinamik glob'la otomatik
    kapsanıyorlar; burada yalnız dosyaların video/runpod/ altında var olduğu doğrulanıyor."""
    for ad in ("muzik_kutuphanesi.py", "adim_senkron.py", "shorts.py", "ses_kutuphanesi.py"):
        assert os.path.isfile(os.path.join(RUNPOD, ad)), f"{ad} video/runpod/ altında yok"


def test_esrgan_x4plus_indirmesi_dokunulmadi():
    """Bu, GitHub'ın kamuya açık bir sürüm varlığıdır (bizim repo değil); dokunulmamalı."""
    sh = _oku()
    assert "xinntao/Real-ESRGAN/releases" in sh


def test_local_repo_git_pull_ile_guncellenir():
    """KK #287 bloklayıcısı: klon güncellenmezse 'kodu ceker' vaadi tutulmaz (sessiz bayatlama)."""
    sh = _oku()
    assert 'git -C "$LOCAL_REPO" pull --ff-only' in sh
    # pull, modül kopyalama döngüsünden ÖNCE çalışmalı
    assert sh.index('git -C "$LOCAL_REPO" pull --ff-only') < sh.index('for SRC in "$LOCAL_REPO"/video/runpod/*.py')


def test_git_pull_basarisizligi_scripti_durdurmaz():
    """set -e altında bile: pull başarısız olursa görünür UYARI basar, exit etmez (offline pod çalışabilmeli)."""
    sh = _oku()
    pull_satiri = next(x for x in sh.splitlines() if 'git -C "$LOCAL_REPO" pull --ff-only' in x)
    assert pull_satiri.strip().startswith("if !") or pull_satiri.strip().startswith("if ! git")
    blok = sh[sh.index('if ! git -C "$LOCAL_REPO" pull --ff-only'):]
    blok = blok[:blok.index("fi\n") + 3]
    assert "exit" not in blok
    assert "UYARI" in blok


def test_git_pull_gercekten_calisir_ve_hata_toleransli():
    """Gerçek bir git repo + ff-only pull senaryosunu subprocess ile koşturur (betiğin tamamını değil,
    tam bu satırı): başarı durumunda sessiz, hata durumunda (ör. uncommitted local değişiklik → ff-only
    reddi) script'i düşürmeden UYARI basar."""
    with tempfile.TemporaryDirectory() as uzak_dir, tempfile.TemporaryDirectory() as yerel_dir:
        subprocess.run(["git", "init", "-q", "-b", "main", uzak_dir], check=True)
        subprocess.run(["git", "-C", uzak_dir, "config", "user.email", "t@t.com"], check=True)
        subprocess.run(["git", "-C", uzak_dir, "config", "user.name", "t"], check=True)
        open(os.path.join(uzak_dir, "f.txt"), "w").write("1")
        subprocess.run(["git", "-C", uzak_dir, "add", "f.txt"], check=True)
        subprocess.run(["git", "-C", uzak_dir, "commit", "-q", "-m", "ilk"], check=True)
        subprocess.run(["git", "clone", "-q", uzak_dir, yerel_dir], check=True)

        # Uzakta yeni commit: pull bunu görmeli (sessiz bayatlama testi)
        open(os.path.join(uzak_dir, "f.txt"), "w").write("2")
        subprocess.run(["git", "-C", uzak_dir, "add", "f.txt"], check=True)
        subprocess.run(["git", "-C", uzak_dir, "commit", "-q", "-m", "ikinci"], check=True)

        betik = f'set -e\nLOCAL_REPO="{yerel_dir}"\n' + '''
if ! git -C "$LOCAL_REPO" pull --ff-only 2>&1; then
    echo "[sunucu] UYARI: guncellenemedi" >&2
fi
echo BITTI
'''
        r = subprocess.run(["bash", "-c", betik], capture_output=True, text=True)
        assert r.returncode == 0 and "BITTI" in r.stdout
        assert open(os.path.join(yerel_dir, "f.txt")).read() == "2"  # güncellendi, bayat değil

        # Uzakta üçüncü commit + yerelde AYNI satırda commitlenmemiş değişiklik: pull dosyanın
        # üzerine yazamaz (checkout engeli) → ff-only başarısız olur ama script düşmemeli.
        open(os.path.join(uzak_dir, "f.txt"), "w").write("3")
        subprocess.run(["git", "-C", uzak_dir, "add", "f.txt"], check=True)
        subprocess.run(["git", "-C", uzak_dir, "commit", "-q", "-m", "ucuncu"], check=True)
        open(os.path.join(yerel_dir, "f.txt"), "w").write("yerel-degisiklik")
        r2 = subprocess.run(["bash", "-c", betik], capture_output=True, text=True)
        assert r2.returncode == 0 and "BITTI" in r2.stdout
        assert "UYARI" in r2.stderr


def test_yeni_modul_dosyasi_script_degismeden_kopyalanir():
    """Mert'in kalıcı kuralı (13 Ara 2026, 01:45): "dosya unutma" çökmesi bir daha olmasın —
    LOCAL_REPO'ya eklenen HİÇBİR yeni video/runpod/*.py veya video/*.py modülü için
    sunucu_baslat.sh'e dokunmak gerekmemeli. Bu test script'teki GERÇEK kopya bloğunu
    (enumerasyon değil, dinamik glob) senkron bir LOCAL_REPO üzerinde çalıştırır ve script'i hiç
    değiştirmeden, script yazıldıktan SONRA eklenmiş uydurma bir modülün hedeflere ulaştığını
    kanıtlar."""
    sh = _oku()
    basla = sh.index('mkdir -p /workspace/video/promptlar /workspace/video/runpod')
    bitis = sh.index('# mert_engine paketi')
    kopya_blogu = sh[basla:bitis]
    assert 'for SRC in "$LOCAL_REPO"/video/runpod/*.py' in kopya_blogu
    assert 'for SRC in "$LOCAL_REPO"/video/*.py' in kopya_blogu

    with tempfile.TemporaryDirectory() as tmp:
        local_repo = os.path.join(tmp, "Repository")
        dest = os.path.join(tmp, "root")
        workspace = os.path.join(tmp, "workspace")
        os.makedirs(os.path.join(local_repo, "video", "runpod"))
        os.makedirs(os.path.join(local_repo, "video", "promptlar"))
        os.makedirs(dest)
        os.makedirs(workspace)

        # Script YAZILDIKTAN SONRA eklenmiş, hiçbir listede/isimde geçmeyen uydurma bir modül.
        open(os.path.join(local_repo, "video", "runpod", "yeni_test_modulu_hic_bilinmeyen.py"), "w").write("X = 1\n")
        open(os.path.join(local_repo, "video", "runpod", "lipsync.sh"), "w").write("#!/bin/sh\n")
        open(os.path.join(local_repo, "video", "yeni_ust_seviye_modul.py"), "w").write("Y = 2\n")
        open(os.path.join(local_repo, "video", "promptlar", "kutuphane.json"), "w").write("{}")

        betik = (
            f'set -e\nLOCAL_REPO="{local_repo}"\nDEST="{dest}"\ncd "{workspace}"\n'
            + kopya_blogu.replace("/workspace/", f"{workspace}/")
        )
        r = subprocess.run(["bash", "-c", betik], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr

        assert os.path.isfile(os.path.join(dest, "yeni_test_modulu_hic_bilinmeyen.py")), (
            "yeni video/runpod/*.py dosyası $DEST'e ulaşmadı — dinamik kopya bozuldu"
        )
        assert os.path.isfile(os.path.join(workspace, "video", "runpod", "yeni_test_modulu_hic_bilinmeyen.py")), (
            "yeni video/runpod/*.py dosyası /workspace/video/runpod'a ulaşmadı — dinamik kopya bozuldu"
        )
        assert os.path.isfile(os.path.join(workspace, "video", "yeni_ust_seviye_modul.py")), (
            "yeni video/*.py (üst seviye) dosyası /workspace/video'ya ulaşmadı — dinamik kopya bozuldu"
        )
        assert os.path.isfile(os.path.join(workspace, "video", "runpod", "lipsync.sh"))
        assert os.path.isfile(os.path.join(workspace, "video", "promptlar", "kutuphane.json"))
