/**
 * Elle yazılmış hazır sahneler. Serbest bırakılan küçük model "kedi topu çakmakla kar topu yapıyor", "denizde geçen bir deniz yıldızı şarkı söyler" yazıyordu;
 * sahneyi izleten iş ve sonucu buradan gelir, yapay zekâ onu yalnız giydirir, susarsa sahne olduğu gibi önerilir (konu_oner.js).
 * Yeni sahne = satır eklemek. Ölçüsü: en çok 16 sözcük, sesi kapalı izleyen de anlar, gerçek kamerayla çekilir, sonunda küçük bir şaşırtma vardır.
 */
export const TUR_SAHNE = {
  komik: [
    "çırak yeni boyadığı banka oturur, kalkınca pantolonu banka yapışık kalır", "aşçı hamuru havaya fırlatır, hamur lambaya takılıp ağır ağır başına iner",
    "keçi, müşteriyle konuşan pazarcının hasır şapkasını arkadan yiyip bitirir", "dede torununa göstermek için salıncağa biner, bir daha da sırasını vermez",
    "horoz, parlak tencerede gördüğü kendi yansımasına kabararak meydan okur", "bahçıvan akmayan hortumun ucuna bakar, su tam o anda yüzüne fışkırır",
    "müze bekçisi heykelin tozunu alır, heykel sandığı adam hapşırır", "penguenler sırayla suya atlar, sonuncusu ayağını değdirip geri döner",
    "martı, düğün pastasının en üst katını gelinle damadın önünden kapıp kaçar", "hamal kutulardan bir kuleyi dengede taşır, tepesine konan serçe hepsini devirir",
    "zürafa safari arabasının camından başını uzatıp yolcunun sandviçini yer", "itfaiyeci ağaçtaki kediyi indirir, bu kez kendisi ağaçta mahsur kalır",
    "rakun pamuk şekerini derede yıkar, şeker eriyince boş ellerine bakakalır", "at, kendisini tarayan seyisin elinden fırçayı alıp onun saçını tarar",
  ],
  gerilim: [
    "gece bekçisi boş depoda, kendi fenerinden başka bir ışığın yürüdüğünü görür", "deniz feneri bekçisi, içeriden kilitlediği kapının önünde ıslak ayak izleri bulur",
    "dağcı, çadırının üstüne düşen dev gölgeyi görür, dışarıda küçücük bir tilki vardır", "kayıkçı sisli gölde, peşinden gelen boş bir kayık görür",
    "balıkçının teknesini alttan dev bir şey kaldırır, sisin içinden balinanın sırtı çıkar", "ormancı karda, kendi ayak izlerinin yanında yeni başlayan kurt izlerini görür",
    "değirmenci, rüzgârsız gecede kendiliğinden dönen değirmeni ipine asılıp durdurur", "hizmetçi kız, her sabah yer değiştiren eski sandalyeyi iple duvara bağlar",
    "makinist, yıllardır kapalı istasyonda yanan fenerler görür ve treni durdurur", "arkeolog, bin yıllık mezar odasının kapısını iter, içeride hâlâ yanan bir kandil bulur",
    "dalgıç batık geminin kapısını açar, içeriden ona doğru bir fener ışığı yaklaşır", "bekçi köpeği her gece boş salıncağa havlar, bu gece salıncak durur",
  ],
  duygu: [
    "yaşlı ayakkabıcı, vitrine bakan yalınayak çocuğa kendi diktiği botları giydirir", "köpek her akşam istasyonda sahibini bekler, bu akşam trenden sahibi iner",
    "dede, torununun kırılan uçurtmasını kendi bastonundan kestiği çıtayla onarır", "çoban, tipide doğan kuzuyu paltosunun içine koyup köye kadar yürür",
    "küçük kız, yağmurda kalan sokak köpeğinin üstüne kendi şemsiyesini bırakır", "yaşlı çift, elektrik kesilince mutfakta mum ışığında dans eder",
    "balıkçı, ağına dolanan yunusu kurtarmak için tek ağını bıçakla keser", "fırıncı, sabaha karşı kapısının önünde uyuyan adamın yanına sıcak ekmek bırakır",
    "askerden dönen baba kapıyı çalar, kapıyı onu ilk kez gören küçük kızı açar", "saatçi, komşusunun yıllardır duran düğün saatini onarıp duvarına asar",
    "postacı, karda titreyen yavru kediyi çantasına koyup mektupları elinde taşır", "küçük çocuk, tekerlekli sandalyedeki arkadaşını iterek yarışı birlikte bitirir",
  ],
};
/** [istekte aranan söz, o konudaki sahneler] */
export const TEMA_SAHNE = [
  ["kedi", ["kedi, sahibinin saatlerce kurduğu karton kaleyi tek patiyle yıkıp içine yerleşir", "kedi akvaryumdaki balığa uzanır, suya düşünce balık camın arkasından ona bakar", "kedi, sahibinin ördüğü atkının ipini çekip bütün evi yün ağına çevirir",
    "balıkçı tuttuğu her balığı kovaya atar, arkasındaki kedi kovayı sessizce boşaltır", "kedi sıcak arabanın kaputunda uyur, sürücü onu uyandırmamak için işe yürür", "kedi, balıkçının terazisine oturup tartılan balığın yerini alır"]],
  ["k[oö]pe[kğ]", ["köpek, sahibinin attığı küçük çubuk yerine koca bir kütüğü sürükleyip getirir", "köpek, karda kaybolan çocuğun kırmızı eldivenini bulup annesine götürür", "çoban köpeği bütün koyunları ağıla sokar, kapı kapanınca kendisi de içeride kalır",
    "yavru köpek aynadaki kendine havlar, aynanın arkasına geçip rakibini arar", "köpek tasmasını ağzına alır, koltuktan kalkmayan sahibini parka kendisi çeker", "kurtarma köpeği karın altındaki dağcıyı kazıp çıkarır, üstüne uzanıp onu ısıtır"]],
  ["deniz|okyanus|gemi|sahil|plaj|bal[ıi]k[cç][ıi]|korsan|dalg[ıi][cç]|ada(?:da|l[ıi])(?![a-zA-ZÀ-ɏ])", ["balıkçı bütün gün beklediği oltayı çeker, ucundan kendi düşürdüğü çizmesi çıkar", "dalgıç denizin dibinde bulduğu sandığı açar, içinden bir ahtapot fırlar", "martı, güvertede uyuyan denizcinin şapkasını kapıp direğin tepesine bırakır",
    "yunus, akıntıya kapılan yüzücünün altına girip onu kıyıya iter", "korsan haritadaki adaya varır, gömülü sandığın içinden yalnız küçük bir kürek çıkar", "fırtınada yelkeni yırtılan denizci, yorganını direğe asıp limana girer"]],
  ["yaz tatil|yaz[ıi]n(?![a-zA-ZÀ-ɏ])|tatil|plaj|g[uü]ne[sş]len", ["adam plajda şezlonga uzanır, şezlong kapanınca içinde kalır", "baba tatile çıkarken bütün bavulları arabaya sığdırır, ailenin oturacağı yer kalmaz", "çocuk kumdan kalesini bitirir, ilk dalga onu alıp götürür, çocuk gülerek yeniden başlar",
    "küçük kız eriyen dondurmasıyla gölgeye koşar, vardığında elinde yalnız külah kalır", "tatilci güneşlenirken uyur, uyanınca karnında unuttuğu kitabın beyaz izi kalır"]],
  ["uzay|astronot|mars|gezegen|galaksi|ayda", ["uzay istasyonundaki astronot çorbasını içmek ister, çorba top olup etrafında döner", "astronot Mars'ta gördüğü ayak izlerini izler, izler kendi aracının kapısında biter", "Ay aracı çukura saplanır, astronot onu tek eliyle kaldırıp çıkarır",
    "astronot elinden kaçan vidayı kovalar, vida bütün uzay istasyonunu önünden geçer", "küçük robot, terk edilmiş uzay gemisindeki solmuş çiçeğe son suyunu verir", "uzaylı gemisinden bahçeye iner, onu ilk karşılayan meraklı bir tavuk olur"]],
  ["orman|kamp(?:[cç][ıi]|ta)?(?![a-zA-ZÀ-ɏ])|a[gğ]a[cç]l", ["oduncu üstüne oturduğu dalı keser, kendini yerde bulur", "kampçı çadırına girmek ister, içinden uyuyan bir ayı çıkar", "sincap kış için ceviz gömer, gömdüğü her cevizi arkasındaki karga çıkarır",
    "ormancı, çukura düşen yavru geyiği ceketini ip yapıp yukarı çeker", "gezgin ormanda hep aynı ağaca çıkar, sonunda ağaca ip bağlayıp yolu bulur", "baykuş korucunun şapkasına konar, korucu onu ürkütmemek için bütün gece kıpırdamaz"]],
  ["k[ıi][sş](?:l[ıi]k|[ıi]n|ta)?(?![a-zA-ZÀ-ɏ])|kar(?:l[ıi]|da|dan)?(?![a-zA-ZÀ-ɏ])|buz(?:lu|da|un|ul|dan)?(?![a-zA-ZÀ-ɏ])|y[ıi]lba[sş]", ["çocuk kardan adama burun takmak ister, elindeki havucu arkasındaki eşek yer", "adam evinin yolundaki karı küreyip bitirir, çatıdan kayan kar yolu yeniden kapatır", "buz pateni yapan çift el ele döner, durunca ikisi birden yere oturur",
    "yaşlı kadın sobanın yanındaki son odunu, kapısına gelen üşümüş yolcu için yakar", "dağcı karda kazdığı oyuğa sığınır, sabah yanında uyuyan bir tilki bulur", "çocuklar dev bir kar topu yuvarlar, top yokuştan kaçıp kendi kardan adamlarını yıkar"]],
  ["araba|(?<!\\bat |\\batlar[ıi]n |\\bdeve |\\btekne )yar[ıi][sş]|kamyon|otomobil|trafik|motosiklet|taksi", ["yarış pilotu önde giderken durur, piste çıkan kaplumbağayı kucağında karşıya geçirir", "tamirci bozuk arabanın kaputunu açar, motorun üstünde uyuyan bir kedi bulur", "köylüler yokuşta kalan kamyoneti iter, kamyonet çalışınca onları geride bırakır",
    "taksici arabasını pırıl pırıl yıkar, ilk çukurda sıçrayan çamur arabayı baştan boyar", "sürücü karın altındaki arabasını saatlerce temizler, altından komşunun arabası çıkar", "tahta araba yarışında çocuğun freni tutmaz, onu dizilmiş saman balyaları durdurur"]],
  ["futbol|ma[cç](?![a-zA-ZÀ-ɏ])|kaleci|gol(?:l[uü])?(?![a-zA-ZÀ-ɏ])|spor", ["kaleci penaltıyı kurtarır, sevinçle havaya attığı top kendi kalesine girer", "mahalle maçına alınmayan kız, kaçan topu tek vuruşta kaleye gönderir", "hakem maçı başlatmak ister, sahaya giren köpek düdüğünü kapıp kaçar",
    "golcü topa öyle sert vurur ki top kaleyi aşıp simitçinin tezgâhına düşer", "takım attığı golü kutlarken üst üste yığılır, rakip takım boş kaleye koşup gol atar"]],
  ["spor|basket|boks|ko[sş]u|halter|maraton", ["halterci ağırlığı yerinden oynatamaz, temizlikçi kadın yeri silmek için onu kenara çeker", "boksör kum torbasına son yumruğu atar, sallanan torba dönüp onu yere serer",
    "maratonun son koşucusu bitişe gece varır, görevli onun için ipi yeniden gerer", "koşucu yarışı en önde götürür, yol kenarındaki dondurmacıyı görünce pistten çıkar"]],
  ["robot", ["temizlik robotu yere düşen atkıyı yutar, peşinde uzun bir iple bütün evi dolaşır", "paslı robot, yağmurda ıslanan yavru kuşun üstüne metal elini tutar", "garson robot çorbayı dökmeden masaya getirir, selam verirken hepsini döker",
    "bahçıvan robot çalıları budar, hepsini kendi biçiminde keser", "çocuk hurdalıkta bulduğu robotun kolunu takar, robot ilk iş onun ayakkabısını bağlar", "robot satrançta yenileceğini görür, tahtayı ters çevirip karşı tarafa geçer"]],
  // "Osmanlıda geçen" isteğine şövalye ve Viking gelmesin diye iki ayrı konudur; "tarihi" ikisini de tutar.
  ["osmanl[ıi]|padi[sş]ah|sultan|saray|[sş]ehzade|yeni[cç]eri|tarih|eski zaman", ["sarayın aşçısı yemeği tadar, öyle beğenir ki tepsi sofraya boş gider", "mimar kendi yaptığı taş köprünün altında durur, üstünden yüklü arabaları geçirtir", "saray bahçıvanı en güzel laleyi diker, sabah onu bir kaplumbağanın ağzında bulur",
    "küçük şehzade ağır kılıcı kaldıramaz, tahta kılıcını kapıp öğretmenini kovalar", "saray hizmetçisi dolu tepsiyi padişahın önüne kadar taşır, son adımda kendi cübbesine basar", "sırtına kanat takan adam kuleden atlar, Boğaz'ı süzülerek geçip karşı kıyıya iner"]],
  ["tarih|sava[sş]|[sş][oö]valye|viking|orta ?[cç]a[gğ]|eski zaman", ["nöbetçi kalenin kapısını içeriden kilitler, anahtarı surlardan aşağı düşürür", "Viking denizciler yön bulmak için bir kuzgun salar, kuzgun onları karaya götürür",
    "şövalye ağır zırhıyla atına binmek ister, atın öbür yanından yere düşer", "okçu hedefi tam ortasından vurur, ikinci oku birincisini ikiye yarar"]],
  ["yemek|yeme[gğ]|a[sş][cç][ıi]|mutfak|pasta|lokanta|tatl[ıi](?:c[ıi]|lar)|dondurma", ["dondurmacı külahı uzatır, çocuk her tuttuğunda külah havada kalır", "pastacı üç katlı pastayı taşır, alçak kapıdan geçince elinde tek kat kalır", "acı biber yarışında herkes ağlar, en yaşlı nine sakince ikinci tabağı ister",
    "çaycı on bardaklık tepsiyi kalabalık çarşıda tek damla dökmeden götürür", "simitçi tepsisini başında taşır, arkasından gelen martılar simitleri tek tek alır", "aşçı çorbaya son tuzu atar, tuzluğun kapağı açılıp hepsi tencereye dökülür"]],
  ["[cç]ocuk|okul|bebek|[oö][gğ]renci|karde[sş](?!im)", ["çocuk uçurtmasını bırakmaz, rüzgâr onu uçurtmasıyla birlikte kumsal boyunca sürükler", "küçük kız saklambaçta öyle iyi saklanır ki herkes eve gider, onu köpeği bulur", "çocuk sallanan dişini kapıya bağlar, kapı açılınca diş yerine ip kopar",
    "öğretmen sınıfa girer, sıralarda öğrencilerin yerine oturtulmuş korkuluklar bulur", "çocuk babasının ayakkabılarıyla yürür, her adımda ayakkabının biri geride kalır", "iki kardeş battaniyeyi iki ucundan çeker, battaniye yırtılınca ikisi de yere düşer"]],
  ["k[oö]y(?:de|deki|[uü]n|l[uü]|l[uü]ler)?(?![a-zA-ZÀ-ɏ])|[cç]iftlik|[cç]ift[cç]i|tarla|[cç]oban|tavuk", ["tavuk çiftçinin şapkasına yumurtlar, çiftçi bütün gün başı açık gezer", "çiftçi tarlaya korkuluk diker, kargalar korkuluğun koluna dizilip dinlenir", "inek, kapısı açık duran çitin üstünden atlamaya çalışır",
    "köylü eşeğe ağır yükü yükler, eşek yere oturunca yükü kendisi sırtlanır", "kaz sürüsü yolu keser, köye gelen otobüs hepsinin geçmesini bekler", "çoban kavalını çalar, koyunlar yerine köyün bütün köpekleri etrafına toplanır"]],
  ["[cç][oö]l(?:de|l)?(?![a-zA-ZÀ-ɏ])|kervan|deve", ["deve, yorulan sahibini sırtına almak yerine yanına oturup yerinden kalkmaz", "susuz gezgin gördüğü göle koşar, göl kaybolur, devesi onu gerçek kuyuya götürür", "gezgin kumdan çıkan bir el görür, çekince altından gömülü bir heykel çıkar",
    "çöl tilkisi uyuyan kampçının matarasını çalar, suyu yavrularının önüne döker", "kervancı kum fırtınasında devesini yere yatırıp arkasına sığınır"]],
  ["[sş]ehir|sokak|istanbul|metro|otob[uü]s", ["cam silici gökdelenin camını siler, içerideki bebek onun her hareketini taklit eder", "adam kalkan otobüse son anda yetişir, biner binmez otobüs bozulur", "sokak çalgıcısı çalmaya başlar, önünden geçen yorgun kalabalık birer birer dansa katılır",
    "güvercinler bankta uyuyan adamın simidini paylaşır, adam kırıntıların içinde uyanır", "satıcı yağmurda şemsiye satar, sonuncusunu ıslanan çocuğa verip kendisi ıslanır"]],
];
