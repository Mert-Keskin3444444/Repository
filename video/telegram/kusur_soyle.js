/**
 * Mert'in kendi gördüğü kusur (/kusur): "2. sahnede kolu iki tane", "adam başka biri oluyor". Görsel model el ve yüzü küçük karede sık kaçırır,
 * Mert'in sözü ise kesindir: incelemeye yazılır, tekrarını beklemeden sonraki videoların dersi olur, bu video için de düzeltme düğmesi gelir.
 * Burada hiçbir şey kendiliğinden çizilmez ve pod açılmaz; söz kayda girmez, yalnız kusurun türü ve sahnesi yazılır.
 */
import { bul } from "./cizmeden.js";
import { kusurBildir, KUSURLAR } from "./inceleme.js";
import { ANA, ciz, dugme, e, gecmisOku, kisa } from "./panel.js";
import { ekraniBildir, sade } from "./yanlis.js";

// "Kedi köpeğe dönmüş" donuk görüntü değil, başka bir canlıya dönüşmedir (donmuş ile dönmüş sade yazıda aynıdır).
const CANLI = "(?:adam|kadin|cocu[kg]|kiz|oglan|kisi|bebe[kg]|dede|nine|kedi|kope[kg]|at|kus|aslan|kaplan|kurt|ayi|tavsan|tilki|maymun|ese[kg]|ine[kg]|koyun|kuzu|keci|bali[kg]|fil|deve|horoz|tavu[kg]|orde[kg]|ejderha|robot|canavar)";
const DONUSUR = `\\b${CANLI}\\w*(?: \\w+){0,3} donus(?:mus|uyo|tu)|\\b${CANLI}\\w*(?: \\w+){0,2} ${CANLI}y?[ae] don(?:mus|uyo|du)`;
const DEGISIR = "(?: \\w+){0,2} (?:degis|farkli|baska)";
// Sıra önemli: "yüzü değişiyor" yüz bozukluğu değil başka birine dönmesidir, "kameraya dönüyor" donukluk değildir.
const SOZLER = [
  ["gorunum", new RegExp(`baska (?:biri|adam|kadin|cocuk|insan)|ayni (?:kisi|adam|kadin|cocuk|insan) degil|\\b(?:kiyafet|giysi|elbise|sac|yuz|yas|ceket|sapka|gorunus|tip)\\w*${DEGISIR}|${DONUSUR}`)],
  ["fazla_kisi", /fazla(?:dan|lik)?(?: bir)? (?:kisi|adam|insan|kadin|cocuk)|(?:iki|uc|2|3) (?:tane )?(?:adam|kadin|cocuk|kisi|kahraman|insan)|ikiz|kopyasi|kalabalik/],
  ["el", /\b(?:el(?:i|in|ini|inin|ler|leri|lerin|lerini|lerinin)?|kol(?:u|un|unu|unun|lar|lari|larin|larini|larinin)?|(?:bacak|parmak|ayak)(?:lar\w*)?|(?:bacag|parmag|ayag)i\w*|uzuv\w*|uzv\w*)\b/],
  ["donen", /(?:kamera\w*|sirt\w*|arka\w*)(?: \w+){0,2} don/],
  ["donuk", /kipirda|kimilda|hareket (?:etmi|yok)|hareketsiz|\bdon(?:uk|mus|uyor|du)\b|fotograf gibi/],
  ["yuz", /\b(?:yuz(?:u|un|unu|unun|ler|leri)|goz(?:u|un|unu|ler|leri|lerin|lerini)|ag(?:iz|z)\w*|dis(?:i|leri|lerin)|burn\w*|surat\w*)\b/],
  ["karanlik", /karanlik|\bsecilmiyor/],
  ["yazi", /(?<!alt)(?<!alt )yazi(?:lar|si|yi|da)?\b|\bharf/],
  ["renk", /\brenk|\brengi/],
  ["atlama", /atliyo|atlama|zipliyo|ziplama/],
  ["ten", /plastik|oyuncak gibi|balmumu|manken/],
  ["ayni_kadraj", /hep ayni|ayni (?:sahne|goruntu)|birbirinin aynisi/],
  ["soz_uyusmuyor", /uymuyo|uyusmuyo|alakasiz|alakasi yok|anlatilan/],
  ["esya", new RegExp(`\\besya|\\bnesne|^(?!.*\\b${CANLI}).*\\bdonus(?:mus|uyo|tu)`)],
];
const SESLI = /\bses(?:i|in|ini|ler|leri)?\b|\bmuzi[kg]|\balt ?yazi|\bkapa[kg]|\btelaffuz|\bokunus/;
const SIRA = ["ilk", "birinci", "ikinci", "ucuncu", "dorduncu", "besinci", "altinci"];
const SAHNE = new RegExp(`(?:\\b(\\d)|\\b(${SIRA.join("|")}|son(?:uncu)?))(?: ?(?:n?ci|n?cu))? sahne|sahne (\\d)\\b`, "g");

const EKRANDA_DA_OLUR = new Set(["yazi", "renk", "karanlik", "atlama", "ayni_kadraj", "soz_uyusmuyor", "esya"]); // "yazısı yanlış" bir ekranı da anlatabilir

/** Sözdeki kusurlar: { kodlar, nolar (1'den; -1: son sahne), sesli: ses, müzik, altyazı, kapak; kesin: söz videodan başka bir şeyi anlatamaz, video: video diyor }. */
export function kusurOku(soz) {
  const t = sade(soz);
  const kodlar = SOZLER.filter(([, desen]) => desen.test(t)).map(([kod]) => kod);
  // "Ağzı sesle uyuşmuyor" yüzün bozukluğu değildir: yüz kusuru diye yazılınca sonraki videoların tarifi boşuna değişiyordu. Sesin ekranı açılır.
  const agizda = /\b(?:ag[iz]z?|duda[kg])\w*/.test(t) && /\b(?:ses|soz|konus)/.test(t) && !/boz|yamu|kay[iu]|kaym|eri|tuhaf|garip|\bdis/.test(t);
  const yuzsuz = kodlar.includes("gorunum") || kodlar.includes("donen"); // "yüzü değişiyor", "yüzünü kameraya dönüyor"
  const nolar = [...t.replace(/\b(\d) (?:ve|ile) (?=\d ?\w* sahne)/g, "$1 sahne ").matchAll(SAHNE)].map(([, sayi, ad, sonra]) => (ad ? (ad.startsWith("son") ? -1 : Math.max(1, SIRA.indexOf(ad))) : Number(sayi || sonra)));
  return {
    kodlar: kodlar.filter((k) => !(agizda && ["yuz", "donuk", "soz_uyusmuyor"].includes(k)) && !((k === "yuz" || k === "donuk") && yuzsuz)).slice(0, 3), nolar: [...new Set(nolar)].filter(Boolean), sesli: agizda || SESLI.test(t),
    kesin: nolar.length > 0 || kodlar.some((k) => !EKRANDA_DA_OLUR.has(k)), video: /\bvideo|\bklip/.test(t),
  };
}

// "Hata var" demeden söylenen kusur: "kolu bozuk çıkmış", "yüzü değişiyo", "ses kısık". Söz yalnız bu sözlerden kuruluysa okunur, hikâye cümlesinde mutlaka başka bir söz kalır.
const EK = "(?:l[ae]r)?(?:y?[iu]m?|s[iu]|[iu]n|n[iu]n|s?[iu]n[iu]n?|s?[iu]nd[ae]|d[ae]|[yn]?[ae])?", YOR = "iyo?r?";
const PARCA = `(?:el|kol|ayak|ayag|bacak|bacag|parmak|parmag|yuz|goz|agiz|agz|dis|burun|burn|surat|kafa|bas|boyun|boyn|sac|kulak|kulag|govde|vucut|vucud|kiyafet|elbise|giysi|ceket|sapka|ayakkabi)${EK}`;
const KISI = `(?:adam|kadin|cocuk|cocug|kiz|oglan|kisi|insan|kahraman|karakter|hayvan|kedi|kopek|kopeg|at|kus|dede|nine|abla)(?:lar|ler)?(?:in|nin|un|nun|i|yi|u|yu|a|e|ya|ye)?`, NESNE = `(?:goruntu|sahne|arka ?plan|isik|renk|esya|nesne|kamera|klip|yazi)${EK}`;
const SES_SOZU = `(?:ses|muzik|muzig|altyazi|alt yazi|kapak|kapag|konusma|seslendirme|anlatici|anlatan|spiker|telaffuz)${EK}`;
const YER = `(?:(?:son|bu|o|su|ilk|${SIRA.join("|")}|[1-9]) ?(?:n?c[iu])? ?)?(?:video|sahne|klip)(?:da|de|nin|nun|daki|deki|nda|lerde|larda)?`;
const KESIN_BOZUK = `(?:bozul|yamul|kay|eri)(?:mus|mis|[iu]?yo?r?)|bozuk|yamuk|tuhaf|garip|acayip|sacma(?: sapan)?|kotu|berbat|cirkin|kayik|duzgun degil|olmamis|degis(?:mis|${YOR}|ip duruyo?r?)|baska (?:biri|adam|kadin|cocuk)(?:si|sine)?(?: olu(?:yo?r?|vermis)| olmus| donuyo?r?| donusuyo?r?)?|(?:kipirda|kimilda|oyna|hareket et)m${YOR}|donuk|donmus|uymuyo?r?|uyusmuyo?r?|alakasiz|karanlik|atliyo?r?|zipliyo?r?|yanlis|hatali|bulanik|titriyo?r?|plastik|patlamis|icine (?:giriyo?r?|girmis)|ic ice|kisik|boguk|robot gibi|cizirtili|duyulmuyo?r?|anlasilmiyo?r?|bastiriyo?r?|bagiriyo?r?|kesil(?:iyo?r?|mis)|kesik|kopuk|cok yuksek|cok hizli|cok yavas|gec geliyo?r?`;
const COK = "(?:iki|uc|dort|alti|yedi|[2-9]|cift|fazla) ?(?:tane)?", EKSIK = "yok|eksik|gitmis|kopmus|gelmiyo?r?|gorunmuyo?r?", CIKMIS = `cikmis|cikiyo?r?|olmus|oluyo?r?|gibi|gorunuyo?r?|gozukuyo?r?|cizilmis|cizmis(?:sin)?|yapmis(?:sin)?|yazmis|yaziyo?r?|okumus|okuyo?r?`;
const DOLGU_ = `cok|biraz|yine|gene|hala|hep|resmen|bi|bir|de|da|ya|la|lan|kanka|abi|bak|ama|ve|var|ortada|basta|sonda|surekli|arada|duruyo?r?|orda|orada|${CIKMIS}`;
// Okunan söz geri bırakılmaz (?=(..))\\1: birkaç listede birden duran sözler tekrarlanınca arama katlanarak uzamasın. Uzun sözler bu yüzden önce yazılır.
const butun = (...l) => new RegExp(`^(?:(?=((?:${l.join("|")})(?: |$)))\\1)+$`), icinde = (x) => new RegExp(`(?:^| )(?:${x})(?= |$)`);
// Yalnız kişi anılıyorsa ("adam kıpırdamıyo") kusurun görüntüye ait olduğu belli olmalı: "çocuk kaymış" hikâyedir.
const KISIDE = `bozuk|bozul[a-z]+|yamuk|yamul[a-z]+|eri(?:mis|yo?r?)|baska (?:biri|adam|kadin|cocuk)|degis[a-z]+|(?:kipirda|kimilda|oyna|hareket et)m[a-z]+|donuk|titriyo?r?|${CIKMIS}`;
let GORULEN;
/** Söz baştan sona biten videonun kusuruysa { kodlar, nolar, sesli }, değilse null. */
export function gorulenKusur(soz) {
  const t = sade(soz);
  if (t.length < 6 || t.length > 90 || /\bm[iu]\b|\b(?:neden|niye|olsun|yap|istiyorum)\b/.test(t)) return null;
  GORULEN ||= { hepsi: butun(KESIN_BOZUK, YER, `(?:iki|uc|alti|dort|[2-9]) (?:bas|kol|parmak|bacak|kuyruk|ayak)l[iu]`, COK, PARCA, KISI, NESNE, SES_SOZU, EKSIK, DOLGU_), neyi: icinde(`${PARCA}|${NESNE}|${SES_SOZU}|${KISI}|${YER}`), parca: icinde(PARCA), ses: icinde(SES_SOZU), bozuk: icinde(KESIN_BOZUK), sayi: icinde(`${COK}|${EKSIK}`), cikmis: icinde(`${CIKMIS}|${YER}|var`), basli: icinde("(?:iki|uc|alti|dort|[2-9]) (?:bas|kol|parmak|bacak|kuyruk|ayak)l[iu]"),
    sifat: icinde(`(?:${KESIN_BOZUK}) (?!sahne(?:de|lerde)\\b)(?:${PARCA}|${KISI}|${NESNE}|${SES_SOZU}|video|sahne|klip)`), kisisiz: icinde(`${PARCA}|${NESNE}|${SES_SOZU}|${YER}`), kiside: icinde(KISIDE) };
  const g = GORULEN;
  if (!g.hepsi.test(t) || !g.neyi.test(t) || g.sifat.test(t) || (!g.kisisiz.test(t) && !g.kiside.test(t))) return null; // "kötü adam" konudur
  // "Kolu yok", "iki kolu": hikâyenin kişisi de olabilir, "çıkmış" ya da "videoda" denmeli. Sesin yokluğu her zaman kusurdur.
  if (!g.bozuk.test(t) && !(g.sayi.test(t) && (g.ses.test(t) || (g.parca.test(t) && g.cikmis.test(t)))) && !(g.basli.test(t) && g.cikmis.test(t))) return null;
  const x = kusurOku(soz);
  if ((x.kodlar.join() === "yazi" && !x.video && !x.nolar.length) || (!x.kodlar.length && /degis/.test(t))) return null; // "yazı bozuk çıkıyo" ekranı da anlatabilir, "sahne değişiyor" kusur değildir
  return { kodlar: x.kodlar.length ? x.kodlar : g.basli.test(t) ? ["el"] : /\byuz\b/.test(t) ? ["yuz"] : [], nolar: x.nolar, sesli: x.sesli || g.ses.test(t) };
}

const EKRANDA = "(?:dugme|buton|tus|ekran|panel|menu|link|baglanti|sayfa|sayi|saat|tarih|sure|bakiye|kuyru[kg]|takvim|gecmis|izlenme|liste|finans|istatistik|ayar)[a-z]{0,6}";
const EKRAN_BOZUK = "calismiyo?r?|basmiyo?r?|bozuk|hatali|acilmiyo?r?|yanlis|tutmuyo?r?|guncellenmiyo?r?|gorunmuyo?r?|olmuyo?r?|donmus|takildi|takilmis|bozulmus";
let EKRANI;
/** "Düğme çalışmıyo", "kuyrukta süre yanlış", "takvim açılmıyo": bütün söz botun bir ekranının bozukluğu mu? */
export function ekranKusuru(soz) {
  const t = sade(soz);
  EKRANI ||= { hepsi: butun(EKRANDA, EKRAN_BOZUK, "bu|su|o|video|adi|basligi|yaziyo?r?|gosteriyo?r?|gorunuyo?r?|cikiyo?r?|yazmis|cok|hep|hala|yine|gene|ya|la|kanka|abi|basinca|basiyom|basiyorum|hic|dogru degil"), neyi: icinde(EKRANDA), bozuk: icinde(`${EKRAN_BOZUK}|dogru degil`) };
  return t.length < 80 && !/\bm[iu]\b|\b(?:neden|niye)\b/.test(t) && EKRANI.hepsi.test(t) && EKRANI.neyi.test(t) && EKRANI.bozuk.test(t) && !new RegExp(`^(?:${EKRAN_BOZUK}) (?:${EKRANDA})$`).test(t);
}

/** Yanıt verilen mesaj hangi videonundu: düğmesindeki ya da bağlantısındaki kimlikten. Yoksa ya da birkaç video varsa null. */
export async function mesajVideosu(o, m) {
  const yazilar = (m?.reply_markup?.inline_keyboard || []).flat().map((d) => d.callback_data || d.url || "");
  const kimlik = new Set([...yazilar, String(m?.text || m?.caption || "")].join(" ").split(/[^\w-]+/));
  const bulunan = (await gecmisOku(o)).filter((k) => kimlik.has(String(k.id)) || (k.videoId && kimlik.has(k.videoId)));
  return bulunan.length === 1 ? bulunan[0] : null;
}
const sonVideo = (gecmis) => gecmis.find((k) => k.durum !== "hata");

/** Düğmeyle sorulan ve asistanın seçtiği türler. */
export const SORULAN = ["el", "yuz", "gorunum", "fazla_kisi", "soz_uyusmuyor", "donuk", "esya", "karanlik"];
const AD = { el: "✋ El, kol, bacak", yuz: "🙂 Yüz bozuk", gorunum: "🎭 Kişi değişiyor", fazla_kisi: "👥 Fazladan kişi", soz_uyusmuyor: "💬 Söze uymuyor", donuk: "🧊 Kıpırdamıyor", esya: "📦 Eşya değişiyor", karanlik: "🌑 Çok karanlık" };
const ciftler = (l) => l.flatMap((x, i) => (i % 2 ? [] : [l.slice(i, i + 2)]));

/** Bu videonun kusurlu sahnesini düzelten düğmeler ve ne yapacaklarını anlatan cümle. */
async function duzeltme(o, k, no) {
  const v = await bul(o, k.id), is = v?.sahneli && v.is;
  const bastan = dugme("🔁 Videoyu Baştan Üret", `/tekrar ${k.id}`);
  if (is && no && is.sahne_promptlari[no - 1] && !is.konusanlar?.[no - 1])
    return { soz: `${no}. sahneyi baştan çizerim, öteki sahneler ve sözler aynı kalır. Süresini ve ücretini önce görürsün, sen podu açmadan başlamaz.`, tuslar: [[dugme(`🎲 ${no}. Sahneyi Baştan Çiz`, `/cizmeden ${k.id} sahne ${no} ayni`)], [dugme("✏️ Nasıl Olsun, Yaz", `/cizmeden ${k.id} sahne ${no} yaz`)]] };
  if (is && !no) return { soz: "Hangi sahnede olduğunu seçersen yalnız onu baştan çizerim, ötekiler aynı kalır.", tuslar: [[dugme("🎬 Sahneyi Seç", `/cizmeden ${k.id} sahne`)], [bastan]] };
  if (is) return { soz: `${no}. sahne tek başına değişemiyor${is.konusanlar?.[no - 1] ? ", kişi orada konuşuyor" : ""}. Videoyu baştan üretebilirim.`, tuslar: [[bastan]] };
  if (await o.a.kvGet(o.env, `is_yedek:${k.id}`, null, "json")) return { soz: "Kareleri artık saklı değil, bu yüzden tek sahnesi değişemez. Aynı senaryoyla baştan üretebilirim.", tuslar: [[bastan]] };
  return { soz: "Bunu artık değiştiremem, senaryosu ve kareleri saklı değil.", tuslar: [] };
}

/** Kusurları kayda geçirir ve ne yapacağını söyler. kodlar boşsa hangisi olduğunu düğmeyle sorar. */
export async function kusurYaz(o, { id = "", kodlar = [], nolar = [], sesli = false } = {}) {
  const gecmis = await gecmisOku(o), k = id ? gecmis.find((x) => String(x.id) === id || x.videoId === id) : sonVideo(gecmis);
  if (!k) return ciz(o, ["🙋 <b>KUSUR SÖYLE</b>", "", id ? "Bu videonun üretim kaydı yok." : "Henüz biten video yok. İlk video bitince gördüğün kusuru buradan söylersin."], [[dugme("🎞 Geçmiş", "/gecmis"), ANA]]);
  const is = await o.a.kvGet(o.env, `is_yedek:${k.id}`, null, "json"), adet = is?.sahne_promptlari?.length || 0;
  const sahneler = [...new Set(nolar.map((n) => (n === -1 ? adet : n)))].filter((n) => n > 0 && (!adet || n <= adet)).sort((a, b) => a - b);
  const bas = `🎬 ${e(kisa(k.baslik, 80))}`;
  const gecerli = [...new Set(kodlar)].filter((x) => Object.hasOwn(KUSURLAR, x));
  if (!gecerli.length && sesli)
    return ciz(o, ["🎛 <b>GÖRÜNTÜ ÇİZİLMEDEN DÜZELİR</b>", bas, "", "Ses, müzik, altyazı ya da kapak yazısı yeniden çizim istemez. Neyi değiştireceğini seç, gerisi aynı kalır."], [[dugme("🎛 Çizmeden Düzelt", `/cizmeden ${k.id}`)], [dugme("🗣 Okunuş Defteri", "/telaffuz"), ANA]]);
  if (!gecerli.length) {
    const ek = sahneler.length ? ` ${sahneler.join(",")}` : "";
    return ciz(o, ["🙋 <b>NE BOZUK?</b>", bas, ...(sahneler.length ? [`${sahneler.join(", ")}. sahne`] : []), "", "Birini seç. Listede yoksa düz yazıyla anlat, örneğin: <code>son videonun 2. sahnesinde kolu iki tane</code>"],
      [...ciftler(SORULAN.map((x) => dugme(AD[x], `/kusur ${k.id} ${x}${ek}`))), [dugme("🎛 Ses, Altyazı, Kapak", `/cizmeden ${k.id}`)], [dugme("🔎 İncelemeler", "/inceleme"), ANA]]);
  }
  const { dersler, kapali } = await kusurBildir(o, { is: k.id, videoId: k.videoId, baslik: k.baslik, ts: k.ts }, gecerli, sahneler);
  const { soz, tuslar } = await duzeltme(o, k, sahneler[0] || 0);
  const ders = dersler.length
    ? kapali
      ? "Derslerden öğrenme kapalı, sonraki videolar değişmez."
      : `Tarifleri buna göre yazacağım. ${dersler.map((d) => `<i>${e(d.care)}</i>${d.degisti ? " Önceki çarem tutmamış, bunu deniyorum." : ""}`).join(" ")}`
    : "Bunu tarifle önleyemiyorum, yalnız yeniden çizmek düzeltir. Kaydı tutuyorum.";
  await ciz(
    o,
    ["✅ <b>KAYDETTİM</b>", bas, ...gecerli.map((x) => `• ${sahneler.length ? `${sahneler.join(", ")}. sahne: ` : ""}${e(KUSURLAR[x].ad)}`), "", `🛠 <b>Bu video:</b> ${soz}`, "", `🧠 <b>Sonraki videolar:</b> ${ders}`],
    [...tuslar, dersler.length && kapali ? [dugme("🟢 Derslerden Öğren", "/inceleme ogren")] : null, [dugme("🔎 İncelemeler", "/inceleme"), ANA]]
  );
}

/** /kusur [video] [tür,tür] [sahne,sahne]; "/kusur ekran <söz>": yanlış gösteren ekran. */
export async function kusurKomutu(cmd, parts, o) {
  if (cmd !== "/kusur") return false;
  const [, id = "", kod = "", no = ""] = parts.map(String);
  if (id === "ekran") return ekraniBildir(o, parts.slice(2).join(" ")).then(() => true);
  await kusurYaz(o, { id: id === "son" ? "" : id, kodlar: kod.split(","), nolar: no.split(",").map(Number).filter(Number.isInteger), sesli: kod === "ses" });
  return true;
}
