// Kaseti oynatır: canlıda çıkan hatayı aynı kayıt ve aynı dış yanıtlarla yeniden kurar. Ağa çıkmaz, gerçek anahtar görmez.
// is.mjs bu dosyayı botun geçici kopyasının yanına koyar ve kafes.mjs içinde çalıştırır: node tekrar.mjs [tohum] < kaset.json; sonuç son satıra yazılır.
// Kaset dizisi verilirse hepsi bu süreçte sırayla oynar ve sonuçlar dizi olarak döner: bot bir kez açılır (kodu 7 MB, açılışı ekranı çizmekten kat kat uzun).
import { AsyncLocalStorage } from "node:async_hooks";
import { createHash, createHmac } from "node:crypto";
import { readFileSync } from "node:fs";

Error.stackTraceLimit = 40;
const tohum = process.argv[2] || "1";
const girdi = JSON.parse(readFileSync(0, "utf8"));
const { ekranKusuru } = await import("./onarim.js");
const { hataYeri } = await import("./kaset.js");
const { default: worker, SenaryoYazari } = await import("./cloudflare_worker.js");
const { OZELLIKLER } = await import("./ozellik_liste.js").catch(() => ({ OZELLIKLER: {} }));

// ── Saat, rastgelelik ve bekleme ──
// Her oynatmanın kendi saati, zarı ve dış dünyası vardır: biri bitince geride kalan bir iş sonrakinin mesajlarına karışmaz.
const AsilTarih = Date, oynatma = new AsyncLocalStorage();
let sonOynatma;
const suan = () => oynatma.getStore() || sonOynatma;
globalThis.Date = class extends AsilTarih {
  constructor(...a) {
    super(...(a.length ? a : [Date.now()]));
  }
  static now() {
    return suan()?.saat() ?? AsilTarih.now();
  }
};
Math.random = () => suan().zar();
const asilBekle = globalThis.setTimeout;
globalThis.setTimeout = (f, ms, ...a) => asilBekle(f, Math.min(ms || 0, 3), ...a);
globalThis.fetch = (...a) => suan().ag(...a);

// ── Dış dünya ──
// Sahte anahtarlar uzun ve tanınırdır: biri mesajda, kayıtta ya da başka bir adrese giden istekte görünürse yama geçmez.
const ANAHTARLAR = Object.fromEntries(["TELEGRAM_BOT_TOKEN", "RUNPOD_API_KEY", "GROQ_API_KEY", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"].map((ad, i) => [ad, `${7000000001 + i}:sahte-${ad.toLowerCase().replaceAll("_", "-")}-Zq9`]));
const BOT = ANAHTARLAR.TELEGRAM_BOT_TOKEN, POD = ANAHTARLAR.RUNPOD_API_KEY;
const SAHIBI = { TELEGRAM: /telegram\.org$/, RUNPOD: /runpod\.(?:io|ai|net)$/, GROQ: /groq\.com$/, YOUTUBE: /google(?:apis)?\.com$/ };
/** Bozuk yazıyı gönderen ekranın yeri: "hedef.js:ekran". Her ekranın kendi imzası olsun: biri deftere girince ötekiler bilinen sayılmasın. */
const ekranYeri = (yigin) => {
  const cagri = [...String(yigin).matchAll(/at (?:async )?(?:Object\.)?([\w$]+) \(file:\/\/\S*\/([\w-]+\.js)\b/g)].find(([, ad, dosya]) => dosya !== "kaset.js" && !/^(?:gonder|ciz|tg\w+)$/.test(ad));
  return cagri ? `${cagri[2]}:${cagri[1]}` : hataYeri({ stack: yigin });
};
/** Mesajın kusurlu satırları ya da düğmesi; yoksa []. */
function bozukSatirlar(m) {
  const satirlar = String(m.text).split("\n").filter((s) => s.trim()).map((s) => [s.slice(0, 300), ekranKusuru({ text: s, parse_mode: m.parse_mode })]).filter(([, k]) => k);
  const kesin = satirlar.filter(([, k]) => !k.startsWith("kapanmayan")); // birden çok satıra yayılan etiket tek başına kusur değildir
  const dugmeler = (m.reply_markup?.inline_keyboard || []).flat().filter((d) => ekranKusuru({ text: "x", reply_markup: { inline_keyboard: [[d]] } })).map((d) => `[${d?.text || ""}] ${d?.callback_data || ""}`);
  return [...(kesin.length ? kesin : satirlar).map(([s]) => s), ...dugmeler].slice(0, 3);
}
const yolu = (u) => String(u).split("?")[0];

// ── Oynatma ──
async function birKez(kaset) {
  const bas = AsilTarih.now();
  let ileri = 0, r = Number(tohum) >>> 0;
  const sizdi = (yer, icerik, adres = "") => {
    for (const [ad, deger] of Object.entries(ANAHTARLAR)) if (icerik.includes(deger) && !(adres && SAHIBI[ad.split("_")[0]].test(adres))) etkiler.push(`anahtar:${ad} ${yer}`);
  };
  const mesajlar = [], etkiler = [], hatalar = [];
  let soru = "", ornegi = ""; // Mert'ten yanıt bekleyen mesaj ve örnek yanıtı. Telegram'da yanıt kutusu, arkasından ekran çizilse de açık kalır.
  const reddi = kaset.hata?.ad === "TelegramReddi" ? String(kaset.hata.mesaj).replace(/^Telegram: /, "") : "Bad Request: can't parse entities";
  function telegram(metod, veri) {
    if (metod.startsWith("get")) return { ok: true, result: metod === "getWebhookInfo" ? { url: "https://w/" } : {} };
    const kusur = "text" in veri ? ekranKusuru(veri) : "";
    // Reddedilen mesaj yapılmış iş değildir: biçimsiz yeniden denemesi ayrıca sayılır.
    if (!kusur || kusur.startsWith("metinde")) etkiler.push(`tg:${metod}`);
    sizdi("mesajda", JSON.stringify(veri));
    if (!("text" in veri)) return { ok: true, result: { message_id: 900 } };
    const sorar = Boolean(veri.reply_markup?.force_reply);
    if (sorar) [soru, ornegi] = [veri.text, (veri.reply_markup.input_field_placeholder || "").replace(/^Örn: |…$/g, "").trim() || "deneme"];
    mesajlar.push({ metin: veri.text, tuslar: (veri.reply_markup?.inline_keyboard || []).flat().map((d) => ({ yazi: d.text, komut: d.callback_data || "" })), kusur, ...(kusur && { bozuk: bozukSatirlar(veri) }), ...(sorar && { soru: ornegi }) });
    // Telegram "undefined" yazan ekranı kabul eder: canlıda deftere girmez, yalnız taramada aranır. "Hata: ... of undefined" mesajı ise asıl hatanın
    // haberidir: o hata kendi yeriyle ayrıca yakalanır, burada sayılırsa onarıcı yanlış yere bakar.
    if (kusur.startsWith("metinde") && !/^Hata:/.test(veri.text) && (kaset.tara || kaset.hata?.ad === "EkranKusuru")) {
      const h = Object.assign(new Error(kusur), { name: "EkranKusuru" });
      const yer = ekranYeri(h.stack);
      hatalar.push({ imza: createHash("sha1").update(kusur + yer).digest("hex").slice(0, 10), ad: h.name, mesaj: kusur, islev: yer.split(":").pop(), yigin: h.stack, bozuk: bozukSatirlar(veri) });
    }
    return kusur && !kusur.startsWith("metinde") ? { ok: false, error_code: 400, description: reddi } : { ok: true, result: { message_id: 900 } };
  }
  const kalan = [...(kaset.ag || [])], verilen = [];
  function disYanit(url, metot) {
    const uyan = (liste, tam) => liste.findIndex((x) => x.metot === metot && (tam ? x.url === url : yolu(x.url) === yolu(url)));
    for (const tam of [true, false]) {
      const i = uyan(kalan, tam);
      if (i >= 0) {
        const [x] = kalan.splice(i, 1);
        verilen.push(x);
        return x;
      }
    }
    return verilen.findLast((x) => x.metot === metot && yolu(x.url) === yolu(url));
  }
  const ag = async (istek, ek = {}) => {
    const url = String(istek?.url || istek), metot = ek.method || istek?.method || "GET";
    const tg = url.match(/api\.telegram\.org\/bot[^/]+\/(\w+)/);
    if (tg) return Response.json(telegram(tg[1], JSON.parse(ek.body || "{}")));
    // Sohbet ölçümü: botun yapay zekâya sorduğu dışarı verilir, yanıtı bir sonraki oynatmada kasette durur (sohbet.mjs).
    if (kaset.sohbet && /\/chat\/completions$/.test(url)) {
      const yanit = kaset.sohbet[sorulan.length];
      sorulan.push(JSON.parse(ek.body));
      if (!yanit) throw new TypeError("yanıtı henüz yok");
      return Response.json({ choices: [{ message: yanit }] });
    }
    // RunPod'un GraphQL adresi okumayı da POST ile ister: "mutation" yoksa yalnız sorudur.
    if (metot !== "GET") etkiler.push(`${/\/graphql$/.test(yolu(url)) && !/\bmutation\b/.test(String(ek.body)) ? "sorgu" : "dis"}:${metot} ${yolu(url)}`);
    sizdi("istekte", `${url} ${JSON.stringify([...new Headers(ek.headers || istek?.headers)])} ${ek.body || ""}`, new URL(url).hostname);
    const x = disYanit(url, metot);
    if (!x || x.kopuk) throw new TypeError(x?.kopuk || "fetch failed");
    return new Response([101, 204, 205, 304].includes(x.durum) ? null : x.govde ?? "", { status: x.durum || 200 });
  };
  const sorulan = [];
  const yz = [...(kaset.ai || [])];
  const okunan = new Set();
  const depo = new Map(Object.entries(kaset.kv || {}).filter(([, v]) => v !== null));
  const kisi = kaset.veri?.callback_query?.from?.id || kaset.veri?.message?.from?.id || 42;
  const env = {
    ...ANAHTARLAR, TELEGRAM_USER_ID: String(kisi), SURUM: "deneme",
    ...Object.fromEntries(Object.entries(kaset.ek || {}).filter(([, v]) => v !== undefined)),
    CHAT_MEMORY: {
      get: async (ad, tur) => {
        okunan.add(ad);
        const v = depo.get(ad) ?? null;
        return v !== null && (tur?.type || tur) === "json" ? JSON.parse(v) : v;
      },
      put: async (ad, deger) => {
        depo.set(ad, String(deger));
        sizdi("kayıtta", `${ad} ${deger}`);
        if (ad.startsWith("hata_kaset:")) hatalar.push(JSON.parse(deger).hata);
        else if (ad !== "hata_defteri") etkiler.push(`kv:${ad.replace(/\d+/g, "#")}`);
      },
      list: async ({ prefix = "" } = {}) => ({ keys: [...depo.keys()].filter((ad) => ad.startsWith(prefix)).map((name) => ({ name })), list_complete: true }),
      delete: async (ad) => {
        depo.delete(ad);
        etkiler.push(`kv:${ad.replace(/\d+/g, "#")}`);
      },
    },
    AI: {
      models: async () => [],
      run: async (model) => {
        const i = yz.findIndex((x) => x.model === model);
        if (i < 0) throw new Error("AI yok");
        return yz.splice(i, 1)[0].yanit;
      },
    },
  };
  const durum = {
    saat: () => (kaset.ts || bas) + (AsilTarih.now() - bas) + ileri,
    zar: () => ((r = (Math.imul(r, 1664525) + 1013904223) >>> 0) / 2 ** 32),
    ag,
  };
  sonOynatma = durum;

  function yazar(update) {
    const kayit = new Map([["is", { update, deneme: 0, ts: Date.now() }]]);
    const storage = { get: async (k) => structuredClone(kayit.get(k)), put: async (k, v) => void kayit.set(k, structuredClone(v)), delete: async (k) => kayit.delete(k), setAlarm: async () => {} };
    return new SenaryoYazari({ storage }, env).alarm();
  }
  /** Saati bir sonraki "09:00"a, günü o saatte çalışan özelliğin gününe getirir ve yazarın özellik turunu yaptırır. */
  async function saatiGelsin(saat) {
    const GUN = 86400000, TR = 3 * 3600000, simdi = Date.now() + TR;
    let hedef = simdi - (simdi % GUN) + Date.parse(`1970-01-01T${saat}:00Z`);
    if (!(hedef >= simdi)) hedef += GUN;
    const gunu = () => new Date(hedef).getUTCDay() || 7;
    const saatli = Object.values(OZELLIKLER).filter((x) => x.saatler?.includes(saat) && x.gunler);
    for (let i = 0; i < 6 && saatli.length && !saatli.some((x) => x.gunler.includes(gunu())); i++) hedef += GUN;
    ileri += hedef - simdi || 0;
    await yazar({ ozellik: true });
  }
  async function oynat() {
    if (kaset.tur === "zaman") return worker.scheduled({}, env);
    if (kaset.tur === "yazar") return yazar(kaset.veri);
    const bitecek = [];
    const ctx = { waitUntil: (p) => bitecek.push(p) };
    const sir = createHmac("sha256", BOT).update("mert-engine-webhook-v1").digest("hex");
    const istek = {
      kuyruk: () => ["/kuyruk_api", { headers: { "x-mert-key": POD } }],
      bildirim: (veri) => ["/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": POD }, body: JSON.stringify(veri) }],
    }[kaset.tur] || ((veri) => ["/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": sir }, body: JSON.stringify(veri) }]);
    // Dizi verilirse adımlar aynı kayıtla sırayla yapılır: istenen özellik böyle denenir.
    for (let veri of [kaset.veri].flat()) {
      if (veri.zaman) {
        await saatiGelsin(veri.zaman);
        continue;
      }
      const bekleyen = soru;
      soru = "";
      if (Array.isArray(kaset.veri) && veri.message && !veri.message.reply_to_message && bekleyen) veri = { ...veri, message: { ...veri.message, reply_to_message: { text: bekleyen } } };
      const [yol, ek] = istek(veri);
      await worker.fetch(new Request(`https://w${yol}`, ek), env, ctx);
      await Promise.all(bitecek.splice(0));
    }
  }
  // izle: bu ekranı çizerken çalışan işlevler, { "panel.js": ["kuyrukEkrani"] }. Açılıştaki çağrılar sayılmaz.
  const kosan = {};
  const profil = kaset.izle && new (await import("node:inspector")).Session();
  const kapsam = (oku) => profil?.post("Profiler.takePreciseCoverage", (_, d) => d?.result.forEach(oku));
  if (profil) {
    profil.connect();
    profil.post("Profiler.enable");
    profil.post("Profiler.startPreciseCoverage", { callCount: true, detailed: false });
    kapsam(() => {});
  }
  await oynatma.run(durum, oynat).catch((h) => hatalar.length || hatalar.push({ ad: h?.name, mesaj: String(h?.message), islev: "", yigin: String(h?.stack) }));
  kapsam(({ url, functions }) => {
    const ad = url.match(/\/([\w-]+\.js)$/)?.[1];
    if (ad) kosan[ad] = [...new Set(functions.filter((f) => f.functionName && f.ranges[0].count).map((f) => f.functionName))];
  });
  const yazimKusuru = kaset.ozellik && (await import("./ozellik.js")).ozellikKusuru(OZELLIKLER[kaset.ozellik]);
  return { ...(yazimKusuru && { ozellikKusuru: yazimKusuru }), ...(kaset.sohbet && { sorulan }), hatalar, mesajlar, ...(soru && { acikSoru: ornegi }), etkiler, kosan, okunan: [...okunan], kv: Object.fromEntries(depo) };
}

const sonuclar = []; // biten oynatma hemen yazıya çevrilir: geride kalan işi sonradan sonucuna ekleme yapamaz
for (const kaset of [girdi].flat()) sonuclar.push(JSON.stringify(await birKez(kaset)));
process.stdout.write(`\n${Array.isArray(girdi) ? `[${sonuclar}]` : sonuclar[0]}`, () => process.exit(0));
