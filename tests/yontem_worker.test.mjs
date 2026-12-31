// Konudaki yöntem gerçekte nasıl yapılır? 31 Aralık, 94. deneme: "Adam, ince buzdaki köpeğe merdivenin üstünde sürünerek ulaşır" konusunda yazar merdiveni dik sandı.
import assert from "node:assert/strict";
import { test } from "node:test";
import "../video/telegram/cloudflare_worker.js";
import { HAMLELER, sartliIsler } from "../video/telegram/konu.js";
import { yontemBilgisi } from "../video/telegram/yontem.js";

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
    "Adam menteşeyi yağlar, kapı sessizce açılır", "Çocuk salıncakta sallanır, dal kırılır", "Kadın fidan diker", "Çocuk ayaklarıyla çamura basıp güler", "Kurt ağılın çevresinde dolaşır", "Kız bağda üzüm toplar", "Korsan kıyıdaki gemileri ateşe verir", "Kaptan kıyıya bakıp gemisinde ateş yakar", "Kar yolu kapatır, adam küreğe yaslanır",
  ]) assert.equal(yontemBilgisi(x), "", x);
});

test("elle yazılan en olağan kısa konuların işi tanınır, benzer sözlü konular tanınmaz", () => {
  for (const [konu, iz] of [
    ["iki adam dövüşüyor", /kol boyu mesafe/], ["İki güreşçi meydanda güreşiyor", /tek bir tutuş/], ["deprem oluyor", /masanın altına/], ["aslan ceylanı kovalıyor", /^Avcı önce/], ["dinozor çocuğu kovalıyor", /^Kaçan önde/], ["Araba uçurumun kenarında kovalanır", /^Araba her sahnede/],
    ["kırmızı araba yağmurda drift atıyor polis kovalıyor", /^Araba her sahnede/], ["dev dalga şehre çarpıyor", /su kıyıdan geri çekilir/], ["yanardağ patlıyor", /Lav ağır akar/], ["çift yağmurda dans ediyor", /yavaşça döner/], ["çocuk son dakikada gol atıyor", /Tek top/],
    ["bebek ilk adımını atıyor", /bir yaşındadır/], ["pilot fırtınada uçağı indiriyor", /arka tekerlekler/], ["genç kız son treni yakalıyor", /raydan ayrılmaz/], ["süper kahraman uçuyor", /kostümü özgündür/], ["çocuk pastadaki mumları üflüyor", /dik saplıdır/], ["çocuklar kardan adam yapıyor", /kar topudur/],
  ]) assert.match(yontemBilgisi(konu), iz, konu);
  for (const konu of [
    "iki kardeş kavga edip barışır", "horoz dövüşünü ayıran çocuk", "kedi ile köpek kavga ediyor", "depremden sonra enkazda köpek arar", "lavanta tarlasında bir kız", "kurbağa golf sahasında", "at arabası yarışı", "çocuk oyuncak arabasını yarıştırır", "balıkçı dev dalgada kıyıya kürek çeker",
    "çocuk kâğıttan uçak yapıp pistte uçurur", "emekli boksör torununa çorba pişirir", "fırıncı pastayı vitrine koyar", "kurtarılan tavşan yakalanır", "Volkanın eteğinde üzüm toplayan kadın", "Arılar dans ediyor",
  ]) assert.equal(yontemBilgisi(konu), "", konu);
});

test("aynı eşyanın geçtiği başka işe yöntem yazılmaz", () => {
  for (const x of [
    "Kadın buz tutan merdivenden dikkatle iner", "Adam merdivenle çatıya çıkıp buz sarkıtlarını kırar", "Balıkçı çizmesiyle sandala biner", "Çoban, buz tutan gölde sürünün peşinden koşar", "Oduncu kütükleri arabaya taşır", "Çocuk atın gözlerine bakıp korkusunu yener",
    "Demir kapılı tekne iskeleye yanaşır", "Tekne açık denizde fırtınaya yakalanır, kaptan kıyıya döner", "Kaptan dümen odasının kapısını açar", "Uçurtma uçurumdan düşer, çocuk onu yakalar", "Baba salıncağın ipini ağaca bağlar",
    "Siyah atın yanında yangından kaçar", "Kadın kapıyı omzuyla iterek kapalı tutar", "Adam çantasını kum fırtınasından korur", "Fırıncı sandalyede uyuyakalır", "Tilki avcının ceketini kaçırır", "Kedi halının üstünde uyur", "Eşek saman çuvallarını taşır", "Adam mumyayı alevlerden kurtarır",
    "Yılkı atının kuyruğunu tarar", "Çocuk çukura fidan dikip toprak atar", "Kadın tekneye demir almak için tersaneye gider", "Karanlıkta koyunlar merdivenden iner", "Bir adam atını ağaca bağlar ve ateş yakar", "Küpeştenin kenarında dönen martı", "", undefined, null,
    // Denetimin sekiz konusu
    "Adam kapısını omzundaki çocukla geçip eve girer", "Denizci yelkeni indirip battaniyeye sarınarak uyur", "Çocuk mumun alevine eğilip dileğini tutar", "Bedevi devesinin arkasında su kabını taşır", "Balıkçı kayığındaki balıkları martılara atar",
    "Usta ağaçtan kaşık oyarken çırağı eşeğe ipi bağlar ve yükü çeker", "Fırıncının dükkânında sandalye kırılır", "Çocuk uçurtmasının ipini uçurumun kenarında bırakır",
    // Aynı gözle bakılan ötekiler
    "Adam çorabını çizmesine sokar", "Köylü atına un çuvallarını bağlar", "Tilki karın içindeki oyuktan çıkar", "Kadın közü toprağa gömüp üstünde çay demler", "Köylü yangından kalan siyah toprağa fidan diker", "Süvari atın üstünde gözlerini kapatır",
    "Tayfa teknedeki delikten çıkan fareyi bezle yakalar", "Kaptan demiri toplayıp rüzgârsız denizde uyur", "İşçi kıyıdaki fıçının ipini çözer", "Hamal çuvalıyla derenin kenarında durur", "Kadın kuyunun suyuna bakıp sarığını düzeltir", "Kuyudaki kovanın ipi kopar",
    "Vagondan kum boşaltan işçi yorulur", "Kaçakçı arabaya taş doldurup uçurumdan yuvarlar", "Fırtına ağacı devirir, köprü yıkılır", "Dağcı ipi ağaca bağlayıp uçurumdan iner", "Bedevi devesiyle mağaraya sığınır, dışarıda kum fırtınası vardır", "Çoban tuz gölünde sürüsünü gezdirir",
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
  for (const konu of ["hırsız piyanoyu çalıyor", "gitarı çalınan sokak müzisyeni", "piyano ustası piyanoyu onarıyor", "adam neyi çalıyor", "bisikleti kayboluyor", "bisikletini onaran çocuk", "kağıt gemi yüzüyor", "ördek yüzüyor", "kayık gölde yüzüyor", "kedi ağaca tırmanıyor", "dev yılan köye giriyor", "yılan balığı ıslak çimende", "özgürlüğüne kavuşan aslan", "sahibine kavuşan köpek", "hayaline kavuşan kız", "kurt kuzuyu yemek istiyor", "kadın yemek yapıyor", "aşçı ekmek pişiriyor", "kedi zıplıyor", "top zıplıyor", "ayı balık tutuyor", "çalıların arasında bağlama bulan çocuk", "fok çok yemek yiyor", "maymun bisiklet sürüyor", "öfkeden boğulan adam", "duvara resim çizen çocuk", "yüzü gülen kadın", "yüzünü yıkayan çocuk", "yüzük arayan kadın", "saz benizli çocuk çalışıyor", "sepete basket atan çocuk", "ekmek bıçağı", "yemeği yere düşüren garson", "resmi araba duruyor", "hazineye kavuşan korsan"]) assert.equal(yontemBilgisi(konu), "", konu);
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
    "Gelincik tarlasında kaçan tavşan", "Hırsız karga düğmeyi kaçırır", "oyuncak robot şehir maketini yıkıyor", "köpeği kurtaran çocuk", "batık gemiden çıkan sandık", "eski öğretmen köyüne döner", "minicik kedi yavrusu", "pazarda karpuz satan adam", "hemşire nöbette", "kestirme yoldan giden çocuk", "fil hortumuyla çocuğu ıslatıyor", "kâğıt uçak düşüyor", "çayırda koşan at", "çayı geçen kervan", "kahveci dükkânı",
    "buzdolabı kapısı", "atkı ören nine", "masal gibi bir köy", "yaşlı ressam atölyesinde", "okuldan kaçan çocuk", "yaya geçidinde bekleyen dede", "selam veren asker", "baltayı bileyen adam", "çalgıcı sokakta bekler", "muzip çocuk", "kitap okuyan kız", "ikizkenar üçgen çizen öğrenci",
  ]) assert.equal(yontemBilgisi(konu), "", konu);
  // Uzun yazılan konunun kendi ayrıntısı vardır.
  assert.equal(yontemBilgisi("Orman yangınını durdurmak isteyen yaşlı oduncu kuru dallardan büyük bir ateş yakıp köylüyle birlikte rüzgârın dönmesini bekler"), "");
});
