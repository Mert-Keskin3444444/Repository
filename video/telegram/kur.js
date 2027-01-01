/**
 * Lira soruları: "10 dolar kaç lira", "dolar kaç", "bakiyem kaç lira eder", "bir video kaç lira". Botun bütün tutarları dolardır, Mert ise liradan düşünür;
 * model kuru bilmediği için "Bilmiyorum" ya da videonun dolar hesabını yazıyordu. Kur Avrupa Merkez Bankası'nın günlük kurudur (frankfurter.dev, ücretsiz, anahtarsız).
 */
const ADRES = "https://api.frankfurter.dev/v1/latest?base=USD&symbols=TRY,EUR", KAYIT = "kur", TAZE_MS = 6 * 3600000, BEKLEME_MS = 4000;
let bellek = null; // { ts, gun, TRY, EUR }

const birSayi = (n) => typeof n === "number" && n > 0 && Number.isFinite(n);
/** Günün kuru: { gun, TRY, EUR }, 1 dolar karşılığı. Ağ susarsa son kayıt (günü yazılır), o da yoksa null. */
export async function kurOku(env, simdi = Date.now()) {
  if (bellek && simdi - bellek.ts < TAZE_MS) return bellek;
  const eski = bellek || (await env.CHAT_MEMORY?.get(KAYIT, "json").catch(() => null));
  if (eski && simdi - eski.ts < TAZE_MS) return (bellek = eski);
  try {
    if (env.DIS_ISTEK) env.DIS_ISTEK.n++;
    const d = await (await fetch(ADRES, { signal: AbortSignal.timeout(BEKLEME_MS) })).json();
    if (!birSayi(d?.rates?.TRY) || !birSayi(d.rates.EUR) || !/^\d{4}-\d\d-\d\d$/.test(d.date)) return eski;
    bellek = { ts: simdi, gun: d.date, TRY: d.rates.TRY, EUR: d.rates.EUR };
    await env.CHAT_MEMORY?.put(KAYIT, JSON.stringify(bellek), { expirationTtl: 14 * 86400 }).catch(() => {});
    return bellek;
  } catch {
    return eski;
  }
}
/** Yalnız denemeler için. */
export const kurUnut = () => (bellek = null);

const SAYI = /\d+(?:[.,]\d+)*/, KAT = { yuz: 100, bin: 1000, milyon: 1e6 };
/** "1.500" bin beş yüz, "4.39" ve "4,39" dört virgül otuz dokuzdur. */
function sayiOku(s) {
  const t = /^\d{1,3}(?:\.\d{3})+(?:,\d+)?$/.test(s) ? s.replace(/\./g, "").replace(",", ".") : /^\d{1,3}(?:,\d{3})+(?:\.\d+)?$/.test(s) ? s.replace(/,/g, "") : s.replace(",", ".");
  return Number(t);
}
const LIRA = "(?:turk )?lira(?:si|ya|dir|nin)?|tl(?:ye|si|dir)?|try", DOLAR = "dolar(?:i|in|im|a|lik)?|usd", EURO = "euro(?:yu|nun|ya|luk)?|avro(?:nun)?|eur";
const EDER = "(?: (?:eder|ediyo|ediyor|yapar|yapiyo|yapiyor|tutar|tutuyo|tutuyor|olur|oluyo|oluyor|geliyo|geliyor|gelir|oldu|olmus|su an|simdi|bugun|acaba|peki|ya|abi|kanka|knk))*";
const ONCE = "(?:(?:peki|ya|abi|kanka|knk|acaba|simdi|su an|bugun|bizim|benim|toplam) )*";
const NEKADAR = "(?:kac(?: para)?|ne kadar|kac (?:LIRA)|(?:LIRA) olarak (?:kac|ne kadar))".replaceAll("LIRA", LIRA), KACLIRA = `(?:kac (?:${LIRA})|(?:${LIRA}) olarak (?:kac|ne kadar))`;
const kalip = (x) => new RegExp(`^${ONCE}${x}${EDER}$`, "u");
/** Kalıplar ilk para sözünde kurulur: bot açılırken iş yapılmaz (soz_defteri.js, açılış sınırı). */
const PARA_SOZU = /dolar|euro|avro|l[iİ]ra|usd|eur|(?<![a-zA-ZÀ-ɏ])(?:tl|try)|[$€₺]/iu;
let kalipKaydi;
const kaliplar = () => (kalipKaydi ??= (() => {
  const KURU = kalip(`(?:bir )?(${DOLAR}|${EURO})(?: kuru| fiyati)? (?:${NEKADAR}|ne|ne durumda|ne oldu|nerede)`);
  const CEVIR = kalip(`n (${DOLAR}|${EURO}|${LIRA}) (?:kac|ne kadar) ?(${DOLAR}|${EURO}|${LIRA})?`);
  const BIZIM = [
    ["bakiye", kalip(`(?:bakiye(?:m|miz)?|param(?:iz)?|kalan para(?:m|miz)?|runpodda(?:ki)? para(?:m|miz)?) ${KACLIRA}`)], ["bakiye", kalip("kac (?:lira(?:m|miz)|tl(?:m|miz)) (?:var|kaldi|kalmis)")],
    ["video", kalip(`(?:(?:bir|1|tek|her) )?video(?:nun|muz)?(?: basi(?:na)?| maliyeti| tutari)? ${KACLIRA}(?: (?:mal|patliyo|patliyor))?`)],
    ["kuyruk", kalip(`(?:kuyruk(?:takiler|taki videolar)?|siradakiler|siradaki videolar) ${KACLIRA}`)],
  ];
  return { KURU, CEVIR, BIZIM };
})());
const birim = (s) => (!s ? "" : new RegExp(`^(?:${LIRA})$`, "u").test(s) ? "TRY" : new RegExp(`^(?:${EURO})$`, "u").test(s) ? "EUR" : "USD");

/** Lira sorusu: { ne: "cevir", tutar, kaynak, hedef } ya da { ne: "bakiye" | "video" | "kuyruk" }; değilse null. sade: gun_sorusu.js'in sadeleştirmesi. */
export function kurSorusu(metin, sade) {
  if (!PARA_SOZU.test(metin)) return null;
  const { KURU, CEVIR, BIZIM } = kaliplar();
  let tutar = 1;
  const yazi = String(metin).toLocaleLowerCase("tr").replace(/([$€₺])\s*(\d+(?:[.,]\d+)*)/g, "$2 $1").replace(/\$/g, " dolar ").replace(/€/g, " euro ").replace(/₺/g, " lira ").replace(/\?/g, " ");
  const rakam = yazi.match(SAYI)?.[0];
  let x = sade(rakam ? yazi.replace(SAYI, " qqq ") : yazi);
  if (x.length > 70) return null;
  if (rakam) tutar = sayiOku(rakam);
  x = x.replace(rakam ? /qqq((?: (?:yuz|bin|milyon))*)/ : /(?:^|(?<= ))((?:(?:yuz|bin|milyon)(?: |$))+)(?=dolar|euro|avro|lira|tl|usd)/, (_, k) => {
    for (const s of k.trim().split(" ").filter(Boolean)) tutar *= KAT[s];
    return rakam ? "n" : "n ";
  });
  const bizim = !/(?:^| )n(?: |$)/.test(x) && BIZIM.find(([, d]) => d.test(x));
  if (bizim) return { ne: bizim[0] };
  const kuru = x.match(KURU);
  if (kuru) return { ne: "cevir", tutar: 1, kaynak: birim(kuru[1]), hedef: "TRY" };
  const m = x.match(CEVIR), kaynak = birim(m?.[1]), hedef = birim(m?.[2]) || (kaynak === "TRY" ? "USD" : "TRY");
  return m && kaynak !== hedef && tutar > 0 && tutar < 1e12 ? { ne: "cevir", tutar, kaynak, hedef } : null;
}

const AD = { TRY: "lira", USD: "dolar", EUR: "euro" };
const yaz = (n) => n.toLocaleString("tr-TR", n < 100 && !Number.isInteger(n) ? { minimumFractionDigits: 2, maximumFractionDigits: 2 } : { maximumFractionDigits: 0 });
const gunu = (k) => `${k.gun.slice(8)}.${k.gun.slice(5, 7)}`;
export const KUR_YOK = "Güncel kuru şu an okuyamadım, lira karşılığını yazamıyorum.";

/** Cümledeki dolar tutarlarının yanına lirası yazılır; kur yoksa bu söylenir. */
export function liraEkle(satirlar, kur) {
  if (!kur) return [...satirlar, KUR_YOK];
  return [...satirlar.map((s) => s && String(s).replace(/\$(\d+(?:\.\d+)?)/g, (m, n) => (Number(n) ? `${m} (yaklaşık ${yaz(Number(n) * kur.TRY < 10 ? Number(n) * kur.TRY : Math.round(Number(n) * kur.TRY))} lira)` : m))), `Kur ${gunu(kur)} günü 1 dolar = ${yaz(kur.TRY)} lira.`];
}

/** Yanıtın cümleleri. v: asistan.js hesapVerisi { bakiye, usd, kuyruk }. */
export function kurCevabi(soru, kur, { bakiye = 0, usd, kuyruk, acik } = {}) {
  const dolar = (n) => `$${Number(n).toFixed(2)}`;
  if (soru.ne === "bakiye") return bakiye || acik ? liraEkle([`RunPod bakiyen ${dolar(bakiye)}.`], kur) : ["RunPod bakiyeni şu an okuyamadım."]; // okunamayan bakiye sıfır değildir
  if (soru.ne === "video") return usd ? liraEkle([`Son videoların ortalamasıyla bir video ${dolar(usd)} tutuyor.`], kur) : ["Daha maliyeti kayıtlı video yok."];
  if (soru.ne === "kuyruk") return kuyruk?.adet ? liraEkle([`Kuyruktaki ${kuyruk.adet} video toplam ${dolar(kuyruk.usd)} tutar.`], kur) : ["Kuyrukta bekleyen iş yok."];
  if (!kur) return [KUR_YOK];
  const birDolar = { USD: 1, TRY: kur.TRY, EUR: kur.EUR }, sonuc = (soru.tutar / birDolar[soru.kaynak]) * birDolar[soru.hedef], [bir, kac] = soru.kaynak === "TRY" ? [soru.hedef, "TRY"] : [soru.kaynak, soru.hedef];
  const kuru = `Avrupa Merkez Bankası'nın ${gunu(kur)} kuru`;
  if (soru.tutar === 1 && soru.hedef === "TRY") return [`1 ${AD[soru.kaynak]} ${yaz(sonuc)} lira (${kuru}).`];
  return [`${yaz(soru.tutar)} ${AD[soru.kaynak]} yaklaşık ${yaz(sonuc)} ${AD[soru.hedef]} eder.`, `1 ${AD[bir]} = ${yaz(birDolar[kac] / birDolar[bir])} ${AD[kac]}, ${kuru}.`];
}
