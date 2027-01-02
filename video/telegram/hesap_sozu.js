/**
 * "250 nin yüzde 18i kaç", "45 çarpı 12", "1000 liraya yüzde 20 indirim": hesabı kod yapar. Küçük model basit çarpmada bile yanılabiliyor, doğru bulsa da lafı uzatıyordu.
 * Söz dar okunur: dolgu sözler çıkınca geriye yalnız sayı ve işlem kalmalıdır. Artan tek söz ("2 video", "çay") varsa bu bir hesap sorusu değildir.
 */
const KAT = { bin: 1e3, milyon: 1e6, milyar: 1e9 }, H = "[a-zA-ZÀ-ɏ]";
// "3 bin 500" → 3500, "5 milyonun" → 5000000, "bin liranın" → 1000
const KATLI = new RegExp(`(?<!${H})(?:(\\d+(?:\\.\\d+)?) ?)?(bin|milyon|milyar)(?: (\\d{1,3})(?![\\d.%]))?(?=$|[^a-zA-ZÀ-ɏ]|[ae](?!${H})|[ıiuü]n(?!${H}))`, "gu");
const DOLGU = new RegExp(`(?<!${H})(?:ka[cç]t?[ıi]?r?|ka[cç] (?:eder|yapar|tutar|olur|kal[ıi]r)|ne (?:eder|yapar|kadar|olur)|eder(?: mi)?|yapar|olur|kal[ıi]r|tutar|hesapla(?:sana|r m[ıi]s[ıi]n)?|sonu[cç](?:u)?|toplam[ıi]?|bana|bi|bir|[sş]unu|kanka|abi|acaba|peki|ya|lan|hadi|s[oö]yle(?:sene)?|nedir|ne|i[sş]lem(?:i|inin)?|gelirse|yap[ıi]l[ıi]rsa|olursa|gelince|yap[ıi]nca|var(?:sa)?)(?!${H})`, "gu");
const SORDU = new RegExp(`(?<!${H})(?:ka[cç]|ne (?:eder|yapar|kadar|olur)|hesapla|sonu[cç]|nedir|eder)|[=?]\\s*$`, "u");
const SOZLE = [[/(?:ile|ve) ([-\d.]+) ?(?:n[ıi]n )?(?:[cç]arp[ıi]m[ıi]|[cç]arp)/u, "* $1"], [/(?:[cç]arp[ıi]|kere|kez|defa|×)/u, "*"], [/(?:b[oö]l[uü]|÷)/u, "/"], [/art[ıi]/u, "+"], [/eksi|[cç][ıi]kar(?:t|sa)?/u, "-"]].map(([r, y]) => [new RegExp(`(?<!${H})${r.source}(?!${H})`, "gu"), y]);
const SAYI = "(-?\\d+(?:\\.\\d+)?)", EK = "(?: ?['’]?(?:n?[ıiuü]n|[ys]?[ıiuüae]|s?[ıiuü]n[ae]|[dt][ae]n?))?", BIRIM = "(?: ?(tl|lira|dolar|euro|\\$|₺|€)(?:n[ıi]n|[ıiuü]n|y?[ae])?)?";
const tam = (x) => new RegExp(`^${x}$`, "u"), N = `${SAYI}${EK}${BIRIM}${EK}`, Y = `% ?${SAYI}${EK}`;
const US = tam(`${SAYI}${EK} (kare ?k[oö]k[uü]?|karesi|k[uü]p[uü]|yar[ıi]s[ıi]|[cç]eyre[gğ]i)`);
const YUZDESI = tam(`${N} ${Y}`), KACI = tam(`${N} ${N} %`), KACI_TERS = tam(`${N} % ${N}`), DEGISIM = tam(`${N} ${Y} ?(?:(zaml?[ıi]?|art[ıi][sş]|art[ıi]r|art[ıi]nca|artarsa|artsa|ekle(?:nirse|rsek)?|kdv(?: ekle)?|fazlas[ıi])|(indirim(?:li|le)?|iskonto|d[uü][sş](?:erse|se|[uü]nce|[uü]r)?|azal(?:[ıi]rsa|sa|t)|eksi[gğ]i|eksilt))`);

/** 1234567.891 → "1.234.567,89" */
export const sayiYaz = (n) => {
  const [t, k] = String(Math.round((Math.abs(n) + Number.EPSILON) * 100) / 100).split(".");
  return `${n < 0 ? "-" : ""}${t.replace(/\B(?=(\d{3})+(?!\d))/g, ".")}${k ? `,${k}` : ""}`;
};
/** Yalnız sayı, + - * / ve ayraç; kod çalıştırılmaz. Yazım bozuksa ya da sıfıra bölünüyorsa null. */
function islem(yazi) {
  const p = yazi.match(/\d+(?:\.\d+)?|[-+*/()]/g) || [];
  let i = 0;
  const tek = () => {
    const x = p[i++];
    if (x === "-") return -tek();
    if (x !== "(") return x === undefined || !/^\d/.test(x) ? NaN : Number(x);
    const s = topla();
    return p[i++] === ")" ? s : NaN;
  };
  const carp = () => {
    let s = tek();
    while (p[i] === "*" || p[i] === "/") s = p[i++] === "*" ? s * tek() : s / tek();
    return s;
  };
  const topla = () => {
    let s = carp();
    while (p[i] === "+" || p[i] === "-") s = p[i++] === "+" ? s + carp() : s - carp();
    return s;
  };
  const s = topla();
  return i === p.length && Number.isFinite(s) ? s : null;
}

// Ölçü birimleri: [söyleyişleri, tabana çarpanı, adı]. Bir soruda iki birim de aynı satırdan olmalı.
const BIRIMLER = [
  [["saniye|sn", 1, "saniye"], ["dakika|dk|dak", 60, "dakika"], ["saat", 3600, "saat"], ["gun", 86400, "gün"], ["hafta", 604800, "hafta"]],
  [["mm|milim(?:etre)?", 0.001, "milimetre"], ["cm|santim(?:etre)?", 0.01, "santim"], ["inc|inch", 0.0254, "inç"], ["feet|fit", 0.3048, "feet"], ["metre|m|mt", 1, "metre"], ["km|kilometre", 1000, "kilometre"], ["mil", 1609.344, "mil"]],
  [["gr|gram|g", 1, "gram"], ["kg|kilo(?:gram)?", 1000, "kilo"], ["ton", 1e6, "ton"]],
  [["kb", 1 / 1024, "KB"], ["mb|megabayt", 1, "MB"], ["gb|gigabayt|giga", 1024, "GB"], ["tb|terabayt|tera", 1048576, "TB"]],
];
const MIKTAR = { bir: 1, bi: 1, yarim: 0.5, bucuk: 1.5, iki: 2, uc: 3, dort: 4, bes: 5, on: 10 };
const MIKTARLA = new RegExp(`^(?:\\d|(?:${Object.keys(MIKTAR).join("|")}) )`);
/** "3 saat 20 dk kaç saniye" → "12.000 saniye eder.", "200 saniye kaç dakika" → "3 dakika 20 saniye eder." */
function birimCevabi(metin) {
  const x = metin.toLocaleLowerCase("tr").replace(/(\d)\.(?=\d{3}(?:\D|$))/gu, "$1").replace(/(\d),(?=\d)/gu, "$1.").replace(/[ıüğşöç]/gu, (h) => ({ ı: "i", ü: "u", ğ: "g", ş: "s", ö: "o", ç: "c" })[h]).replace(/['’?]/gu, " ").replace(/(\d)(?=[a-z])/g, "$1 ").replace(/\s+/g, " ").trim();
  if (!MIKTARLA.test(x)) return ""; // "kaç video çıktı" gibi sözde aşağıdaki kalıplar hiç kurulmasın
  for (const aile of BIRIMLER) {
    const birim = aile.map(([ad]) => ad).join("|"), bul = (ad) => aile.find(([r]) => new RegExp(`^(?:${r})$`).test(ad));
    const m = x.match(new RegExp(`^((?:(?:\\d+(?:\\.\\d+)?|${Object.keys(MIKTAR).join("|")}) (?:bucuk )?(?:${birim})(?:[dt][ae]|lik)? ?)+)(?:toplam )?kac (${birim})(?:dir|dur)?(?: (?:eder|ediyo?r?|yapar|yapiyo?r?|olur|oluyo?r?|var|tutar))?(?: (?:kanka|abi|ya|acaba))?$`));
    if (!m) continue;
    let toplam = 0;
    for (const [, n, yarim, ad] of m[1].matchAll(new RegExp(`(\\d+(?:\\.\\d+)?|[a-z]+) (bucuk )?(${birim})(?:[dt][ae]|lik)?(?= |$)`, "g"))) toplam += ((MIKTAR[n] ?? Number(n)) + (yarim ? 0.5 : 0)) * bul(ad)[1];
    const hedef = bul(m[2]), s = toplam / hedef[1];
    if (!(Math.round(s * 100) > 0)) return "";
    if (s < 1 || Number.isInteger(s) || aile !== BIRIMLER[0]) return `${sayiYaz(s)} ${hedef[2]} eder.`;
    const parcalar = []; // zaman küsuratla değil alt birimiyle söylenir
    for (const [, kat, ad] of aile.filter(([, k]) => k <= hedef[1]).reverse()) {
      const n = Math.floor(Math.round(toplam * 1000) / 1000 / kat);
      if (n) parcalar.push(`${sayiYaz(n)} ${ad}`);
      toplam -= n * kat;
    }
    return parcalar.length ? `${parcalar.join(" ")} eder.` : "";
  }
  return "";
}

/** Hesabın yanıtı; söz bir hesap sorusu değilse "". */
export function hesapCevabi(metin) {
  const ham = String(metin), birimli = ham.length < 80 && /ka[cç]/iu.test(ham) ? birimCevabi(ham) : "";
  if (birimli) return birimli;
  if (ham.length > 120 || !/\d/.test(ham)) return "";
  let x = ham.toLocaleLowerCase("tr").replace(/(\d)\.(?=\d{3}(?:\D|$))/gu, "$1").replace(/(\d),(?=\d)/gu, "$1.").replace(KATLI, (_, n, k, art) => String(Number(n || 1) * KAT[k] + Number(art || 0)));
  const sordu = SORDU.test(x), yuzdeKaci = /(?:y[uü]zde|%) ?ka[cç]/u.test(x);
  x = x.replace(/y[uü]zde ?ka[cç][ıi]?(?:d[ıi]r)?|% ?ka[cç][ıi]?/gu, " %").replace(/y[uü]zde ?(?=\d)/gu, "%").replace(DOLGU, " ").replace(/[=?!]|,(?= |$)/gu, " ").replace(/\s+/g, " ").trim();
  const birimi = (b) => (b ? (/[$₺€]/u.test(b) ? { $: " dolar", "₺": " lira", "€": " euro" }[b] : ` ${b === "tl" ? "lira" : b}`) : "");
  let m;
  if (yuzdeKaci) {
    const ters = x.match(KACI_TERS), [, a, , b] = x.match(KACI) || (ters && [0, ters[3], 0, ters[1]]) || []; // "80, 200 ün yüzde kaçı" ve "200 ün yüzde kaçı 80"
    return Number(b) ? `Yüzde ${sayiYaz((Number(a) / Number(b)) * 100)} eder.` : "";
  }
  if (sordu && (m = x.match(US))) {
    const n = Number(m[1]), sonuc = { kare: n ** 2, kup: n ** 3, kok: n < 0 ? NaN : Math.sqrt(n), yari: n / 2, ceyrek: n / 4 }[/k[oö]k/u.test(m[2]) ? "kok" : /^kare/.test(m[2]) ? "kare" : /^k[uü]p/u.test(m[2]) ? "kup" : /^yar/.test(m[2]) ? "yari" : "ceyrek"];
    return Number.isFinite(sonuc) ? `${sayiYaz(sonuc)} eder.` : "";
  }
  if ((m = x.match(DEGISIM))) {
    const n = Number(m[1]), fark = (n * Number(m[3])) / 100, b = birimi(m[2]);
    return `${sayiYaz(m[4] ? n + fark : n - fark)}${b} eder. ${m[4] ? "Artış" : "İndirim"} ${sayiYaz(fark)}${b}.`;
  }
  if ((m = x.match(YUZDESI))) return `${sayiYaz((Number(m[1]) * Number(m[3])) / 100)}${birimi(m[2])} eder.`;
  if (x.includes("%")) return "";
  let sozle = false;
  for (const [r, y] of SOZLE) x = x.replace(r, (...a) => ((sozle = true), y.replace("$1", a[1])));
  x = x.replace(/(\d) ?x ?(?=\d)/gu, "$1 * ").replace(/(\d)['’]?(?:y?[aeıiuü]|n?[ıiuü]n|[dt][ae]n)(?= )/gu, "$1");
  if (!/^[-\d.+*/() ]+$/.test(x) || !/\d[\d.]* ?\)*? ?[-+*/]/.test(x) || !(sozle || sordu) || /\d \d/.test(x)) return "";
  const s = islem(x);
  return s === null ? "" : `${sayiYaz(s)} eder.`;
}
