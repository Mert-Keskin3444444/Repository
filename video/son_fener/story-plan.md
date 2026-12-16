# SON FENER — hikaye ve sahne planı (Blender'dan AI video üretimine geçiş için saklanan referans)

## Hikaye özeti
Bulut denizinin ortasında, küçük fener bekçisi robot Pıt yaşar. Her gece feneri yakıp
gökyüzü gezginlerine yol gösterir. Bir gece fırtına çıkar, fener söner. Pıt, ufukta
sönmekte olan bir yıldız görür ve belki fenerini yeniden yakabileceğini umarak küçük
sıcak hava balonuyla yola çıkar. Günlerce uçtuktan sonra yıldızın kristallere sıkışmış
olduğu parlayan bir adaya varır. Onu kurtaramayınca kendi ışığını yıldıza verir.
Yıldız uyanır, birlikte eve dönerler ama Pıt'ın ışığı azalmıştır ve fırtına geri
döner. Bu kez yıldız onu bırakmaz, fener yeniden yanar. "Işığını veren, karanlıkta
kalmaz."

## Zaman çizelgesi (600 saniye, 6 bölüm, 35 plan)
Kaynak: timeline.py (SHOTS listesi, saniye cinsinden süreler):
s1:14 s2:14 s3:14 s4:16 s5:17 s6:15 s7:18 s8:12 s9:15 s10:15 s11:18 s12:18 s13:18
s14:21 s15:20 s16:25 s17:18 s18:17 s19:20 s20:20 s21:20 s22:20 s23:15 s24:18 s25:22
s26:18 s27:16 s28:18 s29:18 s30:18 s31:17 s32:15 s33:18 s34:12 s35:10

Bölümler (yaklaşık):
- Bölüm 1 (0-75s): Ev/tanıtım — ada, fener kulesi, Pıt'ın günlük rutini
- Bölüm 2 (75-150s): Fırtına — fener söner, gezginler kaybolur
- Bölüm 3 (150-270s): Yolculuk — balonla uçuş, diğer adaların yanından geçiş
- Bölüm 4 (270-400s): Kristal ada — yıldızı bulma, kurtaramama, kendi ışığını verme
- Bölüm 5 (400-510s): Dönüş — fırtınaya yakalanma, yıldızın onu kurtarması
- Bölüm 6 (510-600s): Final — fener yeniden yanar, kapanış

## Altyazılar (CAPTIONS, saniye: metin)
15-21: Bulut denizinin ortasında küçük bir fener bekçisi yaşardı.
29-35: Adı Pıt'tı.
36-41.5: Her gece feneri yakar, yolunu kaybedenlere yol gösterirdi.
44-51: Gökyüzü gezginleri onun ışığıyla evlerini bulurdu.
77-83: Ama bir gece fırtına geldi.
122-127: Fener söndü.
137-145: Işık olmayınca gezginler yollarını kaybetti.
158-166: O sabah Pıt, ufka düşen bir yıldız gördü.
170-177: Belki fener yeniden yanabilirdi.
189-196: Küçük balonuna bindi ve yola çıktı.
247-256: Günlerce uçtu. Hiç görmediği adaların yanından geçti.
273-281: Sonunda ışıldayan bir adaya vardı.
328-337: Yıldız oradaydı. Kristallerin arasına sıkışmış, sönmek üzereydi.
349-357: Pıt ne kadar uğraştıysa da onu kurtaramadı.
368-376: Sonra kendi ışığını yıldıza verdi.
402-410: Yıldız uyandı. Birlikte eve doğru yola çıktılar.
442-450: Ama Pıt'ın ışığı azalmıştı ve fırtına geri dönmüştü.
478-486: Bu kez yıldız onu bırakmadı.
533-541: Ve fener yeniden yandı.
552-559.5: Işığını veren, karanlıkta kalmaz.

## Görsel karakter tasarımı (Blender'dan referans, AI promptlarında kullanılacak)
- Pıt: küçük, düşük-poligonlu, sevimli robot fener bekçisi. Turuncu yumurta gövde,
  siyah vizör, iki parlayan cyan göz, antenli, basit kollar/bacaklar. Fener kulesi
  beyaz taş, dönen çift ışık huzmesi. (Kaynak: film.py'deki gerçek model; AI
  prompt'larındaki tanım bununla birebir aynı olmalı.)
- Ortam: bulutların üzerinde yüzen adalar, gece gökyüzü, yıldızlar, fırtına
  bulutları/şimşek.
- Balon: sıcak hava balonu, renkli dikey çizgili zarf.
- Yıldız: parlayan, sivri uçlu, iz bırakan küçük bir yıldız karakteri.
- Kristal ada: mor/mavi kristal oluşumları, yıldızı hapseden bir "kafes".

## Ses/müzik
- Prosedürel müzik ve efektler zaten /mnt/project-files/son-fener/audio.py içinde
  mevcut (6 bölümlük skor, fırtına/rüzgar/yağmur ambiyansı, robot bip sesleri,
  balon yanıcı sesi vb.) — AI video üretimine paralel olarak bu ses zaten kullanılabilir
  ya da video-modeller'ın seslendir/müzik araçlarıyla değiştirilebilir/zenginleştirilebilir.

## Not
Blender tabanlı render kodu (film.py, timeline.py, audio.py) ve pod üzerindeki
render/kurulum dosyaları artık kullanılmıyor; bu dosya AI video üretim sürecinde
sahne/zamanlama/hikaye referansı olarak tutulmaktadır. Orijinal kod dosyaları hâlâ
/mnt/project-files/son-fener/*.py içinde duruyor.
