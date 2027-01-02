/**
 * Yanıtı botun kaydında duran günlük sorular: "bugün kaç video çıktı", "bu ay ne kadar harcadım", "sıradaki deneme kaçta", "kaç abonem var",
 * "son video kaç izlendi", "son videonun linkini at", "onay bekleyen var mı", "son videoda ne kusur vardı", "otopilot açık mı", "pod niye açılmadı". Küçük model bunlara tahmin ya da başka bilgi yazıyordu; cümleyi artık kod kurar.
 * Soru dar okunur: cümledeki her söz o sorunun sözlerinden olmalı. Böylece hikâye cümlesi, iş emri ve başka nesne sorusu buraya düşmez.
 */
import { VIDEO_AYAR } from "./ayar.js";
import { durumlar, hesaplar } from "./dusunme_yolu.js";
import { fikirleriOku } from "./fikir.js";
import { kaliteNotu, KUSURLAR } from "./inceleme.js";
import { kendiRaporu, RAPOR_GUN } from "./kendi_rapor.js";
import { kurCevabi, kurOku, kurSorusu, liraEkle } from "./kur.js";
import { defterim, yapamadi, yeri } from "./onarim.js";
import { otopilotAyari } from "./otopilot.js";
import { paylasMeta } from "./paylas.js";
import { gecmisOku, gun, ist, izlemeAdresi, kanalOku, kisa, para, say, tarih } from "./panel.js";
import { KART_SAAT } from "./runpod.js";
import { selamSozu, selamYaniti } from "./selam_sozu.js";
import { ad, donem, DONEM, GUN_MS, HAL, icinde, oku, sade, soz, SUSTU, yalniz } from "./soru_kalibi.js";
import { hesapOku, isOku } from "./sosyal_yayin.js";
import { videoCevabi, VIDEO_ISI, VIDEO_TURLERI } from "./video_sorusu.js";
import { yaziyiAc } from "./soz_defteri.js";

const EN_COK_SOZ = 9, BEKLEME_MS = 5000;
const VIDEO = "video(?:m|muz|lar|larim|larimiz|yu|nun|su)?";
const SORU_EKI = "(?:mi|mu)?";
const CIKTI = `(?:yuklen(?:di|mis)|yukledi[kn]?|yayinlan(?:di|mis)|yayinladi[kn]?|yayina girdi|paylasil(?:di|mis)|paylasti[kn]?|cik(?:ti|mis)|cikardi[kn]?|bit(?:ti|mis)|uretil(?:di|mis)|uretti[kn]?|yap(?:ti[kn]?|tim|ildi|ilmis|mis)|ati?l?di[kn]?|atti[kn]?)${SORU_EKI}`;
const GITTI = `harca(?:di[mkn]?|nan|nmis|ndi|ma(?:m|miz)?|misi[mz])?|masraf(?:im|imiz)?|gider(?:im|imiz)?|gitti|gitmis|yaktik?|yakmisiz|tuttu|tutmus|odedi[mk]|yedi`;
const GIDER = "gider|gidecek|gidiyo?r?|harcar(?:iz|im)?|harcayaca(?:giz|gim)|harciyo(?:ruz|rum|z|m)|harcanir|harcaniyo?r?|yakar(?:iz)?|yakiyo(?:ruz|z|r)?|tutar|tutacak|tutuyo?r?|yiyo?r?", NE_KADARDA = "gunde|gunluk|haftada|haftalik|ayda|aylik|yarin|bu ay|bu hafta|(?:ay|hafta) sonuna kadar";
const PODA = "pod(?:a|lar|lara)?|vds(?:ye|ya)?|sunucu(?:ya)?|runpod(?:a)?";
const DENEME = "deneme(?:ler|nin|si|miz|leri)?", SAATI = "ne zaman|kacta|saat kacta|saati? kac";
const KODUN = "(?:kendi )?kod(?:un|unda|larin|larinda)|sende|botta|botun(?:da)?|kendinde|bir yerin(?:de)?";
const DENEME_ADI = "deneme(?:ler|si|leri)?";
const ABONE = "abone(?:m|miz|ler|lerim|lerimiz|si|miz)?", IZLENME = "izlenme(?:m|miz|ler|lerim|lerimiz|si)?";
const IZLENDI = `izlen(?:di|mis)${SORU_EKI}`, KUSUR = "(?:kusur|hata|sorun|bozukluk)(?:u|si|lar|lari|lu)?";

const BITTI = "(?:yuklendi|yayinlandi|yayinda|cikti|bitti|hazir|onayda|herkese acik|yayina girdi) ?m[iu]";
const OTOPILOT = "otopilot(?:um|umuz|un)?", CALISIR = "(?:acik|kapali|kapandi|durdu|aktif|calisiyo?r?|calisiyor|duruyo?r?) ?m[iu]", BAGLI = "(?:koptu|kopmus|kopuk|gitti|kapandi|bagli|var) ?m[iu]";
const YERLER = { tiktok: "TikTok", instagram: "Instagram" }, YERE = "(?:youtub(?:e|ea|a|da)|youtube ?(?:a|ye|da)|tiktok ?(?:a|ta|da)|insta(?:gram)? ?(?:a|da|ya))", ULASTI = "(?:(?:gidiyo|atiyo|atiliyo|yukluyo|yukleniyo|paylasiyo|paylasiliyo)r?|gitti|gonderildi|yuklendi|atildi|paylasildi|yayinlandi|cikti|dustu|yayinda|yukledin|attin|gonderdin|paylastin|yukledik|attik|paylastik) ?m[iu](?:sun|yuz)?";
const YENILE = "degistir(?:sene|sen|ir misin|elim)?|duzelt(?:sene|ir misin)?|yenile(?:sene|r misin)?|guzellestir(?:sene)?|kotu(?:ydu|ymus)?|begenmedim|olmamis|sevmedim|oner(?:sene|ir misin)?|bul(?:sana|ur musun)?|yaz(?:sana|ar misin)?";
const HAFTA = "(?:(?:bu|gecen|son) )?hafta(?:yi|miz|dan)?", GECTI = "gitti|gecti|gidiyo?r?|geciyo?r?|gecmis|gitmis|gidiyoruz|gidiyoz", ASAMA = "(?:hangi|kacinci|kac) (?:sahne|parca|asama)(?:de|da)?(?:yiz|siniz|sin|sin|yim)?|ne asamada(?:yiz|sin)?";
const YORUM = "yorum(?:lar|lari|u)?", PARA = "para(?:m|miz)?|bakiye(?:m|miz)?|kredi(?:m|miz)?", KANAL_ADI = "ad(?:i|ini)|ism(?:i|ini)|isim", ADRES = "link(?:i|ini)?|adres(?:i|ini)|url(?:si|sini)?", MESGUL = "(?:bos|mesgul|musait) ?m[iu](?:sun|sin)?", KALAN = "kac (?:dakika|dk|saat)(?:si)?|ne kadar";
const ONARDI = "(?:duzelttin|onardin|tamir ettin|cozdun|duzeltmissin|onarmissin)", OGRENDI = "(?:ogrendin|ogrenmissin|ogrendin mi)", YAPTI = "(?:yaptin|yapmissin|neler oldu|ne oldu|ozet(?:i)?)";
const HEDEF = /(?:^| )(\d{2,7}|\d{1,3} bin|bin) abone(?:ye|yi)? (?:.* )?(?:olur|oluruz|olacak|olacagiz|ulasir|ulasiriz|geliriz|geceriz|gecer|kaldi|kalmis|var)(?: |$)/;
const YAPIM = "(?:tut|cik|sur|bit|patl)[iu]yo?r?|(?:tut|cik|sur|bit)(?:ar|er)|surecek|surcek|para|dolar|maliyet(?:i)?|mal oluyo?r?|yapiliyo?r?|uretiliyo?r?|hazir oluyo?r?|(?:yaz|yak|harc)[iu]yo(?:r(?:uz|sun)?|z)?";
const YETER = "(?:yap|cikar(?:t)?|uret|cek)(?:ar|abil|ebil)?(?:ir|iyor?)?(?:iz|im|uz|um|z|m)?|cikar|yeter|olur|eder|cikiyo?r?|yapabilir(?:iz|im)|cekebilir(?:iz|im)|uretebilir(?:iz|im)|uretir(?:iz|im)";
// "Müzik açık mı", "altyazı nasıl şu an", "süre kaç": yeni videoların şimdiki ayarı. [Mert'in sözü, ayarın adı, panelde yazan adı]
const AYARI = [["muzik|muzigi", "muzik"], ["alt ?yazi(?:lar)?(?:si)?", "altyazi"], ["(?:video(?:nun|larin)? )?suresi|sure|(?:video(?:lar)? )?kac saniye(?:lik)?", "sure"], ["kalite(?:si)?|cozunurluk|cozunurlugu", "res"], ["anlatici(?:nin sesi)?|anlatan|okuyan", "anlatici"]];
// "Akşamki video hazır mı", "15 teki video noldu": o vakitte biten video ve günün kalan denemesi kayıtta. Saatler günün başından sayılır, 24'ten sonrası ertesi gündür.
const VAKTI = [["sabah", 4, 13, "sabah"], ["ogle", 11, 19, "öğlen"], ["aksam", 17, 28, "akşam"], ["gece", 20, 30, "gece"]], VIDEOSU = "video(?:su|sunu|nun|yu|m|muz)?";
const VAKIT_SOZU = "(?:bu )?(?:sabah|oglen?|aksam|gece)(?:ki)?|(?:saat )?\\d{1,2}(?: 00)? ?[dt][ae](?:ki)?|(?:saat )?\\d{1,2}(?: 00)?(?= videosu)", VAKIT_HALI = "(?:cikti|hazir|bitti|yuklendi|yayinlandi|yayinda|basladi|geldi|oldu|uretildi) ?m[iu]|(?:cikmadi|bitmedi|gelmedi) ?m[iu]|noldu|ne oldu|ne durumda|nasil(?: oldu| olmus| cikti| cikmis)?|nerde|nerede|ne alemde";
const TURLER = {
  ayarHali: (x) => AYARI.some(([k]) => soz(k).test(x) && yalniz(k, "(?:acik|kapali|var|yok) ?m[iu]|nasil|ne(?: durumda)?|hangisi|kac|su an(?:da|ki)?|simdi(?:ki)?|ayarli|yeni videolar(?:da|in)?|videolar(?:da|in)?|secili|ayari|olarak|duruyo?r?").test(x) && /(?:^| )(?:nasil|ne|hangisi|kac|m[iu]|(?:acik|kapali|var|yok)m[iu])(?= |$)/.test(x)),
  adet: (x) => soz(DONEM).test(x) && soz(VIDEO).test(x) && soz(CIKTI).test(x) && /(?:^| )kac|m[iu](?: |$)/u.test(x) &&
    yalniz(DONEM, VIDEO, CIKTI, "kac", "mi|mu", "hic", "youtubea?|kanala").test(x),
  // "Bu ay kaç dolar gider", "günde ne kadar yakıyoruz": harcanan değil, bu hızla gidecek olan sorulur.
  gidecek: (x) => soz("kac|ne kadar").test(x) && new RegExp(`(?:^| )(?:${GIDER})(?: (?:boyle giderse|kanka|abi|ya|acaba|ki))?$`, "u").test(x) && soz(NE_KADARDA).test(x) && yalniz(NE_KADARDA, GIDER, VIDEO, "kac|ne kadar|para|dolar|lira|tl|boyle giderse|daha|videolara|videoya|pod(?:a|lara)?|vds(?:ye|ya)?|runpoda?|bize|bizden").test(x),
  harcama: (x) => (soz(DONEM).test(x) || soz(PODA).test(x) && !soz("gider(?:im|imiz)?|videoya|videonun|saatte|saat").test(x)) && soz(GITTI).test(x) && /(?:^| )(?:kac|ne)(?: |$)/u.test(x) &&
    yalniz(DONEM, GITTI, VIDEO, "kac|ne|kadar|para|dolar|dolari?|lira(?:m|miz)?|tl|videolara|videoya|oldu|var|simdiye kadar|bugune kadar", PODA).test(x),
  paraNeden: (x) => soz("ni[yc]e|neden|nereye").test(x) && soz(PARA).test(x) && yalniz("ni[yc]e|neden|nereye", PARA, "bu kadar|cok|hemen|hizli", "dustu|dusmus|dusuyo?r?|azaldi|azalmis|azaliyo?r?|gitti|gidiyo?r?|gitmis|eksildi|eksiliyo?r?|bitti|bitmis|bitiyo?r?").test(x),
  // "Pod ne zaman açılacak", "otopilot ne zaman üretecek", "bugün üretim var mı": saatleri denemelerin ve otopilotun ayarında.
  kurulu: (x) => soz("pod|vds|otopilot|uretim").test(x) && (soz("ne zaman|kacta|saat kacta").test(x) && soz("acilacak|acilir|uretecek|uretir|baslayacak|baslar|calisacak|yapacak").test(x) || soz("bugun|aksam|yarin").test(x) && soz("var ?m[iu]|yapilacak ?m[iu]|olacak ?m[iu]").test(x)) &&
    yalniz("pod|vds|otopilot|uretim", "ne zaman|kacta|saat kacta", "acilacak|acilir|uretecek|uretir|baslayacak|baslar|calisacak|yapacak", "bugun|aksam|yarin", "(?:var|yapilacak|olacak) ?m[iu]", "bir daha|tekrar|yine|video|sonraki|siradaki").test(x),
  podSon: (x) => soz("pod|vds").test(x) && soz("en son|son").test(x) && soz("ne zaman|kacta").test(x) && yalniz("pod|vds", "en son|son", "ne zaman|kacta", "acildi|acilmis|acilmisti|actin|calisti").test(x),
  deneme: (x) => soz(DENEME).test(x) && (soz(SAATI).test(x) || /(?:^| )kac(?: video)? (?:deneme )?(?:kaldi|var)(?: |$)|(?:^| )var(?: ?m[iu])(?: |$)/u.test(x)) &&
    yalniz(DENEME, SAATI, VIDEO, "bugun(?:ku)?|yarin(?:ki)?|aksam(?:ki)?|sabah(?:ki)?|oglen(?:ki)?", "siradaki|sonraki|diger|oteki|yeni|[123]|ilk|ikinci|ucuncu", "kac|kaldi|daha|hala|var(?: ?m[iu])?|olacak|yapilacak|baslayacak|baslar|cikacak|gelecek").test(x),
  kanal: (x) => (soz(ABONE).test(x) || soz(IZLENME).test(x) || soz(`(?:${DONEM}) ${VIDEO}`).test(x) && soz(IZLENDI).test(x) && !/(?:bugun|dun|gun|hafta|ay)k[iu]/.test(x)) && /(?:^| )(?:kac|ne kadar)(?: |$)|(?:artti|geldi|var|oldu|artmis|gelmis|dustu|dusmus|dusuyo?r?|azaldi|azalmis|azaliyo?r?|kaybetti[mk]|kaybetmisiz) ?m[iu](?: |$)|sayi/u.test(x) &&
    yalniz(DONEM, ABONE, IZLENME, IZLENDI, VIDEO, "abone sayi(?:m|si|miz)|izlenme sayi(?:m|si|miz)|sayi(?:m|si|miz)", "kanal(?:im|imiz|in|da|imda|imizin|imin)?|youtube ?da", "(?:var|oldu|olduk|olmus|olmusuz|artti|artmis|geldi|gelmis|kazandi[mk]|aldi[mk]|almisiz|dustu|dusmus|dusuyo?r?|azaldi|azalmis|azaliyo?r?|kaybetti[mk]|kaybetmisiz)(?: ?m[iu])?", "kac|ne kadar|ne|hic|kisi").test(x),
  son: (x) => (soz(`son(?:uncu)? ${VIDEO}|son (?:biten|cikan|uretilen) ${VIDEO}`).test(x) && soz(`${BITTI}|ne (?:oldu|durumda)`).test(x) || /(?:^| )en son (?:ne|hangi video) (?:uretildi|cikti|bitti|yapildi)(?: |$)/u.test(x)) &&
    yalniz("en son|son|sonuncu|biten|cikan|uretilen", VIDEO, BITTI, "ne oldu|ne durumda|ne|hangi|uretildi|cikti|bitti|yapildi", "youtubea?|kanala|hala").test(x),
  bitti: (x) => new RegExp(`(?:^| )(?:uretim|${VIDEO}) (?:hala |daha )?(?:bitti|hazir) ?m[iu](?: (?:la|lan|ya|abi|kanka|artik))?$`, "u").test(x) && yalniz("uretim", VIDEO, "(?:bitti|hazir) ?m[iu]", "hala|daha|artik").test(x),
  ulasti: (x) => soz(YERE).test(x) && soz(ULASTI).test(x) && yalniz(YERE, ULASTI, VIDEO, "en son|son|sonuncu", "hala|daha").test(x) || new RegExp(`^(?:${VIDEO}) (?:yuklendi|yayinlandi|paylasildi) ?m[iu]$`, "u").test(x),
  link: (x) => soz(`son(?:uncu)? (?:(?:biten|cikan|yuklenen|yayinlanan) )?${VIDEO}`).test(x) && soz("link(?:i|ini)?|adres(?:i|ini)|url(?:si|sini)?").test(x) &&
    yalniz("en son|son|sonuncu|biten|cikan|yuklenen|yayinlanan", VIDEO, "link(?:i|ini)?|adres(?:i|ini)|url(?:si|sini)?", "youtube", "at|atsana|ver|versene|yolla|yollasana|gonder|gondersene|ne|nerede|lazim|var mi").test(x) ||
    /^(?:hadi |ya )?(?:(?:en )?son video(?:yu|mu|muzu)? (?:goster(?:sene)?|izlet(?:sene)?|(?:bi )?izle(?:yeyim|yim|yelim))|(?:son )?videoyu bana (?:at|yolla|gonder)(?:sana|sene)?|bana (?:son )?videoyu (?:at|yolla|gonder|goster|izlet)(?:sana|sene)?)$/.test(x),
  onay: (x) => soz("onay(?:imi|ini|da|a)?").test(x) && /(?:^| )(?:kac|hangi|hangileri|neler|ne)(?: |$)|(?:var|bekliyor) ?m[iu](?: |$)/u.test(x) && soz("bekl(?:eyen|eyenler|eyenim|iyor)(?: ?m[iu])?|onayda").test(x) &&
    yalniz("onay(?:imi|ini|da|a)?", "bekl(?:eyen|eyenler|eyenim|iyor)(?: ?m[iu])?", VIDEO, "kac|hangi|hangileri|neler|ne|hala|baska", "var(?: ?m[iu])?").test(x),
  yaptigi: (x) => soz(`${ONARDI}|${OGRENDI}|${YAPTI}`).test(x) && soz(`${DONEM}|en son|son`).test(x) && soz("ne|neyi|neler|neleri|hangi|ozet(?:i)?").test(x) &&
    yalniz(DONEM, "en son|son", ONARDI, OGRENDI, YAPTI, "ne|neyi|neler|neleri|hangi|yeni|sen", "hata(?:yi|lari|ni|larini)?", "kendin(?:de|i)|kodun(?:da|u)|kodundaki|botta").test(x),
  onarimSayisi: (x) => soz("kac").test(x) && soz(`${ONARDI}|kapattin`).test(x) && yalniz("kac", "tane", ONARDI, "kapattin", "hata|hatayi|kusur|sorun|is", DONEM, "kodunda|kendinde|botta").test(x) ||
    soz("kendin(?:i)?").test(x) && soz("gelistirdin ?m[iu]").test(x) && yalniz("kendin(?:i)?", "gelistirdin ?m[iu]", DONEM, "hic|en son").test(x),
  otopilot: (x) => soz(OTOPILOT).test(x) && soz(`${CALISIR}|ne durumda`).test(x) && yalniz(OTOPILOT, CALISIR, "ne durumda", "hala|daha").test(x),
  baglanti: (x) => soz("youtube(?:un|umuz)?").test(x) && soz(`${BAGLI}|${CALISIR}`).test(x) && yalniz("youtube(?:un|umuz)?", BAGLI, CALISIR, "baglanti(?:si|miz|m)?|oturum(?:u|umuz)?|hesab(?:i|im|imiz)|hesap", "hala|daha|yine").test(x) ||
    soz("izn(?:i|im|imiz)|oturum(?:u)?|baglanti(?:si)?").test(x) && soz("ne zaman|kac gun").test(x) && yalniz("youtube(?:un)?", "izn(?:i|im|imiz)|oturum(?:u)?|baglanti(?:si)?", "ne zaman|kac gun|sonra", "biter|bitiyo?r?|bitecek|doluyo?r?|dolar|dolacak|kaldi|kopar").test(x),
  acilmadi: (x) => soz("ni[yc]e|neden").test(x) && soz(`pod(?:u|lar)?|vds|sunucu|${DENEME}|bugun(?:ku)?`).test(x) && soz("acilmadi|acilmiyo?r?|acilmamis|olmadi|olmamis|yapilmadi|baslamadi|cikmadi|gecikti|gelmedi|uretilmedi").test(x) &&
    yalniz("pod(?:u|lar)?|vds|sunucu", DENEME, VIDEO, "bugun(?:ku)?|sabah(?:ki)?|aksam(?:ki)?|oglen(?:ki)?", "ni[yc]e|neden", "acilmadi|acilmiyo?r?|acilmamis|olmadi|olmamis|yapilmadi|baslamadi|cikmadi|gecikti|gelmedi|uretilmedi", "hala|daha").test(x),
  kusur: (x) => soz("son (?:biten |cikan )?video(?:da|daki|nun|muzda|mda)").test(x) && soz(KUSUR).test(x) && /(?:^| )(?:ne|neler|neydi|neymis|hangi|kac)(?: |$)|m[iu](?: |$)/u.test(x) &&
    yalniz("en son|son|biten|cikan", "video(?:da|daki|nun|muzda|mda)", KUSUR, "ne|neler|neydi|neymis|hangi|kac|hic|mi|mu", "(?:var|vardi|varmis|cikti|cikmis|buldun|gordun|bulundu)(?: ?m[iu])?").test(x),
  yapilanlar: (x) => soz("konu(?:lar|lari|yu)?|videolar(?:i)?").test(x) && soz("hangi|ne|neler|neleri").test(x) && soz("yapti[mk]|yaptin|yapmisiz|yapildi|uretti[mk]|cikardi[mk]|atti[mk]|isledi[mk]").test(x) &&
    yalniz(DONEM, "en son|son|bugune kadar", "konu(?:lar|lari|yu)?|videolar(?:i)?", "hangi|ne|neler|neleri", "yapti[mk]|yaptin|yapmisiz|yapildi|uretti[mk]|cikardi[mk]|atti[mk]|isledi[mk]").test(x),
  taslak: (x) => soz("taslak(?:lar|ta)?|(?:yarim|yarida) kal(?:an|mis)").test(x) && soz("var(?: ?m[iu])?|ne|neler|kac|hangi|hangileri").test(x) && yalniz("taslak(?:lar|ta)?|(?:yarim|yarida) kal(?:an|mis)", "is|isler|senaryo(?:lar)?", VIDEO, "var(?: ?m[iu])?|ne|neler|kac|hangi|hangileri|baska").test(x),
  aboneHedefi: (x) => HEDEF.test(x) && (soz("ne zaman|kac gun(?:de|e)?|ne kadar sure(?:de)?").test(x) && x.split(" ").length < 8 || /abone(?:ye|yi)? (?:daha )?(?:kac(?: abone| kisi)?|ne kadar) (?:daha )?(?:kaldi|kalmis|var)$/.test(x)),
  fikirler: (x) => /(?:^| )kac (?:tane )?(?:fikir|fikrim(?:iz)?)(?: |$)/.test(x) && yalniz("kac", "fikir|fikrim(?:iz)?", "defter(?:de|imde|inde|imizde)?", "var|kaldi|birikti|kayitli").test(x),
  yedek: (x) => soz("yedek|yedegi(?:m|miz)?").test(x) && soz("ne zaman|en son").test(x) && yalniz("yedek|yedegi(?:m|miz)?", "ne zaman|en son|son", "alindi|aldin|alinmis|almissin|yapildi").test(x),
  // "Dünkü denemeler nasıldı", "15 denemesi başladı mı": hangi videoların çıktığı ve podun açılıp açılmadığı kayıtta.
  denemeler: (x) => soz(DENEME_ADI).test(x) && soz("nasil(?:di)?|ne oldu|nasil gecti|ne durumda|(?:basladi|bitti|cikti|oldu|yapildi|acildi|tamam) ?m[iu]").test(x) &&
    yalniz(DENEME_ADI, DONEM, VIDEO, "(?:saat )?\\d{1,2}|sabah(?:ki)?|oglen(?:ki)?|aksam(?:ki)?|son", "nasil(?:di)?|ne oldu|nasil gecti|ne durumda|(?:basladi|bitti|cikti|oldu|yapildi|acildi|tamam) ?m[iu]", "hala|daha").test(x),
  herSey: (x) => x.length < 50 && (yalniz("her ?sey", "yolunda|tamam|iyi|normal|duzgun", "m[iu]|gidiyo?r?|calisiyo?r?").test(x) && /m[iu](?: |$)/.test(x) && /her ?sey/.test(x) || soz("sikinti|sorun|problem|aksilik").test(x) && yalniz("sikinti|sorun|problem|aksilik", "var|yok|bir|herhangi|hic|sende|bot(?:ta)?|sistem(?:de)?", "m[iu]|demi|degil mi").test(x) && /var ?m[iu]|yok ?(?:m[iu]|demi|degil mi)/.test(x) ||
    soz("sistem|bot").test(x) && yalniz("sistem|bot", "calisiyo?r?|ayakta|iyi|saglam", "m[iu]|hala|duzgun").test(x) && /m[iu](?: |$)/.test(x)),
  kendiHali: (x) => soz("takildigin|cozemedigin|yapamadigin").test(x) && /var ?m[iu]/.test(x) && yalniz("takildigin|cozemedigin|yapamadigin", "sey|is|yer|konu", "var ?m[iu]", "herhangi|hic|su anda").test(x) || soz(KODUN).test(x) && soz("hata(?:lar)?|bug|sorun|bozuk(?:luk)?|temiz|saglam").test(x) && yalniz(KODUN, "hata(?:lar)?|bug|sorun|bozuk(?:luk)?|temiz|saglam", "var|yok|kac|hic|yer|kaldi|hala", "m[iu]|ne|neler").test(x) ||
    soz("kendin(?:i|de)|kodun(?:u|daki)?|botu").test(x) && soz("(?:duzelttin|onardin) ?m[iu]").test(x) && yalniz("kendin(?:i|de)|kodun(?:u|daki)?|botu", "(?:duzelttin|onardin) ?m[iu]", "hata(?:yi|lari)|hic").test(x) ||
    soz("duzelttigin|onardigin|cozdugun").test(x) && yalniz("en son|son", "duzelttigin|onardigin|cozdugun", "sey|hata|is|ne|neydi|hangisi|hangisiydi").test(x),
  anahtarSuresi: (x) => soz("anahtar(?:lar|larin|larimin|in|im)?").test(x) && soz("sure(?:si|leri)|ne zaman").test(x) && yalniz("anahtar(?:lar|larin|larimin|in|im)?", "sure(?:si|leri)|ne zaman|ne kadar", "dol(?:uyo?r?|du|acak|mus)|bit(?:iyo?r?|ti|ecek|er)|kaldi|var", "m[iu]").test(x),
  // "Dün attığın videonun başlığı kötüydü değiştirsene": yeni başlık yazılmamış, bot "ne olsun" diye sormaz, üç öneriyle gelir.
  yeniBaslik: (x) => soz("bas(?:lik|ligi|ligini|ligin|liga)").test(x) && soz(YENILE).test(x) && soz("video(?:nun|muzun|mun|ya|da)?").test(x) && soz(`${DONEM}|en son|son|attigin|yukledigin|yayindaki`).test(x) &&
    yalniz(DONEM, "en son|son|cikan|biten|yuklenen|attigin|attigimiz|yukledigin|yukledigimiz|yayindaki", "video(?:nun|muzun|mun|ya|da)?", "bas(?:lik|ligi|ligini|ligin|liga)", YENILE, "cok|hic|daha|iyi|guzel|yeni|baska|uc|onu|bunu|hadi|ve|lutfen").test(x),
  yorumlar: (x) => soz(YORUM).test(x) && soz("en (?:iyi|guzel|kotu|komik|cok begenilen)").test(x) && yalniz(YORUM, "en (?:iyi|guzel|kotu|komik|cok begenilen)", "hangisi|hangi|ne|neydi|olan|gelen").test(x) || soz(YORUM).test(x) && soz("kim|kimler|ne|neler|yeni|son|kac|okunmamis|(?:var|geldi|gelmis) ?m[iu]").test(x) && yalniz(YORUM, "kim|kimler|kimse|ne|neler|yeni|en son|son|kac|kac kisi|okunmamis|hic", DONEM, "(?:var|geldi|gelmis|yazdi|yazmis|yapti|yapmis|atti|atmis|yazildi|yazilmis)(?: ?m[iu])?", "kanala|youtubea?").test(x),
  hafta: (x) => soz(HAFTA).test(x) && (soz("nasil").test(x) && soz(GECTI).test(x) || soz("ozet(?:i|le)?|ozetle(?:sene|r m[iu]s[iu]n)|iyi(?:ydi)?|kotu(?:ydu)?").test(x)) &&
    yalniz(HAFTA, "nasil|daha|m[iu](?:ydi|ydu)?", GECTI, "ozet(?:i|le)?|ozetle(?:sene|r m[iu]s[iu]n)|iyi(?:ydi)?|kotu(?:ydu)?", "kanal(?:da|in|imiz|im)?|izlenme(?:ler|leri|si|miz)?|videolar|abone").test(x),
  suan: (x) => soz(ASAMA).test(x) && yalniz(ASAMA, VIDEO, "videonun|uretim(?:in)?|su an(?:da|ki)?|simdiki|bu|daha|hala", "yapiyo(?:n|sun|rsun)|ciziyo(?:n|sun|rsun)|ciziliyo?r?|kaldik|kaldin").test(x) || soz(MESGUL).test(x) && yalniz(MESGUL, "sen|su anda|hala").test(x) || /su ?an|simdi/.test(x) && soz("yapiyo(?:n|sun|rsun)").test(x) && yalniz("su anda", "ne|neler", "yapiyo(?:n|sun|rsun)", "sen").test(x) ||
    soz(KALAN).test(x) && (soz("bitmesine|bitmeye").test(x) || soz(`uretim(?:in)?|${VIDEO}|dakika|dk`).test(x) && soz("kaldi|kalmis").test(x)) && yalniz(KALAN, "bitmesine|bitmeye", VIDEO, "videonun|uretim(?:in)?|bu", "kaldi|kalmis|var|daha|hala").test(x),
  podHali: (x) => /^pod (?:acik|kapali) mi$/.test(x),
  // "Bi video kaç para", "video kaç dakikada çıkıyo": bitmiş videoların ortalaması. Kaç saniyelik olduğu değil, yapımı sorulur.
  birVideo: (x) => soz(`video(?:nun|ya|yu|da|lar)?|videosu|yapim(?:i)?|maliyet(?:i)?`).test(x) && /kac|ne kadar/.test(x) && !/kac (?:tane )?(?:daha )?video/.test(x) && soz(YAPIM).test(x) && yalniz("bir|tek|1|her|ortalama|basina|bize|bana", "video(?:nun|ya|yu|da|lar|n)?", "kac|ne kadar|ne|kaca", YAPIM, "para|dolar|lira|tl|dakika(?:da|ya)?|dk(?:da|ya)?|saat(?:te)?|surede", "sence|genelde|normalde").test(x),
  // "10 dolar yüklesem kaç video çıkar", "bu parayla kaç video yaparız": bir günün ya da kuyruğun sayısı değil, paranın yettiği sorulur.
  kacVideo: (x) => /kac (?:tane )?(?:daha )?video/.test(x) && soz(YETER).test(x) && yalniz("kac|tane|daha", VIDEO, YETER, "\\d{1,4}(?: \\d{1,2})?|bu|kalan|elimizdeki|elimdeki|simdiki", "para(?:yla|ya|miz|m|mizla|mla|si)?|bakiye(?:yle|mizle|mle|ye|m|miz)?|dolar(?:la|a|lik)?|ile", "yuklesem|yuklersem|yuklesek|atsam|atarsam|olsa|varsa|koysam", "en fazla|en cok|bugun").test(x),
  // "Videolarda en çok hangi hata oluyo": son haftanın incelemesinden. Tek videonun kusuru "kusur" türündedir.
  kusurlar: (x) => (soz("videolar(?:da|in|daki|imizda)?").test(x) || soz("video(?:da|nun)").test(x) && soz("en cok|genelde|hep|surekli").test(x)) && soz(KUSUR).test(x) && soz("en cok|genelde|hep|surekli|ne|hangi|neler|kac").test(x) && yalniz("videolar(?:da|in|daki|imizda)?|video(?:da|nun)", KUSUR, "en cok|genelde|hep|surekli|ne|hangi|hangisi|neler|kac|tane", "(?:var|cikiyo?r?|oluyo?r?|yapiyo(?:r|n|sun|rsun)?|goruyo(?:n|sun|rsun)|gordun|buldun|cikti|oldu)(?: ?m[iu])?").test(x),
  hataOldu: (x) => soz(DONEM).test(x) && soz("hata(?:lar)?|sorun|ariza|aksilik").test(x) && yalniz(DONEM, "hata(?:lar)?|sorun|ariza|aksilik", "kac|ne|hangi|hic", "(?:var|vardi|oldu|olmus|cikti|cikmis|yasandi)(?: ?m[iu](?:ydi|ydu)?)?", "bot(?:ta|un)?|sen(?:de|in)?|uretim(?:de)?").test(x),
  kacGun: (x) => soz(PARA).test(x) && x.length < 50 && (soz("(?:ne kadar|kac) (?:paramiz|param|bakiyem|bakiyemiz|kredim)").test(x) && yalniz("ne kadar|kac", PARA, "var|kaldi|kalmis|simdi|su anda").test(x) || soz("yukleme(?:m|miz|k)|yukleyeyim").test(x) && yalniz(PARA, "yukleme(?:m|miz|k)|yukleyeyim", "lazim|gerek|gerekiyo?r?|sart", "m[iu]|ne zaman|daha").test(x)) ||
    soz(PARA).test(x) && soz("kac gun(?:luk)?|ne zaman").test(x) && yalniz(PARA, "kac gun(?:luk)?|ne zaman|daha|bu|kalan|elimizdeki|elimdeki|runpod(?:da|daki)?|boyle giderse", "kaldi|kalmis|var|yeter|yetiyo?r?|gider|dayanir|idare eder|biter|bitiyo?r?|bitecek").test(x),
  vakitli: (x) => soz(VIDEOSU).test(x) && soz(VAKIT_SOZU).test(x) && soz(VAKIT_HALI).test(x) && yalniz(VAKIT_SOZU, VIDEOSU, VAKIT_HALI, "bugun(?:ku)?|dun(?:ku)?|hala|daha|deneme").test(x),
  kanalAdi: (x) => soz("kanal(?:in|im|imin|imiz|imizin)?").test(x) && soz(`${KANAL_ADI}|${ADRES}`).test(x) && yalniz("kanal(?:in|im|imin|imiz|imizin)?|youtube", KANAL_ADI, ADRES, "ne|neydi|nedir|at|atsana|ver|versene|yolla|yollasana|gonder|gondersene|nerede|lazim|var mi").test(x),
  ...VIDEO_TURLERI,
};

const NELER = "ne|neler|nedir|hangileri|hangisi|kac|var(?: ?m[iu])?|goster|bak|bakayim";
const IZLENME_SAATI = "izlenme saati(?:miz)?|[34] ?(?:000|bin) saat(?:i|e)?", REKLAM = "reklam(?:lar|lardan|dan)?";
/** Yanıtı hazır bir ekranda duran kısa sorular. Küçük model bunlara tahmin yazıyordu; cümledeki her söz listede olmalı. */
const EKRAN_SORULARI = [
  ["/depolama", (x) => /disk|depo/.test(x) && (soz("disk(?:te|in|i)?|depo|depolama(?:da)?").test(x) && soz("dolu|doldu|bos|yer|ne kadar|kac gb|yer kaldi").test(x) && yalniz("disk(?:te|in|i)?|depo|depolama(?:da)?", "dolu|doldu|dolmus|bos|yer", "ne kadar|kac gb|kaldi|kalmis|var|m[iu]|daha|podun").test(x))],
  ["/sesim", (x) => /sesim|klon/.test(x) && (soz("sesim(?:i)?|klon ses(?:im)?").test(x) && soz("kayitli|kaydedildi|kaydettin|yuklu|hazir|var|duruyo?r?").test(x) && yalniz("benim|sesim(?:i)?|klon ses(?:im)?", "kayitli|kaydedildi|kaydettin|yuklu|hazir|var|duruyo?r?", "m[iu]|hala|sende|kayitlarda").test(x))],
  ["/muzigim", (x) => /muzi/.test(x) && (soz("muzi(?:gim|klerim|k listem)").test(x) && yalniz("muzi(?:gim|klerim|k listem)", "benim|kayitli|yuklu", NELER).test(x))],
  ["/dizi", (x) => /dizi/.test(x) && (soz("dizi(?:de|nin|m|miz|mizin|mizde)?").test(x) && soz("kacinci|kac").test(x) && yalniz("dizi(?:de|nin|m|miz|mizin|mizde)?", "kacinci|kac", "bolum(?:de|deyiz|deydik|u|undeyiz)?", "oldu|var|cikti|kaldik|en son|geldik|yaptik").test(x))],
  ["/kazanc", (x) => /hede/.test(x) && (soz("hede(?:f|fim|fimiz|fe|fimize)").test(x) && yalniz("hede(?:f|fim|fimiz|fe|fimize)", NELER, "abone|izlenme|ne kadar|kaldi|neydi|bizim|benim|kanalin").test(x))],
  ["/onarim ders", (x) => /ogren/.test(x) && /^(?:sen )?(?:(?:yeni|simdiye kadar|bugune kadar|sohbette|benden|sohbetten) )*(?:(?:ne(?:ler)?|neyi|neleri) (?:yeni )?ogrendin|(?:bi |bir )?sey(?:ler)? ogrendin ?mi|ogrendiklerin(?:i)?(?: (?:goster|ne|neler|yaz|say|listele))?)$/.test(x)],
  ["/yenilikler", (x) => /surum|guncelle|yenil|yeni|ogren/.test(x) && (yalniz("sen|sende|senin|en son|son", "surum(?:un|u)?", "ne zaman|ne|neler|hangi", "guncellendin|guncellendi|yenilendin|yeni(?:lik|likler)?|ogrendin|var|geldi|eklendi").test(x) && soz("surum(?:un|u)?|guncellendin|yenilendin|yenilik(?:ler)?|yeni (?:ne|neler)|ne(?:ler)? yeni|ogrendin").test(x) || soz("guncelleme(?:de|ler|lerde|n)?").test(x) && yalniz("son|en son|yeni", "guncelleme(?:de|ler|lerde|n)?", "bot(?:ta|un)?|sen(?:de|in)?", "ne|neler|ne zaman", "degisti|geldi|eklendi|var(?: ?m[iu])?|oldu").test(x))],
  ["/kazanc", (x) => /abone|izlenme|kazan/.test(x) && /^(?:(?:para|reklam) (?:kazanmak |almak )?icin )?(?:(?:daha )?(?:kac|ne kadar) (?:abone|izlenme)(?:ye)? (?:daha )?(?:lazim|gerek(?:iyo?r?|li)?)|ne (?:yapmam )?(?:lazim|gerek))$/.test(x)],
  ["/hatirlatici", (x) => /hatirlat/.test(x) && (soz("hatirlaticilar(?:im|i|imi)?|hatirlatmalar(?:im|i|imi)?").test(x) && yalniz("hatirlaticilar(?:im|i|imi)?|hatirlatmalar(?:im|i|imi)?", NELER, "benim|kurulu|bekleyen|listele|listesi|goster(?:sene)?").test(x) || soz("hatirlatacaktin|hatirlaticaktin|hatirlatacaksin|hatirlaticaksin").test(x) && yalniz("hatirlatacaktin|hatirlaticaktin|hatirlatacaksin|hatirlaticaksin", "ne|neyi|neleri|neler|hangilerini").test(x))],
  ["/kazanc", (x) => /para cek/.test(x) && yalniz("para|parayi", "cekebiliyo ?(?:muyuz|muyum)?|cekebiliyor muyuz|cekebilir miyiz|cekebilir miyim|cekebiliyoruz|cekecegiz|ceke(?:r|riz)", "youtube(?:dan)?|kanaldan", "ne zaman|m[iu]|muyuz|miyiz|artik").test(x)],
  ["/kazanc", (x) => /saat/.test(x) && soz(IZLENME_SAATI).test(x) && yalniz(IZLENME_SAATI, "kac|ne kadar|ne|nedir", "doldu|dolmus|oldu|olmus|kaldi|var|ulastik|gectik", "m[iu]|daha|kanalin|bizim").test(x)],
  ["/kazanc", (x) => /reklam|para/.test(x) && soz(`${REKLAM}|youtube(?:dan)?|kanaldan`).test(x) && soz("gelir(?:i|imiz)?|para|kazanc(?:i)?|acik|acildi|ne zaman").test(x) && yalniz(REKLAM, "youtube(?:dan)?|kanal(?:dan|da|in)?", "gelir(?:i|imiz)?|para|kazanc(?:i)?", "var|yok|geliyo?r?|aliyo(?:ruz|z)|acik|acildi|acilir|acilacak|baslar|baslayacak|ne zaman|ne kadar|kac", "m[iu](?:yiz|yuz)?|hic|daha|artik").test(x)],
  ["/bakiye", (x) => /bakiye|para|cuzdan/.test(x) && /^(?:(?:benim )?(?:bakiye(?:m|miz)?|param|paramiz|cuzdan)(?: (?:ne kadar|kac|ne|nedir|kac para|kac dolar))?(?: kaldi| var| oldu)?|(?:ne kadar|kac) (?:para(?:m|miz)?|bakiye(?:m|miz)?) (?:var|kaldi))$/.test(x)],
  ["/rapor", (x) => /rapor/.test(x) && (soz("rapor(?:u)?").test(x) && yalniz("rapor(?:u)?", "kisa|hizli|ufak|gunluk|gunun|bugunun|bugunku|bugun|aksamki|son", "ver(?:sene|ir misin)?|at(?:sana)?|goster|yaz(?:sana)?|hazirla|cikar|gelmedi|gelmemis|nerde|nerede|ne|hani|ni[yc]e|neden").test(x))],
  ["/trend", (x) => /trend/.test(x) && (soz("trend(?:ler|lerde|de)?").test(x) && yalniz("trend(?:ler|lerde|de)?", NELER, "bugun|olan|konu(?:lar)?").test(x))],
  ["/yorumlar", (x) => /yorum/.test(x) && (soz(`${YORUM}|yorumlara|yoruma`).test(x) && yalniz(YORUM, "yorumlara|yoruma", "cevap|yanit|cevapla|yanitla", "ver(?:din|dik|sene|elim|ir|iyo?r?sun|iyo ?mu ?sun)?|yaz(?:din|sana|ar|alim)?|misin", "m[iu]|hadi|gelen|yeni").test(x) && soz("cevap|yanit|cevapla|yanitla").test(x))],
];
export const ekranSorusu = (metin) => ((x) => (x.length < 60 && EKRAN_SORULARI.find(([, uyar]) => uyar(x))?.[0]) || "")(sade(metin));

const gunSaati = (t) => ist(t).toISOString().slice(11, 16);
/** Kendi kodunun hâli hata defterinden: bekleyen iş, yapılamayan iş ve bitirilen son iş. */
async function kendiHaliCumlesi(o) {
  const defter = await defterim(o.env).catch(() => []), ne = (k) => ad(yeri(k)), acik = defter.filter((k) => ["yeni", "deneniyor"].includes(k.durum)), kalan = defter.filter(yapamadi);
  const son = defter.filter((k) => ["onarildi", "eklendi"].includes(k.durum)).sort((a, b) => (b.degisti || b.son) - (a.degisti || a.son))[0];
  return [
    acik.length ? `Kodumda ${acik.length} iş bekliyor: ${acik.slice(0, 3).map(ne).join(", ")}.` : "Kodumda sırada bekleyen hata yok.",
    son ? `En son ${tarih(son.degisti || son.son)} ${ne(son)} işini bitirdim.` : "Defterimde bitmiş onarım yok.", kalan.length > 0 && `Yapamadığım ${kalan.length} iş duruyor, nedenleri: /onarim neden`,
  ];
}
/** Sorulan günün videoları adıyla, ardından o gün podun açılıp açılmadığı. */
async function denemelerCumlesi(o, metin, gecmis, d, uretilen, simdi) {
  const [, saat] = sade(metin).match(/(?:^| )(\d{1,2})(?: 00)? deneme/) || [], vakit = saat && `${saat.padStart(2, "0")}:00`;
  if (vakit && !soz("dun(?:ku)?").test(sade(metin)) && vakit > gunSaati(simdi)) return [`Saat ${vakit} denemesine daha var, şu an ${gunSaati(simdi)}.`, ...(await denemeCumlesi(o, simdi)).slice(-1)];
  const l = gecmis.filter((k) => icinde(d)(gun(k.ts))), bugun = d.son === gun(simdi);
  return [
    l.length ? `${d.ad} ${l.length} video sonuçlandı: ${l.slice(0, 4).map((k) => `${ad(k.baslik)} ${k.durum === "hata" ? "üretilemedi" : HAL[k.durum] || "kaydı eksik"} (${tarih(k.ts).slice(-5)})`).join(", ")}.` : `${d.ad} biten video yok.`,
    bugun && uretilen && `Şu an ${ad(uretilen.ad)} üretiliyor, %${uretilen.yuzde} bitti.`, ...(bugun ? [(await denemeCumlesi(o, simdi))].map((c) => [c.at(-1), c.length > 1 && c[0]]).flat() : []),
    l.some((k) => k.durum !== "hata") && "Kusurları için: /inceleme",
  ];
}
async function vakitliCumlesi(o, metin, gecmis, uretilen, simdi) {
  const x = sade(metin), dun = soz("dun(?:ku)?").test(x), s = Number(x.match(/\d{1,2}/)?.[0] ?? NaN), saat = s < 8 ? s + 12 : s; // "3 teki" öğleden sonradır
  const [, bas, bit, vakti] = Number.isNaN(s) ? VAKTI.find(([k]) => x.includes(k)) : ["", saat, saat + 5, `saat ${saat}.00'dan sonra`];
  const geri = dun || (bas > 12 && Number(gunSaati(simdi).slice(0, 2)) < 5), gunBasi = Date.parse(`${gun(simdi - (geri ? GUN_MS : 0))}T00:00:00+03:00`), adi = `${geri ? "Dün" : "Bugün"} ${vakti}`; // gece yarısından sonra "akşamki" dünkü akşamdır
  const l = gecmis.filter((k) => k.ts >= gunBasi + bas * 3600000 && k.ts < gunBasi + bit * 3600000), deneme = geri ? [] : await denemeCumlesi(o, simdi), siradaki = deneme.find((c) => /^Sıradaki deneme|^Bugünün deneme/.test(c)) || deneme[0];
  if (l.length) return [`${adi} ${l.length > 1 ? `${l.length} video sonuçlandı: ` : ""}${l.slice(0, 4).map((k) => `${ad(k.baslik)} ${k.durum === "hata" ? "üretilemedi" : HAL[k.durum] || "kaydı eksik"} (${tarih(k.ts).slice(-5)})`).join(", ")}.`, uretilen && !geri && `Şu an ${ad(uretilen.ad)} üretiliyor, %${uretilen.yuzde} bitti.`, l.some((k) => k.durum !== "hata") && "Kusurları için: /inceleme"];
  const erken = simdi < gunBasi + bas * 3600000;
  return [erken ? `Daha vakti gelmedi, şu an ${gunSaati(simdi)}.` : `${adi} biten video yok.`, uretilen && !geri && `Şu an ${ad(uretilen.ad)} üretiliyor, %${uretilen.yuzde} bitti.`, siradaki, !erken && deneme.find((c) => /^Bugün deneme için/.test(c))];
}
/** Kaç işi bitirdiği: dönem söylenmediyse defterin tamamı. Mert'in istediği ekler hata sayılmaz. */
async function onarimSayisiCumlesi(o, metin, d) {
  const donemli = soz(DONEM).test(sade(metin)), l = (await defterim(o.env).catch(() => [])).filter((k) => !donemli || icinde(d)(gun(k.degisti || k.son))), sayi = (durum) => l.filter((k) => k.durum === durum).length, n = sayi("onarildi"), ek = sayi("eklendi"), kalan = l.filter(yapamadi).length;
  return [`${donemli ? d.ad : "Bugüne kadar"} ${n ? `${n} hatayı düzelttim` : "düzelttiğim hata yok"}${ek ? `, ${ek} ek ya da fikir yazdım` : ""}.`, kalan > 0 && `Yapamadığım ${kalan} iş duruyor, nedenleri: /onarim neden`, "Listesi: /onarim"];
}
async function podSonCumlesi(o, { acik }) {
  const k = await oku(o, "pod_son");
  return [acik?.length ? "Pod şu an açık." : acik && "Pod şu an kapalı.", k?.ts ? `Son açma isteği ${tarih(k.ts)}: ${k.neden}.` : "Son açılışın saati kayıtta yok."];
}
/** "Her şey yolunda mı": bugünün hataları, bekleyen yükleme ve süren iş; sorun yoksa tek cümleyle söylenir. */
async function herSeyCumlesi(o, metin, gecmis, hesap, simdi) {
  const d = donem("bugün", simdi), hatalar = await hataOlduCumlesi(o, gecmis, d), temiz = /hata çıkmadı/.test(hatalar[0]) && !hatalar[1] && /çıkmadı|hepsi düzeldi/.test(hatalar[2]);
  const ters = /sikinti|sorun|problem|aksilik/.test(sade(metin)), var_ = /var ?m[iu]/.test(sade(metin));
  return [temiz ? (ters && var_ ? "Yok, her şey yolunda." : "Evet, her şey yolunda.") : ters && var_ ? "Evet, bugün takılan iş var." : "Tam değil, bugün takılan iş var.", ...(temiz ? [] : hatalar.filter((h) => h && !/çıkmadı/.test(h))), ...(await suanCumlesi(o, "", hesap, simdi))];
}
/** GitHub'ınki her uyandırmada okunur, Cloudflare'inki yalnız bitmeye yakın yazılır (onarim.js). */
async function anahtarSuresiCumlesi(o, simdi) {
  const [{ biter = 0, hata } = {}, cf] = (await Promise.all([oku(o, "onarim_tetik"), oku(o, "cf_anahtar_haber")])).map((x) => x || undefined), kalan = Math.ceil((biter - simdi) / GUN_MS);
  return [
    hata === "HTTP 401" ? "GitHub anahtarı geçersiz, yenilenmesi gerekiyor: /anahtarlar github" : biter ? `GitHub anahtarının bitmesine ${Math.max(0, kalan)} gün var (${tarih(biter).slice(0, 5)}).` : "GitHub anahtarının bitiş tarihi kayıtta yok.",
    cf ? "Cloudflare anahtarı bitmek üzere, nasıl yenileneceğini ayrı mesajda yazdım." : "Cloudflare anahtarı için bir uyarı yok.", "İkisi de bitmesine 14 gün kala haber verir. YouTube izni için: /youtube_bagla durum",
  ];
}

/** Bu söz geçmiyorsa o türün desenleri hiç kurulmaz: bot yeni açıldığında gelen ilk mesaj 7 ms daha hafif olur. */
const GEREK = {
  denemeler: /deneme/, vakitli: /sabah|ogle|aksam|gece|\d/, herSey: /her ?sey|sikinti|sorun|problem|aksilik|sistem|bot/, kendiHali: /kod|sende|bot|kendin|takildig|cozemedig|yapamadig|yerin|duzelttig|onardig|cozdug/, anahtarSuresi: /anahtar/, yeniBaslik: /bas(?:lik|lig)/, yorumlar: /yorum/,
  hafta: /hafta/, suan: /(?:bos|mesgul|musait) ?m|su ?an|simdi|kac|ne kadar|sahne|parca|asama/, hataOldu: /hata|sorun|ariza|aksilik/, kacGun: /para|bakiye|kredi/, paraNeden: /para|bakiye|kredi/, kurulu: /pod|vds|otopilot|uretim/, podSon: /pod|vds/, onarimSayisi: /kac|kendin/, gidecek: /kac|ne kadar/, podHali: /^pod/, birVideo: /kac|ne kadar/, kacVideo: /kac/, kusurlar: /video(?:lar|da|nun)/, kanalAdi: /kanal/, yapilanlar: /konu|videolar/, taslak: /taslak|yarim|yarida/, yedek: /yede[kg]/, kusur: /son .*video/, deneme: /deneme/,
  ayarHali: /muzi[kg]|yazi|sure|saniye|kalite|cozunurl|anlat|okuyan/, otopilot: /otopilot/, onay: /onay/, kanal: /abone|izlen/,
};
/** Başlığı yenilenecek video: söylenen dönemde YouTube'a yüklenmiş en son video. */
export function basligiYenilenecek(gecmis, metin, simdi = Date.now()) {
  const d = soz(DONEM).test(sade(metin)) ? donem(metin, simdi) : null;
  return gecmis.find((k) => k.videoId && ["yayinda", "onay", "gizli"].includes(k.durum) && (!d || icinde(d)(gun(k.ts)))) || (d ? gecmis.find((k) => k.videoId && k.durum === "yayinda") : undefined);
}

/** Günlük sorunun türü; değilse "". "onay"ın, "yorumlar"ın ve "baglanti"nın yanıtı ekrandır, düğmeleri orada (asistan.js). */
export function gunSorusu(metin) {
  const x = sade(metin), videoIsi = VIDEO_ISI.test(x);
  if (kurSorusu(metin, sade)) return "kur";
  return x && x.split(" ").length <= EN_COK_SOZ ? Object.keys(TURLER).find((t) => (!VIDEO_TURLERI[t] || videoIsi) && (!GEREK[t] || GEREK[t].test(x)) && TURLER[t](x)) || (selamSozu(metin) && "selam") || "" : "";
}

/** Mert'in yarım bıraktığı soru → tam hâli. "Yüklendi mi" son videoyu, "noldu ya" genel durumu sorar. Yalnız bütün söz buysa çevrilir; az önce bir şey konuşulduysa (baglam) onu sorar, yalnız sonu 1 olanlar her yerde aynı şeyi sorar. */
const YARIM = [
  ["(?:bugun )?kac (?:tane )?(?:video )?(?:attin|yukledin|yaptin|cikardin)(?: bugun)?", "bugün kaç video attın"], ["(?:bi |bir )?(?:sonraki|siradaki)(?: video)? (?:ne zaman|kacta)", "bugün ne çıkacak", 1],
  ["(?:neyi|ne) bekliyo(?:n|sun|rsun)|uyuyo ?m[iu] ?s[iu]n|calisiyo ?m[iu] ?s[iu]n|su an ne ?ap(?:tin|iyo(?:n|sun|rsun))|(?:niye|neden) durdu[nk]?|takildi[nk]? ?m[iu]|(?:hala )?bitmedi ?m[iu](?: hala)?|cok uzun surdu", "ne durumdayız"],
  ["(?:en )?son hata(?:n|niz)? (?:neydi|ne|nedir)|(?:niye|neden) hata verd(?:i|in)", "bugün ne hata oldu"], ["yeni ne(?:ler)? yaptin", "en son ne yaptın", 1],
  ["(?:son )?videoyu (?:at|yolla|gonder)(?:sana|sene)? (?:buraya|bana)|youtube linki(?:ni)?(?: (?:at|ver)(?:sene|sana)?)?|(?:son )?videoyu goster(?:sene)?|(?:videoyu )?indirmek istiyorum", "son videonun linki"], ["hangi(?:si| video(?:muz|lar)?) patla(?:di|mis)|patlayan (?:video )?var ?m[iu]", "en çok izlenen video hangisi", 1],
  ["(?:video |videoyu |youtube ?[ae]? )?(?:yuklendi|yukledin|attin|yayinladin|yayinlandi|paylastin) ?m[iu]", "son video yüklendi mi"],
  ["(?:youtube ?[ae]? )?(?:videoyu |video )?(?:niye|neden) (?:yuklemedin|atmadin|paylasmadin|yayinlamadin)", "son video ne durumda"],
  ["(?:video )?kac (?:kisi )?(?:izlendi|izledi|izlenmis|izlenme (?:aldi|almis|var))", "son video kaç izlendi"], ["bugun kac (?:izlendi[mk]?|kisi izledi)", "bugün kaç izlenme geldi"],
  ["(?:para|bakiye)(?:m)? (?:geldi|yuklendi|yatti|biter|bitiyo?r?|bitecek|yetmez|yeter|yetiyo?r?|yetecek) ?m[iu]", "bakiye ne zaman biter", 1],
  ["(?:pod |vds |makine )?(?:niye|neden) kapandi", "pod en son ne zaman açıldı", 1],
  ["video(?:lar)? (?:nerde|nerede) kaldi|(?:hani )?video(?:lar)? (?:gelmedi|hani)|hani video(?:lar)?|nerde kaldi|noldu|ne oldu|neler oluyo?r?|ne oluyo?r?|(?:niye|neden) (?:yazmadin|haber vermedin|ses yok)|sesin cikmiyo?r?", "ne durumdayız"],
  ["(?:kuyrukta|sirada) (?:(?:su an )?(?:ne(?:ler)?|hangi(?:leri| video(?:lar)?)) var|bekleyen var ?m[iu]|kac (?:tane |is |video )?(?:kaldi|bekliyo?r?))|kac (?:video|is|tane)(?: var)? (?:sirada|kuyrukta)(?: kaldi| bekliyo?r?)?", "sıradaki video ne", 1],
  ["(?:son )?(?:video(?:ya|muza|ma)|videolara) (?:hic |yeni )?yorum (?:geldi|var|gelmis|yazildi|yapildi|yapilmis) ?m[iu]|(?:hic |yeni )?yorum (?:geldi|gelmis) ?m[iu]", "yeni yorum var mı", 1],
  ["(?:acik|calisan|bosa calisan|bosa yanan) (?:bi |bir )?(?:pod|vds|makine|sunucu|sey) (?:var|kaldi) ?m[iu]|(?:pod|vds|makine|sunucu)(?:lar)? acik (?:di ?mi|degil mi)", "pod açık mı", 1], ["(?:pod|vds|makine|sunucu)(?:lar)? (?:kapali|kapandi) (?:di ?mi|degil mi)", "pod kapalı mı", 1],
  ["(?:cepte|kasada|cuzdanda) (?:ne(?: kadar)?|kac (?:para|dolar)) (?:var|kaldi)|ne kadar kaldi (?:para|bakiye)(?:m|miz)|(?:para|bakiye)(?:m|miz) ne kadar(?: kaldi)?|(?:elimdeki|elimizdeki|bu) para ne kadar", "ne kadar param var", 1],
  ["(?:elimdeki|elimizdeki|bu|kalan) para(?:yla)? (?:neye yeter|ne yapilir)|para(?:m|miz) kac video(?:ya)? (?:yeter|eder|cikarir)|kac (?:tane |video )?daha (?:cekeri[mz]|yapari[mz]|ureti?ri[mz]|cikar)", "bu parayla kaç video çıkar", 1],
  ["kuyruk(?:taki(?:ler|lerin)?|tekiler|un)?(?: (?:is(?:ler|lerin)?|video(?:lar|larin)?|hepsi|tamami|toplam))* (?:(?:kac para|ne kadar|kac dolar) ?(?:tutar|eder|yazar|tutuyo?r?)?|(?:ne zaman|kacta) (?:biter|bitiyo?r?|bitecek)|(?:ne kadar|kac dakika|kac saat) (?:surer|suruyo?r?|surecek))", "bi video kaç para", 1],
  ["(?:bakiye|param|para) (?:kac|ne kadar|ne durumda)", "ne kadar param var", 1],
  ["kac (?:is|tane|video) (?:var )?(?:kuyrukta|sirada)|(?:kuyrukta|sirada) kac (?:is|tane|video) (?:var|kaldi)|kac (?:is|tane|video) (?:bekliyo?r?|kaldi sirada|kaldi kuyrukta)|bekleyen (?:is|video) var ?m[iu]|sirada kim var", "sıradaki video ne", 1], ["gelisme(?:ler)? (?:var ?m[iu]|ne)|(?:isler|uretimler) nasil(?: gidiyo?r?)?|nasil gidiyo?r? isler", "ne durumdayız", 1], ["video(?:ya|lara)? (?:ne oldu|noldu)|(?:ne oldu|noldu) video(?:ya|lara)", "ne durumdayız"],
  ["ne kadar kaldi|yuzde kac(?:ta)?|(?:daha )?cok var ?m[iu]|kac (?:dakika|dk|dakka)(?:si)? kaldi|uretim nasil gidiyo?r?|kacta biter video", "bitmesine ne kadar kaldı"], ["bitti ?m[iu](?: video)?|(?:video )?hazir ?m[iu](?: video)?", "video bitti mi"],
  ["(?:en )?son video(?:muz|m|yu|nun)? (?:sence )?(?:nasil (?:olmus|cikmis|oldu|cikti)|(?:guzel|iyi|kotu) ?m[iu](?: olmus| cikmis)?|(?:guzel|iyi|kotu) (?:olmus|cikmis|oldu) ?m[iu]|kac puan(?: aldi| almis| verdin)?|puani (?:kac|ne)|begendin ?m[iu])(?: sence)?", "son videoda kusur var mı", 1],
  ["(?:sence )?(?:nasil (?:olmus|cikmis)|(?:guzel|iyi|kotu) ?m[iu](?: olmus| cikmis)?|(?:guzel|iyi|kotu) (?:olmus|cikmis) ?m[iu]|kac puan (?:aldi|almis|verdin)|begendin ?m[iu])(?: sence)?|icime sinmedi sen ne ders?in", "son videoda kusur var mı"],
  ["(?:toplam |simdiye kadar )?(?:kac (?:para|dolar)|ne kadar(?: para)?) (?:gitti|harcadi[km]|harcamisiz|yaktik|yedik)|(?:toplam )?masraf(?:imiz|im)? (?:ne|ne kadar|kac para|kac dolar)", "bu ay ne kadar harcadık", 1], ["bu hafta (?:cok |kac |ne kadar )?para (?:yaktik|harcadik|yedik|gitti)(?: ?m[iu])?", "bu hafta ne kadar harcadık", 1], ["(?:video basi(?:na)?|(?:bi |bir |her )?video(?:nun)? (?:maliyeti)?) ?(?:kaca (?:geliyo?r?|patliyo?r?|mal oluyo?r?)|ne kadar|kac (?:para|dolar))", "bir video kaç para", 1],
  ["(?:bu |is |uretim |video |videom )?(?:kacta|saat kacta|ne zaman) (?:hazir(?: olur| olacak| olcak)?|biter|bitecek|bitcek|bitiyo?r?)|(?:bu )?(?:video )?ne kadar (?:surer|surecek|surcek|suruyo?r?)", "bir video ne kadar sürüyor"],
  ["(?:hesabi|parayi|bakiyeyi) (?:doldur|yukle)(?:cam|cem|yim|eyim|ayim|acam|acagim) ne kadar (?:lazim|gerek)|ne kadar (?:para )?yukle(?:yeyim|yim|sem|mem lazim|meliyim)|kac (?:dolar|para) (?:yukle(?:yeyim|yim|sem)|ata(?:yim|lim))", "para yüklemem lazım mı", 1],
  ["(?:dunku|dunun) rapor(?:u)?(?: (?:ne|nerde|nerede|goster|ver|at))?|dun (?:nasil (?:gecti|gitti)|nasildi|neler oldu)", "dün ne oldu", 1], ["bugun (?:nasil (?:gecti|gitti|gidiyo?r?)|neler oldu)", "bugün ne oldu", 1],
  ["hangi(?:si| video(?:muz|m|lar)?) (?:daha )?(?:cok )?(?:tuttu|tutmus|iyi gitti|izlendi)", "en çok izlenen video hangisi"], ["hangi(?:si| video(?:muz|m|lar)?) (?:hic )?(?:tutmadi|tutmamis|izlenmedi|izlenmemis|kotu gitti)", "en az izlenen video hangisi"],
  ["(?:toplam )?kac (?:like|begeni)(?: (?:aldik|geldi|var|almisiz|oldu))?|videolara kac (?:like|begeni) geldi", "toplam kaç beğeni aldık"], ["gizli video(?:lar)?(?:i|imi|larim)? (?:goster|ac|listele|getir)(?:sene|sana)?", "gizli videolar hangileri", 1],
  ["(?:bugun|aksam|aksama|bu aksam) (?:ne|neler|hangi video(?:yu)?) (?:var|cikcak|cikacak|uretce[nkz]|ureteceksin|uretecegiz|yapcan|yapcaz|yapacagiz|yayinlancak)|(?:bugun )?(?:saat )?\\d{1,2}(?: 00)? ?(?:de|da|te|ta) video (?:cikacak|cikcak|var|gelecek|gelcek|olacak) ?m[iu]", "bugün ne çıkacak", 1],
  ["yarin (?:ne|neler|hangi video(?:yu)?) (?:var|uretce[nkz]|ureteceksin|uretecegiz|yapcan|yapcaz|yapacagiz)", "yarın ne çıkacak", 1],
  ["insta(?:gram)?(?: hesabi)? (?:calisiyo?r?|bagli|koptu|kopmus|acik|gidiyo?r?) ?m[iu]", "instagrama gitti mi", 1], ["tik ?tok(?: hesabi)? (?:calisiyo?r?|bagli|koptu|kopmus|acik|gidiyo?r?) ?m[iu]", "tiktok a gitti mi", 1],
  ["kanal(?:in)?(?: baglantisi)? (?:dustu|koptu|kopmus|gitti|bagli) ?m[iu]|(?:kanal )?baglanti(?:si|miz)? (?:koptu|dustu|gitti) ?m[iu]", "youtube bağlantısı koptu mu", 1],
  ["bot (?:bozuldu|bozuk|bozulmus|coktu|cokmus|calismiyo?r?)(?: ?mu)?|(?:bot |sen )?(?:(?:bozuldun|bozulmussun|coktun|cokmussun)(?: ?mu)?|bozuk ?musun|calismiyo(?:n|sun|rsun)|(?:niye|neden) (?:calismiyo(?:n|sun|rsun)|bozuldun))", "her şey yolunda mı", 1],
].map(([k, tam, her]) => [new RegExp(`^(?:${k})$`, "u"), tam, her]);
const YARIM_ISI = /bekli|uyuyo|durdu|takildi|surdu|sonraki|siradaki|hata|link|goster|indir|patla|napi|naptin|yaptin|masraf|acik|kapali|bosa|sey var|elim|bekle|gelisme|isler|yuzde|cok var|guzel|iyi|kotu|puan|begendin|sinmedi|cepte|kasada|cuzdan|yorum|hazir|bit|ne kadar|kac|rapor|nasil|hangi|bugun|aksam|yarin|insta|tik ?tok|kanal|baglanti|kuyru|sirada|yukle|yayin|paylas|at(?:tin|madin)|izle|para|bakiye|kapandi|video|nerde|oldu|oluyo|yazmadin|haber|ses|boz|cok(?:tu|mus)|calismiyo|cevap/, SUS = /(?:^| )(?:ya+|la|lan|be|abi|kanka|hocam|peki|acaba|galiba|heralde|herhalde|hala|daha|artik|simdi|hadi|bana)(?= |$)/g;
/** Kısaltılmış ya da harfi eksik soru ("kç izlendi", "bakye ne zmn biter") olduğu gibi tanınmıyorsa açılmış hâliyle aranır. */
export function tamSoru(metin, baglam) {
  const tam = yarimdan(metin, baglam), acik = tam === metin && metin.length < 80 ? yaziyiAc(metin) : "";
  if (!acik || gunSorusu(metin)) return tam;
  const t = yarimdan(acik, baglam);
  return t !== acik || gunSorusu(acik) ? t : metin;
}
function yarimdan(metin, baglam) {
  const x = sade(metin);
  if (x.length > 50 || !YARIM_ISI.test(x)) return metin;
  const y = x.replace(SUS, " ").replace(/\s+/g, " ").trim();
  return YARIM.find(([k, , her]) => (her || !baglam) && (k.test(y) || k.test(x)))?.[1] || metin;
}

/** Öznesi yazılmamış kısa soru: "bitti mi la", "ne kadar kaldı", "çalışıyo mu şu an". Yalnız video üretilirken o videoyu sorar; asistan.js o sırada bakar. */
export const ciplakSoru = (metin) => {
  const x = sade(metin);
  return x.length < 40 && yalniz("la|lan|be|hala|daha|hadi|artik|noldu", "(?:bitti|hazir|bitmedi|calisiyo?r?|uretiyo?r?|suruyo?r?) ?m[iu]", "ne kadar|kac (?:dakika|dk)|ne zaman|yuzde kac(?:ta)?", "kaldi|kalmis|biter|bitecek|bitiyo?r?|ne durumda(?:yiz)?|ne alemde").test(x) && /m[iu](?: |$)|ne kadar kal|kac|ne zaman bit|ne durumda|ne alemde/.test(x) ? "suan" : "";
};

/** Kayıt sorulan dönemin başına uzanmıyorsa söylenir: eksik sayı tam sanılmasın. */
const eksikKayit = (gecmis, d) => { // "geçen ay harcanmadı" demek, kaydı 20 Aralık'ta başlayan botta yanlış olurdu
  const ilk = gecmis.at(-1)?.ts;
  return ilk && gun(ilk) > d.bas && d.bas !== d.son && `Üretim kaydımın başı ${tarih(ilk)}, öncesini sayamam.`;
};

function adetCumlesi(gecmis, d, uretilen, simdi) {
  const l = gecmis.filter((k) => icinde(d)(gun(k.ts))), biten = l.filter((k) => k.durum !== "hata"), hata = l.length - biten.length;
  const haller = Object.entries(HAL).map(([k, soz]) => [biten.filter((x) => x.durum === k).length, soz]).concat([[biten.filter((x) => !HAL[x.durum]).length, "kaydı eksik"]]).filter(([n]) => n);
  return [
    !biten.length ? `${d.ad} biten video yok.` : biten.length === 1 ? `${d.ad} 1 video bitti: ${ad(biten[0].baslik)}, ${HAL[biten[0].durum] || "kaydı eksik"}.`
      : `${d.ad} ${biten.length} video bitti: ${haller.length === 1 ? `hepsi ${haller[0][1]}` : haller.map(([n, soz]) => `${n} tanesi ${soz}`).join(", ")}.`,
    hata > 0 && `${hata} video üretilemedi.`, eksikKayit(gecmis, d),
    uretilen && d.son === gun(simdi) && `Şu an ${ad(uretilen.ad)} üretiliyor, %${uretilen.yuzde} bitti.`,
  ];
}

function sonCumlesi(tur, gecmis, uretilen) {
  const son = gecmis[0], suAn = uretilen && `${ad(uretilen.ad)} üretiliyor, %${uretilen.yuzde} bitti.`, hali = son && `Son video ${ad(son.baslik)}: ${son.durum === "hata" ? "üretilemedi" : HAL[son.durum] || "kaydı eksik"} (${tarih(son.ts)}).`;
  if (tur === "bitti") return suAn ? [`Hayır, ${suAn}`] : ["Şu an üretilen video yok.", hali];
  if (tur === "link") {
    const k = gecmis.find((x) => x.videoId && !["yuklenemedi", "silindi"].includes(x.durum));
    return [k ? `${ad(k.baslik)}: ${izlemeAdresi(k.videoId, k.tur)}` : "YouTube'a yüklenmiş video görünmüyor.", k && k.durum !== "yayinda" && "Daha herkese açık değil, yalnız kendi hesabınla açılır."];
  }
  return [hali || "Daha biten video yok.", suAn && `Şu an ${suAn}`];
}

/** Kendi kodunda neyi düzelttiği ve ne öğrendiği, hata defterinden ve alıştırma kaydından. "Bugün ne yaptın"a videolar da eklenir. */
async function yaptigiCumlesi(o, metin, gecmis, d, uretilen, simdi) {
  const x = sade(metin), ogrenme = soz(OGRENDI).test(x), donemli = soz(DONEM).test(x), ne = (k) => `"${kisa(yeri(k), 60)}"`;
  const [defter, alistirma, ders] = await Promise.all([defterim(o.env).catch(() => []), oku(o, "asistan_alistirma"), oku(o, "asistan_ders")]);
  const biten = defter.filter((k) => ["onarildi", "eklendi"].includes(k.durum)).sort((a, b) => (b.degisti || b.son) - (a.degisti || a.son)), l = biten.filter((k) => icinde(d)(gun(k.degisti || k.son))), son = biten[0];
  const sonu = son ? `En son ${tarih(son.degisti || son.son)} ${ne(son)} işini bitirdim.` : "Defterimde bitmiş onarım yok.";
  const dersler = (ders?.dersler || []).filter((k) => !k.kendi && icinde(d)(gun(k.ts))).length, soruluslar = (alistirma?.gunler || []).filter((g) => icinde(d)(g.gun)).reduce((t, g) => t + (g.ogrendi || 0), 0);
  const ogrendigi = dersler + soruluslar ? `${d.ad} ${[dersler && `seninle konuşurken ${dersler} söz`, soruluslar && `kendi alıştırmamda ${soruluslar} yeni soruluş`].filter(Boolean).join(", ")} öğrendim.` : ogrenme && `${d.ad} yeni bir söz öğrenmedim.`;
  if (ogrenme) return [ogrendigi];
  const onardigi = !donemli ? sonu : l.length ? `${d.ad} kodumda ${l.length} işi bitirdim: ${l.slice(0, 4).map(ne).join(", ")}${l.length > 4 ? ` ve ${l.length - 4} iş daha` : ""}.` : `${d.ad} kodumda bitirdiğim onarım yok. ${son ? sonu : ""}`.trim();
  return [...(soz(YAPTI).test(x) ? adetCumlesi(gecmis, d, uretilen, simdi) : []), onardigi, donemli && ogrendigi];
}

/** Son video o hesaba gitti mi: TikTok ve Instagram'ınki paylaşım kaydındadır (sosyal_yayin.js), YouTube'unki üretim geçmişinde. */
async function ulastiCumlesi(o, yer) {
  const [{ hesaplar }, isler] = await Promise.all([hesapOku(o), isOku(o)]), l = hesaplar.filter((h) => h.platform === yer), yerAdi = YERLER[yer];
  if (!l.length) return [`Bağlı ${yerAdi} hesabı yok, video oraya gitmiyor.`, "Bağlamak için: /sosyal bagla"];
  const kapali = !l.some((h) => h.acik) && `${yerAdi} hesabında yükleme kapalı, yeni video gitmez. Açmak için: /sosyal`;
  const is = isler.filter((i) => l.some((h) => h.id === i.h)).sort((a, b) => (b.bitti || b.ts || 0) - (a.bitti || a.ts || 0))[0];
  if (!is) return [`${yerAdi} hesabına daha video gönderilmedi.`, kapali];
  const baslik = (await paylasMeta(o.env, is.v))?.baslik, an = is.bitti || is.ts;
  const hali = { yayinda: `yayında${an ? ` (${tarih(an)})` : ""}`, hata: `yüklenemedi, nedeni: ${is.hata || "kayıtta yok"}`, iptal: "sıradan çıkarıldı, gönderilmedi", gonderildi: "gönderildi, yayınlanması bekleniyor", planli: `sırada${an ? `, saati ${tarih(an)}` : ""}` }[is.durum] || "sırada, önce YouTube'da yayınlanmasını bekliyor";
  return [`${yerAdi} için son video${baslik ? ` ${ad(baslik)}` : ""}: ${hali}.`, is.durum === "yayinda" && is.link, kapali];
}

function harcamaCumlesi(gecmis, d, pod, kira) {
  const l = gecmis.filter((k) => k.usd > 0 && icinde(d)(gun(k.ts))), cizim = l.reduce((t, k) => t + Number(k.usd), 0);
  const podda = Object.entries(pod?.gunler || {}).reduce((t, [g, usd]) => t + (icinde(d)(g) ? Number(usd) || 0 : 0), 0), fark = podda - cizim;
  return [
    !cizim && !podda ? `${d.ad} videoya para harcanmadı.` : fark >= 0.05 ? `${d.ad} pod için yaklaşık ${para(podda)} gitti: ${l.length} videonun çizimi ${para(cizim)}, açılış ve bekleme ${para(fark)}.`
      : `${d.ad} ${l.length} videonun çizimine ${para(cizim)} gitti.`,
    eksikKayit(gecmis, d), kira > 0 && `Disk kirası ayrıca günde ${para(kira)}.`,
  ];
}

async function denemeCumlesi(o, simdi) {
  const ayar = await otopilotAyari(o), kayit = await oku(o, "otopilot_deneme"), saatler = [...new Set([...(ayar.saatler || []), ...(ayar.ek || [])])].sort();
  if (!ayar.deneme || !saatler.length) return [ayar.acik && ayar.mod === "saat" && saatler.length ? `Ekibin denemeleri şu an yapılmıyor, senin otopilotun açık: ${saatler.join(", ")}.` : kayit?.kapali ? "Deneme videoları durdurulmuş." : "Kurulu deneme saati yok."];
  const an = gunSaati(simdi), kalan = saatler.filter((s) => s > an), acilan = kayit?.gun === gun(simdi) ? kayit.acilis || 0 : 0;
  return [
    kalan.length ? `Sıradaki deneme bugün saat ${kalan[0]}.` : `Bugünün deneme saatleri bitti, sıradaki yarın saat ${ayar.saatler[0]}.`,
    `Her günün saatleri ${ayar.saatler.join(", ")}.`, acilan ? `Bugün deneme için pod ${acilan} kez açıldı.` : "Bugün deneme için pod daha açılmadı.",
  ];
}

async function otopilotCumlesi(o, metin) {
  const ayar = await otopilotAyari(o), ters = /kapa[ln]|durdu/iu.test(metin), saat = ayar.mod === "araliksiz" ? "aralıksız üretiyor" : `saatleri ${(ayar.saatler || []).join(", ")}`;
  return [ayar.deneme ? `Senin otopilotun kapalı. Ekibin günlük denemeleri açık, ${saat}.` : ayar.acik ? `${ters ? "Hayır" : "Evet"}, otopilot açık, ${saat}.` : `${ters ? "Evet" : "Hayır"}, otopilot kapalı.`, "Ayarı için: /otopilot"];
}

/** Pod ya da deneme neden başlamadı: son açma isteği ve senaryo yazımı (otopilot_durum.js). Kayıtta neden yoksa yok denir. */
async function acilmadiCumlesi(o, simdi) {
  const [pod, yazim, bekleyen, deneme] = await Promise.all(["pod_son", "yazim_son", "pod_bekliyor", "otopilot_deneme"].map((k) => oku(o, k))), bugun = (x) => x?.ts && gun(x.ts) === gun(simdi);
  return [
    deneme?.kapali && "Deneme videoları durdurulmuş.",
    bugun(yazim) && yazim.sonuc !== "yazıldı" && `Bugünkü son senaryo (${tarih(yazim.ts)}) ${yazim.sonuc === "başladı" ? "yarıda kaldı" : "yazılamadı"}.`,
    !pod ? "Kayıtta pod açma isteği yok." : pod.ok ? `Son pod isteği ${tarih(pod.ts)}, pod açıldı.` : `Son pod isteği ${tarih(pod.ts)}, açılamadı: ${pod.neden || "nedeni kayıtta yok"}.`,
    bekleyen && "15 dakikada bir yeniden deniyorum, kart boşalınca kendim başlatırım.",
  ];
}

/** "Boş musun", "şu an ne yapıyosun", "bitmesine kaç dakika kaldı". */
async function suanCumlesi(o, metin, hesap, simdi) {
  const x = sade(metin), { uretilen: u, yazilan, acik } = hesap, bos = !u && !yazilan, n = hesap.sirada?.length || 0, kalan = u && hesap.dk > 0 && u.yuzde < 100 ? Math.max(1, Math.round((hesap.dk * (100 - u.yuzde)) / 100)) : 0;
  const soru = soz(MESGUL).test(x) ? (bos === !/mesgul/.test(x) ? "Evet, " : "Hayır, ") : "";
  return [
    u && `${soru}${ad(u.ad)} üretiliyor, %${u.yuzde} bitti${kalan ? `, yaklaşık ${kalan} dakika kaldı` : ""}.`,
    u?.asama && soz(ASAMA).test(x) && `Son adımı: ${u.asama.replace(/^\d\/\d\s*/, "").replace(": ", ", ").replace(/, ~\d+ dk kaldı$/, "")}.`,
    yazilan && `${u ? "" : soru}${ad(yazilan)} senaryosu yazılıyor.`,
    bos && (soz(KALAN).test(x) ? "Şu an üretilen video yok." : `${soru || "Şu an "}${soru ? "şu an " : ""}süren üretim yok${acik ? `, pod ${acik.length ? "açık" : "kapalı"}` : ""}.`),
    n > 0 && `Kuyrukta ${n} video bekliyor.`, bos && (await denemeCumlesi(o, simdi)).find((s) => /^Sıradaki deneme|^Bugünün deneme/.test(s)),
  ];
}

const kusurlarCumlesi = ({ bakilan, kusurlu, kusurlar, ders }) => {
  const sik = Object.entries(kusurlar).sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, n]) => `${KUSURLAR[k].ad} (${n} videoda)`);
  return [bakilan ? `Son ${RAPOR_GUN} günde ${bakilan} videoya baktım, ${kusurlu ? `${kusurlu} tanesinde kusur gördüm` : "kusur görmedim"}.` : `Son ${RAPOR_GUN} günde incelediğim video yok.`, sik.length > 0 && `En çok: ${sik.join(", ")}.`, ders > 0 && `Yeni videolara ${ders} ders uyguluyorum.`, "Ayrıntısı: /inceleme"];
};
/** Bitmiş videoların ortalamasıyla bir videonun süresi ve parası; üretilen varsa kalanı, kuyruk doluysa hepsi. */
function birVideoCumlesi(metin, { uretilen: u, dk, usd, kuyruk, kira }) {
  const sure = (n) => (n < 60 ? `${Math.max(1, Math.round(n))} dakika` : `${Math.floor(n / 60)} saat${Math.round(n % 60) ? ` ${Math.round(n % 60)} dakika` : ""}`);
  if (!dk || !usd) return [u && `${ad(u.ad)} üretiliyor, %${u.yuzde} bitti.`, "Ortalama söyleyecek kadar bitmiş video kaydı yok."];
  return [
    u && `${ad(u.ad)} üretiliyor, %${u.yuzde} bitti${u.yuzde < 100 ? `, yaklaşık ${sure((dk * (100 - u.yuzde)) / 100)} kaldı` : ""}.`, `Bir video ortalama ${sure(dk)} sürüyor, ${para(usd)} tutuyor.`,
    kuyruk?.adet > 0 && `Kuyruktaki ${kuyruk.adet} iş yaklaşık ${sure(kuyruk.dk)} sürer, ${para(kuyruk.usd)} tutar.`, !u && kira > 0 && /para|dolar|lira|tl|tut|maliyet|harc/.test(sade(metin)) && `Disk kirası günde ${para(kira)}, ayrıca işler.`,
  ];
}

/** "Ne durumdayız": üretim, kuyruk, onay bekleyen, bugün biten ve bakiye. Selamın yanına da bunun başı yazılır. */
async function selamCumlesi(o, metin, gecmis, hesap, simdi) {
  const tur = selamSozu(metin), deneme = tur === "veda" ? (await denemeCumlesi(o, simdi)).find((s) => /^Sıradaki deneme/.test(s)) : "", u = hesap.uretilen;
  if (["tesekkur", "ovgu"].includes(tur)) return selamYaniti(tur, metin, {}, simdi);
  const onay = gecmis.filter((k) => k.durum === "onay" && k.videoId).length, kalan = gecmis.filter((k) => k.durum === "yuklenemedi" && simdi - k.ts < 7 * GUN_MS).length, biten = gecmis.filter((k) => k.durum !== "hata" && gun(k.ts) === gun(simdi)).length;
  const is = (await suanCumlesi(o, "", hesap, simdi)).filter(Boolean), dikkat = [onay > 0 && `${onay} video onayını bekliyor (/onaylar).`, kalan > 0 && `${kalan} video hazır ama YouTube'a yüklenemedi.`].filter(Boolean);
  const durum = tur === "genel" ? [...is, `Bugün ${biten ? `${biten} video bitti` : "biten video yok"}.`, ...dikkat, hesap.bakiye > 0 && `Bakiye ${para(hesap.bakiye)}.`] : [is[0], ...dikkat, ...is.slice(1)];
  return selamYaniti(tur, metin, { durum, deneme, suren: u && `${ad(u.ad)} üretiliyor, %${u.yuzde} bitti.` }, simdi);
}

/** O dönemde üretimde ve botun kendi kodunda çıkan hatalar. Mert'in istekleri hata değildir. */
async function hataOlduCumlesi(o, gecmis, d) {
  const defter = await defterim(o.env).catch(() => []), l = defter.filter((k) => !k.istek && icinde(d)(gun(k.ilk || k.son || 0))), duzelen = l.filter((k) => ["onarildi", "duzelmis", "uyandi"].includes(k.durum)).length;
  const olmayan = gecmis.filter((k) => k.durum === "hata" && icinde(d)(gun(k.ts))), kalan = gecmis.filter((k) => k.durum === "yuklenemedi" && icinde(d)(gun(k.ts)));
  return [
    olmayan.length ? `${d.ad} ${olmayan.length} video üretilemedi: ${olmayan.slice(0, 3).map((k) => `${ad(k.baslik)}${k.neden ? ` (${kisa(k.neden, 90)})` : ""}`).join(", ")}.` : `${d.ad} üretimde hata çıkmadı.`,
    kalan.length > 0 && `${kalan.length} video hazır ama YouTube'a yüklenemedi: ${kalan.slice(0, 3).map((k) => ad(k.baslik)).join(", ")}.`,
    l.length ? `Kendi kodumda ${l.length} hata çıktı, ${duzelen === l.length ? "hepsi düzeldi" : duzelen ? `${duzelen} tanesi düzeldi` : "daha düzelmedi"}. Listesi: /onarim` : "Kendi kodumda yeni hata çıkmadı.",
  ];
}

/** Bakiyenin kaç gün yeteceği: son yedi günün pod gideri ve günlük disk kirası. */
/** Podun son yedi günde günde ortalama kaç dolar tuttuğu; kayıt daha kısaysa kayıttaki günler sayılır. */
async function podHizi(o, simdi) {
  const gunler = (await oku(o, "pod_harcama"))?.gunler || {}, ilk = Object.keys(gunler).sort()[0], sayilan = [1, 2, 3, 4, 5, 6, 7].map((n) => gun(simdi - n * GUN_MS)).filter((g) => ilk && g >= ilk);
  return { gunler, n: sayilan.length, ort: sayilan.reduce((t, g) => t + (Number(gunler[g]) || 0), 0) / (sayilan.length || 1) };
}
const hizYazi = ({ n, ort }, kira) => (ort >= 0.01 ? `Son ${n} günde pod günde ortalama ${para(ort)} tuttu${kira ? `, disk kirası günde ${para(kira)}` : ""}.` : `Son günlerde pod gideri yok, yalnız disk kirası var: günde ${para(kira)}.`);
async function kacGunCumlesi(o, { bakiye, kira = 0, acik }, simdi) {
  if (!acik) return ["RunPod şu an yanıt vermiyor, bakiyeyi okuyamadım."];
  const hiz = await podHizi(o, simdi), gunluk = hiz.ort + kira;
  if (gunluk < 0.01) return [`Bakiye ${para(bakiye)}. Son günlerde pod gideri kayıtta yok, kaç gün yeteceğini hesaplayamam.`];
  return [`Bakiye ${para(bakiye)}.`, hizYazi(hiz, kira), `Böyle giderse yaklaşık ${Math.floor(bakiye / gunluk)} gün yeter.`];
}
/** Bu hızla ne kadar gider: gün, hafta ya da ay başına; "bu ay" ve "bu hafta" sorulduysa gidenle birlikte sonuna kadar gidecek olan. */
async function gidecekCumlesi(o, metin, { kira = 0 }, simdi) {
  const x = sade(metin), hiz = await podHizi(o, simdi), gunluk = hiz.ort + kira;
  if (gunluk < 0.01) return ["Son günlerde pod gideri kayıtta yok, ne kadar gideceğini hesaplayamam."];
  const ayin = /(?:bu ay|ay sonuna)/.test(x);
  if (ayin || /(?:bu hafta|hafta sonuna)/.test(x)) {
    const d = donem(ayin ? "bu ay" : "bu hafta", simdi), bugun = ist(simdi), kalan = ayin ? new Date(Date.UTC(bugun.getUTCFullYear(), bugun.getUTCMonth() + 1, 0)).getUTCDate() - bugun.getUTCDate() : (7 - bugun.getUTCDay()) % 7;
    const giden = Object.entries(hiz.gunler).reduce((t, [g, usd]) => t + (icinde(d)(g) ? Number(usd) || 0 : 0), 0);
    return [`${d.ad} şimdiye kadar pod için ${para(giden)} gitti.`, kalan ? `Böyle giderse ${ayin ? "ay" : "hafta"} sonuna kadar yaklaşık ${para(kalan * gunluk)} daha gider (${kalan} gün).` : `Bugün ${ayin ? "ayın" : "haftanın"} son günü.`, hizYazi(hiz, kira)];
  }
  const [kat, adi] = /hafta/.test(x) ? [7, "haftada"] : /ayda|aylik/.test(x) ? [30, "ayda"] : [1, /yarin/.test(x) ? "yarın" : "günde"];
  return [`Böyle giderse ${adi} yaklaşık ${para(kat * gunluk)} gider.`, hizYazi(hiz, kira)];
}

/** Yapılan videoların adları, en yeni başta. */
function yapilanlarCumlesi(gecmis, metin, d) {
  const x = sade(metin), l = gecmis.filter((k) => k.durum !== "hata" && (!soz(DONEM).test(x) || icinde(d)(gun(k.ts)))), tek = /en son/.test(x) && !/lar|neler/.test(x), n = tek ? 1 : 8, yaz = (k) => `${ad(k.baslik)} (${tarih(k.ts).slice(0, 5)})`;
  if (!l.length) return [`${soz(DONEM).test(x) ? d.ad : "Daha"} biten video yok.`];
  return [l.length === 1 || tek ? `Son biten video ${yaz(l[0])}.` : `${l.length > n ? `Son ${n} video` : soz(DONEM).test(x) ? `${d.ad} bitenler` : "Biten videolar"}: ${l.slice(0, n).map(yaz).join(", ")}.`, !tek && l.length > n && "Hepsi için: /gecmis"];
}

function taslakCumlesi({ taslak = [], sirada = [] }, gecmis) {
  const l = gecmis.filter((k) => k.durum === "yuklenemedi");
  return [
    taslak.length ? `Yazılan ya da yazılmayı bekleyen ${taslak.length} senaryo var: ${taslak.slice(0, 5).map(ad).join(", ")}.` : "Yazılmayı bekleyen senaryo yok.",
    l.length > 0 && `${l.length} video bitti ama YouTube'a yüklenemedi: ${l.slice(0, 3).map((k) => ad(k.baslik)).join(", ")}.`, sirada.length > 0 && `Kuyrukta ${sirada.length} video üretilmeyi bekliyor.`,
  ];
}

/** "1000 abone ne zaman olur": günlük ölçümlerin son 30 günündeki artışla. */
async function aboneHedefiCumlesi(o, metin, simdi) {
  const [, yazi] = sade(metin).match(HEDEF), hedef = /bin/.test(yazi) ? (parseInt(yazi, 10) || 1) * 1000 : Number(yazi), gunluk = ((await oku(o, "kanal_gunluk")) || []).filter((g) => g.gun > gun(simdi - 31 * GUN_MS)).sort((a, b) => (a.gun < b.gun ? -1 : 1)), ilk = gunluk[0], son = gunluk.at(-1);
  if (!son) return ["Abone ölçümüm daha yok, ilk ölçüm bu gece yapılır."];
  const fark = Math.round((Date.parse(son.gun) - Date.parse(ilk.gun)) / GUN_MS), hiz = (son.abone - ilk.abone) / (fark || 1);
  if (son.abone >= hedef) return [`Kanalda ${say(son.abone)} abone var, ${say(hedef)} geçildi.`];
  if (/(?:kaldi|kalmis|var)$/.test(sade(metin))) return [`${say(hedef)} aboneye ${say(hedef - son.abone)} abone kaldı, kanalda ${say(son.abone)} abone var.`, fark >= 3 && hiz > 0 && `Bu hızla yaklaşık ${say(Math.ceil((hedef - son.abone) / hiz))} gün sürer.`];
  if (fark < 3) return [`Kanalda ${say(son.abone)} abone var. Hızını söylemek için en az üç günlük ölçüm gerekiyor.`];
  if (hiz <= 0) return [`Kanalda ${say(son.abone)} abone var, son ${fark} günde artmadı. Bu hızla tarih veremem.`];
  const gunSayisi = Math.ceil((hedef - son.abone) / hiz);
  return [`Kanalda ${say(son.abone)} abone var, son ${fark} günde ${say(son.abone - ilk.abone)} abone geldi.`, gunSayisi > 1095 ? `Bu hızla ${say(hedef)} aboneye üç yıldan uzun sürer.` : `Bu hızla ${say(hedef)} aboneye yaklaşık ${say(gunSayisi)} gün var. Tutan bir video bunu çok kısaltır.`];
}

async function kanalAdiCumlesi(o) {
  const token = await o.a.ytAccessToken(o.env).catch(() => ""), k = token && (await kanalOku(o, token).catch(() => null));
  return k ? [`Kanalın adı ${ad(k.ad)}.`, `https://www.youtube.com/channel/${k.id}`] : ["YouTube şu an yanıt vermiyor, kanalı okuyamadım."];
}

const isaretli = (n) => `${n > 0 ? "+" : ""}${say(n)}`;
async function kanalCumlesi(o, metin, simdi) {
  const token = await o.a.ytAccessToken(o.env).catch(() => ""), k = token && (await kanalOku(o, token).catch(() => null));
  if (!k) return [SUSTU];
  // Ölçüm gece yarısı yapılır: bir günün değişimi o günün ölçümünden ertesi günün ölçümüne (bugün için şu ana) kadardır.
  const gunluk = (await oku(o, "kanal_gunluk")) || [], olcum = (g) => gunluk.find((x) => x.gun === g), bugun = gun(simdi);
  const donemler = soz(DONEM).test(sade(metin)) ? [donem(metin, simdi)] : [donem("bugün", simdi), donem("son 7 gün", simdi)];
  if (/kaybet/.test(sade(metin))) {
    const d = soz(DONEM).test(sade(metin)) ? donemler[0] : donemler[1], bas = olcum(d.bas), son = d.son === bugun ? k : olcum(bugun), fark = bas && son && son.abone - bas.abone, ne_zaman = d.ad.toLocaleLowerCase("tr");
    return [Number.isFinite(fark) ? `${fark < 0 ? `Evet, ${ne_zaman} ${say(-fark)} abone eksildi` : fark ? `Hayır, ${ne_zaman} ${say(fark)} abone arttı` : `Hayır, ${ne_zaman} abone sayısı değişmedi`}.` : "O dönemin başındaki sayı kayıtta yok, eksilen var mı söyleyemem.", `Kanalın ${say(k.abone)} abonesi var.`];
  }
  if (/dus|azal/.test(sade(metin))) {
    const ne = soz(ABONE).test(sade(metin)) ? "abone" : "izlenme", [once, orta] = [14, 7].map((n) => olcum(gun(simdi - n * GUN_MS)));
    if (orta && once) { const son = k[ne] - orta[ne], eski = orta[ne] - once[ne]; return [`${son < eski ? "Evet, düştü" : son > eski ? "Hayır, arttı" : "Hayır, aynı"}: son 7 günde ${isaretli(son)} ${ne}, ondan önceki 7 günde ${isaretli(eski)}.`, `Toplam ${say(k[ne])}.`]; }
  }
  const degisim = donemler.map((d) => [d.ad, olcum(d.bas), d.son === bugun ? k : olcum(bugun)]).filter(([, x, y]) => x && y).map(([soz, x, y]) => `${soz} ${isaretli(y.abone - x.abone)} abone ve ${isaretli(y.izlenme - x.izlenme)} izlenme geldi.`);
  const eksik = /dus|azal/.test(sade(metin)) && "Ondan önceki haftanın ölçümü kayıtta yok, düşüp düşmediğini söyleyemem.";
  return [`Kanalın ${say(k.abone)} abonesi ve toplam ${say(k.izlenme)} izlenmesi var.`, ...(degisim.length || !soz(DONEM).test(sade(metin)) ? degisim : ["O dönemin başındaki sayı kayıtta yok, değişimi söyleyemem."]), eksik];
}

async function kusurCumlesi(o) {
  const v = (await oku(o, "inceleme"))?.videolar?.[0];
  if (!v) return ["Daha incelediğim video yok."];
  const yaz = (k, ek = "") => Object.entries(k || {}).filter(([kod]) => KUSURLAR[kod]).map(([kod, nolar]) => `${nolar.length ? `${nolar.join(", ")}. sahnede ` : ""}${KUSURLAR[kod].ad}${ek}`), l = [...yaz(v.k), ...yaz(v.o, " olabilir")], n = kaliteNotu(v);
  return [`Son incelediğim video ${ad(v.b)}${n === null ? "" : `, notu 100 üzerinden ${n}`}.`, l.length ? `Gördüklerim: ${l.join("; ")}.` : v.kor ? "Karelerini okuyamadım, üretim notlarında kusur yok." : "Göze batan kusur görmedim."];
}

/** "Bu hafta nasıl gitti": son 7 gün, ondan önceki 7 günle yan yana. Ölçümü olmayan haftanın sayısı yazılmaz. */
async function haftaCumlesi(o, gecmis, simdi) {
  const token = await o.a.ytAccessToken(o.env).catch(() => ""), k = token && (await kanalOku(o, token).catch(() => null)), gunluk = (await oku(o, "kanal_gunluk")) || [], once = (n) => gun(simdi - n * GUN_MS);
  const [bas, orta] = [13, 6].map((n) => gunluk.find((x) => x.gun === once(n))), ilk = gecmis.at(-1)?.ts;
  const yaz = (ad_, d, x, y) => {
    const l = gecmis.filter((v) => v.durum !== "hata" && icinde(d)(gun(v.ts))).length, kanal = x && y && `${isaretli(y.abone - x.abone)} abone ve ${isaretli(y.izlenme - x.izlenme)} izlenme geldi`;
    return `${ad_} ${[ilk && gun(ilk) <= d.son && (l ? `${l} video bitti` : "biten video yok"), kanal].filter(Boolean).join(", ") || "üretim kaydı yok"}.`;
  };
  const [yeni, eski] = orta && bas && k ? [k.izlenme - orta.izlenme, orta.izlenme - bas.izlenme] : [];
  return [
    yaz("Son 7 günde", { bas: once(6), son: once(0) }, orta, k), yaz("Ondan önceki 7 günde", { bas: once(13), son: once(7) }, bas, orta), yeni !== undefined && `İzlenme ${yeni > eski ? "yükseldi" : yeni < eski ? "düştü" : "aynı kaldı"}.`,
    !k ? "YouTube şu an yanıt vermiyor, abone ve izlenmeyi okuyamadım." : !(orta && bas) && "Ölçümü eksik olan hafta için abone ve izlenme yazmadım.", ilk && gun(ilk) > once(13) && `Üretim kaydımın başı ${tarih(ilk)}, öncesini sayamam.`,
  ];
}

/** YouTube'un yanıtı uzarsa Mert beklemez. */
const bekle = (is) => Promise.race([is, new Promise((ok) => setTimeout(ok, BEKLEME_MS, [SUSTU]))]);

/** Sorunun yanıtı olan cümleler. uretilen: şu an üretilenin { ad, yuzde } bilgisi. */
async function ayarHaliCumlesi(o, metin) {
  const x = sade(metin), [, alan] = AYARI.find(([k]) => soz(k).test(x)) || [], ayar = alan && (await o.a.sihirbazAyar(o.env).catch(() => null)), a = ayar && VIDEO_AYAR[alan], deger = a?.degerler[ayar[alan]];
  if (!deger) return [];
  const ad = deger.ad.replace(/^[^\p{L}\d]+/u, ""), cins = alan === "anlatici" && ayar.cins !== "oto" ? `, sesi ${VIDEO_AYAR.cins.degerler[ayar.cins]?.ad.replace(/^[^\p{L}]+/u, "").toLocaleLowerCase("tr")}` : "";
  const kapali = ayar[alan] === "yok", evet = /kapali ?m[iu]|yok ?m[iu]/.test(x) ? (kapali ? "Evet, " : "Hayır, ") : /(?:acik|var) ?m[iu]/.test(x) ? (kapali ? "Hayır, " : "Evet, ") : "";
  return [`${evet}yeni videolarda ${a.ad.replace(/^[^\p{L}]+/u, "").toLocaleLowerCase("tr")}: ${ad}${deger.ne ? ` (${deger.ne})` : ""}${cins}.`.replace(/^y/, "Y"), `Değiştirmek için: ${a.ekran || "/ayarlar"}`];
}

export async function gunCevabi(o, tur, metin, hesap = {}, simdi = Date.now()) {
  const { uretilen, kira = 0 } = hesap;
  if (tur === "kur") return kurCevabi(kurSorusu(metin, sade), await kurOku(o.env, simdi), hesap);
  if (VIDEO_TURLERI[tur]) return (await bekle(videoCevabi(o, tur, metin, hesap, simdi, () => denemeCumlesi(o, simdi)))).filter(Boolean);
  const d = donem(metin, simdi);
  const gecmis = ["adet", "harcama", "gidecek", "paraNeden", "son", "bitti", "link", "ulasti", "yaptigi", "hataOldu", "yapilanlar", "taslak", "denemeler", "vakitli", "herSey", "hafta", "selam"].includes(tur) ? (await gecmisOku(o)) || [] : [], son = gecmis[0];
  const yer = tur === "ulasti" && Object.keys(YERLER).find((y) => sade(metin).includes(y.slice(0, 5)));
  const harcama = async (d, donemli) => { // "vds kaç para yaktı": dönem söylenmediyse bugün ve bu ay
    const pod = d.bas > gun(simdi - 32 * GUN_MS) && (await oku(o, "pod_harcama"));
    return donemli ? harcamaCumlesi(gecmis, d, pod, kira) : [harcamaCumlesi(gecmis, d, pod, 0)[0], ...harcamaCumlesi(gecmis, donem("bu ay", simdi), pod, kira)];
  };
  const l = tur === "ayarHali" ? await ayarHaliCumlesi(o, metin) : tur === "podHali" ? durumlar(metin, hesap) : tur === "kusurlar" ? kusurlarCumlesi((await kendiRaporu(o.env, simdi)).video) : tur === "kacVideo" ? ((c) => (c.length > 1 ? [c[1], c[0]] : ["Hesap yapacak kadar bitmiş video kaydı ya da bakiye bilgim yok."]))(hesaplar(metin, { ...hesap, kuyruk: null }, simdi)) : tur === "birVideo" ? birVideoCumlesi(metin, hesap) : yer ? await ulastiCumlesi(o, yer) : tur === "yaptigi" ? await yaptigiCumlesi(o, metin, gecmis, d, uretilen, simdi) : tur === "adet" ? adetCumlesi(gecmis, d, uretilen, simdi) : tur === "paraNeden" ? [...(await harcama(donem("bugün", simdi), false)), `Pod açıkken saatte ${para(KART_SAAT)} yazar${kira ? ", disk kirası pod kapalıyken de işler" : ""}.`] : tur === "kurulu" ? ((l) => (/^Kurulu deneme/.test(l[0]) ? ["Kurulu üretim saati yok, pod sen üretimi başlatınca açılır.", "Saat kurmak için: /otopilot"] : l))(await denemeCumlesi(o, simdi)) : tur === "podSon" ? await podSonCumlesi(o, hesap) : tur === "onarimSayisi" ? await onarimSayisiCumlesi(o, metin, d) : tur === "gidecek" ? [...(/bu (?:ay|hafta)/.test(sade(metin)) && !kira && !(await podHizi(o, simdi)).n ? await harcama(d, true) : []), ...(await gidecekCumlesi(o, metin, hesap, simdi))] : tur === "harcama" ? await harcama(d, soz(DONEM).test(sade(metin))) : tur === "deneme" ? await denemeCumlesi(o, simdi)
    : tur === "selam" ? await selamCumlesi(o, metin, gecmis, hesap, simdi) : tur === "hafta" ? await bekle(haftaCumlesi(o, gecmis, simdi)) : tur === "yapilanlar" ? yapilanlarCumlesi(gecmis, metin, d) : tur === "taslak" ? taslakCumlesi(hesap, gecmis) : tur === "aboneHedefi" ? await aboneHedefiCumlesi(o, metin, simdi)
    : tur === "fikirler" ? ((n) => [n ? `Fikir defterinde ${n} fikir var.` : "Fikir defteri boş.", "Görmek için: /fikir"])((await fikirleriOku(o.a.kvGet, o.env).catch(() => [])).length)
    : tur === "yedek" ? ((k) => [k?.ts ? `Son yedek ${tarih(k.ts)} alındı.` : "Daha yedek alınmadı.", k?.oto === false ? "Otomatik yedek kapalı." : "Otomatik yedek açık.", "Şimdi almak için: /yedek al"])(await oku(o, "yedek"))
    : tur === "kendiHali" ? await kendiHaliCumlesi(o) : tur === "vakitli" ? await vakitliCumlesi(o, metin, gecmis, uretilen, simdi) : tur === "denemeler" ? await denemelerCumlesi(o, metin, gecmis, d, uretilen, simdi) : tur === "herSey" ? await herSeyCumlesi(o, metin, gecmis, hesap, simdi) : tur === "anahtarSuresi" ? await anahtarSuresiCumlesi(o, simdi) : tur === "suan" ? await suanCumlesi(o, metin, hesap, simdi) : tur === "hataOldu" ? await hataOlduCumlesi(o, gecmis, d) : tur === "kacGun" ? await kacGunCumlesi(o, hesap, simdi) : tur === "kanalAdi" ? await bekle(kanalAdiCumlesi(o))
    : tur === "otopilot" ? await otopilotCumlesi(o, metin) : tur === "acilmadi" ? await acilmadiCumlesi(o, simdi) : tur === "kusur" ? await kusurCumlesi(o)
    : ["son", "bitti", "link", "ulasti"].includes(tur) ? sonCumlesi(tur, gecmis, uretilen)
    : await bekle(kanalCumlesi(o, metin, simdi));
  const satirlar = l.filter(Boolean);
  return ["harcama", "gidecek"].includes(tur) && /\$[1-9]|\$0\.(?!00)/.test(satirlar.join(" ")) && /(?<![a-zA-ZÀ-ɏ])(?:lira|tl)/iu.test(metin) ? liraEkle(satirlar, await kurOku(o.env, simdi)) : satirlar;
}
