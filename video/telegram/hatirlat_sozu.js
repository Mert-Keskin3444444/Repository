/**
 * "Yarın sabah 9'da bakiyeye bakmamı hatırlat": küçük model bunu her gün gelen üretim hatırlatması sanıp onu 9'a kuruyordu. Saati ve sözü kod okur,
 * hatırlatmayı botun kendi Hatırlatıcı özelliği (ozellik_hatirlatici.js) saklar ve vaktinde yazar. "Her gün 9'da üretimi hatırlat" asıl üretim hatırlatmasıdır, o yol eskisi gibi sürer.
 */
import { yayinOku } from "./takvim.js";

const H = "[a-zA-ZÀ-ɏ]", soz = (x, b = "u") => new RegExp(`(?<!${H})(?:${x})(?!${H})`, b), ciftBosluk = (x) => String(x).replace(/\s+/g, " ").trim(), kucuk = (x) => x.toLocaleLowerCase("tr");
const HAFTA = ["pazar", "pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi"], AY_ADI = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"];
const DK = 60000, SAAT = 60 * DK, GUN = 24 * SAAT;
// "Çocukluğumu hatırlatıyor", "ilacını hatırlatan robot" emir değildir: yalnız Mert'in bota söylediği biçimler.
const EMIR = soz("hat[ıi]rlat(?:sana|[ıi]ver(?:sene)?|[ıi]rsan|[ıi]r m[ıi]s[ıi]n|abil[ıi]r m[ıi]s[ıi]n|man laz[ıi]m|man[ıi] istiyorum)?|unutturma(?:sana)?|akl[ıi]ma getir|alarm kur(?:sana|ar m[ıi]s[ıi]n)?");
const GUN_ADI = "pazartesi|sal[ıi]|[cç]ar[sş]amba|per[sş]embe|cumartesi|cuma|pazar";
// Her gün ve her hafta yinelenir; "her ay", "günde 3 kez" gibisini Hatırlatıcı bilmez, asistana kalır.
const HER = soz(`her ?g[uü]n|her(?= sabah| [oö][gğ]len?| ak[sş]am| gece)|(?<hafta>her(?: hafta|(?= (?:${GUN_ADI})(?!${H}))))`), YINELENEN = soz(`her (?:ay|y[ıi]l|saat|dakika)${H}*|her \\d+|s[uü]rekli|g[uü]nde \\d+|haftada \\d+`), HER_URETIM = soz(`[uü]retim${H}*|video${H}*`), BASKA = soz(`[uü]retim hat[ıi]rlat${H}*|[oö]zel g[uü]n${H}*|sahne${H}*|hikaye${H}*|hik[aâ]ye${H}*|kahraman${H}*|konu(?:su)?|d[uü]n|ge[cç]en(?: (?:sefer|hafta|g[uü]n|ay)${H}*)?|ne|neydi|hangi|kimdi|neredeydi|der|dedi|diyor|s[oö]yler`), DEVAM = soz("(?:bi|bir) ?de|ayr[ıi]ca|sonra da|ard[ıi]ndan|ve");
const LISTE = /(?<![a-zA-ZÀ-ɏ])hat[ıi]rlatma(?:lar|n[ıi]|y[ıi]|m|s[ıi]z)?[a-zA-ZÀ-ɏ]*(?![a-zA-ZÀ-ɏ]).*(?:neler|ne var|hangi|g[oö]ster|listele|liste|sil|iptal|var m[ıi]|kald[ıi]r|a[cç])|(?:neyi|ne|neleri) hat[ıi]rlatacak/u;
const SAYI = { bir: 1, bi: 1, iki: 2, üç: 3, uc: 3, dört: 4, dort: 4, beş: 5, bes: 5, altı: 6, alti: 6, yedi: 7, sekiz: 8, dokuz: 9, on: 10, "on beş": 15, yirmi: 20, otuz: 30, kırk: 40, kirk: 40 }, ADET = `\\d{1,3}|on be[sş]|${Object.keys(SAYI).filter((k) => !k.includes(" ")).join("|")}`;
const SURE = soz(`(?:(?<yarim>yar[ıi]m) saat|(?<n>${ADET})(?<bucuk> bu[cç]uk)? (?<birim>dakika|dk|saat|g[uü]n|hafta))(?:(?: sonra(?:ya|s[ıi]na)?| i[cç]inde)|[ae]|ya)`), BIRIM = { d: DK, s: SAAT, g: GUN, h: 7 * GUN };
const AY = "ocak|[sş]ubat|mart|nisan|may[ıi]s|haziran|temmuz|a[gğ]ustos|eyl[uü]l|ekim|kas[ıi]m|aral[ıi]k", EK = "(?:['’ ]?(?:[dt][ae]|s?[ıiuü]nd[ae]|y?[ae]))";
const GUNU = soz(`(?<gun>bug[uü]n|yar[ıi]n|[oö]b[uü]r g[uü]n|ertesi g[uü]n|haftaya(?: (?:${GUN_ADI}))?|(?:bu |gelecek |[oö]n[uü]m[uü]zdeki )?(?:${GUN_ADI})(?: g[uü]n[uü])?|(?<sayi>\\d{1,2}) (?<ay>${AY})(?:['’]?[dt][ae])?|(?<ay2>${AY}|a[gğ]usto[sğ]|oca[gğ]|aral[ıi][gğ]|ay)[ıiuü]n (?<sayi2>\\d{1,2})(?:['’ ]?s?[ıiuü](?:nd[ae])?)?)`);
const VAKTI = "sabah|[oö][gğ]leden sonra|[oö][gğ]len?|ikindi|ak[sş]am|gece", RAKAM = Object.keys(SAYI).filter((k) => SAYI[k] <= 10 && k !== "bi").join("|");
// Saat ya "saat 7", "akşam 8" gibi başından ya da "9 da", "15:30", "7 buçukta" gibi sonundan belli olur; "2 videoyu" saat değildir.
const VAKIT = soz(`(?:bu )?(?<vakti>${VAKTI})(?:[ae]|y[ae]|leyin|[ıi]|ki| yar[ıi]s[ıi](?:nda)?)?`), SAATI = soz(`(?<on>saat |(?:${VAKTI}) (?:saat )?)?(?<s>\\d{1,2}|on bir|on iki|${RAKAM})(?:[:.](?<d>\\d{2}))?(?<bucuk> bu[cç]uk)?(?<ek>${EK})?`, "gu");
const VARSAYILAN = [[/^sabah/u, 9], [/^[oö][gğ]leden/u, 15], [/^[oö][gğ]le/u, 12], [/^ikindi/u, 16], [/^ak/u, 20], [/^gece/u, 23]], AYLAR = ["oca", "şub", "mar", "nis", "may", "haz", "tem", "ağu", "eyl", "eki", "kas", "ara"], duz = (x) => x.replace(/ş/gu, "s").replace(/ğ/gu, "g");
/** Bulunan söz yazıdan boşlukla silinir: harflerin yeri kaymaz, kalan Mert'in yazdığı büyük harfle okunur. */
const sil = (x, m) => (m ? x.slice(0, m.index) + " ".repeat(m[0].length) + x.slice(m.index + m[0].length) : x), kalani = (yazi, x) => ciftBosluk(yazi.split("").map((h, i) => (x[i] === " " ? " " : h)).join(""));

/** Yazıdaki vakit: { ts, metin } ya da null; metin vakit çıkınca kalandır. Gün, vakit ve saat ayrı ayrı bulunur, hesabı takvim.js yapar: "akşam 8" her yerde 20:00'dir. */
export function vakitSozu(metin, simdi = Date.now()) {
  const yazi = ciftBosluk(metin), x = kucuk(yazi), s = x.length === yazi.length && x.match(SURE);
  if (x.length !== yazi.length) return null;
  if (s) {
    const { yarim, n, bucuk, birim } = s.groups, ne = yarim ? 0.5 : (Number(n) || SAYI[n] || 0) + (bucuk ? 0.5 : 0);
    return ne ? { ts: Math.ceil((simdi + ne * (yarim ? SAAT : BIRIM[birim[0]])) / DK) * DK, metin: kalani(yazi, sil(x, s)) } : null;
  }
  const h = x.match(HER), her = h ? { her: h.groups.hafta ? 7 : 1 } : {}, herSiz = sil(x, h), g = herSiz.match(GUNU);
  let kalan = sil(herSiz, g), gunu = "";
  if (g) {
    const sayi = g.groups.sayi || g.groups.sayi2, bu = new Date(simdi + 3 * SAAT);
    let ay = AYLAR.findIndex((a) => duz(g.groups.ay || g.groups.ay2 || "").startsWith(duz(a)));
    if (sayi && ay < 0) ay = (bu.getUTCMonth() + (Number(sayi) < bu.getUTCDate() ? 1 : 0)) % 12; // "ayın 20 sinde": bu ay geçtiyse gelecek ay
    gunu = sayi ? `${Number(sayi)} ${AY_ADI[ay]}` : g.groups.gun.replace(/^(?:bu|gelecek|[oö]n[uü]m[uü]zdeki) | g[uü]n[uü]$/gu, "").replace(/^ertesi g[uü]n$/u, "yarın").replace(/^haftaya$/u, `haftaya ${HAFTA[bu.getUTCDay()]}`);
  }
  const t = [...kalan.matchAll(SAATI)].find(({ groups: q }) => q.on || q.d || q.ek), v = kalan.match(VAKIT), vakti = v?.groups.vakti || "", q = t?.groups;
  if (!t && !gunu && !vakti) return null;
  const yarisi = / yar/u.test(v?.[0] || ""), saat = q ? Number(q.s) || SAYI[q.s] || { "on bir": 11, "on iki": 12 }[q.s] || 0 : yarisi ? 12 : VARSAYILAN.find(([r]) => r.test(vakti || "sabah"))[1];
  kalan = sil(sil(kalan, t), v);
  const ts = yayinOku(ciftBosluk(`${gunu} ${t || yarisi ? vakti : ""} ${saat}:${q?.d || (q?.bucuk ? "30" : "00")} de yayınla`), simdi);
  return ts ? { ts, metin: kalani(yazi, kalan), ...her } : null;
}
/** "bakiyeye bakmamı" → "Bakiyeye bak", "toplantım olduğunu" → "Toplantım var", "kirayı" → "Kirayı unutma". */
function neyi(yazi) {
  const diye = /\sdiye$/u.test(yazi), x = ciftBosluk(yazi.replace(soz("bana|beni|bize|l[uü]tfen|kanka|abi|hadi|bi|bu|bunu|[sş]unu|onu|saat|kadar|diye|da|de|ama|ya|bot", "giu"), " ").replace(/^[\s,.;:'’-]+|[\s,.;:'’!-]+$/gu, ""));
  if (!x) return "";
  const y = /.m[ae](?:m|y|m[ıi]z)[ıi]$/u.test(x) ? x.replace(/m[ae](?:m|y|m[ıi]z)[ıi]$/u, "") : / oldu[gğ]unu$/u.test(x) ? x.replace(/ oldu[gğ]unu$/u, " var") : !diye && /[ıiuü]$/u.test(x) && !/ (?:var|yok)$/u.test(x) ? `${x} unutma` : x;
  return y[0].toLocaleUpperCase("tr") + y.slice(1);
}

/** İki işli sözün ("…hatırlat bi de birinciyi sil") hatırlatma isteyen parçası; öteki işler asistanındır. */
export const hatirlatmaParcasi = (metin) => String(metin).split(new RegExp(`${DEVAM.source}|[,.;\\n](?!\\d)`, "giu")).find((x) => EMIR.test(kucuk(x))) || "";

/** { ekran: true } | { ts, metin }: ts yoksa vakit, metin yoksa neyin hatırlatılacağı yazılmamıştır. Söz hatırlatma istemiyorsa null. */
export function hatirlatma(metin, simdi = Date.now()) {
  let yazi = ciftBosluk(metin);
  if (!/[a-zçğıöşü]/u.test(yazi)) yazi = kucuk(yazi);
  const x = kucuk(yazi);
  if (!/hat[ıi]rlat|unutturma|akl[ıi]ma getir|alarm kur/u.test(x) || x.length !== yazi.length || x.split(" ").length > 24 || BASKA.test(x) || YINELENEN.test(x)) return null;
  if (LISTE.test(x)) return { ekran: true };
  const e = x.match(EMIR);
  const ardi = e ? x.slice(e.index + e[0].length).trim() : "";
  if (!e || ardi.split(" ").length > 8 || DEVAM.test(ardi)) return null;
  const sade = kalani(yazi, sil(x, e)), v = vakitSozu(sade, simdi);
  if (v) return v.ts > simdi && !(v.her && HER_URETIM.test(x)) ? { ...v, metin: neyi(v.metin) } : null;
  // Vakitsiz söz ancak yapılacak bir iş söylüyorsa hatırlatmadır: "dün ne konuştuk hatırlat" bota sorulan sorudur.
  if (HER.test(x)) return null;
  return /m[ae](?:m|y)[ıi]$|(?:^| )diye$| oldu[gğ]unu$/u.test(kucuk(sade)) || /unutturma/u.test(x) ? { ts: 0, metin: neyi(sade) } : null;
}

const kacSoz = (x) => ciftBosluk(x).split(" ").length;
/** Sözü Hatırlatıcı'nın komutuna çevirir; hatırlatma istemiyorsa "". "10 dakika sonra hatırlat" bir önceki sözü hatırlatır. */
export function hatirlatmaKomutu(metin, onceki = "", simdi = Date.now()) {
  const h = hatirlatma(metin, simdi), parca = hatirlatmaParcasi(metin), iki = (n) => String(n).padStart(2, "0");
  if (!h || (h.ts && kacSoz(metin) - kacSoz(parca) > 1 && hatirlatma(parca, simdi)?.ts)) return ""; // "birinciyi yatay yap, yarın 8 de yüklememi hatırlat": iki iş, ikisini asistan yapar
  if (h.ekran) return "/hatirlatici";
  const t = new Date(h.ts + 3 * SAAT), ne = h.metin || (/alarm/iu.test(metin) ? "Alarm" : "") || (onceki && onceki.length <= 120 && !onceki.startsWith("/") ? ciftBosluk(onceki) : "Hatırlatmamı istediğin iş");
  return `/hatirlatici kur ${h.ts ? `${iki(t.getUTCDate())}.${iki(t.getUTCMonth() + 1)} ${iki(t.getUTCHours())}:${iki(t.getUTCMinutes())} ` : ""}${h.her ? `her ${h.her > 1 ? "hafta" : "gün"} ` : ""}${ne}`;
}
