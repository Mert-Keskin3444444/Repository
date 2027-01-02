/**
 * Botun kendini denemesi, onarması ve geliştirmesi.
 *
 * Deneme: yeni sürüm yayınlanınca tools/onarim/yayinla.mjs bu uçtan canlı botun ekranlarını açtırır; biri kırıksa önceki sürüme döner.
 * Deneme sohbete mesaj atmaz, kayda yazmaz, para harcatan hiçbir şeye dokunmaz.
 *
 * Onarım ve geliştirme: GitHub'da 10 dakikada bir çalışan tools/onarim/onar.mjs defteri okur. Hatayı yeniden kurar ya da istenen özelliği
 * ele alır, kodu buradaki yapay zekâ ucuna yazdırır, dener ve sonucu bildirir. Canlı botta depo anahtarı yoktur: kodunu kendisi değiştiremez,
 * defteri tutar ve Mert'e haber verir. Pod gerekmez.
 */
import { yedekArama } from "./arama.js";
import { canliCevap, DEPREM_YOK, HAVA_YOK } from "./canli_bilgi.js";
import { ANA, baglanti, ciz, dugme, e, kisa, tarih, uretimDurumu, uretiyorMu } from "./panel.js";
import { DEFTER, DEFTER_BOYU, GIZLI_KAYIT, KASET_SN, kasetAdi, kasetYazisi, kaydet, onariciCalisiyor, ozet } from "./kaset.js";
import { dilekSatirlari, dilekUnut } from "./dilek.js";
import { cfSor, groqSor } from "./model.js";
import { kendiRaporu, RAPOR_GUN, raporSatirlari } from "./kendi_rapor.js";
import { alistirmaYaz, bilinenler, dersOku, dersUnut, NEDENLER } from "./ogren.js";
import { OZELLIKLER } from "./ozellik_liste.js";
import { sirYedegi } from "./sir_yedegi.js";

/** Yalnız okuyan ekranlar. "/" ile başlayan düğme, ötekiler Mert'in yazdığı mesaj gibi işlenir. */
export const DENENEN_EKRANLAR = ["/panel", "/kat_video", "/uret_sihirbaz", "/kuyruk", "/gecmis", "/onaylar", "/otofabrika", "/ayarlar", "/video_ayar", "/yardim", "/onarim", "/onarim ders", "/onarim neden", "/nerede", "/otopilot", "/sosyal",
  "/hesaplar", "/karne", "/takvim", "/inceleme", "/kusur", "/fikir", "/gunler", "/kazanc", "/imza", "/sesim", "/muzigim", "/telaffuz", "/yorum", "/foto", "/tanitim", "/plan", "kuyruk", "/yenilikler", "/ozellikler", "/key", ...Object.values(OZELLIKLER).map((x) => x.komut)];
const ETIKETLER = new Set(["b", "i", "u", "s", "a", "code", "pre", "blockquote", "tg"]);

/** Telegram'ın reddedeceği ya da içi bozuk mesajın kusuru, sağlamsa "". Mesajın kendisi yazılmaz: yayın günlüğü herkese açık. */
export function ekranKusuru(m) {
  const metin = String(m.text || "");
  if (!metin.trim()) return "boş mesaj";
  if (metin.length > 4096) return "4096 harften uzun mesaj";
  if (/\bundefined\b|\bNaN\b|\[object /.test(metin)) return "metinde undefined, NaN ya da [object";
  if (m.parse_mode === "HTML") {
    const acik = [];
    for (const [, kapat, ad] of metin.matchAll(/<(\/?)([a-z]+)[^>]*>/g)) {
      if (!ETIKETLER.has(ad)) return `izinsiz etiket <${ad}>`;
      if (!kapat) acik.push(ad);
      else if (acik.pop() !== ad) return `yanlış kapanan etiket </${ad}>`;
    }
    if (acik.length) return `kapanmayan etiket <${acik.at(-1)}>`;
    if (/<(?!\/?[a-z])/.test(metin)) return "kaçırılmamış < işareti";
  }
  for (const d of (m.reply_markup?.inline_keyboard || []).flat()) {
    if (!d?.text) return "yazısız düğme";
    if (d.callback_data && new TextEncoder().encode(d.callback_data).length > 64) return "64 baytı aşan düğme";
  }
  return "";
}

/** Ekranı canlı kayıtla açar; mesajlar Telegram'a gitmez, kayıt değişmez. Dönen ortamın kaseti ekranın okuduğu her şeyi taşır. */
async function kuruAc(env, isle, ekran) {
  const mesajlar = [];
  const kv = env.CHAT_MEMORY;
  const id = Number(env.TELEGRAM_USER_ID);
  const chat = { id }, from = { id };
  const istek = ekran.startsWith("/") ? { callback_query: { data: ekran, from, message: { message_id: 1, chat } } } : { message: { text: ekran, from, chat } };
  const kuru = kaydet({
    ...env,
    KASET: undefined,
    KASET_DENE: true, // hata kaydı açıkken: Mert'in her dokunuşu o yoldan geçer
    YAZIM_NOTU: undefined,
    YAZAR: undefined,
    AI: undefined,
    CHAT_MEMORY: { get: (ad, tur) => kv.get(ad, tur), list: (ek) => kv.list(ek), put: async () => {}, delete: async () => {} },
    TELEGRAM_BOT_TOKEN: async (metod, veri) => {
      if (veri?.text) mesajlar.push(veri);
      return { ok: true, result: { message_id: 1 } };
    },
  }, "mesaj", istek);
  await isle(kuru, istek);
  return { mesajlar, kuru };
}

/** Ekranın şimdiki hâlinin kaseti: onarıcı aynı ekranı aynı kayıtlarla yeniden açar. */
const ekranKaydi = async (env, isle, ekran) => kasetYazisi((await kuruAc(env, isle, ekran)).kuru);

/** Ekran açılıyorsa "", açılmıyorsa kusuru. */
async function ekranDene(env, isle, ekran) {
  const { mesajlar } = await kuruAc(env, isle, ekran);
  if (!mesajlar.length) return "ekran hiç mesaj göndermedi";
  // Dış bağlantı kopukluğu sürümün kusuru değildir: eski sürüme dönmek onu düzeltmez.
  const hata = mesajlar.map((m) => String(m.text)).find((t) => /^Hata:/.test(t) && !/bağlantı kurulamadı/.test(t));
  return hata ? hata.split("\n")[0].slice(0, 200) : mesajlar.map(ekranKusuru).find(Boolean) || "";
}

const ZAMANLAYICI = "zamanlayici";
/**
 * 15 dakikalık zamanlayıcının bir turu, canlı kayıtla. Ortam sıfırdan kurulur: anahtar, yapay zekâ ve ortak kayıt verilmez, bu yüzden dışarıda
 * hiçbir şeyi değiştiremez. Zamanlayıcı kod hatasını yutup deftere yazar; deneme onu orada görür. Yalnız adı döner: yayın günlüğü herkese açık.
 */
async function zamanlayiciDene(env, zamanla) {
  const kv = env.CHAT_MEMORY;
  let hata = "";
  await zamanla({}, {
    KASET_DENE: true, SURUM: env.SURUM, TELEGRAM_USER_ID: env.TELEGRAM_USER_ID,
    TELEGRAM_BOT_TOKEN: async () => ({ ok: true, result: { message_id: 1 } }),
    YAZAR: { idFromName: (ad) => ad, get: () => ({ fetch: async () => new Response("alindi") }) },
    CHAT_MEMORY: {
      get: async (ad, tur) => (GIZLI_KAYIT.test(ad) ? null : kv.get(ad, tur)),
      list: (ek) => kv.list(ek),
      delete: async () => {},
      put: async (ad, deger) => {
        const k = ad === DEFTER && JSON.parse(deger).at(-1);
        if (k) hata ||= `${k.ad} (${k.islev})`;
      },
    },
  });
  return hata;
}

/**
 * Resimden anlama ölçümü: canlı botun gerçek görsel modelleri uydurma bir resmi okur. { resim: base64, sozler: [resmin altındaki yazı, sonraki mesajlar], defter }.
 * Ortam sıfırdan kurulur: canlı kayıt, pod, YouTube ve GitHub anahtarı verilmez, mesajlar Telegram'a gitmez. Dönen: her söze botun yazdıkları.
 */
async function gorselDene(env, isle, { resim, sozler = [""], defter = [] }) {
  const sayac = `onarim_gorsel:${bugun()}`, n = Number((await env.CHAT_MEMORY.get(sayac, "text")) || 0); // görsel modellerin hakkı ayrıdır
  if (n >= GUNLUK_GORSEL) return { hata: "günlük hak doldu" };
  await env.CHAT_MEMORY.put(sayac, String(n + sozler.length), { expirationTtl: 2 * 86400 });
  const kayit = new Map([[DEFTER, JSON.stringify(defter)], ["onarim_nabiz", String(Date.now())]]), id = Number(env.TELEGRAM_USER_ID), kisi = { from: { id }, chat: { id } };
  let mesajlar = [];
  const kuru = {
    KASET_DENE: true, SURUM: env.SURUM, TELEGRAM_USER_ID: env.TELEGRAM_USER_ID, GROQ_API_KEY: env.GROQ_API_KEY, AI: env.AI,
    DENEME_RESMI: Uint8Array.from(atob(String(resim)), (x) => x.charCodeAt(0)).buffer,
    CHAT_MEMORY: { get: async (ad, tur) => { const v = kayit.get(ad) ?? null; return v && (tur?.type || tur) === "json" ? JSON.parse(v) : v; }, put: async (ad, v) => void kayit.set(ad, String(v)), delete: async (ad) => void kayit.delete(ad), list: async () => ({ keys: [], list_complete: true }) },
    TELEGRAM_BOT_TOKEN: async (metod, veri) => (veri?.text && mesajlar.push(String(veri.text).replace(/<[^>]+>/g, "")), { ok: true, result: { message_id: 1 } }),
  };
  const yanitlar = [];
  for (const [i, soz] of sozler.slice(0, 4).entries()) {
    mesajlar = [];
    const bas = Date.now();
    await isle(kuru, { update_id: bas, message: i ? { message_id: 10 + i, text: soz, ...kisi } : { message_id: 9, caption: soz, photo: [{ file_id: "deneme", width: 900, height: 1200 }], ...kisi } });
    yanitlar.push({ soz, yanit: mesajlar.join("\n---\n"), sn: Math.round((Date.now() - bas) / 1000) });
  }
  return { yanitlar, okunan: JSON.parse(kayit.get("son_gorsel") || "null")?.yazilar || "", defter: JSON.parse(kayit.get(DEFTER)).map((k) => [k.imza, k.durum]) };
}

// ───────── Onarıcının uçları ─────────
/** Onarımın sınırları: bot ekranında ve onarıcıda aynı sayılar geçer. */
export const GUNLUK_IS = 6;
export const IS_BASINA_DENEME = 3;
const GUNLUK_YZ = 20, GUNLUK_YARGI = 16; // Groq'un günlük hakkı senaryo yazımıyla ortak; yargıç Cloudflare'de çalışır, ayrı sayılır
const GECE_HAKKI = 2; // yapılamayan iş en çok bu kadar gece yeniden denenir
/** Güçlü model günde kaç kez yazar: Cloudflare'in bedava hakkını senaryo ve önizleme de yer, gündüz bir kez; hakkın yenilenmesine dört saat kala artanı kullanılır. */
const gucluHakki = (ts = Date.now()) => (new Date(ts).getUTCHours() < 20 ? 1 : 3);
/** Kendi bulduğu iş gündüz bundan çok yazdırmaz: kalan Mert'in isteklerine ve hatalara durur. Son dört saatte artan hak nasılsa yanacak: gündüz iki fikir yazan bot, yapamadığını gece yeniden denemeye hak bulamıyordu. Üçü yine Mert'e durur. */
const kendiPayi = (ts = Date.now()) => (new Date(ts).getUTCHours() < 20 ? 12 : GUNLUK_YZ - 3);
const GUNLUK_GORSEL = 24; // resimden anlama ölçümünde söz sayısı: üç resmin bir turu 7 söz
const GUNLUK_OLCUM = 40; // yaklaşık 2.500 token'lık birim; ölçüm onarımın hakkından yemez
const ALISTIRMA_PAYI = 12; // elle başlatılan sınav bu kadarını bırakır: 31 Aralık 2026'da sınav hakkın tamamını yedi, bot o gün kendi alıştırmasını yapamadı
const deftere = async (kv) => (await kv.get(DEFTER, "json").catch(() => null)) || [];
const bugun = () => new Date().toISOString().slice(0, 10);

// Botun kendi fikirlerinden Mert'in beğendikleri ve geri aldıkları: yeni fikir üretirken bunlara bakar. Mert'in istekleri buraya girmez.
const ZEVK = "onarim_zevk";
async function zevkeYaz(kv, liste, k) {
  const zevk = (await kv.get(ZEVK, "json").catch(() => null)) || {};
  for (const ad of ["begenilen", "istenmeyen"]) zevk[ad] = [...(zevk[ad] || []).filter((x) => x !== k.yer), ...(ad === liste ? [k.yer] : [])].slice(-12);
  await kv.put(ZEVK, JSON.stringify(zevk));
}

async function durumOku(env) {
  const kv = env.CHAT_MEMORY;
  const [defter, kapali, geri, nabiz, zevk] = await Promise.all([deftere(kv), kv.get("onarim_kapali", "text"), kv.get("onarim_geri", "text"), kv.get("onarim_nabiz", "text"), kv.get(ZEVK, "json").catch(() => null)]);
  // Video üretilirken yeni sürüm yayınlanmaz: podun haberleri yarıda kalmasın.
  const uretiyor = uretiyorMu(await uretimDurumu(async (_, ad, varsayilan, tur) => (await kv.get(ad, tur || "text").catch(() => null)) ?? varsayilan, env));
  return { surum: env.SURUM || "", kapali: Boolean(kapali), geri, uretiyor, defter, tetik: Boolean(env.GITHUB_TOKEN), nabiz: Number(nabiz || 0), zevk: zevk || {} };
}
const ARAMA_OLCUMU = "arama_olcumu";
/** Botun internet araması sonuç veriyor mu: günde bir kez denenir. Arama sitesi robot sanıp boş sayfa verirse bot "bulamadım" der, nedeni başka yerde görünmez. */
async function aramaOlc(o) {
  const kv = o.env.CHAT_MEMORY;
  const eski = o.a?.webSearch ? await kv.get(ARAMA_OLCUMU, "json") : null;
  if (!o.a?.webSearch || (eski?.gun === bugun() && eski.hava !== undefined)) return;
  const say = (x) => String(x || "").split("\n").filter((l) => l.startsWith("- ")).length, soru = "İstanbul nüfusu";
  const [n, yedek, hava, deprem] = await Promise.all([o.a.webSearch(soru).then(say, () => 0), yedekArama(soru).then(say), canliCevap({ ne: "hava", yer: [], gun: 0 }), canliCevap({ ne: "deprem", il: "" })]);
  await kv.put(ARAMA_OLCUMU, JSON.stringify({ gun: bugun(), n, yedek, hava: Number(hava !== HAVA_YOK), deprem: Number(deprem !== DEPREM_YOK) }));
}
const yanitladi = (x) => (x === undefined ? "ölçülmedi" : x ? "yanıtladı" : "yanıtlamadı");
/** Onarıcının sorusu: bakıldığı da yazılır. */
async function durumUcu(env) {
  const durum = await durumOku(env);
  if (Date.now() - durum.nabiz > 20 * 60000) await env.CHAT_MEMORY.put("onarim_nabiz", String(Date.now()));
  const [rapor, arama] = await Promise.all([kendiRaporu(env).catch(() => null), env.CHAT_MEMORY.get(ARAMA_OLCUMU, "json").catch(() => null)]);
  const aramaYazisi = arama?.gun ? [`🔎 İnternet araması (${arama.gun}): DuckDuckGo ${arama.n || 0}, Vikipedi ve haberler ${arama.yedek ?? "ölçülmedi"} sonuç. Hava kaynağı ${yanitladi(arama.hava)}, deprem kaynağı ${yanitladi(arama.deprem)}.`] : [];
  return { ...durum, ...(rapor && { rapor, raporYazisi: [...raporSatirlari(rapor), ...aramaYazisi] }) }; // yalnız sayılar: onarıcının günlüğü herkese açık
}

const TETIK_ARASI = 14 * 60000, BOS_TUR = 50 * 60000;
/**
 * Onarıcıyı GitHub'da hemen başlatır. GitHub'ın kendi zamanlayıcısı bu depoda saatlerce gecikebildiği için işi olan bot onu kendisi çağırır.
 * Anahtar yoksa ya da kabul edilmezse iş defterde kalır, zamanlayıcının sırasını bekler. Dönen: başladı mı.
 */
async function tetikle(o, hemen = false) {
  const kv = o.env.CHAT_MEMORY;
  if (!o.env.GITHUB_TOKEN) return false;
  const son = (await kv.get("onarim_tetik", "json")) || { ts: 0 };
  if (!hemen && Date.now() - son.ts < TETIK_ARASI) return !son.hata;
  const r = await fetch(`https://api.github.com/repos/${o.a.GITHUB_REPO}/dispatches`, {
    method: "POST", signal: AbortSignal.timeout(9000), body: JSON.stringify({ event_type: "bot-onarim" }),
    headers: { Authorization: `Bearer ${o.env.GITHUB_TOKEN}`, Accept: "application/vnd.github+json", "User-Agent": "MertEngineBot" },
  }).catch(() => null);
  const biter = Date.parse(r?.headers.get("github-authentication-token-expiration") || "") || 0; // süresiz anahtarda yoktur
  await kv.put("onarim_tetik", JSON.stringify({ ts: Date.now(), hata: r?.ok ? "" : r ? `HTTP ${r.status}` : "bağlantı yok", ...(biter && { biter }) }));
  return Boolean(r?.ok);
}
/** GitHub anahtar açarken 30 günlük süre önerir. Bitmesine 14 gün kala ve bitince üç günde bir yazılır: o anahtarsız uyandırma da onarım da GitHub'ın saatlerce geciken sırasına kalır. */
async function jetonHaberi(o) {
  const kv = o.env.CHAT_MEMORY, { hata, biter } = (await kv.get("onarim_tetik", "json")) || {};
  const kalan = hata === "HTTP 401" ? 0 : biter ? Math.max(1, Math.ceil((biter - Date.now()) / 86400000)) : null;
  if (kalan === null || kalan > 14 || (await kv.get("github_anahtar_haber", "text"))) return;
  await kv.put("github_anahtar_haber", "1", { expirationTtl: 3 * 86400 });
  await ciz(
    o,
    [
      `🔑 <b>GITHUB ANAHTARI ${kalan ? `${kalan} GÜN SONRA BİTİYOR` : "GEÇERSİZ"}</b>`,
      `Bot video yapmayı ve yayınlamayı sürdürür. Anahtar ${kalan ? "biterse" : "yenilenene kadar"} kapandığında dakikalar yerine saatler sonra uyanır, hatalarını da geç onarır.`,
      "", "Telefondan iki dakikada yenilersin:",
    ],
    [[dugme("🔑 Anahtarı Yenile", "+/anahtarlar github", "primary")], [dugme("📒 Hata Defteri", "+/onarim")]]
  );
}

/** Önce Groq'un 120b'si, hakkı dolduysa Cloudflare'deki aynı model; yargic: sonucu okuyan başka bir model; uzun: dosyanın tamamı yazılacak; guclu: zor iş, önce daha güçlü model; kendi: botun kendi fikri; olcum: başarı ölçümü; alistirma: ölçümü botun kendi alıştırması istiyor; az: az düşünsün. Yanıt { model, metin } ya da { hata, dolu, bos: yanıt hakkı düşünürken bitti }. */
async function yamaYazdir(env, { mesajlar, yargic, uzun, kendi, olcum, alistirma, az, guclu, araclar }) {
  const kv = env.CHAT_MEMORY, sayac = `onarim_${olcum ? "olcum" : yargic ? "yargi" : "yz"}:${bugun()}`;
  const n = Number((await kv.get(sayac, "text")) || 0);
  if (n >= (olcum ? GUNLUK_OLCUM - (alistirma ? 0 : ALISTIRMA_PAYI) : yargic ? GUNLUK_YARGI : kendi ? kendiPayi() : GUNLUK_YZ)) return { hata: "günlük hak doldu", dolu: true };
  const govde = { messages: mesajlar, temperature: 0.2, reasoning_effort: az ? "low" : "medium", ...(olcum && araclar && { tools: araclar, tool_choice: "auto", disable_tool_validation: true }) }; // araclar: asistanın sohbeti ölçülürken
  const oku = (d) => d?.choices?.[0]?.message?.content || d?.response || d?.output?.flatMap((x) => x.content || []).find((c) => c.type === "output_text")?.text || "";
  const denenen = [];
  // Groq istekle yanıtı birlikte sayar, dakikada 8.000 token'ı aşan isteği hiç işlemez. Ölçülen en sık kod isteği 2,71 harf/token (gpt-oss'un kendi sayacıyla, 14 istek).
  const yanitHakki = araclar ? 2200 : Math.max(1900, Math.min(4500, 7800 - Math.ceil(mesajlar.reduce((n, m) => n + m.content.length, 0) / 2.7))); // 2200: canlı asistanın sınırı (asistan.js MODELLER)
  const gemma = ["cloudflare gemma-4-26b", async () => env.AI && (await cfSor(env, "@cf/google/gemma-4-26b-a4b-it", { messages: mesajlar, max_tokens: 1500 }, { messages: mesajlar, max_tokens: 1500 })).d];
  const groq = (ad) => [`groq ${ad}`, async () => {
    const gonder = async (hak) => (await groqSor(env, { ...govde, model: `openai/${ad}`, max_completion_tokens: hak }, 60000)).d;
    const d = await gonder(yanitHakki), [, sinir, istenen] = String(d?.error?.message || "").match(/too large.*Limit (\d+), Requested (\d+)/s) || [];
    const kalan = yanitHakki - (istenen - sinir) - 50; // tahmin tutmadıysa servis fazlasını söyler: yanıta o kadar az yer bırakılıp bir kez daha sorulur
    return kalan > 1000 && kalan < yanitHakki ? gonder(kalan) : d;
  }];
  const cf120 = ["cloudflare gpt-oss-120b", async () => env.AI && (await cfSor(env, "@cf/openai/gpt-oss-120b", { ...govde, max_tokens: 6000 }, { messages: mesajlar, max_tokens: 6000 })).d];
  // Kod yazmakta gpt-oss-120b'den iyi, ama bir yanıtı ücretsiz günlük hakkın yaklaşık onda birini yer. Hakkı dolduysa ya da susarsa ötekiler yazar.
  const gucluSayaci = `onarim_guclu:${bugun()}`, gucluN = guclu ? Number((await kv.get(gucluSayaci, "text")) || 0) : Infinity;
  const kimi = ["cloudflare kimi-k2.5", async () => {
    if (!env.AI) return null;
    await kv.put(gucluSayaci, String(gucluN + 1), { expirationTtl: 2 * 86400 });
    return (await cfSor(env, "@cf/moonshotai/kimi-k2.5", { messages: mesajlar, max_tokens: 5000 }, { messages: mesajlar, max_tokens: 5000 })).d;
  }];
  let sayildi = false;
  for (const [model, sor] of [
    ...(gucluN < gucluHakki() ? [kimi] : []),
    ...(yargic ? [gemma] : []),
    ...(olcum ? [groq("gpt-oss-20b")] : [groq("gpt-oss-120b"), cf120]),
  ]) {
    const d = await sor().catch((h) => ({ error: { message: String(h?.message || h) } }));
    const metin = oku(d);
    if (d && !d.error && !sayildi) {
      // Servisin hiç işlemediği istek haktan sayılmaz. Ölçüm canlı sohbetin modelini paylaşır, onun günlük 200.000 token'ı var: uzun soru okuttuğu kadar sayılır, en çok yarısını yer.
      const yenen = olcum && d.usage ? (d.usage.prompt_tokens || 0) - (d.usage.prompt_tokens_details?.cached_tokens || 0) + (d.usage.completion_tokens || 0) : 0;
      await kv.put(sayac, String(n + Math.max(1, Math.round(yenen / 2500))), { expirationTtl: 2 * 86400 });
      sayildi = true;
    }
    const cagri = d?.choices?.[0]?.message?.tool_calls;
    // Düşünürken hakkı biten model yamayı yarıda keser ("DOSYA:" deyip kalır): boş yanıt gibi bir kez daha, az düşünerek sorulur.
    if (metin || cagri?.length) return { model, metin, ...(cagri?.length && { cagri }), ...(olcum && d.usage && { okunan: [d.usage.prompt_tokens, d.usage.prompt_tokens_details?.cached_tokens || 0] }), ...(!uzun && !yargic && !az && d.choices?.[0]?.finish_reason === "length" && { bos: true }) };
    denenen.push(`${model}: ${String(d?.error?.message || "boş yanıt").replace(/ in organization `[^`]*`| service tier `[^`]*`/g, "").slice(0, 200)}`); // hesap adı herkese açık günlüğe düşmesin
  }
  return { hata: denenen.join(" | "), ...(sayildi && !az && { bos: true }) };
}

/** Düzelen ekranın değişen satırları, Mert'in kendi kayıtlarıyla. */
const farkYazisi = (fark) =>
  [["Önce", fark?.once], ["Şimdi", fark?.simdi]].filter(([, s]) => s?.length).map(([ad, s]) => `\n\n<b>${ad}:</b>\n${s.slice(0, 4).map((x) => e(kisa(x, 160))).join("\n")}`).join("");
const SONUC_YAZISI = {
  onarildi: (k, fark) =>
    k.ad === "yanlis"
      ? `✅ <b>Yazdığın hatayı düzelttim</b>\n${e(k.yer)}\n\n${e(k.not || "")}${farkYazisi(fark)}`
      : k.ad === "istek"
      ? `✅ <b>${k.kendi ? "Kendimi geliştirdim" : "İstediğin değişiklik yayında"}</b>\n${e(k.yer)}\n\n${e(k.not || "")}`
      : `✅ <b>Bir hatamı kendim onardım</b>\n${e(k.yer)} artık çalışıyor. ${e(k.not || "")}\nDenedim, bütün testler geçti, yeni sürüm yayında.`,
  birakildi: (k) =>
    (k.ad === "yanlis"
      ? `⚠️ <b>Yazdığın hatayı ${k.gece ? "henüz " : ""}düzeltemedim</b>\n${e(k.yer)}\n\n${e(k.not || "")}\nEkran eski hâliyle duruyor.`
      : k.ad === "istek"
      ? `⚠️ <b>İstediğin değişikliği ${k.gece ? "henüz " : ""}yapamadım</b>\n${e(k.yer)}\n\n${e(k.not || "")}\nBot eski hâliyle çalışıyor.`
      : `⚠️ <b>Bir hatamı ${k.gece ? "henüz " : ""}onaramadım</b>\nYer: ${e(k.yer)}. ${e(k.not || "")}\nBotun geri kalanı çalışıyor, kod değişmedi. Hata defterde duruyor.`) +
    (k.gece ? "\n🌙 Bırakmıyorum: gece başka bir yoldan yeniden deneyeceğim." : k.yine > 1 ? "\nGeceleri de yeniden denedim, bunu tek başıma yapamıyorum." : ""),
  duzelmis: (k) => `✅ <b>Bu hata artık çıkmıyor</b>\n${e(yeri(k))}\n\nYeniden kurdum, ekran sorunsuz açılıyor.`,
  eklendi: (k) => `✅ <b>Bu iş bitti</b>\n${e(yeri(k))}\n\n${e(k.not || "")}`,
  geri_alindi: (k) => `↩️ <b>Değişiklik geri alındı</b>\n${e(k.yer)} önceki hâline döndü.`,
  uyandi: (k) => `✅ <b>Kapanmıştım, uyandırıldım</b>\n${e(k.yer)} Bu arada yazdıkların şimdi işleniyor.`,
};
/** Botun ekranından alınan fikirde ham "<b>" kalabiliyor: Mert biçim işareti görmesin. */
export const yeri = (k) => String(k.yer || "").replace(/<\/?[a-z]+>/gi, "");
/** Onarıcının sonucu deftere işlenir; Mert'e yalnız iş bitince yazılır. sessiz: eskiden bırakılan işe yeni ustalıkla bakış; tutmazsa defterdeki kaydı ve günün iş sayısı değişmez. */
async function sonucUcu(env, { imza, durum, not = "", commit = "", yeni, fark, ekran, sonra, dolu, yine, nedenler, beceri, sessiz }, tgCall) {
  const kv = env.CHAT_MEMORY;
  const defter = await deftere(kv);
  // yeni: onarıcının boş vakitte kendi bulduğu iş; Mert'in defterinde de görünsün.
  if (yeni && !defter.some((x) => x.imza === imza)) defter.push({ imza, ad: yeni.ad, yer: kisa(yeri(yeni), 90), ...(yeni.tara && { tara: yeni.tara }), ...(yeni.istek && { istek: yeni.istek }), kendi: true, ilk: Date.now(), son: Date.now() });
  const k = defter.find((x) => x.imza === imza);
  if (!k) return { ok: false };
  // Geri alınamayan onarım yayında kalır; neden yapılamadığı Mert'e yazılır.
  if (durum === "onarildi_kaldi") {
    await kv.delete("onarim_geri");
    await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: env.TELEGRAM_USER_ID, text: `⚠️ <b>Geri alamadım</b>\n${e(k.yer)}\n${e(kisa(not, 300))}`, parse_mode: "HTML" });
    return { ok: true };
  }
  // Büyük isteğin bir parçası bittiyse sıradaki parça deftere yeni iş olarak girer.
  const siradaki = durum === "onarildi" && (sonra || k.sonra || [])[0];
  if (siradaki) defter.push(yeniIs(siradaki, "", { parca: true, sonra: (sonra || k.sonra).slice(1) }));
  Object.assign(k, { durum, not: sessiz ? k.not : kisa(not, 300), degisti: sessiz ? k.degisti : Date.now(), ...(beceri && { beceri }), ...(commit ? { commit } : {}), ...(ekran && { ekran }), tur: (k.tur || 0) + ({ deneniyor: 1, yeni: -1 }[durum] || 0) }); // yapay zekâ yanıt vermediyse deneme sayılmaz
  // yine: iş olmadı ama olabilir; "denendi" bir hak yer, "bekler" (yapay zekâ yanıt vermedi) yemez.
  if (durum !== "deneniyor") {
    if (yine === "bekler" || (yine && (k.yine || 0) < GECE_HAKKI)) Object.assign(k, { gece: true, yine: (k.yine || 0) + (yine === "denendi") });
    else delete k.gece;
    if (nedenler?.length) k.nedenler = [...(k.nedenler || []), ...nedenler.map((x) => kisa(x, 250))].slice(-4);
    if (["onarildi", "duzelmis"].includes(durum)) delete k.nedenler;
  }
  const bekliyor = dolu && ["istek", "yanlis"].includes(k.ad) && (!k.kendi || k.istendi) && !k.bekledi;
  if (bekliyor) k.bekledi = true; // bir kez yazılır
  // Mert'in "yapamadıklarını yap" diye yeniden başlattığı işin sonucu, iş botun kendi fikri de olsa yazılır.
  const istendi = k.istendi && !["deneniyor", "yeni"].includes(durum);
  if (istendi && !k.gece) delete k.istendi;
  await kv.put(DEFTER, JSON.stringify(defter.slice(-DEFTER_BOYU)));
  if (bekliyor) await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: env.TELEGRAM_USER_ID, text: `⏳ <b>Bu iş sırada bekliyor</b>\n${e(k.yer)}\n\nBugünkü ücretsiz kod yazma hakkım bitti. Gece 03.00'te yenilenince kendiliğimden başlarım, yeniden yazman gerekmez.`, parse_mode: "HTML" });
  if (durum === "geri_alindi") await kv.delete("onarim_geri");
  // Kendi aradığı işte başarısız deneme Mert'i ilgilendirmez.
  if (SONUC_YAZISI[durum] && !sessiz && (istendi || !["duzelmis", "eklendi"].includes(durum)) && !(durum === "birakildi" && ((k.kendi && !istendi) || (k.gece && (k.yine > 1 || yine === "bekler"))))) {
    const tuslar = [durum === "onarildi" && [k.kendi && k.ad === "istek" && dugme("👍 Beğendim", `/onarim begen ${imza}`), dugme("↩️ Geri Al", `/onarim geri ${imza}`)].filter(Boolean), [k.ekran && dugme("👀 Ekranı Aç", `+${k.ekran}`), dugme("🔧 Hata Defteri", "+/onarim")].filter(Boolean)].filter(Boolean);
    await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: env.TELEGRAM_USER_ID, text: `${SONUC_YAZISI[durum](k, fark)}${siradaki ? `\n\n⏭ <b>Sırada:</b> ${e(kisa(siradaki, 200))}` : ""}`, parse_mode: "HTML", reply_markup: { inline_keyboard: tuslar } });
  }
  return { ok: true };
}

const DEPO_SAYFASI = "https://github.com/Mert-Keskin3444444/Repository";
/** Yayın işinin Cloudflare anahtarı bitiyorsa üç günde bir yazılır: o anahtar bitince kapanan bot uyandırılamaz, yeni sürüm çıkamaz. */
async function anahtarHaberi(env, { kalan }, tgCall) {
  if (await env.CHAT_MEMORY.get("cf_anahtar_haber")) return { ok: true };
  const r = await tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: env.TELEGRAM_USER_ID,
    text: `🔑 CLOUDFLARE ANAHTARI ${Number(kalan) ? `${Number(kalan)} GÜN SONRA BİTİYOR` : "GEÇERSİZ"}\nBot çalışmayı sürdürür ama anahtar yenilenmezse kapandığında uyandırılamaz, kendini onaramaz.\n\n1) Cloudflare'de "Edit Cloudflare Workers" kalıbıyla, bitiş tarihi koymadan yeni anahtar aç ve kopyala.\n2) GitHub'daki CLOUDFLARE_API_TOKEN kutusuna yapıştırıp kaydet.\n3) Yayın sayfasında Run workflow düğmesine bas.`,
    reply_markup: { inline_keyboard: [["1) Yeni anahtar aç", "https://dash.cloudflare.com/profile/api-tokens"], ["2) GitHub'a yapıştır", `${DEPO_SAYFASI}/settings/secrets/actions/CLOUDFLARE_API_TOKEN`], ["3) Yayını çalıştır", `${DEPO_SAYFASI}/actions/workflows/deploy-worker.yml`]].map(([text, url]) => [{ text, url }]) },
  });
  if (r?.ok) await env.CHAT_MEMORY.put("cf_anahtar_haber", "1", { expirationTtl: 3 * 86400 });
  return { ok: Boolean(r?.ok) };
}

/** Yalnız yayın işinin ve onarıcının bildiği anahtar: botta kendisi değil özeti durur (ONARIM_OZET). */
export const onarimYetkisi = async (request, env) => Boolean(env.ONARIM_OZET) && (await ozet(request.headers.get("x-onarim") || "")) === env.ONARIM_OZET;

export async function onarimIstegi(request, env, { guncellemeIsle, tgCall, zamanla }) {
  const url = new URL(request.url);
  if (!url.pathname.startsWith("/onarim/")) return null;
  if (!(await onarimYetkisi(request, env))) return new Response("unauthorized", { status: 401 });
  const uc = `${request.method} ${url.pathname.slice("/onarim/".length)}`;
  if (uc === "GET durum") return Response.json(await durumUcu(env));
  if (uc === "GET kaset") {
    const imza = url.searchParams.get("imza"), kaset = await env.CHAT_MEMORY.get(kasetAdi(imza), "text");
    if (kaset) return new Response(kaset);
    // Mert yazdığında ekranın kaydı saklanamadıysa ekran şimdi açılır.
    const k = (await deftere(env.CHAT_MEMORY)).find((x) => x.imza === imza && x.ad === "yanlis");
    return k ? new Response(await ekranKaydi(env, guncellemeIsle, k.ekran)) : new Response(null, { status: 404 });
  }
  if (uc === "POST anahtar") return Response.json(await anahtarHaberi(env, await request.json(), tgCall));
  if (uc === "GET sir") return new Response(await sirYedegi(env)); // mühürlü: yalnız yayın işi açabilir
  if (uc === "POST yama") return Response.json(await yamaYazdir(env, await request.json()));
  if (uc === "POST gorsel") return Response.json(await gorselDene(env, guncellemeIsle, await request.json()));
  if (uc === "POST ders") return Response.json(await alistirmaYaz(env, await request.json()));
  if (uc === "POST sonuc") return Response.json(await sonucUcu(env, await request.json(), tgCall));
  if (uc !== "GET deneme") return new Response("", { status: 404 });
  const surum = env.SURUM || "";
  const ekran = url.searchParams.get("ekran");
  const ekranlar = zamanla ? [...DENENEN_EKRANLAR, ZAMANLAYICI] : DENENEN_EKRANLAR;
  if (!ekran) return Response.json({ surum, ekranlar });
  if (!ekranlar.includes(ekran)) return new Response("", { status: 404 });
  const hata = ekran === ZAMANLAYICI
    ? await zamanlayiciDene(env, zamanla).catch((h) => String(h?.name || "Hata"))
    : await ekranDene(env, guncellemeIsle, ekran).catch((h) => String(h?.message || h).slice(0, 200));
  return Response.json({ surum, ekran, hata });
}

// ───────── Telegram ekranı ─────────
export const GELISTIR_ISTEMI = "🧬 Bota ne eklensin ya da botta ne değişsin?";
const DURUMLAR = { yeni: "⏳ sırada", deneniyor: "🔧 üzerinde çalışılıyor", onarildi: "✅ yayında", birakildi: "⚠️ yapamadım", yetmedi: "⚠️ onarım yetmedi", geri_alindi: "↩️ geri alındı", uyandi: "✅ uyandırıldı", duzelmis: "✅ artık çıkmıyor", eklendi: "✅ eklendi" };
const SINIRLAR = [
  "<b>Yanlış gösteren ekran görürsen</b> o mesaja yanıt ver ve yaz: <code>hata var: süre yanlış</code>. Nedenini bulup düzeltirim, önceki ve yeni hâlini yazarım.",
  "<b>Yapabildiğim:</b> kodumdaki hataları onarmak, ekranlarımı değiştirmek, kendime yeni özellik yazmak: kendi ekranı, kaydı ve saati olan küçük araçlar. Büyük isteği parçalara bölerim. Pod açılmaz, para harcanmaz.",
  "<b>Dokunmadığım:</b> pod açma ve kapatma, para, anahtarlar, giriş ve yayın izinleri, YouTube'a yazılan her şey, testler, video üretim motoru. Yazdığım yeni özellik kuyruğu, videoları ve planı yalnız gösterir, değiştiremez.",
  "<b>Elimden gelmeyen:</b> YouTube, RunPod ya da yapay zekâ servisi çökerse onu düzeltemem. Belirsiz isteği yapamayabilirim. Ölçüldü: kodumda rastgele yerlere konan 40 hatanın 37'sini yapay zekâya hiç sormadan kapattım. Yapamadığımı bırakmam: iki gece daha başka yoldan denerim, yeni bir düzeltme öğrenince ona yeniden bakarım.",
  `<b>Güvenlik:</b> yazdığım kod önce burada değil ayrı yerde denenir; bütün testleri geçmezse yayına girmez. Yayında ekranlar bozulursa önceki sürüme dönülür. Günde en çok ${GUNLUK_IS} iş, iş başına ${IS_BASINA_DENEME} deneme.`,
];

const SUSTU_MS = 2 * 86400000;
const IS_SAYFASI = "https://github.com/Mert-Keskin3444444/Repository/actions/workflows/bot_onarim.yml";
/** 15 dakikalık kontrol: iş varsa ya da onarıcı bir saattir bakmadıysa onu başlatır. İki gün hiç bakmadıysa (GitHub işi kapatmış olabilir) Mert'e bir kez yazar. */
export async function onarimNobeti(o) {
  const kv = o.env.CHAT_MEMORY;
  const { defter, geri, uretiyor, kapali, nabiz } = await durumOku(o.env);
  const bekleyen = geri || defter.some((k) => k.durum === "yeni");
  if (!uretiyor && (geri || !kapali) && (bekleyen || Date.now() - nabiz > BOS_TUR)) {
    await tetikle(o);
    await jetonHaberi(o);
  }
  await aramaOlc(o).catch(() => {});
  if (!nabiz || Date.now() - nabiz < SUSTU_MS || (await kv.get("onarim_sustu", "text")) === String(nabiz)) return;
  await kv.put("onarim_sustu", String(nabiz));
  await ciz(o, ["🟡 <b>KENDİNİ ONARMA DURMUŞ</b>", "İki gündür defterime bakılmıyor. Bot çalışıyor, yalnız hatalarını kendisi onaramaz.", "", "Açmak için aşağıdaki sayfada <b>Enable workflow</b> düğmesine bas."], [[baglanti("🔧 Sayfayı Aç", IS_SAYFASI)], [dugme("📒 Hata Defteri", "+/onarim")]]);
}

const yeniIs = (istek, ekran, ek = {}) => {
  const simdi = Date.now();
  return { imza: `${ekran ? "y" : ek.parca ? "p" : "i"}${simdi.toString(36)}`, ad: ekran ? "yanlis" : "istek", istek, ...(ekran && { ekran }), yer: ekran ? `${ekran} • ${kisa(istek, 90)}` : kisa(istek, 90), ilk: simdi, son: simdi, durum: "yeni", ...ek };
};
/** Mert'in yazdığı iş: yeni özellik ya da (ekran verilirse) yanlış gösteren ekran. Aynısı sıradaysa ikinci kez yazılmaz. */
async function defterEkle(kv, istek, ekran) {
  const defter = await deftere(kv);
  const ayni = defter.find((k) => k.istek === istek && k.ekran === ekran && ["yeni", "deneniyor"].includes(k.durum));
  if (ayni) return ayni;
  const k = yeniIs(istek, ekran);
  await kv.put(DEFTER, JSON.stringify([...defter, k].slice(-DEFTER_BOYU)));
  return k;
}

/** Yanlış gösteren ekran deftere yazılır, Mert'e söylenir; sonra ekranın şimdiki kaydı saklanır ve onarıcı çağrılır. */
export async function yanlisBildir(o, isle, ekran, soz) {
  const kv = o.env.CHAT_MEMORY;
  const [k, kapali] = await Promise.all([defterEkle(kv, soz, ekran), kv.get("onarim_kapali", "text")]);
  await ciz(
    o,
    [
      "📒 <b>Deftere yazdım</b>", `Ekran: ${ekran}`, `Yanlış olan: ${e(soz)}`, "",
      kapali ? "⏸ Kendimi onarmam kapalı. Açarsan başlarım." : "Bu ekranı şimdiki kayıtlarınla yeniden açıp düzeltmeyi deneyeceğim. Bitince önceki ve yeni hâlini buraya yazarım.",
    ],
    [[kapali && dugme("▶️ Aç", "+/onarim ac"), dugme("🔧 Hata Defteri", "+/onarim")].filter(Boolean)]
  );
  const kaset = await ekranKaydi(o.env, isle, ekran).catch(() => null);
  if (kaset) await kv.put(kasetAdi(k.imza), kaset, { expirationTtl: KASET_SN }).catch(() => {});
  if (!kapali) await tetikle(o, true);
}

/** Sohbette öğrendikleri: Mert yanlış öğrenileni unutturur. */
async function dersEkrani(o, d) {
  // Ekranda en çok 8 düğme, ikisi alt sıranın: dilekler önce gelir, dersler kalan yere sığar, sığmayanın sayısı yazılır.
  const butunDilek = dilekSatirlari(d.dilek || {}), dilekL = butunDilek.slice(0, d.dersler.length ? 5 : 6), son = d.dersler.slice(dilekL.length - 6).reverse(), takilan = d.takilan.filter((x) => !x.ders).slice(-5).reverse();
  await ciz(
    o,
    [
      "🧠 <b>SOHBETTE ÖĞRENDİKLERİM</b>",
      "Takıldığım ya da \"öyle değil\" dediğin sözü saklarım. Aynı şeyi başka türlü söyleyip işi yaptırınca ikisini eşleştirir, bir dahakine takılmam. Boş vakitte de kendi kendime alıştırma yapar, yanlış anladığımı öğrenirim.",
      ...(dilekL.length ? ["", "📌 <b>Sohbet için dileklerin</b>", ...dilekL.map((x) => `• ${e(x.ad)}`), ...(butunDilek.length > dilekL.length ? [`<i>${butunDilek.length - dilekL.length} dileğin daha var, unutturdukça sıraya girer.</i>`] : [])] : []),
      "",
      ...(son.length ? son.map((x, i) => `<b>${i + 1}.</b> “${e(kisa(x.soz, 80))}” deyince: ${e(kisa(x.dogru, 80))}${x.kendi ? " <i>(kendi alıştırmam)</i>" : ""}`) : ["Henüz öğrendiğim bir söz yok."]),
      ...(d.dersler.length > son.length ? [`<i>Daha eski ${d.dersler.length - son.length} ders daha var.</i>`] : []),
      ...(d.bilgiler?.length ? ["", `📚 Alıştırmada ${d.bilgiler.length} yeni soru biçimi öğrendim, sonuncusu: “${e(kisa(d.bilgiler.at(-1).soz, 80))}”`] : []),
      ...(bilinenler(d).length ? ["", `⚡ Yapay zekâya sormadan açtıklarım: ${bilinenler(d).slice(-5).reverse().map((x) => `“${e(kisa(x.soz, 40))}”`).join(", ")}. Yanlışsa "öyle değil" yaz, unuturum.`] : []),
      ...(takilan.length ? ["", "❔ <b>Henüz çözemediklerim</b>", ...takilan.map((x) => `• “${e(kisa(x.soz, 80))}” (${NEDENLER[x.neden] || "takıldım"})`)] : []),
    ],
    [...dilekL.map((x) => [dugme(`🗑 ${kisa(x.ad, 40)}: Unut`, `/onarim dilek ${x.no}`)]), ...son.map((x, i) => [dugme(`🗑 ${i + 1}. Dersi Unut`, `/onarim unut ${x.ts}`)]), [dugme("🔧 Kendini Onarma", "/onarim"), ANA]]
  );
  return true;
}

// ───────── Yapamadıkları ─────────
const YAPAMADI = ["birakildi", "yetmedi"];
export const yapamadi = (k) => YAPAMADI.includes(k.durum);
/** Defter, yenisi önce. Key'le giren başkası görmez. */
export const defterim = async (env) => (env.YETKI ? [] : (await deftere(env.CHAT_MEMORY)).reverse());
export const isDurumu = (k) => DURUMLAR[k.durum] || k.durum;
/** Onarıcının teknik notu, Mert'in anlayacağı dille. */
const NEDEN_SOZU = [
  [/günlük hak|yapay zekâ yanıt vermedi/i, "o günkü ücretsiz kod yazma hakkım bitmişti"],
  [/Boş kayıtla açılış/i, "yazdığım ekran, içinde hiç kayıt yokken hata verdi"],
  [/Testlerden geçmedi|denemelerden geçen/i, "yazdığım kod kendi denemelerimden geçmedi"],
  [/ikinci model beğenmedi:\s*(?:HAYIR:?)?\s*(.*)/is, (m) => `sonucu okuyan ikinci yapay zekâ beğenmedi${m[1] ? `: ${kisa(m[1], 110)}` : ""}`],
  [/BEKLENEN|aynı sonucu veriyor/, "değişiklikten sonra ekranda istenen yazı görünmedi"],
  [/hata sürüyor|bozuk satır sürüyor|çözüm bulamadım/i, "yazdığım düzeltme hatayı kapatmadı"],
  [/kodun neresini|kodun neresinde/i, "kodun neresini değiştireceğimi bulamadım"],
  [/yanit işlevi|yasak iş|KOD bloğu|yarıda kesildi/i, "yazdığım kod kurallarıma uymadı, kendim geri çevirdim"],
  [/ayrıntısı saklanamamış/i, "hatanın kaydı silindiği için onu yeniden kuramadım"],
  [/kendim değiştir|kapalı|CLOSED/i, "orası para, pod ya da yayın kodu, ona dokunamıyorum"],
];
export function nedenYazisi(k) {
  if (k.durum === "yetmedi") return "bir kez onardım ama hata yine çıktı";
  for (const metin of [k.nedenler?.at(-1), k.not].filter(Boolean)) for (const [desen, soz] of NEDEN_SOZU) {
    const m = String(metin).match(desen);
    if (m) return typeof soz === "function" ? soz(m) : soz;
  }
  return kisa(String(k.not || "nedeni kayıtlı değil").replace(/[.\s]+$/, ""), 140);
}
export const isAdi = (k) => ({ istek: "🧬 ", yanlis: "🔎 " }[k.ad] || "🔧 ") + e(kisa(yeri(k), 80));

const YAPAMADIGIN = /(?:yapama|becereme|düzelteme|onarama|çözeme|halledeme|bitireme|başarama|tamamlayama)d[ıi](?:[ğg][ıi]n|kler[ıi]n|klar[ıi]n|[ğg][ıi] (?:i[şs]|şey))|yapamad[ıi]m\s*["”']*\s*(?:dedi[ğg]in|diye|yazan|olan|sat[ıi]r|denen|[ıi]şler)|yar[ıi]m b[ıi]rakt[ıi](?:[ğg][ıi]n|klar[ıi]n)|hata defter[a-zA-ZÀ-ɏ]* (?:[a-zA-ZÀ-ɏ]+ )?(?:düzelt|onar|temizle|bitir|hallet)|başar[ıi]s[ıi]z (?:olan(?:lar)?[a-zA-ZÀ-ɏ]* )?i[şs]ler/u;
const YAPAMADIN = /(?:neyi|neleri|neden|niye|ni[çc]in|hangi(?:si|leri)?n?i?)\s(?:[a-zA-ZÀ-ɏ]+\s)?(?:yapam|düzeltem|onaram|çözem)(?:[ae]d[ıi]n|[ıi]yor?s[uı]n)(?![a-zA-ZÀ-ɏ])/u;
const NEDEN_SORUSU = /(?<![a-zA-ZÀ-ɏ])(?:neden|niye|ni[çc]in|sebeb[a-zA-ZÀ-ɏ]*|ne yüzünden|neymiş|neler|hangi[a-zA-ZÀ-ɏ]*)(?![a-zA-ZÀ-ɏ])|\?\s*$/u;
const KENDINI_ONAR = /^(?:(?:hadi|lan|ya|artık|git|şimdi|sen|önce|bi|bir)\s+)*(?:kendini|kendi kendini|botu|(?:kendi )?kodunu|(?:kendi |bottaki |kodundaki )?hatalar(?:ını|ı|ini|i))\s+(?:bi\s+|bir\s+)?(?:onar|tamir et|düzelt|toparla|geliştir|kapat|gider)(?![a-zA-ZÀ-ɏ]*(?:m[ıi]|bil))[a-zA-ZÀ-ɏ]*[\s.!]*$/u;
/** Mert botun yapamadığı kendi işlerinden söz ediyorsa çalışacak komut, değilse "". Videosu yapılamayan iş buraya girmez. */
export function onarimSozu(metin) {
  const x = String(metin).toLocaleLowerCase("tr").replace(/\s+/g, " ").trim();
  if (x.length > 200 || /video|sahne|dizi|klip|bölüm/.test(x)) return "";
  if (YAPAMADIN.test(x)) return "/onarim neden";
  if (YAPAMADIGIN.test(x)) return NEDEN_SORUSU.test(x) ? "/onarim neden" : "/onarim dene";
  return KENDINI_ONAR.test(x) ? "/onarim dene" : "";
}

/** Asistanın hatadan, onarımdan söz eden mesajda gördüğü defter özeti; ilgisiz mesajda "". */
const DEFTER_SOZU = /hata|onar|tamir|bozul|bozuk|yapama|düzel|defter|çal[ıi]şm[ıi]yor|sorun/iu;
export async function defterMetni(env, metin) {
  if (!DEFTER_SOZU.test(metin)) return "";
  const l = (await defterim(env)).slice(0, 6);
  return l.length ? `\nKENDİ İŞLERİN (hata defterin, yenisi önce; Mert'e bunları sorma): ${l.map((k) => `${isDurumu(k)}: ${kisa(yeri(k), 60)}${yapamadi(k) ? ` (${kisa(nedenYazisi(k), 70)})` : ""}`).join("; ")}` : "";
}

/** Yapamadığı işler ve nedenleri; hiçbir şeyi başlatmaz. */
async function nedenEkrani(o) {
  const defter = await defterim(o.env), l = defter.filter(yapamadi).slice(0, GUNLUK_IS), sirada = defter.filter((k) => ["yeni", "deneniyor"].includes(k.durum));
  await ciz(
    o,
    [
      ...(l.length
        ? ["⚠️ <b>YAPAMADIKLARIM</b>", "", ...l.map((k, i) => `<b>${i + 1}.</b> ${isAdi(k)}\n     Nedeni: ${e(nedenYazisi(k))}.`)]
        : sirada.length ? ["🔧 <b>HEPSİNİN ÜZERİNDEYİM</b>", "Yazman gereken bir şey yok. Her biri bitince sonucunu buraya yazarım."] : ["✅ <b>YAPAMADIĞIM İŞ KALMADI</b>", "Defterimdeki işlerin hepsi bitti."]),
      ...(sirada.length ? ["", ...(l.length ? ["⏳ <b>Üzerinde olduklarım</b>"] : []), ...sirada.map((k) => `${isDurumu(k)} • ${isAdi(k)}`)] : []),
    ],
    [l.length ? [dugme("🔧 Hepsini Yeniden Dene", "/onarim dene", "primary")] : null, [dugme("📒 Hata Defteri", "/onarim"), ANA]]
  );
}

/**
 * Yapamadığı işlere yeniden başlar. imzalar: yalnız bunlar, null ise hepsi. Yalnız defterde duran, botun kendi işleri yeniden sıraya girer: bir resimdeki
 * ya da mesajdaki yazı buraya yeni iş ekleyemez. Dönen: başlattığı iş sayısı.
 */
export async function yapamadigimiDene(o, imzalar = null, giris = "") {
  const kv = o.env.CHAT_MEMORY, defter = await deftere(kv);
  const l = defter.filter((k) => yapamadi(k) && (!imzalar || imzalar.includes(k.imza))).slice(-GUNLUK_IS);
  if (!l.length) return 0;
  for (const k of l) {
    Object.assign(k, { durum: "yeni", istendi: true, tur: 0, yine: 0 });
    for (const ad of ["gece", "bekledi", "beceri"]) delete k[ad];
  }
  await kv.put(DEFTER, JSON.stringify(defter));
  const kapali = Boolean(await kv.get("onarim_kapali", "text")), basladi = !kapali && (await tetikle(o, true));
  await ciz(
    { ...o, messageId: null },
    [
      "🔧 <b>YAPAMADIKLARIMA YENİDEN BAŞLADIM</b>",
      giris && e(giris),
      "",
      ...[...l].reverse().map((k, i) => `<b>${i + 1}.</b> ${isAdi(k)}\n     Takıldığı yer: ${e(nedenYazisi({ ...k, durum: "birakildi" }))}.`),
      "",
      kapali ? "⏸ Kendimi onarmam kapalı, açınca sırayla başlarım." : `Sırayla yapıyorum, iş başına 15-20 dakika sürüyor. ${basladi ? "İlkine şimdi başladım" : "Sıradaki turda başlıyorum"}, her birinin sonucunu buraya yazarım.`,
    ],
    [[kapali && dugme("▶️ Aç", "+/onarim ac", "primary"), dugme("📒 Hata Defteri", "+/onarim")].filter(Boolean)]
  );
  return l.length;
}

/** Botun kendi ekranında görülmemesi gereken yazılar; resimden okunan metinde aranır. Dönen cümle sabittir: resimdeki yazı deftere geçmez. */
export const bozukYazi = (yazilar) =>
  [[/\bundefined\b/, "undefined"], [/\bNaN\b/, "NaN"], [/\[object \w+\]?/, "[object Object]"], [/<\/?(?:b|i|u|code|pre|blockquote)>/, "<b> gibi biçim işareti"]].filter(([d]) => d.test(yazilar)).map(([, ad]) => ad).join(", ");

/** /onarim: defter, açma kapama ve geri alma. /gelistir <istek> (eski adıyla /evrim): bota yeni özellik. */
export async function onarimKomutu(cmd, parts, o) {
  const gelistir = cmd === "/gelistir" || cmd === "/evrim";
  if (cmd !== "/onarim" && !gelistir) return false;
  const kv = o.env.CHAT_MEMORY;
  const istek = gelistir ? parts.slice(1).join(" ").trim().slice(0, 600) : "";
  if (gelistir && !istek) {
    await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `${GELISTIR_ISTEMI}\nDüz yazıyla anlat, bu mesaja yanıt olarak gönder. Kodum herkese açık: isim, telefon gibi özel bilgi yazma, onları özellik sana sonra sorar.`, reply_markup: { force_reply: true, input_field_placeholder: "Örn: her sabah en çok izlenen videomu yaz" } });
    return true;
  }
  const [, is, imza] = gelistir ? [] : parts;
  if (is === "neden") return nedenEkrani(o).then(() => true);
  if (is === "dene") return (await yapamadigimiDene(o, imza ? [imza] : null)) ? true : nedenEkrani(o).then(() => true);
  if (["ders", "unut", "dilek"].includes(is)) return dersEkrani(o, await (imza && is === "unut" ? dersUnut(o, imza) : imza && is === "dilek" ? dilekUnut(o, imza) : dersOku(o)));
  if (istek) await defterEkle(kv, istek);
  if (is === "kapat") await kv.put("onarim_kapali", "1");
  if (is === "ac") await kv.delete("onarim_kapali");
  const defter = await deftere(kv);
  const geri = is === "geri" && defter.find((k) => k.imza === imza && k.durum === "onarildi");
  if (geri) await kv.put("onarim_geri", imza);
  const begeni = is === "begen" && defter.find((k) => k.imza === imza && k.kendi && k.ad === "istek");
  if (begeni || (geri && geri.kendi && geri.ad === "istek")) await zevkeYaz(kv, begeni ? "begenilen" : "istenmeyen", begeni || geri);
  const basladi = (geri || istek) && (await tetikle(o, true));
  const tetik = o.env.GITHUB_TOKEN ? (await kv.get("onarim_tetik", "json"))?.hata : "yok";
  const kapali = is === "kapat" || (is !== "ac" && Boolean(await kv.get("onarim_kapali", "text")));
  const calisiyor = !kapali && (await onariciCalisiyor(kv));
  const son = defter.filter((k) => k.durum === "onarildi").sort((a, b) => b.degisti - a.degisti)[0];
  await ciz(
    o,
    [
      "🔧 <b>KENDİNİ ONARMA VE GELİŞTİRME</b>",
      kapali ? "⏸ Kapalı. Hatalar ve istekler yine deftere yazılır." : calisiyor ? "🟢 Açık. Defterime sürekli bakıyorum, iş yoksa kendi kodumda hata arıyorum." : "🟡 Açık, ama iki saattir deftere bakılmadı. Sıradaki işler bekliyor.",
      istek && `\n🧬 İsteğini deftere yazdım: ${e(kisa(istek, 200))}\nBitince ya da yapamazsam buraya yazarım.`,
      begeni && `\n👍 Not ettim: ${e(begeni.yer)}\nBundan sonraki fikirlerimi buna benzetirim.`,
      geri && `\n↩️ Geri alınıyor, ${basladi ? "10-15 dakika içinde" : "sıradaki turda"} önceki hâline döner.`,
      tetik && `\n🔑 GitHub anahtarı ${tetik === "yok" ? "yok" : `kabul edilmedi (${e(tetik)})`}: işe GitHub'ın saatiyle, bazen saatler sonra başlıyorum. Anahtarı eklersen dakikalar içinde başlarım.`,
      "",
      `🤖 <b>Son ${RAPOR_GUN} günde kendi başıma</b>`,
      ...raporSatirlari(await kendiRaporu(o.env)),
      "",
      "📒 <b>Defter</b>",
      ...(defter.length ? defter.slice(-8).reverse().map((k) => `${k.gece && k.durum === "birakildi" ? "🌙 gece yeniden deneyeceğim" : DURUMLAR[k.durum] || k.durum} • ${{ istek: "🧬 ", yanlis: "🔎 " }[k.ad] || ""}${e(yeri(k))} • ${tarih(k.degisti || k.son)}`) : ["Boş, bilinen hata yok."]),
      "",
      ...SINIRLAR,
    ],
    [
      defter.some(yapamadi) ? [dugme("🔧 Yapamadıklarını Dene", "/onarim dene", "primary"), dugme("❓ Neden Yapamadım", "/onarim neden")] : null,
      [dugme("🧬 Yeni Özellik İste", "/gelistir"), dugme("📍 Nerede Kaldık", "/nerede")],
      [dugme("🧩 Özelliklerim", "/ozellikler"), dugme("🧠 Sohbette Öğrendiklerim", "/onarim ders"), tetik && dugme("🔑 GitHub Anahtarı", "/anahtarlar github")].filter(Boolean),
      son && !geri ? [dugme("↩️ Son Değişikliği Geri Al", `/onarim geri ${son.imza}`)] : null,
      [kapali ? dugme("▶️ Aç", "/onarim ac") : dugme("⏸ Kapat", "/onarim kapat"), dugme("🔄 Yenile", "/onarim"), ANA],
    ]
  );
  return true;
}
