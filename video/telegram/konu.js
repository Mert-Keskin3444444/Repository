// Konu tohumları. Eski listeler "rüyaların satıldığı dükkân", "gölgesini kaybetmiş adam", "zamanı durduran anahtar" gibi kameranın çekemeyeceği
// sözlerle doluydu: ilham diye verilince model de onlar gibi yazıyordu, yapay zekâya ulaşılamayınca rastgele birleşimleri doğrudan konu
// oluyordu ("Kör bir haritacı, sular altında kalmış bir sarayda rüyaların satıldığı bir dükkâna giriyor."). Buradaki her kişi, yer ve olay
// gerçektir. Üçü eskiden körlemesine yan yana geliyordu: "Genç bir postacı, eski bir saat kulesinin tepesinde ürküp kaçan beyaz bir atı
// sakinleştirmeye çalışıyor" (31 Aralık). Olay artık yalnız geçebileceği yerde geçer, ağır iş çocuğa düşmez, işin sebebi cümlede yazar.
// Kişi: [ad, gücü (2 yetişkin, 1 çocuk), bulunmayacağı yerler].
import { birKez, K, tembel } from "./tembel.js";
const KARADA = "col gecit vadi volkan degirmen maden yayla bag kuru", DAGDA = "iskele sahil tersane liman";
const KAHRAMANLAR = [
  ["Yaşlı bir saat ustası", 2], ["Genç bir dağ rehberi", 2, DAGDA], ["Emekli bir deniz feneri bekçisi", 2, KARADA], ["Genç bir tren makinisti", 2, "kutup yayla"], ["Köyün genç veterineri", 2, "maden"],
  ["Küçük bir çoban kızı", 1, `${DAGDA} gar maden`], ["Yaşlı bir fırıncı", 2, "kutup maden"], ["Genç bir postacı", 2], ["Tek başına yaşayan bir balıkçı kadın", 2, KARADA], ["Sirkten emekli bir cambaz", 2],
  ["Yaşlı bir marangoz", 2], ["Genç bir itfaiyeci kadın", 2], ["On iki yaşında bir arıcı çırağı", 1, "maden tersane"], ["Yaşlı bir değirmenci", 2, DAGDA], ["Köy okulunun genç öğretmeni", 2, DAGDA],
  ["Yorgun bir teleferik bakıcısı", 2, DAGDA], ["Eski bir kuklacı", 2, "maden kutup"], ["Genç bir sünger dalgıcı", 2, KARADA], ["Gezici bir dondurmacı", 2, "maden kutup yayla gecit"], ["Yaşlı bir bahçıvan kadın", 2, "maden kutup tersane"],
  ["Gecikmiş genç bir kurye", 2, "maden kutup"], ["Emekli bir tren makasçısı", 2], ["Cam üfleyen bir usta", 2, "kutup"], ["Kasabanın tek terzisi", 2, "maden kutup"],
];
const MEKANLAR = {
  iskele: "buz tutmuş bir iskelede", kopru: "sel sularının dövdüğü taş bir köprüde", col: "kum fırtınasına tutulan bir çöl yolunda", gecit: "karla kaplı bir dağ geçidinde",
  sahil: "dalgaların vurduğu kayalık bir sahilde", gar: "sisli, küçük bir tren garında", vadi: "Kapadokya'nın dar bir vadisinde", volkan: "yanardağın eteğindeki bir köyde",
  degirmen: "rüzgâr değirmenleriyle dolu bir ovada", pazar: "yağmur altındaki bir gece pazarında", lunapark: "terk edilmiş bir lunaparkta", kuru: "kurumuş bir gölün çatlak tabanında",
  kule: "eski bir saat kulesinin tepesinde", orman: "çamura batmış bir orman yolunda", meydan: "gün doğarken bomboş bir meydanda", sera: "camları kırık, eski bir serada",
  gol: "yoğun sisin bastığı bir göl kıyısında", yayla: "kar altında kalmış bir yaylada", tersane: "paslı gemilerle dolu bir tersanede", maden: "dar bir maden tünelinde",
  asma: "sallanan bir asma köprünün ortasında", kutup: "kutup ışıklarının altındaki donmuş bir gölde", mahalle: "çatıları birbirine değen eski bir mahallede", dere: "taşkın bir derenin kıyısında",
  liman: "fırtınalı küçük bir limanda", kale: "surları yıkık eski bir kalede", han: "taş avlulu eski bir handa", bag: "yokuştaki bir üzüm bağında", ahir: "damı akan eski bir ahırda",
};
// Olay: [ne olduğu, geçebileceği yerler, en az güç (0 dizboyu robotun da işi, 1 giysi ya da insan eli ister, 2 yetişkin işi)].
const OLAYLAR = [
  ["mahsur kalan yavru köpeği atkısıyla sırtına bağlayıp güvenli yere taşıyor", "kopru gecit sahil yayla maden dere asma kale"],
  ["kıyıya bağlı kayığın halatı kopmak üzereyken ipe bütün ağırlığıyla asılıyor", "iskele sahil gol dere liman", 2],
  ["yolu kapatan devrilmiş ağacı uzun bir kalası kaldıraç yapıp kenara itiyor", "orman gecit dere degirmen volkan bag", 2],
  ["kalasların altında sıkışan bir işçiyi kalasları tek tek kaldırıp kurtarmaya çalışıyor", "tersane maden volkan mahalle iskele liman", 2],
  ["cam kavanoz dolu el arabasını devirmeden karşıya geçirmeye çalışıyor", "kopru asma", 2],
  ["cam kavanoz dolu el arabasını devirmeden yokuştan indirmeye çalışıyor", "mahalle volkan vadi bag", 2],
  ["sönmek üzere olan son feneri kendi gövdesiyle rüzgârdan koruyor", "gecit iskele sahil gol yayla asma kutup col kule liman"],
  ["devrilen at arabasını bir kalası kaldıraç yapıp doğrultmaya çalışıyor", "col gecit orman kopru degirmen volkan yayla vadi han", 2],
  ["kaçan kırmızı balonun ipine yetişmek için koşuyor", "lunapark meydan degirmen mahalle pazar gar liman"],
  ["paslanıp sıkışan demir kapıyı uzun bir demir çubukla açmaya çalışıyor", "lunapark sera maden tersane kale han", 1],
  ["kaybolan küçük çocuğu elindeki fenerle arıyor", "gecit orman gol yayla maden pazar gar lunapark tersane", 2],
  ["kanadı kırık bir kartalı paltosuna sarıp taşıyor", "gecit yayla sahil vadi volkan degirmen kale", 1],
  ["çürük tahtaların arasına sıkışan ayağını kurtarmaya çalışıyor", "iskele asma tersane lunapark kule ahir", 1],
  ["kocaman bir bronz çanı ip ve makarayla yukarı çekiyor", "kule kale tersane volkan", 2],
  ["yokuştan yuvarlanan dolu fıçıyı kalın bir kalasla durdurmaya çalışıyor", "mahalle bag volkan kale", 2],
  ["ürküp kaçan beyaz bir atı sakinleştirmeye çalışıyor", "meydan pazar sahil degirmen col yayla vadi orman dere han ahir"],
  ["yüksekte mahsur kalan yavru kediye ulaşmak için boş sandıkları üst üste diziyor", "pazar mahalle tersane gar volkan lunapark han ahir liman"],
  ["at arabasının kırılan tekerleğini tahta parçaları ve iple onarıyor", "col gecit orman degirmen vadi kopru han", 2],
  ["balık ağına dolanmış bir martıyı incitmeden kurtarmaya çalışıyor", "iskele sahil gol tersane liman"],
  ["eski bir piyanoyu yuvarlak kütüklerin üstünde iterek taşıyor", "meydan mahalle gar volkan degirmen han kutup", 2],
  ["iki yavru kediyi şapkasında taşıyıp annelerine ulaştırmaya çalışıyor", "pazar mahalle gar tersane kopru sahil lunapark orman liman ahir", 1],
  ["ağaca takılan bir uçurtmayı indirmek için dala tırmanıyor", "degirmen dere volkan orman gol bag", 1],
  ["fırtınada savrulan ağır ahşap kapıyı omuzlayıp kapatmaya çalışıyor", "kale han ahir", 2],
  ["yanan feneri söndürmeden karşıya geçirmeye çalışıyor", "kopru asma kutup kuru"],
  ["yere saçılan yumurtaları ezilmeden toplamaya çalışıyor", "pazar meydan mahalle gar volkan asma ahir"],
  ["kuyuya düşen keçi yavrusunu ipe bağladığı sepetle yukarı çekiyor", "yayla volkan degirmen col vadi kale han bag", 1],
  ["kırılan buzun ortasında kalan köpeğe yere yatırdığı merdivenin üstünde sürünerek ulaşıyor", "kutup iskele", 2],
  ["suya düşen tahta oyuncak gemiyi uzun bir dalla kıyıya çekmeye çalışıyor", "gol dere iskele sahil liman"],
  ["çamura saplanan eşeğin önüne tahta parçaları döşeyip onu çıkarmaya çalışıyor", "orman dere bag", 1],
  ["su alan sandalın deliğini bez ve tahta takozla tıkıyor", "gol iskele sahil tersane liman", 2],
  ["yuvasından düşen baykuş yavrusunu merdivenle yuvasına geri koyuyor", "orman sera ahir kale kule", 1],
  ["taşlarla tıkanan su kanalını elleriyle açıp suyu yeniden akıtıyor", "kuru volkan vadi bag", 1],
  ["matarasındaki son suyu kuruyan küçük bir fidana döküyor", "kuru col volkan vadi"],
  ["rüzgârda uçup giden şapkasının peşinden koşuyor", "gar meydan iskele degirmen kopru sahil liman kale", 1],
  ["kara saplanan kızağı arkasından iterek yeniden yola çıkarıyor", "gecit yayla kutup", 1],
  ["damdan akan suyu kovalara toplarken yavru kuzuları kuru samana taşıyor", "ahir", 1],
];
const rastgele = (dizi) => dizi[Math.floor(Math.random() * dizi.length)];
export const TOHUMLAR = [[KAHRAMANLAR, MEKANLAR, OLAYLAR]];
const tohumKur = (kisiler, yerler, olaylar, kim, guc) => {
  const [olay, nerede, ister = 0] = rastgele(olaylar.filter((x) => (x[2] || 0) <= guc)), yer = rastgele(nerede.split(" "));
  return `${kim || rastgele(kisiler.filter(([, g, degil = ""]) => g >= ister && !degil.split(" ").includes(yer)))[0]}, ${yerler[yer]} ${olay}.`;
};
/** Dört binden çok anlamlı birleşim: yapay zekâya ulaşılamasa da konu bitmez. kim verilirse kahraman odur (dizboyu robot Pıt: ağır iş ve insan giysisi yok). */
export const tohumKonu = (kim = "") => tohumKur(KAHRAMANLAR, MEKANLAR, OLAYLAR, kim, kim ? 0 : 2);

// Çizilen dünyaların (piksel, hamur, çizgi film, sulu boya) tohumları: orada kardan adam yürür, ejderha uyur, ada bulutların üstündedir. Kahramanların
// hepsinin eli vardır, her işi yapabilir; olaylar yine tek bakışta görülen, sebebi belli işlerdir ve yalnız geçebileceği yerde geçer: "Tek gözü bantlı
// korsan, dişlilerle dolu dev bir saatin içinde yavru ayının pati izlerini kar kapatmadan takip ediyor" çizgi filmde de mantıksızdır.
const SICAKTA = "lav ada";
const CIZGI_KAHRAMANLAR = [
  ["Havuç burunlu bir kardan adam", 2, `${SICAKTA} ay`], ["Tek tekerlekli, paslı bir robot", 2, "batik"], ["Tahtadan oyulmuş küçük bir kukla", 2, SICAKTA], ["Kurmalı, teneke bir asker", 2],
  ["Samanı dökülen bir korkuluk", 2, SICAKTA], ["Zencefilli kurabiyeden bir adam", 2, "batik golsut"], ["Minik bir astronot", 2], ["Şapkası kendinden büyük bir bahçe cücesi", 2],
  ["Kocaman bıyıklı bir aşçı", 2], ["Kırmızı yağmurluklu küçük bir kız", 2], ["Zırhı bol gelen sakar bir şövalye", 2], ["Yamalı bir oyuncak ayı", 2],
  ["Karanlıktan korkan küçük bir dev", 2, "raf cay kitap"], ["Boyu süpürgesinden kısa bir cadı çırağı", 2], ["Tek gözü bantlı, yufka yürekli bir korsan", 2], ["Dev gözlüklü bir mucit kız", 2],
  ["Pelerini kendinden uzun bir çocuk kahraman", 2], ["Yünden örülmüş bir dede", 2, SICAKTA], ["Üç gözlü, utangaç bir uzaylı", 2], ["Yosun sakallı bir orman bekçisi", 2],
  ["Bakır başlıklı eski bir dalgıç", 2], ["Kolları yaylı bir posta robotu", 2, "batik"], ["Fırtınadan korkan bir fener bekçisi", 2], ["Balkabağı başlı bir çiftçi", 2],
  ["Kâğıttan katlanmış bir samuray", 2, `${SICAKTA} batik golsut magara`], ["Kolu kadar uzun kaşıklı bir çorbacı nine", 2], ["Sırtında evini taşıyan bir gezgin dede", 2], ["Bıyığı burulmuş, tombul bir kral", 2],
  ["Düğme gözlü bez bir bebek", 2, SICAKTA], ["Büyüteçli, uzun boylu bir dedektif", 2], ["Çizgili pijamalı uykucu bir çocuk", 2], ["Miğferi kendinden büyük bir itfaiyeci çocuk", 2],
  ["Cebi yıldız dolu bir bahçıvan kız", 2], ["Taştan yontulmuş iyi kalpli bir dev", 2, "raf cay kitap balonev bulut"], ["Tek kanatlı küçük bir peri", 2, "batik"], ["Yeşil şapkalı ihtiyar bir orman cücesi", 2],
];
const CIZGI_MEKANLAR = {
  seker: "şekerden evlerle dolu bir kasabada", bulut: "bulutların üstünde yüzen bir adada", mantar: "dev mantarların ormanında", saat: "dişlilerle dolu dev bir saatin içinde",
  kure: "kar küresinin içindeki bir köyde", selale: "donmuş bir şelalenin başında", ay: "Ay'daki küçük bir serada", kitap: "dev bir kitaplığın raflarında",
  magara: "ışıklı denizanalarıyla dolu bir mağarada", raf: "oyuncakçı dükkânının en üst rafında", kule: "yüz basamaklı, eğri bir kulede", balina: "dev bir balinanın sırtındaki köyde",
  lav: "lavdan nehirlerin aktığı bir vadide", cay: "çay fincanlarının sıralandığı dev bir masada", cati: "gece ışıl ışıl yanan bir çatıda", batik: "batık bir korsan gemisinde",
  balonev: "balonlarla uçan bir evin balkonunda", aycicek: "gökdelen boyunda ayçiçeklerinin arasında", kristal: "mor kristallerle kaplı bir madende", kum: "kumdan bir kalenin surlarında",
  fasulye: "göğe uzanan bir fasulye sırığında", tren: "paslı bir lunapark treninde", buz: "buzdan bir sarayın salonunda", yildiz: "yıldızların asılı durduğu bir limanda",
  tepe: "karla kaplı yuvarlak bir tepede", sato: "eğri bacalı bir şatonun avlusunda", golsut: "süt beyazı bir gölün ortasında", ada: "dumanı tüten küçük bir yanardağ adasında",
};
const CIZGI_OLAYLAR = [
  ["uyuyan ejderhanın kuyruğunun altından altın anahtarı çekmeye çalışıyor", "kristal lav sato buz kule"], ["yuvarlanan dev kar topundan kaçarken yavru penguenleri topluyor", "kure selale tepe"],
  ["kaçan üç katlı doğum günü pastasının peşinden koşuyor", "seker cay sato aycicek"], ["devrilen fincan kulesini sırtıyla ayakta tutmaya çalışıyor", "cay raf seker sato"],
  ["bir çorba kaşığını kürek yapıp karşı kıyıya geçmeye çalışıyor", "golsut magara yildiz"], ["minik bir fareyi dev bir kediden saklayıp yuvasına taşıyor", "raf kitap cay cati saat sato"],
  ["yavru ejderhayı sepetle yukarıdaki yuvasına çekiyor", "kule sato kristal fasulye lav cati"], ["sönen ay fenerini yeniden yakmak için kocaman bir kolu çeviriyor", "yildiz bulut cati kule"],
  ["patlamak üzere olan dev balonun deliğini bedeniyle kapatıyor", "balonev bulut seker yildiz"], ["durmadan hızlanan yel değirmenini durdurmak için ipe asılıyor", "aycicek bulut seker balina tepe"],
  ["yutulan şapkasını dev bir balığın ağzından geri çekiyor", "magara batik golsut yildiz ada"], ["hiç durmadan büyüyen bir sarmaşığı kapıdan dışarı itiyor", "ay sato kule kitap"],
  ["zıplayan bir hazine sandığını yakalayıp üstüne oturmaya çalışıyor", "batik kum kristal bulut ada"], ["eriyen bir köprüden buz bloklarını sırtlayıp geçiyor", "selale kure tepe"],
  ["yere düşen küçük bir yıldızı el arabasıyla tepeye çıkarıyor", "mantar aycicek bulut tepe ada"], ["dev bir satranç taşını iterek kapanan kapının arasına sıkıştırıyor", "sato kule buz kum saat"],
  ["arıların kaçırdığı bal kavanozunu uçurtmayla kovalıyor", "aycicek mantar seker bulut"], ["ip merdiveni kopmadan son basamağa tırmanmaya çalışıyor", "fasulye balonev kule bulut yildiz"],
  ["üstüne kapanan iki dev kayayı kollarıyla aralamaya çalışıyor", "kristal lav magara ada"], ["fırtınada savrulan küçük bir evi halatla kalın bir gövdeye bağlıyor", "mantar aycicek fasulye"],
  ["karnı acıkan dev bitkiye elindeki son kurabiyeyi uzatıyor", "ay mantar sato aycicek"], ["yanardağın ağzını tıkayan kayayı yerinden oynatmaya çalışıyor", "ada lav"],
  ["kaybolan yavru ayının pati izlerini kar kapatmadan takip ediyor", "kure selale tepe"], ["zinciri kopan asma köprüyü iki eliyle bir arada tutuyor", "lav selale kristal bulut"],
  ["duran dev çarkı içinde koşarak yeniden döndürüyor", "saat"], ["raydan çıkan minik treni omzuyla itip yeniden raya oturtuyor", "tren raf kristal kure seker"],
  ["yuvasından düşen dev yumurtayı yuvarlayarak yuvasına geri götürüyor", "mantar aycicek fasulye bulut tepe ada balina"], ["uçup gitmek üzere olan evi ipinden tutup yere indirmeye çalışıyor", "seker mantar kure tepe balina cati"],
  ["sızdıran dev bir musluğu bütün gücüyle çevirip kapatıyor", "kule sato cay cati balina saat"], ["şişip büyüyen kurabiye hamurunu kapıdan içeri geri itiyor", "seker sato kule"],
  ["kaçan zıplayan topu kovalayıp son basamakta yakalıyor", "kule sato saat"], ["uyuyan devin burnuna konan kelebeği uyandırmadan kovalıyor", "aycicek mantar sato tepe bulut ada"],
  ["kopan dev kolyenin yuvarlanan incilerini tek tek topluyor", "buz sato raf cay batik kristal"], ["rüzgârda savrulan dev şemsiyeye tutunup karşıya uçuyor", "kum lav selale cati kule balonev yildiz tepe"],
  ["üst üste devrilen dev kitapları sırtıyla durdurmaya çalışıyor", "kitap raf sato kule"], ["küçük bir sandalı ağır ağır batarken kovayla boşaltıyor", "golsut magara yildiz ada balina"],
  ["sıkışan kocaman kapıyı kaydırmak için altına tereyağı sürüyor", "sato kule buz seker kum saat"], ["titreyen yavru kuşu cebine koyup yüksekteki yuvasına çıkarıyor", "fasulye kule cati aycicek mantar kum kitap"],
];
TOHUMLAR.push([CIZGI_KAHRAMANLAR, CIZGI_MEKANLAR, CIZGI_OLAYLAR]);
/** Çizilen dünyanın tohumu: altı bin birleşim daha. */
export const cizgiTohumu = () => tohumKur(CIZGI_KAHRAMANLAR, CIZGI_MEKANLAR, CIZGI_OLAYLAR, "", 2);

// Kaydırmayı durduran şey uydurma dünya değil, ilk bakışta yanlış görünen ama gerçekten işe yarayan iştir. Hepsi bilinen, gerçek yöntemlerdir.
// Model bunları kendisi bulmaya bırakılınca olmayacak iş uyduruyordu ("kapıyı açmak için altın heykeli kilide fırlatır").
export const HAMLELER = [
  "orman yangınının önüne kendi ateşini yakar; büyük yangın yakacak bir şey bulamayınca durur",
  "alevler çevresini sarınca nehre koşmaz, yangının yakıp geçtiği siyah toprağa sığınır",
  "çatlayan buzda koşmaz, yüzüstü uzanıp sürünür; ağırlığı yayılınca buz onu taşır",
  "ince buzdaki köpeğe, buzun üstüne boylu boyunca yatırdığı merdivenin üstünde sürünerek ulaşır",
  "buzun ortasında sıkışan tekneyi kurtarmak için önündeki buzu testereyle kesip denize kanal açar",
  "buzlu yokuşta kaymamak için çizmesinin üstüne yün çorap geçirir",
  "kaygan buzda yürüyemeyen atının nallarına çuval parçaları bağlar",
  "tipide yürümeyi bırakıp karın içine oyuk kazar; kar onu rüzgârdan korur",
  "dağda donmamak için ateşin közünü toprağa gömüp üstünde uyur",
  "kum fırtınasında kaçmaz, devesini yere yatırıp arkasına sığınır",
  "çölde suyu kendisi aramaz, yükünü indirdiği develeri salıp peşlerinden gider",
  "kuyunun suyuna yetişmeyen ipi, başındaki uzun sarığı çözüp ekleyerek uzatır",
  "bataklıkta debelenmez, sırtüstü uzanıp bastonunu altına koyar ve yavaşça sıyrılır",
  "derin bir yarıktan çıkmak için sırtını bir duvara, ayaklarını karşı duvara dayayıp yükselir",
  "batan kayığı hafifletmek için bütün gün tuttuğu balığı denize döker",
  "su alan sandalda kürek çekmeyi bırakıp suyu kendi çizmesiyle boşaltır",
  "teknedeki deliği içeriden değil, yelken bezini dıştan gererek kapatır",
  "kırılan dümenin yerine kamara kapısını bağlayıp tekneyi onunla çevirir",
  "yırtılan yelkenin yerine yatağındaki battaniyeyi gerer",
  "rüzgârsız kalan tekneyi, demiri ileri atıp ipinden çeke çeke yürütür",
  "fırtınada tekneyi limana değil açık denize sürer, çünkü asıl tehlike kıyıdaki kayalardır",
  "sönen fenerin yerine kıyıda kendi sandalını yakıp gemilere yol gösterir",
  "kıyıya ip ulaştırmak için ucunu boş bir fıçıya bağlayıp dalgaya bırakır",
  "taşkın nehri geçerken atının sırtında kalmaz, suya inip kuyruğuna tutunur",
  "su basan evden çıkmak için kapıyı söküp sal yapar",
  "selin bastığı evde çatıyı içeriden baltayla delip çıkar",
  "taşan dereyi durdurmak için kum bitince kendi un çuvallarını üst üste yığar",
  "patlayan su kanalını kapatmaz, hendek kazıp suyu kuruyan tarlaya çevirir",
  "kurak tarladaki fidanı yaşatmak için dibine toprak testi gömüp içini suyla doldurur",
  "don vuracak bağı kurtarmak için gece asmaların arasında küçük ateşler yakar",
  "donacak elma çiçeklerinin üstüne su püskürtür; ince buz kabuğu çiçeği ayazdan korur",
  "kayan vagonu durdurmak için tekerleklerin önüne, rayın üstüne kum döker",
  "çamura saplanan arabayı çıkarmak için tekerleğin altına evinin kilimini serer",
  "uçurumun öbür yakasına ilk ipi bir uçurtmayla geçirir",
  "yıkılan köprünün yerine kıyıdaki en uzun ağacı devirip karşıya düşürür",
  "uçurumda asılı kalan arkadaşını çekemeyince ipi ağaca dolayıp ağırlığı ağaca taşıtır",
  "dümdüz direğe, beline ve direğe doladığı kemerle adım adım tırmanır",
  "koca kayayı kırmak için çatlağına kuru tahta çakıp ıslatır; şişen tahta kayayı ikiye ayırır",
  "tonlarca taşı altına yuvarlak kütükler koyup tek başına yürütür",
  "ağır kayığı karadan geçirmek için altına yağlanmış kalaslar döşer",
  "kuleye çıkaramadığı ağır çanın altına her gün kum yığıp onu yavaş yavaş yükseltir",
  "dev çarkın içine girip yürür, onu kendi ağırlığıyla döndürür",
  "ağacın altında sıkışan adamı kurtarmak için ağacı kaldırmaz, altındaki toprağı kazar",
  "karanlık tünelde çıkışı, mumunun alevinin eğildiği yöne yürüyerek bulur",
  "yanan ahırdan çıkmayan atın gözlerini ceketiyle bağlar, at ancak o zaman yürür",
  "çukura düşen yavrunun yanına toprak döker; yavru yükselen toprağa basa basa çıkar",
  "karda mahsur kalan koyunlara ulaşmaz, karı tekmeleyip onlara merdiven yapar",
  "kaçan sürünün peşinden koşmaz, tuz torbasını açıp onları kendine getirir",
  "arıları kovalamaz, tüten bir bezle sakinleştirip kovanı kucağında taşır",
  "tele takılan tilkinin başını ceketiyle örter; karanlıkta sakinleşen tilkiyi öyle kurtarır",
  "yuvadan düşen baykuş yavrusunu saklamaz, sepetle ağaca asıp annesini bekler",
  "kıyıya vuran balinayı itmez, çevresine hendek kazıp denizin gelmesini bekler",
  "kıyıda kalan yunusun üstüne ıslak çarşaf örter, güneşe karşı kendi bedeniyle gölge yapar",
  "ağaçtan inemeyen kediyi tutmaya çalışmaz, dala uzun bir halı asar",
  "ekmekler yetişsin diye sönen fırını kendi sandalyesiyle yakar",
  "uçuruma sarkan arabadaki adamı hemen indirmez, önce arka koltuğa taş yığıp arabayı dengeler",
];
// Denemenin şartıyla (takim.js DENEME_KONUSU) rastgele yöntem yan yana gelince konu saçmalıyordu: "eski kentin taş zemininde buz tutan deliğe merdiven serip
// köpeğe doğru sürünür" (31 Aralık). Şartın işi o yerde, o kişilerle gerçekten yapılabilen TEK iştir. kisi: yapay zekâ susarsa konu bunlardan kurulur.
const SARTLI_ISLER = [
  {
    sart: K.duz`iki insan ve bir hayvan`,
    kisi: ["Genç hamal, küçük kardeşi ve", "Yaşlı seyyah, torunu ve", "Kadın tüccar, küçük oğlu ve", "Genç çırak, yaşlı ustası ve", "Yaşlı çoban, genç kızı ve"],
    yer: "eski kentin taş sokağında ",
    is: [
      ["eşeğiyle", "yolu kapatan devrilmiş ağacı eşeğe bağladığı halatla yana çeker"],
      ["eşeğiyle", "merdivende inat eden eşeği önüne saman tutarak yukarı yürütür"],
      ["eşeğiyle", "eşek kaymasın diye ıslak taş basamaklara kendi kilimini serer"],
      ["eşeğiyle", "rüzgârda uçan pazar tentesini halatla taş sütuna bağlar"],
      ["köpeğiyle", "yokuştan çarşıya kayan yük arabasını tekerleğine iri bir taş koyarak durdurur"],
      ["köpeğiyle", "ayağı incinen köpeği sırtında taşıyarak dik yokuşu çıkar"],
      ["köpeğiyle", "yıllardır açılmayan ağır kent kapısını omzuyla iterek açar"],
      ["köpeğiyle", "karanlık kemerli geçidi sopaya sardığı yanan bezle aydınlatır"],
      ["köpeğiyle", "çeşmenin oluğunu tıkayan taşı söküp suyu yeniden akıtır"],
      ["atıyla", "at kaymasın diye nallarına çuval bezi bağlar"],
      ["atıyla", "tekerleği kırılan arabayı yuvarlak kütüklerin üstünde iter"],
      ["keçisiyle", "derin çukurun üstüne kalas uzatıp keçiyi karşıya geçirir"],
    ],
  },
  {
    sart: K.duz`tek bir yetişkin`,
    kisi: ["Kadın balıkçı", "Köyün marangozu", "Genç bir baba", "Yorgun bir öğretmen", "Kadın bahçıvan", "Genç kunduracı"],
    yer: "",
    is: [
      "yırtılan uçurtmayı kendi gömleğinden kestiği kumaşla yamar", "kırılan kâseyi reçineyle yapıştırıp yeniden bütün hâle getirir", "rüzgârda eğilen fidanı kalın bir sopaya yün iplikle bağlar",
      "kırılan sandalye bacağını ıslak deri şeritle sarar; deri kurudukça sıkılaşır", "eski kayığın çatlağına kalın ip sıkıştırıp suyu keser", "kopan salıncağı sağlam bir denizci düğümüyle dala bağlar",
      "son unuyla yoğurduğu hamuru kızgın tandırın duvarına yapıştırır", "yuvası düşen kuş için söğüt dallarından sepet örer", "menteşesi kopan kapıyı kalın deri kayışla yerine bağlar",
      "tabanı kopan çocuk ayakkabısını iri iğneyle diker", "delinen davula yeni deriyi iki eliyle gererek bağlar", "yırtılan balık ağını tahta mekikle düğüm düğüm örer",
    ],
  },
  {
    sart: K.duz`çocuk ya da yaşlı`,
    kisi: ["10 yaşındaki çırak", "12 yaşındaki çoban kız", "70 yaşındaki değirmenci", "68 yaşındaki çömlekçi kadın", "75 yaşındaki taş ustası"],
    yer: "",
    son: "; sonunda iki komşusu gelir, işi birlikte bitirirler", // "son anda yardımına koşar" yazılınca komşular işi bırakıp kahramanı kurtarıyor, iş yarım kalıyordu (116 ve 118. denemeler)
    is: [
      "ağır taş bloğu altına koyduğu yuvarlak kütüklerin üstünde iter", "kuyunun suyuna yetişmeyen ipi başından çözdüğü uzun sarıkla uzatır", "sönen ocağı deri körüğe bütün ağırlığıyla basarak canlandırır",
      "suyu kesilen değirmenin dev çarkının içine girer ve yürüyerek onu döndürür", "kar altında kalan köy yolunu tahta kürekle açar", "ağır kayığı yağlı kalasların üstünde halatla karaya çeker",
      "kerpiç çamurunu büyük bir çukurda çıplak ayağıyla çiğner", "dev su küpünü kenarı üstünde döndürerek kapıya götürür", "pekmez için üzümü büyük taş teknede ayağıyla ezer",
      "fırtınadan önce sürüyü değneğiyle taş ağıla sokar", "sisli kıyıda büyük bir ateş yakıp dönen kayığa yol gösterir", "kervan geçsin diye dereye yassı taşları tek tek dizer",
    ],
  },
];
/** Şartın kendi işleri (karışık sırada, eskimemişler önce) ve yapay zekâ susarsa kurulacak konu; şart tanınmıyorsa null. */
export const sartliIsler = (sart, yeni = () => true) => {
  const s = sart && SARTLI_ISLER.find((x) => x.sart.test(sart));
  if (!s) return null;
  const l = karistir(s.is).map((x) => ({ is: [x].flat().at(-1), hayvan: Array.isArray(x) ? x[0] : "" })), sirali = [...l.filter((x) => yeni(x.is)), ...l.filter((x) => !yeni(x.is))];
  return { isler: sirali.map((x) => (x.hayvan ? `[kişi], [yakını] ve ${x.hayvan} ${s.yer}${x.is}` : x.is)), tohum: () => { const x = rastgele(l); return `${rastgele(s.kisi)}${x.hayvan ? ` ${x.hayvan}` : ""} ${s.yer}${x.is}${s.son || ""}`; } };
};
// Doğa belgeselinin ilhamı: gerçekten görülen davranışlar.
export const DOGA_ANLARI = [
  "ateş karıncaları selde birbirine tutunup canlı bir sal olur", "okçu balığı daldaki böceği ağzından püskürttüğü suyla düşürür",
  "ahtapot, hindistan cevizinin iki yarısını taşıyıp içine saklanır", "beyaz yanaklı kaz yavrusu daha uçamadan kayalıktan aşağı atlar",
  "dağ keçisi tuz yalamak için dimdik baraj duvarına tırmanır", "tilki karın altındaki fareyi duyup tepeüstü kara dalar",
  "kambur balinalar balıkların çevresine kabarcıktan ağ örer", "imparator penguen yumurtasını ayaklarının üstünde taşır",
  "filler yavruyu ortalarına alıp aslana karşı halka olur", "kunduz, suyun yardığı barajı gece boyunca dal taşıyıp kapatır",
  "erkek balon balığı eş bulmak için kuma günlerce kusursuz bir daire kazar", "yılan balığı ıslak çimenin üstünden sürünüp başka suya geçer",
  "somon şelaleyi atlayarak aşarken ayı tam tepede bekler", "yavru deniz kaplumbağası yengeçlerin arasından denize koşar",
  "çardak kuşu eşini etkilemek için yuvasının önüne mavi eşyalar dizer", "deniz samuru uyurken sürüklenmemek için yosuna sarınır",
  "dokumacı kuş yuvasını tek gagasıyla düğüm atarak örer", "çöl böceği sırtında topladığı sis damlasını içer",
  "sıçrayan örümcek kendi ipine güvenip boşluğa atlar", "kutup ayısı ince buzda bacaklarını açıp karnının üstünde sürünür",
];

// Olayın iskeleti. Serbest bırakılınca AI her konuyu "…den önce …meli" kalıbına sokuyordu; her adaya ayrı iskelet verilir.
export const KALIPLAR = [
  "kovalamaca: biri kaçar, biri peşindedir, son anda roller değişir", "kurtarma: tehlikedeki birine ulaşmanın yolu her adımda kapanır",
  "ters yön: herkes dışarı kaçarken o içeri girer", "ters köşe: tehdit sanılan şey aslında yardıma gelmiştir",
  "yarış: iki rakip aynı hedefe koşar, biri beklenmedik bir seçim yapar", "akla aykırı çözüm: herkes yanlış yaptığını sanır, doğrusu odur",
  "inşa: parçalar tek tek birleşir, ortaya kimsenin beklemediği bir şey çıkar", "kaçış: kapalı bir yerden zekâyla çıkılır",
  "imkânsız dostluk: birbirinden korkan iki canlı aynı sorunu birlikte çözer", "kendi malını harcama: işi kurtarmak için en sevdiği eşyayı yakar, keser ya da denize atar",
  "bedel: karşıya geçmek için elindeki en değerli eşyayı bırakması gerekir", "zincirleme kaza: ufak bir hata büyüyerek çığ olur",
  "ilk deneme: hiç yapmadığı bir şeyi herkesin gözü önünde dener", "geri dönen iyilik: kurtardığı canlı sonunda onu kurtarır",
  "saklanan gerçek: peşinden koşulan şeyin örtüsü düşer, altından bambaşka bir şey çıkar", "doğaya karşı: dev bir güç yaklaşır, küçük bir fikir onu yener",
  "taşıma: kırılgan bir şeyi zorlu bir yoldan düşürmeden geçirir", "nöbet: tek başına korunan şeye beklenmedik bir misafir gelir",
  "büyük plan: ince bir düzen son adımda bozulur, doğaçlama başlar", "son geçit: ilerledikçe arkasındaki yol yıkılır, geri dönüş kalmaz",
  "yanlış alet: elindeki sıradan eşya bambaşka bir işe yarar", "sessiz kahramanlık: kimsenin görmediği iyilik sonunda ortaya çıkar",
  "yanlış kişi: bir karışıklık onu başkasının macerasına sokar", "son parça: yıllardır aranan şey en yakın yerden çıkar",
];
/** Tarzına uyan tohum: doğa belgeselinin konusu gerçek bir hayvan davranışıdır, fenerin kahramanı hep Pıt'tır. */
export const tarzTohumu = (tarz) => (tarz === "doga" ? `${rastgele(DOGA_ANLARI)}.`.replace(/^\p{L}/u, (x) => x.toLocaleUpperCase("tr")) : tohumKonu(tarz === "fener" ? "Küçük robot Pıt" : ""));
/** agirlik: iki katı ağır olan, öne iki kat sık gelir. */
export const karistir = (dizi, agirlik = () => 1) => [...dizi].map((x) => [-Math.log(1 - Math.random()) / agirlik(x), x]).sort((a, b) => a[0] - b[0]).map(([, x]) => x);

// "Yaşlı bir sokak köpeği, küçük bir kuşu kanatları altına alarak taşıyor" editörün dört sorusundan da geçmişti (25 Aralık): köpeğin kanadı yoktur.
export const GERCEKLIK =
  "Her canlı kendi gerçek bedeniyle iş görür (köpeğin kanadı, kuşun eli yoktur), her eşya ve hayvan gerçek boyunda ve ağırlığındadır (dev kumaş, dev yılan olmaz), sebep ile sonuç gerçek hayattaki gibi tutar. " +
  "Soyut şey (zaman, sessizlik, gölge, rüya, umut) alınmaz, tutulmaz, toplanmaz. Masal, robot ve efsane konusunda tek bir olağanüstü şey olur, gerisi gerçektir. ";
// "45 yaşındaki çatı tamircisi Kenan, sel suyunu aşan evde boğulmak üzereyken içeriden baltayla ahşap kirişi kırıp havalandırma yapan delik açar"
// (31 Aralık 09:00): verilen yöntem "selin bastığı evde çatıyı içeriden baltayla delip çıkar" idi. İstek tek cümleye amaç, engel, süre ve dönüm noktasını
// birden sığdırmayı istiyordu; canlıdaki son dört konunun üçü böyle anlaşılmaz oldu. Konu tek iştir, gerisini senaryo kurar.
export const YALIN_KONU =
  '6-16 kelimelik TEK yalın Türkçe cümle: kim, nerede, gözle görülen hangi TEK işi yapıyor ("[kim], [nerede] [neyi] [neyle] [yapar]"). On yaşındaki çocuk bir duyuşta gözünde canlandırır; iş günlük fiille söylenir, sonucu gerçek hayattaki gibidir. ' +
  '"-arak", "-ıp", "-ken" ile ikinci iş, açıklama ya da dönüm noktası eklenmez: engeli ve sürprizi senaryo kurar';
const BAGLI_IS = K.gu`(?<!\p{L})(?!(?:kitap|sahip|garip|rakip|erken|yelken|diken|neden|aniden|yeniden|merak|gerek|köken|cevap|hesap|dolap|kasap|çorap|şarap|kebap|galip|ekip|tulip|kulüp|grup)(?!\p{L}))\p{L}{2,}(?:[ıiuü]p|[ae]r[ae]k|ken|m[ae]d[ae]n|[ıiuü]nc[ae])(?!\p{L})|(?<!\p{L})(?:için|üzere|rağmen|yerine)(?!\p{L})`;
/** Yapay zekânın yazdığı konu tek bakışta anlaşılmıyorsa true. Mert'in yazdığı konuya bakılmaz. */
export const karisikKonu = (metin) => {
  const x = String(metin || "").toLocaleLowerCase("tr"), kelime = x.split(/\s+/).filter(Boolean).length, is = (x.match(BAGLI_IS) || []).length;
  return kelime > 22 || is > 2 || (is > 1 && kelime > 16);
};
/** Her adayın çekirdeği olan gerçek yöntem; sonuncu aday serbesttir. doga: istenen tarzlar arasında doğa belgeseli var. */
export const hamleCekirdegi = (adet, doga) =>
  `Kaydırmayı durduran şey, ilk bakışta yanlış görünen ama gerçekten işe yarayan iştir. İlk ${adet - 1} adayın çekirdeği sırayla şu gerçek yöntemdir; yöntemin cümlesini olduğu gibi koru, başına onu yapmaya mecbur kalan kahramanı ekle, gerekiyorsa yeri sen bul (el ya da alet isteyen işi insan veya robot yapar):\n` +
  karistir(HAMLELER).slice(0, adet - 1).map((x, i) => `${i + 1}. ${x}`).join("\n") +
  `\n${adet}. adayda bunlar kadar şaşırtıcı ve gerçek bir yöntemi kendin bul.\n` +
  (doga ? `Doğa belgeseli seçersen çekirdeği hayvanın gerçek davranışıdır (örnek: ${karistir(DOGA_ANLARI).slice(0, 2).join("; ")}).\n` : "");

// "35 yaşındaki taş ustası Kemal, torunu ve keçisiyle" (31 Aralık 15:00 videosu): otuz beş yaşında dede olmaz, sekiz yaşındaki torunun yanında genç bir adam çizildi.
// Yaş kahramanın kendi yaşıysa (sayının ardındaki kişi torun, çocuk değilse) yakınlığın tuttuğu yaşa çekilir. Yalnız botun yazdığı konuya uygulanır, Mert'in cümlesi değişmez.
const YASLI_KAHRAMAN = K.iu`^((?:(?!torun|oğlu|kızı|dede|nine)[^\d,])*?)(\d{1,2})( yaşındaki (?:(?!torun|oğlu|kızı|çocu)[^,])*?)(,| ve | ile )(.*)$`, GENC_KAHRAMAN = K.iu`^genç( (?:(?!torun|oğlu|kızı)[^,])*?)(,| ve | ile )(.*)$`;
// "20 yaşındaki çırak, ustasının torununu kurtarır", "balıkçı, kızı kurtarır": başkasının torunu ve belirli bir kız kahramanın yakını değildir.
const TORUNLU = K.iu`(?<!\p{L})(?<!\p{L}[ıiuü]n\s)torun(?:u(?=\s+(?:ve|ile)\s)|(?<=^torun)u(?=\s)|uyla|ları(?=\s+(?:ve|ile)\s)|larıyla)`, EVLATLI = K.iu`(?<!\p{L})(?<!\p{L}[ıiuü]n\s)(?:oğlu(?=\s+(?:ve|ile)\s)|oğluyla|kızı(?=\s+(?:ve|ile)\s)|kızıyla)`;
export const yakininYasi = (fikir) => {
  const x = String(fikir || ""), y = x.match(YASLI_KAHRAMAN), g = x.match(GENC_KAHRAMAN);
  if (y) { const yas = Number(y[2]), enAz = TORUNLU.test(y[5]) ? 50 : EVLATLI.test(y[5]) ? 22 : 0; return yas < enAz ? `${y[1]}${enAz === 50 ? 65 : 35}${y[3]}${y[4]}${y[5]}` : x; }
  return g && TORUNLU.test(g[3]) ? `${/^G/.test(x) ? "Yaşlı" : "yaşlı"}${g[1]}${g[2]}${g[3]}` : x;
};

// "XVIII. yüzyıl Sait'te 10 yaşındaki çırak" (31 Aralık 21:00 videosu): Sait diye bir yer bulunamadı, Roma rakamı da sese okunmaz. Botun yazdığı konuda yalnız herkesin bildiği yer kalır.
const BILINEN_YER = new Set(("Türkiye Anadolu Trakya Karadeniz Akdeniz Ege Marmara Kapadokya Pamukkale Efes Boğaz Haliç Galata Üsküdar Beyoğlu Eminönü Toros Ağrı Erciyes Uludağ Nemrut Göbeklitepe Safranbolu Sümela Bodrum Alanya Fethiye Marmaris Ayvalık Bozcaada Gökçeada Çatalhöyük Truva " +
  "Adana Adıyaman Afyon Amasya Ankara Antalya Ardahan Artvin Aydın Balıkesir Bartın Batman Bayburt Bilecik Bingöl Bitlis Bolu Burdur Bursa Çanakkale Çankırı Çorum Denizli Diyarbakır Düzce Edirne Elazığ Erzincan Erzurum Eskişehir Gaziantep Giresun Gümüşhane Hakkari Hatay Iğdır Isparta İstanbul İzmir Kahramanmaraş Karabük Karaman Kars Kastamonu Kayseri Kırıkkale Kırklareli Kırşehir Kilis Kocaeli Konya Kütahya Malatya Manisa Mardin Mersin Muğla Muş Nevşehir Niğde Ordu Osmaniye Rize Sakarya Samsun Siirt Sinop Sivas Şanlıurfa Urfa Maraş Antep Şırnak Tekirdağ Tokat Trabzon Tunceli Uşak Van Yalova Yozgat Zonguldak " +
  "Afrika Amerika Avrupa Asya Avustralya Antarktika Arktik Akdeniz Pasifik Atlantik Alaska Kanada Grönland İzlanda Norveç İsveç Finlandiya Danimarka İskoçya İngiltere İrlanda Galler Hollanda Belçika Fransa İspanya Portekiz İtalya Almanya Avusturya İsviçre Polonya Çekya Macaristan Romanya Bulgaristan Yunanistan Sırbistan Bosna Hırvatistan Arnavutluk Ukrayna Rusya Sibirya Gürcistan Ermenistan Azerbaycan İran Irak Suriye Lübnan Ürdün Filistin İsrail Mısır Arabistan Yemen Umman Katar Dubai Hindistan Pakistan Afganistan Nepal Tibet Bhutan Moğolistan Çin Japonya Kore Vietnam Tayland Endonezya Malezya Filipinler Bali Madagaskar Kenya Tanzanya Etiyopya Somali Sudan Libya Tunus Cezayir Fas Nijerya Gana Senegal Mali Namibya Botsvana Zambiya Sahra Meksika Küba Jamaika Brezilya Arjantin Şili Peru Bolivya Kolombiya Venezuela Patagonya Amazon Hawaii Kaliforniya Teksas Florida Arizona " +
  "Paris Londra Roma Venedik Floransa Napoli Pompei Milano Madrid Barselona Lizbon Berlin Münih Viyana Prag Budapeşte Amsterdam Brüksel Kopenhag Stockholm Oslo Helsinki Moskova Petersburg Kiev Atina Selanik Sofya Bükreş Belgrad Saraybosna Mostar Tiflis Bakü Tahran İsfahan Bağdat Basra Şam Halep Beyrut Kudüs Kahire İskenderiye Gize Mekke Medine Semerkant Buhara Delhi Mumbai Katmandu Pekin Şanghay Tokyo Kyoto Osaka Seul Bangkok Singapur Sidney Melbourne York Chicago Boston Hollywood Alpler Himalaya Everest And Niagara Nil Tuna Volga Fırat Dicle Mississippi Loch Machu Mezopotamya Babil Sümer Atlantis Mars Ay Satürn Jüpiter Venüs Dünya").split(" "));
const YERDE = K.gu`(?<![\p{L}'’])(\p{Lu}\p{Ll}+)['’](?:da|de|ta|te|dan|den|tan|ten)(?!\p{L})(?:ki(?!\p{L}))?\s*`, ROMA = { I: 1, V: 5, X: 10 };
const romaSayisi = (x) => [...x].reduce((t, h, i) => t + (ROMA[h] < (ROMA[x[i + 1]] || 0) ? -ROMA[h] : ROMA[h]), 0);
export const bilinenYerli = (fikir) => {
  const x = String(fikir || "").replace(/(?<!\p{L})([IVX]{1,5})\.\s*(?=(?:yüzyıl|asır))/gu, (_, r) => `${romaSayisi(r)}. `);
  const y = x.replace(YERDE, (tam, ad) => (BILINEN_YER.has(ad) ? tam : "")).replace(/((?:yüzyıl|asır))\s+(?=(?:\d+|\p{Ll}+)\s+yaşındaki|(?:genç|yaşlı|küçük|bir)\s)/u, "$1da ").replace(/asırda/u, "asırda").replace(/\s{2,}/g, " ").replace(/^[\s,]+/, "");
  return y === String(fikir || "") ? y : y.replace(/^\p{Ll}/u, (h) => h.toLocaleUpperCase("tr"));
};
// "10 yaşındaki kuyu kazıcısı, kuyunun dibindeki merdiveni ipiyle sular." (1 Ocak 21:00 videosu): merdiven sulanmaz, iple su verilmez, kuyu çocuğun işi değildir.
// Editör "yarar" sorusuna evet demişti, filmin her sözü bu cümlenin üstüne kuruldu. Fiil, nesnesine uymuyorsa konu atılır. Yalnız botun yazdığı konuya bakılır.
const EK_NESNE = "(?:l[ae]r)?(?:y|s?[ıiuü]n|[ıiuü]m)?[ıiuü]", ARADA_GEC = "(?:\\s+(?!(?:ve|ama|sonra|için|diye|\\p{L}*(?:[ıiuü]p?|[ae]r[ae]k|ken))(?!\\p{L}))[\\p{L}\\d]+){0,3}?\\s+", CUMLE_BITER = "(?=\\s*(?:[.,;!?]|$|ve(?!\\p{L})))";
const ELDE_YAPILAN = "merdiven|köprü|kapı|pencere|masa|sandalye|sandı[ğk]|kutu|saat|lamba|fener|kita[bp]|mektu[bp]|çeki[cç]|anahtar|kili[dt]|kılı[cç]|bıça[ğk]|balta|testere|makas|iğne|tekerle[ğk]|araba|vagon|kayı[ğk]|tekne|gemi|uça[ğk]|bisiklet|kova|şapka|ayakkabı|çizme|çanta|gömle[ğk]|ceke[tl]|palto|battaniye|halı|perde|yelken|küre[ğk]|dümen|pusula|harita|davul|piyano|keman|çan|ayna|şemsiye|çadır|direk|direğ|telefon|kamera|motor|çark|makara|zincir";
const CANLIYA = `(?:sula(?:yan|yıp|yarak|maya|mak|dı|rken)|suluyor|sular${CUMLE_BITER}|gübrel(?:er|iyor|eyen|eyip|emeye)|buda(?:r|yan|yıp|maya)${CUMLE_BITER}|buduyor|emzir(?:ir|iyor|en|ip|meye)|besl(?:er|iyor|eyen|eyip|eyerek|emeye)|doyur(?:ur|uyor|an|up|maya)|aşıl(?:ar${CUMLE_BITER}|ıyor|ayan|ayıp|amaya)|iyileştir(?:ir|iyor|en|ip|meye)|eğit(?:ir|iyor|en|ip|meye)|avl(?:ar|ıyor|ayan|ayıp|amaya)|uyut(?:ur|uyor|an|up|maya)|haşl(?:ar|ıyor|ayan|ayıp|amaya)|kızart(?:ır|ıyor|an|ıp|maya)|yoğur(?:ur|uyor|an|up|maya))`;
const SACMA = birKez(() => [
  new RegExp(`(?<!\\p{L})(?:${ELDE_YAPILAN}|ip|halat)${EK_NESNE}${ARADA_GEC}${CANLIYA}(?!\\p{L})`, "u"),
  // İple, baltayla, anahtarla sulanmaz; "Çocuk, ıslak ipiyle susuz kalmış köpeği serinletiyor!" aynı filmin son sözüydü.
  new RegExp(`(?<!\\p{L})(?:ip|halat|çekic|çekiç|balta|testere|makas|anahtar|kılıc|kılıç|bıça[ğk]|fener|saat|kita[bp]|zincir)(?:(?:y|s?[ıiuü]y)?l[ae])(?!\\p{L})(?:\\s+(?!(?:ve|ama|sonra|için|diye|\\p{L}*(?:[ıiuü]p|[ae]r[ae]k|ken|l[ae]|[dt][ıiuü]ğ[ıiuü]))(?!\\p{L}))[\\p{L}\\d]+){0,3}?\\s+(?:sula(?:yan|yıp|yarak|maya|mak|dı|rken)|suluyor|sular${CUMLE_BITER}|(?:serinle|ısla)t(?:ır|ir|ıyor|iyor|an|en|ıp|ip|tı|ti|maya|meye)(?!\\p{L}))`, "u"),
  // Su, buz, kum yanmaz; cam, buz, su dikilmez.
  new RegExp(`(?<!\\p{L})(?:buz|suy|kum|çamur)(?:lar)?u${ARADA_GEC}(?:yakar|yakıyor|yakan|yakıp|yakmaya|tutuşturur|tutuşturan|tutuşturuyor)(?!\\p{L})`, "u"),
  new RegExp(`(?<!\\p{L})(?:buz|suy|cam|ayna|vazo|bardağ|tekerleğ)${EK_NESNE}${ARADA_GEC}(?:dikiyor|diker|diken|dikip|dikmeye)(?!\\p{L})`, "u"),
  // Canlı onarılmaz, iyileştirilir.
  new RegExp(`(?<!\\p{L})(?:köpe[ğk]|kedi|kuş|at|eşe[ğk]|balı[ğk]|keçi|koyun|kuzu|tilki|kartal|martı|baykuş|kaplumbağa)(?:lar|ler)?(?:y|s?[ıiuü]n)?[ıiuü]${ARADA_GEC}(?:onar(?:ır|ıyor|an|ıp|maya)|tamir)(?!\\p{L})`, "u"),
]);
// Çizilen dünyada bulut onarılır, rüzgâr satılır; gerçek görünen filmde elle tutulmayan şeye el işi yapılmaz.
const TUTULMAZI_TUTAN = tembel(() => new RegExp(`(?<!\\p{L})(?:rüzg[aâ]r|bulut|gölge|sessizli[ğk]|zaman|karanlı[ğk]|rüya|umu[dt]|yankı|gökkuşağ|hatıra|anı)(?:lar|ler)?(?:y|s?[ıiuü]n)?[ıiuü]${ARADA_GEC}(?:onar(?:ır|ıyor|an|ıp|maya)|tamir|sat(?:ar|ıyor|an|ıp|maya)|dik(?:er|iyor|en|ip|meye)|biriktir(?:ir|iyor|en|ip|meye)|yıka(?:r|yan|yıp|maya)|yıkıyor)(?!\\p{L})`, "u"));
export const sacmaKonu = (fikir, cizgi = false) => {
  const x = String(fikir || "").toLocaleLowerCase("tr");
  return SACMA().some((r) => r.test(x)) || (!cizgi && TUTULMAZI_TUTAN.test(x));
};
// Çocuğun yaşı yetişkin işinin önüne yazılmaz: tehlikeli işi yetişkin yapar, zanaatta çocuk çıraktır.
const COCUK_YASI = "(?:[5-9]|1[0-5]|(?:altı|yedi|sekiz|dokuz|on(?: (?:bir|iki|üç|dört|beş))?))", ISIN_SONU = "(?![\\p{L}'’])(?!\\s+(?:çırağı|çırak|yamağı|adayı|çocuk|çocuğu|kız|kızı|oğlan|oğlu|torunu|öğrencisi))";
const YETISKIN_ISI = tembel(() => new RegExp(`(?<![\\p{L}\\d])${COCUK_YASI}( yaşındaki?(?: bir)? (?:(?!çocu|kız|oğlan|çırak)\\p{L}+ ){0,2}?)((?:kuyu kazıcısı|kuyucu|madenci|oduncu|demirci|kaynakçı|cerrah|doktor|hemşire|veteriner|pilot|makinist|kaptan|itfaiyeci|asker|şoför|kamyoncu|dağcı|dalgıç|cankurtaran|elektrikçi|mühendis|öğretmen|polis|dedektif|arkeolog|inşaat işçisi|duvarcı|çatı ustası|çatı tamircisi|taş ustası|baraj bekçisi|avcı|kervancı|nalbant|bekçi|hamal)${ISIN_SONU})`, "iu"));
const ZANAAT = tembel(() => new RegExp(`((?<![\\p{L}\\d])${COCUK_YASI} yaşındaki?(?: bir)? (?:(?!çocu|kız|oğlan|çırak)\\p{L}+ ){0,2}?)(değirmenci|fırıncı|terzi|aşçı|bahçıvan|saatçi|çömlekçi|marangoz|arıcı|kunduracı|ayakkabıcı|bakırcı|dokumacı|halıcı|kuyumcu|camcı|berber|eczacı)${ISIN_SONU}`, "iu"));
export const cocugunIsi = (fikir) => String(fikir || "").replace(YETISKIN_ISI, (_, ara, is) => `${/genç/i.test(ara) ? 22 : 35}${ara}${is}`).replace(ZANAAT, "$1$2 çırağı");
// "Kurban kaçtı" (309. deneme): satırı kaçan boğayı anlattığı hâlde model kurbanı insan sandı, film ormanda kaçan bir kadın oldu. Kaçan, satılan, beslenen kurban bayramın hayvanıdır; suç, korku ve
// kaza konusunda kurban insandır, oraya dokunulmaz.
const KURBAN_ADI = K.giu`(?<!\p{L})kurban(ımız|ları|lar|ı|ın)?(?!\p{L})(?!\s+(?:bayram|pazar|ol(?:mak|duğ|ur|an|ay|uyor|du)|ver|git|et(?!in)|ed|gelen))`, KURBAN_ISI = K.iu`(?<!\p{L})(?:kaç(?!ır)|firar|ipini|denize|çatıya|trafi[kğ]e|koval|yakal|peşin|besl|ot\s+ver|ahır|satın|getir|al(?:dı|ıyor|an|ır)(?!\p{L}))\p{L}*`;
const INSAN_KURBAN = K.iu`(?<!\p{L})(?:katil|cinayet|cani|manya[kğ]|sapık|seri|vampir|zombi|canavar|hayalet|cin(?:ler|i|e)?(?!\p{L})|ayin|büyü(?!k)|tarikat|zindan|bodrum|hücre|dedekti[fv]|polis|rehine|kaçıran|kaçırıl|tapına[kğ]|piramit|sunak|ejderha|deprem|savaş|kaza(?!n)|dolandır|şaka|moda|insan|adam|kadın|kız|çocu[kğ]un?u?\s+kurban|genç|ruh|korku|mağara|orman)\p{L}*`, KURBAN_HAYVANI = K.iu`(?<!\p{L})(?:koç|koyun|dana|boğa|ine[kğ]|keçi|deve|tosun|hayvan|kurbanlı[kğ])\p{L}*`;
/** "Kurban kaçtı" → "Kurbanlık boğa kaçtı"; kurbanın insan olduğu konuya dokunmaz. */
export const kurbanlik = (metin, tarz = "") => {
  const x = String(metin || "");
  if (/^(?:korku|noir)$/.test(tarz) || x.length > 160 || !KURBAN_ISI.test(x) || INSAN_KURBAN.test(x) || KURBAN_HAYVANI.test(x)) return x;
  return x.replace(KURBAN_ADI, (m, ek = "") => `${m[0]}urbanlık boğa${{ "ı": "yı", "ın": "nın", "ımız": "mız" }[ek] ?? ek}`);
};
/** Botun kendi yazdığı konunun son hâli; saçmaysa boş döner ve aday sayılmaz. Mert'in cümlesi buradan geçmez. */
export const konuSade = (fikir, cizgi = false) => (sacmaKonu(fikir, cizgi) ? "" : yakininYasi(cocugunIsi(bilinenYerli(fikir))));
export const KONU_SADE_IZI = () => [[...BILINEN_YER].join(), String(YERDE), String(romaSayisi), String(bilinenYerli), EK_NESNE, ARADA_GEC, ELDE_YAPILAN, CANLIYA, String(SACMA), String(TUTULMAZI_TUTAN), String(sacmaKonu), COCUK_YASI, String(YETISKIN_ISI), String(ZANAAT), String(cocugunIsi), String(konuSade), KURBAN_ADI, KURBAN_ISI, INSAN_KURBAN, KURBAN_HAYVANI, String(kurbanlik)].join();
