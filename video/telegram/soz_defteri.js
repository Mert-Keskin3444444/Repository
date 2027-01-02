/**
 * Söz defteri: Mert aceleyle, kısaltarak, yazım hatasıyla ve yarım cümleyle yazar. Bu dosya iki şey yapar, ikisi de yapay zekâ harcamaz:
 * 1. Yazıyı açar: "kyrk gstr" → "kuyruk göster", "yt yrmlar" → "youtube yorumlar".
 * 2. Ekibin hazırladığı, onun gibi yazılmış sözlerden en benzerlerini ve ne istediklerini bulur.
 * Bulunanlar asistanın yönergesine yalnız o mesaj için eklenir: yönerge büyümez, bildiği söz sayısı sınırsız artabilir.
 * Yeni söz öğretmek için DEFTER'e satır eklenir. Mert'in gerçek mesajı buraya yazılmaz: depo herkese açıktır.
 */
import { kokleri } from "./ogren.js";

// ───────── Kısaltmalar ─────────
const KISALTMA = Object.fromEntries(
  Object.entries({
    pod: "pd vds pot podd server gpu", youtube: "yt ytb ytu youtub yutub yutup utub utup", instagram: "ig insta inst instgrm", tiktok: "tt tiktk tktk", telegram: "tg telgram tlgrm",
    video: "vid vdo vido vidyo vidio wideo", videolar: "vidler vidlar vdlr", bakiye: "bky bkye", kasada: "kasda", kaldı: "kldı kldi kaldi", saniye: "sn sny", dakika: "dk dkka dkk", saat: "sa", tamam: "tm tmm tmam tmmdr ok oki okey okay", selam: "slm sa slmm slam", "ne haber": "nbr naber nbeer nabr napıyon napıyosun nasılsın",
    kanka: "knk knka kank kanki", teşekkürler: "eyw eyv eyvallah tşk tşkler tsk tskler saol sağol sagol", bir: "bi", "bir de": "bide", "bir daha": "bidaha bidha bdaha", "bir şey": "bşy bişi bişey bisey bisi", "her şey": "hrşy herşey hersey", bakayım: "bkm bakim bakıyım", göster: "gstr gster goster",
    kapat: "kpt kpat", aç: "ac", söyle: "syl sölye söle", hesap: "hsb hsp", mesaj: "msj msg", lazım: "lzm lazm", nerede: "nrde nerde", nasıl: "nsl nasl", niye: "nie niy", neden: "ndn", kaç: "kc kaq kç", kadar: "kdr kdar", şimdi: "şmd şimdik", yarın: "yrn", akşam: "akş aksm", bugün: "bgn", değil: "dgl diil deil",
    bölüm: "blm", sonra: "snr", görüntü: "grntü grnt", istatistik: "ist istat", rapor: "rpr", trend: "trnd", abone: "abn", izlenme: "izl", yorum: "yrm", otopilot: "oto otp opt otoplt", paylaş: "pylş", lütfen: "pls plz ltf lütfn", sil: "sl", var: "vr", yok: "yk", için: "icn", istiyorum: "istiyom istiom istiyrm", istemiyorum: "istemiyom istemiom istemiyrm", "her gün": "hergün hergun", artık: "artk artik", yapıyorum: "yapıyom", bana: "bna", hala: "hla", zaman: "zmn zmnı", sor: "sr", sonraki: "snrki sonrki snraki", olduk: "oldk", "ne oldu": "nldu nolduki", "açık mı": "açkmı açkmi acıkmı ackmi", atmadan: "atmdn", "ne zaman": "nezman nzmn nezaman",
  }).flatMap(([tam, kisalar]) => kisalar.split(" ").map((k) => [k, tam.replaceAll("_", " ")]))
);
// Hattın sözleri: ünlüsü düşmüş ("kyrk") ya da yanlış yazılmış ("istatislik") söz bunlardan birine çok benziyorsa odur. Sık geçen önce.
const BILINEN =
  "kuyruk bakiye istatistik yayınla yayın takvim onay geçmiş video videolar yorum altyazı sessiz otopilot hesap bağla rapor ayarlar başlık sahne senaryo üretim izlenme abone instagram youtube tiktok telegram panel göster kapat gönder değiştir düzelt başlat durdur hatırlatma bildirim kazanç kanal trend fikir çeviri liste karne kalite dikey yatay anlatıcı müzik kapak bölüm zamanla yarın akşam sabah bugün şimdi tekrar yeniden hepsini sonuncu birinci ikinci üçüncü yükle otomatik telaffuz okunuş açıklama etiket oynatma telefon para temizle boşalt uzat kısalt sırada bekleyen başla".split(" ");
// Doğru yazılmış ama yukarıdakilerden birine benzeyen sözlerin başları ("balık" başlık, "durdu" durdur, "değildir" değiştir değildir).
// 59 bin Türkçe sözle denenerek çıkarıldı: böyle başlayan söz yazım hatası sayılmaz.
const GERCEK = new Set(
  "acar aciklami aciklanab aciklanac aciklanam aciklanan aciklanm aciklay altyap anlatil anlatim anlatirim anlatiriz arar atar ayak ayarla ayik bakir bakiyor bala bali bari basik basli bast beklemeni beklen bekleyec bekleyel bekleyem bekleyer bekleyi besle bila bildig bildird bildiri bildirme bildirmis bile bilin bilir biricik birini bise bosala bosaldi bosalir bosaliy bosalma bosalmi cevir ceviz cevril cevrim degisir degisti demi durdu durur duzeld duzelec duzeli duzelme gecis gecme gecmiyo gelm gemisi gezm gondo hatirlama hatirlami hatirlan hatirlar hatirlatac hatirlatal hatirlatan hatirlatay hatirlati hatirlatti hatirlaya hazirlam hazirlan hepiniz hepsind hepsine ikind ikiniz islenmek islenmem islenmes izleme izleneb izlenec izlenen izlener izlenmis kalitim kalits kalp kazan kisalig klip maki okla okum okunm okunup okunur okunuy oynama oynan oynatan sala sensi sesiz sessio siradi siral siray sonucu sonunu sunu sura takd takim taks takt takviye telegrap temize temizli ucucu ucunu uretici uretil uretip uretir uretiyo uretme uretmis yaki yaygi yayilac yayilan yayilar yayim yedi yenik yenil zamana zamand zamanli zamans".split(" "));
const SADE = { ı: "i", İ: "i", ş: "s", ç: "c", ğ: "g", ö: "o", ü: "u", â: "a", î: "i", û: "u" };
// Bot açılırken bu dosyadaki ve bilgi defterindeki binden çok söz dizine girer. Cloudflare açılışa 1 saniye verir, aşan sürüm yayına girmez (1 Ocak 2027'de oldu);
// dizin ilk mesajda da kurulamaz, mesajın işlemci hakkı 10 ms'dir. O yüzden buradaki işlevler gereksiz iş yapmamalı: node --cpu-prof ile ölç.
const DEGISECEK = /[^\0-@[-\x7f]/; // büyük harf ya da Türkçe harf
/** Türkçe harfleri düşmüş yazı da aynı sayılır: "goster" = "göster". */
export const sadele = (x) => (DEGISECEK.test(x) ? x.toLocaleLowerCase("tr").replace(/[ıİşçğöüâîû]/g, (h) => SADE[h]) : x);
const iskelet = (x) => sadele(x).replace(/[aeiou]/g, "");
const BILINEN_SADE = BILINEN.map((b) => [b, sadele(b), iskelet(b)]);
/** Baş harfine göre: bir söz yalnız aynı harfle başlayanlarla karşılaştırılır. Son öğe yumuşamış hâlidir ("kuyrug"). */
const BASTAN = {};
for (const [b, s] of BILINEN_SADE) (BASTAN[s[0]] ||= []).push([b, s, s.endsWith("k") ? `${s.slice(0, -1)}g` : ""]);
/** Kaç harf değişince biri ötekine dönüşür (yan yana yer değiştiren harf bir sayılır); en çoktan büyükse en çok + 1. */
function uzaklik(a, b, enCok) {
  if (Math.abs(a.length - b.length) > enCok) return enCok + 1;
  let iki, bir = [], su = [];
  for (let j = 0; j <= b.length; j++) su.push(j);
  for (let i = 1; i <= a.length; i++) {
    (iki = bir), (bir = su), (su = [i]);
    let en = i;
    for (let j = 1; j <= b.length; j++) {
      let n = bir[j - 1] + (a[i - 1] !== b[j - 1]);
      if (bir[j] + 1 < n) n = bir[j] + 1;
      if (su[j - 1] + 1 < n) n = su[j - 1] + 1;
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1] && iki[j - 2] + 1 < n) n = iki[j - 2] + 1;
      su.push(n);
      if (n < en) en = n;
    }
    if (en > enCok + 1) return en; // kalan harfler farkı ancak bir azaltabilir
  }
  return su[b.length];
}
// Ünlüsü düşmüş söz okunamaz: "yklendi", "podlr", "olmasn", "gzle". Böyle bir yazı yoksa söz doğru yazılmış sayılır, dokunulmaz.
const SONDA_OLUR = /(?:[lnr][bcdgkpst]|[lnr]c|rs|rf|rm|st|ft|ht|vk|sk|rz|ns|lf|lm|ks|ps|nt)$/;
const BASTA_OLUR = /^(?:[bcfgkp]l|[bdfgkpt]r|s[fklmnptv])[aeiou]/, KISA_GERCEK = new Set(["atm", "srt"]); // "gri", "stil", "klima"
const okunmaz = (s) => !KISA_GERCEK.has(s) && ((/^[^aeiou]{2}/.test(s) && !BASTA_OLUR.test(s)) || /[^aeiou]{3}/.test(s) || (/[^aeiou]{2}$/.test(s) && !SONDA_OLUR.test(s)));
// Defterin sözleri ve günlük soruların en sık sözleri: eksik ünlüsü bunlardan bulunur.
const SIK = "onayla onayı iptal vazgeç yüklendi yüklenmedi yüklenemedi yayınlandı izlendi izlenmiş izledi üretildi bitti biter bitecek kaldı geldi gelmedi gitti nasılsın günaydın nerede zaman neden niye hangi bugün dünkü benim senin bizim olsun olmasın olmamış yapma üretme yükleme açık kapalı videoyu videonun videolar videoda bakiyem param harcadık çalışıyor çalışmıyor bozuk kötü güzel gizle gizli yayınla sil kaldır çıkar durdur ikinciyi birinciyi sonuncuyu başlığını açıklamayı senaryoyu müziği sesini altyazıyı kuyruğu takvimi istatistiğe podlar pazar günü hafta sonu cumartesi otopilotu kapağı";
let UNLUSUZ = null;
/** Yazılan harfler sırayla sözde duruyor ve yalnız ünlü eksik mi: "yklendi" → "yüklendi". Birden çok karşılığı varsa hiçbiri. */
function unlusunuBul(sade) {
  if (sade.length < 3 || !okunmaz(sade)) return "";
  if (!UNLUSUZ) {
    UNLUSUZ = new Map();
    for (const soz of new Set([...SIK.split(" "), ...DEFTER.flatMap(([l]) => l.split(/[\s|]+/))])) { const s = sadele(soz), k = s.replace(/[aeiou]/g, ""); if (s.length > 3) UNLUSUZ.set(k, [...(UNLUSUZ.get(k) || []), [soz, s]]); }
  }
  const sigar = (tam) => { let i = 0; for (const h of tam) if (h === sade[i]) i++; return i === sade.length; };
  const l = (UNLUSUZ.get(sade.replace(/[aeiou]/g, "")) || []).filter(([, s]) => s !== sade && s[0] === sade[0] && sigar(s)), en = Math.min(...l.map(([, s]) => s.length)), kisa = l.filter(([, s]) => s.length === en);
  return kisa.length === 1 ? kisa[0][0] : "";
}
/** Tek sözün açılmış hâli; bilinmiyorsa kendisi. Aynı söz bir mesajda birkaç kez sorulur, bir kez hesaplanır. */
const acilanlar = new Map();
function sozAc(soz) {
  if (!acilanlar.has(soz)) {
    if (acilanlar.size > 3000) acilanlar.clear();
    acilanlar.set(soz, sozuAc(soz));
  }
  return acilanlar.get(soz);
}
const FIILI = /^(?:yayınla|yükle|gönder|başlat|durdur|değiştir|düzelt|göster|temizle|boşalt|zamanla)$/;
function sozuAc(soz) {
  const kucuk = soz.toLocaleLowerCase("tr"), [govde, ek = ""] = kucuk.split(/['’]/), sade = sadele(govde);
  if (Object.hasOwn(KISALTMA, govde)) return KISALTMA[govde];
  const kisaEkli = govde.match(/^(yt|ig|tt|tg)(d[ae]n?|d[ae]ki|y?[aeiu]|n?in)$/); // "ytda", "ige", "ytye"
  if (kisaEkli) return `${KISALTMA[kisaEkli[1]]}'${kisaEkli[2].replace(/^y/, "").replace(/e/g, "a").replace(/[iu]/g, (h) => (kisaEkli[2].endsWith("ki") ? h : /g$/.test(kisaEkli[1]) ? "ı" : "u"))}`;
  const cogul = govde.match(/^(.{3,})(l[ae]r.*)$/); // "yrmlar", "vidlerim"
  if (cogul && Object.hasOwn(KISALTMA, cogul[1])) return KISALTMA[cogul[1]] + cogul[2];
  const ekli = govde.match(/^(.{4,}?)([dt][ae]n?|[dt][ae]ki|n?[ıiuü]n|y?[aeıiuü])$/); // "yutupta", "tiktka"
  if (ekli && Object.hasOwn(KISALTMA, ekli[1]) && !KISALTMA[ekli[1]].startsWith(govde) && !govde.startsWith(KISALTMA[ekli[1]])) return `${KISALTMA[ekli[1]]}'${ekli[2]}`;
  if (/\d/.test(govde) || govde.length < 2) return soz;
  const bastan = BASTAN[sade[0]] || [];
  if (bastan.some(([, , g]) => g && sade.startsWith(g))) return soz; // kuyruğu, başlığı: yumuşayan k yazım hatası değildir
  const tam = bastan.find(([, s]) => sade.startsWith(s));
  if (tam) return tam[0] + govde.slice(tam[0].length); // yalnız Türkçe harfi eksikti
  if (!/[aeiou]/.test(sade)) {
    if (sade.length < 3) return soz;
    const on = BILINEN_SADE.find(([, , k]) => k === sade) || BILINEN_SADE.find(([, , k]) => k.length > 3 && sade.length > 3 && (k.startsWith(sade) || sade.startsWith(k)));
    return on ? on[0] + (sade.startsWith(`${on[2]}m`) && FIILI.test(on[0]) ? (/[aıou][^aeıioöuü]*$/.test(on[0]) ? "ma" : "me") : "") : unlusunuBul(sade) || soz; // "yynlm": yayınlama
  }
  for (let n = 4; n <= sade.length; n++) if (GERCEK.has(sade.slice(0, n))) return soz;
  const eksik = unlusunuBul(sade); // "videolr" bilinen söze benzetilmeden önce kendi tam hâli aranır
  if (eksik) return eksik;
  // Yazım hatası: sözün, bilinen söz boyundaki başı ona bir iki harf uzaksa. Kısa sözlerde gerçek başka bir söz olabilir, dokunulmaz.
  let en = null;
  if (sade.length >= 5) for (const [b, s] of bastan) {
    if (s.length < 6) continue;
    const izin = s.length >= 9 ? 2 : 1;
    for (const boy of [s.length, s.length + 1, s.length - 1]) {
      const n = boy > sade.length ? izin + 1 : uzaklik(sade.slice(0, boy), s, izin);
      if (n <= izin && (!en || n < en.n || (n === en.n && s.length > en.boy))) en = { n, b, boy: s.length, kalan: govde.slice(boy) };
    }
  }
  // "yayılama" yayınla değil yayınlamadır: olumsuz ek düşerse söz tersine döner.
  return en ? en.b + (/^m(?:[ae](?:$|[dszy])|[iuıü]yo)/.test(en.kalan) ? en.kalan : "") : `${govde}${ek && ` ${ek}`}`;
}
const EN_COK_SOZ = 12; // uzun yazı hikâyedir: içindeki sözler hattın sözlerine benzetilmez
/** Yazının kısaltmaları ve yazım hataları açılmış hâli. Değişen yoksa "". */
export function yaziyiAc(metin) {
  const sozler = String(metin).trim().replace(/(^|\s)sn(?=\s+v[iı]?de?o)/iu, "$1son").split(/\s+/); // "sn videoyu": saniye değil son
  if (sozler.length > EN_COK_SOZ) return "";
  const acik = sozler.map((s) => { if (/^[\p{L}\d]+$/u.test(s)) return sozAc(s); const [, on, ic, son] = s.match(/^([^\p{L}\d]*)(.*?)([^\p{L}\d]*)$/su); return ic ? on + sozAc(ic) + son : s; });
  const once = sozler.map((s) => sadele(s)).join(" "), sonra = acik.map((s) => sadele(s)).join(" ");
  return once === sonra ? "" : acik.join(" ");
}

// ───────── Defter ─────────
const is = (ad, ek = {}) => ({ is: ad, ...ek }), ekran = (deger) => is("ekran", { deger }), ayar = (id, deger) => is("ayar", { id, deger });
export const KUYRUKTAKI = "KUYRUKTAKİ ID", SON = "SON ÜRETİLENİN ID", SON_YT = "SON ÜRETİLENİN videoId", SON_ISTENEN = "EN SON İSTENENİN ID";
/** [Mert'in söyleyebileceği sözler, karşılığı]. Karşılık iş dizisi ya da işsiz yanıtın nasıl olacağıdır. */
export const DEFTER = [
  // Sohbet: iş çağrılmaz
  ["selam kanka | sa hocam | ne haber | naber kanka nasıl gidiyo | günaydın | iyi akşamlar | orda mısın | napıyosun kanka | iyi misin | burda mısın bot | hoş geldin", "yalnız sohbet: kısa, sıcak selam ver, istersen durumdan tek cümle ekle"],
  ["sağol kanka | eline sağlık | süpersin | aferin sana | iyi iş çıkardın | harikasın be | adamsın | sen bi tanesin | çok iyi oldu bu ellerine sağlık | hızlısın ha | senaryo güzel olmuş | hikaye güzelmiş", "yalnız sohbet: kısaca teşekkür et"],
  ["ara verelim mi | ara ver biraz | mola verelim | dinlenelim biraz", "yalnız sohbet: olur de, arkada süren iş varsa söyle, iş çağırma"],
  ["video yap dedim | üret dedim sana | yapsana dedim", "az önce istediği videoyu yap; istediği video yoksa ne hakkında olsun diye sor, dedim sözünü konu sanma"],
  ["canım sıkkın | moralim bozuk | yoruldum bugün | izlenmiyo ya bıktım | hiç hevesim kalmadı | kafam çok dolu bugün | kimse izlemiyo bizi | bıktım bu işten", "yalnız sohbet: önce onu anladığını söyle, sonra tek küçük öneri"],
  ["iyi geceler | ben kaçtım | hadi görüşürüz | yatıyorum ben | çıkıyorum ben sonra bakarız | görüşürüz dostum", "yalnız sohbet: kısaca vedalaş, arkada süren iş varsa söyle"],
  ["sen nesin | neler yapabiliyosun | adın ne senin | bana ne faydan var | sana ne yazabilirim | ne işe yarıyosun | neler biliyosun sen | seni kim yaptı", "yalnız sohbet: ne yapabildiğini üç cümleyle anlat, iş çağırma"],
  ["bu iş para kazandırır mı | bizden olur mu sence | bu kanal büyür mü | ne düşünüyosun bu konuda", "yalnız sohbet: fikrini söyle, bildiğin sayıyla destekle, bilmediğine tahminim de"],
  ["he tamam | iyi o zaman | anladım | peki | olur | neyse boşver | tamamdır | eyvallah tamam | öyle olsun | hıhı", "yalnız sohbet: tek cümle; önceki mesajda sorduğun iş varsa onu yap"],
  // Durum soruları: DURUM'dan yanıt
  ["pod açık mı | pod kapandı mı | makine çalışıyo mu | para yiyo mu şu an pod | açık pod kaldı mı | makine kapalı di mi | boşa çalışan bir şey var mı | pod ne alemde", "DURUM'daki podlara bakıp tek cümleyle söyle, iş çağırma"],
  ["kaç param var | para kaldı mı | bakiye | bakiye ne | ne kadar kaldı param | cüzdan | kasada ne var | cepte ne kaldı | dolar kaldı mı", "DURUM'daki bakiyeyi söyle, iş çağırma"],
  ["bu parayla kaç video çıkar | kaç video eder | kaç tane daha çekerim | param kaç videoya yeter | elimdeki para neye yeter", "bakiyeyi video başına ortalama ücrete böl, sonucu söyle, iş çağırma"],
  ["sırada ne var | kuyrukta kaç video var | sırada kim var | kaç iş bekliyo | kaç tane kaldı sırada | bekleyen iş var mı", "DURUM'daki kuyruğu kısaca say, iş çağırma"],
  ["ne kadar kaldı | bitti mi | ne zaman biter | kaçta biter video | üretim nasıl gidiyo | yüzde kaçta | hazır mı video | kaç dakkası kaldı | daha çok var mı | video ne oldu", "DURUM'da şu an üretilene bak: yüzdesini ve kalanı söyle; üretim yoksa yok de, iş çağırma"],
  ["ne var ne yok | durum ne | nasıl gidiyo işler | son durum | özet geç | her şey yolunda mı | neler oldu ben yokken | bugün ne yaptın | gelişme var mı", "DURUM'dan üç cümlelik özet: üretim, kuyruk, son video; iş çağırma"],
  ["bu ay ne kadar harcadık | kaç para gitti | toplam masraf ne | ne kadar harcamışız | bu hafta çok para yaktık mı | masrafımız ne kadar | video başı kaça geliyo", [ekran("istatistik")]],
  // Ekranlar
  ["kuyruğu göster | kuyruğu aç | sırayı göster | listeyi aç bakayım | sıradakiler gelsin | bekleyenleri dök önüme", [ekran("kuyruk")]],
  ["istatistik | istatistikleri aç | sayılara bakayım | izlenmeler nasıl | kaç izlenmişiz | abone kaç oldu | kaç kişi izlemiş | kanal büyüyo mu | rakamlar ne alemde", [ekran("istatistik")]],
  ["yorum | yorum var mı | yorum var mı yeni | kim yorum yazmış | en son yorum ne | kim ne demiş | kim ne yazmış | izleyenler ne yazmış | yorumlara bakayım | millet beğenmiş mi | yorumlara cevap yazalım | ne diyolar videoya", [ekran("yorumlar")]],
  ["onay bekleyen var mı | onaylanacakları aç | bekleyen videolar | onaylık ne var | benim onayımı bekleyen | neyi onaylıcam", [ekran("onaylar")]],
  ["eski videolar | geçmişi aç | daha önce ne ürettik | biten videolar | önceki yaptıklarımız | geçen haftaki videolar | videom silinmiş | videom kaybolmuş | dünkü videoyu bul", [ekran("gecmis")]],
  ["yayındaki videolar | kanaldaki videoları göster | videolarımı aç", [ekran("videolar")]],
  ["takvim | hangi gün ne çıkıyo | yayın planını göster | bu hafta ne var | ne zaman ne çıkacak | hangi saatte ne yayınlanıyo", [ekran("takvim")]],
  ["ayarlar | ayarları aç | ayarlara gir", [ekran("ayarlar")]],
  ["podları göster | pod listesi | makineleri göster | hangi podlar var | sunucuları göster | makinelere bakayım", [ekran("podlar")]],
  ["rapor | günün raporunu ver | rapor at bakayım | günlük özet gelsin", [ekran("rapor")]],
  ["ne tutuyo bu ara | youtubeda ne patlıyo | bu aralar ne tutuyor | trend ne | herkes ne izliyo | millet ne izliyo | şu ara ne izleniyo | gündemde ne var | hangi konu patlar | millet ne izliyo bugünlerde | popüler konular ne", [ekran("trend")]],
  ["karne | hangi videom iyi gitmiş | en çok hangisi tuttu | videolarımın notu | hangisi tuttu hangisi batmış | en iyi videom hangisi", [ekran("karne")]],
  ["ne zaman para kazanırım | bu kanal ne zaman kazandırır | kazanca ne kadar kaldı | kaç abone lazım para için | reklam geliri ne zaman açılır | para kazanma şartı ne", [ekran("para_kazanma")]],
  ["fikirler | defterde ne var | yazdığım fikirleri göster | aklıma gelenleri aç | not ettiklerim nerde | kaydettiğim konular", [ekran("fikirler")]],
  ["ne yapcam bilmiyorum | nasıl kullanılıyo bu | nereden başlıcam | bana anlat nasıl çalışıyo | kullanmayı öğret", [ekran("rehber")]],
  ["nerede kalmıştık | en son ne yapıyoduk | yarım kalan ne vardı", [ekran("nerede_kaldik")]],
  ["yeni ne eklendi | bota ne geldi | yenilikler | son güncelleme ne | en son ne değişti sende | kendini güncelledin mi", [ekran("yenilikler")]],
  ["bot nasıl | sistem sağlam mı | bir sorun var mı sistemde | anahtarlar çalışıyo mu | bozuk bir şey var mı sende | her yer çalışıyo mu", [ekran("sistem")]],
  ["yanlış okuyo kelimeyi | kelimeyi yanlış okuyo nereden düzeltiyoduk | adı yanlış söylüyo | telaffuzu bozuk | şu kelimeyi böyle okusun | ismi düzgün okumuyo | söyleyişi yanlış", [ekran("okunus_defteri")]],
  ["başlıklar tutmuyo | başlığı kötü olanlar | yeni başlık öner | tıklanmıyo videolar", [ekran("yeni_baslik")]],
  ["kendi sesimle konuşsun | sesimi ekleyeyim | benim sesim olsun", [is("kendi_sesim", { deger: "ac" })]],
  ["kendi müziğimi koyayım | arkaya şarkımı ekle | müzik yüklicem", [ekran("kendi_muzigim")]],
  ["bayram ne zaman | özel gün var mı yakında | yılbaşı videosu ne zaman", [ekran("ozel_gunler")]],
  ["hangi hesaplar bağlı | sosyal hesaplarım | instagram bağlı mı | tiktok bağlı mı | nerelere paylaşıyoruz", [ekran("sosyal_medya")]],
  ["siteyi aç | sitenin linki ne | internetten bakayım", [ekran("site")]],
  ["yedek al | her şeyi yedekle", [ekran("yedek")]],
  ["şu kanal gibi yap | örnek aldığım kanallar | rakip kanalı ekle", [ekran("ilham_kanallari")]],
  // Bağlama
  ["youtube bağla | youtube bağlıcam | youtube hesabını ekle | youtube düştü bağlayalım | kanalı bağlayalım", [is("bagla", { deger: "youtube" })]],
  ["instagram bağla | instagram bağlıcam | instagram ekle | instagram da paylaşsın | reels e de atsın | instaya da gitsin videolar", [is("bagla", { deger: "instagram" })]],
  ["tiktok bağla | tiktok bağlıcam | tiktok a da gitsin | tiktok hesabım da olsun | tiktok ekle | tiktokta da çıksın", [is("bagla", { deger: "tiktok" })]],
  // Yeni video
  ["video yap | bir video çıkar | hadi yeni video | bana video yap | patlat bir tane | hadi bir tane yapalım | yap bir şeyler | kafana göre bir video at | yeni video yap | bana bir video hazırla | hadi video yapalım | konusunu sen bul yap bir tane | konuyu sen seç video yap | rastgele bir video yap | konusu sende yap bir tane", [is("video_ekle")]],
  ["çölde kaybolan robot | yağmurda bekleyen köpek | karlı dağda yalnız asker | denizin altında şehir | terk edilmiş köyde kedi | mars ta kaybolan astronot | ormanda yaşlı balıkçı", [is("video_ekle", { konu: "yazdığı görüntü" })]],
  ["bana bir tane korku yap | komik bir şey olsun | duygusal video istiyorum | çocuklara masal | gerilim bir şey yap | güldüren video olsun | aşk hikayesi yap", [is("video_ekle", { konu: "yazdığı tür" })]],
  ["30 saniyelik olsun kedi videosu | uzun bir uzay videosu yap", [is("video_ekle", { konu: "konu", sure: 30 })]],
  ["kısa bir araba videosu | 10 saniyelik deniz videosu", [is("video_ekle", { konu: "konu", sure: 10 })]],
  ["yatay bir dağ videosu yap | dikey değil yatay çek şehir videosu", [is("video_ekle", { konu: "konu", bicim: "video" })]],
  ["üç tane yap kafana göre | sen bul 3 video çek | üç video hazırla farklı farklı", [is("seri_uretim", { deger: "3" })]],
  ["iki tane video yap | 2 video üret", [is("seri_uretim", { deger: "2" })]],
  ["beş video çıkar konuyu sen seç | 5 video üret", [is("seri_uretim", { deger: "5" })]],
  ["seriyi durdur | tamam yeter daha üretme | şu bitince dur | üretmeyi kes artık | sıradakine geçme", [is("seri_durdur")]],
  ["başlat | hadi başla | üretime başla | çalıştır | yürü | kuyruğu üret | hadi çeksin | hepsini sırayla çek | kuyruktakileri üret | kalanları üret | sıradakini üret | bas gitsin üretsin | al başla | motoru çalıştır | üretimi başlat | videoyu başlat | şimdi üret | kaldığın yerden üret | üretime geç", [is("uretimi_baslat")]],
  ["yeni dizi başlat | aynı adamla devam eden bir hikaye olsun | bölüm bölüm gitsin | dizi yapalım | seri hikaye başlasın", [is("dizi_baslat", { konu: "dizinin konusu" })]],
  ["dizinin devamını yaz | sıradaki bölümü çek | ikinci bölüm gelsin | devamı gelsin dizinin", [is("dizi_bolum")]],
  ["sonunu izleyen seçsin | a mı b mi diye sorsun | yorumlara göre devam etsin", [is("etkilesimli_video", { konu: "konu" })]],
  ["bu haftanın bölümlerini birleştir | hepsini tek film yap", [is("film_yap", { deger: "7" })]],
  ["fotoğraftan film yap | resmimi oynat | bu fotoğraf canlansın", [ekran("fotograftan_film")]],
  ["ürün tanıtımı yap | reklam videosu lazım | dükkanımı tanıt", [ekran("urun_tanitimi")]],
  ["aynısından bir tane daha | buna benzer yap | bunun gibi olsun yine | tekrar üret bunu | baştan çek | bunun bir benzeri | aynı tarz bir video daha", [is("yeniden_uret", { id: SON })]],
  ["not al bunu | aklında dursun | aklımda kalsın | unutma şunu | sonra yaparız bunu | kenara yaz | bir ara yaparız | şu konu aklında bulunsun | ileride çekeriz bunu | listeye al bu fikri", [is("fikir_yaz", { metin: "fikrin tamamı" })]],
  // Düzeltme: en son istediği video
  ["gece olsun | arkada deniz olsun | sonu mutlu bitsin | adam yaşlı olsun | yok kedi değil köpek | senaryo kötü olmuş değiştir | hikaye saçma olmuş | hikaye kısa kalmış | bir de yağmur yağsın | daha korkunç olsun | kadın değil çocuk olsun | karlı bir yerde geçsin | sonunda kurtulsun | kahraman kız olsun", [is("senaryo_degistir", { id: SON_ISTENEN, metin: "ne değişecek" })]],
  ["yatay olsun | youtube boyu olsun bu | dikey olmasın yatay yap bunu", [is("senaryo_degistir", { id: SON_ISTENEN, bicim: "video" })]],
  ["dikey olsun | shorts olsun bu | yatay olmasın dikey yap bunu | telefon boyu olsun", [is("senaryo_degistir", { id: SON_ISTENEN, bicim: "short" })]],
  ["20 saniye olsun | biraz uzat 20 olsun", [is("senaryo_degistir", { id: SON_ISTENEN, sure: 20 })]],
  ["altyazısız olsun | bunda yazı olmasın", [is("senaryo_degistir", { id: SON_ISTENEN, altyazi: "yok" })]],
  ["sesi daha neşeli olsun | genç biri okusun", [is("senaryo_degistir", { id: SON_ISTENEN, ses: "eglence" })]],
  ["ikinci sahnede kar yağsın | 2. sahneyi değiştir | orta sahne sıkıcı", [is("senaryo_degistir", { id: SON_ISTENEN, sahne: 2, metin: "o sahnede ne değişecek" })]],
  // Kuyruk
  ["birinciyi sil | ikinciyi at | sonuncuyu kaldır | ortadakini çıkar | şunu sil kuyruktan | iptal et şunu sıradan | vazgeçtim onu çıkar | ilk sıradaki gitsin | baştakini at istemiyorum | şunu at gitsin", [is("kuyruk_sil", { id: KUYRUKTAKI })]],
  ["şunu öne al | sonuncu ilk çıksın | üçüncüyü başa çek | önce bunu yap | bu acil öne geçsin", [is("kuyruk_tasi", { id: KUYRUKTAKI, deger: "bas" })]],
  ["bunu geriye al | bir sonraya kalsın bu", [is("kuyruk_tasi", { id: KUYRUKTAKI, deger: "asagi" })]],
  ["birincinin sesi kadın olsun | kuyruktaki ikinciyi kadın okusun | ilk videonun sesini kadın yap", [is("cizmeden_duzelt", { id: KUYRUKTAKI, deger: "kadin" })]],
  ["ikincinin sesi erkek olsun | kuyruktaki ilkini erkek okusun", [is("cizmeden_duzelt", { id: KUYRUKTAKI, deger: "erkek" })]],
  ["birinciyi 1080 yap | full hd olsun", [is("kuyruk_kalite", { id: KUYRUKTAKI, kalite: "1080p60" })]],
  ["4k olsun şu | kalitesini yükselt | en iyi kalitede çek", [is("kuyruk_kalite", { id: KUYRUKTAKI, kalite: "4K60" })]],
  ["kuyruktakinin adını değiştir | sıradakinin başlığı şöyle olsun", [is("kuyruk_duzenle", { id: KUYRUKTAKI, alan: "baslik", metin: "yeni başlık" })]],
  ["kuyruğu temizle | kuyrukta ne varsa sil | hepsini sil sıradakilerin | kuyruk sıfırlansın | sırayı boşalt | kuyrukta bir şey kalmasın", [is("kuyruk_temizle")]],
  ["senaryo hazır mı | senaryo bitti mi | senaryoyu göster | sahneleri göster | nasıl görünecek bakayım | önce resmini göster | çizmeden bakayım", [is("sahneleri_goster", { id: KUYRUKTAKI })]],
  // Biten video
  ["yayınla | at gitsin | yayına al | bas yayına | herkese aç | çıksın yayına | paylaş gitsin | koy youtube a | tamam güzel yükle | yolla gitsin", [is("yayinla", { id: SON_YT })]],
  ["akşama çıksın | yarın sabah atarsın | saat 7 de yayınlansın | cumaya koy bunu | akşam paylaş | gece 11 de at | haftaya pazartesi çıksın | iki saat sonra yayınla", [is("zamanla", { id: SON_YT, deger: "YYYY-AA-GG 20:00" })]],
  ["yayınını iptal et | çıkmasın yarın | saatini kaldır | ertele yayınını | planlamayı iptal et", [is("zamanla", { id: SON_YT, deger: "iptal" })]],
  ["öğlen paylaş | öğlen at bunu | saat 1 de çıksın", [is("zamanla", { id: SON_YT, deger: "YYYY-AA-GG 13:00" })]],
  ["her gün öğlen bir tane at | her gün saat 1 de bir video çıksın", [is("yayin_takvimi", { deger: "13" })]],
  ["her gün 9da ve 6da çıksın | günde iki kere yayınla sabah akşam", [is("yayin_takvimi", { deger: "9,18" })]],
  ["gizle bunu | yayından kaldır | kimse görmesin | geri çek videoyu | sakla şu videoyu | özel yap videoyu", [is("gizle", { id: SON_YT })]],
  ["yüklenmemiş | youtube a gitmemiş | tekrar yükle | yükleme takıldı | bir daha at youtube a | yüklenememiş tekrar dene | youtube almamış videoyu", [is("yukle_tekrar", { id: SON })]],
  ["kolu üç tane | elleri bozuk | yüzü kaymış | parmakları tuhaf | adamın kafası yamuk | kıyafeti değişmiş | gözleri kayık | bacağı yok gibi | yüz bozulmuş sahnede | altı parmağı var | köpek iki başlı çıkmış | adam eriyo gibi | ışık patlamış", [is("sorun_bildir", { id: SON, metin: "gördüğü bozukluk" })]],
  ["müzik çok bağırıyo | müziğini kıs | müzik sesi bastırıyo | fon müziği çok yüksek | müziğin sesini indir", [is("cizmeden_duzelt", { id: SON, deger: "muzik_kisik" })]],
  ["müziği kaldır bundan | müziksiz olsun bu", [is("cizmeden_duzelt", { id: SON, deger: "muzik_yok" })]],
  ["kadın okusun bunu | sesini değiştir bunun | kadın sesi olsun", [is("cizmeden_duzelt", { id: SON, deger: "kadin" })]],
  ["erkek okusun bunu | kalın bir adam sesi olsun", [is("cizmeden_duzelt", { id: SON, deger: "erkek" })]],
  ["sesi kısık | sessizlik var ortada | ses kopuk kopuk | konuşma ağızla uyuşmuyo | ses boğuk geliyo | anlatan duyulmuyo | ses gitmiş", [is("sorun_bildir", { id: SON, deger: "ses" })]],
  ["üçüncü sahne olmamış yeniden çek | şu sahneyi baştan yap | ortadaki sahneyi yeniden çiz", [is("cizmeden_duzelt", { id: SON, sahne: 3, metin: "o sahnede ne değişecek" })]],
  ["başlığını değiştir | başlık şu olsun", [is("yt_duzenle", { id: SON_YT, alan: "baslik", metin: "yeni başlık" })]],
  ["açıklamasını düzelt | altına şunu yaz | açıklamaya ekle", [is("yt_duzenle", { id: SON_YT, alan: "aciklama", metin: "yeni açıklama" })]],
  ["ingilizcesini de yap | başka dillere çevir | yabancılar da izlesin | ingilizce altyazı koy", [is("ceviri", { id: SON_YT })]],
  ["nasıl olmuş | beğendin mi | güzel mi sence | iyi çıkmış mı | kaç puan aldı | sence kötü mü olmuş | içime sinmedi sen ne dersin", "DURUM'daki ya da önceki mesajdaki nota göre yorumla, kusuru varsa söyle; bilmiyorsan izleyip beğenmesini söyle, iş çağırma"],
  // Kendiliğinden çalışma
  ["kendi kendine üretsin | her gün bir tane çıksın | ben yokken de çalışsın | otomatik olsun her şey | ben karışmayım sen yap hep | her sabah kendin video çıkar | günde 2 tane çek kendi kendine", [is("otopilot", { deger: "günde 1 video" })]],
  ["otopilotu kapat | kendi kendine üretmesin | otomatiği durdur | artık kendin yapma | kendi başına video çekme | bana sormadan üretme", [is("otopilot_kapat")]],
  ["podu kapat | kapat makineyi | para yemesin kapat | pod boşuna açık kapat | boşa yanıyo kapat şunu | sunucuyu durdur | vds'yi kapat | vdsyi kapat | vds kapat | vdsi kapat | pod kapat | makineyi kapat | sunucuyu kapat", [is("pod_kapat")]],
  ["bütün podları kapat | hepsini kapat ne varsa | podları kapat | podların hepsini kapat", [is("hepsini_kapat")]],
  ["kaç dakika sonra kapanıyo pod | pod daha geç kapansın | hemen kapanmasın makine | biraz açık kalsın pod", [ekran("kapanma_suresi")]],
  // Ayar
  ["bundan sonra hepsi yatay olsun | artık uzun video olsun | bundan sonra dikey istemiyorum yatay çek", [ayar("bicim", "video")]],
  ["videolar dikey çıksın bundan sonra | hep shorts olsun artık | bundan sonra yatay istemiyorum dikey çek", [ayar("bicim", "short")]],
  ["bundan sonra hep 4k olsun | kalite en yüksek kalsın | hepsi 4k çıksın artık", [ayar("kalite", "4K60")]],
  ["hep 30 saniye olsun bundan sonra | videolar uzasın artık", [ayar("sure", "30")]],
  ["hep kadın okusun | anlatıcı hep kadın olsun", [ayar("cins", "kadin")]],
  ["müzik olmasın hiçbirinde | bundan sonra müziksiz | fon müziği istemiyorum artık", [ayar("muzik", "yok")]],
  ["bakiye 5 doların altına inince haber ver | param azalınca söyle | para bitmeden uyar beni", [ayar("bakiye_uyarisi", "5")]],
  ["köşeye kanal adımı yaz | logomu koy videolara", [is("kanal_imzasi", { metin: "yazılacak ad" })]],
  ["sesli konuşma olsun karakterler | karakterler konuşsun hep", [ayar("konusma", "acik")]],
  ["altyazı rengi sarı olsun | altyazıyı değiştir hep | altyazı büyük olsun | altyazı stili", [ekran("altyazi")]],
  ["altyazı hiç olmasın artık | altyazıları komple kapat", [ayar("altyazi", "yok")]],
  ["otomatik altyazı eklesin | altyazı olsun videolarda", [ayar("altyazi", "oto")]],
  ["altyazı neon olsun bundan sonra | neon altyazı koy hep", [ayar("altyazi", "neon")]],
  ["gece ses çıkarma | gece bildirim atma | gece mesaj gelmesin | geceleri ötmesin | uyurken yazma bana | sessiz saatleri aç | gece telefonum çalmasın | geceleri rahatsız etme", [ayar("sessiz_saatler", "23:00-08:00")]],
  ["rapor atma artık | her gün rapor yazma | raporu kapat | bildirim gelmesin rapor | akşam raporu gelmesin artık", [ayar("gunluk_rapor", "kapat")]],
  ["bana sormadan yayınla | otomatik yayınlasın | onay bekleme direk at | biten direk çıksın | onaysız yayınlansın hepsi", [ayar("yayin_modu", "auto")]],
  ["bana sormadan yayınlama | önce bana göster | ben onaylamadan çıkmasın | yayınlamadan önce sor bana", [ayar("yayin_modu", "manuel")]],
  // Bot
  ["şunu da yapabilsen | bota şu özelliği ekle | sana yeni özellik lazım | keşke şöyle bir şey olsa sende | bunu öğrenmen lazım | sana bir şey öğretcem | bot şunu da yapsın | şöyle bir düğme olsa", [is("bota_ozellik", { metin: "istediği özellik" })]],
  ["ekranda sayı yanlış | saat yanlış yazıyo | bu ekran hatalı | düğme çalışmıyo | buton basmıyo | panel bozuk | menü açılmıyo | link çalışmıyo | tarih yanlış görünüyo | basıyom olmuyo | sayılar tutmuyo ekranda | yazı bozuk çıkıyo", [is("sorun_bildir", { deger: "ekran", metin: "yanlış olan" })]],
];
/** Örneklerdeki yer tutucu sözler ("ne değişecek", "fikrin tamamı"): küçük model bunları da aynen kopyalayabiliyor. */
export const ORNEK_SOZLER = new Set(DEFTER.flatMap(([, k]) => (typeof k === "string" ? [] : k.flatMap((x) => [x.metin, x.konu]))).filter(Boolean));

const uclu = (x) => { const s = ` ${x} `, l = new Set([s.slice(0, 3)]); for (let i = 1; i < s.length - 2; i++) l.add(s.slice(i, i + 3)); return l; };
/**
 * [[sözler "a | b", karşılık]] listesinde arayan işlev: ara(metin, enCok) → yazıya en çok benzeyenler [{ soz, karsilik, puan }], her satırdan en iyisi.
 * Dizin bir kez, bot açılırken kurulur; mesaj gelince yalnız ortak kökü ya da üçlüsü olan sözlere bakılır: işlemci hakkı 10 ms.
 */
export function dizinKur(defter, enCokSoz = EN_COK_SOZ) {
  const ornekler = defter.flatMap(([sozler], satir) => sozler.split("|").map((s) => { const soz = s.trim(), acik = yaziyiAc(soz) || soz; return { soz, satir, kok: new Set([...kokleri(acik)].map(sadele)), uclu: uclu(sadele(acik)) }; }));
  // Az geçen söz daha çok şey anlatır: "takvim" bir ekranı, "bunu" hiçbir şeyi.
  const satirlari = new Map(), kokten = new Map(), ucluden = new Map();
  const ekle = (m, k, i) => void (m.get(k)?.push(i) || m.set(k, [i]));
  ornekler.forEach((x, i) => {
    for (const k of x.kok) { ekle(kokten, k, i); satirlari.set(k, (satirlari.get(k) || new Set()).add(x.satir)); }
    for (const k of x.uclu) ekle(ucluden, k, i);
  });
  const agirlik = (k) => Math.log(1 + defter.length / (satirlari.get(k)?.size || 1));
  const toplami = (kok) => [...kok].reduce((t, k) => t + agirlik(k), 0);
  for (const x of ornekler) x.agirlik = toplami(x.kok);
  return (metin, enCok = 3) => {
    const acik = yaziyiAc(metin) || String(metin), sade = sadele(acik.replace(/[^\p{L}\d\s]/gu, " ").replace(/\s+/g, " ").trim());
    if (!sade || sade.split(" ").length > enCokSoz) return [];
    const kok = new Set([...kokleri(acik)].map(sadele)), u = uclu(sade), toplam = toplami(kok);
    const ortakKok = new Float64Array(ornekler.length), ortakUc = new Uint16Array(ornekler.length), en = new Map();
    for (const k of kok) for (const i of kokten.get(k) || []) ortakKok[i] += agirlik(k);
    for (const k of u) for (const i of ucluden.get(k) || []) ortakUc[i]++;
    ornekler.forEach((x, i) => {
      if (!ortakUc[i] && !ortakKok[i]) return;
      const puan = 0.6 * (toplam && x.agirlik ? (2 * ortakKok[i]) / (toplam + x.agirlik) : 0) + 0.4 * ((2 * ortakUc[i]) / (u.size + x.uclu.size));
      if (puan >= 0.3 && !(en.get(x.satir)?.puan >= puan)) en.set(x.satir, { soz: x.soz, puan, karsilik: defter[x.satir][1] });
    });
    return [...en.entries()].sort(([a, x], [b, y]) => y.puan - x.puan || a - b).slice(0, enCok).map(([, x]) => x);
  };
}

/** Yazıya en çok benzeyen örnekler: [{ soz, karsilik, puan }], her satırdan en iyisi. */
export const benzerSozler = dizinKur(DEFTER);

/** Botun alıştırmada kendi öğrendiği ders, ekibin yazdığı örnekle çelişiyor mu? Çelişirse ekibin örneği geçerlidir. */
export function celisir({ soz, isler = [] }) {
  const b = benzerSozler(soz, 1)[0];
  return Boolean(b && b.puan >= 0.45 && typeof b.karsilik !== "string" && !b.karsilik.some((v) => isler.some((y) => y.is === v.is && (!v.deger || !y.deger || v.deger === y.deger))));
}

/**
 * Türkçe harfsiz yazılınca "şu" ile "su" aynı görünür: "hani su kediler var ya" sözünü model su kedisi sandı, not düşmek de yetmedi.
 * Yalnız kesin kalıplar, yalnız hiç Türkçe harf taşımayan mesajda düzelir; "su altinda yuzen kedi" olduğu gibi kalır.
 */
export function harfDuzelt(metin) {
  if (!/\bsu(?:nu|nun|nlar\w*)?\b/i.test(metin) || /[çğşöüâîûÇĞŞÖÜİı]/.test(metin)) return metin;
  // "su videosu", "su perisi" gibi tamlamalar gerçek sudur; "su videoyu sil", "su kediler var ya" ise gösterme sözü.
  return metin
    .replace(/\b([Ss])u(?= (?:an|anda|anki|ana|siralar\w*|zaman\w*|video(?:yu|nun|ya|da|lari|larin)?|is|isi|isin|isler\w*|kuyruktaki\w*|podu?|sahne(?:yi|de|ler|leri)?|kanal|ekran|baslik|basligi|son|ilk|bizim|senin|benim)\b(?! (?:yap|cek|hazirla|olsun)))/g, (_, h) => (h === "S" ? "Şu" : "şu"))
    .replace(/\bsu(?! \w*(?:s[iu]|g[iu]|lari|leri)\b)(?! (?:alt|ust|ic|dol|kenar|gib|damla|birik|yuz)\w*)(?=(?: \w+){1,3} var ya\b)/gi, "şu")
    .replace(/\bsun(u|un|lar\w*)\b/g, "şun$1");
}

/** Yönergeye bu mesaj için eklenecek yazı; bilinen bir şey yoksa "". */
export function sozMetni(metin) {
  const acik = yaziyiAc(metin), l = benzerSozler(metin);
  return [
    acik && `\n\nYAZININ AÇILMIŞ HÂLİ (tahmin; kısaltma ve yazım hataları): "${acik}"`,
    l.length && `\n\nMERT BÖYLE SÖYLEYİNCE NE İSTER (örnek; kimliği, konuyu ve değeri onun sözünden ve DURUM'dan al)\n${l.map((x) => `"${x.soz}" → ${typeof x.karsilik === "string" ? x.karsilik : JSON.stringify({ islemler: x.karsilik })}`).join("\n")}`,
  ].filter(Boolean).join("");
}
