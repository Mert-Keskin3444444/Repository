// Web sitesi uçları: girişsiz erişim, giriş yolları, komut listesi ve sitenin sohbete mesaj düşürmemesi.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { VIDEO_AYAR, acikAyarlar } from "../video/telegram/ayar.js";
import { girisBaglantisi } from "../video/telegram/site.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const VID = "abcdefghijk";
const is = (id, ek = {}) => ({ id, konu: `Konu ${id}`, tarz: "anime", baslik: `Başlık ${id} <3`, aciklama: "Açıklama", ilk_yorum: "Yorum", etiketler: ["a"], sahne_promptlari: ["p"], seslendirmeler: ["s"], sure: 15, sahneler: 3, cozunurluk: "720p60", tts: "oto", yayin_turu: "short", ...ek });
const KV = () => ({ uret_kuyruk: [is("a1"), is("a2")], uretim_gecmis: [{ id: "g1", baslik: "V", videoId: VID, durum: "onay", res: "720p60", sure: 15, dk: 20, usd: 0.2, ts: Date.now() }], "is_yedek:g1": is("g1") });
const paket = {
  baslik: "Yeni Başlık Işıkla Gelir mi?", aciklama: "Sisli ormanda yürüyen küçük robot ışık saçan bir kapı bulur. Sizce ardında ne var?", hashtagler: ["orman", "robot", "gizem"], ilk_yorum: "Ne dersin?",
  karakter: "A small round brushed-copper robot with one glowing amber eye, a dented left shoulder and a frayed red wool scarf",
  dunya: "A misty pine forest with one round moss-covered stone door taller than a man, warm amber light and deep green shadows",
  // Aynı yanıt dizi, iki yollu hikâye ve gündem isteklerine de uyar.
  fikir: "Denizden korkan küçük bir korsan dedesinin haritasını bulmak için fırtınalı limandan gizlice ayrılıyor", ad: "Korkak Korsan", tarz: "anime", a: "kapıyı açsın", b: "geri dönsün",
  fikirler: [1, 2, 3].map((g) => ({ gundem: g, bag: "Ortak merak", fikir: `Yaşlı bir saatçi ${g}. kulede duran büyük saati gece yarısından önce çalıştırmak için merdivenleri koşuyor`, tarz: "anime", puan: g })),
  kurgu: { amac: "a", engel: "b", donus: "c", final: "d" },
  sahneler: [1, 2, 3].map((i) => ({ seslendirme: `Oysa bu ${i}. sahnede anlatıcının cümlesi hikâyeyi hiç durmadan bir sonrakine taşır.`, prompt: "It walks slowly through a foggy pine forest while warm lantern light rolls over wet leaves and drifting mist. ".repeat(3) })),
};

function kur({ kv = KV(), pods = [], ytYok = false, aiYok = false, sahne = 3 } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], gql = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const b = typeof init.body === "string" ? JSON.parse(init.body) : null;
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...b }); return Response.json({ ok: true, result: { url: "https://w/", message_id: 1 } }); }
    if (url.includes("runpod.io")) {
      gql.push(b.query);
      if (b.query.includes("podFindAndDeploy")) await new Promise((r) => setTimeout(r, 40)); // gerçek açılış anında bitmez
      if (b.query.includes("podStop")) return Response.json({ data: { podStop: { id: "x", desiredStatus: "EXITED" } } });
      if (b.query.includes("podFindAndDeploy")) return Response.json({ data: { podFindAndDeployOnDemand: { id: "y", name: "mert-engine-a40-auto" } } });
      return Response.json({ data: { myself: { clientBalance: 9, currentSpendPerHr: 0.1, pods } } });
    }
    if (url.includes("groq.com")) return Response.json({ choices: [{ message: { content: aiYok ? "{}" : JSON.stringify({ ...paket, ...(init.body.includes("Seçilen yol:") && { a: "halatı tutsun", b: "suya atlasın" }), sahneler: Array.from({ length: sahne }, (_, i) => paket.sahneler[i % 3]) }) } }] });
    if (url.includes("trends.google.com")) return new Response(["Fırtına", "Dolunay", "Kahve"].map((x) => `<item><title>${x}</title></item>`).join(""));
    if (url.includes("oauth2")) return Response.json(ytYok ? {} : { access_token: "t" });
    if (url.includes("/channels")) return Response.json({ items: [{ snippet: { title: "Kanal" }, statistics: { subscriberCount: "5" }, contentDetails: { relatedPlaylists: { uploads: "U" } } }] });
    if (url.includes("playlistItems")) return Response.json({ items: [{ contentDetails: { videoId: VID } }] });
    if (url.includes("commentThreads")) return Response.json(init.method === "POST" ? { id: "y" } : { items: ["A", "a bence", "B"].map((x, i) => ({ id: `y${i}`, snippet: { channelId: "K", topLevelComment: { snippet: { authorChannelId: { value: `u${i}` }, textOriginal: x } } } })) });
    if (url.includes("googleapis")) return Response.json(init.method === "PUT" ? { id: VID, status: b.status } : { items: [{ id: VID, snippet: { title: "<b>V</b>", publishedAt: "2026-12-20T10:00:00Z" }, status: { privacyStatus: "private" }, statistics: { viewCount: "7" } }] });
    return Response.json({});
  };
  const istek = async (uc, veri, oturum) => {
    const r = await worker.fetch(new Request(`https://w/site/api/${uc}`, { method: veri ? "POST" : "GET", headers: oturum ? { Authorization: `Bearer ${oturum}` } : {}, body: veri && JSON.stringify(veri) }), env, {});
    return { status: r.status, ...(await r.json()) };
  };
  const gir = async () => (await istek("giris", { kod: (await girisBaglantisi(env)).split("#giris=")[1] })).oturum;
  const json = (k) => JSON.parse(store.get(k) || "null");
  return { env, store, tg, gql, istek, gir, json };
}

function telegramVerisi(id, { token = "T", yas = 0 } = {}) {
  const p = { auth_date: String(Math.floor(Date.now() / 1000) - yas), query_id: "q", user: JSON.stringify({ id, first_name: "Işık & Co" }) };
  const metin = Object.keys(p).sort().map((k) => `${k}=${p[k]}`).join("\n");
  const hash = createHmac("sha256", createHmac("sha256", "WebAppData").update(token).digest()).update(metin).digest("hex");
  return new URLSearchParams({ ...p, hash }).toString();
}

test("girişsiz veya sahte oturumla hiçbir uç çalışmaz", async () => {
  const b = kur();
  const oturum = await b.gir();
  const [son, imza] = oturum.split(".");
  const sahte = ["", "x", `${son}.${"0".repeat(64)}`, `${Number(son) + 1}.${imza}`, `${Math.floor(Date.now() / 1000) - 5}.${createHmac("sha256", "T").update("mert-site-oturum:1").digest("hex")}`];
  for (const o of sahte) {
    for (const uc of ["durum", "kanal", "is?id=a1", "kayit?id=g1", "diziler", "gundem"]) assert.equal((await b.istek(uc, null, o)).status, 401, uc);
    for (const [uc, v] of [["komut", { komut: "/uret_baslat" }], ["duzenle", { alan: "baslik", id: "a1", metin: "x" }], ["yeni", { konu: "x" }], ["yeni", { tur: "dizi", konu: "x" }]]) assert.equal((await b.istek(uc, v, o)).status, 401, uc);
  }
  assert.equal(b.gql.length, 0);
  assert.equal((await b.istek("durum", null, oturum)).status, 200);
});

test("giriş bağlantısı bir kez kullanılır, süresi dolar, değiştirilemez", async () => {
  const b = kur();
  const kod = (await girisBaglantisi(b.env)).split("#giris=")[1];
  assert.equal((await b.istek("giris", { kod: kod.slice(0, -1) + (kod.endsWith("0") ? "1" : "0") })).status, 401);
  assert.equal((await b.istek("giris", { kod })).status, 200);
  assert.equal((await b.istek("giris", { kod })).status, 401);
  const gercek = Date.now;
  const eski = (await girisBaglantisi(b.env)).split("#giris=")[1];
  Date.now = () => gercek() + 11 * 60000;
  try { assert.equal((await b.istek("giris", { kod: eski })).status, 401); } finally { Date.now = gercek; }
});

test("Telegram içinden yalnız Mert girer; bayat veya başka botun imzası geçmez", async () => {
  const b = kur();
  assert.equal((await b.istek("giris", { telegram: telegramVerisi(42) })).status, 200);
  for (const v of [telegramVerisi(43), telegramVerisi(42, { token: "X" }), telegramVerisi(42, { yas: 7200 }), telegramVerisi(43).replace("43", "42"), "hash=1", ""]) assert.equal((await b.istek("giris", { telegram: v })).status, 401, v);
});

test("durum ekranı okurken pod açmaz, sohbete yazmaz, promptları taşımaz", async () => {
  const b = kur();
  const o = await b.gir();
  const d = await b.istek("durum", null, o);
  assert.equal(d.kuyruk.length, 2);
  assert.equal(d.pod.bakiye, 9);
  assert.equal(d.uretim, null);
  assert.ok(d.tarzlar.every((t) => /^[\p{L}\d]/u.test(t.ad)));
  assert.ok(!JSON.stringify(d.kuyruk).includes("sahne_promptlari"));
  assert.equal((await b.istek("kanal", null, o)).videolar[0].baslik, "<b>V</b>");
  assert.equal((await b.istek("is?id=a1", null, o)).is.sahne_promptlari[0], "p");
  assert.equal(b.tg.length, 0);
  assert.ok(b.gql.every((q) => !q.includes("mutation")));
});

test("siteden verilen komut botla aynı işi yapar ve sohbete mesaj düşmez", async () => {
  const b = kur({ pods: [{ id: "p1", name: "mert-engine", desiredStatus: "RUNNING", costPerHr: 0.5 }] });
  const o = await b.gir();
  const kos = async (komut) => { const r = await b.istek("komut", { komut }, o); assert.ok(r.ok, `${komut}: ${r.mesaj}`); return r; };
  await kos("/is_tasi a2 bas");
  assert.deepEqual(b.json("uret_kuyruk").map((k) => k.id), ["a2", "a1"]);
  await kos("/is_kalite a1 4K60");
  assert.equal(b.json("uret_kuyruk")[1].cozunurluk, "4K60");
  await kos("/yayin_mod auto");
  assert.equal(b.store.get("yt_upload_mode"), "auto");
  await kos("/uyari 5");
  await kos("/rapor_ayar kapat");
  assert.deepEqual([b.json("panel_ayar").uyari, b.json("panel_ayar").rapor], [5, null]);
  await kos(`/zamanla ${VID} ${Math.floor(Date.now() / 1000) + 9000}`);
  assert.equal(b.json("yayin_plani").length, 1);
  await kos(`/yayinla ${VID}`);
  assert.equal(b.json("uretim_gecmis")[0].durum, "yayinda");
  await kos("/tekrar g1");
  await kos("/uret_sil a1");
  assert.ok(!b.json("uret_kuyruk").some((k) => k.id === "a1"));
  await kos("/uret_baslat");
  await kos("/kapat p1 evet");
  assert.ok(b.gql.some((q) => q.includes("podStop")));
  assert.match((await kos("/link")).mesaj, /https:\/\/p1-8080\.proxy\.runpod\.net\/\?k=[0-9a-f]{32}/);
  assert.match((await kos("/sistem")).mesaj, /🟢 Telegram/);
  assert.deepEqual(b.tg.filter((m) => m.metod !== "getWebhookInfo"), []);
});

test("aynı anda iki kez başlatmak tek pod açar", async () => {
  const b = kur();
  const o = await b.gir();
  const r = await Promise.all([1, 2].map(() => b.istek("komut", { komut: "/uret_baslat" }, o)));
  assert.equal(b.gql.filter((q) => q.includes("podFindAndDeploy")).length, 1);
  assert.equal(r.filter((x) => x.ok).length, 1);
  assert.match(r.find((x) => !x.ok).mesaj, /zaten sürüyor/);
});

test("listede olmayan komut çalışmaz; başarısız sonuç başarı gibi görünmez", async () => {
  const b = kur({ kv: { uret_kuyruk: [] }, ytYok: true });
  const o = await b.gir();
  for (const komut of ["/sil_pod p1", "/evrim x", "/evrim_merge 1", "/olustur_pod x", "/uret_baslat x", "/is_tasi a1 bas\n/evrim", "merhaba", ""]) assert.equal((await b.istek("komut", { komut }, o)).mesaj, "Bu işlem siteden yapılamaz.", komut);
  for (const komut of ["/uret_baslat", `/yayinla ${VID}`, `/yt_gizle ${VID} evet`]) assert.equal((await b.istek("komut", { komut }, o)).ok, false, komut);
  assert.ok(b.gql.every((q) => !q.includes("mutation")));
});

test("metin düzenleme kaydeder; sınırı aşan ve bilinmeyen alan reddedilir", async () => {
  const b = kur();
  const o = await b.gir();
  assert.ok((await b.istek("duzenle", { alan: "baslik", id: "a1", metin: "Yepyeni başlık" }, o)).ok);
  assert.equal(b.json("uret_kuyruk")[0].baslik, "Yepyeni başlık");
  for (const v of [{ alan: "baslik", id: "a1", metin: "x".repeat(101) }, { alan: "constructor", id: "a1", metin: "x" }, { alan: "baslik", id: "a1", metin: " " }, { alan: "baslik", id: "a1", metin: "/x" }, { alan: "baslik", id: "a1", metin: "<b>" }]) assert.equal((await b.istek("duzenle", v, o)).ok, false, JSON.stringify(v).slice(0, 80));
  assert.equal(b.json("uret_kuyruk")[0].baslik, "Yepyeni başlık");
});

test("başarılı işin metninde geçen 'bulunamadı' işi başarısız göstermez", async () => {
  const b = kur();
  const y = await b.istek("duzenle", { alan: "baslik", id: "a1", metin: "Kayıp şehir hiç bulunamadı" }, await b.gir());
  assert.equal(y.ok, true, y.mesaj);
});

test("yeni video seçilen ayarla kuyruğa girer, pod açılmaz", async () => {
  const b = kur();
  const o = await b.gir();
  const r = await b.istek("yeni", { konu: "Işık arayan robot", tarz: "anime", sure: 15, res: "1080p60", yayin: "video" }, o);
  assert.ok(r.ok, r.mesaj);
  const yeni = b.json("uret_kuyruk").at(-1);
  assert.deepEqual([yeni.id, yeni.cozunurluk, yeni.yayin_turu, yeni.sahneler], [r.id, "1080p60", "video", 3]);
  assert.equal(b.store.get("wiz_res"), "1080p60");
  assert.match(JSON.stringify([...b.store].filter(([k]) => k.startsWith("konu"))), /Işık arayan robot|ışık arayan robot/); // Rastgele bir daha önermesin
  assert.equal((await b.istek("yeni", { konu: " " }, o)).ok, false);
  assert.ok((await b.istek("yeni", { rastgele: true }, o)).ok);
  assert.ok(b.gql.every((q) => !q.includes("mutation")));
  assert.equal(b.tg.length, 0);
});

test("/site komutu Telegram içinde açan düğmeyi ve çalışan giriş bağlantısını yollar", async () => {
  const b = kur();
  let p;
  const gonder = (text) => worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify({ message: { text, from: { id: 42 }, chat: { id: 42 } } }) }), b.env, { waitUntil: (x) => (p = x) });
  for (const t of ["/site", "/start site"]) {
    await gonder(t);
    await p;
    const [[uygulama], [tarayici]] = b.tg.at(-1).reply_markup.inline_keyboard;
    assert.match(uygulama.web_app.url, /^https:.*\/site\/$/);
    assert.equal((await b.istek("giris", { kod: tarayici.url.split("#giris=")[1] })).status, 200);
  }
});

test("sayfa dosyaları webhook adresini kapatmaz ve sayfada anahtar yoktur", async () => {
  const kok = new URL("../video/telegram/public/", import.meta.url);
  assert.deepEqual(readdirSync(kok).sort(), ["_headers", "site"]);
  const sayfa = readFileSync(new URL("site/index.html", kok), "utf8");
  for (const [, yol] of sayfa.matchAll(/(?:src|href)="([^"#]+)"/g)) assert.ok(existsSync(new URL(`site/${yol}`, kok)), yol);
  const b = kur();
  const r = await worker.fetch(new Request("https://w/"), b.env, {});
  assert.deepEqual([r.status, r.headers.get("location")], [302, "https://w/site/"]);
});

test("sonuç, videonun kendi metnine bakılarak yanlış anlaşılmaz", async () => {
  // Başlık ve senaryo, hata mesajlarında geçen sözleri taşıyor
  const b = kur({ kv: { ...KV(), uret_kuyruk: [is("a1"), is("a2", { baslik: "Kayıp şehir bulunamadı", konu: "Dinozorlar artık yok", seslendirmeler: ["Robot yanıt vermiyor."] })] } });
  const o = await b.gir();
  const kos = async (komut) => b.istek("komut", { komut }, o);
  for (const komut of ["/is_kalite a2 4K60", "/is_tasi a2 yukari", `/yt_gizle ${VID} evet`, `/zamanla ${VID} iptal`]) assert.ok((await kos(komut)).ok, komut);
  const r = await kos("/is_tasi a2 yukari"); // zaten başta: taşındı denmez
  assert.deepEqual([r.ok, r.mesaj], [false, "⚠️ Zaten en başta."]);
  assert.match((await kos("/is_tasi a1 asagi")).mesaj, /Zaten en sonda/);
  assert.ok((await kos("/uret_sil a2")).ok);
  const gec = await kos(`/zamanla ${VID} ${Math.floor(Date.now() / 1000) - 60}`);
  assert.ok(!gec.ok && /saat geçti/.test(gec.mesaj), gec.mesaj);
  assert.deepEqual(b.json("yayin_plani"), []);
});

test("üretilen veya yalnız yüklenecek iş değişmez, değişti de denmez", async () => {
  const kuyruk = [is("a1"), is("a2", { hazir_video: "/workspace/x.mp4" })];
  const b = kur({ kv: { ...KV(), uret_kuyruk: kuyruk, uretim_durum: { id: "a1", baslik: "B", asama: "Sahne 1/3", ts: Date.now() } } });
  const o = await b.gir();
  for (const id of ["a1", "a2"]) {
    for (const [uc, v] of [["komut", { komut: `/is_kalite ${id} 4K60` }], ["komut", { komut: `/uret_yenile ${id}` }], ["duzenle", { alan: "istek", id, metin: "daha komik" }]]) {
      const r = await b.istek(uc, v, o);
      assert.ok(!r.ok && /^⚠️/.test(r.mesaj), `${id} ${uc}: ${r.mesaj}`);
    }
  }
  assert.equal((await b.istek("duzenle", { alan: "baslik", id: "a1", metin: "Yeni" }, o)).ok, false);
  assert.deepEqual(b.json("uret_kuyruk"), kuyruk);
});

test("siteden kurulan dizi Telegram'daki diziyle aynı kayda yazılır; bölüm, ad ve silme çalışır", async () => {
  const b = kur();
  const o = await b.gir();
  const ilk = await b.istek("yeni", { tur: "dizi", konu: "Denizden korkan korsan", sure: 5, res: "1080p60", yayin: "video", altyazi: "neon" }, o);
  assert.ok(ilk.ok, ilk.mesaj);
  const is1 = b.json("uret_kuyruk").at(-1);
  // Dizi bölümü en az 10 saniyedir, ama Mert'in kayıtlı süresi seçtiği gibi kalır.
  assert.deepEqual([is1.id, is1.dizi.bolum, is1.sure, is1.cozunurluk, is1.yayin_turu, is1.altyazi], [ilk.id, 1, 10, "1080p60", "video", "neon"]);
  assert.deepEqual(["sure", "res", "yayin", "altyazi"].map((k) => b.store.get(`wiz_${k}`)), ["5", "1080p60", "video", "neon"]);
  const [d] = (await b.istek("diziler", null, o)).diziler;
  assert.deepEqual([d.ad, d.bolumler.length, d.bolumler[0].kuyrukta], ["Korkak Korsan", 1, is1.id]);
  const iki = await b.istek("yeni", { tur: "dizi", dizi: d.id, konu: "" }, o);
  assert.ok(iki.ok, iki.mesaj);
  const is2 = b.json("uret_kuyruk").at(-1);
  assert.deepEqual([is2.dizi.id, is2.dizi.bolum, is2.dizi.karakter], [d.id, 2, is1.dizi.karakter]);
  assert.ok((await b.istek("duzenle", { alan: "dizi", id: d.id, metin: "Kayıp Harita bulunamadı" }, o)).ok);
  assert.equal(b.json("diziler")[0].ad, "Kayıp Harita bulunamadı");
  assert.equal((await b.istek("duzenle", { alan: "dizi", id: d.id, metin: "x".repeat(41) }, o)).ok, false);
  assert.equal((await b.istek("yeni", { tur: "dizi", dizi: "yok" }, o)).ok, false);
  assert.ok((await b.istek("komut", { komut: `/dizi_sil ${d.id} evet` }, o)).ok);
  assert.deepEqual(b.json("diziler"), []);
  assert.equal(b.tg.length, 0);
  assert.ok(b.gql.every((q) => !q.includes("mutation")));
});

test("iki yollu hikâye yazılır; yayınlanınca oylar sayılır ve kazanan yolun devamı kuyruğa girer", async () => {
  const b = kur();
  const o = await b.gir();
  const r = await b.istek("yeni", { tur: "secim", rastgele: true, sure: 15 }, o);
  assert.ok(r.ok, r.mesaj);
  const once = (await b.istek("diziler", null, o)).secimler[0];
  assert.deepEqual([once.id, once.yayinda, once.oy], [r.id, false, null]);
  b.store.set("uretim_gecmis", JSON.stringify([{ id: r.id, baslik: "V", videoId: VID, durum: "yayinda", sure: 15, ts: Date.now() }]));
  const [s] = (await b.istek("diziler", null, o)).secimler;
  assert.deepEqual([s.oy.A, s.oy.B, s.kazanan, s.a], [2, 1, "a", "kapıyı açsın"]);
  const d = await b.istek("komut", { komut: `/secim_devam ${s.id} a` }, o);
  assert.ok(d.ok, d.mesaj);
  const { bolum, a, b: ikinci } = b.json("uret_kuyruk").at(-1).secim;
  assert.deepEqual([bolum, a, ikinci], [2, "halatı tutsun", "suya atlasın"]); // devam bölümü yeni bir ikilem sorar
  assert.equal(b.tg.length, 0);
});

test("film bölümleri seçilir ve kuyruğa girer; bölüm adındaki söz sonucu şaşırtmaz", async () => {
  const kayit = (id, baslik) => ({ id, baslik, videoId: VID, durum: "yayinda", res: "720p60", tur: "short", sure: 15, ts: Date.now() - 1000 });
  const b = kur({ kv: { uret_kuyruk: [], uretim_gecmis: [kayit("g1", "Kayıp şehir bulunamadı"), kayit("g2", "İki"), kayit("g3", "Üç")] } });
  const o = await b.gir();
  assert.deepEqual((await b.istek("diziler?id=7", null, o)).film.bolumler.map((x) => x.secili), [true, true, true]);
  const c = await b.istek("komut", { komut: "/film_sec g2 7" }, o);
  assert.ok(c.ok, c.mesaj);
  const f = (await b.istek("diziler?id=7", null, o)).film;
  assert.deepEqual([f.sn, f.bolumler.filter((x) => x.secili).length, f.kuyrukta], [30, 2, ""]);
  assert.ok((await b.istek("komut", { komut: "/film_kur 7" }, o)).ok);
  const [film] = b.json("uret_kuyruk");
  assert.equal(film.bolumler.length, 2);
  assert.equal((await b.istek("durum", null, o)).kuyruk[0].film, 2);
  assert.equal((await b.istek("komut", { komut: "/film_kur 7" }, o)).ok, false); // kuyrukta tek film olur
  assert.equal((await b.istek("komut", { komut: `/is_altyazi ${film.id} neon` }, o)).ok, false);
});

test("altyazı stili ve kapak yazısı değişir; gündem yalnız fikir verir", async () => {
  const b = kur();
  const o = await b.gir();
  assert.ok((await b.istek("komut", { komut: "/altyazi karaoke" }, o)).ok);
  assert.ok((await b.istek("komut", { komut: "/is_altyazi a1 tek" }, o)).ok);
  assert.equal((await b.istek("komut", { komut: "/altyazi yamuk" }, o)).ok, false);
  assert.ok((await b.istek("duzenle", { alan: "kapak", id: "a1", metin: "GÜMÜŞ KAPI".normalize("NFD") }, o)).ok);
  assert.equal(b.json("uret_kuyruk")[0].kapak, "GÜMÜŞ KAPI"); // Safari'de yapıştırılan yazıda harfler ayrık gelebilir
  assert.ok((await b.istek("duzenle", { alan: "kapak", id: "a1", metin: "SON KAPI" }, o)).ok);
  const [is1] = b.json("uret_kuyruk");
  assert.deepEqual([is1.altyazi, is1.kapak, b.store.get("wiz_altyazi")], ["tek", "SON KAPI", "karaoke"]);
  const g = await b.istek("gundem", null, o);
  assert.ok(g.ok, g.mesaj);
  assert.deepEqual([g.fikirler.length, g.fikirler[0].gundem], [3, "Kahve"]);
  assert.equal(b.json("uret_kuyruk").length, 2);
  assert.equal(b.tg.length, 0);
});

test("Telegram'daki bütün video ayarları sitede de var; seçilen ayar işe ve sonraki videolara geçer", async () => {
  const b = kur({ sahne: 5 });
  const o = await b.gir();
  const d = await b.istek("durum", null, o);
  assert.deepEqual(Object.keys(d.wiz), Object.keys(d.secenek));
  assert.deepEqual(Object.keys(d.secenek), acikAyarlar().map(([k]) => k)); // gizli ayar sitede de görünmez
  for (const [k, t] of acikAyarlar()) {
    assert.deepEqual(d.secenek[k].map((x) => String(x.id)), Object.keys(t.degerler));
    assert.ok(d.secenek[k].some((x) => x.id === d.wiz[k]), k);
  }
  assert.ok(d.secenek.anlatici.every((x) => x.id === "oto" || existsSync(new URL(`../video/telegram/public/site/ses/${x.id}.mp3`, import.meta.url))), "her sesin örneği olmalı");
  for (const k of ["anlatici masal", "tts chatterbox"]) assert.ok((await b.istek("komut", { komut: `/video_ayar ${k}` }, o)).ok, k);
  assert.equal((await b.istek("komut", { komut: "/video_ayar kurgu sade" }, o)).ok, !VIDEO_AYAR.kurgu.gizli);
  assert.equal((await b.istek("komut", { komut: "/video_ayar sifirla" }, o)).ok, false);
  const y = await b.istek("yeni", { konu: "Işık arayan robot", sure: 25, anlatici: "korku", altyazi: "yamuk" }, o);
  assert.ok(y.ok, JSON.stringify(y));
  const yeni = b.json("uret_kuyruk").at(-1);
  assert.deepEqual([yeni.sure, yeni.anlatici, yeni.altyazi, yeni.tts], [25, "korku", "oto", "chatterbox"]);
  assert.equal(b.store.get("wiz_anlatici"), "korku");
  assert.ok((await b.istek("komut", { komut: `/is_anlatici ${yeni.id} huzur` }, o)).ok);
  assert.equal(b.json("uret_kuyruk").at(-1).anlatici, "huzur");
});

test("yeniden üretilen bölümün eskisi filmde dokunulmaz; yenisi çıkarılınca geri gelir", async () => {
  const kayit = (id, baslik, once) => ({ id, baslik, videoId: VID, durum: "yayinda", res: "720p60", tur: "short", sure: 15, ts: Date.now() - once });
  const b = kur({ kv: { uret_kuyruk: [], uretim_gecmis: [kayit("yeni", "Kayıp Fener", 1000), kayit("diger", "Buz", 2000), kayit("eski", "Kayıp Fener", 3000)] } });
  const o = await b.gir();
  const liste = async () => Object.fromEntries((await b.istek("diziler?id=7", null, o)).film.bolumler.map((x) => [x.id, [x.secili, x.eski]]));
  assert.deepEqual(await liste(), { eski: [false, true], diger: [true, false], yeni: [true, false] });
  assert.ok((await b.istek("komut", { komut: "/film_sec yeni 7" }, o)).ok);
  assert.deepEqual(await liste(), { eski: [true, false], diger: [true, false], yeni: [false, false] }); // yenisi geri alınabilir
  assert.ok((await b.istek("komut", { komut: "/film_sec yeni 7" }, o)).ok);
  assert.deepEqual(await liste(), { eski: [false, true], diger: [true, false], yeni: [true, false] });
});

test("yapay zekâ susarsa dizi ve hikâye eklenmez, neden söylenir", async () => {
  const b = kur({ aiYok: true });
  const o = await b.gir();
  for (const v of [{ tur: "dizi", konu: "Korsan" }, { tur: "dizi", rastgele: true }, { tur: "secim", konu: "Dağcı" }]) {
    const r = await b.istek("yeni", v, o);
    assert.ok(!r.ok && /^⚠️/.test(r.mesaj), JSON.stringify(r));
  }
  assert.equal(b.json("uret_kuyruk").length, 2);
  assert.equal((await b.istek("gundem", null, o)).ok, false);
});

test("RunPod'a ulaşılamazsa site kod hatası değil anlaşılır bir cümle gösterir", async () => {
  const b = kur({ kv: { uret_kuyruk: [is("a1")] } });
  const oturum = await b.gir();
  const asil = globalThis.fetch;
  globalThis.fetch = async (url, init) => { if (String(url).includes("runpod")) throw new TypeError("fetch failed"); return asil(url, init); };
  const r = await b.istek("komut", { komut: "/uret_baslat" }, oturum);
  assert.deepEqual([r.ok, r.mesaj], [false, "bağlantı kurulamadı, birazdan tekrar dene"]);
});
