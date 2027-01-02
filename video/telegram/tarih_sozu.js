/**
 * "Yılbaşına kaç gün var", "ramazan ne zaman", "15 şubat hangi gün", "3 gün sonra ayın kaçı", "Japonya'da saat kaç": yanıtı takvimden kod kurar.
 * Küçük model gün sayarken yanılıyor, bugünün tarihini de bilmiyordu. Söz dar okunur: tarih çıkınca geriye yalnız sorunun sözleri kalmalı,
 * kalan tek söz ("15 şubatta video yap") varsa bu bir takvim sorusu değildir.
 */
import { ozelGunler } from "./gunler.js";
import { gun } from "./panel.js";
import { GUN_MS, sade, soz, yalniz } from "./soru_kalibi.js";
import { sayiYaz } from "./hesap_sozu.js";
import { tamZaman } from "./zaman_yaz.js";

const AY = ["ocak", "subat", "mart", "nisan", "mayis", "haziran", "temmuz", "agustos", "eylul", "ekim", "kasim", "aralik"];
const HAFTA = ["pazar", "pazartesi", "sali", "carsamba", "persembe", "cuma", "cumartesi"];
// Mert'in söyleyişi → gunler.js'deki günün kimliği
const OZEL = [["yilbasi", "yilbasi|yeni yil"], ["ramazan", "ramazan bayrami|seker bayrami"], ["kurban", "kurban bayrami|kurban"], ["sevgililer", "sevgililer gunu"], ["kadinlar", "kadinlar gunu"], ["anneler", "anneler gunu"], ["babalar", "babalar gunu"],
  ["ogretmen", "ogretmenler gunu"], ["cumhuriyet", "cumhuriyet bayrami"], ["zafer", "zafer bayrami"], ["cocuk", "cocuk bayrami"], ["genclik", "genclik bayrami"], ["kediler", "kediler gunu"], ["cadilar", "cadilar bayrami"], ["hidirellez", "hidirellez"]];
// Ramazan ayının ilk günü: Diyanet takvimi. Listesi biten yılda soru internete bırakılır.
const ORUC = ["2027-02-08", "2028-01-28"];
const EK = "(?:(?:n|y)?[aeiu]|[iu]n[ae]|[dt][ae]n| (?:[aeiu]|[iu]n[ae]|[ny]a|ye|[dt][ae]n))?", SAYI = { bir: 1, iki: 2, uc: 3, dort: 4, bes: 5, alti: 6, yedi: 7, sekiz: 8, dokuz: 9, on: 10 }, SAYISI = `\\d{1,3}|${Object.keys(SAYI).join("|")}`;
const KALA = "kac (?:gun|hafta|ay)|ne kadar", NE_GUN = "hangi gun(?:e|du|dur)?|(?:gunlerden|gunler) ne(?:ydi|dir)?|ne gun(?:u|uydu)|ayin kac(?:i|ina|inda|iydi|idir)|hangi tarih(?:te|e)?|tarihi? ne(?:ydi)?|kacinda", NE_ZAMAN = "ne zaman(?:di)?";
const SON = "beri|bu yana|var|kaldi|kalmis|kaliyo?r?|gecti|oldu|geliyo?r?|gelir|denk|dusuyo?r?|basliyo?r?|baslar|baslayacak|olacak|tam|daha|bu sene|bu yil|gunu|bayram(?:i|a)?|suraya|simdi";

const iki = (n) => String(n).padStart(2, "0"), gunYaz = (g) => tamZaman(Date.parse(`${g}T09:00:00Z`)).slice(0, -6);
const tarihi = (yil, ay, g) => `${yil}-${iki(ay)}-${iki(g)}`;
const fark = (a, b) => Math.round((Date.parse(a) - Date.parse(b)) / GUN_MS);

/** Sözdeki gün: { gun: "2027-02-15", ad, kalan: tarihi çıkarılmış söz }. */
function gunuBul(x, bugun, gecmis) {
  const yil = Number(bugun.slice(0, 4)), cikar = (m) => x.replace(m[0], " ").replace(/\s+/g, " ").trim(), ilerle = (n) => gun(Date.parse(`${bugun}T09:00:00Z`) + n * GUN_MS);
  let m = x.match(new RegExp(`(?:^| )(\\d{1,2}) (${AY.join("|")})(?: (\\d{4}))?${EK}(?= |$)`));
  if (m) {
    const ay = AY.indexOf(m[2]) + 1, n = Number(m[1]), son = new Date(Date.UTC(Number(m[3]) || yil, ay, 0)).getUTCDate();
    if (!n || n > (ay === 2 ? (m[3] ? son : 28) : son)) return null;
    const bu = tarihi(Number(m[3]) || yil, ay, n), g = m[3] ? bu : gecmis ? (bu <= bugun ? bu : tarihi(yil - 1, ay, n)) : bu >= bugun ? bu : tarihi(yil + 1, ay, n);
    return { gun: g, ad: "", kalan: cikar(m) };
  }
  if ((m = x.match(new RegExp(`(?:^| )ayin (\\d{1,2})${EK}(?: gunu)?(?= |$)`)))) {
    const n = Number(m[1]), ay = Number(bugun.slice(5, 7)) + (n < Number(bugun.slice(8)) ? 1 : 0), g = tarihi(yil + (ay > 12 ? 1 : 0), ((ay - 1) % 12) + 1, n);
    return n && n < 29 ? { gun: g, ad: "", kalan: cikar(m) } : null;
  }
  for (const [id, ad] of gecmis ? [] : OZEL) {
    if (!(m = x.match(new RegExp(`(?:^| )(?:${ad})${EK}(?= |$)`)))) continue;
    const o = ozelGunler(Date.parse(`${bugun}T09:00:00Z`)).find((g) => g.id === id);
    return o ? { gun: o.gun, ad: o.ad, kalan: cikar(m) } : null;
  }
  if (!gecmis && (m = x.match(/(?:^| )ramazan(?: ?a)?(?= |$)/))) {
    const g = ORUC.find((t) => t >= bugun), bayram = g && ozelGunler(Date.parse(`${g}T09:00:00Z`)).find((o) => o.id === "ramazan");
    return g ? { gun: g, ad: "Ramazan", kalan: cikar(m), ek: bayram && `Ramazan Bayramı ${gunYaz(bayram.gun)}.` } : null;
  }
  if (!gecmis && (m = x.match(/(?:^| )bayram(?: ?a)?(?= |$)/))) {
    const o = ozelGunler(Date.parse(`${bugun}T09:00:00Z`)).find((g) => ["ramazan", "kurban"].includes(g.id));
    return o ? { gun: o.gun, ad: o.ad, kalan: cikar(m) } : null;
  }
  if ((m = x.match(new RegExp(`(?:^| )(${SAYISI}) (gun|hafta) (sonra|once)(?:si|sinin|ki)?(?= |$)`)))) {
    const n = (SAYI[m[1]] || Number(m[1])) * (m[2] === "hafta" ? 7 : 1);
    return { gun: ilerle(m[3] === "once" ? -n : n), ad: "", kalan: cikar(m), yakin: true };
  }
  if ((m = x.match(/(?:^| )(yarin|dun|obur gun|evvelsi gun|onceki gun)(?= |$)/))) return { gun: ilerle({ yarin: 1, dun: -1, "evvelsi gun": -2, "onceki gun": -2 }[m[1]] ?? 2), ad: { yarin: "Yarın", dun: "Dün" }[m[1]] || "", kalan: cikar(m), yakin: true };
  if ((m = x.match(new RegExp(`(?:^| )(?:bu |(haftaya ))?(${[...HAFTA].sort((a, b) => b.length - a.length).join("|")})(?: gunu)?${EK}(?= |$)`)))) {
    const n = (HAFTA.indexOf(m[2]) - new Date(`${bugun}T09:00:00Z`).getUTCDay() + 7) % 7 || 7;
    return { gun: ilerle(n + (m[1] && n < 7 ? 7 : 0)), ad: "", kalan: cikar(m) };
  }
  return null;
}

/** "Ramazan 8 Şubat 2027 Pazartesi, 42 gün var." */
function takvim(x, bugun) {
  if (!soz(`${KALA}|${NE_GUN}|${NE_ZAMAN}`).test(x)) return "";
  const g = gunuBul(x, bugun, /(?:ydi|ydu|gundu|zamandi|gecti|beri|bu yana)(?: |$)/.test(x));
  if (!g?.gun || !soz(`${KALA}|${NE_GUN}|${NE_ZAMAN}`).test(g.kalan) || !yalniz(KALA, NE_GUN, NE_ZAMAN, SON).test(g.kalan) || (g.yakin && !soz(NE_GUN).test(g.kalan))) return "";
  const n = fark(g.gun, bugun), uzak = Math.abs(n), sure = /kac hafta/.test(g.kalan) && uzak > 6 ? `${Math.floor(uzak / 7)} hafta${uzak % 7 ? ` ${uzak % 7} gün` : ""}` : /kac ay/.test(g.kalan) && uzak > 29 ? `yaklaşık ${sayiYaz(Math.round((uzak / 30.44) * 10) / 10)} ay` : `${sayiYaz(uzak)} gün`;
  const kalir = g.yakin ? "" : n ? `, ${sure} ${n > 0 ? "var" : "geçti"}` : ", bugün";
  return [`${g.ad ? `${g.ad} ` : ""}${gunYaz(g.gun)}${kalir}.`, g.ek].filter(Boolean).join(" ");
}

// Yer → [adı, UTC farkı, yaz saati kuralı]. Saat dilimi tablosu (Intl) ilk çağrıda 30 ms işlemci yer, bir mesajın hakkı 10 ms'dir.
const YERLER = [
  ["japonya|tokyo", "Japonya", 9], ["(?:guney )?kore|seul", "Kore", 9], ["cin|pekin|sanghay", "Çin", 8], ["hindistan|delhi|mumbai", "Hindistan", 5.5], ["dubai|abu dabi", "Dubai", 4], ["azerbaycan|baku", "Azerbaycan", 4], ["rusya|moskova", "Moskova", 3],
  ["suudi arabistan|mekke|medine", "Mekke", 3], ["iran|tahran", "İran", 3.5], ["pakistan", "Pakistan", 5], ["kazakistan", "Kazakistan", 5], ["ozbekistan", "Özbekistan", 5], ["tayland|bangkok", "Tayland", 7],
  ["ingiltere|londra", "İngiltere", 0, "AB"], ["portekiz|lizbon", "Portekiz", 0, "AB"], ["almanya|berlin", "Almanya", 1, "AB"], ["fransa|paris", "Fransa", 1, "AB"], ["hollanda|amsterdam", "Hollanda", 1, "AB"], ["belcika|bruksel", "Belçika", 1, "AB"], ["avusturya|viyana", "Avusturya", 1, "AB"],
  ["isvicre|zurih|cenevre", "İsviçre", 1, "AB"], ["italya|roma|milano", "İtalya", 1, "AB"], ["ispanya|madrid|barselona", "İspanya", 1, "AB"], ["isvec|stokholm", "İsveç", 1, "AB"], ["norvec|oslo", "Norveç", 1, "AB"], ["danimarka|kopenhag", "Danimarka", 1, "AB"], ["polonya|varsova", "Polonya", 1, "AB"],
  ["yunanistan|atina", "Yunanistan", 2, "AB"], ["bulgaristan|sofya", "Bulgaristan", 2, "AB"], ["romanya|bukres", "Romanya", 2, "AB"], ["ukrayna|kiev", "Ukrayna", 2, "AB"], ["kibris|kktc|lefkosa", "Kıbrıs", 2, "AB"],
  ["new york|amerika|abd|florida|miami", "New York", -5, "ABD"], ["kanada|toronto", "Toronto", -5, "ABD"], ["sikago|chicago|teksas", "Şikago", -6, "ABD"], ["los angeles|kaliforniya|california|san francisco", "Los Angeles", -8, "ABD"], ["meksika", "Meksiko", -6],
  ["brezilya|sao paulo", "Sao Paulo", -3], ["arjantin", "Arjantin", -3], ["avustralya|sidney|sydney", "Sidney", 10, "AVU"],
];
/** Ayın n. pazarının günü; n 0 ise son pazar. */
const pazar = (yil, ay, n) => (n ? ((7 - new Date(Date.UTC(yil, ay - 1, 1)).getUTCDay()) % 7) + 1 + (n - 1) * 7 : ((son) => son.getUTCDate() - son.getUTCDay())(new Date(Date.UTC(yil, ay, 0))));
function yazSaati(kural, farki, simdi) {
  const yil = new Date(simdi).getUTCFullYear(), an = (ay, g, saat) => Date.UTC(yil, ay - 1, g, saat);
  if (kural === "AB") return simdi >= an(3, pazar(yil, 3, 0), 1) && simdi < an(10, pazar(yil, 10, 0), 1);
  if (kural === "ABD") return simdi >= an(3, pazar(yil, 3, 2), 2 - farki) && simdi < an(11, pazar(yil, 11, 1), 1 - farki);
  return simdi >= an(10, pazar(yil, 10, 1), -8) || simdi < an(4, pazar(yil, 4, 1), -8); // Sidney: güney yarım kürede yaz ekimde başlar
}
/** "Japonya: saat 19:00, bugün. Bizden 6 saat ileride." */
function dunyaSaati(x, simdi) {
  if (!/saat/.test(x)) return "";
  for (const [adlar, ad, temel, kural] of YERLER) {
    const m = x.match(new RegExp(`(?:^| )(?:${adlar})(?: ?(?:[dt][ae](?:ki)?|(?:y?la|y?le|ile)))?(?= |$)`));
    if (!m) continue;
    const kalan = x.replace(m[0], " ").replace(/\s+/g, " ").trim();
    if (!soz("saat(?:ler)? kac|saat fark(?:i|imiz)?|kac saat(?: fark)?").test(kalan) || !yalniz("saat(?:ler)? kac|saat fark(?:i|imiz)?|kac(?: saat)?(?: fark)?|ne kadar", "var|oldu|su anda|turkiye(?:yle|nin)?|bizimle|aramizda(?:ki)?|arasinda(?:ki)?|ile|ne").test(kalan)) return "";
    const utc = temel + (kural && yazSaati(kural, temel, simdi) ? 1 : 0), yerel = tamZaman(simdi + (utc - 3) * 3600000), f = utc - 3;
    return `${ad}: saat ${yerel.slice(-5)}${yerel.slice(0, -6) === tamZaman(simdi).slice(0, -6) ? "" : `, orada ${yerel.slice(0, -6)}`}. ${f ? `Bizden ${sayiYaz(Math.abs(f))} saat ${f > 0 ? "ileride" : "geride"}.` : "Saatimiz aynı."}`;
  }
  return "";
}

/** Takvim ya da dünya saati sorusunun yanıtı; değilse "". */
export function tarihCevabi(metin, simdi = Date.now()) {
  const x = String(metin).length > 70 ? "" : sade(metin);
  return x && /\d|gun|ne zaman|ne kadar|kac|saat|tarih/.test(x) ? dunyaSaati(x, simdi) || takvim(x, gun(simdi)) : "";
}
