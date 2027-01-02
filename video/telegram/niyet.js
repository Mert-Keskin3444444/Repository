/**
 * Niyet: Mert'in sözünde ne istediğini yapay zekâ olmadan bulur. Cümledeki her söz bir kavrama çevrilir ("sn vido nldu" → son, video, ne oldu),
 * kavramlar bir niyete uyuyorsa o niyetin botun zaten anladığı düz sözü ("son video ne durumda") Mert'in sözünün yerine okunur.
 * Açıkta tek söz kalırsa kesin sayılmaz: o zaman yapay zekâ okur, o da anlamazsa ya da hakkı dolduysa en yakın üç niyet düğmeyle sorulur
 * (asistan.js). Mert'in bastığı düğme saklanır, aynı söz bir daha sorulmaz (ogren.js esYaz).
 * Burada iş yapılmaz. Silme, yayın, para ve pod işi düz sözle de düğmesini bekler.
 * Yeni söz öğretmek: bilinmeyen sözü ISIM ya da FIIL satırına, yeni isteği NIYET'e yaz; NIYET'in düz sözünü botun tek başına anladığını test denetler.
 */
import { sade } from "./soru_kalibi.js";
import { BILGI } from "./bilgi_defteri.js";
import { DEFTER, sadele, yaziyiAc } from "./soz_defteri.js";
import { birKez } from "./tembel.js";

// Birlikte tek anlam taşıyan sözler önce birleştirilir.
const CANLI = "(?:adam|kadin|cocu[kg]|kiz|oglan|bebe[kg]|dede|nine|kedi|kope[kg]|at|kus|aslan|kaplan|kurt|ayi|tavsan|tilki|maymun|ese[kg]|ine[kg]|koyun|kuzu|keci|bali[kg]|fil|deve|horoz|tavu[kg]|orde[kg]|ejderha|robot|canavar)";
const BIRLIK = birKez(() => [
  [new RegExp(`(^| )${CANLI}[a-z]* (?:bir |bi |baska |bir anda |aniden |sonra )*${CANLI}(?:y?[ae]) don(?:us)?(?:mus|uyo|du|tu)[a-z]*`, "g"), "$1donusum"], [new RegExp(`(^| )${CANLI}(?:[iu]n|n[iu]n) (?=(?:on |arka )?(?:baca|aya|kafa|bas|kuyru|agz|yuz|goz|kula|kana|pati|pence))`, "g"), "$1kisi "],
  [/(^| )((?:alt ?)?yazi[a-z]*) (?:biraz |daha |hep |ekranin )*(?:orta|yukari|asagi|alt|ust|kenar|sag|sol)(?:s?[iu]n)?(?:d?[ae]|t[ae]|y[ae]) (?:dur|ol|al|koy|cik|in|gel|kal)[a-z]*/g, "$1$2 font"], [/(^| )beceremi/g, "$1yapami"], [/(^| )(para[a-z]*|bakiye[a-z]*) (?:bu )?(?:ay|hafta)[a-z]* (?=yet)/g, "$1$2 "], [/(^| )(yet[a-z]*(?: m[iu])?) bu (?:ay|hafta)$/, "$1$2"], [/(^| )birbirine (?:gir|karis|gec|dolan|dolas)[a-z]*/g, "$1kotu"], [/(^| )(?:dikey degil(?:de| de)? (?=yatay)|yatay degil(?:de| de)? (?=dikey))/g, "$1"], [/(^| )(?:bosa|bosuna) (m[iu] )?(?:yan|don|harca|git|gid|ak)(?=[a-z]*(?: |$))[a-z]*/g, "$1bosa $2"],
  [/(^| )(?:bu |o )?(?:aksama|geceye) kadar (?=kac|nekadar|ne |hangi)/g, "$1bugun "], [/(^| )gece yarisi(?:na|nda)?(?= |$)/g, "$1geceyarisi"], [/(^| )(?:arkadan|arkada|arkadaki|fonda|alttan)(?: (?:gelen|calan|olan))? (?=muzi|sarki)/g, "$1"], [/(^| )hic ?bir? ?sey(?:i|ler)? (?=gorun|belli|secil|anlasil)/g, "$1"],
  [/(^| )(?:biraz |cok )?(?:acele|cabuk|hizli) (?:et|ol)[a-z]*(?: biraz)?(?= |$)/g, "$1acele"], [new RegExp(`(^| )${CANLI.replace("|kus|", "|")}[a-z]* (?:duvar|kapi|masa|agac|araba|tas|kaya)(?:[iu]n|n[iu]n) ic(?:in)?(?:d?en|e|ine) (?:gec|gir)(?:ti|mis|iyo)[a-z]*`, "g"), "$1imkansiz"],
  [/(^| )(?:araba|masa|sandalye|adam|kadin|cocuk|esya|at|agac|ev)[a-z]* hava(?:da|dan) (?:asili|gid|git|dur|yuru|yuz)[a-z]*(?: (?:kal|dur|gid)[a-z]*)?(?= |$)/g, "$1imkansiz"], [/(^| )(?:bir anda|bi anda|birden|birdenbire|aniden) (?:yok ol|kaybol)(?:mus|du|uyo)[a-z]*/g, "$1imkansiz"], [/(^| )kendi kendine (?:acil|kapan|hareket|yuru|oyna|kay)[a-z]*(?: ed[a-z]*| et[a-z]*)?/g, "$1imkansiz"],
  [/^(?!.*(?:\d| saat)).* (?:ama|yine ?de|gene ?de|bosver) (?:sen )?(yayinla|yukle|at gitsin)(?: gitsin)?$/g, "son videoyu yayinla"], [/(^| )kac (saniye|dakika) (?:oluyo|suruyo|cikiyo)[a-z]* bunlar(?= |$)/g, "$1videolar kac $2"], [/(^| )(?:eski|onceki) tarz[a-z]* (?:don|gec|dondur)[a-z]*(?= |$)/g, "$1tarzliste"], [/^(?:siradaki|ilk|bastaki)[a-z]* (?:videoyu |isi )?one al[a-z]*$/g, "sirada ne var"], [/(^| )daha kaliteli(?= |$)/g, "$1kalite yuksek"], [/(^| )(?:buyuk|baska|diger|oteki|unlu|populer) (?:kanallar|youtuberlar|youtuber)(?: (?:bunu )?(?:nasil|ne) yap[a-z]*)?(?: bunu)?(?= |$)/g, "$1rakiplere bak"], [/(^| )geri geri(?= (?:yuru|git|gid|kos))/g, "$1ters"], [/(^| )(?:ses|sesi|sesler) (?:arada (?:bir |sirada )?)?gidip gel(?:iyo|di|mis)[a-z]*/g, "$1ses kesiliyo"], [/(^| )ez(?=iyo|mis(?: |$))/g, "$1bastir"], [/(^| )(altyazi[a-z]*) (?:kelime|cumle|harf)[a-z]*(?= )/g, "$1$2"],
  [/(^| )(basli[kg][a-z]*|aciklama[a-z]*) (?:ben|kendim|ben kendim) yaz(?:ic|ac|ay|mak)[a-z]*(?: isti[a-z]*)?/g, "$1$2 degistir"], [/(^| )(aciklama|baslik|basligi|kapak|kapagi)([a-z]*) bos birak[a-z]*/g, "$1$2$3 bos"], [/(^| )(?:cebimden|cebimizden) (?:ne|ne kadar|nekadar|kac para) (?:cik|git)(?:ti|mis)(?= |$)/g, "$1nekadar harcadik"],
  [/(^| )bugunluk (?:bu kadar )?(?:yeter|tamam|paydos|bitti)(?= |$)/g, "$1bugun araver"], [/(^| )(bugun|yarin) (?:biraz )?tatil(?: (?:yap|ver|olsun)[a-z]*)?(?= |$)/g, "$1$2 araver"], [/(^|^video[a-z]* |^son video[a-z]* )(?:(?:hazirsa|bittiyse|ciktiysa) )?(?:yolla|gonder|at)(?:sana)? (?:bi |bir )?(?:bakayim|goreyim|izleyeyim|bakalim|gorelim|izleyelim)(?= |$)/g, "$1linkini ver"],
  [/(^| )(?:(?:yarin |bu )?(?:sabaha|ogleye|aksama|geceye)|yarina|bugune) yetis(?:ir|ecek|iyo)[a-z]* mi(?= |$)/g, "$1nezaman biter"], [/(^| )(?:[a-z]+n?[iu]n )?(eli|elleri|kolu|kollari|bacagi|bacaklari|ayagi|parmagi|parmaklari) (?:[a-z]+n?[iu]n )?(?:icine|icinden|arkasina) (?:gir|gec|gom|bat)(?:mis|mus|iyo|uyo|di|du)[a-z]*/g, "$1$2 bozulmus"],
  [/(^| )(?:[a-z]+n?[iu]n )?(bacagi|kolu|kulagi|gozu|eli|ayagi|kuyrugu) (?:iki|uc|dort|bes|alti|yedi|[2-7]) tane(?= |$)/g, "$1eli bozulmus"],
  [/(^| )(?:(?:hangi|ne|kac|baska) )?(?:tarz(?:lar)?(?:i|ini)? (?:sec|goster|listele)[a-z]*|tarz (?:listesi|menusu)|(?:hangi|ne|kac|baska) tarz(?:lar)? var|tarzlar(?: (?:ne|neler|hangileri))?)(?= |$)/g, "$1tarzliste"],
  [/(^| )(ses[a-z]*|anlat[a-z]*|konusan[a-z]*|okuyan[a-z]*|spiker[a-z]*)((?: adam| kadin| kiz)?) (?:cok|fazla|asiri) (?:kalin|ince|tiz|tok)(?= |$)/g, "$1$2 robot"], // "çok kalın" yakınmadır, erkek ses istemez
  [/(^| )(?:kanala|youtube ?[ae]|video(?:lar|su)?) dusme(?:di|mis)[a-z]*/g, "$1yuklenmedi"], [/(^| )(?:bosuna |bosa |bos yere )?acik (?:birak|kal|unut)(?:ma|masin|mayin)(?= |$)/g, "$1acik mi"], [/(^| )en alttaki/g, "$1sondaki"], [/(^| )en ustteki/g, "$1bastaki"],
  [/(^| )(?:hazir olunca|bitince|cikinca|yuklenince) (?:bana |hemen )?(?:yaz|haber|soyle|mesaj|bildir)[a-z]*(?: (?:ver|at|et|yolla|gonder)[a-z]*)?/g, "$1bitincehaber"], [/(^| )ters don[a-z]*/g, "$1ters"], [/(^| )(?:donup|takilip|kasip) (?:kal|dur)(?:iyo|uyo|mis|mus|di|du)[a-z]*/g, "$1takiliyo"],
  [/(^| )saat[a-z]* (?:(?:1|2|bi|bir|iki|yarim) saat )?(?:geri|ileri|one|sonra|erken|gec)(?:ye|ya|e)? (?:al|cek|at)(?:sana|sene|alim|elim)?(?= |$)/g, "$1saat degistir"], [/(^| )youtube ?(?:hesab[a-z]* )?(?:beni |bizi )?(?:at|cikar|dus|kov)(?:ti|tu|di|du|mis|mus)[a-z]*(?= m[iu]|$)/g, "$1youtube koptu"],
  [/(^| )(?:whats ?app|vats ?ap|wp|drive|mail|telefonum|galeri(?:m|ye)?)[a-z]* (?:at|gonder|yolla|indir|kaydet|koy)(?=[a-z]*(?: |$))/g, "$1videoyu indir"], [/(^| )(?:kac|nekadar|ne kadar) (?:gb|giga|gigabayt|tb|yer)(?: yer)?(?:imiz)? (?:kal|var|bos|dolu)[a-z]*/g, "$1disk nekadar"],
  [/(^| )(?:kaca|kac paraya) (?:patla|gel|otur|cik)(?:di|du|mis|mus|iyo|uyo|ar|er|ur|ti)[a-z]*/g, "$1videobasi masraf"], [/(^| )(?:bir |bi |tek |1 )?video(?:nun)? (?:ne ?kadar|kac|kaca) (?:kurus|lira|tl|dolar|para)[a-z]*/g, "$1videobasi masraf"], [/(^| )(?!kac )[a-z0-9]+ (?:dolar|lira|tl) (?:yatir|yukle|at|ekle|koy)(?:di|du|ti|tu)[a-z]*/g, "$1bakiyem nekadar"],
  [/(^| )en (?:cok|fazla) (?:hangi(?:si|leri)?|ne) (?:video(?:su|lar)? )?(izlen|tut|begen|patla)[a-z]*/g, "$1rekor video"], [/(^| )(?:birbirine benziyo[a-z]*|birbirinin aynisi|hep ayni sey[a-z]*|hep ayni(?:lar|si)?$)/g, "$1 konu ayni cikiyo"],
  [/(^| )(?:ekran|goruntu|video|sonu)[a-z]* (?:birden |simsiyah |aniden )*(?:karar|siyahlas|simsiyah ol)[a-z]*/g, "$1goruntu kotu"], [/(^| )((?:alt)?yazi)[a-z]* (?:(?:ekran|kadraj|kenar)[a-z]* |disari )*(?:tas|sig)(?:iyo|mi|ma|mis|ti)[a-z]*/g, "$1$2 buyuk"],
  [/(^| )(altyazi)[a-z]* (?:(?:sesten|sese gore|sozden|konusmadan) )?(?:cok |biraz )?(?:geride(?:n)?|gec(?:iken|ikiyo)?|once|erken|onden|ileride)(?= |$)/g, "$1$2 gec"], [/(^| )yazim (?:yanlis|hata)[a-z]*(?= |$)/g, "$1yanlis"], [/(^| )(muzig[iu]|altyaziy[iu]|yaziy[iu]) (?:(?:komple|tamamen|tumden|hepten) )?cikar(?:t|sana|alim|tsana)?(?= |$)/g, "$1$2 kaldir"],
  [/(^| )(muzi[kg][a-z]*|sarki[a-z]*) (?:(?:bu |hic )?(?:videoya|buna) )?(?:hic )?(?:gitme|uyma|yakisma|olma)(?:mis|di)[a-z]*/g, "$1$2 kotu"], [/(^| )(?:daha |cok |biraz )*(?:hareketli|enerjik|canli|sakin|yumusak|neseli|huzunlu|duygusal|agir|hizli|yavas) (?:bir |bi )?(muzi[kg][a-z]*|sarki[a-z]*)(?= |$)/g, "$1$2 degistir"],
  [/^(?:son )?(?:videonun )?(baslig[a-z]*) (?:bir |bi |biraz |cok )?(?:unlem|emoji|soru isareti|kalp|ates|simge|rakam|sayi)[a-z]* (?:koy|ekle|yaz|olsun)(?:sana|sene|alim|elim)?$/, "$1 degistir"], [/(^| )paydos[a-z]*(?= |$)/g, "$1araver"], [/(^| )(?:kufur|hakaret) ed[a-z]*(?= |$)/g, "$1yorum"],
  [/(^| )(?:cok |fazla |asiri )?(hizli|yavas)(?: hizli| yavas)? (?:konus|anlat|oku|soylu)(?:uyo|iyo|yo|muyo|miyo)[a-z]*/g, "$1anlatan $2"], [/(^| )(?:hic )?(?:nefes|soluk) almadan (?:konus|anlat|oku)[a-z]*/g, "$1anlatan hizli"], [/(^| )(?:duz|monoton|ruhsuz|duygusuz|heyecansiz|tekduze|robot gibi) (?:oku|anlat|konus)(?:uyo|iyo|yo)[a-z]*/g, "$1anlatan robot"],
  [/(^| )(?:her )?(?:2|iki) gunde (?:1|bir|bi)(?= |$)|(^| )(?:her )?gun ?asiri(?= |$)/g, " gunasiri"], [/(^| )(?:her )?(?:3|uc) gunde (?:1|bir|bi)(?= |$)/g, "$1ucgundebir"], [/(^| )bastan sona(?: kadar)?(?= |$)/g, ""], // "iki günde bir"i günde iki sandı
  [/(^| )bu gun(?=k| |$)/g, "$1bugun"], [/(^| )kac para(?= kal)/g, "$1para nekadar"], [/(^| )(muzik|altyazi)s[iu]z(?: (?:ol|yap|cek)[a-z]*)?(?= |$)/g, "$1$2 olmasin"], [/(^| )alt yazi/g, "$1altyazi"], [/(^| )hafta sonu/g, "$1haftasonu"], [/(^| )hafta ici/g, "$1haftaici"], [/(^| )su an(?:da|ki)?(?= |$)/g, "$1"],
  [/(^| )(?:ne zamana?|saat kacta|kacta|hangi saatte|ne vakit|hangi gun|saat kac gibi)(?= |$)/g, "$1nezaman"], [/(^| )(?:ne kadar|kac para|kac tane|kac kisi|kac adet|kac dolar|kaca)(?= |$)/g, "$1nekadar"],
  [/(^| )(?:her gun|hergun|her) (?:ogle|oglen|ogleyin|oglenleri)(?= |$)/g, "$1hergun 12 da"], [/(^| )(?:ne|hangi) (?:tur|tarz|cesit)(?:den)?(?= )/g, "$1hangi"], [/(^| )(?:bir |bi )?ceki ?duzen ver/g, "$1duzelt"],
  [/(^| )(?:konus[a-z]* (?:iken )?)?(?:ag(?:iz|z)|duda[kg])[a-z]* (?:hic )?(?:kapali|(?:oyna|kipirda|hareket etm)[a-z]*(?<=m[iu]yo|m[ae]di|m[ae]mis|etmiyo|m[iu]yor))(?= |$)/g, "$1agiz sesle uymuyo"], // "el, kol bozuk" diye yazılıyordu
  [/(^| )(?:ag(?:iz|z)|duda[kg])[a-z]* (?:oynu|kipirdi|acili)[a-z]* (?:ama )?ses[a-z]* (?:yok|gelmi[a-z]*|cikmi[a-z]*|duyulmu[a-z]*)(?= |$)/g, "$1agiz sesle uymuyo"],
  [/(^| )(?:ayni[a-z]* (?:video[a-z]* )?(?:iki|2) (?:tane|kere|kez|defa) (?:cik|yukle|yayinla|at)[a-z]*|(?:iki|2) (?:tane|kere|kez|defa) (?:cik|yukle|yayinla|at)[a-z]* ayni[a-z]*)(?= |$)/g, "$1ayni video yuklendi"],
  [/(^| )(?:kacinci|hangi|kac) (?:surum|versiyon)[a-z]*(?= |$)/g, "$1yenilik ne"],
  [/(^| )(?:arka ?plan|arka(?:da|si)|goruntu|duvar|tabela)[a-z]* (?:[a-z]+ )?yazi[a-z]*(?= (?:var|cik|kotu|sacma|bozuk|anlamsiz))/g, "$1goruntu kotu"], // altyazı değil, çizilen yazı
  [/(^| )(?:altta|altina|videoya|yorumlarda) (?:ne|neler) yaz(?:iyo|mis|dilar)[a-z]*(?= |$)/g, "$1yorum"], [/ (?:biraz |az |daha )*(?:erkene?|ileri(?:ye)?) (?:cek|al|at)(?:sana|sene|alim|elim)?(?= |$)/g, " saat degistir"],
  [/^(?:son )?(?:videoda )?(?:ayni )?(?!video)[a-z]+ (?:iki|uc|2|3) (?:tane|kere|kez) (?:cik|gorun|ciz)(?:il)?(?:mis|ti|du|uyo|iyo)[a-z]*$/, "video kotu"], // "köpek iki tane çıkmış"ı sohbet modeli "iki video üret" sandı
  [/ (?:iki|uc|2|3) (?:tane|kere|kez) (?:cik|gorun|ciz)(?:il)?(?:mis|ti|du|uyo|iyo)[a-z]*/g, " video kotu"],
  [/(^| )(video[a-z]*) (?:surekli |cok |hep )?(?:donu|kasi)yo[a-z]*/g, "$1$2 takiliyo"], [/(^| )(?:donu|kasi)yo[a-z]* (?=video)/g, "$1takiliyo "],
  [/^(?:hala )?(?:donu|suru|ceki|yapi|ureti|calisi)yo(?:r)?(?: m[iu])?(?: o| bu)?(?: hala)?$/, (s) => (/hala/.test(s) ? "video bitti mi" : s)], [/^(?:yeni |bir |bi |herhangi |baska )*(?:gelisme|haber|ses)(?:ler)? (?:var m[iu](?:ydi)?|yok mu)$/, "neoldu"],
  [/(^| )(?:birden |bir anda |aniden )?(?:yaslan|genclesi?|genclest|cocuklas|sismanla|zayifla|(?:baska|bambaska) (?:biri(?:ne|si)?|adam|kisi) ol)(?:di|ti|mis|iyo|yo|du|mus|uyo)[a-z]*(?= |$)/g, "$1yuzu degisiyo"], // kişi sahneden sahneye değişmiş
  [/^(?:(?:son )?(?:videoda|sahnede) |arka(?:da(?:ki)?|plandaki) |(?:sag|sol|on|el(?:in)?|bas(?:in)?|ust(?:un)?)(?:da|de)ki )([a-z]+ )?[a-z]+ (?:birden |bir anda |sonra |resmen )?(?:yok ol(?:du|uyo|mus)|kaybol(?:du|uyo|mus)|(?:havada |havaya )?uc(?:uyo|tu|mus)|havada (?:dur|asili|kal)[a-z]*|eri(?:yo|di|mis))[a-z]*(?: (?:kal|dur)[a-z]*)?(?: resmen)?$|^[a-z]+ (?:havada )?(?:uc|eri|yuzu|kayb?ol)[a-z]*(?:yo|yor|mus|mis) resmen$/, "video kotu"], // yerini söylemeyen "kuş uçuyor", "çocuk kayboldu" video konusudur
  [/(^| )(?:bagira (?:bagira|cagira)|bagirarak|boguk boguk|mirmir|uykulu uykulu) (?:konus|anlat|oku|soylu|soyle)[a-z]*/g, "$1anlatan kotu"], [/(^| )dort dortluk(?= |$)|(^| )(?:on|10) numara(?= (?:ol|video|is)|$)|(^| )cuk otur[a-z]*/g, " mukemmel"], [/(^| )(?:neresi|nesi) (?:guzel|iyi)(?= |$)/g, "$1begenmedim"],
  [/^(?:olay|vaziyet|durum)(?:lar)? ne(?:dir)?(?= |$)/, "neoldu"], [/^(?:bir |bi )?(?:sey |yeni )?var mi$/, "neoldu"], [/ (?:diyo(?:r)?dun|demistin|dedin|dememis miydin)(?: (?:hani|ya))*$/, " mi"], [/(^| )(?:saat )?kactaydi(?= |$)/g, "$1nezaman"], [/(^| )rekor[a-z]*/g, "$1en cok hangi izledi"],
  [/(^| )(ses[a-z]*|anla(?:tim|tici|tan)[a-z]*)( ton[a-z]*)? (?:cok )?(?:duz|monoton|ruhsuz|duygusuz|heyecansiz|tekduze)(?= |$)/g, "$1$2 robot"], [/(^| )(muzi[kg][a-z]*|sarki[a-z]*) (?:cok |biraz )?(?:huzunlu|neseli|sert|agir|yavas|hizli|korkunc|alakasiz|uyumsuz|uymamis|uymuyo[a-z]*)(?= |$)/g, "$1$2 kotu"],
  [/(^| )renk[a-z]* (?:cok )?(?:sol(?:mus|uk|gun)|kotu|patla|bozul|bozuk|garip|sacma|tuhaf)[a-z]*/g, "$1goruntu kotu"], [/(^| )(?:yarida|ortasinda|birden|aniden|pat diye) (?:kesil|kopu|kop|bit|kapan)[a-z]*/g, "$1kotu"], [/(^| )(?:(?:tekrar tekrar|hep|surekli|iki kere) )?ayni sahne[a-z]*(?: (?:tekrar|hep|donup|surekli|iki|var|cik|don)[a-z]*)*/g, "$1goruntu kotu"],
  [/(^| )(?:\d|iki|uc|dort|alti|yedi|sekiz) parmakli(?= (?:olmus|cikmis|yapmis|var)|$)/g, "$1parmak fazla"], [/(^| )hesa(?:p|b[iu]|plar[iu]?) (?=bagla)/g, "$1"],
  [/(^| )(?:kesik kesik|takila takila|kare kare|atlaya atlaya) (?:oynu|gidi|aki|ilerli)yo[a-z]*/g, "$1video takiliyo"], [/(^| )(?:harf|kelime|hece)[a-z]* (?:yut|atla|karistir|yanlis)[a-z]*(?: (?:oku|soylu|soyle)[a-z]*)?/g, "$1okunus yanlis"],
  [/(^| )takip (?:et|ed)[a-z]*/g, "$1abone"], [/(^| )(?:kimse|millet|insanlar|izleyen(?:ler)?|izleyici(?:ler)?|seyirciler|adamlar) ne(?:ler)? (?:yaz|de(?=mis|di|yo)|di(?=yo)|soyl)[a-z]*/g, "$1yorum"], [/(^| )nekadara? mal ol[a-z]*/g, "$1videobasi masraf"],
  [/(^| )kucuk resi?m[a-z]*(?= |$)/g, "$1kapak"], [/^(?:son )?(?:videonun )?(kapa[kg][a-z]*) (?!nasil |ne |hangi |neden |kim )(?:[a-z]+ ){1,3}(?:koy|ekle|olsun|yerlestir)(?:sana|sene|alim|elim)?$/, "$1 degistir"], [/(^| )((?:alt)?yazi[a-z]*) (?:daha |cok |biraz )?(?:renkli|rengarenk)(?= |$)/g, "$1$2 rengi degistir"],
  [/(^| )(baslik|baslig[a-z]*)(la)? (?:(?:hic )?kimse |hic )?(?:tiklat|gir|tikla|bak|cek)(?:mi|ma|mo|il?mi|il?ma)[a-z]*/g, "$1$2 kotu"], [/(^| )(?:izleyen(?:ler)?(?: sayisi)?|tik(?:lar)?|tiklayan)(?= (?:dus|azal|gel|yok|art|cok))/g, "$1izlenme"],
  [/(^| )(?:adam(?:lar|in biri)?|herif(?:ler)?|millet|trol(?:ler)?|biri) (?:(?:bize|bana|videoya) )?(?:laf (?:at|sok|et)|sov|dalga gec)[a-z]*/g, "$1yorum"], [/(^| )(?:bat(?:iyo(?:z|ruz)|tik|ariz|caz|acaz|icaz)|iflas[a-z]*(?: ed[a-z]*)?)(?= |$)/g, "$1masraf nekadar"],
  [/(^| )((?:pod|sunucu|makine|vds|kart)[a-z]*) (?:uyut|yatir|sondur|dinlendir|uykuya al)[a-z]*/g, "$1$2 kapat"], [/(^| )zengin ol[a-z]*/g, "$1para kazan"], [/(^| )reklam(?:lar|i|dan)? (?:al|gel|cik|ver)[a-z]*(?: m[iu]y[iu]z)?/g, "$1para kazanc"],
  [/(^| )(tiktok|instagram|youtube)[a-z]* hesab[a-z]* (?:degis(?:tir)?|yenile|bagla|ekle)[a-z]*/g, "$1$2 bagla"], [/(^| )(?:beni |bizi )?uyandir(?:ma|mayin|masana)(?= |$)/g, "$1rahatsizetme"], [/(^| )(?:(?:ana )?menuye|ana ekrana|basa|geriye|geri) don(?:elim|sene|er misin)?$/, "$1menu"],
  [/(^| )(video(?:lar|su)?|kanala|youtube ?[ae]) dus(?:tu|mus)(?= m[iu]|$)/g, "$1$2 yuklendi"], [/(^| )dus(?:tu|mus) (?=m[iu] (?:kanala|youtube))/g, "$1yuklendi "], [/^(?:(?:senin )?aklin(?:da|a) (?:ne|neler|bir sey|bi sey|birsey|bisey|fikir) (?:var|geliyo)[a-z]*(?: m[iu])?)$/, "konu oner"],
  [/(^| )(?:bu |o )?(?:kadar |cok )?sik(?: sik)?(?= (?:at|yaz|gonder|yukle|yayinla|mesaj|video))/g, "$1siksik"], [/(^| )(?:biraz )?(?:ara|mola) ver(?:elim|sene|sin|iyo[a-z]*|ce[a-z]*|ecem|ecegi[a-z]*|di[a-z]*|mek[a-z]*)?(?= |$)/g, "$1araver"], [/(^| )(?:tatile (?:cik|gid|git)[a-z]*|tatilde[a-z]*|izine? cik[a-z]*)(?= |$)/g, "$1araver"],
  [/(^| )her sey[a-z]*/g, "$1hepsi"], [/(^| )(?:ben )?bakmadan(?= |$)/g, "$1gormeden"], [/(^| )gecik(?:ti|iyo|mis)[a-z]*/g, "$1gec kaldi"],
  [/(^| )(?:ad|ism)i(?:n[iy])?(?= (?:ne olsun|koy|degis|begenme|sevme|kotu|guzel))/g, "$1basligi"], [/(^| )kapa([kg][a-z]*) yazisiz/g, "$1kapa$2 yazi degil"], [/(^| )(?:genis|tam) ekran/g, "$1yatay"], [/(^| )telefon(?:a| icin)(?= (?:ol|yap|cek|gore))/g, "$1dikey"],
  [/^((?:video[a-z]* )?)basi(?= (?:cok )?(?:sikici|yavas|kotu|sacma|bozuk))/, "$1giris"], [/(^| )adam et(?=sene|$)/g, "$1duzelt"],
  [/(^| )ses[a-z]* (?:(?:video|goruntu|agiz|agz|duda[kg])[a-z]* )?(?:gecik[a-z]*|(?:gec|geri(?:de|den)|onden|once|sonra) (?:gel|kal|git|gid|cik)[a-z]*)(?= |$)/g, "$1agiz sesle uymuyo"],
  [/(^| )(?:(?:biri(?:si|leri)? )?(?:kufur|hakaret|kufretm|spam)[a-z]*(?: (?:et|yaz|at)(?:mis|ti|iyo)[a-z]*)?|biri(?:si|leri)? (?:soru sor|laf at|yaz)(?:mus|mis|du|di|ti|uyo|iyo)[a-z]*)(?= |$)/g, "$1yorum"], [/^((?:bu |su )?(?:video[a-z]* )?)(?:bana|bize) (?:yolla|gonder|at|yukle)(?:sana|sene|ver)?(?: (?:bakayim|bakim|bi bakayim|gorelim|izleyeyim|izliyim))?$/, "$1indir"],
  [/(^| )(?:kac|nekadar) (?:kere|kez|defa)(?= (?:izle|seyre|tikla|bak))/g, "$1nekadar"], [/(^| )kal(?:digi|dik)[a-z]* yer(?:den)?(?= )/g, "$1"], [/^(?:(?:sen|bot) )?ne is(?:ler)? (?:yap(?:ar|iyo|iyon|abil)[a-z]*|yariyo[a-z]*)$/, "yardim"],
  [/(^| )(?:her gun|hergun|her sabah|her aksam|gunluk olarak)(?= |$)/g, (s, b) => `${b}hergun${/sabah/.test(s) ? " sabah" : /aksam/.test(s) ? " aksam" : ""}`],
  [/(^| )(?:bundan sonra(?:ki(?:ler)?)?|bundan boyle|artik|hep|her zaman|her video(?:da|nun|yu)?)(?= |$)/g, "$1hep"], [/(^| )(?:bir daha|bi daha|bidaha|tekrar|yeniden|bastan|gene|yine)(?= |$)/g, "$1tekrar"],
  [/(^| )(?:ne ?o?ldu|noldu|n ?oldu|ne olmus|nolmus|ne oluyo?r?|noluyo?r?|ne alemde|ne durumda)(?= |$)/g, "$1neoldu"], [/(^| )(?:ne olur|nolur|ne olcak|ne olacak|nolcak)(?= |$)/g, "$1neolur"],
  [/(^| )(video[a-z]*) (?:ad|ism)i(?=n[iy]?| |$)/g, "$1$2 basligi"], [/(^| )(?:carpici|vurucu|(?:ilgi|dikkat) cekici)(?= |$)/g, "$1guzel"], [/(^| )(kimse|insanlar|nekadar)((?: video[a-z]*)?) bak(?=[mti])/g, "$1$2$3 izle"],
  [/^(?:bot[a-z]* (?:nesi|neyi)|(?:sen[a-z]* )?neyin) var(?= |$)/, "kendi hata var mi"], [/(^| )(?:yavasla|bozul|sapit|aptallas|agirlas|don)(?:din|dun|tin|missin|mussun)(?= |$)/g, "$1kendi hata var mi"], [/(^| )(?:bir|bi) tane daha(?= |$)/g, "$1baska video"],
  [/(^| )(iptal|tamir|devam|test|hareket) (?:et|ed)(?=[a-z]* |[a-z]*$)/g, "$1$2"], [/(^| )(?:yayindan|youtube ?d[ae]n|kanaldan) (?:kaldir|cek|al)/g, "$1gizle"], [/(^| )(?:gizli(?:ye)?|ozel) (?:yap|al|olsun)(?:sana|alim)?(?= |$)/g, "$1gizle"],
  [/(^| )(?:herkese ac|yayina (?:al|ver|koy)|yayimla)/g, "$1yayinla"], [/(^| )(?:deneme|test) video(?:su|lari|larimiz)?/g, "$1deneme"], [/(^| )(?:video|klip) bas(?:ina|i)(?= |$)/g, "$1videobasi"],
  [/(^| )(?:gerek yok|lazim degil|bos ver)(?= |$)/g, "$1gerekyok"], [/(^| )(yazi|altyazi) tip/g, "$1font"], [/(^| )cevap ver/g, "$1cevap"],
  [/([a-z]{2,}r) (m[iu]s[iu]n)(?:iz)?(?= |$)/g, "$1$2"], [/(^| )goz at/g, "$1goster"], [/(^| )cep tel/g, "$1tel"], [/ ne var ne yok(?= |$)/g, " ne var"], [/(^| )(sil|kaldir|cikar) at(?= |$)/g, "$1$2"], [/(^| )(?:en|cok) (son|ilk|iyi|kotu|az)/g, "$1$2"], [/(^| )az once(?:ki)?/g, "$1son"], [/(^| )(?:one|basa) (?:al|cek|gecir|koy|at(?=sana|sene| |$))/g, "$1onceal"],
  [/(^| )(?:ana ekran|ana menu|ana sayfa)/g, "$1menu"], [/(^| )yapay zeka/g, "$1yapayzeka"], [/(^| )geri al/g, "$1gerial"], [/(^| )(?:bir|bi) sey(?:ler)?/g, "$1"],
  [/(^| )yazi tip/g, "$1font"], [/(^| )ilgi cek/g, "$1begen"], [/(^| )az izlen(?=i)/g, "$1izlenm"], [/(^| )ic ice (?:gir|gec)/g, "$1karis"], [/(^| )sessize? al(?:sana|ir misin)?(?= |$)/g, "$1sessiz"], [/(^| )(?:iki|2|uc|3|kac) (?:kere|kez|defa)(?= |$)/g, "$1tekrar"], [/(^| )isini? bit/g, "$1bit"], [/(^| )(?:ise yara|is gor)/g, "$1calis"], [/(^| )(?:arka plan|fon)(?: muzi)/g, "$1muzi"], [/(^| )full ?hd/g, "$1 1080p"], [/(^| )(?:ust uste|art arda)/g, "$1tekrar"],
]);

// Anlam taşımayan sözler.
const DOLGU = "bekletme|bekletmeden|beklemeden|birden|birdenbire|aniden|abi|abim|abicim|aga|kanka|kanki|kardes|kardesim|hocam|reis|patron|usta|kral|dostum|kocum|canim|bot|botum|ya|yaa|yaaa|yav|yahu|be|la|lan|ulan|of|off|oha|hey|he|ha|hadi|haydi|hele|lutfen|acaba|peki|simdi|hemen|artik|bana|sana|bize|bizi|ben|sen|biz|siz|sende|birisi|benim|senin|bizim|bir|bi|bide|de|da|ki|ise|iste|yani|tane|falan|filan|diye|gibi|kadar|icin|ile|ve|ama|ya|baksana|bak|bakalim|bakayim|bakim|cok|biraz|daha|en|e|a|i|o|gerek|lazim|olarak|su|hic|hala|sadece|yalniz|tam|anda|an|orda|orada|burda|burada|bura|surda|toplam|toplamda|daki|deki|dan|den|ta|te|ya|ye|et|etsene|ettim|mesela|valla|vallahi|walla|resmen|bence|galiba|sanki|herhalde|zaten|tarz|tarzi|seyi|sey|seyler|ortada|ortalikta|yoldan|gore|ekrandan|kendim|arasinda|arada|arkadaki|arkada|ondeki|onde|surekli|simdiden|simdilik|sefer|seferlik|bizde|bizdeki|kere|kez|defa|dimi|bari|bilgisayara|bilgisayarima|telefona|telefonuma";
// [kavram, sözler]: adın çekimli hâlleri kendiliğinden tanınır ("videolarımızın").
const ISIM = birKez(() => [
  ["VIDEO", "video|klip"], ["POD", "pod|vds|makine|sunucu|server|kart|runpod"], ["PARA", "para|cep|ceb|bakiye|cuzdan|kasa|butce|hesap"], ["DOLAR", "dolar|lira|tl"], ["KUYRUK", "kuyruk|kuyrug|sira|siradaki|bekleyen|ondekin"],
  ["SES", "ses|seslendirme|ton"], ["MUZIK", "muzik|muzig|sarki"], ["ALTYAZI", "altyazi|yazi"], ["FONT", "font|reng|renk|stil|boyut"], ["ANLATAN", "anlatici|anlatan|anlatim|spiker|okuyan|konusan"],
  ["BASLIK", "baslik|baslig|isim|ism(?=in?[iy]?$)"], ["KAPAK", "kapak|kapag|kucuk resim|thumbnail"], ["ACIKLAMA", "aciklama"], ["ETIKET", "etiket|hashtag|tag"], ["SENARYO", "senaryo|hikaye|oyku|masal"], ["KONU", "konu|fikir|fikr(?!a)|oneri"], ["SAHNE", "sahne|giris|baslangic"], ["FILM", "film"], ["BEGENI", "begeni|layk|dislike|dislayk"], ["HAK", "hak(?!kinda)|hakk(?!i(?:m|n|miz|niz)?da)"],
  ["SURE", "sure"], ["DAKIKA", "saniye|dakika|dakka|saniyelik|dakikalik|dakkalik"], ["KALITE", "net|netlik|netlig|kalite|cozunurluk|cozunurlug|hd"], ["FPS", "fps"], ["KARE", "kare"], ["YORUM", "yorum|trol"], ["ABONE", "abone|takipci"], ["IZLENME", "izlenme|goruntulenme|tiklanma|izleyici"],
  ["KANAL", "kanal"], ["YOUTUBE", "youtube"], ["TIKTOK", "tiktok"], ["INSTAGRAM", "instagram"], ["OTOPILOT", "otopilot|otomatik|otomatig"], ["OKUNUS", "okunus|telaffuz|turkce"], ["SIFRE", "sifre"], ["RAPOR", "rapor|ozet"], ["KARNE", "karne"], ["TAKVIM", "takvim|plan|program"], ["AYAR", "ayar(?!la$)"],
  ["BILDIRIM", "bildirim|mesaj|haber|telefon"], ["HATA", "hata|sorun|ariza|bozukluk|problem|kusur|eksik|eksig"], ["KENDI", "kendi|kod|yazilim"], ["MENU", "menu|panel"], ["RAKIP", "rakip|rakib"], ["BENZER", "benzer"], ["KONUM", "asagi|yukari|ortaya|kenara|kose"], ["YENILIK", "yenilik|yenilig|guncelleme"], ["DISK", "disk|depo|depolama"], ["YEDEK", "yedek|yedeg"],
  ["LINK", "link|baglanti|url"], ["OZELLIK", "ozellik|ozellig"], ["ISTATISTIK", "istatistik|istatistig|rakam"], ["GECMIS", "gecmis|eski"], ["MASRAF", "masraf|maliyet|harcama|gider|ucret"], ["KAZANC", "kazanc|gelir"], ["URETIM", "uretim|cizim"],
  ["GORUNTU", "goruntu|kamera"], ["KISI", "kisi|insan|kahraman|karakter"], ["DENEME", "deneme"], ["ONAY", "onay"], ["TREND", "trend|gundem|populer"], ["KOMUT", "komut"], ["DIKEY", "dikey|shorts?"], ["YATAY", "yatay"], ["KADIN", "kadin|bayan|kiz"], ["ERKEK", "erkek|kalin|adam"],
  ["YAYIN", "yayin(?!la$)"], ["GUNADI", "pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar"], ["SAAT", "saat"], ["GUN", "gun"], ["RESIM", "resim|resm|gorsel|foto|fotograf"], ["UZUV", "yuz|goz|el|kol|bacak|bacag|parmak|parmag|agiz|agz|sac|kiyafet|elbise|dudak|dudag|kafa|ayak|ayag"], ["HAREKET", "hareket"], ["IS", "is"], ["CEVAP", "cevap|yanit"], ["DIZI", "dizi|seri"], ["BOLUM", "bolum"], ["DEVAM", "devam"], ["HAFTA", "hafta|haftaki"], ["AY", "ay"], ["SON", "son|sonuncu|demin|deminki"], ["ILK", "ilk|birinci|bastaki"], ["DUN", "dun|dunku|dunki"], ["BUGUN", "bugun|bugunku|bugunki"], ["YARIN", "yarin|yarinki"], ["SONRAKI", "sonraki|obur|oteki|diger|sonra"],
  ["VAKIT", "sabah|sabahki|ogle|oglen|oglenki|aksam|aksamki|gece|geceki|ikindi"], ["HEPSI", "hepsi|hepsini|hepsinin|tum|butun|tamami|herkes|komple|topluca"], ["BU", "bu|buna|bunu|bunun|bunlar|onu|onun|ona|sunu"], ["ORTALAMA", "ortalama|ortalamasi"],
]);
// Yalnız yazıldığı gibi.
const TAM = birKez(() => [
  ["ACIK", "acik"], ["KAPALI", "kapali"], ["BOSA", "bos|bosa|bosuna|bosta"], ["UCUZ", "ucuz|ucuza"], ["HAZIR", "hazir"], ["KISIK", "kisik|alcak|dusuk"], ["YUKSEK", "yuksek|baskin|fazla|gurultulu"], ["UZUN", "uzun|uzunca"], ["KISA", "kisa|kisacik"], ["BUYUK", "buyuk|kocaman|devasa"], ["KUCUK", "kucuk|ufak|minik"],
  ["KOTU", "kotu|kotusu|berbat|yamuk|carpik|egri|sacma|rezil|rezalet|cirkin|igrenc|sikici|bozuk|tuhaf|garip|donuk|cansiz|yapay|soluk|bulanik|karanlik|kesik|kopuk|ters|sakat|cop|vasat|alakasiz|ilgisiz"], ["RENKLI", "sari|kirmizi|mavi|yesil|beyaz|siyah|turuncu|pembe|mor"], ["YANLIS", "yanlis|hatali"], ["SESSIZ", "sessiz"], ["SAKA", "saka"], ["ROBOT", "robot"], ["GUZEL", "guzel|iyi|iyisi|super|harika|hos"], ["DEGIL", "degil"], ["BASKA", "baska|baskasi|baskasini|farkli|degisik|yeni|yenisi|yenisini|fazladan|ekstra"], ["AYNI", "ayni|aynisi|aynisini|aynisindan"], ["ONCE", "once|oncesi|onceden"], ["YARIM", "yarim|yarida"], ["GEC", "gec|gecikmeli"], ["ATLA", "atla"], ["DOLU", "dolu|doldu"], ["SUS", "sus|rahatsizetme"], ["SORMADAN", "sormadan|onaysiz|habersiz|habersizce|izinsiz"], ["GUNASIRI", "gunasiri|ucgundebir"], ["BITINCE", "bitincehaber"], ["SENCE", "sence"], ["TARZLAR", "tarzliste"], ["DONUSUM", "donusum"], ["IMKANSIZ", "imkansiz"], ["ACELE", "acele"], ["GECEYARISI", "geceyarisi"], ["SIK", "siksik"], ["ARAVER", "araver"], ["TON", "tok|tiz|ince|davudi|gur|kadife"],
  ["NE", "ne|neydi|nedir|neymis"], ["MI", "mi|mu|miyiz|muyuz|midir|mudur|misin|musun|miyim|mudu|midi"], ["NEDEN", "neden|niye|nicin"], ["NASIL", "nasil|nasildi|nasiliz|nasildik"], ["NEKADAR", "nekadar|kac|kacti"], ["NEZAMAN", "nezaman"], ["NEREDE", "nerede|nerde|nereye"], ["HANGI", "hangi|hangisi|hangileri"], ["KIM", "kim|kimler"],
  ["NEOLDU", "neoldu"], ["NEOLUR", "neolur"], ["HEP", "hep"], ["TEKRAR", "tekrar"], ["HERGUN", "hergun"], ["GUNDE", "gunde|gunluk"], ["HAFTASONU", "haftasonu"], ["VAR", "var|varmi|varsa"], ["YOK", "yok"], ["GIZLE", "gizle|gizlesene"], ["ONCEAL", "onceal"], ["DENEMEVIDEO", "deneme|test"], ["VIDEOBASI", "videobasi"], ["BASARISIZ", "basarisiz"],
  ["GERIAL", "gerial"], ["ELLE", "elle|elimle|manuel"], ["DIL", "(?:ingiliz|alman|ispanyol|arap|fransiz|rus|turk)ce(?:ye)?"], ["SAYI", "iki|uc|dort|bes|on|alti|sekiz|dokuz|(?:iki|uc|dort|bes|alti|yedi|sekiz|dokuz)(?:[dt]e|da)"], ["YARDIM", "yardim"], ["NELER", "neler"], ["BELLI", "belli"], ["GERI", "geri"], ["YETER", "yeter|yetmez|yetmiyo|yetiyo"], ["HIZLI", "hizli|cabuk"], ["YAVAS", "yavas|agir"], ["OVGU", "aferin|bravo|helal|harikasin|supersin|kralsin|adamsin|mukemmel|muhtesem|efsane"], ["KIZGIN", "berbatsin|rezilsin|kotusun|sacmaliyosun|sacmaliyorsun|salak|aptal|salaksin|aptalsin|beceriksiz|beceriksizsin|anlamiyosun|anlamiyorsun|anlamiyon|gerizekali|sinirlendim|biktim"],
  ["TAMAM", "tamam|tamamdir|olur|anladim|okey|eyvallah|evet"], ["VAZGEC", "bosver|hayir|kalsin|vazgectim|gerekyok"], ["DERT", "sikildim|sikiliyo|sikiliyor|yoruldum|yorgunum|bunaldim|uzgunum|mutsuzum|sikkin|sinirim|sinirliyim|daraldim"],
]);
// [kavram, kökler]: çekiminden ne dendiği okunur: .e yap (emir), .n yapma, .o yaptı/yapıyor, .h yapar, .g yapacak, .x yapmadı, .m yapmadan, .k yapınca.
const FIIL = birKez(() => [
  ["YUKLE", "yukle|yukli(?=y)|yatir"], ["CEVIR", "cevir"], ["YAYINLA", "yayinla|paylas"], ["AT", "at"], ["KOY", "koy|ekle"], ["KONUS", "konus(?!ma)"], ["YURU", "yuru|kos"], ["GONDER", "gonder|yolla"], ["SIL", "sil|kaldir|iptal|vazgec"], ["KAPAT", "kapat|kapa"], ["AC", "ac"], ["IZLE", "izle|izl(?=i)|seyret|tikla"], ["KARIS", "karis(?!tir)"], ["KAY", "kay"], ["BOSALT", "bosalt|temizle"], ["KUR", "kur|ayarla"], ["CAL", "cal(?!is)"], ["YAZ", "yaz(?!i)"], ["GUNCELLE", "guncelle"], ["BASTIM", "bas(?=ti(?:m|n|$))"], ["ANLA", "anla(?!t)"], ["BOZUL", "bozul|don(?=d)"], ["BIT", "bitir|bit|tamamla"], ["KAL", "kal(?!dir)"], ["BEKLE", "bekle|bekl|birik"],
  ["GEC", "gec(?!ik)|ak(?=iyo)"], ["TAKIL", "takil"], ["GEL", "gel"], ["GIT", "git|gid"], ["DEGISTIR", "degistir|yenile|karistir"], ["DEGIS", "degis|donus(?=[tmu])"], ["ONAYLA", "onayla"], ["DUZELT", "duzelt|duzel|onar|tamir|coz|hallet|iyilestir"], ["ART", "art|cogal"], ["AZALT", "azalt|dusur|kisalt|kis|kucult"], ["ARTIR", "artir|arttir|yukselt|buyut|uzat"], ["BUYU", "buyu"], 
  ["YAP", "yap|uret|cek|hazirla|olustur|patlat"], ["CIK", "cik"], ["GOSTER", "goster|getir|listele"], ["SOYLE", "soyle|anlat|ver"], ["BAGLA", "bagla"], ["BASLAT", "baslat|basla|basli(?=[cy])|calistir"], ["DURDUR", "durdur|dur|kes"], ["SOR", "sor"], ["BEGEN", "begen|sev(?=[dm])"], ["ISTE", "iste|isti"], ["CALIS", "calis"], ["HARCA", "harca|yak(?!l)"],
  ["KAZAN", "kazan"], ["GOR", "gorun|gor|gozuk"], ["BUL", "bul"], ["ONER", "oner"], ["OKU", "oku|okun"], ["DUY", "duyul|duy"], ["UY", "uyus|uy"], ["TUT", "tut|patla(?!t)"], ["SEC", "sec"], ["FISILDA", "fisilda|fisildi|mirildan"], ["AL", "al"], ["INDIR", "indir"], ["DENE", "dene"], ["SUR", "sur"], ["CIKAR", "cikar"], ["KOPTU", "kop|dus"], ["OL", "ol"], ["KAPLA", "bastir|bagir|bogu"], ["UNUT", "unut"], ["DEVAM", "devam"], ["TITRE", "titre|titri|sallan"],
]);

const EK = "(?:l[ae]r)?(?:(?:(?<=[aeiou])m|[iu]m)(?:[iu]z)?|(?:(?<=[aeiou])n|[iu]n)[iu]z|s?[iu])?(?:n?[iu]n|[yn]?[iu]|[yn]?[ae]|n?[dt][ae]n?|n?[dt][ae]ki(?:l[ae]r)?|y?l[ae])?";
const EDILGEN = "(?:[iu]?l|[iu]?n)?";
const CEKIM = birKez(() => [
  ["n", new RegExp(`^${EDILGEN}m[ae](?:s[iu]n(?:l[ae]r)?|y[iu]n|s[ae]n[ae]|y[ae]l[iu]m)?$`)],
  ["m", new RegExp(`^${EDILGEN}m[ae]d[ae]n$`)],
  ["k", /^(?:[iu]?[ln])?(?:y?[iu]nc[ae]|[iuae]?rs[ae]|s[ae]k?)$/],
  ["x", new RegExp(`^${EDILGEN}(?:y?[ae])?m(?:[ae]d[iu]|[ae]m[iu]s|[iu]yo|[ae]z)[a-z]*$`)],
  ["g", new RegExp(`^${EDILGEN}(?:y?[iuae]?c[ae](?:[gkmzn][a-z]*)?)$`)],
  ["e", new RegExp(`^${EDILGEN}(?:|t|s[ae]n[ae]|[iu]ver|y?[ae]l[iu]m|s[iu]n(?:l[ae]r)?|[iu]n|y?[ae]y[iu]m|y?[ae]bil(?:irm[iu]s[iu]n|irs[ae]n)|[iuae]?rm[iu]s[iu]n|m[ae]k|m[ae]n[iu]?)$`)],
  ["o", new RegExp(`^${EDILGEN}(?:[dt][iu]|m[iu]s|[iu]?yo|y?[ae]n(?:l[ae]r)?)[a-z]*$`)],
  ["h", new RegExp(`^${EDILGEN}[iuae]?r(?:[iu][mz]|l[ae]r|s[iu]n|s[iu]n[iu]z)?$`)],
]);

const derle = birKez(() => ({
  dolgu: new RegExp(`^(?:${DOLGU})$`), tam: TAM().map(([ad, k]) => [ad, new RegExp(`^(?:${k})$`)]), isim: ISIM().map(([ad, k]) => [ad, new RegExp(`^(?:${k})${EK}$`)]), fiil: FIIL().map(([ad, k]) => [ad, new RegExp(`^(?:${k})`)]),
}));
const bilinen = new Map();
/** Sözün kavramı: "VIDEO", "YUKLE.x"; dolgu sözü "", bilinmeyen söz null. */
function kavrami(s) {
  const d = derle();
  if (/^\d+(?:p|k)?$/.test(s)) return /[pk]$/.test(s) ? "KALITE" : "SAYI";
  if (d.dolgu.test(s)) return "";
  const ayri = s.length > 5 && s.match(/^(.{3,}?)(m[iu](?:y[iu][mz])?)$/), on = ayri && kavram(ayri[1]); // "kapalımı", "çıktımı"; "attığımı", "kanalımı" soru değildir
  if (on && !on.includes(" ") && !/[dt][iu]g[iu]m[iu]$/.test(s) && !(/[^aeiou][iu]m[iu]$/.test(s) && d.isim.some(([, k]) => k.test(s)))) return `${on} MI`;
  const t = s !== "buyu" && (d.tam.find(([, k]) => k.test(s)) || d.isim.find(([, k]) => k.test(s)));
  if (t) return t[0];
  for (const [ad, k] of d.fiil) {
    const [kok] = s.match(k) || [];
    if (!kok) continue;
    const c = CEKIM().find(([, y]) => y.test(s.slice(kok.length)));
    if (c) return `${ad}.${c[0]}`;
    if (/^m[ae]?d?$/.test(s.slice(kok.length))) return `${ad}.x`; // "beğenm"
  }
  return null;
}
function kavram(s) {
  if (!bilinen.has(s)) {
    if (bilinen.size > 2000) bilinen.clear();
    bilinen.set(s, kavrami(s));
  }
  return bilinen.get(s);
}
// "müz", "otopil", "alty", "kapk": yarım kalan ya da bir harfi eksik söz tek kavrama uyuyorsa odur. Böyle bulunan iş sorulmadan yapılmaz (niyetBul).
const BUTUN = birKez(() => [...ISIM(), ...TAM(), ...FIIL().map(([ad, k]) => [`${ad}.e`, k])].flatMap(([ad, k]) => k.split("|").filter((w) => /^[a-z]{4,}$/.test(w)).map((w) => [w, ad])));
const biriEksik = (w, s) => { let i = 0; while (i < s.length && w[i] === s[i]) i++; return i > 0 && w.slice(i + 1) === s.slice(i); };
// Kendisi de Türkçe söz olan ("fıkra", "takım", "kedi") yarım söz sayılmaz. Liste 33 bin sözle tarandı, çakışanlar bunlar.
const GERCEK = birKez(() => new Set("kartal planet nisan nisani ayrim ayrimi karsit kopru kalem azman bolunme degisim disket gonderim kaynakci okullar ayyar kollu olcme kisit masali salimen cizilme buyulu istemli cikartma bosaltma dudaksil kurtulan rengarenk koca kocam kocama koc ala ilgi tar dav inc izin rahat rahatsiz rap raki otomat takip seki olus kam kame kamer kameriye asa oraya ortay carik egrim pat atlas aci ada aksata alaka anlati ari ariz arizi arti arzani asama ayarli aza azat bac baca baga bagi bagli bakaya balat balig balik basar basari basik basin basinda baskan baski baskisi basli basta bay beceri bek bel beli beliye berat bey beyzi bildiri biri birincil bitim bog bol bolme bostan boy boyuna bugu bun bunalim buut cali can cikra cir ciz cizi cizme cuz dar dara degiske degiskin dem dik dis diz dizin dizis dok doku dol dolayi dolum dolus dolusu don dusku duskun duyu duz duze eksi erek erk erke erkenden erkete esik eskin etik far fark faz fikra fon gaip gar garp gecis gecisim gerili gerilim gerilla geris geriz giz gon goreli goru grip guluk gunce gundes gur guru gurultu guz hal halet han hani hara harani harc hare has hat hay hazine hela hellim hiz hizla inan indi indinde insa kaci kadi kadir kah kalitim kan kana kanata kanli kap kapli karalik karaman kari karina karine karni karsi karsin kas kati kaza kazanim kedi keside keske keski keskin kiler kir kirmiz kisas kiska kiski kiya kompetan komutan konus kot kus kusu maiyet maki mal mali maliye masa mavis mesai mesale mesane mini mink mis misina mus mut mutsuz nail nas nasi neresi ney olu onayli oncel oneris orta ote oze ozel palas paraka pay pop run saba sah sak sakal saki sal sala salata salkim salkima sama samani samata san sarim saris sark sarkis sek sena ser serin seris sever sey sif siirimsi sikica sinirli sir siya siyasi sol soru soy soylu sunus taki takim takiye takla takviye tek tela tem temiz tikanma tire titr top toplu tren tuh turunc ure uzgu uzgun uzunc varide varma yaninda yanis yanli yarda yarma yat yavsi yay yazili yazilma yazin yen yenilgi yeti yetme yol yollu yorgun yorma yuklu yukselim carpi sakadan ter terli vaat aman amanin ara fis mir miri cevre cevrim brik ekstre lir yati".split(" ")));
const EKI = birKez(() => new RegExp(`^${EK}$`));
export function yarimi(s) {
  if (!/^[a-z]{3,}$/.test(s) || GERCEK().has(s)) return "";
  const ad = (l) => ((x) => (x.size === 1 ? [...x][0] : ""))(new Set(l.map(([, k]) => k)));
  const on = BUTUN().filter(([w]) => w.length > s.length && w.startsWith(s)), enKisa = Math.min(...on.map(([w]) => w.length));
  if (on.length) return ad(on) || (enKisa === s.length + 1 ? ad(on.filter(([w]) => w.length === enKisa)) : ""); // "kucu": "küçük" bir, "küçült" iki harf uzakta
  const govdeler = [...s].map((_, n) => s.slice(0, s.length - n)).filter((x) => x.length > 3 && !GERCEK().has(x) && EKI().test(s.slice(x.length))); // "videyu" → "vide" + "yu"
  return ad(BUTUN().filter(([w]) => govdeler.some((x) => w.length === x.length + 1 && biriEksik(w, x)))) || ad(BUTUN().filter(([w, k]) => !k.endsWith(".e") && s.startsWith(w) && /^(?:l[ae]?|[nmsyd]|nd[ae]?)$/.test(s.slice(w.length)))); // "etiketl"
}
// "vidoe", "bakiyye", "yüklnedi", "vifeo": harfi yer değiştirmiş, çift basılmış, düşmüş ya da yandaki tuşa basılmış söz. Geri alınınca tek bir bilinen söz çıkıyorsa odur.
const YAN = { a: "qwsz", b: "vngh", c: "xvdflo", d: "sferxc", e: "wrds", f: "dgrtcv", g: "fhtyvbpsiu", h: "gjyubn", i: "uokjsg", j: "hkuinm", k: "jliom", l: "kopsc", m: "nojk", n: "bmhj", o: "iplkmc", p: "ogsl", r: "etfd", s: "adwezxlipg", t: "rygf", u: "yijhgs", v: "cbfg", y: "tuhg", z: "asx" };
const GUNLUK = "içinden içinde içine üstünden üstünde altından altında yanından yanında arkasından arkasında önünden önünde ortadan yukarıdan yukarıda aşağıda küfür hüzünlü kaliteli kalitesiz birincisini ikincisini üçüncüsünü yükleyebiliyom yapabiliyom ışık ışıklar karanlık hatırlat oynuyo ediyo teşekkürler sondakini haftalık diyosun giriyo sessize sıfırla kaçıncı saattir durumu durumunu detaylı idare bakmıyo yetiştir biçim hiçbi aksilik neyle uğraşıyosun çekici hesabımı bırak düğme düğmeler garip fonda alttaki yerini yerine nolmuştu akıcı zayıf ordamısın duygular duygusuz naptın benden dönünce dediğimi dediklerimi hatırlıyo samimi emoji botun botta söndür hoşuma erkene hangisiydi zamana heyecanlı diyodun hüzünlü sıfır facebook hesabı yavaşsın sayfa yetişir temalı bişeyler tatil aferin salak kişi takip hashtag dislike öğrendin tamir nasıldı dörtlük kalsın rakip rakiplere güncelle bugünkü dünkü yarınki akşamki sabahki";
const SOZLUK = birKez(() => new Map([...new Set([GUNLUK, ...DEFTER.map(([l]) => l), ...BILGI.map(([l]) => l)].join(" ").toLocaleLowerCase("tr").split(/[\s|]+/))].filter((w) => w.length > 4).map((w) => [sadele(w), w]).filter(([w]) => /^[a-z]+$/.test(w)))); // sade yazısı → Türkçe harflisi
const ISKELET = birKez(() => [...SOZLUK()].reduce((t, [s, w]) => ((k) => t.set(k, [...(t.get(k) || []), w]))(s.replace(/[aeiou]/g, "")), new Map()));
// Çekimin sonu da düzgün olmalı: "kaliteli" sözü "kaltieli" (kaltı...) sayılıp bozulmasın.
const SONU = /(?:[dt][iu]|m[iu]s|yor?|[ae]n|c[ae]|c[iu]|m[ae]z)(?:[iu]?[mnkz]|s[iu]n|[sn]?[iu]n?[iu]z|l[ae]r|[dt][iu])?$/;
const tek = (s) => ((k) => (k === null ? SOZLUK().has(s) : !/\.[oxg]$/.test(k) || SONU.test(s)))(kavram(s));
const taninir = (s) => !/[^aeiou ]{4}/.test(s) && (s.includes(" ") ? s.split(" ").every((y) => y.length > 2 && kavram(y) && tek(y)) : tek(s));
const yerler = (s, f) => Array.from(s, (h, i) => f(h, i) || []).flat();
// Her adım, sade yazıda bulduğu düzeltmeyi işlev olarak verir: aynı düzeltme Türkçe harfli hâline de uygulanır.
const DUZELTME = [
  (s) => yerler(s, (h, i) => h === s[i + 1] && ((m) => m.slice(0, i) + m.slice(i + 1))),
  (s) => yerler(s, (h, i) => i < s.length - 1 && h !== s[i + 1] && ((m) => m.slice(0, i) + m[i + 1] + m[i] + m.slice(i + 2))),
  (s) => (s.length < 7 ? [] : yerler(s, (_, i) => i > 2 && i < s.length - 2 && ((m) => `${m.slice(0, i)} ${m.slice(i)}`))),
  (s) => yerler(s, (_, i) => i && [...(/[aeiou]/.test(s[i - 1] + s[i]) ? "m" : "aeioum")].map((u) => (m) => m.slice(0, i) + u + m.slice(i))), // yan yana iki ünlü olmaz; m: "bitedi" bitti değil bitmedi de olabilir, iki anlam çıkınca dokunulmaz
  (s) => (/[aeiou]/.test(s) ? [] : (ISKELET().get(s) || []).filter((w) => sade(w)[0] === s[0]).map((w) => () => w)), // "dzlmmş"
  (s) => ((l) => l.filter(([w]) => l.every(([y]) => y.startsWith(w))).map(([, w]) => () => w))([...SOZLUK()].filter(([w]) => w.startsWith(s))), // "günay", "teşekk": devamı tek olan yarım söz
  (s) => yerler(s, (h, i) => i && ["", ...(YAN[h] || "")].map((y) => (m) => m.slice(0, i) + y + m.slice(i + 1))),
];
const SAGLAM = 2; // buraya dek olan adımlar tahmin sayılmaz
const duzeltilen = new Map();
/** Yanlış yazılmış sözün düzeltmesi: { duzelt: işlev, n: adımı } ya da null. Bilinen ve gerçek söze dokunulmaz. Aynı mesajda birkaç kez sorulur, bir kez aranır. */
export function yazimi(s) {
  if (!duzeltilen.has(s)) {
    if (duzeltilen.size > 500) duzeltilen.clear();
    duzeltilen.set(s, yaziminiBul(s));
  }
  return duzeltilen.get(s);
}
function yaziminiBul(s) {
  if (s.length < (/^[^aeiou]{3}|^[^aeiou]+$/.test(s) ? 3 : /^[^aeiou]{2}|([^aeiou])\1$/.test(s) ? 4 : 5) || !/^[a-z]+$/.test(s) || kavram(s) !== null || SOZLUK().has(s) || GERCEK().has(s)) return null;
  for (const [n, f] of DUZELTME.entries()) {
    const l = f(s).map((duzelt) => ({ duzelt, n, yeni: sade(duzelt(s)) })).filter((x, i, t) => taninir(x.yeni) && t.findIndex((y) => y.yeni === x.yeni) === i);
    if (l.length) return new Set(l.map((x) => (x.yeni.includes(" ") ? x.yeni : kavram(x.yeni) ?? x.yeni))).size === 1 ? l.find((x) => SOZLUK().has(x.yeni)) || l.find((x) => !/a[^aeiou]+e|e[^aeiou]+a/.test(x.yeni)) || l[0] : null; // "beğenmdim": beğenmadim değil beğenmedim
  }
  return null;
}
const EN_COK_HATA = 2; // üç yabancı sözü olan cümle emir değil sohbettir, düzeltilmez; düzeltmek işlemci hakkından yer
/** Yazım hatası düzeltilmiş cümle: { yazi, zayif } ya da null. zayif: harf tahmin edildi, ayar değiştiren iş sorulmadan yapılmaz. */
export function duzgunYaz(metin) {
  const sozler = String(metin).trim().split(/\s+/);
  if (sozler.length > 8) return null;
  const hatali = sozler.map((s) => sade(s)).map((s) => s.length > 2 && !s.includes(" ") && kavram(s) === null && !SOZLUK().has(s));
  if (!hatali.some(Boolean) || hatali.filter(Boolean).length > EN_COK_HATA) return null;
  const l = sozler.map((s, i) => hatali[i] && /^\p{L}+$/u.test(s) && ((y) => (y && (y.n <= SAGLAM || !yaziyiAc(s)) ? y : null))(yazimi(sade(s)))); // söz defterinin açtığı kısaltma tahminden sağlamdır
  // "kartal" tek başına "kartla" değildir: harfi tahmin edilen söz, yanında bilinen bir söz varsa düzeltilir.
  if (l.some((x) => x && x.n > SAGLAM) && (l.filter(Boolean).length > 1 || !sozler.some((s, i) => !l[i] && kavram(sade(s))))) return null;
  return l.some(Boolean) ? { yazi: sozler.map((s, i) => (l[i] ? l[i].duzelt(s.toLocaleLowerCase("tr")) : s)).join(" "), zayif: l.some((x) => x && x.n > SAGLAM) } : null;
}
/** Yazının kavramları: { l: bilinenler, acikta: kavramı olmayan söz sayısı, tahmin: yarım sözden çıkarılan sayısı, x: sade yazı }. */
export function kavramlar(metin) {
  // Yalnız tanınmayan söz açılır: "izlenmiyoruz" bilinen "izlenme"ye benzetilip anlamı ters dönmesin.
  const acik = sade(metin).replace(/(^| )sn(?= vi?de?[iy]?o)/, "$1son").replace(/(^| )dei(?=[slt])/g, "$1degi").split(" ").map((s) => (kavram(s) === null ? sade(yaziyiAc(s) || s) : s)).join(" ");
  const x = BIRLIK().reduce((t, [k, y]) => t.replace(k, y), acik).replace(/\s+/g, " ").trim();
  const l = [];
  const sozler = x.split(" ");
  let acikta = 0, tahmin = Number(/(?:^| )(?:muzik|altyazi)s[iu]z/.test(acik));
  for (const s of sozler) {
    let k = kavram(s);
    if (k === null && sozler.length <= 5 && (k = yarimi(s) || null)) tahmin++;
    if (k === null) acikta++;
    else if (k) l.push(...k.split(" "));
  }
  return { l: [...new Set(l)], acikta, tahmin, x };
}

// "akşam 6" 18, "gece 11" 23, "gece 3" 3, "gece 12" 0: gece altıya dek sabaha karşıdır.
const gunSaati = (x) => ((n) => String(/(?:^| )gece/.test(x) ? (n === 12 ? 0 : n > 6 && n < 12 ? n + 12 : n) : n < 12 && /(?:^| )aksam/.test(x) ? n + 12 : n))(Number(saatli(x)));
const SAYILAR = ["iki", "uc", "dort", "bes", "alti", "yedi", "sekiz", "dokuz", "on"];
const saatli = (x) => x.match(/(?:^| )(\d{1,2})(?= |$)/g)?.at(-1)?.trim() || String(SAYILAR.indexOf(x.match(/(?:^| )(iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on)(?:[dt]e|da)?(?= |$)/)?.[1]) + 2 || "").replace(/^1$/, "");
const YUZDE = /(?:^| )(?:yuz|goz|kafa|dudak|dudag|agiz|agz|sac)/;
/**
 * [düğmede yazan, botun tek başına anladığı düz söz, birlikte geçmesi gerekenler, geçebilecekler, sor: kesin olsa da düğmeyle sorulur].
 * "A|B" ikisinden biri. "YUKLE.x" yalnız o çekim, "YUKLE" her çekim. Düz söz işlev de olabilir: yazıdaki sayıyı taşır.
 */
const NIYET = birKez(() => [
  ["🎬 Son video ne durumda", "son video ne durumda", "YUKLE.n|YAYIN BIT.o MI", "VIDEO SON"],
  ["📋 Sırada hangi videolar var", "sırada ne var", "KUYRUK GOSTER.e", "VIDEO SONRAKI", { uy: (x) => /siradaki/.test(x) }],
  ["🖼 Kapaktaki kare", "kapak karesi", "KAPAK KISI|ERKEK|KADIN|UZUV KOY.n|OL.n|YAP.n|AT.n", "HEP VIDEO", { hepsi: true }],
  ["🚀 Son videoyu yayınla", "son videoyu herkese aç", "HEPSI GOR.e|IZLE.e", "VIDEO SON", { uy: (x) => /herkes/.test(x) }],
  ["📅 Bugün kaç video çıktı", "bugün kaç video yüklendi", "BUGUN NEKADAR OL.o", "VIDEO", { uy: (x) => /(?:^| )kac /.test(x) }],
  ["⏰ Bugün kaç video daha var", "bugün kaç video daha çıkacak", "BUGUN NEKADAR CIK.h|CIK.g|GEL.h|GEL.g|YAP.h|YAP.g|BIT.h|YUKLE.g|YAYINLA.g", "VIDEO BASKA"],
  ["⏰ Bugün kaç video daha var", "bugün kaç video daha çıkacak", "BUGUN YAYIN|VIDEO YOK|VAR MI", "VIDEO BASKA"],
  ["🏅 Kanal nasıl gidiyor", "karne", "KANAL NEOLDU", "VIDEO"],
  ["🏆 En çok izlenen video", "en çok izlenen hangisi", "GUZEL HANGI", "VIDEO GIT.o TUT.o", { uy: (x) => /(?:^| )iyi(?:si)? /.test(x) }],
  ["📉 En az izlenen video", "en az izlenen hangisi", "KOTU HANGI", "VIDEO GIT.o", { uy: (x) => /(?:^| )kotu(?:su)? /.test(x) }],
  ["🎙 Konuşma hızı", "konuşma hızı", "SOYLE.e|OKU.e|KONUS.e YAVAS|HIZLI", "ANLATAN SES HEP VIDEO", { uy: (x) => /s[iu]n(?:lar)?(?= |$)/.test(x) }],
  ["🎼 Müzik ayarı", "müzik ayarı", "MUZIK KOTU|GUZEL OL.e", "HEP VIDEO", { hepsi: true }],
  ["⏱ Videonun süresini seç", "videolar çok kısa", "DAKIKA KISA|UZUN", "SAYI VIDEO HEP SURE OL.o", { hepsi: true }],
  ["⏱ En fazla kaç saniye olur", "süre sınırı", "DAKIKA YAP.e|YAP.k|OL.e|OL.k", "SAYI VIDEO HEP SURE BU BASKA", { uy: (x) => /(?:dakika|dakka)li[kg]/.test(x) && !/yarim/.test(x) }],
  ["💸 Bugün ne harcadık", "bugün ne harcadık", "GUNDE|BUGUN MASRAF|HARCA.o NE|NEKADAR|NEOLDU", "PARA DOLAR"],
  ["🕗 Gece yarısı yayınla", "gece yarısı yayınla", "GECEYARISI KUR.e|AT.e|KOY.e|AL.e|YAYINLA.e|YUKLE.e|CIK.e", "VIDEO SON"],
  ["📒 Yapamadıklarım", "neyi yapamıyorsun", "NE YAP.x", "", { uy: (x) => /neyi .*iyo(?:n|sun|rsun)(?= |$)/.test(x) }],
  ["💬 Sor, dinliyorum", "soru soracağım", "SOR.g", "BU"],
  ["⏳ Video nerede kaldı", "video bitti mi", "ACELE", "VIDEO"],
  ["👤 Kişi ya da hayvan başkasına dönüşüyor", "kişinin yüzü değişiyor", "DONUSUM", "VIDEO SON SAHNE", { sor: true }],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "IMKANSIZ", "VIDEO SON SAHNE UZUV", { sor: true }],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "KOTU YURU.o", "KISI KADIN ERKEK VIDEO SON", { sor: true }], ["🔊 Ses kesiliyor", "ses kesiliyor", "SES DURDUR.o|TAKIL.o|KOPTU.o", "VIDEO SON KONUS.o ANLATAN", { sor: true }], ["🎵 Müziği kıs", "müziği kıs", "MUZIK KAPLA.o ANLATAN", "SES VIDEO SON", { hepsi: true }],
  ["✏️ Altyazıdaki yanlışı düzelt", "altyazı yanlış yazıyo", "ALTYAZI YARIM|DURDUR.o", "YARIM DURDUR.o VIDEO SON KAL.o"], ["💸 Bu hafta ne harcadık", "bu hafta ne harcadık", "HARCA.o HAFTA", "NEKADAR NE PARA BU DOLAR"], ["⏱ Videolar kaç saniye", "videolar kaç saniye", "NEKADAR DAKIKA VIDEO", "OL.o CIK.o", { uy: (x) => /videolar/.test(x) }],
  ["🪄 Yeni video yap", "yeni video yap", "KUYRUK KOY.e BASKA", "VIDEO", { sor: true, uy: (x) => /kuyruga/.test(x) }], ["💡 Başka konu öner", "bana konu öner", "KONU BEGEN.x BUL.e|ONER.e|SOYLE.e", "BU BASKA"], ["👤 Yüzü ya da kıyafeti değişiyor", "kişinin yüzü değişiyor", "UZUV BASKA SAHNE", "KISI KADIN ERKEK SON VIDEO OL.o"],
  ["🚀 Son videoyu yayınla", "son videoyu yayınla", "YAYINLA.e BU", "HEP VIDEO SON", { sor: true }],
  ["🎨 Tarz seç", "tarzları göster", "TARZLAR", "VIDEO NE VAR MI"],
  ["🔔 Bitince haber ver", "bitince haber ver", "BITINCE", "VIDEO IS URETIM YUKLE.e"],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "GORUNTU|SAHNE TAKIL.o", "VIDEO SON KAL.o"],
  ["🔎 Son videoda kusur var mı", "son videoda kusur var mı", "SON|VIDEO NASIL OL.o SENCE", "SON VIDEO"],
  ["🎬 Son video ne durumda", "son video ne durumda", "YUKLE.o|YAYINLA.o MI BASKA", "VIDEO SON YOUTUBE KANAL"],
  ["🔊 Ses kısık geliyor", "son videoda ses çok kısık", "SES AC.e|ARTIR.e", "VIDEO SON", { uy: (x) => /(?:^| )sesi(?:ni)? /.test(x) }],
  ["👩 Hep kadın okusun", "anlatıcı hep kadın olsun", "KADIN SOYLE.e|KONUS.e", "HEP VIDEO SES ANLATAN", { hepsi: true, sor: true }], ["👨 Hep erkek okusun", "anlatıcı hep erkek olsun", "ERKEK SOYLE.e|KONUS.e", "HEP VIDEO SES ANLATAN", { hepsi: true, sor: true }],
  ["🔁 Dünkü gibi bir tane", "aynısını yap", "DUN BASKA VIDEO", "YAP.e AT.e", { sor: true, uy: (x) => / gibi /.test(x) }], ["🪄 Yeni video yap", "yeni video yap", "DUN BASKA VIDEO", "YAP.e AT.e", { sor: true, uy: (x) => / gibi /.test(x) }],
  ["✏️ Altyazıdaki yanlışı düzelt", "altyazı yanlış yazıyo", "ALTYAZI YANLIS|HATA|GEC", "VAR VIDEO SON GEL.o KAL.o YAZ.o OL.o YAP.o CIK.o SES"],
  ["🗣 Okunuşu düzelt", "okunuşu düzelt", "OKUNUS KOTU|YANLIS|HATA", "ANLATAN SES VIDEO VAR BU"],
  ["😕 Yanlış yaptın", "berbatsın", "HATA YAP.o", "AYNI TEKRAR HEP", { uy: (x) => /(?:sin|sun|din|dun)$/.test(x), sohbet: true }],
  ["🎙 Anlatıcının sesini seç", "anlatıcının sesini değiştir", "SES KADIN ERKEK", "ANLATAN OL.o CIK.o GEL.o BU", { hepsi: true }],
  ["🗑 Videoyu seç, sil", "kanalı göster", "SON SAYI VIDEO SIL.e", "", { uy: (x) => /(?:^| )son (?:\d+|iki|uc|dort|bes) video/.test(x) }],
  ["📅 Bugün yayınlama", "bugün yayınlama", "BUGUN ARAVER", "KAPAT.e", { sor: true }], ["📅 Yarın yayınlama", "yarın yayınlama", "YARIN ARAVER", "KAPAT.e", { sor: true }],
  ["🌍 Başka dile çevir", "çeviri", "DIL YAYINLA|YAP.e|AT.e|CIK.e|OL.e|KOY.e", "VIDEO HEP ALTYAZI BASLIK"],
  ["🖼 Kapağı değiştir", "kapağı değiştir", "KAPAK ALTYAZI OKU.x|GOR.x|KUCUK|BUYUK|YANLIS", "VIDEO SON"],
  ["🤫 Az mesaj at", "beni rahatsız etme", "SUS VAKIT", "", {}],
  ["📋 Sırada hangi videolar var", "sırada ne var", "HANGI|NELER CIK.o|YAYINLA.o|GEL.o|AT.o VAKIT|YARIN|BUGUN", "VIDEO SAAT SONRAKI", { uy: (x) => /(?:iyo|uyo)r?[a-z]*(?= |$)/.test(x) && !/(?:dun|sabah)(?= |$)/.test(x) }],
  ["⏳ Video nerede kaldı", "video nerede kaldı", "NEREDE TAKIL.o|KAL.o", "VIDEO IS URETIM SON BUGUN", { uy: (x) => !/kaldik|kalmistik/.test(x) }],
  [(x) => `🗓 Her gün saat ${gunSaati(x)}:00 yayını`, (x) => `her gün saat ${gunSaati(x)} da yayınla`, "VAKIT SAYI HEP OL.e|AT.e|YAYINLA.e|CIK.e|YUKLE.e|GIT.e", "SAAT VIDEO", { sor: true, hepsi: true, uy: (x) => !/gunde|tane|video(?:dan|yu)? (?:at|yap)/.test(x) }],
  ["💸 Bu ay ne harcadık", "bu ay ne harcadık", "MASRAF NEOLDU|NASIL|NEKADAR|NE", "AY VAR OL.o"],
  [(x) => (/ucgun/.test(x) ? "✈️ Üç günde bir video" : "✈️ İki günde bir video"), (x) => (/ucgun/.test(x) ? "3 günde bir video yap" : "2 günde bir video yap"), "GUNASIRI", "AT.e YAP.e YAYINLA.e YUKLE.e OL.e CIK.e YETER VIDEO HEP OTOPILOT ISTE.o", { hepsi: true }],
  ["✈️ Otopilotu kapat", "otopilotu kapat", "ARAVER", "CIK.o GIT.o DURDUR.e KAPAT.e HEPSI VIDEO BUGUN YARIN HAFTA GUN SAYI VAKIT AL.e KOY.e OTOPILOT", { sor: true }],
  ["🤫 Az mesaj at", "beni rahatsız etme", "SIK AT.n|GONDER.n|YAZ.n", "BILDIRIM HEP", { sor: true }],
  ["✈️ Günlük video sayısı", "/otopilot", "SIK AT.n|YAYINLA.n|YUKLE.n|YAP.n", "VIDEO HEP", { sor: true, hepsi: true }],
  ["⏳ Video nerede kaldı", "video nerede kaldı", "GEC KAL.o", "VIDEO BUGUN BU NEDEN SON"],
  ["📋 Kuyruğu aç", "kuyruğu göster", "KUYRUK CIK.h|CIKAR.e|SIL.e|AL.e", "VIDEO IS BU", { uy: (x) => /siradan|kuyruktan/.test(x) }],
  ["💡 Konu öner", "bana konu öner", "KONU SEC.e", "VIDEO", { sor: true }],
  ["🪄 Yeni video yap", "yeni video yap", "KONU SEC.e", "VIDEO", { sor: true }],
  ["💡 Konu öner", "bana konu öner", "BUL.e|ONER.e GUZEL|BASKA|VIDEO", "GUZEL BASKA VIDEO"],
  ["💡 Başka konu öner", "bana konu öner", "AYNI|BENZER ISTE.x|OL.n|YAP.n|AT.n", "DUN SON VIDEO KONU HEP GUN", { sor: true }],
  ["🪄 Başka video yap", "yeni video yap", "AYNI|BENZER ISTE.x|OL.n|YAP.n|AT.n", "DUN SON VIDEO KONU HEP GUN", { sor: true }],
  ["🎙 Anlatıcının sesini seç", "anlatıcının sesini değiştir", "SES|ANLATAN TON", "ERKEK KADIN OL.e YAP.e ISTE.o BASKA ANLATAN SES GUZEL", { hepsi: true }],
  ["🎙 Anlatıcının sesini seç", "anlatıcının sesini değiştir", "ANLATAN DEGISTIR.e|BASKA|KOTU|BEGEN.x", "ERKEK KADIN KISI SES OL.e YAP.e", { hepsi: true }],
  ["🔤 Altyazının stili ve boyu", "altyazı büyük olsun", "ALTYAZI HIZLI|YAVAS|RENKLI", "VIDEO GEC.o GIT.o CIK.o OL.e OL.o YAP.e HEP FONT GOR.o", { hepsi: true }],
  ["🙂 Yüz bozuk", "yüzü bozuk çıkmış", "UZUV YOK|NEREDE", "KISI KADIN ERKEK SON VIDEO", { uy: (x) => /(?:^| )(?:yuzu|gozu|gozleri|agzi|kafasi|saci)(?= |$)/.test(x), sor: true }],
  ["✋ El, kol ya da bacak bozuk", "eli bozuk çıkmış", "UZUV YOK|NEREDE|HATA", "KISI KADIN ERKEK SON VIDEO VAR", { uy: (x) => /(?:^| )(?:eli|elleri|kolu|kollari|bacagi|bacaklari|parmagi|parmaklari|ayagi|ayaklari)(?= |$)/.test(x), sor: true }],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "GORUNTU YOK|GIT.o|GEL.x|BOZUL.o", "SES VAR VIDEO SON"],
  ["🖼 Kapağı değiştir", "kapağı değiştir", "KAPAK KOY.x|YOK|BOSA", "VIDEO SON NEDEN VAR"],
  ["🏅 Karneye bak", "karne", "IZLENME|BEGENI|ABONE KOPTU.o|GEL.x|AZALT.o|YOK|ART.x", "VIDEO NEDEN HAFTA BUGUN SON", { sor: true }],
  ["💡 Yeni başlık öner", "yeni başlık öner", "IZLENME|BEGENI KOPTU.o|GEL.x|AZALT.o|YOK|ART.x", "VIDEO NEDEN HAFTA BUGUN SON", { sor: true }],
  ["🖥 Pod açık mı", "pod açık mı", "POD ACIK TEKRAR", "MI NEDEN"],
  ["🤫 Az mesaj at", "beni rahatsız etme", "BILDIRIM UZUN|YUKSEK", "HEP", { uy: (x) => !/uzun/.test(x) }],
  ["🔤 Altyazının stili ve boyu", "altyazı büyük olsun", "ALTYAZI KONUM|KAY.o", "KONUM AL.e KOY.e OL.e YAP.e CIK.e GEL.e GUZEL VIDEO HEP", { hepsi: true }],
  ["✏️ Son videonun başlığını değiştir", "son videonun başlığını değiştir", "BASLIK GUZEL YAP.e|OL.e|KOY.e", "VIDEO SON"],
  ["👁 Son video tuttu mu", "son video kaç izlendi", "SON TUT.o|BEGEN.o MI", "AT.o YUKLE.o YAYINLA.o VIDEO"],
  ["📋 Sırada hangi videolar var", "sırada ne var", "NEKADAR BEKLE.o", "VIDEO"],
  ["📅 Bugün kaç video çıktı", "bugün kaç video yüklendi", "BUGUN IS TAMAM|BIT.o|HAZIR MI", "VIDEO"],
  ["👁 Dünkü video kaç izlendi", "dünkü video kaç izlendi", "DUN NASIL", "GIT.o OL.o TUT.o VIDEO", { uy: (x) => /dunk|video/.test(x) }],
  ["👁 Son video tuttu mu", "son video kaç izlendi", "SON|VIDEO NASIL GIT.o|TUT.o", "SON VIDEO AT.o YUKLE.o YAYINLA.o"],
  ["📅 Bugün ne yaptım", "bugün ne yaptın", "BUGUN NE YAP.o", "IS"],
  ["🗞 Raporu kapat", "raporu kapat", "RAPOR AT.n|GONDER.n|GEL.n|ISTE.x", "HEP GUNDE", { hepsi: true, sor: true }],
  ["📊 Dün nasıl geçti", "dün nasıl geçti", "DUN NASIL", "GIT.o GEC.o", { uy: (x) => !/dunk|video/.test(x) }],
  ["🗓 Yayın takvimi", "takvimi göster", "VAKIT|HAFTASONU KOY.n|AT.n|YAYINLA.n|YUKLE.n", "VIDEO HEP", { uy: (x) => !/ bana | mesaj/.test(` ${x} `) }],
  ["✈️ Otopilotu kapat", "otopilotu kapat", "ELLE YAP.e|AT.e|YUKLE.e|OL.e|YAYINLA.e", "HEP VIDEO", { sor: true, hepsi: true }],
  ["🤚 Yayınlamadan önce bana sor", "yayınlamadan önce bana sor", "ELLE YAP.e|AT.e|YUKLE.e|OL.e|YAYINLA.e", "HEP VIDEO", { sor: true, hepsi: true }],
  ["🗓 Yayın takvimi", "takvimi göster", "YARIN|VAKIT SIL.e|DURDUR.e", "VIDEO YAYIN"],
  ["🕗 Yayın saatini değiştir", "takvimi göster", "SAAT DEGISTIR.e", ""],
  ["📋 Kuyruğu aç", "kuyruğu göster", "KUYRUK ATLA", "VIDEO IS"],
  ["🔭 İlham kanalları", "/ilham", "RAKIP", "NE YAP.o VIDEO KANAL NASIL AT.o IZLE.e GOSTER.e NEOLDU"],
  ["🪄 Yeni video yap", "yeni video yap", "BENZER YAP.e|VIDEO|OL.e", "SON VIDEO BU", { sor: true }],
  ["🔁 Son videoyu yeniden üret", "aynısını yap", "BENZER YAP.e|VIDEO|OL.e", "SON VIDEO BU", { sor: true }],
  ["📋 Sırada hangi videolar var", "sırada ne var", "BUGUN NEOLUR|NE", "VIDEO", { uy: (x) => /bugunk/.test(x) }],
  ["🗑 Videoyu seç, sil", "kanalı göster", "HAFTA|DUN|AY SIL.e", "VIDEO GEC.o AT.o YUKLE.o YAYINLA.o CIK.o GECMIS"],
  ["📺 Dizi ekranı", "dizi", "DEVAM YAP.e|YAZ.e|GEL.e", "", { uy: (x) => /devami/.test(x), sor: true, ust: true }],
  // Tek başına söylenen ad
  ["❤️ Son video kaç beğeni aldı", "son video kaç beğeni aldı", "BEGEN.e|BEGEN.o NEKADAR", "VIDEO SON AL.o GEL.o", { uy: (x) => !/toplam/.test(x) }],
  ["✈️ Günde kaç video yapıyorum", "otopilot açık mı", "GUNDE NEKADAR VIDEO", "YAP.o AT.o YAYINLA.o YUKLE.o CIK.o", { uy: (x) => /iyo|video$/.test(x) }],
  ["📊 Bu hafta nasıl geçti", "bu hafta nasıl geçti", "HAFTA NASIL", "GEC.o VIDEO", { uy: (x) => !/gecen|haftaya/.test(x) }],
  ["📊 Geçen hafta nasıl geçti", "geçen hafta nasıl geçti", "HAFTA NASIL", "GEC.o VIDEO VAKIT GECMIS", { uy: (x) => /gecen/.test(x) }],
  ["⏰ Sıradaki video ne zaman", "sonraki video ne zaman", "VAKIT NEZAMAN", "VIDEO CIK AT YAYINLA YUKLE GEL"],
  ["📋 Sırada hangi videolar var", "sırada ne var", "KUYRUK", "SONRAKI", { uy: (x) => !/siradan| (?:sen|ben|biz|siz)de/.test(x) }],
  ["📋 Sırada hangi videolar var", "sırada ne var", "VAKIT", "VIDEO", { uy: (x) => /ki(?= video|$)/.test(x) }],
  ["🎬 Son video ne durumda", "son video ne durumda", "YUKLE.o|YAYINLA.o", "VIDEO SON"],
  ["💰 Bakiyem ne kadar", "bakiyem ne kadar", "PARA", "", { uy: (x) => !/lazim|gerek/.test(x) }],
  ["📺 Kaliteyi seç", "videoların kalitesi düşük", "KALITE", "VIDEO YAP.e OL.e", { hepsi: true }],
  ["🖥 Pod açık mı", "pod açık mı", "POD", "", { uy: (x) => !/ ne|l[ae]r/.test(x) }],
  ["🖥 Podlar", "podları göster", "POD", "", { uy: (x) => /^(?:pod|makine|sunucu)l[ae]r$/.test(x) }],
  ["💰 Bakiyem ne kadar", "bakiyem ne kadar", "PARA KAL", "NEKADAR NE MI"],
  ["📅 Bugün kaç video çıktı", "bugün kaç video yüklendi", "BUGUN NEKADAR", "VIDEO"],
  ["⏰ Sıradaki video ne zaman", "sonraki video ne zaman", "NEZAMAN CIK|AT|YAYINLA|YUKLE|GEL", "VIDEO BASKA"],
  ["🗑 Kuyruğu boşalt", "kuyruğu boşalt", "KUYRUK BOSALT.e|SIL.e", "HEPSI", { uy: (x) => !/(?:^| )(?:sunu|bunu|onu|birini|son|ilk)(?= |$)|siradaki(?:ni)? |siradan|kuyruktan|kuyruktaki /.test(x) }],
  ["🆕 Yenilikler", "yenilikler", "YENILIK", "NE NELER VAR GEL.o OL.o MI BASKA SON"],
  ["🤫 Az mesaj at", "beni rahatsız etme", "SUS", "", { sor: true }],
  ["🔁 Son videoyu yeniden üret", "aynısını yap", "AYNI", "VIDEO SON", { sor: true }],
  ["↩️ Son ayarı geri al", "geri al", "YANLIS OL.o|YAP.o", "", { sor: true }],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "YANLIS|KOTU|HATA OL.o|YAP.o|BU", "VIDEO SON BU", { sor: true }],
  ["⏱ Videonun süresini seç", "videolar çok kısa", "KISA|UZUN|SURE OL.e|AYAR", "VIDEO HEP", { hepsi: true }],
  ["💡 Konu öner", "bana konu öner", "KONU", "", { uy: (x) => /^(?:fikir|konu|oneri)$/.test(x) }],
  ["🪄 Yeni video yap", "yeni video yap", "BASKA VIDEO", "KOY.e YAP.e OL.e", { sor: true }],
  ["📲 TikTok ya da Instagram'a gönder", "instagrama da at", "TIKTOK|INSTAGRAM", "VIDEO", { sor: true }],
  ["🔑 TikTok'u bağla", "tiktok bağla", "TIKTOK", "", { sor: true }],
  ["🔑 Instagram'ı bağla", "instagram bağla", "INSTAGRAM", "", { sor: true }],
  ["🔧 Ne düzelttin", "kaç hata düzelttin", "DUZELT.o", "HATA", { ust: true, uy: (x) => /^(?:hata |sorun )?duzeldi$/.test(x) }],
  ["👄 Ağız sese uymuyor", "ağız sesle uyuşmuyor", "SES GEC|KAY.o", "VIDEO SON GEL.o KAL.o"],
  // Durum
  ["🎬 Son video ne durumda", "son video ne durumda", "VIDEO NEOLDU|NASIL", "SON BUGUN MI VAR KAL.o OL.o CIK.o AT.o"],
  ["🔎 Son videoda kusur var mı", "son videoda kusur var mı", "VIDEO HATA MI|HANGI", "SON VAR"],
  ["🎬 Video bitti mi", "video bitti mi", "HAZIR|BIT.o|CIK.o|YAP.o|GEL.o MI", "VIDEO SON BUGUN KUYRUK URETIM BASKA"],
  ["📊 Son durum ne", "ne oldu", "NEOLDU", "URETIM IS KUYRUK"],
  ["⏰ Sıradaki video ne zaman", "sonraki video ne zaman", "VAKIT|BUGUN CIK.h|GEL.h|YAYINLA.h|CIK.g|GEL.g MI", "VIDEO BUGUN VAKIT"],
  ["⏳ Video nerede kaldı", "video nerede kaldı", "TAKIL.o|BEKLE.o|GEL.x|CIK.x|BIT.x", "VIDEO SON BUGUN MI NEDEN URETIM KUYRUK KAL.o"],
  ["✅ Oldu mu", "video bitti mi", "OL.o MI", ""],
  ["⏳ Video nerede kaldı", "video nerede kaldı", "NEREDE VIDEO|KAL.o", "VIDEO SON BUGUN KAL.o", { uy: (x) => !/kaldik|kalmistik/.test(x) }],
  ["📅 Bugün kaç video çıktı", "bugün kaç video yüklendi", "VIDEO|BUGUN NEKADAR AT.o|YUKLE.o|YAYINLA.o|CIK.o|YAP.o|BIT.o", "BUGUN SON"],
  [(x) => (/(?:^| )yar/.test(x) ? "📅 Yarın yayınlama" : "📅 Bugün yayınlama"), (x) => (/(?:^| )yar/.test(x) ? "yarın yayınlama" : "bugün yayınlama"), "YARIN|BUGUN AT.n|YAYINLA.n|YUKLE.n|YAP.n|CIK.n", "VIDEO"],
  ["🧮 Bu parayla kaç video çıkar", "bu parayla kaç video çıkar", "PARA KAL.o VIDEO NEKADAR", "DOLAR"],
  ["💸 Bu ay ne harcadık", "bu ay ne harcadık", "AY NEKADAR PARA|DOLAR", "HARCA.o GIT.o"],
  ["🧮 Bu parayla kaç video çıkar", "para yeter mi", "PARA YETER", "MI AY VIDEO NEKADAR HAFTA", { ust: true }],
  ["🏅 Karneye bak", "karne", "NEDEN IZLE.x|TUT.x", "VIDEO KIM", { sor: true, yedek: true }],
  ["💡 Yeni başlık öner", "yeni başlık öner", "NEDEN IZLE.x|TUT.x", "VIDEO KIM", { sor: true, yedek: true }],
  ["📅 Bugün kaç video çıktı", "bugün kaç video yüklendi", "SAAT|VAKIT CIK.o|AT.o|YUKLE.o|YAYINLA.o MI", "SAYI VIDEO BUGUN"],
  ["📤 Neden yüklenmedi", "niye yüklenmedi", "YUKLE.x|YAYINLA.x|KOPTU.x", "VIDEO SON BUGUN NEDEN MI YOUTUBE"],
  ["📤 Neden yüklenmedi", "niye yüklenmedi", "YUKLE.n|YUKLE.o|YAYINLA.o BASARISIZ|TAKIL.o|HATA", "VIDEO SON MI OL.o NEDEN YOUTUBE VAR"],
  ["⏰ Sıradaki video ne zaman", "sonraki video ne zaman", "SONRAKI|KUYRUK|YAYIN NEZAMAN", "VIDEO CIK GEL YAYINLA AT BASLAT YAP YUKLE"],
  ["📋 Sırada hangi videolar var", "sırada ne var", "KONU|VIDEO|KUYRUK BELLI|HANGI|NEOLUR|CIK.g|GEL.g|YAYINLA.g|AT.g", "YARIN BUGUN SAAT SAYI VAKIT KONU VIDEO MI SONRAKI KUYRUK VAR"],
  ["📋 Sıradaki videonun konusu", "sırada ne var", "VIDEO|VAKIT|BUGUN KONU NE|HANGI|NEOLUR", "VIDEO VAKIT BUGUN", { uy: (x) => /konusu/.test(x) }],
  ["📋 Kuyrukta kaç video var", "sırada ne var", "KUYRUK NEKADAR|VAR|BEKLE.o", "VIDEO MI KAL.o"],
  ["🗓 Yarın ne çıkacak", "yarın hangi video çıkacak", "YARIN HANGI|BELLI|VAR|HAZIR|CIK.g|YAYINLA.g|AT.g|YUKLE.g|GEL.g|NEOLUR|KONU|NEZAMAN", "VIDEO MI KONU VAR CIK.g YAYINLA.g HANGI SAAT"],
  ["📅 Bugün ne yüklendi", "bugün kaç video yüklendi", "BUGUN YUKLE.o|AT.o|YAYINLA.o|CIK.o", "VIDEO NE HANGI NELER VAR"],
  ["📺 Kanaldaki videolar", "kanalı göster", "YUKLE.o|YAYINLA.o|KANAL HANGI|NELER|GOSTER.e", "VIDEO YOUTUBE KANAL SON GOSTER.e", { uy: (x) => /hangileri|neler|goster|getir|liste/.test(x) }],
  ["⏳ Ne zaman biter", "video ne zaman biter", "NEZAMAN BIT.h|BIT.g|BIT.o", "VIDEO IS URETIM", { uy: (x) => !/biti[sr]?di|bitti/.test(x) }],
  ["📅 Bu hafta kaç video çıktı", "bu hafta kaç video yüklendi", "HAFTA NEKADAR AT.o|YUKLE.o|YAYINLA.o|CIK.o|YAP.o|BIT.o", "VIDEO"],
  ["📅 Bu ay kaç video çıktı", "bu ay kaç video yüklendi", "AY NEKADAR AT.o|YUKLE.o|YAYINLA.o|CIK.o|YAP.o|BIT.o", "VIDEO"],
  ["🎬 Son video ne durumda", "son video ne durumda", "YUKLE.o|YAYINLA.o|AT.o MI", "VIDEO SON YOUTUBE KANAL"],
  ["🎬 Son video ne durumda", "son video ne durumda", "AT.x|YAP.x MI", "VIDEO SON BUGUN"],
  ["⏳ Video nerede kaldı", "video nerede kaldı", "VIDEO YOK", "SON BUGUN MI NEDEN"],
  ["⏰ Sıradaki video ne zaman", "sonraki video ne zaman", "BUGUN BOSA", "MI GEC.g GEC.o KAL.g"],
  ["📋 Sırada hangi videolar var", "sırada ne var", "HANGI CIK.g|YAYINLA.g|GEL.g|AT.g|YUKLE.g", "ONCE ILK VIDEO SONRAKI"],
  ["🔔 Onayını bekleyenler", "onayları göster", "ONAY BEKLE.o|VAR|GOSTER.e|NEKADAR|KUYRUK", "VIDEO MI VAR BEKLE.o NEKADAR KUYRUK"],
  ["🔔 Onayını bekleyenler", "onayları göster", "ONAY", "ONAYLA.e GIT.e SOYLE.e VIDEO SON"],
  ["🔗 Son videonun linki", "son videonun linkini ver", "LINK", "VIDEO SON YOUTUBE AT.e GONDER.e SOYLE.e NE NEREDE MI VAR BUL.e"],
  ["🎬 Son video ne durumda", "son video ne durumda", "HANGI VIDEO YAYIN", "SON"],
  ["🎬 Son video kaç saniye", "son video kaç saniye", "NEKADAR SURE|DAKIKA VIDEO|SON", "VIDEO SON AT.o YUKLE.o YAYINLA.o CIK.o"],
  ["⏰ Sıradaki video ne zaman", "sonraki video ne zaman", "NEZAMAN YAYINLA.o|CIK.o|AT.o|YUKLE.o", "VIDEO", { uy: (x) => /iyo/.test(x) }],
  ["⏰ Son video ne zaman yayınlandı", "son video ne zaman yayınlandı", "NEZAMAN YAYINLA.o|CIK.o|AT.o|YUKLE.o", "VIDEO SON", { uy: (x) => !/iyo/.test(x) }],
  ["⏳ Bir video ne kadar sürer", "bir video kaç dakikada bitiyor", "NEKADAR DAKIKA|SURE SUR.h|SUR.o|BIT.h|BIT.o", "VIDEO"],
  ["⏳ Video nerede kaldı", "video nerede kaldı", "VIDEO TAKIL.o", "SON", { sor: true, uy: (x) => /takiliyo/.test(x) }],
  ["🛠 Oynarken takılıyor", "beğenmedim", "VIDEO TAKIL.o", "SON", { sor: true, uy: (x) => /takiliyo/.test(x) }],
  ["📅 Dün ne çıktı", "dün kaç video yüklendi", "DUN URETIM|NE OL.o|YAP.o|CIK.o|YUKLE.o|AT.o|YAYINLA.o|VAR", "VAKIT MI VIDEO NE NEKADAR"],
  ["🧪 Bugün kaç deneme kaldı", "bugün kaç deneme kaldı", "HAK NEKADAR|KAL.o|VAR", "BUGUN GUN GUNDE KAL.o VAR MI DENEME NEKADAR", { sor: true }],
  // İzlenme
  ["👎 Beğenmeyen var mı", "kaç kişi beğenmedi", "BEGENI", "NEKADAR VAR MI SON VIDEO AL.o GEL.o KISI", { ust: true, uy: (x) => /disl/.test(x) }],
  ["👍 Son video kaç beğeni aldı", "son video kaç beğeni aldı", "BEGENI", "NEKADAR NASIL VAR MI SON VIDEO AL.o GEL.o ART.o", { uy: (x) => !/disl/.test(x) }],
  ["👁 Son video kaç izlendi", "son video kaç izlendi", "IZLE.o|IZLENME", "SON VIDEO NEKADAR MI KISI VAR", { uy: (x) => !/toplam|izledi[nm]|izliyor[us]|seyretti[nm]|izler/.test(x) }],
  ["👁 Son video kaç izlendi", "son video kaç izlendi", "TUT.x", "VIDEO SON"],
  ["👁 Bugün kaç izlendi", "bugün kaç izlendi", "BUGUN IZLE.o|IZLENME", "NEKADAR KANAL KISI", { uy: (x) => !/izledi[nm]|izliyor[us]|izler/.test(x) }],
  ["👁 Son video tuttu mu", "son video kaç izlendi", "VIDEO TUT.o|BEGEN.o MI", "SON"],
  ["👁 Dünkü video kaç izlendi", "dünkü video kaç izlendi", "DUN IZLE.o|IZLENME", "VIDEO NEKADAR AT.o YUKLE.o YAYINLA.o MI KISI CIK.o"],
  ["🏆 En çok izlenen video", "en çok izlenen hangisi", "NE|HANGI IZLE.o", "VIDEO KONU NEKADAR", { ust: true, uy: (x) => /en cok/.test(x) }],
  ["🏆 En çok izlenen video", "en çok izlenen hangisi", "IZLE.o HANGI", "VIDEO", { ust: true, uy: (x) => !/ mi(?= |$)/.test(x) }],
  ["🏅 Ortalama ne kadar izleniyor", "karne", "ORTALAMA IZLE|IZLENME|SURE", "NEKADAR VIDEO IZLE IZLENME SURE KISI DAKIKA SON KANAL"],
  ["👥 Kaç abonemiz var", "kaç abonemiz var", "ABONE", "NEKADAR VAR KANAL OL.o KAL.o BUGUN"],
  ["🏅 Abone ve izlenme artışı", "karne", "ABONE|IZLENME|KANAL ART.o|BUYU.o|AZALT.o", "MI VIDEO HAFTA AY NEKADAR"],
  ["🏅 Hangi videolar tuttu", "karne", "HANGI GUZEL|UY.o|KOTU", "VIDEO SON IS OL.o", { uy: (x) => !/(?:^| )(?:kotusu|iyisi) hangi/.test(x) }],
  ["🏅 Kanal nasıl gidiyor", "karne", "AY NASIL", "GEC.o VIDEO KANAL"],
  ["🏅 Hangi videolar tuttu", "karne", "BEGEN.o|TUT.o MI", "KISI KANAL VIDEO BU", { sor: true, uy: (x) => /(?:begeni|tutu)l?[iu]?yo/.test(x) }],
  ["📊 İstatistikler", "istatistikleri aç", "IZLENME NASIL", "VIDEO KANAL"],
  ["📊 İstatistikler", "istatistikleri aç", "ISTATISTIK", "GOSTER.e AC.e SOYLE.e VIDEO KANAL SON HAFTA AY"],
  ["💬 Yorumlar", "yorumları göster", "YORUM", "CEVAP AT.e GOSTER.e AC.e VAR MI GEL.o YAP.o BASKA VIDEO SON KIM YOK NEKADAR YAZ.o YAZ.e NE OKU.e SIL.e OL.o KISI"],
  // Pod ve para
  ["🖥 Podu kim açtı", "podu kim açtı", "KIM|NEDEN|KENDI POD AC.o|BASLAT.o|ACIK", "BU", { ust: true }],
  ["🖥 Pod açık mı", "pod açık mı", "POD CALIS.o|ACIK|KAPALI|BOSA|NEOLDU|KAPAT.o|AC.o", "MI HEP CALIS.o KAL.o", { ust: true }],
  ["💰 Bakiyem ne kadar", "bakiyem ne kadar", "PARA NEKADAR|VAR|KAL.o|BIT.o|NEOLDU", "POD MI NEKADAR KAL.o DOLAR VAR NE YOK"],
  ["🖥 Pod açık mı", "pod açık mı", "PARA GIT.o|HARCA.o MI", "", { ust: true }],
  ["💳 Bakiye yükle (bakiye ekranında)", "bakiyem ne kadar", "PARA YUKLE|AT|KOY", "NASIL NEREDE DOLAR"],
  ["💰 Bakiyem ne kadar", "bakiyem ne kadar", "POD|DOLAR KAL.o", "NEKADAR DOLAR MI"],
  ["🏷 Podun saatlik ücreti", "pod saatte kaç para", "POD NEKADAR|MASRAF", "DOLAR SAAT PARA NEKADAR HARCA.o"],
  ["💸 Bu ay ne harcadık", "bu ay ne harcadık", "HARCA.o|MASRAF", "AY NEKADAR PARA DOLAR"],
  ["🧮 Bir video kaça çıkıyor", "video başına ne kadar harcıyoruz", "UCUZ", "GOSTER.e YAP.e OL.e CIK.e VIDEO", { sor: true }],
  ["⏱ Videoyu kısalt", "videolar çok kısa", "UCUZ", "GOSTER.e YAP.e OL.e CIK.e VIDEO", { sor: true }],
  ["📺 Kaliteyi seç", "videoların kalitesi düşük", "UCUZ", "GOSTER.e YAP.e OL.e CIK.e VIDEO", { sor: true }],
  ["💸 Bu ay ne harcadık", "bu ay ne harcadık", "GIT.o NEKADAR|PARA", "AY DOLAR PARA NEKADAR"],
  ["🧮 Video başına maliyet", "video başına ne kadar harcıyoruz", "VIDEO|VIDEOBASI MASRAF|PARA|TUT.o", "DUN SON NEKADAR GIT.o MASRAF PARA DOLAR"],
  ["🔴 Podu kapat", "podu kapat", "POD KAPAT.e|DURDUR.e", "HEPSI"],
  ["🖥 Podlar (açma düğmesi orada)", "podları göster", "POD AC.e|BASLAT.e|CALIS.e", "", { sor: true }],
  ["🖥 Pod listesi", "podları göster", "POD GOSTER.e|HEPSI", "HEPSI GOSTER.e"],
  ["▶️ Üretimi başlat", "üretimi başlat", "BASLAT.e", "URETIM VIDEO KUYRUK HEPSI"],
  ["⏹ Üretimi durdur", "iptal", "URETIM DURDUR.e|SIL.e|KAPAT.e", "HEPSI"],
  // Kuyruk ve son video
  ["🗑 Kuyruğu boşalt", "kuyruğu boşalt", "HEPSI SIL.e", "KUYRUK VIDEO"],
  ["🗑 Son videoyu sil", "son videoyu sil", "VIDEO SIL.e", "SON MI BEGEN.x KOTU OL.o"],
  ["🔒 Son videoyu gizle", "son videoyu gizle", "GIZLE", "SON VIDEO"],
  ["🚀 Son videoyu yayınla", "son videoyu yayınla", "YAYINLA.e|YUKLE.e VIDEO|YOUTUBE", "SON VIDEO YOUTUBE KANAL GUZEL OL.o"],
  ["🚀 Son videoyu yayınla", "son videoyu yayınla", "AT.e|KOY.e|GONDER.e YOUTUBE", "SON VIDEO KANAL GUZEL OL.o"],
  ["🚀 Son videoyu yayınla", "son videoyu yayınla", "AT.e|GONDER.e VIDEO", "SON GUZEL OL.o", { sor: true }],
  ["🪄 Yeni video yap", "yeni video yap", "AT.e|KOY.e|GONDER.e VIDEO", "BASKA GUZEL", { sor: true }],
  ["📲 TikTok ya da Instagram'a gönder", "instagrama da at", "TIKTOK|INSTAGRAM AT.e|YUKLE.e|YAYINLA.e|KOY.e|GONDER.e", "VIDEO SON TIKTOK INSTAGRAM"],
  ["🕗 Yayın saatini değiştir", "takvimi göster", "YAYIN|YAYINLA|VIDEO|VAKIT|YARIN SAAT DEGISTIR.e|AYAR|DUZELT.e", "DEGISTIR.e VIDEO VAKIT"],
  ["🗓 Yayın takvimi", "takvimi göster", "TAKVIM", "GOSTER.e AC.e YAYIN VIDEO HAFTA VAR NASIL"],
  [(x) => `🕗 Akşam ${saatli(x)} için zamanla`, (x) => `akşam ${saatli(x)} de yayınla`, "VAKIT SAYI AT.e|YAYINLA.e|AL.e|YAP.e|KOY.e|CIK.e", "VIDEO SAAT SON DEGISTIR.e", { uy: (x) => /(?:^| )aksam/.test(x) }],
  ["📋 Kuyruğun sırasını değiştir", "kuyruğu göster", "KUYRUK DEGISTIR.e|DUZELT.e", "VIDEO"],
  ["📋 Kuyruktan seç, öne al", "kuyruğu göster", "ONCEAL", "VIDEO", { sor: true, yedek: true }],
  ["🔒 Son videoyu gizle", "son videoyu gizle", "YANLIS|AYNI|TEKRAR VIDEO AT.o|YUKLE.o|YAYINLA.o", "TEKRAR AYNI NEDEN", { sor: true }],
  ["🗑 Son videoyu sil", "son videoyu sil", "YANLIS|AYNI|TEKRAR VIDEO AT.o|YUKLE.o|YAYINLA.o", "TEKRAR AYNI NEDEN", { sor: true }],
  [(x) => `🕗 Saat ${saatli(x)} için zamanla`, (x) => `saat ${saatli(x)} de yayınla`, "SAAT SAYI KUR.e|AT.e|YAYINLA.e|AL.e|YUKLE.e|CIK.e", "VIDEO SON", { uy: (x) => !/yarin|sabah|aksam|ogle|gece/.test(x) }],
  ["🕗 Yarın sabah yayınla", "yarın sabah yayınla", "YARIN VAKIT KUR.e|AT.e|YAYINLA.e|AL.e|YUKLE.e|CIK.e|KAL.e", "VIDEO SON", { uy: (x) => /sabah/.test(x) && !/ogle|aksam|gece/.test(x) }],
  ["⬇️ Videonun dosyasını al", "/sosyal videolar", "INDIR.e|INDIR.g", "VIDEO SON"],
  // Ayar
  ["🎵 Müziği kıs", "müziği kıs", "MUZIK YUKSEK|KAPLA.o|AZALT.e|INDIR.e|KISIK", "SES VIDEO SON OL.e OL.o YAP.e HEP BASKA", { hepsi: true }],
  ["🔇 Müziği kapat", "müziği kapat", "MUZIK KAPAT.e|SIL.e|KOY.n|OL.n|ISTE.x|GEL.n|CAL.n|CIK.n", "VIDEO HEP", { hepsi: true }],
  ["🎵 Müziği aç", "müziği aç", "MUZIK AC.e|KOY.e", "VIDEO HEP", { hepsi: true }],
  ["🎼 Müzik ayarı", "müzik ayarı", "MUZIK DEGISTIR.e|SEC.e|SEC.g|OL.x|BASKA|BEGEN.x|KOTU|AYAR", "VIDEO HEP YAP.e OL.e KOY.e", { hepsi: true }],
  ["🔊 Seste sorun var", "son videoda ses çok kısık", "SES KARIS.o|DURDUR.o|HATA", "VIDEO SON VAR"],
  ["🔊 Seste sorun var", "son videoda ses çok kısık", "OKU.o|ANLATAN|SES HIZLI|YAVAS", "ANLATAN SES VIDEO SON OL.o"],
  ["🗣 Okunuşu düzelt", "okunuşu düzelt", "OKU.x|OKU.o|OKUNUS YANLIS|KOTU|OKUNUS|DUZELT.e|DEGISTIR.e", "ANLATAN SES KOTU YANLIS OKUNUS"],
  ["🔊 Ses kısık geliyor", "son videoda ses çok kısık", "SES KISIK|DUY.x|GEL.x|YOK|KOTU", "VIDEO SON BU GEL.o OL.o"],
  ["🎙 Anlatıcının sesini seç", "anlatıcının sesini değiştir", "ROBOT OKU.n|OKU.o|SES|ANLATAN|KONUS.o", "VIDEO SES ANLATAN OL.o", { hepsi: true }],
  ["🎙 Anlatıcının sesini seç", "anlatıcının sesini değiştir", "SES|ANLATAN DEGISTIR.e|SEC.e|SEC.g|BASKA|KOTU|BEGEN.x", "ANLATAN DENE YAP.e OL.e OL.o VIDEO HEP SES SIL.e", { hepsi: true }],
  ["🎙 Anlatıcının sesini seç", "anlatıcının sesini değiştir", "BASKA OKU.e", "KISI SES VIDEO HEP", { hepsi: true }],
  ["🎙 Anlatıcının sesini seç", "anlatıcının sesini değiştir", "SES|ANLATAN ROBOT", "ANLATAN SES VIDEO OL.o GEL.o", { hepsi: true }],
  ["🌍 Başka dile çevir", "çeviri", "CEVIR.e", "DIL VIDEO SON ALTYAZI BASLIK HEP", { uy: (x) => !/(?:^| )(?:videoya|filme|klibe|tersine)(?= |$)/.test(x) }],
  ["🎙 Anlatıcının sesini seç", "anlatıcının sesini değiştir", "SES KADIN ERKEK", "ANLATAN OL.o", { hepsi: true }],
  ["🔊 Ses kısık geliyor", "son videoda ses çok kısık", "FISILDA.o", "SES ANLATAN VIDEO SON ERKEK KADIN"],
  ["👩 Hep kadın okusun", "anlatıcı hep kadın olsun", "KADIN SES|ANLATAN|OKU.e", "GEL.e OL.e YAP.e HEP ISTE.o VIDEO SES", { hepsi: true }],
  ["👨 Hep erkek okusun", "anlatıcı hep erkek olsun", "ERKEK SES|ANLATAN|OKU.e", "GEL.e OL.e YAP.e HEP ISTE.o VIDEO SES", { hepsi: true }],
  ["🔤 Altyazının stili ve boyu", "altyazı büyük olsun", "ALTYAZI KUCUK|BUYUK|BUYU.e|FONT|OKU.x|GOR.x|DEGISTIR.e|ARTIR.e|KOTU|BASKA|BEGEN.x|GOR.o", "AZALT.e KAL.o VIDEO OL.e OL.o GOR.o KUCUK YAP.e SON HEP FONT RENKLI", { hepsi: true }],
  ["🚫 Altyazıyı kapat", "altyazıyı kapat", "ALTYAZI KAPAT.e|SIL.e|KOY.n|OL.n|ISTE.x|GEL.n|CIK.n", "VIDEO HEP", { hepsi: true }],
  ["🔤 Altyazıyı aç", "altyazıyı aç", "ALTYAZI AC.e|KOY.e|OL.e", "VIDEO HEP", { hepsi: true }],
  ["⏱ Videonun süresini seç", "videolar çok kısa", "VIDEO|SURE UZUN|KISA|ARTIR.e|AZALT.e", "VIDEO SURE OL.e OL.o YAP.e HEP", { hepsi: true }],
  ["⏱ Videonun süresini seç", "videolar çok kısa", "SURE DEGISTIR.e|AYAR|KOTU", "VIDEO HEP", { hepsi: true }],
  ["⏱ Videonun süresini seç", "videolar çok kısa", "VIDEO|SURE|YETER DAKIKA OL.e|YETER|SAYI", "SAYI VIDEO HEP SURE", { hepsi: true }],
  ["⚙️ Video ayarları", "video ayarları", "VIDEO AYAR", "AC.e GOSTER.e DEGISTIR.e"],
  ["📺 Kaliteyi seç", "videoların kalitesi düşük", "KALITE AZALT.e|INDIR.e|KISIK|DEGISTIR.e|KOTU|ARTIR.e|YUKSEK|OL.e|AYAR|GUZEL", "VIDEO GEL.o OL.e OL.o HEP YAP.e HIZLI", { hepsi: true }],
  ["📺 Kaliteyi seç", "videoların kalitesi düşük", "KALITE MI|NE|NEKADAR", "VIDEO", { ust: true }],
  ["🎞 Kaç kare (fps)", "videolar kaç fps", "FPS", "VIDEO SAYI NEKADAR MI HEP"],
  ["🎞 Kaç kare (fps)", "videolar kaç fps", "KARE NEKADAR|SAYI", "VIDEO MI NEKADAR SAYI"],
  ["📱 Bundan sonra hep dikey", "bundan sonra dikey olsun", "DIKEY HEP|VIDEO YAP.e|OL.e|ISTE.o", "HEP VIDEO", { sor: true, hepsi: true }],
  ["🖥 Bundan sonra hep yatay", "bundan sonra yatay olsun", "YATAY HEP|VIDEO YAP.e|OL.e|ISTE.o", "HEP VIDEO", { sor: true, hepsi: true }],
  [(x) => `✈️ Otopilot günde ${saatli(x)} video`, (x) => `günde ${saatli(x)} video yap`, "GUNDE|HERGUN SAYI AZALT.e|YAP.e|AT.e|OL.e|YETER|ARTIR.e|CIK.e|YUKLE.e|YAYINLA.e", "VIDEO OTOPILOT", { uy: (x) => !/saat|sabah|aksam| (?:de|da|te|ta)(?= |$)/.test(x) && saatli(x) > 0 && saatli(x) < 7, hepsi: true }],
  [(x) => `✈️ Otopilot haftada ${saatli(x)} video`, (x) => `haftada ${saatli(x)} video yap`, "HAFTA SAYI AZALT.e|YAP.e|AT.e|OL.e|YETER|CIK.e|YUKLE.e|YAYINLA.e", "VIDEO OTOPILOT", { uy: (x) => /(?:^| )haftada /.test(x) && !/saat|sabah|aksam/.test(x) && saatli(x) > 0 && saatli(x) < 8, hepsi: true }],
  [(x) => `🗓 Her gün saat ${gunSaati(x)}:00 yayını`, (x) => `her gün saat ${gunSaati(x)} da yayınla`, "HERGUN SAYI AT.e|YAYINLA.e|CIK.e|YUKLE.e|YAP.e", "SAAT VAKIT VIDEO", { uy: (x) => /saat|sabah|aksam|(?: |iki|uc|dort|bes|alti|yedi|sekiz|dokuz)(?:de|da|te|ta)(?= |$)/.test(x) && !/\d\D+\d/.test(x), hepsi: true }],
  ["🤚 Yayınlamadan önce bana sor", "yayınlamadan önce bana sor", "SOR.e ONCE|AT.m|YUKLE.m|YAYINLA.m", "ONCE AT YAYINLA YUKLE VIDEO HEP", { hepsi: true }],
  ["🤚 Yayınlamadan önce bana sor", "yayınlamadan önce bana sor", "ONCE GOR.e|ONAYLA.e|IZLE.e", "YAYINLA YUKLE AT VIDEO HEP SONRAKI", { sor: true, hepsi: true }],
  ["🤚 Yayınlamadan önce bana sor", "yayınlamadan önce bana sor", "ONAYLA.m|SORMADAN|GOR.m|IZLE.m AT.n|YUKLE.n|YAYINLA.n|GIT.n|CIK.n", "VIDEO HEP", { hepsi: true }],
  ["✈️ Otopilotu aç", "otopilotu aç", "OTOPILOT AC.e|BASLAT.e|CALIS.e", "", { hepsi: true }],
  ["✈️ Otopilotu kapat", "otopilotu kapat", "KENDI VIDEO|YAYINLA.n|YUKLE.n YAP.n|AT.n|YAYINLA.n|YUKLE.n", "VIDEO", { hepsi: true }],
  ["✈️ Otopilotu kapat", "otopilotu kapat", "OTOPILOT KAPAT.e|DURDUR.e|SIL.e", "", { hepsi: true }],
  ["✈️ Otopilot ekranı", "/otopilot", "OTOPILOT", "AYAR GUN SAAT GOSTER.e AC.e DEGISTIR.e", { uy: (x) => !/ (?:ac|nedir|ne)$/.test(x) }],
  ["✈️ Otopilot günleri", "/otopilot", "GUNADI AT.n|YAYINLA.n|YUKLE.n|YAP.n|CALIS.n", "GUN VIDEO HEP", { uy: (x) => /(?:[iy]|gun)l[ae]r[iı]?(?= |$)|(?:^| )(?:hep|sal[iı]lar|pazarlar|cumalar)|arti?k/.test(x) }],
  ["✈️ Otopilot açık mı", "otopilot açık mı", "OTOPILOT ACIK|KAPALI|CALIS.o|VAR|DEVAM.o", "MI"],
  ["🗞 Raporu sabah gönder", "raporu sabah 9 da gönder", "RAPOR VAKIT AT.e|GONDER.e|GEL.e|YAP.e|SOYLE.e", "HERGUN", { uy: (x) => /(?:^| )sabah/.test(x), hepsi: true }],
  ["🗞 Günün raporu", "raporu göster", "RAPOR", "GOSTER.e SOYLE.e AT.e BUGUN AC.e GUN GUNDE"],
  ["🔔 Bildirimler", "bildirimleri kapat", "BILDIRIM KAPAT.e|AC.e|AYAR|AT.n|GEL.n|GONDER.n|ISTE.x|DEGISTIR.e", "VIDEO"],
  ["🔔 Bildirimler", "bildirimleri kapat", "BILDIRIM AT.o|GEL.o|YUKSEK", "AT.o GEL.o"],
  ["🌙 Sessiz saatler", "beni rahatsız etme", "SESSIZ", "KENDI OL.e"],
  ["🌙 Sessiz saatler", "beni rahatsız etme", "YAZ.n VAKIT|BILDIRIM", "BILDIRIM VAKIT"],
  ["🌙 Gece mesaj atma", "beni rahatsız etme", "CALIS.n VAKIT", "", { sor: true }],
  ["✈️ Otopilotu kapat", "otopilotu kapat", "CALIS.n VAKIT", "", { sor: true, hepsi: true }],
  ["⚙️ Ayarlar", "ayarları aç", "AYAR", "AC.e GOSTER.e DEGISTIR.e"],
  // Yeni iş
  ["💡 Konu öner", "bana konu öner", "KONU BUL.x|BUL.e|ONER.e|SOYLE.e|YARDIM|BASKA|YOK|VAR", "YARDIM VIDEO MI BUL.x ONER.e SOYLE.e", { uy: (x) => !/(?:oner|fikr)im(?: |$)/.test(x) }],
  ["💡 Konu öner", "bana konu öner", "KONU NE|HANGI|SAYI YAP.e|SOYLE.e|ONER.e|OL.e", "VIDEO"],
  ["💡 Başka konu öner", "bana konu öner", "KONU BEGEN.x|KOTU", "BU"],
  ["🪄 Yeni video yap", "yeni video yap", "VIDEO YAP.e", "BASKA GUZEL", { sor: true }],
  ["🔁 Son videoyu yeniden üret", "aynısını yap", "TEKRAR|AYNI YAP.e|DENE.e", "SON VIDEO", { sor: true }],
  ["📤 Yüklemeyi yeniden dene", "niye yüklenmedi", "TEKRAR DENE.e|YUKLE.e|AT.e", "VIDEO SON YOUTUBE", { sor: true }],
  ["🪄 Başka video yap", "yeni video yap", "BASKA YAP.e|AT.e|CIK.e", "VIDEO TEKRAR BUGUN VAZGEC BU", { sor: true }],
  ["🔁 Son videoyu yeniden üret", "aynısını yap", "TEKRAR OL.x", "BU VIDEO SON", { sor: true }],
  ["🚀 Son videoyu yayınla", "son videoyu yayınla", "AT.e GIT.e", "VIDEO SON", { sor: true }],
  ["🗑 Son videoyu sil", "son videoyu sil", "AT.e GIT.e", "VIDEO SON", { sor: true }],
  ["🪄 Tek bir dikey video yap", "dikey bir video yap", "DIKEY YAP.e|OL.e|ISTE.o", "VIDEO BASKA", { sor: true }],
  ["🪄 Tek bir yatay video yap", "yatay bir video yap", "YATAY YAP.e|OL.e|ISTE.o", "VIDEO BASKA", { sor: true }],
  ["🎞 Bölümleri tek filmde birleştir", "film yap", "FILM YAP.e", "", { uy: (x) => /^(?:bir |bi )?film (?:yap|cek)[a-z]*$/.test(x) }],
  ["🎞 Bölümleri tek filmde birleştir", "film yap", "FILM UZUN YAP.e", "VIDEO BASKA", { sor: true }],
  ["🪄 Yeni video yap", "yeni video yap", "FILM UZUN YAP.e", "VIDEO BASKA", { sor: true }],
  ["💡 Başka konu öner", "bana konu öner", "KONU AYNI|TEKRAR YAP.o|AT.o|CIK.o|SOYLE.o|OL.o|GEL.o", "AYNI TEKRAR HEP HEPSI VIDEO YAP.o", { sor: true }],
  ["🔁 Son videoyu yeniden üret", "aynısını yap", "KONU AYNI|TEKRAR YAP.o|AT.o|CIK.o|SOYLE.o|OL.o|GEL.o", "AYNI TEKRAR HEP HEPSI VIDEO YAP.o", { sor: true }],
  ["📺 Dizi ekranı", "dizi", "DIZI", "AC.e GOSTER.e NEREDE VAR MI"],
  ["📺 Dizi ekranı", "dizi", "BOLUM|DIZI NEZAMAN|VAR|HAZIR|NEOLDU|GOSTER.e", "SAYI SONRAKI MI DIZI SON ILK BASKA"],
  ["📺 Dizi ekranı", "dizi", "DEVAM SENARYO|VIDEO|BOLUM YAP.e|GEL.e|OL.e|YAZ.e|KOY.e", "SON VIDEO SENARYO BOLUM", { sor: true }],
  ["▶️ Üretimi başlat", "üretimi başlat", "YARIM BIT.e|DEVAM|YAP.e|BASLAT.e", "KAL.o VIDEO IS SON URETIM", { sor: true }],
  ["📤 Yüklemeyi yeniden dene", "niye yüklenmedi", "YARIM BIT.e|DEVAM|YAP.e|BASLAT.e", "KAL.o VIDEO IS SON URETIM", { sor: true }],
  ["📺 Dizi ekranı", "dizi", "BOLUM|DIZI YAP.e|DEVAM|BASLAT.e|KOY.e", "AYNI VIDEO SENARYO YAP.e SONRAKI SAYI SON DIZI BOLUM", { sor: true, yedek: true }],
  ["📋 Senaryoyu aç, değiştir", "kuyruğu göster", "SENARYO|SAHNE|KONU DEGISTIR.e|GOSTER.e|DUZELT.e", "SON ILK SAYI BASKA VIDEO", { sor: true, yedek: true }],
  ["📋 Senaryoyu aç, değiştir", "kuyruğu göster", "SON BIT.e|DEGISTIR.e|DUZELT.e", "VIDEO SENARYO", { sor: true, yedek: true }],
  // Başlık, kapak, açıklama
  ["✏️ Son videonun başlığını değiştir", "son videonun başlığını değiştir", "BASLIK DEGISTIR.e|HATA|YANLIS|DIL|AZALT.e|ARTIR.e|UZUN|KISA|KOTU|BEGEN.x|DEGIL|BASKA|OL.x|DUZELT.e", "VIDEO SON OL.o OL.e GUZEL BU YAP.e KOY.e VAR YAZ.o"],
  ["💡 Yeni başlık öner", "yeni başlık öner", "BASLIK ONER.e|BUL.e|SOYLE.e|NE", "BASKA VIDEO SAYI OL.e KOY.e YAP.e"],
  ["🖼 Kapağı değiştir", "kapağı değiştir", "KAPAK DEGISTIR.e|SEC.e|SEC.g|KOTU|DEGIL|BEGEN.x|BASKA|DUZELT.e|OL.x", "ALTYAZI VIDEO SON GUZEL OL.o OL.e BU YAP.e RESIM"],
  ["🏷 Açıklama ve etiketler", "etiketleri değiştir", "ETIKET|ACIKLAMA DEGISTIR.e|KOY.e|YAP.e|GOSTER.e|DUZELT.e|YOK|SOYLE.e|BOSA|KOTU", "LINK VIDEO SON ETIKET ACIKLAMA BU KAL.o OL.o"],
  // Kusur ve onarım
  ["👤 Yüzü ya da kıyafeti değişiyor", "kişinin yüzü değişiyor", "UZUV|KISI|ERKEK|KADIN DEGIS.o", "UZUV KISI KADIN ERKEK BASKA SAHNE SON VIDEO"],
  ["👤 Yüzü ya da kıyafeti değişiyor", "kişinin yüzü değişiyor", "AYNI KISI|ERKEK|KADIN DEGIL", "SAHNE SON VIDEO"],
  ["🙂 Yüz bozuk", "yüzü bozuk çıkmış", "UZUV KOTU|DEGIL|KAY.o|DUZELT.e|BOZUL.o", "KISI KADIN ERKEK SAHNE SON VIDEO CIK.o OL.o GUZEL GOR.o", { uy: (x) => YUZDE.test(x) && !/ olan /.test(x) }],
  ["✋ El, kol ya da bacak bozuk", "eli bozuk çıkmış", "UZUV KOTU|DEGIL|KAY.o|DUZELT.e|BOZUL.o", "KISI KADIN ERKEK SAHNE SON VIDEO CIK.o OL.o GUZEL GOR.o", { uy: (x) => !YUZDE.test(x) && !/ olan /.test(x) }],
  ["✋ El, kol ya da bacak bozuk", "eli bozuk çıkmış", "UZUV YUKSEK|SAYI|KOPTU.o", "KISI KADIN ERKEK SON VIDEO VAR OL.o CIK.o", { uy: (x) => /parma[kg].*(?:fazla|var|olmus|cik)|parma[kg].*(?:alti|[67])|(?:alti|yedi|[67]).*parma[kg]|(?:kop|dus)(?:mus|tu|uyo)/.test(x) && !/buyuk/.test(x) }],
  ["👄 Ağız sese uymuyor", "ağız sesle uyuşmuyor", "UZUV|KISI SES UY.x", "VIDEO SON KADIN ERKEK"],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "VIDEO|SENARYO|SON|SAHNE|GORUNTU|HAREKET HATA|KOTU|BEGEN.x|TITRE.o|YAVAS", "VIDEO SENARYO SON SAHNE GORUNTU HAREKET ILK VAR HATA KOTU OL.o BIT.o BU GUZEL DEGIL CIK.o"],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "FONT KOTU", "VIDEO SON"],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "BEGEN.x", "BU"],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "KOTU", "VIDEO OL.o CIK.o", { uy: (x) => /(?:^| )(?:bulanik|soluk|donuk|kopuk|kesik|karanlik)(?= |$)/.test(x) }],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "SON YOK", "VIDEO", { uy: (x) => /(?:^| )sonu /.test(x) }],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "HAREKET|GORUNTU|KISI|VIDEO ROBOT", "VIDEO SON GOR.o OL.o", { uy: (x) => /robot gibi/.test(x) }],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "VIDEO|GORUNTU|SAHNE RENKLI", "CIK.o OL.o SON"],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "KISI|KADIN|ERKEK YURU.o KOTU|ROBOT|TITRE.o", "VIDEO SON SAHNE OL.o"],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "KISI KOTU|TITRE.o", "VIDEO SON SAHNE GOR.o OL.o"],
  ["🔧 Ne düzelttin", "kaç hata düzelttin", "DUZELT.o", "HATA KENDI MI NE NELER NEKADAR", { ust: true, uy: (x) => /[td]in(?:iz)?(?= |$)| m[iu](?= |$)|(?:^| )ne/.test(x) && !/iyo|ebil/.test(x) }],
  ["📒 Yapamadığın işler", "yapamadıkların ne", "DUZELT.x", "HATA KENDI NEDEN MI VIDEO", { ust: true }],
  ["🔎 Ekranda ya da düğmede hata", "ekranda hata var", "HATA SOYLE.o|AL.o|VAR", "MI", { sor: true }],
  ["🛠 Videoda kusur var", "beğenmedim", "HATA SOYLE.o|AL.o|VAR", "MI", { sor: true }],
  ["🔎 Ekranda ya da düğmede hata", "ekranda hata var", "BOZUL.o", "", { uy: (x) => /(?:^| )(?:bot|sen|uygulama|telegram)(?= |$)|dun(?:uz)?$/.test(x) }],
  ["🎬 Son video ne durumda", "son video ne durumda", "OL.x", "", { sor: true }],
  ["🛠 Videodaki kusuru seç", "beğenmedim", "OL.x", "", { sor: true }],
  ["🔎 Ekranda ya da düğmede hata", "ekranda hata var", "OL.x", "", { sor: true }],
  ["🆕 Yenilikler", "yenilikler", "GUNCELLE.e", "KENDI"],
  ["🆕 Yenilikler", "yenilikler", "NE|NELER DEGIS.o", "KENDI"],
  ["🆕 Yenilikler", "yenilikler", "NE|OZELLIK|NELER BASKA GEL.o|OL.o|VAR|DEGIS.o", "NE OZELLIK"],
  ["🔧 Kendindeki hatayı düzelt", "kendini tamir et", "HATA|KENDI DUZELT.e", "VAR HATA KENDI KOTU"],
  ["🩺 Kodunda hata var mı", "kodunda hata var mı", "HATA KENDI|NEKADAR", "VAR MI"],
  // Bağlantı ve ekranlar
  ["🔑 YouTube'u bağla", "youtube bağla", "YOUTUBE|KANAL BAGLA.e|KOPTU.o|GIT.o|KOY.e", "TEKRAR MI"],
  ["🔑 TikTok'u bağla", "tiktok bağla", "TIKTOK BAGLA.e|KOY.e|AC.e", "TEKRAR"],
  ["🔑 Instagram'ı bağla", "instagram bağla", "INSTAGRAM BAGLA.e|KOY.e|AC.e", "TEKRAR"],
  ["💵 Para kazanma yolu", "ne zaman para kazanırım", "KAZAN|KAZANC", "OL.g PARA NEZAMAN YOUTUBE KANAL NASIL BASLAT.o NEKADAR KAL.o VIDEO"],
  ["📈 Ne tutuyor (trend)", "trend ne", "TREND", "KONU VIDEO VAR HANGI YOUTUBE GOSTER.e"],
  ["🎞 Eski videolar", "geçmişi göster", "ILK VIDEO", "NE HANGI NEREDE GOSTER.e"],
  ["🎞 Eski videolar", "geçmişi göster", "GECMIS", "VIDEO GOSTER.e AC.e"],
  ["💾 Disk", "disk ne kadar dolu", "DISK", "NEKADAR KAL.o VAR GOSTER.e ACIK"],
  ["🧪 Denemeler ne zaman", "deneme videosu ne zaman", "DENEME|DENEMEVIDEO", "VIDEO YAP.e YAP.o NEZAMAN BUGUN VAR MI BASLAT.e NEKADAR", { uy: (x) => !/(?:^| )(?:ne|nedir|ne icin|ne ise yara[a-z]*)$/.test(x) }],
  ["📖 Neler yapabilirsin", "ne yapabiliyorsun", "KOMUT|YARDIM|NELER", "VAR YAP GOSTER.e YARDIM YAP.e YAP.o"],
  ["🏠 Ana ekran", "menüyü aç", "MENU", "AC.e GOSTER.e GIT.e GERI"],
  // Tek başına fiil: neyi olduğu sorulur.
  ...[
    ["SIL.e|GIT.e", "🗑 Son videoyu sil|son videoyu sil", "🗑 Kuyruğu boşalt|kuyruğu boşalt"], ["AT.e|GONDER.e|YUKLE.e|YAYINLA.e", "🚀 Son videoyu yayınla|son videoyu yayınla", "📲 TikTok ya da Instagram'a gönder|instagrama da at"],
    ["BAGLA.e", "🔑 YouTube'u bağla|youtube bağla", "🔑 TikTok'u bağla|tiktok bağla", "🔑 Instagram'ı bağla|instagram bağla"], ["DUZELT.e", "🛠 Videodaki kusuru seç|beğenmedim", "🔧 Kendindeki hatayı düzelt|kendini tamir et"], ["DEGISTIR.e", "✏️ Son videonun başlığını değiştir|son videonun başlığını değiştir", "📋 Senaryoyu aç, değiştir|kuyruğu göster", "⚙️ Video ayarları|video ayarları"],
    ["AC.e", "🖥 Podlar (açma düğmesi orada)|podları göster", "✈️ Otopilotu aç|otopilotu aç", "⚙️ Ayarlar|ayarları aç"], ["GOSTER.e", "📋 Sırada hangi videolar var|sırada ne var", "🎞 Eski videolar|geçmişi göster", "🗞 Günün raporu|raporu göster"],
    ["DEVAM|DEVAM.e", "▶️ Üretimi başlat|üretimi başlat", "📺 Dizi ekranı|dizi"], ["YAP.e", "🪄 Yeni video yap|yeni video yap", "🔁 Son videoyu yeniden üret|aynısını yap"], ["KAPAT.e|DURDUR.e", "🔴 Podu kapat|podu kapat", "✈️ Otopilotu kapat|otopilotu kapat"],
  ].flatMap(([fiil, ...l]) => l.map((y) => [...y.split("|"), fiil, "", { sor: true, yalniz: true }])),
  // Sohbet
  ["👍 Beğendim", "süper olmuş", "OVGU", "GUZEL IS CIKAR.o OL.o YAP.o VIDEO SON", { sohbet: true }],
  ["👍 Beğendim", "süper olmuş", "GUZEL IS|CIK.o|OL.o|YAP.o", "CIKAR.o VIDEO SON", { sohbet: true }],
  ["😕 Yanlış yaptın", "berbatsın", "KIZGIN", "MI NE", { sohbet: true }],
  ["↩️ Geri al", "geri al", "GERIAL", "BU SON"],
  ["↩️ Yanlış bastım", "yanlış bastım", "YANLIS BASTIM.o", "", { sohbet: true }],
  ["🙂 Şaka", "şaka yaptım", "SAKA YAP.o", "", { sohbet: true }],
  ["👌 Tamam", "tamam", "TAMAM", "", { sohbet: true }],
  ["✋ Boş ver", "boşver", "VAZGEC|UNUT.e", "ISTE.x GIT.e", { sohbet: true }],
  ["✋ Boş ver", "boşver", "SONRAKI YAP.o|YAP.e|YAP.h|OL.e", "TEKRAR", { sohbet: true }],
  ["😮‍💨 Moralim bozuk", "moralim bozuk", "DERT", "BUGUN BOZUL.o", { yedek: true }],
  ["💡 Yeni özellik", "yeni özellik ekle bana", "OZELLIK KOY.e|ISTE.o|YAP.e", "BASKA"],
]);
const degisen = (l) => (l.includes("DEGISTIR.e") ? [...l, "DEGIS.e"] : l); // "başlık değişsin" de "başlığı değiştir" demektir
const kur = birKez(() => NIYET().map(([ad, soz, gerek, olur, ek = {}], no) => ({ no, ad, soz, sayili: typeof soz === "function" && / ?SAYI /.test(gerek), gerek: gerek.split(" ").map((g) => degisen(g.split("|"))), olur: degisen(olur.split(" ").filter(Boolean)), ...ek })));
const uyar = (ister, l) => l.find((k) => k === ister || k.startsWith(`${ister}.`));
// Her cümlede geçebilen kavram niyeti ayırt etmez.
const HAFIF = { YARIN: 1.2, VIDEO: 0.4, SON: 0.3, BU: 0.1, MI: 0.2, NE: 0.1, HEP: 0.2, OL: 0.2, YAP: 0.5, SAYI: 0.3, VAR: 0.3, BUGUN: 0.5, GUZEL: 0.4, BASKA: 0.4, GOSTER: 0.3, AC: 0.6 };
const agirlik = (k) => HAFIF[k.split(".")[0]] ?? 1;
// Tek başına da botun bir işini anlatan kavramlar: cümlenin kalanı anlaşılmasa da o işler önerilir.
const BELIRGIN = new Set("POD PARA KUYRUK SES MUZIK ALTYAZI FONT ANLATAN BASLIK KAPAK ACIKLAMA ETIKET SENARYO KONU SAHNE SURE KALITE FPS YORUM ABONE IZLENME YOUTUBE TIKTOK INSTAGRAM OTOPILOT RAPOR KARNE TAKVIM AYAR BILDIRIM HATA MENU DISK ISTATISTIK GECMIS MASRAF KAZANC URETIM DENEME TREND DIKEY YATAY YAYIN DIZI BOLUM YUKLE YAYINLA SIL IZLE DUZELT BAGLA HARCA KAZAN BEGEN DEGISTIR".split(" "));
const SOZ_EN_COK = 12, KESIN_EN_COK = 9;

// Tek başına neyi anlattığı belli olmayan kavramlar: önceki söz varken bunlardan kurulan cümle ona bağlıdır.
const ADSIZ = new Set("BU NE SON ILK SONRAKI HEPSI BUGUN YARIN DUN VAKIT SAAT SAYI GUN HAFTA AY MI NEDEN NASIL NEKADAR NEZAMAN NEREDE HANGI NEOLDU NEOLUR KOTU GUZEL DEGIL BASKA AYNI TEKRAR HEP HAZIR VAR YOK TAMAM VAZGEC UZUN KISA BUYUK KUCUK YUKSEK KISIK".split(" "));
/**
 * { kesin: düz söz ya da "", sor: söz belli ama iki işe de gelir, yedek: yalnız yapay zekâ yokken yanıtlanır, adaylar: [{ ad, soz, ogren }] } (en yakın üç). Kesin: yazıdaki her söz niyetin
 * sözlerinden ve tek bir düz söz çıkıyor. yalin: öncesinde konuşulan bir video ya da sorulan bir şey yok; varsa "bunu sil", "oldu mu" ona bağlıdır.
 */
export function niyetBul(metin, yalin = true) {
  const ilk = niyeti(metin, yalin), duzgun = ilk.kesin || ilk.sor ? null : duzgunYaz(metin), son = duzgun && niyeti(duzgun.yazi, yalin, duzgun.zayif); // yazıldığı hâliyle anlaşılan söze dokunulmaz
  return son && (son.kesin || son.sor || !ilk.adaylar.length) ? son : ilk;
}
function niyeti(metin, yalin, zayif) {
  const bos = { kesin: "", adaylar: [] }, { l: hepsi_, acikta, tahmin: yarim, x } = kavramlar(metin), tahmin = yarim + Number(Boolean(zayif)), l = hepsi_.length > 1 ? hepsi_.filter((k) => k !== "BU") : hepsi_, sozSayisi = x.split(" ").length;
  if (!l.length || sozSayisi > SOZ_EN_COK) return bos;
  const agir = l.reduce((t, k) => t + agirlik(k), 0) + acikta, bulunan = [];
  for (const n of kur()) {
    if (n.uy && !n.uy(x) || n.sayili && !saatli(x)) continue; // sayısı olmayan söze "Akşam  için zamanla" düğmesi çıkmasın
    const tutan = n.gerek.reduce((t, g) => { const k = g.map((i) => uyar(i, l.filter((y) => !t.includes(y)))).find(Boolean); return k ? [...t, k] : t; }, []); // her koşulu ayrı söz karşılar
    if (!tutan.length) continue;
    const soru = !tutan.some((k) => /\.[enm]$/.test(k)) && !n.sohbet; // "ne": soruda fazladandır, emirde ("ne yükleyeyim") başka şey sorar
    const aciklanan = l.filter((k) => (k === "NE" && soru) || tutan.includes(k) || n.gerek.some((g) => g.some((i) => uyar(i, [k]))) || n.olur.some((i) => uyar(i, [k])));
    const hepsi = tutan.length === n.gerek.length;
    if (!hepsi && tutan.every((k) => k.includes(".")) && aciklanan.length === tutan.length && l.length > tutan.length) continue; // "son işi iptal et": yalnız eylemi tutan "raporu kapat" yakın sayılmaz
    const tam = hepsi && !acikta && aciklanan.length === l.length && !(n.hepsi && hepsi_.includes("BU")); // "bunda yazı olmasın" bütün videoların ayarı değildir
    const puan = (2 * aciklanan.reduce((t, k) => t + agirlik(k), 0)) / (agir + Math.max(n.gerek.length, tutan.reduce((t, k) => t + agirlik(k), 0))) * (hepsi ? 1 : 0.55);
    if (tam || (!n.yalniz && ((puan >= 0.2 && tutan.some((k) => BELIRGIN.has(k.split(".")[0]))) || (puan >= 0.45 && tutan.some((k) => agirlik(k) >= 0.5))))) bulunan.push({ ...n, tam, puan, guc: Math.round(10 * tutan.reduce((t, k) => t + agirlik(k), 0)), yazi: typeof n.soz === "function" ? n.soz(x) : n.soz, dugme: typeof n.ad === "function" ? n.ad(x) : n.ad });
  }
  const tamlar = bulunan.filter((n) => n.tam), enCok = Math.max(0, ...tamlar.map((n) => n.guc)), secilen = tamlar.filter((n) => n.guc === enCok), tek = new Set(secilen.map((n) => n.yazi));
  const sirali = bulunan.sort((a, b) => Number(b.tam) - Number(a.tam) || b.guc * Number(b.tam) - a.guc * Number(a.tam) || b.puan - a.puan || a.no - b.no).filter((n, i, t) => !n.sohbet && n.yazi !== "moralim bozuk" && t.findIndex((y) => y.yazi === n.yazi) === i);
  const sorulan = secilen.filter((n) => n.sor), liste = tek.size > 1 && sorulan.length ? sirali.filter((n) => tek.has(n.yazi)) : sirali; // söz iki işi de tam karşılıyorsa üçüncü bir iş önerilmez
  const sorulsun = secilen.some((n) => n.sor || (tahmin && DEGISTIREN.has(n.yazi)));
  const bagli = !yalin && (hepsi_.includes("BU") || l.every((k) => ADSIZ.has(k) || FIIL().some(([ad]) => k.startsWith(`${ad}.`))));
  return { emir: l.every((k) => k.endsWith(".e")), ust: secilen.some((n) => n.ust), sor: sorulsun && !bagli && sozSayisi <= KESIN_EN_COK, yedek: secilen.some((n) => n.yedek), kesin: !bagli && tek.size === 1 && !sorulsun && sozSayisi <= KESIN_EN_COK ? [...tek][0] : "", adaylar: liste.slice(0, 3).map((n) => ({ ad: n.dugme, soz: n.yazi, ...(!n.sor && { ogren: true }) })) };
}
const SONUC = {
  "müziği kıs": () => ({ isler: [{ is: "ayar", id: "muzik", deger: "kisik" }] }),
  "anlatıcının sesini değiştir": () => ({ ekran: "/video_ayar anlatici" }),
  "video ayarları": () => ({ ekran: "/video_ayar" }),
  "dikey bir video yap": () => ({ isler: [{ is: "video_ekle", bicim: "short" }] }),
  "yatay bir video yap": () => ({ isler: [{ is: "video_ekle", bicim: "video" }] }),
  "videolar kaç fps": () => ({ yanit: "Bütün videolar 60 fps (saniyede 60 kare) çıkıyor." }),
  dizi: () => ({ ekran: "/dizi" }), "çeviri": () => ({ ekran: "/ceviri" }), "/otopilot": () => ({ ekran: "/otopilot" }),
  "kaç kişi beğenmedi": () => ({ yanit: "Beğenmeyenlerin sayısını ben okumuyorum. YouTube bu sayıyı yalnız sana gösterir: YouTube Studio'da videoyu aç, Analiz bölümüne bak. Beğeni sayısı için \"son video kaç beğeni aldı\" yaz." }),
  "konuşma hızı": () => ({ yanit: "Konuşma hızının ayrı bir ayarı yok, sözün hızını sahnenin süresine göre ben ayarlıyorum. Daha sakin bir anlatım için \"anlatıcıyı seç\" yaz, Huzur'u seç." }),
  "kapak karesi": () => ({ yanit: "Kapak videonun kendi karelerinden seçilir, içinde kişi olmasın diye bir ayarım yok. Kapağın yazısını değiştirebilirim: \"kapağı değiştir\" yaz." }),
  "süre sınırı": () => ({ yanit: "Tek video en çok 30 saniye olabiliyor. \"30 saniyelik video yap\" yazarsan en uzununu hazırlarım. Daha da uzunu için bölümleri tek filmde birleştiririm: \"film yap\" yaz." }),
  "soru soracağım": () => ({ yanit: "Sor, dinliyorum." }),
  "film yap": () => ({ ekran: "/film" }),
  "podu kim açtı": () => ({ yanit: "Pod kendi kafasına göre açılmaz. Üç yoldan açılır: sen düğmesine basınca, otopilotun saati gelince ya da günün deneme saatlerinde. Şimdi açık mı diye bakmak için \"pod açık mı\" yaz." }),
  "müzik ayarı": () => ({ ekran: "/video_ayar anlatici" }),
  "okunuşu düzelt": () => ({ ekran: "/telaffuz" }),
  "tarzları göster": () => ({ ekran: "/uret_sihirbaz" }),
  "bitince haber ver": () => ({ yanit: "Video bitince sana kendiliğinden yazıyorum. Sessiz saatlerde mesaj yine gelir, yalnız telefonun ötmez." }),
  "ekranda hata var": () => ({ ekran: "/kusur ekran ekranda hata var" }),
  "/sosyal videolar": () => ({ ekran: "/sosyal videolar" }),
  "/ilham": () => ({ ekran: "/ilham" }),
  "geri al": () => ({ yanit: "Son mesajlarında geri alabileceğim bir ayar değişikliği yok. Neyi geri alayım, adıyla yaz." }),
  "yanlış bastım": () => ({ yanit: "Sorun değil. Para, silme ve yayın işleri onay düğmesine basmadan olmaz. Değişen bir ayar varsa \"geri al\" yaz." }),
  "şaka yaptım": () => ({ yanit: "Tamam, takılmadım." }),
  "ağız sesle uyuşmuyor": (d) => ({ isler: [{ is: "sorun_bildir", id: String(d.gecmis.find((k) => !["hata", "silindi"].includes(k.durum))?.id || ""), metin: "ağız sesle uyuşmuyor" }] }),
  berbatsın: () => ({ yanit: "Kusura bakma. Neyi yanlış yaptığımı bir cümleyle yaz, düzelteyim. Kötü olan videoysa \"beğenmedim\" yaz." }),
  tamam: () => ({ yanit: "Tamam." }),
  "moralim bozuk": () => ({ yanit: "Anlıyorum, böyle günler oluyor. Sen dinlen, bir şey lazım olursa yaz." }),
};
/** Başka dosyada karşılığı olmayan düz sözlerin işi (ayar_sozu.js ile aynı biçimde); yoksa null. */
export function niyetIsi(metin, d) {
  const x = String(metin).trim().toLocaleLowerCase("tr"), [, saat] = x.match(/^her gün saat (\d{1,2}) da yayınla$/) || [];
  return saat ? { isler: [{ is: "yayin_takvimi", deger: saat }] } : Object.hasOwn(SONUC, x) ? SONUC[x](d) : null;
}
const TARZI = /korku|korkunc|komik|duygusal|huzun|gerilim|macera|romantik|masal/, SORAR = new Set("MI NE NEDEN NASIL NEKADAR NEZAMAN NEREDE HANGI KIM NEOLDU NEOLUR".split(" "));
/**
 * "Komik bi kedi videosu çek", "yaşlı adamla köpeğinin dostluğu olsun": içinde botun işlerinden olmayan en az iki söz (video deniyorsa bir) ve sonda yap, çek, olsun.
 * "Kedi ile köpek kavga etsin", "ormanda kaybolan kız", "bir çocuğun inci bulması" da konudur; botun bir işini de anlatıyorsa sayılmaz.
 */
export function anlatilanVideo(metin) {
  const { l, acikta, x } = kavramlar(metin), sozler = x.split(" "), video = l.includes("VIDEO") || l.includes("SENARYO");
  if (sozler.length > 25 || l.some((k) => SORAR.has(k))) return false;
  if (/(?:^|[ .])(?:YAP\.e|OL\.e|ISTE\.o)$/.test(l.at(-1) || "")) return acikta + Number(TARZI.test(x)) >= (video ? 1 : 2);
  return acikta >= 2 && sozler.length >= 3 && !l.some((k) => BELIRGIN.has(k.split(".")[0]) && k !== "SENARYO") && /(?:[a-z]{2}s[iu]n|m[ae]s[iu]|(?<!^| )(?:[bcfghjklmnprstvyz]|[aeiu]d)[ae]n (?:bir |bi )?[a-z]{3,}(?<![iu]m))$/.test(x) && !/(?:^| )(?:birden|zaten|hemen|aynen|bazen|tamamen|resmen|[a-z]*[aeiu]rken) [a-z]+$/.test(x);
}
// Düz sözü tek başına yetmeyen anlamlar.
const ANLAM = {
  "bakiyem ne kadar": "bakiyem ne kadar, hesapta para kaldı mı",
  "ne yapabiliyorsun": "neler yapabiliyorsun, ne işe yararsın",
  "yayınlamadan önce bana sor": "yayınlamadan önce bana sor, ben görmeden yayınlama",
  "kendini tamir et": "bot bozulan yerini, kendini tamir etsin", "sonraki video ne zaman": "sonraki video saat kaçta çıkacak, ne zaman atacaksın", "son video ne zaman yayınlandı": "son video ne zaman yayınlanmıştı",
  "otopilotu aç": "otopilotu başlat, kendi kendine video yapmaya devam et", "yorumları göster": "yorumlar, izleyenler ne yazmış", "kuyruğu boşalt": "kuyruktaki işlerin hepsini sil",
  "altyazıyı kapat": "altyazı (ekrandaki yazılar) olmasın", "kuyruğu göster": "kuyruğu göster, yapılacak işler ne",
  "ağız sesle uyuşmuyor": "konuşurken ağzı oynamıyor, ses görüntüyle uyuşmuyor, önce ya da geç geliyor",
  "takvimi göster": "yayın takvimi, çıkış saatini erkene ya da sonraya al", "/ilham": "rakip kanallar ne yapıyor, onlara bak", yenilikler: "botta ne değişti, güncelleme geldi mi, hangi sürüm", "dün kaç video yüklendi": "dün ne çıktı, dün üretim oldu mu",
  "pod saatte kaç para": "pod (kart) saatte kaç para yakıyor", "video başına ne kadar harcıyoruz": "bir video kaça çıkıyor, daha ucuza olur mu", "son video kaç beğeni aldı": "videolar kaç beğeni aldı", "film yap": "bölümleri birleştirip tek uzun film yap",
  "etiketleri değiştir": "videonun açıklaması ve etiketleri (hashtag)", "geçmişi göster": "eski videoları göster", "okunuşu düzelt": "kelimeyi yanlış okuyor, okunuşunu düzelt", "podu kim açtı": "podu kim açtı, pod niye kendi kendine açıldı", "bugün kaç deneme kaldı": "bugün kaç deneme, üretim hakkı kaldı",
  "podu kapat": "podu (makineyi, sunucuyu, vds'yi) kapat", "pod açık mı": "pod (makine, sunucu, vds) açık mı, boşa para yazıyor mu", "kaç abonemiz var": "kaç abonemiz var, kaç kişi takip ediyor", "otopilotu kapat": "otopilotu kapat, bir süre kendi kendine video yapma", "otopilot açık mı": "otopilot açık mı, kendi kendine video yapıyor mu", "kapağı değiştir": "videonun kapak resmi değişsin",
  "sırada ne var": "sırada hangi videolar var, çıkacak videonun konusu ne", "yarın hangi video çıkacak": "yarına ne hazır, yarın ne çıkacak", "bana konu öner": "yeni video için fikir ver, ne yapalım", "video bitti mi": "video hazır mı, bitti mi, oldu mu", "son video ne durumda": "son video yüklendi mi, yayında mı, nasıl gidiyor",
  "ne oldu": "şu an ne oluyor, genel durum", "karne": "kanalın izlenme ve abone artışı, hangi videolar tuttu", "boşver": "vazgeçti, istemiyor, sonraya bıraktı", "berbatsın": "bota kızıyor, hakaret ediyor", "süper olmuş": "bota teşekkür, övgü", "tamam": "onaylıyor, anladım diyor",
  "moralim bozuk": "canı sıkkın, üzgün, yorgun", "beğenmedim": "son videoda görüntü, hareket, kişi ya da hikâye bozuk, video donuyor", "iptal": "süren üretimi durdur", "trend ne": "gündemde ne var, ne tutuyor", "dizi": "aynı hikâyenin devamı, yeni bölümü, dizi", "beni rahatsız etme": "çok mesaj atma, sus, telefonum ötmesin",
  "kaç hata düzelttin": "bot neyi düzeltti, düzeldi mi", "kodunda hata var mı": "bot bozuldu mu, çöktü mü, kodunda hata var mı", "yapamadıkların ne": "bot neyi düzeltemedi", "ekranda hata var": "bot, ekran ya da düğme bozuk", "geri al": "az önce yaptığın ayar değişikliğini geri al", "altyazı büyük olsun": "altyazının boyu, rengi, stili", "videolar çok kısa": "videoların süresi değişsin", "videoların kalitesi düşük": "videolar daha net olsun, çözünürlük, 1080p, 4K",
  "üretimi başlat": "podu açıp kuyruktakileri üret", "aynısını yap": "son videoyu baştan üret", "yeni özellik ekle bana": "bota yeni özellik", "/sosyal videolar": "videonun dosyasını indir", "son videoda ses çok kısık": "son videoda ses kısık, karışık, hızlı ya da kötü", "instagrama da at": "TikTok ya da Instagram'a da yükle", "kişinin yüzü değişiyor": "sahneler arasında yüz, saç ya da kıyafet değişiyor", "eli bozuk çıkmış": "el, parmak, kol, bacak ya da vücut bozuk", "yüzü bozuk çıkmış": "yüz, göz ya da saç bozuk", "/otopilot": "otopilotun ayarları, günleri, saatleri", "çeviri": "videoyu, başlığı ya da altyazıyı başka dile çevir", "onayları göster": "onay bekleyen video var mı", "son videonun linkini ver": "videonun linki, adresi",
};
// Sayı taşıyan düz sözler ("saat 8 de yayınla") yoktur: sayılı söz bu yoldan geçmez, sohbet okur.
const secilecek = birKez(() => [...new Set(kur().filter((n) => !n.yalniz && typeof n.soz === "string").map((n) => n.soz))]);
/** Kodun tanımadığı kısa sözün anlamını küçük modele listeden seçtiren istem. Satırlar numarasızdır: küçük model 111 satırın numarasını saymaya çalışıp yanılıyordu. Uzun bölüm hiç değişmez ve baştadır: Groq önbellekten okur, günlük haktan düşmez. */
const ANLAMLAR = birKez(() => `Topics a Turkish owner can mean when he writes to his video-making bot:
${secilecek().map((soz) => `- ${ANLAM[soz] || soz}`).join("\n")}

He writes one short message in everyday Turkish, with typos and slang. Which of these does he mean? Match by intent, not by words. Reply with that line copied exactly and nothing else. Reply 0 when none of them is what he wants: an idea, plot or character for a new video, small talk, a question about how or why something works, his own life, a request with details the line does not cover. Decide quickly.`);
export const niyetIstemi = (metin) => [{ role: "system", content: ANLAMLAR() }, { role: "user", content: metin }];
const ikili = (x) => new Set(Array.from(x.replace(/ /g, "")).map((c, i, t) => c + (t[i + 1] || "")).slice(0, -1));
const benzer = (x, y) => ((a, b) => (2 * [...a].filter((z) => b.has(z)).length) / (a.size + b.size || 1))(ikili(x), ikili(y));
/** Yazılan satırın düz sözü; 0 ya da listede olmayan yanıtta "". Model satırı bir ekle ("müzik kıs") ya da yarım yazabilir: açık ara en benzeyeni alınır. */
export function niyetOku(cevap) {
  const x = sade(String(cevap || "").split("\n")[0]);
  if (x.length < 3) return "";
  const l = secilecek().map((soz) => { const y = [sade(ANLAM[soz] || soz), sade(soz)]; return { soz, puan: y.includes(x) ? 2 : Math.max(...y.map((z) => benzer(x, z))) }; }).sort((a, b) => b.puan - a.puan);
  return l[0].puan === 2 || (l[0].puan >= 0.7 && l[0].puan - l[1].puan >= 0.1) ? l[0].soz : "";
}
// Ayarı değiştiren, kuyruğa iş ekleyen, silen ya da yayınlayan düz sözler (ilk ikisi kendi düğmesini beklemez, yerel/niyet_etki.mjs listeler). Modelin seçtiği anlam bunlardansa önce yakın anlamlarla birlikte sorulur: "alttaki yazıları kaldır" sözünde "son videoyu sil" seçebiliyor.
const DEGISTIREN = new Set(["müziği kapat", "müziği kıs", "müziği aç", "anlatıcı hep kadın olsun", "anlatıcı hep erkek olsun", "altyazıyı kapat", "altyazıyı aç", "bundan sonra dikey olsun", "bundan sonra yatay olsun", "yayınlamadan önce bana sor", "otopilotu kapat", "raporu sabah 9 da gönder", "aynısını yap", "yeni video yap", "dikey bir video yap", "yatay bir video yap", "son videoyu sil", "son videoyu gizle", "son videoyu yayınla", "kuyruğu boşalt", "iptal", "üretimi başlat", "otopilotu aç",
  "ağız sesle uyuşmuyor", "yüzü bozuk çıkmış", "eli bozuk çıkmış", "kişinin yüzü değişiyor"]); // son satır videoya kusur yazar: "ses tonu çok düz" sözüne model ağız kusuru yazdırmıştı
/** Sohbette söylenen söz ("tamam", "boşver"): düğmesi olmaz. */
export const sohbetSozu = (soz) => soz === "moralim bozuk" || kur().some((n) => n.soz === soz && n.sohbet);
/** Modelin seçtiği anlamın düğmesi. Aynı düz söze giden satırların adı ayrı olabilir ("Günde kaç video yapıyorum", "Otopilot açık mı"): söze en çok benzeyen, en çok yazılan ad. */
export const anlami = (soz) => ({ ad: ((l) => l.map((ad) => [l.filter((x) => x === ad).length / 10 + benzer(sade(ad), sade(soz)), ad]).sort((a, b) => b[0] - a[0])[0][1])(kur().filter((n) => n.soz === soz).map((n) => n.ad)), soz, ogren: true });
/** Modelin seçtiği anlam bir şeyi değiştirecekse, kodun yakın bulduklarının hiçbiri değilse ya da iki model ayrıldıysa (emin: false) sorulacak seçenekler (önce seçilen, sonra ötekiler), yoksa []. */
export const sorulacak = (soz, adaylar, emin) => (soz && (emin === false || DEGISTIREN.has(soz) || (adaylar.length && !adaylar.some((x) => x.soz === soz))) ? [anlami(soz), ...adaylar.filter((x) => x.soz !== soz)].slice(0, 3) : []);
const SORAN = /(?:^| )(?:ne|nerede|niye|kaç|hangi\p{L}*|m[ıiuü])(?= |$)|^karne$/u, NEDEN = /(?<!\p{L})(?:neden|ni[yç]e|ni[cç]in|nas[ıi]l)(?!\p{L})/iu, VIDEO_ISTE = /video\p{L}* (?:\p{L}+ )?(?:yap|haz[ıi]rla|[cç]ek|[uü]ret|olu[sş]tur)(?:s[ae]na|[ıiuü]ver|ar m[ıi]s[ıi]n)?$/iu;
// "Başlığa emoji koyma": yasaklanan şey için o şeyi yapan ekran açılmaz.
// "Yarına bi şey hazırla": iş isteyene soru yanıtı verilmez.
const ister = (metin) => kavramlar(sade(metin).split(" ").at(-1)).l.some((k) => /^(?:YAP|YAYINLA|YUKLE|KOY|SIL|KAPAT|BASLAT|DURDUR|DEGISTIR)\.e$/.test(k));
const yasak = (metin) => ((son) => /[a-z]{2}m[ae]$/.test(son) && kavramlar(son).l.some((k) => k.endsWith(".n")))(sade(metin).split(" ").at(-1));
/**
 * Seçilen anlamın türü söze uymuyorsa yanlıştır: neden ya da nasıl diye sorana emir ve şikâyet ("podu niye hep kapatıyosun" → "podu kapat"),
 * video isteyene soru ("yarına video hazırla" → "yarın hangi video çıkacak"). "Tavşanlı olsun" yeni video sayılırsa tavşanı kaybolur: onu sohbet okur. "Instagramı nasıl bağlarım" sorusunun yanıtı bağlama ekranıdır.
 */
// "Yanlış videoyu sildim" olmuş bitmiş bir işi anlatır, yeniden silmek istemez.
const SILINEN = /(?<!\p{L})(?:sil|iptal et|kaldır|kaldir)(?:di|dı|mi[sş]|mı[sş]|ti|tı)/iu;
export const yanitOlur = (metin, soz) => (SILINEN.test(metin) && / (?:sil|boşalt)$|^iptal$/.test(soz) ? false : / video yap$/.test(soz) && kavramlar(metin).acikta ? false : yasak(metin) ? /kapat$|gizle$|bana sor$|etme$/.test(soz) : SORAN.test(soz) ? !VIDEO_ISTE.test(metin.trim()) && !ister(metin) : !NEDEN.test(metin) || / bağla$/.test(soz));
const ANLATIM = /(?:m[iu]s|m[iu]st[iu]|[dt][iu]|[iu]yo?r?)$/, ISTEK = /(?:^| )(?:iste|isti|lazim|gerek|artik|bundan sonra|hep|neden|niye|nicin|nasil)/;
/** "Kedi köpeğe dönmüş", "kapak yanlış olmuş": olanı anlatır, iş istemez. Küçük model bunu sıradaki videonun senaryosunu değiştirmek sanıyordu. */
export function yalnizAnlatir(metin) {
  const x = sade(metin), sozler = x.split(" ").filter((s) => kavram(s) !== ""); // "öne al hadi": sondaki "hadi" yüklem değildir
  return sozler.length > 0 && sozler.length <= 8 && ANLATIM.test(sozler.at(-1)) && !ISTEK.test(x) && !kavramlar(metin).l.some((k) => /\.[emn]$|^(?:ONCEAL|GERIAL|GIZLE|SUS|ATLA|ARAVER|ACELE)$/.test(k));
}
const SORU_SONU = /(?:^| )(?:nasil|neden|niye|nicin|kac|hangi[a-z]*|nerede|nerde|ne (?:zaman|kadar))(?: [a-z]+){0,3}$/;
/** Yalnız soran kısa söz: "daha kaliteli ama ucuz nasıl olur", "altyazı niye kapalı". İçinde emir ya da hikâye varsa değildir. Sohbet modeli böyle bir söze kuyruktaki üç videonun kalitesini değiştirmişti. */
export function yalnizSorar(metin) {
  const x = sade(metin);
  if (x.split(" ").length > 8 || !SORU_SONU.test(x)) return false;
  const { l, acikta } = kavramlar(metin);
  return acikta <= 2 && !l.some((k) => k.endsWith(".e"));
}
/** Test için: bütün düz sözler ve düğme adları. */
export const niyetler = () => kur().map((n) => ({ ad: typeof n.ad === "function" ? n.ad("saat 8 de") : n.ad, soz: typeof n.soz === "function" ? n.soz("saat 8 de") : n.soz, gerek: n.gerek, olur: n.olur }));
export const kavramAdlari = () => new Set([...ISIM(), ...TAM(), ...FIIL()].map(([ad]) => ad));
