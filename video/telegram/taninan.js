/**
 * Mert'in elle yazdığı, herkesin bildiği konular: "Fatih İstanbul'u fethediyor", "Nasreddin Hoca göle maya çalıyor", "kağnıyla cephane taşıyan kadın".
 * Yazar bunları da her konu gibi işliyordu: sürpriz bir "Aslında" finali uyduruyor, çağını bilmediği için fes, tüfek ya da elektrik direği koyuyordu.
 *
 * TANINANLAR: konu olayın KENDİSİYSE gercek.js'teki yaşanmış olaylar gibi yalnız bu beş bilgi anlatılır (en az iki kaynaktan; kaynakların anlaşamadığı ayrıntı girmedi).
 * CAGLAR: konuda adı geçen kişi, masal kahramanı ya da çağ. Olay serbesttir, yalnız görünüş ve bilinen sonuç korunur.
 * Kalıplar izin listesidir: tanınmayan konuda hiçbir şey yazılmaz. Yaşayan kimse ve felaket kurbanının ölümü olgulara girmez.
 */
import { gercekOlay } from "./gercek.js";
const soz = (x) => new RegExp(`(?<!\\p{L})(?:${x})`, "u");
const kucuk = (x) => String(x || "").toLocaleLowerCase("tr").replace(/[’`]/g, "'").replace(/â/g, "a").replace(/î/g, "i").replace(/\s+/g, " ").trim();

export const TANINANLAR = [
  {
    ad: "Sultan Mehmet", cag: "istanbul'un fethi", kalip: ["(?:fatih|sultan mehmet|istanbul'?un)", "feth(?:i|ed)\\p{L}*|fetih\\p{L}*|(?:gemi|kadırga)\\p{L}* (?:\\p{L}+ )?karadan"], serbest: "fatih|sultan|mehmet|padişah|istanbul|gemi|kadırga|karadan|feth|fetih|yürüt|gece|haliç|nasıl|genç|ii|ikinci|osmanlı|ordu|çek",
    olgular: ["Genç padişah Sultan Mehmet'in gemileri Haliç'in ağzındaki zinciri geçemiyordu", "Toplar surları günlerce dövdü, şehir yine düşmedi", "Sultan Mehmet gemilerini denizden değil, karadan, tepenin üstünden çektirdi", "Gemiler bir sabah Haliç'in sularında göründü", "Yirmi bir yaşındaki Sultan Mehmet şehrin kapısından içeri girdi"],
    kaynak: ["https://dergipark.org.tr/en/pub/gaziturkiyat/issue/78562/1286346", "https://www.haberturk.com/istanbul-un-fethinin-sembolu-ayasofya-1988719", "https://www.dailysabah.com/turkiye/conquest-of-istanbul-marks-turning-point-in-world-history/news"],
  },
  {
    ad: "Seyit Onbaşı", cag: "seyit onbaşı", kalip: ["(?:koca )?seyit(?: onbaşı)?", "mermi\\p{L}*|top(?:u|a|un|unu)?(?!\\p{L})|çanakkale\\p{L}*"], serbest: "koca|seyit|onbaşı|mermi|top|çanakkale|sırt|kaldır|taşı|yük|ağır|dev|tek|başına|savaş|sür",
    olgular: ["Çanakkale'de gemi topları Seyit Onbaşı'nın bulunduğu tabyayı dövüyordu", "Bombardımanda topun mermi kaldıran vinci bozuldu", "Vinç çalışmayınca Seyit Onbaşı arkadaşının yardımıyla dev mermiyi sırtladı", "Yükün altında topa doğru adım adım yürüdü", "Seyit Onbaşı mermiyi namluya sürdü, susan top yeniden ateşlendi"],
    kaynak: ["https://en.wikipedia.org/wiki/Seyit_%C3%87abuk", "https://www.trthaber.com/foto-galeri/turk-askerinin-kahramanliginin-simgesi-seyit-onbasi/52229.html"],
  },
  {
    ad: "Hezarfen", cag: "hezarfen", rivayet: "Evliya Çelebi'nin anlattığı bir olay", kalip: ["hezarfen", "uç\\p{L}*|kanat\\p{L}*|kanad\\p{L}*|galata\\p{L}*|süzül\\p{L}*"], serbest: "hezarfen|ahmet|ahmed|çelebi|galata|kule|uç|kanat|kanad|tak|süzül|boğaz|üsküdar|atla|kendi|yap",
    olgular: ["Hezarfen Ahmed Çelebi kartal kanatlarına benzeyen iki kanat yaptı", "Kanatlarını önce Okmeydanı'nda rüzgâra karşı denedi", "Hezarfen, Galata Kulesi'nin tepesinden kendini lodosa bıraktı", "Boğaz'ın sularının üstünden karşı kıyıya süzüldü", "Evliya Çelebi'ye göre Hezarfen Üsküdar'da, Doğancılar Meydanı'na indi"],
    kaynak: ["https://anamed.ku.edu.tr/?p=9682", "https://hum54-15.omeka.fas.harvard.edu/exhibits/show/galata-tower/17th-century--the-tower-as-a-c"],
  },
  {
    ad: "Neil Armstrong", cag: "apollo 11", kalip: ["ay'?(?:a|da|daki)(?!\\p{L})|armstrong\\p{L}*|apollo\\p{L}*", "ilk (?:adım|ayak|insan|kez)\\p{L}*|ayak bas\\p{L}*"], serbest: "ay'?a|ay'?da|ilk|adım|ayak|bas|neil|armstrong|apollo|insan|at|kez|yürü|astronot|in|adam|kişi",
    olgular: ["Neil Armstrong'un iniş aracı Ay'da kayalık bir çukura doğru alçalıyordu", "Bilgisayar aracı iri kayaların üstüne indirmek üzereydi", "Armstrong kumandayı kendi eline alıp kayaların üstünden geçti", "Yakıtları bitmek üzereyken düz bir yere indiler", "Neil Armstrong merdivenden indi, Ay'a ayak basan ilk insan oldu"],
    kaynak: ["https://www.nasa.gov/feature/50-years-ago-one-small-step-one-giant-leap", "https://www.scientificamerican.com/article/neil-armstrong-apollo-11/"],
  },
  {
    ad: "Wright kardeşler", cag: "wright kardeşler", kalip: ["wright", "uç\\p{L}*|ilk\\p{L}*|kardeş\\p{L}*"], serbest: "wright|kardeş|ilk|uç|uçak|uçağ|havalan|yap|icat|motorlu|kez",
    olgular: ["Bisikletçi Wright kardeşler kendi yaptıkları uçağı rüzgârlı kumullara taşıdı", "Uçağı yerdeki uzun bir rayın üstüne koydular", "Orville Wright kanadın üstüne yüzüstü uzandı, uçak rayda hızlandı", "Kardeşi Wilbur uçağın yanı sıra koştu", "Wright kardeşlerin uçağı on iki saniye havada kaldı"],
    kaynak: ["https://www.nps.gov/articles/firstflight.htm", "https://www.nasa.gov/history/wright-brothers-make-history-at-kitty-hawk/"],
  },
  {
    ad: "Hillary ile Tenzing", cag: "hillary", kalip: ["everest\\p{L}*", "ilk (?:kez|defa|çık|tırman|insan|ulaş)\\p{L}*|hillary\\p{L}*|tenzing\\p{L}*"], serbest: "everest|ilk|kez|defa|çık|tırman|insan|ulaş|hillary|tenzing|norgay|edmund|zirve|dağcı|iki",
    olgular: ["Hillary'nin botları Everest'in son kampında donmuştu, onları ocakta çözdü", "Hillary ile Tenzing birbirlerine iple bağlı, karlı sırtı tırmandı", "Önlerine çıkan dik kayada Hillary bir yarığa sıkışıp yukarı çıktı", "Hillary yukarıdan ip attı, Tenzing de yanına tırmandı", "Hillary ile Tenzing Everest'in zirvesine ulaşan ilk insanlar oldu"],
    kaynak: ["https://www.history.com/this-day-in-history/may-29/hillary-and-tenzing-reach-everest-summit", "https://www.nationalgeographic.com/adventure/article/sir-edmund-hillary-tenzing-norgay-1953", "https://nzherald.co.nz/nz/ieverest-anniversary-part-8i-the-climb/4I3CPDOYOWOGO3X5CCUITBPRIQ"],
  },
  {
    ad: "Arşimet", cag: "arşimet", rivayet: "Romalı yazar Vitruvius'un anlattığı bir olay", kalip: ["arşimet\\p{L}*|arşimed\\p{L}*", "hamam\\p{L}*|küvet\\p{L}*|taç\\p{L}*|tac\\p{L}*|evreka|eureka|buldum|kaldırma\\p{L}*"], serbest: "arşime|hamam|küvet|taç|tac|kral|altın|evreka|eureka|buldum|su|kaldırma|kuvvet|bul|gir|yıkan|bağır|diye",
    olgular: ["Kral, altın tacına gümüş karıştırıldığından şüphelenip Arşimet'e sordu", "Arşimet gerçeği tacı bozmadan bulmak zorundaydı", "Arşimet dolu küvete girince suyun kenardan taştığını gördü", "Tacı ve aynı ağırlıkta altını sırayla suya batırdı", "Taç altından daha çok su taşırdı, kuyumcunun hilesi ortaya çıktı"],
    kaynak: ["https://math.nyu.edu/Archimedes/Crown/Vitruvius.html", "https://www.scientificamerican.com/article/fact-or-fiction-archimede"],
  },
  {
    ad: "Kız Kulesi", cag: "kız kulesi efsanesi", rivayet: "bir halk efsanesi", kalip: ["kız kulesi\\p{L}*", "efsane\\p{L}*|yılan\\p{L}*|kehanet\\p{L}*|hikaye\\p{L}*"], serbest: "kız|kule|efsane|yılan|kehanet|hikaye|üzüm|sepet|prenses|kral|padişah|sultan|nin",
    olgular: ["Bir kâhin, krala kızını bir yılanın sokacağını söyledi", "Kral denizin ortasındaki kuleyi onarttı", "Kral, kızını korumak için denizin ortasındaki Kız Kulesi'ne yerleştirdi", "Kıyıdan kuleye bir sepet üzüm gönderildi", "Yılan, Kız Kulesi'ne gönderilen üzüm sepetinin içinden çıktı"],
    kaynak: ["https://www.turkedebiyati.org/?p=41268", "https://istanbul.com/tr/blog/imagery-monuments-tower/maidens-tower-legends"],
  },
  {
    ad: "Nasreddin Hoca", cag: "nasreddin hoca", rivayet: "bir Nasreddin Hoca fıkrası", kalip: ["nasr?ett?d?d?in|nasreddin|nasrettin", "maya\\p{L}*"], serbest: "nasre|hoca|göl|maya|çal|yoğurt|ya|tutarsa|akşehir|kaşık",
    olgular: ["Nasreddin Hoca elinde yoğurt kâsesiyle gölün kıyısına çömeldi", "Kaşığı kâseye daldırıp yoğurdu göle döktü", "Hoca koca göle kaşık kaşık maya çalıyordu", "Bir köylü koca gölün maya tutmayacağını söyledi", "Nasreddin Hoca köylüye dönüp gülümsedi: ya tutarsa"],
    kaynak: ["https://www.cnnturk.com/kultur-sanat/nasreddin-hoca-fikralari-nelerdir-nasreddin-hocanin-kisa-fikralari", "https://www.turkedebiyati.org/nasrettin-hoca-fikralari/", "https://www.aksehir.bel.tr/fikralar.pdf"],
  },
  {
    ad: "Nasreddin Hoca", cag: "nasreddin hoca", rivayet: "bir Nasreddin Hoca fıkrası", kalip: ["nasr?ett?d?d?in|nasreddin|nasrettin", "ters\\p{L}*"], serbest: "nasre|hoca|eşe[kğ]|ters|bin|neden|niçin|niye",
    olgular: ["Nasreddin Hoca eşeğine ters binmiş gidiyordu, herkes ona bakıyordu", "Görenler Hoca'nın şaşırdığını sandı", "Hoca düz binse arkasından gelenlere sırtını dönmüş olacaktı", "Onlar öne geçse bu kez Hoca'ya sırtlarını döneceklerdi", "Nasreddin Hoca, arkadan gelenlere sırtını dönmemek için ters binmişti"],
    kaynak: ["https://acikders.ankara.edu.tr/mod/resource/view.php?id=144385", "https://dergipark.org.tr/tr/pub/millifolklor/article/1245970"],
  },
].map((x) => ({ ...x, kalip: x.kalip.map(soz), serbest: new RegExp(`^(?:${x.serbest})`, "u") }));

// Kendi olayını yazan ("Fatih'in atı gece kampta kayboluyor") kendi hikâyesini ister: konudaki her sözcük o olayın sözüyse olay anlatılır, yabancı sözcük varsa yalnız çağı bilinir.
const BAGLAR = /^(?:ve|ile|bir|bu|o|için|da|de|olarak|kadar|sonra|önce|ederken|ediyor|etti|eden|et\p{L}*|ol\p{L}*|anlat\p{L}*|hakkında|video\p{L}*|kısa|film\p{L}*|yılında|\d+)$/u;
/** Konu bilinen bir olayın kendisiyse o olay (gercek.js'teki kayıtların biçiminde), değilse undefined. */
export const taninanOlay = (konu) => {
  const k = kucuk(konu), sozler = k.match(/[\p{L}\d]+(?:'\p{L}+)?/gu) || [];
  const x = sozler.length <= 12 && TANINANLAR.find((y) => y.kalip.every((r) => r.test(k)) && sozler.every((s) => y.serbest.test(s) || BAGLAR.test(s)));
  return x ? { ...x, konu: String(konu) } : undefined;
};

/** [kalıp, görünüş, hikâye notu]. Görünüş görüntü yönetmenine gider, not yazara. İlk uyan geçerlidir: kişi önce, çağ sonra gelir. */
const TARIH = "Konu bilinen bir tarihe dayanıyor: kişi, çağ ve bilinen sonuç değişmez, final bunu yalanlamaz; yeni tarih, sayı ya da ünlü ad uydurma.";
const MASAL = "Konu herkesin bildiği bir masaldır: kahramanın huyu ve masalın bilinen yanı değişmez.";
// "1970'lerde dondurmacı", "Osmanlı döneminde bir fırıncı": kişi bilinen biri değildir, yalnız yılları bellidir. "Okul", "otobüs", "sinema" o yıllarda da vardır, bu satırları susturmaz.
const DONEM = "Film konuda yazılan yıllarda geçer: eşya, taşıt, giysi ve konuşma o yıllarındır, bugünün eşyası geçmez.";
const HOCA = "Nasreddin Hoca hazırcevap ve sevecendir; final onun beklenmedik ama kendi içinde mantıklı, güldüren cevabıdır, kimse aşağılanmaz.";
export const CAGLAR = [
  ["(?:fatih sultan|fatih(?!a)(?=.*(?:feth|fetih|gemi\\p{L}* (?:\\p{L}+ )?karadan|surlar|kuşat))|sultan mehmet|istanbul'?un fethi|ulubatlı hasan)", '1453 baharı: taş surlar, kürekli ahşap kadırgalar, tunç toplar, sarık, kaftan, zincir zırh, sivri çelik miğfer; tüfek yok. Karadan giden gemiyi yüzlerce asker halatla çeker, gemi yağlı kütükte kayar. Padişah "a 21-year-old man with a short dark beard, an aquiline nose, a large white turban and a crimson kaftan"', TARIH],
  ["(?:seyit onbaşı|koca seyit|çanakkale (?:savaş|zafer|cephe|geçilmez)|gelibolu(?=.*(?:savaş|siper|cephe|asker))|conkbayır|anzak)", '1915 Çanakkale: haki yün üniforma, kumaş başlık, dolak sarılı bacaklar, toprak siper, kıyıda toprak tabyada büyük demir top, ufukta gri çelik zırhlılar; çelik miğfer ve yeni silah yok', TARIH],
  ["(?:kurtuluş savaş|kuva-?y|milli mücadele|şerife bacı|kara fatma|sakarya (?:savaş|meydan)|büyük taarruz|kağnı\\p{L}* (?:\\p{L}+ ){0,2}?(?:cephane|mermi))", '1921 Anadolu\'su: tekerleği som ahşap kağnı, iki öküz, ahşap cephane sandıkları, baş örtüsü, yamalı yün yelek, şalvar, çarık, toprak yol; motorlu araç, elektrik direği yok', TARIH],
  ["(?:hezarfen|evliya çelebi)", '1630\'ların İstanbul\'u: ahşap evler, kürekli kayıklar, sarık, kaftan; Galata Kulesi "a tall round stone tower with a conical lead roof"; uçan kişinin kanatları "two large eagle-shaped wings of wood and stretched cloth strapped to his arms"', TARIH],
  ["(?:mimar sinan)", '16. yüzyıl Osmanlı şantiyesi: yontulmuş taş, ahşap iskele, makara, sarıklı ustalar. Mimar "an elderly man with a long white beard, a white turban and a plain dark green kaftan, holding a wooden measuring rod"', TARIH],
  ["(?:barbaros (?:hayrettin|hayreddin)|barbaros(?=.*(?:donanma|kadırga|kalyon|deniz savaş))|piri reis|turgut reis|preveze)", '16. yüzyıl Osmanlı denizciliği: kürekli ve üçgen yelkenli ahşap kadırga, sarık, kaftan, kuşak, pirinç pusula; buharlı gemi, demir gövde yok', TARIH],
  ["(?:nasr?ett?d?d?in|nasreddin|nasrettin) hoca", 'Hoca her sahnede aynı: "a cheerful man in his 60s with a long white beard, a very large round white turban, a long brown robe over a white collarless shirt"; yanında "a small gray donkey" olabilir; kerpiç evli Anadolu köyü, elektrik yok', HOCA],
  ["keloğlan", 'Keloğlan her sahnede aynı: "a cheerful teenage boy with a completely bald round head, a white collarless shirt, a patched brown vest, baggy blue trousers and leather village shoes"; kerpiç evli eski Anadolu köyü, elektrik yok', MASAL],
  ["(?:karagöz(?=.*hacivat)|hacivat)", 'Karagöz "a stout man with a thick round black beard, a tall round hat and a red jacket", Hacivat "a thin man with a pointed upturned beard, a cone-shaped hat and a green robe"; eski İstanbul mahallesi', MASAL],
  ["(?:köroğlu(?! dağ)|dede korkut|deli dumrul|oğuz kağan|ergenekon|bozkurt destan)", 'eski Türk bozkırı ve dağları: keçe çadır, at, kürk kenarlı börk, deri zırh, kavisli kılıç, ok ve yay; barut, tüfek, elektrik yok', "Konu bilinen bir destandır: kahraman ve destanın bilinen sonu değişmez."],
  ["(?:ertuğrul gazi|osman gazi|orhan gazi|(?:ertuğrul|osman) bey(?=.*(?:kayı|obası|söğüt|bizans|beyli[kğ]|tekfur))|sultan alparslan|malazgirt (?:savaş|zafer|meydan)|selçuklu (?:sultan|asker|ordu|devlet|saray|kervansaray|at))", '11.-13. yüzyıl Anadolu\'su: keçe çadır, at, kürk kenarlı börk, deri ve demir pul zırh, yuvarlak kalkan, kavisli kılıç, ok ve yay; barut, tüfek, sarıklı saray yok', TARIH],
  ["(?:titanik|titanic)", 'Nisan 1912, dalgasız, karanlık ve buz gibi Kuzey Atlantik: "a huge black-hulled ocean liner with four tan funnels and rows of lit portholes", ahşap cankurtaran filikaları, uzun yün paltolar; fırtına, büyük dalga, helikopter, yeni gemi yok', TARIH],
  ["(?:pompei\\p{L}*|pompeii|vezüv)", '79 yılı Roma kenti: taş döşeli sokak, boyalı sıvalı duvarlar, tunik, sandalet, yağ kandili; gökten gri kül ve hafif süngertaşı yağar, sokakta lav akmaz', TARIH],
  ["(?:gladyatör|kolezyum|(?:jül|julius) sezar|sezar(?=.*(?:roma|senato|brütüs|kleopatra|lejyon))|roma (?:imparator|lejyon|asker|ordu)|spartaküs|lejyoner)", 'eski Roma: kum zeminli taş arena ya da taş döşeli yol, tunik, deri sandalet, tunç miğfer, kısa kılıç, dikdörtgen kalkan; üzengi, saat, cam pencere yok', ""],
  ["(?:firavun|kleopatra|nefertiti|tutankamon|eski mısır|antik mısır|(?<!(?:kum|kart|kağıt|insan|bardak|lego|domino|buz|şeker)(?:dan|tan|den|ten|lardan|lerden)? )(?:piramit|piramid)\\p{L}* (?:\\p{L}+ ){0,2}?(?:yap|inşa|dik|taş))", 'eski Mısır: beyaz keten etek ve elbise, çıplak ayak ya da saz sandalet, bakır keski, ıslatılmış kum üstünde iple çekilen ahşap kızak, kerpiç rampa, Nil\'de saz tekne; demir alet, vinç yok', ""],
  ["(?:truva|troya)", 'Tunç Çağı: iri taşlı surlar, tunç miğfer, yuvarlak kalkan, mızrak; at "a giant hollow horse built of rough wooden planks on wooden wheels"', "Konu bilinen bir destandır: kahraman ve destanın bilinen sonu değişmez."],
  ["(?:göbeklitepe|taş devri|mağara adam|ilk insanlar(?!.*(?:uzay|ay'|mars|zirve))|neandertal)", 'Taş Devri: post ve deri giysi, taş ve kemik alet, ateş, mağara ya da T biçimli yontulmuş kireçtaşı sütunlar; metal, tekerlek, çömlek, dokuma kumaş yok', ""],
  ["(?:viking)", 'Viking çağı: yün tunik, post pelerin, yuvarlak boyalı ahşap kalkan, boynuzsuz sade demir miğfer, balta, kare yelkenli ince uzun ahşap gemi', ""],
  ["(?:samuray|şogun|ronin)", 'eski Japonya: kimono ve hakama, bağcıklı pul zırh, hafif kavisli kılıç, ahşap tapınak, kâğıt kapı ve fener; ateşli silah, elektrik yok', ""],
  ["(?:birinci|ikinci|1\\.|2\\.|i|ii) dünya savaş", 'dönemin kalın yün üniforması, çelik miğfer, deri bot, toprak siper, tahta kundaklı tüfek; yeni silah, plastik, bayrak ve arma yok', TARIH],
  ["(?:padişah(?! (?:lokum|kebab|kebap|macun|sofra))|yeniçeri|sadrazam|şehzade(?!baş)|hürrem sultan|kanuni sultan|yavuz sultan|osmanlı (?:saray|ordu|asker|sultan))", 'klasik Osmanlı çağı: sarık, uzun kaftan, kuşak, çinili duvar, pirinç şamdan, kavisli kılıç; yeniçerinin başlığı "a tall white felt cap folded down at the back"; fes, elektrik, cam ampul yok', ""],
  ["(?:apollo(?= ?(?:\\d|on bir|görev|astronot|roket|uzay))|neil armstrong|ay'?a (?:ilk|ayak))", '1969 Ay yüzeyi: "a bulky white pressure suit with a round helmet and a gold visor", simsiyah yıldızsız gök, tek yönden sert güneş, keskin gölge, ince gri toz; rüzgâr, alev, bulut yok, toz düz düşer', TARIH],
  ["(?:wright kardeş|orville|wilbur)", '1903 Amerika kıyısı, rüzgârlı boş kumullar: "a fragile biplane of spruce wood and white muslin with two wooden propellers", pilot alt kanatta yüzüstü yatar; koyu yün takım, kasket; kokpit, tekerlek, pist yok', TARIH],
  ["(?:hillary|tenzing|everest\\p{L}* ilk)", '1953 Himalaya: kalın kapüşonlu rüzgârlık, yünlü başlık, sırtta metal oksijen tüpleri ve maske, uzun saplı ahşap buz kazması, kenevir ip; parlak yeni mont, plastik bot yok', TARIH],
  ["(?:arşime[td])", 'MÖ 3. yüzyıl Yunan kenti: tunik ve omuza atılan kumaş, sandalet, taş küvet, mermer sütun, yağ kandili. Arşimet "a man in his 40s with a curly gray beard"; küvette göğsünden aşağısı suyun altında, çıkınca beline keten örtü sarılıdır', TARIH],
  ["kız kulesi(?=.*(?:efsane|yılan|prenses|kral|kehanet|falcı|sepet|sultan))", '"a small white stone tower with a dark conical roof on a tiny rock islet in the middle of a wide blue strait", kürekli kayık, uzun ortaçağ giysileri; köprü, motorlu tekne, gökdelen yok', "Konu bilinen bir efsanedir: efsanenin bilinen yanı ve sonu değişmez."],
  ["kız kulesi", '"a small white stone tower with a dark conical roof on a tiny rock islet in the middle of a wide blue strait"', ""],
  ["(?:ferhat (?:ile|ve) şirin|ferhat(?!.*kardeş)(?=.*(?:şirin için|dağ\\p{L}* del)))", 'eski Anadolu dağları: Ferhat "a strong young man with thick black hair and a short beard, a sweat-stained linen shirt", elinde ağır demir külünk, dik kaya duvarı, kayadan açılan su yolu', "Konu bilinen bir efsanedir: efsanenin bilinen yanı ve sonu değişmez."],
  ["(?:dinozor(?!\\p{L}* (?:kemi|fosil|iskelet|kostüm|oyunca|yumurta kolye))|tyrannosaurus|t-?rex|tireks|velociraptor|triceratops)", 'dinozorun gövdesi yere paralel durur, kalın kuyruğu denge için havada, derisi pullu; T. rex\'in kolları çok kısa ve iki parmaklıdır, üç boynuzlu dinozor dört ayağının üstündedir; boyu yanındaki ağaçla ölçülür, rengi ve derisi her sahnede aynı', ""],
  ["(?:kırmızı başlıklı)", 'kız "a little girl in a bright red hooded cloak with a wicker basket", sık çam ormanı, ahşap kulübe; kurt gerçek bir gri kurttur', MASAL],
  ["(?:pinokyo|pamuk prenses|külkedisi|sindirella|rapunzel|hansel|çirkin ördek|kibritçi kız|çizmeli kedi|bremen mızıka)", 'eski bir Avrupa köyü ya da ormanı, elde dokunmuş sade giysiler, mum ve fener ışığı; kahraman bilinen çizgi filmdeki kılığıyla değil, masaldaki sade hâliyle çizilir', MASAL],
  // Kaynaklar: dergipark.org.tr (Osmanlı erkek modası; Anadolu'nun televizyonla tanışması, 1970-1985), en.wikipedia.org/wiki/Trams_in_Istanbul_(1871-1966), en.wikipedia.org/wiki/Ottoman_clothing.
  ["(?:(?:19)?[56]0|ellili|altmışlı)(?:'?l[ae]r(?![ıi]nd)\\p{L}*|(?:'?l[ıi])? yıllar\\p{L}*)", '1950\'lerin Türkiye\'si: yuvarlak hatlı otomobil, ahşap kasalı radyo, kömür sobası, kasket ya da fötr şapka, yelek, uzun pardösü, diz altı kloş elbise, cam şişe, kese kâğıdı; televizyon, plastik poşet, cep telefonu yok', DONEM],
  ["(?:(?:19)?[78]0|yetmişli|seksenli)(?:'?l[ae]r(?![ıi]nd)\\p{L}*|(?:'?l[ıi])? yıllar\\p{L}*)", '1970\'lerin Türkiye\'si: köşeli hatlı küçük otomobil, ahşap kasalı tüplü televizyon, çevirmeli ev telefonu, geniş yakalı gömlek, paçası genişleyen pantolon, örgü yelek, desenli duvar kâğıdı, soba; cep telefonu, düz ekran, LED ışık yok', DONEM],
  ["(?:(?:19)?90|doksanlı)(?:'?l[ae]r(?![ıi]nd)\\p{L}*|(?:'?l[ıi])? yıllar\\p{L}*)", '1990\'ların Türkiye\'si: tüplü televizyon, kablolu ev telefonu, sokakta telefon kulübesi, kasetçalar, bol kot pantolon, renkli rüzgârlık, köşeli hatlı otomobil; akıllı telefon, düz ekran, LED ışık yok', DONEM],
  ["(?:19[234]0(?:'?l[ae]r(?![ıi]nd)\\p{L}*|(?:'?l[ıi])? yıllar\\p{L}*)|(?:yirmili|otuzlu|kırklı) yıllar\\p{L}*|cumhuriyet'?in ilk yıl|köy enstitü)", '1930\'ların Türkiye\'si: kasket, yelek, yamalı ceket, diz altı sade elbise, başörtüsü, gaz lambası, kara tahta, odun sobası, buharlı tren, at arabası, taş ya da kerpiç ev; televizyon, plastik, asfalt köy yolu yok', DONEM],
  ["eski istanbul(?! (?:kart|fotoğraf|resm|resim|plak))", '1890\'ların İstanbul\'u: ahşap cumbalı evler, taş döşeli yokuş, atlı tramvay, kürekli kayık, gaz lambalı sokak feneri; erkekte kırmızı fes ve koyu uzun ceket, kadında uzun ferace ve ince başörtüsü; otomobil, asfalt, elektrik teli yok', DONEM],
  ["osmanlı(?:'?(?:da|lar|nın)|\\p{L}*)? (?:dönem|zaman|devri|çağı|köy|mahalle|çarşı|imparatorluğu|devleti|esnaf|usta)\\p{L}*|(?<!\\p{L})osmanlı'?da(?!\\p{L})", '1700\'lerin Osmanlı mahallesi: ahşap cumbalı evler, taş döşeli dar sokak, bakır kap, yağ kandili; erkekte sarık, mintan, yelek, kuşak, şalvar; kadında şalvar, uzun entari, sokakta ferace ve ince beyaz yaşmak; fes, elektrik, cam ampul, motorlu araç yok', DONEM],
  ["selçuklu(?!'?(?:da|dan|ya|yı|nın)(?!\\p{L})| (?:üniversite|belediye|ilçe|mahalle|spor|stad))", '13. yüzyıl Anadolu\'su: taş kervansaray, yüksek oymalı taş kapı, turkuaz çini, yün kaftan, kürk kenarlı başlık, deve ve at kervanı, yağ kandili; barut, cam ampul, sarıklı saray yok', TARIH],
  ["(?:antik|eski) yunan|(?:antik )?(?:atina|sparta)lı\\p{L}*(?=.*(?:asker|savaş|filozof|heykelt|çömlekçi|hoplit|tapınak|zeus|yarış|köle|denizci))|sparta(?!küs)|olimpos(?=.*(?:tanrı|zeus|hera|athena|apollon|tapınak|efsane|mitoloji|herkül))", 'antik Yunan: beyaz tunik ve omuza atılan yün kumaş, deri sandalet, mermer sütunlu yapı, kırmızı boyalı çömlek, tunç miğfer ve yuvarlak kalkan, zeytinlik; üzengi, cam pencere, kâğıt yok', ""],
  ["(?:hitit|sümer(?!bank)|babil(?!l)|asurlu|urartu|lidyalı)\\p{L}*|frig(?:ya|li|ler)?(?!\\p{L})(?! vadi)", 'Tunç Çağı\'ndan Demir Çağı\'na Anadolu ve Mezopotamya: kerpiç ev, taş temel, dokuma yün giysi, çıplak ayak ya da deri çarık, tunç alet, kil tablet, öküz arabası; kâğıt, cam pencere, çelik zırh, üzengi yok', ""],
  ["(?:göktürk(?!\\p{L}* (?:mahalle|evleri|semt))|hun (?:asker|atlı|imparator|hükümdar|ordu|savaşçı)|atilla'?nın ordu|mete han|kürşad|bilge kağan|kültigin|cengiz han|moğol (?:asker|ordu|atlı|istila))", 'eski Türk bozkırı ve dağları: keçe çadır, kısa bacaklı at, kürk kenarlı börk, deri ve pul zırh, kavisli yay, ok, kavisli kılıç, yazılı dikili taş; barut, tüfek, elektrik yok', TARIH],
].map(([a, b, c]) => [soz(a), b, c]);
/** Çocukların en çok yazdığı kahramanlar: bedeni ve kılığı baştan bellidir, sahneden sahneye değişmez. Çağıyla birlikte yazılabilir ("Osmanlı sarayında bir vampir"). */
export const VARLIKLAR = [
  ["deniz ?kız(?:ı(?!l)|lar)", 'deniz kızının belden aşağısı balık kuyruğudur, bacağı ve ayağı yoktur: "below the waist one long scaled fish tail ending in a wide fin"; kuyruğunu dalgalandırıp yüzer, karada kayaya oturur, ayakta durmaz ve yürümez; üstünde yosun yeşili dokuma bir bluz vardır'],
  ["korsan(?! (?:taksi|yazılım|kitap|yayın|cd|site))", 'korsan 1700\'lerdendir: üç köşeli şapka ya da baş bezi, keten gömlek, deri kuşak, kısa kavisli kılıç, üç direkli ahşap yelkenli; motor ve çelik gövde yok'],
  ["(?:kovboy(?! (?:şapka|çizme))|vahşi batı)", '1880\'lerin kovboy kasabası: geniş kenarlı şapka, deri yelek, boyun bezi, çizme, ahşap yapılar, toprak yol; motorlu araç, asfalt, elektrik direği yok'],
  ["(?:şövalye(?! yüzü)|orta ?çağ)", 'ortaçağ Avrupa\'sı: zincir örgü ve düz çelik zırh, yün pelerin, uzun düz kılıç, taş kale, meşale; ateşli silah, elektrik yok; zırhlı biri ağır adımla yürür, zırhı her sahnede aynıdır'],
  ["zombi", 'zombi ağır aksak yürür, bir ayağını sürür; derisi gri, giysisi yırtık ve tozludur; kan, açık yara, kopuk uzuv gösterilmez'],
  ["vampir(?! yarasa)", 'vampir solgun yüzlü, geriye taranmış koyu saçlı, uzun koyu paltolu, sivri iki dişli biridir; yalnız gece ya da kapalı yerde görünür; ısırma ve kan gösterilmez'],
  ["kurt ?adam", 'kurt adam iki ayağı üstünde duran, kurt başlı, gri tüylü, yırtık pantolonlu bir yaratıktır; boyu ve tüyü her sahnede aynıdır, insandan kurda dönüşme aynı sahnede gösterilmez'],
  ["(?:uzaylı|ufo)", 'uzaylı her sahnede aynıdır, boyu, derisinin rengi, gözleri ve parmakları konuda ne yazıyorsa öyle, karakter ya da ikinci alanında yazılır ("a waist-high alien with smooth pale green skin, [göz sayısı] and three long fingers")'],
  ["(?:hayalet(?! (?:ağ|gemi|şehir|kasaba|köy|yazar)))", 'hayalet yarı saydamdır, ardındaki duvar içinden görünür, gölgesi yoktur, ayakları yere değmeden süzülür'],
  ["mumya", 'mumya baştan ayağa sararmış keten şeritlerle sarılıdır, kollarını hafif öne uzatıp ağır yürür; şeritlerin altından yalnız gözleri görünür, çürüme gösterilmez'],
  ["(?:tek ?boynuz|unicorn)", 'tek boynuzlu at dört bacaklı beyaz bir attır, alnının ortasında tek düz sarmal boynuzu vardır, kanadı yoktur'],
  ["(?:kanatlı at|pegasus)", 'kanatlı at dört bacaklı bir attır, omuzlarından iki büyük tüylü kanat çıkar; uçarken kanatlar birlikte iner kalkar, bacaklar koşar gibi bükülür'],
  ["ninja", 'ninja koyu pamuklu giysi, parmağı ayrık bez ayakkabı ve yüzünün altını örten bez takar, yalnız gözleri görünür; alçak ve sessiz hareket eder'],
  ["şahmeran", 'şahmeranın belden yukarısı taçlı, uzun siyah saçlı bir kadın, aşağısı pullu tek bir yılan gövdesidir: "below the waist one long thick snake body covered in green and gold scales"; bacağı yoktur, kıvrılarak ilerler, yüzü iyidir'],
  ["(?:anka(?! ?ra)(?: kuşu)?|zümrüdüanka|simurg)(?!\\p{L}*ra)", 'anka kuşu bir insandan büyüktür: kartal gagalı, kızıl ve altın tüylü, kuyruğunda üç uzun tüy vardır; iki kanat birlikte iner kalkar, tüyleri her sahnede aynı renktir'],
  ["peri(?:ler|si|yi|nin|ye|yle)?(?!\\p{L})(?! baca)", 'peri bir karış boyundadır, sırtında dört saydam yusufçuk kanadı vardır, yaprak yeşili sade bir elbise giyer; havada süzülür, ölçüsü yanındaki çiçekten ve elden okunur'],
  ["(?:lambanın cini|lambadan çıkan cin|cin\\p{L}* (?:\\p{L}+ ){0,3}lamba|lamba\\p{L}* (?:\\p{L}+ ){0,3}cin(?:i|den)?(?!\\p{L}))", 'lambanın cini bakır tenli, iri omuzlu, küçük beyaz sarıklı ve gülümseyen bir adamdır; belden aşağısı lambanın ağzına inen dumandır, bacağı yoktur; pirinç lamba avuç kadardır, hep aynı elde durur'],
  ["tepegöz", 'tepegöz insandan iki kat uzun bir devdir, alnının ortasında tek ve iri bir gözü vardır, iki yanında göz yoktur; post giyer, kalın bir sopa taşır'],
  ["(?:yeti(?!ş|m|n|r|s|k)|koca ?ayak)", 'yeti iki ayağı üstünde yürüyen, insandan uzun, baştan ayağa uzun tüylü bir yaratıktır: karda beyaz, ormanda kahverengi, her sahnede aynı renk; yüzü ve avuçları çıplak gri deridir, iri ayak izi bırakır'],
  ["medusa", 'Medusa yeşilimsi tenli bir kadındır, başında saç yerine ince canlı yılanlar vardır; bakışını gören taş kesilir: önce eli, sonra bütün bedeni gri taşa döner'],
  ["(?:minotor|minotaur)", 'minotor boğa başlı, insan gövdeli bir yaratıktır: iki kalın boynuz, geniş omuz, iki kol, iki bacak; taş duvarlı labirentte yaşar'],
  ["(?:poseidon|neptün(?! gezegen))", 'Poseidon uzun beyaz sakallı, iri yarı, göğsüne kumaş atılı bir adamdır, elinde üç dişli uzun bir mızrak vardır; denizden belinden yukarısı çıkar, dalgalar kolunun yönüne kalkar'],
  ["zeus", 'Zeus beyaz sakallı, güçlü, beyaz kumaşa sarılı bir adamdır, elinde parlayan bir şimşek tutar; bulutların üstündeki mermer sütunların önünde durur'],
  ["noel baba", 'Noel Baba beyaz sakallı, tombul, yuvarlak gözlüklü yaşlı bir adamdır: beyaz kürk kenarlı kırmızı palto ve başlık, siyah kemer, siyah çizme, sırtında kahverengi çuval; kızağını ren geyikleri çeker'],
  ["(?<!mutfak )(?<!temizlik )robot(?!ik|\\p{L}* (?:süpürge|kol))", 'robotun tarifi, kahraman değilse "ikinci" alanında, boyu, gövdesinin rengi ve gözlerinin ışığıyla yazılır ("a human-sized dented grey steel robot with a round head and two glowing amber eyes"); derisi, dudağı ve dişi yoktur; işi olan her sahnede yalnız eli değil bütün bedeni görünür'],
  ["cadı(?!r)", 'cadı sivri siyah şapkalı, koyu yün pelerinlidir; süpürgeyle uçarken sapa ata biner gibi oturur ve iki eliyle sapı tutar'],
].map(([a, b]) => [soz(a), b]);
// "Köylülerin hayalet sandığı ışık": seyircinin yanlış sandığı varlık çizilmez.
const SANILAN = /(?<!\p{L})(?:san(?:ır|dığı|dı|ıyor|an|ılan|ıp)|zannet)\p{L}*|(?<!\p{L})(?:hayalet|vampir|zombi|uzaylı|cadı|korsan|mumya|ninja|şövalye|kovboy|deniz ?kızı|yeti|peri|cin|medusa|zeus|noel baba|şahmeran)\p{L}*\s+(?:değil|gibi|kadar|misali)(?!\p{L})/u;
// "Titanik maketi yapan dede", "Apollo adlı köpek", "Sezar salatası", "Cadılar Bayramı", "korsan kostümlü çocuk": söz bir adın, eşyanın, kılığın ya da gösterinin içindedir; konu bugünde geçer.
const BUGUNKU = new RegExp(`(?<!\\p{L})(?:${["kostüm", "kılığı(?:nda|na|ndaki)(?!\\p{L})", "kıyafet(?:li|i(?:yle|nde|ni)?)(?!\\p{L})(?! değiş)", "maskesi", "maket", "oyunca(?:k(?!ç)|ğ)", "oyunu(?!n)", "heykel(?!t)(?!\\p{L}* (?:\\p{L}+ )?(?:yont|yap|oy|dik|inşa))", "biblo", "figürü", "kukla", "gölge oyun", "çıkartma", "poster", "afiş", "dövme(?:si|li)(?!\\p{L})",
  "satranç (?:taş|takım)", "lego", "puzzle", "yapboz", "film", "sinema", "tiyatro", "dizisi", "çizgi roman", "konser", "festival", "partisi", "cadılar bayram", "lunapark", "(?:adlı|adında|isimli|ismini|lakaplı)(?!\\p{L})", "adını (?:ver|koy)", "makyajı(?!n)", "saç model"].join("|")})`, "u");
// Çağın kendisini bugüne taşıyan sözler: müzedeki mumya yine mumyadır, müzedeki Truva atı Tunç Çağı değildir.
const BUGUNDEN = new RegExp(`(?<!\\p{L})(?:${["müze", "sergi", "arkeolog", "kazı(?:da|sı|cı|lar)", "turist", "tur rehber", "gezisi", "harabe", "kalıntı", "ören ?yeri", "üniversite", "lisesi", "okul", "öğretmen", "caddesi", "sokağı(?!n)", "mahallesi(?!n)", "bulvarı", "mehmet köprü", "hastane", "metro(?!\\p{L}*pol)", "otobüs", "taksi", "minibüs", "feribot", "belediye", "stadyum", "stadı", "otel", "plaj",
  "telefon", "televizyon", "bilgisayar", "internet", "selfie", "öğrenci(?!\\p{L})"].join("|")})`, "u");
// "Wright kardeşler gibi uçak yapan çocuk": ad yalnız benzetmedir, çocuk 1903'te yaşamaz. "Pompei'yi gezen aile" de bugündedir.
const BENZEYEN = /^\p{L}*(?:['’]\p{L}+)?(?:(?:\s+\p{L}+)?\s+(?:gibi|misali|kadar)(?!\p{L})|(?<=[ıiuü])\s+(?:gez|ziyaret)\p{L}*)/u;
// "Hitit tabletini bulan çocuk", "Osmanlı ustasının yaptığı köprüyü onaran adam": çağ yalnız eşyanın yaşıdır, kişi bugündedir. "Osmanlı döneminde saat onaran usta" o çağdadır.
const YADIGAR = /^(?:(?![dt][ae]).{2}(?:\s+(?:altın|eski|taş|tunç|kayıp|gizli))?\s+(?:tablet|mezar|hazine|heykel|sikke|çömlek|vazo|yüzü[kğ]|kılı[cç]|sandı[kğ]|kita[bp]|harita|mektu[bp]|köprü|çeşme|han|hamam|konak|konağ|kalkan|para)\p{L}*|.{2}\s+(?:yap|yaz|dik|bırak|göm|sakla|doku|oy)\p{L}*(?:[ıiuü]|an|en)\s+\p{L}+)\s+(?:bul|onar|sat|ara(?!b)|tamir|restore|çal|kazı)\p{L}*/u;
const KALMA = /(?<!\p{L})(?:adlı|adında|isimli|lakaplı|kalma|kalan|kalmış|mezunu|bulun(?:an|du|uyor)|tarzı|stili|mutfağı|yemekleri|müzesi|müzede|müzeye|kazı(?:da|sı|cı)|arkeolog|turist|harabe|kalıntı|antika\p{L}*|torunu|hakkında|anlat\p{L}*|dizisi|film(?:inde|inin|i\s+çek)\p{L}*|kostüm\p{L}*|parti(?:si|sinde)|temalı|marşı|motifi|kaset\p{L}*|plak\p{L}*|nostalji\p{L}*|muhtar\p{L}*|müziği|müzikleri|şarkıları|şarkısı)(?!\p{L})/u;
/** Konuda adı geçen bilinen kişi, masal ya da çağ: { gorunum, hikaye }; yoksa null. */
export const cagi = (konu) => {
  const k = taninanOlay(konu)?.cag || kucuk(konu), bilinen = Boolean(taninanOlay(konu)), kilik = !bilinen && BUGUNKU.test(k);
  // Yazılan yıl kesindir: "1970'lerde sinema makinisti" kılık ya da gösteri değildir. "1970'lerden kalma radyo" bugündedir.
  const satir = CAGLAR.find(([r]) => { const m = k.match(r); return m && (bilinen || !BENZEYEN.test(k.slice(m.index + m[0].length)) && !YADIGAR.test(k.slice(m.index + m[0].length - 2))); }), yazili = satir?.[2] === DONEM && !KALMA.test(k), ad = (kilik && !yazili) || (satir?.[2] === DONEM && KALMA.test(k)) ? null : satir, bugun = !bilinen && !yazili && BUGUNDEN.test(k);
  // Bugünün içindeki masal kahramanı ("Nasreddin Hoca otobüse biniyor") görünüşünü korur, köyünü bırakır.
  const x = !ad || !bugun ? ad : [MASAL, HOCA].includes(ad[2]) && ad[1].includes('"') ? [ad[0], ad[1].replace(/[^"]*$/, ""), ""] : null, v = kilik || SANILAN.test(k) ? null : VARLIKLAR.find(([r]) => r.test(k));
  return x || v ? { gorunum: [x?.[1], v?.[1]].filter(Boolean).join(". "), hikaye: x?.[2] || "", adli: Boolean(x) } : null;
};
/** Konunun geçtiği yıl: gerçek olayın dönemi ya da bilinen çağ ("1453 baharı", "16. yüzyıl", "eski Roma"); belli değilse null. */
const ESKI_CAG = [[/tunç çağı|taş devri|eski (?:mısır|roma)|mö \d|antik/, 0], [/viking|ortaçağ/, 1000], [/bozkırı/, 1200], [/round white turban/, 1300], [/kaftan|eski japonya|sarıklı/, 1600], [/eski (?:anadolu|istanbul|bir avrupa)|wicker basket/, 1800], [/dönemin kalın yün üniforması/, 1940]];
// Çağında henüz olmayan şey, Türkçe metinde: icat edildiği ya da o topraklara geldiği yıl. Domates, patates, mısır Amerika'dan sonra gelir; "Mısır" ülkesi ve "mısır" bitkisi yalnız "mısır tarlası, koçanı" ile ayrılır.
const ICATLAR = [
  [2007, "akıllı telefon\\p{L}*|drone\\p{L}*|sosyal medya\\p{L}*"], [1994, "cep telefon\\p{L}*|internet\\p{L}*"], [1950, "bilgisayar\\p{L}*|naylon\\p{L}*"], [1935, "televizyon\\p{L}*"], [1920, "radyo\\p{L}*"], [1903, "uça[kğ](?!urtma)\\p{L}*|helikopter\\p{L}*"], [1900, "otobüs\\p{L}*"],
  [1886, "otomobil\\p{L}*|kamyon\\p{L}*|motosiklet\\p{L}*"], [1882, "ampul\\p{L}*|elektri[kğ]\\p{L}*"], [1878, "telefon\\p{L}*"], [1840, "fotoğraf\\p{L}*|kamera\\p{L}*"], [1827, "kibrit\\p{L}*"], [1817, "bisiklet\\p{L}*"], [1825, "tren(?:in|i|e|de|den|le|ler\\p{L}*)?|lokomotif\\p{L}*"], [1783, "(?:sıcak\\s+hava|uçan)\\s+balon\\p{L}*"],
  [1608, "dürbün\\p{L}*|teleskop\\p{L}*"], [1550, "domates\\p{L}*|patates\\p{L}*|mısır\\s+(?:tarla|koçan|ekme|taneler)\\p{L}*|çikolata\\p{L}*|tütün\\p{L}*"], [1530, "tabanca\\p{L}*|tüfe[kğ]\\p{L}*"], [1290, "gözlü[kğ]\\p{L}*"], [1250, "barut\\p{L}*|top\\s+(?:atış|mermi|gülle)\\p{L}*"],
].map(([y, r]) => [y, new RegExp(`(?<!\\p{L})(?:${r})(?!\\p{L})`, "u")]);
/** O yılda olmayan ilk şeyin adı; yoksa "". */
const icatsiz = (yil, metin) => { const m = kucuk(metin); for (const [y, r] of ICATLAR) { const x = yil < y && m.match(r)?.[0]; if (x) return x; } return ""; };
/** Hikâyenin sözlerinde, konunun çağında olmayan şey. Konuyu yazan kendisi istediyse ("Fatih telefonla konuşuyor") sorulmaz. */
export const cagDisiSoz = (konu, metinler) => { const yil = cagYili(konu); return yil === null ? "" : (metinler || []).map((x) => icatsiz(yil, x)).find(Boolean) || ""; }; // gerçek olayların kendi bilgisi bu listeyle çelişmez (testte)
export const cagYili = (konu) => {
  const yil = hamYil(konu);
  return yil !== null && !gercekOlay(konu) && icatsiz(yil, konu) ? null : yil;
};
const hamYil = (konu) => {
  const g = gercekOlay(konu), c = g ? null : cagi(konu), x = kucuk(g ? g.donem : c && (c.adli || !BUGUNDEN.test(kucuk(konu))) ? c.gorunum : ""); // kovboy, şövalye, korsan da yılını söyler
  if (!x) return null;
  const yil = x.match(/(?<!\d)(1\d{3}|20\d{2})(?!\d)/)?.[1], yy = x.match(/(?<!\d)(1\d)\. yüzyıl/)?.[1];
  return yil ? Number(yil) : /79 yılı/.test(x) ? 79 : yy ? yy * 100 - 50 : ESKI_CAG.find(([r]) => r.test(x))?.[1] ?? null;
};
// "Eczane poşetindeki şişe" (180. deneme, 1888): çağında olmayan eşya kareye girerse film inandırıcılığını yitirir. Her satır: eşyanın yaygınlaştığı yıl, adı, o çağdaki karşılığı.
// Çoğul eki korunur: "a light bulb" tek lambadır, "light bulbs" lambalardır.
const CAG_DISI = [
  [2007, /\b(?:smartphone|(?:cell|mobile)\s?phone)(s?)\b/gi, "corded telephone$1"], [2000, /\b(?:flat-?\s?screen\s+(?:tv|television|monitor)|flat-?\s?screen)(s?)\b/gi, "boxy tube television$1"], [2000, /\bLED\s+(?:light|lamp|strip)(s?)\b/g, "light bulb$1"], [1990, /\blaptop(s?)\b/gi, "typewriter$1"], [1950, /\b(?:television|tv)\s+set(s?)\b|\btelevisions?\b/gi, "wooden radio"],
  [1950, /\b(?:plastic|nylon|polyester)\s+(?:shopping\s+)?bag(s?)\b/gi, "woven basket$1"], [1950, /\b(?:plastic|nylon|polyester|vinyl)\s+(?=bottles?\b)/gi, "glass "], [1950, /\b(?:plastic|vinyl)\b/gi, "wooden"], [1950, /\b(?:nylon|polyester)\b/gi, "linen"],
  [1550, /\btomato(?:es)\b/gi, "onions"], [1550, /\btomato\b/gi, "onion"], [1550, /\bpotato(?:es)\b/gi, "turnips"], [1550, /\bpotato\b/gi, "turnip"], [1550, /\bcorn\s?(?=(?:field|stalk)s?\b)/gi, "wheat "],
  [1950, /\b(?:jeans|denim\s+(?:trousers|pants))\b/gi, "wool trousers"], [1950, /\b(?:t-?shirt|hoodie|sweatshirt)(s?)\b/gi, "linen shirt$1"], [1950, /\b(?:sneakers|trainers|running\s+shoes)\b/gi, "leather shoes"], [1950, /\bbaseball\s+cap(s?)\b/gi, "cloth cap$1"], [1950, /\bbackpack(s?)\b/gi, "cloth sack$1"],
  [1925, /\bzippers\b/gi, "rows of buttons"], [1925, /\bzipper\b/gi, "row of buttons"], [1925, /\bzipped\b/gi, "buttoned"], [1925, /\bneon\s+(?:light|sign)(s?)\b/gi, "oil lamp$1"], [1920, /\b(?:asphalt|tarmac)(?:ed)?\b/gi, "packed dirt"], [1915, /\bwrist\s?watch\b/gi, "pocket watch"],
  [1910, /\bflashlight(s?)\b/gi, "oil lantern$1"], [1905, /\bheadlight(s?)\b/gi, "brass lamp$1"], [1885, /\bstreet\s?(?:light|lamp)(s?)\b/gi, "oil street lamp$1"], [1885, /\b(?:light\s*bulb|electric\s+(?:light|lamp|bulb))(s?)\b/gi, "oil lamp$1"], [1890, /\bcardboard\b/gi, "wooden"], [1850, /\bconcrete\b/gi, "stone"], [1700, /\b(?:steering|ship['’]s)\s+wheel(s?)\b/gi, "wooden tiller$1"],
];
const MODERN = /\bmodern\s+(?=[a-z])/gi, ARABA_KOLU = /\bsteering\s+wheel\b/gi;
// Yeni sözün başına im konur: "An asphalt road" "A packed dirt road", "a tomato" "an onion" olur; başka hiçbir "a", "an" değişmez.
const IM = "\u0001", imle = (t, r, z) => t.replace(r, (w, ...n) => { const y = z.replace("$1", typeof n[0] === "string" ? n[0] : ""); return IM + (/^[A-Z][a-z]/.test(w) && y ? y[0].toUpperCase() + y.slice(1) : y); });
const imsiz = (t) => t.replace(new RegExp(`\\b([Aa])n?(\\s+)${IM}+([a-z])`, "g"), (_, a, b, h) => `${a}${/[aeiou]/.test(h) ? "n" : ""}${b}${h}`).replaceAll(IM, "");
const cagaCevir = (x, yil, arabali) => (typeof x !== "string" ? x : imsiz([...(yil < 1950 ? [[0, MODERN, ""]] : []), ...(arabali ? [[0, ARABA_KOLU, "upright steering crank"]] : []), ...CAG_DISI.filter(([y]) => yil < y)].reduce((t, [, r, z]) => imle(t, r, z), x)));
// 1888 filminde otomobil bir sahnede "three-wheeled vehicle", ötekinde "the machine" idi: her sahnede başka araba çizilir, ilk sahnede yalnız kadının yüzü görünürdü.
const ILK_ARABA = /\b(?:the|her|his|an?)\s+(?:(?:three|four)-wheeled\s+|strange\s+|new\s+|open\s+|heavy\s+|old\s+|metal\s+|noisy\s+)*(?:motor\s?wagen|motor\s?car|automobile|vehicle|machine|car)\b(?!['’]s)/gi, KOSEDE_TEKER = /\bwheels?\b[^.]*\b(?:corner|edge)\b/i, SURER = /\bsteering\b|\b(?:drives|steers|jolts|rolls)\b/i, CEKIM = /\b(?:shot|close-?up|push-in|tracking)\b/i;
const ilkAraba = (m, i) => {
  if (!m.match(ILK_ARABA)) return m;
  let kac = 0;
  const c = m.split(/(?<=[.!?])\s+/).map((z) => (CEKIM.test(z) ? z : z.replace(ILK_ARABA, (w) => (kac++ ? "the motor carriage" : "the open dark green three-wheeled motor carriage with thin spoked wheels, a high bench seat and no roof").replace(/^t/, w[0] === w[0].toUpperCase() ? "T" : "t"))));
  if (i || !SURER.test(m)) return c.join(" ");
  return [...c.filter((z) => !CEKIM.test(z) && !KOSEDE_TEKER.test(z)), "Medium wide tracking shot from the front left, moving back at the same speed, eye-level, the motor carriage and its driver whole in the frame."].join(" ");
};
/** Görüntü paketi: çağında olmayan eşya o çağın eşyasına döner. Çağı bilinmeyen konuya dokunulmaz. */
export const cagaUygun = (p, konu = "") => {
  const yil = cagYili(konu);
  if (yil === null || !Array.isArray(p?.sahneler)) return p;
  const arabali = yil >= 1885 && yil < 1895 && /otomobil/.test(kucuk(konu)); // ilk otomobil üç tekerleklidir (louwmanmuseum.nl)
  const f = (x) => cagaCevir(x, yil, arabali), a = (x, i) => (arabali && typeof x === "string" ? ilkAraba(f(x), i) : f(x)), k = (y) => (y && typeof y === "object" ? { ...y, tarif: f(y.tarif), ad: f(y.ad) } : y);
  const q = { ...p, karakter: f(p.karakter), dunya: a(p.dunya, 1), ikinci: k(p.ikinci), ucuncu: k(p.ucuncu), nesne: k(p.nesne), sahneler: p.sahneler.map((x, i) => (x && typeof x === "object" ? { ...x, ...(x.yer ? { yer: a(x.yer, 1) } : {}), prompt: a(x.prompt, i), ara: f(x.ara) } : x)) };
  return JSON.stringify(q) === JSON.stringify(p) ? p : q;
};
const DIREKSIYON = { "": "dümen kolu", u: "dümen kolunu", unu: "dümen kolunu", un: "dümen kolunun", unun: "dümen kolunun", a: "dümen koluna", una: "dümen koluna", da: "dümen kolunda", unda: "dümen kolunda" };
/** Hikâye: "eczane poşeti", 1888 arabasının "direksiyonu", "asfalt yol". */
export const cagaUygunHikaye = (h, konu = "") => {
  const yil = cagYili(konu), x = yil !== null && yil < 1950 && h && typeof h === "object" ? JSON.stringify(h) : "";
  if (!x) return h;
  const y = x.replace(/(?<!\p{L})(P|p)oşet(?=\p{L}*)/gu, (_, b) => (b === "P" ? "Sepet" : "sepet")).replace(/(?<!\p{L})(P|p)lastik\s+şişe/gu, (_, b) => (b === "P" ? "Cam şişe" : "cam şişe")).replace(/(?<!\p{L})(P|p)lastik(?!\p{L})/gu, (_, b) => (b === "P" ? "Tahta" : "tahta")).replace(/(?<!\p{L})asfalt(?=\s+yol)/gu, () => (yil < 1920 ? "toprak" : "asfalt")).replace(/(?<!\p{L})direksiyon(unun|unu|una|unda|un|u|da|a|)(?!\p{L})/gu, (w, ek) => (yil < 1895 ? DIREKSIYON[ek] : w));
  return y === x ? h : JSON.parse(y);
};
/** Hikâye yazarına. */
export const cagSatiri = (konu) => (cagi(konu)?.hikaye ? `${cagi(konu).hikaye}\n` : "");
/** Görüntü yönetmenine: ünlü ad görüntü modeline gitmez, yerine görünüşü yazılır. */
export const cagGorunumu = (konu) => (cagi(konu) ? `Konunun bilinen görünüşü, karakter, dünya ve bütün sahneler buna uyar: ${cagi(konu).gorunum}.${cagi(konu).adli ? " Bilinen kişinin adını hiçbir alanda yazma, görünüşünü anlat." : ""}\n` : "");
const YASANMIS_SOZU = "Bu olay GERÇEKTEN YAŞANDI.";
/** Rivayet, efsane ve fıkra "gerçekten yaşandı" diye anlatılmaz. */
export const rivayetce = (metin, olay) => (olay?.rivayet ? metin.replace(YASANMIS_SOZU, `Bu, ${olay.rivayet}.`).replace("bu olay gerçekten yaşandı", `bu, ${olay.rivayet}`).replace("Bu hikâye gerçek bir olaydan esinlendi, görüntüler", `Kaynak: ${olay.rivayet}. Görüntüler`) : metin);

export const TANINAN_IZI = [ICATLAR.join(), String(icatsiz), String(cagDisiSoz), String(hamYil), String(cagYili), ESKI_CAG.join(), CAG_DISI.join(), MODERN, ARABA_KOLU, String(imle), String(imsiz), String(cagaCevir), ILK_ARABA, KOSEDE_TEKER, SURER, CEKIM, String(ilkAraba), String(cagaUygun), JSON.stringify(DIREKSIYON), String(cagaUygunHikaye), JSON.stringify(TANINANLAR.map((x) => [x.ad, x.olgular, String(x.kalip), String(x.serbest)])), CAGLAR.map(String).join(), String(KALMA), VARLIKLAR.map(String).join(), String(taninanOlay), String(SANILAN), String(BUGUNKU), String(BUGUNDEN), String(BENZEYEN), String(YADIGAR), String(cagSatiri), String(cagGorunumu), String(rivayetce)].join();
