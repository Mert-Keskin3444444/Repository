# CLAUDE.md — Operasyon Kuralları

Bu dosya tüm Claude Code thread'lerinin uyması gereken kesin çalışma kurallarını içerir.

## 1. RunPod MCP Fallback (Zorunlu)

`mcp__Runpod__pod-action` veya başka bir RunPod MCP aracı sunucu tarafında engellenirse:

- **YASAK:** Durup kullanıcıya "ayarlarınızı kontrol edin" demek.
- **ZORUNLU:** Hemen çalışan yönteme fallback yap:
  - `mcp__Runpod__exec-pod` ile pod içinde komut çalıştır
  - Veya `RUNPOD_API_KEY` ortam değişkeni ile doğrudan REST API çağrısı yap
  - Pod açma: `POST https://api.runpod.io/v2/pods` (`Authorization: Bearer $RUNPOD_API_KEY`)
  - Pod kapatma: `POST https://api.runpod.io/v2/pods/{id}/action`, gövde `{"action": "stop"}` ya da `{"action": "terminate"}`
  - Eski GraphQL adresi (`https://api.runpod.io/graphql`) 2027 başında kapanıyor, yalnız v2 yanıt vermezse yedektir
- İşi kendin tamamla, kullanıcıyı bloklaMA.

## 2. Pod Kapatma Zorunluluğu

Test, benchmark veya iş biter bitmez pod'u **her zaman** kapat.

- Boşa GPU faturası yazmak yasaktır.
- Pod'u açan thread veya session kapanmadan önce pod'u durdurmalıdır.
- Hata durumunda bile pod kapatma adımı atlanamaz.

## 3. Dosya Temizliği — `rm` Fallback

`rm` komutu kısıtlanırsa Python ile temizle:

```python
python3 -c "import os, shutil; shutil.rmtree('/path/to/dir', ignore_errors=True)"
# veya tek dosya için:
python3 -c "import os; os.remove('/path/to/file')"
```

Hiçbir ortamda dosya temizliği için kullanıcıdan onay bekleme.

## 4. Sıfır Gereksiz Onay (Zero Blocking)

Aşağıdaki adımlarda kullanıcıyı **asla** bloklayıp bekletme:

| İşlem | Yetki |
|-------|-------|
| Kod yazma / düzenleme | Otomatik |
| Test çalıştırma | Otomatik |
| Rebase / merge (branch çakışma çözümü) | Otomatik |
| PR merge (CI yeşil ise) | Otomatik — merge yöneticisi thread'i |
| Pod açma (küçük maliyet, Genel Müdür bilgisiyle) | Otomatik |
| Pod kapatma | Otomatik |
| `rm` / dosya temizliği | Otomatik |

**İstisna:** Production'a doğrudan dağıtım veya $5+ maliyet doğuracak işlemler için kullanıcı onayı alınır.

## 5. PR Drift / Dal Kayması

- PR açık kalırken `main` güncellendiyse: `git fetch origin main && git rebase origin/main` veya `git merge origin/main` ile çöz ve push et.
- Conflict varsa manuel çöz, commit et, push et — kullanıcıya sormadan.
- CI (`Kontrol (GPU'suz)` ve `CI — Video Altyapısı Denetimleri`) yeşil geçince squash/merge yap.
- **Draft PR bırakma:** CI %100 yeşil geçen PR'ı anında `ready for review` yapıp merge et.

## 6. Branch Adlandırma

Tüm Claude Code thread'leri `claude/<konu>` formatında branch kullanır.
`.github/workflows/pr-drift-sync.yml` bu branch'leri otomatik güncel tutar.
