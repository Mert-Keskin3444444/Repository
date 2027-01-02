# CLAUDE.md — Operasyon Kuralları

Bu dosya tüm Claude Code thread'lerinin uyması gereken kesin çalışma kurallarını içerir.

## 1. Pod (VDS): açma, girme, kapatma

Mert'in kuralı (28 Aralık 2026): "Siz asla vds girmiceksiniz herkesi uyar." 2 Ocak 2027: "günde video yayınlamayı 6 ya çıkar": günde en çok 6 deneme, zamanlı, YouTube'a yüklenir. Aynı gün: "kalıcı a 40 herşeye": üretim kartı A40'tır (0,59 $/saat); boş A40 yoksa video bekler, başka karta geçilmez.

- **YASAK:** Pod açmak, kapatmak ya da içinde iş yapmak: `create-pod`, `pod-action`, `exec-pod`, SSH, pod günlüğü ve `RUNPOD_API_KEY` ile doğrudan REST çağrısı dahil. Araç çalışsa da kullanılmaz.
- Pod'u yalnız Telegram botu açar ve kapatır: Mert istediğinde ya da 09:00, 12:00, 15:00, 18:00, 21:00 ve 23:00 (Türkiye) denemelerinde. Deneme saatleri otopilotundur, kuyruğa test işi eklenmez.
- Biten videonun kendisi, kareleri ve notları pod açmadan arşivden iner: `python3 video/arsiv_al.py` (açık PR'ı olmayan bir `claude/` dalında).
- Pod açık mı diye bakmak serbesttir: `mcp__Runpod__list-pods`, `mcp__Runpod__get-pod`.

## 2. Pod Kapatma Zorunluluğu

Boşa GPU faturası yazmak yasaktır. Pod'u bot kapatır; kapatma yolunu değiştiren kod, hata durumunda da podun kapandığını testle göstermelidir.
Açık kalmış bir pod görürsen kendin kapatma, Mert'e yaz.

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
| Pod açma, poda girme, pod kapatma | Yasak, yalnız bot (bkz. 1) |
| `rm` / dosya temizliği | Otomatik |

**İstisna:** Production'a doğrudan dağıtım veya $5+ maliyet doğuracak işlemler için kullanıcı onayı alınır.

## 5. PR ve birleştirme

- Canlı dal `feat/evrim-motoru`'dur, `main` değil: dallar ondan çıkar, PR'lar ona açılır. Bot bu dala birleşince kendiliğinden yayına girer, pod kodu açılışta bu daldan çeker.
- PR açıkken dal ilerlediyse `git fetch origin feat/evrim-motoru && git merge origin/feat/evrim-motoru` ile çöz ve push et. Çakışmayı kullanıcıya sormadan çöz.
- **Birleştirme sırası tek elde:** Mert'in 28 Aralık'taki isteğiyle PR'ları "Denetle ve düzelt tüm kod hatalarını" thread'i okur ve birleştirir. PR'ını yeşile getir, taslak bırakma, gövdesine neyi neden değiştirdiğini yaz ve bırak; kendin birleştirme.
- **Birleştirmenin durduğu anlar:** üretim podu (`mert-engine*`) açıkken hiçbir PR; 09:00, 12:00, 15:00, 18:00, 21:00 ve 23:00 (Türkiye) denemelerinden 10 dakika önce, deneme podu açılana kadar `video/telegram` PR'ları. Boş A40 bulunamadığı için pod 15 dakikada açılmadıysa beklenmez, birleştirilir: bot her 15 dakikada tek istekle yeniden dener.
- Aynı dosyada açık başka PR var mı diye önce bak (`gh api "repos/<sahip>/<depo>/pulls?state=open"`), varsa onun üstüne kur.

## 6. Branch Adlandırma

Tüm Claude Code thread'leri `claude/<konu>` formatında branch kullanır.
`.github/workflows/pr-drift-sync.yml` bu branch'leri otomatik güncel tutar.
