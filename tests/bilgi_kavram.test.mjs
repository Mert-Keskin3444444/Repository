// Bilgi sorusunun konusu sözlerinden bulunur (bilgi_kavram.js): defterdeki örneğe harfçe benzemeyen soru da kendi bilgisine gider.
import assert from "node:assert/strict";
import { test } from "node:test";
import { BILGI, bilgiAdi, bilgiBul, bilgileri, kavramBul, KESIN } from "../video/telegram/bilgi_defteri.js";
import { KAVRAM } from "../video/telegram/bilgi_kavram.js";

const adi = (l) => bilgiAdi(BILGI.find(([, x]) => x === l[0]?.karsilik)?.[0] || "");
const SORULAR = [
  ["video nasıl yapılıyor", "videolar nasıl ortaya çıkıyo | bi video yapılırken hangi işlerden geçiyo | videoyu yapana kadar neler yapıyosun"],
  ["neden daha uzun video yapamıyoruz", "videolar neden bu kadar kısa | 1 buçuk dakika olur mu | neden uzun uzun video yapmıyoruz"],
  ["video neden bu kadar uzun sürüyor", "niye bu kadar ağır ilerliyo üretim | video üretimi ne zaman hızlanır | üretim hızı niye düşük"],
  ["eller neden bozuk çıkıyor", "çizimlerde eller niye problemli | parmakları niye tam yapamıyosun | ellerin hali ne böyle neden"],
  ["yüzler neden garip", "neden kahramanın yüzü hep başka | kişinin yüzü niye sabit durmuyo | kadının suratı neden sürekli değişiyo"],
  ["neden seedance gibi olmuyor", "veo ile aramızda neden bu kadar fark var | diğer yapay zeka videoları niye daha güzel | niye sora gibi yapamıyosun"],
  ["hangi yapay zekayı kullanıyorsun", "arka planda hangi yapay zeka var | resimleri hangi modelle çiziyosun | hangi yapay zekaya çizdiriyosun"],
  ["kanalı nasıl anlatayım", "kanalı anlat deseler ne diyeyim | kanala tanıtım yazısı lazım nasıl olsun | kanalı tanıtmam lazım ne desem"],
  ["yapay zeka nasıl çalışıyor", "yapay zeka nedir abi | yapay zeka nasıl bu kadar akıllı oluyo | yapay zeka ne demek"],
  ["bana hatırlatma yapabiliyor musun", "bana bi şeyi hatırlatman mümkün mü | hatırlatma işi nasıl çalışıyo | hatırlatıcı kurmak istesem nasıl"],
  ["pod kapanınca videolar gider mi", "pod kapanınca üretilen video silinir mi | videolarımız nerede depolanıyo | pod silindi videolar gitti mi"],
  ["pod ne demek", "pod tam olarak nedir | sunucu dediğin şey ne oluyo | gpu dediğin şey nedir"],
  ["pod saatlik kaç para", "pod açıkken saatte ne kadar yazıyo | para en çok neye gidiyo | pod açık durdukça para gidiyo mu"],
  ["neden a40 kullanıyoruz", "neden ucuz ekran kartı kiralamıyoruz | a40 dan başkası olmuyo mu | daha uygun fiyatlı kart yok mu | niye h100 ile çizmiyoruz"],
  ["boş kart yok diyor ne demek", "kart bulamayınca ne oluyo | neden hep boş kart yok diyo | kart dolu diyo neden"],
  ["pod ne zaman kapanır", "pod iş bitince kendi kapanıyo mu | podu açık bırakırsam ne olur | podu kim kapatıyo"],
  ["neden pod olmadan önizleme yapabiliyorsun", "önizleme pod açıyo mu | önizleme resimleri bedava mı çiziliyo | önizlemeyi nasıl çiziyosun pod yokken"],
  ["neden ağır çekim gibi", "karakterler niye ağır çekimde gibi hareket ediyo | hareketler niye bu kadar yavaş oluyo | herkes neden slow motion"],
  ["4k mı 1080p mi yapmalı", "4k ile 1080p arasında fark var mı | en iyi çözünürlük hangisi | 1080p mi seçsem"],
  ["dikey mi yatay mı daha iyi", "dikey video mu çekelim yatay mı | shorts mu daha iyi normal video mu | yatay mı atsak dikey mi"],
  ["senaryoyu nasıl yazıyorsun", "senaryoları sen mi uyduruyosun | yazdığım hikayeyi olduğu gibi kullanıyo musun | senaryoyu yazan kim"],
  ["rastgele konuyu nasıl seçiyorsun", "rastgele konular nereden çıkıyo | konuyu kendin nasıl seçiyosun | konu bulma işini nasıl yapıyosun"],
  ["günde kaç video yükleyebilirim", "günde en fazla kaç video atılır | bi günde 15 video yüklesem sorun olur mu | youtube un günlük sınırı kaç"],
  ["neden günde 3 video", "neden her gün 3 deneme yapıyosunuz | deneme videosu ne demek | deneme videolarının amacı ne"],
  ["videoyu telefona nasıl indiririm", "videoyu whatsapptan nasıl gönderirim | videoyu indirebilir miyim | video telefonda nasıl saklanır"],
  ["videonun başı neden önemli", "videonun girişi nasıl olmalı ki izlesinler | ilk 2 saniye neden önemli | videonun başında ne olmalı"],
  ["izlenmeler neden düşük", "niye kimse videoları izlemiyo | izlenme artırmak için ne yapalım | videolar neden keşfete düşmüyo"],
  ["hangi saatte yayınlamalı", "videoyu akşam kaçta atsak | hangi saatlerde paylaşmak daha iyi | en doğru paylaşım saati ne"],
  ["youtube ne zaman para verir", "para kazanmaya kaç abone kaldı ki | kaç aboneye para veriyolar | para almak için ne yapmamız lazım youtube da"],
  ["yapay zeka videosu yasak mı", "yapay zeka videoları youtube da yasaklanır mı | ai video atınca kanalım kapanır mı | yapay zeka olduğu için kanalı kapatırlar mı"],
  ["başlık nasıl olmalı", "güzel başlık nasıl bulunur | kapak fotoğrafında ne olsun | tıklatan başlık nasıl yazılır"],
  ["otomatik onaylı takvim farkı ne", "takvimle otomatiğin farkı ne | onaylı yayın nasıl oluyo | otomatik mod ile manuel farkı ne"],
  ["youtube neden koptu", "youtube bağlantısı niye düşüyo | youtube neden tekrar izin istiyo | youtube bağlantısı kopar mı"],
  ["tiktok nasıl bağlanıyor", "tiktok hesabı nasıl bağlanır | instagrama neden buffer la gidiyo | instagram a atmak için ne yapmalıyım"],
  ["yorumlara sen cevap verebilir misin", "gelen yorumlara kim cevap veriyo | yorumlara kendin yanıt yazabiliyo musun | yorumlara sen cevap verir misin"],
  ["yabancılar da izlesin", "videoları ingilizce yapabilir miyiz | yabancı ülkelerden izleyici gelir mi | yurtdışına nasıl açılırız"],
  ["başka kanalları takip et", "rakip kanalı takip edebiliyo musun | başka bi kanalı inceleyebiliyo musun | rakip kanaldan fikir alabilir miyiz"],
  ["otopilot ne işe yarıyor", "otopilot açık kalırsa ne olur | otopilot modunun faydası ne | otopilot açarsam ne olur"],
  ["karne ne", "karneyi nasıl çıkarıyosun | karne nerden çıktı ne o | karne ne zaman hazırlanıyo"],
  ["kendi sesimi nasıl eklerim", "kendi sesimi kaydedip kullanabilir miyiz | sesimi klonlamak için ne yapıyorum | kendi sesimi ekleyebilir miyim"],
  ["kendi müziğimi koyabilir miyim", "kendi müziğimi videoya nasıl koyarım | müziği değiştirmek istesem nasıl | müziği ben versem olur mu"],
  ["bitmiş videoyu düzeltebilir misin", "bitmiş videoda yanlış varsa düzeltiliyo mu | yayınlanmış videoyu düzeltsek olur mu | tamamlanmış videoda değişiklik olur mu"],
  ["dizi nasıl yapılıyor", "dizi yapmaya nasıl başlıyoruz | her bölümde aynı adam mı oluyo | dizi nasıl bi şey"],
  ["konu önerebiliyor musun", "bana nasıl konu öneriyosun | konu bulamıyorum yardım eder misin | konu lazım olunca sana sorsam olur mu"],
  ["fikir defteri ne", "fikir defterine yazınca ne oluyo | aklıma gelen fikri nasıl kaydedicem | aklıma gelenleri yazsam saklar mısın"],
  ["fotoğraftan video olur mu", "köpeğimin fotoğrafından video yapar mısın | çocuğumun resmini canlandırabilir miyiz | kedimin resmini atsam canlanır mı"],
  ["yapay zeka yoğun diyor neden", "yapay zekanın hakkı ne zaman doluyo | neden çok yoğun diyo sürekli | neden yoğunum diyosun"],
  ["sen nerede çalışıyorsun", "telefonum kapalıyken video üretir misin | sen gece de ayakta mısın | sen hangi cihazda çalışıyosun"],
  ["hatanı nasıl düzeltiyorsun", "hata bulunca kendin mi onarıyosun | kendi kodunu nasıl düzeltiyosun | hata yapınca nasıl düzeliyosun"],
  ["sana yeni özellik ekletebilir miyim", "kendine yeni özellik yazabiliyo musun | sana özellik eklemek için ne yapmam lazım | kendine bi şey ekleyebiliyo musun"],
  ["kuyruk nerede tutuluyor", "kuyruk bilgisi nerede duruyo | kayıtları nerede tutuyosun | kuyruk kaydı nerede"],
  ["kodunda en zor yer neresi", "kodun kaç dosya | seni hangi dilde yazdılar | kodlarını kim yazdı"],
  ["sessiz saat ne", "sessiz saat ne demek oluyo | sessiz saatlerde telefon öter mi | sessiz saat açınca ne değişiyo"],
  ["yedek alıyor musun", "yedeği nereden alıyorum | yedekleme ne sıklıkta oluyo | yedekte neler tutuluyo"],
  ["ses niye robot gibi", "anlatıcı neden doğal konuşmuyo | sesler niye robotik | ses çok yapay neden"],
  ["ses niye kısık", "videonun sesi neden az çıkıyo | ses niye çok kısık | videonun sesi neden kısık"],
  ["altyazı niye kayık", "altyazı neden sesle aynı anda değil | altyazılar niye kayıyo böyle | altyazı neden sese uymuyo"],
  ["internete bakabiliyor musun", "internetten bi şeye bakabilir misin bana | güncel haberlere ulaşabiliyo musun | internetten haber çekebiliyo musun"],
  ["claude gibi olabilir misin", "sen insan gibi misin | sen kimsin ya | yapay zeka mısın sen"],
];

test("her bilginin kavram satırı vardır, adı defterdekiyle aynıdır", () => {
  assert.deepEqual(KAVRAM.map(([ad]) => ad), BILGI.map(([s]) => bilgiAdi(s)));
});

test("aynı şeyi başka sözlerle soran söz kendi bilgisini bulur", () => {
  for (const [ad, sozler] of SORULAR) for (const s of sozler.split(" | ")) assert.equal(adi(bilgileri(s)), ad, s);
});

test("iki yol aynı bilgiyi gösterirse emin olunur, yalnız kavram bulduysa yapay zekâ da onaylar", () => {
  assert.ok(bilgiBul("altyazılar niye kayıyo böyle")[0].puan >= KESIN);
  const [x] = bilgiBul("yazılar sesle niye aynı anda değil");
  assert.equal(adi([x]), "altyazı niye kayık");
  assert.ok(x.puan < KESIN);
});

test("iş isteyen söz, hikâye cümlesi, o günü ya da tek videoyu soran söz kavramdan bilgi almaz", () => {
  for (const s of ["podu kapatır mısın hemen lütfen", "ne yapabilirim", "kanal kaç para kazanmış", "yatay olsun ama tamam mı", "otopilotum ne durumda", "hangi videom daha çok izlendi", "yüzler değişsin", "altyazıyı kapat", "müziği değiştirir misin", "adamın yüzü birden değişir ve kaçar", "kadın neden adama cevap vermiyor", "bugün kaç hata düzelttin", "son video neden az izlendi", "bu videonun sesi niye kısık", "pythonda sayı nasıl yuvarlanır", "yedek oyuncu ne zaman girecek",
    "Neden sinek ellerini ovuşturur", "Kumaş ne kadar genişse iniş o kadar yavaştır.", "saatçi gece yarısı bozuk saati onarır ve neden durduğunu anlar sonra kapıyı açıp dışarı çıkar ama kimse yoktur"]) assert.deepEqual(kavramBul(s), [], s);
});

test("uzun söz aramayı kilitlemez", () => {
  const basla = Date.now();
  for (const s of ["video ne kadar sürüyo ".repeat(200), "el ".repeat(2000) + "neden", "a".repeat(5000)]) bilgileri(s);
  assert.ok(Date.now() - basla < 500);
});
