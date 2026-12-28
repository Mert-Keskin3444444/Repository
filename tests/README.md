# Otomatik Test Altyapısı

GPU'suz çalışan denetimler (CI) + pod üzerinde smoke test.

## Hızlı başlangıç

```bash
pip install pytest
pytest tests/ -v
```

## Klasör yapısı

```
tests/
  helpers.py               — tüm denetim fonksiyonları (saf Python, pytest bağlımsız)
  conftest.py              — REPO_ROOT, VIDEO_ROOT, RUNPOD_DIR, FIXTURES sabitler
  test_python_syntax.py    — video/ altındaki .py sözdizimi (ast.parse)
  test_shell_syntax.py     — video/ altındaki .sh sözdizimi (bash -n)
  test_runpod_paths.py     — RUNPOD_DIR sabitlerinin repo'da karşılığı var mı?
  test_package_coverage.py — sunucu_baslat.sh pip listesi server.py import'larını kapsıyor mu?
  test_rules.py            — Kural 16 (dal adı), 16x çözünürlük, geçici dosya sızıntısı
  test_fixtures_verify.py  — her denetimin gerçekten çalıştığını kanıtlar
  fixtures/                — bilerek bozuk örnekler (doğrulama için)
tests/README.md
tools/
  test_endpoints.sh        — pod üzerinde HTTP smoke test
.github/workflows/ci.yml   — GitHub Actions (her PR'de otomatik; testler dört makineye bölünür, bkz. conftest.py PARCA)
```

## Denetim türleri ve buldukları hata desenleri

| Test dosyası | Ne denetler | Bu oturumda bulunan somut hata |
|---|---|---|
| test_python_syntax | AST parse hatası | — |
| test_shell_syntax | bash -n parse hatası | — |
| test_runpod_paths | RUNPOD_DIR yanlış yazım | Eski oturumda `/workspace/video2` hatası |
| test_package_coverage | Eksik pip paketi | `pillow` sunucu_baslat.sh'de **eksik** |
| test_rules (dal) | Geçici dal adı prod'a girmiş | on_start.sh `claude/project-thread-*` |
| test_rules (çözünürlük) | 16'ya bölünemeyen boyut | /shorts **540x960** (540 % 16 = 5) |
| test_rules (sızıntı) | Korumasız mkdtemp() | (server.py temiz, fixture ile kanıtlandı) |

## Yeni denetim eklemek (tek dosya kuralı)

1. `tests/helpers.py`'e bir `find_xxx()` fonksiyonu ekle (saf Python).
2. `tests/test_xxx.py`'e parametrik bir test ekle.
3. `tests/fixtures/bad_xxx.py` (veya .sh) kasitli bozuk örnek ekle.
4. `tests/test_fixtures_verify.py`'e `test_bad_xxx_fixture()` ekle.

Kural: test, endpoint adı ve HTTP davranışı üzerinden doğrular — iç fonksiyon adlarına bağlanmaz.
server.py refaktörleşse bile testler sağlam kalır.

## Smoke test (pod)

Pod çalışırken:

```bash
bash tools/test_endpoints.sh http://localhost:7860
```

GPU gerektiren uçlar model yüklenene kadar 503 verebilir — bu SKIP sayılır, FAIL değil.

## Bilinen xfail'ler

- `test_no_temp_branch_in_startup[on_start.sh]` — Kural 16: geçici dal adı, PR bekleniyor
- `test_resolution_divisible_by_16[server.py]` — /shorts 540x960, PR #47 bekleniyor

xfail'ler CI'ı kırmaz. PR merge edilince bu satırlar kaldırılmalı.

## Renk kodları (smoke test)

- ✅ Geçti: uç nokta beklendiği gibi yanıt verdi
- ❌ Kaldı: beklenmeyen HTTP kodu veya bağlantı hatası
- ⚠️ Atlandı: bağımlılık kurulu değil (Chatterbox, SeedVR2 vb.) — normal
