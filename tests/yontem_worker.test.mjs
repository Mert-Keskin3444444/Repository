// Konudaki yöntem gerçekte nasıl yapılır? 31 Aralık, 94. deneme: "Adam, ince buzdaki köpeğe merdivenin üstünde sürünerek ulaşır" konusunda yazar merdiveni dik sandı.
import assert from "node:assert/strict";
import { test } from "node:test";
import "../video/telegram/cloudflare_worker.js";
import { HAMLELER, sartliIsler, TOHUMLAR } from "../video/telegram/konu.js";
import { GERCEK_OLAYLAR } from "../video/telegram/gercek.js";
import { gercekHayvani, yontemBilgisi } from "../video/telegram/yontem.js";

test("listedeki her şaşırtıcı yöntemin gerçekte nasıl durduğu bilinir; kısalan konuda da tanınır", () => {
  const eksik = HAMLELER.filter((x) => !yontemBilgisi(x));
  assert.deepEqual(eksik, []);
  for (const [konu, soz] of [
    ["Adam, ince buzdaki köpeğe merdivenin üstünde sürünerek ulaşır", /Merdiven dik durmaz/], ["Yaşlı köylü sarığını çözüp kuyudaki torununa sarkıtır", /yukarı, kuyunun dışına çekilir/],
    ["Kadın, kuyunun suyuna yetişmeyen ipi sarığıyla uzatır", /kova suya yetişir/], ["Makinist, kayan vagonu durdurmak için raya kum döker", /önünde değil yanında/],
    ["Arkeolog, dedesi ve köpeği eski kent kapısını omzuyla iter.", /kimse içeride durmaz/], ["Çoban, torunu ve eşeği samanla merdivenden yukarı çıkarır.", /taş basamaklardır/],
    ["Çiftçi, taşan dereyi durdurmak için un çuvallarını üst üste yığar", /alçak bir duvar/], ["Fırıncı sönen fırını kendi sandalyesini kırarak yakar", /yalnız fırının içindedir/],
  ]) assert.match(yontemBilgisi(konu), soz, konu);
});

test("denemenin macera şartındaki on iki işin hepsi tanınır", () => {
  const { isler } = sartliIsler("iki insan ve bir hayvan aynı yerde");
  assert.equal(isler.length, 12);
  for (const x of isler) assert.ok(yontemBilgisi(x), x);
});

test("denemenin duygu ve tarih şartlarındaki işlerin hepsi tanınır; üzüm teknesi kayık değildir", () => {
  for (const sart of ["Kahraman tek bir yetişkin olsun", "Kahraman bir çocuk ya da yaşlı bir insan olsun"]) {
    const { isler } = sartliIsler(sart);
    assert.equal(isler.length, 12);
    for (const x of isler) assert.ok(yontemBilgisi(x), x);
  }
  for (const [konu, soz] of [
    ["75 yaşındaki değirmenci büyük taş teknede üzümü ayağıyla ezer", /kayık değildir/], ["Kadın bahçıvan delinen davula yeni deriyi iki eliyle gererek bağlar", /ancak deri gerildikten sonra/],
    ["Yaşlı kunduracı kopan çocuk ayakkabısını iplikle diker", /kimsenin ayağında değildir/], ["Çoban çocuk fırtınadan önce koyunları ağıla sokar", /tek açıklığı vardır/],
    ["68 yaşındaki çömlekçi kadın sisli kıyıda büyük bir ateş yakıp dönen kayığa yol gösterir", /Ateş kuru kıyıda/],
  ]) assert.match(yontemBilgisi(konu), soz, konu);
  for (const x of [
    "Balıkçı ağını denize atar", "Örümcek ağında düğüm düğüm ip", "Kadın vazoyu masadan düşürür", "Adam sandalyenin üstüne çıkıp deri ceketini asar", "Kuş sepetin üstüne konar", "Kız yeni ayakkabısıyla koşar", "Çocuk uçurtmasını gömleğine sarar", "Davulcu deri ceketiyle sahneye çıkar",
    "Çocuk salıncakta sallanır, dal kırılır", "Çocuk ayaklarıyla çamura basıp güler", "Kurt ağılın çevresinde dolaşır", "Korsan kıyıdaki gemileri ateşe verir", "Kaptan kıyıya bakıp gemisinde ateş yakar", "Kar yolu kapatır, adam küreğe yaslanır",
  ]) assert.equal(yontemBilgisi(x), "", x);
});

test("elle yazılan en olağan kısa konuların işi tanınır, benzer sözlü konular tanınmaz", () => {
  for (const [konu, iz] of [
    ["iki adam dövüşüyor", /kol boyu mesafe/], ["İki güreşçi meydanda güreşiyor", /tek bir tutuş/], ["deprem oluyor", /masanın altına/], ["aslan ceylanı kovalıyor", /^Avcı önce/], ["dinozor çocuğu kovalıyor", /^Kaçan önde/], ["Araba uçurumun kenarında kovalanır", /^Araba her sahnede/],
    ["kırmızı araba yağmurda drift atıyor polis kovalıyor", /^Araba her sahnede/], ["dev dalga şehre çarpıyor", /su kıyıdan geri çekilir/], ["yanardağ patlıyor", /Lav ağır akar/], ["çift yağmurda dans ediyor", /yavaşça döner/], ["çocuk son dakikada gol atıyor", /Tek top/],
    ["bebek ilk adımını atıyor", /bir yaşındadır/], ["pilot fırtınada uçağı indiriyor", /arka tekerlekler/], ["genç kız son treni yakalıyor", /raydan ayrılmaz/], ["süper kahraman uçuyor", /kostümü özgündür/], ["çocuk pastadaki mumları üflüyor", /dik saplıdır/], ["çocuklar kardan adam yapıyor", /kar topudur/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of [
    "kedi ile köpek kavga ediyor", "depremden sonra enkazda köpek arar", "lavanta tarlasında bir kız", "karga golf sahasında", "at arabası yarışı", "çocuk oyuncak arabasını yarıştırır",
    "çocuk kâğıttan uçak yapıp pistte uçurur", "fırıncı pastayı vitrine koyar", "kurtarılan tavşan yakalanır", "Arılar dans ediyor",
  ]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("aynı eşyanın geçtiği başka işe yöntem yazılmaz", () => {
  for (const x of [
    "Kadın buz tutan merdivenden dikkatle iner", "Adam merdivenle çatıya çıkıp buz sarkıtlarını kırar", "Balıkçı çizmesiyle sandala biner", "Çoban, buz tutan gölde sürünün peşinden koşar", "Oduncu kütükleri arabaya taşır", "Çocuk atın gözlerine bakıp korkusunu yener",
    "Demir kapılı tekne iskeleye yanaşır", "Tekne açık denizde fırtınaya yakalanır, kaptan kıyıya döner", "Kaptan dümen odasının kapısını açar", "Uçurtma uçurumdan düşer, çocuk onu yakalar", "Baba salıncağın ipini ağaca bağlar",
    "Siyah atın yanında yangından kaçar", "Kadın kapıyı omzuyla iterek kapalı tutar", "Fırıncı sandalyede uyuyakalır", "Tilki avcının ceketini kaçırır", "Kedi halının üstünde uyur", "Eşek saman çuvallarını taşır",
    "Yılkı atının kuyruğunu tarar", "Kadın tekneye demir almak için tersaneye gider", "Karanlıkta koyunlar merdivenden iner", "Bir adam atını ağaca bağlar ve ateş yakar", "Küpeştenin kenarında dönen martı", "", undefined, null,
    // Denetimin sekiz konusu
    "Adam kapısını omzundaki çocukla geçip eve girer", "Denizci yelkeni indirip battaniyeye sarınarak uyur", "Çocuk mumun alevine eğilip dileğini tutar", "Bedevi devesinin arkasında su kabını taşır", "Balıkçı kayığındaki balıkları martılara atar",
    "Usta ağaçtan kaşık oyarken çırağı eşeğe ipi bağlar ve yükü çeker", "Fırıncının dükkânında sandalye kırılır", "Çocuk uçurtmasının ipini uçurumun kenarında bırakır",
    // Aynı gözle bakılan ötekiler
    "Adam çorabını çizmesine sokar", "Köylü atına un çuvallarını bağlar", "Tilki karın içindeki oyuktan çıkar", "Kadın közü toprağa gömüp üstünde çay demler", "Süvari atın üstünde gözlerini kapatır",
    "Tayfa teknedeki delikten çıkan fareyi bezle yakalar", "Kaptan demiri toplayıp rüzgârsız denizde uyur", "İşçi kıyıdaki fıçının ipini çözer", "Hamal çuvalıyla derenin kenarında durur", "Kadın kuyunun suyuna bakıp sarığını düzeltir", "Kuyudaki kovanın ipi kopar",
    "Vagondan kum boşaltan işçi yorulur", "Kaçakçı arabaya taş doldurup uçurumdan yuvarlar", "Fırtına ağacı devirir, köprü yıkılır", "Dağcı ipi ağaca bağlayıp uçurumdan iner",
    "Kedi ağaçtaki kuşa bakar, altında halı serilidir", "Tüccar eşeğe yüklediği kilimleri merdivenden indirir", "Balıkçı kayığın çatlağına bakıp ipi toplar",
  ]) assert.equal(yontemBilgisi(x), "", x);
  // Uzun ve boşluklu konuda kilitlenmez.
  const bas = Date.now();
  for (const x of ["taş ".repeat(4000), " ".repeat(20000), `kütük ${"a".repeat(20000)}`, "ip kıyı ".repeat(3000)]) yontemBilgisi(x);
  assert.ok(Date.now() - bas < 500);
});

test("havası olmayan yerin doğrusu bilinir, Mars tanrısı ve Ay'a bakan kurt onu almaz", () => {
  for (const x of ["Astronot Mars'ta köpek buluyor", "Mars yüzeyinde fidan büyüten kadın", "Ay'da kaybolan robot evine döner", "Uzay boşluğunda süzülen astronot halata tutunur"]) assert.match(yontemBilgisi(x), /başlık dışarıda hiç açılmaz/, x);
  for (const x of ["Mars tanrısı kalkanını kaldırır", "Ay'a bakan kurt ulur", "Marş söyleyen çocuk", "Astronot Mars'ta kaskını çıkarıp nefes alır"]) assert.equal(yontemBilgisi(x), "", x);
});

test("gündelik işlerin bedeni tanınır: çalgı, bisiklet, yüzme, kavuşma, yemek; benzer sözler tanınmaz", () => {
  for (const [konu, iz] of [
    ["genç kız piyano çalıyor", /tuşların üstünde/], ["sokakta keman çalan adam", /sol omuzla çenenin/], ["dede bağlama çalıyor", /kucağa yatık/], ["çoban kaval çalıyor", /aşağı doğru eğik/], ["kız flüt çalıyor", /yere yatay/], ["çocuk bisiklet sürüyor", /gidonda/],
    ["adam motosikletle kaçıyor", /kasklıdır/], ["kayakçı dağdan iniyor", /yokuş aşağı/], ["kız denizde yüzüyor", /yüzüstü ve yatay/], ["çocuk gölde boğuluyor babası kurtarıyor", /can simidi/], ["çocuk ağaca tırmanıyor", /gövdeye dönüktür/], ["yılan deliğe giriyor", /bacağı yoktur/],
    ["asker annesine kavuşuyor", /üç adımda/], ["ambulans trafikte kalıyor", /yol açar/], ["dede torunuyla balık tutuyor", /^Olta iki elle/], ["Kadın basketbolcu son saniyede sayı atıyor", /çembere yukarıdan/], ["adam pizza yiyor", /ağzı kapalı çiğner/], ["ressam tablo çiziyor", /fırçayı kalem gibi/], ["kız trambolinde zıplıyor", /dizlerini büker/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of ["hırsız piyanoyu çalıyor", "piyano ustası piyanoyu onarıyor", "adam neyi çalıyor", "bisikleti kayboluyor", "ördek yüzüyor", "kayık gölde yüzüyor", "kedi ağaca tırmanıyor", "dev yılan köye giriyor", "yılan balığı ıslak çimende", "özgürlüğüne kavuşan aslan", "sahibine kavuşan köpek", "hayaline kavuşan kız", "kurt kuzuyu yemek istiyor", "kadın yemek yapıyor", "kedi zıplıyor", "top zıplıyor", "ayı balık tutuyor", "çalıların arasında bağlama bulan çocuk", "fok çok yemek yiyor", "maymun bisiklet sürüyor", "öfkeden boğulan adam", "duvara resim çizen çocuk", "yüzü gülen kadın", "yüzünü yıkayan çocuk", "saz benizli çocuk çalışıyor", "sepete basket atan çocuk", "ekmek bıçağı", "resmi araba duruyor", "hazineye kavuşan korsan"]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("on iki sözcüğe kadar olan kısa konularda felaketin, mesleğin, hayvanın işi bellidir; uzun konu kendi ayrıntısıyla kalır", () => {
  for (const [konu, iz] of [
    ["gemi batıyor", /güverte eğiktir/], ["itfaiyeci yangından çocuğu kurtarıyor", /battaniyeye sarıp/], ["at yarışı", /tek jokey/], ["sel arabayı sürüklüyor", /hep aynı yöne akar/], ["çığ düşüyor", /yana kaçar/], ["çocuk kuyuya düşüyor", /taş örme dar/], ["adam buza düşüyor", /yüzüstü uzanıp/],
    ["uçak düşüyor", /herkes sağ çıkar/], ["bina çöküyor", /kimsenin bedeni gösterilmez/], ["yıldırım ağaca düşüyor", /kimseye çarpmaz/], ["adam köprüden atlıyor", /kendine zarar vermek değildir/], ["köpekbalığı sörfçüye saldırıyor", /ısırmaz/], ["ayı kampa giriyor", /Yara ve kan yoktur/],
    ["doktor ameliyat yapıyor", /organ gösterilmez/], ["hırsız banka soyuyor", /silah ve yaralanan/], ["berber saç kesiyor", /kısalır, hiç uzamaz/], ["kız ata biniyor", /sol ayağını üzengiye/], ["okçu hedefi vuruyor", /insan ve hayvan değildir/], ["örümcek ağ örüyor", /sekiz bacağı/], ["arı bal yapıyor", /altı bacağı/],
    ["arıcı balını topluyor", /yüzü tüllü/], ["kelebek kozadan çıkıyor", /ondan sonra uçar/], ["dokumacı kuş yuvasını gagasıyla örer", /çanak biçimlidir/], ["köpek sahibini kurtarıyor", /köpek gibi yapar/], ["baba oğluna bisiklet öğretiyor", /selenin arkasında/], ["adam telefonla konuşuyor", /ekranı yanağa/],
    ["kadın hamur açıyor", /Oklava/], ["kız yağmurda ağlıyor", /hâlâ ıslaktır/], ["robot şehri yıkıyor", /ezilen kimse yoktur/], ["ejderha köyü yakıyor", /dört bacağı, iki kanadı/], ["roket fırlatılıyor", /ağır ağır yükselir/], ["batık gemide hazine arayan dalgıç", /ağzında hava hortumu/], ["dağcı zirveye tırmanıyor", /Üç noktası/], ["çocuk ormanda kayboluyor", /kendi çevresinde/],
    ["zamanda yolculuk yapan çocuk", /tek bir çağdadır/], ["görünmez adam", /yalnız yaptığı görünür/], ["küçülen çocuk", /bir parmak kadardır/], ["konuşan kedi", /kendi ağzıdır/], ["uçan halı ile gezen çocuk", /bağdaş kurar/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of [
    "Gelincik tarlasında kaçan tavşan", "Hırsız karga düğmeyi kaçırır", "oyuncak robot şehir maketini yıkıyor", "köpeği kurtaran çocuk", "batık gemiden çıkan sandık", "eski öğretmen köyüne döner", "kestirme yoldan giden çocuk", "kâğıt uçak düşüyor", "çayırda koşan at", "kahveci dükkânı",
    "buzdolabı kapısı", "masal gibi bir köy", "yaşlı ressam atölyesinde", "okuldan kaçan çocuk", "yaya geçidinde bekleyen dede", "selam veren asker", "baltayı bileyen adam", "muzip çocuk", "ikizkenar üçgen çizen öğrenci",
  ]) assert.equal(yontemBilgisi(konu), "", konu);
  // Uzun yazılan konunun kendi ayrıntısı vardır.
  assert.equal(yontemBilgisi("Orman yangınını durdurmak isteyen yaşlı oduncu kuru dallardan büyük bir ateş yakıp köylüyle birlikte rüzgârın dönmesini bekler"), "");
});

test("altmış kısa konu daha: kaza, zanaat, gök olayı, hayvan; benzer sözlü konular tanınmaz", () => {
  for (const [konu, iz] of [
    ["iki araba çarpışıyor", /sürücü kapıyı kendi açıp çıkar/], ["adam arabayı itiyor", /arka kapağındadır/], ["kadın araba tamir ediyor", /Kaput açık/], ["pilot fırtınada uçuyor", /Uçak parçalanmaz/], ["adam mağarada mahsur kalıyor", /gün ışığı yalnız girişten/],
    ["define arayan adam", /tek bir ahşap sandıktadır/], ["kız kurtla dost oluyor", /birkaç adımla durur/], ["iki geyik dövüşüyor", /boynuzunu tokuşturur/], ["kedi ağaçta mahsur kaldı", /karnının altından/], ["kervan çölde ilerliyor", /tek sıra yürür/],
    ["meteor düşüyor", /tek bir parlak çizgi/], ["adam evlenme teklif ediyor", /tek dizinin üstündedir/], ["sağır kız ilk kez duyuyor", /kulağın arkasında/], ["kız ilk kez deniz görüyor", /ilk dokunuşta/], ["maratonda düşen koşucu", /gergin tek bir şerittir/],
    ["halat çekme yarışı", /tek bir kırmızı bez/], ["kız kardeşini arıyor", /buluştukları sahnede/], ["perili ev", /Sonunda sebebi görünür/], ["ipli kukla oynatan dede", /çapraz tahtaya/], ["cam ustası vazo üflüyor", /demir borunun ucunda/],
    ["halı dokuyan kadın", /alttan yukarı büyür/], ["fırıncı ekmek pişiriyor", /tahta kürekle/], ["Türk kahvesi yapan adam", /bakır cezvede/], ["Kız bağda üzüm toplar", /sepet sahneden sahneye dolar/], ["gökdelen işçileri öğle yemeğinde", /emniyet kemeri/],
    ["graffiti yapan çocuk", /Resim yazısızdır/], ["bilgisayar korsanı bankaya giriyor", /Ekran kameradan yana/], ["robot duygulanıyor", /Gözyaşı yerine/], ["adam klonuyla karşılaşıyor", /giysilerinin rengi ayrıdır/], ["gemi kara deliğe yaklaşıyor", /turuncu, parlak bir halka/],
    ["denizaltı batıyor", /borularla kaplıdır/], ["ıssız adada bir adam", /saçı ve sakalı/], ["nehirde rafting", /can yelekli ve kasklıdır/], ["kutup ayısı ve yavrusu", /penguen yoktur/], ["karga ceviz kırıyor", /sert yola bırakır/], ["sincap fındık saklıyor", /iki ön patisinde/],
    ["kirpi", /Dikenini fırlatmaz/], ["tırtıl kelebeğe dönüşüyor", /baş aşağı asılıdır/], ["tohum ağaca dönüşüyor", /yalnız bitki büyür/], ["Adam çantasını kum fırtınasından korur", /turuncu bir duvar/], ["dolu yağıyor", /yuvarlak buz/], ["ay tutulması", /bakır kırmızısı/],
    ["güneş tutulması", /beyaz bir taç/], ["kuzey ışıkları", /mor perdeler/], ["köpek sahibini bekliyor", /Zaman mevsimden okunur/], ["çocuk sınavı kazanıyor", /kâğıdın arkası/], ["asker evine dönüyor", /çantayı yere bırakınca/], ["saatçi zamanı durduruyor", /asılıdır/],
    ["büyücü iksir yapıyor", /rengi bir kez değişir/], ["ahtapot kavanozu açıyor", /sekiz kolu/], ["balina kayığa yaklaşıyor", /kimseyi yutmaz/], ["fil yavrusunu kurtarıyor", /tek hortumu/], ["goril çocuğu koruyor", /sırtı gümüşidir/], ["gece bekçisi ses duyuyor", /elindeki fenerdir/],
    ["dondurma yiyen çocuk", /Lokma küçüktür/], ["selin sürüklediği arabadan çocuğu kurtarıyor", /hep aynı yöne akar/], ["köpek çocuğu kurtarıyor", /köpek gibi yapar/], ["adam gıcırdayan kapıyı açıyor", /menteşeli yanından/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of [
    "ikiz gezegen", "kadın kazandığı parayı dağıtıyor", "çocuk oyuncak arabayı itiyor", "kadın bebek arabasını itiyor", "çocuk kâğıt uçak yapıyor", "ayıp eden çocuk", "aslanlı kapı", "deveci pehlivan", "meteoroloji uzmanı",
    "evlilik yıldönümü", "deniz adlı kız ilk kez sahneye çıkıyor", "halatı çeken gemici", "kız kedisini arıyor", "camdan bakan kedi", "cama vuran kuş", "halıyı silkeleyen kadın", "ekmek arası köfte", "toplantı", "oyuncaklarını toplayan çocuk", "pamuk prenses",
    "klonlama deneyi", "kara delikanlı", "dağ evinde yaşlı adam", "leylak toplayan kız", "kirpikleri uzun kız", "filizlenen aşk", "dolu bardak", "bardak dolu yağmur suyu", "sevgi dolu yağmurlu gün", "gökkuşağı renkli şemsiye", "köpek kuyruğunun peşinde dönüyor",
    "Selin annesini kurtarıyor", "Köpek kurtaran çocuk", "Kapıyı açan rüzgâr", "Arı kovanı bulan ayı", "Selçuk'ta deve güreşi", "zamanla büyüyen ağaç", "film çeken çocuk", "fildişi kolye", "fil dişi", "gorilla cam", "yunus emre", "yunus okula gidiyor", "hazine bakanı", "aslanlar uyuyor", "iki kedi kavga ediyor", "kedi ağaca tırmanıyor",
  ]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("Rastgele'nin gerçek olaylarında aletin ve kişinin görünüşü bilinir; başka renk, başka kişi söyleyen konu onu almaz", () => {
  // Otuz üç gerçek olayın hiçbirinde görüntü yazarına işin nasıl durduğu yazılmıyordu: "ilk otomobil"in ön camı, balonun sepetinde ateşi olabilirdi.
  for (const [ad, soz] of Object.entries({
    Bobbie: /çoban köpeği/, "Pelorus Jack": /başı küt/, Owney: /Çuvallar/, "Bertha Benz": /ön camı, kapısı, yuvarlak direksiyonu yoktur/, "Cliff Young": /iş tulumu/, Blondin: /sırığı iki eliyle/, "Postacı Cheval": /tek tekerlekli/,
    "Louis Braille": /kabaran noktaların/, Laennec: /düz bir silindirdir/, "Kar Tanesi Bentley": /Siyah kadife/, Moko: /sığ suda/, Tama: /üç renklidir/, Hoover: /Fok tombul/, "Vecihi Hürkuş": /çift kanatlıdır/, "Abebe Bikila": /her sahnede çıplaktır/,
    Togo: /Önde tek köpek/, "Haçiko": /akitadır/, "Cırt cırtın doğuşu": /minicik bir kanca/, "Dashrath Manjhi": /keskiyi kayaya/, "Mary Anning": /kayaya gömülü/, "Alain Bombard": /iki yanı şişkin boru/, Eratosthenes: /gölge kısadır/, "Gertrude Ederle": /kalın yağdan/,
    "Joshua Slocum": /tek direkli/, "Makasçı Jack": /Babun iri/, "Sekiz Numaralı Sınıfın Kedisi": /tekirdir/, "Balondaki koyun": /Ateş yerdedir, balonla uçmaz/, Leeuwenhoek: /pirinç levhadır/, "Maria Sibylla Merian": /kahverengi koza/, "Nansen'in gemisi": /yuvarlak karınlı/,
    "John Harrison": /cep saatidir/, "Fleming'in küflü tabağı": /noktasız temiz bir halka/, "Nek Chand": /tabak kırığıyla/,
  })) {
    const g = GERCEK_OLAYLAR.find((x) => x.ad === ad);
    if (!g) continue; // olayı listenin sahibi çıkardıysa bu sınav susar
    const y = yontemBilgisi(g.konu);
    assert.match(y, soz, g.konu);
    assert.ok(y.length <= 345 && !y.includes('"'), `${ad}: ${y.length}`);
    assert.doesNotMatch(y, /Bobbie|Pelorus|Owney|Benz|Cliff|Blondin|Cheval|Braille|Laennec|Bentley|Moko|Tama(?!m)|Hoover|Hürkuş|Bikila|Togo|Haçiko|Mestral|Manjhi|Anning|Bombard|Eratosthenes|Ederle|Slocum|Leeuwenhoek|Merian|Nansen|Harrison|Fleming|Chand/, `${ad}: gerçek ad kareye gitmez`);
  }
  for (const [konu, soz] of [["Siyah kedi okulun sınıfına giriyor", /tekirdir/], ["Kadın doktor kâğıdı rulo yapıp dinliyor", /Doktor otuzlarında/], ["Beyaz köpek istasyonda sahibini bekliyor", /akitadır/], ["Robot kaptan tarladaki tekneyi onarıyor", /Kaptan ellilerinde/], ["Çiftçi kar altında tarlasına gidiyor", /kadife/], ["Balon patlayınca çocuk ağlıyor", /Balon üç/],
    ["İlk otomobilini alan genç", /tel ispitli/], ["Köpeğiyle kızakta kayan çocuk", /ikişerli köpekler/], ["Fosil bulan küçük kız", /bone/], ["Gemi yapan marangoz saatini kaybediyor", /cep saatidir/], ["Ressam ormanda kızıyla kayboluyor", /Tırtıl/], ["Balıkçı yaralı foku kurtarıyor", /akvaryum/], ["Kedi sınıfa giriyor", /tekirdir/]])
    assert.doesNotMatch(yontemBilgisi(konu), soz, konu);
});

test("kahramanı hayvan olan gerçek olayların adı ve sözü gercek.js ile uyuşur", () => {
  const hayvanli = GERCEK_OLAYLAR.filter((g) => gercekHayvani(g));
  assert.equal(hayvanli.length, 9);
  for (const g of hayvanli) assert.match(g.konu.toLocaleLowerCase("tr"), gercekHayvani(g).iz, g.ad);
  for (const ad of ["Bertha Benz", "Moko", "Makasçı Jack", "Cırt cırtın doğuşu"]) assert.equal(gercekHayvani(GERCEK_OLAYLAR.find((g) => g.ad === ad)), null, ad);
  assert.equal(gercekHayvani(undefined), null);
});

test("Türkiye'nin düğünü, bayramı, oyunu ve zanaatı tanınır, benzer söz tanınmaz", () => {
  for (const [konu, iz] of [
    ["düğünde halay çeken köylüler", /mendil/], ["zeybek oynayan dede", /kartal kanadı/], ["horon tepen gençler", /Kemençeci/], ["cirit atan atlılar", /tahta ciriti/], ["kına gecesinde ağlayan gelin", /kırmızı tül/], ["ebru yapan kadın", /berrak su/], ["mehter takımı yürüyor", /üç adım/], ["sahur davulcusu sokakta", /tokmak/],
    ["iftar sofrasında bekleyen çocuk", /hurma/], ["simit satan çocuk", /başının üstünde/], ["martılara simit atan kız", /vapurun yan korkuluğunda/], ["nalbant ata nal çakıyor", /tırnağın kenarına/], ["bayrak töreni", /beş köşeli yıldız/], ["kurban bayramında kaçan koç", /kan hiç gösterilmez/], ["köy kahvesinde tavla oynayan dedeler", /küçük zarı/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of ["Fareler evde cirit atıyor", "Hamamböceği mutfakta", "Mangalda kül bırakmayan adam", "Can simidi atan denizci", "Beyaz bayrak sallayan asker", "Ebru okula geç kalıyor", "Çinli usta makarna yapıyor", "Kızı tavlayan adam", "Halayık odasında kedi", "Dondurmacı arabası bozuluyor", "Ezan vakti sokakta yürüyen adam", "Bayram tatilinde trafik"]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("her gün seçilen konular: söz kavgası dövüş, bilek güreşi güreş sanılmaz; benzer söz tanınmaz", () => {
  for (const [konu, iz] of [
    ["bilek güreşi yapan dede", /dirsekleri masaya/], ["kayınvalide gelin kavgası", /kimse kimseye vurmaz/], ["iki kardeş boks yapıyor", /Dövüşenler/], ["ayda yürüyen astronot", /simsiyah/], ["buz tutmuş gölde kayan çocuk", /çelik ağız/], ["tel üstünde yürüyen cambaz", /denge sırığını/], ["körün rehber köpeği", /tutamağı/], ["işaret diliyle anlaşan çift", /iki elle/],
    ["tırtıl kelebek oluyor", /krizalit/], ["yağmur damlasının yolculuğu", /küre/], ["kan hücresinin yolculuğu", /yastıkçık/], ["trafik polisi ve ördekler", /tek sıra yavrular/], ["aynadaki yansıma gülümsüyor", /omzunun arkasından/], ["yıldız kayarken dilek", /ince, beyaz/], ["depremde enkazdan çıkan bebek", /battaniye/], ["selde çatıda bekleyen aile", /kiremitli/],
    ["adalet dağıtan hakim", /tokmak kullanmaz/], ["kaplumbağa yarışı", /çizginin arkasında/], ["zengin adam fakir kılığında", /yalnız giysisi/], ["konuşan ağaç", /yürümez/], ["hapishaneden kaçan mahkum", /projektör/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of ["ayda bir kez açan çiçek", "yıldız kayboluyor", "hakim olamadığı öfkesi", "dişi kedi mikrop kapıyor", "kelebek toka takan kız", "kopya anahtar yapan çilingir", "polis hırsızı durduruyor", "sel gibi akan kalabalık", "deniz feneri maketi yapan çocuk"]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("spor, yemek, hayvan, meslek ve oyun konularının işi tanınır; adı geçen eşyanın başka işi tanınmaz", () => {
  for (const [konu, iz] of [
    ["penaltı kaçıran futbolcu", /kireç nokta/], ["tenis maçı", /ağın iki yanında/], ["voleybol maçı son sayı", /fileyi/], ["jimnastikçi kız dengesini kaybediyor", /minder/], ["halterci ağırlığı kaldırıyor", /iki ucundaki/], ["golf topu göle düşüyor", /ceviz/], ["yüzme yarışında geride kalan çocuk", /kulvar/], ["bisiklet yarışında zinciri kopan çocuk", /pedal boşa/],
    ["pizzacı hamuru havaya atıyor", /yumruğun sırtında/], ["pamuk şekerci", /pembe/], ["dev pasta yapan aşçı", /düz katlar/], ["acı biber yeme yarışması", /alev ve duman çıkmaz/], ["yumurtadan çıkan civciv", /ıslak/], ["inek doğum yapıyor", /Doğum anı gösterilmez/], ["yarasa mağarada", /baş aşağı/], ["kaz sürüsü göçü", /geniş bir V/],
    ["helikopter kurtarması", /çelik halat/], ["berber koltuğunda", /ustura/], ["çiftçi traktörle tarla sürüyor", /sabanın/], ["saklambaç oynayan çocuklar", /ebeye görünmez/], ["uçurtma uçuran çocuk", /baklava/], ["salıncakta sallanan kız", /dizleri bükülür/], ["kumdan kale yapan çocuk", /hendek/], ["şişedeki mektup", /mantar/],
    ["uykusunda yürüyen adam", /kollarını öne uzatmaz/], ["rüyasında uçan çocuk", /kanadı yoktur/], ["ejderha yumurtası", /karpuz/], ["taksici ve gizemli yolcu", /dikiz aynasında/], ["tilki ile karga", /peynir/], ["aslan ile fare", /ağın içinde/], ["ağustos böceği ile karınca", /tane yığını/], ["gemi buzdağına çarpıyor", /filikalar/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of ["tenis topu yutan köpek", "pasta çalan fare", "makarna hamuru", "yumurta kıran aşçı", "sağ kolu kırılan adam", "sağanak yağmurda inek", "şişe toplayan çocuk", "golf arabası", "ejderha meyvesi", "karga ile kartal", "uçakta unutulan bavul", "kaptan olan çocuk takım kuruyor"]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("Türkiye'de ev, sokak ve çarşı işleri tanınır; aynı sözün başka anlamı tanınmaz", () => {
  for (const [konu, iz] of [
    ["kız isteme gecesi", /damat adayı/], ["döner kesen usta", /koni/], ["kestane satan adam", /kâğıt külah/], ["soba yakan nine", /dökme demir/], ["bakkal amca veresiye defteri", /terazi/], ["kolonya ikram eden kız", /iki avucunu/], ["marangoz", /talaş/], ["kaynakçı", /koyu camlı maske/], ["elektrikçi direkte", /geniş kayış/], ["çiğ köfte yoğuran adam", /bakır tepsi/],
    ["yayık ayranı", /tereyağı/], ["hacca giden dede", /Kutsal yapı/], ["23 nisan çocuk bayramı", /okul bahçesi/], ["anneler günü sürprizi", /arkasında/], ["minibüste para uzatan adam", /elden ele/], ["elektrikler kesiliyor", /ay ışığında/], ["araba iten adamlar", /bagaj kapağında/], ["saat tamircisi", /cımbız/], ["çöpçü altın buluyor", /süpürge/],
    ["terlik fırlatan anne", /kimseye değmez/], ["istanbulda kar yağıyor", /minare/], ["kör bıçak bileyen usta", /yuvarlak taş/], ["pazarda karpuz satan adam", /branda/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of ["döner merdivende sıkışan adam", "kestane rengi at", "kaynak suyu", "hacı bekir lokumu", "hacıyatmaz", "pazar günü piknik", "elektrikli bisiklet", "araba itfaiyesi", "ressam duvar boyuyor", "pazarlık yapan adam", "terli adam", "demirci çırağı uyuyor"]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("gösteri, yolculuk ve doğadaki iş tanınır; oyuncak balon, salı günü, sandalye tanınmaz", () => {
  for (const [konu, iz] of [
    ["Kapadokya'da balon turu", /hasır sepet/], ["sıcak hava balonu", /hasır sepet/], ["tulum çalan yaylacı", /keçi derisi/], ["semazen dönüyor", /Sağ avuç göğe/], ["kukla ustası", /ince ipler/], ["karagöz oynatan usta", /gerili beyaz bez/], ["jonglör", /Üç top/], ["kuyudan su çeken kız", /çıkrık/], ["değirmende un öğüten adam", /ahşap çark/],
    ["okyanus ortasında sal", /kütük sayısı/], ["iglo yapan adam", /kar blok/], ["kızak çeken köpekler", /ikişerli/], ["deveye binen turist", /arka bacakları/], ["buzda balık tutan dede", /yuvarlak bir delik/], ["altın arayan adam", /sığ tavayı/], ["gizli geçit", /menteşeli/], ["kayıkla nehir geçen köylü", /sırtı dönük/], ["uçak pilotu", /gaz kolunda/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of ["balon patlatan çocuk", "elindeki balonu uçuran kız", "sabun köpüğü", "tulum giyen işçi", "sema isimli kız", "salı günü denizde", "dalışa geçen kartal", "altın bilezik arayan nine", "savaş pilotu", "mum ışığında yemek"]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("botun kendi yazdığı her konunun işi tarif edilir: her olay tek satır bulur, kişi ve yer satırı değiştirmez", () => {
  const satir = (k) => yontemBilgisi(k);
  for (const [kisiler, yerler, olaylar] of TOHUMLAR.slice(0, 1))
    for (const [olay, nerede, ister = 0] of olaylar) {
      const bulunan = new Set();
      for (const y of nerede.split(" ")) for (const [ad, guc, degil = ""] of kisiler) if (guc >= ister && !degil.split(" ").includes(y)) bulunan.add(satir(`${ad} ${yerler[y]} ${olay}.`));
      assert.equal(bulunan.size, 1, `${olay}: ${[...bulunan].map((x) => x.slice(0, 60)).join(" | ")}`);
      assert.ok([...bulunan][0].length > 20, olay);
    }
  // Benzer sözler başka işe gitmez.
  for (const [k, degil] of [["Postacı taş köprüden geçiyor", /çakıl/], ["Balıkçı iskelede buz gibi suya ip atıyor", /yuvarlak bir delik/], ["Kovalara su dolduran çocuk", /kovala/], ["Balonun peşinden koşan makinist", /ray/]]) assert.doesNotMatch(satir(k), degil, k);
});

test("iki yüz kısa konu: gök olayı, spor, zanaat, araç; benzer söz tanınmaz, önceki satırlar önceliklidir", () => {
  for (const [konu, iz] of [
    ["kuyruklu yıldızı gören çoban", /gece boyu aynı yerde/], ["yıldız kayıyor", /bir an süren/], ["kar küresinin içindeki kasaba", /içi su doludur/], ["baraj gölünün altında kalan köy", /minarenin ucu/], ["yağmur duası", /avuç içleri yere/], ["ölü denizde yüzen adam", /batırmaz/], ["radyo tiyatrosunda ses taklidi yapan adam", /ceviz kabuğu/], ["bebek arabası yokuştan kayıyor", /tutamağı/],
    ["bovling oynayan aile", /lobut/], ["bilardo ustası", /beyaz topa/], ["yüksek atlama rekoru", /sırtı aşağıda/], ["sırıkla atlayan kız", /yay gibi eğilip/], ["eskrim finali", /tel maskeli/], ["denizaltı buzları kırıyor", /kubbe gibi/], ["uzay istasyonunda su topu", /havada asılı/], ["heyelan köy yolunu kapatıyor", /yamaç/], ["aslan terbiyecisi", /parmaklıkları/],
    ["kör piyanist", /taburede dik/], ["hattat", /kamış kalemi/], ["matbaada ilk kitap", /harf kalıbını/], ["telgrafçı kız", /manip/], ["diş hekimi çürük dolduruyor", /geriye yatan koltuk/], ["takside unutulan bebek", /tavanında/], ["taksici ve gizemli yolcu", /dikiz aynasında gö/], ["Kadın fidan diker", /toprak topağıyla/], ["Çocuk çukura fidan dikip toprak atar", /toprak topağıyla/], ["yemeği yere düşüren garson", /tek avucunun üstünde/], ["robot süpürge", /yüzü yoktur/],
    ["Asansörde mahsur kalan iki yabancı", /düşmez ve sarkmaz/], ["asansör hızla düşüyor", /saçlar ve askılar yukarı/], ["asansörde tanışan komşular", /boşluk görünmez/], ["atlı karınca", /tahta atlar/], ["snowboard yarışı", /tek geniş tahtaya/], ["yamaç paraşütü", /koşarak havalanır/], ["kovboy düellosu", /yirmi adım arayla/], ["çay demleyen nine", /iki katlıdır/], ["kart numarası yapan sihirbaz", /yelpaze gibi/], ["piramit yapan işçiler", /tahta kızağın/], ["çatıda mahsur kalan kedi", /kiremitlerinde/], ["ağaçta kalan kedi", /dalın üstünde/],
    ["kırık kanatlı martı", /seke seke/], ["geminin dümenini torununa bırakan kaptan", /ağır ağır döner/], ["çello çalan adam", /dizleri arasında/], ["buğday biçen köylü", /orakla/], ["ağaç diken çocuk", /toprak topağıyla/], ["dinozor yumurtası", /kavun iriliğinde/], ["tyrannosaurus koşuyor", /iki parmaklıdır/], ["viking gemisi", /boynuz yoktur/], ["kürek yarışı", /sırtları dönük/], ["dönme dolapta kalan çift", /hep düz sarkar/], ["havuzda nefesini tutan çocuk", /maske ve tüp yoktur/], ["deniz kızı", /bacağı yoktur/], ["yıldızlara bakarak yolunu bulan denizci", /Kutup Yıldızı/],
    ["Adam mumyayı alevlerden kurtarır", /keten şeritlerle/], ["ameliyathane kapısında bekleyen anne", /iki kanatlı kapıya/], ["kalp masajı yapan genç", /dirsekleri dümdüz/], ["boğulan çocuğu kurtaran cankurtaran", /sırtüstü çeker/], ["tırın freni patlıyor", /çakıl dolu/], ["tsunami", /geriye çekilir/], ["horoz dövüşünü ayıran çocuk", /kan yoktur/], ["devekuşu koşuyor", /kuma gömmez/], ["orman yangını", /tepesine tırmanır/], ["çığ altında kalan kayakçı", /gömülenin eldiveni/], ["timsah nehirden çıkıyor", /yalpalayarak/], ["kunduz baraj yapıyor", /kum saati/], ["eşek inat ediyor", /ön ayaklarını ileri/],
    ["keçi uçurumda", /çıkıntıya/], ["heykel canlanıyor", /taş tozu/], ["tablodan çıkan kadın", /yeri boş kalır/], ["ayna kırılıyor", /örümcek ağı/], ["saat duruyor", /iki kolu/], ["mektup yanıyor", /Köşesinden|köşesinden/], ["kale kuşatması", /ağır bir kütük/], ["yeniçeri", /keçe bir başlık/], ["çömlekçi", /başparmakları/], ["çan ustası", /erimiş tunç/], ["çoban köpeği", /geniş yaylar/], ["minyatür çizen nakkaş", /midye/],
    ["kayıp köpeğini arayan çocuk", /boş tasmayı/], ["dedesinin mezarına çiçek bırakan torun", /taşın dibine/], ["trenden inen yaşlı kadın", /yüksek basamaktan/], ["havaalanında vedalaşan çift", /çeneleri/], ["kızının düğününde ağlayan baba", /kırmızı kuşağı/], ["tekerlekli sandalyedeki dansçı", /ayağa kalkmaz/], ["kaybolan cüzdan", /telaşlı/], ["yatağın altındaki canavar", /oyuncak olduğu/], ["ilk kar", /avuç açılır/], ["okulda zorbalık", /ona vurulmaz/],
    ["sihirli lamba", /mavi duman/], ["cadı kazanı", /üç ayaklıdır/], ["süpürgeyle uçan cadı", /iki eli saptadır/], ["kurbağa prens", /kurbağa artık yoktur/], ["hayalet gemi", /kendi kendine/], ["vampir", /ısırma gösterilmez/], ["ip köprü kopuyor", /lif lif/], ["bataklığa batan adam", /beline gelince durur/], ["uçurumun kenarındaki otobüs", /arka tekerlekleri yoldadır/], ["sel sularında araba", /tavana oturur/], ["sis içinde kaybolan kız", /kısa bir koni/], ["su altı şehri", /yosunludur/], ["madenci", /tek lamba/],
    ["kağıttan gemi", /katlama izleri/], ["kağıt gemi yüzüyor", /katlama izleri/], ["konuşan taş plak", /iğneyi/], ["bukalemunun rengi", /iki ayrı yöne/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of ["köyde baraj yapan mühendis", "plaket alan öğrenci", "plaka tanıyan robot", "deniz ölü gibi sakin", "çocuk bilardo topu yutuyor", "toprak kayısı", "taksit ödeyen adam", "otobüs durağında bekleyen kız", "telgraf direğine konan karga", "diş fırçalayan ayı", "kardan heykel yapan çocuk", "piyano taşıyan adamlar", "örümcek kadının evinde", "atın ok gibi koşması", "opera binası önünde kedi", "gelinlik kaçıran kız", "metro inşaatında kedi", "sinema bileti bulan çocuk", "kırık kalp", "dümen suyuna giren gemi", "duvara tırmanan sarmaşık", "arpa tarlası", "dondurma kamyonu", "yumurta kabuğu", "nefret tohumları eken adam", "ağacın altında dikiş diken nine", "kolunu kıran oduncu", "yıldızsız gece", "ninja kaplumbağa", "mamut dişi satan adam", "dinozor oyuncağı", "uzaylı kostümü giyen çocuk", "devamsız öğrenci", "oy pusulası", "nefes kesen yarış", "darta gelen para", "çığlık atan kadın", "fren sesi", "kurtlar vadisi", "timsah çanta", "baykuş gözlü çocuk", "horoz şekeri", "eşek arısı", "keçi sakallı adam", "koyun sürüsü", "heykel çalan hırsız", "kırmızı ayna", "saatlerce duran araba", "altın taç yaprağı", "çömlek kebabı", "çanta ustası", "mancınık gibi fırlayan çocuk", "kayıp eşya bürosu", "garajda bulunan araba", "buluş yapan çocuk", "saçma sapan bir gün", "para sayan adam", "yatağın kenarında oturan dede", "karnaval", "kadın sürücü", "kurbağa adam", "altın balıkçı", "sisli sabah", "sistem hatası", "selin adlı kız", "batak oynayan amcalar", "protez diş", "tekerlekli bavul"]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("günlük hayat ve gelenek konuları: yüz kısa konu tanınır, benzer söz tanınmaz", () => {
  for (const [konu, iz] of [
    ["kaleci", /Eldivenleri iri/], ["kan davası", /beyaz yazma/], ["berdel", /yetişkindir/], ["köyden kente göç", /yatak dengi/], ["gurbetçi", /kollarını açar/], ["gelin kaynana", /örgü yelek/], ["hamam", /göbek taşı/], ["kahvehane", /ince belli/], ["dolmuş", /elden ele/], ["vapur", /tek sarı bacalıdır/], ["yayla", /kısa otlu/], ["hamsi", /halka gibi/], ["fındık", /saçaklı/], ["sahur", /tek lamba/], ["baklava", /altındaki el/], ["kebapçı", /alev yoktur/], ["lahmacun", /tahta kürekle/], ["mantı", /nohut kadar/], ["künefe", /uzun uzun/], ["simitçi", /susam/], ["bozacı", /bakır güğümde/], ["macuncu", /sarmal çizgi/], ["tornacı", /talaş/], ["boyacı", /düz şeritlerle/],
    ["çiftçi", /bir avuç/], ["çoban", /keçe kepenek/], ["kasap", /önlüğü beyazdır/], ["kapıcı", /sepetle/], ["garson bahşişi geri veriyor", /açık avucunda/], ["aşçı", /içe kıvrılıp/], ["şoför uyuyakaldı", /sol ön koltuktadır/], ["pilot", /iki gaz kolundadır/], ["hostes", /dar koridorunda/], ["doktor", /dinleme aleti/], ["avukat", /yüksek kürsüde/], ["balıkçı", /el değiştirerek/], ["zengin kız fakir oğlan", /ayakkabılarından/], ["imam ve papaz", /satranç/], ["efe", /cepken/], ["leyla ile mecnun", /yetişkindir/], ["kerem ile aslı", /yetişkindir/],
    ["telefon bağımlısı genç", /ekranı aşağı/], ["youtuber çocuk", /yuvarlak ışığın/], ["iflas eden dükkan", /kepenk/], ["işten çıkarılan baba", /karton kutuyla/], ["iş görüşmesi", /ucunda dik/], ["üniversite sınavı", /kâğıdına eğilmiştir/], ["çadırda gece", /bütün kumaşı/], ["yaz tatili", /köpüğü/], ["karavanla yolculuk", /tentesi/], ["otostop", /başparmağı yukarıdadır/], ["bisikletle dünya turu", /ağır çantalar/], ["kar fırtınasında mahsur", /yatay savrulur/], ["sel", /kahverengi ve bulanıktır/], ["seller altında kalan köy", /kahverengi ve bulanıktır/], ["yangından kurtulan bebek", /saydam maske/], ["hırsızı yakalayan nine", /donup kalır/], ["kayıp çocuk", /yalnız yetişkinlerin bacakları/], ["katil kim", /Ceset, kan ve silah görünmez/], ["hapisten çıkan adam", /demir kapının/], ["kör adam ve torunu", /baston/], ["kör balıkçı denizi dinliyor", /başı sese döner/], ["kör köpek", /buğulu/], ["koltuk değneği", /ağırlığı eller taşır/], ["üvey anne", /eşiğinde/], ["huzurevi", /bahçe kapısındadır/], ["yaşlı çift", /omuzları değer/], ["boşanma", /gardırop/], ["düğün", /damat koyu takımlıdır/], ["hamile kadın", /Doğum gösterilmez/], ["ilk adım", /iki kolu havada/], ["süt dişi", /Kan yoktur/], ["hayali arkadaş", /boş salıncak/], ["kabus", /birden doğrulur/], ["eski mektuplar", /kurdeleyle/], ["eski radyo", /ahşap gövdeli/], ["antikacı", /tozunu siler/], ["müze gecesi", /el feneri/], ["heykeltıraş", /keskinin başına/], ["ressam ve modeli", /modele benzer/], ["kemancı", /çenenin altındadır/], ["sokak müzisyeni", /bozuk para/], ["opera sanatçısı", /kırmızı kadife/], ["sirk", /kum pist/], ["tiyatro", /ampullü ayna/], ["film seti", /tüylü mikrofon/], ["taşınan aile", /renk izi/], ["patron", /yüksek koltukta/], ["fotoğrafçı", /yüzükoyun/], ["kıyıya vuran balina", /ıslak bez serer/], ["sahilde ölü balina bulan çocuk", /ıslak kumda/], ["Çoban tuz gölünde sürüsünü gezdirir", /keçe kepenek/], ["gitarı çalınan sokak müzisyeni", /bozuk para/], ["çalgıcı sokakta bekler", /bozuk para/], ["hemşirenin düğünü", /damat koyu/], ["dolmuşa binen kedi", /elden ele/], ["çadırda uyuyan aile", /bütün kumaşı/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of ["bardağı dolmuş yaşlı adam", "gözleri dolmuş kız", "kalecik karası", "töreni kaçıran çocuk", "kasap havası", "can simidi", "bozayı", "dava arkadaşları", "diş doktoru", "çoban yıldızı", "yalancı çoban", "futbol takımı kaptanı", "mantık bulmacası", "efsane", "lokman hekim", "macun yiyen çocuk", "imam nikahı", "katilin kurbanı", "çok zengin ama mutsuz adam", "bisikletin selesi", "insan seli", "borcam kırılıyor", "tipik bir sabah", "sirkeci garı", "sirke yapan kadın", "gizli operasyon", "kundakçı ormanı yakıyor", "sokakta çalışan çocuk", "bulut fotoğrafları çeken çocuk", "yeni doğan güneş", "kör kuyu", "işten çıkarken yağmura yakalanan adam", "bağından boşanan at", "vatana ihanet", "kalp hırsızı", "kedi evlat edinen köpek", "aç kalan kedi sandıkta", "patronunu işten kovan işçi", "film çeken çocuk", "sel gibi akan kalabalık", "opera binası önünde kedi", "deniz adlı kız ilk kez sahneye çıkıyor", "efe köye gidiyor", "efe adlı çocuk dağa çıkıyor", "kalemiyle hakkını savunan yazar", "dondurma yemeyi düşünen kedi", "eski bir buluş", "sahilde çöp toplayan çocuk", "turuncu bisiklet", "sırtında taşınan çocuk", "yalnızlığa mahkum adam", "rüya adlı kız", "hayat sınavı", "düğün pastası", "yeni evli çift", "buzdolabı taşınıyor", "yeni doğan panda", "gezgin satıcı"]) assert.equal(yontemBilgisi(konu), "", konu);
  // Daha önceki satırlar önceliklidir.
  for (const [konu, iz] of [["çoban köpeği", /geniş yaylar/], ["fındık yiyen sincap", /ön patisinde/], ["yeni doğan buzağı", /Doğum anı/], ["evlilik teklifi", /tek dizinin/], ["arı kovanı", /Arıcı/], ["balina gemiyi izliyor", /kuyruğu yataydır/], ["kör adam ve köpeği", /Rehber köpek/]]) assert.match(yontemBilgisi(konu), iz, konu);
});

test("ad kökünden sonra yalnız Türkçe ek gelir; özel ad, deyim ve başka anlam satır getirmez", () => {
  for (const konu of ["kurtarma operasyonunda sessizce", "opera gözlüğü", "Taksim meydanı", "kriptolog", "Borçka", "konsolosun çocuğu", "radyoaktif eski şehir", "eşeği aldatan tilki", "eşyalarını aldatarak satan adam", "kazıda altın saçlı bebek", "aynada kırışıklarını gören kadın", "aynaya konan kırlangıç", "odun taşıyan kırmızı kamyon", "çadırda Kuran okuyan dede", "doktora öğrencisi hastanın köyünde", "doktora öğrencisi", "uzay gemisinde suçlu arayan robot", "uzay gemisi dümeninde suçlu arayan robot", "Efe dağda", "Efe köyde", "Selin'in arabası", "Selin arabada", "Durmuş dedenin saati", "Sütçü İmam", "öldü sandığı dedesi", "eve dönen öldü sandığı dedesi", "saat kulesinin önünde duran adam", "saat üçte duran tren", "kalesini savunan mahalle çocuğu", "gazeteci savaşta çocuğu kurtarıyor", "yıllarca üstünde çalıştığı buluş", "yaşlı adam çift sürüyor", "sokakta ekmek çalan çocuk", "sokak sanatçısı duvara resim yapıyor", "sedyeyle taşınan asker", "omuzlarda taşınan şampiyon", "hayata ilk adım", "fırıncının ilk kelimesi", "boşanan nehir", "kör kurşun", "kör talih", "kör talihli adam", "süt dişi düşen yavru köpek", "kedi piyanonun üstünde uyuyor", "ihanet eden kaptan"]) assert.equal(yontemBilgisi(konu), "", konu);
  for (const [konu, iz] of [["operada ilk gece", /kırmızı kadife/], ["taksiciye kalan bebek", /Taksi sarıdır/], ["borçlarını ödeyen baba", /zarflar/], ["duran saat", /sarkacı/], ["saat aniden durdu", /sarkacı/], ["denizaltından çıkan ahtapot", /sekiz kolu/], ["karısını aldatan adam", /yabancı küpe/], ["bebeğin ilk adımı", /bir yaşındadır/], ["sel sularında kalan araba", /yarı batıktır/], ["yatağın altındaki canavar", /yorganı/], ["ameliyathanenin kapısında", /iki kanatlı kapıya/], ["rüyasındaki kapı", /renkten ayrılır/]]) assert.match(yontemBilgisi(konu), iz, konu);
});

test("kırk konu daha: spor, oyun, hayvan, taşıt, gerilim; hassas sahne gösterilmez", () => {
  for (const [konu, iz] of [["karate yapan kız", /düğümü önde/], ["yalan makinesi", /ince iğneler/], ["kaplıca", /beyaz buğu/], ["bağ bozumu", /salkımı avucuna/], ["karpuz tarlası", /avuçla vurur/], ["sandalye kapmaca", /bir eksiktir/], ["tavla", /iki küçük zar/], ["yapboz", /tek boşluk/], ["aşı olan çocuk", /gösterilmez/], ["dilenci", /göz hizasına iner/], ["hayvanat bahçesi", /kimse içeri girmez/], ["sera", /ince demir iskeletli/], ["kelebek", /iki çift kanadı/], ["ipek böceği", /dut yapraklarını/], ["arı", /altıgen/], ["solucan", /halka halka/], ["denizatı", /yosunun sapına/], ["kelaynak", /aşağı kıvrıktır/], ["köstebek", /kürek gibidir/], ["kangal", /siyahtır/], ["midilli", /çocuğun göğsüne/], ["katır", /yoklayarak/], ["kağnı", /som tahtadan/], ["fayton", /körüklü/], ["sokak lambası", /ışık konisi/], ["trafik polisi", /avucu gelen arabaya/], ["trafik sıkışıklığı", /tampon tampona/], ["köprüde intihar etmek isteyen adamı kurtarmak", /atlama, düşme ve yükseklikten bakış gösterilmez/], ["kardan kadın", /renkli eşarp/], ["kızak", /iki ince iz/], ["buz hokeyi", /Disk küçük/], ["şömine", /çapraz konmuş/], ["çatı katı", /tavanı eğiktir/], ["cenaze", /ölen gösterilmez/], ["miras kavgası", /Söz kavgasıdır/], ["aile kavgası", /Söz kavgasıdır/], ["park yeri kavgası", /Söz kavgasıdır/], ["mahalle kavgası", /Dövüşenler/], ["dededen kalan miras", /iki ucundan/], ["kasanın şifresi", /kadranı/], ["ajan", /iki eş çantadan/], ["rehine", /Silah kimseye doğrultulmaz/], ["grev", /tezgâhın önünde/], ["muhtar", /ceketi eski/], ["seçim sandığı", /tek bir sandık/], ["kral ve soytarı", /küçük ziller/], ["mafya", /farları/]]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of ["kelebek etkisi", "kelebek toka takan kız", "zor seçim", "meslek seçimi", "kültür mirası", "kangal sucuk", "ayının arısı", "bodrum tatili", "tay dili", "isyankâr genç", "ajanda", "kod yazan çocuk", "şifreli mesaj bulan çocuk", "aşı yapan bahçıvan", "sokak lambasını kıran çocuk", "kozalak toplayan sincap", "iğne oyası", "mantık bulmacası"]) assert.equal(yontemBilgisi(konu), "", konu);
});
test("elli konu daha: berber, spor, gökyüzü, masal yaratığı, meslek; ilgisiz söz almaz", () => {
  for (const [konu, iz] of [["berber", /boynuna bağlı önlükle/], ["spor salonu", /altındaki kayış arkaya akar/], ["yoga", /Hiçbir eklem ters dönmez/], ["golf", /sarkaç gibi/], ["ragbi", /yumurta biçimindedir/], ["masa tenisi", /bir kez sekip/], ["binicilik", /ön bacaklarını karnına toplayıp/], ["gülle atma", /boyna dayalı/], ["engelli koşusu", /adımıyla aşar/], ["jet ski", /su fışkırır/], ["kanyon", /kat kat kızıl kayadan/], ["dağ bisikleti", /pedallar yerle aynı hizada/], ["base jump", /yere paralel/], ["drone", /dönen küçük pervane/], ["uydu", /mavi güneş panelidir/], ["teleskop", /tek gözünü yaklaştırır/], ["ay yürüyüşü", /küçük mavi Dünya/], ["mars", /pas kırmızısı/], ["paralel evren", /TEK şeyle ayrılır/], ["yapay zeka", /kendi bedeni yoktur/], ["Görünmezlik pelerini bulan çocuk", /havada tek başına duran şapka/], ["uçan araba yarışı", /tekerleksizdir/], ["ejderha", /bir başı, iki kanadı/], ["ejderha dansı", /altındaki on kişi/], ["tek boynuzlu at", /düz, burgulu tek boynuz/], ["anka kuşu", /sıcak gri kül/], ["deniz canavarı", /vantuzlu tek kol/], ["canavar", /iri gövde/], ["cüce", /beline gelir/], ["peri", /yusufçuk gibi/], ["melek", /yere değen beyaz tüylü/], ["şeytan", /gölgesinin iki boynuzu/], ["cin", /eşyadan anlaşılır/], ["büyücü çırağı", /asanın ucundan çıkar/], ["sihirli ayna", /cam su gibi/], ["yürüyen ev", /bacası tüter/], ["şeker ülkesi", /yol bisküvi/], ["bulut krallığı", /ayak bileğine kadar/], ["yaşlı şair", /buruşturulmuş kâğıtlar/], ["muhabir", /mikrofonu çenesinin altında/], ["belgeselci", /yüzükoyun uzanmıştır/], ["arkeolog", /fırçayla süpürür/], ["laboratuvar", /tek damla/], ["mucit çocuk", /son vidayı sıkar/], ["yaşlı mimar", /rulo plan/], ["kayıp bavul", /bavullar tek tek akar/], ["otel odası", /küçük zile/], ["çamaşırhane", /yuvarlak camlı/], ["bahar temizliği", /ıslak yer parlar/], ["makyaj", /elmacık kemiğinde/], ["defile", /uzun, dar/], ["tramplen", /bez çukurlaşır/], ["kitap okuyan teyze", /sayfayı köşesinden/], ["kitap okuyan kız", /sayfayı köşesinden/], ["çığır açan bilim insanı", /tek damla/], ["düğün fotoğrafı çeken adam", /Gelinlik/], ["terzihane", /başsız bir prova/], ["robotlar isyan ediyor", /hepsi aynı anda durur/], ["köylü isyanı", /kol koladır/], ["Denizaltından çıkan dev ahtapot", /vantuzlu tek kol/], ["denizaltı buzu kırıp çıkıyor", /buzu alttan/], ["köprüden atlamak isteyen adam", /korkuluğun iç yanında/], ["köprüden atlayan sporcu", /kalın halat/]])
    { const satir = yontemBilgisi(konu); assert.match(satir, iz, konu); assert.ok(satir.length <= 345 && !satir.includes('"'), konu); }
  for (const konu of ["Berberi kadın", "köpek berberi", "Moda sahilinde yürüyen yaşlı adam", "Marsilya'da kaybolan denizci", "trafik kuralına uydu", "uydurduğu yalan", "Melek adlı kız", "Melek nine", "Şeytan Kayalıkları", "perişan adam", "canavar gibi çalışan işçi", "trafik canavarı", "vitrindeki manken", "yazar kasa", "ayı yürüyüşü", "fosil yakıt", "laboratuvardan kaçan maymun", "uzay mühendisi", "yoga yapan keçi", "çamaşır ipinde yürüyen kedi", "ejderha meyvesi", "görünmez kaza", "fotoğrafçı aslanı görüyor", "polo tişört", "Golf marka araba", "Kanarya adaları", "Trenin son yolculuğu", "Köprüden atlama festivali", "Rehineci dükkanı", "Golf stream", "Elfida", "Casus yazılım", "Mars çikolatası", "Sera etkisi", "Unicornlu pijama", "Uydu şehir", "Şeytan taşlama", "İğne olmak istemeyen kedi", "Protesto eden köpek"]) assert.equal(yontemBilgisi(konu), "", konu);
});
test("yüz yirmi konu daha: okul, iş, ev, mutfak, yer, şehir, gezegen; ilgisiz söz almaz", () => {
  for (const [konu, iz] of [["dişini kaybeden çocuk", /pirinç tanesi/], ["sevgililer günü", /tek kırmızı gül/], ["kar tatili", /iki avuç arasında/], ["izci", /aynı renk fular/], ["okul gezisi", /ikişerli sıra/], ["veli toplantısı", /küçük sıralarına/], ["kantin sırası", /göğüs altında düz/], ["bilim fuarı", /köpük yanlarından/], ["sahneye ilk kez çıkan kız", /tek ışığın altındadır/], ["okul müsameresi", /Dekor kartondandır/], ["kayıp ödev", /ters çevirir/], ["yatılı okul", /demir ranzalar/], ["mezun olan yaşlı adam", /tek püskül/], ["kovulan işçi", /karton kutu/], ["emeklilik", /iki sıra olmuş alkışlar/], ["gece vardiyası", /tek masa lambası/], ["kargocu", /dirseğiyle zile/], ["bulaşıkçı", /tabak kulesi/], ["çaycı", /tavşan kanı/], ["çiçekçi", /makasla eğik/], ["ekmek", /elastiktir/], ["cerrah", /hiçbir şeye değmez/], ["acil servis", /çift kanatlı kapı/], ["kan bağışı", /yumuşak topu/], ["üçüzler", /dördüncü ya da ikiz/], ["kreş", /alçak masa/], ["dede ile torun", /El elin üstüne/], ["ilk öpücük", /Çift yetişkindir/], ["nişan", /kırmızı kurdeleyle/], ["damat", /yakasında tek çiçek/], ["komşu", /ev terliği/], ["kiracı", /Kimse kimseye dokunmaz/], ["ev tadilatı", /uzun saplı ruloyu/], ["su kesintisi", /hava öksürür/], ["elektrikçi", /önce şalteri/], ["turşu", /ters çevrilip/], ["döner", /yukarıdan aşağı/], ["kahvaltı", /iki katlı çaydanlık/],
    ["Işıklar sönünce parlayan köy", /yerden aydınlanır/], ["yüzen şehir", /tahta sallarda/], ["uçan ada", /sivrilen çıplak kaya/], ["hayalet kasaba", /tek sıra iz/], ["terk edilmiş hastane", /tozunu siler/], ["kayıp şehir", /düz kesilmiş tek taş/], ["karlar altında kalan köy", /saçaktan buz/], ["görünmez köy", /beyaz bir deniz/], ["zamanda donmuş kasaba", /Yalnız kahraman kıpırdar/], ["çöldeki vaha", /hurma ağacı/], ["buzdan saray", /yarı saydam/], ["ağaç ev", /ip merdivenle/], ["deniz feneri", /sarmal merdiven/], ["tünelden çıkan tren", /beyaz bir ışık/], ["rengini kaybeden şehir", /grinin tonlarıdır/], ["minyatür şehir", /kibrit kutusu/], ["yasak orman", /alçak sis/], ["Solucan deliği", /saydam bir küredir/], ["mağara", /yerden dikit/], ["buzul", /suyun altındadır/], ["hapishane", /çentikleri/], ["değirmen", /üstteki döner/], ["Kapadokya", /koyu taştan şapka/], ["peri bacaları", /koyu taştan şapka/], ["Pamukkale", /kenarı kıvrımlı sığ/], ["Kız Kulesi", /küçük kayalığın üstünde/], ["Venedik", /tek uzun kürekle/], ["Paris'te aşk", /demir balkonlu/], ["İstanbul'u seven martı", /iki uçlu beyaz vapur/], ["Everest'e tırmanan dede", /aynı ipe bağlı/], ["Amazon'da kaybolan pilot", /kahverengi ve ağırdır/], ["yanardağ", /bal gibi ağır/], ["gelgit", /yan yatmış tekneler/], ["tutulma", /ince beyaz taç/], ["Satürn", /ince ve geniş halkalar/], ["cüce gezegen Plüton", /kalp biçimli/], ["dünya", /mavi bir küredir/]])
    { const satir = yontemBilgisi(konu); assert.match(satir, iz, konu); assert.ok(satir.length <= 345 && !satir.includes('"'), konu); }
  for (const konu of ["kiralık katil", "kiraz ağacı", "yüzü turşu gibi", "okuldan kovulan çocuk", "evine döner", "nişancı asker", "gelincik", "gelinen nokta", "damatlık", "kreşendo", "emekli öğretmen", "bakıcı robot", "çaylak pilot", "sigorta şirketi", "yüz boyama", "yeni evli çift", "fildişi kolye", "bulaşık makinesi", "yüzen adam", "uçan ev hanımı", "gizli şehir ajanı", "Gizem", "mağara resmi", "İstanbul'un fethi", "1453 İstanbul", "Fransız Devrimi Paris", "Amazon kadınları", "Jüpiter tapınağı", "Venüs heykeli", "güneş gözlüğü", "Dünya Kupası", "meydan okuma", "adam ve ada", "yalnızlığa mahkum adam", "parkta oynayan çocuklar"]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("tek başına söylenen hayvan ve tarih konusu: hayvan kendi yürüyüşüyle, çağ kendi giysisiyle tanınır", () => {
  for (const [konu, iz] of [
    ["kedi", /ayaklarının üstüne iner/], ["minicik kedi yavrusu", /ayaklarının üstüne iner/], ["komşunun kedisi", /patisiyle iter/], ["berberin kedisi", /patisiyle iter/], ["evsiz kedi", /patisiyle iter/], ["hamile kedi", /patisiyle iter/], ["bekçi köpeği", /kuyruk sallar/], ["aslan", /Yele yalnız erkek/], ["kar leoparı", /Dalın üstüne/], ["kaplan", /Yelesi yoktur/], ["çita", /siyah bir çizgi/], ["yalnız kurt", /tek sıra/],
    ["tilki", /burun üstü kara dalar/], ["kahverengi ayı", /düztaban/], ["geyik", /her sahnede aynı sayıda/], ["sincap", /yerini unutur/], ["beyaz tavşan", /zikzak/], ["fare", /onun boyuna iner/], ["sütçü inek", /Geviş/], ["kara koyun", /öndekinin ardından/], ["kahverengi at", /Dört bacağı da sayılır/], ["Muhtarın eşeği", /ön ayaklarını diker/], ["boğa", /toprağı eşer/], ["keçi", /iki parmak çıkıntıya/], ["deve", /Hörgüç sayısı/], ["su aygırı", /insan ve kayık durmaz/],
    ["zebra", /başını birbirinin sırtına/], ["şempanze", /Kuyruğu yoktur/], ["panda", /bambuyu/], ["kanguru", /karnındaki keseden/], ["koala", /Okaliptüs/], ["iguana", /güneşlenir/], ["yaşlı kaplumbağa", /kabuğuna çeker/], ["yunus", /yay çizerek/], ["denizanası", /Saydam bir çandır/], ["yengeç", /yan yan yürür/], ["vatoz", /uçurtma gibidir/], ["somon", /akıntıya karşı/], ["balon balığı", /göz kapağı yoktur/], ["papağan balığı", /göz kapağı yoktur/], ["Soytarı balığı", /göz kapağı yoktur/], ["fenomen balık", /göz kapağı yoktur/], ["kartal", /parmak gibi ayrılır/],
    ["hırsız karga", /tek gözüyle bakar/], ["taklacı güvercin", /başı ileri geri/], ["martı", /simidi havada/], ["tavus kuşu", /göz desenleri/], ["flamingo", /tek ayak üstünde/], ["kırlangıç", /topak topak/], ["ördek", /tek sıra yüzer/], ["horoz", /kanat çırparak öter/], ["salyangoz", /parlak iz/], ["böcek", /onun boyundan görülür/], ["ateş böceği", /kıvılcım ya da alev değildir/], ["porsuk", /siyah beyaz şerit/], ["kunduz", /kum saati/], ["hamam böceği", /terlik gökten inen/],
    ["Çanakkale", /Yıl 1915/], ["Çanakkale'de bir asker", /Yıl 1915/], ["Malazgirt savaşı", /Yıl 1071/], ["Aztekler", /At, demir ve tekerlekli/], ["Jül Sezar", /Suikast gösterilmez/], ["Kara Veba", /kapılar kapalı/], ["Rönesans", /ressam atölyesidir/], ["Nikola Tesla", /bakır sarımlı/], ["Hindenburg", /puro biçimli/], ["Çernobil", /Yıl 1986/], ["Berlin Duvarı", /1989 gecesi/], ["sanayi devrimi", /Elektrik ışığı yoktur/],
    ["ateşin bulunuşu", /mağara ağzında/], ["Barbaros Hayrettin Paşa", /mahmuzludur/], ["Karagöz ile Hacivat", /Beyaz perde arkadan/], ["lale devri", /kaplumbağalar gezer/], ["hat sanatı", /kamış kalem/], ["telkari ustası", /gümüş tel/], ["keçe yapan usta", /yuvarlanır/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of [
    "robot kedi", "oyuncak ayı", "ninja kaplumbağa", "gelincik", "kedi köpek", "Büyük ayı", "tahta at", "sallanan at", "beyaz atlı", "ay ayı", "mayıs ayı", "ramazan ayı", "geçen ayı", "Ali Doğan", "Kaz dağları", "kitap kurdu", "elma kurdu", "yaralı köpek", "uçan at", "konuşan karga", "çöp balığı", "akrep burcu", "yarış atı","kağıt kuş", "su kaplumbağası", "hindi dolması", "tavuk çorbası", "at arabası",
    "Barbaros adlı çocuk", "Barbaros bulvarı", "Çanakkale köprüsü", "Çanakkale seramiği", "sezaryen", "Sezar salata", "Tesla otomobil",
  ]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("sıfat yanındaki yeri anlatır, hayvanın önündeki söz yemek ya da malzeme olamaz (971 denetimi)", () => {
  for (const [konu, iz] of [
    ["parlayan köy", /yumuşak mavi yeşil/], ["Işıklar sönünce parlayan köy", /yumuşak mavi yeşil/], ["uçan küçük ada", /havada kıpırdamadan/], ["terk edilmiş kasaba", /Sokakta kimse yoktur/], ["Terk edilmiş maden kasabası", /Sokakta kimse yoktur/], ["kayıp şehir", /parça parça çıkar/], ["Kayıp İnka şehri", /parça parça çıkar/], ["yasak orman", /gövdeleri kıvrık/], ["yüzen köy", /suyun üstünde/], ["sessiz kasaba", /Sessizlik görüntüden/], ["buzdan saray", /buz blok/],
    ["kartopu savaşı", /portakal kadardır/], ["düşen diş", /altı yedi yaşındadır/], ["Paris", /krem taşlı/], ["Efes", /Mermer yol/], ["ev sahibi", /kapının eşiğinde/],
    ["altın balık", /tül gibidir/], ["terk edilmiş yavru köpek", /kuyruk sallar/], ["küçük kara balık", /göz kapağı yoktur/], ["Ayşe'nin kedisi", /patisiyle iter/], ["yaşlı beyaz at", /Dört bacağı da sayılır/], ["terk edilmiş köpek", /kuyruk sallar/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of [
    "Uçan ördek evde", "Uçan kedi evde", "Terk edilmiş bebek köyde", "Terk edilmiş köpek sokakta", "Boşalan bardak sokakta", "Sessiz çocuk köyde", "Gizli kamera köyde", "Kayıp anne şehirde", "Yasak meyve ormanda", "Büyülü değnek ormanda", "Parlayan ayakkabı ormanda", "Buzdan köpek evde", "Yüzen çocuk adada",
    ...["kızarmış", "ızgara", "fırında", "haşlanmış", "kuru", "tütsülenmiş", "füme"].flatMap((x) => [`${x} tavuk`, `${x} balık`, `${x} hindi`]),
    ...["origami", "kardan", "cam", "gümüş", "demir", "mekanik", "gölge", "hayalet", "balon", "lego", "pelüş", "örgü", "şeker", "çikolata", "kum", "altın"].flatMap((x) => [`${x} köpek`, `${x} at`, `${x} kuş`]), "bilgisayar faresi", "kablosuz fare",
    "Ev sahibi takım", "Ev sahibi maçı kaybetti", "Paris Hilton", "Efes Pilsen", "Çağlayan Adliyesi", "Düşen dişli", "Kartopu çiçeği", "kırmızı panda", "deniz aslanı heykeli", "kutup tilkisi", "kedi köpek kavgası",
  ]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("elle yapılan altmış iş: el, alet ve eşyanın önceki hâli bellidir; başka işe karışmaz (31 Aralık)", () => {
  for (const [konu, iz] of [
    ["Annesinin yarım kalan kazağını ören kadın", /İki şiş/], ["Kazağın ipini söken anne", /yumak büyür/], ["Saksıdaki kuruyan çiçeği yaşatan adam", /Bir anda çiçek açmaz/], ["Kırık vazoyu yapıştıran kadın", /kırık sırasıyla/], ["Kırık fincanı altınla birleştiren usta", /çatlak gizlenmez/], ["Babasının ayakkabısını boyayan genç", /burnu parlar/], ["Ağını onaran balıkçı", /yassı mekiğe/], ["Mektubu yırtıp yeniden birleştiren kadın", /yapboz gibi/],
    ["Duvardaki boy çizgilerini boyamayan baba", /Kapı pervazında/], ["Oğlunun bisikletini onaran baba", /ters çevrilip/], ["Eski saatleri kuran bekçi", /küçük anahtar/], ["Ayakkabı bağını bağlayan baba", /iki kulaklı fiyonk/], ["Düğmeyi diken baba", /iplik çapraz/], ["Kopan tespihi toplayan çocuk", /boncuklar sıçrar/], ["Bastonunu yontan adam", /talaşlar kıvrılıp/], ["Denizde bulduğu şişeyi açan adam", /rulo kâğıt/], ["Uçurtma yapan dede", /haç gibi bağlanır/],
    ["Kafesi açıp kuşu bırakan adam", /kuş hemen çıkmaz/], ["Ekmeğini paylaşan çocuk", /kırık yüzü birbirine uyar/], ["Paslı anahtarı temizleyen adam", /tel fırçayla/], ["Kumbarasını kıran çocuk", /bozuk paralar/], ["Fidanı rüzgârdan koruyan kadın", /diz boyundadır/], ["Kemanını onaran müzisyen", /mengeneyle sıkılır/], ["Kitap onaran ciltçi", /kat yerinden/], ["Çatıyı onaran adam", /Kırık kiremit/], ["Kayığını onaran balıkçı", /zift/], ["Duvar ören usta", /gergin ipin/],
    ["Kızının saçını ören baba", /üç eşit tutama/], ["Gaz lambasını yakan nine", /cam şişesi/], ["Halat bağlayan denizci", /demir babaya/], ["Valizini toplayan kız", /üstüne oturulur/], ["Yarasını saran asker", /Yara gösterilmez/], ["Üstünü örten anne", /ayak ucundan omuza/], ["Elma soyan dede", /tek uzun şerit/], ["Kar küreyen adam", /yan tarafa savrulur/], ["Soğan doğrayan aşçı", /parmak uçları içe/], ["Kapıyı boyayan baba", /Yere gazete/], ["Merdiveni onaran komşu", /testereyle/],
    ["Köpeğini yıkayan çocuk", /silkelenir/], ["Camı silen kadın", /sabunlu bir yay/], ["Hediye paketleyen kız", /fiyonk/], ["Çamaşır asan kadın", /tahta mandal/], ["Yoğurt mayalayan nine", /battaniyeye sarılır/], ["Kırık gözlüğünü onaran adam", /küçücük vida/], ["Kazan kalaylayan usta", /ayna gibi parlar/], ["Robotunu onaran çocuk", /göğüs kapağı/], ["Müzik kutusunu onaran dede", /balerin döner/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  // Aynı sözcükler başka iş anlatıyorsa el işi yazılmaz.
  const elIsi = /^(?:İki şiş|Örgü bir|Susuz|Parçalar beyaz|Ayakkabı bir|Ağ dizlerin|Yırtık|Kapı perv|Bisiklet ters|Duvar saatinin|Bağlayan diz|İğne alttan|İp kopunca|Oyma|Şişe yosunlu|İki ince|Kafesin|Köy ekmeği|Pas turuncu|Seramik|Fidan diz|Ütü mas|Çalgı bezin|Kitap sırt|Merdiven duvara|Tekne kıyıda|Taş ya da|Saç üç|Gaz lambas|Halat kısa|Bavul yat|Yara göst|Uyuyanın|Meyve bıç|Geniş kür|Kırık tahta|Leğen|Hortumun|Islak|Bir kişi çuv|Kutu kâğ|Çömelip|Çapa iki|Balık tez|Süt kay|Cihaz|Robot masada|Müzik kut|Çivinin)/;
  for (const konu of [
    "Paspasın altındaki anahtar", "kâğıt feneri yakan kız", "hakime hanım çiçek suluyor", "Kapıda pasta bekleyen çocuk", "Saat dokuzda tuzak kuran hırsız", "Saatlerce uğraşıp dağı aşan adam", "Dünya Kupası ülkeleri birleştirir", "Mektuplar iki kardeşi birleştirir", "Balıkçı teknesini temizleyen genç", "Kum torbasını yumruklayan boksör", "Kar köyün üstünü örter", "Sis kasabanın üstünü örtüyor", "Meyve bahçesini soyan hırsız", "Hediye dükkânı açan kız", "Fidan rüzgârda koşar",
    "Bahçede kazan kaynatan nine", "Yarasayı temizleyen kız", "Cin şişesini açan çocuk", "Sosyal ağını ören şirket", "Kafes dövüşünü bırakan adam", "İnci annesinden kopar", "Yaşlı kadın bankta oturuyor",
  ]) assert.doesNotMatch(yontemBilgisi(konu), elIsi, konu);
});

test("duygulu konu gözle görülen hareketle anlatılır; aynı sözlü başka konu tanınmaz (31 Aralık)", () => {
  for (const [konu, iz] of [
    ["Yıllardır konuşmadığı kardeşinin kapısını çalan adam", /yumruğu havada/], ["Özür dileyen baba", /göz hizasına iner/], ["Kardeşini affeden abla", /yumruk açılır/], ["Babasının paltosunu giyen çocuk", /üstüne tam olmaz/], ["Annesinin sesini telesekreterde dinleyen kız", /Konuşan kişi görünmez/], ["Torununa ninni söyleyen dede", /ağır ağır iner kalkar/], ["Kızını ilk kez okula bırakan baba", /parmak parmak ayrılır/],
    ["Kayıp köpeğini bulan yaşlı adam", /çamurda pati/], ["Asker oğlunu bekleyen anne", /Silah görünmez/], ["Yağmurda şemsiyesini veren yabancı", /cevap beklemeden/], ["Eski evini son kez gezen kadın", /açık renk izi/], ["Trenin camından el sallayan çocuk", /iki avuç üst üste/], ["Barınaktan köpek sahiplenen çocuk", /başını dizine koyar/], ["Limanda yolcu bekleyen kadın", /insanlar çevresinden akar/], ["Dedesinin madalyasını bulan çocuk", /kurdelesi solmuş/],
    ["İlk maaşıyla annesine hediye alan genç", /avuçta sayılıp/], ["Hafızasını kaybeden nine ve torunu", /Ellerinin işi unutmaz/], ["Köprüde kilit asan çift", /tel korkuluğu/], ["Buzdolabındaki son not", /mıknatısla/], ["Pencereden kar izleyen hasta çocuk", /soluğu camda buğu/], ["Yalan söyleyen çocuk", /kulak kızarır/], ["Mülteci çocuk", /küçük eşyayı hiç bırakmaz/], ["Şehit babası", /Çatışma, kan ve ölüm gösterilmez/], ["Kekeme çocuk sahnede", /onun yerine tamamlamaz/],
    ["İşini kaybeden baba", /Karton kutuda/], ["Annesini yıllar sonra bulan adam", /değişmeyen tek işaret/], ["Boş beşik", /kendi kendine sallanıp/], ["Her gün aynı bankta oturan adam", /yanı boş kalır/], ["Görmeyen kızına renkleri anlatan baba", /avuca konan sıcak taş/], ["Okuma yazma öğrenen nine", /satırın altında/], ["Kaybolan alyans", /Yüzük tektir/], ["Babasıyla ilk balık avı", /yan yana oturur/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  const duygu = /^(?:Aralarındaki|Özür dil|Affeden|Giysi sah|Eski kaset|Söyleyen|Bahçe kap|Arayan önce|Bekleyen her|Veren önce|Oda boş|Garda|Barınakta|Bekleyen hep|Madalya kur|Para az|Unutan|Köprünün tel|Not küçük|Bakan içer|Yalan yüz|Aile yolda|Kayıp, ger|Yatak baş|Sır elle|Cüzdan kal|Konuşma tak|Karton|Yıllar iki|Ev kaba|Eşya eş|Beşik ah|Bank her|Renk dok|İki baş|Yüzük pir|İkisi isk|Hediye sak)/;
  for (const konu of [
    "Barış adlı çocuk", "Şapkasını giyen adam", "Ödevini unutan kız", "Doğum gününü unutan oğul", "Kayıp anahtarı bulan çocuk", "Oyuncak asker dönüyor", "Balkondan el sallayan nine", "Aynı bankaya giren iki hırsız", "Her gün aynı rüyayı gören çocuk", "Köprünün kilit taşı", "Korku tanımayan kız", "Limanda bekleyen gemi", "Eldivenini bırakan kaleci", "Kaybolan şehri bulan kız", "Yıllar sonra bulunan gemi", "Anahtarını kaybeden dede", "Savaş barınağı", "Gazino şarkıcısı",
  ]) assert.doesNotMatch(yontemBilgisi(konu), duygu, konu);
});

test("macera, komedi, masal, tarih ve korku konusu gerçekte göründüğü hâliyle anlatılır, benzer söz almaz", () => {
  for (const [konu, iz] of [["Volkanın kenarında mahsur kalan bilim insanı", /Yanan insan gösterilmez/], ["Uçağın kapısı açılıyor", /tavandan sarı maskeler/], ["Buz kıran gemide yangın", /makine dairesinin/], ["Kaçan aslanı yakalayan bakıcı", /saldırmaz, ürkmüştür/],
    ["Balon ipine takılan çocuk", /Oyuncak balon insan kaldırmaz/], ["Mayın tarlasında yürüyen köpek", /Eğitimli köpek/], ["Gemi enkazında adada yalnız kalan adam", /beyaz kum, birkaç palmiye/], ["Dev dalgadan kaçan balıkçı", /burnunu dalgaya dik/], ["Truva atı", /Tahta at evden yüksek/],
    ["Bilim insanı kutupta mahsur kalıyor", /gökle kar birbirine/], ["Kartal yuvasına tırmanan çocuk", /Yavru alınmaz/], ["Son mermi", /ateşlenmez/], ["Komşusunun kedisini kurtaran çocuk", /dört ayağı bitişik/], ["Tavuk çiftliğinde isyan", /Tavuk uçamaz/], ["Müdürün peruğu uçuyor", /ya baştadır ya yerde/],
    ["Pijamayla toplantıya katılan adam", /altı çizgili pijama/], ["Rüyasını satan çocuk", /kavanozda başka renk/], ["Gölgesini kaybeden adam", /ayağının dibi boş/], ["Yağmur yağmayan köy", /Toprak çatlamış/], ["Sesini kaybeden şarkıcı", /ses çıkmaz/], ["Osmanlı lalesi", /sivri uçludur/],
    ["İlk telefon konuşması", /ekranı yoktur/], ["Titanik'te son gece", /dört bacalı/], ["Ay'a ilk adım", /gök gündüz de kapkaradır/], ["Hitit kralı", /ucu kıvrık asa/], ["Cephane taşıyan kadın", /kundak gibi/], ["Sisli köy", /Sis yerden diz boyu/], ["Kapanmayan dolap", /kendiliğinden geri açılır/], ["Aynadaki yabancı", /Yansıma bir an gecikir/], ["Dedenin robotla imtihanı", /ağzı yoktur/]])
    assert.match(yontemBilgisi(konu), iz, konu);
  for (const [konu, iz] of [["Oyuncak bebek", /cam gözleri/], ["Dolaptaki kedi", /menteşe/], ["Ayı kuyuya düştü", /Yıldız suyun/], ["İlk telefonunu alan çocuk", /ahşap bir kutudur/], ["Çiftlikten kaçan at", /Tavuk/], ["Kapı aralığından bakan çocuk", /ayak gölgesi/], ["aynada kırışıklarını gören kadın", /gecikir/], ["Bodrum'da tatil", /tek ampul/],
    ["Uğursuz sayılan karga", /Tablo/], ["Gölgede uyuyan adam", /ayağının dibi/], ["Kedi ağaçtaki kuşa bakar, altında halı serilidir", /dört ayağı/], ["Titanik filmini izleyen aile", /dört bacalı/], ["Mayına benzeyen mantar", /Tarla sessiz/], ["laboratuvardan kaçan maymun", /taşıma kafesine/], ["Surat asan garson", /Surlar/], ["Sistem mühendisi", /Sis yerden/]])
    assert.doesNotMatch(yontemBilgisi(konu) || "", iz, konu);
});

test("dram, spor ve gelecek konusu gerçekte göründüğü hâliyle anlatılır, benzer söz almaz", () => {
  for (const [konu, iz] of [["Ailesine sürpriz yapan asker", /çanta yere düşer/], ["Terk edilen gelin", /yanındaki yer boştur/], ["Ayakkabısız koşan kız", /Ayak çıplaktır/], ["Annesinin tarifi", /yağ lekeli/], ["Babasının son mektubu", /göğüs cebine/], ["Dedenin bahçesi", /domates sırıkları/], ["Bir bardak su", /ince damlalar/],
    ["Yarım kalan resim", /kurşun kalem çizgisidir/], ["Kar altında doğum", /Doğum gösterilmez/], ["Çöpten çıkan servet", /eldivenlidir/], ["Milyoner garson", /Zenginliği saklıdır/], ["Test edilen damat", /kayınpeder/], ["Son dakika golü", /file arkaya şişer/], ["Havuza düşen telefon", /pirinç kavanozuna/], ["Kazı kazan", /bozuk paranın/],
    ["Siber şehir", /neon ışıklar/], ["Hafızası silinen kadın", /tanımadan bakar/], ["Beyin nakli", /Ameliyat gösterilmez/], ["Gökyüzünde şehir", /bulut denizi/], ["Engelli koşucu", /koşu bıçağıdır/]]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const [konu, iz] of [["Uçan ev hanımı", /bulut denizi/], ["Uçan kedi evde", /bulut denizi/], ["Uçan balonda ev", /bulut denizi/], ["Engelli yarışı", /koşu bıçağı/], ["Engelli koşu yarışı", /koşu bıçağı/], ["Tarifsiz mutluluk", /yağ lekeli/], ["Çay bahçesinde ilk buluşma", /domates/], ["Köyde doğum günü", /Doğum gösterilmez/], ["Son dakika haberi", /file/],
    ["Havuzda telefonla konuşan adam", /pirinç/], ["Anıtkabir ziyareti", /tanımadan/], ["Nakliyeci", /Ameliyat/], ["Nöbet tutan asker", /çanta yere/], ["Zengin mahallede kedi", /Zenginliği/], ["Damat kaçtı", /kayınpeder/]]) assert.doesNotMatch(yontemBilgisi(konu) || "", iz, konu);
});
