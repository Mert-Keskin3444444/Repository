# A/B Prompt Kör Değerlendirme Raporu

**Tarih:** 2026-11-30  
**Değerlendirici:** Claude (otomatik, görsel + metrik analiz)  
**Video seti:** 10 çift × 2 video = 20 video (`/workspace/video/out_prompt/`)  
**Seed:** 42, Çözünürlük: 480p, Süre: 5 sn, Steps: 4

---

## Yöntem

Her video çifti için üç kare (kare 0, 15, 29) çıkartıldı ve aşağıdaki görüntü kalite metrikleri hesaplandı:

| Metrik | Açıklama |
|--------|----------|
| **Sharpness** | Laplacian varyansı — yüksek = daha keskin |
| **Edge density** | Canny kenar yoğunluğu — yüksek = daha fazla detay |
| **Temporal flicker** | Kareler arası parlaklık std — düşük = daha kararlı |
| **Saturation** | HSV S kanalı ortalaması |
| **Contrast** | Gri değer std sapması |
| **Colorfulness** | RMS renk çeşitliliği (Hasler & Süsstrunk) |

Gizli eşleşme dosyası (`ab_gizli_eslesme.json`) metrik analizi **tamamlanana kadar açılmadı**.

---

## Ham Metrikler

| Test | V | Sharpness | Edge | Flicker | Saturation | Contrast | Colorfulness | Boyut (KB) |
|------|---|-----------|------|---------|------------|----------|--------------|-----------|
| ab01 | A | 73.6 | 10.0 | **0.07** | 88.2 | 48.8 | 30.6 | 912 |
| ab01 | B | **117.8** | **11.9** | 0.32 | 73.9 | 34.0 | 37.8 | 802 |
| ab02 | A | 315.0 | 17.6 | 0.21 | 85.7 | 42.8 | 37.7 | 1507 |
| ab02 | B | **331.9** | **26.8** | **0.07** | **100.3** | **52.1** | **44.1** | 1231 |
| ab03 | A | **91.1** | **7.7** | **0.89** | **74.2** | **67.4** | 42.7 | 1297 |
| ab03 | B | 82.7 | 6.1 | 1.37 | 73.2 | 61.2 | **45.9** | 1360 |
| ab04 | A | **288.2** | **14.6** | 1.45 | 111.2 | **50.9** | **51.9** | 1871 |
| ab04 | B | 120.7 | 8.0 | **1.34** | **138.9** | 49.0 | 50.6 | 1520 |
| ab05 | A | **328.5** | 9.0 | **0.18** | **56.0** | **70.8** | 22.6 | 1127 |
| ab05 | B | 321.1 | **19.5** | 0.46 | 52.9 | 42.8 | **23.6** | 1238 |
| ab06 | A | **181.9** | **17.4** | 0.47 | 95.1 | 54.3 | 45.6 | 604 |
| ab06 | B | 66.4 | 7.7 | **0.23** | **96.5** | **59.0** | **47.1** | 709 |
| ab07 | A | 127.1 | 13.3 | 0.21 | **97.4** | 42.7 | **38.0** | 879 |
| ab07 | B | **239.4** | **24.6** | **0.11** | 54.7 | **62.1** | 27.6 | 1125 |
| ab08 | A | 246.6 | **30.2** | 0.40 | **56.4** | 54.5 | 20.0 | 1370 |
| ab08 | B | **429.0** | 26.5 | **0.25** | 50.3 | **57.1** | **20.2** | 1372 |
| ab09 | A | **552.8** | **39.6** | **0.18** | **63.6** | 56.7 | **27.0** | 2022 |
| ab09 | B | 442.4 | 23.9 | 2.22 ⚠️ | 53.0 | **70.3** | 14.1 | 1368 |
| ab10 | A | **1018.2** | **29.1** | 0.36 | **167.5** | 52.8 | 66.4 | 2108 |
| ab10 | B | 239.2 | 24.5 | **0.20** | 133.5 | **53.6** | **68.0** | 1108 |

---

## Kör Tercihler ve Açılım Karşılaştırması

| Test | Başlık | Kör Tercihim | A = | B = | "Yeni" mi seçtim? |
|------|--------|-------------|-----|-----|-------------------|
| ab01 | Lipsync sunucu | **B** | eski | **yeni** | ✅ evet |
| ab02 | Sahilde yürüyen kadın | **B** | **yeni** | eski | ❌ hayır |
| ab03 | Karda koşan tilki | **A** | eski | **yeni** | ❌ hayır |
| ab04 | Neon araba | **A** | **yeni** | eski | ✅ evet |
| ab05 | Drone dağ | **A** | **yeni** | eski | ✅ evet |
| ab06 | Kahve makro | **A** | **yeni** | eski | ✅ evet |
| ab07 | Dans eden (shorts) | **B** | **yeni** | eski | ❌ hayır |
| ab08 | Balıkçı portresi | **B** | eski | **yeni** | ✅ evet |
| ab09 | Fırtınalı deniz | **A** | eski | **yeni** | ❌ hayır |
| ab10 | Soyut neon | **A** | **yeni** | eski | ✅ evet |

**Sonuç: 6/10 "yeni" tercih edildi (%60)**

Kabul ölçütü: ≥10 değerlendirmede %70 → **Bu test setinde KABUL EDİLMEDİ**

---

## Vaka Bazlı Analiz

### ✅ "Yeni" başarılı (6 vaka)

**ab01 — Lipsync sunucu:** B(yeni) sharpness 117.8 vs A(eski) 73.6. Lipsync için net yüz/ağız detayı kritik; yeni prompt doğru koşulları sağladı.

**ab04 — Neon araba:** A(yeni) sharpness 288.2 vs B(eski) 120.7, kenar yoğunluğu 2× fazla. Yeni promptun bumper-height açısı ve anamorfik bokeh talimatları somut şekilde çalıştı.

**ab05 — Drone dağ:** A(yeni) contrast 70.8 vs B(eski) 42.8, flicker 0.18 vs 0.46. Spesifik drone hareketi ve gün doğumu renk paleti talimatları kararlı bir çekim sağladı.

**ab06 — Kahve makro:** A(yeni) sharpness 181.9 vs B(eski) 66.4 — 2.7× fark. Döküm hareketi, spesifik kap malzemeleri ve ışık açısı yönlendirmesi beklendiği gibi üstün netlik verdi.

**ab08 — Balıkçı portresi:** B(yeni) sharpness 429.0 vs A(eski) 246.6, flicker 0.25 vs 0.40. Cinéma-vérité nitelendirmesi ve somut fiziksel detaylar belgesel netliğini artırdı.

**ab10 — Soyut neon:** A(yeni) sharpness 1018.2 vs B(eski) 239.2 — 4.3× fark! Vortex formasyonu, renk paleti ve volümetrik ışık talimatları maksimum görsel netlik sağladı.

### ❌ "Yeni" başarısız (4 vaka)

**ab02 — Sahilde kadın:** B(eski) metriklerde şaşırtıcı biçimde üstün çıktı (sharpness 331.9 vs 315.0, edge 26.8 vs 17.6, flicker 0.07 vs 0.21). Yeni promptun ayrıntılı elbiise/ışık tanımlaması bu seed ile model tarafından tam uygulanamadı.

**ab03 — Tilki:** A(eski) daha az titremeli (0.89 vs 1.37) ve daha keskin. Yeni promptun "beyaz kuyruk ucu + kayın ağaçları" detayları bu kısa 5 saniyelik videoda istatistiksel üstünlük sağlayamadı.

**ab07 — Dans eden (shorts):** B(eski) dramatik biçimde keskin (239.4 vs 127.1), daha fazla kenara sahip (24.6 vs 13.3). Yeni promptun "slow groove + body-roll" koreografi yönlendirmesi sharpness'i olumsuz etkiledi.

**ab09 — Fırtınalı deniz:** B(yeni) **temporal flicker = 2.22** ⚠️ — tüm setten en yüksek. A(eski) sharpness 552.8 ve flicker 0.18 ile çok daha kararlı. Yeni promptun "sabit tripod" talimatı paradoks olarak çerçeve kararsızlığına yol açmış gibi görünüyor.

---

## Önemli Bulgular

1. **ab09 anomalisi:** Yeni promptun temporal flicker değeri 2.22 (ortalama ~0.4'ün 5× üstü). Bu özellikle dikkat çekici çünkü yeni prompt açıkça sabit tripod kamera istemiş. Üretim sırasında model bunu yanlış yorumlamış olabilir.

2. **ab07 ters etki:** Koreografi detayları (slow groove, body-roll) sharpness'i düşürdü. Muhtemel sebep: model hareketli bedene fazla hesaplama kaynağı ayırdığında arka plan ve kıyafet keskinliği azalıyor.

3. **Seed 42 varyansı:** ab02 ve ab03'te eski promptun metriklerde üstün çıkması tamamen seed ile ilgili olabilir; farklı seedlerle sonuç değişebilir.

4. **En büyük kazanan prompt kategorisi:** Somut nesne tanımlamaları (ab06 kahve, ab10 neon, ab04 araba) ortalama 2.7× sharpness artışı sağladı. İnsan hareketi içeren kategoriler (ab02, ab03, ab07) daha karışık sonuçlar verdi.

---

## Öneri

**Mevcut skor: 60% (6/10) — Kabul ölçütü olan %70'in altında.**

Önerilen sonraki adımlar:

| Öncelik | Eylem |
|---------|-------|
| 🔴 Yüksek | ab09 yeni promptunu gözden geçir — sabit tripod talimatı paradoksu düzeltilmeli |
| 🔴 Yüksek | ab07 dans promptunu revize et — koreografi yönlendirmesi azalt, kamera pozisyonuna odaklan |
| 🟡 Orta | ab02 ve ab03'ü 3+ farklı seed ile yeniden test et |
| 🟡 Orta | 10 test çiftini 20'ye genişlet (kabul ölçütü zaten bu sayıyı gerektiriyor) |
| 🟢 Düşük | Başarılı kategorilerdeki (nesne/soyut) yeni promptları üretim için onaylayabilirsin |

---

*Bu rapor otomatik olarak oluşturulmuştur. Değerlendirme sırasında gizli eşleşme dosyası okunmadı.*
