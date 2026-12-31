/**
 * Konunun yazımı: telefonda "cocuk ucurtma ucuruyo" yazılsa da "çocuk uçurtma uçuruyor" anlaşılır.
 * Konuyu tanıyan bütün kurallar (yontem.js, taninan.js, mantik.js) düzgün Türkçe bekler; düzeltilmeyen konuda hepsi susuyordu.
 * Yalnız harf tamamlanır, sözcük değişmez. Hiç Türkçe harf taşımayan konuda çalışır; tek bir "ş" bile varsa yazan klavyesini doğru kullanıyordur.
 */
import { CAGLAR, OZGUN_ADLAR, TANINANLAR } from "./taninan.js";
import { sozlukMetni } from "./yontem.js";
import { DOGA_ANLARI, HAMLELER } from "./konu.js";

const KATLA = { ç: "c", ğ: "g", ı: "i", ö: "o", ş: "s", ü: "u", â: "a", î: "i", û: "u" };
const katla = (x) => x.replace(/[çğıöşüâîû]/g, (h) => KATLA[h]);
const YABANCI = /\b(?:the|an|of|and|is|are|with|for|to|his|her|by|from|at)\b/i;
const SESLI = /[aeıioöuü]/, KALIN = /[aıou]/;
// Konularda en çok geçen, kendi metinlerimizde az ya da başka anlamda geçen sözcükler.
const SIK = "ağaç ağacı ağacın ağaca ağlıyor ağlar ağlayan ağır ağzı aç açıyor açar açan açık açtı altı altın arıyor arı aşçı aşk aşkı aşık ayı ayıyı ayağı babası bağ bağırıyor balığı balıkçı barış basıyor baş başı başına başlıyor bebeği beş bıçak bıçağı bıraktı bırakıyor buğday buluşuyor büyü büyük büyüyor büyücü cadı canlı çağırıyor çakal çalıyor çalar çalan çalışıyor çanta çarpıyor çatı çay çayı çekiyor çevre çığ çığlık çıkar çıkıyor çıkan çıktı çırak çiçek çiçeği çift çiftçi çizgi çizme çoban çocuk çocuğu çocuğa çocuğun çok çöl çölde çöp çorba dağ dağı dağa dağda dağın değil dışarı dişi diş doğa doğru doğuyor doğdu dönüyor döner dönen döndü dört döşek dövüş düğün dükkan dün dünya dünyada dünyanın dürüst düşman düşüyor düşer düşen düştü düşünce eğitim eski eşek eşeği eşi eşya farklı fırın fırtına fil fısıldıyor garip geç geçiyor geçer geçmiş gelecek genç gençler gezegen gider giyiyor göç göğe gökyüzü göl gölde gölge gömlek göz gözü gözleri görür görüyor gören gördü görünmez gösteri götürüyor güç güçlü gül güler gülüyor gün günü günün günde güneş güzel hırsız hız hızlı ıslak ışık ışığı içiyor içer için içinde içinden içine ilaç ilacı ilacını inşaat iş işçi işi kaç kaçıyor kaçar kaçan kaçtı kağıt kahraman kapı kapıyı kapıda kar karı karşı karşılaşıyor kaş kaşık katı kavuşuyor kaybolmuş kayboluyor kayıp kayık kaza kazanıyor kedi kılıç kır kırık kırılıyor kırmızı kış kışın kız kızı kıza kızın kızıl kıyı kıyıda konuşuyor konuşan koş koşuyor koşan kör korkuyor köpek köpeği köprü kötü köy köye köyde köylü kuş kuşu kuşlar kuşun kuyu kuzu küçük kül küre kürek maç maçı maçta mağara mavi mesaj mıknatıs mühendis müzik müzisyen mutlu mutsuz nasıl ninesi oğlan oğlu oğlunu okçu okul on otobüs oyun öfke öğle öğrenci öğreniyor öğretmen öğüten öküz ölü öküzü ömür ön önce önünde öpücük öpüyor ördek örüyor örer örtü ötüyor öykü padişah para parça paylaşıyor pencere peşinde pınar pişiriyor rüya rüyası rüyasında rüzgar saat saati saatini saç saçı sağır satıyor sahil sandık sarı savaş savaşçı seviyor sevgi sınav sıcak sığınak sırt söylüyor söz sözü su suyu süpürge sürüyor sürü sürüsü süt şaşırıyor şaka şapka şarkı şarkıcı şarkısı şato şehir şehri şehirde şeker şey şimşek şişe şişman şoför taş taşı taşa taşıyor taşlar tarih tatlı tavşan temiz terzi top toprak torun tuz tüccar tüfek tül tüy uçak uçağı uçan uçar uçtu uçuyor uçurum uçurtma uğur uyanıyor uyuyor uzay üç üçüncü üzgün üzüm üzülüyor yağ yağmur yağıyor yağmurda yakalıyor yalnız yan yanıyor yangın yapıyor yapar yaprak yaratık yarış yarışı yarışıyor yaş yaşlı yaşlılar yaşıyor yavru yazı yazıyor yemek yeşil yıkılıyor yıkıyor yıl yıldız yıldızı yılan yılbaşı yoğun yorgun yönetmen yük yürüyor yürür yürüyen yüz yüzü yüzük yüzüğü yüzüyor yüzer zengin zıplıyor zürafa oluyor olur olan olmak oldu olunca gol gölü karısı karısına karısını kocası saçını saçları camiye camide simitçi sörfçü balını yarışında tepegöz poseidon istanbul ankara izmir samsun antalya kurt kurdu orman ada adası sis top ne son dondu buz kum un kova dalga alev ateş mum bal bot kürk yunus kaplan sürpriz jimnastikçi heykeltıraş";

let sozluk = null;
const enCok = (x) => [...x].sort((a, b) => b[1] - a[1])[0][0];
/** Kendi metinlerimizdeki sözcükler, harfleri katlanmış hâliyle sıralı; ilk gerektiğinde bir kez kurulur. */
const kur = () => {
  if (sozluk) return sozluk;
  const metin = [sozlukMetni(), CAGLAR.map(([r, g, h]) => `${r.source || r} ${String(g).replace(/"[^"]*"/g, " ")} ${h || ""}`).join(" "), OZGUN_ADLAR(), JSON.stringify(TANINANLAR.map((x) => [x.ad, x.olgular])), JSON.stringify(HAMLELER), DOGA_ANLARI.join(" ")].join(" ");
  const say = new Map(SIK.split(" ").map((w) => [w, 40])), tam = new Map();
  for (const w of metin.toLocaleLowerCase("tr").replace(/\\[a-z](?:\{[^}]*\})?/g, " ").match(/[a-zâçğıîöşüû]{2,}/g) || []) say.set(w, (say.get(w) || 0) + 1);
  for (const [w, n] of say) if (!/[âîû]/.test(w)) { const k = katla(w), x = tam.get(k); if (x) x.set(w, n); else tam.set(k, new Map([[w, n]])); }
  return (sozluk = { tam, sira: [...tam.keys()].sort() });
};
// "yagi..." ile başlayan sözcüklerin gerçek yazılışı: en çok geçen.
const baslangic = (k) => {
  const { tam, sira } = kur();
  let a = 0, b = sira.length;
  while (a < b) { const o = (a + b) >> 1; if (sira[o] < k) a = o + 1; else b = o; }
  const x = new Map();
  for (; a < sira.length && sira[a].startsWith(k); a++) for (const [w, n] of tam.get(sira[a])) x.set(w.slice(0, k.length), (x.get(w.slice(0, k.length)) || 0) + n);
  return x.size ? enCok(x) : "";
};
// Kökten sonra gelen ek ünlü uyumuna uyar: "adam" + "i" "adamı", "yaptig" + "i" "yaptığı".
const ekle = (kok, ek) => {
  let son = [...kok].reverse().find((h) => SESLI.test(h)) || "a", y = kok;
  [...ek].forEach((h, i) => {
    const kin = h === "i" && /[dt][ae]k$/.test(y); // "aynadaki"
    const z = (h === "i" && !kin && KALIN.test(son) && "ı") || (h === "u" && !KALIN.test(son) && "ü") || (h === "g" && SESLI.test(y.at(-1)) && SESLI.test(ek[i + 1] || "") && "ğ") || h;
    if (SESLI.test(z)) son = z;
    y += z;
  });
  return y.replace(/(m[ıiuü])s(?=$|t[ıiuü]|l[ae]r|s[ae])/, "$1ş");
};
const sozcuk = (w) => {
  const x = kur().tam.get(w), turkce = x && [...x].filter(([y]) => y !== w); // Türkçe sözcük "c" ile bitmez: "ilac" "ilaç"tır
  if (x) return turkce.length && (/c$/.test(w) || (x.get(w) || 0) * 3 < Math.max(...x.values())) ? enCok(turkce) : w;
  for (let n = w.length - 1; n >= (w.length > 4 ? 3 : 4); n--) {
    const b = baslangic(w.slice(0, n));
    if (b) return ekle(b, w.slice(n));
  }
  return null;
};
/** "koşuyo", "gidiyolar", "bi adam": konuşma dili yazı diline döner. */
export const konusmaDili = (metin) =>
  String(metin || "")
    .replace(/(?<=\p{L}[ıiuü])yo(?=(?:lar|lardı|du)?(?!\p{L}))/gu, "yor")
    .replace(/(?<=\p{L}[ıiuü])yom(?!\p{L})/gu, "yorum")
    .replace(/(?<!\p{L})(B|b)i(?=\s+\p{Ll}{2,})/gu, "$1ir")
    .replace(/(?<!\p{L})(B|b)i[sş]ey/gu, "$1ir şey")
    .replace(/(?<!\p{L})(H|h)er[sş]ey/gu, "$1er şey")
    .replace(/(?<!\p{L})(Y|y)ada(?=\s)/gu, "$1a da");
/** konusma false: Mert'in kendi cümlesi senariste olduğu gibi gider, yalnız harfleri tamamlanır. Türkçe harfi hiç olmayan konu harfleriyle yazılır; yabancı dildeki ve sözcüklerinin yarısı tanınmayan konu olduğu gibi kalır. */
export const duzgunYaz = (metin, konusma = true) => {
  const duz = konusma ? konusmaDili(metin) : metin;
  if (typeof metin !== "string" || !metin || /[çğışöüâîûÇĞİŞÖÜ]/.test(metin) || YABANCI.test(metin)) return typeof metin === "string" ? duz : metin;
  let bilinen = 0, hepsi = 0;
  const y = duz.replace(/[A-Za-zçğıöşüÇĞİÖŞÜ]+/g, (w) => {
    const k = w.replace(/I/g, "i").toLowerCase(), d = /^[a-z]+$/.test(k) && k.length > 1 ? sozcuk(k) : k;
    hepsi++;
    if (d) bilinen++;
    const s = d || k;
    return s === k && !/I/.test(w) ? w : /^[A-Z]/.test(w) ? s[0].toLocaleUpperCase("tr") + s.slice(1) : s;
  });
  return bilinen * 2 >= hepsi ? y.replace(/(?<!gece\s)(?<=\p{L}\s)yarısı(?=$|\s+(?:yap|izle|kazan|düzenle|başl))/u, "yarışı") : duz; // "araba yarisi" yarıştır, "gece yarisi" yarı
};
/** Kod izi için. */
export const YAZIM_IZI = [String(katla), String(baslangic), String(YABANCI), String(ekle), SIK, String(sozcuk), String(konusmaDili), String(duzgunYaz)].join();
