/**
 * Konunun yazımı: telefonda "cocuk ucurtma ucuruyo" yazılsa da "çocuk uçurtma uçuruyor" anlaşılır.
 * Konuyu tanıyan bütün kurallar (yontem.js, taninan.js, mantik.js) düzgün Türkçe bekler; düzeltilmeyen konuda hepsi susuyordu.
 * Yalnız harf tamamlanır, sözcük değişmez. Hiç Türkçe harf taşımayan konunun bütünü düzelir; içinde Türkçe harf olan konuda yalnız yazıldığı hâliyle bilinmeyen sözcük tamamlanır.
 */
import { CAGLAR, OZGUN_ADLAR, TANINANLAR } from "./taninan.js";
import { sozlukMetni } from "./yontem.js";
import { DOGA_ANLARI, HAMLELER } from "./konu.js";

const KATLA = { ç: "c", ğ: "g", ı: "i", ö: "o", ş: "s", ü: "u", â: "a", î: "i", û: "u" };
const katla = (x) => x.replace(/[çğıöşüâîû]/g, (h) => KATLA[h]);
// "Her sabah", "yarali at", "is yeri" Türkçedir: "her", "at", "is", "an" tek başına yabancı dil sayılmaz, yanında bir İngilizce söz daha ister (31 Aralık: "karisini kaybeden adam her sabah cay demliyor" düzelmiyordu).
const YABANCI = /\b(?:the|are|with|for|his|from|she|he|was|who|into|on)\b|\b(?:of|and|by|to)\b.*\b(?:an?|of|and|by|to|is|at|her|in)\b|\b(?:an?|is|at|her|in)\b.*\b(?:of|and|by|to)\b/i;
const SESLI = /[aeıioöuü]/, KALIN = /[aıou]/;
// Konularda en çok geçen, kendi metinlerimizde az ya da başka anlamda geçen sözcükler.
const SIK = "harcı harcını harcıyor sakatladı sakatladığı yasası yasasını gönderi gönderisi mekanizması çeviri çevirisi tasarım ciğer ciğeri askıya askısı askısını askısıyla doğ doğdu doğmadı doğuyor doğar ayşe hüseyin ömer özge şule gökhan uğur çiğdem şeyma büşra tuğba hülya özlem yiğit oğuz kürşat şebnem gülşen gülay şükrü süleyman meraklı meraklısı kıs kısılmış kısılan kısık ağaç ağacı ağacın ağaca ağlıyor ağlar ağlayan ağır ağzı aç açıyor açar açan açık açtı altı altın arıyor arı aşçı aşk aşkı aşık ayı ayıyı ayağı babası bağ bağırıyor balığı balıkçı barış basıyor baş başı başına başlıyor bebeği beş bıçak bıçağı bıraktı bırakıyor buğday buluşuyor büyü büyük büyüyor büyücü cadı canlı çağırıyor çakal çalıyor çalar çalan çalışıyor çanta çarpıyor çatı çay çayı çekiyor çevre çığ çığlık çıkar çıkıyor çıkan çıktı çırak çiçek çiçeği çift çiftçi çizgi çizme çoban çocuk çocuğu çocuğa çocuğun çok çöl çölde çöp çorba dağ dağı dağa dağda dağın değil dışarı dişi diş doğa doğru doğuyor doğdu dönüyor döner dönen döndü dört döşek dövüş düğün dükkan dün dünya dünyada dünyanın dürüst düşman düşüyor düşer düşen düştü düşünce eğitim eski eşek eşeği eşi eşya farklı fırın fırtına fil fısıldıyor garip geç geçiyor geçer geçmiş gelecek genç gençler gezegen gider giyiyor göç göğe gökyüzü göl gölde gölge gömlek göz gözü gözleri görür görüyor gören gördü görünmez gösteri götürüyor güç güçlü gül güler gülüyor gün günü günün günde güneş güzel hırsız hız hızlı ıslak ışık ışığı içiyor içer için içinde içinden içine ilaç ilacı ilacını inşaat iş işçi işi kaç kaçıyor kaçar kaçan kaçtı kağıt kahraman kapı kapıyı kapıda kar karı karşı karşılaşıyor kaş kaşık katı kavuşuyor kaybolmuş kayboluyor kayıp kayık kaza kazanıyor kedi kılıç kır kırık kırılıyor kırmızı kış kışın kız kızı kıza kızın kızıl kıyı kıyıda konuşuyor konuşan koş koşuyor koşan kör korkuyor köpek köpeği köprü kötü köy köye köyde köylü kuş kuşu kuşlar kuşun kuyu kuzu küçük kül küre kürek maç maçı maçta mağara mavi mesaj mıknatıs mühendis müzik müzisyen mutlu mutsuz nasıl ninesi oğlan oğlu oğlunu okçu okul on otobüs oyun öfke öğle öğrenci öğreniyor öğretmen öğüten öküz ölü öküzü ömür ön önce önünde öpücük öpüyor ördek örüyor örer örtü ötüyor öykü padişah para parça paylaşıyor pencere peşinde pınar pişiriyor rüya rüyası rüyasında rüzgar saat saati saatini saç saçı sağır satıyor sahil sandık sarı savaş savaşçı seviyor sevgi sınav sıcak sığınak sırt söylüyor söz sözü su suyu süpürge sürüyor sürü sürüsü süt şaşırıyor şaka şapka şarkı şarkıcı şarkısı şato şehir şehri şehirde şeker şey şimşek şişe şişman şoför taş taşı taşa taşıyor taşlar tarih tatlı tavşan temiz terzi top toprak torun tuz tüccar tüfek tül tüy uçak uçağı uçan uçar uçtu uçuyor uçurum uçurtma uğur uyanıyor uyuyor uzay üç üçüncü üzgün üzüm üzülüyor yağ yağmur yağıyor yağmurda yakalıyor yalnız yan yanıyor yangın yapıyor yapar yaprak yaratık yarış yarışı yarışıyor yaş yaşlı yaşlılar yaşıyor yavru yazı yazıyor yemek yeşil yıkılıyor yıkıyor yıl yıldız yıldızı yılan yılbaşı yoğun yorgun yönetmen yük yürüyor yürür yürüyen yüz yüzü yüzük yüzüğü yüzüyor yüzer zengin zıplıyor zürafa oluyor olur olan olmak oldu olunca gol gölü karısı karısına karısını kocası saçını saçları camiye camide simitçi sörfçü balını yarışında tepegöz poseidon istanbul ankara izmir samsun antalya kurt kurdu orman ada adası sis top ne son dondu buz kum un kova dalga alev ateş mum bal bot kürk yunus kaplan sürpriz jimnastikçi heykeltıraş cümle üretim üretiyor süre hazır hazırlıyor özel tüm bütün sınır sınırı şimdi böyle öyle ücret seç seçiyor seçim giriş çıkış görsel bölüm örnek bugün aslında özellik doğal hayır söyle kazanç başlangıç özet türk türkçe türkiye başarı başarılı yapı kısa kısım alıştırma davranış davranıyor görünüş açılış kapanış yanlış geçiş dönüş gidiş çöküş uçuş bakış gerçek gerçekçi yarısı parası başka başkan aşı aşıyor taşın taşıyıcı balıklar arkadaş arkadaşı arkadaşlar kardeş kardeşi kardeşler yıldırım güneşin gökkuşağı karanlık aydınlık sessiz sabır kayınvalide akşam gündüz gecesi sabahçı yarın salı çarşamba perşembe pazartesi ağustos eylül kasım aralık mayıs şubat çayır çimen çınar çam mantar böcek arılar örümcek karınca kaplumbağa kurbağa serçe güvercin tavuğu yılanı balığın katır keçi koyunu köstebek kirpi yarasa baykuş ağaçkakan sığır manda tırtıl solucan yıldızlar gökdelen gökte göktaşı uydu yörünge güneşli bulutlu yağmurlu karlı soğuk ılık sıcağı kırağı çiy şelale ırmak çağlayan bataklık ormanı dağcı tırmanıyor tırmanan tırmanış iniş kayalık uçurumdan mağaranın çukur çamur çamurlu tırmık çapa çekiç çivi tornavida testere pense makası iğne düğme kumaş gömleği eşarp atkı şemsiye gözlük çorap ayakkabı ayakkabıcı kunduracı kuyumcu saatçi demirci dansçı tamirci çöpçü postacı itfaiyeci hemşire öğretim avcı balerin sütçü fırıncı aşçının kapıcı bekçi gardiyan şampiyon şair yazar ressam heykel çömlek çömlekçi halı kilim ebru hattat çini nakış örgü dikiş boncuk küpe bilezik altını gümüş bakır demiri çelik tahta tuğla kiremit çatıda balkon bahçe bahçıvan bahçede çit kapının pencerede asansör merdiveni koridorda oturma yatak yastık yorgan battaniye dolap çekmece ayna ocak soba bacası şömine mangal kömür kibrit çakmak odun külü kıvılcım yakıyor söndürüyor kurtarıyor kurtarır kurtaran saklıyor saklanıyor saklar arıyordu aradı buldu buluyor bulan buluntu kaybetti kaybediyor kaybettiği unuttu unutulan hatırlıyor hatırladı bekliyor bekleyen bekledi izliyor izleyen gözlüyor dinliyor dinleyen anlıyor anladı anlatıyor soruyor cevaplıyor bağışlıyor affediyor özür özlem özlüyor hasret kıskanç kıskanıyor üzgündü gururlu utangaç cesur korkak akıllı aptal tembel çalışkan yalancı dürüstlük güven güveniyor söylenti gizli sır sırrı sırları şifre şifreli ipucu iz izi izleri kanıt suçlu suçsuz suç cinayet dedektifi polisi hırsızı hırsızlar kaçış kaçak tutsak zindan işkence savaşı savaşta cephe siper mektubu asker şehit gazi bayrak sancağı kuşatma fetih zafer yenilgi barışı padişahın sultanı vezir cariye şehzade kervan kervansaray han hamam çarşı pazar pazarcı esnaf çırağı ustası müşteri alışveriş borç borçlu kira kiracı ev evin evi evde yuva yuvası göçmen gurbet yolculuk yolcu bilet bavul istasyon durak durağı kaptanı gemisi gemici denizci dalgıç dalış yelken fener deniz feneri fırtınada batıyor batan battı boğuluyor yüzme yüzücü koşucu koşu yarışçı güreş güreşçi pehlivan boks boksör futbol futbolcu kaleci golü hakem taraftar madalya kupa kupası şut pas penaltı basketbol voleybol tenis kayak kayıyor pateni bisiklet bisikletçi motosiklet motosikletli otomobil arabası arabanın pistinde lastiği direksiyon tekerlek tekerleği trafik kazası ışığında sürücü kamyoncu treni tramvay metro vapuru iskele köprüde köprünün altında üstünde yanında arkasında karşısında arasında üzerinde içeri içerde dışarıda aşağı yukarı ileri geri hızla yavaş yavaşça sessizce gizlice aniden birden birdenbire tekrar yeniden hâlâ artık henüz sadece yalnızca belki çünkü ama fakat ancak bile daha en çocukken büyüyünce yaşında yaşındaki doğum doğumgünü düğünü nişan evleniyor gelin damat kına bayramı bayramda şenlik havai fişek yılbaşında noel çelenk mezar mezarlık cenaze tabut hayalet öcü canavar canavarı dev devi cüce peri perisi melek şeytan cin büyülü sihir sihirli sihirbaz tılsım iksir lanet lanetli kehanet ejderha ejderhası boynuzlu anka korsan korsanlar hazine hazinesi hazineyi haritası adaya adada ıssız kayboldu kaybolan uzaylı uzaylılar gezegende astronot roket uzayda robot robotu robotlar yapay zeka zekâ gelecekte zaman makinesi makine icat ediyor bilim insanı deney laboratuvar patlıyor patlama patladı çarpışıyor çarpıştı çarpışma devriliyor yıkılan çöküyor çöktü deprem depremde sel selde çığda yanardağ volkan patlaması kasırga hortum tsunami kuraklık açlık susuz susuzluk hastane hastası hasta ameliyat doktoru iyileşiyor yaralı yara kan kalp kalbi beyin akciğer mide kemik kas dişçi gözlerini elleri ellerini ayak ayağını kolu bacağı parmak parmağı burun burnu kulak kulağı ağız dudak yanak alın sakal bıyık bıyıklı sakallı kel saçlı saçsız kıvırcık örgülü işin işini işinden işine açıl açılıyor açıldı açma açmak açmaz içmek içti uçmak çık çiz çal çek çöz görüntü çamaşır çamaşırhane sarışın kapışıyor saçın keşiş satır altyazı kaydı kaydediyor hakkında üret düşük kalıcı gürültü gürültülü öneri yazın kıyafet kıyafeti şikayet şüphe şüpheli ısıtıyor ısınıyor çıtırtı çöküntü devekuşu kasıtlı kraliçe boşuna boş sıfır zayıf biçim çözüm düzelt düzeltiyor aşama ölçü yazdı yazdığı verdiği gittiği yaptığı bıraktığı sakladığı bulduğu aldığı kaldığı çizdiği gördüğü bildiği sevdiği istediği kullanıyor kullanan kullandığı kullanılan mırlar mırlıyor havlıyor miyavlıyor acı acısı acıklı acıyor kısmı kısmında değişiyor değişen dönüşüyor dönüşen keşfediyor keşif ışınlanıyor saldırıyor savunuyor öldü öldürüyor ölüm ölümsüz";
// Türkçe harfsiz de doğru yazılmış sözcükler: "sinema" "sınema", "koymak" "köymak" olmaz.
const SADE = "sakat ibrahim ismail irem ipek kristal kristalin kristali metal metalin metali gencin genci gence hayati malikane malikanede barista gitarist maliyet maliyeti seyran varil koloni kolonisi yeti yetisi harca harcama harcanan harcayan yaslan yaslanan yaslanmış yaslanın olumsuz olumlu romantik kanonik klasik hizala hizalama hizalandı hizalar esin esinlen esinlendi sakar dikkatli dikkatlice yani susunca susan sus olun onca hiza adam kadar insan insanlar erkek anne annesi anneler baba dede dedesi nine hala teyze amca torunu evlat bebek aile komutan pilot kaptan hakim avukat terzi berber kasap manav garson kurye marangoz kral prens prenses sultan imparator general dedektif ajan robot uzay roket meteor motor araba kamyon tren gemi vapur tekne balon helikopter pencere oda salon mutfak banyo bodrum merdiven duvar tavan zemin koridor otel okul kilise saray kule kasaba sokak cadde meydan park nehir dere kumsal vadi tepe tarla bahar bahara sonbahar hava bulut sis tufan duman kor toprak kaya maden elmas inci kolye kalem defter kitap mektup zarf anahtar kutu harita pusula fener lamba tarak makas iplik elbise ceket pantolon kazak eldiven bere palto terlik kemer aslan tilki sincap maymun zebra deve inek horoz kartal atmaca karga leylek penguen fok balina ahtapot timsah kertenkele kelebek sinek salyangoz ekmek peynir zeytin yumurta pilav makarna pizza pasta kurabiye dondurma karpuz elma armut portakal limon kiraz domates biber patates salata hayat nefret korku umut gurur keder kader yalan itiraf veda yemin intikam kavga miras kilit sabit normal kolay zor basit tatil bayram kurban ramazan iftar sahur keman piyano gitar davul zurna film sinema tiyatro roman hikaye masal efsane zafer ordu mermi tabanca sistem disk bakiye dosya kusur kurgu konu kopuk kaset uniform uniforma sigara metal metalik robotik analiz koku komut harf sahne perde profil final video kanal test sonra hemen bir iki yedi sekiz dokuz yirmi otuz elli seksen doksan bin milyon siz sizin size sizi sizce biz bizim bize bizi ben benim bana beni sen senin sana seni onun ona onu onlar bunu buna bunun olumlu isim ismi ilgi ilgili ilgisiz aniden koru koruyor koruyan koruyucu koy koyan koyu koymak sor soran sorar sordu sorun soru birader kira kalite kaliteli mimar mimari mimarisi temel nesne kopya kopar kopuyor kork korku korkan korkak korkuyordu sakin tamir tamirci sevimli minik kocaman gergin geveze becerikli usta komik ciddi rahat zeki deli bilge kurnaz hain zalim merhamet mucize mizah hayal hayalet huzur neden nasip karar emanet emekli emek ekip ekran telefon bilgisayar internet kamera resim boya boyuyor tablo palet model manken moda defile sahnede konser orkestra koro nota melodi dans danseden bale balerin halay horon zeybek tango vals sirk kukla oyuncak lego misket seksek uyku uyanan bekle belki ama fakat ile veya gibi neler kim kimse kimin kime var yok evet tamam selam merhaba konusu konusunda konusunu sinematik sunucu senaryo senarist halinde hali nisan orda burda hani orada burada yap yaz kal dur tasma yazar yazan yazma satar satan bakan bakar kalan duran durur al sinirli iste istek istekler istiyor isteyen istedi ister istemez kullan ikiz";

const SIK_KOK = new Set(`${SIK} ${SADE}`.split(" "));
let sozluk = null;
const enCok = (x) => [...x].sort((a, b) => b[1] - a[1])[0][0];
/** Kendi metinlerimizdeki sözcükler, harfleri katlanmış hâliyle sıralı; ilk gerektiğinde bir kez kurulur. */
const kur = () => {
  if (sozluk) return sozluk;
  const metin = [sozlukMetni(), CAGLAR.map(([r, g, h]) => `${r.source || r} ${String(g).replace(/"[^"]*"/g, " ")} ${h || ""}`).join(" "), OZGUN_ADLAR(), JSON.stringify(TANINANLAR.map((x) => [x.ad, x.olgular])), JSON.stringify(HAMLELER), DOGA_ANLARI.join(" ")].join(" ");
  const say = new Map(`${SIK} ${SADE}`.split(" ").map((w) => [w, 40])), tam = new Map();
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
  const hepsi = [...x.values()].reduce((t, n) => t + n, 0), iyi = x.size ? enCok(x) : "";
  return iyi && x.get(iyi) >= hepsi * 0.9 ? iyi : "";
};
// Kök ile sözcük arasında yalnız Türkçe ek durabilir: "kal" + "ite" "kalite" değildir, "bira" + "der" "birader" değildir.
const EK = /^(?:l[ae]r|[iu]m[iu]z|[iu]n[iu]z|[iu]yor|[ae]c[ae][kg]|[ae]bil|[ae]r[ae]k|[iu]nc[ae]|m[ae]l[iu]|d[ae]ki|t[ae]ki|m[iu]s|[iu]s|d[iu]r|t[iu]r|d[iu][kg]|t[iu][kg]|l[iu][kg]|c[iu][kg]|m[ae][kz]|y?[ae]n|y?[iu]p|y?l[ae]|n?d[ae]n?|t[ae]n?|n?[iu]n|s[iu]n|s[iu]z|[aeiu]r|m[ae]|s[ae]|s[iu]|c[iu]|c[ae]|l[iu]|d[iu]|t[iu]|[iu]l|[iu]t|[yn]?[iu]m?|[yn]?[ae]|m|n|k|t|r|z)+$/;
// Son hecesi kalın olup ince ek alan sözcükler: "harfi", "saati", "golü", "hayali".
const INCE_EK = /(?:harf|saat|kalp|kalb|hal|rol|gol|alkol|kontrol|dikkat|hayal|festival|kristal|metal|sembol|petrol|terminal|normal|kabul|usul|seyahat|kemal|cemal|itaat|sürat|ihtimal|final|kanal|sandal|profesyonel)$/u;
// Kökten sonra gelen ek ünlü uyumuna uyar: "adam" + "i" "adamı", "yaptig" + "i" "yaptığı". Köke hemen gelen "-is" ad yapan "-ış"tır: "yanlis", "bakis".
const AD_IS = /^[iu]s(?:$|[iu]$|[iu]n|[iu]m|[iu]y|l[ae]r|t|l[ae])/;
const ekle = (kok, ek) => {
  // Çok heceli kökün son "ç"si ünlüden önce yumuşar: "başlangıç", "başlangıcı".
  if (/ç$/.test(kok) && SESLI.test(ek[0]) && (kok.match(/[aeıioöuü]/g) || []).length > 1) kok = `${kok.slice(0, -1)}c`;
  let son = INCE_EK.test(kok) && !/^(?:kanal|sandal)$/.test(kok) ? (/[ou][^aeıioöuü]*$/.test(kok) ? "ü" : "e") : [...kok].reverse().find((h) => SESLI.test(h)) || "a", y = kok;
  const ad = AD_IS.test(ek) && !SESLI.test(kok.at(-1));
  [...ek].forEach((h, i) => {
    const kin = h === "i" && (/[dt][ae]k$/.test(y) || (i > 1 && /[ae]b$/.test(y)) || (i && ek[i - 1] === "k" && /[ınuünr]k$/.test(y))); // "aynadaki", "yapabilir", "onunki"
    const z = (h === "i" && !kin && KALIN.test(son) && "ı") || (h === "u" && !KALIN.test(son) && "ü") || (h === "g" && SESLI.test(y.at(-1)) && SESLI.test(ek[i + 1] || "") && "ğ") || (h === "s" && i === 1 && ad && "ş") || (h === "c" && /[çfhkpsşt]$/.test(y) && "ç") || h;
    if (SESLI.test(z)) son = z;
    y += z;
  });
  return y.replace(/(m[ıiuü])s(?=$|t[ıiuü]|l[ae]r|s[ae])/, "$1ş");
};
const YUMUSAK = { b: "p", c: "c", d: "t", g: "k" };
const tamSozcuk = (w) => {
  const x = kur().tam.get(w), turkce = x && [...x].filter(([y]) => y !== w); // Türkçe sözcük "c" ile bitmez: "ilac" "ilaç"tır
  return x ? (turkce.length && (/c$/.test(w) || (x.get(w) || 0) * 3 < Math.max(...x.values())) ? enCok(turkce) : w) : null;
};
// "yapisi", "konusunu": ünlüyle biten sık sözcüğün iyeliği "yapış"tan, "konuş"tan önce gelir.
const IYELIK = /^(.{2,}[aeiu])(s[iu](?:n(?:[aeiu]|d[ae]n?|[iu]n)?|yl[ae]|yd[iu]|ym[iu]s|l[ae])?)$/;
const sozcuk = (w) => {
  const tam = tamSozcuk(w), iye = !tam && w.match(IYELIK), ad = iye && tamSozcuk(iye[1]);
  if (tam) return tam;
  if (ad && SIK_KOK.has(ad)) return ekle(ad, iye[2]);
  // Üç harfli kök yalnız sık geçen bir sözcükse sayılır: "kal" + "ite", "kir" + "a", "kor" + "u" başka sözcüklerdir.
  for (let n = w.length - 1; n >= 3; n--) {
    const k = w.slice(0, n), ek = w.slice(n);
    if (!EK.test(ek)) continue;
    const kok = tamSozcuk(k);
    if (kok && (n > 3 || SIK_KOK.has(kok))) return ekle(kok, ek);
    // "kitabi", "cocugu": yumuşayan son ses kökte serttir.
    const sert = SESLI.test(ek[0]) && YUMUSAK[k.at(-1)] && tamSozcuk(k.slice(0, -1) + YUMUSAK[k.at(-1)]);
    if (sert && (n > 3 || SIK_KOK.has(sert))) return ekle(sert.slice(0, -1) + (k.at(-1) === "g" && !/n$/.test(sert.slice(0, -1)) ? "ğ" : k.at(-1)), ek);
  }
  // Tam sözcük olmayan kök en az beş harf olsun ve bütün örnekleri aynı yazılsın: "sor", "kom" başka sözcüklerin başıdır.
  for (let n = w.length - 1; n >= 5; n--) { const ek = w.slice(n), b = EK.test(ek) ? baslangic(w.slice(0, n)) : ""; if (b) return ekle(b, ek); }
  return null;
};
// "yagmurda aglayan kadın", "kopeğimi cok özledim": yazan kimi harfi basmış kimini basmamıştır. Yazıldığı hâliyle bilinen sözcüğe dokunulmaz; bastığı Türkçe harfler kendi yerinde kalır.
const yazildigiGibi = (w, k) => { for (let n = w.length; n >= 3; n--) if (kur().tam.get(k.slice(0, n))?.has(w.slice(0, n)) && (n === w.length || (EK.test(k.slice(n)) && ekle(w.slice(0, n), k.slice(n)) === w))) return true; return false; };
const eksikHarf = (w) => {
  const k = katla(w);
  if (k.length < 3 || k.length > 40 || yazildigiGibi(w, k)) return w;
  const d = kur().tam.has(k) || [...Array(Math.max(0, k.length - 4))].some((_, i) => kur().tam.has(k.slice(0, i + 4)) && EK.test(k.slice(i + 4)) && !/^[tkrzl]$/.test(k.slice(i + 4))) ? sozcuk(k) : null; // üç harfli kökten tahmin yürütülmez: "ciğere" "çığ"dan gelmez
  return d && d.length === w.length && [...w].every((h, i) => h === d[i] || KATLA[d[i]] === h) ? d : w;
};
/** "koşuyo", "gidiyolar", "bi adam": konuşma dili yazı diline döner. */
export const konusmaDili = (metin) =>
  String(metin || "")
    .replace(/(?<=\p{L}[ıiuü])yo(?=(?:lar|lardı|du)?(?!\p{L}))/gu, "yor")
    .replace(/(?<=\p{L}[ıiuü])yom(?!\p{L})/gu, "yorum")
    .replace(/(?<!\p{L})(B|b)i(?=\s+\p{Ll}{2,})/gu, "$1ir")
    .replace(/(?<!\p{L})(B|b)i[sş]ey/gu, "$1ir şey")
    .replace(/(?<!\p{L})(H|h)er[sş]ey/gu, "$1er şey")
    .replace(/(?<!\p{L})(Y|y)ada(?=\s)/gu, "$1a da")
    .replace(/(?<!\p{L})([Hh]er|[Bb]ir)(g[uü]n|zaman|gece|sabah)(?=(?:ler|leri|ki)?(?!\p{L}))/gu, "$1 $2")
    .replace(/(?<=\p{L}*[aeıioöuü]\p{L}*[^aeıioöuü\s\P{L}])([ıiuü])(?=c[ae]k(?:lar|ler|t[ıi]|m[ıi][sş])?(?!\p{L}))(?<![Çç]abu)/gu, (h) => (/[ıu]/.test(h) ? "a" : "e"));
// Harfsiz yazılışı başka bir Türkçe sözcük olanlar yanındaki sözden ayrılır: "gol kenarı" göldür, "gol atan" goldür; "kor adam" kördür; "terk edilmiş koy" köydür; "yaslanan" önünde "duvara" gibi bir söz yoksa yaşlanandır.
const YANLIS_OKUNAN = { kör: ["kor", "Kor"], gol: ["göl", "Göl"], kor: ["kör", "Kör"], koy: ["köy", "Köy"], yaslan: ["yaşlan", "Yaşlan"], yarısı: ["yarışı", "Yarışı"] };
const YANINDAN = /(?<!\p{L})(yarısı(?=\s+(?:kaybed|kazan|bitir|bırak|terk|yarıda))|kör(?=\s+(?:ateş|alev|kömür|hâlin|halin|renk))|gol(?=\s+(?:kenar|kıyı|buz|suyu|dib|dip|alt|üst|orta|manzara|canavar|ev))|kor(?=\s+(?:adam|kadın|çocu|kız|dede|nine|balıkçı|kemancı|piyanist|ressam|dilenci|at(?!eş)|kedi|köpe|saatçi|usta|kuyu|baba|anne|genç|yaşlı|müzisyen|şair|bir))|(?<=(?:terk edilmiş|dibindeki|altındaki|altında kalan|eski|dağ|unutulan|kayıp)\s)koy(?!\p{L}|\s+(?:ver|kum|deniz))|(?<!\p{L}[ae]\s)yaslan(?=(?:an|ıyor|ır|dı|mış|maz|mayan|mak)))/giu;
/** konusma false: Mert'in kendi cümlesi senariste olduğu gibi gider, yalnız harfleri tamamlanır. Türkçe harfi hiç olmayan konu harfleriyle yazılır; yabancı dildeki ve sözcüklerinin yarısı tanınmayan konu olduğu gibi kalır. */
export const duzgunYaz = (metin, konusma = true) => {
  const duz = konusma ? konusmaDili(metin) : metin;
  if (typeof metin !== "string" || !metin || YABANCI.test(metin)) return typeof metin === "string" ? duz : metin;
  if (/[çğışöüâîûÇĞİŞÖÜ]/.test(metin)) return duz.replace(/(?<![\p{L}'’])\p{Ll}{3,}(?!\p{L})/gu, eksikHarf); // büyük harfli söz özel ad olabilir
  let bilinen = 0, hepsi = 0;
  const y = duz.replace(/[A-Za-zçğıöşüÇĞİÖŞÜ]+/g, (w) => {
    const k = w.replace(/I/g, "i").toLowerCase(), d = /^[a-z]+$/.test(k) && k.length > 1 && k.length < 40 ? sozcuk(k) : k;
    hepsi++;
    if (d) bilinen++;
    const s = d || k;
    return s === k && !/I/.test(w) ? w : /^[A-Z]/.test(w) ? s[0].toLocaleUpperCase("tr") + s.slice(1) : s;
  });
  return bilinen * 2 >= hepsi ? y.replace(YANINDAN, (_, w) => YANLIS_OKUNAN[w.toLowerCase()][w[0] === w[0].toLowerCase() ? 0 : 1]).replace(/(?<=(?:kamera|bakış|görüş|çekim|dik|geniş|dar)\s+)acı(?=\p{L}*(?!\p{L}))/gu, "açı").replace(/(?<!gece\s)(?<=\p{L}\s)yarısı(?=$|\s+(?:yap|izle|kazan|düzenle|başl))/u, "yarışı") : duz; // "araba yarisi" yarıştır, "gece yarisi" yarı
};
// "Oğluydi", "köylüymis": ünlüden sonra gelen ekin ünlüsü hep son ünlüye uyar (200. deneme). Kaynaştırma "y"sinden sonrası olduğu için tek istisnası "haydi"dir.
const UYUM = { a: "ı", "ı": "ı", e: "i", i: "i", o: "u", u: "u", "ö": "ü", "ü": "ü" };
// "Dönmesini bekleyerek bekler" (208. deneme), "koşarak koşar": aynı fiilin iki kez söylendiği yerde ilki düşer.
// "O düğme babasının denizde kaybolan ceketiydi" (222. deneme): düğme ceketin kendisi değil parçasıdır; ondan kopmuş, düşmüştür.
const PARCA_ESYA = [["düğme", "ceket|gömleğ|palto|hırka|mont|önlüğ|yeleğ|kaban|elbise|üniforma|pelerin|kazağ", "kopmuştu"], ["boncuk|tespih tanesi", "kolye|tespih|bilekliğ|küpe", "kopmuştu"], ["sayfa|yaprak", "defter|kitab|günlüğ|albüm", "kopmuştu"], ["tekerlek", "araba|bisiklet|kamyon|kağnı", "kopmuştu"], ["taş", "yüzüğ|küpe|broş", "düşmüştü"]]
  .map(([parca, butun, fiil]) => [new RegExp(`(?<!\\p{L})((?:[OoBb]|[Şş][Uu]?|[Oo] eski|[Bb]u eski|[Oo] küçük|[Bb]u küçük)u? (?:${parca})(?!\\p{L})(?:[^.,!?;]*?) (?:${butun})[ıiuü]?s?[ıiuü])y?d[ıiuü](?!\\p{L})`, "gu"), fiil]);
const parcaBirakir = (m) => PARCA_ESYA.reduce((a, [k, fiil]) => a.replace(k, (_, on) => `${on}n${/[aıou][^aeıioöuü]*$/u.test(on) ? "dan" : "den"} ${fiil}`), m);
const AYNI_FIIL = /(?<!\p{L})(\p{L}{3,}?)([ae]?)y?[ae]r[ae]k\s+(?=\1(?:\2|)(?:[aeıiuü]?r|[ıiuü]yor|[dt][ıiuü]|y?[ae]c[ae][kğ])(?:l[ae]r|d[ıiuü]|m[ıiuü]ş|[mnk])*(?!\p{L}))(?!bakır(?!\p{L}))/gu;
// "Bu ekmek her sabah vefat eden eşine bir selamdır" (220. deneme): eş her sabah ölmez, her sabah olan selamdır. "Her gün ölen insanlar" kalır.
const ZAMANI_KAYAN = /(?<!\p{L})([Hh])(er\s+(?:sabah|gün|akşam|gece|öğle|hafta|ay|yıl|bayram))\s+((?:vefat\s+eden|ölen|kaybettiği|yitirdiği|rahmetli|toprağa\s+verdiği|hayatını\s+kaybeden)\s+(?:eş|oğl|kız|karıs|kocas|annes|babas|dedes|nines|kardeş|ablas|ağabey|abis|dost|arkadaş|evlad|torun|sevgilis|nişanlıs|köpeğ|kedis)[iıuü]\p{L}*)(?=\s+\p{L})/gu;
// "Neden her sabah bir ekmek boş kalıyordu?" (aynı deneme): boş olan sandalyedir, ekmek sahipsiz kalır.
const BOS_YIYECEK = /(?<!\p{L})((?:ekmek|simit|pasta|poğaça|börek|sandviç|kurabiye|elma|çiçek|mektup|hediye|oyuncak)\s+)boş(?=\s+(?:kal|dur|bekl))/gu;
export const ekUyumu = (metin) => (typeof metin === "string" ? parcaBirakir(metin).replace(/(?<=\p{L})(?<!(?<!\p{L})[Hh])([aıeiouöü])y(?:(d)([ıiuü])|(m)([ıiuü])[sş])(?=(?:[mnk]|n[ıiuü]z|l[ae]r)?(?!\p{L}))/gu, (_, u, d, _1, m) => `${u}y${d || m}${UYUM[u]}${m ? "ş" : ""}`).replace(AYNI_FIIL, "").replace(ZAMANI_KAYAN, (_, h, z, kim) => (h === "H" ? `${kim[0].toLocaleUpperCase("tr")}${kim.slice(1)} h${z}` : `${kim} h${z}`)).replace(BOS_YIYECEK, "$1sahipsiz") : metin);
/** Kod izi için. */
// "Kaptan ellerini dürmenden çeker" (210. deneme, konu "geminin dümenini"): sözlükte olmayan sözcükten tek harf atılınca hikâyenin bildiği bir sözcüğün kökü çıkıyorsa fazla harf yazım yanlışıdır. Eski 346 hikâyede başka hiçbir sözcüğe dokunmaz.
const kelimeler = (x) => String(x || "").toLocaleLowerCase("tr").match(/\p{L}+/gu) || [], bilinir = (w) => sozcuk(katla(w)) === w, ortakBas = (a, b) => { let i = 0; while (i < a.length && a[i] === b[i]) i++; return i; }, ekMi = (x) => !x || EK.test(katla(x));
export const harfFazlasi = (p, konu = "") => {
  if (!Array.isArray(p?.sahneler) || !konu) return p;
  const kon = new Set(kelimeler(konu)), hepsi = new Set([...p.sahneler.flatMap((x) => [x?.olay, x?.seslendirme]), p.baslik].flatMap(kelimeler));
  const supheli = [...hepsi].filter((w) => w.length > 5 && w.length < 24 && !kon.has(w) && !bilinir(w));
  if (!supheli.length) return p;
  const iyi = [...new Set([...kon, ...hepsi])].filter((w) => w.length > 4 && (kon.has(w) || !supheli.includes(w)) && (kon.has(w) || bilinir(w))), duzelt = new Map();
  for (const w of supheli) {
    if (iyi.some((t) => ortakBas(w, t) >= Math.min(5, t.length))) continue;
    for (let i = 1; i < w.length && !duzelt.has(w); i++) { const a = w.slice(0, i) + w.slice(i + 1); if (iyi.some((t) => { const o = ortakBas(a, t); return o > 4 && ekMi(a.slice(o)) && ekMi(t.slice(o)); })) duzelt.set(w, a); }
  }
  if (!duzelt.size) return p;
  const yaz = (m) => (typeof m !== "string" ? m : m.replace(/\p{L}+/gu, (w) => { const d = duzelt.get(w.toLocaleLowerCase("tr")); return !d ? w : w[0] === w[0].toLocaleLowerCase("tr") ? d : w === w.toLocaleUpperCase("tr") ? d.toLocaleUpperCase("tr") : d[0].toLocaleUpperCase("tr") + d.slice(1); }));
  return { ...p, ...Object.fromEntries(["baslik", "aciklama", "ilk_yorum", "kapak"].filter((k) => typeof p[k] === "string").map((k) => [k, yaz(p[k])])), sahneler: p.sahneler.map((x) => (x && typeof x === "object" ? { ...x, olay: yaz(x.olay), seslendirme: yaz(x.seslendirme) } : x)) };
};
// "Köpek o kara delikten çıkabilir miydi?" (224. deneme, göl buzu): konu uzay değilken "kara delik" gökteki kara deliği çağırır; buzdaki, duvardaki, yerdeki delik karanlıktır.
const UZAYLI = /uzay|yıldız|galaksi|gezegen|astronot|astronom|evren(?!sel)|teleskop|roket|kozm/iu, KARA_DELIK = /(?<!\p{L})([Kk])ara(?=\s+deli[kğ])/gu;
export const karaDelik = (p, konu = "") => {
  if (!Array.isArray(p?.sahneler) || UZAYLI.test(`${konu} ${p.sahneler.map((x) => x?.olay || "").join(" ")}`)) return p;
  const yaz = (m) => (typeof m !== "string" ? m : m.replace(KARA_DELIK, "$1aranlık").replace(/(?<!\p{L})KARA(?=\s+DELİ[KĞ])/gu, "KARANLIK"));
  return { ...p, ...Object.fromEntries(["baslik", "aciklama", "ilk_yorum", "kapak"].filter((k) => typeof p[k] === "string").map((k) => [k, yaz(p[k])])), sahneler: p.sahneler.map((x) => (x && typeof x === "object" ? { ...x, olay: yaz(x.olay), seslendirme: yaz(x.seslendirme) } : x)) };
};
export const YAZIM_IZI = [String(YANINDAN), JSON.stringify(YANLIS_OKUNAN), String(yazildigiGibi), String(eksikHarf), String(UZAYLI), String(KARA_DELIK), String(karaDelik), String(harfFazlasi), ...PARCA_ESYA.map(String), String(parcaBirakir), String(katla), String(baslangic), String(YABANCI), String(ekle), EK, INCE_EK, AD_IS, IYELIK, JSON.stringify(YUMUSAK), String(tamSozcuk), SIK, SADE, String(sozcuk), String(konusmaDili), String(duzgunYaz), String(ekUyumu), AYNI_FIIL, ZAMANI_KAYAN, BOS_YIYECEK].join();
