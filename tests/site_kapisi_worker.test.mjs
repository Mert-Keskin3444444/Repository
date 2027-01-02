// Sitenin kapısı: key'i olmayan hiçbir sayfa ve dosya göremez, key'li yalnız kendi bölümünü görür, kurucu hepsini görür.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { kurucuKeyi } from "../video/telegram/keyler.js";
import { kisiBaglantisi, kurucuBaglantisi, resimAdresi, SITE_ADRESI } from "../video/telegram/site_imza.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const KOK = new URL("../video/telegram/public/", import.meta.url);
const DOSYALAR = readdirSync(new URL("site/", KOK), { recursive: true, withFileTypes: true }).filter((d) => d.isFile()).map((d) => `/site/${`${d.parentPath}/`.split("/public/site/")[1]}${d.name}`.replace("//", "/"));
const MERT = 42, ALI = 7, CAN = 8, VID = "abcdefghijk", GUN = 86400000;

function kur({ kv = {}, acik = true } = {}) {
  const store = new Map(Object.entries({ ...(acik ? { kurucu_giris: { ts: 1 } } : {}), uret_kuyruk: [{ id: "a1", konu: "Gizli konu", baslik: "Gizli başlık" }], ...kv }).map(([k, v]) => [k, JSON.stringify(v)]));
  const tg = [], disari = [], verilen = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: String(MERT), RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", KURUCU_KEYI: "iste",
    CHAT_MEMORY: {
      get: async (k, o) => { if (env.bozuk) throw new Error("KV yok"); const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, String(v)), delete: async (k) => void store.delete(k), list: async () => ({ keys: [], list_complete: true }),
    },
    // Cloudflare gibi: klasör adresi index.html'i verir
    ASSETS: { fetch: async (r) => {
      const yol = new URL(r.url).pathname.replace(/\/$/, "/index.html"), dosya = new URL(`.${yol}`, KOK);
      verilen.push(yol);
      return existsSync(dosya) ? new Response(readFileSync(dosya), { headers: { "Cache-Control": "public, max-age=0, must-revalidate" } }) : new Response(null, { status: 404 });
    } },
  };
  globalThis.fetch = async (url, init = {}) => {
    if (String(url).includes("api.telegram.org")) { tg.push({ metod: String(url).split("/").pop(), ...(typeof init.body === "string" ? JSON.parse(init.body) : {}) }); return Response.json({ ok: true, result: { message_id: 900, username: "b" } }); }
    disari.push(String(url));
    return Response.json({});
  };
  const ac = (yol, { cerez, veri, baslik = {} } = {}) => worker.fetch(new Request(new URL(yol, "https://w"), { method: veri ? "POST" : "GET", headers: { ...(cerez ? { cookie: `baska=1; __Host-oturum=${cerez}` } : {}), ...(yol.startsWith("/site/api/") && cerez ? { "x-site": "1" } : {}), ...baslik }, body: veri && JSON.stringify(veri) }), env, {});
  const gir = async (veri) => { const r = await ac("/site/api/giris", { veri }); return { durum: r.status, cerez: r.headers.get("set-cookie")?.match(/^__Host-oturum=([^;]+)/)?.[1], tam: r.headers.get("set-cookie"), ...(await r.json()) }; };
  const bot = async (id, ek) => {
    tg.length = 0;
    const bitecek = [], from = { id, is_bot: false, first_name: { [MERT]: "Mert", [ALI]: "Ali", [CAN]: "Can" }[id] };
    const update = ek.data ? { update_id: 1, callback_query: { id: "c", data: ek.data, from, message: { message_id: 9, from: { id: 1, is_bot: true }, chat: { id, type: "private" }, text: "x" } } } : { update_id: 1, message: { message_id: 8, from, chat: { id, type: "private" }, ...ek } };
    await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify(update) }), env, { waitUntil: (p) => bitecek.push(p) });
    await Promise.all(bitecek);
    return tg.filter((m) => m.text);
  };
  const keyAc = async (tur, sure = "suresiz") => (await bot(MERT, { data: `/key ac ${tur} ${sure}` })).at(-1).text.match(/<code>(.+?)<\/code>/)[1];
  /** Key'i bota giren kişinin key'i. */
  const keyli = async (id, tur = "uye", sure) => { const key = await keyAc(tur, sure); await bot(id, { text: key }); return key; };
  return { env, store, tg, disari, verilen, ac, gir, bot, keyAc, keyli, json: (k) => JSON.parse(store.get(k) || "null") };
}
const kod = async (b, kisi) => (await (kisi ? kisiBaglantisi(b.env, kisi) : kurucuBaglantisi(b.env))).split("#giris=")[1];
const kapiMi = (yazi) => /<title>Giriş<\/title>/.test(yazi) && /Bu sayfa key'le açılır/.test(yazi);
function telegramVerisi(id) {
  const p = { auth_date: String(Math.floor(Date.now() / 1000)), user: JSON.stringify({ id }) };
  const metin = Object.keys(p).sort().map((k) => `${k}=${p[k]}`).join("\n");
  return new URLSearchParams({ ...p, hash: createHmac("sha256", createHmac("sha256", "WebAppData").update("T").digest()).update(metin).digest("hex") }).toString();
}

test("key'i olmayan siteyi göremez: yalnız key kutusu gelir, hiçbir dosya ve veri verilmez", async () => {
  const b = kur();
  await b.keyli(ALI);
  const { cerez } = await b.gir({ kod: await kod(b) });
  const [son, imza] = cerez.split(".");
  const [{ id }] = b.json("keyler");
  b.verilen.length = 0;
  assert.ok(DOSYALAR.length > 20 && DOSYALAR.includes("/site/kisi/kisi.js"));
  for (const sahte of [undefined, "x", `${son}.${"0".repeat(64)}`, `${Number(son) + 1}.${imza}`, `${id}.${imza}`, `${id}.${"0".repeat(64)}`, `AAAAA.${imza}`]) {
    const sayfa = await b.ac("/site/", { cerez: sahte });
    const yazi = await sayfa.text();
    assert.ok(sayfa.status === 200 && kapiMi(yazi), sahte);
    assert.doesNotMatch(yazi, /Mert|Stüdyo|Kuyruk|t\.me|src=/);
    for (const yol of [...DOSYALAR, "/site/index.html", "/site/kisi/", "/site/yok"]) {
      const r = await b.ac(yol, { cerez: sahte });
      assert.deepEqual([r.status, await r.text()], [404, ""], yol);
    }
    for (const uc of ["durum", "kanal", "diziler", "gundem", "is?id=a1", "kayit?id=a1", "kare?id=a1&n=0", "benim"]) assert.equal((await b.ac(`/site/api/${uc}`, { cerez: sahte })).status, 401, uc);
    for (const uc of ["onizle", "sahne"]) assert.equal((await b.ac(`/site/api/${uc}`, { cerez: sahte, veri: { id: "a1", n: 0, metin: "x" } })).status, 401, uc);
    for (const uc of ["komut", "ekran", "duzenle", "yeni", "istek"]) assert.equal((await b.ac(`/site/api/${uc}`, { cerez: sahte, veri: { komut: "/uret_baslat", konu: "Denizden korkan korsan" } })).status, 401, uc);
  }
  assert.deepEqual(b.verilen, []);
  assert.deepEqual(b.disari, []);
  assert.equal(b.json("key_istek"), null);
});

test("dışarıdan açılan öteki adresler de bir şey söylemez", async () => {
  const b = kur();
  assert.equal((await b.ac("/")).headers.get("location"), "https://w/site/");
  assert.equal((await b.ac("/site")).headers.get("location"), "/site/");
  for (const yol of ["/panel", "/index.html", "/_headers", "/wrangler.toml", "/veri/listeler.json", "/site/../veri/listeler.json"]) { const r = await b.ac(yol); assert.deepEqual([r.status, await r.text()], [404, ""], yol); }
  assert.deepEqual(await (await b.ac("/saglik")).json(), { ok: true, nobet: "" });
  assert.deepEqual(b.verilen, []);
  // Dosyalar Worker'dan önce verilirse kapının hiçbir anlamı kalmaz.
  const ayar = readFileSync(new URL("../video/telegram/wrangler.toml", import.meta.url), "utf8");
  assert.match(ayar, /\[assets\]\ndirectory = "\.\/public"\nbinding = "ASSETS"\nrun_worker_first = true\n/);
});

test("Google'ın istediği tanıtım ve gizlilik sayfaları key'siz açılır, siteden ve kayıttan söz etmez", async () => {
  const b = kur();
  b.env.bozuk = true; // kayda hiç bakılmaz
  for (const [yol, oteki] of [["/uygulama", "/gizlilik"], ["/gizlilik", "/uygulama"]]) {
    const r = await b.ac(yol), sayfa = await r.text();
    assert.equal(r.status, 200, yol);
    assert.match(r.headers.get("content-type"), /^text\/html/);
    assert.ok(sayfa.includes(`href="${oteki}"`), yol);
    assert.doesNotMatch(sayfa, /\/site|key'?l[ie]|Gizli konu|@/, yol);
    const no = r.headers.get("content-security-policy").match(/'nonce-([0-9a-f]{32})'/)[1];
    assert.ok(sayfa.includes(`<style nonce="${no}">`));
  }
  assert.deepEqual(b.verilen, []);
});

test("kurucu bağlantıyla ya da Telegram'dan girer, bütün siteyi görür; çerez başka sitenin isteğinde geçmez", async () => {
  const b = kur();
  for (const veri of [{ kod: await kod(b) }, { telegram: telegramVerisi(MERT) }]) {
    const g = await b.gir(veri);
    assert.equal(g.durum, 200);
    for (const x of ["Secure", "HttpOnly", "Path=/", "Partitioned"]) assert.ok(g.tam.includes(x), x);
    const r = await b.ac("/site/", { cerez: g.cerez });
    assert.match(await r.text(), /<title>Mert Engine<\/title>/);
    assert.equal(r.headers.get("cache-control"), "no-store");
    assert.match(r.headers.get("content-security-policy"), /default-src 'none'; script-src 'self'/);
    assert.ok(r.headers.get("set-cookie").includes(g.cerez), "her açılışta süresi uzar");
    for (const yol of DOSYALAR.filter((x) => !x.endsWith(".html"))) {
      const d = await b.ac(yol, { cerez: g.cerez });
      assert.deepEqual([d.status, d.headers.get("cache-control")], [200, "private, no-cache"], yol);
    }
    assert.equal((await b.ac("/site/api/durum", { cerez: g.cerez })).status, 200);
    assert.equal((await b.ac("/site/api/durum", { baslik: { cookie: `__Host-oturum=${g.cerez}` } })).status, 401);
  }
});

test("açık kalmış eski sayfanın oturumu çereze geçer: Mert yeniden giriş yapmaz", async () => {
  const b = kur();
  const { cerez } = await b.gir({ kod: await kod(b) }); // eski sayfa aynı imzayı tarayıcının deposunda tutuyordu
  const r = await b.ac("/site/api/giris", { veri: {}, baslik: { authorization: `Bearer ${cerez}` } });
  assert.equal(r.status, 200);
  const yeni = r.headers.get("set-cookie").match(/oturum=([^;]+)/)[1];
  assert.match(await (await b.ac("/site/", { cerez: yeni })).text(), /<title>Mert Engine/);
  assert.equal((await b.ac("/site/api/giris", { veri: {} })).status, 401);
});

test("key'li kişi key'iyle, bağlantıyla ya da Telegram'dan girer ve yalnız kendi bölümünü görür", async () => {
  for (const tur of ["uye", "admin"]) {
    const b = kur({ kv: { uretim_gecmis: [{ id: "k1", durum: "yayinda", videoId: VID, baslik: "Korsan", ts: 1 }] } });
    const key = await b.keyli(ALI, tur, "5 gun");
    await b.keyli(CAN, "uye");
    b.store.set("key_istek", JSON.stringify([{ id: "x1", kisi: "7", ad: "Ali", konu: "Ali'nin korsanı", ts: 5, durum: "hazir", is: "k1" }, { id: "x2", kisi: "8", ad: "Can", konu: "Can'ın sırrı", ts: 6, durum: "bekliyor" }]));
    b.verilen.length = 0;
    for (const veri of [{ key }, { key: ` ${key.toLowerCase()} ` }, { kod: await kod(b, "7") }, { telegram: telegramVerisi(ALI) }]) {
      const { cerez, durum } = await b.gir(veri);
      assert.equal(durum, 200);
      assert.match(await (await b.ac("/site/", { cerez })).text(), /<title>Bölümün<\/title>/);
      const d = await (await b.ac("/site/api/benim", { cerez })).json();
      assert.deepEqual([d.ad, d.tur, d.istekler.map((x) => [x.konu, x.durum, x.video])], ["Ali", tur, [["Ali'nin korsanı", "yayinda", VID]]]);
      assert.match(d.sure, /gün.* kaldı/);
      assert.doesNotMatch(JSON.stringify(d), /Can|Gizli|UYE-|ADMIN-/);
      for (const uc of ["durum", "kanal", "diziler", "gundem", "is?id=a1", "kayit?id=a1", "kare?id=a1&n=0"]) assert.equal((await b.ac(`/site/api/${uc}`, { cerez })).status, 403, uc);
      for (const uc of ["komut", "ekran", "duzenle", "yeni", "onizle", "sahne"]) assert.equal((await b.ac(`/site/api/${uc}`, { cerez, veri: { komut: "/uret_baslat" } })).status, 403, uc);
      const acilan = [];
      for (const yol of DOSYALAR) if ((await b.ac(yol, { cerez })).status === 200) acilan.push(yol);
      assert.deepEqual(acilan.filter((x) => !x.includes("/font/")).sort(), ["/site/ikon.svg", "/site/kisi/kisi.css", "/site/kisi/kisi.js"]);
    }
    assert.ok(!b.verilen.includes("/site/index.html") && !b.verilen.includes("/site/app.js"));
    assert.deepEqual(b.disari.filter((x) => !x.includes("telegram")), []);
  }
});

test("geçmeyen key içeri almaz ve nedenini söyler: yanlış, girilmemiş, kapatılmış, süresi dolmuş, kurucununki", async () => {
  const b = kur();
  const bekleyen = await b.keyAc("uye");
  const key = await b.keyli(ALI, "uye", "5 dakika");
  const son = key.at(-1) === "A" ? "B" : "A";
  for (const [yazi, neden] of [["merhaba", /geçersiz/], ["", /geçersiz/], [key.slice(0, -1) + son, /geçersiz/], [key.replace("UYE", "ADMIN"), /geçersiz/], ["UYE-AAAAA-AAAA-AAAA-AAAA-AAAA", /geçersiz/], [bekleyen, /Önce Telegram'da bota yapıştır/], [await kurucuKeyi(b.env), /botta \/site yaz/], ["KURUCU-AAAA-AAAA-AAAA-AAAA", /botta \/site yaz/]]) {
    const g = await b.gir({ key: yazi });
    assert.deepEqual([g.durum, g.cerez], [401, undefined], yazi);
    assert.match(g.mesaj, neden, yazi);
  }
  assert.equal(b.json("keyler").find((k) => bekleyen.includes(k.id)).kisi, undefined, "key'i site harcamaz");
  for (const kisi of [CAN, 99]) assert.match((await b.gir({ telegram: telegramVerisi(kisi) })).mesaj, /Açık bir key'in yok/);
  for (const yeni of [".", ".kurucu.", ".42."]) assert.equal((await b.gir({ kod: (await kod(b, "7")).replace(".7.", yeni) })).durum, 401, "kişinin bağlantısı kurucununkine çevrilemez");
  for (const kisi of [undefined, null, "", "kurucu", {}]) await assert.rejects(kisiBaglantisi(b.env, kisi), /kimin için/); // boş kişi kurucunun bağlantısını üretmesin

  const { cerez } = await b.gir({ key });
  assert.equal((await b.ac("/site/api/benim", { cerez })).status, 200);
  const saat = Date.now;
  try {
    Date.now = () => saat() + 6 * 60000;
    assert.ok(kapiMi(await (await b.ac("/site/", { cerez })).text()), "süre dolunca açık sayfa da kapanır");
    assert.equal((await b.ac("/site/api/benim", { cerez })).status, 401);
    assert.match((await b.gir({ key })).mesaj, /süresi dolmuş/);
  } finally { Date.now = saat; }
  const id = b.json("keyler").find((k) => k.kisi).id;
  await b.bot(MERT, { data: `/key kapat ${id}` });
  assert.ok(kapiMi(await (await b.ac("/site/", { cerez })).text()));
  assert.equal((await b.ac("/site/api/istek", { cerez, veri: { konu: "Denizden korkan korsan" } })).status, 401);
  assert.match((await b.gir({ key })).mesaj, /kapatılmış/);
});

test("siteye key deneyen deftere yazılır: nereden ve kaç kez; internet adresi ve key saklanmaz, sayfayı yalnız açan yazılmaz", async () => {
  const b = kur(), YANLIS = "UYE-AAAAA-AAAA-AAAA-AAAA-AAAA";
  const dene = (key, ip = "203.0.113.7") => {
    const r = new Request("https://w/site/api/giris", { method: "POST", headers: { "X-Site": "1", "cf-connecting-ip": ip, "user-agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 26_0)" }, body: JSON.stringify({ key }) });
    Object.defineProperty(r, "cf", { value: { country: "TR", city: "İzmir" } });
    return worker.fetch(r, b.env, { waitUntil: () => {} });
  };
  await b.ac("/site/");
  await b.gir({});
  assert.equal(b.json("key_deneyen_site"), null);
  assert.equal((await dene(YANLIS)).status, 401);
  assert.deepEqual(b.tg.filter((m) => m.text).map((m) => m.chat_id).map(String), [String(MERT)]);
  assert.match(b.tg.at(-1).text, /Siteden biri • İzmir, Türkiye, iPhone\nSiteye geçersiz key yazdı/);
  await dene(YANLIS);
  await dene(YANLIS, "198.51.100.9");
  await b.gir({ telegram: telegramVerisi(CAN) });
  const ekran = (await b.bot(MERT, { data: "/key deneyen" })).at(-1).text;
  assert.match(ekran, /Siteden biri • İzmir, Türkiye, iPhone<\/b>\nSiteye geçersiz key yazdı\n2 kez/);
  assert.match(ekran, /<a href="tg:\/\/user\?id=8">Adsız<\/a><\/b>\nSiteyi key'siz açmak istedi\n1 kez/);
  assert.equal(b.json("key_deneyen_site").kisiler.length, 3);
  assert.doesNotMatch(b.store.get("key_deneyen_site"), /203\.0|198\.51|AAAA/);
  // Defter yazılamazsa da yanlış key içeri almaz
  const put = b.env.CHAT_MEMORY.put;
  b.env.CHAT_MEMORY.put = async () => { throw new Error("KV dolu"); };
  assert.equal((await dene(YANLIS)).status, 401);
  b.env.CHAT_MEMORY.put = put;
});

test("siteden yazılan istek Mert'e gider, botun sınırları sitede de geçer", async () => {
  const b = kur();
  const { cerez } = await b.gir({ key: await b.keyli(ALI) });
  const iste = async (konu) => (await b.ac("/site/api/istek", { cerez, veri: { konu } })).json();
  assert.match((await iste("kısa")).mesaj, /biraz daha anlat/);
  b.tg.length = 0;
  assert.equal((await iste("Denizden korkan <b>küçük</b> korsan")).ok, true);
  assert.deepEqual(b.tg.map((m) => m.chat_id), [String(MERT)]);
  assert.match(b.tg[0].text, /VİDEO İSTEĞİ[\s\S]*Ali[\s\S]*&lt;b&gt;küçük/);
  for (let i = 0; i < 2; i++) await iste(`Denizden korkan küçük korsan ${i}`);
  assert.match((await iste("Denizden korkan küçük korsan 9")).mesaj, /Onay bekleyen 3 isteğin var/);
  assert.equal(b.json("key_istek").length, 3);
  assert.deepEqual(b.disari, []);
  assert.equal(b.json("uret_kuyruk").length, 1);
});

test("bot key'liye kendi site düğmesini verir; o bağlantı kurucunun sitesini açmaz", async () => {
  for (const tur of ["uye", "admin"]) for (const metin of ["/site", "/start site"]) {
    const b = kur();
    await b.keyli(ALI, tur);
    const m = (await b.bot(ALI, { text: metin })).at(-1);
    const tuslar = m.reply_markup.inline_keyboard.flat();
    assert.equal(tuslar.find((t) => t.web_app).web_app.url, SITE_ADRESI);
    assert.ok(!tuslar.some((t) => t.callback_data === "/site cik"));
    const { cerez } = await b.gir({ kod: tuslar.find((t) => t.url).url.split("#giris=")[1] });
    assert.match(await (await b.ac("/site/", { cerez })).text(), /<title>Bölümün/);
    assert.equal((await b.ac("/site/api/durum", { cerez })).status, 403);
  }
});

test("Telegram'ın indirdiği örnek resim imzalı adresle açılır, imzasız açılmaz", async () => {
  const b = kur();
  for (const dosya of ["altyazi.jpg", "tarz/cizgi.jpg"]) {
    const url = new URL(await resimAdresi(b.env, dosya));
    assert.equal((await b.ac(url.pathname + url.search)).status, 200, dosya);
    assert.equal((await b.ac(url.pathname)).status, 404);
    assert.equal((await b.ac(`${url.pathname}?i=`)).status, 404);
    assert.equal((await b.ac(`/site/tarz/resim.jpg${url.search}`)).status, 404, "bir resmin imzası ötekini açmaz");
    assert.equal((await b.ac(`/site/app.js${url.search}`)).status, 404);
  }
});

test("kayıt okunamazsa kimse içeri girmez ama oturum da silinmez; çıkış çerezi siler", async () => {
  const b = kur();
  const { cerez } = await b.gir({ kod: await kod(b) });
  b.env.bozuk = true;
  const r = await b.ac("/site/", { cerez });
  assert.deepEqual([r.status, r.headers.get("set-cookie")], [503, null]);
  assert.match(await r.text(), /birazdan yeniden dene/);
  assert.equal((await b.ac("/site/app.js", { cerez })).status, 503);
  assert.equal((await b.ac("/site/api/durum", { cerez })).status, 503);
  b.env.bozuk = false;
  assert.match((await b.ac("/site/api/cikis", { veri: {} })).headers.get("set-cookie"), /^__Host-oturum=; .*Max-Age=0/);
  delete b.env.TELEGRAM_BOT_TOKEN;
  assert.equal((await b.ac("/site/app.js", { cerez })).status, 503);
});

test("kurucu key'ini bota girmeden site ona da açılmaz", async () => {
  const b = kur({ acik: false });
  assert.match((await b.gir({ kod: await kod(b) })).mesaj, /bota key'ini gir/);
});
