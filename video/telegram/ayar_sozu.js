/**
 * Mert'in ayar ve emir sözleri: "müzik olmasın artık", "videolar 20 saniye olsun", "otopilotu akşam 9 a al", "onaysız yayınla", "kuyruğu boşalt".
 * Hepsi yapay zekâya gidiyordu: günlük hakkı bitince iş görülmüyor, küçük model de ayarın adını ya da değerini karıştırabiliyordu.
 * Burada hiçbir iş yapılmaz, yalnız hangi iş olduğu söylenir: düğme isteyen iş (otopilotu açmak, yayın modu, silme, pod kapatma) yine düğmesini bekler.
 */
import { vakitSozu } from "./hatirlat_sozu.js";
import { yayinOku } from "./takvim.js";
import { ekranKusuru, gorulenKusur } from "./kusur_soyle.js";
import { hangiVideo, konusulanVideo, ONAY_BEKLER, sozBaglami, yakinNot } from "./is_sozu.js";
import { sade, soz, yalniz } from "./soru_kalibi.js";
import { tembel } from "./tembel.js";
import { DEFTER, yaziyiAc } from "./soz_defteri.js";

const RICA = (k, unlu = "a") => `${k}(?:s${unlu}na|sene|${unlu}l[iu]m|elim|[iu]ver|${unlu}?r ?m[iu]s[iu]n|[iu]r ?m[iu]s[iu]n|er ?m[iu]s[iu]n)?`;
const HEP = "artik|bundan (?:sonra(?:ki(?:ler)?)?|boyle)|hep|hepsi(?:ni|nin|nde)?|her zaman|butun|tum|her video(?:da|nun|yu)?|yeni videolar(?:da|in|i)?|videolar(?:da|in|im|i|imiz|imizin|imizda|imi|imizi)?|varsayilan";
const OLSUN = `olsun(?:lar)?|${RICA("yap")}|ayarla|${RICA("cek", "e")}|${RICA("uret", "e")}|cikar`, VIDEO = "video(?:yu|nun|su|lari)?", LUTFEN = "lutfen|hadi|abi|kocum|sen|tamam";
const KAPAT = `${RICA("kapat")}|${RICA("kaldir")}|${RICA("cikar")}|olmasin|koyma|ekleme|cikmasin|yazma|istemiyorum|gerek yok`, AC = `${RICA("ac")}|geri (?:ac|getir|koy)|olsun`;
const emir = (x, ne, yap, ...ek) => soz(ne).test(x) && soz(yap).test(x) && yalniz(ne, yap, HEP, LUTFEN, ...ek).test(x);
const ayar = (id, deger) => ({ isler: [{ is: "ayar", id, deger }] }), ekran = (komut) => ({ ekran: komut });

// Her kural: [o söz hiç geçmiyorsa kalıpları kurma, işi bulan işlev, yalnız yeni videoların ayarı mı]
const ALTYAZI = "altyazi(?:yi|lari|lar|nin)?", STIL = { parlak: "parlak", etiket: "etiket(?:li)?", neon: "neon", karaoke: "karaoke", tek: "tek kelime(?:lik)?", klasik: "klasik|sade" };
const MUZIK = "(?:fon |arka plan )?muzi(?:k|gi|gin|kler|kleri)", ANLATAN = "anlat(?:ici|iciyi|icinin|an|ani|anin)(?: ses(?:i|ini))?|seslendir(?:en|me|meyi)|ses(?:i|ini)?|okuyan";
function videoAyari(x) {
  if (/altyazi/.test(x)) {
    if (/altyazisiz/.test(x)) return yalniz("altyazisiz", HEP, OLSUN, LUTFEN).test(x) && ayar("altyazi", "yok");
    if (emir(x, ALTYAZI, KAPAT)) return ayar("altyazi", "yok");
    const stil = Object.keys(STIL).find((k) => soz(STIL[k]).test(x));
    if (stil && emir(x, ALTYAZI, OLSUN, STIL[stil], "stil(?:i|inde)?")) return ayar("altyazi", stil);
    if (emir(x, ALTYAZI, AC)) return ayar("altyazi", "oto");
    return emir(x, ALTYAZI, `${RICA("degistir", "e")}|${RICA("buyut", "e")}|${RICA("kucult", "e")}|${RICA("sec", "e")}`, "reng(?:i|ini)|stil(?:i|ini)|boyut(?:u|unu)|font(?:u|unu)|yazi tipi(?:ni)?|biraz") && ekran("/altyazi");
  }
  if (/muzi/.test(x)) {
    if (/muziksiz/.test(x)) return yalniz("muziksiz", HEP, OLSUN, LUTFEN).test(x) && ayar("muzik", "yok");
    if (emir(x, MUZIK, `${RICA("kis")}|${RICA("azalt")}|${RICA("dusur", "e")}|kisik`, "ses(?:i|ini)?|biraz|daha|cok|az", OLSUN)) return ayar("muzik", "kisik");
    return (emir(x, MUZIK, KAPAT) && ayar("muzik", "yok")) || (emir(x, MUZIK, `${AC}|normal`) && ayar("muzik", "oto"));
  }
  const cins = soz("kadin|bayan").test(x) ? "kadin" : soz("erkek").test(x) ? "erkek" : "";
  if (cins) return emir(x, ANLATAN, OLSUN, "kadin|bayan|erkek") && ayar("cins", cins);
  if (/\d/.test(x)) {
    const [, n] = x.match(/(?:^| )(\d{1,2})(?= |$)/) || [], res = soz("4 ?k").test(x) ? "4K60" : soz("1080p?").test(x) ? "1080p60" : soz("720p?").test(x) ? "720p60" : "";
    if (res) return emir(x, `${HEP}|kalite(?:yi|si|sini)?|cozunurluk|cozunurlugu`, OLSUN, "4 ?k|1080p?|720p?", VIDEO, "kalite(?:yi|si|sini|de)?|cozunurluk|cozunurlugu") && ayar("kalite", res);
    return [5, 10, 15, 20, 25, 30].includes(Number(n)) && emir(x, `${HEP}|sure(?:yi|si|sini)?`, OLSUN, "\\d{1,2}", "saniye(?:lik|ye)?|sn|sure(?:yi|si|sini)?", VIDEO) && /saniye|sn|sure/.test(x) && ayar("sure", String(Number(n)));
  }
  if (soz("yatay|dikey|shorts?").test(x)) return emir(x, HEP, OLSUN, "yatay|dikey|shorts?") && ayar("bicim", soz("yatay").test(x) ? "video" : "short");
  const konus = x.match(/(?:^| )konus(ma)?sun(?:lar)?(?= |$)|(?:^| )konus(ma)sin(?:lar)?(?= |$)/);
  return konus && soz(HEP).test(x) && yalniz(HEP, LUTFEN, "kisiler|karakterler|insanlar|kahramanlar|ekrandakiler", "konus(?:ma)?s[iu]n(?:lar)?|kendi(?:leri)?|kendi sesiyle").test(x) && ayar("konusma", konus[1] || konus[2] ? "kapali" : "acik");
}

// "Videolar çok kısa", "altyazı okunmuyo", "kaliteyi yükselt": neyin değişeceği belli, kaç olacağı değil. O ayarın ekranı açılır, seçimi Mert yapar.
const COK = "cok|biraz|daha|fazla|hep|hala|boyle", AYAR_SIKAYETI = [
  ["/video_ayar sure", "video(?:lar|larin suresi|larin)?|sure(?:si|ler|leri)?|videolarin suresi", "kisa(?:lar)?|uzun(?:lar)?|uzasin|uzat(?:alim|sana)?|kisalt(?:alim|sana)?|kisalsin|kisa (?:kaliyo?r?|oluyo?r?|geliyo?r?)|uzun (?:oluyo?r?|geliyo?r?|suruyo?r?)", /videolar|sure/],
  ["/video_ayar res", "kalite(?:yi|si|ler)?|cozunurluk|cozunurlugu|(?:video|goruntu)(?:lar|larin|nun)? kalite(?:si|sini)", "dusuk|kotu|yukselt(?:elim|sene)?|artir(?:alim|sana)?|arttir|yuksek olsun|iyi olsun|yukselsin|artsin", /kalite|cozunurl/],
  ["/altyazi", "alt ?yazi(?:lar|lari|yi|nin boyutu)?|yazilar", "kucuk(?: kaliyo?r?)?|buyusun|buyuk olsun|buyut(?:elim|sene)?|okunmuyo?r?|gorunmuyo?r?|kucult(?:elim|sene)?|cok buyuk|baska olsun", /yazi/],
  ["/video_ayar muzik", "(?:fon |arka plan )?muzi(?:k|kler|gi|kleri)", "degissin|olsun|hep ayni|sikici|guzel degil", /(?:baska|degissin|ayni|sikici|degil).*muzi|muzi.*(?:baska|degissin|ayni|sikici|degil)/],
];
const ayarSikayeti = (x) => { const k = AYAR_SIKAYETI.find(([, ne, nasil, ucuz]) => ucuz.test(x) && emir(x, ne, nasil, COK, VIDEO, "baska")); return k && ekran(k[0]); };

const OTOPILOT = "oto ?pilot(?:u|un|umu)?", ekle0 = (n) => String(n).padStart(2, "0");
/** "Akşam 9 a", "sabah 10 30 da": "21:00". Saat yoksa ya da okunamıyorsa "". */
function saati(x) {
  const [, vakit, s, dk] = x.match(/(?:^| )(?:(sabah|ogle|oglen|ogleden sonra|ikindi|aksam|gece) )?(?:saat )?(\d{1,2})(?: (\d{2}|bucuk))?(?= (?:a|e|ya|ye|da|de|ta|te|i|u|yi|yu) | (?:yap|al|kur|olsun))/) || [];
  const n = Number(s), ogleden = /ogle|ikindi|aksam/.test(vakit || "") && n < 12 && !(vakit.startsWith("ogle") && n > 9), gece = vakit === "gece" && (n === 12 ? -12 : n > 7 && n < 12 ? 12 : 0);
  return s === undefined || n > 23 || (!vakit && n < 8) ? "" : `${ekle0(n + (gece || (ogleden ? 12 : 0)))}:${dk === "bucuk" ? "30" : dk || "00"}`; // "9 a al": vakit söylenmeden 8'den küçük saat belirsizdir
}
function otopilot(x) {
  if (emir(x, OTOPILOT, `${RICA("kapat")}|${RICA("durdur")}|dursun|kapansin|calismasin|istemiyorum`)) return { isler: [{ is: "otopilot_kapat" }] };
  if (emir(x, OTOPILOT, `${RICA("ac")}|${RICA("baslat")}|${RICA("calistir")}|calissin|baslasin`)) return { isler: [{ is: "otopilot", deger: "" }] };
  const YAPSIN = `${RICA("al")}|${RICA("kur")}|${RICA("yap")}|${RICA("ayarla")}|calissin|uretsin|yapsin|baslasin|olsun`, [, kota] = x.match(/(?:gunde|her gun) (\d{1,2}) (?:tane )?video/) || [];
  if (kota) return emir(x, OTOPILOT, YAPSIN, "gunde|her gun|\\d{1,2}|tane|video") && { isler: [{ is: "otopilot", deger: `günde ${kota} video` }] };
  const saat = emir(x, OTOPILOT, YAPSIN, "saat(?:i|ini|te)?|sabah|ogle|oglen|ogleden sonra|ikindi|aksam|gece|\\d{1,2}|bucuk|a|e|ya|ye|de|da|te|ta|i|u|yi|yu|her gun") && saati(x);
  return saat && { isler: [{ is: "otopilot", deger: `saat ${saat}` }] };
}

const GUN = ["pazartesi", "sali", "carsamba", "persembe", "cuma", "cumartesi", "pazar"], GUN_ADI = ["pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi", "pazar"];
/** "Her gün 3 video at", "günde 1 video yeter": otopilotun günlük adedi. Otopilot düğmesiz açılmaz. */
function gunlukAdet(x) {
  const KAC = { bir: 1, iki: 2, uc: 3, dort: 4, bes: 5 }, [, n] = x.match(/(?:gunde|her gun) (\d{1,2}|bir|iki|uc|dort|bes) (?:tane )?video/) || [], adet = KAC[n] || Number(n);
  return adet > 0 && emir(x, "gunde|her gun", `${OLSUN}|${RICA("at")}|yeter|ciksin|uretsin|yapsin|istiyorum`, "\\d{1,2}|bir|iki|uc|dort|bes|tane|kendin|kendi kendine|otomatik", VIDEO) && { isler: [{ is: "otopilot", deger: `günde ${adet} video` }] };
}

// Otopilot günlük adetle çalışır: haftalık adet günlere bölünür, günleri düğmeden önce yazar.
const HAFTANIN = { 1: "cumartesi", 2: "hafta sonu", 3: "pazartesi, çarşamba, cuma", 4: "pazartesi, çarşamba, cuma, pazar", 5: "hafta içi", 6: "pazartesi, salı, çarşamba, perşembe, cuma, cumartesi", 7: "her gün" };
/** "Haftada 5 video yap" → hafta içi günde 1; "pazar hariç her gün 2 video yap" → öteki altı gün günde 2. */
function haftalik(x) {
  const ASIRI = "(?:her )?(?:2|3|iki|uc) gunde (?:1|bir|bi)(?: kere| kez| defa)?|(?:her )?gun ?asiri";
  if (soz(ASIRI).test(x)) return emir(x, ASIRI, `${OLSUN}|${YAYINLA}|${RICA("uret")}|yeter|ciksin|uretsin|yapsin|istiyorum`, "1|bir|bi|tane|kendin|otomatik|sadece|yalniz", VIDEO, OTOPILOT) ? { isler: [{ is: "otopilot", deger: `${/(?:3|uc) gunde/.test(x) ? "pazartesi, perşembe" : HAFTANIN[3]} günde 1 video` }] } : null;
  const SAYI = { bir: 1, iki: 2, uc: 3, dort: 4, bes: 5, alti: 6, yedi: 7, on: 10 }, ADET = `\\d{1,2}|${Object.keys(SAYI).join("|")}`, YAP = `${OLSUN}|${RICA("at")}|${RICA("uret")}|yeter|ciksin|uretsin|yapsin|istiyorum`;
  const kac = (s) => SAYI[s] || Number(s), [, n] = x.match(new RegExp(`(?:^| )(${ADET}) (?:tane )?video`)) || [];
  if (soz("haftada").test(x)) {
    const bos = x.match(new RegExp(`(?:^| )haftada (${ADET}) gun (?:de |da |bile )?(?:hic )?(?:video(?:lar)? )?(dinlen|dinlensin|dinlenelim|ara ver|ara verelim|mola ver|tatil yap|bos gec|bos kalsin|(?:yap|uret|at|cek|calis|yayinla)ma(?:yalim|sin)?|(?:yap|uret|at|cek|calis|yayinla)(?:alim|elim|sin)?)$`)); // "haftada bir gün dinlen" otopilotu bütünüyle kapattırıyordu
    const calisilan = bos && (/^(?:din|ara|mola|tatil|bos)|ma/.test(bos[2]) ? 7 - kac(bos[1]) : kac(bos[1]));
    if (calisilan > 0 && calisilan <= 7) return { isler: [{ is: "otopilot", deger: HAFTANIN[calisilan], acikken: true }] };
    const gun = [7, 6, 5, 4, 3, 2, 1].find((g) => kac(n) % g === 0);
    return kac(n) > 0 && kac(n) / gun <= 10 && (gun > 1 || kac(n) === 1) && emir(x, "haftada", YAP, ADET, "tane|kendin|otomatik", VIDEO, OTOPILOT) ? { isler: [{ is: "otopilot", deger: `${HAFTANIN[gun]} günde ${kac(n) / gun} video` }] } : null;
  }
  const HARIC = "haric|disinda", GUNLER = `${GUN.join("|")}|hafta ?sonu`;
  if (!soz(HARIC).test(x) || !emir(x, GUNLER, YAP, HARIC, "gun(?:u|leri)?|ve|ile|her gun|gunde|tane", ADET, VIDEO, OTOPILOT)) return null;
  const kalan = GUN_ADI.filter((_, i) => !soz(GUN[i]).test(x) && !(i > 4 && soz("hafta ?sonu").test(x)));
  return { isler: [{ is: "otopilot", deger: `${kalan.join(", ")}${n ? ` günde ${kac(n)} video` : ""}` }] };
}

/** "Pazar günü üretme", "hafta sonu video yapma", "sadece hafta içi üret": otopilotun günleri. "Yarın üretme" bir günlüktür, buradan geçmez. */
function otopilotGunu(x) {
  const ZAMAN = `${GUN.join("|")}|hafta ?sonu|hafta ?ici|her gun`, ARA = "gun(?:u|leri|lerinde)?|ve|ile|her|sadece|yalniz|yalnizca|da|de", URETME = "(?:uretme|yapma|cekme|calisma)(?:sin|yalim)?|olmasin|dursun|atlansin|istemiyorum", URET = `${RICA("uret")}|${RICA("yap")}|${RICA("calis")}|uretsin|yapsin|calissin|olsun`;
  const yok = emir(x, ZAMAN, URETME, ARA, VIDEO, OTOPILOT), var_ = !yok && soz("sadece|yalniz|yalnizca|her gun|oto ?pilot").test(x) && emir(x, ZAMAN, URET, ARA, VIDEO, OTOPILOT);
  if (!yok && !var_) return null;
  const secili = GUN.map((g, i) => soz(g).test(x) || soz(i < 5 ? "hafta ?ici" : "hafta ?sonu").test(x)), kalan = GUN_ADI.filter((_, i) => secili[i] !== yok);
  return soz("her gun").test(x) ? var_ && { isler: [{ is: "otopilot", deger: "her gün", acikken: true }] } : kalan.length > 0 && kalan.length < 7 && { isler: [{ is: "otopilot", deger: kalan.join(", "), acikken: true, ...(yok && { haric: secili.map((v, i) => (v ? i + 1 : "")).join("") }) }] };
}

const YAYINLA = `${RICA("yayinla")}|${RICA("yukle", "e")}|${RICA("paylas")}|yayinlansin|yuklensin|paylasilsin|${RICA("at")}`;
// "Önce bana sor" botun sorduğu herhangi bir şeye de denir: kendiliğinden yayın ancak söz yayını, videoyu ya da bundan sonrasını anıyorsa durur.
const onayaAl = (x) => (soz(`${YAYINLA}|(?:yayinla|yukle|paylas|at)m[ae](?:dan|den)?|cikmasin|${VIDEO}|${HEP}`).test(x) ? ayar("yayin_modu", "manuel") : ekran("/yayin_mod"));
function yayin(x) {
  if (yalniz(HEP, LUTFEN, "onaysiz|onay(?:imi)? almadan|onay beklemeden|onay istemeden|(?:bana )?sormadan", "yayinlama|yukleme|paylasma|atma", VIDEO).test(x) && soz("yayinlama|yukleme|paylasma|atma").test(x)) return onayaAl(x);
  if (emir(x, "once bana sor|bana sorup|bana sorarak|bana sor|onayimi al|onayimi alip|onaya dussun|onay iste", `${YAYINLA}|once bana sor|onayimi al|onaya dussun|onay iste`, VIDEO, "sonra|(?:yayinla|yukle|paylas|at)m[ae]d[ae]n") || (soz(HEP).test(x) && emir(x, "gizli(?:de)?", `${YAYINLA}|kalsin`, VIDEO))) return onayaAl(x);
  if (emir(x, "onaysiz|onay almadan|onay beklemeden|onay istemeden|(?:bana )?sormadan", YAYINLA, VIDEO, "herkese acik") || emir(x, "onay(?:i)?", "istemiyorum|isteme|sorma|gerek yok|kalksin|kaldir", VIDEO) || (soz(HEP).test(x) && emir(x, "herkese acik", YAYINLA, VIDEO))) return ayar("yayin_modu", "auto");
  return null;
}

const SESSIZ = "atma|gonderme|gelmesin|yazma|otmesin|otturme|calmasin|susun|sus|istemiyorum|kapat|rahatsiz etme|sessiz ol", HABER = "mesaj(?:i|lar|lari)?|bildirim(?:i|ler|leri)?|haber|telefon(?:um|u)?|beni";
const haber = (x) => emir(x, "gece(?:leri)?|ben uyurken", SESSIZ, HABER) ? ayar("sessiz_saatler", "23:00-08:00")
  : emir(x, "rahatsiz etme|telefon(?:um)? otmesin|sessiz ol", "rahatsiz etme|otmesin|sessiz ol", "beni|telefon(?:um)?") ? ekran("/sessiz") : emir(x, "bildirim(?:i|ler|leri)", `${RICA("kapat")}|${RICA("ac")}|${RICA("ayarla")}|istemiyorum`) && ekran("/bildirimler");

// Bakiye uyarısı, kapanma süresi ve bağlı hesapların yüklemesi: eşik ya da hesap seçilecekse ekranı açılır.
function paraHesap(x) {
  const ESIK = "bakiye(?:m|miz)?|param(?:iz)?|para", UYAR = "haber ver|uyar|soyle|bildir|yaz", [, n] = x.match(/(?:^| )(\d{1,2}) dolar/) || [];
  if (emir(x, "bakiye uyarisi(?:ni)?", `${OLSUN}|${RICA("degistir", "e")}`, "\\d{1,2}", "dolar(?:a|da|i)?") || (n && emir(x, ESIK, UYAR, "\\d{1,2}", "dolar(?:a|in|dan)?", "altina|az|asagi|inince|dusunce|kalinca|inerse|duserse|kalirsa|olunca"))) return ["1", "2", "5", "10"].includes(n) ? ayar("bakiye_uyarisi", n) : ekran("/uyari");
  if (emir(x, "pod(?:u)?|makine|vds", "kapansin", "\\d{1,2}|yarim|bes|on", "dakika|dk|saniye|sn|saat", "sonra|bos(?:ta)?|kalinca|bekleyip|is bitince")) return ekran("/kapanma");
  return emir(x, "(?:tiktok|insta(?:gram)?)(?:a|u|i|ya)?", `yukleme|paylasma|atma|${RICA("kapat")}|${RICA("ac")}`, VIDEO, "a|e") && ekran("/sosyal");
}

const ONAYLA = "onayla(?:sana|dim)?|onayliyorum|onay (?:ver|veriyorum)|yayinla(?:sana)?|herkese ac(?:sana)?|yayina (?:al|ver)(?:sana|sene)?|bas yayina|ciksin yayina|(?:koy|yukle|at) youtube ?[ae]|youtube ?[ae] (?:koy|yukle|at)(?:sana|sene)?|(?:paylas|yolla|yayinla) gitsin|guzel yukle";
/** "İkinciyi sil", "sonuncuyu başa al": kuyruktaki işin sırası. Az önce başka bir şey konuşulduysa neyin ikincisi olduğu bilinmez, buradan geçmez. */
const NUMARA = (n) => `${n} ?(?:nci|inci|uncu|ncu)(?:yi|yu|sini|sunu)?|${n} (?:yi|yu|u|i|numara(?:yi|li|lisini)?|nolu)`; // "3 işi sil" üçüncü değil, üç iştir
const SIRASI = [[`ilk(?:i|ini)?|birinci(?:yi|sini)?|bastaki(?:ni)?|en ustteki(?:ni)?|en yukaridaki(?:ni)?|${NUMARA(1)}`, 0], [`ikinci(?:yi|sini)?|${NUMARA(2)}`, 1], [`ucuncu(?:yu|sunu)?|${NUMARA(3)}`, 2], [`dorduncu(?:yu|sunu)?|${NUMARA(4)}`, 3], [`besinci(?:yi|sini)?|${NUMARA(5)}`, 4], ["sonuncu(?:yu|sunu)?|sondaki(?:ni)?|en son(?:daki|dakini)?|en alttaki(?:ni)?|en asagidaki(?:ni)?", -1]];
function siradaki(d, x, sonNot) {
  const secilen = SIRASI.filter(([k]) => soz(k).test(x.replace(/ ilk ciksin/, " "))), [[, no] = []] = secilen, AD = SIRASI.map(([k]) => k).join("|"), ARA = "kuyruk(?:ta|tan|taki)|sira(?:da|dan|daki(?:ni)?)?|video(?:yu|su|sunu)?|is(?:i|ini)?|olan(?:i)?", kuyrukta = /kuyru|\bsira/.test(x) || /ekran açıldı: \/kuyruk|(?:Kuyrukta|Sırada) \d+ video/u.test(sonNot);
  if (secilen.length !== 1 || (!kuyrukta && sonNot)) return null;
  const SILSIN = `${RICA("sil")}|${RICA("iptal et")}|iptal|${RICA("cikar")}|${RICA("kaldir")}|${RICA("at")}|vazgectim|gitsin|istemiyorum`, ONE = "(?:en )?(?:one|basa) (?:al|cek|gecir|gecsin|gelsin|koy)(?:sana|sene|alim|elim)?|ilk ciksin|once (?:ciksin|olsun|yapilsin)";
  const sil = (kuyrukta || !/video/.test(x)) && emir(x, AD, SILSIN, ARA), one = !sil && emir(x, AD, ONE, ARA);
  if (!sil && !one) return null;
  const k = d.kuyruk.at(no);
  return !k ? { yanit: d.kuyruk.length ? `Kuyrukta ${d.kuyruk.length} video var.` : "Kuyruk boş." } : { isler: [sil ? { is: "kuyruk_sil", id: String(k.id) } : { is: "kuyruk_tasi", id: String(k.id), deger: "bas" }] };
}

/** Kuyruk, üretim ve son videonun işleri. Hangi videonun olduğu kayıttadır. */
function isler(d, x, metin, gecmis, simdi) {
  const sonNot = gecmis.findLast((m) => m.role === "model")?.parts?.[0]?.text || "", onayla = emir(x, ONAYLA, ONAYLA, "tamam|olur|guzel|evet|gitsin|hemen", "video(?:yu|lari)?|bunu|onu");
  if (onayla && !sonNot.includes(ONAY_BEKLER) && !/\?\s*$/.test(sonNot)) { // düğmesi duran ya da sorulan bir şey varsa söz ona aittir
    const l = d.gecmis.filter((k) => k.durum === "onay" && k.videoId), konusulan = l.length > 1 ? konusulanVideo(d, gecmis, simdi) : l[0];
    return !l.length ? { yanit: "Onay bekleyen video yok." } : l.length > 1 && (/hepsi|butun|tum|videolari/.test(x) || !l.includes(konusulan)) ? { ekran: "/onaylar" } : { isler: [{ is: "yayinla", id: konusulan.videoId }] };
  }
  if (/kapa[kg]/.test(x) && emir(x, "kapa(?:k|gi|gini)(?: yazisi(?:ni)?)?", `${RICA("degistir", "e")}|degis|kotu|guzel degil|begenmedim|olmamis`, "cok|hic|son video(?:nun)?|video(?:nun)?|yazi(?:yi|sini)?")) return ((k) => (k ? ekran(`/cizmeden ${k.id} kapak`) : { yanit: "Kapağı değişecek biten video yok." }))(konusulanVideo(d, gecmis, simdi) || d.gecmis.find((k) => k.durum !== "hata"));
  const sozlu = BOTA.find(([k]) => soz(k).test(x) && yalniz(k, LUTFEN, "cok|niye|neden|bu kadar|hep|bot").test(x));
  if (sozlu) return { yanit: sozlu[1] };
  const git = [["(?:bana )?yardim(?: et(?:sene)?| lazim)?|ne(?:ler)? yapabilirsin|ne(?:ler)? yapabiliyo(?:n|sun|rsun)", "/yardim"], ["ne yapmam (?:lazim|gerek)|ne yapcam|ne yapacagim|nerden baslayayim", "/rehber"], ["geri don|ana ?menu(?:ye don)?|menuye don|basa don", "/start"], ["kanal(?:i|im|imi)? (?:goster|ac)(?:sana|sene)?", "/videolar"]].find(([k]) => soz(k).test(x) && yalniz(k, LUTFEN).test(x));
  if (git) return ekran(git[1]);
  // "Beğenmedim": neresinin olmadığı düğmeyle sorulur. Az önce senaryo, liste ya da ekran konuşulduysa onu anlatıyor olabilir.
  if (d.gecmis[0] && !/kuyru|yeni video|senaryo|öneri|ekran açıldı/iu.test(sonNot) && emir(x, "begenmedim|olmamis|olmadi bu|(?:cok |hic )?(?:kotu|sacma|berbat|rezalet|guzel degil)(?: olmus)?", "begenmedim|olmamis|olmadi bu|(?:cok |hic )?(?:kotu|sacma|berbat|rezalet|guzel degil)(?: olmus)?", "bu|hic|cok|video|son video|videoyu")) return { yanit: "Neresi olmamış? Aşağıdan seç ya da nesi kötü yaz, düzeltirim.", ekran: "/kusur son" };
  const sirada = siradaki(d, x, yakinNot(gecmis, simdi));
  if (sirada) return sirada;
  const SIL = `${RICA("sil")}|${RICA("iptal et")}|iptal|${RICA("cikar")}|${RICA("kaldir")}`, ilk = d.kuyruk.find((k) => !(d.u && String(d.u.id) === String(k.id)));
  if (emir(x, "kuyru(?:gu|k|ktakileri|ktakilerin|gun|ktaki)", `${RICA("bosalt")}|${RICA("temizle")}|${SIL}`, "hepsini|tamamini|komple|isleri|videolari")) return { isler: [{ is: "kuyruk_temizle" }] };
  if (emir(x, "(?:ilk )?siradaki(?:ni)?", SIL, VIDEO, "isi")) return ilk ? { isler: [{ is: "kuyruk_sil", id: String(ilk.id) }] } : { yanit: "Kuyrukta silinecek video yok." };
  if (d.diziler?.length && emir(x, "(?:ikinci|ucuncu|yeni|sonraki|siradaki|devam|\\d{1,2}|(?:bi|bir)(?: tane)?(?: daha)?) bolum(?:u|unu)?|dizi(?:nin|yi|ye)? devam(?:i|ini)?", `${RICA("yap")}|${RICA("cek", "e")}|${RICA("uret", "e")}|${RICA("yaz")}|${RICA("ekle", "e")}|et(?:sene|tir|elim)?`, "dizinin|dizi(?:ye|yi)|daha")) return { isler: [{ is: "dizi_bolum", ...((y) => y && { id: y.id })(d.diziler.find((y) => yakinNot(gecmis, simdi).includes(y.ad))) }] };
  if (emir(x, "(?:butun |tum )?(?:video )?ayarlar(?:i|imi)?", `${RICA("sifirla")}|varsayilana (?:don|dondur)|eski haline getir|ilk haline getir`)) return { yanit: "Video ayarları burada. Değiştirdiğin bir ayar varsa en altta Varsayılana Dön düğmesi çıkar.", ekran: "/video_ayar" };
  if (emir(x, "uretimi|cizimi|uretileni", `${RICA("durdur")}|${RICA("iptal et")}|${RICA("kes")}|${RICA("birak")}|dur`)) return d.u ? { isler: [{ is: "pod_kapat", id: d.h?.uretim?.[0]?.id || "" }] } : null;
  const son = x.match(/^(?:hadi |lutfen |su )?(?:en )?son video(?:yu|mu|muzu) (.+)$/)?.[1], video = (is) => ((id) => (id ? { isler: [{ is, id }] } : { yanit: "YouTube'a yüklenmiş bir videon yok." }))(hangiVideo(d, { is, id: "" }, metin));
  if (!son) return null;
  if (yalniz(RICA("yayinla"), RICA("herkese ac"), RICA("yayina al"), RICA("yayina ver"), "herkese acik yap|hemen|artik").test(son)) return video("yayinla");
  return yalniz(RICA("gizle", "e"), RICA("gizliye al"), RICA("yayindan kaldir"), "gizli yap|hemen|artik").test(son) && video("gizle");
}

const BOTA = [
  ["yavas(?:sin|ladin)|(?:gec|yavas) (?:cevap veriyo|yaziyo|donuyo|konusuyo)(?:n|sun|rsun)|(?:cevap|yanit) vermiyo(?:n|sun|rsun)", "Hazır bildiğim sözlere hemen yanıt veririm. Bilmediğimi ücretsiz yapay zekâya sorarım, yavaşlık oradan gelir. Hazır bildiklerim her gün artıyor; yanıtım gecikirse aynı sözü bir kez daha yaz."],
  ["(?:bana |sana |bota )?(?:yeni )?(?:bi |bir |su )?ozellik (?:ekle(?:yelim|yecem|ycem)?|lazim)|(?:sana )?(?:bi |bir )?(?:sey|seyler) ogretce(?:m|gim)|(?:bunu |bi sey |bir sey )?ogrenmen lazim|sunu da yapabilsen|(?:bot )?sunu da yapsin", "Ne yapmamı istediğini bir cümleyle yaz, geliştirme defterime alırım. Örnek: \"panele dünkü izlenmeyi ekle\"."],
];
const VIDEO_ISLERI = /(?:^| )(?:at|yayinla|yukle|paylas|koy|birak|ertele|kalsin|ciksin)|gormesin|sakla|ozel yap|geri cek|bas(?:lik|lig)|aciklama|etiket|ilk yorum|senaryo|hikaye|duzen|duzelt|gizle|gizliye|yayindan|sil|kaldir|tik ?tok|insta|video(?:lari|lar|yu)|kanal|bildirim|haber ver/;
/**
 * "Başlığını değiştir", "açıklamayı düzelt", "bunu gizle", "videoyu tiktok a da at": konuşulan videonun, konuşulan yoksa son videonun ekranı. Silmek ve gizlemek düğmesini bekler.
 * Az önce senaryo ya da kuyruk konuşulduysa veya bot bir şey sorduysa söz ona aittir, buradan geçmez.
 */
// "Akşama at", "yarın 8 de yayınla", "hafta sonuna koy": bekleyen videonun yayın saati. Saati hatirlat_sozu.js okur, düğmede yazılır; yinelenen ve birden çok saat otopilotun işidir.
const YAYIMLA = ((BU) => new RegExp(`^(?:(?:${BU}|hadi|tamam|youtube ?(?:a|ye)?) )*(?:${RICA("at")}|${RICA("yayinla")}|${RICA("yukle", "e")}|${RICA("paylas")}|${RICA("koy")}|${RICA("birak")}|${RICA("ertele", "e")}|(?:at|yayinl|paylas|koy|birak)arsin|yuklersin|(?:at|koy|birak|paylas|yayinla)(?:y?alim)|kalsin|ciksin|yayinlansin)(?: (?:${BU}|hadi|lutfen|artik))*$`))("bunu|onu|sunu|videoyu|(?:bu|o|son) videoyu");
const FIIL = /(?<![a-zA-ZÀ-ɏ])(?:at|koy|b[ıi]rak|ertele|y[uü]kle|payla[sş]|kals[ıi]n|yay[ıi]nla)[a-zA-ZÀ-ɏ]*(?=[^a-zA-ZÀ-ɏ]*$|\s+(?:bunu|onu|[sş]unu|videoyu|hadi|l[uü]tfen|art[ıi]k))/iu;
const GUNE = [[/(hafta ?son)una/giu, "$1u"], [/(yar[ıi]n|ak[sş]am|sabah|[oö][gğ]len)[ae](?![a-zA-ZÀ-ɏ])/giu, "$1"], [/(pazartesi|sal[ıi]|[cç]ar[sş]amba|per[sş]embe|cuma(?:rtesi)?)y[ae](?![a-zA-ZÀ-ɏ])/giu, "$1"], [/pazara(?![a-zA-ZÀ-ɏ])/giu, "pazar"], [/ gibi(?= )/giu, ""]];
/** "Akşama at", "yarın 8 de yayınla": yayın anı. Yalnız gün söylendiyse izleyicinin çok olduğu 19:00, hatırlatmanın 9:00'u değil. */
function yayinVakti(x, metin, simdi) {
  if (!/(?:^| )(?:at|yayinla|yukle|paylas|koy|birak|ertele|kalsin|ciksin)/.test(x) || x.split(" ").length > 8 || /^(?:onda|bir ?de) /.test(x) || /\d[./]\d+ +\d/.test(metin)) return "";
  const yazi = GUNE.reduce((t, [r, y]) => t.replace(r, y), metin), v = vakitSozu(yazi, simdi);
  if (!v || v.her || v.diger?.length || !YAYIMLA.test(sade(v.metin))) return "";
  const soylenen = /(?:saat|dakika|dk) ?(?:sonra|e |ye )/.test(x) ? 0 : yayinOku(yazi.replace(FIIL, "yayınla"), simdi), saat = new Date(v.ts + 10800000).toISOString().slice(11, 16);
  const ts = soylenen && (/(?<!\d)0\d[:.]/.test(yazi) || (saat < "06" && !/gece|sabah/.test(x))) ? soylenen : v.ts + (!soylenen && saat === "09:00" && !/sabah|dokuz|dakika/.test(x) ? 36000000 : 0); // "07.00" akşam yedi, "saat 1 de" gecenin biri değildir
  return ts > simdi + 300000 && ts < simdi + 14 * 86400000 ? new Date(ts + 10800000).toISOString().slice(0, 16).replace("T", " ") : "";
}
function videoIsi(d, x, metin, gecmis, simdi) {
  const sonNot = gecmis.findLast((m) => m.role === "model")?.parts?.[0]?.text || "";
  if (/kuyru|yeni video|senaryo|öneri|yaz[ıi]l[ıi]yor|ekran açıldı: \/(?:is|duzenle|onizle|sahne|dizi)|\?\s*$/iu.test(sonNot)) return null;
  const O = "bu|o|su|bunun|onun|sunun|en son|son|video|videonun|videomun", ONU = "bunu|onu|sunu", BUNU = `${ONU}|video(?:yu|mu|muzu)`, GOSTER = `${RICA("goster", "e")}|ne|neydi|neler|nedir`, DEGIS = `${RICA("degistir", "e")}|${RICA("duzelt", "e")}|${RICA("yenile", "e")}`;
  const yuklu = (k) => Boolean(k?.videoId) && k.durum !== "silindi", konu = konusulanVideo(d, gecmis, simdi), onda = konu && (sonNot.includes(konu.baslik) || sonNot.includes(String(konu.id))), isaret = soz(`${ONU}|bunun|onun|sunun`).test(x);
  if (isaret && !onda) return null; // "bunu sil" neyi gösteriyor belli değil
  const yt = konu ? (yuklu(konu) ? konu : null) : d.gecmis.find(yuklu), biten = konu || d.gecmis.find((k) => k.durum !== "hata"), ac = (k, komut) => (k ? ekran(komut(k)) : null);
  if (emir(x, "bas(?:lik|ligi|ligini)", `${DEGIS}|degis|guzel degil|kotu|begenmedim|olmamis`, O, "cok|hic|daha iyi")) return ac(yt, (k) => `/basliklar yaz ${k.videoId}`);
  if (emir(x, "aciklama(?:yi|si|sini)?|etiket(?:i|ler|leri|lerini)?|ilk yorum(?:u|unu)?", `${DEGIS}|${GOSTER}|${RICA("yaz")}|${RICA("ekle", "e")}`, O)) return ac(yt, (k) => `/yt ${k.videoId}`);
  if (/video|bunun|onun/.test(x) && emir(x, "senaryo(?:su|sunu)|hikaye(?:si|sini)", GOSTER, O)) return ac(biten, (k) => `/kayit ${k.id}`);
  if (/video/.test(x) && emir(x, BUNU, `${RICA("duzenle", "e")}|${RICA("duzelt", "e")}`, O)) return ac(biten, (k) => `/cizmeden ${k.id}`);
  if (emir(x, BUNU, `${RICA("gizle", "e")}|${RICA("gizliye al")}|${RICA("yayindan kaldir")}|${RICA("yayindan cek", "e")}|gizli yap|ozel yap|geri cek|sakla`, O) || yalniz("yayindan kaldir(?:sana)?|kimse gormesin|gizle(?:sene)?|geri cek|gizliye al(?:sana)?", LUTFEN).test(x)) return yt && { isler: [{ is: "gizle", id: yt.videoId }] };
  if (onda && yt && emir(x, ONU, `${RICA("sil")}|${RICA("kaldir")}`, "youtube(?:dan| dan)?|kanaldan|tamamen|komple", O)) return { sil: yt };
  if (/tik ?tok|insta/.test(x) && emir(x, "(?:tik ?tok|insta(?:gram)?)(?: ?(?:a|ta|da|ya|e))?", `${RICA("at")}|${RICA("yukle", "e")}|${RICA("paylas")}|${RICA("gonder", "e")}|${RICA("koy")}`, "da|de|ve", BUNU, O)) return { yanit: "Hangi videoyu göndereceksen numarasına bas.", ekran: "/sosyal videolar" };
  if (emir(x, "(?:son |eski |butun |tum |onceki )?(?:\\d{1,2} |iki |uc |dort |bes |on )?video(?:lar|lari|larimi|larimizi)|(?:dunku|ilk|onceki|eski) videoyu|son (?:\\d{1,2}|iki|uc|dort|bes|on) videoyu", `${RICA("goster", "e")}|${RICA("listele", "e")}|${RICA("getir", "e")}|${RICA("ac")}`)) return ekran("/gecmis");
  const vakti = yayinVakti(x, metin, simdi), bekleyen = konu ? yuklu(konu) && konu.durum !== "yayinda" && konu : d.gecmis.find((k) => k.videoId && ["onay", "gizli"].includes(k.durum));
  if (vakti && bekleyen) return { isler: [{ is: "zamanla", id: bekleyen.videoId, deger: vakti, kesin: true }] };
  const git = [["(?:yeni|ikinci|baska) (?:bi |bir )?(?:youtube )?kanal(?:i|imi)? (?:da )?(?:ekle|bagla)(?:yelim|yalim|sene|sana)?", "/sosyal bagla youtube"], ["(?:youtube )?kanal(?:i|imi|imizi)? (?:degistir(?:elim|sene)?)|baska (?:youtube )?kanala gec(?:elim|sene)?", "/youtube_bagla"], ["bildirim(?:ler)? (?:gelmiyo?r?|gelmedi|dusmuyo?r?)|(?:bana )?haber vermiyo(?:n|sun|rsun)", "/bildirimler"]].find(([k]) => soz(k).test(x) && yalniz(k, LUTFEN, "ni[yc]e|neden|artik").test(x));
  return git ? ekran(git[1]) : null;
}

// Söz defterinde kelimesi kelimesine duran ve hangi video olduğu sorulmayan söz: karşılığı oradadır. Yeni söz öğretmek = deftere söz eklemek.
const KESIN_IS = new Set(["ayar", "otopilot", "otopilot_kapat", "uretimi_baslat", "kuyruk_temizle", "pod_kapat", "hepsini_kapat", "seri_durdur", "seri_uretim", "yayin_takvimi", "video_ekle", "kendi_sesim"]), SUS = new RegExp(`(?:^| )(?:${LUTFEN}|kanka|ya)(?= |$)`, "g");
const EKRAN_IS = new Set(["ekran", "bagla"]), ACILIR = { dizi_baslat: "/dizi", film_yap: "/film", kanal_imzasi: "/imza" };
// Az önce bir video konuşulduysa "kim ne demiş", "altyazı stili" onu anlatıyor olabilir; "takvim", "podlar" her zaman aynı ekrandır.
const VIDEOYA_BAKAN = new Set(["yorumlar", "istatistik", "yeni_baslik", "okunus_defteri", "altyazi", "kendi_muzigim", "fotograftan_film", "inceleme"]);
const sadesi = (x) => x.replace(SUS, " ").replace(/(^| )bi(?= |$)/g, "$1bir").replace(/\s+/g, " ").trim() || x;
// "Takvimi aç bakayım", "takvim göster", "takvime bak" aynı ekranı ister: açma sözü ve adın son eki sayılmaz.
const ACMA = /^(?:goster(?:sene|ir|irmisin|elim)?|ac(?:sana|ar|armisin|alim)?|bak(?:ayim|alim|im|cam|iyim)?|gelsin|getir(?:sene)?|ver(?:sene)?|gorelim|goreyim|misin|bana|bi|bir|su|hemen)$/;
const ekransi = (x) => sadesi(x).split(" ").filter((s) => !ACMA.test(s)).map((s) => (s.length > 5 ? s.replace(/[yn]?[iuae]$/, "") : s)).join(" "); // "karne" kısaltılmaz, yoksa "kar" da o ekranı açardı
let defter = null, ekranlar = null;
function defteriKur() {
  (defter = new Map()), (ekranlar = new Map());
  for (const [sozler, k] of DEFTER) {
    const is = Array.isArray(k) && k.length === 1 && k[0], adi = is && (EKRAN_IS.has(is.is) ? is : ACILIR[is.is] && { ekran: ACILIR[is.is] });
    if (adi || (KESIN_IS.has(is?.is) && !is.konu)) for (const s of sozler.split(" | ")) { const x = sade(s); adi ? ekranlar.set(ekransi(x), adi) : defter.set(sadesi(x), is); }
  }
}
function defterden(x) {
  if (!defter) defteriKur();
  const is = defter.get(sadesi(x));
  return !is ? null : is.id === "yayin_modu" && is.deger === "manuel" ? onayaAl(x) : { isler: [{ ...is }] };
}
/** "Bi video yap", "bana güzel bi video hazırla": konusu söylenmemiş tek video. Adet ya da konu söylendiyse buradan geçmez. */
const YENI_VIDEO = `${RICA("yap")}|${RICA("cek", "e")}|${RICA("uret", "e")}|${RICA("hazirla")}|${RICA("cikar")}|${RICA("ekle")}`;
const yeniVideo = (x) => /(?:^| )video /.test(x) && soz(YENI_VIDEO).test(x) && yalniz("video", YENI_VIDEO, LUTFEN, "yeni|guzel|daha|kafana gore|rastgele|kuyru[gk]a|siraya").test(x) && { isler: [{ is: "video_ekle" }] };
// "Yarına bi video hazırla", "yarın akşam 8e korku videosu yap", "yarın 18 de kedi videosu çıksın": yapılacak video ve söylenen yayın anı. Takvim.js araya konu girince saati görmüyor, video günsüz kalıyordu.
const YAPILACAK = tembel(() => new RegExp(`^(?:[a-z0-9 ]{1,60} )?(?:video(?:su)?|bir? sey) (?:${YENI_VIDEO}|${RICA("yayinla")}|${RICA("yukle", "e")}|${RICA("paylas")}|${RICA("at")}|${RICA("koy")}|ciksin|yayinlansin)(?: (?:${LUTFEN}|kanka|ya|bana))*$`));
/** { an: yayın anı, soz: günü ve saati çıkarılmış söz }; söz bu değilse null. */
export function gunluVideo(metin, simdi = Date.now(), x = sade(metin)) {
  const gune = /(?:yarin|aksam|sabah|oglen?|hafta ?sonun|(?:pazartesi|sali|carsamba|persembe|cuma|cumartesi)y|pazar)[ae](?= |$)|(?:yarin|aksam|gun|sonu|pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar) icin(?= |$)/.test(x);
  if (!/(?:^| )(?:video|sey)/.test(x) || !(gune || /\d/.test(x)) || x.split(" ").length > 10 || /(?:^| )(?:her|haftada|gunde) |kadar|itibaren|\?/.test(x)) return null;
  const yazi = GUNE.reduce((t, [r, y]) => t.replace(r, y), metin), v = vakitSozu(yazi, simdi);
  if (!v || v.her || v.diger?.length || !YAPILACAK.test(sade(v.metin))) return null;
  const kalan = sade(v.metin).replace(/^icin /, ""), sozler = v.metin.split(" "), zaman = yazi.split(/\s+/).filter((y) => !(sozler.includes(y) && sozler.splice(sozler.indexOf(y), 1))).join(" ");
  // "Gece yarısı ormanda 3 kedi", "saat 9da evden kaçan kedi" hikâyedir: saat yalnız gününe, yayın sözüne ya da konusuz videoya bağlanır.
  if (!gune && !(/\d/.test(zaman) && (/yar[ıi]n|[oö]b[uü]r|ertesi|bu (?:ak[sş]am|gece)|hafta ?son|pazar|sal[ıi]|[cç]ar[sş]|per[sş]|cuma/iu.test(zaman) || /(?:^| )(?:yayinla|yukle|paylas|ciksin)/.test(kalan) || /^(?:(?:bir?|yeni|guzel) )*(?:video|sey) /.test(kalan)))) return null;
  const vakti = yayinVakti(sade(`${zaman} yayinla`), `${zaman} yayınla`, simdi);
  return vakti ? { kalan, soz: v.metin.replace(/^i[cç]in /iu, ""), an: Date.parse(`${vakti.replace(" ", "T")}:00+03:00`) } : null;
}
const gununeYeni = (x, metin, simdi) => ((g) => g && yeniVideo(g.kalan.replace(/(^| )bir? sey(?= )/, "$1video")))(gunluVideo(metin, simdi, x));
/** "Takvim", "podları göster", "ne tutuyo bu ara": defterde duran ekran sözü. Yazan yalnız o ekranı ister, soru işareti fark etmez. */
function defterEkrani(x) {
  if (!defter) defteriKur();
  const anahtar = ekransi(x), is = anahtar && ekranlar.get(anahtar);
  return !is ? null : is.ekran ? ekran(is.ekran) : { isler: [{ ...is }] };
}

const AYAR_ADI = `${RICA("kapat")}|${RICA("ac")}|sure(?:yi|sini)?|kalite(?:yi|sini)?|stil(?:i|ini)|reng(?:i|ini)|yazi tipi(?:ni)?|font(?:u|unu)|boyut(?:u|unu)`;
/** Sözün işi: { isler }, { ekran } ya da { yanit }. Değilse null: söz her zamanki yoldan gider. */
export function ayarSozu(d, metin, gecmis = [], dersler = [], simdi = Date.now()) {
  const x = sade(metin);
  const ogretti = (s) => dersler.some((y) => !y.kendi && sade(y.soz) === s);
  if (!x || x.length > 90 || ogretti(x)) return null; // Mert bu sözü kendi öğrettiyse onun dediği geçerli
  const r = sozunIsi(d, metin, gecmis, simdi), acik = !r && yaziyiAc(metin);
  return acik && !ogretti(sade(acik)) ? sozunIsi(d, acik, gecmis, simdi) : r; // "altyzı kapat artk": kısaltılmış ya da harfi eksik söz açılmış hâliyle aranır
}
function sozunIsi(d, metin, gecmis, simdi) {
  const x = sade(metin);
  const hep = soz(HEP).test(x), baglam = !hep && sozBaglami(d, gecmis, simdi), soruyor = /\?\s*$/.test(metin), sonNot = baglam ? gecmis.findLast((m) => m.role === "model")?.parts?.[0]?.text || "" : "", yazili = (!baglam && !soruyor && (defterden(x) || yeniVideo(x) || gununeYeni(x, metin, simdi))) || (!/\?\s*$/.test(sonNot) && ((e) => (e && baglam && (e.isler?.[0].is !== "ekran" || VIDEOYA_BAKAN.has(e.isler[0].deger)) ? null : e))(defterEkrani(x))); // az önce bir video konuşulduysa "başlat", "kapat" onu anlatıyor olabilir
  if (yazili || soruyor) return yazili || null;
  const bulunan = (/oto ?pilot/.test(x) && otopilot(x)) || (/haftada|haric|disinda|(?:[23]|iki|uc) gunde (?:1|bir|bi)(?= |$)|asiri/.test(x) && haftalik(x)) || (/gunde|her gun/.test(x) && !/(?:\d|iki|uc|dort|bes|on) gunde (?:1|bir|bi)(?= |$)/.test(x) && gunlukAdet(x)) || (/pazar|sali|carsam|persem|cuma|hafta|her gun/.test(x) && otopilotGunu(x)) || (/onay|sor|gizli|herkese/.test(x) && ((y) => (y?.ekran && baglam ? null : y))(yayin(x))) || (/gece|uyurken|rahatsiz|bildirim|telefon|sessiz/.test(x) && haber(x)) || (/bakiye|para|dolar|kapansin|tiktok|insta/.test(x) && paraHesap(x)) || (/kuyru|siradaki|ilki|uretimi|cizimi|uretileni|son video|bolum|dizi|ayarlar|onay|yayinla|herkese|kapa[kg]|siradan|\d ?(?:y?[iu]|n?[iu]?nc)|birinci|ikinci|ucuncu|dorduncu|besinci|sonuncu|bastaki|sondaki|alttaki|usttek|asagidaki|youtube|gitsin|yayina|yavas|gec |cevap|yanit|ozellik|ogret|ogren|sunu da|yardim|ne(?:ler)? yap|nerden|don|menu|kanal|begenme|olma|kotu|sacma|berbat|rezalet|guzel/.test(x) && isler(d, x, metin, gecmis, simdi)) || (VIDEO_ISLERI.test(x) && videoIsi(d, x, metin, gecmis, simdi));
  if (bulunan) return bulunan;
  // "Müzik olmasın", "sesi kadın olsun" tek bir videoyu da anlatabilir: "artık", "videolar" demediyse ve ayarın kendisini söylemediyse her zamanki yoldan gider.
  const sikayet = (hep || !baglam) && /videolar|sure|kalite|cozunurl|yazi|muzi/.test(x) && ayarSikayeti(x);
  if (sikayet) return sikayet;
  const ayari = /altyazi|muzi|anlat|seslen|ses|okuyan|\d|yatay|dikey|short|konus/.test(x) && (hep || (!baglam && soz(AYAR_ADI).test(x))) && videoAyari(x);
  return ayari || kusuru(d, x, metin, gecmis, simdi);
}
const KUSUR_ISI = /boz|yamu|tuhaf|garip|acayip|sacma|kotu|berbat|cirkin|kay[iu]|kaym|erim|eriyo|degil|olma|degis|baska|m[iu]yo|donu|donm|alakas|karan|atliyo|zipli|yanlis|hatal|bulan|titri|plast|patla|giriyo|girmis|ic ice|kis[iu]k|boguk|robot|cizir|bastir|bagir|kesi|kopuk|yuksek|hizli|yavas|gec gel|takil|(?:iki|uc|dort|alti|\d|cift|fazla|yok|eksik|gitmis|kopmus)/;
/** "Kolu bozuk çıkmış", "ses kısık": konuşulan ya da son videonun kusuru deftere yazılır. "Düğme çalışmıyo" botun ekranıdır, onarıcıya gider. */
function kusuru(d, x, metin, gecmis, simdi) {
  if (!KUSUR_ISI.test(x)) return null;
  if (ekranKusuru(metin)) return ekran(`/kusur ekran ${metin}`);
  const sonNot = gecmis.findLast((m) => m.role === "model")?.parts?.[0]?.text || "", g = d.gecmis[0] && !/Neresi olmamış/.test(sonNot) && /kuyru|yeni video|senaryo|öneri|\?\s*$/iu.test(sonNot) ? null : d.gecmis[0] && gorulenKusur(metin);
  if (!g) return null;
  const k = konusulanVideo(d, gecmis, simdi), ne = !g.kodlar.length && g.sesli && (/muzi/.test(x) ? "muzik" : /kapa[kg]/.test(x) ? "kapak" : ""), olan = k || d.gecmis.find((v) => v.durum !== "hata");
  return ekran(ne && olan ? `/cizmeden ${olan.id} ${ne}` : `/kusur ${k?.id || "son"} ${g.kodlar.join(",") || (g.sesli ? "ses" : "-")} ${g.nolar.join(",")}`.trim()); // müziğin ve kapağın kendi ekranı var
}
