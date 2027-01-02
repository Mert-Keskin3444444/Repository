/**
 * Videoları kim izliyor: "hangi ülkeden izliyolar", "kaç yaşında bunlar izleyenler", "kadın mı erkek mi izliyo".
 * Cümleleri YouTube Analytics'in son 90 günlük raporundan kod yazar; rapor okunamazsa nedeni söylenir, sayı uydurulmaz.
 */
import { raporEksigi } from "./koc.js";
import { say } from "./panel.js";

const GUN_MS = 86400000, BEKLEME_MS = 5000, EN_COK = 4;
// "Videoyu nereden izlicem", "izlerim" Mert'in kendisidir; yalnız başkasının izlediğini söyleyen biçimler sayılır.
const IZLE = String.raw`(?<![a-zA-ZÀ-ɏ])(?:izl[iı]yo(?:r(?:lar)?|lar)?(?:ki)?|izleyen[a-zA-ZÀ-ɏ]*|izleyici[a-zA-ZÀ-ɏ]*|izleni[a-zA-ZÀ-ɏ]*|izlenm[a-zA-ZÀ-ɏ]*|izledi(?:ler)?|izlemi[sş](?:ler)?|seyred[ie][a-zA-ZÀ-ɏ]*|kitle[a-zA-ZÀ-ɏ]*|abone[a-zA-ZÀ-ɏ]*|bak[ıi]yor?lar|bak[ıi]yor?\s+millet|tut(?:tu|mu[sş]|uyo[a-zA-ZÀ-ɏ]*))(?![a-zA-ZÀ-ɏ])`;
const IZLIYOR = new RegExp(IZLE, "u");
const EK = String.raw`(?:den|dan|de|da|ler[a-zA-ZÀ-ɏ]*)?`, ULKELER = "t[uü]rkiye|almanya|avrupa|amerika|azerbaycan|hollanda|fransa|ingiltere|rusya|arabistan";
const YER = new RegExp(String.raw`(?<![a-zA-ZÀ-ɏ])(?:hangi\s+(?:[uü]lke|memleket|[sş]ehir|yer)${EK}|ner(?:e)?den|nerelerden|nereli(?:ler)?|(?:[uü]lke|[sş]ehir)[a-zA-ZÀ-ɏ]*\s+(?:g[oö]re|da[gğ][ıi]l[ıi]m[a-zA-ZÀ-ɏ]*|s[ıi]rala[a-zA-ZÀ-ɏ]*)|yurt\s*d[ıi][sş][ıi][a-zA-ZÀ-ɏ]*|yabanc[ıi](?:lar[a-zA-ZÀ-ɏ]*|\s*m[ıi])|(?:${ULKELER})[a-zA-ZÀ-ɏ]*\s*(?:m[ıi]|izleyen\s+(?:var|[cç]ok)))(?![a-zA-ZÀ-ɏ])`, "u");
const YAS = /(?<![a-zA-ZÀ-ɏ])(?:(?:ka[cç]|hangi|ne)\s+ya[sş][a-zA-ZÀ-ɏ]*|ya[sş](?:[ıi]|lar[ıi])?\s+(?:ka[cç]|ne)(?![a-zA-ZÀ-ɏ])|izleyen[a-zA-ZÀ-ɏ]*\s+ya[sş][a-zA-ZÀ-ɏ]*|ya[sş]\s*(?:gru[bp]|aral[ıi][gğk]|ortalama|da[gğ][ıi]l[ıi]m)[a-zA-ZÀ-ɏ]*|(?:[cç]ocuk|gen[cç]|ya[sş]l[ıi])[a-zA-ZÀ-ɏ]*\s*m[ıiuü](?![a-zA-ZÀ-ɏ]))/u;
const CINS = /(?<![a-zA-ZÀ-ɏ])(?:kad[ıi]n|bayan|bay|k[ıi]z|erkek)(?:lar|ler)?\s*m[ıi](?![a-zA-ZÀ-ɏ])/u;
const SAAT = /(?<![a-zA-ZÀ-ɏ])(?:(?:hangi|ne) saat(?:te|ler|lerde|leri)?|ka[cç]ta|ne zaman(?:lar)? (?:aktif|online|[cç]evrimi[cç]i))(?![a-zA-ZÀ-ɏ])/u;
const KIM = new RegExp(String.raw`^(?:(?:peki|ya|bu|bizi|en [cç]ok|genelde|daha [cç]ok|videolar[a-zA-ZÀ-ɏ]*|kanal[a-zA-ZÀ-ɏ]*)\s+)*kim(?:ler)?\s+(?:bizi\s+)?(?!izl(?:ice|iye|eye))(?:izl|seyr|bak)[a-zA-ZÀ-ɏ]*|(?<![a-zA-ZÀ-ɏ])(?:izleyen|izleyici|kitle|abone)[a-zA-ZÀ-ɏ]*\s+(?:kitle[a-zA-ZÀ-ɏ]*\s+)?kim(?:ler)?(?![a-zA-ZÀ-ɏ])`, "u");
const DEGIL = /(?<![a-zA-ZÀ-ɏ])(?:yorum|yazm[ıi][sş]|demi[sş]|diye|dedi|diyor|sahne|hik[aâ]ye|senaryo|televizyon|belli|ge[cç]sin|olsun|oynas[ıi]n)[a-zA-ZÀ-ɏ]*/u; // "izleyenler ne yazmış" yorumlardır, öteki sahne tarifidir

/** Hangi dökümü soruyor: { yer, sehir, yas, cins, fikir: yanında öneri de istiyor } ya da null. */
export function izleyiciSorusu(metin) {
  const x = String(metin).toLocaleLowerCase("tr").trim();
  if (x.split(/\s+/).length > 14 || DEGIL.test(x)) return null;
  if (KIM.test(x)) return { yer: true, yas: true, cins: true };
  if (!IZLIYOR.test(x)) return null;
  const s = { yer: YER.test(x), sehir: /[sş]ehir/u.test(x), yas: YAS.test(x), cins: CINS.test(x) };
  if (!s.yer && !s.yas && !s.cins) return SAAT.test(x) && !/video/.test(x) && x.split(/\s+/).length < 9 ? { saat: true } : null;
  return { ...s, fikir: /(?<![a-zA-ZÀ-ɏ])(?:yaps|[cç]eks|[oö]ner|sence)[a-zA-ZÀ-ɏ]*/u.test(x) };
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
  // Raporda saat yok, yalnız gün ve ay var: developers.google.com/youtube/analytics/dimensions. Studio'daki yeri: support.google.com/youtube/answer/9314416
  if (s.saat) return ["YouTube izlenme saatini bana vermiyor, yalnız günlük sayıyı okuyabiliyorum.", "Sen görebilirsin: YouTube Studio'da Analizler'i aç, üstten Kitle'yi seç. Orada izleyenlerin son 28 günde YouTube'a ne zaman girdiği yazar.", "Hangi saatte atılan videonun tuttuğunu ben ölçüyorum: /karne"];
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
