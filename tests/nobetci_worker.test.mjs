// Nöbetçi, anahtar yenileme ve pod kapanma süresi: botun kendi başına ayakta kalması.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { degistiren, podAcan, runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const { sureAdi, sureOku } = await import("../video/telegram/kapanma.js");
const { araOku, sessizAdi } = await import("../video/telegram/sessiz.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const DK = 60000;
const GROQ_LISTE = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"].map((id) => ({ id, context_window: 131072 }));

/** google(form): jeton sunucusunun yanıtı. giris(url): izin sayfasının yönlendirdiği adres. */
function kur({ kv = {}, pods = [], bakiye = 10, google, giris, groqModeller = () => Response.json({ data: GROQ_LISTE }), github, groq, yetki = 404 } = {}) {
  const store = new Map(Object.entries({ nobetci: { ts: Date.now(), youtube: "acik", groq: "acik", model: "" }, ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const kayit = { tg: [], runpod: [], jeton: [], anahtar: [] };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "istemci", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "eski",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, String(v)),
      delete: async (k) => void store.delete(k),
      list: async ({ prefix = "" } = {}) => ({ keys: [...store.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })), list_complete: true }),
    },
  };
  env.YAZAR = nesneTaklit(SenaryoYazari, env);
  const b = {
    env, store, kayit, pods, bakiye, yetki,
    json: (k) => JSON.parse(store.get(k) || "null"),
    son: () => kayit.tg.filter((m) => m.text).at(-1),
    metinler: () => kayit.tg.filter((m) => m.text).map((m) => m.text).join("\n---\n"),
    acti: () => kayit.runpod.filter(podAcan).length,
    async gonder(update) {
      let is;
      await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(update) }), env, { waitUntil: (p) => (is = p) });
      await is;
      await env.YAZAR.calistir();
    },
    dokun: (data) => b.gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yaz: (text, ek = {}) => b.gonder({ message: { message_id: 55, text, from: { id: 42 }, chat: { id: 42 }, ...ek } }),
    async tur() { await worker.scheduled({}, env); await env.YAZAR.calistir(); },
    api: async (yol, govde, key = "K") => worker.fetch(new Request("https://w" + yol, { method: govde ? "POST" : "GET", headers: { "x-mert-key": key }, body: govde && JSON.stringify(govde) }), env, {}),
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) {
      const metod = url.split("/").pop();
      kayit.tg.push({ metod, ...JSON.parse(init.body) });
      return Response.json({ ok: true, result: metod === "getWebhookInfo" ? { url: "https://w/", max_connections: 40 } : { message_id: 900 } });
    }
    if (url.includes("oauth2.googleapis")) {
      const form = Object.fromEntries(init.body);
      kayit.jeton.push(form);
      return Response.json(google?.(form) || { access_token: "tok" });
    }
    if (url.includes("accounts.google.com")) return new Response(null, { status: 302, headers: { location: (giris || (() => "https://accounts.google.com/v3/signin/identifier?x=1"))(new URL(url).searchParams.get("redirect_uri")) } });
    if (url.includes("googleapis.com/youtube")) return Response.json({ items: [{ id: "vid", snippet: { title: "Pıt <Kanalı>" }, statistics: { viewCount: "5" }, contentDetails: { relatedPlaylists: { uploads: "UU" } }, status: { privacyStatus: "private" } }] });
    if (url.includes("groq.com")) {
      kayit.anahtar.push(init.headers.Authorization);
      if (url.endsWith("/models")) return groqModeller(init.headers.Authorization);
      const c = groq?.(JSON.parse(init.body));
      return Response.json({ choices: [{ message: { content: c === undefined ? "bozuk{" : JSON.stringify(c) } }] });
    }
    if (url.includes("api.github.com")) return github?.(init.headers.Authorization) || Response.json({ workflow_runs: [] });
    if (url.includes("runpod.io")) {
      const anahtar = init.headers.Authorization;
      if (anahtar && anahtar !== "Bearer K") kayit.anahtar.push(anahtar);
      return runpodTaklit(url, anahtar ? { ...init, headers: { ...init.headers, Authorization: "Bearer K" } } : init, kayit.runpod, { pods: b.pods, bakiye: b.bakiye, gql: () => ({}), yetki: b.yetki });
    }
    throw new Error("beklenmeyen istek: " + url);
  };
  return b;
}
const tuslar = (m) => (m.reply_markup?.inline_keyboard || []).flat();
const zaman = (t, ms) => t.mock.timers.setTime(Date.now() + ms);
const pod = (ek) => ({ id: "p1", name: "mert-engine-a40-auto", desiredStatus: "RUNNING", ...ek });

test("nöbetçi kapanan YouTube oturumunu bir kez söyler, bağlanınca düzeldiğini de söyler; ağ hatasında susar", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T09:00:00Z") });
  let durum = { error: "internal_failure" };
  const b = kur({ google: () => durum });
  const say = () => b.kayit.tg.filter((m) => /YOUTUBE OTURUMU KAPANDI/.test(m.text)).length;
  zaman(t, 60 * DK);
  await b.tur();
  assert.equal(say(), 0, "Google'ın geçici hatası kapanma sayılmaz");
  durum = { error: "invalid_grant", error_description: "Token has been expired or revoked." };
  zaman(t, 60 * DK);
  await b.tur();
  assert.equal(say(), 1);
  assert.ok(tuslar(b.kayit.tg.find((m) => /KAPANDI/.test(m.text))).some((d) => d.callback_data === "+/youtube_bagla"));
  for (let i = 0; i < 6; i++) (zaman(t, 15 * DK), await b.tur());
  assert.equal(say(), 1, "aynı haber yinelenmez");
  durum = { access_token: "tok" };
  zaman(t, 60 * DK);
  await b.tur();
  assert.match(b.metinler(), /YouTube oturumu yeniden açık/);
});

test("deneme modundaki Google izni dolmadan haber verilir", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T09:00:00Z") });
  let kalan = 5 * 86400;
  const b = kur({ google: () => ({ access_token: "tok", refresh_token_expires_in: kalan }) });
  zaman(t, 60 * DK);
  await b.tur();
  assert.doesNotMatch(b.metinler(), /KAPANMAK ÜZERE/);
  kalan = 30 * 3600;
  zaman(t, 60 * DK);
  await b.tur();
  assert.match(b.metinler(), /KAPANMAK ÜZERE[\s\S]*30 saat/);
});

test("nöbetçi geçersiz Groq anahtarını ve değişen modeli söyler", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T09:00:00Z") });
  let yanit = () => Response.json({ data: GROQ_LISTE.slice(1) });
  const b = kur({ kv: { model_vekil: { "openai/gpt-oss-120b": { id: "moonshotai/kimi-k3", cikar: [], ts: 1 } } }, groqModeller: () => yanit() });
  zaman(t, 60 * DK);
  await b.tur();
  assert.match(b.metinler(), /MODELİ DEĞİŞTİ[\s\S]*gpt-oss-120b kaldırıldı, yerine kimi-k3 yazıyor/);
  yanit = () => new Response("{}", { status: 401 });
  zaman(t, 60 * DK);
  await b.tur();
  zaman(t, 60 * DK);
  await b.tur();
  assert.equal(b.kayit.tg.filter((m) => /GROQ ANAHTARI GEÇERSİZ/.test(m.text)).length, 1);
  assert.equal(b.kayit.tg.filter((m) => /MODELİ DEĞİŞTİ/.test(m.text)).length, 1);
});

test("RunPod'un yeni yolunda pod açamayan anahtar, eski yol kapanmadan bir kez söylenir; sınama hiçbir poda dokunmaz", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-30T09:00:00Z") });
  const b = kur();
  const say = () => b.kayit.tg.filter((m) => /RUNPOD ANAHTARI YENİLENMELİ/.test(m.text)).length;
  const saat = async () => (zaman(t, 60 * DK), await b.tur());
  await saat();
  assert.equal(b.json("nobetci").runpod, "acik");
  assert.doesNotMatch(b.metinler(), /RunPod anahtarı|RUNPOD/, "sağlam anahtar haber değildir");
  b.yetki = 500;
  await saat();
  assert.equal(b.json("nobetci").runpod, "acik", "RunPod'un kendi arızası yetki kaybı sayılmaz");
  b.yetki = 403;
  for (let i = 0; i < 3; i++) await saat();
  assert.equal(say(), 1, "aynı haber yinelenmez");
  assert.ok(tuslar(b.kayit.tg.find((m) => /RUNPOD ANAHTARI/.test(m.text))).some((d) => d.callback_data === "+/anahtarlar runpod"));
  await b.dokun("/sistem");
  assert.match(b.son().text, /RunPod.*anahtarı yenile/);
  b.yetki = 404;
  await saat();
  assert.match(b.metinler(), /RunPod anahtarı pod açıp kapatabiliyor/);
  assert.equal(b.kayit.runpod.filter(degistiren).length, 0);
});

test("YouTube Telegram'dan yeniden bağlanır: adres yapıştırılır, yeni oturum şifreli saklanır, bot ve yeni pod onu kullanır", async () => {
  const b = kur({
    google: (f) => (f.grant_type === "authorization_code" ? { access_token: "yeni_tok", refresh_token: "yeni_gizli", scope: "https://www.googleapis.com/auth/youtube.force-ssl", refresh_token_expires_in: 604800 } : f.refresh_token === "yeni_gizli" ? { access_token: "tok" } : { error: "invalid_grant" }),
    pods: [pod({ id: "duran", desiredStatus: "EXITED", memoryInGb: 64 })],
    kv: { uret_kuyruk: [{ id: "a", konu: "x", baslik: "B" }] },
  });
  await b.dokun("/youtube_bagla");
  const adres = new URL(tuslar(b.son()).find((d) => d.url?.startsWith("https://accounts.google.com/")).url);
  assert.equal(adres.searchParams.get("redirect_uri"), "http://127.0.0.1:8765/");
  assert.equal(adres.searchParams.get("access_type"), "offline");
  assert.deepEqual(adres.searchParams.get("scope").split(" ").map((x) => x.split("/").at(-1)), ["youtube.force-ssl", "youtube.readonly", "yt-analytics.readonly"]);
  const durum = adres.searchParams.get("state");
  const podaGiden = async () => (await (await b.api("/kuyruk_api")).json()).yt_jeton;
  assert.equal(await podaGiden(), undefined);
  await b.yaz(`http://127.0.0.1:8765/?state=baskasi&code=4/abc&scope=x`);
  assert.match(b.son().text, /BAĞLANMADI/);
  await b.yaz(`http://127.0.0.1:8765/?state=${durum}&code=4%2Fabc&scope=x`);
  assert.match(b.son().text, /YOUTUBE BAĞLANDI[\s\S]*Pıt &lt;Kanalı&gt;[\s\S]*izlenme süresi okunamaz[\s\S]*7 gün sonra/); // rapor izni verilmese de bağlanır
  const istek = b.kayit.jeton.find((f) => f.grant_type === "authorization_code");
  assert.equal(istek.code, "4/abc");
  const { createHash } = await import("node:crypto");
  assert.equal(createHash("sha256").update(istek.code_verifier).digest("base64url"), adres.searchParams.get("code_challenge"));
  assert.ok(![...b.store.values()].some((v) => v.includes("yeni_gizli")), "oturum KV'de açık yazılmaz");
  await b.yaz(`http://127.0.0.1:8765/?state=${durum}&code=4%2Fabc&scope=x`);
  assert.match(b.son().text, /BAĞLANMADI/, "aynı adres ikinci kez geçmez");
  assert.equal(await podaGiden(), "yeni_gizli", "açık pod yeni oturumla yükler");
  await b.dokun("/uret_baslat");
  const acilan = b.kayit.runpod.filter(podAcan);
  assert.deepEqual(acilan.map((g) => g.islem), ["ac"], "eski oturumu taşıyan durmuş pod sürdürülmez");
  assert.equal(acilan[0].govde.env.YOUTUBE_REFRESH_TOKEN, "yeni_gizli");
  // Sır sonradan Cloudflare'de yenilenirse o geçerlidir. Yeni KV nesnesi: başka bir Worker kopyası, belleği boş.
  b.env.CHAT_MEMORY = { ...b.env.CHAT_MEMORY };
  b.env.YOUTUBE_REFRESH_TOKEN = "cloudflareden";
  b.kayit.jeton.length = 0;
  await b.dokun("/sistem");
  assert.ok(b.kayit.jeton.length && b.kayit.jeton.every((f) => f.refresh_token === "cloudflareden"));
});

test("dönüş adresi iPhone'un kopyaladığı gibi, http:// olmadan ve yanında sözle de tanınır; açık duran izin yeniden bağla denince geçerli kalır", async () => {
  for (const sar of [(x) => x, (x) => `http://${x}`, (x) => `bu geldi ${x} oldu mu`, (x) => `${x}\n`]) {
    const b = kur({ google: (f) => (f.grant_type === "authorization_code" ? { access_token: "yeni_tok", refresh_token: "yeni_gizli", scope: "https://www.googleapis.com/auth/youtube.force-ssl" } : { error: "invalid_grant" }) });
    await b.dokun("/youtube_bagla");
    const link = () => new URL(tuslar(b.son()).find((d) => d.url?.startsWith("https://accounts.google.com/")).url);
    const durum = link().searchParams.get("state");
    await b.yaz("/youtube_bagla durum");
    assert.match(b.son().text, /HENÜZ BAĞLANMADI[\s\S]*tek adım kaldı[\s\S]*127\.0\.0\.1/);
    await b.dokun("/youtube_bagla");
    assert.equal(link().searchParams.get("state"), durum);
    // Safari'nin kopyaladığı hâl: başında http:// yok, içindeki adresler çözülmüş.
    await b.yaz(sar(`127.0.0.1:8765/?state=${durum}&iss=https://accounts.google.com&code=4/0Abc-d_e&scope=https://www.googleapis.com/auth/youtube.force-ssl%20https://www.googleapis.com/auth/youtube.readonly`));
    assert.match(b.son().text, /YOUTUBE BAĞLANDI/);
    assert.equal(b.kayit.jeton.find((f) => f.grant_type === "authorization_code").code, "4/0Abc-d_e");
  }
  const eksik = kur({ google: () => ({ error: "invalid_grant" }) });
  await eksik.yaz("127.0.0.1:8765");
  assert.match(eksik.son().text, /ADRES EKSİK/);
  const bagli = kur({ google: () => ({ access_token: "tok" }) });
  await bagli.yaz("/youtube_bagla durum");
  assert.match(bagli.son().text, /YOUTUBE BAĞLI[\s\S]*Pıt/);
});

const GOOGLE_SAYFASI = (tur) => (d) => d.url?.startsWith(tur === "izin" ? "https://accounts.google.com/" : "https://console.cloud.google.com/auth/audience");
const baglan = async (b) => {
  await b.dokun("/youtube_bagla");
  const durum = new URL(tuslar(b.son()).find(GOOGLE_SAYFASI("izin")).url).searchParams.get("state");
  await b.yaz(`http://127.0.0.1:8765/?state=${durum}&code=4%2Fabc&scope=x`);
};

test("izin kalıcı olmadan önce Google'da yayınlama adımı istenir; süresiz izin görülünce o adım kalkar ve kalıcı olduğu yazar", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T09:00:00Z") });
  let omur = 604800;
  const b = kur({
    google: (f) => (f.grant_type === "authorization_code" ? { access_token: "tok", refresh_token: `izin${omur}`, scope: "https://www.googleapis.com/auth/youtube.force-ssl", ...(omur && { refresh_token_expires_in: omur }) } : { access_token: "tok" }),
    kv: { koc: { ts: 1, hata: "403", ders: "", videolar: {} }, kanal_dersi: { ts: Date.now(), metin: "ders" }, hedef: { ts: Date.now(), yaklasik: true } },
  });
  b.env.YOUTUBE_CLIENT_ID = "123456789012-abc.apps.googleusercontent.com";
  await b.dokun("/youtube_bagla");
  assert.match(b.son().text, /1\. <b>Kalıcı Yap[^]*Uygulamayı yayınla[^]*2\. <b>Google'da İzin Ver/);
  assert.equal(tuslar(b.son()).find(GOOGLE_SAYFASI()).url, "https://console.cloud.google.com/auth/audience?project=123456789012", "botun kendi projesi açılır");
  await baglan(b);
  assert.match(b.son().text, /YOUTUBE BAĞLANDI[^]*7 gün sonra kapatır[^]*Kalıcı Yap/);
  assert.ok(tuslar(b.son()).some(GOOGLE_SAYFASI()));
  assert.deepEqual([b.json("koc").hata, b.json("kanal_dersi"), b.json("hedef").ts], ["", { ts: 0, metin: "ders" }, 0], "verilen rapor izni ertesi güne kadar yeniden istenmez");

  // Google kalan süreyi yenilerken yazmasa da bağlanırken yazdığı bilinir. Kalıcı yapma haberi bir kez gelir, kapanmadan önce yine uyarılır.
  const say = (desen) => b.kayit.tg.filter((m) => desen.test(m.text)).length;
  for (let i = 0; i < 3; i++) (zaman(t, 60 * DK), await b.tur());
  assert.deepEqual([say(/YOUTUBE'U KALICI BAĞLA/), say(/KAPANMAK ÜZERE/)], [1, 0]);
  zaman(t, 125 * 60 * DK);
  await b.tur();
  assert.equal(say(/KAPANMAK ÜZERE/), 1);

  omur = 0;
  await baglan(b);
  assert.match(b.son().text, /YOUTUBE BAĞLANDI[^]*♾ Bu bağlantı kalıcı/);
  await b.dokun("/youtube_bagla");
  assert.doesNotMatch(b.son().text, /Kalıcı Yap/);
  await b.dokun("/sosyal hesap ana");
  assert.match(b.son().text, /♾ Bu bağlantı kalıcı/);
  const once = b.kayit.tg.length;
  for (let i = 0; i < 24 * 9; i += 12) (zaman(t, 12 * 60 * DK), await b.tur());
  assert.ok(!b.kayit.tg.slice(once).some((m) => /YOUTUBE (?:OTURUMU|'U)/.test(m.text || "")), "süresiz izin bir daha istenmez");
});

test("botun başka kopyası eski izni hatırlıyorsa ya da kayıt okunamadıysa YouTube kapandı denmez", async () => {
  const google = (f) => (f.grant_type === "authorization_code" ? { access_token: "tok", refresh_token: "yeni", scope: "https://www.googleapis.com/auth/youtube.force-ssl" } : f.refresh_token === "yeni" ? { access_token: "tok" } : { error: "invalid_grant" });
  const b = kur({ google });
  const birinci = b.env.CHAT_MEMORY, ikinci = { ...birinci };
  b.env.CHAT_MEMORY = ikinci;
  await b.dokun("/sistem"); // ikinci kopya kaydı izin yenilenmeden belleğe aldı
  assert.match(b.son().text, /YouTube.*oturum kapalı/);
  b.env.CHAT_MEMORY = birinci;
  await baglan(b);
  b.env.CHAT_MEMORY = ikinci;
  await b.dokun("/sistem");
  assert.doesNotMatch(b.son().text, /oturum kapalı/);
  // Yeni açılan kopya kaydı okuyamadı: elindeki eski izin geçmez ama bu, bağlantının koptuğunu göstermez.
  b.env.CHAT_MEMORY = { ...birinci, get: async (k, o) => { if (k === "anahtarlar") throw new Error("KV yanıt vermedi"); return birinci.get(k, o); } };
  await b.dokun("/sistem");
  assert.match(b.son().text, /Google şu an yanıt vermiyor/);
  assert.doesNotMatch(b.son().text, /oturum kapalı/);
  await b.yaz("gsk_" + "c".repeat(40));
  assert.match(b.son().text, /DEĞİŞMEDİ/, "okunamayan kaydın üstüne yazılmaz: YouTube izni silinirdi");
  b.env.CHAT_MEMORY = { ...birinci };
  await b.dokun("/sistem");
  assert.doesNotMatch(b.son().text, /oturum kapalı/);
});

test("Google dönüş adresini kabul etmezse sıradaki denenir, hiçbiri olmazsa ne ekleneceği söylenir", async () => {
  const hata = "https://accounts.google.com/signin/oauth/error?authError=x";
  const web = kur({ giris: (geri) => (geri.includes("127.0.0.1") ? hata : "https://accounts.google.com/v3/signin/identifier") });
  await web.dokun("/youtube_bagla");
  assert.equal(new URL(tuslar(web.son()).find((d) => d.url?.startsWith("https://accounts.google.com/")).url).searchParams.get("redirect_uri"), "https://developers.google.com/oauthplayground");
  const hic = kur({ giris: () => hata });
  await hic.dokun("/youtube_bagla");
  assert.match(hic.son().text, /KABUL ETMİYOR[\s\S]*oauthplayground/);
});

test("yapıştırılan anahtar denenir, çalışıyorsa geçerli olur ve mesaj silinir; çalışmıyorsa eskisi durur", async () => {
  const iyi = "gsk_" + "a".repeat(40);
  const b = kur({ groqModeller: (k) => (k === `Bearer ${iyi}` ? Response.json({ data: GROQ_LISTE }) : new Response("{}", { status: 401 })) });
  await b.yaz("gsk_" + "b".repeat(40));
  assert.match(b.son().text, /DEĞİŞMEDİ[\s\S]*401/);
  assert.equal(b.store.get("anahtarlar"), undefined);
  await b.yaz(iyi);
  assert.match(b.son().text, /ANAHTAR YENİLENDİ/);
  assert.equal(b.kayit.tg.filter((m) => m.metod === "deleteMessage" && m.message_id === 55).length, 2);
  b.kayit.anahtar.length = 0;
  await b.dokun("/sistem");
  assert.deepEqual([...new Set(b.kayit.anahtar)], [`Bearer ${iyi}`]);
});

test("RunPod anahtarı pod açıkken yenilenirse eskisi 12 saat daha geçer ama YouTube oturumunu alamaz; pod kapalıysa hemen reddedilir", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T09:00:00Z") });
  const [bir, iki] = ["C", "D"].map((h) => "rpa_" + h.repeat(40));
  const uclar = [["/kuyruk_api"], ["/arsiv/kare"], ["/paylas/is1", { boyut: 9, parca: 1 }]];
  const b = kur({ pods: [pod()] });
  const gecen = async (anahtar) => {
    const sonuc = [];
    for (const [yol, govde] of uclar) sonuc.push((await b.api(yol, govde, anahtar)).status !== 401);
    assert.equal(new Set(sonuc).size, 1, "üç uç da aynı anahtarı kabul eder");
    return sonuc[0];
  };
  const baskaKopya = () => (b.env.CHAT_MEMORY = { ...b.env.CHAT_MEMORY }); // belleği boş başka bir Worker kopyası
  await b.yaz(bir);
  assert.match(b.son().text, /YENİLENDİ[\s\S]*eski anahtarla/);
  for (let i = 0; i < 2; i++, baskaKopya()) assert.deepEqual([await gecen(bir), await gecen("K"), await gecen("baska"), await gecen("")], [true, true, false, false]);
  await b.yaz(iki); // pod bu kez "bir"i taşıyor
  for (let i = 0; i < 2; i++, baskaKopya()) assert.deepEqual([await gecen(iki), await gecen(bir), await gecen("K")], [true, true, false]);
  assert.ok(![...b.store.values()].some((v) => v.includes(bir) || v.includes(iki)), "eskisi de KV'de açık yazılmaz");
  zaman(t, 13 * 60 * DK);
  assert.deepEqual([await gecen(iki), await gecen(bir)], [true, false]);

  const kapali = kur({ pods: [pod({ desiredStatus: "EXITED" })] });
  await kapali.yaz(bir);
  assert.equal((await kapali.api("/kuyruk_api")).status, 401);
});

test("eski RunPod anahtarına yenilenen YouTube oturumu verilmez", async () => {
  const yeni = "rpa_" + "C".repeat(40);
  const b = kur({ pods: [pod()], google: (f) => (f.grant_type === "authorization_code" ? { access_token: "t", refresh_token: "yeni_gizli" } : { access_token: "t" }) });
  await b.dokun("/youtube_bagla");
  const durum = new URL(tuslar(b.son()).find((d) => d.url?.startsWith("https://accounts.google.com/")).url).searchParams.get("state");
  await b.yaz(`http://127.0.0.1:8765/?state=${durum}&code=4%2Fabc`);
  await b.yaz(yeni);
  const jeton = async (anahtar) => (await (await b.api("/kuyruk_api", null, anahtar)).json()).yt_jeton;
  assert.deepEqual([await jeton(yeni), await jeton("K")], ["yeni_gizli", undefined]);
});

test("yalnız okuyabilen RunPod anahtarı saklanmaz, hangi yetkinin seçileceği söylenir", async () => {
  const b = kur();
  b.yetki = 403;
  await b.yaz("rpa_" + "R".repeat(40));
  assert.match(b.son().text, /ANAHTAR DEĞİŞMEDİ[\s\S]*pod açamıyor[\s\S]*All[\s\S]*yetkisiyle[\s\S]*Eskisi duruyor/);
  assert.equal(b.store.get("anahtarlar"), undefined);
});

test("GitHub jetonu yalnız depoya yazabiliyorsa saklanır", async () => {
  let push = false;
  const b = kur({ github: () => Response.json({ permissions: { push } }) });
  await b.yaz("github_pat_" + "d".repeat(40));
  assert.match(b.son().text, /yazma yetkisi yok/);
  push = true;
  await b.yaz("github_pat_" + "d".repeat(40));
  assert.match(b.son().text, /YENİLENDİ/);
});

test("pod açılmadan önce bakiye ve YouTube denenir; Mert isterse yine de üretir", async () => {
  const gecmis = [{ id: "g", durum: "yayinda", dk: 80, usd: 0.79, sure: 15, res: "720p60", ts: 1 }];
  const kuyruk = [{ id: "a", konu: "x", baslik: "B", sure: 15, cozunurluk: "720p60" }];
  const fakir = kur({ bakiye: 0.5, kv: { uret_kuyruk: kuyruk, uretim_gecmis: gecmis } });
  await fakir.dokun("/uret_baslat");
  assert.match(fakir.son().text, /Pod açılmadı\. Bakiyen \$0\.50, sıradaki video yaklaşık \$0\.79/);
  assert.equal(fakir.acti(), 0);
  assert.ok(tuslar(fakir.son()).some((d) => d.text === "▶️ Yine de Üret" && d.callback_data === "/uret_baslat ikinci"));
  await fakir.dokun("/uret_baslat ikinci");
  assert.equal(fakir.acti(), 1);
  const kopuk = kur({ kv: { uret_kuyruk: kuyruk }, google: () => ({ error: "invalid_grant" }) });
  await kopuk.dokun("/uret_baslat");
  assert.match(kopuk.son().text, /YouTube oturumu kapalı/);
  assert.equal(kopuk.acti(), 0);
  const kesinti = kur({ kv: { uret_kuyruk: kuyruk }, google: () => ({ error: "temporarily_unavailable" }) });
  await kesinti.dokun("/uret_baslat");
  assert.equal(kesinti.acti(), 1, "Google'ın geçici kesintisi üretimi durdurmaz");
});

test("yazılan süre saniyeye çevrilir", () => {
  const olmali = { 90: 90, "90 sn": 90, "45 saniye": 45, 5: 300, "5 dk": 300, "3 dakika olsun": 180, "1,5 dk": 90, "bir dakika": 60, "yarım saat": 1800, "1 saat": 3600, "Pod 2 Dakika bekle": 120, "bilmem": null,
    "1 dk 30 sn": 90, "1 dakika 30 saniye beklesin": 90, "1 dakika 30": 90, "2 dk ve 15 sn": 135, "1:30": 90, "bir buçuk dakika": 90, "2 buçuk dk": 150, "yarım dakika": 30, "on beş dakika": 900,
    "KIRK BEŞ SANİYE": 45, "çeyrek saat": 900, "5 dakika yani 300 saniye": 300, "30-40 saniye": 40, "0 saniye": 0, "on numara bir pod": null };
  for (const [m, sn] of Object.entries(olmali)) assert.equal(sureOku(m), sn, m);
  assert.deepEqual([30, 60, 90, 300].map(sureAdi), ["30 sn", "1 dk", "1 dk 30 sn", "5 dk"]);
});

test("Mert kapanma süresini düğmeyle, yanıtla ya da düz cümleyle ayarlar; pod süreyi kuyrukla birlikte alır", async () => {
  const b = kur();
  const podun = async () => (await (await b.api("/kuyruk_api")).json()).bosta_sn;
  assert.equal(await podun(), 60);
  await b.dokun("/kapanma 300 sn");
  assert.match(b.son().text, /✅ Pod artık işi bitince 5 dk bekleyip kapanacak/);
  assert.equal(await podun(), 300);
  await b.dokun("/kapanma yaz");
  await b.yaz("90 saniye", { reply_to_message: { text: b.son().text } });
  assert.equal(await podun(), 90);
  await b.yaz("pod kapanma süresi 10 dakika olsun");
  assert.equal(await podun(), 600);
  const cumleler = {
    "kapanma süresi 1,5 dk": 90, "Kapanma süresi 1 dk 30 sn": 90, "kapanma süresi yarım saat": 1800, "kapatma süresi 90 saniye": 90, "Kapatma süresini 3 dakika yap": 180,
    "pod boşta 2 dakika beklesin": 120, "VDS'in kapanma süresi bir buçuk dakika olsun": 90, "iş bitince 5 dakika beklesin": 300, "otomatik kapatma süresi 45 saniye": 45, "otomatik kapanmayı 6 dakika yap": 360, "boşta kalınca 4 dakika sonra kapansın": 240,
  };
  for (const [cumle, sn] of Object.entries(cumleler)) {
    await b.yaz(cumle);
    assert.equal(await podun(), sn, cumle);
  }
  for (const soru of ["kapatma süresi", "kapanma süresi ne kadar"]) {
    await b.yaz(soru);
    assert.match(b.son().text, /^⏱ <b>POD NE ZAMAN KAPANSIN/, soru);
  }
  for (const baska of ["kapanma süresi 5 dakika olan bir pod hakkında video üret", "iş bitince podu kapat", "5 dakika sonra 2 video ekle"]) {
    await b.yaz(baska);
    assert.equal(await podun(), 240, baska);
  }
  await b.dokun("/kapanma 600 sn");
  for (const olmaz of ["5 saniye", "3 saat"]) {
    await b.yaz(`/kapanma ${olmaz}`);
    assert.match(b.son().text, /değişmedi/, olmaz);
  }
  await b.yaz("/kapanma ne bileyim");
  assert.match(b.son().text, /anlayamadım/);
  assert.equal(await podun(), 600);
});

test("işi biten pod kendini kapatamazsa bot kapatır; işi olan ya da deneme podu kapatılmaz", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T09:00:00Z") });
  const dondu = async (ek) => {
    const b = kur({ pods: [pod()], ...ek });
    for (let i = 0; i < 4; i++) {
      await b.api("/kuyruk_api/done", { nabiz: "p1" });
      await b.tur();
      zaman(t, 15 * DK);
    }
    return b;
  };
  const durdu = (b) => b.kayit.runpod.some((g) => g.islem === "durdur");
  const bos = await dondu({});
  assert.ok(durdu(bos));
  assert.match(bos.metinler(), /açıktı, bakiyen erimesin diye kapattım/);
  assert.doesNotMatch(bos.metinler(), /ALARM/);
  assert.ok(!durdu(await dondu({ kv: { uret_kuyruk: [{ id: "a", konu: "x" }] } })));
  assert.ok(!durdu(await dondu({ kv: { pod_bosta_sn: "3600" } })), "Mert uzun süre istediyse beklenir");
  const surum = await dondu({ kv: { dil_suruyor: "es" } });
  assert.ok(!durdu(surum) && !/ALARM/.test(surum.metinler()), "pod öteki dildeki sürümü yapıyorsa kapatılmaz, unutulmuş sayılmaz");
  assert.ok(!durdu(await dondu({ pods: [pod({ name: "kalite-kiyas" })] })));
});

test("denemeden sonra ek çizim yapan pod yarıda kapatılmaz, süresi dolunca kapatılır", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T09:00:00Z") });
  const b = kur({ pods: [pod()] });
  const durdu = () => b.kayit.runpod.some((g) => g.islem === "durdur");
  await b.api("/kuyruk_api/done", { nabiz: "mesgul_p1" });
  for (let dk = 0; dk < 45; dk += 15) {
    await b.api("/kuyruk_api/done", { nabiz: "p1" });
    await b.tur();
    assert.ok(!durdu(), `${dk}. dakika`);
    zaman(t, 15 * DK);
  }
  assert.doesNotMatch(b.metinler(), /ALARM/);
  await b.api("/kuyruk_api/done", { nabiz: "p1" }); // program yaşıyor ama pod kapanmadı
  await b.tur();
  assert.ok(durdu());
});

test("bot kendiliğinden pod açmaz: kuyrukta iş olsa da iki gün boyunca Mert'in düğmesini bekler", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T09:00:00Z") });
  const b = kur({ kv: { yt_upload_mode: "auto", uret_kuyruk: [{ id: "mert1", konu: "x", baslik: "Mert'in işi" }] } });
  for (let i = 0; i < 192; i++) (await b.tur(), zaman(t, 15 * DK));
  assert.equal(b.acti(), 0);
  await b.dokun("/uret_baslat");
  assert.equal(b.acti(), 1);
});

test("sessiz saatler okunur: rakamla, sözle, gece yarısını aşarak", () => {
  for (const [yazi, ad] of [
    ["23:00-08:00", "23:00-08:00"], ["23 8", "23:00-08:00"], ["11-8", "23:00-08:00"], ["12-9", "00:00-09:00"], ["23.30 ile 7.15 arası", "23:30-07:15"], ["gece 11 ile sabah 8 arası", "23:00-08:00"],
    ["akşam 10'dan sabah 7'ye kadar", "22:00-07:00"], ["gece 12 sabah 9", "00:00-09:00"], ["gece yarısından 9'a kadar", "00:00-09:00"], ["gece 2 sabah 10", "02:00-10:00"], ["9-18", "09:00-18:00"], ["saat 24:00 - 08:00", "00:00-08:00"],
  ]) assert.equal(sessizAdi(araOku(yazi)), ad, yazi);
  for (const yazi of ["", "23", "8-8", "25-8", "23:75-08:00", "1 2 3", "gece sessiz ol", "2300-0800"]) assert.equal(araOku(yazi), null, yazi);
});

test("sessiz saatlerde haber ötmeden gelir; açık pod, biten para ve kapanan YouTube yine öter", async (t) => {
  const saat = (x) => t.mock.timers.setTime(Date.parse(`2026-12-28T${x}:30Z`)); // Türkiye üç saat ileride
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T18:00:00Z") });
  const otmez = (b) => b.son().disable_notification === true;
  let acik = true;
  const b = kur({ google: () => (acik ? null : { error: "invalid_grant" }) });
  saat("21:30");
  await b.yaz("merhaba");
  assert.ok(!otmez(b), "ayar yokken her mesaj öter");
  await b.dokun("/sessiz");
  assert.match(b.son().text, /Şu an: <b>kapalı/);
  await b.dokun("/sessiz 23:00-08:00");
  assert.deepEqual(b.json("sessiz"), { bas: 1380, bit: 480 });
  assert.match(b.son().text, /23:00-08:00 arası telefonun ötmez/);
  for (const [an, sessiz] of [["19:59", false], ["20:00", true], ["23:30", true], ["04:59", true], ["05:00", false]]) {
    saat(an);
    await b.yaz("/yardim");
    assert.equal(otmez(b), sessiz, an);
  }
  // Başka bir kopya da ayarı kendi hafızasından okur.
  saat("23:45");
  const c = kur({ kv: { sessiz: { bas: 1380, bit: 480 }, nobetci: { ts: 0, youtube: "acik", groq: "acik", model: "" }, panel_ayar: { uyari: 5 } }, bakiye: 2, google: () => ({ error: "invalid_grant" }), groqModeller: () => new Response("", { status: 401 }), pods: [{ id: "elle1", name: "deneme", desiredStatus: "RUNNING", costPerHr: 0.44, runtime: { uptimeInSeconds: 90000, gpus: [] } }] });
  await c.tur();
  const bul = (re) => { const m = c.kayit.tg.find((x) => re.test(x.text)); assert.ok(m, `${re} yok:\n${c.metinler()}`); return m.disable_notification === true; };
  assert.deepEqual([bul(/YOUTUBE OTURUMU KAPANDI/), bul(/BAKİYE AZALDI/), bul(/AÇIK POD ALARMI/), bul(/GROQ ANAHTARI GEÇERSİZ/)], [false, false, false, true]);
  assert.ok(c.kayit.tg.every((m) => !("acil" in m)), "iç işaret Telegram'a gitmez");
});

test("sessiz saatler yanıtla ya da düz cümleyle ayarlanır, kapatılır; konu yazısı ayar sanılmaz", async () => {
  const b = kur();
  await b.dokun("/sessiz yaz");
  assert.equal(b.son().reply_markup.force_reply, true);
  const istem = { reply_to_message: { message_id: 900, text: b.son().text, from: { id: 1, is_bot: true } } };
  await b.yaz("gece 11 sabah 8", istem);
  assert.deepEqual(b.json("sessiz"), { bas: 1380, bit: 480 });
  await b.yaz("belki", istem);
  assert.match(b.son().text, /anlayamadım[\s\S]*Şu an: <b>23:00-08:00/);
  await b.yaz("gece 12 ile sabah 9 arası bana ötme");
  assert.deepEqual(b.json("sessiz"), { bas: 0, bit: 540 });
  await b.dokun("/bildirimler");
  assert.match(b.son().text, /Sessiz saatler: <b>00:00-09:00/);
  await b.yaz("sessiz saatleri kapat");
  assert.equal(b.json("sessiz"), null);
  for (const konu of ["sessiz bir ormanda 2 çocuk 10 saniye koşsun", "bildirim gelen 3 telefon ve 5 kedi"]) await b.yaz(konu);
  assert.equal(b.json("sessiz"), null);
});
