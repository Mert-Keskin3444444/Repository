/**
 * "Galatasaray kaç kaç bitti" sorusu. Küçük model haberlerdeki sekiz ayrı skoru birden görünce yanlışını seçiyordu ("son maç 1-1", oysa dört gün sonra 7-0
 * bitmişti). Burada haberlerden en yeni maçın skoru seçilir, modele yalnız o maçın cümleleri gider. Ağ işi arama.js'te, seçim burada.
 */
const H = "[a-zA-ZÀ-ɏ]", soz = (x, ek = "iu") => new RegExp(`(?<!${H})(?:${x})(?!${H})`, ek);
// "fener" sahnede ışıktır: yalnız maç sözüyle takımdır.
export const TAKIM_ADI = "galatasaray|fenerbah[cç]e|be[sş]ikta[sş]|trabzonspor|gs|bjk|cimbom|mill[iî] tak[ıi]m|fener(?:in)?(?= (?:son )?(?:ma[cç]|ka[cç] ka[cç]|ne yapt|kazand|yendi))";
// ───────── Spor sorusu mu, video konusu mu ─────────
// "Yaşlı boksörün son maçı" Mert'in yazdığı türden bir konudur, internete sorulmaz: takım adı yoksa hayvan, insan ve masal kişisi geçen söz sahnedir.
const SAHNE = soz(`(?:kaplumba[gğ]a|tav[sş]an|k[oö]pe[kğ]|maymun|penguen|sincap|kurba[gğ]a|dinozor|ejderha|hayalet|prens|mart[ıi]|horoz|[cç]ocu[kğ]|ya[sş]l[ıi]|emekli|dede|nine|boks[oö]r|g[uü]re[sş][cç]i|futbolcu|kaleci|hakem|antren[oö]r|[oö][gğ]renci|[oö][gğ]retmen|k[oö]yl[uü]|robot|hayvan|bebe[kğ])${H}*|(?:kedi|at|e[sş]e[kğ]|fil|ku[sş]|ay[ıi]|kurt|tilki|fare|tavuk|[oö]rdek|koyun|ke[cç]i|kuzu|inek|deve|dev|cad[ıi]|k[ıi]z|o[gğ]lan|adam|anne|baba|karde[sş]|usta|asker)(?:l[ae]r${H}*|[ns]?[ıiuü]n?|[yn]?[ae]|[dt][ae]n?)?`);
const KULUP = `${TAKIM_ADI}|[a-zçğıöşü]{3,}spor|real madrid|barcelona|bar[cç]a|liverpool|chelsea|arsenal|manchester (?:city|united)|juventus|bayern|milan|inter|psg`;
const ARADA = "(?: (?:d[uü]n|bug[uü]n|bu|ak[sş]am|gece|hafta|ge[cç]en|en|son|yine|ligde|kupada|ma[cç]ta))*"; // takımın hemen ardından: "Beşiktaş iskelesinde" semttir
const SPOR = [`ma[cç](?:[ıi](?:n[ıi]n?)?|[ıi]n|ta|lar)?`, "derbi(?:yi|nin|de|si|sini)?", `(?:yar[ıi][sş]|kupa)${H}* kim (?:kazand[ıi]|ald[ıi])`, `(?:${KULUP})(?:[ıiuü]n)?${ARADA} (?:kazand[ıi]|yendi|yenildi|ne yapt[ıi])`, "puan durumu", "lig(?:i|in|de|deki|ler)?", `[sş]ampiyon${H}*`, "ka[cç] ka[cç](?! diye)"].map((x) => soz(x));
const SON_MAC = new RegExp(`^(?:${KULUP})(?:[ıiuü]n)?(?: [a-zçğıöşü]+)? son ma[cç](?:[ıi]|[ıi]n)?(?: skoru| sonucu)?$`, "iu");
const KULUBU = soz(`(?:${KULUP})(?:[ıiuü]n)?`);
/** Soru eki olan sözde maç, lig ya da takım mı soruluyor. */
export const sporSorusu = (x) => (KULUBU.test(x) || !SAHNE.test(x)) && SPOR.some((d) => d.test(x));
/** "bjk son maç": soru eki yoktur ama sonuç ister. Yalnız bilinen takımla. */
export const sonMaci = (x) => SON_MAC.test(x);

const MAC = soz(`ma[cç]${H}*|derbi${H}*|skor${H}*|ka[cç] ka[cç]|${TAKIM_ADI}`);
const SONUC = /ka[cç] ka[cç]|skor|sonu[cç]|son ma[cç]|nas[ıi]l bitti|ne oldu|ne yapt[ıi]|kazand[ıi]|yendi/iu, BASKA = /ne zaman|saat|puan|ka[cç] kere|ka[cç] kez|ka[cç] defa|[sş]ampiyon/iu;
const MAC_ADI = soz(`ma[cç]${H}*|derbi${H}*|skor${H}*|ka[cç] ka[cç]`);
/** Maç soran söz: Vikipedi'nin derbi maddesi yanıt değildir. */
export const macSozu = (x) => MAC_ADI.test(x) || macSorusu(x);
/** Oynanmış bir maçın sonucu mu soruluyor. */
export const macSorusu = (x) => MAC.test(x) && SONUC.test(x) && !BASKA.test(x);
const KISA = [["gs|cimbom", "galatasaray"], ["fb|fener", "fenerbahçe"], ["bjk", "beşiktaş"], ["ts", "trabzonspor"]].map(([k, ad]) => [soz(`(?:${k})(?:['’]?(?:n?[ıiuü]n|y?[ae]))?`, "giu"), ad]).concat([[/(?<![a-zA-ZÀ-ɏ])(?:a )?mill[iî] (?=tak[ıi]m|ma[cç])/giu, "türkiye "]]);
/** Kısaltmayı takımın adına çevirir: "gs kaç kaç" sorusuna 2016'nın haberi geliyordu. */
export const takimAdiyla = (x) => (MAC.test(x) ? KISA.reduce((y, [k, ad]) => y.replace(k, ad), x) : x);
const TAKIM_DEGIL = /^(?:ma[cç]|derbi|skor|sonu[cç]|bit|kazan|yen|yap|ald|berabere|oyna|d[uü]n|tak[ıi]m|g[oö]re|hangi|kim|ak[sş]am|hafta|ge[cç]en)/u;
/** Sorudaki takım ve branş sözleri. */
export const takimlari = (konu) => konu.filter((x) => x.length > 2 && !TAKIM_DEGIL.test(x));

const BRANS = /basket|euroleague|voleybol|hentbol|kad[ıi]n|u-?1[79]/iu, MAC_BASLIGI = /ma[cç]|sonu[cç]|skor|[oö]zet|yendi|ma[gğ]lup|berabere|galip|kazand|\d-\d/iu;
const ONCEKI = /canl[ıi]|hangi kanalda|ne zaman|saat ka[cç]ta|muhtemel|bitti mi/iu; // maçtan önce yazılan haberde eski maçların skoru vardır
const BITTI = /sona er|bitti|ma[gğ]lup|ma[gğ]lubiyet|galip|galibiyet|yendi|yenerek|berabere|kazand|sonu[cç]|tamamland/iu, ARA = /ilk yar|dakika/iu;
const SKOR = /(?<![\d.-])(\d{1,3}) ?- ?(\d{1,3})(?![\d.-]| ?(?:hafta|g[uü]n|ay|y[ıi]l|ya[sş]|ma[cç]|Ocak|[SŞ]ubat|Mart|Nisan|May[ıi]s|Haziran|Temmuz|A[gğ]ustos|Eyl[uü]l|Ekim|Kas[ıi]m|Aral[ıi]k))/iu;
const kucuk = (x) => x.toLocaleLowerCase("tr"), iceren = (x, takim) => takim.every((t) => kucuk(x).includes(t.slice(0, 6)));
/** Haberin başlığı sorulan takımın maçını mı anlatıyor; branş söylenmedikçe futbol sorulmuştur. */
export const macHaberi = (h, takim, sorgu) => iceren(h.baslik.replace(/t[uü]rkiye (?:kupas|s[uü]per|sigorta)/giu, " "), takim) && MAC_BASLIGI.test(h.baslik) && !ONCEKI.test(h.baslik) && (BRANS.test(sorgu) || !BRANS.test(`${h.baslik} ${h.ozet}`));
/** Sözdeki skor, küçük sayı başta ("7-0" ile "0-7" aynı maçtır); skor yoksa "". */
function skoru(x, sorgu) {
  const s = x.match(SKOR)?.slice(1).map(Number).sort((a, b) => a - b);
  return s && (BRANS.test(sorgu) || s[1] < 20) ? s.join("-") : "";
}
/** Haber sayfasının satırlarından maçın bittiğini ve skorunu yazanlar. */
export const sonucSatirlari = (satirlar, takim, sorgu) => satirlar.filter((x) => x.length < 600 && BITTI.test(x) && !ARA.test(x) && skoru(x, sorgu) && takim.some((t) => kucuk(x).includes(t.slice(0, 6))));
/** Adaylardan ({ ts, haber, metin }) en yeni maçın cümleleri: son iki günün haberlerinde en çok haberin yazdığı skor tutar, başka maçın skoru geçen cümle elenir. */
export function sonucSec(adaylar, sorgu) {
  const l = adaylar.map((a) => ({ ...a, skor: skoru(a.metin, sorgu) })).filter((a) => a.skor), enYeni = Math.max(0, ...l.map((a) => a.ts)), yeni = l.filter((a) => enYeni - a.ts <= 2 * 86400000);
  const oy = (skor) => new Set(yeni.filter((a) => a.skor === skor).map((a) => a.haber)).size;
  const [ilk] = [...yeni].sort((a, b) => oy(b.skor) - oy(a.skor) || b.ts - a.ts);
  return ilk ? { ts: Math.min(...yeni.filter((a) => a.skor === ilk.skor).map((a) => a.ts)), satirlar: [...new Set(yeni.filter((a) => a.skor === ilk.skor).sort((a, b) => b.sayfa - a.sayfa).map((a) => a.metin.slice(0, 300)))].slice(0, 2) } : null;
}
