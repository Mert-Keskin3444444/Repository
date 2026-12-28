// Anlatıcı tonuna göre baştan sona çözülmüş örnek hikâyeler. Kural listesinden çok daha iyi anlaşılıyor: olay ile söz ayrı şey söyler,
// son söz ipucunu açıklar, her basamak yeni bir şey öğretir. İstekte yalnız biri gider. Dönüşü hep kahraman getirir: örneklerin altısında kapı
// kendiliğinden aralanıyor, ışık kendiliğinden duruyordu; canlıda dört hikâyenin dördü "şans" kusuru aldı (28 Ara).
const ORNEKLER = {
  sinematik: {
    konu: "Yaşlı postacı selde çöken köprüden geri döner",
    kurgu: {
      kahraman: "yaşlı postacı", amac: "Köprü çökmeden karşı kıyıdaki eve ulaşmak", engel: "Köprünün tahtaları birer birer suya düşüyor",
      final_adaylari: ["Aslında boş evde üç yavru kedi onu bekliyordu", "Aslında çantasını üç yavru kediye yer açmak için boşaltmıştı", "Aslında köprüyü çökerten, sırtındaki mektup yüküydü"],
      final: "Aslında çantasını üç yavru kediye yer açmak için boşaltmıştı", ipucu: "Omzundaki bomboş posta çantası", yanilgi: "İzleyici onun aklını yitirdiğini, boş bir eve boşuna döndüğünü sanır",
      soru: "Çantasını neden boşalttı?", bedel: "Geç kalırsa su evdeki canlıları alacak", donus: "Su basan evin kapısını omuzlayıp girer, boş çantasını açar",
    },
    basamaklar: ["Postacı herkes kaçarken çöken köprüye geri koşuyor", "Gittiği ev boş, üstelik bütün mektupları suya atmış", "Kurtardığı, çantasına sığdırdığı üç yavru kedi"],
    sahneler: [
      { olay: "Yaşlı postacı, tahtaları suya düşen köprüde bomboş çantasını göğsüne bastırıp karşı kıyıya doğru koşar.", seslendirme: "Köprü çökerken herkes kaçıyordu, yalnız yaşlı postacı geri koştu!" },
      { olay: "Köprü arkasında çökerken postacı beline kadar yükselen suyu yara yara karanlık evin kapısına ulaşır.", seslendirme: "O evde yıllardır kimse yaşamıyordu, peki çantasındaki mektupları neden suya atmıştı?" },
      { olay: "Postacı su basan evden çıkıp yamaca tırmanır, kıpırdayan çantasından üç yavru kedi başını uzatır.", seslendirme: "Mektupları, orada unutulan üç yavru kediye yer açmak için atmıştı." },
    ],
    acilis: ["Postacı bütün mektupları suya attı, boş çantasıyla köprüye daldı!", "Köprünün son tahtaları kopuyordu, postacı hâlâ ters yöne koşuyordu!"],
    baslik: "Postacı çöken köprüde neden geri döndü?",
  },
  korku: {
    konu: "Genç temizlikçi, kışın kapalı otelde her gece ıslak ayak izleri bulur",
    kurgu: {
      kahraman: "otelin genç temizlikçisi", amac: "Kapalı otelde geceleri gezeni yakalamak", engel: "Koridorun lambaları arkasından birer birer sönüyor",
      final_adaylari: ["Aslında izleri bırakan, yavrusuna balık taşıyan bir su samuruydu", "Aslında izler, temizlikçinin kendi ıslak çizmelerinden kalıyordu", "Aslında heykelin kaidesinden sızan su, iz gibi yayılıyordu"],
      final: "Aslında izleri bırakan, yavrusuna balık taşıyan bir su samuruydu", ipucu: "Islak izlerin yanında parlayan küçük pullar", yanilgi: "İzleyici otelde bir hayaletin gezdiğini sanır",
      soru: "İzler neden hep aynı kapıda bitiyor?", bedel: "Yakalayamazsa sabah işinden kovulacak", donus: "Sönen lambalara aldırmaz, yıllardır kapalı kapıyı omzuyla zorlayıp açar",
    },
    basamaklar: ["Kilitli otelde geceleri biri geziyor", "İzler hep aynı kapalı kapıda bitiyor, temizlikçi o kapıyı zorluyor", "Gezen, yavrusuna balık taşıyan bir su samuru"],
    sahneler: [
      { olay: "Genç temizlikçi, karanlık mermer koridorda önünde uzayan ıslak izlerin peşinden el feneriyle koşar, izlerin yanında pullar parlar.", seslendirme: "Kapıların hepsi kilitliydi, ama içeride biri geziyordu!" },
      { olay: "Temizlikçi, arkasında sönen lambalardan kaçarak merdiveni iner ve izlerin bittiği ağır kapıyı omzuyla iter.", seslendirme: "İzler neden her gece bu kapının önünde birden bitiyordu?" },
      { olay: "Temizlikçi açılan kapıdan süs havuzuna doğru emekler, su samuru ağzındaki balığı küçük yavrusunun önüne bırakır.", seslendirme: "Gezen bir hayalet değil, yavrusunu doyuran bir su samuruydu." },
    ],
    acilis: ["İzler her gece aynı kapıda bitiyor, kapı yıllardır açılmıyordu!", "Yerleri yeni silmişti, ıslak izler onun arkasından geliyordu!"],
    baslik: "Kapalı otelde her gece beliren ıslak ayak izleri",
  },
  masal: {
    konu: "Küçük ayı, ormana düşen yıldızı yakalamak için karlı tepeye tırmanır",
    kurgu: {
      kahraman: "küçük ayı yavrusu", amac: "Ormana düşen yıldızı yakalamak", engel: "Kar her adımda daha derin, orman daha karanlık",
      final_adaylari: ["Aslında yıldız sandığı ışık, onu arayan annesinin feneriydi", "Aslında ışık, donmuş göle düşen ayın yansımasıydı", "Aslında yıldız, karda üşüyen bir ateş böceğiydi"],
      final: "Aslında yıldız sandığı ışık, onu arayan annesinin feneriydi", ipucu: "Işığın bir sağa bir sola sallanması", yanilgi: "İzleyici yıldızın ondan kaçtığını sanır",
      soru: "Yıldız neden hep kıpırdıyor?", bedel: "Işığı kaybederse karanlık ormanda tek başına kalacak", donus: "Tepeye tırmanıp ışığa bağırır, ışık durup ona döner",
    },
    basamaklar: ["Küçük ayı gökten düşen yıldızı yakalamak istiyor", "Yıldız kaçar gibi kıpırdıyor, o yine de tepeye tırmanıyor", "Yıldız sandığı, onu arayan annesinin feneri"],
    sahneler: [
      { olay: "Küçük ayı yavrusu, ağaçların arasında sallanan altın ışığa doğru karları savurarak dört ayak üstünde koşar.", seslendirme: "Küçük ayı, gökten düşen yıldızı yakalamaya yemin etti!" },
      { olay: "Karnına kadar kara gömülen yavru, pençeleriyle tırmandığı tepeden ışığa doğru bağırır, altın ışık durup ona döner.", seslendirme: "Ama yıldız durmadan kıpırdıyordu, yoksa ondan mı kaçıyordu?" },
      { olay: "Yavru tepeden aşağı yuvarlanıp ağzında fener taşıyan annesinin boynuna atılır, altın ışık ikisini aydınlatır.", seslendirme: "Yıldız sandığı ışık, onu arayan annesinin feneriydi." },
    ],
    acilis: ["Gökten yıldız düştü, küçük ayı peşinden karanlığa daldı!", "Herkes yıldızdan kaçtı, küçük ayı ona doğru koştu!"],
    baslik: "Küçük ayı ormana düşen yıldızın peşinde",
  },
  belgesel: {
    konu: "Dişi imparator penguen, fırtınada binlerce penguenin arasında eşini arar",
    kurgu: {
      kahraman: "dişi imparator penguen", amac: "Kalabalığın içinde kendi eşini bulmak", engel: "Kar fırtınası önündeki sürüyü adım adım yutuyor",
      final_adaylari: ["Aslında eşi, ayaklarının üstünde hiç görmediği yavrusunu ısıtıyordu", "Aslında eşi onu sürünün en dışında, rüzgâra karşı bekliyordu", "Aslında onu çağıran, eşinin binlerce ses arasındaki sesiydi"],
      final: "Aslında eşi, ayaklarının üstünde hiç görmediği yavrusunu ısıtıyordu", ipucu: "Denizden balıkla dolu, şişkin karnıyla dönmesi", yanilgi: "İzleyici yalnız eşini doyurmaya döndüğünü sanır",
      soru: "Karnındaki balığı kimin için saklıyor?", bedel: "Geç kalırsa bekleyenler açlığa dayanamayacak", donus: "Kalabalığa dalıp öter ve eşinin cevap verdiği yere yol açar",
    },
    basamaklar: ["Dişi penguen karnındaki balığı yemeden saklıyor", "Binlerce penguenin arasında tek bir sesi arıyor", "Eşi, hiç görmediği yavrusunu ayaklarında ısıtıyor"],
    sahneler: [
      { olay: "Şişkin karnıyla dişi penguen, yüzüne çarpan kar fırtınasında buzun üstünde iki yana sallanarak hızla yürür.", seslendirme: "Denizden dönüyor, karnındaki balığı kimin için saklıyor?" },
      { olay: "Dişi penguen, sırt sırta vermiş binlerce penguenin arasına dalar ve omuzlarıyla kendine yol açar.", seslendirme: "Binlerce penguen birbirine benziyor, ama o tek bir sesi arıyor!" },
      { olay: "Dişi penguen eşine doğru eğilir, eşinin karnındaki kıvrım kalkar ve ayaklarının üstündeki gri yavru başını uzatır.", seslendirme: "Eşi, onun hiç görmediği yavrusunu ayaklarında ısıtıyor." },
    ],
    acilis: ["Günlerdir yürüyor, karnındaki balığa hiç dokunmuyor!", "Binlerce penguen aynı görünüyor, o yalnız birini arıyor!"],
    baslik: "Binlerce penguen arasında eşini nasıl buluyor?",
  },
  huzun: {
    konu: "Yaşlı kunduracı, yıkılacak dükkânında son bir çift ayakkabıyı bitirmeye çalışır",
    kurgu: {
      kahraman: "yaşlı kunduracı", amac: "Dükkân yıkılmadan son çifti bitirip yerine ulaştırmak", engel: "İş makinesi dar sokakta kapıya doğru yaklaşıyor",
      final_adaylari: ["Aslında kalın taban, bir bacağı kısa doğan küçük kız içindi", "Aslında ayakkabı, onun çocukken giyemediği ayakkabıydı", "Aslında çifti, makineyi süren adamın oğluna dikmişti"],
      final: "Aslında kalın taban, bir bacağı kısa doğan küçük kız içindi", ipucu: "Tabanı eşinden çok daha kalın tek ayakkabı", yanilgi: "İzleyici ustanın gözlerinin artık görmediğini sanır",
      soru: "Bir tabanı neden kalın yaptı?", bedel: "Yetişemezse bütün emeği molozun altında kalacak", donus: "Duvar yıkılırken ayakkabıları kapıp yağmura fırlar",
    },
    basamaklar: ["Kunduracı yıkılacak dükkânında hâlâ dikiş dikiyor", "Bir tabanı kalın yapmış, onu kurtarmak için yağmura fırlıyor", "Kalın taban, bir bacağı kısa doğan küçük kız için"],
    sahneler: [
      { olay: "Yaşlı kunduracı, sarsılan boş dükkânında tabanı eşinden kalın küçük bir ayakkabıya var gücüyle çekiç vurur.", seslendirme: "Dükkânı birazdan yıkılacaktı, o hâlâ son çifti dikiyordu!" },
      { olay: "Arkasında duvar yıkılırken kunduracı ayakkabıları göğsüne bastırıp yağmurlu dar sokaktan yukarı koşar.", seslendirme: "Bir tabanı kalın yapmıştı, yoksa gözleri artık görmüyor muydu?" },
      { olay: "Kunduracı ıslak kaldırımda diz çöker, yeni ayakkabılarını giyen küçük kız değneğini bırakıp ona doğru yürür.", seslendirme: "Kalın taban, bir bacağı kısa doğan o küçük kız içindi." },
    ],
    acilis: ["İş makinesi kapıdaydı, kunduracı yeni bir taban kesiyordu!", "Usta ömründe ilk kez iki tabanı birbirinden farklı kesti!"],
    baslik: "Yıkılan dükkândan kurtarılan son çift ayakkabı",
  },
  eglence: {
    konu: "Damat, düğün sabahı yüzüğünü kapıp kaçan kazı pazarda kovalar",
    kurgu: {
      kahraman: "pijamalı damat", amac: "Kazın kaptığı yüzüğü geri almak", engel: "Kaz her tezgâhın altından geçip yolu dağıtıyor",
      final_adaylari: ["Aslında kaz gelinindi, uyuyakalan damadı düğüne getiriyordu", "Aslında yüzük sahteydi, gerçeği kazın boynundaydı", "Aslında kaz, yüzüğü bekleyen nikâh memurunun evcil hayvanıydı"],
      final: "Aslında kaz gelinindi, uyuyakalan damadı düğüne getiriyordu", ipucu: "Kazın boynuna bağlı beyaz tül kurdele", yanilgi: "İzleyici kazı arsız bir hırsız sanır",
      soru: "Kaz bu kadar aceleyle nereye gidiyor?", bedel: "Yüzük giderse tören yapılamayacak", donus: "Damat vazgeçmez, kazın peşinden çiçekli kapıdan içeri dalar",
    },
    basamaklar: ["Damadın yüzüğünü bir kaz çalmış", "Damat hızlandıkça kaz da hızlanıyor, bir acelesi var", "Kaz gelininmiş, damadı düğüne getirmiş"],
    sahneler: [
      { olay: "Pijamalı damat, gagasında altın yüzükle kaçan beyaz kurdeleli kazın peşinden pazar tezgâhlarının arasında koşar.", seslendirme: "Yüzüğü bir kaz çaldı, üstelik dönüp özür bile dilemedi!" },
      { olay: "Damat yuvarlanan karpuzların üstünden atlar, çamura kapaklanır ve kayarak kazın kuyruğuna uzanır.", seslendirme: "O hızlandıkça kaz da hızlandı, yoksa bir yere mi geç kalmıştı?" },
      { olay: "Kaz yüzüğü çiçekli kapıda bekleyen gelinin avucuna bırakır, çamurlu damat gelinin önünde dizüstü kayarak durur.", seslendirme: "Kaz gelininmiş, uyuyakalan damadı düğüne getirmiş." },
    ],
    acilis: ["Damat düğüne pijamayla koştu, çünkü önünde bir kaz vardı!", "Düğüne on dakika vardı, yüzük bir kazın gagasındaydı!"],
    baslik: "Düğün sabahı yüzüğü kapıp kaçan kaz",
  },
  huzur: {
    konu: "Çömlek ustası, yere düşüp parçalanan kâseyi altın rengi reçineyle birleştirir",
    kurgu: {
      kahraman: "çömlek ustası kadın", amac: "Kırık kâseyi yeniden bütün yapmak", engel: "Parçalar birbirine tam oturmuyor, arada boşluklar kalıyor",
      final_adaylari: ["Aslında altın çizgiler, kâsenin içinde bir ağaç resmi oluşturuyordu", "Aslında kâseyi, içindeki çatlağı görmek için kendisi bırakmıştı", "Aslında kırılan kâse, ustanın yaptığı ilk kâseydi"],
      final: "Aslında altın çizgiler, kâsenin içinde bir ağaç resmi oluşturuyordu", ipucu: "Parçaların dibindeki kök gibi ince çatlaklar", yanilgi: "İzleyici ustanın kırığı saklayamadığını sanır",
      soru: "Çatlakları neden gizlemiyor?", bedel: "Bir parça kayarsa kâse bir daha tutmayacak", donus: "Usta kâseyi pencereye doğru çevirir, ışık çizgilere vurur",
    },
    basamaklar: ["Usta paramparça kâsenin tek parçasını bile atmıyor", "Çatlakları gizlemek yerine altınla dolduruyor", "Altın çatlaklar kâsede bir ağaç oluyor"],
    sahneler: [
      { olay: "Çömlek ustası dizlerinin üstünde, taş zemine saçılmış mavi kâse parçalarını iki eliyle avucuna toplar.", seslendirme: "Kâse paramparça olmuştu, ama usta tek bir parçayı bile atmadı." },
      { olay: "Usta öne eğilip parçaları birbirine bastırır, aralarından taşan altın rengi reçine ince çizgiler hâlinde akar.", seslendirme: "Her çatlağı parlak altınla doldurdu, kırıkları neden saklamıyordu?" },
      { olay: "Usta ayağa kalkıp kâseyi pencerenin ışığına çevirir, içindeki altın çizgiler dalları açılmış bir ağaç olur.", seslendirme: "Işık vurunca altın çatlaklar dalları açılmış bir ağaç oldu!" },
    ],
    acilis: ["Usta kırık kâsenin çatlaklarını saklamak yerine parlattı!", "En sevdiği kâse yere düştü, usta altın rengi reçineyi çıkardı!"],
    baslik: "Kırılan kâsenin çatlaklarına altın döktü",
  },
  macera: {
    konu: "Balon pilotu, kayalıklara sürüklenen balonunun sepetini kendi elleriyle keser",
    kurgu: {
      kahraman: "kadın balon pilotu", amac: "Balonu kayalıklara çarpmadan dağın üstünden aşırmak", engel: "Rüzgâr balonu her saniye kayalara yaklaştırıyor",
      final_adaylari: ["Aslında balonu aşağı çeken, içinde durduğu ağır sepetti", "Aslında sepetin altına kopan bir ağaç takılmıştı", "Aslında rüzgâr onu kayalara değil, düzlüğe taşıyordu"],
      final: "Aslında balonu aşağı çeken, içinde durduğu ağır sepetti", ipucu: "Kayalara sürtünen ağır demir sepet", yanilgi: "İzleyici pilotun korkudan aklını yitirdiğini sanır",
      soru: "Ayağının altını neden kesiyor?", bedel: "Yükselemezse balon kayalarda parçalanacak", donus: "Son halatı da kesip tek ipe asılır, sepeti düşürür",
    },
    basamaklar: ["Pilot kendi balonunun halatlarını kesiyor", "Bastığı sepeti yok edip boşlukta tek ipe asılıyor", "Balonu aşağı çeken o sepetmiş, pilot dağı aşıyor"],
    sahneler: [
      { olay: "Kadın pilot, kayalara sürtünen demir sepetin kenarına çıkıp sepeti balona bağlayan kalın halata baltayla vurur.", seslendirme: "Balon kayalara sürükleniyordu, pilot ise kendi halatlarını kesiyordu!" },
      { olay: "Son halat kopar, pilot baltayı bırakıp iki eliyle balondan sarkan ipe asılır ve boşlukta savrulur.", seslendirme: "Altında yüzlerce metre boşluk vardı, peki basacak yerini neden yok etmişti?" },
      { olay: "Pilot ipe tırmanırken hafifleyen balon hızla yükselir, demir sepet aşağıda kayalara çarpıp parçalanır.", seslendirme: "Balonu aşağı çeken o ağır sepetti, kesince dağı aştı." },
    ],
    acilis: ["Pilot, ayağının altındaki sepeti kendi baltasıyla kesti!", "Balon alçalıyordu, pilot onu taşıyan halatı kopardı!"],
    baslik: "Balon pilotu bastığı sepeti neden kesti?",
  },
};
// Ton belli değilse örneği tarz seçer; emin olunmayan tarz (viral, anime) bilerek yok: postacıya düşer.
const TARZ_ORNEGI = { korku: "korku", pixar: "masal", mini: "masal", fener: "masal", doga: "belgesel", tarih: "belgesel", duygu: "huzun", asmr: "huzur", bilimkurgu: "macera", fantastik: "macera", mitoloji: "macera" };
// Doğa belgeselinde final bilgiden doğar (cloudflare_worker.js DOGA_BILGISI): örnekte de aday yerine bilgi durur.
const DOGA_KURGUSU = ({ final_adaylari, final, kahraman, amac, engel, ...son }) => ({
  kahraman, amac, engel,
  bilgi: ["Erkek penguen yavruyu ayaklarının üstünde ısıtır", "Dişi denizden midesinde balıkla döner", "Eşler birbirini kalabalıkta sesinden tanır"],
  final, ...son,
});
export function ornekHikaye(ton, tarz) {
  const doga = tarz === "doga";
  const ad = doga ? "belgesel" : [ton, TARZ_ORNEGI[tarz], "sinematik"].find((x) => x && Object.hasOwn(ORNEKLER, x));
  const { konu, kurgu, basamaklar, sahneler, acilis, baslik } = ORNEKLER[ad];
  const acilis_adaylari = [sahneler[0].seslendirme, ...acilis];
  return `ÖRNEK (yalnız düzenini ve ritmini al; konusunu, kişilerini, cümlelerini kopyalama). Konu: "${konu}"\n${JSON.stringify({ kurgu: doga ? DOGA_KURGUSU(kurgu) : kurgu, basamaklar, acilis_adaylari, anlatici: (doga && ton) || ad, sahneler, baslik })}\n\n`;
}
