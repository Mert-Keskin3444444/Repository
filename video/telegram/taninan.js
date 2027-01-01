/**
 * Mert'in elle yazdığı, herkesin bildiği konular: "Fatih İstanbul'u fethediyor", "Nasreddin Hoca göle maya çalıyor", "kağnıyla cephane taşıyan kadın".
 * Yazar bunları da her konu gibi işliyordu: sürpriz bir "Aslında" finali uyduruyor, çağını bilmediği için fes, tüfek ya da elektrik direği koyuyordu.
 *
 * TANINANLAR: konu olayın KENDİSİYSE gercek.js'teki yaşanmış olaylar gibi yalnız bu beş bilgi anlatılır (en az iki kaynaktan; kaynakların anlaşamadığı ayrıntı girmedi).
 * CAGLAR: konuda adı geçen kişi, masal kahramanı ya da çağ. Olay serbesttir, yalnız görünüş ve bilinen sonuç korunur.
 * Kalıplar izin listesidir: tanınmayan konuda hiçbir şey yazılmaz. Yaşayan kimse ve felaket kurbanının ölümü olgulara girmez.
 */
import { GERCEK_OLAYLAR, gercekOlay } from "./gercek.js";
import { K, tembel, kalipYaz } from "./tembel.js";
const soz = (x) => kalipYaz(`(?<!\\p{L})(?:${x})`, "u");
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
  {
    ad: "Newton", cag: "newton elma ağacının altında", kalip: ["newton", "elma\\p{L}*|yer ?çekimi\\p{L}*"], serbest: "isaac|newton|elma|ağa[cç]|yer ?çek|yerçek|çekim|yer|düş|altında|bahçe|nasıl|bul|keşf|kafa|baş|genç",
    olgular: ["Salgın yüzünden okulu kapanınca genç Newton annesinin çiftliğine döndü", "Bahçede elma ağaçlarının gölgesinde düşüncelere dalmıştı", "Newton'un önünde bir elma daldan kopup dümdüz yere indi", "Elma neden yana ya da yukarı değil de hep yere düşüyordu", "Newton elmayı yere çeken gücün Ay'ı da tuttuğunu düşündü"],
    kaynak: ["https://history.com/news/did-an-apple-really-fall-on-isaac-newtons-head", "https://physicsworld.com/a/newtons-apple-the-birth-of-a/", "https://nationaltrust.org.uk/visit/nottinghamshire-lincolnshire/woolsthorpe-manor/history-of-woolsthorpe-manor"],
  },
  {
    ad: "Diyojen", cag: "diyojen", kalip: ["diyojen|diogenes", "iskender\\p{L}*|gölge\\p{L}*"], serbest: "diyojen|diogenes|büyük|iskender|gölge|etme|başka|ihsan|iste|güneş|fıçı|küp|filozof|karşılaş|cevap|çekil|kral|genç|ne",
    olgular: ["Filozof Diyojen yere uzanmış, sakin sakin güneşleniyordu", "Büyük İskender kalabalık askerleriyle onun yanına geldi", "İskender, Diyojen'e ne dilerse yapacağını söyledi", "Diyojen yerinden bile kalkmadan başını hafifçe kaldırdı", "Diyojen'in tek dileği vardı: güneşimin önünden çekil"],
    kaynak: ["https://www.livius.org/sources/content/plutarch/plutarchs-alexander/alexander-and-diogenes/", "https://en.wikipedia.org/wiki/Diogenes_and_Alexander"],
  },
  {
    ad: "İskender", cag: "büyük iskender", kalip: ["(?:büyük )?iskender(?!\\p{L}*(?:un|iye))", "bukefalos\\p{L}*|at(?:ı|ını|ına|la|ıyla)?(?!\\p{L})|gölge\\p{L}*"], serbest: "büyük|genç|küçük|iskender|bukefalos|at|vahşi|azgın|ehli|sakin|terbiye|gölge|kork|bin|çocuk|nasıl|siyah|kimse|baba|filip",
    olgular: ["Çocuk İskender'in babasına satılık, azgın bir at getirdiler", "At şahlanıyor, kimseyi sırtına yaklaştırmıyordu", "İskender atın kendi gölgesinden korktuğunu fark etti", "Dizgini tutup atı güneşe doğru çevirdi, gölge arkada kaldı", "İskender sakinleşen atın sırtına atlayıp dörtnala sürdü"],
    kaynak: ["https://www.livius.org/sources/content/plutarch/plutarchs-alexander/alexander-and-bucephalus/", "https://www.worldhistory.org/Bucephalus/"],
  },
  {
    ad: "Graham Bell", cag: "graham bell", kalip: ["graham bell|bell(?='| ilk| telefon)", "telefon\\p{L}*"], serbest: "alexander|graham|bell|ilk|telefon|görüşme|konuşma|icat|icad|bul|nasıl|ara|watson|yardımcı|mucit",
    olgular: ["Graham Bell atölyesinde sesi telden geçirecek bir alet yapıyordu", "Yardımcısı Watson telin öbür ucunda, yan odada bekliyordu", "Graham Bell aletin ağızlığına eğilip Watson'ı yanına çağırdı", "Watson duvarın ardından bu sesi aletten duydu", "Koşup gelen Watson, Graham Bell'e her sözü duyduğunu söyledi"],
    kaynak: ["https://www.loc.gov/collections/alexander-graham-bell-papers/articles-and-essays/collection-highlights/", "https://history.ieee.org/programs/ieee-global-museum/the-telephonic-bell/", "https://blog.oup.com/2012/03/alexander-graham-bell-first-telephone-call/"],
  },
  {
    ad: "Edison", cag: "edison", kalip: ["edison", "ampul\\p{L}*|lamba\\p{L}*"], serbest: "thomas|edison|ampul|lamba|ilk|icat|icad|bul|nasıl|dene|yan|ışık|elektrik|mucit|sabah|gece|bin|kez|başarısız",
    olgular: ["Edison'un denediği teller camın içinde hemen yanıp kopuyordu", "Yüzlerce ayrı malzemeyi tek tek denedi", "Edison sonunda sıradan bir pamuk ipliğini fırında kömürleştirdi", "İpliği cam ampulün içine yerleştirip havasını boşalttı", "Edison'un ampulü o gece saatlerce sönmeden yandı"],
    kaynak: ["https://ethw.org/Edison%27s_Incandescent_Lamp", "https://www.nps.gov/edis/forkids/the-electric-light-system-phonograph-motion-pictures.htm", "https://edison.rutgers.edu/life-of-edison/biographical-essays/lighting/the-carbon-filament-lamp"],
  },
  {
    ad: "Galileo", cag: "galileo", kalip: ["galil(?:eo|e)(?!\\p{L}*n? denizi)", "teleskop\\p{L}*|jüpiter\\p{L}*|uydu\\p{L}*"], serbest: "galile|teleskop|jüpiter|uydu|ay|gök|yıldız|bak|gör|keşf|bul|ilk|nasıl|gece|dört|gezegen",
    olgular: ["Galileo kendi yaptığı teleskobu bir kış gecesi Jüpiter'e çevirdi", "Gezegenin yanında üç küçük ışık noktası gördü", "Galileo her gece aynı yere bakıp noktaları deftere çizdi", "Noktalar her gece Jüpiter'in yanında yer değiştiriyordu", "Galileo'nun yıldız sandığı noktalar Jüpiter'in uydularıydı"],
    kaynak: ["https://www.nasa.gov/history/410-years-ago-galileo-discovers-jupiters-moons", "https://education.nationalgeographic.org/resource/galileo-discovers-jupiters-moons/", "https://www.dlr.de/en/research-and-transfer/projects-and-missions/juice/the-large-moons-of-jupiter-galilean-moons/galilean-moons"],
  },
  {
    ad: "Yunus Emre", cag: "yunus emre", kalip: ["yunus emre", "odun\\p{L}*|dergah\\p{L}*|taptuk\\p{L}*|tapduk\\p{L}*"], serbest: "yunus|emre|odun|dergah|tapt?duk|taptuk|tapduk|eğri|düz|düzgün|taşı|getir|kırk|yıl|sırt|orman|kapı|neden|hiç",
    olgular: ["Yunus Emre dergâha her gün dağdan odun taşırdı", "Yıllar geçti, sırtındaki yükten bir gün bile yakınmadı", "Yunus Emre'nin getirdiği odunların içinde tek eğri dal yoktu", "Şeyhi Taptuk Emre ormanda hiç eğri odun yok mu diye sordu", "Yunus Emre bu kapıdan odunun bile eğrisi giremez dedi"],
    kaynak: ["https://islamansiklopedisi.org.tr/yunus-emre", "https://dergipark.org.tr/en/download/article-file/2221122"],
  },
  {
    ad: "Kral Midas", cag: "kral midas", kalip: ["midas", "altın\\p{L}*|dokun\\p{L}*|dilek\\p{L}*|dile\\p{L}*"], serbest: "kral|midas|altın|dokun|dilek|dile|her|şey|çevir|dönüş|efsane|yemek|ekmek|aç|kal|nehir|yıkan|açgözlü",
    olgular: ["Kral Midas dokunduğu her şeyin altın olmasını diledi", "Eline aldığı dal bir anda altına döndü", "Kral Midas ekmeği tutunca o da sert altına dönüştü", "Aç kalan kral dileğinin geri alınması için yalvardı", "Kral Midas nehirde yıkandı, altın gücü akıp suya karıştı"],
    kaynak: ["https://en.wikipedia.org/wiki/Midas", "https://interestingliterature.com/2021/03/king-midas-golden-touch-myth-summary-analysis/", "https://www.thecollector.com/king-midas-golden-touch/"],
  },
  {
    ad: "Titanik", cag: "titanik", kalip: ["titani[kc]", "bat\\p{L}*|buz ?dağ\\p{L}*"], serbest: "titani|bat|buz|dağ|çarp|gemi|nasıl|neden|niye|niçin|ilk|yolculuk|sefer|gece|dev|okyanus|atlantik|gerçek|hikaye",
    olgular: ["Titanik ilk yolculuğunda buzlu sulara hızını kesmeden girdi", "Gözcülerin dürbünü yoktu, buzdağını çok geç gördüler", "Titanik dönmeye çalıştı, buzdağı gövdesini suyun altında birkaç yerden açtı", "Su bölme bölme doldu, gemi ağır ağır öne eğildi", "Titanik'te yolcuların ancak yarısına yetecek kadar filika vardı"],
    kaynak: ["https://www.history.com/articles/why-did-the-titanic-sink", "https://www.pbs.org/video/10-mistakes-that-sank-the-titanic-4cohho/", "https://www.nationalgeographic.com/history/history-magazine/article/despite-the-warning-iceberg-right-ahead-the-titanic-was-doomed"],
  },
].map((x) => ({ ...x, kalip: x.kalip.map(soz), serbest: tembel(() => new RegExp(`^(?:${x.serbest})`, "u")) }));

// Kendi olayını yazan ("Fatih'in atı gece kampta kayboluyor") kendi hikâyesini ister: konudaki her sözcük o olayın sözüyse olay anlatılır, yabancı sözcük varsa yalnız çağı bilinir.
const BAGLAR = K.u`^(?:ve|ile|bir|bu|o|için|da|de|olarak|kadar|sonra|önce|ederken|ediyor|etti|eden|et\p{L}*|ol\p{L}*|anlat\p{L}*|diyor|dedi|der|hakkında|video\p{L}*|kısa|film\p{L}*|yılında|\d+)$`;
/** Konu bilinen bir olayın kendisiyse o olay (gercek.js'teki kayıtların biçiminde), değilse undefined. */
export const taninanOlay = (konu) => {
  const k = kucuk(konu), sozler = k.match(/[\p{L}\d]+(?:'\p{L}+)?/gu) || [];
  const x = sozler.length <= 12 && TANINANLAR.find((y) => y.kalip.every((r) => r.test(k)) && sozler.every((s) => y.serbest.test(s) || BAGLAR.test(s)));
  return x ? { ...x, konu: String(konu) } : undefined;
};

// "Haçiko", "penisilini kim buldu": olayı biliyoruz ama yalnız uzun konu cümlesiyle tanıyorduk; adını ya da sorusunu yazan Mert'e uydurma bir hikâye çıkıyordu.
// Satır: [olayın adı, konuda geçmesi gereken, yanında geçebilecek sözler]. Yabancı söz varsa ("Haçiko adlı robot") konu Mert'indir.
const ADIYLA = [
  ["Haçiko", "ha(?:ç|ch)iko", "köpek|sadık|sahib|sahip|bekl|istasyon|tren|japon|tokyo|her|akşam|yıl"],
  ["Togo", "togo", "köpek|kızak|alaska|ilaç|ilac|nome|serum|kasaba|buz"],
  ["Bobbie", "bobbie", "köpek|eve|dön|kaybol|yürü"],
  ["Pelorus Jack", "pelorus", "jack|yunus|gemi|kılavuz|yol|göster"],
  ["Owney", "owney", "köpek|posta|postane|tren"],
  ["Bertha Benz", "bertha", "benz|araba|otomobil|yolculuk|yolculuğ|uzun|sür"],
  ["Cliff Young", "cliff young", "cliff|young|çiftçi|koş|yarış|maraton|patates"],
  ["Blondin", "blondin", "ip|cambaz|niagara|şelale|yürü|geç|omlet"],
  ["Postacı Cheval", "cheval", "postacı|saray|ideal|taş|yap"],
  ["Louis Braille", "braille|körler alfabe|görme engelli\\p{L}* alfabe", "louis|körler|kör|görme|engelli|alfabe|yazı|okuma"],
  ["Laennec", "laennec|stetoskop", "stetoskop|doktor|kağıt|rulo|kalp"],
  ["Kar Tanesi Bentley", "bentley(?=.*kar)|kar tane\\p{L}*.*bentley", "kar|tane|bentley|wilson|fotoğraf|çek|çiftçi"],
  ["Hoover", "hoover(?=.*fok)", "hoover|fok|konuş|insan|gibi"],
  ["Vecihi Hürkuş", "vecihi", "hürkuş|uçak|uçağ|uç|pilot|türk|kendi|yap"],
  ["Abebe Bikila", "bikila", "abebe|yalınayak|çıplak|ayak|maraton|roma|koş|kazan|olimpiyat"],
  ["Cırt cırtın doğuşu", "cırt ?cırt|mestral", "cırt|bant|köpek|diken|tohum|mühendis|mestral|george|de"],
  ["Dashrath Manjhi", "manjhi", "dashrath|dağ|tepe|del|yol|aç|köy|çekiç|tek|başına"],
  ["Mary Anning", "mary anning", "mary|anning|fosil|kız|deniz|canavar|iktiyozor|dinozor"],
  ["Alain Bombard", "bombard(?!ıman)", "alain|doktor|okyanus|bot|geç|tek|başına"],
  ["Eratosthenes", "eratosten\\p{L}*|eratosthenes|dünya'?n[ıi]n (?:çevre|büyüklü[ğk])\\p{L}*", "dünya|çevre|büyüklü|ölç|hesapla|gölge|çubuk|eratost"],
  ["Gertrude Ederle", "ederle", "gertrude|manş|yüz|kadın|geç"],
  ["Joshua Slocum", "slocum", "joshua|kaptan|dünya|tek|başına|dolaş|yelken|tekne"],
  ["Makasçı Jack", "(?:makasçı|babun) (?:jack|makasçı)|babun\\p{L}*.*(?:tren|demiryolu|istasyon)", "makasçı|babun|jack|tren|demiryolu|istasyon|çalış|maymun|işçi"],
  ["Leeuwenhoek", "leeuwenhoek|(?:mikrop|bakteri)\\p{L}* (?:ilk )?kim", "mikrop|bakteri|ilk|gör|mercek|kumaş|tüccar|antonie|van"],
  ["Maria Sibylla Merian", "merian", "maria|sibylla|böcek|kelebek|ressam|çiz"],
  ["Nansen'in gemisi", "nansen", "gemi|kutup|buz|fram|kaşif|kaşifi|don"],
  ["John Harrison", "john harrison|boylam\\p{L}*", "john|harrison|saat|marangoz|boylam|deniz|ölç|hesapla|sorun"],
  ["Fleming'in küflü tabağı", "fleming|penisilin\\p{L}*|antibiyoti[kğ]\\p{L}*", "alexander|penisilin|antibiyoti|küf|tabak|tesadüf|şans|eseri"],
  ["Nek Chand", "nek chand", "nek|chand|gizli|bahçe|kaya|orman|heykel"],
  ["Balondaki koyun", "montgolfier|balon\\p{L}*(?=.*koyun)|ilk (?:sıcak hava )?balon\\p{L}*", "montgolfier|kardeş|sıcak|hava|balon|ilk|koyun|ördek|horoz|uç|uçuş|yolcu|versay"],
].map(([ad, kalip, serbest]) => [GERCEK_OLAYLAR.find((x) => x.ad === ad), soz(kalip), tembel(() => new RegExp(`^(?:${serbest})`, "u"))]);
const SORAN_SOZ = K.u`^(?:kim\p{L}*|ne\p{L}*|nasıl|neden|niye|niçin|ilk|ica[td]\p{L}*|bul\p{L}*|keş\p{L}*|yap(?:tı|an|ıldı|ılmış)|gerçek\p{L}*|hikaye\p{L}*|öykü\p{L}*|hayat\p{L}*|olay\p{L}*|ünlü|meşhur|tarih\p{L}*|edil\p{L}*)$`;
// Kişinin adı geçmeyen soru: "telefonu kim icat etti".
const BULAN = "(?: ilk)? kim(?:ler)? (?:ica[td]|bul|keş|yap|gör|uçur|geliştir)\\p{L}*(?: et\\p{L}*)?", SORULAN = [
  ["(?:ilk )?telefonu" + BULAN, "Graham Bell'in ilk telefonu"], ["(?:ilk )?ampulü" + BULAN, "Edison ampulü icat ediyor"], ["(?:ilk )?uçağı" + BULAN, "Wright kardeşlerin ilk uçuşu"],
  ["yer ?çekimini" + BULAN, "Newton ve elma"], ["(?:suyun )?kaldırma kuvvetini" + BULAN, "Arşimet hamamda buldum diyor"], ["jüpiter'?in uydularını" + BULAN, "Galileo Jüpiter'in uydularını buluyor"],
  ["ay'?a ilk (?:kim|kimler) (?:çık|git|ayak bas)\\p{L}*|ay'?a ilk (?:ayak basan|çıkan|giden)(?: insan| kişi| adam)?(?: kim\\p{L}*)?|ay'?da (?:ilk (?:yürüyen|gezen)(?: insan| kişi| adam)?|(?:yürüyen|gezen) ilk (?:insan|kişi|adam))(?: kim\\p{L}*)?", "Ay'a ilk ayak basan insan"], ["everest'?e ilk (?:kim|kimler) (?:çık|tırman)\\p{L}*", "Everest'e ilk tırmanış"],
  ["istanbul'?u? (?:nasıl|kim) feth\\p{L}*(?: et\\p{L}*)?", "İstanbul'un fethi"],
].map(([a, b]) => [tembel(() => new RegExp(`^(?:${a})$`, "u")), b]);
/** Konu bilinen bir olayın adı ya da sorusuysa o olayın kendi konu cümlesi; değilse "". */
export const olayKonusu = (konu) => {
  const k = kucuk(konu).replace(/[?!.,"]+/g, "").replace(/\s+(?:anlat|açıkla)$/, "").trim(), sozler = k.match(/[\p{L}\d]+(?:'\p{L}+)?/gu) || [];
  if (!k || sozler.length > 10) return "";
  const x = ADIYLA.find(([olay, kalip, serbest]) => olay && kalip.test(k) && sozler.every((s) => kalip.test(s) || serbest.test(s) || SORAN_SOZ.test(s) || BAGLAR.test(s)));
  return x ? x[0].konu : SORULAN.find(([a]) => a.test(k))?.[1] || "";
};

/** [kalıp, görünüş, hikâye notu]. Görünüş görüntü yönetmenine gider, not yazara. İlk uyan geçerlidir: kişi önce, çağ sonra gelir. */
const TARIH = "Konu bilinen bir tarihe dayanıyor: kişi, çağ ve bilinen sonuç değişmez, final bunu yalanlamaz; yeni tarih, sayı ya da ünlü ad uydurma.";
const MASAL = "Konu herkesin bildiği bir masaldır: kahramanın huyu ve masalın bilinen yanı değişmez.";
// "1970'lerde dondurmacı", "Osmanlı döneminde bir fırıncı": kişi bilinen biri değildir, yalnız yılları bellidir. "Okul", "otobüs", "sinema" o yıllarda da vardır, bu satırları susturmaz.
const DONEM = "Film konuda yazılan yıllarda geçer: eşya, taşıt, giysi ve konuşma o yıllarındır, bugünün eşyası geçmez.";
const HOCA = "Nasreddin Hoca hazırcevap ve sevecendir; final onun beklenmedik ama kendi içinde mantıklı, güldüren cevabıdır, kimse aşağılanmaz.";
export const CAGLAR = [
  // ozgunAd'ın koyduğu özgün kahramanlar: bilinen kahramanın amblemi, rengi ve kılığı taşınmaz.
  ["(?:maskeli tırmanıcı kahraman)", 'özgün kahraman: "a lean athletic man in a plain dark green padded suit, a smooth matte gray full-face mask with two round lenses and brown climbing gloves"; göğsünde amblem, ağ deseni, pelerin yok; duvara elleri ve ayaklarıyla tutunarak çıkar', ""],
  ["(?:siyah pelerinli kahraman)", 'özgün kahraman: "a tall man in a plain charcoal gray suit, a simple black cloth eye mask and a long black cape"; kulaklı başlık, amblem, sarı kemer yok', ""],
  ["(?:uçan kahraman)", 'özgün kahraman: "a tall man with short brown hair, a plain deep green suit and a long gray cape"; göğsünde harf ya da amblem yok; bir kolu ileride, bedeni yatay uçar', ""],
  ["(?:taş tenli dev adam)", 'özgün dev: "a three-meter-tall muscular man with cracked gray stone-like skin and torn brown trousers"; yeşil ten yok', ""],
  ["(?:zırhlı kahraman)", 'özgün kahraman: "a man in smooth dark blue metal armor with a plain rounded helmet"; kırmızı ve altın renk, göğsünde ışık yok', ""],
  ["(?:buzdan yapılar kuran kız)", 'özgün kahraman: "a young woman with short dark brown hair, a long plain teal wool dress and a white fur collar"; sarı örgü ve parlak mavi elbise yok; buz elinin değdiği yerden büyür', ""],
  ["(?:genç sihirbaz)", 'özgün kahraman: "a teenage boy with curly red hair, a long plain dark blue robe and a crooked wooden staff"; yuvarlak gözlük, alında yara izi, çizgili atkı yok', ""],
  ["(?:kıvılcım saçan küçük hayvan)", 'özgün hayvan: "a knee-high furry teal creature with short round ears and a bushy white tail"; sarı renk ve şimşek biçimli kuyruk yok; kıvılcım tüylerinin arasından çıkar', ""],
  ["(?:minik ormancılar)", 'özgün küçükler: "tiny palm-sized forest people with rosy skin, leaf-green tunics and acorn caps"; mavi ten ve beyaz başlık yok; boyları yanındaki mantarla ölçülür', ""],
  ["(?:küçük tulumlu yaratık)", 'özgün yaratıklar: "knee-high round furry orange creatures with two eyes and small brown overalls"; sarı ten, tek göz ve gözlük yok', ""],
  ["(?:bataklıkta yaşayan dev adam)", 'özgün dev: "a huge broad man with a mossy brown beard, a patched leather vest and bare muddy feet"; yeşil ten ve boru kulak yok', ""],
  ["(?:denizden çıkan dev canavar)", 'özgün canavar: "a building-high sea creature with smooth dark blue skin, a long neck and wide webbed hands"; sırtında dikenli levha yok; boyu yanındaki binayla ölçülür', ""],
  // Tarihe geçmiş kişiler: görünüşü, çağı ve yaptığı aletin gerçek biçimi. Yaşayan ya da yakın zamanda ölen kimse yazılmaz; kutsal kişinin kendisi ve Atatürk'ün yüzü çizilmez.
  ["(?:hazreti(?!\\p{L}| mevlana)|hz(?![\\p{L}]|\\.? ?mevlana)|peygamber(?! ?(?:deve|çiçe))|nuh'?(?:un)? (?:gemi|tufan)|nuh tufan)", 'kutsal kişinin kendisi hiçbir karede çizilmez, tarif edilmez, eli ve gölgesi de görünmez; ana karakter olayı yaşayan bir çocuk, kadın, sakalsız genç ya da hayvandır, elinde asa yoktur. Kerpiç evli, taş kuyulu eski çöl kasabası, yün ve keten uzun giysi, yağ kandili; mö 1000, elektrik, cam pencere yok', "Konu kutsal bir kişiyi anıyor: o kişi hiçbir olayda görünmez ve konuşmaz. kahraman, olaya tanık olan sıradan bir kişi ya da hayvandır; bilinen olay değişmez, yeni söz ve mucize uydurulmaz. O kişinin yaptığı işi (asasını vurması, denizi yarması) çoban ya da başka biri de yapmaz: tanık yalnız olanı görür ve yaşar, örneğin sular iki yana açılır, tanık kuruyan yoldan koşarak geçer."],
  ["(?:mustafa kemal|atatürk)\\p{L}* (?:çocuklu[kğ]|küçük|çocukken|annesi|babası|öğrencili[kğ]|okul yılları|doğduğu)(?!.*(?:anıt|müze|heykel|resm))", '1890\'ların Selanik\'i: cumbalı pembe ev, taş sokak, at arabası, gaz lambası; erkekte kırmızı fes ve koyu ceket, kadında ferace, çocukta keten gömlek ve yelek; otomobil, elektrik yok. Ana karakter onun arkadaşı ya da öğretmenidir; kendisi en çok bir sahnede uzakta, sırtı dönük küçük bir oğlandır, yüzü çizilmez', "Konu Atatürk'ün çocukluğunu anıyor: kahraman onu tanıyan sıradan biridir (sınıf arkadaşı, komşu, öğretmen). Ona söz, vaat ya da armağan uydurulmaz, seslendirme onun ne dediğini söylemez; bilinen tarih değişmez."],
  ["(?:mustafa kemal|atatürk(?!\\p{L}* (?:cadde|bulvar|stad|park|orman|baraj|havaliman|lise|ortaokul|mahalle|anıt|heykel|büst|köşk|ev\\p{L}* müze)))", '1919-1938 Türkiye\'si: kalpak ya da kasket, koyu yün palto, yamalı ceket, başörtüsü, at arabası, buharlı tren, gaz lambası. Ana karakter onu gören sıradan biridir (asker, köylü, çocuk); kendisi en çok bir sahnede uzakta, sırtı dönük, koyu paltolu ve kalpaklı bir siluettir, yüzü çizilmez', "Konu Atatürk'ü anıyor: kahraman onu gören ya da bekleyen sıradan biridir (asker, köylü, çocuk). Ona söz, vaat, emir ya da armağan uydurulmaz, seslendirme onun ne dediğini söylemez; bilinen tarih değişmez."],
  ["(?:mevlana(?!\\p{L}* (?:şeker|müze|meydan|cadde|mahalle|türbe|lise|pide)))", '13. yüzyıl Konya\'sı: taş ve kerpiç avlu, yün halı, yağ kandili. Mevlana "an elderly man with a white beard, a tall brown felt hat wrapped with a pale turban and a long dark blue robe"; sema eden "a tall honey-brown felt hat, a white long-sleeved robe with a wide skirt", etek dönünce açılır', TARIH],
  ["(?:yunus emre(?!\\p{L}* (?:cadde|mahalle|enstitü|park|lise|köy)))", '13. yüzyıl Anadolu\'su: ahşap direkli dergâh, taş avlu, meşe ormanı, eşek, yağ kandili. Yunus Emre "a thin man with a short dark beard, a coarse brown wool robe, a rope belt and a beige felt cap"; sırtındaki yük iple bağlı "a neat bundle of perfectly straight logs"', TARIH],
  ["(?:cezeri)", '1200 yılı Artuklu sarayı: turkuaz çini, oymalı ahşap, bakır levha, çekiç, eğe, yağ kandili. Usta "a man in his 50s with a gray beard, a beige turban and a dark green robe"; filli saat "a man-high clock shaped like a painted elephant carrying a small wooden tower on its back"; elektrik yok', TARIH],
  ["(?:ali kuşçu|uluğ bey)", '15. yüzyıl Semerkant gözlemevi: turkuaz çinili yuvarlak yapı, kireçtaşından dev kavisli ölçü yayı, pirinç usturlap, parşömen, yağ kandili; sarık, uzun kaftan; teleskop, cam pencere yok, yıldızlara çıplak gözle bakılır', TARIH],
  ["(?:ibn-?i? ?sina|farabi(?! lise)|biruni|harezmi)", '1020 yılı İslam şehri: tuğla avlu, ahşap raflarda toprak ve cam kavanoz, bakır havan, parşömen, kamış kalem, yağ kandili. Bilgin "a man in his 40s with a full black beard, a white turban and a long dark blue robe"; gözlük, metal alet dolabı yok', TARIH],
  ["(?:selahaddin eyyubi|selahattin eyyubi|haçlı (?:sefer|ordu|asker|kuşat)|haçlılar)", '1187 Kudüs çevresi: sarı taş surlar, tozlu düzlük, zincir örgü zırh, konik çelik miğfer, yuvarlak kalkan, kavisli kılıç, mızrak, at ve deve; barut, tüfek, bayrak yazısı yok', TARIH],
  ["(?:timur(?=.*(?:\\bfil|semerkant|ankara savaş|yıldırım|ordu|hükümdar))|yıldırım (?:bayezid|beyazıt|bayezit)(?!\\p{L}* (?:üniv|hast)))", '1402 Anadolu ovası: at, savaş fili, keçe çadır, pul zırh, sivri çelik miğfer, kavisli kılıç, ok ve yay; top, tüfek yok', TARIH],
  ["(?:(?:4\\.|iv\\.?|dördüncü) murat|(?:4\\.|iv\\.?|dördüncü) murad|(?:kösem|mihrimah|nurbanu|turhan) sultan|muhteşem süleyman|sokollu)", 'klasik Osmanlı çağı, 1600\'ler: sarık, uzun kaftan, kuşak, çinili duvar, pirinç şamdan, kavisli kılıç; sultan hanımda uzun kadife kaftan, küçük yuvarlak başlık ve ince tül; fes, elektrik, cam ampul yok', ""],
  ["(?:müteferrika)", '1727 İstanbul\'u: ahşap atölye, vidalı ahşap baskı makinesi, kurşun harf kasaları, ipe asılı kuruyan kâğıtlar, yağ kandili; sarık, uzun kaftan; elektrik yok', TARIH],
  ["(?:abdülham[iı][dt](?!\\p{L}* (?:bey|amca|dede|usta|abi))|abdülaziz(?=.*(?:padişah|sultan|saray))|abdülmecid(?=.*(?:padişah|sultan|saray))|tanzimat (?:dönem|ferman))", '1880\'lerin Osmanlı sarayı: kırmızı fes, düğmeli koyu uzun ceket, gaz lambalı avize, ağır perde, atlı araba; sarık, kaftan, otomobil, elektrik teli yok', TARIH],
  ["sarıkamış(?=.*(?:asker|harek|cephe|don|şehit|savaş|tabur|1914))", 'Aralık 1914 Sarıkamış: çam ormanlı yüksek dağ, diz boyu kar, tipi, gri mavi ışık; haki kaput, kulakları örten kumaş başlık, bacaklarda dolak, sırtta tüfek. Askerler birbirine tutunup tek sıra yürür, kirpiklerinde buz vardır, biri kendi kaputunu ötekine sarar; donan beden ve ölü gösterilmez', TARIH],
  ["(?:nene hatun|aziziye tabya)", '1877 Erzurum kışı: kar, taş tabya, toprak siper, tüfek, yün palto, fes; Nene Hatun "a woman in her early 20s with a white headscarf, a thick dark red wool vest over a long blue dress, and leather shoes"; yaralı ve ölü gösterilmez', TARIH],
  ["(?:sabiha gökçen(?!\\p{L}* (?:hava|havaliman)))", '1937 Türkiye\'si: toprak pist, açık kokpitli çift kanatlı uçak. Pilot "a woman in her 20s with short dark hair, a brown leather flying cap with goggles, a brown leather jacket and wool trousers"; jet, asfalt pist yok', TARIH],
  ["(?:aşık veysel)", '1950\'lerin Sivas köyü: kerpiç ev, toprak yol, soba. Ozan "an elderly man with closed eyes, a deeply lined face, a gray flat cap and a dark gray jacket", dizinde hep aynı uzun saplı ahşap bağlama; gözleri hep kapalıdır; elektro saz, mikrofon yok', TARIH],
  ["(?:leonardo da vinci|da vinci|mona lisa(?!\\p{L}* (?:tablosu çal|müze|poster)))", '1503 Floransa atölyesi: kuzey ışığı alan büyük pencere, ahşap sehpa, keten bez, ezilmiş boya kapları, mum. Usta "a tall man in his 50s with long wavy gray hair, a long gray beard, a dark red wool tunic and a soft flat cap"; Mona Lisa sade koyu giysili, elleri üst üste oturan bir kadındır', TARIH],
  ["(?:mi[ck]h?elangelo|mikelanj)", '1510 İtalya\'sı: mermer tozlu atölye, keski, ahşap tokmak, yüksek ahşap iskele, mum. Usta "a wiry man in his 30s with dark curly hair, a short beard, a flattened nose and a dusty gray linen smock"; heykel örtülü bir bedendir', TARIH],
  ["(?:marco polo|ipek yolu(?=.*(?:kervan|deve|tüccar|çöl)))", '1275 İpek Yolu: iki hörgüçlü deve kervanı, ipek topları, kum tepeleri, keçe çadır, yağ kandili. Gezgin "a man in his 20s with shoulder-length brown hair, a short beard, a long dark red wool coat and leather boots"; dürbün, kâğıt harita dükkânı yok', TARIH],
  ["(?:kristof kolomb|kolomb(?=.*(?:gemi|amerika|okyanus|kara)))", '1492 Atlas Okyanusu: üç direkli küçük ahşap yelkenli, kare yelken, ip merdiven, pirinç pusula, fener. Kaptan "a man in his 40s with chin-length reddish-gray hair, no beard, a dark red wool coat and a soft black hat"; dürbün, dümen simidi, motor yok', TARIH],
  ["(?:macellan(?! boğazı))", '1520 okyanusu: üç direkli ahşap yelkenli, yıpranmış kare yelken, ip merdiven, pirinç pusula, tahta fıçı. Kaptan "a stocky man in his 40s with a full dark beard, a dark green wool coat and a soft black hat"; dürbün, motor yok', TARIH],
  ["(?:newton(?! metre)(?!\\p{L}* (?:adlı|topu|sarkaç)))", '1666 İngiltere kırsalı: gri taş çiftlik evi, elma ağaçları, tüy kalem, mum. Genç "a man in his early 20s with shoulder-length wavy brown hair, a long brown wool coat, a white neckcloth, knee breeches and buckled shoes"; elma başına değil önüne, dümdüz yere düşer', TARIH],
  ["(?:galileo|galile(?!\\p{L}* deniz))", '1610 İtalya\'sı: taş balkon, mum, tüy kalem, defter. Bilgin "a man in his 40s with a full reddish-brown beard, a long black robe and a flat white collar"; teleskop "a long thin wooden tube covered in brown leather, on a simple wooden stand"; gözlem gece yapılır', TARIH],
  ["(?:kopernik)", '1530 Polonya\'sı: tuğla kule odası, ahşap ölçü aletleri, parşömen, tüy kalem, mum. Bilgin "a man in his 50s with chin-length dark hair, no beard, and a dark red wool robe"; teleskop yok, gökyüzüne çıplak gözle bakar', TARIH],
  ["(?:gutenberg)", '1450 Mainz atölyesi: vidalı ahşap baskı makinesi, kurşun harf dizili tepsiler, mürekkep keçesi, ipe asılı kâğıtlar, mum. Usta "a man in his 50s with a long forked gray beard, a fur-trimmed dark cap and a leather apron"', TARIH],
  ["(?:shakespeare|şekspir)", '1600 Londra\'sı: ahşap karkaslı evler, taş yol, mum, tüy kalem, üstü açık yuvarlak ahşap tiyatro. Yazar "a man in his 30s with a high forehead, chin-length brown hair, a short beard and a black buttoned jacket with a plain white collar"', TARIH],
  ["(?:mozart(?!\\p{L}* (?:çikolata|kugel|dinle)))", '1763 Avrupa sarayı: mum ışıklı salon, parlak ahşap zemin, siyah tuşlu ahşap klavsen. Mozart çocuksa "a small seven-year-old boy in a white powdered wig, a dark red embroidered coat, knee breeches and white stockings", yetişkinse aynı kılıkta ince yapılı bir adam; modern piyano yok', TARIH],
  ["(?:beethoven(?!\\p{L}* (?:dinle)))", '1820 Viyana\'sı: dağınık oda, mum, nota kâğıtları, tüy kalem, ince ayaklı ahşap piyano. Besteci "a stocky man in his 50s with wild gray hair, a stern square face, a dark blue coat and a loose white neckcloth"; işitme için "a small brass ear trumpet"', TARIH],
  ["(?:napolyon(?!\\p{L}* (?:pasta|kek|kiraz))|napoleon)", '1812 Avrupa\'sı: at, tek atışlı uzun tüfek, süngü, tekerlekli tunç top, uzun yün palto. Komutan "a stocky clean-shaven man in his 40s with a black two-cornered hat worn sideways and a plain gray overcoat", beyaz ata biner; ölü ve yaralı gösterilmez', TARIH],
  ["(?:darwin(?!\\p{L}* (?:ödül|şehr)))", '1835 Pasifik adası: siyah lav kayaları, dev kaplumbağalar, üç direkli ahşap gemi, defter, kurşun kalem. Genç bilgin "a man in his 20s with light brown hair, long sideburns, no beard, a brown wool coat and a wide straw hat"', TARIH],
  ["(?:jeanne d'?arc|jan ?dark)", '1429 Fransa\'sı: taş kale, çamurlu yol, at, düz çelik zırh, uzun kılıç, yağ kandili. Kahraman "a 17-year-old girl with short dark hair, plain steel plate armor and a white cloth banner on a wooden pole"; barut dumanı, yara yok', TARIH],
  ["(?:graham bell|bell(?='| ilk telefon))", '1876 Boston atölyesi: gaz lambası, ahşap tezgâh, bakır tel, pil kavanozları. Mucit "a man in his late 20s with thick black side whiskers, a full black beard and a dark wool suit"; ilk telefon "a small wooden stand with a funnel-shaped mouthpiece and two copper wires", ahize ve tuş yok', TARIH],
  ["(?:edison(?! adlı)|ampul(?:ün icad|ü (?:icat|icad|bulan))|ilk ampul)", '1879 Amerika\'sı, iki katlı ahşap laboratuvar: raflarda cam şişeler, bakır tel, gaz lambası. Mucit "a clean-shaven man in his early 30s with side-parted brown hair, a gray wool suit and a loose black bow tie"; ilk ampul "a hand-blown pear-shaped glass bulb with one thin glowing thread inside"', TARIH],
  ["(?:nikola tesla|tesla(?=.*(?:bobin|şimşek|laboratuvar|mucit|edison|alternatif|icad|icat))(?!.*(?:araba|otomobil|model)))", '1899 Amerika\'sı: yüksek tavanlı ahşap laboratuvar, dev bakır tel sarımlı kule. Mucit "a tall thin man in his 40s with dark center-parted hair, a thin mustache and a dark three-piece suit"; mor beyaz elektrik kıvılcımları bobinin tepesinden çıkar, insana değmez', TARIH],
  ["(?:marie curie|madam curie)", '1898 Paris\'i: cam tavanlı eski ahşap baraka, taş zemin, cam kaplar, porselen kâse, gaz lambası. Bilgin "a woman in her early 30s with curly light brown hair pinned up, and a long plain black dress with a high collar"; cam şişe karanlıkta soluk mavi parlar', TARIH],
  ["(?:einstein|aynştayn)", '1945 Amerika\'sı: kara tahta, tebeşir, kitap yığınlı ahşap masa, masa lambası. Bilgin "an elderly man with wild white hair, a thick gray mustache, a soft gray sweater and loose brown trousers"; bilgisayar, beyaz tahta yok; tahtadaki yazı okunmaz', TARIH],
  ["(?:van gogh)", '1888 güney Fransa: sarı buğday tarlası, ayçiçekleri, ahşap taşınır şövale, boya tüpleri. Ressam "a thin man in his 30s with short red hair, a short red beard, a yellow straw hat and a worn blue work jacket"; kulağı ve yarası gösterilmez', TARIH],
  ["(?:diyojen(?! adlı)|diogenes|gölge etme,? başka ihsan)", 'antik Yunan kenti: mermer sütunlu meydan, taş döşeme, sert güneş. Filozof "a thin elderly man with a long tangled gray beard, bare feet and a single worn brown cloth around his body"; evi yana yatırılmış, insan boyunda pişmiş toprak küptür; tahta fıçı, cam, kâğıt yok', TARIH],
  ["(?:büyük iskender|iskender(?=.*(?:bukefalos|pers|ordu|diyojen|makedon)))", 'antik çağ, Makedonya: tunç göğüs zırhı, kırmızı kısa pelerin, uzun mızrak. İskender "a young man with wavy golden-brown hair, no beard, a bronze breastplate and a short red cloak", çocuksa on iki yaşında, beyaz tunikli; atı iri ve simsiyahtır, üzengi yok', TARIH],
  ["(?:sokrates|platon(?!ik)|aristo(?!krat)|pisagor|hipokrat(?! yemin)|homeros)", 'antik Yunan kenti: beyaz tunik ve omuza atılan yün kumaş, deri sandalet, mermer sütunlu avlu, balmumu tablet, zeytin ağacı. Bilge "an elderly man with a full white beard, a bald forehead and a plain cream wool cloth over one shoulder"; kâğıt, gözlük yok', TARIH],
  ["(?:hannibal(?=.*(?:\\bfil|alp|roma|kartaca|dağ|ordu)))", 'antik çağ, Alp dağları: karlı dar geçit, savaş filleri, yün pelerin, tunç miğfer, yuvarlak kalkan, mızrak. Komutan "a man in his 30s with a short dark curly beard, a bronze breastplate and a dark red wool cloak"; barut, üzengi yok', TARIH],
  ["(?:midas(?! ?(?:oto|stand|anıt)))", 'antik Frigya sarayı: taş temel, ahşap sütun, desenli yün halı, toprak kap. Kral "a stout man in his 50s with a curly gray beard, a thin gold crown and a long purple robe"; altına dönen eşya parlak sarı metaldir, biçimi aynı kalır, insan altına dönmez', "Konu bilinen bir efsanedir: efsanenin bilinen yanı ve sonu değişmez."],
  ["(?:robin hood)", '1190 İngiltere\'si, sık meşe ormanı: "a lean young man with short brown hair, a trimmed beard, a hooded dark green wool tunic, brown trousers and a wooden longbow"; taş kale, at, meşale; tüfek yok', "Konu bilinen bir efsanedir: efsanenin bilinen yanı ve sonu değişmez."],
  ["(?:kral arthur|excalibur|yuvarlak masa şövalye)", 'ortaçağ Britanya\'sı: sisli orman, taş kale, zincir örgü zırh, meşale. Arthur "a slim teenage boy with messy brown hair, a plain gray wool tunic and leather boots"; kılıç "a long straight steel sword with a simple gold handle, stuck upright in a mossy gray boulder"', "Konu bilinen bir efsanedir: efsanenin bilinen yanı ve sonu değişmez."],
  ["(?:fatih sultan|fatih(?!a)(?=.*(?:feth|fetih|gemi\\p{L}* (?:\\p{L}+ )?karadan|surlar|kuşat))|sultan mehmet|istanbul'?un fethi|ulubatlı hasan)", '1453 baharı: taş surlar, kürekli ahşap kadırgalar, tunç toplar, sarık, kaftan, zincir zırh, sivri çelik miğfer; tüfek yok. Karadan giden gemiyi yüzlerce asker halatla çeker, gemi yağlı kütükte kayar. Padişah "a 21-year-old man with a short dark beard, an aquiline nose, a large white turban and a crimson kaftan"', TARIH],
  ["(?:seyit onbaşı|koca seyit|çanakkale (?:savaş|zafer|cephe|geçilmez)|gelibolu(?=.*(?:savaş|siper|cephe|asker))|conkbayır|anzak|çanakkale'?(?:de|deki)(?=.*(?:su taşı|asker|siper|mermi|cephane|hemşire|yaralı|cephe|mektup|tabya)))", '1915 Çanakkale: haki yün üniforma, kumaş başlık, dolak sarılı bacaklar, toprak siper, kıyıda toprak tabyada büyük demir top, ufukta gri çelik zırhlılar; çelik miğfer ve yeni silah yok', TARIH],
  ["(?:kurtuluş savaş|kuva-?y|milli mücadele|şerife bacı|kara fatma|sakarya (?:savaş|meydan)|büyük taarruz|inönü (?:savaş|muharebe|zafer)|izmir'?in kurtuluş|dumlupınar(?=.*(?:savaş|asker|zafer|1922|meydan))|kağnı\\p{L}* (?:\\p{L}+ ){0,2}?(?:cephane|mermi))", '1921 Anadolu\'su: tekerleği som ahşap kağnı, iki öküz, ahşap cephane sandıkları, baş örtüsü, yamalı yün yelek, şalvar, çarık, toprak yol; motorlu araç, elektrik direği yok', TARIH],
  ["(?:hezarfen|evliya çelebi)", '1630\'ların İstanbul\'u: ahşap evler, kürekli kayıklar, sarık, kaftan; Galata Kulesi "a tall round stone tower with a conical lead roof"; uçan kişinin kanatları "two large eagle-shaped wings of wood and stretched cloth strapped to his arms"', TARIH],
  ["(?:mimar sinan)", '16. yüzyıl Osmanlı şantiyesi: yontulmuş taş, ahşap iskele, makara, sarıklı ustalar. Mimar "an elderly man with a long white beard, a white turban and a plain dark green kaftan, holding a wooden measuring rod"', TARIH],
  ["(?:barbaros (?:hayrettin|hayreddin)|barbaros(?=.*(?:donanma|kadırga|kalyon|deniz savaş))|piri reis|turgut reis|preveze)", '16. yüzyıl Osmanlı denizciliği: kürekli ve üçgen yelkenli ahşap kadırga, sarık, kaftan, kuşak, pirinç pusula; buharlı gemi, demir gövde yok', TARIH],
  ["(?:nasr?ett?d?d?in|nasreddin|nasrettin) hoca", 'Hoca her sahnede aynı: "a cheerful man in his 60s with a long white beard, a very large round white turban, a long brown robe over a white collarless shirt"; yanında "a small gray donkey" olabilir; kerpiç evli Anadolu köyü, elektrik yok', HOCA],
  ["keloğlan", 'Keloğlan her sahnede aynı: "a cheerful teenage boy with a completely bald round head, a white collarless shirt, a patched brown vest, baggy blue trousers and leather village shoes"; kerpiç evli eski Anadolu köyü, elektrik yok', MASAL],
  ["(?:karagöz(?=.*hacivat)|hacivat)", 'Karagöz "a stout man with a thick round black beard, a tall round hat and a red jacket", Hacivat "a thin man with a pointed upturned beard, a cone-shaped hat and a green robe"; eski İstanbul mahallesi', MASAL],
  ["(?:köroğlu(?! dağlar[ıi])|dede korkut|deli dumrul|oğuz kağan|ergenekon|bozkurt destan|bamsı beyrek|boğaç han|salur kazan)", 'eski Türk bozkırı ve dağları: keçe çadır, at, kürk kenarlı börk, deri zırh, kavisli kılıç, ok ve yay; barut, tüfek, elektrik yok', "Konu bilinen bir destandır: kahraman ve destanın bilinen sonu değişmez."],
  ["(?:malazgirt(?=.*(?:savaş|ova|ordu|zafer|1071|asker|alp))|alp ?arslan(?=.*(?:sultan|malazgirt|ordu|savaş|bizans|hükümdar))|sultan alp ?arslan)", '1071 Anadolu bozkırı: sarı ot, toz, atlı okçular, sivri çelik miğfer, pul zırh, yuvarlak kalkan, kısa kavisli yay. Sultan "a man in his 40s with a long black mustache, a plain white robe over his mail shirt and a pointed steel helmet", beyaz ata biner; top, tüfek yok', TARIH],
  ["(?:ertuğrul gazi|osman gazi|orhan gazi|(?:ertuğrul|osman) bey(?=.*(?:kayı|obası|söğüt|bizans|beyli[kğ]|tekfur))|sultan alparslan|malazgirt (?:savaş|zafer|meydan)|selçuklu (?:sultan|asker|ordu|devlet|saray|kervansaray|at))", '11.-13. yüzyıl Anadolu\'su: keçe çadır, at, kürk kenarlı börk, deri ve demir pul zırh, yuvarlak kalkan, kavisli kılıç, ok ve yay; barut, tüfek, sarıklı saray yok', TARIH],
  ["(?:titanik|titanic)", 'Nisan 1912, dalgasız, karanlık ve buz gibi Kuzey Atlantik: "a huge black-hulled ocean liner with four tan funnels and rows of lit portholes", ahşap cankurtaran filikaları, uzun yün paltolar; fırtına, büyük dalga, helikopter, yeni gemi yok', TARIH],
  ["(?:pompei\\p{L}*|pompeii|vezüv)", '79 yılı Roma kenti: taş döşeli sokak, boyalı sıvalı duvarlar, tunik, sandalet, yağ kandili; gökten gri kül ve hafif süngertaşı yağar, sokakta lav akmaz', TARIH],
  ["(?:gladyatör|kolezyum|(?:jül|julius) sezar|sezar(?=.*(?:roma|senato|brütüs|kleopatra|lejyon))|roma (?:imparator|lejyon|asker|ordu)|spartaküs|lejyoner)", 'eski Roma: kum zeminli taş arena ya da taş döşeli yol, tunik, deri sandalet, tunç miğfer, kısa kılıç, dikdörtgen kalkan; üzengi, saat, cam pencere yok', ""],
  ["(?:antik|eski) roma(?!'?l[ıi] (?:arkadaş|komşu))|roma'(?:da|nın)(?=.*(?:köle|senatör|senato|imparator|konsül|tunik|kandil))|roma (?:çağı|dönemi|devri|pazarı|hamamı|köle|senatör|köylü|çiftçi)", 'eski Roma: taş döşeli dar sokak, kırmızı kiremitli alçak evler, boyalı sıva duvar, sütunlu avlu; dize inen yün tunik, deri sandalet, pişmiş toprak testi, yağ kandili; üzengi, saat, cam pencere, domates yok', ""],
  ["(?:firavun(?!\\p{L}* (?:\\p{L}+ ){0,2}?(?:mezar|lahit|lahd)\\p{L}* (?:\\p{L}+ )?(?:aç|bul|kaz(?!an)|soy|keşf))|kleopatra|nefertiti|tutankamon|eski mısır|piramit (?:işçi|usta|mimar)|mısır (?:prens|kraliçe|kralı)|antik mısır|mumyala(?:ma|nı|y|dı|rlar|rdı)\\p{L}*|mumya\\p{L}* (?:(?:nasıl|neden|niye|niçin) )?yap\\p{L}*|(?:nasıl|neden) mumya|(?<!(?:kum|kart|kağıt|insan|bardak|lego|domino|buz|şeker)(?:dan|tan|den|ten|lardan|lerden)? )(?:piramit|piramid)\\p{L}* (?:\\p{L}+ ){0,2}?(?:yap|inşa|dik|taş))", 'eski Mısır: beyaz keten etek ve elbise, çıplak ayak ya da saz sandalet, bakır keski, ıslatılmış kum üstünde iple çekilen ahşap kızak, kerpiç rampa, Nil\'de saz tekne; demir alet, vinç yok', ""],
  ["(?:truva|troya)", 'Tunç Çağı: iri taşlı surlar, tunç miğfer, yuvarlak kalkan, mızrak; at "a giant hollow horse built of rough wooden planks on wooden wheels"', "Konu bilinen bir destandır: kahraman ve destanın bilinen sonu değişmez."],
  ["(?:göbeklitepe|taş devri|buz(?:ul)? (?:devri|çağı)(?!.*(?:film|çizgi))|mağara adam|ilk insanlar(?!.*(?:uzay|ay'|mars|zirve))|neandertal|tarih ?öncesi(?!\\p{L}* (?:hayvan|canlı|balı|deniz|fosil|eser|eşya|kalıntı))|mağara(?:nın)? (?:duvarına )?resm\\p{L}* (?:yap|çiz)|ilk insan(?! (?:uzay|ay|mars|bu|o)(?!\\p{L}))(?=.* (?:ateş|mağara|av|taş|kabile))|(?<!(?:kamp|izci)\\p{L}* )ilk ateş\\p{L}* (?:yak|bul|keşf)(?!.*(?:kamp|soba|mangal|izci|ocak))|(?<!(?:buz|fosil)\\p{L}* (?:\\p{L}+ )?)(?:mamut|kılıç ?dişli)(?!.*(?:fosil|bul|buzul|buzda|klon|bilim|iskelet|diriltil|geri getir|oyuncak|kostüm|dondur))|mağarada yaşayan (?:kabile|ilk|insanlar))", 'Taş Devri: post ve deri giysi, taş ve kemik alet, ateş, mağara ya da T biçimli yontulmuş kireçtaşı sütunlar; metal, tekerlek, çömlek, dokuma kumaş yok', ""],
  ["(?:viking)", 'Viking çağı: yün tunik, post pelerin, yuvarlak boyalı ahşap kalkan, boynuzsuz sade demir miğfer, balta, kare yelkenli ince uzun ahşap gemi', ""],
  ["(?:samuray|şogun|ronin|japon (?:imparator|prens|saray))", 'eski Japonya: kimono ve hakama, bağcıklı pul zırh, hafif kavisli kılıç, ahşap tapınak, kâğıt kapı ve fener; ateşli silah, elektrik yok', ""],
  ["(?:birinci|ikinci|1\\.|2\\.|i|ii) dünya savaş", 'dönemin kalın yün üniforması, çelik miğfer, deri bot, toprak siper, tahta kundaklı tüfek; yeni silah, plastik, bayrak ve arma yok', TARIH],
  ["(?:padişah(?! (?:lokum|kebab|kebap|macun|sofra))|yeniçeri|sadrazam|şehzade(?!baş)|hürrem sultan|kanuni sultan|yavuz sultan|osmanlı (?:saray|ordu|asker|sultan)|sultanın (?:kızı|oğlu|saray|bahçe|hazine|terzi|aşçı|rüya|yüzü|bülbül|atı)|(?<!satranç(?:ta|taki)? )vezir(?:in|i|e|le|iyle|ler)?(?!\\p{L})(?!.*(?:satranç|piyon|hamle))|kadı(?:nın|ya)?(?!\\p{L})(?= (?:efendi|hırsız|dava|karar|hüküm|ve|huzur|yargı|suçlu|köylü))|saray (?:terzi|aşçı|nakkaş|hekim|bahçıvan|müneccim|hamam)|harem(?:de|deki|in|den)?(?!\\p{L})(?= (?:ağa|kız|cariye|yaşa|kapı|bahçe|kaç))|cariye|tatar ağası|ulak(?!\\p{L}))", 'klasik Osmanlı çağı: sarık, uzun kaftan, kuşak, çinili duvar, pirinç şamdan, kavisli kılıç; yeniçerinin başlığı "a tall white felt cap folded down at the back"; fes, elektrik, cam ampul yok', ""],
  ["(?:apollo(?= ?(?:\\d|on bir|görev|astronot|roket|uzay))|neil armstrong|ay'?a (?:ilk|ayak))", '1969 Ay yüzeyi: "a bulky white pressure suit with a round helmet and a gold visor", simsiyah yıldızsız gök, tek yönden sert güneş, keskin gölge, ince gri toz; rüzgâr, alev, bulut yok, toz düz düşer', TARIH],
  ["(?:wright kardeş|orville|wilbur|uçağ(?:ın icad|ı (?:icat|icad))|ilk uça(?:k uç|ğın (?:icad|uç)))", '1903 Amerika kıyısı, rüzgârlı boş kumullar: "a fragile biplane of spruce wood and white muslin with two wooden propellers", pilot alt kanatta yüzüstü yatar; koyu yün takım, kasket; kokpit, tekerlek, pist yok', TARIH],
  ["(?:hillary|tenzing|everest\\p{L}* ilk)", '1953 Himalaya: kalın kapüşonlu rüzgârlık, yünlü başlık, sırtta metal oksijen tüpleri ve maske, uzun saplı ahşap buz kazması, kenevir ip; parlak yeni mont, plastik bot yok', TARIH],
  ["(?:arşime[td])", 'MÖ 3. yüzyıl Yunan kenti: tunik ve omuza atılan kumaş, sandalet, taş küvet, mermer sütun, yağ kandili. Arşimet "a man in his 40s with a curly gray beard"; küvette göğsünden aşağısı suyun altında, çıkınca beline keten örtü sarılıdır', TARIH],
  ["kız kulesi(?=.*(?:efsane|yılan|prenses|kral|kehanet|falcı|sepet|sultan))", '"a small white stone tower with a dark conical roof on a tiny rock islet in the middle of a wide blue strait", kürekli kayık, uzun ortaçağ giysileri; köprü, motorlu tekne, gökdelen yok', "Konu bilinen bir efsanedir: efsanenin bilinen yanı ve sonu değişmez."],
  ["kız kulesi", '"a small white stone tower with a dark conical roof on a tiny rock islet in the middle of a wide blue strait"', ""],
  ["(?:lagari(?! ?(?:\\p{L}+ )?(?:sokak|cadde|okul|lise)))", '1633 İstanbul\'u, gece Sarayburnu kıyısı: kürekli kayıklar, meşale, sarıklı ve kaftanlı seyirciler. Lagari "a lean man in his 30s with a black mustache, a small white turban and a dark red wool coat"; roketi "a man-high wooden rocket with seven barrels"; uçuş denize inişle biter, metal roket yok', TARIH],
  ["(?:pasteur(?!ize))", '1885 Paris\'i: yüksek pencereli laboratuvar, ahşap tezgâh, pirinç mikroskop, pamuk tıkaçlı cam şişeler, gaz lambası. Bilgin "a man in his early 60s with a short trimmed gray beard, a black wool suit and a small black bow tie"; eldiven, plastik, elektrikli alet yok', TARIH],
  ["(?:gagarin|vostok 1)", 'Nisan 1961: bozkırın ortasında rampada duran ince uzun gri roket, küre biçimli dar kapsül. Kozmonot "a short young man in his late 20s with a round smiling face, a bright orange flight suit and a round white helmet"; kaskta ve rokette yazı yok; tarlaya paraşütle iner, onu köylüler karşılar', TARIH],
  ["(?:alan turing|enigma(?=.*(?:şifre|makine|savaş)))", '1941 İngiltere\'si: ahşap baraka, masa lambası, kâğıt yığını, duvar boyunda şifre makinesi "a tall dark cabinet covered with rows of round rotating drums". Matematikçi "a man in his late 20s with side-parted dark hair, a brown tweed jacket and a plain tie"; ekranlı bilgisayar yok', TARIH],
  ["(?:ada lovelace)", '1843 Londra\'sı: kitaplı ahşap oda, mum, tüy kalem; masada "a knee-high calculating machine of stacked brass gear wheels". Kadın "a woman in her late 20s with dark hair parted in the middle and pinned up, and a long dark purple silk dress"; elektrik, ekran yok', TARIH],
  ["(?:houdini(?! adlı))", '1910 tiyatro sahnesi: kırmızı kadife perde, ahşap zemin, gaz lambaları, ahşap sandık, kalın zincir, asma kilit. Sihirbaz "a short muscular man in his 30s with wavy dark hair parted in the middle, a white shirt and black trousers"; numaranın sonunda sağ salim çıkar', TARIH],
  ["(?:gandhi|gandi(?!\\p{L}))", '1930 Hindistan\'ı: tozlu köy yolu, kil evler, deniz kıyısı, öküz arabası. "a thin elderly bald man with a gray mustache, small round glasses, a plain white cotton cloth wrapped around his body, sandals and a long wooden walking stick"; arkasında beyaz pamuklu giyen yürüyüşçüler; şiddet gösterilmez', TARIH],
  ["(?:anne frank(?!\\p{L}))", '1943 Amsterdam\'ı: dönen kitaplığın ardındaki gizli çatı odası, perdesi çekili pencere, ahşap masa, tek lamba. Kız "a thirteen-year-old girl with shoulder-length wavy dark hair, a plain blue wool dress and a gray cardigan", ekose kapaklı günlüğüne yazar; asker, kamp, şiddet gösterilmez', TARIH],
  ["(?:attila|atilla(?=.*(?:\\bhun|roma|ordu|hükümdar|imparator|savaş)))", '450 yılı Avrupa bozkırı: keçe çadırlar, kısa boylu atlar, kavisli yaylar, deri ve kürk giysi. Hükümdar "a short broad-chested man in his 40s with a thin gray-flecked beard, a plain dark fur-trimmed coat and a leather cap"; süssüz giyinir, önünde tahta kupa durur; tüfek, taş kale yok', TARIH],
  ["(?:leyla (?:ile|ve) mecnun|mecnun(?=.*(?:leyla|çöl))|leyla(?=.*mecnun))", 'eski Arabistan çölü: kum tepeleri, hurma ağaçları, kara keçi kılı çadırlar. Mecnun "a thin young man with long tangled black hair, a torn beige robe and bare feet", yanında ceylanlar yatar; Leyla "a young woman with long black hair under a thin dark red veil and a long dark blue dress"', "Konu bilinen bir efsanedir: efsanenin bilinen yanı ve sonu değişmez."],
  ["(?:kerem (?:ile|ve) aslı|kerem(?=.*aslı(?!n| )))", 'eski Anadolu: karlı dağ geçidi, taş köprü, kerpiç evler. Kerem "a young man with a short black beard, a long gray wool robe, a red sash and a long-necked wooden lute on his back"; Aslı "a young woman with two long brown braids and a long green dress with a row of small buttons"', "Konu bilinen bir efsanedir: efsanenin bilinen yanı ve sonu değişmez."],
  ["(?:battal gazi(?!\\p{L}* (?:cadde|mahalle|ilçe|lise|belediye|stad)))", '8. yüzyıl Anadolu sınırı: taş kale, çam ormanı, dar dağ yolu. Battal Gazi "a tall broad-shouldered man with a short black beard, a brown leather vest over a steel mail shirt and a dark red cloak", hep aynı kara ata biner; top, tüfek yok; kan gösterilmez', "Konu bilinen bir destandır: kahraman ve destanın bilinen sonu değişmez."],
  ["(?:gılgamış|enkidu)", 'MÖ 2700, Uruk kenti: yüksek kerpiç surlar, palmiye, sazdan kayık, yağ kandili. Kral "a very tall muscular man with a long square-cut curled black beard, a fringed wool skirt and a gold armband"; Enkidu "a broad wild man with long shaggy hair and a rough animal skin"; demir, at yok', "Konu bilinen bir destandır: kahraman ve destanın bilinen sonu değişmez."],
  ["(?:herkül|herakles|hercules)(?! adlı)", 'antik Yunan: zeytin ağaçları, mermer sütun, kayalık tepe. Kahraman "a hugely muscular man with short curly dark hair, a full dark beard, a lion skin tied over his shoulders and a thick wooden club"; zırhı, kılıcı yoktur', "Konu bilinen bir destandır: kahraman ve destanın bilinen sonu değişmez."],
  ["(?:akhilleus|aşil(?! tendon)(?=.*(?:topu[kğ]|truva|hektor|savaş|ok))|achilles)", 'Tunç Çağı kıyısı: kumda yatan siyah gemiler, surlu kent. Savaşçı "a tall athletic young man with shoulder-length golden hair, a bronze breastplate, a crested bronze helmet and a large round shield"; topuğu açıktır, ok oraya değer; yara yakından gösterilmez', "Konu bilinen bir destandır: kahraman ve destanın bilinen sonu değişmez."],
  ["(?:[iı]̇?karus(?! (?:otobüs|marka))|icarus|daidalos)", 'antik Girit: deniz kıyısında yüksek taş kule. İkarus "a slim teenage boy with curly brown hair and a short white tunic", kanatları "two large wings of white feathers fixed with yellow wax on light wooden frames, strapped to his arms"; güneşe yaklaşınca balmumu damlar, tüyler tek tek kopar', "Konu bilinen bir destandır: kahraman ve destanın bilinen sonu değişmez."],
  ["(?:ala(?:a)?ddin(?=.*(?:lamba|\\bcin|sihir|uçan halı|mağara|masal|prenses|dilek|dileğ))|^ala(?:a)?ddin$)", 'eski bir doğu kenti: kubbeler, dar çarşı, asma kandiller. Kahraman "a teenage boy with short black hair, a patched beige tunic, a dark red sash and bare feet"; lamba "a small worn brass oil lamp", avuç kadardır. Film kılığı yok: mor yelek, mavi cin yok', MASAL],
  ["(?:ali baba(?=.*(?:kırk|harami|mağara|susam|define|hazine|altın|masal))|kırk harami)", 'eski bir doğu kenti ve kayalık: taş kapı kayanın içine kayarak açılır, ardında küpler ve altın sikke yığını. Ali Baba "a thin woodcutter in his 40s with a short gray beard, a faded blue robe and a plain beige turban", yanında odun taşıyan eşeği; haramiler siyah sarıklı atlılardır', MASAL],
  ["(?:sinbad|sindbad|simbad)(?! adlı)", 'eski Basra limanı ve açık deniz: üçgen yelkenli ahşap tekne, ip, tahta fıçı. Denizci "a man in his 30s with a short black beard, a white turban, an open brown vest over a cream shirt and loose blue trousers"; dürbün, dümen simidi, top yok', MASAL],
  ["(?:dra[ck]ula)", '1890 Transilvanya: uçurumun başında kararmış taş şato, mum, sis, atlı araba. Kont "a tall pale elderly man with a long white mustache, swept-back white hair and plain black clothes", aynada yansıması yoktur; pelerinli film kılığı, kan ve ısırma gösterilmez', MASAL],
  ["(?:romeo (?:ile|ve) j[uü]l[iy]+et|j[uü]l[iy]+et(?=.*(?:romeo|balkon)))", '1590 Verona\'sı: taş balkon, sarmaşık, mum, dar taş sokak. Romeo "a young man with chin-length brown hair, a dark blue velvet jacket and gray hose", Juliet "a young woman with long braided auburn hair and a pale gold gown"; zehir ve ölüm yakından gösterilmez', MASAL],
  ["(?:hamlet(?! (?:mahalle|köy)))", 'eski bir Danimarka kalesi: deniz kıyısında sisli taş sur, meşale, uzun taş salon. Prens "a young man with shoulder-length fair hair, a plain black jacket, a black cloak and tall leather boots"; hayalet kral yarı saydam ve zırhlıdır, arkasındaki duvar görünür', MASAL],
  ["(?:ferhat (?:ile|ve) şirin|ferhat(?!.*kardeş)(?=.*(?:şirin için|dağ\\p{L}* del)))", 'eski Anadolu dağları: Ferhat "a strong young man with thick black hair and a short beard, a sweat-stained linen shirt", elinde ağır demir külünk, dik kaya duvarı, kayadan açılan su yolu', "Konu bilinen bir efsanedir: efsanenin bilinen yanı ve sonu değişmez."],
  ["(?:dinozor(?!\\p{L}* (?:kemi|fosil|iskelet|kostüm|oyunca|yumurta kolye))|tyrannosaurus|t-?rex|tireks|velociraptor|triceratops)", 'dinozorun gövdesi yere paralel durur, kalın kuyruğu denge için havada, derisi pullu; T. rex\'in kolları çok kısa ve iki parmaklıdır, üç boynuzlu dinozor dört ayağının üstündedir; boyu yanındaki ağaçla ölçülür, rengi ve derisi her sahnede aynı', ""],
  // Masal ve klasik kahramanlar: çizgi film kılığıyla değil, eski kitaptaki görünüşüyle; telifli çizimlere benzemez.
  ['(?:pinokyo)', 'eski bir İtalyan köyü, oymacı atölyesi. Kahraman "a small wooden puppet boy with a long thin wooden nose, visible peg joints at the elbows and knees, a pointed hat and a suit of flowered paper"; yüzü ve eli tahtadır, burnu yalan söyleyince uzar, bir sahnede kaç karışsa sonrakinde de odur', MASAL],
  ['(?:rapunzel)', 'ormanın ortasında kapısız, merdivensiz, tepede tek penceresi olan taş kule. Kahraman "a young woman with one extremely long thick golden braid and a plain green linen dress"; örgü önce pencerenin demir kancasına dolanır, sonra yere kadar sarkar, tırmanan duvara basarak çıkar', MASAL],
  ['(?:kar(?:lar)? kraliçesi)', 'karlı eski bir kuzey kasabası, sonra buzdan saray. Kraliçe "a tall very pale woman in a long white fur coat and a small crown of clear ice"; onu arayan kız "a small girl in a red wool coat, a gray shawl and brown boots"; buz kesilen çocuğu kızın sıcak gözyaşı çözer', MASAL],
  ['(?:güzel (?:ve|ile) çirkin)', 'ormanda eski taş şato, kış ortasında açmış gül bahçesi. Çirkin "a huge furred creature with curved horns and a dark worn velvet coat, standing on two legs"; kız "a young woman with one dark braid in a plain gray wool dress"; sofrada karşılıklı otururlar, çirkin nazik davranır', MASAL],
  ['(?:oz büyücüsü)', 'mısır tarlası, sarı taş döşeli yol, uzakta yeşil cam şehir. Kahraman "a farm girl with two brown braids in a faded blue cotton dress"; yanında samandan korkuluk, teneke adam ve çekingen bir aslan yürür, dördü hep aynı sıradadır', MASAL],
  ['(?:mogli|mowgli)', 'sık Hindistan ormanı, tapınak yıkıntısı, geniş yapraklar. Kahraman "a ten-year-old boy with long tangled black hair and a plain brown knee-length tunic"; yanındaki siyah panter ve iri ayı gerçek hayvandır, giysisi yoktur', MASAL],
  ['(?:şehrazat|şehrazad|bin ?bir gece)', 'eski doğu sarayında gece: işlemeli yastıklar, asma kandil, kafesli pencere, gökte hilal. Kahraman "a young woman with long black hair under a deep blue veil and a long embroidered robe"; o anlatır, hükümdar dinler, pencere her sahnede biraz daha aydınlanır', MASAL],
  ['(?:moby ?dick|kaptan ahab)', '1840\'ların üç direkli ahşap balina gemisi, gri okyanus. Kaptan "a gaunt man with a gray beard in a long dark coat, with one leg of carved wood"; balina bembeyaz, gemiden uzun, alnı küttür; motor ve çelik gövde yok, kan gösterilmez', "Konu bilinen bir romandır: kahramanın huyu ve kitabın bilinen yanı değişmez."],
  ['(?:arzu (?:ile|ve) kamber)', 'eski Anadolu köyü: taş ev, çeşme, bahçe. Arzu "a young woman in a white headscarf and an embroidered red vest over a long dress", Kamber "a young man with short black hair, a dark vest and baggy brown trousers"; çeşme başında buluşurlar, ölüm gösterilmez', MASAL],
  ['(?:külkedisi|sindirella)', 'mum ışıklı eski bir ev ve saray merdiveni. Kahraman "a young woman with chestnut hair in a loose bun and a patched gray dress with soot on the apron"; baloda "a pale silver ball gown and clear glass slippers"; merdivende tek ayakkabı kalır, öteki ayağı çıplaktır', MASAL],
  ['(?:hansel|gretel)', 'sık karanlık orman, çatısı pasta, penceresi şeker olan küçük ev. Kahramanlar "a small boy in a patched brown jacket and a small girl with two braids in a faded blue dress"; çocuklar her sahnede el eledir, kimse yakılmaz, yaralanmaz', MASAL],
  ['(?:çizmeli kedi)', 'eski bir değirmen ve taş şato. Kahraman "a real tabby cat standing upright on its hind legs in tall brown leather boots, with a cloth bag over one shoulder"; bedeni kedi bedenidir, ön patisiyle torbanın ağzını tutar; sahibi yoksul genç bir değirmencidir', MASAL],
  ['(?:pamuk prenses)', 'ormanda alçak kapılı ahşap kulübe. Kahraman "a young woman with long black hair, very pale skin and a plain dark red wool dress"; yedi cüce "seven short bearded miners in rough brown work clothes", her karede tam yedidir ya da üçü önde görünür; elma parlak kırmızıdır', MASAL],
  ['(?:kibritçi kız)', 'karlı eski şehir sokağı, gece, evlerin camından sarı ışık. Kahraman "a little girl with a thin patched dress, an old brown shawl and a bundle of matches in her apron"; kibrit yanınca yalnız yüzü ve elleri aydınlanır; masal burada bir kapının açılmasıyla biter, ölüm gösterilmez', MASAL],
  ['(?:bremen m[ıi]zıka)', 'gece ormanda penceresi ışıklı bir ev. Kahramanlar "a gray donkey, a brown dog, a tabby cat and a red rooster"; üst üste binince sıra hep budur: altta eşek, sırtında köpek, onun sırtında kedi, en üstte horoz; dördü de gerçek hayvandır, elleri ve giysisi yoktur', MASAL],
  ['(?:çirkin ördek yavru)', 'sazlıklı göl kıyısı, dört mevsim. Kahraman "a large fluffy gray young swan with a dark beak among small yellow ducklings"; ötekilerden iri ve gridir; sonunda "a full-grown white swan with a long curved neck" olur ve kendini durgun suda görür', MASAL],
  ['(?:üç (?:küçük|minik) domuz)', 'çayırda üç ev: biri sarı saman, biri ince dal, biri kırmızı tuğla. Kahramanlar "three small pink piglets", kurt "a big gray wolf"; kurt yanaklarını şişirip üfler, saman ev dağılır, tuğla ev yerinden oynamaz; kimse yenmez', MASAL],
  ['(?:uyuyan güzel)', 'dikenli gül sarmaşığının bütünüyle kapladığı taş şato, içeride herkes uyur, eşya toz içindedir. Kahraman "a young woman asleep on a high bed in a long pale blue dress, hands folded on her waist"; gelen kişi elini tutup adını söyleyince uyanır, sarmaşık çekilir', MASAL],
  ['(?:prenses (?:ve|ile) kurbağa|kurbağa prens)', 'saray bahçesinde taş kuyu. Kahraman "a girl in a simple pale green gown holding a golden ball the size of an apple"; kurbağa "a real small green frog", avuç kadardır, giysisi ve tacı yoktur, taşın üstünde oturup konuşur; top kuyuya düşer, onu ağzıyla değil kollarıyla iterek çıkarır', MASAL],
  ['(?:kral çıplak|kralın yeni (?:giysi|elbise|kıyafet))', 'eski şehirde kalabalık tören caddesi. Kral hiçbir karede çıplak değildir: "a stout king in a crown and a long white undershirt down to his knees with white long underpants"; terziler boş elleriyle havada kumaş tutar gibi yapar; gerçeği kalabalıktan bir çocuk parmağıyla gösterir', MASAL],
  ['(?:parmak çocuk)', 'eski köy evi. Kahraman "a tiny boy exactly as tall as a thumb, in a small brown tunic"; boyu her sahnede yanındaki kaşık, düğme ya da ayakkabıyla ölçülür, büyük insanlarla aynı karede onların avucundadır', MASAL],
  ['(?:fasulye sırığı|sihirli fasulye)', 'küçük köy evi, arkasında buluta giren sırık. Kahraman "a thin boy in a patched green jacket"; sırık "a twisted green beanstalk as thick as a tree trunk with broad leaves", çocuk yaprak saplarına basarak tırmanır; bulutun üstündeki şatoda her eşya onun boyundan büyüktür', MASAL],
  ['(?:kavalcı(?=.*(?:fare|sıçan|köy))|farel[ei] köy)', 'dar sokaklı, taş döşeli eski Alman kasabası. Kahraman "a tall thin man in a long coat, one half red and one half yellow, playing a wooden pipe"; fareler arkasında tek yöne akan kahverengi bir sel gibi yürür, o hep öndedir, kavalı iki eliyle ağzında tutar', MASAL],
  ['(?:altın yumurtla)', 'eski bir köy kümesi, saman. Tavuk "a real plump brown hen", yumurta "one shiny solid gold egg of normal hen egg size"; her gün tek yumurta vardır, tavuk kesilmez ve yaralanmaz; altın yalnız yumurtadadır', MASAL],
  ['(?:yalancı çoban)', 'köyün üstündeki yeşil tepe. Kahraman "a teenage shepherd boy in a brown felt vest with a wooden stick"; iki kez bağırınca köylüler tepeye koşar ve sürü sakin otlar; üçüncüde kurt gerçekten ağaçların arasındadır ve kimse gelmez; koyunlar kaçışır, hiçbiri parçalanmaz', MASAL],
  ['(?:g[uü]lliver)', '1700\'lerin kumsalı. Kahraman "a full-size man with a brown ponytail, a long blue coat and knee breeches"; küçük insanlar onun orta parmağı kadardır, yüzlercedir; o sırtüstü yatar, bedeni ince iplerle küçük kazıklara bağlıdır, küçükler göğsünde yürür', MASAL],
  ['(?:don ?kişot|sancho)', '1600\'lerin kuru İspanyol ovası, beyaz yel değirmenleri. Kahraman "a tall, very thin old man with a pointed gray beard, dented old armor and a long lance on a bony white horse"; yanındaki "a short round man in a brown vest on a small donkey"; değirmenin kanadı mızrağı kapar, adam sağ kalır', MASAL],
  ['(?:frankens?tein)', '1790\'ların taş kulesi, mum ışığı, fırtına. Yaratık "a very tall man with pale yellowish skin, long straight black hair, thin stitched scars on his neck and a long dark coat"; bakışı üzgündür, saldırmaz; boynunda vida, düz kafa yoktur; bilgin "a thin young man in a white shirt"', MASAL],
  ['(?:sherlock|holmes)', '1890\'ların sisli Londra\'sı: gaz lambası, atlı araba, ıslak taş yol. Kahraman "a tall thin man with a sharp nose, gray eyes, a long dark wool coat and a black top hat"; ipucunu büyüteçle bulur: camı eşyaya bir karış uzaktan, tek elle tutar; silah ve pipo yok', MASAL],
  ['(?:robinson(?! caddesi))', '1660\'ların ıssız adası: kum, palmiye, kazıklı çitli kulübe. Kahraman "a sunburned man with a long brown beard, a goatskin jacket, goatskin knee breeches and a goatskin umbrella"; kumdaki ayak izi çıplak ve tektir, onu görünce donar; gemi enkazı uzakta kayalıktadır', MASAL],
  ['(?:alice|alis)(?=.*(?:harika|tavşan|diyar|ayna|delik))', 'tuhaf büyüklükte bitkili bir bahçe. Kahraman "a girl with straight brown hair in a plain yellow knee-length dress and a white apron"; tavşan "a white rabbit in a small checked waistcoat with a pocket watch"; boyu değişirse yanındaki masadan okunur', MASAL],
  ['(?:kaptan nemo|denizler altında)', '1860\'ların denizaltısı: perçinli demir gövde, kadife koltuk, pirinç göstergeler, büyük yuvarlak cam. Kahraman "a tall man with a short black beard and a dark blue naval coat"; dışarıda dev mürekkep balığı camı kolu ile sarar, içeride su yoktur', MASAL],
  ['(?:heidi)', 'yazın Alp çayırı, ahşap dağ kulübesi, uzakta karlı doruklar, boynu çanlı keçiler. Kahraman "a small barefoot girl with short dark curly hair and a red dress"; dedesi "a tall old man with a thick gray beard and a brown vest"', MASAL],
  ["(?:kırmızı başlıklı)", 'kız "a little girl in a bright red hooded cloak with a wicker basket", sık çam ormanı, ahşap kulübe; kurt gerçek bir gri kurttur', MASAL],
  ["(?:çirkin ördek|bir varmış bir yokmuş|grimm masal|andersen masal)", 'eski bir Avrupa köyü ya da ormanı, elde dokunmuş sade giysiler, mum ve fener ışığı; kahraman bilinen çizgi filmdeki kılığıyla değil, masaldaki sade hâliyle çizilir', MASAL],
  // Kaynaklar: dergipark.org.tr (Osmanlı erkek modası; Anadolu'nun televizyonla tanışması, 1970-1985), en.wikipedia.org/wiki/Trams_in_Istanbul_(1871-1966), en.wikipedia.org/wiki/Ottoman_clothing.
  ["(?:(?:19)?[56]0|ellili|altmışlı)(?:'?l[ae]r(?![ıi]nd)\\p{L}*|(?:'?l[ıi])? yıllar\\p{L}*)", '1950\'lerin Türkiye\'si: yuvarlak hatlı otomobil, ahşap kasalı radyo, kömür sobası, kasket ya da fötr şapka, yelek, uzun pardösü, diz altı kloş elbise, cam şişe, kese kâğıdı; televizyon, plastik poşet, cep telefonu yok', DONEM],
  ["(?:(?:19)?[78]0|yetmişli|seksenli)(?:'?l[ae]r(?![ıi]nd)\\p{L}*|(?:'?l[ıi])? yıllar\\p{L}*)", '1970\'lerin Türkiye\'si: köşeli hatlı küçük otomobil, ahşap kasalı tüplü televizyon, çevirmeli ev telefonu, geniş yakalı gömlek, paçası genişleyen pantolon, örgü yelek, desenli duvar kâğıdı, soba; cep telefonu, düz ekran, LED ışık yok', DONEM],
  ["(?:(?:19)?90|doksanlı)(?:'?l[ae]r(?![ıi]nd)\\p{L}*|(?:'?l[ıi])? yıllar\\p{L}*)", '1990\'ların Türkiye\'si: tüplü televizyon, kablolu ev telefonu, sokakta telefon kulübesi, kasetçalar, bol kot pantolon, renkli rüzgârlık, köşeli hatlı otomobil; akıllı telefon, düz ekran, LED ışık yok', DONEM],
  ["(?:19[234]0(?:'?l[ae]r(?![ıi]nd)\\p{L}*|(?:'?l[ıi])? yıllar\\p{L}*)|(?:yirmili|otuzlu|kırklı) yıllar\\p{L}*|cumhuriyet'?in ilk yıl|köy enstitü)", '1930\'ların Türkiye\'si: kasket, yelek, yamalı ceket, diz altı sade elbise, başörtüsü, gaz lambası, kara tahta, odun sobası, buharlı tren, at arabası, taş ya da kerpiç ev; televizyon, plastik, asfalt köy yolu yok', DONEM],
  ["eski istanbul(?! (?:kart|fotoğraf|resm|resim|plak))", '1890\'ların İstanbul\'u: ahşap cumbalı evler, taş döşeli yokuş, atlı tramvay, kürekli kayık, gaz lambalı sokak feneri; erkekte kırmızı fes ve koyu uzun ceket, kadında uzun ferace ve ince başörtüsü; otomobil, asfalt, elektrik teli yok', DONEM],
  ["osmanlı(?:'?(?:da|lar|nın)|\\p{L}*)? (?:dönem|zaman|devri|çağı|köy|mahalle|çarşı|imparatorluğu|devleti|esnaf|usta|meyhane|hamal|okçu|haberci|postacı|posta tatar|çoban|terzi|saatçi|fırıncı|hekim|aşçı|hattat|davulcu|denizci|kayıkçı|cerrah|kâtip|katip|çocu[kğ]|kadın|kızı|demirci|berber|hamam|kahvehane|balıkçı|tüccar|kasaba|sokak(?! lezzet)|sokağ)\\p{L}*|(?<!\\p{L})osmanlı'?da(?!\\p{L})", '1700\'lerin Osmanlı mahallesi: ahşap cumbalı evler, taş döşeli dar sokak, bakır kap, yağ kandili; erkekte sarık, mintan, yelek, kuşak, şalvar; kadında şalvar, uzun entari, sokakta ferace ve ince beyaz yaşmak; fes, elektrik, cam ampul, motorlu araç yok', DONEM],
  ["selçuklu(?!'?(?:da|dan|ya|yı|nın)(?!\\p{L})| (?:üniversite|belediye|ilçe|mahalle|spor|stad))", '13. yüzyıl Anadolu\'su: taş kervansaray, yüksek oymalı taş kapı, turkuaz çini, yün kaftan, kürk kenarlı başlık, deve ve at kervanı, yağ kandili; barut, cam ampul, sarıklı saray yok', TARIH],
  ["(?:antik|eski) yunan|(?:antik )?(?:atina|sparta)lı\\p{L}*(?=.*(?:asker|savaş|filozof|heykelt|çömlekçi|hoplit|tapınak|zeus|yarış|köle|denizci))|sparta(?!küs)|olimpos(?=.*(?:tanrı|zeus|hera|athena|apollon|tapınak|efsane|mitoloji|herkül))", 'antik Yunan: beyaz tunik ve omuza atılan yün kumaş, deri sandalet, mermer sütunlu yapı, kırmızı boyalı çömlek, tunç miğfer ve yuvarlak kalkan, zeytinlik; üzengi, cam pencere, kâğıt yok', ""],
  ["(?:hitit|sümer(?!bank)|babil(?!l)|asurlu|urartu|lidyalı)\\p{L}*|frig(?:ya|li|ler)?(?!\\p{L})(?! vadi)", 'Tunç Çağı\'ndan Demir Çağı\'na Anadolu ve Mezopotamya: kerpiç ev, taş temel, dokuma yün giysi, çıplak ayak ya da deri çarık, tunç alet, kil tablet, öküz arabası; kâğıt, cam pencere, çelik zırh, üzengi yok', ""],
  ["(?:göktürk(?!\\p{L}* (?:mahalle|evleri|semt))|hun (?:çocu|kızı|kadın|köyü|çadır|okçu|asker|atlı|imparator|hükümdar|ordu|savaşçı)|atilla'?nın ordu|mete han|kürşad|bilge kağan|kültigin|cengiz han|moğol (?:asker|ordu|atlı|istila))", 'eski Türk bozkırı ve dağları: keçe çadır, kısa bacaklı at, kürk kenarlı börk, deri ve pul zırh, kavisli yay, ok, kavisli kılıç, yazılı dikili taş; barut, tüfek, elektrik yok', TARIH],
  // 53. paket: çağı söylenmeyen ama yalnız eskide geçen konular. Yazılmayınca kral takım elbiseli, kuşatma askeri tüfekli çiziliyordu.
  ["(?:tulumbacı)", '1890\'ların İstanbul\'u: ahşap cumbalı evler, taş döşeli yokuş, gaz lambalı fener; tulumbacılar kısa beyaz keten gömlekli, dizden aşağısı çıplak, kırmızı feslidir, dördü küçük ahşap su pompasını omuzlarındaki iki sırıkta taşır; itfaiye arabası, kask, elektrik yok', ""],
  ["(?:ilk (?:buharlı )?tren(?=.*istanbul)|istanbul'?\\p{L}* (?:gelen )?ilk (?:buharlı )?tren|(?:şark|orient) ekspres)", '1880\'lerin İstanbul\'u: bacası dumanlı siyah buharlı lokomotif, ahşap yolcu vagonu, gaz lambalı taş istasyon; erkekte kırmızı fes ya da silindir şapka ve koyu uzun ceket, kadında uzun etek ve ferace; otomobil, elektrik yok', ""],
  ["(?:(?:mancını[kğ]|koçbaşı)(?!\\p{L}* (?:oyun|deney|ödev))|kale(?:yi|nin|si)? kuşat|kaleye (?:\\p{L}+ )?(?:tünel|saldır|hücum|sızan|sızı)|kuşat\\p{L}* (?:kale|sur)|sur(?:lara|lardan|ları|larda) (?:tırman|sav|nöbet|bekle)|(?:iki|düşman) ordu(?!.*(?:tank|robot|uzay|karınca|zombi|drone|uça|cüce|elf|ork))|surların (?:önünde|üstünde|üzerinde|dibinde|tepesinde)(?=.*(?:asker|nöbet|okçu|bekle|savaş))|kale(?:nin)? kapısı\\p{L}*(?=.*(?:nöbet|asker|bekçi|ayı|düşman|ordu))|nöbetçi\\p{L}* kale|kale(?:de|deki|nin) nöbet|kaleden kaç|kılı(?:cını|ç) (?:bile|kuşan|çek)\\p{L}* asker|asker\\p{L}* kılı(?:cını|ç)(?! balı)|okçu (?:asker|birli)|zindan(?:da|dan|ın|daki|a)?(?!\\p{L})|cella[td](?!\\p{L}* (?:mezar|çeşme)))", 'ortaçağ: yüksek taş surlu kale, kaba yün tunik, zincir örgü zırh, düz çelik miğfer, mızrak, ok ve yay, meşale, ahşap merdiven; ateşli silah, kamuflaj, elektrik, motorlu araç yok', ""],
  ["(?:çin (?:imparator|saray|prens)|çin sedd\\p{L}*(?:'\\p{L}+)? (?:yap|nöbet|bekçi|işçi|taş|inşa)|çin'?deki imparator|(?:eski|antik) çin(?!\\p{L}))", '15. yüzyıl Çin\'i: kırmızı sütunlu, kıvrık çatılı ahşap saray ya da sırtlarda uzanan taş duvar, uzun ipek giysi, askerde küçük metal plakalı deri zırh, siyah kumaş başlık, kâğıt fener, mangal; elektrik, cam pencere, motorlu araç yok', ""],
  ["(?<!(?:^|[^\\p{L}])(?:küçük|ay|uzay|deniz|bulut|yıldız|karınca|arı|aslan|orman|hayvan|hayvanlar|goril|pop|rock|arabesk|rap|kebap|döner|gol|satranç|poker|mahallenin|galaksi|robot|mars|mısır|japon|hint|hintli|arap|pers|iran|rus|kore|afrika|zulu|moğol|türk|roma|bizans|su altı|sualtı|doğum gününde|terk edilmiş|perili|hayaletli|satılık|eski|miras kalan) )(?:kral(?:ın|lı[kğ]\\p{L}*)?|kralı (?=(?:güldür|kandır|kurtar|uyar|iyileştir|kızdır|bekle|ara|sev)\\p{L}*)|kraliçe(?:nin|yi|ye)?|prens(?:in|i|e)?|prenses(?:in|i|e)?|soytarı(?:nın|sı)?|veliaht(?:ın)?|şato(?:da|nun|daki|ya|dan)?)(?!\\p{L})(?! (?:gibi|dairesi|odası|koltuğu|yolu|mezar|adaları|elbise|kostüm|tacı al|çikolata|doğum|tv|dizisi|filmi|penguen|kelebek|kobra|yengeç|arı|aslan|midas|süleyman|davut|arthur))(?!.*(?:(?<!at )araba|telefon|televizyon|otobüs|uça[kğ](?!urtma)|market|internet|okul|lise|metro|futbol|gökdelen|helikopter|motosiklet|ofis|şirket|bilgisayar|robot|uzay))", 'masal çağı, ortaçağ Avrupa\'sı: yüksek kuleli taş şato, taş döşeli avlu, meşale ve mum, atlı tahta araba; yün, keten ve kadife uzun giysi, kralda, kraliçede ve prenseste ince sade altın taç (her sahnede aynı taç); elektrik, motorlu araç, takım elbise, ateşli silah yok', ""],
  ["(?:aztek|maya (?:tapına|uygarlı|takvim|kral|şehr|kent|rahi[pb]|çocu|savaşçı|piramit|köy|halk))(?!.*(?:bul(?:an|du|uyor)|keşfe|kaşif|macera|gez))", '16. yüzyılın başında Orta Amerika: yağmur ormanı, basamaklı taş piramit, pamuklu örtü ve peştamal, renkli uzun tüylü başlık, yeşim taşı kolye, hasır sandalet, taş ve obsidyen alet; at, tekerlek, demir, cam, ateşli silah yok', ""],
  ["(?:inka(?:lar|ların|nın)?(?!\\p{L}))(?!.*(?:bul(?:an|du|uyor)|keşfe|kaşif|macera|gez|altını))", '16. yüzyılın başında And Dağları: dik yamaçta taş teraslar, harçsız iri taş duvar, saz dam, renkli geometrik dokuma yün pelerin, kulakları örten yün başlık, lama; at, tekerlek, demir, cam, ateşli silah yok', ""],
  ["(?:köle gemi|köle tacir|köle tüccar)", '1700\'ler: üç direkli ahşap yelkenli, keten gömlek, kaba kumaş pantolon, üç köşeli şapka, yağ kandili, halat ve fıçı; motorlu araç, elektrik yok. Tutsaklar onurlu gösterilir: yüzleri ve birbirine uzanan elleri görünür, yara ve kırbaç gösterilmez', ""],
  ["(?:kızılderili|apaçi(?! (?:genç|müzi|dans|saç|helikopter))|siu(?:lar)? (?:köy|savaşçı|çocu))", '1850\'lerin Kuzey Amerika düzlüğü: uzun direkli deri çadır, saçaklı deri gömlek, boncuk işli yumuşak ayakkabı, iki uzun örgülü siyah saç, benekli at; otomobil, elektrik, beton yol yok', ""],
  ["(?:lale devri|sadabad)", '1720 dolayı İstanbul\'u: uzun havuzlu bahçe, sivri ince yapraklı laleler, ahşap köşk, sarık, geniş kollu kaftan, kürekli kayık, mum ve yağ kandili; fes, elektrik, motorlu araç yok', ""],
  ["(?:efeler|zeybekler|efe (?:dağdan in|ağayı|zeybek)|çakırcalı)(?!.*(?:maç|takım|spor|gösteri|ilçe|beledi|mahalle|cadde|semt))", '1900\'lerin Ege dağları: zeytinlik, taş evli köy, at ve eşek; efede kısa işlemeli cepken, diz üstünde biten bol şalvar, belde geniş kuşak, püsküllü başlık, dize kadar deri tozluk; otomobil, elektrik yok', ""],
  ["(?:ilk kadın pilot|sabiha gökçen(?! hava))", '1930\'ların Türkiye\'si: açık kokpitli, üst üste iki kanatlı, bez kaplı pervaneli uçak, deri başlık, yuvarlak cam gözlük, uzun deri ceket, çim pist, ahşap hangar; jet, radar, beton kule yok', ""],
  ["(?:harf (?:devrim|inkılab|inkılap)|millet mektep|cumhuriyetin (?:ilk|kurul|ilan)|ilk kadın (?:doktor|öğretmen|avukat|hakim|hâkim|muhtar|milletvekil))", '1930\'ların Türkiye\'si: kasketli ve yelekli erkek, diz altı sade etekli kadın, tahta sıralı sınıf, kara tahta, odun sobası, gaz lambası, at arabası; televizyon, plastik, cep telefonu yok', ""],
  ["(?:dadaloğlu|karacaoğlan|pir sultan)", 'eski Anadolu yaylası: siyah kıl çadır, at, koyun sürüsü, uzun saplı bağlama, yün kuşak, keçe başlık, çarık, odun ateşi; otomobil, elektrik, tüfekli asker yok', ""],
  ["(?:ahi evran(?! (?:üni|mah|cad|hast))|hacı bektaş(?! (?:ilçe|beled|cad|üni))|ahilik|ahi ocağı)", '13. yüzyıl Anadolu\'su: ahşap direkli taş avlu, deri ve bakır işleyen ustalar, yün hırka, geniş kuşak, keçe külah, çarık, yağ kandili; barut, elektrik, cam ampul yok', ""],
  ["(?:bizanslı|bizans (?:imparator|asker|saray|prens|ordu|köy|gemi|dönem)|konstantinopolis)(?!.*(?:para|sikke|mozai))", '10. yüzyıl Konstantinopolis\'i: kat kat taş surlar, kubbeli büyük taş yapılar, mermer sütunlu cadde, duvarda altın renkli mozaik, uzun işlemeli tunik, pelerin, yağ kandili; minare, ateşli silah, elektrik yok', ""],
  ["(?:çatalhöyük)", 'MÖ 7000 Çatalhöyük: duvar duvara bitişik düz damlı kerpiç evler, sokak yok, eve damdaki delikten ahşap merdivenle inilir, duvarda kırmızı boğa resmi, post ve keten giysi, taş alet; metal, tekerlek, at yok', ""],
  ["(?<!(?:para|aşk|moda|telefon|iş) )köle(?:ler|nin|lerin|yi|leri)?(?!\\p{L})(?! (?:gibi|değil|ol|tacir|tüccar|gemi))", 'eski Akdeniz: kaba keten tunik, ip kemer, deri sandalet, taş ocağı ya da taş avlu, demir zincir halkası, yağ kandili; motorlu araç, elektrik, ateşli silah yok. Kişi onurlu gösterilir: başı dik, yüzü görünür; yara ve kırbaç gösterilmez', ""],
  ["(?<!(?:ukrayna|rus|suriye|ırak|irak|filistin|gazze|israil|iran|afgan|kore|vietnam|bosna|karabağ|ermen|azerbaycan|libya|yemen|pkk|terör|güneydoğu|hendek|drone|dron|robot|uzay|kar topu|kartopu|oyun|paintball).*)siper(?:de|deki|den|lerde|lerdeki|lerden)(?!\\p{L})(?!.*(?:ukrayna|rus|suriye|ırak|irak|filistin|gazze|israil|afgan|kore|vietnam|bosna|karabağ|libya|yemen|drone|dron|robot|uzay|kartopu|kar topu|telefon|paintball))", '1915 dolayları: toprağı kum torbasıyla desteklenmiş dar siper, çamur, tahta basamak, dönemin kalın yün üniforması, bacakta dolak, sırtta kaba çanta, gaz lambası; kamuflajlı giysi, plastik, telsiz, bayrak ve arma yok', ""],
].map(([a, b, c]) => [soz(a), b, c]);
/** Çocukların en çok yazdığı kahramanlar: bedeni ve kılığı baştan bellidir, sahneden sahneye değişmez. Çağıyla birlikte yazılabilir ("Osmanlı sarayında bir vampir"). */
export const VARLIKLAR = [
  ["deniz ?kız(?:ı(?!l)|lar)", 'deniz kızının belden aşağısı balık kuyruğudur, bacağı ve ayağı yoktur: "below the waist one long scaled fish tail ending in a wide fin"; kuyruğunu dalgalandırıp yüzer, karada kayaya oturur, ayakta durmaz ve yürümez; üstünde yosun yeşili dokuma bir bluz vardır'],
  ["korsan(?! (?:taksi|yazılım|kitap|yayın|cd|site))", 'korsan 1700\'lerdendir: üç köşeli şapka ya da baş bezi, keten gömlek, deri kuşak, kısa kavisli kılıç, üç direkli ahşap yelkenli; motor ve çelik gövde yok'],
  ["(?:kovboy(?! (?:şapka|çizme))|vahşi batı)", '1880\'lerin kovboy kasabası: geniş kenarlı şapka, deri yelek, boyun bezi, çizme, ahşap yapılar, toprak yol; motorlu araç, asfalt, elektrik direği yok'],
  ["orta ?çağ(?!.*(?:şövalye|savaş|asker|kuşat|turnuva|zırh|kral|ordu|kılıç|okçu|kale))", 'ortaçağ Avrupa\'sı: kaba yün tunik, deri kemer, keten başlık, yün etek, deri ayakkabı; ahşap çatkılı ve saz damlı ev, çamurlu dar sokak, tahta kova, demir kazan, meşale; cam ampul, ateşli silah, elektrik, patates ve domates yok'],
  ["(?:şövalye(?! yüzü)|orta ?çağ)", 'ortaçağ Avrupa\'sı: zincir örgü ve düz çelik zırh, yün pelerin, uzun düz kılıç, taş kale, meşale; ateşli silah, elektrik yok; zırhlı biri ağır adımla yürür, zırhı her sahnede aynıdır'],
  ["zombi", 'zombi ağır aksak yürür, bir ayağını sürür; derisi gri, giysisi yırtık ve tozludur; kan, açık yara, kopuk uzuv gösterilmez'],
  ["vampir(?! yarasa)", 'vampir solgun yüzlü, geriye taranmış koyu saçlı, uzun koyu paltolu, sivri iki dişli biridir; yalnız gece ya da kapalı yerde görünür; ısırma ve kan gösterilmez'],
  ["kurt ?adam", 'kurt adam iki ayağı üstünde duran, kurt başlı, gri tüylü, yırtık pantolonlu bir yaratıktır; boyu ve tüyü her sahnede aynıdır, insandan kurda dönüşme aynı sahnede gösterilmez'],
  ["(?:uzaylı|ufo)", 'uzaylı her sahnede aynıdır, boyu, derisinin rengi, gözleri ve parmakları konuda ne yazıyorsa öyle, karakter ya da ikinci alanında yazılır ("a waist-high alien with smooth pale green skin, [göz sayısı] and three long fingers")'],
  ["(?:hayalet(?! (?:ağ|gemi|şehir|kasaba|köy|yazar)))", 'hayalet yarı saydamdır, ardındaki duvar içinden görünür, gölgesi yoktur, ayakları yere değmeden süzülür'],
  ["mumya(?!\\p{L}* (?:nasıl|neden|niye|niçin) yap| yap|la(?:ma|nı|y|dı|rlar|rdı))", 'mumya baştan ayağa sararmış keten şeritlerle sarılıdır, kollarını hafif öne uzatıp ağır yürür; şeritlerin altından yalnız gözleri görünür, çürüme gösterilmez'],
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
  ["(?:hades(?!\\p{L}{3}))", 'Hades uzun siyah saçlı, kısa koyu sakallı, solgun bir adamdır, koyu mor kumaşa sarılıdır; yeraltındaki taş tahtında oturur, yanında üç başlı siyah bir köpek vardır, ışık yerdeki soluk mavi nehirden gelir'],
  ["(?:odin(?!\\p{L}{3}))", 'Odin uzun gri sakallı, tek gözü bezle kapalı yaşlı bir adamdır, geniş kenarlı şapka ve koyu mavi yün pelerin giyer, elinde uzun mızrak vardır; iki karga omuzlarına konar'],
  ["(?:thor(?!\\p{L}{2}))", 'Thor kızıl saçlı ve kızıl sakallı, iri yarı bir adamdır, kürk yakalı deri giysi ve geniş kemer giyer; elinde kısa saplı ağır demir çekiç vardır, onu kaldırınca bulutların arasında şimşek çakar; film zırhı ve kırmızı pelerin yoktur'],
  ["(?:loki(?!\\p{L}{2}|\\s+anten))", 'Loki ince yüzlü, kızıl saçlı, kurnaz bakışlı bir adamdır, koyu yeşil yünden eski kuzeyli giysisi vardır; boynuzlu miğfer ve film giysisi yoktur'],
  ["(?:güneş tanrısı ra|tanrı ra|ra tanrısı)(?!\\p{L})", 'Ra şahin başlı, insan gövdeli bir varlıktır, başının üstünde altın bir güneş diski durur; beyaz keten etek ve geniş altın yakalık giyer, güneş kayığının ortasında ayakta durur'],
  ["anubis", 'Anubis siyah çakal başlı, insan gövdeli bir varlıktır: dik iki kulak, geniş altın yakalık, beyaz keten etek; elinde iki kefeli terazi tutar, bir kefede beyaz bir tüy vardır; taş salon meşaleyle aydınlanır'],
  ["athena", 'Athena uzun boylu, kestane saçlı bir kadındır: tunç miğfer, beyaz uzun giysi, bir elinde mızrak, ötekinde yuvarlak kalkan; omzunda küçük bir baykuş oturur'],
  ["afrodit", 'Afrodit uzun dalgalı altın saçlı bir kadındır, omuzdan bileğe inen açık pembe bol bir giysi giyer; iri bir deniz kabuğunun önünde durur, köpük ayaklarına gelir'],
  ["sisifos", 'Sisifos kaslı, sakallı, kısa kahverengi tunikli bir adamdır; boyunu aşan yuvarlak kayayı dik yamaçta iki avcu ve omzuyla iter, tepeye varınca kaya geri yuvarlanır, arkasından yürüyerek iner'],
  ["(?:loch ness|nessie)", 'Loch Ness canavarı uzun ince boyunlu, küçük başlı, koyu gri ıslak derili dev bir göl yaratığıdır; sudan yalnız boynu ve sırtının iki kamburu çıkar; göl siyah ve sislidir, kıyıda yıkık bir kale durur'],
  ["(?:merlin(?! monro))", 'Merlin beline inen beyaz sakallı yaşlı bir adamdır, koyu mavi başlıklı cüppe giyer, elinde budaklı uzun bir asa vardır; şapkasında yıldız yoktur'],
  ["şimşon|samson(?!\\p{L})", 'Şimşon çok uzun örgülü siyah saçlı, çok güçlü bir adamdır, sade keten tunik giyer; iki kolunu iki taş sütuna dayayıp iter'],
  ["zeus", 'Zeus beyaz sakallı, güçlü, beyaz kumaşa sarılı bir adamdır, elinde parlayan bir şimşek tutar; bulutların üstündeki mermer sütunların önünde durur'],
  ["noel baba", 'Noel Baba beyaz sakallı, tombul, yuvarlak gözlüklü yaşlı bir adamdır: beyaz kürk kenarlı kırmızı palto ve başlık, siyah kemer, siyah çizme, sırtında kahverengi çuval; kızağını ren geyikleri çeker'],
  ["(?<!mutfak )(?<!temizlik )robot(?!ik|\\p{L}* (?:süpürge|kol))", 'robotun tarifi, kahraman değilse "ikinci" alanında, boyu, gövdesinin rengi ve gözlerinin ışığıyla yazılır ("a human-sized dented grey steel robot with a round head and two glowing amber eyes"); derisi, dudağı ve dişi yoktur; işi olan her sahnede yalnız eli değil bütün bedeni görünür'],
  ["goblin", 'goblin insanın beline gelir: kırışık yosun yeşili deri, uzun sivri kulak, kanca burun, iri sarı göz; yaması olan kaba giysi giyer; karakter "a waist-high goblin with wrinkled moss green skin, long pointed ears" diye başlar, "man" yazılmaz'],
  ["(?<!internet |medya )troll?(?=l[ae]r|[üue]?n?(?!\\p{L}))(?!\\p{L}* (?:tekne|ağ|av|hesa[pb]|yorum|balı[kğ]))", 'trol üç metre boyundadır: kaba gri yeşil deri, koca yuvarlak burun, dizine değen kalın kollar, dağınık kahverengi saç; ağır ve yavaş yürür ("a three-metre-tall troll with rough grey-green skin")'],
  ["ork(?=l[ae]r|[ue]?(?!\\p{L}))", 'ork geniş omuzludur: koyu yeşil deri, alt çenesinden çıkan iki kısa diş, yassı burun, örgülü siyah saç, deri ve demir zırh ("a broad-shouldered orc with dark green skin, two short lower tusks"); kan gösterilmez'],
  ["golem", 'golem kaba gri taşlardan örülü üç metrelik bir bedendir: boynu yoktur, kolları kalın ve yuvarlaktır, gözleri iki küçük kehribar ışıktır; her adımda yer titrer, konuşmaz, yüzü kıpırdamaz'],
  ["elf(?=l[ae]r|[ie]?n?(?!\\p{L}))", 'elf insan boyunda, ince yapılıdır: uzun sivri kulak, düz uzun saç, yaprak yeşili ve kahverengi sade giysi; sivri kulağı her sahnede görünür ("with long pointed ears")'],
  ["gnom(?=l[ae]r|[ue]?n?(?!\\p{L}))", 'gnom insanın dizine gelir: uzun beyaz sakal, yuvarlak pembe yanak, iri burun, sivri kırmızı keçe şapka; ölçüsü yanındaki mantardan ve çiçekten okunur'],
  ["dev kertenkele", 'dev kertenkele otobüs boyundadır: kaba koyu yeşil pul, yassı geniş baş, yana açık dört kıvrık pençeli bacak, kalın uzun kuyruk; karnı yere yakın koşar, iki ayağı üstüne kalkmaz'],
  ["(?:sentor\\p{L}*|atadam(?!ı(?!n)|a(?!\\p{L}))\\p{L}*|at adamlar(?!\\p{L})|yarı at yarı (?:adam|insan)\\p{L}*)(?! (?:gibi|heykel|düş))", 'sentorun belden yukarısı deri yelekli, sakallı bir adam, aşağısı dört bacaklı kestane rengi bir attır: iki kolu ve dört bacağı vardır, insan bacağı yoktur; at gibi koşar'],
  ["grif(?:f?in|on)(?!dor)", 'griffinin başı, ön pençeleri ve kanatları kartalın, gövdesi, arka ayakları ve kuyruğu aslanındır; at boyundadır, altın kahverengi tüylüdür, iki kanadı birlikte iner kalkar'],
  ["gargoyl", 'gargoyl insan boyunda, yıpranmış gri taştandır: kısa burun, iki küçük boynuz, yarasa kanadı gibi katlı iki kanat; kıpırdarken taştan toz dökülür, rengi değişmez'],
  ["hidra(?!s|t|f|\\p{L}* ada)", 'hidranın tek gövdesi, dört bacağı ve üç uzun boynu vardır, her boynun ucunda bir yılan başı durur; koyu yeşil pulludur, baş sayısı her sahnede üçtür'],
  ["(?:üç başlı köpe[kğ]|k?[sc]?erber[ou]s)", 'üç başlı köpek at boyunda, siyah kısa tüylüdür: tek gövde, dört bacak, yan yana üç aynı baş; üçü de aynı yere bakar, baş sayısı değişmez'],
  ["gulyabani", 'gulyabani üç metreye varan, ince, yaşlı bir devdir: beline inen beyaz sakal, yırtık uzun kahverengi cüppe, uzun asa, geriye dönük çıplak ayaklar; geceleyin yolda yalnız görünür, yüzü yakından gösterilmez'],
  ["buz devi", 'buz devi üç katlı ev boyundadır, soluk mavi buzdandır: sakalı buz sarkıtıdır, omuzlarından kırağı dökülür; yürürken bastığı yer donar'],
  ["(?:ateş cini|ateşten cin)", 'ateş cininin belden yukarısı kor turuncusu tenli iri bir adam, aşağısı bacaksız tek bir alev kuyruğudur; ışığı çevresini turuncuya boyar, dokunduğu ağaç yanmaz'],
  ["satir(?=l[ae]r|[ie]?(?!\\p{L}))(?! (?:satır|başı|sonu))", 'satirin belden yukarısı kıvırcık saçlı, iki küçük boynuzlu bir adam, aşağısı kahverengi tüylü iki keçi bacağıdır, ayağı toynaktır'],
  ["siren(?:l[ae]r)?(?!\\p{L})(?! (?:sesi|çal))(?=.*(?:deniz|gemi|kaptan|tayfa|şarkı))", 'siren kayalıkta oturan uzun saçlı bir kadındır, deniz rengi uzun giysi giyer, kollarının altından gri tüylü iki kanat iner; şarkı söyler, gemi kayaya yaklaşır'],
  ["(?:kanatlı melek|melek(?:ler)? (?:gökten|(?:yere|yeryüzüne) (?:in|kon|süzül)\\p{L}*)|gökten (?:\\p{L}+ )?melek)", 'melek beyaz uzun giysilidir, sırtında iki büyük beyaz tüylü kanat vardır; ayakları yere yavaşça değer, ışık arkasından gelir, yüzü yumuşak ve sakindir; başında halka yoktur'],
  ["cadı(?!r)", 'cadı sivri siyah şapkalı, koyu yün pelerinlidir; süpürgeyle uçarken sapa ata biner gibi oturur ve iki eliyle sapı tutar'],
].map(([a, b]) => [soz(a), b]);
// "Köylülerin hayalet sandığı ışık": seyircinin yanlış sandığı varlık çizilmez.
const SANILAN = K.u`(?<!\p{L})(?:san(?:ır|dığı|dı|ıyor|an|ılan|ıp)|zannet)\p{L}*|(?<!\p{L})(?:hayalet|vampir|zombi|uzaylı|cadı|korsan|mumya|ninja|şövalye|kovboy|deniz ?kızı|yeti|peri|cin|medusa|zeus|noel baba|şahmeran|goblin|trol|golem|elf|gnom|sentor|griffin|gulyabani|dev kertenkele)\p{L}*\s+(?:değil|gibi|kadar|misali)(?!\p{L})`;
// "Titanik maketi yapan dede", "Apollo adlı köpek", "Sezar salatası", "Cadılar Bayramı", "korsan kostümlü çocuk": söz bir adın, eşyanın, kılığın ya da gösterinin içindedir; konu bugünde geçer.
const BUGUNKU = tembel(() => new RegExp(`(?<!\\p{L})(?:${["kostüm", "kılığı(?:nda|na|ndaki)(?!\\p{L})", "kıyafet(?:li|i(?:yle|nde|ni)?)(?!\\p{L})(?! değiş)", "maskesi", "maket", "oyunca(?:k(?!ç)|ğ)", "oyunu(?!n)", "heykel(?!t)(?!\\p{L}* (?:\\p{L}+ )?(?:yont|yap|oy|dik|inşa))", "biblo", "figürü", "kukla", "gölge oyun", "çıkartma", "poster", "afiş", "dövme(?:si|li)(?!\\p{L})",
  "satranç (?:taş|takım)", "lego", "puzzle", "yapboz", "film", "sinema", "tiyatro", "dizisi", "çizgi roman", "konser", "festival", "partisi", "cadılar bayram", "lunapark", "(?:adlı|adında|isimli|ismini|lakaplı)(?!\\p{L})", "adını (?:ver|koy)", "makyajı(?!n)", "saç model"].join("|")})`, "u"));
// Çağın kendisini bugüne taşıyan sözler: müzedeki mumya yine mumyadır, müzedeki Truva atı Tunç Çağı değildir.
const BUGUNDEN = tembel(() => new RegExp(`(?<!\\p{L})(?:${["müze", "günümüzde(?!n)", "bugünün(?!\\p{L})", "bugün$", "sergi", "arkeolog", "kazı(?:da|sı|cı|lar)", "turist", "tur rehber", "gezisi", "harabe", "kalıntı", "ören ?yeri", "üniversite", "lisesi", "okul", "öğretmen", "caddesi", "sokağı(?!n)", "mahallesi(?!n)", "bulvarı", "mehmet köprü", "hastane", "metro(?!\\p{L}*pol)", "otobüs", "taksi", "minibüs", "feribot", "belediye", "stadyum", "stadı", "otel", "plaj",
  "(?<!bell(?:'in)? (?:\\p{L}+ ){0,2})telefon", "televizyon", "bilgisayar", "internet", "selfie", "kupası(?!n)", "turnuva", "öğrenci(?!\\p{L})"].join("|")})`, "u"));
// "Wright kardeşler gibi uçak yapan çocuk": ad yalnız benzetmedir, çocuk 1903'te yaşamaz. "Pompei'yi gezen aile" de bugündedir.
const BENZEYEN = K.u`^\p{L}*(?:['’]\p{L}+)?(?:(?:\s+\p{L}+)?\s+(?:gibi|misali|kadar)(?!\p{L})|(?<=[ıiuü])\s+(?:gez|ziyaret)\p{L}*)`;
// "Hitit tabletini bulan çocuk", "Osmanlı ustasının yaptığı köprüyü onaran adam": çağ yalnız eşyanın yaşıdır, kişi bugündedir. "Osmanlı döneminde saat onaran usta" o çağdadır.
// "Köpek Beethoven kayboluyor": ünlü ad hayvana konmuştur. "Köpek Titanik'te kayboluyor" o çağdadır.
const HAYVANIN_ADI = K.u`(?<!\p{L})(?:köpe[kğ]|kedi|papağan|tavşan|kuş|eşe[kğ]|ine[kğ]|hamster|kaplumbağa)\p{L}*\s+$`;
const HAYVANA_KONAN = K.u`^(?:einstein|beethoven|mozart|newton|edison|galile\p{L}*|tesla|darwin|(?:jül )?sezar|kleopatra|napolyon|sokrates|platon|aristo|diyojen|leonardo da vinci|da vinci|midas|titanik|barbaros|robin hood|herkül|houdini|sinbad|hamlet|drakula|ikarus|gandhi|attila|pasteur)(?!['\p{L}])`;
// "Attila amca", "Gagarin sokağında", "Battal Gazi ilkokulunda", "Herkül örümceği" (984 denetimi): ad başka bir kişiye, yere ya da canlıya konmuştur.
const ADI_KONAN = K.u`^\s+(?:(?:amca|dayı|abi|ağabey|usta|bey|hoca|dede|emmi|enişte)(?:m|n|s[ıi])?(?:['’]?(?:y?[ıi]|n[ıi]n|y?[ae]|[dt][ae]n?|yl[ae]|l[ae]r))?(?!\p{L})|(?:soka[kğ]|cadde|bulvar|mahalle|ilkokul|ortaokul|lise|okulu|park(?!ur)|stad|meydan(?! oku)|apartman|dura[kğ]|sitesi|hastane|havaliman|belediye|üniversite|pastane|lokanta|restoran|büfe|dürüm|kebap|kahvehane|kıraathane|eczane|market|örümce|böce|balığı|papatya|lalesi)\p{L}*)`;
const YADIGAR = K.u`^(?:(?![dt][ae]).{2}(?:\s+(?:altın|eski|taş|tunç|kayıp|gizli))?\s+(?:tablet|mezar|hazine|heykel|sikke|çömlek|vazo|yüzü[kğ]|kılı[cç]|sandı[kğ]|kita[bp]|harita|mektu[bp]|köprü|çeşme|han|hamam|konak|konağ|kalkan|para)\p{L}*|.{2}\s+(?:yap|yaz|dik|bırak|göm|sakla|doku|oy)\p{L}*(?:[ıiuü]|an|en)\s+\p{L}+)\s+(?:bul|onar|sat|ara(?!b)|tamir|restore|çal|kazı)\p{L}*`;
const KALMA = K.u`(?<!\p{L})(?:adlı|adında|isimli|lakaplı|kalma|kalan|kalmış|mezunu|bulun(?:an|du|uyor)|tarzı|stili|mutfağı|yemekleri|müzesi|müzede|müzeye|kazı(?:da|sı|cı)|arkeolog|turist|harabe|kalıntı|antika\p{L}*|torunu|hakkında|anlat\p{L}*|dizisi|film(?:inde|inin|i\s+çek)\p{L}*|kostüm\p{L}*|parti(?:si|sinde)|temalı|marşı|motifi|kaset\p{L}*|plak\p{L}*|nostalji\p{L}*|muhtar\p{L}*|müziği|müzikleri|şarkıları|şarkısı)(?!\p{L})`;
// "Diyojen Büyük İskender'e gölge etme diyor" (194. deneme): yalnız ilk bilinen kişinin görünüşü istenmişti, İskender kısa siyah saçlı sıradan bir asker çizildi.
const KISI_TARIFI = K.duz`"(an?\s(?:[^"](?!\bdonkey\b|\bhorse\b))*?\b(?:man|woman|boy|girl)\b[^"]*)"`;
/** Konuda ikinci bir bilinen kişi: { ad, tarif }; yoksa null. ilk: cagi'nin seçtiği satır. */
const oburUnlu = (konu, ilk) => {
  const k = kucuk(konu);
  for (const x of CAGLAR) {
    const m = x !== ilk && k.match(x[0]), t = m && String(x[1]).match(KISI_TARIFI)?.[1];
    if (t && !BENZEYEN.test(k.slice(m.index + m[0].length)) && !YADIGAR.test(k.slice(m.index + m[0].length - 2))) return { ad: m[0], tarif: t };
  }
  return null;
};
/** Konuda adı geçen bilinen kişi, masal ya da çağ: { gorunum, hikaye }; yoksa null. */
export const cagi = (konu) => {
  const k = taninanOlay(konu)?.cag || kucuk(konu), bilinen = Boolean(taninanOlay(konu)), kilik = !bilinen && BUGUNKU.test(k);
  // Yazılan yıl kesindir: "1970'lerde sinema makinisti" kılık ya da gösteri değildir. "1970'lerden kalma radyo" bugündedir.
  const satir = CAGLAR.find(([r, gorunum]) => { const m = k.match(r); return m && (bilinen || !(ADI_KONAN.test(k.slice(m.index + m[0].length)) && KISI_TARIFI.test(gorunum)) && !BENZEYEN.test(k.slice(m.index + m[0].length)) && !YADIGAR.test(k.slice(m.index + m[0].length - 2)) && !(HAYVANIN_ADI.test(k.slice(0, m.index)) && HAYVANA_KONAN.test(k.slice(m.index)))); }), yazili = satir?.[2] === DONEM && !KALMA.test(k), ad = (kilik && !yazili) || (satir?.[2] === DONEM && KALMA.test(k)) ? null : satir, bugun = !bilinen && !yazili && BUGUNDEN.test(k);
  // Bugünün içindeki masal kahramanı ("Nasreddin Hoca otobüse biniyor") görünüşünü korur, köyünü bırakır.
  const x = !ad || !bugun ? ad : [MASAL, HOCA].includes(ad[2]) && ad[1].includes('"') ? [ad[0], ad[1].replace(/[^"]*$/, ""), ""] : null, v = kilik || SANILAN.test(k) ? null : VARLIKLAR.find(([r]) => r.test(k));
  const obur = x && ad === x ? oburUnlu(konu, satir) : null;
  return x || v ? { gorunum: [x?.[1], obur && `Öteki kişi (${obur.ad}) "${obur.tarif}"`, v?.[1]].filter(Boolean).join(". "), hikaye: x?.[2] || "", adli: Boolean(x), ...(obur ? { iki: [String(x[1]).match(KISI_TARIFI)?.[1] || "", obur.tarif] } : {}) } : null;
};
const benzer = (tarif, ornek) => { const s = ornek.toLowerCase().match(/[a-z-]{4,}/g) || [], t = String(tarif || "").toLowerCase(); return s.filter((w) => t.includes(w)).length / Math.max(1, s.length); };
/** İki bilinen kişinin filminde ikinci kişinin tarifi bilinen görünüşüdür: kahraman hangisine benziyorsa ikinci ötekidir. */
export const ikinciUnlu = (p, konu = "") => {
  const iki = p?.ikinci?.tarif ? cagi(konu)?.iki : null;
  if (!iki) return p;
  const [a, b] = iki, o = !a || benzer(p.karakter, a) >= benzer(p.karakter, b) ? b : a, disi = (x) => /\b(?:woman|girl)\b/i.test(x);
  if (!o || benzer(p.karakter, o === b ? a || b : b) < 0.5 && a || !/\b(?:man|woman|boy|girl)\b/i.test(p.ikinci.tarif) || disi(o) !== disi(p.ikinci.tarif) || benzer(p.ikinci.tarif, o) >= 0.6) return p;
  return { ...p, ikinci: { ...p.ikinci, tarif: o } };
};
/** Konunun geçtiği yıl: gerçek olayın dönemi ya da bilinen çağ ("1453 baharı", "16. yüzyıl", "eski Roma"); belli değilse null. */
const ESKI_CAG = [[K.duz`tunç çağı|taş devri|eski (?:mısır|roma)|mö \d|antik`, 0], [K.duz`viking|ortaçağ`, 1000], [K.duz`bozkırı`, 1200], [K.duz`round white turban`, 1300], [K.duz`kaftan|eski japonya|sarıklı`, 1600], [K.duz`eski (?:anadolu|istanbul|bir avrupa)|wicker basket`, 1800], [K.duz`dönemin kalın yün üniforması`, 1940]];
// Çağında henüz olmayan şey, Türkçe metinde: icat edildiği ya da o topraklara geldiği yıl. Domates, patates, mısır Amerika'dan sonra gelir; "Mısır" ülkesi ve "mısır" bitkisi yalnız "mısır tarlası, koçanı" ile ayrılır.
// "Yamalı ceketin altından parlayan altın saat": ortaçağ kralının kolunda saat vardı (294. deneme). "Bir saat sonra", "kum saati", "güneş saati" serbesttir.
const ICATLAR = [
  [1900, "kol\\s+saat\\p{L}*|(?:kol|bile[kğ])\\p{L}*(?:\\s+(?!(?:kum|güneş|bir|yarım|çeyrek|iki|üç|birkaç|her|son|o|bu)(?!\\p{L}))\\p{L}+){0,2}\\s+saat(?:i|e|te|ten|in|ini|ine|inin|inde|indeki)?"], [1510, "(?:cep|köstekli|altın|gümüş|pahalı|parlak)\\s+saat(?:i|e|te|ten|in|ini|ine|inin)?"],
  [2007, "akıllı telefon\\p{L}*|drone\\p{L}*|sosyal medya\\p{L}*"], [1994, "cep telefon\\p{L}*|internet\\p{L}*"], [1950, "bilgisayar\\p{L}*|naylon\\p{L}*"], [1935, "televizyon\\p{L}*"], [1920, "radyo\\p{L}*"], [1903, "uça[kğ](?!urtma)\\p{L}*|helikopter\\p{L}*"], [1900, "otobüs\\p{L}*"],
  [1886, "otomobil\\p{L}*|kamyon\\p{L}*|motosiklet\\p{L}*"], [1879, "ampul\\p{L}*|elektri[kğ]\\p{L}*"], [1876, "telefon\\p{L}*"], [1840, "fotoğraf\\p{L}*|kamera\\p{L}*"], [1827, "kibrit\\p{L}*"], [1817, "bisiklet\\p{L}*"], [1825, "tren(?:in|i|e|de|den|le|ler\\p{L}*)?|lokomotif\\p{L}*"], [1783, "(?:sıcak\\s+hava|uçan)\\s+balon\\p{L}*"],
  [1608, "dürbün\\p{L}*|teleskop\\p{L}*"], [1550, "domates\\p{L}*|patates\\p{L}*|mısır\\s+(?:tarla|koçan|ekme|taneler)\\p{L}*|çikolata\\p{L}*|tütün\\p{L}*"], [1530, "tabanca\\p{L}*|tüfe[kğ]\\p{L}*"], [1290, "gözlü[kğ]\\p{L}*"], [1250, "barut\\p{L}*|top\\s+(?:atış|mermi|gülle)\\p{L}*"],
].map(([y, r]) => [y, tembel(() => new RegExp(`(?<!\\p{L})(?:${r})(?!\\p{L})`, "u"))]);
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
  [2007, K.gi`\b(?:smartphone|(?:cell|mobile)\s?phone)(s?)\b`, "corded telephone$1"], [2000, K.gi`\b(?:flat-?\s?screen\s+(?:tv|television|monitor)|flat-?\s?screen)(s?)\b`, "boxy tube television$1"], [2000, K.g`\bLED\s+(?:light|lamp|strip)(s?)\b`, "light bulb$1"], [1990, K.gi`\blaptop(s?)\b`, "typewriter$1"], [1950, K.gi`\b(?:television|tv)\s+set(s?)\b|\btelevisions?\b`, "wooden radio"],
  [1950, K.gi`\b(?:plastic|nylon|polyester)\s+(?:shopping\s+)?bag(s?)\b`, "woven basket$1"], [1950, K.gi`\b(?:plastic|nylon|polyester|vinyl)\s+(?=bottles?\b)`, "glass "], [1950, K.gi`\b(?:plastic|vinyl)\b`, "wooden"], [1950, K.gi`\b(?:nylon|polyester)\b`, "linen"],
  [1550, K.gi`\btomato(?:es)\b`, "onions"], [1550, K.gi`\btomato\b`, "onion"], [1550, K.gi`\bpotato(?:es)\b`, "turnips"], [1550, K.gi`\bpotato\b`, "turnip"], [1550, K.gi`\bcorn\s?(?=(?:field|stalk)s?\b)`, "wheat "],
  [1950, K.gi`\b(?:jeans|denim\s+(?:trousers|pants))\b`, "wool trousers"], [1950, K.gi`\b(?:t-?shirt|hoodie|sweatshirt)(s?)\b`, "linen shirt$1"], [1950, K.gi`\b(?:sneakers|trainers|running\s+shoes)\b`, "leather shoes"], [1950, K.gi`\bbaseball\s+cap(s?)\b`, "cloth cap$1"], [1950, K.gi`\bbackpack(s?)\b`, "cloth sack$1"],
  [1925, K.gi`\bzippers\b`, "rows of buttons"], [1925, K.gi`\bzipper\b`, "row of buttons"], [1925, K.gi`\bzipped\b`, "buttoned"], [1925, K.gi`\bneon\s+(?:light|sign)(s?)\b`, "oil lamp$1"], [1920, K.gi`\b(?:asphalt|tarmac)(?:ed)?\b`, "packed dirt"], [1510, K.gi`\bwrist\s?watch\b`, "bracelet"], [1915, K.gi`\bwrist\s?watch\b`, "pocket watch"],
  [1910, K.gi`\bflashlight(s?)\b`, "oil lantern$1"], [1905, K.gi`\bheadlight(s?)\b`, "brass lamp$1"], [1885, K.gi`\bstreet\s?(?:light|lamp)(s?)\b`, "oil street lamp$1"], [1879, K.gi`\b(?:light\s*bulb|electric\s+(?:light|lamp|bulb))(s?)\b`, "oil lamp$1"], [1890, K.gi`\bcardboard\b`, "wooden"], [1850, K.gi`\bconcrete\b`, "stone"], [1700, K.gi`\b(?:steering|ship['’]s)\s+wheel(s?)\b`, "wooden tiller$1"], [1510, K.gi`\bpocket\s?watch\b`, "round medallion"], [1510, K.gi`\bgold(?:en)?\s+watch\b`, "gold bracelet"],
];
const MODERN = K.gi`\bmodern\s+(?=[a-z])`, ARABA_KOLU = K.gi`\bsteering\s+wheel\b`;
// Yeni sözün başına im konur: "An asphalt road" "A packed dirt road", "a tomato" "an onion" olur; başka hiçbir "a", "an" değişmez.
const IM = "\u0001", imle = (t, r, z) => t.replace(r, (w, ...n) => { const y = z.replace("$1", typeof n[0] === "string" ? n[0] : ""); return IM + (/^[A-Z][a-z]/.test(w) && y ? y[0].toUpperCase() + y.slice(1) : y); });
const imsiz = (t) => t.replace(new RegExp(`\\b([Aa])n?(\\s+)${IM}+([a-z])`, "g"), (_, a, b, h) => `${a}${/[aeiou]/.test(h) ? "n" : ""}${b}${h}`).replaceAll(IM, "");
const cagaCevir = (x, yil, arabali) => (typeof x !== "string" ? x : imsiz([...(yil < 1950 ? [[0, MODERN, ""]] : []), ...(arabali ? [[0, ARABA_KOLU, "upright steering crank"]] : []), ...CAG_DISI.filter(([y]) => yil < y)].reduce((t, [, r, z]) => imle(t, r, z), x)));
// 1888 filminde otomobil bir sahnede "three-wheeled vehicle", ötekinde "the machine" idi: her sahnede başka araba çizilir, ilk sahnede yalnız kadının yüzü görünürdü.
const ILK_ARABA = K.gi`\b(?:the|her|his|an?)\s+(?:(?:three|four)-wheeled\s+|strange\s+|new\s+|open\s+|heavy\s+|old\s+|metal\s+|noisy\s+)*(?:motor\s?wagen|motor\s?car|automobile|vehicle|machine|car)\b(?!['’]s)`, KOSEDE_TEKER = K.i`\bwheels?\b[^.]*\b(?:corner|edge)\b`, SURER = K.i`\bsteering\b|\b(?:drives|steers|jolts|rolls)\b`, CEKIM = K.i`\b(?:shot|close-?up|push-in|tracking)\b`;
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
// Kutsal kişi hiçbir karede çizilmez; Atatürk en çok bir sahnede, uzakta ve arkadan görünür: model yüzünü tutturamaz, yanlış yüz saygısızlık olur. Adın iyeliği ("Nuh'un gemisi", "Atatürk'ün treni") kişinin kendisi değildir.
const KUTSAL = K.u`(?<!\p{L})(?:hazreti(?!\p{L}| mevlana)|hz(?!\p{L}|\.? ?mevlana)|peygamber(?! ?(?:deve|çiçe))|nuh(?='?un? (?:gemi|tufan)))`, KUTSAL_ADI = K.u`(?:hazreti|hz\.?)\s*(\p{L}{2,})`, ATATURK = K.u`(?<!\p{L})(?:atatürk|mustafa kemal)`;
/** Yüzü çizilmeyecek kişi: { iz: adının kendisi, encok: görünebileceği olay sayısı }; yoksa null. */
export const gizliKisi = (konu) => {
  const k = kucuk(konu), kutsal = KUTSAL.test(k);
  if (!kutsal && !(ATATURK.test(k) && cagi(konu))) return null;
  const adlar = kutsal ? ["hz", "hazreti", "peygamber(?! ?(?:deve|çiçe))", "nuh(?!\\p{L})", k.match(KUTSAL_ADI)?.[1]?.replace(/$/, "(?!\\p{L})")] : ["atatürk", "mustafa kemal", "gazi paşa"];
  return { iz: new RegExp(`(?<!\\p{L})(?:${adlar.filter(Boolean).join("|")})(?!\\p{L}*'?n?[ıiuü]n(?!\\p{L}))(?!\\.? \\p{L}+'n?[ıiuü]n(?!\\p{L}))`, "u"), encok: kutsal ? 0 : 1 };
};
// "Çoban asasını denizin dibine sertçe vurur ve dev su kütleleri iki yana açılır" (191. deneme, "Hz. Musa denizi yarıyor"): adı gizlenen kişinin işini çobana yaptırmak onu çizmektir. "Deniz ikiye ayrılır" yapanı göstermez.
const ONUN_ISI = K.u`(?<!\p{L})(?:asa(?:sı|sını|yı|nı|sıyla)?(?!\p{L})[^.]*(?<!\p{L})(?:vur(?!ul)|kaldır|savur|uzat|dokundur|sapla|indir)|(?:deniz|suy?|sular|nehr|nehir|ay)(?:[ıiuü]|ları|nı|ini)?\s(?:[^.]*\s)?(?:yar(?:ar|ıyor|ıp|dı|arak|an)(?!\p{L})|ikiye\s+(?:ayırır|ayırıyor|böl(?!ün)))|ölü\p{L}*[^.]*dirilt|suyun\s+(?:üstünde|üzerinde)\s+yürü|balığın\s+karnı|kuyuya\s+(?:at|düş)|ateşe\s+at)`;
/** Hikâyede onu göze sokan yer: "kahraman" ya da olay numaraları; yoksa "". */
export const gizliGorunen = (konu, hikaye) => {
  const g = gizliKisi(konu);
  if (!g) return "";
  if (g.iz.test(kucuk(hikaye?.kurgu?.kahraman))) return "kahraman alanında";
  const olay = (hikaye?.sahneler || []).flatMap((x, i) => (g.iz.test(kucuk(x?.olay)) || (!g.encok && ONUN_ISI.test(kucuk(x?.olay))) ? [i + 1] : []));
  return olay.length > g.encok ? `${olay.join(". ve ")}. olayda` : "";
};
// "Çünkü o çiçek, Atatürk'ün çocuklara verdiği sözün simgesiydi" (192. deneme): söylemediği söz yakıştırılmaz. Konuda Mert'in kendi yazdığı söz kalır.
const SOZ_YAKISTIRAN = K.u`(?<!\p{L})(?:atatürk|mustafa\s+kemal|gazi\s+paşa|hz\.?|hazreti|peygamber)[^.!?]{0,60}?(?<!\p{L})(?:söz(?:ü|ün|ünü|üyle)?(?!\p{L})|söz\s+ver|vaat|vaad|vasiyet|emr(?:i|etti|eder)|de(?:di|r|rdi|miş)(?!\p{L})|söyle(?:di|r|miş)|fısılda|mektub?u)`;
/** Ona yakıştırılan söz; yoksa "". */
export const yakistirilanSoz = (konu, metinler) => (gizliKisi(konu) && !SOZ_YAKISTIRAN.test(kucuk(konu)) ? (metinler || []).map((x) => String(x || "")).find((x) => SOZ_YAKISTIRAN.test(kucuk(x))) || "" : "");
/** İş emrinden onun kişi ve olay satırı düşer: "Hz. Musa denizi yarıyor" olayını yazar, ona tanık olan birinin gözünden kurar. */
export const tanikli = (emir, konu) => {
  const g = emir && gizliKisi(konu);
  return g ? { ...emir, kisiler: (emir.kisiler || []).filter((x) => !g.iz.test(kucuk(x.ad))), olaylar: (emir.olaylar || []).filter((x) => !g.iz.test(kucuk(x))) } : emir;
};
// "Örümcek Adam Galata Kulesi'ne tırmanıyor": telifli kahraman ya da yaşayan ünlü çizilirse YouTube videoyu kaldırabilir, kişiye de yapmadığı iş yakıştırılır. Konu, aynı işi yapan özgün biriyle yazılır; işi, yeri ve olayı Mert'in yazdığı gibi kalır.
const OZGUN = [
  ["küçük gezegende yaşayan çocuk", "küçük prens(?!es)"], ["ormanda büyüyen genç adam", "tarzan"], ["hiç büyümeyen uçan çocuk", "peter pan"], ["siyah maskeli süvari", "zorro(?!\\p{L})"], ["maskeli tırmanıcı kahraman", "örümcek[ -]?adam|spider[ -]?man"], ["siyah pelerinli kahraman", "batman(?!\\p{L}*\\s+(?:şehri|ili|merkez|petrol|çay|üniv|valili|beledi|barajı|köprü))(?=.*(?:joker|gotham|robin|maske|pelerin|çatı|süper|kahraman|kurtar|uç|gece|suç|kötü))|yarasa adam"], ["uçan kahraman", "süpermen|superman|supergirl"], ["taş tenli dev adam", "(?:yeşil dev )?hulk(?! hogan)"],
  ["zırhlı kahraman", "iron ?man|demir adam"], ["kalkanlı kahraman", "kaptan amerika|captain america"], ["pençeli kahraman", "wolverine"], ["maskeli savaşçı", "deadpool"], ["zırhlı dev", "thanos"], ["siyah zırhlı savaşçı", "darth vader"], ["ışıklı kılıç taşıyan savaşçı", "luke skywalker|jedi"], ["yaşlı büyücü", "gandalf|dumbledore"],
  ["buzdan yapılar kuran kız", "elsa(?=.*(?:buz|kar(?!deş)|anna|olaf|şato))"], ["genç sihirbaz", "harry potter|hermione"], ["kıvılcım saçan küçük hayvan", "pikachu|pika[çc]u"], ["küçük evcil canavar", "pokemon"], ["minik ormancılar", "^şirinler|şirin baba|şirine"], ["küçük tulumlu yaratıklar", "min[iy]onlar"], ["küçük tulumlu yaratık", "min[iy]on(?!l)"],
  ["bataklıkta yaşayan dev adam", "shrek"], ["denizden çıkan dev canavar", "godzilla"], ["dev goril", "king kong"], ["dönüşen dev robotlar", "transformers?"], ["dev robot", "optimus prime|bumblebee"], ["yüzü boyalı palyaço", "joker(?=.*(?:batman|gotham|gül|dans|metro|makyaj|merdiven))|pennywise"], ["sarı saçlı genç kız", "barbie(?! bebe)"],
  ["küçük fare", "mickey mouse|mi[ck]+ey|miki fare|minnie mouse"], ["denizci ördek", "donald duck|vakvak amca"], ["kedi ile fare", "tom (?:ile|ve|and) jerry"], ["konuşan sarı sünger", "s[üu]nger ?bob"], ["korsan kaptan", "(?:kaptan )?jack sparrow"], ["turuncu giysili genç ninja", "naruto"], ["genç dövüşçü", "(?:son )?goku"], ["zıplayan tamirci", "s[üu]per mario|mario(?=.*(?:mantar|boru|luigi|prenses))"], ["çok hızlı koşan kirpi", "sonic"],
  ["yavru köpek ekibi", "paw patrol"], ["küçük domuz", "peppa(?: pig)?"], ["küçük kız ile koca ayı", "maşa (?:ile|ve) koca ayı"], ["kasketli küçük çocuk", "pepee"], ["küçük köylü kız", "niloya"], ["aslan çocuk", "kral şakir"], ["küçük çocuk", "caillou|kayu(?!\\p{L})"], ["mahalleli çocuklar", "rafadan tayfa"], ["gür sakallı iri adam", "recep ivedik"], ["siyah takım elbiseli adam", "polat alemdar|john wick"], ["smokinli ajan", "james bond"], ["metal iskeletli robot", "terminat[oö]r"], ["siyah örgülü kız", "wednesday addams"],
  // Yaşayan ya da yakınları yaşayan ünlüler: kendisi değil, aynı işi yapan özgün biri.
  ["usta futbolcu", "(?:lionel )?messi|(?:cristiano )?ronaldo|neymar|mbapp?[eé]|haaland|arda güler|icardi|osimhen"], ["zengin mucit", "elon musk"], ["devlet adamı", "(?:recep )?tayyip erdoğan|(?:donald )?trump|(?:vladimir )?putin|joe biden"], ["neşeli genç yayıncı", "mr ?beast"], ["neşeli saf adam", "kemal sunal|inek şaban"], ["uzun saçlı şarkıcı", "barış manço|cem karaca"], ["usta saz ozanı", "neşet ertaş"],
].map(([ad, r]) => [ad, tembel(() => new RegExp(`(?<!\\p{L})(?:${r})(?:['’]?(n?[ıiuü]n|[dt][ae]n|[dt][ae]|y?l[ae]|[yn]?[ae]|[yn]?[ıiuü]))?(?!\\p{L})(?!\\s+(?:adlı|adında|isimli|ismini|lakaplı))`, "u"))]);
/** Türkçe ek, yeni ada göre: "Elsa'nın" "kızın", "Batman'e" "kahramana" olur. */
const ekle = (ad, ek) => {
  if (!ek) return ad;
  const u = ad.match(/[aıoueiöü](?=[^aıoueiöü]*$)/)?.[0] || "a", a = /[aıou]/.test(u) ? "a" : "e", i = { a: "ı", ı: "ı", o: "u", u: "u", e: "i", i: "i", ö: "ü", ü: "ü" }[u], acik = /[aıoueiöü]$/.test(ad), d = /[fstkçşhp]$/.test(ad) ? "t" : "d", iyelik = /(?:adamı|ozanı|ekibi)$/.test(ad);
  const yumusak = /[aıoueiöü].*[aıoueiöü]k$/.test(ad) ? `${ad.slice(0, -1)}ğ` : ad, kay = iyelik ? "n" : acik ? "y" : "";
  if (/^n?[ıiuü]n$/.test(ek)) return `${yumusak}${acik ? "n" : ""}${i}n`;
  if (/^[dt][ae]n$/.test(ek)) return `${ad}${iyelik ? "nd" : d}${a}n`;
  if (/^[dt][ae]$/.test(ek)) return `${ad}${iyelik ? "nd" : d}${a}`;
  if (/^y?l[ae]$/.test(ek)) return `${ad}${acik ? "y" : ""}l${a}`;
  return /[ae]$/.test(ek) ? `${yumusak}${kay}${a}` : `${yumusak}${kay}${i}`;
};
/** Konudaki telifli kahramanın ya da yaşayan ünlünün yerine aynı işi yapan özgün biri. */
export const ozgunAd = (metin) => {
  let x = String(metin ?? "");
  for (const [ad, r] of OZGUN) {
    for (let tur = 0; tur < 4; tur++) {
      const m = x.toLocaleLowerCase("tr").match(r);
      if (!m || HAYVANIN_ADI.test(x.slice(0, m.index).toLocaleLowerCase("tr"))) break;
      const y = ekle(ad, m[1]), bas = !x.slice(0, m.index).trim() || /[.!?]\s*$/.test(x.slice(0, m.index));
      x = x.slice(0, m.index) + (bas ? y.replace(/^\p{L}/u, (h) => h.toLocaleUpperCase("tr")) : y) + x.slice(m.index + m[0].length);
    }
  }
  return metin == null ? metin : x;
};
// Türkiye'nin bilinen yerleri: model "Kapadokya"yı kızıl Amerika kanyonuna, "Pamukkale"yi kara, "Sultanahmet"i dört minareye çevirir.
// "Trabzon hurması soyan kız", "Sibirya kurdu", "İsviçre çakısı": yer adı eşyanın ya da hayvanın adıdır, film o ülkede geçmez. "Rize çayı toplayan kadınlar" o yerdedir.
const YER_URUNU = "hurma|çayı|çayın|ekme[kğ]|elma|portakal|mandalina|karpuz|üzüm|incir|muz|peynir|kaşar|gravyer|somon|çakı|saat|kahve|çikolata|biber|dalga|şapka|maske|ete[kğ]|kurd|kebab|köfte|ciğer|lokum|tatlı|baklava|pizza|viski|parfüm|halı|kilim|keçi|işi(?!\\p{L})|mutfa[kğ]|yeme[kğ]";
const YERLER = [
  ["kapadokya|göreme|ürgüp|peri ?baca", "tall pale beige cone-shaped rock pillars with darker flat cap stones, small cave windows carved into the soft rock, dusty valleys between them"],
  ["pamukkale", "bright white stone terraces on a hillside, each holding a shallow pale turquoise pool; the white is smooth stone, not snow, and people walk on it barefoot"],
  ["nemrut dağ", "huge weathered stone heads, taller than a person, standing on a bare rocky mountain terrace below a cone-shaped hill of small broken stones"],
  ["kapalı ?çarşı", "a long covered bazaar street under painted vaulted ceilings with small arched windows, narrow shops on both sides packed with lamps, carpets and copper"],
  ["galata kulesi", "a tall round stone tower with a ring of arched windows near the top and a conical dark lead roof, rising above narrow streets"],
  ["galata köprüsü", "a low wide road bridge over a busy inlet, a row of people with long fishing rods along its railing, domes and slender minarets on the hill behind"],
  ["istanbul boğazı|boğaziçi(?! üniv)|boğaz köprüsü|boğaz'(?:da|ın|a|dan)|boğazda(?= (?:vapur|yunus|gemi|balık|tekne|sandal))", "a wide deep blue strait between green hills, old wooden waterside mansions, a white ferry and a long gray suspension bridge"],
  ["ayasofya", "a huge old domed building with faded pinkish red walls, heavy stone buttresses and four tall minarets"],
  ["sultanahmet camii?|mavi cami", "a gray stone mosque with a cascade of domes and exactly six slender pointed minarets"],
  ["efes(?!\\p{L}*(?: ?(?:pilsen|spor|basket|bira))|\\p{L})", "the tall two-story marble front of an ancient library with columns and statues, a worn marble street and scattered ruins under a dry hill"],
  ["sümela", "an old stone monastery clinging to a sheer cliff face high above a dense dark green forest, thin fog below it"],
  ["uzungöl", "a long green mountain lake ringed by steep spruce forests, wooden houses with red roofs and a small mosque with two minarets on the shore"],
  ["ağrı dağı", "one huge snow-capped volcanic cone standing alone above a wide dry plain, with a smaller bare cone beside it"],
  ["akdamar", "a small reddish stone church with a cone-shaped dome on a rocky island in a wide deep blue lake"],
  ["van göl", "a vast deep blue lake with bare brown hills and distant snowy mountains on its shore"],
  ["mardin", "a hillside town of honey-colored carved stone houses stacked in terraces above a wide flat plain"],
  ["safranbolu|beypazarı", "white plastered timber houses with rows of tall narrow windows, overhanging upper floors and red tile roofs along a cobbled street"],
  ["harran(?! üniv)", "beehive-shaped mudbrick houses with tall cone domes on a flat dry plain"],
  ["balıklı ?göl", "a long stone-edged pool full of gray carp beside arched stone walls and a domed mosque"],
  ["ölüdeniz", "a calm turquoise lagoon behind a curved pale sandbar, steep pine-covered mountains around it"],
  ["istiklal caddesi|nostaljik tramvay", "a crowded pedestrian street between tall old stone apartment buildings, one small red and cream old tram on rails in the middle"],
  ["rumeli ?hisar", "a medieval stone fortress with three large round towers climbing a green hillside above a blue strait"],
  ["haydarpaşa", "a grand old gray stone railway station with two round corner towers, standing at the edge of the sea"],
  ["dolmabahçe", "a long white carved stone palace at the very edge of the water, with a tall ornate white gate"],
  ["anıtkabir", "a monumental pale stone hall with tall square columns on all sides, a wide stairway, and a long stone-paved avenue lined with stone lions"],
  ["tuz göl", "an endless flat white salt plain covered by a thin mirror-like film of water, pink near the horizon at sunset"],
  ["topkapı(?! ?(?:oto|tramvay))", "low gray-domed palace buildings around tree-shaded courtyards, a gate with two pointed octagonal towers, blue sea beyond the walls"],
  ["yerebatan", "a vast dim underground hall, hundreds of stone columns rising from shallow still water, warm orange lamps at their bases"],
  ["ortaköy", "a small ornate white stone mosque with two thin minarets at the water's edge, a huge suspension bridge right behind it"],
  ["balat(?!a)", "a steep cobbled street of narrow tall old houses painted red, yellow and blue, laundry lines stretched across it"],
  ["izmir(?='| saat| kordon|e(?!\\p{L})|[dt][ae](?:ki|n)?(?!\\p{L}))|izmir saat kulesi", "a wide seafront square with palm trees, one small ornate white stone clock tower in its middle, a calm bay with ferries"],
  ["ankara(?='| kalesi| kedisi sokakta|ya(?!\\p{L})|[dt][ae](?:ki|n)?(?!\\p{L}))", "a dry-hill city of plain apartment blocks and broad avenues, worn reddish castle walls on a steep hill in the distance"],
  ["mevlana (?:müzesi|türbesi)|konya(?='|ya(?!\\p{L})|[dt][ae](?:ki|n)?(?!\\p{L}))", "a ribbed turquoise-tiled tower with a cone roof above low gray domes, a wide flat plain around the city"],
  ["(?:trabzon|rize|artvin)(?!spor)", "steep dark green hills covered with tea bushes and spruce, scattered wooden houses on stone bases, low fog drifting between them"],
  ["diyarbakır(?!spor)", "long black basalt city walls with round towers, narrow streets of black and white stone houses with courtyards"],
  ["hasankeyf", "a sand-colored cliff full of caves above a wide calm river, two broken stone bridge piers standing in the water"],
  ["göbekli ?tepe", "rings of tall T-shaped limestone pillars carved with animals, standing in a dug pit on a bare dry hill"],
  ["selimiye cami|edirne(?='|ye(?!\\p{L})|[dt][ae](?:ki|n)?(?!\\p{L}))", "one great dome on a gray stone mosque with four very tall thin minarets, a low old town around it"],
  ["kars(?='|a(?!\\p{L})|[dt][ae](?:ki|n)?(?!\\p{L}))|ani harabe", "a ruined reddish stone church standing alone on a bare windy grass plateau above a deep gorge"],
  ["erzurum(?!spor)", "a wide snowy high plain ringed by white mountains, an old stone gate with two tall brick minarets"],
  ["amasya", "old white timber houses leaning over a narrow green river, rock tombs cut high in the cliff behind them"],
  ["bodrum(?='| kalesi| sahil)", "a square-towered stone castle on a small headland, white cube houses with pink bougainvillea, moored wooden boats"],
  ["antalya(?!spor)|kaleiçi", "a small old harbor under high tan cliffs, narrow lanes of stone and timber houses, steep blue mountains across the bay"],
  ["eyfel|eiffel", "one very tall brown iron lattice tower with four curved legs narrowing to a single tip, standing over a long lawn"],
  ["paris(?='|e(?!\\p{L})|[dt][ae](?:ki|n)?(?!\\p{L})| sokak)", "cream stone apartment buildings of equal height with gray zinc roofs and thin black iron balconies along a tree-lined avenue"],
  ["venedik", "narrow green canals instead of streets, faded ochre and pink houses rising straight from the water, small arched stone bridges"],
  ["kolezyum|roma'?(?:ya|[dt][ae](?:ki|n)?)(?!\\p{L})", "a huge oval ruin of pale stone arches stacked in four rings, one side broken away, umbrella-shaped pines around it"],
  ["pisa kulesi", "a round white marble bell tower with eight rings of small arches, clearly leaning to one side"],
  ["new york|manhattan", "straight streets between very tall glass and brick towers, yellow taxis, iron fire stairs on the brick fronts"],
  ["özgürlük (?:heykeli|anıtı)", "a huge pale green copper statue of a robed woman raising a torch, on a stone pedestal on a small harbor island"],
  ["londra|big ben", "brown brick terraces on wet gray streets, red double-decker buses, a tall ornate stone clock tower beside a wide gray river"],
  ["tokyo", "a dense clean city, narrow side streets under tangled power lines, tall buildings with plain glowing color panels"],
  ["japonya|kyoto", "low dark wooden houses with gray tiled roofs and paper sliding doors, stone lanterns along a narrow canal"],
  ["fuji dağ", "one perfectly even snow-capped volcanic cone above a calm lake"],
  ["çin seddi", "a wide gray stone wall with square watchtowers running along the ridges of steep green hills to the horizon"],
  ["tac mahal", "a white marble domed tomb with four slender towers, reflected in a long narrow pool"],
  ["mısır'|mısır(?:a|da(?:ki|n)?)(?!\\p{L})(?=.*(?<!\\p{L})(?:piramit|mezar|firavun|mumya|arkeolo|sfenks|deve(?!\\p{L}*[lt])))|(?<=(?<!\\p{L})(?:piramit|mezar|firavun|mumya|arkeolo|sfenks|deve(?!\\p{L}*[lt])).*)mısır(?:a|da(?:ki|n)?)(?!\\p{L})|kahire|mısır piramit|gize piramit", "huge sand-colored stepped stone pyramids at the flat edge of the desert, palm trees beside a wide slow river"],
  ["sahra(?='| çöl|ya(?!\\p{L})|[dt][ae](?:ki|n)?(?!\\p{L}))", "endless smooth orange sand dunes with sharp curved crests, long shadows, pale blue sky"],
  ["petra(?='|ya(?!\\p{L})|[dt][ae](?:ki|n)?(?!\\p{L}))|petra(?!\\p{L})", "a tall temple front carved into a rose-red cliff at the end of a narrow canyon"],
  ["machu picchu|maçu piçu", "terraced gray stone ruins on a narrow green mountain ridge, a steep pointed peak behind them, clouds below"],
  ["büyük kanyon|grand canyon", "layered red and orange rock walls dropping in giant steps to a thin river far below"],
  ["stonehenge", "a ring of huge upright gray stones with flat stones across their tops on an open green plain"],
  ["santorini", "white cube houses with blue domes stacked on a high dark cliff above a deep blue sea"],
  ["hollanda|amsterdam", "narrow brick houses with stepped gables along a still canal, flat green fields with wooden windmills beyond"],
  ["iskoçya", "treeless green and brown hills under low gray cloud, a dark narrow lake with a small ruined stone castle on its shore"],
  ["izlanda", "black sand, moss-covered lava fields, steaming ground and a wide white waterfall under a low gray sky"],
  ["norveç|fiyort", "a deep still fjord between very steep green cliffs, small red wooden houses at the water's edge"],
  ["isviçre|alpler", "steep green meadows with dark wooden chalets below sharp snow-covered peaks"],
  ["sibirya", "a flat white forest of thin birch and larch, a small log house with carved window frames half buried in snow"],
  ["antarktika|güney kutbu", "flat white ice to the horizon, steep blue-white ice cliffs at the sea's edge, one small raised red research hut"],
  ["kuzey kutbu", "broken white sea ice with dark water between the floes under a low pale sun, flat white ice to the horizon"],
  ["amazon(?='| orman| nehri|da(?:ki)?(?!\\p{L})(?!.*(?:kargo|sipariş|alışveriş|satış|satan|satıcı|ürün|indirim)))", "a wide brown river winding through dense wet rainforest, giant trunks with buttress roots, hanging vines, mist"],
  ["meksika", "low plaster houses in bright yellow, pink and blue along a cobbled street, tall cacti on the dry hills behind"],
  ["rio de janeiro|brezilya", "steep green hills above a curved white beach, small brick houses painted in bright colors stacked on the hillside"],
  ["van kedi", "a white long-haired cat with one blue eye and one amber eye"],
].map(([r, g]) => [soz(`(?:${r})(?!l[ıiuü])(?!\\p{L}* (?:maç|takım|milli|üniversite))(?! (?:${YER_URUNU})\\p{L}*(?!\\p{L})(?! (?:topla|bahçe|tarla|hasa[dt]|yetiştir|ağac|tezg[âa]h)))`), g]); // "Rizeli dede", "Japonya maçı" yer değildir
/** Konuda adı geçen gerçek yerin görünüşü, görüntü yazarına. En çok iki yer. */
export const yerGorunumu = (konu) => {
  const k = kucuk(konu), x = YERLER.filter(([r]) => r.test(k)).slice(0, 2).map(([, g]) => `"${g}"`);
  return x.length ? `Konuda adı geçen gerçek yer ya da canlı böyle görünür; dunya, yer ve karakter alanlarında bu tarif geçer: ${x.join("; ")}.\n` : "";
};
const YASANMIS_SOZU = "Bu olay GERÇEKTEN YAŞANDI.";
/** Rivayet, efsane ve fıkra "gerçekten yaşandı" diye anlatılmaz. */
export const rivayetce = (metin, olay) => (olay?.rivayet ? metin.replace(YASANMIS_SOZU, `Bu, ${olay.rivayet}.`).replace("bu olay gerçekten yaşandı", `bu, ${olay.rivayet}`).replace("Bu hikâye gerçek bir olaydan esinlendi, görüntüler", `Kaynak: ${olay.rivayet}. Görüntüler`) : metin);

export const TANINAN_IZI = () => [String(ADI_KONAN), KISI_TARIFI, String(oburUnlu), String(ikinciUnlu), ADIYLA.map((x) => [x[0]?.ad, x[1], x[2]].join()).join(), SORULAN.join(), String(SORAN_SOZ), String(olayKonusu), ICATLAR.join(), String(icatsiz), String(cagDisiSoz), String(hamYil), String(cagYili), ESKI_CAG.join(), CAG_DISI.join(), MODERN, ARABA_KOLU, String(imle), String(imsiz), String(cagaCevir), ILK_ARABA, KOSEDE_TEKER, SURER, CEKIM, String(ilkAraba), String(cagaUygun), JSON.stringify(DIREKSIYON), String(cagaUygunHikaye), JSON.stringify(TANINANLAR.map((x) => [x.ad, x.olgular, String(x.kalip), String(x.serbest)])), CAGLAR.map(String).join(), String(KALMA), VARLIKLAR.map(String).join(), String(taninanOlay), String(SANILAN), String(BUGUNKU), String(BUGUNDEN), String(BENZEYEN), String(YADIGAR), String(HAYVANIN_ADI), String(HAYVANA_KONAN), String(KUTSAL), String(KUTSAL_ADI), String(ATATURK), String(gizliKisi), String(ONUN_ISI), String(SOZ_YAKISTIRAN), String(gizliGorunen), String(tanikli), YERLER.join(), String(yerGorunumu), OZGUN.join(), String(ekle), String(ozgunAd), String(cagSatiri), String(cagGorunumu), String(rivayetce)].join();
/** Yazımı düzelten sözlük için (yazim.js). */
export const OZGUN_ADLAR = () => OZGUN.map(([ad, r]) => `${ad} ${r.source.replace(/\\p\{L\}[*+]?|\\[a-z][*+]?|\(\?[:=!<]+/g, " ").replace(/\[[^\]]*\]\??/g, " ")}`).join(" ");
