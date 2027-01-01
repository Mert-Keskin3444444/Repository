/**
 * Videoları kim izliyor: "hangi ülkeden izliyolar", "kaç yaşında bunlar izleyenler", "kadın mı erkek mi izliyo".
 * Cümleleri YouTube Analytics'in son 90 günlük raporundan kod yazar; rapor okunamazsa nedeni söylenir, sayı uydurulmaz.
 */
import { raporEksigi } from "./koc.js";
import { say } from "./panel.js";

const GUN_MS = 86400000, BEKLEME_MS = 5000, EN_COK = 4;
// "Videoyu nereden izlicem", "izlerim" Mert'in kendisidir; yalnız başkasının izlediğini söyleyen biçimler sayılır.
const IZLE = String.raw`(?<!\p{L})(?:izl[iı]yo(?:r(?:lar)?|lar)?(?:ki)?|izleyen\p{L}*|izleyici\p{L}*|izleni\p{L}*|izlenm\p{L}*|izledi(?:ler)?|izlemi[sş](?:ler)?|seyred[ie]\p{L}*|kitle\p{L}*|abone\p{L}*|bak[ıi]yor?lar|bak[ıi]yor?\s+millet|tut(?:tu|mu[sş]|uyo\p{L}*))(?!\p{L})`;
const IZLIYOR = new RegExp(IZLE, "u");
const EK = String.raw`(?:den|dan|de|da|ler\p{L}*)?`, ULKELER = "t[uü]rkiye|almanya|avrupa|amerika|azerbaycan|hollanda|fransa|ingiltere|rusya|arabistan";
const YER = new RegExp(String.raw`(?<!\p{L})(?:hangi\s+(?:[uü]lke|memleket|[sş]ehir|yer)${EK}|ner(?:e)?den|nerelerden|nereli(?:ler)?|(?:[uü]lke|[sş]ehir)\p{L}*\s+(?:g[oö]re|da[gğ][ıi]l[ıi]m\p{L}*|s[ıi]rala\p{L}*)|yurt\s*d[ıi][sş][ıi]\p{L}*|yabanc[ıi](?:lar\p{L}*|\s*m[ıi])|(?:${ULKELER})\p{L}*\s*(?:m[ıi]|izleyen\s+(?:var|[cç]ok)))(?!\p{L})`, "u");
const YAS = /(?<!\p{L})(?:(?:ka[cç]|hangi|ne)\s+ya[sş]\p{L}*|ya[sş](?:[ıi]|lar[ıi])?\s+(?:ka[cç]|ne)(?!\p{L})|izleyen\p{L}*\s+ya[sş]\p{L}*|ya[sş]\s*(?:gru[bp]|aral[ıi][gğk]|ortalama|da[gğ][ıi]l[ıi]m)\p{L}*|(?:[cç]ocuk|gen[cç]|ya[sş]l[ıi])\p{L}*\s*m[ıiuü](?!\p{L}))/u;
const CINS = /(?<!\p{L})(?:kad[ıi]n|bayan|bay|k[ıi]z|erkek)(?:lar|ler)?\s*m[ıi](?!\p{L})/u;
const KIM = new RegExp(String.raw`^(?:(?:peki|ya|bu|bizi|videolar\p{L}*|kanal\p{L}*)\s+)*kim(?:ler)?\s+(?:bizi\s+)?(?!izl(?:ice|iye|eye))(?:izl|seyr|bak)\p{L}*|(?<!\p{L})(?:izleyen|izleyici|kitle|abone)\p{L}*\s+(?:kitle\p{L}*\s+)?kim(?:ler)?(?!\p{L})`, "u");
const DEGIL = /(?<!\p{L})(?:yorum|yazm[ıi][sş]|demi[sş]|diye|dedi|diyor|sahne|hik[aâ]ye|senaryo|televizyon|belli|ge[cç]sin|olsun|oynas[ıi]n)\p{L}*/u; // "izleyenler ne yazmış" yorumlardır, öteki sahne tarifidir

/** Hangi dökümü soruyor: { yer, sehir, yas, cins, fikir: yanında öneri de istiyor } ya da null. */
export function izleyiciSorusu(metin) {
  const x = String(metin).toLocaleLowerCase("tr").trim();
  if (x.split(/\s+/).length > 14 || DEGIL.test(x)) return null;
  if (KIM.test(x)) return { yer: true, yas: true, cins: true };
  if (!IZLIYOR.test(x)) return null;
  const s = { yer: YER.test(x), sehir: /[sş]ehir/u.test(x), yas: YAS.test(x), cins: CINS.test(x) };
  return s.yer || s.yas || s.cins ? { ...s, fikir: /(?<!\p{L})(?:yaps|[cç]eks|[oö]ner|sence)\p{L}*/u.test(x) } : null;
}

/** Raporun satırları; okunamadıysa null. */
async function rapor(token, ek, simdi) {
  const gun = (ms) => new Date(ms).toISOString().slice(0, 10);
  const q = new URLSearchParams({ ids: "channel==MINE", startDate: gun(simdi - 90 * GUN_MS), endDate: gun(simdi), ...ek });
  const r = await fetch(`https://youtubeanalytics.googleapis.com/v2/reports?${q}`, { headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(BEKLEME_MS) }).catch(() => null);
  const d = r?.ok && (await r.json().catch(() => null));
  return d ? (Array.isArray(d.rows) ? d.rows.filter(Array.isArray) : []) : null;
}

// Intl.DisplayNames açılışta 16 ms yiyordu (soz_defteri.js, açılış sınırı): sık ülkeler burada yazılı, ötekiler sorulunca okunur.
const ULKE = Object.fromEntries("TR:Türkiye|DE:Almanya|US:Amerika|AZ:Azerbaycan|NL:Hollanda|FR:Fransa|GB:Birleşik Krallık|RU:Rusya|SA:Suudi Arabistan|AE:Birleşik Arap Emirlikleri|AT:Avusturya|BE:Belçika|BG:Bulgaristan|BA:Bosna-Hersek|CH:İsviçre|CY:Kıbrıs|CZ:Çekya|DK:Danimarka|EG:Mısır|ES:İspanya|FI:Finlandiya|GE:Gürcistan|GR:Yunanistan|HU:Macaristan|IN:Hindistan|ID:Endonezya|IQ:Irak|IR:İran|IL:İsrail|IT:İtalya|JP:Japonya|KZ:Kazakistan|KG:Kırgızistan|KR:Güney Kore|KW:Kuveyt|LB:Lübnan|LY:Libya|MA:Fas|MK:Kuzey Makedonya|MX:Meksika|NO:Norveç|PK:Pakistan|PL:Polonya|PT:Portekiz|QA:Katar|RO:Romanya|RS:Sırbistan|SE:İsveç|SY:Suriye|TN:Tunus|TM:Türkmenistan|UA:Ukrayna|UZ:Özbekistan|XK:Kosova|AL:Arnavutluk|AU:Avustralya|BR:Brezilya|CA:Kanada|CN:Çin|JO:Ürdün|DZ:Cezayir".split("|").map((x) => x.split(":")));
const ulkeAdi = (kod) => {
  try {
    return ULKE[kod] || new Intl.DisplayNames(["tr"], { type: "region" }).of(kod) || kod;
  } catch {
    return kod;
  }
};
const buyukten = (satirlar) => satirlar.filter(([ad, n]) => ad && n > 0).sort((a, b) => b[1] - a[1]);
const yuzdeyle = (l, toplam) => l.map(([ad, n]) => [ad, Math.round((100 * n) / toplam)]).filter(([, n], i) => n > 0 && i < EN_COK).map(([ad, n]) => `${ad} %${n}`).join(", ");
const GIZLI = "izlenme azken bunu gizleyebiliyor"; // support.google.com/youtube/answer/9101241

/** Ülke cümlesi. satirlar: [[ülke kodu, izlenme]]; ZZ: YouTube'un tanıyamadığı yer. */
export function ulkeCumlesi(satirlar, sehir) {
  const l = buyukten(satirlar.map(([kod, n]) => [kod === "ZZ" ? "" : ulkeAdi(kod), Number(n) || 0])), toplam = l.reduce((t, [, n]) => t + n, 0);
  const bas = sehir ? "Şehirleri okuyamıyorum, ülkeleri söyleyeyim. " : "";
  return toplam ? `${bas}Son 90 günde ülkesi belli ${say(toplam)} izlenme var: ${yuzdeyle(l, toplam)}.` : `${bas}YouTube son 90 gün için ülke vermiyor, ${GIZLI}.`;
}

/** Yaş ve cinsiyet cümleleri. satirlar: [[yaş kodu, cinsiyet, yüzde]]. */
export function kisiCumlesi(satirlar, { yas, cins }) {
  const topla = (i, ad) => buyukten(Object.entries(satirlar.reduce((t, x) => ({ ...t, [ad(x[i])]: (t[ad(x[i])] || 0) + (Number(x[2]) || 0) }), {})));
  const yaslar = topla(0, (x) => String(x).replace(/^age/, "").replace(/-$/, " üstü")), cinsler = topla(1, (x) => ({ male: "erkek", female: "kadın" })[x] || ""), toplam = yaslar.reduce((t, [, n]) => t + n, 0);
  if (!toplam) return `YouTube izleyenlerin ${[yas && "yaşını", cins && "cinsiyetini"].filter(Boolean).join(" ve ")} vermiyor, ${GIZLI}.`;
  return [yas && `İzleyenlerin yaşı: ${yuzdeyle(yaslar, toplam)}.`, cins && cinsler.length && `Cinsiyet: ${yuzdeyle(cinsler, toplam)}.`].filter(Boolean).join(" ");
}

/** Sorunun yanıtı olan cümleler. o: asistanın ortamı (a.ytAccessToken, a.kvGet). */
export async function izleyiciler(o, s, simdi = Date.now()) {
  const token = await o.a.ytAccessToken(o.env).catch(() => "");
  if (!token) return ["YouTube oturumu açılmadı, kimlerin izlediğini okuyamadım."];
  const [ulke, kisi] = await Promise.all([
    s.yer && rapor(token, { dimensions: "country", metrics: "views", sort: "-views" }, simdi),
    (s.yas || s.cins) && rapor(token, { dimensions: "ageGroup,gender", metrics: "viewerPercentage" }, simdi),
  ]);
  if (!ulke && !kisi) {
    const eksik = raporEksigi(o.env, await o.a.kvGet(o.env, "koc", null, "json").catch(() => null));
    return [`İzleyici raporunu okuyamadım. ${eksik ? "İzni eksik; nedeni ve düğmesi /kazanc ekranında." : "YouTube şu an yanıt vermedi, biraz sonra yine sor."}`];
  }
  return [s.yer && (ulke ? ulkeCumlesi(ulke, s.sehir) : "Ülke raporu şu an okunamadı."), (s.yas || s.cins) && (kisi ? kisiCumlesi(kisi, s) : "Yaş ve cinsiyet raporu şu an okunamadı.")].filter(Boolean);
}
