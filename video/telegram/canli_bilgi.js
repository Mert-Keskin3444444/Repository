/**
 * Hava durumu ve son depremler: yanıt ölçümün kendisinden gelir, yapay zekâya sorulmaz. Haber başlıklarından yanıt yazan küçük model
 * 14 derecelik güne "0 derece, kar yağacak" demişti. Kaynaklar anahtarsız ve ücretsiz: Open-Meteo (hava) ve AFAD (deprem).
 */
import { GUN_MS, sade, soz, yalniz } from "./soru_kalibi.js";
import { botunIsi } from "./arama.js";
import { gun, ist } from "./panel.js";
import { tamZaman } from "./zaman_yaz.js";

const YER = "https://geocoding-api.open-meteo.com/v1/search?language=tr&count=5&name=", TAHMIN = "https://api.open-meteo.com/v1/forecast?timezone=auto&forecast_days=8&current=temperature_2m,apparent_temperature,weather_code&hourly=temperature_2m,weather_code,precipitation_probability";
const AFAD = "https://servisnet.afad.gov.tr/apigateway/deprem/apiv2/event/filter?orderby=timedesc&limit=100", BEKLEME_MS = 4000;
const bir = async (url) => { const r = await fetch(url, { signal: AbortSignal.timeout(BEKLEME_MS) }); if (!r.ok) throw new Error(`HTTP ${r.status}`); return r.json(); };
const json = (url) => bir(url).catch(() => bir(url)); // tek seferlik aksaklıkta bir kez daha sorulur

// ───────── Soruyu tanımak ─────────
const MI = "mi|mu|miyim|midir|mudur";
const YAGIS = "(?:yagmur|kar|dolu|yagis)(?:li|lu)?", YAGAR = "yagacak|yagicak|yagar|yagiyor|yagiyo|yagdi|var|bekleniyor|geliyor|gelecek|gorunuyor";
const HAVA = "hava(?:lar|si|nin)?", NASIL = "nasil|nasi|kac derece|ne durumda", SIFAT = "soguk|sicak|acik|kapali|guzel|kotu|ruzgarli|isinacak|soguyacak|bozacak|duzelecek", OLUR = "olacak|olucak|olur|gidiyor|gidiyo|goster|sence|sizce|disari|bakar misin|ara|arastir|internetten|internette";
const DURUMU = "hava (?:durumu(?:nu|na)?|raporu(?:nu)?|tahmini(?:ni)?)", SEMSIYE = "semsiye(?:yi|mi)?", ALAYIM = "alayim|almali|almaliyim|lazim|gerek|gerekli|gerekir|gerekiyor|alsam";
const GUNLER = ["pazar", "pazartesi", "sali", "carsamba", "persembe", "cuma", "cumartesi"];
const ZAMAN = `bugun(?:ku)?|yarin(?:ki)?|yarina|(?:obur|ertesi) gun|yarindan sonra|su an(?:ki)?|hafta sonu(?:nda)?|bu hafta|haftalik|(?:5|bes|7|yedi) gunluk|onumuzdeki gunlerde|sabah|oglen|ogleden sonra|aksam(?:a)?|gece|(?:${GUNLER.join("|")})(?:ye|ya|e|a)?(?: gunu)?|bu|disari(?:da)?|orada|oralarda|burada|buralarda|avrupa yakasi(?:nda)?|anadolu yakasi(?:nda)?|merkez(?:de|i)?`;
const PARCA = { sabah: [6, 11], oglen: [11, 16], aksam: [17, 24], gece: [21, 30] };
const ISTANBUL = { ad: "İstanbul", lat: 41.01, lon: 28.98 };
const ILCE = "kadikoy|uskudar|besiktas|sisli|beyoglu|fatih|bakirkoy|bahcelievler|bagcilar|esenler|esenyurt|avcilar|beylikduzu|buyukcekmece|kucukcekmece|basaksehir|sultangazi|gaziosmanpasa|eyup|eyupsultan|kagithane|sariyer|beykoz|umraniye|atasehir|maltepe|kartal|pendik|tuzla|sancaktepe|sultanbeyli|cekmekoy|zeytinburnu|gungoren|bayrampasa|arnavutkoy|silivri|catalca|taksim";
const DEPREM = "az once|ne zaman|ne kadar|son dakika|deprem(?:ler|i)?|son|en|demin|oldu|olmus|olan|oluyor|mi|mu|var|nerede|nerde|kac|siddetinde|buyuklugunde|buyuk|bugun|dun|gece|sabah|aksam|turkiyede|turkiye|listesi|haberi|haberleri|neler|hangi|sehirde|goster|sallandik";

const ILLER = "adana|adiyaman|afyon|afyonkarahisar|agri|aksaray|amasya|ankara|antalya|ardahan|artvin|aydin|balikesir|bartin|batman|bayburt|bilecik|bingol|bitlis|bolu|burdur|bursa|canakkale|cankiri|corum|denizli|diyarbakir|duzce|edirne|elazig|erzincan|erzurum|eskisehir|gaziantep|giresun|gumushane|hakkari|hatay|igdir|isparta|istanbul|izmir|kahramanmaras|karabuk|karaman|kars|kastamonu|kayseri|kirikkale|kirklareli|kirsehir|kilis|kocaeli|konya|kutahya|malatya|manisa|mardin|mersin|mugla|mus|nevsehir|nigde|ordu|osmaniye|rize|sakarya|samsun|siirt|sinop|sivas|sanliurfa|sirnak|tekirdag|tokat|trabzon|tunceli|usak|van|yalova|yozgat|zonguldak";
const YER_DEGIL = "ne|neden|niye|nicin|neresi|kac|kim|hangi|para|iptal|yok|evet|hayir|tamam|yapiyoz|yapiyoruz|yapalim|video";
/** Cümleden tanınan sözler çıkınca kalanlar: "izmirde" gibi yer adı ya da sorunun başka bir şey olduğunu gösteren söz. */
const artanlar = (x, ...l) => l.reduce((t, d) => t.replace(new RegExp(` (?:${d})(?= )`, "gu"), " "), ` ${x} `).split(" ").filter((s) => s && !yalniz("").test(s));

/** Hava ya da deprem sorusu: { ne: "hava", yer: ["izmir"], ... } | { ne: "deprem", il }; değilse null. Tanınmayan her söz yer adı sayılır, iki sözden uzunsa soru bu değildir. */
export function canliSoru(metin) {
  if (String(metin).length > 90 || /k[âÂ]r/u.test(metin)) return null; // "kâr var mı" para sorusudur
  const yazi = String(metin).toLocaleLowerCase("tr").replace(/['’][a-zçğıöşü]+/gu, ""), x = sade(yazi).replace(/(acak|icak|ecek|ar|iyor|iyo|di|du|guk|cak|cik|pali|zel|tu|yim|li|lu)(mi|mu)(?= |$)/g, "$1 $2"); // "yağacakmı"
  if (soz("deprem(?:ler|i)?").test(x)) {
    const artan = artanlar(x, DEPREM);
    // "Deprem oluyor", "evde deprem oldu" sahnedir; soru olması ve artan sözün il olması gerekir.
    if (/\d/.test(x) || artan.length > 1 || (artan[0] && !soz(`(?:${ILLER})(?:da|de|ta|te)?`).test(artan[0])) || !(soz("mi|mu|nerede|nerde|kac|ne zaman|listesi|haberi|haberleri|son dakika").test(x) || soz("son depremler").test(x))) return null;
    return { ne: "deprem", il: soz(ILLER).test(artan[0] || "") ? artan[0].replace("afyonkarahisar", "afyon") : (artan[0] || "").replace(/(?:da|de|ta|te)$/, ""), hemen: soz("az once|demin|sallandik|oluyor").test(x) };
  }
  const yagis = soz(YAGIS).test(x) && soz(YAGAR).test(x) && soz(MI).test(x), semsiye = soz(SEMSIYE).test(x);
  if (!(soz(DURUMU).test(x) || (soz(HAVA).test(x) && (soz(NASIL).test(x) || (soz(`${SIFAT}|${YAGIS}`).test(x) && soz(MI).test(x)))) || yagis || (semsiye && soz(ALAYIM).test(x)) || soz("kac derece").test(x))) return null;
  // Yer adı özgün yazısıyla aranır ("niğde"), sözler sade yazıyla ayıklanır.
  const artan = artanlar(x, DURUMU, ZAMAN, HAVA, NASIL, SIFAT, YAGIS, YAGAR, OLUR, SEMSIYE, ALAYIM, MI), yer = yazi.replace(/[^\p{L}\d\s-]+/gu, " ").split(/\s+/).filter((s) => s && artan.includes(sade(s)));
  if (yer.length > 2 || yer.length !== artan.length || soz(YER_DEGIL).test(artan.join(" ")) || botunIsi(yer.join(" "))) return null;
  const bugun = ist().getUTCDay(), gunAdi = GUNLER.findIndex((g) => soz(`${g}(?:ye|ya|e|a)?`).test(x));
  const parca = Object.keys(PARCA).find((p) => soz(p === "oglen" ? "oglen|ogleden sonra" : p === "aksam" ? "aksama?" : p).test(x)) || "";
  return {
    ne: "hava", yer, parca, sorulan: semsiye ? "semsiye" : soz("kar(?:li)?").test(x) ? "kar" : soz("yagmur(?:lu)?|yagis(?:li)?|dolu").test(x) ? "yagmur" : "",
    cok: soz("hafta sonu(?:nda)?").test(x) ? "sonu" : soz("bu hafta|haftalik|(?:5|bes|7|yedi) gunluk|onumuzdeki gunlerde").test(x) ? "hafta" : "",
    gun: soz("yarin(?:ki)?|yarina").test(x) ? 1 : soz("(?:obur|ertesi) gun|yarindan sonra").test(x) ? 2 : gunAdi >= 0 ? (gunAdi - bugun + 7) % 7 : 0,
  };
}

/** Hava sorusunun ardından gelen kısa söz: "peki yarın", "ankarada?". Söylenmeyen yer ve gün önceki sorudan gelir. */
export function canliDevam(metin, onceki) {
  const o = onceki && String(metin).split(/\s+/).length <= 4 ? canliSoru(onceki) : null;
  if (o?.ne !== "hava") return null;
  const x = sade(metin), vakitli = soz(ZAMAN).test(x);
  if (!(vakitli || /[?]\s*$/.test(metin) || /^(?:peki|ya) /.test(x) || /(?:da|de|ta|te)$/.test(x))) return null;
  const s = canliSoru(`${String(metin).replace(/[?!.]+/g, " ")} hava nasıl`);
  return s && { ...s, yer: s.yer.length ? s.yer : o.yer, sorulan: o.sorulan, ...(!vakitli && { gun: o.gun, parca: o.parca, cok: o.cok }) };
}

// ───────── Hava ─────────
const EKLER = [/$/, /(?:da|de|ta|te)(?:ki)?$/u, /n?[ıiuü]n$/u, /(?:ya|ye|a|e)$/u];
/** Yer adı: ekli yazılmış olabilir ("bursada"). Adı aynen tutan, köy olmayan yer alınır; yoksa null. */
async function yeriBul(yer) {
  const soz_ = yer.join(" ");
  if (!soz_) return ISTANBUL;
  for (const ek of EKLER) {
    const aday = soz_.replace(ek, "");
    if (aday.length < 3 || (aday === soz_ && ek !== EKLER[0])) continue;
    if (yalniz(ILCE, "istanbul").test(sade(aday))) return ISTANBUL;
    const r = ((await json(YER + encodeURIComponent(aday))).results || []).find((s) => sade(s.name) === sade(aday) && !/^PCL|^ADM|^AIRP|^MT/.test(s.feature_code || "") && (/^PPL[AC]/.test(s.feature_code || "") || s.population >= 5000));
    if (r) return { ad: r.name, lat: r.latitude, lon: r.longitude };
  }
  return null;
}
const DURUM = [[0, "açık"], [1, "çoğunlukla açık"], [2, "parçalı bulutlu"], [3, "kapalı"], [48, "sisli"], [57, "çiseliyor"], [61, "hafif yağmurlu"], [63, "yağmurlu"], [65, "kuvvetli yağmurlu"], [67, "dondurucu yağmurlu"], [71, "hafif karlı"], [73, "karlı"], [77, "yoğun karlı"], [82, "sağanak yağışlı"], [86, "kar sağanaklı"], [99, "gök gürültülü fırtınalı"]];
const durum = (kod) => DURUM.find(([k]) => kod <= k)?.[1] || "belirsiz";
const karMi = (k) => (k >= 71 && k <= 77) || k === 85 || k === 86, yagisMi = (k) => k >= 51, derece = (n) => String(Math.round(n)).replace("-0", "0");
/** Saatlik tahminin bir aralığı: en az, en çok derece, yağış ihtimali, en ağır hava. */
function aralik(h, bas, son) {
  const al = (ad) => h[ad].slice(bas, son).filter((n) => n !== null), t = al("temperature_2m"), k = al("weather_code"), p = al("precipitation_probability");
  return t.length ? { az: Math.min(...t), cok: Math.max(...t), ihtimal: Math.max(0, ...p), kod: Math.max(...k), kar: k.some(karMi), yagis: k.some(yagisMi), yagmur: k.some((n) => yagisMi(n) && !karMi(n)) } : null;
}
const sicaklik = (a) => (derece(a.az) === derece(a.cok) ? `${derece(a.cok)} derece` : `${derece(a.az)} ile ${derece(a.cok)} derece arası`);
const yagan = (a) => (a.kar ? (a.yagmur ? "yağmur ve kar" : "kar") : "yağmur");
const yagisi = (a) => (a.ihtimal >= 50 ? `${yagan(a)} bekleniyor (ihtimal yüzde ${a.ihtimal})` : a.ihtimal >= 20 ? `${yagan(a)} olabilir (ihtimal yüzde ${a.ihtimal})` : a.yagis ? `${yagan(a)} ihtimali düşük (yüzde ${a.ihtimal})` : "yağış beklenmiyor");
/** "Yağacak mı" sorusunun ilk cümlesi. */
function soruya(sorulan, a) {
  if (!sorulan) return "";
  if (sorulan === "semsiye") return a.ihtimal >= 30 ? "Şemsiyeni al. " : "Şemsiyeye gerek yok. ";
  const [ad, olur] = sorulan === "kar" ? ["kar", a.kar] : ["yağmur", a.yagmur || !a.kar], buyuk = ad[0].toLocaleUpperCase("tr") + ad.slice(1);
  if (!olur || a.ihtimal < 20) return sorulan === "yagmur" && a.kar && a.ihtimal >= 20 ? "Yağmur değil, kar görünüyor. " : `Hayır, ${ad} görünmüyor. `;
  return a.ihtimal >= 50 ? `Evet, ${ad} bekleniyor. ` : `${buyuk} yağabilir, kesin değil. `;
}
export const HAVA_YOK = "Hava durumunu şu an okuyamadım, uydurmak istemem. Biraz sonra yine sor.";

async function havaCevabi(soru) {
  const yer = await yeriBul(soru.yer);
  if (!yer) return "";
  const d = await json(`${TAHMIN}&latitude=${yer.lat}&longitude=${yer.lon}`), h = d.hourly, saat = Number(d.current.time.slice(11, 13)), c = d.current;
  const gunAdi = (n) => tamZaman(Date.parse(`${h.time[n * 24].slice(0, 10)}T09:00:00Z`)).split(" "), sonda = soru.yer.length ? "" : "\nBaşka şehir için adını yaz: \"Ankara'da hava nasıl\".";
  if (soru.cok) {
    const ilk = GUNLER.indexOf(sade(gunAdi(0)[3])), gunler = soru.cok === "sonu" ? (ilk === 0 ? [0] : ilk === 6 ? [0, 1] : [6 - ilk, 7 - ilk]) : [0, 1, 2, 3, 4, 5, 6];
    return `${yer.ad}:\n${gunler.map((n) => { const a = aralik(h, n ? n * 24 : saat, (n + 1) * 24), g = gunAdi(n); return a && `• ${n ? `${g[0]} ${g[1]} ${g[3]}` : "Bugün"}: ${sicaklik(a)}, ${yagisi(a)}`; }).filter(Boolean).join("\n")}${sonda}`;
  }
  const [pBas, pSon] = PARCA[soru.parca] || [0, 24], bas = soru.gun * 24 + pBas, a = aralik(h, soru.gun ? bas : Math.max(saat, pBas), soru.gun * 24 + pSon);
  if (!a) return ""; // sorulan vakit geçti
  const g = gunAdi(soru.gun), vakit = `${soru.gun === 1 ? "Yarın" : soru.gun ? `${g[0]} ${g[1]} ${g[3]} günü` : soru.parca ? "Bugün" : "Günün kalanında"}${soru.parca ? ` ${{ sabah: "sabah", oglen: "öğlen", aksam: "akşam", gece: "gece" }[soru.parca]}` : ""}`;
  const simdi = soru.gun || soru.parca ? "" : `şu an ${derece(c.temperature_2m)} derece${Math.abs(c.apparent_temperature - c.temperature_2m) >= 2 ? ` (hissedilen ${derece(c.apparent_temperature)})` : ""}, hava ${durum(c.weather_code)}. `;
  const yagis = soru.sorulan && a.ihtimal < 20 ? "" : `, ${yagisi(a)}`; // "Hayır, yağış görünmüyor" dedikten sonra bir daha yazılmaz
  return `${soruya(soru.sorulan, a)}${yer.ad}: ${simdi}${simdi ? vakit : vakit[0].toLocaleLowerCase("tr") + vakit.slice(1)} ${sicaklik(a)}${yagis}.${sonda}`;
}

// ───────── Deprem ─────────
export const DEPREM_YOK = "AFAD'ın deprem listesine şu an ulaşamadım, uydurmak istemem. Biraz sonra yine sor ya da deprem.afad.gov.tr adresine bak.";
async function depremCevabi(soru, simdi) {
  const an = (ts) => new Date(ts).toISOString().slice(0, 19).replace("T", "%20"); // AFAD saatleri UTC'dir
  const liste = (await json(`${AFAD}&start=${an(simdi - 2 * GUN_MS)}&end=${an(simdi + 3600000)}&minmag=${soru.il ? 1.5 : 3}`)).map((e) => ({ ts: Date.parse(`${e.date}Z`), buyukluk: Number(e.magnitude), il: sade(e.province || ""), yer: String(e.location || e.province || "").replace(/^(.*?) - \[[\d.]+ km\] (.*)$/, "$1, $2 açıkları") })).filter((e) => e.ts && e.buyukluk);
  const ilde = soru.il ? liste.filter((e) => e.il.startsWith(soru.il)) : liste, sonda = soru.hemen ? "\nYeni bir sarsıntı AFAD listesine birkaç dakika sonra düşer." : "";
  if (soru.il && !ilde.length) return liste.length ? `Sorduğun yerde son 2 günde AFAD'ın yazdığı 1,5 ve üstü deprem yok.${sonda}` : "";
  if (!ilde.length) return `Türkiye ve çevresinde son 2 günde 3 ve üstü deprem yok (AFAD).${sonda}`;
  const gunu = (ts) => ({ [gun(simdi)]: "bugün", [gun(simdi - GUN_MS)]: "dün" })[gun(ts)] || tamZaman(ts).split(" ").slice(0, 2).join(" "), yaz = (e) => `${gunu(e.ts)} ${tamZaman(e.ts).slice(-5)}, ${e.yer}, ${e.buyukluk.toFixed(1).replace(".", ",")}`;
  const buyuk = ilde.reduce((a, b) => (b.buyukluk > a.buyukluk ? b : a));
  return `En son ${soru.il ? "" : "3 ve üstü "}deprem: ${yaz(ilde[0])} büyüklüğünde.${ilde.length > 1 ? `\nÖncekiler:\n${ilde.slice(1, 5).map((e) => `• ${yaz(e)}`).join("\n")}${buyuk !== ilde[0] ? `\nSon 2 günün en büyüğü: ${yaz(buyuk)}.` : ""}` : ""}\nKaynak: AFAD${sonda}`;
}

/** Yanıtın yazısı; sorulan yer tanınmadıysa "" döner ve mesaj her zamanki yoldan gider. */
export const canliCevap = (soru, simdi = Date.now()) => (soru.ne === "deprem" ? depremCevabi(soru, simdi).catch(() => DEPREM_YOK) : havaCevabi(soru).catch(() => HAVA_YOK));
