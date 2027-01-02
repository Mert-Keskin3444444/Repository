// "cocuk ucurtma ucuruyo" yazılsa da konu tanınır. Harf tamamlanır, sözcük değişmez.
import assert from "node:assert/strict";
import { queryObjects } from "node:v8";
import { test } from "node:test";
import { kapakImlasi, duzgunYaz, ekUyumu, harfFazlasi, karaDelik, konusmaDili, soruIsareti } from "../video/telegram/yazim.js";
import { yontemBilgisi } from "../video/telegram/yontem.js";
import { ozgunAd } from "../video/telegram/taninan.js";

test("Türkçe harfsiz yazılan konu harfleriyle yazılır ve tanınır", () => {
  for (const [yazilan, dogrusu] of [
    ["cocuk ucurtma ucuruyo", "çocuk uçurtma uçuruyor"], ["yasli adam karda kaybolan kopegini ariyor", "yaşlı adam karda kaybolan köpeğini arıyor"], ["sihirbaz sapkadan tavsan cikariyor", "sihirbaz şapkadan tavşan çıkarıyor"], ["Istanbulda kar yagiyor", "İstanbulda kar yağıyor"],
    ["padisah kilik degistirip carsiya iniyor", "padişah kılık değiştirip çarşıya iniyor"], ["annesi hasta olan kiz ilac ariyor", "annesi hasta olan kız ilaç arıyor"], ["ataturk samsuna cikiyor", "atatürk samsuna çıkıyor"], ["araba yarisi", "araba yarışı"], ["kurbaga prens oluyor", "kurbağa prens oluyor"], ["adam karisina surpriz yapiyor", "adam karısına sürpriz yapıyor"],
  ]) assert.equal(duzgunYaz(yazilan), dogrusu);
  assert.match(yontemBilgisi(duzgunYaz("cocuk ucurtma ucuruyo")), /baklava/);
  assert.equal(ozgunAd(duzgunYaz("orumcek adam kuleye tirmaniyor")), "Maskeli tırmanıcı kahraman kuleye tırmanıyor");
});

test("düzgün yazılmış ve yabancı dildeki konu olduğu gibi kalır", () => {
  for (const x of ["kedi bal yiyor", "radyo dinleyen dede", "robot", "The robot walks in the city", "A cat and a dog", "Köpeğin adı Karabas", "", "Mehmet Amca balina izliyor", "deneme 123"]) assert.equal(duzgunYaz(x), x, x);
  assert.equal(duzgunYaz(undefined), undefined);
  assert.equal(duzgunYaz(null), null);
});

test("konuşma dili yazı diline döner; radyo, stüdyo, Tokyo bozulmaz", () => {
  for (const [a, b] of [["bi adam yolda para buluyo", "bir adam yolda para buluyor"], ["Çocuklar kaçıyolar", "Çocuklar kaçıyorlar"], ["Kedi hiç bişey yemiyo", "Kedi hiç bir şey yemiyor"], ["Tokyo'da radyo stüdyosu", "Tokyo'da radyo stüdyosu"], ["Bi'şey yok", "Bi'şey yok"]]) assert.equal(konusmaDili(a), b);
});

test("zaten doğru yazılmış sözcük bozulmaz (949 denetimi)", () => {
  for (const x of ["soran adam", "soruyu sorar", "komut veriyor", "elini masaya koymak istiyor", "sizin eviniz", "birader geldi", "son harfi unutan yazar", "sizce o kim", "sinema sahnesi", "kaliteli dosya", "sistemin konusu", "isteyen kullan", "kilise kulesi", "saatli bomba", "korkan adam aniden kira istedi", "onunki sabit kilit", "senaristin kurgusu"])
    assert.equal(duzgunYaz(x), x, x);
  for (const [a, b] of [["ask acisi ceken kadin", "aşk acısı çeken kadın"], ["kamera acisi degisen film", "kamera açısı değişen film"], ["dedesinin sakladigi mektubu bulan kiz", "dedesinin sakladığı mektubu bulan kız"], ["kuyuya dusen kopegi kurtariyor", "kuyuya düşen köpeği kurtarıyor"], ["kitabi yakan adam", "kitabı yakan adam"], ["binanin yapisi", "binanın yapısı"], ["kedi neden mirlar", "kedi neden mırlar"], ["turkce konusan robot", "türkçe konuşan robot"], ["basarisiz sihirbaz", "başarısız sihirbaz"]])
    assert.equal(duzgunYaz(a), b, a);
});

test("ünlüden sonra gelen ek son ünlüye uyar; doğru yazılan ve haydi değişmez", () => {
  for (const [y, d] of [["Çünkü o yabancı, adamın oğluydi!", "Çünkü o yabancı, adamın oğluydu!"], ["Komşusu köylüymis.", "Komşusu köylüymüş."], ["Kapıdaki kediydı.", "Kapıdaki kediydi."], ["Hepsi oradaydilar.", "Hepsi oradaydılar."]]) assert.equal(ekUyumu(y), d);
  for (const x of ["Haydi kalk!", "Günaydın komşu", "Haydut kaçtı", "Aydın bir gece", "Kaydı ve düştü", "Leydi güldü", "Paydos zili", "O gün duyduğu ses", "Boynundaki kolyeydi", "Kaydırak"]) assert.equal(ekUyumu(x), x, x);
  // 220. deneme: eş her sabah ölmez, ekmek boş kalmaz.
  for (const [y, d] of [["Bu ekmek her sabah vefat eden eşine bir selamdır.", "Bu ekmek vefat eden eşine her sabah bir selamdır."], ["Her gün kaybettiği oğluna bir mektup yazıyordu.", "Kaybettiği oğluna her gün bir mektup yazıyordu."], ["Neden her sabah bir ekmek boş kalıyordu?", "Neden her sabah bir ekmek sahipsiz kalıyordu?"]]) assert.equal(ekUyumu(y), d);
  for (const y of ["Her gün ölen insanları sayıyordu.", "Her sabah eşine ekmek götürüyordu.", "Vefat eden eşine her sabah çiçek götürür.", "Sandalye boş kalıyordu.", "Ekmek sepeti boş duruyor."]) assert.equal(ekUyumu(y), y, y);
  for (const [y, d] of [["Kedi süpürgenin dönmesini bekleyerek bekler.", "Kedi süpürgenin dönmesini bekler."], ["Adam yokuşta koşarak koşar.", "Adam yokuşta koşar."], ["Kız gülerek güldü.", "Kız güldü."], ["Çocuk kapıda bekleyerek bekliyor.", "Çocuk kapıda bekliyor."]]) assert.equal(ekUyumu(y), d);
  for (const x of ["Yere bakarak bakır kabı tutar.", "Koşarak kaçar.", "Bekleyerek beklediği haberi alır.", "Gülerek gülü uzatır.", "Yazarak yazıyı bitirir.", "Sayarak sayfayı çevirir."]) assert.equal(ekUyumu(x), x, x);
  assert.equal(ekUyumu(undefined), undefined);
});

test("tek sözcüklük çok uzun yazı botun işlemci hakkını yemez", () => {
  const x = "a".repeat(20000); duzgunYaz("kedi agaca cikti"); // sözlük ilk çağrıda kurulur
  const t = performance.now(); assert.equal(duzgunYaz(x), x); assert.ok(performance.now() - t < 200);
});

test("düğme ceketin kendisi değildir, ceketten kopmuştur (222. deneme)", () => {
  for (const [a, b] of [["O düğme babasının denizde kaybolan ceketiydi.", "O düğme babasının denizde kaybolan ceketinden kopmuştu."], ["Bu düğme annesinin eski hırkasıydı!", "Bu düğme annesinin eski hırkasından kopmuştu!"], ["O sayfa dedesinin defteriydi.", "O sayfa dedesinin defterinden kopmuştu."], ["Bu taş annesinin yüzüğüydü.", "Bu taş annesinin yüzüğünden düşmüştü."]]) assert.equal(ekUyumu(a), b);
  for (const m of ["O düğme babasının ceketinindi.", "O düğme babasının ceketinin düğmesiydi.", "O ceket babasının ceketiydi.", "O düğmeyi bulduğu yer babasının ceketiydi.", "O düğmenin sahibi, babasının ceketiydi.", "Bu taş evin temeliydi."]) assert.equal(ekUyumu(m), m);
});

test("konunun sözcüğüne karışan fazla harf atılır, bilinen sözcüğe dokunulmaz (210. deneme)", () => {
  const p = { baslik: "Nasırlı ellerin dümene son dokunuşu", sahneler: [{ olay: "Kaptan dümeni iki eliyle çevirir.", seslendirme: "Kaptan dümeni çeviriyordu!" }, { olay: "Kaptan ellerini dürmenden çeker.", seslendirme: "Dürmen artık torununundu." }] };
  const q = harfFazlasi(p, "Kaptan geminin dümenini torununa bırakıyor");
  assert.equal(q.sahneler[1].olay, "Kaptan ellerini dümenden çeker."); assert.equal(q.sahneler[1].seslendirme, "Dümen artık torununundu."); assert.equal(q.sahneler[0], q.sahneler[0]); assert.equal(q.baslik, p.baslik);
  for (const [konu, olay] of [["Avcı kapanı kuruyor", "Avcı kaplanı görür."], ["Kız kalemini arıyor", "Kız kalemliği açar."], ["Çoban sürüsünü arıyor", "Çoban sürgüyü çeker."], ["Balıkçı ağını topluyor", "Rüzgârın sesi sislerin içinden gelir."]]) { const x = { sahneler: [{ olay, seslendirme: olay }] }; assert.equal(harfFazlasi(x, konu).sahneler[0].olay, olay, konu); }
});

test("buzdaki delik karanlıktır, uzaydaki kara deliktir", () => {
  const p = { baslik: "Kara delikten çıkan köpek", kapak: "KARA DELİK!", ilk_yorum: "O kara delikten çıkar mıydı?", sahneler: [{ olay: "Köpek buzdaki kara deliğe düşer.", seslendirme: "Kara delik büyüyordu!" }] };
  const q = karaDelik(p, "Göl buzunda kalan köpek");
  assert.equal(q.baslik, "Karanlık delikten çıkan köpek"); assert.equal(q.kapak, "KARANLIK DELİK!"); assert.equal(q.ilk_yorum, "O karanlık delikten çıkar mıydı?");
  assert.equal(q.sahneler[0].olay, "Köpek buzdaki karanlık deliğe düşer."); assert.equal(q.sahneler[0].seslendirme, "Karanlık delik büyüyordu!");
  assert.equal(karaDelik(p, "Uzayda kara deliğe yaklaşan gemi"), p);
  assert.equal(karaDelik({ ...p, sahneler: [{ olay: "Astronot kara deliği izler." }] }, "Son görev").baslik, p.baslik);
});

test("yarım yazılmış harf tamamlanır, doğru yazılmış söze dokunulmaz; her, at, is yabancı dil değildir", () => {
  for (const [a, b] of [["yagmurda aglayan kadın", "yağmurda ağlayan kadın"], ["kopeğimi cok özledim", "köpeğimi çok özledim"], ["karisini kaybeden adam her sabah cay demliyor", "karısını kaybeden adam her sabah çay demliyor"], ["yarali at kacti", "yaralı at kaçtı"], ["is yerinde uyuyan adam", "iş yerinde uyuyan adam"], ["gol buzunda kalan kopek", "göl buzunda kalan köpek"], ["gol atan cocuk", "gol atan çocuk"], ["kor adamin ruyasi", "kör adamın rüyası"],
    ["kor atesin basinda oturan coban", "kor ateşin başında oturan çoban"], ["terk edilmis koy", "terk edilmiş köy"], ["sakin bir koy", "sakin bir koy"], ["koy evinde yasayan nine", "köy evinde yaşayan nine"], ["yanan koy", "yanan köy"], ["gizli koy", "gizli koy"], ["denize bakan koy", "denize bakan koy"], ["koyu kahve icen adam", "koyu kahve içen adam"], ["hic yaslanmayan kral", "hiç yaşlanmayan kral"], ["duvara yaslanan adam", "duvara yaslanan adam"], ["Omer dedenin saati", "Ömer dedenin saati"], ["hergun ayni bankta oturan adam", "her gün aynı bankta oturan adam"]]) assert.equal(duzgunYaz(a), b, a);
  for (const x of ["Yaşlı balıkçı sakat martıyı iyileştirir", "Dişini çeken dişçi", "Ciğerini kediye veren kasap", "Kristal kadehi taşıyan garson", "Olumsuz yanıtı bekleyen genç kız", "Ayşe ile Cem'in düğünü", "Küçük Can denizde kaybolur", "Askıya alınan şapka", "Kırık metalin sesini duyan usta", "the last tree on earth", "a man and a dog", "an old man at the lighthouse", "Sıcak çorba", "Çabucak büyüyen fidan", "Kucağında bebeğiyle koşan anne"]) assert.equal(duzgunYaz(x), x, x);
});

test("doğru yazılmış konu bozulmaz: iki okunuşu olan söz Türkçe harfli konuda yazıldığı gibi kalır (977 denetimi)", () => {
  for (const k of ["yas tutan kadının ağıdı", "duş alan şoför", "mesela küçük bir kız", "haziran gecesi ışık", "garanti isteyen müşteri", "gecikmiş tren ve çocuk", "mandalina satan çocuk", "kul hakkı yiyen müdür", "kir içindeki küçük kız", "organik ürün satan çiftçi", "yavrucak annesine koşuyor", "hac yolundaki yaşlı çift", "köyde karantina günü"]) assert.equal(duzgunYaz(k), k);
  for (const [k, y] of [["haziran aksami", "haziran akşamı"], ["dus alan adam", "duş alan adam"], ["dus goren adam", "düş gören adam"], ["yas tutan adam", "yas tutan adam"], ["yasli adam", "yaşlı adam"], ["koye dondu", "köye döndü"], ["gol dondu", "göl dondu"], ["babasi olmus cocuk", "babası ölmüş çocuk"], ["kizin hayati degisir", "kızın hayatı değişir"], ["hac yolculugu", "hac yolculuğu"], ["ucuz otel", "ucuz otel"], ["polis uniformasi", "polis üniforması"], ["cabucak kosan cocuk", "çabucak koşan çocuk"], ["elini ari soktu", "elini arı soktu"]]) assert.equal(duzgunYaz(k), y);
});

test("konuşma dilindeki gelecek zaman eylemin ünlüsünü yutmaz (977 denetimi)", () => {
  for (const [k, y] of [["başlıcak dedi", "başlayacak dedi"], ["ağlıcak gibi", "ağlayacak gibi"], ["dinlicek kimse", "dinleyecek kimse"], ["oynıcak çocuk", "oynayacak çocuk"], ["okucak kız", "okuyacak kız"], ["yürücek yol", "yürüyecek yol"], ["görücek gün", "görecek gün"], ["gidicem köye", "gideceğim köye"], ["yapıcaz çocuklar", "yapacağız çocuklar"], ["öğretcem sana", "öğreteceğim sana"], ["aglicak gibi duran kiz", "ağlayacak gibi duran kız"]]) assert.equal(duzgunYaz(k), y);
  for (const k of ["sıcak çorba", "hocam çok güzel", "kucağında çocuk", "kızcağız üşüdü", "periyodu uzun yıldız"]) assert.equal(duzgunYaz(k), k);
});

test("iste- kökü bozulmaz, iki okunuşlu söz ek alınca da yazıldığı gibi kalır, -sın eki -şın olmaz (977 denetimi, ikinci tur)", () => {
  for (const [k, y] of [["sorun istemiyorum", "sorun istemiyorum"], ["bunu istemeyen cocuk", "bunu istemeyen çocuk"], ["isteyen adam", "isteyen adam"], ["iste o kadin", "işte o kadın"], ["kopyalıcam", "kopyalayacağım"], ["yakalıcak", "yakalayacak"], ["kalıcam burada çocuk", "kalacağım burada çocuk"]]) assert.equal(duzgunYaz(k), y);
  for (const k of ["yasalar çok değişti", "yasaya karşı gelen kadın", "maliye müfettişi şaşırdı", "buyurun küçük hanım", "ahiret düşüncesi", "köyün doğusunda", "sen uzmanısın", "sen dostusun gözüm", "editörüsün", "senaristisin güzel", "işi aksamada çözen şef"]) assert.equal(duzgunYaz(k), k);
  assert.equal(duzgunYaz("kirmizi çiçek"), "kırmızı çiçek");
});

test("çalan can çandır, cam ormanı çam ormanıdır, resital reşital olmaz", () => {
  for (const [k, y] of [["katedralin cani caliyor", "katedralin çanı çalıyor"], ["kilisenin can kulesi", "kilisenin çan kulesi"], ["cam ormaninda kaybolan cocuk", "çam ormanında kaybolan çocuk"], ["piyano resitali veren kiz", "piyano resitali veren kız"], ["cam kirigi eline batti", "cam kırığı eline battı"], ["Casus mikrofilmi kaleme saklar", "Casus mikrofilmi kaleme saklar"], ["cani calismak istemeyen cocuk", "canı çalışmak istemeyen çocuk"]]) assert.equal(duzgunYaz(k), y);
  assert.equal(duzgunYaz("Piyano resitaline geç kalan kız"), "Piyano resitaline geç kalan kız");
});

test("harfsiz konuda ölümsüz kral, sıra dışı, çiğ köfte, Çin Seddi, acıkan ayı, sis doğru okunur", () => {
  for (const [k, y] of [["olumsuz kral", "ölümsüz kral"], ["olumsuz dusunceler", "olumsuz düşünceler"], ["sira disi bir ogretmen", "sıra dışı bir öğretmen"], ["yasa disi yaris", "yasa dışı yarış"], ["disi kurt yavrusunu ariyor", "dişi kurt yavrusunu arıyor"], ["cig kofte yiyen adam", "çiğ köfte yiyen adam"], ["cig altinda kalan kopek", "çığ altında kalan köpek"],
    ["cin seddinde kosan cocuk", "Çin seddinde koşan çocuk"], ["cin lambadan cikti", "cin lambadan çıktı"], ["kirk haramiler", "kırk haramiler"], ["acikan ayi", "acıkan ayı"], ["sislerin icinden gelen gemi", "sislerin içinden gelen gemi"]]) assert.equal(duzgunYaz(k), y);
});

test("uzun ve tekrarlı söz yazım kuralını kilitlemez; harfsiz yasa, maliye, buyurun bozulmaz (977 denetimi, üçüncü tur)", () => {
  const bas = process.hrtime.bigint(); for (const x of ["İ", "a", "ılı", "ıc"]) duzgunYaz(x.repeat(6000)); assert.ok(Number(process.hrtime.bigint() - bas) / 1e6 < 400);
  for (const [k, y] of [["yasalar cok degisti", "yasalar çok değişti"], ["maliye mufettisi", "maliye müfettişi"], ["buyurun kucuk hanim", "buyurun küçük hanım"], ["yasayan olu", "yaşayan ölü"], ["baslicaklar", "başlayacaklar"], ["okuyucaz", "okuyacağız"], ["cocuk yavrucak", "çocuk yavrucak"]]) assert.equal(duzgunYaz(k), y);
});

test("harfsiz can, yanında kilise ya da çalan biri yoksa çan olmaz (984 denetimi)", () => {
  for (const [k, y] of [["canini kurtaran asker", "canını kurtaran asker"], ["canini veren baba", "canını veren baba"], ["kopegin canini kurtaran cocuk", "köpeğin canını kurtaran çocuk"], ["canini disine takan isci", "canını dişine takan işçi"], ["kilisenin canini calan adam", "kilisenin çanını çalan adam"], ["kilisenin canini onaran usta", "kilisenin çanını onaran usta"], ["cani caliyor", "çanı çalıyor"]]) assert.equal(duzgunYaz(k), y);
});

test("harfsiz yazılan köy, gol, halı saha, anı; 'on' sayı olunca konu yabancı sayılmaz (42. paket)", () => {
  for (const [x, y] of [["koyun son demircisi", "köyün son demircisi"], ["koy okuluna ilk kez bilgisayar gelir", "köy okuluna ilk kez bilgisayar gelir"], ["koy takiminin ilk golu", "köy takımının ilk golü"], ["hali sahada mac yapan babalar", "halı sahada maç yapan babalar"],
    ["ani kavanozlari", "anı kavanozları"], ["ani biriktiren adam", "anı biriktiren adam"], ["guzel bir ani", "güzel bir anı"], ["katedralde saklanan cocuk", "katedralde saklanan çocuk"], ["perseus", "perseus"], ["cesur ivan", "cesur ivan"], ["okcu hedefi on ikiden vurur", "okçu hedefi on ikiden vurur"], ["on kisilik aile", "on kişilik aile"]]) assert.equal(duzgunYaz(x), y, x);
  for (const x of ["koyun sesi", "koyun sürüsü", "ani fren yapan", "man on a horse", "girl on fire", "on top of a hill", "bardağı masaya koy"]) assert.equal(duzgunYaz(x), x, x);
  for (const [x, y] of [["golun ortasinda takim fotografi", "gölün ortasında takım fotoğrafı"], ["yamac golu", "yamaç gölü"], ["koyun cobani", "koyun çobanı"], ["koyun yunu kirkan kadin", "koyun yünü kırkan kadın"]]) assert.equal(duzgunYaz(x), y, x);
});

test("soru soran söz ünlemle bitmez; haber, ünleme ve 'bir neden' değişmez (50. paket)", () => {
  const S = (seslendirme) => soruIsareti({ sahneler: [{ seslendirme }] }).sahneler[0].seslendirme;
  for (const [x, y] of [["Marangoz, kırık bir sandalye için neden ıslak deri kullanıyordu!", "Marangoz, kırık bir sandalye için neden ıslak deri kullanıyordu?"], ["Rüzgâr fidanı kıracakken, o neden yün ipi seçti!", "Rüzgâr fidanı kıracakken, o neden yün ipi seçti?"], ["Köy uyudu. Adam neden koşuyordu! Kapı açıldı!", "Köy uyudu. Adam neden koşuyordu? Kapı açıldı!"], ["Kayanın dar boşluğundan bu kadar nasıl geçiyor!", "Kayanın dar boşluğundan nasıl geçiyor?"]]) assert.equal(S(x), y);
  for (const x of ["Nasıl da güzel parlıyor!", "Nasıl bir fırtınaydı bu!", "Nasıl bittiyse öyle başladı!", "Neden gittiğini söylemedi!", "Nasıl kaçacağını bilmiyordu!", "Bir neden arıyordu!", "Bu kadar nasıl yedi?", "Kimse bu eski deri parçasının neden kullanıldığını anlayamadı!", "Kapı açıldı!"]) assert.equal(S(x), x);
});

test("saklanan, gömülen eşya belirtme ekini alır; işi yapan kişi ve kendi kendine olan iş değişmez (51. paket)", () => {
  const S = (seslendirme) => soruIsareti({ sahneler: [{ seslendirme }] }).sahneler[0].seslendirme;
  for (const [x, y] of [["Peki bu ağır testi neden toprağın altına sakladı?", "Peki bu ağır testiyi neden toprağın altına sakladı?"], ["Bu eski mektup neden yıllarca sakladı?", "Bu eski mektubu neden yıllarca sakladı?"], ["Bu kutu nasıl buldu?", "Bu kutuyu nasıl buldu?"], ["Bu paslı anahtar neden denize attı?", "Bu paslı anahtarı neden denize attı?"], ["Şu yüzük neden gömdü?", "Şu yüzüğü neden gömdü?"]]) assert.equal(S(x), y);
  for (const x of ["Bu ağır testiyi neden sakladı?", "Bu anahtar neden kapıyı kırdı?", "Bu taş neden yol aldı?", "Bu adam neden sakladı?", "Bu fener neden söndü?", "Bu harita neden onu buldu?", "Bu kutu neden bu kadar değerliydi?", "Bu küçük kuş neden yuvasını attı?"]) assert.equal(S(x), x);
});

test("kapağın metinde geçmeyen, içinde tek harf eksik sözcüğü düzelir; çekim farkı ve yeni sözcük kalır (296. deneme)", () => {
  const M = "Astronot takvimi bekleyerek yolculuğu erteliyordu! Kutunun kapağı saklandı.";
  assert.equal(kapakImlasi("TAKİME BAK!", M), "TAKVİME BAK!"); assert.equal(kapakImlasi("Takime bak", M), "Takvime bak");
  for (const k of ["TAKVİMDE NE VAR?", "KAPAKTA NE VAR?", "SAKLADI MI?", "BEKLEYEN KİM?", "TAKIM NEREDE?", "ROKET KALKTI"]) assert.equal(kapakImlasi(k, M), k);
  // Bir harfi fazla olan kapak (297. deneme)
  const O = "Anne elindeki oyuncağa sarılıyordu. Oğlunun kaybettiği oyuncağı geri almak için oradaydı.";
  assert.equal(kapakImlasi("O TOYUNCAĞA BAK!", O), "O OYUNCAĞA BAK!");
  for (const k of ["OYUNCAKTA NE VAR?", "ANNEYE BAK!", "KAPIYA BAK!", "KARAKOLDA NE VAR?", "ALDATAN KİM?"]) assert.equal(kapakImlasi(k, O), k);
});


test("harfi yarım basılan konu tamamlanır: köpek kop-ek değildir, evine donuyor dönüyordur, su ise donar (59. paket)", () => {
  for (const [a, b] of [
    ["güzel bir kopek", "güzel bir köpek"],
    ["kopek yavrusunu sırtında tasıyor", "köpek yavrusunu sırtında taşıyor"],
    ["kadın koprude karsı kıyıya bakıyor", "kadın köprüde karşı kıyıya bakıyor"],
    ["adam evine donuyor kapı acık", "adam evine dönüyor kapı açık"],
    ["dagcı cıga yakalanıyor", "dağcı çığa yakalanıyor"],
    ["cocuk denizde sise buluyor", "çocuk denizde şişe buluyor"],
    ["ressam kor oluyor", "ressam kör oluyor"],
    ["yaslı kadın kapıda bekliyor", "yaşlı kadın kapıda bekliyor"],
    ["gol donuyor", "göl donuyor"],
    ["su donuyor", "su donuyor"],
  ]) assert.equal(duzgunYaz(a), b);
  for (const x of ["yaslı kadın mezarlıkta ağlıyor", "gemi sise giriyor", "çocuk çöpleri topluyor", "su çarkı dönüyor", "asker sırtını duvara yaslıyor", "fırında kor ateş yanıyor"]) assert.equal(duzgunYaz(x), x);
});

test("306. deneme: mi ile biten söz ünlemle değil soru işaretiyle biter", () => {
  const S = (x) => soruIsareti({ sahneler: [{ seslendirme: x }] }).sahneler[0].seslendirme;
  assert.equal(S("Peki, bu küçük kutu kardeşleri birbirine düşürecek kadar kıymetli mi!"), "Peki, bu küçük kutu kardeşleri birbirine düşürecek kadar kıymetli mi?");
  assert.equal(S("Gördüğü gerçek miydi!"), "Gördüğü gerçek miydi?");
  for (const x of ["Kim bilebilirdi ki!", "Kutudan bir mızıka çıktı!", "Olur mu hiç!"]) assert.equal(S(x), x);
});

test("307. deneme: neresi olduğu söylenmeyen son söz Burası ile başlar", () => {
  const S = (x) => soruIsareti({ sahneler: [{ seslendirme: x }] }).sahneler[0].seslendirme;
  assert.equal(S("Babasının işten dönmesini beklediği o duraktı."), "Burası babasının işten dönmesini beklediği duraktı.");
  assert.equal(S("Annesinin her akşam oturduğu o banktı!"), "Burası annesinin her akşam oturduğu banktı!");
  for (const x of ["Burası babasının beklediği o duraktı.", "Babasının beklediği kişi o adamdı.", "Aradığı yer o duraktı.", "Babasının onardığı o saatti."]) assert.equal(S(x), x);
});

test("314. deneme: 'Peki' ile açılan soru her zaman soru işareti alır; bilinmeyeni haber veren söz değişmez", () => {
  const S = (seslendirme) => soruIsareti({ sahneler: [{ seslendirme }] }).sahneler[0].seslendirme;
  for (const [x, y] of [["Peki, bu büyük kavga neden bir anda bitti!", "Peki, bu büyük kavga neden bir anda bitti?"], ["Peki neden bir daha dönmedi!", "Peki neden bir daha dönmedi?"], ["Peki, kapının ardında ne vardı!", "Peki, kapının ardında ne vardı?"], ["Peki, o kutu nerede!", "Peki, o kutu nerede?"], ["Peki, neden kimse gelmedi!", "Peki, neden kimse gelmedi?"], ["Peki, kim o masayı devirdi!", "Peki, kim o masayı devirdi?"], ["Peki, o elbise kimin!", "Peki, o elbise kimin?"]]) assert.equal(S(x), y);
  for (const x of ["Peki, nasıl kaçacağını bilmiyordu!", "Peki, dedi ve kapıyı açtı!", "Bir neden bir anda ortaya çıktı!", "Peki, bu kavga neden bitti?",
    // Denetim (#1100): soru sözü geçen her söz soru değildir.
    "Peki, ne güzel bir gün!", "Peki, ne olursa olsun pes etmeyecek!", "Peki, kim ne derse desin o gitti!", "Peki, nasıl da parlıyor!", "Peki, nereye baksa aynı kapıyı görüyor!", "Peki, kime sorsa susuyor!", "Peki, ne annesi ne babası geldi!"]) assert.equal(S(x), x);
});

test("319. deneme: eki ortada olan soru ünlemle bitmez; koşul, pekiştirme ve nota değişmez", () => {
  const S = (seslendirme) => soruIsareti({ sahneler: [{ seslendirme }] }).sahneler[0].seslendirme;
  for (const x of ["Herkes sadece ilgi beklediğini mi sanıyor", "Onu sen mi çağırdın", "Kedi mi geldi", "Yoksa onu mu bekliyordu", "Bu iz ayıdan mı kaldı", "Ateş mi yaktılar"]) assert.equal(S(`${x}!`), `${x}?`);
  for (const x of ["Kapı açıldı mı kaçıyordu!", "Bir baktı mı herkes susuyordu!", "Gökyüzü mavi mi maviydi!", "Soğuk mu soğuk bir gece!", "Mi notasını çaldı!", "Gelir mi hiç!", "Onu sen mi çağırdın?"]) assert.equal(S(x), x);
});

test("yutulan ses geri gelir: gecirio, naparsin, gitmicem, olcak, diyceksin, gemiciymis; yabancı söz ve özel ad bozulmaz (68. paket)", () => {
  for (const [k, y] of [["ele gecirio", "ele geçiriyor"], ["adam kosuo kopek bakio", "adam koşuyor köpek bakıyor"], ["kedi bi gun konusmaya baslasa naparsin", "kedi bir gün konuşmaya başlasa ne yaparsın"], ["napcaz", "ne yapacağız"], ["ne yapcan", "ne yapacaksın"], ["okula gitmicem", "okula gitmeyeceğim"], ["gelmiyecek", "gelmeyecek"], ["ne olcak", "ne olacak"], ["gelcek misin", "gelecek misin"],
    ["sana bisey dicem", "sana bir şey diyeceğim"], ["yiycek bulamayan kedi", "yiyecek bulamayan kedi"], ["bekliycem", "bekleyeceğim"], ["dedem eskiden gemiciymis", "dedem eskiden gemiciymiş"], ["spartalilar neden gucluydu", "spartalılar neden güçlüydü"], ["baharat neden pahaliydi", "baharat neden pahalıydı"], ["hicbisey", "hiçbir şey"], ["noldu", "ne oldu"], ["kizim nerde", "kızım nerede"],
    ["sole duygusal bisey", "şöyle duygusal bir şey"], ["bi gozu kor korsan", "bir gözü kör korsan"], ["volkan patliyo koy kaciyo", "volkan patlıyor köy kaçıyor"], ["arkadasını bulan kız", "arkadaşını bulan kız"]]) assert.equal(duzgunYaz(k), y);
  for (const k of ["mario", "radio", "sole mio", "napolyon", "masaya koy", "kor ateş", "yiyecek", "heyecan", "mercan", "ocak", "kucak", "Özcan", "içecek", "diyecek"]) assert.equal(duzgunYaz(k), k);
});

test("kale suru \"şurada\" olmaz, \"söle bana\" söyledir, \"patio\" ve \"bio\" yabancı sözdür, kırılan kalçadır (68. paketin incelemesi)", () => {
  for (const [k, y] of [["surda bir adam oturuyor", "şurada bir adam oturuyor"], ["şurda bir kapı var", "şurada bir kapı var"], ["söle bana", "söyle bana"], ["sole bana ne olcak", "söyle bana ne olacak"], ["söle bir film olsun", "şöyle bir film olsun"], ["şöle bir adam olsun", "şöyle bir adam olsun"],
    ["kalcam kırıldı", "kalçam kırıldı"], ["kalcam cok agriyor", "kalçam çok ağrıyor"], ["nenemin kalcası kırıldı", "nenemin kalçası kırıldı"], ["burda kalcam", "burada kalacağım"], ["evde kalcam çıkmıcam", "evde kalacağım çıkmayacağım"]]) assert.equal(duzgunYaz(k), y);
  for (const k of ["Surda bir nöbetçi uyuyakalır", "Surda bir gedik açan asker", "Kalenin surda bir bayrağı", "patio kapısı", "bio enerji", "kardio yapan dede", "o sole mio"]) assert.equal(duzgunYaz(k), k);
});

test("yanlış ya da bitişik yazılan yaygın sözcükler düzelir, doğrusu ve benzeri olduğu gibi kalır (73. paket)", () => {
  for (const [x, y] of [["çocuk annesine süpriz yapıyo", "çocuk annesine sürpriz yapıyor"], ["ormanda terkedilmiş ev", "ormanda terk edilmiş ev"], ["Yanlız adam", "Yalnız adam"], ["yalnış adres", "yanlış adres"], ["herkez gitmiş", "herkes gitmiş"], ["çamaşır makinası", "çamaşır makinesi"],
    ["eşşeğini kaybeden hoca", "eşeğini kaybeden hoca"], ["traş olan adam", "tıraş olan adam"], ["kıralın tacı", "kralın tacı"], ["farketmeden geçen yıllar", "fark etmeden geçen yıllar"], ["supriz dogum gunu", "sürpriz doğum günü"], ["ejderya yumurtası", "ejderha yumurtası"], ["YANLIZ ADAM", "Yalnız ADAM"], ["YALNIŞ ADRES", "YANLIŞ ADRES"], ["suprizi bozan cocuk", "sürprizi bozan çocuk"], ["Fotorafı yırtan", "Fotoğrafı yırtan"]]) assert.equal(duzgunYaz(x), y, x);
  for (const x of ["farkında olmadan", "farkı nedir", "kapıyı kıralım", "yalnızlık", "terk", "travma", "makinist", "trenden inen adam", "kirpik", "ejderhanın yumurtası", "fotoğrafçı", "kral"]) assert.equal(duzgunYaz(x), x, x);
});

test("bitişik yazılan soru eki ayrılır, \"nie\" niyedir; sonu \"mı\" ile biten ad olduğu gibi kalır (73. paket)", () => {
  for (const [x, y] of [["uzayda ses varmı", "uzayda ses var mı"], ["kediler uyurmu", "kediler uyur mu"], ["yıldızlara gidebilirmiyiz", "yıldızlara gidebilir miyiz"], ["köpekler rüya görürmü", "köpekler rüya görür mü"], ["hayalet gercekmi", "hayalet gerçek mi"],
    ["uzaylılar varmıdır", "uzaylılar var mıdır"], ["yağmur yağıyormu", "yağmur yağıyor mu"], ["cennet varmı yokmu", "cennet var mı yok mu"], ["kuş suya gidermi", "kuş suya gider mi"], ["kediler nie miyavlar", "kediler niye miyavlar"]]) assert.equal(duzgunYaz(x), y, x);
  for (const x of ["alarmı çalan saat", "formu dolduran adam", "platformu boyayan işçi", "mermi taşıyan kadın", "yirmi yıl sonra", "epidermi nedir", "termi silen işçi", "resmi törende ağlayan asker", "çarmıh", "armut ağacı", "ne olurmuş"]) assert.equal(duzgunYaz(x), x, x);
});

test("yalnız kapakta duran ve başa fazla harf almış sözcük düzelir, doğru söz bozulmaz (348, 297 ve 113. denemeler)", () => {
  const p = { baslik: "Tamirci oyuncağı açınca", kapak: "O TOYUNCAK HER ŞEYİ ANLATTI", aciklama: "Eğer ipi çekemeseydi ne olurdu?", sahneler: [{ olay: "Tamirci eski oyuncak kamyonu açar.", seslendirme: "Oyuncak çok eskiydi!" }, { olay: "Çocuk ipi çekmeye çalışır, oyuncağı alır.", seslendirme: "Çocuk ipi çekti." }] };
  const q = harfFazlasi(p, "Tamirci çocuğun oyuncağını onarıyor");
  assert.equal(q.kapak, "O OYUNCAK HER ŞEYİ ANLATTI"); assert.equal(q.aciklama, p.aciklama);
  assert.equal(harfFazlasi({ ...p, kapak: "O TOYUNCAĞA BAK!" }, "Tamirci çocuğun oyuncağını onarıyor").kapak, "O OYUNCAĞA BAK!");
  for (const kapak of ["ÇOCUK ÇEKEBİLECEK Mİ?", "KAMYON KONUŞABİLİR Mİ?"]) assert.equal(harfFazlasi({ ...p, kapak }, "Tamirci çocuğun oyuncağını onarıyor").kapak, kapak);
});

test("Türkçe harfsiz yazılan konu: ek, kökü ele verir; iki okunuşlu söz yanındakinden ayrılır (76. paket)", () => {
  for (const [ham, duz] of [
    ["kadin hali dokuyor", "kadın hali dokuyor"], ["ucan hali", "uçan halı"], ["eski camiler", "eski camiler"], ["sinir krizi geciren adam", "sinir krizi geçiren adam"], ["sinirdaki asker", "sınırdaki asker"], ["kadinin sinirleri bozuldu", "kadının sinirleri bozuldu"],
    ["yavru penguen annesine sokuluyor", "yavru penguen annesine sokuluyor"], ["kaldirim taslari sokuluyor", "kaldırım taşları sökülüyor"], ["eski bina sokuluyor", "eski bina sökülüyor"], ["ormanda donup kalan adam", "ormanda donup kalan adam"], ["arkasini donup kacti", "arkasını dönüp kaçtı"],
    ["yilan isirdi", "yılan ısırdı"], ["otomatik kapi", "otomatik kapı"], ["uzaydan gelen robot sinyali", "uzaydan gelen robot sinyali"], ["sesten irkilen kedi", "sesten irkilen kedi"], ["cicek nasil buyur", "çiçek nasıl büyür"], ["kaslar nasil gelisir", "kaslar nasıl gelişir"], ["kaslari catik adam", "kaşları çatık adam"],
    ["uzayda ses var mi", "uzayda ses var mı"], ["gorur musunuz", "görür müsünüz"], ["bir mum yaniyor", "bir mum yanıyor"], ["misina ile balik tutan dede", "misina ile balık tutan dede"], ["pijamayla ise giden adam", "pijamayla işe giden adam"], ["halter yarisini kazanan kadin", "halter yarışını kazanan kadın"], ["gece yarisi calan telefon", "gece yarısı çalan telefon"],
    ["koyun sirri", "köyün sırrı"], ["koyun otlatan cocuk", "koyun otlatan çocuk"], ["sel koyu basiyor", "sel köyü basıyor"], ["koyu kahve", "koyu kahve"], ["duvara asilan tablo", "duvara asılan tablo"], ["kopekbaligi ile dalgic", "köpekbalığı ile dalgıç"], ["adamin canlarini kurtaran kedi", "adamın canlarını kurtaran kedi"],
  ]) assert.equal(duzgunYaz(ham), duz, ham);
  for (const x of ["Afganistan'da bir okul", "biyoloji dersi", "nostalji radyosu", "karasinek", "soylu bir at", "golem", "istenmeyen misafir", "deniz kuruyup gidiyor", "karides"]) assert.equal(duzgunYaz(x), x);
});

test("hâlâ çocuk olan kahraman 'çocukken' değil 'küçükken' yapmıştır (356. deneme, 77. paket)", () => {
  const S = (seslendirme) => soruIsareti({ sahneler: [{ seslendirme }] }).sahneler[0].seslendirme;
  assert.equal(S("Köpeğin kulağındaki o leke, çocuğun çocukken çizdiğiydi."), "Köpeğin kulağındaki o leke, çocuğun küçükken çizdiğiydi.");
  for (const x of ["Adam çocukken bu ağaca tırmanırdı.", "Dede, oyuncağı çocukken yapmıştı.", "Çocuk koştu. Babası çocukken burada düşmüştü."]) assert.equal(S(x), x);
});

test("yazım sözlüğü bir kez kurulur, otuz bin sözcüğe ayrı tablo açmaz (21:00 denemesinde yazar belleğe sığmamıştı)", () => {
  duzgunYaz("cocuk ucurtma ucuruyo");
  const once = queryObjects(Map, { format: "count" });
  assert.equal(duzgunYaz("yagmurda islanan kedi"), "yağmurda ıslanan kedi");
  assert.ok(once < 3000, `açık tablo: ${once}`);
});
