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
// Her gün, her hafta, her ay ve "iki günde bir" yinelenir; "saatte bir", "günde 3 kez" gibisini Hatırlatıcı bilmez, onu söyler.
const HER = soz(`her ?g[uü]n|her(?= sabah| [oö][gğ]len?| ak[sş]am| gece)|(?<hafta>her(?: hafta(?! ?(?:son|i[cç]i))|(?= (?:${GUN_ADI}|hafta ?son${H}*)(?!${H}))))|(?<ay>her(?: ay(?![ıi]n)|(?= ay[ıi]n \\d))|ayda bir(?: kez| kere| defa)?)|g[uü]n a[sş][ıi]r[ıi]|(?:her )?(?<n>\\d{1,2}|iki|[uü][cç]|d[oö]rt|be[sş]|on) (?<birim>g[uü]n|hafta)[dt][ae] bir|g[uü]nde (?<kez>[1-5]|bir|iki|[uü][cç]|d[oö]rt|be[sş]) (?:kez|kere|defa|sefer|[oö][gğ][uü]n)|g[uü]nde(?= (?:\\d+|iki|[uü][cç]|yar[ıi]m) (?!kez|kere|defa|sefer|[oö][gğ][uü]n|g[uü]n))`), YINELENEN = soz(`her (?:\\d+ |iki |[uü][cç] )?(?:y[ıi]l|saat|dakika|dk)${H}*|(?:\\d+ |yar[ıi]m |bir |iki |[uü][cç] |be[sş] |on )?(?:dakika|dk|saat)(?:[dt][ae])? ?bir|s[uü]rekli|g[uü]nde (?:[6-9]|\\d\\d+|alt[ıi]|yedi|sekiz|dokuz|on) (?:kez|kere|defa|sefer)|haftada (?:[67]|alt[ıi]|yedi) (?:kez|kere|defa|sefer|g[uü]n)`), HER_URETIM = soz(`[uü]retim${H}*|video${H}*`), BASKA = soz(`[uü]retim hat[ıi]rlat${H}*|[oö]zel g[uü]n${H}*|sahne${H}*|hikaye${H}*|hik[aâ]ye${H}*|kahraman${H}*|konu(?:su)?|d[uü]n|ge[cç]en(?: (?:sefer|hafta|g[uü]n|ay)${H}*)?|ne|neydi|hangi|kimdi|neredeydi|der|dedi|diyor|s[oö]yler`), DEVAM = soz("(?:bi|bir) ?de|ayr[ıi]ca|sonra da|ard[ıi]ndan|ve");
const LISTE = /(?<![a-zA-ZÀ-ɏ])hat[ıi]rlatma(?:lar|n[ıi]|y[ıi]|m|s[ıi]z)?[a-zA-ZÀ-ɏ]*(?![a-zA-ZÀ-ɏ]).*(?:neler|ne var|hangi|g[oö]ster|listele|liste|sil|iptal|var m[ıi]|kald[ıi]r|a[cç])|(?:neyi|ne|neleri) hat[ıi]rlatacak/u;
const SAYI = { bir: 1, bi: 1, iki: 2, üç: 3, uc: 3, dört: 4, dort: 4, beş: 5, bes: 5, altı: 6, alti: 6, yedi: 7, sekiz: 8, dokuz: 9, on: 10, "on beş": 15, yirmi: 20, otuz: 30, kırk: 40, kirk: 40 }, ADET = `\\d{1,3}|on be[sş]|${Object.keys(SAYI).filter((k) => !k.includes(" ")).join("|")}`;
const SURE = soz(`(?:(?<yarim>yar[ıi]m) saat|(?<n>${ADET})(?<bucuk> bu[cç]uk)? (?<birim>dakika|dk|saat|g[uü]n|hafta))(?:(?: sonra(?:ya|s[ıi]na)?| i[cç]inde)|[ae]|ya)`), BIRIM = { d: DK, s: SAAT, g: GUN, h: 7 * GUN };
const AY = "ocak|[sş]ubat|mart|nisan|may[ıi]s|haziran|temmuz|a[gğ]ustos|eyl[uü]l|ekim|kas[ıi]m|aral[ıi]k", EK = "(?:['’ ]?(?:[dt][ae]|s?[ıiuü]nd[ae]|y?[ae]))";
const GUNU = soz(`(?<gun>bug[uü]n|yar[ıi]n|[oö]b[uü]r g[uü]n|ertesi g[uü]n|haftaya(?: (?:${GUN_ADI}))?|(?:bu |gelecek |[oö]n[uü]m[uü]zdeki )?(?:${GUN_ADI})(?: g[uü]n[uü])?|(?<sayi>\\d{1,2}) (?<ay>${AY})(?:['’]?[dt][ae])?|(?<ay2>${AY}|a[gğ]usto[sğ]|oca[gğ]|aral[ıi][gğ]|ay)[ıiuü]n (?<sayi2>\\d{1,2})(?:['’ ]?s?[ıiuü](?:nd[ae])?)?)`);
const VAKTI = "sabah|[oö][gğ]leden sonra|[oö][gğ]len?|ikindi|ak[sş]am|gece", RAKAM = Object.keys(SAYI).filter((k) => SAYI[k] <= 10 && k !== "bi").join("|");
// Saat ya "saat 7", "akşam 8" gibi başından ya da "9 da", "15:30", "7 buçukta" gibi sonundan belli olur; "2 videoyu" saat değildir.
const VAKIT = soz(`(?:bu )?(?<vakti>${VAKTI})(?:[ae]|y[ae]|leyin|[ıi]|ki| yar[ıi]s[ıi](?:nda)?)?`), SAATI = soz(`(?<on>saat |(?:${VAKTI}) (?:saat )?)?(?<s>\\d{1,2}|on bir|on iki|${RAKAM})(?:[:.](?<d>\\d{2}))?(?<bucuk> bu[cç]uk)?(?<ek>${EK})?`, "gu");
// "Sabah akşam", "9 da ve 21 de", "9, 15 ve 21 de": yan yana sayılan saatlerin her biri ayrı hatırlatmadır. Ekli ya da vakitli olmayan sayı ancak virgül ve "ve" ile bağlanınca saattir.
const RAKAMI = `(?:\\d{1,2}|on bir|on iki|${RAKAM})(?:[:.]\\d{2})?(?: bu[cç]uk)?`, VAKITLI = `(?:${VAKTI})(?:leyin)?(?: (?:saat )?${RAKAMI}${EK}?)?|(?:saat )?(?:${RAKAMI}${EK}|\\d{1,2}[:.]\\d{2})`;
const COK_SAAT = soz(`(?:(?:${VAKITLI})(?: ?, ?(?:ve )?| ve | bir? de | )|(?:saat )?${RAKAMI}(?: ?, ?| ve )){1,4}(?:${VAKITLI})`), SAAT_TEK = soz(`${VAKITLI}|(?:saat )?${RAKAMI}`, "gu"), SAAT_SAYISI = new RegExp(`(?<!${H})(?:${RAKAMI})(?=${EK}?(?!${H}))`, "u"), OGUN = /^ ?(?:yeme[gğ]|namaz|ezan|kahvalt|haber|ma[cç][ıi])/u;
// "Her pazartesi ve cuma", "hafta içi her gün", "haftada 3 kez": her gün ayrı hatırlatmadır, yineleniyorsa her hafta gelir.
const GUN_LISTE = soz(`(?<adlar>(?:(?:${GUN_ADI})(?: g[uü]n[uü])?(?: ?, ?| ve | )){1,6}(?:${GUN_ADI}))(?<hep> g[uü]nleri| g[uü]n[uü])?|(?<ic>hafta ?i[cç]i)(?:nde)?|(?<son>hafta ?son(?:u|lar[ıi]))(?:nda)?|haftada (?<hk>bir(?! g[uü]n)|(?:[1-5]|iki|[uü][cç]|d[oö]rt|be[sş])(?= (?:kez|kere|defa|sefer|g[uü]n)))(?: (?:kez|kere|defa|sefer|g[uü]n))?`);
const IS_GUNU = HAFTA.slice(1, 6), HAFTADA = [[], [1], [2, 5], [1, 3, 5], [1, 2, 4, 5], [1, 2, 3, 4, 5]];
const KEZ_SAATI = [[9], [9], [9, 20], [9, 14, 20], [9, 13, 17, 21], [9, 12, 15, 18, 21]]; // "günde 3 kez": saatini yazmadıysa güne yayılır, ekranda görünür
const VARSAYILAN = [[/^sabah/u, 9], [/^[oö][gğ]leden/u, 15], [/^[oö][gğ]le/u, 12], [/^ikindi/u, 16], [/^ak/u, 20], [/^gece/u, 23]], AYLAR = ["oca", "şub", "mar", "nis", "may", "haz", "tem", "ağu", "eyl", "eki", "kas", "ara"], duz = (x) => x.replace(/ş/gu, "s").replace(/ğ/gu, "g");
/** Bulunan söz yazıdan boşlukla silinir: harflerin yeri kaymaz, kalan Mert'in yazdığı büyük harfle okunur. */
const sil = (x, m) => (m ? x.slice(0, m.index) + " ".repeat(m[0].length) + x.slice(m.index + m[0].length) : x), kalani = (yazi, x) => ciftBosluk(yazi.split("").map((h, i) => (x[i] === " " ? " " : h)).join(""));

/** "her gün su iç" → { her: 1, metin: "su iç" }; her: kaç günde bir, ayda bir ise "ay"; kez: günde kaç kez. Yinelenmiyorsa her 0'dır. */
export function herAyir(metin) {
  const yazi = ciftBosluk(metin), x = kucuk(yazi), m = x.length === yazi.length && x.match(HER), q = m?.groups;
  if (!m) return { her: 0, metin: yazi, kalan: x };
  const kac = q.n ? Number(q.n) || SAYI[q.n] : /a[sş]/u.test(m[0]) ? 2 : 1, kalan = sil(x, m);
  return { her: q.ay ? "ay" : kac * (q.hafta || q.birim?.[0] === "h" ? 7 : 1), metin: kalani(yazi, kalan), kalan, ...(q.kez && { kez: Number(q.kez) || SAYI[q.kez] }) };
}
export const herYaz = (her) => (!her ? "" : her === "ay" ? "her ay" : her === 1 ? "her gün" : her === 7 ? "her hafta" : her % 7 ? `${her} günde bir` : `${her / 7} haftada bir`);
/** Yinelenenin şimdiden sonraki vakti. Bot bir süre durduysa kaçanlar atlanır; 31'i olmayan ayda ayın son günüdür (ilk: kurulduğu gün). */
export function sonrakiVakit(ts, her, simdi = Date.now(), ilk = new Date(ts + 3 * SAAT).getUTCDate()) {
  if (her !== "ay") return ts + Math.max(1, Math.ceil((simdi - ts + 1) / (her * GUN))) * her * GUN;
  const d = new Date(ts + 3 * SAAT);
  for (let i = 1; i < 60; i++) {
    const son = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + i + 1, 0)).getUTCDate(), an = Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + i, Math.min(ilk, son), d.getUTCHours(), d.getUTCMinutes()) - 3 * SAAT;
    if (an > simdi) return an;
  }
  return 0;
}

/** Yazıdaki vakit: { ts, metin, her, diger } ya da null; metin vakit çıkınca kalandır, diger aynı işin öteki saatleridir ("sabah akşam ilaç"). Gün, vakit ve saat ayrı ayrı bulunur, hesabı takvim.js yapar: "akşam 8" her yerde 20:00'dir. */
export function vakitSozu(metin, simdi = Date.now()) {
  const yazi = ciftBosluk(metin);
  if (kucuk(yazi).length !== yazi.length) return null;
  const ayri = herAyir(yazi), { kez } = ayri, gl = (ayri.kalan || "").match(GUN_LISTE), gq = gl?.groups;
  let { her, kalan: x = "" } = ayri, gunler = [];
  if (gl && !(gq.son && !her && !/lar/u.test(gq.son))) { // "hafta sonu evi temizlememi hatırlat" bir kezliktir: cumartesi
    gunler = gq.adlar ? gq.adlar.match(soz(GUN_ADI, "gu")) : gq.ic ? IS_GUNU : gq.son ? ["cumartesi", "pazar"] : HAFTADA[Number(gq.hk) || SAYI[gq.hk]].map((i) => HAFTA[i]);
    if (her || !gq.adlar || / g[uü]nleri/u.test(gq.hep || "")) her = 7;
    x = sil(x, gl);
  } else if (gl) x = `${x.slice(0, gl.index)}${"cumartesi".padEnd(gl[0].length)}${x.slice(gl.index + gl[0].length)}`;
  const s = x.match(SURE), gunSonra = s && /^[gh]/.test(s.groups.birim || "") && !s.groups.bucuk, bu = new Date(simdi + 3 * SAAT);
  if (s && !gunSonra) {
    const { yarim, n, bucuk, birim } = s.groups, ne = yarim ? 0.5 : (Number(n) || SAYI[n] || 0) + (bucuk ? 0.5 : 0);
    return ne ? { ts: Math.ceil((simdi + ne * (yarim ? SAAT : BIRIM[birim[0]])) / DK) * DK, metin: kalani(yazi, sil(x, s)) } : null;
  }
  const g = gunSonra ? null : x.match(GUNU);
  let kalan = sil(x, g || s), gunu = "";
  if (gunSonra) {
    const o = new Date(bu.getTime() + (Number(s.groups.n) || SAYI[s.groups.n] || 0) * BIRIM[s.groups.birim[0]]); // "iki gün sonra saat 5 te": gün hesaplanır, saat aşağıda aranır
    gunu = `${o.getUTCDate()} ${AY_ADI[o.getUTCMonth()]}`;
  } else if (g) {
    const sayi = g.groups.sayi || g.groups.sayi2;
    let ay = AYLAR.findIndex((a) => duz(g.groups.ay || g.groups.ay2 || "").startsWith(duz(a)));
    if (sayi && ay < 0) ay = (bu.getUTCMonth() + (Number(sayi) < bu.getUTCDate() ? 1 : 0)) % 12; // "ayın 20 sinde": bu ay geçtiyse gelecek ay
    gunu = sayi ? `${Number(sayi)} ${AY_ADI[ay]}` : g.groups.gun.replace(/^(?:bu|gelecek|[oö]n[uü]m[uü]zdeki) | g[uü]n[uü]$/gu, "").replace(/^ertesi g[uü]n$/u, "yarın").replace(/^haftaya$/u, `haftaya ${HAFTA[bu.getUTCDay()]}`);
  }
  const oku = (vakti, saat, dk) => (gunler.length ? gunler : [gunu]).map((g) => yayinOku(ciftBosluk(`${g} ${vakti} ${saat}:${dk} de yayınla`), simdi)), cok = kalan.match(COK_SAAT), ogeler = cok ? cok[0].match(SAAT_TEK) : [];
  const sonuc = (anlar, k) => {
    const [ts, ...diger] = [...new Set(anlar)].filter(Boolean).sort((a, b) => a - b);
    return ts ? { ts, metin: kalani(yazi, k), ...(her && { her }), ...(diger.length && { diger }) } : null;
  };
  // "Sabah akşam yemeğini hazırla" iki vakit değil, sabah yapılacak akşam yemeğidir.
  const sayilan = ogeler.length > 1 && !(ogeler.length === 2 && OGUN.test(kalan.slice(cok.index + cok[0].length)));
  if (sayilan || (kez && !kalan.match(VAKIT) && ![...kalan.matchAll(SAATI)].some(({ groups: q }) => q.on || q.d || q.ek))) {
    let onceki = "";
    const anlar = sayilan ? ogeler.flatMap((o) => {
      const sayi = o.match(SAAT_SAYISI)?.[0] || "", vakti = (onceki = o.match(VAKIT)?.groups.vakti || onceki), [sa, dk = / bu/u.test(sayi) ? "30" : "00"] = sayi.replace(/ bu[cç]uk$/u, "").split(/[:.]/);
      if (!sayi && !vakti) return []; // "altıda bire" saat değildir
      return oku(sayi ? vakti : "", sayi ? Number(sa) || SAYI[sa] || { "on bir": 11, "on iki": 12 }[sa] : VARSAYILAN.find(([r]) => r.test(vakti))[1], dk);
    }) : KEZ_SAATI[kez].flatMap((saat) => oku("", saat, "00"));
    return sonuc(anlar, sayilan ? sil(kalan, cok) : kalan);
  }
  const t = [...kalan.matchAll(SAATI)].find(({ groups: q }) => q.on || q.d || q.ek), v = kalan.match(VAKIT), vakti = v?.groups.vakti || "", q = t?.groups;
  if (!t && !gunu && !vakti && !her && !gunler.length) return null;
  const yarisi = / yar/u.test(v?.[0] || ""), saat = q ? Number(q.s) || SAYI[q.s] || { "on bir": 11, "on iki": 12 }[q.s] || 0 : yarisi ? 12 : VARSAYILAN.find(([r]) => r.test(vakti || "sabah"))[1];
  kalan = sil(sil(kalan, t), v);
  // Gün ve vakit yazılmamışsa en yakın gelecek saattir: 13:30'da "saat 8 de maç var" bu akşam 20:00'dir. "08:00" ve "her gün 8 de" sabahtır, "12 de" öğlendir.
  const yakin = q && !gunu && !gunler.length && !vakti && !her && saat > 0 && saat < 13 && !/^0/.test(q.s), gece0 = Date.UTC(bu.getUTCFullYear(), bu.getUTCMonth(), bu.getUTCDate()) - 3 * SAAT;
  return sonuc([yakin ? (saat === 12 ? [12, 36] : [0, 12, 24, 36]).map((e) => gece0 + ((saat % 12) + e) * SAAT + Number(q.d || (q.bucuk ? 30 : 0)) * DK).find((an) => an > simdi) : oku(t || yarisi ? vakti : "", saat, q?.d || (q?.bucuk ? "30" : "00"))].flat(), kalan);
}
/** "bakiyeye bakmamı" → "Bakiyeye bak", "toplantım olduğunu" → "Toplantım var", "kirayı" → "Kirayı unutma". */
function neyi(yazi) {
  const diye = /\sdiye$/u.test(yazi), x = ciftBosluk(yazi.replace(soz("bana|beni|bize|l[uü]tfen|kanka|abi|hadi|bi|bu|bunu|[sş]unu|onu|saat|kadar|diye|(?<!\\d )(?:da|de)|ama|ya|bot", "giu"), " ").replace(/^[\s,.;:'’-]+|[\s,.;:'’!-]+$/gu, ""));
  if (!x) return "";
  const y = /.m[ae](?:m|y|m[ıi]z)[ıi]$/u.test(x) ? x.replace(/m[ae](?:m|y|m[ıi]z)[ıi]$/u, "") : / oldu[gğ]unu$/u.test(x) ? x.replace(/ oldu[gğ]unu$/u, " var") : !diye && /[ıiuü]$/u.test(x) && !/ (?:var|yok)$/u.test(x) ? `${x} unutma` : x;
  return y[0].toLocaleUpperCase("tr") + y.slice(1);
}

// "Birinciyi sil yarın 9 da yüklememi hatırlat": emirden sonra yeni bir vakit başlıyor ve onun da işi varsa öndeki emir başka iştir. "Fırını kapat 30 dk sonra hatırlat" tek iştir.
const IKINCI = new RegExp(`(?<!${H})(?:sil|yap|yay[ıi]nla|y[uü]kle|ba[sş]lat|durdur|ekle|de[gğ]i[sş]tir|kapat|a[cç]|g[oö]nder|payla[sş]|[uü]ret|[cç]ek|koy|ta[sş][ıi]|iptal et|d[uü]zelt|g[oö]ster|s[oö]yle|al|at|ver|yaz) (?=(?:bug[uü]n|bu |yar[ıi]n|[oö]b[uü]r|haftaya|her|sabah|ak[sş]am|[oö][gğ]le|gece|saat|\\d|yar[ıi]m|iki|[uü][cç]|${GUN_ADI}))`, "u");
const ikinciIs = (x) => {
  const m = kucuk(x).match(IKINCI), son = m ? x.slice(m.index + m[0].length) : "", h = son && hatirlatma(son);
  return h && h.ts && h.metin ? son : x;
};
/** İki işli sözün ("…hatırlat bi de birinciyi sil") hatırlatma isteyen parçası; öteki işler asistanındır. */
const bagla = (x) => x.replace(/,/g, "\u0001").replace(/ ve /gi, " \u0002 "), coz = (x) => x.replace(/\u0001/g, ",").replace(/\u0002/g, "ve"); // "9 da ve 21 de" iki iş değildir, oradan bölünmez
export const hatirlatmaParcasi = (metin) => [COK_SAAT, GUN_LISTE].reduce((x, r) => x.replace(new RegExp(r.source, "giu"), bagla), /[a-zçğıöşü]/u.test(metin) ? String(metin) : kucuk(String(metin))).split(new RegExp(`${DEVAM.source}|[,.;\\n](?!\\d)`, "giu")).map((x) => ikinciIs(coz(x))).find((x) => EMIR.test(kucuk(x))) || "";

/** "Yarın 8 de beni uyandır" → "Yarın 8 de alarm kur". Yalnız Mert'in kendisi için: "adam köpeği uyandırır" hikâyedir. */
const UYANDIR = /(?<=^| )uyand[ıi]r(?:sana|sene|[ıi]r m[ıi]s[ıi]n)?(?= |$)/u;
function alarmla(metin) {
  const x = ciftBosluk(metin);
  if (x.length > 80 || !/(?:^| )(?:beni|bizi)(?= |$)/u.test(x) || !UYANDIR.test(x)) return metin;
  const soz = ciftBosluk(x.replace(/(?:^| )(?:beni|bizi)(?= |$)/u, " ").replace(UYANDIR, "alarm kur"));
  return /sabah|ak[sş]am|[oö][gğ]le|gece|ikindi|dakika|dk|saat sonra/iu.test(soz) ? soz : soz.replace(/(?:saat )?(?<!\d)(?:[4-9]|1[01])(?!\d)/iu, "sabah $&"); // uyanmak sabah işidir: "7 de uyandır" akşam 7 olmasın
}

/** { ekran: true } | { sik: true }: saatte bir gibi çok sık | { ts, metin, her, diger }: ts yoksa vakit, metin yoksa neyin hatırlatılacağı yazılmamıştır. Söz hatırlatma istemiyorsa null. */
export function hatirlatma(metin, simdi = Date.now()) {
  metin = alarmla(metin);
  let yazi = ciftBosluk(metin);
  if (!/[a-zçğıöşü]/u.test(yazi)) yazi = kucuk(yazi);
  const x = kucuk(yazi);
  if (!/hat[ıi]rlat|unutturma|akl[ıi]ma getir|alarm kur/u.test(x) || x.length !== yazi.length || x.split(" ").length > 24 || BASKA.test(x)) return null;
  if (LISTE.test(x)) return { ekran: true };
  const e = x.match(EMIR);
  if (e && YINELENEN.test(x)) return HER_URETIM.test(x) ? null : { sik: true };
  const ardi = e ? x.slice(e.index + e[0].length).trim() : "";
  if (!e || ardi.split(" ").length > 8 || DEVAM.test(ardi)) return null;
  const sade = kalani(yazi, sil(x, e)), v = vakitSozu(sade, simdi);
  if (v) return v.ts > simdi && !(v.her && HER_URETIM.test(x)) ? { ...v, metin: neyi(v.metin) } : null;
  // Vakitsiz söz ancak yapılacak bir iş söylüyorsa hatırlatmadır: "dün ne konuştuk hatırlat" bota sorulan sorudur.
  return /m[ae](?:m|y)[ıi]$|(?:^| )diye$| oldu[gğ]unu$/u.test(kucuk(sade)) || /unutturma/u.test(x) ? { ts: 0, metin: neyi(sade) } : null;
}

const kacSoz = (x) => ciftBosluk(x).split(" ").length;
/** Sözü Hatırlatıcı'nın komutuna çevirir; hatırlatma istemiyorsa "". "10 dakika sonra hatırlat" bir önceki sözü hatırlatır. */
export function hatirlatmaKomutu(metin, onceki = "", simdi = Date.now()) {
  metin = alarmla(metin);
  const h = hatirlatma(metin, simdi);
  if (!h) return ""; // her mesaj buradan geçer: aşağıdaki kalıplar yalnız hatırlatma istenince kurulur (ilk mesajda 12 ms işlemci yiyorlardı)
  const parca = hatirlatmaParcasi(metin), iki = (n) => String(n).padStart(2, "0");
  if ((h.ts && kacSoz(metin) - kacSoz(parca) > 1 && hatirlatma(parca, simdi)?.ts)) return ""; // "birinciyi yatay yap, yarın 8 de yüklememi hatırlat": iki iş, ikisini asistan yapar
  if (h.ekran || h.sik) return `/hatirlatici${h.sik ? " sik" : ""}`;
  const yaz = (ts) => { const t = new Date(ts + 3 * SAAT); return `${iki(t.getUTCDate())}.${iki(t.getUTCMonth() + 1)} ${iki(t.getUTCHours())}:${iki(t.getUTCMinutes())}`; }, ne = h.metin || (/alarm/iu.test(metin) ? "Alarm" : "") || (onceki && onceki.length <= 120 && !onceki.startsWith("/") ? ciftBosluk(onceki) : "Hatırlatmamı istediğin iş");
  return `/hatirlatici kur ${h.ts ? `${[h.ts, ...(h.diger || [])].map(yaz).join(", ")} ` : ""}${h.her ? `${herYaz(h.her)} ` : ""}${ne}`;
}
