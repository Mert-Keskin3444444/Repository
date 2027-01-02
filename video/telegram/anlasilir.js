/**
 * Görüntü ve video modeli metni düşünmeden, sözcük sözcük çizer: sahnede olmayanı anan cümle onu çizdirir, çelişen iki ölçüden biri şansa seçilir.
 * Buradaki kurallar paketi modele giderken tek okumada anlaşılır hâle getirir. Hepsi 31 Aralık 09:00 denemesinin (b5t229ac, "Kenan sel sularında")
 * kareleriyle bulundu: canlıdaki bütün kurallar o pakette hiçbir kusur görmemişti. Tanınmayan metinde hiçbiri bir şey yapmaz.
 */
import { ALCALDI, BEL_USTU, DURAN_ESYA, IPUCU_ESYASI, MESLEK, ORADA_YOK } from "./mantik.js";
import { K, tembel, birKez } from "./tembel.js";

const cumleler = (x) => String(x || "").split(/(?<=[.!?])\s+/).filter(Boolean);
// 31 Aralık 21:00 filmi (bvjcs0b9): gpt-oss bütün sahneyi noktalı virgülle bağlanmış tek cümle yazdı ("He shoves the boat forward, ...; his face tightens, ...; three-quarter front tracking shot ..."). Bütün kurallar cümleye bakar, hiçbiri çalışmadı.
const NOKTALI = K.gu`\s*;\s*(["'“]?\p{L})`;
// Aynı kök kusurun öteki biçimleri: madde imi, satır başı, uzun tire, dik çizgi, "Camera:" etiketi ve olay cümlesinin ucuna virgülle eklenmiş çekim. Hepsi nokta ile ayrılan düz cümleye döner.
const ETIKET = "action|camera(?:\\s+(?:angle|movement|move|shot|work|position))?|lighting|light|shot(?:\\s+type)?|framing|composition|setting|scene(?:\\s*\\d+)?|frame(?:\\s*\\d+)?|subject|character|main\\s+character|expression|environment|location|details?|visuals?|movement|physics|style";
const ETIKETLI = tembel(() => new RegExp(`(^|[.!?]\\s+)(?:${ETIKET})\\s*:\\s*(["'“]?\\p{L})`, "giu")), YERLI_ETIKET = K.giu`(^|[.!?]\s+)(back|fore)ground\s*:\s*(\p{L})`;
const MADDE = K.gu`(^|[\n.!?])[ \t]*(?:[-•*–—▪◦]|\d{1,2}[.)])[ \t]+(?=["'“]?\p{L})`, SATIR = K.gu`([^\s.!?,:])[ \t]*\n\s*(?=["'“]?\p{Lu})`;
const TIRE_CUMLE = K.gu`\s+(?:[—–|]|--?)\s+(["'“]?\p{Lu})(?!\p{L}*(?:\s+\p{L}+){0,2}\s+[—–]\s+\p{Ll})`, TIRE_ARA = K.gu`\s*(?:—|\s–\s|\s\|\s|\s--?\s)\s*(?=["'“]?\p{L})`;
const CEKIM_UCU = K.i`,\s+(?:(?:and|with|in|captured\s+in|shown\s+in|seen\s+in)\s+)?((?:an?\s+|the\s+)?(?:(?:extreme|medium|wide|close|full|full-body|three-quarter|waist-up|low-angle|high-angle|handheld|tracking|front|side|over-the-shoulder|eye-level|slow|static|steady|tight|mid|long|establishing)[\s,-]+){1,5}(?:shot|close-up|framing)\b|(?:an?\s+)?close-up\b)`;
// Yer tarifi virgüllü listedir, bölünmez. Kırk beş sözcükten uzun, hiç noktasız sahne virgülle zincirlenmiştir: yeni özneyle başlayan, en az dört sözcüklü parça ayrı cümledir.
const VIRGUL_CUMLE = K.g`,\s+(?:and\s+)?([a-z])(?=(?<=\b[hst])(?:e|he|is|er|hey|heir)\s+(?:[^\s,.]+\s+){2,}[^\s,.]+)`;
const cekimAyri = (z) => { const m = z.match(CEKIM_UCU), bas = m ? z.slice(0, m.index) : ""; return m && !KAMERALI.test(bas) && /^\S+\s+\S+\s+\S/.test(bas) ? `${bas}. ${buyuk(z.slice(m.index + m[0].length - m[1].length).replace(/^(?:an?|the)\s+/i, ""))}` : z; };
const cumleYap = (m, yer = false) => {
  let x = String(m).replace(/\*\*|__|^#+\s*/gm, "").replace(MADDE, "$1 ").replace(SATIR, "$1. ").replace(/\s*\n\s*/g, " ").trim();
  if (/;/.test(x)) x = x.replace(NOKTALI, (_, h) => `. ${h.toUpperCase()}`);
  if (/[—–|]|\s--?\s/.test(x)) x = x.replace(TIRE_CUMLE, ". $1").replace(TIRE_ARA, ", ");
  if (/:/.test(x)) x = x.replace(ETIKETLI, (_, b, h) => b + h.toUpperCase()).replace(YERLI_ETIKET, (_, b, y, h) => `${b}In the ${y.toLowerCase()}ground, ${h.toLowerCase()}`);
  x = x.replace(/([.!?])\s*\.(?=\s)/g, "$1");
  if (!yer && !/[.!?]\s/.test(x) && x.split(/\s+/).length > 45) x = x.replace(VIRGUL_CUMLE, (_, h) => `. ${h.toUpperCase()}`);
  return /\b(?:shot|close-up|framing)\b/i.test(x) ? cumleler(x).map(cekimAyri).join(" ") : x;
};
// "; a single bright orange wool collar stands out against the muted earth tones": tarif rengi ikinci kez, manzaranın içinde anlatıyor; kahraman turuncu yakayla dolaşır.
const GOZE_CARPAN = K.gi`;\s*(?:(?:a|an|the|his|her)\s+)?([^;]*?\b([a-z]+))\s+(?:stands?\s+out|catch(?:es)?\s+the\s+eye|pops?)\b[^;]*`;
/** Noktalı virgülle zincirlenmiş sahne ve yer cümlelere ayrılır. */
// "a heavy gate, about 1.78 m tall" (31 Aralık 09:00): metni noktadan bölen kare kuralları cümleyi "1." ile bitmiş sandı, hiçbiri çalışmadı. Ondalık sayı tam sayı olur: 178 cm.
const ONDALIK_METRE = K.gi`\b(\d{1,2})[.,](\d{1,2})\s*-?\s*(?:m|met(?:er|re)s?)\b(?!\/)`, DIYAFRAM = K.g`,?\s*(?:\b(?:at|with|and)\s+)?(?:an?\s+)?\b[fT]\s*\/\s*\d(?:\.\d)?\b(?:\s+(?:aperture|lens|depth))?|,?\s*\b\d\.\d{1,2}\s*:\s*1\b(?:\s+(?:aspect(?:\s+ratio)?|ratio|anamorphic|widescreen))?`, ONDALIK = K.g`(?<![\d.,])(\d{1,3})\.(\d{1,2})(?![\d.])`;
export const ondaliksiz = (t) => (/\d[.,]\d|\b[fT]\/\d/.test(t) ? t.replace(ONDALIK_METRE, (x, m, k, yer, tum) => `${Number(m) * 100 + Number(k.padEnd(2, "0"))}${x.includes("-") || tum[yer + x.length] === "-" ? "-" : " "}cm`).replace(DIYAFRAM, "").replace(/(?<![\d.])(\d{1,3})\.(\d{3})(?![\d.])/g, "$1$2").replace(/\b(at|around|until|by|shows?|reads?|reading|clock\s+at)\s+([01]?\d|2[0-3])\.([0-5]\d)\b(?!\s*(?:cm|mm|km|m|kg|percent|times|met(?:er|re)s?|feet|inch(?:es)?|seconds?|minutes?|hours?|degrees)\b)/gi, "$1 $2:$3").replace(ONDALIK, (_, a, b) => String(Math.max(1, Math.round(Number(`${a}.${b}`))))) : t);
const derin = (x) => (typeof x === "string" ? ondaliksiz(x) : x);
export const cumleliYaz = (p0) => {
  if (!p0 || typeof p0 !== "object") return p0;
  const kisi = (k) => (k && typeof k === "object" && typeof k.tarif === "string" ? { ...k, tarif: derin(k.tarif) } : k);
  const p = { ...p0, ...(typeof p0.karakter === "string" ? { karakter: derin(p0.karakter) } : {}), ...(typeof p0.dunya === "string" ? { dunya: derin(p0.dunya) } : {}), ...(p0.ikinci ? { ikinci: kisi(p0.ikinci) } : {}), ...(p0.ucuncu ? { ucuncu: kisi(p0.ucuncu) } : {}), ...(p0.nesne ? { nesne: kisi(p0.nesne) } : {}), ...(Array.isArray(p0.sahneler) ? { sahneler: p0.sahneler.map((x) => (x && typeof x === "object" ? { ...x, ...(typeof x.prompt === "string" ? { prompt: derin(x.prompt) } : {}), ...(typeof x.yer === "string" ? { yer: derin(x.yer) } : {}), ...(typeof x.ara === "string" ? { ara: derin(x.ara) } : {}) } : x)) } : {}) };
  const yaz = (x, ...a) => { const y = { ...x }; for (const k of a) if (typeof y[k] === "string") y[k] = cumleYap(y[k], k === "dunya"); return y; };
  const q = yaz(p, "dunya");
  if (typeof q.karakter === "string") q.karakter = q.karakter.replace(GOZE_CARPAN, (_, ne, ad, yer, butun) => (butun.slice(0, yer).toLowerCase().includes(ad.toLowerCase()) ? "" : `, a ${ne.replace(/^(?:single|sole)\s+/i, "")}`));
  // Madde madde yazılan tarif virgülle tek satıra iner.
  const tarif = (t) => (/\n|\*\*|^\s*[-•]\s/.test(t) ? t.replace(/\*\*|__/g, "").trim().replace(/^[-•*]\s+/, "").replace(/[ \t]*[,;.]?[ \t]*\n\s*(?:[-•*–—][ \t]+)?/g, ", ") : t);
  if (typeof q.karakter === "string") q.karakter = tarif(q.karakter);
  for (const k of ["ikinci", "ucuncu", "nesne"]) if (typeof q[k]?.tarif === "string") q[k] = { ...q[k], tarif: tarif(q[k].tarif) };
  if (Array.isArray(p.sahneler)) q.sahneler = p.sahneler.map((x) => (x && typeof x === "object" ? { ...yaz(x, "prompt", "ara"), ...(/;/.test(x.yer || "") ? { yer: x.yer.replace(/\s*;\s*/g, ", ") } : {}) } : x));
  return q;
};
const buyuk = (x) => x.charAt(0).toUpperCase() + x.slice(1);
const her = (p, f) => ({ ...p, sahneler: p.sahneler.map((x, i) => (x && typeof x.prompt === "string" ? { ...x, prompt: f(x.prompt, i, x) } : x)) });
/** Kişi tarifinin türü söyleyen başı. "A small, curly, dirty brown dog with ..." ilk virgülde kesilince köpek görünmüyor, filme ikinci bir köpek ekleniyordu (185. deneme); "A tall, thin woman" erkek sayılıyordu. */
export const turu = (t) => { const x = String(t || "").split(/\b(?:with|wearing|dressed|whose|its|his|has|holding|carrying|clutching|riding)\b|[;.]/i)[0]; return x.match(/^[^]*?\b(?:man|woman|boy|girl|lady)\b/i)?.[0] || x; };
const dolu = (p) => Array.isArray(p?.sahneler) && p.sahneler.some((x) => typeof x?.prompt === "string");
const KAMERALI = K.i`\b(?:shot|framing|(?:\d+\s?mm|telephoto|wide-angle|macro)\s+lens|close-?up|camera|push-in|eye-level)\b`; // "He turns the lighthouse lens" kamera cümlesi değildir (230. deneme)

// "He thinks of Mira, his daughter, trapped above." düşünce çizilmez, adı geçen çizilir: mahsur kız ilk karede babasının arkasında duruyordu.
const DUSUNCE = K.iu`^(?:he|she|it|they|(?:the\s+)?\p{L}+)\s+(?:(?:\w+ly|still|only|now)\s+){0,2}(?:thinks?\s+(?:of|about|that|back)|remembers?|recalls?|imagines?|wonders?|dreams?\s+(?:of|about)|hopes?|knows?|wishes|believes?|reali[sz]es?|understands?|worries|longs?\s+for|misses\s+(?:his|her|their)\s+(?:late\s+|old\s+|little\s+|lost\s+)?(?:father|mother|parents|wife|husband|son|daughter|brother|sister|child(?:ren)?|grand\w+|friend|family|dog|cat))\b`;
// "He thinks of Mira, gripping the axe": düşünce düşer, elindeki iş kalır.
const DUSUNURKEN = K.i`^(he|she|it|they)\b[^.!?]*,\s*(?:(?:while|still)\s+)?((?!(?:hop|know|fear|remember|wonder|think|wish|pray|feel|miss|long|believ|reali[sz]|wait|imagin|dream|dur|be)ing\b)[a-z]+ing\s+(?:the|his|her|its|a|an|up|down|on|in|over|through|toward)\b[^.!?]*[.!?]?)$`;
// "The water laps at his boots, cold and relentless, urging him to act quickly": yalnız suyun kendisi görünür.
const YORUM = K.giu`,\s*(?:and\s+)?(?:urging|driving|telling|forcing|reminding|compelling|spurring|warning)\s+(?:him|her|them|it)\b[^.;]*|,\s*(?:(?!from\b)\w+\s+and\s+)?(?:relentless|merciless|unforgiving|unstoppable)(?=[,.;]|$)|,\s*(?:but|and|yet)\s+(?:his|her|their)\s+(?:attention|focus|mind|thoughts?|resolve|determination|hopes?|will|instincts?|courage)\s+[a-z]+[^.;]*|\s+(?:despite|against)\s+the\s+(?:roaring|deafening|silent)\s+[\w-]+(?=[,.;]|$)`;
const HISSI = K.iu`^(?:he|she|they)\s+(?:feels?|senses?)\s+[^,;]*?,\s*(?:and|while|as)\s+(?=\S)`;
// Yönetmen notu resme çizilmez: "Micro detail: a drop of water rolls down", ", marking the end of the scene", ", highlighting his resolve" (31 Aralık, gerçek paketler).
const FILM_NOTU = K.iu`^(?:(?:micro|key|fine|extra|small)[- ]?details?|details?|lighting|atmosphere|mood|action|visuals?)\s?:\s+(?=\S)`;
const FILM_SONU = K.giu`,\s*(?:and\s+)?(?:(?:marking|signall?ing|ending|closing|concluding)\s+the\s+(?:end|close|start|beginning|climax|scene|shot|film|story|sequence)(?:\s+of\s+(?:the|this)\s+(?:scene|shot|film|video|story|sequence|journey))?|(?:emphasi[sz]ing|underlining|underscoring|symboli[sz]ing|highlighting)\s+(?:the|his|her|its|their)\s+(?:[a-z]+\s+){0,2}(?:change|resolve|determination|tension|danger|urgency|transformation|struggle|courage|bravery|importance|contrast|moment|drama|hope|fear|loneliness|height\s+and\s+the\s+speed\s+of\s+(?:his|her|its|their)\s+[a-z]+))(?=[,.;]|$)`;
export const notsuz = (p) =>
  !dolu(p) ? p : her(p, (m) => cumleler(m).map((x) => {
    const y = x.replace(FILM_NOTU, "").replace(FILM_SONU, "");
    return y === x || y.split(/\s+/).length < 3 ? x : buyuk(y).replace(/([^.!?])$/, "$1.");
  }).join(" "));
// "His shoulders drop as he realizes the identity of the stranger": anlaması çizilmez, omzunun düşmesi çizilir. Gördüğü, tanıdığı şey (notices, recognizes) kalır.
const ANLAYINCA = K.giu`,?\s+(?:as|when|while)\s+(?:he|she|they|the\s+[a-z]+(?:\s+[a-z]+)?)\s+(?:(?:finally|suddenly|slowly)\s+)?(?:reali[sz]es?|understands?|remembers?|recalls?)\b[^.;]*`;
// "Eyes fixed on the silver locket around his neck" derken ayakkabısını dikiyordu: iğneyle çalışan kendi boynuna bakamaz.
const BOYNUNA_BAKAN = K.iu`,\s*(?:(?:his|her)\s+)?eyes\s+(?:fixed|locked|focused|resting)\s+on\s+(?:the|his|her)\s+(?:[\w-]+\s+){1,4}around\s+(?:his|her)\s+(?:own\s+)?neck\b`;
const IGNELI = K.i`\b(?:needle|thread|sew\w*|stitch\w*|mend\w*|ty(?:es|ing)|knot\w*|carv\w*|saw(?:s|ing)|cut(?:s|ting)|knead\w*)\b`;
export const dusuncesiz = (p) =>
  !dolu(p) ? p : her(p, (m) => {
    const c = cumleler(m).map((x) => (KAMERALI.test(x) ? x : buyuk((IGNELI.test(x) ? x.replace(BOYNUNA_BAKAN, "") : x).replace(HISSI, "").replace(YORUM, "").replace(ANLAYINCA, "").replace(/([^.!?])$/, "$1."))));
    const kalan = c.map((x) => (DUSUNCE.test(x) ? x.replace(DUSUNURKEN, (_, o, is) => `${buyuk(o.toLowerCase())} ${/^they$/i.test(o) ? "keep" : "keeps"} ${is}`) : x)).filter((x) => !DUSUNCE.test(x));
    return kalan.some((x) => !KAMERALI.test(x)) ? kalan.join(" ") : m;
  });

// Aynı filmde su bir cümlede bel boyu, ötekinde bot boyuydu, ikinci sahnede hiç yoktu. Derinlik bir kez söylendiyse bütün sahnelerde odur:
// dünya da kahramanın bacakları da ona uyar. Kıyı, göl ve sığ su bu kuralın dışındadır, yalnız su basan yere bakar.
// Sel adıyla aranır: "sunlight floods the field", "the flood gauge" sel değildir. Ölçü de suyunkidir: "waist-high wheat", "knee-high console" değildir (denetimin ters örnekleri).
const BASKIN = K.i`\bflood\s?waters?\b|\bflooded\b(?!\s+(?:with|in|by)\s+(?:[\w-]+\s+){0,2}(?:light|sun\w*|colou?rs?|people|warmth|memor\w*|emotion\w*|neon|music|sound))|\b(?:the|a|this|rising|raging)\s+flood\b(?!\s*-?\s*(?:lights?|gauge|gates?|barrier|lamp|wall|warning|plain|defen[cs]e|alarm|siren))|\bwaters?\s+(?:[\w-]+\s+){0,2}floods?\b|\bflooding\s+(?:the\s+)?(?:[\w-]+\s+)?(?:room|house|street|cellar|basement|village|town|tunnel|corridor|hall)\b`;
const DERINLIK = [["neck", "neck"], ["chest", "chest"], ["waist", "waist|hips?"], ["knees", "knees?"]].map(([ad, beden]) => [ad, tembel(() => new RegExp(`\\b(?:${beden.replace(/s\?/g, "")})[- ]deep\\b(?!\\s+(?:in|through|into|under)\\s+(?!(?:[\\w-]+\\s+){0,4}(?:\\w*water\\w*|flood\\w*|currents?|river|sea|ocean|lake|waves?|streams?|tide|surf|swamp|marsh|torrent|rapids)\\b))|\\b(?:${beden.replace(/s\?/g, "")})[- ]high\\s+(?:[\\w-]+\\s+){0,3}(?:flood\\s?)?waters?\\b|\\bwaters?\\b[^.;]*\\b(?:up\\s+to|around|above|reach(?:es|ing)|rises?\\s+to|is\\s+at)\\s+(?:his|her|the)\\s+(?:${beden})\\b`, "i"))]);
const derinligi = (x) => DERINLIK.find(([, r]) => r.test(String(x || "")))?.[0] || "";
const HAVUZ = K.i`\b(?:pool|baths?|bathtub|bathroom|bathhouse|tub|spa|hammam|aquarium|tank|cistern|well|boat|ship|submarine|fountain)\b`;
const BASAN_YER = K.i`\b(house|cottage|barn|hut|street|road|alley|square|courtyard|yard|village|field|bridge|market|tunnel|corridor|hallway|hall|church|station|mine|cave|warehouse|garage|factory|basement|cellar|kitchen|shop|classroom|cabin)\b`;
const SIG = K.gi`(\b(?:water|floodwater|waves?)\b[^.;]*?\b)(over|at|around|against|past|on)\s+(his|her|their|the)\s+(?:[\w-]+\s+){0,2}?(?:boots?|shoes?|ankles?|feet|toes|soles?)\b`;
const SIG_ZEMIN = K.gi`\b(?:the\s+)?(?:\w+\s+)?(?:floor|floorboards|ground)\s+(?:is\s+)?(?:slick|wet|damp|covered|glistening|shiny|slippery|puddled)\s+(?:with|by|from)\s+(?:(?:rising|shallow|murky|muddy|brown|dirty|cold)\s+)*(?:flood\s?)?water(?:\s+that\s+\w+[^,;.]*)?`;
const SUYU_YANDA = K.gi`(?:^|[;,.]\s*)(?:and\s+)?the\s+(?:[\w-]+\s+){0,3}(?:flood\s?)?water\s+(?:(?:lies|stands|is|rises)\s+)?on\s+the\s+(?:left|right)\s*(?=[,;.]|$)`;
const CIKAR = K.i`\b(?:out of the water|above the (?:water|flood)|climbs?|onto the roof|dry (?:floor|land|ground)|the water (?:drains|recedes|has gone))\b`;
// Kıyıda, damda, teknede duran kahramanın beline su yazılmaz; sonraki sahne de kendi suyunu söylemedikçe kuru kalır (denetimin ters örneği).
const KURUDA = K.i`\b(?:on|onto|upon|atop|from)\s+(?:the|an?|his|her|its|their)\s+(?:[\w-]+\s+){0,3}?(?:(?:river|lake)?banks?|shore|beach|(?:roof(?:top)?|ledge|rock|tree|branch|platform)(?!\s+(?:beams?|rafters?|planks?|boards?|tiles?))|boat|raft|bridge|dock|pier|ladder|stairs|staircase|steps|hill(?:side|top)?|truck|balcony|table|dry\s+\w+)\b|\b(?:climbs?|crawls?|steps?|pulls?\s+(?:himself|herself))\s+out\b|\breach(?:es)?\s+(?:the\s+)?dry\b`;
// "Interior of a dark, cavernous sea cave" (261. deneme): deniz mağarasını sel basmaz. Cümle ilk virgülden bölününce "a dark, the whole cave flooded ... with murky brown water, cavernous sea cave" okunuyordu.
const DENIZ_YERI = K.i`\b(?:sea|ocean|tidal|tide|surf|coastal)\b`;
export const suSeviyesi = (p) => {
  // "Interior of a rustic wooden house" içinde "waist-deep in the water" (93. deneme): sel adı geçmese de odayı su basmıştır, havuz ve hamam değilse.
  // Yazar ana mekânı her sahnenin yer alanına yeniden yazıyor ("Inside the rustic wooden house"); o sahneler de su basan yerdedir.
  const ilkAd = String(cumleler(p?.dunya)[0] || "").toLowerCase(), baska = (x) => { const y = String(x?.yer || "").trim(); return Boolean(y) && !(/^inside\b/i.test(y) && (y.toLowerCase().match(/[a-z]{4,}/g) || []).filter((k) => k !== "inside").every((k) => ilkAd.includes(k))); };
  const icerde = /^\s*(?:the\s+)?(?:interior|inside)\b/i.test(p?.dunya || "") && !HAVUZ.test(p.dunya) && !DENIZ_YERI.test(p.dunya);
  if (!dolu(p) || !(BASKIN.test(`${p.dunya} ${p.sahneler.map((x) => x?.prompt).join(" ")}`) || (icerde && p.sahneler.some((x) => !baska(x) && derinligi(x?.prompt))))) return p;
  const kendi = p.sahneler.map((x) => (baska(x) ? "" : derinligi(x?.prompt))), dunyaninki = derinligi(p.dunya), ilk = dunyaninki || kendi.find(Boolean);
  if (!ilk) return p;
  let simdi = ilk;
  const seviye = kendi.map((x) => (simdi = x || simdi)), tek = new Set(seviye).size === 1;
  let kuru = false;
  const kurular = p.sahneler.map((x, i) => (kuru = !kendi[i] && (kuru || KURUDA.test(`${cumleler(x?.prompt).filter((c) => !KAMERALI.test(c)).join(" ")} ${x?.yer || ""}`) || CIKAR.test(String(x?.prompt || "")))));
  const adi = { neck: "neck-deep", chest: "chest-deep", waist: "waist-deep", knees: "knee-deep" }, gizler = { neck: "neck and hides his body", chest: "chest and hides his legs", waist: "waist and hides his legs", knees: "knees" };
  const zamir = /\b(?:she|her)\b/i.test(p.karakter) || /\b(?:woman|girl)\b/i.test(String(p.karakter).split(",")[0]) ? "her" : "his";
  const icerisi = /^\s*(?:the\s+)?(?:interior|inside)\b/i.test(p.dunya), neresi = cumleler(p.dunya)[0]?.match(BASAN_YER)?.[1].toLowerCase() || (icerisi ? "room" : "place");
  const basilan = `the whole ${neresi} flooded ${tek ? `${adi[ilk]} ` : ""}with murky brown water${icerisi ? " from wall to wall" : ""}`;
  let dunya = String(p.dunya || "").replace(SIG_ZEMIN, basilan).replace(SUYU_YANDA, (x) => (x[0] === "." ? "." : "")).replace(/^[\s,;]+/, "").replace(/([.;,])\s*(?=[.;,])/g, "");
  if (dunyaninki !== ilk && !dunya.includes(basilan) && tek && icerisi) dunya = dunya.replace(new RegExp(`\\b${neresi}\\b`, "i").test(dunya.match(/^[^,.;]+/)?.[0] || neresi) ? /^([^,.;]+)/ : new RegExp(`^([^.;]*?\\b${neresi})\\b(?=([^.;]?))`, "i"), (_, bas, ard) => `${bas}, ${basilan}${ard === " " ? "," : ""}`);
  return { ...her(p, (m, i, x) => {
    if (baska(x) || kurular[i]) return m;
    const s = seviye[i], net = (icerde ? m.replace(SUYU_YANDA, (x) => (x[0] === "." ? "." : "")).replace(/([.;,])\s*(?=[.;,])/g, "") : m).replace(SIG, (_, bas, edat, kim) => `${bas}${/^(?:over|at|on|past)$/i.test(edat) ? "around" : edat} ${/^the$/i.test(kim) ? zamir : kim} ${s}`);
    if (kendi[i] || new RegExp(`\\b${s}\\b`, "i").test(net)) return net;
    const c = cumleler(net);
    return [c[0], `The water stays around ${zamir} ${gizler[s].replace(/\bhis\b/g, zamir)}.`, ...c.slice(1)].join(" ");
  }), dunya };
};

// "Waist-deep in the water, he crawls toward the dark cave entrance" (261. deneme): beline kadar suda emeklenmez, koşulmaz; su yara yara yürünür. Sudan çıkan olduğu gibi kalır.
const DERINDE_YURUR = K.i`^((?:[^.]*?\b(?:waist|chest|neck|hip|shoulder|thigh)[- ]deep\b[^.]*?,\s+)?(?:he|she|they|the(?!\s+(?:[\w-]+\s+){0,2}(?:water|floodwater|waters|river|current|streams?|sea|ocean|lake|waves?|tide|flood|torrent|rapids|foam|mud)\b)(?:\s+[\w-]+){1,3}?))\s+((?:\w+ly\s+)?)(?:crawls|runs|sprints|races|dashes|rushes|hurries)\b(?!\s+(?:out|onto|up|over|on|across|along|from\s+(?:the|his|her)\s+(?:water|river|sea|pool))\b)`;
export const derindeYurur = (p) => (dolu(p) ? her(p, (m) => cumleler(m).map((z) => (/\b(?:waist|chest|neck|hip|shoulder|thigh)[- ]deep\b(?!\s+(?:snow|grass|grain|wheat|sand|mud))(?!\s+in\s+(?:the\s+)?(?:[\w-]+\s+){0,2}(?:snow|grass|grain|wheat|corn|sand|flowers|leaves|hay|crops)\b)/i.test(z) ? z.replace(DERINDE_YURUR, "$1 $2wades") : z)).join(" ")) : p);

// Dünya "Interior of a cramped attic room" iken kız "trapped above", ağlama "from the dark attic above": kahraman tavan arasının altındadır.
const KATLAR = [
  [K.i`\b(?:attic|loft)(?:\s+(?:room|space))?\b`, K.i`\b(?:attic|loft)\s+(?:above|opening|hatch|door|floor)\b|\b(?:in)?to\s+the\s+(?:\w+\s+)?(?:attic|loft)\b|\btrapped\s+(?:above|upstairs|overhead)\b`, "upstairs room with a low wooden ceiling"],
  [K.i`\b(?:cellar|basement)(?:\s+(?:room|space))?\b`, K.i`\b(?:cellar|basement)\s+(?:below|opening|hatch|door)\b|\b(?:in)?to\s+the\s+(?:\w+\s+)?(?:cellar|basement)\b|\btrapped\s+(?:below|downstairs|underneath)\b`, "ground-floor room with old floorboards"],
];
export const dogruKat = (p) => {
  if (!dolu(p) || typeof p.dunya !== "string") return p;
  const ilk = p.dunya.match(/^[^.;]*/)[0], ana = p.sahneler.filter((x) => !x?.yer).map((x) => x?.prompt || "").join(" ");
  const kat = KATLAR.find(([ad, oteki]) => ad.test(ilk.split(",")[0]) && oteki.test(ana));
  return kat ? { ...p, dunya: p.dunya.replace(kat[0], kat[2]).replace(/\ban\s+(?=(?:(?!upstairs)[\w-]+\s+)*?ground-floor)/i, "a ").replace(/\ba\s+(?=upstairs)/i, "an ") } : p;
};

// "The handle painted a green with a small child's silhouette carved near the grip, palm-sized": balta avuç içi kadar, sapı yeşil bir kanca, üstünde bir insan çizildi.
const USTUNDE_KISI = K.gi`,?\s*(?:(?:with|bearing|showing|and)\s+)?an?\s+(?:(?!(?:of|with)\b)[\w’'-]+\s+){0,3}?(?:silhouette|figure|portrait|likeness|face)\s+(?:of\s+[^,;]*?\s+)?(?:carved|engraved|etched|painted|drawn|burned|scratched|embossed)\b[^,;.]*`;
const RESIMLI_ESYA = K.i`\b(?:photo\w*|paint\w*|portrait|picture|poster|statue\w*|sculpture|coin|medal\w*|locket|mask|dolls?|puppet|book|card|stamp|bust|icon|mural|totem|puzzle|frame|drawing)\b`;
const RENK = "red|crimson|scarlet|orange|amber|yellow|golden|green|emerald|turquoise|teal|blue|cobalt|navy|purple|violet|pink|white|black|grey|gray|brown";
export const sadeEsya = (p) => {
  if (!dolu(p) || typeof p.nesne?.tarif !== "string") return p;
  const ad = String(p.nesne.ad || "");
  let t = p.nesne.tarif.replace(new RegExp(`\\b(painted|dyed|colou?red|stained)\\s+an?\\s+((?:bright|dark|deep|pale|faded)\\s+)?(${RENK})(?=\\s*(?:[,;.]|with\\b|and\\b|$))`, "gi"), "$1 $2$3");
  if (!RESIMLI_ESYA.test(ad)) t = t.replace(USTUNDE_KISI, "");
  // Eşyanın boyalı sapı kahramanın tek renkli askısıyla aynı renkteyse model ikisini tek parça yapıyor.
  t = t.replace(new RegExp(`[,;]\\s*(?:the|its)\\s+(?:handle|grip|shaft|hilt|haft)\\s+(?:is\\s+)?(?:painted|dyed|wrapped in)\\s+(?:\\w+\\s+)?(${RENK})\\b(?=\\s*(?:[,;.]|$))`, "gi"), (x, renk) => (new RegExp(`\\b${renk}\\b`, "i").test(p.karakter) ? "" : x));
  return t === p.nesne.tarif || t.split(/\s+/).length < 4 ? p : { ...p, nesne: { ...p.nesne, tarif: t.trim() } };
};

// "his only distinct hue is the green strap" ve "about 1.78 m tall" yazara verilen ölçüdür, çizilecek bir şey söylemez.
const OLCU_SOZU = K.gi`[;,]?\s*(?:and\s+)?(?:his|her|its|the|their)\s+(?:only|single|one|sole)\s+(?:distinct\w*|vivid|bright|notable|accent|striking)?\s*(?:hue|colou?r|accent)\s+(?:is|being|comes?\s+from)\s+[^.;,]*`;
// "His single distinctive color is a deep ochre scarf wrapped loosely around his neck" (170. deneme): ölçü sözüyle birlikte atkı da düşüyordu, ikinci sahnede "the ochre scarf flutters" diye yoktan geliyordu.
// Tarifte başka yerde geçmeyen eşya sade biçimde kalır ("the green strap" zaten anlatılmış eşyadır).
const YALNIZ_RENK = K.i`^(?:red|crimson|scarlet|orange|amber|yellow|gold(?:en)?|green|emerald|turquoise|teal|cyan|blue|cobalt|navy|indigo|purple|violet|magenta|pink|coral|white|black|gr[ae]y|silver|brown|ochre|mustard|rust|copper|maroon|burgundy|olive|lime|hue|colou?r|accent|tone|shade)$`;
const olcudenEsya = (tam, yer, butun) => {
  const esya = tam.replace(/^[^]*?\b(?:is|being|comes?\s+from)\s+/i, "").trim(), ad = esya.split(/\s+(?:wrapped|tied|worn|around|on|in|at|over|under|across|hanging|draped|knotted|with|that|which|from|of)\b/i)[0].match(/([a-z]+)$/i)?.[1] || "";
  if (!/^(?:an?|one|two)\s/i.test(esya) || ad.length < 3 || YALNIZ_RENK.test(ad) || new RegExp(`\\b${ad}`, "i").test(butun.slice(0, yer) + butun.slice(yer + tam.length))) return "";
  const kim = { his: "He", her: "She", its: "It" }[tam.match(/\b(?:his|her|its)\b/i)?.[0].toLowerCase()];
  return /[.!?]\s*$/.test(butun.slice(0, yer)) ? (kim ? ` ${kim} has ${esya}` : "") : `, ${esya}`;
};
const SAYI = "(?:four|five|six|seven|[4-7])";
// "Standing about five foot eight", "6’1” tall", "180 cm" (canlı paketler): boy ölçüsü çizilmez, rakam ve yazı çizdirebilir.
const RAKAM_BOY = tembel(() => new RegExp(`,?\\s*(?:standing\\s+)?(?:at\\s+)?(?:(?:about|around|roughly|approximately|nearly|over)\\s+)?(?:\\b[12][.,]\\d{1,2}\\s*(?:m|met(?:er|re)s?)\\s+tall\\b|\\b1[4-9]\\d\\s*cm(?:\\s+tall)?\\b|\\b${SAYI}[-\\s]+(?:foot|feet)(?:[-\\s]+(?:\\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten|eleven)(?:\\s+inch(?:es)?)?)?(?:\\s+tall)?(?=\\s*(?:,|\\.|with\\b|$))|\\b[4-7]\\s*['’′]\\s*(?:\\d{1,2}\\s*(?:["”″]|''|’’)?)?\\s+tall\\b)`, "gi"));
// "A sharp crack reverberates through the stone walls", "a soft hum filling the air" (canlı paketler): ses çizilmez, "crack" duvara çatlak çizdirir.
const SES_PARCASI = K.gi`(^|[.!?]\s+|,\s*|\s+)(?:(?:and|while|as|with)\s+)?(?:(?:an?|the)\s+|(?=(?:distant|faint|soft|low|deep)\s))(?:[\w-]+\s+){0,2}?(?:(?:hum(?:ming)?|rumble|roar|creak|groan|howl|cry|scream|thud|clang|clank|hiss|thunder)\s+(?:reverberat|echo|resonat|resound|fill|ring|boom|roll)|crack\s+(?:reverberat|echo|resonat|resound|ring))(?:e?s|ing)\b(?![^,.;]*\s(?:as|while|when|until|and)\s)[^,.;]*`;
// "He lets out a cry ringing with joy": sesi çıkaran kişinin cümlesi yarım kalmasın.
const SES_CIKARAN = K.i`\b(?:lets?|letting)\s+(?:[\w-]+\s+)?out$|\b(?:gives?|giving|utters?|uttering|hears?|hearing|releas(?:es?|ing)|makes?|making|emits?|emitting|with|to|at|of|by|from|like|into)$`;
// "The drum emits a deep, powerful vibration that fills the room" (140. deneme): çizilecek bir şey yok, model havada dalga çizer. İlk cümle ve kısa kalan sahne durur.
const SES_VEREN = K.i`^(?:the|his|her|its|an?|each|every)\s+(?:[\w-]+\s+){0,3}?[a-z]+\s+(?:now\s+)?(?:emits|produces|creates|makes|gives\s+off|releases|sends\s+out|lets\s+out)\s+an?\s+(?:[\w-]+,?\s+){0,3}?(?:vibrations?|sounds?|noise|notes?|tones?|booms?|hum|thud|creak|rustle|clatter|crunch|clang|clink|chime|echo|resonance|melody|beat)\b[^.]*\.?$`;
// "Each step creates a soft thud", "the leather creaks softly under his touch", "claws clicking softly on the oak" (302. deneme ve 78 eski cümle): sesin adı karede bir şey çizmez. Ses fiili aynı işin görünen hâline döner, kuyruktaki ses düşer.
const SES_KUYRUGU = K.gi`,?\s+(?:with|creating|causing|making|producing)\s+(?:an?\s+)?(?:(?!(?:crack|hole|dent|mark|cloud|and|of)\b)[\w-]+,?\s+){0,3}?(?:thuds?|creaks?|rumbles?|clangs?|clanks?|clicks?|crunch(?:es)?|thumps?|clatters?|groans?)\b(?:\s+that\s+[^,.;]*)?(?=\s*(?:[,.;]|$|against|into|onto|on\s+the|in\s+the))`;
const SES_FIILI = [
  [K.gi`\b(creak|groan)(s?)\s+and\s+(?:groans?|creaks?)\b|\b(?:creaks?|groans?|crunch(?:es)?|rustles?)\s+and\s+(?=(?:resists?|shudders?|slides?|bends?|vibrates?|splinters?|sways?|strains?|cracks?)\b)`, (_, a, e) => (a ? `${a}${e}` : "")],
  [K.gi`\b(resists?|bends?|sways?|jolts?|shudders?|vibrates?)\s+and\s+(?:creaks?|groans?|rustles?)\b`, (_, a) => a],
  [K.gi`\b((?:grass|grasses|leaves|branches|reeds|foliage|palms?)\s+)rustl(e|es|ing)\b`, (_, a, e) => `${a}sway${{ e: "", es: "s", ing: "ing" }[e.toLowerCase()]}`],
  [K.gi`\brustles?\s+(?=(?:the|his|her|its)\s)`, () => "stirs "], [K.gi`(?<!\b(?:an?|the|soft|faint|dry|loud|quiet)\s+)\brustl(e|es|ing)\b`, (_, e) => `shift${{ e: "", es: "s", ing: "ing" }[e.toLowerCase()]}`],
  [K.gi`\b((?:switch|lever|lock|latch|bolt|lid|clasp|buckle)\s+)clicks\b`, (_, a) => `${a}locks`], [K.gi`\bclick(s?|ing)\s+(?=(?:\w+ly\s+)?(?:on|onto|against|across)\b)`, (_, e) => `tap${e === "ing" ? "ping" : e} `],
  [K.gi`\b((?:boots|sandals|shoes|feet|paws|hooves|footsteps)\s+)thudding\b`, (_, a) => `${a}pounding`], [K.gi`\bthud(s?)\s+(?=(?:\w+ly\s+)?(?:against|into|onto|on)\b)`, (_, e) => `bump${e} `],
  [K.gi`\b(door|gate|lid|hatch|shutters?)(\s+)creak(s?)\b(?=\s+(?:on|slightly|softly|loudly|as)\b)`, (_, a, b, e) => `${a}${b}move${e}`], [K.gi`\b((?:leather|paper|wicker|lattice|cover|tunic|strap)\b(?:\s+[\w-]+){0,2}?\s+)(?:creak|groan)(s?)\b(?=\s+(?:\w+ly\s+)?(?:under|as|beneath)\b)`, (_, a, e) => `${a}bend${e}`],
  [K.gi`\b(stones?\s+)(?:groan|creak)(s?)\s+(?=against\b)`, (_, a, e) => `${a}scrape${e} `], [K.gi`\b(?:creak|groan)(s?)\b(?=\s+(?:\w+ly\s+)?(?:under|as|against|beneath|on|in)\b)`, (_, e) => `strain${e}`], [K.gi`\bclank(ing|s)\s+(?=softly|loudly|lightly|heavily)`, (_, e) => `shift${e} `],
];
const sesiGoster = (c) => {
  const y = SES_FIILI.reduce((t, [r, f]) => t.replace(r, f), c.replace(SES_KUYRUGU, (tam, yer) => (c.slice(0, yer).split(/\s+/).length < 4 ? tam : ""))).replace(/\s+([.,;])/g, "$1").replace(/\bloudly(?=\s|[.,;])/gi, (t, yer, butun) => (/\b(?:moves?|strains?|bends?|shifts?)\s+$/i.test(butun.slice(0, yer)) ? "slightly" : t));
  return y.replace(/(\bstrains?\b[^.;]*,\s+(?:\w+\s+)?)straining\b/i, "$1pulling");
};
export const sessiz = (p) => (!dolu(p) ? p : her(p, (ham) => {
  const hepsi = cumleler(ham).map((c) => (KAMERALI.test(c) || /\b(?:he|she|they|man|woman|boy|girl|soldier)\s+(?:groans?|clicks?)\b/i.test(c) ? c : sesiGoster(c))), az = hepsi.filter((x, i) => !i || !SES_VEREN.test(x)), m = az.length < hepsi.length && az.filter((x) => !KAMERALI.test(x)).length >= 3 ? az.join(" ") : hepsi.join(" ") === cumleler(ham).join(" ") ? ham : hepsi.join(" ");
  const c = cumleler(m).map((x) => {
    if (KAMERALI.test(x)) return x;
    const y = x.replace(SES_PARCASI, (tam, bas, yer) => (SES_CIKARAN.test(x.slice(0, yer)) ? tam : /[.!?]/.test(bas) ? bas : ""));
    // "A sharp crack reverberates through the walls, and he jumps back." cümlesinden "And he jumps back." kalmaz.
    return y === x ? x : y.replace(/^[\s,;]+|\s+(?=[,.;])/g, "").replace(/^(?:and|while|as|when|then)\s+(?=(?:he|she|it|they|his|her|its|their|the|an?)\s)/i, "").replace(/(?:,|\s+and)+\s*([.!?])?$/, "$1");
  });
  const kalan = c.filter((x) => /[a-z]{3}/i.test(x)).map((x) => buyuk(/[.!?]$/.test(x) ? x : `${x}.`));
  return kalan.some((x) => !KAMERALI.test(x)) ? kalan.join(" ") : m;
}));
export const olcusuz = (p) => {
  if (typeof p?.karakter !== "string") return p;
  const k = p.karakter.replace(OLCU_SOZU, (tam, yer, butun) => olcudenEsya(tam, yer, butun)).replace(RAKAM_BOY, "").trim();
  return k === p.karakter || k.split(/\s+/).length < 12 ? p : { ...p, karakter: k };
};

// "The green strap on his axe glints": askı adamın göğsündedir, baltaya yazılınca sap yeşil bir kayışa döndü.
const TAKILAN = K.i`^(?:the|his|her)\s+(?:[\w-]+\s+){0,2}?(strap|belt|scarf|sash|ribbon|shawl|harness|bandana|tie)\s+(?:on|around|of)\s+(?:his|her|the)\s+(?:[\w-]+\s+){0,2}?([\w-]+)\s+\w+`;
export const yerindekiAski = (p) => {
  const esya = String(p?.nesne?.ad || "").toLowerCase().match(/[a-z]+\s*$/)?.[0];
  return !dolu(p) || !esya ? p : her(p, (m) => {
    const c = cumleler(m);
    return c.filter((x, i) => { const [, aski, neyin] = x.match(TAKILAN) || []; return !i || !aski || neyin.toLowerCase() !== esya || !new RegExp(`\\b${aski}\\b`, "i").test(p.karakter); }).join(" ");
  });
};

// "the lost necklace lies on the left": filmde aranan kolye dünya tarifinde yerde duruyordu (90. deneme), her sahnede kahramanın önünde çizilirdi. Kayıp eşya dünyada yatmaz;
// bulunduğu sahne onu kendisi söyler. "The lost city", "the hidden valley" yerdir, kalır.
const KAYIP_ESYA = K.gi`(^|[.;,]\s+)(?:and\s+)?(?:the|an?|his|her)\s+(?:lost|missing|stolen|vanished)\s+(?:[\w-]+\s+){0,2}?(?:necklace|ring|bracelet|brooch|keys?|wallet|purse|bag|letter|note|photo(?:graph)?|watch|coins?|diamond|jewels?|ticket|phone|toy|doll|teddy|book|map|child|boy|girl|dog|puppy|cat|kitten|lamb)\s+(?:lies|lay|stands|sits|rests|hangs|is|waits)\b[^.;,]*(?=[.;,]|$)`;
export const kayipEsya = (p) => {
  if (typeof p?.dunya !== "string") return p;
  const d = p.dunya.replace(KAYIP_ESYA, "$1").replace(/([.;,])\s*(?:[;,]\s*)+/g, "$1 ").replace(/^[\s;,.]+|[\s;,]+$/g, "").replace(/,\s*\./g, ".").replace(/\s+/g, " ").replace(/(^|\.\s+)(?:and\s+)?([a-z])/g, (_, b, h) => b + h.toUpperCase());
  return d === p.dunya || d.split(/\s+/).length < 10 ? p : { ...p, dunya: d };
};
// Siyah beyaz filmde "one single emerald green silk tie" (90. deneme): kare siyah beyaz isteniyor, kravat yeşil; biri ötekini bozuyor, renk sahneden sahneye gelip gidiyordu. Rengin yerine tonu yazılır.
const RENK_SOZU = K.gi`\b(?:(?:bright|vivid|rich|faded|muted|soft|warm|royal|navy|forest|olive|brick|mustard|burnt|sky|emerald|rust|(deep|dark)|light|pale)[\s-]+)*(red|crimson|scarlet|green|emerald|teal|turquoise|blue|navy|yellow|mustard|purple|violet|pink|burgundy|maroon|magenta|cyan|lavender|brown|beige|golden|amber|orange(?=\s+(?:[\w-]+\s+)?(?:scarf|jacket|coat|shirt|dress|vest|hat|cap|bandana|tie|sweater|gloves?|boots|cloth|wool|silk|cotton|leather|plastic|light|glow|flames?|sky|sunset|lamp|lantern|car|truck|boat|umbrella|blanket|fur|hair|stripes?)\b))(?=[\s-]+[a-z])`; // "peels an orange" meyvedir
export const renksiz = (p, stil) => {
  if (!/black and white/i.test(stil?.gorsel || "") || stil.karakter) return p;
  const tonu = (x, koyu, renk, yer, butun) => (/^[\s-]+(?:[\w-]+\s+)?(?:lamps?|lights?|lanterns?|glow\w*|neon|flames?|sparks?|beams?)\b/i.test(butun.slice(yer + x.length)) ? "pale"
    : koyu || (/^(?:navy|burgundy|maroon|brown|purple|crimson|red|green|blue)$/i.test(renk) && !/\b(?:light|pale|bright|sky|emerald|soft|faded)\b/i.test(x)) ? "dark" : "pale");
  const cevir = (m) => (typeof m !== "string" ? m : m.replace(RENK_SOZU, tonu).replace(/\b(dark|pale)(?:,?\s+(?:and\s+)?\1)+\b/gi, "$1").replace(/\b(a)n(?=\s+(?:dark|pale)\b)/gi, "$1"));
  // Eşyanın ve yan kişinin adı da aynı çevrimden geçer: adı sahnede arayan kurallar onu yine bulur.
  const adli = (k) => (k ? { ...k, ad: cevir(k.ad), tarif: cevir(k.tarif) } : k);
  return { ...p, karakter: cevir(p.karakter), ikinci: adli(p.ikinci), ucuncu: adli(p.ucuncu), nesne: adli(p.nesne), dunya: cevir(p.dunya), sahneler: (p.sahneler || []).map((x) => ({ ...x, prompt: cevir(x?.prompt), ...(x?.ara ? { ara: cevir(x.ara) } : {}), ...(x?.yer ? { yer: cevir(x.yer) } : {}) })) };
};

// "She wears a short-sleeved linen shirt", sahne "her cobalt blue shirt" (262. deneme): rengi tarifte yazmayan gömlek her sahnede başka renge boyanır. Rengini sahne söylüyorsa o, söylemiyorsa kumaşının kendi rengi yazılır.
const DUZ_RENK = K.i`\b(?:red|crimson|scarlet|burgundy|maroon|orange|amber|ochre|yellow|gold(?:en)?|mustard|green|olive|emerald|teal|turquoise|blue|navy|cobalt|indigo|purple|violet|lavender|pink|magenta|white|ivory|cream|beige|tan|brown|silver|gr[ae]y|charcoal|black|khaki)\b`, KUMAS_RENKLI = tembel(() => new RegExp(`${DUZ_RENK.source}|\\bcolou?r\\w*|rainbow|\\b(?:cyan|saffron|rust|copper|mint|coral|plum|sand|camel|denim|wine|lilac|peach|bronze|terracotta|slate|sage|natural|undyed|dark|light|pale|bright|floral|striped|checked|checkered|plaid|patterned|tartan|camouflage|transparent)\\b`, "i"));
const RENKSIZ_GIYSI = K.i`\b(wears|wearing|dressed\s+in)\s+(an?)\s+((?:[\w-]+,?\s+){0,4}?)((?:(?:linen|cotton|wool(?:en)?|silk|leather)\s+)?)(shirt|tunic|blouse|dress|gown|overcoat|coat|jacket|sweater|cardigan|robe)\b(?=\s*(?:[,.;]|$|with\b|and\b|over\b))([^.;,]*)`, KUMAS_RENGI = { linen: "cream", cotton: "pale grey", wool: "charcoal grey", woolen: "charcoal grey", silk: "ivory", leather: "dark brown" };
export const giysininRengi = (p) => {
  const boya = (tarif, kendi) => {
    const [, , , once, kumas, giysi, sonra] = String(tarif || "").match(RENKSIZ_GIYSI) || [];
    if (!giysi || KUMAS_RENKLI.test(`${once} ${kumas} ${sonra.split(/\b(?:and|over|under|beneath)\b/i)[0]}`)) return tarif;
    // "The boy pulls his red shirt", "He sews the blue shirt on the table", "takes the red coat off the hanger": renk başkasının ya da elindeki giysinindir. Yalnız kahramanın kendi giydiği sayılır.
    const onun = /\b(?:woman|girl|she|her|lady|mother|grandmother)\b/i.test(String(tarif)) ? "her" : "his", baskasi = (z) => { const x = z.replace(new RegExp(`\\b(?:${String(tarif).split(",")[0].match(/\b(?:wom[ae]n|m[ae]n|boy|girl)\b/gi)?.join("|") || "hero"})\\b`, "gi"), ""); return [BASKA_KADIN, BASKA_ERKEK, BASKA_BELIRSIZ].some((r) => r.test(x)) || [p.ikinci?.ad, p.ucuncu?.ad].some((k) => k && new RegExp(`\\b${String(k).trim().split(/\s+/).at(-1)}\\b`, "i").test(x)); };
    const renkli = new RegExp(`\\b${onun}\\s+(?:own\\s+)?((?:(?:deep|dark|light|pale|bright|cobalt|navy|forest|mustard|burnt|charcoal|olive|royal|sky|cream|emerald)\\s+)?${DUZ_RENK.source})\\s+(?:[\\w-]+\\s+)?${giysi}\\b`, "i");
    const diyen = (Array.isArray(p.sahneler) ? p.sahneler : []).flatMap((x) => cumleler(x?.prompt)).filter((z) => renkli.test(z)), soz = diyen.find((z) => !baskasi(z))?.match(renkli)[1];
    if (!soz && diyen.length) return tarif; // kimin giysisi olduğu belli değil
    if (soz && !kendi) return tarif;
    const renk = soz?.toLowerCase() || KUMAS_RENGI[kumas.trim().toLowerCase()];
    return renk ? tarif.replace(RENKSIZ_GIYSI, (t, giyer, bir, o, k, g, s) => `${giyer} ${o || !/^[aeiou]/i.test(renk) ? (o ? bir : "a") : "an"} ${o}${renk} ${k}${g}${s}`) : tarif;
  };
  return !p?.karakter ? p : { ...p, karakter: boya(p.karakter, true), ...(p.ikinci?.tarif ? { ikinci: { ...p.ikinci, tarif: boya(p.ikinci.tarif, false) } } : {}) };
};
// Tarifte "dark gray canvas trousers", sahnede "his navy blue trousers" (319. deneme): pantolon bir karede gri, ötekinde laciverttir. O giysiyi tek kişi giyiyorsa rengi hep tarifindeki renktir; yakın renk ("cream", "white") çelişki sayılmaz.
const CELISEN_GIYSI = tembel(() => new RegExp(`\\b(his|her)\\s+((?:(?:deep|dark|light|pale|bright|faded|forest|royal|sky|burnt)\\s+)?${DUZ_RENK.source}(?:[\\s-]+(?:blue|green|grey|gray|red|brown|white|yellow))?)\\s+((?:[\\w-]+\\s+)?)(shirt|blouse|dress|gown|overcoat|coat|jacket|sweater|cardigan|robe|tunic|trousers|pants|jeans|skirt|boots|scarf|apron|vest|hat|cap|cloak|gloves|shawl|overalls|uniform|suit|hoodie|kimono)\\b`, "gi"));
const RENK_ESI = { navy: "blue", cobalt: "blue", indigo: "blue", crimson: "red", scarlet: "red", burgundy: "red", maroon: "red", emerald: "green", olive: "green", gray: "grey", charcoal: "grey", silver: "grey", ivory: "white", cream: "white", golden: "gold", khaki: "tan", beige: "tan", mustard: "yellow", ochre: "yellow", amber: "orange", turquoise: "teal", lavender: "purple", violet: "purple" };
const USTUNU_DEGISEN = K.u`(?<!\p{L})(?:giy(?:er|in|ip|di|mek|ecek)\p{L}*|üstünü\s+değiş\p{L}*|kılık\p{L}*|kostüm\p{L}*|boyar|boyuyor|boyalı)(?!\p{L})`;
export const giysiCelismez = (p) => {
  if (!dolu(p) || !p.karakter || p.sahneler.some((x) => USTUNU_DEGISEN.test(String(x?.olay || "").toLocaleLowerCase("tr")))) return p;
  const kisiler = [p.karakter, p.ikinci?.tarif, p.ucuncu?.tarif].map((x) => String(x || "")), renkleri = (x) => (x.match(new RegExp(DUZ_RENK.source, "gi")) || []).map((r) => RENK_ESI[r.toLowerCase()] || r.toLowerCase());
  return her(p, (m) => m.replace(CELISEN_GIYSI, (t, onun, renk, kumas, giysi) => {
    const giyen = kisiler.filter((k) => new RegExp(`\\b${giysi}\\b`, "i").test(k)), once = giyen.length === 1 && giyen[0].match(new RegExp(`((?:[\\w-]+\\s+){1,5})${giysi}\\b`, "i"))?.[1];
    const asil = once && once.match(new RegExp(`(?:(?:deep|dark|light|pale|bright|faded|forest|royal|sky|burnt)\\s+)?${DUZ_RENK.source}(?:[\\s-]+${DUZ_RENK.source})?`, "i"))?.[0];
    return !asil || renkleri(renk).some((r) => renkleri(once).includes(r)) ? t : `${onun} ${asil} ${kumas}${giysi}`;
  }));
};
// "The old man appears on the screen through a video call ... him and the old man both whole in the frame" (321. deneme): arayan telefonun ekranındadır, kare onu odada duran ikinci kişi gibi çiziyordu. Ekran izleyiciye döner, kişi yalnız onun içindedir.
const CAM_ISI = "(?:appears?|smiles?|waves?|speaks?|talks?|laughs?|grins?|cries|weeps|blinks?|nods?|sings?|beams?|winks?|stares?\\s+(?:back|out)|looks?\\s+(?:back|out)|is\\s+(?:seen|visible|shown)|glows?|flickers?|fills?)";
const CAM_ADI = "(?:the|his|her|an?)\\s+(?:[\\w'’-]+\\s+){0,2}?(?:screen|monitor|tablet|television|tv|video\\s+call|display)\\b";
export const ekrandakiKisi = (m, adlar, onun) => {
  const c = cumleler(m), k = c.findIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z));
  for (const ham of k > 0 ? adlar : []) {
    const ad = String(ham || "").trim().replace(/^the\s+/i, ""), i = ad ? c.findIndex((z) => new RegExp(`\\bthe\\s+${ad}\\b`, "i").test(z)) : -1;
    if (i < 0 || i === k) continue;
    const ek = c[i].match(new RegExp(`\\bthe\\s+${ad}(?:['’]s\\s+(?:[\\w-]+\\s+){0,2}?(?:face|image|smile))?\\s+(?:\\w+ly\\s+)?${CAM_ISI}(?:\\s+(?!(?:at|to|towards?)\\b)[\\w'’-]+){0,6}?\\s+(?:(?:on|through|from|inside|in|across)\\s+)?${CAM_ADI}|\\bthe\\s+${ad}\\s+(?:\\w+ly\\s+)?${CAM_ISI}\\s+(?:at|to)\\s+(?:him|her|them)\\s+(?:through|from)\\s+${CAM_ADI}`, "i"));
    if (!ek) continue;
    const cihaz = (m.match(/\b(?:smartphone|cell ?phone|phone|tablet|laptop|computer|television|tv)\b/i) || ["device"])[0].toLowerCase();
    c[k] = `Over-the-shoulder medium shot from behind ${onun === "her" ? "her" : "him"}, eye-level, gentle push-in, the lit ${cihaz} screen clear in the middle of the frame with the ${ad} inside it.`;
    c.splice(i + 1, 0, `Only the ${ad}'s head and shoulders show, small, inside the lit ${cihaz} screen.`);
    return c.join(" ");
  }
  return m;
};
// "Arayan kişi aslında kendi yaşlılığıydı" (321. deneme): yaşlı adam kahramanın ta kendisidir ama kaşındaki yara izi ve göz rengi tarifinde yoktu, izleyici onu yabancı sanar. Kahramanın değişmeyen izi öteki yaşına da yazılır. "The same" denmez: öyle başlayan parça uzun tarifte ilk atılan olur.
const BASKA_YASI = K.u`(?<!\p{L})kendi\s+(?:(?:yaşlılı[gğ]|gençli[gğ]|çocuklu[gğ])[ıiuü](?:y[dm][ıiuü]\p{L}*|dır|dir|dur|dür)|(?:yaşlı|genç|çocuk|gelecekteki|geçmişteki)\s+(?:h[aâ]li(?:y[dm]i\p{L}*|dir|yle|n[ei])|yüzü\p{L}*|kendisi\p{L}*))(?!\p{L})`, DEGISMEZ_IZ = K.gi`\b(?:(?:a|an|the)\s+)?((?:[\w-]+\s+){0,2}?(?:scar|birthmark|mole|dimple|cleft\s+chin|freckles)\b[^,;.]*)|\b((?:[\w-]+\s+)?(?:blue|green|brown|hazel|gr[ae]y|amber|dark|black)\s+eyes)\b`;
export const kendininYasi = (p) => {
  if (!dolu(p) || !p.karakter || !p.ikinci?.tarif) return p;
  const soz = [p.kurgu?.final, ...p.sahneler.flatMap((x) => [x?.olay, x?.seslendirme])].join(" . ").toLocaleLowerCase("tr"), cins = (t) => (turu(t).match(/\b(man|boy|woman|girl|lady)\b/i)?.[1] || "").toLowerCase().replace("boy", "man").replace(/girl|lady/, "woman");
  if (!BASKA_YASI.test(soz) || !cins(p.karakter) || cins(p.karakter) !== cins(`${p.ikinci.ad} ${p.ikinci.tarif}`)) return p;
  const izler = [...String(p.karakter).matchAll(DEGISMEZ_IZ)].map((m) => (m[1] || m[2]).trim()).filter((x) => !new RegExp(`\\b${x.match(/\b(?:scar|birthmark|mole|dimple|chin|freckles|eyes)\b/i)[0]}\\b`, "i").test(p.ikinci.tarif)).slice(0, 2);
  const [bas, ...son] = String(p.ikinci.tarif).replace(/[.\s]+$/, "").split(/,\s*/);
  return izler.length ? { ...p, ikinci: { ...p.ikinci, tarif: `${[bas, ...izler, ...son].join(", ")}.` } } : p;
};
const ALET = "(?:axe|hatchet|hammer|sledgehammer|mallet|pickaxe|crowbar|bat|club|shovel)";
// "He spots a small hand reaching through the broken beam gap": beş saniye bakan adam çizildi, el hiç görünmedi. Uzanan ele uzanılır.
const UZANAN_EL = K.i`^(he|she)\s+(?:(?:\w+ly|then)\s+)?(?:spots|sees|notices|finds|discovers)\s+(an?|the|one)\s+((?:[\w’'-]+\s+){0,3}?hand)\s+((?:reach|stretch|stick|pok|com|wav)ing\s+[^.,;]*)`;
// "Mira's small hand clutches his wrist, pulling him upward toward the attic opening": beş yaşındaki çocuk yetişkini yukarı çekemez.
const KUCUK = K.i`\b(?:[2-9]|10|two|three|four|five|six|seven|eight|nine|ten)[- ]years?[- ]old\b|\b(?:toddler|little (?:boy|girl))\b`;
const YETISKINI_CEKER = K.i`^([^.]*?\b(?:hands?|fingers|arms?)\s+(?:clutch|grip|grab|hold|grasp|clasp)\w*\s+[^,.;]*),\s*(?:pull|haul|lift|drag|hoist)ing\s+(?:him|her|the\s+man|the\s+woman)\s+(?:up|out|onto|to\s+safety|over|upward|free)\b[^.;]*(?=[.;]|$)`;
export const ulasilanEl = (p) => {
  if (!dolu(p)) return p;
  const cocuk = [p.ikinci, p.ucuncu].some((k) => KUCUK.test(String(k?.tarif || ""))) && !KUCUK.test(String(p.karakter));
  return her(p, (m) => {
    const c = cumleler(m), el = c[0]?.match(UZANAN_EL);
    if (el) {
      c[0] = `${buyuk(el[1])} reaches out and grips ${/^an?$/i.test(el[2]) ? "the" : el[2]} ${el[3]} ${el[4]}, ${/^she$/i.test(el[1]) ? "her" : "his"} arm fully stretched.`;
      const k = c.findLastIndex((x) => KAMERALI.test(x));
      if (k > 0) c[k] = "Waist-up medium shot, 50mm lens, eye-level, gentle push-in, his face and both hands in the frame.".replace("his", /^she$/i.test(el[1]) ? "her" : "his");
    }
    const ceken = cocuk ? c[0]?.match(YETISKINI_CEKER) : null, is = ceken ? c.findIndex((x, i) => i && /^(?:he|she)\s+(?!is\b|feels\b)[a-z]+/i.test(x) && !KAMERALI.test(x)) : -1;
    if (ceken) { c[0] = `${ceken[1]}.`; if (is > 0) c.unshift(...c.splice(is, 1)); }
    return c.join(" ");
  });
};

// Baltayı savuran adama "A tracking shot ... keeps pace with the action" yazılmıştı: hedef kadrajda yoktu, adam boşa sallayıp kameraya döndü. Vuruşta
// kamera yandadır, vurulan şey karededir.
const ISLAK_BAS = "(?:(?:soaked|drenched|[\\w-]+-deep\\s+in\\s+[^,.]{3,30}),\\s+)?";
const VURUR = tembel(() => new RegExp(`^${ISLAK_BAS}(?:he|she)\\s+(?:\\w+ly\\s+)?(?:swings?|strikes?|hits|chops?|hacks?|smash(?:es)?|slams?|drives?|hammers?|brings?|raises?|lifts?)\\b[^.]*\\b${ALET}\\b`, "i"));
const HEDEF = K.i`\b(?:strik|hit|chop|smash|hack|slam|driv|bit|bur(?:y|i)|sink|sunk|split|crash|cut)\w*\s+(?:(?:into|at|against|through|down on|in|on)\s+)?the\s+((?:[\w-]+\s+){0,2}?(?:beam|door|wall|lock|padlock|chain|rock|boulder|wood|timber|planks?|boards?|ice|trunk|log|post|window|gate|hatch|ceiling|roof|floorboards?|lid|stone|pillar|ladder))\b`;
const SAVRULAN = K.i`\bswings?\b[^.]*?\b(?:toward|into|against|at|onto)\s+the\s+((?:[\w-]+\s+){0,2}?(?:beam|door|wall|lock|padlock|chain|rock|boulder|timber|planks?|boards?|ice|trunk|log|post|window|gate|hatch|ceiling|roof|floorboards?|lid|pillar))\b`;
// "Waist-deep in the water, he strikes the broken ceiling repeatedly" (93. deneme): önceki sahnede balta vardı, burada anılmıyor; adam tavana eliyle vururdu.
const ALETSIZ = tembel(() => new RegExp(`^${ISLAK_BAS}(?:he|she)\\s+(?:\\w+ly\\s+)?(?:strikes?|hits|chops?|hacks?|smash(?:es)?|pounds|hammers|batters)\\s+(?:at\\s+)?the\\s+(?![^.]*\\b(?:with|using|fists?|shoulder|foot|feet|hands?|palms?|ball|drum|gong|bell|keys)\\b)`, "i"));
export const aletiElinde = (p) => {
  const ad = String(p?.nesne?.ad || "");
  if (!dolu(p) || !new RegExp(`\\b${ALET}$`, "i").test(ad.trim())) return p;
  const anan = p.sahneler.map((x) => new RegExp(`\\b${ALET}\\b`, "i").test(cumleler(x?.prompt).filter((c) => !KAMERALI.test(c)).join(" ")));
  return her(p, (m, i) => (anan[i] || !anan.slice(0, i).some(Boolean) || !ALETSIZ.test(m) ? m : m.replace(/^([^.]*)\./, `$1, ${ad} in both hands.`)));
};
// "The wooden ceiling stands on the right": tavanın sağı solu olmaz, model sağa duvar gibi dikiyor. "The horizon lies on the left" (86. deneme), "the court floor" da öyle; kırık zemin yerini söyler.
const TAVAN_YANDA = K.gi`(^|[;,.]\s*)(?:and\s+)?the\s+(?:(?!(?:broken|cracked|collapsed|flooded|sunken)\b)[\w-]+\s+){0,2}?(?:ceiling|rafters|sky|horizon|ground|floor)\s+(?:stands?|lies|sits|rests?|is)\s+on\s+the\s+(?:left|right)(?:\s+side)?\s*(?=[,;.]|$)`;
export const tavanYukarida = (p) => {
  const sil = (x) => { const y = String(x).replace(TAVAN_YANDA, (_, b) => (b.trim() === "." ? "." : "")).replace(/([.;,])\s*(?=[.;,])/g, "").replace(/^[\s,;.]+/, "").replace(/(^|[.!?]\s+)([a-z])/g, (_, b, h) => b + h.toUpperCase()); return y === x ? x : y; };
  if (!dolu(p)) return p;
  return { ...her(p, (m) => (m.search(TAVAN_YANDA) >= 0 ? sil(m) : m)), ...(typeof p.dunya === "string" && p.dunya.search(TAVAN_YANDA) >= 0 ? { dunya: sil(p.dunya) } : {}) };
};
// "Interior of a rustic seaside workshop ... The workshop stands on the right" (41, 57, 61. denemeler): içinde durulan yer kendi sağında olmaz, model atölyenin içine
// ikinci bir atölye diker. "The deck of a galley ... the ship stands on the right" (91) da öyle. Başka gemi, komşu ev kalır.
const ICI = K.i`^(?:the\s+|an?\s+)?interior\s+of\s+(?:the\s+|an?\s+)?((?:(?!(?:with|in|at|under|filled|lit|during|on|near|by|of|where|overlooking|inside)\b)[\w'’-]+\s*)+)`, GUVERTE = K.i`^(?:the\s+|an?\s+)?(?:[\w-]+\s+){0,4}?deck\s+of\b`;
const kendiYaniKalibi = (dunya) => {
  const ilk = dunya.split(/[,.;]/)[0].trim(), ad = GUVERTE.test(ilk) ? "ship|galley|vessel|boat|ferry|trawler|sailboat|yacht|deck" : ilk.match(ICI)?.[1].trim().split(/\s+/).at(-1).replace(/[^\w-]/g, "");
  // "Interior of a stone forge ... the glowing forge stands on the right" ocaktır: adı yerin adıyla aynı olan eşya kalır.
  return ad && !/^(?:forge|bar|stage|altar|booth)$/i.test(ad) ? new RegExp(`(^|[;,.]\\s*)(?:and\\s+)?the\\s+(?:(?!(?:other|second|next|opposite|enemy|distant|neighbou?r\\w*|rescue|small|toy|model|adjacent)\\b)[\\w-]+\\s+){0,2}?(?:${ad})\\s+(?:stands?|lies|sits|rests?|looms|rises|is)\\s+on\\s+the\\s+(?:left|right)(?:\\s+side)?\\s*(?=[,;.]|$)`, "gi") : null;
};
export const kendiYani = (p) => {
  const d = typeof p?.dunya === "string" ? p.dunya : "", kalip = d && kendiYaniKalibi(d);
  if (!kalip || d.search(kalip) < 0) return p;
  const y = d.replace(kalip, (_, b) => (b.trim() === "." ? "." : "")).replace(/([.;,])\s*(?=[.;,])/g, "").replace(/^[\s,;.]+/, "").replace(/(^|[.!?]\s+)([a-z])/g, (_, b, h) => b + h.toUpperCase());
  return y.trim().length > 20 ? { ...p, dunya: y } : p;
};
export const vurulanKarede = (p) =>
  !dolu(p) ? p : her(p, (m) => {
    const c = cumleler(m), k = c.findLastIndex((x) => KAMERALI.test(x) && /\bshot\b|\bframing\b/i.test(x));
    if (k < 1) return m;
    const hedef = VURUR.test(c[0]) ? (c.slice(0, k).join(" ").match(HEDEF) || c[0].match(SAVRULAN))?.[1] : "", ona = /\bshe\b/i.test(c[0]) ? "her" : "him";
    if (hedef && !/\bclose-?up\b/i.test(c[k])) c[k] = `Medium wide shot from the side, 35mm lens, eye-level, gentle push-in, the ${hedef.toLowerCase()} ${/\b(?:ceiling|roof)$/i.test(hedef) ? `just above ${ona} and in the frame` : `right in front of ${ona} and fully in the frame`}.`;
    return c.join(" ");
  });

// Bel boyu suda beş yaşındaki kız adamın yanında ayakta duramaz: boyu yetmez. Yetişkinle aynı karede, derin suda duran küçük çocuk kucaktadır; ses de "suyun
// üstüne taşıdı" diyordu. Kucağı dolu adam aynı anda balta tutmaz.
const KUCAKTA = K.i`\b(?:carr(?:y|ies|ying)|lift(?:s|ing)?|hold(?:s|ing)?|hoist(?:s|ing)?|cradl(?:es|ing)|hug(?:s|ging)?|on (?:his|her) (?:arm|shoulders?|back|hip))\b`;
const COCUK_ADI = K.i`\b(boy|girl|child|toddler|son|daughter|baby|grandson|granddaughter)\b`;
export const kucaktaki = (p) => {
  const cocuk = [p?.ikinci, p?.ucuncu].find((k) => KUCUK.test(String(k?.tarif || "")) && COCUK_ADI.test(String(k?.ad || "")));
  if (!dolu(p) || !cocuk || KUCUK.test(String(p.karakter)) || !/\b(?:man|woman|father|mother|grand\w+|he|she|his|her)\b/i.test(p.karakter)) return p;
  const ad = String(cocuk.ad).replace(/^(?:the|an?|his|her)\s+/i, ""), kim = /\b(?:woman|she|her|mother|grandmother)\b/i.test(p.karakter) ? ["She", "her"] : ["He", "his"], onun = /\b(?:girl|daughter|granddaughter)\b/i.test(`${ad} ${cocuk.tarif}`) ? "her" : "his";
  const alet = new RegExp(`\\b(?:${ALET.slice(3, -1)}|rope|saw)\\b`, "i"), derinde = (y) => /^(?:neck|chest|waist)$/.test(derinligi(y));
  let tasinan = false;
  const yeni = her(p, (m, i, x) => {
    const c = cumleler(m), anan = c.filter((y) => new RegExp(`\\b${ad}\\b(?!['’]s?\\s+(?:cry|voice|name))`, "i").test(y) && !KAMERALI.test(y));
    if (!anan.length || !(derinde(m) || (!x.yer && derinde(p.dunya))) || anan.some((y) => KUCAKTA.test(y)) || UZANAN_EL.test(c[0])) return m;
    tasinan = true;
    const kalan = c.slice(1).filter((y) => KAMERALI.test(y) || !(alet.test(y) || YETISKINI_CEKER.test(y) || /\b(?:clutch|grip|grab|grasp|clasp)\w*\b/i.test(y)));
    return [`${kim[0]} carries the ${ad} high on one arm above the water, wading forward step by step.`, `The ${ad}'s arms are wrapped around ${kim[1]} neck, ${onun} legs clear of the water.`, ...kalan.filter((y) => !/\brise together\b/i.test(y))].join(" ");
  });
  // Kolları boyna dolanan kızın elinde bir de oyuncak tavşan çizilirse üçüncü el çıkar.
  const eldeki = (k) => (k === cocuk ? { ...k, tarif: k.tarif.replace(/,\s*(?:and\s+)?(?:clutching|holding|hugging|carrying|gripping|cradling)\s+[^,.;]*/gi, "") } : k);
  return tasinan ? { ...yeni, ikinci: eldeki(p.ikinci), ucuncu: eldeki(p.ucuncu) } : p;
};

// Göğüsten geçen kayış üç sahnede üç ayrı biçim aldı, biri baltanın sapına geçti (denetim, 60 kare). Çantası, kılıfı ya da aleti olmayan kayış atkı olur.
const KAYIS = K.i`\b((?:(?:bright|deep|dark|pale|faded|single|one|vivid)\s+){0,2}(?:red|crimson|scarlet|orange|amber|yellow|green|emerald|turquoise|teal|blue|cobalt|purple|violet|pink|white)\s+)(?:(?:leather|canvas|nylon|cloth|fabric)\s+)?(?:strap|sash|harness|band)\s+(?:(?:slung|worn|running|crossing|tied)\s+)?(?:diagonally\s+)?(?:across|over)\s+(his|her)\s+(?:chest|shoulders?|torso)`;
const ASILAN = K.i`\b(?:bag|satchel|quiver|guitar|rifle|bow|sheath|holster|backpack|pouch|camera|drum|parachute|seat ?belt|sword)\b`;
export const kayissiz = (p) =>
  typeof p?.karakter !== "string" || !KAYIS.test(p.karakter) || ASILAN.test(`${p.karakter} ${dolu(p) ? p.sahneler.map((x) => x?.prompt).join(" ") : ""}`)
    ? p
    : { ...her(dolu(p) ? p : { ...p, sahneler: [] }, (m) => m.replace(/\b(the|his|her)\s+((?:\w+\s+)?)(?:strap|sash|harness)\b/gi, "$1 $2scarf")), ...(dolu(p) ? {} : { sahneler: p.sahneler }), karakter: p.karakter.replace(KAYIS, "$1wool scarf around $2 neck") };

/** paketDogrula bu sırayla uygular: önce olmayan şeyler düşer, sonra kalan metin ölçülür. */
// "He pulls the grandfather and the dog close on the sand, one arm around each of them ... Waist-up medium shot" (98. deneme): ayakta duran adamın kolu yerdeki köpeğe
// yetişmez, köpek göğüs boyunda çizilir. Çocuğa ve hayvana sarılan diz çöker; yetişkine sarılan ayaktadır, hayvan bacağına yaslanır ve çekim dize iner.
const SARILAN_HAYVAN = "dog|puppy|hound|wolf|goat|sheep|lamb|fox|cat";
const IKISINE = tembel(() => new RegExp(`^(.*?)\\s+(?:pulls|draws|gathers|holds)\\s+(the\\s+(?:[\\w-]+\\s+){0,3}?[\\w-]+)\\s+and\\s+(the\\s+(?:[\\w-]+\\s+){0,3}?[\\w-]+)\\s+close(\\s+(?:on|in|at|by)\\s+the\\s+[^,.;]{3,40})?,\\s+one\\s+arm\\s+around\\s+each(?:\\s+of\\s+them)?\\s*\\.$`, "i"));
const TEKINE = tembel(() => new RegExp(`^(he|she)\\s+(pulls|draws|gathers|holds)\\s+(the\\s+(?:(?!and\\b)[\\w-]+\\s+){0,3}?(?:${SARILAN_HAYVAN}))\\s+close(\\s+on\\s+the\\s+[^,.;]{3,40})(,[^.;]+)?\\.$`, "i"));
const HAYVAN_SONU = tembel(() => new RegExp(`\\b(?:${SARILAN_HAYVAN})$`, "i")), KUCUK_KISI = K.i`\b(?:boy|girl|child|kid|son|daughter|grandson|granddaughter|grandchild|toddler)$`;
const COKTU = K.i`\b(?:kneel\w*|knelt|crouch\w*|squat\w*|sits?|sitting|seated|on (?:his|her|their|one) knees?|on all fours|lower(?:s|ing) (?:him|her)self)\b`; // "the backpack lies nearby" eşyadır
export const yerdekineSarilan = (p) => !dolu(p) ? p : her(p, (metin) => {
  if (COKTU.test(metin)) return metin;
  const c = cumleler(metin), bas = String(p.karakter || "").split(",")[0], onun = /\b(?:woman|girl|lady)\b/i.test(bas) ? "her leg" : /\b(?:man|boy)\b/i.test(bas) ? "his leg" : "their legs";
  let genis = false;
  const yeni = c.map((x) => {
    const tek = x.match(TEKINE);
    if (tek) return `${tek[1]} kneels${tek[4]}, ${tek[2].toLowerCase().replace(/s$/, "ing")} ${tek[3]} close${tek[5] || ""}.`;
    const iki = x.match(IKISINE);
    if (!iki || HAYVAN_SONU.test(iki[2]) === HAYVAN_SONU.test(iki[3])) return x;
    const [hayvan, kisi] = HAYVAN_SONU.test(iki[2]) ? [iki[2], iki[3]] : [iki[3], iki[2]], yer = iki[4] || "";
    if (KUCUK_KISI.test(kisi) && !/\b(?:boy|girl|child)\b/i.test(bas)) return `${iki[1]} kneels${yer}, pulling ${kisi} and ${hayvan} close, one arm around each of them.`;
    genis = true;
    return `${iki[1]} pulls ${kisi} into a hug${yer}, and ${hayvan} leans against ${onun}.`;
  });
  return yeni.every((x, i) => x === c[i]) ? metin : genis ? yeni.join(" ").replace(BEL_USTU, (x) => `${/^[A-Z]/.test(x) ? "M" : "m"}edium wide`) : yeni.join(" ");
});
// "Falls rapidly into the abyss ... eyes searching the void" kuyunun başında (99. deneme), "leaps across the massive void" yıkık köprüde: model boşluğu uzay ya da
// deniz çukuru diye çizer. Kuyusu, köprüsü, uçurumu olan filmde boşluk kendi adıyla yazılır; uzay, su altı ve masal kapısı filmlerinde söz yerindedir.
// "A void in his chest", "the void of his phone" ve dağ kulübesinin içinde bakılan boşluk da kalır (denetimin ters örnekleri).
const BOSLUK = K.gi`\b(the|an?)\s+((?:(?:dark|deep|black|misty|foggy|massive|huge|vast|empty|yawning|endless|bottomless|gaping|snowy|cold|open|wide|stone|rocky|icy)\s+)*)(?:abyss|void)\b(?!['’-]|\s+(?:of|(?:in|inside|within)\s+(?:his|her|their|its|my|him|them))\b)`;
const BOSLUK_YERI = K.i`\b(?:space(?:ship|craft|suit)?|cosmic|galax\w+|planets?|astronaut|orbit|underwater|seabed|ocean floor|submarine|coral|portal|magic\w*|dragons?|starry)\b`;
const KUYULU = K.i`\b(?:the|an?|old|stone|brick|deep|dark|dry|ancient|abandoned|village|mossy)\s+well\b(?!-)`;
const YAR = K.i`\b(?:bridge|cliffs?|cliffside|clifftop|ravine|gorge|canyon|precipice|ledge|mountain\w*|chasm|ridge|rooftops?)\b`;
const KAPALI_YER = K.i`\b(?:interior|inside|cabin|(?:bed|class|well-)?room|house|home|cottage|hut|corridor|hallway|hall|kitchen|workshop|attic|basement|apartment|office|shop|tent|theat(?:er|re)|station)\b`;
// "The ancient stone street ... The deep dark abyss lies on the left" (108. deneme): konu sokaktaki çukurdu, sokağın yanına uçurum çizilirdi. Yalnız dünya tarifinde yeri yazılan boşluk çukurdur.
const SOKAK_YERI = K.i`\b(?:street|alley|courtyard|town\s+square|market\s+square|pav(?:ed|ing))\b`;
const sokakCukuru = (dunya, metin) => { BOSLUK.lastIndex = 0; const orada = BOSLUK.test(String(dunya || "")); BOSLUK.lastIndex = 0; return orada && SOKAK_YERI.test(dunya) && !YAR.test(metin); };
export const boslukAdi = (p) => {
  if (!dolu(p)) return p;
  const metin = [p.dunya, ...p.sahneler.map((x) => `${x?.yer || ""} ${x?.prompt || ""}`)].join(" ");
  BOSLUK.lastIndex = 0;
  if (!BOSLUK.test(metin) || BOSLUK_YERI.test(`${metin} ${p.karakter || ""}`)) return p;
  const ad = KUYULU.test(String(p.dunya)) ? "well shaft" : sokakCukuru(p.dunya, metin) ? "pit" : !YAR.test(metin) || KAPALI_YER.test(cumleler(p.dunya)[0] || "") ? "" : /\b(?:sea|ocean|waves?|city|street|rooftops?|lake)\b/i.test(String(p.dunya)) ? "drop" : "gorge";
  const yaz = (x) => (typeof x === "string" ? x.replace(BOSLUK, (_, a, sifat) => `${/^an$/i.test(a) ? a.slice(0, 1) : a} ${sifat}${ad}`) : x);
  return ad ? { ...p, dunya: yaz(p.dunya), sahneler: p.sahneler.map((x) => (x ? { ...x, prompt: yaz(x.prompt), ...(x.yer ? { yer: yaz(x.yer) } : {}), ...(x.ara ? { ara: yaz(x.ara) } : {}) } : x)) } : p;
};
// "The long white turban cloth slips from his fingers, descending into the well" (99. deneme): sarık elinden düşerse torun ona tutunup çıkamaz. Sonraki karede çocuk kumaşa
// asılmış, yukarıda tutan kimse yok, adam yalnız elini uzatıyor. Aşağı sarkıtılan ipin, kumaşın üst ucu hep kahramanın elindedir; bağlıysa ya da başkası tutuyorsa dokunulmaz.
const IPLIK = K.i`\b(turban|rope|scarf|shawl|bed ?sheets?|sheet|cloth|cable|chain|cord|hose|vine|lasso|sash|strap|belt)\b`;
const SARKILAN = K.i`\b(?:well(?!-|\s+(?:as|room))|cliffs?|cliffside|pit|shaft|gorge|ravine|ledge|crevasse|chasm|abyss|deep\s+drop|hole\s+in\s+the\s+(?:ground|floor|ice|earth|snow))\b`;
// Üst uç yalnız çocuk gerçekten aşağıdayken aranır: "wraps the scarf around her neck" uçurumun başında da boyna sarmaktır (denetimin ters örnekleri).
const ASAGIDA = K.i`\b(?:(?:in|inside|down|at\s+the\s+bottom\s+of|from\s+the\s+bottom\s+of|deep\s+in)\s+(?:the\s+)?(?:[\w-]+\s+){0,2}?(?:well|pit|shaft|gorge|ravine|crevasse|chasm|hole)|below|upward|up\s+toward|descending|dangling|lowered)\b`;
const YUKARI_CIKMIS = K.i`\b(?:beside|next\s+to|hugs?|hugging|embrac\w+|safely|on\s+(?:dry|solid|the)\s+(?:ground|grass|bank|land|rim|edge)|out\s+of\s+the\s+(?:[\w-]+\s+){0,2}?(?:well|pit|shaft|gorge|ravine|hole|crevasse))\b`;
const TUTAR = "(?:holds?|holding|grips?|gripping|clutch(?:es|ing)?|pull(?:s|ing)?|haul(?:s|ing)?|grasps?|grasping|brac(?:es|ing)|anchor(?:s|ing)|tighten(?:s|ing)?|clench(?:es|ing)?|wrap(?:s|ped|ping)?|heav(?:es|ing)|lower(?:s|ing)?|feed(?:s|ing)?)";
export const ustUcuElde = (p) => {
  const esya = String(p?.nesne?.ad || "").match(IPLIK)?.[1].toLowerCase();
  if (!dolu(p) || !esya || !/\b(?:man|woman|boy|girl)\b/i.test(String(p.karakter))) return p;
  const kadin = /\b(?:woman|girl)\b/i.test(p.karakter), [o, onun] = kadin ? ["she", "her"] : ["he", "his"], tam = String(p.nesne.ad).toLowerCase().replace(/^(?:the\s+)?/, "the ");
  const yanlar = [p.ikinci, p.ucuncu].map((k) => String(k?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").split(/\s+/).at(-1).toLowerCase()).filter(Boolean);
  const esyasi = `\\b${esya}\\b`, yani = yanlar.length ? new RegExp(`\\bthe\\s+(?:[\\w-]+\\s+){0,2}?(?:${yanlar.join("|")})\\s+(?:\\w+ly\\s+)?(grabs?|grips?|holds?|clings?|clutch(?:es)?|catch(?:es)?|climbs?|grasps?|hangs?|dangles?|wraps?(?=[^.]*\\baround\\s+(?:his|her)\\s+(?:waist|chest|wrists?|hands?)))\\b[^.]*${esyasi}`, "i") : null;
  const kisi = `(?:${o}|the\\s+(?:[\\w-]+\\s+){0,2}?(?:man|woman|${kadin ? "mother|grandmother" : "father|grandfather"}))`;
  const eli = new RegExp(`^(?:[A-Z][a-z]+(?:ed|ing)?,\\s+)?${kisi}\\b[^.;]*?\\b${TUTAR}\\b[^.;]*(?:${esyasi}|\\bend\\b)|\\b${onun}\\s+(?:grip|hands?|fingers|fists?|arms?)\\b[^.;]*\\b(?:${TUTAR.slice(3, -1)}|on|around)\\b[^.;]*(?:${esyasi}|\\bend\\b)`, "i");
  const elde = (m) => cumleler(m).some((c) => eli.test(c)), bagli = (m) => new RegExp(`${esyasi}[^.;]*\\b(?:tied|fastened|anchored|knotted|looped|hooked|secured|attached)\\b|\\b(?:tied|fastened|anchored|knotted|looped|hooked|secured|attached|pulley|winch)\\b[^.;]*${esyasi}`, "i").test(m);
  const inen_ = new RegExp(`\\b(?:lower(?:s|ed|ing)|dangl(?:es|ing)|hang(?:s|ing))\\b[^.;]*${esyasi}|${esyasi}[^.;]*\\b(?:lower(?:s|ed|ing)|dangl(?:es|ing)|hang(?:s|ing)\\s+down|slides?\\s+down|descend(?:s|ing)|(?:falls?|drops?)\\s+(?:\\w+ly\\s+)?(?:down\\s+)?into)\\b`, "i");
  const metinler = p.sahneler.map((x) => String(x?.prompt || "")), inmis = metinler.some((m) => inen_.test(m)), asilan = (m) => !YUKARI_CIKMIS.test(m) && cumleler(m).some((c) => { const f = yani && c.match(yani)?.[1].toLowerCase(); return Boolean(f) && (ASAGIDA.test(c) || /^(?:cling|climb|hang|dangle)/.test(f) || (inmis && !/^(?:hold|wrap)/.test(f))); }), derin = (m) => SARKILAN.test(`${m} ${p.dunya || ""}`);
  const dusen = new RegExp(`(${esyasi}(?:\\s+(?:cloth|strip|fabric|end|line))?)\\s+(?:slips?|falls?|drops?|slides?)\\s+(?:from|out\\s+of)\\s+${onun}\\s+(?:\\w+\\s+)?(?:fingers|hands?|grip|grasp)\\b`, "gi");
  const inen = new RegExp(`(${esyasi}(?:\\s+(?:cloth|strip|fabric|end|line))?)\\s+(?:falls?|drops?|plunges?|plummets?|tumbles?)(?:\\s+(?:rapidly|quickly|fast|freely|swiftly))?\\s+(?=(?:down\\s+)?(?:into|toward|through)\\b)`, "gi");
  if (metinler.some(bagli)) return p;
  return her(p, (m, i, x) => {
    if (!derin(m)) return m;
    // Olay ipin elden kaçtığını söylüyorsa o düşüş hikâyenin kendisidir.
    const sonra = !/(?<!\p{L})(?:kay(?!a(?!r))|düş|kaç|kop|elinden)\p{L}*/u.test(String(x.olay || "").toLocaleLowerCase("tr")) && metinler.slice(i).some((y, k) => elde(y) || (k && asilan(y)));
    let y = sonra ? m.replace(dusen, `$1 slides through ${onun} fingers`).replace(inen, "$1 slides down ").replace(/\bslides down down\b/g, "slides down") : m;
    if (asilan(y) && !elde(y)) {
      const tutar = `gripping the top end of ${tam} with both hands`, c = cumleler(y), k = c.findIndex((z) => !KAMERALI.test(z) && new RegExp(`^${kisi}\\s+(?:stands?|kneels?|leans?|crouch(?:es)?|lies|reach(?:es)?|looks?)\\b`, "i").test(z));
      if (k >= 0) c[k] = /,?\s+(?:reaching|leaning|looking|peering|bending)\s+(?:down|over)\b[^,.;]*/i.test(c[k]) ? c[k].replace(/,?\s+(?:reaching|leaning|looking|peering|bending)\s+(?:down|over)\b[^,.;]*/i, `, ${tutar}`) : c[k].replace(/[.!?]*$/, `, ${tutar}.`);
      else c.splice(1, 0, `At the edge above, ${o} pulls with both hands on the top end of ${tam}.`);
      y = c.join(" ");
    }
    return y;
  });
};
// "A large shadow rushes toward him from the right", sonra oğlu çıkar: yürüyen gölgeyi model kara bir canavar çizer. Sonradan görünen kişinin karaltısı yazılır.
// Birinin ya da bir şeyin gölgesi ("the shadow of the wall"), yere düşen, uzayan gölge gölgedir.
const YURUYEN_GOLGE = K.giu`\b(a|the)\s+((?:(?:large|big|huge|dark|tall|black|looming|strange|mysterious|menacing|hulking|broad|small)\s+){0,3})shadow\s+(?=(?:(?:slowly|suddenly|quickly)\s+)?(?:rush|step|approach|walk|emerg|run|lung|reach|kneel|stop|stand|appear|com|mov)(?:e?s|es|ing)\b(?!\s+(?:across|over|along|down|up)\s+(?:the|his|her)\s+(?:walls?|floor|ground|face|stones?|snow|sand|street|steps?|ceiling)))`;
const INSAN_TURU = [["girl", "girl"], ["boy", "boy"], ["(?:woman|lady|grandmother|mother|daughter)", "woman"], ["(?:man|gentleman|grandfather|father|son)", "man"]];
export const golgeKisi = (p) => {
  if (!dolu(p) || !p.ikinci?.ad) return p;
  const ara = (x) => INSAN_TURU.find(([r]) => new RegExp(`\\b${r}\\b`, "i").test(String(x || "").split(/,|\bwith\b|\bwearing\b/).slice(0, 2).join(" ")))?.[1], tur = ara(p.ikinci.tarif) || ara(p.ikinci.ad);
  if (!tur) return p;
  const ad = String(p.ikinci.ad).replace(/^the\s+/i, "").replace(/[^\w\s-]/g, ""), ilk = p.sahneler.findIndex((x) => new RegExp(`\\b${ad}\\b`, "i").test(x?.prompt || ""));
  return ilk < 1 ? p : her(p, (m, i) => (i >= ilk ? m : m.replace(YURUYEN_GOLGE, (_, art, sifat) => `${art === "A" || art === "The" ? "The" : "the"} dark silhouette of a ${/\b(?:tall|broad|small)\b/i.exec(sifat)?.[0].toLowerCase().concat(" ") || ""}${tur} `)));
};
// "He pulls the bow across the strings near the bridge" (221. deneme): kemanın kendisi yazılmayınca yay boşlukta ya da tezgâhtaki kemanda çizilir.
const YAY_TELDE = K.i`\bbow\b([^.]*?)\b(across|over|along|against|to|on)\s+(the|its)\s+(?:taut\s+|tight\s+|new\s+)?strings?\b(?!\s+of\b)`, YAYLI = K.i`\b(violin|fiddle|viola)\b`;
export const calgiCenede = (p) => {
  const ad = String(p?.nesne?.ad || "").match(YAYLI)?.[1].toLowerCase();
  if (!dolu(p) || !ad) return p;
  const onun = /\b(?:woman|girl)\b/i.test(String(p.karakter || "").slice(0, 80)) ? "her" : "his";
  return her(p, (m) => (YAYLI.test(m) || !YAY_TELDE.test(m) ? m : m.replace(YAY_TELDE, (x) => `${x} of the ${ad} tucked under ${onun} chin`)));
};
// "a small photograph of an old man lying beside the lute" (234. deneme): masada yatan fotoğraftır, yaşlı adam değil.
const RESIM_YATAR = K.gi`\b((?:photograph|photo|portrait|picture|drawing|painting|sketch)\s+of\s+(?:an?|the|his|her)\s+(?:[\w-]+\s+){0,3}?(?:man|woman|boy|girl|child|baby|couple|family|father|mother|son|daughter|grand\w+|brother|sister|wife|husband|soldier))\s+(lying|resting|placed|propped|hanging|pinned|tucked)\s+(?=(?:beside|on|next\s+to|near|under|against|in|by|from|between|behind)\b)`;
export const resimYatar = (p) => (!dolu(p) ? p : her(p, (m) => m.replace(RESIM_YATAR, (_, resim, nasil) => `${resim}, the picture itself ${nasil.toLowerCase()} `)));
// "He crushes the broken pottery pieces with his bare hands ... shards snap under his palms" (235. deneme): pişmiş çömlek kırığı avuçla ezilmez, el kanar; ağır bir taşla dövülür. Ezilen parça sonraki sahnede
// tozdur: hamur yoğrulurken sivri kırıklar eşya diye yine çizilmez, yeni testi yapılırken tezgâhta yatmaz.
const EZER = K.i`\b(?:crush|grind|pound|smash|pulveri[sz]e)(?:e?s|ing)?\b`, CIPLAK_ELLE = K.i`\s+with\s+(?:his|her)\s+(?:bare\s+|own\s+)?(?:hands|palms|fists)\b`, SERT_KIRIK = K.i`\b(?:pottery|ceramic|clay|terracotta|tile|brick|stone|glass|porcelain|shell|bone|pot|jug|jar|vase|bowl|plate)s?\b`;
export const ezilenKirik = (p) => {
  const ad = String(p?.nesne?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").trim();
  if (!dolu(p) || !/\b(?:pieces|shards|fragments|chips)$/i.test(ad) || !SERT_KIRIK.test(`${ad} ${p.nesne?.tarif || ""}`)) return p;
  const k = p.sahneler.findIndex((x) => cumleler(x?.prompt).some((z) => EZER.test(z) && z.toLowerCase().includes(ad.toLowerCase())));
  if (k < 0) return p;
  const madde = ad.match(SERT_KIRIK)?.[0].toLowerCase() || "clay", adi = new RegExp(`\\b${ad.replace(/[^\w\s-]/g, "")}\\b`, "gi");
  const dunya = typeof p.dunya === "string" ? cumleler(p.dunya).filter((z) => !new RegExp(`^(?:the\\s+)?${ad.replace(/[^\w\s-]/g, "")}\\s+(?:lies?|sits?|rests?|are|is)\\b[^;]*$`, "i").test(z)).join(" ") : p.dunya;
  return { ...p, dunya, sahneler: p.sahneler.map((x, i) => {
    if (typeof x?.prompt !== "string" || i < k) return x;
    if (i > k) return { ...x, prompt: x.prompt.replace(adi, `ground ${madde} dust`) };
    let tas = false;
    const m = cumleler(x.prompt).map((z) => (EZER.test(z) && CIPLAK_ELLE.test(z) ? ((tas = true), z.replace(CIPLAK_ELLE, " with a heavy round stone gripped in both hands")) : z)).map((z) => (tas ? z.replace(/\b(?:under|beneath|between)\s+(?:his|her)\s+(?:palms|hands|fists|fingers)\b/i, "under the stone") : z)).join(" ");
    return { ...x, prompt: m };
  }) };
};
// "He kneels on the wet cobblestones, pulling a thick needle through the leather of his boot" (79. deneme): yırtık ayakkabısını diken adam ayağındaki çizmeyi dikiyordu. Dikilen tek ayağından çıkar, oturanın kucağında durur.
const AYAKKABILAR = "boots?|shoes?|sandals?|slippers?|sneakers?", AYAKKABI_YERI = "(?:the\\s+(?:[\\w-]+\\s+){0,2}?(?:sole|leather|seam|hole|tear|rip|toe|heel|side|upper|tongue)s?(?:\\s+back)?\\s+(?:of|in|on|onto|to)\\s+){0,2}",
  // "He stands in the field, mending the fence, mud on his boots": dikilen çit, ayakkabı giyili. Ayakkabı ancak fiilin ya da iğnenin nesnesiyse ayaktan çıkar.
  KENDI_AYAKKABISI = tembel(() => new RegExp(`\\b(?:(?:stitch|sew|mend|patch|glu)(?:es|s|e|ing)?(?:\\s+(?:up|shut|closed))?|(?:needle|awl|thread)\\s+(?:[\\w-]+\\s+){0,3}?(?:through|into))\\s+${AYAKKABI_YERI}(?:his|her)\\s+(?:own\\s+)?(?:(?!(?:and|beside|near|by|over|with|in|on|next|to|his|her|above|under|against|between)\\b)[\\w-]+\\s+){0,3}?(${AYAKKABILAR})\\b`, "i")), AYAKTAN_CIKMIS = tembel(() => new RegExp(`\\b(?:takes?|took|pulls?|pulled|slips?|kicks?)\\s+off\\b|\\b(?:lap|workbench|bench|table|counter|barefoot|bare\\s+foot|sock(?:s|ed)?|cobbler|shoemaker)\\b|\\b(?:${AYAKKABILAR})\\s+in\\s+(?:his|her)\\s+(?:hands?|lap)\\b`, "i"));
export const ayagindakiniDiken = (p) => (!dolu(p) || /\b(?:cobbler|shoemaker)\b/i.test(p.karakter || "") ? p : her(p, (m) => {
  const c = cumleler(m), e = (c[0] || "").match(KENDI_AYAKKABISI), kim = (c[0] || "").match(/\b(he|she)\s+(?:kneels|stands|crouches|squats|sits)\b/i);
  if (!e || !kim || AYAKTAN_CIKMIS.test(m)) return m;
  const o = /she/i.test(kim[1]) ? "her" : "his", tek = e[1].toLowerCase().replace(/s$/, "");
  return [c[0].replace(/\b(he|she)\s+(?:kneels|stands|crouches|squats)\b/i, "$1 sits"), `The torn ${tek} is off ${o} foot and lies across ${o} lap, ${o} bare foot tucked under ${o} other leg.`, ...c.slice(1)].join(" ");
}));
// "the broken child shoe" (239. deneme): İngilizcesi "kırık çocuk" diye de okunur. Çocuk boyu eşya boyuyla söylenir.
const COCUK_ESYA_ADI = K.gi`\b(?:child|kid|toddler)\s+((?:(?:leather|canvas|wool|woolen|cotton|rubber|wooden)\s+)?(?:shoe|boot|sandal|sneaker|slipper|coat|jacket|dress|shirt|sweater|mitten|glove|hat|sock|bed|chair|bicycle|bike|backpack|sled)s?)\b`;
export const cocukBoyu = (p) => {
  if (!dolu(p)) return p;
  const f = (x) => (typeof x === "string" ? x.replace(COCUK_ESYA_ADI, "child-sized $1") : x);
  return { ...her(p, f), dunya: f(p.dunya), nesne: p.nesne && typeof p.nesne === "object" ? { ...p.nesne, ad: f(p.nesne.ad), tarif: f(p.nesne.tarif) } : p.nesne };
};
// "Waist-deep in the water, he steers the tractor through the surging current. The water stays around his waist" (236. deneme): traktörün koltuğu sudan yüksektedir, süren ıslanmaz; su tekerleğin yarısına gelir.
const SUDA_SUREN = K.i`^(?:waist|chest|thigh|knee|neck|shoulder)-deep\s+in\s+(?:the\s+)?(?:[\w-]+\s+){0,3}?(?:water|flood\w*|river|stream|current)\s*,\s*(he|she)\s+(steers|drives|guides|rides)\s+((?:the|his|her|a)\s+(?:[\w-]+\s+){0,3}?(tractor|truck|lorry|jeep|pickup|bulldozer|digger|cart|wagon|van|bus|car|horse|donkey|mule|camel|ox))\b(?!['’-])`, SUDA_DERIN = K.i`\b(the\s+(?:[\w-]+\s+){0,2}?(?:flood)?water)\s+is\s+(?:waist|chest|neck|shoulder)-deep\b`;
export const sudaSuren = (p) => {
  if (!dolu(p)) return p;
  let arac = "";
  const y = her(p, (m) => {
    const c = cumleler(m), e = (c[0] || "").match(SUDA_SUREN);
    if (!e) return m;
    const ad = e[4].toLowerCase(), hayvan = /^(?:horse|donkey|mule|camel|ox)$/.test(ad), o = e[1].toLowerCase() === "she" ? "her" : "him";
    if (hayvan ? !/^rides$/i.test(e[2]) : /^guides$/i.test(e[2]) && /^(?:cart|wagon)$/.test(ad)) return m; // "she guides the horse across": atı yaya yedekleyen ıslanır
    arac = hayvan ? arac : ad;
    return [c[0].replace(/^[^,]*,\s*(\w)/, (_, h) => h.toUpperCase()), hayvan ? `The water reaches the ${ad}'s belly and leaves ${o} dry in the saddle.` : `The water reaches halfway up the ${ad}'s wheels and leaves ${o} dry on the high seat.`, ...c.slice(1).filter((z) => !/^the\s+(?:[\w-]+\s+){1,2}stays\s+around\s+(?:his|her)\s/i.test(z))].join(" ");
  });
  return arac && typeof p.dunya === "string" ? { ...y, dunya: p.dunya.replace(SUDA_DERIN, `$1 reaches halfway up the ${arac}'s wheels`) } : y;
};
// "she rows the heavy wooden oars hand over hand", "Clutching the red cap, she pulls the small object from the water" (233. deneme): el üstüne el halat çekilir, kürek iki elle aynı anda çekilir; adı söylenen eşya aynı cümlede ikinci bir eşya olmaz.
const DUGUM_SIKAN = K.i`\b(?:hauls?|pulls?)\s+((?:the|a|his|her)\s+(?:[\w'’-]+\s+){0,4}?(?:rope|cord|line|strap|twine|string))\s+hand\s+over\s+hand,?\s+(?:(?:his|her)?\s*shoulders\s+heaving,?\s+)?((?:tightening|tying|knotting|cinching|fastening|securing)\b)`;
const KUREK_ELDE = K.gi`\b(rows?|pulls?|works?|heaves?)\b([^.;]*\boars\b[^.;,]*?),?\s+(?:hand\s+over\s+hand|one\s+(?:hand\s+)?after\s+the\s+other|alternately)\b`, AYNI_ESYA = K.i`\b(?:the|this|that)\s+(?:(?:small|tiny|little|heavy|precious|mysterious|strange|old)\s+){0,2}(?:object|item)\b(?!['’-])`;
export const kurekIkiElle = (p) => (!dolu(p) ? p : her(p, (m) => {
  const ad = String(p.nesne?.ad || "").trim().replace(/^(?:the|an?)\s+/i, ""), son = ad.match(/([a-z]{3,})$/i)?.[1];
  // "He hauls the sailor's rope hand over hand, shoulders heaving, tightening the knot around the oak bark" (135. deneme): düğüm sıkan kişi halat çekmez, boş ucu iki eliyle asılır.
  const k = m.replace(KUREK_ELDE, "$1$2 with both hands together").replace(DUGUM_SIKAN, (_, ip, is) => `pulls the loose end of ${ip} hard with both hands, ${is}`);
  return !son || /^(?:object|item)$/i.test(son) ? k : cumleler(k).map((c) => {
    const e = c.search(AYNI_ESYA), y = c.search(new RegExp(`\\b${son}\\b`, "i"));
    return y >= 0 && e > y ? c.replace(AYNI_ESYA, /s$/i.test(son) && !/ss$/i.test(son) ? "them" : "it") : c;
  }).join(" ");
}));
// "The worn brown leather of his sleeves is visible" (232. deneme): kolu lacivert branda ceketinden, deri yalnız çizmesindeydi. Kolun, yakanın kumaşı üstteki giysininkidir.
const UST_GIYSI = "overcoat|coat|jacket|parka|tunic|shirt|blouse|sweater|cardigan|vest|waistcoat|dress|robe|kimono|gown|uniform|armou?r", KUMASLAR = "leather|wool|woolen|linen|canvas|denim|cotton|silk|velvet|fur|tweed|suede|flannel|corduroy|knit";
const KOLUN_KUMASI = tembel(() => new RegExp(`\\b([Tt]he)\\s+((?:[\\w-]+\\s+){0,3}?)(${KUMASLAR})\\s+of\\s+(his|her)\\s+(sleeves?|cuffs?|collar|lapels?|shoulders?)\\b`, "g"));
export const kolKumasi = (p) => {
  const k = String(p?.karakter || "");
  if (!dolu(p) || /\b(?:gloves?|armou?r|apron)\b/i.test(k)) return p;
  const ustler = [...k.matchAll(new RegExp(`((?:[\\w-]+,?\\s+){1,6}?)(?:${UST_GIYSI})\\b`, "gi"))].map((e) => e[1].match(new RegExp(`((?:(?:dark|light|pale|deep|navy|charcoal|olive|forest|mustard|faded|cream|black|white|gr[ae]y|red|blue|green|brown|yellow|orange|purple|beige|teal|indigo|ochre|tan|burgundy)\\s+)*)(?:[\\w-]+\\s+)??\\b(${KUMASLAR})\\b`, "i"))).filter(Boolean);
  if (!ustler.length) return p;
  return her(p, (m) => m.replace(KOLUN_KUMASI, (e, bas, sifat, kumas, kimin, yer) => (ustler.some((u) => u[2].toLowerCase().slice(0, 4) === kumas.toLowerCase().slice(0, 4)) ? e : `${bas} ${ustler[0][0].trim().replace(/^(?:an?|the)\s+/i, "").replace(/\s+/g, " ")} of ${kimin} ${yer}`)));
};
// "He heaves the marble column upward ..., He slams the marble column down into the center of the crack" (68. deneme): seksen yaşındaki usta adam boyu mermer sütunu kucağında kaldırıyordu. Sütun halatla ve makarayla dikilir, halat bırakıldıkça iner.
const SUTUN = "the\\s+(?:[\\w-]+,?\\s+){0,3}?(?:column|pillar|obelisk|monolith|standing\\s+stone)", IPLE_KALKAR = K.i`\b(?:ropes?|pulleys?|levers?|cranes?|winch\w*|chains?|crowbars?|tripod|ramp|scaffold\w*)\b`;
const SUTUN_KALDIRIR = tembel(() => new RegExp(`\\b((?:He|She)(?:\\s+and\\s+(?:the|his|her)\\s+[\\w\\s-]{2,30}?)?)\\s+(?:\\w+ly\\s+)?(?:heave|lift|hoist|raise|push)(s|es)?\\s+(?:up\\s+)?(${SUTUN})\\s+(?:up(?:ward|wards|right)?|high|off\\s+the\\s+(?:ground|floor)|into\\s+the\\s+air)\\b([^.,]*)((?:,\\s+(?:his\\s+|her\\s+)?(?:muscles|shoulders|jaw|arms|teeth|back|legs|face)\\b[^.,]*)*)([^.]*)\\.`, "g"));
const SUTUN_INDIRIR = tembel(() => new RegExp(`\\b(He|She)\\s+(?:\\w+ly\\s+)?(?:slams|drops|sets|lowers|places|puts|pushes|shoves)\\s+(${SUTUN})\\s+(?:back\\s+)?(?:down\\s+)?(into|onto|on|over|in)\\s+`, "g"));
export const sutunIple = (p) => (!dolu(p) || /\b(?:giant|ogre|troll|god|goddess|robot|superhero|titan|cyclops)\b/i.test(String(p.karakter || "")) || /\b(?:column|pillar|obelisk|monolith)\b[^.]*\b(?:small|tiny|miniature|palm-sized|hand-sized|toy|model|candle)\b/i.test(`${p.nesne?.ad || ""} ${p.nesne?.tarif || ""}`) ? p : her(p, (m) => (IPLE_KALKAR.test(m) ? m : m
  .replace(SUTUN_KALDIRIR, (_, kim, ek, ne, yol, beden) => `${kim} haul${ek ? "s" : ""} down on a thick rope that runs over a pulley on a tall wooden tripod${beden}, and ${ne} tied to the other end rises slowly upright.`)
  .replace(SUTUN_INDIRIR, (_, kim, ne, yer) => `${kim} lets a thick rope slide slowly through both hands, and ${ne} hanging from the pulley comes down ${yer} `))));
// "The neighbor man and the horse trotting beside them stand together in the open field" (61. deneme), "He turns the key ... The dog trots beside him, sniffing the ground" (62. deneme): yerinde duran adamın yanında hayvan koşmaz, o da durur.
const TIRISTA = K.i`\btrot(s|ting)\s+(?:closely\s+|happily\s+|quietly\s+)?beside\s+(him|her|them|it)\b`, YOL_ALIR = K.i`\b(?:r[ua]n(?:s|ning)?|walk|strid|rush|hurr|sprint|dash|jog|rid(?:e|ing)|lead|march|trudg|hik|cross|flee|rac(?:e|ing)|cycl|pedal|trek|wander|stroll|follow|chas|drag|haul|pull|push|carr|climb|descend|head|approach|arriv|return|enter|leav|travel|wade|gallop)\w*|\b(?:roll|coast|glid|cruis|speed|skat|ski|slid)(?:e?s|ing)?\b|\b(?:mov|step)(?:e?s|ing|e)?\s+(?:\w+ly\b|on\b|ahead\b|from|toward|through|along|across|down|up|forward|past)|\bfrom\s+(?:left|right)\s+to\b|\btracking\s+shot\b`;
export const duraninHayvani = (p) => (!dolu(p) ? p : her(p, (m) => {
  const c = cumleler(m), k = c.findIndex((z) => TIRISTA.test(z));
  if (k < 0 || c.slice(0, 3).some((z) => YOL_ALIR.test(z.replace(TIRISTA, "")) && !/\b(?:key|lever|handle|rope|cord)\b/i.test(z))) return m;
  return c.map((z, i) => (i === k ? z.replace(/\s+trotting\s+(?:closely\s+)?beside\s+(?:him|her|them|it)(?=\s+(?:stand|wait|sit|rest)s?\b)/i, "").replace(TIRISTA, (_, ek, kim) => `stand${ek === "s" ? "s" : "ing"} close beside ${kim}`) : z)).join(" ");
}));
// "the cracked baglama" (234. deneme): görüntü modeli Türkçe eşya adını tanımaz, kemana ya da gitara benzer bir şey çizer. Eşya İngilizce adı ve biçimiyle yazılır.
const TURKCE_ESYA = [["(?:turkish\\s+)?(?:baglama|bağlama|saz)(?:\\s+(?:lute|instrument))?", "long-necked lute", "with a small deep pear-shaped body and a long thin fretted neck"], ["(?:turkish\\s+)?(?:kemence|kemençe)(?:\\s+fiddle)?", "slim upright fiddle", "narrow as a boat, played upright with a short bow"], ["kaval(?:\\s+flute)?", "wooden shepherd's flute"], ["ney(?:\\s+flute)?", "long reed flute"], ["zurna", "flared wooden shawm"], ["davul(?:\\s+drum)?", "large two-headed drum"], ["cezve", "small long-handled copper coffee pot"], ["ibrik", "slender copper ewer with a long curved spout"], ["semaver", "brass samovar"], ["tespih(?:\\s+beads)?", "string of wooden prayer beads"], ["mangal", "small charcoal brazier"], ["sini", "large round copper tray"], ["tandir|tandır", "round clay oven sunk in the ground"], ["yayik|yayık", "tall wooden churn"]].map(([tr, en, bicim]) => [tembel(() => new RegExp(`(?<![\\p{L}'’-])(?:${tr})(?![\\p{L}'’-])`, "giu")), en, bicim]);
export const turkceEsya = (p) => {
  if (!dolu(p)) return p;
  return TURKCE_ESYA.reduce((q, [tr, en, bicim]) => {
    const yaz = (x) => (typeof x === "string" ? x.replace(tr, (e, yer, hep) => (/^\p{Lu}/u.test(e) && /(?:^|[.!?]\s+)$/.test(hep.slice(0, yer)) ? en[0].toUpperCase() + en.slice(1) : en)).replace(new RegExp(`\\b(a)n(?=\\s+${en}\\b)`, "gi"), "$1") : x), butun = [q.nesne?.ad, q.nesne?.tarif, q.dunya, ...q.sahneler.flatMap((x) => [x?.prompt, x?.ara, x?.yer])].join(" ");
    if (yaz(butun) === butun) return q;
    const tarif = yaz(q.nesne?.tarif), adinda = yaz(q.nesne?.ad) !== q.nesne?.ad;
    return { ...q, dunya: yaz(q.dunya), nesne: q.nesne && { ...q.nesne, ad: yaz(q.nesne.ad), tarif: adinda && bicim && typeof tarif === "string" && !/\b(?:neck|pear|upright)\b/i.test(tarif) ? `${tarif.replace(/[.\s]+$/, "")}, ${bicim}` : tarif }, sahneler: q.sahneler.map((x) => (x ? { ...x, prompt: yaz(x.prompt), ara: yaz(x.ara), yer: yaz(x.yer) } : x)) };
  }, p);
};
// "A thick charcoal felt kepenek with a high collar" (280. deneme): model bu sözü bilmez, çobana kumaş mont çizer. Kişinin tarifinde giysinin kendisi, karede kısa adı yazılır.
const TURKCE_GIYSI = [["kepene(?:k|ği)", "shepherd's cloak, wide-shouldered, stiff and sleeveless down to the shins,", "cloak"], ["[sş]alvar|shalvar", "baggy trousers gathered at the ankles", "baggy trousers"], ["cepken", "short embroidered jacket", "short jacket"], ["[cç]ar[ıi]k", "soft rawhide shoes laced around the ankles", "rawhide shoes"], ["kalpak", "tall brimless fur hat", "fur hat"], ["takke", "small round knitted skullcap", "skullcap"], ["pe[sş]tamal", "thin striped cotton wrap", "cotton wrap"], ["ku[sş]ak", "wide cloth sash around the waist", "cloth sash"], ["po[sş]u|pu[sş]i", "checkered cotton scarf", "checkered scarf"], ["kasket", "flat wool cap", "flat cap"], ["h[ıi]rka", "knitted cardigan", "cardigan"], ["yelek", "buttoned vest", "vest"]]
  .map(([tr, tam, kisa]) => [tembel(() => new RegExp(`(?<![\\p{L}'’-])(?:${tr})(?:s(?!\\p{L}))?(?![\\p{L}-])`, "giu")), tam, kisa]);
export const turkceGiysi = (p) => {
  if (!dolu(p)) return p;
  return TURKCE_GIYSI.reduce((q, [tr, tam, kisa]) => {
    const yaz = (x, y) => (typeof x === "string" ? x.replace(tr, (m) => (/^\p{Lu}/u.test(m) ? (y[0] || "").toUpperCase() + y.slice(1) : y) + (/[^s]s$/.test(m) && y && !/s$/.test(y) ? "s" : "")).replace(/,\s*(?=[,.;])/g, "") : x), kisi = (k) => (k?.tarif && yaz(k.tarif, "") !== k.tarif ? { ...k, tarif: yaz(k.tarif, tam) } : k);
    const butun = [q.karakter, q.ikinci?.tarif, q.ucuncu?.tarif, ...q.sahneler.flatMap((x) => [x?.prompt, x?.ara])].join(" ");
    if (butun.replace(tr, "") === butun) return q;
    return { ...q, karakter: yaz(q.karakter, tam), ...(q.ikinci ? { ikinci: kisi(q.ikinci) } : {}), ...(q.ucuncu ? { ucuncu: kisi(q.ucuncu) } : {}), sahneler: q.sahneler.map((x) => (x ? { ...x, prompt: yaz(x.prompt, kisa), ara: yaz(x.ara, kisa) } : x)) };
  }, p);
};
// "Key object: the long-necked lute neck ... He turns the tuning pegs as the first note rings out from the repaired instrument" (240. deneme): sazın yalnız sapı eşya olunca karelerde saz hiç yoktur,
// masada bir sopa durur. Eşya çalgının bütünüdür, kırık olan parçası onun üstünde anlatılır; burgusunu çeviren çalgıyı tutar.
const CALGILAR = "long-necked lute|slim upright fiddle|lute|oud|guitar|violin|cello|fiddle|mandolin|banjo|ukulele", CALGI_PARCASI = tembel(() => new RegExp(`^((?:the|an?|his|her)\\s+)?((?:[\\w-]+\\s+){0,3}?)(${CALGILAR})(?:['’]s)?\\s+(neck|handle|fingerboard|headstock|bridge)$`, "i")), BURGU_CEVIREN = K.duz`^((?:\w+ly,\s+)?)(He|She)\s+((?:\w+ly\s+)?)(turns|tightens|twists|adjusts)\s+the\s+((?:\w+\s+)?(?:tuning\s+)?pegs?)\b`;
export const butunCalgi = (p) => {
  const e = dolu(p) && String(p.nesne?.ad || "").trim().match(CALGI_PARCASI);
  if (!e) return p;
  const [, , sifat, ad, parca] = e, tarif = String(p.nesne.tarif || "").match(new RegExp(`^(?:the|an?)\\s+(.*?)\\b(?:${ad}\\s+)?${parca}\\b(.*)$`, "i"));
  if (!tarif) return p;
  const govde = /lute|oud|mandolin/i.test(ad) ? "small deep pear-shaped" : /banjo/i.test(ad) ? "round" : "hollow wooden", adi = new RegExp(`\\b(the|an?|his|her)\\s+((?:(?!of\\b)[\\w-]+\\s+){0,2}?)${ad}(?:['’]s)?\\s+${parca}\\b`, "gi");
  const yaz = (m) => (typeof m !== "string" ? m : m.replace(adi, (_, tan, s) => `${tan} ${s}${parca} of the ${ad}`).replace(/\bthe\s+((?:repaired|restored|mended|fixed|finished|old)\s+)?instrument\b/gi, (_, s) => `the ${s || ""}${ad}`));
  const q = { ...p, dunya: yaz(p.dunya), nesne: { ...p.nesne, ad: `the ${sifat}${ad}`, tarif: `a wooden string instrument with a ${govde} body, its ${tarif[1]}${parca}${tarif[2]}` }, sahneler: p.sahneler.map((x) => (x ? { ...x, prompt: yaz(x.prompt), ara: yaz(x.ara) } : x)) };
  return her(q, (m) => m.replace(BURGU_CEVIREN, (x, bas, kim, nasil, fiil, burgu) => `${bas}${kim} holds the ${ad} against ${kim === "He" ? "his" : "her"} chest and ${nasil}${fiil} its ${burgu}`));
};
// "She strikes the newly strung wires of the cracked baglama with a plectrum ... The instrument vibrates against her chest" (234. deneme): çalanın duruşu yazılmayınca saz ayakta, havada çalınıyor,
// bir ikincisi de tezgâhta yatıyordu. Telli çalgı oturanın kucağındadır. Sahnede, konserde, yürürken çalan kalır.
const TELLI_CALGI = K.i`\b(lute|oud|guitar|ukulele|mandolin|banjo)\b`, TELE_VURUR = K.i`^(?:\w+ly,\s+)?(he|she)\s+(?:\w+ly\s+)?(?:strikes|strums|plucks|plays|picks|strokes)\b[^.]*\b(?:strings?|wires|chords?|notes?|melody|tune|song|lullaby|lute|oud|guitar|ukulele|mandolin|banjo)\b`;
export const calgiKucakta = (p) => (!dolu(p) || /\b(?:stage|concert|arena|festival|band|club)\b/i.test(p.dunya || "") ? p : her(p, (m, i, x) => {
  const c = cumleler(m), k = c.findIndex((z) => TELE_VURUR.test(z)), ad = k >= 0 && (`${c[k]} ${p.nesne?.ad || ""} ${m}`.match(TELLI_CALGI)?.[1].toLowerCase()), is = c.filter((z) => !KAMERALI.test(z) && !/^The\s+[^.]*\b(?:background|corner|behind\s+(?:him|her)|stands\s+on\s+the\s+(?:left|right))\b/i.test(z)).join(" ");
  if (!ad || DURUS_BELLI.test(is) || /\b(?:shoulder|strap)\b/i.test(is)) return m;
  const o = c[k].match(TELE_VURUR)[1].toLowerCase() === "she" ? ["She", "her"] : ["He", "his"], ic = /^(?:the\s+)?(?:interior|inside)\b/i.test(String(x?.yer || p.dunya || "").trim());
  return [...c.slice(0, k + 1), `${o[0]} sits on ${ic ? "a low stool" : "the ground"}, the ${ad} resting across ${o[1]} lap, one hand on its neck and the other at its strings.`, ...c.slice(k + 1).map((z) => (KAMERALI.test(z) && /\btracking\s+shot\b/i.test(z) ? "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame." : z))].join(" ");
}));
// "The cracked baglama lies on the workbench on the left, a heavy wooden workbench stands on the right" (234. deneme): iki ayrı tezgâh yazılmış. Eşya, duran tek tezgâhın üstündedir.
const IKI_TEZGAH = K.i`\b(the\s+(?:[\w-]+\s+){1,4}?)(?:lies|sits|rests)\s+on\s+the\s+(?:[\w-]+\s+)?((?:work)?bench|table|counter|desk)\s+on\s+the\s+(?:left|right),\s+(?:and\s+|while\s+)?(?:the|an?)\s+((?:[\w-]+\s+){0,3}?)\2\s+stands\s+on\s+the\s+(left|right)\b`;
export const ikiTezgah = (p) => (typeof p?.dunya !== "string" ? p : { ...p, dunya: p.dunya.replace(IKI_TEZGAH, (_, ad, masa, sifat, yan) => `The ${sifat}${masa} stands on the ${yan}, ${ad.trim().toLowerCase()} resting on it`) });
const ELDE_TUTAR = "grips?|gripping|holds?|holding|clutch(?:es|ing)|cradl(?:es|ing)|raises?|raising|lifts?|lifting|shakes?|shaking|swings?|swinging|waves?|waving|carries|carrying|hugs?|hugging|tilts?|tilting|squeez(?:es|ing)|rattl(?:es|ing)", ELDEN_BIRAKIR = "sets?|setting|plac(?:es|ing)|puts?|putting|lays?|laying|lowers?|lowering|drops?|dropping|releas(?:es|ing)|returns?|leaves|leaving|lets?\\s+go|toss(?:es|ing)|throws?|slips?|falls?";
// "He grips the wooden box on the rocks ... The wooden box sits prominently in the center of the frame": elindeki eşya bir de önünde duruyor, ikinci kutu çizilir.
// "He pulls the torn net taut with one hand ... The torn net lies on the wooden workbench" (222. deneme): ana eşya düğmeydi, elindeki ağ bakılmadan tezgâhta kalıyordu. Dünyada yeri yazılan her eşyaya bakılır.
const DUNYADA_DURAN = K.gi`(?:^|[.;,]\s+)the\s+((?:[\w-]+\s+){0,3}?[a-z-]+)\s+(?:lies|sits|rests)\s+(?:[\w-]+\s+){0,2}?(?:on|in|under|beside|near|at|against|inside|atop)\b`;
const INSAN_ADI = K.i`\b(?:man|woman|boy|girl|child|baby|son|daughter|father|mother|grand\w+|brother|sister|soldier|body|crowd|people)\b`;
export const eldekiDurmaz = (p) => {
  if (!dolu(p)) return p;
  const adlar = [String(p.nesne?.ad || ""), ...[...String(p.dunya || "").matchAll(DUNYADA_DURAN)].map((x) => x[1]).filter((x) => !HAYVAN_ADI.test(x) && !INSAN_ADI.test(x))];
  return [...new Set(adlar.map((x) => x.trim().toLowerCase().replace(/^the\s+/, "")))].filter(Boolean).reduce((q, ad) => eldekiDurmazAd(q, ad), p);
};
const eldekiDurmazAd = (p, adi) => {
  const ad = adi.toLowerCase().replace(/^the\s+/, "").replace(/[^\w\s-]/g, ""), son = ad.split(/\s+/).at(-1);
  if (!dolu(p) || !son) return p;
  const tutar = new RegExp(`\\b(?:grips?|holds?|clutch(?:es)?|cradles?|raises?|lifts?)\\s+(?:up\\s+)?(?:the|his|her)\\s+(?:[\\w-]+\\s+){0,3}?${son}\\b`, "i");
  const durur = new RegExp(`^The\\s+(?:[\\w-]+\\s+){0,4}?${son}\\s+(?:now\\s+)?(?:sits|rests|stands|lies|is)\\s+(?:\\w+ly\\s+)?(?:positioned\\s+|placed\\s+)?(?:in|at)\\s+the\\s+(?:exact\\s+|very\\s+)?cent(?:er|re)(?:\\s+of\\s+the\\s+(?:frame|shot|image|scene))?\\.$`, "i");
  const q = her(p, (m) => (tutar.test(m) ? cumleler(m).filter((x) => !durur.test(x)).join(" ") : m));
  // "The empty pea box lies on the desk" dünyada, "He shakes the empty pea box ... The empty pea box sits on the oak desk" sahnede (204. deneme): biri elinde, ikisi masada üç kutu çizilir.
  // "He plays a gentle lullaby, the broken violin tucked under his chin" (221. deneme): çenesinin altındaki keman tezgâhta da yatmaz.
  const elde = new RegExp(`\\b(?:(?:he|she|they)\\s+(?:\\w+ly\\s+)?|,\\s+(?:and\\s+)?|\\band\\s+)(?:${ELDE_TUTAR})\\s+(?:up\\s+)?(?:the|his|her)\\s+(?:[\\w-]+\\s+){0,3}?${son}\\b(?!\\s+(?:lid|door|handle|rope|chain|key|lock)\\b)|\\b${son}\\s+(?:is\\s+)?(?:spread|draped|resting|lying)\\s+(?:across|over|on|in)\\s+(?:his|her)\\s+(?:knees|lap)\\b|\\b${son}\\s+(?:is\\s+)?(?:\\w+ly\\s+)?(?:tucked|held|clutched|cradled|pressed)\\s+(?:\\w+ly\\s+)?(?:under|in|against|between|to)\\s+(?:his|her|both)\\b|\\b(?:he|she|they)\\s+(?:\\w+ly\\s+)?(?:pulls|stretches|draws)\\s+(?:the|his|her)\\s+(?:[\\w-]+\\s+){0,3}?${son}\\s+(?:taut|tight|tightly)\\b`, "i");
  const birakir = new RegExp(`\\b(?:${ELDEN_BIRAKIR})\\b[^.]*\\b${son}\\b`, "i");
  const yerde = new RegExp(`^(?:the|an?)\\s+(?:[\\w-]+\\s+){0,4}?${son}\\s+(?:still\\s+|now\\s+)?(?:sits|rests|stands|lies|remains|waits|hangs)\\s+(?:[\\w-]+\\s+){0,2}?(?:on|in|under|beside|near|at|against|inside|atop)\\s+(?![^.]*\\b(?:his|her|him|hands?|palms?|arms|lap|chest|shoulders?|coat|grip|grasp)\\b)[^.;,]+[.]?$`, "i");
  const r = her(q, (m) => {
    const c = cumleler(m), i = c.findIndex((x) => elde.test(x));
    return i < 0 || c.some((x) => birakir.test(x)) ? m : c.filter((x, k) => k <= i || !yerde.test(x)).join(" ");
  });
  const ilk = r.sahneler.findIndex((x) => elde.test(String(x?.prompt || "")));
  if (ilk < 0 || typeof r.dunya !== "string") return r;
  let yeri = "";
  const parca = (x, ayrac) => x.split(ayrac).filter((y) => !yerde.test(y.trim()) || !(yeri ||= buyuk(y.trim().replace(/[.]?$/, "."))));
  const dunya = cumleler(r.dunya).map((x) => {
    const y = parca(x.replace(/[.]$/, ""), /;\s*/).map((z) => parca(z, /,\s+(?=(?:the|an?)\s+(?:[\w-]+\s+){1,5}(?:lies|stands|sits|rests|hangs|shows|fills|glows|burns|shines|leads|runs|stretches)\b)/i).join(", ")).filter(Boolean).join("; ");
    return y && buyuk(y) + ".";
  }).filter(Boolean).join(" ");
  if (!yeri || dunya.length < 20) return r;
  const masa = yeri.match(/\b(workbench|bench|table|counter|desk|shelf)\s+on\s+the\s+(?:left|right)\b/i)?.[1];
  if (masa && new RegExp(`\\b${masa}\\b`, "i").test(dunya)) yeri = yeri.replace(/\s+on\s+the\s+(?:left|right)(?=[.,])/i, ""); // kalan dünyada o tezgâh zaten bir yandadır
  // Eline almadan önceki sahnede eşya yerindedir: yeri o sahnenin kendi cümlesi olur.
  const gecer = new RegExp(`\\b${son}\\b`, "i");
  return { ...r, dunya, sahneler: r.sahneler.map((x, i) => {
    if (i >= ilk || typeof x?.prompt !== "string" || !gecer.test(x.prompt)) return x;
    const c = cumleler(x.prompt), k = c.findIndex((y) => /\b(?:shot|close-up|\d+\s?mm)\b/i.test(y));
    c.splice(k < 0 ? c.length : k, 0, yeri);
    return { ...x, prompt: c.join(" ") };
  }) };
};
// "He shakes the pea box in front of the microphone, moving from left to right toward the booth", hikâye "ayakta durarak ... sallıyor" (204, 87, 181. deneme): yerinde yapılan iş yürütülmez, ayak kayar.
// "The little brother watches the basket from right to left toward the rising balloon" (182. deneme): bakmanın, uzanmanın, diz çökmenin yürüyüş yönü olmaz.
const YOLDA = K.u`(?<!\p{L})(?:koş(?!ul)|yürü|ilerl|gidi|gide|git(?:ti|mek|me)|gel(?:ir|iyor|ip|en|erek|di)|çekil|kaç(?:ar|ıyor|ıp|arak|an|tı)|yaklaş|geç(?:er|iyor|ip|erek|erken|ti|mek)|sür(?:er|üyor|üp|erek|ükl|dü)|taşı(?:r|y|n|dı|mak)|atıl|tırman|iti(?:yor|p)|iter|kay(?:ar|ıyor|ıp|arak|dı)|yüz(?:er|üyor|üp|erek|dü)|uç(?:ar|uyor|up|arak|tu)|fırla|dal(?:ar|ıyor|ıp|arak|dı)|sıçra|zıpla|in(?:er|iyor|ip|erek|di)(?!\p{L})|çık(?:ar(?![ıt]|ma|ıl)|ıyor|ıp|arken|tı)|dön(?:er|üyor|üp|erek)|savrul|kovala|yetiş|adım|kürek|süzül|sürün|yuvarlan|yanaş|rampa)`;
const YERINDE_TASIT = K.i`\b(?:runs?|walks?|sprints?|rush(?:es)?|charges?|strides?|dash(?:es)?|crawls?|climbs?|gallops?|drives?|rides?|steps?|races?|swims?|fl(?:y|ies)|trudges?|march(?:es)?|hurr(?:y|ies)|push(?:es)?|drags?|hauls?|carr(?:y|ies)|heaves?|steers?|rows?|herds?|rolls?|slides?|descends?|leaps?|jumps?|lunges?)\b`;
const YON_KUYRUGU = K.i`,\s+moving\s+(?:\w+ly\s+)?from\s+(?:left\s+to\s+right|right\s+to\s+left)(?:\s+(?:in)?to(?:wards?)?\s+[^.,;]+)?(?=[.,;])`;
const YERINDE_VURAN = K.iu`^(?:\p{Lu}[\p{L}'’-]*|the)(?:\s+[\w'’-]+){0,3}?\s+(?:\w+ly\s+)?(?:strikes?|hits|hammers|pounds|taps|carves|polishes|rubs|sews|stitches|ties|knots|kneads|paints|wraps|scrubs|chisels)\b`;
const YONSUZ_IS = K.iu`^((?:\p{Lu}[\p{L}'’-]*|the)(?:\s+[\w'’-]+){0,3}?\s+(?:\w+ly\s+)?(watch(?:es)?|looks?|gazes?|stares?|reach(?:es)?|leans?|kneels?|crouch(?:es)?|squats?|sits?|blows?|listens?|reads?|examines?|points?|sinks?|slumps?|collapses?|curls?|bows?|lowers?)\b)([^.,;]*?)\s+from\s+(?:left\s+to\s+right|right\s+to\s+left)(?:\s+(?:in)?to(?:wards?)?\s+((?:the|an?|his|her|its)\s+[^.,;]+))?(?=[.,;])`;
// "He climbs the rough bark of the massive tree, hands gripping the ridges from right to left toward the high branches" (272. deneme): dik tırmanan yana gitmez, eller gövdede kayar.
const DIK_TIRMANAN = K.i`\b(?:climb(?:s|ing)?|scal(?:es|ing)|clamber(?:s|ing)?|shinn(?:y|ies|ying))\b(?:(?!\bfrom\b)[^.,;])*\b(?:trees?|trunks?|bark|ropes?|ladders?|poles?|masts?|cliffs?|rock\s+face|walls?|chimney|drainpipe)\b`;
export const yerindeYon = (p) => !dolu(p) ? p : her(p, (m, i, x) => cumleler(m).map((c) => {
  if (DIK_TIRMANAN.test(c)) return c.replace(/,?\s+(?:moving\s+)?from\s+(?:left\s+to\s+right|right\s+to\s+left)(?=\s+(?:in)?to(?:wards?)?\s|\s+up\b|[.,;])/i, "");
  if (YERINDE_TASIT.test(c)) return c;
  if (YON_KUYRUGU.test(c) && YERINDE_VURAN.test(c)) return c.replace(YON_KUYRUGU, ""); // "He strikes the lamp with a stone, moving from right to left toward the pedestal" (217. deneme)
  if (YON_KUYRUGU.test(c)) return YOLDA.test(String(x?.olay || "").toLocaleLowerCase("tr")) || !x?.olay ? c : c.replace(YON_KUYRUGU, "");
  return c.replace(YONSUZ_IS, (_, bas, fiil, orta, hedef) => {
    if (/\bagainst\b/i.test(orta)) return _; // "leans against the crate from right to left": omuzla itmedir
    if (!hedef || /\b(?:the|an?|his|her|its|toward)\b/i.test(orta)) return bas + orta;
    return `${bas}${orta} ${/^(?:kneel|crouch|squat|sit)/i.test(fiil) ? "beside" : "toward"} ${hedef}`;
  });
}).join(" "));
// "The gull rises upward, soaring toward the blue sea with the white bandage still visible on its wing" (205. deneme): sargı kanadı gövdeye bağlar, sargılı kuş uçamaz.
const KUS = "(?:bird|gull|seagull|sparrow|pigeon|dove|eagle|hawk|falcon|owl|stork|swallow|crow|raven|parrot|swan|crane|duck|goose|heron|robin)", KUS_TURU = tembel(() => new RegExp(`\\b${KUS}\\b`, "i"));
// Uçan, sargılı kuşun kendisidir: "a flock of gulls", "the nurse ... watches the gull fly", "she takes off her hat" sayılmaz (969 denetimi).
const UCUS = "(?:soar(?:s|ing)?|fl(?:ies|ying)|takes?\\s+(?:flight|off(?!\\s+(?:his|her|the|its|a)\\b))|lifts?\\s+(?:itself|off)|spread(?:s|ing)?\\s+(?:its|his|her|both)\\s+wings|wings\\s+(?:spread|wide|open))";
const UCAN = tembel(() => new RegExp(`^(?:The|A|His|Her)\\s+(?:(?!flock|group|pair|with|and|of)[\\w-]+\\s+){0,3}?${KUS}\\b[,]?\\s+(?:(?!(?:she|he|they|while|as|beside|near|at|above|under|over|with|bandage\\w*|splint\\w*)\\b)[\\w'-]+,?\\s+){0,6}?${UCUS}\\b|^(?:It|Its)\\s+(?:(?!(?:she|he|they|while|as|beside|near|at)\\b)[\\w'-]+,?\\s+){0,5}?${UCUS}\\b`, "i"));
const SARGI = "(?:bandages?|splints?|gauze|dressing)", SARGI_COZULUR = tembel(() => new RegExp(`\\b${SARGI}\\b[^.]*\\b(?:falls?|slips?|drops?|loosens?|unravels?|unwinds?|comes?\\s+(?:off|loose)|on\\s+the\\s+(?:ground|sand|stones?|rocks?|grass|floor|table))\\b|\\b(?:unwraps?|unties|removes?|takes?\\s+off|wraps?|wrapping|ties|tying|winds|secures|binds|fastens|bandages)\\b[^.]*\\b(?:${SARGI}|wing)\\b`, "i"));
const SARGI_SIFATI = "(?:(?:small|clean|white|thin|tight|snug|soft|linen|cotton|cloth|gauze|fresh|makeshift|pale|blue|red|brown|torn|narrow|neat|little|crisp|secure|stark)\\s+){0,3}?";
const SARGILI_KUYRUK = tembel(() => new RegExp(`(?:,\\s+(?:with\\s+)?|\\s+with\\s+)(?:the|its|a)\\s+${SARGI_SIFATI}${SARGI}(?:\\s+(?:still|now|just|clearly))*(?:\\s+(?:visible|wrapped|tied|fluttering|trailing|attached|secured?|snug|bright|white|tight))*(?:\\s+(?:on|around|from|to|against|under)\\s+(?:its|the)\\s+(?:[\\w-]+\\s+){0,2}?(?:wings?|body|feathers))?(?=[.,;])`, "gi"));
const SARGI_CUMLESI = tembel(() => new RegExp(`^(?:The|Its)\\s+${SARGI_SIFATI}${SARGI}\\b(?![^.]*\\b(?:his|her|their)\\b)`, "i"));
export const sargiliUcus = (p) => {
  if (!dolu(p)) return p;
  const kus = [p.karakter, p.ikinci?.tarif, p.ikinci?.ad, p.ucuncu?.tarif].some((x) => KUS_TURU.test(String(x || "").slice(0, 90)));
  return her(p, (m) => {
    if (!/\b(?:bandage|splint|gauze|dressing)/i.test(m) || SARGI_COZULUR.test(m) || /\b(?:tries|trying|cannot|can't|unable|fails?|struggl\w+)\b/i.test(m)) return m;
    const c = cumleler(m);
    if (!c.some((x) => UCAN.test(x) && (/^The|^A/i.test(x) || kus))) return m;
    const y = c.filter((x) => !SARGI_CUMLESI.test(x)).map((x) => (UCAN.test(x) || /^Its?\b/.test(x) ? x.replace(SARGILI_KUYRUK, "") : x).replace(/\bits\s+bandaged\s+(?=wing)/gi, "its healed "));
    return y.length ? y.join(" ") : m;
  });
};
// Köpek kendi boynundaki tasmayı koklayamaz (62. deneme): burnu yere iner.
const KENDI_TASMASI = K.giu`\b(sniff(?:s|ing)?|smell(?:s|ing)?|lick(?:s|ing)?)\s+(?:at\s+)?(?:the|its|his|her)\s+(?:[\w-]+\s+){0,4}?collar\b`;
export const kendiTasmasi = (p) => {
  const tasmali = [p?.karakter, p?.ikinci?.tarif, p?.ucuncu?.tarif].some((x) => /\bwearing\s[^.]*\bcollar\b/i.test(x || "") && /\b(?:dog|hound|retriever|terrier|shepherd dog|puppy|wolf|fox|cat|kitten)\b/i.test(x || ""));
  return !dolu(p) || !tasmali ? p : her(p, (m) => cumleler(m).map((x) => (/^(?:The\s+(?:[\w-]+\s+){0,3}?(?:dog|hound|puppy|wolf|fox|cat|kitten)|It)\b/i.test(x) ? x.replace(KENDI_TASMASI, (_, f) => `${f} the ground`) : x)).join(" "));
};
// Tarifte sandaletli usta "heavy boots thudding against the marble" diye koşuyordu (25. deneme): ayağındaki tarifteki ayakkabıdır.
const AYAKLIK = "boots|sandals|shoes|sneakers|slippers|clogs|loafers|moccasins", BASAR = "thud|strik|pound|splash|skid|slip|slam|dig|scrap|crunch|clatter|slid|kick|sink|stomp|tap|hit|grip|scuff|squelch|slap";
export const ayagindaki = (p) => {
  const giydigi = String(p?.karakter || "").match(new RegExp(`\\b(${AYAKLIK})\\b|\\b(barefoot|bare\\s+feet)\\b`, "gi")) || [];
  if (!dolu(p) || giydigi.length !== 1 || p.sahneler.some((x) => /\b(?:takes?|pulls?|kicks?|slips?|puts?)\s+(?:off|on)\b[^.]*\b(?:boots?|shoes?|sandals?|slippers?)\b/i.test(x?.prompt || ""))) return p;
  const asil = /bare/i.test(giydigi[0]) ? "bare feet" : giydigi[0].toLowerCase();
  const desen = new RegExp(`(,\\s+(?:his|her)?\\s?)((?:heavy|worn|leather|thick|old|muddy|wet|sturdy|weathered|rubber|dusty|brown|black|hard|solid|soaked)\\s+){0,3}(${AYAKLIK}|bare\\s+feet)(?=\\s+(?:${BASAR})\\w*ing\\b)`, "gi");
  return her(p, (m) => cumleler(m).map((x) => (/^(?:[^,.]{0,40},\s+)?(?:he|she)\s+(?!and\b)/i.test(x) ? x.replace(desen, (y, bas, _, ne) => (ne.toLowerCase().replace(/\s+/, " ") === asil ? y : `${bas}${asil}`)) : x)).join(" "));
};
// "He heaves a massive, heavy stone slab upward": tek insanın kaldırdığı taş "massive" yazılınca ev kadar çizilir. Kaldırabildiği taş ağırdır, dev değildir.
const KALDIRILAN = K.giu`\b((?:he|she)\s+(?:\w+ly\s+)?(?:heaves|lifts|hoists|raises|carries)\s+(?:up\s+)?(?:a|the)\s+)(?:(?:massive|huge|giant|enormous|colossal|gigantic|towering)(?:,\s*|\s+))+((?:heavy\s+)?(?:[\w-]+\s+){0,2}?(?:stone|rock|boulder|slab|beam|log|column|pillar|block|trunk))\b(?![^.]*\b(?:lever|pulley|crowbar|winch|crane|pole|rope|ropes|chain|jack|together)\b)`;
export const kaldirilanYuk = (p) => (!dolu(p) || !/\b(?:man|woman|boy|girl)\b/i.test(String(p.karakter || "")) || /\b(?:giant|ogre|troll|god|goddess|robot|superhero|armou?red)\b/i.test(p.karakter) ? p : her(p, (m) => m.replace(KALDIRILAN, (_, bas, ne) => `${bas}${/^heavy\b/i.test(ne) ? "" : "heavy "}${ne}`)));
// "He covers the fox with his charcoal wool coat" (173, 273. deneme): paltoyu tilkinin üstüne örten adam aynı karede paltosuyla da çiziliyordu. Kare kodu üstünden çıkanı "drapes his coat over the fox",
// "wraps his coat around the puppy", "takes off his scarf" diye tanır, söz o hâle getirilir. Kucağındakini giydiği paltonun içine alan, kendi yüzünü örten çıkarmamıştır.
const USTLUK = "overcoat|raincoat|coat|jacket|parka|cloak|cape|scarf|shawl|cardigan|blazer";
const ORTER = { cover: "drape", shield: "drape", shroud: "drape", wrap: "wrap", swaddle: "wrap", bundle: "wrap", envelop: "wrap" };
const GERER = "(tie|knot|wind|tuck|spread|pull|fold|loop|bind|lay|throw|place|drape|wrap|put)(s|es|ing)?";
const buyukse = (ilk, x) => (/^[A-Z]/.test(ilk) ? x[0].toUpperCase() + x.slice(1) : x);
const cekim = (fiil, m) => (/ing$/i.test(m) ? { drape: "draping", wrap: "wrapping", lay: "laying" }[fiil] : `${fiil}s`);
export const ustundenAlinan = (p) => {
  const k = String(p?.karakter || ""), g = [...new Set((k.match(new RegExp(`\\b(?:${USTLUK})\\b(?!\\s+(?:hook|rack|pocket|button)s?\\b)`, "gi")) || []).map((x) => x.toLowerCase()))];
  const o = /^(?:an?|the)\s+(?:[^,.]{0,60}\s)?(?:man|boy|grandfather|father)\b/i.test(k) ? "his" : /^(?:an?|the)\s+(?:[^,.]{0,60}\s)?(?:woman|girl|grandmother|mother)\b/i.test(k) ? "her" : "";
  if (!dolu(p) || !o) return p;
  const oteki = `${p.ikinci?.tarif || ""} ${p.ucuncu?.tarif || ""}`, tum = p.sahneler.map((x) => x?.prompt || "").join(" ").replace(/\b(?:photo\w*|letter|note|map|key|coin|ring|envelope|book|watch|medal|compass)\b[^.;,]{0,40}/gi, ""); // cebindeki fotoğraf, hırkanın içine alınan kedi değildir
  for (const x of g) {
    const G = `((?:(?!(?:and|with|in|of|over)\\b)[\\w-]+\\s+){0,4}?${x})\\b(?!\\s+(?:sleeve|pocket|collar|hem|lapel|button|belt)s?\\b)`, KIM = `(?:the|${o})\\s+(?:own\\s+)?`;
    const NE = `((?:the|an?|his|her|its|him|them)\\b(?!\\s+(?:own|sleeve|collar))(?:\\s+(?!(?:with|in|and|as|while|around|over|across|on|onto|to|against|from|until|at)\\b)[\\w'’-]+){0,5}?)`, KENDI = new RegExp(`^${o}\\b(?!\\s+(?:[\\w-]+\\s+){0,2}?(?:${"dog|puppy|cat|kitten|son|daughter|brother|sister|grandson|granddaughter|horse|donkey|goat|lamb|child|baby|friend|wife|husband|mother|father"})\\b)`, "i");
    if (new RegExp(`\\b${x}\\b`, "i").test(oteki) || new RegExp(`\\b(?:inside|beneath|under|out\\s+of|open(?:s|ing)?|unbutton(?:s|ing)?|unzip(?:s|ping)?)\\s+${KIM}(?:[\\w-]+\\s+){0,4}?${x}\\b|\\b${x}\\s+(?:wide\\s+)?open\\b`, "i").test(tum)) continue;
    const ile = new RegExp(`\\b(${Object.keys(ORTER).join("|").replace("wrap", "wrap(?:p(?=ing))?")})((?:s|es|ing))?\\s+${NE}\\s+(?:\\w+ly\\s+)?(?:with|in|inside|into)\\s+${KIM}${G}`, "gi");
    const ustune = new RegExp(`\\b${GERER.replace("wrap", "wrap(?:p(?=ing))?").replace("knot", "knot(?:t(?=ing))?")}\\s+${KIM}${G}(?:\\s+\\w+ly)?\\s+(around|over|across|onto|on)\\s+${NE}(?=[,.;]|\\s+(?:to|as|and|while|with|in|until|against|on|at)\\b)`, "gi");
    const boynundan = new RegExp(`\\b(pull|take|unwrap|unwind|remove|untie|slip|loosen|tug|draw)(s|es|ing)?\\s+${KIM}${G}\\s+(?:off\\s+)?from\\s+(?:around\\s+)?${o}\\s+(?:own\\s+)?(?:neck|shoulders?|back)\\b`, "gi");
    p = her(p, (m) => m.replace(ile, (y, f, ek, ne, giysi) => { const kok = f.toLowerCase().replace(/pp$/, "p"), v = ORTER[kok]; return KENDI.test(ne) || !ek ? y : buyukse(f, `${cekim(v, ek)} ${o} ${giysi} ${v === "wrap" ? "around" : "over"} ${ne}`); })
      .replace(ustune, (y, f, ek, giysi, yer, ne) => {
        if (KENDI.test(ne) || !ek) return y;
        const v = /^(?:drap|wrap|put|plac|lay|throw)/i.test(f) ? `${f}${ek}` : buyukse(f, cekim(/^(?:tie|knot|wind|tuck|loop|bind|pull)/i.test(f) && /around|over/i.test(yer) ? "wrap" : "drape", ek));
        return `${v} ${o} ${giysi} ${yer.toLowerCase()} ${ne}`;
      })
      .replace(boynundan, (y, f, ek, giysi) => (ek ? buyukse(f, `${/ing$/i.test(ek) ? "taking" : "takes"} off ${o} ${giysi}`) : y)));
  }
  return p;
};
// "The air is clear with no dust or wind visible" (111. deneme): görüntü modeli olumsuzu okumaz, adı geçen tozu çizer. Hava, ışık ve boşluk sözünün olumsuzu düşer; "no trees" gibi yer sözü kalır.
const OLMAYAN = "(?:dust|clouds?|wind|breeze|shadows?|rain|snow|fog|mist|haze|smoke|contents|people|passers-?by|footprints)", OLMAYAN_LISTE = `(?:visible\\s+)?${OLMAYAN}(?:\\s*(?:,|or|and|nor)\\s+(?:no\\s+)?${OLMAYAN})*(?:\\s+(?:is|are)?\\s*(?:visible|in\\s+sight|present|anywhere|to\\s+be\\s+seen))?`;
const OLMAYAN_EK = tembel(() => new RegExp(`(?:,\\s*(?:and\\s+)?(?:with\\s+)?|\\s+(?:and|with|and\\s+with)\\s+)no\\s+${OLMAYAN_LISTE}(?=\\s*(?:[,.;]|$))`, "gi")), OLMAYAN_CUMLE = tembel(() => new RegExp(`^(?:There\\s+(?:is|are)\\s+)?no\\s+${OLMAYAN_LISTE}\\.?$`, "i"));
export const olumsuzsuz = (p) => {
  const yaz = (x) => (typeof x === "string" && /\bno\s/i.test(x) ? cumleler(x).filter((c) => !OLMAYAN_CUMLE.test(c)).join(" ").replace(OLMAYAN_EK, "") || x : x);
  return !dolu(p) ? p : { ...her(p, yaz), dunya: yaz(p.dunya), ...(typeof p.nesne?.tarif === "string" ? { nesne: { ...p.nesne, tarif: yaz(p.nesne.tarif) } } : {}) };
};
// "He and the first boy and the second boy pull the sack" (50. deneme).
const UC_OZNE = K.g`\b(He|She|It) and (the (?:first|second|third|little|young|younger|older|old|other|small|elderly) [a-z]+) and (the (?:first|second|third|little|young|younger|older|old|other|small|elderly) [a-z]+)\b`;
export const ucOzne = (p) => (!dolu(p) ? p : her(p, (m) => m.replace(UC_OZNE, "$1, $2 and $3")));
// "The old burlap sacks, coarse, tan-colored fabric strips": atın ayağına bağlanan bez, adı yüzünden dolu çuval diye çizilir (102. deneme).
const CUVAL_BEZI = K.gi`\b(burlap|hessian|jute)\s+(?:sacks?|bags?)\b`;
export const cuvalBezi = (p) => {
  const ad = String(p?.nesne?.ad || ""), tarif = String(p?.nesne?.tarif || "");
  if (!dolu(p) || !new RegExp(CUVAL_BEZI.source, "i").test(ad) || !/\b(?:strips?|rags?|cloths?|wrappings?)\b/i.test(tarif) || /\b(?:filled|full|bulging|stuffed|sacks?)\b/i.test(tarif)) return p;
  return { ...her(p, (m) => m.replace(CUVAL_BEZI, "$1 strips")), nesne: { ...p.nesne, ad: ad.replace(CUVAL_BEZI, "$1 strips") } };
};
// "She unties the leather halter from the donkey's neck", sonra yuları sütuna bağlar; eşeğin tarifi her sahnede "with a dark brown leather halter" (103. deneme): iki yular çizilir.
const KOSUM = "halter|bridle|collar|harness|leash|saddle|bell|reins|rope|blanket|ribbon";
export const cozulenKosum = (p) => {
  if (!dolu(p)) return p;
  const tum = p.sahneler.map((x) => x?.prompt || "").join(" ");
  const sade = (tarif) => {
    const m = String(tarif || "").match(new RegExp(`,?\\s*(?:and\\s+)?(?:with|wearing)\\s+(?:an?|its)\\s+(?:[\\w-]+\\s+){0,4}?(${KOSUM})\\b(?:\\s+(?:around|on|over)\\s+its\\s+\\w+)?(?=\\s*(?:[,.;]|$))`, "i"));
    if (!m || !/\b(?:dog|puppy|horse|donkey|mule|camel|cow|ox|calf|goat|sheep|lamb|elephant|cat)\b/i.test(tarif)) return tarif;
    return new RegExp(`\\b(?:unt(?:ies|ie|ying)|unbuckl(?:es?|ing)|unfasten(?:s|ing)?|remov(?:es?|ing)|tak(?:es?|ing)|slip(?:s|ping)?|pull(?:s|ing)?|loosen(?:s|ing)?|unhook(?:s|ing)?|cut(?:s|ting)?)\\s+(?:off\\s+)?(?:the|its|his|her)\\s+(?:[\\w-]+\\s+){0,4}?${m[1]}\\s+(?:off|from)\\b`, "i").test(tum) ? String(tarif).replace(m[0], "") : tarif;
  };
  const alan = (y) => (y?.tarif ? { ...y, tarif: sade(y.tarif) } : y);
  return { ...p, ikinci: alan(p.ikinci), ucuncu: alan(p.ucuncu) };
};
// "The little boy stands beside her ... Waist-up medium shot": altı yaşındaki çocuk yetişkinin bel üstü kadrajına yalnız saçıyla girer (103. deneme). Kucaktaki, omuzdaki ve diz çöküp konuşulan çocuk sığar.
export const KUCUK_COCUK = K.i`\b(?:(?:[2-9]|two|three|four|five|six|seven|eight|nine)[-\s]years?[-\s]old|aged?\s+[2-9]\b|toddler)\b`;
export const COCUK_ALCAK = K.i`\b(?:kneel\w*|knelt|crouch\w*|squat\w*|bends?|sits?|sitting|seated|lift\w*|carr(?:y|ies|ying)|cradl\w*|holds?\s+(?:the|his|her)\s+(?:\w+\s+)?(?:boy|girl|son|daughter|child|brother|sister|grandson|granddaughter)|hugs?|hugging|embrac\w*|shoulders?\s+of|bench|table|counter|stairs?|steps|crate|cart|wagon|saddle)\b`;
export const cocukKadraji = (p) => {
  if (!dolu(p) || KUCUK_COCUK.test(p.karakter || "") || !/\b(?:man|woman)\b/i.test(String(p.karakter || "").slice(0, 80))) return p;
  const adlar = [p.ikinci, p.ucuncu].filter((x) => KUCUK_COCUK.test(x?.tarif || "")).map((x) => String(x.ad || "").replace(/^the\s+/i, "").replace(/[^\w\s-]/g, "").trim()).filter(Boolean);
  if (!adlar.length) return p;
  const ayakta = new RegExp(`\\b(?:the|his|her)\\s+(?:${adlar.join("|")})\\s+(?:\\w+ly\\s+)?(?:stands?|walks?|runs?|waits?|jumps?|trots?|follows?)\\b`, "i");
  return her(p, (m) => (ayakta.test(m) && !COCUK_ALCAK.test(m) ? m.replace(BEL_USTU, (x) => `${/^[A-Z]/.test(x) ? "M" : "m"}edium wide`) : m));
};
// "Both of his arms wrapped around the torch" (106. deneme): bezi yanan sopaya sarılan adam alevi kucaklar. İstek bu kalıbı büyük yük için verir; ince, yanan ya da keskin eşya ellerle tutulur.
const SAPLI = "torch|lantern|candle|oil\\s+lamp|lamp|stick|staff|spear|sword|axe|shovel|hammer|broom|oar|paddle|crowbar|cane|rake|pitchfork|umbrella|reins|rope|halter|leash";
const SAPA_SARILAN = tembel(() => new RegExp(`\\b(?:both\\s+(?:of\\s+)?)?((?:his|her)\\s+)?arms\\s+wrapped\\s+(?:tightly\\s+)?around\\s+(the|his|her|a)\\s+((?:(?!(?:and|with|of|on|in)\\b)[\\w-]+\\s+){0,2}?(?:${SAPLI}))\\b(?!['’\\s-]*(?:s\\b|bearer|post|stand|bundle|basket))`, "gi"));
// "Both of his arms wrapped tightly around the blue tennis ball against his chest" (282. deneme): avuca sığan eşyaya iki kol dolanmaz, model topu karpuz kadar çizer.
const AVUCA_SIGAN = "(?:tennis|golf|ping-pong|small|tiny|little|rubber)\\s+(?:[\\w-]+\\s+)?ball|coin|key|ring|locket|necklace|pendant|bracelet|pocket\\s+watch|wristwatch|compass|letter|note|photo(?:graph)?|envelope|whistle|button|medal|badge|seed|marble|seashell|harmonica|feather|ticket|figurine";
const AVUCA_SARILAN = tembel(() => new RegExp(`\\b(?:both\\s+(?:of\\s+)?)?((?:his|her)\\s+)?arms\\s+wrapped\\s+(?:tightly\\s+)?around\\s+(the|his|her|a)\\s+((?:(?!(?:and|with|of|on|in)\\b)[\\w-]+\\s+){0,3}?(?:${AVUCA_SIGAN}))\\b(?!['’\\s-]*(?:s\\b|box|case|rack|board|tree))`, "gi"));
// "Holds the torch on the ground": yere değen alev taşı aydınlatmaz, söner.
const YERDE_ALEV = K.gi`\b(holds?|holding|keeps?|keeping)\s+((?:the|his|her)\s+(?:[\w-]+\s+){0,2}?torch)\s+(?:low\s+)?on\s+the\s+((?:[\w-]+\s+){0,2}?(?:ground|floor|cobblestones|pavement|stones|snow|ice))\b`;
// "Grips the silver metal handle of the baby stroller with both of his arms wrapped tightly around it" (206. deneme): tutamak ellerle kavranır, kollar pusete dolanmaz.
const TUTAMAGA_SARILAN = tembel(() => new RegExp(`\\b((?:grip|grab|hold|grasp|seize|clutch|catch)(?:s|es|ping|bing|ing)?\\s+(?:onto\\s+)?(?:the|his|her|its)\\s+[^.,;]{0,40}?\\b(?:handle(?:bar)?s?|railing|rail|bar|lever|crank|steering\\s+wheel|${SAPLI})\\b[^.,;]{0,40}?)\\s+with\\s+both\\s+(?:(?:of\\s+)?(?:his|her)\\s+)?arms\\s+wrapped\\s+(?:tightly\\s+)?around\\s+(?:it|them)\\b`, "gi"));
export const sapindanTutan = (p) => her(p, (m) => m
  .replace(TUTAMAGA_SARILAN, "$1 with both hands")
  .replace(SAPA_SARILAN, (_, kim, bir, ad) => `both ${kim ? kim.toLowerCase() : ""}hands gripping ${bir} ${ad}`)
  .replace(AVUCA_SARILAN, (_, kim, bir, ad) => `both ${kim ? kim.toLowerCase() : ""}hands closed tightly around ${bir} ${ad}`)
  .replace(YERDE_ALEV, "$1 $2 just above the $3"));
// "Adam yerdeki topa bakarken, köpek ... topu kokluyor": "presses its nose against the blue tennis ball held near the man's hand" (282. deneme). Top yerdeyse elde çizilmez; o sahnede yerden alınıyorsa dokunulmaz.
const ELE_YAKIN = K.gi`\b((?:the|his|her)\s+(?:[\w-]+\s+){0,3}?[\w-]+)\s+held\s+(?:near|beside|by|close\s+to|next\s+to|in)\s+((?:the\s+[\w-]+['’]s|his|her|their)\s+(?:[\w-]+\s+)?hands?)\b`, YERDE_DURAN = K.u`(?<!\p{L})(?:yerdeki|yerde\s+duran|kaldırımdaki|zemindeki)(?!\p{L})`, YERDEN_ALIR = K.u`(?<!\p{L})(?:eline|yerden|kaldır(?!ım)|kucağına|al(?:ır|ıyor|ıp|arak)(?!\p{L}))`;
export const yerdekiElde = (p) => !dolu(p) ? p : her(p, (m, i, x) => {
  const o = String(x?.olay || "").toLocaleLowerCase("tr");
  return YERDE_DURAN.test(o) && !YERDEN_ALIR.test(o) ? m.replace(ELE_YAKIN, (_, ne, el) => `${ne} lying on the ground beside ${el}`) : m;
});
// "Medium wide shot, the apprentice holds ..., tracking shot, medium wide shot": yakın çekim dize inince aynı ölçek iki kez kalır.
const IKI_OLCEK = K.gi`\b((?:medium\s+wide|waist-?up\s+medium|full-?body|wide|medium|close-?up)\s+shot)\b([^.]*?),\s*\1\b(?!\s+of\b)`;
// "Waist-up medium shot, tracking shot, medium wide shot" (112. deneme): iki ayrı ölçekten geniş olanı kalır, üç kişi bel üstüne sığmaz.
const IKI_AYRI = K.gi`\b(w|m)(?:aist-?up(?:\s+medium)?|edium)\s+shot\b((?:,\s+(?:[\w-]+\s+){0,3}?(?:shot|push-in|eye-level)){0,3}),\s+(medium\s+wide|wide|full-?body)\s+shot\b(?=\s*[,.]|$)`;
// "Sharp focus on his grit": soyut söz çizilmez, "grit" kum tanesi olur.
const SOYUT_ODAK = K.gi`\b((?:sharp|medium|soft|crisp|clear)\s+)?(focus)(?:ing|ed)?\s+on\s+(?:the|his|her|its)\s+(?:[\w-]+\s+)?(?:grit|determination|resolve|effort|struggle|emotion|exhaustion|intensity|tension|desperation|courage|reunion|bond|moment|relief)\b(?=\s*[,.]|$)`;
export const tekKezOlcek = (metin) => (typeof metin !== "string" ? metin : metin
  .replace(IKI_OLCEK, "$1$2")
  .replace(IKI_AYRI, (_, b, ara, genis) => `${/[A-Z]/.test(b) ? genis[0].toUpperCase() : genis[0].toLowerCase()}${genis.slice(1)} shot${ara}`)
  .replace(new RegExp(`,\\s*${SOYUT_ODAK.source}`, "gi"), (_, nasil) => (nasil ? `, ${nasil}focus` : "")));
// "A medium wide shot, tracking shot, focusing on the group" (108, 111 ve 267. deneme): iki kişiyle bir keçi varken "group" kareye yabancı insan ekletir. Kimin göründüğünü sahne zaten söylüyor.
const KUME_ODAGI = K.gi`,\s*(?:(?:sharp|medium|soft|crisp|clear|tight)\s+)?(?:focus(?:ed|ing)?\s+on|centered\s+on|framing|capturing|following)\s+the\s+(?:entire\s+|whole\s+|small\s+)?(?:(?:group|trio|duo|pair)(?:\s+and\s+(?:the|his|her|their)\s+(?:[\w-]+\s+){0,2}?[\w-]+)?|(?:(?:rushing|running|moving|approaching|struggling|two|three)\s+){1,2}(?:figures|people|characters)|(?:group|trio|duo|pair)['’]s\s+(?:[\w-]+\s+){1,2}?[\w-]+)(?=\s*(?:[,.]|$))`;
const KUME_KADRI = K.gi`,\s*(?:keeping|holding)\s+(?:the\s+(?:entire\s+|whole\s+)?(?:group|trio|duo|pair)|all\s+(?:of\s+them|three))\s+(?:in|within)\s+(?:the\s+)?(?:frame|shot|view|focus)\b`;
export const kumesiz = (p) => her(p, (m) => m.replace(KUME_ODAGI, "").replace(KUME_KADRI, ""));
// "He and the first neighbor press their weight against the stone block, the second neighbor pushes from the right ... Waist-up medium shot" (105. deneme): dikey karede üç kişi ve dev taş (ya da at)
// bel üstüne sığmaz, biri kenarda kesilir. Üç insan (116. deneme) büyük eşya olmadan da sığmaz. Diz çöken, sarılan ve kucağa alınan üçlü birbirine yakındır, kalır.
const IRI_ESYA = K.i`\b(?:massive|huge|giant|enormous|colossal|towering|man-high|man-sized|large\s+(?:wooden|stone|heavy))\b`, IRI_HAYVAN = K.i`\b(?:horse|donkey|mule|camel|cow|ox|buffalo|elephant|bear)\b`;
const IRI_YER = K.i`\b(?:the|his|her|their|a)\s+(?:[\w-]+\s+){0,3}?(?:boat|rowboat|raft|cart|wagon|carriage|gate|boulder|tree\s+trunk|water\s*wheel|wooden\s+wheel|mill\s*stone)\b`;
const SARILAN = K.i`\b(?:hug|embrac|cradl)\w*|\barms?\s+(?:wrapped\s+)?around\b|\bin(?:to)?\s+(?:his|her|their)\s+(?:arms|lap)\b`;
export const ucluKadraj = (p) => {
  const kisa = (y) => (typeof y?.ad === "string" && y.tarif ? y.ad.toLowerCase().replace(/^(?:the|an?|his|her)\s+/, "").replace(/[^a-z\s-]/g, "").trim() : ""), adlar = [kisa(p?.ikinci), kisa(p?.ucuncu)];
  if (!dolu(p) || !adlar.every(Boolean) || !/\b(?:man|woman|boy|girl)\b/i.test(String(p.karakter || "").slice(0, 80))) return p;
  const insan = [p.ikinci, p.ucuncu].every((y) => /\b(?:man|woman|boy|girl)\b/i.test(String(y.tarif).slice(0, 60))), iri = insan || IRI_HAYVAN.test(adlar.join(" ")), esya = typeof p.nesne?.ad === "string" && IRI_ESYA.test(String(p.nesne.tarif || "").slice(0, 60)) ? p.nesne.ad.match(/([a-z]{3,})\s*$/i)?.[1] : "";
  const kisiOzne = new RegExp(`\\b(?:he|she|they|his|her|their|${adlar.join("|")})\\b`, "i"); // "A pile of loose dirt sits at the edge of the frame" kimseyi oturtmaz
  return her(p, (m) => (adlar.every((x) => new RegExp(`\\b${x}\\b`, "i").test(m)) && (iri || IRI_YER.test(m) || (esya && new RegExp(`\\b${esya}\\b`, "i").test(m))) && !cumleler(m).some((c) => kisiOzne.test(c) && ALCALDI.test(c.replace(DURAN_ESYA, " "))) && !SARILAN.test(m) ? m.replace(BEL_USTU, (x) => `${/^[A-Z]/.test(x) ? "M" : "m"}edium wide`) : m));
};
// "The stone block rolls slowly over the wooden logs" (105. deneme): köşeli taş takla atar gibi çizilir. Yuvarlanan kütüklerdir, taş üstlerinde düz ilerler.
const TASI_YUVARLAR = K.gi`\b((?:stone\s+|granite\s+|marble\s+|heavy\s+)?(?:block|slab|column|statue|crate|chest|cart|boat))\s+(?:rolls?|tumbles?)\s+((?:[a-z]+ly\s+)?)(?:forward\s+)?(?:over|across|along|on(?:\s+top\s+of)?)\s+the\s+((?:\w+\s+){0,2}?(?:logs|rollers|trunks|poles))\b`;
// Eski çağ filminde "construction site" vinçli, baretli şantiye çizdirir.
const SANTIYE = K.gi`\b(?:building|construction)\s+site\b`, ESKI_CAG = K.i`\b(?:ancient|medieval|roman|ottoman|byzantine|hittite|egyptian|temple|antique)\b`;
export const duzTas = (p) => {
  if (!dolu(p)) return p;
  const y = her(p, (m) => m.replace(TASI_YUVARLAR, (_, ne, nasil, ustte) => `${ne} moves ${nasil}forward, its flat base on the turning ${ustte}`)), santiye = (x) => (typeof x === "string" ? x.replace(SANTIYE, "stonemason's yard") : x);
  return ESKI_CAG.test(String(p.dunya || "")) && !/\b(?:crane|excavator|scaffold|helmet|archaeolog\w*|museum)\b/i.test(`${p.dunya} ${p.karakter}`) ? { ...y, dunya: santiye(y.dunya), sahneler: y.sahneler.map((x) => (x ? { ...x, prompt: santiye(x.prompt), ...(x.yer ? { yer: santiye(x.yer) } : {}) } : x)) } : y;
};
// "The second neighbor helping him pull the lever, the neighbor beside him, the second neighbor near them" (112. deneme): yazar istekteki kalıbı sona ekledi, aynı kişi bir cümlede iki yerde
// durdu ve kareye üçüncü komşu girerdi. İşi zaten yazılan kişinin işsiz ikinci anılışı düşer.
export const ikiKezYanda = (p) => {
  const adlar = [p?.ikinci?.ad, p?.ucuncu?.ad].map((x) => (typeof x === "string" ? x.toLowerCase().replace(/^(?:the|an?|his|her)\s+/, "").replace(/[^a-z\s-]/g, "").trim() : "")).filter(Boolean);
  return !adlar.length || !dolu(p) ? p : her(p, (m) => adlar.reduce((x, ad) => x.replace(new RegExp(`(\\b(?:the|his|her)\\s+${ad}\\b(?!['’])[^.!?]*?),\\s+(?:and\\s+)?(?:the|his|her)\\s+${ad}\\s+(?:close\\s+)?(?:beside|near|next\\s+to|behind)\\s+(?:him|her|them|it)(?=\\s*[,.])`, "gi"), "$1"), m));
};
// "The empty flour sacks now bulge with heavy grain" (112. deneme): ana eşyanın adı ve tarifi her sahnede "empty, limp and hollow" der, dolan çuval son karede yine boş çizilir.
// Boş hâl eşyanın adı değil, dolana kadarki sahnelerin sözüdür.
const DOLAR = "(?:now\\s+|finally\\s+|slowly\\s+)?(?:bulges?|brims?|overflows?|swells?|fills?\\s+(?:up|with)|(?:is|are|stands?)\\s+(?:now\\s+)?(?:full|filled|brimming|overflowing))\\b";
export const dolanEsya = (p) => {
  const ad = p?.nesne?.ad, isim = typeof ad === "string" && /\bempty\s/i.test(ad) ? ad.match(/([a-z]{3,})\s*$/i)?.[1] : "";
  if (!isim || !dolu(p)) return p;
  const dolar = new RegExp(`\\b${isim}\\s+${DOLAR}`, "i"), ilk = p.sahneler.findIndex((x, i) => i && dolar.test(String(x?.prompt || "")));
  if (ilk < 0) return p;
  const bossuz = (x) => String(x || "").replace(/\bempty\s+/gi, ""), bos = new RegExp(`\\b(the|his|her)\\s+((?:[\\w-]+\\s+){0,2}?${isim})\\b(?!['’-])`, "i"), yalin = bossuz(ad);
  const tarif = typeof p.nesne.tarif === "string" ? p.nesne.tarif.split(/,\s*/).filter((x) => !/^(?:(?:and|now|limp|hollow|empty|flat|slack|slumped|sagging|deflated|collapsed)\s*)+[.]?$/i.test(x)).join(", ") : p.nesne.tarif;
  return { ...p, nesne: { ...p.nesne, ad: yalin, tarif: typeof tarif === "string" ? bossuz(tarif) : tarif }, sahneler: p.sahneler.map((x, i) => (typeof x?.prompt !== "string" ? x : { ...x, prompt: i >= ilk ? x.prompt.replace(new RegExp(`\\bempty\\s+(?=(?:[\\w-]+\\s+){0,2}?${isim}\\b)`, "gi"), "") : /\bempty\b/i.test(x.prompt) ? x.prompt : x.prompt.replace(bos, "$1 empty $2") })) };
};
// "A thin, dark brown wet leather strip with a glistening, reflective surface" her sahnede yazılı, son sahnede deri kurumuş (133. deneme); "the torn kite" yamanınca da adı yırtık kalır.
// Ana eşyanın değişen hâli tarifinden düşer, değişene kadarki sahneler onu kendi cümlesinde söyler.
const ESYA_HALI = [
  ["wet|damp|soaked|dripping|moist", "dry|dried|hardened|stiffened", K.gi`\s+with\s+an?\s+(?:(?:wet|glistening|glossy|shiny|slick|reflective|dripping),?\s+)+(?:surface|sheen|finish|texture)\b|\b(?:glistening|dripping|slick)\s+`],
  ["broken|cracked|torn|ripped|snapped|split|splintered|shattered|damaged|leaking", "repaired|mended|patched|restored|intact|sturdy|unbroken|sealed|whole(?!\\s+(?:body|face|figure|weight|length|frame|scene))", K.gi`(?:\s+with|,?\s+(?:now\s+)?(?:featuring|showing|bearing|missing))\s+(?:an?\s+)?(?:[\w-]+,?\s+){0,5}(?:cracks?|tears?|holes?|splits?|gaps?|breaks?|rips?|gash(?:es)?|jagged\s+edges)\b[^,.;]*|\s+with\s+(?:an?\s+)?(?:torn|cracked|broken|ripped|tattered|damaged|snapped|missing)\s+(?:[\w-]+\s+){0,3}(?:skin|surface|panes?|glass|face|side|edges?|legs?|arms?|wheels?|wings?|handles?|lids?|seats?|back|strings?|straps?|corners?|necks?|spokes?|frames?|hinges?|blades?|soles?|heels?|pages?|covers?|roof|mast|oars?|tail|ears?|doors?|windows?|locks?|springs?|chains?|rims?|feet|foot|head|base|spine|bow|keys?|hands?|sails?|planks?|boards?|poles?|sleeves?|pockets?|seams?)\b[^,.;]*|,\s*(?:(?:currently|now|still|completely)\s+)*(?:broken\s+)?in(?:to)?\s+(?:(?:many|several|two|three|small|loose)\s+)*pieces\b|,\s*(?:(?:palm-sized|jagged|sharp|scattered|several|large|small|two|three)\s+)*(?:fragments|shards|pieces|splinters)\b(?=\s*(?:[,.;]|$))`],
];
// "Dede kırık tahta atın bacaklarını geçme ile birleştirip sabitler", sahne "pressing a wooden leg into a slot" diyor (227. deneme): atın adı da tutkal da geçmiyordu, boyanan, üstüne binilen at sonuna kadar
// "the broken wooden horse, ... currently in pieces" kaldı. Olay kırık eşyayı onarıyorsa eşyanın adı aranmaz.
const KIRIK_OLAN = K.u`(?<!\p{L})(?:kır[ıi][kğ](?!ı?nı\s+(?:çek|düşün))|kırılan|kırılmış|yırtı[kğ]|yırtılan|yırtılmış|çatla[kğ]|çatlayan|kopan|kopmuş|kopu[kğ]|deli[kğ]|delinmiş|delinen|sökü[kğ]|sökülen|parçalanan|parçalanmış)\p{L}*`, KIRIGI_ONARIR = K.u`(?<!\p{L})(?:onar|tutkal\p{L}*\s+(?:sür|dök|damlat)|tamir\s+e[dt]|birleştir|yapıştır|yamal|yama|sabitl|dik(?:er|ip|iyor|erek|erken|işlerini)(?!\p{L})|yeni\s+(?:deri|tel|kumaş|cam|ip|parça)\p{L}*\s+(?:\p{L}+\s+)?(?:yay|ger|tak|geç|yerleştir))\p{L}*`;
const ONARIM_SURER = K.u`(?<!\p{L})(?:dik(?:iş|er|ip|iyor|meye|erek)|düğüm|iğne|yapıştır|sabitl|çivi|tutkal|yama(?!lı(?!\p{L}))|bağla(?:r|y|n)|ger(?:er|ip|iyor))`;
const YERINE_OTURUR = K.i`\b(?:press|push|fit|slid|sett?|tap|screw|hammer|pull)(?:e?s|ing|ting)?\b[^.]*\b(?:into|onto|in\s+place|together|new\s+\w+)\b|\bneedle\b`;
const ONARIR = K.u`(?<!\p{L})(?:onar(?!ıl(?:an|mış)|dığı)|tamir\s+e[dt](?!ilen|ilmiş|tiği)|birleştir|yapıştır|yamal(?!ı(?!\p{L}))|yama\s+(?:dik|yap))\p{L}*`, ONARIM_ISI = K.i`\b(?:glue|glues|gluing|adhesive|resin|stitch\w*|sew\w*|patch\w*|tape|tapes|nails?|solder\w*|clamps?|repairs?|mends?|fixes|joins?)\b`;
// "Dede biten ayakkabıyı eliyle silip parlatır", önceki sahnede düğümü sıkıyor (239. deneme): "onardı" diyen olay yok, final "He polishes the broken child shoe" kalıyordu. Biten iş sağlam eşyadır.
const BITEN_IS = K.u`(?<!\p{L})(?:biten|bitmiş|bitirdiği|onarılan|onarılmış|onardığı|dikilen|dikilmiş|diktiği|tamir\s+(?:edilen|edilmiş|ettiği)|yenilenen|yenilenmiş)\s+(?!(?:bir\s+)?(?:gün|gece|akşam|mum|yol|yaz|kış|hafta|yıl|saat|yemek)\p{L}*)\p{L}`;
// "Yontulan parça kutunun boşluğuna tam oturur ve adam kutuyu göğsüne bastırır" (300. deneme): eksik parça yerine oturdu, eşya o anda tamdır; karede "the broken wooden box ... with jagged, missing splintered edges" kalıyordu.
const PARCA_OTURUR = K.u`(?<!\p{L})(?:parça|dilim|kapa[kğ]|bacak|bacağ|diş|taş|tuğla|tahta|kanat|kanad|tel|tekerle[kğ])\p{L}*(?:\s+\p{L}+){0,3}\s+(?:boşlu[kğ]|yerin|yuvas|kırı[kğ]|deli[kğ]|eksi[kğ])\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:otur(?:ur|up|du|arak)|yerleş(?:ir|ip|ti)|geç(?:er|ip|ti))(?!\p{L})`;
const BOSLUGA_GIRER = K.i`\b(?:fits?|slides?|clicks?|slots?|settles?|snaps?|locks?|drops?)\b[^.]*?\b(?:in(?:to)?|to)\s+(?:the\s+|its\s+)?(?:\w+\s+){0,2}?(?:gap|slot|hole|place|void|opening|space|break|hollow)\b`, KIRIK_KENAR = K.gi`\bwith\s+(?:(?:jagged|missing|splintered|broken|rough|sharp|uneven|chipped|cracked),?\s+(?:and\s+)?){1,4}(?:edges?|corners?|sides?|pieces?|parts?|panels?)\b(?:\s+and\s+(?=[a-z]))?`;
export const halDegisen = (p) => {
  const ad = p?.nesne?.ad, tarif = p?.nesne?.tarif, isim = typeof ad === "string" ? ad.match(/([a-z]{3,})\s*$/i)?.[1] : "";
  if (!isim || typeof tarif !== "string" || !dolu(p)) return p;
  return ESYA_HALI.reduce((q, [once, sonra, izi]) => {
    // "a large diamond-shaped kite ..., now featuring a jagged tear on one wing" (262. deneme): hâli sıfat değil ad söyler; yamanan uçurtma son sahnede de yırtık tarifle uçuyordu.
    const hal = `${q.nesne.ad} ${q.nesne.tarif}`.match(new RegExp(`\\b(?:${once})\\b(?!-)`, "i"))?.[0].toLowerCase() || (/repaired/.test(sonra) ? { tear: "torn", rip: "torn", crack: "cracked", split: "split" }[q.nesne.tarif.match(izi)?.join(" ").match(/\b(tear|rip|crack|split)s?\b/i)?.[1].toLowerCase()] : "");
    if (!hal) return q;
    const oldu = new RegExp(`\\b(?:${sonra})(?:,?\\s+[\\w-]+){0,3}?\\s+${isim}\\b|\\b${isim}\\s+(?:(?:is|are|has|have|been|now|finally|slowly|fully|completely|once|looks?|feels?|stands?|sits?|lies|grows?|turns?|becomes?|\\w+ly)\\s+){1,4}(?:${sonra})\\b`, "i"), degil = /\b(?:not|never|no\s+longer|almost|half|nearly|until|tries|trying|to\s+(?:keep|make))\b/i;
    let ilk = q.sahneler.findIndex((x, i) => i && cumleler(x?.prompt).some((c) => oldu.test(c) && !degil.test(c) && !new RegExp(`\\b(?:${once})\\b`, "i").test(c.match(oldu)[0])));
    // "Kemanın çatlak gövdesine tutkal sürüp parçaları birleştirir", sonraki sahnede çalıyor (221. deneme): onarıldığını yalnız olay söylüyor, tarif sonuna kadar çatlak kalıyordu.
    if (ilk < 0 && /repaired/.test(sonra)) {
      const tr = q.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr")), k = tr.findIndex((x, i) => ONARIR.test(x) && new RegExp(`\\b${isim}\\b`, "i").test(String(q.sahneler[i]?.prompt || "")) && ONARIM_ISI.test(String(q.sahneler[i]?.prompt || "")));
      if (k >= 0 && k + 1 < tr.length && !tr.slice(k + 1).some((x) => ONARIR.test(x) || /(?<!\p{L})(?:kırık|yırtık|çatla|kop|bozuk|yeniden kırıl)/u.test(x))) ilk = k + 1;
      if (ilk < 0) {
        let n = tr.findLastIndex((x, i) => KIRIK_OLAN.test(x) && KIRIGI_ONARIR.test(x) && (ONARIM_ISI.test(String(q.sahneler[i]?.prompt || "")) || YERINE_OTURUR.test(String(q.sahneler[i]?.prompt || ""))));
        while (n >= 0 && n + 2 < tr.length && ONARIM_SURER.test(tr[n + 1])) n++; // "İplik tam düğüm atılacakken kopar" (41. deneme): iş daha bitmemiştir
        const b = tr.findIndex((x, i) => i && BITEN_IS.test(x) && ONARIM_SURER.test(tr[i - 1]) && new RegExp(`\\b${isim}\\b`, "i").test(String(q.sahneler[i]?.prompt || "")));
        if (b > 0) n = Math.max(n, b - 1);
        if (n >= 0 && n + 1 < tr.length && !tr.slice(n + 1).some((x) => ONARIR.test(x) || KIRIK_OLAN.test(x) || /(?<!\p{L})(?:kop|kırıl|yırtıl|çatla|parçalan)/u.test(x))) ilk = n + 1;
      }
    }
    if (ilk < 0 && /repaired/.test(sonra)) {
      const k = q.sahneler.findLastIndex((x, i) => i && PARCA_OTURUR.test(String(x?.olay || "").toLocaleLowerCase("tr")) && BOSLUGA_GIRER.test(String(x?.prompt || "")) && new RegExp(`\\b${isim}\\b`, "i").test(x.prompt));
      if (k > 0 && !q.sahneler.slice(k + 1).some((x) => KIRIK_OLAN.test(String(x?.olay || "").toLocaleLowerCase("tr")) || /(?<!\p{L})(?:kop|kırıl|dağıl|düşüp)/u.test(String(x?.olay || "").toLocaleLowerCase("tr")))) ilk = k;
    }
    if (ilk < 0) return q;
    const sil = (x) => x.replace(new RegExp(`(^|,?\\s+)(?:${once})\\s+(?=(?:[\\w-]+\\s+){0,3}?${isim}\\b)`, "gi"), (_, b) => (b ? " " : "")), duz = (x) => x.replace(/\b([Aa])n?\s+(?=([a-z]))/g, (_, a, h) => `${a}${/[aeio]/.test(h) ? "n" : ""} `).replace(/\s+,/g, ",").replace(/,(?:\s*,)+/g, ",").replace(/,\s*$/, "").replace(/\s{2,}/g, " ").trim();
    const anan = new RegExp(`\\b(the|his|her)\\s+((?:[\\w-]+\\s+){0,2}?${isim})\\b(?!['’-])`, "i");
    return yatanKirik({ ...q, nesne: { ...q.nesne, ad: duz(sil(q.nesne.ad)), tarif: duz(sil((/repaired/.test(sonra) ? q.nesne.tarif.replace(KIRIK_KENAR, (x) => (/\sand\s+$/.test(x) ? "with " : "")) : q.nesne.tarif).replace(izi, ""))) }, sahneler: q.sahneler.map((x, i) => (typeof x?.prompt !== "string" ? x : { ...x, prompt: i >= ilk ? sil(x.prompt) : new RegExp(`\\b(?:${once})\\b`, "i").test(x.prompt) ? x.prompt : x.prompt.replace(anan, `$1 ${hal} $2`) })) }, `${hal} ${duz(sil(q.nesne.ad)).replace(/^(?:the|an?)\s+/i, "")}`, isim, ilk);
  }, p);
};
// "Sabahın ilk ışıklarıyla torun ... üzerine oturur", dünya her sahnede "Nighttime, pitch black outside the windows" (227, 34. denemeler): bütün film tek ışıktadır, gece başlayıp sabah biten işte o ışık
// gün doğmadan önceki derin mavidir: lamba da yakışır, sabah da. Yıldızın, ayın göründüğü filme dokunulmaz.
const SABAH_BITER = K.u`(?<!\p{L})(?:sabah(?:ın|a\s+karşı|leyin)?(?:\s+ilk)?\s+(?:ışı|güneş|ol(?:unca|duğunda)|gün|uyan)|(?:güneş|gün|şafak)\s+(?:doğ|ağar|sök))`, GECE_GOGU = K.u`(?<!\p{L})(?:yıldız|mehtap|dolunay|ay\s+ışığ|ayın|gece\s+yarısı)`;
const GECE_SOZU = K.i`\b(?:(?:late|deep|dark|quiet|silent|cold|still|calm)\s+)*(?:night(?:-?time)?|midnight)\b(?!-)`;
export const gecedenSabaha = (p) => {
  if (!dolu(p) || typeof p.dunya !== "string" || !/\b(?:night|midnight|nighttime|night-time)\b/i.test(p.dunya)) return p;
  const olaylar = p.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr"));
  if (!SABAH_BITER.test(olaylar.at(-1)) || SABAH_BITER.test(olaylar[0]) || olaylar.some((x) => GECE_GOGU.test(x)) || /\b(?:stars|starry|starlit|milky\s+way|full\s+moon|crescent)\b/i.test(p.dunya)) return p;
  // "Night market", "night lamp" (denetim, #991) bir adın parçasıdır, olduğu gibi kalır; "cool night air" yalnız geceyi bırakır. Tanınmayan kullanımda dünyaya dokunulmaz.
  const buyut = (x, y) => (/^[A-Z]/.test(x) ? y[0].toUpperCase() + y.slice(1) : y), durur = "(?=\\s*(?:[,.;]|$)|\\s+(?:outside|beyond|with|and|while|as|in|inside|under|through|visible|over|around|behind)\\b)";
  const dunya = p.dunya.replace(/\b(?:dark\s+|black\s+)?night\s+sky\b/gi, (x) => buyut(x, "deep blue sky")).replace(/\bnight\s+(?=(?:air|breeze|wind|mist|fog|rain|snow|chill|cold|silence|atmosphere|street|streets|city|traffic|sea|forest)\b)/gi, "")
    .replace(new RegExp(`\\b(?:(?:late|deep)\\s+)?(?:at|in|on|during|under)\\s+(?:(?:an?|the)\\s+)?(?:(?:middle|dead)\\s+of\\s+(?:the\\s+)?)?${GECE_SOZU.source}${durur}`, "gi"), (x) => buyut(x, "just before sunrise"))
    .replace(new RegExp(`(^|[.;,]\\s+|\\bis\\s+)(${GECE_SOZU.source})${durur}`, "gi"), (_, b, x) => b + buyut(x, "just before sunrise"))
    .replace(/\bpitch[- ]?(?:black|dark)(?:ness)?(?=\s+(?:sky|outside|beyond|visible|through|behind))/gi, "deep blue light").replace(/\bdeep\s+blue\s+light\s+sky\b/gi, "deep blue sky").replace(/\b(?:dark|black)(?=\s+(?:outside|beyond)\b)/gi, "deep blue light")
    .replace(/\bmoonlight\b/gi, (x) => buyut(x, "light")).replace(/\bmoonlit\b/gi, "dim");
  return dunya === p.dunya || /\b(?:night|midnight|nighttime|moon)\b(?!-|\s+(?:market|bazaar|lamps?|lights?|bus|train|ferry|shift|watch\w*|guards?|club|nurse|school|owls?|stand|table|shirt|gown|cream)\b)/i.test(dunya) ? p : { ...p, dunya };
};
// "The broken wooden horse lies on the left" dünyada, at ise tezgâhta onarılıyor, sonra boyanıyor (227. deneme): her karede ikinci, kırık bir at yatıyordu. Yatan eşya dünyadan çıkar, onarılana dek kişinin önünde durur.
const yatanKirik = (p, adi, isim, ilk) => {
  const yatan = typeof p.dunya === "string" && p.dunya.match(new RegExp(`(?:^|[;.,]\\s*)(?:the|an?)\\s+(?:[\\w-]+\\s+){0,4}?${isim}\\s+(?:lies|sits|stands|rests)\\s+(on|in|at|to|near|beside)\\s+[^.;,]+`, "i"));
  if (!yatan) return p;
  const kalan = p.dunya.replace(yatan[0], yatan[0].startsWith(".") ? "." : "").replace(/^[\s;.,]+/, "").replace(/([.;])\s*[.,;]\s*/g, "$1 ").replace(/(^|[.]\s+)([a-z])/g, (_, b, h) => b + h.toUpperCase()).trim();
  if (kalan.length < 20) return p;
  return { ...p, dunya: kalan, sahneler: p.sahneler.map((x, i) => {
    if (i >= ilk || typeof x?.prompt !== "string" || new RegExp(`\\b${isim}\\b`, "i").test(x.prompt)) return x;
    const c = cumleler(x.prompt), masa = x.prompt.match(/\b(?:workbench|table|desk|bench|counter)\b/i)?.[0].toLowerCase(), onu = /\b(?:She|Her|her)\b/.test(x.prompt) ? "her" : "him";
    return { ...x, prompt: [c[0], `The ${adi} ${masa ? `lies on the ${masa}` : "is"} right in front of ${onu}.`, ...c.slice(1)].join(" ") };
  }) };
};
// "a palm-sized, hand-carved wooden horse", finalde çocuk üstüne biniyor; dünya "The broken wooden horse lies on the workbench", tarif "a missing hind leg" derken at onarılmış (212. deneme, "aşk"):
// üstüne binilen eşya avuç içi kadar olmaz; onarılan eşya sonda ne tezgâhta kırık yatar ne parçası eksiktir.
const BINER = "(?:rid(?:es?|ing)|(?:sits?|sitting)\\s+astride|astride|(?:rocks?|rocking|swings?|swinging)\\s+on|climbs?\\s+(?:on|onto))", AVUC_BOYU = K.gi`\b(?:palm|hand|pocket|thumb|finger|fist)-(?:sized?|length|high),?\s+`;
export const binilenEsya = (p) => {
  const isim = String(p?.nesne?.ad || "").match(/([a-z]{3,})\s*$/i)?.[1], tarif = p?.nesne?.tarif;
  if (!isim || typeof tarif !== "string" || !dolu(p) || tarif.search(AVUC_BOYU) < 0 || /\bfor\s+(?:a|the)\s+(?:mouse|doll|toy)\b/i.test(tarif)) return p;
  const biner = new RegExp(`\\b(?:boy|girl|child|son|daughter|brother|sister|man|woman|he|she|they)\\s+(?:\\w+\\s+){0,2}?${BINER}\\s+(?:the|his|her|their|an?)\\s+(?:[\\w-]+\\s+){0,3}?${isim}\\b`, "i");
  const binen = p.sahneler.map((x) => String(x?.prompt || "").match(biner)?.[0]).find(Boolean);
  if (!binen) return p;
  const y = tarif.replace(AVUC_BOYU, "").replace(/^an?\s+(?=([a-z]))/i, (_, h) => (/^(?:boy|girl|child|son|daughter|brother|sister)/i.test(binen) ? "a child-sized, " : /[aeiou]/i.test(h) ? "an " : "a "));
  return { ...p, nesne: { ...p.nesne, tarif: `${y.replace(/[.;,\s]+$/, "")}, large enough to sit on` } };
};
const KIRIK_HAL = "(?:broken|cracked|torn|ripped|snapped|split|shattered|damaged|unfinished)", SAGLAM_HAL = "(?:new|sturdy|complete|whole|repaired|restored|mended|fixed|finished|intact)", EKSIK_PARCA = K.i`,?\s*(?:(?:with|and)\s+)?(?:an?|one|its)\s+(?:missing|broken|snapped)\s+((?:[a-z]+\s+)?(?:leg|wheel|arm|ear|wing|handle|string|sail|mast|tail|button|spoke|rung|foot|head))\b`;
export const sonundaSaglam = (p) => {
  const ad = String(p?.nesne?.ad || ""), isim = ad.match(/([a-z]{3,})\s*$/i)?.[1], tarif = String(p?.nesne?.tarif || "");
  if (!isim || !dolu(p) || typeof p.dunya !== "string") return p;
  const oldu = new RegExp(`\\b${isim}\\b[^.]*?\\b(?:with\\s+(?:its\\s+)?(?:\\w+,?\\s+)?|(?:is|are|looks?|stands?|feels?)\\s+(?:now\\s+|finally\\s+|once\\s+)?)${SAGLAM_HAL}\\b|\\b${SAGLAM_HAL.replace("new|", "")}\\s+(?:[\\w-]+\\s+){0,2}?${isim}\\b`, "i"), ilk = p.sahneler.findIndex((x, i) => i && cumleler(x?.prompt).some((c) => oldu.test(c) && !/\b(?:not|never|almost|nearly|half|until|tries|trying|to\s+make)\b/i.test(c)));
  if (ilk < 0) return p;
  const yatan = p.dunya.match(new RegExp(`(?:^|[;.,]\\s*)(?:the|an?)\\s+(${KIRIK_HAL}\\s+(?:[\\w-]+\\s+){0,3}?${isim})\\s+((?:lies|sits|stands|rests)\\s+on\\s+[^.;,]+)`, "i")), parca = tarif.match(EKSIK_PARCA);
  if (!yatan && !parca) return p;
  const dunya = yatan ? p.dunya.replace(yatan[0], "").replace(/^[\s;.,]+/, "").replace(/^([a-z])/, (h) => h.toUpperCase()) : p.dunya, anan = new RegExp(`\\b${isim}\\b`, "i");
  return { ...p, dunya, ...(parca ? { nesne: { ...p.nesne, tarif: tarif.replace(EKSIK_PARCA, "").replace(/\s+,/g, ",").trim() } } : {}), sahneler: p.sahneler.map((x, i) => {
    if (i >= ilk || typeof x?.prompt !== "string") return x;
    const c = cumleler(x.prompt), k = c.findIndex((z) => KAMERALI.test(z)), var_ = c.some((z) => anan.test(z));
    const ek = !var_ && yatan ? `The ${yatan[1]} ${yatan[2]}${parca ? `, its ${parca[1]} missing` : ""}.` : var_ && parca && !/\bmissing\b/i.test(x.prompt) ? `The ${parca[1]} of the ${isim} is missing.` : "";
    if (!ek) return x;
    c.splice(k < 1 ? c.length : k, 0, ek);
    return { ...x, prompt: c.join(" ") };
  }) };
};
// Konu "büyük bir ateş yakıp kayığa yol gösterir", ateş ilk iki sahnede yanıyor, son sahnede hiç anılmıyor (107. deneme): kıyıdaki ateş son karede yok olur.
// Başka yerde geçen, ateşin söndüğünü söyleyen ve yalnız yüzü gösteren sahneye dokunulmaz.
const ATES_YAKAR = K.u`(?<!\p{L})ateş(?:i|ini|ler|leri)?\s+(?:\p{L}+\s+)?yak(?:ar|ıp|arak|ıyor|tı)`;
const ATES_SONDU = K.i`\b(?:extinguish\w*|put\s+out|douse[sd]?|smother\w*|burn(?:s|ed|t)?\s+out|goes\s+out|dies?\s+(?:out|down)|ash(?:es)?)\b`;
// Ateşten uzaklaşan, suya giren, yola çıkan kahramanın yanında ateş yanmaz.
const ATESTEN_GIDEN = K.i`\b(?:walk|run|climb|rid|swim|row|wad|sprint|hurr|march|trudg|crawl|sail|div|leav|driv|dash|rac|trot|stumbl)(?:s|es|ies|ing|ning|ming|e|e?s)\b`;
export const surenAtes = (p, konu = "") => {
  if (!dolu(p) || !ATES_YAKAR.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const yanar = (m) => /\b(?:bon|camp)?fires?\b(?!\s*(?:flies|fly|arm|works?|place|side))|\bflames?\b/i.test(m), ilk = p.sahneler.findIndex((x) => yanar(String(x?.prompt || "")));
  if (ilk < 0 || p.sahneler.some((x) => ATES_SONDU.test(String(x?.prompt || "")))) return p;
  const onu = /\b(?:woman|girl)\b/i.test(String(p.karakter || "").slice(0, 80)) ? "her" : /\b(?:man|boy)\b/i.test(String(p.karakter || "").slice(0, 80)) ? "him" : "";
  return !onu ? p : her(p, (m, i, x) => {
    if (i <= ilk || x.yer || yanar(m) || /\bclose-?up\b/i.test(m) || ATESTEN_GIDEN.test(cumleler(m)[0] || "")) return m;
    const c = cumleler(m); // ikinci cümle olur: sona yazılınca uzun sahnede sözcük sınırı onu düşürüyordu (107. deneme)
    return [c[0], `The same fire still burns on the ground near ${onu}.`, ...c.slice(1)].join(" ");
  });
};
// Konu "devrilmiş ağacı eşeğe bağladığı halatla çeker", prompt "The rope pulls taut between his hands and the donkey's chest harness" (113. deneme): halat ağaca hiç bağlı değil,
// adam eşeği çekiyor, ağaç kendiliğinden kayıyor. Halatın yüke bağlı olduğunu söylemeyen çekme sahnesine tek cümle girer; yük hangi yandaysa oraya doğru çekilmez.
const BAGLAYIP_CEKEN = K.u`(?<!\p{L})(?:eşeğ|at(?:a|ı|ın)|katır|öküz|deve|manda)\p{L}*\s+(?:bağla|koş)\p{L}*\s+(?:(?:kalın|uzun|sağlam)\s+)?(?:halat|ip|zincir|urgan)(?!\p{L}*\s+(?:çöz|kes))`;
const CEKEN_HAYVAN = K.i`\b(donkey|horse|mule|ox|camel|buffalo)\b`, CEKILEN_YUK = K.i`\bthe\s+((?:(?:fallen|massive|heavy|huge|giant|toppled|large|enormous|thick|great)\s+){0,2}(?:tree(?:\s+trunk)?|trunk|log|beam|boulder))\b(?!['’-])`;
const YUKE_BAGLI = K.i`\b(?:rope|chain)\b[^.]*\b(?:tree|trunk|log|beam|boulder)\b|\b(?:tree|trunk|log|beam|boulder)\b[^.]*\b(?:rope|chain)\b`, HALAT_GEVSEK = K.i`\b(?:slack|loose|unti(?:e|ed|es)|undone|coiled|drops?|dropped|snaps?\s+(?:in|apart))\b`;
const ARADA_GERGIN = K.i`\b(?:rope|chain)\b[^.]*\bbetween\s+(?:his|her|their)\b[^.]*\bhands?\s+and\s+the\s+(?:donkey|horse|mule|ox|camel|buffalo)\b`;
export const cekenHayvan = (p, konu = "") => {
  if (!dolu(p) || !BAGLAYIP_CEKEN.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const yani = String(p.dunya || "").match(/\b(?:tree|trunk|log|beam|boulder)\s+(?:lies|stands|sits|rests)\s+(?:on|at|to)\s+the\s+(left|right)\b/i)?.[1]?.toLowerCase(), oteki = yani === "left" ? "right" : "left";
  return her(p, (m) => {
    const hayvan = m.match(CEKEN_HAYVAN)?.[1].toLowerCase(), yuk = m.match(CEKILEN_YUK)?.[1].toLowerCase(), halat = m.match(/\b(rope|chain)\b/i)?.[1].toLowerCase();
    if (!hayvan || !yuk || !halat || HALAT_GEVSEK.test(m) || !/\b(?:haul|pull|drag|tug|strain)\w*/i.test(m)) return m; // yüzün çekimi sonra genişler: hayvanla yük yüze sığmaz
    const c = cumleler(yani ? m.replace(new RegExp(`(\\b(?:haul|pull|drag|tug)(?:s|ing)?\\b[^.]*?\\b(?:toward|to)\\s+the\\s+)${yani}\\b`, "i"), `$1${oteki}`) : m), k = c.findIndex((x) => ARADA_GERGIN.test(x));
    if (c.some((x, i) => i !== k && YUKE_BAGLI.test(x))) return c.join(" ");
    const soz = `The ${halat} runs tight from the ${hayvan}'s chest harness back to the ${yuk} behind it.`;
    return (k < 0 ? [c[0], soz, ...c.slice(1)] : c.map((x, i) => (i === k ? soz : x))).join(" ");
  });
};
// "He rushes toward the small wooden hut. The donkey walks calmly beside him" (113. deneme): biri koşarken yanındaki yürüyerek yetişemez, hayvan da koşar.
const KOSUYOR = K.i`^(?:he|she|the\s+(?:[\w-]+\s+){0,2}?[\w-]+)\s+(?:quickly\s+)?(?:rushes|runs|sprints|dashes|races|bolts)\b(?!\s+(?:his|her|a|one|through\s+(?:his|her))\b)`;
const YANINDA_YURUYEN = K.i`\b(the\s+(?:[\w-]+\s+)?(donkey|horse|mule|camel|goat|dog|puppy|wolf|cat|calf|lamb|sheep|pony|ox|cow))\s+walks(?:\s+(?:calmly|slowly|quietly|steadily|gently|patiently))?(?=\s+(?:right\s+|close\s+)?(?:beside|next\s+to|behind|alongside|after)\s+(?:him|her|them)\b)`;
export const kosanaYetisen = (p) => her(p, (m) => (cumleler(m).some((c) => KOSUYOR.test(c)) ? m.replace(YANINDA_YURUYEN, (_, ad, tur) => `${ad} ${/^(?:donkey|horse|mule|camel|pony|goat|sheep|lamb|calf|ox|cow)$/i.test(tur) ? "trots" : "runs"}`) : m));
// Olay "değneğini yana uzatarak koyunları yönlendirir", prompt "The shepherd's staff lies near her hand" (116. deneme): kullanılan alet yanında yatmaz, elindedir. Olay aleti kullandığını söylemiyorsa dokunulmaz.
const ELDE_KULLANAN = K.u`(?<!\p{L})\p{L}+(?:[ıiuü]n[ıiuü]|[ıiuü]yl[ae]|yl[ae])\s+(?:(?:yana|öne|havaya|yukarı|ileri|sıkıca|iki\s+eliyle)\s+)*(?:uzat|salla|tut|kaldır|savur|kavra|sık|yönlendir|sür|it|kaz|kürü|vur)\p{L}*`;
const YANINDA_YATAN = K.i`\b(?:lies|rests|sits)\s+(?:right\s+)?(?:near|beside|by|next\s+to|close\s+to|within\s+reach\s+of)\s+(his|her)\s+hands?\b`;
export const eldeKullanilan = (p) => {
  const ad = typeof p?.nesne?.ad === "string" ? p.nesne.ad.match(/([a-z]{3,})\s*$/i)?.[1] : "";
  if (!ad || !dolu(p)) return p;
  return her(p, (m, i, x) => (!ELDE_KULLANAN.test(String(x.olay || "").toLocaleLowerCase("tr")) ? m : cumleler(m).map((c) => (new RegExp(`^(?:the|his|her)\\b[^,]*\\b${ad}\\b`, "i").test(c) ? c.replace(YANINDA_YATAN, "is held firmly in $1 hand") : c)).join(" ")));
};
// Konu "sürüyü ağıla sokar", koyunlar yalnız ilk sahnede var (116. deneme): sürü bir sahneden ötekine yok olmaz, son karede ağılın içindedir. Aranan, kaçan, çalınan sürüye karışılmaz.
const SURU_ISI = K.u`(?<!\p{L})(?:sürü(?:yü|sünü|süyle|yle)|koyun(?:ları|larını|larıyla)|keçi(?:leri|lerini|leriyle)|kuzu(?:ları|larını|larıyla))(?!\p{L})`, SURU_YOK = K.u`(?<!\p{L})(?:kayıp|kaybol|kaçan|kaçır|çalın|ara(?:r|yan|ma|yıp)|kurt(?!ar)|tak(?:lit|as))`;
const SURU_SOZU = K.i`\b(sheep|goats|lambs|flock|herd)\b`;
export const kalanSuru = (p, konu = "") => {
  const k = String(konu).toLocaleLowerCase("tr");
  if (!dolu(p) || !SURU_ISI.test(k) || SURU_YOK.test(k)) return p;
  const metinler = p.sahneler.map((x) => String(x?.prompt || "")), ad = metinler[0].match(/\b(sheep|goats|lambs)\b/i)?.[1].toLowerCase(), agil = /(?<!\p{L})(?:ağıl|ahır)\p{L}*\s+(?:sok|götür|indir|topla|al|sür)/u.test(k);
  if (!ad) return p;
  return her(p, (m, i, x) => {
    if (!i || x.yer || SURU_SOZU.test(m) || /\bclose-?up\b/i.test(m)) return m;
    const c = cumleler(m), n = c.findLastIndex((y) => /\bshot\b/i.test(y)), son = agil && i === metinler.length - 1;
    return [...c.slice(0, n < 1 ? c.length : n), son ? `The ${ad} now stand close together inside the pen behind them.` : `The ${ad} move together in the background.`, ...(n < 1 ? [] : c.slice(n))].join(" ");
  });
};
// "A middle-aged woman ... tan canvas trousers, no shoes" (100 ve 117. denemeler): yazar ayakkabı bulamayınca yanındakini taş sokakta, ateşin başında yalın ayak bırakıyor. Suda, kumda, çamurda ve konu öyle diyorsa kalır.
const YALIN_AYAK = K.i`(,\s*(?:and\s+)?|\s+and\s+)(?:barefoot(?:ed)?|(?:with\s+)?(?:no|without)\s+shoes|without\s+shoes|shoeless|(?:with\s+)?bare\s+feet)(?=\s*(?:[.,;]|$))`;
const AYAGI_ACIK_TR = K.u`(?<!\p{L})(?:çıplak\s+aya|yalın\s*aya|paça|çamur|kum(?:sal|da|a|un)|deniz|nehir|nehr|ırma[kğ]|dere|göl(?!ge)|plaj|sahil|kıyı|sel(?!a|v)|su(?:yu|ya|da|dan|lar)|yüz(?:er|üyor|me)|uyu|yata[kğ]|üzüm|ada(?!m)|jimnast|bale|dans)`, AYAGI_ACIK = K.i`\b(?:beach|shore|sand\w*|river|sea|ocean|lake|stream|pond|water\w*|flood\w*|mud\w*|bed|bedroom|swamp|island|jungle|dojo|temple)\b`;
export const ayakkabili = (p, konu = "") => {
  if (!dolu(p) || AYAGI_ACIK.test(String(p.dunya || "")) || AYAGI_ACIK_TR.test(`${konu} ${p.sahneler.map((x) => x?.olay || "").join(" ")}`.toLocaleLowerCase("tr"))) return p;
  const giy = (x) => (typeof x === "string" ? x.replace(YALIN_AYAK, "$1plain leather shoes") : x), kisi = (y) => (typeof y?.tarif === "string" && /\b(?:man|woman|boy|girl|child)\b/i.test(y.tarif) && /\bwear/i.test(y.tarif) ? { ...y, tarif: giy(y.tarif) } : y);
  return { ...p, ikinci: kisi(p.ikinci), ucuncu: kisi(p.ucuncu) };
};
// "Dereye yassı taşları dizer" (118. deneme): prompt çocuğu "waist-deep in the water" yazdı, bacakları saklandı; taşlar o derinlikte görünmez. Basamak taşı dizilen dere sığdır.
const SIG_DERE = K.u`^(?!.*(?:kıyı|kenar|üst üste|kule|duvar|yanın)).*?(?<!\p{L})(?:dere(?!c)|çay(?=(?:a|da)\s)|ırma[kğ]|nehir|nehr)\p{L}*\s+(?:\p{L}+\s+){0,4}?taş(?:lar\p{L}*|ı)?\s+(?:\p{L}+\s+){0,3}?(?:diz|sırala|döş|yerleştir)`;
const DERIN_SOZ = K.gi`\b(w)?(?:aist|chest|neck|knee|thigh)-deep\b`, DERIN_CUMLE = K.gi`\b(The\s+)(?:[\w-]+\s+)?water\s+(?:stays|remains|is|rises|reaches|swirls|flows)\s+(?:around|at|to|up\s+to)?\s*(his|her|the\s+(?:boy|girl|man|woman|apprentice|child)['’]s)\s+(?:waist|chest|thighs?|knees?|neck|hips?)(?:\s+and\s+hides\s+(?:his|her)\s+(?:legs|body))?`, SUDAKI_BEL = K.gi`\b(around|over|against)\s+(his|her)\s+(?:submerged\s+)?(?:waist|chest|thighs)\b`;
export const sigDere = (p, konu = "") => {
  if (!dolu(p) || !SIG_DERE.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const sig = (m) => m.replace(DERIN_SOZ, (x) => (/^[A-Z]/.test(x) ? "Shin-deep" : "shin-deep")).replace(DERIN_CUMLE, (_, the, kim) => `${the}shallow water runs around ${kim} shins`);
  return { ...her(p, (m) => cumleler(sig(m)).map((c) => (/\b(?:water|current|stream|river|bubbles)\b/i.test(c) ? c.replace(SUDAKI_BEL, "$1 $2 shins") : c)).join(" ")), dunya: typeof p.dunya === "string" ? sig(p.dunya).replace(/\b([Tt])he\s+river\b/g, "$1he shallow stream") : p.dunya };
};
// "His daughter slides down the railing", dünyada merdiven solda, korkuluk yok: kız duvara asılı çizildi, ikinci bir beden eşeğin boynunda çıktı (denetim, 251. tur; 330 filmin 10'u). Tutunulan ya da üstünde durulan sabit şey dünyada da yazılı olur.
const TUTULAN = K.gi`\b(?:slid\w*\s+down|climb\w*(?:\s+(?:up|down|onto|over))?|grip\w*|cling\w*\s+to|hang\w*\s+from|hold\w*\s+onto|lean\w*\s+(?:on|against|over)|(?:sit|stand|perch|balanc|crouch|kneel)\w*\s+(?:on|atop))\s+(?:the|an?)\s+((?:(?!of\b|and\b)[\w-]+\s+){0,3}?)(railing|banister|handrail|ladder|ledge|scaffold(?:ing)?|stairs|staircase)\b`;
const YAPI_SIFATI = K.gi`\b(?:wooden|iron|metal|steel|stone|marble|brass|rope|spiral|white|black|green|rusty|old|narrow|steep|low|tall)\b`, TUTULAN_SOYU = { railing: /\b(?:railings?|banisters?|handrails?|rails?|parapet)\b/i, ladder: /\bladders?\b/i, ledge: /\b(?:ledges?|sills?|windowsills?|parapet)\b/i, scaffold: /\bscaffold/i, stairs: /\b(?:stairs?|staircase|stairway|steps)\b/i };
export const tutulanYer = (p) => {
  const s = Array.isArray(p?.sahneler) ? p.sahneler : [], d = typeof p?.dunya === "string" ? p.dunya.trim() : "";
  if (d.length < 20 || !s.length) return p;
  const ek = new Map();
  for (const x of s) {
    if (x?.yer || typeof x?.prompt !== "string") continue;
    for (const [, sifat, ad] of x.prompt.matchAll(TUTULAN)) {
      const tur = /rail|banister/i.test(ad) ? "railing" : /^stair/i.test(ad) ? "stairs" : /^scaff/i.test(ad) ? "scaffold" : ad.toLowerCase();
      if (ek.has(tur) || TUTULAN_SOYU[tur].test(`${d} ${p.nesne?.ad || ""}`)) continue;
      const nasil = [...new Set((sifat.match(YAPI_SIFATI) || []).map((z) => z.toLowerCase()))].join(" "), bir = (ne) => { const z = `${nasil ? `${nasil} ` : ""}${ne}`; return `${/^[aeiou]/.test(z) ? "An" : "A"} ${z}`; }, ic = /\b(?:interior|inside|room|hall)\b/i.test(d);
      const gemi = /\b(?:ship|boat|deck|ferry)\b/i.test(d), merdiven = /\b(?:stairs?|staircase|steps)\b/i.test(d);
      ek.set(tur, tur === "railing" ? `${bir("railing")} runs along the ${merdiven ? "stairs" : gemi ? "edge of the deck" : "edge"}.` : tur === "ladder" ? (/rope/.test(nasil) ? `${bir("ladder")} hangs straight down along the wall.` : `${bir("ladder")} leans against the wall, its feet on the ground.`) : tur === "ledge" ? `${bir("ledge")} runs along the wall${ic ? " below the window" : ""}.`
        : tur === "scaffold" ? `${`${nasil} scaffolding`.trim().replace(/^[a-z]/, (z) => z.toUpperCase())} stands firmly against the ${/\bcliff/i.test(d) ? "cliff" : "wall"}.` : `${bir("staircase")} rises along the back wall.`);
    }
  }
  return ek.size ? { ...p, dunya: `${d.replace(/([^.!?])$/, "$1.")} ${[...ek.values()].join(" ")}` } : p;
};
// "Şiddetli yağmur taş yolu dereye çevirirken" denen sahnede adam "Waist-deep in the rushing water of the transformed path", yanında yedi yaşındaki kardeşi (375. deneme): yola inen yağmur baldıra gelir, bele değil.
const DEREYE_DONEN = K.u`(?<!\p{L})(?:yol|patika|sokak|sokağ|cadde|merdiven)\p{L}*\s+(?:\p{L}+\s+){0,3}?(?:dereye|nehre|ırmağa|çaya)\s+(?:\p{L}+\s+)?(?:çevir|dön)`;
export const yoldakiSu = (p) => her(p, (m, i, x) => (!DEREYE_DONEN.test(String(x?.olay || "").toLocaleLowerCase("tr")) ? m : cumleler(m.replace(DERIN_SOZ, (z) => (/^[A-Z]/.test(z) ? "Shin-deep" : "shin-deep")).replace(DERIN_CUMLE, (_, the, kim) => `${the}shallow water runs around ${kim} shins`)).map((c) => (/\b(?:water|current|stream)\b/i.test(c) ? c.replace(SUDAKI_BEL, "$1 $2 shins") : c)).join(" ")));
// "She pushes the sheep from right to left": sürü itilmez, sürülür.
const SURU_ITEN = K.gi`\b(he|she)\s+(?:pushes|shoves|pulls|hauls)\s+(?=the\s+(?:(?:whole|entire|frightened|restless)\s+)?(?:sheep|flock|herd|goats)\b(?!['’-]|\s+(?:pen|gate|fold|dog|skin|barn|bell))(?![^.;,]*\b(?:out\s+of|free|upright|onto|off|up\s+(?:from|out)|by\s+(?:the|its|a)\s+(?:[\w-]+\s+)?(?:horns?|legs?|neck|wool|fleece|collar|rope|scruff)|closer?\s+to|against)\b))`;
export const suruSuren = (p) => her(p, (m) => m.replace(SURU_ITEN, "$1 herds "));
// "The little brother stands by the open door, a small trembling hand visible in the shadow": bütün bedeniyle görünen kişinin bir de ayrı eli karanlıkta asılı durur. Yan cümle düşer.
const ASILI_EL = K.gi`,\s+(?:with\s+)?(?:a|one)\s+(?:(?:small|tiny|little|trembling|shaking|pale|bony|frail|wrinkled),?\s+){1,3}hand\s+(?:is\s+)?(?:just\s+|barely\s+)?visible\b[^,.]*(?=[,.])`;
// "The little boy's small, trembling fingers are visible in the corner" (140. deneme): kişi zaten sahnedeyse köşede bir de sahipsiz el belirir.
const KOSEDEKI_EL = K.i`^the\s+((?:[\w-]+\s+){0,3}?[a-z]+)['’]s\s+(?:[\w-]+,?\s+){0,3}?(?:fingers?|fingertips?|hands?)\s+(?:is|are|remains?)\s+(?:just\s+|barely\s+|clearly\s+)?(?:visible|seen)\s+(?:in|at|near)\s+the\s+(?:[\w-]+\s+)?(?:corner|edge|shadows?|background|foreground)\b[^.]*\.?$`;
export const asiliEl = (p) => her(p, (m) => {
  const c = cumleler(m.replace(ASILI_EL, "")), kalan = c.filter((x, k) => { const kim = x.match(KOSEDEKI_EL)?.[1].split(/\s+/).at(-1); return !kim || !c.some((y, n) => n !== k && new RegExp(`\\b${kim}\\b`, "i").test(y)); });
  return kalan.length === c.length ? m.replace(ASILI_EL, "") : kalan.join(" ");
});
// Dünya "The well lies on the left" derken sahne "The dark well opening remains in the center of the frame" diyor (123. deneme): kuyu ya yer değiştirir ya iki kuyu olur.
// Yeri dünyada yazan eşyayı ortaya koyan cümle düşer; eşya o sahnede başka cümlede geçmiyorsa durur.
const YERI_YAZAN = K.gi`\bthe\s+(?:[\w-]+\s+){0,4}?([a-z]+)\s+(?:lies|stands|sits|rests|is)\s+on\s+the\s+(?:left|right)\b`, ORTADA_DURAN = K.i`^the\s+(?:[\w-]+\s+){0,3}?([a-z]+)(?:\s+(?:opening|entrance|mouth))?\s+(?:now\s+)?(?:sits|lies|stands|remains|rests|is)\s+(?:\w+ly\s+)?(?:in\s+the\s+(?:\w+\s+)?(?:cent(?:er|re)|middle|corner)|cent(?:er|re)|central(?:ly)?)(?:\s+of\s+the\s+(?:frame|shot|image|scene))?(?:,\s+[^.;]*)?\.?$`;
// "The workbench is central, the boy is beside him" (140), "The workbench sits in the foreground, he is in the center" (34. deneme): yeri dünyada yazan tezgâhın maddesi düşer, kişinin nerede durduğu kalır.
const ORTADA_MADDE = K.i`^the\s+(?:[\w-]+\s+){0,3}?([a-z]+)\s+(?:now\s+)?(?:sits|lies|stands|remains|rests|is)\s+(?:central|in\s+the\s+(?:cent(?:er|re)|middle|foreground))\s*,\s+(?:and\s+)?(?=(?:he|she|(?:the|his|her)\s+[^.]*?)\s*\b(?:is|are|stands?|sits?|lies|kneels|waits|looms?|rises?|rising|watches)\b)`;
export const ikiYerde = (p) => {
  if (!dolu(p) || typeof p.dunya !== "string") return p;
  const yerli = new Set([...p.dunya.matchAll(YERI_YAZAN)].map((m) => m[1].toLowerCase()));
  if (!yerli.size) return p;
  return her(p, (m, i, x) => {
    if (String(x.yer || "").trim() && !/^inside\b/i.test(x.yer)) return m;
    const c = cumleler(m), kalan = c.filter((y, k) => { const ad = y.trim().match(ORTADA_DURAN)?.[1]?.toLowerCase(); return !(ad && yerli.has(ad) && c.some((z, n) => n !== k && !KAMERALI.test(z) && new RegExp(`\\b${ad}\\b`, "i").test(z))); }).map((y) => { const ad = y.match(ORTADA_MADDE); return ad && yerli.has(ad[1].toLowerCase()) ? y.slice(ad[0].length).replace(/^[a-z]/, (h) => h.toUpperCase()).replace(/^((?:The|His|Her)\s+(?:[\w-]+\s+){1,3}?)is\s+(?=beside\b)/, "$1stands ") : y; });
    return kalan.length === c.length && kalan.every((y, k) => y === c[k]) ? m : kalan.join(" ");
  });
};
// "A small green sapling stands alone in the center. The sapling stands on the left." (284. deneme): dünya aynı fidana iki yer veriyordu, her karede başka yere dikilirdi. Tarifin verdiği yer kalır, sonradan eklenen yan düşer.
const ORTASI_YAZAN = K.gi`\b([a-z]+)\s+(?:stands|sits|lies|rests|rises|grows)\s+(?:alone\s+|\w+ly\s+)?(?:in|at)\s+the\s+(?:very\s+)?(?:cent(?:er|re)|middle)(?=\s*[.,;]|\s+of\s+(?:the|an?|this)\b)`, YANI_YAZAN = K.i`^The\s+(?:[\w-]+\s+){0,3}?([a-z]+)\s+(?:stands|sits|lies|rests|rises|is)\s+on\s+the\s+(?:left|right)(?:\.$|,\s+(?:and\s+)?(the\s+[^,.]+?\s+(?:(?:stands|sits|lies|rests|rises|is)\s+)?on\s+the\s+(?:left|right)\.$))`;
export const ortadaYazan = (p) => {
  if (!dolu(p) || typeof p.dunya !== "string") return p;
  const orta = new Set([...p.dunya.matchAll(ORTASI_YAZAN)].map((m) => m[1].toLowerCase()));
  if (!orta.size) return p;
  const c = cumleler(p.dunya), y = c.map((x) => { const m = x.trim().match(YANI_YAZAN); return !m || !orta.has(m[1].toLowerCase()) ? x : m[2] ? `T${m[2].slice(1)}` : ""; }).filter(Boolean);
  return y.length === c.length && y.every((x, i) => x === c[i]) ? p : { ...p, dunya: y.join(" ") };
};
// "Testiyi fidanın dibine gömer", kare "pressing the heavy clay pot into the dirt" (aynı deneme): kuru toprağa kap bastırılmaz, açılmış çukura indirilir. "Boğazına kadar gömülü" testi de sonraki karede toprağın üstünde duruyordu.
const GOMULEN_AD = "pot|jar|jug|urn|pitcher|amphora|chest|box|crate|barrel|tin|vase", GOMULEN_KAP = tembel(() => new RegExp(`\\b(press|push|forc|shov|driv|thrust)(ing|es)\\s+((?:the|his|her|an?|their)\\s+(?:[\\w-]+\\s+){0,3}(?:${GOMULEN_AD}))\\s+(?:down\\s+|slowly\\s+)?into\\s+the\\s+((?:[\\w-]+\\s+){0,2}(?:dirt|ground|soil|earth|sand))\\b`, "gi"));
const GOMER = K.u`(?<!\p{L})göm(?:er|üyor|dü|en|üp|erken|mek|ül)`, BOGAZINA_KADAR = K.u`(?<!\p{L})(?:testi|çömle|küp|kavano|sandı|kutu|fıçı)\p{L}*(?:\s+\p{L}+){0,2}?\s+(?:boğazına|ağzına|boynuna)\s+kadar\s+(?:\p{L}+\s+){0,2}?göm(?:ül|er|dü|üyor)`, GOMULU_EN = K.i`\b(?:buried|sunk(?:en)?|embedded|below\s+the\s+(?:surface|ground))\b|\bup\s+to\s+its\s+(?:neck|rim|mouth)`;
export const gomulenKap = (p, konu = "") => (!dolu(p) ? p : { ...p, sahneler: p.sahneler.map((x) => {
  if (typeof x?.prompt !== "string") return x;
  const olay = String(x.olay || "").toLocaleLowerCase("tr"); let m = x.prompt;
  if (GOMER.test(olay) || GOMER.test(String(konu).toLocaleLowerCase("tr"))) m = m.replace(GOMULEN_KAP, (_, f, ek, kap, yer) => `${/^ing$/i.test(ek) ? "lowering" : "lowers"} ${kap} into a freshly dug hole in the ${yer}`);
  if (BOGAZINA_KADAR.test(olay) && !GOMULU_EN.test(m)) {
    const kap = m.match(KAP_TARIFI)?.[0], c = cumleler(m);
    if (kap) m = [c[0], `${kap[0].toUpperCase()}${kap.slice(1)} is buried up to its neck in the earth, only its rim above the ground.`, ...c.slice(1)].join(" ");
  }
  return m === x.prompt ? x : { ...x, prompt: m };
}) });
const KAP_TARIFI = tembel(() => new RegExp(`\\bthe\\s+(?:[\\w-]+\\s+){0,3}(?:${GOMULEN_AD})\\b`, "i"));
// Kürekle yol açan adamın sahnesi "Snow piles up behind him, marking the narrow cleared trail" diyordu (120. deneme): arkası açtığı yoldur, atılan kar yanındadır.
const KAR_ARKADA = K.i`\b(?:(?:the|thick|heavy|fresh|white|deep)\s+){0,2}snow\s+(?:piles|heaps|builds|gathers|mounds)\s+(?:up\s+)?behind\s+(him|her|them)\b(?:,\s+marking\s+[^,.;]*)?(?=[,.;])`;
export const acilanYol = (p) => !dolu(p) ? p : her(p, (m) => (/\bshovel/i.test(m) ? m.replace(KAR_ARKADA, (x, kim) => `${/^[A-Z]/.test(x) ? "The" : "the"} narrow cleared path runs behind ${kim} between two banks of shoveled snow`) : m));

// Kerpiç çamuru sığ çukurda çiğnenir (121. deneme): "Interior of a large earthen pit ... sky visible through the opening ... the dark walls behind her" kuyu dibi çizdirir,
// içindeyken "toward the mud pit" yürümek de iki çukur eder.
const CAMUR_CIGNEYEN = K.u`^(?=.*(?:çamur|kerpiç|balçı[kğ]))(?=.*çukur).*(?:çiğne|yoğur|ez(?:er|ip|erek|iyor))`;
const CUKUR_DERIN = K.gi`\b(?:(?:large|deep|huge|massive|big|wide|vast)\s+){1,2}((?:earthen|mud|clay|muddy|dirt|straw-lined)\s+)?pit\b`, CUKUR_AGZI = K.gi`\bvisible\s+through\s+the\s+(?:[\w-]+\s+)?opening\b`;
const CUKUR_DUVARI = K.gi`,?\s+with\s+the\s+(?:dark|high|tall|steep|earthen|muddy)\s+(?:[\w-]+\s+)?walls\s+(?:rising\s+)?behind\s+(?:her|him|them)\b`, CUKURA_DOGRU = K.gi`\s+(?:toward|towards|into)\s+the\s+(?:earthen|mud|clay|muddy)\s+pit\b`;
const DERIN_CAMUR = K.gi`(?<![\w-])deep(?=\s+(?:sludge|mud|muck|mixture|clay)\b)`;
// Üzüm teknede, çamur çukurda ayakla ezilir. "Waist-deep in the juice ... steps from right to left toward the stone basin", ayağında deri sandal (122. deneme): kahraman teknenin
// içindedir, yalın ayaktır, üzüm bileğini geçer.
const AYAKLA_EZEN = K.u`^(?=.*(?:üzüm|çamur|kerpiç|balçı[kğ]|hamur))(?=.*(?:ayağıyla|ayaklarıyla|yalın\s*aya[ğk])).*(?:çiğne|ez(?:er|ip|erek|iyor|mek)|yoğur)`;
export const SIG_IS = tembel(() => new RegExp(`${SIG_DERE.source}|${AYAKLA_EZEN.source}`, "u"));
const EZILEN = "(?:water|liquid|juice|mud|sludge|mixture|grapes|must|pulp)", BEL = "(?:waist|chest|thighs?|knees?|neck|hips?)";
const EZILEN_BELDE = tembel(() => new RegExp(`\\b(the\\s+(?:[\\w-]+\\s+){0,2}${EZILEN})\\s+(?:stays?|remains?|is|rises?|reach(?:es)?|swirls?|sits?)\\s+(?:around|at|to|up\\s+to)?\\s*(his|her)\\s+${BEL}(?:\\s+and\\s+hides?\\s+(?:his|her)\\s+(?:legs|body))?`, "gi"));
const TEKNEYE = K.gi`\s+(?:from\s+(?:right\s+to\s+left|left\s+to\s+right)\s+)?(?:toward|towards)\s+the\s+((?:[\w-]+\s+){0,2}(?:basin|trough|vat|tub|trough))\b`, TEKNEDE = K.gi`\b((?:stomps?|treads?|tramples?|crush(?:es)?)\b[^.;]*?)\s+on\s+(the\s+(?:[\w-]+\s+){0,2}(?:basin|trough|vat|tub))\b`;
const AYAK_ADIMI = K.i`\b(?:he|she)\s+(?:\w+ly\s+)?(?:steps?|stomps?|treads?|tramples?|walks?|marches|crush(?:es)?)\b`, AYAKKABI = K.i`(,?\s+and\s+|,\s*|;\s*)(?:(?!and\b)[\w-]+\s+){0,4}(?:sandals|boots|shoes|slippers)\b(?:\s+with\s+[^,;.]*)?`, PANTOLON = K.i`\b(trousers|pants|breeches)\b(?!\s+rolled)`;
export const ayaklaEzen = (p, konu = "") => {
  if (!dolu(p) || !AYAKLA_EZEN.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const bilek = (m) => m.replace(DERIN_SOZ, (x) => (/^[A-Z]/.test(x) ? "Ankle-deep" : "ankle-deep")).replace(EZILEN_BELDE, "$1 reaches $2 ankles").replace(/\b(grapes) reaches\b/gi, "$1 reach").replace(TEKNEDE, "$1 in $2");
  return { ...her(p, (m) => cumleler(bilek(m)).map((c) => (AYAK_ADIMI.test(c) ? c.replace(TEKNEYE, " in place inside the $1") : c)).join(" ")),
    karakter: typeof p.karakter === "string" ? p.karakter.replace(AYAKKABI, "$1bare feet").replace(PANTOLON, "$1 rolled up to the knees") : p.karakter, dunya: typeof p.dunya === "string" ? bilek(p.dunya) : p.dunya };
};
export const sigCukur = (p, konu = "") => {
  if (!dolu(p) || !CAMUR_CIGNEYEN.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const sig = (x) => (typeof x === "string" ? x.replace(CUKUR_DERIN, (_, tur) => `wide shallow ${tur || ""}pit`).replace(CUKUR_AGZI, "above the low rim").replace(DERIN_CAMUR, "ankle-deep").replace(CUKUR_DUVARI, "") : x);
  return { ...p, dunya: sig(p.dunya), sahneler: p.sahneler.map((x) => (x ? { ...x, yer: sig(x.yer), prompt: typeof x.prompt === "string" ? sig(x.prompt).replace(CUKURA_DOGRU, "") : x.prompt } : x)) };
};

// Üzüm ezen on yaşındaki çırağın yanına "wine barrels" yazıldı (122. deneme): çocuğun filminde içki çizilmez. Rengi söyleyen "wine-red" kalır.
const COCUK_BASI = K.i`\b(?:boy|girl|child|kid|toddler)\b`, ICKI_KABI = K.gi`\b(?:(?:red|white|wooden|oak|clay|terracotta|earthen|stone|glass)\s+){0,2}wine\s+(barrel|cask|jar|jug|vat|amphora|bottle|cellar)(s?)\b`, ICKI = K.gi`\b(?:(?:red|white|fresh|sweet)\s+)?wine\b(?![-\s](?:red|colou?red|dark))`;
export const cocukYaninda = (p, konu = "") => {
  if (!dolu(p) || /(?<!\p{L})(?:şarap|içki)/u.test(String(konu).toLocaleLowerCase("tr")) || ![p.karakter, p.ikinci?.tarif, p.ucuncu?.tarif].some((x) => COCUK_BASI.test(String(x || "").split(",")[0]))) return p;
  const sade = (x) => (typeof x === "string" ? x.replace(ICKI_KABI, (_, kap, cok) => `${/cellar/i.test(kap) ? "stone" : /barrel|cask/i.test(kap) ? "wooden" : /bottle/i.test(kap) ? "glass" : "clay"} ${kap}${cok}`).replace(ICKI, "grape juice") : x);
  const kisi = (k) => (k && typeof k === "object" ? { ...k, ad: sade(k.ad), tarif: sade(k.tarif) } : k);
  return { ...p, dunya: sade(p.dunya), nesne: kisi(p.nesne), sahneler: p.sahneler.map((x) => (x ? { ...x, yer: sade(x.yer), prompt: sade(x.prompt), ...(x.ara ? { ara: sade(x.ara) } : {}) } : x)) };
};

// 31 Aralık 15:00 videosu (bipddbg3, "derin çukurun üstüne kalas uzatıp keçiyi karşıya geçirir"): dünya "The wooden plank lies across the gap" derken birinci sahne "he pushes it into place" dedi,
// karede iki kalas çıktı, adam birine oturup ötekini çukura dikine soktu. Çukurun adı her sahnede başkaydı (gap, ravine, narrow gap); geçiş yüz çekimiyle çizildi, kalas masa oldu, çukur görünmedi.
const CUKUR_KALAS = K.u`^(?=.*(?<!\p{L})(çukur|hende[kğ])\p{L}*)(?=.*(?<!\p{L})(?:kalas|tahta|kütü[kğ]|tomru[kğ])\p{L}*)(?=.*(?<!\p{L})(?:geçir|geçer|geçip|geçme|karşıya|köprü|uzat))`;
const KALAS = "(?:plank|beam|board|timber|log)s?", ACIKLIK = K.gi`\b(?:narrow\s+)?(?:gap(?!\s+(?:between|in)\b)|ravine|chasm|gorge|abyss|void(?!\s+(?:of|in)\b)|crevasse|trench(?!\s*coat)|ditch|pit|hole(?=\s+in\s+the\s+(?:ground|street|pavement|paving|stones?|floor|road))|(?<=\bthe\s(?:deep|dark|open|wide)\s)hole)\b`;
const KALAS_KURAR = K.i`\b(?:push|slid|lay|plac|set|heav|lower|position|drag|align|shov|wedg|haul|steadi|maneuver)\w*\b`, KALAS_SOZU = tembel(() => new RegExp(`\\b${KALAS}\\b`, "i")), YERINE_KOYAR = K.i`\b(?:across|over|into\s+place|toward|onto|on\s+(?:both|the))\b`;
const kalasKurar = (x) => cumleler(x).some((c) => { const v = c.search(KALAS_KURAR), k = v < 0 ? -1 : c.slice(v).search(KALAS_SOZU); return k >= 0 && YERINE_KOYAR.test(c.slice(v + k)); });
const DURAN_KALAS = tembel(() => new RegExp(`^(?:the|an?)\\s+(?:[\\w-]+,?\\s+){0,4}?${KALAS}\\s+(?:already\\s+)?(?:lies|lie|spans?|stretch(?:es)?|rests?|sits?|bridges?|reach(?:es)?|crosses|extends?)\\b[^.;]*\\b(?:across|over|pit|ditch|edges?)\\b`, "i"));
const KALAS_UCU = tembel(() => new RegExp(`\\b(?:both\\s+(?:of\\s+(?:his|her)\\s+)?|(?:his|her)\\s+)hands\\s+(gripping|holding|clutching|grasping|on|around)\\s+(?:(?:its|both(?:\\s+of\\s+its)?|either|the)\\s+(?:two\\s+|both\\s+)?ends|the\\s+ends\\s+of\\s+the\\s+(?:[\\w-]+\\s+){0,2}?${KALAS})\\b`, "gi"));
const KALAS_YUKU = tembel(() => new RegExp(`\\b((?:${KALAS}|wood)\\s+(?:creaks?|groans?|bends?|sways?|flex(?:es)?|dips?|bows?)(?:\\s+\\w+ly)?)\\s+under\\s+(?:his|her)\\s+weight\\b`, "gi"));
const KALASTA_YURUR = tembel(() => new RegExp(`\\b(?:steps?|walks?|trots?|cross(?:es)?|crawls?|climbs?|inches|edges|moves|treads?)\\s+(?:\\w+ly\\s+)?(?:onto|across|along|over|on|forward\\s+on)\\s+(?:it\\b|the\\s+(?:[\\w-]+\\s+){0,3}?${KALAS}\\b)`, "i"));
const kendiYurur = (x) => cumleler(x).some((c) => { const i = c.search(KALASTA_YURUR); return i > 0 && /\b(?:he|she)\s+(?:(?!(?:as|while|the|his|her)\b)[\w-]+,?\s+){0,3}$/i.test(c.slice(Math.max(0, i - 60), i)); });
export const kalasKoprusu = (p, konu = "") => {
  const tur = String(konu).toLocaleLowerCase("tr").match(CUKUR_KALAS)?.[1];
  if (!dolu(p) || !tur) return p;
  const ad = tur === "çukur" ? "pit" : "ditch", adla = (x) => (typeof x === "string" ? x.replace(ACIKLIK, ad).replace(new RegExp(`\\b([Aa])n(?=\\s+${ad}\\b)`, "g"), "$1") : x), kurulan = kalasKurar(p.sahneler[0]?.prompt || "");
  let dunya = adla(p.dunya);
  if (typeof dunya === "string") {
    const c = cumleler(dunya), kalan = kurulan ? c.filter((x, i) => !i || !DURAN_KALAS.test(x)) : c;
    if (!new RegExp(`\\b${ad}\\b`, "i").test(kalan.join(" "))) kalan.splice(1, 0, `A deep open ${ad} with broken edges, about two paces wide, cuts across the ground.`);
    dunya = kalan.join(" ");
  }
  const cekim = (x) => `Medium wide shot from the side, eye-level, the ${x.match(new RegExp(`\\b${KALAS}\\b`, "i"))?.[0].toLowerCase() || "plank"} and the open ${ad} below it fully in the frame.`;
  return { ...her(p, (m) => {
    const c = cumleler(adla(m)), is = c.filter((x) => !KAMERALI.test(x)).join(" "), basan = kendiYurur(is), kuran = kalasKurar(is), gecen = KALASTA_YURUR.test(is);
    const yeni = c.map((x) => (KAMERALI.test(x) && (kuran || gecen) ? "" : x.replace(KALAS_UCU, "both hands $1 its near end").replace(KALAS_YUKU, basan ? "$&" : "$1 as it settles"))).filter(Boolean);
    if (!kuran && !gecen) return yeni.join(" ");
    if (/^(?:He|She)\s/.test(yeni[0]) && !basan && !/\b(?:kneel|crouch|stand|edge|rim|side)\w*\b/i.test(yeni[0])) yeni[0] = `${/^\w+\s+(?:steadies|holds|presses|braces|grips)\b/i.test(yeni[0]) && !/\bpush/i.test(yeni[0]) ? "Kneeling" : "Standing"} at the edge of the ${ad}, ${yeni[0][0].toLowerCase()}${yeni[0].slice(1)}`;
    return [...yeni, cekim(is)].join(" ");
  }), dunya };
};
// "He lifts the grandson into his arms, the boy's small hands clutching the goat's fur" (aynı video): kucaktaki çocuğun eli yerdeki keçiye yetişmez, model ikisini tek gövde yaptı, çocuk keçiye binmiş göründü.
const KUCAGA_ALAN = K.i`^((?:[A-Z][\w']*ing[^,.;]*,\s+)?(?:he|she)\s+(?:(?:\w+ly|then)\s+)?(?:lifts|scoops|gathers|picks|hoists|sweeps|carries|holds|takes|cradles)\s+(?:the|his|her)\s+(?:[\w-]+\s+){0,2}?(boy|girl|child|toddler|son|daughter|grandson|granddaughter|brother|sister)\s+(?:up\s+)?(?:high\s+)?(?:into|in)\s+(his|her)\s+arms),\s+(?:the|his|her)\s+(?:[\w-]+['’]s\s+)?(?:[\w-]+\s+){0,2}?(?:hands?|fingers|arms?)\s+(?:[\w-]+\s+)?(?:clutching|gripping|holding|grabbing|grasping|stroking|petting|buried\s+in|wrapped\s+around|around|on|in)\s+(?:the|its)\s+((?:[\w-]+\s+){0,2}?(?:dog|puppy|goat|sheep|lamb|fox|cat|wolf|kid))['’]s\s+[\w-]+`;
export const kucaktanUzanan = (p) => !dolu(p) ? p : her(p, (m) => {
  const c = cumleler(m), k = c.findIndex((x) => KUCAGA_ALAN.test(x)), b = k < 0 ? null : c[k].match(KUCAGA_ALAN);
  if (!b) return m;
  c[k] = c[k].replace(b[0], `${b[1]}, the ${b[2].toLowerCase()}'s arms around ${b[3].toLowerCase()} neck`);
  const hayvan = b[4].toLowerCase();
  if (!c.some((x) => new RegExp(`^The\\s+(?:[\\w-]+\\s+){0,2}?${hayvan.split(" ").at(-1)}\\s+(?!['’])`, "i").test(x))) c.splice(k + 1, 0, `The ${hayvan} stands on the ground beside ${b[3].toLowerCase()} legs.`);
  return c.map((x) => (KAMERALI.test(x) ? x.replace(BEL_USTU, (y) => `${/^[A-Z]/.test(y) ? "M" : "m"}edium wide`) : x)).join(" ");
});
// Ana eşya "the silver bell ... bright against the goat's white fur" (aynı video): nerede durduğu yazmayınca model çanı adamın eline verdi. Hayvanın üstünde anılan, elde tutulmayan çan boynuna asılır.
const TAKILAN_ESYA = K.i`\b(bell|name\s?tag|medallion|collar)\s*$`;
export const boynundaki = (p) => {
  const esya = String(p?.nesne?.ad || "").match(TAKILAN_ESYA)?.[1], tarif = String(p?.nesne?.tarif || "");
  if (!dolu(p) || !esya || /\b(?:neck|collar\s+of|cord|strap|ribbon)\b/i.test(tarif)) return p;
  const hayvan = [p.ikinci, p.ucuncu].map((k) => String(k?.ad || "").toLowerCase().match(/\b(dog|puppy|goat|sheep|lamb|cat|donkey|horse|mule|camel|cow|ox)\b/)?.[1]).find(Boolean);
  const metin = p.sahneler.map((x) => String(x?.prompt || "")).join(" ");
  if (!hayvan || !new RegExp(`\\b${hayvan}['’]s\\s+(?:[\\w-]+\\s+){0,3}?${esya}\\b|\\b${esya}\\b[^.;]*\\b(?:on|around|at|from)\\s+(?:its|the\\s+${hayvan}['’]s)\\s+neck\\b`, "i").test(metin)
    || new RegExp(`\\b(?:hold(?:s|ing)?|grip(?:s|ping)?|lift(?:s|ing)?|picks?|picking|ring(?:s|ing)?|tie[sd]?|tying|fasten(?:s|ing)?|remov(?:es|ing)|finds?|clutch(?:es|ing)?|shak(?:es|ing)|hang(?:s|ing)|hands?|fingers|palm|fist)\\s+(?:up\\s+|on\\s+|around\\s+)?(?:the|a|an|his|her|its|one)\\s+(?:[\\w-]+\\s+){0,3}?${esya}\\b|\\b${esya}\\b\\s+(?:[\\w-]+\\s+){0,2}?(?:in|from|between|on)\\s+(?:his|her|the)\\s+(?:[\\w-]+\\s+){0,2}?(?:hands?|fingers|palm|fist|ground|floor|grass|dirt)\\b`, "i").test(metin)) return p;
  return { ...p, nesne: { ...p.nesne, tarif: `${tarif.replace(/[.\s]+$/, "")}, ${/collar/i.test(esya) ? "fastened" : "hanging from a cord"} around the ${hayvan}'s neck` } };
};
// İstekteki "dünyanın renklerinde bulunmayan" ölçüsü tarife "a single teal scarf ..., the only color not found in nature" diye geçti: çizilecek bir şey söylemez.
const RENK_NOTU = K.gi`[,;]\s+(?:(?:which|that)\s+is\s+)?(?:the\s+only|an?|one)\s+(?:single\s+)?(?:(?:bright|vivid|bold)\s+)?(?:colou?r|hue|shade|tone)\s+(?:that\s+(?:is\s+|does\s+)?)?(?:not\s+|never\s+)?(?:found|present|seen|appear(?:ing)?|exist(?:ing)?|absent|missing|unique|repeated)\b[^,.;]*`;
// "the shirt is the only non-natural colour in his outfit" (2 Ocak 18:00), "a single deep violet silk tie provides the only distinct color", "his single distinctive color is a deep ochre scarf": ölçü düşer, eşya kalır.
const RENK_OLCUSU = K.gi`[,;]\s+(?:the|his|her|its|their)\s+[\w\s-]{2,40}?\s+(?:is|are|being)\s+the\s+(?:only|single|sole)\s+(?:[\w-]+\s+){0,2}?colou?rs?\b[^,.;]*`, RENK_VERIR = K.gi`\s+(?:provid|giv|add|offer|serv)\w*\s+(?:as\s+)?(?:the\s+(?:only|single|sole)|an?)\s+(?:[\w-]+\s+){0,2}?(?:colou?r|pop\s+of\s+colou?r)\b(?=\s*(?:[,.;]|$))`, RENGI_OLAN = K.gi`([,;]\s+)(?:his|her|its|the)\s+(?:only|single|sole)\s+(?:[\w-]+\s+){0,2}?colou?r\s+is\s+(?=an?\s)`;
export const renkNotsuz = (p) => {
  const sade = (x) => (typeof x === "string" ? x.replace(RENK_NOTU, "").replace(RENK_OLCUSU, "").replace(RENK_VERIR, "").replace(RENGI_OLAN, "$1") : x), kisi = (k) => (k && typeof k === "object" ? { ...k, tarif: sade(k.tarif) } : k);
  return typeof p?.karakter !== "string" ? p : { ...p, karakter: sade(p.karakter), ikinci: kisi(p.ikinci), ucuncu: kisi(p.ucuncu) };
};

// "Ağır kayığı yağlı kalasların üstünde halatla karaya çeker" (124. deneme): "hauls the rope ... toward the shoreline" kayığı suya çeker; karaya çeken sırtını suya verir. Kalaslar da "scattered wooden planks" diye
// yere saçılmıştı: kayık ancak önüne yan yana dizilen kalasların üstünde kayar.
const KARAYA_CEKEN = K.u`(?<!\p{L})(?:kayı[kğ]|tekne|sandal)\p{L}*\s.*(?<!\p{L})karaya\s+(?:doğru\s+)?(?:çek|taşı)`;
const SUYA_DOGRU = K.gi`\s+(?:from\s+(?:right\s+to\s+left|left\s+to\s+right)\s+)?(?:toward|towards|to)\s+the\s+(?:(?:muddy|sandy|rocky|wet|dark|calm|grey|gray)\s+)?(?:shoreline|shore|water|waves|river|sea|lake)(?:['’]s\s+edge)?(?=\s*(?:[.,;]|$)|\s+(?:and|with|while|as|on|in|at|from|over|using|until)\b)`, CEKER = K.i`\b(?:haul|pull|drag|heav|tug)\w*\b`, DAGINIK_KALAS = K.i`\b(?:scattered|loose|several|some|a\s+few)\s+((?:greased|oily|oiled|wooden|wet|old)\s+)*(?:planks|boards|logs|beams)\b`;
export const karayaCeken = (p, konu = "") => {
  const k = String(konu).toLocaleLowerCase("tr");
  if (!dolu(p) || !KARAYA_CEKEN.test(k)) return p;
  const q = her(p, (m) => cumleler(m).map((c) => (CEKER.test(c) && !KAMERALI.test(c) ? c.replace(SUYA_DOGRU, " away from the water, up toward the dry ground") : c)).join(" "));
  return !/yağl\p{L}*\s+kalas/u.test(k) || typeof p.dunya !== "string" || /\bplanks\b[^.;]*\b(?:side by side|crosswise|in a row|in front of)\b/i.test(p.dunya) ? q
    : { ...q, dunya: DAGINIK_KALAS.test(p.dunya) ? p.dunya.replace(DAGINIK_KALAS, "a row of greased wooden planks laid crosswise in front of the boat") : p.dunya };
};
// "The first neighbor ... grabs the rope from the man's hands" (aynı deneme): yardıma gelen halatı kahramanın elinden almaz, arkasına geçip birlikte çeker.
const ELINDEN_ALAN = K.gi`\b(grabs|takes|grasps|seizes|grips|catches)\s+(the\s+(?:[\w-]+\s+){0,3}?(?:rope|cable|chain))\s+from\s+(?:(his|her)|the\s+(?:[\w-]+\s+){0,2}?(man|woman|hero|miller|elder|boy|girl)['’]s)\s+(?:[\w-]+\s+)?(?:hands?|grip|grasp)\b`;
const OBUR_UCU = K.gi`\b(pull(?:s|ing)?|haul(?:s|ing)?|heav(?:es|ing)|tug(?:s|ging)?)\s+(?:on\s+)?the\s+other\s+end\s+of\s+the\s+(?:[\w-]+\s+)?rope\b`;
export const birlikteTutan = (p, konu = "") => (!dolu(p) || !/(?<!\p{L})(?:birlikte|yardım|el\s+birliği)/u.test(String(konu).toLocaleLowerCase("tr")) ? p : her(p, (m) => m.replace(ELINDEN_ALAN, (_, tut, ip, onun, kim) => `${tut} ${ip} right behind ${onun ? (/her/i.test(onun) ? "her" : "him") : `the ${kim}`}`).replace(OBUR_UCU, "$1 the same rope")));

// "İri iğneyle diker" (139. deneme) "a massive iron needle" oldu: model kılıç boyunda iğne çizer. Avuç içi alet kendi boyunda iridir; konu dev bir iğne istiyorsa kalır.
const DEV_IGNE = K.gi`\b(?:massive|huge|giant|enormous|colossal|oversized)\s+((?:(?:iron|steel|metal|bone|curved|sharp|rusty|silver)\s+){0,2}(?:needle|nail|pin|screw|thimble|awl|fish\s*hook)s?)\b`;
// "El kadar büyük demir anahtar" da "a massive iron key, arm-long" oldu (271. deneme): nöbetçinin parmaklarından kayan anahtar kürek kadar çizilir.
const DEV_ANAHTAR = K.gi`\b(?:massive|huge|giant|enormous|colossal|oversized)\s+((?:(?:old|ancient|iron|brass|bronze|rusty|rusted|ornate|heavy)\s+){0,2}keys?)\b(,\s+arm-long)?(?!\s+(?:statue|sculpture|ring))`;
export const eldekiBoyu = (p, konu = "") => {
  if (!dolu(p) || /(?<!\p{L})(?:dev(?!ril|am|ir|ri|re|le)|devasa|masal|minik)/u.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const boy = (x) => (typeof x === "string" ? x.replace(DEV_IGNE, "thick finger-long $1").replace(DEV_ANAHTAR, "hand-long $1") : x);
  return { ...her(p, boy), nesne: p.nesne && typeof p.nesne === "object" ? { ...p.nesne, ad: boy(p.nesne.ad), tarif: boy(p.nesne.tarif) } : p.nesne };
};

// "Sunlight slants from the right", bir sonraki sahnede "Soft light from the left highlights the bell" (31 Aralık, bipddbg3): aynı avluda güneş bir anda yer değiştirdi, klipler ayrı yerde
// çekilmiş gibi durdu. Aynı yerde geçen sahnelerde ışık ilk yazıldığı yandan gelir; ışığın yanına düşen gölge de onunla döner.
const ISIK_YANI = K.i`\b((?:sun|moon|day|lamp|lantern|candle|fire)?light|sun|moon|sunbeams?|moonbeams?|(?:sun|light)?\s*rays?|glow|beams?|shafts?)\b((?:(?!\b(?:as|while|and|toward|towards)\b)[^.;]){0,60}?\bfrom\s+(?:the|his|her)\s+(?:(?:far|upper|lower|top)\s+)?)(left|right)\b(?!\s+to\b)`;
export const tekYonluIsik = (p) => {
  if (!dolu(p)) return p;
  const yanlar = new Map(), obur = (y) => (/^l/i.test(y) ? "right" : "left");
  return her(p, (m, _, x) => cumleler(m).map((c) => {
    const y = c.match(ISIK_YANI)?.[3].toLowerCase(), yer = String(x.yer || "").trim().toLowerCase();
    if (!y) return c;
    if (!yanlar.has(yer)) yanlar.set(yer, y);
    return yanlar.get(yer) === y ? c : c.replace(ISIK_YANI, (_, isik, ara) => `${isik}${ara}${yanlar.get(yer)}`).replace(/(\bshadows?\b[^.;,]*?\b(?:to|on|toward|towards)\s+the\s+)(left|right)\b/i, (_, bas, yan) => `${bas}${obur(yan)}`);
  }).join(" "));
};

// "Fine lines of age appear around her eyes" (131. deneme): klipte kadının yüzü beş saniyede yaşlanır. Kırışık belirmez, zaten oradadır.
const BELIREN_KIRISIK = K.gi`\b((?:lines|wrinkles|creases|furrows)(?:\s+of\s+(?:age|worry|exhaustion|grief))?)\s+(?:slowly\s+|suddenly\s+)?(?:appear|form|emerge|spread|deepen|develop)(?=\s+(?:around|on|across|near|at|along|under|beneath)\s+(?:his|her|the)\s+(?:[\w-]+\s+){0,2}(?:eyes?|face|forehead|brow|mouth|cheeks?|temples?)\b)`;
export const kirisikBelirmez = (p) => her(p, (m) => m.replace(BELIREN_KIRISIK, "$1 show"));
// "Boş ekmek bıçağı" ipucusu "the empty bread knife" oldu (136. deneme): içi olmayan alet boş olmaz, modelin elinde anlamsız bir sıfat kalır.
const BOS_ALET = K.gi`\b(?:(a)n\s+)?empty\s+(?=((?:[\w-]+\s+){0,2}?)(?:knife|key|needle|coin|stick|staff|axe|hammer|chisel|spoon|fork|ladder|scissors|saw|brush|pencil|arrow|sword)s?\b(?=\s*(?:[.,;]|$)|\s+(?:lies|rests|sits|hangs|stands|leans|is|glints|gleams|glistens|catches|in|on|at|with|from|beside|near|next|and|that|which)\b))`;
export const bosAlet = (p) => {
  if (!dolu(p)) return p;
  const sil = (x) => (typeof x === "string" ? x.replace(BOS_ALET, (m, a, _, yer) => (a ? `${a}${/[aeio]/i.test(x[yer + m.length]) ? "n" : ""} ` : "")) : x);
  return { ...her(p, sil), dunya: sil(p.dunya), nesne: p.nesne && typeof p.nesne === "object" ? { ...p.nesne, ad: sil(p.nesne.ad), tarif: sil(p.nesne.tarif) } : p.nesne };
};
// "He hands the warm, puffed piece of cooked dough to the little boy ... the golden dough" (aynı deneme): pişen hamur artık ekmektir, çocuğa hamur uzatılmaz.
const PISMIS = K.i`\b(?:cooked|baked)\s+(?:flat\s+)?dough\b`, HAMUR = K.gi`\b(raw|unbaked|uncooked|remaining|second|next|other)\s+dough\b|\bdough\b`;
// "She slides the golden-brown, cracked crusty loaves into the glowing stone oven using a long wooden peel. The heavy wooden peel scrapes against the stone floor" (241. deneme): pişmiş ekmek fırına
// giriyordu. Fırına giren ekmek soluk ve çiğdir, kızarmış olan çıkar; kürek yerde değil fırının içinde sürter.
const PISMIS_SIFAT = "(?:freshly\\s+)?(?:golden(?:[-\\s]brown)?|brown(?:ed)?|cracked|crusty|crisp(?:y|ed)?|steaming|hot|warm|baked|fresh|cooked|puffed|toasted|risen)", EKMEKLER = "loaf|loaves|bread|buns?|flatbreads?|pitas?|bagels?|rolls?|cookies|pies?|pastry|pastries";
const FIRINA_GIREN = tembel(() => new RegExp(`\\b((?:slid|push|plac|put|load|shov|slip|feed|set)(?:e?s|ing|ting)\\s+(?:(?:the|her|his|an?|two|three|several|round)\\s+){0,2})(?:${PISMIS_SIFAT},?\\s+(?:and\\s+)?)+((?:round\\s+|small\\s+|flat\\s+)?(?:${EKMEKLER}))(\\s+(?!back\\b|out\\b)(?:\\w+ly\\s+|deep\\s+)?(?:into|inside|in)\\s+(?:the|her|his|an?)\\s+(?:[\\w-]+,?\\s+){0,4}?(?:oven|tandoor)\\b)`, "i"));
const PISMIS_EKMEK = tembel(() => new RegExp(`\\b(the|an?|her|his)\\s+(?:${PISMIS_SIFAT},?\\s+(?:and\\s+)?)+(?=(?:round\\s+|small\\s+)?(?:${EKMEKLER})\\b)`, "gi"));
export const firinaGiren = (p) => (!dolu(p) ? p : { ...p, sahneler: p.sahneler.map((x) => {
  if (typeof x?.prompt !== "string" || !FIRINA_GIREN.test(x.prompt)) return x;
  const prompt = x.prompt.replace(FIRINA_GIREN, (_, bas, ekmek, son) => `${bas.replace(/\ban\s+$/i, "a ")}pale, unbaked ${ekmek}${son}`).replace(/\b((?:peel|paddle|shovel)\s+(?:scrapes|slides|glides|drags)\s+)(?:against|over|across|along|on)\s+the\s+(?:stone\s+|tiled?\s+|wooden\s+)?floor\b/i, "$1over the hot stone inside the oven");
  return { ...x, prompt, ...(typeof x.ara === "string" ? { ara: x.ara.replace(PISMIS_EKMEK, (_, tan) => `${/^an?$/i.test(tan) ? "a" : tan} pale, unbaked `) } : {}) };
}) });
// "Ekmekleri örtüye saran kadın, kapının önünde bekleyen çocuklara gülümser", kare "smiles toward the door" (241. deneme): finalin çocukları hiç görünmüyor, izleyici kadının kime gülümsediğini bilmez.
const BEKLEYEN_COCUK = K.u`(?<!\p{L})(?:bekleyen|dizilen|toplanan|duran|biriken|bakan)\s+(?:\p{L}+\s+)?(?:çocuklar|çocu[kğ](?!lu[kğ]))\p{L}*`, COCUK_SOZU = K.i`\b(?:child(?:ren)?|kids?|boys?|girls?|orphans?|toddlers?|sons?|daughters?|grand(?:son|daughter|child)\w*|students?|pupils?)\b`;
export const bekleyenCocuk = (p) => {
  const i = dolu(p) ? p.sahneler.length - 1 : 0, x = i > 0 ? p.sahneler[i] : null, olay = String(x?.olay || "").toLocaleLowerCase("tr"), e = olay.match(BEKLEYEN_COCUK);
  if (!e || typeof x.prompt !== "string" || COCUK_SOZU.test([x.prompt, p.ikinci?.tarif, p.ucuncu?.tarif].join(" ")) || COCUK_SOZU.test(String(p.karakter || "").split(/[,.;]/)[0]) || /\b\d{1,2}-year-old\b/i.test(p.karakter || "") || /(?<!\p{L})(?:resim|resmi|fotoğra|video|telefon|ekran|hayal|rüya|anı|mektup)/u.test(olay)) return p;
  const c = cumleler(x.prompt), cok = /^(?:\p{L}+\s+){1,2}çocuklar/u.test(e[0]), o = /^(?:a|an|the)\s+(?:[\w-]+\s+){0,3}?(?:woman|girl|lady|grandmother)\b/i.test(p.karakter || "") ? "her" : "him", kim = cok ? "the children" : "the child";
  const cumle = `${cok ? "Two small children in plain wool coats stand" : "A small child in a plain wool coat stands"} ${/(?<!\p{L})(?:kapı|eşi[kğ])/u.test(olay) ? "in the open doorway" : "two steps away"}, looking up at ${o}.`;
  const kare = c.map((z) => (KAMERALI.test(z) ? `Medium wide shot, eye-level, gentle push-in, ${o} and ${kim} both whole in the frame.` : z));
  return { ...p, sahneler: p.sahneler.map((y, k) => (k === i ? { ...y, prompt: [kare[0], cumle, ...kare.slice(1)].join(" ") } : y)) };
};
// "She gathers the last white grains of flour from the bottom of the flour jar ... eyes fixed on the dough" (238. deneme): olay hamur yoğuruyor, karede hamur yok, un avuçta kalıyor.
const YOGURAN = K.u`(?<!\p{L})yoğur(?!t|aca|ma(?!ya\s+(?:başla|çalış|devam|koyul)))`, UN_TOPLAYAN = K.i`^(He|She)\s+(?:\w+ly\s+)?(?:gathers|scrapes|scoops|collects|takes|pours|shakes|empties|sweeps)\b[^.]*?\bflour\b[^.]*\.(?=\s|$)`;
export const hamurElde = (p) => (!dolu(p) ? p : her(p, (m, i, x) => {
  const o = YOGURAN.test(String(x.olay || "").toLocaleLowerCase("tr")) && !/\bknead/i.test(m) && m.match(UN_TOPLAYAN);
  if (!o) return m;
  const kap = o[0].match(/\b(?:from|out\s+of|of)\s+(?:the\s+(?:bottom|rim|inside)\s+of\s+)?the\s+((?:[\w-]+\s+){0,2}?(?:jar|sack|bag|bowl|bin|box|pot|tin))\b/i)?.[1];
  return `${o[1]} kneads a small round of dough on the ${/\btable\b/i.test(p.dunya || "") ? "table" : "floured board"} with both palms${kap ? `, the empty ${kap} open beside it` : ""}.${m.slice(o[0].length)}`;
}));
export const pisenHamur = (p) => her(p, (m) => (!PISMIS.test(m) ? m : m.replace(new RegExp(PISMIS.source, "gi"), "flatbread").replace(HAMUR, (x, ham) => (ham ? x : "bread"))));
// Olay "yere gömülü tandırın iç duvarına" diyor, dünya "The tandoor stands on the right" (aynı deneme): ayakta duran bir fırınla yerdeki ağzına eğilen adam ayrı iki tandır çizdirir.
const TANDIR_ISI = K.u`(?<!\p{L})tandır(?!ma)\p{L}*\s(?:.*\s)?(?:yapıştır|vur|bas|uzan|eğil)`, DURAN_TANDIR = K.i`\b(the|an?)\s+(?:(?:glowing|hot|large|old|clay|round|stone|traditional|earthen|burning)\s+){0,3}tandoor(?:\s+oven)?\s+(?:stands|sits|rises|lies|is)\s+(?=(?:on|in|at|near)\b)`;
// "She presses the flattened dough onto the hot tandoor inner wall", dünya "the stone hearth stands on the right" (238. deneme): tandır yalnız sahnede var, hamur şömineye yapıştırılıyor. Ocağın yerinde tandır durur, ikisi yan yana durmaz.
const OCAK_YERI = K.i`\b(the|an?)\s+(?:(?:old|large|small|open|glowing|warm|stone|brick|clay|low)\s+){0,3}(?:hearth|fireplace)\s+(?:stands|sits|rises|lies|is)\s+(?=(?:on|in|at|near)\b)`, OCAK_SOZU = K.gi`\b(the|an?)\s+(?:(?:old|large|small|open|glowing|warm|stone|brick|clay|low)\s+){0,3}(?:hearth|fireplace)\b`;
const OCAK_YINE = K.gi`,\s+(?:and\s+|while\s+)?the\s+(?:[\w-]+\s+){0,3}?(?:hearth|fireplace)\s+(?:stands|sits|rises|lies|is)\s+on\s+the\s+(?:left|right)(?=\s*[.,])`;
const tandirsizOcak = (p) => {
  if (/\btandoor\b/i.test(p.dunya) || !OCAK_YERI.test(p.dunya) || !p.sahneler.some((x) => /\btandoor\b/i.test(x?.prompt || ""))) return p;
  const x = { ...p, dunya: p.dunya.replace(OCAK_YERI, (_, bir) => `${bir[0] === bir[0].toUpperCase() ? "The" : "the"} clay tandoor stands `) };
  return her(x, (m) => m.replace(OCAK_YINE, "").replace(OCAK_SOZU, (_, bir) => `${bir[0] === bir[0].toUpperCase() ? "The" : "the"} tandoor`));
};
export const gomuluTandir = (ham, konu = "") => { const p = dolu(ham) && typeof ham.dunya === "string" && TANDIR_ISI.test(String(konu).toLocaleLowerCase("tr")) ? tandirsizOcak(ham) : ham; return (
  !dolu(p) || typeof p.dunya !== "string" || !TANDIR_ISI.test(String(konu).toLocaleLowerCase("tr")) || /\b(?:sunk\w*|buried|pit|set\s+into|ground-level|floor-level)\b/i.test(p.dunya) ? p
    : { ...p, dunya: p.dunya.replace(DURAN_TANDIR, (_, bir) => `${bir[0] === bir[0].toUpperCase() ? "T" : "t"}he round clay tandoor, sunk into the floor with its glowing mouth facing up, lies `) }); };

// "The shaded side of his face is softly lit by the sun", "Sunlight hits the shaded side of his face" (111. deneme ve 20 sahne): ışığın vurduğu yan gölgede olamaz, yüzün iki yanı da parlar.
const GOLGE_LAMBASI = K.gi`\b(the\s+shaded\s+side\s+of\s+[^.;,]{1,40}?\s(?:is|remains|stays)\s+(?:still\s+)?softly\s+lit)\s+by\s+(?:the|his|her|its)\s+(?:[\w-]+\s+){0,3}?(?:sun|sunlight|sunshine)\b(?:\s+above)?`, GOLGEYE_VURAN = K.gi`\b((?:sun|fire|lamp|torch|lantern|candle)?light\s+(?:softly\s+)?(?:hits|strikes|catches))\s+the\s+shaded\s+side\s+of\b`;
export const golgeliYan = (p) => her(p, (m) => m.replace(GOLGE_LAMBASI, "$1").replace(GOLGEYE_VURAN, "$1 the side of"));
// "heavy timber beams, smelling of cedar" (138. deneme): koku çizilmez, model onu bir şeye benzetmeye çalışır.
const KOKAN = K.gi`,?\s+(?:(?:faintly|strongly|always)\s+)?smelling\s+(?:(?:faintly|strongly)\s+)?(?:of|like)\s+[^,.;]+`;
export const kokusuz = (p) => {
  const sil = (x) => (typeof x === "string" ? x.replace(KOKAN, "") : x);
  return dolu(p) ? { ...her(p, sil), dunya: sil(p.dunya), ...(typeof p.nesne?.tarif === "string" ? { nesne: { ...p.nesne, tarif: sil(p.nesne.tarif) } } : {}) } : p;
};
// Dünya "The sapling stands in the center, leaning precariously" diyor, son sahnede fidan "stands upright and steady" (132. deneme): dünya her sahneye girdiği için bağlanan fidan yine
// eğik çizilir. Eğiklik düzelene kadarki sahnelerin sözüdür.
const EGIK = K.i`\b(the|an?)\s+((?:[\w-]+\s+){0,2}?([a-z]{3,}))\s+((?:stands|sits|rises|lies)\b[^.;,]{0,60}?),\s+((?:(?:visibly|slightly|badly|dangerously|precariously|heavily|sharply)\s+)?(?:leaning|tilting|tilted|bending|bent|sagging|slumped|slanting|drooping|toppled)\b[^.;,]{0,60})`;
const DIK = K.i`\b(?:upright|straight|steady|firm(?:ly)?|level|tall)\b`;
export const duzelenEsya = (p) => {
  const m = dolu(p) && String(p.dunya || "").match(EGIK);
  if (!m) return p;
  const [, , ad, son, durus, egik] = m, anan = new RegExp(`\\b${son}\\b(?!['’-])`, "i"), egri = /\b(?:lean|tilt|bend|bent|sag|slump|slant|droop|toppl|sway)\w*/i;
  const ilk = p.sahneler.findIndex((x, i) => i && cumleler(String(x?.prompt || "")).some((c) => new RegExp(`\\b${son}\\s+(?:now\\s+)?(?:stands?|is|rises|remains|stays|holds)\\b`, "i").test(c) && DIK.test(c) && !egri.test(c) && !/\b(?:not|never|almost|barely|tries)\b/i.test(c)));
  if (ilk < 0) return p;
  const dunya = p.dunya.replace(EGIK, (_, bir) => `${bir} ${ad} ${durus}`);
  return { ...p, dunya, sahneler: p.sahneler.map((x, i) => (i >= ilk || typeof x?.prompt !== "string" || cumleler(x.prompt).some((c) => anan.test(c) && egri.test(c)) ? x : { ...x, prompt: cumleler(x.prompt).map((c, k) => (k ? c : `${c} The ${ad} is ${egik}.`)).join(" ") })) };
};
// "The wooden stake lies on the left" (aynı deneme): fidanı tutacak sopa yerde ve iki adım ötede çizilir, kadın ipi boşluğa dolar. Sopa fidanın dibinde dik durur; "ince fidan" boyu
// yazılmayınca koca ağaç oluyor.
const FIDAN_BAGI = K.u`(?<!\p{L})fidan\p{L}*\s(?:.*\s)?(?:sopa|kazı[ğk]|değne[ğk]|sırı[ğk])\p{L}*\s(?:.*\s)?(?:bağla|sar|tuttur|sabitle)`, KAZIK = "(?:(?:thick|thin|tall|sturdy|heavy|wooden|rough|plain|straight|single|strong)\\s+){0,3}(?:stake|stick|pole|post|rod)";
export const fidanDestegi = (p, konu = "") => {
  if (!dolu(p) || typeof p.dunya !== "string" || !FIDAN_BAGI.test(String(konu).toLocaleLowerCase("tr")) || !/\bsapling\b/i.test(p.dunya)) return p;
  const boylu = /\b(?:knee|waist|chest|shoulder)-high\b/i.test(p.dunya) ? p.dunya : p.dunya.replace(/\b(the|a|an)\s+((?:[\w-]+\s+){0,2}?)sapling\b/i, (_, bir, sifat) => `${/^an$/i.test(bir) ? bir[0] : bir} waist-high ${sifat}sapling`);
  const dunya = boylu.replace(new RegExp(`\\b(the|an?)\\s+${KAZIK}\\s+(?:lies|rests|leans|stands|sits)\\s+(?:on|against|in|near|at)\\s+the\\s+[a-z]+(?:\\s+[a-z]+)?(?=[,.;])`, "i"), (_, bir) => `${bir[0] === bir[0].toUpperCase() ? "A" : "a"} thick wooden stake stands upright in the soil right beside the sapling`);
  // "a thick wooden stake stands upright" dünyada, "the wooden stick" sahnelerde (251. deneme): iki ad iki sırık çizdirir. "The young sapling lies on the left" devrilmiş fidandır, dikilen ayakta durur.
  const ayakta = dunya.replace(/\b(sapling\s+)lies(?=\s+(?:on|in|at)\s+the\b)/i, "$1stands");
  if (ayakta === p.dunya) return p;
  const q = { ...p, dunya: ayakta };
  return !/\bwooden\s+stake\b/i.test(ayakta) || !Array.isArray(p.sahneler) ? q : her(q, (m) => m.replace(FIDAN_SIRIGI, (_, bir) => `${/^an$/i.test(bir) ? bir[0] : bir} wooden stake`));
};
const FIDAN_SIRIGI = K.gi`\b(the|an?)\s+(?:(?:thick|thin|tall|sturdy|heavy|wooden|rough|plain|straight|single|strong|support|supporting)\s+){0,3}(?:stick|pole|rod)\b(?!\s+of\b)`;
// "a ball of bright orange wool yarn is tied around his left wrist" (251. deneme): yumak bileğe bağlanmaz, bileğinde elma kadar bir top çizilir; elindeki yumakla iki olur. Bağlanan, ipliğin bir halkasıdır.
const YUMAK_BAGI = K.gi`\ba\s+(?:(?:small|thick|tight|loose|little|large|tiny|single)\s+)*(?:ball|skein|spool|bundle|coil)\s+of\s+((?:[\w-]+\s+){0,4}?(?:yarn|thread|string|twine|cord|rope|ribbon|wool))\s+((?:is\s+)?(?:tied|wrapped|wound|looped|knotted)\s+(?:around|on|to)\s+(?:his|her|the|one)\s+(?:left\s+|right\s+)?(?:wrist|arm|finger|neck|ankle|forearm|hand)\b)`;
export const yumakHalkasi = (p) => {
  if (!dolu(p)) return p;
  const kur = (m) => (typeof m === "string" ? m.replace(YUMAK_BAGI, "a loop of $1 $2") : m);
  return { ...her(p, kur), ...(typeof p.karakter === "string" ? { karakter: kur(p.karakter) } : {}), ...(p.ikinci?.tarif ? { ikinci: { ...p.ikinci, tarif: kur(p.ikinci.tarif) } } : {}) };
};
// "the sapling ... now secured to the wooden stick" (251. deneme): iki sahnedir sarılan turuncu iplik son karede yok, fidan kendi kendine duruyor. Bağlayan eşya ana nesneyse bağın yanında adıyla kalır.
const BAGLAYAN = K.i`\b(?:yarn|thread|string|twine|cord|rope|ribbon|wire|scarf|shoelace|strap|belt|bandage|strip\s+of\s+cloth|cloth\s+strip)$`, BAGLANMIS = K.i`\b((?:secured|tied|bound|fastened|lashed|strapped|attached)\s+(?:firmly\s+|tightly\s+|securely\s+)?to\s+(?:the|his|her|its|a)\s+(?:[\w-]+\s+){0,2}?[\w-]+)(?=\s*[.,;])`;
export const bagiGorunur = (p) => {
  const ad = String(p?.nesne?.ad || "").trim().replace(/^(?:an?|the|his|her)\s+/i, "");
  if (!dolu(p) || !BAGLAYAN.test(ad)) return p;
  const son = ad.split(/\s+/).pop().toLowerCase(), anan = (m) => new RegExp(`\\b${son}s?\\b`, "i").test(m);
  return her(p, (m, i) => (i && !anan(m) && anan(String(p.sahneler[i - 1]?.prompt || "")) ? m.replace(BAGLANMIS, `$1 with the ${ad}`) : m));
};

// Dünyadan bir maddeyi çıkarır (kalıbın ilk parçası maddenin önündeki ayraçtır); kalan cümlelerin noktası ve büyük harfi düzelir.
const SIFAT_SOZU = "(?!(?:the|an?|his|her|its|of|in|on|at|to|into|onto|from|and|with|by|over|under|between|beside|behind|toward|against)\\b)[\\w-]+"; // "the crack of the overturned boat" tek ad sayılmaz
const maddesiz = (dunya, kalip) => dunya.replace(kalip, (_, bas) => bas).replace(/[.;,](?:\s*[.;,])+/g, (x) => (x.includes(".") ? "." : x[0])).replace(/^[\s;,.]+/, "").replace(/(^|\.\s+)(?:and\s+)?([a-z])/g, (_, b, h) => b + h.toUpperCase()).trim().replace(/[,;]$/, ".");
// "The torn kite lies on the left" bütün filmin dünyasıydı (130. deneme, 31 Aralık): onarılıp göğe çıkan uçurtma son karede yerde de yatar. Sonradan havalanan eşya dünyadan düşer;
// yırtık, kırık hâli havalanana kadarki sahnelerde adıyla söylenir.
const HAVALANIR = "(?:now\\s+)?(?:\\w+ly\\s+)?(?:soars?|flies|rises|climbs|surges|floats|glides|sails|dances|lifts\\s+off|takes\\s+off|catches\\s+the\\s+wind)";
const BOZUK_HAL = K.i`\b(?:torn|ripped|broken|cracked|damaged|tattered|crumpled|split)\b`;
const UCAR_ESYA = K.i`^(?:kite|balloon|lantern|glider|airplane|aeroplane|aircraft|plane|biplane|helicopter|drone|rocket|spaceship|spacecraft|carpet|parachute|paraglider|feather|broom|broomstick|wings?|umbrella|scarf|bird|dove|pigeon|seagull|owl|falcon|eagle)s?$`; // dalganın üstünde yükselen tekne uçmaz
export const havalanan = (p) => {
  const son = String(p?.nesne?.ad || "").match(/([a-z]{3,})\s*$/i)?.[1];
  if (!dolu(p) || !son || !UCAR_ESYA.test(son) || typeof p.dunya !== "string") return p;
  const yatan = new RegExp(`(^|[.;,]\\s+)(?:and\\s+)?(?:the|an?|his|her)\\s+((?:[\\w-]+\\s+){0,4}?)${son}\\s+(?:lies|rests|sits|stands)\\s+(?:on|in|against|at|near|to)\\s+the\\s+[^.;,]*(?=[.;,]|$)`, "i"), m = p.dunya.match(yatan);
  const ucar = new RegExp(`\\b${son}\\b(?:,[^,.]{0,60},)?\\s+(?:[^.,;]{0,40},\\s+)?${HAVALANIR}\\b|\\b${son}\\b[^.;]{0,90}\\b(?:and|,)\\s+(?:surges|soars|rises|climbs|shoots)\\s+(?:up|high|into|above|toward)`, "i");
  const ilk = p.sahneler.findIndex((x) => ucar.test(String(x?.prompt || "")));
  if (!m || ilk < 1) return p;
  const hal = m[2].match(BOZUK_HAL)?.[0], adiyla = new RegExp(`\\b(the|his|her)\\s+((?:${SIFAT_SOZU}\\s+){0,3}?)${son}\\b(?!['’-])`, "i");
  const dunya = maddesiz(p.dunya, yatan);
  return { ...p, dunya, sahneler: p.sahneler.map((x, i) => (!hal || i >= ilk || typeof x?.prompt !== "string" || BOZUK_HAL.test(x.prompt.match(adiyla)?.[2] || "") ? x : { ...x, prompt: x.prompt.replace(adiyla, (_, bir, sifat) => `${bir} ${hal.toLowerCase()} ${sifat}${son}`) })) };
};

// Dünya "the overturned old wooden boat stands on the right" derken kayık ikinci sahnede suya itiliyor, üçüncüde yüzüyordu (134. deneme): her karede kumda bir de ters kayık yatar. Yerinden kalkan kayık
// dünyadan düşer; ters durduğu, indirilene kadarki sahnelerin sözüdür, sonra aynı kayık düz durur.
const KAYIK_ADI = "(?:rowboat|boat|dinghy|canoe|raft|skiff)", TERS_HALI = K.gi`\b(?:overturned|upturned|upside-down|capsized|beached|grounded|leaking|cracked|damaged|broken|stranded)\s+`;
const yatanEsya = (ad) => new RegExp(`(^|[.;,]\\s+)(?:and\\s+)?(?:the|an?|his|her)\\s+((?:[\\w-]+,?\\s+){0,5}?)(${ad})\\s+((?:lies|rests|sits|stands)\\s+(?:upside\\s+down\\s+)?(?:on|in|against|at|near|to)\\s+the\\s+[^.;,]*)(?=[.;,]|$)`, "i");
const YUZEN_KAYIK = tembel(() => new RegExp(`\\b${KAYIK_ADI}\\b\\s+(?:now\\s+)?(?:\\w+ly\\s+)?(?:floats|bobs|sails|glides|drifts|rocks\\s+(?:gently|softly)|slides\\s+into)\\b|\\b(?:push|launch|slid|drag|shov|guid|haul|pull|row|paddl|steer)\\w*\\s+(?:the|his|her)\\s+(?:[\\w-]+\\s+){0,4}?${KAYIK_ADI}\\s+(?:back\\s+)?(?:into|onto|through|across|over|toward|out\\s+to)\\s+the\\s+(?:[\\w-]+\\s+){0,3}?(?:water|waves|sea|surf|river|lake|shallows|ocean)\\b`, "i"));
// "The broken wooden swing seat lies on the grass to the left" (135. deneme): çocuk son sahnede salıncakta otururken yerde kırık bir salıncak daha durur.
const SALINCAK_ADI = "(?:swing\\s+seat|swing)", ASILI_SALINCAK = K.i`\b(?:sit|seat|rid|sway|swing|settl|perch|climb)(?:s|es|ing|ed|ting|ging)?\s+(?:[\w-]+\s+){0,2}?(?:on|onto|in)\s+the\s+(?:(?!(?:the|an?|near|by|beside|under|behind|of|from|next|to)\b)[\w-]+\s+){0,3}?swing\b|\bswing(?:\s+seat)?\s+(?:now\s+)?(?:\w+ly\s+)?(?:hangs|sways|glides|swings|rocks)\b|\bhold(?:s|ing)\s+the\s+(?:[\w-]+\s+){0,3}?swing\b[^.;]*\bto\s+the\s+(?:[\w-]+\s+){0,2}?branch\b`;
const KALKANLAR = [[KAYIK_ADI, YUZEN_KAYIK], [SALINCAK_ADI, ASILI_SALINCAK]];
export const yerindenKalkan = (ham) => KALKANLAR.reduce((p, [adi, kalkar]) => {
  const yatan = yatanEsya(adi), m = dolu(p) && typeof p.dunya === "string" && p.dunya.match(yatan);
  if (!m) return p;
  const ilk = p.sahneler.findIndex((x) => kalkar.test(String(x?.prompt || ""))), [, , sifat, ad, durus] = m;
  if (ilk < 1) return p;
  const duz = sifat.replace(TERS_HALI, ""), adiyla = new RegExp(`\\b(the|his|her)\\s+((?:${SIFAT_SOZU}\\s+){0,4}?)${ad}\\b(?!['’-])`, "i");
  const yaz = (prompt, i) => {
    const h = i < ilk ? sifat : duz;
    if (!adiyla.test(prompt)) return i < ilk ? [cumleler(prompt)[0], `The ${h}${ad} ${durus}.`, ...cumleler(prompt).slice(1)].join(" ") : prompt;
    return prompt.replace(adiyla, (_, bir) => `${bir} ${h}${ad}`);
  };
  return { ...p, dunya: maddesiz(p.dunya, yatan), sahneler: p.sahneler.map((x, i) => (typeof x?.prompt === "string" ? { ...x, prompt: yaz(x.prompt, i) } : x)) };
}, ham);
// "She hammers the thick hemp rope into the crack" (134. deneme): olay "tokmakla" diyor, elinde alet yok; model yumruğuyla vuran kadın çizer.
const ALETSIZ_CAKAN = K.i`^((?:[^.]{0,60}?,\s+)?(?:he|she)\s+(?:\w+ly\s+)?(?:hammers|pounds)\s+(?:the|a|an|his|her)\s+(?:(?!with\b)[\w'’-]+\s+){0,5}?(?:rope|hemp|cotton|oakum|fib(?:er|re)s?|cloth|wedges?|pegs?|plugs?|stakes?|posts?|poles?|nails?|planks?|boards?|dowels?|joints?|corks?|strips?|leather))(\s+(?:down\s+)?(?:into|between)\s+(?:the|a|an|his|her)\s)`;
export const tokmakla = (p) =>
  !dolu(p) ? p : her(p, (m) => (/\b(?:mallet|hammer(?!s|ing|ed)|sledgehammer|stone|rock|fists?|mace|axe|palms?|knuckles)\b/i.test(m) ? m : cumleler(m).map((x) => x.replace(ALETSIZ_CAKAN, (_, bas, son) => `${bas} with a ${/nails?$/i.test(bas) ? "hammer" : "wooden mallet"}${son}`)).join(" ")));
// "Palm-sized thickness" yazılan halat (134. deneme) kol kalınlığında çizilir, çatlağa sığmaz.
export const ipKalinligi = (p) => (typeof p?.nesne?.tarif === "string" && /\b(?:rope|cord|twine|string|yarn|line)\s*$/i.test(String(p.nesne.ad || "")) ? { ...p, nesne: { ...p.nesne, tarif: p.nesne.tarif.replace(/\b(?:palm|hand|fist)-sized\s+(?:in\s+)?(?:thickness|diameter|width)\b/gi, "about as thick as a thumb").replace(/\b(?:in\s+)?arm-(?:long|length)\s+(?:segments|pieces|sections|lengths)\b/gi, "several paces long") } } : p); // dalın üstünden aşan halat "arm-long segments" değildir (135. deneme)
// Dünya "The ocean lies on the left" derken sahne "The boat floats on the left, the ocean on the right" diyordu (134. deneme): deniz sahneden sahneye yer değiştirir. Yanı dünyayla çelişen cümle dünyaya uyar.
const YAN_CUMLESI = K.i`^The\s+(?:[\w-]+\s+){0,3}?([a-z]+)(?:\s+(?:\w+ly\s+)?(?:is|lies|stands|sits|floats|rests|looms|stretches|remains|are|lie|stand))?\s+(?:on|to)\s+the\s+(left|right),?\s+(?:and\s+|with\s+)?the\s+(?:[\w-]+\s+){0,3}?([a-z]+)(?:\s+(?:is|lies|stands|sits|floats|rests|looms|stretches|remains|are|lie|stand))?\s+(?:on|to)\s+the\s+(left|right)\.$`;
export const yanlariUyan = (p) => {
  if (!dolu(p) || typeof p.dunya !== "string") return p;
  const yan = new Map([...p.dunya.matchAll(/\b([a-z]+)\s+(?:is|lies|stands|sits|rests|looms|stretches|rises|are|lie|stand|rise|stretch)\s+(?:on|to)\s+the\s+(left|right)\b/gi)].map((x) => [x[1].toLowerCase(), x[2].toLowerCase()]));
  return !yan.size ? p : { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt !== "string" || String(x.yer || "").trim() ? x : { ...x, prompt: cumleler(x.prompt).map((c) => {
    const m = c.match(YAN_CUMLESI);
    if (!m || m[2].toLowerCase() === m[4].toLowerCase()) return c;
    const iki = [[m[1], m[2]], [m[3], m[4]]].map(([ad, y]) => (yan.has(ad.toLowerCase()) ? yan.get(ad.toLowerCase()) === y.toLowerCase() : null));
    return iki.includes(false) && !iki.includes(true) ? c.replace(/\b(left|right)\b/gi, (y) => (/left/i.test(y) ? "right" : "left")) : c;
  }).join(" ") })) };
};
// Uçan uçurtmanın ipi yazılmayınca model onu elden kopuk, kendi başına süzülür çiziyor: ip elden uçurtmaya gerili görünür.
const KOPAN_UCURTMA = K.i`\bkite\b[^.;]*\b(?:away|free|loose|lost|out\s+of\s+(?:his|her|the)\s+(?:[\w'’-]+\s+){0,2}?(?:hands?|reach|grip|sight))\b|\b(?:string|line)\b[^.;]*\b(?:snaps?|breaks|slips|tears)\b`;
export const ucurtmaIpi = (p, konu = "") =>
  !dolu(p) || p.sahneler.some((x) => KOPAN_UCURTMA.test(String(x?.prompt || ""))) || !/(?<!\p{L})uçurtma/iu.test(String(konu)) || /\b(?:drone|balloon)\b/i.test(String(p.nesne?.ad || "")) ? p : her(p, (m) => {
    const c = cumleler(m), at = c.findIndex((x) => new RegExp(`\\bkite\\b[^.;]*\\b${HAVALANIR}\\b`, "i").test(x));
    if (at < 0 || c.some((x) => /\b(?:string|line|rope|cord)\b[^.;]*\b(?:taut|tight|stretch\w*|runs?|leads?|connect\w*|up\s+to\s+the\s+(?:[\w-]+\s+){0,2}kite)\b|\b(?:taut|tight)\s+(?:[\w-]+\s+)?(?:string|line|rope|cord)\b/i.test(x)) || /\b(?:snapped|broken|cut|torn)\s+(?:string|line)\b|\bkite\b[^.;]*\b(?:breaks|tears)\s+(?:free|loose|away)\b/i.test(m)) return m;
    const veren = c.map((x) => x.match(/\b(?:handing|passing|giving|hands|passes|gives|placing|places)\s+[^.;,]*?\b(?:string|line|cord|rope|spool|reel)\b[^.;,]*?\b(?:to|into)\s+(the\s+(?:[\w-]+\s+){0,3}?[a-z]+)(?:'s\s+hands?)?(?=[,.;]|$)/i)?.[1]).find(Boolean);
    return [...c.slice(0, at + 1), `The taut string runs from ${veren ? `${veren}'s` : /^(?:she|her)\b/i.test(c.find((x) => /^(?:he|she)\b/i.test(x)) || "") ? "her" : "his"} hands up to the kite.`, ...c.slice(at + 1)].join(" ");
  });
// "He runs from right to left toward the kite, handing the string to the little son" (130. deneme): koşarak verilen ip çizilemez, kamera da koşan adama kilitlenir. Eline bir şey veren, verdiği kişinin yanında durur.
const KOSARKEN_VERIR = K.i`^((?:[^.]{0,60}?,\s+)?(?:he|she))\s+(?:\w+ly\s+)?(?:runs|races|sprints|rushes|hurries|jogs|dashes|walks|strides)\b[^.;,]*,\s+(?:\w+ly\s+)?(handing|passing|giving|offering)\s+((?:the|his|her|an?)\s+[^.;,]*?)\s+to\s+(the\s+[^.;,]*?)(?=[,.;]|$)`;
export const dururkenVerir = (p) =>
  !dolu(p) ? p : her(p, (m) => {
    const y = cumleler(m).map((x) => x.replace(KOSARKEN_VERIR, (_, kim, veriyor, ne, kime) => `${kim} reaches out and ${{ handing: "hands", passing: "passes", giving: "gives", offering: "offers" }[veriyor.toLowerCase()]} ${ne} to ${kime}, the two of them standing close together`)).join(" ");
    return y === m ? m : y.replace(/(^|[.!?]\s+)[^.!?]*\btracking\s+shot\b[^.!?]*(?=[.!?]|$)/i, "$1Medium wide shot, eye-level, gentle push-in, both of them in the frame"); // çekim koşan adama göre seçilmişti
  });
// "Dizlerine serilen yırtık ağı gerip düğüm atar", karede yalnız "He pulls the torn net taut" (222. deneme): ağ dizinde değil havada ya da tezgâhta çiziliyordu. Dizinde iş gören oturur, iş dizlerinin üstündedir.
const DIZDE = K.u`(?<!\p{L})diz(?:ler)?(?:ine|inde|indeki|inin\s+üst(?:ü|ün)(?:ne|nde|ndeki|deki))(?!\s+kadar)(?!\p{L})`, DIZDE_SERILI = [["(?:balık\\s+)?ağ", "nets?"], ["yorgan", "quilt"], ["battaniye", "blanket"], ["kazak|kazağ|hırka", "sweater|cardigan"], ["atkı", "scarf"], ["kumaş|bez", "fabric|cloth"], ["gömle[kğ]", "shirt"], ["ceket", "jacket"], ["elbise|gelinlik", "dress|gown"], ["yelken", "sail"], ["örgü", "knitting"]],
  DIZDE_DURAN = [["ayakkabı|çizme|bot", "shoes?|boots?"], ["kitap|kitab", "book"], ["defter", "notebook"], ["albüm", "album"], ["kutu", "box"], ["sepet", "basket"], ["çanta", "bag"], ["davul", "drum"], ["uçurtma", "kite"], ["bez bebek|oyuncak", "doll|toy"]];
const OTURMAZ = K.i`\b(?:stands?|standing|walks?|walking|runs?|running|leans?\s+over)\b`;
export const dizdekiEsya = (p) =>
  !dolu(p) ? p : her(p, (m, i, x) => {
    const olay = String(x?.olay || "").toLocaleLowerCase("tr"), c = cumleler(m), o = c[0]?.match(/^(He|She)\b/);
    if (!o || !DIZDE.test(olay) || /\b(?:knees?|lap|thighs?)\b/i.test(m) || OTURMAZ.test(m)) return m;
    const bul = (liste) => { for (const [tr, en] of liste) { const k = new RegExp(`(?<!\\p{L})(?:${tr})`, "u").test(olay) && m.match(new RegExp(`\\b(?:the|a|an|his|her)\\s+((?:[\\w-]+\\s+){0,2}?(?:${en}))\\b`, "i")); if (k) return k[1]; } return ""; };
    const serili = bul(DIZDE_SERILI), duran = serili || bul(DIZDE_DURAN), onun = o[1] === "She" ? "her" : "his";
    if (!duran) return m;
    return [`${c.some((y) => /^(?:he|she)\b/i.test(y) && COKTU.test(y)) ? "The" : `${o[1]} sits on a low stool, the`} ${duran} ${serili ? "spread across" : "resting on"} ${onun} knees.`.replace(/^The (.*?) (spread|resting) /, (_, a, b) => `The ${a} ${b === "spread" ? "is spread" : "rests"} `), ...c].join(" ");
  });
// "Third character: torun, a newborn infant", "over the sleeping torun" (228. deneme): görüntü modeli Türkçe sözü tanımaz, bebek yerine ne çizeceği belirsizdir. Ad İngilizcesiyle yazılır.
const TURKCE_KISI = [["kız\\s+kardeş(?:i)?|kiz\\s+kardes", () => "sister"], ["erkek\\s+kardeş(?:i)?|erkek\\s+kardes", () => "brother"], ["torun(?:u|unu|unun)?", (t) => (/\b(?:newborn|infant|baby)\b/i.test(t) ? "baby" : /\bboy\b/i.test(t) ? "grandson" : /\bgirl\b/i.test(t) ? "granddaughter" : "grandchild")], ["bebek|bebeği", () => "baby"], ["dede(?:si)?", () => "grandfather"], ["nine(?:si)|babaanne(?:si)?|anneanne(?:si)?|büyükanne(?:si)?", () => "grandmother"], ["annesi", () => "mother"], ["baba(?:sı)?", () => "father"], ["kardeş(?:i)?|kardes", (t) => (/\b(?:girl|woman)\b/i.test(t) ? "sister" : "brother")], ["komşu(?:su)?|komsu", () => "neighbor"], ["çırak|çırağı|cirak", () => "apprentice"], ["çocuk|çocuğu|cocuk", (t) => (/\bgirl\b/i.test(t) ? "girl" : /\bboy\b/i.test(t) ? "boy" : "child")], ["oğlu|oğlan|oglan", () => "boy"], ["kızı|kız", () => "girl"], ["kadın|kadin", () => "woman"], ["kedi(?:si)?", () => "cat"], ["köpek|köpeği|kopek", () => "dog"]];
// "the Baba Yaga", "the Ali Baba" (denetim, #991) özel addır: içinde listede olmayan büyük harfli söz varsa dokunulmaz. "komsu kadin" iki söz de çevrilir.
const TURKCE_SIFAT = [["küçük|kucuk", "little"], ["yaşlı|yasli|ihtiyar", "old"], ["genç|genc", "young"]], SOZ = (tr) => new RegExp(`(?<![\\p{L}'’-])(?:${tr})(?![\\p{L}'’-])`, "iu");
export const turkceAdli = (p) => {
  if (!dolu(p)) return p;
  return ["ikinci", "ucuncu"].reduce((q0, alan) => {
    const yalin = String(q0[alan]?.ad || "").replace(/^(?:the|an?)\s+/i, "");
    if (!TURKCE_KISI.some(([tr]) => SOZ(tr).test(yalin)) || yalin.split(/\s+/).some((z) => /^\p{Lu}/u.test(z) && ![...TURKCE_KISI, ...TURKCE_SIFAT].some(([tr]) => SOZ(tr).test(z)))) return q0;
    return [...TURKCE_KISI, ...TURKCE_SIFAT].reduce((q, [tr, en]) => {
      const ad = String(q[alan].ad), soz = ad.match(SOZ(tr))?.[0];
      if (!soz) return q;
      const yeni = typeof en === "function" ? en(String(q[alan].tarif || "")) : en, cevir = (t) => (typeof t === "string" ? t.replace(new RegExp(`(?<![\\p{L}'’-])${soz}(?![\\p{L}-])`, "giu"), yeni) : t), sade = cevir(ad).replace(/^(?:the|an?)\s+/i, "");
      return { ...q, [alan]: { ...q[alan], ad: `the ${sade.toLowerCase()}`, tarif: cevir(q[alan].tarif) }, dunya: cevir(q.dunya), sahneler: q.sahneler.map((s) => ({ ...s, prompt: cevir(s?.prompt) })) };
    }, q0);
  }, p);
};
// "She weaves the navy blue yarn through silver knitting needles ... The wooden rocking chair stands in the background" (228. deneme): nine ayakta örgü örüyor, ipi çekerken kamera yanında yürüyordu. Örgü, tığ, nakış oturarak yapılır.
const ORGU_GIYSI = "sweater|cardigan|jumper|pullover|scarf|hat|cap|beanie|gloves?|mittens?|shawl|vest|socks?|stockings?|coat|dress|poncho|hood", OTURARAK_IS = tembel(() => new RegExp(`\\b(?:knits|crochets|embroiders|darns|(?:knitting|crocheting|embroidering|darning)(?!\\s+(?:[\\w-]+\\s+)?(?:${ORGU_GIYSI})\\b)|knitting\\s+needles?|crochet\\s+hook)\\b`, "i")), YUN_IPLIK = tembel(() => new RegExp(`\\byarn\\b(?!\\s+(?:[\\w-]+\\s+)?(?:${ORGU_GIYSI})\\b)`, "i")), ORGU_OLAYI = K.u`(?<!\p{L})(?:örgü(?!\p{L}*\s+(?:\p{L}+\s+)?(?:kaza[kğ]|hırka|atkı|bere|şapka|eldiven|yele[kğ]|çora[pb]|şal|elbise|palto|ceket|giy))|şiş(?:ler|i|le)|tığ|nakış|ör(?:er|üyor|erek|erken|üp|en)(?!\p{L})|kaza(?:k|ğ)\p{L}*\s+(?:\p{L}+\s+){0,3}?(?:ip|sök))`, AYAKTA_IS = K.i`\b(?:stands?|standing|walk\w*|run(?:s|ning)?|kneel\w*|crouch\w*|squat\w*|sits?|sitting|seated|lies|lying|leans?\s+over|machine|loom|shop\s+window)\b`;
const OTURAK = K.i`\b(?:the|an?)\s+((?:[\w-]+\s+){0,2}?(?:rocking\s+chair|armchair|chair|sofa|couch|stool|bench))\b`, KUCAGINDA = K.u`(?<!\p{L})kuca(?:ğında(?:ki)?|ğına\s+(?:al|yatır|koy)\p{L}*)(?!\p{L})`;
// "Kucağında bebekle yanan evden kaçar", "She runs out of the burning house holding the baby" (denetim, #991): dizde yatan bebek yalnız yerinde duran işte yazılır. Koşan, bebeği uzatan, annesine veren oturmaz.
const DURAN_KUCAK = K.u`(?<!\p{L})(?:ört(?!ül)|otur|salla(?!n)|ninni|uyut|uyuyan|emzir|besle|okşa|koltu[kğ]|sandalye|beşi[kğ])\p{L}*`, KUCAKTAN_VERIR = K.i`\b(?:stands?|standing|walk\w*|r[ua]n(?:s|ning)?|rush\w*|hurr\w*|flees?|fleeing|escap\w*|climb\w*|sprint\w*|steps?|stepping|leap\w*|jump\w*|emerg\w*|kneel\w*|crouch\w*|crawl\w*|rid(?:es?|ing)|hands?\s+(?:the|her|him)|giv(?:es|ing)|pass(?:es|ing)|offer\w*|plac(?:es|ing)|lay(?:s|ing)|lower\w*|reach\w*)\b`;
export const orerkenOturur = (p) => !dolu(p) ? p : her(p, (m, i, x) => {
  const c = cumleler(m), o = c[0]?.match(/^(He|She)\b/)?.[1], olay = String(x?.olay || "").toLocaleLowerCase("tr"), is = c.filter((z) => !KAMERALI.test(z) && /^(?:He|She|His|Her)\b/.test(z)).join(" "), onun = o === "She" ? "her" : "his";
  if (!o || x?.yer && /^Elsewhere/i.test(x.yer)) return m;
  const orer = (OTURARAK_IS.test(is) || (YUN_IPLIK.test(is) && ORGU_OLAYI.test(olay))) && !AYAKTA_IS.test(is), bebek = KUCAGINDA.test(olay) && DURAN_KUCAK.test(olay) && !KUCAKTAN_VERIR.test(is) && !/\b(?:lap|arms?|cradl\w*|carr\w*|knees)\b/i.test(is) && is.match(/\b(?:the|a|an|his|her)\s+(?:[\w-]+\s+){0,2}?(baby|infant|newborn)\b/i)?.[1];
  if (!orer && !bebek) return m;
  const koltuk = `${p.dunya || ""} ${m}`.match(OTURAK)?.[1]?.toLowerCase(), sandalye = koltuk ? `the ${koltuk}` : "a low wooden chair", oturur = /\b(?:sits?|sitting|seated)\b/i.test(is);
  const kalan = c.filter((z) => !koltuk || !new RegExp(`^The\\s+${koltuk}\\s+(?:stands|sits|is|rests)\\b`, "i").test(z)).map((z) => (KAMERALI.test(z) && /\btracking\s+shot\b|\bat\s+walking\s+speed\b/i.test(z) ? "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame." : bebek ? z.replace(new RegExp(`\\b(${bebek})\\s+(?:lying\\s+|sleeping\\s+)?(?:on|in)\\s+the\\s+(?:[\\w-]+\\s+){0,2}?(?:chair|armchair|bed|cradle|crib|sofa|couch|bench)\\b`, "i"), `$1 in ${onun} lap`) : z));
  const ek = bebek && !kalan.some((z) => /\blap\b/i.test(z)) ? [`The ${bebek} lies cradled in ${onun} lap.`] : [];
  return [kalan[0], ...(oturur || AYAKTA_IS.test(is) ? [] : [`${o} sits ${/sofa|couch|stool|bench/.test(sandalye) ? "on" : "in"} ${sandalye}${orer ? `, the ${/\byarn\b/i.test(is) ? "yarn" : "work"} in ${onun} lap` : ""}.`]), ...ek, ...kalan.slice(1)].join(" "); // iş ilk cümlede kalır
});
// Yakın çekimde iğneyle dikilen uçurtma aynı sahnede "remains motionless on the ground": eller yüzün yanında, iş yerde kalıyordu. Dikilen, yamanan eşya dizlerinin üstündedir.
const DIKER = K.i`^(?:[^.]{0,60}?,\s+)?(?:he|she)\s+(?:\w+ly\s+)?(?:(?:pulls|pushes|threads|guides|draws|drives|slides|works|moves|passes)\s+(?:the|a|an|his|her)\s+(?:[\w-]+\s+){0,3}?(?:needle|thread)|sews|stitches|patches|mends|darns)\b`;
export const dizindekiIs = (p) => {
  const son = String(p?.nesne?.ad || "").match(/([a-z]{3,})\s*$/i)?.[1];
  if (!dolu(p) || !son || /\b(?:door|sail|net|tent|boat|carpet|rug|wall|roof|saddle|horse)s?\b/i.test(son)) return p;
  const yerde = new RegExp(`^(the\\s+(?:[\\w-]+\\s+){0,3}?${son})\\s+(?:lies|rests|remains|stays|sits)\\s+(?:(?:motionless|still|flat|quietly|silently)\\s+)*on\\s+the\\s+(?:[\\w-]+\\s+)?(?:ground|floor|grass|earth|sand|dirt)(?=[,.;]|$)`, "i");
  return her(p, (m) => { const c = cumleler(m); return c.some((x) => DIKER.test(x)) ? c.map((x) => x.replace(yerde, (_, ad) => `${ad} lies across ${/\b(?:she|her)\b/i.test(m) ? "her" : "his"} knees`)).join(" ") : m; });
};
// "She pulls a silver needle through the thick weave of the ancient rug" (51. deneme), "through the inner layers of the torn blanket" (75. deneme): duruşu yazılmayan kişi koca kilimi ayakta, havada dikiyordu. Büyük kumaş oturanın dizlerine serilir.
const SERILEN_KUMAS = K.i`\b(?:the|an?|his|her)\s+((?:[\w-]+\s+){0,3}?(?:rug|carpet|kilim|blanket|quilt|sail|sailcloth|tapestry|tent|curtain|flag|bedspread|parachute))\b(?!['’]s)`, DURUS_BELLI = K.i`\b(?:sit|sat|seat|kneel|knelt|crouch|squat|stand|walk|r[ua]n|climb|hang|hung|lie|lay|lying|hunch|spread|drape|wrap|lean(?:s|ing)?\s+(?:over|against|on)|lap|knee|thigh|loom|machine|table|bench|workbench|counter|floor|ground|deck|mast|wall|pole|ladder|chair|stool|bed)(?:s|es|ing|ed|ting)?\b`;
export const serilenKumas = (p) => (!dolu(p) ? p : her(p, (m, i, x) => {
  const c = cumleler(m), o = c[0]?.match(/^(?:\w+ly,\s+|[A-Z][a-z]+,\s+)?(he|she)\b/i)?.[1]?.toLowerCase(), is = c.filter((z) => !KAMERALI.test(z)).filter((z) => !/^The\s+[^.]*\b(?:background|corner|visible|stands\s+on\s+the\s+(?:left|right))\b/i.test(z)).join(" ");
  const kumas = o && DIKER.test(c[0]) && !/\b(?:on|onto|over|around|against|under|beside)\s+(?:the|an?|his|her)\b/i.test(c[0]) && c[0].match(SERILEN_KUMAS)?.[1];
  if (!kumas || DURUS_BELLI.test(is) || /^Elsewhere/i.test(x?.yer || "") || /\b(?:sewing\s+machine|loom)\b/i.test(p.dunya || "")) return m;
  const ic = /^(?:the\s+)?(?:interior|inside)\b/i.test(String(x?.yer || p.dunya || "").trim());
  return [c[0], `${o === "she" ? "She" : "He"} sits on ${ic ? "a low stool" : "the ground"}, the ${kumas.replace(/^(?:inner|outer|thick|heavy)\s+(?:layers?|weave|folds?)\s+of\s+the\s+/i, "")} spread over ${o === "she" ? "her" : "his"} knees.`, ...c.slice(1).map((z) => (KAMERALI.test(z) && /\btracking\s+shot\b/i.test(z) ? "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame." : z))].join(" ");
}));
// "Yırtılan uçurtmayı kendi gömleğinden kestiği kumaşla yamar" filminde makas "snip through the precious fabric" diyordu: nereden kesildiği görünmez, seyirci bedeli anlamaz.
// Kesilen nakış da adamın kolunda ikinci kez durur: yamaya geçtiği sahneden önce kolundadır, sonra yalnız yamadadır.
const KENDI_KUMASI = K.u`(?<!\p{L})kendi\s+(gömle|palto|ceke|hırka|elbise|ete|şal|önlü)\p{L}*\s+(?:\p{L}+\s+)?(?:kes|yırt|sök)`;
/** "Kendi gömleğinden kestiği kumaş, oğluna aldığı doğum günü hediyesiydi" (130. deneme): sırtındaki gömlek oğluna alınmış hediye olamaz, oğlundan gelmiştir. */
export const TERS_HEDIYE = 'kahramanın kendi giysisi başkasına aldığı hediye olamaz ("oğluna aldığı hediyeydi" değil "oğlunun ona aldığı hediyeydi")';
const BASKASINA_ALDIGI = K.iu`(?<!\p{L})(?!ona\s)\p{L}+(?:na|ne|ya|ye)\s+(?:al|yap|dik|ör|hazırla)\p{L}*(?:dığı|diği|duğu|düğü|tığı|tiği|ttığı|ttiği)\s+[^.!?]*hediye`;
export const tersHediye = (son, konu = "") => KENDI_KUMASI.test(String(konu).toLocaleLowerCase("tr")) && BASKASINA_ALDIGI.test(String(son || "").toLocaleLowerCase("tr"));
// "He looks down at the small object" (25), "eyes fixed on the heavy object" (50), "creating a small structure" (137. deneme): adsız eşya model için ikinci, tanımsız bir şeydir. Sahnede ana eşya zaten varsa
// sözü edilen odur; malzemesi tarifte geçen, elinde biçimlenen şey de ana eşyanın kendisidir.
const ADSIZ_ESYA = tembel(() => new RegExp(`\\b(?:the|this|that)\\s+(?:${SIFAT_SOZU}\\s+){0,3}?(?:object|item)\\b(?!['’-])`, "gi"));
const ADSIZ_YAPI = tembel(() => new RegExp(`\\b(?:creat|form|build|shap|mak)ing\\s+an?\\s+(?:${SIFAT_SOZU}\\s+){0,3}?(?:structure|shape|form|object|item)\\b(?!['’-])`, "i"));
const BICIMLEYEN = K.i`^(?:[^.]{0,60}?,\s+)?(?:he|she)\s+(?:\w+ly\s+)?(?:weaves|braids|plaits|knits|carves|whittles|assembles|builds|molds|shapes|folds|sews)\s+([^.;]*)`;
export const adsizEsya = (p) => {
  const ham = dolu(p) && typeof p.nesne?.ad === "string" ? p.nesne.ad.trim() : "", son = ham.match(/([a-z]{3,})$/i)?.[1];
  if (!son || /^(?:object|item|structure|thing)$/i.test(son)) return p;
  const ad = /^(?:the|his|her|their|an?)\s/i.test(ham) ? ham.replace(/^an?\s/i, "the ") : `the ${ham}`, gecer = new RegExp(`\\b${son}\\b`, "i"), tarif = `${ham} ${p.nesne.tarif || ""}`.toLowerCase().match(/[a-z]{4,}/g) || [];
  return her(p, (m) => {
    if (gecer.test(m)) return cumleler(m).map((c) => (gecer.test(c) ? c : c.replace(ADSIZ_ESYA, (x) => (/^[A-Z]/.test(x) ? ad[0].toUpperCase() + ad.slice(1) : ad)))).join(" ");
    const is = m.match(BICIMLEYEN)?.[1];
    return is && ADSIZ_YAPI.test(m) && (is.toLowerCase().match(/[a-z]{4,}/g) || []).some((x) => tarif.includes(x)) ? m.replace(ADSIZ_YAPI, `shaping ${ad}`) : m;
  });
};
// "She weaves the thin willow twigs ... The twigs snap and bend" (137. deneme): örülen dal kırılmaz, eğilir.
const ORER = K.i`^(?:[^.]{0,60}?,\s+)?(?:he|she)\s+(?:\w+ly\s+)?(?:weaves|braids|plaits)\b`, KIRILAN_DAL = K.gi`\b((?:twigs|branches|reeds|stems|stalks|fibers|strands|rushes)\s+)(?:snap|crack|break)\s+and\s+(?=(?:bend|flex|curve)\b)`;
export const orulenDal = (p) => (dolu(p) ? her(p, (m) => (ORER.test(m) ? m.replace(KIRILAN_DAL, "$1") : m)) : p);
// "The heavy stone gate stands on the left, the massive arched stone entrance is on the right" (114. deneme): açılan kapı ile kentin girişi aynı şeydir, karede iki kapı dururdu;
// üstelik "toward the entrance" yüzünden kapıyı iten adamın yönü öteki yana çevriliyordu. Mağara, metro, çadır girişi başka yerdir, kalır.
const KAPI_YANI = K.i`\bthe\s+(?:[\w-]+\s+){0,4}?(?:gates?|doors?)\s+(?:is|are|stands?|lies?)\s+on\s+the\s+(left|right)\b`;
const GIRIS_YANI = K.i`(^|[.;,]\s+)(?:and\s+)?the\s+(?:(?:massive|huge|heavy|arched|stone|wooden|iron|old|ancient|large|tall|narrow|grand|main|dark|city|crumbling|weathered),?\s+){0,4}(?:entrance|entryway|archway|doorway|gateway|portal)\s+(?:is|stands?|lies?)\s+on\s+the\s+(left|right)(?=\s*(?:[.;,]|$))`;
export const tekKapi = (p) => {
  const k = typeof p?.dunya === "string" && p.dunya.match(KAPI_YANI), g = k && p.dunya.match(GIRIS_YANI);
  if (!g || g[2].toLowerCase() === k[1].toLowerCase()) return p;
  const kalan = p.dunya.replace(GIRIS_YANI, (_, b) => (/[.;]/.test(b) ? "\u0001" : "")).replace(/\u0001\s*[,;]\s*(?:and\s+)?/, ". ").replace("\u0001", "").replace(/^[.;,]\s*/, "").replace(/(^|[.!?]\s+)([a-z])/g, (_, b, h) => b + h.toUpperCase());
  return { ...p, dunya: kalan };
};
// "A small pair of glowing amber cat eyes peeks from a corner in the distance" (82. deneme): film "o ses aç bir kedininmiş" diye bitiyor, ilk karede bütün kedi tarifiyle çizilip sürprizi söylüyordu.
// Karanlıkta parlayan göz son sahneden önce kimin gözü olduğunu söylemez; hayvan o sahnede zaten görünüyorsa kalır.
const HAYVAN_GOZU = K.gi`\b((?:glowing|gleaming|shining|glinting)\s+(?:[a-z]+\s+){0,2}?|pair\s+of\s+(?:[a-z]+\s+){0,3}?)(cat|dog|fox|wolf|owl|bear|lion|tiger|panther|raccoon|rat|mouse|horse)(?:['’]s)?\s+(?=eyes\b)`;
export const gizliGoz = (p) => (dolu(p) ? her(p, (m, i) => {
  if (i >= p.sahneler.length - 1) return m;
  const adlar = [...m.matchAll(HAYVAN_GOZU)].map((x) => x[2].toLowerCase());
  return adlar.length && !adlar.some((ad) => new RegExp(`\\b${ad}s?\\b`, "i").test(m.replace(HAYVAN_GOZU, "$1"))) ? m.replace(HAYVAN_GOZU, "$1") : m;
}) : p);
// "Thick white smoke billows from the engine, obscuring the view" (83. deneme): söz harfiyle uygulanınca bütün kareyi duman kaplar.
const GORUSU_KAPATAN = K.gi`,?\s+(?:partially\s+|completely\s+|almost\s+)?(?:obscuring|blocking|hiding|blocking\s+out)\s+(?:the|his|her|our)\s+(?:whole\s+|entire\s+)?(?:view|vision|line\s+of\s+sight)(?=[.,;])`;
export const gorusAcik = (p) => (dolu(p) ? her(p, (m) => m.replace(GORUSU_KAPATAN, "")) : p);
// "The broken window lies on the left" ve ilk sahnede "Shards of glass explode outward" (84. deneme): cam zaten kırık yazılınca topun kırdığı görünmez. Kırılma filmin içindeyse dünya sağlam hâlini söyler;
// sonraki sahnelerden biri kırığı kendisi söylemiyorsa cam yeniden sağlam çizilirdi, o zaman dokunulmaz.
const KIRIK_DUNYA = K.i`\b(the\s+)(?:broken|shattered|smashed|cracked)\s+((?:[a-z]+\s+){0,2}?(window|glass|mirror|vase|pot|jar|jug|bottle|plate|bowl))\s+(?:lies|stands|sits|is)(?=\s+(?:on|to|at|in)\s+the\b)`, KIRILMA = K.i`\b(?:shatters?|explodes?|bursts?|smash(?:es)?|splinters?|cracks?\s+(?:apart|open))\b`, KIRIGI = K.i`\b(?:broken|shattered|smashed|cracked|jagged|shards?|fragments?|splinters?)\b`;
export const kirilanDunya = (p) => {
  const m = typeof p?.dunya === "string" && dolu(p) && p.dunya.match(KIRIK_DUNYA);
  if (!m) return p;
  const metin = p.sahneler.map((x) => String(x?.prompt || "")), an = metin.findIndex((x) => KIRILMA.test(x) && new RegExp(`\\b(?:${m[3]}|glass|shards?)\\b`, "i").test(x));
  return an < 0 || an === metin.length - 1 || !metin.slice(an + 1).every((x) => KIRIGI.test(x)) ? p : { ...p, dunya: p.dunya.replace(KIRIK_DUNYA, "$1$2 is") };
};
// "weaving the wooden shuttle through the loops ... eyes fixed on the widening gap": kapanan delik aynı anda büyüyemez, model ağı yırtılırken çizer.
const KAPATAN = K.i`\b(?:weav|sew|stitch|mend|patch|darn|knot)(?:s|es|ing|ning)?\b`, BUYUYEN_DELIK = K.gi`\b(?:widening|growing|expanding)\s+(?=(?:gap|hole|tear|rip|split)\b)`;
export const kapananDelik = (p) => (dolu(p) ? her(p, (m) => (KAPATAN.test(m) ? m.replace(BUYUYEN_DELIK, "") : m)) : p);
// "He runs toward the trapped creature" (273), "watching the creature breathe" (173. deneme): tilkinin adı varken "yaratık" denince ne çizileceği belirsizdir. Sahnede o hayvan varsa kendi adıyla anılır.
const HAYVAN_ADI = K.i`\b(dog|puppy|hound|cat|kitten|fox|wolf|goat|kid\s+goat|sheep|lamb|donkey|horse|foal|mule|camel|cow|calf|ox|buffalo|bear|cub|bird|seagull|gull|owl|owlet|pigeon|sparrow|eagle|crow|rabbit|hare|turtle|tortoise|seal|dolphin|whale|deer|fawn|hedgehog|squirrel|snail|dragon|monkey|elephant|parrot|gazelle|antelope|zebra|lion|lioness|tiger|leopard|cheetah|hyena|jackal|lynx|bull|boar|piglet|hen|chick|rooster|duck|duckling|swan|goose|stork|peacock|flamingo|hawk|falcon|frog|snake|crocodile|shark|bat|beaver|badger|raccoon|otter|mouse|hamster|gorilla|rhino|hippo|giraffe|panda|koala|kangaroo|penguin|dinosaur|mammoth|lizard|octopus)$`;
const ADSIZ_HAYVAN = tembel(() => new RegExp(`\\b((?:the|this|that)\\s+(?:${SIFAT_SOZU},?\\s+){0,3}?)(?:creature|animal|beast)\\b(?![-])`, "gi"));
const EVDEKI = K.i`^(?:dog|puppy|hound|cat|kitten|horse|foal|goat|lamb|calf|sheep|donkey|rabbit)$`, CARESIZ = K.i`\b(?:trapped|trembling|shivering|injured|wounded|frightened|exhausted|small|tiny|little|soaked)\s`;
/** Sahnenin son sözü: yan hayvan o sahnede adıyla geçiyorsa "the trapped animal" da odur. Kadroyu seçen kimKalir adsız söze baktığı için ondan SONRA çalışır. Evcil hayvanın filminde yalın "the creature" karşıdaki yaratık olabilir (#858), kalır. */
export const adsizHayvan = (metin, adlar) => {
  const hepsi = [...new Set(adlar.map((a) => String(a || "").trim().match(HAYVAN_ADI)?.[1].toLowerCase()).filter(Boolean))], ad = hepsi[0];
  const anan = new RegExp(`\\b${ad}\\b`, "i");
  if (hepsi.length !== 1 || !anan.test(metin)) return metin;
  // Aynı cümlede adı geçiyorsa ("pulling the fox close, their arms around the shivering animal") ikinci kez adıyla yazmak iki tilki çizdirir.
  return cumleler(metin).map((c) => (anan.test(c) ? c : c.replace(ADSIZ_HAYVAN, (x, bas) => (EVDEKI.test(ad) && !/animal$/i.test(x) && !CARESIZ.test(x) ? x : `${bas}${ad}`)))).join(" ");
};
// "Eyes fixed on the distant goal" (29), "eyes locked on the target" (3. deneme): soyut hedef çizilmez, karede nişan tahtası ya da kale belirir. Kişi ileriye bakar; ok atanın hedefi kalır.
const SOYUT_HEDEF = K.gi`\b((?:fixed|locked|focused|set|trained)\s+(?:\w+ly\s+)?)on\s+(?:the|his|her|their)\s+(?:(?:distant|final|only|far-off|ultimate)\s+){0,2}(goal|objective|destination|mission|target)\b(?=\s*(?:[,.;]|ahead\b|$))(?:\s+ahead\b)?`, NISANCI = K.i`\b(?:arrow|bow|archer|dart|sling|spear|rifle|gun|ball|net|goalpost|hoop|javelin|stone|axe|knife)s?\b`;
export const soyutHedef = (p) => (dolu(p) ? her(p, (m) => m.replace(SOYUT_HEDEF, (x, bakis) => (NISANCI.test(m) ? x : `${bakis}straight ahead`))) : p);
// "His face is a mask of pure determination" (3), "snapping like a whip" (44), "over the snail like an umbrella" (16. deneme): benzetilen şey de çizilir, yüzde maske, havada kırbaç belirir. "Shaped like a star" biçimdir, kalır.
const MASKE_YUZ = K.gi`\b(face\s+)(?:is|becomes|remains|turns\s+into)\s+an?\s+(?:[\w-]+\s+)?(?:mask|picture|portrait|study|map|canvas)\s+of\s+`;
const BENZETME = K.gi`(?<!\b(?:shaped|looks?|looking|formed|forms|carved|built|made|painted|designed|dressed|crafted|folded|cut|bent|curved|styled|decorated|something|much|nothing))\s+like\s+(?:an?|the)\s+(?:(?!(?:of|in|on|with|and|to)\b)[\w-]+\s+){0,2}?(?:whip|umbrella|bell|drum|statue|ghost|snake|serpent|arrow|bullet|feather|leaf|wave|blanket|cloak|curtain|stone|rock|knife|blade|lion|tiger|wolf|eagle|hawk|bird|spring|shield|shell|cocoon|layer|anchor|ribbon|flag|sail|mirror|jewel|diamond|star|lantern|torch|beacon|dancer|soldier|warrior|animal|beast|machine|clock|hammer|storm|river|flame|spider|web|net|cage|bridge|wall|tent|roof|crown|halo|mother|father|baby|child)\b(?=\s*[,.;]|\s+(?:in|over|through|against|around|above|across|as|while)\b|$)`;
export const benzetmesiz = (p) => (dolu(p) ? her(p, (m) => cumleler(m).map((c) => (KAMERALI.test(c) ? c : c.replace(MASKE_YUZ, "$1is tight with ").replace(BENZETME, (x, yer) => (/^(?:[\w'’-]+\s*){0,3}$/.test(c.slice(0, yer)) ? x : "")))).join(" ")) : p);
// "He pulls the new skin downward with both hands, ..., from left to right toward the workbench" (140. deneme): olduğu yerde deri geren kişi bir yere gitmez, yönü düşer.
const YERINDE_GEREN = K.i`^(?:[^.]{0,60}?,\s+)?(?:he|she)\s+(?:\w+ly\s+)?(?:pulls|stretches|draws|tugs|tightens)\s+(?:the|a|his|her)\s+(?:[\w-]+,?\s+){0,3}?(?:skin|leather|hide|drumhead|cloth|fabric|canvas|patch|straps?|thread|twine|cord)\b[^.]*?\b(?:downward|down|tight|taut|over)\b`;
const GIDIS_YONU = K.i`,?\s+from\s+(?:the\s+)?(?:left|right)\s+to\s+(?:the\s+)?(?:left|right)\b(?:\s+towards?\s+the\s+(?:[\w-]+\s*){1,3}(?=[,.]))?`;
export const yerindeGeren = (p) => (dolu(p) ? her(p, (m) => { const c = cumleler(m); return YERINDE_GEREN.test(c[0] || "") && GIDIS_YONU.test(c[0]) ? [c[0].replace(GIDIS_YONU, ""), ...c.slice(1)].join(" ") : m; }) : p);
// "He pulls the new skin downward with both hands" (140. deneme): davulun derisi "skin" yazılınca insan derisi de okunur. Yeni derisi gerilen davul da dünyada ve tarifte yırtık kalmaz.
const DAVUL_DERISI = K.gi`\b(the|a|this)\s+((?:(?!of\b|and\b|with\b|boy|girl|man|woman)[\w-]+,?\s+){0,3}?)(?:skin|hide|membrane)\b(?!\s*(?:pores|tones?|texture|of\s+(?:his|her|the\s+(?:boy|girl|man|woman)))\b)`;
const DELIK_DAVUL = "(?:broken|torn|punctured|pierced|ripped|damaged|tattered|split|burst|ruined)", YENI_DERI = K.i`\b(?:new|fresh|taut|tight|repaired|mended|stretched)\s+(?:[\w-]+,?\s+){0,2}?drumhead\b`;
export const davulDerisi = (p) => {
  if (!dolu(p) || !/\bdrum$/i.test(String(p.nesne?.ad || "").trim()) || typeof p.nesne.tarif !== "string") return p;
  const deri = (x) => x.replace(/\b(drum['’]s\s+)(?:skin|hide|membrane)\b/gi, "$1leather drumhead").replace(DAVUL_DERISI, (_, the, sifat) => `${the} ${sifat.replace(/\b(?:leather|animal|goat|cow)\b,?\s*/gi, "")}leather drumhead`);
  const q = her(p, deri), ilk = q.sahneler.findIndex((x) => YENI_DERI.test(String(x?.prompt || "")));
  if (ilk < 0) return q;
  const saglam = (x) => x.replace(new RegExp(`\\b${DELIK_DAVUL}\\s+(?=(?:[\\w-]+\\s+){0,2}?drum\\b)`, "gi"), ""), delik = new RegExp(`\\b${DELIK_DAVUL}\\b`, "i");
  const tarif = saglam(p.nesne.tarif).split(/,\s*(?:and\s+)?|\s+(?=with\s)/).filter((x) => !delik.test(x)).join(", ").replace(/[.\s]+$/, "");
  return { ...q, dunya: typeof p.dunya === "string" ? saglam(p.dunya) : p.dunya, nesne: { ...p.nesne, ad: saglam(p.nesne.ad), tarif: ilk || /drumhead/i.test(tarif) ? tarif : `${tarif.replace(/[\s,.;]+$/, "")}, topped with a pale leather drumhead` },
    sahneler: q.sahneler.map((x, i) => (i < ilk && typeof x?.prompt === "string" && !delik.test(x.prompt) ? { ...x, prompt: [cumleler(x.prompt)[0], "The drum's old leather drumhead is torn open.", ...cumleler(x.prompt).slice(1)].join(" ") } : x)) };
};
// Finalin olayı "çocuk ilk kez neşeyle el çırpar" (140. deneme): yazar bunu yalnız kamera cümlesine yazdı ya da hiç yazmadı, karede çocuk öylece duruyordu. Filmin karşılığı o tepkidir.
const TEPKILER = [[K.u`el(?:leri)?(?:ni|ini)?\s+çırp|alkışl`, K.i`\b(?:clap|applau)`, (o) => `clapping ${o} hands with joy`], [K.u`(?:sevinçle|neşeyle|mutlulukla)\s+(?:zıpl|sıçr|hopl)|(?<!\p{L})zıplar(?!\p{L})`, K.i`\b(?:jump|leap|hop|bounc)`, () => "jumping with joy"], [K.u`el(?:ini)?\s+sall`, K.i`\bwav(?:e|es|ing)\b`, (o) => `waving ${o} hand`]];
const DURAN_YANI = "\\s+(?:now\\s+)?(?:stands?|sits?|waits?|kneels?|is)\\s+(?:\\w+ly\\s+)?(?:beside|near|next\\s+to|close\\s+to|behind|in\\s+front\\s+of)\\s+(?:him|her|them|the\\s+[^,.;]{3,40})(?=\\.)";
export const tepkiyiYaz = (p) => {
  const y = p?.ikinci, son = String(y?.ad || "").trim().match(/([a-z]{3,})$/i)?.[1], tarif = String(y?.tarif || "");
  if (!dolu(p) || !son || !/\b(?:man|woman|boy|girl|child|toddler)\b/i.test(`${y.ad} ${tarif}`)) return p;
  const onun = /\b(?:girl|woman|daughter|sister|mother|grandmother|granddaughter)\b/i.test(`${y.ad} ${tarif}`) ? "her" : /\b(?:boy|man|son|brother|father|grandfather|grandson)\b/i.test(`${y.ad} ${tarif}`) ? "his" : "their";
  const kim = onun === "her" ? "kız|torun|kardeş|abla|çocu[kğ]|kadın|komşu|anne|nine" : "çocu[kğ]|oğl|oğul|torun|kardeş|delikanlı|adam|komşu|baba|dede|çırak";
  return her(p, (m, i, x) => {
    const olay = String(x?.olay || "").toLocaleLowerCase("tr"), t = TEPKILER.find(([tr]) => new RegExp(`(?<!\\p{L})(?:${kim})\\p{L}*\\s+(?:\\p{L}+\\s+){0,4}?(?:${tr.source})`, "u").test(olay));
    if (!t || cumleler(m).some((c) => !KAMERALI.test(c) && t[1].test(c))) return m;
    return m.replace(new RegExp(`((?:^|[.!?]\\s+)(?:The|His|Her)\\s+(?:[\\w-]+\\s+){0,3}?${son}${DURAN_YANI})`, "i"), `$1, ${t[2](onun)}`);
  });
};
/** "Bu sağlam düğüm, babadan kalan en değerli mirastır" (135. deneme): kahraman babanın kendisidir, miras ondan kalmış gibi okunur. */
export const KENDINDEN_KALAN = 'kahraman kendinden miras kalmış gibi okunan söz ("babadan kalan düğüm" değil "kendi babasından öğrendiği düğüm")';
export const kendindenKalan = (soz, konu = "") => {
  const kim = String(konu).toLocaleLowerCase("tr").match(/^(?:\p{L}+\s+){0,3}?(baba|anne|dede|nine|usta)(?!\p{L})/u)?.[1];
  return Boolean(kim) && new RegExp(`(?<!\\p{L})(?<!(?:kendi|öz)\\s)${kim}(?:dan|den)\\s+(?:kal|miras|geç)`, "u").test(String(soz || "").toLocaleLowerCase("tr"));
};
const GIYSI_ADI = { gömle: "shirt|tunic|blouse", palto: "coat|overcoat", ceke: "jacket|coat", hırka: "cardigan|sweater", elbise: "dress|gown", ete: "skirt", şal: "shawl", önlü: "apron" };
const KESILEN = K.i`\b((?:snip|cut|slice|tear|rip)(?:s|ping|ting|ing)?(?:\s+(?:through|into|along|away|off))?)\s+(?:the|a|an)\s+(?:[\w-]+\s+){0,3}?(?:fabric|cloth|linen|cotton|silk|material|embroidery)\b(?!\s+(?:of|from|on)\b)`;
const NAKISI = K.i`\s*[;,]\s*(?:and\s+)?(?:(?:the|his|her)\s+(?:shirt|tunic|blouse|coat|jacket|cardigan|dress|skirt|shawl|apron)\s+(?:features|has|bears|carries|shows)|with|featuring)\s+((?:an?|one)\s+[^;,.]*?\b(?:embroidery|embroidered\s+[\w-]+|motif|pattern|trim))\s+on\s+(?:the|his|her)\s+((?:(?:left|right|front|back)\s+)?(?:cuff|sleeve|hem|collar|pocket|shoulder|chest|side))(?=\s*[;,.]|\s*$)`;
const EKSIK_KUMAS = K.i`\s*(?:His|Her|The)\s+(?:[\w-]+\s+){0,3}?(?:shirt|tunic|blouse|coat|jacket|cardigan|sweater|dress|skirt|shawl|apron)\s+(?:has|is|shows)\s+(?:an?\s+)?(?:[\w-]+,?\s+){0,3}?(?:missing|cut|torn)\b[^.]*\.`;
export const kendiKumasi = (p, konu = "") => {
  const tr = String(konu).toLocaleLowerCase("tr").match(KENDI_KUMASI)?.[1], giysi = tr && String(p?.karakter || "").match(new RegExp(`\\b(${GIYSI_ADI[tr]})\\b`, "i"))?.[1].toLowerCase();
  if (!dolu(p) || !giysi) return p;
  const nakis = p.karakter.match(NAKISI), onun = /\b(?:she|her|woman|girl)\b/i.test(p.karakter) ? "her" : "his", kesik = p.karakter.match(EKSIK_KUMAS);
  // "cuts a large piece of fabric from the hem of her cobalt blue shirt" derken makas "through the sleeve" kesiyordu (262. deneme): yerini yazar söylediyse o yer kalır.
  const yazili = p.sahneler.map((x) => String(x?.prompt || "").match(new RegExp(`\\b(hem|sleeve|cuff|pocket|collar|front|back|side|edge)\\s+of\\s+(?:his|her)\\s+(?:own\\s+)?(?:[\\w-]+\\s+){0,3}?${giysi}\\b`, "i"))?.[1]).find(Boolean)?.toLowerCase();
  const yeri = nakis?.[2].toLowerCase() || yazili || (/dress|gown|skirt|shawl|apron/.test(giysi) ? "hem" : "sleeve");
  // "Her shirt has a missing triangular piece at the bottom hem" kesmeden önce de, keserken de eksiktir: eksik yer ancak kesildikten sonraki sahnelerde görünür.
  const kesen = kesik ? p.sahneler.findIndex((x) => /\b(?:cut|snip|tear|rip|slic)(?:s|ping|ting|ing|es)?\b/i.test(String(x?.prompt || ""))) : -1;
  const q0 = kesen < 0 ? p : { ...p, karakter: p.karakter.replace(kesik[0], "").trim(), sahneler: p.sahneler.map((x, i) => (i <= kesen || typeof x?.prompt !== "string" || new RegExp(`\\bmissing\\b|\\b${giysi}\\b|\\bclose-?up\\b`, "i").test(x.prompt) ? x : { ...x, prompt: [...cumleler(x.prompt).filter((z) => !KAMERALI.test(z)), `A piece is missing from the ${yeri} of ${onun} ${giysi}.`, ...cumleler(x.prompt).filter((z) => KAMERALI.test(z))].join(" ") })) };
  const q = her(q0, (m) => m.replace(KESILEN, (_, keser) => `${keser} the ${yeri} of ${onun} own ${giysi}`));
  const ilk = q.sahneler.findIndex((x) => /\bpatch(?:ed|es)?\b|\bscrap\b[^.;]*\b(?:over|against|onto)\b/i.test(String(x?.prompt || "")));
  if (!nakis || ilk < 1) return q;
  const cumle = `The ${yeri} of ${onun} ${giysi} carries ${nakis[1]}.`;
  return { ...q, karakter: q.karakter.replace(nakis[0], ""), sahneler: q.sahneler.map((x, i) => (i >= ilk || typeof x?.prompt !== "string" ? x : { ...x, prompt: [cumleler(x.prompt)[0], cumle, ...cumleler(x.prompt).slice(1)].join(" ") })) };
};

/** Konuyu da okuyan kurallar: (p, konu). ANLASILIR'dan sonra sırayla çalışır. */
// "The trainer ducks sharply to the left from right to left toward the training ring" (170. deneme): yön iki kez yazılınca model kişiyi iki yana birden götürür.
const CIFT_YON = K.gi`\bto\s+the\s+(left|right)\s+from\s+(?:right\s+to\s+left|left\s+to\s+right)\b`;
export const tekYon = (p) => her(p, (m) => m.replace(CIFT_YON, "to the $1"));
// "Genç boksör sert bir yumruk savururken antrenör yana kaçar" (170. deneme): prompt yalnız kaçanı anlatıyordu, karede dövüş yoktu. Vuran da kendi cümlesini alır, kamera ikisini yandan ve bütün görür.
const DOVUS_TR = K.u`(?<!\p{L})(?:dövüş|kavga(?!cı)|boks|düello|yumruklaş)\p{L}*`, HAMLE_TR = K.u`(?<!\p{L})(?:yumru[kğ]\p{L}*|hamle\p{L}*|savur\p{L}*|vur(?:ur|uyor|maya|an)|tekme\p{L}*|darbe\p{L}*)`, DURAN_HAMLE = K.u`(?<!\p{L})(?:dur(?:dur|ur|uyor)|indir(?:ir|ip|iyor)|bırak|vazgeç|vurmaz|savurmaz)\p{L}*`;
const VURAN = K.i`\b(?:punch|fists?\b[^.;]*\b(?:toward|past|at|through|swing)|swings?\b|jabs?\b|hooks?\b(?=\s+(?:toward|at|past))|throws?\s+an?\b|kicks?\b|lung(?:es|ing)\b|strikes?\s+(?:at|toward))`, KACAN = "(?:ducks?|dodges?|slips?\\s+(?:aside|sideways)|leans?\\s+(?:back|away|aside)|sidesteps?|steps?\\s+(?:back|aside|sideways)|blocks?|retreats?|weaves?|twists?\\s+(?:away|aside)|raises?\\s+(?:his|her|both)\\s+(?:[\\w-]+\\s+)?(?:arms?|forearms?|hands?|guard))";
export const dovusKaresi = (p, konu = "") => {
  const iki = String(p?.ikinci?.ad || "").trim(), son = iki.split(/\s+/).at(-1);
  if (!dolu(p) || !iki || !/^the\s/i.test(iki) || !DOVUS_TR.test(String(konu).toLocaleLowerCase("tr"))) return p;
  return her(p, (m, i, x) => {
    const olay = String(x.olay || "").toLocaleLowerCase("tr"), c = cumleler(m), ikisi = new RegExp(`\\b${son}\\b`, "i");
    if (!ikisi.test(m) || !HAMLE_TR.test(olay)) return m;
    let y = c;
    if (!VURAN.test(m) && !DURAN_HAMLE.test(olay)) {
      const k = c.findIndex((z) => new RegExp(`^(?:he|she|the\\s+(?:[\\w-]+\\s+){1,3}?)\\s*(?:\\w+ly\\s+)?${KACAN}\\b`, "i").test(z));
      if (k < 0) return m;
      const kacanIkinci = new RegExp(`^${iki.replace(/[^\w\s'-]/g, "")}\\b`, "i").test(c[k]), kahraman = /^(?:woman|girl)\b|\b(?:woman|girl)\b/i.test(turu(p.karakter)) ? "She" : "He";
      const vuran = kacanIkinci ? kahraman : `T${iki.slice(1)}`;
      y = [...c.slice(0, k + 1), `${vuran} throws one straight punch that passes an arm's length wide and hits only air.`, ...c.slice(k + 1)];
    }
    if (!VURAN.test(y.join(" "))) return m; // yumruğun durduğu an yüzden okunur, kendi kadrajında kalır
    return y.map((z) => (/\b(?:shot|close-up)\b/i.test(z) && KAMERALI.test(z) ? "Medium wide shot from the side, eye-level, both of them whole in the frame, facing each other." : z)).filter((z, n, l) => l.indexOf(z) === n).join(" ");
  });
};
// "the colorful box" (161. deneme): rengi söylenmeyen "renkli" kutu her sahnede başka renge boyanır. Kişilerin üstünde olmayan tek bir renk seçilir.
const RENKLI = K.i`\bcolou?rful\b`, RENK_AILESI = [["red", K.i`\b(?:red|crimson|scarlet|burgundy|maroon)\b`], ["green", K.i`\b(?:green|emerald|olive|teal|lime)\b`], ["yellow", K.i`\b(?:yellow|amber|gold(?:en)?|mustard|ochre)\b`], ["blue", K.i`\b(?:blue|navy|cobalt|indigo|turquoise)\b`], ["orange", K.i`\b(?:orange|rust|copper)\b`]];
export const renkliEsya = (p) => {
  const ad = String(p?.nesne?.ad || ""), tarif = String(p?.nesne?.tarif || ""), son = ad.match(/([a-z]+)\s*$/i)?.[1];
  if (!dolu(p) || !son || !RENKLI.test(ad) || RENK_AILESI.some(([, x]) => x.test(tarif)) || /\b(?:rainbow|multi-?colou?red|patchwork|purple|pink|violet|striped)\b/i.test(tarif)) return p;
  const ustunde = [p.karakter, p.ikinci?.tarif, p.ucuncu?.tarif].join(" "), renk = RENK_AILESI.find(([, x]) => !x.test(ustunde))?.[0] || "red";
  const yaz = (m) => (typeof m === "string" ? m.replace(new RegExp(`\\bcolou?rful(?=\\s+(?:[\\w-]+\\s+){0,2}?${son}\\b)`, "gi"), renk) : m);
  return { ...p, dunya: yaz(p.dunya), nesne: { ...p.nesne, ad: yaz(ad), tarif: /\bcolou?rful\b/i.test(tarif) ? yaz(tarif).replace(RENKLI, renk) : `${tarif.replace(/,?\s+with\s+(?:vibrant|bright|vivid|lively)\s+(?:[\w-]+\s+)?(?:patterns?|colou?rs|designs?)/i, "").replace(/[.\s]+$/, "")}, solid ${renk} all over` }, sahneler: p.sahneler.map((x) => (x ? { ...x, prompt: yaz(x.prompt), ...(x.ara ? { ara: yaz(x.ara) } : {}) } : x)) };
};
// Aynı filmde kutu "palm-sized", altından ise köpek yavrusu çıkıyordu: içine ya da altına hayvan sığan, iki kolla kucaklanan kap avuç kadar değildir.
const KAP_ADI = "(?:box|crate|chest|case|basket|cage|trunk|barrel|jar|urn|bucket|carrier|bundle)", SIGAN = "(?:dog|puppy|cat|kitten|rabbit|bunny|lamb|kid|goat|fox|cub|duck|goose|hen|rooster|owl|monkey|turtle|baby|infant|hedgehog)", AVUC_KADAR = K.i`\b(?:palm|hand|fist|finger|pocket)-?\s?sized\b`;
export const icineSigan = (p) => {
  const ad = String(p?.nesne?.ad || ""), tarif = String(p?.nesne?.tarif || "");
  if (!dolu(p) || !new RegExp(`\\b${KAP_ADI}\\s*$`, "i").test(ad) || !AVUC_KADAR.test(tarif)) return p;
  const kap = `(?:${KAP_ADI}|lid)`, ici = new RegExp(`\\b${SIGAN}\\b[^.;]{0,60}\\b(?:out\\s+of|out\\s+from|from\\s+(?:under|inside|beneath)|inside|beneath|under|into)\\b[^.;]{0,30}\\b${kap}\\b|\\b(?:under|beneath|inside)\\s+the\\s+(?:[\\w-]+\\s+){0,2}${kap}\\b[^.;]{0,40}\\b${SIGAN}\\b`, "i"), kucak = new RegExp(`\\barms\\s+(?:\\w+\\s+)?(?:wrapped|locked|folded|clasped)\\s+(?:\\w+ly\\s+)?around\\s+the\\s+(?:[\\w-]+\\s+){0,2}${KAP_ADI}\\b`, "i");
  const m = p.sahneler.map((x) => x?.prompt || "").join(" ");
  // "a small, rusted iron bird cage ..., palm-sized" (261. deneme): kafes hiçbir zaman avuca sığmaz, küçüğü ise diz boyu olmaz.
  return ici.test(m) || kucak.test(m) || /\bcage\s*$/i.test(ad) ? { ...p, nesne: { ...p.nesne, tarif: tarif.replace(AVUC_KADAR, !ici.test(m) && /\b(?:small|tiny|little|miniature|compact)\b/i.test(`${ad} ${tarif}`) ? "about as tall as a forearm" : "knee-high") } } : p;
};
// "The dog collar lies on the edge of the coffee table" derken yavru köpeğin boynunda ikinci bir tasma vardı: ipucu olan tasma tektir.
export const tekTasma = (p) => {
  if (typeof p?.dunya !== "string" || !/\bcollar\s+(?:lies|rests|sits|hangs)\b/i.test(p.dunya)) return p;
  const sade = (k) => { const t = typeof k?.tarif === "string" ? k.tarif.replace(/,?\s*(?:and\s+)?(?:wearing|with)\s+(?:an?|its|his|her)\s+(?:[\w-]+\s+){0,3}collar\b/i, "") : ""; return t && t !== k.tarif && t.split(/\s+/).length >= 9 && /\b(?:dog|puppy|hound|retriever|terrier|shepherd|cat|kitten)\b/i.test(t) ? { ...k, tarif: t } : k; };
  return { ...p, ikinci: sade(p.ikinci), ucuncu: sade(p.ucuncu) };
};
// "Aslan ceylanı kovalıyor" (162. deneme): "ikinci" boştu, ilk iki sahne "the distant movement", "the fleeing prey" diyordu; aslan boş ovada tek başına koşuyordu. Kovalanan da kovalayan da kendi adıyla ve bütün
// bedeniyle karededir, kamera ikisini yandan görür. Yalnız yerde koşan hayvanlar vardır: uçan ve yüzen başka türlü kovalar.
const KOSANLAR = [
  ["ceylan", "gazelle", "gazelle|antelope|impala", "a slender tan gazelle with a white belly, a dark stripe along its side and two short ridged horns"],
  ["geyi[kğ]|karaca", "deer", "deer|fawn|doe|stag", "a slender reddish-brown deer with a white tail and short antlers"],
  ["antilop", "antelope", "antelope|gazelle|impala", "a sturdy light brown antelope with a white muzzle and two long straight horns"],
  ["zebra", "zebra", "zebra", "a sturdy black and white striped zebra with a short upright mane"],
  ["tavşan", "rabbit", "rabbit|hare|bunny", "a small grey-brown rabbit with long ears and a white tail"],
  ["fare", "mouse", "mouse|mice|rat", "a small grey mouse with round ears and a long thin tail"],
  ["kedi", "cat", "cat|kitten", "a slim grey tabby cat with white paws and green eyes"],
  ["köpe[kğ](?!\\s?balı)", "dog", "dog|puppy|hound|shepherd", "a medium-sized brown dog with floppy ears and a white chest"],
  ["tilki", "fox", "fox|vixen", "a slim red fox with a white chest and a bushy tail"],
  ["kurt(?!ar|ul|çu|cu)|kurd(?=[uau])", "wolf", "wolf|wolves", "a large grey wolf with a thick coat and yellow eyes"],
  ["aslan", "lion", "lion|lioness", "a large male lion with a golden coat and a dark brown mane"],
  ["kaplan(?!ma|dı)", "tiger", "tiger|tigress", "a large orange tiger with black stripes and a white chin"],
  ["çita", "cheetah", "cheetah", "a lean yellow cheetah with small black spots and a long tail"],
  ["leopar", "leopard", "leopard|panther", "a strong golden leopard with dark rosettes and a long tail"],
  ["ayı", "bear", "bear", "a large dark brown bear with a broad head and small round ears"],
  ["boğa(?!z)", "bull", "bull", "a massive black bull with a thick neck and two curved white horns"],
  ["(?:yaban\\s?)?domuz", "boar", "boar|pig|hog", "a stocky dark brown boar with coarse bristles and short tusks"],
  ["tavu[kğ]", "hen", "hen|chicken", "a plump reddish-brown hen with a small red comb"],
  ["dinozor", "dinosaur", "dinosaur|rex|raptor", "a huge dark green dinosaur with a heavy head, small front arms and a long thick tail"],
];
const KOVALAR = "(?:koval(?:[ıiuü]yor|ar|amaya|ayan|ayıp|arken|amak)|peşin(?:de|den|e))\\p{L}*", EK_I = "(?:\\s+sürü(?=sün))?(?:l[ae]r)?(?:y?[ıiuü]|s?[ıiuü]n[ıiuü])", EK_IN = "(?:l[ae]r)?(?:n?[ıiuü]n)", ARA_SOZ = "\\s+(?:\\p{L}+\\s+){0,3}?";
// "Zombi adamı kovalıyor", "ejderha şövalyeyi kovalıyor", "köpek balığı yüzücüyü kovalıyor", "kaz çocuğu kovalıyor": koşan hayvan olmayan kovalayan da karededir, kendi gittiği gibi gider.
const OTEKI_KOVALAYAN = [
  ["zombi", "zombie", "zombie|undead", "a pale grey-skinned zombie in a torn dark suit, with sunken eyes and stiff arms", "staggers forward with both arms stretched out"],
  ["canavar|yaratı[kğ]", "monster", "monster|creature|beast", "a shaggy dark brown monster twice as tall as a man, with long arms, small yellow eyes and two blunt tusks", "charges on its hind legs"],
  ["robot(?!ik|\\p{L}*\\s+süpürge)", "robot", "robot|android|droid", "a human-sized dented grey steel robot with a rounded body, a round head, two glowing amber eyes and jointed metal limbs", "runs with heavy steps"],
  ["uzaylı", "alien", "alien|extraterrestrial", "a waist-high alien with smooth pale green skin, two large round black eyes and three long fingers on each hand", "runs"],
  ["ejder(?:ha)?", "dragon", "dragon|wyvern", "a bus-sized dragon with dark green scales, a long neck, two curved horns, two leathery wings and a long tail", "flies low"],
  ["(?:dev\\s+)?örümce[kğ]", "giant spider", "spider|tarantula", "a car-sized hairy brown spider with eight long legs and a round body", "scuttles on its eight legs"],
  ["goril", "gorilla", "gorilla|ape", "a huge gorilla with black fur, a broad chest and a silver back", "charges on all fours"],
  ["arı(?!z|n|t|k)", "swarm of bees", "bees?|swarm", "a dense swarm of small yellow and black bees", "flies in one tight cloud"],
  ["kaz(?!a|an)", "goose", "goose|geese", "a large white goose with an orange beak, a long neck and orange webbed feet", "runs with its neck stretched low and its wings spread"],
  ["köpe[kğ]\\s?balığı(?!n[ıi])", "shark", "shark", "a large grey shark with a white belly, a tall dorsal fin and small black eyes", "swims just under the surface, its dorsal fin cutting the water,"],
  ["kelebe[kğ]", "butterfly", "butterfly", "a large blue butterfly with black wing edges", "flutters at head height"],
];
const GIDISI = [[K.duz`bird|gull|crow|owl|eagle|pigeon|parrot|stork|swan|duck`, "flies low"], [K.duz`snake`, "slithers fast"], [K.duz`crocodile`, "charges on its four short legs"], [K.duz`penguin`, "waddles fast"], [K.duz`whale|dolphin|seal`, "swims"]];
let kovalamacaListesi;
const kovalayanlar = () => (kovalamacaListesi ||= [...KOSANLAR, ...OTEKI_KOVALAYAN, ...HAYVAN_TARIFI]);
const gidisi = (h) => h[4] || GIDISI.find(([r]) => r.test(h[2]))?.[1];
/** Konudaki kovalamacada önde koşan ("av") ve arkadaki ("avcı") hayvan; biri insansa o taraf null. */
const kovalamaca = (konu) => {
  const x = String(konu || "").toLocaleLowerCase("tr").replace(/(?<!\p{L})oyuncak\s+\p{L}+/gu, " "), bul = (r) => kovalayanlar().find(([tr]) => new RegExp(r(`(?<!\\p{L})(?:${tr})`), "u").test(x)) || null;
  if (new RegExp(`(?<!\\p{L})${KOVALAR}`, "u").test(x)) {
    const yalin = (h) => `${h}(?:l[ae]r)?(?!\\p{L})(?!\\s+(?!(?:kadın|gelin|insan)[ıi])\\p{L}+[ıiuü]n[ıiuü](?!\\p{L}))`; // "aslan yavrusunu kovalayan sırtlanlar" konusunda kovalayan aslan değildir
    const ilk = kovalayanlar().map((h) => [h, x.search(new RegExp(`${yalin(`(?<!\\p{L})(?:${h[0]})`)}(?=${ARA_SOZ}(?:\\p{L}+\\s+)?${KOVALAR})`, "u"))]).filter((h) => h[1] >= 0).sort((a, b) => a[1] - b[1])[0]?.[0], av = bul((h) => `${h}${EK_I}${ARA_SOZ}koval|${h}${EK_IN}\\s+peşin|kovaladığı\\s+(?:\\p{L}+\\s+)?${h}`) || kovalayanlar().find((h) => h !== ilk && ilk && new RegExp(`(?<!\\p{L})(?:${ilk[0]})(?:l[ae]r)?\\s+(?:\\p{L}+\\s+)?(?:${h[0]})\\s+koval`, "u").test(x));
    const avci = bul((h) => `kovalayan\\s+(?:\\p{L}+\\s+)?${h}`) || kovalayanlar().find((h) => h !== av && new RegExp(`${yalin(`(?<!\\p{L})(?:${h[0]})`)}(?=${ARA_SOZ}(?:\\p{L}+\\s+)?${KOVALAR})`, "u").test(x));
    return av || avci ? { av: av || null, avci: avci || null } : null;
  }
  const avci = bul((h) => `${h}(?:l[ae]r)?[dt][ae]n${ARA_SOZ}kaç(?!ın|ır)`);
  return avci ? { av: bul((h) => `${h}(?:l[ae]r)?(?!\\p{L})(?=${ARA_SOZ}kaç)`), avci } : null;
};
const SINSI = K.i`\b(?:crawl|creep|stalk|crouch|sneak|prowl|wait|watch|hide|inch)(?:s|es|ing)?\b`, KOSAR = K.i`\b(?:run|sprint|rac|dash|dart|gallop|charg|rush|flee|bolt|chas|pursu|burst|leap|bound|scrambl|zigzag)(?:s|es|e|ing|ning)?\b`;
const YER_DEGISTIRIR = "run|sprint|race|dash|dart|gallop|charge|rush|flee|bolt|chase|pursue|follow|burst|leap|bound|scramble|zigzag|swerve|veer|lunge|jump|stand|stop|freeze|walk|trot|stumble|graze|turn|skid|weave|speed|tear|emerge|escape|disappear|vanish|lie|sit|crouch";
export const kovalananKarede = (p, konu = "") => {
  const k = dolu(p) && kovalamaca(konu);
  if (!k) return p;
  const kendi = turu(p.karakter), onun = (h) => Boolean(h) && new RegExp(`\\b(?:${h[2]})\\b`, "i").test(kendi);
  const oteki = onun(k.av) ? k.avci : onun(k.avci) ? k.av : k.avci && !k.av ? k.avci : k.av && !k.avci && /koval/i.test(konu) ? k.av : null;
  if (!oteki) return p;
  const [tr, en, es, tarif] = oteki, olayda = new RegExp(`(?<!\\p{L})(?:${tr})`, "u"), onde = oteki === k.av, adi = new RegExp(`\\b(?:${es})s?\\b`, "i"), yazili = [p.ikinci, p.ucuncu].some((y) => adi.test(`${y?.ad || ""} ${y?.tarif || ""}`));
  if (!yazili && (p.ikinci?.ad || p.ucuncu?.ad)) return p; // üçüncü bir canlı eklenmez, eksiği yazara söylenir
  const ozne = new RegExp(`\\b(?:${es})s?\\s+(?:\\w+ly\\s+)?(?:${YER_DEGISTIRIR})(?:s|es)?\\b`, "i"); // "the beast roars" nerede olduğunu söylemez, "Dozens of gazelles dash past him" söyler
  const adsiz = onde ? /\b(?:the|his|her|its)\s+((?:(?:fleeing|running|escaping|panicked|frightened|terrified|fast|swift|agile|nimble|darting)\s+){0,2})(?:prey|quarry|target)\b|\bthe\s+(?:distant|faint|slight|sudden)\s+(?:movement|motion|shape|figure)\b/gi : /\b(?:the|his|her|its)\s+((?:(?:charging|roaring|hungry|huge|giant|massive|approaching|chasing)\s+){0,2})(?:predator|hunter|pursuer|beast|creature)\b/gi;
  // "placing the toy right before the massive snout of the dinosaur" (167. deneme): önüne bırakılan şeyin sahibi arkada durmaz.
  const onune = new RegExp(`\\b(?:before|in\\s+front\\s+of|to(?:ward)?|at|facing|near)\\s+(?:the|its)\\s+(?:[\\w-]+,?\\s+){0,3}?(?:(?:snout|muzzle|nose|mouth|face|head|paws?|feet)\\b|(?:${es})\\b)|\\bturns\\s+(?:around|back|to\\s+face)\\b`, "i");
  const q = her(p, (m, i, x) => {
    const c = cumleler(m.replace(adsiz, (x, sifat) => `${x[0] === "T" ? "The" : "the"} ${sifat || ""}${en}`)), ilk = c[0] || "", onu = /\b(?:she|her)\b/i.test(ilk) ? "her" : "him";
    if (ozne.test(c.join(" "))) return c.join(" ");
    if (!KOSAR.test(ilk) && !olayda.test(String(x.olay || "").toLocaleLowerCase("tr"))) return c.join(" "); // hayvanın gittiği sahne yalnız kalır
    const kosar = KOSAR.test(ilk), pusuda = !kosar && SINSI.test(ilk);
    const cumle = onde
      ? kosar ? `The ${en} ${gidisi(oteki) || "sprints"} a few steps ahead of ${onu} in the same direction, its whole body in the frame.` : pusuda ? `The ${en} stands grazing a short distance ahead of ${onu}, its whole body in the frame.` : `The ${en} bounds away ahead of ${onu}, its whole body in the frame.`
      : kosar ? `The ${en} ${gidisi(oteki) || "charges"} a few steps behind ${onu} in the same direction, its whole body in the frame.` : onune.test(ilk) ? `The ${en} stands right in front of ${onu}, face to face, its whole body in the frame.` : `The ${en} stands a few steps behind ${onu}, its whole body in the frame.`;
    const kim = onde && pusuda ? onu : "them", hiz = kosar ? "running" : /\bcrawl|creep|inch/i.test(ilk) ? "crawling" : "";
    return [ilk, cumle, ...c.slice(1)].map((z) => (/\b(?:shot|close-up)\b/i.test(z) && KAMERALI.test(z) ? (hiz ? `Medium wide tracking shot from the side, moving beside ${kim} at ${hiz} speed, eye-level, both of them whole in the frame.` : "Medium wide shot from the side, eye-level, both of them whole in the frame.") : z)).join(" ");
  });
  return yazili ? q : { ...q, ikinci: { ...(p.ikinci || {}), ad: `the ${en}`, tarif } };
};
/**
 * "Peki, bu küçük çocuk neden dev canavara doğru koşuyor?" (167. deneme, "dinozor çocuğu kovalıyor"): kovalanan, kovalayandan kaçar; ona doğru koşmaz, peşinden gitmez. Dönüp yüz yüze gelmesi başkadır. Kusurlu söz; yoksa "".
 */
const YARATIK_ADI = "canavar|yaratı[kğ]|dinozor|ejder(?:ha)?|dev|hayvan|yırtıcı|kovalayan|düşman", KOVALAYAN_KISI = "polis|katil|hırsız|haydut|adam", DOGRU_KOSAR = "(?:[ıiuü]?n)?(?:y?[ae])\\s+doğru\\s+(?:\\p{L}+\\s+){0,2}?(?:koş|kaç|atıl)\\p{L}*", PESINDEN = "\\p{L}*?[ıiuü]n\\s+peşinden\\s+(?:\\p{L}+\\s+)?(?:koş|git|gid)\\p{L}*";
export const kacanaDogru = (konu, metinler) => {
  const k = String(konu || "").toLocaleLowerCase("tr").replace(/(?<!\p{L})oyuncak\s+\p{L}+/gu, " "), once = k.split(/(?<!\p{L})koval[aıi]/u), sozler = once.length > 1 ? once[0].trim().split(/\s+/) : [], j = sozler.findLastIndex((x) => /^\p{L}{2,}[ıiuü]$/u.test(x) && !/^(?:hızlı|deli|gibi|kendi)$/u.test(x));
  if (j < 1) return "";
  const av = sozler[j], bas = sozler.slice(0, j).join(" "), kisi = KOVALAYAN_KISI.split("|").filter((x) => bas.includes(x)), hayvan = kovalayanlar().map(([tr]) => tr).filter((tr) => new RegExp(`(?<!\\p{L})(?:${tr})(?:l[ae]r)?(?!\\p{L})`, "u").test(bas));
  const kim = [...hayvan, ...kisi, ...(new RegExp(`^(?:${YARATIK_ADI})`, "u").test(av) || (kisi.length && !hayvan.length) ? [] : [YARATIK_ADI])].join("|");
  return kim ? (metinler || []).map((x) => String(x || "")).find((x) => new RegExp(`(?<!\\p{L})(?:${kim})(?:l[ae]r)?(?:${DOGRU_KOSAR}|${PESINDEN})`, "u").test(x.toLocaleLowerCase("tr"))) || "" : "";
};
/** "Polis arabaları birkaç boy arkadaki kırmızı arabayı takip ederken" (163. deneme): takip edilen öndedir. */
const ARKADAKI_TAKIP = K.gu`(?<!\p{L})(ar(?:ka|dı?n)da(?:n gelen|ki)|gerideki)(?=\s+(?:\p{L}+\s+){0,3}?\p{L}+(?:y?[ıiuü]|n[ıiuü])\s+(?:hızla\s+|yakından\s+)?(?:takip|koval|izle(?:r|yen|yor)|yetiş))`;
export const ondekiTakip = (metin) => String(metin ?? "").replace(ARKADAKI_TAKIP, "öndeki");
/** "Denizden geçemeyen gemiler tepelerin üzerinden yuvarlanıyor!" (165. deneme): gemi, kayık yuvarlanmaz, kızağın üstünde kayar. Hikâyenin her alanında düzelir. */
const TEKNE = "(?:gemi(?!ci)|kadırga|tekne(?!ci)|kayı[kğ](?!ç)|sandal(?!ye|et|cı)|yelkenli|mavna(?!cı))\\p{L}*", YUVARLANAN_GEMI = tembel(() => new RegExp(`((?<!\\p{L})${TEKNE}(?:\\s+(?!(?:taş|kaya|fıçı|varil|top|halat|kütü|ada|deniz|suya|kaptan|tayfa|reis|usta|çocu[kğ]|kadın|kız|asker|yolcu|merdiven|yere)\\p{L}*)\\p{L}+){0,3}?\\s+)(y)uvarlan(ır)?(?!t)|(?<!\\p{L})(y)uvarlan(?=an(?:\\s+(?!(?:taş|kaya|fıçı|varil|top|kütü|kaptan|tayfa|adam|çocu[kğ]|kadın|kız|asker|yolcu)\\p{L}*)\\p{L}+){0,3}?\\s+${TEKNE})`, "giu"));
export const kayanGemi = (p) => {
  const x = p && typeof p === "object" ? JSON.stringify(p) : "";
  return x && x.search(YUVARLANAN_GEMI) >= 0 ? JSON.parse(x.replace(YUVARLANAN_GEMI, (_, once, y, ir, y2) => `${once || ""}${(y || y2) === "Y" ? "K" : "k"}ay${ir ? "ar" : ""}`)) : p;
};
/** Hızla kaçan arabada "korunan" bebek (163. deneme): hız onu korumaz, tehlikeye atar. Hastaneye yetişen araba başka hikâyedir. Kusurlu söz; yoksa "". */
const HIZLI_ARAC = K.u`(?<!\p{L})(?:araba|otomobil|kamyon(?!et\s+kasa)|motosiklet|taksi|minibüs)\p{L}*`, HIZLI = K.u`(?<!\p{L})(?:koval[aıi]|drift|kay(?:ıyor|ar(?!t)|arken|arak)|hızla(?!n)|son\s+sürat|kaç(?:ıyor|ar(?!k)|an|arken)|yarış)\p{L}*`;
const COCUGU = K.u`(?<!\p{L})(?:bebe[kğ]|çocu[kğ]|yavru)\p{L}*`, YETISEN = K.u`(?<!\p{L})(?:hastane|doktor|ila[çc]|ateş[li]|nefes|doğum|ambulans|kaçırıl|kurtar|ameliyat)`;
export const tehlikeyeAtan = (konu, metinler) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), hepsi = (metinler || []).map((x) => String(x || ""));
  return !HIZLI_ARAC.test(k) || !HIZLI.test(k) || COCUGU.test(k) || /oyuncak/.test(k) || YETISEN.test(hepsi.join(" ").toLocaleLowerCase("tr")) ? "" : hepsi.find((x) => COCUGU.test(x.toLocaleLowerCase("tr"))) || "";
};
// "The red car slides sideways ..." ve "the whole face and both hands in the frame" (163. deneme): dışarıdan görülen arabanın çekimi yüzü ve elleri isteyince sürücü arabanın dışında çizilir. Kadraj arabanındır, sürücü camın ardındadır.
const YOL_ARACI = "car|truck|van|taxi|bus|pickup|jeep|minibus|ambulance", TASIT_GIDER = "slides?|skids?|drifts?|speeds?|races?|swerves?|roars?|hurtles?|careens?|barrels?|spins?|accelerates?|fishtails?|screeches?|rushes|drives?|tears?|weaves?|flees?|slips?|glides?|turns?|rounds?";
const TASIT_OZNE = tembel(() => new RegExp(`^(?:[^.]{0,40}?,\\s+)?(?:the|his|her|an?)\\s+((?:(?!police\\b)[\\w-]+\\s+){0,3}?(?:${YOL_ARACI}))\\s+(?:\\w+ly\\s+)?(?:${TASIT_GIDER})\\b`, "i")), SURUCU_YUZU = K.i`^(?:the\s+driver['’]s|his|her)\s+(?:face|eyes|expression|jaw|knuckles|hands|brow)\b|\b(?:pores|skin\s+textures?)\b`;
const POLIS_ARABASI = K.i`\b(?:police|patrol|squad)\s+(?:cars?|vehicles?|cruisers?|vans?|motorcycles?)\b`, SIREN = K.i`\b(?:police|sirens?)\b`;
const USTU_ACIK = K.i`\b(?:three-wheel\w*|horseless|18\d\ds?|190\ds?)\b`;
export const tasitKadraji = (p) => (dolu(p) ? her(p, (m) => {
  const c = cumleler(m), ad = c[0]?.match(TASIT_OZNE)?.[1]?.toLowerCase();
  if (!ad || c.some((z, i) => i && /^(?:he|she)\s+(?!is\s+seen)/i.test(z)) || !c.some((z) => /\bwhole\s+(?:face|head)\b/i.test(z) && KAMERALI.test(z))) return m;
  const yuz = c.findIndex((z, i) => i && SURUCU_YUZU.test(z) && !KAMERALI.test(z));
  return c.map((z, i) => (KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z) ? `Medium wide tracking shot from the side, moving beside it at the same speed, eye-level, the whole ${ad} in the frame.` : !i && yuz > 0 && !/\bdriver\b/i.test(z) ? z.replace(/[.!]+$/, `, its driver ${USTU_ACIK.test(ad) ? "sitting upright on the open seat" : "seated inside behind the windshield"}.`) : z)).filter((z, i) => !i || !SURUCU_YUZU.test(z)).join(" ");
}) : p);
// "Bir eczanenin önünde durup elindeki şişeden sıvıyı yakıt deposuna boşaltır", yer "Inside a small wooden pharmacy" (180. deneme): otomobil eczanenin içine çizilir.
const BINA = [["eczane", "pharmacy|apothecary|drugstore"], ["dükk[aâ]n|mağaza|bakkal|market", "shop|store|market|grocery"], ["fırın", "bakery"], ["ev|kulübe", "house|cottage|home|cabin|hut|kitchen|room"], ["okul", "school|classroom"], ["hastane", "hospital"], ["atölye|tamirhane", "workshop|studio|garage"], ["otel|han", "hotel|inn"], ["istasyon|gar", "station"], ["lokanta|kafe|kahve(?:hane)?", "restaurant|cafe|diner|coffeehouse"], ["ahır|ambar", "barn|stable"], ["kilise|cami|tapına[kğ]", "church|mosque|temple"]].map(([tr, en]) => [tembel(() => new RegExp(`(?<!\\p{L})(?:${tr})(?:s[ıi]|[ıiuü])?n[ıiuü]n\\s+(?:tam\\s+)?(?:kapısının\\s+)?(?:önünde(?!ki)|dışında)|(?<!\\p{L})(?:${tr})[ıiuü]n\\s+(?:kapısının\\s+)?(?:önünde(?!ki)|dışında)`, "u")), tembel(() => new RegExp(`^(?:inside|in)\\s+(?:an?|the)\\s+((?:[\\w-]+,?\\s+){0,4}?(?:${en}))\\b`, "i"))]);
const DISARIDA_DURUR = K.i`\b(?:fuel\s+tank|cars?|automobile|(?:motor\s+)?carriage|vehicle|truck|wagon|cart|horse|bicycle|motorcycle|tractor|bus|van)\b`, ICERISI = K.i`\b(?:shel(?:f|ves)|counter|ceiling|desk|workbench|stove|fireplace|high\s+window|indoor|floorboards|air\s+of\s+the\s+(?:shop|room|store|pharmacy|house))\b`;
/** Olayı binanın önünde geçen sahne binanın içine yazılmaz; arabanın yanında tezgâh ve raf cümlesi düşer. */
export const kapininOnu = (p) => (dolu(p) ? { ...p, sahneler: p.sahneler.map((x) => {
  const o = String(x?.olay || "").toLocaleLowerCase("tr"), m = String(x?.prompt || "");
  const ad = /(?<!\p{L})(?:içeri|içine|gir(?:er|ip|iyor|di))/u.test(o) ? "" : BINA.map(([tr, en]) => (tr.test(o) ? String(x?.yer || "").trim().match(en)?.[1] : "")).find(Boolean);
  if (!ad || /\b(?:garden|yard|courtyard|backyard|porch|driveway|front|doorstep|steps|terrace|balcony|street|sidewalk|pavement)\b/i.test(ad) || /\btoy\b/i.test(m) || (!DISARIDA_DURUR.test(m) && ICERISI.test(m))) return x;
  const c = cumleler(m), kalan = c.filter((z, i) => !i || KAMERALI.test(z) || !ICERISI.test(z));
  return { ...x, yer: `Elsewhere, on the street in front of the ${ad.replace(/^.*\bclassroom$/i, "school building").replace(/^.*\b(?:room|kitchen)$/i, "house")}`, prompt: kalan.join(" ") };
}) } : p);
// "He knocks ... on the heavy wooden door", dünya evin koridoru, kapıyı aynı koridordan küçük kızı açıyor (268. deneme): eve dönen baba kapıyı evin içinden çalıyordu. Çalan eşikte, dışarıdadır; açan içeridedir.
const KAPI_CALAR = K.i`^(?:[^.]{0,60}?,\s+)?(?:he|she)\s+(?:\w+ly\s+|now\s+|still\s+)?(?:knocks?|raps?|bangs?|pounds?|taps?)\s+(?:[\w-]+\s+){0,3}?(?:on|at)\s+(?:the|his|her|an?)\s+(?:[\w-]+\s+){0,3}?door\b(?!\s+of\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}(?:\w*room|office|car|bus|cell))`;
const KAPIYI_ACAR = K.i`\b(?:opens?|pulls?|swings?|pushes|cracks?)\s+(?:[\w-]+\s+){0,5}?door\b|\bdoor\s+(?:\w+ly\s+)?(?:opens|swings|creaks|cracks)\s+(?:\w+ly\s+)?(?:open|inward|wide)\b`;
const EVIN_ICI = K.i`\b(?:interior|inside|hallway|entryway|foyer|living\s+room|kitchen|bedroom|sitting\s+room)\b`, UMUMI_YER = K.i`\b(?:apartment|hotel|inn|hospital|clinic|office|corridor|dormitory|ship|stairwell|landing|prison|school|train|palace|castle|porch|veranda|street|yard|garden|exterior|outside)\b`;
export const kapiyiCalan = (p) => {
  const yeri = cumleler(p?.dunya)[0] || "";
  if (!dolu(p) || !EVIN_ICI.test(yeri) || UMUMI_YER.test(yeri)) return p;
  const s = p.sahneler, i = s.findIndex((x, n) => n < s.length - 1 && /^(?:|inside\b.*)$/i.test(String(x?.yer || "").trim()) && KAPI_CALAR.test(cumleler(x?.prompt)[0] || "")), acan = cumleler(s[i + 1]?.prompt).slice(0, 2).join(" ");
  if (i < 0 || /\b(?:trapped|locked\s+in|from\s+(?:the\s+)?inside)\b/i.test(s[i].prompt) || !/^(?:|inside\b.*)$/i.test(String(s[i + 1].yer || "").trim()) || !KAPIYI_ACAR.test(acan) || /^(?:[^.]{0,60}?,\s+)?(?:he|she)\b/i.test(acan)) return p;
  if (![p.ikinci?.ad, p.ucuncu?.ad].some((a) => a && acan.toLowerCase().includes(String(a).toLowerCase()))) return p;
  const odasi = yeri.match(/\b(hallway|entryway|foyer|room|kitchen|bedroom|house|cottage|cabin|hut)\b/i)?.[1]; // aynı koridoru anan öteki sahneler ana mekândadır
  return { ...p, sahneler: s.map((x, n) => (n === i ? { ...x, yer: "Elsewhere, on the front doorstep outside the house", prompt: x.prompt.replace(/^([^.]*?\bdoor)\s+from\s+(?:right\s+to\s+left|left\s+to\s+right)\b/i, "$1") } : odasi && new RegExp(`^inside\\b[^,]*\\b${odasi}\\b`, "i").test(String(x?.yer || "").trim()) ? { ...x, yer: "" } : x)) };
};
// "It lands on its two feet on the wooden windowsill, tapping the glass with its orange beak", önceki sahne saçak altında, dünya odanın içi (365. deneme): dışarıdan dönen kuş camı odanın içinden tıklatıyordu.
// Kamera odada kalır; kuş kapalı camın öbür yüzündeki pervazdadır.
const CAMI_CALAR = K.i`^(?:it|he|she|the\s+[\w\s-]{2,30}?)\s+(?:\w+ly\s+)?(?:lands?|perches|sits|hops|settles|alights|flutters|returns)\b[^.]*?\b(?:on(?:to)?|at|to)\s+(?:the|an?)\s+(?:(?!outer|outside)[\w-]+\s+){0,3}?(?:window\s*sill|window\s+ledge|sill)\b(?=[^.]*\b(?:tap|peck|knock|rap)\w*\s+(?:\w+ly\s+)?(?:(?:on|at|against)\s+)?the\s+(?:[\w-]+\s+){0,2}(?:glass|window|pane|windowpane)\b)`;
export const camiCalan = (p) => {
  if (!dolu(p) || !/\bwindow/i.test(String(p?.dunya || "")) || !EVIN_ICI.test(cumleler(p.dunya)[0] || "")) return p;
  const s = p.sahneler, disarida = (x) => /^(?:elsewhere|outside)\b/i.test(String(x?.yer || "").trim()) && !/\b(?:inside|interior|room|kitchen|hall\w*|attic|cellar)\b/i.test(String(x.yer));
  return { ...p, sahneler: s.map((x, i) => (!i || !disarida(s[i - 1]) || disarida(x) || /\b(?:outer|outside|from\s+(?:the\s+)?(?:inside|outside))\b/i.test(cumleler(x?.prompt)[0] || "") ? x : { ...x, prompt: String(x?.prompt || "").replace(CAMI_CALAR, (m) => `${m.replace(/\b(?:window\s*sill|window\s+ledge|sill)$/i, "outer windowsill").replace(/\bon\s+an?\s+(?=[^.]*outer\s+windowsill$)/i, "on the ")} just outside the closed window glass`) })) };
};
// "He pulls the little girl into a tight embrace ... The little girl stands beside him, clutching the edge of his jacket" (268. deneme): kollarının arasındaki kız aynı karede yanında da ayakta duruyordu; model ikinci bir kız çizer.
const SARILIR = K.i`\b(?:hugs?|embraces?)\s+(?:the|his|her|him)\b|\binto\s+(?:an?|his|her)\s+(?:[\w-]+\s+){0,3}?(?:embrace|hug|arms)\b|\bwraps\s+(?:both\s+|his\s+|her\s+)?arms\s+(?:\w+ly\s+)?around\b`;
export const sarilanYanda = (p) => (dolu(p) ? her(p, (m) => {
  const c = cumleler(m), k = c.findIndex((z) => SARILIR.test(z));
  if (k < 0) return m;
  const ad = [p.ikinci?.ad, p.ucuncu?.ad].map((a) => String(a || "").replace(/^the\s+/i, "")).find((a) => a && new RegExp(`\\b${a.replace(/[^\w\s'’-]/g, ".")}\\b`, "i").test(c[k]));
  if (!ad) return m;
  const yaninda = new RegExp(`^(the\\s+${ad.replace(/[^\w\s'’-]/g, ".")})\\s+(?:is\\s+)?(?:\\w+ly\\s+)?(?:stands?|standing|sits?|sitting)\\s+(?:\\w+ly\\s+|close\\s+|right\\s+|just\\s+)?(?:beside|next\\s+to|near|in\\s+front\\s+of|behind)\\s+(?:him|her)\\b(?:\\s*,\\s*|\\s+and\\s+)?`, "i");
  return c.map((z, i) => { const e = i > k && z.match(yaninda), kalan = e ? z.slice(e[0].length) : ""; return !e ? z : /^\w+ing\b/i.test(kalan) ? `${e[1]} is ${kalan}` : ""; }).filter(Boolean).join(" ");
}) : p);
// "Kendi uçağını yapan genç pilot" filminin hiçbir olayında uçak uçmuyordu (181. deneme): pilot kokpitte oturuyor, sonra uçak yerdeydi. Uçuşu anlatan film uçuşu gösterir.
const UCAN_ARAC = K.u`(?<!\p{L})(uça[kğ]|planör|balon|helikopter)\p{L}*`, UCMAYAN = K.u`(?<!\p{L})(?:k[aâ][ğg]ıt\s+(?:uça|planör|balon)|oyuncak|maket|model|müze|hurda|baloncu|balonlar|biletli?|düğün|doğum\s+günü)`, UCUS_KONUSU = K.u`(?<!\p{L})(?:havalan(?:ıyor|ır|dı|ıp|mak|an)|uç(?:tu|ar|uyor|mak|urdu|urur|uruyor|urmak|uran|urup|ururken|uracak|urduğu)|yerden\s+kesil(?:iyor|ir|di|en)|yüksel(?:iyor|ir|di|en)|motoru\s+çalıştır(?:ıyor|ır|dı))(?!\p{L})`, HAVADA = K.u`(?<!\p{L})(?:havalan|gökyüz|bulut|süzül|havada|havaya|yüksel|göğe|yerden\s+(?:kes|kalk)|kalkış|uç(?:ar|uyor|arken|urur|urken|uş))`;
export const gorunmeyenUcus = (konu, sahneler) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), olaylar = (sahneler || []).map((x) => x?.olay || "").join(" . ").toLocaleLowerCase("tr"), ad = k.match(UCAN_ARAC)?.[1];
  return ad && !UCMAYAN.test(k) && UCUS_KONUSU.test(k) && /[çğışöü]/.test(olaylar) && !HAVADA.test(olaylar) ? ad.replace(/ğ$/, "k") : "";
};
// "Makine yere doğru hızla düşerken Leonardo kuşu korumak için gövdesini kapatır" (193. deneme): film kahraman düşerken bitiyor, ona ne olduğu hiç görünmüyordu.
const DUSEN_ARAC = K.u`(?<!\p{L})(?:uça[kğ]|planör|balon|helikopter|makine|sepet|kanat)\p{L}*\s+(?:[^\s.]+\s+){0,4}?(?:düş(?:er|üyor|mekte)|çakıl|savrul|alçalıp\s+çarp)\p{L}*`, INDI = K.u`(?<!\p{L})(?:in(?:er|iyor|miş|dikten)|kon(?:ar|uyor|muş)|paraşüt\p{L}*|ayağa\s+kalk\p{L}*|kurtul\p{L}*|sağ\s+salim)(?!\p{L})`;
export const duserekBiten = (konu, sahneler) => {
  const son = String(sahneler?.at(-1)?.olay || ""), k = String(konu || "").toLocaleLowerCase("tr"), o = son.toLocaleLowerCase("tr");
  return (sahneler?.length || 0) > 1 && !/(?<!\p{L})(?:düş|çakıl|kaza|oyuncak|maket|k[aâ][ğg]ıt)/u.test(k) && DUSEN_ARAC.test(o) && !INDI.test(o) ? son : "";
};
// "Uçak yere inerken, Vecihi uçağın yanında görevlilerin karşısında durur": pilot aynı anda hem kokpitte hem yerdedir. Uçak inmiştir.
const INERKEN = K.u`^((?:[Uu]çak|[Hh]elikopter|[Pp]lanör|[Bb]alon)\s+)((?:\p{L}+\s+){0,5}?)inerken,\s+((\p{L}+)\s.*(?<!\p{L})(?:durur|duruyor|karşılar|yürür|koşar|selamlar|bekler)[.!]?)$`, UCAKTA = K.u`(?<!\p{L})(?:kokpit|kumanda|içinde|penceresi|koltu[kğ]|motoru\s+kapat)`;
export const inmisUcak = (p) => {
  const kim = `pilot ${String(p?.kurgu?.kahraman || "")}`.toLocaleLowerCase("tr").split(/\s+/);
  if (!Array.isArray(p?.sahneler)) return p;
  const sahneler = p.sahneler.map((x) => { const m = String(x?.olay || "").match(INERKEN); return m && kim.includes(m[4].toLocaleLowerCase("tr")) && !UCAKTA.test(m[3].toLocaleLowerCase("tr")) ? { ...x, olay: `${m[1]}${/(?<!\p{L})(?:yere|piste|karaya|çayıra|tarlaya)(?!\p{L})/u.exec(m[2])?.[0] || "yere"} inmiştir, ${m[3]}` } : x; });
  return sahneler.some((x, i) => x !== p.sahneler[i]) ? { ...p, sahneler } : p;
};
// "He reaches down and turns the wooden propeller by hand ... The wooden blades slice through the air" (181. deneme): eliyle tuttuğu pervane dönüyor, model eli kanadın içine çizer. Pervane elle bir kez aşağı çekilir, kanatlar durur.
const PERVANE = K.duz`\b(He|She)\s+(?:(?:reaches|leans|bends|steps)\s+(?:down|up|over|forward|in)\s+and\s+)?(?:\w+ly\s+)?(?:turns|spins|rotates|swings|cranks|pulls|pushes)\s+(?:down\s+)?the\s+((?:[\w-]+\s+){0,2}propeller)(?:\s+blades?)?\s+(?:by\s+hand|with\s+(?:both|his|her|bare)\s+(?:[\w-]+\s+)?hands?)(?:,\s+moving\s+from[^.,]*)?`, DONEN_KANAT = K.i`^The\s+(?:[\w-]+\s+){0,2}(?:blades?|propeller)\s+(?:now\s+)?(?:slices?|spins?|whirls?|blurs?|cuts?|turns?|rotates?|roars?)\b`;
export const pervaneCeviren = (p) => (dolu(p) && /\b(?:bi|air)?planes?\b|\baircraft\b/i.test([p.dunya, ...p.sahneler.map((x) => x?.prompt)].join(" ")) ? her(p, (m) => {
  if (!PERVANE.test(m)) return m;
  return cumleler(m.replace(PERVANE, (_, kim, ad) => `${kim} grips one blade of the ${ad} at the nose of the plane with both hands and pulls it down once, ${kim === "She" ? "her" : "his"} body leaning back away from it`)).filter((z) => KAMERALI.test(z) || !DONEN_KANAT.test(z)).join(" ");
}) : p);
// Çift kanatlı uçağın pilotu açık yerde oturur, yarım çember dümeni değil kısa kolu tutar: "Inside the cockpit ... behind the windshield" camlı bir kabin çizdirir.
export const acikKokpit = (p) => {
  if (!dolu(p) || !/\bbiplanes?\b/i.test([p.dunya, ...p.sahneler.flatMap((x) => [x?.yer, x?.prompt])].join(" "))) return p;
  const onu = /\b(?:she|her|woman|girl)\b/i.test(turu(p.karakter)) ? "her" : "him", hepsi = [p.dunya, p.nesne?.tarif, ...p.sahneler.map((x) => x?.prompt)].join(" ");
  // Rengi hiç söylenmeyen uçak her sahnede başka uçak olur.
  const renksizUcak = !/\b(?:red|blue|green|yellow|silver|white|cream|grey|gray|brown|orange|black|beige|ochre|olive)\b[^.,]{0,30}\bbiplane\b|\bbiplane\b[^.,]{0,20}\b(?:with|painted|covered|in)\b/i.test(hepsi), BEZ = " with cream cloth-covered wings";
  return { ...p, ...(renksizUcak ? { dunya: String(p.dunya || "").replace(/\b(the|an?)\s+(?:[\w-]+\s+){0,2}biplane\b(?!['’-])/i, (w) => w + BEZ) } : {}), sahneler: p.sahneler.map((x) => (typeof x?.prompt !== "string" ? x : { ...x, ...(/^(?:inside|in|elsewhere,\s+(?:inside|in))\s+(?:the|an?|his|her)\s+(?:[\w-]+\s+){0,2}cockpit\b/i.test(String(x.yer || "").trim()) ? { yer: `Elsewhere, in the open cockpit of the biplane${renksizUcak ? BEZ : ""}, a low windscreen and brass gauges in front of ${onu}` } : {}), prompt: x.prompt.replace(/\bcontrol\s+(?:yoke|wheel|column)\b|\byoke\b|\bsteering\s+wheel\b/gi, "control stick") })) };
};
// "The biplane sits in the center, the grass and the empty inspection documents lie on the left": cümle ortadaki uçak yüzünden bütünüyle düşünce ipucu olan belge de ilk kareden siliniyordu.
const ORTADAKI_VE = K.i`^The\s+[\w\s-]{3,40}?\s+(?:sits|stands|lies|rests|is)\s+in\s+the\s+(?:center|middle),\s+(?:and\s+)?(?:the\s+[\w\s-]{3,30}?\s+and\s+)?(the\s+[\w\s-]{3,50}?)\s+((?:lies?|rests?|sits?|stands?)\s+[^.]*\.)$`;
export const ipucuKalir = (p) => {
  const ad = String(p?.nesne?.ad || "").toLowerCase().trim();
  return dolu(p) && ad ? her(p, (m) => cumleler(m).map((z) => { const x = z.match(ORTADAKI_VE); return x && x[1].toLowerCase() === ad ? `${x[1][0].toUpperCase()}${x[1].slice(1)} ${x[2]}` : z; }).join(" ")) : p;
};
// "Balonun içinden ayrılan koyun, sepetten süzülerek yumuşak toprağa doğru iner" (182. deneme): koyun havada sepetten çıkıp süzülemez. Balon yere konar, canlı sonra çıkar.
const SEPETTEN_SUZULEN = K.iu`^(?:(?:balonun\s+içinden|balondan|sepetten)\s+(?:ayrılan|çıkan)\s+)?((?:\p{L}+\s+){0,2}\p{L}+),?\s+(?:balonun\s+)?(?:sepetten|sepetinden|balondan)\s+(?:süzülerek|süzülüp|atlayarak|atlayıp|uçarak)\s+((?:\p{L}+\s+){0,3}?)(?:doğru\s+)?(?:(?:güvenle|yavaşça|yumuşakça|sağ\s+salim)\s+)*(?:iner|konar|düşer)\.?$`;
export const konanBalon = (p) => {
  if (!Array.isArray(p?.sahneler)) return p;
  const sahneler = p.sahneler.map((x) => { const m = String(x?.olay || "").match(SEPETTEN_SUZULEN); return m && !/paraşüt|halat|ip(?:le|e)|kuş|güvercin|ördek/iu.test(x.olay) ? { ...x, olay: `Balon yere konmuştur, ${m[1].replace(/^\p{L}/u, (h) => h.toLocaleLowerCase("tr"))} sepetten çıkıp ${/[ae]\s*$/.test(m[2]) ? m[2] : "toprağa "}basar.` } : x; });
  return sahneler.some((x, i) => x !== p.sahneler[i]) ? { ...p, sahneler } : p;
};
// "Koyun dev balonun sepetinde dururken balonun yükselişini izler" (184. deneme): bindiği aracı dışarıdan izleyemez; araç onunla birlikte yükselir.
const BINDIGI = K.iu`^(.*?(?<!\p{L})(balon|gemi|uça[kğ]|tren|kayı[kğ]|sandal|roket|otobüs)\p{L}*\s+(?:sepet|iç|güverte|kabin|kokpit|vagon)\p{L}*[dt][ae]\s+(?:\p{L}+\s+){0,2}?)(dur|otur|bekle|yat)\p{L}*,?\s+(?:[^.]*?\s)?\2\p{L}*\s+(yükseliş|kalkış|havalanış|gidiş|ilerleyiş|uçuş|hareket)\p{L}*\s+(?:izle|seyre)\p{L}*\.?$`, DURUS = { dur: "durur", otur: "oturur", bekle: "bekler", yat: "yatar" }, GIDIS = { yükseliş: "yerden kesilip yükselir", havalanış: "havalanır", uçuş: "havalanır" };
export const bindigiyleGiden = (p) => {
  if (!Array.isArray(p?.sahneler)) return p;
  const sahneler = p.sahneler.map((x) => { const m = String(x?.olay || "").match(BINDIGI), k = (y) => y.toLocaleLowerCase("tr"); return m ? { ...x, olay: `${m[1]}${DURUS[k(m[3])]}, ${k(m[2]).replace(/ğ$/, "k")} onunla birlikte ${GIDIS[k(m[4])] || "ilerler"}.` } : x; });
  return sahneler.some((x, i) => x !== p.sahneler[i]) ? { ...p, sahneler } : p;
};
// "On yaşındaki köylü çocuk, rayların arasındaki çamurlu zeminde ... koşar", "raylarda koşuyor" (192. deneme, "çocuk trene koşuyor"): trenin geldiği rayda koşulmaz, hem mantıksız hem tehlikeli örnektir. Koşan rayın yanındadır. Treni durduran, rayı onaran konu kendi yerinde kalır.
const RAYDA_ISI = K.u`(?<!\p{L})(?:durdur|onar|tamir|makas|makinist|drezin|oyuncak|maket|kırık|kopuk|terk|kurtar|bağlı|sıkış)`, RAYIN = K.gu`(?<!\p{L})(R|r)ay(?:lar(?:ın)?|ın)\s+(?:arasında|üzerinde|üstünde|ortasında)(?=ki(?!\p{L})|(?!\p{L}))`, RAYLARDA = K.gu`(?<!\p{L})(R|r)ay(?:lar)?da(?=\s+(?:\p{L}+\s+){0,2}?koş)`, KOSAN = K.u`(?<!\p{L})(?:koş(?!ul)|atıl|zıpla|sıçra|emekle)`;
export const rayinYaninda = (p, konu = "") => {
  if (!Array.isArray(p?.sahneler) || RAYDA_ISI.test(String(konu).toLocaleLowerCase("tr")) || !/(?<!\p{L})(?:tren|vagon|lokomotif)/iu.test(`${konu} ${JSON.stringify(p.sahneler)}`)) return p;
  const duz = (m) => (typeof m === "string" && m ? m.split(/(?<=[.!?])\s+/).map((c) => (KOSAN.test(c.toLocaleLowerCase("tr")) ? c.replace(RAYIN, (_, h) => `${h}ayların yanında`).replace(RAYLARDA, (_, h) => `${h}ayların yanında`) : c)).join(" ") : m);
  const y = { ...p, sahneler: p.sahneler.map((x) => ({ ...x, olay: duz(x.olay), seslendirme: duz(x.seslendirme) })), ...(p.baslik ? { baslik: duz(p.baslik) } : {}), ...(p.aciklama ? { aciklama: duz(p.aciklama) } : {}) };
  return JSON.stringify(y) === JSON.stringify(p) ? p : y;
};
const RAY_USTUNDE = K.i`^((?:he|she|it|they|the\s+(?:[\w-]+\s+){0,2}?[a-z]+)\s+(?:\w+ly\s+)?(?:runs?|sprints?|dash(?:es)?|stumbles?|hurr(?:y|ies)|rush(?:es)?|leaps?|charges?|scrambles?)\b[^.]*?\s)(?:between|on|over|across|along|down|through)\s+(?=the\s+(?:[\w-]+\s+){0,3}?(?:tracks|rails|railway|railroad)\b)`;
export const rayYaniKare = (p, konu = "") => (!dolu(p) || RAYDA_ISI.test(String(konu).toLocaleLowerCase("tr")) || !/\b(?:train|locomotive|carriage|railcar)\b/i.test(JSON.stringify(p)) ? p : her(p, (m) => cumleler(m).map((c) => (/^the\s+(?:[\w-]+\s+){0,3}?(?:train|locomotive|carriages?|engine|wagons?)\b/i.test(c) ? c : c.replace(RAY_USTUNDE, "$1beside "))).join(" ")));
// "The railway tracks lie on the left, the steam locomotive stands on the right" (192. deneme): lokomotif rayın karşısında, çamurun üstünde çizilir. Tren rayın üstündedir.
const RAY_EN = "(?:[\\w-]+\\s+){0,2}?(?:tracks|rails)", TREN_EN = "(?:[\\w-]+\\s+){0,3}?(?:locomotive|train|railcar|train\\s+carriages?)", DURUR_EN = "(?:lies?|runs?|stands?|stretch(?:es)?|are|is|sits?|waits?|rests?)", ARA_EN = ",?\\s+(?:and\\s+|while\\s+)?the\\s+";
const RAY_TREN = tembel(() => new RegExp(`\\bthe\\s+(${RAY_EN})\\s+${DURUR_EN}\\s+on\\s+the\\s+(left|right)${ARA_EN}(${TREN_EN})\\s+${DURUR_EN}\\s+on\\s+the\\s+(?!\\2)(?:left|right)\\b`, "gi")), TREN_RAY = tembel(() => new RegExp(`\\bthe\\s+(${TREN_EN})\\s+${DURUR_EN}\\s+on\\s+the\\s+(left|right)${ARA_EN}(${RAY_EN})\\s+${DURUR_EN}\\s+on\\s+the\\s+(?!\\2)(?:left|right)\\b`, "gi"));
export const trenRayda = (p) => {
  if (!dolu(p)) return p;
  const duz = (m) => String(m || "").replace(RAY_TREN, (x, ray, yan, tren) => `${x[0]}he ${tren} stands on the ${ray} on the ${yan}`).replace(TREN_RAY, (x, tren, yan, ray) => `${x[0]}he ${tren} stands on the ${ray} on the ${yan}`);
  const dunya = duz(p.dunya), y = her(p, duz);
  return dunya === p.dunya || typeof p.dunya !== "string" ? y : { ...y, dunya };
};
// "The sheep rises rapidly through the soft clouds" (184. deneme): sepeti yazılmayan koyun bulutların arasında tek başına uçar. Olay sepeti ya da kokpiti söylüyorsa canlı onun içinde yükselir.
const SEPETSIZ_UCAN = K.i`^((?:The|A)\s+(?:[\w-]+\s+){0,2}?[a-z]+|He|She|It|They)\s+(?:rises?|soars?|floats?|ascends?|drifts?|climbs?|flies|fly|glides?)\s+(?:(?:rapidly|slowly|gently|quickly|higher|up|upward|silently|smoothly)\s+)*((?:through|into|above|over|toward|among|between|across)\s+(?:[^.]*?\s)?(?:clouds?|sky|air|mist)\b)`, KENDI_UCAN = K.i`\b(?:balloon|plane|biplane|aircraft|bird|eagle|hawk|gull|dragon|kite|smoke|airship|basket)\b`;
export const sepettekiUcan = (p) =>
  !dolu(p) ? p : her(p, (m, i, x) => {
    const olay = String(x.olay || "").toLocaleLowerCase("tr"), arac = /(?<!\p{L})sepet/u.test(olay) && /balloon/i.test(JSON.stringify(p)) ? ["the wicker basket of the hot air balloon", "stand"] : /(?<!\p{L})(?:kokpit|uça[kğ]\p{L}*\s+iç)/u.test(olay) ? ["the cockpit of the plane", "sit"] : null, c = cumleler(m), s = arac && c[0]?.match(SEPETSIZ_UCAN);
    if (!s || KENDI_UCAN.test(s[1]) || /\b(?:basket|cockpit)\b/i.test(c[0])) return m;
    const cok = /^they$/i.test(s[1]);
    return [`${s[1]} ${arac[1]}${cok ? "" : "s"} inside ${arac[0]} as it rises ${s[2]}${c[0].slice(s[0].length)}`, ...c.slice(1)].join(" ");
  });
// Finalde "annesinin şehrindeki kalabalığın önünde durur", yer boş: kalabalık yine ıssız kır yolunda çiziliyordu (180. deneme). Dünyadaki uzak kasabaya varılmıştır.
const VARILAN = K.u`(?<!\p{L})(?:şeh(?:ir|r)|kent|kasaba|köy)(?:i|ü|sı)?n?(?:deki|daki|de|da|e|a|ye|ya)(?!\p{L})`, VARMAK = K.u`(?<!\p{L})(?:kalabalı[kğ]|karşıla|alkış|halk|var(?:ır|ıyor|ıp|dı)|ulaş|gir(?:er|iyor|ip)|coşku|kutla)`, UZAKTAN = K.u`(?<!\p{L})(?:doğru|uzak|bakar|izler|görür|görün|yolun|çalış)`;
export const kasabayaVaran = (p) => {
  const son = dolu(p) && p.sahneler.length > 2 ? p.sahneler.length - 1 : 0, x = son ? p.sahneler[son] : null, o = String(x?.olay || "").toLocaleLowerCase("tr"), ad = x && !String(x.yer || "").trim() && !/\b(?:village|town|city)\b/i.test(x.prompt || "") ? String(p.dunya || "").match(/\b(?:distant|far-?off|faraway)\s+(?:[\w-]+\s+){0,2}?(village|town|city)\b/i)?.[1].toLowerCase() : "";
  return ad && VARILAN.test(o) && VARMAK.test(o) && !UZAKTAN.test(o) ? { ...p, sahneler: p.sahneler.map((y, i) => (i === son ? { ...y, yer: `Elsewhere, on the main street of the ${ad}, its houses standing close on both sides` } : y)) } : p;
};
// "Hoover, büyük bir akvaryumun içinde süzülür", yer "Inside the small round cottage" (186. deneme): akvaryum küvetli evin içine çiziliyordu. Olay adını verdiği yerin içinde geçiyor,
// yazar başka yer yazdıysa ve o yer dünyada da yoksa olayın yeri yazılır. Yalnız başka bir şeyle karışmayan yerler.
const ICINDE_TR = "(?:[ıiuü]n(?:[ıiuü]n)?\\s+(?:iç|ort)\\p{L}*|n[ıiuü]n\\s+(?:iç|ort)\\p{L}*|(?:s[ıi]n)?[dt][ae](?:ki)?|[ıiuü]nd[ae](?:ki)?)(?!\\p{L})";
const OLAY_YERLERI = [
  ["(?:büyük|dev|koca(?:man)?)\\s+(?:bir\\s+)?akvaryum", "aquarium|tank", "a large public aquarium, a tall thick glass wall and deep blue water behind it"], ["hastane", "hospital|clinic|ward|surgery|operating|corridor", "a quiet hospital room, white walls and a metal bed"],
  ["sınıf", "school|class", "a school classroom, rows of wooden desks"], ["müze", "museum|gallery|hall|exhibit", "a wide museum hall, pale stone floor"], ["mağara", "cave|cavern|grotto", "a deep rocky cave, damp stone walls"],
  ["(?:bodrum|mahzen)", "basement|cellar|vault|underground|storeroom|storage", "a low stone cellar, thick walls"], ["ahır", "barn|stable|stall|shed", "an old wooden barn, straw on the floor"], ["(?:hapishane|zindan)", "prison|dungeon|cell|jail", "a narrow stone cell, iron bars on the window"],
  ["postane", "post\\s+office|mail", "a small post office, wooden counter and mail shelves"], ["mahkeme", "court", "a courtroom, dark wooden benches"], ["laboratuvar", "lab", "a laboratory, glass bottles on long tables"], ["kütüphane", "library|bookshel", "a quiet library, tall bookshelves"],
  ["mutfa[kğ]", "kitchen|restaurant|bakery|caf[eé]|house|home|cottage|cabin|hut|apartment|room|counter|stove|oven|hearth|palace|castle|ship|tent", "a working kitchen, a long countertop and hanging pans"],
].map(([tr, en, yer]) => [tembel(() => new RegExp(`(?<!\\p{L})${tr}${ICINDE_TR}`, "u")), tembel(() => new RegExp(`\\b(?:${en})`, "i")), yer]);
// "James Wide, iki bacağı olmayan tekerlekli bir arabayı ... ileriye doğru iter" (188. deneme): bacakları olmayan adam arabayı yürüyerek itiyordu. Kişinin yapamadığı işi olay ona yaptırmaz.
const KISI_DEGIL = "bıça|kuyu|nokta|düğüm|talih|balta|makas|testere|mağara|balı|fare|köstebek|sokak|yol(?!cu)|kütük|ebe|topal|kurşun|tapa|at(?!lı)|köpe|kedi|kurt|yılan|yarasa|karanlı";
const ENGELLER = [
  [K.u`(?<!\p{L})(?:(?:iki\s+)?baca(?:ğı|kları)(?:nı|n)?\s+(?:da\s+)?(?:olmayan|kesil|kaybe|yitir|tutmayan)|bacaksız\s|felçli|tekerlekli\s+sandalye(?:deki|li|ye\s+mahk|siyle|\s+kullan))`, K.u`(?<!\p{L})(?:yürü(?!t)\p{L}*|koş(?!ul|tur|um)\p{L}*|tırman\p{L}*|zıpla\p{L}*|ayağa\s+kalk\p{L}*|(?:araba|vagon)\p{L}*[^.]{0,60}?\s+(?:iter|itiyor|iterek))(?!\p{L})`, "Bacakları olmayan ya da tutmayan kişi yürümez, koşmaz, arabayı arkasından itmez: arabasında ya da sandalyesinde oturur, kendini kollarıyla ilerletir ya da onu başkası iter."],
  [tembel(() => new RegExp(`(?<!\\p{L})(?:kör(?:\\s+bir)?\\s+(?!(?:${KISI_DEGIL}|e[dt]|ol))\\p{L}{3,}|görme\\s+engelli|gözleri\\s+görmeyen)`, "u")), K.u`(?<!\p{L})(?:gör(?:ür|üyor|ünce|üp)|bak(?:ar|ıyor|arak|ıp)|izler|izliyor|gözlerini\s+dik\p{L}*|fotoğraf\p{L}*\s+(?:çeker|bakar))(?!\p{L})`, "Görmeyen kişi bakmaz ve görmez: eliyle dokunur, sesi dinler, kokuyu alır."],
  [K.u`(?<!\p{L})(?:sağır(?:\s+bir)?\s+(?!e[dt]|ol)\p{L}{3,}|işitme\s+engelli|kulakları\s+duymayan)`, K.u`(?<!\p{L})(?:duy(?:ar|uyor|unca|up)|sesini?\s+dinle\p{L}*|kulak\s+(?:verir|kabart\p{L}*))(?!\p{L})`, "Duymayan kişi sesi duymaz: titreşimi eliyle hisseder, ışığı ve hareketi görür."],
  [K.u`(?<!\p{L})(?:tek\s+kollu|(?:bir\s+)?kolu\s+olmayan|(?:bir\s+)?kolunu\s+(?:kaybe|yitir)\p{L}*)`, K.u`(?<!\p{L})(?:iki|her\s+iki)\s+(?:eli|kolu)\p{L}*(?!\p{L})`, "Tek kollu kişinin işi iki elle yapılmaz: tek eliyle, dişiyle ya da diziyle sabitleyerek yapar."],
], ENGEL_KALKAR = K.u`(?<!\p{L})(?:ilk\s+(?:kez|defa)|ameliyat|iyileş|mucize|yeniden\s+(?:yürü|gör|duy)|(?:yürü|gör|duy)me\p{L}*\s+(?:başla|öğren)|protez|takma\s+baca|tahta\s+baca|rüya|hayal|cihaz|robot)`;
const HAYVAN_KAHRAMAN = K.u`(?<!\p{L})(?:köpe[kğ]|kedi|babun|maymun|papağan|eşe[kğ]|kuş|güvercin|yunus|fok|kurt|tay|midilli)(?!\p{L}*c[ıiuü])`;
/** Kişinin yapamadığı işi yaptığı olay ve düzeltmesi; yoksa null. kahraman: hikâyenin kahramanının adı. */
export const engelineAykiri = (konu, olaylar, kahraman = "") => {
  const kucuk = (x) => String(x || "").toLocaleLowerCase("tr"), k = kucuk(konu);
  if (ENGEL_KALKAR.test(k)) return null;
  for (const [engel, yapar, dogrusu] of ENGELLER) {
    if (!engel.test(k)) continue;
    // "Kör adamın köpeği yolu bulur": görmeyen adamdır, köpek görür. Tamlayan ekinden sonra gelen ad ve hayvan kahraman listeye girmez.
    const obek = (k.match(new RegExp(`${engel.source}(?:\\s+\\p{L}+){0,2}`, "u"))?.[0] || "").split(/\s+/), sahip = obek.findIndex((x, i) => i && /(?:[ıiuü]n)$/u.test(x) && !/^(?:kadın|gelin|kaptan\p{L}*)$/u.test(x) && /[ıiuü]$/u.test(obek[i + 1] || ""));
    const kisi = sahip > 0 ? [...obek.slice(0, sahip), obek[sahip].replace(/(?<=[aeıioöuü])n[ıiuü]n$|[ıiuü]n$/u, "").replace(/ğ$/, "k")] : obek, bas = kucuk(kahraman).split(/\s+ve\s+|[,(]/)[0];
    const adlar = [...(HAYVAN_KAHRAMAN.test(bas) || (sahip > 0 && !bas.includes(kisi.at(-1))) ? [] : bas.split(/\s+/)), ...kisi].filter((x) => x.length > 2 && !/^(?:bir|iki|kör|tek|genç|yaşlı|küçük|görme|engelli|işitme|sağır|felçli|tekerlekli|sandalye\p{L}*|bacağ\p{L}*|bacak\p{L}*|kaybeden|olmayan|kolu\p{L}*|kollu)$/u.test(x));
    for (const olay of olaylar || []) {
      const o = kucuk(olay), ozne = o.split(/\s+/).slice(0, 3).join(" ").replace(/[,.].*$/, "");
      if (ENGEL_KALKAR.test(o) || !yapar.test(o) || !adlar.some((a) => new RegExp(`(?<!\\p{L})${a.replace(/[^\p{L}]/gu, "")}(?!\\p{L}|['’])`, "u").test(ozne))) continue;
      return { olay: String(olay).trim(), dogrusu };
    }
  }
  return null;
};
// "Nöbetçi surun taş dişleri arasında dururken" (271. deneme): film kalenin avlusunda başlıyordu, yer boş kalınca nöbetçi avludaki duvara yaslanıyor, anahtar yine de hendeğe düşüyordu.
const SUR_USTU = K.u`(?<!\p{L})(?:sur(?:un|ların)\s+(?:taş\s+)?(?:diş|üst|tepe)\p{L}*|sur(?:da|larda)|mazgal\p{L}*\s+(?:ara|ön|ard)\p{L}*)(?!\p{L})`, SUR_YERI = "Elsewhere, on top of the high stone rampart, between its stone teeth";
// "Elsewhere, in the dark moat below the rampart ... He watches from above ... Waist-up medium shot" (aynı deneme): kişi hendeğin içine, beline kadar suya çizilir. Aşağıdan bakan kamerada yukarıda ve küçüktür.
const YUKARIDAN_BAKAR = K.i`^(He|She)\s+(?:watches|looks|stares|peers|gazes)\s+(?:down\s+)?from\s+(?:high\s+)?above\b[^.]*\.?$`, DIBINDE_GECER = K.i`\b(?:below|beneath|moat|bottom\s+of|foot\s+of)\b`;
const yukaridanBakan = (x) => {
  if (typeof x?.prompt !== "string" || !DIBINDE_GECER.test(String(x.yer || ""))) return x;
  const c = cumleler(x.prompt), i = c.findIndex((y) => YUKARIDAN_BAKAR.test(y));
  if (i < 0) return x;
  const kamera = `Low-angle wide shot, static camera, the high edge and ${/\b(?:moat|water|river|sea|lake)\b/i.test(x.yer) ? "the dark water" : "the ground"} below both in the frame.`;
  const kalan = c.map((y, k) => (k === i ? `High above, ${c[i].match(YUKARIDAN_BAKAR)[1].toLowerCase()} leans over the edge, small against the sky.` : KAMERALI.test(y) ? "" : y)).filter(Boolean);
  return { ...x, prompt: [...kalan, kamera].join(" ") };
};
export const olayinYeri = (p) => {
  if (!dolu(p)) return p;
  let onceki = null;
  const kopya = (yer) => !String(yer || "").trim() || p.sahneler.filter((y) => y?.yer === yer).length > 1; // yazar yeri düşünmeden aynı satırı çoğalttıysa
  const sahneler = p.sahneler.map((x) => {
    if (SUR_USTU.test(String(x?.olay || "").toLocaleLowerCase("tr")) && !String(x.yer || "").trim() && !/\b(?:rampart|battlement|parapet|wall\s*walk|on\s+top)/i.test(String(p.dunya || "").split(/[.;]\s/)[0])) return { ...x, yer: SUR_YERI };
    const o = String(x?.olay || "").toLocaleLowerCase("tr"), yer = OLAY_YERLERI.find(([tr]) => tr.test(o)) || (onceki && /(?<!\p{L})akvaryum\p{L}*/u.test(o) ? onceki : null);
    onceki = yer;
    if (!yer || !kopya(x.yer) || /(?<!\p{L})(?:oyuncak|maket|minyatür|resim|resmi|rüya|hayal|düşün|hatırla)\p{L}*/u.test(o) || yer[1].test(`${x.yer || ""} ${p.dunya || ""}`)) return x;
    return { ...x, yer: `Elsewhere, inside ${yer[2]}` };
  });
  const son = sahneler.map(yukaridanBakan);
  return son.some((x, i) => x !== p.sahneler[i]) ? { ...p, sahneler: son } : p;
};
// "He places the old kitchen knife on a bright, polished steel countertop", yer "Inside the modern subway station" (254. deneme): yolculuk metroda başlıyor, final yeni mutfakta geçiyordu, tezgâh metro
// peronuna çiziliyordu. Dünya bir istasyon, sokak ya da açık yerse ve sahne mutfağın kapısını, tezgâhını söylüyorsa o sahne mutfaktadır; istasyonu anan cümlesi çıkar.
const MUTFAKTA = K.i`\bkitchen\s+(?:surface|counter\w*|entrance|door\w*|floor|wall|stove|sink|island|window)\b|\b(?:in|inside|into|across|of)\s+(?:the|an?|his|her)\s+(?:[\w-]+,?\s+){0,3}kitchen\b(?!\s+(?:knife|knives|towel|chair|table|clogs|apron|scale|tool)s?\b)|\bcountertop\b`;
const MUTFAKSIZ_YER = K.i`\b(station|platform|terminal|airport|street|alley|road|bridge|harbor|square|park|forest|field)\b`, MUTFAGI_OLUR = K.i`\b(?:kitchens?|restaurants?|baker(?:y|ies)|caf[eé]s?|diner|food|stall|market|counters?|countertops?|camp\w*)\b`;
export const mutfaktaGecen = (p) => {
  const dunya = String(p?.dunya || ""), baska = dunya.split(/[.;]/)[0].match(MUTFAKSIZ_YER)?.[1];
  if (!dolu(p) || !baska || MUTFAGI_OLUR.test(dunya)) return p;
  const kopya = (yer) => !String(yer || "").trim() || p.sahneler.filter((y) => y?.yer === yer).length > 1;
  return { ...p, sahneler: p.sahneler.map((x) => {
    if (typeof x?.prompt !== "string" || !MUTFAKTA.test(x.prompt) || !kopya(x.yer)) return x;
    const prompt = cumleler(x.prompt).filter((c, i) => !i || !new RegExp(`\\b${baska}\\b`, "i").test(c)).join(" ");
    return { ...x, prompt, yer: `Elsewhere, inside a working kitchen, a long ${/\b(?:steel|metal|stainless|modern)\b/i.test(x.prompt) ? "steel" : "wooden"} countertop and hanging pans` };
  }) };
};
// "Stepping onto the bus's metal stairs, she ... moves quickly into the bright interior", yer "Interior of a glass-walled bus stop" (258. deneme): binen kişi durağın içine çiziliyor, otobüs görünmüyordu. Taşıta bindiği sahne açık kapının ağzındadır.
const TASITA_BINER = K.i`\b(?:board(?:s|ing)?|(?:step|climb|get|hop|jump|hurr[iy]|rush|walk)(?:e?s|p?ing|ting)?\s+(?:up\s+)?(?:onto|on|into|aboard))\s+(?:the|an?)\s+(?:[a-z-]+\s+){0,2}?(bus|coach|tram|train|streetcar)\b(?!\s+(?:stop|station|shelter|platform|track|ticket|driver|roof|top|bridge|depot|yard|line)|['’]s\s+(?:roof|top|office|house|room))`, DURAK_YERI = K.i`\b(?:bus\s+(?:stop|shelter|station)|tram\s+stop|(?:train|railway|metro|subway)\s+(?:station|platform)|platform|roadside|station)\b`;
// "does not board", "sees him board": binen kahraman değildir. "steps into the train compartment and sits by the window": kapıda değil içeridedir.
const BINMEYEN = K.i`\b(?:about\s+to|wants?\s+to|tries\s+to|refuses\s+to|fails\s+to|before|without|not|never|n['’]t|almost|nearly)\s+(?:\w+\s+)?$|\b(?:sees?|seeing|watch(?:es|ing)?|lets?|helps?|helping|makes?|hears?)\s+(?:[\w'’-]+\s+){1,5}$|\b(?:him|them)\s+$`, ICINDE_OTURAN = K.i`\b(?:compartment|carriage|cabin|aisle|(?:sits?|sitting|settles?|sinks?)\s+(?:down\s+)?(?:by|in|into|on|at|beside|near|next)|takes?\s+(?:a|the|her|his)\s+(?:\w+\s+)?seat)\b`;
export const tasitaBinen = (p) => {
  const dunya = String(p?.dunya || "");
  if (!dolu(p) || !DURAK_YERI.test(dunya.split(/[.;]/)[0])) return p;
  const kopya = (yer) => !String(yer || "").trim() || p.sahneler.filter((y) => y?.yer === yer).length > 1;
  const sahneler = p.sahneler.map((x) => {
    const t = typeof x?.prompt === "string" && kopya(x.yer) ? x.prompt.match(TASITA_BINER) : null;
    return !t || BINMEYEN.test(x.prompt.slice(0, t.index)) ? x : { ...x, yer: ICINDE_OTURAN.test(x.prompt.slice(t.index)) ? `Elsewhere, inside the passenger cabin of a ${t[1].toLowerCase()}, rows of seats beside wide windows` : `Elsewhere, inside the open front door of a ${t[1].toLowerCase()}, two metal steps and rows of lit seats` };
  });
  return sahneler.some((x, i) => x !== p.sahneler[i]) ? { ...p, sahneler } : p;
};
// "He crawls through the narrow entrance toward the rusted metal box, both of his arms wrapped around its heavy edges" (259. deneme): kutuya sarılmış adam aynı kutuya doğru emekliyor, karede iki kutu çıkar. Kucağındaki eşyaya gidilmez. Yalnız filmin ana eşyasında: "runs toward the barn, arms wrapped around its neck" keçinin boynudur.
const SARILDIGI = K.gi`,?\s+towards?\s+(the|an?|his|her)\s+((?:[\w'’-]+\s+){0,3}?[\w'’-]+)(,\s+(?:both\s+(?:of\s+)?)?(?:his|her|its)?\s*(?:arms?|hands?)\s+(?:tightly\s+|firmly\s+)?(?:wrapped|clasped|locked|clenched|gripping|clutching)\s+(?:tightly\s+|firmly\s+)?(?:around\s+|on\s+)?)its\b`;
export const kucagindakineGiden = (p) => {
  const ad = String(p?.nesne?.ad || "").trim().replace(/^(?:the|an?|his|her)\s+/i, "").toLowerCase();
  return !dolu(p) || !ad ? p : { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt !== "string" ? x : { ...x, prompt: x.prompt.replace(SARILDIGI, (hepsi, _, esya, kol) => (esya.toLowerCase() === ad || ad.endsWith(` ${esya.toLowerCase()}`) ? `${kol}the ${esya}'s` : hepsi)) })) };
};
// Olay "battaniyeye sarılı bebeği kaldırır" derken çekim "both of his arms wrapped around the baby tag as he lifts the bundle" yazdı (369. deneme); "Bebek kucağında koşar" sahnesinde de adam bebek arabasına sarılmıştı (33).
// Kucaktaki bebek ana eşyanın adıyla ya da "bundle" diye geçince hiç çizilmiyordu. İki kolu dolu kişi emeklemez, dizinin üstündedir.
const BEBEK_KUCAKTA = K.iu`(?<!(?:bez|oyuncak|tahta|porselen|plastik|boş|taş|göz|örgü)\s)(?<!\p{L})(?:bebe(?:ği(?:ni)?|k)(?!\p{L})(?!\s+(?:araba|telsi|künye|mama|beşi|ayakkab|battaniy|patik|giysi|oda|koltu|bez|şişe|biberon|göz|gibi))[^.]*?(?<!\p{L})(?:kaldır|çıkar|kuca|taşı|sar(?![ıi]l[ıi])|tutar|uzat|kurtar|bastır|götür|koşar))`;
const KUNDAK = K.i`\b(?:the|an?|his|her)\s+(?:(?:tiny|small|little|shivering|wrapped|swaddled|soft|heavy|fragile|warm|precious)\s+)*(?:bundle|shape)\b`, KUNDAK_KALKAR = K.gi`,?\s+(?:as|while)\s+(?:he|she)\s+(?:\w+ly\s+)?(?:lifts|raises|holds|carries|cradles|clutches|pulls)\s+(?:up\s+)?(?:the|an?)\s+(?:\w+\s+){0,2}bundle(?:\s+(?:up|out|close|free|upward))?\b`;
export const kucaktakiBebek = (p) => {
  const ad = String(p?.nesne?.ad || "").trim().replace(/^(?:the|an?|his|her)\s+/i, ""), bebek = /\b(?:baby|infant|newborn|toddler)\b/i;
  if (!dolu(p) || [p.ikinci, p.ucuncu].some((k) => bebek.test(`${k?.ad || ""} ${turu(k?.tarif)}`)) || bebek.test(turu(p.karakter))) return p;
  const esya = ad ? `(?:the|an?|his|her)\\s+${ad.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?![’'-])` : "", sarili = esya && new RegExp(`,?\\s+(?:with\\s+)?both\\s+(?:of\\s+)?(?:his|her)\\s+(?:arms|hands)\\s+(?:\\w+ly\\s+)?(?:wrapped|clasped|locked|folded)\\s+(?:\\w+ly\\s+)?around\\s+${esya}`, "i");
  // Paltosuna saran adamın bebeği sonraki karede battaniyeli olmaz: battaniye yalnız olaylardan birinde anılıyorsa yazılır.
  const yavru = p.sahneler.some((x) => /battaniye|kunda[kğ]/iu.test(x?.olay || "")) ? "a small baby wrapped in a thick grey blanket" : "a small bundled baby";
  return her(p, (m, i, x) => {
    if (!BEBEK_KUCAKTA.test(x.olay || "") || bebek.test(ad ? m.replace(new RegExp(ad.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), "gi"), " ") : m)) return m;
    const c = cumleler(m), kalkar = /(?<!\p{L})(?:kaldır|çıkar|kurtar)/iu.test(x.olay);
    if (sarili && sarili.test(c[0])) c[0] = c[0].replace(KUNDAK_KALKAR, "").replace(sarili, `, ${kalkar ? "lifting" : "holding"} ${yavru} in both arms`).replace(/^((?:He|She)\s+)crawls\s+(?:\w+ly\s+)?(?:through|into|along)\b/, "$1kneels in");
    else if (KUNDAK.test(c[0])) c[0] = c[0].replace(KUNDAK, /\b(?:blanket|coat|fabric|cloth|jacket|shawl|wool)\b/i.test(c[0]) ? "a small baby" : yavru);
    else return m;
    return c.map((y, n) => (n ? y.replace(KUNDAK, (z) => (/^[A-Z]/.test(z) ? "The small baby" : "the small baby")) : y)).join(" ");
  });
};
// "He places the old kitchen knife on a countertop and cuts a fresh green vegetable" (254. deneme): bıraktığı bıçakla kesiyor, karede bıçak hem tezgâhta hem elindedir. Kullandığı alet elindedir.
// Kılıfında taşınan bıçak keserken kılıfından çıkmıştır: tarifteki "inside a sheath" her kareye kılıflı bıçak çizdirir.
const KESEN_IS = "cuts?|slices?|chops?|carves?|peels?|writes?|paints?|sews?|engraves?|trims?", KILIFTA = K.i`\s+(?:inside|in|within|tucked\s+in(?:to|side)?|sheathed\s+in)\s+(an?|its)\s+((?:[\w-]+,?\s+){0,4}(?:sheath|scabbard))\b`;
export const kullanirkenElde = (p) => {
  const ad = String(p?.nesne?.ad || "").trim().replace(/^(?:the|an?|his|her)\s+/i, "");
  if (!dolu(p) || !/\b(?:knife|dagger|brush|pen|pencil|quill|needle|scissors|chisel|blade|sword|cleaver)$/i.test(ad)) return p;
  const isim = `(?:the|his|her)\\s+${ad.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`, kalip = new RegExp(`\\b(?:places?|puts?|sets?|lays?|rests?)\\s+(${isim})\\s+((?:on|onto)\\s+[^.]*?)\\s+and\\s+(?:then\\s+)?((?:${KESEN_IS})\\b[^.,]*)`, "i");
  const q = her(p, (m) => m.replace(kalip, (_, esya, yer, is) => `${is} ${yer.replace(/^onto/i, "on")} with ${esya}`));
  const kilif = String(q.nesne.tarif || "").match(KILIFTA);
  const keser = new RegExp(`\\b(?:${KESEN_IS})\\b[^.]*\\bwith\\s+(${isim})(?!['’-])`, "i");
  if (!kilif || !q.sahneler.some((x) => keser.test(String(x?.prompt || "")))) return q;
  const kin = kilif[2].split(/[\s,]+/).slice(-2).join(" ");
  return { ...her(q, (m) => (keser.test(m) ? m.replace(keser, (c, esya) => c.replace(esya, `the bare blade of ${esya}, its empty ${kin} lying beside the board`)) : /\b(?:sheath|scabbard)/i.test(m.split(/(?<=[.!?])\s+/)[0]) ? m : m.replace(new RegExp(`\\b${isim}\\b(?!['’-])`, "i"), (e) => `${e} in its ${kin}`))), nesne: { ...q.nesne, tarif: q.nesne.tarif.replace(KILIFTA, (_, a, k) => ` with ${/^its$/i.test(a) ? "its" : a} ${k}`) } };
};
// "She opens the door. He hands it to her": ikinci kişi planda var, sahnede yalnız zamirle geçiyor; adı geçmeyince tarifi hiçbir kareye yazılmıyor, her sahnede başka biri çiziliyordu (denetimin uydurma filmleri).
// Cinsi kahramandan ve öteki yan kişiden ayrıysa zamir onundur: her sahnede ilk geçtiği yerde adıyla anılır.
const TARIF_KADIN = K.i`\b(?:woman|girl|mother|grandmother|lady)\b`, TARIF_ERKEK = K.i`\b(?:man|boy|father|grandfather)\b`;
const tarifCinsi = (x) => { const bas = String(x || "").split(",")[0], k = TARIF_KADIN.test(bas), e = TARIF_ERKEK.test(bas); return k === e ? "" : k ? "k" : "e"; };
// "The girl hands him a cup. She smiles.", "His wife pours tea. She sits down.", "The ship leaves the harbor. She sails at dawn.": zamir sahnedeki öteki kadının ya da geminindir. Aynı cinsten biri bir kez anılınca sonraki sahnelerde de
// zamirin kimi gösterdiği belirsizdir; gemi, hayvan ve cinsi söylenmeyen kişi ("the nurse") yalnız kendi sahnesinde karıştırır. Kahramanın tarifinde geçen söz ("nurse") başka kişi sayılmaz.
const BASKA_KADIN = K.i`\b(?:wom[ae]n|girls?|girlfriend|wife|wives|(?:grand|god|step)?mothers?|mom|mum|mama|granny|grandma|(?:grand|step)?daughters?|(?:step)?sisters?|aunt|niece|lady|ladies|bride|queen|princess|duchess|empress|widow|witch|nun|maid|waitress|actress|ballerina|seamstress|midwife|nanny|mermaid|fairy|goddess|heroine|hostess|stewardess|landlady)\b`;
const BASKA_ERKEK = K.i`\b(?:m[ae]n|boys?|boyfriend|husband|(?:grand|god|step)?fathers?|dad|papa|grandpa|(?:grand|step)?sons?|(?:step)?brothers?|uncle|nephew|groom|king|prince|duke|emperor|monk|wizard|waiter|actor|gentleman|gentlemen|lord|knight|sir|hero|landlord|[a-z]+(?:man|men)(?<!\b(?:wo|hu|ger|ro|otto|talis|abdo|speci|o)m[ae]n))\b`;
const BASKA_BELIRSIZ = K.i`\b(?:nurse|neighbou?r|teacher|doctor|soldier|stranger|friend|customer|passenger|student|child|kid|baby|toddler|teenager|cousin|twin|guest|guard|officer|sailor|captain|pilot|driver|baker|chef|cook|vendor|seller|clerk|shopkeeper|farmer|dancer|singer|artist|painter|tailor|carpenter|shepherd|thief|ghost|robot|android|angel|ship|boat|vessel|ferry|yacht|schooner|steamer|cat|kitten|dog|puppy|horse|mare|foal|donkey|cow|calf|goat|sheep|lamb|hen|rooster|bird|owl|eagle|lion|lioness|tiger|bear|wolf|fox|deer|elephant|whale|dolphin|monkey|rabbit)s?\b`;
export const zamirdenAda = (p) => {
  if (!dolu(p)) return p;
  let q = p;
  for (const y of ["ikinci", "ucuncu"]) {
    const ad = String(p[y]?.ad || "").trim().replace(/^(?:the|an?)\s+/i, ""), c = tarifCinsi(p[y]?.tarif), oteki = p[y === "ikinci" ? "ucuncu" : "ikinci"];
    if (!/^[a-z][a-z' -]+$/.test(ad) || !c || tarifCinsi(p.karakter) === "" || [p.karakter, oteki?.tarif].some((t) => tarifCinsi(t) === c)) continue;
    const son = ad.split(/\s+/).at(-1);
    if (p.sahneler.some((x) => new RegExp(`\\b${son}`, "i").test(String(x?.prompt || "")))) continue;
    const [ozne, nesne, iyelik] = c === "k" ? ["She", "her", "her"] : ["He", "him", "his"], kahraman = `${p.karakter} ${p.kahraman || ""}`.toLowerCase();
    let baskasi = false;
    q = her(q, (m) => {
      baskasi ||= (c === "k" ? BASKA_KADIN : BASKA_ERKEK).test(m);
      if (baskasi || (m.match(new RegExp(BASKA_BELIRSIZ.source, "gi")) || []).some((w) => !kahraman.includes(w.toLowerCase().replace(/s$/, "")))) return m;
      const o = m.replace(new RegExp(`(^|[.!?]\\s+)${ozne}\\b(?!['’])`), `$1The ${ad}`);
      if (o !== m) return o;
      const arada = m.replace(new RegExp(`\\b(and|as|while|but|when|then)\\s+${ozne.toLowerCase()}\\b(?!['’])`), `$1 the ${ad}`);
      if (arada !== m) return arada;
      // "her hand" iyelik, "to her" nesnedir: ardından ad gelmiyorsa kişinin kendisidir.
      const hal = m.replace(new RegExp(`\\b${nesne}\\b(?=\\s*(?:[,.;!?]|$|\\s(?:and|with|on|in|to|from|by|at|as|while|into|across|through|toward|towards|close|gently|tightly|up|down|back|over)\\b))`), `the ${ad}`);
      return hal !== m ? hal : m.replace(new RegExp(`\\b${iyelik}\\b`), `the ${ad}'s`);
    });
  }
  return q;
};
// "pressing his fingers against the leaking sand of the sand hourglass" (301. deneme): her sahnede elde tutulan kum saati hiçbir yerde tarif edilmiyor, asıl eşya bebek telsiziydi; üç karede üç ayrı kum saati çizilir.
// Birden çok sahnede geçen, en az birinde kişinin elinde ya da üstünde olan ve hiç tarif edilmemiş ikinci eşya her sahnede aynı sözle yazılır. Taşıtların rengi TASITLAR'dadır. Rengi konuda, olayda ya da karede söyleniyorsa dokunulmaz.
const ESYA_GORUNUSU = [
  ["(?:sand\\s+)?hourglass", "hand-sized dark wood-framed"], ["lantern", "dented dark green metal"], ["suitcase", "worn brown leather"], ["radio", "small dark wooden"], ["ladder", "long pale wooden"], ["basket", "round brown wicker"], ["bucket", "dented grey metal"], ["umbrella", "plain black"],
  ["notebook", "small black-covered"], ["diary", "small brown leather-bound"], ["telescope", "long brass"], ["compass", "small round brass"], ["music\\s+box", "small dark wooden"], ["typewriter", "old black"], ["teapot", "round white porcelain"], ["rocking\\s+chair", "dark wooden"], ["backpack", "dark green canvas"],
  ["kite", "plain red diamond-shaped", "plain cream diamond-shaped"], ["wheelbarrow", "rusty grey metal"], ["toolbox", "dented red metal"], ["birdcage", "small round brass"],
];
const TARIFLI_ESYA = K.i`\b(?:red|crimson|scarlet|orange|amber|yellow|gold(?:en)?|green|blue|navy|teal|turquoise|purple|violet|pink|white|ivory|cream|beige|black|gr[ae]y|silver|brown|copper|bronze|brass|wooden|wood(?:-framed)?|oak|metal|iron|steel|tin|plastic|leather|wicker|canvas|paper|porcelain|ceramic|stone|glass(?:-\w+)?|colou?r\w*)\b`;
const RENKLI_SOZ_TR = K.u`(?<!\p{L})(?:kırmızı|sarı(?!l)|mavi|yeşil|beyaz|siyah|mor|turuncu|pembe|kahverengi|gri|altın|gümüş|ahşap|tahta|demir|pirinç|cam|deri)(?!\p{L}{4})`;
// "the kite patch, a small square of teal fabric ... sewn onto the kite's sail" (2 Ocak 18:00): tarif yamanındır, uçurtmanın değil; üç sahnede üç ayrı uçurtma çizildi.
const ESYA_PARCASI = K.i`\s(?:patch|button|handle|strap|lid|string|scrap|piece|tail|key|lock|label|wheel|cover)$`;
export const tarifsizEsya = (p, konu = "") => {
  if (!dolu(p) || p.sahneler.length < 2) return p;
  const parca = ESYA_PARCASI.test(String(p.nesne?.ad || "")) ? "" : [p.nesne?.ad, p.nesne?.tarif].join(" "), kisi = [parca, p.karakter, p.ikinci, p.ucuncu].join(" "), hepsi = [p.dunya, ...p.sahneler.map((x) => x?.prompt)].join(" "), tr = [konu, ...p.sahneler.map((x) => x?.olay)].join(" ").toLocaleLowerCase("tr");
  for (const [ad, olagan, yamali] of ESYA_GORUNUSU) {
    // Yaması anlatılan uçurtmayı kare kodu krem çizer (#1190); yama da kremse kırmızı kalır ki ikisi karışmasın.
    const sozu = yamali && !parca && new RegExp(`\\b(?:${ad})\\b`, "i").test(p.nesne.ad) && !/\b(?:cream|white|ivory|beige)\b/i.test(p.nesne.tarif || "") ? yamali : olagan;
    const gecen = new RegExp(`\\b(?:${ad})\\b`, "i");
    if (!gecen.test(hepsi) || gecen.test(kisi) || new RegExp(`\\b(?:${ad})s\\b`, "i").test(hepsi) || RENKLI_SOZ_TR.test(tr)) continue;
    const anan = new RegExp(`\\b(the|his|her|its|their|an?)\\s+((?:(?!(?:of|and|or|with|from|in|on|to|the|an?|his|her|its|their)\\b)[\\w-]+,?\\s+){0,4}?)(${ad})\\b(?!\\s+(?:light|glow|flame|beam)|['’-]?s?\\s+(?:is|made|of)\\s+(?:\\w+\\s+)?(?:red|blue|green|wood|metal|brass))`, "gi");
    const gorulen = [...hepsi.matchAll(anan)], elinde = p.sahneler.filter((x) => gecen.test(String(x?.prompt || ""))).length;
    if (elinde < 2 || !gorulen.length || !p.sahneler.some((x) => String(x?.prompt || "").split(/(?<=[.!?])\s+/).some((c) => gecen.test(c) && /\b(?:he|she|his|her|they|their)\b/i.test(c))) || gorulen.some((m) => TARIFLI_ESYA.test(m[2])) || new RegExp(`\\b(?:${ad})\\b[^.;]{0,40}\\b(?:painted|made\\s+of|with\\s+an?\\s+\\w+\\s+(?:handle|frame|cover))\\b`, "i").test(hepsi)) continue;
    const yaz = (m) => { let ilk = true; return m.replace(anan, (z, t, s, e) => { if (!ilk) return z; ilk = false; return `${/^an?$/i.test(t) && !s ? (t[0] === "A" ? "A" : "a") : t} ${s}${sozu} ${e}`; }); };
    p = { ...p, ...(typeof p.dunya === "string" ? { dunya: yaz(p.dunya) } : {}), sahneler: p.sahneler.map((x) => (typeof x?.prompt !== "string" || x.prompt.length > 1450 ? x : { ...x, prompt: yaz(x.prompt) })) };
  }
  return p;
};
// "the broken pocket watch begins to pulse with life ... The rhythmic movement of the internal pendulum is visible" (255. deneme): cep ve kol saatinde sarkaç yoktur, denge çarkı vardır; "canlanan" eşya ise
// karede ışıldayıp atan bir şeye döner. Duvar saati, metronom ve evdeki büyük saat varken dokunulmaz.
const KUCUK_SAAT = K.i`\b(?:pocket|wrist)[\s-]?watch\b`, SARKACLI = K.i`\b(?:clocks?|metronome)\b`;
export const kucukSaat = (p) => {
  const hepsi = [p?.nesne?.ad, p?.nesne?.tarif, ...(p?.sahneler || []).map((x) => x?.prompt)].join(" ");
  if (!dolu(p) || !KUCUK_SAAT.test(hepsi)) return p;
  const sarkac = SARKACLI.test(`${hepsi} ${p.dunya || ""}`);
  const duz = (m) => m.replace(/\b(begins?|starts?)\s+to\s+(?:pulse|throb|hum|beat|stir)\s+with\s+life\b/gi, "$1 to tick").replace(/\b(?:pulses|throbs|hums|beats|comes|springs)\s+(?:with|to)\s+life\b/gi, "starts to tick");
  return her(p, (m) => (/\bwatch\b/i.test(m) ? duz(sarkac ? m : m.replace(/\b(?:(?:internal|inner|tiny|small|little|brass|swinging|golden)\s+){0,3}pendulum\b/gi, "tiny balance wheel")) : m));
};
// "He looks through his thick spectacles toward the glass" (255. deneme): gözlük yalnız ikinci sahnede yazılmış, kişinin tarifinde yok; öteki iki karede aynı adam gözlüksüz çizilir. Film boyunca takılan gözlük tarife yazılır.
// Gözlüğü takan, çıkaran, arayan ya da iki kişiden hangisinin olduğu belirsiz film olduğu gibi kalır.
const GOZLUK = "(?:spectacles|eyeglasses|(?:reading\\s+)?glasses)", GOZLUK_TAKAN = tembel(() => new RegExp(`\\b(through|over|above|behind|adjusts|adjusting|pushes\\s+up|pushing\\s+up)\\s+(?:the\\s+(?:top|rim|edge)s?\\s+of\\s+)?(his|her)\\s+(?:[\\w-]+,?\\s+){0,3}?${GOZLUK}\\b`, "gi"));
const GOZLUK_ELDE = tembel(() => new RegExp(`\\b(?:tak(?:es|ing)\\s+off|put(?:s|ting)\\s+on|remov\\w+|wip\\w+|clean\\w*|drop\\w*|search\\w*|find\\w*|hold\\w*|pick\\w*|break\\w*|broken|cracked|lost|fold\\w*)\\s+(?:[\\w-]+\\s+){0,4}?${GOZLUK}\\b`, "i"));
export const gozlukTarifte = (p) => {
  const c = tarifCinsi(p?.karakter), kisi = String(p?.karakter || "");
  if (!dolu(p) || !c || new RegExp(`\\b${GOZLUK}|\\bgoggles\\b`, "i").test(kisi) || [p.ikinci?.tarif, p.ucuncu?.tarif].some((t) => tarifCinsi(t) === c)) return p;
  const hepsi = p.sahneler.map((x) => String(x?.prompt || "")).join(" "), onun = c === "k" ? "her" : "his";
  if (GOZLUK_ELDE.test(hepsi) || ![...hepsi.matchAll(new RegExp(GOZLUK_TAKAN.source, "gi"))].some((m) => m[2].toLowerCase() === onun)) return p;
  return { ...her(p, (m) => m.replace(new RegExp(GOZLUK_TAKAN.source, "gi"), (_, i, o) => `${i} ${o} glasses`).replace(/\s+through\s+(?:his|her)\s+glasses(?=\s+(?:at|toward|towards|into|down|up)\b)/gi, "")), karakter: `${kisi.replace(/[.\s]+$/, "")}; thin round metal-rimmed glasses` };
};
/** Bu kuralın yazdığı yer ana mekâna geri çekilmez. */
export const OLAY_YERI_YAZILI = tembel(() => new RegExp(`^${SUR_YERI}|^Elsewhere, inside (?:${OLAY_YERLERI.map(([, , y]) => y.split(",")[0]).join("|")}|the open front door of a |the passenger cabin of a )`));
/** Polisin kovaladığı araba: "polis kovalıyor" konusunda yalnız siren sesi ve ışığı yazılmıştı, hiçbir karede polis arabası yoktu. */
const ARABA_TR = K.u`(?<!\p{L})(?:araba|otomobil|taksi|kamyon|minibüs)\p{L}*`, POLIS_TR = K.u`(?<!\p{L})polis(?!iye)\p{L}*`, KACAR_TR = K.u`(?<!\p{L})(?:koval[aıi]|peşin|takip|kaç(?:ıyor|ar(?!k)|an|arken|maya))\p{L}*`;
export const kovalayanAraba = (p, konu = "") => {
  const k = String(konu || "").toLocaleLowerCase("tr");
  if (!dolu(p) || !ARABA_TR.test(k) || !POLIS_TR.test(k) || !KACAR_TR.test(k) || /oyuncak|maket|polis\s+arabası(?:nı|yla)|(?<!\p{L})polis(?:in)?\s+(?:memuru|dedektif|komiser|amir|şef)\p{L}*/u.test(k) || (/(?<!\p{L})(?:hırsız|suçlu|kaçak|soyguncu|katil|çete)\p{L}*?(?:[ıiuüyn])(?:\s+\p{L}+){0,3}?\s+(?:koval[aıi]|takip|yakala|peşin)|(?:hırsız|suçlu|kaçak|soyguncu)\p{L}*\s+peşin/u.test(k) && !/(?<!\p{L})kaç(?:ıyor|ar(?!k)|an|arken|maya)/u.test(k)) || /\bpolice/i.test(String(p.karakter || ""))) return p;
  return her(p, (m) => {
    const c = cumleler(m), icerde = /^(?:[^.]{0,40}?,\s+)?(?:he|she|the\s+driver)\s+(?:\w+ly\s+)?(?:grips|holds|turns|clutches|steers)\s+(?:the|his|her)\s+(?:[\w-]+\s+)?steering\s+wheel\b/i.test(c[0] || "");
    if (POLIS_ARABASI.test(m) || (!icerde && !TASIT_OZNE.test(c[0] || ""))) return m;
    if (icerde) {
      const yeni = `A police car with flashing red and blue roof lights is visible through the rear window behind ${/^(?:[^.]{0,40}?,\s+)?she\b/i.test(c[0]) ? "her" : "him"}.`, siren = c.findIndex((z, i) => i && SIREN.test(z));
      return (siren > 0 ? c.map((z, i) => (i === siren ? yeni : z)) : [c[0], yeni, ...c.slice(1)]).join(" ");
    }
    return [c[0], "A white and blue police car with flashing red and blue roof lights follows several car lengths behind it in the same direction, in full view.", ...c.slice(1).filter((z) => !SIREN.test(z))]
      .map((z) => (/\b(?:shot|close-up)\b/i.test(z) && KAMERALI.test(z) ? "Medium wide tracking shot from the side, moving beside them at the same speed, eye-level, both cars whole in the frame." : z)).join(" ");
  });
};
/** Masal varlıklarının bedeni: [Türkçe adı, İngilizce adı, sahnede geçen adları, tarifi]. Kahraman da olsa ikinci kişi de olsa her sahnede aynı tarifle çizilir. */
const YARATIKLAR = [
  ["goblin", "goblin", "goblin", "a waist-high goblin with wrinkled moss green skin, long pointed ears, a hooked nose and large yellow eyes"],
  ["(?<!internet\\s|medya\\s)troll?(?=l[ae]r|[üue]?n?(?!\\p{L}))(?!\\p{L}*\\s+(?:tekne|ağ|av|hesa[pb]|yorum|balı[kğ]))", "troll", "troll", "a three-metre-tall troll with rough grey-green skin, a big round nose, heavy arms reaching its knees and shaggy brown hair"],
  ["ork(?=l[ae]r|[ue]?(?!\\p{L}))", "orc", "orc", "a broad-shouldered orc with dark green skin, two short lower tusks, a flat nose and braided black hair"],
  ["golem", "golem", "golem", "a three-metre-tall golem built of rough grey stones, with thick round arms, no neck and two small glowing amber eyes"],
  ["gnom(?=l[ae]r|[ue]?n?(?!\\p{L}))", "gnome", "gnome", "a knee-high gnome with a long white beard, round pink cheeks, a big nose and a tall pointed red felt hat"],
  ["dev\\s+kertenkele", "giant lizard", "lizard|reptile", "a bus-sized lizard with rough dark green scales, a broad flat head, four bent clawed legs and a long thick tail"],
  ["dev\\s+yılan", "giant snake", "snake|serpent|python", "a giant olive green snake as thick as a tree trunk, with darker bands along its back, a flat head and yellow eyes"],
  ["dev\\s+örümce[kğ]", "giant spider", "spider|tarantula", "a car-sized hairy brown spider with eight long legs and a round body"],
  ["sentor|atadam(?!ı(?!n)|a(?!\\p{L}))|at\\s+adamlar(?!\\p{L})|yarı\\s+at\\s+yarı\\s+(?:adam|insan)", "centaur", "centaur", "a centaur: the bare-armed upper body of a bearded man in a leather vest rising from the shoulders of a chestnut brown horse with four legs"],
  ["grif(?:f?in|on)(?!dor)", "griffin", "griffin|gryphon", "a horse-sized griffin with the head, front talons and golden brown wings of an eagle and the tawny hind legs and tail of a lion"],
  ["gargoyl", "gargoyle", "gargoyle", "a man-sized gargoyle of weathered grey stone with a short muzzle, two small horns, folded bat-like wings and clawed feet"],
  ["minotor|minotaur", "minotaur", "minotaur", "a minotaur with the horned head of a brown bull, a broad hairy chest, two strong arms and two legs"],
  ["hidra(?!s|t|f|\\p{L}*\\s+ada)", "hydra", "hydra", "a bus-sized hydra with one dark green scaled body, four legs and three long necks, each ending in one snake-like head"],
  ["(?:üç\\s+başlı\\s+köpe[kğ]|k?[sc]?erber[ou]s)", "three-headed dog", "three-headed\\s+dog|cerberus", "a horse-sized black dog with one body, four legs and three identical heads side by side"],
  ["gulyabani", "gulyabani", "gulyabani|ghoul", "a three-metre-tall thin old giant with a white beard reaching its waist, a long ragged brown robe, a tall staff and bare feet turned backward"],
  ["buz\\s+devi", "ice giant", "giant", "a three-storey-tall giant of pale blue ice, with a beard of icicles, thick arms and frost falling from its shoulders"],
];
/** "A man in his late 30s, a fast goblin, olive skin" (285. deneme): kahraman goblinken tarif insanla başlayınca karelerde sıradan bir adam çıkar. Beden tablodan gelir, giysisi filmin kendi sözünden kalır. */
const INSAN_BASI = K.i`^an?\s+(?:[\w-]+,?\s+){0,4}?(?:man|woman|boy|girl|person)\b`, INSAN_TENI = K.i`\b(?:olive|tan(?:ned)?|fair|ivory|porcelain|bronzed?|sun-?kissed|light\s+brown|warm\s+brown|deep\s+brown)\s+(?:skin|complexion)\b`, YARATIK_DEGIL = "(?!\\p{L}*\\s+(?:gibi|kostüm|maske|kılığ|heykel|film|resm|maket|iskelet|fosil|yumurta|oyunca|dövme))";
const konununYaratiklari = (konu) => { const k = String(konu || "").toLocaleLowerCase("tr").replace(/(?<!\p{L})oyuncak\s+\p{L}+/gu, " "); return YARATIKLAR.filter(([tr]) => new RegExp(`(?<!\\p{L})(?:${tr})${YARATIK_DEGIL}`, "u").test(k)); };
export const yaratikGovdesi = (p, konu = "") => {
  const t = String(p?.karakter || ""), bas = t.split(/\b(?:wearing|dressed|clad)\b/i)[0], y = dolu(p) && konununYaratiklari(konu).find(([, , es]) => new RegExp(`\\b(?:${es})\\b`, "i").test(bas));
  if (!y) return p;
  const [, en, , tarif] = y, sozler = tarif.match(/[a-z-]{4,}/g), ortak = sozler.filter((w) => bas.toLowerCase().includes(w)).length / sozler.length, disi = /\b(?:woman|girl|female|lady)\b/i.exec(bas)?.[0].toLowerCase();
  if (ortak >= 0.45 && !INSAN_BASI.test(t) && !INSAN_TENI.test(bas)) return p;
  const giysi = t.match(/\b(?:wearing|dressed\s+in|clad\s+in)\b[^]*$/i)?.[0].replace(/[.\s]+$/, ""), govde = disi && disi !== "female" ? tarif.replace(new RegExp(`\\b${en}\\b`), `${en} ${disi === "lady" ? "woman" : disi}`) : tarif;
  return { ...p, karakter: `${govde[0].toUpperCase()}${govde.slice(1)}${giysi ? `, ${giysi}` : ""}.` };
};
/**
 * "The lizard crashes through the ferns ... The shaded side of the goblin's face is softly lit. ... showing the whole face, moving back in front of him" (285. deneme): sahnede yalnız dev kertenkele koşar,
 * çekim ise orada olmayan goblinin yüzünü ister. İnsan olmayan ikinci varlığın tek başına olduğu sahnede yüz ışığı düşer, kamera o varlığı bütün alır.
 */
const YUZ_ISIGI = K.i`\b(?:shaded\s+side|light|glow|sun(?:light)?|shadows?)\b[^.]*\b(?:face|cheeks?|profile)\b|\b(?:face|cheeks?|profile)\b[^.]*\b(?:lit|light|glow\w*|shadows?)\b`, KOSAN_VARLIK = K.i`\b(?:run|race|rush|charge|crash|sprint|gallop|dash|bolt|barrel|thunder|chase|storm|flee)\w*\b`;
export const otekininCekimi = (p) => {
  const ad = String(p?.ikinci?.ad || "").replace(/^(?:the|an?)\s+/i, "").trim().toLowerCase(), kok = ad.split(/\s+/).pop();
  if (!dolu(p) || !kok || p.ucuncu || /\b(?:man|woman|boy|girl|child|person)\b/i.test(`${ad} ${String(p.ikinci.tarif || "").split(",")[0]}`)) return p;
  // Kahraman da su samuruysa "the otter" odur, yavru yalnız "the baby otter" diye anılınca karededir: uyuyan yavru ilk sahneye, fırtınanın ortasına konmuştu (358. deneme).
  const adi = new RegExp(`\\b${kok}\\b`, "i").test(turu(p.karakter)) ? ad : kok;
  if (adi === kok && new RegExp(`\\b${kok}\\b`, "i").test(turu(p.karakter))) return p;
  const kahraman = (turu(p.karakter).toLowerCase().match(/[a-z]{3,}/g) || []).filter((w) => !kok.includes(w) && !/^(?:the|with|and|man|woman|boy|girl|his|her|late|early|mid|old|young|year|green|tall|high|waist|knee|metre|three)$/.test(w)), onun = new RegExp(`\\b(?:he|she|him|his|her|hands?|fingers?|${["man|woman|boy|girl", ...kahraman].join("|")})\\b`, "i");
  return her(p, (m) => {
    const c = cumleler(m), govde = c.filter((z) => !KAMERALI.test(z) && !YUZ_ISIGI.test(z)), kamera = c.filter((z) => KAMERALI.test(z));
    if (!new RegExp(`^(?:the|an?)\\s+(?:[\\w-]+\\s+){0,3}?${adi}\\s+(?!is\\b)[a-z]+s\\b`, "i").test(govde[0] || "") || govde.some((z) => onun.test(z)) || !kamera.some((z) => /\b(?:whole\s+(?:face|head)|(?:of|front\s+of|behind|beside)\s+(?:him|her)|(?:his|her)\s+\w+)\b/i.test(z))) return m;
    return [...govde, KOSAN_VARLIK.test(govde[0]) ? `Wide tracking shot from the side, moving beside the ${ad} at running speed, its whole body in the frame.` : `Medium wide shot, eye-level, gentle push-in, the ${ad} whole in the frame.`].join(" ");
  });
};
/**
 * "Kız çocuğu ağlayan robota çiçek veriyor" (164), "Küçük kız ile ejderha arkadaş oluyor" (87. deneme): konunun yarısı olan varlığın tarifi hiç yazılmadı, karelerde yalnız parmağı ve pulu göründü.
 * Tarifi hazır gelir, filmin kendi sözünden pası, rengi ve boyu alınır; yalnız bir parçasıyla anılan varlık bütünüyle kareye girer, çekim ikisini de alır.
 */
const VARLIK_BEDENI = [
  ["(?<!mutfak\\s)(?<!temizlik\\s)robot(?!ik|\\p{L}*\\s+(?:süpürge|kol|köpe[kğ]|kedi|kuş|at(?!\\p{L})|balı[kğ]|böce[kğ]|arı|el(?!\\p{L})))", "robot", "robot|android|droid", (z) => `a ${z.bina ? "building-sized" : z.buyuk ? "three-metre-tall" : z.kucuk ? "knee-high" : "human-sized"} ${z.pasli ? "rusty" : "dented"} grey steel robot with a rounded body, a round head, two glowing amber eyes and jointed metal limbs`],
  ["uzaylı", "alien", "alien|extraterrestrial", () => "a waist-high alien with smooth pale green skin, two large round black eyes and three long fingers on each hand"],
  ["ejder(?:ha)?(?!\\s*meyve)", "dragon", "dragon|wyvern", (z) => `a ${z.kucuk ? "dog-sized young" : "bus-sized"} dragon with ${z.pul || "dark green"} scales, a long neck, two curved horns, two leathery wings and a long tail`],
  ["dinozor", "dinosaur", "dinosaur|rex|raptor|triceratops", () => "a huge dark green dinosaur with a heavy head, small front arms and a long thick tail"],
  ["kardan\\s+adam", "snowman", "snowman", () => "a snowman made of two large round snowballs, with two black coal eyes, a carrot nose and two thin twig arms"],
];
// "Second character: the donkey ... long ears. Key object: the small gray donkey ... short ears" (166. deneme): aynı eşek hem kişi hem eşya yazılınca iki ayrı eşek çizilir. Canlı olan kişidir, eşya satırı düşer.
const esyaDegil = (p, es) => (new RegExp(`\\b(?:${es})$`, "i").test(String(p.nesne?.ad || "").trim()) ? { ...p, nesne: null } : p);
const UZAKTAKI = K.u`(?<!\p{L})(?:uç(?:ar|an|uyor|up|arak)|gök(?!kuşağı)|uzak|ufuk|yukarı|bulut|altında|içinde(?!ki)|arkasında|saklan|gizlen|görünme)\p{L}*`;
export const varlikKarede = (p, konu = "") => {
  const k = String(konu || "").toLocaleLowerCase("tr").replace(/(?<!\p{L})oyuncak\s+\p{L}+/gu, " ");
  const varliklar = dolu(p) ? [...VARLIK_BEDENI, ...YARATIKLAR.map((y) => [y[0], y[1], y[2], () => y[3]])].filter(([tr]) => new RegExp(`(?<!\\p{L})(?:${tr})(?!\\p{L}*\\s+(?:gibi|kostüm|maske|kılığ|heykel|film|resm|maket|iskelet|fosil|yumurta))`, "u").test(k)) : [];
  // "Goblin dev kertenkeleyi durdurur": kahraman da masal varlığıysa tarifi yazılacak olan ötekidir.
  const varlik = varliklar.find(([, , es]) => !new RegExp(`\\b(?:${es})\\b`, "i").test(turu(p.karakter))) || varliklar[0];
  if (!varlik) return p;
  const [tr, en, es, tarif] = varlik, adi = new RegExp(`\\b(?:${es})s?\\b`, "i"), kisiler = [p.ikinci, p.ucuncu].filter((y) => y?.ad), yazili = kisiler.some((y) => adi.test(`${y.ad} ${y.tarif || ""}`));
  const hepsi = p.sahneler.map((x) => String(x?.prompt || "")), metin = hepsi.join(" "), olaylar = p.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr")), sozler = `${k} ${olaylar.join(" ")}`;
  if (new RegExp(`\\b(?:${es})\\b`, "i").test(turu(p.karakter)) || !adi.test(metin) || (!yazili && kisiler.length)) return p;
  const kendi = new RegExp(`(?<!\\p{L})(?:${tr})(?!\\p{L}*\\s+(?:gölge|iz|ses|kükre))`, "u"), ozne = new RegExp(`\\b(?:${es})\\s+(?:(?:also|now|still|slowly|\\w+ly)\\s+)?(?!(?:is|was|has)\\b)[a-z]+s\\b`, "i"), kahr = YARATIKLAR.find(([, , e]) => e !== es && new RegExp(`\\b(?:${e})\\b`, "i").test(turu(p.karakter)))?.[1] || ""; // "The goblin pulls the lever": zamirsiz anılan kahraman da masal varlığıdır
  const durus = metin.match(new RegExp(`\\b(?:${es})\\s+(?:\\w+ly\\s+)?(sits|stands|kneels|lies|crouches)\\b`, "i"))?.[1].toLowerCase() || (/(?<!\p{L})(?:ağla|üzgün|boz(?:uk|ul)|kırık|yaralı|hasta|yorgun|terk)/u.test(sozler) ? (en === "dragon" ? "lies" : "sits") : "stands");
  const olcu = (b) => new RegExp(`\\b(?:${b})\\s+(?:[\\w-]+,?\\s+){0,2}?(?:${es})\\b`, "i").test(metin), iri = en === "dragon" || en === "dinosaur" || olcu("giant|huge|massive|towering|colossal|enormous") || /(?<!\p{L})dev(?!e|a|i(?!n\s)|r)\p{L}*/u.test(sozler);
  const q = her(p, (m, i) => {
    const c = cumleler(m);
    if (!adi.test(m) || !kendi.test(olaylar[i]) || UZAKTAKI.test(olaylar[i]) || c.some((z) => KAMERALI.test(z) && (/\bclose-?up\b/i.test(z) || (i && i < hepsi.length - 1 && /\bwaist-?up\b/i.test(z))))) return m;
    const onu = /\b(?:she|her|(?:girl|woman)(?!['’]))\b/i.test(c[0]) ? "her" : /\b(?:he|his|him|(?:boy|man)(?!['’]))\b/i.test(c[0]) ? "him" : kahr && new RegExp(`\\b${kahr}\\b(?!['’])`, "i").test(c[0]) ? `the ${kahr}` : "", yani = m.match(new RegExp(`\\b(?:${es})['’]s\\s[^.]*?\\b(behind|beside|above|below|next\\s+to)\\s+(?:her|him)\\b`, "i"))?.[1].toLowerCase() || "in front of";
    const ek = ozne.test(m) || new RegExp(`\\b(?:${es})\\s+is\\s+(?:\\w+ly\\s+)?(?:caught|trapped|tangled|pinned|stuck|wrapped|held|tied|lifted|thrown|knocked)\\b`, "i").test(m) || !onu || /^(?:above|below)$/.test(yani) ? [] : [`The ${en} ${durus} ${durus === "stands" ? "right " : "on the ground "}${yani} ${onu}, its whole body in the frame.`];
    return [c[0], ...ek, ...c.slice(1)].map((z) => (onu && /\bshot\b/i.test(z) && KAMERALI.test(z) && /\bwhole\s+(?:face|head)\b/i.test(z) ? `Medium wide shot from the side, eye-level, gentle push-in, ${kisiler.length > 1 || kahr ? `${onu} and the ${en}` : "both of them"} whole in the frame.` : z)).join(" ");
  });
  const pul = metin.match(/\b(obsidian|black|emerald|green|crimson|red|blue|golden|silver|white|grey|gray|bronze|copper|purple)(?:[- ]colou?red)?,?\s+(?:[\w-]+\s+)?(?:scales?|skin)\b/i)?.[1].toLowerCase();
  const z = { pasli: /\brust/i.test(metin) || /(?<!\p{L})pas(?:lı|lan)/u.test(sozler), buyuk: iri, bina: iri && /şeh(?:ir|r)|bina(?!en)|kule|köprü|gökdelen/u.test(sozler), kucuk: new RegExp(`(?<!\\p{L})(?:küçük|minik|yavru)\\s+(?:\\p{L}+\\s+)?(?:${tr})`, "u").test(sozler) || olcu("small|tiny|little|young|baby"), pul: pul === "obsidian" ? "obsidian black" : pul };
  return yazili ? esyaDegil(q, es) : { ...esyaDegil(q, es), ikinci: { ...(p.ikinci || {}), ad: `the ${en}`, tarif: tarif(z) } };
};
/**
 * Yaralı kuş, martı, yılan, buzdaki köpek (137, 66, 46, 94. denemeler): filmin iki kişisinden biri hayvandı, tarifi yazılmadığı için her karede başka hayvan çizilecekti. Tarif hazır gelir;
 * boyu ve rengi filmin kendi sözündense o kalır. Sürü ve kahramanın kendisi girmez.
 */
const HAYVAN_TARIFI = [
  ["martı", "gull", "seagull|gull|bird", "a full-grown gull with white feathers, pale grey wings with black tips and a yellow beak"], ["karga|kuzgun", "crow", "crow|raven|bird", "a large crow with glossy black feathers and a thick black beak"],
  ["baykuş", "owl", "owl|bird", "a speckled owl with brown feathers, a round face and large amber eyes"], ["gökdoğan", "falcon", "falcon", "a slate-blue peregrine falcon with a white barred chest and long pointed wings"], ["kartal|şahin", "eagle", "eagle|hawk|falcon|bird", "a large eagle with dark brown feathers, a hooked yellow beak and strong talons"],
  ["güvercin", "pigeon", "pigeon|dove|bird", "a plump pigeon with grey feathers, a green sheen on its neck and pink feet"], ["kanarya", "canary", "canary|bird", "a small bright yellow canary with a short pale beak"], ["papağan", "parrot", "parrot|macaw|bird", "a parrot with bright green feathers, a red forehead and a curved grey beak"],
  ["penguen", "penguin", "penguin|bird", "a knee-high penguin with a black back, a white belly and a short orange beak"], ["leyle[kğ]", "stork", "stork|bird", "a tall stork with white feathers, black wing tips, a long red beak and thin red legs"],
  ["ördek", "duck", "duck|bird", "a plump duck with brown feathers, an orange beak and orange webbed feet"], ["kuğu(?!l)", "swan", "swan|bird", "a large swan with white feathers, a long curved neck and an orange beak"],
  ["horoz", "rooster", "rooster|cockerel", "a proud rooster with copper feathers, a dark green tail and a bright red comb"], ["kuş(?!a[tk]|ku|kon|bak)", "bird", "bird|sparrow|finch", "a small bird with brown feathers, a cream belly, a short pointed beak and thin legs"],
  ["yılan", "snake", "snake|serpent|python|cobra", "a long snake with olive green scales, darker bands along its back and a flat head"], ["at(?!ış|eş|öly|la[mrs]|ma|a[nr]|ı[lnp]l)", "horse", "horse|mare|stallion", "a strong horse with a chestnut brown coat, a black mane and a white stripe down its face"],
  ["eşe[kğ](?!\\s?arı)", "donkey", "donkey|mule", "a small donkey with a grey coat, long ears, a white muzzle and a dark stripe along its back"], ["ine[kğ]", "cow", "cow", "a sturdy cow with a black and white coat, a pink muzzle and two short horns"],
  ["koyun", "sheep", "sheep|ewe", "a woolly sheep with a cream coat, a black face and thin black legs"], ["kuzu", "lamb", "lamb", "a small lamb with curly white wool, a pink nose and thin legs"], ["keçi|oğla[kğ]", "goat", "goat", "a lean goat with a brown and white coat, short curved horns and a small beard"],
  ["deve(?!d|l[ie]o)", "camel", "camel", "a tall camel with a sandy brown coat, one hump and long thin legs"], ["fil(?!m|iz|o|tre|ika|e(?!\\p{L}))", "elephant", "elephant", "a large elephant with wrinkled grey skin, wide ears, a long trunk and two short tusks"],
  ["maymun", "monkey", "monkey|chimpanzee", "a small monkey with light brown fur, a pale face and a long curled tail"], ["balina", "whale", "whale", "a huge humpback whale with dark grey skin, a pale grooved belly and long side fins"],
  ["yunus", "dolphin", "dolphin", "a sleek dolphin with smooth grey skin, a pale belly and a curved back fin"], ["kaplumbağa", "turtle", "turtle|tortoise", "a turtle with a domed olive brown shell, wrinkled green skin and four short legs"],
  ["sincap", "squirrel", "squirrel", "a small squirrel with reddish-brown fur, a cream belly and a bushy tail"], ["kirpi(?!k)", "hedgehog", "hedgehog", "a palm-sized hedgehog with brown and cream spines, a pointed nose and a pale face"],
  ["fok", "seal", "seal", "a plump seal with grey speckled fur, large black eyes and two front flippers"], ["timsah", "crocodile", "crocodile|alligator", "a long crocodile with rough dark green skin, a broad snout and a heavy tail"],
];
const HAYVAN_RENGI = K.i`\b((?:snow|pure|bright|dark|pale|deep|light|silver|golden|jet)[- ])?(white|black|gr[ea]y|brown|golden|red|orange|yellow|green|blue|cream|tan|silver|copper|chestnut|olive)(?:[- ](?:green|brown|grey|white|black|red|gold))?\s+(?:[\w-]+\s+){0,1}?(fur|feathers?|coat|wool|scales|skin|plumage|hide)\b`;
// "She strokes the white horse with a grey mane": renk adın önünde de durur. Filmin rengi hazır tarifteki rengin, yelenin, göğsün yerine geçer; iki ayrı renk söyleniyorsa tarif yazılmaz.
const HAYVAN_RENK = "(?:(?:pale|dark|light|bright|deep|reddish|snow|snowy|jet|sandy|silvery)[- ])?(?:white|black|gr[ea]y|brown|golden|red|orange|yellow|green|blue|cream|tan|silver|copper|chestnut|ginger|tabby|calico|spotted|speckled|dappled|piebald|striped|brindle|russet|palomino)", RENGI_VAR = tembel(() => new RegExp(`\\b${HAYVAN_RENK}\\b`, "i"));
const RENK_TR = { beyaz: "white", siyah: "black", kara: "black", gri: "grey", boz: "grey", kahverengi: "brown", turuncu: "orange", "sarı": "golden", "kızıl": "red", benekli: "spotted", tekir: "grey tabby" };
const KURK = K.i`\b(?:fur|feathers?|coat|wool|scales|skin|plumage|hide|shell|spines|back)\b`, BOLGE = "mane|tail|muzzle|paws|belly|chest|face|ears|legs|stripes?|spots|wings", BOLGELI = tembel(() => new RegExp(`\\b(?:${BOLGE}|bands|sheen|forehead|tips?)\\b`, "i"));
const renkKoku = (x) => String(x).toLowerCase().replace(/gray/g, "grey").match(/white|black|grey|brown|golden|red(?!dish)|orange|yellow|green|blue|cream|tan|silver|copper|chestnut|ginger|tabby|calico|spotted|speckled|dappled|piebald|striped|brindle|russet|palomino/g) || [];
const ayriRenk = (a, b) => !renkKoku(a).some((x) => renkKoku(b).includes(x));
const tarifRengi = (tarif, renk, bolgeler) => {
  const [bas, ...kalan] = tarif.split(/\s+with\s+/), parca = kalan.join(" with ").split(/,\s+(?:and\s+)?|\s+and\s+(?=(?:an?|two|three|four|large|thin|long|short|strong|wide|side|green|white|orange|pink|yellow)\s(?!and\b)(?!coat\b))/).filter(Boolean);
  const j = parca.findIndex((x) => KURK.test(x) && RENGI_VAR.test(x)), ad = bas.match(/[\w-]+$/)[0], sifat = bas.slice(0, -ad.length);
  const temizBas = sifat.replace(new RegExp(`\\b(?:grey-brown|reddish-brown|(?:${HAYVAN_RENK})(?:\\s+and\\s+${HAYVAN_RENK})?)(?:\\s+(?:tabby|striped))?\\s+`, "gi"), "");
  const govde = parca.map((x, i) => (i === j ? `${/^an?\s/.test(x) ? "a " : ""}${renk} ${x.match(KURK)[0]}` : x)).filter((x, i) => i === j || !(BOLGELI.test(x) && RENGI_VAR.test(x))).concat(bolgeler);
  const dizi = govde.length > 1 ? `${govde.slice(0, -1).join(", ")} and ${govde.at(-1)}` : govde[0] || "";
  return `${temizBas}${j < 0 ? `${renk} ` : ""}${ad}${dizi ? ` with ${dizi}` : ""}`.replace(/\ba (?=[aeiou])/g, "an ");
};
const COGUL_AT = K.u`(?<!\p{L})atları\p{L}*`;
// "the small cat bed, a palm-sized, soft cream-colored fleece cushion" (213. deneme): kedi avuç içi kadar yatağa sığmaz. İçinde yatanın boyu yazılır.
const HAYVAN_YATAGI = K.i`\b(?:(cat|kitten|dog|puppy|pet|rabbit)\s+)(?:bed|basket|cushion|house|crate|carrier)\s*$`;
export const hayvanYatagi = (p) => {
  const kim = String(p?.nesne?.ad || "").trim().match(HAYVAN_YATAGI)?.[1]?.toLowerCase(), t = p?.nesne?.tarif;
  if (!kim || typeof t !== "string" || t.search(AVUC_BOYU) < 0) return p;
  return { ...p, nesne: { ...p.nesne, tarif: `${t.replace(AVUC_BOYU, "").replace(/^an?\s+(?=([a-z]))/i, (_, h) => (/[aeiou]/i.test(h) ? "an " : "a ")).replace(/[.;,\s]+$/, "")}, wide enough for a sleeping ${kim === "pet" ? "cat" : kim}` } };
};
// "kediler neden mırlar" (197. deneme): konudaki çoğul türün adıdır, sürü değildir; filmdeki tek kedi tarifini alır.
const GOZ_RENGI = K.i`\b(amber|green|blue|yellow|golden|gold|brown|dark|black|orange|copper)\s+(?:eyes|pupils|irises)\b`;
const GENEL_SORU = K.iu`(?<!\p{L})(?:neden|niye|niçin|nasıl|kaç|m[ıiuü])(?!\p{L})`;
// "Minik bir kedi uykulu gözlerle yatağın içine kıvrılıyor" (213. deneme): yalnız son sahnede gelen hayvanın tarifi yoktu, her denemede başka kedi çiziliyordu. Olayın andığı, kişinin yanındaki tek hayvan tarifini alır.
const sonundaGelen = (p, metinler) => {
  const son = metinler.length - 1, olay = String(p.sahneler[son]?.olay || "").toLocaleLowerCase("tr").replace(/(?<!\p{L})oyuncak\s+\p{L}+/gu, " ");
  return son < 1 ? [] : [...HAYVAN_TARIFI, ...KOSANLAR].find(([t, , e]) => new RegExp(`(?<!\\p{L})(?:${t})`, "u").test(olay) && metinler.slice(0, son).every((m) => !new RegExp(`\\b(?:${e})s?\\b`, "i").test(m)) && new RegExp(`(?:^|[.,]\\s+(?:and\\s+|as\\s+|while\\s+)?)(?:the|an?)\\s+(?:[\\w-]+,?\\s+){0,2}?(?:${e})\\s+(?:\\w+ly\\s+)?(?:curls|lies|sits|sleeps|snuggles|nuzzles|rests|settles|climbs|steps|walks|comes|jumps|leans|licks|looks|pokes|peeks|peers|peeps|emerges|appears|crawls|hops|wriggles|sticks|lifts|raises|trots|runs|mews|meows|purrs|whimpers|barks|chirps|blinks|shivers|gazes|stares|nestles)\\b`, "i").test(metinler[son]) && !/\b(?:distant|distance|far\s+away|horizon|window|sky|outside)\b/i.test(metinler[son])) || [];
};
const HAYVAN_EKSIGI = [[K.i`horse|mare|stallion|pony|foal`, "a long flowing mane"], [K.i`donkey|mule`, "two long upright ears"], [K.i`dog|puppy`, "two soft folded ears"], [K.i`cat|kitten`, "a long thin tail"], [K.i`cow|ox|bull|goat|ram`, "two short curved horns"]];
export const hayvaniTarifle = (p, konu = "") => {
  if (!dolu(p) || p.ikinci?.ad || p.ucuncu?.ad) return p;
  const metinler = p.sahneler.map((x) => cumleler(x?.prompt).filter((c) => !KAMERALI.test(c)).join(" ")), hepsi = metinler.join(" "), sozler = `${konu} ${p.sahneler.map((x) => x?.olay || "").join(" ")}`.toLocaleLowerCase("tr").replace(/(?<!\p{L})oyuncak\s+\p{L}+/gu, " ");
  const [tr, , es, tarif] = [...HAYVAN_TARIFI, ...KOSANLAR].find(([t, , e]) => new RegExp(`(?<!\\p{L})(?:${t})`, "u").test(sozler) && metinler.filter((m) => new RegExp(`\\b(?:the|an?|his|her)\\s+(?:[\\w-]+,?\\s+){0,3}?(?:${e})\\b(?!\\s+(?:toy|statue|cage|house|nest|figurine|costume|mask|tracks?|shed|feeder)\\b)`, "i").test(m)).length > 1) || sonundaGelen(p, metinler);
  if (!tr || new RegExp(`\\b(?:${es})\\b`, "i").test(turu(p.karakter)) || /\b(?:flock|herd|pack|toy|statue|carved|wooden\s+(?:bird|horse|dog|cat)|paper|origami|robot\w*|mechanical|stuffed|plush)\b/i.test(hepsi) || new RegExp(`\\b(?:${es})s\\b(?!['’])`, "i").test(hepsi.replace(/\bsheep\b/gi, "")) || new RegExp(`\\b(?:${es}),\\s+an?\\s`, "i").test(hepsi) || new RegExp(`(?<!\\p{L})(?:${tr})\\p{L}{0,2}?l[ae]r|(?<!\\p{L})(?:${tr})\\p{L}*\\s+sürü`, "u").test(GENEL_SORU.test(String(konu)) ? sozler.slice(String(konu).length) : sozler) || (tr.startsWith("at(") && COGUL_AT.test(sozler)) || /\bsheep\s+(?:are|graze|stand|walk|follow|move|run|gather|scatter|huddle)\b/i.test(hepsi)) return p; // "Koyunlarını sayan çoban": sürü tek tarif almaz. "The dog, a scruffy terrier ..." zaten kendi tarifidir
  const say = es.split("|").map((x) => [x, (hepsi.match(new RegExp(`\\b${x}\\b`, "gi")) || []).length]).sort((a, b) => b[1] - a[1])[0][0];
  const cumle = cumleler(hepsi).filter((c) => new RegExp(`\\b(?:${es}|its|animal)\\b`, "i").test(c)).concat(esyaDegil(p, es) === p ? [] : [`${p.nesne.ad}. ${p.nesne.tarif || ""}`]).join(" "), kendi = (x) => String(p.karakter || "").toLowerCase().includes(x.toLowerCase().split(/\s+/).slice(-2).join(" "));
  const kurkte = [...cumle.matchAll(new RegExp(HAYVAN_RENGI.source, "gi"))].filter((x) => !/\b(?:his|her)\s+(?:[\w-]+\s+){0,1}$/i.test(cumle.slice(0, x.index)) && !kendi(x[0])).map((x) => x[0].replace(/\s+(?:[\w-]+\s+)?(?:fur|feathers?|coat|wool|scales|skin|plumage|hide)$/i, "").toLowerCase());
  const adinda = [...`${hepsi} ${cumle}`.matchAll(new RegExp(`\\b(${HAYVAN_RENK}(?:(?:\\s+and\\s+|[-\\s])${HAYVAN_RENK})*),?\\s+(?:(?!(?:and|with|the|an?|his|her|its|of|on|to|toward|at|in|into|from|near|for|by|is|are|as)\\b)[\\w-]+,?\\s+){0,2}?(?:${es})\\b(?!s\\b)`, "gi"))].map((x) => x[1].toLowerCase());
  const konuda = sozler.match(new RegExp(`(?<!\\p{L})(kara(?=\\s+(?:${tr}))|${Object.keys(RENK_TR).filter((x) => x !== "kara").join("|")})\\s+(?:(?!ve\\s)\\p{L}+\\s+)?(?:${tr})`, "u"))?.[1], renkler = [...adinda, ...kurkte, ...(konuda ? [RENK_TR[konuda]] : [])].map((x) => x.replace(/gray/g, "grey"));
  if (renkler.some((x, i) => i && ayriRenk(renkler[0], x))) return p; // siyah mı beyaz mı belli değil: yanlış renk yazmaktansa yazar düzeltir
  const renk = renkler.sort((a, b) => b.length - a.length)[0], bolgeler = [...new Set([...cumle.matchAll(new RegExp(`\\b(${HAYVAN_RENK})\\s+(?:[\\w-]+\\s+)?(${BOLGE})\\b`, "gi"))].filter((x) => !/\b(?:his|her)\s+(?:[\w-]+\s+){0,1}$/i.test(cumle.slice(0, x.index))).map((x) => `${/s$/i.test(x[2]) ? "" : "a "}${x[1].replace(/gray/gi, "grey")} ${x[2]}`.toLowerCase()))].slice(0, 2), boy = hepsi.match(new RegExp(`\\b(small|tiny|little|huge|giant|massive|enormous)\\s+(?:[\\w-]+,?\\s+){0,2}?(?:${es})\\b`, "i"))?.[1].toLowerCase() || (new RegExp(`(?<!\\p{L})dev\\s+(?:\\p{L}+\\s+)?(?:${tr})`, "u").test(sozler) ? "huge" : new RegExp(`(?<!\\p{L})(?:küçük|minik|yavru)\\s+(?:\\p{L}+\\s+)?(?:${tr})`, "u").test(sozler) ? "small" : "");
  let t = boy ? tarif.replace(/^an?\s+(?:small|large|huge|slim|slender|sturdy|strong|tall|long|lean|plump|full-grown|medium-sized|knee-high|palm-sized|proud|woolly|sleek|stocky|massive)\s/, `a ${boy} `) : tarif;
  if (renk && (renkKoku(renk).some((x) => !renkKoku(t.match(new RegExp(`${HAYVAN_RENK}(?:\\s+and\\s+${HAYVAN_RENK})?`, "i"))?.[0] || "").includes(x)) || bolgeler.length)) t = tarifRengi(t, renk, bolgeler);
  // "The cat's eyes half-open, revealing deep amber pupils": tarif yeşil göz derse kedi iki sahnede iki gözlü olur. Rengi olan bebek değil gözdür.
  const goz = cumleler(cumle).filter((c) => !/\b(?:his|her)\s+(?:[\w-]+\s+){0,3}(?:eyes|pupils|irises)\b/i.test(c)).join(" ").match(GOZ_RENGI)?.[1];
  if (goz && /\b[\w-]+\s+eyes\b/i.test(t)) t = t.replace(/\b[\w-]+\s+eyes\b/i, `${goz.toLowerCase()} eyes`);
  // Filmdeki rengi alan at "a strong horse with a brown coat" kaldı (237. deneme): sekiz sözcükten kısa tarif yazılmaz, at üç sahnede üç ayrı at çizilirdi.
  if (t.split(/\s+/).length < 9) { const ek = HAYVAN_EKSIGI.find(([x]) => x.test(say))?.[1] || "two bright dark eyes"; if (!new RegExp(ek.split(" ").at(-1), "i").test(t)) t = / with /.test(t) ? `${t.replace(/ and (?=[^,]*$)/, ", ")} and ${ek}` : `${t} with ${ek}`; }
  return { ...esyaDegil(p, es), ikinci: { ...(p.ikinci || {}), ad: `the ${say.toLowerCase()}`, tarif: t } };
};
/**
 * "Askerler, ağır gemileri yağlı kızaklar üzerinde iter" (165. deneme, İstanbul'un fethi): prompt "He heaves against the weight" dedi, gemiyi tek başına padişah itiyordu, hiçbir karede asker yoktu.
 * Olayın öznesi kalabalıksa işi kalabalık yapar, kahraman yanlarında yol gösterir.
 */
const KALABALIK = [["asker", "soldiers"], ["savaşçı", "warriors"], ["yeniçeri", "soldiers"], ["muhafız", "guards"], ["köylü", "villagers"], ["işçi", "workers"], ["(?:denizci|gemici|tayfa|levent)", "sailors"], ["kürekçi", "rowers"], ["balıkçı", "fishermen"], ["usta", "craftsmen"], ["madenci", "miners"], ["(?:halk(?!a\\b)|insan)", "townspeople"]];
const TOPLU_IS = [["it(?:er|iyor|erek|ip|en|ti)", "push", "leaning in with straining shoulders"], ["çek(?:er|iyor|erek|ip|en|ti)", "haul", "leaning back on thick ropes"], ["taşı(?:r|yor|yarak|yıp|yan|dı)?", "carry", "walking in step"], ["sürükl(?:er|üyor|eyerek|eyip|eyen|edi)", "drag", "leaning into thick ropes"], ["indir(?:ir|iyor|erek|ip|en|di)", "lower", "holding thick ropes"], ["kaldır(?:ır|ıyor|arak|ıp|an|dı)", "lift", "arms straining together"]];
const INSANLAR = K.i`\b(?:soldiers|men|women|villagers|workers|crowd|people|sailors|rowers|warriors|guards|children|fishermen|craftsmen|miners|townspeople|crew|others|they)\b`, TEK_BASINA_IS = K.i`^(?:he|she)\s+(?:\w+ly\s+)?(?:heaves|strains|pushes|pulls|hauls|drags|shoves|lifts|carries|lowers|tugs|leans)\b`;
const BASLARINDAKI = K.i`\b(?:kaftan|crown|royal|king|queen|sultan|emperor|prince|princess|commander|general|captain|officer)\b`; // köylünün kendisi köylülerle birlikte çeker
export const kalabalikYapar = (p) => (dolu(p) ? her(p, (m, i, x) => {
  const o = String(x.olay || "").toLocaleLowerCase("tr"), c = cumleler(m), kim = KALABALIK.find(([tr]) => new RegExp(`^(?:[^,.]{0,30},\\s+|(?:yüzlerce|binlerce|onlarca|bütün|tüm)\\s+)?(?:osmanlı\\s+)?${tr}(?:l[ae]r)?(?!\\p{L})(?=[^.]*\\s)`, "u").test(o) && new RegExp(`${tr}l[ae]r(?!\\p{L})|(?:yüzlerce|binlerce|onlarca)\\s+(?:osmanlı\\s+)?${tr}(?!\\p{L})|^halk(?!\\p{L})`, "u").test(o));
  const is = kim && TOPLU_IS.find(([tr]) => new RegExp(`(?<!\\p{L})${tr}(?!\\p{L})`, "u").test(o));
  if (!is || /(?<!\p{L})(?:birlikte|beraber|yardım|kahraman)/u.test(o) || INSANLAR.test(m) || !TEK_BASINA_IS.test(c[0] || "")) return m;
  const ad = String(p.nesne?.ad || "").trim(), ne = ad && new RegExp(`\\b${ad.split(/\s+/).at(-1)}\\b`, "i").test(m) ? ad.replace(/^(?!the\b)(?:an?\s+)?/i, "the ") : c[0].match(/\b(?:push|haul|drag|shov|lift|carr|pull|lower)\w*\s+(the\s+(?:[\w-]+\s+){0,2}?[\w-]+)(?=\s+(?:up|down|across|along|over|onto|toward|into|through|from)\b|[,.])/i)?.[1], o_ = /^she/i.test(c[0]) ? "She" : "He";
  if (!ne) return m;
  return [`Dozens of ${kim[1]}, dressed for the same era as ${o_ === "She" ? "her" : "him"}, ${is[1]} ${ne} together, ${is[2]}.`, BASLARINDAKI.test(String(p.karakter || "")) ? `${o_} stands beside them, one arm stretched out, pointing the way.` : `${o_} works in the front row among them.`, ...c.slice(1).filter((z) => !/^(?:his|her)\s+(?:shoulders|muscles|arms|jaw|legs)\b/i.test(z))]
    .map((z) => (/\bshot\b/i.test(z) && KAMERALI.test(z) ? `Medium wide shot, eye-level, gentle push-in, ${o_ === "She" ? "her" : "him"} and the ${kim[1]} whole in the frame.` : z)).join(" ");
}) : p);
// "The heavy wooden ship hulls roll down the steep hill" ve "now appear suddenly in the calm waters" (165. deneme): gemi karada yağlı kütüklerin üstünde kayar, suda yüzer; belirivermez.
const GEMI_EN = "(?:ships?|ship\\s+hulls?|hulls?|galleys?|galleons?|boats?|rowboats?|vessels?)", KARADA_GEMI = tembel(() => new RegExp(`\\b(${GEMI_EN}\\s+(?:now\\s+|slowly\\s+|heavily\\s+)?)(roll|tumbl)(e?s|ing|e)?\\b(?=[^.]*\\b(?:hill|slope|hillside|ground|grass|land|mud|earth|ridge)\\b)`, "gi")), BELIREN_GEMI = tembel(() => new RegExp(`\\b(${GEMI_EN})\\s+(?:now\\s+)?(?:suddenly\\s+)?appear(s?)\\s+(?:suddenly\\s+)?(?=(?:in|on)\\s+the\\s+(?:[\\w-]+\\s+){0,2}?(?:waters?|sea|harbou?r|bay)\\b)`, "gi"));
export const kayanTekne = (p) => (dolu(p) ? her(p, (m) => {
  const kutuk = /\b(?:logs?|rails?|rollers?|sleds?|sledges?|skids?|planks?|timbers?|trailer|cart)\b/i.test(m);
  return m.split(/(?<=[.!?])\s+/).map((z) => (/\b(?:waves?|sea|ocean|storm|water|swells?|current|tide|surf)\b/i.test(z) ? z : z.replace(KARADA_GEMI, (_, once, f, ek) => `${once}slid${/ing/i.test(ek || "") ? "ing" : /s$/i.test(ek || "") ? "es" : "e"}${kutuk ? "" : " on greased wooden logs"}`))).join(" ").replace(BELIREN_GEMI, (_, g, tekil) => `${g} float${tekil} `);
}) : p);
// "The boat, ..., sliding over oily logs" (124), "ship hulls, rolling through mud" (165): eşyanın bir anlık hareketi tarifine girerse suda yüzerken de yuvarlanır.
const ESYA_HAREKETI = K.gi`,\s*(?:(?:slowly|now|heavily|gently)\s+)?(?:rolling|sliding|floating|flying|falling|moving|drifting|tumbling|sinking|speeding)\b[^,;.]*`;
export const duranEsya = (p) => (typeof p?.nesne?.tarif === "string" && p.nesne.tarif.search(ESYA_HAREKETI) > 0 ? { ...p, nesne: { ...p.nesne, tarif: p.nesne.tarif.replace(ESYA_HAREKETI, "") } } : p);
// "The flower, a small withered brown flower" her sahneye eklenir, ikinci sahnede kıza "a fresh, glowing red flower" uzattırılır (164. deneme): bir karede iki hâli çakışır. Solan ile taze ayrı çiçektir; hangisi hangi sahnedeyse orada söylenir.
const BITKI = "flower|rose|daisy|tulip|sunflower|poppy|plant|sapling|seedling|sprout|tree", SOLGUN = "withered|wilted|dried|dead|shriveled|shrivelled|drooping";
export const solanIleTaze = (p) => {
  const ad = String(p?.nesne?.ad || "").match(new RegExp(`\\b(${BITKI})$`, "i"))?.[1];
  if (!dolu(p) || !ad || !new RegExp(`\\b(?:${SOLGUN})\\b`, "i").test(`${p.nesne.ad} ${p.nesne.tarif || ""}`) || !p.sahneler.some((x) => new RegExp(`\\b(?:fresh|blooming|vibrant|glowing|bright|living)\\b[^.]{0,25}?\\b${ad}\\b`, "i").test(x?.prompt || ""))) return p;
  return { ...p, nesne: null, ...(typeof p.dunya === "string" ? { dunya: p.dunya.replace(new RegExp(`,\\s*(?:and\\s+)?(?:the|an?)\\s+(?:[\\w-]+\\s+){0,2}?${ad}\\s+(?:lies|stands|sits|rests)\\b[^,.;]*`, "i"), "") } : {}) };
};
/**
 * "Nasreddin Hoca eşeğe ters biniyor" (166. deneme): "rides the donkey backward" bir sahnede "sitting sideways" oldu, yüzü ve elleri isteyen çekimde eşeğin başı görünmediği için ters bindiği anlaşılmadı.
 * Her sahne sırtının eşeğin başına, yüzünün kuyruğuna dönük olduğunu söyler; hayvan ve binici bütün çekilir, şaşıran insanlar yol kenarındadır.
 */
const TERS_BINEK = [["eşe[kğ]", "donkey|mule"], ["at(?:a|ın|ına|ıyla)?(?!\\p{L})", "horse|mare|stallion"], ["katır", "mule|donkey"], ["deve(?!d)", "camel"]], TERS_BINER = K.u`(?<!\p{L})ters\s+(?:bin|otur)`;
const TERS_DURUS = K.gi`,?\s*\b(?:(?:sitting|seated|riding|perched)\s+)?(?:sideways|backwards?|facing\s+(?:the\s+)?(?:rear|back|backwards?|tail))\b`, BAKANLAR = K.u`(?<!\p{L})(?:insan|gören|köylü|halk|kalabalık|yoldan\s+geçen|komşu|herkes)\p{L}*`;
const BAKANLAR_EN = K.i`\b(?:villagers|onlookers|townspeople|passers-?by|people|crowd|men|women)\b`;
export const tersBinen = (p, konu = "") => {
  const k = String(konu || "").toLocaleLowerCase("tr"), binek = dolu(p) && TERS_BINER.test(k) && TERS_BINEK.find(([tr]) => new RegExp(`(?<!\\p{L})(?:${tr})`, "u").test(k))?.[1];
  if (!binek) return p;
  const ad = p.sahneler.map((x) => x?.prompt || "").join(" ").match(new RegExp(`\\b(?:${binek})\\b`, "i"))?.[0].toLowerCase(), kadin = /\b(?:she|her|woman|girl)\b/i.test(turu(p.karakter)), [o, onun] = kadin ? ["She", "her"] : ["He", "his"];
  if (!ad) return p;
  let kac = 0;
  return her(p, (m, i, x) => {
    const c = cumleler(m), bi = new RegExp(`\\b(?:rid(?:es|ing)|sits?|sitting|seated|mounted|perched)\\b[^.]*\\b${ad}\\b|\\b${ad}\\b[^.]*\\b(?:rid(?:es|ing)|sits?|sitting|seated)\\b`, "i"), j = c.findIndex((z) => bi.test(z) && !KAMERALI.test(z));
    if (j < 0) return m;
    const sira = kac++, arkadan = sira > 0, yakin = arkadan && i === p.sahneler.length - 1, yon = m.match(/\bfrom (?:right to left|left to right)\b/i)?.[0] || "from right to left";
    const temiz = c.filter((z) => !KAMERALI.test(z)).map((z) => z.replace(new RegExp(`,?\\s*\\b(?:while\\s+)?(?:sitting|seated|riding|perched|mounted)\\b[^,.]*\\b${ad}\\b(?!['’])[^,.]*`, "i"), "").replace(TERS_DURUS, "").replace(/\s+([.,])/g, "$1")).filter((z) => !bi.test(z) && !new RegExp(`^${onun}\\s+(?:face|head|body|back)\\s+(?:is\\s+)?(?:turned|turns|facing|faces)\\b`, "i").test(z));
    const bakan = BAKANLAR.test(String(x?.olay || "").toLocaleLowerCase("tr")) && !BAKANLAR_EN.test(m) ? ["Two villagers in brown robes stand at the roadside and stare at " + (kadin ? "her." : "him.")] : [];
    const kamera = yakin ? `Close-up shot from behind the ${ad}, following it at walking speed, eye-level, ${onun} whole face and shoulders in the frame, its tail soft in the foreground.` : arkadan ? `Medium wide shot from behind the ${ad}, following it at walking speed, eye-level, its tail in the foreground and the front of ${onun} face visible, the ${ad} and its rider whole in the frame.` : `Medium wide tracking shot from the side, moving beside them at walking speed, eye-level, the ${ad} and its rider whole in the frame.`;
    return [`${o} rides the walking ${ad} seated backward, ${onun} back toward its head and ${onun} face toward its tail, as it walks ${yon}.`, ...temiz, ...bakan, kamera].join(" ");
  });
};
// "yıldızlara gidebilir miyiz" (343. deneme): "A tiny, lonely spacecraft drifts silently through the center" sahnesinde kimse yoktu, çekim yüzü istiyordu; kazaklı çocuk yıldızların arasına, başlıksız yazılıyordu.
// Kahramanın yüzü her kareye referans olarak girer, o yüzden uzay sahnesi onun baktığı yerde kurulur: soruda gökevinin kubbesinde, hikâyede başının üstündeki gökte görünür.
const UZAY_BOSLUGU = K.i`\b(?:(?:outer|deep|interstellar)\s+space|(?:void|emptiness|blackness|vacuum|darkness|vastness)\s+(?:of\s+(?:outer\s+|deep\s+)?space|between\s+(?:the\s+)?stars)|space\s+between\s+(?:the\s+)?stars|(?:pitch-black|cosmic)\s+(?:vacuum|void|emptiness)|cosmic\s+dust|event\s+horizon|accretion\s+disk|(?<!\blike\s+(?:a|the)\s)black\s+hole|nebulae?|supernova|neutron\s+star|red\s+giant|spiral\s+galaxy|distant\s+galax(?:y|ies)|(?:giant|ringed|striped|red)\s+planet|(?:Jupiter|Saturn|Mars|Venus|Neptune|Uranus|Pluto)(?!\s+bar))\b`;
// Yerden çıplak gözle görülmeyen şey soruda gökevinin kubbesine yansır; yıldız ve geçen araç gecenin göğünde görünür.
const GOZLE_GORULMEZ = K.i`\b(?:event\s+horizon|accretion\s+disk|black\s+hole|nebulae?|supernova|neutron\s+star|red\s+giant|galax(?:y|ies)|planet|Jupiter|Saturn|Mars|Venus|Neptune|Uranus|Pluto)\b`, UZAY_SORUSU = K.u`(?<!\p{L})(?:neden|niye|niçin|nasıl|nedir|nerede|kaç|neler|ne|m[ıiuü](?:y[ıiuü]z|d[ıiuü]r|y[ıiuü]m|s[ıiuü]n)?)(?!\p{L})`;
const UZAYA_UYGUN = K.i`\b(?:space\s?suit|astronaut|cosmonaut|helmet|visor|spaceship|spacecraft|space\s?ship|space\s+station|cockpit|orbit|orbital|lunar\s+(?:surface|base|soil|dust|colony)|moon\s+(?:base|surface|colony)|martian|planet|robot|android|alien|planetarium|observatory)\b`;
const UZAYDA_KISI = K.i`\b(?:he|she|they|him|her|his|hers|them|their|(?:wo)?m[ae]n|boys?|girls?|child(?:ren)?|person|people|hands?|fingers?|crowd|figures?|silhouettes?|astronauts?|helmet|window|porthole|cockpit|cabin|screen|dome|eyepiece|photo(?:graph)?|painting|page|book)\b`;
export const uzaydaInsan = (p, konu = "") => {
  const kisi = String(p?.karakter || "").match(/^(?:an?|the)\s+(?:[\w-]+,?\s+){0,5}?(man|woman|boy|girl)\b/i)?.[1];
  if (!dolu(p) || !kisi || UZAYA_UYGUN.test(`${p.karakter} ${p.dunya || ""}`)) return p;
  const kadin = /^(?:woman|girl)$/i.test(kisi), [o, onun, onu] = kadin ? ["She", "her", "her"] : ["He", "his", "him"], soru = UZAY_SORUSU.test(String(konu || "").toLocaleLowerCase("tr")) && !/\b1[0-8]\d\d\b|\b(?:ancient|medieval|ottoman|century)\b/i.test(`${p.karakter} ${p.dunya || ""}`);
  const disarida = /\bsk(?:y|ies)\b/i.test(p.dunya || "") && !/\b(?:room|hall|kitchen|workshop|indoors|interior|ceiling)\b/i.test(p.dunya || "") && /\b(?:night|moonlit|starry|midnight)\b/i.test(p.dunya || "");
  let kac = 0;
  return { ...p, sahneler: p.sahneler.map((x) => {
    const c = cumleler(x?.prompt), govde = c.filter((z) => !KAMERALI.test(z) && !/\b(?:shots?|lens)\b/i.test(z));
    if (!govde.length || !UZAY_BOSLUGU.test(`${x.yer || ""} ${c.join(" ")}`) || UZAYDA_KISI.test(govde.join(" "))) return x;
    const gorunen = govde.filter((z) => !/\bfeels?\b/i.test(z)).slice(0, 3);
    if (soru && gorunen.length && (!disarida || GOZLE_GORULMEZ.test(gorunen.join(" ")))) return { ...x, yer: "Elsewhere, inside a dark planetarium hall with rows of empty seats", ara: "", prompt: [kac++ ? `${o} sits in one of the seats, leaning back, one hand on the armrest, soft pale light on ${onun} face.` : `${o} stands among the seats with ${onun} head tilted back, mouth slightly open, soft pale light on ${onun} face.`, `The whole round dome above ${onu} is filled with one moving picture of space: ${gorunen[0].replace(/^(?:The|An?)\b/, (a) => a.toLowerCase())}`, ...gorunen.slice(1), `Medium wide low-angle shot from the side, gentle push-in, ${onu} in the lower corner with ${onun} face turned up, the glowing dome filling the rest of the frame.`].join(" ") };
    const arac = /\b(?:space\s?(?:craft|ship)|ship|probe|satellite|rocket|capsule|shuttle|comet|meteor)\b/i.test(govde.join(" "));
    return { ...x, yer: disarida ? "" : "Elsewhere, on a dark open hill at night", ara: "", prompt: `${kac++ ? `${o} sits on the ground with ${onun} arms around ${onun} knees, looking up at the same sky.` : `${o} stands still with ${onun} head tilted back, mouth slightly open.`} Above ${onu} the black sky is crowded with sharp white stars${arac ? ", and one tiny steady point of light crosses it slowly" : ""}. Medium wide low-angle shot from the side, gentle push-in, ${onu} in the lower corner with ${onun} face turned up, the starry sky filling the rest of the frame.` };
  }) };
};
// "The red apple hits the dirt with a heavy thud. Dust particles swirl ..." (190. deneme, Newton): sahnede kimse yok, çekim ise yüzü ve elleri ister; adam elmanın yanına rastgele çizilirdi. Tek kahramanın yeri söylenir.
const BIRI_VAR = K.i`\b(?:he|she|they|him|her|his|hers|them|their|it|its|nobody|no\s+one|empty|deserted|alone|(?:wo)?m[ae]n|boys?|girls?|child(?:ren)?|person|people|hands?|fingers?|face|crowd|figures?|silhouettes?|reflection|shadow|photo(?:graph)?|portrait|letter|note|sign|map|footprints?)\b`;
const YERE_DUSEN = K.i`^(?:the|an?)\s+((?:[\w-]+\s+){1,4}?)(?:hits|lands|drops|falls|strikes|crashes|thuds|slams|bounces)\b[^.]*\b(?:dirt|ground|soil|grass|floor|earth|sand|snow|table|mud|pavement)\b`;
// "The shaded side of his face remains softly lit" (196. deneme): yalnız yüzüne düşen ışığı anlatan cümle onu sahneye koymaz; bardak tek başına parlıyordu.
const YUZE_ISIK = K.i`^(?:the\s+|a\s+)?(?:[\w-]+\s+){0,3}?(?:light|glow|beam|shaded\s+side|shadows?|highlights?)\b[^.]*\b(?:his|her)\s+(?:face|cheeks?|profile|hair|skin|features)\b[^.]*$`, AVUCLUK = K.i`\b(?:palm|hand|fist|finger|thumb)-?\s?(?:sized?|length|long)\b|\b(?:small|tiny|little)\b`;
// "The volcano erupts and lava flows down the slope. Wide shot.": manzara çekimi kimseyi istemez, lavın ya da selin içine kimse konmaz.
const YUZ_ISTER = K.i`\b(?:face|hands?|waist-up|medium|close-?up|head-to-toe|full-body)\b`, AFET = K.i`\b(?:lava|volcan\w*|erupt\w*|avalanches?|flood\w*|landslides?|mudslides?|tsunamis?|tornado\w*|hurricanes?|earthquakes?|explo(?:des?|sions?)|collaps\w+|wildfires?|blaz(?:e|es|ing)|inferno|flames?|smoke\s+(?:pours|billows|rises|spills|fills)|fire\s+(?:spreads|rages|engulfs|swallows|consumes)|tidal|giant\s+waves?|lightning|meteor\w*)\b`;
export const basrolYerinde = (p) => {
  const kisi = String(p?.karakter || "").match(/^(?:an?|the)\s+(?:[\w-]+,?\s+){0,5}?(man|woman|boy|girl)\b/i)?.[1];
  if (!dolu(p) || !kisi || p.ikinci || p.ucuncu) return p;
  const o = /^(?:woman|girl)$/i.test(kisi) ? "She" : "He";
  return her(p, (m, i, x) => {
    const c = cumleler(m), govde = c.filter((z) => !KAMERALI.test(z) && !/\bshots?\b|\bclose-?up\b/i.test(z) && !YUZE_ISIK.test(z.replace(/[.!?]+$/, "")));
    if (!govde.length || (c.some((z) => KAMERALI.test(z)) && !c.some((z) => KAMERALI.test(z) && YUZ_ISTER.test(z))) || AFET.test(govde.join(" ")) || UZAY_BOSLUGU.test(`${x.yer || ""} ${m}`) || BIRI_VAR.test(govde.join(" ")) || /(?<!\p{L})(?:boş|kimse|ıssız|yalnızca|uzakta)(?!\p{L})/u.test(String(x.olay || "").toLocaleLowerCase("tr"))) return m;
    const dusen = govde[0].match(YERE_DUSEN)?.[1]?.trim();
    // Avuç kadar ana eşyanın olayı uzaktan görünmez: eşya önde bütün, kahramanın yüzü hemen arkasındadır.
    const ad = String(p.nesne?.ad || "").trim(), kucuk = !dusen && ad && AVUCLUK.test(p.nesne?.tarif || "") && govde[0].toLowerCase().includes(ad.toLowerCase());
    if (kucuk) return [...c.slice(0, c.indexOf(govde[0]) + 1), `${o} bends down close to ${ad}, watching it.`, ...c.slice(c.indexOf(govde[0]) + 1).filter((z) => !(KAMERALI.test(z) && /\bshot\b|\bclose-?up\b/i.test(z))), `Close shot, eye-level, gentle push-in, the whole ${ad.replace(/^the\s+/i, "")} in front and ${o === "She" ? "her" : "his"} whole face just behind it, both in the frame.`].join(" ");
    c.splice(c.indexOf(govde[0]) + 1, 0, dusen ? `${o} stands one step behind the ${dusen}, body leaning back in surprise, looking down at the ${dusen}.` : `${o} stands right there, turned toward what is happening.`);
    return c.join(" ");
  });
};
// "Kadın parmaklarını kedinin boğazına bastırır" (197. deneme, "kediler neden mırlar"): sevgi filmi boğma karesine döner. Seven ya da yoklayan el boyna hafifçe konur.
const BASTIRIR = [["bastırır", "koyar"], ["bastırıp", "koyup"], ["bastırarak", "koyarak"], ["bastırınca", "koyunca"], ["bastırdığında", "koyduğunda"], ["bastırırken", "koyarken"], ["bastırmış", "koymuş"]];
const BOGAZA_EL = K.iu`((?<!\p{L})(?:parmak|el(?=[ile])|avu[cç])\p{L}*(?:\s+uçlarını|\s+uçları)?\s+(?:(?!boğaz)\p{L}+\s+){0,4}?)(boğaz|gırtla[ğk]|boyn)(ına|ana|una|ine)\s+(?:(?:hafifçe|sıkıca|sertçe|usulca|nazikçe|iyice)\s+)?(bastır\p{L}+)`;
const BOGAZA_ING = K.gi`\b(presses|pushes|digs|squeezes|clamps|pressing|pushing|digging|squeezing|clamping)\s+((?:(?:his|her|their|the|two|three|both)\s+){1,2}(?:[\w-]+\s+){0,2}?(?:fingers?|fingertips|hands?|palms?|thumbs?))\s+(?:(?:firmly|hard|tightly|gently|softly|lightly|deeply|directly)\s+)?(?:against|into|on|onto|to|around|over)\s+((?:the|a)\s+(?:[\w-]+\s+){0,3}?[\w-]+(?:'s|’s)|its)\s+(?:[\w-]+\s+){0,2}?(?:throat|neck)\b`;
// "Büyük bir güçle ağır ağır döndürür" derken söz "sanki bir çocuk oyuncağıymış gibi çeviriyordu" (210. deneme): zorlanan adam oyuncak çeviriyor gibi anlatılmaz.
const KOLAY_GIBI = K.iu`(?<!\p{L})(?:sanki\s+)?(?:(?:bir\s+)?(?:çocuk\s+)?oyunca(?:k|ğıymış)|(?:bir\s+)?tüy(?:müş)?|(?:bir\s+)?kuş\s+tüyü(?:ymüş)?)\s+gibi(?!\p{L})`, ZORLA_YAPAR = K.u`(?<!\p{L})(?:(?:büyük\s+bir\s+|bütün\s+|olanca\s+)gü[cç]\p{L}*|var\s+gücüyle|zorlukla|güçlükle|zorlanarak|ter\s+içinde)(?!\p{L})`;
export const kolayDegil = (p) =>
  !Array.isArray(p?.sahneler) || !p.sahneler.some((x) => KOLAY_GIBI.test(String(x?.seslendirme || "")) && ZORLA_YAPAR.test(String(x?.olay || "").toLocaleLowerCase("tr"))) ? p
    : { ...p, sahneler: p.sahneler.map((x) => (KOLAY_GIBI.test(String(x?.seslendirme || "")) && ZORLA_YAPAR.test(String(x?.olay || "").toLocaleLowerCase("tr")) ? { ...x, seslendirme: x.seslendirme.replace(KOLAY_GIBI, "var gücüyle") } : x)) };
// "Yandaki evin bacasına odun atarak ateşi yakar", "köydeki tek bacanın ateşi sönecekti" (371. deneme): odun bacaya atılmaz, ateş ocakta yanar; baca yalnız tüter.
const BACAYA_ODUN = K.giu`(?<!\p{L})(b)aca(sına|ya)(?=\s+(?:\p{L}+\s+){0,2}?(?:odun|çıra|kütü[kğ]|kömür|çalı)\p{L}*\s+(?:at|koy|doldur|yerleştir|taşı|ekle))`, BACA_ATESI = K.giu`(?<!\p{L})(b)aca(sın|n)ın(?=\s+ateş(?:i|in|ini)(?!\p{L}))`;
export const ocagaOdun = (p) => {
  if (!Array.isArray(p?.sahneler)) return p;
  const yaz = (x) => (typeof x === "string" ? x.replace(BACAYA_ODUN, (_, b, ek) => `${b === "B" ? "O" : "o"}cağ${ek === "ya" ? "a" : "ına"}`).replace(BACA_ATESI, (_, b, ek) => `${b === "B" ? "O" : "o"}ca${ek === "n" ? "ğın" : "ğının"}`) : x);
  const q = { ...p, sahneler: p.sahneler.map((x) => (x && typeof x === "object" ? { ...x, olay: yaz(x.olay), seslendirme: yaz(x.seslendirme) } : x)) };
  return JSON.stringify(q) === JSON.stringify(p) ? p : q;
};
// "Adam, kabinin korkuluğuna tutunarak kadını kucağına alır ve aşağıdaki ışıklara doğru eğilir ... aşağı indirir" (218. deneme, dönme dolapta kalan çift): on kat yukarıdaki kabinden kimse inmez, kimse kucağında indirmez.
const YUKSEK_KABIN = K.u`(?<!\p{L})(?:dönme\s*dola[pb]|teleferi[kğ])`, KABINDEN_INER = K.u`(?<!\p{L})(?:kucağın(?:a|da)\s[^.]{0,60}?(?:aşağı|indir|iner)|(?:aşağı(?:daki\s+\p{L}+\s+doğru|ya|\s+doğru)?|dışarı(?:ya)?)\s+(?:\p{L}+\s+){0,2}?(?:sark|atla|tırman|eğil|uzan|in(?:er|iyor|dir|meye)|süzül)|(?:halattan|direkten|demirlerden|iskeletten)\s+(?:\p{L}+\s+){0,2}?(?:in|kay|tırman))`, YERE_INEN = K.u`(?<!\p{L})(?:görevli|itfaiye|kurtarma\s+ekib|yere\s+(?:in|gel|var|ulaş)|(?:kabin|dolap|çember)\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:yere|dönerek|yeniden\s+dön)|kapı(?:sı)?\s+açıl|(?:kabin|kabini|dolap|dolabı|teleferik|çember|çark|motor)(?!\p{L})[^.]{0,40}?(?<!\p{L})(?:çalış|hareket\s+e[dt]|harekete\s+geç|dönmeye\s+başla|onarıl)|(?:kabin|kabini|dolap|teleferik|çember|tane(?:leri|si)?|kar|yağmur|yaprak(?:lar)?|ışık(?:lar)?|ışı[kğ]ı|tüy|damla(?:lar)?)(?!\p{L})\s+(?:\p{L}+\s+){0,2}?aşağı)`;
/** Yüksekte duran kabinden elle inilen olay; yoksa "". */
export const kabindenInen = (konu, olaylar) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), o = (olaylar || []).map(String);
  return YUKSEK_KABIN.test(`${k} ${o.join(" ").toLocaleLowerCase("tr")}`) ? o.find((x) => { const y = x.toLocaleLowerCase("tr"); return KABINDEN_INER.test(y) && !YERE_INEN.test(y); }) || "" : "";
};
// "Çünkü adam kadının tekerlekli sandalyeye mahkum olduğunu biliyordu" (218. deneme): sandalye hapishane değildir, söz ne göründüğünü söyler: yürüyemez.
// 984 denetimi: "sandalyeye bağlı adam bakar" cümlenin ortasıdır, "bağlı balonlar" hapis değildir. Yalın hâl ancak cümle orada bitiyorsa çevrilir, ardından kişi geliyorsa "kullanan" olur.
const SANDALYEYE = K.gu`(?<!\p{L})(T|t)ekerlekli\s+sandalyeye\s+(mahk[uû]m|bağımlı|bağlı)(dur|dır|du|dı|ydı|ydu)?(?!\p{L})(?:\s+(\p{L}+))?(?=(\s*[.,;:!?…"”]|\s*$)?)`;
const SANDALYELI_KISI = K.u`^(?:adam|kadın|çocuk|kız|oğlan|genç|yaşlı|dede|nine|asker|gazi|sporcu|ressam|piyanist|öğretmen|anne|baba|bir|eski|küçük)(?:\p{L}{0,4})$`;
const sandalyeli = (t) => String(t).replace(SANDALYEYE, (h, b, nasil, ek, ol, son) => {
  const y = (x) => (b === "T" ? "Y" : "y") + x, kalan = ol ? ` ${ol}` : "", ince = (z) => z.replace(/[ıu]/g, "i").replace(/a/g, "e");
  if (ek) return y(/^(?:dur|dır)$/.test(ek) ? "ürüyemiyor" : "ürüyemiyordu") + kalan;
  if (!ol) return son !== undefined ? y("ürüyemiyor") : h;
  const k = ol.match(/^(?:olduğu|kaldığı)(\p{L}*)$/u), g = ol.match(/^kalacağ(\p{L}+)$/u);
  if (k) return y(`ürüyemediği${ince(k[1])}`);
  if (g) return y(`ürüyemeyeceğ${ince(g[1])}`);
  const hazir = { olan: `${b}ekerlekli sandalye kullanan`, kalan: son === undefined ? y("ürüyemeyen") : h, kaldı: y("ürüyemez oldu"), kalmış: y("ürüyemez olmuş"), kalmıştı: y("ürüyemez olmuştu"), kalacak: y("ürüyemeyecek"), kalacaktı: y("ürüyemeyecekti") }[ol];
  if (hazir) return hazir;
  if (/^yaşıyor/.test(ol)) return `${b}ekerlekli sandalyeyle ${ol}`;
  return (nasil !== "bağlı" || !/^bir$|^eski$/.test(ol)) && SANDALYELI_KISI.test(ol) ? `${b}ekerlekli sandalye kullanan${kalan}` : h;
});
export const sandalyeSozu = (p) => {
  const metin = JSON.stringify(p ?? null);
  if (!Array.isArray(p?.sahneler) || metin.match(SANDALYEYE) === null) return p;
  const gez = (x) => (typeof x === "string" ? sandalyeli(x) : Array.isArray(x) ? x.map(gez) : x && typeof x === "object" ? Object.fromEntries(Object.entries(x).map(([k, v]) => [k, gez(v)])) : x);
  return gez(p);
};
export const nazikDokunanHikaye = (p) => {
  if (!Array.isArray(p?.sahneler)) return p;
  const duz = (t) => String(t || "").replace(BOGAZA_EL, (h, once, _y, _e, fiil) => { const y = BASTIRIR.find(([b]) => fiil.toLocaleLowerCase("tr") === b); return y ? `${once}boynuna hafifçe ${y[1]}` : h; });
  const sahneler = p.sahneler.map((x) => { const y = typeof x?.olay === "string" ? duz(x.olay) : null; return y && y !== x.olay ? { ...x, olay: y } : x; });
  return sahneler.some((x, i) => x !== p.sahneler[i]) ? { ...p, sahneler } : p;
};
// "Samuray iki eliyle tuttuğu kılıçları kınından çıkarmadan aynayı havaya kaldırır" (216. deneme): iki eli dolu kişi aynayı üçüncü elle kaldırıyordu. Kaldırdığı şey elindedir, öteki kınında, belinde, yanında durur.
const DOLU_EL = K.u`(?<!\p{L})iki\s+eliyle\s+(?:sıkıca\s+|sımsıkı\s+)?tuttuğu\s+(?=(?:\p{L}+\s+){0,4}?\p{L}+(?:m[ae]dan|m[ae]den|ken|[ae]rak|[ae]rek)\s+(?:\p{L}+\s+){0,2}?\p{L}+[ıiuü]\s+(?:\p{L}+\s+){0,3}?(?:kaldır|uzat|fırlat|aç|it|çek|yak|al|salla|savur)\p{L}*[.!]?)`;
export const doluEl = (p) => (Array.isArray(p?.sahneler) && p.sahneler.some((x) => DOLU_EL.test(String(x?.olay || ""))) ? { ...p, sahneler: p.sahneler.map((x) => (typeof x?.olay === "string" ? { ...x, olay: x.olay.replace(DOLU_EL, "") } : x)) } : p);
// "Ustanın eski çekiciyle kayığın kenarlarını zımparalayarak düzeltir" (226. deneme): çekiç zımparalamaz. "Ağır kayığı omuzlayarak iter": omuzdaki kayık itilmez.
// Alet filmin ipucuysa kalır ve uymayan iş düşer; değilse işin kendi aleti yazılır. Alet ile iş aynı cümleciktedir: "testereyle tahtayı keser, çekiçle çivi çakar" iki ayrı iştir, araya virgül, "ve" ya da başka eylem girmez.
const ALET_SOZU = "(?<!\\p{L})(çeki[cç]|testere|iğne|fırça|tornavida|kürek|küreğ|makas|rende|balta|tokma[kğ])(?:[ıiuü]|s[ıi])?(?:yl[ae]|l[ae])(?!\\p{L})((?:\\s+(?!(?:ve|ile|ama|sonra|ardından|da|de)(?!\\p{L})|\\p{L}+(?:[ae]r[ae]k|[ıiuü]p|[ae]rken|[ıiuü]r|(?<!l)[ae]r|yor|[dt][ıiuü]|m[ıiuü]ş|[ae]n|m[ae][kğ]\\p{L}*|[dt][ıiuü]ğ\\p{L}*|m[ae]d[ae]n)(?!\\p{L}))\\p{L}+){0,5}?)\\s+";
const ALET_ISI = [["zımparala", "zımpara kâğıdıyla", null], ["rendele", "rendeyle", "rende"], ["boya(?!n|l)", "fırçayla", "fırça"], ["dik", "iğneyle", "iğne"], ["çak", "çekiçle", "çeki[cç]|tokma[kğ]|balta|kürek|küreğ"], ["yont", "keserle", "balta|çeki[cç]|tokma[kğ]"], ["kes", "bıçakla", "testere|makas|balta"]].map(([is, alet, uyar]) => [tembel(() => new RegExp(`${ALET_SOZU}(${is}\\p{L}*)(?=(\\s+\\p{L}+[^.!?]*)?)`, "u")), alet, uyar && tembel(() => new RegExp(`^(?:${uyar})`, "u"))]);
const BASKA_DIKER = K.u`(?<!\p{L})(?:fidan|fide|ağa[cç]|çiçek|çiçeğ|direk|direğ|bayra[kğ]|anıt|göz|gül|kıvılcım|şimşek|yol|nefes|söz|ses|önün|umud)\p{L}*`, OMUZDA_ITILEN = K.u`\s+(?:omuzlayarak|sırtlayarak|kucaklayarak)(?=\s+(?:(?!(?!doğru\s|karşı\s)\p{L}+[ıiuü]\s)\p{L}+\s+){0,5}(?:iter|itiyor|iterek|itmeye|sürükle\p{L}*)(?!\p{L}))`;
export const aletinIsi = (p) => {
  if (!Array.isArray(p?.sahneler)) return p;
  const olaylar = p.sahneler.map((x) => String(x?.olay || "")), duz = (t, i) => ALET_ISI.reduce((y, [r, alet, uyar]) => {
    const m = y.match(r);
    if (!m || uyar?.test(m[1]) || BASKA_DIKER.test(m[2])) return y;
    const kalici = new RegExp(`(?<!\\p{L})${m[1].slice(0, -1)}`, "u").test(`${p.kurgu?.ipucu || ""} ${olaylar.filter((_, n) => n !== i).join(" ")}`.toLocaleLowerCase("tr"));
    const bagli = /(?:[ae]r[ae]k|[ıiuü]p)$/u.test(m[3]) && m[4];
    return y.replace(r, (h) => (kalici && bagli ? h.slice(0, h.length - m[3].length).trimEnd() : kalici ? h.slice(0, h.length - m[3].length) + (/yor$/u.test(m[3]) ? "onarıyor" : /(?:[ae]r[ae]k)$/u.test(m[3]) ? "onararak" : "onarır") : h.replace(/^\S+/u, alet)));
  }, t.replace(OMUZDA_ITILEN, ""));
  const yeni = olaylar.map(duz);
  return yeni.some((y, i) => y !== olaylar[i]) ? { ...p, sahneler: p.sahneler.map((x, i) => (yeni[i] !== olaylar[i] ? { ...x, olay: yeni[i] } : x)) } : p;
};
// "Kaptan geminin dümenini torununa bırakıyor" (210. deneme): son sahnede kaptan elini çekiyor ama dümeni tutan yok, torun yanında duruyordu. Bırakılan şey son sahnede alanın iki elindedir.
const DEVIR = K.u`\p{L}{2,}(?:[ıiuü]|n[ıiuü])\s+(?:(?:küçük|genç|tek|büyük)\s+)?(?:torun|oğl|kız|çırağ|kardeş|öğrenci|yeğen|evlad|mirasçı)\p{L}*[ae]\s+(?:bırak|devre[dt]|teslim\s+e[dt]|emanet\s+e[dt]|ver(?:ir|iyor|en|di)|hediye\s+e[dt])`;
const YERINDE_TUTULAN = K.i`\b(?:helm|(?:steering\s+|ship's\s+|pottery\s+)?wheel|tiller|plough|plow|oars?|reins)\b`, ELE_ALINAN = K.i`\b(?:watch|keys?|violin|fiddle|saz|lute|flute|oud|guitar|book|notebook|diary|album|box|ring|necklace|hat|cap|crown|sword|dagger|hammer|chisel|brush|compass|medal|flag|baton|staff|cane|lantern|lamp|letter|camera|telescope|toy|kite|scissors|whistle|drum|bell|map|scarf|coat|jacket|pen|trowel|ladle|spoon|rolling\s+pin)\b`;
export const devralanTutar = (p, konu = "") => {
  const kim = String(p?.ikinci?.ad || "").trim().replace(/^(?!the\b)/i, "the ").replace(/^The\b/, "the"), ad = String(p?.nesne?.ad || "").trim().replace(/^(?!the\b)/i, "the ").replace(/^The\b/, "the"), son = (p?.sahneler?.length || 0) - 1;
  if (!dolu(p) || kim.length < 6 || ad.length < 6 || son < 1 || !DEVIR.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const yerinde = YERINDE_TUTULAN.test(ad), isim = kim.split(/\s+/).at(-1), esya = ad.split(/\s+/).at(-1);
  if (!yerinde && !ELE_ALINAN.test(ad)) return p;
  return her(p, (m, i) => {
    if (i !== son || !new RegExp(`\\b${isim}\\b`, "i").test(m) || !new RegExp(`\\b${esya}\\b`, "i").test(m)) return m;
    if (new RegExp(`\\b(?:${isim}|boy|girl|child)(?:'s)?\\b[^.]*\\b(?:holds?|holding|grips?|gripping|takes?|taking|steers?|turns?|clutch\\w*|cradl\\w*|hugs?|plays?|wears?|hands)\\b[^.]*\\b${esya}\\b`, "i").test(m)) return m;
    const c = cumleler(m), k = c.findIndex((x) => new RegExp(`\\b${isim}\\b`, "i").test(x) && !/^(?:Second|Third)\s+character\b/i.test(x));
    if (k < 0) return m;
    c.splice(k + 1, 0, `${buyuk(kim)} now ${yerinde ? `grips the ${esya} with both hands` : `holds the ${esya} in both hands`}.`);
    return c.join(" ");
  });
};
// "Diyojen neden durmadı?" (194. deneme): adam bütün film boyunca yerinden kıpırdamadan yatıyordu.
const DURMADI = K.iu`(?<!\p{L})(\p{L}{3,})(['’]?\p{L}*\s+(?:neden|niye|niçin)\s+)(?:hiç\s+)?durmadı(?=\?)`, KIPIRTISIZ = K.u`(?<!\p{L})(?:kıpırdamadan|kımıldamadan|hareketsiz\p{L}*|yerinden\s+(?:bile\s+|hiç\s+)?(?:kalkma|kıpırdama|oynama)\p{L}*)`;
export const durmayanSoru = (p) => {
  if (!Array.isArray(p?.sahneler)) return p;
  // Soru, kıpırdamadan yatanı sormalıdır: "Tren neden durmadı?" başka sahnedeki yatan adamla ilgili değildir.
  const yatan = p.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr")).filter((o) => KIPIRTISIZ.test(o)).map((o) => o.split(/[\s,]+/)[0]).filter(Boolean);
  const duz = (t) => t.replace(DURMADI, (h, ozne, ara) => (yatan.includes(ozne.toLocaleLowerCase("tr")) ? `${ozne}${ara}yerinden bile kalkmadı` : h));
  return yatan.length && p.sahneler.some((x) => typeof x?.seslendirme === "string" && duz(x.seslendirme) !== x.seslendirme) ? { ...p, sahneler: p.sahneler.map((x) => (typeof x?.seslendirme === "string" ? { ...x, seslendirme: duz(x.seslendirme) } : x)) } : p;
};
// "Yunus ... metal gövdeye sürtünür" olayının üstünde "gövdesine sürtünür müydü?" (187. deneme): seyirci gördüğü şeyi soran sese inanmaz. Karede olan iş soru değil, sözdür.
const OLAN_SORU = K.iu`^(?!.*(?<!\p{L})(?:neden|niye|niçin|nasıl|kim\p{L}*|hangi|nerede\p{L}*|nereye|ne|kaç|yoksa|acaba|sizce|peki)(?!\p{L}))(.*?)(\p{L}{4,})\s+m[ıiuü](yd[ıiuü]|ym[ıiuü]ş)?\s*\?$`;
const FIIL_EKI = K.u`(?:[ıiuü]yor|[aeıiuü]r|[dt][ıiuü]|m[ıiuü]ş|[ae]cak|[ae]cek)$`;
export const olaniSoran = (p) => {
  if (!Array.isArray(p?.sahneler)) return p;
  const duz = (x) => {
    const m = String(x?.seslendirme || "").trim().match(OLAN_SORU), fiil = m?.[2].toLocaleLowerCase("tr"), kok = fiil && FIIL_EKI.test(fiil) ? fiil.replace(FIIL_EKI, "") : "";
    if (kok.length < 3 || /(?:m[ae]|m[ıiuü])$/u.test(kok) || !new RegExp(`(?<!\\p{L})${kok.replace(/[^\p{L}]/gu, "")}(?!(?:y?[ae])?m[ae](?!k)|\\p{L}*(?:bil|m[ae]k\\s+(?:iste|üzere)|m[ae]y[ae]\\s+(?:çalış|uğraş)))\\p{L}*`, "u").test(String(x?.olay || "").toLocaleLowerCase("tr"))) return x;
    // "Köpek sahibini bulamaz": olay olmadığını söylüyorsa soru söze dönmez, tersini söylerdi.
    if (new RegExp(`(?<!\\p{L})${kok.replace(/[^\p{L}]/gu, "")}(?:[ıiuü]?[lnt])?(?:y?[ae])?m[ae](?!k)`, "u").test(String(x?.olay || "").toLocaleLowerCase("tr"))) return x;
    const ek = (m[3] || "").toLocaleLowerCase("tr").replace(/^y/, ""), sert = /[çfhkpsşt]$/u.test(fiil);
    if (ek && /[dt][ıiuü]$/u.test(fiil)) return x; // "açtı mıydı" bozuktur, elle düzelmez
    return { ...x, seslendirme: `${m[1]}${m[2]}${sert && ek ? ek.replace(/^d/, "t") : ek}!` };
  };
  const sahneler = p.sahneler.map(duz);
  return sahneler.some((x, i) => x !== p.sahneler[i]) ? { ...p, sahneler } : p;
};
// "Hükümet onu yirmi yıldan uzun süredir özel kuralla korudu" (187. deneme): -dır süren işi, -dı biteni anlatır; ikisi bir arada bozuk Türkçedir. "Üç yıldır görmedi", "yıllardır beklediği gemi geldi" doğrudur.
const SUREDIR = K.iu`(?<!\p{L})(süre|yıl|ay|hafta|gün|saat|dakika|yıllar|aylar|haftalar|günler|saatler)d[ıi]r((?:\s+(?!\p{L}*(?:[ae]n|[dt][ıiuü][kğ]\p{L}*|[ıiuü]p|k[ae]n|[ae]r[ae]k|m[ae]y[ae]|m[ae]k)(?!\p{L}))\p{L}+){0,3}\s+)(\p{L}+[dt][ıiuü])(?=[.!]$)`;
// Yalnız sürerek yapılan işte: "On yıldır kapalı kapı açıldı" bir anda olandır, "On yıl kapalı kapı açıldı" bozuktur (960 denetimi).
const SUREN_IS = K.u`^(?:koru|bekle|ara|çalış|yaşa|sakla|taşı|bak|besle|gizle|izle|sür|yat|uyu|dur|kal|özle|yürü|dolaş|diren|savaş|büyüt|dinle|konuş)(?:[dt][ıiuü]|dür[dt]ü)$`;
export const sureliGecmis = (p) => {
  if (!Array.isArray(p?.sahneler)) return p;
  const duz = (t) => t.trim().replace(SUREDIR, (h, sure, ara, fiil) => (/(?:yordu|[ıiuü]rd[ıiuü]|[ae]rd[ıi]|m[ıiuü]şt[ıiuü]|m[ae]d[ıi]|m[ae]kt[ae]yd[ıi]|vardı|yoktu|değildi|(?:sız|siz|suz|süz)d[ıiuü]|[dt][ae]yd[ıi]|[ıiuü]yd[ıiuü]|kayıptı|aynıydı)$/iu.test(fiil) || !SUREN_IS.test(fiil.toLocaleLowerCase("tr")) ? h : `${/l[ae]r$/iu.test(sure) ? `${sure}c${/lar$/iu.test(sure) ? "a" : "e"}` : sure}${ara}${fiil}`));
  return p.sahneler.some((x) => typeof x?.seslendirme === "string" && duz(x.seslendirme) !== x.seslendirme.trim()) ? { ...p, sahneler: p.sahneler.map((x) => (typeof x?.seslendirme === "string" ? { ...x, seslendirme: duz(x.seslendirme) } : x)) } : p;
};
export const nazikDokunan = (p) => (dolu(p) ? her(p, (m) => m.replace(BOGAZA_ING, (_h, f, el, kim) => `${/ing$/i.test(f) ? "gently laying" : "gently lays"} ${el.replace(/fingers$/, "fingertips")} on ${kim} neck`)) : p);
// "The grey cat's throat muscles ripple visibly under the skin" (197. deneme): kürklü hayvanda derinin altında oynayan kas çizdirir. Mırlayan kedi sakin durur.
const KAS_DERI = K.i`\b(?:throat|neck|facial|jaw|vocal|tiny)\s+(?:muscles?|tendons?|cords?)\s+(?:[\w-]+ly\s+)?(?:ripples?|bulges?|pulses?|pulsates?|vibrates?|twitch(?:es)?|contracts?|flutters?|quivers?|moves?|throbs?)\b`;
export const kasGorunmez = (p) => (dolu(p) ? her(p, (m) => { const c = cumleler(m), k = c.filter((z) => !(KAS_DERI.test(z) && !/^(?:He|She)\b/.test(z) && /\b(?:cat|dog|horse|kitten|puppy|animal|lion|its|fox|bird|frog|skin|fur)\b/i.test(z))); return k.length && k.length < c.length ? k.join(" ") : m; }) : p);
// "He turns his head toward the window, looking up at the vast blue sky ... Close-up of the face" (196. deneme, "gökyüzü neden mavi"): film gökyüzünü anlatıyor, son karede gökyüzü yok, yalnız bakan yüz var.
const BAKILAN = [["g[oö]k(?!\\s*(?:kuşağı|gürült|delen))|gökyüzü", "sky"], ["gökkuşağı", "rainbow"], ["yıldız", "stars?|starry\\s+sky"], ["ay(?='|\\s|ı|a|$)|dolunay|hilal", "moon"], ["güneş(?=\\s+(?:batı|doğu|tutul))|gün\\s*batım", "sun|sunset"], ["deniz|okyanus", "sea|ocean"], ["dağ", "mountains?|peak"], ["yanardağ|volkan", "volcano"], ["şimşek|yıldırım", "lightning"], ["bulut", "clouds?"], ["kutup\\s+ışı", "northern\\s+lights|aurora"], ["uçurtma", "kite"], ["balon", "balloon"], ["uça[kğ]", "airplane|plane"], ["kuş", "birds?"]]
  .map(([tr, en]) => [tembel(() => new RegExp(`(?<!\\p{L})(?:${tr})`, "u")), tembel(() => new RegExp(`\\b(?:look(?:s|ing)?|gaz(?:es|ing)|star(?:es|ing)|watch(?:es|ing))\\s+(?:\\w+ly\\s+)?(?:up\\s+|out\\s+)?(?:at|into|toward|towards|over)?\\s*the\\s+(?:[\\w-]+,?\\s+){0,3}?(${en})\\b`, "i"))]);
export const konuyaBakan = (p, konu = "") => {
  const k = String(konu).toLocaleLowerCase("tr"), l = BAKILAN.filter(([tr]) => tr.test(k));
  // Yalnız soru konusunda: "denizde kaybolan balıkçı"da denize bakan yüz filmin en güçlü karesidir, yakın çekim kalır.
  if (!dolu(p) || !l.length || !GENEL_SORU.test(k) || p.ikinci || p.ucuncu) return p;
  const onun = /\b(?:woman|girl)\b/i.test(turu(p.karakter)) ? "her" : "his";
  return her(p, (m) => {
    const c = cumleler(m), y = c.findIndex((z) => KAMERALI.test(z) && /\bclose-?up\b/i.test(z) && /\bface\b/i.test(z)), e = y < 0 ? null : l.map(([, en]) => c.filter((z) => !KAMERALI.test(z)).join(" ").match(en)).find(Boolean);
    if (!e) return m;
    const ic = /\bwindow\b/i.test(m);
    c[y] = `Medium shot from ${ic ? "inside the room, slightly behind him" : "slightly behind him"}, eye-level, ${onun} turned face on one side and the ${e[1].toLowerCase()} ${/kite|balloon|plane|bird|moon|sun$|stars?$/i.test(e[1]) ? `clearly visible ${ic ? "through the open window" : "in the upper part of the frame"}` : `filling ${ic ? "the open window" : "the rest of the frame"}`}.`.replaceAll("behind him", `behind ${onun === "her" ? "her" : "him"}`);
    return c.join(" ");
  });
};
// "He shoves the massive boat forward ... three-quarter front tracking shot showing the whole face" (21:00 filmi, bvjcs0b9): yüz istenince çocuk kayığın içine, kameraya doğru yürürken çizildi, itme hiç görünmedi.
// Ağır şeyi iten ya da çeken onun dışındadır, ikisi yandan ve bütün görünür.
const AGIR_SEY = "rowboat|boat|canoe|raft|skiff|dinghy|cart|wagon|carriage|sledge|sled|sleigh|boulder|rock|stone|slab|block|log|trunk|barrel|crate|chest|wardrobe|piano|cannon|statue|anchor|millstone|car|truck|van|tractor|motorcycle|plough|plow|bathtub|safe";
const AGIR_ITEN = tembel(() => new RegExp(`^(He|She)\\s+(?:\\w+ly\\s+)?(shoves|pushes|heaves|rolls|hauls|drags|pulls|tugs)\\s+(?:the|his|her|an?)\\s+(?:(?!(?:little|tiny|small|toy|paper|miniature|model|into|onto|over|under|out|off|from|to|toward|towards|in|on|of|at|by|with|across|through|and|the|an?|his|her)\\b)[\\w-]+,?\\s+){0,3}?(${AGIR_SEY})(?=\\s*(?:[.,;]|$)|\\s+(?:forward|along|across|uphill|downhill|ashore|up|down|over|through|into|onto|toward|towards|to|out|back|from|away|with|by|against|aside|slowly|hard|off|past|on|in|around|until|as|while|and|closer|close|inch|free|clear|behind)\\b)(?!\\s+(?:over|off|from|out\\s+of)\\s+(?:his|her|the)\\s+(?:head|shoulder|chest|leg|foot|body))`, "i"));
const ICINDE_ITER = K.i`\b(?:inside|aboard|rows?|rowing|paddl\w*|oars?|steers?|steering|sits?|seated|kneel\w*|lies|lying|trapped|buried|lever|crowbar|winch|pulley)\b`;
export const agirIten = (p) => (dolu(p) ? her(p, (m) => {
  const c = cumleler(m), i = c.findIndex((x) => !KAMERALI.test(x)), e = i > 1 || i < 0 ? null : c[i].match(AGIR_ITEN);
  // Kızağı, arabayı çeken önünde yürür, onu önden alan yürüyüş kamerası doğrudur.
  if (!e || ICINDE_ITER.test(m) || (/^heaves$/i.test(e[2]) && /\b(?:up|upwards?|above|overhead|onto)\b/i.test(c[i])) || (/^(?:hauls|drags|pulls|tugs)$/i.test(e[2]) && /^(?:cart|wagon|carriage|sledge|sled|sleigh|plough|plow)$/i.test(e[3])) || (/^(?:stone|rock|slab|block|log|statue|trunk|chest|safe|anchor)$/i.test(e[3]) && !/\b(?:heavy|massive|huge|large|giant|big|enormous|great|fallen|long|thick|colossal)\b/i.test(e[0])) || /\b(?:open|shut|closed)\b/i.test(c[i].slice(e[0].length, e[0].length + 12))) return m;
  const [, kim, is, sey] = e, onun = /she/i.test(kim) ? "her" : "his", ad = sey.toLowerCase(), iter = /^(?:shoves|pushes|heaves|rolls)$/i.test(is);
  const yer = new RegExp(`\\b(?:behind|in\\s+front\\s+of|beside|outside)\\s+(?:the|it|its)\\b`, "i").test(m) ? [] : [`${kim} is outside the ${ad}, on the ground ${iter ? "behind" : "in front of"} it, ${onun} whole body leaning ${iter ? "into it" : "back"}.`];
  const kalan = c.map((x) => (KAMERALI.test(x) && /\b(?:shot|close-?up)\b/i.test(x) ? `Medium wide tracking shot from the side, eye-level, ${onun} whole body and the whole ${ad} in the frame.` : x));
  return [...kalan.slice(0, i + 1), ...yer, ...kalan.slice(i + 1)].join(" ");
}) : p);
// "He slides his fingers along the oily planks ..., both arms wrapped around the boat's side as he works" (aynı film): eller kalastayken kollar kayığa dolanmaz.
const ELI_ISTE = K.i`^(?:He|She)\s+[^,.]*\b(?:his|her)\s+(?:[\w-]+\s+)?(?:fingers|hands|palms)\b`, KOLU_DOLAR = K.i`,?\s+(?:with\s+)?both\s+arms\s+(?:wrapped|locked|clasped|curled)\s+(?:tightly\s+)?around\s+[^,.]*`;
export const tekIsliKol = (p) => (dolu(p) ? her(p, (m) => cumleler(m).map((c) => (ELI_ISTE.test(c) ? c.replace(KOLU_DOLAR, "") : c)).join(" ")) : p);
// "The distant bell of the village church tolls softly" (aynı film): yalnız duyulan çan, arkaya olmayan bir kilise çizdirdi. Filmin kendi çanı kalır.
const DUYULAN = K.i`^(?:(?:somewhere|far\s+away|in\s+the\s+distance|nearby),?\s+)?(?:the|an?)\s+(?:[\w-]+\s+){0,3}?(?:(bells?|horns?|howls?|cry|cries|drums?|sirens?|whistles?|songs?|hymns?|voices?|laughter|thunder|barking|clocks?|music|flutes?|call)\b[^.]*?\b(?:tolls?|rings?|chimes?|echoe?s?|sounds?|drifts?|carries|rolls|blares?|wails?|howls?|calls?|fades?|rumbles?|strikes?|plays?|is\s+heard|can\s+be\s+heard)|(trains?)\b[^.]*?\b(?:whistles?|rumbles?|echoe?s?|is\s+heard|can\s+be\s+heard))\b`;
export const duyulanSes = (p) => {
  if (!dolu(p)) return p;
  const film = [p.dunya, p.karakter, p.ikinci?.tarif, p.nesne?.ad].join(" ").toLowerCase();
  return { ...p, sahneler: p.sahneler.map((x) => {
    if (!x || typeof x.prompt !== "string") return x;
    const c = cumleler(x.prompt), kalan = c.filter((z, i) => { const y = i && !KAMERALI.test(z) && z.match(DUYULAN), s = y ? y[1] || y[2] : ""; return !s || /^(?:(?:he|she|they)\b[^.]*\b)?it\b/i.test(c[i + 1] || "") || film.includes(s.toLowerCase().replace(/s$/, "")) || new RegExp(`\\b(?:his|her|hands?|holds?|pulls?|swings?|blows?)\\b[^.]*\\b${s.replace(/s$/i, "")}`, "i").test(x.prompt); });
    return kalan.length < c.length && kalan.length >= 3 ? { ...x, prompt: kalan.join(" ") } : x;
  }) };
};
// "Key object: the torn cloth, a ragged strip of faded brown linen" iken olay "the torn cloth ..., bright crimson against the muted wood" diyordu (aynı film): klip yoktan ikinci, kırmızı bir bez çizdi.
const RENK_AILE = { red: "red", crimson: "red", scarlet: "red", orange: "orange", amber: "yellow", yellow: "yellow", golden: "yellow", green: "green", emerald: "green", turquoise: "blue", teal: "blue", blue: "blue", cobalt: "blue", navy: "blue", purple: "purple", violet: "purple", pink: "pink", white: "white", ivory: "white", cream: "white", black: "black", grey: "grey", gray: "grey", silver: "grey", brown: "brown", tan: "brown", beige: "brown" };
const RENKLER = Object.keys(RENK_AILE).join("|"), TONLU = "(?:(?:bright|deep|vivid|dark|pale|faded|rich|dull|light|soft|brilliant|blood)[\\s-]+)?";
export const esyaRengi = (p) => {
  const ad = String(p?.nesne?.ad || ""), son = ad.match(/([a-z]+)\s*$/i)?.[1], kendi = new Set((`${ad} ${p?.nesne?.tarif || ""}`.toLowerCase().match(new RegExp(`\\b(?:${RENKLER})\\b`, "g")) || []).map((r) => RENK_AILE[r]));
  if (!dolu(p) || !son || son.length < 3 || !kendi.size) return p;
  // Solmuş çiçeğin yanına getirilen taze çiçek ikinci bir eşyadır, rengi onundur (164. deneme).
  if (new RegExp(`\\b(?:fresh|new|another|second|other|different|blooming)\\b[^.]{0,30}\\b${son}\\b`, "i").test(p.sahneler.map((x) => x?.prompt).join(" "))) return p;
  const yabanci = (r) => !kendi.has(RENK_AILE[r.toLowerCase()]);
  const onunde = new RegExp(`\\b(the|his|her|a|an)\\s+((?:[\\w-]+,?\\s+){0,2}?)${TONLU}(${RENKLER})\\s+(?=(?:[\\w-]+\\s+)?${son}\\b)`, "gi"), ardinda = new RegExp(`(\\b${son}\\b[^.;]{0,60}?),\\s+(?:now\\s+|its\\s+)?${TONLU}(${RENKLER})\\s+against\\s+[^,.;]*`, "gi");
  return her(p, (m) => m.replace(ardinda, (tam, bas, r) => (yabanci(r) ? bas : tam)).replace(onunde, (tam, bas, ara, r) => (yabanci(r) ? `${bas} ${ara}` : tam)));
};
// "Exterior of a quiet riverbank ... the soft firelight from a nearby hearth flickers on the wet wood" (aynı film): açık havada ocak olmaz, model ateşi kayığın içinde yaktı.
const OCAKLI = K.i`\b(?:hearth|fireplace|chimney\s+fire|wood\s+stove)\b`, ISIK_TARZI = K.i`\b(?:light|glow|firelight|flicker\w*|glints?|warm\w*|amber)\b`;
export const disaridaOcak = (p, konu = "") => {
  if (!dolu(p) || !/^\s*(?:an?\s+)?(?:exterior|open|wide\s+open|outdoors?)\b/i.test(String(p.dunya || "")) || /(?<!\p{L})(?:oca[kğ]|şömine|soba|fırın|tandır|ateş|demirci|yangın)/u.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const sil = (m, ilkKalir) => cumleler(m).map((c, i) => {
    if (!OCAKLI.test(c) || !ISIK_TARZI.test(c) || KAMERALI.test(c)) return c;
    const parca = c.replace(/[.!?]+$/, "").split(/,\s+(?:and\s+)?|\s+while\s+/), kalan = parca.filter((x, k) => (!i && !k && ilkKalir) || !OCAKLI.test(x));
    return !kalan.length || kalan.length === parca.length ? (kalan.length ? c : "") : `${buyuk(kalan.join(", "))}.`;
  }).filter(Boolean).join(" ");
  return { ...her(p, (m) => sil(m, true)), dunya: sil(p.dunya, true) };
};
// "Fırıncı kadın köpeğin peşinden koşar" olayında karede köpek yok (10, 13, 60, 173, 198. denemeler): 498 sahnenin yirmi ikisinde olaydaki hayvan kare metnine hiç girmemişti, kahraman boş sokakta koşuyordu.
// Olayda kendisi bulunan hayvan kareye tarifi ve yeriyle girer. Sesi, izi, kabı, heykeli anılan ya da özel ad olan söz hayvan değildir.
const HAYVANIN_SEYI = K.u`^\s+(?:heykel|maket|resm|resim|oyuncak|oyunca|fotoğraf|figür|ses|iz(?:i|leri|ler|lerini|ini)(?!\p{L})|gölge|havla|miyav|kişne|ulu|koku|deri|yün|süt|post|kulübe|kafes|yuva|mama|tasma|kab[ıi]|kap(?=\s)|araba|göz(?:ü|lü)(?!\p{L})|gibi|kadar|misal|adlı|isimli|maske|kostüm|balı[ğk]|yumurta|tüy|kemi[ğk]|kürk|mezar|hayal|rüya|anı|hasret|et(?:i|in|ini|ine|inden|le|li|iyle)?(?!\p{L})|çorba|nal(?!et)|bakış|tuza[kğ]|tulumba|yad[iı]g[âa]r|pirzola|ciğer|peynir|sosis|sucu[kğ]|kebab|kebap|kavurma|kızartma|eyer|semer|dizgin|koşum|gübre|diş(?:i|in|ler)|kuyru[kğ]|otu(?!r)|diken|pay[ıi]|ağz[ıi]|uyku|uçumu|dağ[ıi]|motif|dövme|kabartma|broş)`, AT_A = K.u`^\s+(?:\p{L}+\s+)?(?:bin|atla|koş|yaklaş|sarıl|doğru|bak|uzan|uzat|ver|su(?!s)|saman|yem|havuç|elma|eyer|binerken)`; // "Ata yadigârı saat", "deve kuşu yumurtası", "kuzu eti", "kuş bakışı" (953 denetimi)
const HAYVAN_EKI = "(?:[ıiuü]n[ıiuü]?|n[ıiuü]n|y?[ıiuü]|s[ıi]|y?[ae]|[dt][ae]n?|y?l[ae]|n[ae]|n[ıi]|l[ae]r\\p{L}*|[ıiuü]yl[ae]|[ıiuü]n[ae]|[ıiuü]nd[ae]n?|[ıi]n[ıi]n)?(?!\\p{L})";
// "Sakin koyun sığ sularında" (187. deneme, yunus) koydur: yunus filminin ilk karesine koyun çizildi. "Çadırı kurdu" kurt, "teleskopla ayı gösterir" boz ayı, "horoz şekeri" horoz değildir.
const KOYDUR = K.u`^koyun\s+(?:(?:sığ|sakin|derin|mavi|soğuk|ılık|berrak|turkuaz|durgun)\s+)*(?:suların|suyun|kıyısı|kenarı|içi|ortası|ağzı(?:nda|na|ndan)|dibi|girişi|kumsalı|açığı|açıkları|karşı|iki\s+yaka|çevresi|etrafı)|^koyuna\s+(?:demir|gir|sığın|yanaş|açıl|doğru\s+(?:yüz|kürek|dümen))|^koyunda\s+(?:demir|yüz|bekleyen\s+(?:tekne|gemi))`;
const KOY_ONU = K.u`(?<!\p{L})(?:ıssız|gizli|sığ|korunaklı|rüzgârsız|turkuaz|kayalık|deniz)\s+(?:bir\s+)?$`, FIIL_KURDU = K.u`^kurdu\s*(?:$|[.,;:!?]|ve(?!\p{L}))`, KURULAN = K.u`(?<!\p{L})(?:çadır|tuza[kğ]|sofra|masa|düzen|hayal|kamp|salınca[kğ]|tezgâh|iskele|köprü|saat|cümle|ağ|ağaç|kitap|tahta|deniz|para|şirket|dükkân|yuva|ateş|kule|pusu|fabrika|okul|düzene[kğ])(?:\p{L}{1,4})?\s+$`;
const GOKTEKI_AY = K.u`^ayı\s+(?:\p{L}+(?:ca|la|le|yla|yle|dan|den)\s+)?(?:izle|göster|gör|seyre|bak|işaret|ara(?!s)|aydınlat|çiz|çek|fotoğraf|kapat|ört|aş|geç|bul)`, AYI_ONU = K.u`(?<!\p{L})(?:boz|kahverengi|kara|yaralı|yavru|dev|büyük|kutup|anne|iki|aç|kızgın)\s+$`;
const HAYVANLI_AD = K.u`^(?:horoz\s+(?:şeker|ibiği\s+çiçe)|kuzu\s+kula[kğ]|keçi\s+yol|tavuk\s+su(?:yu|yun)|tavşan\s+kanı|kuş\s+(?:üzüm|uçuşu|palaz|yemi)|at\s+(?:kestane|gözlü[kğ]|nalı|hırsız)|kedi\s+(?:merdiven|dili)|domuz\s+bağı|karga\s+burun|güvercin\s+gerdan|deve\s+hörgü|ördek\s+(?:surat|başlı)|kurt\s+adam|(?:yavru\s+)?\p{L}+\s+(?:\p{L}+\s+)?(?:desenli|kanatlı|şeklinde|biçiminde|figürlü|resimli|motifli|baskılı|şekilli|biçimli|kostümlü|maskeli))`;
const NESNE_EKI = K.u`(?:[^aeıioöuü][ıiuü]|y[ıiuüae]|[^aeıioöuüy][ae]|[dt][ae]n|l[ae])$`;
const hayvanDegil = (once, soz) => KOYDUR.test(soz) || (/^koyun(?:a|da|dan)?(?!\p{L})/u.test(soz) && KOY_ONU.test(once)) || FIIL_KURDU.test(soz) || (/^kurdu/.test(soz) && KURULAN.test(once)) || (GOKTEKI_AY.test(soz) && !AYI_ONU.test(once) && !(/(?<!\p{L})bir\s+$/u.test(once) && !/^ayı\s+(?:aş|geç|bul)/.test(soz))) || HAYVANLI_AD.test(soz);
const KOVALANAN = K.u`^(?:\p{L}*\s+)?(?:peşin|ardın|arkasından|kovala|takip|yakala)`, HAYVANLA = K.u`^(?:\p{L}*l[ae](?!\p{L})|\p{L}*l[ae]r[ıi]\p{L}*|\s+(?:ile|ve)\s|\s+birlikte|\s+beraber|\p{L}*\s+(?:birlikte|yanlarında|yanında|bekle))`, UZAGINDA = K.u`^\p{L}*\s+(?:doğru|bak|gör|fark|izle|seyre|göz|sesle|uzaktan|belir)`;
// "Çatıdaki yavru kediye doğru koşar": kedi çatıdadır, kızın önünde yerde değil.
const HAYVANIN_YERI = [["çatıda", "up on the roof"], ["damda", "up on the roof"], ["ağaçta", "up in the tree"], ["dalda", "up on the branch"], ["duvarda|duvarın\\s+üstünde", "on top of the wall"], ["balkonda", "up on the balcony"], ["çıkıntıda", "on the ledge below"], ["kayalıklarda|kayalıkta", "on the rocks"], ["kayada|kayanın\\s+üstünde", "on the rock"], ["kuyuda|kuyunun\\s+dibinde", "down in the well"], ["çukurda", "down in the pit"], ["karşı\\s+kıyıda", "on the far bank"], ["suda|nehirde|denizde|gölde", "in the water"], ["buzda|buzun\\s+üstünde", "on the ice"], ["pencerede", "at the window"], ["köprüde", "on the bridge"], ["savanada|ovada|bozkırda", "out on the open plain"], ["gökte|gökyüzünde|havada", "in the air above"]].map(([t, en]) => [tembel(() => new RegExp(`(?<!\\p{L})(?:${t})(?:ki)?\\s+(?:\\p{L}+\\s+){0,2}$`, "u")), en]);
// "Çocuk kediyi kucağına alır": kedi yanında değil kollarındadır; "ata biner": at onu taşır; "pencereden izler": hayvan camın ötesindedir (960 denetimi).
const KUCAGINA = K.u`(?<!\p{L})(?:kuca[kğ]\p{L}*|kollarının\s+arasın\p{L}*|kollarına\s+al\p{L}*|göğsüne\s+(?:bas|yasla)\p{L}*)`, BINEN = K.u`(?<!\p{L})(?:bin(?:er|iyor|ip|miş|en|erek|di)(?!\p{L})|sırtında(?!ki)|sırtına\s+(?:atla|bin|çık)|dörtnala)`, CAMDAN = K.u`(?<!\p{L})(?:pencere(?:den|sinden)|camdan|camın\s+(?:ardından|arkasından))`;
// "Is in plain sight out on the open plain, its whole body in the frame" (198. deneme, denetim çizdi): uzaktaki çita adamın dibinde ve iki kuyruklu çıktı. Uzaktaki hayvan küçük ve yandan çizilir,
// kahraman solda büyük kalır, aralarındaki boş yer söylenir.
const UZAKTAKI_HAYVAN = K.u`(?<!\p{L})(?:uzakta|ufukta|uzaklarda|ilerideki\s+tepede)(?:ki)?\s+(?:(?:bir|tek|yavru|dev|koca|büyük|küçük|yaşlı|yalnız|beyaz|siyah|kara|boz|kahverengi|gri|yatan|giden|bekleten|\p{L}+(?<![dt])[ae]n|\p{L}+l[ıiuü])\s+){0,2}$`, UZAK_YER = { "out on the open plain": ["Far away on the open plain", "wide empty ground"], "on the far bank": ["On the far bank", "the whole width of the water"], uzak: ["Far away", "wide empty ground"], su: ["Far away", "wide open water"] };
// 969 denetimi: balina yürümez, uyuyan aslan yatar, daldaki maymun yere inmez, uçan kuş bu kuralın işi değildir.
const UCAN_AD = K.u`^(?:yavru\s+)?(?:kuş|kartal|şahin|martı|atmaca|doğan|gökdoğan|baykuş|karga|güvercin|serçe|kırlangıç|papağan|albatros|akbaba|kuzgun|saksağan|bülbül|yarasa|kelebe|arı)`, YUKSEKTE = K.u`(?<!\p{L})(?:ağa(?:ç|c)|dal(?:da|ın|lar)|çatı|dam(?:da|ın)|balkon|direğ|direk|kaya(?:nın\s+tepe|lığın\s+tepe)|havada|gök|uç(?:an|ar|uyor|uş)|yuva)`;
// Kaplumbağa, ördek, su samuru karada da olur: yakında su anılıyorsa yüzer.
const SUDA_AD = K.i`\b(?:whale|dolphin|shark|seal|orca|walrus|fish)\b`, SUDA_OLUR = K.i`\b(?:turtle|tortoise|duck|duckling|swan|goose|otter|beaver|hippo\w*)\b`, SU_SOZU = K.u`(?<!\p{L})(?:deniz|sahil|göl|ırma|nehir|nehri|dere|kumsal|plaj|kıyı|okyanus|dalga|havuz)|(?<!\p{L})su(?:da|dan|ya|yun|lar)?(?!\p{L})`, SU_IZI = K.i`\b(?:sea|ocean|lake|river|pond|shore|beach|waves?|bay|harbou?r)\b`, UYUR = K.u`(?<!\p{L})uyu(?:yan|r|yor|yakal)`, YATAR = K.u`(?<!\p{L})(?:yat(?:an|ar|ıyor|mış)|uzan(?:an|mış|ır|ıyor)|dinlen)`, OTURUR = K.u`(?<!\p{L})otur`, DURUR = K.i`\b(?:stork|heron|crane|flamingo|ostrich)\b`, DURAR = K.u`(?<!\p{L})(?:dur(?:an|ur|uyor)|bekle|otla|su\s+iç)`;
const IRI = K.i`\b(?:horse|donkey|cow|camel|elephant|bear|lion|tiger|deer|zebra|dolphin|whale|crocodile|ox|buffalo)\b`, BINILEN = K.i`\b(?:horse|donkey|camel|elephant)\b`;
const hayvaninHali = (k, ad, o) => (KUCAGINA.test(k) && !IRI.test(ad) ? `lies calmly in ${o === "him" ? "his" : o === "her" ? "her" : o === "them" ? "their" : "its"} arms` : BINEN.test(k) && BINILEN.test(ad) ? `carries ${o} on its back` : CAMDAN.test(k) ? "is in plain sight just outside the window" : "");
// "Gökdoğan bir ok gibi aşağıya süzülür" ama karede yalnız "the wind from the falcon's passage" (198. deneme): hayvanın izi, sesi, rüzgârı hayvanın kendisi değildir. Dalan ve süzülen kuş yerde durmaz, kişinin önünde yukarıdadır.
const HAYVANIN_IZI = K.gi`\b(?:the|a|an|its)\s+(?:[\w-]+\s+){0,2}?[\w-]+['’]s\s+(?:passage|wind|shadow|cry|call|voice|sound|trail|descent|dive|speed|flight|howl|bark|tracks?|path)\b`, DALAN_TR = K.u`(?<!\p{L})(?:dal(?:ar|ıyor|ıp|arken|arak)(?!\p{L})|pike|aşağı(?:ya|lara)?\s+(?:doğru\s+)?(?:\p{L}+\s+)?(?:süzül|in(?:er|iyor)|at(?:ıl|lar)))`, HAVADA_TR = K.u`(?<!\p{L})(?:dal(?:ar|ıyor|ıp|arken|arak)(?!\p{L})|pike|süzül|uç(?:ar|uyor|up|arken|arak)(?!\p{L})|kanat\s+(?:çırp|aç|ger)|kanatlarını|havalan|yüksel)`, HAYVANCA = K.u`(?<!\p{L})(?:kanatlar|gaga|pençe|pati|yele|kuyru[kğ]|yüzge[cç]|avın[aı]|sürü(?:sü|nün|ye|yü)|yavrular|kükre|tüne|kon(?:ar|uyor|up)(?!\p{L}))`;
const HAYVAN_KABI = [["sepet", "basket"], ["kafes", "cage"], ["kutu", "box"], ["sandı[kğ]", "crate"], ["ahır", "barn"], ["kümes", "coop"], ["ağıl", "pen"], ["akvaryum", "aquarium"], ["kova", "bucket"], ["bavul", "suitcase"]], ICINDEKI = K.u`(?<!\p{L})(\p{L}+?)(?:n?[ıiuü]n\s+içinde(?:ki)?|[dt][ae](?:ki)?)\s+(?:(?!(?:adam|kadın|çocuk|kız)(?!\p{L})|\p{L}+l[ae]r[ıi]?\s)\p{L}+,?\s+(?:ve\s+)?){0,3}$`;
const cogulHayvan = (ad) => (/(?:sheep|deer|fish)$/i.test(ad) ? ad : /(?:s|x|ch|sh)$/i.test(ad) ? `${ad}es` : ad.replace(/mouse$/i, "mice").replace(/goose$/i, "geese").replace(/wolf$/i, "wolves").replace(/calf$/i, "calves").replace(/(?<![aeiou])y$/i, "ies").replace(/(?<!mice|geese|ves|ies)$/i, "s"));
export const olaydakiHayvan = (p) => {
  const kisi = String(p?.karakter || "");
  if (!dolu(p) || !/^(?:an?|the|two)\s/i.test(kisi)) return p;
  const kadin = /\b(?:woman|girl)\b/i.test(turu(kisi)), adlar = [p.ikinci, p.ucuncu].filter((y) => y?.ad);
  const hepsi = p.sahneler.map((x) => String(x?.prompt || "")).join(" ");
  return her(p, (m, i, x) => {
    const olay = String(x?.olay || ""), k = olay.toLocaleLowerCase("tr");
    if (k.length !== olay.length) return m;
    for (const [tr, ad, es, tarif] of [...HAYVAN_TARIFI, ...KOSANLAR]) {
      const y = k.match(new RegExp(`(?<!\\p{L})(?:yavru\\s+)?(?:${tr})${HAYVAN_EKI}`, "u"));
      if (!y || new RegExp(`\\b(?:${es})|\\b(?:animals?|creatures?|pup|foal|cub|kitten)\\b`, "i").test(m.replace(HAYVANIN_IZI, "")) || new RegExp(`\\b(?:${es})\\b`, "i").test(turu(kisi))) continue;
      const kalan = k.slice(y.index + y[0].length), once = k.slice(0, y.index), taninan = adlar.find((z) => new RegExp(`\\b(?:${es})\\b`, "i").test(z.ad));
      // "Sepetin içinde koyun, ördek ve horoz" (182. deneme): hayvan başka bir şeyin içindedir, kahramanın yanına konmaz, kabının içinde ve kareye girer.
      const ic = once.match(ICINDEKI);
      const kabi = ic && HAYVAN_KABI.find(([t]) => new RegExp(`^(?:${t})$`, "u").test(ic[1]))?.[1];
      if (!kabi && /(?:içinde|içindeki)\s+(?:\p{L}+,?\s+(?:ve\s+)?){0,3}$/u.test(once)) continue;
      if (kabi) {
        if (HAYVANIN_SEYI.test(k.slice(y.index + y[0].length)) || hayvanDegil(once, k.slice(y.index)) || ic[1] === "ahır" && /(?<!\p{L})(?:dışarı|önünde)/u.test(once)) continue;
        // Kabın içinde sayılan hayvanların hepsi olaydaki sırasıyla yazılır.
        const ardi = k.slice(y.index + y[0].length).match(/^(?:\s*,\s*|\s+ve\s+)(?:\p{L}+(?:\s*,\s*|\s+ve\s+)){0,2}\p{L}+/u)?.[0] || "", liste = k.slice(ic.index, y.index + y[0].length) + ardi;
        const hepsiIcinde = HAYVAN_TARIFI.map(([t, en]) => [liste.match(new RegExp(`(?<!\\p{L})(?:${t})${HAYVAN_EKI}`, "u"))?.index ?? -1, en]).filter(([n]) => n >= 0).sort(([x1], [x2]) => x1 - x2).map(([, en]) => en).filter((en, n, d) => d.indexOf(en) === n);
        const c = cumleler(m), n = c.findIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z)), cok = hepsiIcinde.length > 1, bilinir = adlar.some((z) => new RegExp(`\\b(?:${es})\\b`, "i").test(z.ad)) || new RegExp(`\\b(?:${es})\\b`, "i").test(hepsi);
        // Sahnede tek yan kişi kalır: cümle onu da anarsa hayvanlarla birlikte düşmez.
        const izleyen = adlar.map((z) => z.ad.trim().replace(/^(?:the|an?)\s+/i, "")).find((z) => KISI_TURU.test(z) || /\b(?:brother|sister|father|mother|friend|neighbou?r)\b/i.test(z) ? m.toLowerCase().includes(`the ${z.toLowerCase()}`) : false) || "";
        if (n > 0) c[n] = `Medium wide shot, eye-level, gentle push-in, ${kadin ? "her" : "him"} and the ${kabi} both whole in the frame.`;
        return [c[0], cok ? `${buyuk(hepsiIcinde.map((en) => `the ${en}`).join(", ").replace(/, (?=[^,]*$)/, " and "))} stand in plain sight inside the ${kabi}${izleyen ? ` in front of the ${izleyen}` : ""}.` : `${bilinir ? `The ${ad}` : `${buyuk(tarif)},`} is in plain sight inside the ${kabi}.`, ...c.slice(1)].join(" ");
      }
      if (/^\p{Lu}/u.test(olay.slice(y.index)) && (y.index > 0 || (/^(?:yunus|aslan|şahin|ceylan|kartal|kaplan)/.test(y[0]) && !HAYVANCA.test(kalan) && !(/^(?:şahin|kartal)/.test(y[0]) && HAVADA_TR.test(kalan)))) || hayvanDegil(once, k.slice(y.index)) || (HAYVANIN_SEYI.test(kalan) && !(NESNE_EKI.test(y[0]) && /^\s+izle(?!ri)/u.test(kalan))) || (/^deve$/.test(y[0]) && /^\s+kuş/u.test(kalan)) || (y[0] === "ata" && !AT_A.test(kalan)) || /^['’]/.test(kalan) || /(?<!\p{L})(?:oyuncak|tahta|bronz|taş|kâğıt|robot|porselen|peluş)\s+$/u.test(once)) continue;
      const c = cumleler(m), kok = `${y[0].match(/(?:[ıiuü]yl[ae]|y?l[ae]|l[ae]r[ıi]\p{L}*)$/u)?.[0] || ""}${kalan}`, onlar = /^(?:They|(?:He|She)\s+and)\b/.test(c[0] || "") || /^two\s/i.test(kisi), o = onlar ? "them" : kadin ? "her" : !KISI_TURU.test(turu(kisi)) && !/\b(?:he|his|him|she|her)\b/i.test(m) ? "it" : "him";
      const binen = /^(?:at|eşe|deve|fil)/.test(tr) && /^\s+(?:üzerinde|üstünde|sırtında|biner|binmiş|binip|binerek|bindi)/u.test(kalan);
      const kim = taninan ? buyuk(taninan.ad.trim()) : new RegExp(`\\b(?:${es})\\b`, "i").test(hepsi.replace(HAYVANIN_IZI, "")) ? `The ${ad}` : buyuk(tarif), sade = kim.startsWith("The ") ? kim : `${kim},`;
      const kovala = KOVALANAN.test(kalan.trimStart()) || KOVALANAN.test(kalan), yer = binen ? "" : kovala ? "runs a few steps ahead of" : HAYVANLA.test(kok) ? "stays close beside" : UZAGINDA.test(kalan) || /^\s+(?:doğru|bak|gör|fark|izle|seyre)/u.test(kalan) ? "is in plain sight in front of" : y[0].replace(/^yavru\s+/, "").length <= 5 && /^\s*(?:,|\p{L})/u.test(kalan) && new RegExp(`^(?:yavru\\s+)?(?:${tr})$`, "u").test(y[0]) ? "is in plain sight in front of" : "is right beside";
      const hali = !binen && !kovala && hayvaninHali(k, ad, o), konum = !hali && !binen && !kovala && HAYVANIN_YERI.find(([t]) => t.test(once))?.[1];
      const yuzer = SUDA_AD.test(ad) || (SUDA_OLUR.test(ad) && (SU_SOZU.test(k) || SU_IZI.test(`${m} ${p.dunya || ""}`)));
      // "Kızın değneğiyle koyunları sürerken" (116. deneme): sürü tek koyun gibi "its whole body" diye yazılıyordu.
      // "Köpekleri" tek köpeğin sahibini de söyler (45. deneme): tarifi tek hayvansa ya da güdülmüyorsa sürü sayılmaz.
      const cokEki = y[0].replace(new RegExp(`^(?:yavru\\s+)?(?:${tr})`, "u"), ""), suru = !binen && /^l[ae]r/.test(cokEki) && (taninan ? /(?:sheep|deer|(?<!s)s)$/i.test(taninan.ad.trim()) : true) && (!/^l[ae]r[ıi]/.test(cokEki) || /^\s+(?:\p{L}+\s+)?(?:sür(?:er|üy|üp|me)|güd|otlat|topla|say(?:ar|ıy|ıp)|besle|sağ(?:ar|ıy)|yönlendir|ağıla|sula)/u.test(kalan));
      const uzak = !hali && !binen && !kovala && !UCAN_AD.test(y[0]) && !YUKSEKTE.test(once.slice(-32)) && (UZAK_YER[konum] || (UZAKTAKI_HAYVAN.test(once) && (yuzer ? UZAK_YER.su : UZAK_YER.uzak)));
      const ucar = UCAN_AD.test(y[0]) && !hali && !binen && !kovala && !uzak && (DALAN_TR.test(kalan) ? "dives steeply with its wings folded back, high on the left in front of" : HAVADA_TR.test(kalan) ? "glides with its wings spread wide, high on the left in front of" : "");
      const cumle = uzak ? `${uzak[0]}, ${kim.startsWith("The ") ? `the ${ad}` : kim[0].toLowerCase() + kim.slice(1)} ${yuzer ? "swims at the surface, its curved back above the water" : UYUR.test(once.slice(-24) + " " + kalan) ? "lies asleep in profile" : /\bcrocodile\b/i.test(ad) || YATAR.test(once.slice(-24) + " " + kalan) ? "lies in profile" : OTURUR.test(once.slice(-24) + " " + kalan) ? "sits in profile" : DURUR.test(ad) || DURAR.test(once.slice(-24) + " " + kalan) ? "stands in profile" : "walks in profile"}, small in the distance, ${yuzer ? "wide open water" : uzak[1]} between ${o} and the ${ad}.` : hali ? `${sade} ${hali}, its whole body in the frame.` : konum && !ucar ? `${sade} is in plain sight ${konum}, its whole body in the frame.` : ucar ? `${sade} ${ucar} ${o}, its whole body in the frame.` : binen ? `${onlar ? "They ride" : kadin ? "She rides" : "He rides"} ${taninan ? taninan.ad : kim.startsWith("The ") ? `the ${ad}` : tarif}, the whole ${ad} and ${onlar ? "the riders" : "the rider"} in the frame.` : suru ? `${kim.startsWith("The ") ? "The" : "Several"} ${cogulHayvan(ad)} ${yer.replace(/^runs/, "run").replace(/^stays/, "stay").replace(/^is\b/, "are")} ${o}, all of them in the frame.` : `${sade.replace(/,$/, "")}${sade.endsWith(",") ? "," : ""} ${yer} ${o}, its whole body in the frame.`;
      const j = c.findIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z));
      if (j > 0) c[j] = uzak ? `Wide shot from the side, eye-level, gentle push-in, ${o} large on the left, the small distant ${ad} on the right.` : kovala ? `Medium wide tracking shot from the side, eye-level, ${onlar ? "all of them" : `${o} and the ${ad}`} whole in the frame.` : /\bclose-?up\b|\bwaist-?up\b|\bwhole\s+(?:face|head)\b/i.test(c[j]) ? `Medium wide shot from the side, eye-level, gentle push-in, ${onlar ? "all of them" : `${o} and the ${ad}`} whole in the frame.` : c[j];
      return [c[0], cumle, ...c.slice(1)].join(" ");
    }
    return m;
  });
};
// "İki avcı, ellerindeki boş tüfeklerle tilkiyi takip eder" (173. deneme), "elindeki fenerle izleri takip eder" (90), "ağın arasında sararmış bir fotoğraf fark eder" (70): olayın eşyası karede yoktu, 500 sahnenin yirmi dördünde.
// İngilizcesi belli eşya (mantik.js, IPUCU_ESYASI) olayda elde, boyunda ya da göz önündeyse ve sahne onu hiç anmıyorsa yerine yazılır. Kimin elinde olduğu belli değilse, iki eli doluysa dokunulmaz.
const ESYA_SIFATI = [["kırmızı|kızıl", "red"], ["sarı", "yellow"], ["yeşil", "green"], ["mavi", "blue"], ["siyah", "black"], ["beyaz", "white"], ["sararmış", "yellowed"], ["solgun|soluk|solmuş", "faded"], ["eski|antika", "old"], ["yırtık", "torn"], ["paslı", "rusty"], ["kırık", "broken"], ["küçük|minik", "small"], ["büyük|kocaman|dev", "large"], ["ahşap|tahta", "wooden"], ["altın", "gold"], ["gümüş", "silver"], ["deri", "leather"]];
const SIFATLAR = "(?:[\\p{L}]+,?\\s+(?:ve\\s+)?){0,4}", ELDE_ONU = tembel(() => new RegExp(`(?<!\\p{L})(\\p{L}+\\s+)?(?:elindeki|ellerindeki|avucundaki|elinde(?:\\s+(?:tuttuğu|taşıdığı))?|cebinden\\s+çıkardığı)\\s+(${SIFATLAR})$`, "u")), BOYUNDA_ONU = tembel(() => new RegExp(`(?<!\\p{L})(?:boynundaki|boynunda(?:\\s+asılı)?)\\s+(${SIFATLAR})$`, "u"));
const FARK_ARDI = K.u`^(?:l[ae]r)?[ıiuünsy]{0,3}\s+(?:(?:karesini|parçasını|ucunu)\s+)?(?:\p{L}+\s+)?(?:fark\s+e[dt]|görün(?:ür|üyor|mekte)|gör(?:ür|üyor|erek|üp)(?!\p{L})|bul(?:ur|uyor|up|arak)(?!\p{L}))`, ONUNDEKI = K.u`(?<!\p{L})(?:altında(?:ki)?|arasında(?:ki)?|arasından|arasındaki|içinden|yerde(?:ki)?|kenarda(?:ki)?|kenarındaki|üstünde(?:ki)?|dibinde(?:ki)?)\s+(?:\p{L}+,?\s+){0,4}$`;
const OYUNCAK_ADI = [["(?:oyuncak|bez)\\s+bebe[kğ]", "doll"], ["oyuncak\\s+ayı", "teddy bear"], ["oyuncak\\s+tren", "toy train"], ["oyuncak\\s+araba", "toy car"], ["oyuncak\\s+at(?!\\p{L}{3})", "toy horse"], ["oyuncak\\s+(?:gemi|tekne)", "toy boat"], ["oyuncak\\s+uça[kğ]", "toy plane"], ["oyuncak\\s+tavşan", "toy rabbit"]], TASMALI = K.i`\bthe\s+(?:[\w-]+\s+)?(dog|cat|wolf|puppy|kitten|horse|donkey|goat|lamb)\b`;
// "Cüzdanın içindeki siyah beyaz çocukluk fotoğrafına bakar", "öndeki adamın cebinden cüzdanı çeker" (275. deneme), "yanındaki eski fotoğrafa bakar" (234): bakılan fotoğraf, çekilen cüzdan karede yoktu.
const BAKTIGI = K.u`^(?:l[ae]r)?[ıiuünsy]{0,3}[ae]\s+(?:\p{L}+\s+){0,2}?(?:bak(?:ar|ıyor|ıp|arak|akal)|dal(?:ar|ıp)(?!\p{L}))`, KAP_ICINDE = tembel(() => new RegExp(`(?<!\\p{L})içindeki\\s+(${SIFATLAR})$`, "u")), YANINDAKI_ESYA = tembel(() => new RegExp(`(?<!\\p{L})(?:yanındaki|yanında\\s+duran|önündeki)\\s+(${SIFATLAR})$`, "u"));
const ESYA_KABI = K.i`\b(wallet|purse|box|chest|envelope|book|locket|drawer|suitcase|bag|tin|album|case)\b`, CEPTEN = tembel(() => new RegExp(`(?<!\\p{L})(?:cebinden|çantasından|ceketinden)\\s+(${SIFATLAR})$`, "u")), CEPTEN_CEKER = K.u`^\p{L}{0,4}\s+(?:\p{L}+\s+)?(?:çek(?:er|ip|iyor)|çal(?:ar|ıp|ıyor)|çıkar(?:ır|ıp|ıyor|arak)|al(?:ır|ıp|ıyor))(?!\p{L})`, CEP_ADI = K.i`\b(pocket|bag|coat|jacket)\b`;
const ALETIYLE = K.u`^(?:\p{L}{0,3}yl[ae]|l[ae]r?|[ae])(?!\p{L})`, YURURKEN = { cane: "leans on", umbrella: "holds up", lantern: "holds up", suitcase: "carries", bag: "carries", rifle: "carries" }, YURUR_TR = K.u`(?<!\p{L})(?:yürü|ilerle|çık(?:ar|ıyor)|in(?:er|iyor)|gel(?:ir|iyor)|git|gid|yaklaş|dur|bekle|dolaş|geç|gir)`, IYELIK_EKI = K.u`(?:n?[ıiuü]n|[ıiuü]n[ıiuü]n)\s+$`;
// "Belindeki köpek tasmasını sıkıca tutar" (245. deneme), "cebinden eski bir köpek oyuncağı sarkıyor" (52): finali açıklayan ipucu ilk karede yoktu.
const BELDEKI = tembel(() => new RegExp(`(?<!\\p{L})(?:belindeki|kemerindeki|beline\\s+(?:asılı|bağlı))\\s+(${SIFATLAR})$`, "u")), BELDE_TUTAR = K.u`^(?:l[ae]r)?[ıiuünsy]{0,4}\s+(?:\p{L}+\s+)?(?:tut|kavr|yokl|sık)\p{L}*`, CEPTEN_SARKAR = K.u`^\p{L}{0,4}\s+(?:\p{L}+\s+)?sark\p{L}*`;
const ELI_DOLU = K.i`\b(?:both|two)\s+(?:of\s+(?:his|her|their)\s+)?(?:hands|arms|palms|fists)\b|\b(?:his|her|their)\s+(?:hands|arms|fists|fingers)\b|\b(?:climb|crawl|swim|row|driv|steer|dig|embrac|hug)\w*\b`;
// "Ceketin yırtık kısmından parlayan altın saat güneş ışığını yansıtır" (294. deneme): finali açan ipucu o karede yoktu.
const GIYSIDEN = tembel(() => new RegExp(`(?<!\\p{L})(ceket|palto|pelerin|gömle[kğ]|hırka|yele[kğ]|önlü[kğ]|cübbe|kaftan|şal)\\p{L}*\\s+(?:\\p{L}+\\s+){0,2}?(yırtığ?\\p{L}*|yırtık\\s+\\p{L}+|altın|iç|ara)(?:n?dan|nden|den|ından|inden|sından|sinden)\\s+(?:bir\\s+(?:an|anlığına)\\s+)?(?:parlayan|görünen|ışıldayan|parıldayan)\\s+(${SIFATLAR})$`, "u"));
const GIYSI_INGILIZCE = [[/^ceket/, "jacket"], [/^palto/, "coat"], [/^pelerin/, "cloak"], [/^gömle/, "shirt"], [/^hırka/, "cardigan"], [/^yele/, "vest"], [/^önlü/, "apron"], [/^cübbe/, "robe"], [/^kaftan/, "kaftan"], [/^şal/, "shawl"]];
// "Boynundaki kolyeyi çıkarıp kıza verir": o karede kolye boynunda değil elindedir.
const BOYUNDAN_CIKAN = K.u`(?<!\p{L})(?:çıkar|ver|kopar|kop(?:ar|up|an)|uzat|al(?:ıp|ır|arak|ıyor)|çöz|sök|hediye|bırak|düş|fırlat|at(?:ar|ıp|ıyor)|sat(?:ar|ıp)|koy|tak(?:ar|ıp|ıyor)|geçir|çek(?:er|ip|iyor)|kaybet|çal(?:an|ar|ıp)|ara(?:r|yan))\p{L}*`;
// "Çantasına sıkıca sarılmış halde derin bir uykudadır" (307. deneme): filmin başlığı olan çanta ilk karede yoktu. "Battaniyeye sarılmış" kucaklamak değildir.
const SARILAN_ESYA = K.u`^(?:\s+(?:ayı|bebe[kğ]|tavşan))?(?:l[ae]r)?[ıiuüsyn]{0,4}[ae]\s+(?:\p{L}+\s+)?sarıl(?:mış|arak|ıp|ır|ıyor|an|ı(?!\p{L}))(?!\p{L}*\s+(?:duran\s+)?(?:oyuncak|eski|küçük|bir))`, KUCAK_ESYASI = K.duz`^(?:bag|suitcase|box|book|toy|album)$`;
// "Kutuyu açtığında içindeki gümüş kolyeye sıkıca sarılır" (313. deneme): son söz kolyeyi açıklıyordu, son karede yalnız mühürlü kutu vardı.
const KAPTAKI_KUCUK = K.duz`^(?:necklace|pendant|medal|key|ring|letter|photograph|pocket watch|watch|note|coin|locket|whistle|compass|feather|ribbon|bracelet|earring|button|bead|badge|tag|map)$`, ASILI_ESYA = K.duz`^(?:necklace|bracelet|pendant|medal|locket|whistle|pocket watch|ribbon)$`, KAPTAN_ALIR = K.u`^\p{L}{0,4}\s+(?:\p{L}+\s+){0,2}?(?:çıkar(?:ır|ıp|ıyor|arak)|al(?:ır|ıp|ıyor)|tut(?:ar|up|uyor)|kavra(?:r|yıp)|kaldır(?:ır|ıp|ıyor)|göster(?:ir|ip|iyor)|öp(?:er|üp|üyor))(?!\p{L})`;
export const olayinEsyasi = (p) => !dolu(p) ? p : her(p, (m, i, x) => {
  const olay = String(x?.olay || ""), k = olay.toLocaleLowerCase("tr"), c = cumleler(m), isi = c.filter((z) => !KAMERALI.test(z)).join(" "), ozne = (c[0] || "").match(/^(?:[A-Z][\w-]+,\s+)?(He|She|They|Two)\b(\s+and\b)?/);
  if (k.length !== olay.length || !ozne || ORADA_YOK.test(k)) return m;
  for (const [tr, en, ad] of IPUCU_ESYASI) {
    const y = k.match(tr);
    if (!y || en.test(m) || /s$/.test(ad) && ad !== "compass" || /^\p{L}*\s+(?:gibi|kadar|değil|misali|şeklinde)/u.test(k.slice(y.index + y[0].length))) continue;
    const once = k.slice(0, y.index), sonra = k.slice(y.index + y[0].length), elde = once.match(ELDE_ONU), cok = ozne[1] === "They" || ozne[1] === "Two" || Boolean(ozne[2]), o = ozne[1] === "She" ? "She" : "He", onun = o === "She" ? "her" : "his", onu = o === "She" ? "her" : "him";
    const sifat = ESYA_SIFATI.filter(([t]) => new RegExp(`(?<!\\p{L})(?:${t})(?!\\p{L})`, "u").test(once.match(new RegExp(`${SIFATLAR}$`, "u"))?.[0] || "")).map(([, e]) => e).slice(0, 2).join(" ").replace(/^(?:black white|white black)$/, "black-and-white");
    const cins = ad === "photograph" && /(?<!\p{L})çocukluk\s+$/u.test(once) ? `childhood photograph of a small ${o === "She" ? "girl" : "boy"}` : ad === "toy" ? OYUNCAK_ADI.find(([t]) => new RegExp(`^(?:${t})`, "u").test(k.slice(y.index)))?.[1] || ad : ad === "cane" ? "wooden cane" : ad === "lantern" && /(?<!\p{L})(?:el|cep)\s+$/u.test(once) ? "flashlight" : ad === "rifle" ? "hunting rifle" : ad;
    const kendi = String(p.nesne?.ad || "").trim(), sade = `${sifat ? `${sifat} ` : ""}${cins}`, bir = en.test(kendi) && !/s$/.test(kendi) ? `the ${kendi.replace(/^(?:the|an?)\s+/i, "")}` : `${/^[aeiou]/.test(sade) ? "an" : "a"} ${sade}`;
    const tekEl = /\bone\s+(?:hand|arm)\b|\b(?:his|her)\s+(?:left|right|other)\s+(?:hand|arm)\b/i.test(isi);
    let cumle = "";
    if ((elde && !IYELIK_EKI.test(elde[1] || "")) && !ELI_DOLU.test(isi) && !(cok && tekEl)) cumle = cok ? `Each of them holds ${bir.replace(/^the\s+/, "a ")} low in one hand.` : `${o} holds ${bir} in ${tekEl ? `${onun} other hand` : "one hand"}.`;
    else if (BOYUNDA_ONU.test(once) && !/^\p{L}*\s+(?:olan|bulunan|taşıyan)/u.test(sonra) && !BOYUNDAN_CIKAN.test(sonra) && !cok && ad !== "scarf" && ad !== "leather collar") cumle = `${buyuk(bir)} hangs ${ad === "necklace" ? "around" : "on a cord from"} ${onun} neck.`;
    else if (ad === "leather collar" && BOYUNDA_ONU.test(once) && !BOYUNDAN_CIKAN.test(sonra) && m.match(TASMALI)) cumle = `${buyuk(bir)} sits around the ${m.match(TASMALI)[1].toLowerCase()}'s neck.`;
    else if (YURURKEN[ad] && ALETIYLE.test(sonra) && !cok && !ELI_DOLU.test(isi) && !tekEl) cumle = ad === "bag" && /(?<!\p{L})omz\p{L}+\s+$/u.test(once) ? `${buyuk(bir)} hangs from ${onun} shoulder.` : `${o} ${ad === "cane" && !YURUR_TR.test(k) ? "holds" : YURURKEN[ad]} ${bir} ${ad === "cane" ? "with one hand" : "in one hand"}.`;
    else if (BAKTIGI.test(sonra) && KAP_ICINDE.test(once) && ESYA_KABI.test(isi)) cumle = `${buyuk(bir)} is in plain sight inside the open ${isi.match(ESYA_KABI)[1].toLowerCase()}.`;
    else if (KAPTAKI_KUCUK.test(ad) && KAP_ICINDE.test(once) && ESYA_KABI.test(isi) && !cok && /(?<!\p{L})aç(?:ar|ıp|ıyor|ınca|tığında|arak)(?!\p{L})/u.test(k) && (SARILAN_ESYA.test(sonra) || KAPTAN_ALIR.test(sonra))) cumle = `The ${isi.match(ESYA_KABI)[1].toLowerCase()} is open now, and ${bir} ${ASILI_ESYA.test(ad) ? "hangs" : "comes"} out of it between ${onun} fingers.`;
    else if (BAKTIGI.test(sonra) && YANINDAKI_ESYA.test(once)) cumle = `${buyuk(bir)} lies in plain sight right beside ${cok ? "them" : onu}.`;
    else if (CEPTEN.test(once) && CEPTEN_CEKER.test(sonra) && !cok && CEP_ADI.test(isi) && !/\b(?:both|two)\s+hands\b/i.test(isi)) cumle = `${buyuk(bir)} slides out of the ${isi.match(CEP_ADI)[1].toLowerCase()} between ${onun} fingers.`;
    else if (BELDEKI.test(once) && BELDE_TUTAR.test(sonra) && !cok && !tekEl && !ELI_DOLU.test(isi)) cumle = `${o} keeps one hand on ${bir} hanging at ${onun} waist.`;
    else if (!cok && GIYSIDEN.test(once)) { const g = once.match(GIYSIDEN), giysi = GIYSI_INGILIZCE.find(([t]) => t.test(g[1]))[1]; cumle = `${buyuk(/^yırt/.test(g[2]) ? bir.replace(/^an?\s+torn\s+/, "a ") : bir)} glints ${/^yırt/.test(g[2]) ? `through the tear in ${onun} ${giysi}` : `from under ${onun} ${giysi}`}.`; }
    else if (KUCAK_ESYASI.test(ad) && SARILAN_ESYA.test(sonra) && !cok && !tekEl && !ELI_DOLU.test(isi)) cumle = `${o} hugs ${bir.replace(/^a bag$/, "a canvas bag")} against ${onun} chest with both arms.`;
    else if (CEPTEN.test(once) && CEPTEN_SARKAR.test(sonra)) cumle = `${buyuk(bir)} hangs halfway out of ${onun} pocket.`;
    else if (FARK_ARDI.test(sonra) && (ONUNDEKI.test(once) || !/(?<!\p{L})(?:uzakta|ufukta|karşıda)/u.test(once))) cumle = `${buyuk(bir)} is in plain sight right in front of ${cok ? "them" : onu}.`;
    if (cumle) return [c[0], cumle, ...c.slice(1)].join(" ");
  }
  return m;
});
// "Madenci baba baretinin lambası yanarken elini gün ışığına siper eder" (311. deneme): kahramanın tarifinde baret yoktu, madenci kuyuda başı açık çizilirdi. 31. denemede motokurye köprüden kasksız atlıyordu.
// Baş koruyan işte, işin yerinde, başlık tarife girer; yüz açık kalır. Evinde duran işçiye ve başlığını çıkarana dokunulmaz.
const AILESI = "(?!\\s+(?:(?:baba|koca|dede|amca|dayı|abi|abla|karı|anne)s[ıi]|(?:oğl|eş|kardeş|ağabey|kız)[ıiu]))";
const BASLIKLI_IS = birKez(() => [
  [new RegExp(`(?<!\\p{L})maden(?:ci(?:ler)?${AILESI}(?![\\p{L}])|\\s+(?:işçisi|ustası|mühendisi)(?!\\p{L})|den\\s+çıkan|de\\s+(?:çalışan|mahsur|kalan))`, "u"), K.i`\b(?:(?:mines?|mining)(?!\s+(?:town|village|famil|communit|colony|museum|country))|mineshaft|shaft|tunnel|pit|quarry|coal\s+(?:mines?|seams?|face|dust|walls?|carts?|wagons?|tunnels?|gallery))\b`, "a scuffed yellow miner's hard hat with a small round lamp on its front"],
  [new RegExp(`(?<!\\p{L})(?:inşaat\\s+(?:işçisi|ustası|mühendisi)|inşaatçı)(?!\\p{L})`, "u"), K.i`\b(?:construction|building\s+site|scaffold\w*|crane|girders?|unfinished\s+building)\b`, "a scuffed yellow hard hat"],
  [new RegExp(`(?<!\\p{L})itfaiyeci(?:ler)?${AILESI}(?!\\p{L})`, "u"), K.i`\b(?:fire(?!\s+(?:station|escape|extinguisher|department|pit))|flames?|burning|smoke|blaze)\b`, "a dark yellow firefighter helmet with the visor up"],
]);
// Emekli itfaiyeci, yatağındaki madenci, takım elbiseli ya da sofradaki işçi işinin başında değildir; sobanın ateşi de yangın sayılmaz.
const ESKI_ISI = K.u`(?<!\p{L})(?:emekli(?:ye\s+ayrıl\p{L}*|\s+ol(?:an|muş))?|eski)\s+(?:bir\s+)?(?:maden(?:ci|\s+(?:işçi|usta|mühendis))|itfaiyeci|inşaat)`, EVDE_GIYER = K.i`\b(?:pajamas|pyjamas|night(?:gown|shirt)|(?:bath|dressing\s+)?(?:robe|gown)|cardigan|apron|slippers|tuxedo|(?:business|dress|dark|black|gr[ae]y|navy|blue|brown|three-piece|pinstriped?|formal|wedding|tailored|charcoal|wool)\s+suit)\b`;
const EV_ICI = K.i`\b(?:kitchen|bedroom|(?:living|dining|waiting|hospital)\s+room|hospital|caf[eé]|classroom|courtroom|restaurant|tea\s?house|(?:inside|interior\s+of)\s+(?:an?|the)\s+(?:[\w-]+\s+){0,3}(?:house|home|cottage|cabin|apartment))\b`, INSAAT_YERI = K.i`\b(?:construction|building\s+site|unfinished|scaffold)`, OCAK_ATESI = K.i`\b(?:stove|fireplace|hearth|campfire|bonfire|candles?|oven|grill|barbecue|lantern|brazier)\b`;
const YANGIN_KESIN = K.i`\b(?:burning(?!\s+(?:candle|stove|lamp|lantern|logs?|wood|firewood|coals?|incense|cigarette|low|fireplace|oil|steadily))|blazing|smoke-filled|on\s+fire|thick\s+(?:[\w-]+\s+)?smoke|smoke\s+(?:fills|pours|billows|rolls)|flames\s+(?:climb|engulf|pour|lick|burst|spread|roar|leap|rush|block)|fire\s+(?:spreads|rages|roars|climbs|hose|engine|truck|glows\s+behind)|catch(?:es)?\s+fire|engulfed|ablaze|wildfire)\b`;
const isininBasinda = (sira, dunya, metin) => sira === 2 ? !(OCAK_ATESI.test(metin) || EV_ICI.test(dunya)) || YANGIN_KESIN.test(metin) : !EV_ICI.test(dunya) || (sira === 1 && INSAAT_YERI.test(dunya));
const BASLIGI_VAR = K.i`\b(?:helmet|hard\s*hat|headlamp|hat|cap|hood|headscarf|bare-?headed|turban)\b`, BASLIGI_CIKAR = K.u`(?<!\p{L})(?:baret|kas[kğ]|başlı[kğ])\p{L}*\s+(?:\p{L}+\s+){0,3}?(?:çıkar|indir|uzat|ver(?:ir|ip|iyor)|bırak|tak(?:ar|ıp|ıyor)|düş|koy|fırlat|at(?:ar|ıp|ıyor)|geçir)`;
const MOTORA_BINEN = K.i`^(?:He|She)\b[^.!?]*\b(?:rides?|riding|drives?|driving|speeds?|leaps?|jumps?|races?|steers?|sits\s+(?:on|astride))\b[^.!?]*\b(?:motor(?:cycle|bike)|moped|motor\s+scooter)\b`, SAVRULAN_SAC = K.gi`,\s*(?:and\s+)?(?:(?:her|his)\s+)?(?:[\w-]+\s+){0,2}hair\s+(?:whipping|flying|streaming|blowing|billowing)[^,.;]*`, CANSIZ_MOTOR = K.i`\b(?:toy|model|parked|broken|painted|miniature)\s+(?:[\w-]+\s+)?motor`;
export const isBasligi = (p, konu = "") => {
  if (!dolu(p) || typeof p.karakter !== "string" || BASLIGI_VAR.test(p.karakter) || /\b(?:boy|girl|child|toddler|fur|feathers|paws)\b/i.test(p.karakter)) return p;
  const kim = `${konu} | ${p.kurgu?.kahraman || ""}`.toLocaleLowerCase("tr"), olay = p.sahneler.map((x) => String(x?.olay || "")).join(" | ").toLocaleLowerCase("tr"), m = p.sahneler.map((x) => String(x?.prompt || ""));
  const metin = `${p.dunya || ""} ${m.join(" ")}`, is = !ESKI_ISI.test(kim) && !EVDE_GIYER.test(p.karakter) && BASLIKLI_IS().find(([t, yer], i) => t.test(kim) && yer.test(metin) && isininBasinda(i, p.dunya || "", metin));
  if (is && !BASLIGI_CIKAR.test(olay) && /\b(?:wearing|wears)\s+/i.test(p.karakter)) return { ...p, karakter: p.karakter.replace(/\b(wearing|wears)\s+/i, `$1 ${is[2]}, `) };
  return her(p, (x) => {
    const c = cumleler(x), i = c.findIndex((z) => MOTORA_BINEN.test(z) && !CANSIZ_MOTOR.test(z));
    return i < 0 || /\bhelmet\b/i.test(x) ? x : [...c.slice(0, i + 1), `${c[i].match(/^He|^She/)[0]} wears a plain black open-face helmet, eyes and mouth visible.`, ...c.slice(i + 1).map((z) => z.replace(SAVRULAN_SAC, ""))].join(" ");
  });
};
// "Boynundaki gümüş madalyayı eliyle sıkıca tutar" (308. deneme): filmin sonunu açıklayan madalya ilk karede yoktu, ikincide boynunda beliriyordu. Kahramanın kendi takısı baştan boynundadır; sonradan fark edilen ya da takılan değildir.
const TAKI_ADI = [["madalya", "medal"], ["kolye", "necklace|pendant|locket"], ["düdü[kğ]", "whistle"], ["muska|tılsım", "amulet|talisman"], ["madalyon", "locket|medallion"], ["anahtar", "key"], ["pusula", "compass"]];
const TAKI_GELIR = K.u`(?<!\p{L})(?:tak(?:ar|ıp|ıyor|arak)(?!\p{L})|geçir(?:ir|ip|iyor)|hediye|fark\s+e[dt]|bul(?:ur|up|uyor)(?!\p{L})|uzat|ver(?:ir|ip|iyor)(?!\p{L}))`, TUTAR_OKSAR = K.u`^\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:tut|okşa|sık|kavra|öp|dokun|yokla|bak(?:ar|ıp|arak|ıyor)(?!\p{L}))`;
export const takisiBastan = (p) => {
  const ad = String(p?.nesne?.ad || "").trim(), cift = dolu(p) && TAKI_ADI.find(([, en]) => new RegExp(`\\b(?:${en})$`, "i").test(ad));
  if (!cift) return p;
  const olay = (x) => String(x?.olay || "").toLocaleLowerCase("tr"), k = p.sahneler.findIndex((x) => { const o = olay(x), y = o.match(new RegExp(`(?<!\\p{L})boynundaki\\s+(?:\\p{L}+\\s+){0,3}?(?:${cift[0]})`, "u")); return y && TUTAR_OKSAR.test(o.slice(y.index + y[0].length)); });
  if (k < 1 || p.sahneler.slice(0, k + 1).some((x) => TAKI_GELIR.test(olay(x)))) return p;
  const son = new RegExp(`\\b(?:${cift[1]})\\b`, "i");
  return her(p, (m, i) => {
    const c = cumleler(m), o = (c[0] || "").match(/^(?:[A-Z][\w-]+,\s+)?(He|She)\b/)?.[1];
    return i >= k || !o || son.test(m) ? m : [c[0], `The ${ad.replace(/^(?:the|an?|his|her)\s+/i, "")} hangs around ${o === "She" ? "her" : "his"} neck.`, ...c.slice(1)].join(" ");
  });
};
// "Hemen belindeki gümüş zinciri kontrol edip" (313. deneme): ilk söz zinciri anıyordu, zincir ilk karede yoktu. Belinde taşıdığı şey filmin başından beri belindedir.
const BELINDE_TR = K.u`(?<!\p{L})(?:belindeki|kemerindeki)\s`, BELINDE_INGILIZCE = K.i`\b(?:the|his|her|an?)\s+((?:[\w-]+\s+){0,2}(?:chain|keys?|whistle|lantern|pouch|knife|sword|dagger|compass|canteen|flask|radio|medal|pocket\s+watch))\s+(?:hanging\s+)?(?:on|around|at|from)\s+(?:his|her)\s+(?:waist|belt|hip)\b`;
export const beldekiBastan = (p) => {
  const k = dolu(p) ? p.sahneler.findIndex((x) => BELINDE_TR.test(String(x?.olay || "").toLocaleLowerCase("tr"))) : -1, ad = k > 0 && String(p.sahneler[k].prompt || "").match(BELINDE_INGILIZCE)?.[1].toLowerCase();
  if (!ad || p.sahneler.slice(0, k + 1).some((x) => TAKI_GELIR.test(String(x?.olay || "").toLocaleLowerCase("tr")))) return p;
  const son = new RegExp(`\\b${ad.split(/\s+/).pop()}\\b`, "i");
  return son.test(String(p.karakter || "")) ? p : her(p, (m, i) => {
    const c = cumleler(m), o = (c[0] || "").match(/^(?:[A-Z][\w-]+,\s+)?(He|She)\b/)?.[1], cogul = /keys$/.test(ad);
    return i >= k || !o || son.test(m) ? m : [c[0], `${cogul ? "The" : /^[aeiou]/.test(ad) ? "An" : "A"} ${ad} ${cogul ? "hang" : "hangs"} at ${o === "She" ? "her" : "his"} waist.`, ...c.slice(1)].join(" ");
  });
};
// "Eski önlüğünün cebindeki altın mühür parıldarken" (315. deneme): mühür ilk karede hiç yoktu, mekân tarifinde ise "lies on the left" diye yerde duruyordu. Cepteki eşya cepte görünür, mekânda ikinci kez durmaz.
const CEBINDE_TR = K.u`(?<!\p{L})cebinde(?:ki)?(?!\p{L})`, CEP_GIYSISI = K.i`\b(?:his|her)\s+(?:[\w-]+\s+){0,3}?(apron|coat|jacket|shirt|vest|waistcoat|overalls|trouser)(?:['’]s)?\s+(?:[\w-]+\s+)?pocket\b`;
export const cebindenBastan = (p) => {
  const ad = String(p?.nesne?.ad || "").trim().replace(/^(?:the|an?|his|her)\s+/i, ""), sonu = ad.split(/\s+/).at(-1).replace(/[^\w-]/g, "");
  if (!dolu(p) || !sonu || !p.sahneler.slice(0, 2).some((x) => CEBINDE_TR.test(String(x?.olay || "").toLocaleLowerCase("tr")))) return p;
  const son = new RegExp(`\\b${sonu}\\b`, "i"), hepsi = [p.nesne.tarif, ...p.sahneler.flatMap((x) => [x?.prompt, x?.ara])].map((x) => String(x || ""));
  // Cepte olan başka bir şeyse dokunulmaz: eşyanın cepte durduğu aynı cümlede yazılı olmalıdır.
  if (!/\bpocket\b/i.test(hepsi[0]) && !hepsi.slice(1).some((m) => cumleler(m).some((c) => son.test(c) && /\bpocket\b/i.test(c)))) return p;
  const giysi = hepsi.join(" ").match(CEP_GIYSISI)?.[1].toLowerCase(), dunya = String(p.dunya || ""), kalan = cumleler(dunya).flatMap((c) => { const v = c.split(/,\s+(?=the\b)/i), k = v.filter((z) => !(son.test(z) && /^(?:the|an?)\s+(?:[\w-]+\s+){0,4}?[\w-]+\s+(?:lies|sits|rests|stands|hangs)\b/i.test(z))); return k.length === v.length ? [c] : k.length ? [`${buyuk(k.join(", ")).replace(/[.\s]*$/, "")}.`] : []; }).join(" ");
  const y = her(p, (m, i, x) => {
    const c = cumleler(m), o = (c[0] || "").match(/^(?:[A-Z][\w-]+,\s+)?(He|She)\b/)?.[1];
    return !o || son.test(m) || !CEBINDE_TR.test(String(x?.olay || "").toLocaleLowerCase("tr")) ? m : [c[0], `The top edge of the ${ad} shows above ${o === "She" ? "her" : "his"} ${giysi ? `${giysi} ` : ""}pocket.`, ...c.slice(1)].join(" ");
  });
  return kalan && kalan !== dunya ? { ...y, dunya: kalan } : y;
};
// "Soaked and breathing heavily, she pushes the heavy boat" (226. deneme): atölyeden yeni çıkan kadın daha suya girmemişti. Yağmur, dalga, ter ya da su yoksa kimse ıslak başlamaz.
const ISLAK_BASI = K.duz`^(?:Soaked|Drenched|Dripping(?:\s+wet)?)(?:\s+to\s+the\s+\w+)?(?:\s+and\s+([\w-]+(?:\s+[\w-]+){0,2}?))?,\s+(?=(?:he|she|they|the)\b)`, ISLATAN = K.u`(?<!\p{L})(?:yağmur|sırılsıklam|ıslak|ıslan|dalga|deniz|okyanus|ırma[kğ]|neh[ir]|dere(?!ce)|sel(?!am|vi)|fırtına|su(?!ç|s|r|n)|yüz(?:er|erek|en|üyor|üp|meye)(?!\p{L})|boğul|dal(?:ar|ıp|arak|ıyor)(?!\p{L})|kar(?!\p{L})|karda|karın|tipi|buz|ter(?!z|s|k|a)|şelale|kuyu(?!m)|havuz|hamam|kova|hortum|itfaiye|musluk|küvet|duş(?!m)|banyo|yıka(?!n?cı)|dökül|göl(?:den|e\s+(?:düş|atla|gir|dal|kadar|yuvarlan)|ün\s+(?:içinde|dibinde|ortasında)|de(?!\p{L}))|sis|yaş(?:lar|ı)?(?!\p{L}))`, ISLATAN_IS = K.i`\b(?:rain\w*|waves?|spray|surf|swim\w*|wad(?:es|ing)|\w+-deep|storm\w*|flood\w*|snow\w*|sweat\w*|splash\w*|waterfall|downpour|hose|sprinkler\w*|leak\w*|current)\b`;
const SEMSIYESI_ELINDE = K.u`^(?!.*(?<!\p{L})(?:ıslan|ıslak|sırılsıklam|şemsiyesiz|şemsiyesi\s+yok)).*(?<!\p{L})şemsiye(?:si|sini|siyle|sinin|sinden|yi|yle)?(?!\p{L})`;
export const yersizIslak = (p, konu = "") => {
  if (!dolu(p)) return p;
  let islandi = ISLATAN_IS.test(String(p.dunya || "")) || ISLATAN.test(String(konu).toLocaleLowerCase("tr"));
  return her(p, (m, i, x) => {
    const c = cumleler(m), b = c[0]?.match(ISLAK_BASI);
    islandi ||= ISLATAN.test(String(x?.olay || "").toLocaleLowerCase("tr")) || ISLATAN_IS.test(`${m} ${x?.yer || ""}`);
    // "Soaked, she walks ... handing him the umbrella" (377. deneme): yağmur yeni başladı, şemsiye hâlâ onun elinde; ıslanması onu verdikten sonradır.
    if (!b || (islandi && !(SEMSIYESI_ELINDE.test(String(x?.olay || "").toLocaleLowerCase("tr")) && /\bumbrella\b/i.test(c[0])))) return m;
    return [b[1] ? `${buyuk(b[1])}, ${c[0].slice(b[0].length)}` : buyuk(c[0].slice(b[0].length)), ...c.slice(1)].join(" ");
  });
};
// "Heavy rain falls ... handing him the umbrella with both hands" (377. deneme): şemsiyenin açık olduğu yazmıyordu, model onu kapalı baston gibi çiziyor, iki kare sonra açık duruyordu. Yağmurda elde tutulan ya da uzatılan şemsiye açıktır.
const SEMSIYE_TUTAR = K.i`\b(hold(?:s|ing)?|hand(?:s|ing)?|offer(?:s|ing)?|giv(?:es|ing)|carr(?:ies|ying)|rais(?:es|ing)|lift(?:s|ing)?|grip(?:s|ping)?|clutch(?:es|ing)?|extend(?:s|ing)?|stand(?:s|ing)?\s+under|walk(?:s|ing)?\s+under|shar(?:es|ing)|under)\s+((?:(?:him|her|them|it|out|up|the\s+[a-z]+)\s+){0,2}?)(the|an?|his|her|their)\s+((?:(?!(?:open|opened|closed|folded|furled|broken|torn|tiny|toy|paper|cocktail)\b)[\w-]+\s+){0,3}?)umbrella\b(?!\s+(?:handle|stand|fabric|ribs?|canopy|tip|shop|factory))`, SEMSIYE_KAPALI = K.i`\b(?:closed|folded|furled|unopened|broken|inside\s+out|(?:opens?|opening|closes|closing|folds|folding|shakes)\s+(?:(?:the|his|her|an?)\s+)?(?:[\w-]+\s+){0,3}umbrella|stops?\s+raining|no\s+rain)\b`, SEMSIYE_KAPALI_TR = K.u`(?<!\p{L})(?:kapalı|kapat|katla|kırık|kırıl|aç(?:ar|ıyor|ınca|maya|amı|ama|ıl|ıp|tı)|ters\s+dön|rüzgar\p{L}*\s+kap|rüzgâr\p{L}*\s+kap)`;
export const acikSemsiye = (p) => {
  if (!dolu(p) || !/\b(?:rain|raindrops|downpour|drizzle)\b/i.test(String(p.dunya || "")) || SEMSIYE_KAPALI.test(`${p.dunya} ${p.nesne?.tarif || ""}`)) return p;
  let kapali = false; // önceki sahnede kapanan ya da kırılan şemsiye sonra da açık değildir
  return her(p, (m, i, x) => {
    kapali ||= SEMSIYE_KAPALI.test(m) || (/şemsiye/i.test(String(x?.olay || "")) && SEMSIYE_KAPALI_TR.test(String(x?.olay || "").toLocaleLowerCase("tr")));
    return kapali || /\bopen(?:ed)?\s+(?:[\w-]+\s+){0,3}umbrella\b/i.test(m) ? m : m.replace(SEMSIYE_TUTAR, (w, f, kim, a, s) => `${f} ${kim}${/^an?$/i.test(a) ? "an" : a} open ${s}umbrella`);
  });
};
// "her cobalt blue coat now a deep navy" (377. deneme): ıslanan palto başka renge boyanıyor, sonraki karede kadın başka giysiyle çıkıyordu. Islak kumaş kendi renginde kalır, yalnız ağırlaşır.
const RENK_DEGISEN = K.gi`\b((?:his|her|their)\s+(?:[\w-]+\s+){0,3}?(?:coat|jacket|dress|shirt|cloak|sweater|trousers|scarf|cape|robe|skirt))\s+(?:is\s+|has\s+)?(?:now|turned|turning|turns)\s+(?:to\s+)?(?:an?\s+)?(?:(?:deep|dark|darker|almost|nearly)\s+)*(?:navy|black|gr[ae]y|brown|blue|green|red|indigo|charcoal|maroon)\b(?!\s+(?:with|from)\b)`;
export const rengiKalir = (p) => (!dolu(p) ? p : her(p, (m) => (/\b(?:rain|wet|soaked|drenched|water|sweat|storm)\b/i.test(m) ? m.replace(RENK_DEGISEN, "$1 heavy with water") : m)));
// "She pushes the heavy boat ... Both of her arms are wrapped around the wooden hull" (226. deneme): itilen koca kayığa sarılınmaz, avuçlar arkasına dayanır.
const ITILEN_IRI = K.i`\bpush(?:es|ing)\s+(?:the|a|his|her|its|their)\s+(?:[\w-]+\s+){0,5}?(boat|rowboat|canoe|raft|cart|handcart|wagon|car|truck|wardrobe|cabinet|piano|wheelbarrow|sled|sledge|trolley|stroller|boulder|block)\b`, SARILI_KOL = K.i`^Both\s+of\s+(his|her)\s+arms\s+are\s+wrapped(?:\s+\w+ly)?\s+around\s+the\s+(?:[\w-]+\s+){0,2}?(hull|boat|rowboat|canoe|raft|cart|handcart|wagon|car|truck|wardrobe|cabinet|piano|sled|sledge|trolley|stroller|boulder|block|body|frame|stern)\b`;
export const iterkenAvuc = (p) => !dolu(p) ? p : her(p, (m) => {
  const c = cumleler(m), e = (c[0] || "").match(ITILEN_IRI), k = c.findIndex((z) => SARILI_KOL.test(z));
  if (!e || k < 1) return m;
  const y = c[k].match(SARILI_KOL);
  c[k] = c[k].replace(SARILI_KOL, `Both of ${y[1]} palms are pressed flat against the back of the ${e[1]}`);
  return c.join(" ");
});
// Olay "ustanın çekici" diyordu, görüntü yazarı eşyayı "the old wood chisel" yazdı (226. deneme): seyirci seslendirmede çekici duyup keski görür. Hikâyede tek alet anılıyorsa karedeki de odur.
// "kazmaya başlar", "saçını fırçalar", "bıçak gibi keser", "balta girmemiş orman", "makas değiştiren tren" alet anmaz: adın çekim eki aranır, deyim ve benzetme sayılmaz. Kökü başka bir aletle birlikte geçiyorsa hangisi olduğu belli değildir.
const ALET_EKI = "(?:[yn]?[ıiuüae]|[ıiuü]?yl[ae]|l[ae]|s[ıi](?:n[ıiae]|yl[ae]|nd[ae]n?|n[ıi]n)?|n?[ıiuü]n|[ıiuü]n(?:[ıiuüae]|d[ae]n?)|[dt][ae](?:n|ki)?)?(?!\\p{L})(?!\\s+(?:gibi|kadar|misali|girme\\p{L}*|değiştir\\p{L}*|at(?:an|ar|ıyor)|izi|izleri|balığı|sırtı\\p{L}*|dişli|ye(?:r|di|yen)|çek\\p{L}*|başla\\p{L}*|çalış\\p{L}*|devam|uğraş\\p{L}*|koyul\\p{L}*|kalk\\p{L}*|işi\\p{L}*))";
const ALET_ADI = [["çekiç|çekici(?=ni|nin|yle|ne|nden)|çekici(?=\\s*(?:[.,;]|$|\\s(?:bırak|kaldır|indir|al|vur|tut|salla|kavra|uzat|koy|yere|eline|yanına|kayığın)))", "hammer", "hammers?|mallets?|sledgehammers?"], ["keski", "chisel", "(?:wood\\s+|cold\\s+|stone\\s+)?chisels?"], ["testere", "saw", "(?:hand)?saws?"], ["balta", "axe", "axes?|hatchets?"], ["küre[kğ]", "shovel", "shovels?|spades?", "oars?|paddles?"], ["tornavida", "screwdriver", "screwdrivers?"], ["pense|kerpeten", "pliers", "pliers|pincers"], ["makas", "scissors", "scissors|shears"], ["fırça", "brush", "(?:paint)?brush(?:es)?"], ["tırpan", "scythe", "scythes?"], ["ora[kğ]", "sickle", "sickles?"], ["çapa(?!\\p{L}*\\s+(?:zincir|at))", "hoe", "hoes?", "anchors?"], ["tırmı[kğ]", "rake", "rakes?"], ["rende", "hand plane", "(?:hand|wood|jack|smoothing|carpenter's|woodworking)\\s+planes?", "planes?|graters?"], ["bıça[kğ]", "knife", "knife|knives", "blades?|daggers?"], ["kazma", "pickaxe", "pickaxes?", "picks?"]].map(([tr, ad, es, benzer]) => [
  tembel(() => new RegExp(`(?<!\\p{L})(?:${tr})${ALET_EKI}`, "u")), ad, es, benzer ? `${es}|${benzer}` : es, tembel(() => new RegExp(`(?<!\\p{L})(?:${tr})`, "u"))]);
export const aletAdi = (p) => {
  const ad = String(p?.nesne?.ad || "");
  if (!dolu(p) || !ad) return p;
  const tr = [p.kurgu?.ipucu, ...p.sahneler.map((x) => x?.olay)].filter(Boolean).join(" . ").toLocaleLowerCase("tr"), anilan = ALET_ADI.filter(([t]) => t.test(tr)), yazilan = ALET_ADI.find(([, , es]) => new RegExp(`\\b(?:${es})$`, "i").test(ad));
  if (anilan.length !== 1 || ALET_ADI.filter((x) => x[4].test(tr)).length !== 1 || !yazilan || yazilan === anilan[0] || /\b(?:palette|putty|butter|pocket)\s+\w+$/i.test(ad) || /(?<!\p{L})(?:heykel|mermer|yont|oyma)/u.test(tr)) return p; // keskiye çekiçle vuran yontucu, paletinin bıçağını tutan ressam
  const metin = [ad, p.nesne.tarif, ...p.sahneler.map((x) => x?.prompt)].join(" ");
  if (new RegExp(`\\b(?:${anilan[0][3]})\\b`, "i").test(metin)) return p;
  const cevir = (x) => (typeof x === "string" ? x.replace(new RegExp(`\\b(?:${yazilan[2]})\\b`, "gi"), anilan[0][1]) : x);
  return { ...p, nesne: { ...p.nesne, ad: cevir(ad), tarif: cevir(p.nesne.tarif) }, sahneler: p.sahneler.map((x) => ({ ...x, prompt: cevir(x?.prompt), ara: cevir(x?.ara) })) };
};
// "Key object: the long shadow, a dark, elongated silhouette ... man-high" (194. deneme, ayağındaki gölge): elle tutulmayan şey eşya diye tarif edilince karede ikinci bir gövde olur. Gölge, ışık, koku, ses sahnenin cümlesinde kalır.
const TUTULMAZ = K.i`^(?:(?:the|an?|his|her|its|their)\s+)?(?:[\w'’-]+\s+){0,4}?(?:shadows?|silhouettes?|sunlight|moonlight|daylight|sunbeams?|(?:light|sun)\s+beam|smoke|steam|smell|scent|aroma|odou?r|fragrance|sounds?|noise|voices?|echo(?:es)?|silence|melody|lullaby|song|wind|breeze|gust|fog|mist|haze|glow|reflection|warmth|heat|cold|darkness|air|rainbow|dream|memory|secret|wish|promise|idea)(?:\s+(?:of|from|on|in|under|behind)\s.*)?$`, ISIK_ADI = K.i`^(?:(?:the|an?)\s+)?(?:(?:pale|warm|soft|golden|bright|dim|faint|cold|blue|white|distant|mysterious|strange|morning|evening)\s+)*light(?:\s+(?:of|from|on|in|under|behind)\s.*)?$`;
export const elleTutulan = (p) => {
  const ad = typeof p?.nesne?.ad === "string" ? p.nesne.ad.trim() : "";
  return TUTULMAZ.test(ad) || ISIK_ADI.test(ad) ? { ...p, nesne: null } : p;
};
// "Su seviyesi hızla yükselip ayaklarına vururken" denen sahnede kare "Waist-deep in the water ... splashes against his chest" diyordu (203. deneme): suyun boyu olayın dediği yerdedir.
const SUYUN_ADI = K.u`(?<!\p{L})(?:su|suyu|suyun|suda|sular\p{L}*|deniz\p{L}*|dalga\p{L}*|sel|seller\p{L}*|nehir\p{L}*|nehri\p{L}*|dere\p{L}*|ırma[kğ]\p{L}*|göl\p{L}*)(?!\p{L})`;
const AYAKTA_SU = K.u`(?<!\p{L})(?:ayaklarına|ayaklarını|ayağına|ayağını|ayakları|(?:ayak\s+)?bile[kğ](?:lerine|lerini|ine|ini|leri)|paçalarına|paçalarını|çizmelerine|çizmelerini)\s+(?:kadar|vur|değ|ulaş|yala|ıslat|çarp|dol)`, DIZDE_SU = K.u`(?<!\p{L})(?:dizlerine|dizine|diz\s+boyu)\s+(?:kadar|vur|değ|ulaş|ıslat|çarp|gelen|su)`;
const DERIN_SU = K.gi`\b(?:waist|chest|thigh|hip)-deep(?=\s+in\b)`;
export const suyunBoyu = (p) => !dolu(p) ? p : her(p, (m, i, x) => {
  const olay = String(x?.olay || "").toLocaleLowerCase("tr");
  if (!SUYUN_ADI.test(olay) || !m.match(DERIN_SU) || /(?<!\p{L})(?:bel(?:ine|lerine)|göğsüne|göğüslerine|boynuna|boğazına)(?!\p{L})/u.test(olay)) return m;
  const yer = AYAKTA_SU.test(olay) ? ["Ankle", "ankles"] : DIZDE_SU.test(olay) ? ["Knee", "knees"] : null;
  if (!yer) return m;
  return cumleler(m).map((c) => {
    const b = c.match(/^the\s+(?:[\w-]+\s+)?(?:water|sea|river)\s+(?:stays|rises|laps|reaches)\s+(?:around|at|up\s+to|to)?\s*(his|her|its|their)\s+(?:waist|chest|thighs?|hips)\b/i);
    if (b) return `The water reaches only ${b[1].toLowerCase()} ${yer[1]}, both legs are visible above it.`;
    const y = c.replace(DERIN_SU, (z) => (/^[A-Z]/.test(z) ? yer[0] : yer[0].toLowerCase()) + "-deep");
    return /\b(?:water|waves?|sea|river|current)\b/i.test(y) ? y.replace(/\b((?:splash(?:es|ing)?|slaps?|laps?|crash(?:es|ing)?|hits?|pounds?|beats?)\s+(?:hard\s+)?(?:against|at|on|over)\s+(?:his|her|its|their)\s+)(?:waist|chest|shoulders|back)(?:\s+and\s+(?:waist|chest|shoulders|back))?/gi, `$1${yer[1] === "knees" ? "knees" : "shins"}`) : y;
  }).join(" ");
});
// "Waist-deep in the water, it swims upward" (187. deneme): yunusun beli yoktur, suyun içinde yaşayan canlı derinliğiyle değil yüzüşüyle anlatılır.
const SU_CANLISI = K.i`\b(?:dolphin|whale|orca|shark|fish|seal|sea\s+lion|turtle|octopus|squid|manta|ray|penguin|otter|crocodile|alligator|eel|seahorse|salmon|trout|tuna|walrus|jellyfish)\b`;
const BELE_SU = K.i`^(?:it\s+is\s+|(?:the\s+[\w-]+\s+)?is\s+)?(?:waist|chest|thigh|knee|neck|shoulder|half)-deep\s+in\s+(?:the\s+)?(?:[\w-]+\s+){0,3}(?:water|sea|river|lake|ocean|waves|surf|shallows|current)\s*,\s*`, SU_BELDE = K.i`^the\s+[\w-]+(?:\s+[\w-]+)?\s+(?:stays|rises|laps|swirls)\s+(?:around|at|up\s+to|against)\s+(?:its|his|her)\s+(?:waist|chest|thighs?|knees?|hips)\b`;
export const suCanlisi = (p) => {
  const t = turu(p?.karakter);
  if (!dolu(p) || !SU_CANLISI.test(t) || KISI_TURU.test(t)) return p;
  return her(p, (m) => {
    const c = cumleler(m), i = c.findIndex((x) => BELE_SU.test(x));
    // Sudaki, yanındaki insansa sözü olduğu gibi kalır.
    if (i < 0 || !(/^(?:it|he|she)\b/i.test(c[i].replace(BELE_SU, "")) || new RegExp(`^(?:the\\s+)?(?:[\\w-]+\\s+){0,2}?${SU_CANLISI.source}`, "i").test(c[i].replace(BELE_SU, "")))) return m;
    const is = c[i].replace(BELE_SU, "").replace(/^(?:it|he|she)\b/i, `the ${t.match(SU_CANLISI)[0].toLowerCase()}`);
    return c.map((x, k) => (k === i ? (/\b(?:swims?|water|surface|waves?|sea|depths|dives?)\b/i.test(is) ? buyuk(is) : `In the water, ${is}`) : x)).filter((x, k) => k <= i || !SU_BELDE.test(x)).join(" ");
  });
};
// "Yunus kayalıkların arasından ilerlerken, kıyıdaki görevliler onun için koruma belgelerini inceler" (187. deneme): son karede yalnız memur vardı, filmin yunusu hiç görünmedi.
// Olay kahraman hayvanı söylüyor ama sahne yanındaki insanla başlayıp hayvanı hiç anmıyorsa, hayvan olayın dediği hâlde kareye girer.
const KISI_TURU = K.i`\b(?:man|woman|boy|girl|lady|child|person|robot)\b`, UCAN_TUR = K.i`\b(?:owl|falcon|eagle|pigeon|parrot|stork|bird|crow|gull)\b`;
export const hayvanKahraman = (p) => {
  const t = turu(p?.karakter);
  if (!dolu(p) || KISI_TURU.test(t) || /^two\s/i.test(t)) return p;
  const bul = [...HAYVAN_TARIFI, ...KOSANLAR].find(([, , es]) => new RegExp(`\\b(?:${es})$`, "i").test(t.replace(/[\s,.;]+$/, "").split(",").at(-1)) || new RegExp(`\\b(?:${es})\\b`, "i").test(t));
  if (!bul) return p;
  const [tr, ad, es] = bul, adlar = [p.ikinci, p.ucuncu].filter((y) => y?.ad);
  return her(p, (m, i, x) => {
    const k = String(x?.olay || "").toLocaleLowerCase("tr"), y = k.match(new RegExp(`(?<!\\p{L})(?:yavru\\s+)?(?:${tr})${HAYVAN_EKI}`, "u")), c = cumleler(m);
    if (!y || new RegExp(`\\b(?:${es}|animal|creature)s?\\b`, "i").test(m) || HAYVANIN_SEYI.test(k.slice(y.index + y[0].length)) || hayvanDegil(k.slice(0, y.index), k.slice(y.index))) return m;
    const kim = adlar.find((z) => (c[0] || "").toLowerCase().startsWith(z.ad.trim().toLowerCase()) && !new RegExp(`\\b(?:${es})\\b`, "i").test(z.ad)), kalan = k.slice(y.index);
    // Hayvanın kendi adı ya da "it" geçiyorsa sahnededir; aranan, uzakta kalan hayvan kareye konmaz.
    if (!kim || /\b(?:it|its)\s+(?:head|body|tail|back|fin|paws?|wings?|eyes|coat|fur)\b|(?:^|[.!?]\s+)It\b/.test(m) || /(?<!\p{L})(?:ara(?:r|yan|yarak|rken)|kayıp|kaybol|yokluğ|özle|hatırla|düşün|mezar|ölen|uzaktaki|gelmeyen|beklenen)/u.test(k)) return m;
    const o = /\b(?:woman|girl|lady)\b/i.test(`${kim.ad} ${turu(kim.tarif)}`) ? "her" : /\bher\b/i.test(m) && !/\bhis\b/i.test(m) ? "her" : "him";
    const ozel = hayvaninHali(k, ad, o);
    const hal = ozel ? `${ozel}, its whole body in the frame` : SU_CANLISI.test(ad) && /(?<!\p{L})(?:yüz|ilerle|su|deniz|dalga|kıyı|kayalık|gemi|liman|akvaryum|havuz|sıçra|dal)/u.test(k) ? `swims past in the water right behind ${o}, its head and back clear above the surface` :
      UCAN_TUR.test(ad) && /(?<!\p{L})(?:uç|süzül|havalan|kanat)/u.test(kalan) ? `flies low just above ${o}, its whole body in the frame` : /(?<!\p{L})(?:uyu|uyku)/u.test(kalan) ? `lies asleep right beside ${o}, its whole body in the frame` :
        /(?<!\p{L})otur/u.test(kalan) ? `sits right beside ${o}, its whole body in the frame` : /(?<!\p{L})(?:koş|kaç|atla)/u.test(kalan) ? `runs right in front of ${o}, its whole body in the frame` : `stands right beside ${o}, its whole body in the frame`;
    const j = c.findIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z)), kadraj = `Medium wide shot, eye-level, gentle push-in, ${o} and the ${ad} ${/^swims/.test(hal) ? "both clearly in the frame" : "both whole in the frame"}.`;
    if (j > 0) c[j] = kadraj;
    return [c[0], `The ${ad} ${hal}.`, ...c.slice(1)].join(" ");
  });
};
// "Babun Jack, James Wide'ın yanında raylı arabayı iterek ilerler" (188. deneme): karede yalnız babun vardı, yanında yürüdüğü adam yoktu. Hayvan birinin yanındaysa o kişi de karededir.
const KISININ_YANINDA = K.u`(?:\p{Lu}\p{L}+['’](?:n?[ıiuü]n)|(?<!\p{L})(?:adamın|kadının|çocuğun|kızın|oğlanın|sahibinin|ustanın|ustasının|dedenin|dedesinin|ninenin|ninesinin|annenin|annesinin|babanın|babasının|bekçinin|balıkçının|çobanın|askerin|makasçının|işaretçinin|postacının|çiftçinin|kaptanın|onun))\s+(?:hemen\s+)?(?:yanında(?!n|ki)|yanı\s+başında(?!n|ki)|yanından\s+ayrılma)`;
export const yanindakiKisi = (p) => {
  const t = turu(p?.karakter), hayvanlar = [p?.ikinci, p?.ucuncu].filter((y) => y?.ad && !/\b(?:man|woman|boy|girl|lady|child)\b/i.test(`${y.ad} ${turu(y.tarif)}`));
  if (!dolu(p) || !/\b(?:man|woman|boy|girl)\b/i.test(t) || !hayvanlar.length) return p;
  const tur = t.match(/\b(?:man|woman|boy|girl)\b/i)[0].toLowerCase(), [onu, onun] = /^(?:woman|girl)$/.test(tur) ? ["her", "her"] : ["him", "his"];
  return her(p, (m, i, x) => {
    const c = cumleler(m), h = hayvanlar.find((y) => (c[0] || "").toLowerCase().startsWith(y.ad.trim().toLowerCase()));
    if (!h || !KISININ_YANINDA.test(String(x?.olay || "")) || /\b(?:he|she|him|his|her|man|woman|boy|girl|they|them)\b/i.test(m)) return m;
    const j = c.findIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z)), ad = h.ad.trim().replace(/^the\s+/i, "");
    if (j > 0) c[j] = `Medium wide shot, eye-level, gentle push-in, ${onu} and the ${ad} both whole in the frame.`;
    return [c[0], `The ${tur} ${/(?<!\p{L})(?:yürü|ilerle|koş|iter|iterek|gide[rn]|gidiyor|çeker|çekerek|taşı|adım)/u.test(String(x.olay).toLocaleLowerCase("tr")) ? "moves along" : "is"} right beside the ${ad}, ${onun} whole body in the frame.`, ...c.slice(1)].join(" ");
  });
};
// Asansörde, teleferikte mahsur kalan iki kişi: ilk karede kadın tek başınaydı, ikinci karede yanında yaşlı adam beliriyordu (215. deneme). Kapalı kutuya sonradan kimse giremez; öteki kişi baştan oradadır. Dışarıdan geleni olay söyler.
const KAPALI_KUTU = K.i`\b(?:elevator|cable car|gondola cabin|escape pod|space capsule|prison cell|holding cell|lifeboat|life raft)\b`, SONRADAN = K.u`(?<!\p{L})(?:gel(?:ir|iyor|en|ip|ince)|gir(?:er|iyor|en|ip|ince)|in(?:er|iyor|en|ip)|katıl|belir(?:ir|iyor|en)|uzan|seslen|dışarı|ulaş|yetiş)`;
export const kapaliKutu = (p, konu) => {
  const y = p?.ikinci, ad = String(y?.ad || "").trim().replace(/^(?:the|an?)\s+/i, ""), t = turu(p?.karakter), kutu = cumleler(String(p?.dunya || ""))[0] || "";
  if (!dolu(p) || !ad || !KAPALI_KUTU.test(kutu) || /\bshaft\b/i.test(kutu) || !/\b(?:man|woman|boy|girl)\b/i.test(t) || !/\b(?:man|woman|boy|girl|lady|child|stranger)\b/i.test(`${ad} ${turu(y.tarif)}`) || !/(?<!\p{L})(?:iki(?:si|li)?|ile|birlikte|çift|arkadaşlar|kardeşler|yabancılar)(?!\p{L})/u.test(String(konu || "").toLocaleLowerCase("tr"))) return p;
  const iz = new RegExp(`\\b${ad.replace(/[^\w\s-]/g, "")}\\b`, "i"), ilk = p.sahneler.findIndex((x) => iz.test(String(x?.prompt || "")));
  if (ilk < 1 || ilk >= p.sahneler.length - 1 || SONRADAN.test(String(p.sahneler[ilk]?.olay || "").toLocaleLowerCase("tr"))) return p;
  const onun = /\b(?:woman|girl)\b/i.test(t) ? "her" : "him";
  return her(p, (m, i) => {
    if (i >= ilk || /\b(?:extreme close-?up|macro)\b/i.test(m)) return m;
    const c = cumleler(m), j = c.findIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z));
    c.splice(j < 0 ? c.length : j, 0, /\b(?:lifeboat|life raft)\b/i.test(kutu) ? `The ${ad} sits close beside ${onun} in the boat, looking at ${onun}, quiet and still.` : `The ${ad} stands against the back wall one step behind ${onun}, looking at ${onun}, quiet and still.`);
    return c.join(" ");
  });
};
// "Keeping the swords sheathed at his waist" yalnız ikinci sahnede yazıyordu: kılıçlar birinci karede yok, ikincide belinde beliriyordu (216. deneme). Belde taşınan silah kahramanın tarifine girer, her karede oradadır.
const BELINDE = K.i`\b((?:two|twin|both|paired)\s+|the\s+|his\s+|her\s+|an?\s+)?(?:[\w-]+\s+){0,2}?(swords?|katanas?|daggers?|pistols?|quiver)\b[^.;]{0,40}?\b(?:at|on|from|in|by|across)\s+(his|her)\s+(?:[\w-]+\s+)?(waist|belt|hip|side|sash|back)\b`;
// "The bandit keeps one hand on the dagger at his belt" haydudun, "lays the sword on the grass at his side" yerdeki kılıçtır (984 denetimi): cümle kahramanınsa ve silah takılıysa sayılır.
const BELINI_SOYLER = K.i`^(?:[^.,]{0,40},\s+)?(?:he|she|his|her)\b(?![^.]*\bthe\s+(?:[\w-]+\s+){0,2}?(?:man|woman|bandit|guard|soldier|knight|warrior|stranger|thief|robber|warlord|rider)\b[^.]*\b(?:at|on|from)\s+(?:his|her)\b)`, BIRAKILAN = K.i`\b(?:lay|lays|laid|lying|lies|drop|drops|place|places|put|puts|set|sets|throws?|toss(?:es)?)\b`, TAKILI = K.i`\b(?:sheath\w*|hang\w*|strapped|tucked|belted|holstered|fastened|secured|tied)\b`;
export const belindeki = (p) => {
  if (!dolu(p) || typeof p?.karakter !== "string") return p;
  const b = p.sahneler.flatMap((x) => cumleler(String(x?.prompt || ""))).filter((z) => BELINI_SOYLER.test(z) && !BIRAKILAN.test(z)).map((z) => z.match(BELINDE)).find((z) => z && (z[4].toLowerCase() !== "side" || TAKILI.test(z.input))), onun = /\b(?:woman|girl)\b/i.test(turu(p.karakter)) ? "her" : "his";
  if (!b || b[3].toLowerCase() !== onun) return p;
  const ad = b[2].toLowerCase(), tek = ad.replace(/s$/, "");
  if (new RegExp(`\\b${tek}s?\\b`, "i").test(`${p.karakter} ${p.nesne?.ad || ""}`) || (tek === "katana" && /\bsword/i.test(p.karakter))) return p;
  const yer = b[4].toLowerCase(), kin = tek === "quiver" || tek === "pistol" ? tek : `sheathed ${tek}`;
  return { ...p, karakter: `${p.karakter.replace(/[\s.]+$/, "")}, with ${/s$/.test(ad) ? `two ${kin}s` : `one ${kin}`} ${/back/.test(yer) ? "on" : "at"} ${onun} ${yer}.` };
};
// "A group of men in dark leather lacquered armor" sahnede "the bandits' heavy iron armor" oluyordu (216. deneme): giysinin malzemesi ve rengi sahneden sahneye değişmez, sahne yalnız giysinin adını söyler.
const GIYSILER = "armou?r|coat|jacket|robe|kimono|dress|tunic|cloak|cape|apron|vest|shirt|sweater|cardigan|uniform|gown|boots|hat|helmet|scarf|shawl|trousers", TARIF_KUMASI = "leather|iron|steel|metal|bronze|wool|woolen|cotton|linen|silk|velvet|canvas|denim|fur|straw|satin|felt", TARIF_RENGI = "black|white|gr[ae]y|red|crimson|scarlet|blue|navy|green|olive|yellow|golden|orange|purple|violet|pink|brown|beige|cream|teal|burgundy|maroon";
export const giysiUyar = (p) => {
  if (!dolu(p)) return p;
  const kisiler = [p.ikinci, p.ucuncu].filter((y) => y?.ad && y?.tarif).map((y) => [`the\\s+${String(y.ad).replace(/^(?:the|an?)\s+/i, "").replace(/[^\w\s-]/g, "")}['’]s?`, String(y.tarif)]);
  if (!kisiler.length) return p;
  return her(p, (m) => kisiler.reduce((t, [kimin, tarif]) => t.replace(new RegExp(`\\b(${kimin})\\s+((?:[\\w-]+,?\\s+){1,4}?)(${GIYSILER})\\b`, "gi"), (h, kim, sifat, giysi) => {
    const gercek = tarif.match(new RegExp(`((?:[\\w-]+\\s+){1,5})${giysi}\\b`, "i"))?.[1];
    if (!gercek) return h;
    const aykiri = [TARIF_KUMASI, TARIF_RENGI].some((l) => { const r = new RegExp(`\\b(?:${l})\\b`, "gi"), a = (sifat.match(r) || []).map((x) => x.toLowerCase()), b = (gercek.match(r) || []).map((x) => x.toLowerCase()); return a.length && b.length && !a.some((x) => b.includes(x)); });
    return aykiri ? `${kim} ${giysi}` : h;
  }), m));
};
// "He grabs the reaching hand": tutulan el kiminse adı yazılmayınca karanlıktan bedensiz bir el çıkıyordu (200. deneme, asansör). El ikinci kişinindir; o sahnede hiç geçmiyorsa yüzü ve omuzları da görünür.
const SAHIPSIZ_EL = K.i`\b(grabs?|grips?|grasps?|clasps?|catch(?:es)?|takes?|seizes?|clutches|clutch|holds?|reach(?:es|ing)?\s+(?:for|toward|towards)|toward|towards|to|for|at)\s+(?:the|an?)\s+((?:(?:reaching|outstretched|extended|waiting|offered|unseen|stranger's|small|trembling|strong)\s+){1,2})hand(?=\s*(?:[.,;!?]|$)|\s+(?:and|with|in|on|at|as|from|through|while|below|above|before|behind|beside|that|which|across|over|between|to|toward|towards|tightly|firmly|gently|again|just|now)\b)`;
export const sahipsizEl = (p) => {
  const y = p?.ikinci, ad = String(y?.ad || "").trim().replace(/^(?:the|an?)\s+/i, "");
  if (!dolu(p) || !ad || !/\b(?:man|woman|boy|girl|lady|child)\b/i.test(`${ad} ${turu(y.tarif)}`) || p?.ucuncu?.ad) return p;
  return her(p, (m) => {
    if (!SAHIPSIZ_EL.test(m)) return m;
    const vardi = new RegExp(`\\b${ad.replace(/[^\w\s-]/g, "")}\\b`, "i").test(m), c = cumleler(m), i = c.findIndex((z) => SAHIPSIZ_EL.test(z));
    if (i < 0) return m;
    c[i] = c[i].replace(SAHIPSIZ_EL, (_, once, sifat) => `${once} the ${ad}'s ${sifat.replace(/\b(?:unseen|stranger's)\s+/gi, "")}hand`);
    if (!vardi) c.splice(i + 1, 0, `The ${ad}'s face and shoulders are in plain sight behind that hand.`);
    return c.join(" ");
  });
};
// "Gökyüzünde asılı duran kuyruklu ışığa bakar" (201. deneme): kare yüzle iki eli istiyor, bakılan yıldız hiç görünmüyordu. Göğe bakan yandan ve alttan çekilir, baktığı şey üstünde bütün durur.
// "Pilot gökyüzünde uçağı sürer, göstergeye bakar": bakılan gök değildir. Ya göğe bakılır ya da "gökyüzünde duran", "gökteki" şeye.
const GOGE_BAKAR = K.u`(?<!\p{L})(?:(?:gökyüzüne|göğe)(?!\p{L})[^.]*?|(?:gökyüzündeki|gökteki)(?!\p{L})[^.,;]*?|(?:gökyüzünde|gökte)\s+(?:\p{L}+\s+){0,3}?\p{L}+[ae]n(?!\p{L})[^.,;]*?)(?<!\p{L})(?:bak(?!ım|ıcı)|izle|seyre|göster|işaret|dal(?:ar|ıp|mış))\p{L}*`;
const ICERIDEN = K.i`\b(?:inside|interior|cockpit|cabin|basket|at\s+the\s+controls|through\s+the\s+(?:window|windshield))\b`, GOZE_CARPAN_ISIK = K.i`\b(?:glowing|strange|bright|moving|distant|mysterious|single|tailed|shooting|blinking|flickering|falling|drifting|hovering)\b`;
const GOKTEKI = K.i`\b(?:the|an?|one)\s+((?:(?!the\b|an?\b|of\b|on\b|in\b)[\w-]+\s+){0,3}?(?:light|lights|stars?|comet|moon|balloons?|kite|birds?|eagle|flock|aurora|eclipse|airplane|plane|rocket|fireworks?|rainbow|meteor|dragon|spaceship))\b(?!\s+(?:from|of|on|through|falls|hits|softens|fills|floods|bathes|washes|stays|remains|spreads|fades|changes|illuminates|under|across))(?=[^.]*\b(?:sky|overhead|above|heavens)\b)`;
export const gogeBakan = (p, konu) => {
  const t = turu(p?.karakter);
  if (!dolu(p) || !t) return p;
  const [onu, onun] = /\b(?:woman|girl|lady)\b/i.test(t) ? ["her", "her"] : /\b(?:man|boy)\b/i.test(t) ? ["him", "his"] : ["it", "its"], yildiz = /kuyruklu\s*yıldız/u.test(String(konu || "").toLocaleLowerCase("tr"));
  return her(p, (m, i, x) => {
    const olay = String(x?.olay || "").toLocaleLowerCase("tr");
    if (!GOGE_BAKAR.test(olay) || ICERIDEN.test(m)) return m;
    const c = cumleler(m), j = c.findIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z)), k = c.findIndex((z, n) => n !== j && GOKTEKI.test(z));
    if (j < 0 || k < 0 || /\b(?:low-angle|from behind|over-the-shoulder|aerial)\b/i.test(c[j])) return m;
    let ne = c[k].match(GOKTEKI)[1];
    const son = ne.match(/[a-z]+$/i)[0];
    // "A soft light fills the sky" bakılan şey değil havadır; kahramanın sürdüğü, bindiği şey de üstünde durmaz.
    if (/^lights?$/i.test(son) && !GOZE_CARPAN_ISIK.test(ne) && !/(?<!\p{L})ışı[kğ]/u.test(olay)) return m;
    if (new RegExp(`\\b(?:he|she|it)\\s+(?:\\w+ly\\s+)?(?:rides?|fl(?:y|ies)|steers?|pilots?|drives?|sits\\s+(?:in|on)|stands\\s+(?:in|on)|holds?|grips?)\\s+(?:[\\w-]+\\s+){0,4}?${son}\\b`, "i").test(m)) return m;
    if (yildiz && /\b(?:lights?|stars?|comet)$/i.test(ne)) c[k] = c[k].replace(GOKTEKI, (z) => `${/^[A-Z]/.test(z) ? "The" : "the"} comet, a soft round glow with one long faint tail,`), ne = "comet with its long tail";
    c[j] = `Medium wide low-angle shot from the side, the camera keeps the same distance from start to end, ${onu} in the lower corner with ${onun} face turned up, the ${ne} whole in the sky above ${onu}.`;
    return c.join(" ");
  });
};
// "Kedi okul kapısının eşiğinde durup içeriye doğru adımlarını atar", kare "from the dark interior toward the sunlit garden" (189. deneme): içeri giren dışarı çıkıyordu. Yön olaydan okunur.
const ICERI = "interior|inside|room|hallway|corridor|classroom|house|hut|cabin|kitchen|workshop|building|hall|shop|barn|tent|cave", DISARI = "garden|yard|courtyard|street|outside|outdoors|exterior|field|meadow|forest|road|porch|schoolyard|square|snow|sunlight|daylight";
const YON_CIFTI = (a, b) => tembel(() => new RegExp(`\\bfrom\\s+(the\\s+(?:[\\w-]+\\s+){0,2}(?:${a})|${a.split("|").includes("inside") ? "inside" : "outside"})\\s+(?:out\\s+|in\\s+)?(toward|towards|into|to|onto)\\s+(the\\s+(?:[\\w-]+\\s+){0,2}(?:${b}))\\b`, "i"));
const ICTEN_DISA = YON_CIFTI(ICERI, DISARI), DISTAN_ICE = YON_CIFTI(DISARI, ICERI);
const HAREKET = (k) => `(?:${k})(?!\\p{L}*m[ae](?:d|z|y|k\\s+(?:için|iste)))`;
const ICERI_GIRER = tembel(() => new RegExp(`(?<!\\p{L})içeri(?:ye|)(?:\\s+doğru)?\\s+(?:\\p{L}+\\s+){0,2}?${HAREKET("gir|adım|at(?:ar|ıyor|ıp|tı|lar)|süzül|yürü|koş|dal(?:ar|ıyor|ıp)")}`, "u")), DISARI_CIKAR = tembel(() => new RegExp(`(?<!\\p{L})dışarı(?:ya|)(?:\\s+doğru)?\\s+(?:\\p{L}+\\s+){0,2}?${HAREKET("çık|adım|at(?:ar|ıyor|ıp|tı|lar)|süzül|yürü|koş|fırla")}`, "u"));
// "Işık içeri süzülür, kız yürür": içeri giren ışıktır, kızın yönü değişmez.
const YONSUZ = K.u`(?<!\p{L})(?:ışı[kğ]|güneş|rüzg[âa]r|duman|su(?:lar|yu)?(?!\p{L})|kar(?!\p{L})|yağmur|sis|toz|ses|koku|yaprak|gölge)\p{L}*[^,;]*$`;
export const iceriGiren = (p) => (dolu(p) ? her(p, (m, i, x) => {
  const k = String(x?.olay || "").toLocaleLowerCase("tr"), yapar = (r) => { const y = k.match(r); return !!y && !YONSUZ.test(k.slice(0, y.index)); }, gir = yapar(ICERI_GIRER), cik = yapar(DISARI_CIKAR);
  return gir === cik ? m : m.replace(gir ? ICTEN_DISA : DISTAN_ICE, (_, nereden, yon, nereye) => `from ${nereye} ${yon} ${/^inside$/i.test(nereden) ? "the interior" : nereden}`);
}) : p);
// "Peering through a brass loupe at the frozen gears" (199. deneme, "saat nasıl çalışır"): saatin adı hiçbir sahnede geçmiyor, dişliler boşlukta çizilir. Dişli, içinde durduğu saatle yazılır.
const SAAT_ISI = K.u`(?<!\p{L})(?:saat(?:in|i|leri|lerin)?\s+(?:nasıl\s+çalış|içi|dişli|mekanizma|çark|onar|tamir)|saat\s+(?:usta|kule)|saatçi|(?:durmuş|durmuş\s+bir|duran|eski|bozuk|antika)\s+(?:bir\s+)?saat(?!\p{L}|\s+kule))`, SAAT_ADI = K.i`\b(?:clock|watch(?!\w*\s+(?:as|the|him|her|it|over)\b)|timepiece|chronometer)\b`;
export const saatinIcinde = (p, konu = "") => {
  if (!dolu(p) || !SAAT_ISI.test(`${konu} ${p.sahneler.map((x) => x?.olay || "").join(" ")}`.toLocaleLowerCase("tr"))) return p;
  const metin = [p.nesne?.ad, p.dunya, ...p.sahneler.map((x) => x?.prompt)].join(" "), kule = /\btower\b/i.test(metin) || /(?<!\p{L})(?:kule|meydan\s+saat)/u.test(`${konu} ${p.sahneler.map((x) => x?.olay || "").join(" ")}`.toLocaleLowerCase("tr"));
  // Kule saatinin çarkı cep saatinin değildir (20. deneme).
  const kol = kule ? "tower clock" : `open ${/\b(?:(?:pocket|wrist)\s?-?watch|(?:wall|grandfather|cuckoo|mantel)\s+clock)\b/i.exec(metin)?.[0]?.toLowerCase() || "table clock"}`;
  return her(p, (m) => (SAAT_ADI.test(cumleler(m).filter((z) => !KAMERALI.test(z)).join(" ")) ? m : m.replace(/\bthe\s+(?:(?!(?:of|and|in)\b)[\w-]+,?\s+){0,3}?(?:gears|cogs|cogwheels|mechanism|clockwork)\b(?:\s+and\s+(?:\w+\s+)?springs\b)?(?!\s+(?:of|inside|in)\b)/i, `$& of the ${kol}`)));
};
// "Saatçi duvar saatini söker": dünya "The wall clock lies on the workbench in pieces" diyordu; saat daha sökülmeden dağınık, çalıştığı finalde de parça parça duruyordu. Tornavida da iğneydi, yuvarlak duvar saatinin sarkacı sallanıyordu (229. deneme).
const SOKER = K.u`(?<!\p{L})(?:sök(?:er|üyor|üp|erek|tü)|parçalarına\s+ayır\p{L}*|parça\s+parça\s+ayır\p{L}*)(?!\p{L})`, DAGINIK_YATAR = K.gi`\s+(?:(?:all\s+)?in\s+(?:many\s+|small\s+|several\s+)?(?:pieces|parts)|(?:fully\s+|partly\s+|partially\s+)?(?:disassembled|dismantled|taken\s+apart))(?=\s*[.,;]|$)`, IGNESI_OLAN = K.u`(?<!\p{L})(?:iğne|ibre|akrep|yelkovan|diken|dik(?:er|iyor|iş)|ör(?:er|üyor|gü)|pusula)`;
// "The lighthouse lens lies on the central rotating pedestal, stationary and broken": finalde dönen mercek dünyada hâlâ duruyor ve kırık (230. deneme).
const DURAN_HAL = K.i`,\s*(?:now\s+|still\s+|currently\s+)?(?:(?:stationary|motionless|unmoving|idle|stopped)(?:\s+and\s+\w+)?|\w+\s+and\s+(?:stationary|motionless|unmoving|idle|stopped))(?=\s*[.;]|$)`;
export const durmusDegil = (p) => {
  const son = String(p?.nesne?.ad || "").trim().split(/\s+/).pop().replace(/[^\w-]/g, "");
  if (!son || typeof p?.dunya !== "string" || !DURAN_HAL.test(p.dunya)) return p;
  return { ...p, dunya: cumleler(p.dunya).map((c) => (new RegExp(`\\b${son}\\b`, "i").test(c) ? c.replace(DURAN_HAL, "") : c)).join(" ") };
};
export const sokulenBirlesir = (p, konu = "") => {
  if (!dolu(p)) return p;
  const tr = (x) => String(x || "").toLocaleLowerCase("tr"), olaylar = p.sahneler.map((x) => tr(x?.olay)), ad = String(p.nesne?.ad || "").replace(/^(?:the|an?)\s+/i, "").trim(), son = ad.split(/\s+/).pop();
  if (!son || !SOKER.test(olaylar[0])) return p;
  const anar = new RegExp(`\\b${son.replace(/[^\w-]/g, "")}\\b`, "i"), sade = (x) => (typeof x === "string" ? cumleler(x).map((c) => (anar.test(c) ? c.replace(DAGINIK_YATAR, "") : c)).join(" ") : x);
  const parcasi = new RegExp(`\\b(pries|takes|pulls|picks|breaks)\\s+apart\\s+the\\s+(?:[\\w-]+\\s+){0,2}?(?:parts|pieces)\\s+of\\s+(the\\s+(?:[\\w-]+\\s+){0,2}?${son.replace(/[^\w-]/g, "")})\\b(?:\\s+from\\s+(?:left\\s+to\\s+right|right\\s+to\\s+left)(?:\\s+toward\\s+[^.,;]+)?)?`, "i"), sarkacli = /\bpendulum\b/i.test(`${p.nesne?.tarif || ""} ${p.dunya || ""}`) || /sarka[çc]/u.test(tr(konu) + olaylar.join(" "));
  return her({ ...p, dunya: sade(p.dunya), ...(p.nesne?.tarif ? { nesne: { ...p.nesne, tarif: String(p.nesne.tarif).replace(DAGINIK_YATAR, "") } } : {}) }, (m, i) => {
    const vida = /(?<!\p{L})tornavida/u.test(olaylar[i]);
    let y = m.replace(parcasi, (_, f, n) => `takes ${n} apart with ${vida ? "a small screwdriver" : "both hands"}`);
    if (vida && !IGNESI_OLAN.test(`${olaylar[i]} ${tr(konu)}`)) y = y.replace(/\bneedle\b/gi, "screwdriver");
    return sarkacli || !/\b(?:clock|watch)$/i.test(ad) ? y : y.replace(/\bThe\s+(?:[\w-]+\s+){0,2}?pendulum\s+[^.]*\./i, `The hands of the ${ad} begin to turn.`);
  });
};
// "weathered skin, eyes closed in peace" kişinin değişmez tarifindeydi (194. deneme, Diyojen): finalde gözlerini açan adamın bile gözü kapalı çizilir. O an değişen hâl tarife yazılmaz.
const KAPALI_TARIF = K.i`,?\s*(?:and\s+|with\s+)?(?:his\s+|her\s+|their\s+)?eyes\s+(?:(?:\w+ly|half)\s+)?(?:closed|shut)(?:\s+(?:in|with|against)\s+(?:\w+\s+){0,2}\w+)?(?=\s*(?:[,.;]|$))`, GORMEYEN = K.u`(?<!\p{L})(?:kör|görmeyen|görme engelli|âmâ|uyu\p{L}*|uykuda|gözleri\s+(?:kapalı|bağlı))(?!\p{L})`;
// "eyes tightly shut. His face remains serene, eyes fixed on the unseen warmth above": kapalı göz bir yere bakmaz.
const GOZU_KAPALI = K.i`\beyes\s+(?:\w+ly\s+|still\s+)*(?:closed|shut)\b|\bclos(?:es|ing)\s+(?:his|her)\s+eyes\b`, GOZU_ACILIR = K.i`\beyes\s+(?:\w+\s+){0,2}(?:open|opening|snap|flutter)|\bopen(?:s|ing)\s+(?:his|her)\s+eyes\b`, KAPALIYKEN_BAKAR = K.i`,\s*(?:(?:his|her)\s+)?eyes\s+(?:\w+ly\s+)?(?:fixed|locked|focused|trained|resting)\s+(?:on|upon)\s+[^,.;]+`;
export const kapaliGoz = (p, konu = "") => {
  if (!dolu(p)) return p;
  const t = (x) => (typeof x === "string" && !GORMEYEN.test(String(konu).toLocaleLowerCase("tr")) ? x.replace(KAPALI_TARIF, "") : x), k = (y) => (y?.tarif ? { ...y, tarif: t(y.tarif) } : y);
  return her({ ...p, ...(p.karakter ? { karakter: t(p.karakter) } : {}), ...(p.ikinci ? { ikinci: k(p.ikinci) } : {}), ...(p.ucuncu ? { ucuncu: k(p.ucuncu) } : {}) }, (m) => {
    const c = cumleler(m), i = c.findIndex((z) => GOZU_KAPALI.test(z)), adlar = [p.ikinci, p.ucuncu].map((y) => String(y?.ad || "").replace(/^(?:the|an?)\s+/i, "")).filter(Boolean);
    if (i < 0) return m;
    let acik = false;
    return c.map((z, j) => { if (j > i && (GOZU_ACILIR.test(z) || adlar.some((a) => z.toLowerCase().includes(a.toLowerCase())))) acik = true; return j > i && !acik ? z.replace(KAPALIYKEN_BAKAR, "") : z; }).join(" ");
  });
};
// "a single worn brown cloth around his body with a deep saffron wool texture": bir giysinin iki rengi olmaz, ikinci renk filmin vurgu rengi diye eklenmişti.
const GIYSI_RENGI = "(?:red|crimson|orange|amber|saffron|ochre|yellow|golden?|green|teal|blue|navy|purple|pink|white|cream|beige|brown|tan|black|gr[ae]y)", IKI_RENKLI_GIYSI = tembel(() => new RegExp(`\\b(${GIYSI_RENGI}(?:\\s+[\\w-]+){0,2}\\s+(?:cloth|tunic|robe|coat|jacket|shirt|cloak|dress|kaftan|sweater|vest|trousers|apron)\\b[^,;.]{0,30}?)\\s+with\\s+an?\\s+(?:(?:deep|rich|bright|soft|warm|vivid|pale|dark)\\s+)?${GIYSI_RENGI}\\s+(?:[\\w-]+\\s+)?(?:texture|tone|hue|tint)\\b`, "i"));
// "it wears no clothing, only a thin collar": yok denen giysi model için giysidir, finalde yelek giyen köpekle de çelişir (185. deneme).
const GIYSISIZ_SOZ = K.i`\b(it|he|she)\s+(?:wears|has)\s+no\s+(?:clothing|clothes)(?:\s+at\s+all)?,?\s+(?:only|just|but(?:\s+only)?|except(?:\s+for)?)\s+`, GIYSI_YOK = K.i`[,;]?\s*(?:\b(?:it|he|she)\s+(?:wears|has)|wearing|with)\s+no\s+(?:clothing|clothes)(?:\s+at\s+all)?(?=\s*(?:[,.;]|$))`;
export const giysiYokSoz = (p) => (typeof p?.karakter === "string" ? { ...p, karakter: p.karakter.replace(GIYSISIZ_SOZ, "$1 wears ").replace(GIYSI_YOK, "") } : p);
// "The soft tissue, a small patch of pale pink fleshy matter squeezing through a stone gap" (283. deneme): ipucu ahtapotun kendi gövdesiydi; ayrı eşya sayılınca kareye ikinci bir et parçası çizilir.
const BEDEN_PARCASI = K.i`\b(?:tissue|flesh|matter|mantle|tentacles?|arms?|legs?|body|torso|skin|fur|tail|paws?|hooves|hoof|ears?|eyes?|beak|trunk|claws?|head|snout|nose|wings?|fins?|back|belly)$`, INSAN_KAHRAMAN = K.i`\b(?:man|woman|boy|girl|child|robot|doll|statue)\b`;
export const bedeniEsya = (p) => {
  const ad = String(p?.nesne?.ad || "").trim();
  if (!dolu(p) || !BEDEN_PARCASI.test(ad) || INSAN_KAHRAMAN.test(turu(p.karakter))) return p;
  const kendi = new RegExp(`\\b(?:the|its|an?)\\s+${ad.replace(/^(?:the|an?|its)\s+/i, "").replace(/[^\w\s-]/g, "")}\\b`, "gi"), parca = ad.match(BEDEN_PARCASI)[0].toLowerCase(), yerine = /^(?:tissue|flesh|matter|mantle|skin)$/.test(parca) ? "its soft body" : `its ${parca}`;
  return { ...her(p, (m) => m.replace(kendi, (x) => (/^[A-Z]/.test(x) ? buyuk(yerine) : yerine))), nesne: null };
};
export const tekRenkGiysi = (p) => (p && typeof p.karakter === "string" ? { ...p, karakter: p.karakter.replace(IKI_RENKLI_GIYSI, "$1"), ...(p.ikinci?.tarif ? { ikinci: { ...p.ikinci, tarif: p.ikinci.tarif.replace(IKI_RENKLI_GIYSI, "$1") } } : {}) } : p);
// "the caravan route stands on the right", "the valley stands on the right" (225. deneme, eski filmlerin on ikisinde): yol, vadi, kıyı ayakta durmaz, model onu duvar gibi diker. Yol uzanır, düzlük serilir.
const YOL_DURMAZ = K.gi`(\b(?:the|an?)\s+(?:[\w-]+\s+){0,3}?(?:route|road|path|trail|track|street|alley|river|stream|canal))\s+(?:stands|sits)\s+on\s+the\s+(left|right)\b`, DUZLUK_DURMAZ = K.gi`(\b(?:the|an?)\s+(?:[\w-]+\s+){0,3}?(?:valley|shore|shoreline|coast|coastline|beach|sea|ocean|lake|field|meadow|plain|desert|marsh|swamp|harbou?r|bay))\s+(?:stands|sits)\s+on\s+the\s+(left|right)\b`;
export const yolUzanir = (p) => {
  const t = (x) => (typeof x === "string" && /\b(?:stands|sits)\s+on\s+the\s+(?:left|right)\b/i.test(x) ? x.replace(YOL_DURMAZ, "$1 runs along the $2").replace(DUZLUK_DURMAZ, "$1 lies on the $2") : x);
  return dolu(p) ? { ...her(p, t), ...(p.dunya ? { dunya: t(p.dunya) } : {}) } : p;
};
// "Develer fenerin peşinden güvenle yürümeye başlar" (225. deneme): filmin cevabı arkadan gelen kervandı, kare yalnız yüzle iki eli gösteriyordu, deveci de arkasındaki develeri karşısında görüyordu. Peşinden gelen sürü arkada, sıra hâlinde, kadrajdadır.
const SURU = [["deve", "camels"], ["(?:koyun|kuzu)", "sheep|lambs"], ["keçi", "goats"], ["köpek", "dogs|puppies"], ["kedi", "cats|kittens"], ["ördek", "ducks|ducklings"], ["kaz", "geese|goslings"], ["at", "horses"], ["eşek", "donkeys"], ["fare", "mice|rats"], ["inek", "cows|cattle"], ["penguen", "penguins"], ["fil", "elephants"], ["çocuk", "children|kids"], ["köylü", "villagers"]];
const ARDINDAN_GELIR = "[^.]*?(?<!(?:onların|l[ae]r[ıi]n)\\s)(?<!\\p{L})(?:peşinden|peşine|ardından|arkasından|ardında|arkasında)(?!\\p{L})[^.]*?(?<!\\p{L})(?:yürü|gel(?:ir|iyor|meye)|koş|takıl|ilerle|gid(?:er|iyor)|sıralan|dizil|yüzer|yüzüyor|uçar|uçuyor)", KOVALAMACA = K.u`(?<!\p{L})(?:koval|saldır|kaç|hücum|yakala|av)`;
export const pesindekiSuru = (p) => {
  const t = turu(p?.karakter);
  if (!dolu(p) || !/\b(?:man|woman|boy|girl)\b/i.test(t)) return p;
  const [o, onun] = /\b(?:woman|girl)\b/i.test(t) ? ["her", "her"] : ["him", "his"];
  return her(p, (m, i, x) => {
    const olay = String(x?.olay || "").toLocaleLowerCase("tr"), ad = !KOVALAMACA.test(olay) && /peşin|ard[ıi]n|arkasın/.test(olay) && SURU.find(([tr]) => new RegExp(`(?<!\\p{L})${tr}l[ae]r(?!\\p{L})${ARDINDAN_GELIR}`, "u").test(olay))?.[1];
    const cins = ad && m.match(new RegExp(`\\b(?:${ad})\\b`, "i"))?.[0].toLowerCase(), c = cumleler(m), k = c.findIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z));
    if (!cins || k < 1) return m;
    const yurur = new RegExp(`^((?:The|A|One|Several)\\s+(?:[\\w-]+\\s+){0,4}?${cins}\\s+(?:slowly\\s+|calmly\\s+|steadily\\s+)?(?:walk|follow|trot|march|move|run|waddle|swim|fly|come|trail)s?\\b[^,.]*)`, "i");
    let var_ = false;
    const y = c.map((z, j) => {
      if (j === k) return `Medium wide shot from the front, eye-level, moving back in front of ${o} at walking speed, ${o} in the foreground with ${onun} whole face, the ${cins} in a line behind, all whole in the frame.`;
      let s = z.replace(new RegExp(`\\bas\\s+(?:he|she)\\s+(?:sees|spots|notices|watches)\\s+(the\\s+(?:[\\w-]+\\s+){0,3}?${cins})\\s+(appear|emerg|com|stepp|ris)(?:e?ing)\\b`, "i"), (_, k_, f) => `as ${k_} ${{ appear: "appear", emerg: "emerge", com: "come", stepp: "step", ris: "rise" }[f.toLowerCase()]}${/\b(?:line|row|herd|flock|file|group|caravan)\s+of\b/i.test(k_) ? "s" : ""}`);
      if (!var_ && yurur.test(s) && !/\bbehind\b/i.test(s)) { var_ = true; s = s.replace(yurur, `$1 behind ${o}`); }
      else if (new RegExp(`\\b${cins}\\b[^.]*\\bbehind\\s+${o}\\b`, "i").test(s)) var_ = true;
      return s;
    });
    if (!var_) y.splice(k, 0, `Behind ${o}, the ${cins} follow in a line.`);
    return y.join(" ");
  });
};
// "Büyük İskender, kalabalık asker ordusuyla yaklaşır" (194. deneme): kare metninde tek asker yoktu, fatih tek başına yürüyordu. Kalabalık iş yapmıyorsa arkada durur.
const OYUNCAK_KALABALIK = K.u`(?<!\p{L})(?:oyuncak|kurşun|teneke|tahta(?:dan)?|kâğıt|minik|heykel|resim|resmi|rüya|hayal)\p{L}*(?!\p{L})`, GELMEYEN = K.u`(?:m[ae]z|m[ıiuü]yor|m[ae]dan|m[ae]d[ıi])[.!]?$|(?<!\p{L})(?:bekle(?:nen|diği)|giden|ayrıl|kaç|uzakta|ufukta|savaş|sinirlen|kız(?:ar|ıyor))`;
export const kalabalikGelir = (p) => (dolu(p) ? her(p, (m, i, x) => {
  const o = String(x.olay || "").toLocaleLowerCase("tr"), kim = KALABALIK.find(([tr]) => new RegExp(`(?<!\\p{L})${tr}(?:l[ae]r[ıi]?yl[ae]|l[ae]r\\s+(?:ile|eşliğinde)|\\s+(?:ordusu|topluluğu|grubu|kalabalığı|alayı)yl[ae])(?!\\p{L})`, "u").test(o));
  if (!kim || OYUNCAK_KALABALIK.test(o) || GELMEYEN.test(o) || INSANLAR.test(m.replace(/\bthe man\b/gi, ""))) return m;
  const c = cumleler(m), ikinci = String(p.ikinci?.ad || "").trim(), basi = ikinci && c.some((z) => z.toLowerCase().startsWith(ikinci.toLowerCase())) ? ikinci.replace(/^(?!the\b)(?:an?\s+)?/i, "the ") : /\b(?:woman|girl)\b/i.test(turu(p.karakter)) ? "her" : "him";
  const o_ = /\b(?:woman|girl)\b/i.test(turu(p.karakter)) ? "her" : "him", gelir = /(?<!\p{L})(?:yürü|yaklaş|gel(?:i|e|di)|ilerle|gir(?:er|iyor|erek))/u.test(o);
  const son = c.map((z) => (/\bshot\b/i.test(z) && KAMERALI.test(z) ? `Medium wide shot, eye-level, gentle push-in, ${basi === o_ ? o_ : `${o_} in the foreground, ${basi}`} ${basi === o_ ? "in front " : ""}and the ${kim[1]} behind, all whole in the frame.` : z));
  son.splice(1, 0, `Behind ${basi}, several rows of ${kim[1]}, dressed for the same era, ${gelir ? "follow" : "stand"} close together.`);
  return son.join(" ");
}) : p);
// "He lifts his head slightly ... the conqueror takes a single step back. Close-up shot": filmin cevabı ötekinin çekilmesiydi, yakın çekim onu karenin dışında bırakıyordu.
const BEDENIYLE = "(?:(?:slowly|finally|quickly|gently|suddenly|silently|then|simply|now)\\s+)?(?:takes?\\s+(?:an?|one|two)\\s+(?:[\\w-]+\\s+){0,2}steps?|steps?\\s+(?:back|aside|away|forward|closer)|walks?\\s|runs?\\s|backs?\\s+away|moves?\\s+(?:aside|away|back)|(?:recoil|retreat|scatter|cower|kneel|flee)s?\\b|stagger(?:s|ed)?\\s+back|(?:shield|cover)s?\\s+(?:their|his|her)\\s+eyes|(?:drop|lower|throw)s?\\s+(?:down\\s+)?(?:their|his|her)\\s+(?:[\\w-]+\\s+)?(?:swords?|weapons?|axes?|spears?|heads?)|bows?\\s+(?:to|before|deeply|low|down|their|his|her))";
// "He walks toward the road, eyes searching for the daughter. The daughter stands motionless in the distance. Close-up of the face" (278. deneme): yolun karşısında bekleyen kız hiç görünmüyordu.
const UZAKTA_DURUR = "(?:stands?|waits?|sits?|remains?|is\\s+(?:standing|waiting|sitting))\\s+(?:[\\w-]+\\s+){0,4}?(?:in\\s+the\\s+distance|(?:far|farther|further)\\s+(?:away|back|ahead|off)|across\\s+the\\s+(?:[\\w-]+\\s+)?(?:road|street|square|yard|courtyard|river|bridge|platform|field)|(?:on|at)\\s+the\\s+(?:other|opposite|far)\\s+(?:side|end))\\b";
export const oburuGorunur = (p) => {
  const ad = String(p?.ikinci?.ad || "").replace(/^(?:the|an?)\s+/i, "").trim();
  if (!dolu(p) || !ad) return p;
  const r = new RegExp(`\\b(?:the\\s+)?${ad.replace(/[^\w\s-]/g, "")}\\s+(?:${BEDENIYLE}|${UZAKTA_DURUR})`, "i"), o = /\b(?:woman|girl)\b/i.test(turu(p.karakter)) ? "her" : "him";
  return her(p, (m) => (!r.test(m) ? m : cumleler(m).map((z) => (/\bshot\b|^(?:extreme\s+)?close-?up\s+(?:of|on)\b/i.test(z) && /\b(?:close-?up|waist-up|chest-up|medium(?!\s+(?:wide|full|long)))\b/i.test(z) && !/\binsert\b/i.test(z) ? `Medium wide shot, eye-level, gentle push-in, ${/s$/i.test(ad) && !/ss$/i.test(ad) ? "all of them" : `${o} and the ${ad} both`} whole in the frame.` : z)).join(" ")));
};
// "The baboon pushes the trolley ... Medium wide shot, the whole face and both hands in the frame" (188. deneme): yüz ve iki el karede olmayan adamındır, babun kadraja göre seçilmez. Altmış dört sahnede böyleydi.
// Geniş çekim karede kim varsa onu adıyla söyler: hayvan yalnızsa hayvan, ikisi varsa ikisi, üçü varsa hepsi.
const BOS_KADRAJ = K.i`^((?:Medium\s+wide)\s+(?:tracking\s+)?shot\b(?:(?!\b(?:frame|foreground|behind\s+(?:him|her|it)|over\s+(?:his|her))\b)[^.])*?)(?:,\s+the\s+whole\s+(?:face\s+and\s+both\s+hands|head\s+and\s+body|figure)\s+in\s+the\s+frame)?(?=\.?$)`;
const SIGMAYAN = K.i`\b(?:dragon|whale|dinosaur|elephant|giant|crowd|flock|herd|army|soldiers|villagers|pack|three|four|several|many)\b`, GIZLI_BEDEN = K.i`\b(?:waist|chest|neck|knee|shoulder)-deep\b|\b(?:steering\s+wheel|cockpit|balloon|(?:in|inside|from|edge\s+of|rim\s+of|out\s+of)\s+the\s+(?:[\w-]+\s+){0,2}?basket|windshield|driver['’]s\s+seat|back\s+seat|under(?:water|ground))\b`, KADRAJ_DISI = K.i`\b(?:distan(?:t|ce)|far|horizon|below|(?:far|high)\s+above|background|silhouettes?|photo(?:graph)?|memory|dream|(?<!\b(?:beneath|under|in|inside)\s+the\s+(?:[\w-]+\s+)?)shadows?\s+of|voices?\s+of)\b`;
// "The creek bed", "the dog's fabric bed", "a woven basket on the left" (14, 49, 117. denemeler) kimseyi örtmez. Yatakta ya da battaniyenin altında olanın bütün bedeni görünmez ama yüzü karededir (69, 75, 183. denemeler).
const YATAKTA = K.i`(?<!\b(?:creek|river|stream|lake|sea|flower|garden|dog|cat|dog['’]s|cat['’]s|fabric|quilted|pet|truck|rock)\s)\bbed\b(?!\s+of\b)|\bblanket\b`;
/** yanlar: sahnede geçen öteki kişiler [{ ad, insan, dev }] (dev: kareye bütün sığmaz); onu: "him", "her" ya da kahraman hayvansa "". */
// "The master watches ... The dog is in plain sight ... him and the dog whole in the frame" (119. deneme): bakan usta kadrajın dışında kalır. Karede ikisi varken yalnız birini sayan kuyruk hepsini söyler.
/** Sahnede kahramanın yerine geçen meslek adı: "The museum guard recoils" (269. deneme). */
export const MESLEKLI = "(?:guard|keeper|farmer|fisherman|shepherd|miller|potter|captain|master|baker|blacksmith|carpenter|sailor|soldier|worker|nurse|teacher|doctor|tailor|driver|chef|cook|hunter|climber|guide|pilot|painter|gardener|mechanic|electrician|diver|courier|waiter|barber|merchant|explorer|detective|monk|guitarist|violinist|musician|pianist|singer|writer|artist|student|librarian|watchmaker|clockmaker|shoemaker|weaver|beekeeper|postman|mailman|grocer|clown|astronaut|knight|apprentice|firefighter|policeman|officer)(?!['’])";
const KAHRAMAN_ADI = K.i`\bthe\s+(?:[\w-]+\s+){0,2}?(?:man|boy|woman|girl|lady|driver|apprentice|farmer|fisherman|shepherd|miller|potter|captain|master|baker|blacksmith|carpenter|sailor|soldier|worker|nurse|teacher|doctor|tailor)\b(?!['’])`;
const EKSIK_KADRAJ = K.i`\b(?:him|her|it)\s+and\s+the\s+[\w\s'-]+?\s+(?:both\s+)?whole\s+in\s+the\s+frame\b`;
// "He rushes toward the hut ... The little brother stands by the open door ... moving back in front of him" (113. deneme): kamera koşanın yüzüne bakarken kapıdaki kardeş kameranın arkasındadır. Varılacak yerde duran biri varsa kamera yandan gider.
const ONDEN_IZLEYEN = K.i`^three-quarter\s+front\s+tracking\s+shot\b[^.]*?\bat\s+(\w+)\s+speed\b`, YERINDE_DURAN = "(?:stands?|waits?|sits?|kneels?|lies|crouches)\\s+(?:\\w+ly\\s+)?(?:by|at|near|in|on|inside|under|next\\s+to|beside|before)\\s+(?!him\\b|her\\b|it\\b)";
// "Jaw set, eyes fixed on the cub" (32. deneme), "eyes fixed on the little brother" (23.): tarifi yazılan yavru sahnede yalnız bakılan yerdi; model onu çizmez ya da rastgele koyar. Bakılan kişinin yeri yazılır, kamera yandan ikisini gösterir.
const BAKIS = "(?:eyes?\\s+(?:\\w+\\s+){0,2}?(?:fixed|locked|set|trained|focused|fixated|resting)|gaze\\s+(?:\\w+\\s+){0,2}?(?:fixed|locked|set)|(?:look|star|gaz|glanc|peer)(?:s|es|ing)(?:\\s+\\w+ly)?)\\s+(?:on|at|toward|towards)\\s+(?:the|his|her|its)\\s+(?:(?!distant|faraway|far|dead|framed|painted|photo)[\\w-]+\\s+){0,2}?", GORUNTUDE_BAKILAN = K.i`\b(?:photo\w*|picture|portrait|screen|window|mirror|binoculars|telescope|grave\w*|dream|memor\w+|spirit|ghost)\b`, UZAKTA_BAKILAN = K.i`\b(?:distan(?:t|ce)|far|horizon|photo\w*|picture|portrait|screen|window|mirror|glass|binoculars|telescope|below|above|across|memory|grave|silhouette|sky)\b`;
export const yalnizBakilan = (metin, yanlar) => {
  let c = cumleler(metin);
  for (const y of yanlar) {
    const ad = String(y.ad).replace(/^(?:the|an?)\s+/i, ""), son = ad.match(/[\w'-]+$/)?.[0];
    if (!son || y.dev || (/s$/i.test(son) && !/ss$/i.test(son))) continue;
    const anan = c.flatMap((z, i) => (!KAMERALI.test(z) && new RegExp(`\\b${son}\\b`, "i").test(z) ? [i] : []));
    if (anan.length !== 1 || UZAKTA_BAKILAN.test(c[anan[0]]) || GORUNTUDE_BAKILAN.test(metin) || !new RegExp(`${BAKIS}${son}\\b(?!['’])(?=\\s*(?:[,.;]|$))`, "i").test(c[anan[0]]) || (c[anan[0]].match(new RegExp(`\\b${son}\\b`, "gi")) || []).length > 1) continue;
    const onun = c.slice(0, anan[0] + 1).join(" ").match(/\b(his|her|its)\b/i)?.[1].toLowerCase() || { she: "her", he: "his" }[metin.match(/\b(she|he)\b/i)?.[1].toLowerCase()] || "its", onu = { his: "him", her: "her", its: "it" }[onun], suda = /\b(?:waist|chest|neck|shoulder)-deep\b|\bswim/i.test(metin);
    c.splice(anan[0] + 1, 0, `The ${ad} is ${suda ? "in the water " : ""}just ahead of ${onu}, in plain sight.`);
    c = c.map((z) => (ONDEN_IZLEYEN.test(z) && !y.insan === (onun === "its" || !y.insan) ? z.replace(/^three-quarter\s+front\s+tracking\s+shot\b[^.]*?\bat\s+(\w+)\s+speed\b[^.]*/i, (_, hiz) => `Medium wide tracking shot from the side, moving beside ${onu} at ${hiz} speed, eye-level, ${onu} and the ${ad} both whole in the frame`) : z));
  }
  return c.join(" ");
};
const HAYVAN_BASTA = K.duz`^The\s+(?:[\w-]+\s+){0,2}?(?:cub|lion(?:ess)?|tiger|wolf|dog|puppy|cat|kitten|horse|foal|bear|fox|bird|eagle|owl|deer|fawn|elephant|calf|lamb|sheep|goat|donkey|rabbit|turtle|penguin|duck|mouse|monkey|whale|dolphin)\b`;
// "The horse's heavy hooves sink ...", "pulls a blanket from the horse's back" (237. deneme): at karededir, çekim yalnız fırıncının yüzünü istiyordu; at kareye sığmayıp kesik toynak çiziliyordu. Binen kişinin çekimi başka kuraldadır.
const IRI_BINEK = K.i`\b(?:horse|mare|stallion|donkey|mule|camel|cow|ox|bull|buffalo)$`, USTUNDE = K.i`\b(?:rid(?:es?|ing)|rode|astride|mounted|gallop\w*|in\s+the\s+saddle)\b`;
const binegiyle = (metin, onu, yanlar) => {
  const c = cumleler(metin), k = c.findIndex((z) => KAMERALI.test(z) && /\bshot\b/i.test(z)), iri = yanlar.filter((y) => !y.insan && IRI_BINEK.test(String(y.ad).trim()));
  if (k < 1 || !onu || iri.length !== 1 || yanlar.length !== 1 || USTUNDE.test(metin) || /\b(?:horse|mare|stallion|donkey|mule|camel|cow|ox|bull|buffalo|both\s+(?:of\s+them|whole|clearly|in\s+the\s+frame)|all\s+of\s+them|macro)\b/i.test(c[k])) return metin;
  const ad = iri[0].ad.trim().replace(/^(?:the|an?)\s+/i, ""), son = ad.match(/[\w-]+$/)[0], is = c.filter((_, i) => i !== k).join(" ");
  if (!new RegExp(`(?:^|[.!?]\\s+|,\\s+|\\b(?:as|while|and|from|off|onto|over|across|against|along)\\s+)the\\s+(?:[\\w-]+\\s+)?${son}['’]s\\s+(?:[\\w-]+\\s+){0,2}(?:hoo(?:ves|fs)|body|legs|flanks?|chest|back|sides?|neck)\\b`, "i").test(is)) return metin;
  const hiz = c[k].match(ONDEN_IZLEYEN)?.[1];
  if (!hiz && /\bwide\s+(?:tracking\s+)?shot\b/i.test(c[k]) && !/\bwhole\s+face\b|\bboth\s+hands\b/i.test(c[k])) return metin; // geniş çekimin kuyruğunu aşağıdaki kural yazar, "handheld" kalır
  c[k] = hiz ? `Medium wide tracking shot from the side, moving beside ${onu} at ${hiz} speed, eye-level, ${onu} and the ${ad} both whole in the frame.` : `Medium wide shot, eye-level, gentle push-in, ${onu} and the ${ad} both whole in the frame.`;
  return c.join(" ");
};
/** Yan hayvanın adı kahramanınkiyle bitiyorsa ("the baby otter", kahraman "An otter") onu yalnız tam adı gösterir: "The otter hauls the sail cloth" cümlesinde yavru yoktur, uyuyan yavru ilk sahneye fırtınaya konmuştu (358. deneme). */
const ayniTurden = (yanlar, tarif) => yanlar.find((y) => y.insan === false && /^[\p{L}\d' -]+$/u.test(String(y.ad)) && /\s/.test(String(y.ad).replace(/^(?:the|an?)\s+/i, "")) && new RegExp(`^(?:an?|the|one)\\s+(?:[\\w-]+,?\\s+){0,6}?${String(y.ad).match(/[\w'-]+$/)?.[0]}\\b`, "i").test(tarif));
export const kimlerKadrajda = (ham, onu, yanlar, tarif = "") => {
  const es = ayniTurden(yanlar, tarif);
  if (es) {
    const ad = String(es.ad).replace(/^(?:the|an?)\s+/i, ""), bitisik = ad.replace(/\s+/g, "-");
    const y = kimlerKadrajda(ham.replace(new RegExp(`\\b${ad}\\b`, "gi"), (m) => m.replace(/\s+/g, "-")), onu, yanlar.map((k) => (k === es ? { ...k, ad: bitisik } : k)), tarif);
    return y.replace(new RegExp(`\\b${bitisik}\\b`, "gi"), (m) => (m.includes(" ") ? m : ad.split(/\s+/).reduce(([c, i], w) => [c + (i ? " " : "") + m.slice(i, i + w.length), i + w.length + 1], ["", 0])[0]));
  }
  const metin = binegiyle(ham, onu, yanlar);
  const c0 = cumleler(metin), say = yanlar.filter((y) => c0.some((z) => !KAMERALI.test(z) && !KADRAJ_DISI.test(z) && new RegExp(`\\b${String(y.ad).match(/[\w'-]+$/)?.[0]}\\b`, "i").test(z)));
  if (say.length > 1 && EKSIK_KADRAJ.test(c0.at(-1))) return [...c0.slice(0, -1), c0.at(-1).replace(EKSIK_KADRAJ, "all of them whole in the frame")].join(" ");
  const onden = c0.findIndex((z) => ONDEN_IZLEYEN.test(z));
  if (onden > 0 && onu && yanlar.some((y) => c0.some((z) => new RegExp(`^the\\s+(?:[\\w-]+\\s+){0,2}?${String(y.ad).match(/[\w'-]+$/)?.[0]}\\s+${YERINDE_DURAN}`, "i").test(z)))) {
    c0[onden] = `Medium wide tracking shot from the side, moving beside ${onu} at ${c0[onden].match(ONDEN_IZLEYEN)[1]} speed, eye-level, ${say.length > 1 ? "all" : "both"} of them whole in the frame.`;
    return c0.join(" ");
  }
  const c = cumleler(metin), k = c.findIndex((z) => BOS_KADRAJ.test(z));
  if (k < 0 || !yanlar.length || GIZLI_BEDEN.test(metin) || yanlar.some((y) => y.dev || SIGMAYAN.test(y.ad))) return metin;
  const soyu = onu ? "" : turu(tarif).match(/[a-z]{3,}$/i)?.[0]; // "An otter with dark fur": "The otter slides in" cümlesinin öznesi kahramandır
  const is = c.filter((_, i) => i !== k), kok = (y) => new RegExp(`\\b${String(y.ad).match(/[\w'-]+$/)?.[0] || y.ad}\\b(?!['’]s\\s+(?:coat|collar|toy|photo|house|voice))`, "i");
  const gorunen = yanlar.filter((y) => is.some((z) => kok(y).test(z) && !KADRAJ_DISI.test(z)));
  if (!gorunen.length) return metin;
  const oznesi = (z) => gorunen.find((y) => new RegExp(`^the\\s+(?:[\\w-]+\\s+){0,2}?${String(y.ad).match(/[\w'-]+$/)?.[0]}\\b`, "i").test(z)), ilk = oznesi(is[0] || "");
  const adiyla = new RegExp(`^the\\s+(?:[\\w-]+\\s+){0,2}?(?:(?:${onu === "her" ? "woman|girl|lady" : "man|boy"}|driver)\\b(?!['’])|${MESLEKLI})`, "i"); // "The elderly man lunges forward": kahramanın kendisidir
  const kendisi = is.some((z) => /^(?:[^.,]{0,40},\s+)?(?:he|she|they)\b/i.test(z) || (onu && adiyla.test(z) && !oznesi(z))), yaninda = is.some((z) => /\b(?:toward|towards|beside|behind|near|past|after|alongside|against|with|to|follow(?:s|ing)?|pull(?:s|ing)?|hug(?:s|ging)?|help(?:s|ing)?|reach(?:es|ing)?)\s+(?:him|her)\b(?=\s*(?:[,.;]|as\b|while\b|and\b|from\b|with\b|into\b|onto\b|up\b|on\b|in\b|$))|\b(?:embrac|hug|kiss|hold|lift|catch|grab|help|carr)(?:es|s|ies|ing)?\s+(?:him|her)\s*(?=[,.;]|as\b|while\b|and\b)/i.test(z));
  // Olayın öznesi öteki kişiyse "he" de o olabilir: kahramanın karede olduğu ancak "toward him" gibi bir sözle bellidir.
  // "The elderly man pulls him by his arms": işi yapanın nesnesi olan "him" kendisi olamaz, kahramandır.
  const nesnesi = onu && ilk && ilk.insan !== false && gorunen.length === 1 && is.some((z) => oznesi(z) && (onu === "her" ? /\bher\b(?=\s*(?:[,.;]|$|(?:as|while|and|from|with|into|onto|up|on|in|by|toward|towards|to|the|a|an|out|away|back|down)\b))/i : /\bhim\b/i).test(z));
  const kahraman = onu ? (ilk?.insan !== false && ilk ? yaninda || nesnesi || is.some((z) => adiyla.test(z) && !oznesi(z)) : kendisi || yaninda) : !ilk || yaninda || is.some((z) => /^(?:it|its)\b/i.test(z) || (!oznesi(z) && (HAYVAN_BASTA.test(z) || (soyu && new RegExp(`^The\\s+(?:[\\w-]+\\s+){0,2}?${soyu}\\b(?!['’-])`, "i").test(z)))));
  const ad = (y) => `the ${String(y.ad).replace(/^(?:the|an?)\s+/i, "")}`, cogul = (y) => /s$/i.test(y.ad) && !/ss$/i.test(y.ad);
  // "The old man grasps the woman's trembling hand ... the whole face and both hands" (215. deneme): kimin yüzü olduğu belli değildi. Kadın adıyla ya da kendi yüzüyle geçiyorsa ikisi de karededir; geçmiyorsa işi yapan kişi bütün görünür.
  if (!kahraman && ilk && ilk.insan !== false && onu && gorunen.length === 1 && !/\b(?:baby|infant|newborn)\b/i.test(ilk.ad)) {
    const o = ilk, ufak = /\b(?:grandson|granddaughter|boy|girl|child|kid|son|daughter|apprentice)\b/i.test(o.ad) && !/\b(?:first|second|third|other)\b/i.test(o.ad), erkek = /\b(?:man|boy|son|father|grandfather|brother|husband|king|prince|uncle|men)\b/i.test(o.ad), kadin = /\b(?:woman|girl|daughter|mother|grandmother|sister|wife|queen|princess|aunt|women|lady)\b/i.test(o.ad);
    const govde = is.map((z) => z.replace(new RegExp(`\\b${o.ad.replace(/^(?:the|an?)\s+/i, "").replace(/[^\w\s-]/g, "")}\\b`, "gi"), "")).join(" "), adi = new RegExp(`\\bthe\\s+(?:[\\w-]+\\s+){0,2}?(?:${onu === "her" ? `woman|lady${ufak ? "" : "|girl"}` : `man|driver${ufak ? "" : "|boy"}`})\\b`, "i");
    const burada = adi.test(govde) || (onu === "her" ? erkek && /(?:^|[.,]\s+)her\s+(?:[\w-]+\s+)?(?:expression|face|eyes|shoulders|hands?|lips|breath\w*)\b/i.test(govde) : kadin && /(?:^|[.,]\s+)his\s+(?:[\w-]+\s+)?(?:expression|face|eyes|shoulders|hands?|lips|breath\w*)\b/i.test(govde));
    c[k] = c[k].replace(BOS_KADRAJ, `$1, ${burada ? (cogul(o) ? "all of them" : `${onu} and ${ad(o)} both`) : ad(o)} whole in the frame`);
    return c.join(" ");
  }
  // "The first neighbor and the second neighbor rush toward the kiln ... She relaxes her shoulders" (117. deneme): kadraj iki komşuyu söylüyordu, işin sahibi dışarıda kaldı.
  const kendisiyle = onu && is.some((z) => new RegExp(`^(?:[^.,]{0,40},\\s+)?${onu === "her" ? "she" : "he"}\\b`, "i").test(z));
  const kim = !kahraman ? (ilk?.insan !== false ? (gorunen.length < 2 ? "" : gorunen.length > 2 || KAHRAMAN_ADI.test(gorunen.reduce((m, y) => m.replace(new RegExp(`\\b${String(y.ad).replace(/^(?:the|an?)\s+/i, "").replace(/[^\w\s-]/g, "")}\\b`, "gi"), ""), is.join(" "))) || kendisiyle ? "all of them" : `${ad(ilk)} and ${ad(gorunen.find((y) => y !== ilk))} both`) : gorunen.length === 1 ? ad(ilk) : `${ad(ilk)} and ${ad(gorunen.find((y) => y !== ilk))} both`) : gorunen.length > 1 || (/s$/i.test(gorunen[0].ad) && !/ss$/i.test(gorunen[0].ad)) ? "all of them" : `${onu || "it"} and ${ad(gorunen[0])} both`;
  if (!kim) return metin;
  c[k] = c[k].replace(BOS_KADRAJ, `$1, ${kim} ${YATAKTA.test(metin) ? `in the frame, ${/^all/.test(kim) || / both$/.test(kim) ? (gorunen.some((y) => y.insan === false) ? "faces" : "their faces and hands") : "the face and hands"} visible` : "whole in the frame"}`);
  return c.join(" ");
};
// "He pulls the dog up to the safe stone ledge ... the whole face and both hands in the frame" (67, 94, 141, 197. denemeler): tarifi ayrıca yazılmamış hayvan kadrajda sayılmıyordu, yirmi altı sahnede kuyruk yalnız kahramanı söylüyordu.
// Hayvan cümlenin öznesiyse ya da kahraman ona dokunuyorsa karededir. Tahta at, kedi yatağı, uzaktaki köpek sayılmaz.
const YANDAKI_HAYVAN = "cat|dog|kitten|puppy|bird|owl|pigeon|seagull|gull|rabbit|lamb|sheep|goat|fox|wolf|horse|donkey|cub|turtle|parrot|sparrow|stork|calf|deer|duck|hedgehog|squirrel|chick", HAYVAN_ONU = "(?:(?!(?:wooden|toy|stuffed|carved|bronze|stone|paper|painted|tin|clay|rocking|dead|missing|lost|other|distant|hot|with|of|on|in|for|from|to|by|at|near|under|over|behind|beside|toward|towards|cup|mug|picture|photo|drawing|painting|book|box)\\b)[\\w-]+,?\\s+){0,3}?", HAYVAN_ESYASI_DEGIL = "(?!\\s+(?:bed|lead|collar|house|cage|food|bowl|statue|figure|figurine|toy|mask|skin|hair|tracks?|nest|feather|basket|trailer|cart|carriage|stall|saddle|blanket|print|shape|sign|bell|leash|harness|crate|carrier|kennel|coop|hutch|perch|eggs?|wool|cheese|milk|whistle|feeder)\\b)", HAYVANLIK = `(?!['’\\w-])${HAYVAN_ESYASI_DEGIL}`;
const HAYVAN_OZNE = tembel(() => new RegExp(`^The\\s+${HAYVAN_ONU}(${YANDAKI_HAYVAN})(?:${HAYVANLIK}(?!\\s+(?:\\w+ly\\s+)?(?:(?:is|has|was)\\s+(?:\\w+ly\\s+)?(?:gone|missing|lost|nowhere|no\\s+longer|dead|far|outside|away|left|vanished|disappeared|run|escaped)|vanishes|disappears|leaves)\\b)\\s+(?:\\w+ly\\s+)?(?:is|has|[a-z]+s)\\b|['’]s\\s+(?:[\\w-]+\\s+){0,2}?(?:head|tail|ears?|eyes|paws?|nose|muzzle|body|wings?|beak|chest)\\b)`, "i")), DOKUNULAN = tembel(() => new RegExp(`\\b(?:strok|hold|lift|pull|haul|hoist|cradl|carr|pet|hug|embrac|wrap|shield|feed|steer|rid|lead|pat|caress|scoop|rescu|free|grab|catch)(?:e?s|ies|ing|e|y)?\\s+(?:\\w+\\s+){0,2}?(?:the|a|an|his|her)\\s+${HAYVAN_ONU}(${YANDAKI_HAYVAN})${HAYVANLIK}|\\b(?:arms|hands|fingers|palms?|fingertips)\\s+(?:\\w+\\s+){0,3}?(?:around|on|against|over|under)\\s+the\\s+${HAYVAN_ONU}(${YANDAKI_HAYVAN})\\b${HAYVAN_ESYASI_DEGIL}`, "i"));
const YAKIN_KUYRUK = K.i`^((?:waist-up\s+|chest-up\s+)?(?:medium|close-?up|close)\b(?!\s+wide)[^.]*?),\s+the\s+whole\s+face\s+and\s+both\s+hands\s+in\s+the\s+frame`, BUYUK_DORTAYAK = K.i`^(?:horse|donkey|deer|calf|sheep)$`;
export const dokunulanHayvan = (metin, yan = []) => {
  for (const z of cumleler(metin)) {
    if (KAMERALI.test(z) || KADRAJ_DISI.test(z) || /^(?:Key object|(?:Second|Third) character)\b/.test(z)) continue;
    const ad = (z.match(HAYVAN_OZNE)?.[1] || z.match(DOKUNULAN)?.slice(1).find(Boolean) || "").toLowerCase();
    if (ad && !yan.some((y) => new RegExp(`\\b(?:${ad}|animal)\\b`, "i").test(y.ad) || y.insan === false)) return [{ ad, insan: false, dev: false }];
  }
  return [];
};
/** Yakın ve bel üstü çekimin kuyruğu da dokunulan hayvanı sayar; at ve geyik yakına sığmaz. */
export const yakindaHayvan = (metin) => { const [h] = dokunulanHayvan(metin); return h && !BUYUK_DORTAYAK.test(h.ad) ? cumleler(metin).map((z) => z.replace(YAKIN_KUYRUK, `$1, the whole face, both hands and the ${h.ad} in the frame`)).join(" ") : metin; };
// "The coarse tan fabric bunches against the dark brown leather of the horse's hoof" (102. deneme): toynak deri değildir, ata bot giydirir.
const DERI_TOYNAK = K.gi`\bthe\s+(?:[\w-]+\s+){0,2}?leather\s+of\s+(the\s+(?:horse|donkey|mule|camel|pony|ox)['’]s\s+(?:hoof|hooves|feet|foot|legs?))\b`;
export const deriToynak = (p) => (dolu(p) ? her(p, (m) => m.replace(DERI_TOYNAK, "$1")) : p);
// İki kişilik karede "The conqueror walks toward the philosopher": filozof kahramanın kendisidir ama tarifinde bu söz yok, üçüncü bir adam çizilebilir.
const ISIYLE_ANILAN = K.gi`\b(toward|towards|beside|behind|before|facing|around|near|at|to|over|against|by)\s+the\s+(?:(?:old|elderly|young|wise|reclining|seated|lying|aging)\s+)?(philosopher|inventor|scientist|engineer|captain|baker|teacher|farmer|fisherman|shepherd|explorer|painter|artist|scholar|watchmaker|blacksmith|carpenter|tailor|miller|gardener|sage|poet)\b(?!['’\w-])`;
export const isiyleAnilan = (p) => {
  const tarifler = [p?.karakter, p?.dunya, p?.ikinci?.ad, p?.ikinci?.tarif, p?.nesne?.ad].join(" ").toLowerCase(), ad = String(p?.ikinci?.ad || "").trim().toLowerCase();
  if (!dolu(p) || !ad || p.ucuncu?.ad || !/^(?:an?|the)\s/i.test(String(p.karakter || ""))) return p;
  const o = /\b(?:woman|girl)\b/i.test(turu(p.karakter)) ? "her" : "him";
  return her(p, (m) => cumleler(m).map((z) => (z.toLowerCase().startsWith(ad.replace(/^(?!the\b)(?:an?\s+)?/, "the ")) ? z.replace(ISIYLE_ANILAN, (t, e, is) => (tarifler.includes(is.toLowerCase()) ? t : `${e} ${o}`)) : z)).join(" "));
};
// "The peregrine falcon dives straight toward the camera" (198. deneme, denetim çizdi): önde büyüyen kuş adamın üstünü örttü. Dalan kuş sol üsttedir, adam onun arkasında açıkta kalır.
const DALAN_KUS = K.i`^(The\s+(?!(?:man|woman|boy|girl|child)\b)(?:[\w-]+\s+){1,3}?(?:\w+ly\s+)?(?:dives|flies|swoops|soars|glides|plunges|descends)\b[^.]*\btowards?\s+the\s+camera\b[^.]*)\.$`;
export const dalanKus = (p) => {
  const t = turu(p?.karakter);
  if (!dolu(p) || !KISI_TURU.test(t)) return p;
  const o = /\b(?:woman|girl|grandmother|lady|princess|queen)\b/i.test(t) ? "her" : "him";
  return her(p, (m) => (!/\b(?:he|she|his|her|him)\b/i.test(m) ? m : cumleler(m).map((c) => (DALAN_KUS.test(c) && !/\b(?:in\s+front\s+of|on\s+the\s+(?:left|right)|behind)\b/i.test(c) ? c.replace(DALAN_KUS, `$1, high on the left in front of ${o}.`) : c)).join(" ")));
};
// "The empty chair lies on the left" (220. deneme): yatan sandalye devrilmiş çizilir. Dik duran eşya durur; devrilen, kırılan, sökülen yatar.
const DIK_ESYA = K.gi`\b((?:the|an?)\s+(?:(?!(?:fallen|broken|overturned|toppled|collapsed|ruined|torn|shattered|capsized|uprooted|felled|cut|severed|crushed|wrecked|splintered)\b)[\w-]+\s+){0,4}?(?:chairs?|armchair|stools?|sofa|bench(?:es)?|tables?|workbench|desk|counter|cabinet|wardrobe|bookshelf|shelf|stove|oven|bed|cradle|fountain|well|waterwheel|stall|door|gate|window|staircase|stairs|tower|lighthouse|house|cottage|hut|trees?|saplings?|rosebush|scarecrow|signpost|mailbox|lamppost|statue|piano|easel|loom|clock tower|streetlamp))\s+lies?\s+(?=(?:on|at|to|in)\s+the\s+(?:far\s+)?(?:left|right|center|centre|middle|back|background|corner|foreground))`;
export const dikDuran = (p) => {
  if (!dolu(p)) return p;
  const kur = (m) => m.replace(DIK_ESYA, (_, ad) => `${ad} ${/s$/i.test(ad) && !/stairs?$/i.test(ad) ? "stand" : "stands"} `);
  const q = her(p, (m) => (m.search(DIK_ESYA) >= 0 ? kur(m) : m));
  return typeof p.dunya === "string" && p.dunya.search(DIK_ESYA) >= 0 ? { ...q, dunya: kur(p.dunya) } : q;
};
// "Ekmeği boş sandalyenin önüne bırakır" (aynı deneme): sandalyenin önünde masa yazılmayınca ekmek yere ya da oturağa konuyordu. Yiyecek küçük bir masaya konur, orada kalır.
const SANDALYE_ONU = K.u`(?<!\p{L})(?:sandalye|iskemle|koltuk|tabure)\p{L}*\s+önün(?:e|de)(?!\p{L})`, KONAN = K.i`\b(loaf|bread|plate|bowl|cup|glass|mug|cake|soup|meal|tray|teacup|dish)\b`, SANDALYE = K.i`\b(?:the|an?|his|her)\s+((?:[\w-]+\s+){0,2}?(?:chair|stool|armchair))\b`;
export const sandalyeMasasi = (p) => {
  if (!dolu(p)) return p;
  const ilk = p.sahneler.findIndex((x) => SANDALYE_ONU.test(String(x?.olay || "").toLocaleLowerCase("tr")) && KONAN.test(String(x?.prompt || "")) && SANDALYE.test(String(x?.prompt || "")));
  if (ilk < 0 || p.sahneler.some((x) => /\btable\b[^.]*\bchair\b|\bchair\b[^.]*\btable\b/i.test(String(x?.prompt || "")))) return p;
  const esya = p.sahneler[ilk].prompt.match(KONAN)[1].toLowerCase(), ad = p.sahneler[ilk].prompt.match(SANDALYE)[1];
  return her(p, (m, i) => {
    if (i < ilk || !SANDALYE.test(m) || !KONAN.test(m)) return m;
    const c = cumleler(m);
    return [c[0], i === ilk ? `A small wooden table stands right in front of the ${ad}, and the ${esya} is set down on it.` : `The ${esya} rests on the small wooden table right in front of the ${ad}.`, ...c.slice(1)].join(" ");
  });
};
// "He hauls the broken bridge rope hand over hand, legs wrapped tightly around the thick fibers, moving from right to left" (223. deneme): tek halat dik çiziliyor, adam havada oturuyordu; bir eli çantadayken üçüncü el çıktı.
// Çizimde doğru çıkan: üst üste gerili iki yatay halat, iki ayak alttakinde, iki el üsttekinde; çanta göğsüne bağlıdır, kamera yandan bakar.
const HALATTA = K.u`(?<!\p{L})(?:halat|ip)\p{L}*`, ASILI_GIDER = K.u`(?<!\p{L})(?:bacak\p{L}*\s+(?:\p{L}+\s+)?(?:dola|çaprazla|sar)\p{L}*|as[ıi]l[ıi](?!r)\p{L}*|tutunarak|sark\p{L}*)`, HALAT_OYNAR = K.u`(?<!\p{L})(?:halat|ip)\p{L}*\s+(?:\p{L}+\s+){0,3}?(?:çök|sallan|geril|titre|gıcırda)\p{L}*`;
const VARACAGI = K.i`\bthe\s+(?:[\w-]+\s+){0,2}?(?:village|town|far\s+(?:bank|shore|side)|opposite\s+(?:bank|shore|side)|house|hut|cabin|settlement)\s+(?:stands?|lies|sits|rises|is|waits)\s+on\s+the\s+(left|right)\b`;
const UCURUM = [K.i`\b(gorge|canyon|ravine|chasm|abyss|valley)\b`, K.i`\b(river|gap|pit)\b`], GERILI_IP = K.i`\bropes?\b.*\b(?:stretch|span|hang|runs?|cross|lead|connect|remain)`, IP_SARKAR = K.i`\b(?:ropes?\b.*\b(?:sag|dip|bow|droop|swing|sway|swung)\w*|hang(?:s|ing)?|dangl\w+|legs?)\b`;
export const halattaAsili = (p) => {
  if (!dolu(p)) return p;
  const olaylar = p.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr")), gider = olaylar.map((o, i) => HALATTA.test(o) && ASILI_GIDER.test(o) && /\brope\b/i.test(p.sahneler[i]?.prompt || "") && !/(?<!\p{L})(?:tırman|çık|in(?:er|iyor|en)|kuyu|bağla)\p{L}*/u.test(o));
  const bas = gider.indexOf(true), yer = UCURUM.map((u) => String(p.dunya || "").match(u)?.[1].toLowerCase()).find(Boolean) || (/(?<!\p{L})(?:boşluk|karşı|iki\s+yaka|uçurum)\p{L}*/u.test(olaylar[bas] || "") ? "gap" : "");
  if (bas < 0 || !yer) return p;
  const ayak = String(p.karakter || "").match(/\b(boots|shoes|sandals)\b/i)?.[1].toLowerCase() || "feet", esya = String(p.nesne?.ad || "").trim().split(/\s+/).at(-1).toLowerCase();
  const gerili = `Two thick hemp ropes are stretched level across the ${yer}, one above the other.`, d = cumleler(String(p.dunya || "")), g = d.findIndex((x) => GERILI_IP.test(x));
  // Halat yalnız geçildiği sahnede yazılır: dünyada yazılınca karşı kıyıdaki sahnede de geriliyordu (denetimin çizimi, 1 Ocak).
  if (g >= 0) d.splice(g, 1);
  const bagli = typeof p.nesne?.tarif === "string" && BAGLI_TARIF.test(p.nesne.tarif), boynunda = (onun) => `The ${esya} hangs from a strap around ${onun} neck.`;
  return her({ ...p, dunya: d.join(" ") || p.dunya, ...(bagli ? { nesne: { ...p.nesne, tarif: p.nesne.tarif.replace(BAGLI_TARIF, "").trim() } } : {}) }, (m, i) => {
    const c = cumleler(m), o = m?.match(/\b(He|She)\b/)?.[1], onun = o === "She" ? "her" : "his";
    if (!o || i < bas || !(gider[i] || (HALAT_OYNAR.test(olaylar[i]) && !/\b(?:ground|ledge|stands?|solid)\b/i.test(c[0])))) return m;
    const basili = `both ${ayak} on the lower rope, both hands gripping the upper rope`, kadraj = `Medium wide shot from the side, eye-level, both level ropes and ${onun} body whole in the frame.`;
    const govde = c.flatMap((x) => {
      if (/\b(?:shot|close-?up)\b/i.test(x) && KAMERALI.test(x)) return [];
      if (new RegExp(`^${o}\\b`).test(x) && /\brope\b/i.test(x)) return [];
      if (esya && new RegExp(`\\b${esya}\\b`, "i").test(x) && /\b(?:strapped|tied|secured|fastened|slung|buckled)\b[^.]*\b(?:chest|back|waist|shoulders?|belt|body)\b/i.test(x)) return [boynunda(onun)];
      // İki eli halattadır: çantayı tutmaz, çanta göğsüne bağlıdır. Cümlenin bakışı kalır.
      if (esya && new RegExp(`\\b(?:clutch|press|hold|hug|grip|cradl|squeez|guard|shield)\\w*\\b[^.]*\\b${esya}\\b`, "i").test(x)) { const bakis = x.match(/\b(?:look|star|gaz|glanc|peer)(?:ing|s|es)\s+(down\b[^,.]*)/i)?.[1]; return [boynunda(onun), ...(bakis ? [`${o} looks ${bakis}.`] : [])]; }
      return IP_SARKAR.test(x) ? [] : [x];
    });
    // "He crosses ... from left to right" bir ayağı boşlukta adım atarken çiziliyordu; ortada duran kişinin iki ayağı da halattadır.
    return [`${o} stops ${i === bas ? `halfway across the ${yer}` : "in the middle of the crossing"}, ${basili}.`, gerili, ...(bagli && !govde.some((x) => new RegExp(`\\b${esya}\\b`, "i").test(x)) ? [boynunda(onun)] : []), ...new Set(govde), kadraj].join(" ");
  });
};
// "He walks heavily inside the giant wooden wheel ... moving back in front of him at walking speed" (112. deneme): çarkın içinde yürüyen yerinde sayar, kamera ondan kaçınca çark dönmez, adam çarktan çıkar. Kamera yandan ve durur, çark bütün görünür.
const CARKTA = K.i`(?:^|[.!?]\s+|,\s+|\band\s+)(?:he|she|they)\s+(?:\w+ly\s+){0,2}(?:(?:keeps|continues)\s+)?(?:walk|strid|run|step|tread|march|pac)(?:e?s|ing|e)?\b(?!\s+(?:his|her|their|its|the|an?)\b)[^.,]{0,50}?\b(?:inside|in|within)\s+(?:the|a|an)\s+((?:(?!ferris|steering|of\b|front\b)[\w-]+\s+){0,3}?(?:water\s?wheel|treadwheel|treadmill|wheel))\b`;
export const carktaYuruyen = (p) => {
  if (!dolu(p) || !p.sahneler.some((x) => CARKTA.test(String(x?.prompt || "")))) return p;
  const q = her(p, (m) => {
    const ad = m.match(CARKTA)?.[1]?.toLowerCase();
    if (!ad) return m;
    const onun = /\b(?:she|her)\b/i.test(m) && !/\b(?:he|his)\b/i.test(m) ? "her" : "his";
    return [...cumleler(m).filter((c) => !(KAMERALI.test(c) && /\b(?:shot|close-?up)\b/i.test(c))), `Medium wide shot from the side, eye-level, the camera stays still, the ${ad} and ${onun} body whole in the frame.`].join(" ");
  });
  return typeof p.dunya === "string" ? { ...q, dunya: p.dunya.replace(/\b(the\s+(?:[\w-]+\s+){0,2}?(?:water\s?wheel|treadwheel|wheel))\s+(?:stands|sits|lies|is)\s+on\s+the\s+(?:left|right)\b/i, "$1 fills the middle of the room") } : q;
};
// "The hands of the villagers reach out from the right, grasping his wrist" (aynı deneme): yüzü yazılmayan elin bedeni yarım çizilir. Kapanışta yalnız verenle alan kalır.
const KALABALIK_EL = K.i`\b(?:(?:hands|arms)\s+of\s+(?:the\s+)?(?:[\w-]+\s+)?(?:villagers|neighbou?rs|people|crowd|townsfolk|rescuers|others|strangers)|(?:villagers|neighbou?rs|people|rescuers|strangers|others)['’]\s+(?:[\w-]+\s+)?(?:hands|arms))\b`;
export const kalabalikEli = (p) => {
  const ad = String(p?.ikinci?.ad || "").trim().replace(/^(?:the|an?)\s+/i, ""), esya = String(p?.nesne?.ad || "").trim().replace(/^(?:the|an?)\s+/i, "");
  if (!dolu(p) || !ad || !/\b(?:man|woman|boy|girl|lady|child)\b/i.test(`${ad} ${turu(p.ikinci.tarif)}`) || p?.ucuncu?.ad) return p;
  const cocuk = /\b(?:child|boy|girl)\b/i.test(`${ad} ${turu(p.ikinci.tarif)}`);
  return her(p, (m) => {
    const c = cumleler(m), k = c.findIndex((x) => KALABALIK_EL.test(x) && !/^(?:He|She)\b/.test(x)), o = m?.match(/\b(He|She)\b/)?.[1];
    if (k < 0 || !o || !new RegExp(`\\b${ad.split(/\s+/).at(-1).replace(/[^\w-]/g, "")}\\b`, "i").test(m)) return m;
    const ver = esya ? c.findIndex((x) => /^(?:He|She)\b/.test(x) && new RegExp(`\\b(?:hands|gives|offers|passes|holds|extends)\\b[^.]*\\b${esya.split(/\s+/).at(-1)}\\b`, "i").test(x)) : -1;
    if (ver < 0) return c.filter((_, i) => i !== k).join(" ");
    c[ver] = `${o} ${cocuk ? "kneels on one knee" : "stands"} right in front of the ${ad} and holds the ${esya} out with both hands. The ${ad} reaches for the ${esya} with both hands.`;
    return [c[ver], ...c.filter((x, i) => i !== k && i !== ver && !/\b(?:under|beneath|in)\s+(?:his|her)\s+(?:[\w-]+\s+)?(?:hands|palms|fingers)\b/i.test(x))].join(" ");
  });
};
// "threading a wooden shuttle through the loops" (222. deneme): mekik kol boyunda bir sopa çiziliyordu, "avuç kadar yassı iğne" de uzun çubuk çıktı. En temizi iğnesiz olanıdır: iki el gevşek ipi düğümler. Dokuma tezgâhının mekiği mekik kalır.
const AG_IGNESI = K.i`\b(?:shuttle|netting\s+needle|needle)s?\b`;
export const agIgnesi = (p) => {
  const metin = `${p?.dunya || ""} ${dolu(p) ? p.sahneler.map((x) => x?.prompt || "").join(" ") : ""}`;
  if (!dolu(p) || !/\b(?:net|nets|mesh)\b/i.test(metin) || !/\b(?:shuttle|netting\s+needle)\b/i.test(`${p.nesne?.ad || ""} ${metin}`) || /\b(?:loom|weft|warp)\b/i.test(metin)) return p;
  const esyasi = /\b(?:shuttle|needle)\s*$/i.test(p.nesne?.ad || "") ? { ...p, nesne: { ...p.nesne, ad: "the fishing net", tarif: "a large fishing net of coarse hemp twine with a wide square mesh" } } : p;
  return her(esyasi, (m) => {
    const c = cumleler(m), k = c.findIndex((x) => AG_IGNESI.test(x) && /^(?:He|She)\b/.test(x));
    if (!AG_IGNESI.test(m)) return m;
    const o = c[k]?.match(/^(?:He|She)/)?.[0], oturur = /\bsits?\b/i.test(c[k] || "") ? `${o} sits on a low stool. ` : "";
    const kalan = c.flatMap((x, i) => (i === k ? [`${oturur}${o} knots the loose twine of the ${/\btorn\b/i.test(metin) ? "torn " : ""}${/\bnets?\b/i.test(metin) ? "net" : "mesh"} with both hands.`] : AG_IGNESI.test(x) ? [] : [x]));
    return kalan.length ? kalan.join(" ") : m;
  });
};
// "His face is partially covered by a dusty cloth", aynı sahne "showing the whole face" diyor (225. deneme): ağzı burnu bezle örtülen kahraman her karede başka biri olur. Bez çenesine kadar çekilidir, yüzü açıktır.
// (61. deneme: "atın gözlerini kapatarak dumanların içinden geçer", üç sahnenin hiçbirinde atın gözü bağlı değildi: filmin bütün işi görünmüyordu. Bkz. gozuBagli.)
// Cerrah, kaynakçı, dalgıç maskesi ve yüzü hep örtülü olan karakter (ninja) kalır.
const YUZU_ORTULU = K.i`\b(?:his|her)\s+(?:[\w-]+\s+){0,2}?(?:face|mouth|nose|features)\b[^.,;]*?\b(?:covered|wrapped|hidden|masked|shielded|veiled|obscured)\s+(?:\w+ly\s+)?(?:by|with|behind|in|under|beneath)\s+(?:an?|the|his|her)\s+(?:(?!(?:with|and|of|in|under|through|by|from|to|an?|the|his|her)\b)[\w-]+\s+){0,3}?(cloth|scarf|fabric|bandana|rag|kerchief|shawl|headscarf|turban)\b|\b(?:an?|the|his|her)\s+(?:(?!(?:with|and|of|in|under|through|by|from|to|an?|the|his|her)\b)[\w-]+\s+){0,3}?(cloth|scarf|fabric|bandana|rag|kerchief|shawl|headscarf|turban)\s+(?:is\s+)?(?:\w+ly\s+)?(?:covers|covering|wrapped|pulled|tied|drawn|masks|masking|hides|hiding)\s+(?:\w+ly\s+)?(?:(?:up\s+)?(?:over|across|around)\s+)?(?:his|her)\s+(?:[\w-]+\s+){0,2}?(?:face|mouth|nose)(?:\s+and\s+(?:nose|mouth))?\b`;
// "Runs through the smoke with a wet cloth tied over his mouth" (denetim, #991): dumanda ağzını ıslak bezle kapatmak olayın kendisidir. Kum fırtınasında yüzünü örten (225. deneme) ise her karede başka biri olurdu, o açık kalır.
const YUZUNU_ORTER = K.u`(?<!\p{L})(?:(?:ağ[ıi]?z|burn|burun)\p{L}*\s+(?:\p{L}+\s+){0,4}?(?:kapa|ört|bağla|sar|tut)|ıslak\s+(?:bez|mendil|havlu|atkı|kumaş)|maske|peçe|duman|yangın|toz\s+bulut)\p{L}*`, DUMANDA = K.i`\b(?:smoke|smoky|fumes|burning\s+(?:house|building|barn|room|hut|village|forest|cabin|stable)|(?:wet|damp|soaked)\s+(?:cloth|scarf|rag|towel|bandana|handkerchief))\b`;
export const ortuluYuz = (p) => {
  const k = String(p?.karakter || "");
  if (!dolu(p) || /\b(?:ninja|mask|masked|veil|balaclava|face\s+(?:covered|wrapped)|bandit|mummy|surgeon|robot)\b/i.test(k)) return p;
  const atki = /\b(scarf|shawl|bandana|kerchief|headscarf)\b/i.exec(k)?.[1].toLowerCase();
  return her(p, (m, i, s) => (YUZUNU_ORTER.test(String(s?.olay || "").toLocaleLowerCase("tr")) || DUMANDA.test(m) ? m : m.replace(YUZU_ORTULU, (x, a, b, at, tam) => {
    const onun = /\bher\b/i.test(x) ? "her" : "his", ad = atki || (a || b).toLowerCase(), bas = !at || /[.!?]\s+$/.test(tam.slice(0, at));
    return `${atki ? (bas ? buyuk(onun) : onun) : bas ? "A" : "a"} ${ad} ${at && /\bwith\s+$/i.test(tam.slice(0, at)) ? "" : "is "}pulled up to ${onun} chin`;
  })));
};
// "illuminating only ... the frayed ends of camel ropes. A heavy leather water bag hangs near the light's reach" (225. deneme): kopuk ip ucu ile tulum havada asılı duruyordu. İp devenin başındadır, tulum eyerindedir.
const HAYVANIN_IPI = K.i`\b(?:the\s+|some\s+)?(?:(?:frayed|loose|broken|dangling|torn|worn)\s+)?(?:ends?|pieces?|strands?|tips?|bits?)\s+of\s+(?:the\s+|an?\s+)?(camel|horse|donkey|mule|ox)s?(?:['’]s?)?\s+(?:lead\s+|leather\s+)?(?:ropes?|halters?|reins?|bridles?|harness(?:es)?)\b`;
const ASKIDA_KAP = K.i`^(An?|The)\s+((?:[\w-]+,?\s+){0,4}?(?:bag|waterskin|flask|sack|pouch|canteen|bundle))\s+(?:hangs|dangles|sways|swings)\s+(?:near|in|at|within|inside|through|beyond)\b[^.]*\b(?:light|glow|haze|dust|air|dark|darkness|storm|sand|fog|mist)\b[^.]*\.?$`;
// "He grips the frayed end of the camel rope", "ties pieces of horse harness together" (denetim, #991): elle tutulan, bağlanan ip işin kendisidir. Yalnız ışıkta görünen, kimsenin tutmadığı ip hayvanına verilir.
const IPI_TUTAR = tembel(() => new RegExp(`^(?![^.]*\\b(?:illuminat|reveal|show|light|lit|glow|visible|catch)\\w*\\b)|\\b(?:he|she|they|hands?|fingers|fist)\\b[^.]*\\b(?:grip|hold|grab|grasp|clutch|tie|tying|knot|pull|tug|cut|splic|braid|mend|repair|fix|stitch|sew|wrap|loop|pick|take|taking|drop|untie|lift|examin|inspect|touch|rub|twist|join|gather)\\w*\\b[^.]*${HAYVANIN_IPI.source}`, "i"));
export const hayvaninEsyasi = (p) => (!dolu(p) ? p : her(p, (m) => {
  const ip = IPI_TUTAR.test(cumleler(m).find((z) => HAYVANIN_IPI.test(z)) || "") ? undefined : m.match(HAYVANIN_IPI)?.[1].toLowerCase(), var_ = ip || cumleler(m).filter((x) => !ASKIDA_KAP.test(x)).join(" ").match(/\b(camel|horse|donkey|mule)\b/i)?.[1].toLowerCase();
  const tam = ip && new RegExp(`\\b(?:the|an?|one|his|her)\\s+(?:[\\w-]+\\s+){0,2}?${ip}\\b(?!\\s+(?:lead\\s+|leather\\s+)?(?:rope|halter|rein|bridle|harness))`, "i").test(m.replace(HAYVANIN_IPI, ""));
  const q = ip ? m.replace(HAYVANIN_IPI, tam ? `the ${ip}'s rope halter` : `${ip === "ox" ? "an" : "a"} ${ip} standing in a rope halter`) : m;
  return !var_ ? q : cumleler(q).map((x) => x.replace(ASKIDA_KAP, (_, a, ad) => `${a} ${ad} hangs from the ${var_}'s saddle.`)).join(" ");
}));
// Dizine serdiği ağ sonraki sahnede de dizindedir: düğme ağdan düşerken balıkçı ayakta çiziliyordu (222. deneme).
export const dizindeKalir = (p) => {
  if (!dolu(p)) return p;
  let serili = "";
  return her(p, (m, i, x) => {
    const y = m?.match(/\bthe\s+((?:[\w-]+\s+){0,2}?(?:net|carpet|rug|quilt|sail|blanket))\s+(?:is\s+)?spread\s+across\s+(?:his|her)\s+knees\b/i)?.[1];
    if (y) { serili = y; return m; }
    const o = m?.match(/^(He|She)\b/)?.[1], son = serili.split(/\s+/).at(-1);
    if (!serili || !o || /\b(?:knees?|lap|thighs?|kneels?|outside|door|runs?|walks?|stands?|rises|boat|deck|shore)\b/i.test(m) || !new RegExp(`\\b(?:${son}${son === "net" ? "|mesh" : ""})\\b`, "i").test(m) || /(?<!\p{L})(?:kalk|ayağa|koş|çık|yürü|dışarı)\p{L}*/u.test(String(x?.olay || "").toLocaleLowerCase("tr"))) return m;
    return `${o} sits on the low stool with the ${serili} across ${o === "She" ? "her" : "his"} knees. ${m}`;
  });
};
// "Key object: the single lantern" (225. deneme): eşyanın adı "tek fener" olunca modele sayı değil ad gider. Eşya gerecinin adıyla anılır. "A metal bicycle with a black leather seat" deri bisiklet değildir (295. deneme): gereç adın önündeki ya da "made of" ardındaki sözdür.
const GEREC = K.i`\b(brass|copper|wooden|iron|silver|golden|leather|glass|clay|stone|tin|steel|bronze|woollen|paper)\b`;
export const tekEsya = (p) => {
  const ad = String(p?.nesne?.ad || ""), es = ad.match(/^((?:the|an?)\s+)?(?:single|lone|sole|solitary|only)\s+(.+)$/i);
  if (!dolu(p) || !es) return p;
  const t = String(p.nesne.tarif || ""), govde = [t.split(/\b(?:with|whose|and|featuring|covered|wrapped|showing|bearing)\b|[,;.]/i)[0], ...(t.match(/\b(?:made|carved|forged|cut|cast|woven|sewn)\s+(?:of|from|in|out\s+of)\s+(?:[\w-]+\s+){0,3}[\w-]+/gi) || [])].join(" "), gerec = GEREC.test(es[2]) ? "" : govde.match(GEREC)?.[1].toLowerCase() || "", yeni = `${gerec ? `${gerec} ` : ""}${es[2]}`, r = new RegExp(`\\b(?:single|lone|sole|solitary|only)\\s+${es[2].replace(/[^\w\s-]/g, "")}\\b`, "gi");
  return her({ ...p, nesne: { ...p.nesne, ad: `${es[1] || ""}${yeni}`, tarif: t.replace(r, es[2]) }, dunya: typeof p.dunya === "string" ? p.dunya.replace(r, yeni) : p.dunya }, (m) => m?.replace(r, yeni));
};
// "a thin translucent monofilament line, nearly invisible" (214. deneme): görünmeyen ana eşya çizilemez; ince ve soluktur ama ışığı yakalar. Hayalet, görünmez adam ve cam eşya bunun dışındadır.
const GORUNMEZ = K.gi`,?\s*(?:and\s+)?(?:nearly|almost|barely|virtually|practically|hardly)\s+(?:invisible|visible|transparent|seen)\b`, INCE_IP = K.i`\b(?:line|thread|wire|string|cord|web|strand|filament|rope)\s*$`;
export const gorunenIp = (p) => {
  const t = p?.nesne?.tarif;
  if (!dolu(p) || typeof t !== "string" || !INCE_IP.test(String(p.nesne.ad || ""))) return p;
  const acik = (x) => (typeof x === "string" ? x.replace(GORUNMEZ, ", catching the light").replace(/\b(?:translucent|transparent|clear|invisible)\s+(?=(?:[\w-]+\s+){0,2}?(?:line|thread|wire|string|cord|web|strand|filament|rope)\b)/gi, "pale ") : x);
  return acik(t) === t && !p.sahneler.some((x) => acik(x?.prompt) !== x?.prompt) ? p : her({ ...p, nesne: { ...p.nesne, tarif: acik(t).replace(/\b(pale)\s+((?:[\w-]+\s+)*)\1\b/gi, "$1 $2").replace(/^\s*,\s*/, "") } }, acik);
};
// "strapped tightly to his chest" tarifi, ilacın köylüye uzatıldığı sahneye de giriyordu (223. deneme): elden ele geçen eşyanın tarifinde bağlı olduğu yer yazılmaz.
const BAGLI_TARIF = K.i`,?\s*(?:and\s+)?(?:strapped|slung|tied|fastened|secured|worn|hanging|buckled)\s+(?:\w+ly\s+)?(?:to|across|around|over|on|from)\s+(?:his|her)\s+(?:chest|back|waist|shoulders?|belt|neck|wrist|hip)\b`;
export const bagliEsya = (p) => {
  const ad = String(p?.nesne?.ad || "").trim().split(/\s+/).at(-1), t = p?.nesne?.tarif;
  if (!dolu(p) || !ad || typeof t !== "string" || !BAGLI_TARIF.test(t)) return p;
  const verir = new RegExp(`\\b(?:hands\\s+over|offers|gives|passes|places|puts|sets|lays|holds\\s+out|hands)\\b[^.]{0,40}\\b${ad}\\b`, "i");
  const sade = t.replace(BAGLI_TARIF, "").trim(), bag = t.match(BAGLI_TARIF)[0].replace(/^,?\s*(?:and\s+)?/, ""), veren = p.sahneler.findIndex((x) => verir.test(x?.prompt || "")), geciyor = new RegExp(`\\b${ad}\\b`, "i");
  // Üstüne bağlı eşya, adı geçmeyen sahnede de üstündedir; yoksa çanta ikinci sahnede birden belirir.
  const q = her(p, (m, i) => (geciyor.test(m) || (veren >= 0 && i > veren) || !/\b(?:He|She)\b/.test(m) ? m : cumleler(m).toSpliced(1, 0, `${buyuk(p.nesne.ad.trim().replace(/^(?!the\b)/i, "the "))} is ${bag}.`).join(" ")));
  return veren >= 0 && sade.split(/\s+/).length >= 4 ? { ...q, nesne: { ...p.nesne, tarif: sade } } : q;
};
// "Microscopic salt spray clings to the pouch" (223. deneme, nehir kanyonu): gözle görülmeyen şey çizilmez, denizi olmayan yerde tuz uçuşmaz.
const DENIZLI = K.i`\b(?:sea|ocean|beach|harbou?r|port|coast\w*|seashore|ship|boat|deck|lighthouse|pier|dock|island|saltwater|marine|tide\w*|surf|waves?)\b`;
export const gozleGorulen = (p) => {
  if (!dolu(p)) return p;
  const deniz = DENIZLI.test(`${p.dunya || ""} ${p.karakter || ""} ${p.sahneler.map((x) => `${x?.yer || ""}`).join(" ")}`);
  const yer = `${p.dunya || ""} ${p.sahneler.map((x) => `${x?.yer || ""} ${x?.prompt || ""}`).join(" ")}`, uzay = /\b(?:space\w*|galax\w*|astronaut\w*|planet\w*|cosm\w*|nebula\w*|rocket\w*|orbit\w*|telescope)\b/i.test(yer), buzlu = /\b(?:ice|frozen|icy)\b/i.test(yer);
  const delik = (m) => (uzay || typeof m !== "string" ? m : m.replace(/\b(?:black|dark)\s+hole\b/gi, buzlu ? "hole of dark water" : "deep dark opening"));
  return her({ ...p, dunya: delik(p.dunya) }, (m) => {
    // "The dog clings to the edge of the black hole" (224. deneme, göl buzu): uzay dışında bu söz gökteki kara deliği çizdirir.
    const y = delik(m).replace(/\b(M|m)icroscopic\b/g, (_, h) => (h === "M" ? "Tiny" : "tiny"));
    return deniz || DENIZLI.test(m) ? y : y.replace(/\b(?:(T|t)iny\s+)?(S|s)alt(?:y)?\s+spray\b/g, (_, t, h) => (t === "T" || (!t && h === "S") ? "Fine water spray" : "fine water spray"));
  });
};
// Göl buzunda kalan köpek (224. deneme): kurtaran daha buza çıkarken "soaked" yazılmıştı, köpek "distant dog" diye yalnız bakışta geçiyor, kamera da ona sırtını dönüyordu; ikinci karede köpek deliğin dışındaydı.
// Buzdaki kurtarmada kurtaran kurudur ve yatar, canlı deliktedir: başı ve ön ayakları (çocuğun kolları) buzun kenarında görünür, kamera ikisini yandan alır.
const BUZDA_KALAN = "dog|puppy|cat|kitten|deer|fawn|doe|horse|foal|calf|cow|goat|lamb|sheep|fox|wolf|bear cub|cub|moose|boy|girl|child", SU_DELIGI = K.i`\b(?:hole\s+(?:of\s+dark\s+water|in\s+the\s+ice)|(?:broken|open|cracked)\s+(?:hole|ice))\b`;
const BUZDA_TUTAR = K.i`\b(?:grips?|grabs?|grasps?|catch(?:es)?|seizes|pulls|hauls|drags|lifts|clutches|hooks)\b`, BUZDA_SURUNUR = K.i`\b(?:crawls?|slides?|inches|creeps?|lies|lying|wriggles|edges)\b`, KIYIDA = K.i`\b(?:shore\w*|bank|home|house|cabin|fire|snowy\s+ground|solid\s+ground|grass)\b`;
export const buzdaKalan = (p) => {
  if (!dolu(p) || !/\b(?:ice|icy|frozen)\b/i.test(p.dunya || "") || !SU_DELIGI.test(`${p.dunya} ${p.sahneler.map((x) => x?.prompt || "").join(" ")}`)) return p;
  const ad = p.sahneler.map((x) => (x?.prompt || "").match(new RegExp(`\\bthe\\s+(?:[\\w-]+\\s+){0,2}?(${BUZDA_KALAN})\\b`, "i"))?.[1]).find(Boolean)?.toLowerCase();
  if (!ad || !/\b(?:man|woman|boy|girl)\b/i.test(turu(p.karakter)) || new RegExp(`\\b${ad}\\b`, "i").test(turu(p.karakter))) return p;
  const kadin = /\b(?:woman|girl)\b/i.test(turu(p.karakter)), [o, onu] = kadin ? ["she", "her"] : ["he", "him"], cocuk = /^(?:boy|girl|child)$/.test(ad), on = cocuk ? "both arms" : "both front paws".replace("paws", /^(?:deer|fawn|doe|horse|foal|calf|cow|goat|lamb|sheep|moose)$/.test(ad) ? "legs" : "paws");
  const tutan = new RegExp(`${BUZDA_TUTAR.source}\\s+(?:onto\\s+)?(?:the\\s+)?(?:[\\w-]+,?\\s+){0,3}?${ad}\\b`, "i");
  if (!p.sahneler.some((x) => tutan.test(x?.prompt || ""))) return p; // buz balıkçısının yanındaki köpek delikte değildir
  const merdiven = p.sahneler.some((x) => /\bladder\b/i.test(x?.prompt || "")) ? "the ladder" : "the ice";
  return her(p, (m) => {
    const c = cumleler(m), ilk = c[0] || "", n = c.findLastIndex((z) => /\b(?:shot|close-?up)\b/i.test(z));
    if (KIYIDA.test(ilk) || !new RegExp(`^(?:[^.]*?\\b)?${o}\\b`, "i").test(ilk) || n < 1) return m;
    const tutar = tutan.test(ilk);
    if (!tutar && !BUZDA_SURUNUR.test(ilk)) return m;
    const kuru = ilk.replace(/^(?:Soaked|Drenched|Wet)(?:\s+(?:and|to)\s+[\w-]+)*,\s+/i, ""), govde = c.slice(1, n).filter((z) => !SU_DELIGI.test(z) && !new RegExp(`^The\\s+${ad}['’]s\\s+(?:wet\\s+)?(?:fur|coat|hair)\\b`, "i").test(z)).map((z) => z.replace(new RegExp(`\\b(?:distant|faraway)\\s+(?=${ad}\\b)`, "gi"), ""));
    const bas = !tutar ? buyuk(kuru) : BUZDA_SURUNUR.test(kuru) ? buyuk(kuru) : `Lying face-down on ${merdiven}, ${kuru.replace(new RegExp(`^${o}\\s+(?:reaches\\s+[^,.]{3,40}?\\s+and\\s+)?`, "i"), `${o} `)}`;
    const yeri = tutar ? `The ${ad} is halfway out of the hole of dark water, chest and ${on} on the ice, soaking wet.` : `Just ahead of ${onu} the ${ad} is in the hole of dark water, only its wet head and ${on} above the edge of the ice, looking at ${onu}.`.replace(/\bits\b/, cocuk ? (ad === "girl" ? "her" : "his") : "its");
    return [bas, yeri, ...govde, `${tutar ? "Three-quarter front medium wide shot" : "Medium wide shot from the side"}, low above the ice, gentle push-in, ${onu} and the ${ad} both clearly in the frame.`].join(" ");
  });
};
// "A man in his late 60s ... around his neck. A scruffy street dog with coarse tan fur" (211. deneme): köpek kahramanın tarifinde, "ikinci" boştu. Tarif her kareye girer, köpek onu arayan bekçinin yanında dururdu;
// kod da ona hazır bir tarif ekleyince filmde iki ayrı köpek oluyordu. Tarifte kendi cümlesiyle anlatılan ikinci canlı "ikinci" alanına geçer, yalnız geçtiği sahnede çizilir.
const CANLI_SOZU = "man|woman|boy|girl|child|toddler|lady|dog|puppy|hound|cat|kitten|horse|foal|donkey|mule|goat|sheep|lamb|cow|calf|bull|ox|camel|wolf|fox|bear|cub|deer|fawn|rabbit|hare|parrot|crow|raven|seagull|gull|pigeon|dove|sparrow|owl|eagle|hawk|falcon|stork|swan|goose|duck|hen|rooster|bird|penguin|seal|dolphin|whale|turtle|tortoise|lion|lioness|tiger|leopard|elephant|monkey|baboon|snake|squirrel|hedgehog|mouse|rat|pig|boar|robot|dragon";
const CANLI_CUMLESI = tembel(() => new RegExp(`^An?\\s+(?:(?!(?:with|in|on|of|and|wearing|whose|that|pair|statue|toy|plush|stuffed|wooden|carved|painted|photo|picture)\\b)[\\w'-]+,?\\s+){0,5}?(${CANLI_SOZU})(?=\\s*(?:,|\\s(?:with|in|wearing|whose|of|standing|about|around)\\b))`, "i"));
export const ayriCanli = (p) => {
  if (!dolu(p) || typeof p.karakter !== "string" || p.ikinci?.ad || p.ikinci?.tarif || p.ucuncu?.ad || p.ucuncu?.tarif) return p;
  const c = p.karakter.match(/[^.!?]+(?:\.\d[^.!?]*)*[.!?]*\s*/g) || [], ilk = c[0]?.match(CANLI_CUMLESI)?.[1]?.toLowerCase();
  const oteki = ilk ? c.map((z, i) => [z.trim(), i, z.match(CANLI_CUMLESI)?.[1]?.toLowerCase()]).filter(([, i, ad]) => i > 0 && ad && ad !== ilk) : [];
  if (oteki.length !== 1) return p;
  const [z, i, ad] = oteki[0], tarif = z.replace(/[.!?;,\s]+$/, "");
  // Tarifin sonraki cümlesi ("It wears a red collar") o canlınındır, birlikte gider.
  const sonraki = c[i + 1] && /^(?:It|Its)\s/.test(c[i + 1]) && !/^(?:child|toddler)$/.test(ilk) ? c[i + 1].trim() : "";
  if (tarif.split(/\s+/).length < 6 || !p.sahneler.some((x) => new RegExp(`\\b${ad}\\b`, "i").test(x?.prompt || ""))) return p;
  return { ...p, karakter: c.filter((_, n) => n !== i && !(sonraki && n === i + 1)).join("").trim(), ikinci: { ad: `the ${ad}`, tarif: sonraki ? `${tarif}. ${sonraki}` : tarif } };
};
// "dumanın içinden çıkan devasa insan yüzüne doğru geri çekilir" ama karede yalnız duman; finalde "a colossal blue spirit" tarifsiz (217. deneme): lambadan çıkan, izleyenin beklediği tek şeydir, her karede aynı bedenle görünür.
// "Dedenin ruhu huzur bulur", "çıkan ışık dev bir el gölgesi yapar", "çıkan mektubu okur, ruhu hafifler", "Cin Ali" (984 denetimi) lambadan çıkan varlık değildir.
const KABINDAN = "(?:lambadan|kandilden|şişeden|dumandan|(?:lambanın|kandilin|şişenin|dumanın|dumanların)\\s+(?:içinden|ağzından|ucundan|arasından))", CIKAN = "(?:çık|yüksel|belir|fışkır)\\p{L}*", CIN = "(?:cin(?!\\s+ali)(?:i|in|ini|ine|e|den)?|ruh(?:un|a|tan)?)", DEV_VARLIK = "(?:dev|devasa|kocaman)\\s+(?:\\p{L}+\\s+){0,2}?(?:yüz(?:ü|üne|ünü)?|adam|varlık|yaratık|figür|beden)";
const DUMAN_RUHU = tembel(() => new RegExp(`(?<!\\p{L})${KABINDAN}\\s+(?:\\p{L}+\\s+){0,4}?${CIKAN}(?:(?!ışık|gölge)[^.,]){0,50}?(?<!\\p{L})(?:${CIN}|${DEV_VARLIK})(?!\\p{L})(?!\\s+gölge)|(?<!\\p{L})(?:lamba|kandil|şişe)nın\\s+(?:cini|ruhu)(?!\\p{L})|(?<!\\p{L})(?:${CIN}|${DEV_VARLIK})\\s+(?:\\p{L}+\\s+){0,3}?${KABINDAN}\\s+(?:\\p{L}+\\s+){0,2}?${CIKAN}|(?<!\\p{L})${KABINDAN}\\s+(?:(?!ışık|gölge)\\p{L}+\\s+){0,4}?(?:${CIN}|${DEV_VARLIK})\\s+(?:\\p{L}+\\s+){0,2}?${CIKAN}`, "u"));
const RUH_TR = K.u`(?<!\p{L})(?:cin(?:i|in|ini|ine|e|den|le)?|ruh(?:u|un|unu|una|a|tan|la)?|dev(?:asa|i|in|e)?)(?!\p{L})`, RUH_EN = K.gi`\b(?:an?|the)\s+(?:[\w-]+,?\s+){0,3}?(?:spirit|genie|djinn|jinn|(?:face|figure|giant|man)\s+(?:(?:made|formed|shaped)\s+)?(?:of|from|in)\s+(?:the\s+)?(?:[\w-]+\s+)?smoke|smok(?:y|e)\s+(?:face|figure|giant))\b`;
export const lambaRuhu = (p) => {
  if (!dolu(p)) return p;
  const olay = p.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr")), ilk = olay.findIndex((x) => DUMAN_RUHU.test(x));
  const kisiler = [p.ikinci, p.ucuncu].filter((y) => y?.ad), yazili = kisiler.find((y) => /\b(?:spirit|genie|djinn|jinn|ghost|smoke)\b/i.test(`${y.ad}`));
  if (ilk < 0 || (!yazili && kisiler.length > 1)) return p;
  const metin = p.sahneler.map((x) => String(x?.prompt || "")).join(" "), ad = yazili ? `the ${String(yazili.ad).replace(/^(?:the|an?)\s+/i, "")}` : /\b(?:genie|djinn|jinn)\b/i.test(metin) ? "the genie" : "the smoke spirit";
  const renk = metin.match(/\b(blue|purple|violet|green|golden|white|gr[ae]y|red|pink|silver|turquoise|black)\s+(?:smoke|spirit|mist|vapou?r|genie)\b/i)?.[1].toLowerCase() || "blue", ust = ad.replace(/^the/, "The"), kap = /\b(?:bottle|flask)\b/i.test(metin) && !/\blamp\b/i.test(metin) ? "bottle" : "lamp";
  const q = her(p, (m, i) => {
    if (i < ilk || (i > ilk && !RUH_TR.test(olay[i]) && !RUH_EN.test(m))) return m;
    RUH_EN.lastIndex = 0;
    let c = cumleler(m.replace(RUH_EN, (t) => (/^[AT]/.test(t) ? ust : ad)));
    const onu = /\b(?:she|her)\b/i.test(c[0]) && !/\b(?:he|his)\b/i.test(c[0]) ? "her" : "him", o = onu === "her" ? "She" : "He", kendi = onu === "her" ? "Her" : "His";
    if (!c.some((z) => z.toLowerCase().includes(ad))) c = [c[0], `${ust} rises from the ${kap} and looms over ${onu}, looking down.`, ...c.slice(1)];
    // "He stands enveloped by the spirit" ama olay "sarıp yükseltir": ayağı yerdeyse yükselmemiştir.
    if (/(?<!\p{L})(?:yükselt|havaya\s+kaldır|havalandır|kaldırıp)\p{L}*/u.test(olay[i]) && !/\b(?:lifts?|lifted|raises?|raised|off\s+the\s+ground|in\s+the\s+air|carries)\b/i.test(c.join(" "))) c = [c[0].replace(/^(?:He|She)\s+stands\b/, `${o} is lifted high${/\benveloped\b/i.test(c[0]) ? "," : ", held"}`), `${kendi} boots are off the ground, held up by ${ad}'s two large smoke hands.`, ...c.slice(1)];
    return c.map((z) => (KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z) ? `Medium wide shot, eye-level, gentle push-in, ${onu} and ${ad} both whole in the frame.` : z)).join(" ");
  });
  const tarif = `a colossal man with smoky ${renk} skin, broad bare shoulders, a short beard and calm pale eyes, below the waist only ${renk} smoke trailing from the ${kap}`;
  return yazili ? q : p.ikinci?.ad ? { ...q, ucuncu: { ad, tarif } } : { ...q, ikinci: { ad, tarif } };
};
// "iki komşu hızla koşar" ama karede yalnız "the first neighbor" (109, 112, 116, 122, 123, 124. denemeler): ikisi de tarifliyken sahnede anılmayan öteki, söz "iki komşu" dediği hâlde yoktu, son sahnede birden çıkıyordu.
const IKI_ES = K.u`(?<!\p{L})iki\s+(?:\p{L}+\s+)?(?:komşu|köylü|işçi|asker|çırak|balıkçı|muhafız|kurtarıcı|itfaiyeci)(?!\p{L}*[dt][ae]n\s+(?:biri|birisi|yalnız|sadece|tek))\p{L}*`, ES_AD = K.i`\b(neighbou?r|villager|worker|soldier|apprentice|fisherman|guard|rescuer|firefighter)\b`;
export const ikisiBirden = (p) => {
  const a = String(p?.ikinci?.ad || "").trim(), b = String(p?.ucuncu?.ad || "").trim(), es = a.match(ES_AD)?.[1]?.toLowerCase();
  if (!dolu(p) || !es || b.match(ES_AD)?.[1]?.toLowerCase() !== es) return p;
  const the = (x) => `the ${x.replace(/^(?:the|an?)\s+/i, "")}`, yazili = (x, m) => m.toLowerCase().includes(the(x).toLowerCase());
  return her(p, (m, i, x) => {
    if (!IKI_ES.test(String(x?.olay || "").toLocaleLowerCase("tr")) || yazili(a, m) === yazili(b, m) || new RegExp(`\\b(?:two|both)\\s+(?:[\\w-]+\\s+)?${es}|\\b${es}s\\b`, "i").test(m)) return m;
    const [var_, yok] = yazili(a, m) ? [a, b] : [b, a], c = cumleler(m), k = c.findIndex((z) => z.toLowerCase().includes(the(var_).toLowerCase()) && !KAMERALI.test(z));
    if (k < 0) return m;
    const gelir = /\b(?:runs?|running|rush(?:es|ing)?|hurr(?:y|ies|ying))\b/i.test(c[k]) ? "runs in" : /\b(?:approach(?:es|ing)?|walks?|walking|comes?|coming|arriv(?:es?|ing)|steps?|enters?)\b/i.test(c[k]) ? "walks in" : c[k].match(/\b(kneels|sits|crouches)\b/i)?.[1].toLowerCase() || (/\b(?:lifts?|pulls?|pushe?s?|digs?|carr(?:y|ies)|haul|hold|drag|heav|clear)\w*\b/i.test(c[k]) ? "helps" : "stands");
    const son = c.findLastIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z)), n = son > 0 ? son : c.length; // sona yazılır: araya girince ardından gelen "He reaches out" ötekine geçer
    return [...c.slice(0, n), `T${the(yok).slice(1)} ${gelir} right ${/in$/.test(gelir) ? "behind" : "beside"} ${the(var_)}.`, ...c.slice(n)].join(" ");
  });
};
// "Dağda yürüyen iki kardeş ... koşmaya başlar", söz "küçük kardeşin bileğini bırakmadı!", ama karede yalnız büyük kardeş koşuyordu (375. deneme): olayın öznesi ikisiyse ve filmde tek yan kişi varsa o da yanındadır.
const IKI_OZNE = K.u`^(?:\p{L}+\s+){0,4}?iki\s+(?:\p{L}+\s+)?(?:kardeş|arkadaş|dost|sevgili|çocuk|kafadar|yoldaş|kuzen|yolcu)(?!\p{L}*[dt][ae]n\s+(?:biri|birisi|yalnız|sadece|tek|büyü|küçü))(?:ler|lar)?(?=[\s,])`, EL_ELE = K.u`(?<!\p{L})(?:bile[kğ]\p{L}*|el\s+ele|elini|elinden|elleri)(?!\p{L})`;
export const ikisiOzne = (p) => {
  const yan = String(p?.ikinci?.ad || "").trim().replace(/^(?:the|an?)\s+/i, ""), t = turu(p?.karakter);
  if (!dolu(p) || !yan || p.ucuncu?.ad || !t || !KISI_TURU.test(t) || !/\b(?:man|woman|boy|girl|child|brother|sister|friend|son|daughter)\b/i.test(`${yan} ${p.ikinci.tarif || ""}`)) return p;
  const onu = /\b(?:woman|girl|lady)\b/i.test(t) ? "her" : "him", son = yan.split(/\s+/).pop().replace(/[^\w-]/g, "");
  return her(p, (m, i, x) => {
    if (!son || !IKI_OZNE.test(String(x?.olay || "").toLocaleLowerCase("tr")) || new RegExp(`\\b(?:${son}s?|they|them|their|both|two|brothers|sisters|siblings|friends|together)\\b`, "i").test(m)) return m;
    const c = cumleler(m), k = c.findIndex((z) => !KAMERALI.test(z) && /\b(?:he|she)\s+[a-z]+/i.test(z)), cekim = c.findIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z));
    if (k < 0) return m;
    const is = c[k].match(/\b(runs?|walks?|climbs?|sits|kneels|crouches|swims|rides|dances|crawls)\b/i)?.[1].toLowerCase(), yapar = is ? `${is.replace(/s$/, "")}${is.startsWith("crouch") ? "" : "s"}`.replace(/^dances?$/, "dances").replace(/^crouche?$/, "crouches") : "stays";
    const ek = `The ${yan} ${yapar} right beside ${onu}${EL_ELE.test(`${x?.olay || ""} ${x?.seslendirme || ""}`.toLocaleLowerCase("tr")) ? ", holding hands" : ""}.`, n = cekim > k ? cekim : c.length;
    return [...c.slice(0, n), ek, ...c.slice(n)].join(" ");
  });
};
// "wearing a faded navy work shirt with a single amber stripe on the left cuff" (canlı clbi6f7x): kolları sıvalı gömlekte kol ağzındaki ince iz her karede başka yere çizildi (bir koluna, sonra öteki dirseğine). Ayırt edici renk
// uzaktan seçilen yere, yakaya ya da göğse, geniş yazılır. Konu kolu, pazubandı anlatıyorsa kalır.
const KOL_AGZI = K.gi`\b(?:an?|one)\s+(?:single\s+|lone\s+)?(?:(?:small|thin|narrow|slim|bright|vivid|faint|distinct(?:ive)?)\s+)*((?:(?:bright|deep|pale|dark|burnt|mustard|cobalt|brick|rust|olive|navy|forest|sky|muted)[\s-]+)?(?:amber|red|blue|green|yellow|orange|violet|purple|teal|turquoise|crimson|scarlet|white|gold(?:en)?|mustard|cobalt|rust|ochre|copper|pink|maroon|cyan|lavender|indigo))\s+(?:stripe|band|patch|trim|line)\s+(?:on|around|along|down|across|at|near)\s+(?:the|his|her|its|one)\s+(?:(?:left|right|upper|lower|shirt|jacket|coat|tunic)\s+)*(?:cuffs?|sleeves?|wrists?|forearms?|elbows?)\b`;
export const kolAgziIzi = (p, konu = "") => {
  if (typeof p?.karakter !== "string" || /(?<!\p{L})(?:kol(?:u|luk|unda|undaki)?(?!\p{L})|manşet|pazubant|pazubend|bileğ|bile[kğ]lik)/u.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const ortulu = /\b(?:overalls|dungarees|apron|vest|waistcoat|coat|jacket|cloak|scarf|shawl|cardigan|robe)\b/i.test(p.karakter), yeni = p.karakter.replace(KOL_AGZI, (_, renk) => (ortulu ? `a wide ${renk} collar` : `one wide ${renk} stripe across the chest`).replace(/^a (?=[aeiou])/, "an "));
  return yeni === p.karakter ? p : { ...p, karakter: yeni };
};
// "the soaked cloth, a damp, feather-covered cloth, pale gray with a few brown hairs": sonda çıkacak kedinin ipucu diye beze kıl ve tüy yazılmış, bezin üstüne kocaman kuş tüyleri çizildi. Eşya kendi malzemesiyle anlatılır. Yastık, yuva, fırça,
// kürk ya da tüyü konunun andığı eşya kalır.
const TUYLU_ESYA = K.gi`,?\s*(?:\b(?:with|and|bearing|showing|covered\s+(?:in|with)|dotted\s+with)\s+)(?:(?:an?|a\s+few|some|several|scattered|tiny|small|loose|stray|faint|short|fine|single)\s+)*(?:(?:brown|white|black|gr[ea]y|golden|orange|ginger|pale|dark|red)\s+)?(?:(?:cat|dog|animal|bird|kitten|puppy)\s+)?(?:hairs|feathers|(?:strands?|tufts?|clumps?)\s+of\s+(?:\w+\s+)?(?:fur|hair|feathers))\b(?:\s+(?:clinging|stuck|caught|puffing|floating|drifting|woven|tangled|poking)\s+[^,.;]*)?`, TUYLU_SIFAT = K.gi`,?\s*\b(?:feather|hair|fur)-covered,?\s+`;
export const tuysuzEsya = (p, konu = "") => {
  const ad = `${p?.nesne?.ad || ""}`, tr = `${konu} ${(Array.isArray(p?.sahneler) ? p.sahneler : []).map((x) => x?.olay || "").join(" ")}`.toLocaleLowerCase("tr");
  if (!dolu(p) || typeof p.nesne?.tarif !== "string" || /\b(?:pillow|nest|brush|broom|duster|hat|headdress|quill|arrow|wing|mask|doll|toy|teddy|fur|pelt|blanket|coat|mattress|costume|shuttlecock|fan)\b/i.test(ad) || /(?<!\p{L})(?:tüy|kıl(?!ı[cç])|kürk|yün|yuva|yastı|telek|saç)/u.test(tr)) return p;
  const sil = (x) => { const y = x.replace(TUYLU_SIFAT, " ").replace(TUYLU_ESYA, "").replace(/,\s*(?=,|$)/g, "").trim(); return y.split(/\s+/).length > 2 ? y : x; }, tarif = sil(p.nesne.tarif);
  return tarif === p.nesne.tarif ? p : her({ ...p, nesne: { ...p.nesne, tarif } }, (m) => cumleler(m).map((c) => (new RegExp(`\\b${ad.replace(/^(?:the|an?)\s+/i, "").split(/\s+/).pop().replace(/[^\w-]/g, "")}\\b`, "i").test(c) || /\bits\s+surface\b/i.test(c) ? sil(c).replace(/([^.!?])$/, "$1.") : c)).join(" "));
};
// "The hull steadies and the rising water recedes back into the sea": kayığın içine dolan su kendiliğinden denize dönmez.
const SU_CEKILIR = K.gi`\b(and\s+)?the\s+(?:rising\s+|deep\s+)?water\s+(?:slowly\s+)?(?:recedes|drains|flows|retreats|returns)\s+(?:back\s+)?(?:into|to)\s+the\s+(?:sea|ocean|lake|river)\b`;
export const suCekilmez = (p) => (dolu(p) && /\b(?:boat|hull|vessel|deck|raft)\b/i.test(`${p.dunya || ""} ${p.sahneler.map((x) => x?.prompt || "").join(" ")}`) ? her(p, (m) => m.replace(SU_CEKILIR, (x, ve) => `${ve || ""}${ve || /^t/.test(x) ? "the" : "The"} water inside the boat lies still`)) : p);
// Dünya metni her karede yazılır: "approaching storm with wind-blown dust" (249. deneme) yağmur bastırdığında da, dindiğinde de tozlu ve yağmursuz bir gök çizdirir. Yağış filmin içinde başlıyorsa yaklaşan fırtına dünyadan çıkar; gri gök kalır.
const YAKLASAN_YAGIS = K.gi`,?\s*(?:(?:with|under|beneath|and|before|ahead\s+of)\s+)?(?:(?:an?|the)\s+)?(?:[\w-]+\s+)?(?:approaching|gathering|looming|impending|oncoming|brewing|incoming)\s+(?:thunder|rain|snow)?(?:storm|rain|downpour)\b(?!\s+clouds?)[^,.;]*|,?\s*(?:(?:with|and|as)\s+)?(?:an?\s+|the\s+)?(?:[\w-]+\s+)?(?:storm|rain)\s+(?:is\s+)?(?:approaching|gathering|looming|brewing)\b[^,.;]*`;
const YAGIYOR = K.u`(?<!\p{L})(?:yağmur(?:un)?\s+(?:alt|bastır|başla|boşal|yağ|şiddet|din|kesil|dur)|(?:şiddetli|yoğun|sağanak)\s+yağmur|sağanak|fırtına\s+(?:din|kop|başla|patla))`, YAGIYOR_EN = K.i`\b(?:rain(?:drops)?|downpour)\s+(?:\w+ly\s+)?(?:fall|pour|strik|hammer|lash|pound|drum|beat|stream|run|soak|hit)\w*|\b(?:heavy|pouring|driving|falling|first\s+heavy)\s+rain(?:drops)?\b`;
export const yaklasanYagis = (p) => {
  if (!dolu(p) || typeof p.dunya !== "string" || p.dunya.replace(YAKLASAN_YAGIS, "") === p.dunya || !p.sahneler.some((x) => YAGIYOR.test(String(x?.olay || "").toLocaleLowerCase("tr")) || YAGIYOR_EN.test(String(x?.prompt || "")))) return p;
  const d = p.dunya.replace(YAKLASAN_YAGIS, "").replace(/\s+([,.;])/g, "$1").trim();
  if (d.length < 30 || /\b(?:is|are|with|and|under|a|an|the)\s*[.,;]|(?:^|[.]\s*)[,;.]/i.test(d)) return p;
  const s = p.sahneler, son = s.at(-1), dindi = /(?<!\p{L})(?:yağmur|sağanak|fırtına)\p{L}*\s+(?:\p{L}+\s+)?(?:din|kesil|dur)/u.test(String(son?.olay || "").toLocaleLowerCase("tr")) && !/\b(?:rain|storm|air|sky)\b/i.test(String(son?.prompt || ""));
  return { ...p, dunya: d, sahneler: !dindi ? s : s.map((x, i) => (i < s.length - 1 || !x?.prompt ? x : { ...x, prompt: cumleler(x.prompt).flatMap((c, k) => (k ? [c] : [c, "The rain has passed, the air is still."])).join(" ") })) };
};
// "a medium-sized golden retriever, ... panting heavily", "soulful brown eyes, trembling slightly" (249. deneme): tarif her sahnede yazılır, rahatladığı finalde de titreyerek çizilir. O anki hâli sahnesi söyler.
const ANLIK_HAL = K.gi`,?\s+(?:and\s+)?(?:(?:trembling|shivering|shaking|panting|whimpering|shuddering|sobbing|gasping)(?:\s+(?:slightly|heavily|softly|hard|uncontrollably|violently|quietly|visibly))?|(?:trembling|shivering|shaking)\s+(?:limbs|legs|body|hands|paws))(?:\s+(?:with|from|in)\s+(?:the\s+)?(?:cold|fear|fright|exhaustion|heat|wind|rain))?(?=\s*(?:[,.;]|$|and\b))`;
// "Karanlığın içinden parlayan gözler sürüye doğru yaklaşır" (280. deneme), kare yalnız "He watches the darkness" diyordu: filmin korkusu olan gözler hiç çizilmiyordu. Sevinçten parlayan insan gözü bu değildir.
const PARLAYAN_GOZ = K.u`(?<!\p{L})(?:(onlarca|yüzlerce|sayısız|bir\s+sürü|birçok)\s+)?(?:(?:kırmızı|sarı|yeşil|mavi|beyaz)\s+)?parlayan\s+(?:\p{L}+\s+){0,3}?göz(?:ler[ei]?)?(?!\p{L})`, GOZ_KARANLIK = K.u`(?<!\p{L})(?:karanlı[kğ]|gece|mağara|çalı|orman|gölge|sis)`, PARLAK_RENK = [[K.u`kırmızı|kızıl`, "red"], [K.u`yeşil`, "green"], [K.u`mavi`, "blue"], [K.u`beyaz`, "white"]];
const GOZ_PARLAR = K.i`\b(?:eyes?\b[^.]{0,40}\b(?:glow|gleam|glint|shin|catch|reflect)|(?:glow|gleam|glint|shin|pairs?\s+of|points?\s+of\s+light)\w*[^.]{0,40}\beyes?)\b`, INSAN_GOZU = K.u`(?<!\p{L})(?:çocu[kğ]|adam|kadın|kız|oğlan|dede|nine|anne|baba|bebe[kğ])\p{L}*\s+parlayan`;
const GOZ_ADIYLA = K.i`\b(amber|yellow|green|golden|blue|red|orange|white)\s+(?:[a-z]+\s+)?eyes\b`, GOZSUZ_YUZ = K.i`^(?:an?\s+)?(?:tight\s+|extreme\s+)?close-?up(?:\s+shot)?\s+of\s+(?:the|his|her)\s+face\b`;
export const parlayanGoz = (p) => !dolu(p) ? p : her(p, (m, i, x) => {
  const o = String(x?.olay || "").slice(0, 300).toLocaleLowerCase("tr"), g = o.match(PARLAYAN_GOZ);
  if (!g || !GOZ_KARANLIK.test(o) || INSAN_GOZU.test(o) || GOZ_PARLAR.test(m)) return m;
  const renk = PARLAK_RENK.find(([r]) => r.test(g[0]))?.[1] || [p.ikinci?.tarif, p.ucuncu?.tarif].map((y) => String(y || "")).filter((y) => /\bfour legs|\bfur\b|\bfeathers?\b|\bwolf|\bcat\b/i.test(y)).concat(p.sahneler.map((y) => String(y?.prompt || "").match(GOZ_PARLAR)?.[0] || "")).map((y) => y.match(GOZ_ADIYLA)?.[1]).find(Boolean)?.toLowerCase() || "pale yellow";
  const c = cumleler(m), k = c.findLastIndex((y) => KAMERALI.test(y));
  if (k >= 0) c[k] = c[k].replace(GOZSUZ_YUZ, "Medium shot from the side showing the face in profile and the dark corner ahead in the same frame"); // yüz çekiminde bakılan göz görünmezdi (82. deneme)
  c.splice(k < 0 ? c.length : k, 0, `Deep in the darkness beyond, ${g[1] ? "several pairs of" : "two"} small ${renk} eyes glint low to the ground, the body behind them lost in shadow.`);
  return c.join(" ");
});
// "Çobanın elindeki sönük meşale" son sahnede yanar (280. deneme): ilk karede meşale yalnız "the wooden torch" diye geçiyordu, model meşaleyi hep yanar çizer. İkinci karede eli değnekteydi, meşale yok olup sonda yanarak geliyordu.
const SONUK_ISIK = "meşale|fener|mum|kandil|lamba", SONUK_SOZ = tembel(() => new RegExp(`(?<!\\p{L})(?:sönük|sönmüş|yanmayan)\\s+(?:\\p{L}+\\s+)?(?:${SONUK_ISIK})|(?<!\\p{L})(?:${SONUK_ISIK})\\p{L}*[^.!?]{0,40}?(?<!\\p{L})(?:yakma(?:dı|z|dan|mış|yıp)|yakmıyor|yanmıyor)`, "u"));
const SONUK_ADI = "torch|lantern|candle|oil\\s+lamp", ISIK_YANAR = tembel(() => new RegExp(`\\b(?:blazing|burning|lit|flaming|flickering|glowing|ignit\\w*|lights?)\\s+(?:the\\s+|his\\s+|her\\s+)?(?:[\\w-]+\\s+){0,2}?(?:${SONUK_ADI})\\b|\\b(?:${SONUK_ADI})\\b[^.;]{0,40}\\b(?:blaz\\w+|burn\\w*|flames?|flar\\w+|ignit\\w*|glow\\w*|lit|flicker\\w*|catches)\\b`, "i"));
const ISIK_ANILIR = tembel(() => new RegExp(`\\b(the|his|her|an?)\\s+((?:(?!unlit|extinguished|dead)[\\w-]+\\s+){0,2}?)(${SONUK_ADI})\\b(?!['’\\s-]*light)`, "i")), ISIK_ELDE = tembel(() => new RegExp(`\\b(?:grip|hold|clutch|carr|grasp)\\w*\\s+[^.;]{0,30}?\\b(?:${SONUK_ADI})\\b`, "i"));
export const sonukIsik = (p) => {
  if (!dolu(p) || !SONUK_SOZ.test([p.kurgu?.ipucu, ...p.sahneler.flatMap((x) => [x?.olay, x?.seslendirme])].map((x) => String(x || "").slice(0, 300)).join(". ").toLocaleLowerCase("tr"))) return p;
  const m = p.sahneler.map((x) => String(x?.prompt || "")), yanan = m.findIndex((x) => ISIK_YANAR.test(x)), son = yanan < 0 ? m.length : yanan, ilk = m.findIndex((x) => ISIK_ANILIR.test(x));
  if (ilk < 0 || ilk >= son) return p;
  const onun = /\b(?:woman|girl)\b/i.test(String(p.karakter || "").slice(0, 80)) ? "her" : "his", ad = m[ilk].match(ISIK_ANILIR)[3].toLowerCase(), mesale = ad === "torch" && ISIK_ELDE.test(m[ilk]);
  return her(p, (x, i) => {
    if (i < ilk || i >= son) return x;
    if (ISIK_ANILIR.test(x)) return /\bunlit\b/i.test(x) ? x : x.replace(ISIK_ANILIR, (_, b, s, a) => `${/^an?$/i.test(b) ? (b[0] === "A" ? "An" : "an") : b} unlit ${s}${a}`);
    if (!mesale || yanan < 0 || new RegExp(`\\b${ad}\\b`, "i").test(x)) return x; // elinde başka şey varken meşale kuşağındadır
    const c = cumleler(x), k = c.findLastIndex((y) => KAMERALI.test(y)); c.splice(k < 0 ? c.length : k, 0, `The unlit torch is tucked under ${onun} belt.`);
    return c.join(" ");
  });
};
/** "Çoban meşaleyi son anda yaktı!" diyen söz, hiçbir olayda yakma yokken; yoksa "" (280. deneme). Sönük meşale bir sonraki karede yanar görünür, izleyici nasıl yandığını görmez. */
const YAKTI = tembel(() => new RegExp(`(?<!\\p{L})(?:${SONUK_ISIK})\\p{L}*[^.!?]{0,50}?(?<!\\p{L})yak(?:tı|tığı|ıyor|ar(?!\\p{L}))`, "u")), YANDI_OLAY = K.u`(?<!\p{L})(?:yak(?:ar|ıyor|ıp|arak|tı|maya|mak)(?!\p{L})|tutuş|alev|kıvılcım|kibrit|çakma[kğ]|yan(?:an|ıyor|ar|ıp|dı)(?!\p{L}))`;
export const gorunmeyenYakis = (kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [], olay = s.map((x) => kucuk(x?.olay)).join(". ");
  if (!SONUK_SOZ.test(`${kucuk(kurgu?.ipucu)}. ${olay}. ${s.map((x) => kucuk(x?.seslendirme)).join(". ")}`) || YANDI_OLAY.test(olay)) return "";
  return [s.at(-1)?.seslendirme, kurgu?.final].map((x) => String(x || "").trim().slice(0, 300)).find((x) => YAKTI.test(kucuk(x))) || "";
};
// "...; his thick fingers are trembling slightly." (277. deneme): yalnız "trembling slightly" silinince "his thick fingers are." kalıyordu. Yüklemi o anki hâl olan yan cümle bütünüyle düşer.
const ANLIK_CUMLECIK = K.gi`\s*[;,]\s*(?:and\s+|with\s+)?(?:his|her|their|its)\s+(?:[\w-]+\s+){1,3}(?:is|are)\s+(?:(?:slightly|visibly|still|constantly)\s+)?(?:trembling|shivering|shaking|panting|quivering|clenched)(?:\s+(?:slightly|heavily|softly|hard|uncontrollably|violently|quietly|visibly))?(?:\s+(?:with|from|in)\s+(?:the\s+)?[\w-]+)?(?=\s*(?:[,.;]|$))`;
export const anlikTarif = (p) => {
  if (!p || typeof p !== "object") return p;
  const sil = (t) => { if (typeof t !== "string" || t.replace(ANLIK_CUMLECIK, "").replace(ANLIK_HAL, "") === t) return t; const y = t.replace(ANLIK_CUMLECIK, "").replace(ANLIK_HAL, "").replace(/^\s*,\s*/, "").replace(/,\s*,/g, ",").trim(); return y.split(/\s+/).length >= 5 ? y : t; };
  const kisi = (k) => (k?.tarif && sil(k.tarif) !== k.tarif ? { ...k, tarif: sil(k.tarif) } : k);
  return { ...p, ...(p.karakter ? { karakter: sil(p.karakter) } : {}), ...(p.ikinci ? { ikinci: kisi(p.ikinci) } : {}), ...(p.ucuncu ? { ucuncu: kisi(p.ucuncu) } : {}) };
};
// "Yaşlı oduncu, torunu ve köpeğiyle" diye başlayan konu, ipucu "köpeğin arabaya doğru koşması", final "köpeğinin tekerleklerin altında kalmasından korkuyordu" (242. deneme): köpek de torun da ilk kez son karede çıkıyordu.
// Kahramanla birlikte yola çıktığı söylenen yoldaş ilk sahnede de yanındadır. Kaybolan, aranan, sonradan gelen ya da bir şeyin içinden çıkan canlı sürprizdir, ona dokunulmaz.
const YOLDASLAR = [[K.u`(?<!\p{L})(?:köpe[kğ]|tazı)`, K.i`\b(?:dog|puppy|hound)\b`, 1], [K.u`(?<!\p{L})kedi`, K.i`\b(?:cat|kitten)\b`, 1], [K.u`(?<!\p{L})eşe[kğ]`, K.i`\bdonkey\b`, 1], [K.u`(?<!\p{L})torun`, K.i`\bgrand(?:son|daughter|child)\b`], [K.u`(?<!\p{L})oğ[lu]`, K.i`(?<!grand)\bson\b`], [K.u`(?<!\p{L})kız[ıi](?!\p{L}*l)`, K.i`\bdaughter\b`], [K.u`(?<!\p{L})(?:çırak|çırağ)`, K.i`\bapprentice\b`]];
const YOLDA_YOK = K.u`(?<!\p{L})(?:kayıp|kaybol|kaybett|ara(?:yan|rken|mak|dığı)|bekley|özle|kavuş|ölen|ölmüş|ölü|uzaktaki|hasta|içinden|içindeki|kurtar|sonunda|mahsur|kaçan|dönen|terk|telefon|mektup|görüntülü|vedalaş|ayrıl)`;
// "The old bridge stands over the river", "The brown donkey pulls the cart": köprünün, eşeğin bir adım arkasında torun durmaz. Özne yalnız insan adıysa kahraman sayılır.
const INSAN_OZNE = tembel(() => new RegExp(`^(?:[a-z]*(?:man|woman)|boy|girl|child|lad|lady|elder|father|mother|grandfather|grandmother|grandpa|grandma|uncle|aunt|hero|heroine|traveler|traveller|wanderer|guard|knight|king|queen|prince|princess|warrior|samurai|pirate|herder|caravaneer|trader|vendor|porter|monk|teacher|scientist|engineer|inventor|astronaut|hiker|mountaineer|rider|athlete|runner|dancer|${MESLEK})$`, "i"));
// "yaşlı bir muhafız ve sadık köpeği, yağmurdan kaçmak için" (249. deneme): köpek ilk sahnede yoktu, ikincide birden adamın yanında titriyordu. Kahramanla aynı öznede sayılan kendi hayvanı da yoldaştır.
const DOSTUYLA = K.u`^(?:[^.,!?]{0,60}(?:[dt][ae]|ken|[ıiuü]nc[ae]),\s+)?(?:[^.,!?]{2,60}?)\s+ve\s+(?:(?:sadık|emektar|yaşlı|küçük|can\s+dostu|vefalı|tek\s+dostu(?:\s+olan)?)\s+){0,2}(köpeği|kedisi|eşeği)(?!\p{L})`, YOLDAS_UYUR = K.u`(?<!\p{L})(?:uyu|uykuda|saklan|gizlen|yavrula|doğur)`;
export const yoldasBastan = (p, konu = "") => {
  // Yalnız konunun "-yle" dediği yoldaş: "dede ve torun" diye yazılan kahraman satırında torun sabaha kadar uyuyor (227), kedi battaniyenin altında saklanıyordu (69).
  const t = String(konu || "").toLocaleLowerCase("tr"), k = [...(t.match(/(?:\p{L}+\s+ve\s+)?\p{L}{4,}(?:[ıiuü]yl[ae]|\s+ile)(?!\p{L})/gu) || []), ...(DOSTUYLA.test(t) && !YOLDAS_UYUR.test(t) ? [t.match(DOSTUYLA)[1]] : [])].join(" ");
  // "yüklerin içindeki oğlunun en sevdiği oyuncağı" (243. deneme): içinde duran oyuncaktır, oğlan değil.
  if (!k || !dolu(p) || p.sahneler.length < 2 || YOLDA_YOK.test(`${t} ${p.kurgu?.ipucu || ""} ${p.kurgu?.final || ""}`.toLocaleLowerCase("tr").replace(/içindeki(?=\s+\p{L}+n[ıiuü]n(?!\p{L}))/gu, ""))) return p;
  const m = p.sahneler.map((x) => String(x?.prompt || "")), son = m.at(-1), sebep = `${p.kurgu?.final || ""} ${p.sahneler.at(-1)?.seslendirme || ""}`.toLocaleLowerCase("tr");
  const adaylar = [p.ikinci, p.ucuncu].map((y) => ({ ad: String(y?.ad || "").replace(/^(?:the|an?)\s+/i, "").trim(), y: YOLDASLAR.find(([tr, en]) => en.test(String(y?.ad || "")) && tr.test(k)) })).filter(({ ad, y }) => ad && y && y[1].test(son) && (y[2] ? !y[1].test(m[0]) : !m.slice(0, -1).some((z) => y[1].test(z))));
  const es = adaylar.find(({ y }) => y[0].test(sebep)) || adaylar[0], c = cumleler(m[0]);
  if (!es || [p.ikinci?.ad, p.ucuncu?.ad].some((a) => a && m[0].toLowerCase().includes(String(a).replace(/^(?:the|an?)\s+/i, "").toLowerCase()))) return p; // son olmayan sahnede en çok iki kişi
  // Yazar kahramana "The tired merchant watches" diye de başlar; özne arabaysa ("The cart rolls") yanında kimse durmaz.
  const ozne = /^the\s+((?:[\w-]+\s+){1,3}?)(?:watches|stares|gazes|looks|stands|runs|sprints|rushes|walks|strides|lunges|reaches|grabs|grips|pulls|pushes|lifts|kneels|sits|crouches|holds|carries|leans|raises|drags|braces)\b/i.exec(c[0] || ""), esya = String(p.nesne?.ad || "").trim().split(/\s+/).pop().toLowerCase();
  const adli = ozne && !KAMERALI.test(c[0]) && INSAN_OZNE.test(ozne[1].trim().split(/\s+/).pop()) && ozne[1].trim().split(/\s+/).pop().toLowerCase() !== esya;
  const o = adli ? 0 : c.findIndex((z) => /^(?:[^.,]{0,60},\s+)?(?:he|she)\s/i.test(z) && !KAMERALI.test(z));
  if (o < 0 || /\b(?:rows?|paddles?|drives?|rides?|swims?|climbs?|hangs?|flies|dives?|falls?|crawls?|balances?|boat|raft|rope|ladder|roof|saddle|steers?)\b/i.test(c[o])) return p;
  const onu = /(?:^|,\s+)she\s/i.test(c[o]) || (adli && /\b(?:woman|girl|female)\b/i.test(String(p.karakter || "").slice(0, 80))) ? "her" : "him";
  const yapar = /\b(?:runs?|running|rush(?:es|ing)?|sprints?|chases?|dash(?:es)?|races?|hurr(?:y|ies))\b/i.test(c[o]) ? `runs right behind ${onu}` : /\b(?:walks?|strides?|trudges?|hikes?|steps?|descends|marches|treks?)\b/i.test(c[o]) ? `walks beside ${onu}` : /\b(?:kneels?|sits|crouches|squats)\b/i.test(c[o]) ? `${es.y[2] ? "sits" : "crouches"} beside ${onu}` : `stands a step behind ${onu}`;
  const n = c.findLastIndex((z) => KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z)), yer = n > 0 ? n : c.length;
  const yazi = [...c.slice(0, yer), `The ${es.ad} ${yapar}.`, ...c.slice(yer)].join(" ");
  return { ...p, sahneler: p.sahneler.map((x, j) => (j ? x : { ...x, prompt: yazi })) };
};
// "Tarihçi Kemal, torunu ve köpeğiyle ... kapısını iterek açar" (1 Ocak 15:00 videosu): konu iki yoldaşı da söylüyordu, ilk sahnede üçü birlikteydi, torun sonra filmden kayboldu. Üç düzeltme hakkı da ilk sahnenin "yanında iki kişi var"
// sayılmasına gitti. Konunun kendisi üçünü anlatıyorsa ilk ve son sahnede üçü birliktedir; ara sahnede biri yeter.
const YANDAKI_TR = "(?:torun|usta(?=s)|yeğen|ikiz|nişanl|sevgili|komşu|öğrenci|yavru|oğl|kız|çıra[kğ]|köpe[kğ]|kedi|eşe[kğ]|karde[şs]|karıs|kocas|eş(?=i)|baba|anne|dede|nine|arkadaş|dost|çocu[kğ]|bebe[kğ]|keçi|kuzu|papağan|maymun|at(?=ı))";
const UCLU_KONU = tembel(() => new RegExp(`(?<!\\p{L})(${YANDAKI_TR})\\p{L}*[ıiuü]\\s+ve\\s+(?:\\p{L}+\\s+)?(${YANDAKI_TR})\\p{L}*(?:[ıiuü]yl[ae]|[ıiuü]\\s+ile)(?!\\p{L})`, "u"));
export const ucluKonu = (konu) => { const t = String(konu || "").slice(0, 400).toLocaleLowerCase("tr"); return UCLU_KONU.test(t) && !YOLDA_YOK.test(t); };
const YANINDA_DURMAZ = K.i`\b(?:rows?|paddles?|drives?|rides?|swims?|climbs?|hangs?|flies|dives?|falls?|crawls?|balances?|boat|raft|rope|ladder|roof|saddle|steers?)\b`;
const BIRLIKTE_KOSAR = K.i`\b(?:runs?|sprints?|races?|dash(?:es)?|lunges?|chases?|rush(?:es)?|charges?|hurries)\b`, BIRLIKTE_YURUR = K.i`\b(?:walks?|strides?|strolls?|marches|trudges?|wanders?|hikes?)\b`;
/** Konunun üçünü birlikte söylediği filmde ilk ve son sahnede eksik kalan yoldaş kahramanın yanına gelir. */
export const ucuBirlikte = (p, konu = "") => {
  if (!dolu(p) || p.sahneler.length < 2 || !ucluKonu(konu) || ![p.ikinci, p.ucuncu].every((y) => y?.ad && y?.tarif)) return p;
  const adlar = [p.ikinci, p.ucuncu].map((y) => String(y.ad).replace(/^(?:the|an?|his|her)\s+/i, "").trim()), var_ = (m, ad) => new RegExp(`\\b${ad.split(/\s+/).pop().replace(/[^\w-]/g, "")}\\b`, "i").test(m);
  if (adlar.some((ad) => !p.sahneler.some((x) => var_(String(x?.prompt || ""), ad)))) return p;
  return her(p, (m, i) => {
    const eksik = i && i < p.sahneler.length - 1 ? [] : adlar.filter((ad) => !var_(m, ad)), c = cumleler(m), o = c.findIndex((z) => /^(?:[^.,]{0,60},\s+)?(?:he|she)\s/i.test(z) && !KAMERALI.test(z));
    if (eksik.length !== 1 || o < 0 || YANINDA_DURMAZ.test(c[o])) return m;
    const onu = /(?:^|,\s+)she\s/i.test(c[o]) ? "her" : "him", k = c.findLastIndex((z) => KAMERALI.test(z));
    c.splice(k < 0 ? c.length : k, 0, `The ${eksik[0]} ${BIRLIKTE_KOSAR.test(c[o]) ? `runs along beside ${onu}` : BIRLIKTE_YURUR.test(c[o]) ? `walks along beside ${onu}` : `stands close beside ${onu}, looking the same way`}.`);
    return c.join(" ");
  });
};
// "The maroon history book sliding down his shoulder" (1 Ocak 15:00 videosu): kitap ne konuda ne olaylarda vardı, yalnız ikinci karede belirip kayboldu. Türkçesi bilinen eşya hiçbir sözde geçmiyorsa ve yalnız bir ara karede yan ayrıntıysa o karede de yazılmaz.
export const ortadaBeliren = (p, konu = "") => {
  const ad = String(p?.nesne?.ad || "").trim(), bul = dolu(p) && p.sahneler.length > 2 && ad ? IPUCU_ESYASI.filter(([, en]) => en.test(ad)) : [], bas = ad.split(/\s+/).pop()?.replace(/[^\w-]/g, "");
  if (!bul.length || !bas) return p;
  const r = new RegExp(`\\b${bas}\\b`, "i"), gecen = p.sahneler.flatMap((x, i) => (r.test(String(x?.prompt || "")) ? [i] : []));
  const soz = [konu, p.kurgu?.ipucu, p.kurgu?.final, p.kurgu?.kahraman, p.kurgu?.amac, ...p.sahneler.flatMap((x) => [x?.olay, x?.seslendirme])].map((x) => String(x || "")).join(" ").toLocaleLowerCase("tr");
  if (gecen.length !== 1 || !gecen[0] || gecen[0] === p.sahneler.length - 1 || !p.sahneler.every((x) => x?.olay || x?.seslendirme) || bul.some(([tr]) => tr.test(soz)) || r.test(`${p.karakter} ${p.dunya} ${p.ikinci?.tarif || ""}`)) return p;
  const yarim = (y) => y.match(/\s(?:as|while)\s+(?:he|she)\s.*$/i)?.[0] || "", at = (z) => z.replace(/[.!?]$/, "").split(/,\s+/).reduce((s, y, i) => (!i || !r.test(y) ? [...s, y] : yarim(y) && !r.test(yarim(y)) ? [...s.slice(0, -1), s.at(-1) + yarim(y)] : s), []).join(", ") + ".";
  const m = p.sahneler[gecen[0]].prompt;
  const yanda = new RegExp(`^(?:the|his|her|an?)\\s+(?:[\\w-]+\\s+){0,3}?${bas}\\b`, "i"); // eşya cümlenin yan ayrıntısıysa çıkar; kahraman onunla bir iş yapıyorsa ("dropping the rifles", 180. deneme: şişeden depoya dökülen sıvı) kalır
  if (cumleler(m).some((z) => z.split(/,\s+/).some((y, i) => r.test(y) && (!i || !yanda.test(y))))) return p;
  const c = cumleler(m).map((z) => (r.test(z) ? at(z) : z)), kalan = c.filter((z) => !r.test(z));
  if (kalan.filter((z) => !KAMERALI.test(z)).length < 2) return p;
  return { ...p, nesne: null, sahneler: p.sahneler.map((x, i) => (i === gecen[0] ? { ...x, prompt: kalan.join(" ") } : x)) };
};
// "The gate now stands ajar, revealing a dark interior" ve yer "Inside the dim interior of the ancient gate" (1 Ocak 15:00 videosu): kişi kapının önündedir, aralıktan içeri bakar; kare onu içeride çiziyordu.
const ARALANIR = K.i`\b(?:gate|door|doors|hatch|shutter)s?\b[^.]{0,60}\b(?:ajar|opens?|open|swings?|gives?\s+way|parts?|creaks?)\b[^.]{0,80}\b(?:reveal|show|expos)\w*\b[^.]{0,50}\b(?:interior|inside|darkness|dark|chamber|room|passage|hall|courtyard|light)\b`, ESIGI_GECER = K.i`\b(?:enters?|entering|(?:steps?|walks?|goes|runs?|rushes|crawls?|moves?|stepping|walking)\s+(?:\w+ly\s+)?(?:inside|in\b|into|through)|crosses\s+the\s+threshold|(?:stands?|kneels?|sits)\s+inside)\b`;
export const acilanKapi = (p) => !dolu(p) ? p : ({ ...p, sahneler: p.sahneler.map((x) => (x && /^(?:inside|interior)\b/i.test(String(x.yer || "").trim()) && ARALANIR.test(String(x.prompt || "")) && !ESIGI_GECER.test(x.prompt) && /\b(?:street|outside|courtyard|gate|road|garden|facade|entrance|alley|square|field|hill)\b/i.test(String(p.dunya || "")) ? { ...x, yer: "", prompt: x.prompt.replace(/\b(reveal\w*|show\w*|expos\w*)\s+(?:an?|the|its)\s+((?:[\w-]+\s+){0,2})(?:interior|inside)\b/gi, "$1 a $2space beyond it") } : x)) });
// "Karakolun kapısı açılıp memur çıkınca anne başını kaldırır" ve yer "Inside the heavy oak entrance hall" (297. deneme): anne basamakta bekliyordu, kare onu içeri aldı. Çıkanı gören kişi kapının dışındadır.
const KAPIDAN_CIKAN = K.u`(?<!\p{L})kapı(?:sı|dan|sından)?(?:\s+\p{L}+){0,3}?\s+(?:açıl\p{L}*[^.!?]{0,60}?)?(?<!ortaya\s)çık(?:ar|ıyor|ınca|ıp|an|arken|maz)(?!\p{L})`, ICERIDE_GECEN = K.u`(?<!\p{L})(?:içeri\p{L}*|içinde\p{L}*|koridor\p{L}*|salon\p{L}*|oda(?:sı|ya|da|nın)\p{L}*|hol\p{L}{0,3}|gir(?:er|ip|ince|iyor|en|diği))(?!\p{L})`, DISARISI = K.i`^(?:the\s+)?(?:exterior|outside|in\s+front|a\s+(?:\w+\s+){0,2}(?:street|sidewalk|courtyard|square|garden))\b`;
export const disaridaKalan = (p) => !dolu(p) || !DISARISI.test(String(p.dunya || "").trim()) ? p : ({ ...p, sahneler: p.sahneler.map((x) => { const o = String(x?.olay || "").toLocaleLowerCase("tr"); return x && /^(?:inside|interior)\b/i.test(String(x.yer || "").trim()) && KAPIDAN_CIKAN.test(o) && !ICERIDE_GECEN.test(o) && !ESIGI_GECER.test(String(x.prompt || "")) ? { ...x, yer: "", prompt: x.prompt.replace(/\b(light\s+)(?:from|of|in)\s+the\s+(?:hallway|corridor|hall|lobby)\b/gi, "$1from the doorway") } : x; }) });
// "He shifts his grip as he leans harder" (1 Ocak 15:00 videosu): neye yaslandığı yazmayınca adam boşluğa eğilir. Önceki karede omuz verdiği şey aynı filmde bir taneyse adı yazılır.
const YUK_VERILEN = K.gi`\bagainst\s+((?:the|his|her)\s+(?:[\w-]+\s+){0,3}?(?:gate|door|boulder|rock|wall|cart|wagon|stone|crate|trunk|block|boat|log))\b(?!\s+(?:gate|door|wall|block|slab|boulder|lid)\b)`, BOSLUGA_YASLANIR = K.i`\b((?:leans?|pushes|push|presses|press|shoves?|heaves?|strains?)\s+(?:harder|hard|with\s+all\s+(?:his|her)\s+(?:weight|strength)))(?=\s*(?:[,.;]|$|\bas\b|\bwhile\b))`;
export const yaslandigi = (p) => {
  if (!dolu(p)) return p;
  const neler = [...new Set(p.sahneler.flatMap((x) => [...String(x?.prompt || "").matchAll(YUK_VERILEN)].map((y) => y[1].toLowerCase().split(/\s+/).pop())))];
  return neler.length !== 1 ? p : her(p, (m) => cumleler(m).map((z) => (/\bagainst\b/i.test(z) ? z : z.replace(BOSLUGA_YASLANIR, `$1 against the ${neler[0]}`))).join(" "));
};
// "He finally feels the gate give way, his shoulders relax, a relieved smile spreads across his face" (1 Ocak 15:00 videosu): son karede yapılacak iş ve bakılacak yer yoktu, klip iki çizimde de kameraya bakan poza döndü.
// Kahramanın bütün cümleleri yalnız his ve duruşsa ona bir bakış yeri ve küçük bir iş verilir.
const HIS_CUMLESI = K.i`^(?:(?:finally|slowly|then|now|at\s+last),?\s+)?(?:he|she)\s+(?:\w+ly\s+)?(?:smiles?|feels?|relaxes|sighs?|exhales?|breathes?|stands?|stops?|pauses?|waits?|is|remains|stays|beams|grins|laughs|closes\s+(?:his|her)\s+eyes)\b`, KISI_CUMLESI = K.i`^(?:[^.,]{0,40},\s+)?(?:he|she)\s`;
const IS_YAPAR = K.i`\b(?:look(?!\s+of)|watch|star(?!t)|gaz|glanc|turn|hold|grip|clutch|touch|rest|plac|hand(?!s?\b)|giv(?!\w*\s+way)|tak|lift|carr|pull|push|open|clos|point|wav|hug|embrac|kneel|strok|pet|lean|reach|press|pour|tie|wip|walk|run|step|climb|throw|rais|lower|check|greet|eyes?\s+(?:on|fixed|locked|focused|following))\w*\b|\b(?:smil|grin|beam|laugh|nod)\w*\s+(?:\w+\s+)?(?:at|to)\b`;
export const sonBakis = (p) => !dolu(p) || p.sahneler.length < 2 ? p : her(p, (m, i) => {
  if (i !== p.sahneler.length - 1) return m;
  const c = cumleler(m), kisi = c.filter((z) => KISI_CUMLESI.test(z) && !KAMERALI.test(z)), k = c.findLastIndex((z) => KAMERALI.test(z));
  if (!kisi.length || !kisi.every((z) => HIS_CUMLESI.test(z)) || c.some((z) => /^(?:he|she|his|her)\s|^[^.,]{0,40},\s+(?:he|she|his|her)\s/i.test(z) && !KAMERALI.test(z) && IS_YAPAR.test(z)) || /\b(?:eyes\s+closed|closes\s+(?:his|her)\s+eyes|asleep|sleeps?)\b/i.test(m)) return m;
  const onun = /(?:^|,\s+)she\s/i.test(kisi[0]) ? "her" : "his", O = onun === "her" ? "She" : "He", kapi = m.match(/\b(gate|door|hatch)\b[^.]{0,60}\b(?:ajar|opens?|open|gives?\s+way)\b/i)?.[1].toLowerCase();
  const ad = [p.ikinci?.ad, p.ucuncu?.ad, p.nesne?.ad].map((y) => String(y || "").replace(/^(?:the|an?|his|her)\s+/i, "").trim()).find((y) => { const r = y && new RegExp(`\\b${y.split(/\s+/).pop().replace(/[^\w-]/g, "")}\\b`, "i"), g = y && c.filter((z) => r.test(z) && !KAMERALI.test(z)); return g?.length && !g.some((z) => /\b(?:background|behind|distance|far|above|overhead)\b/i.test(z)); });
  const is = kapi ? `${O} keeps one palm flat on the edge of the ${kapi} and leans in to look through the opening.` : ad ? `${O} keeps ${onun} eyes on the ${ad}, ${onun} head turned that way.` : "";
  if (is) c.splice(k < 0 ? c.length : k, 0, is);
  return c.join(" ");
});
// "He gently places the fledgling into the basket … He smiles, then secures the basket to a sturdy branch" (2 Ocak 09:00, son sahne): beş saniyede üç iş vardı, klipte kuş bir anda döndü, ip sepete hiç bağlanmadı.
// Sahnenin ikinci işi yapılmaz: bağlamak, asmak bitmiş hâliyle yazılır, başka iş düşer, yüzü kalır.
const ELIYLE_IS = "plac|put|set|secur|ti|hang|lift|pick|tak|pull|push|open|clos|grab|hand|giv|throw|drop|pour|cut|wrap|attach|fasten|nail|hammer|lay|carv|weav|dig|sew|load|hook|strap|lash";
const ILK_ISI = tembel(() => new RegExp(`^(?:he|she)\\s+(?:\\w+ly\\s+)?(?:${ELIYLE_IS})(?:es|s)\\b`, "i")), IKINCI_ISI = tembel(() => new RegExp(`^((?:He|She)\\s+(?:\\w+ly\\s+)?(?:smiles|grins|nods|sighs|exhales|laughs|beams|relaxes|pauses|breathes)\\b[^,;.]*?),?\\s+(?:and\\s+)?then\\s+(?:\\w+ly\\s+)?((?:${ELIYLE_IS})(?:es|s))\\b([^.!?]*)([.!?]*)$`, "i"));
const BAGLI_KALIR = K.i`^\s+((?:the|his|her)\s+(?:[\w-]+\s+){0,3}?[\w-]+)\s+((?:to|on|onto|from|around)\s+(?:the|an?|his|her)\s+[^,]+)(,\s+(?!\w+ing\b)[^,]+)?`, BAGLAR = K.i`^(?:secur|ti|hang|attach|fasten|hook|strap|lash|nail)`;
// "She ties the red ribbon around the box. She exhales, then hands the box to the boy": hikâyenin sonucu kutunun verilmesidir, düşen o olmamalı (denetim, #1153). Birinci iş bitmiş hâliyle yazılır, veren el kalır.
const VERIR = K.i`^(?:hand|giv)`, ALAN_KISI = K.i`\b(?:to\s+(?:the|his|her|an?)\s+[\w\s'-]+$|(?:the|his|her)\s+(?:[\w-]+\s+){0,2}?(?:boy|girl|man|woman|child|baby|brother|sister|mother|father|son|daughter|friend|neighbor|stranger|grand\w+)\b|him\b|her\s+(?:the|an?)\b)`;
const TAMAM_IS = K.i`^(?:he|she)\s+(?:\w+ly\s+)?(tie|secure|hang|attach|fasten|hook|strap|lash|nail|wrap|place|put|set|lay|pin|sew|stitch)(?:e?s)\s+((?:the|his|her)\s+(?:[\w-]+\s+){0,4}?[\w-]+)\s+(around|to|onto|on|into|in|inside|over|across|under)\s+([^.!?]+)[.!?]*$`;
const TAMAM_HALI = { hang: "already hangs", wrap: "is already wrapped", sew: "is already sewn", stitch: "is already stitched", pin: "is already pinned", place: "is already", put: "is already", set: "is already", lay: "is already" };
const bitmisHali = (z) => { const y = z.match(TAMAM_IS); if (!y) return ""; const ad = y[2].replace(/^(?:his|her)\b/i, (h) => h.toLowerCase()); return `${ad[0].toUpperCase()}${ad.slice(1)} ${TAMAM_HALI[y[1].toLowerCase()] || "is already tied"} ${y[3].toLowerCase().replace(/^into$/, "in").replace(/^onto$/, "on")} ${y[4].replace(/,\s+\w+ing\b.*$/, "")}.`; };
// "He reaches the clinic doorway, lowers the dog gently onto the stone steps, then takes the mother's hand, both stepping together toward the entrance, the leash now slack" (2 Ocak 15:00): tek cümlede iki el işi.
// Beş saniyeye ilki sığar: "then ..." ve ona bağlı -ing sözleri düşer, sahnenin son hâlini anlatan sözler kalır. Birine bir şey veren el ve bedenin kendi hareketi ("lowers his torso, then reaches") kalır.
const ZINCIR_ISI = tembel(() => new RegExp(`(?:^(?:he|she)|,|\\band)\\s+(?:\\w+ly\\s+)?(?:${ELIYLE_IS}|lower|releas|free)(?:es|s)\\s+(?!(?:his|her)\\s+(?:\\w+\\s+)?(?:torso|body|head|hands?|arms?|gaze|eyes|shoulders?|knees?|chin|face)\\b)[^,]+$`, "i")), ZINCIR_SONU = tembel(() => new RegExp(`^(?:and\\s+)?then\\s+(?:\\w+ly\\s+)?(${ELIYLE_IS}|lower)(?:es|s)\\b(.*)$`, "i"));
const zinciriKir = (z) => {
  if (!/^(?:he|she)\b/i.test(z)) return z;
  const nokta = z.match(/[.!?]*$/)[0], b = z.slice(0, z.length - nokta.length).split(/,\s+/), k = b.findIndex((x) => ZINCIR_SONU.test(x));
  if (k < 1 || !ZINCIR_ISI.test(b.slice(0, k).join(", "))) return z;
  const [, is, kalan] = b[k].match(ZINCIR_SONU);
  if (VERIR.test(is) && ALAN_KISI.test(kalan)) return z;
  return `${[...b.slice(0, k), ...b.slice(k + 1).filter((x) => /^(?:the|his|her)\s/i.test(x))].join(", ")}${nokta}`;
};
export const tekIs = (p) => !dolu(p) ? p : her(p, (ham) => {
  const m = /\bthen\b/i.test(ham) ? cumleler(ham).map(zinciriKir).join(" ") : ham, c = cumleler(m), ilk = c.findIndex((z) => ILK_ISI.test(z)), iki = c.findIndex((z, i) => ilk >= 0 && i > ilk && IKINCI_ISI.test(z));
  if (iki < 0) return m;
  const [, yuzu, is, kalan] = c[iki].match(IKINCI_ISI), b = BAGLAR.test(is) && kalan.match(BAGLI_KALIR), bitti = VERIR.test(is) && ALAN_KISI.test(kalan) && bitmisHali(c[ilk]);
  if (bitti) {
    const verir = `${yuzu.match(/^\w+/)[0]} ${is}${kalan}.`;
    c[iki] = `${yuzu}.`;
    c.splice(ilk, 1, ...(/^\s+(?:it|them)\b/i.test(kalan) ? [bitti, verir] : [verir, bitti]));
    return c.join(" ");
  }
  c[iki] = `${yuzu}.`;
  if (b) c.splice(ilk + 1, 0, `${b[1][0].toUpperCase()}${b[1].slice(1)} ${/^hang/i.test(is) ? "already hangs" : "is already tied"} ${b[2].replace(/^onto\b/i, "to")}${b[3] || ""}.`);
  return c.join(" ");
});
// Dünya "the old toy truck lies near the concrete pump on the left" derken kızı onu baştan beri elinde tutuyor (348. deneme): yere düşmüş ikinci bir oyuncak her karede çizilir. Eşya ilk anıldığı sahnede
// zaten eldeyse ve kimse onu yerinden almıyorsa dünyadan düşer.
const ELDE_DURUR = (ad) => new RegExp(`\\b(?:hold(?:s|ing)?|clutch(?:es|ing)?|grip(?:s|ping)?|cradl(?:es?|ing)|hug(?:s|ging)?|carr(?:y|ies|ying)|squeez(?:es?|ing))\\s+(?:(?:tight(?:ly)?\\s+)?(?:onto|on\\s+to|to)\\s+)?(?:the|his|her|an?)\\s+(?:[\\w-]+,?\\s+){0,4}?${ad}\\b(?!['’-])|\\b(?:grip|hands?|fingers|arms?|fists?)\\s+(?:\\w+ly\\s+)?(?:tighten(?:s|ing)|clos(?:es|ing|ed)|wrapped|clenched|locked|curl(?:s|ed))\\s+(?:\\w+ly\\s+)?(?:on|around|over)\\s+(?:the|his|her)\\s+(?:[\\w-]+,?\\s+){0,4}?${ad}\\b|\\b${ad}\\s+(?:held|clutched|gripped|cradled|tucked|pressed)\\b|\\b${ad}\\s+(?:still\\s+)?in\\s+(?:(?:his|her)|(?:the|his|her)\\s+[\\w -]{2,24}['’]s?)\\s+(?:[\\w-]+\\s+)?(?:hands?|arms|palms?|fists?)\\b|\\b${ad}\\s+from\\s+the\\s+[\\w -]{2,24}['’]s?\\s+(?:hands?|arms|grip)\\b`, "i");
const ALIR = (ad) => new RegExp(`\\b(?:pick|lift|grab|tak|snatch|scoop|reach|pull|find|found|discover|spot|dig|stoop|bend|rais|haul|retriev|gather|stumbl)\\w*\\b[^.]{0,60}\\b${ad}\\b|\\b${ad}\\b[^.]{0,60}\\b(?:on|from|off)\\s+(?:the|its)\\s+(?:[\\w-]+\\s+){0,3}?(?:ground|floor|table|bench|workbench|shelf|sand|grass|desk|stones?|mud|snow|pavement|asphalt|counter)\\b`, "i");
export const bastanElde = (p) => {
  const ad = String(p?.nesne?.ad || "").match(/([a-z]{3,})\s*$/i)?.[1], m = ad && dolu(p) && typeof p.dunya === "string" && p.dunya.match(yatanEsya(ad));
  if (!m || /\b(?:man|waist|chest|shoulder|knee|ceiling)-(?:high|tall)\b|\b(?:massive|huge|giant|enormous|towering)\b/i.test(`${m[0]} ${p.nesne.ad} ${p.nesne.tarif || ""}`)) return p; // "straining to hold the massive wooden barrel" taşımak değil, yerinde tutmaktır
  const gecer = new RegExp(`\\b${ad}\\b`, "i"), ilk = p.sahneler.find((x) => gecer.test(String(x?.prompt || "")));
  if (!ilk || !ELDE_DURUR(ad).test(ilk.prompt) || cumleler(ilk.prompt).some((z) => ALIR(ad).test(z) && !new RegExp(`\\b${ad}\\s+from\\s+the\\s+[\\w -]{2,24}['’]s?\\s+(?:hands?|arms|grip)\\b`, "i").test(z))) return p;
  const dunya = maddesiz(p.dunya, yatanEsya(ad));
  return dunya.split(/\s+/).length < 10 ? p : { ...p, dunya };
};
// "She stomps rhythmically into the ankle-deep sludge ... the whole face and both hands in the frame" (121. deneme): işi ayak yapıyorsa kadraj eli değil ayağı ister.
const AYAK_YAPAR = K.i`^(?:[^.,]{0,40},\s+)?(?:he|she)\s+(?:\w+ly\s+)?(?:stomps?|tramples?|treads?|leaps?|jumps?|dances?|hops|skips|kicks|tiptoes|steps\s+(?:\w+ly\s+)?in\s+place)\b`;
export const ayakGorunur = (m) => { const c = cumleler(m), k = c.findIndex((z) => /^medium\s+wide\b/i.test(z) && /the\s+whole\s+face\s+and\s+both\s+hands\s+in\s+the\s+frame/i.test(z)); if (k < 0 || !c.some((z) => AYAK_YAPAR.test(z))) return m; c[k] = c[k].replace(/the\s+whole\s+face\s+and\s+both\s+hands\s+in\s+the\s+frame/i, "the whole body from head to feet in the frame"); return c.join(" "); };
// "The empty space where her legs should be rests near the folded chair" (218. deneme): yürüyemeyen kadının bacakları vardır; konu kesik bir uzvu anlatmıyorsa eksik uzuv cümlesi çizilmez. Katlanan sandalye de tekerlekli sandalyedir.
const EKSIK_UZUV = K.i`\b(?:where\s+(?:his|her|their|the)\s+(?:\w+\s+)?(?:legs?|arms?|hands?|feet|foot|limbs?)\s+(?:should|would|used\s+to|once)|(?:missing|absent|severed|amputated)\s+(?:legs?|arms?|hands?|limbs?)|empty\s+(?:trouser\s+leg|sleeve)s?)\b`, KESIK_UZUV = K.u`(?<!\p{L})(?:tek\s+(?:bacak|kol)|(?:bacağı|bacakları|kolu|kolları|eli|ayağı)n?[ıiuü]?\s+(?:olmayan|yok|kaybe|yitir|kesil|kop)|bacağını|kolunu\s+(?:kaybe|yitir)|bacaksız|kolsuz|protez|ampute|takma\s+(?:bacak|kol)|gazi)`;
const KATLANAN_SANDALYE = K.gi`\b(?:folded|folding|collapsed|black|metal|aluminum|aluminium)\s+(?:(?:folded|folding|metal|aluminum|aluminium)\s+)?chair\b`;
export const butunBeden = (p, konu = "") => {
  if (!dolu(p)) return p;
  const tr = `${konu} ${p.sahneler.map((x) => `${x?.olay || ""} ${x?.seslendirme || ""}`).join(" ")}`.toLocaleLowerCase("tr"), sakat = KESIK_UZUV.test(tr), tekerlekli = /tekerlekli\s+sandalye/u.test(tr), metin = p.sahneler.map((x) => String(x?.prompt || "")).join(" ");
  let q = sakat || !EKSIK_UZUV.test(metin) ? p : her(p, (m) => { const c = cumleler(m), k = c.filter((z, i) => !i || !EKSIK_UZUV.test(z)); return k.length === c.length ? m : k.join(" "); });
  if (!tekerlekli || /\bwheelchair\b/i.test(`${metin} ${p.nesne?.ad || ""}`) || !(`${metin} ${p.nesne?.ad || ""}`).match(KATLANAN_SANDALYE)) return q;
  const katli = (h) => /\b(?:folded|folding|collapsed)\b/i.test(h); // "sits in the black chair" açık sandalyedir
  q = her(q, (m) => m.replace(KATLANAN_SANDALYE, (h) => (katli(h) ? "folded wheelchair" : h.replace(/chair$/i, "wheelchair"))));
  const adi = String(q.nesne?.ad || "");
  return !/\bchair$/i.test(adi) ? q : katli(adi) ? { ...q, nesne: { ...q.nesne, ad: "the folded wheelchair", tarif: "a black wheelchair folded flat, two large spoked wheels side by side, grey rubber handles" } } : { ...q, nesne: { ...q.nesne, ad: adi.replace(/chair$/i, "wheelchair"), tarif: "a black wheelchair with two large spoked wheels, two footrests and grey rubber handles" } };
};
const GOZ_BAGLAR = K.u`(?<!\p{L})(atın|eşeğin|katırın|öküzün|boğanın|devenin|köpeğin)\s+(?:\p{L}+\s+){0,2}?gözlerini\s+(?:(?:\p{L}+\s+){0,3}?\p{L}*(?:l[ae]|[cç][ae])\s+)?(bağla|kapat|ört|sar)\p{L}*`, BEZLE = K.u`(?<!\p{L})(?:bez|ceket|kumaş|atkı|eşarp|eşarb|gömle|mendil|örtü|şal|battaniye|hırka|çuval)\p{L}*(?:\s+(?:uc|parça|kol)\p{L}*)?l[ae](?!\p{L})|(?<!\p{L})(?:uc|parça|kol)\p{L}*yl[ae](?!\p{L})`, GOZU_BAGLI = { atın: "horse|mare|stallion", eşeğin: "donkey", katırın: "mule", öküzün: "ox", boğanın: "bull", devenin: "camel", köpeğin: "dog" };
export const gozuBagli = (p) => {
  if (!dolu(p)) return p;
  const olaylar = p.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr")), bas = olaylar.findIndex((x) => { const b = x.match(GOZ_BAGLAR); return b && (b[2] === "bağla" || BEZLE.test(x)); }), tr = olaylar[bas]?.match(GOZ_BAGLAR)?.[1];
  if (!tr) return p;
  return her(p, (m, i) => {
    const ad = m.match(new RegExp(`\\bthe\\s+(?:[\\w-]+\\s+){0,2}?(${GOZU_BAGLI[tr]})\\b`, "i"))?.[1]?.toLowerCase();
    if (!ad || i < bas || (i > bas && (i === olaylar.length - 1 || /(?<!\p{L})(?:çöz|aç(?:ar|ıp|ıyor)|çıkar)\p{L}*/u.test(olaylar[i]))) || /\bblindfold\w*|\b(?:over|across|around|covers?|covering)\s+(?:the\s+\w+['’]s|its|his|her)\s+eyes\b/i.test(m)) return m;
    const c = cumleler(m);
    return [c[0], `A folded cloth is tied over the ${ad}'s eyes.`, ...c.slice(1)].join(" ");
  });
};
// "Sırtındaki devasa ve şişkin erzak çantasını dengede tutmaya çalışarak ilerler": "both arms wrapped tightly around the heavy sack" (231. deneme). Asma köprüde iki kolu çuvala dolanan kız tutunamaz,
// ikinci sahnede iki eliyle halata sarılınca çuval hiç yazılmamıştı. Sırttaki yük indirilene kadar sırttadır, eller boştur.
const YUKLER = [["çanta", "bag|backpack|rucksack|satchel|sack|pack"], ["çuval", "sack|bag"], ["sepet|küfe", "basket|pannier"], ["heybe|torba", "bag|sack|saddlebag"], ["odun", "firewood|wood|logs|bundle|branches"], ["bohça", "bundle"], ["(?<!\\p{L})mat(?:ı|la|ıyla|ını|ının)?(?!\\p{L})|uyku tulum|battaniye|hasır|kilim", "mat|bedroll|sleeping bag|blanket|rug|roll"], ["sandı[kğ]", "chest|crate|box|trunk"], ["kutu", "box|crate"], ["buzdolab", "refrigerator|fridge"], ["dola[pb]", "wardrobe|cabinet|cupboard"], ["piyano", "piano"], ["erzak|yük", "bag|backpack|sack|pack|bundle|basket|load|supplies|crate|box"]];
const SIRTINDA = K.u`(?<!(?<!(?<!\p{L})(?:gezg|kad|gel))[ıiuü]n\s+)(?<!\p{L})(?:sırtında(?:ki)?(?!\p{L})|sırtına\s+(?:al|yükle|vur|bağla|as)\p{L}*|sırtla(?:yıp|yarak|r|mış|yan|dığı)(?!\p{L}))`, YUKU_INER = K.u`(?<!\p{L})(?:indir|bırak|koya?r|koyup|aç(?:ar|ıp|ınca|ıyor|tı)|çıkar[ıt]|boşalt|fırlat|düş(?:er|ür|ü)|uzat|teslim|dağıt)\p{L}*`;
const KUCAKLAR = "(?:clutch|hug|hold|grip|cradl|press|balanc|support|steady|brac|carry|haul|lugg|lift)(?:ing|ying)", KUCAKLADI = "(?:clutches|hugs|holds|grips|cradles|presses|balances|supports|carries|hauls|lugs)";
// "a thick rolled sage green mat is strapped high on his back" kahramanın tarifindeydi: mat yere açılıp sarılırken bir tanesi daha sırtında duruyordu (260. deneme). Filmde sırttan inen eşya tarifte değil, indiği sahneye kadar sahnede yazılır.
const sirttaTarifi = (karakter, cins) => String(karakter || "").match(new RegExp(`\\s*[;,]\\s*(?:and\\s+)?(?:(?:carrying|with)\\s+)?(?:an?|the|his|her)\\s+(?:[\\w-]+,?\\s+){0,6}?${cins}\\s+(?:is\\s+)?(?:strapped|slung|tied|fastened|secured|carried|resting|worn|hanging)\\b[^,;.]*\\b(?:back|shoulders?)\\b[^,;.]*`, "i"))?.[0] || "";
const kisaAd = (p) => String(p?.karakter || "").slice(0, 90).match(/\b(?:\w*(?:man|woman)|boy|girl)\b/i)?.[0].toLowerCase() || "hero";
const kameradanOnce = (c, cumle) => { const n = c.findLastIndex((z) => KAMERALI.test(z)), yer = n > 0 ? n : c.length; return [...c.slice(0, yer), cumle, ...c.slice(yer)].join(" "); };
export const sirttaTasinan = (p, konu = "") => {
  if (!dolu(p) || !p.nesne?.ad) return p;
  const ad = String(p.nesne.ad).replace(/^(?:the|an?|his|her)\s+/i, "").toLowerCase(), olaylar = p.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr")), k = String(konu).toLocaleLowerCase("tr");
  const tur = (o) => YUKLER.some(([tr, en]) => new RegExp(`(?:${tr})`, "u").test(o) && new RegExp(`\\b(?:${en})s?$`, "i").test(ad)), bas = olaylar.findIndex((o) => SIRTINDA.test(o) && tur(o) && !YUKU_INER.test(o));
  const ilk = bas >= 0 ? bas : SIRTINDA.test(k) && tur(k) ? olaylar.findIndex((o) => tur(o) && /(?<!\p{L})taşı\p{L}*/u.test(o) && !YUKU_INER.test(o)) : -1;
  if (ilk < 0) return p;
  const inen = olaylar.findIndex((o, i) => i > ilk && YUKU_INER.test(o) && (tur(o) || /(?<!\p{L})için(?:den|deki)/u.test(o))), son = inen < 0 ? p.sahneler.length : inen;
  const isim = ad.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), cins = ad.split(" ").at(-1), tarifi = inen < 0 ? "" : sirttaTarifi(p.karakter, cins), bag = /^(?:bag|backpack|rucksack|satchel|sack|pack|basket|pannier)$/.test(cins) ? "strapped" : "tied", esya = `the\\s+(?:${isim}|(?:[\\w-]+\\s+)?${cins})`, sirtta = new RegExp(`\\b(?:on|to|over|across)\\s+(?:his|her)\\s+(?:back|shoulders?)\\b`, "i");
  return her(tarifi ? { ...p, karakter: String(p.karakter).replace(tarifi, "") } : p, (m, i) => {
    if (i < ilk || i > son) return m;
    const c = cumleler(m), o = c[0]?.match(/^(?:[^.]{0,40}?,\s+)?(he|she)\b/i)?.[1].toLowerCase(), onun = o === "she" ? "her" : "his";
    // Cümle yoldaşla başlıyorsa yük tarifte durmuyor diye kaybolmaz: kimin sırtında olduğu adıyla yazılır.
    if (!o) return tarifi && i < son && !new RegExp(`\\b${cins}\\b`, "i").test(m) ? kameradanOnce(c, `The ${ad} is ${bag} to the ${kisaAd(p)}'s back.`) : m;
    // Yükü açtığı sahnede çuval göğsüne basılı durmaz, önüne iner.
    if (i === son) return sirtta.test(m) ? m : c.map((z) => z.replace(new RegExp(`\\s*,?\\s*(?:(?:while|still|and)\\s+)?${KUCAKLAR}\\s+(${esya})\\s+(?:\\w+ly\\s+)?(?:to|against)\\s+(?:his|her)\\s+(?:chest|body|stomach)\\b`, "i"), (_, e) => `, ${e} on the ground in front of ${onun === "her" ? "her" : "him"}`)).join(" ");
    if (c.some((z) => new RegExp(`\\b${cins}\\b`, "i").test(z) && sirtta.test(z))) return m;
    const uzerinde = `the ${ad} ${bag} to ${onun} back`;
    let var_ = false;
    const koy = () => { var_ = true; return `, ${uzerinde}`; };
    const y = c.map((z) => (KAMERALI.test(z) ? z : z
      .replace(new RegExp(`\\s*,?\\s*(?:with\\s+)?(?:(?:both|his|her)\\s+){0,2}(?:arms|hands)\\s+(?:wrapped|clasped|locked|clenched|closed)\\s+(?:\\w+ly\\s+)?around\\s+${esya}\\b`, "gi"), koy)
      .replace(new RegExp(`\\s*,?\\s*(?:(?:while|still)\\s+)?${KUCAKLAR}\\s+${esya}\\b(?:\\s+(?:\\w+ly\\s+)?(?:to|against|in|with)\\s+(?:(?:his|her|both)\\s+){1,2}(?:chest|body|stomach|side|arms|hands))?`, "gi"), koy)
      .replace(new RegExp(`\\b${KUCAKLADI}\\s+${esya}\\b(?:\\s+(?:\\w+ly\\s+)?(?:to|against|in|with)\\s+(?:(?:his|her|both)\\s+){1,2}(?:chest|body|stomach|side|arms|hands))?`, "gi"), () => { var_ = true; return `carries the ${ad} on ${onun} back`; })));
    const kopru = /\b(?:rope|suspension|swaying|swinging|hanging)\s+(?:[\w-]+\s+)?bridge\b/i.test(m) && !/\bhands?\b/i.test(y.filter((z) => !KAMERALI.test(z)).join(" ")) && !/\b(?:grip|hold|clutch|grasp)\w*\s+(?:onto\s+)?the\s+(?:[\w-]+\s+){0,2}?ropes?\b/i.test(y.join(" "));
    const ek = [...(var_ ? [] : [`The ${ad} is ${bag} to ${onun} back.`]), ...(kopru ? [`Both ${onun} hands grip the rope railings.`] : [])];
    return [y[0], ...ek, ...y.slice(1)].join(" ");
  });
};
// "both arms wrapped around the white nylon leash as the dog rests on his back ... his mother ... hand reaching toward the leash" (2 Ocak 15:00 videosu, incinen köpeği sırtında taşıyan veteriner):
// sırttaki hayvanın tasması tutulunca karede tasmanın ucuna ikinci bir köpek çizildi, kollar da köpeği tutmuyordu. Hayvan taşınırken eller hayvandadır, tasma yazılmaz.
const TASMA = "(?:the|his|her|its|a)\\s+(?:[\\w-]+,?\\s+){0,4}?(?:leash|lead\\s+rope|dog\\s+lead)", TASMA_ADI = K.i`\b(?:leash|lead\s+rope|dog\s+lead)\b`, TASMA_TAKAR = "dog|puppy|hound|terrier|retriever|labrador|cat|kitten|goat|lamb|calf|fox|wolf";
const TASMAYI_TUTAN = tembel(() => new RegExp(`\\b(?:(?:both|his|her|one)\\s+(?:of\\s+(?:his|her)\\s+)?){0,2}(?:arms?|hands?|fingers|fists?)\\s+(?:\\w+ly\\s+)?(?:wrapped|clasped|locked|clenched|closed|gripping|holding|clutching|grasping|tight|curled)\\s+(?:\\w+ly\\s+)?(?:around\\s+|on\\s+)?${TASMA}\\b`, "gi")), TASMAYA_UZANAN = tembel(() => new RegExp(`\\b(reach(?:es|ing)|stretch(?:es|ing)|extend(?:s|ed|ing)?)\\s+(out\\s+)?(toward|towards|for|to)\\s+${TASMA}\\b`, "gi"));
/** Hayvan sırtta ya da omuzdayken tasma aranmaz: eşyanın adı tasmaysa ve sahne hayvanı taşıtıyorsa doğru. */
export const tasmasizTasinan = (ipucu, metin) => /(?<!\p{L})tasma/iu.test(String(ipucu || "")) && new RegExp(`\\b(?:${TASMA_TAKAR})\\b`, "i").test(metin) && SIRTTA_DURUR.test(metin);
export const tasinaninTasmasi = (p) => {
  if (!dolu(p)) return p;
  const ad = [p.ikinci, p.ucuncu].map((y) => String(y?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").trim()).find((y) => new RegExp(`\\b(?:${TASMA_TAKAR})$`, "i").test(y)), cins = ad?.split(/\s+/).at(-1);
  if (!ad || !p.sahneler.some((x) => TASMA_ADI.test(String(x?.prompt || "")))) return p;
  const kadin = /\b(?:woman|girl|female)\b/i.test(String(p.karakter || "").slice(0, 90)), onun = kadin ? "her" : "his";
  return her(p, (m) => {
    const c = cumleler(m), sirtta = c.some((z) => !KAMERALI.test(z) && new RegExp(`\\b${cins}\\b`, "i").test(z) && SIRTTA_DURUR.test(z)), kucakta = !sirtta && c.some((z) => new RegExp(`\\b${cins}\\b`, "i").test(z) && /\bin\s+(?:both\s+)?(?:his|her)\s+arms\b/i.test(z));
    if (!TASMA_ADI.test(m) || !(sirtta || kucakta) || /\b(?:lowers?|puts?|sets?|places?)\b[^.]*\bthe\s+(?:[\w-]+\s+){0,2}?(?:dog|puppy|hound|cat|lamb|goat)\b/i.test(c[0])) return m;
    return c.map((z) => {
      if (!TASMA_ADI.test(z)) return z;
      const y = z.replace(TASMAYI_TUTAN, sirtta ? `both hands holding the ${ad}'s legs in front of ${onun} chest` : `both arms wrapped around the ${ad}`).replace(TASMAYA_UZANAN, (_, f, d = "", e) => `${f} ${d}${e} the ${ad}`);
      const kalan = y.replace(/[.!?]+$/, "").split(/,\s+/).filter((q) => !TASMA_ADI.test(q));
      return kalan.length ? `${kalan.join(", ").replace(/^(?:and|while|as|but)\s+/i, "").replace(/^./, (h) => h.toUpperCase())}.` : "";
    }).filter(Boolean).join(" ");
  });
};
// "Ayağı incinen köpeği sırtında taşır" (aynı video): köpeğin neresinin incindiği ne karede ne sözde vardı, izleyici onun neden taşındığını anlamadı.
// Yaralı ayak konuda yazılıysa ve filmde sarılmıyor ya da hayvan filmde bulunmuyorsa sargı baştan tarifindedir.
const INCINEN = K.iu`(?<!\p{L})(ayağı|ayakları|patisi|bacağı|kanadı)\s+(?:\p{L}+\s+)?(?:incin|kır[ıi]|yaralan|yaralı|burk|sakat|ezil|kesil|çatla)\p{L}*\s+(?:(?!çocuk|adam|kadın|kız|asker|işçi|dede|nine)\p{L}+\s+){0,2}?(köpe|kedi|kuş|kuzu|keçi|at(?!let|eş)|eşe|tilki|kurt|kurd|martı|leyle|güverc|kartal|serçe|geyi|ceylan|yavru|buzağı)`, SARAR_BULUR = K.iu`(?<!\p{L})(?:sar(?:ar|ıp|ıyor|dı|ınca|mak)|sargı|bandaj|atel|merhem|tedavi|iyileş|bul(?:ur|up|uyor|du|an)|rastla|karşılaş|fark\s+ed|görür|görünce|çözer)\p{L}*`;
export const yaraliHayvan = (p, konu = "") => {
  const m = String(konu).match(INCINEN);
  if (!m || !dolu(p) || SARAR_BULUR.test(String(konu)) || p.sahneler.some((x) => SARAR_BULUR.test(String(x?.olay || "")) || SARGI_SARILIR.test(String(x?.prompt || "")))) return p;
  const yer = ["ikinci", "ucuncu"].find((y) => p[y]?.tarif && SARGILANAN.test(String(p[y].ad || "").trim()));
  if (!yer || /\b(?:bandage|splint|cast|wrapped|limp)/i.test(p[yer].tarif)) return p;
  const ad = String(p[yer].ad), yara = /kanad/i.test(m[1]) ? "left wing" : /\b(?:bird|gull|seagull|owl|eagle|stork|pigeon|dove|crow|sparrow)$/i.test(ad) ? "left leg" : /\b(?:horse|foal|donkey|goat|lamb|sheep|calf|deer|fawn|gazelle)$/i.test(ad) ? SARGI_YERI.leg : SARGI_YERI.paw;
  return { ...p, [yer]: { ...p[yer], tarif: sargiylaYaz(p[yer].tarif, yara) } };
};
// "the bandaged paw, a small white cotton bandage wrapped around a golden furry paw" ayrı bir eşya gibi yazılıyordu (252. deneme): karede kopuk pati çizilir, köpeğin ayağı da ilk iki sahnede sargısızdı.
// Sargı hayvanın tarifine geçer, her sahnede aynı ayaktadır. Sargının filmde sarıldığı ya da çözüldüğü hikâyeye dokunulmaz.
const SARGILI_UZUV = K.i`^(?:the|an?|his|her|its)\s+(?:(?:small|white|dusty|tiny)\s+)?bandaged\s+(?:(?:front|hind|back|left|right)\s+){0,2}(paw|leg|foot|hoof|wing|ear|tail)$`, SARGI_SARILIR = K.i`\b(?:wraps?|wrapping|wound|winds|bandag(?:es|ing)\s+(?:the|its|his|her)|ties|tying|unwraps?|unwinds?|removes?|tightens?)\b[^.]*\b(?:bandage|cloth|gauze|paw|leg|wing|hoof)\b`;
const SARGI_YERI = { paw: "front left paw", leg: "front left leg", foot: "front left foot", hoof: "front left hoof", wing: "left wing", ear: "left ear", tail: "tail" };
const SARGILANAN = K.i`\b(?:dog|puppy|hound|terrier|cat|kitten|fox|wolf|lamb|sheep|ewe|goat|kid|calf|cow|deer|fawn|gazelle|horse|foal|donkey|bird|gull|seagull|owl|eagle|hawk|falcon|stork|swan|goose|duck|pigeon|dove|crow|rabbit|hare|bear|cub|lion|tiger|elephant|monkey)$`;
// Tarif yirmi dört sözcükte kesilir: sona yazılan sargı kesilince köpek sargısız çiziliyordu (2 Ocak 15:00 videosu). Hayvanın adının hemen ardına yazılır.
const SUS_PARCA = K.i`^(?:and\s+)?(?:(?:four|two)\s+(?:\w+\s+)?legs|calm|obedient|loyal|gentle|friendly|standing\b.*)$`; // sargıya yer açar
const sargiylaYaz = (tarif, uzuv) => {
  const c = String(tarif).replace(/[.,;\s]+$/, "").split(/,\s+/).filter((x, k) => !k || !SUS_PARCA.test(x.trim())), i = Math.max(0, c.findIndex((x) => !/(?:ed|sized|old|haired|coated|size|young|small|large|big|thin|lean|tiny)$/i.test(x.trim()))), sargi = `a clean white bandage around its ${uzuv}`;
  c[i] += / with /i.test(c[i]) ? `, ${sargi}` : ` with ${sargi}`;
  return c.join(", ");
};
export const sargiliHayvan = (p) => {
  const uzuv = String(p?.nesne?.ad || "").trim().match(SARGILI_UZUV)?.[1]?.toLowerCase();
  if (!uzuv || !dolu(p) || p.sahneler.some((x) => SARGI_SARILIR.test(String(x?.prompt || "")))) return p;
  const yer = ["ikinci", "ucuncu"].find((y) => p[y]?.tarif && SARGILANAN.test(String(p[y].ad || "").trim()));
  if (!yer) return p;
  const { nesne, ...kalan } = p, tarif = p[yer].tarif;
  return { ...kalan, [yer]: { ...p[yer], tarif: /\bbandage/i.test(tarif) ? tarif : sargiylaYaz(tarif, SARGI_YERI[uzuv]) } };
};
// "sırtındaki köpeği dik yokuşta taşır": iki kolu sırtındaki köpeğe dolanıyordu, ikinci sahnede köpek hiç yoktu (orada torun var diye çıkarılmıştı), üçüncüde yine sırtından indi (246. deneme).
// Sırta alınan canlı yere inene kadar her sahnede oradadır: hayvan omuzların üstünde yatar, bacakları göğsün önünde iki elle tutulur; insan sırta biner. Eli dolu olanın elinden tutulmaz.
// Türkçe ad belirtme hâlindedir: "torunu sırtında" değil "torununu sırtında".
const SIRTTAKI_CANLI = [["köpeği|köpeğini|tazıyı|tazısını", K.i`\b(?:dog|puppy|hound|terrier)\b`, 1], ["kuzuyu|kuzusunu", K.i`\blamb\b`, 1], ["koyunu|koyununu", K.i`\b(?:sheep|ewe)\b`, 1], ["keçiyi|keçisini|oğlağı|oğlağını", K.i`\b(?:goat|kid)\b`, 1], ["buzağıyı|buzağısını|danayı", K.i`\bcalf\b`, 1], ["geyiği|karacayı|ceylanı", K.i`\b(?:deer|fawn|gazelle)\b`, 1], ["tilkiyi|kurdu", K.i`\b(?:fox|wolf)\b`, 1],
  ["torununu|çocuğu|çocuğunu|oğlunu|oğlanı|kızını|kızı|kardeşini|bebeği|bebeğini", K.i`\b(?:grand(?:son|daughter|child)|child|boy|girl|son|daughter|brother|sister|toddler|baby)\b`], ["dedeyi|dedesini|nineyi|ninesini|babasını|annesini|yaralıyı|arkadaşını|dostunu|yolcuyu|adamı|kadını|askeri", K.i`\b(?:grand(?:father|mother)|father|mother|man|woman|friend|companion|soldier|hiker|climber|traveler)\b`]];
// Canlının cümlesi kahramanın sırtını, omzunu söylüyorsa o canlı karede kahramana bitişiktir: öteki kişi yüzünden sahneden çıkarılamaz.
export const SIRTTA_DURUR = K.i`\b(?:on|onto|over|across|against|around)\s+(?:both\s+(?:of\s+)?)?(?:his|her|the\s+(?:[\w-]+\s+){0,2}[\w-]+['’]s)\s+(?:upper\s+|lower\s+|broad\s+|bent\s+)?(?:back|shoulders)\b`;
const TASINAN_TARIF = K.gi`,\s*(?:and\s+)?(?:(?:lying|resting|sitting|riding|draped|slung|carried|held|perched|hanging)\s+)+(?:on|across|over|in|against)\s+(?:(?:his|her|a|the)\s+)?(?:[\w-]+['’]s\s+)?(?:upper\s+)?(?:back|shoulders?|arms|chest)\b[^,.;]*`;
// "A small brown and yellow songbird with soft feathers, perched on a thin white cloth, beak gently holding the cloth" (2 Ocak 09:00): tarif her sahneye ve portreye girer; kuş sepete konurken de bezin üstünde duruyor, gagasında bez tutuyordu.
// Hayvanın tarifi yalnız bedenini anlatır; ne yaptığını sahne söyler. "Standing on four legs" bedendir, kalır.
const TARIFTE_DURUS = K.gi`,?\s*(?:\band\s+)?(?:\b(?:its\s+)?(?:head|chin|body|wings|front\s+paws)\s+)?\b(?:\w+ly\s+)?(?:perched|perching|sitting|seated|lying|resting|sleeping|asleep|dozing|nestled|crouch(?:ed|ing)|curled|huddled|tucked|standing|hanging)\s+(?:(?:up|upright|still|firmly|quietly|alone|peacefully|soundly|calmly|deeply|comfortably)\s+)?(?:on|in|inside|atop|upon|at|among|beneath|under|beside|near|against)\s+(?!(?:its|two|four|three|one|all|orange|short|long|thin|strong|sturdy|webbed)\b)[^,.;]*`;
const TARIFTE_TUTAR = K.gi`,?\s*(?:\b(?:and|with)\s+)?(?:\b(?:its|a|the)\s+)?\b(?:beak|mouth|jaws|claws|talons|paws|teeth|trunk)\s+(?:\w+ly\s+)?(?:holding|gripping|clutching|carrying|clasping|clamped\s+(?:on|around))\b[^,.;]*`;
// "A small pink baby paw print on its side" (359. deneme): sandığın sahibi insan bebeğidir, izi pati değil avuçtur. Filmde bir hayvan varsa pati onundur.
const PATI_IZI = K.gi`\bpaw[\s-]?(prints?)\b`;
const bebekIzi = (p) => {
  const tarifler = [p.karakter, p.ikinci?.tarif, p.ucuncu?.tarif].map((x) => String(x || ""));
  if (!tarifler.some((x) => /\b(?:infant|human\s+baby)\b/i.test(x)) || tarifler.some((x) => /\b(?:fur|furry|paws?|tail|muzzle|snout|whiskers|puppy|kitten|dog|cat|bear|fox|wolf)\b/i.test(x))) return p;
  const d = (x) => (typeof x === "string" ? x.replace(PATI_IZI, "hand$1") : x), y = { ...p, ...(p.nesne?.tarif ? { nesne: { ...p.nesne, tarif: d(p.nesne.tarif) } } : {}), sahneler: p.sahneler.map((s) => ({ ...s, prompt: d(s.prompt), ...(s.ara ? { ara: d(s.ara) } : {}) })) };
  return JSON.stringify(y) === JSON.stringify(p) ? p : y;
};
// "A penguin with two feathered wings ..., standing on two taloned feet" (370. deneme): pençe yırtıcı kuşundur. Penguenin, ördeğin ayağı perdelidir; penguenin kanadı tüylü değil kısa ve sert bir yüzgeçtir.
const PERDELI = K.i`\b(?:penguins?|ducks?|ducklings?|goose|geese|goslings?|swans?|cygnets?|(?:sea)?gulls?|pelicans?|puffins?|flamingos?|albatross|cormorants?)\b`, PENCELI_AYAK = K.gi`\b(?:taloned|clawed)\s+(feet|foot)\b|\b(?:sharp\s+)?talons\b`, TUYLU_KANAT = K.gi`\b(?:two\s+)?feathered\s+wings\b`;
export const perdeliAyak = (p) => {
  if (!dolu(p)) return p;
  const duzelt = (t) => (typeof t !== "string" || !PERDELI.test(turu(t)) ? t : (/\bpenguins?\b/i.test(turu(t)) ? t.replace(TUYLU_KANAT, "two short stiff flippers") : t).replace(PENCELI_AYAK, (_, a) => `webbed ${a || "feet"}`));
  const kisi = (k) => (k?.tarif ? { ...k, tarif: duzelt(k.tarif) } : k);
  return { ...p, karakter: duzelt(p.karakter), ...(p.ikinci ? { ikinci: kisi(p.ikinci) } : {}), ...(p.ucuncu ? { ucuncu: kisi(p.ucuncu) } : {}) };
};
// "The Antarctic coastline lies on the left, the icy shelf stands on the right. The frozen ocean lies on the left, the ice shelf stands on the right." (370. deneme): sol ve sağ iki kez kuruluyor, model iki buz sahanlığı çizer. Aynı şeyi yineleyen ikinci düzen düşer.
const SOL_SAG = K.i`^the\s+([^.,]+?)\s+(?:lies?|stands?|sits?|rises?|stretch(?:es)?|is)\s+on\s+the\s+(?:left|right),\s+(?:and\s+)?the\s+([^.,]+?)\s+(?:lies?|stands?|sits?|rises?|stretch(?:es)?|is)\s+on\s+the\s+(?:left|right)[.]?$`;
export const ikiDuzen = (p) => {
  const c = cumleler(p?.dunya), ilk = c.findIndex((x) => SOL_SAG.test(x)), m = c[ilk]?.match(SOL_SAG), son = (x) => x.toLowerCase().split(/\s+/).at(-1);
  if (!m) return p;
  const kalan = c.filter((x, i) => { const n = i > ilk && x.match(SOL_SAG); return !n || ![n[1], n[2]].some((a) => [m[1], m[2]].some((b) => son(a) === son(b))); });
  return kalan.length === c.length ? p : { ...p, dunya: kalan.join(" ") };
};
export const hayvanTarifi = (p) => {
  if (!dolu(p)) return p;
  const yalin = (y) => {
    const t = String(y?.tarif || ""), kisa = t.replace(TARIFTE_TUTAR, "").replace(TARIFTE_DURUS, "").replace(/\s+([,.])/g, "$1").replace(/^[,\s]+/, "").trim();
    return t === kisa || !HAYVANIN_BEDENI.test(t) || /\b(?:man|woman|men|women|boys?|girls?|person|\w*people|crowd|villagers|soldiers|children|child|infant|toddler|human)\b/i.test(t) || kisa.split(/\s+/).length < 5 ? y : { ...y, tarif: kisa };
  };
  const [ikinci, ucuncu] = [p.ikinci, p.ucuncu].map((y) => (y?.tarif ? yalin(y) : y));
  return bebekIzi(ikinci === p.ikinci && ucuncu === p.ucuncu ? p : { ...p, ikinci, ucuncu });
};
// "A palm-sized unfinished wooden boat" (360. deneme): son sahnede "tamamlanan tekne suyun üzerinde süzülür" ama tek tarif ona da "unfinished" yazıyordu. Film bitirmeyle sonlanıyorsa yarım sözü tariften ve dünyadan çıkar, bitene kadarki sahnelere geçer.
const YARIM_SOZU = "(?:unfinished|half-(?:built|finished|made|complete|completed|woven|knitted|carved|sewn|painted)|incomplete|partially\\s+(?:built|finished))", YARIM_TARIF = K.i`^((?:the|an?)\s+)?((?:[\w-]+,?\s+){0,3}?)(unfinished|half-(?:built|finished|made|complete|completed|woven|knitted|carved|sewn|painted)|incomplete|partially\s+(?:built|finished)),?\s+`;
export const bitenEsya = (p) => {
  const s = Array.isArray(p?.sahneler) ? p.sahneler : [], tarif = String(p?.nesne?.tarif || ""), m = tarif.match(YARIM_TARIF), son = yapilanAd(p?.nesne?.ad).split(/\s+/).at(-1), bitti = (x) => YAPIM_BITTI_TR.test(String(x?.olay || "").toLocaleLowerCase("tr"));
  if (!m || s.length < 2 || !son || !bitti(s.at(-1)) || !dolu(p)) return p;
  const ilk = s.findIndex(bitti), at = new RegExp(`\\b(an?\\s+)?${YARIM_SOZU},?\\s+((?:[\\w-]+\\s+){0,3}?${son}\\b)`, "gi"), yalin = (x) => x.replace(at, (_, bir, ad) => (bir ? `${bir[0]}${/^[aeiou]/i.test(ad) ? "n" : ""} ` : "") + ad), ad = `${m[2]}${tarif.slice(m[0].length)}`;
  return { ...p, dunya: typeof p.dunya === "string" ? yalin(p.dunya) : p.dunya, nesne: { ...p.nesne, ad: yalin(String(p.nesne.ad)), tarif: m[1] && !/^the/i.test(m[1]) ? `${m[1][0]}${/^[aeiou]/i.test(ad) ? "n" : ""} ${ad}` : `${m[1] || ""}${ad}` }, sahneler: s.map((x, i) => (i >= ilk ? { ...x, prompt: yalin(x.prompt) } : new RegExp(`\\b${YARIM_SOZU}\\b`, "i").test(x.prompt) ? x : { ...x, prompt: yarimYaz(x.prompt, p.nesne.ad, m[3].toLowerCase()) })) };
};
// "Kadın, ipek keseyi hiç açmadan fincanın içine bırakır" (378. deneme, çay poşetinin icadı): eşya kartı "the small silk tea bags" diye çoğul yazıldığı için bir fincana bütün keseler birden atılıyordu.
// Başka sahnede çoğul anılan ("keselere") şey bu olayda teklikse ("keseyi") ve olayda başka çoğul iş yoksa, el işi eşyaların birine yapılır. Çifti tek eşya olan şey (gözlük, makas, dürbün) değişmez.
const CIFT_ESYA = K.i`\b(?:binoculars|glasses|scissors|tweezers|pliers|tongs|shears|pincers|goggles|spectacles|bellows|trousers|pants|jeans|shorts|stairs|canvas|lens|headphones|earphones|handcuffs|reins)$`;
export const birTanesi = (p) => {
  const s = Array.isArray(p?.sahneler) ? p.sahneler : [], ad = String(p?.nesne?.ad || "").trim().replace(/^(?:the|an?)\s+/i, ""), kucuk = (x) => String(x?.olay || "").toLocaleLowerCase("tr");
  if (!/[^s]s$/i.test(ad) || CIFT_ESYA.test(ad) || !/^[\w' -]+$/.test(ad) || !dolu(p)) return p;
  const kokler = new Set(s.flatMap((x) => [...kucuk(x).matchAll(/(?<!\p{L})(\p{L}{3,}?)l[ae]r(?:[ıi]?n?(?:[ıiae]|d[ae]n?|[ıi]n)?)?(?!\p{L})/gu)].map((m) => m[1]))), at = new RegExp(`\\b(drops|dips|lowers|lifts|places|puts|picks\\s+up|raises|opens|tears\\s+open|throws|tosses|holds|takes|hands)\\s+the\\s+(?=${ad}\\b)`, "i");
  let degisti = false;
  const sahneler = s.map((x) => {
    const o = kucuk(x), tek = [...o.matchAll(/(?<!\p{L})(\p{L}{3,}?)(?:y[ıiuü]|[ıiuü])(?!\p{L})/gu)].some((m) => kokler.has(m[1]) || kokler.has(m[1].replace(/ğ$/, "k").replace(/b$/, "p").replace(/c$/, "ç").replace(/d$/, "t")));
    if (!tek || /\p{L}l[ae]r[ıi](?!\p{L})/u.test(o) || /(?<!\p{L})(?:her|bütün|tüm|hepsi\p{L}*)(?!\p{L})|tek tek|birer/u.test(o) || !at.test(x.prompt)) return x;
    degisti = true;
    return { ...x, prompt: x.prompt.replace(at, "$1 one of the ") };
  });
  return degisti ? { ...p, sahneler } : p;
};
// "the cream-colored brick-sized device" (379. deneme, ilk cep telefonu): yazar eşyaya "cihaz" deyince kare modeli telefon değil düğmeli bir kutu çiziyordu. Buluş ve ilkler filminde genel adın yerine konunun eşyası yazılır.
const GENEL_ESYA = "(?:electronic\\s+|electrical\\s+|mechanical\\s+|communication\\s+|handheld\\s+)?(?:device|apparatus|contraption|gadget|machine|object|invention|instrument|equipment|item)";
const BULUS_KONUSU = K.u`(?<!\p{L})(?:ilk(?!\p{L})|icad|icat|keşf|bulunuş|bul(?:du|an|muş)|tarihi|doğuşu|ortaya\s+çık|nasıl\s+(?:çalış|yapıl))`;
const BULUS_ESYASI = birKez(() => `cep telefon|mobile phone
akıllı telefon|smartphone
telefon|telephone
radyo|radio
televizyon|television set
bilgisayar|computer
hesap makine|calculator
yazı makine|typewriter
dikiş makine|sewing machine
çamaşır makine|washing machine
fotoğraf makine|camera
kamera|camera
mikrofon|microphone
gramofon|gramophone
pusula|compass
mikroskop|microscope
teleskop|telescope
termometre|thermometer
matbaa|printing press
buzdolab|refrigerator
ampul|light bulb
zımba|stapler
dürbün|pair of binoculars
telgraf|telegraph key
projeksiyon|film projector
hoparlör|loudspeaker
elektrikli süpürge|vacuum cleaner
elektrik süpürge|vacuum cleaner
saç kurutma|hair dryer
mikrodalga|microwave oven
tost makine|toaster
kahve makine|coffee machine
buhar makine|steam engine
daktilo|typewriter
robot|robot
uçak|airplane
bisiklet|bicycle
motosiklet|motorcycle
otomobil|automobile
araba|automobile
asansör|elevator
traktör|tractor
şemsiye|umbrella
fermuar|zipper
barometre|barometer
saat|clock`.split("\n").map((x) => x.split("|")));
export const bulusunEsyasi = (p, konu) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), ad = String(p?.nesne?.ad || "").trim(), ne = BULUS_KONUSU.test(k) && BULUS_ESYASI().find(([tr]) => new RegExp(`(?<!\\p{L})${tr}`, "u").test(k))?.[1];
  const genel = ne && dolu(p) && ad.match(new RegExp(`^(.*?)\\b${GENEL_ESYA}$`, "i"));
  if (!genel || BULUS_ESYASI().some(([, en]) => new RegExp(`\\b${en}\\b`, "i").test(`${ad} ${p.nesne.tarif}`))) return p;
  const at = new RegExp(`(\\b(?:the|an?|his|her|its|this|that)\\s+(?:(?!(?:of|in|on|with|and|from|to)\\b)[\\w-]+,?\\s+){0,5}?)${GENEL_ESYA}\\b(?!['’]?s?\\s+(?:shop|room|gun|operator|parts?|oil))`, "gi"), yaz = (x) => String(x || "").replace(at, `$1${ne}`), tarif = yaz(p.nesne.tarif);
  return { ...p, dunya: typeof p.dunya === "string" ? yaz(p.dunya) : p.dunya, nesne: { ...p.nesne, ad: `${genel[1]}${ne}`, tarif: ne === "mobile phone" && !/\bantenna\b/i.test(tarif) ? tarif.replace(/\bmobile phone(\s+with)?\b/i, (_, ile) => `mobile phone with a short black antenna${ile ? " and" : ""}`) : tarif }, sahneler: p.sahneler.map((x) => ({ ...x, prompt: yaz(x.prompt) })) };
};
// "Mühendis herkesin şaşkın bakışları altında duruyordu!" (379. deneme): söz bakanları anlatıyor, karede kahramandan başka kimse yoktu.
const HERKES_BAKAR = K.u`(?<!\p{L})(?:herkes(?:in)?|insanlar(?:ın)?|kalabalı[kğ](?:ın)?|(?:yoldan|gelip)\s+geçenler(?:in)?)\s+(?:(?!(?:sanıyor|değil|için|gibi)(?!\p{L}))\p{L}+\s+){0,2}?(?:bakışlar\p{L}*|(?:bakı|izli|seyredi)yor\p{L}*|bakakal\p{L}*)(?!\p{L})`;
const BASKALARI = K.i`\b(?:people|passers-?by|pedestrians?|crowds?|onlookers|bystanders|villagers|townspeople|townsfolk|neighbou?rs|children|men|women|guests|workers|sailors|soldiers|everyone|spectators|audience|customers|passengers|students|others|faces)\b`;
export const bakanlarGorunur = (p) => {
  if (!dolu(p)) return p;
  let degisti = false;
  const sahneler = p.sahneler.map((x) => {
    if (!HERKES_BAKAR.test(String(x?.seslendirme || "").toLocaleLowerCase("tr")) || BASKALARI.test(x.prompt)) return x;
    const c = cumleler(x.prompt), k = c.findLastIndex((z) => KAMERALI.test(z)), ona = /\b(?:she|her)\b/i.test(c[0]) ? "her" : /\b(?:he|his|him)\b/i.test(c[0]) ? "him" : "";
    if (k < 1 || !ona || /\b(?:screen|photo(?:graph)?|underwater|desert|outer\s+space)\b/i.test(x.prompt)) return x;
    degisti = true;
    c.splice(1, 0, `Several people in the background turn their heads to look at ${ona}.`);
    return { ...x, prompt: c.join(" ") };
  });
  return degisti ? { ...p, sahneler } : p;
};
// "Ağır bir kitabın arasına canlı bir papatya yerleştirir" (361. deneme): olay ana eşyayı adıyla söylüyor, resim cümlesi yalnız kitabı çekişi anlatıyordu; filmin çiçeği ilk karede yoktu.
// 315 filmde eşyası olayda anılan 269 sahnenin altısı böyleydi. Yalnız bu listedeki adlar tanınır; "saatçi", "saat kulesi", "tekerlekli sandalye", aranan ya da yitik eşya sayılmaz.
const ESYA_ADLARI = birKez(() => `flower bouquet daisy rose tulip|çiçe[kğ] papatya gül lale buket karanfil
letter envelope|mektu[pb] zarf
book diary notebook journal|kita[pb] defter günlü[kğ]
key|anahtar
ring|yüzü[kğ]
watch clock|saat
lantern lamp torch flashlight|fener lamba
candle|mum
photograph photo|fotoğraf
box chest|kutu sandı[kğ]
basket|sepet
bell|çan zil
violin|keman
flute|flüt kaval
whistle|düdü[kğ]
drum|davul
guitar|gitar
compass|pusula
map|harita
umbrella|şemsiye
scarf shawl|atkı şal
hat cap|şapka kasket
kite|uçurtma
doll|bebe[kğ]
bread loaf|ekme[kğ] somun
cup mug teapot|fincan bardak çaydanlı[kğ]
jar|kavanoz
bottle|şişe
hammer|çeki[çc]
axe|balta
shovel|küre[kğ]
mirror|ayna
bucket|kova
blanket quilt|battaniye yorgan
seed|tohum
egg|yumurta
necklace pendant locket|kolye
bracelet|bilezi[kğ] bileklik
bag suitcase backpack|çanta bavul
radio|radyo
apple|elma
glasses|gözlü[kğ]
helmet|miğfer kask baret
glove mitten|eldiven`.split("\n").map((x) => x.split("|")).map(([en, tr]) => [new RegExp(`\\b(?:${en.replace(/ /g, "|")})e?s?$`, "i"), new RegExp(`(?<![\\p{L}'’])(?:${tr.replace(/ /g, "|")})(?:l[ae]r)?(?:[ıiuü]m?|y[ıiuüae]|s[ıiuü]|[ıiuü]n(?:[ıiuü]n)?|n[ıiuü]n|[ae]|(?:s?[ıiuü])?n[ıiuüae]|(?:s?[ıiuü]n)?[dt][ae]n?|yl[ae]|l[ae])?(?![\\p{L}'’])(?!\\s+(?:kule|kay|desen|koku|rengi|şekli|sesi|dükkan|dükkân|fabrika|tarla|bahçe|satıcı|sonra|önce|boyunca))`, "iu")]));
const ESYA_YOK = K.iu`(?<!\p{L})(?:ara(?:r|yıp|yarak|maya|makta)|kayıp|kaybol\p{L}*|kaybet\p{L}*|kaybed\p{L}*|yitir\p{L}*|çalın\p{L}*|özle\p{L}*|hatırla\p{L}*|hayal\p{L}*|düşün\p{L}*|bulama\p{L}*|yok|yoktur|olmadığı\p{L}*|batar|yanar|kül)(?!\p{L})`;
export const olaydakiEsya = (ad, olay) => {
  const kisa = String(ad || "").trim().split(/\s+(?:of|with|from|in|on|for)\s+/i)[0].replace(/[^\p{L}\d]+$/u, ""), soz = ESYA_ADLARI().find(([en]) => en.test(kisa));
  return Boolean(soz && typeof olay === "string" && soz[1].test(olay) && !ESYA_YOK.test(olay));
};
// "He applies dark green paint to his cheek" (363. deneme, ağaç rolündeki çocuk): sonraki iki sahnede yüz tertemizdi, çocuğun ağaç olduğu anlaşılmıyordu.
const YUZU_BOYAYAN = K.i`^(?:he|she|the\s+[\w\s-]{2,30}?)\s+(?:\w+ly\s+)?(?:applies|paints|smears|dabs|brushes|spreads|strokes|rubs)\s+(?:a\s+\w+\s+of\s+)?((?:[\w-]+\s+){0,2}?)(?:face\s+)?(paint|makeup|greasepaint|soot|ash|war\s+paint)\s+(?:\w+\s+)?(?:to|on|onto|over|across)\s+(his|her)\s+(?:own\s+|\w+\s+)?(cheeks?|face|forehead|nose)\b`;
const BOYA_GIDEN = K.i`\b(?:wip|wash|rins|scrub|clean|remov|peel)(?:es?|ing|s)\b[^.]*\b(?:paint|makeup|face|cheeks?|soot|ash)\b|\bbare\s+face\b`;
export const yuzBoyasi = (p) => {
  if (!Array.isArray(p?.sahneler)) return p;
  let iz = "";
  return { ...p, sahneler: p.sahneler.map((x) => {
    const metin = String(x?.prompt || "");
    if (BOYA_GIDEN.test(metin)) iz = "";
    const eski = iz, c = metin.split(/(?<=[.!?])\s+(?=[A-Z])/), m = c.map((y) => y.match(YUZU_BOYAYAN)).find(Boolean);
    if (m) iz = `${`${m[1]}${m[2]}`.replace(/^(?:the|some|more|thick)\s+/i, "").replace(/^./, (h) => h.toUpperCase())} covers ${m[3].toLowerCase()} ${/face/i.test(m[4]) ? "face" : /cheek/i.test(m[4]) ? "cheeks" : m[4].toLowerCase()}.`;
    return !eski || m || /\b(?:paint|makeup|soot|ash)\b/i.test(metin) || !/\b(?:he|she|his|her)\b/i.test(metin) ? x : { ...x, prompt: [c[0].replace(/[^.!?]$/, "$&."), eski, ...c.slice(1)].join(" ") };
  }) };
};
// "The wire fence stands in the center ... the wire fence stands on the right" (362. deneme): aynı çit mekânda hem ortada hem sağdaydı, iki çit çiziliyordu. İlk yeri kalır.
const YERI_SOYLEYEN = K.i`^(?:and\s+)?the\s+(?:[\w'-]+\s+){0,3}?([\w'-]+)\s+(?:stands?|lies|sits?|is|rises?|hangs?|rests?|runs?)\s+(?:\w+\s+)?(?:in|on|at|to)\s+the\s+(?:far\s+)?(left|right|center|centre|middle)(?:\s+side)?$`;
// "A narrow ancient stone street ... The street lies on the left" (2 Ocak 15:00 videosu): filmin geçtiği sokağın kendisi bir yanda duramaz. "a small clinic door at the far end ... the clinic stands on the right" de aynı yapıya iki yer verir.
const YERIN_KENDISI = K.i`^(?:(?:(?:interior|exterior)\s+of\s+|inside\s+)?an?\s+(?:[\w'-]+,?\s+){0,6}?(?=(?:street|alley(?:way)?|lane|corridor|hallway|tunnel|square|courtyard|stairwell)\b)|(?:interior\s+of\s+|inside\s+)an?\s+(?:[\w'-]+,?\s+){0,6}?(?=(?:room|kitchen|workshop|bakery|classroom|cabin|cave)\b))(\w+)\b`, UCTA_DURAN = K.gi`\b([\w'-]+)(?:\s+(?:door|doorway|entrance|gate))?\s+(?:stands?\s+|is\s+|visible\s+)?at\s+the\s+(?:far\s+|other\s+)?end\b`;
export const tekYerde = (p) => {
  if (typeof p?.dunya !== "string") return p;
  const yeri = new Map(), kendisi = p.dunya.match(YERIN_KENDISI)?.[1]?.toLowerCase();
  if (kendisi) yeri.set(kendisi, "middle");
  for (const [, ad] of p.dunya.matchAll(UCTA_DURAN)) yeri.set(ad.toLowerCase(), "middle");
  const dunya = p.dunya.split(/(?<=[.!?])\s+/).map((c) => {
    const kalan = c.replace(/[.!?]+$/, "").split(/[,;]\s+/).filter((x) => {
      const m = x.trim().match(YERI_SOYLEYEN);
      if (!m) return true;
      const ad = m[1].toLowerCase(), yer = m[2].toLowerCase().replace(/^cent(?:er|re)$/, "middle"), once = yeri.get(ad);
      if (!once) yeri.set(ad, yer);
      return !once || once === yer || (once !== "middle" && yer !== "middle"); // biri solda biri sağda iki ayrı tezgâh olabilir, ortadaki ile yandaki aynı şeydir
    });
    return kalan.length === c.split(/[,;]\s+/).length ? c : kalan.length ? `${kalan.join(", ").replace(/^(?:and\s+)?\w/, (x) => x.replace(/^and\s+/, "").toUpperCase())}.` : "";
  }).filter(Boolean).join(" ");
  // "The fountain stands on the left, the street on the right" (119. deneme): dünyadan kalkan "sokak sağda" sözü sahnelerden de kalkar.
  const yani = kendisi && dunya !== p.dunya && new RegExp(`,?\\s+(?:and\\s+)?the\\s+(?:[\\w-]+\\s+){0,2}?${kendisi}\\s+(?:(?:lies|stands|sits|is)\\s+)?on\\s+the\\s+(?:left|right)(?=\\.|$)`, "gi");
  return dunya === p.dunya ? p : { ...p, dunya, ...(yani && Array.isArray(p.sahneler) ? { sahneler: p.sahneler.map((x) => { const y = typeof x?.prompt === "string" ? x.prompt.replace(yani, "") : x?.prompt; return y === x?.prompt ? x : { ...x, prompt: y }; }) } : {}) };
};
const HAYVANIN_BEDENI = K.i`\b(?:fur|furry|feathers?|feathered|plumage|paws?|tail|muzzle|snout|beak|hoo(?:f|ves)|wool|fleece|mane|scales|whiskers|wings?|(?:song)?bird|puppy|kitten|dog|cat|donkey|goat|lamb|calf|foal|horse|fox|duck(?:ling)?|owl|fledgling|sparrow)\b`;
const OMUZDA_YATAR = K.u`(?<!\p{L})(?:om(?:uz|z)\p{L}*|sırt(?:ı|ın)\p{L}*)\s+(?:üst\p{L}*\s+)?(?:\p{L}+\s+)?(?:yatan|duran|taşıdığı|asılı|uzanan)(?!\p{L})`;
const cumleBasi = (m, kim) => ((z) => (z && kim.test(z.split(/\s+/).pop()) ? z : ""))(cumleler(m)[0]?.match(/^the\s+((?:[\w-]+\s+){1,3}?)(?=(?:\w+ly\s+)?\w+s\b)/i)?.[1]?.trim());
const BINEK_SIRTI = K.i`\b(?:horse|donkey|mule|camel|elephant|saddle|dragon|boat|cart)\b`;
export const omuzdakiCanli = (p, konu = "") => {
  if (!dolu(p) || p.sahneler.length < 2 || !/(?:man|woman|boy|girl)\b|\bin\s+(?:his|her)\s+(?:[\w-]+\s+)?(?:\d0s|\w+ties|teens)\b/i.test(String(p.karakter || "").slice(0, 90))) return p;
  const olaylar = p.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr")), k = String(konu).toLocaleLowerCase("tr"), yanlar = [p.ikinci, p.ucuncu].map((y) => String(y?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").trim());
  for (const ad of yanlar.filter(Boolean)) {
    const tur = SIRTTAKI_CANLI.find(([, en]) => en.test(ad));
    if (!tur) continue;
    // "sırtındaki köpeği taşır", "köpeği sırtına alır": taşınan belirtme hâlindedir; "köpeğin sırtında" ile "köpek sırtında taşır" başka iştir.
    const tasinir = new RegExp(`(?<!\\p{L})(?:${tur[0]})\\s+(?:(?:kendi|nazikçe|dikkatle|yavaşça|hemen)\\s+)?(?:sırt(?:ında|ına|la)|(?:iki\\s+)?om(?:zun|uz)(?:a|da|un|lar)\\p{L}*)|(?<!\\p{L})(?:sırtındaki|omzundaki|omuzlarındaki)\\s+(?:\\p{L}+\\s+){0,3}?(?:${tur[0]})(?!\\p{L})`, "u"), iner = (o) => YUKU_INER.test(o.replace(/(?<!\p{L})(?:\p{L}+[ae]\s+çıkar|(?:elini|ellerini|kolunu|kollarını|ipi|halatı|dalı)\s+(?:\p{L}+\s+)?uzat)\p{L}*/gu, "")), tasir = (o) => tasinir.test(o) && !iner(o); // "yokuşa çıkarır", "dedesi ona elini uzatır" indirmek değildir
    const bas = olaylar.findIndex(tasir), ilk = bas >= 0 ? bas : tasir(k) ? 0 : -1;
    if (ilk < 0) continue;
    const inen = olaylar.findIndex((o, i) => i > ilk && iner(o)), son = inen < 0 ? p.sahneler.length : inen;
    const cins = ad.split(/\s+/).at(-1).replace(/[^\w-]/g, ""), onu = `the\\s+(?:[\\w-]+\\s+){0,2}${cins}`, adi = `The ${ad}`, kadin = /\b(?:woman|girl|female)\b/i.test(String(p.karakter || "").slice(0, 90));
    // "a small golden retriever ..., lying resting on shoulders" (248. deneme): tarif her sahnede yazılır, duruş orada durmaz.
    const yalin = (y) => (y?.tarif ? { ...y, tarif: y.tarif.replace(TASINAN_TARIF, "") } : y);
    const kahramanAdi = p.sahneler.map((x) => cumleBasi(x?.prompt, INSAN_OZNE)).find((z) => z && !yanlar.some((y) => y && z.endsWith(y.split(/\s+/).pop()))) || String(p.karakter || "").slice(0, 90).match(/\b(?:\w*(?:man|woman)|boy|girl)\b/i)?.[0].toLowerCase() || "hero";
    return her({ ...p, ikinci: yalin(p.ikinci), ucuncu: yalin(p.ucuncu) }, (m, i) => {
      if (i < ilk || i >= son || BINEK_SIRTI.test(m)) return m;
      let c = cumleler(m);
      // "The little brother approaches the traveler ... The dog lies across his shoulders" (252. deneme): cümle kardeşle başlıyorsa "his" kardeşin omzudur; taşıyan kendi adıyla anılır.
      const ozne = cumleBasi(m, INSAN_OZNE), yoldasla = yanlar.find((y) => y && y !== ad && cumleBasi(m, { test: (z) => z === y.split(/\s+/).pop() })), onun = yoldasla ? `the ${kahramanAdi}'s` : ozne ? `the ${ozne}'s` : kadin ? "her" : "his";
      c = c.map((z) => (KAMERALI.test(z) ? z.replace(/\b(?:an?\s+)?(?:extreme\s+)?close-?up(?:\s+shot)?(?:\s+of\s+[^,.]+)?|\b(?:an?\s+)?waist-?up(?:\s+medium)?(?=\s+(?:tracking\s+)?shot\b)/gi, (h) => (/^[a-z]/.test(h) ? "medium wide shot" : "Medium wide shot")).replace(/\bmedium wide shot\s+(?:tracking\s+)?shot\b/gi, "Medium wide shot") : z
        .replace(new RegExp(`\\b(?:both\\s+(?:of\\s+)?)?(?:his|her)\\s+(?:arms|hands)\\s+(?:\\w+ly\\s+)?(?:wrapped|clasped|locked)\\s+(?:\\w+ly\\s+)?around\\s+${onu}(?:\\s+to\\s+(?:support|hold|balance|steady|carry)\\s+its\\s+weight)?(?:\\s+(?:on|over|across)\\s+(?:his|her)\\s+(?:back|shoulders))?`, "gi"), tur[2] ? `both ${kadin ? "her" : "his"} hands holding the ${ad}'s legs in front of ${kadin ? "her" : "his"} chest` : `both ${kadin ? "her" : "his"} hands holding the ${ad}'s legs at ${kadin ? "her" : "his"} sides`)
        .replace(/,?\s*(?:\band\s+)?\bholding\s+(?:his|her|the\s+[\w-]+(?:\s+[\w-]+)?['’]s)\s+hands?(?:\s+for\s+support)?(?=[,.]|\s+(?:as|while)\b)/gi, ", one hand resting on his elbow".replace("his", kadin ? "her" : "his"))));
      const bitisik = c.findIndex((z) => new RegExp(`\\b${cins}\\b`, "i").test(z) && SIRTTA_DURUR.test(z) && !KAMERALI.test(z)), durur = tur[2] ? `${adi} lies across ${onun} shoulders, behind the neck, its legs hanging down over the chest.` : `${adi} rides on ${onun} back, both arms around the neck.`;
      if (bitisik >= 0) return tur[2] && bitisik > 0 && /\b(?:rests?|lies|shifts?|leans?|weight|presses|sits)\b/i.test(c[bitisik]) ? [...c.slice(0, bitisik), durur, ...c.slice(bitisik + 1)].join(" ") : c.join(" ");
      // Son sahnede yazar canlıyı kendi yerine koymuşsa (göğsüne yaslanan köpek) omuza geri çıkarılmaz.
      // Olayı hayvanın hâlâ omuzda olduğunu söylüyorsa "the dog resting near them" ona uymaz.
      if (i === p.sahneler.length - 1 && c.some((z) => new RegExp(`\\b${cins}\\b`, "i").test(z))) return tur[2] && OMUZDA_YATAR.test(olaylar[i]) ? m.replace(new RegExp(`\\b(${onu})\\s+(?:rests|resting|lies|lying|sits|sitting|stands|standing)\\s+(?:\\w+ly\\s+)?(?:near|beside|next\\s+to|by)\\s+(?:them|him|her|both)\\b`, "i"), (_, h) => `${h} lying across the ${kahramanAdi}'s shoulders, its legs hanging down over the chest`) : m;
      const n = c.findLastIndex((z) => KAMERALI.test(z)), yer = tur[2] && !yoldasla ? 1 : n > 0 ? n : c.length;
      return [...c.slice(0, yer), durur, ...c.slice(yer)].join(" ");
    });
  }
  return p;
};
// "Otuz yıl sonra serbest kalır, kapıda bekleyen kızı" (278. deneme): kız "in her late 20s" yazıldı, babası içeri girdiğinde doğmamıştı; olay da onu "saçları ağarmış kadın" diye anlatıyordu. Ayrılık kaç yıl sürdüyse evlat ondan büyüktür, babayla arası yirmi yaştır.
const AYRILIK_YILI = K.iu`(?<!\p{L})(?:(\d{2})|(on|yirmi|otuz|kırk|elli)(?:\s+(beş))?)\s+(?:(?:uzun|koca|tam)\s+)?(?:(?:yıldır|yıl|senedir|sene)(?!\p{L})|(?:yıllık|senelik)(?=\s+(?:hasret|ayrılık|hapis|sürgün|küslük|özlem)))`, AYRI_KALAN = K.iu`(?<!\p{L})(?:hapis|hapse|cezaevi|sürgün|serbest|ayrı|kayıp|kaybol|kaybettiği|görme|dön(?:er|en|üyor|dü)|kavuş|buluş|karşılaş|tanıma|terk|bırakıp)\p{L}*`;
const EVLADI = K.iu`(?<!\p{L})(?:kızı|kızını|kızına|kızıyla|oğlu|oğlunu|oğluna|oğluyla)(?!\p{L})`, KUCUK_EVLAT = K.iu`(?<!\p{L})(?:küçük|minik|bebek|torun\p{L}*|\d+\s+yaş\p{L}*)(?!\p{L})`, AK_SACLI = K.iu`(?<!\p{L})saç(?:ı|ları)\s+(?:ağarmış|aklaşmış|kırlaşmış|beyazlamış|beyaz)|(?<!\p{L})(?:ak|kır|beyaz)\s+saçlı`;
const YETISKIN_ONLUK = K.i`\b(in\s+(?:his|her)\s+)(?:(early|mid|late)[ -]?\s*)?(\d0s|twenties|thirties|forties|fifties|sixties|seventies)\b`, ONLUK_SOZLERI = { twenties: 20, thirties: 30, forties: 40, fifties: 50, sixties: 60, seventies: 70 }, ON_SOZ = { on: 10, yirmi: 20, otuz: 30, kırk: 40, elli: 50 };
const enAzYas = (tarif, enAz) => String(tarif || "").replace(YETISKIN_ONLUK, (m, bas, dilim, on) => {
  const y = (ONLUK_SOZLERI[on.toLowerCase()] || parseInt(on, 10)) + (/late/i.test(dilim || "") ? 8 : /mid/i.test(dilim || "") ? 5 : 2);
  return y >= enAz ? m : `${bas}${enAz % 10 < 4 ? "early" : enAz % 10 < 7 ? "mid" : "late"} ${Math.floor(enAz / 10) * 10}s`;
});
export const ayrilikYasi = (p, konu = "") => {
  const k = String(konu || "").toLocaleLowerCase("tr"), s = k.match(AYRILIK_YILI), yil = s ? (s[1] ? Number(s[1]) : ON_SOZ[s[2]] + (s[3] ? 5 : 0)) : 0;
  if (!dolu(p) || yil < 10 || yil > 50 || !EVLADI.test(k) || KUCUK_EVLAT.test(k) || !AYRI_KALAN.test(k) || !/\b(?:daughter|son|woman|man)\b/i.test(String(p.ikinci?.ad || "")) || !/^(?:an?\s+)?(?:[\w-]+,?\s+){0,3}?(?:wo)?man\b/i.test(String(p.ikinci?.tarif || ""))) return p;
  const ak = p.sahneler.some((x) => { const o = String(x?.olay || "").toLocaleLowerCase("tr"), z = o.match(AK_SACLI); return z && /^(?:\s+(?!adam|baba)\p{L}+)?\s+(?:kız|kadın|oğlu|oğlan|adam[ıa](?!\p{L}))/u.test(o.slice(z.index + z[0].length)); });
  const evlat = Math.max(yil + 5, ak ? 45 : 0), tarif = enAzYas(p.ikinci.tarif, evlat);
  return { ...p, karakter: enAzYas(p.karakter, Math.min(evlat + 20, 78)), ikinci: { ...p.ikinci, tarif: ak && !/\b(?:gr[ae]y|silver|white|salt)[\w-]*\s+(?:[\w-]+\s+){0,2}hair/i.test(tarif) ? tarif.replace(/\bhair\b/i, "hair streaked with grey") : tarif } };
};
// "yaralı köpeği kucağında taşırken" ilk sahnede kollarındaydı, ikincide hiç yoktu, üçüncüde yeniden çıktı (260. deneme): kucağa alınan hayvan ya da çocuk yere inene kadar her sahnede kollardadır.
const KUCAKLANAN = [...SIRTTAKI_CANLI, ["kediyi|kedisini|yavruyu", K.i`\b(?:cat|kitten|cub|pup)\b`, 1]];
export const KUCAKTA_DURUR = K.i`\b(?:in|into|within)\s+(?:both\s+(?:of\s+)?)?(?:his|her|the\s+(?:[\w-]+\s+){0,2}[\w-]+['’]s)\s+(?:arms|lap)\b|\barms\s+(?:\w+ly\s+)?(?:wrapped\s+|locked\s+)?(?:\w+ly\s+)?around\b`;
const YERE_INER = K.u`(?<!\p{L})(?:yere\s+(?:\p{L}+\s+)?(?:bırak|koy|indir|yatır)|(?:bırak|yatır|indir|teslim|uzat|ver)(?:ır|ir|ıp|ip|ar|er|ıyor|iyor)|kucağından|kollarından)\p{L}*`;
const KUCAK_YALIN = ["köpek", "tazı", "kedi", "kuzu", "koyun", "keçi", "oğlak", "buzağı", "geyik", "ceylan", "tilki", "kurt", "yavru", "torunu", "çocuk", "oğlu", "oğlan", "kızı", "kardeşi", "bebek"];
const kucaktanInerYurur = (tur, o) => new RegExp(`(?<!\\p{L})(?:${KUCAK_YALIN.filter((y) => tur[0].split("|").some((w) => w.startsWith(y.slice(0, 3)))).join("|") || "-"})\\s+(?:(?!ve(?!\\p{L}))\\p{L}+\\s+){0,4}?(?:yürü|koş|kalk|zıpla|atla|iner|fırla)\\p{L}*`, "u").test(o);
// Denetim (#1037): köpek minderde uyurken, masada muayene edilirken, sepete yerleştirilirken kollara da yazılınca karede iki köpek çıkar. Hayvanın durduğu yer yazılıysa kucak orada biter; iki eli dolu işte (merdiven, kürek, direksiyon) yazılmaz.
const KONDUGU_YER = K.u`(?<!\p{L})(?:minder|yata[kğ]|yastı[kğ]|masa|sedye|sepet|kafes|kutu|beşi[kğ]|kulübe|yuva|halı|kilim|koltu[kğ]|kanepe|tezgâh|sandık|saman|ağıl|ahır|bagaj|battaniye)\p{L}*[dt][ae](?:ki)?(?!\p{L})|(?<!\p{L})(?:minder|yatağ|yastığ|masa|sedye|sepet|kafes|kutu|beşiğ|kulübe|yuva|halı|kilim|koltuğ|kanepe|tezgâh|sandığ|saman|ağıl|ahır|bagaj|battaniye|sırt|omz|eyer|at)(?:[nsy]?[ıiuü]?n?[ıiuü]?n?)?(?:\s+(?:üstü|içi|üzeri))?[ny]?[ae](?!\p{L})\s+(?:\p{L}+\s+){0,2}?(?:koy|yatır|yerleş|bırak|al|otur|bindir|uzan|kıvrıl|geç|gir)|(?<!\p{L})(?:içeri\s+(?:al|sok|götür)|muayene|yerleştir|koyar|koyup|koyuyor|uyur|uyuyor|uyuyakal|beslen|yemek\s+yer|su\s+içer)\p{L}*`;
const IKI_ELI_DOLU = K.u`(?<!\p{L})(?:iki\s+eli\p{L}*|tırman|kürek|direksiyon|dümen|halat|ip[ei]|yular|kazar|kazıyor|kazma|balta|çekiç|testere|iter|itiyor|iterek|çevirir|düğüm|bağla|dik(?:er|iyor)|yüz(?:er|üyor|erek)|bisiklet|sürer|sürüyor|keman|gitar|saz|piyano|davul|flüt|kaval)\p{L}*`, IKI_EL_INGILIZCE = K.i`\b(?:both\s+(?:\w+\s+)?hands|climb|row(?:s|ing)\b|oars?\b|steer|steering\s+wheel|rope\b|ladder|digs?\b|shovel|swims?\b|pedal)`, CANLI_YERINDE = "(?:lies|lying|sits|sitting|rests|resting|sleeps|sleeping|asleep|stands|standing|walks|walking|runs|running|trots|trotting|curled|curls|crouch\\w*|jumps|leaps|follows|waits|waiting|perche[sd]|on|onto|inside|in|into|beside|near|next\\s+to|under|beneath|behind|at)";
export const kucaktakiCanli = (p, konu = "") => {
  if (!dolu(p) || p.sahneler.length < 2 || !/(?:man|woman|boy|girl)\b/i.test(String(p.karakter || "").slice(0, 90))) return p;
  const olaylar = p.sahneler.map((x) => String(x?.olay || "").toLocaleLowerCase("tr")), yanlar = [p.ikinci, p.ucuncu].map((y) => String(y?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").trim());
  let q = p;
  for (const ad of yanlar.filter(Boolean)) {
    const tur = KUCAKLANAN.find(([, en]) => en.test(ad));
    if (!tur) continue;
    const kucakta = new RegExp(`(?<!\\p{L})(?:${tur[0]})\\s+(?:\\p{L}+\\s+)?(?:kucağ(?:ında|ına)|kolların(?:da|a)|kucakla)\\p{L}*\\s+(?:\\p{L}+\\s+)?(?:taşı|al|tut|yürü|koş|ilerle)|(?<!\\p{L})(?:kucağındaki|kollarındaki)\\s+(?:\\p{L}+\\s+){0,3}?(?:${tur[0]})(?!\\p{L})`, "u");
    const ilk = olaylar.findIndex((o) => kucakta.test(o) && !YERE_INER.test(o));
    if (ilk < 0) continue;
    const cins = ad.split(/\s+/).at(-1).replace(/[^\w-]/g, ""), yerinde = new RegExp(`\\b${cins}\\b(?!['’]s)[^.]*?\\b${CANLI_YERINDE}\\b|\\b(?:beside|near|behind|next\\s+to|over|with)\\s+the\\s+(?:[\\w-]+\\s+){0,2}?${cins}\\b`, "i");
    const baskaYerde = (m) => cumleler(String(m || "")).some((z) => !KAMERALI.test(z) && !KUCAKTA_DURUR.test(z) && !SIRTTA_DURUR.test(z) && (IKI_EL_INGILIZCE.test(z) || yerinde.test(z)));
    const inen = olaylar.findIndex((o, i) => i > ilk && (IKI_ELI_DOLU.test(o) && !kucakta.test(o) || baskaYerde(p.sahneler[i]?.prompt) || YERE_INER.test(o) || kucaktanInerYurur(tur, o) || KONDUGU_YER.test(o) || /(?<!\p{L})(?:sar(?:ar|ıyor)|dolar|doluyor)(?!\p{L})/u.test(o) && new RegExp(`(?<!\\p{L})(?:${tur[0].split("|")[0].replace(/[ıiuü]$/, "")})`, "u").test(o) && !kucakta.test(o))), son = inen < 0 ? p.sahneler.length : inen;
    q = her(q, (m, i) => {
      if (i <= ilk || i >= son || cumleler(m).some((z) => new RegExp(`\\b${cins}\\b`, "i").test(z) && (KUCAKTA_DURUR.test(z) || SIRTTA_DURUR.test(z) || /\b(?:carr(?:y|ies|ying)|cradl|holds?|holding|hugs?|hugging)\w*\b/i.test(z)))) return m;
      const c = cumleler(m), onunla = /^(?:[^.]{0,40}?,\s+)?(?:he|she)\b/i.test(c[0] || "") ? (/\b(?:woman|girl)\b/i.test(String(p.karakter).slice(0, 90)) ? "her" : "his") : `the ${kisaAd(p)}'s`;
      // Son sahnede yazar canlıyı kendi yerine koymuşsa kucağa geri alınmaz.
      if (i === p.sahneler.length - 1 && new RegExp(`\\b${cins}\\b`, "i").test(m)) return m;
      return [c[0], `The ${ad} lies in ${onunla} arms, held against the chest.`, ...c.slice(1)].join(" ");
    });
  }
  return q;
};
// Köprü bir sahnede kendi yerinde ("Elsewhere, the rope bridge suspended over the canyon"), ötekinde köyün vadisindeydi (231. deneme): aynı köprüden geçilen sahneler aynı yerdedir. Uçurum geçenin arkasında değil, altındadır.
const KOPRUDEN = K.i`\b(?:across|along|over|onto|on)\s+(?:the|a)\s+(?:[\w-]+,?\s+){0,3}?bridge\b`, UCURUM_ARKADA = K.i`\b((?:the\s+)?(?:[\w-]+\s+){0,2}?(?:abyss|chasm|gorge|canyon|ravine)(?:\s+abyss)?)\s+(?:looms|yawns|gapes|stretches|lies|opens|drops)\s+(?:\w+\s+)?behind\s+(him|her)\b`;
export const ayniKopru = (p) => {
  if (!dolu(p)) return p;
  const kopru = /\bbridge\b/i.test(String(p.dunya || "")) ? "" : p.sahneler.map((x) => String(x?.yer || "")).find((y) => /\bbridge\b/i.test(y)) || "";
  return { ...p, sahneler: p.sahneler.map((x) => {
    if (!x || typeof x.prompt !== "string") return x;
    const gecer = KOPRUDEN.test(cumleler(x.prompt)[0] || ""), y = kopru && !x.yer && gecer ? { ...x, yer: kopru } : x;
    return gecer || /\bbridge\b/i.test(x.yer || "") ? { ...y, prompt: x.prompt.replace(UCURUM_ARKADA, (_, u, kim) => `${u} drops away far below ${kim}`) } : y;
  }) };
};
// "Kalabalık benzinlikte hızla yürürken yanından geçen kadını fark etmeden geçer" (348. deneme): kadın filmin kızı, ilk karede ise yalnız baba yürüyor. Seyirci kaçırılan karşılaşmayı görmeyince ikinci sahnede
// dönüp baktığı kişi yoktan çıkmış olur. Yanından geçen yan kişi, sırtı dönük olarak kareye girer.
const YANINDAN_GECEN = K.u`(?<!\p{L})yanından\s+(?:\p{L}+(?:ca|ce|la|le)\s+)?geç(?:en|ip\s+giden|mekte\s+olan)\s+(?:\p{L}+\s+){0,2}?(kadın|kız|adam|erkek|genç|çocuk|çocuğ|oğlan|yabancı)\p{L}*`;
export const yanindanGecen = (p) => {
  const ad = String(p?.ikinci?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").trim(), tarif = turu(p?.ikinci?.tarif);
  if (!dolu(p) || !ad || !/\b(?:man|woman|boy|girl)\b/i.test(tarif)) return p;
  const disi = /\b(?:woman|girl)\b/i.test(tarif), onu = /\b(?:woman|girl)\b/i.test(turu(p.karakter)) ? "her" : "him", son = new RegExp(`\\b${ad.split(/\s+/).at(-1).replace(/[^\w-]/g, "")}\\b`, "i");
  return her(p, (m, i, x) => {
    const kim = String(x?.olay || "").toLocaleLowerCase("tr").match(YANINDAN_GECEN)?.[1];
    if (!kim || son.test(m) || (/^(?:kadın|kız)$/.test(kim) && !disi) || (/^(?:adam|erkek|oğlan)$/.test(kim) && disi)) return m;
    const c = cumleler(m);
    return [c[0], `The ${ad} walks past close behind ${onu} the other way, face turned aside.`, ...c.slice(1).map((z) => (KAMERALI.test(z) ? `Medium wide tracking shot, eye-level, moving beside ${onu}, ${onu} and the ${ad} both whole in the frame.` : z))].join(" ");
  });
};
// "Komşu çocuk koşup tepsinin öbür ucunu tutar": "The neighbor boy ... steady the silver platter from the opposite side" (22. deneme), "dede arkasından koşar" (12. deneme): kahraman sahnede hiç anılmıyordu,
// pasta kendi kendine duruyor, bisikletin peşinden koşan dede çizilmiyordu. Cinsiyeti ayrı yardımcının sahnesinde kahramanın ne yaptığı da yazılır.
const ARDINDAN_KOSAR = K.u`(?<!\p{L})(?:arkasından|peşinden|ardından)\s+(?:\p{L}+\s+)?koş\p{L}*`, KARSI_YANDAN = K.i`\bfrom\s+the\s+(?:opposite|other)\s+(?:side|end)\b`;
const SAHIBI_ANILAN = K.u`(?<!\p{L})(?:terzi|usta|baba|anne|dede|nine|amca|dayı|teyze|marangoz|demirci|saatçi|fırıncı|aşçı|ressam|balıkçı|çiftçi|çoban|bekçi|öğretmen|doktor|adam|kadın|şoför|postacı|kunduracı|çömlekçi|bahçıvan)(?:n|s[ıi]n)?[ıiuü]n(?!\p{L})`, ORADA_OLMAYAN = K.u`(?<!\p{L})(?:öl(?:en|dü|müş|ü(?:m|sü|nün))|rahmetli|merhum|kayıp|kaybol|kaybet|git(?:miş|ti|mişti)|giden|uzakta|yoktu?r?(?!\p{L})|artık|mezar|hatıra|anı(?:s|la)|fotoğra|yıllar\s+(?:önce|sonra)|boş\s|bıraktığı|gizlice|uyu|hayalet|torun\p{L}*\s+torun)`;
export const unutulanKahraman = (p) => {
  const kadin = /\b(?:woman|girl|lady)\b/i.test(turu(p?.karakter)), adam = /\b(?:man|boy)\b/i.test(turu(p?.karakter)), ad = String(p?.ikinci?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, ""), son = String(p?.nesne?.ad || "").trim().split(/\s+/).at(-1);
  if (!dolu(p) || kadin === adam || !ad) return p;
  const [o, onu, onun] = kadin ? ["She", "her", "her"] : ["He", "him", "his"];
  return her(p, (m, i, x) => {
    const c = cumleler(m), olay = String(x?.olay || "").toLocaleLowerCase("tr"), is = c.filter((z) => !KAMERALI.test(z)).join(" ");
    if (!new RegExp(`^The\\s+${ad}\\b`, "i").test(c[0] || "") || (kadin ? /\b(?:she|her|hers)\b/i : /\b(?:he|him|his)\b/i).test(is)) return m;
    const kosar = ARDINDAN_KOSAR.test(olay), tutar = !kosar && son && KARSI_YANDAN.test(is) && new RegExp(`\\b${son}\\b`, "i").test(is);
    // "Kız, terzinin bitirdiği kumaşı açtığında yüzük yere düşüyor" (346. deneme): son sahnede yalnız kız vardı, hediyeyi hazırlayan baba görünmüyordu. Olay onu anıyorsa o da bakar.
    const bakar = !kosar && !tutar && i > 1 && i === p.sahneler.length - 1 && SAHIBI_ANILAN.test(olay) && !ORADA_OLMAYAN.test(`${olay} ${x?.seslendirme || ""}`.toLocaleLowerCase("tr"));
    if (bakar) return [...c.slice(0, 2), `${o} takes a slow step closer behind the ${ad}, one hand rising to ${onun} chest, eyes on the ${ad}.`, ...c.slice(2).map((z) => (KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z) ? `Medium wide shot, eye-level, gentle push-in, ${onu} and the ${ad} both whole in the frame.` : z))].join(" ");
    if (!kosar && !tutar) return m;
    const ek = kosar ? `${o} runs after the ${ad} a few steps behind, ${onun} whole body in the frame.` : `${o} holds the near side of the ${son}, face to face with the ${ad}.`, kadraj = kosar ? "Medium wide tracking shot from the side, moving beside them at running speed, eye-level, both of them whole in the frame." : `Medium wide shot, eye-level, gentle push-in, ${onu} and the ${ad} both whole in the frame.`;
    return [c[0], ek, ...c.slice(1).map((z) => (KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z) ? kadraj : z))].join(" ");
  });
};
// "Interior of a dark hospital corridor ... drifting mist in the air", "the flashlight beam cuts through the drifting mist" (26, 82. denemeler): gerilimin sisi binanın içine yazılınca koridor dumanla doluyor.
// Odanın havasında sis olmaz; tünel, mağara, gemi, hamam ve konusunda sis, duman, hayalet olan film kalır. "The heavy doors vibrate from the light's impact": ışık kapıyı titretmez, bebeğin sarıldığı paltonun içinden ışık çıkmaz (33. deneme).
const ODA_ICI = K.i`^(?:interior|inside)\b[^.]*\b(?:hospital|clinic|ward|corridor|hallway|room|bedroom|office|classroom|school|house|home|apartment|elevator|stairwell|library|museum|hotel|shop|studio|theat(?:er|re)|orphanage)\b`, SISLI_YER = K.i`\b(?:tunnel|cave|cavern|ship|boat|bath\w*|sauna|hammam|greenhouse|sewer|mine|well|ruins?|roofless|open\s+(?:roof|window|door))\b`, SISLI_KONU = K.u`(?<!\p{L})(?:sis(?!tem)|duman|buhar|yangın|hayalet|ruh(?!sat)|cin(?!ayet)|büyü)\p{L}*`;
const SIS = "(?:(?:drifting|light|thin|heavy|faint|soft|cold|swirling|low|eerie|pale|gr[ae]y|white)\\s+)*(?:mist|fog)", SIS_EKI = tembel(() => new RegExp(`\\s*,?\\s*(?:(?:with|and)\\s+)?(?:a\\s+)?${SIS}(?:\\s+(?:drifting|hanging|swirling|rising|creeping))?(?:\\s+(?:in|on|through|over|across|near|along)\\s+the\\s+(?:air|floor|ground|corridor|hall(?:way)?|room))?(?=\\s*[,.])`, "gi")), SIS_OZNE = tembel(() => new RegExp(`^(?:The\\s+|A\\s+)?${SIS}\\s+[a-z]+s\\b`, "i")), SISI_YARAR = tembel(() => new RegExp(`\\b(through|into)\\s+(?:the|a)\\s+${SIS}\\b`, "gi"));
const ISIK_CARPAR = K.i`\bfrom\s+the\s+(?:light|beam|sunlight|glow)['’]s\s+(?:impact|force|weight|pressure|touch)\b|\b(?:light|glow)\s+(?:\w+ly\s+)?(?:glows?|shines?|emanates?|radiates?|spills?)\s+from\s+(?:(?:the|his|her)\s+)?(?:[\w-]+\s+){0,2}?(?:coat|blanket|bundle|jacket|parka|scarf|cloth|fabric|shawl)(?:['’]s\s+(?:interior|inside|folds))?\b`, ISIKLI_KONU = K.u`(?<!\p{L})(?:sihir|büyü|ışı[kğ]|parla|fosfor|ateş\s*böce|mucize)\p{L}*`;
export const odadaSisOlmaz = (p, konu = "") => {
  if (!dolu(p)) return p;
  const isiksiz = !ISIKLI_KONU.test([konu, ...p.sahneler.map((x) => x?.olay || "")].join(" ").toLocaleLowerCase("tr")) && p.sahneler.some((x) => ISIK_CARPAR.test(x?.prompt || "")) ? her(p, (m) => { const c = cumleler(m), k = c.filter((z) => !ISIK_CARPAR.test(z)); return k.length > 2 ? k.join(" ") : m; }) : p;
  const d = String(p.dunya || ""), ilk = d.split(/\.\s/)[0];
  if (!ODA_ICI.test(ilk) || SISLI_YER.test(d) || SISLI_KONU.test([konu, ...p.sahneler.map((x) => x?.olay || "")].join(" ").toLocaleLowerCase("tr")) || !new RegExp(`\\b${SIS}\\b`, "i").test(`${d} ${p.sahneler.map((x) => x?.prompt || "").join(" ")}`)) return isiksiz;
  const temiz = (t) => cumleler(t).map((z) => z.replace(SIS_EKI, "")).filter((z) => /[a-z]{3}/i.test(z)).join(" ");
  return { ...isiksiz, dunya: temiz(d), sahneler: isiksiz.sahneler.map((x) => {
    if (typeof x?.prompt !== "string" || (x.yer && !ODA_ICI.test(x.yer))) return x;
    const c = cumleler(x.prompt.replace(SISI_YARAR, "$1 the dark")), k = c.filter((z, i) => !i || !SIS_OZNE.test(z));
    return { ...x, prompt: k.map((z, i) => (i ? z.replace(SIS_EKI, "") : z)).join(" ") };
  }) };
};
// "Elsewhere, in open air between the stone blocks" (44. deneme): köprüden taş düşerken terzi köprünün üstündedir, boşlukta değil. Havanın ortası yalnız uçan, atlayan, düşen, asılı kalan kişinin yeridir.
const HAVA_YERI = K.i`^Elsewhere,\s+in\s+(?:the\s+)?(?:open|mid|empty)[- ]?air\s+between\b`, HAVADA_KALAN = K.i`\b(?:fall(?!s?\s+(?:to|on(?:to)?)\s+(?:his|her|the\s+(?:ground|floor|bed)))|leap|jump|fl(?:y|ies|ew|ight)|soar|glid|hang|dangl|swing|swung|float|plung|plummet|div(?:e|ing)|parachut|suspend|mid-?air|drift|hover|sail|ris(?:e|ing)|climb|descend)\w*\b`;
export const havadaYer = (p) => (!dolu(p) ? p : { ...p, sahneler: p.sahneler.map((x) => {
  if (!x || !HAVA_YERI.test(x.yer || "") || typeof x.prompt !== "string") return x;
  const havada = cumleler(x.prompt).some((z) => /\b(?:he|she|it|they|balloon|plane|airplane|aircraft|glider|helicopter|bird|eagle|falcon|gull|kite|dragon|horse|motorcycle|car|train|bicycle|climber|boy|girl|man|woman|child)\b/i.test(z) && HAVADA_KALAN.test(z) && !/^(?:a|an|the)\s+(?:[\w-]+\s+){0,3}?(?:stone|rock|brick|slab|debris|piece|boulder)\b/i.test(z));
  return havada ? x : { ...x, yer: "" };
}) });
// "tracking shot slowly circling the group" (242. deneme), "tracking shot circling him" (207.): klip tek kareden doğar. Kamera kişinin çevresini dönerse model karede hiç olmayan sırtı, öteki
// yanağı ve sokağın arkasını uydurur, yüz değişir. Kamera yerinde durup usulca yaklaşır, yol alanın yanında gider. Konusunda kamerayı kendi söyleyen filme dokunulmaz.
const DONEN_KAMERA = K.i`^((?:an?\s+|the\s+)?(?:[\w-]+\s+){0,5}?(?:shot|camera))?\s*(?:and\s+)?(?:\w+ly\s+)?(?:circl(?:es|ing)|orbit(?:s|ing)|(?:arc(?:s|ing)|rotat(?:es|ing)|revolv(?:es|ing))\s+(?:\w+ly\s+)?around)\b`;
const DONEN_CEKIM = K.i`^(?:an?\s+|the\s+)?(?:[\w-]+\s+){0,3}?(?:orbit(?:ing|al)?|circling|arc(?:ing)?|360[- ]degree)\s+(?:tracking\s+)?(?:shot|camera|move(?:ment)?)\b`;
const OLCEKLI = K.i`\b(?:wide|medium|full[- ]body|waist-up|knee-up|close-?up|three-quarter|(?:low|high)-angle|overhead)\b`, BASKA_HAREKET = K.i`\b(?:push(?:es|ing)?[- ]in|pull(?:s|ing)?[- ]back|pans?|panning|tilts?|tilting|tracking|locked-off|static|dolly|moving\s+(?:with|back|beside))\b`;
const YOLDA_GIDEN = K.i`\b(?:he|she|they)\s+(?:\w+ly\s+)?(?:runs?|sprints?|walks?|rides?|gallops?|drives?|races?|marches?|dash(?:es)?|flees?|hurr(?:ies|y)|strides?)\b`;
export const donenKamera = (p, konu = "") => (!dolu(p) || /kamera|çekim|drone|kadraj/iu.test(String(konu || "")) ? p : { ...p, sahneler: p.sahneler.map((x) => {
  if (typeof x?.prompt !== "string") return x;
  const c = cumleler(x.prompt), yolda = c.slice(0, 2).some((z) => YOLDA_GIDEN.test(z));
  const y = c.map((z) => {
    if (!KAMERALI.test(z)) return z;
    const parca = z.replace(/[.!]+$/, "").split(/,\s+/), donen = parca.map((q) => DONEN_KAMERA.exec(q) || DONEN_CEKIM.exec(q));
    if (!donen.some(Boolean)) return z;
    const baska = parca.some((q, i) => !donen[i] && BASKA_HAREKET.test(q)), hareket = baska ? "" : yolda ? "tracking shot moving beside the action" : "gentle push-in";
    const yeni = parca.flatMap((q, i) => (!donen[i] ? [q] : [donen[i][1] && OLCEKLI.test(donen[i][1]) ? donen[i][1].replace(/\s+tracking(?=\s+shot$)/i, "") : !i && !parca.slice(1).some((w) => /\bshot\b/i.test(w)) ? "Medium wide shot" : "", donen.findIndex(Boolean) === i ? hareket : ""])).filter(Boolean).join(", ");
    return `${yeni[0].toUpperCase()}${yeni.slice(1)}.`;
  });
  return y.join(" ") === c.join(" ") ? x : { ...x, prompt: y.join(" ") };
}) });
// Vagonun içinden yavru köpek çıkıyor ama kadraj "the whole face and both hands in the frame" (245. deneme): filmin sürprizi karenin dışında kalabilirdi. Son sahnede gelen canlı kadrajda adıyla sayılır.
const YUZLU_KADRAJ = K.i`\bthe\s+whole\s+face(?:\s+and\s+both\s+hands)?(?:\s+in\s+the\s+frame)?(?=\s*[.,]?\s*$)`, UFAK_CANLI = K.i`\b(?:dog|puppy|cat|kitten|rabbit|bird|sparrow|chick|duckling|owl|squirrel|hedgehog|fox|cub|mouse|parrot|crow|pigeon|seagull|hen|turtle|lamb|baby|goat)$`;
export const gelenKadrajda = (metin, yan, onun) => {
  const ad = String(yan || "").trim().split(/\s+/).at(-1).replace(/[^\w-]/g, ""), c = cumleler(metin), k = c.findLastIndex((z) => KAMERALI.test(z));
  if (k < 1 || !onun || !UFAK_CANLI.test(ad) || new RegExp(`\\b${ad}\\b`, "i").test(c[k]) || !YUZLU_KADRAJ.test(c[k])) return metin;
  const yapan = new RegExp(`(?:^|[.,]\\s+(?:and\\s+|as\\s+|while\\s+)?)(?:the|an?)\\s+(?:[\\w-]+,?\\s+){0,3}?${ad}\\s+(?:\\w+ly\\s+)?[a-z]+s\\b`, "i");
  return yapan.test(c.slice(0, k).join(" ")) ? [...c.slice(0, k), c[k].replace(YUZLU_KADRAJ, `${onun} whole face and the ${ad} both in the frame`), ...c.slice(k + 1)].join(" ") : metin;
};
// "Kaçak vagonu el freniyle durdurur" (245. deneme): görüntü yazarı "the stolen wagon" yazdı. Kaçak araç çalınmış değil, başıboş giden araçtır; "stolen" yazan kare hırsız arar.
const KACAK_ARAC = K.u`(?<!\p{L})(?:kaçak|kaçan|başıboş)\s+(?:\p{L}+\s+)?(?:vagon|tren|araba|lokomotif|kamyon|otobüs|tekne|sal|balon|at(?!\p{L}*ölye)|boğa|eşek|traktör|bisiklet|tramvay)`, CALINAN = K.u`(?<!\p{L})(?:çal(?:an|ın|dı|ıp|mış)|hırsız|soygun|soyan)`;
const CALINTI = K.gi`\b(stolen|fugitive|smuggled|illegal|contraband)\s+(?=(?:[\w-]+\s+){0,2}?(?:wagon|train|car|cart|carriage|railcar|locomotive|truck|bus|boat|raft|balloon|horse|bull|donkey|tractor|bicycle|bike|tram)\b)`;
export const kacakArac = (p, konu = "") => {
  const k = String(konu).toLocaleLowerCase("tr");
  if (!dolu(p) || !KACAK_ARAC.test(k) || CALINAN.test(k)) return p;
  const y = (x) => (typeof x === "string" ? x.replace(CALINTI, (z) => (/^[A-Z]/.test(z) ? "Runaway " : "runaway ")) : x);
  return { ...p, dunya: y(p.dunya), nesne: p.nesne ? { ...p.nesne, ad: y(p.nesne.ad), tarif: y(p.nesne.tarif) } : p.nesne, sahneler: p.sahneler.map((x) => ({ ...x, prompt: y(x?.prompt), ara: y(x?.ara) })) };
};
// "Çamura saplanan eşek" (244. deneme): metin eşeğin battığını hiç söylemiyordu, kupkuru yolda ayakta duran bir eşek çizilir, kurtarılacak bir şey kalmaz. Kurtulana dek battığı yazılır.
const SAPLANAN = K.u`(?<!\p{L})(?:çamur|bata[kğ]|balçı[kğ]|bataklı[kğ]|kar)(?:a|ı|ın|da|ta|un|u)?\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:sapla|gömül|batan|batmış|batar|battı)\p{L}*`, BATAK_HAYVAN = K.i`\b(donkey|mule|horse|mare|stallion|pony|foal|cow|ox|bull|calf|goat|sheep|lamb|camel|elephant|deer|dog|puppy)$`;
const BATMIS = K.i`\b(?:sunk|sunken|stuck|trapped|buried|mired|bogged|sinking|(?:belly|chest|knee|leg)[- ]deep|up\s+to\s+(?:its|his|her))\b`, BATAKTAN_CIKAR = K.i`\b(?:steps?|climbs?|walks?|breaks?|pulls?|scrambles?|emerges?|comes?|lurches|leaps?|struggles)\s+(?:\w+ly\s+)?(?:onto|out|free|up|from|toward)\b`;
export const saplananHayvan = (p, konu = "") => {
  const k = String(konu).toLocaleLowerCase("tr"), h = String(p?.ikinci?.ad || "").trim().match(BATAK_HAYVAN)?.[1]?.toLowerCase();
  if (!h || !dolu(p) || !SAPLANAN.test(k)) return p;
  const yer = /(?<!\p{L})kar(?:a|da)(?!\p{L})/u.test(k) ? "snow" : "mud", derin = /^(?:dog|puppy|lamb)$/.test(h) ? "chest" : "belly", an = new RegExp(`\\b${h}\\b`, "i"), ayak = new RegExp(`\\b(the ${h}['’]s) (?:(?:front|back|hind|sinking|heavy)\\s+)?(?:hooves|hoof|legs|feet|paws)\\b`, "gi");
  let cikti = false;
  return { ...p, sahneler: p.sahneler.map((x, i) => {
    const m = String(x?.prompt || ""), c = cumleler(m);
    cikti ||= i === p.sahneler.length - 1 || c.some((z) => an.test(z) && BATAKTAN_CIKAR.test(z.slice(z.search(an))));
    if (cikti || !an.test(m) || c.some((z) => BATMIS.test(z) && (an.test(z) || /\bits\b/i.test(z)))) return x;
    return { ...x, prompt: [c[0], `The ${h} stands sunk to its ${derin} in the thick ${yer}, its legs out of sight.`, ...c.slice(1)].map((z) => z.replace(ayak, "$1 head")).join(" ") };
  }) };
};
// "The old book lies on the wooden table" mekân yazısındaydı, kütüphaneci aynı kitabı raftan çekiyordu (281. deneme): mekân her karede yazıldığı için kitap elindeyken masada ikinci bir kitap dururdu.
// Kahramanın yerinden aldığı, ittiği, taşıdığı eşyanın yeri mekân yazısında durmaz; kendi sahnesinde anılır. Kıpırdamayan eşya yerinde kalır.
const TASINAN_ADI = "book|photograph|photo|letter|box|key|lantern|lamp|cup|mug|bowl|plate|knife|axe|hammer|rope|basket|bag|suitcase|umbrella|hat|scarf|coat|blanket|toy|doll|violin|guitar|flute|bottle|jar|bucket|shovel|broom|candle|torch|map|compass|watch|clock|notebook|diary|kite|ball|bread|loaf|stone|coin|ring|necklace|medal|chest|crate|sack|cart|stroller|drum|radio|phone|vase|pot|kettle|teapot|tray|ladder|oar|net|sword|shield|crown|mirror|helmet|boot|shoe|bone|stick|feather|egg|envelope|wallet|purse|glove|mask|spoon|apple|cheese|cake|sandwich|rose|trophy|pillow|brush|paintbrush|hourglass|shell|seashell";
const YERINDEN_ALIR = "(?:pull(?:s|ing)?|lifting|raising|holding|carrying|takes?|grabs?|lifts?|carr(?:y|ies)|drags?|push(?:es)?|picks?|snatch(?:es)?|throws?|raises?|clutch(?:es)?|holds?)\\s+(?:up\\s+|out\\s+)?(?:the|his|her|an?)\\s+(?:(?!(?:of|in|on|from|with|and|to|towards?|into|onto|at|over|under|near|beside|against|behind|by|past|through|for|as|while|off|before|after|across|around|above|below|inside|until|then)\\b)[\\w-]+\\s+){0,4}?";
const MEKANDA_DURAN = tembel(() => new RegExp(`(^|[,;]\\s*(?:and\\s+)?|[.]\\s+)(?:the|an?|one)\\s+(?:[\\w-]+\\s+){0,4}?(${TASINAN_ADI})\\s+(?:lies|sits|rests|stands|hangs|leans|waits|is)\\s+(?:(?:coiled|folded|stacked|empty|open|upright|loosely|half-\\w+)\\s+){0,2}(?:on|in|at|by|near|against|beside|under|from)\\b[^,.;]*(?:,\\s*(?:(?:resting|lying|sitting|standing|leaning|hanging|placed|propped|half|partly|partially|covered|surrounded|nestled|tucked|its)\\b|(?:still\\s+)?\\w+ed\\s+(?:by|in|with|on)\\b)[^,.;]*)*(?=[,.;]|$)`, "gi"));
// "He lifts the wooden bucket with both arms, pulling the hemp rope upward" (1 Ocak 21:00): iki kol hem kovayı hem ipi tutamaz. İp çekilir, kova onun ucunda yükselir.
const KOVA_VE_IP = K.gi`\b(?:lifts?|raises?|holds?|hoists?|hauls?)\s+((?:the|a|his|her)\s+(?:[\w-]+\s+){0,2}?(?:bucket|pail|basket|crate|bell|sack|net))\s+(?:up\s+)?(?:with|in)\s+both\s+(?:arms|hands)\s*,?\s*(?:while\s+|and\s+)?pull(?:ing|s)\s+((?:the|a|his|her)\s+(?:[\w-]+\s+){0,2}?(?:rope|cord|line|chain))(?:\s+up(?:ward|wards)?)?\b`;
export const ipleCeker = (p) => {
  if (!dolu(p)) return p;
  const sahneler = p.sahneler.map((x) => { const m = String(x?.prompt || ""), y = m.replace(KOVA_VE_IP, "pulls $2 upward hand over hand, $1 rising at its end"); return y === m ? x : { ...x, prompt: y }; });
  return sahneler.every((x, i) => x === p.sahneler[i]) ? p : { ...p, sahneler };
};
// "He extends the music box toward the angry brother, then turns his back with arms crossed … The music box is now open" (306. deneme): olayda kutuyu alan açıyor; veren sırtını dönüp kollarını kavuşturunca kutu kimsenin elinde değildir.
const VERIP_DONEN = K.gi`\b((?:extends|offers|hands|holds\s+out|gives|passes)\s+(the\s+(?:[\w-]+\s+){0,3}?[\w-]+)\s+(?:over\s+)?(?:towards?|to)\s+(the\s+(?:[\w-]+\s+){0,2}?[\w-]+)),?\s+(?:and\s+)?then\s+turns\s+(?:his|her|its)\s+back\b[^.]*\.`;
const ACIK_DURAN = (x) => new RegExp(`\\b${x.replace(/[^\w\s-]/g, "")}\\s+is\\s+(?:now\\s+)?open,\\s+revealing\\b`, "i");
export const verenDoner = (p) => {
  if (!dolu(p)) return p;
  const sahneler = p.sahneler.map((x) => {
    const m = String(x?.prompt || ""), olay = String(x?.olay || "");
    if (/(?:arkasın|sırtın)ı\s+dön/iu.test(olay)) return x;
    const b = [...m.matchAll(VERIP_DONEN)][0];
    if (!b) return x;
    const y = m.replace(b[0], `${b[1]}.`);
    return { ...x, prompt: /(?<!\p{L})aç(?:ınca|ar|ıp|ıyor)(?!\p{L})/iu.test(olay) ? y.replace(ACIK_DURAN(b[2]), `${b[3][0].toUpperCase()}${b[3].slice(1)} holds ${b[2].toLowerCase()} open in both hands, revealing`) : y };
  });
  return sahneler.every((x, i) => x === p.sahneler[i]) ? p : { ...p, sahneler };
};
// "He hauls the massive thick hemp rope hand over hand from right to left toward the small boat" (305. deneme): ip, ucundaki şeye doğru çekilmez; çeken yerinde durur, sandal ona yaklaşır.
const IPIN_UCUNDAKI = K.gi`\b((?:hauls?|pulls?|drags?|heaves?|reels?)\s+(?:on\s+)?(?:the|his|her|a)\s+(?:[\w-]+\s+){0,4}?(?:ropes?|lines?|cables?|chain)(?:\s+hand\s+over\s+hand)?)(?:\s+from\s+(?:right|left)\s+to\s+(?:left|right))?\s+towards?\s+((?:the|a)\s+(?:[\w-]+\s+){0,2}?(?:boat|rowboat|sailboat|raft|dinghy|vessel|dog|puppy|goat|lamb|calf|child|boy|girl|swimmer|chest|crate|sled))\b`;
export const ipinUcu = (p) => {
  if (!dolu(p)) return p;
  const sahneler = p.sahneler.map((x) => { const m = String(x?.prompt || ""), y = m.replace(IPIN_UCUNDAKI, "$1, drawing $2 closer"); return y === m ? x : { ...x, prompt: y }; });
  return sahneler.every((x, i) => x === p.sahneler[i]) ? p : { ...p, sahneler };
};
// "guiding the empty bucket toward the puppy ... He gently tips the bucket, letting a cool stream flow over the animal" (1 Ocak 21:00): boş kovadan su akmaz. Döktüğü anda kap doludur; dökülüp boşalan kap boş kalır.
const BOSALAN_KAP = K.gi`\b(?:now\s+)?empty\s+((?:[\w-]+\s+){0,2}?(bucket|pail|jug|pitcher|kettle|cup|bowl|bottle|flask|waterskin|canteen|basin|pot|jar|barrel|watering can))\b`, DOKEN = K.i`\b(?:tips?|tilts?|pours?|upends?|empties)\b[^.;]*\b(?:stream|water|milk|soup|tea|liquid|flow\w*|pours?|splash\w*)\b`, KABI_DOLDURAN = K.i`\b(?:fills?|filling|dips?|scoops?|plunges?|submerges?)\b`;
export const bosKapDolu = (p) => {
  if (!dolu(p)) return p;
  const sahneler = p.sahneler.map((x) => {
    const m = String(x?.prompt || ""), y = m.replace(BOSALAN_KAP, (tam, esya, ad, yer) => { const sonra = m.slice(yer + tam.length), d = sonra.search(DOKEN); return d < 0 || KABI_DOLDURAN.test(sonra.slice(0, d)) || !new RegExp(`\\b(?:tips?|tilts?|pours?|upends?|empties)\\b[^.;]*\\b(?:${ad}|it)\\b`, "i").test(sonra.slice(d)) ? tam : `full ${esya}`; });
    return y === m ? x : { ...x, prompt: y };
  });
  return sahneler.every((x, i) => x === p.sahneler[i]) ? p : { ...p, sahneler };
};
// "Key object: the rope, ..., coiled loosely on the stone floor" (1 Ocak 21:00 videosu, dazzpn08): tarif her kareye yazılır, çocuk ipi çekerken yerde bir ip kangalı daha çizildi. Ele alınan eşyanın tarifinde durduğu yer kalmaz.
const TARIFTE_YER = K.i`\s*[,;]\s*(?:and\s+)?(?:(?:still|now)\s+)?(?:lying|sitting|resting|placed|coiled|standing|propped|half-buried|scattered)\b[^,;]*\b(?:on|in|against|beside|near|under|by|at|across)\s+(?:the|an?|dry|white|stone)\b[^,;]*(?=[,;.]|$)`;
// "His small hands are gripped tightly around his belongings" (307. deneme): tarif her karede yinelenir; camı silen çocuğun elleri bir yandan da eşyasını kavrıyordu.
const TARIFTE_EL = K.gi`(?:^|(?<=[.!?]\s))(?:His|Her)\s+(?:[\w-]+,?\s+){0,3}?(?:hands?|arms?|fingers|fists)\s+(?:is|are)\s+(?:\w+ly\s+)?(?:gripped|gripping|clasped|clutched|clutching|clenched|wrapped|curled|folded|holding)\b(?=[^.!?]*\b(?:around|together|against|onto|on|over)\b)(?![^.!?]*\b(?:gloves?|mittens?|bandages?|cloth|gauze|linen)\b)[^.!?]*[.!?]\s*`;
export const tarifteEl = (p) => {
  if (!dolu(p)) return p;
  const sil = (t) => { const y = typeof t === "string" ? t.replace(TARIFTE_EL, "").trim() : t; return typeof t === "string" && y.split(/\s+/).length >= 6 ? y : t; };
  const kisi = (k) => (k && typeof k.tarif === "string" && sil(k.tarif) !== k.tarif ? { ...k, tarif: sil(k.tarif) } : k);
  const y = { ...p, karakter: sil(p.karakter), ikinci: kisi(p.ikinci), ucuncu: kisi(p.ucuncu) };
  return y.karakter === p.karakter && y.ikinci === p.ikinci && y.ucuncu === p.ucuncu ? p : y;
};
export const tarifteYer = (p) => {
  const t = p?.nesne?.tarif, ad = String(p?.nesne?.ad || "").trim().split(/\s+/).at(-1).replace(/[^\w-]/g, "");
  if (!dolu(p) || typeof t !== "string" || !ad || !TARIFTE_YER.test(t)) return p;
  const y = t.replace(TARIFTE_YER, "").trim();
  return y.split(/\s+/).length < 6 || !p.sahneler.some((x) => new RegExp(`\\b${YERINDEN_ALIR}${ad}\\b`, "i").test(String(x?.prompt || ""))) ? p : { ...p, nesne: { ...p.nesne, tarif: y } };
};
export const mekandakiEsya = (p) => {
  if (!dolu(p) || typeof p.dunya !== "string") return p;
  const d = p.dunya.replace(MEKANDA_DURAN, (m, once, ad) => (p.sahneler.some((x) => new RegExp(`\\b${YERINDEN_ALIR}${ad}\\b(?!\\s+(?:of|shop|store|stand|box|case|handle|string|lid|cover|page|ladder|bridge|rail\\w*)\\b)|\\b${ad}\\s+(?:slides|runs|slips|passes)\\s+(?:\\w+\\s+)?(?:through|between|in)\\s+(?:his|her|both)\\s+(?:\\w+\\s+)?(?:fingers|hands|palms)\\b`, "i").test(String(x?.prompt || ""))) ? once : m))
    .replace(/[.]\s*[,;]\s*(?:and\s+)?/g, ". ").replace(/([,.;])\s*(?:and\s+)?(?=[,.;])/g, "").replace(/^\s*[,.;]\s*/, "").replace(/[,;]\s*(?=[.]|$)/g, "").replace(/([.]\s+)([a-z])/g, (_, a, b) => a + b.toUpperCase()).replace(/\s{2,}/g, " ").trim();
  return d === p.dunya || d.split(/\s+/).length < 8 ? p : { ...p, dunya: d };
};
// "He lowers the glass toward the spider on the wall" (277. deneme): örümceğin boyu hiç yazılmamıştı, model onu el kadar ya da yüz kadar çizer. Adı ilk geçtiği yerde gerçek boyu ve tek rengi yazılır.
// Dünya alanındaki "the spider lies on the right wall" her sahneye eklenir: örümcek bardağın içindeyken duvarda bir örümcek daha kalırdı. Dev örümcek konusu, oyuncak ve kahramanı böcek olan film değişmez.
const MINIKLER = [["spider", "coin-sized brown"], ["ladybug", "pea-sized red"], ["ladybird", "pea-sized red"], ["ant", "tiny black"], ["bee", "thumbnail-sized striped"], ["honeybee", "thumbnail-sized striped"], ["wasp", "thumbnail-sized striped"], ["housefly", "tiny black"], ["mosquito", "tiny thin"], ["cockroach", "thumb-sized dark brown"], ["caterpillar", "finger-length green"], ["snail", "walnut-sized brown"], ["firefly", "tiny dark"]];
const MINIK_BUYUK = K.u`(?<!\p{L})(?:dev(?!e|ir|am|ri|let)|devasa|kocaman|küçül|minyatür|insan\s+boy|mutant|robot|oyuncak|plastik|kral|kraliçe)`, MINIK_TARIFLI = K.i`\b(?:giant|huge|enormous|massive|large|big|tiny|small|little|minuscule|[\w-]+-sized|plastic|rubber|toy|robotic|mechanical|metal|paper|wooden|embroidered|painted|carved)\b`;
export const minikCanli = (p, konu = "") => {
  if (!dolu(p) || MINIK_BUYUK.test(String(konu).toLocaleLowerCase("tr"))) return p;
  const hepsi = [p.ikinci?.tarif, p.ucuncu?.tarif, p.nesne?.tarif, p.nesne?.ad, ...p.sahneler.map((x) => x?.prompt)].map((x) => String(x || "")).join("\n");
  let q = p;
  for (const [ad, boy] of MINIKLER) {
    if (!new RegExp(`\\b${ad}\\b`, "i").test(hepsi) || new RegExp(`\\b${ad}s?\\b`, "i").test(String(p.karakter || ""))) continue;
    const r = new RegExp(`\\b(the|an?|his|her|one|another|single)\\s+((?:[a-z]+,?\\s+){0,2}?)${ad}\\b(?!'s\\s+web|[-\\s]*(?:webs?|man|plant|monkey|crab|hill|hive|keeper|sting|shell|farm|house)\\b)`, "gi");
    const tarifli = [...hepsi.matchAll(r)].some((m) => MINIK_TARIFLI.test(m[2])) || new RegExp(`\\b${ad}\\b[^.\\n]{0,40}\\b(?:size of|no bigger than|[\\w-]+-sized)\\b`, "i").test(hepsi);
    const renkli = [...hepsi.matchAll(r)].some((m) => /\b(?:black|brown|grey|gray|green|red|yellow|white|orange|striped|hairy|golden)\b/i.test(m[2])), olcu = renkli ? boy.split(" ")[0] : boy;
    const yaz = (m) => { let ilk = true; return String(m).replace(r, (z, a, s) => { if (!ilk) return z; ilk = false; return `${/^an?$/i.test(a) ? (a[0] === "A" ? "A" : "a") : a} ${olcu} ${s}${ad}`; }); };
    if (!tarifli) q = { ...q, sahneler: q.sahneler.map((x) => (x && typeof x.prompt === "string" ? { ...x, prompt: yaz(x.prompt), ...(x.ara ? { ara: yaz(x.ara) } : {}) } : x)) };
    if (typeof q.dunya === "string") {
      const d = q.dunya.replace(new RegExp(`(?:^|[,;]\\s*(?:and\\s+)?|(?<=[.]\\s))(?:the|an?|one)\\s+(?:[a-z]+\\s+){0,2}?${ad}\\s+(?:lies|sits|rests|clings|hangs|stands|crawls|waits|is|on|in)\\b[^,.;]*(?=[,.;]|$)`, "gi"), "").replace(/(^|[.]\s+)\s*[,.;]\s*/g, "$1").replace(/\s{2,}/g, " ").trim();
      if (d.split(/\s+/).length >= 5) q = { ...q, dunya: d };
    }
  }
  return q;
};
// "Adam huniye fısıldamaya devam ederken, izleyici onun boş bir odada olduğunu fark eder." (286. deneme): izleyici sahnede yoktur, kare onu çizemez; olay kahramanın işinde biter.
const IZLEYEN = K.u`^(.+?)(ederken|(?<!\p{L})[^ ]+?[ae]rken|[^ ]+?[ıiuü]rken|[^ ]+?(?<=\p{L}[lr])ken|yken)?,?\s+(?:ve\s+)?(?:izleyici|seyirci)(?:ler|miz)?\s+(?:[^,.]*\s)?(?:fark\s+eder|görür|anlar|sanır|öğrenir|hisseder|düşünür|bekler)(?:ler)?\s*[.!]?$`;
// "Oturtunca, kamera geri çekilir ve teknenin oyuncak olduğu görülür" (57), "alırken, kameranın odağı yerdeki sandığa kayar" (289): kamera olayın kişisi değildir; iş kalır, bakış kahramanındır.
const KAMERA_ISI = K.gu`(?:^|(?<=[,;]\s))kamera\s+(?:(?:yavaşça|hızla|birden)\s+)?(?:geri(?:ye)?\s+çekilir|yaklaşır|uzaklaşır|yükselir|alçalır|döner)\s+ve\s+`, KAMERANIN = K.gu`(?<!\p{L})kamera(?:nın)?\s+(?:odağı|bakışı|gözü)(?!\p{L})`;
export const KAMERA_OZNE = K.iu`^(?:bu\s+sırada\s+|o\s+anda\s+|sonunda\s+)?kamera(?:mız)?\s+(?!tamirci|dükk|çanta|ekib|kay[dı]|görüntü|karşı|önünde|arkas|satıc)[^.]*?(?<!\p{L})(?:göster|izle|süzül|kay(?:ar|ıyor)|gez|dola[şn]|ilerle|çekil|yaklaş|uzaklaş|dön|odaklan|yüksel|takip)\p{L}*`;
export const izleyicisiz = (olay) => {
  const x = String(olay || "").replace(KAMERANIN, (m, i) => (i ? "bakışı" : "Bakışı")).replace(KAMERA_ISI, "").replace(/^\p{Ll}/u, (h) => h.toLocaleUpperCase("tr")), m = x.match(IZLEYEN);
  if (!m || /(?<!\p{L})(?:sahne|konser|gösteri|tiyatro|sirk|maç|salon|tribün|stadyum|perde)/iu.test(x)) return x;
  const fiil = (m[2] || "").replace(/ken$/, "");
  return m[2] && !/[ae]r$|[ıiuü]r$|[lr]$/u.test(fiil) ? x : `${m[1]}${fiil}`.trim().replace(/[,;]$/, "") + ".";
};
/**
 * "Yan odadaki genç adam sesi duyunca kapıya koşar" (286. deneme, telefon): yardımcı, kahramanla aynı atölyede çizildi; telefonun bütün anlamı ayrı odada olmasıydı. Öteki kişinin sahnesi kendi odasında geçer,
 * kahramanın tezgâhı ve eşyası o karede durmaz; kahramanın yalnız olduğu yazılan sahnede de yardımcı görünmez.
 */
const YAN_ODA = K.u`(?<!\p{L})(?:yan|bitişik|öteki|diğer|başka\s+bir)\s+oda(?:daki|da)(?!\p{L})`, YALNIZ_OLAN = K.u`(?<!\p{L})(?:(?:yalnız|tek)\s+başına|boş\s+(?:bir\s+)?(?:oda|atölye)|kimse(?:nin|ler)?\s+(?:yok|olma))`, ODA_YERI = "Elsewhere, inside the small plain room next door, bare wooden walls, one lit lamp on the wall and a closed wooden door";
export const yanOdada = (p) => {
  const ad = String(p?.ikinci?.ad || "").replace(/^(?:the|an?)\s+/i, "").trim().toLowerCase(), kok = ad.split(/\s+/).pop(), olay = (x) => String(x?.olay || "").toLocaleLowerCase("tr");
  if (!dolu(p) || !kok || p.ucuncu || !p.sahneler.some((x) => YAN_ODA.test(olay(x)))) return p;
  const onun = new RegExp(`\\b${kok}\\b`, "i"), esya = [...String(p.dunya || "").matchAll(/\bthe\s+(?:[\w-]+\s+){0,3}?([a-z]{4,})\s+(?:stands?|lies?|sits?|is|rests?)\s+(?:on|at|in|by)\b/gi)].map((m) => m[1].toLowerCase()).concat(String(p.nesne?.ad || "").split(/\s+/).pop().toLowerCase()).filter((w) => w.length > 3 && !/^(?:door|window|wall)$/.test(w)), esyali = new RegExp(`\\b(?:${esya.join("|") || "-"})\\b`, "i");
  return { ...p, sahneler: p.sahneler.map((x) => {
    const c = cumleler(x?.prompt), o = olay(x);
    if (typeof x?.prompt !== "string") return x;
    if (YAN_ODA.test(o) && onun.test(c[0] || "")) {
      const kalan = c.filter((z, i) => !KAMERALI.test(z) && (!i || !esyali.test(z)));
      return { ...x, yer: ODA_YERI, prompt: [...kalan, `Medium wide shot, eye-level, gentle push-in, the ${ad} whole in the frame.`].join(" ") };
    }
    const kalan = c.filter((z) => !onun.test(z));
    return YALNIZ_OLAN.test(o) && kalan.length < c.length && kalan.filter((z) => !KAMERALI.test(z)).length > 1 && !onun.test(c[0]) ? { ...x, prompt: kalan.join(" ") } : x;
  }) };
};
// "Interior of a dusty clock repair shop ... The mailbox stands on the left" (288. deneme): posta kutusu, durak ve trafik ışığı odanın içinde durmaz. Oraya gidilen sahne dükkânın önündeki sokakta geçer.
const SOKAK_ESYASI = K.i`\b(?:mailbox|post\s?box|letter\s?box|bus\s+stop|traffic\s+light|street\s?lamp|lamp\s?post)\b`, SOKAKTA_DURAN = K.i`\b[Tt]he\s+(?:[\w-]+\s+){0,2}?(?:mailbox|post\s?box|letter\s?box|bus\s+stop|traffic\s+light|street\s?lamp|lamp\s?post)\s+(?:stands?|is|hangs?|sits?|lies)\b[^,.]*[,.]\s*`;
export const icerdekiPosta = (p) => {
  const d = String(p?.dunya || ""), ne = d.match(SOKAK_ESYASI)?.[0].toLowerCase();
  if (!dolu(p) || !ne || !/^interior\b/i.test(d) || /^interior\s+of\s+[^,.]*\b(?:bus|stop|station|post\s+office|studio|museum)\b/i.test(d)) return p;
  const bina = d.match(/^interior\s+of\s+(?:the|an?)\s+[^,.;]*?\b(shop|store|house|cottage|workshop|studio|office|bakery|cafe|café|apartment|inn|school|library)\b/i)?.[1].toLowerCase() || "house", ic = [...d.matchAll(/\bthe\s+(?:[\w-]+\s+){0,3}?([a-z]{4,})\s+(?:stands?|lies?|sits?)\s+on\b/gi)].map((m) => m[1].toLowerCase()).filter((w) => !SOKAK_ESYASI.test(w) && w !== "door"), icerde = new RegExp(`\\b(?:${ic.join("|") || "-"})\\b`, "i");
  // Kalan sahnelerin hepsi aynı "Inside the small workshop" ise orası dükkânın kendisidir: ana mekân en az iki sahnede görünür.
  const oda = p.sahneler.filter((x) => !SOKAK_ESYASI.test(String(x?.prompt || ""))).map((x) => String(x?.yer || "").toLowerCase()), ayniOda = oda.length > 1 && /^inside\b/.test(oda[0]) && oda.every((y) => y === oda[0]);
  return { ...p, dunya: d.replace(SOKAKTA_DURAN, "").replace(/(^|[.]\s+)([a-z])/g, (_, a, b) => a + b.toUpperCase()).trim(), sahneler: p.sahneler.map((x) => {
    if (typeof x?.prompt !== "string" || !SOKAK_ESYASI.test(x.prompt)) return ayniOda && x?.yer ? { ...x, yer: "" } : x;
    const c = cumleler(x.prompt);
    return { ...x, yer: `Elsewhere, on the street in front of the ${bina}, ${/bus/.test(ne) ? "a small bus stop" : /traffic/.test(ne) ? "a traffic light" : /lamp/.test(ne) ? "a street lamp" : "a red iron mailbox"} beside the kerb`, prompt: c.filter((z, i) => !i || SOKAK_ESYASI.test(z) || !icerde.test(z)).join(" ") };
  }) };
};
// "Zarfı posta kutusuna uzatacakken durur ve mektubu cebine geri koyar" (288. deneme): prompt yalnız yürüyen adamı yazdı, filmin asıl işi görünmedi.
const CEBE_KOYAR = K.u`(?<!\p{L})ceb(?:ine|ime)\s+(?:geri\s+)?(?:koy(?:ar|uyor|up)|sok(?:ar|uyor|up)|kaldır(?:ır|ıyor|ıp)|yerleştir(?:ir|iyor|ip))(?!\p{L})`, CEPLIK = K.i`\bthe\s+((?:[\w-]+\s+){0,2}?(?:envelope|letter|note|key|photo(?:graph)?|ring|coin|ticket|watch|compass|map|handkerchief|box))\b`;
export const cebeKoyan = (p) => !dolu(p) ? p : her(p, (m, i, x) => {
  const o = /^(?:an?|the)\s+(?:[\w-]+\s+){0,5}?(woman|girl)\b/i.test(String(p.karakter || "")) ? ["She", "her"] : ["He", "his"], ne = m.match(CEPLIK)?.[1];
  if (!ne || /\bpocket/i.test(m) || !CEBE_KOYAR.test(String(x?.olay || "").toLocaleLowerCase("tr")) || !new RegExp(`\\b(?:${o[0]}|${o[1]}|him)\\b`, "i").test(m)) return m;
  const c = cumleler(m), k = c.findLastIndex((z) => KAMERALI.test(z));
  if (k > 0 && !/\bhands?\b/i.test(c[k])) c[k] = `Waist-up medium shot, eye-level, gentle push-in, the whole face and both hands in the frame.`;
  return [c[0], `${o[0]} stops and slides the ${ne.replace(/^.*\s(?=\w+$)/, "")} back into ${o[1]} pocket.`, ...c.slice(1)].join(" ");
});
// "Neden utanınca kızarırız" filminin finalinde "Her neck muscles tense as the veins become subtly prominent under the skin" yazıyordu (292. deneme): kızaran yüz hiç görünmüyor, boyun damarı çiziliyordu.
// Kızarma konusunda damar cümlesi düşer, her sahnede yanakla kulak ucu pembeleşir.
const KIZARAN_KONU = K.u`(?<!\p{L})(?:utan(?:ınca|ırken|dığı|an|ıp)?\p{L}*|heyecan\p{L}*|iltifat\p{L}*|yüz\p{L}*|yana[kğ]\p{L}*)\s+(?:\p{L}+\s+){0,3}?kızar\p{L}*|(?<!\p{L})kızar\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:yüz|yanak)\p{L}*`, GUNESTEN = K.u`(?<!\p{L})(?:güneş|ateş(?:i|le)|soğuk|ayaz|tokat|alerji|hasta)\p{L}*`;
const DAMAR_CUMLESI = K.i`\b(?:veins?|neck\s+muscles|blood\s+vessels)\b`, PEMBELESEN = K.i`\b(?:blush\w*|redden\w*|(?:rosy|pink|red|crimson|scarlet)\s+(?:\w+\s+)?(?:flush|cheeks|glow|face|ears)|flush\w*\s+(?:\w+\s+){0,3}cheeks|cheeks?\s+(?:\w+\s+){0,2}(?:flush|glow|turn|burn)\w*\s+(?:\w+\s+)?(?:pink|red|crimson|scarlet))\b`;
export const kizaranYuz = (p, konu = "") => {
  const k = String(konu).toLocaleLowerCase("tr");
  if (!dolu(p) || !KIZARAN_KONU.test(k) || GUNESTEN.test(k) || !/\b(?:man|woman|boy|girl)\b/i.test(p.karakter || "")) return p;
  const onun = /^\W*(?:an?|the)\s+(?:[\w-]+\s+){0,4}?(?:woman|girl)\b/i.test(p.karakter) ? "her" : "his";
  return her(p, (m) => {
    const c = cumleler(m), kalan = c.filter((x, i) => !i || !DAMAR_CUMLESI.test(x));
    if (PEMBELESEN.test(kalan.join(" "))) return kalan.join(" ");
    const elde = /\b(?:covers?|covering|hides?|hiding|cups?)\b[^.;]{0,40}\b(?:cheeks?|face)\b/i.test(kalan[0]);
    return [kalan[0], elde ? `The tips of ${onun} ears and ${onun} forehead turn a warm rosy pink.` : `A warm rosy flush spreads across ${onun} cheeks and the tips of ${onun} ears.`, ...kalan.slice(1)].join(" ");
  });
};
// Kara saçlı ağabeyin yanında sarışın, mavi gözlü kardeş (295. deneme): kardeş olduğu görüntüden anlaşılmıyordu. Kardeş ve evlat kahramanın saç ve göz rengini taşır; ağarmış saç, evlatlık ve konunun söylediği renk kalır.
const KAN_BAGI = K.i`^(?:the|an?|his|her)?\s*(?:(?:little|younger|young|older|elder|big|small|baby|teenage|only)\s+)*(?:brother|sister|son|daughter)$`, SAC_BOYASI = "(?:(?:jet|very|deep|dark|light|pale|bright|golden|honey|ash|sandy|dirty|strawberry|platinum|chestnut)[\\s-]+)*(black|brown|brunette|chestnut|auburn|red|ginger|copper|blonde?|golden|flaxen|sandy|dark)";
const SAC_SOZU = tembel(() => new RegExp(`\\b${SAC_BOYASI}(?=(?:\\s+[\\w-]+){0,2}?\\s+hair\\b)`, "i")), GOZ_SOZU = K.i`\b(?:(?:bright|deep|dark|light|pale|clear|warm|soft|piercing|vivid)\s+)*(blue|green|gr[ae]y|hazel|brown|amber|black)(?=\s+eyes\b)`, KAN_BAGI_YOK = K.u`(?<!\p{L})(?:üvey|evlat\s+edin|evlatlı[kğ]|koruyucu\s+(?:aile|anne|baba)|manevi|yetimhane|sarışın|kızıl\s+saç|mavi\s+göz|yeşil\s+göz|saç\p{L}*\s+(?:reng|boya))`;
const renkAilesi = (x) => (/blond|golden|flaxen|sandy/i.test(x) ? "sarı" : /red|ginger|copper|auburn/i.test(x) ? "kızıl" : /blue|green|gr[ae]y/i.test(x) ? "açık" : "koyu");
export const kardesBenzer = (p, konu = "") => {
  const k = String(p?.karakter || ""), sac = k.match(SAC_SOZU), goz = k.match(GOZ_SOZU);
  if (!dolu(p) || (!sac && !goz) || KAN_BAGI_YOK.test([konu, ...p.sahneler.map((x) => x?.olay || "")].join(" ").toLocaleLowerCase("tr"))) return p;
  let eski = null;
  // "the little boy" + "annesine doğru koşar" (297. deneme): adı "oğlu" diye yazılmasa da kahramanın çocuğudur.
  const kadin = /\b(?:woman|mother|lady)\b/i.test(turu(k)), adam = /\b(?:man|father)\b/i.test(turu(k)), evladi = (kadin || adam) && new RegExp(`(?<!\\p{L})(?:çocuk|oğlan|kız|bebek)(?!\\p{L})[^.!?]{0,40}?(?<!\\p{L})${kadin ? "anne" : "baba"}(?:sine|sının|sinin|sına|sini|sını|siyle|sıyla)(?!\\p{L})`, "u").test(p.sahneler.map((x) => x?.olay || "").join(" ").toLocaleLowerCase("tr"));
  const benzet = (o) => {
    if (!o || !(KAN_BAGI.test(String(o.ad || "").trim()) || (evladi && /^(?:the|an?|his|her)?\s*(?:(?:little|young|small)\s+)*(?:boy|girl|child|toddler)$/i.test(String(o.ad || "").trim()))) || typeof o.tarif !== "string") return o;
    const s = o.tarif.match(SAC_SOZU), g = o.tarif.match(GOZ_SOZU), sacli = sac && s && !/\b(?:gr[ae]y|white|silver|bald)\b[^,.;]*\bhair\b/i.test(`${k} ${o.tarif}`) && renkAilesi(s[1]) !== renkAilesi(sac[1]), gozlu = goz && g && renkAilesi(g[1]) !== renkAilesi(goz[1]);
    if (sacli) eski = s[1];
    return sacli || gozlu ? { ...o, tarif: [[sacli, SAC_SOZU, sac?.[0]], [gozlu, GOZ_SOZU, goz?.[0]]].reduce((t, [v, r, z]) => (v ? t.replace(r, z) : t), o.tarif) } : o;
  };
  const q = { ...p, ...(p.ikinci ? { ikinci: benzet(p.ikinci) } : {}), ...(p.ucuncu ? { ucuncu: benzet(p.ucuncu) } : {}) };
  return eski ? her(q, (m) => m.replace(SAC_SOZU, (x, renk) => (renk.toLowerCase() === eski.toLowerCase() ? sac[0] : x))) : q.ikinci === p.ikinci && q.ucuncu === p.ucuncu ? p : q;
};
// "Kaybolan köpek kendi başına eve dönüyo" (298. deneme): köpek uzaktaki yolda topallarken varacağı bahçe kapısı ilk karede yanında duruyordu, dönecek yol kalmıyordu. Varılan kapı ilk olayda anılmıyorsa dünya cümlesinden çıkar, varıldığı sahnede kendi sözüyle yazılır.
const EVE_DONEN = K.u`(?<!\p{L})(?:ev(?:e|ine)|yuvası?na|köyüne|sahibine|memleketine|ailesine|annesine)\s+(?:(?:geri|tek\s+başına|kendi\s+başına|yürüyerek|sonunda)\s+)?(?:dön|ulaş|var(?:an|ma|ır|ıyor)|kavuş|yürü)|(?<!\p{L})(?:evini|yuvasını|sahibini|yolunu)\s+(?:arı|ara|bul)`, EV_ONU = K.u`(?<!\p{L})(?:kapı|ev(?:i|in|e|de|den|inin|lerin)?(?!\p{L})|bahçe|çit|pencere|eşi[kğ]|avlu|veranda|sundurma|kulübe)`;
const VARIS_YANI = K.gi`\bthe\s+((?:[\w-]+\s+){0,4}?(gate|house|cottage|porch|farmhouse|cabin|hut|doorstep|doghouse|door|home|fence))\s+(?:stands?|lies|sits|is|rises)\s+on\s+the\s+(left|right)\b`;
export const varisYeri = (p, konu = "") => {
  const olay = String(p?.sahneler?.[0]?.olay || "").toLocaleLowerCase("tr"), ilk = String(p?.sahneler?.[0]?.prompt || "");
  if (!dolu(p) || p.sahneler.length < 2 || !EVE_DONEN.test(String(konu).toLocaleLowerCase("tr")) || !olay || EV_ONU.test(olay)) return p;
  const dunya = String(p.dunya || "").replace(VARIS_YANI, (x, ad, tur, yan) => (new RegExp(`\\b${tur}s?\\b`, "i").test(ilk) || !p.sahneler.slice(1).some((y) => new RegExp(`\\b${tur}s?\\b`, "i").test(y?.prompt || "")) ? x : `${x[0]}he open roadside stretches away on the ${yan}`));
  return dunya === p.dunya ? p : { ...p, dunya };
};
// "The heavy water skin" (303. deneme): eşyanın son sözü çocuğun "sun-browned skin" tarifine uydu, tulum kahramanın teni sanılıp tarifi her kareden düştü. Kabın tek sözcüklük adı yazılır.
const TULUM = K.gi`\b(water|wine)[\s-]skin(s?)\b(?!\s+(?:tone|pores|texture))`;
export const tulumAdi = (p) => {
  const y = (m) => (typeof m === "string" ? m.replace(TULUM, "$1skin$2") : m);
  return !dolu(p) || !p.nesne?.ad || y(p.nesne.ad) === p.nesne.ad ? p : her({ ...p, nesne: { ...p.nesne, ad: y(p.nesne.ad), tarif: y(p.nesne.tarif) }, dunya: y(p.dunya) }, y);
};
// "Devenin sırtındaki sallanan su tulumuna koşar" (303. deneme): tulum mekân yazısında yerde, solda duruyordu, deve karede yalnız ayağıyla vardı. Hayvanın taşıdığı eşya onun sırtında çizilir, yere bir ikizi konmaz.
const SIRTI_YUKLU = [["deve(?!d)", "camel"], ["eşe[kğ]", "donkey"], ["katır", "mule"], ["at(?!ış|eş|öly)", "horse"], ["öküz", "ox"], ["fil", "elephant"], ["lama", "llama"]], YUK_TAKISI = K.i`\b(?:saddle|blanket|rug|harness|rider|boy|girl|man|woman|child)\b`;
export const hayvaninYuku = (p) => {
  if (!dolu(p) || !p.nesne?.ad || YUK_TAKISI.test(p.nesne.ad)) return p;
  const ad = String(p.nesne.ad).replace(/^(?:the|an?|his|her)\s+/i, "").toLowerCase(), cins = ad.split(" ").at(-1), olay = (x) => String(x?.olay || "").toLocaleLowerCase("tr");
  const bul = (o) => SIRTI_YUKLU.find(([tr]) => new RegExp(`(?<!\\p{L})${tr}\\p{L}{0,3}?n[ıiuü]n\\s+(?:\\p{L}+\\s+)?sırtında(?:ki)?(?!\\p{L})`, "u").test(o))?.[1], en = p.sahneler.map((x) => bul(olay(x))), hangi = en.find(Boolean);
  if (!hangi || new RegExp(`\\b(?:${hangi})\\b`, "i").test(String(p.karakter))) return p;
  const isim = ad.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"), yerde = new RegExp(`\\bthe\\s+(?:${isim}|(?:[\\w-]+\\s+){0,2}?${cins})\\s+(?:lies|stands|sits|rests)\\s+on\\s+the\\s+(?:left|right)`, "i");
  const dunya = typeof p.dunya === "string" ? cumleler(p.dunya).flatMap((c) => { if (!yerde.test(c)) return [c]; const kalan = c.replace(/[.]\s*$/, "").split(/,\s+(?:and\s+|while\s+)?/).filter((y) => !yerde.test(y)); return kalan.length ? [buyuk(`${kalan.join(", ")}.`)] : []; }).join(" ") : p.dunya;
  const y = p.sahneler.map((x, i) => {
    if (!en[i] || typeof x.prompt !== "string" || new RegExp(`\\b(?:on|across|over|to|from)\\s+(?:its|the\\s+(?:[\\w-]+\\s+)?${hangi}['’]s)\\s+(?:[\\w-]+\\s+)?(?:back|humps?|sides?|flanks?)\\b`, "i").test(x.prompt)) return x;
    const c = cumleler(x.prompt), m = c.join(" ").replace(new RegExp(`\\b(toward|towards|beside|next\\s+to|behind|past)\\s+the\\s+(?:${isim}|(?:[\\w-]+\\s+)?${cins})\\b`, "i"), `$1 the ${hangi}`), yeni = cumleler(m);
    return { ...x, prompt: [yeni[0], `The ${hangi} stands whole in the frame, the ${ad} strapped across its back.`, ...yeni.slice(1)].join(" ") };
  });
  return { ...p, dunya, sahneler: y };
};
// "dev kervanın önünde, develerin sırtındaki altın tozu keselerini kontrol ederek yürür" (376. deneme): karede kervan yoktu, kral devenin taşıdığı keseleri iki koluyla kucaklayıp yürüyordu. Kervan arkasında sıradadır, yük devenin sırtındadır, kral elini üstüne koyar.
const KERVAN_ONUNDE = K.u`(?<!\p{L})kervan(?!saray)\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:önünde|önünden|başında)(?!\p{L})|(?<!\p{L})kervan(?:la|ıyla|ını|ıyla birlikte)\s+(?:\p{L}+\s+){0,3}?(?:yürü|ilerle|geç|götür|yönet|sür)`, YUKLU_DEVELER = K.u`(?<!\p{L})deve(?:ler)?(?:in|nin)\s+(?:\p{L}+\s+)?sırtında(?:ki)?(?!\p{L})`;
export const kervanBasi = (p) => {
  const t = turu(p?.karakter);
  if (!dolu(p) || !/\b(?:man|woman|boy|girl)\b/i.test(t)) return p;
  const kadin = /\b(?:woman|girl)\b/i.test(t), ad = String(p.nesne?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").toLowerCase();
  return her(p, (m, i, x) => {
    const olay = String(x?.olay || "").toLocaleLowerCase("tr"), yuklu = ad && YUKLU_DEVELER.test(olay);
    if (!KERVAN_ONUNDE.test(olay)) return m;
    const z = yuklu ? m.replace(new RegExp(`\\b(?:both\\s+(?:of\\s+)?)?(?:his|her)?\\s*arms\\s+(?:are\\s+)?(?:tightly\\s+|firmly\\s+)?wrapped\\s+around\\s+the\\s+${ad.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`, "i"), `one hand resting on the ${ad} tied to the camel beside ${kadin ? "her" : "him"}`) : m;
    if (/\b(?:caravan|camels)\b/i.test(z)) return z;
    const c = cumleler(z), k = c.findIndex((y) => KAMERALI.test(y) && /\b(?:shot|close-?up)\b/i.test(y)), n = k > 0 ? k : c.length;
    return [...c.slice(0, n), `Behind ${kadin ? "her" : "him"} a long line of loaded camels walks in single file.`, ...c.slice(n)].join(" ");
  });
};
// "Annesi endişeyle izlerken, yaralı köpeği kurtarmak için çabalıyor mu?" (2 Ocak 15:00): çabaladığı ekranda görülüyor, izleyicinin merak ettiği başarıp başaramayacağıdır: "kurtarabilecek mi?"
// Konunun kendisi soruysa ("Karıncalar bizi kandırmaya çalışıyor mu?") sorulan gerçekten budur, dokunulmaz.
const DENEME_SORUSU = K.iu`(?<!\p{L})(\p{L}+?)(?:m[ae]k\s+için(?:\s+(?!m[ıiuü](?!\p{L}))\p{L}+){0,3}?\s+(?:çabalıyor|uğraşıyor|savaşıyor|çalışıyor|didiniyor|mücadele\s+ediyor)|m[ae]y[ae]\s+(?:çalışıyor|çabalıyor|uğraşıyor))(l[ae]r)?\s+m[ıiuü]\s*\?$`;
const YUMUSAK_KOK = K.iu`^(?:git|güt|tat|(?:kayd|ayırd|aff|hiss|redd|keşf|fethe|seyr|sabr|vazgeç|yard)?et|kaydet|affet|hisset|reddet|keşfet|fethet|seyret|sabret|ziyaret)$`;
const SORU_KONU = K.iu`\?\s*$|(?<!\p{L})(?:neden|niçin|niye|nasıl|m[ıiuü])\s*$`;
export const basarirMi = (soz, konu = "") => SORU_KONU.test(String(konu)) ? soz : String(soz || "").replace(DENEME_SORUSU, (tam, kok, cogul) => {
  const k = kok.toLocaleLowerCase("tr"), son = k.match(/[aeıioöuü](?=[^aeıioöuü]*$)/)?.[0];
  if (!son || /m[ae]$/.test(k)) return tam; // "düşmemek için": olumsuzu "düşmeyebilecek" olmaz
  const govde = /^(?:de|ye)$/.test(k) ? `${kok[0]}iy` : /[aeıioöuü]$/.test(k) ? `${kok}y` : YUMUSAK_KOK.test(k) ? `${kok.slice(0, -1)}d` : kok;
  const ek = /[aıou]/.test(son) ? "abilecek" : "ebilecek";
  return `${govde}${ek}${cogul ? "ler" : ""} mi?`;
});
export const denemeSorusu = (p, konu = "") => (!Array.isArray(p?.sahneler) ? p : { ...p, sahneler: p.sahneler.map((x) => (x?.seslendirme && basarirMi(x.seslendirme, konu) !== x.seslendirme ? { ...x, seslendirme: basarirMi(x.seslendirme, konu) } : x)) });
export const KONULU = [isBasligi, hayvaninYuku, kervanBasi, acikSemsiye, rengiKalir, tarifsizEsya, kardesBenzer, varisYeri, yaratikGovdesi, kizaranYuz, ayrilikYasi, kolAgziIzi, tuysuzEsya, kacakArac, odadaSisOlmaz, sirttaTasinan, omuzdakiCanli, kucaktakiCanli, tasinaninTasmasi, sokulenBirlesir, hayvanTarifi, yaraliHayvan, bitenEsya, bulusunEsyasi, birTanesi, bakanlarGorunur, tekYerde, yuzBoyasi, aletAdi, iterkenAvuc, yersizIslak, devralanTutar, dalanKus, kapaliGoz, saatinIcinde, disaridaOcak, rayYaniKare, uzaydaInsan, basrolYerinde, konuyaBakan, tersBinen, kovalananKarede, kovalayanAraba, suyunBoyu, suCanlisi, iceriGiren, hayvanKahraman, yanindakiKisi, kapaliKutu, belindeki, giysiUyar, sahipsizEl, gogeBakan, olaydakiHayvan, olayinEsyasi, varlikKarede, lambaRuhu, yoldasBastan, ikisiBirden, ikisiOzne, yoldakiSu, tutulanYer, butunBeden, hayvaniTarifle, saplananHayvan, dovusKaresi, surenAtes, cekenHayvan, kalanSuru, ayakkabili, sigDere, ayaklaEzen, sigCukur, cocukYaninda, kalasKoprusu, karayaCeken, birlikteTutan, eldekiBoyu, gomuluTandir, fidanDestegi, ucurtmaIpi, kendiKumasi, donenKamera, minikCanli, ortadaBeliren, ucuBirlikte, gomulenKap, otekininCekimi, yanOdada, icerdekiPosta, cebeKoyan];
// "to trap the heat" çizilmez, cümleyi "gösterilemeyen şey" saydırıp yarım bıraktırır; battaniyenin örttüğü görünür, amacı değil.
const ISI_AMACI = K.gi`(?:\s+(?:in\s+order\s+)?to\s+(?:trap|keep|hold|lock|seal|preserve|retain)|,?\s+(?:trapping|keeping|holding|locking|sealing|preserving))\s+(?:in\s+)?(?:the\s+|their\s+|its\s+|all\s+(?:the\s+)?)?(?:(?!of\b)\w+\s+)?(?:heat|warmth)(?:\s+(?:in|inside))?(?=\s*[,.;]|\s+(?:as|while|and)\b)`;
// "he sees a small child's hand reaching out from a snow drift" (237. deneme): kimsenin tarif etmediği çocuğun yalnız eli çizilir, kardan kopuk bir el çıkar. Tanınan kişinin eli kalır.
const KOPUK_EL = K.gi`,?\s+(?:as|when|while)\s+(?:he|she)\s+(?:sees|spots|notices|finds)\s+(?:an?|the)\s+(?:[\w-]+\s+){0,2}(child|boy|girl|man|woman|person|stranger|baby|survivor)['’]s\s+(?:[\w-]+\s+){0,2}(?:hand|arm|fingers|foot|leg)\s+(?:\w+ing\s+)?(?:out\s+)?(?:from|of|through|under|beneath)\b[^,.;]*`;
export const gorunmeyenAmac = (p) => {
  if (!dolu(p)) return p;
  const bilinen = [p.karakter, p.ikinci?.ad, p.ikinci?.tarif, p.ucuncu?.ad, p.ucuncu?.tarif].join(" ");
  return her(p, (m) => m.replace(ISI_AMACI, "").replace(KOPUK_EL, (hepsi, kim) => (new RegExp(`\\b${kim}\\b`, "i").test(bilinen) ? hepsi : "")));
};
// "the sliding cargo cart" eşyanın adıydı (243. deneme): dünya metni her karede yazılır, araba taşa dayanıp durduğu karede de "sliding cargo cart" diye anılıyordu, model kayan araba çizer.
// Ad hâlinden ayrılır: kayan araba yalnız kaydığı sahnede kayar. Yalnız taşıt, fıçı, kaya gibi kendi hareketi geçici olan eşya; uçan halı, kayan kapı adıyla kalır.
const AKAN_AD = K.i`\b(?:sliding|rolling|runaway|careening|speeding|drifting|tumbling|falling|moving)\s+((?:[\w-]+\s+){0,2}?(?:cart|wagon|carriage|car|truck|barrel|boulder|rock|log|sled|sledge|sleigh|minecart|trolley|wheelbarrow|boat|raft))\b`;
const DURUR_KARE = K.i`\b(?:stops?|stopped|halts?|halted|comes?\s+to\s+(?:a\s+)?(?:\w+\s+)?(?:rest|stop|halt)|settles?|sits\s+still|stands\s+still|motionless)\b`;
export const akanEsya = (p) => {
  const ad = String(p?.nesne?.ad || ""), m = AKAN_AD.exec(ad);
  if (!m || !dolu(p)) return p;
  const esya = m[1].replace(/[^\w\s-]/g, ""), akan = new RegExp(`\\b(?:sliding|rolling|runaway|careening|speeding|drifting|tumbling|falling|moving)\\s+(?=${esya}\\b)`, "gi"), ilk = p.sahneler.findIndex((x, i) => i && cumleler(x?.prompt).some((z) => z.toLowerCase().includes(esya.toLowerCase()) && DURUR_KARE.test(z)));
  const sade = (x) => (typeof x === "string" ? x.replace(akan, "") : x);
  return { ...p, dunya: sade(p.dunya), nesne: { ...p.nesne, ad: sade(ad), tarif: sade(p.nesne.tarif) }, sahneler: p.sahneler.map((x, i) => (ilk > 0 && i >= ilk && typeof x?.prompt === "string" ? { ...x, prompt: sade(x.prompt) } : x)) };
};
// "He hurls the heavy stone forcefully toward the approaching wheel" (243. deneme): iki elle kavranan kaya fırlatılmaz, üstüne gelen arabanın önünde de durulmaz. Taş yandan, tekerin önüne itilir.
const TEKERE_ATAN = K.i`^((?:[^.,]{0,50},\s+)?(?:he|she|the\s+(?:[\w-]+\s+){1,3}?))\s*(?:\w+ly\s+)?(?:hurls|throws|tosses|flings|casts|launches)\s+((?:the|a)\s+(?:[\w-]+,?\s+){0,3}?(?:stone|rock|boulder|log|wedge|block))\s+(?:\w+ly\s+)?(?:toward|towards|at|under|beneath|into|in\s+front\s+of|against)\s+(?:the\s+)?(?:[\w-]+\s+){0,4}?(wheels?|tires?)\b[^.!?]*(?=[.!?]|$)`;
export const tekereIten = (p) => (!dolu(p) ? p : her(p, (m) => cumleler(m).map((z) => z.replace(TEKERE_ATAN, (_, kim, tas, teker) => `${kim.trim()} shoves ${tas} in front of the ${/^t/i.test(teker) ? "tire" : "wheel"} from the side with both hands`)).join(" ")));
// "placing the wooden pieces one by one in front of the donkey", tarif "palm-sized" (244. deneme): hayvanın basacağı, tekerin geçeceği tahta avuç kadar değildir.
const BASILAN_AD = K.i`\b(?:pieces?|planks?|boards?|panels?|slabs?|mats?|branches|logs?|crates?)$`, TAHTA_BOYU = K.gi`,?\s*\b(?:palm|hand|fist|finger|pocket)-sized?\b`;
export const ustuneBasilan = (p) => {
  const ad = String(p?.nesne?.ad || "").trim(), t = p?.nesne?.tarif;
  if (!dolu(p) || typeof t !== "string" || !BASILAN_AD.test(ad) || t.search(TAHTA_BOYU) < 0) return p;
  const isim = ad.split(/\s+/).at(-1).replace(/[^\w-]/g, ""), basar = new RegExp(`\\b(?:steps?|stepping|walks?|walking|treads?|stands?|climbs?|drives?|driving|rolls?|rolling|crosses|crossing|hooves|feet|boots|paws|wheels?|tires?)\\b[^.]{0,40}?\\b(?:on|onto|over|across)\\s+the\\s+(?:[\\w-]+\\s+){0,3}?${isim}\\b`, "i");
  return !p.sahneler.some((x) => basar.test(String(x?.prompt || ""))) ? p : { ...p, nesne: { ...p.nesne, tarif: `${t.replace(TAHTA_BOYU, "").replace(/^[,\s]+/, "").replace(/[.;,\s]+$/, "")}, each as long as a man's arm and wide enough to stand on` } };
};
// "Fine wood grain texture is visible on his trembling fingers" (257. deneme), "Visible wood grain and fine sawdust particles cling to his skin" (227): ahşabın damarı eldeki değil elin altındaki yüzeydedir; ten damarlı tahta gibi çiziliyordu.
const DOKU_TENDE = K.gi`\b((?:(?:fine|rough|coarse|visible|deep|clear)\s+)*(?:wood(?:en)?|stone|granite|brick|bark|rust|metal)(?:\s+grain)?(?:\s+textures?)?\s+(?:is|are|stays?|remains?)\s+(?:(?:clearly|sharply|faintly)\s+)?(?:visible|sharp|clear)\s+)on(\s+(?:his|her|their|the\s+[a-z]+['’]s)\s+(?:[a-z]+\s+){0,2}?(?:fingers?|hands?|palms?|fingertips)\b)`;
const DAMAR_YAPISIR = K.gi`\b(?:visible\s+|fine\s+)?(?:wood|stone)\s+grain\s+and\s+([a-z])(?=[^.!?]{2,60}\b(?:cling|stick|coat|dust)s?\b[^.!?]{0,20}\b(?:skin|fingers?|hands?|face|palms?)\b)`;
export const dokuElde = (p) => (dolu(p) ? her(p, (m) => m.replace(DOKU_TENDE, "$1under$2").replace(DAMAR_YAPISIR, (_, harf, yer, butun) => (/(?:^|[.!?]\s+)$/.test(butun.slice(0, yer)) ? harf.toUpperCase() : harf))) : p);
// "A waist-up medium shot captures his trembling hands. Waist-up medium shot, 35mm film ..." (261. deneme): metnin ortasındaki kamera cümlesi ikinci bir çekim ister. Gösterdiği şey kendi cümlesi olur, çekim sondadır.
const ORTADA_KAMERA = K.i`^(?:an?|the)\s+(?:[\w-]+,?\s+){0,5}?(?:shot|close-?up)(?:\s+of\s+(?:the|his|her)\s+(?:whole\s+|entire\s+)?face)?\s+(?:shows?|captures?|reveals?|highlights?|emphasi[sz]es?|frames?)\s+([^.]+)\.$`;
const KISININ = K.i`^(his|her)\s+((?:[\w-]+\s+){0,3}?(hands|eyes|fingers|brows?|face|jaw|lips|shoulders|expression))(?:\s+((?:furrowed|clenched|narrowed|locked|fixed|tense|wet|twisted|tight)\b[^.]*))?$`, YUZUNDEKI = K.i`^(?:his|her|an?\s+)?\s*((?:(?:intense|quiet|sheer|deep|fierce|raw|pure|calm)\s+)?(?:determination|focus|concentration|relief|fear|joy|grief|sorrow|worry|terror|exhaustion|effort|strain|panic|pride|tenderness|disbelief))$`;
export const ortadaKamera = (p) => (dolu(p) ? her(p, (m) => {
  const c = cumleler(m), son = c.findLastIndex((z) => KAMERALI.test(z)), onun = /\b(?:she|her)\b/i.test(c.find((z) => /\b(?:he|she|his|her)\b/i.test(z)) || "") ? "Her" : "His";
  return c.flatMap((z, k) => {
    const ne = k < son && /\b(?:close-?up|medium|wide|full-body|waist-up|chest-up|long|macro)\b/i.test(c[son]) && z.match(ORTADA_KAMERA)?.[1]; // sondaki cümle çekimin boyunu söylemiyorsa boyu bu cümle söylüyordur (28. deneme)
    if (!ne) return [z];
    // "captures the moment he finds the ring": bulma yalnız bu cümlede yazıyordur, o iş kendi cümlesi olur.
    const an = ne.match(/^the\s+(?:[\w-]+\s+)?(?:moment|instant|second)\s+(?:when\s+|that\s+|as\s+)?((?:he|she|they|it|his|her|the|an?)\s+[\w-]+\s+.+)$/i)?.[1];
    if (an) return [`${an[0].toUpperCase()}${an.slice(1)}.`];
    const [, kim, sey, ad, nasil] = ne.match(KISININ) || [], duygu = ne.match(YUZUNDEKI)?.[1];
    if (sey) return [`${kim[0].toUpperCase()}${kim.slice(1)} ${sey} ${/s$/i.test(ad) ? "are" : "is"} ${nasil || "clearly visible"}.`];
    return duygu ? [`${onun} face shows ${duygu}.`] : /\b(?:moment|movement|motion|scene|atmosphere|mood|stance|scale|details?)\b/i.test(ne) ? [] : [z];
  }).join(" ");
}) : p);
// "She lies on the fresh snow, arms spreading wide to form large angel wings ... Medium wide shot, eye-level" (276. deneme): kızın sırtına kanat çizdirir, göz hizasından da kardaki biçim seçilmez. Kar meleği yukarıdan bakınca görünür.
const KAR_MELEGI = K.giu`\b(?:(to)\s+(?:form|make|create|shape|carve|leave)|(forming|making|creating|shaping|carving|leaving)|(makes|forms|creates|shapes|carves|leaves))\s+(?:an?\s+|the\s+|her\s+|his\s+)?(?:[\w-]+,?\s+){0,2}?(?:snow[\s-]+)?angels?(?:\s+(?:wings?|shape|figure))?(?!\p{L})(?:\s+(?:in|into)\s+the\s+(?:[\w-]+\s+)?(?:snow|powder))?`, SIRTUSTU = K.i`\b(?:lies|lying|on\s+(?:his|her|their)\s+back|falls?\s+back\w*)\b`;
// Özne kişi değilse ("The snow forms angel wings on the statue") biçim kar meleği değildir; "angelic face" kanat değil yüzdür.
const MELEK_YAPAN = K.i`^(?:(?:then|now|slowly|finally),?\s+)?(?:he|she|they)\b|^(?:the|an?|his|her|their|two|three|both)?\s*(?:(?!(?:of|around|on|in|near|behind|beneath|beside|under|above|frost|wind|ice|light)\b|snow\b(?!-))[\w-]+,?\s+){0,3}?(?:girls?|boys?|child|children|kids?|toddlers?|wom[ae]n|m[ae]n|daughters?|sons?|sisters?|brothers?|siblings|friends?|grand\w+|mother|father|couple|teenagers?)\b`;
const karMelegi = (p) => !dolu(p) ? p : her(p, (m) => {
  const y = /\b(?:snow\w*|powder)\b/i.test(m) ? cumleler(m).map((c) => (MELEK_YAPAN.test(c) ? c.replace(KAR_MELEGI, (_, to, ing) => `${to ? "to press" : ing ? "pressing" : "presses"} a wide snow-angel shape into the snow`) : c)).join(" ") : m;
  if (y === m || !SIRTUSTU.test(y)) return y;
  const c = cumleler(y), k = c.findLastIndex((z) => KAMERALI.test(z));
  if (k > 0) c[k] = "High-angle medium wide shot from straight above, the whole body and the shape in the snow in the frame, slow push-in.";
  return c.join(" ");
});
// "She reaches out a gloved hand" (276. deneme): tarifte ve olayda eldiven yok, yalnız o karede eldivenli el çizilir.
const ELDIVENLI = K.gi`\bgloved\s+(?=(?:[\w-]+\s+)?(?:hands?|fingers?|fingertips?|palms?|fists?)\b)`;
// Eldiveni işinin parçası olan kişinin eli çıplak çizilmez: cerrah, astronot, boksör, arıcı, hırsız.
const ELDIVEN_ISI = K.i`\b(?:surge(?:on|ry)|surgical|operating\s+(?:room|table)|doctor|dentist|nurse|paramedic|vet(?:erinarian)?\b|scientist|chemist|laborator(?:y|ies)|astronaut|cosmonaut|space\s?suit|box(?:er|ers|ing)\b|beekeep|bee\s?hive|burglar|thief|thieves|robber|firefight|fireman|div(?:er|ers|ing)\b|goalkeeper|goalie|weld|gardener|motorcycl|biker|ski(?:s|er|ers|ing)?\b|snowboard|ice\s+hockey|baseball|rac(?:er|ing)\b|cyclist|climber|mountaineer|knight|gauntlet|butler|chauffeur|magician|mime\b|falconer|forensic|mechanic|electrician|construction\s+worker|blacksmith|lineman|cleaner|janitor|garbage)`;
const yersizEldiven = (p) => !dolu(p) || ELDIVEN_ISI.test([p.karakter, p.ikinci?.tarif, p.ucuncu?.tarif, p.dunya, ...p.sahneler.map((x) => x?.prompt)].join(" ")) || /\b(?:glove|mitten)/i.test(`${p.karakter || ""} ${p.ikinci?.tarif || ""} ${p.ucuncu?.tarif || ""} ${p.nesne?.ad || ""}`) || p.sahneler.some((x) => /eldiven/iu.test(x?.olay || "") || /\b(?:gloves|mittens)\b/i.test(x?.prompt || "")) ? p : her(p, (m) => m.replace(ELDIVENLI, ""));
// "A palm-sized vintage black rotary telephone ... She lifts the old telephone toward her ear" (291. deneme): çevirmeli telefon avuca sığmaz, kulağa götürülen de gövdesi değil ahizesidir; gövde masada kalır.
const KABLOLU = K.i`\b(?:rotary|coiled\s+cord|corded|landline|bakelite|candlestick)\b`, TELEFON_BOYU = K.gi`\b(?:(?:an?\s+)?(?:palm|hand|pocket|fist)-sized)\s+(?=(?:[\w-]+\s+){0,4}(?:tele)?phone\b)`;
const TELEFON_KULAKTA = K.gi`\b(lifts?|raises?|brings?|holds?|press(?:es)?|lifting|raising|bringing|holding|pressing|puts?|places?|keeps?)\s+(?:(slowly|carefully|gently|hesitantly)\s+)?the\s+((?:[\w-]+\s+){0,3}?(?:tele)?phone)\s+((?:\w+ly\s+)?(?:up\s+)?(?:to|toward|towards|against|near|close\s+to|at)\s+(?:his|her|the)\s+(?:ear|cheek|face|mouth))\b`, TELEFONU_ACAN = K.gi`\b(picks\s+up|grabs|snatches|hangs\s+up|puts\s+down)\s+the\s+((?:[\w-]+\s+){0,3}?(?:tele)?phone)\b(?!\s+(?:handset|receiver|book|booth|number|cord|off\b))`, KULAKTAKI_GOVDE = K.gi`\bthe\s+(?:heavy\s+)?(?:(?:black|dark|cold|smooth|polished)\s+)*(?:plastic|bakelite|metal|telephone|phone)\s+(?=(?:presses|rests|stays|is\s+pressed)\s+(?:\w+ly\s+)?(?:against|on|to|at)\s+(?:his|her)\s+(?:cheek|ear)\b)`;
export const ahizeTutan = (p) => {
  const n = p?.nesne;
  if (!dolu(p) || !KABLOLU.test(`${n?.ad || ""} ${n?.tarif || ""}`) || !/\b(?:tele)?phone\b/i.test(`${n?.ad || ""} ${n?.tarif || ""}`)) return p;
  const kisa = (t) => String(t).replace(TELEFON_BOYU, (x) => (/^an?\s/i.test(x) ? `${x[0]} ` : "")).replace(/^a (?=[aeiou])/i, "an ");
  const q = her(p, (m) => m.replace(TELEFON_KULAKTA, (_, f, nasil, tel, kulak) => { const ek = !/\b(?:lift|rais|bring|hold)/i.test(f) ? "" : ", its coiled cord hanging down to the base on the table"; return `${f} ${nasil ? `${nasil} ` : ""}the handset of the ${tel} ${kulak}${ek}`; })
    .replace(TELEFONU_ACAN, "$1 the handset of the $2").replace(KULAKTAKI_GOVDE, (x) => (/^T/.test(x) ? "The handset " : "the handset ")));
  return { ...q, nesne: { ...q.nesne, tarif: kisa(q.nesne.tarif) } };
};
// "Küçük kardeş gidona dokunur, büyük kardeş ona bakar" (295. deneme): karede yalnız küçük kardeş vardı. Başka sahnede adıyla anılan büyük, olayda yanındaki çocuğa bakıyorsa karede de durur.
// Bakan, cümlenin öznesi olmalı ve baktığı kişi yazılmalıdır: "babasını bekler", "telefonda babayı izler", "babası kapıdan ona bakar" cümlelerinde büyük çocuğun arkasında değildir.
const BUYUKLER = [["(?:big|older|elder)\\s+brother", "büyük\\s+kardeşi?|ağabeyi?|abi(?:si)?"], ["(?:big|older|elder)\\s+sister", "büyük\\s+kardeşi?|abla(?:sı)?"], ["father", "baba(?:sı)?"], ["mother", "anne(?:si)?"], ["grandfather", "dede(?:si)?|büyükbaba(?:sı)?"], ["grandmother", "nine(?:si)?|(?:baba|anne|büyük)anne(?:si)?"], ["teacher", "öğretmeni?"], ["(?:old\\s+)?master", "usta(?:sı)?"]]
  .map(([en, tr]) => [en, tembel(() => new RegExp(`(?<!\\p{L})(?:${tr})\\s+(?:(?!(?:gibi|için|ile|ve|ama|\\p{L}+(?:ken|[ıiuü]nc[ae])|(?!yerden?\\s|elinden?\\s)\\p{L}+[dt][ae]n?)\\s)\\p{L}+\\s+){0,6}?(?:ona|onu|(?:kardeş|oğl|kız|torun|çocuğ|öğrenci|çırağ)\\p{L}*[aeıiuü]|arkasında|arkasından|arkadan|yanında|yanından|başında)\\s+(?:(?!\\p{L}+[dt][ae]n?\\s)\\p{L}+\\s+){0,2}?(?:bak(?:ıyor|ar|ıp|arak|arken|makta)|izl(?:iyor|er|eyip|eyerek|erken)|seyre(?:diyor|der|derek|derken)|gülümse(?:r|yor|yerek|rken))(?!\\p{L})`, "u"))]);
const YANINDA_DEGIL = K.u`(?<!\p{L})(?:fotoğra|resm|resim|rüya|hayal|ayna|ekran|video|telefon|uzak|hatır)\p{L}*`;
const KARE_INSANI = K.g`\b[Tt]he\s+(?:(?:old|young|little|elderly)\s+)?(man|woman|boy|girl|lady)\b(?!['’]s)`;
export const bakanBuyuk = (p) => {
  const ad = String(p?.ikinci?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").trim();
  if (!dolu(p) || !ad) return p;
  const hepsi = p.sahneler.map((x) => x?.prompt || "").join(" "), B = BUYUKLER.map(([en, tr]) => [hepsi.match(new RegExp(`\\b[Tt]he\\s+(${en})\\b(?!['’]s)`, "i"))?.[1], tr]).filter(([en]) => en && en.toLowerCase() !== ad.toLowerCase());
  if (!B.length) return p;
  const onu = /\b(?:sister|daughter|girl|woman|mother)\b/i.test(`${ad} ${turu(p.ikinci.tarif)}`) ? "her" : "him";
  return her(p, (m, i, x) => {
    const c = cumleler(m), olay = String(x?.olay || "").toLocaleLowerCase("tr");
    if (YANINDA_DEGIL.test(olay) || !new RegExp(`^The\\s+${ad.replace(/[^\w\s-]/g, "")}\\b`, "i").test(c[0] || "")) return m;
    const en = B.find(([, tr]) => tr.test(olay))?.[0]?.toLowerCase();
    if (!en || new RegExp(`\\b${en}\\b`, "i").test(m)) return m;
    const uc = [...m.matchAll(KARE_INSANI)].some(([, k]) => !new RegExp(`\\b${k}$`, "i").test(ad)); // kahraman da o karedeyse üç kişidir
    return [c[0], `The ${en} steps up right behind ${onu}, watching ${onu}.`, ...c.slice(1).map((z) => (KAMERALI.test(z) && /\b(?:shot|close-?up)\b/i.test(z) ? `Medium wide shot, eye-level, gentle push-in, ${uc ? "all three" : "both"} of them whole in the frame.` : z))].join(" ");
  });
};
// "Pencere kenarında oturan annesine albümü uzatır" (299. deneme): karede annenin oturduğu hiç yazmıyordu, oğul da "from the window toward the mother" yürüyordu. Oturan oturduğu yerde çizilir ve kalkana kadar oturur.
const OTURDUGU = K.u`(?:(pencere|cam|masa|sofra|soba|ocak|şömine|bank|koltuk|koltu[kğ])\p{L}*\s+(?:(?:kenar|ön|baş|yan)\p{L}*\s+)?(?:\p{L}+\s+)?)?otur(?:an|makta\s+olan)\s+(?:(?:yaşlı|hasta|yorgun|üzgün|ihtiyar|küçük|genç|kendi|sessiz|dalgın|solgun|suskun|uyuyan|zayıf|kör|unutkan)\s+){0,2}?(?:(?:anne|baba|dede|nine|nene|anneanne|babaanne|büyükanne|büyükbaba|abla|ağabey|kardeş|eş|karı|koca|usta|kadın|torun)\p{L}*?(?:n[ae]|n[ıiuü]|n[ıiuü]n|yl[ae]|y[ae])|(?:adam|kız|ihtiyar|kadın|çocuğ)(?:[ae]|[ıiu]n))(?!\p{L})`;
const OTURANI_VAR = K.i`\b(?:sits?|sitting|seated|sat|lies|lying|lap|stands?|standing|kneel\w*|crouch\w*|walks?|rises|runs?)\b`, KALKAN = K.u`(?<!\p{L})(?:ayağa|kalk|doğrul|yürü|koş|dans)\p{L}*`;
const OTURMA_YERI = { pencere: "on a chair by the window", cam: "on a chair by the window", masa: "on a chair at the table", sofra: "on a chair at the table", soba: "on a chair beside the stove", ocak: "on a chair beside the stove", şömine: "on a chair by the fireplace", bank: "on the bench" };
export const oturanKarede = (p) => {
  const ad = String(p?.ikinci?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").trim();
  if (!dolu(p) || !ad || p?.ucuncu || !/\b(?:man|woman|boy|girl|lady)\b/i.test(turu(p.ikinci.tarif))) return p;
  const r = new RegExp(`\\b([Tt]he)\\s+(${ad.replace(/[^\w\s-]/g, "")})\\b(?!['’])`);
  let yeri = "", mekan = "";
  return her(p, (m, i, x) => {
    const olay = String(x?.olay || "").toLocaleLowerCase("tr"), o = olay.match(OTURDUGU), burasi = String(x?.yer || "").trim();
    if (KALKAN.test(olay) || burasi !== mekan) yeri = "";
    const ilk = !yeri && !!o;
    if (ilk) mekan = burasi;
    if (ilk) yeri = OTURMA_YERI[o[1]] || (/^koltu/.test(o[1] || "") ? "in an armchair" : "on a chair");
    if (!yeri || !r.test(m)) return m;
    const c = cumleler(m), onun = c.filter((z) => r.test(z)).join(" ");
    if (OTURANI_VAR.test(onun.slice(onun.search(r)))) return m;
    if (ilk) return [c[0].replace(/\s+from\s+the\s+(?:window|table|stove|fireplace|bench)(?=\s+towards?\s+the\s)/i, (y) => (yeri.includes(y.trim().split(" ").at(-1)) ? "" : y)), `The ${ad} sits ${yeri}.`, ...c.slice(1)].join(" ");
    return [c[0], `The ${ad} stays seated ${yeri.replace(/\ba (?=chair)|\ban (?=armchair)/, "the ")}.`, ...c.slice(1)].join(" ");
  });
};
// "Albümü annesine uzatır" (299. deneme): karede albüm "with both arms wrapped around it" göğse basılıydı, veren kişi saklıyor gibi duruyordu.
const UZATAN = K.u`(?<!(?:el|kol|parma[kğ]|boyn|baş|bacak|ayak)\p{L}*\s+(?:\p{L}+\s+)?)uzat(?:ır|ıyor|arak|ırken|maktadır)(?!\p{L})`;
const SIMSIKI = K.i`\b(?:holding|clutching|carrying|hugging|cradling)\s+(the\s+(?:[\w-]+\s+){0,3}?[\w-]+)\s+(?:with\s+both\s+arms\s+wrapped\s+(?:\w+ly\s+)?around\s+it|(?:\w+ly\s+)?(?:to|against)\s+(?:his|her)\s+chest)\b`;
export const uzatanVerir = (p) => {
  const ad = String(p?.ikinci?.ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").trim();
  return !dolu(p) || !ad ? p : her(p, (m, i, x) => (UZATAN.test(String(x?.olay || "").toLocaleLowerCase("tr")) && m.toLowerCase().includes(ad.toLowerCase()) && !/\b(?:holds?|holding|reach\w*)\s+out\b|\b(?:offer|hand(?:s|ing)|extend)\w*\b/i.test(m) ? m.replace(SIMSIKI, (_, ne, yer) => `holding out ${ne} to ${new RegExp(`\\bthe\\s+${ad.replace(/[^\w\s-]/g, "")}\\b`, "i").test(m.slice(0, yer)) ? (/\b(?:woman|girl|lady)\b/i.test(turu(p.ikinci.tarif)) ? "her" : /\b(?:man|boy)\b/i.test(turu(p.ikinci.tarif)) ? "him" : "it") : `the ${ad}`} with both hands`) : m));
};
// "A brief, ghostly smile" (299. deneme): soluk gülüş hayalet çizdirir.
const HAYALET_GULUS = K.gi`\b(an?|the|his|her)\s+(?:(?:brief|faint|small|soft),?\s+)?(?:ghostly|ghostlike|spectral|haunted|ethereal)\s+(smile|grin|expression|look|calm)\b`;
export const hayaletGulus = (p) => (dolu(p) ? her(p, (m) => m.replace(HAYALET_GULUS, (_, a, n) => `${/^an?$/i.test(a) ? (a[0] === "A" ? "A" : "a") : a} faint ${n}`).replace(/\b(?:a|the)\s+ghost\s+of\s+a\s+smile\b/gi, "a faint smile")) : p);
// Dünyada "the street shows through the window" yazarken sahnede "the window frame is on the right, the street is on the left" (291. deneme): sokak odanın öbür yanında durmaz.
const PENCEREDEN = K.i`\bthe\s+(?:[\w-]+,?\s+){0,2}?(sea|ocean|harbou?r|street|forest|city|village|river|lake|valley|mountains?|waves)\s+shows?\s+through\s+the\s+window\b(?!s)`;
export const sokakPencerede = (m, dunya) => {
  const ne = typeof m === "string" && String(dunya || "").match(PENCEREDEN)?.[1];
  if (!ne) return m;
  const yan = new RegExp(`(?:,\\s+(?:and\\s+|while\\s+)?|\\s+and\\s+)the\\s+(?:[\\w-]+\\s+){0,2}?${ne}\\s+(?:is|lies|stands|stretches)\\s+on\\s+the\\s+(?:left|right)(?=[,.;])|(?:^|(?<=[.!?]\\s))The\\s+(?:[\\w-]+\\s+){0,2}?${ne}\\s+(?:is|lies|stands|stretches)\\s+on\\s+the\\s+(?:left|right)[.]\\s*`, "g");
  return m.replace(yan, "").trim();
};
// "The workbench lies on the left, the heavy wooden workbench stands on the right" (293. deneme): atölyede iki tezgâh çiziliyordu. Sıfatları çelişmeyen aynı eşya tektir, tarifi uzun olan kalır; "eski ocak" ile "ocak" iki ayrı eşyadır.
const MOBILYA = "workbench|counter|stove|fireplace|forge|oven|anvil|loom|piano|altar|cauldron", MOBILYA_YERI = "(?:stands?|sits?|is|lies|rests?)\\s+on\\s+the\\s+(?:left|right)";
const CIFT_TEZGAH = tembel(() => new RegExp(`\\b([Tt]he)\\s+((?:[\\w-]+,?\\s+){0,3}?)(${MOBILYA})\\s+(${MOBILYA_YERI}),\\s+(?:and\\s+|while\\s+)?the\\s+((?:[\\w-]+,?\\s+){0,3}?)\\3\\s+(${MOBILYA_YERI})(?=[.,;])`));
export const tekTezgah = (p) => {
  const d = dolu(p) && String(p.dunya || ""), y = d && d.match(CIFT_TEZGAH);
  if (!y) return p;
  const [tam, bas, a, ad, yerA, b, yerB] = y, kume = (x) => x.toLowerCase().split(/[\s,]+/).filter(Boolean), kisa = kume(a).length <= kume(b).length ? a : b, uzun = kisa === a ? b : a;
  if (!kume(kisa).every((x) => kume(uzun).includes(x)) || kume(uzun).some((x) => /^(?:old|new|second|other|another|smaller|larger|broken|abandoned)$/.test(x) && !kume(kisa).includes(x))) return p;
  return { ...p, dunya: d.replace(tam, `${bas} ${uzun}${ad} ${kisa === a ? yerB : yerA}`) };
};
// Atölyede tek tezgâh var, "then rests the shoe on the table" (139. deneme), "knife rests on the edge of the table" (300. deneme): olaydaki "masa" tezgâhın kendisidir, ikinci bir masa çizilmez.
const ATOLYE_MASASI = K.gi`\b((?:the|his|her|on)\s+(?:(?:wooden|oak|heavy|old|dusty|worn|dark|scarred|sturdy)\s+){0,3})table(?=[,.;]|\s+(?:surface|edge|top|nearby|beside|in|with|near|behind|before|under|as|while|and)\b)`, TEZGAHLAR = K.gi`\b(?:work\s?bench(?:es)?|benches|bench|desks?|tables?|counters?|altar)\b`;
export const tezgahMasa = (p) => {
  const d = dolu(p) && String(p.dunya || "").match(TEZGAHLAR);
  return !d || !d.every((x) => /^work\s?bench/i.test(x)) ? p : her(p, (m) => m.replace(ATOLYE_MASASI, "$1workbench"));
};
// "Gözündeki büyüteçle dişlileri yerinden oynatır" (293. deneme): saatçinin gözlüğü karede yoktu.
const GOZDE_BUYUTEC = K.u`(?<!\p{L})göz(?:ündeki|ünde|üne)\s+(?:\p{L}+\s+){0,3}büyüte[cç]`, BUYUTEC = K.i`\b(?:loupe|magnif\w*|monocle|eyeglass)\b`;
export const gozundekiBuyutec = (p) => !dolu(p) ? p : her(p, (m, i, x) => {
  const c = cumleler(m), o = (c[0] || "").match(/\b(he|she|his|her)\b/i)?.[1].toLowerCase() || (/\b(?:boy|man)\b/i.test(c[0] || "") ? "his" : /\b(?:girl|woman)\b/i.test(c[0] || "") ? "her" : "");
  return !o || BUYUTEC.test(m) || !GOZDE_BUYUTEC.test(String(x?.olay || "").toLocaleLowerCase("tr")) ? m : [c[0], `A small black eye loupe is held in front of ${/^(?:she|her)$/.test(o) ? "her" : "his"} right eye.`, ...c.slice(1)].join(" ");
});
// "Gözlerini karanlık dolap kapısının aralığından çıkan dört parmak ucuna dikmiş" (310. deneme): karede yalnız "the dark gap of the wardrobe" vardı, sözün andığı el hiç görünmüyordu.
const GIZLI_EL_TR = K.u`(?<!\p{L})(dola[pb](?!l)|gardıro[pb]|çekmece|perde|yata[kğ]|sandı[kğ]|kapı)\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:ara(?:lı[kğ])?\p{L}*|iç\p{L}*|alt\p{L}*|arka\p{L}*|ard\p{L}*|kenar\p{L}*)?\s*(?:\p{L}+\s+)?(?:çıkan|uzanan|beliren|görünen|sarkan)\s+(?:\p{L}+\s+){0,3}?(parmak|el(?=(?:i|in|e|den|ler)?(?!\p{L})))`;
const GIZLI_EL_YERI = [[/^(?:dola|gardıro)/, "around the edge of the wardrobe door"], [/^çekmece/, "over the edge of the half-open drawer"], [/^perde/, "around the edge of the curtain"], [/^yata/, "over the floorboards from under the bed"], [/^sandı/, "over the rim of the open chest"], [/^kapı/, "around the edge of the door"]];
const BASKASININ_ELI = K.i`\b(?:the|an?|another|one|two|three|four|five|pale|small|human|single|tiny)\s+(?:(?!(?:his|her|of|with|and)\b)[\w-]+\s+){0,3}?(?:hands?|fingers?|fingertips?)\b`;
export const gizliElKarede = (p) => !dolu(p) ? p : her(p, (m, i, x) => {
  const y = String(x?.olay || "").toLocaleLowerCase("tr").match(GIZLI_EL_TR), c = cumleler(m), isi = c.filter((z) => !KAMERALI.test(z)).join(" ");
  if (!y || c.length < 2 || BASKASININ_ELI.test(isi)) return m;
  const [, yer] = GIZLI_EL_YERI.find(([t]) => t.test(y[1]));
  return [c[0], `${y[2] === "parmak" ? "Four human fingertips curl" : "A single human hand curls"} ${yer}, everything behind it stays in the dark.`, ...c.slice(1)].join(" ");
});
export const ANLASILIR = [ikiDuzen, perdeliAyak, kucaktakiBebek, bastanElde, gizliElKarede, tulumAdi, tarifteYer, tarifteEl, takisiBastan, beldekiBastan, cebindenBastan, bosKapDolu, bakanBuyuk, oturanKarede, uzatanVerir, hayaletGulus, tekTezgah, tezgahMasa, gozundekiBuyutec, ortadaYazan, ahizeTutan, bedeniEsya, mekandakiEsya, ipleCeker, ipinUcu, verenDoner, acilanKapi, yaslandigi, tekIs, sonBakis, turkceGiysi, parlayanGoz, sonukIsik, yerdekiElde, disaridaKalan, karMelegi, yersizEldiven, kapiyiCalan, camiCalan, sarilanYanda, ortadaKamera, derindeYurur, zamirdenAda, dokuElde, kucagindakineGiden, kucukSaat, gozlukTarifte, kullanirkenElde, mutfaktaGecen, tasitaBinen, sargiliHayvan, yumakHalkasi, bagiGorunur, suCekilmez, yaklasanYagis, anlikTarif, akanEsya, ustuneBasilan, tekereIten, gorunmeyenAmac, cocukBoyu, havadaYer, unutulanKahraman, yanindanGecen, ayniKopru, durmusDegil, gozuBagli, turkceAdli, ezilenKirik, ayagindakiniDiken, sudaSuren, kurekIkiElle, kolKumasi, sutunIple, duraninHayvani, turkceEsya, butunCalgi, firinaGiren, bekleyenCocuk, calgiKucakta, resimYatar, orerkenOturur, gecedenSabaha, hayvanYatagi, ortuluYuz, hayvaninEsyasi, tekEsya, gorunenIp, ayriCanli, halattaAsili, carktaYuruyen, bagliEsya, kalabalikEli, gozleGorulen, buzdaKalan, pesindekiSuru, yolUzanir, agIgnesi, dizdekiEsya, dizindeKalir, calgiCenede, dikDuran, sandalyeMasasi, giysiYokSoz, deriToynak, tekRenkGiysi, isiyleAnilan, kalabalikGelir, nazikDokunan, kasGorunmez, esyaRengi, tekIsliKol, duyulanSes, trenRayda, kapininOnu, olayinYeri, sepettekiUcan, kasabayaVaran, pervaneCeviren, acikKokpit, tasitKadraji, solanIleTaze, duranEsya, kayanTekne, kalabalikYapar, tekYon, renkliEsya, icineSigan, tekTasma, tekKapi, notsuz, dusuncesiz, golgeKisi, eldekiDurmaz, ikiTezgah, yerindeYon, sargiliUcus, kendiTasmasi, ayagindaki, kaldirilanYuk, ustundenAlinan, olumsuzsuz, ucOzne, cuvalBezi, cozulenKosum, cocukKadraji, sessiz, kayipEsya, olcusuz, sadeEsya, yerindekiAski, kayissiz, dogruKat, suSeviyesi, kucaktaki, ulasilanEl, aletiElinde, tavanYukarida, kendiYani, vurulanKarede, yerdekineSarilan, boslukAdi, ustUcuElde, sapindanTutan, kumesiz, ikiKezYanda, dolanEsya, ucluKadraj, duzTas, asiliEl, kosanaYetisen, eldeKullanilan, suruSuren, acilanYol, ikiYerde, kucaktanUzanan, boynundaki, renkNotsuz, halDegisen, sonundaSaglam, binilenEsya, tekYonluIsik, bosAlet, hamurElde, pisenHamur, kirisikBelirmez, duzelenEsya, golgeliYan, kokusuz, havalanan, dururkenVerir, dizindekiIs, serilenKumas, yerindenKalkan, tokmakla, ipKalinligi, yanlariUyan, adsizEsya, orulenDal, kapananDelik, gizliGoz, gorusAcik, kirilanDunya, soyutHedef, benzetmesiz, yerindeGeren, davulDerisi, tepkiyiYaz, agirIten];

// "Zaman daralıyor ve" diye biten söz, altyazıda ve seste yarım kalır. Üç noktayla bilerek kesilen söz durur.
const ASILI = K.iu`[,\s]+(?:ve|veya|ya da|fakat|çünkü|ama)\s*(?:\.(?!\.)|!|$)`;
export const sozuBitir = (soz) => {
  const x = String(soz || "").trim().replace(/\s*[,;:]+(["”’]?)$/, "$1"), y = /(?:…|\.\.\.)["”’]?$/.test(x) ? x : x.replace(new RegExp(`${ASILI.source}$`.replace("|$)$", ")?$"), "iu"), "!");
  return !y || /[.!?…]["”’)]?$/.test(y) ? y : `${y}.`;
};

// "Eski kentin taş sokağında atın nallarına bez bağlar": yazar sokağın yanına uçurum koydu ("çocuğu uçuruma sürükleyebilirdi", 102. deneme), dünya tarifinde uçurum yok, sahne havada kaldı.
const DUZ_YER = K.u`(?<!\p{L})(?:soka[kğ]|çarşı|meydan|kent(?:in|te|teki)|mahalle|pazar(?!t|lı)|oda(?:da|sı|nın)|mutfak|mutfağ|dükk[aâ]n|atölye|okul|hastane|avlu|bahçe)\p{L}*`, YUKSEK_YER = K.u`(?<!\p{L})(?:uçurum|dağ(?!ıt|ıl|ın(?:ık|ıt))|yamaç|yamac|kayalı[kğ]|kanyon|vadi|tepe|çatı|dam(?:da|a|dan)|kule|köprü|sur(?:lar|un|dan|da)|balkon|kuyu|falez|yar(?:ın|dan|a)(?!\p{L}))\p{L}*`;
// Olay "iki komşusu koşarak çarka destek verir", söz "o bu yükü tek başına sırtlanmıştı!" (112. deneme): aynı anda gördüğümüzün tersi söylenir. Soran, olumsuz ve "dakikalarca, ta ki" diyen söz kalır.
const YARDIMCI = K.u`(?<!\p{L})(?:komşu|arkadaş|köylü|torun|kardeş|usta|çırak|oğl|kız|eşi|baba|anne|dost|dede|nine|yolcu|balıkçı|işçi)`, YARDIM_EDER = K.u`(?<!\p{L})(?:yardım(?:a|ına)?\s(?:koş|gel|et|ed|yetiş)|destek\s(?:ver|ol)|omuz\sver|el\sat(?:ar|ıp|tı)|birlikte\s(?:it|çek|çevir|döndür|kaldır|taşı|tut))`;
export const tekBasina = (sahneler) => {
  const kucuk = (x) => String(x || "").toLocaleLowerCase("tr"), yalniz = /(?<!\p{L})(?:tek|yalnız)\s+başına(?!\s*(?:değil|kal(?:a|ma)|başar|yap(?:a|ı)ma|gel(?:e|i)me|yet(?:e|i)?(?:m|ş)))(?!\p{L})/u;
  const x = (sahneler || []).find((y) => { const soz = kucuk(y?.seslendirme); return yalniz.test(soz) && !/\?|ta\s*ki|derken|önce|artık|değil|dek(?!\p{L})|kadar/u.test(soz) && YARDIMCI.test(kucuk(y?.olay)) && YARDIM_EDER.test(kucuk(y?.olay)); });
  return x ? String(x.seslendirme).trim() : "";
};
// Konu "dev su küpünü ... kapıya götürür", hikâyede küp "köyün ortasındaki kuyunun içine bırakılıyor" ve kapı hiç geçmiyor (109. deneme): konunun söylediği yere varılmayan film başka bir filmdir. "Kıyıya çekmeye çalışır" varacağını söylemez.
const VARIS = [["kapı", K.u`kapı|eşi[kğ]`], ["ağıl", K.u`(?<!\p{L})ağıl`], ["ahır", K.u`ahır`], ["kara|kıyı|sahil", K.u`(?<!\p{L})kara(?:ya|da|dan)(?!\p{L})|kıyı|sahil|kumsal|kumlar`], ["yuva", K.u`yuva`], ["liman|iskele", K.u`liman|iskele|rıhtım`],
  ["pazar|çarşı", K.u`pazar|çarşı`], ["tepe|zirve", K.u`tepe|zirve|yukarı`], ["çatı|dam", K.u`çatı|(?<!\p{L})dam(?!l|g|a[dt])`], ["kule", K.u`kule`], ["köy", K.u`köy`]];
export const varilmayanYer = (konu, sahneler) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), metin = (sahneler || []).map((x) => `${x?.olay || ""} ${x?.seslendirme || ""}`).join(" ").toLocaleLowerCase("tr");
  for (const [ad, gecer] of VARIS) {
    const m = k.match(new RegExp(`(?<!\\p{L})(?:${ad})(?:s?[ıiuü]n[ae]|y?[ae])\\s+(?:götür|taşı|ulaştır|sok|indir|getir|çek|çıkar)(?!y?[ae]?m(?:[ae]z|[ae]d|[ıiuü]yor)|\\p{L}*?rken)\\p{L}*(?!\\p{L}|\\s+(?:çalış|uğraş|iste|için|üzere|zorunda))`, "u"));
    if (m && !gecer.test(metin)) return m[0];
  }
  return "";
};
// "Genç hamal, küçük kardeşi ve eşeğiyle ..." (113. deneme): kardeş üç olayın hiçbirinde yok, son sözde birden "kardeşinin saklandığı kapı" çıkıyor. Yanındakiler konuda sayılıyorsa en az bir olayda görünür.
const YANINDAKI = [["kardeş", K.u`karde[şs]|çocu[kğ]|(?<!\p{L})kız|oğlan`], ["torun", K.u`torun|çocu[kğ]|(?<!\p{L})kız|oğlan`], ["oğl", K.u`(?<!\p{L})oğ(?:l|ul)|çocu[kğ]`], ["kız", K.u`(?<!\p{L})kız(?!ıl|gın|ar|dır)|çocu[kğ]`], ["usta", K.u`(?<!\p{L})usta|(?:yaşlı|ihtiyar)\s+adam`],
  ["komşu", K.u`komşu|köylü|yardım|iki\s+(?:kişi|adam|kadın|genç)`], ["anne", K.u`anne|kadın`], ["baba", K.u`baba|adam`], ["dede", K.u`dede|adam`], ["arkadaş", K.u`arkadaş|dost`], ["eşe[ğk]", K.u`eşe[ğk]|sıpa|hayvan`], ["köpe[ğk]", K.u`köpe[ğk]|hayvan`], ["at", K.u`(?<!\p{L})at(?:ı\p{L}*|a|ın|la|tan|ta)?(?!\p{L})|hayvan`], ["keçi", K.u`keçi|oğla[kğ]|hayvan`], ["deve", K.u`deve|hayvan`]];
// "Ayağı incinen köpeği sırtında taşıyarak yokuşu çıkar" konusunda film "Çünkü köpeğin ayağı incinmişti." diye bitti (252. deneme): izleyici köpeği ve sargıyı ilk saniyede gördü.
// Son söz "çünkü" ile konunun kendi sözlerini geri söylüyorsa yeni bir şey öğretmiyordur. 177 hikâyede yalnız bu film böyledir.
const SON_BAGLACI = K.u`^(?:çünkü|meğer|aslında|işte|artık|sonunda|şimdi|onun|onu|için|çok|hep|yine|ancak|yalnız\p{L}*|sadece|vardı|oldu\p{L}*)$`;
const sonKokleri = (x) => String(x || "").toLocaleLowerCase("tr").replace(/[^\p{L}\s]/gu, " ").split(/\s+/).filter((w) => w.length > 2 && !SON_BAGLACI.test(w)).map((w) => w.replace(/ğ/g, "k").slice(0, 4));
export const bilinenSon = (konu, soz) => {
  const son = sonKokleri(soz), konuda = new Set(sonKokleri(konu));
  return /^\s*çünkü(?!\p{L})/iu.test(String(soz || "")) && son.length > 1 && son.every((w) => konuda.has(w));
};
const HEPSI = K.u`(?<!\p{L})(?:üçü|hepsi|hep\s+birlikte|hep\s+beraber|yanındakiler|diğerleri|ötekiler)`;
export const gorunmeyenYoldas = (konu, sahneler) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), olaylar = (sahneler || []).map((x) => x?.olay || "").join(" ").toLocaleLowerCase("tr");
  const uclu = k.match(/^[^,.;]{3,40},\s+((?:\p{L}+\s+)?\p{L}+)\s+ve\s+(\p{L}+y?l[ae])(?!\p{L})/u), gelen = k.match(/(?<!\p{L})(iki\s+\p{L}+)\s+(?:(?:yardım|imdad)ına\s+koş|koşup\s+gel|gelir|gelip)/u);
  if (!/[çğışöü]/.test(olaylar) || HEPSI.test(olaylar)) return "";
  for (const ad of [uclu?.[1], uclu?.[2], gelen?.[1]].filter(Boolean)) {
    const son = ad.split(/\s+/).at(-1), y = YANINDAKI.find(([x]) => new RegExp(`^${x}(?:(?:s?[ıiuü])(?:y?l[ae])?|(?:s?[ıiuü]n?)?l[ae])$`, "u").test(son));
    if (y && !y[1].test(olaylar)) return ad;
  }
  return "";
};
// "Deniz tanrısı Poseidon denizcilere kızıyor" (91. deneme): üç olayda da yalnız vazoya sarılan denizci vardı, Poseidon hiç görünmedi. Konunun öznesi olan olağanüstü varlık en az bir olayda kendi bedeniyle görünür:
// "Poseidon'un dev dalgaları" onun görünmesi değildir, "Poseidon'un eli" öyledir. Hayalet, canavar ve cin aranmaz: korku filmi onları göstermeyip sonunda başka bir şey çıkarabilir.
const VARLIK = K.u`(?<![\p{L}])(poseidon|zeus|hades|athena|afrodit|medusa|thor|odin|loki|anubis|hermes|apollo|ares|herkül|ejderha|ejder|uzaylı|dinozor|deniz\s?kızı|vampir|zombi|melek|cadı|peri|robot|minotor|anka(?:\s+kuşu)?|tek\s?boynuz|unicorn|kardan\s+adam|kurt\s+adam|oyuncak\s+ayı|kukla|korkuluk|mumya|cüce)(?:l[ae]r)?(?!\s+(?:kemi|fosil|iskelet|yumurta|diş(?!\s+(?:dokt|hek)|çi)|lahit|lahd|mezar|şehri|ülke|diyar|kostüm|oyunca|heykel|maske|film|resm|resim|gibi|kadar|misali|adlı|adında|isimli|dövme|masal|süpürge|kol|parça|iz|mağara|bac|balı(?!kç)|kazan|avc|kılığ|müze|yuva|ses(?!l)|gemi(?!ye|de|ci)|köy(?!e|de|l)|kitab|kitap|şapka))(?=\s|[.,;!?]|$|['’]?y?l[ae](?!\p{L}))`;
const BEDENI = "(?:\\p{L}+\\s+){0,3}?(?:baş|kafa|el(?:i|ler|in)|göz|yüz|kol|omuz|omz|kanat|kanad|pençe|sırt|göğ|kuyru|boyn|boyu|ayak|ayağ|gövde|beden|ağ[ıi]?z|diş|sakal|saç|kuca|yanı|önü|arka|karşı|üst|siluet)";
export const gorunmeyenVarlik = (konu, sahneler) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), ad = k.match(VARLIK)?.[1], olaylar = (sahneler || []).map((x) => x?.olay || "").join(" . ").toLocaleLowerCase("tr");
  if (!ad || !/[çğışöü]/.test(olaylar)) return "";
  const tanri = new RegExp(`(?<!\\p{L})tanr[ıi]\\p{L}*\\s+(?:${ad})|^\\p{L}*\\s*tanr[ıi]`, "u").test(k), adi = `(?<!\\p{L})(?:${ad.replace(/\s+/g, "\\s?")}${tanri ? "|tanrı(?:ça)?" : ""}|dev\\s+(?:varlık|yaratık|canlı)|yaratık|canavar)`;
  const gorunur = new RegExp(`${adi}(?!['’]?(?:s?n?[ıiuü]n)(?!\\p{L}))|${adi}['’]?s?n?[ıiuü]n\\s+${BEDENI}`, "u");
  return gorunur.test(olaylar) ? "" : ad;
};
// "Komşuları kervanı değil, küçük çırağı kurtarmak için yardıma koştu" (116 ve 118. denemeler): taşlar dizilmiyor, sürü ağıla girmiyor, işi yapan kahraman kurtarılan oluyor. Konu kurtarmayı anlatıyorsa sorulmaz.
const YARDIMA_GELEN = K.u`(?<!\p{L})(?:iki|üç)\s+(?:\p{L}+\s+){0,2}?\p{L}+\s+(?:(?:yardım|imdad)ına\s+koş|koşup\s+gel|gelir|gelip|katıl)|birlikte\s+(?:bitir|tamamla)`;
const KURTARMA_KONUSU = K.u`(?<!\p{L})(?:kurtar|koru(?!cu)|mahsur|boğul|sürüklen|donmak|kaybol)`;
const KAHRAMANI_KORUR = K.u`(?<!\p{L})değil,?\s+(?:\p{L}+\s+){1,4}?(?:koru|kurtar)\p{L}*\s+için`, GELENLER = K.u`(?<!\p{L})(?:komşu|köylü|arkadaş|usta|kardeş|iki\s)`;
export const yarimKalanIs = (konu, sozler) => {
  const k = String(konu || "").toLocaleLowerCase("tr");
  if (!YARDIMA_GELEN.test(k) || KURTARMA_KONUSU.test(k)) return "";
  const x = (sozler || []).find((y) => { const z = String(y || "").toLocaleLowerCase("tr"), m = z.match(KAHRAMANI_KORUR); return m && GELENLER.test(z.slice(0, m.index)); });
  return x ? String(x).trim() : "";
};
// "Dönen kayığa yol gösterir" konusunun finali "Aslında kayık boştu" (107. deneme): boş kayık ateşi göremez, kahramanın bütün işi de boşa çıkar. Kurtarılan, yol gösterilen taşıtta biri vardır.
const TASIT = "(?:kayı[ğk]|sandal(?!ye)|tekne|gemi|araba|kamyon|otobüs|vagon|uça[ğk]|kıza[ğk])", YOL_GOSTERIR = K.u`(?<!\p{L})(?:kurtar|yol\s+göster|durdur|yetiş|ulaş|uyar|işaret)\p{L}*`;
const BOS_TASIT = tembel(() => new RegExp(`(?<!\\p{L})(?:bom)?boş\\s+${TASIT}|(?<!\\p{L})${TASIT}\\p{L}*\\s+(?:aslında\\s+|zaten\\s+|meğer\\s+)?(?:bom)?boş(?:tu|muş|\\s+çık)`, "u"));
// Yalnız finale ve son söze sorulur: "yaşlı balıkçı boş sandalıyla dalgalara meydan okudu" açılışında balıkçı sandalın içindedir.
// "Herkes dururken o, boş bir bebek arabasının peşine düştü!" (31 Aralık, 206. deneme): final "içinde yalnız oyuncak vardı" iken içi baştan söylenmiş, sürpriz ilk cümlede
// bitmişti. Finalde açılan kabın "boş" sıfatı son sahneden önce düşer. Konu söylüyorsa ya da izleyicinin yanılgısı zaten "boş sanmak" ise kalır.
const KAPLAR = "(?:kutu|sandı[kğ]|çanta|bavul|valiz|sepet|kafes|zarf|torba|çuval|kavanoz|şişe|araba|puset|beşi[kğ]|kasa|çekmece|dolap|dolab|paket|heybe|cüzdan)";
const BOS_KAP = tembel(() => new RegExp(`(?<!\\p{L})(bom)?boş\\s+(?=(?:bir\\s+)?(?:\\p{L}+\\s+)?${KAPLAR}(?!\\p{L}*c[ıiuü](?!\\p{L})))`, "giu")), ACILAN_IC = K.u`(?<!\p{L})(?:içi(?:nde|nden|ndeki)?|(?:bom)?boş(?:tu|muş)?)(?!\p{L})`;
export const iciSonraAcilir = (p, konu) => {
  if (!Array.isArray(p?.sahneler) || p.sahneler.length < 2) return p;
  const k = (x) => String(x || "").toLocaleLowerCase("tr"), final = k(p.kurgu?.final), kap = final.match(new RegExp(`(?<!\\p{L})${KAPLAR}`, "gu"));
  if (!kap || !ACILAN_IC.test(final) || /(?<!\p{L})(?:bom)?boş(?!alt)/u.test(`${k(konu)} ${k(p.kurgu?.yanilgi)}`)) return p;
  const ad = (x) => kap.some((y) => x.includes(y.slice(0, 4)));
  const sil = (x) => (typeof x !== "string" ? x : x.replace(BOS_KAP, (m, _b, i) => (ad(k(x.slice(i + m.length, i + m.length + 40))) ? (i === 0 || /[.!?]\s*$/u.test(x.slice(0, i)) ? "\u0001" : "") : m)).replace(/\u0001(\p{L})/gu, (_, h) => h.toLocaleUpperCase("tr")));
  const son = p.sahneler.length - 1, liste = (d) => (Array.isArray(d) ? d.map(sil) : d);
  return { ...p, baslik: sil(p.baslik), kapak: sil(p.kapak), aciklama: sil(p.aciklama), ...(p.baslik_adaylari ? { baslik_adaylari: liste(p.baslik_adaylari) } : {}), ...(p.acilis_adaylari ? { acilis_adaylari: liste(p.acilis_adaylari) } : {}),
    sahneler: p.sahneler.map((x, i) => (i === son || !x || typeof x !== "object" ? x : { ...x, olay: sil(x.olay), seslendirme: sil(x.seslendirme) })) };
};
// "Herkes kaçarken ajan, gümüş zinciriyle yere doğru süzülüyordu!" (313. deneme, üç yüz hikâyenin on dokuzunda): karede kahramandan başka kimse yoktu, açılış sözü hep aynıydı.
// Hiçbir olayda görünmeyen kalabalık anılmaz; söz kahramanın kendi işiyle başlar. Gece uyuyanlar zaten görünmez, onlar kalır.
const HERKES_KACAR = K.u`^Herkes\s+(?:\p{L}+\s+){0,3}?(?:kaç(?:ar|ış[ıi]r|ıyor)ken|koşuşurken|terk\s+ederken|dur(?:ur|muş)ken|izlerken|seyrederken|bakarken)\s*,?\s+(?=\p{L})`, ORADA_INSANLAR = K.u`(?<!\p{L})(?:herkes|insanlar|kalabal[ıi]|halk(?!a)|köylü|komşu|yolcu|işçiler|askerler|çocuklar|adamlar|kadınlar|gençler|seyirci|izleyici|müşteri|arkadaş|kaçış|mahalleli|ordu|kaç(?:ar|ıyor)lar|\p{L}+\s+ve\s+(?:\p{L}+\s+){1,4}?kaç(?:ar|ıyor)(?!ken))`;
export const gorunmeyenKacan = (p, konu = "") => {
  const k = (x) => String(x || "").toLocaleLowerCase("tr");
  if (!Array.isArray(p?.sahneler) || ORADA_INSANLAR.test(`${k(konu)} ${p.sahneler.map((x) => k(x?.olay)).join(" ")}`)) return p;
  const kim = String(p.kurgu?.kahraman || "").trim(), adi = kim && !/[,(]|\s(?:ve|ile)\s/u.test(kim) && kim.split(/\s+/).length < 5 ? kim : "";
  const duz = (t) => {
    if (typeof t !== "string" || !HERKES_KACAR.test(t.trim())) return t;
    let y = t.trim().replace(HERKES_KACAR, "");
    if (/^o,?\s/iu.test(y)) { if (!adi) return t; y = y.replace(/^o,?\s+/iu, `${adi} `); }
    y = y.replace(/^(\p{L}+(?:\s+\p{L}+){0,2}),\s+/u, "$1 ");
    return y.split(/\s+/).length < 4 ? t : y[0].toLocaleUpperCase("tr") + y.slice(1);
  };
  return { ...p, ...(Array.isArray(p.acilis_adaylari) ? { acilis_adaylari: p.acilis_adaylari.map(duz) } : {}), sahneler: p.sahneler.map((x) => (typeof x?.seslendirme === "string" ? { ...x, seslendirme: duz(x.seslendirme) } : x)) };
};
// "Bebek arabası yokuştan kayıyor" (31 Aralık, 206. deneme): canını tehlikeye atan koşucu örtüyü açar, içinden yalnız oyuncak ayı çıkar. Orada da iş boşa gitmiştir; bebek güvendedir.
const BEBEK_TASIYAN = K.u`(?<!\p{L})(?:bebek\s+araba|puset|beşi[ğk])`, OYUNCAK_KONU = K.u`(?<!\p{L})(?:oyunca[ğk]|bez\s+bebek|peluş|(?:bom)?boş(?!alt))`;
const YALNIZ_OYUNCAK = K.u`(?<!\p{L})(?:sadece|yalnız(?:ca)?|tek|meğer|aslında)(?!\p{L})[^.!?]{0,60}?(?<!\p{L})(?:oyunca[ğk]|bez\s+bebek|peluş|(?:bom)?boştu|boşmuş)`;
export const bosCikan = (konu, sozler) => {
  const k = String(konu || "").toLocaleLowerCase("tr");
  if (BEBEK_TASIYAN.test(k)) return OYUNCAK_KONU.test(k) ? "" : (sozler || []).map((x) => String(x || "").trim()).find((x) => { const z = x.toLocaleLowerCase("tr"); return YALNIZ_OYUNCAK.test(z) && !/(?<!\p{L})(?:bebe[ğk]in|bebe[ğk]i)(?!\p{L})/u.test(z); }) || "";
  if (/(?<!\p{L})(?:bom)?boş(?!alt)/u.test(k) || !YOL_GOSTERIR.test(k) || !new RegExp(`(?<!\\p{L})${TASIT}`, "u").test(k)) return "";
  return (sozler || []).map((x) => String(x || "").trim()).find((x) => BOS_TASIT.test(x.toLocaleLowerCase("tr"))) || "";
};
// "Usta neden kılıcını yere düşen çırağa uzatıyor?" sorusuna "Çünkü usta kılıcı yere düşen çırağa uzatıyordu" (352. deneme): son söz nedeni söylemez, soruyu yineler.
const SORU_DOLGUSU = K.u`^(?:neden|niye|niçin|çünkü|aslında|meğer|sadece|yalnız(?:ca)?|tek|onu[n]?|ona|bir|için|gibi|kadar|kendi|hâlâ|hala|daha|çok|bile|değil|işte)$`;
export const soruyuYineleyen = (kurgu, son) => {
  const kok = (x) => new Set((String(x || "").slice(0, 300).toLocaleLowerCase("tr").match(/\p{L}{3,}/gu) || []).filter((k) => !SORU_DOLGUSU.test(k)).map((k) => k.slice(0, 4)));
  if (!/(?<!\p{L})(?:neden|niye|niçin)(?!\p{L})/iu.test(String(kurgu?.soru || ""))) return "";
  const sorulan = kok(kurgu.soru), yineler = (x) => { const k = kok(x); return k.size > 1 && [...k].every((y) => sorulan.has(y)); };
  return yineler(kurgu.final) && yineler(son) ? String(son).trim() : "";
};
/** "Bu küçük hortum annesini çamurdan çıkarabilir mi?" sorusuna "Çünkü annesi çamurda mahsur kalmıştı" (354; 224, 243, 326 ve 328. denemeler): "çünkü" ancak "neden" sorusuna cevaptır. Kurgunun kendi neden sorusu o boş sorunun yerine geçer. */
export const nedeniSorulan = (p) => {
  const soru = typeof p?.kurgu?.soru === "string" ? p.kurgu.soru.trim() : "", s = Array.isArray(p?.sahneler) ? p.sahneler : [], k = s.length - 2, NEDEN = /(?<!\p{L})(?:neden|niye|niçin|nasıl|sebe[pb]\p{L}*|ne\s+için)(?!\p{L})/iu;
  const cunku = (x) => typeof x === "string" && /^["“\s]*[Çç]ünkü(?!\p{L})/u.test(x), sozu = (i) => String(s[i]?.seslendirme || "").slice(0, 400);
  if (k < 0 || !cunku(s.at(-1)?.seslendirme) || !cunku(p.kurgu?.final) || !/(?<!\p{L})(?:neden|niye|niçin)(?!\p{L})/iu.test(soru) || /[.!?].*\p{L}/u.test(soru) || soru.split(/\s+/).length > 12 || s.slice(0, -1).some((_, i) => NEDEN.test(sozu(i)))) return p;
  const parca = sozu(k).match(/[^.!?…]+[.!?…]*\s*/gu) || [], j = parca.findLastIndex((x) => /\?/.test(x) || /(?<!\p{L})m[ıiuü](?:y[dm]\p{L}*)?\s*!/u.test(x));
  if (j < 0) return p;
  const yeni = [...parca.slice(0, j).map((x) => x.trim()), `${soru.replace(/[.!?…\s]+$/, "")}?`, ...parca.slice(j + 1).map((x) => x.trim())].filter(Boolean).join(" ");
  return { ...p, sahneler: s.map((x, i) => (i === k ? { ...x, seslendirme: yeni } : x)) };
};
/** "iki adam dövüşüyor" konusunda "ikinci adam aslında bir eğitim robotuydu" (160. deneme): konunun kişisi eşya çıkarsa film konuyu anlatmamış olur. Konu o eşyadan söz ediyorsa dokunulmaz. */
const ESYA_KISI = "(?:robot|android|kukla|manken|heykel|hologram|korkulu[kğ]|maket)", KISI_ADI = "(?:adam|kadın|çocu[kğ]|kız(?!ıl|gın|ar|ak)|oğlan|dövüşçü|rakip|rakib|usta|asker|palyaço|anne|baba|dede|nine|dost|arkadaş|kardeş|karşısındaki)";
const ESYA_CIKAN = tembel(() => new RegExp(`(?<!\\p{L})${KISI_ADI}(?:ı|i|u|ü|sı|si|m|ım|im|um|lar|ler)?\\s+(?:(?!${KISI_ADI}|bir\\s+${ESYA_KISI})\\p{L}+,?\\s+){0,4}(?:bir\\s+)?(?:\\p{L}+\\s+)?${ESYA_KISI}(?:[ıiuü]|s[ıiuü])?(?:yd[ıi]|yd[uü]|ym[ıiuü]ş|[dt][ıiuü]|m[ıiuü]ş|d[ıiuü]r)?[.!…]*$`, "u"));
export const esyaCikanKisi = (konu, sozler) => {
  const k = String(konu || "").toLocaleLowerCase("tr");
  if (!new RegExp(`(?<!\\p{L})${KISI_ADI}`, "u").test(k) || new RegExp(`(?<!\\p{L})${ESYA_KISI}`, "u").test(k)) return "";
  return (sozler || []).map((x) => String(x || "").trim().slice(0, 300)).find((x) => ESYA_CIKAN.test(x.toLocaleLowerCase("tr"))) || "";
};
/** "Örümceğin bardağın içinde hareket etmesiyle nefesini tutar" sahnesinden sonra "Meğer korktuğu şey sadece plastik bir oyuncakmış!" (277. deneme): kıpırdayan canlı sonda oyuncak çıkarsa izleyici kandırıldığını düşünür.
 *  Hiç kıpırdamadan duran sahte örümceğe korkan kişi, oyuncağı baştan bilinen film ve "köpeğin oyuncağıydı" kalır. */
const OYUNCAK_OLAN = "örümce[kğ]|böce[kğ]|fare|yılan|kertenkele|kurbağa|akrep|arı|sine[kğ]|kelebe[kğ]|kedi|köpe[kğ]|kuş|güvercin|karga|tavşan|sincap|kirpi|tilki|kurt|ayı|kaplumbağa|timsah|aslan|kaplan|balı[kğ]|yenge[cç]|papağan|baykuş|yarasa", OYUNCAK_SOZU = K.u`(?<!\p{L})(?:oyunca[kğ]|plastik|peluş|kauçuk|kurmalı|lastik\s+(?:örümcek|yılan|fare)|biblo|maket)`;
const OYUNCAK_CIKAR = tembel(() => new RegExp(`(?<!\\p{L})(?:plastik|oyuncak|peluş|kauçuk|kurmalı|lastik)\\s+(?:bir\\s+)?(?:\\p{L}+\\s+)?(${OYUNCAK_OLAN})|(?<!\\p{L})(?:oyuncak|biblo|maket|figür|peluş)(?:mış|muş|müş|ymuş|ymış|tı|ydu|dü|tır|dür)(?!\\p{L})|(?<!\\p{L})(?:oyuncak|biblo|maket)\\s+(?:çık|olduğu)`, "u"));
const OYUNCAK_KIPIRDAR = tembel(() => new RegExp(`(?<!\\p{L})(${OYUNCAK_OLAN})(?:[yn]?[ıiuü]n|l[ae]r(?:[ıi]n)?)?\\s+(?!(?:peşin|ardın|arkasın|yanın|önün|üzerin|üstün|altın|etrafın|sesin|sahib)\\p{L}*\\s)[^.!?]{0,60}?(?<!\\p{L})(?:hareket\\s+et|kıpırda|kımılda|yürü(?:r|yor|yüp|mes|düğ)|koş(?:ar|uyor|tu|up|mas)|kaç(?:ar|ıyor|tı|ıp|may|mas)|zıpla|sıçra|uç(?:ar|uyor|tu|up|mas)|tırman|sürün|havla|miyavla|ısır|nefes\\s+al|gözünü\\s+kırp|başını\\s+(?:çevir|kaldır))(?!m(?:[ae]d[ae]n|[ae]z|[ıiuü]yor|[ae]y[ae]n))`, "u"));
/** Önceki sahnede kıpırdayan hayvanı sonda oyuncak çıkaran söz; yoksa "". */
export const oyuncakCikan = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [], once = s.slice(0, -1).map((x) => kucuk(x?.olay)), son = s.at(-1);
  if (OYUNCAK_SOZU.test(`${kucuk(konu)} ${once.join(" ")}`) || !once.some((x) => OYUNCAK_KIPIRDAR.test(x))) return "";
  const gezen = once.map((x) => x.match(OYUNCAK_KIPIRDAR)?.[1]).filter(Boolean).map((x) => x.slice(0, 3)); // kediye uzatılan oyuncak fare, kıpırdayan kedi değildir
  return [son?.olay, son?.seslendirme, kurgu?.final].map((x) => String(x || "").trim().slice(0, 300)).find((x) => { const m = kucuk(x).match(OYUNCAK_CIKAR); return m && (!m[1] || gezen.includes(m[1].slice(0, 3))); }) || "";
};
// "Adam, elindeki mavi topu göğsüne bastırarak koşuyor" diye başlayan filmde söz "bu ıslak topu neden bu kadar hırsla arıyordu?" dedi (282. deneme): aradığı köpektir, top ilk sahneden beri elindedir.
const BIRINCIDE_ELDE = K.u`(?<!\p{L})(?:elindeki|elinde\s+tuttuğu|avucundaki|kucağındaki)\s+((?:\p{L}+\s+){1,4})`, ESYA_GIDER = "(?:kaybo|kaybe|düş|çal(?!ış)|uçur|uçup|kapt|kaçır|savrul|fırla|at(?:ar|ıyor|tı)(?!\\p{L}))";
// "Oğlunun kaybettiği oyuncağı geri almak için oradaydı" (297. deneme): oyuncak araba ilk sahneden beri göğsündedir.
const GERI_ALMAK = "(?:geri\\s+al|bul)ma[kğy]\\p{L}*\\s+(?:için\\s+(?:orada|bekl|gel|koş|gid|yola|uğraş|çabal)|ist(?:iyor|er))";
const belirtilen = (sozler) => { const w = sozler.trim().split(/\s+/), ek = (x) => /[ıiuü]$/.test(x) && x.length > 3, ilk = w.findIndex((x) => ek(x) && !/^(?:mavi|kırmızı|sarı|eski|yeni|deri|turuncu|kahverengi|tahtadan|ikinci|kendi|aynı|\p{L}{2,}[lt][ıiuü])$/u.test(x)), i = ilk < 0 ? w.findLastIndex(ek) : ilk; return i < 0 ? "" : w[i].replace(/(?<=[aeıioöuü])[yns][ıiuü]$|[ıiuü]$/, ""); };
/** İlk sahneden beri elinde olan eşyayı aradığını söyleyen söz; yoksa "". */
export const elindekiniArayan = (sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [], esya = kucuk(s[0]?.olay).match(BIRINCIDE_ELDE)?.[1] || "", tek = belirtilen(esya);
  if (tek.length < 3) return "";
  const ad = /oyunca[kğ]/.test(esya) && !/^oyunca/.test(tek) ? `(?:${tek}|oyunca[kğ])` : tek;
  const ara = new RegExp(`(?<!\\p{L})${ad}\\p{L}{0,3}[ıiuü][\\s,]+(?:\\p{L}+[\\s,]+){0,2}?${GERI_ALMAK}|(?<!\\p{L})${ad}\\p{L}{0,3}[ıiuü][\\s,]+(?:(?!\\p{L}{3,}[ıiuü](?!\\p{L}))\\p{L}+[\\s,]+){0,8}?ar(?:ıyor|ar(?!\\p{L})|adı(?!\\p{L}|ğ)|amaya|amak|ayan)`, "u"), gider = new RegExp(`(?<!\\p{L})${ad}[^.!?]{0,60}?(?<!\\p{L})${ESYA_GIDER}`, "u");
  const k = s.findIndex((x) => ara.test(kucuk(x?.seslendirme)));
  return k < 0 || s.slice(0, k + 1).some((x) => gider.test(kucuk(x?.olay))) ? "" : String(s[k].seslendirme);
};
// Aynı film: top baştan beri adamın elindeydi, son karede yerdeydi ve köpek onu kokladı; söz "Köpek o eski mavi topu getirmişti!" dedi. Getirilen şey getirenin ağzında, elinde, sırtında görünür.
const GETIRDI = K.u`(?<!\p{L})(\p{L}{3,})\s+(?:geri\s+|ona\s+|sahibine\s+)?getir(?:mişti|miş|di|iyordu)(?!\p{L})`, GETIREN_IS = K.u`(?<!\p{L})(?:getir|ağzı|diş(?:iyle|leri|inin)|gaga|pençe|taşı(?!t)|uzat|sürükle|sırtında|iter|itiyor|önüne\s+(?:koy|bırak))`;
/** Kahramanın zaten elinde ya da yerde duran eşyasını başkasının getirdiğini söyleyen son söz; yoksa "". */
export const getirilmeyen = (kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [], olaylar = s.map((x) => kucuk(x?.olay));
  if (s.length < 2 || olaylar.slice(1).some((x) => GETIREN_IS.test(x))) return "";
  return [s.at(-1)?.seslendirme, kurgu?.final].map((x) => String(x || "")).find((x) => {
    const m = kucuk(x).match(GETIRDI), ad = m && /[ıiuü]$/.test(m[1]) ? m[1].replace(/(?<=[aeıioöuü])[yns][ıiuü]$|[ıiuü]$/, "") : "";
    return ad.length > 2 && olaylar.slice(0, -1).some((o) => new RegExp(`(?<!\\p{L})(?:elindeki|elinde\\s+tuttuğu|avucundaki|kucağındaki)\\s+(?:\\p{L}+\\s+){0,2}?${ad}`, "u").test(o));
  }) || "";
};
/** "Birinci adam sanki ...": seslendirilen sözde kişi numarayla anılmaz. "İkinci çocuğu", "birinci oldu" başka sözlerdir. */
export const KISI_NO = 'numarayla anılan kişi ("birinci adam" değil işiyle ya da huyuyla: "yaşlı demirci", "genç boksör")';
export const numaraliKisi = (soz) => /(?<!\p{L})(?:birinci|ikinci|üçüncü|diğer\s+bir)\s+(?:adam|kadın|kişi|karakter|dövüşçü|kahraman)(?!\p{L}*\s+olarak)/u.test(String(soz || "").toLocaleLowerCase("tr"));
/** "Bu ritim, sessiz kalan bir kalbin tek çaresiydi!" (140. deneme): seyirci ne olduğunu göremez, söz ekrandakini anlatmaz. Konusu kalp, doktor ya da müzik olan sözde kalbin sesi gerçektir. */
export const KALP_SOZU = 'kalbe, ruha yüklenen soyut söz ("sessiz bir kalbin tek çaresiydi" değil "çocuk yıllardır tek söz söylememişti")';
const KALPLI = K.u`(?<!\p{L})(?:(?:kalbi?n(?:in|ın)?|kalplerin|ruhun(?:un)?|yüreğin(?:in)?)\s+(?:(?:tek|son|en\s+büyük|gizli|derin)\s+)?(?:çare|ses[ii]|ilac|umud|anahtar|ışığ|şarkı|fısıltı|dil[ii]y)\p{L}*|hayalleri\p{L}*\s+(?:de\s+)?(?:\p{L}+\s+)?(?:gömül|yıkıl|sön|boğul)\p{L}*|bir\s+umut\s+ol\p{L}*)`;
export const kalpSozu = (soz, konu = "") => KALPLI.test(String(soz || "").toLocaleLowerCase("tr")) && !/(?<!\p{L})(?:kalp|kalb|doktor|hekim|hemşire|stetoskop|ameliyat|ruh|hayalet)/u.test(String(konu).toLocaleLowerCase("tr"));
// "O kalın ip, çatlakta mahsur kalan minik bir yengeç içindi" (134. deneme): kadın o çatlağa tokmakla ip çakıyordu, yengeç ezilirdi; suda yaşayan hayvan sızan sudan da kurtarılmaz.
const TIKAR = K.u`(?<!\p{L})(?:çatla|deli[kğ]|yarı[kğ]|gedi[kğ])\p{L}*\s(?:.*\s)?(?:tıka|sıkıştır|kapat|doldur|yama|çak|sıva)`;
const CANLI_TR = "(?:yenge[cç]|balı[kğ](?!çı|\\s+ağ|\\s*hane|çıl)|deniz\\s?at|ahtapot|kurbağa|kaplumbağa|kedi|köpe[kğ]|yavru|kuş|serçe|böce[kğ]|fare|sincap|kirpi|canlı)", SUDA_YASAR = "(?:yenge[cç]|balı[kğ](?!çı|\\s+ağ|\\s*hane|çıl)|deniz\\s?at|deniz\\s?yıldız|ahtapot|kurbağa|kaplumbağa|karides|midye|istiridye)";
const CATLAKTAKI = tembel(() => new RegExp(`(?<!\\p{L})(?:çatla|deli|yarı|gedi)[kğ]?\\p{L}*\\s+(?:\\p{L}+\\s+){0,4}?${CANLI_TR}`, "u")), SUDAN_KORUNAN = tembel(() => new RegExp(`(?<!\\p{L})${SUDA_YASAR}\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?(?:için|kurtar|koru|kurtul|güven)|(?:mahsur|can\\s+çekiş|boğul|saklan)\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?${SUDA_YASAR}`, "u"));
/** Kapatılan çatlağın içine ya da sudan korunacak diye suda yaşayan hayvan koyan söz; yoksa "". Konuda hayvan varsa bakılmaz. */
export const catlaktakiCanli = (konu, sozler) => {
  const k = String(konu || "").toLocaleLowerCase("tr");
  if (!TIKAR.test(k) || new RegExp(`(?<!\\p{L})${CANLI_TR}`, "u").test(k)) return "";
  return (sozler || []).map((x) => String(x || "").trim()).find((x) => { const y = x.toLocaleLowerCase("tr"); return CATLAKTAKI.test(y) || SUDAN_KORUNAN.test(y); }) || "";
};
// "Kadın ağın içindeki küçük deniz kaplumbağasını dalgaların arasından güvenle kıyıya çeker" (141. deneme): denizde yaşayan hayvan dalgadan kurtarılıp karaya alınmaz, denize geri bırakılır.
const KIYIYA_ALIR = K.u`(?<!\p{L})(?:kıyıya|karaya|kumsala|sahile|kumlara)\s+(?:\p{L}+\s+){0,2}?(?:çek|çıkar|taşı|getir|ulaştır|al(?:ır|ıyor|ıp|dı))`, DENIZDEN = K.u`(?<!\p{L})(?:dalga|deniz(?!\s+(?:kaplum|at|yıld))|sular?(?:dan|ın)|fırtına)\p{L}*`;
// Balığı ağıyla, oltasıyla kıyıya çeken balıkçı onu kurtarmıyordur, işini yapıyordur (denetimin ters örneği).
const BALIKCILIK = K.u`(?<!\p{L})(?:balıkçı|olta|misina|zıpkın|(?:balık|balığı)\s+(?:tut|avla|yakala)|ağ(?:ı(?:nı|yla)?|la|ları\p{L}*)?(?!\p{L}))`;
/** Suda yaşayan hayvanı sudan kurtarıp karaya alan olay; yoksa "". Hayvan konuda geçiyorsa bakılmaz. */
export const sudanKurtarilan = (konu, metinler) => {
  const suda = new RegExp(`(?<!\\p{L})${SUDA_YASAR}`, "u");
  if (suda.test(String(konu || "").toLocaleLowerCase("tr"))) return "";
  return (metinler || []).flatMap((x) => String(x || "").split(/(?<=[.!?])\s+/)).map((x) => x.trim()).find((x) => { const y = x.toLocaleLowerCase("tr"); return !(BALIKCILIK.test(`${konu} ${y}`.toLocaleLowerCase("tr")) && !suda.test(y.replace(/(?<!\p{L})balı[kğ]\p{L}*/gu, " "))) && suda.test(y) && KIYIYA_ALIR.test(y) && DENIZDEN.test(y.replace(new RegExp(suda.source, "gu"), " ")); }) || "";
};
// "O deri, torununun minik oyun evini korumak içindi" (138), "bir yetimin tek dayanağıydı" (139. deneme): film yalnız adamı ve eşyayı gösterip biter, seyirci işin kime yaradığını görmez.
const YAKIN_TR = "(?:torun|yetim|öksüz|çocu[kğ]|kardeş|oğl|kız(?=ı|çocu)|komşu(?!l)|(?:anne|baba|dede|nine|arkadaş|dost|misafir)(?=\\p{L}*(?:s?[ıiuü]n[ae]|y[ae])(?!\\p{L})|\\p{L}*\\s+için))", INSAN_TR = "(?:torun|yetim|öksüz|çocu[kğ]|kardeş|oğ[lu]|kız(?!ıl|gın|ar|ak)|kadın|adam|genç|bebe[kğ]|öğrenci|komşu|buluş|kucakla(?:ş|r)|sarıl(?:ır|ıp|arak)|küçük\\s+(?:bir\\s+)?el(?!\\p{L}))";
const GECMISTE = K.u`(?<!\p{L})(?:öl(?:en|müş|dü|ü)|rahmetli|kayb|yitir|hatıra|anı(?:sı|ydı|lar)|miras|yıllar|eskiden|çocukluğ|vasiyet|son\s+(?:hediye|söz)|bir\s+zamanlar|uzak|sefer|asker)`;
/** Son sözün yaşayan bir yakını andığı ama hiçbir olayın onu göstermediği söz; yoksa "". */
export const gorunmeyenYakin = (konu, sahneler) => {
  const l = sahneler || [], soz = String(l.at(-1)?.seslendirme || "").trim(), s = soz.toLocaleLowerCase("tr"), kim = s.match(new RegExp(`(?<!\\p{L})${YAKIN_TR}`, "u"))?.[0];
  const olay = l.map((x) => String(x?.olay || "")).join(" ").toLocaleLowerCase("tr"), son = String(l.at(-1)?.olay || "").toLocaleLowerCase("tr");
  if (l.length < 2 || !kim || GECMISTE.test(s) || new RegExp(`(?<!\\p{L})${kim.slice(0, 4)}`, "u").test(olay)) return "";
  const kahraman = l.slice(0, -1).map((x) => String(x?.olay || "").toLocaleLowerCase("tr")).join(" "), oteki = son.match(new RegExp(`(?<!\\p{L})${INSAN_TR}`, "gu")) || [];
  return oteki.some((x) => !kahraman.includes(x)) ? "" : soz;
};
// "Kapının ardındaki ses, aslında kaybolan dostunu şimdi çağırıyordu." (1 Ocak 15:00 videosu): ses filmde hiç duyulmamıştı, kaybolan bir dosttan kimse söz etmemişti; izleyici son sözü anlamıyordu.
// "Kayıp oğlu geri dönmüştü!" sürprizi kalır: o kişi karededir. Dönen yalnız çağrılan, aranan ya da beklenen ama hiç görünmeyen kişidir.
const KAYIP_KISI = K.u`(?<!\p{L})(?:kaybolan|kayıp|yitik)\s+(?:\p{L}+\s+)?(?:dost|arkadaş|kardeş|oğl|kız|eş(?=i)|karıs|kocas|baba|anne|dede|nine|torun|köpe[kğ]|kedi|sevgili|yavru|ikiz)(?=\p{L}*\s+(?:\p{L}+\s+){0,3}?(?:çağır|ar(?:ıyor|adı|amış|ar)|bekl|özl|düşün|sesle))`, KAYIPTAN_SOZ = K.u`(?<!\p{L})(?:kayb|kayıp|yitir|yitik|özle|ara(?:yan|ıyor|r(?!\p{L}))|arıyor)`;
const SES_SOZU = K.u`(?<!\p{L})ses(?:i|in|ler|leri|lerin|inin)?(?!\p{L})`, DUYULAN_SES = K.u`(?<!\p{L})(?:ses|çığlık|havla|bağır|fısıl|şarkı|melodi|müzik|tıkırtı|uğultu|çal(?:ar|ıyor|ış|an)|gürültü|miyav|kişne|inilti|inle|ağla|çan|zil|çınla|gıcır|çatır|konuş|radyo|telefon|yankı|öt(?:er|üyor|en)|ulu(?:r|yor|ma)|kükre|vızıl|tık|nota|teli?(?!\p{L})|kaset|plak|hoparlör|mikrofon|motor|siren|korna|alkış|rüzg[aâ]r|fırtına|keman|bağlama|saz|piyano|flüt|kaval|gitar|davul|dinle|kulak|nefes|gök\s+gürle|patla|şelale|dalga)`;
// "Bir yabancı kurdeleyi çözer ve ilk zarfı okur" (288. deneme, "mektubunu hiç göndermeyen aşık"): filmin son karesinde kim olduğu hiç söylenmeyen biri belirir, seyirci "bu kim" diye kalır.
const YABANCI_GELEN = K.u`^(?:bir|(?:genç|yaşlı|gizemli|orta\s+yaşlı)\s+bir)\s+(yabancı|adam|kadın|kişi|ziyaretçi|yolcu|el(?!\s+(?:fener|araba|iş|yaz|bomba|çanta)))(?!\p{L})`, KIM_OLDUGU = K.u`(?<!\p{L})(?:oğl|kız(?:ı|ıy|ım)|torun|kardeş|anne|anası|baba|dede|nine|eş(?:i|iy)|karısı|kocası|arkadaş|dost|komşu|usta|çıra[kğ]|öğrenci|öğretmen|sevdiği|sevgili|sahib|aynı|o\s+(?:adam|kadın|çocuk)|asker|hemşire|doktor|kaptan)\p{L}*`;
export const yabanciSon = (konu, kurgu, sahneler) => {
  const o = (sahneler || []).map((x) => String(x?.olay || "").toLocaleLowerCase("tr")), son = o.at(-1) || "", kim = son.match(YABANCI_GELEN)?.[1];
  if (!kim || o.length < 2) return "";
  const once = `${konu} ${kurgu?.kahraman || ""} ${o.slice(0, -1).join(" ")}`.toLocaleLowerCase("tr"), soz = String(sahneler.at(-1).seslendirme || "").toLocaleLowerCase("tr");
  return new RegExp(`(?<!\\p{L})${kim}`, "u").test(once) || KIM_OLDUGU.test(son) || (KIM_OLDUGU.test(soz) && !/(?<!\p{L})sevdiği\s+(?:kadın|adam|kız|erkek)[ıi]n/u.test(soz)) ? "" : son;
};
// "Ormanda kaybolan küçük goblin evine dönmeye çalışıyo" (290. deneme): son olayda goblin "ormanın derinliklerindeki küçük bir ışığa" koşuyordu, eve varıp varmadığı hiç görünmüyordu. Konunun istediği varış filmin son karesidir.
const VARMAK_ISTER = K.u`(?<!\p{L})(evine|eve|yuvasına|köyüne|ülkesine|gezegenine|ailesine|annesine|babasına|sürüsüne|sahibine|memleketine|yavrusuna|kızına|oğluna)\s+(?:(?:geri|tekrar|yeniden|sağ\s+salim)\s+)?(?:(?:dön|ulaş|var|kavuş|yetiş)m[ae](?:y[ae]\s+(?:çalış|uğraş)|k\s+(?:ist|için|üzere))|(?:dönüş|giden)\s+yolu)\p{L}*`;
const EVE_VARAN = K.u`(?<!\p{L})(?:ev(?:i|e|d|l|in)|yuva|kulübe|kapı|pencere|baca|ocağ|ocak|eşi[kğ]|çatı|köy|kovu[kğ]|mağara|ülke|gezegen|aile|anne|baba|sürü|sahib|kardeş|yavru|kız(?:ı|ın)|oğl|kuca[kğ]|sarıl|karşıla|memleket|beşi[kğ]|yata[kğ]|tarla|çit|avlu|bahçe|paspas|soba|şömine|koltu[kğ]|minder|gemi(?:si|n|ye))`;
export const varisYok = (konu, sahneler) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), m = k.match(VARMAK_ISTER), son = (sahneler || []).at(-1);
  if (!m || !son || (sahneler || []).length < 2 || /(?<!\p{L})(?:ama|fakat|asla|hiç|artık|yerine)(?!\p{L})/u.test(k)) return "";
  return EVE_VARAN.test(String(son.olay || "").toLocaleLowerCase("tr")) ? "" : m[0];
};
// Kahraman "genç bir saat tamircisi", ikinci olay "Yaşlı adam ... titreyen elleriyle inceler" (288. deneme): yüzü her karede aynı çizilen kahraman filmin ortasında yaşlanamaz, seyirci onu başka biri sanır.
const YASLI_OLAN = K.u`^(?:artık\s+)?(?:yaşlı|yaşlanmış|ihtiyar)\s+(adam|kadın|kahraman|usta|tamirci|[\p{L}]+(?:c[ıiuü]|ç[ıiuü]))(?!\p{L})`, YAS_KONUSU = K.u`(?<!\p{L})(?:yaşlan|yaşlı|ihtiyar|ömür|ömr|yıl\s+sonra|yıllar|hayatı|büyü(?:y|d|m)|çocukluğu|zaman)\p{L}*`;
export const yaslananKahraman = (konu, kurgu, sahneler) => {
  const k = String(kurgu?.kahraman || "").toLocaleLowerCase("tr"), o = (sahneler || []).map((x) => String(x?.olay || "").toLocaleLowerCase("tr"));
  if (!/(?<!\p{L})(?:genç|delikanlı|yirmi|otuz)\p{L}*/u.test(k) || /(?<!\p{L})(?:yaşlı|ihtiyar|dede|nine|ve|ile)(?!\p{L})/u.test(k) || YAS_KONUSU.test(String(konu || "").toLocaleLowerCase("tr"))) return "";
  return o.find((x, i) => i && YASLI_OLAN.test(x) && !/(?<!\p{L})genç/u.test(x) && !o.slice(0, i).some((y) => /(?<!\p{L})(?:yaşlı|ihtiyar)/u.test(y))) || "";
};
// "Uçan kız bunu kimseye söylemez" (287. deneme): film fırtınada serçe kurtarıyordu, sır ne sözde ne olayda geçti; konunun yarısı kayboldu.
const SIR_KONUSU = K.u`(?<!\p{L})(?:kimseye\s+(?:söyle|anlat|de|açıkla|çaktır)(?:me|mi|mü|m[ıu])\p{L}*)`, SIR_SOZU = K.u`(?<!\p{L})(?:kimse|hiç\s*kimse|sır(?!t|a|ı(?!n?(?:ı|ı?m|dı))|ma)|gizl|sakl|habersiz|sus(?:ar|tu|uyor|kun|mak|up)|sessizce|fısılda|görünme|görülme|söyleme|anlatma|bilm|fark\s+et|parma\p{L}*\s+(?:\p{L}+\s+)?duda)\p{L}*`;
export const sirGecmeyen = (konu, sahneler) => {
  const s = String(konu || "").toLocaleLowerCase("tr").match(SIR_KONUSU)?.[0], m = (sahneler || []).map((x) => `${x?.olay || ""} ${x?.seslendirme || ""}`).join(" ").toLocaleLowerCase("tr");
  return s && m.trim() && !SIR_SOZU.test(m) ? s : "";
};
// "Çocuk eğilip kovadaki suyu dipteki titreyen yavru köpeğin üstüne döker." (1 Ocak 21:00): köpeğin ne sesi ne izi vardı, ipucu "ıslak ip"ti. Sürpriz can, önceden bir iz bırakırsa sürprizdir; yoksa başka filmden gelmiş gibi durur.
const BELIREN_HAYVAN = K.u`(?<!\p{L})(?:köpe[kğ](?!b)|kedi|kuş(?=(?:lar)?(?:ı|un|u|a|la|tan)?(?!\p{L})|çuk)|tilki|keçi(?!b)|kuzu|eşe[kğ]|geyi[kğ]|ceylan|martı|serçe|baykuş|sincap|tavşan|kirpi|kaplumbağa|fok|yunus|yavru)\p{L}*`, BELIREN_COCUK = K.u`(?<!\p{L})(?:çocu[kğ]|bebe[kğ]|kız(?=(?:ı|lar|ın|a|ını|ına|ıyla|cağız\p{L}*|çe)?(?!\p{L}))|oğlan|oğl[ua]|oğul|torun|kardeş|evla[td]|ikiz)\p{L}*`;
const CANLI_IZI = K.u`(?<!\p{L})(?:ses(?:i|ler|in|e)?(?!\p{L}*siz)|ıslık|inilti|inle|miyav|havla|uluma|ağla(?:ma|yan|yış)|çığlık|fısıl|tıkırt|hışırt|tırmala|kıpır|kımılda|iz(?:i|ler|leri|ini)?(?!\p{L})|pati|tüy|gölge|nefes|titre|sığın|saklan|can(?:lı|ı|a|ın)?(?!\p{L})|yuva|tasma|emzik|beşik|oyuncak|patik|bekleyen)`;
/** Son olayda ilk kez beliren, önceden ne adı ne izi geçen hayvan ya da çocuk; yoksa "". */
export const belirenCanli = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [];
  if (s.length < 2 || !s.slice(0, -1).every((x) => String(x?.olay || "").trim())) return "";
  const once = [konu, kurgu?.kahraman, kurgu?.ipucu, ...s.slice(0, -1).flatMap((x) => [x?.olay, x?.seslendirme])].map(kucuk).join(" | "), son = kucuk(s.at(-1)?.olay);
  return CANLI_IZI.test(once) ? "" : [BELIREN_HAYVAN, BELIREN_COCUK].map((r) => (r.test(once) ? "" : son.match(r)?.[0] || "")).find(Boolean) || "";
};
// "Yuvası düşen kuş için söğüt dallarından sepet örer" (2 Ocak 09:00): yuva filmde hiç yoktu, kuş ancak onuncu saniyede belirdi; konuyu yalnız yazan bilir, seyirci neyin kurtarıldığını sondan önce görmedi.
const KIMIN_ICIN = tembel(() => new RegExp(`(?:${BELIREN_HAYVAN.source}|${BELIREN_COCUK.source})\\s+için(?!\\p{L})`, "u"));
const GORUNUR_IZ = K.u`(?<!\p{L})(?:yuva|tüy|kanat|kanad|pati|iz(?:i|ler|leri|ini)?(?!\p{L})|gölge|kafes|tasma|kulübe|beşik|patik|oyuncak|emzik|yavru|yumurta|gaga|kuyruğ|kuyruk|mama|fotoğraf|resim|resmi|ses(?:i|ini|ine)(?!\p{L}))`;
/** Konunun "... için" dediği, filmde ise ancak son olayda görünen hayvan ya da çocuk; yoksa "". */
export const gecGorunen = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [], m = kucuk(konu).match(KIMIN_ICIN)?.[0].replace(/\s+için$/, "");
  if (!m || s.length < 2 || !s.every((x) => String(x?.olay || "").trim())) return "";
  const tur = BELIREN_HAYVAN.test(m) ? BELIREN_HAYVAN : BELIREN_COCUK, once = s.slice(0, -1).map((x) => kucuk(x.olay)).join(" | ");
  return tur.test(kucuk(kurgu?.kahraman)) || tur.test(once) || GORUNUR_IZ.test(once) || !tur.test(kucuk(s.at(-1).olay)) ? "" : m;
};
// "Kadının elinde oğlunun gidiş gününden kalan eski bir mektup belirir" (238. deneme), "dedesinin eski fotoğrafı masada durur" (240), "adamın uzattığı eski fotoğraf" (278): filmin duygusunu taşıyan hatıra yalnız son sahnede vardı, seyirci nereden geldiğini görmedi.
const HATIRA = K.u`(?<!\p{L})(mekt(?:up|ub)|fotoğra[fğ]|madalyon|madalya|künye|yüzü[kğ]|kolye|bilezik|broş|günlü[kğ](?=ü)|harita|anahtar|köstekli\s+saat|patik|emzik)\p{L}*`;
const ELDE_BELIRIR = K.u`(?<!\p{L})(?:elinde|ellerinde|avucunda|kucağında|göğsünde|masada|masanın\s+üst\p{L}*|duvarda|rafta|tezgahta|tezgâhta|yanında|önünde)(?!\p{L})[^.]{0,90}?(?:belir(?!gin)|duru(?:r|yor)|görünü|parlı|parla(?:r|y))\p{L}*|(?<!\p{L})uzattığı(?!\p{L})|(?<!\p{L})(?:masada|duvarda|rafta|tezgahta|tezgâhta|elinde|avucunda)\s+(?:durur|duruyor|belirir|beliriyor|görünür|görünüyor)`;
const NEREDEN_CIKAR = K.u`(?<!\p{L})(?:içinden|cebinden|altından|arasından|arkasından|koynundan|çantasından|sandıktan|kutudan|zarftan|çekmeceden|çekmecesinden)(?!\p{L})|(?<!\p{L})(?:bulu|bulduğ|kazı|sandı[kğ]|kutu|zarf|çekmece)\p{L}*`;
/** Yalnız son olayda, elde ya da masada kendiliğinden beliren hatıra (mektup, fotoğraf, künye); yoksa "". */
export const eldeBeliren = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), kok = (x) => x.replace(/ğ/g, "k").replace(/b$/, "p").slice(0, 5), s = sahneler || [], son = kucuk(s.at(-1)?.olay), m = son.match(HATIRA);
  if (!m || s.length < 2 || !s.every((x) => String(x?.olay || "").trim()) || !ELDE_BELIRIR.test(son) || NEREDEN_CIKAR.test(son.split(/,\s/).find((x) => x.includes(m[0])) || son)) return "";
  return [konu, ...s.slice(0, -1).map((x) => x.olay)].map(kucuk).join(" | ").replace(/ğ/g, "k").replace(/mektub/g, "mektup").includes(kok(m[1])) ? "" : m[0];
};
// "Parmakları arasındaki parlayan tohumu göğsüne bastırır" olayında söz "elindeki çiçeği sıkıca tutuyordu" diyordu (351. deneme): seyirci tohum görür, çiçek duyar.
const ELDEKI = "(?<!\\p{L})(?:el(?:in|lerin)deki|avu(?:c|ç)(?:u|lar[ıi])ndaki|parmaklar[ıi]n?[ıi]?n?\\s+aras[ıi]ndaki|kucağındaki|cebindeki)\\s+((?:\\p{L}+\\s+){0,4}?\\p{L}{2,}(?:[ıiuü]n?|[yn][ıiuüae]|[ae]|yl[ae]|l[ae])?)(?=\\s|[.,!?]|$)";
const ELDEKI_AD = tembel(() => new RegExp(ELDEKI, "u")), BELIRSIZ_AD = K.u`^(?:şey|eşya|hatıra|emanet|hazine|sır|hediye|iş|güç|umut|umud|fırsat|tek|son|her|ne|bu|o|silah|alet|parça|yük|servet|nesne|cisim|cism|kanıt|ipuc|değer|kağı[dt]|çalgı|ışı[kğ]|bez|metal|tahta|taş|demir|kumaş|oyunca[kğ]|yiyece[kğ]|ilaç|ilac|yazı|resm|resim|canlı|hayvan|yavru)`;
/** Söz kahramanın elinde olayda hiç anılmayan başka bir eşya söylüyorsa o söz; yoksa "". */
export const elindekiBaska = (sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), kokler = (x) => (x.match(/\p{L}{3,}/gu) || []).map((y) => y.replace(/ğ/g, "k").slice(0, 4)), s = sahneler || [];
  return s.map((x, i) => {
    const soz = kucuk(x?.seslendirme).match(ELDEKI_AD)?.[1], olay = kucuk(x?.olay).match(ELDEKI_AD)?.[1];
    if (!soz || !olay) return "";
    const once = new Set(s.slice(0, i + 1).flatMap((y) => kokler(kucuk(y?.olay)))), ad = soz.split(/\s+/);
    return ad.some((y) => BELIRSIZ_AD.test(y)) || kokler(soz).some((y) => once.has(y)) || !/(?:[ıiuü]|[ae])$/u.test(ad.at(-1)) ? "" : String(x.seslendirme);
  }).find(Boolean) || "";
};
// "Haksız yere hapis yatan adam otuz yıl sonra serbest kalır" yazıldı, yazar istekteki örneği alıp tilki kurtaran iki avcıyı anlattı (273. deneme): konudan tek söz bile kalmamıştı.
const KONU_DURAGI = birKez(() => new Set("bir ve ile için ama çok daha gibi kadar sonra önce olan olarak ne neden nasıl nedir niye kim her hiç bu şu o da de mi mı mu mü en son ilk iki üç dört tek büyük küçük genç yaşlı eski yeni kendi video videosu film filmi hikaye hikâye hakkında üzerine ilgili yıl gün saat yere kendini onu ona onun".split(" ")));
// Yazar olayı yazmadıysa hikayeDogrula yerine sözü koyar: yalnız söze bakarak "konudan kopmuş" denmez, söz konunun adını anmayabilir.
/** Konunun altı ve daha çok sözünden hiçbiri ya da yalnız biri olaylarda, sözlerde geçmiyorsa true. Eş anlamlı söz kullanan hikâye düşmesin diye sınır alçaktır. */
export const konudanKopuk = (konu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 600).toLocaleLowerCase("tr").replace(/ğ/g, "k"), s = sahneler || [], film = ` ${s.map((x) => `${kucuk(x?.olay)} ${kucuk(x?.seslendirme)}`).join(" ")}`.replace(/[^\p{L}]+/gu, " ");
  const sozler = [...new Set((kucuk(konu).match(/\p{L}{3,}/gu) || []).filter((x) => !KONU_DURAGI().has(x)).map((x) => x.slice(0, 4)))];
  return s.length > 1 && sozler.length > 5 && s.every((x) => String(x?.olay || "").trim() && x.olay !== x.seslendirme) && sozler.filter((x) => film.includes(` ${x}`)).length < Math.max(1, Math.floor(sozler.length / 6));
};
// "Aslanı yakalamak için kasten kaçıyordu." (309. deneme), "Otobüsün içindeki küçük köpeğini görmek için" (258. deneme): sürprizin dayandığı hayvan hiçbir olayda görünmüyordu, seyirci sözü doğrulayamaz.
const SOZDEKI_HAYVAN = K.gu`(?<!\p{L})(aslan|kaplan(?!d[ıi](?!r)|m[ıa]|ır|ıyor|arak|ıp|an)|kurt(?=(?:u|un|a|lar|tan|ları|ların|lara)?(?!\p{L}))|kurd(?=(?:u|un|a)(?!\p{L}))|ayı(?=(?:yı|nın|ya|lar|dan|ları|sı|sını|sının|cık|cığı)(?!\p{L}))|(?<=(?<!\p{L})(?:bir|boz|dev|yavru|aç|iri|anne|kutup)\s)ayı(?!\p{L})|ejderha|yılan|timsah|köpek\s?balı[kğ]|boğa(?=(?:yı|nın|ya|lar|dan|ları|sı|sını|sının)?(?!\p{L}))|köpe[kğ]|kedi|tilki|keçi|kuzu|eşe[kğ]|geyi[kğ]|martı|baykuş|balina|ahtapot|maymun)\p{L}*(?!\s+(?:gibi|kadar|değil|misali|sanki)(?!\p{L}))`;
/** Son sözün andığı ama hiçbir olayda, konuda ve kahramanda geçmeyen hayvan; yoksa "". */
export const gorunmeyenHayvan = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), sade = (x) => x.replace(/ğ/g, "k").replace(/kurd/g, "kurt"), s = sahneler || [];
  if (s.length < 2 || !s.every((x) => String(x?.olay || "").trim())) return "";
  const gorulen = sade([konu, kurgu?.kahraman, ...s.map((x) => x?.olay)].map(kucuk).join(" | "));
  return [...kucuk(s.at(-1)?.seslendirme).matchAll(SOZDEKI_HAYVAN)].find((m) => !gorulen.includes(sade(m[1])))?.[0] || "";
};
// "Büyük kardeş neden kardeşinin bileğini bu kadar sert tutuyor?" -> "Çünkü büyük olan kardeşin bileğini sıkıca tutması gerekiyordu." (375. deneme): neden diye işin kendisi söyleniyor, seyirci hiçbir şey öğrenmez.
const GEREK_SONU = K.u`(?<!\p{L})(\p{L}{2,}?)m[ae](?:k|s[ıi]|l[ae]r[ıi])\s+(?:gerekiyordu|gerekti|gerekirdi|lazımdı|zorundaydı|gerekliydi)[.!]*$`;
/** İşin nedeni olarak işin kendisini söyleyen son söz; yoksa "". */
export const bosGerekce = (kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr").trim(), s = sahneler || [], son = kucuk(s.at(-1)?.seslendirme), kok = son.match(GEREK_SONU)?.[1];
  if (s.length < 2 || !kok) return "";
  const once = [kurgu?.soru, ...s.slice(0, -1).map((x) => x?.seslendirme)].map(kucuk).join(" | "), ayni = (k) => new RegExp(`(?<!\\p{L})${k}`, "u").test(once);
  const nesne = (son.slice(0, son.lastIndexOf(kok)).match(/\p{L}{5,}/gu) || []).filter((x) => x !== "çünkü").map((x) => x.slice(0, 5));
  return ayni(kok) && nesne.length && nesne.some(ayni) ? String(s.at(-1).seslendirme) : "";
};
// Son okuma "oğlumun gülüşüyle sonsuz!" yerine "Uçurtma yükselirken gömleğindeki çocuk figürü rüzgarda dalgalanıyor!" yazdı (2 Ocak 18:00): figür ne konuda, ne olayda, ne eski sözlerde vardı.
const SOZE_GIREN = [["figür\\p{L}*|siluet\\p{L}*"], ["resm\\p{L}*|resim\\p{L}*|portre\\p{L}*|fotoğraf\\p{L}*"], ["heykel\\p{L}*"], ["hayalet\\p{L}*"]];
/** Yeniden yazılan sözün getirdiği, filmin bilinen hiçbir yerinde geçmeyen hayvan, figür ya da resim; yoksa "". */
export const sozeGiren = (yeni, bilinen) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), y = kucuk(yeni), b = (bilinen || []).map(kucuk).join(" | "), sade = (x) => x.replace(/ğ/g, "k").replace(/kurd/g, "kurt");
  const canli = [...y.matchAll(SOZDEKI_HAYVAN)].find((m) => !sade(b).includes(sade(m[1])))?.[0];
  return canli || SOZE_GIREN.map(([d]) => new RegExp(`(?<!\\p{L})(?:${d})`, "u")).filter((k) => !k.test(b)).map((k) => y.match(k)?.[0]).find(Boolean) || "";
};
// "Dev trol, şövalyeyi uçurumdan korumak için tutuyordu." (329. deneme), "küçük oğlunu uçurumdan korumak içindi" (115), "çocuğu uçuruma sürükleyebilirdi" (102): köprü altı, kilim tezgâhı ve dar sokak filmlerinde uçurum hiç görünmüyordu.
const SOZDEKI_UCURUM = K.u`(?<!\p{L}|arasındaki\s|aralarındaki\s)uçurum\p{L}*`, YUKSEK_KENAR = K.u`(?<!\p{L})(?:uçurum|yamaç|yamac|kanyon|sarp|yar(?:ın|dan|a)?(?!\p{L})|kayalı[kğ]|falez|çatı|dam(?:ın|dan|da)?(?!\p{L})|kule|boşlu[kğ]\p{L}*\s+(?:düş|kenar))`;
/** Hiçbir olayda, konuda ve kahramanda yüksek bir kenar yokken uçurumdan söz eden ilk söz; yoksa "". */
export const gorunmeyenUcurum = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [];
  if (s.length < 2 || !s.every((x) => String(x?.olay || "").trim()) || YUKSEK_KENAR.test([konu, kurgu?.kahraman, ...s.map((x) => x?.olay)].map(kucuk).join(" | "))) return "";
  return String(s.find((x) => SOZDEKI_UCURUM.test(kucuk(x?.seslendirme)))?.seslendirme || "");
};
// "Simitçi martıyı kovalamak için bütün tezgahı arkasında bırakıyordu!" ama olayda aynı tezgâhı sürerek koşuyor (333. deneme): söz eşyayı geride bırakıyor, görüntüde eşya elindeydi.
const GERIDE_KALAN = K.iu`(?<!\p{L})(\p{L}{4,})\s+(?:hemen\s+|hep\s+|tamamen\s+|bir\s+an\s+)?(?:arkasında|ardında|geride|orada|yerde)\s+bırak(?!ma)\p{L}*`, YANINDA_TASIR = "(?:sür(?:er|üyor|erek|dü)|it(?:er|iyor|erek|ti)|taşı|çek(?:er|iyor|erek)|sırtlan|kucakla|sıkıca\\s+tut|elinde)";
export const geridekiEsya = (sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr");
  for (const x of sahneler || []) for (const m of kucuk(x?.seslendirme).matchAll(new RegExp(GERIDE_KALAN.source, "giu"))) {
    const kok = m[1].replace(/(?:s[ıiuü]n[ıiuü]|n[ıiuü]|y[ıiuü]|[ıiuü])$/u, "").replace(/[ğgk]$/u, "");
    if (kok.length > 2 && new RegExp(`(?<!\\p{L})${kok}\\p{L}*(?:\\s+\\p{L}+){0,2}\\s+${YANINDA_TASIR}`, "u").test(kucuk(x?.olay))) return String(x.seslendirme);
  }
  return "";
};
// "Mermer ikiye ayrılır ve içinden küçük bir ahşap oyuncak çıkar" (336. deneme, "sabır"): yontulmamış taşın içi doludur, insan yapımı eşya orada bulunmaz. Oyuğu, kapağı, büyüsü anlatılan taş kalır.
const TASIN_ICI = K.u`(?<!\p{L})(?:mermer|granit|kaya|taş)(?:(?:[ıi]n|nın)?(?:\s+blo[kğ]\p{L}*)?\s+(?:tam\s+)?(?:içinde(?:n|ki)?|içi)(?!\p{L})|(?:\s+blok)?\s+(?:(?:tam\s+)?(?:ikiye|ortadan|ortasından|parçalara)\s+)?(?:ayrıl|yarıl|çatla|kırıl)\p{L}*[\s,]+(?:ve\s+)?(?:tam\s+)?(?:için|orta)\p{L}*)[^.!?]{0,90}?(?<!\p{L})(?:oyunca[kğ]|yüzü[kğ]|mektu[pb]|fotoğraf|anahtar|kolye|cep\s+saat|madalyon|defter|günlü[kğ]|kita[pb]|kalem|keman|bilezi[kğ]|düğme|bez\s+bebek|küpe|mendil)\p{L}*`;
const TASIN_OYUGU = K.u`(?<!\p{L})(?:oyu[kğ]|kovu[kğ]|deli[kğ]|boşlu[kğ]|yarı[kğ](?!l)|çatla[kğ](?=ın|tan|ta|ında|ından)|kapa[kğ]|kutu|sandı[kğ]|mezar|lahit|duvar|sihir|büyü(?!k|d|t|y|r)|peri(?!ş)|cin(?!a|s)|rüya|sakla(?:mış|dığ|nmış)|göm(?:müş|dü|ül)|yerleştir|sıkış)\p{L}*`;
export const tasinIcindeki = (konu, sahneler) => {
  const yazi = (sahneler || []).map((x) => `${String(x?.olay || "").slice(0, 400)}. ${String(x?.seslendirme || "").slice(0, 300)}`).join(" ").toLocaleLowerCase("tr");
  const k = String(konu || "").slice(0, 300).toLocaleLowerCase("tr");
  return TASIN_OYUGU.test(yazi) || TASIN_OYUGU.test(k) || /(?:taş|kaya|mermer|granit)\p{L}*\s+içi/u.test(k) ? "" : yazi.match(TASIN_ICI)?.[0] || "";
};
// "Güçlü bir adam ekmeğin iki parçasını da çekip alır", sonraki sahnede "Fırıncı iki eşit parçayı çocuğun önüne iter" (338. deneme, "adalet"): alınan eşya, geri alındığı görülmeden kahramanın elinde duruyordu.
const ALIP_GIDER = K.u`(?<!\p{L})(?:çekip(?:\s+\p{L}+){0,2}\s+al(?!ış)|elinden\s+(?:\p{L}+\s+)?(?:kap|al(?!ış)|çek)|kap(?:ıp|arak)\s+(?:kaç|götür|uzaklaş|git)|alıp\s+(?:kaç|uzaklaş|götür)|çalıp\s+(?:kaç|götür|git))\p{L}*`;
const GERI_GELIR = K.u`(?<!\p{L})(?:geri|yeni|başka|bul(?=u[rn]|d|m|un|up|a)|yakala|kovala|peşin|kurtar|iade|düşür|özür|kovar|kovdu|söker|al(?:ır|ıyor|dı)(?!\p{L})|kapar)\p{L}*`, ELINDE_TUTAR = "(?:it(?:er|iyor|ti)|uzat|ver(?!im)|koy(?!u|n)|kaldır|böl|dağıt|paylaş|sar(?:ar|ıyor)|kes(?:er|iyor)|tut(?!uş)|taşı|bastır)";
/** Başkasının alıp götürdüğü eşya, geri geldiği anlatılmadan sonraki sahnede yine kahramanın elindeyse o olay; yoksa "". */
export const alinanEsya = (kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [], kahraman = kucuk(kurgu?.kahraman).match(/\p{L}{3,}/gu)?.at(-1), ozne = (x) => x.trim().split(/[\s,]+/).slice(0, 3).includes(kahraman);
  if (!kahraman) return "";
  for (let i = 0; i < s.length - 1; i++) {
    const olay = kucuk(s[i]?.olay), m = olay.match(ALIP_GIDER);
    if (!m || ozne(olay) || GERI_GELIR.test(olay.slice(m.index + m[0].length))) continue;
    const alinan = [...olay.slice(0, m.index).matchAll(/(?<!\p{L})(\p{L}{4,}?)(?:s?[ıiuü]n[ıiuü]|lar[ıi]|ler[ıi]|[yn]?[ıiuü])(?!\p{L})/gu)].map((x) => x[1].replace(/[ğgbdc]$/u, "")).filter((x) => x.length > 2 && !x.startsWith(kahraman.slice(0, 4)));
    for (const x of s.slice(i + 1)) {
      const sonra = `${kucuk(x?.olay)} ${kucuk(x?.seslendirme)}`;
      if (GERI_GELIR.test(sonra)) break;
      if (ozne(kucuk(x?.olay)) && alinan.some((y) => new RegExp(`(?<!\\p{L})${y}\\p{L}*[ıiuü](?!\\p{L})(?:\\s+\\p{L}+){0,7}\\s+${ELINDE_TUTAR}\\p{L}*`, "u").test(kucuk(x?.olay)))) return String(x.olay);
    }
  }
  return "";
};
// "He slides slowly toward the dark void" (329. deneme, "yavaşça süzülür"): yürüyen insan kayar gibi çizilir. Buzda, yokuşta, ipte ve kızakta kayan kalır.
const KAYARAK_YURUYEN = K.g`(?<=^|[.!?]\s+)(He|She)\s+(?:slowly\s+|silently\s+|quietly\s+)?(?:slides|glides)\s+(?=(?:slowly\s+|silently\s+|quietly\s+)?(?:toward|into|through|forward|along|across)\b)(?![^.]*\b(?:ice|icy|snow|sled|sleigh|mud|muddy|slope|hill|ski|skis|skate|skates|skateboard|board|rope|zip|pole|rail|railing|banister|chute|slide|knees|belly|stomach|back|seat|bench|booth|sand|dune|grass|water|wave|waves|wings?|air|drawer|boat|canoe|kayak|bike|bicycle|scooter|cart|wheelchair)\b)`;
export const kaymadanYuru = (metin) => String(metin || "").replace(KAYARAK_YURUYEN, "$1 creeps ");
// "Dolaptan çıkan el", son söz "Küçük kardeşi gece su içmek için uyanmıştı." (310. deneme): uyanmak dolabın içinde durmayı açıklamaz, sorunun cevabı havada kalır.
const GIZLI_YER = K.u`(?<!\p{L})(?:(?<!dönme\s)dola[pb](?!l)\p{L}*|gardıro[pb]\p{L}*|yatağ\p{L}*\s+alt\p{L}*|bodrum\p{L}*|tavan\s+aras\p{L}*|perde\p{L}*\s+(?:ard|arka)\p{L}*|duvar\p{L}*\s+(?:iç|ard|arka)\p{L}*)`, GIZLI_IZ = K.u`(?<!\p{L})(?:el(?=(?:i|in|e|ler|den)?(?!\p{L}))|parma[kğ]|ses|gölge|kıpır|nefes|tıkır|göz(?=(?:ü|ler|leri)?(?!\p{L}))|ayak)\p{L}*`;
const UYANMA_SOZU = K.u`(?<!\p{L})(?:uyan|susa(?!m)|acık|üşü|su\s+iç|tuvalet)\p{L}*`, ORADA_SEBEP = K.u`(?<!\p{L})(?:saklan|saklambaç|sakla(?:d|m|y|r)|oyun|oyna|gir(?:m|d|ip|en|er)|sıkış|kilit|kapan|kapalı|uyuyakal|uyuya|mahsur|sığın|kork|kaç|koru|şaka|sürpriz|düş|dola[pb](?!l)|içinde|içeri|orada|ışı[kğ]|karanlı[kğ]|şaşır|yanlış|yolunu|kaybol)\p{L}*`;
/** Gizli bir yerden çıkan el ya da ses konusunda son söz yalnız uyanmayı söylüyor, orada durmayı açıklamıyorsa o söz; yoksa "". */
export const gizliYerSebepsiz = (konu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [], bas = [konu, s[0]?.olay].map(kucuk).find((x) => GIZLI_YER.test(x) && GIZLI_IZ.test(x)), son = kucuk(s.at(-1)?.seslendirme);
  return s.length > 1 && bas && UYANMA_SOZU.test(son) && !ORADA_SEBEP.test(son) ? String(s.at(-1).seslendirme) : "";
};
// "O kara iz, çocuğun elini tutabilmesi içindi." (311. deneme, madenden çıkan baba): iz kendiliğinden bulaşır, sarılmanın aracı olmaz. "O nasırlar, oğlunun okuması içindi" emeği anlatır, kalır.
const IZIN_AMACI = K.u`(?<!\p{L})(?:iz|leke|is|çizik)(?:i|si|ler|leri|lar)?,?\s+(?:[^.!?,]*\s)?(?:el(?:i|ini|ine|lerini)\s+(?:tut|değ)|sarıl|kucakla|gülümse|gülüş\p{L}*\s+gör|dokun|öp|okşa)\p{L}*\s+içindi`;
/** Son söz bulaşan bir ize sarılmak, el tutmak gibi bir amaç yüklüyorsa o söz; yoksa "". */
// "Simitler martının kanadındaki yarayı iyileştirmek içindi" (316. deneme): yiyecek yarayı iyileştirmez, izleyici cevabı anlamaz.
const YIYECEK_IYILESTIRIR = K.u`(?<!\p{L})(?:simit|ekme[kğ]|peynir|yem(?!e)|tohum|elma|pasta|kurabiye|pide|poğaça|börek|çikolata|balon)\p{L}*,?\s+(?:[^.!?,]*\s)?(?:yara|kana[td]|kır[ıi][kğ]|kemi[kğ]|baca[kğ]|pençe|pati)\p{L}*\s+(?:[^.!?,]*\s)?iyileş\p{L}*\s+için`;
export const izinAmaci = (sahneler) => { const son = String(sahneler?.at(-1)?.seslendirme || ""), x = son.slice(0, 400).toLocaleLowerCase("tr"); return IZIN_AMACI.test(x) || YIYECEK_IYILESTIRIR.test(x) ? son : ""; };
/** Son sözün andığı, film boyunca hiç geçmeyen ses ya da kayıp kişi; yoksa "". */
export const yoktanGelen = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr"), s = sahneler || [], once = [konu, ...s.map((x) => x?.olay), ...s.slice(0, -1).map((x) => x?.seslendirme)].map(kucuk).join(" | ");
  if (s.length < 2 || !s.some((x) => String(x?.olay || "").trim())) return "";
  return [s.at(-1)?.seslendirme, kurgu?.final].map((x) => String(x || "").trim().slice(0, 300)).find((x) => { const k = kucuk(x), kim = k.match(KAYIP_KISI)?.[0].split(/\s+/).pop(); return (SES_SOZU.test(k) && !DUYULAN_SES.test(once)) || (kim && !KAYIPTAN_SOZ.test(once) && !once.includes(kim.slice(0, 4))); }) || "";
};
// "Annem beni tanımadı" (299. deneme): oğul, geçmişini hatırlatmak için albüm gösteriyordu, son söz "annesinin hiç görmediği bir hayatı anlatıyordu" dedi; hatırlatılan şey onun kendi hayatıdır.
const TANIMAYAN_KISI = K.u`(?<!\p{L})(?:tanıma(?:dı|dığ|yan|yor|z)|tanıyam[aı]|hatırlat|alzheimer|bunama|(?:annesi|babası|ninesi|dedesi)\p{L}*\s+(?:\p{L}+\s+)?unut)\p{L}*`;
const HIC_YASANMAYAN = K.u`hiç\s+(?:görme|bilme|yaşama|tanıma|duyma|olma)\p{L}*(?:dığ|diğ|mamış|memiş|mayan|meyen)\p{L}*\s+(?:\p{L}+\s+)?(?:hayat|geçmiş|gün|yıl|dünya|yaşam|an(?:ı|lar|ılar)?(?!\p{L}{3}))`;
/** Unutan kişiye hatırlatılan hayat son sözde ona yabancı çıkıyorsa o söz; yoksa "". */
export const hatirlananYabanci = (konu, kurgu, sahneler) => {
  const s = sahneler || [], kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr");
  if (s.length < 2 || !TANIMAYAN_KISI.test([konu, kurgu?.amac, ...s.slice(0, -1).map((x) => x?.seslendirme)].map(kucuk).join(" | "))) return "";
  return [s.at(-1)?.seslendirme, kurgu?.final].map((x) => String(x || "").trim().slice(0, 300)).find((x) => HIC_YASANMAYAN.test(kucuk(x))) || "";
};
// "Pişmanlık" (300. deneme): kutuyu kendisinin kırdığı yalnız tasarıda yazıyordu; filmde bir marangoz babasının kutusunu onarıyor, kimin neye pişman olduğu anlaşılmıyordu. Yanlışı bir söz ya da olay söyler.
const PISMAN_KONU = K.u`(?<!\p{L})(?:pişman(?!iye)|vicdan\s+azab|suçluluk|keşke(?!k))`, KENDI_YANLISI = K.u`(?<!\p{L})(?:(?:kır|yırt|kov|sat|bırak|unut|çal|yak|söyle|inan|incit|üz|sus|aldat|kandır|gönder|git|gel|aç|kaç|vur|at|dinle|sor|ara|bekle|ayrıl|küs|boz|düşür|kaybet|reddet|terk\s+e[dt]|yalan\s+söyle)(?:me|ma|e|a)?(?:d[ıiuü][ğk]|t[ıiuü][ğk]|m[ıiuü]şt)\p{L}*|pişman|özür|affe[dt]|bağışla(?!y?ıcı)|hata(?:sı|yı|m|ydı)?(?!\p{L})|yanlış|suç(?:u|lu|um)|keşke|geç\s+kal|vicdan)`;
/** Pişmanlık konusunda kahramanın neyi yanlış yaptığı ne sözde ne olayda geçiyorsa true. */
export const yanlisiGizli = (konu, sahneler) => {
  const s = sahneler || [], kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr");
  return s.length > 1 && PISMAN_KONU.test(kucuk(konu)) && !s.some((x) => KENDI_YANLISI.test(kucuk(x?.olay)) || KENDI_YANLISI.test(kucuk(x?.seslendirme)));
};
// "Bu kum saati bir bebeğin kalp atışını ölçüyordu" (301. deneme): eşya gerçek hayatta yapamayacağı bir işi yapıyor, final hiçbir olaya bağlanmıyordu. Büyülü, lanetli eşyanın konusu dışındadır.
const ESYA_OZNE = K.u`(?<!\p{L})(?:kum\s+saat|saat|lamba|mum|ayna|radyo|sandı[kğ]|kutu|anahtar|fener|kitap|kitab|defter|oyunca[kğ]|kolye|yüzü[kğ]|pusula|çan(?!ta)|plak|plağ|sandalye|heykel|tablo|müzik\s+kutu|şemsiye|düdü[kğ])\p{L}*\s+`, CAN_OLCER = K.u`(?<!\p{L})(?:kalp\s+atış|nabz|nabız|ömr|ömür|nefes|hayat|yaşam)\p{L}*\s+(?:\p{L}+\s+)?(?:ölç|say|uzat|belirle|besle|yönet|yaşat)\p{L}*`, BUYULU_KONU = K.u`(?<!\p{L})(?:büyü(?!k|m|t|d|y|r|s)|sihir|lanet|tılsım|peri(?!şan)|cin(?!ayet|s)|hayalet|ruh|masal|ejderha|cadı)`;
/** Eşyaya yapamayacağı bir iş yükleyen son söz; yoksa "". */
export const esyayaCan = (konu, kurgu, sahneler) => {
  const s = sahneler || [], kucuk = (x) => String(x || "").slice(0, 400).toLocaleLowerCase("tr");
  if (!s.length || BUYULU_KONU.test(kucuk(konu))) return "";
  return [s.at(-1)?.seslendirme, kurgu?.final].map((x) => String(x || "").trim().slice(0, 300)).find((x) => { const k = kucuk(x), e = k.search(ESYA_OZNE), c = k.search(CAN_OLCER); return e >= 0 && c > e; }) || "";
};
// "Komşuluk ve paylaşmak" (256. deneme): üç olayda da yalnız fırıncı vardı, komşu hiç görünmedi; seyirci kimin kiminle paylaştığını anlamaz. İki kişinin arasında geçen kavramda öteki kişi olaylarda yazılır.
const OTEKI_KISI = K.u`(?<!\p{L})(?:komşu|arkadaş|dost(?!ça)|kardeş|ağabey|abla|karısı|kocası|eşi(?!k|t)|nişanlı|misafir|konu[kğ](?!la)|yolcu|yabancı|torun|ikisi|ikili|çift(?!çi|lik|e)|birbir|birlikte|beraber|karşılıklı|sırt\s+sırta|el\s+ele|öteki|diğer)`;
const KISI_ADI_TR = K.gu`(?<!\p{L})(?:adam|kadın|kız|oğlan|çocu[kğ]|genç|yaşlı|ihtiyar|dede|nine|anne|baba|usta|çıra[kğ]|öğretmen|öğrenci|asker|bekçi|çoban|balıkçı|fırıncı|doktor|hemşire|satıcı)`;
/** Kavram iki kişinin arasındaysa ("ikisi de filmdedir") ama olaylarda tek kişi varsa true. */
export const otekiYok = (ilkeler, sahneler) => {
  const olay = (sahneler || []).map((x) => String(x?.olay || "")).join(" ").toLocaleLowerCase("tr");
  return !!olay.trim() && (ilkeler || []).some((x) => /(?:iki|ikisi)\s[^.;]*filmdedir/u.test(String(x?.ilke || ""))) && !OTEKI_KISI.test(olay) && new Set((olay.match(new RegExp(KISI_ADI_TR.source, "gu")) || []).map((x) => x.replace(/ğ$/, "k")).filter((x) => x !== "genç" && x !== "yaşlı")).size < 2;
};
export const olmayanUcurum = (konu, sahneler) => {
  const k = String(konu || "").toLocaleLowerCase("tr");
  if (!DUZ_YER.test(k) || YUKSEK_YER.test(k)) return "";
  return sahneler.flatMap((x) => [x?.seslendirme, x?.olay]).map((x) => String(x || "").trim()).find((x) => /(?<!\p{L})(?:uçurum|yamaç|yamac|kanyon)\p{L}*(?!\s+(?:gibi|kadar|misali))(?!\p{L})/u.test(x.toLocaleLowerCase("tr"))) || "";
};

/** Su basan ya da birinin mahsur kaldığı hikâyede görüntü isteğine eklenir; ötekinde "". */
const SU_TR = K.u`(?<!\p{L})(?:sel(?:de|den|i|ler\p{L}*)?|selin(?=\s+(?:bas|sürük|vur|ort|önün|al|gel|yık))|taşkın\p{L}*|su(?:lar)?\s+(?:bas|yüksel)\p{L}*|su\s+basan)(?!\p{L})`;
const YIKINTI = "(?:enkaz|göçü[kğ]|çığ|moloz|kaya|toprak|duvar|kapı|ağa[cç]|kar(?:lar)?ın|buz)\\p{L}*";
const MAHSUR_TR = tembel(() => new RegExp(`(?<!\\p{L})(?:mahsur|kuyu(?:daki|ya\\s+düş(?:en|müş))\\s+(?:\\p{L}+\\s+){0,2}?(?:kız|oğl|çocu|adam|kadın|yavru|köpe|kedi|kuzu|keçi|kardeş|torun|arkadaş)\\p{L}*|hapsol\\p{L}*|kapana\\s+(?:kısıl|sıkış)\\p{L}*|kilitli\\s+kal\\p{L}*|içeride\\s+kilitli|${YIKINTI}\\s+(?:altında|ardında|arkasında)(?:ki)?\\s+(?:kal|sıkış|bekle)\\p{L}*|(?:enkaz|göçük)(?:tan|dan|ten|den)\\s+(?:\\p{L}+\\s+){0,2}(?:çıkar|kurtar|çek)\\p{L}*|\\p{L}+(?:da|de|ta|te|sında|sinde|rında|rinde)\\s+sıkış(?:an|mış|ıp)\\p{L}*\\s+(?:\\p{L}+\\s+){0,2}?(?:kız|oğl|çocu|adam|kadın|yavru|köpe|kedi|kuzu|kardeş|torun|arkadaş)\\p{L}*)(?!\\p{L})`, "u"));
// Kayalıkta, çatıda, karda mahsur kalan, kapana sıkışan açıktadır, baştan görünür: "karede yoktur" satırı yalnız örtülü yer içindir (enkaz, kuyu, kilitli oda).
const ACIKTA_MAHSUR = K.u`(?<!\p{L})(?:kayalı[kğ]\p{L}*|kapan(?:a|da|daki)|ada(?:da|daki|cık\p{L}*)|çatı(?:da|daki|sında|sındaki)|dam(?:da|daki)|uçurum\p{L}*|çıkıntı\p{L}*|dal(?:da|daki|ında|ındaki)|ağa[cç]\p{L}*|buz(?:da|daki|\p{L}*\s+üst\p{L}*)|kar(?:da|daki)|köprü\p{L}*|direk\p{L}*|direğ\p{L}*|kıyı\p{L}*|tepe(?:de|deki|sinde))(?!\p{L})`;
const ORTULU = K.u`(?<!\p{L})(?:enkaz|göçü[kğ]|moloz|kuyu|mağara|asansör|kilitli|içeri|yarı[kğ](?!ş)|tünel|bodrum|mahzen|çığ(?!l)|(?:kar|buz|su|toprak|duvar|kapı|kaya)\p{L}*\s+(?:altında|ardında|arkasında))`;
// "Taşkın nehri geçerken atının kuyruğuna tutunur": nehirde kapı, pencere, merdiven yoktur; o satır evi, sokağı su basan film içindir.
const NEHIRDE = K.u`(?<!\p{L})(?:nehir|nehr|ırma[kğ]|dere(?!ce|c))\p{L}*`, EVDE = K.u`(?<!\p{L})(?:ev(?!r|l|et|ci)|oda|soka[kğ]|köy|çatı|mahalle|okul|dükk[aâ]n|kasaba|bina|salon|bodrum|cadde|şehir|şehr)\p{L}*`;
const KENDI_MAHSUR = K.u`(?<!\p{L})(?:mahsur\s+kal|kilitli\s+kal|hapsol|kapana\s+(?:kısıl|sıkış)|(?:altında|içinde|arasında)\s+(?:kal|sıkış)|[dt][ae]\s+sıkış)(?:ır|ar|ur|dı|du|mış|muş|ıyor|uyor|ınca|unca|ıp|up)\p{L}*`;
const BASKASI_MAHSUR = K.u`(?<!\p{L})(?:(?:kal|sıkış|düş|kısıl)(?:an|en)|hapsolan|kurtar|çıkar|kuyudaki)\p{L}*`;
// "Asansörde mahsur kalan iki yabancı": mahsur kalan yalın hâldeyse filmin kahramanı odur. "Karede yoktur" satırı yazılınca film boş asansörü çizerdi. "Mahsur kalan çocuğu kurtarır"da ise kurtarılandır.
const MAHSUR_KAHRAMAN = K.u`(?<!\p{L})(?:(?:mahsur|kilitli|altında|içinde|arasında)\s+kalan|hapsolan|(?:kapana|[\p{L}]+[dt][ae])\s+(?:kısılan|sıkışan))\s+(?:(?!(?:yabancı|adam|kadın|çocuk|kız|oğlan|genç|arkadaş|kardeş|işçi|madenci|denizci|turist|yolcu|öğrenci|aile|çift|dağcı|astronot|kaptan|pilot|balıkçı|dalgıç|asker|doktor|hemşire|öğretmen|nine|dede|usta|çırak|köylü|gezgin|kaşif|müzisyen|komşu|bekçi|kişi|robot|köpek|kedi))\p{L}+\s+){0,3}(?:yabancı|adam|kadın|çocuk|kız|oğlan|genç|arkadaş|kardeş|işçi|madenci|denizci|turist|yolcu|öğrenci|aile|çift|dağcı|astronot|kaptan|pilot|balıkçı|dalgıç|asker|doktor|hemşire|öğretmen|nine|dede|usta|çırak|köylü|gezgin|kaşif|müzisyen|komşu|bekçi|kişi|robot|köpek|kedi)(?:l[ae]r)?(?!\p{L})(?!\s+(?:için|kardeş|yavru|ile(?!\p{L}))|['’])`;
// "Çiftçi, taşan dereyi durdurmak için un çuvallarını üst üste yığar" (95. deneme): su henüz basmadı, set kıyıda kuruluyor. Bel boyu su istenince çiftçi evini korurken derenin ortasında durdu.
const TASAN_SU = "(?:sel(?:i|in|e|den|ler\\p{L}*)?(?!\\p{L})|(?:taşan|taşkın|kabaran|yükselen|coşan)\\s+(?:\\p{L}+\\s+)?(?:dere|nehir|nehr|ırma[kğ]|çay|su)\\p{L}*|(?:dere|nehir|nehr|ırma[kğ])\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?durdur\\p{L}*)";
const SET_ISI = "(?:çuval\\p{L}*|torba\\p{L}*|set|bent|bendi?|baraj|duvar|kütük\\p{L}*|kütüğ\\p{L}*|taş(?:ı|lar\\p{L}*)?(?!\\p{L}))\\s+(?:\\p{L}+\\s+){0,4}?(?:diz|yığ|kur(?!t|a[kğ]|u)|ör(?!t|n)|çek)\\p{L}*";
// "Fırıncı un çuvallarını rafa dizer", "muhafız selamı durdurur", "suyu durdurmak için vanayı kapatır" set kurmak değildir (denetim, #888): taşan su ile set işi birlikte aranır.
const SET_CEKER = tembel(() => new RegExp(`^(?=.*(?<!\\p{L})${TASAN_SU})(?=.*(?<!\\p{L})${SET_ISI})`, "su"));
const SUYA_BATAN = K.u`(?<!\p{L})(?:(?:bel|diz|göğüs|göğs|boyn|boyun)\p{L}*\s+(?:kadar\s+)?(?:su|batmış|gelen)|su\s+basan|sel(?:in)?\s+bas\p{L}*|suyun\s+içinde|suların\s+içinde)`;
export const anlasilirSatiri = (konu, olaylar) => {
  const x = `${konu} ${olaylar.join(" ")}`.toLocaleLowerCase("tr"), k = String(konu).toLocaleLowerCase("tr");
  // "Kaptan ıssız adada mahsur kalır": mahsur kalan kahramanın kendisidir, "karede yoktur" denirse filmin kahramanı silinir.
  const kendisi = (KENDI_MAHSUR.test(k) && !BASKASI_MAHSUR.test(k)) || MAHSUR_KAHRAMAN.test(k);
  const kiyida = SET_CEKER.test(x) && !SUYA_BATAN.test(x);
  return (SIG_DERE.test(k) ? "Dere sığdır: su kahramanın baldırında kalır (shin-deep), bacakları görünür; dizilen her taşın üstü sudan yukarıda ve kurudur.\n" : kiyida ? "Su henüz basmadı: kahraman kıyıda, kurduğu duvarın kuru yanında, toprağın üstünde durur, bacakları ve ayakları görünür; su duvarın öbür yanında kalır, ona değmez.\n" : SU_TR.test(x) ? `Suyun derinliği bütün filmde tek sözle yazılır (knee-deep, waist-deep ya da chest-deep); ${NEHIRDE.test(x) && !EVDE.test(x) ? "" : "dunya aynı derinliği söyler, zemin görünmez; sağ ve sol kalıbına su ve tavan değil kapı, pencere ya da merdiven yazılır. "}Her sahnede su kahramanın bedeninde aynı yerdedir.\n` : "") +
    (/(?:altında|arasında|içinde)\s+kalan\s+(?:\p{L}+\s+){0,2}?(?:mektup|kutu|sandık|top|defter|kitap|hazine|oyuncak|anahtar|yüzük|fotoğraf|çanta|bisiklet)/u.test(k) ? "" : kendisi ? (MAHSUR_KAHRAMAN.test(k) ? `Mahsur kalan filmin kahramanıdır: ilk sahneden başlayarak her karede kendisi görünür ve hep aynı ${ACIKTA_MAHSUR.test(k) && !ORTULU.test(k) ? "yerdedir; kurtuluş son sahnede yanına varan merdiven, halat ya da uzanan koldur" : "dar yerdedir; kurtuluş son sahnede açılan kapı, gelen ışık ya da uzanan eldir"}.\n` : "") : MAHSUR_TR.test(x) && ACIKTA_MAHSUR.test(x) && !ORTULU.test(x) ? "Mahsur kalan baştan görünür ve uzaktadır: dunya onun durduğu yeri söyler, kurtaran yanına varana kadar her sahnede aynı yerdedir, ikisi o ana kadar birbirine dokunmaz. Kurtarılan, kurtaranı çekmez.\n" :
      MAHSUR_TR.test(x) ? "Mahsur kalan kişi kurtarılana kadar karede yoktur, o sahnelerin prompt'unda adı bile geçmez (düşünülmez, duyulmaz); önce yalnız uzanan eli, son sahnede kendisi görünür. Kurtarılan, kurtaranı çekmez.\n" : "");
};
// "Boşlukta titreyen küçük köpek yavrusunu yakalayıp aşağı çeker" (93. deneme): çatıdaki köpek, sel basmış odaya indirilince kurtarma tersine döndü. Tekneye, sala indirmek olur.
const ASAGI_CEKER = K.u`(?<!\p{L})(?:köpe|kedi|yavru|kuzu|keçi|kuş|kız|oğl|çocu|torun|kardeş|anne|baba|dede|nine|adam|kadın|dost|arkadaş)\p{L}*\s+(?:\p{L}+\s+){0,4}?(?:aşağı(?:ya)?|suya|suyun\s+içine)\s+(?:doğru\s+)?(?:çek|indir|al(?!t|d[ıi]r)|sarkıt)\p{L}*`;
const SUDA_GUVENLI = K.u`(?<!\p{L})(?:tekne|sandal|kayı[kğ]|bot(?:a|un|u)?(?!\p{L})|sal(?:a|ın|ı)?(?!\p{L})|kıyı|karaya)`;
/** Sel sularında kurtarılanı suya indiren olay; yoksa "". */
export const tersineKurtaran = (konu, olaylar) => {
  const l = (olaylar || []).map((x) => String(x || ""));
  if (!SU_TR.test(`${konu} ${l.join(" ")}`.toLocaleLowerCase("tr"))) return "";
  return l.find((x) => { const k = x.toLocaleLowerCase("tr"); return ASAGI_CEKER.test(k) && !SUDA_GUVENLI.test(k); }) || "";
};
// "Kuyunun dibinde, sarığın kumaşına sarılmış çocuk huzurla gözlerini kapatıyor" (96. deneme): dede torununu çekmek için sarığını sarkıtıyordu, film çocuğu kuyuda bırakıp bitti.
const KURTARIR = K.u`(?<!\p{L})(?:kurtar|yukarı\s+(?:doğru\s+)?çek|(?:dışarı|oradan|kuyudan|sudan|enkazdan|çukurdan|yangından)\s+(?:\p{L}+\s+){0,2}?(?:çıkar|çek|al)|sarkıt|imdadına)\p{L}*`;
const TEHLIKE_ICI = K.u`(?<!\p{L})(?:kuyunun|çukurun|uçurumun|yarığın|enkazın|göçüğün|çığın|karın|buzun|suyun|selin|mağaranın)\s+(?:\p{L}+\s+)?(?:dibinde|içinde|altında)(?!\p{L})`;
const KURTULAN = K.u`(?<!\p{L})(?:çocu|torun|kız(?!ıl|gın)|oğl|kardeş|adam|kadın|yavru|köpe|kedi|kuzu|keçi|at(?:ı|ın|ını)?(?!\p{L})|tay|işçi|madenci|yolcu|dağcı|dost|arkadaş)\p{L}*`;
const CIKIYOR = K.u`(?<!\p{L})(?:çık|çek|yukarı|kurtul|kurtar|kucağ|kucak|taşı|yüzey|tırman|kaldır|kıyı|gün\s+ışığı|yakala|kavra|deliğ|nefes\s+al|it(?:er|iyor|ip|erek)(?!\p{L}))\p{L}*`;
/** Kurtarılacak kişi son olayda hâlâ kuyunun dibinde, enkazın altındaysa o olay; yoksa "". */
export const kurtarilmayan = (amac, olaylar) => {
  const son = String((olaylar || []).at(-1) || ""), k = son.toLocaleLowerCase("tr");
  return KURTARIR.test(String(amac || "").toLocaleLowerCase("tr")) && TEHLIKE_ICI.test(k) && KURTULAN.test(k) && !CIKIYOR.test(k) ? son : "";
};
// "Elif, kendi kaskını zorlukla açıp oksijen hortumunu köpeğin ağzına yerleştirirken titremektedir" (85. deneme): Mars'ta, fırtınanın ortasında.
const HAVASIZ_TR = K.u`(?<!\p{L})(?:mars(?:['’]?ta|(?:['’]ın)?\s+(?:yüzey|çöl|kum|topra|ova))|ay(?:['’]da|(?:['’]ın)?\s+yüzey)|uzay\s+(?:boşlu|yürüyüş))\p{L}*`;
const HAVALI_YER = K.u`(?<!\p{L})(?:gemi|kubbe|sera|istasyon|üs(?:s|t[ae])|kabin|modül|sığına[kğ]|barına[kğ]|kapsül|içeri|çadır|hava\s+kilidi)\p{L}*`;
const BASLIK_ACAR = K.u`(?<!\p{L})(?:kask|başlığ|miğfer|vizör|maske)(?:ını|sini|ünü|ini|ı|i|ü|yi)\s+(?:(?!ışı|lamba|fener|cam)\p{L}+\s+){0,3}?(?:aç(?:ar|ıp|ıyor|arak|mak|tı)|çıkar(?!ma|a?maz)|sök(?:er|üp|üyor)|kaldır(?!ma|a?maz)|at(?:ar|ıp|ıyor))|(?<!\p{L})oksijen\s+(?:(?:hortum|maske|tüp|başlı)\p{L}*\s+(?:\p{L}+\s+){0,3}?(?:ağzına|burnuna|yüzüne)|maskesini\s+(?:\p{L}+\s+){0,3}?(?:uzat|ver(?:ir|ip|iyor)))`;
/** Havasız yerde, dışarıda başlığını açan ya da oksijenini uzatan olay; yoksa "". Konu bunu kendisi istiyorsa bakılmaz. */
export const havasizdaAcar = (konu, olaylar) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), l = (olaylar || []).map((x) => String(x || ""));
  if (!HAVASIZ_TR.test(`${k} ${l.join(" ").toLocaleLowerCase("tr")}`) || BASLIK_ACAR.test(k) || /başlıksız|kasksız|uzaylı/u.test(k)) return "";
  return l.find((x) => { const y = x.toLocaleLowerCase("tr"); return BASLIK_ACAR.test(y) && !HAVALI_YER.test(y); }) || "";
};
// "Küçük kız ile ejderha arkadaş oluyor" (87. deneme): kız ejderhanın puluna taşla vurup onu söktü, ejderha da ona dost oldu. "Ağrıyan dişini çeker", "patisindeki dikeni söker" yardımdır.
const DOST_OLUR = K.u`(?<!\p{L})(?:arkadaş|dost(?!u\s+(?:yok|değil))|barış(?!\s+manço)|sev(?:gi|er|ir|di|en)|kurtar|yardım|iyileş|evcil|sahiplen|büyüt)\p{L}*`;
const HAYVAN_KOKU = "ejderha|köpe[kğ]|kedi|kurt(?!ar|ul)|aslan|kaplan|ayı|fil|at|eşe[kğ]|keçi|kuzu|koyun|kuş|kartal|baykuş|balina|yunus|geyi[kğ]|tilki|canavar|yaratı[kğ]|dev|robot|dinozor|timsah|yılan|kaplumbağa|unicorn|grifon";
const SAGLAM_DEGIL = "kırık|kırılan|batık|batan|çürük|ağrıyan|sallanan|iltihaplı|ölü|kopan|kopuk|dökülen|çatlak|düşen|buzlanan|kirli|çamurlu";
const UZVU = "(?:pul|diş|tırna|tüy|boynuz|kanad|kuyruğ|deris|pençes)\\p{L}*", ALETLE = "(?:taşla|sopayla|sopasıyla|kılıçla|kılıcıyla|baltayla|baltasıyla|çekiçle|bıçakla|mızrakla|yumru\\p{L}+|tekme)", ONUN = `(?<!\\p{L})(?:${HAYVAN_KOKU})(?:n[ıiuü]n|[ıiuü]n)\\s+(?:(?!${SAGLAM_DEGIL})\\p{L}+\\s+){0,4}?`, ARA = "\\s+(?:(?!batan|saplan|sıkış|dolan|takıl|yapış|bağl)\\p{L}+\\s+)";
const DOSTA_VURMA = tembel(() => new RegExp([
  `${ONUN}${UZVU}n[ıiuü]${ARA}{0,4}?(?:sök(?:er|üp|üyor|tü|meye)|kopar|yol(?:ar|up|uyor)|kır(?:ar|ıp|ıyor)|kazı(?!.*temizl))`,
  `${ONUN}(?:kanad|kuyruğ|boynuz|deris)\\p{L}*n[ıiuü]${ARA}{0,4}?kes(?:er|ip|iyor|meye)`,
  `${ONUN}${UZVU}n[dt][ae]n${ARA}{0,3}?(?:sök(?:er|üp|üyor)|kopar|yol(?:ar|up|uyor))`,
  `${ONUN}${UZVU}n[ae]\\s+(?:\\p{L}+\\s+){0,2}?${ALETLE}\\s+(?:\\p{L}+\\s+)?(?:vur|indir|savur)`,
  `(?<!\\p{L})(?:${HAYVAN_KOKU})y?[ae]\\s+(?:\\p{L}+\\s+){0,3}?${ALETLE}\\s+(?:\\p{L}+\\s+)?(?:vur|at(?:ar|ıp|ıyor)|sapla|savur|indir|saldır)`,
].join("|"), "u"));
/** Dostluk ya da kurtarma filminde kahramanın dostuna vurduğu, ondan parça söktüğü olay; yoksa "". */
export const dostaVuran = (konu, olaylar) => {
  const k = String(konu || "").toLocaleLowerCase("tr");
  return !DOST_OLUR.test(k) || DOSTA_VURMA.test(k) ? "" : (olaylar || []).map((x) => String(x || "")).find((x) => DOSTA_VURMA.test(x.toLocaleLowerCase("tr"))) || "";
};
// "Yaşlı adam, ölen eşinin son reçelini torunuyla açar" ama söz "torunuyla savaşıyordu", olay "torununun elinden kavanozu sertçe çekerek" (247. deneme): "-yle" birlikte demektir, karşısında değil.
const YOLDAS_KOKU = "torunu|kızı|oğlu|kardeşi|arkadaşı|dostu|köpeği|kedisi|annesi|babası|dedesi|ninesi|büyükbabası|büyükannesi|eşi|karısı|kocası|çırağı|ustası|komşusu|öğrencisi|öğretmeni";
const BIRLIKTE = tembel(() => new RegExp(`(?<!\\p{L})(${YOLDAS_KOKU})(?:yl[ae]|\\s+ile)(?!\\p{L})`, "u"));
const CEKISME = K.u`(?<!\p{L})(?:kavga|savaş|dövüş|yarış|güreş|kapış|çekiş|didiş|tartış|boğuş|atış|rakip|rekabet|oyna|oyun|maç|satranç|inat|küs|barış|kartopu|şaka|saklambaç|kovala)\p{L}*`;
/** Konuda yoldaşıyla birlikte yapılan işi ona karşı yapılan bir kavgaya çeviren söz ya da olay; yoksa "". */
export const yoldasaKarsi = (konu, sozler) => {
  const k = String(konu || "").toLocaleLowerCase("tr"), y = k.match(BIRLIKTE)?.[1];
  if (!y || CEKISME.test(k)) return "";
  const kok = y === "eşi" ? "eş(?:i|im|in)" : y.replace(/[ıiuü]$|s[ıiuü]$/u, ""), karsi = new RegExp(`(?<!\\p{L})${kok}\\p{L}*(?:yl[ae]|\\s+ile)\\s+(?:(?!karşı|birlikte|beraber)\\p{L}+\\s+){0,2}?(?:savaş|kavga|dövüş|boğuş|didiş|çekiş|kapış|mücadele\\s+e[dt])\\p{L}*|(?<!\\p{L})${kok}\\p{L}*n[ıiuü]n\\s+(?:elinden|ellerinden|kucağından|kollarından)\\s+(?:\\p{L}+\\s+){0,4}?(?:(?:sertçe|zorla|hırsla|hışımla|öfkeyle)\\s+(?:\\p{L}+\\s+)?(?:çek|al)|kap(?:ar|ıp|ıyor|tı)|kopar)`, "u");
  return (sozler || []).map((x) => String(x || "")).find((x) => karsi.test(x.toLocaleLowerCase("tr"))) || "";
};
// "Kapak açılırken içinden küçük bir kağıt parçası düşer", "Kavanozun dibinde eşinin notu duruyordu" (247. deneme): reçelin, balın içinde kâğıt durmaz.
const SULU_YIYECEK = K.u`(?<!\p{L})(?:reçel|marmelat|turşu|çorba|yoğurt|pekmez|salça|bal(?:ı|ın|ını)?(?!\p{L})|bal\s+kavanoz)`, ICINDEN_KAGIT = K.u`(?<!\p{L})(?:içinden|içinde|içindeki|dibinde|dibinden|dibindeki)\s+(?:\p{L}+\s+){0,5}?(?:k[aâ]ğıt|k[aâ]ğıd|not(?:u|un|unu)?(?!\p{L})|mektup|mektub|fotoğraf|zarf)`, KURU_KAP = K.u`(?<!\p{L})(?:kutu|sandı[kğ]|çekmece|dolab|dolap|çanta|cep|ceb|zarf|defter|kitap|kitab|albüm|cüzdan|şişe|bez|kumaş|örtü|kurdele)\p{L}*[ıiuü]n\s+(?:içi|dibi)`;
/** Sulu yiyeceğin içinden kuru kâğıt çıkaran olay ya da söz; yoksa "". */
export const yiyecektenKagit = (konu, sozler) => {
  const hepsi = (sozler || []).map((x) => String(x || "")), k = String(konu || "").toLocaleLowerCase("tr");
  return !SULU_YIYECEK.test(`${k} ${hepsi.join(" ").toLocaleLowerCase("tr")}`) || ICINDEN_KAGIT.test(k) ? "" : hepsi.find((x) => { const t = x.toLocaleLowerCase("tr"); return ICINDEN_KAGIT.test(t) && !KURU_KAP.test(t) && /(?<!\p{L})(?:kapa[kğ]|kavanoz|reçel|marmelat|turşu|çorba|yoğurt|pekmez|salça|kase|kâse|bal(?:ın|ı)?(?!\p{L}))/u.test(t); }) || "";
};
// "Çünkü köpek dedesinin çocukluktan kalan tek hatırasıydı" (248. deneme): köpek, kedi on beş yıl yaşar, yaşlı birinin çocukluğundan kalamaz. Kaplumbağa, fotoğraf, oyuncak kalır.
const KISA_OMURLU = K.u`(?<!\p{L})(?:köpe[kğ]|kedi|tavşan|horoz|tavu[kğ]|keçi|kuzu|koyun)(?!\p{L}*\s+(?:oyunca|biblo|heykel|resm|resim|fotoğraf|figür|maske))\p{L}*`, YASLI_KISI = K.u`(?<!\p{L})(?:dede|nine|büyükbaba|büyükanne|babaanne|anneanne|yaşlı|ihtiyar)\p{L}*`, COCUKLUGUNDAN = K.u`(?<!\p{L})(?:çocuklu[kğ]\p{L}*\s+(?:\p{L}+\s+)?(?:kalan|kalma|beri|hatıra|yadig[aâ]r)\p{L}*|(?:otuz|kırk|elli|altmış|yetmiş)\s+(?:yıldır|yıldan\s+beri)\s+(?:\p{L}+\s+)?(?:yanında|dostu|yoldaşı|arkadaşı)\p{L}*|(?:otuz|kırk|elli|altmış|yetmiş)\s+(?:yıllık|yaşındaki)\s+(?:köpe[kğ]|kedi))`;
/** Kısa ömürlü hayvanı yaşlı birinin çocukluğundan bugüne getiren söz; yoksa "". */
export const cocukluktanHayvan = (konu, sozler) => {
  const k = String(konu || "").toLocaleLowerCase("tr");
  return COCUKLUGUNDAN.test(k) ? "" : (sozler || []).map((x) => String(x || "")).find((x) => { const t = x.toLocaleLowerCase("tr"); return KISA_OMURLU.test(t) && COCUKLUGUNDAN.test(t) && YASLI_KISI.test(`${t} ${k}`) && !/(?<!\p{L})(?:gibi|benze|tasma|resm|fotoğraf|oyunca)/u.test(t); }) || "";
};
// "Aslında ağır çuvalın altına sakladığı şey antik bir mühür değil, köpeğin yatağıydı" (49 ve 249. denemeler): adam mühürlü sandığı iki sahne boyunca gözümüzün önünde kendi eliyle örttü. Gördüğümüz eşya finalde başka bir şeye
// dönüşmez; filmi izleyen kandırıldığını düşünür. Kutuyu açıp umduğunu bulamayan, başkasının sakladığını bulan kalır.
const SAKLANMIS = K.u`(?<!\p{L})(?:sakla|gizle|altında|altına|içinden|içindeki|örttü|gömdü)`, YERINE_CIKAN = K.u`(?<!\p{L})(\p{L}{4,})\s+(?:değil|yerine)(?!\p{L})`, ELIYLE_SAKLAR = K.u`(?<!\p{L})(?:gizle|sakla|göm(?:er|üyor|dü|üp)|ört(?:er|üyor|tü|üp)|(?:üzerine|üstüne)\s+(?:\p{L}+\s+)?(?:çek|ört|ser)|üzerini\s+(?:\p{L}+\s+)?(?:ört|kapat)|altına\s+(?:\p{L}+\s+){0,2}?(?:it|sok|koy|yerleştir|sığın)|tamamen\s+kapat)`;
/** Kahramanın kendi eliyle sakladığı eşyayı finalde başka bir şeye çeviren söz; yoksa "". */
export const saklananDegisir = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").toLocaleLowerCase("tr"), once = (sahneler || []).slice(0, -1).map((x) => kucuk(x?.olay)), son = (sahneler || []).at(-1);
  if (/(?<!\p{L})(?:değil|yerine|dönüş|sihir|büyü)/u.test(kucuk(konu))) return "";
  return [kurgu?.final, son?.olay, son?.seslendirme].map((x) => String(x || "")).find((x) => {
    const t = kucuk(x), ad = t.match(YERINE_CIKAN)?.[1];
    return ad && SAKLANMIS.test(t) && once.some((o) => ELIYLE_SAKLAR.test(o) && new RegExp(`(?<!\\p{L})${ad.slice(0, Math.min(5, ad.length - (ad.length > 4 ? 1 : 0)))}`, "u").test(o));
  }) || "";
};
// Aynı film: konuda ve ilk iki sahnede adı geçmeyen yavru kedi yalnız son sahnede çıktı; izleyici onu kimin koyduğunu, neden orada olduğunu anlamaz. Konunun, önceki bir olayın ya da sözün andığı, ipucunda sesi, patisi, tasması
// duyulup görülen hayvan hazırlanmış sürprizdir, kalır. Oyuncak, biblo, resim canlı değildir.
const SONDAKI_HAYVAN = K.gu`(?<!\p{L})(?<!oyuncak\s)(kedi(?!\s?ot)|köpe[kğ]|kuş(?!a[kğt]|ku|ba[kş])|civciv|tavşan|kuzu|sincap|kirpi|fare|güvercin|serçe|yavru(?:su|lar|ya|yu|nun|sını|sına)?(?!\p{L}))\p{L}*(?!\p{L}*\s+(?:biblo|heykel|oyunca|resm|figür|maske|şeklin|desen))`, HAYVAN_BELIRTISI = K.u`(?<!\p{L})(?:ses|miyav|havla|mırıl|mırıltı|cıvıl|inilti|inle|kanat|pati|pençe|kula[kğ]|kuyru[kğ]|tasma|yuva|yatağ|mama|göz)`, HAYVAN_ANAN = K.u`(?<!\p{L})(?:hayvan|yavru|kedi|köpe[kğ]|kuş(?!a[kğt]|ku)|civciv|tavu[kğ]|horoz|tavşan|kuzu|koyun|sürü|sincap|kirpi|fare|güvercin|serçe|martı|leyle[kğ]|karga|baykuş|kartal|ördek|ördeğ|kaz(?:lar|ı)?(?!\p{L})|yumurta|yuva|ahır|ağıl|kümes|kurt|tilki|ayı|aslan|kaplan|fil(?:i|ler)?(?!\p{L})|eşe[kğ]|at(?:ı|lar)?(?!\p{L})|keçi|inek|ineğ|deve|geyi[kğ]|canavar|ejder|veteriner|çoban|orman|çiftli[kğ])`;
/** Konuda ve önceki sahnelerde izi olmayan hayvanı ilk kez son sahnede çıkaran söz; yoksa "". */
export const sondaCanli = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").toLocaleLowerCase("tr"), s = sahneler || [], son = s.at(-1);
  if (s.length < 2 || HAYVAN_ANAN.test(`${kucuk(konu)} ${s.slice(0, -1).map((x) => `${kucuk(x?.olay)} ${kucuk(x?.seslendirme)}`).join(" ")}`) || HAYVAN_BELIRTISI.test(kucuk(kurgu?.ipucu))) return "";
  return [son?.olay, son?.seslendirme].map((x) => String(x || "")).find((x) => kucuk(x).replace(SONDAKI_HAYVAN, "") !== kucuk(x)) || "";
};
// "Kürekleri çekerken çatlaktan yavru kedi çıkar", "Islak bez, yavru kediyi suyun içinde gizlice koruyor" (canlı clbi6f7x): balıkçı o çatlağa bez tıkamış, üstüne tahta bastırmıştı. Su alan çatlakta, dönen pervanede,
// suyun içinde kedi yaşamaz. Duvardaki, kayadaki, ağaçtaki yarığa sıkışan hayvan kalır; konunun kendisi öyle diyorsa da kalır.
const SU_ALAN = "çatla[kğ]|yarı[kğ]|sızıntı|pervane|çark|dişli", KARA_CANLISI = "kedi|köpe[kğ]|(?:yavru\\s+)?kuş|yavru|civciv|tavşan|bebe[kğ]|çocu[kğ]";
const SIZINTIDA = tembel(() => new RegExp(`(?<!\\p{L})(?:${SU_ALAN})\\p{L}*[dt][ae](?:n|ki)?(?!\\p{L})(?:\\s+içinden)?[^.!?]{0,50}?(?<!\\p{L})(?:${KARA_CANLISI})\\p{L}*[^.!?]{0,40}?(?:çık|görün|bak|baş|kafa|uzan|uzat|atla|kurtul|miyavla|havla)|(?<!\\p{L})(?:${SU_ALAN})\\p{L}*[ıiuü]n\\s+içinden[^.!?]{0,50}?(?<!\\p{L})(?:${KARA_CANLISI})|(?<!\\p{L})(?:${KARA_CANLISI})\\p{L}*[^.!?]{0,40}?(?<!\\p{L})(?:${SU_ALAN})\\p{L}*(?:[dt][ae]n|[ıiuü]n\\s+içinden)[^.!?]{0,30}?(?:çık|görün|bak|baş|uzat|atla)`, "u"));
const SUDA_KORUNAN = K.u`(?<!\p{L})(?:kedi|köpe[kğ]|(?:yavru\s+)?kuş|civciv|tavşan|bebe[kğ])\p{L}*\s+(?:\p{L}+\s+)?(?:suyun\s+(?:içinde|altında)|suda)\s+(?:\p{L}+\s+)?(?:koru|sakla|gizle|uyu|ısıt|bekle|barın)|(?:suyun\s+(?:içinde|altında))\s+(?:\p{L}+\s+){0,2}?(?:kediyi|köpeği|yavruyu|kuşu|bebeği)\s+(?:\p{L}+\s+)?(?:koru|sakla|gizle|ısıt)`;
const KARADAKI_YARIK = K.u`(?<!\p{L})(?:duvar|kaya|sütun|ağa[cç]|toprak|zemin|taş|buz|mağara|enkaz|yıkı[kn]|çatı|tavan|kapı)`, SU_TASITI = K.u`(?<!\p{L})(?:kayı[kğ]|tekne|sandal|gemi|sal(?!on|l|d)|bot|baraj|boru|su\s+al|sızıntı|pervane|çark)`;
/** Su alan çatlaktan, dönen pervaneden canlı çıkaran ya da kara hayvanını suyun içinde barındıran söz; yoksa "". */
export const sizintidaCanli = (konu, kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").toLocaleLowerCase("tr"), k = kucuk(konu);
  if (new RegExp(`(?<!\\p{L})(?:${KARA_CANLISI})`, "u").test(k)) return "";
  const film = `${k} ${(sahneler || []).map((x) => kucuk(x?.olay)).join(" ")}`;
  return [kurgu?.final, ...(sahneler || []).flatMap((x) => [x?.olay, x?.seslendirme])].map((x) => String(x || "")).find((x) => { const t = kucuk(x); return SUDA_KORUNAN.test(t) || (SIZINTIDA.test(t) && SU_TASITI.test(film) && !KARADAKI_YARIK.test(t)); }) || "";
};
// "En büyük odunları kardeşinin üzerine battaniye niyetine sermişti" (257. deneme): odun, taş, demir kimseyi ısıtmaz, üstüne konan kişiyi ezer. Dal, yaprak, saman, kar ve kül örter; "battaniyenin üstüne taş koyar" da başka iştir.
const SERT_MADDE = "(?<!\\p{L})(?:odun|kütü[kğ]|kalas|tahta|tuğla|taş|kaya|demir|metal|çelik|cam|kömür)(?:lar|ler)?(?:[ıiuü]|[ıiuü]n[ıiuü]|[yn][ıiuü])(?!\\p{L})", ORTU_SOZU = "(?<!\\p{L})(?:battaniye|yorgan|örtü|palto|şal|mont|ceket|kazak)\\s+(?:gibi|niyetine|yerine|olarak)(?!\\p{L})", INSAN_USTU = "(?<!\\p{L})(?:kardeş|çocu[kğ]|kız|oğl|anne|baba|dede|nine|kadın|adam|torun|bebe[kğ]|köpe[kğ]|kedi|yavru|yolcu|arkadaş|eş)\\p{L}*\\s+(?:üzerine|üstüne)", KAPLAMAZ = "(?!\\s+(?:kapla|sar|ört)\\p{L}*)", arasiSoz = (n) => `,?\\s+(?:\\p{L}+,?\\s+){0,${n}}?`; // "Kar taşları örtü gibi kaplar": örten kardır, taş değil
const SERT_ORTU = tembel(() => new RegExp(`${SERT_MADDE}${arasiSoz(5)}${ORTU_SOZU}${KAPLAMAZ}|${ORTU_SOZU}${KAPLAMAZ}${arasiSoz(3)}${SERT_MADDE}|${SERT_MADDE}${arasiSoz(2)}${INSAN_USTU}${arasiSoz(2)}${ORTU_SOZU}|${SERT_MADDE},?\\s+(?:(?!at|koy|ver|aç|yak)\\p{L}+\\s+){0,2}?${INSAN_USTU}\\s+(?:(?:özenle|yavaşça|dikkatle|sıkıca|bir\\s+bir|tek\\s+tek)\\s+)?(?:ört|ser(?!in|t))|${INSAN_USTU}${arasiSoz(3)}${SERT_MADDE}${arasiSoz(2)}(?:ört|ser(?!in|t))`, "u"));
/** Odunu, taşı, demiri birinin üstüne örtü diye seren söz; yoksa "". */
export const sertOrtu = (kurgu, sahneler) => [kurgu?.final, kurgu?.ipucu, ...(sahneler || []).flatMap((x) => [x?.olay, x?.seslendirme])].map((x) => String(x || "")).find((x) => SERT_ORTU.test(x.toLocaleLowerCase("tr"))) || "";
// "Kuş yuvasını korumak için dalgalara göğüs geriyordu" diyen filmin sonunda balıkçı boş kafesi yuvanın yanına bırakıp kaldı (261. deneme): yuva hâlâ suyun önündedir. Korunan şey alınır, örtülür, içine konur ya da taşınır.
const KORUNAN = K.gu`(?<!\p{L})(\p{L}{3,}?)(?:[yns]?[ıiuü]|[ıiuü]n[ıiuü])\s+(?:koru|kurtar)(?:mak|maya|mayı|yor|du|dı)`;
const YANINA_BIRAKIR = K.u`(?<!\p{L})(?:yanına|önüne|kenarına|dibine|yakınına)\s+(?:\p{L}+\s+){0,2}?(?:bırak|koy|kon|otur|çök|uzan)`;
const KORUR_ISI = K.u`(?<!\p{L})(?:ört|sar(?!s)|kaldır|kucak|taşı(?!n(?:\s|$))|içine|üstüne|üzerine|siper|kapat|çıkar|alır|alıp|alarak|alıyor|çek|götür|bağla|yerleştir|set|duvar)`;
/** Korunduğu söylenen şeyin son olayda olduğu yerde kaldığı söz; yoksa "". */
export const korunanYerinde = (kurgu, sahneler) => {
  const kucuk = (x) => String(x || "").toLocaleLowerCase("tr"), son = sahneler?.at(-1), olay = kucuk(son?.olay);
  if (!YANINA_BIRAKIR.test(olay) || KORUR_ISI.test(olay)) return "";
  const canli = new RegExp(`^(?:${CANLI_KOKU}|hayvan|aslan|ayı|insan|anne|baba|dost|ağa[cç]|fida|çiçe|filiz|tohu|ekin?$|bitki|orma|bahçe)`, "u"), adlar = [...kucuk(`${kurgu?.final || ""}. ${son?.seslendirme || ""}`).matchAll(KORUNAN)].filter((m) => !canli.test(m[1])).map((m) => m[1].slice(0, Math.max(3, m[1].length - 1)));
  // "Köpeği kurtarmak için koştu", sonda köpeğin yanına çöküyor: kurtulmuş canlının yanında durulur. Ağaç ve fidan da örtülüp taşınmaz, dibine su dökülür. Daha önce alınan, örtülen, taşınan şey de artık güvendedir.
  const once = (sahneler || []).slice(0, -1).map((x) => kucuk(x?.olay));
  return adlar.filter((ad) => !once.some((x) => new RegExp(`(?<!\\p{L})${ad}\\p{L}*\\s+(?:\\p{L}+\\s+){0,4}?(?:ört|sar|kaldır|kucakla|taşı|çıkar|al(?:ır|ıp|arak|ıyor)|çek|götür|kapat|bağla)`, "u").test(x))).some((ad) => new RegExp(`(?<!\\p{L})${ad}\\p{L}*\\s+(?:hemen\\s+)?(?:yanına|önüne|kenarına|dibine|yakınına)(?!\\p{L})`, "u").test(olay)) ? String(son.olay) : "";
};
// "Kendi evinin çatısındaki köpeğini kurtarmak için merdiveni kullanmıştı!" (94. deneme): bütün film boyunca köpek buzun üstündeydi. Söz, gördüğümüz canlıyı
// hiçbir sahnede ve konuda olmayan başka bir yere koyuyorsa izleyici filmi anlamaz.
const YER_KOKU = "çatı|kuyu|bodrum|mahzen|ağa[cç]|uçurum|nehir|nehr|dere|mağara|tünel|köprü|kule|gemi|tekne|ahır|bahçe|ev(?!r|l)|soka[kğ]|orman|dağ|tepe|çukur|kafes|göl|deniz|kıyı|iskele|çöl|barına[kğ]|hastane|okul|değirmen|buz|enkaz|vagon|asansör";
const CANLI_KOKU = "köpe[kğ]|kedi|yavru|kuş|kurt|tilki|keçi|kuzu|eşe[kğ]|çocu[kğ]|kız(?!ıl|gın|ak)|bebe[kğ]|torun|kardeş|adam|kadın|dede|nine";
const YERDEKI_CANLI = tembel(() => new RegExp(`(?<!\\p{L})(${YER_KOKU})\\p{L}{0,8}[dt][ae]ki\\s+(?:\\p{L}+\\s+){0,2}?(${CANLI_KOKU})\\p{L}*`, "gu"));
const YERI_BELLI = (canli) => new RegExp(`(?:[dt][ae]|üst(?:ün)?de|üzerinde|içinde|dibinde)ki\\s+(?:\\p{L}+\\s+){0,2}?(?:${canli})`, "u");
/** Sözde yeri değişen canlıyı koyduğu yer ve canlı; yoksa null. */
export const yeriDegisen = (konu, sahneler) => {
  const kucuk = (x) => String(x || "").toLocaleLowerCase("tr"), gorunen = [konu, ...(sahneler || []).map((x) => x?.olay)].map(kucuk).join(" ");
  for (const soz of (sahneler || []).map((x) => String(x?.seslendirme || ""))) {
    for (const [, yer, canli] of kucuk(soz).matchAll(YERDEKI_CANLI)) {
      const kok = canli.replace(/[kğ]$/, "[kğ]");
      if (!new RegExp(`(?<!\\p{L})${yer.replace(/[kğ]$/, "[kğ]").replace(/[cç]$/, "[cç]")}`, "u").test(gorunen) && YERI_BELLI(kok).test(gorunen)) return { soz, yer };
    }
  }
  return null;
};
// "Eşek samanı yukarıdaki küçük bir yavruya götürür" (100. deneme): hangi hayvanın yavrusu olduğunu film hiç söylemiyor, kareyi çizen model de izleyici de bilemez.
const YAVRU_TR = "kedi|köpe[kğ]|kuş|ayı|kurt|tilki|aslan|kaplan|fil|fok|geyi[kğ]|ceylan|keçi|kuzu|koyun|inek|ine[kğ]|at(?!\\p{L})|eşe[kğ]|deve|maymun|penguen|balina|yunus|kaplumbağa|kartal|baykuş|leyle[kğ]|ejderha|dinozor|tavşan|sincap|kirpi|su samuru|panda|timsah|yılan|ördek|kaz(?!\\p{L})|martı|karga|serçe|güvercin|puma|leopar|domuz|zürafa|goril|canavar|robot|yaratı[kğ]";
const BIR_YAVRU = K.u`(?<!\p{L})(?:bir|aç|minik|küçük|yalnız|öksüz|üşüyen|titreyen)\s+yavru(?:y[ua]|nun|yla|da|dan)(?!\p{L})`;
const YAVRUSU_BELLI = tembel(() => new RegExp(`(?<!\\p{L})yavru(?:su|ları|cu[kğ])\\p{L}*|(?<!\\p{L})(?:yavru|anne|bebek)\\s+(?:\\p{L}+\\s+)?(?:${YAVRU_TR})|(?<!\\p{L})(?:sıpa|tay(?!\\p{L})|buza[kğ]|oğla[kğ]|kuzu|civciv|enik|eni[kğ]|mala[kğ])`, "u"));
/** Türü hiç söylenmeyen yavrunun geçtiği cümle; yoksa "". */
export const adsizYavru = (konu, sahneler) => {
  const kucuk = (x) => String(x || "").toLocaleLowerCase("tr"), hepsi = (sahneler || []).flatMap((x) => [x?.olay, x?.seslendirme]).map((x) => String(x || ""));
  return YAVRUSU_BELLI.test([konu, ...hepsi].map(kucuk).join(" ")) ? "" : hepsi.find((x) => BIR_YAVRU.test(kucuk(x))) || "";
};
// "Laennec tahtadan bir parça kullanarak dinleme aletini oluşturur" (183. deneme): karede hâlâ kâğıt rulo vardı, filmin sonu görünmüyordu. Hangi maddeden ne yapıldığını söyleyen olayın maddesi karede de geçer.
const YAPILAN = [
  ["(?:tahta|ahşap|odun)[dt]an", K.i`\bwood|\btimber|\bplank|\blog\b|\bcarv`, "tahtadan", "wooden"], ["taştan|mermerden", K.i`\bston[ey]|\bmarble|\brocks?\b|\bboulder`, "taştan", "stone"], ["(?:demir|çelik|bakır|tunç)[dt]en|bakırdan|tunçtan", K.i`\biron|\bsteel|\bmetal|\bcopper|\bbronze`, "metalden", "metal"],
  ["k[aâ]ğıttan|kartondan", K.i`\bpaper|\bcardboard|\bparchment`, "kâğıttan", "paper"], ["kardan", K.i`\bsnow`, "kardan", "snow"], ["buzdan", K.i`\bic[ey]\b`, "buzdan", "ice"], ["kumdan", K.i`\bsand`, "kumdan", "sand"], ["çamurdan|kilden", K.i`\bclay|\bmud`, "kilden", "clay"], ["hamurdan", K.i`\bdough|\bpastry|\bbread`, "hamurdan", "dough"],
].map(([t, e, ad, en]) => [tembel(() => new RegExp(`(?<![a-zçğıöşü])(?:${t})\\s+(?:[a-zçğıöşü]+\\s+){0,7}?(?:yap(?!ış|rak|ıl)|oy(?!un|n)|yont|oluştur|üret|ör(?!t)|yoğur|biçimlen|kes(?!il))[a-zçğıöşü]*`, "u")), e, ad, en]);
/** Bir maddeden bir şey yapılan ama o maddenin karede geçmediği ilk sahne: { no, ad, en }; yoksa null. */
export const yapilanMadde = (sahneler) => {
  for (const [i, x] of (sahneler || []).entries()) {
    const olay = String(x?.olay || "").toLocaleLowerCase("tr"), m = olay && x?.prompt && YAPILAN.find(([t, e]) => t.test(olay) && !e.test(x.prompt));
    if (m) return { no: i + 1, ad: m[2], en: m[3] };
  }
  return null;
};
// "Ahmet bahçede söğüt dallarından bir sepet örüyor!" (2 Ocak 09:00): eşyanın tek tarifi bitmiş hâlini anlatır, ilk karede sepet kulpuyla birlikte hazırdı, adam yanında dal tutuyordu. Yapıldığı sahnenin
// olayında eşya durumuyla anılır ("He weaves the half-woven basket"); tarif her sahnede tek kalır, yarım hâlini ve kendi resmini kare kodu (video/otonom_yarim.py) bu sözden kurar.
// [eşya, işin İngilizcesi, durumu, işin Türkçesi, gereken malzeme]
const YAPIM = [
  ["basket|hamper|creel", "weav\\w+|braid\\w*|twist\\w*|plait\\w*|interlac\\w+", "half-woven", "sepet\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?ör(?!t)"],
  ["scarf|sweater|jumper|cardigan|socks?|mittens?|gloves?|beanie|hat|shawl|blanket|vest|booties", "knit\\w*|crochet\\w*", "half-knitted", "(?:atkı|kazak|kazağ|çorap|çorab|bere|eldiven|şal|battaniye|hırka|yele[kğ]|pati[kğ])\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?ör(?!t)"],
  ["rug|carpet|kilim|tapestry", "weav\\w+|knot(?:s|ting)", "half-woven", "(?:halı|kilim)\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?(?:doku(?!n)|ilmek)"],
  ["sword|knife|blade|horseshoe|axe|ploughshare", "forg(?:es?|ing)|hammer(?:s|ing)", "half-forged", "(?:kılı[cç]|bıça[kğ]|nal|balta)\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?döv", "\\banvil|\\bforge\\b|\\bglowing|\\bred-hot"],
  ["vase|jug|bowl|pot|pitcher|cup|mug|jar", "shap(?:es?|ing)|mou?ld(?:s|ing)|throw(?:s|ing)|form(?:s|ing)|spin(?:s|ning)", "half-shaped", "(?:çömle[kğ]|testi|vazo|kâse|kase|kup[ae])\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?(?:yoğur|biçim|şekil)", "\\bclay|\\bpotter"],
  ["boat|cart|raft|birdhouse|chair|table|cradle|bench|shelf|cabinet|sled|ladder|glider", "build(?:s|ing)|assembl(?:es|ing)|construct(?:s|ing)|nail(?:s|ing)", "half-built", "(?:tekne|kayı[kğ]|araba|sal|kuş evi|kuş yuvası|sandalye|masa|beşi[kğ]|kıza[kğ]|merdiven)\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?(?:inşa|çak|yap(?:ıyor|ar(?!ken\\s+\\p{L}+\\s+yıkıl)|maya|arken))"],
  ["dress|coat|shirt|gown|quilt|jacket|suit|costume|doll|flag|curtain", "sew(?:s|ing)|stitch(?:es|ing)", "half-sewn", "(?:elbise|palto|gömle[kğ]|gelinli[kğ]|yorgan|ceket|kostüm|bebe[kğ]|bayra[kğ]|perde|mont)\\p{L}*\\s+(?:\\p{L}+\\s+){0,3}?dik(?!ka|il)"],
  ["bird|horse|figure|figurine|spoon|flute|statue|statuette|sculpture|toy|boat|doll|puppet|bowl|cane|staff|mask|bear|cat|dog|angel|top", "carv(?:es|ing)|whittl(?:es|ing)|chisel(?:s|ing)|sculpt(?:s|ing)", "half-carved", "(?:yont|oy(?:uyor|ar(?!a)|up|arak|maya))", "\\bwood|\\bpine|\\boak|\\bwalnut|\\bstone|\\bmarble|\\bolive"],
].map(([ad, is, hal, tr, madde]) => ({ ad: tembel(() => new RegExp(`\\b(?:${ad})$`, "i")), is, hal, tr: tembel(() => new RegExp(`(?<!\\p{L})${tr}`, "u")), madde: madde && tembel(() => new RegExp(madde, "i")) }));
const YAPIM_BITTI = K.i`\b(?<!half[- ])(?:finish(?:es|ed|ing\s+touch\w*)|complet(?:es|ed|ing)|ties?\s+off|(?:final|last)\s+(?:[\w-]+\s+)?(?:knot|stitch|row|twig|nail|stroke|cut|loop|piece|thread|board|plank|touch))\b`, YAPIM_BITTI_TR = K.u`(?<!\p{L})(?:tamamla|bitir|bitmiş|biten|bitince|son\s+(?:\p{L}+\s+)?(?:düğüm|ilme[kğ]|çivi|dal|dikiş|parça|tahta|sıra))`;
const TAMIR_ISI = K.iu`\b(?:torn|tear|ripped?|rips|patch\w*|holes?|mend\w*|repair\w*|fix(?:es|ing)|broken|crack\w*|restor\w*)\b|(?<!\p{L})(?:yırt|sökül|onar|tamir|yama(?!ç)|kırık|deli[kğ])`;
const yapilanAd = (ad) => String(ad || "").replace(/^(?:the|an?|his|her)\s+/i, "").replace(/\b(?:half-\w+|unfinished|finished|(?:hand-?)?(?:woven|knitted|carved|made|sewn|built))\s+/gi, "").trim();
/** Ana eşyanın yapıldığı sahnelerdeki durumu ("half-woven"); öteki sahnelerde "". Son sahnede ve bittikten sonra eşya hep bitmiştir. Ne adı ne işi İngilizcesinde geçen sahne de boş kalır. */
export const yapilanHal = (nesne, sahneler) => {
  const ad = yapilanAd(nesne?.ad), tarif = String(nesne?.tarif || ""), isin = (sahneler || []).map(() => "");
  const turler = YAPIM.filter((y) => y.ad.test(ad));
  if (!turler.length || isin.length < 2) return isin;
  const son = ad.split(/\s+/).at(-1);
  for (const [i, x] of sahneler.slice(0, -1).entries()) {
    const m = String(x?.prompt || ""), olay = String(x?.olay || "").toLocaleLowerCase("tr");
    const y = turler.find((t) => (!t.madde || t.madde.test(`${ad} ${tarif} ${m}`)) && (t.tr.test(olay) || new RegExp(`\\b(?:${t.is})\\s+(?:together\\s+)?(?:the|an?|his|her|its)\\s+(?:[\\w-]+\\s+){0,3}?${son}\\b`, "i").test(m) || (new RegExp(`\\b(?:${t.is})\\b`, "i").test(m) && new RegExp(`\\b${son}(?:['’]s)?\\s+(?:shape\\s+)?(?:slowly\\s+)?(?:takes|taking)\\s+(?:form|shape)|\\b(?:form|shap|mak|creat)(?:s|es|e|ing)\\s+(?:the|an?|his|her)\\s+(?:[\\w-]+\\s+){0,2}?${son}\\b`, "i").test(m))));
    const anilir = new RegExp(`\\b${son}\\b`, "i").test(m);
    if (TAMIR_ISI.test(`${tarif} ${olay}`) || (!y && anilir) || YAPIM_BITTI.test(m) || YAPIM_BITTI_TR.test(olay)) break;
    if (y && (anilir || new RegExp(`\\b(?:${y.is})\\b`, "i").test(m))) isin[i] = y.hal;
  }
  return isin;
};
/** Sahne metninde eşyanın ilk anıldığı yere durumunu yazar: "forms the tiny basket" → "forms the tiny half-woven basket". Adı geçmiyorsa metin olduğu gibi kalır. */
export const yarimYaz = (metin, nesneAdi, hal) => {
  const ad = yapilanAd(nesneAdi), son = ad.split(/\s+/).at(-1);
  if (!hal || !son) return metin;
  return metin.replace(new RegExp(`(?:\\b(an?)\\s+)?(?:\\b(?:half-\\w+|unfinished)\\s+)?\\b(${ad}|${son})\\b(?!-|\\s+(?:maker|weaver|shop|shed|house|leg|factory)s?\\b)`, "i"), (_, tek, isim) => `${tek ? `${tek[0]} ` : ""}${hal} ${isim}`);
};
// "Eski evi boşaltırken, kadın her çentiğe dokunarak duraksadı!" ilk sözdü, kadın ilk karede boş odada yürüyordu; çentik ancak son sahnede görünüyor (345. deneme). "Goblin dev çarkı döndürerek ..." derken karede kertenkele koşuyordu (285).
// Sözün anlattığı elle yapılan iş kendi olayında yok, sonraki bir olayda varsa söz görüntünün önüne geçmiştir. Olumsuz, koşullu ve gelecekteki iş merak sözüdür, sayılmaz.
const EL_ISI = ["dokun", "vur", "fırlat|savur", "tırman", "çevir|döndür", "kucağ", "kaz", "göm", "bağla", "çöz", "yırt", "kes", "kaldır", "indir", "kapat", "yak", "söndür", "dök", "topla", "yapıştır", "çak", "öp", "ısır"];
const ISI_ANLATIR = birKez(() => EL_ISI.map((k) => [new RegExp(`(?<!\\p{L})(?:${k}${k === "kucağ" ? "ına\\s+al" : ""})(?:ı|i|u|ü|a|e|ar|er|ır|ir|ur|ür)?(?:y?(?:or|ordu)|ıyor(?:du)?|iyor(?:du)?|uyor(?:du)?|üyor(?:du)?|[dt][ıiuü]|arak|erek|yarak|yerek|y?[ıiuü]p|r|rken|yor(?:du)?)(?!\\p{L})`, "u"), new RegExp(`(?<!\\p{L})(?:${k})`, "u")]));
const sozKokleri = (x) => String(x || "").toLocaleLowerCase("tr").split(/[^\p{L}]+/u).filter((w) => w.length >= 5).map((w) => w.slice(0, 5).replace(/[kğ]$/, "k"));
/** Kendi olayında olmayan, sonraki olayda yapılan işi anlatan ilk söz: { soz, no, olay }; yoksa null. */
export const erkenSoz = (sahneler) => {
  const d = (sahneler || []).map((x) => ({ soz: String(x?.seslendirme || ""), olay: String(x?.olay || "").toLocaleLowerCase("tr") }));
  for (let i = 0; i < d.length - 1; i++) {
    const soz = d[i].soz.toLocaleLowerCase("tr"), isler = ISI_ANLATIR().filter(([anlatir, kok]) => anlatir.test(soz) && !kok.test(d[i].olay));
    if (!isler.length) continue;
    const gorulen = new Set(d.slice(0, i + 1).flatMap((x) => sozKokleri(x.olay))), anilan = sozKokleri(soz);
    const j = d.findIndex((x, k) => { if (k <= i) return false; const o = new Set(sozKokleri(x.olay)), ortak = anilan.filter((w) => o.has(w)); return ortak.some((w) => !gorulen.has(w)) || (ortak.length && isler.some(([, kok]) => kok.test(x.olay))); });
    if (j > i) return { soz: d[i].soz, no: i + 1, olay: sahneler[i].olay };
  }
  return null;
};
// "The needle pierces the cobalt blue linen", "The cyan thread bites into the torn silk" (2 Ocak 09:00, sepetin dalları kimse yokken havada uçtu): kişisiz yakın planda elle tutulan eşya kendi kendine iş yapınca klip onu uçurur.
// Kendi düşen, sallanan, gerginlikle sıkışan, makineye ya da rüzgâra bağlı olan eşya dışarıdadır.
const ELDE_OYNAR = "needles?|tweezers|scissors|pliers|knife|chisel|pencil|pen|quill|(?:paint)?brush|spoon|ladle|hammer|mallet|screwdriver|wrench|clamp|bow(?:\\s+hair)?|matchstick|chalk|key|photo(?:graph)?|letter|envelope|(?:post)?card|bone|stick|twigs?|willow\\s+(?:twigs?|branch(?:es)?|strands?|shoots?)|reeds?|straws?|coin|button|screw|gear|(?:metal|wooden|glass)\\s+piece", BEZ_IP = "cloth|rag|handkerchief|bandage|ribbon|thread|yarn|string|lace|cord|rope|turban|scarf";
const KENDI_OYNAR = tembel(() => new RegExp(`^(the|an?|one|two|three|several|thin|long|slender|pliable|soft)\\s+((?:[\\w'’-]+\\s+){0,8}?(?:(${ELDE_OYNAR})|(${BEZ_IP})))\\s+((?:\\w+ly\\s+)?(?:strik|hit|pierc|bit|scrap|press|slid|brush|grip|weav|stitch|loop|wrap|ti|knot|pass|slip|push|pok|stab|cut|slic|carv|shav|tap|knock|rub|wip|polish|turn|twist|fly|fli|glid|stir|click|scratch|interlac|braid|mov|sweep|fold|unfold|pinch|lock|slot|dab)(?:es|s|e)?)(?=\\s)`, "i"));
const OYNATAN = K.i`\b(?:hands?|fingers?|fingertips?|thumbs?|fists?|palms?|knuckles?|arms?|elbows?|knees?|foot|feet|boots?|shoes?|heels?|hoo(?:f|ves)|paws?|claws?|talons?|beak|teeth|lips?|mouth|wind|gusts?|breeze|gale|storm|draft|water|waves?|current|torrent|rain|flood|tide|flames?|fire|blast|explosion|magnet\w*|compass|clock|dial|gauge|watch|machine|engine|loom|wheel|weight|strain|tension|taut|tight(?:ly)?|drop(?:s|ping)|fall(?:s|ing|en)?|floats?|magic\w*|his|her|he|she|man|woman|boy|girl|child)\b`;
const KENDI_GELIR = K.i`^\s+(?:(?:out|in|inside)\s+)?(?:from\s+)?(?:under|beneath|below|underneath|through|between|out\s+of|from)\s+(?:the|an?|its|old|two)\s+(?:[\w-]+\s+){0,3}?(?:door|gate|slot|mailbox|gap|crack|threshold|pages?|book|drawer|folds?|envelope|pocket|roof|ceiling|shelf)\b`;
/** Kişisiz yakın planın hareketini onu yapan ele bağlar: "The needle pierces the linen." → "Fingers hold the needle as it pierces the linen." Elle tutulan eşya kendi oynamıyorsa metin olduğu gibi kalır. */
export const eleVer = (ara) => {
  const [ilk, ...gerisi] = String(ara || "").split(/(?<=[.!?])\s+/), m = !OYNATAN.test(ilk) && ilk.match(KENDI_OYNAR);
  // Kapının altından gelen mektubu dışarıdan iten görünmez, sayfaların arasından kayan resmi kimse çekmez; dönen dişli saatin içindedir, yalnız yuvasına oturtulan dişliyi parmak tutar (denetim, #1153).
  if (!m || KENDI_GELIR.test(ilk.slice(m[0].length)) || (/\bgear$/i.test(m[2]) && !/^\s+(?:\w+\s+){0,2}?(?:into|onto)\b/i.test(ilk.slice(m[0].length)))) return ara;
  const [hepsi, art, ad, , bez, is] = m, cok = /(?:[^s]s|scissors|tweezers|pliers|branches)$/i.test(ad), [, parca, sahibi] = ad.match(/^(.+?)\s+of\s+((?:the|an?)\s+.+)$/i) || [], ne = sahibi || `${art.toLowerCase()} ${ad}`;
  const el = bez && /^(?:\w+ly\s+)?(?:slid|brush|fl[iy]|weav|wrap|ti|knot|loop|pass|slip|bit|stitch|braid|interlac)/i.test(is) ? "A hand pulls" : bez ? "A hand holds" : "Fingers hold";
  return [`${el} ${ne} as ${parca ? `its ${parca}` : cok ? "they" : "it"} ${is}${ilk.slice(hepsi.length)}`, ...gerisi].join(" ");
};
// Denetimin isteği (2 Ocak): "the medallion, a round bronze medallion" bütün sahnelerde "the disc", mektup "the paper", kitap "the volume" diye anılırsa tarif hiçbir kareye girmiyordu.
// Adı en az bir sahnede geçen eşyanın ötekilerini kare kodu tamamlar; burada yalnız hiç geçmeyeni aranır.
const ESYA_ESI = birKez(() => [
  // Denetimin 229. turu: alphorn "the horn", yazma kitap "the Gospel of Matthew", "the page", tahta at "the belly" diye anılınca ana eşya hiçbir kareye girmiyordu.
  ["alphorn|alpenhorn", "horn|mouthpiece|instrument"], ["manuscript|codex|psalter|gospel|scripture", "pages?|gospel(?:\\s+of\\s+\\w+)?|parchment|vellum|book|manuscript|volume|codex|psalter"], ["(?:wooden|toy|tin|clay|rocking|carved|clockwork|stuffed|model|paper)\\s+(?:horse|bear|duck|dog|cat|lion|elephant|bird|rabbit|dragon|ram|bull|camel)", "belly|toy|figure|figurine|carving"],
  ["amulet|necklace|pendant|medallion|locket|talisman|medal|brooch", "amulet|necklace|pendant|medallion|locket|talisman|charm|jewel|dis[ck]|chain"], ["letter|telegram|postcard|note", "paper|envelope|message|note|page|sheet"], ["book|diary|journal|notebook|album|manuscript|atlas|ledger|tome", "book|diary|journal|notebook|volume|tome|pages"],
  ["map|scroll|parchment", "map|scroll|parchment|paper|sheet|chart"], ["photo|photograph|picture|portrait", "photo|photograph|picture|portrait|print|snapshot|image|frame"], ["sword|dagger|katana|saber|sabre|knife|axe|hatchet|scythe|sickle", "blade|weapon"], ["hammer|spear|bow|pistol|rifle|musket", "weapon"],
  ["rope|cord|cable", "rope|cord|line|cable"], ["blanket|quilt|shawl", "blanket|quilt|shawl|cloth|fabric|wool"], ["plant|seedling|sapling|sprout|cactus|bonsai|orchid|tulip|rose|sunflower|daisy|lily|poppy|flower", "plant|sprout|seedling|flower|bloom|blossom|stem|leaf|leaves"], ["blow\\s*pipe", "pipe|rod|tube"], ["bulb|light\\s*bulb", "bulb|lamp"], ["bucket|pail", "bucket|pail"], ["flashlight|headlamp|torch", "flashlight|torch|lamp"], ["lantern|lamp", "lantern|lamp"],
  ["chest|trunk|casket|crate|box", "box|chest|trunk|crate|container"], ["package|parcel|gift|present", "package|parcel|gift|present|box|bundle"], ["apple|orange|pear|peach|mango|pomegranate|melon|watermelon|lemon|fig|plum|tomato", "fruit"], ["violin|cello|guitar|flute|lute|saz|oud|harp|drum|trumpet|accordion|saxophone|horn", "instrument"],
  ["bicycle|bike|motorcycle|motorbike|scooter", "bicycle|bike|motorcycle|motorbike|machine|vehicle"], ["car|truck|tractor|van|bus|taxi", "vehicle|car|truck|van"], ["backpack|satchel|suitcase|briefcase|handbag|purse", "bag|luggage|case|pack"], ["watch|clock", "timepiece|watch|clock"], ["jug|jar|pitcher|amphora|urn|vase|pot", "vessel|jug|jar|pitcher|urn|pot"],
  ["statue|sculpture|figurine|carving|statuette", "statue|sculpture|figurine|carving|statuette|figure"], ["vial|flask|potion|bottle", "vial|flask|potion|bottle"], ["thermos|canteen", "flask|bottle|thermos|canteen"], ["rowboat|canoe|dinghy|sailboat|boat|ship", "boat|vessel|ship"], ["cane|staff|crutch|stick", "cane|staff|stick|crutch"], ["trophy|cup", "trophy|prize"],
  ["carpet|rug", "carpet|rug|kilim"], ["loaf|bread", "loaf|bread"], ["ball", "sphere|orb|ball"], ["coin|gong|plate", "dis[ck]|coin|plate"], ["diamond|ruby|emerald|sapphire|gem|gemstone|crystal|pearl", "gem|jewel|gemstone|crystal|stone"], ["doll|teddy", "toy|doll|teddy"], ["ring", "band"], ["crown", "crown|tiara"], ["radio", "radio|receiver|device"], ["dress|gown", "dress|gown"], ["carabiner|karabiner", "clip|ring|hook|loop"], ["painting|canvas|fresco|mural", "painting|canvas|picture|portrait|fresco|mural"],
].map(([a, es]) => [new RegExp(`\\b(?:${a})$`, "i"), es]));
const MADENI_HARF = K.i`\b(?:lead|metal|iron|brass|bronze|wooden|neon|stone|plastic|block|type|tile|magnet)\b`;
// Resmin, heykelin sahnedeki adı gösterdiği kişidir: "the painting, a half-finished portrait of a young sailor" için "the sailor's unfinished eyes"; "the dragon head" için "the dragon's teeth" (denetimin okuduğu üç film, 2 Ocak).
// Üçüncüsü eşyanın dokusudur: "the carabiner, a scratched blue steel carabiner" için "the scratched metal".
const TASVIR = K.i`\b(?:painting|portrait|drawing|sketch|picture|photo(?:graph)?|image|statue|sculpture|bust|figurine|carving|figure|engraving)\s+(?:of|showing|depicting)\s+(?:an?|the|his|her)\s+(?:(?!(?:of|in|on|with|and|from)\b)[\w-]+\s+){0,3}?([a-z]{3,})(?=\s*(?:[,.;]|$)|\s+(?:in|on|with|and|who|whose|wearing|holding|at|by|from|standing|sitting|looking|painted|carved|made|against)\b)`;
const YONTULU = K.i`^(?:[\w-]+\s+){0,2}?(dragon|lion|eagle|horse|wolf|bear|bull|serpent|snake|tiger|owl|fish|swan|raven|stag|deer|ram|elephant|whale|dolphin|mermaid|angel|unicorn|phoenix|cat|dog|rooster|bird)\s+(?:head|figurehead|mask|statue|carving|figurine|sculpture|puppet|ornament|weathervane|prow|emblem|kite|lantern|brooch|knocker)$`;
const DOKUSU = K.gi`\b(scratched|dented|rusty|rusted|cracked|chipped|worn|polished|tarnished|weathered|carved|engraved|faded|frayed|torn|blue|red|green|yellow|orange|golden|silver|bronze|brass|copper|black|white)\b`;
/** Ana eşyanın sahnede yerine geçen adları ("medallion" için "disc"); kişilerin ve mekânın tarifinde geçen ad sayılmaz. Yoksa null. */
export const esyaninEsi = (ad, tarif, baska) => {
  const harf = /\bletter$/i.test(ad) && MADENI_HARF.test(tarif), es = harf ? null : ESYA_ESI().find(([a]) => a.test(ad))?.[1];
  const temsil = [`${ad}, ${tarif}`.match(TASVIR)?.[1], ad.match(YONTULU)?.[1]].filter(Boolean).map((x) => x.toLowerCase());
  const kalan = [...(es ? es.split("|") : []), ...temsil].filter((x) => !new RegExp(`\\b${x}s?\\b`, "i").test(baska)), doku = [...new Set((tarif.match(DOKUSU) || []).map((x) => x.toLowerCase()))];
  const parca = [kalan.length && `\\b(?:the|this|that|his|her|its|their)\\s+(?:(?!(?:of|in|on|from|with|and|to)\\b)[\\w-]+,?\\s+){0,3}?(?:${kalan.join("|")})\\b(?!\\s+(?:of|box|shop|store|case|stand|table|rack)\\b|-)`,
    doku.length && !harf && `\\bthe\\s+(?:[\\w-]+\\s+)?(?:${doku.join("|")})\\s+(?:metal|steel|wood|stone|glass|brass|iron|bronze|leather|object)\\b(?=\\s*(?:[,.;!]|$)|\\s+(?:in|on|under|against|with|and|as|at|between|is|glints|gleams|glows|shines|catches|reflects|feels|slips|bites|digs|presses|rests|lies|hangs|swings|snaps)\\b)`].filter(Boolean);
  return parca.length ? new RegExp(parca.join("|"), "i") : null;
};
// "Görmeyen atletin rehberi finalde ayağı burkulduğu hâlde ipi bırakmıyor" (366. deneme): ayağı burkulan rehberdir, ama iş emri de hikâye de atletin ayağını burktu. "X'in Y'si ..." konusunda işi yapan Y'dir.
const ILISKI = "rehberi|kızı|oğlu|annesi|babası|dedesi|ninesi|anneannesi|babaannesi|köpeği|kedisi|atı|çırağı|torunu|karısı|eşi|kocası|kardeşi|ablası|abisi|ağabeyi|arkadaşı|dostu|komşusu|öğretmeni|öğrencisi|yardımcısı|şoförü|hizmetçisi|antrenörü|hemşiresi";
const SAHIPLI_OZNE = tembel(() => new RegExp(`^((?:\\p{L}+\\s+){0,3}?)(?!(?:altın|kadın|uzun|yakın|bütün|yalın|gelin|serin|derin|kalın|yarın|düğün|(?:okul|köy|hastane|şehr|mahalle|gemi|sınıf|apartman|saray|ev|dükkan|dükkân|lokanta|takım|ülke|kasaba|ordu|orman|fabrika|benim|senin|onun|bizim|sizin|onların|kim)\\p{L}*)\\s)(\\p{L}{2,}?)(n?[ıiuü]n)\\s+(${ILISKI})\\s+(?=\\p{L})`, "u"));
export const isiYapan = (konu) => {
  const k = String(konu || "").toLocaleLowerCase("tr").replace(/[.!?…"“”]+/g, " ").replace(/\s+/g, " ").trim(), m = k.split(" ").length <= 20 && k.match(SAHIPLI_OZNE);
  if (!m || /\p{L}[ae]n$/u.test(k) || /(?<!\p{L})(?:kaybol|öl(?:dü|ür|üyor|en)|doğ(?:du|ar|uyor)|hakkında|hik[aâ]yesi)/u.test(k.slice(m[0].length))) return null;
  const [, once, kok, ek, kisi] = m;
  return { once, kok, sahibinin: kok + ek, kisi, ad: `${kok}${ek} ${kisi}`, kalan: k.slice(m[0].length) };
};
export const isiSatiri = (konu) => { const x = isiYapan(konu); return x ? `Konudaki işi yapan ve başına o iş gelen "${/^\S+\s$/.test(x.once) ? x.once : ""}${x.ad}"dir, ${x.sahibinin} kendisi değil: kahraman odur, olaylar ve son söz de bunu söyler.\n` : ""; };
// İş emrindeki olay işi sahibine yazdıysa düzelir: "Atletin ayağı burkulur" -> "Atletin rehberinin ayağı burkulur". Konunun baş yarısındaki iş ("savaştan dönen askerin köpeği": dönen askerdir) sahibinde kalır.
export const ozneyiDuzelt = (emir, konu) => {
  const x = emir && isiYapan(konu);
  if (!x) return emir;
  const kokler = (z) => (String(z).toLocaleLowerCase("tr").match(/\p{L}{4,}/gu) || []).map((w) => w.slice(0, 4)), son = new Set(kokler(x.kalan)), bas = new Set(kokler(x.once));
  const iliski = new RegExp(`(?<!\\p{L})${x.kisi === "oğlu" ? "oğ(?:lu|ul)" : x.kisi.replace(/s?[ıiuü]$/u, "").replace(/ğ$/u, "[kğ]")}`, "u"), nin = { a: "ın", ı: "ın", o: "un", u: "un", e: "in", i: "in", ö: "ün", ü: "ün" }[x.kisi.match(/[aıoueiöü]/gu).at(-1)];
  const yalin = new RegExp(`^((?:\\p{L}+\\s+){0,3}?)${x.kok.replace(/ğ$/u, "[kğ]")}n?(?=\\s)`, "u"), iyelik = new RegExp(`^((?:\\p{L}+\\s+){0,3}?)${x.sahibinin}(?=\\s)`, "u");
  let degisti = false;
  const duzelt = (olay) => {
    if (typeof olay !== "string") return olay;
    const z = olay.trim(), k = z.toLocaleLowerCase("tr"), w = kokler(k).filter((a) => a !== x.kok.slice(0, 4));
    if (iliski.test(k) || !w.some((a) => son.has(a)) || w.some((a) => bas.has(a) && !son.has(a) && !x.once.trim().endsWith(k.split(" ")[0]))) return olay;
    const y = iyelik.test(k) ? k.replace(iyelik, `$1${x.ad}n${nin}`) : yalin.test(k) ? k.replace(yalin, `$1${x.ad}`) : k;
    if (y === k) return olay;
    degisti = true;
    return y[0].toLocaleUpperCase("tr") + y.slice(1);
  };
  const olaylar = Array.isArray(emir.olaylar) ? emir.olaylar.map(duzelt) : emir.olaylar, bitis = duzelt(emir.son);
  if (!degisti) return emir;
  const kisiler = Array.isArray(emir.kisiler) ? emir.kisiler : [];
  return { ...emir, ozet: `${String(konu).trim().replace(/[.!\s]+$/u, "").replace(/^\p{L}/u, (z) => z.toLocaleUpperCase("tr"))}.`, olaylar, son: bitis, kisiler: kisiler.some((a) => iliski.test(String(a?.ad || "").toLocaleLowerCase("tr"))) ? kisiler : [{ ad: x.ad, gorunus: "" }, ...kisiler] };
};
// "askerden dönen oğlunu istasyonda tanıyamayan baba" (374. deneme): kahraman babadır, üçüncü olay "Adam diz çöker, ... babanın avcuna usulca bırakır" dedi. Diz çöken oğuldur, çeviren model "the man"i baba sandı:
// "The man kneels ..., placing the old toy into the father's open palm". Genel adla başlayan işte kahraman başka bir hâlde geçiyorsa işi konudaki öteki kişi yapar.
const OTEKI_YAKIN = { "oğl": "Oğlu", "kız": "Kızı", torun: "Torunu", baba: "Babası", anne: "Annesi", dede: "Dedesi", nine: "Ninesi", "kardeş": "Kardeşi", abla: "Ablası", "arkadaş": "Arkadaşı", "komşu": "Komşusu", "öğretmen": "Öğretmeni", "eş": "Eşi", koca: "Kocası", "karı": "Karısı" };
const YAKINI_KONUDA = tembel(() => new RegExp(`(?<!\\p{L})(${Object.keys(OTEKI_YAKIN).join("|")})(?:[ıiuü]|s[ıiuü])(?:n[ıiuü]n?|n[ae]|yl[ae])(?!\\p{L})`, "gu"));
const GENEL_ISCI = K.u`^((?:genç|yaşlı|yabancı|yorgun)\s+)?(adam|kadın|genç|yabancı|asker|çocuk)(?=[\s,])`;
export const otekininIsi = (p, konu) => {
  const k = String(konu || "").toLocaleLowerCase("tr").replace(/[.!?…\s]+$/u, ""), kahraman = k.match(/(?<!\p{L})(baba|anne|dede|nine|abla|usta|öğretmen|kız|oğlan|çocuk|kadın|adam)$/u)?.[1];
  const yakin = [...new Set([...k.matchAll(YAKINI_KONUDA)].map((m) => m[1]))];
  if (!kahraman || yakin.length !== 1 || kahraman.startsWith(yakin[0]) || !Array.isArray(p?.sahneler)) return p;
  const baskaHalde = new RegExp(`(?<!\\p{L})${kahraman.replace(/k$/u, "[kğ]")}(?:n?[ıiuü]n|y?[ae]|y?[ıiuü]|s[ıiuü]n(?:[ıiuü]n?|[ae]))(?!\\p{L})`, "u"), ad = OTEKI_YAKIN[yakin[0]], kendisi = new RegExp(`(?<!\\p{L})${yakin[0]}`, "u");
  let degisti = false;
  const sahneler = p.sahneler.map((s) => {
    const olay = String(s?.olay || "").trim(), x = olay.toLocaleLowerCase("tr"), m = x.match(GENEL_ISCI);
    if (!m || m[2] === kahraman || !baskaHalde.test(x.slice(m[0].length)) || kendisi.test(x)) return s;
    degisti = true;
    return { ...s, olay: ad + olay.slice(m[0].length) };
  });
  return degisti ? { ...p, sahneler } : p;
};
export const ANLASILIR_KURALLARI = () => [GENEL_ESYA, BULUS_KONUSU, JSON.stringify(BULUS_ESYASI()), String(bulusunEsyasi), HERKES_BAKAR, BASKALARI, String(bakanlarGorunur), CIFT_ESYA, String(birTanesi), SONDA_GORULEN, SONDA_GORUR, GORULENI_SOYLER, String(aciklanmayan), SEMSIYESI_ELINDE, SEMSIYE_TUTAR, SEMSIYE_KAPALI, SEMSIYE_KAPALI_TR, String(acikSemsiye), RENK_DEGISEN, String(rengiKalir), KERVAN_ONUNDE, YUKLU_DEVELER, String(kervanBasi), TUTULAN, YAPI_SIFATI, Object.values(TUTULAN_SOYU).join(), String(tutulanYer), DEREYE_DONEN, String(yoldakiSu), IKI_OZNE, EL_ELE, String(ikisiOzne), GEREK_SONU, String(bosGerekce), RENK_OLCUSU, RENK_VERIR, RENGI_OLAN, ESYA_PARCASI, JSON.stringify(SOZE_GIREN), String(sozeGiren), JSON.stringify(OTEKI_YAKIN), YAKINI_KONUDA, GENEL_ISCI, String(otekininIsi), BACAYA_ODUN, BACA_ATESI, String(ocagaOdun), SAHIPLI_OZNE, PERDELI, PENCELI_AYAK, TUYLU_KANAT, String(perdeliAyak), SOL_SAG, String(ikiDuzen), BEBEK_KUCAKTA, KUNDAK, KUNDAK_KALKAR, String(kucaktakiBebek), String(isiYapan), String(isiSatiri), String(ozneyiDuzelt), DENEME_SORUSU, SORU_KONU, YUMUSAK_KOK, String(basarirMi), String(denemeSorusu), SUS_PARCA, String(sargiylaYaz), TASMA, String(TASMA_ADI), String(TASMAYI_TUTAN), String(TASMAYA_UZANAN), String(tasinaninTasmasi), String(INCINEN), String(SARAR_BULUR), String(yaraliHayvan), String(YERI_SOYLEYEN), String(YERIN_KENDISI), String(UCTA_DURAN), String(tekYerde), String(YUZU_BOYAYAN), String(BOYA_GIDEN), String(yuzBoyasi), String(ESYA_ADLARI()), String(ESYA_YOK), String(olaydakiEsya), YARIM_SOZU, String(YARIM_TARIF), String(bitenEsya), String(PATI_IZI), String(bebekIzi), String(SAHIBI_ANILAN), String(ayniTurden), String(kimlerKadrajda), String(otekininCekimi), String(ORADA_OLMAYAN), JSON.stringify(ESYA_ESI().map(String)), String(MADENI_HARF), String(TASVIR), String(YONTULU), String(DOKUSU), String(esyaninEsi), String(SORU_DOLGUSU), String(soruyuYineleyen), String(nedeniSorulan), ELDEKI, String(BELIRSIZ_AD), String(elindekiBaska), String(HATIRA), String(ELDE_BELIRIR), String(NEREDEN_CIKAR), String(eldeBeliren), [...KONU_DURAGI()].join(" "), String(konudanKopuk), KENDI_GELIR, VERIR, ALAN_KISI, TAMAM_IS, JSON.stringify(TAMAM_HALI), String(bitmisHali), YANINDAN_GECEN, String(yanindanGecen), String(ELDE_DURUR), String(ALIR), String(bastanElde), EL_ISI.join(" "), String(ISI_ANLATIR), String(sozKokleri), String(erkenSoz), ILK_ISI, IKINCI_ISI, BAGLI_KALIR, BAGLAR, String(tekIs), ZINCIR_ISI, ZINCIR_SONU, String(zinciriKir), ELDE_OYNAR, BEZ_IP, KENDI_OYNAR, OYNATAN, String(eleVer), TARIFTE_DURUS, TARIFTE_TUTAR, HAYVANIN_BEDENI, String(hayvanTarifi), GORUNUR_IZ, String(gecGorunen), JSON.stringify(YAPIM.map((y) => [y.is, y.hal, y.tr.source, y.ad.source])), YAPIM_BITTI, YAPIM_BITTI_TR, TAMIR_ISI, String(yapilanAd), String(yapilanHal), String(yarimYaz), UZAY_BOSLUGU, GOZLE_GORULMEZ, UZAY_SORUSU, UZAYA_UYGUN, UZAYDA_KISI, String(uzaydaInsan), ALIP_GIDER, GERI_GELIR, ELINDE_TUTAR, String(alinanEsya), TASIN_ICI, TASIN_OYUGU, String(tasinIcindeki), GERIDE_KALAN, YANINDA_TASIR, String(geridekiEsya), SOZDEKI_UCURUM, YUKSEK_KENAR, String(gorunmeyenUcurum), KAYARAK_YURUYEN, String(kaymadanYuru), CAM_ISI, CAM_ADI, String(ekrandakiKisi), BASKA_YASI, DEGISMEZ_IZ, String(kendininYasi), CELISEN_GIYSI, USTUNU_DEGISEN, JSON.stringify(RENK_ESI), String(giysiCelismez), HERKES_KACAR, ORADA_INSANLAR, String(gorunmeyenKacan), KAPTAKI_KUCUK, ASILI_ESYA, KAPTAN_ALIR, BELINDE_TR, BELINDE_INGILIZCE, String(beldekiBastan), CEBINDE_TR, CEP_GIYSISI, String(cebindenBastan), KOVA_VE_IP, String(ipleCeker), IPIN_UCUNDAKI, String(ipinUcu), VERIP_DONEN, String(ACIK_DURAN), String(verenDoner), ATOLYE_MASASI, TEZGAHLAR, String(tezgahMasa), BELIREN_HAYVAN, BELIREN_COCUK, CANLI_IZI, String(belirenCanli), SOZDEKI_HAYVAN, String(gorunmeyenHayvan), IZIN_AMACI, YIYECEK_IYILESTIRIR, AILESI, String(BASLIKLI_IS()), ESKI_ISI, EVDE_GIYER, EV_ICI, INSAAT_YERI, OCAK_ATESI, YANGIN_KESIN, String(isininBasinda), BASLIGI_VAR, BASLIGI_CIKAR, MOTORA_BINEN, SAVRULAN_SAC, CANSIZ_MOTOR, String(isBasligi), String(izinAmaci), GIZLI_EL_TR, GIZLI_EL_YERI.map(String).join(), BASKASININ_ELI, String(gizliElKarede), GIZLI_YER, GIZLI_IZ, UYANMA_SOZU, ORADA_SEBEP, String(gizliYerSebepsiz), TARIFTE_YER, String(tarifteYer), TARIFTE_EL, String(tarifteEl), BOSALAN_KAP, DOKEN, KABI_DOLDURAN, String(bosKapDolu), TULUM, String(tulumAdi), JSON.stringify(SIRTI_YUKLU), YUK_TAKISI, String(hayvaninYuku), SES_KUYRUGU, String(sesiGoster), SES_FIILI.map(([a, b]) => `${a}${b}`).join(), ESYA_OZNE, CAN_OLCER, BUYULU_KONU, String(esyayaCan), JSON.stringify(ESYA_GORUNUSU), TARIFLI_ESYA, RENKLI_SOZ_TR, String(tarifsizEsya), PARCA_OTURUR, BOSLUGA_GIRER, KIRIK_KENAR, PISMAN_KONU, KENDI_YANLISI, String(yanlisiGizli), OTURDUGU, OTURANI_VAR, KALKAN, JSON.stringify(OTURMA_YERI), String(oturanKarede), UZATAN, SIMSIKI, String(uzatanVerir), HAYALET_GULUS, String(hayaletGulus), TANIMAYAN_KISI, HIC_YASANMAYAN, String(hatirlananYabanci), KAN_BAGI, SAC_BOYASI, SAC_SOZU, GOZ_SOZU, KAN_BAGI_YOK, String(renkAilesi), String(kardesBenzer), BUYUKLER.join(), YANINDA_DEGIL, KARE_INSANI, String(bakanBuyuk), KAPIDAN_CIKAN, ICERIDE_GECEN, DISARISI, String(disaridaKalan), GERI_ALMAK, EVE_DONEN, EV_ONU, VARIS_YANI, String(varisYeri), GIYSIDEN, GIYSI_INGILIZCE.join(), MOBILYA, MOBILYA_YERI, CIFT_TEZGAH, String(tekTezgah), GOZDE_BUYUTEC, BUYUTEC, String(gozundekiBuyutec), PENCEREDEN, String(sokakPencerede), KIZARAN_KONU, GUNESTEN, DAMAR_CUMLESI, PEMBELESEN, String(kizaranYuz), KABLOLU, TELEFON_BOYU, TELEFON_KULAKTA, TELEFONU_ACAN, KULAKTAKI_GOVDE, String(ahizeTutan), VARMAK_ISTER, EVE_VARAN, String(varisYok), SOKAK_ESYASI, SOKAKTA_DURAN, String(icerdekiPosta), CEBE_KOYAR, CEPLIK, String(cebeKoyan), YASLI_OLAN, YAS_KONUSU, String(yaslananKahraman), YABANCI_GELEN, KIM_OLDUGU, String(yabanciSon), IZLEYEN, KAMERA_ISI, KAMERANIN, KAMERA_OZNE, String(izleyicisiz), YAN_ODA, YALNIZ_OLAN, ODA_YERI, String(yanOdada), SIR_KONUSU, SIR_SOZU, String(sirGecmeyen), YARATIKLAR.join(), INSAN_BASI, INSAN_TENI, YARATIK_DEGIL, String(konununYaratiklari), String(yaratikGovdesi), YUZ_ISIGI, KOSAN_VARLIK, String(otekininCekimi), ORTASI_YAZAN, YANI_YAZAN, String(ortadaYazan), GOMULEN_KAP, GOMER, BOGAZINA_KADAR, GOMULU_EN, KAP_TARIFI, String(gomulenKap), BEDEN_PARCASI, INSAN_KAHRAMAN, String(bedeniEsya), BELDEKI, BELDE_TUTAR, CEPTEN_SARKAR, UZAKTA_DURUR, AYRILIK_YILI, AYRI_KALAN, EVLADI, KUCUK_EVLAT, AK_SACLI, YETISKIN_ONLUK, String(enAzYas), String(ayrilikYasi), TASINAN_ADI, YERINDEN_ALIR, MEKANDA_DURAN, String(mekandakiEsya), UCLU_KONU, String(ucluKonu), YANINDA_DURMAZ, BIRLIKTE_KOSAR, BIRLIKTE_YURUR, String(ucuBirlikte), String(ortadaBeliren), ARALANIR, ESIGI_GECER, String(acilanKapi), YUK_VERILEN, BOSLUGA_YASLANIR, String(yaslandigi), HIS_CUMLESI, KISI_CUMLESI, IS_YAPAR, String(sonBakis), KAYIP_KISI, DUYULAN_SES, String(yoktanGelen), JSON.stringify(TURKCE_GIYSI.map((x) => [String(x[0]), x[1], x[2]])), String(turkceGiysi), PARLAYAN_GOZ, GOZ_KARANLIK, GOZ_PARLAR, INSAN_GOZU, GOZ_ADIYLA, GOZSUZ_YUZ, String(parlayanGoz), SONUK_SOZ, ISIK_YANAR, ISIK_ANILIR, ISIK_ELDE, String(sonukIsik), YAKTI, YANDI_OLAY, String(gorunmeyenYakis), MELEK_YAPAN, ELDIVEN_ISI, AVUCA_SIGAN, AVUCA_SARILAN, ELE_YAKIN, YERDE_DURAN, YERDEN_ALIR, String(yerdekiElde), BIRINCIDE_ELDE, ESYA_GIDER, String(belirtilen), String(elindekiniArayan), GETIRDI, GETIREN_IS, String(getirilmeyen), ANLIK_CUMLECIK, JSON.stringify(MINIKLER), MINIK_BUYUK, MINIK_TARIFLI, String(minikCanli), OYUNCAK_OLAN, OYUNCAK_SOZU, OYUNCAK_CIKAR, OYUNCAK_KIPIRDAR, String(oyuncakCikan), KAR_MELEGI, SIRTUSTU, String(karMelegi), ELDIVENLI, String(yersizEldiven), DEV_ANAHTAR, SUR_USTU, SUR_YERI, YUKARIDAN_BAKAR, DIBINDE_GECER, String(yukaridanBakan), KAPI_CALAR, CAMI_CALAR, String(camiCalan), KAPIYI_ACAR, EVIN_ICI, UMUMI_YER, String(kapiyiCalan), SARILIR, String(sarilanYanda), KUMAS_RENKLI, RENKSIZ_GIYSI, JSON.stringify(KUMAS_RENGI), String(giysininRengi), DENIZ_YERI, DERINDE_YURUR, String(derindeYurur), ORTADA_KAMERA, KISININ, YUZUNDEKI, String(ortadaKamera), EKSIK_KUMAS, KORUNAN, YANINA_BIRAKIR, KORUR_ISI, String(korunanYerinde), String(sirttaTarifi), String(kameradanOnce), String(KUCAKTA_DURUR), YERE_INER, KONDUGU_YER, IKI_ELI_DOLU, IKI_EL_INGILIZCE, CANLI_YERINDE, String(kucaktanInerYurur), TARIF_KADIN, TARIF_ERKEK, BASKA_KADIN, BASKA_ERKEK, BASKA_BELIRSIZ, String(tarifCinsi), DOKU_TENDE, DAMAR_YAPISIR, String(dokuElde), SARILDIGI, TASITA_BINER, BINMEYEN, ICINDE_OTURAN, DURAK_YERI, KUCUK_SAAT, SARKACLI, String(kucukSaat), GOZLUK, GOZLUK_TAKAN, GOZLUK_ELDE, String(gozlukTarifte), MUTFAKTA, MUTFAKSIZ_YER, MUTFAGI_OLUR, KESEN_IS, KILIFTA, SON_BAGLACI, String(sonKokleri), String(bilinenSon), SARGILI_UZUV, SARGI_SARILIR, JSON.stringify(SARGI_YERI), SARGILANAN, OMUZDA_YATAR, String(cumleBasi), SONDAKI_HAYVAN, HAYVAN_BELIRTISI, HAYVAN_ANAN, String(sondaCanli), KOL_AGZI, TUYLU_ESYA, TUYLU_SIFAT, SU_CEKILIR, SU_ALAN, KARA_CANLISI, SIZINTIDA, SUDA_KORUNAN, KARADAKI_YARIK, SU_TASITI, String(sizintidaCanli), SERT_ORTU, String(sertOrtu), YAKLASAN_YAGIS, YAGIYOR, YAGIYOR_EN, ANLIK_HAL, SAKLANMIS, YERINE_CIKAN, ELIYLE_SAKLAR, String(saklananDegisir), DOSTUYLA, YOLDAS_UYUR, KISA_OMURLU, YASLI_KISI, COCUKLUGUNDAN, String(cocukluktanHayvan), INSAN_OZNE, JSON.stringify(SIRTTAKI_CANLI.map((x) => x[0])), ...SIRTTAKI_CANLI.map((x) => x[1]), SIRTTA_DURUR, BINEK_SIRTI, TASINAN_TARIF, String(omuzdakiCanli), SULU_YIYECEK, ICINDEN_KAGIT, KURU_KAP, String(yiyecektenKagit), YOLDAS_KOKU, CEKISME, String(yoldasaKarsi), YUZLU_KADRAJ, UFAK_CANLI, String(gelenKadrajda), KACAK_ARAC, CALINAN, CALINTI, String(kacakArac), BASILAN_AD, TAHTA_BOYU, String(ustuneBasilan), SAPLANAN, BATAK_HAYVAN, BATMIS, BATAKTAN_CIKAR, String(saplananHayvan), AKAN_AD, DURUR_KARE, String(akanEsya), TEKERE_ATAN, String(tekereIten), DONEN_KAMERA, DONEN_CEKIM, OLCEKLI, BASKA_HAREKET, YOLDA_GIDEN, String(donenKamera), CALGI_PARCASI, BURGU_CEVIREN, String(butunCalgi), FIRINA_GIREN, PISMIS_EKMEK, String(firinaGiren), BEKLEYEN_COCUK, COCUK_SOZU, String(bekleyenCocuk), String(YOLDASLAR), YOLDA_YOK, String(yoldasBastan), COCUK_ESYA_ADI, String(cocukBoyu), BITEN_IS, IRI_BINEK, USTUNDE, String(binegiyle), ISI_AMACI, KOPUK_EL, String(gorunmeyenAmac), String(HAYVAN_EKSIGI), SUDA_SUREN, SUDA_DERIN, String(sudaSuren), DUGUM_SIKAN, String(cogulHayvan), HAYVAN_BASTA, KUREK_ELDE, AYNI_ESYA, String(kurekIkiElle), AYAKKABILAR, AYAKKABI_YERI, KENDI_AYAKKABISI, AYAKTAN_CIKMIS, String(ayagindakiniDiken), UST_GIYSI, KUMASLAR, KOLUN_KUMASI, String(kolKumasi), SUTUN, IPLE_KALKAR, SUTUN_KALDIRIR, SUTUN_INDIRIR, String(sutunIple), TIRISTA, YOL_ALIR, String(duraninHayvani), EZER, CIPLAK_ELLE, SERT_KIRIK, String(ezilenKirik), RESIM_YATAR, String(resimYatar), TURKCE_ESYA.join(), String(turkceEsya), TELLI_CALGI, TELE_VURUR, String(calgiKucakta), IKI_TEZGAH, String(ikiTezgah), SERILEN_KUMAS, DURUS_BELLI, String(serilenKumas), HAVA_YERI, HAVADA_KALAN, String(havadaYer), ODA_ICI, SISLI_YER, SISLI_KONU, SIS, SIS_EKI, SIS_OZNE, SISI_YARAR, ISIK_CARPAR, ISIKLI_KONU, String(odadaSisOlmaz), ARDINDAN_KOSAR, KARSI_YANDAN, String(unutulanKahraman), ...YUKLER.flat(), SIRTINDA, YUKU_INER, KUCAKLAR, KUCAKLADI, String(sirttaTasinan), KOPRUDEN, UCURUM_ARKADA, String(ayniKopru), DURAN_HAL, String(durmusDegil), SOKER, DAGINIK_YATAR, IGNESI_OLAN, String(sokulenBirlesir), GOZ_BAGLAR, BEZLE, String(gozuBagli), TURKCE_KISI, TURKCE_SIFAT.join(), String(turkceAdli), OTURARAK_IS, ORGU_OLAYI, AYAKTA_IS, OTURAK, KUCAGINDA, DURAN_KUCAK, KUCAKTAN_VERIR, YUN_IPLIK, String(orerkenOturur), HAYVAN_YATAGI, String(hayvanYatagi), String(sonundaGelen), AG_IGNESI, YUZU_ORTULU, YUZUNU_ORTER, DUMANDA, String(ortuluYuz), HAYVANIN_IPI, ASKIDA_KAP, IPI_TUTAR, String(hayvaninEsyasi), KIRIK_OLAN, ONARIM_SURER, KIRIGI_ONARIR, YERINE_OTURUR, String(yatanKirik), SABAH_BITER, GECE_GOGU, GECE_SOZU, String(gecedenSabaha), BAKIS, YATAKTA, UZAKTA_BAKILAN, GORUNTUDE_BAKILAN, String(yalnizBakilan), ISLAK_BASI, ISLATAN, ISLATAN_IS, String(yersizIslak), ITILEN_IRI, SARILI_KOL, String(iterkenAvuc), ALET_ADI.join(), String(aletAdi), BINER, ALET_ISI.join(), BASKA_DIKER, OMUZDA_ITILEN, String(aletinIsi), HAYVAN_KABI.join(), ICINDEKI, HAYVANIN_IZI, DALAN_TR, HAVADA_TR, HAYVANCA, SANDALYELI_KISI, String(sandalyeli), BELINI_SOYLER, BIRAKILAN, TAKILI, String(kapaliKutu), String(ikisiBirden), String(butunBeden), HAYVAN_OZNE, DOKUNULAN, YAKIN_KUYRUK, BUYUK_DORTAYAK, String(dokunulanHayvan), String(yakindaHayvan), ESYA_SIFATI.join(), ELDE_ONU, BOYUNDA_ONU, FARK_ARDI, BAKTIGI, KAP_ICINDE, YANINDAKI_ESYA, ESYA_KABI, CEPTEN, CEPTEN_CEKER, CEP_ADI, ONUNDEKI, ALETIYLE, IYELIK_EKI, ELI_DOLU, TASMALI, OYUNCAK_ADI.join(), SARILAN_ESYA, KUCAK_ESYASI, JSON.stringify(TAKI_ADI), TAKI_GELIR, TUTAR_OKSAR, String(takisiBastan), String(olayinEsyasi), AVUC_BOYU, String(binilenEsya), KIRIK_HAL, SAGLAM_HAL, EKSIK_PARCA, String(sonundaSaglam), YOL_DURMAZ, DUZLUK_DURMAZ, String(yolUzanir), SURU, ARDINDAN_GELIR, KOVALAMACA, String(pesindekiSuru), HALATTA, ASILI_GIDER, HALAT_OYNAR, VARACAGI, String(halattaAsili), CARKTA, String(carktaYuruyen), DUMAN_RUHU, RUH_TR, RUH_EN, String(lambaRuhu), YUKSEK_KABIN, KABINDEN_INER, YERE_INEN, String(kabindenInen), SANDALYEYE, String(sandalyeli), String(sandalyeSozu), EKSIK_UZUV, KESIK_UZUV, KATLANAN_SANDALYE, String(butunBeden), IKI_ES, ES_AD, String(ikisiBirden), AYAK_YAPAR, String(ayakGorunur), ...UCURUM, GERILI_IP, IP_SARKAR, KALABALIK_EL, String(kalabalikEli), String(agIgnesi), String(dizindeKalir), GEREC, String(tekEsya), GORUNMEZ, INCE_IP, String(gorunenIp), KAPALI_KUTU, SONRADAN, String(kapaliKutu), BELINDE, String(belindeki), GIYSILER, TARIF_KUMASI, TARIF_RENGI, String(giysiUyar), DOLU_EL, String(doluEl), BAGLI_TARIF, String(bagliEsya), DENIZLI, String(gozleGorulen), BUZDA_KALAN, SU_DELIGI, BUZDA_TUTAR, BUZDA_SURUNUR, KIYIDA, String(buzdaKalan), CANLI_CUMLESI, String(ayriCanli), KOLAY_GIBI, ZORLA_YAPAR, String(kolayDegil), DEVIR, YERINDE_TUTULAN, ELE_ALINAN, String(devralanTutar), DIZDE, JSON.stringify([DIZDE_SERILI, DIZDE_DURAN]), OTURMAZ, String(dizdekiEsya), DUNYADA_DURAN, INSAN_ADI, String(eldekiDurmazAd), YAY_TELDE, YAYLI, String(calgiCenede), ONARIR, ONARIM_ISI, DIK_ESYA, String(dikDuran), SANDALYE_ONU, KONAN, SANDALYE, String(sandalyeMasasi), DALAN_KUS, String(dalanKus), UZAKTAKI_HAYVAN, JSON.stringify(UZAK_YER), UCAN_AD, YUKSEKTE, SUDA_AD, SUDA_OLUR, SU_SOZU, SU_IZI, UYUR, YATAR, OTURUR, DURUR, DURAR, TUTAMAGA_SARILAN, BOS_KAP, ACILAN_IC, String(iciSonraAcilir), BEBEK_TASIYAN, OYUNCAK_KONU, YALNIZ_OYUNCAK, String(bosCikan), KUS_TURU, UCUS, UCAN, SARGI, SARGI_COZULUR, SARGI_SIFATI, SARGILI_KUYRUK, SARGI_CUMLESI, String(sargiliUcus), ICERIDEN, GOZE_CARPAN_ISIK, YOLDA, YERINDE_TASIT, YON_KUYRUGU, YERINDE_VURAN, DIK_TIRMANAN, YONSUZ_IS, String(yerindeYon), ELDE_TUTAR, ELDEN_BIRAKIR, SUYUN_ADI, AYAKTA_SU, DIZDE_SU, DERIN_SU, String(suyunBoyu), GOGE_BAKAR, GOKTEKI, String(gogeBakan), SAHIPSIZ_EL, String(sahipsizEl), MAHSUR_KAHRAMAN, KUCAGINA, BINEN, CAMDAN, IRI, BINILEN, String(hayvaninHali), KISININ_YANINDA, String(yanindakiKisi), ICTEN_DISA, DISTAN_ICE, ICERI_GIRER, DISARI_CIKAR, YONSUZ, String(iceriGiren), TUTULMAZ, ISIK_ADI, String(elleTutulan), KOYDUR, KOY_ONU, FIIL_KURDU, KURULAN, GOKTEKI_AY, AYI_ONU, HAYVANLI_AD, NESNE_EKI, String(hayvanDegil), SU_CANLISI, BELE_SU, SU_BELDE, String(suCanlisi), KISI_TURU, UCAN_TUR, String(hayvanKahraman), DURMADI, KIPIRTISIZ, String(durmayanSoru), OLAN_SORU, FIIL_EKI, String(olaniSoran), SUREDIR, SUREN_IS, String(sureliGecmis), KAPALI_TARIF, GORMEYEN, GOZU_KAPALI, GOZU_ACILIR, KAPALIYKEN_BAKAR, String(kapaliGoz), IKI_RENKLI_GIYSI, String(tekRenkGiysi), GIYSISIZ_SOZ, GIYSI_YOK, String(giysiYokSoz), String(turu), OYUNCAK_KALABALIK, GELMEYEN, String(kalabalikGelir), BEDENIYLE, String(oburuGorunur), BOS_KADRAJ, SIGMAYAN, GIZLI_BEDEN, KADRAJ_DISI, KAHRAMAN_ADI, EKSIK_KADRAJ, ONDEN_IZLEYEN, YERINDE_DURAN, String(kimlerKadrajda), DERI_TOYNAK, ISIYLE_ANILAN, String(isiyleAnilan), SAAT_ISI, SAAT_ADI, String(saatinIcinde), HAYVANIN_SEYI, AT_A, HAYVAN_EKI, KOVALANAN, HAYVANLA, UZAGINDA, String(olaydakiHayvan), YUZ_ISTER, AFET, ETIKETLI, YERLI_ETIKET, MADDE, SATIR, TIRE_CUMLE, TIRE_ARA, VIRGUL_CUMLE, CEKIM_UCU, String(cekimAyri), GENEL_SORU, GOZ_RENGI, KAS_DERI, String(kasGorunmez), BASTIRIR.join(), BOGAZA_EL, BOGAZA_ING, String(nazikDokunanHikaye), String(nazikDokunan), YUZE_ISIK, AVUCLUK, BAKILAN.join(), String(konuyaBakan), AGIR_SEY, AGIR_ITEN, ICINDE_ITER, String(agirIten), ELI_ISTE, KOLU_DOLAR, String(tekIsliKol), DUYULAN, String(duyulanSes), JSON.stringify(RENK_AILE), TONLU, String(esyaRengi), OCAKLI, ISIK_TARZI, String(disaridaOcak), NOKTALI, String(cumleYap), GOZE_CARPAN, String(cumleliYaz), ONDALIK_METRE, DIYAFRAM, ONDALIK, String(ondaliksiz), ICINDE_TR, OLAY_YERLERI.join(), String(olayinYeri), KISI_DEGIL, ENGELLER.join(), ENGEL_KALKAR, HAYVAN_KAHRAMAN, String(engelineAykiri),  DUSEN_ARAC, INDI, String(duserekBiten), RAY_TREN, TREN_RAY, String(trenRayda), RAYDA_ISI, RAYIN, RAYLARDA, KOSAN, String(rayinYaninda), RAY_USTUNDE, String(rayYaniKare), BIRI_VAR, YERE_DUSEN, String(basrolYerinde), YAPILAN.join(), String(yapilanMadde), BINA.join(), DISARIDA_DURUR, ICERISI, String(kapininOnu), PERVANE, DONEN_KANAT, String(pervaneCeviren), String(acikKokpit), ORTADAKI_VE, String(ipucuKalir), UCAN_ARAC, UCMAYAN, UCUS_KONUSU, HAVADA, String(gorunmeyenUcus), INERKEN, UCAKTA, String(inmisUcak), SEPETTEN_SUZULEN, String(konanBalon), SEPETSIZ_UCAN, KENDI_UCAN, String(sepettekiUcan), BINDIGI, JSON.stringify([DURUS, GIDIS]), String(bindigiyleGiden), VARILAN, VARMAK, UZAKTAN, String(kasabayaVaran), OTEKI_KOVALAYAN.join(), GIDISI.join(), String(gidisi), String(kacanaDogru), YARATIK_ADI, KOVALAYAN_KISI, DOGRU_KOSAR, PESINDEN, String(esyaDegil), ...TERS_BINEK.flat(), TERS_BINER, TERS_DURUS, BAKANLAR, BAKANLAR_EN, String(tersBinen), TASIT_OZNE, SURUCU_YUZU, USTU_ACIK, POLIS_ARABASI, SIREN, String(tasitKadraji), ARABA_TR, POLIS_TR, KACAR_TR, String(kovalayanAraba), VARLIK_BEDENI.join(), UZAKTAKI, String(varlikKarede), HAYVAN_TARIFI.join(), HAYVAN_RENGI, HAYVAN_RENK, RENGI_VAR, JSON.stringify(RENK_TR), KURK, BOLGELI, String(renkKoku), String(ayriRenk), String(tarifRengi), COGUL_AT, String(hayvaniTarifle), KALABALIK.join(), TOPLU_IS.join(), INSANLAR, TEK_BASINA_IS, BASLARINDAKI, String(kalabalikYapar), KARADA_GEMI, BELIREN_GEMI, String(kayanTekne), ESYA_HAREKETI, BITKI, SOLGUN, String(solanIleTaze), YUVARLANAN_GEMI, String(kayanGemi), JSON.stringify(KOSANLAR), YER_DEGISTIRIR, KOVALAR, String(kovalamaca), SINSI, KOSAR, String(kovalananKarede), ARKADAKI_TAKIP, HIZLI_ARAC, HIZLI, COCUGU, YETISEN, String(tehlikeyeAtan), RENKLI, JSON.stringify(RENK_AILESI.map(String)), String(renkliEsya), KAP_ADI, SIGAN, String(icineSigan), String(tekTasma), CIFT_YON, DOVUS_TR, HAMLE_TR, DURAN_HAMLE, VURAN, KACAN, String(dovusKaresi), YALNIZ_RENK, String(olcudenEsya), BALIKCILIK, KOPAN_UCURTMA, UCAR_ESYA, ESYA_CIKAN, String(numaraliKisi), KAPI_YANI, GIRIS_YANI, String(tekKapi), HAYVAN_GOZU, String(gizliGoz), GORUSU_KAPATAN, KIRIK_DUNYA, KIRILMA, KIRIGI, String(kirilanDunya), VARLIK, BEDENI, String(gorunmeyenVarlik), KAPATAN, BUYUYEN_DELIK, KIYIYA_ALIR, DENIZDEN, String(sudanKurtarilan), SES_VEREN, String(sessiz), JSON.stringify(TEPKILER.map((x) => x.map(String))), DURAN_YANI, String(tepkiyiYaz), ORTADA_MADDE, KOSEDEKI_EL, YERINDE_GEREN, GIDIS_YONU, String(yerindeGeren), DAVUL_DERISI, DELIK_DAVUL, YENI_DERI, String(davulDerisi), KALPLI, String(kalpSozu), MASKE_YUZ, BENZETME, String(benzetmesiz), SOYUT_HEDEF, NISANCI, String(soyutHedef), ADSIZ_ESYA, ADSIZ_YAPI, BICIMLEYEN, String(adsizEsya), ORER, KIRILAN_DAL, String(orulenDal), HAYVAN_ADI, ADSIZ_HAYVAN, EVDEKI, CARESIZ, String(adsizHayvan), String(kendindenKalan), KAYIK_ADI, TERS_HALI, String(yatanEsya), YUZEN_KAYIK, SALINCAK_ADI, ASILI_SALINCAK, String(yerindenKalkan), ALETSIZ_CAKAN, String(tokmakla), String(ipKalinligi), String(maddesiz), SIFAT_SOZU, YAN_CUMLESI, String(yanlariUyan), YAKIN_TR, INSAN_TR, GECMISTE, String(gorunmeyenYakin), OTEKI_KISI, KISI_ADI_TR, String(otekiYok), TIKAR, CATLAKTAKI, SUDAN_KORUNAN, BASKASINA_ALDIGI, String(tersHediye), KENDI_KUMASI, JSON.stringify(GIYSI_ADI), KESILEN, NAKISI, String(kendiKumasi), HAVALANIR, BOZUK_HAL, String(havalanan), String(ucurtmaIpi), KOSARKEN_VERIR, String(dururkenVerir), DIKER, String(dizindekiIs), KOKAN, String(kokusuz), GOLGE_LAMBASI, GOLGEYE_VURAN, String(golgeliYan), EGIK, DIK, String(duzelenEsya), FIDAN_BAGI, KAZIK, FIDAN_SIRIGI, String(fidanDestegi), YUMAK_BAGI, String(yumakHalkasi), BAGLAYAN, BAGLANMIS, String(bagiGorunur), BELIREN_KIRISIK, String(kirisikBelirmez), BOS_ALET, String(bosAlet), PISMIS, HAMUR, String(pisenHamur), YOGURAN, UN_TOPLAYAN, String(hamurElde), OCAK_YERI, OCAK_SOZU, OCAK_YINE, String(tandirsizOcak), TANDIR_ISI, DURAN_TANDIR, String(gomuluTandir), ISIK_YANI, String(tekYonluIsik), JSON.stringify(ESYA_HALI.map((x) => x.map(String))), String(halDegisen), DEV_IGNE, String(eldekiBoyu), KARAYA_CEKEN, SUYA_DOGRU, CEKER, DAGINIK_KALAS, String(karayaCeken), ELINDEN_ALAN, OBUR_UCU, String(birlikteTutan), CUKUR_KALAS, KALAS, ACIKLIK, KALAS_KURAR, KALAS_SOZU, YERINE_KOYAR, String(kalasKurar), String(kendiYurur), DURAN_KALAS, KALAS_UCU, KALAS_YUKU, KALASTA_YURUR, String(kalasKoprusu), KUCAGA_ALAN, TAKILAN_ESYA, RENK_NOTU, YERI_YAZAN, ORTADA_DURAN, String(ikiYerde), SIG_IS, EZILEN_BELDE, TEKNEYE, TEKNEDE, AYAK_ADIMI, AYAKKABI, PANTOLON, String(ayaklaEzen), COCUK_BASI, ICKI_KABI, ICKI, String(cocukYaninda), CAMUR_CIGNEYEN, DERIN_CAMUR, CUKUR_DERIN, CUKUR_AGZI, CUKUR_DUVARI, CUKURA_DOGRU, String(sigCukur), KAR_ARKADA, String(acilanYol), SIG_DERE, DERIN_SOZ, DERIN_CUMLE, SUDAKI_BEL, String(sigDere), YARDIMA_GELEN, KURTARMA_KONUSU, KAHRAMANI_KORUR, GELENLER, String(yarimKalanIs), YALIN_AYAK, AYAGI_ACIK_TR, AYAGI_ACIK, String(ayakkabili), ELDE_KULLANAN, YANINDA_YATAN, String(eldeKullanilan), SURU_ISI, SURU_YOK, SURU_SOZU, String(kalanSuru), SURU_ITEN, KOSUYOR, YANINDA_YURUYEN, BAGLAYIP_CEKEN, CEKEN_HAYVAN, CEKILEN_YUK, YUKE_BAGLI, HALAT_GEVSEK, ARADA_GERGIN, String(cekenHayvan), ASILI_EL, YANINDAKI.join(), HEPSI, String(gorunmeyenYoldas), VARIS.join(), String(varilmayanYer), IRI_YER, KUME_KADRI, ATES_YAKAR, ATES_SONDU, ATESTEN_GIDEN, String(surenAtes), YOL_GOSTERIR, BOS_TASIT, String(bosCikan), IRI_ESYA, IRI_HAYVAN, SARILAN, String(ucluKadraj), TASI_YUVARLAR, SANTIYE, ESKI_CAG, String(ikiKezYanda), IKI_AYRI, SOYUT_ODAK, String(tekKezOlcek), String(dolanEsya), DOLAR, YARDIMCI, YARDIM_EDER, String(tekBasina), KUME_ODAGI, SOKAK_YERI, String(sokakCukuru), SAPA_SARILAN, YERDE_ALEV, IKI_OLCEK, KOSUM, KUCUK_COCUK, DUZ_YER, YUKSEK_YER, String(olmayanUcurum), CUVAL_BEZI, OLMAYAN_LISTE, UC_OZNE, USTLUK, JSON.stringify(ORTER), GERER, AYAKLIK, BASAR, KALDIRILAN, KENDI_TASMASI, FILM_NOTU, FILM_SONU, ANLAYINCA, BOYNUNA_BAKAN, IGNELI, YURUYEN_GOLGE, INSAN_TURU.join(), DOST_OLUR, DOSTA_VURMA, ICI, GUVERTE, String(kendiYaniKalibi), HAVASIZ_TR, HAVALI_YER, BASLIK_ACAR, String(havasizdaAcar), BOSLUK, BOSLUK_YERI, KUYULU, YAR, IPLIK, SARKILAN, ASAGIDA, YUKARI_CIKMIS, KAPALI_YER, String(boslukAdi), String(ustUcuElde), TUTAR, YAVRU_TR, BIR_YAVRU, YAVRUSU_BELLI, String(adsizYavru), YERDEKI_CANLI, String(YERI_BELLI), String(yeriDegisen), SARILAN_HAYVAN, IKISINE, TEKINE, HAYVAN_SONU, KUCUK_KISI, COKTU, KURTARIR, TEHLIKE_ICI, KURTULAN, CIKIYOR, String(kurtarilmayan), ...ANLASILIR.map(String), KAYIP_ESYA, RENK_SOZU, String(renksiz), DUSUNCE, DUSUNURKEN, YORUM, HISSI, BASKIN, DERINLIK.join(), SIG, SIG_ZEMIN, SUYU_YANDA, BASAN_YER, KURUDA, CIKAR, KATLAR.join(), USTUNDE_KISI, RESIMLI_ESYA, RENK, OLCU_SOZU, RAKAM_BOY, SES_PARCASI, SES_CIKARAN, TAKILAN, UZANAN_EL, KUCUK, YETISKINI_CEKER, KUCAKTA, COCUK_ADI, KAYIS, ASILAN, ALET, ISLAK_BAS, VURUR, HEDEF, SAVRULAN, ALETSIZ, TAVAN_YANDA, HAVUZ, ASILI, String(sozuBitir), SU_TR, SET_CEKER, NEHIRDE, EVDE, KENDI_MAHSUR, BASKASI_MAHSUR, SUYA_BATAN, ACIKTA_MAHSUR, ORTULU, YIKINTI, MAHSUR_TR, String(anlasilirSatiri), ASAGI_CEKER, SUDA_GUVENLI, String(tersineKurtaran)].map(String);

// "Yabancı şemsiyenin sapındaki eski ismi fark ederek şaşkınlıkla bakakalır" ama söz "Şemsiyeyi, yağmurda kalan yabancıyı korumak için bıraktı" der (377. deneme; 337 filmin 2'si): son karede okunan ad, yazı ya da resim bütün filmin sözlerinde hiç açıklanmaz.
const SONDA_GORULEN = K.u`(?<!\p{L})(is(?:im|m)(?:i|ini|inin|inde|ler)?|ad(?:ı|ını|ının)|(?:el\s+)?yazı(?:yı|sı|sını|lı)|not(?:u|unu)|müh(?:ür|r)(?:ü|ünü)?|harf(?:i|ini|leri|lerini)|imza(?:yı|sı|sını)|fotoğraf(?:ı|ını|taki)?|res(?:im|m)(?:i|ini|deki)?)(?!\p{L})`, SONDA_GORUR = K.u`(?<!\p{L})(?:fark\s+e[dt]|gör(?:ür|ünce|erek|düğ|üp|üyor)|oku(?:r|yunca|yup|yor|yarak)|bul(?:ur|unca|up|uyor)|ortaya\s+çık|açığa\s+çık)`, GORULENI_SOYLER = K.u`(?<!\p{L})(?:is(?:im|m)|ad(?:ı|ını|ının|ıydı)?(?!\p{L})|yaz|not(?:u|ta|unu)?(?!\p{L})|müh(?:ür|r)|harf|imza|fotoğraf|res(?:im|m)|çiz|kazı|oku(?!l)|mektup)`;
export const aciklanmayan = (hikaye) => {
  const s = hikaye?.sahneler, kucult = (x) => String(x || "").toLocaleLowerCase("tr"), olay = kucult(s?.at?.(-1)?.olay), m = olay.match(SONDA_GORULEN);
  return !m || s.length < 2 || !SONDA_GORUR.test(olay) || GORULENI_SOYLER.test(s.map((x) => kucult(x?.seslendirme)).join(" ")) ? "" : String(s.at(-1).olay).trim();
};
