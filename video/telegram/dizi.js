/**
 * Dizi modu: aynı kahramanla süren bölümler (/dizi). Her bölüm ayrı videodur, kendi olayını yaşar ve önceki bölümü hatırlar.
 *
 * Kahraman üç yerden sabitlenir: tarifi her bölümde harfi harfine aynıdır, anlatıcı sesi aynıdır ve pod ilk bölümde çizdiği
 * kahraman görselini saklayıp sonraki bölümleri ona bakarak çizer (video/otonom_uretim.py dizi_gorseli).
 * Yer, vakit ve öteki kişiler film setindeki devamlılık defteri gibi tutulur: her bölüm nerede, hangi ışıkta ve hangi anda
 * bittiğini devreder, sıradaki bölüm ne kadar sonra ve nerede geçtiğini baştan söyler.
 * Kuyruktaki iş kendi kendine yeter: is.dizi = { id, ad, bolum, karakter, anlatici, okur, onceki, gecis }. Pod açılmaz, yayın yapılmaz.
 * Konuşmalı dizinin (konusma.js) kaydında konusma, tur ve kişilerin sesleri (sesler) de durur.
 */
import { diziKalibi, konusmali, konusurMu, okuruSabitle, sesDefteri, sesleriSabitle, sozMetni } from "./konusma.js";
import { tarzAdaylari } from "./tarz.js";

const KAYIT = "diziler"; // [{ id, ad, tarz, karakter, anlatici, okur, bolumler: [{ no, id, baslik, ozet, son, dunya, kisiler, esyalar, ts }] }]
const EN_COK_DIZI = 40;
const EN_COK_BOLUM = 60;
const EN_AZ_SURE = 10; // tek sahnelik videoda kahraman görseli çizilmez
const OMUR_MS = 27000;
// Tarif değişince sahne metni cloudflare_worker.js'teki PROMPT_MAX_HARF'ı (1600 harf, 430 token) biraz aşabilir: modeller 512 token okur.
const PROMPT_HARF = 1750;
// Bölümün vakti: senaryodaki mekân tarifinin İngilizce karşılığı ve onu tanıyan sözcükler.
const VAKITLER = {
  "şafak": ["at dawn", /\b(?:dawn|sunrise|daybreak)\b/i],
  "gündüz": ["in daylight", /\b(?:daylight|daytime|morning|midday|noon|afternoon|bright sun)\b/i],
  "akşam": ["at dusk", /\b(?:dusk|sunset|twilight|golden hour|blue hour|evening)\b/i],
  "gece": ["at night", /\b(?:night|midnight|moonlight|moonlit|starlit|starry)\b/i],
};

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
const kisa = (x, n) => ([...String(x || "")].length > n ? `${[...String(x)].slice(0, n - 1).join("")}…` : String(x || ""));
const dugme = (text, callback_data) => ({ text, callback_data });
const de = (o, metin, tuslar = []) => o.a.tgRender(o.env.TELEGRAM_BOT_TOKEN, o.chatId, o.messageId, metin, { inline_keyboard: tuslar });
const GERI = [dugme("📺 Dizilerim", "/dizi"), dugme("🏠 Ana Ekran", "/panel")];
export const dizileriOku = (o) => oku(o, KAYIT, []);
const dizileriYaz = (o, liste) => o.env.CHAT_MEMORY.put(KAYIT, JSON.stringify(liste.slice(-EN_COK_DIZI)));

// ───────── İş ile dizi arasındaki bağ ─────────
export const diziKonusu = (konu, d) =>
  `${konu}\n\nBu, "${d.ad}" dizisinin ${d.bolum}. bölümü. ` +
  (d.onceki
    ? `ÖNCEKİ BÖLÜMLER: ${d.onceki}\n${d.gecis ? `BU BÖLÜMÜN ZAMANI VE YERİ: ${d.gecis}\n` : ""}` +
      "Kahraman aynı, olay YENİ: önceki olay tekrarlanmaz, ilk sahne onun bıraktığı durumdan doğar. Aynı yerde geçiyorsa önceki dunya tarifini aynen kullan, yalnız olayın değiştirdiği nesneyi yeni hâliyle, vakit değiştiyse ışığı yeni vakte göre yaz. Önceki bir kişi ya da eşya dönerse adı ve tarifi aynen kalsın. "
    : "Kahraman akılda kalsın, dizinin dünyası tanınsın. ") +
  (d.anlatici ? `Dizinin anlatıcı sesi hep "${d.anlatici}", sözler o tona uysun. ` : "") +
  "Bölüm tek başına da anlaşılsın, kendi olayı sonuçlansın; son cümle sonraki bölüm için tek bir merak bıraksın.";

// Sahnelere aynen eklenen künyeler (cloudflare_worker.js ikinciKisi, anaNesne). Pod kişinin ve eşyanın görselini bu cümleden,
// tohumunu da metninden alır: cümle aynı kalırsa bölümler arasında aynı yüz ve aynı eşya çizilir.
const KUNYE = /\b(Second character|Third character|Key object): (the ([^,]+), .+?)([.!?])(?=\s|$)/g;
export const tekler = (liste) => liste.filter((k, i) => liste.findIndex((x) => x.ad.toLowerCase() === k.ad.toLowerCase()) === i);
const cumleler = (x) => x.split(/(?<=[.!?])\s+/).filter(Boolean);

/**
 * İşin devamlılık notu: { ozet, son, dunya, kisiler, esyalar }. ozet Türkçe olay, son bittiği görüntü, dunya ana mekânın vakit ve
 * havasıyla tarifi, kisiler ikinci kişilerin, esyalar ana eşyaların tarifleri. Sahne metninin düzeni: "kahraman. dünya ya da yer.
 * (Second character: ...) (Third character: ...) (Key object: ...) eylem ... stil." Elle yeniden yazılmış, düzeni bozulmuş sahneden yalnız bulunabilen alınır.
 */
export function bolumNotu(is, karakter = is.karakter || "") {
  const metinler = (is.sahne_promptlari || []).map(String);
  const kunyeler = metinler.flatMap((x) => [...x.matchAll(KUNYE)]);
  const [kisiler, esyalar] = [false, true].map((esya) => tekler(kunyeler.filter((m) => (m[1] === "Key object") === esya).map(([, , tarif, ad]) => ({ ad, tarif }))));
  const sahneler = metinler.map((x) => (karakter && x.startsWith(karakter) ? x.slice(karakter.length).replace(/^[.\s]+/, "") : "").replace(KUNYE, "").replace(/\s+/g, " "));
  const yerler = sahneler.map((x) => x.match(/^(?:Inside|Elsewhere)\b[^.]*\./)?.[0] || "");
  let dunya = is.dunya || "";
  if (!dunya) {
    // Eski kayıtlarda ayrı alan yok: ana mekân, bu mekândaki sahnelerin ortak baş cümleleridir.
    const [ilk, ...diger] = sahneler.filter((x, i) => x && !yerler[i]).map(cumleler);
    const son = ilk ? ilk.findIndex((c, i) => diger.some((x) => x[i] !== c)) : -1;
    if (diger.length && son > 0) dunya = ilk.slice(0, son).join(" ");
  }
  dunya = dunya.replace(/[.\s]+$/, "");
  const bas = yerler.at(-1) || dunya;
  const eylem = bas && sahneler.at(-1)?.startsWith(bas) ? cumleler(sahneler.at(-1).slice(bas.length).replace(/^[.\s]+/, ""))[0] || "" : "";
  // Uzun bölümde ortası düşer: olayı kuran ilk cümle ile bittiği an hep kalır.
  const sozler = [...(is.seslendirmeler || [])];
  while (sozler.length > 2 && sozler.join(" ").length > 340) sozler.splice(1, 1);
  return { ozet: kisa(sozler.join(" ") || is.konu, 340), son: kisa([yerler.at(-1), eylem].filter(Boolean).join(" "), 240), dunya: kisa(dunya, 420), kisiler, esyalar };
}

/**
 * Dizide daha önce görünen kişi ya da eşya geri dönünce ilk tarifiyle görünür: aynı ad, aynı görünüş. Künye sahnelerde ve ara
 * planlarda birlikte değişir; birine sığmıyorsa hiçbirinde değişmez: pod iki ayrı tariften aynı videoya iki ayrı eşya çizerdi.
 */
export function kisileriSabitle(is, taninan = []) {
  if (!is.sahne_promptlari) return is;
  const sahneSayisi = is.sahne_promptlari.length;
  let metinler = [...is.sahne_promptlari, ...(is.ara_cekimler || []).map((x) => x.prompt)].map(String);
  // Aynı kişi bir sahnede "Second", ötekinde "Third character" olabilir: tarifi ikisinde birlikte değişir.
  for (const [, , tarif, ad, son] of new Map(metinler.flatMap((x) => [...x.matchAll(KUNYE)]).map((m) => [m[2] + m[4], m])).values()) {
    const k = taninan.find((y) => y.ad.toLowerCase() === ad.toLowerCase());
    const yeni = k ? metinler.map((x) => x.replace(`: ${tarif}${son}`, () => `: ${k.tarif}${son}`)) : metinler;
    if (yeni.every((x, i) => x === metinler[i] || x.length <= PROMPT_HARF)) metinler = yeni;
  }
  const sahne_promptlari = metinler.slice(0, sahneSayisi);
  const ara_cekimler = is.ara_cekimler?.map((x, i) => ({ ...x, prompt: metinler[sahneSayisi + i] }));
  return { ...is, sahne_promptlari, prompt: sahne_promptlari.join(" ||| "), ...(ara_cekimler ? { ara_cekimler } : {}) };
}
/** Bölümlerde görünen kişiler ve eşyalar, ilk tarifleriyle. */
const taninanlar = (bolumler) => ({ kisiler: tekler(bolumler.flatMap((b) => b.kisiler || [])), esyalar: tekler(bolumler.flatMap((b) => b.esyalar || [])) });

/** Senaryosu yazılmış işi dizinin bölümü yapar. */
export function diziUygula(yazilan, d) {
  const { is, okur } = okuruSabitle(yazilan, d);
  const ek = ` | Bölüm ${d.bolum}`;
  const karakter = d.karakter || is.karakter || "";
  const anlatici = d.anlatici || is.anlatici || "";
  return {
    ...kisileriSabitle(is, [...(d.kisiler || []), ...(d.esyalar || [])]),
    ...(is.konusanlar ? { konusanlar: sesleriSabitle(is.konusanlar, d.sesler) } : {}),
    anlatici,
    baslik: `${kisa(is.baslik.replace(/ \| Bölüm \d+$/, ""), 95 - ek.length)}${ek}`,
    aciklama: `${is.aciklama}\n\n"${d.ad}" dizisi, ${d.bolum}. bölüm.`,
    dizi: { id: d.id, ad: d.ad, bolum: d.bolum, karakter, anlatici, ...okur, ...(d.onceki ? { onceki: d.onceki } : {}), ...(d.gecis ? { gecis: d.gecis } : {}) },
  };
}

const bolumKaydi = (is) => ({ no: is.dizi.bolum, id: is.id, baslik: is.baslik, ...bolumNotu(is, is.dizi.karakter), ts: Date.now() });

/** Kahraman yalnız dizinin ilk ve tek bölümü yeniden yazılırken değişebilir; sonrası hep aynı kahramandır. Önceki bölümler de yeniden yazılmış olabilir: notları güncel kayıttan gelir. */
export async function diziAyari(o, is) {
  if (!is.dizi) return {};
  const d = (await dizileriOku(o)).find((x) => x.id === is.dizi.id);
  if (d?.bolumler.length === 1 && d.bolumler[0].id === is.id && is.dizi.bolum === 1) return { dizi: { ...is.dizi, karakter: "", anlatici: "" } };
  const once = (d?.bolumler || []).filter((b) => b.no < is.dizi.bolum);
  return { dizi: { ...is.dizi, onceki: oncekiler(once) || is.dizi.onceki, ...taninanlar(once), sesler: d?.sesler }, karakter: is.dizi.karakter };
}

/** Bölümü dizi kaydına işler: yoksa ekler, varsa notlarını yeniler. guncel: notları işin son hâlinden yenilenmiş önceki bölümler. */
export async function diziyeIsle(o, is, guncel = []) {
  const liste = await dizileriOku(o);
  const d = liste.find((x) => x.id === is.dizi?.id);
  if (!d) return;
  d.bolumler = [...d.bolumler.filter((b) => b.no < is.dizi.bolum).map((b) => guncel.find((x) => x.id === b.id) || b), bolumKaydi(is)].slice(-EN_COK_BOLUM);
  Object.assign(d, { karakter: is.dizi.karakter, anlatici: is.dizi.anlatici, okur: is.dizi.okur, tarz: is.tarz, ...(is.konusanlar ? { sesler: sesDefteri(is.konusanlar, d.sesler) } : {}) });
  await dizileriYaz(o, liste);
}

/** Yeniden yazılan işin kaydı; aradan yeni bölüm eklendiyse yalnız kendi satırı değişir. */
export async function diziyiYenile(o, is) {
  const liste = await dizileriOku(o);
  const d = liste.find((x) => x.id === is.dizi?.id);
  const i = d ? d.bolumler.findIndex((b) => b.id === is.id) : -1;
  if (i < 0) return;
  d.bolumler[i] = bolumKaydi(is);
  if (d.bolumler.length === 1 && is.dizi.bolum === 1) Object.assign(d, { karakter: is.dizi.karakter, anlatici: is.dizi.anlatici, okur: is.dizi.okur, tarz: is.tarz, ...(is.konusanlar ? { sesler: sesDefteri(is.konusanlar) } : {}) });
  await dizileriYaz(o, liste);
}

/** Sondan başlayıp kuyruktan silinen veya üretilemeyen bölümleri düşer: numara atlanmasın, yaşanmamış olay hatırlanmasın. */
export function yasayanBolumler(d, kuyruk, gecmis) {
  const yasiyor = (b) =>
    kuyruk.some((k) => k.id === b.id || (k.dizi?.id === d.id && k.dizi.bolum === b.no)) ||
    gecmis.some((g) => g.durum !== "hata" && (g.id === b.id || (g.dizi?.id === d.id && g.dizi.bolum === b.no))) ||
    (gecmis.length >= 200 && b.ts < gecmis.at(-1).ts); // geçmiş 200 kayıtla sınırlı: daha eskisi üretilmiş sayılır
  const b = [...d.bolumler];
  while (b.length && !yasiyor(b.at(-1))) b.pop();
  return b;
}

// ───────── Bölüm yazma ─────────
/** Bölümün konusu (ve yeni dizinin adı). Yapay zekâ susarsa null. */
async function planla(o, { konu, d, onceki, no, ayar }) {
  // Bölümleri silinmiş dizinin kahramanı kayıtlı kalır: başka bir kahramanın ilhamı onunla çelişir.
  const hafiza = konu || onceki || d.karakter ? null : await o.a.konuHafizasi(o.env);
  const konusur = konusmali(ayar);
  const olcu = o.a.konuTarifi(ayar);
  const tarzlar = tarzAdaylari((k) => !konusur || konusurMu(ayar, k), o.a.TARZLAR, konu);
  const temiz = (x) => o.a.tekSatir(x).replace(/^["“”']+|["“”'.]+$/g, "");
  return o.a.groqJson(
    o.env,
    "Bağımlılık yapan kısa dizi videolar yazan bir senaristsin. Türkçen kusursuz ve doğaldır. SADECE geçerli JSON döndür.",
    (d.ad ? `"${d.ad}" dizisinin ${no}. bölümünü planla.\n` : "Yeni bir kısa dizi kur ve planla.\n") +
      (d.karakter ? `Değişmeyen kahraman (İngilizce tarif): ${d.karakter}\n` : "") +
      (onceki ? `Şimdiye kadar olanlar: ${onceki}\n` : "") +
      (hafiza ? o.a.ilham(hafiza) : "") +
      (konu ? `Mert'in bu bölüm için isteği (ayrıntılarına aynen uy): "${konu.slice(0, 1200)}"\n` : "") +
      "Aynı kahraman yeni bir yerde veya yeni bir dertle karşılaşsın; önceki olaylar tekrar etmesin ama hikâye onların bıraktığı yerden ilerlesin: kahraman yer değiştirdiyse nasıl gittiği, vakit değiştiyse arada ne kadar geçtiği belli olsun, kırılan veya kaybolan şey sebepsiz geri gelmesin. Gerçek kişi, marka, telifli karakter ve ekranda okunması gereken yazı olmasın. " + olcu.olcu + (konusur ? diziKalibi(d.tur, onceki) : "") + "\n" +
      (d.tarz ? "" : `Tarz anahtarları:\n${tarzlar.map(([k, t]) => `- ${k}: ${t.yon}`).join("\n")}\n`) +
      `\nJSON: {"fikir": 15-35 kelimelik tek Türkçe cümle (${konusur ? olcu.fikir : "kahraman, belirli mekân, somut amaç, görünür ve büyüyen engel"})` +
      (onceki ? `, "vakit": bölümün geçtiği vakit, yalnız biri: ${Object.keys(VAKITLER).map((v) => `"${v}"`).join(", ")}, "gecis": önceki bölümün bittiği andan ne kadar sonra ve nerede geçtiği, en çok 12 kelime ("hemen ardından, aynı rıhtımda"; "üç gün sonra, tekneyle vardığı adada")` : "") +
      (d.ad ? "" : ', "ad": dizinin 2-4 kelimelik akılda kalan Türkçe adı') + (d.tarz ? "" : ', "tarz": anahtarlardan en uygunu') + "}",
    {
      maxTokens: 700,
      temperature: 1,
      butce: o.a.planSuresi(o.env, 7000),
      gecerli: (p) => {
        const fikir = temiz(p?.fikir).slice(0, 400);
        const ad = temiz(p?.ad);
        const tarz = o.a.tekSatir(p?.tarz).toLowerCase();
        const vakit = temiz(p?.vakit).toLocaleLowerCase("tr");
        const gecis = [temiz(p?.gecis).slice(0, 120), Object.hasOwn(VAKITLER, vakit) ? `vakit ${vakit} (dunya alanında "${VAKITLER[vakit][0]}")` : ""].filter(Boolean).join("; ");
        return fikir.split(" ").length >= 8 && (!hafiza || o.a.konuYeni(hafiza.dizin, fikir)) ? { fikir: `${fikir}.`, gecis: onceki ? gecis : "", vakit: onceki && Object.hasOwn(VAKITLER, vakit) ? vakit : "", ad: ad.length >= 3 && ad.length <= 40 ? ad : "", tarz: tarzlar.some(([k]) => k === tarz) ? tarz : "" } : null;
      },
    }
  );
}

const oncekiler = (bolumler) => {
  const son = bolumler.at(-1);
  if (!son) return "";
  const eski = bolumler.slice(-4, -1).map((b) => `${b.no}. bölüm "${kisa(b.baslik.replace(/ \| Bölüm \d+$/, ""), 60)}"`).join(", ");
  const [kisiler, esyalar] = Object.values(taninanlar(bolumler)).map((x) => x.slice(-2).map((k) => `"${kisa(k.tarif, 190)}"`).join(", "));
  return (
    `${eski ? `${eski}. ` : ""}${son.no}. bölüm: ${son.ozet}` +
    (son.son ? ` Son görüntüsü: ${son.son}` : "") +
    (son.dunya ? ` dunya alanı: "${son.dunya}".` : "") +
    (kisiler ? ` Öteki kişiler: ${kisiler}.` : "") +
    (esyalar ? ` Ana eşyalar: ${esyalar}.` : "")
  );
};

/** Planlanan vakit mekân tarifinde başka çıktıysa söyler; tarif vakit anmıyorsa ya da vakit uyuyorsa boş. */
const vakitUyarisi = (vakit, dunya) =>
  vakit && !VAKITLER[vakit][1].test(dunya) && Object.values(VAKITLER).some(([, r]) => r.test(dunya)) ? [`bölümün vakti plana uymuyor (${vakit} olacaktı)`] : [];

/** Dizinin sıradaki bölümünü yazıp kuyruğa ekler. d: kayıtlı dizi ya da henüz bölümü olmayan yeni dizi. */
async function bolumYaz(o, d, konu, butce = OMUR_MS) {
  const bitis = Date.now() + butce;
  const { env, a } = o;
  const [kuyruk0, gecmis] = await Promise.all([a.kuyrukOku(env), oku(o, "uretim_gecmis", [])]);
  if (kuyruk0.length >= 30) return de(o, "⚠️ Kuyruk dolu (30 iş). Önce birkaçını üret veya sil.", [GERI]);
  d = { ...d, bolumler: yasayanBolumler(d, kuyruk0, gecmis) };
  // Son bölüm elle düzenlenmiş olabilir: devredilen notlar işin kendisinden okunur.
  const son = d.bolumler.at(-1);
  const sonIs = son && (kuyruk0.find((k) => k.id === son.id) || (await oku(o, `is_yedek:${son.id}`)));
  if (sonIs?.seslendirmeler) d.bolumler = [...d.bolumler.slice(0, -1), { ...son, ...bolumNotu(sonIs, d.karakter) }];
  const no = (d.bolumler.at(-1)?.no || 0) + 1;
  const onceki = oncekiler(d.bolumler);
  await de(o, `⏳ ${d.ad ? `"${d.ad}" ${no}. bölüm` : "Yeni dizi"} kuruluyor...${konu ? `\n🎬 ${kisa(konu, 300)}` : ""}`);
  // Dizi nasıl başladıysa öyle sürer: genel ayar sonradan değişince anlatıcı ortada kaybolmaz, konuşan kişiler susmaz.
  const genel = await a.sihirbazAyar(env);
  const kayitli = { ...genel, konusma: d.konusma || (d.bolumler.length ? "kapali" : genel.konusma) };
  if (konusmali(kayitli)) d.konusma = kayitli.konusma;
  const plan = await planla(o, { konu, d, onceki, no, ayar: kayitli });
  const fikir = plan?.fikir || konu || (d.karakter ? "Kahraman hiç bilmediği bir yerde uyanır ve gün batmadan evinin yolunu bulmak zorundadır." : "");
  const tekrar = async () => {
    const k = Date.now().toString(36);
    await env.CHAT_MEMORY.put(`dizi_plan:${k}`, JSON.stringify({ d, konu }), { expirationTtl: 86400 });
    return de(o, `⚠️ Senaryo şu an tamamlanamadı, kuyruğa EKLENMEDİ.${konu ? `\n🎬 ${kisa(konu, 300)}` : ""}`, [[dugme("🔄 Tekrar Dene", `/dizi_yaz ${k}`)], GERI]);
  };
  if (!fikir) return tekrar();
  d.ad ||= plan?.ad || kisa(fikir.replace(/[.,!?].*$/s, "").split(" ").slice(0, 4).join(" "), 40);
  d.tarz ||= plan?.tarz || "";
  await de(o, `⏳ "${d.ad}" ${no}. bölümün senaryosu yazılıyor...\n🎬 ${fikir}${env.YAZIM_NOTU || ""}`);
  const sure = Math.max(EN_AZ_SURE, kayitli.sure);
  const bolum = { id: d.id, ad: d.ad, bolum: no, karakter: d.karakter, anlatici: d.anlatici, okur: d.okur, onceki, gecis: plan?.gecis || "", ...taninanlar(d.bolumler), sesler: d.sesler };
  // Kahramanı sabitlemek için tarz da belli olmalı (uretimPaketi).
  const tarz = d.tarz || (d.karakter ? "sinematik" : "");
  // ton: cümle uzunluğu, bölümü okuyacak sesin hızına göre yazılır
  const ayar = { ...kayitli, sure, sahne: Math.ceil(sure / 5), ...(d.karakter ? { karakter: d.karakter } : {}), ...(d.foto ? { foto: d.foto } : {}), ...(d.anlatici ? { ton: d.anlatici } : {}) };
  const paket = await a.uretimPaketi(env, diziKonusu(fikir, bolum), tarz, ayar, bitis - Date.now());
  if (!paket) return tekrar();
  const is = diziUygula(a.isKur(fikir, tarz, ayar, paket), bolum);
  const kusurlar = [...(paket.kusurlar || []), ...vakitUyarisi(plan?.vakit, bolumNotu(is, d.karakter).dunya)];
  // Senaryo yazılırken kuyruk ve diziler değişmiş olabilir: yazmadan hemen önce yeniden okunur.
  const kuyruk = await a.kuyrukOku(env);
  if (kuyruk.length >= 30) return de(o, "⚠️ Kuyruk dolu (30 iş). Önce birkaçını üret veya sil.", [GERI]);
  // Aynı bölüm bu arada başka yerden (site, konu yanıtı) yazıldıysa ikincisi eklenmez: dizide aynı numaralı iki bölüm olurdu.
  const oteki = kuyruk.find((k) => k.dizi?.id === d.id && k.dizi.bolum >= no && !kuyruk0.some((x) => x.id === k.id));
  if (oteki) return de(o, `⚠️ Bu arada dizinin ${oteki.dizi.bolum}. bölümü yazıldı, ikincisi kuyruğa EKLENMEDİ.\n📌 ${oteki.baslik}`, [[dugme("✏️ Aç ve Düzenle", `/is ${oteki.id}`)], [dugme(`➡️ ${oteki.dizi.bolum + 1}. Bölümü de Yaz`, `/dizi_bolum ${d.id}`)], GERI]);
  await env.CHAT_MEMORY.put("uret_kuyruk", JSON.stringify([...kuyruk, is]));
  const liste = await dizileriOku(o);
  if (!liste.some((x) => x.id === d.id)) await dizileriYaz(o, [...liste, d]);
  await diziyeIsle(o, is, d.bolumler);
  if (no === 1) await a.konuKaydet(env, fikir).catch(() => {});
  return de(
    o,
    `✅ BÖLÜM KUYRUĞA EKLENDİ (sıra ${kuyruk.length + 1})\n📺 ${d.ad} • ${no}. bölüm\n📌 ${is.baslik}\n${is.sure} sn • ${is.cozunurluk}\n\n🎯 ${fikir}\n\n${is.konusanlar ? "🎭 Konuşmalar\n" : "🎙 "}${sozMetni(is)}` +
      (kusurlar.length ? `\n\n⚠️ ${kusurlar.join(", ")}` : ""),
    [[dugme("▶️ Podu Aç ve Üret", "/uret_baslat")], [dugme("✏️ Aç ve Düzenle", `/is ${is.id}`), dugme("🗑 Sil", `/uret_sil ${is.id}`)], [dugme(`➡️ ${no + 1}. Bölümü de Yaz`, `/dizi_bolum ${d.id}`)], [dugme("📋 Kuyruk", "/kuyruk"), dugme("📺 Dizilerim", "/dizi")]]
  );
}

const yeniDizi = (ek = {}) => ({ id: `d${Date.now().toString(36)}`, ad: "", tarz: "", karakter: "", anlatici: "", bolumler: [], ...ek });
/** ek: konuşmalı dizi ekranından gelen { konusma, tur }. */
export const diziBaslat = (o, konu = "", butce, ek = {}) => bolumYaz(o, yeniDizi(ek), konu, butce);

export async function diziSurdur(o, id, konu = "", butce) {
  const d = (await dizileriOku(o)).find((x) => x.id === id);
  return d ? bolumYaz(o, d, konu, butce) : de(o, "Bu dizi artık kayıtlı değil.", [GERI]);
}

/** Üretilmiş bir videoyu dizinin 1. bölümü sayıp devamını yazar; zaten bir dizinin bölümüyse diziyi sürdürür. */
async function devamYaz(o, is) {
  const liste = await dizileriOku(o);
  const var_ = liste.find((d) => d.id === is.dizi?.id || d.bolumler.some((b) => b.id === is.id));
  if (var_) return bolumYaz(o, var_, "");
  // Eski kayıtlarda ayrı tarif yok: her sahne metni kahramanın tarifiyle başlar.
  const karakter = is.dizi?.karakter || is.karakter || String(is.sahne_promptlari?.[0] || "").split(/\.\s/)[0].trim();
  const tarz = Object.hasOwn(o.a.TARZLAR, is.tarz) ? is.tarz : Object.keys(o.a.TARZLAR).find((k) => o.a.TARZLAR[k].ad === is.tarz) || "";
  const ilk = { no: is.dizi?.bolum || 1, id: is.id, baslik: is.baslik || kisa(is.konu, 90), ...bolumNotu(is, karakter), ts: Date.now() };
  return bolumYaz(o, yeniDizi({ ...(is.dizi ? { id: is.dizi.id, ad: is.dizi.ad } : {}), tarz, karakter, anlatici: is.anlatici || "", ...okuruSabitle(is, {}).okur, ...(is.foto ? { foto: is.foto } : {}), bolumler: [ilk] }), "");
}

// ───────── Ekranlar ─────────
async function listeEkrani(o) {
  const liste = (await dizileriOku(o)).slice().reverse();
  await de(
    o,
    ["📺 DİZİ MODU", "Aynı kahramanla süren bölümler: görünüşü ve anlatıcısı değişmez, her bölüm öncekini hatırlar.", "", ...(liste.length ? liste.slice(0, 20).map((d) => `• ${d.ad}: ${d.bolumler.length} bölüm`) : ["Henüz dizin yok. Fikrini yaz ya da bana bırak."])].join("\n"),
    [...liste.slice(0, 20).map((d) => [dugme(`📺 ${kisa(d.ad, 40)} • ${d.bolumler.length} bölüm`, `/dizi_ac ${d.id}`)]), [dugme("🎲 Yeni Dizi, Sen Kur", "/dizi_yeni"), dugme("✍️ Kendi Fikrim", "/dizi_yazdir fikir")], [dugme("⬅ Yeni Video", "/kat_video"), dugme("🏠 Ana Ekran", "/panel")]]
  );
}

async function diziEkrani(o, id, not = "") {
  const [liste, kuyruk, gecmis] = await Promise.all([dizileriOku(o), o.a.kuyrukOku(o.env), oku(o, "uretim_gecmis", [])]);
  const d = liste.find((x) => x.id === id);
  if (!d) return listeEkrani(o);
  const b = yasayanBolumler(d, kuyruk, gecmis);
  const isaret = (x) => (kuyruk.some((k) => k.id === x.id || (k.dizi?.id === id && k.dizi.bolum === x.no)) ? "⏳" : "✅");
  const no = (b.at(-1)?.no || 0) + 1;
  await de(
    o,
    [not, `📺 ${d.ad}`, `${o.a.TARZLAR[d.tarz]?.ad || ""}${d.anlatici ? ` • 🎙 ${d.anlatici}` : ""}`, "", ...(b.length > 15 ? [`... ilk ${b.length - 15} bölüm gizlendi`] : []), ...b.slice(-15).map((x) => `${isaret(x)} ${x.no}. ${kisa(x.baslik.replace(/ \| Bölüm \d+$/, ""), 80)}`), ...(b.length ? ["", "✅ üretildi  ⏳ kuyrukta"] : ["Bölümü yok."])].filter((x, i) => i || x).join("\n"),
    [[dugme(`➡️ ${no}. Bölümü Yaz`, `/dizi_bolum ${id}`)], [dugme("✍️ Konusunu Ben Vereyim", `/dizi_yazdir konu ${id}`)], [dugme("✏️ Adını Değiştir", `/dizi_yazdir ad ${id}`), dugme("🗑 Diziyi Sil", `/dizi_sil ${id}`)], GERI]
  );
}

// ───────── Yanıtla girilen metinler ─────────
const ISTEMLER = {
  fikir: { ad: "Yeni dizi fikri", ne: "Kahramanı ve hikâyeyi anlat, ilk bölümü yazayım.", ornek: "Örn: denizden korkan küçük bir korsan" },
  konu: { ad: "Bölüm konusu", ne: "Bu bölümde ne olsun?", ornek: "Örn: kayıp haritayı bulsun" },
  ad: { ad: "Dizi adı", ne: "Dizinin yeni adını yaz (en çok 40 harf).", ornek: "Yeni ad" },
};

/** Dizi istemine verilen yanıtsa uygular; değilse false. */
export async function diziYaniti(o, istem, metin) {
  const [, ad, id] = String(istem || "").match(/^📺 (.+?)(?: • #([\w-]+))?\n/) || [];
  const tur = Object.keys(ISTEMLER).find((k) => ISTEMLER[k].ad === ad);
  if (!tur || metin.startsWith("/")) return false;
  if (tur === "ad") {
    const yeni = o.a.tekSatir(metin).replace(/["“”]/g, "");
    const liste = await dizileriOku(o);
    const d = liste.find((x) => x.id === id);
    if (!d || yeni.length < 2 || yeni.length > 40) await de(o, d ? "⚠️ Ad 2-40 harf olmalı. Aynı mesaja yeniden yanıtla." : "Bu dizi artık kayıtlı değil.", [GERI]);
    else {
      d.ad = yeni;
      await dizileriYaz(o, liste);
      await diziEkrani(o, id, "✅ Ad değişti, yeni bölümlerde geçerli.");
    }
    return true;
  }
  const k = await kartla(o);
  await (tur === "fikir" ? diziBaslat(k, metin) : diziSurdur(k, id, metin));
  return true;
}

/** Uzun iş tek mesajda ilerlesin: düğmeden gelmediyse önce kart açılır. */
async function kartla(o) {
  const messageId = o.messageId || (await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: "📺 Hazırlanıyor..." }))?.result?.message_id;
  return { ...o, messageId };
}

/** Dizi komutuysa çalıştırıp true döner. */
export async function diziKomutu(cmd, parts, o) {
  const [, p1 = "", p2 = ""] = parts;
  if (cmd === "/dizi") await listeEkrani(o);
  else if (cmd === "/dizi_ac") await diziEkrani(o, p1);
  else if (cmd === "/dizi_yeni") await diziBaslat(await kartla(o), parts.slice(1).join(" ").trim());
  else if (cmd === "/dizi_bolum") await diziSurdur(await kartla(o), p1, parts.slice(2).join(" ").trim());
  else if (cmd === "/dizi_yazdir" && Object.hasOwn(ISTEMLER, p1)) {
    const t = ISTEMLER[p1];
    await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `📺 ${t.ad}${p2 ? ` • #${p2}` : ""}\n${t.ne} Bu mesaja yanıt olarak gönder.`, reply_markup: { force_reply: true, input_field_placeholder: t.ornek } });
  } else if (cmd === "/dizi_yaz") {
    const plan = await oku(o, `dizi_plan:${p1}`);
    if (!plan) await de(o, "Bu denemenin süresi doldu.", [GERI]);
    // Düğme saatler sonra basılabilir: arada yazılan bölümler saklanan kopyada yoktur, kayıtlı dizi geçerlidir.
    else await bolumYaz(await kartla(o), (await dizileriOku(o)).find((x) => x.id === plan.d.id) || plan.d, plan.konu);
  } else if (cmd === "/dizi_sil") {
    const liste = await dizileriOku(o);
    const d = liste.find((x) => x.id === p1);
    if (!d) await listeEkrani(o);
    else if (p2 !== "evet") await de(o, `🗑 "${d.ad}" dizisi silinsin mi?\nVideoların ve kuyruktaki bölümlerin durur, yalnız dizi kaydı silinir.`, [[dugme("🗑 Evet, Sil", `/dizi_sil ${p1} evet`), dugme("Vazgeç", `/dizi_ac ${p1}`)]]);
    else {
      await dizileriYaz(o, liste.filter((x) => x !== d));
      await listeEkrani(o);
    }
  } else if (cmd === "/devam") {
    const is = await oku(o, `is_yedek:${p1}`);
    if (is?.foto?.tanitim) await de(o, "Ürün tanıtımının devamı olmaz. Aynı ürüne yeni bir tanıtım yapabilirsin.", [[dugme("🛍 Ürünlerim", "/tanitim")]]);
    else if (is && !is.bolumler) await devamYaz(await kartla(o), is);
    else await de(o, "Bu videonun senaryosu artık kayıtlı değil, devamı yazılamıyor.", [GERI]);
  } else return false;
  return true;
}
