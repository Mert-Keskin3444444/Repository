# VDS Hibrit Mimari — V2.0

> **Sıfır Dış Yapay Zekâ Bağımlılığı (Zero External AI API Dependency)** — kalıcı mimari ilke
> Üretim sistemi (hem tek başına RunPod A40 modu, hem VDS+A40 hibrit modu) hiçbir ücretli/kapalı dış LLM
> API'sine bağımlı olmaz. Claude Max üyeliği iptal edilse bile sistem kendi altyapısında kesintisiz çalışır.
> Tüm bileşenler (çeviri/prompt/video/ses/QC) yerel açık ağırlıklarla çalışır.
> Kilit: `tests/test_zero_external_ai.py` — `video/`, `mert_engine/`, `docs/deploy/` içinde Anthropic/OpenAI/Gemini
> istemcisi, API çağrısı, uç noktası, API anahtarı okuma ya da paket bağımlılığı CI'ı kırar. HuggingFace model
> adları (ör. `openai/clip-vit-base-patch32`, yerel ağırlık) serbesttir.

> **Özet:** 7/24 düşük maliyetli CPU VDS, web arayüzü + API + kuyruk + prompt yönetmeni çalıştırır.
> A40 GPU pod'u yalnızca kuyrukta gerçek üretim işi olduğunda RunPod API ile uyanır, iş bitince `bekci.sh` ile kapanır.
> İleride tek bir ortam değişkeni değişikliğiyle RunPod Serverless'a geçilebilecek biçimde modüler tasarım.

---

## Mimari Diyagramı

```
┌─────────────────────────────────────────────────────────────────┐
│  KULLANICI (tarayıcı / API istemci)                             │
└────────────────────────┬────────────────────────────────────────┘
                         │  HTTPS
                         ▼
┌─────────────────────────────────────────────────────────────────┐
│  VDS — 7/24 CPU (Hetzner CX22 / Contabo / Oracle Always Free)   │
│                                                                 │
│  ┌──────────────┐  ┌───────────────┐  ┌──────────────────────┐  │
│  │  ui.py       │  │  server.py    │  │  translator.py       │  │
│  │  Gradio UI   │  │  FastAPI REST │  │  Prompt EN→TR çevirisi│  │
│  │  :7860       │  │  :8000        │  │  + Yönetmen kararları │  │
│  └──────┬───────┘  └──────┬────────┘  └──────────────────────┘  │
│         │                │                        ▲              │
│         └────────────────▼────────────────────────┘              │
│                   ┌───────────────┐                              │
│                   │  queue.db     │                              │
│                   │  SQLite kuyruk│                              │
│                   └───────┬───────┘                              │
│                           │                                      │
│                   ┌───────▼───────┐                              │
│                   │ dispatcher.py │  ◄─── cron / systemd timer   │
│                   │ Kuyruk izleyici│                              │
│                   └───────┬───────┘                              │
│                           │  iş var mı?                          │
│                           │  EVET → RunPod API ile pod uyanır   │
│                           │  HAYIR → bekler (0 TL)              │
│  ┌────────────────────────▼────────────────────────────────────┐ │
│  │  runpod_tetikle.py — RunPod Pods REST API v2                │ │
│  │  POST /v2/pods/{id}/start  →  pod ayağa kalkar              │ │
│  │  GET  /v2/pods/{id}        →  pod IP/port öğrenir           │ │
│  └────────────────────────┬────────────────────────────────────┘ │
└───────────────────────────┼─────────────────────────────────────┘
                            │  RunPod API
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│  RunPod A40 GPU Pod (NVIDIA A40, 48 GB VRAM)                    │
│  → pod kapalıyken: 0 TL/sa                                      │
│  → pod açıkken: ~0.59 $/sa (Secure Cloud, CA-MTL-1)            │
│                                                                 │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────────────┐  │
│  │  server.py   │  │  bekci.sh    │  │  üretim pipeline     │  │
│  │  FastAPI     │  │  Maliyet     │  │  Wan2.1 T2V-14B      │  │
│  │  :7860       │  │  bekçisi     │  │  SeedVR2 / RIFE      │  │
│  └──────────────┘  └──────────────┘  │  MMAudio / CLAP      │  │
│                                      │  LatentSync          │  │
│                                      └──────────────────────┘  │
│                                                                 │
│  Üretim biter → bekci.sh pod'u durdurur → VDS'e webhook POST   │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
              Network Volume: /workspace (kalıcı, 150 GB HP)
              Modeller buradan okunur, pod kapalıyken de durur.
```

---

## Bileşenler

### VDS Katmanı (7/24 CPU)

| Bileşen | Dosya | Port | Görev |
|---------|-------|------|-------|
| Web UI | `ui.py` | 7860 | Gradio tabanlı kullanıcı arayüzü |
| REST API | `server.py` | 8000 | JSON API; harici entegrasyon |
| Kuyruk | `queue.db` | — | SQLite; iş durumu, öncelik, yeniden deneme |
| Dispatcher | `dispatcher.py` | — | Kuyruk izleyici, pod tetikleyici (cron/timer) |
| Çevirmen | `translator.py` | — | Prompt EN→Türkçe çeviri + yönetmen kararları |
| Hafif FFmpeg | `ffmpeg_jobs.py` | — | Thumbnail, concat, format dönüşümü |
| Reverse proxy | nginx | 80/443 | TLS sonlandırma, rate limiting |

### GPU Katmanı (On-demand A40)

| Bileşen | Dosya | Görev |
|---------|-------|-------|
| Üretim API | `video/runpod/server.py` | Model yüklü sıcak API |
| Maliyet bekçisi | `video/runpod/bekci.sh` | Boşta kalma + süre limiti ile pod kapatır |
| Ortam | `video/runpod/ortam.sh` | Her oturumda kaynak alınan env |
| Kurulum | `video/runpod/kurulum.sh` | Volume üzerine ilk kurulum |

### Modüler GPU Arka Ucu

`GPU_BACKEND` ortam değişkeni ile geçiş yapılır:

```
GPU_BACKEND=runpod_pod      # Mevcut: on-demand A40 pod (varsayılan)
GPU_BACKEND=runpod_serverless  # Gelecek: RunPod Serverless endpoint
GPU_BACKEND=local           # Yerel geliştirme / test
```

---

## Veri Akışı

```
1. Kullanıcı prompt girer  →  VDS/ui.py veya VDS/server.py
2. İş kuyruğa eklenir      →  queue.db  (durum: BEKLIYOR)
3. dispatcher.py (her 30s) →  kuyrukta iş var mı?
   • HAYIR → bekler, hiç bir şey çalışmıyor, 0 TL
   • EVET  → runpod_tetikle.py çağrılır
4. Pod uyandırılır         →  POST /v2/pods/{POD_ID}/start
5. Pod IP/port öğrenilir   →  GET /v2/pods/{POD_ID} (hazır olana dek poll)
6. İş GPU API'ye gönderilir →  POST http://{pod_ip}:7860/generate
7. GPU üretir              →  Wan2.1 → SeedVR2 → MMAudio (bekci.sh izler)
8. Sonuç VDS'e döner       →  webhook POST /webhook/job_done
9. VDS çıktıyı saklar      →  /data/outputs/{job_id}.mp4
10. bekci.sh pod'u kapatır →  runpodctl stop pod {POD_ID}
11. Kullanıcıya bildirim   →  queue.db güncellenir, UI/API yanıt verir
```

---

## Maliyet Mantığı

### Mevcut Durum (on-demand pod)

| Kalem | Birim maliyet | Aylık tahmini |
|-------|--------------|--------------|
| VDS CPU (Hetzner CX22) | ~4 €/ay | ~4 € (7/24) |
| Oracle Always Free (alternatif) | 0 $/ay | 0 $ |
| A40 GPU pod (açıkken) | 0.59 $/sa | Kullanıma göre |
| Network Volume (150 GB HP) | ~0.70 $/gün | ~21 $/ay |
| **GPU kapalıyken** | **0 $/sa** | **0 $ (pod disk: ~0.004 $/sa)** |

### Kural: Pod sadece üretim sırasında açık

- Boşta 1 dakika → `bekci.sh` pod'u kapatır
- Oturum üst sınırı: 75 dakika (≤ 0.74 $/oturum)
- Günlük GPU üst sınırı: 2 $ (≈ 3.4 saat)
- Bakiye tabanı: 3 $ (uyarı eşiği)

### RunPod Serverless'a Geçiş Kriteri

Serverless (1.22 $/sa, saniye bazlı) ancak şu koşulda kazandırır:
> GPU süresinin **%50'sinden fazlası boşta** geçiyorsa

Mevcut kullanımda bekci.sh ile boşta süre ≤ 1 dk → pod daha uygun.
Günde 50+ dağınık kısa istek gelirse serverless yeniden değerlendirilecek.

---

## VDS Sağlayıcı Önerileri

| Sağlayıcı | Özellik | Ücret | Not |
|-----------|---------|-------|-----|
| **Hetzner CX22** | 2 vCPU, 4 GB RAM, 40 GB SSD | ~4 €/ay | **Önerilen**: güvenilir, Avrupa DC |
| **Oracle Always Free** | 2 OCPU, 1 GB RAM (Ampere: 4 OCPU, 24 GB) | **0 $** | Ücretsiz ama yavaş IO; Ampere ARM sürümü daha güçlü |
| **Contabo VPS S** | 4 vCPU, 8 GB RAM, 200 GB SSD | ~4.5 €/ay | Bol disk, Avrupa DC |
| **Hetzner CAX11** | 2 OCPU ARM, 4 GB RAM | ~3.3 €/ay | ARM; Docker için cross-compile dikkat |

**Minimum gereksinim:** 2 vCPU, 2 GB RAM, 20 GB disk, stabil HTTPS erişimi.

---

## Güvenlik

- VDS'de yalnızca nginx portu (80/443) dışarıya açık; API portları (7860, 8000) iç ağda kalır
- RunPod API anahtarı `RUNPOD_API_KEY` ortam değişkeninde; `.env` dosyası git'e commit edilmez
- GPU pod API'si yalnızca VDS IP'sinden erişilebilir (RunPod network policy veya basit IP filtresi)
- Webhook endpoint'i HMAC-SHA256 imzalı istekler kabul eder

---

## Serverless'a Geçiş Kılavuzu (Gelecek)

`GPU_BACKEND=runpod_serverless` ayarlandığında `dispatcher.py` şu akışa geçer:

```python
# Mevcut (pod):
runpod_tetikle.start_pod(POD_ID)
job_url = f"http://{pod_ip}:7860/generate"

# Gelecek (serverless):
response = runpod.run(ENDPOINT_ID, payload)
job_id   = response["id"]
result   = runpod.status(ENDPOINT_ID, job_id)  # poll
```

Docker imajı `video/runpod/kurulum.sh` ile oluşturulacak; `server.py` RunPod handler sarmalayıcısına taşınacak.
Değiştirilmesi gereken **tek dosya**: `docs/deploy/dispatcher.py` → `gpu_backend` parametresi.
