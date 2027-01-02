/**
 * Bilgi defteri: ekibin bildiklerini bota öğretir. Mert "eller niye bozuk çıkıyo", "pod kapanınca videolar gider mi" diye sorunca küçük model
 * yanıtı bilmediği için uyduruyor ya da soruyu yeni video isteği sanıyordu. Sorusuna uyan en çok iki bilgi yalnız o mesajın yönergesine
 * eklenir: yönerge büyümez, bildiği sınırsız artabilir. Yeni bilgi öğretmek için BILGI'ye satır eklenir.
 *
 * Yazılacak bilgi kodda ya da ölçümde doğrulanmış olmalı. O an değişen şey (bakiye, kuyruk, ortalama süre) yazılmaz, DURUM'da durur.
 * Depo herkese açıktır: hesap, kimlik, anahtar ve Mert'in gerçek sözü buraya girmez.
 */
import { KART_ADI, KART_SAAT, KARTLAR } from "./runpod.js";
import { kavramlari } from "./bilgi_kavram.js";
import { benzerSozler, dizinKur, sadele, yaziyiAc } from "./soz_defteri.js";

/** [Mert'in sorabileceği sözler, yanıtı kurmaya yeten bilgi] */
export const BILGI = [
  // Üretim
  ["video nasıl yapılıyor | baştan sona nasıl üretiyorsun | videoyu nasıl hazırlıyorsun anlat | hangi aşamalardan geçiyor | bir video nasıl oluşuyor | arkada neler oluyor üretirken",
    "Sırası: senaryoyu sahne sahne yazarım; pod açılınca her sahnenin resmi çizilir ve denetçi bakar, bozuk çıkan yeniden çizilir; resimler harekete çevrilir; yüz, doku ve netlik düzeltilir, 60 kareye çıkar; anlatıcı sesi, müzik, olay sesleri ve altyazı eklenir; kapak ve başlıkla YouTube'a yüklenir. Bitince videoyu kare kare inceler, gördüğüm kusuru sonraki videolarda düzeltirim."],
  ["neden daha uzun video yapamıyoruz | 1 dakikalık video olur mu | en uzun kaç saniye | neden 30 saniye sınırı var | 2 dakika video yapsana olur mu | 45 saniye yapabilir miyiz",
    "Tek video en çok 30 saniyedir ve her 5 saniye ayrı bir sahnedir. Süre uzadıkça üretim ve maliyet artar, kişiyi ve eşyayı her sahnede aynı tutmak zorlaşır. Daha uzunu için iki yol var: aynı kahramanla dizi yapmak ya da bitmiş bölümleri Film ekranında birleştirmek; birleştirme yeniden çizmez, en çok 13 dakikalık film olur."],
  ["video neden bu kadar uzun sürüyor | niye yavaş üretiyor | daha hızlı olamaz mı | üretim süresi neden uzun | yarım saat sürüyor niye | hızlandıramaz mıyız | videolar niye geç bitiyor | bir video neden yarım saat | neden bu kadar bekliyorum",
    `Zamanın çoğu çizime gider: her sahnenin resmi birkaç kez denenir, sonra her sahne harekete çevrilir, en sonda doku, büyütme ve 60 kare adımı gelir. ${KART_ADI} kartında 15 saniyelik dikey video yaklaşık ${KARTLAR[KART_ADI].dk.join("-")} dakika sürer. Kaliteyi düşüren hızlandırma bilerek kullanılmaz. Hızlı istersen Kurgu ayarını Sade yapmak yakın planları kaldırır, 720p de 4K'dan kısa sürer.`],
  ["eller neden bozuk çıkıyor | parmaklar niye garip | el kol bozuk oluyor neden | eller için ne yapıyorsun | altı parmak çıkıyor niye | elleri nasıl düzeltiyorsun",
    "El, çizim modellerinin en zayıf yeridir: küçük yer kaplar, parmaklar üst üste gelir. Her karedeki elleri ayrı bir el denetçisi puanlar; bozuk el yakından büyütülüp yeniden çizilir, puanı artmazsa eskisi kalır, el başına en çok üç deneme yapılır. Gözden kaçanı \"2. sahnede eli bozuk\" diye yazarsan kaydederim ve sonraki videoların tarifini ona göre değiştiririm."],
  ["yüzler neden garip | yüz niye değişiyor sahnede | aynı adam başka biri gibi çıkıyor niye | karakter neden aynı kalmıyor | yüzü nasıl aynı tutuyorsun | gözler neden boş bakıyor",
    "Model her sahneyi ayrı çizer, o yüzden kişi kayabilir. Bunu önlemek için önce kişinin portresi çizilir, her sahne ona ve aynı tarife bakarak çizilir, sonra yüz portreyle karşılaştırılır, benzemiyorsa yakından yeniden çizilir. Uzaktan çekilen küçük yüz en zor olanıdır, bu yüzden uzak çekim az kullanılır."],
  ["neden seedance gibi olmuyor | sora gibi yapamıyor muyuz | kling kalitesi neden yok bizde | büyük şirketlerin videosu neden daha iyi | veo ile farkımız ne | onlarla aramızdaki fark ne",
    "Onlar çok daha büyük, kapalı ve paralı modeller. Biz açık modelleri kendi kiraladığımız kartta çalıştırıyoruz: video başına yalnız kart parası ödenir ve her adımı değiştirebiliriz. Fark en çok ellerde, uzak yüzlerde ve hızlı harekette görülür; el denetçisi, gerçek fotoğraf modeli, yüz ve doku düzeltmesi bu farkı kapatmak için eklendi. Birebir aynı olur diye söz veremem."],
  ["hangi yapay zekayı kullanıyorsun | hangi modeller var içinde | videoyu ne çiziyor | hangi model yapıyor | resimleri hangi yapay zeka çiziyor",
    "Senaryoyu gpt-oss-120b ve qwen yazar, sahne resimlerini FLUX.2 klein ile Z-Image-Turbo çizer, resimleri Kandinsky 6 harekete çevirir, anlatımı VoxCPM2 okur (çalışmazsa Chatterbox). Seninle konuşan taraf gpt-oss ailesinden bir modeldir. Hepsi açık model."],
  ["kanalı nasıl anlatayım | kanalı arkadaşıma nasıl anlatayım | kanalımız ne hakkında | kanal tanıtımı nasıl olsun | kanalda ne var diyene ne diyeyim",
    "Şöyle diyebilirsin: \"Yapay zekâyla kısa filmler yapan bir kanal. Her video 15-30 saniyede küçük bir hikâye anlatıyor, sonunda da bir sürpriz oluyor. Senaryosunu, görüntüsünü, sesini ve müziğini yapay zekâ hazırlıyor.\" Yanına en çok izlenen videonun bağlantısını da gönder, anlatmaktan daha çok işe yarar."],
  ["yapay zeka nasıl çalışıyor | yapay zeka nedir | yapay zeka ne demek | yapay zeka nasıl öğreniyor",
    "Yapay zekâ, çok sayıda örneğe bakıp aradaki düzeni öğrenen bir programdır. Yazı yazanı, cümlenin devamına en uygun sözü her seferinde yeniden tahmin eder; resim çizeni, karışık noktalardan başlayıp adım adım tarife uyan görüntüyü çıkarır. İnsan gibi anlamaz, öğrendiği örneklere benzeteni yazar; bu yüzden bazen emin bir dille yanlış söyleyebilir."],
  ["bana hatırlatma yapabiliyor musun | hatırlatıcı nasıl çalışıyor | alarm kurabiliyor musun | saatinde haber verebiliyor musun bana | her gün hatırlatabilir misin",
    "Evet. Ne zaman ve neyi istediğini yaz: \"yarın sabah 9 da kirayı yatırmamı hatırlat\", \"2 saat sonra hatırlat\", \"her gün sabah akşam ilacımı hatırlat\", \"her salı ve perşembe 9 da çöpü hatırlat\". Vakti gelince buradan yazarım, en çok 15 dakika geç kalabilirim. Bekleyenleri görmek ve silmek için \"hatırlatmalarımı göster\" yaz. Saatini sen seçtiğin için sessiz saatlerde de öter."],
  ["pod kapanınca videolar gider mi | videolar kaybolur mu | podu silersem videolara ne olur | videolar nerede saklanıyor | eski videolar duruyor mu",
    "Kaybolmaz. Biten video YouTube'a yüklenir; dosyası da poddan ayrı ağ diskinde durur, pod kapansa da silinmez. Yükleme takılırsa video diskten yeniden yüklenir, baştan üretilmez. Son 10 videonun yazısız görüntüsü 6 gün daha saklanır: o sürede sesi, müziği, altyazısı ya da tek sahnesi baştan üretmeden değişir."],
  ["pod ne demek | vds ne işe yarıyor | neden pod açıyoruz | pod olmadan video olmaz mı | bu pod dediğin ne | kiralık bilgisayar mı bu | gpu ne demek | gpu nedir | ekran kartı ne işe yarıyor bizde",
    `Pod, videoyu çizen kiralık güçlü bilgisayardır. GPU onun ekran kartıdır, görüntüyü o çizer; bizdeki ${KART_ADI}. Ben, kuyruk ve senaryo podsuz da çalışırız, ama görüntü yalnız podda çizilir. Pod sen istediğinde ya da kurduğun otopilotla açılır, işi bitip boşta kalınca kendini kapatır.`],
  ["pod saatlik kaç para | pod açıkken ne kadar yakıyor | a40 kaç dolar | h100 kaç dolar | bir video ne kadara mal oluyor nasıl hesaplıyorsun | para neye gidiyor | neden bu kadar para gitti | pod kapalıyken neden para eksiliyor | disk parası niye yazıyor | disk kirası ne | disk ne kadar tutuyor | video yapmasam da para gider mi",
    `Para iki yere gider: pod açıkken saatte ${KART_SAAT} dolar yazar, videonun tutarı podun açık kaldığı dakikadan çıkar. Bir de ağ diskinin kirası vardır, pod kapalıyken de günde yaklaşık 1,9 dolar yazar; modeller ve videolar o diskte durur. Yapay zekâ metinleri ve bot ücretsizdir.`],
  ["neden a40 kullanıyoruz | hangi ekran kartını kullanıyoruz | ekran kartı ne | neden h100 kullanmıyoruz | h100 daha hızlı değil mi | a40 daha ucuz değil mi | başka kart olmaz mı | ucuz kart alsak | kart değiştirsek olur mu",
    `Üretim yalnız A40 ile açılır, en ucuza o geliyor: saati ${KARTLAR.A40.saat} dolar, H100'ün ${KARTLAR.H100.saat} dolar. H100 aynı videoyu daha kısa sürede çizer ama video başına daha pahalıya gelir. Boş A40 yoksa başka karta geçmem, boşalmasını bekler ve arada yeniden denerim.`],
  ["boş kart yok diyor ne demek | a40 bulunamadı niye | h100 bulunamadı niye | neden bekliyor üretim başlamıyor | boş a40 bekleniyor yazıyor | kart ne zaman boşalır | kart yok diyor niye | neden kart bulamıyorsun",
    `Kiraladığımız yerde o an boş ${KART_ADI} kalmamış demektir, senden ya da bottan kaynaklanmaz. Üretimi başlattıysan sıraya girerim, 15 dakikada bir yeniden denerim, kart boşalınca kendiliğinden başlar; beklerken pod parası yazmaz. Ne zaman boşalacağını kimse bilemez.`],
  ["pod ne zaman kapanır | kendi kapanıyor mu pod | podu kapatmayı unutursam ne olur | boşta kalırsa para yazar mı | kapanma süresi ne işe yarar",
    "İş bitince pod, Kapanma Süresi ekranında yazdığın kadar bekler ve kendini siler; yazmadıysan 60 saniyedir. Kendini kapatamazsa ben kapatırım. Süreyi uzatmak yalnız art arda video yapacaksan işe yarar, beklediği her dakika para yazar."],
  ["neden pod olmadan önizleme yapabiliyorsun | önizleme ücretsiz mi | sahneleri önceden görebilir miyim | üretmeden önce bakabilir miyim | taslak resimler neden farklı",
    "Kuyruktaki işin sahnelerini pod açmadan, ücretsiz günlük haktan çizip gösterebilirim. Resimler taslaktır: pod daha büyük çizer, denetler ve kusurluyu yeniler. Beğenmediğin sahneyi yazınca yalnız o değişir. Böylece para yazmadan önce hikâyeyi görürsün."],
  ["neden ağır çekim gibi | hareket niye yavaş duruyor | neden yapmacık hareket ediyorlar | karakter neden donuk",
    "Sahne tarifi uzun ve çok işli olunca model hareketi yavaşlatır. Bu yüzden her sahneye tek ve bütün bedenle yapılan bir iş yazılır, harekete giden metin kısa tutulur. Yine de yavaş gelen sahneyi numarasıyla yazarsan kaydeder, sonrakilerde düzeltirim."],
  ["4k mı 1080p mi yapmalı | hangi kalite daha iyi | 4k fark eder mi | telefonda 4k belli olur mu | 720p yeter mi | kalite seçmede ne önerirsin | 1080 mi 4k mı | 1080 mi 4k mı seçeyim | 720 mi 1080 mi | 4k niye yok | 4k yapabiliyor muyuz | 4k seçebilir miyim",
    "720p, 1080p ve 4K seçilebilir, hepsi 60 karedir. Shorts telefonda izlenir, orada 1080p ile 4K arasındaki fark çok az görünür; 4K üretimi ve yüklemeyi uzatır. Önerim: Shorts için 1080p, büyük ekranda izlenecek yatay video için 4K. 720p en hızlısıdır, deneme için uygundur.",
    /(?<![a-zA-ZÀ-ɏ])4k\s+(?:ni[yç]e|neden)\s+(?:yok|olmuyor?)(?![a-zA-ZÀ-ɏ])/iu],
  ["dikey mi yatay mı daha iyi | shorts mu normal video mu | hangisi daha çok izlenir | short mu yapalım uzun mu | shorts mu yatay mı | dikey mi olsun yatay mı sence",
    "Yeni kanal için Shorts daha hızlı izleyici bulur, çünkü YouTube onu takip etmeyenlere de gösterir. Yatay video aramadan ve öneriden yavaş büyür ama izlenme saati biriktirir; Shorts'un süresi o saate sayılmaz. 30 saniyelik videoda önerim Shorts, uzun film için yatay."],
  ["senaryoyu nasıl yazıyorsun | hikayeyi kim yazıyor | senaryo neye göre çıkıyor | senaryo neden saçma oldu | hikaye mantıksız niye",
    "Senin sözünü olduğu gibi alırım: kahraman, yer ve olay senin yazdığındır. Bir model hikâyeyi yazar, başka bir model baştan okuyup mantıksız yerleri ve unutulan isteği düzeltir. Yazdığın ne kadar somutsa (kim, nerede, ne oluyor, nasıl bitiyor) sonuç o kadar isabetli olur. Beğenmediğin yeri yazarsan üretimden önce ücretsiz değiştiririm."],
  ["rastgele konuyu nasıl seçiyorsun | konuyu neye göre buluyorsun | kendi bulduğun konular nereden geliyor | konu seçerken neye bakıyorsun",
    "Gerçekte işe yarayan şaşırtıcı yöntemler ve gerçek hayvan davranışlarından yola çıkarım; iki model ayrı ayrı adaylar yazar, bir editör çekilebilir ve mantıklı olanı seçer. Son konular aklımdadır, aynısını yinelemem. Kanalda tutan tarz ve süre de seçime girer. Fikir defterinde yazın varsa önce o çekilir."],

  // YouTube ve büyüme
  ["günde kaç video yükleyebilirim | youtube sınır koyuyor mu yüklemeye | günde 10 video atsam olur mu | çok video atmak zararlı mı | kaç video atmalıyım günde",
    "YouTube bottan günde 100 yüklemeye kadar izin verir, yani pratik sınır para ve süredir. Çok video tek başına kanalı büyütmez: her video kendi izlenme oranıyla yayılır. Şu an günde 6 deneme videosu çıkıyor; asıl farkı sayı değil kalite yapar."],
  ["neden günde 3 video | neden 3 video | niye sadece 3 deneme | neden günde 3 deneme yapıyorsun | deneme sayısı neden az | neden günde 6 video | neden günde 6 deneme yapıyorsun | deneme videosu ne | bu denemeler ne işe yarıyor",
    "Deneme, ekibin kaliteyi ölçmek için yaptırdığı videodur ve günde en çok 6 kez yapılır: pod parası sınırlı kalsın, arada bulunan kusur sonraki denemeden önce düzeltilsin diye. Bu sınır yalnız denemeler içindir; sen istediğin an, istediğin sayıda video üretebilirsin."],
  ["videoyu telefona nasıl indiririm | videoyu telefona indir | videoyu whatsapptan nasıl atarım | videonun dosyasını nasıl alırım | videoyu galeriye kaydedebilir miyim | videoyu arkadaşıma nasıl gönderirim",
    "En kolayı linkini göndermek: \"son videonun linkini at\" yaz, gelen linki WhatsApp'a yapıştır. Dosyasını istersen Sosyal Medya ekranında Videolar'a gir, videonun kartından dosyasını iste; buraya gelir, telefona kaydedebilir ya da iletebilirsin. Kopyalar 30 gün saklanır, 50 MB'tan büyüğü indirme düğmesiyle gelir."],
  ["videonun başı neden önemli | ilk saniyeler niye önemli | ilk 3 saniye ne | izleyici neden kaçıyor | başta ne olmalı | kanca ne demek",
    "Shorts'ta izleyici ilk 1-3 saniyede kaydırıp geçer; çoğu kaçarsa YouTube videoyu daha az kişiye gösterir. Bu yüzden olay ilk karede başlamalı, soru hemen doğmalı. Video Ayarları'nda Açılış'ı \"Sonu Başta\" yaparsan çözümden hemen önceki an başta görünür, sonra hikâye başa döner."],
  ["izlenmeler neden düşük | videolar niye izlenmiyor | neden izlenmiyoruz | kanal neden büyümüyor | izlenme nasıl artar | kanalı nasıl büyütürüm | izlenmek için ne yapmalıyım | ne yapsam kanal büyür | bugün ne yapsam sence kanal için | kanal için ne önerirsin | nasıl daha çok izleniriz",
    "En çok üç şey belirler: ilk saniyede izleyicinin kalması, videonun sonuna kadar izlenmesi, başlık ve kapağın merak uyandırması. Yeni kanalda ilk haftalar düşük olur, YouTube kimin seveceğini dener. Yapılacak sıra: Karne ekranında tutan süre, tarz ve saate bak, onu tekrarla; açılışı Sonu Başta ile dene; tutan videonun devamını dizi yap; geride kalan videonun başlığını Yeni Başlık ekranından değiştir. Önce gerçek sayılara (bak, videolar) bakıp ona göre tek öneri ver."],
  ["hangi saatte yayınlamalı | en iyi yayın saati | kaçta atsam daha çok izlenir | en iyi saat kaç | en iyi saat hangisi | hangi saatte atmak daha iyi | saat fark eder mi | gece mi gündüz mü atalım",
    "Shorts'ta saat, normal videodaki kadar belirleyici değildir; video günlerce gösterilir. Yine de Türkiye için akşam 18.00-22.00 iyi bir başlangıçtır (genel bilgi, tahmin). Kesin yanıtı kanalın verir: yeterli video birikince Karne ekranı en çok tutan saati bulur ve yayın takvimine yazar.",
    /(?<![a-zA-ZÀ-ɏ])(?:hangi saatte|(?:saat\s+)?ka[cç]ta|ne zaman)\s+(?:video(?:yu|lar[ıi])?\s+)?(?:at|yay[ıi]nla|payla[sş]|y[uü]kle)(?:sam|sak|sem|sek|ay[ıi]m|al[ıi]m|yay[ıi]m|yal[ıi]m|yeyim|yelim|mal[ıi](?:y[ıi]m|y[ıi]z)?|meli(?:yim|yiz)?)(?![a-zA-ZÀ-ɏ])/iu],
  ["youtube ne zaman para verir | para kazanmak için kaç abone lazım | shorts para kazandırır mı | reklam geliri ne zaman | kaç izlenme lazım para için | bin abone olunca para gelir mi",
    "İki basamak var. Birinci: 500 abone, son 90 günde 3 video ve 3 milyon Shorts izlenmesi ya da 3.000 saat; üyelik ve alışverişi açar. İkinci, reklam geliri: 1.000 abone ve 10 milyon Shorts izlenmesi ya da 4.000 saat; 1 Şubat 2027'den sonra başvuranlardan 20 milyon ya da 8.000 saat istenir. Shorts'un süresi saate sayılmaz. Kanalın nerede olduğu Para Kazanma ekranında (ekran işi, deger para_kazanma)."],
  ["yapay zeka videosu yasak mı | youtube ceza verir mi yapay zekaya | kanalımız kapanır mı | ai video para kazanır mı | telif yer miyiz | bu videolar telif yer mi",
    "Yapay zekâ videosu yasak değil. YouTube iki şey ister: gerçek sanılabilecek video \"değiştirilmiş içerik\" diye işaretlensin, bunu yüklerken ben yapıyorum; içerik birbirinin kopyası, emek içermeyen seri üretim olmasın, yoksa para kazanma reddedilebilir. O yüzden her videonun kendi hikâyesi var. Hazır müziklerin telifi serbesttir; kendi eklediğin müziğin hakkı sende olmalı."],
  ["başlık nasıl olmalı | iyi başlık ne demek | kapak nasıl olsun | başlığa ne yazalım | hashtag işe yarar mı | etiket önemli mi",
    "Başlık kısa olsun, merak bıraksın ama sonu söylemesin; videoda olmayanı vaat etmesin. Kapakta tek yüz ya da tek nesne ve en çok üç dört sözcük yeter. Etiketlerin etkisi azdır, iki üç konu etiketi kâfi. Geride kalan videonun başlığını Yeni Başlık ekranından değiştirebilirim."],
  ["otomatik onaylı takvim farkı ne | yayın modu nedir | yayın modları ne işe yarar | takvim ne işe yarıyor | video neden kendiliğinden yayınlandı | neden gizli yükledin | takvim modu ne",
    "Üç yayın modu var. Otomatik: biten video hemen herkese açılır. Takvim: gizli yüklenir, seçtiğin saatlerin ilk boşunda açılır. Onaylı: gizli yüklenir, sen düğmeye basana kadar açılmaz. Yayın Modu ekranından değiştirilir; istersen aynı yerdeki Kalite Kapısı kesin kusurlu videoyu senden habersiz yayına çıkarmaz."],
  ["youtube neden koptu | niye tekrar bağla diyor | hesap neden gidiyor | youtube bağlantısı kalıcı mı | sürekli bağlamam mı gerekiyor",
    "YouTube bağlantısı kalıcıdır, süresi yoktur. Kendiliğinden yalnız şunlarda kapanır: Google hesabının şifresi değişirse, izni Google hesabından kaldırırsan ya da çok uzun süre hiç kullanılmazsa. Tek seferlik hata kopma sayılmaz, birkaç kez yeniden denerim; gerçekten koptuysa düğmesiyle haber veririm. Şu an bağlı mı, DURUM'da yazar."],
  ["tiktok nasıl bağlanıyor | instagrama nasıl atarız | neden buffer lazım | buffer ne | tiktoka direkt atamaz mısın | instagram neden bağlanmıyor",
    "TikTok ve Instagram, Buffer adlı ücretsiz hizmet üzerinden gider; TikTok kendi kapısında denetimsiz uygulamanın videosunu yalnız gizli yayınlıyor. Bir kez yapılır: Buffer'a üye olup hesaplarını orada bağlarsın, verdiği anahtarı bana yapıştırırsın. Ücretsizinde üç hesap ve hesap başına 10 sıradaki video olur. Instagram hesabı profesyonel (ücretsiz) olmalı."],
  ["yorumlara sen cevap verebilir misin | otomatik yorum yanıtlama var mı | yorumları kendin cevapla | yorum yazıyor musun | yorumlara kendin cevap yazsana olur mu | yorumlara neden otomatik cevap vermiyorsun",
    "Yanıtı ben yazarım ama göndermek için senin dokunuşun gerekir: YouTube, kullanıcı adına yazılan her yorum için önceden onay ister. Yorumlar ekranında hazır yanıtları görür, beğendiğini tek dokunuşla gönderirsin."],
  ["yabancılar da izlesin | ingilizce yapabilir miyiz | başka ülkelere açılmak | yabancı dilde video olur mu | altyazı çevirisi var mı",
    "İki yolu var. Çeviri: yayındaki videonun başlığı, açıklaması ve altyazısı başka dillere çevrilir, ses Türkçe kalır. Yabancı dilde sürüm: bağlı bir hesabın dilini İngilizce, İspanyolca ya da Almanca seçersen aynı video oraya o dilde anlatımla ayrıca gider."],
  ["başka kanalları takip et | rakip kanalları incele | rakiplerimiz ne yapıyor | o kanalı kopyala",
    "Bir kanalı ya da videoyu arayıp anlatabilirim, beğendiğin kanalı İlham Kanalları'na eklersen konu seçerken havasından yararlanırım. Başka kanalların sayılarını toplayıp sürekli kıyaslamam: YouTube'un kuralları bunu yasaklıyor. Kopya video da para kazanmayı tehlikeye atar."],

  // Botun ekranları ve özellikleri
  ["otopilot ne işe yarıyor | seri üretimle otopilotun farkı ne | otopilot nasıl çalışıyor | sen kendi kendine video yapabilir misin | otomatik üretim nasıl olur",
    "Otopilot seçtiğin gün ve saatlerde, verdiğin günlük video ve para sınırıyla kendiliğinden üretir; kapatana kadar sürer. Seri üretim bir kereliktir: söylediğin adet bitince durur. İkisi de para harcar, bu yüzden otopilotu yalnız sen açarsın. Konuyu önce fikir defterinden alırım, boşsa kendim bulurum."],
  ["karne ne | neyin tuttuğunu nereden biliyorsun | kendini nasıl geliştiriyorsun izlenmeye göre | hangi video tuttu nasıl anlıyorsun | karne ne işe yarıyor | karne ekranı nedir",
    "Son 50 videonun izlenmesini üç saatte bir ölçerim. Pazartesi haftalık, ayın birinde aylık karne gelir: en çok tutan süreyi ve saati ayara yazarım, tek düğmeyle geri alırsın; tutan tarz konu seçimine girer. En az beş video ve 100 izlenme birikmeden sonuç çıkarmam, az sayıyla yanılırım."],
  ["kendi sesimi nasıl eklerim | ses klonlama nasıl oluyor | benim sesimle okur mu | başkasının sesini klonlar mısın | ünlü sesi yapabilir misin | kendi sesimi kullanabilir miyim | videoda benim sesim olabilir mi",
    "Kendi Sesin ekranında yazan kısa metni sesli mesajla okuman yeter, videolar o sesle anlatılır; en çok beş ses saklanır. Metnin içinde sesin sahibinin izni de okunur. Bu yüzden ünlülerin ya da izni olmayan birinin sesi klonlanmaz. Sessiz bir odada okursan daha çok benzer."],
  ["kendi müziğimi koyabilir miyim | müzik nasıl değişir | müzikler nereden geliyor | hangi müziği seçiyorsun | müzik nerden geliyor | müziği nerden buluyorsun",
    "Hazır müzikler telifsiz kütüphanedendir ve hikâyenin duygusuna göre seçilir. Sohbete müzik dosyası atarsan Kendi Müziğin ekranına girer ve videolarda o çalar; en çok 10 müzik, dosya başına 20 MB. Yayınlayacağın müziğin hakkı sende olmalı. Müziği kısmak ya da kapatmak Anlatıcı ayarındadır."],
  ["bitmiş videoyu düzeltebilir misin | yayınlanan video değişir mi | videoyu sıfırdan mı yapmak lazım | sadece bir sahneyi değiştirmek | sesi beğenmedim baştan mı üretilecek | videoyu sonradan düzeltebilir miyim | çıkan videoyu değiştirebilir miyim",
    "Baştan üretmek gerekmez. Son 10 videonun görüntüsü 6 gün saklıdır: Çizmeden Düzelt ile sesi, müziği, altyazısı, kapağı ya da tek sahnesi değişir. YouTube yüklenmiş dosyanın yerine yenisini koydurmaz, bu yüzden düzeltilen video ayrı ve gizli yüklenir; beğenirsen onu açar, eskisini gizlersin. Başlık ve açıklama ise yayındayken de değişir."],
  ["dizi nasıl yapılıyor | aynı karakterle devam etsin nasıl | dizi ne işe yarıyor | bölüm bölüm olur mu | devam videosu nasıl çekilir | kahraman aynı kalır mı | dizi yapabiliyor muyuz | dizi olur mu",
    "Dizide kahramanın tarifi, sesi ve ilk bölümde çizilen görseli saklanır; her yeni bölüm ona bakarak çizilir ve önceki bölümün nerede, nasıl bittiğini bilir. \"Şu videodan dizi yap\" ya da yeni bir konu yazman yeter. Etkileşimli türünde bölüm A mı B mi diye biter, devamını yorumlar seçer."],
  ["konu önerebiliyor musun | nasıl konu isterim senden | önerdiğin konuyu beğenmezsem ne olur | fikir bulabiliyor musun bana",
    "\"Hayvanlı 3 konu öner\" gibi yazarsan numaralı konular yazarım; numaraya dokununca ya da \"ikinciyi yap\" yazınca o konunun senaryosu yazılır. Beğenmezsen \"daha komik olsun\" gibi nasıl olsun yaz, yenilerini bulurum. Konu istemek para harcamaz, pod açmaz."],
  ["fikir defteri ne | aklıma gelen fikirleri nereye yazayım | fikirlerimi saklar mısın | fikir yazınca ne oluyor | fikir defteri ne işe yarıyor",
    "\"Fikir: ...\" diye yazdığın cümle deftere girer, video başlatmaz ve para harcamaz. Otopilot ya da seri üretim sıradaki konuyu önce oradan alır. En çok 50 fikir durur."],
  ["fotoğraftan video olur mu | kedimin fotoğrafından film | resmimi atsam video yapar mısın | kendi kahramanımı eklemek | fotoğraf atsam film yapar mısın | resimden video nasıl oluyor",
    "Hayvan, oyuncak, çizim ya da ürün fotoğrafından olur; gerçek insan görünen fotoğraftan (sen, ailen, bir ünlü) olmaz. Fotoğrafı sohbete at: kahraman olarak saklanır ve videolarda ona bakılarak çizilir. Net, tek ve önden çekilmiş fotoğraf en iyi sonucu verir."],
  ["yapay zeka yoğun diyor neden | neden cevap vermedin | niye geç cevap yazıyorsun | hakkın bitti ne demek | günlük hak ne",
    "Konuşurken ve senaryo yazarken ücretsiz yapay zekâ kullanırım; onun dakikalık ve günlük hakkı var. Dolunca sıradaki modele geçerim, hepsi doluysa kısa süre bekletirim. Video üretimi bundan etkilenmez, çünkü o podda çalışır. Ekranlar, düğmeler ve kayıttan yanıtladığım sorular (kaç video çıktı, harcama, pod, sıra) her zaman çalışır.",
    /^(?![^]*(?:yorum|izleyici|takip[cç]i))[^]*(?<![a-zA-ZÀ-ɏ])(?:ni[yç]e|neden)\s+(?:bana\s+)?(?:(?:ge[cç]\s+)?(?:cevap|yan[ıi]t)\s+(?:ver(?:m[iı]|i)yor?s?[uü]n|vermedin|yazm[ıi]yor?s?[uü]n)|yazm[ıi]yor?s?[uü]n|sustun)(?![a-zA-ZÀ-ɏ])/iu],
  ["sen nerede çalışıyorsun | bilgisayarım kapalıyken çalışır mısın | telefonum kapalıyken devam eder misin | seni kim ayakta tutuyor | sen kapanırsan ne olur",
    "Cloudflare'in sunucularında çalışırım; telefonun ve bilgisayarın kapalıyken de sürerim. 15 dakikada bir kendi işlerime bakarım. Yeni sürümüm bozuk çıkarsa kendiliğinden eskisine dönerim, tamamen susarsam dışarıdaki nöbetçi beni yeniden uyandırır. Ayarların her pazar yedeklenir."],

  // Botun kodu ve onarımı
  ["hatanı nasıl düzeltiyorsun | kendi kodunu nasıl onarıyorsun | kendini nasıl tamir ediyorsun | bozulunca ne yapıyorsun | kod yazabiliyor musun gerçekten",
    "Hata olunca o anki dokunuşu ve hata yerini saklarım. Onarıcım kodumun kopyasında aynı ekranı yeniden açar, hatayı kendi gözüyle görür, düzeltmeyi yazar, sonra aynı ekranı ve bütün testleri koşar; ikinci bir model değişikliği okur. Hepsi geçerse yeni sürüm yayına girer ve sana yazarım, beğenmezsen Geri Al dersin. Pod açma, para, anahtar, giriş ve yayın koduna kendim dokunamam.",
    /(?<![a-zA-ZÀ-ɏ])kend(?:i|ini)\s+(?:(?:kendini|kodunu|hatan[ıi]|hatalar[ıi]n[ıi]|nas[ıi]l|ger[cç]ekten)\s+){0,2}(?:d[uü]zelt|onar|tamir\s+ed)[a-zA-ZÀ-ɏ]*(?:s[uü]n|\s+m[ıiuü]s[ıiuü]n)(?![a-zA-ZÀ-ɏ])/iu],
  ["sana yeni özellik ekletebilir miyim | istediğim şeyi kendine ekler misin | kendini nasıl geliştiriyorsun | yeni bir şey öğrenebiliyor musun",
    "Ne istediğini düz yazıyla yaz, kendi koduma eklemeyi denerim: önce küçük parçalara bölerim, yazarım, kopyamda denerim, testler geçerse yayınlarım. Olmazsa gece bir daha denerim, yine olmazsa dürüstçe söylerim. Para, yayın, silme ve giriş işlerine dokunan istekleri kendim yazamam."],
  ["kuyruk nerede tutuluyor | kuyruğu nasıl okuyorsun kodunda | kayıtların nerede | verileri nerede saklıyorsun | veritabanın var mı",
    "Kuyruk, Cloudflare'deki kayıt depomda uret_kuyruk adlı listedir; her öğe bir iştir: kimlik, konu, başlık, sahne tarifleri, okunacak sözler, süre, kalite. Onu yalnız kuyrukOku işlevi okur. Pod biten işi ayrı bir listeye (uret_biten) yazar, okurken ikisi birleşir: böylece sen iş eklerken pod da yazarsa hiçbir iş kaybolmaz."],
  ["kodunda en zor yer neresi | kodun kaç satır | hangi dilde yazıldın | seni hangi dille yazdılar | kodunu görebilir miyim | nasıl programlandın",
    "Bot tarafım JavaScript ile yazılı ve Cloudflare Workers'ta çalışır; podda videoyu yapan taraf Python'dur. İkisi aynı GitHub deposundadır. Her değişiklikten önce binlerce otomatik test koşar, biri kalırsa sürüm yayına çıkmaz."],
  ["sessiz saat ne | sessiz saatler ne işe yarıyor | gece mesaj gelir mi | sessiz saatte ne oluyor",
    "Sessiz saatlerde mesajlarım yine gelir ama telefonun ötmez. Açık kalan pod, azalan bakiye ve kapanan YouTube oturumu gibi beklemesi para ya da yayın kaybettiren haberler her saatte öter. Saatleri Sessiz Saatler ekranından seçersin."],
  ["yedek alıyor musun | yedek nasıl çalışıyor | yedekte neler var | yedek ne işe yarıyor | ayarlarım kaybolur mu",
    "Ayarların, kuyruk, üretim geçmişi, diziler ve öğrendiklerim haftada bir tek dosya olarak bu sohbete gelir; Yedek ekranından istediğin an da alırsın. Geri yüklemek için dosyayı sohbete göndermen yeter, önce ne değişeceğini gösteririm. Dosyada şifre ve hesap bağlantısı yoktur."],
  ["ses niye robot gibi | anlatıcı niye yapay duruyor | ses neden doğal değil | sesi nasıl değiştiririm | anlatan ses niye kötü",
    "Anlatımı açık bir ses modeli (VoxCPM2) okur; stüdyo sesi kadar doğal değildir. Anlatıcıyı ayarlardan değiştirebilir ya da Kendi Sesin ekranında kendi sesini ekleyebilirsin. Yanlış okunan kelimeyi Okunuş Defteri'ne yazarsan sonraki videolarda düzgün okunur."],
  ["ses niye kısık | sesi niye az çıkıyor | videonun sesi düşük niye | sesi nasıl yükseltirim",
    "Her videonun sesi bitişte aynı yüksekliğe (-14 LUFS) getirilir; ölçülemezse olduğu gibi kalır. Kısık gelen videoda önce telefonun ve uygulamanın sesine bak, yine kısıksa hangi video olduğunu yaz, kusur olarak kaydederim."],
  ["altyazı niye kayık | altyazı sesle aynı gitmiyor niye | altyazılar nasıl hizalanıyor | altyazı neden geç geliyor",
    "Altyazı sesin kendisine hizalanır: her kelime söylendiği anda yanar. Ses dinlenemezse kelimeler harf uzunluğuna göre dağıtılır, o zaman küçük kaymalar olabilir. Hangi videoda kaydığını yazarsan kusur olarak kaydederim."],
  ["internete bakabiliyor musun | internetten araştırma yapabiliyor musun | güncel haberleri biliyor musun | hava durumuna bakabiliyor musun | maç sonuçlarını biliyor musun | güncel bilgiyi nereden alıyorsun | depremleri nereden öğreniyorsun | internete bağlı mısın | internetin var mı senin | internete girebiliyor musun",
    "Evet, internete bakabiliyorum. Hava durumunu saatlik tahminden, depremleri AFAD'ın listesinden, dolar ve euroyu Avrupa Merkez Bankası'nın kurundan yazarım. Fiyat, maç, haber, kişi ve yer sorularında Vikipedi'ye ve haberlere bakarım. Bulduklarımda olmayan sayıyı yazmam, bulamadığımı söylerim. Düz yazman yeter, örneğin \"yarın Ankara'da hava nasıl\"."],
  ["claude gibi olabilir misin | chatgpt misin sen | sen kimsin | adın ne | senin adın ne | sen nesin | sen gerçek yapay zeka mısın | gpt misin | gpt misin sen | sen hangi yapay zekasın | sen hangi yapay zekasın ya | gemini misin | ne kadar akıllısın | neler yapabilirsin",
    "Mert'in video botuyum: senaryo yazar, video üretir, yayınlar, sayıları okur, kendi hatamı onarırım. Claude ya da ChatGPT değilim, daha küçük ve ücretsiz bir modelle düşünürüm. Eksiğimi ekibin yazdığı bilgi defteri, sözlük ve denetimlerle kapatırım; emin olmadığım yerde bunu söylerim."],
];

const SORU = /[?]|(?<![a-zA-ZÀ-ɏ])(?:ni[yç]e|neden|nas[ıi]l|ne(?:dir|ler|yi|ye|rede[a-zA-ZÀ-ɏ]*|reden|rden|rde)?|ka[cç][a-zA-ZÀ-ɏ]*|hangi[a-zA-ZÀ-ɏ]*|kim[a-zA-ZÀ-ɏ]*|anlat[a-zA-ZÀ-ɏ]*|a[çc][ıi]kla[a-zA-ZÀ-ɏ]*|[öo][ğg]ret[a-zA-ZÀ-ɏ]*|bilgi|merak|fark[a-zA-ZÀ-ɏ]*|[öo]neri[a-zA-ZÀ-ɏ]*|[öo]nemli|sence|m[ıiuü](?:s[ıiuü]n|y[ıiuü][mz]|y[dm][a-zA-ZÀ-ɏ]+)?|ol(?:ur|sa|maz)|yapam[a-zA-ZÀ-ɏ]+|yapsam|ats[ae][a-zA-ZÀ-ɏ]*|laz[ıi]m|[a-zA-ZÀ-ɏ]*(?:[ıiuü]yor?|ol[ua]r|bil[ıi]r|var|yok)m[ıiuü](?:s[ıiuü]n|y[ıiuü][mz])?)(?![a-zA-ZÀ-ɏ])/iu; // son parça bitişik yazılan soru eki: "alıyomusun", "olurmu"
const ara = dizinKur(BILGI, 30);
/** Emin olunan benzerlik; altındaki eşleşmeyi yapay zekâ da onaylar. */
export const KESIN = 0.7;
const EN_AZ = 0.45, YAKIN = 0.8; // ikinci bilgi, birincinin en az bu payı kadar benziyorsa eklenir

// Satırın üçüncü öğesi: benzerlikle karışan sorunun kesin deseni. "Videoyu düzeltebiliyor musun", "kendini düzeltebiliyor musun"a çok benziyor ama başka sorudur.
const adla = new Map(BILGI.map(([s, x]) => [bilgiAdi(s), x]));
const KAVRAM_PUANI = 0.6, KENDI_EN_AZ = 0.6, SORUSUZ = 0.75; // öğrenilen soruluş kısa bir listede arandığı için daha sıkı bakılır; tıpatıp benzeyende soru sözü aranmaz

/** Satırın adı: ilk sözü. Alıştırmada öğrenilen soruluş satırına bununla bağlanır. */
export function bilgiAdi(sozler) {
  return sozler.split("|")[0].trim();
}

// Kavram yalnız kısa ve açıkça soru olan sözde aranır: senaryo cümlesinde de "yüz" ve "değişir" geçer.
const KESIN_SORU = /(?:^| )(?:ni[yc]e|neden|nicin|nasil|ne|nedir|neler|neyi[nm]?|neye|neyle|nerde(?:n|sin)?|nerede(?:n|sin)?|nereye|kac[a-z]*|hangi[a-z]*|kim(?:in|ler)?|nesin|kimsin|m[iu](?:s[iu]n|y[iu][mz])?|[a-z]*(?:yo|yor|ur|ir|ar|er|ol|var|yok)m[iu](?:s[iu]n|y[iu][mz])?|[a-z]+s(?:ak|ek|am|em)|anlat(?:sana|iyo[a-z]*| bana)?$|fark[a-z]*|istiyorum)(?= |$)/;
export function kavramBul(metin) {
  const sade = sadele(yaziyiAc(metin) || metin).replace(/[^a-z\d]+/g, " ").trim();
  return sade.split(" ").length <= 12 && KESIN_SORU.test(sade) ? kavramlari(sade).slice(0, 2) : [];
}

/** Soruya uyan bilgiler: [{ soz, karsilik, puan }]; soru değilse ya da bilinen bir konu değilse []. ogrenilen: alıştırmada öğrendiği soruluşlar [{ soz, bilgi }]. */
export function bilgiBul(metin, ogrenilen = []) {
  const soru = SORU.test(metin), kesin = soru && BILGI.find(([, , desen]) => desen?.test(metin));
  if (kesin) return [{ soz: bilgiAdi(kesin[0]), karsilik: kesin[1], puan: 1 }];
  const kendi = ogrenilen.filter((x) => adla.has(x?.bilgi) && x.soz).map((x) => [String(x.soz).replaceAll("|", " "), adla.get(x.bilgi)]);
  const bulunan = [
    ...(kendi.length ? dizinKur(kendi, 30)(metin, 2).filter((x) => x.puan >= (soru ? KENDI_EN_AZ : SORUSUZ)) : []),
    ...(soru ? ara(metin, 2).filter((x) => x.puan >= EN_AZ) : []),
  ].sort((a, b) => b.puan - a.puan);
  const benzeyen = bulunan.filter((x, i) => bulunan.findIndex((y) => y.karsilik === x.karsilik) === i && x.puan >= YAKIN * bulunan[0].puan).slice(0, 2);
  const kavram = soru ? kavramBul(metin) : [];
  if (!kavram.length) return benzeyen;
  const puani = (x) => benzeyen.find((y) => y.karsilik === x)?.puan || 0; // iki yol aynı bilgiyi gösterirse yapay zekâya konu seçtirilmez
  const l = kavram.map((ad) => ({ soz: ad, karsilik: adla.get(ad) })).map((x) => ({ ...x, puan: puani(x.karsilik) && kavram.length === 1 ? Math.max(KESIN, puani(x.karsilik)) : Math.max(KAVRAM_PUANI, puani(x.karsilik)) })).sort((a, b) => b.puan - a.puan);
  return [...l, ...benzeyen.filter((x) => x.puan >= KAVRAM_PUANI && !l.some((y) => y.karsilik === x.karsilik))].slice(0, 2);
}

/** Mert gerçekten bilgi mi soruyor? Söz defterindeki iş örneği daha çok benziyorsa iş istiyordur, []. */
export function bilgileri(metin, ogrenilen = []) {
  const l = bilgiBul(metin, ogrenilen);
  return !l.length || (benzerSozler(metin, 1)[0]?.puan || 0) * 0.8 > l[0].puan ? [] : l;
}

/**
 * Konuyu yapay zekâya seçtiren istem. Benzerlik sözlere bakar: "reels e nasıl atıcaz"ı TikTok'a, "parmaklar niye saçma"yı ellere bağlayamıyordu (32 yeni sorudan 9'u; seçtirince 24'ü).
 * Uzun bölüm hiç değişmez ve baştadır: Groq onu önbellekten okur, günlük haktan düşmez.
 */
const KONULAR = `Topics a Turkish video-making bot can explain to its owner, each with sample questions:
${BILGI.map(([x], i) => `${i + 1}. ${x.split("|").slice(0, 3).map((y) => y.trim()).join(" / ")}`).join("\n")}

The owner writes one message in everyday Turkish, with typos and slang. Which topic would answer it? Match by meaning, not by words. Reply with that number only. Reply 0 when no topic is about what he asks: small talk, the plot of a story, his own life, other products, a current number or state, one particular video.`;
export const konuIstemi = (metin) => [{ role: "system", content: KONULAR }, { role: "user", content: metin }];
/** Seçilen konunun bilgisi, bilgiBul'un biçiminde; 0 ya da anlaşılmayan yanıtta []. */
export function konuOku(cevap) {
  const x = BILGI[Number(String(cevap || "").match(/^\W*(\d{1,3})(?!\d)/)?.[1] || 0) - 1];
  return x ? [{ soz: bilgiAdi(x[0]), karsilik: x[1], puan: 0 }] : [];
}
/** Konusu yapay zekâya sorulacak söz mü? Rica eden ("kapatabilir misin"), tek videoyu, o anki hâli ya da sahneyi soran ve bir iki sözlük mesaj değil. */
const RICA = /(?<![a-zA-ZÀ-ɏ])[a-zA-ZÀ-ɏ]+(?:[aeıiuü]r|[ae]bil[ıi]r)\s?m[ıi]s[ıi]n(?:[ıi]z)?(?![a-zA-ZÀ-ɏ])/iu, TEK_VIDEO = /(?<![a-zA-ZÀ-ɏ])(?:bu|[sş]u|o|son(?:uncu)?|ilk|[oö]nceki|\d+\.?)\s+(?:video|sahne|klip|ba[sş]l[ıi]|i[sş](?![a-zA-ZÀ-ɏ]))|(?<![a-zA-ZÀ-ɏ])(?:hikaye|hik[aâ]ye)(?:de|deki|nin)(?![a-zA-ZÀ-ɏ])/iu;
const ANLIK = /(?<![a-zA-ZÀ-ɏ])(?:s[ıi]rada|kuyrukta|bakiye[a-zA-ZÀ-ɏ]*|[sş]u ?an|[sş]imdi|bug[uü]n|d[uü]n|yar[ıi]n|demin|az [oö]nce)(?![a-zA-ZÀ-ɏ])/iu;
export const konuSorulur = (metin) => SORU.test(metin) && !ANLIK.test(metin) && !RICA.test(metin) && !TEK_VIDEO.test(metin) && metin.trim().split(/\s+/).length >= 3 && metin.length <= 160;
const maddeler = (l) => l.map((x) => `- ${x.karsilik}`).join("\n");

/** İş de isteyen (isli) ya da öneri soran mesajın yönergesine eklenecek yazı; bilinen bir konu değilse "". */
export function bilgiMetni(metin, isli = false, ogrenilen = []) {
  const l = bilgileri(metin, ogrenilen);
  return l.length ? `\n\nBU KONUDA BİLDİKLERİN (ekibin doğruladığı bilgi; ${isli ? "istediği işleri yap, sorduğu kısmı da buradan yanıtla" : "soruyorsa buradan, onun sorusuna göre yanıtla, iş ya da video başlatma"}, burada olmayanı uydurma)\n${maddeler(l)}` : "";
}

/**
 * Yalnız bilgi soran mesajın arkasına yazılan not. Küçük model bilgiyi yönergede görünce atlıyor, kendi cümlesiyle anlatınca bozuyordu
 * ("El modelleri en zayıf yer"); sorunun hemen arkasında durup cümleleri seçmesi istenince beş sorunun beşini de doğru yanıtladı.
 */
export const soruNotu = (l, secilen = false) => `\n\n[Bot notu: Mert soru soruyor, iş istemiyor. Yanıtı şu doğrulanmış bilgide:\n${maddeler(l)}\nSorduğunu yanıtlayan cümleleri seç, onları değiştirmeden ya da çok az değiştirerek düz yazıyla yaz (en çok 5 cümle, madde numarası yok). İlk cümle sorusunun yanıtı olsun. Burada olmayanı ekleme, "bilmiyorum" deme.${secilen ? " Bu bilgi sorduğu şeyi yanıtlamıyorsa başka hiçbir şey yazma, yalnız 0 yaz." : ""}]`;
