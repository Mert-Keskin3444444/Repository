/**
 * Konudaki yöntem gerçekte nasıl yapılır, karede nasıl durur? Konu kısaldıkça ("Adam, ince buzdaki köpeğe merdivenin üstünde sürünerek ulaşır")
 * yazar merdiveni dik sandı: adam "merdivenin tepesindeydi", merdiven "şiddetle sallandı", kahraman "aşağı düşmek üzereydi" (31 Aralık, 94. deneme).
 * Video modeli de metindeki yanlışı aynen çizer. Her satır: konuda hepsi birlikte geçmesi gereken sözler, geçmemesi gereken söz (ya da null), işin doğrusu.
 * Tanınmayan konuda hiçbir şey yazılmaz.
 */
const tamSoz = (x) => new RegExp(`(?<!\\p{L})(?:${x})(?!\\p{L})`, "u");
const YONTEMLER = [
  // buz, kar, soğuk
  [["buz(?!ağ|dol)\\p{L}*", "merdiven\\p{L}*", "sürün(?:ür|erek|üp|en|mek|meye)|yatır\\p{L}*|ser(?:er|ip|diği|erek|en)"], null, "Merdiven dik durmaz: buzun üstüne boylu boyunca yatırılmıştır, kahraman onun üstünde yüzüstü sürünür. Merdiven sallanmaz, kimse ondan düşmez; tehlike alttaki buzun çatlamasıdır."],
  [["buz(?!ağ|dol)\\p{L}*", "sürün(?:ür|erek|üp|en|mek|meye)|yüzüstü"], "ayı(?:sı|lar\\p{L}*|nın)?|merdiven\\p{L}*", "Kahraman buzun üstünde yüzüstü, kolları ve bacakları açık yatar ve öyle ilerler; ayağa kalkmaz. Buz altında çatlar ama kırılmaz."],
  [["buz(?!ağ|dol)\\p{L}*", "testere\\p{L}*"], null, "Tekne donmuş denizde buza sıkışmıştır; kahraman teknenin önünde, buzun üstünde diz çöküp buzu iri testereyle keser, açılan şeritte koyu su görünür, tekne o sudan ilerler."],
  [["çizme\\p{L}*", "çora[pb]\\p{L}*"], null, "Yün çorap çizmenin dışına, tabanını da kaplayacak gibi geçirilir; yün buza tutunur, kahraman artık kaymaz."],
  [["at(?:ı|ın|ının|ını|a|lar\\p{L}*)?|nal(?:lar\\p{L}*|ı\\p{L}*)", "çuval\\p{L}*", "bağla\\p{L}*|sar(?:ar|ıp|arak)"], "dere\\p{L}*|sel(?:i|in|e|de)?|semer\\p{L}*", "Çuval bezi atın ayaklarına çizme gibi sarılıp bilekten iple bağlanır; kahraman çömelir, atın bir ayağını dizine alıp bağlar. At önce kayar, bağlanınca düz yürür."],
  [["kar(?:ın|a|da|ı)?|tipi(?:de|ye)?", "oyu[ğk]\\p{L}*"], null, "Oyuk, kar yığınının yanına elle açılan bir kişilik mağaradır; kahraman içine girip oturur, rüzgâr ve kar dışarıda kalır."],
  [["köz\\p{L}*", "topra[ğk]\\p{L}*|göm\\p{L}*", "uyu\\p{L}*|üstün\\p{L}*"], null, "Közler sığ bir çukura yayılır, üstü bir karış toprakla örtülür ve kahraman o toprağın üstüne uzanır; uyurken köz ve alev görünmez, kahraman yanmaz."],
  [["koyun\\p{L}*", "kar(?:ı|da|ın|a)?", "merdiven\\p{L}*|basama[ğk]\\p{L}*|tekme\\p{L}*"], null, "Kahraman kar duvarının dibini ayağıyla çökerte çökerte basamak açar; koyunlar o kar basamaklarından yürüyüp çıkar."],
  // yangın ve ateş
  [["yangın\\p{L}*", "(?:kendi|karşı)\\s+ateş\\p{L}*"], null, "Karşı ateş: kahraman büyük yangın ile korunacak yerin arasındaki kuru otu ince bir şerit boyunca yakar; iki ateş buluşunca yakacak ot kalmaz, ikisi de söner. Kahraman yanmış siyah yanda durur."],
  [["yangın\\p{L}*|alev\\p{L}*|yan(?:an|mış|ıp)", "(?:siyah|yanmış)\\s+topra[ğk]\\p{L}*|yakıp\\s+geç\\p{L}*"], null, "Yanmış siyah toprakta yakacak ot kalmadığı için alev oraya dönmez; kahraman siyah toprağın ortasında çömelir, alevler çevredeki sarı otta kalır."],
  [["asma(?:lar\\p{L}*|nın)|(?:üzüm\\s+)?bağ(?:ı|ın|ını|da|lık\\p{L}*)", "ateş\\p{L}*", "don\\p{L}*|ayaz\\p{L}*|soğu[ğk]\\p{L}*"], "köprü\\p{L}*|ayakkabı\\p{L}*", "Ateşler küçük ve alçaktır, asma sıralarının arasında dizi dizi yanar; hiçbir asma tutuşmaz, sıcak duman yaprakların üstünde kalır."],
  [["sandal(?:ı|ını|ının)\\s+yak\\p{L}*"], null, "Sandal denizde değil kumsalda, karada yanar; fener kulesi arkada karanlıktır, uzaktaki gemi ateşe bakıp yönünü değiştirir."],
  [["at(?:ı|ın|ının|ını)?", "göz\\p{L}*\\s+(?:\\p{L}+\\s+){0,2}(?:bağla|ört|kapat)\\p{L}*"], null, "Bez atın iki gözünün üstüne örtülüp çenesinin altından bağlanır; kahraman yularından tutup önünde yürür, at arkasından gelir. Dışarı çıkınca bez çözülür."],
  [["fırın\\p{L}*", "sandalye\\p{L}*\\s+(?:\\p{L}+\\s+){0,2}(?:yak|kır|parçala)\\p{L}*"], null, "Sandalye baltayla parçalanır, tahtaları fırının ağzından içeri atılır; ateş yalnız fırının içindedir, büyüdükçe ekmekler kabarır."],
  [["meşale\\p{L}*|sopa\\p{L}*", "meşale\\p{L}*|yanan\\s+(?:bez|çaput)\\p{L}*"], null, "Bez sopanın ucuna sarılıdır, yalnız o uç yanar; ışık kahramanın yüzüne ve yanındaki duvara vurur, geçidin ilerisi karanlıktır."],
  [["oca[ğk]\\p{L}*|köz\\p{L}*|demirci\\p{L}*", "körü[ğk]\\p{L}*"], null, "Körük ocağın yanında duran, iki tahta arasında deri bir torbadır; bastırınca ucundan hava çıkar, közler kızarır, alev ocağın içinde yükselir."],
  [["tandır\\p{L}*", "yapıştır\\p{L}*"], null, "Tandır yere gömülü, ağzı yukarı bakan yuvarlak toprak fırındır; kahraman eğilip yassı hamuru iç duvara yapıştırır, hamur orada kabarır."],
  // deniz, kayık, su
  [["kayı[ğk]\\p{L}*|sandal(?!ye)\\p{L}*|tekne\\p{L}*", "balı[ğk]\\p{L}*\\s+(?:\\p{L}+\\s+){0,2}(?:dök|at(?!eş)|boşalt)\\p{L}*"], null, "Kayık ağırlıktan suya gömülmüştür, kenarı su hizasındadır; balıklar döküldükçe kayık yükselir."],
  [["sandal(?!ye)\\p{L}*|kayı[ğk]\\p{L}*|tekne\\p{L}*", "çizme\\p{L}*", "boşalt\\p{L}*"], null, "Kahraman çizmesini ayağından çıkarır, kova gibi içerideki suya daldırıp kenardan denize boşaltır; o ayağı çoraplı kalır."],
  [["tekne\\p{L}*|kayı[ğk]\\p{L}*|gemi\\p{L}*", "deli(?:ğ|k(?!an))\\p{L}*", "yelken\\s+bez\\p{L}*|bez(?:i|ini|le|iyle)|kumaş\\p{L}*|battaniye\\p{L}*"], null, "Bez teknenin dışından deliğin üstüne gerilir; suyun kendisi bezi deliğe bastırır, içeri giren su kesilir."],
  [["dümen(?:in|inin)\\s+yerin\\p{L}*", "kapı\\p{L}*"], null, "Kapı teknenin arkasında suya dik durur, halatla kıça bağlıdır; kahraman üst kenarından tutup sağa sola çevirir, tekne döner."],
  [["yelken\\p{L}*", "battaniye\\p{L}*"], "deli(?:ğ|k)\\p{L}*", "Battaniye direğe üst köşelerinden, küpeşteye alt köşelerinden bağlanır; rüzgâr onu şişirir, tekne yürür. Yırtık yelken güvertede yatar."],
  [["demir(?:i|ini)", "rüzgârsız\\p{L}*|ileri(?:ye)?\\s+(?:at|fırlat)\\p{L}*"], null, "Demir teknenin önüne, ileriye atılıp dibe tutunur; kahraman ıslak halatı iki eliyle kendine çeker, tekne demire doğru ilerler. Deniz dümdüzdür, yelken sarkar."],
  [["açık\\s+denize\\s+(?:sür|çevir|yönel|kaç)\\p{L}*", "fırtına\\p{L}*"], null, "Dalgaların kırıldığı kayalar kıyıdadır; tekne kıyıdan uzaklaşır, burnu hep gelen dalgaya dönüktür."],
  [["fıçı\\p{L}*", "kıyı\\p{L}*", "ip(?:i|in|ini)?|halat\\p{L}*"], null, "İpin bir ucu boş fıçıya, öteki ucu gemiye bağlıdır; fıçı yüzer, dalgalar onu kıyıya götürür, kıyıdakiler ipi tutar."],
  [["at(?:ı|ın|ının)?", "kuyru[ğk]\\p{L}*\\s+(?:\\p{L}+\\s+)?tut\\p{L}*", "nehir\\p{L}*|nehr\\p{L}*|ırma[ğk]\\p{L}*|dere\\p{L}*|su(?:ya|dan|da|yu)?"], null, "At yüzerek önden gider; kahraman suyun içinde iki eliyle atın kuyruğunu tutar ve arkasından çekilir. Atın sırtı boştur."],
  [["kapı\\p{L}*", "sal(?:ı|a|ın)?(?:\\s+(?:yap|kur)\\p{L}*)"], null, "Kapı menteşesinden sökülmüştür, suyun üstünde yatay yüzer; kahraman onun üstünde yüzüstü uzanır ya da oturur. Evde kapının yeri boş kalır."],
  [["çatı\\p{L}*|tavan\\p{L}*", "balta\\p{L}*", "sel(?:de|in|i|den)?|su\\s+bas\\p{L}*|içeriden"], null, "Kahraman su basmış odanın içinde, tavanın altındadır; baltayı yukarı, tavana vurur, delikten gün ışığı girer. Herkes o delikten yukarı, çatının üstüne çıkar; kimse suya geri inmez."],
  [["çuval\\p{L}*", "dere\\p{L}*|sel(?:i|in|e)?|taşan\\s+su\\p{L}*|taşkın\\p{L}*", "(?:yığ|diz|dur|set)\\p{L}*"], null, "Dolu çuvallar suyun önüne tuğla gibi üst üste dizilip alçak bir duvar olur; su duvarın öbür yanında kalır, evin yanı kurudur."],
  [["kanal\\p{L}*|patla\\p{L}*", "hende[ğk]\\p{L}*\\s+(?:\\p{L}+\\s+)?(?:kaz|aç)\\p{L}*", "su(?:yu|yun)?|tarla\\p{L}*"], "balina\\p{L}*", "Su patlayan yerden fışkırır; kahraman kürekle toprağa uzun bir oluk açar, su o oluktan kuru, çatlak tarlaya akar."],
  [["fidan\\p{L}*|ağa[cç]\\p{L}*", "testi(?:si|yi|sini|nin|ler\\p{L}*)?", "göm\\p{L}*"], null, "Testi boğazına kadar toprağa gömülüdür, yalnız ağzı görünür; su testinin duvarından yavaşça sızar, fidanın dibindeki toprak koyulaşır."],
  [["çiçe[ğk]\\p{L}*", "su(?:yu|yla)?\\s+püskürt\\p{L}*", "don\\p{L}*|ayaz\\p{L}*|buz\\p{L}*"], null, "Çiçekler dalında, ince saydam bir buzun içinde kalır; buz çiçeği kırmaz, güneş çıkınca erir ve çiçek sağlam görünür."],
  [["kuyu\\p{L}*", "sarı[ğk]\\p{L}*", "suyuna|suya|yetiş\\p{L}*|kova\\p{L}*"], "kuyudaki", "Kuyunun ipi kısa kalmıştır: kahraman kuyunun başında sarığını çözer, uzun kumaşı ipin üst ucuna düğümler, kova suya yetişir."],
  [["kuyudaki|kuyuya\\s+düş\\p{L}*|kuyunun\\s+(?:dibinde|içinde)ki", "sarı[ğk]\\p{L}*|ip(?:i|le|ini)?|halat\\p{L}*|kemer\\p{L}*"], null, "Kahraman kuyunun başında, gün ışığında durur ve bir ucu elinde tutar, öteki ucu aşağı iner; kuyudaki o ucu tutar ve yukarı, kuyunun dışına çekilir."],
  [["balina\\p{L}*", "hende[ğk]\\p{L}*"], null, "Balina kumda yatar; hendek çevresini sarar ve denize açılır, yükselen su hendeği doldurunca balina yüzmeye başlar. Kimse balinayı itmez."],
  [["yunus\\p{L}*", "çarşaf\\p{L}*|bez\\p{L}*|battaniye\\p{L}*"], null, "Islak çarşaf yunusun sırtını örter, başının üstündeki nefes deliği açık kalır; kahraman güneşle yunusun arasında durur, gölgesi onun üstüne düşer."],
  // ağırlık, tekerlek
  [["vagon\\p{L}*", "kum(?:u|la)?", "durdur\\p{L}*|ray\\p{L}*|fren\\p{L}*"], null, "Vagon rayın üstünde yokuş aşağı kayar; kahraman vagonun önünde değil yanında koşar ve kumu rayın üstüne döker, tekerlek kuma girdikçe vagon yavaşlar."],
  [["araba\\p{L}*|kamyon\\p{L}*|tekerle[ğk]\\p{L}*", "kilim\\p{L}*|halı(?!m)\\p{L}*", "çamur\\p{L}*|saplan\\p{L}*|batan"], null, "Kilim çamurdaki tekerleğin önüne, arabanın gideceği yöne uzun serilir; tekerlek kilimin üstüne çıkınca araba çamurdan kurtulur."],
  [["araba\\p{L}*", "tekerle[ğk]\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}taş(?:ı|lar\\p{L}*)?", "durdur\\p{L}*|kayan"], null, "Araba boştur ve yokuş aşağı kendi kayar; kahraman yandan yetişip taşı tekerleğin aşağı bakan yanına koyar, tekerlek taşa dayanır ve durur."],
  [["taş(?:ı|ın|lar\\p{L}*)?|blo[ğk]\\p{L}*|araba\\p{L}*|kaya(?:yı|nın|lar\\p{L}*)?", "altına\\s+(?:\\p{L}+\\s+){0,3}kütü[ğk]\\p{L}*|kütü[ğk]\\p{L}*\\s+üstünde"], null, "Kütükler yükün altında enine, yan yana yatar; yük itildikçe üstlerinde yuvarlanır, arkada kalan kütük öne taşınır. Yük havaya kalkmaz."],
  [["kayı[ğk]\\p{L}*|tekne\\p{L}*", "yağl\\p{L}*\\s+kalas\\p{L}*|kalas\\p{L}*\\s+(?:üstünde|döşe\\p{L}*|diz\\p{L}*)"], null, "Yağlı kalaslar kayığın önüne merdiven basamağı gibi enine dizilir; kayık onların üstünde kayar."],
  [["çan(?:ı|ın|a)?", "kum(?:u|la)?", "yığ\\p{L}*|yüksel\\p{L}*"], null, "Çan kum yığınının tepesinde durur; yığın yükseldikçe çan da yükselir ve en sonunda kulenin hizasına gelir."],
  [["çark(?:ın|ının)?\\s+iç\\p{L}*", "yürü\\p{L}*|dön\\p{L}*"], null, "Çark adamdan birkaç kat büyük, tahta bir tekerlektir; kahraman onun içinde, altta yürür, çark döner, kendisi aynı yerde kalır."],
  [["kaya(?:yı|nın|ya)?", "tahta\\p{L}*|takoz\\p{L}*", "çatla\\p{L}*|çak\\p{L}*"], null, "Tahta takozlar kayanın çatlağına çakılır, üstlerine su dökülür; çatlak boydan boya açılır, kaya iki parça olur. Kaya patlamaz."],
  [["küp(?:ü|ünü|ün)?", "kenar\\p{L}*", "dön\\p{L}*|çevir\\p{L}*|yuvarla\\p{L}*"], null, "Küp göğüs boyundadır; kahraman onu biraz yana eğip alt kenarının üstünde döndüre döndüre ilerletir, küp yere yatmaz."],
  [["ağa[cç]\\p{L}*", "eşe[ğk]\\p{L}*", "halat\\p{L}*|ip(?:le|i)?", "çek\\p{L}*|kaldır\\p{L}*|sürükle\\p{L}*"], null, "Halatın bir ucu devrilmiş ağaca, öteki ucu eşeğin göğüs kayışına bağlıdır; eşek yürüdükçe ağaç yolun kenarına sürüklenir."],
  [["araba\\p{L}*", "uçurum\\p{L}*", "taş\\p{L}*\\s+(?:yığ|koy|doldur)\\p{L}*"], null, "Arabanın önü boşlukta, arka tekerlekleri yerdedir; kahraman dışarıda, arabanın arkasındadır, taşları arka koltuğa koydukça araba geriye yaslanır, içerideki ondan sonra iner."],
  // yükseklik, uçurum
  [["uçurtma\\p{L}*", "ip(?:i|in|ini)?|halat\\p{L}*", "uçurum\\p{L}*|yakas\\p{L}*|yakaya|karşıya"], null, "İnce ip uçurtmaya bağlıdır; uçurtma boşluğun üstünden öbür yakaya uçup iner, ip iki yaka arasında gerili kalır."],
  [["köprü\\p{L}*", "ağa[cç]\\p{L}*\\s+devir\\p{L}*"], null, "Devrilen ağaç bir kıyıdan öbürüne yatay uzanır, iki ucu da toprağa oturur; kahraman gövdenin üstünden yürüyüp geçer."],
  [["ip(?:i|in|ini)?|halat\\p{L}*", "ağaca\\s+(?:dola|sar|bağla)\\p{L}*", "uçurum\\p{L}*|asılı"], "salınca[ğk]\\p{L}*", "İp uçurumun başındaki kalın ağacın gövdesine iki kez dolanır; arkadaşı aşağıda ipin ucunda asılıdır, kahraman yukarıda, ağacın yanında ipin öteki ucunu tutar."],
  [["dire[ğk]\\p{L}*", "kemer(?!li)\\p{L}*", "tırman\\p{L}*|çık(?:ar|ıp|mak)\\p{L}*"], null, "Kemer direği ve kahramanın belini birlikte saran tek halkadır; kahraman arkasına yaslanır, kemeri yukarı kaydırır, sonra ayaklarını çıkarır."],
  [["yarı[ğk](?!ış)\\p{L}*|baca(?:da|dan)", "sırtını"], null, "Yarık birbirine yakın iki kaya duvardır; kahramanın sırtı bir duvara, iki ayağı karşı duvara basar, bacaklarıyla iterek santim santim yükselir. İp yoktur."],
  [["bataklı[ğk]\\p{L}*", "sırtüstü|uzan\\p{L}*", "baston\\p{L}*|sopa\\p{L}*|değne[ğk]\\p{L}*"], null, "Kahraman çamura sırtüstü uzanır, baston sırtının altında enine durur; ayakları yavaşça çamurdan çıkar. Ayakta durmaz, kimse onu çekmez."],
  [["çukur\\p{L}*", "kalas\\p{L}*", "geçir\\p{L}*|yürüt\\p{L}*|köprü\\p{L}*|uzat\\p{L}*"], null, "Kalas çukurun iki kenarına oturur ve üstünde köprü gibi durur; hayvan kalasın üstünden yürür, kahraman karşı kenarda onu bekler."],
  [["çukur\\p{L}*", "toprak\\s+(?:dök|at)\\p{L}*", "yavru\\p{L}*|düşen|basa\\s+basa"], null, "Toprak yavrunun üstüne değil yanına dökülür; yavru her seferinde yeni toprağa basıp biraz daha yükselir. Kahraman çukurun başında, yukarıdadır."],
  [["ağa[cç]\\p{L}*", "altında\\s+(?:sıkış|kal)\\p{L}*", "kaz(?:ar|ıp|arak|ıyor)"], null, "Devrilmiş ağaç yerde yatar ve hiç kıpırdamaz; kahraman sıkışanın yanındaki toprağı elleriyle kazar, sıkışan açılan çukurdan yana çekilir."],
  [["mum(?!ya)\\p{L}*", "alev\\p{L}*", "eğil\\p{L}*|yön\\p{L}*|çıkış\\p{L}*"], null, "Mumun alevi dik durmaz, hep aynı yana yatar; kahraman o yana yürür, en sonda tünelin ucunda gün ışığı görünür."],
  // hayvan
  [["deve(?!d)\\p{L}*", "fırtına\\p{L}*", "yat\\p{L}*|sığın\\p{L}*|çök\\p{L}*"], null, "Deve dizlerinin üstüne çöküp yatar; kahraman devenin rüzgâr almayan yanına sırtını dayayıp oturur, kum üstlerinden savrulur."],
  [["deve(?!d)\\p{L}*", "peş\\p{L}*|ardı\\p{L}*|arkası\\p{L}*", "su(?:yu|ya|yun)?"], null, "Develer yüksüz ve ipsizdir, suyun kokusunu alıp önden yürür; kahraman arkalarından gelir, en sonda develer sudan içer."],
  [["tuz(?!a[ğk]|la)\\p{L}*", "sürü(?:sü|yü|nün|sünü|süne|ler\\p{L}*|sünün)?|koyun\\p{L}*"], null, "Kahraman koşmaz, durur ve açık tuz torbasını yere koyar; uzaklaşan sürü döner ve ona doğru yürür."],
  [["arı(?:lar\\p{L}*|yı|cı\\p{L}*)?|kovan\\p{L}*", "tüten|duman\\p{L}*"], null, "Bezden ince duman çıkar, alev çıkmaz; arılar kovanın üstünde sakin durur, kovan kucaktayken çevresinde birkaç arı uçar."],
  [["tilki\\p{L}*", "ceket\\p{L}*", "ört\\p{L}*|tel(?:e|i|den)|tuza[ğk]\\p{L}*"], null, "Ceket tilkinin başını ve gözlerini örter; tilki hareketsiz yatar, kahraman iki eliyle teli ayağından açar, ceket kalkınca tilki koşup gider."],
  [["baykuş\\p{L}*", "sepet\\p{L}*", "as(?:ar|ıp|arak)|yuva\\p{L}*"], null, "Sepet dalın altında asılı durur, yavrunun başı kenarından görünür; kahraman uzaklaşır, anne baykuş dala konar."],
  [["kedi\\p{L}*", "halı(?!m)\\p{L}*", "ağa[cç]\\p{L}*|dal(?:a|dan|ın)"], null, "Halı daldan yere kadar sarkar; kedi tırnaklarıyla halıya tutunup aşağı iner, kahraman yerde bekler."],
  [["eşe[ğk]\\p{L}*", "saman\\p{L}*", "merdiven\\p{L}*|basama[ğk]\\p{L}*"], null, "Merdiven sokaktaki taş basamaklardır; kahraman eşeğin önünde, bir üst basamakta durur, samanı burnunun önünde tutar, eşek samana doğru basamak basamak çıkar."],
  [["(?:köpeğ|kuzuy|keçiy|yavruy|buzağıy|oğla[ğk])\\p{L}*\\s+(?:\\p{L}+\\s+)?sırtın(?:da|a)\\s+(?:taşı|al)\\p{L}*"], null, "Hayvan kahramanın iki omzunun üstünde, ensesinde yatar; kahraman bacaklarını göğsünün önünde iki eliyle tutar ve öne eğilerek yürür."],
  // sokak, kıyı
  [["eşe[ğk]\\p{L}*", "kilim\\p{L}*", "basama[ğk]\\p{L}*|merdiven\\p{L}*"], null, "Kilim ıslak taş basamakların üstüne yukarıdan aşağı boydan boya serilir; eşek kilime basa basa iner, ayağı kaymaz."],
  [["tente\\p{L}*", "sütun\\p{L}*|dire[ğk]\\p{L}*", "bağla\\p{L}*"], null, "Tente rüzgârda çırpınan iri bir bezdir; kahraman köşesindeki halatı yakalar, geriye yaslanıp çeker ve taş sütunun çevresine dolar, bez gerilip durur."],
  [["çeşme\\p{L}*", "taş(?:ı|ın|lar\\p{L}*)?", "tıka\\p{L}*|sök\\p{L}*"], null, "Taş çeşmenin su akan ağzına sıkışmıştır ve oradan su gelmez; kahraman iki eliyle taşı çekip çıkarır, su o ağızdan yeniden akar."],
  [["kayı[ğk]\\p{L}*", "çatla\\p{L}*", "ip(?:i|le)?|halat\\p{L}*"], null, "Kayık karada, kumda ters çevrilmiş yatar; kahraman kalın ipi tahtaların arasındaki çatlağa tokmakla sıkıştırır. Sonra kayık suda kuru yüzer."],
  [["dere(?:ye|nin|yi)?", "taş(?:ı|lar\\p{L}*)", "diz\\p{L}*"], "çuval\\p{L}*", "Yassı taşlar birer adım arayla suyun içine dizilir, üstleri suyun üstünde kuru kalır; geçenler taştan taşa basar."],
  // kapı
  [["kapı(?:yı|sını)", "omu?z\\p{L}*"], "kapalı\\s+tut\\p{L}*|kapat\\p{L}*|kapıyı\\s+tut\\p{L}*", "Kapı kapalıdır ve önce hiç kıpırdamaz; kahraman dışarıda, kapının önündedir. Kapı karış karış açılır; açılana kadar içerisi ve içerideki görünmez, kimse içeride durmaz."],
].map(([sozler, yok, soz]) => [sozler.map(tamSoz), yok && tamSoz(yok), soz]);
/** Konudaki yöntemin gerçekte nasıl durduğu (Türkçe, tek satır); tanınmıyorsa "". */
export const yontemBilgisi = (konu) => {
  const x = String(konu || "").slice(0, 400).toLocaleLowerCase("tr");
  return YONTEMLER.find(([sozler, yok]) => sozler.every((r) => r.test(x)) && !yok?.test(x))?.[2] || "";
};
/** Kod izi için: kural değişince ön hazırlanmış paket yeniden yazılır. */
export const YONTEM_IZI = YONTEMLER.map(([a, b, c]) => `${a.join()}${b || ""}${c}`).join();
