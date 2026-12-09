"""sunucu_baslat.sh: --upgrade yalnızca diffusers (+ uyum kısıtları); transformers 5.x / hub 2.x'e sıçramasın."""

import re
from pathlib import Path

SH = Path(__file__).resolve().parents[1] / "video" / "runpod" / "sunucu_baslat.sh"


def _pip_komutlari():
    metin = SH.read_text(encoding="utf-8").replace("\\\n", " ")
    return [s for s in metin.splitlines() if re.search(r"-m pip install\b", s) and not s.lstrip().startswith("#")]


def test_upgrade_yalnizca_diffusers():
    for k in _pip_komutlari():
        if "--upgrade" in k or " -U " in k:
            paketler = [t for t in k.split("install", 1)[1].split() if not t.startswith("-")]
            # diffusers yükseltmesi transformers/hub kısıtlarıyla aynı çağrıda olmalı:
            # yalnız diffusers yükseltilirse hub 2.x'e çıkıp transformers 4.x'i kırar.
            assert paketler == ['"diffusers>=0.36.0"', '"${DIFFUSERS_UST[@]}"', '"transformers>=4.49.0,<5"', '"huggingface_hub<1.0"',
                                '"${TORCH_SABIT[@]}"'], k


def test_transformers_5_altinda_sabit():
    hepsi = " ".join(_pip_komutlari())
    assert '"transformers>=4.49.0,<5"' in hepsi
    assert not re.search(r"(?<![\w\"])transformers(?![\w>=<\"])", hepsi)


def test_diffusers_wan_surumu():
    assert '"diffusers>=0.36.0" "${DIFFUSERS_UST[@]}"' in " ".join(_pip_komutlari())


def test_opentelemetry_146_alti_sabit_ve_kontrol_ediliyor():
    # otel-api 1.46 + fastapi 0.165: get_logger TypeError → her istek 500
    assert '"opentelemetry-api<1.46"' in " ".join(_pip_komutlari())
    metin = SH.read_text(encoding="utf-8")
    assert "m.version('opentelemetry-api')" in metin and "< (1, 46)" in metin


def test_taban_python_sabit_yol_degil_ve_torch_sabitlenir():
    # runpod/pytorch:2.4.0 imajında /usr/local/bin/python3 yok (yalnız /usr/bin/python3.11):
    # sabit yol venv'i kuramayıp olmayan python'a düşüyordu (A40 pod, 6 Ara).
    metin = SH.read_text(encoding="utf-8")
    kod = "\n".join(s for s in metin.splitlines() if not s.lstrip().startswith("#"))
    assert "/usr/local/bin/python3" not in kod
    assert 'command -v python3.11 || command -v python3' in kod
    # accelerate>=1.x torch>=2.6 isteyip imajın torch'unu gölgelemesin: her pip çağrısında sabit
    for k in _pip_komutlari():
        if " uninstall " in k or "git+" in k:  # mert_engine: bağımlılıksız saf paket
            continue
        assert '"${TORCH_SABIT[@]}"' in k, k


def test_torch_uyusmazliginda_venv_tamamen_yeniden_kurulur():
    # Yalnız torch'u kaldırmak venv'deki torchvision/triton'u imaj torch'unun önünde bırakır;
    # sürüm uyuşmazlığında venv komple silinip --system-site-packages ile yeniden kurulmalı.
    metin = SH.read_text(encoding="utf-8")
    kod = "\n".join(s for s in metin.splitlines() if not s.lstrip().startswith("#"))
    assert not re.search(r"pip\s+uninstall[^\n]*\btorch\b", kod)
    assert '"$VENV_TORCH" != "$TORCH_SURUM"' in kod
    kosul = kod.index('"$VENV_TORCH" != "$TORCH_SURUM"')
    sil = kod.index('rm -rf "$VENV"', kosul)
    kur = kod.index('-m venv --system-site-packages "$VENV"', sil)
    assert kosul < sil < kur


def _diffusers_kisiti(torch_surum):
    import subprocess
    metin = SH.read_text(encoding="utf-8")
    blok = metin.split("# >>> diffusers_kisiti", 1)[1].split("# <<< diffusers_kisiti", 1)[0]
    r = subprocess.run(["bash", "-c", f'TORCH_SURUM="$1"\n{blok}\necho "${{DIFFUSERS_UST[*]}}"', "_", torch_surum],
                       capture_output=True, text=True, check=True)
    return r.stdout.strip()


def test_eski_torchta_diffusers_037_alti():
    # torch<2.5 + diffusers>=0.37: attention_dispatch import'u infer_schema hatasıyla çöküyor (A40 pod).
    assert _diffusers_kisiti("2.4.1+cu124") == "diffusers<0.37"
    assert _diffusers_kisiti("2.3.0") == "diffusers<0.37"
    assert _diffusers_kisiti("2.5.0+cu124") == ""
    assert _diffusers_kisiti("2.15.0+cu132") == ""
    assert _diffusers_kisiti("") == ""
    assert _diffusers_kisiti("bozuk") == ""


def test_sunucu_tamponsuz_baslatilir():
    # Blok tampon: model yükleme sonrası satırlar (hizlandir, RIFE, hatalar) loga geç düşüyordu.
    metin = SH.read_text(encoding="utf-8")
    assert re.search(r'nohup "\$PY" -u "\$DEST/server_main.py"', metin)
