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

/** Hesabın yanıtı; söz bir hesap sorusu değilse "". */
export function hesapCevabi(metin) {
  const ham = String(metin);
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
