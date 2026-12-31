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

test("aynı eşyanın geçtiği başka işe yöntem yazılmaz", () => {
  for (const x of [
    "Kadın buz tutan merdivenden dikkatle iner", "Adam merdivenle çatıya çıkıp buz sarkıtlarını kırar", "Balıkçı çizmesiyle sandala biner", "Çoban, buz tutan gölde sürünün peşinden koşar", "Oduncu kütükleri arabaya taşır", "Çocuk atın gözlerine bakıp korkusunu yener",
    "Demir kapılı tekne iskeleye yanaşır", "Tekne açık denizde fırtınaya yakalanır, kaptan kıyıya döner", "Kaptan dümen odasının kapısını açar", "Araba uçurumun kenarında kovalanır", "Uçurtma uçurumdan düşer, çocuk onu yakalar", "Baba salıncağın ipini ağaca bağlar",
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
