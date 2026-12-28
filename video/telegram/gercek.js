/**
 * Gerçekten yaşanmış hikâyeler.
 *
 * Modele "gerçek bir olay anlat" denince tarih, rakam ve söz uyduruyor. Olaylar bu yüzden burada elle yazılı durur: her biri en az iki güvenilir
 * kaynaktan doğrulandı (kaynak), model yalnız olgular'da yazanı anlatır. Kaynakların anlaşamadığı ayrıntı olgulara girmedi.
 * Yaşayan kişi, suç ve felaket kurbanı yoktur. Kahraman tek kişi ya da tek hayvandır, olay kalabalıksız ve gözle görülür işlerle ilerler.
 *
 * konu: Rastgele'nin konusu; olay bu cümleden tanınır (gercekOlay), sonu ele vermez. olgular: anlatılış sırasıyla beş bilgi, sonuncusu
 * finaldir; 25 saniyelik videoda her sahneye biri düşer. donem: giysi, araç ve yapıların çağı, yalnız görüntü yönetmenine gider.
 */
import { karistir } from "./konu.js";

export const GERCEK_SURE = 25;
export const GERCEK_OLAYLAR = [
  {
    ad: "Bobbie", tarz: "duygu", donem: "1920'lerin Amerika'sı",
    konu: "Yolculukta kaybolan bir çoban köpeği, evine dönebilmek için kış ortasında bir kıtayı yaya geçmeye başlıyor.",
    olgular: ["Bobbie, ailesinin otomobil yolculuğunda, evinden çok uzakta kayboldu", "Ailesi onu aradı, bulamayınca evine onsuz döndü", "Köpek nehirleri, ovaları ve karlı dağları tek başına yaya geçti", "Yolda ona yemek veren yabancıların yanında kısa süre dinlenip yine yola çıktı", "Altı ay sonra patileri aşınmış hâlde evine ulaştı"],
    kaynak: ["https://www.oregonencyclopedia.org/articles/bobbie_the_wonder_dog/", "https://www.oregonlive.com/books/2016/05/bobbie_the_wonder_dog.html"],
  },
  {
    ad: "Pelorus Jack", tarz: "sinematik", donem: "1900'lerin Yeni Zelanda'sı, buharlı gemiler",
    konu: "Açık renkli bir yunus, kayalıklarla dolu tehlikeli bir boğazın yolunda her gemiyi tek başına karşılayıp önüne düşüyor.",
    olgular: ["Pelorus Jack adlı açık renkli yunus hep aynı koyda, tek başına yaşadı", "Buharlı gemi görünce yanına yüzüp gövdesine sürtünürdü", "Tehlikeli boğaza giden gemilere bir süre eşlik eder, sonra dönüp sıradakini beklerdi", "Yolcular onu görmek için güverteye koşardı", "Yirmi yıldan uzun süre gemileri karşıladı, hükümet onu özel bir kuralla korudu"],
    kaynak: ["https://teara.govt.nz/en/1966/pelorus-jack", "https://en.wikipedia.org/wiki/Pelorus_Jack"],
  },
  {
    ad: "Owney", tarz: "duygu", donem: "1890'ların Amerika'sı, posta trenleri",
    konu: "Postaneye sığınan sokak köpeği, mektup çuvallarının üstünde uyuyor ve bir gün çuvalların peşinden trene atlıyor.",
    olgular: ["Sokak köpeği Owney bir postaneye sığındı ve posta çuvallarının üstünde uyumayı sevdi", "Çuvallar trene yüklenince o da peşlerinden trene atladı", "Posta trenleriyle bütün ülkeyi dolaştı, çuvalların başında bekledi", "Gittiği her yerde tasmasına küçük bir metal künye takıldı", "Künyeler o kadar ağırlaştı ki ona hepsini taşıyacak bir yelek dikildi"],
    kaynak: ["https://www.smithsonianmag.com/arts-culture/owney-the-mail-dog-48862403/", "https://facts.usps.com/owney-the-postal-dog/"],
  },
  {
    ad: "Bertha Benz", tarz: "tarih", donem: "1888 Almanya'sı, üç tekerlekli ilk otomobil",
    konu: "Kimsenin güvenmediği ilk otomobili kocasından habersiz alan kadın, tamircisiz ve benzincisiz yollarda uzun bir yolculuğa çıkıyor.",
    olgular: ["Bertha Benz, eşinin icat ettiği otomobili ona haber vermeden yola çıkardı", "O güne kadar kimse otomobille bu kadar uzağa gitmemişti", "Yakıt azalınca temizlik sıvısı satan bir eczaneden yakıt aldı", "Tıkanan yakıt borusunu şapka iğnesiyle açtı", "Akşam annesinin şehrine vardı ve otomobilin işe yaradığını herkese gösterdi"],
    kaynak: ["https://group.mercedes-benz.com/company/tradition/founders-pioneers/bertha-benz.html", "https://nationalmotormuseum.org.uk/story-of-motoring/motoring-topics/international-womens-day-and-womens-history-month/bertha-benz/"],
  },
  {
    ad: "Cliff Young", tarz: "sinematik", donem: "1980'lerin Avustralya'sı",
    konu: "Altmış bir yaşındaki patates çiftçisi, günler süren koşuya iş tulumuyla geliyor ve genç şampiyonların çok gerisinde kalıyor.",
    olgular: ["Cliff Young altmış bir yaşında bir patates çiftçisiydi, koşuya iş tulumuyla geldi", "Genç koşucular onu ilk gün çok geride bıraktı", "Ayaklarını sürüyerek, ağır ama hiç durmadan koştu", "Öteki koşucular geceleri durup uyudu", "O geceleri de koştuğu için hepsini geçti ve yarışı kazandı"],
    kaynak: ["https://monumentaustralia.org.au/themes/people/sport/display/99346-cliff-young", "https://en.wikipedia.org/wiki/Cliff_Young_(athlete)"],
  },
  {
    ad: "Blondin", tarz: "macera", donem: "1850'lerin Niagara'sı",
    konu: "Bir ip cambazı, dev şelalenin üstüne gerilen ipin tam ortasında durup sırtındaki küçük ocağı yakmaya başlıyor.",
    olgular: ["İp cambazı Blondin, Niagara'nın üstüne gerilen ipte uzun bir denge sırığıyla yürüdü", "Aşağıda köpüren su ve kayalar vardı", "Bir geçişinde sırtında küçük bir ocak taşıdı", "İpin ortasında durup ocağı kurdu", "Şelalenin üstünde kendine omlet pişirdi ve karşı kıyıya sağ salim geçti"],
    kaynak: ["https://www.history.com/this-day-in-history/june-30/daredevil-crosses-niagara-falls-on-tightrope", "https://www.guinnessworldrecords.com/world-records/first-tightrope-walk-over-niagara-falls"],
  },
  {
    ad: "Postacı Cheval", tarz: "tarih", donem: "1880'lerin Fransa kırsalı",
    konu: "Her gün yaya dolaşan köy postacısı, takılıp düştüğü tuhaf taşı cebine atıyor ve ertesi gün el arabasıyla geri dönüyor.",
    olgular: ["Köy postacısı Cheval, dağıtım yaparken tuhaf biçimli bir taşa takıldı", "Taşı cebine koydu, sonraki günlerde yolundaki taşları toplamaya başladı", "Taşları önce cebinde, sonra sepette, sonra el arabasında taşıdı", "Geceleri lamba ışığında, tek başına ördü", "Otuz üç yıl sonra bahçesinde taştan bir saray yükseldi"],
    kaynak: ["https://www.facteurcheval.com/en", "https://www.mentalfloss.com/article/68262/palace-built-postman-using-stones-his-route"],
  },
  {
    ad: "Louis Braille", tarz: "tarih", donem: "1820'lerin Paris'i, okul yatakhanesi",
    konu: "Görmeyen bir öğrenci, kitapları parmaklarıyla okuyabilmek için kalın kâğıda sivri uçla delik üstüne delik açıyor.",
    olgular: ["Louis Braille küçük yaşta görme yetisini kaybetti", "Okulundaki kabartma harfli kitaplar çok ağır ve okuması çok yavaştı", "Askerlerin karanlıkta okuması için düşünülen kabartma noktaları öğrendi", "Kâğıdı nokta nokta delerek daha sade bir düzen kurdu", "On beş yaşında, görmeyenlerin bugün hâlâ parmağıyla okuduğu alfabeyi bitirdi"],
    kaynak: ["https://pmc.ncbi.nlm.nih.gov/articles/PMC3036681/", "https://www.afb.org/node/16290"],
  },
  {
    ad: "Laennec", tarz: "tarih", donem: "1810'ların Paris'i, taş duvarlı hastane",
    konu: "Hastasının kalbini bir türlü duyamayan genç doktor, masadaki kâğıtları sıkıca rulo yapıp göğsüne dayıyor.",
    olgular: ["Doktor Laennec, kulağını hastasının göğsüne dayayarak kalbini dinleyemedi", "Sesin tahta bir kirişin ucundan ucuna taşındığını hatırladı", "Kâğıtları sıkıca rulo yaptı, bir ucunu göğse, öbür ucunu kulağına dayadı", "Kalbi o güne kadar duyduğundan çok daha net duydu", "Kâğıt ruloyu tahtadan yeniden yaptı ve doktorların boynundaki dinleme aleti doğdu"],
    kaynak: ["https://pmc.ncbi.nlm.nih.gov/articles/PMC1570491/", "https://collection.sciencemuseumgroup.org.uk/objects/co90986/laennecs-stethoscope"],
  },
  {
    ad: "Kar Tanesi Bentley", tarz: "sinematik", donem: "1880'lerin Amerika kırsalı",
    konu: "Genç bir çiftçi, buz gibi kulübede nefesini tutarak tek bir kar tanesini erimeden yakalamaya çalışıyor.",
    olgular: ["Çiftçi Bentley, kar tanelerini mikroskoba bağladığı kamerayla çekmek istedi", "Taneler nefesinin sıcaklığıyla bile eriyordu", "Isıtılmayan bir kulübede, nefesini tutarak çalıştı", "Düşen kar tanesini siyah bir zeminde yakaladı", "Binlerce kar tanesi çekti ve birbirinin aynısı iki tane hiç bulamadı"],
    kaynak: ["https://www.wbur.org/news/2022/02/25/snowflake-man-photographs-wilson-bentley", "https://www.vermontpublic.org/post/celebrating-snowflake-bentley-pictures"],
  },
  {
    ad: "Moko", tarz: "duygu", donem: "2000'lerin Yeni Zelanda sahili",
    konu: "Kıyıya vuran iki balinayı denize döndüremeyen görevli tam vazgeçecekken, dalgaların arasından bir yunus yaklaşıyor.",
    olgular: ["Bir anne balina ile yavrusu sığ kumsalda kaldı", "Görevli onları defalarca denize çevirdi, balinalar her seferinde yolunu şaşırdı", "Moko adlı yunus kıyıya yaklaşıp balinaların yanına geldi", "Balinalar sakinleşip yunusun peşine takıldı", "Yunus onları dar bir geçitten açık denize çıkardı"],
    kaynak: ["https://teara.govt.nz/en/node/33484", "https://mg.co.za/?p=470444"],
  },
  {
    ad: "Tama", tarz: "duygu", donem: "2000'lerin küçük Japon tren istasyonu",
    konu: "Kapanmak üzere olan ıssız bir istasyonda yaşayan alacalı kediye, bir sabah küçücük bir şef şapkası takılıyor.",
    olgular: ["Tama adlı alacalı kedi, yolcusu azalan küçük bir istasyonda yaşıyordu", "Tren hattı kapanma tehlikesindeydi", "Demiryolu şirketi kediyi istasyon şefi yaptı ve ona küçük bir şapka taktı", "İnsanlar trenle onu görmeye geldi", "Hat kapanmadı ve kedi yıllarca istasyonun şefi kaldı"],
    kaynak: ["https://www.gov-online.go.jp/hlj/en/february_2022/february_2022-07.html", "https://en.wikipedia.org/wiki/Tama_(cat)"],
  },
  {
    ad: "Hoover", tarz: "sinematik", donem: "1970'lerin Amerika kıyısı, balıkçı evi",
    konu: "Balıkçının evinde büyüttüğü öksüz fok, yıllar sonra akvaryumda ağzını açınca kimsenin beklemediği bir ses çıkarıyor.",
    olgular: ["Bir balıkçı öksüz fok yavrusunu evine aldı ve küvetinde büyüttü", "Fok çok yemek yediği için ona Hoover adını verdi", "Küvete sığmayınca fok bir akvaryuma taşındı", "Yıllar sonra fok kalın bir insan sesiyle söz söylemeye başladı", "Sesi ve aksanı, onu büyüten balıkçınınkine benziyordu"],
    kaynak: ["https://www.csmonitor.com/1980/0905/090538.html", "https://en.wikipedia.org/wiki/Hoover_(seal)"],
  },
  {
    ad: "Vecihi Hürkuş", tarz: "tarih", donem: "1920'lerin Türkiye'si, çift kanatlı pervaneli uçak",
    konu: "Kendi uçağını yapan genç pilot, onu denetleyecek kimse bulunamayınca izin beklemeden motoru çalıştırıyor.",
    olgular: ["Vecihi Hürkuş, savaştan kalan motorlarla kendi uçağını tasarlayıp yaptı", "Uçağın uçabileceğini onaylayacak bir uzman bulunamadı", "İzin çıkmayınca uçağına binip kendisi havalandı", "Uçak sorunsuz uçtu ve yere indi", "Türkiye'nin ilk yerli uçağını uçurdu ama izinsiz uçtuğu için cezalandırıldı"],
    kaynak: ["https://bilimgenc.tubitak.gov.tr/bunu-biliyor-muydunuz/vecihi-hurkusun-ilk-yerli-ucakla-ucusu", "https://www.haberler.com/guncel/ilk-turk-ucagini-yapan-vecihi-hurkus-18305354-haberi/"],
  },
  {
    ad: "Abebe Bikila", tarz: "sinematik", donem: "1960 Roma'sı, akşam karanlığında taş yollar",
    konu: "Ayakkabıları ayağını vuran koşucu, yarıştan hemen önce onları çıkarıp taş kaldırımlı yola yalınayak çıkıyor.",
    olgular: ["Etiyopyalı koşucu Bikila'ya verilen ayakkabılar ayağına uymadı", "Uzun koşuya yalınayak başladı", "Taş kaldırımlı yollarda, hava kararınca da koşmayı sürdürdü", "Rakiplerini son bölümde geride bıraktı", "Olimpiyat maratonunu yalınayak ve rekor kırarak kazandı"],
    kaynak: ["https://worldathletics.org/news/heritage/abebe-bikila-1960-olympic-marathon-victory", "https://olympics.com/en/news/barefooted-bikila-steps-in-for-heroic-marathon-triumph"],
  },
  {
    ad: "Togo", tarz: "macera", donem: "1920'lerin Alaska'sı, köpekli kızak",
    konu: "Yaşlı bir kızak köpeği, hasta kasabaya ilaç yetiştirmek için takımını çatlayan deniz buzunun üstüne sürüyor.",
    olgular: ["Alaska'da bir kasabanın ilaca ihtiyacı vardı ve yollar karla kapalıydı", "Kızak köpeği Togo on iki yaşındaydı", "Takımının en önünde, fırtınada donmuş denizin üstünden geçti", "İlaç yolunun en uzun ve en tehlikeli bölümünü o koştu", "İlaç kasabaya yetişti ama ün, son bölümü koşan başka bir köpeğe kaldı"],
    kaynak: ["https://www.nps.gov/people/togo.htm", "https://www.akc.org/expert-advice/news/togo-siberian-husky-sled-dog-hero-of-1925/"],
  },
  {
    ad: "Haçiko", tarz: "duygu", donem: "1920'lerin Tokyo'su, tren istasyonu",
    konu: "Her akşam sahibini istasyonda karşılayan köpek, o akşam trenden inmeyen sahibini beklemeye devam ediyor.",
    olgular: ["Köpek Haçiko her akşam sahibini istasyonda karşılardı", "Bir gün sahibi işte aniden öldü ve trenden inmedi", "Köpek ertesi akşam yine aynı yere gelip oturdu", "Yağmurda, karda, her gün aynı saatte istasyona geldi", "Sahibini dokuz yıldan uzun süre, son gününe kadar bekledi"],
    kaynak: ["https://www.nippon.com/en/japan-glances/jg00137/hachiko-the-faithful-dog.html", "https://en.wikipedia.org/wiki/Hachik%C5%8D"],
  },
  {
    ad: "Cırt cırtın doğuşu", tarz: "sinematik", donem: "1940'ların İsviçre dağları",
    konu: "Yürüyüşten dönen mühendis, köpeğinin tüylerinden bir türlü ayrılmayan dikenli tohumları mikroskobun altına koyuyor.",
    olgular: ["Mühendis George de Mestral köpeğiyle dağda yürüyüşe çıktı", "Dönüşte köpeğinin tüyleri ve kendi giysisi dikenli tohumlarla kaplıydı", "Tohumlar koparılsa da yeniden yapışıyordu", "Mikroskopta tohumların ucunda minicik kancalar gördü", "Kancaları kumaşa taşıdı ve bugün ayakkabılardaki cırt cırt bant doğdu"],
    kaynak: ["https://lemelson.mit.edu/resources/george-de-mestral", "https://www.mcgill.ca/oss/article/under-microscope-velcro"],
  },
  {
    ad: "Dashrath Manjhi", tarz: "sinematik", donem: "1960'ların Hindistan köyü, kayalık tepe",
    konu: "Köyünü doktordan ayıran kayalık tepenin karşısına, elinde yalnız çekiç ve keski olan bir köylü dikiliyor.",
    olgular: ["Manjhi'nin köyü ile doktorun arasında kayalık bir tepe vardı", "Eşi bu tepede düşüp yaralandı, doktora zamanında ulaşamadı", "Manjhi çekiç ve keskiyle tek başına kayayı oymaya başladı", "Köylüler ona deli dedi", "Yirmi iki yıl sonra tepenin ortasından geçen bir yol açtı"],
    kaynak: ["https://en.wikipedia.org/wiki/Dashrath_Manjhi", "https://www.atlasobscura.com/places/dashrath-manjhi-road"],
  },
  {
    ad: "Mary Anning", tarz: "tarih", donem: "1810'ların İngiltere kıyısı, yüksek yarlar",
    konu: "Fırtınadan sonra çöken yarların dibinde fosil arayan kız çocuğu, kayanın içinden dev bir hayvanın kemiklerini çıkarmaya başlıyor.",
    olgular: ["Mary Anning, ailesine yardım için fırtınadan sonra sahilde fosil arayıp satardı", "Yarlardan her an taş düşebilirdi", "Abisi kayada dev bir kafatası buldu", "Mary aylarca arayıp hayvanın geri kalanını buldu", "Kayadan çıkan, insanlardan çok önce yaşamış dev bir deniz sürüngeniydi"],
    kaynak: ["https://carnegiemnh.org/mary-anning-for-the-love-of-the-blue-lias/", "https://encyclopedia.com/history/encyclopedias-almanacs-transcripts-and-maps/mary-anning"],
  },
  {
    ad: "Alain Bombard", tarz: "macera", donem: "1950'ler, küçük şişme bot, açık okyanus",
    konu: "Genç bir doktor, kazazedelerin denizde yaşayabileceğini göstermek için küçük bir lastik botla okyanusa tek başına açılıyor.",
    olgular: ["Doktor Bombard, denizde kalanların umudunu kesmemesi gerektiğini göstermek istedi", "Küçük bir şişme botla, tek başına okyanusa açıldı", "Yanında mühürlü bir acil durum kutusu vardı", "Tuttuğu balıklarla ve yağmurla yaşadı", "İki aydan uzun süre sonra karaya ulaştı, mühürlü kutuyu hiç açmamıştı"],
    kaynak: ["https://en.wikipedia.org/wiki/Alain_Bombard", "https://www.defense.gouv.fr/cols-bleus/docteur-bombard"],
  },
  {
    ad: "Eratosthenes", tarz: "tarih", donem: "Antik Mısır, İskenderiye",
    konu: "Antik çağda bir kütüphaneci, dünyanın büyüklüğünü ölçmek için öğle güneşinin altına düz bir çubuk dikiyor.",
    olgular: ["Kütüphaneci Eratosthenes, uzak bir şehirde öğle güneşinin kuyunun dibini aydınlattığını duydu", "Orada o an hiçbir şeyin gölgesi olmuyordu", "Aynı gün kendi şehrine düz bir çubuk dikti ve çubuğun gölgesi oldu", "Gölge farkının, yerin yuvarlak olmasından geldiğini anladı", "Bir çubuk ve gölgesiyle dünyanın çevresini gerçeğe çok yakın hesapladı"],
    kaynak: ["https://www.sfu.ca/phys/100/lectures/lecture3/Eratosthenes.html", "https://encyclopedia.com/science/encyclopedias-almanacs-transcripts-and-maps/eratosthenes-calculates-circumference-earth"],
  },
  {
    ad: "Gertrude Ederle", tarz: "sinematik", donem: "1920'ler, Manş Denizi, eşlik eden küçük tekne",
    konu: "Genç bir yüzücü, hiçbir kadının geçemediği soğuk denizin ortasında, tekneden gelen vazgeç işaretlerine aldırmadan kulaç atıyor.",
    olgular: ["Gertrude Ederle, hiçbir kadının yüzerek geçemediği denize girdi", "Soğuktan korunmak için vücuduna kalın yağ sürdü", "Yolda hava iki kez bozdu, dalgalar büyüdü", "Antrenörü tekneden artık çıkmasını istedi, o yüzmeye devam etti", "Karşı kıyıya, ondan önce geçen bütün erkeklerden daha hızlı ulaştı"],
    kaynak: ["https://www.history.com/this-day-in-history/august-6/gertrude-ederle-becomes-first-woman-to-swim-english-channel", "https://www.npr.org/2003/12/01/1528238/gertrude-ederle-trailblazing-swimmer-dies-at-98"],
  },
  {
    ad: "Joshua Slocum", tarz: "macera", donem: "1890'lar, tek direkli ahşap yelkenli",
    konu: "Yaşlı bir kaptan, tarlada çürümeye bırakılmış tekneyi kendi elleriyle onarıp tek başına dünyayı dolaşmaya çıkıyor.",
    olgular: ["Kaptan Slocum'a tarlada duran çürük bir tekne verildi", "Tekneyi kendi elleriyle, baştan sona yeniden yaptı", "Tek başına okyanusa açıldı", "Tehlikeli bir boğazda, gece teknesine gizlice çıkılmasın diye güverteye çivi serpti", "Üç yıl sonra dünyayı teknesiyle tek başına dolaşan ilk insan oldu"],
    kaynak: ["https://www.ibiblio.org/eldritch/js/a22.htm", "https://thecanadianencyclopedia.ca/en/article/around-the-world-with-joshua-slocum-feature"],
  },
  {
    ad: "Makasçı Jack", tarz: "tarih", donem: "1880'lerin Güney Afrika'sı, buharlı tren istasyonu",
    konu: "İki bacağını kaybeden demiryolu işaretçisi, işini sürdürebilmek için pazardan aldığı babuna makas kollarını öğretiyor.",
    olgular: ["Demiryolu işaretçisi James Wide iki bacağını kaybetmişti", "Pazarda öküz arabası süren bir babun gördü ve onu satın aldı", "Babun Jack onu her sabah raylı arabayla işe itti", "Jack tren düdüklerini tanıyıp doğru kolu çekmeyi öğrendi", "Şikâyet üzerine sınava alındı, geçti ve demiryolunun resmî çalışanı oldu"],
    kaynak: ["https://en.wikipedia.org/wiki/Jack_(baboon)", "https://www.mentalfloss.com/article/559031/signalman-jack-baboon-worked-railroad-south-africa"],
  },
  {
    ad: "Sekiz Numaralı Sınıfın Kedisi", tarz: "duygu", donem: "1950'lerin Amerika'sı, ilkokul",
    konu: "Ders başlarken sınıfın penceresinden giren sokak kedisi, okul tatile girince bir sabah ortadan kayboluyor.",
    olgular: ["Bir sokak kedisi pencereden sınıfa girdi", "Çocuklar ona sınıfın adını verdi, o da sıraların üstünde uyudu", "Yaz tatili gelince ortadan kayboldu", "Okul açıldığı gün yine aynı kapıda belirdi", "On yıldan uzun süre her okul açılışında geri döndü"],
    kaynak: ["https://laist.com/news/room-8-the-cat-that-adopted-an-la-school-died-50-years-ago-today", "https://www.atlasobscura.com/places/room-8-the-cat-mural"],
  },
  {
    ad: "Balondaki koyun", tarz: "tarih", donem: "1783 Fransa'sı, mavi ve altın süslü sıcak hava balonu",
    konu: "Sarayın bahçesinde dev bir balonun sepetine bindirilen koyun, yanındaki ördek ve horozla birlikte yerden kesiliyor.",
    olgular: ["Kâğıt ustası iki kardeş, sıcak havayla yükselen dev bir balon yaptı", "Yukarıda nefes alınıp alınamayacağını kimse bilmiyordu", "Sepete bir koyun, bir ördek ve bir horoz konuldu", "Balon kralın gözü önünde yükseldi", "Koyun birkaç dakika sonra sağ salim yere indi, sıra artık insanlardaydı"],
    kaynak: ["https://www.metmuseum.org/art/collection/search/361968", "https://collection.sciencemuseumgroup.org.uk/objects/co480172/print-showing-the-ascent-of-a-montgolfiere-balloon-at-versailles-19-september-1783"],
  },
  {
    ad: "Leeuwenhoek", tarz: "tarih", donem: "1670'lerin Hollanda'sı, kumaş dükkânı",
    konu: "Kumaş satan bir tüccar, kendi yaptığı boncuk kadar mercekle göl suyuna bakınca gözlerine inanamıyor.",
    olgular: ["Leeuwenhoek bilim insanı değil, kumaş tüccarıydı", "Boncuk kadar küçük mercekleri kendi elleriyle yaptı", "Bir gün merceğin önüne bir damla göl suyu koydu", "Suyun içinde kıpırdayan, gözle görülmeyen canlılar vardı", "Anlattıklarına önce inanılmadı, sonra haklı çıktı: mikropları ilk gören insandı"],
    kaynak: ["https://hekint.org/2018/10/23/van-leeuwenhoeks-discovery-of-animalcules/", "https://ocean.si.edu/node/110415"],
  },
  {
    ad: "Maria Sibylla Merian", tarz: "tarih", donem: "1700'lerin Surinam ormanı",
    konu: "Elli iki yaşındaki ressam, herkesin çamurdan doğduğunu sandığı böcekleri izlemek için kızıyla yağmur ormanına yelken açıyor.",
    olgular: ["Ressam Merian'ın çağında birçok insan böceklerin çamurdan doğduğunu sanıyordu", "Elli iki yaşında, kızıyla birlikte uzak bir ormana yelken açtı", "Ormanda tırtıl toplayıp günlerce besledi ve izledi", "Hastalanınca eve dönmek zorunda kaldı", "Çizimleri, tırtılın kozaya girip kelebek olduğunu adım adım gösterdi"],
    kaynak: ["https://www.nhm.ac.uk/discover/maria-sibylla-merian-metamorphosis-art-and-science.html", "https://www.rct.uk/collection/themes/exhibitions/maria-merians-butterflies/the-queens-gallery-palace-of-holyroodhouse/suriname"],
  },
  {
    ad: "Nansen'in gemisi", tarz: "macera", donem: "1890'ların Kuzey Kutbu, üç direkli yuvarlak gövdeli ahşap gemi",
    konu: "Bütün kaptanların kaçtığı kutup buzuna, bir kâşif gemisini bilerek sürüyor ve donup kalmasını bekliyor.",
    olgular: ["Kâşif Nansen, kutup buzunun yavaş yavaş sürüklendiğini düşünüyordu", "Gemisinin gövdesini yuvarlak yaptırdı", "Gemiyi bilerek buzun içine sürüp dondurdu", "Buz sıkıştırınca gemi ezilmedi, yuvarlak gövdesi sayesinde yukarı kaydı", "Gemi yaklaşık üç yıl buzla birlikte sürüklendi ve sapasağlam eve döndü"],
    kaynak: ["https://www2.whoi.edu/site/beaufortgyre/history/nansen-and-the-drift-of-the-fram-1893-1896", "https://www.livescience.com/planet-earth/the-fram-the-first-extraordinary-expedition-to-the-north-pole"],
  },
  {
    ad: "John Harrison", tarz: "tarih", donem: "1700'lerin İngiltere'si, marangoz atölyesi",
    konu: "Gemilerin denizde kaybolduğu bir çağda, bilginlerin çözemediği sorunu bir marangoz saat yaparak çözmeye kalkışıyor.",
    olgular: ["Denizciler doğuda mı batıda mı olduklarını bilemiyor, gemiler kayboluyordu", "Çözüm için denizde şaşmayan bir saat gerekiyordu", "Marangoz Harrison ilk saatlerini tahtadan yaptı", "Yıllarca büyük deniz saatleri yaptı, hiçbiri ona yetmedi", "Sonunda yaptığı avuç içi kadar saat, okyanus yolculuğunda yalnız birkaç saniye şaştı"],
    kaynak: ["https://www.rmg.co.uk/collections/objects/rmgc-object-79142", "https://www.lindahall.org/john-harrison/"],
  },
  {
    ad: "Fleming'in küflü tabağı", tarz: "tarih", donem: "1920'lerin Londra laboratuvarı",
    konu: "Tatilden dönen dağınık bilim insanı, çöpe atacağı küflü cam tabağın çevresinde tuhaf bir boşluk fark ediyor.",
    olgular: ["Fleming tatile çıkarken bakteri tabaklarını tezgâhta bıraktı", "Döndüğünde tabaklardan birinde küf büyümüştü", "Küfün çevresindeki bakteriler yok olmuştu", "Tabağı atmadı, küfü ayırıp büyüttü", "Küften, sonradan sayısız hayat kurtaran ilaç penisilin çıktı"],
    kaynak: ["https://www.livescience.com/health/science-history-alexander-fleming-wakes-up-to-funny-mold-in-his-petri-dish-and-accidentally-discovers-the-first-antibiotic-sept-28-1928", "https://www.cbsnews.com/news/almanac-the-discovery-of-penicillin"],
  },
  {
    ad: "Nek Chand", tarz: "sinematik", donem: "1960'ların Hindistan'ı, orman içinde gizli bahçe",
    konu: "Yol denetçisi, her akşam bisikletine kırık tabak ve çakıl doldurup kimsenin girmediği yasak ormana giriyor.",
    olgular: ["Yol denetçisi Nek Chand, yapı yasağı olan bir ormanda gizlice çalışmaya başladı", "Yıkılan evlerden kırık tabak, taş ve hurda topladı", "Tek başına, gizlice hurdadan heykeller ve duvarlar yaptı", "Yıllar sonra gizli bahçesi ortaya çıktı", "Bahçe yıkılmadı, halka açıldı ve şehrin en sevilen yerlerinden biri oldu"],
    kaynak: ["https://www.slate.com/blogs/atlas_obscura/2014/02/03/nek_chand_s_rock_garden_in_chandigarh_was_built_illegally_and_in_secret.html", "https://apollo-magazine.com/?p=370212"],
  },
];

const KONUDAN = new Map(GERCEK_OLAYLAR.map((x) => [x.konu, x]));
/** Konusu bu cümle olan gerçek olay; senaryo, inceleme ve açıklama ona göre değişir. */
export const gercekOlay = (konu) => KONUDAN.get(konu);
/** Anlatılmamış olaylardan adet kadarı, karışık sırayla. */
export const siradakiOlaylar = (yeniMi, adet = 1) => karistir(GERCEK_OLAYLAR.filter((x) => yeniMi(x.konu))).slice(0, adet);

/** Hikâye yazarına. */
export const gercekMetni = ({ olgular }) =>
  `Bu olay GERÇEKTEN YAŞANDI. Bilinenler, sırasıyla:\n${olgular.map((x, i) => `${i + 1}. ${x}.`).join("\n")}\n` +
  "Yalnız bunları anlat: yeni kişi, yer, tarih, sayı, konuşma, sebep ya da sonuç ekleme; sayı ancak yukarıda yazıyorsa ve aynen geçer. Ara an gerekirse kahramanın o işi yaparkenki hâlini göster (yürümek, taş taşımak, kürek çekmek).\n";
export const GERCEK_FINALI = '"final": Bilinenler\'in sonuncusunun "Aslında" ile başlayan en çok 10 kelimelik hâli; anlamı değişmez, ';
export const GERCEK_SONU = "Sürpriz uydurulmaz, sürpriz gerçeğin kendisidir; kahramanın gerçek adı ilk iki sözden birinde geçer. ";
export const GERCEK_KISI_YER = "Kişiler ve yerler o sahnenin bilgisindekilerdir, en çok üç ayrı yer; vakit, hava ve kıyafet değişmez";

/** Hangi sahne hangi bilgiyi anlatır: [sahne, bilgi] çiftleri, 0'dan. İlk ve son bilgi hep vardır; az sahnede ortadakiler atlanır, çok sahnede araya sürdüğü anlar girer. */
const dagilim = (n, bilgi) => {
  const k = Math.min(n, bilgi);
  return Array.from({ length: k }, (_, i) => [Math.round((i * (n - 1)) / (k - 1)), Math.round((i * (bilgi - 1)) / (k - 1))]);
};
export const gercekBasamak = (n, { olgular }) => {
  const yeri = new Map(dagilim(n, olgular.length));
  const sahneler = Array.from({ length: n }, (_, i) => `${i + 1}. sahne: ${yeri.has(i) ? `${yeri.get(i) + 1}. bilgi` : "önceki bilginin sürdüğü an"}`);
  return `"basamaklar": tam ${n} öğelik dizi, her öğe en çok 10 kelimelik tek cümle. Bilinenler sahnelere şöyle dağılır: ${sahneler.join("; ")}. Olay başından sonuna sırayla anlatılır: her sahnenin sözü kendi bilgisini söyler, o bilgideki kişi, nesne ve iş sözde geçer. acilis_adaylari da 1. bilgiyi söyler.\n`;
};
const kokler = (x) => new Set((x.toLocaleLowerCase("tr").match(/\p{L}{4,}/gu) || []).map((s) => s.slice(0, 4)));
/** Bilginin sözcüklerinden sözde geçenlerin payı (ek değişir, ilk dört harf kalır). */
const payi = (soz, bilgi) => {
  const [a, b] = [kokler(bilgi), kokler(soz)];
  return [...a].filter((x) => b.has(x)).length / a.size;
};
/**
 * Bilgisini söylemeyen ya da ona sayı, konuşma katan sözün yerine bilginin kendisi okunur: model olayı süslerken köpeğin kaybolduğunu ve eve
 * vardığını söylemeyi unutuyordu. İlk söz konu cümlesini de anlatabilir; olayı kuran ilk ve son sözden beşte iki, ortadakilerden beşte bir istenir.
 */
export const olguyaUydur = (sozler, olay) => {
  const { konu, olgular } = olay;
  const yeri = new Map(dagilim(sozler.length, olgular.length));
  const anlatir = (x, k) => (k === 0 ? Math.max(payi(x, konu), payi(x, olgular[0])) >= 0.4 : payi(x, olgular[k]) >= (k === olgular.length - 1 ? 0.4 : 0.2));
  return sozler.map((x, i) => (yeri.has(i) && (uydurma(x, olay) || !anlatir(x, yeri.get(i))) ? `${olgular[yeri.get(i)]}.` : x));
};
/** Görüntü yönetmenine: görüntü modeli ünlü adı tanıyınca o kişiye benzetmeye çalışır; adı değil çağını bilsin. */
export const gercekGorunum = ({ donem }) => `Bu olay gerçekten yaşandı (${donem}): giysi, araç, alet ve yapılar o döneme aittir; kişinin gerçek adını hiçbir alanda yazma.\n`;
/** Hikâyeyi okuyan editöre: yaşanmış olay "olamaz" sayılmaz, eklenen sayılır. */
export const gercekSorusu = ({ olgular }) =>
  ` (bu olay gerçekten yaşandı; bilinenler şunlardır, onları yazma: ${olgular.join("; ")}. Bunlara uymayan ya da bunlarda olmayan bir olayı, sayıyı ya da konuşmayı gerçek gibi anlatan sahne varsa onu yaz)`;
export const GERCEK_NOTU = "Bu hikâye gerçek bir olaydan esinlendi, görüntüler yapay zekâyla çizildi.";

const SAYI = "(?:bir|iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|yirmi|otuz|kırk|elli|altmış|yetmiş|seksen|doksan|yüz|bin|milyon)";
const OLCU = "(?:yıl|ay|hafta|gün|gece|saat|dakika|saniye|kilometre|metre|mil|kilo|ton|kişi|kez|defa|kere|adım|yaş)";
// "bir gün", "bir kez" sayı değildir; "altı" ancak ölçüsüyle ("altı ay"), "yüz" ve "bin" de öyle sayı sayılır.
const SAYILI = new RegExp(`\\d+|(?<!\\p{L})${SAYI}(?:\\s+${SAYI})*\\s+${OLCU}`, "gu");
/** Metinde olgularda yazmayan sayı ya da tırnaklı söz var mı. */
export const uydurma = (metin, { konu, olgular }) => {
  const bilinen = `${konu} ${olgular.join(" ")}`.toLocaleLowerCase("tr");
  const x = String(metin).toLocaleLowerCase("tr");
  return /["“”«»]/.test(x) || (x.match(SAYILI) || []).some((s) => !/^bir\s/.test(s) && !bilinen.includes(s));
};
