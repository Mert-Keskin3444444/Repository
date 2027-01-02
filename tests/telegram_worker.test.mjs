// Telegram Worker uçtan uca testleri: gerçek fetch() girişi, sahte Telegram/RunPod/Groq/YouTube.
import "./ozelliksiz.mjs";
import { dayanikliKv } from "../video/telegram/kv.js";
import { DOGA_ANLARI, HAMLELER, tarzTohumu, tohumKonu, TOHUMLAR } from "../video/telegram/konu.js";
import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";
import { existsSync } from "node:fs";
import { afterEach, test } from "node:test";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { degistiren, podAcan, runpodTaklit } from "./runpod_taklit.mjs";
import { GERCEK_NOTU, gercekOlay } from "../video/telegram/gercek.js";
import { cizgiDunyasi, GRUPLAR, ornekResmi, tarzAdaylari, tarzAgirligi, TARZLAR, TURLER } from "../video/telegram/tarz.js";

const { default: worker, SenaryoYazari, OrtakDeger } = await import(process.env.WORKER_JS || "../video/telegram/cloudflare_worker.js");
const { ornekHikaye } = await import("../video/telegram/ornek.js");
const { vekilleriUnut } = await import("../video/telegram/model.js");
const ID = "42";
const ANAHTAR = createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": ANAHTAR };

// Sözler birbirini yinelemez: yineleyen söz kusurdur.
const SOZLER = [
  "Küçük robot siste yalnız kalınca adımlarını hızlandırdı!",
  "Islak yapraklar kaydıkça paslı dizleri biraz zorlandı.",
  "Arkasındaki patika silinmiş, geri dönüş ihtimali bitmişti.",
  "Pilinde bir dakikalık enerji kaldı, dinlenmeye vakti yok.",
  "Yosunlu taştan sızan sıcaklık parmaklarına kadar ulaştı.",
  "Atkısı dallara takılınca onu bırakıp yürümeyi sürdürdü.",
];
const sahne = (i) => ({
  seslendirme: SOZLER[i - 1],
  prompt: `Scene ${i}. ` + "It walks slowly through a foggy pine forest while warm lantern light rolls over wet leaves and drifting mist. ".repeat(5),
});
const paket = (n) => ({
  baslik: "Ormandaki Kapı Neden Işık Saçıyor?",
  kapak: "ORMANDAKİ KAPI",
  aciklama: "Sisli bir ormanda yürüyen küçük robot, ışık saçan bir kapı bulur. Sizce kapının ardında ne var? #orman",
  hashtagler: ["#orman", "robot", "gizem"],
  nesne: null,
  karakter: "A small round brushed-copper robot with one glowing amber eye, a dented left shoulder and a frayed red wool scarf",
  dunya: "A misty pine forest with one round moss-covered stone door taller than a man, warm amber light and deep green shadows",
  kurgu: { amac: "Fener sönmeden kapıya ulaşmalı", engel: "Sis yolu yutuyor", donus: "Kapı kendiliğinden açılır", final: "Işığın kaynağı kendi eski feneridir" },
  ilk_yorum: "Kapıdan sızan ışığı ilk gördüğünüzde ne düşündünüz?",
  sahneler: Array.from({ length: n }, (_, i) => sahne(i + 1)),
});

// Silinen bir alan isteğe "undefined" diye girip soruyu düşürüyordu (PR 572: editörün çekilebilirlik sorusu). Yapay zekâya giden her istek denetlenir.
const bozukIstekler = [];
const istekBak = (g) => {
  const metin = (g?.messages || []).map((m) => (typeof m.content === "string" ? m.content : "")).join("\n");
  const yer = metin.search(/undefined|\[object|NaN(?!\p{L})/u);
  if (yer >= 0) bozukIstekler.push(metin.slice(Math.max(0, yer - 80), yer + 40));
  return g;
};
afterEach(() => assert.deepEqual(bozukIstekler.splice(0), []));

function kur({ webhook = {}, pods = [], kv = {}, groq, bakiye = 10, stopHata = false, runpodHata = {}, eskiYol = () => ({ errors: [{ message: "pod not found" }] }), tgEdit, ytAciklama = "D" } = {}) {
  // Testler pazartesi 10'da da koşar: o saatte gelen karne sayılan mesajlara karışmasın.
  const store = new Map(Object.entries({ karne_gun: new Date(Date.now() + 3 * 3600000).toISOString().slice(0, 10), gun_kapali: "1", plan_kapali: "1", yorum_kapali: "1", nobetci: JSON.stringify({ ts: Date.now() }), ...kv })); // nöbetçinin denemesi: nobetci_worker.test.mjs
  const kayit = { tg: [], runpod: [], groq: [], yt: [] };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: ID, RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  let ai;
  Object.defineProperty(env, "AI", { enumerable: true, configurable: true, get: () => ai, set: (x) => { ai = x && { ...x, run: (model, g, ...ek) => x.run(model, istekBak(g), ...ek) }; } });
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    const j = (x) => new Response(JSON.stringify(x));
    if (url.includes("api.telegram.org")) {
      const metod = url.split("/").pop();
      kayit.tg.push({ metod, ...govde });
      if (metod === "editMessageText" && tgEdit) return j(tgEdit);
      if (metod === "getWebhookInfo") return j({ ok: true, result: { url: "https://w/", max_connections: 40, ...webhook } });
      return j({ ok: true, result: { message_id: 900 } });
    }
    if (url.includes("runpod.io")) return runpodTaklit(url, init, kayit.runpod, { pods, bakiye, hata: { surdur: [409, "no gpu"], ...(stopHata ? { durdur: [404, "pod not found"] } : {}), ...runpodHata }, gql: eskiYol });
    if (url.includes("groq.com")) {
      kayit.groq.push(istekBak(govde));
      const c = groq?.(govde);
      return j({ choices: [{ message: { content: c === undefined ? "bozuk{" : JSON.stringify(c) } }] });
    }
    if (url.includes("oauth2.googleapis")) return j({ access_token: "tok" });
    if (url.includes("googleapis.com/youtube")) {
      kayit.yt.push({ url, metod: init.method || "GET", govde });
      if (url.includes("commentThreads")) return j({ id: "yorum1" });
      if (init.method === "PUT") return j({ id: "vid", status: govde.status, snippet: govde.snippet });
      return j({ items: [{ id: "vid", status: { privacyStatus: "private", embeddable: true, license: "youtube", publicStatsViewable: true }, snippet: { title: "B", description: ytAciklama, categoryId: "24", tags: ["x", "y"] } }] });
    }
    throw new Error("beklenmeyen istek: " + url);
  };
  const gonder = async (update) => {
    let is;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(update) }), env, { waitUntil: (p) => (is = p) });
    await is;
  };
  return {
    env, store, kayit, gonder,
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yaz: (text) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 } } }),
    api: async (yol, body) => (await worker.fetch(new Request("https://w" + yol, { method: body ? "POST" : "GET", headers: { "x-mert-key": "K" }, body: body && JSON.stringify(body) }), env, {})).json(),
    kuyruk: () => JSON.parse(store.get("uret_kuyruk") || "[]").filter((k) => !JSON.parse(store.get("uret_biten") || "[]").includes(k.id)),
    son: () => kayit.tg.filter((m) => m.text).at(-1),
    acti: () => kayit.runpod.some(podAcan),
  };
}
const acikPod = { id: "canli9", name: "mert-engine-a40-auto", desiredStatus: "RUNNING" };
const COKTAN_ACIK = { "pod_ilk:canli9": String(Date.now() - 40 * 60000), "pod_nabiz:canli9": String(Date.now()) };
const editor = (g) => g.messages[0].content.includes("continuity");
const fikirIstegi = (g) => g.messages[1].content.includes('"fikirler"');
const dugmeler = (m) => m.reply_markup.inline_keyboard.flat();

test("Short/Video seçimi pod kapalıyken de sihirbazın ilk ekranında görünür", async () => {
  const b = kur();
  await b.dokun("/uret_sihirbaz");
  const veri = dugmeler(b.son()).map((d) => d.callback_data);
  assert.ok(veri.includes("/uret_yayin short gercek") && veri.includes("/uret_yayin video gercek"));
});

for (const [secim, sure, bicim] of [["video", 15, "16:9"], ["short", 30, "9:16"]]) {
  test(`${secim} seçimi prompt'a ve kuyruğa taşınır, ${sure} sn için her parçaya bir sahne düşer`, async () => {
    const n = sure / 5;
    const b = kur({ kv: { "wiz:k1": JSON.stringify({ tarz: "Anime", fikir: "Işık saçan kapı" }) }, groq: () => paket(n) });
    await b.dokun(`/uret_yayin ${secim}`);
    await b.dokun(`/uret_sure ${sure}`);
    await b.dokun("/uret_sec k1");
    const [is] = (await b.api("/kuyruk_api")).queue;
    assert.equal(is.yayin_turu, secim);
    assert.equal(is.sure, sure);
    assert.equal(is.sahne_promptlari.length, n);
    assert.equal(is.seslendirmeler.length, n);
    assert.equal(is.baslik, "Ormandaki Kapı Neden Işık Saçıyor?");
    assert.ok(!is.aciklama.includes("#"));
    const istek = b.kayit.groq[0].messages[1].content;
    assert.ok(istek.includes(bicim) && !istek.includes(bicim === "16:9" ? "9:16" : "16:9"));
  });
}

test("ilginç bilgi istenince cevabı bilinen bir soru, yaşanmış olay istenince doğrulanmış bir olay seçilir; anlatılan yeniden seçilmez (80. paket)", async () => {
  const b = kur({ groq: () => paket(3) });
  await b.dokun("/uret kediler hakkında ilginç bilgiler");
  const [is] = b.kuyruk();
  assert.match(is.konu, /^Kedi(?:ler)? neden /);
  assert.match(b.son().text, /Cevabı kesin bilinen bir konu seçtim/);
  await b.dokun(`/uret_yenile ${is.id}`);
  assert.equal(b.kuyruk()[0].konu, is.konu);
  for (let i = 0; i < 4; i++) await b.dokun("/uret kediler hakkında ilginç bilgiler");
  const konular = b.kuyruk().map((x) => x.konu);
  assert.equal(new Set(konular).size, 5, konular.join(" / "));
  await b.dokun("/uret gerçek bir kahramanlık hikayesi");
  const olay = b.kuyruk().at(-1);
  assert.ok(gercekOlay(olay.konu), olay.konu);
  await b.dokun("/uret bilinmeyen gezegen");
  assert.equal(b.kuyruk().at(-1).konu.toLocaleLowerCase("tr"), "bilinmeyen gezegen");
});

test("/uret <konu> sihirbaz ayarlarını ve tam paketi kullanır", async () => {
  const b = kur({ kv: { wiz_yayin: "video", wiz_sure: "10" }, groq: () => paket(2) });
  await b.dokun("/uret kayıp yıldız");
  const [is] = b.kuyruk();
  assert.deepEqual([is.yayin_turu, is.sure, is.sahne_promptlari.length, is.konu], ["video", 10, 2, "kayıp yıldız"]);
});

test("yarım AI paketi kuyruğa girmez, tekrar dene sunulur", async () => {
  const b = kur({ groq: () => ({ ...paket(3), aciklama: "" }) });
  await b.dokun("/uret kayıp yıldız");
  assert.equal(b.kuyruk().length, 0);
  assert.match(dugmeler(b.son())[0].callback_data, /^\/uret_sec /);
});

test("yayın modu ayarlanmamışsa panel ve daemon aynı şeyi görür: manuel", async () => {
  const b = kur();
  assert.equal((await b.api("/kuyruk_api")).yt_upload_mode, "manuel");
  await b.dokun("/yayin_mod");
  assert.match(b.son().text, /MANUEL/);
  await b.dokun("/yayin_mod auto");
  assert.equal((await b.api("/kuyruk_api")).yt_upload_mode, "auto");
});

test("bitti bildirimi işi düşürür; onayla yayınla herkese açar ve ilk yorumu atar", async () => {
  const b = kur({ kv: { uret_kuyruk: JSON.stringify([{ id: "a" }, { id: "b" }]) } });
  await b.api("/kuyruk_api/done", { id: "a", message: "hazır", yayin: { videoId: "vid", yorum: "Selam", baslik: "B" } });
  assert.deepEqual(b.kuyruk().map((k) => k.id), ["b"]);
  assert.ok(dugmeler(b.son()).some((d) => d.callback_data === "/yayinla vid"));
  await b.dokun("/yayinla vid");
  const put = b.kayit.yt.find((y) => y.metod === "PUT").govde;
  assert.deepEqual([put.status.privacyStatus, put.status.embeddable, put.status.publicStatsViewable], ["public", true, true]);
  assert.equal(b.kayit.yt.at(-1).govde.snippet.topLevelComment.snippet.textOriginal, "Selam");
});

test("gerçekçi yapay zekâ videosu yayına alınırken YouTube beyanı korunur", async () => {
  for (const [ytAciklama, beyan] of [["A\n\nBu video yapay zekâ ile üretildi.\n\n#shorts", true], ["A\n\nBu animasyon yapay zekâ ile üretildi.", undefined], ["Tatil videom", undefined]]) {
    const b = kur({ ytAciklama });
    await b.dokun("/yayinla vid");
    assert.equal(b.kayit.yt.find((y) => y.metod === "PUT").govde.status.containsSyntheticMedia, beyan);
  }
});

test("Yayınla düğmesine çift dokunuş ilk yorumu iki kez atmaz", async () => {
  const b = kur({ kv: { "yt_onay:vid": JSON.stringify({ yorum: "Selam", baslik: "B" }) } });
  const anlik = globalThis.fetch;
  globalThis.fetch = async (...x) => (await new Promise((r) => setTimeout(r, 20)), anlik(...x)); // gerçek istek anında bitmez
  await Promise.all([b.dokun("/yayinla vid"), b.dokun("/yayinla vid")]);
  assert.equal(b.kayit.yt.filter((y) => y.url.includes("commentThreads")).length, 1);
});

test("arama yanıtına modelin düşünme metni karışmaz", async () => {
  const b = kur();
  const asil = globalThis.fetch;
  const istek = [];
  globalThis.fetch = async (url, init) => {
    if (String(url).includes("duckduckgo")) return new Response('<a class="result__snippet" href="x">Bugün güneşli</a>');
    if (!String(url).includes("groq.com")) return asil(url, init);
    const g = JSON.parse(init.body);
    istek.push(g);
    return Response.json({ choices: [{ message: { content: g.model.startsWith("qwen/") ? `${g.reasoning_effort === "none" ? "" : "<think>Kısa yazayım.</think>"}Teşekkürler Ali!` : "" } }] });
  };
  await b.yaz("/ara bugün hava nasıl");
  assert.deepEqual(istek.map((g) => g.reasoning_effort), ["low", "none"]);
  assert.equal(b.son().text, "Teşekkürler Ali!");
});

test("ilerleme tek mesajı günceller, sessiz bildirim mesaj atmaz", async () => {
  const b = kur();
  await b.api("/kuyruk_api/done", { ilerleme: { is_id: "a", baslik: "B", asama: "1/2" } });
  await b.api("/kuyruk_api/done", { ilerleme: { is_id: "a", baslik: "B", asama: "2/2" } });
  assert.deepEqual(b.kayit.tg.map((m) => m.metod), ["sendMessage", "editMessageText"]);
  await b.api("/kuyruk_api/done", { id: "a", sessiz: true });
  assert.equal(b.kayit.tg.length, 2);
});

test("açık pod varken ikinci pod açılmaz", async () => {
  const b = kur({ pods: [acikPod], kv: { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) } });
  await b.dokun("/ac");
  await b.dokun("/uret_baslat");
  await b.dokun("/otofabrika ac 3");
  assert.equal(b.acti(), false);
});

test("deneme podu açıkken üretim başladı denmez; ikinci pod yalnız kendi düğmesiyle açılır", async () => {
  const deneme = { id: "deneme1", name: "kalite-kiyas", desiredStatus: "RUNNING" };
  const kv = { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]), uretim_durum: JSON.stringify({ id: "a", baslik: "B", asama: "2/7", ts: Date.now() }) };
  const b = kur({ pods: [deneme], kv });
  await b.dokun("/panel");
  assert.ok(!b.son().text.includes("Şu an üretiliyor") && dugmeler(b.son()).some((d) => d.callback_data === "/uret_baslat"));
  await b.dokun("/uret_baslat");
  assert.match(b.son().text, /^⚠️ Üretim başlamadı.*kalite-kiyas/);
  assert.equal(dugmeler(b.son()).at(-1).callback_data, "/uret_baslat ikinci");
  await b.dokun("/otofabrika ac 3");
  assert.match(b.son().text, /pod kapalı, 3 video bekliyor/);
  assert.ok(dugmeler(b.son()).some((d) => d.callback_data === "/otofabrika ac 3 ikinci"));
  await b.dokun("/video_durum");
  assert.ok(b.son().text.includes("üretmiyor") && !b.son().text.includes("Üretilen:"));
  assert.equal(b.acti(), false);
  await b.dokun("/uret_baslat ikinci");
  assert.equal(b.acti(), true);
  assert.match(b.son().text, /^🟢 Yeni A40 pod açıldı/);
  const f = kur({ pods: [deneme], kv });
  await f.dokun("/otofabrika ac 3 ikinci");
  assert.equal(f.acti(), true);
});

test("Mert'in başka projesinin 7/24 açık podu üretimi durdurmaz, alarm verdirmez, botla kapanmaz", async () => {
  const proje = { id: "tzw500ubvjflyj", name: "experimental_jade_smelt", desiredStatus: "RUNNING", costPerHr: 0.06 };
  const is = { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) };
  const uret = kur({ pods: [proje], kv: is });
  await uret.dokun("/uret_baslat"); // 15:00 denemesi de bu yoldan açılır
  assert.match(uret.son().text, /^🟢 Yeni A40 pod açıldı/);

  const b = kur({ pods: [proje], kv: { "pod_ilk:tzw500ubvjflyj": String(Date.now() - 9 * 3600000) } });
  await worker.scheduled({}, b.env);
  await worker.scheduled({}, b.env);
  assert.ok(!b.kayit.tg.some((m) => /AÇIK POD ALARMI|experimental_jade_smelt/.test(m.text || "")));
  for (const komut of ["/hepsinikapat", "/kapat"]) {
    await b.dokun(komut);
    assert.match(b.son().text, /Zaten çalışan pod yok/, komut);
  }
  await b.dokun("/podlar");
  assert.match(b.son().text, /0\/0 açık[\s\S]*experimental_jade_smelt[\s\S]*Başka projenin podu/);
  assert.ok(!dugmeler(b.son()).some((d) => d.callback_data?.includes(proje.id)));
  await b.dokun("/sil_liste");
  assert.ok(!dugmeler(b.son()).some((d) => d.callback_data?.includes(proje.id)));
  await b.dokun("/panel");
  assert.match(b.son().text, /Pod: ⚪ kapalı/);
  await b.dokun("/video_durum");
  assert.match(b.son().text, /KAPALI/);
  await b.dokun(`/kapat ${proje.id}`); // sohbette kalmış eski düğme
  assert.match(b.son().text, /başka projenin podu[\s\S]*Yine de kapatayım mı/);
  const durduran = () => b.kayit.runpod.filter((g) => /action|stop|terminate/i.test(`${g.islem} ${g.yol || ""} ${g.query || ""}`));
  assert.deepEqual(durduran(), []);
  await b.dokun(`/kapat ${proje.id} evet`); // yalnız Mert açıkça onaylarsa
  assert.equal(durduran().length > 0, true);
});

test("başka adla açılan üretim podu nabzından tanınır, yanında ikinci pod açılmaz", async () => {
  const b = kur({ pods: [{ id: "elle1", name: "reymantis", desiredStatus: "RUNNING" }], kv: { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]), "pod_nabiz:elle1": String(Date.now() - 60000) } });
  await b.dokun("/uret_baslat ikinci");
  assert.ok(b.son().text.includes("Pod zaten açık") && !b.acti());
});

test("Yeni Pod ekranı da üretim podu açıkken ikincisini açmaz", async () => {
  const b = kur({ pods: [acikPod] });
  for (const komut of ["/onay_pod NVIDIA A40", "/olustur_pod NVIDIA A40"]) {
    await b.dokun(komut);
    assert.match(b.son().text, /Yeni pod açılmadı: mert-engine-a40-auto/);
    assert.ok(!dugmeler(b.son()).some((d) => d.callback_data?.startsWith("/olustur_pod")));
  }
  assert.equal(b.acti(), false);
  const kapali = kur({ pods: [{ ...acikPod, desiredStatus: "EXITED" }, { id: "deneme1", name: "kalite-kiyas", desiredStatus: "RUNNING" }] });
  await kapali.dokun("/onay_pod NVIDIA A40");
  await kapali.dokun(dugmeler(kapali.son())[0].callback_data);
  assert.equal(kapali.acti(), true);
});

test("duran podu kendi düğmesiyle açmak ikinci üretim podunu açmaz", async () => {
  const eski = { id: "eski1", name: "mert-engine-a40", desiredStatus: "EXITED" };
  const deneme = { id: "deneme1", name: "kalite-kiyas", desiredStatus: "EXITED" };
  const b = kur({ pods: [acikPod, eski, deneme], runpodHata: { surdur: null } });
  await b.dokun("/ac eski1");
  assert.match(b.son().text, /Pod açılmadı: mert-engine-a40-auto/);
  await b.dokun("/ac eski1 evet");
  await b.dokun("/ac deneme1");
  assert.ok(dugmeler(b.son()).some((d) => d.callback_data === "/ac deneme1 evet"));
  assert.equal(b.acti(), false);
  await b.dokun("/ac deneme1 evet");
  assert.deepEqual(b.kayit.runpod.filter(podAcan).map((g) => g.id), ["deneme1"]);
  const tek = kur({ pods: [eski], runpodHata: { surdur: null } });
  await tek.dokun("/ac eski1");
  assert.deepEqual(tek.kayit.runpod.filter(podAcan).map((g) => g.id), ["eski1"]);
});

test("açılamayan pod: yanıt kaybolduysa ya da deneme poduysa yerine yeni pod açılmaz", async () => {
  const eski = { id: "eski1", name: "mert-engine-a40", desiredStatus: "EXITED" };
  const yeniAcilan = (b) => b.kayit.runpod.filter((g) => g.islem === "ac").length;
  const kayip = kur({ pods: [eski], runpodHata: { surdur: [502, "bad gateway"] }, eskiYol: () => ({}) });
  await kayip.dokun("/ac eski1");
  assert.match(kayip.son().text, /RunPod yanıt vermedi/);
  assert.equal(yeniAcilan(kayip), 0);
  const deneme = kur({ pods: [{ ...eski, id: "deneme1", name: "kalite-kiyas" }] });
  await deneme.dokun("/ac deneme1");
  assert.match(deneme.son().text, /açılamadı/);
  assert.equal(yeniAcilan(deneme), 0);
  const ret = kur({ pods: [eski] });
  await ret.dokun("/ac eski1");
  assert.equal(yeniAcilan(ret), 1);
});

test("aşama bir saat değişmese de pod haber veriyorsa üretim sürüyor sayılır", async () => {
  const kv = () => ({ uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]), uretim_durum: JSON.stringify({ id: "a", baslik: "B", asama: "1/2 60 fps", ts: Date.now() - 60 * 60000 }) });
  const b = kur({ pods: [acikPod], kv: kv() });
  await b.api("/kuyruk_api/done", { nabiz: "canli9" });
  await worker.scheduled({}, b.env);
  assert.ok(!b.kayit.tg.some((m) => /ALARM/.test(m.text || "")));
  await b.dokun("/panel");
  assert.match(b.son().text, /Şu an üretiliyor/);
  await b.dokun("/uret_sil a");
  assert.match(b.son().text, /silinemez/);
  await b.dokun("/kapat canli9");
  assert.match(b.son().text, /yarıda kalır/);
  assert.ok(!b.kayit.runpod.some((g) => g.islem === "durdur"));
  const sessiz = kur({ pods: [acikPod], kv: { ...kv(), uretim_nabiz: String(Date.now() - 50 * 60000), ...COKTAN_ACIK } });
  await worker.scheduled({}, sessiz.env);
  assert.ok(sessiz.kayit.tg.some((m) => /ALARM/.test(m.text || "")));
});

test("yüklemesi yarım kalan hazır video kuyruktaki üretimleri beklemez", async () => {
  const b = kur({ kv: { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]), "yt_tekrar:z": JSON.stringify({ id: "z", konu: "y", baslik: "Hazır", hazir_video: "/v.mp4" }) } });
  await b.dokun("/yukle_tekrar z");
  assert.deepEqual(b.kuyruk().map((k) => k.asil_id || k.id), ["z", "a"]);
  assert.match(b.son().text, /Sıradaki: Hazır/);
});

test("kopan bağlantı kod hatası olarak görünmez", async () => {
  const b = kur();
  const asil = globalThis.fetch;
  for (const bozuk of [() => { throw new TypeError("fetch failed"); }, () => new Response("bad gateway", { status: 502 })]) {
    globalThis.fetch = async (url, init) => (/runpod|youtube/.test(String(url)) ? bozuk() : asil(url, init));
    for (const komut of ["/depolama", "/uret_baslat x", "/yt vid", "/yayinla vid"]) {
      await b.dokun(komut);
      assert.doesNotMatch(b.son().text, /fetch failed|Unexpected|JSON/, komut);
    }
  }
});

test("deneme podunu kapatmak süren üretimi yarıda kaldı saymaz", async () => {
  const pods = [{ id: "deneme1", name: "kalite-kiyas", desiredStatus: "RUNNING" }, acikPod];
  const kv = { uretim_durum: JSON.stringify({ id: "a", baslik: "B", ts: Date.now() }) };
  const b = kur({ pods, kv });
  await b.dokun("/kapat deneme1");
  assert.ok(b.kayit.runpod.some((g) => g.islem === "durdur") && b.store.has("uretim_durum"));
  const c = kur({ pods, kv });
  await c.dokun("/kapat canli9");
  assert.ok(c.son().text.includes("yarıda kalır") && !c.kayit.runpod.some((g) => g.islem === "durdur"));
});

test("Podu Aç ve Üret: kuyruk boşsa pod açmaz, iş varsa açar", async () => {
  const bos = kur();
  await bos.dokun("/uret_baslat");
  assert.equal(bos.acti(), false);
  const dolu = kur({ kv: { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) } });
  await dolu.dokun("/uret_baslat");
  assert.equal(dolu.acti(), true);
});

test("/kapat ve video ekranı gerçekten açık olan podu hedefler", async () => {
  const b = kur({ pods: [acikPod] });
  await b.dokun("/kapat");
  assert.equal(b.kayit.runpod.find((g) => g.islem === "durdur").id, "canli9");
  await b.dokun("/video_durum");
  assert.ok(dugmeler(b.son()).some((d) => d.callback_data === "/kapat canli9"));
});

test("durdurulamayan pod 'durduruldu' diye raporlanmaz", async () => {
  const b = kur({ pods: [acikPod], stopHata: true });
  await b.dokun("/kapat canli9");
  assert.match(b.son().text, /DURDURULAMADI/);
  await b.dokun("/hepsinikapat");
  assert.match(b.son().text, /DURDURULAMADI/);
});

test("pod sözü geçse de pod komutu olmayan cümle pod açmaz veya kapatmaz", async () => {
  const ulasilamaz = () => { throw new Error("asistan yok"); };
  const degisti = (b) => b.kayit.runpod.some(degistiren) || b.acti();
  for (const soz of ["bütün işleri bitir", "hepsini bitir", "bütün sesleri kapat", "tüm yazıları kes", "kuyruktaki bütün videoları bitir", "makineyi durdur diye bağıran işçi videosu yap"]) {
    for (const groq of [() => ({ action: "sohbet" }), ulasilamaz]) {
      const b = kur({ pods: [acikPod], groq });
      await b.yaz(soz);
      assert.ok(!degisti(b), soz);
    }
  }
  for (const soz of ["gpu on dakika çalışsın", "bana güzel bir konu bul"]) {
    const b = kur({ pods: [], groq: ulasilamaz });
    await b.yaz(soz);
    assert.ok(!degisti(b), soz);
  }
  for (const soz of ["hepsini kapat", "bütün podları durdur", "vds kapat", "podları kapat", "podu kapatır mısın hemen lütfen"]) {
    const b = kur({ pods: [acikPod], groq: ulasilamaz });
    await b.yaz(soz);
    assert.ok(b.kayit.runpod.some((g) => g.islem === "durdur"), soz);
  }
});

test("pod hakkında soru sormak pod açmaz veya kapatmaz", async () => {
  for (const soru of ["pod açık mı", "pod kapalı mı", "pod neden kapandı"]) {
    const b = kur({ pods: [acikPod], groq: () => ({ action: "podlar" }) });
    await b.yaz(soru);
    assert.ok(!b.kayit.runpod.some(degistiren), soru);
  }
  const b = kur({ pods: [acikPod] });
  await b.yaz("podu kapat");
  assert.ok(b.kayit.runpod.some((g) => g.islem === "durdur"));
});

test("videoya dair dilek bakiye veya depo ekranını açmaz, asistana gider; gerçek bakiye sorusu ekranı açar", async () => {
  const sor = async (metin) => {
    const b = kur({ groq: () => ({ reply: "Tamam" }) });
    await b.yaz(metin);
    return b.kayit.groq.length === 0;
  };
  for (const x of ["para bulsun sonda", "sonunda para olmasın", "hesap versin"]) assert.equal(await sor(x), false, x);
  for (const x of ["bakiye göster", "kaç dolar kaldı"]) assert.equal(await sor(x), true, x);
});

test("Oto-Fabrika yalnız izin verilen adet kadar iş üretir", async () => {
  const b = kur({ pods: [acikPod], groq: (g) => (g.messages[1].content.includes('"adaylar"') ? { adaylar: [{ fikir: "Paslı saat kulesinin bekçisi bir gece bütün şehrin zamanını durduruyor", tarz: "tarih" }] } : paket(3)) });
  await b.dokun("/otofabrika ac 1");
  const [is] = (await b.api("/kuyruk_api")).queue;
  assert.match(is.konu, /^Paslı saat kulesinin bekçisi/);
  await b.api("/kuyruk_api/done", { id: is.id, sessiz: true });
  assert.equal((await b.api("/kuyruk_api")).queue.length, 0);
});

test("Oto-Fabrika düşük bakiyede ve eski 'on' kaydında iş üretmez", async () => {
  const dusuk = kur({ bakiye: 1, kv: { otofabrika_mode: "on", otofabrika_kalan: "3" }, groq: () => paket(3) });
  assert.equal((await dusuk.api("/kuyruk_api")).queue.length, 0);
  assert.match(dusuk.son().text, /bakiye/);
  const eski = kur({ kv: { otofabrika_mode: "on" }, groq: () => paket(3) });
  await eski.api("/kuyruk_api");
  assert.equal(eski.kayit.groq.length, 0);
});

test("kuyruğu temizlemek onay ister", async () => {
  const b = kur({ kv: { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) } });
  await b.yaz("🗑 Kuyruğu Temizle");
  assert.equal(b.kuyruk().length, 1);
  await b.dokun("/uret_temizle evet");
  assert.equal(b.kuyruk().length, 0);
});

test("çeviri videonun etiketlerini silmez ve 8 dili birleştirir", async () => {
  const b = kur({ groq: (g) => Object.fromEntries(g.messages[1].content.match(/Diller: (.*)/)[1].split(", ").map((d) => [d, { title: "T " + d, description: "x" }])) });
  await b.dokun("/ceviri vid");
  const put = b.kayit.yt.find((y) => y.metod === "PUT").govde;
  assert.deepEqual(put.snippet.tags, ["x", "y"]);
  assert.equal(Object.keys(put.localizations).length, 8);
});

test("içeriği değişmeyen ekran yeni mesaj olarak tekrar atılmaz", async () => {
  const b = kur({ tgEdit: { ok: false, description: "Bad Request: message is not modified" } });
  await b.dokun("/uret_liste");
  assert.ok(!b.kayit.tg.some((m) => m.metod === "sendMessage"));
});

test("üretim sürerken açık pod alarmı susar, pod boştaysa çalar", async () => {
  const mesgul = kur({ pods: [acikPod], kv: { uretim_durum: JSON.stringify({ id: "a", ts: Date.now() }) } });
  await worker.scheduled({}, mesgul.env);
  assert.ok(!mesgul.kayit.tg.some((m) => m.text));
  const kuyruk = { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) };
  const bosta = kur({ pods: [acikPod], kv: { ...COKTAN_ACIK, ...kuyruk } });
  await worker.scheduled({}, bosta.env);
  assert.match(bosta.son().text, /ALARM/);
  const yeniAcilan = kur({ pods: [acikPod], kv: kuyruk });
  await worker.scheduled({}, yeniAcilan.env);
  assert.ok(!yeniAcilan.kayit.tg.some((m) => /ALARM/.test(m.text || "")), "modellerini yükleyen pod unutulmuş sayılmaz");
  const elle = kur({ pods: [{ ...acikPod, name: "kalite-kiyas" }] });
  await worker.scheduled({}, elle.env);
  assert.match(elle.son().text, /ALARM/);
});

test("anahtarsız kuyruk API'si ve yabancı kullanıcı reddedilir", async () => {
  const b = kur();
  assert.equal((await worker.fetch(new Request("https://w/kuyruk_api"), b.env, {})).status, 401);
  await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ message: { text: "/hepsinikapat", from: { id: 1 }, chat: { id: 1 } } }) }), b.env, {});
  assert.equal(b.kayit.runpod.length, 0);
});

test("nabzı kesilen üretim podu durdurulur; yaşayan ve elle açılan podlara dokunulmaz", async () => {
  const eski = String(Date.now() - 30 * 60000);
  const pod = (id, name) => ({ id, name, desiredStatus: "RUNNING" });
  const b = kur({
    pods: [pod("olu", "mert-engine-a40-auto"), pod("canli", "mert-engine-a40-auto"), pod("elle", "deneme"), pod("yeni", "mert-engine-auto")],
    kv: { "pod_ilk:olu": eski, "pod_ilk:canli": eski, "pod_ilk:elle": eski },
  });
  await b.api("/kuyruk_api/done", { nabiz: "canli" });
  await worker.scheduled({}, b.env);
  assert.deepEqual(b.kayit.runpod.filter((g) => g.islem === "durdur").map((g) => g.id), ["olu"]);
});

test("kapanış anında kuyruğa düşen iş için pod açma butonu gelir", async () => {
  const b = kur({ kv: { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) } });
  await b.api("/kuyruk_api/done", { kapaniyor: true, message: "kapanıyor" });
  assert.equal(dugmeler(b.son())[0].callback_data, "/uret_baslat");
});

test("başarısız YouTube yüklemesi yeniden üretmeden kuyruğa döner", async () => {
  const b = kur({ pods: [acikPod] });
  await b.api("/kuyruk_api/done", { id: "a", message: "yüklenemedi", tekrar: { id: "a", konu: "x", hazir_video: "/workspace/o.mp4" } });
  await b.dokun(dugmeler(b.son())[0].callback_data);
  assert.equal(b.kuyruk()[0].hazir_video, "/workspace/o.mp4");
  assert.notEqual(b.kuyruk()[0].id, "a");
});

test("her sahne prompt'u uzun, aynı kahraman ve aynı görsel stille yazılır", async () => {
  const b = kur({ kv: { "wiz:k1": JSON.stringify({ tarz: "anime", fikir: "Işık saçan kapı" }) }, groq: () => paket(3) });
  await b.dokun("/uret_sec k1");
  const [is] = b.kuyruk();
  for (const p of is.sahne_promptlari) {
    assert.ok(p.startsWith("A small round brushed-copper robot") && p.includes("anime film look"));
    assert.ok(p.split(/\s+/).length >= 80);
  }
  await b.dokun(`/uret_prompt ${is.id}`);
  assert.equal(b.kayit.tg.filter((m) => m.text?.startsWith("🎞 Sahne")).length, 3);
});

test("kısa prompt gelirse sıradaki model denenir, hiçbiri uzun yazmazsa kullanıcı uyarılır", async () => {
  const kisa = { ...paket(3), karakter: "robot" };
  kisa.sahneler = kisa.sahneler.map((x, i) => ({ ...x, prompt: `Robot number ${i} walks in the quiet forest at night` }));
  let n = 0;
  const iyi = kur({ groq: () => (n++ ? paket(3) : kisa) });
  await iyi.dokun("/uret kapı");
  assert.equal(iyi.kayit.groq.filter((g) => !editor(g)).length, 2);
  assert.ok(!iyi.son().text.includes("kısa prompt"));
  const kotu = kur({ groq: () => kisa });
  await kotu.dokun("/uret kapı");
  assert.match(kotu.son().text, /kısa prompt/);
});

test("boş ayrıntıyla doldurulmuş sahne yeniden yazdırılır, düzelmezse listesi kesilir; birkaç gerçek ayrıntı kalır", async () => {
  // 3fx2t8g5 (25 Aralık): kelime sayısını doldurmak için aynı taşın ayrıntıları on iki kez sıralandı, "genişliyor" ile "kapanıyor" yan yana.
  const liste = ["edge catching the rain", "crack widening", "weight shifting", "face trembling", "shadow stretching", "crack sealing", "surface slick"];
  const bas = "He throws his shoulder against the cracked stone and shoves it along the wet bridge until it grinds into the gap";
  const dolu = (ek, bag = "the stone’s") => {
    const p = paket(3);
    p.sahneler[1].prompt = `${bas}, ${ek.map((x) => `${bag} ${x}`).join(", ")}. ${p.sahneler[1].prompt}`;
    return p;
  };
  const uyari = /aynı eşyanın ayrıntılarını/;
  for (const bag of ["the stone’s", "the stone's", "the old stone's"]) {
    const b = kur({ groq: () => dolu(liste, bag) });
    await b.dokun("/uret kapı");
    assert.match(b.son().text, uyari, bag);
    const sahne = b.kuyruk()[0].sahne_promptlari[1];
    assert.ok(sahne.includes(`${bas}, ${bag} edge catching the rain, ${bag} crack widening. `), sahne);
    assert.equal(sahne.split(bag).length - 1, 2);
  }
  let n = 0;
  const duzelen = kur({ groq: () => (n++ ? paket(3) : dolu(liste)) });
  await duzelen.dokun("/uret kapı");
  assert.doesNotMatch(duzelen.son().text, uyari);
  const az = kur({ groq: () => dolu(liste.slice(0, 3)) });
  await az.dokun("/uret kapı");
  assert.doesNotMatch(az.son().text, uyari);
  assert.match(az.kuyruk()[0].sahne_promptlari[1], /the stone’s weight shifting\./);
});

test("anlatıcı hikâyeden çıkıp izleyiciden söz etmez; gösteri konusunda izleyici hikâyenin kişisidir", async () => {
  const uyari = /izleyiciden söz eden/;
  const soz = (metin) => (p) => { p.sahneler[1].seslendirme = metin; };
  assert.match((await uret(soz("Rüzgâr kapıyı itiyor, izleyici tehlikenin farkına hiç varmıyor!"))).son, uyari);
  assert.doesNotMatch((await uret(soz("Rüzgâr kapıyı itiyor, küçük çoban tehlikeyi hiç fark etmiyor!"))).son, uyari);
  assert.doesNotMatch((await uret(soz("Son izleyici de salondan çıkınca eski kapı kendiliğinden kapandı!"), "tiyatronun eski kapısı")).son, uyari);
});

test("ağır kusurla kuyruğa giren senaryo, pod almadan hemen önce bir kez yeniden yazılır", async () => {
  // Kısa sahneler ve eksik olay örgüsü: iki ağır kusur.
  const zayif = () => {
    const p = { ...paket(3), kurgu: { amac: "", engel: "", donus: "", final: "" } };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, prompt: `It walks slowly through a foggy pine forest number ${i + 1}, wet leaves under its feet.` }));
    return p;
  };
  const hazirla = async (sonra, kv = {}) => {
    let yanit = zayif;
    const b = kur({ kv, groq: () => yanit() });
    await b.dokun("/uret kapı");
    const [eski] = b.kuyruk();
    assert.ok(eski.kusurlar.length >= 2, eski.kusurlar.join());
    yanit = sonra;
    b.kayit.groq.length = b.kayit.tg.length = 0;
    return { b, eski };
  };
  const { b, eski } = await hazirla(() => paket(3));
  const [is] = (await b.api("/kuyruk_api")).queue;
  assert.deepEqual([is.id, is.konu, is.kusurlar], [eski.id, eski.konu, []]);
  assert.notDeepEqual(is.sahne_promptlari, eski.sahne_promptlari);
  assert.deepEqual(b.kuyruk(), [eski]); // kuyruğu pod yazmaz, yenisi okunurken yerine konur
  assert.match(b.son().text, /üretimden hemen önce yeniden yazdım/);
  const sayi = b.kayit.groq.length;
  assert.deepEqual((await b.api("/kuyruk_api")).queue, [is]);
  assert.equal(b.kayit.groq.length, sayi);

  // Yenisi de kusurluysa ya da yapay zekâ yanıt vermezse eskisi üretilir; pod her soruşunda yeniden yazılmaz.
  for (const yanit of [zayif, () => undefined]) {
    const k = await hazirla(yanit);
    assert.deepEqual((await k.b.api("/kuyruk_api")).queue, [k.eski]);
    assert.equal(k.b.kayit.tg.length, 0);
    const n = k.b.kayit.groq.length;
    assert.ok(n > 0);
    await k.b.api("/kuyruk_api");
    assert.equal(k.b.kayit.groq.length, n);
  }
  // Üretilen, elle düzenlenen, aynen tekrarı istenen ve yalnız yüklenecek iş olduğu gibi kalır.
  for (const [ad, degis] of [
    ["üretiliyor", (x, is) => x.store.set("uretim_durum", JSON.stringify({ id: is.id, ts: Date.now() }))],
    ["elle", (x, is) => x.store.set("uret_kuyruk", JSON.stringify([{ ...is, elle: true }]))],
    ["yüklenecek", (x, is) => x.store.set("uret_kuyruk", JSON.stringify([{ ...is, asil_id: "eski1" }]))],
    ["tek kusur", (x, is) => x.store.set("uret_kuyruk", JSON.stringify([{ ...is, kusurlar: is.kusurlar.slice(0, 1) }]))],
  ]) {
    const k = await hazirla(() => paket(3));
    degis(k.b, k.eski);
    assert.deepEqual((await k.b.api("/kuyruk_api")).queue[0].sahne_promptlari, k.eski.sahne_promptlari, ad);
    assert.equal(k.b.kayit.groq.length, 0, ad);
  }
  // Podun bölgesi kuyruğu 60 sn önbellekten okur: yazım sürerken Mert'in eklediği iş silinmez, sildiği geri gelmez, değiştirdiği başlık kalır.
  for (const [degis, eskisiKalir] of [
    [(is) => [is, { ...is, id: "yeni1", baslik: "Sonradan Eklenen" }], false],
    [() => [], false],
    [(is) => [{ ...is, baslik: "Mert'in Başlığı", elle: true }], true],
  ]) {
    const k = await hazirla(() => { k.b.store.set("uret_kuyruk", JSON.stringify(degis(k.eski))); return paket(3); });
    const { get, put } = k.b.env.CHAT_MEMORY;
    const bellek = new Map();
    k.b.env.CHAT_MEMORY.get = async (a, o) => (bellek.has(a) || bellek.set(a, await get(a)), (o?.type || o) === "json" ? JSON.parse(bellek.get(a)) : bellek.get(a));
    k.b.env.CHAT_MEMORY.put = async (a, v) => (bellek.set(a, v), put(a, v));
    await k.b.api("/kuyruk_api");
    Object.assign(k.b.env.CHAT_MEMORY, { get, put });
    assert.ok(k.b.kayit.groq.length);
    assert.deepEqual(k.b.kuyruk(), degis(k.eski));
    const { queue } = await k.b.api("/kuyruk_api");
    assert.deepEqual(queue.map((x) => x.baslik).slice(1), degis(k.eski).map((x) => x.baslik).slice(1));
    assert.equal(Boolean(queue[0]?.kusurlar.length), eskisiKalir);
  }
  // Yazılırken Mert işi sildiyse geri gelmez.
  const s = await hazirla(() => { s.b.store.set("uret_kuyruk", "[]"); return paket(3); });
  assert.deepEqual((await s.b.api("/kuyruk_api")).queue, []);
  assert.deepEqual(s.b.kuyruk(), []);
});

test("Türkçe sızmış prompt kuyruğa girmez", async () => {
  const p = paket(3);
  p.sahneler[1].prompt += " yağmur altında ışık";
  const b = kur({ groq: () => p });
  await b.dokun("/uret kapı");
  assert.equal(b.kuyruk().length, 0);
});

test("AI yokken bile konular tekrar etmez: 20 sayfa, 100 farklı konu", async () => {
  const b = kur();
  const hepsi = new Set();
  for (let i = 0; i < 20; i++) {
    await b.dokun("/uret_tarz sinematik");
    const liste = JSON.parse([...b.store].filter(([k]) => k.startsWith("wiz:")).at(-1)[1]);
    assert.equal(liste.length, 5);
    liste.forEach((x) => hepsi.add(x.fikir));
    await new Promise((r) => setTimeout(r, 2));
  }
  assert.ok(hepsi.size >= 99, String(hepsi.size));
});

test("AI eskisine benzeyen konu verirse yerine yenisi konur; eski konular istekte yer alır", async () => {
  const eski = "Paslı saat kulesinin bekçisi bir gece bütün şehrin zamanını durduruyor";
  const b = kur({ kv: { konu_gecmisi: JSON.stringify([eski]) }, groq: () => ({ fikirler: Array(5).fill(eski + " yine") }) });
  await b.dokun("/uret_tarz sinematik");
  assert.ok(b.kayit.groq[0].messages[1].content.includes(eski));
  assert.ok(!b.son().text.includes(eski));
  assert.equal(dugmeler(b.son()).filter((d) => d.callback_data.startsWith("/uret_sec")).length, 5);
});

test("çizilen görünümde her konu başka türden gelir; Mert tür seçerse beşi de o türdendir, seçim Başka 5 Konu'da da sürer", async () => {
  const istek = (b) => b.kayit.groq.find(fikirIstegi).messages[1].content;
  const turleri = (metin) => Object.keys(TURLER).filter((k) => metin.includes(`Türü ${TURLER[k].yon}.`));
  const karisik = kur();
  await karisik.dokun("/uret_tarz piksel");
  assert.equal(turleri(istek(karisik)).length, 5);
  assert.match(istek(karisik), /Çizilen tarzda .* dünya hayalî olabilir/);
  assert.ok(dugmeler(karisik.son()).some((d) => d.callback_data === "/uret_tarz piksel tur"));
  await karisik.dokun("/uret_tarz piksel tur");
  assert.deepEqual(Object.keys(TURLER).filter((k) => !dugmeler(karisik.son()).some((d) => d.callback_data === `/uret_tarz piksel ${k}`)), []);
  const komedi = kur();
  await komedi.dokun("/uret_tarz piksel komedi");
  assert.deepEqual([turleri(istek(komedi)), istek(komedi).split(TURLER.komedi.yon).length - 1], [["komedi"], 5]);
  assert.match(komedi.son().text, /Piksel Sanatı • 😂 Komedi/);
  assert.ok(dugmeler(komedi.son()).some((d) => d.callback_data === "/uret_tarz piksel komedi"));
  // Türü zaten belli olan tarz karışmaz, belgeselin türü hiç sorulmaz.
  const korku = kur();
  await korku.dokun("/uret_tarz korku");
  assert.deepEqual(turleri(istek(korku)), []);
  assert.doesNotMatch(istek(korku), /Çizilen tarzda/);
  await korku.dokun("/uret_tarz doga komedi");
  assert.ok(!dugmeler(korku.son()).some((d) => /tur$/.test(d.callback_data)));
});

test("çizilen görünümün senaryosu: hikâye çizgi dünyasına, görüntü o dünyanın malzemesine göre istenir; her sahne o görünümle biter", async () => {
  const ARA = "Rust flakes break loose as the lever moves. Macro insert shot of the copper claw on the rusted lever, eye-level, shallow depth of field, gentle push-in";
  // Gerçek yüzeyi anlatan cümle ikinci sıradadır: ilk cümle eylemdir, o hiç atılmaz.
  const tozlu = () => { const p = paket(3); p.sahneler.forEach((x) => { x.prompt = x.prompt.replace(/([.!?])\s/, "$1 The metal is covered in fine grit. "); x.ara = ARA; }); return p; };
  const b = kur({ groq: (g) => (fikirIstegi(g) ? undefined : tozlu()) });
  await b.dokun("/uret_tarz kece");
  b.kayit.groq.length = 0;
  await b.dokun(dugmeler(b.son())[1].callback_data);
  const [is] = b.kuyruk();
  assert.equal(is.tarz, "kece");
  assert.ok(is.sahne_promptlari.every((p) => p.endsWith(`${TARZLAR.kece.gorsel}.`) && !p.includes("fine grit")));
  assert.ok(is.ara_cekimler.length && is.ara_cekimler.every((x) => x.prompt.includes("on the rusted lever, eye-level, gentle push-in")));
  const metinler = b.kayit.groq.map((g) => g.messages.map((m) => m.content).join("\n"));
  assert.ok(metinler.some((m) => /Bu görünüm çizilmiş bir dünyadır/.test(m)));
  assert.ok(metinler.some((m) => m.includes(`her şey "${TARZLAR.kece.malzeme}" ile yapılmıştır`)));
  // Gerçekçi tarzın isteği değişmez
  const g = kur({ groq: (x) => (fikirIstegi(x) ? undefined : tozlu()) });
  await g.dokun("/uret_tarz sinematik");
  await g.dokun(dugmeler(g.son())[1].callback_data);
  assert.ok(g.kuyruk()[0].sahne_promptlari.some((p) => p.includes("fine grit")));
  assert.ok(g.kuyruk()[0].ara_cekimler.some((x) => x.prompt.includes(ARA)));
  assert.ok(g.kayit.groq.every((x) => !/çizilmiş bir dünyadır|gerçek çekim DEĞİLDİR/.test(x.messages.map((m) => m.content).join("\n"))));
});

test("listeden seçilen konu ve tarzı kuyruğa taşınır", async () => {
  const b = kur({ groq: (g) => (fikirIstegi(g) ? undefined : paket(3)) });
  await b.dokun("/uret_tarz korku");
  await b.dokun(dugmeler(b.son())[3].callback_data);
  const [is] = b.kuyruk();
  assert.equal(is.tarz, "korku");
  assert.ok(is.sahne_promptlari[0].includes("Real live-action thriller film frame"));
});

test("Kendi Konumu Yaz: yanıt video konusu olur, başka mesajlar etkilenmez", async () => {
  const b = kur({ groq: () => paket(3) });
  await b.dokun("/uret_konu");
  const istem = b.son();
  assert.equal(istem.reply_markup.force_reply, true);
  const yanit = { message: { text: "podu kapatan küçük robot", from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: istem.text } } };
  await b.gonder(yanit);
  assert.equal(b.kuyruk()[0].konu, "podu kapatan küçük robot");
  assert.ok(!b.kayit.runpod.some(degistiren));
});

test("tarz sekmeleri bütün tarzları bir kez gösterir; örnek resim, süre ve biçim seçilince de sekme değişmez", async () => {
  const gorulen = [];
  for (const grup of Object.keys(GRUPLAR)) {
    const b = kur();
    await b.dokun(`/uret_sihirbaz ${grup}`);
    const veri = dugmeler(b.son()).map((d) => d.callback_data);
    assert.ok(veri.every((v) => Buffer.byteLength(v) <= 64));
    assert.deepEqual(Object.keys(GRUPLAR).filter((k) => !veri.includes(`/uret_sihirbaz ${k}`)), []);
    gorulen.push(...veri.filter((v) => v.startsWith("/uret_tarz ") && v !== "/uret_tarz yasanmis").map((v) => v.split(" ")[1]));
    assert.equal(b.son().link_preview_options.url, await ornekResmi(b.env, grup));
    assert.ok(existsSync(new URL(`../video/telegram/public/site/tarz/${grup}.jpg`, import.meta.url)));
    await b.dokun(veri.find((v) => v.startsWith("/uret_sure 20")));
    assert.equal(b.son().link_preview_options.url, await ornekResmi(b.env, grup));
  }
  assert.deepEqual(gorulen.sort(), Object.keys(TARZLAR).sort());
});

const sahte = (b, anahtar) =>
  worker.fetch(
    new Request("https://w/", {
      method: "POST",
      headers: anahtar ? { "X-Telegram-Bot-Api-Secret-Token": anahtar } : {},
      body: JSON.stringify({ message: { text: "/kapat", from: { id: 42 }, chat: { id: 42 } } }),
    }),
    b.env,
    {}
  );
const kayitlar = (b) => b.kayit.tg.filter((m) => m.metod === "setWebhook");
/** /saglik'in ayrıntısı yalnız onarım anahtarıyla görünür. */
const saglik = async (b) => (await worker.fetch(new Request("https://w/saglik", { headers: { "x-onarim": "onarim" } }), { ...b.env, ONARIM_OZET: createHash("sha256").update("onarim").digest("hex") }, {})).json();

test("webhook koruması: anahtar kaydedilir, anahtarsız ve yanlış anahtarlı istek reddedilir", async () => {
  const b = kur({ pods: [acikPod], webhook: { allowed_updates: ["message", "callback_query"] } });
  assert.equal((await sahte(b)).status, 401);
  await worker.scheduled({}, b.env);
  const [k] = kayitlar(b);
  assert.equal(k.url, "https://w/");
  assert.deepEqual(k.allowed_updates, ["message", "callback_query"]);
  assert.match(k.secret_token, /^[0-9a-f]{64}$/);
  const once = b.kayit.runpod.length;
  assert.equal((await sahte(b)).status, 401);
  assert.equal((await sahte(b, "x".repeat(64))).status, 401);
  assert.equal(b.kayit.runpod.length, once);
  assert.equal((await saglik(b)).telegram_anahtarla_ulasti, false);
  assert.equal((await sahte(b, k.secret_token)).status, 200);
  const { hazirlik, nobet, ...kalan } = await saglik(b);
  assert.deepEqual(await (await worker.fetch(new Request("https://w/saglik"), b.env, {})).json(), { ok: true, nobet }, "anahtarsıza yalnız ayakta olduğu ve son turunun saati söylenir");
  assert.ok(Date.now() - Date.parse(nobet) < 60000, "nöbetçinin son çalışması dışarıdan görülür");
  assert.match(hazirlik, /1\. deneme: konu çıkmadı/);
  assert.deepEqual(kalan, { ok: true, webhook_koruma: "on", telegram_anahtarla_ulasti: true, yayin_modu: "manuel", runpod: "v2", runpod_yetki: "acik", yazar: "", ortak: false, koc: "henüz ölçülmedi; son okuma: video listesi boş", baglanti: "YouTube açık (izin süresi bilinmiyor); başka hesap yok, şimdiye dek bağlanan: 0", dis_nobet: "", otopilot: "kapalı • kuyruk 0 iş (0 deneme), seri 0 • hazır senaryo yok", hazir_senaryo: 0, hazir_puan: [] });
  await worker.scheduled({}, b.env);
  assert.equal(kayitlar(b).length, 1);
});

test("webhook koruması: Telegram reddedilirse önce onarır, sonra kendini kapatır", async () => {
  const b = kur({ kv: { webhook_koruma: "on" }, webhook: { last_error_message: "Wrong response from the webhook: 401 Unauthorized", last_error_date: Date.now() / 1000 } });
  await worker.scheduled({}, b.env);
  assert.equal(kayitlar(b).length, 1);
  assert.equal((await sahte(b)).status, 401);
  await worker.scheduled({}, b.env);
  assert.equal((await sahte(b)).status, 200);
  assert.ok(b.kayit.tg.some((m) => /kapatıldı/.test(m.text || "")));
});

test("Telegram bağlantısı silinir ya da başka yere çevrilirse bot kendi adresini geri yazar ve bunu söyler", async () => {
  const webhook = { allowed_updates: ["message", "callback_query"] };
  const b = kur({ kv: { webhook_koruma: "on" }, webhook });
  await worker.scheduled({}, b.env);
  assert.equal(kayitlar(b).length, 0, "sağlam bağlantı yeniden yazılmaz");
  for (const url of ["", "https://baska/"]) {
    webhook.url = url;
    delete webhook.allowed_updates;
    await worker.scheduled({}, b.env);
    const k = kayitlar(b).at(-1);
    assert.deepEqual([k.url, k.max_connections, k.allowed_updates, "drop_pending_updates" in k], ["https://w/", 40, ["message", "callback_query"], false]);
    assert.equal((await sahte(b, k.secret_token)).status, 200);
  }
  assert.equal(b.kayit.tg.filter((m) => /bağlantım kopmuştu/.test(m.text || "")).length, 2);
});

test("bağlantısı hiç kurulmamış kopya kendiliğinden bağlanmaz", async () => {
  const b = kur({ webhook: { url: "" } });
  await worker.scheduled({}, b.env);
  assert.equal(kayitlar(b).length, 0);
});

test("açılamayan mesaj yarım saattir arkadakileri bekletiyorsa bekleyenler bırakılır; tek aksamada bırakılmaz", async () => {
  const webhook = { pending_update_count: 4, last_error_message: "Wrong response from the webhook: 503 Service Unavailable", last_error_date: Date.now() / 1000 };
  const b = kur({ kv: { webhook_koruma: "on" }, webhook });
  await worker.scheduled({}, b.env);
  await worker.scheduled({}, b.env);
  webhook.pending_update_count = 0;
  await worker.scheduled({}, b.env); // araya düzelme girdi: sayaç sıfırlanır
  webhook.pending_update_count = 4;
  await worker.scheduled({}, b.env);
  await worker.scheduled({}, b.env);
  assert.equal(kayitlar(b).length, 0);
  await worker.scheduled({}, b.env);
  assert.deepEqual(kayitlar(b).map((k) => [k.url, k.drop_pending_updates]), [["https://w/", true]]);
  assert.ok(b.kayit.tg.some((m) => /Bekleyenleri bıraktım/.test(m.text || "")));
});

test("KV okunamazsa: sahte mesaj geçmez, kuyruk boş sanılıp üstüne yazılmaz", async () => {
  const b = kur({ kv: { webhook_koruma: "on", uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) }, groq: () => paket(3) });
  const get = b.env.CHAT_MEMORY.get;
  b.env.CHAT_MEMORY.get = async () => { throw new Error("KV limit"); };
  assert.equal((await sahte(b)).status, 401);
  const r = await worker.fetch(new Request("https://w/kuyruk_api", { headers: { "x-mert-key": "K" } }), b.env, {});
  assert.equal(r.status, 503);
  await b.yaz("/uret kapı");
  b.env.CHAT_MEMORY.get = get;
  assert.deepEqual(b.kuyruk().map((k) => k.id), ["a"]);
});

test("Video Motoru durumu nabızdan okunur, yeni podda yalnız 8080 açılır", async () => {
  const b = kur({ pods: [acikPod], kv: { "pod_nabiz:canli9": String(Date.now() - 120000), uretim_durum: JSON.stringify({ id: "a", baslik: "Kapı", asama: "1/2", ts: Date.now() }) } });
  await b.dokun("/video_durum");
  assert.match(b.son().text, /ÇALIŞIYOR[\s\S]*Kapı/);
  const y = kur({ kv: { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) } });
  await y.dokun("/uret_baslat");
  const istek = y.kayit.runpod.find((g) => g.islem === "ac").govde;
  assert.deepEqual([istek.ports, istek.gpu, istek.dataCenterIds, istek.mounts.network], [["8080/http"], { id: "NVIDIA A40", count: 1 }, ["CA-MTL-1"], [{ volumeId: "n3ylkcqfn2", path: "/workspace" }]]);
  assert.deepEqual([istek.env.RUNPOD_API_KEY, istek.env.MERT_GPU_HOURLY_USD], ["K", "0.59"]); // videonun tutarını pod bu ücretle hesaplar
  assert.ok(!("GROQ_API_KEY" in istek.env) && !y.kayit.runpod.some((g) => g.islem === "eski"));
});

test("üretim podu yalnız A40 ile açılır: duran H100'a dönülmez, açılmış olabilecek podun üstüne ikincisi istenmez", async () => {
  const kv = { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) }, A40 = "NVIDIA A40";
  const b = kur({ kv, pods: [{ ...acikPod, desiredStatus: "STARTING" }] });
  await b.dokun("/uret_baslat");
  assert.ok(!b.acti());
  assert.match(b.son().text, /zaten açık/);
  const YOK = [400, "There are no longer any instances available with the requested specifications."], hatali = [502, "bad gateway"];
  const duran = (ek = {}) => [{ ...acikPod, desiredStatus: "EXITED", ...ek }], h100 = duran({ kart: "NVIDIA H100 80GB HBM3" });
  const yanitsiz = () => ({});
  for (const [pods, runpodHata, islemler, mesaj, eskiYol, komut = "/uret_baslat"] of [
    [[], {}, ["ac"], /^🟢 Yeni A40 pod açıldı: mert-engine-a40-auto/],
    [h100, { surdur: null }, ["ac"], /Yeni A40 pod açıldı/],
    [h100, { surdur: null }, ["ac"], /A40 değil, açılmadı[\s\S]*Yeni A40 pod açıldı/, null, `/ac ${acikPod.id}`],
    [duran(), { surdur: null }, ["surdur"], /Pod başlatıldı/],
    [duran(), { surdur: [400, "not enough free GPUs on the host machine"] }, ["surdur", "ac"], /Yeni A40 pod açıldı/],
    [duran({ name: "deneme4-bina-testi" }), { surdur: null }, ["ac"], /Yeni A40 pod açıldı/], // başkasının duran podu açılmaz
    [[], { ac: YOK }, ["ac"], /Şu an boş A40 yok[\s\S]*kuyrukta duruyor/],
    [duran(), { surdur: hatali }, ["surdur"], /İkinci pod açmadım/, yanitsiz],
    [[], { ac: hatali }, ["ac"], /açılmış olabilir/],
  ]) {
    const y = kur({ kv, pods, runpodHata, ...(eskiYol && { eskiYol }) });
    await y.dokun(komut);
    const acan = y.kayit.runpod.filter(podAcan);
    assert.deepEqual(acan.map((g) => g.islem), islemler);
    assert.ok(acan.every((g) => g.islem !== "ac" || g.govde.gpu.id === A40));
    assert.match(y.son().text, mesaj);
  }
  const eskiDugme = kur({});
  await eskiDugme.dokun("/onay_pod NVIDIA H100 80GB HBM3");
  assert.match(eskiDugme.son().text, /A40 \(48 GB\), saati \$0\.59/);
  await eskiDugme.dokun("/olustur_pod NVIDIA H100 80GB HBM3");
  assert.deepEqual(eskiDugme.kayit.runpod.filter(podAcan).map((g) => g.govde.gpu.id), [A40]);
});

test("yeni yol isteği reddederse eski yol iş görür; pod açılmış olabilecekse ikinci istek gitmez", async () => {
  const kv = { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) };
  const eskiYol = ({ query }) =>
    query.includes("podFindAndDeploy") ? { data: { podFindAndDeployOnDemand: { id: "eski1", name: "mert-engine-a40-auto", desiredStatus: "RUNNING" } } }
    : query.includes("podTerminate") ? { data: { podTerminate: null } }
    : { data: { myself: { clientBalance: 7, currentSpendPerHr: 0, pods: [], networkVolumes: [] } } };
  const eskiler = (b) => b.kayit.runpod.filter((g) => g.islem === "eski" && g.query.includes("mutation"));
  const yetkisiz = [403, "missing scope"];
  const b = kur({ kv, eskiYol, runpodHata: { oku: yetkisiz, ac: yetkisiz, sil: yetkisiz } });
  await b.dokun("/uret_baslat");
  assert.equal(eskiler(b).length, 1);
  assert.equal(eskiler(b)[0].variables.input.gpuTypeId, "NVIDIA A40");
  assert.match(b.son().text, /eski1/);
  await b.dokun("/sil_pod p1");
  assert.match(b.son().text, /Pod silindi|PODLAR/);
  await worker.scheduled({}, b.env, {});
  assert.match((await saglik(b)).runpod, /^eski \(v2 403\/403\)$/);
  // Sunucu hatasında pod açılmış olabilir: eski yoldan ikinci pod istenmez.
  const c = kur({ kv, eskiYol, runpodHata: { ac: [500, "internal error"] } });
  await c.dokun("/uret_baslat");
  assert.equal(eskiler(c).length, 0);
  assert.match(c.son().text, /internal error[\s\S]*açılmış olabilir/);
  // Duran podu açma isteğinin sonucu bilinmiyorsa yeni pod da açılmaz.
  const d = kur({ kv, pods: [{ ...acikPod, desiredStatus: "EXITED" }], runpodHata: { surdur: [502, "bad gateway"] }, eskiYol: () => ({}) });
  await d.dokun("/uret_baslat");
  assert.ok(!d.kayit.runpod.some((g) => g.islem === "ac"));
  assert.match(d.son().text, /İkinci pod açmadım/);
  // Boş makine yanıtı eski yoldan gelirse de iş bekler.
  const bos = kur({ kv, runpodHata: { ac: yetkisiz }, eskiYol: () => ({ errors: [{ message: "There are no instances currently available" }] }) });
  await bos.dokun("/uret_baslat");
  assert.match(bos.son().text, /Şu an boş A40 yok/);
  // Yalnız bakiye okunamıyorsa podlar yine yönetilir.
  const e = kur({ kv, eskiYol: () => ({}), runpodHata: { billing: yetkisiz } });
  await e.dokun("/uret_baslat");
  assert.ok(e.kayit.runpod.some((g) => g.islem === "ac"));
});

test("açma isteği işlenip yanıtı kaybolursa ikinci pod açılmaz", async () => {
  const kv = { uret_kuyruk: JSON.stringify([{ id: "a", konu: "x" }]) };
  const zatenAcik = () => ({ errors: [{ message: "pod already running" }] });
  let b;
  const pod = { ...acikPod, get desiredStatus() { return b?.kayit.runpod.some((g) => g.islem === "surdur") ? "STARTING" : "EXITED"; } };
  b = kur({ kv, pods: [pod], runpodHata: { surdur: [502, "bad gateway"] }, eskiYol: zatenAcik });
  await b.dokun("/uret_baslat");
  assert.ok(!b.kayit.runpod.some((g) => g.islem === "ac"));
  assert.match(b.son().text, /Pod başlatıldı/);
  // Eski yoldan giden açma isteğinin yanıtı kaybolduysa da "açılamadı" denip geçilmez.
  const c = kur({ kv, runpodHata: { ac: [403, "missing scope"] }, eskiYol: () => ({}) });
  await c.dokun("/uret_baslat");
  assert.match(c.son().text, /açılmış olabilir/);
});

test("bakiye okunamazsa sıfır gibi gösterilmez", async () => {
  const b = kur({ kv: { uretim_gecmis: JSON.stringify([{ id: "a", baslik: "B", durum: "yayinda", dk: 10, usd: 0.1, ts: Date.now() }]) }, pods: [{ ...acikPod, name: "kalite-kiyas" }], eskiYol: () => ({}), runpodHata: { billing: [403, "missing scope"] } });
  for (const ekran of ["/bakiye", "/panel", "/rapor"]) {
    await b.dokun(ekran);
    assert.match(b.son().text, /okunamadı/, ekran);
    assert.doesNotMatch(b.son().text, /Bakiye[^\n]*\$0\.00|yaklaşık (<b>)?0 video|⚠️/, ekran);
  }
  await worker.scheduled({}, b.env, {});
  assert.match(b.kayit.tg.find((m) => /AÇIK POD ALARMI/.test(m.text))?.text || "", /Bakiye: okunamadı/);
});

test("zaten kapalı podu kapatmak hata sayılmaz, silme boş yanıtla da başarılıdır", async () => {
  const b = kur({ pods: [{ id: "p1", name: "mert-engine", desiredStatus: "EXITED" }], runpodHata: { durdur: [409, "not valid for status"] } });
  await b.dokun("/kapat p1");
  assert.match(b.son().text, /⚪ Durduruldu/);
  assert.doesNotMatch(b.son().text, /not valid/);
  await b.dokun("/sil_pod p1");
  assert.match(b.son().text, /Pod silindi/);
  await b.dokun("/depolama");
  assert.match(b.son().text, /400 GB @ CA-MTL-1[\s\S]*mert-engine: container 40 GB/);
  await b.dokun("/gpulist");
  assert.match(b.son().text, /A40 \(48 GB\): \$0\.59/);
  assert.doesNotMatch(b.son().text, /H100/);
});

test("Video Linki poda özel kodu taşır; pod kapalıyken son videolara gider", async () => {
  const b = kur({ pods: [acikPod] });
  await b.dokun("/link");
  const kod = createHmac("sha256", "K").update("mert-video:canli9").digest("hex").slice(0, 32);
  assert.ok(b.son().text.endsWith(`https://canli9-8080.proxy.runpod.net/?k=${kod}`));
  const k = kur();
  await k.dokun("/link");
  assert.ok(k.kayit.yt.length > 0);
});

test("mekân ve ana nesne tarifi her sahneye aynen eklenir; eksikse başka model denenir, yine yoksa uyarılır", async () => {
  const b = kur({ groq: () => paket(3) });
  await b.dokun("/uret kapı");
  assert.ok(b.kuyruk()[0].sahne_promptlari.every((p) => p.includes(paket(3).dunya)));
  let n = 0;
  const iyi = kur({ groq: () => (n++ ? paket(3) : { ...paket(3), dunya: "" }) });
  await iyi.dokun("/uret kapı");
  assert.equal(iyi.kayit.groq.filter((g) => !editor(g)).length, 2);
  assert.ok(!iyi.son().text.includes("sabit mekân"));
  const kotu = kur({ groq: () => ({ ...paket(3), dunya: "" }) });
  await kotu.dokun("/uret kapı");
  assert.match(kotu.son().text, /sabit mekân tarifi yok/);
});

test("devamlılık editörünün düzeltmesi kullanılır; bozuk ya da daha kötü yanıtı ilk paketi ezmez", async () => {
  const duzeltilmis = { ...paket(3), baslik: "Robot Işıklı Kapıyı Neden Açtı?" };
  const b = kur({ groq: (g) => (editor(g) ? duzeltilmis : paket(3)) });
  await b.dokun("/uret kapı");
  assert.equal(b.kuyruk()[0].baslik, duzeltilmis.baslik);
  assert.ok(b.kayit.groq.find(editor).messages[1].content.includes(paket(3).dunya));
  for (const kotu of [undefined, { ...duzeltilmis, dunya: "" }, { ...duzeltilmis, sahneler: [sahne(1)] }]) {
    const k = kur({ groq: (g) => (editor(g) ? kotu : paket(3)) });
    await k.dokun("/uret kapı");
    assert.equal(k.kuyruk()[0].baslik, paket(3).baslik);
  }
});

// Beş düzeltme turu üst üste bu kusurdan düştü (29 Aralık havuzu): kusuru artık yazar değil kod giderir.
test("bütün sahneler tek vakitte çizilir: çelişen söz yeniden yazdırılmadan çıkar", async () => {
  const VAKIT = /\b(?:night|midnight|moonlit|moonlight|starry|dawn|dusk|sunrise|sunset|morning|noon|midday|afternoon|daylight)\b/gi;
  const uret = async (stil, dunya, ekler, yer) => {
    const p = paket(3);
    if (dunya) p.dunya = dunya;
    ekler.forEach((x, i) => { p.sahneler[i].prompt = x.includes("$") ? x.replace("$", p.sahneler[i].prompt) : `${p.sahneler[i].prompt} ${x}`; });
    if (yer) p.sahneler[2].yer = yer;
    const k = kur({ groq: () => p, kv: { "wiz:k1": JSON.stringify({ tarz: stil || "sinematik", fikir: "Işık saçan kapı" }) } });
    await k.dokun("/uret_sec k1");
    assert.doesNotMatch(k.son().text, /vakit değişiyor/);
    return { is: k.kuyruk()[0], vakitler: k.kuyruk()[0].sahne_promptlari.map((x) => [...new Set((x.match(VAKIT) || []).map((v) => v.toLowerCase()))]) };
  };
  const ORMAN = "A misty pine forest with one round moss-covered stone door taller than a man, warm amber light and deep green shadows";
  // Dünya vakti söylemiyorsa sahnelerin en çok andığı vakit ona da yazılır: vakti anmayan sahne başka ışıkta çizilmez
  let x = await uret("", ORMAN, ["At night he lifts the lantern.", "Bright midday light fills the clearing.", "The moonlit sky glows."]);
  assert.match(x.is.dunya, /deep green shadows, at night$/);
  assert.ok(x.vakitler.every((v) => v[0] === "night" && !v.includes("midday")), JSON.stringify(x.vakitler));
  // Cümle atılmaz, yalnız zaman sözü çıkar: iş kaybolmaz
  x = await uret("", `${ORMAN} at dusk`, ["", "He climbs the wet stairs at midnight and lifts the lantern.", "In the early morning, he knocks on the stone door."]);
  assert.ok(x.vakitler.every((v) => String(v) === "dusk"), JSON.stringify(x.vakitler));
  assert.match(x.is.sahne_promptlari[1], /climbs the wet stairs and lifts the (?:dented dark green metal )?lantern/);
  assert.match(x.is.sahne_promptlari[2], /He knocks on the stone door/);
  // Neon stilin görsel cümlesi "night city" der, alacakaranlık yazılan dünya ona uyar
  x = await uret("neon", "A narrow city street at dusk with wet asphalt, closed shops with steel shutters and glowing signs, light rain and low clouds", ["", "", ""]);
  assert.match(x.is.dunya, /street at night with wet asphalt/);
  assert.ok(x.vakitler.every((v) => String(v) === "night"), JSON.stringify(x.vakitler));
  // Renk ve meslek vakit değildir
  x = await uret("", `${ORMAN} at noon`, ["He passes the night watchman in the midnight blue coat.", "", ""]);
  assert.match(x.is.sahne_promptlari[0], /the night watchman in the midnight blue coat/);
  assert.match(x.is.dunya, /at noon$/);
});

test("seri kahramanı Pıt her videoda aynı tarifle üretilir; kahraman tarifi eksikse uyarılır", async () => {
  const tarif = "A knee-high round robot with a dented brushed-copper body";
  for (const karakter of ["A tall blue robot with green eyes and long thin silver legs and a hat", ""]) {
    const b = kur({ kv: { "wiz:k1": JSON.stringify({ tarz: "fener", fikir: "Pıt yıldızı arar" }) }, groq: () => ({ ...paket(3), karakter }) });
    await b.dokun("/uret_sec k1");
    assert.ok(b.kuyruk()[0].sahne_promptlari.every((x) => x.startsWith(tarif) && !x.includes("tall blue")));
  }
  const elle = kur({ groq: () => paket(3) });
  await elle.dokun("/uret Pıt fırtınada kayıp yıldızı bulur");
  assert.ok(elle.kuyruk()[0].sahne_promptlari[0].startsWith(tarif));
  const eksik = kur({ groq: () => ({ ...paket(3), karakter: "robot" }) });
  await eksik.dokun("/uret kapı");
  assert.match(eksik.son().text, /sabit kahraman tarifi yok/);
});

test("Son Fener tarzında konunun kendi kahramanı varsa kareler Pıt'ı değil onu tarif eder (340. deneme)", async () => {
  const ADAM = "A man in his late 40s, sturdy build, olive skin, deep brown eyes, short salt-and-pepper hair, wearing a long charcoal wool coat, dark navy trousers and soft beige felt shoes";
  const uret = async (fikir) => {
    const b = kur({ kv: { "wiz:k1": JSON.stringify({ tarz: "fener", fikir }) }, groq: () => ({ ...paket(3), karakter: ADAM }) });
    await b.dokun("/uret_sec k1");
    return { is: b.kuyruk()[0], soru: b.kayit.groq.map((g) => g.messages.map((m) => m.content).join("\n")).join("\n") };
  };
  const { is, soru } = await uret("sessizliği satan adam");
  assert.equal(is.tarz, "fener");
  assert.ok(is.sahne_promptlari.every((x) => x.startsWith("A man in his late 40s") && /warm lantern glow/.test(x) && !/round robot/.test(x)), is.sahne_promptlari[0]);
  assert.doesNotMatch(soru, /Kahraman sabit|kahraman her zaman Pıt|Son Fener/);
  // Konu kimseyi söylemiyorsa kahraman yine Pıt'tır; dostluk bir kişi değildir.
  for (const x of ["kayıp yıldız", "dostluk", "robotla çocuk"]) assert.ok((await uret(x)).is.sahne_promptlari.every((y) => y.startsWith("A knee-high round robot")), x);
});

test("kapatılıp yeniden açılan üretim podu eski sayaç yüzünden hemen durdurulmaz", async () => {
  const p = { ...acikPod, desiredStatus: "EXITED" };
  const b = kur({ pods: [p], kv: { "pod_ilk:canli9": String(Date.now() - 60 * 60000) } });
  await worker.scheduled({}, b.env);
  p.desiredStatus = "RUNNING";
  await worker.scheduled({}, b.env);
  assert.ok(!b.kayit.runpod.some((g) => g.islem === "durdur"));
});

test("sahneyi doldurmayan veya 5 saniyeye sığmayan seslendirme yeniden yazdırılır, düzelmezse uyarılır", async () => {
  for (const [cumle, uyari] of [
    ["Robot ormanda ışık saçan eski kapıya bakar.", /kısa seslendirme/],
    ["Küçümsenemeyecek büyüklükteki değirmentaşlarının arkasındaki merdivenlerden karanlıktakilere seslenen kahramanımız sonunda umutsuzluğa kapılmaksızın bekledi.", /uzun seslendirme/],
  ]) {
    const p = paket(3);
    p.sahneler[1].seslendirme = cumle;
    let n = 0;
    const iyi = kur({ groq: () => (n++ ? paket(3) : p) });
    await iyi.dokun("/uret kapı");
    assert.ok(!iyi.kuyruk()[0].seslendirmeler.includes(cumle));
    const kotu = kur({ groq: () => p });
    await kotu.dokun("/uret kapı");
    assert.match(kotu.son().text, uyari);
  }
});

test("anlatıcı sesi hikâyeye göre seçilip kuyruğa taşınır; geçersizse boş kalır ve paketi düşürmez", async () => {
  for (const [gelen, beklenen] of [["korku", "korku"], [" Macera ", "macera"], ["robot sesi", ""], ["constructor", ""], [undefined, ""]]) {
    // Devamlılık editörü alanı unutsa da ilk seçim korunur.
    const b = kur({ groq: (g) => (editor(g) ? paket(3) : { ...paket(3), anlatici: gelen }) });
    await b.dokun("/uret kapı");
    assert.equal(b.kuyruk()[0].anlatici, beklenen);
    assert.ok(!b.son().text.includes("⚠️"));
  }
});

test("serbest yazılan konuda tarz konuya göre seçilir; kullanıcının seçtiği tarz ve Pıt değişmez", async () => {
  const uret = async (komut, tarz, kv) => {
    const b = kur({ kv, groq: (g) => (editor(g) ? paket(3) : { ...paket(3), tarz }) });
    await b.dokun(komut);
    return { is: b.kuyruk()[0], son: b.son().text, sorular: b.kayit.groq };
  };
  const korku = await uret("/uret terk edilmiş hastanede bir gece", "korku");
  assert.equal(korku.is.tarz, "korku");
  assert.ok(korku.is.sahne_promptlari.every((x) => x.includes("Real live-action thriller film frame")));
  assert.match(korku.son, /Korku/);
  for (const bozuk of [undefined, "yok", "constructor", "fener"]) {
    assert.equal((await uret("/uret kapı", bozuk)).is.tarz, "sinematik");
  }
  const secili = await uret("/uret_sec k1", "korku", { "wiz:k1": JSON.stringify({ tarz: "anime", fikir: "Işık saçan kapı" }) });
  assert.equal(secili.is.tarz, "anime");
  assert.ok(secili.is.sahne_promptlari.every((x) => x.includes("anime film look")));
  assert.equal((await uret("/uret Pıt yıldızı arar", "korku")).is.tarz, "fener");
});

test("ilk iki söz üst üste soru olmaz, anlatıcı birden kendi oğlundan söz etmez; soru konusu, tırnak ve ben diyen anlatıcı kalır (2 Ocak 18:00 videosu)", async () => {
  const uyar = async (sozler, konu = "kapı") => {
    const p = paket(3);
    sozler.forEach((x, i) => { if (x) p.sahneler[i].seslendirme = x; });
    const b = kur({ groq: () => p });
    await b.dokun(`/uret ${konu}`);
    return b.son().text;
  };
  const SORULAR = ["Küçük baykuş karanlık odadaki kapıyı tek başına açabilecek mi?", "Peki, kırık aynanın arkasındaki ses kime ait olabilir?"];
  assert.match(await uyar(SORULAR), /ilk iki sözün ikisi de soru/);
  assert.doesNotMatch(await uyar([null, SORULAR[1]]), /ilk iki sözün ikisi de soru/);
  assert.match(await uyar([null, "Kırık ayna yerden kalktı, oğlumun gülüşü bütün odayı doldurdu!"]), /kendi yakınından söz ediyor/);
  assert.doesNotMatch(await uyar([null, "Küçük baykuş bu gece annem dönecek diye sessizce fısıldadı."]), /kendi yakınından/);
});

test("gerçek videodaki senaryo kusurları (kopuk söz, tekdüze anlatım, insan kollu hayvan) yeniden yazdırılır ve editöre bildirilir", async () => {
  const oku = (degistir) => { const p = paket(3); degistir(p); return p; };
  const cumle = (metin) => oku((p) => { p.sahneler[1].seslendirme = metin; });
  const owl = (tarif) => oku((p) => { p.karakter = tarif; });
  const kusurlu = [
    [cumle("Küçük baykuş ormanın derinliklerinde yürürken yerde bir ayna bulur, eski."), /kopuk söz/],
    [cumle("Karanlık odanın ortasında duran kırık ayna yeniden canlanır, göz kamaştırıcı."), /kopuk söz/],
    [cumle("Karanlık odanın ortasındaki kırık aynaya koşan küçük baykuş durmadı mı?"), /cevabı ekranda görünen soru/],
    [cumle("Karanlık odada titreyen baykuş için neden kendi canını bu kadar tehlikeye atıyor?"), /cevabı ekranda görünen soru/],
    [cumle("Karanlık odadaki baykuşu kurtarmak için kırık kafesi gerçekten söküyor mu?"), /cevabı ekranda görünen soru/],
    [oku((p) => { p.sahneler[0].seslendirme = p.sahneler[0].seslendirme.replace("!", "."); }), /tekdüze anlatım/],
    [owl("A small brown owl with amber eyes, holding a silver mirror in its hands, wearing a green wool scarf"), /insan uzvu/],
  ];
  for (const [p, uyari] of kusurlu) {
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    assert.match(b.son().text, uyari);
    const e = b.kayit.groq.find(editor);
    assert.match(e.messages[1].content, uyari);
    const iyi = kur({ groq: (g) => (editor(g) ? paket(3) : p) });
    await iyi.dokun("/uret kapı");
    assert.doesNotMatch(iyi.son().text, uyari);
  }
  const dogal = [
    cumle("Baykuş aynaya uzanır ve bir anda kapı ardına kadar açılır, içeri girdi."),
    cumle("Böyle bir gecede kimse tek başına yola çıkmak istemezdi zaten, değil mi?"),
    cumle("Böyle karanlık bir gecede küçük baykuş neden bir an bile durmadı?"),
    owl("A small brown owl with amber eyes, two feathered wings folded against its body, no arms or hands, on taloned feet"),
    oku((p) => {
      p.karakter = "A 70-year-old fisherman with a grey beard, rough hands, a yellow raincoat and a small dog badge";
      for (const s of p.sahneler) s.prompt = s.prompt.replaceAll("It walks", "He walks");
    }),
  ];
  for (const p of dogal) {
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    assert.doesNotMatch(b.son().text, /⚠️/);
  }
});

const KARTAL = "An ancient golden eagle with dark brown feathers, sharp amber eyes, a hooked grey beak, two feathered wings and two taloned feet";
const COBAN = { ad: "the shepherd boy", tarif: "A ten-year-old with short black hair, a brown wool tunic, grey trousers and rope sandals" };
const uret = async (degistir, konu = "kapı") => {
  const p = paket(3);
  degistir(p);
  const b = kur({ groq: () => p });
  await b.dokun(`/uret ${konu}`);
  return { son: b.son().text, is: b.kuyruk()[0] };
};

test("kartal videosu: hayvana insan bedeni, zırhı ve yazıyla insan yaşı verilmez; çizgi film ve konudaki giysi serbest", async () => {
  const bedenli = /insan bedeni/;
  for (const tarif of [`${KARTAL}, a muscular body`, `${KARTAL}, a broad-shouldered torso`, KARTAL.replace("eagle", "eagle in a red cape")]) {
    assert.match((await uret((p) => { p.karakter = tarif; })).son, bedenli);
  }
  // Virgülle eklenen giysi doğrudan düşer, sahnedeki eteği de.
  const zirhli = await uret((p) => { p.karakter = `${KARTAL}, chest covered in weathered bronze armor plates`; p.sahneler[1].prompt = `It climbs over the wet stones, its cloak snapping behind. ${p.sahneler[1].prompt}`; });
  assert.doesNotMatch(zirhli.son, /⚠️/);
  assert.equal(zirhli.is.karakter, KARTAL);
  assert.match(zirhli.is.sahne_promptlari[1], /It climbs over the wet stones\. /);
  // Yazılan insan yaşını kod siler, senaryo bunun için yeniden yazdırılmaz.
  const yasli = async (x, y) => { const v = await uret((p) => { p.karakter = KARTAL.replace(x, y); }); assert.doesNotMatch(v.son, /⚠️/); return v.is.karakter; };
  assert.equal(await yasli("eagle", "eagle, about fifteen years old,"), KARTAL.replace("eagle", "eagle,"));
  assert.equal(await yasli("An ancient", "A 22\u2011year\u2011old"), KARTAL.replace("An ancient", "A"));
  assert.equal(await yasli("ancient golden", "three-year-old, amber"), KARTAL.replace("ancient golden", "amber"));
  assert.doesNotMatch((await uret((p) => { p.karakter = KARTAL; })).son, /⚠️/);
  assert.doesNotMatch((await uret((p) => { p.karakter = `${KARTAL}, a small bronze armor plate`; }, "zırhlı kartal")).son, /⚠️/);
  assert.doesNotMatch((await uret((p) => { p.karakter = "A small red fox with a white chest, bright green eyes, a blue jacket and a brass button"; p.tarz = "pixar"; })).son, /⚠️/);
  assert.doesNotMatch((await uret((p) => { p.karakter = "A muscular black horse with a glossy coat, a long wavy mane, dark eyes and a white star"; })).son, /⚠️/);
});

test("hayvan kahraman: bel üstü çekim, sürekli hareket ve çizilemeyen yorum metne girmez; açılan yol koridor sayılmaz", async () => {
  // Yerelde yazılan kaplumbağa senaryosunun gerçek sözleri.
  const { is } = await uret((p) => {
    p.karakter = "A hatchling sea turtle with an olive-green shell, four flippers moving rhythmically, large dark eyes. A single turquoise scale sits near its neck as a unique mark.";
    p.dunya = "A vast moonlit sandy beach under a dark navy night sky. The ocean waves lie on the left, the dark dunes stand on the right.";
    p.sahneler[0].prompt = "The hatchling turtle crawls through the uneven sand. Waist-up medium shot, long telephoto lens, eye-level, tracking shot, showing the physical exhaustion of the tiny creature.";
    p.sahneler[1].prompt = "The hatchling turtle paddles through the cleared corridor. Close-up shot, eye-level, handheld, capturing the intense tension of the moment.";
  });
  assert.equal(is.karakter, "A hatchling sea turtle with an olive-green shell, four flippers, large dark eyes. A single turquoise scale sits near its neck");
  assert.match(is.sahne_promptlari[0], /Medium shot, long telephoto lens, eye-level, tracking shot\./);
  assert.doesNotMatch(is.sahne_promptlari.join(" "), /waist-up|exhaustion|tension of/i);
  assert.ok(!(is.kusurlar || []).some((k) => /iç mekânda/.test(k)), String(is.kusurlar));
});

test("ejderha videosu: kediye benzetilen boy, bıyık, pelerin, ad ve bütün kareyi boyayan ışık sahneye girmez; ejderhanın kendi bedeni yazılır", async () => {
  // 2tzx9lmn işinin gerçek metni: ejderha kedi kulağı ve bıyığıyla, pelerin ve çizmeyle iki ayak üstünde çizildi.
  const { is, son } = await uret((p) => {
    p.karakter = "A diminutive dragon named Lira, about the size of a large house cat, slender and covered in smooth midnight-scaled hide. It wears a tattered kelp-green cloak draped over its back, fastened with a rusted iron clasp, and rough bark-brown boots stitched from ancient roots. A single sapphire feather rests on its crown, the only saturated hue.";
    p.nesne = { ad: "the crystal fragment", tarif: "a pale teal translucent shard the size of a mouse" };
    p.sahneler[0].prompt = `Lira grips the crystal fragment, claws digging into the cold basalt. Its amber eye narrows, whiskers quivering with effort. ${p.sahneler[0].prompt}`;
    p.sahneler[1].prompt = `Lira hovers above the doorway, releasing a cascade of bright teal photons that flood the cavern, walls glowing like molten gold. ${p.sahneler[1].prompt} Wide full-body shot, camera pulls back to reveal Lira and the chamber.`;
  });
  assert.equal(is.karakter, "A diminutive dragon with a short scaled muzzle, two curved horns and two leathery wings folded against its back, knee-high, slender and covered in smooth midnight-scaled hide. A single sapphire feather rests on its crown");
  assert.match(is.sahne_promptlari[0], /the crystal fragment, a pale teal translucent shard, palm-sized\. The dragon grips the crystal fragment, claws digging into the cold basalt\. Its amber eye narrows, nostrils quivering/);
  assert.match(is.sahne_promptlari[1], /The dragon hovers above the doorway\. /);
  assert.match(is.sahne_promptlari[1], /camera pulls back\. /);
  assert.doesNotMatch(is.sahne_promptlari.join(" "), /Lira|\bcat\b|cloak|boots|whiskers|photons|molten/);
  assert.doesNotMatch(son, /insan bedeni/);
  // İstemin renk kuralı tarife sızıyor.
  const eldiven = await uret((p) => { p.karakter = "A man in his late 20s with short dark hair, a navy blue parka and bright neon orange gloves which are his single saturated color detail."; for (const x of p.sahneler) x.prompt = x.prompt.replaceAll("It walks", "He walks"); });
  assert.match(eldiven.is.karakter, /bright orange gloves$/);
  // İnsanın adı da düşer, bıyığı kalır; kedi kedidir.
  const kadin = await uret((p) => { p.karakter = "A young woman named Selin with black hair, wearing a red coat, about as tall as a horse"; for (const x of p.sahneler) x.prompt = x.prompt.replace("It walks", "Selin runs"); });
  assert.match(kadin.is.karakter, /^A young woman with black hair, wearing a red coat, man-high/);
  assert.match(kadin.is.sahne_promptlari[1], /The woman runs|the woman runs/);
  const kedi = await uret((p) => { p.karakter = "A grey cat with long white whiskers, green eyes, a torn left ear and a thin blue collar"; p.sahneler[1].prompt = `It leaps over the crate, whiskers trembling. ${p.sahneler[1].prompt}`; });
  assert.match(kedi.is.sahne_promptlari[1], /whiskers trembling/);
});

test("ejderha bedeni yalnız kahramanı ejderha olana yazılır; sahnedeki kıyas ve dökülen erimiş metal kalır", async () => {
  for (const karakter of [
    "A young woman riding a dragon, a long red wool cloak with a wide hood, brown trousers, dark braided hair and green eyes",
    "An old monk in a dark robe embroidered with a golden dragon, thin white beard, calm brown eyes and a wooden staff",
    "A Komodo dragon with grey scaly skin, a heavy tail, a scarred snout and dark eyes",
  ]) assert.equal((await uret((p) => { p.karakter = karakter; })).is.karakter, karakter);
  const { is } = await uret((p) => {
    p.sahneler[0].prompt = `It climbs the ladder, bigger than the cat, eyes on the lamp. ${p.sahneler[0].prompt}`;
    p.sahneler[1].prompt = `It tilts the crucible over the stone mold. Molten metal pours over the rim, hissing on the wet floor. The wall glows with candlelight behind it. ${p.sahneler[1].prompt}`;
  });
  assert.match(is.sahne_promptlari[0], /bigger than the cat/);
  assert.match(is.sahne_promptlari[1], /Molten metal pours over the rim/);
  assert.match(is.sahne_promptlari[1], /The wall glows with candlelight/);
});

test("konudaki hayvan sahnelerde adıyla geçmiyorsa kusurdur; başka sözcüğün içindeki hayvan adı sayılmaz", async () => {
  const KUSUR = /hikâyedeki hayvan \((\w+)\) hiçbir sahnede/;
  const son = async (konu, cumle) => (await uret((p) => { p.sahneler[1].prompt = `${cumle} ${p.sahneler[1].prompt}`; }, konu)).son;
  // Gerçek model yengeçleri "dozens of shadows", "hidden creatures" diye yazdı.
  assert.equal((await son("yavru robot yolunu kesen yengeçleri aşar", "It freezes as dozens of shadows surround it.")).match(KUSUR)?.[1], "crab");
  assert.doesNotMatch(await son("yavru robot yolunu kesen yengeçleri aşar", "It leaps over the first of the red crabs."), KUSUR);
  assert.equal((await son("robot köpek balığından kaçar", "It climbs the hull as a dark shape circles.")).match(KUSUR)?.[1], "shark");
  for (const konu of ["mağaradan yayılan ışık robotu sarsar", "robot fırtınada çadırı kurdu", "robot arkadaşını kurtarır", "robot dumanla kaplanan evden kaçar", "robot kargaşada yolunu bulur", "robot yılmadan koşar", "robot Kartalkaya'da çığdan kaçar", "robot kaplan desenli halıyı taşır"]) assert.doesNotMatch(await son(konu, "It runs."), KUSUR, konu);
  // "Develeri serbest bırakıp takip eder" konusunda yalnız "camel tracks" yazıldı, videoda tek deve yoktu (8j963kz3).
  const DEVELI = "robot develeri serbest bırakıp su kokusuna doğru takip eder";
  for (const c of ["It follows the moist camel tracks.", "It touches the tracks of the camels.", "It follows the camel's deep hoofprints."]) assert.equal((await son(DEVELI, c)).match(KUSUR)?.[1], "camel", c);
  for (const c of ["It runs behind the lead camel.", "The camel tracks the scent as it runs.", "The camel leaves deep tracks ahead of it."]) assert.doesNotMatch(await son(DEVELI, c), KUSUR, c);
  assert.doesNotMatch(await son("robot kayıp devesinin izini sürer", "It follows the camel tracks."), KUSUR);
  assert.equal((await son("robot atını nehirden geçirir", "It runs.")).match(KUSUR)?.[1], "horse");
  for (const konu of ["robot devrim yapıp yola devam eder", "robot dev adama karşı koşar", "robot suya atlar", "robot gökteki ayı izler", "robot film çeker", "Keçi yolunda yürüyen robot", "robot eşek arısı kovanını taşır", "Maymun iştahlı robot", "robot oyuncak ayısını arar", "robot deve kuşu yumurtası bulur"]) assert.doesNotMatch(await son(konu, "It runs."), KUSUR, konu);
  // Hayvanlı konuda yazarlara da söylenir, ötekinde istek uzamaz.
  const istek = async (konu) => { const b = kur({ groq: () => paket(3) }); await b.dokun(`/uret ${konu}`); return b.kayit.groq[1].messages[1].content; };
  assert.match(await istek(DEVELI), /Konudaki hayvan \(camel\) en az iki sahnede bütün bedeniyle/);
  assert.doesNotMatch(await istek("kapı"), /Konudaki hayvan/);
});

test("çöldeki kahramana yağmurluk giydirilmez; yağan, soğuk ya da konusu yağmurluk olan yerde giysi kalır", async () => {
  const COL = "Endless sand dunes under a pale sky, heat wavering above the cracked ochre sand, one round moss-covered stone door taller than a man on the right";
  const giy = async (dunya, konu = "kapı") => {
    const { is } = await uret((p) => {
      p.karakter = "A weathered nomad in his late thirties, dark brown eyes, wearing an oilskin raincoat with a wide flat collar, rubber boots and a crimson scarf";
      p.dunya = dunya;
      p.sahneler.forEach((x) => { x.prompt = x.prompt.replaceAll("It walks", "He walks").replaceAll("The robot", "The nomad"); });
      p.sahneler[1].prompt = `He runs over the sand, his raincoat flapping behind him. ${p.sahneler[1].prompt}`;
    }, konu);
    return is;
  };
  const col = await giy(COL);
  assert.match(col.karakter, /wearing a cream linen coat with a wide flat collar, leather boots and a crimson scarf/);
  assert.match(col.sahne_promptlari[1], /his linen coat flapping/);
  assert.doesNotMatch(col.sahne_promptlari.join(), /raincoat|rubber/);
  for (const [dunya, konu] of [[COL.replace("heat wavering", "cold rain falling"), "kapı"], ["A misty pine forest with one round moss-covered stone door taller than a man, warm light", "kapı"], [COL, "çölde yağmurluk giyen adam"]]) assert.match((await giy(dunya, konu)).karakter, /oilskin raincoat/, dunya);
});

test("boyu yazan montun altı anlatılmamışsa pantolon yazılır: göçebe yağmurluğun altında çıplak bacakla çizilmişti", async () => {
  const BAS = "A lean nomad man in his late thirties, deep green eyes, salt-and-pepper beard";
  const giy = async (giysi, sahne = "") => (await uret((p) => {
    p.karakter = `${BAS}, ${giysi}`;
    p.sahneler.forEach((x) => { x.prompt = x.prompt.replaceAll("It walks", "He walks").replaceAll("The robot", "The nomad"); });
    p.sahneler[1].prompt = `${sahne} ${p.sahneler[1].prompt}`;
  })).is;
  for (const [giysi, olan] of [
    ["wearing a sand-colored, knee-length linen coat with a wide collar and ankle boots", "wearing plain dark trousers, a sand-colored, knee-length linen coat with a wide collar and ankle boots"],
    ["dark leather jacket, knee-length raincoat, brown ankle boots, one crimson scarf", "dark leather jacket, knee-length raincoat, plain dark trousers, brown ankle boots, one crimson scarf"],
    ["a crimson scarf and a long wool coat", "a crimson scarf, plain dark trousers and a long wool coat"],
  ]) {
    const is = await giy(giysi);
    assert.equal(is.karakter, `${BAS}, ${olan}`);
    assert.ok(is.sahne_promptlari.every((x) => x.startsWith(is.karakter)), "bütün sahnelerde aynı tarif");
  }
  // Altı yazılmış, bacağı da örten, boyu yazmayan giysi ve altını sahnenin anlattığı kahraman olduğu gibi kalır.
  for (const [giysi, sahne] of [["wearing a knee-length cream linen coat, loose cotton trousers and ankle boots"], ["wearing a long brown robe under a long cloak"], ["wearing a blue wool jacket and ankle boots"], ["wearing a long-sleeved shirt and a crimson scarf"], ["wearing a knee-length cream linen coat and ankle boots", "Water soaks his faded blue jeans."]]) assert.equal((await giy(giysi, sahne)).karakter, `${BAS}, ${giysi}`);
  const iki = (await uret((p) => {
    p.ikinci = { ad: "the caretaker", tarif: "A gaunt bald man of seventy with sunken eyes, wearing a long black coat buttoned to the neck and white gloves" };
    p.sahneler[1].prompt = `The caretaker opens the stone door. ${p.sahneler[1].prompt}`;
  })).is;
  assert.match(iki.sahne_promptlari[1], /Second character: the caretaker, a gaunt bald man of seventy with sunken eyes, wearing plain dark trousers, a long black coat/);
});

test("bir yere varıp duran sahnede işin kendisi öne geçer; çizilemeyen yorum düşer", async () => {
  const sahne = async (metin) => (await uret((p) => { p.sahneler[2].prompt = `${metin} ${p.sahneler[2].prompt}`; })).is.sahne_promptlari[2];
  const son = await sahne("It arrives at the end of the path, where the sand gives way to a dark pool. The rust shines at its feet. It bends, cupping the clear water in its cup. The path ends at the water, a silent testament to the walkers that sensed it.");
  assert.match(son, /It bends, cupping the clear water in its cup\. At the end of the path, the sand gives way to a dark pool\./);
  assert.match(son, /The path ends at the water\./);
  assert.match(await sahne("It finally reaches the stone well. It lowers the wooden bucket into the dark."), /It lowers the wooden bucket into the dark\. It is at the stone well\./);
  // Virgülden sonra süren iş yorumla birlikte düşmez.
  assert.match(await sahne("It lifts the ring, a reminder of the old sea, and climbs the wall."), /It lifts the ring, and climbs the wall\./);
  // Uzanmak ve ayağa kalkmak varmak değildir; aynı cümlede iş yapan sahne olduğu gibi kalır.
  for (const c of ["It reaches for the rope. It pulls the rope hard.", "It reaches the door, pushing the frame open. It runs inside.", "It gets to its feet. It runs inside.", "It comes to its knees. It digs the wet sand.", "It comes to a sudden halt. It turns the lamp.", "It comes to the rescue. It pulls the rope.", "It reaches the end of its strength. It drags the crate.", "It stops at the sound of the bell. It climbs the wall.", "It reaches its arm into the gap. It pulls the lever."])  assert.ok((await sahne(c)).includes(c), c);
});

test("konunun söylediği neden sözde başka duyuya dönerse kusurdur", async () => {
  const KUSUR = /konunun söylediği neden \(koku\)/, KONU = "robot develeri bırakıp su kokusuna doğru takip eder";
  const soz = async (x, konu = KONU) => (await uret((p) => { p.sahneler[1].seslendirme = x; }, konu)).son;
  assert.match(await soz("Develerin tabanındaki sinirler nemi algılıyordu."), KUSUR);
  for (const [x, konu] of [["Deve burnuyla uzaktaki nemi algılıyordu.", KONU], ["Robot artık bir şeyler hissediyordu.", KONU], ["Bıyığındaki sinirler nemi algılıyordu.", "kapı"]]) assert.doesNotMatch(await soz(x, konu), KUSUR, x);
});

test("yüklemi özneye uymayan söz yakalanır, sağlam cümle geçer", async () => {
  const soz = async (x) => (await uret((p) => { p.sahneler[1].seslendirme = x; })).son;
  for (const x of ["Karanlıkta taş kapağı zorlayan Lira, derin çığlıklar yükseliyordu.", "Karanlıkta yürüyen yaşlı adam, uzaktan sesler geliyordu."]) assert.match(await soz(x), /yüklemi özneye uymayan/, x);
  for (const x of ["Kapıyı zorlayan Lira, karanlıkta derin çığlıklar atıyordu.", "Kapıyı zorlayan Lira'dan, derin çığlıklar yükseliyordu.", "Köprü çökerken, sisin içinden garip sesler geliyordu.", "Kaleyi kuşatan ordu, sabaha karşı geri çekiliyordu.", "Beklenen gün geldi, limana gemiler geliyordu.", "Karanlıkta, uzaktan bağıran, koşan insanlar geliyordu."]) assert.doesNotMatch(await soz(x), /yüklemi özneye/, x);
});

test("duran kahraman hareketsiz sayılır, adın içindeki fiil (dragon, building, hunter) onu hareketli göstermez", async () => {
  const son = async (cumle) => (await uret((p) => { p.sahneler[1].prompt = `${cumle} A cold wind moves over the wet stones. Medium profile shot, eye-level, slow push-in.`; })).son;
  for (const c of ["The dragon hovers above the now-open doorway.", "It waits while the old hunter sits beside it.", "It stands in front of the building.", "It waits beside the old hunter.", "It stares at the descending line, eye narrowing against the swirling snow.", "It looks upward toward the climbing rope.", "It stands upright beside the fence, paws still.", "It sits on the bench, both arms wrapped around the cap."]) assert.match(await son(c), /hareketsiz sahne/, c);
  for (const c of ["It stands and drags the stone lid aside.", "It hovers, wings flapping hard against the wind.", "It stands building a raft from logs.", "It plays the old piano while the tired hunter sits beside it.", "It stands up from the bench, holding the cap high.", "It waves its paw toward the right side of the fence, standing tall.", "It stretches its arms out wide and stands tall under the spotlight."]) assert.doesNotMatch(await son(c), /hareketsiz sahne/, c);
});

test("aynı bilgiyi iki kez veren söz kusurdur; final olmayanı, ikisi de değilse sonraki yeniden yazdırılır", async () => {
  // Yerelde yazılan dağcı hikâyesinin gerçek sözleri: ilk ikisi aynı işi söylüyor.
  const [bir, iki] = ["Dağcı, kardeşini yukarı çekmek yerine ipi buzun derinliğine gömdü!", "Kardeşi buzun altında kalmışken, genç dağcı ipi ters yöne fırlattı!"];
  const calistir = async (sozler) => {
    const p = paket(3);
    p.sahneler.forEach((x, i) => (x.seslendirme = sozler[i] || x.seslendirme));
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return { metin: b.son().text, istek: b.kayit.groq.at(-1).messages[1].content };
  };
  const ilkler = await calistir([bir, iki]);
  assert.match(ilkler.metin, /aynı bilgiyi yineleyen söz/);
  assert.match(ilkler.istek, /ters yöne fırlattı! \(TEKRAR: 1\. sözün söylediğini yineliyor/);
  assert.doesNotMatch(ilkler.istek, /derinliğine gömdü! \(/);
  assert.match((await calistir([bir, "", iki])).istek, /derinliğine gömdü! \(TEKRAR: 3\. sözün/);
  assert.doesNotMatch((await calistir([bir])).metin, /yineleyen/);
  // Soru ile cevabı olan final aynı eşyaları anar, tekrar değildir (balıkçı hikâyesinin gerçek sözleri); iki düz cümle ise tekrardır.
  const final = "Torununu halata kilitleyip kendini iskeleye bıraktı!";
  assert.doesNotMatch((await calistir(["", "O halatı bırakıp iskeleye tutunmadı, neden?", final])).metin, /yineleyen/);
  assert.match((await calistir(["", "O halatı bırakıp iskeleye hiç tutunmadı!", final])).metin, /yineleyen/);
  // Dört anlamlı sözcüğü aynı sırayla yineleyen soru ile cevap artık iki kez söylenmiş bir cümledir.
  const cevap = "Bu bisiklet, kızının ilk adımlarını kutlamak için yapılmıştı!";
  assert.match((await calistir(["", "Kızının ilk adımlarını kutlamak için bu bisikleti bitirmeli miydi?", cevap])).metin, /yineleyen/);
  assert.doesNotMatch((await calistir(["", "Bu bisikletin gidonunda neden eski bir yürüteç parçası vardı?", cevap])).metin, /yineleyen/);
  assert.match((await calistir(["O halatı bırakıp iskeleye tutunmadı, neden?", "Halatı bırakan adam iskeleye bir türlü tutunmadı!"])).metin, /yineleyen/);
});

test("kapak yazısı boş kalırsa yalnız o istenir; söz zaten düzeltiliyorsa aynı istekte gelir", async () => {
  const kapakIstegi = (g) => g.messages[1].content.includes("bu videonun kapak resmine");
  const sozIstegi = (g) => g.messages[1].content.includes('"seslendirmeler"');
  const calistir = async (p, cevap) => {
    const b = kur({ groq: (g) => (kapakIstegi(g) || sozIstegi(g) ? cevap : p) });
    await b.dokun("/uret kapı");
    return { is: b.kuyruk()[0], kapak: b.kayit.groq.filter(kapakIstegi), soz: b.kayit.groq.filter(sozIstegi) };
  };
  // 2tzx9lmn: yazar kapak vermedi, kapağa sekiz sözcüklük başlığın tamamı basıldı.
  const a = await calistir({ ...paket(3), kapak: undefined }, { kapak: "KAPIYI AÇMA!" });
  assert.equal(a.is.kapak, "KAPIYI AÇMA!");
  assert.equal(a.kapak.length, 1);
  assert.equal(a.soz.length, 0);
  assert.match(a.kapak[0].messages[1].content, /Başlık: "Ormandaki Kapı Neden Işık Saçıyor\?"/);
  assert.ok(a.kapak[0].max_tokens <= 400);
  // Yazarın verdiği elenirse de istenir. Videoyla ilgisiz ya da finali söyleyen yanıt kullanılmaz: sıradaki model denenir, hiçbiri
  // yazamazsa alan boş kalır ve kapağa başlık basılır.
  for (const kotu of ["BÜYÜK DİLEK", "KENDİ ESKİ FENERİ"]) {
    const b = await calistir({ ...paket(3), kapak: "BÜYÜK DİLEK" }, { kapak: kotu });
    assert.equal(b.is.kapak, "", kotu);
    assert.equal(b.kapak.length, 3);
  }
  // "Tandır ve Hamur": iki eşyanın adı yeniden istenir; daha iyisi gelmezse eldeki kalır. Karşılaşan iki canlı ("BEKÇİ VE KAPI") düz sayılmaz.
  const duz = await calistir({ ...paket(3), kapak: "KAPI VE IŞIK" }, { kapak: "KAPIYI AÇMA!" });
  assert.equal(duz.is.kapak, "KAPIYI AÇMA!");
  assert.equal(duz.kapak.length, 1);
  assert.equal((await calistir({ ...paket(3), kapak: "KAPI VE IŞIK" }, { kapak: "IŞIK VE KAPI" })).is.kapak, "KAPI VE IŞIK");
  assert.equal((await calistir({ ...paket(3), kapak: "BEKÇİ VE KAPI" }, {})).kapak.length, 0);
  // "Kuyu İpiyle Sürükleme" (1 Ocak 21:00 videosu) işin adıdır, yenisi istenir; "IŞIKLA OYNAMA" uyarıdır.
  assert.equal((await calistir({ ...paket(3), kapak: "Kapı Işığıyla Sürükleme" }, { kapak: "KAPIYI AÇMA!" })).is.kapak, "KAPIYI AÇMA!");
  assert.equal((await calistir({ ...paket(3), kapak: "IŞIKLA OYNAMA" }, {})).kapak.length, 0);
  // Kapağı olan paket bu isteği hiç atmaz.
  assert.equal((await calistir(paket(3), {})).kapak.length, 0);
  // "Bahçıvan söğüt dallarından küçük bir sepet örüyor" kareyi düz anlatır: yenisi istenir, kapağa dokunulmaz. Yanıt da düzse ya da finali söylüyorsa eski başlık kalır.
  const baslikIstegi = (g) => g.messages[1].content.includes("bu videonun 30-60 karakterlik yeni başlığı"), DUZ = "Yaşlı adam ormandaki paslı kapıyı açmaya çalışıyor";
  const baslikli = async (baslik, cevap) => { const b = kur({ groq: (g) => (baslikIstegi(g) ? cevap : { ...paket(3), baslik }) }); await b.dokun("/uret kapı"); return { is: b.kuyruk()[0], istek: b.kayit.groq.filter(baslikIstegi) }; };
  const yeni = await baslikli(DUZ, { baslik: "Paslı kapı neden yalnız geceleri ışık saçıyor?" });
  assert.deepEqual([yeni.is.baslik, yeni.is.kapak, yeni.istek.length], ["Paslı kapı neden yalnız geceleri ışık saçıyor?", paket(3).kapak, 1]);
  assert.doesNotMatch(yeni.istek[0].messages[1].content, /"kapak": bu videonun/);
  const kalan = await baslikli(DUZ, { baslik: "Yaşlı adam ormandaki kapıyı omzuyla itiyor" });
  assert.match(kalan.is.baslik, /kapıyı açmaya çalışıyor$/i);
  assert.equal((await baslikli("Herkes kaçarken yaşlı adam paslı kapıya koşuyor", {})).istek.length, 0);
  // Söz yeniden yazılıyorsa kapak da aynı istekte istenir, ayrıca istek atılmaz.
  const kisa = { ...paket(3), kapak: undefined };
  kisa.sahneler = kisa.sahneler.map((x, i) => ({ ...x, seslendirme: ["Merdiven dönüyor, ama durmak lüks değil.", "Su kapıya kadar geldi ve fener söndü.", "Rüzgâr camı kırdı, geriye mum kaldı."][i] }));
  const iyi = ["Dev dalga geliyor ve bu feneri tek başıma yakmak zorundayım!", "Paslı kapı omzumun altında inliyor, peki arkamdaki su bekler mi?", "Islak merdivende ayağım kayıyor ama durmaya hiç vaktim yok."];
  const c = await calistir(kisa, { baslik: kisa.baslik, seslendirmeler: iyi, kapak: "KAPIYA SU GELDİ" });
  assert.match(c.soz[0].messages[1].content, /kapak yazısı yok/);
  assert.equal(c.is.kapak, "KAPIYA SU GELDİ");
  assert.deepEqual(c.is.seslendirmeler, iyi);
  assert.equal(c.kapak.length, 0);
});

test("başka yerde geçen sahnede ana mekânın kapısı ve adı yazılmayan şey kusurdur; denizdeki sahneye kumsal eklenmez", async () => {
  // Yerelde yazılan fener ve kaplumbağa senaryolarında görülenler.
  const sahnede = (yer, cumle, dunya) => uret((p) => { if (dunya) p.dunya = dunya; Object.assign(p.sahneler[1], { yer, prompt: `${cumle} ${p.sahneler[1].prompt}` }); });
  const ODA = "Inside a small round lantern room, tall panes in iron frames, one massive glass lens";
  assert.match((await sahnede(ODA, "It stumbles back as the stone door bursts inward.")).son, /ana mekânın eşyasını kullanıyor/);
  for (const [yer, cumle] of [[ODA, "It stumbles back as the iron window bursts inward."], ["", "It stumbles back as the stone door bursts inward."], ["Elsewhere, on the muddy path just outside the hill, wet grass all around", "It pushes the stone door shut."]])
    assert.doesNotMatch((await sahnede(yer, cumle)).son, /ana mekânın eşyasını/, `${yer} ${cumle}`);
  assert.match((await sahnede("", "It runs into a hard surface.")).son, /ne olduğu yazılmamış/);
  assert.doesNotMatch((await sahnede("", "It runs into a heavy grey driftwood log on the hard sand surface.")).son, /ne olduğu yazılmamış/);
  assert.doesNotMatch((await sahnede("", "It runs to the grey rocks, which form a solid barrier against the wind.")).son, /ne olduğu yazılmamış/);
  for (const cumle of ["It pushes a massive barrier of fallen logs aside.", "It pulls a sharp object, a broken glass shard, from the mud."]) assert.doesNotMatch((await sahnede("", cumle)).son, /ne olduğu yazılmamış/, cumle);
  const deniz = await sahnede("Elsewhere, out in the silver waves below the beach", "It dives through a wave.", "A vast moonlit sandy beach under a dark navy night sky. The ocean waves lie on the left, the dark dunes stand on the right.");
  assert.match(deniz.is.sahne_promptlari[1], /below the beach, under a dark navy night sky\./);
});

test("ağır çekim ve hızlandırma sözü sahneden çıkar, konu isterse kalır", async () => {
  // Yerelde yazılan finalin gerçek kamera cümlesi: "Close-up of the splashing water, high-speed camera, tracking the spray."
  const sahne = async (cumle, konu) => (await uret((p) => { p.sahneler[1].prompt = `${p.sahneler[1].prompt} ${cumle}`; }, konu)).is.sahne_promptlari[1];
  for (const [once, sonra] of [["Water splashes over the stones, captured in ultra slow-motion.", /Water splashes over the stones\./], ["In slow motion, the drops scatter over the moss.", /The drops scatter over the moss\./]]) {
    const x = await sahne(once);
    assert.match(x, sonra);
    assert.doesNotMatch(x, /slow-?\s?motion/i);
  }
  assert.match(await sahne("High-speed camera, tracking the spray as it leaps."), /\. Tracking the spray as it leaps\./);
  assert.doesNotMatch(await sahne("The scene is filmed in slow motion."), /The scene is/);
  assert.match(await sahne("A time-lapse of the clouds rolls behind the pines."), /\. The clouds rolls? behind the pines\./);
  for (const c of ["Slow motion.", "The slow-motion effect stretches the drops.", "High-speed camera, 35mm lens at eye level, tracking it."]) assert.doesNotMatch(await sahne(c), /\.\s*[.,]|slow[- ]motion|high-speed|stretches/i, c);
  assert.match(await sahne("A high-speed train passes behind the trees."), /high-speed train/);
  assert.match(await sahne("Water splashes in slow motion."), /Water splashes\./);
  assert.match(await sahne("Water splashes in slow motion.", "Ağır çekim su damlası"), /in slow motion/);
});

test("tilki senaryosu: uğruna koşulan anne görünür, final ana mekânda kalır, donuk açılış ve tarife sızan talimat yakalanır", async () => {
  // Yerelde yazılan senaryonun gerçek konusu ve cümleleri.
  const TILKI = "A small fox kit with soft ginger fur, tiny white-tipped paws, large amber eyes and a bushy tail with a white tip";
  const DUNYA = "The dried riverbed is a vast expanse of cracked ochre mud and jagged grey stones. The last small puddle of murky water lies on the left, a cluster of withered grey shrubs stands on the right under a pale hazy gold sky at midday";
  const calistir = (degistir, konu) => uret((p) => { p.karakter = TILKI; p.dunya = DUNYA; degistir(p); }, konu);
  const ANNELI = "Küçük tilki, kuruyan nehir yatağındaki son su birikintisine annesine su taşımak için yarışır";
  assert.match((await calistir(() => {}, ANNELI)).son, /konudaki kişi \(mother\) hiçbir sahnede görünmüyor/);
  // Model anneyi "ikinci" alanında tarif etti ama hiçbir sahneye koymadı.
  const ANNE = { ad: "the mother fox", tarif: "An adult fox with faded orange fur, heavy eyelids and a weary posture, a torn left ear and a grey muzzle" };
  assert.match((await calistir((p) => { p.ikinci = ANNE; }, ANNELI)).son, /konudaki kişi \(mother\)/);
  assert.doesNotMatch((await calistir((p) => { p.ikinci = ANNE; p.sahneler[2].prompt = `It drags the leaf to the mother fox. ${p.sahneler[2].prompt}`; }, ANNELI)).son, /konudaki kişi/);
  assert.doesNotMatch((await calistir((p) => { p.sahneler[2].prompt = `It runs to the adult vixen lying in the shade. ${p.sahneler[2].prompt}`; }, ANNELI)).son, /konudaki kişi/);
  for (const konu of ["Küçük kız annesinin mektubunu fırtınada taşır", "Adam ölen babasına verdiği sözü tutar", "Kızını kaybeden saatçi kuleye tırmanır", "Babası kaptan olan kız dümene geçer", "Genç anne yangında kapıyı kırar"]) assert.doesNotMatch((await uret(() => {}, konu)).son, /konudaki kişi/, konu);

  // Yer alanı suyun geldiği yeri anlatıyor, sahne ise ana mekânda: finalde nehir yatağı kaybolmaz. Uzaktan görünen ana mekân sayılmaz.
  const son = async (cumle, yer) => (await calistir((p) => { p.sahneler[2].yer = yer; p.sahneler[2].prompt = `${p.sahneler[2].prompt} ${cumle}`; })).is.sahne_promptlari[2];
  assert.match(await son("The riverbed is now transformed by the sudden spring.", "Elsewhere, in the cool wet mud beneath the surface"), /The dried riverbed is a vast expanse/);
  assert.doesNotMatch(await son("The riverbed is a thin line far below.", "Elsewhere, high above the clouds in the open sky"), /The dried riverbed is a vast expanse/);

  // Kapalı yere dolan su sahneyi dışarı taşımaz: oda çizilmeye devam eder.
  const oda = await son("The riverbed floods the cabin and lifts the barrels.", "Inside a small wooden cabin with a cast-iron stove and stacked barrels");
  assert.match(oda, /small wooden cabin with a cast-iron stove/);
  assert.doesNotMatch((await calistir((p) => { p.sahneler[2].prompt = `It runs to a huge old fox lying in the shade. ${p.sahneler[2].prompt}`; }, ANNELI)).son, /konudaki kişi/);

  for (const c of ["It lies motionless, but the sand beneath its belly begins to vibrate and ripple rhythmically.", "It freezes as dozens of shadows emerge from the dunes, surrounding it from all sides."])
    assert.match((await calistir((p) => { p.sahneler[1].prompt = `${c} Fine dust hangs in the hot air over the cracked mud. Medium profile shot, eye-level, slow push-in.`; })).son, /hareketsiz sahne/, c);
  assert.doesNotMatch((await calistir((p) => { p.sahneler[1].prompt = `It halts the tipping leaf with both paws. ${p.sahneler[1].prompt}`; })).son, /hareketsiz sahne/);
  assert.doesNotMatch((await calistir((p) => { p.sahneler[1].prompt = `It pauses, then drags the leaf over the stones. ${p.sahneler[1].prompt}`; })).son, /hareketsiz sahne/);

  const { is } = await calistir((p) => { p.karakter = `${TILKI}, a cyan silk scarf tied around its neck, providing the only saturated color in the dusty environment`; });
  assert.match(is.sahne_promptlari[0], /a cyan silk scarf tied around its neck\. /);
  assert.doesNotMatch(is.sahne_promptlari[0], /providing|saturated/);
});

test("kahraman hedefin dünyada yazıldığı yana gider", async () => {
  // Yerelde yazılan dağcı senaryosu: mağara ağzı sağda, ip "from right to left toward the dark cavern entrance" savruluyordu.
  const DUNYA = "A jagged ice field of translucent blue ice and hard packed white snow, a massive snow overhang and tall ice towers on the left, the dark cavern entrance stands on the right. Freezing wind stirs fine snow dust on the ground at dusk";
  const sahne = async (cumle, dunya = DUNYA) => (await uret((p) => {
    p.dunya = dunya;
    p.sahneler[1].prompt = `${cumle} ${p.sahneler[1].prompt}`;
  })).is.sahne_promptlari[1];
  assert.match(await sahne("It drags the rope from right to left toward the dark cavern entrance."), /from left to right toward the dark cavern entrance/);
  assert.match(await sahne("It runs toward the massive snow overhang, moving from left to right."), /toward the massive snow overhang, moving from right to left/);
  // "Against the column", "into the entrance's crack": itilen, içine sokulan yer de hedeftir.
  assert.match(await sahne("It heaves its weight against the massive snow overhang from left to right."), /against the massive snow overhang from right to left/);
  assert.match(await sahne("It pushes the pole into the entrance's crack from right to left."), /into the entrance's crack from left to right/);
  assert.match(await sahne("It leans against the frozen crate from right to left."), /against the frozen crate from right to left/);
  // Doğru yön, yanı yazılmamış hedef ve iki yanda birden geçen hedef olduğu gibi kalır.
  assert.match(await sahne("It drags the rope from left to right toward the dark cavern entrance."), /from left to right toward the dark cavern entrance/);
  assert.match(await sahne("It walks from right to left toward the frozen lake."), /from right to left toward the frozen lake/);
  assert.match(await sahne("It walks from right to left toward the ice.", DUNYA.replace("the dark cavern", "blue ice around the dark cavern")), /from right to left toward the ice/);
  // İki yanda aynı addan varsa hedef sıfatıyla aranır.
  const LIMAN = "A stone harbor under grey sky, a red boat on the left and a blue boat on the right. Rain falls on the wet planks at dusk";
  assert.match(await sahne("It walks from left to right toward the red boat.", LIMAN), /from right to left toward the red boat/);
  assert.match(await sahne("It walks from left to right toward the boat.", LIMAN), /from left to right toward the boat/);
});

test("sabit tarifte duygu kalmaz: kurtarılan kişi finalde de dehşet içinde çizilmez", async () => {
  const calistir = async (karakter, tarif) => (await uret((p) => {
    p.karakter = karakter;
    p.ikinci = { ad: "the younger brother", tarif };
    p.sahneler.forEach((x) => (x.prompt = x.prompt.replaceAll("It walks", "He walks")));
    p.sahneler[1].prompt = `He pulls the younger brother up by the hand. ${p.sahneler[1].prompt}`;
  })).is.sahne_promptlari[1];
  const ERKEK = "A man in his late 20s with short messy dark hair, a heavy navy blue parka and bright orange gloves";
  const x = await calistir(ERKEK, "a teenage boy, pale face, wide terrified eyes, wearing a thick cream wool sweater and a dark blue puffer jacket");
  assert.match(x, /Second character: the younger brother, a teenage boy, pale face, wearing a thick cream wool sweater/);
  // Göz rengi, yara izi ve kıyafet durur; duygu bildiren ad ve sıfat gider.
  const y = await calistir("A frightened old man with sad brown eyes, a determined face, a grey beard, a scar on his cheek and a long green wool coat", "an anxious teenage boy with terrified eyes and a yellow raincoat, long braided hair and black boots");
  assert.match(y, /An old man with brown eyes, a grey beard, a scar on his left cheek, plain dark trousers and a long green wool coat/);
  assert.match(y, /the younger brother, a teenage boy with a yellow raincoat, long braided hair/);
  // Yüzün adı "and" ya da virgül önünde de boşta kalmaz, isli yüz durur.
  const z = await calistir("A woman with a haunted look, short grey hair, a scar on her cheek and a long green wool coat", "a teenage boy with a pale face, wide terrified eyes and a torn blue jacket, long braided hair and black boots");
  assert.match(z, /A woman with short grey hair, a scar on her left cheek/);
  assert.match(z, /a teenage boy with a pale face and a torn blue jacket/);
  assert.match(await calistir("A blacksmith with hopeful, wide brown eyes, face and hands covered in soot, a leather apron and a grey beard", "a teenage boy, pale face, wearing a thick cream wool sweater"), /A blacksmith with wide brown eyes, face and hands covered in soot/);
  assert.match(await calistir("A woman, her eyes wide and terrified, her face streaked with rain, a red wool coat, black boots and a grey scarf", "a teenage boy, pale face, wearing a thick cream wool sweater"), /A woman, her face streaked with rain, a red wool coat/);
  // Merak ve şaşkınlık da geçicidir: sabit kalınca çırak bütün filmde gözlerini belertir.
  assert.match(await calistir(ERKEK, "a teenager with messy brown hair, wide curious eyes, wearing a tan linen tunic and dark brown breeches"), /a teenager with messy brown hair, wearing a tan linen tunic/);
  // Duygusu çıkınca kişiyi anlatmayacak kadar kısalan tarif olduğu gibi kalır.
  assert.match(await calistir(ERKEK, "a desperate, exhausted sailor, wide and fearful eyes, soaked blue jacket"), /the younger brother, a desperate, exhausted sailor/);
});

test("ikinci kişinin gözü kahramana yazılmaz, yalnız onun göründüğü sahne kusurdur", async () => {
  // Yerelde yazılan dağcı senaryosu: "His wide terrified eyes" öne alınınca kardeşin korkusu dağcının yüzüne geçti.
  const cumle = "The younger brother looks upward from the darkness toward the climbing rope. His wide terrified eyes search the ceiling, face pale and trembling.";
  const calistir = (ikinci, metin) => uret((p) => {
    p.karakter = "A man in his late 20s with short messy dark hair, tanned skin, a heavy navy blue parka and bright orange gloves";
    p.ikinci = ikinci;
    p.sahneler.forEach((x) => (x.prompt = x.prompt.replaceAll("It walks", "He walks")));
    p.sahneler[1].prompt = `${metin} The ice walls press in closely around them while fine snow drifts through the dim blue light above. Close-up shot, 85mm lens, eye-level.`;
  });
  const KARDES = { ad: "the younger brother", tarif: "a teenage boy with a pale face, short brown hair and a thick cream wool sweater" };
  const x = await calistir(KARDES, cumle);
  assert.match(x.son, /kahramanın eylemi olmayan sahne/);
  assert.match(x.is.sahne_promptlari[1], /The younger brother looks upward[^.]*\. His wide terrified eyes/);
  // Zamir öteki cinstense ya da cümle kahramanla açılıyorsa sahne kahramanındır.
  assert.doesNotMatch((await calistir({ ad: "the younger sister", tarif: "a teenage girl with a pale face, long brown hair and a thick cream wool sweater" }, "The younger sister looks upward toward the climbing rope. He pulls her up with both hands.")).son, /kahramanın eylemi olmayan/);
  assert.doesNotMatch((await calistir(KARDES, "He grabs the younger brother by the collar. His boots slide on the ice.")).son, /kahramanın eylemi olmayan/);
});

test("iki sözde birden geçen dolgu sözcük kusurdur, tek yerde geçen değildir", async () => {
  // 2tzx9lmn işinin gerçek sözleri: kısa cümle bilgiyle değil "gerçekten" ve "tamamen" ile uzatılmış.
  const soz = async (...x) => (await uret((p) => { x.forEach((y, i) => (p.sahneler[i].seslendirme = y)); })).son;
  assert.match(await soz("Bu çatlak sesi, mağaranın derinlerini gerçekten sarsıyor mu?", "İçeriden yükselen ışık, duvarları alev gibi tamamen yakıyor!"), /dolgu sözcükle uzatılmış söz/);
  assert.doesNotMatch(await soz("Köprü arkasında tamamen çöktü, geri dönüş artık yok!"), /dolgu sözcük/);
});

test("süs zarfı, hep aynı adla başlama ve kahramana sorulan soru kusurdur (bipddbg3'ün gerçek sözleri)", async () => {
  const soz = async (...x) => (await uret((p) => { p.kurgu = { ...p.kurgu, kahraman: "taş ustası Kemal" }; x.forEach((y, i) => (p.sahneler[i].seslendirme = y)); })).son;
  const uc = await soz("Kemal, keçiyi geçirecek kalasını güçlü bir şekilde kararlılıkla uzattı!", "Kemal, kalası sallanırken keçinin adımları güvenli olacak mı?", "Kemal, torununu kucağına alarak keçinin yanına güvenle ulaştı!");
  assert.match(uc, /süs zarfıyla uzatan söz/);
  assert.match(uc, /bütün sözler aynı sözcükle başlıyor/);
  assert.match(uc, /soruyu kahramana soruyor/);
  const iyi = await soz("Kemal, kalası karanlık basmadan yetiştirebilecek mi?", "Keçi ilk adımı dikkatle attı, ip gerildi!", "Kemal kalası geri çekti, çünkü kurt izleri çukurun kenarındaydı.");
  for (const r of [/süs zarfı/, /aynı sözcükle/, /kahramana soruyor/]) assert.doesNotMatch(iyi, r);
});

test("ikinci kişi geçtiği her sahnede aynı tek cümleyle, yer ile eylemin arasında yazılır; tarifi yoksa kusurdur", async () => {
  const cocuklu = (p) => {
    p.karakter = KARTAL;
    for (const i of [1, 2]) p.sahneler[i].prompt = `It lands beside the shepherd boy and he grips its feathers with both hands. ${p.sahneler[i].prompt}`;
  };
  assert.match((await uret(cocuklu)).son, /ikinci kişi var/);
  const { son, is } = await uret((p) => { cocuklu(p); p.ikinci = COBAN; });
  assert.doesNotMatch(son, /⚠️/);
  const cumle = "Second character: the shepherd boy, a ten-year-old with short black hair, a brown wool tunic, grey trousers and rope sandals.";
  assert.ok(!is.sahne_promptlari[0].includes("Second character"));
  for (const i of [1, 2]) assert.ok(is.sahne_promptlari[i].includes(`deep green shadows. ${cumle} It lands beside`), is.sahne_promptlari[i]);

  const adam = "A 70-year-old fisherman with a grey beard, rough hands, a yellow raincoat and a small dog badge";
  const insanli = (cumle2) => (p) => { p.karakter = adam; for (const s of p.sahneler) s.prompt = s.prompt.replaceAll("It walks", "He walks"); p.sahneler[1].prompt = `${cumle2} ${p.sahneler[1].prompt}`; };
  assert.doesNotMatch((await uret(insanli("The old man pulls the rope past a faded photograph of a girl."))).son, /⚠️/);
  assert.match((await uret(insanli("He pulls the girl out of the water."))).son, /ikinci kişi var/);
});

test("hayvana el işi yaptırılmaz; bir sahnede tek çekim ölçeği kalır", async () => {
  const kartalli = (metin) => (p) => { p.karakter = KARTAL; p.ikinci = COBAN; p.sahneler[1].prompt = `${metin} ${p.sahneler[1].prompt}`; };
  assert.match((await uret(kartalli("The eagle gently places the boy on a ledge, its talons releasing him."))).son, /el işi/);
  for (const metin of [
    "The eagle lands on a flat stone ledge and folds its wings beside the boy.",
    "The eagle lowers its head while the shepherd boy hugs its neck.",
    "The eagle lands hard as the old bridge gives way.",
    "The eagle swoops down, its talons touching the ledge beside the boy.",
    "The eagle turns and touches the frayed rope with its curved beak.",
  ]) assert.doesNotMatch((await uret(kartalli(metin))).son, /⚠️/, metin);
  // Gerçek çizimde kuşun göğsünden üçüncü bir kol çıktı.
  for (const metin of ["The eagle leans in, touching the boy on the shoulder.", "The eagle steadies the boy as the bridge sways."]) assert.match((await uret(kartalli(metin))).son, /el işi/, metin);

  const cekim = (ilk, ek) => (p) => { p.sahneler[1].prompt = `${ilk} ${p.sahneler[1].prompt} ${ek}`; };
  const { son, is } = await uret(cekim("It climbs over the wet stones.", "Close-up of the glowing amber eye. An over-the-shoulder tracking shot follows it."));
  assert.doesNotMatch(son, /⚠️/);
  assert.doesNotMatch(is.sahne_promptlari[1], /Close-up/);
  assert.match(is.sahne_promptlari[1], /over-the-shoulder tracking shot follows it/);
  // Ölçeği eylem cümlesi söylüyorsa kameranınki çıkar, hareketi kalır. Sözcük ayrılamıyorsa kusur yazılır.
  const eylemli = await uret((p) => { p.sahneler[1].prompt = `Close-up of the eye as it climbs over the stones. ${p.sahneler[1].prompt} An over-the-shoulder tracking shot follows it.`; });
  assert.doesNotMatch(eylemli.son, /⚠️/);
  assert.match(eylemli.is.sahne_promptlari[1], /Close-up of the eye as it climbs over the stones\.[\s\S]*\. A tracking shot follows it\./);
  assert.match((await uret(cekim("A wide shot of the robot as it climbs over the stones.", "Close-up on its eye."))).son, /iki ayrı çekim/);

  // Omuz üstü çekim arkadandır: önden geri çekilen kamera ya da kameraya koşan kahraman boydan çekilir.
  const kamera = async (ilk, son) => (await uret(cekim(ilk, son))).is.sahne_promptlari[1];
  assert.match(await kamera("It runs up the wet steps.", "Over-the-shoulder tracking shot, 35mm lens, eye-level, moving back in front of it at running speed."), /Full-body tracking shot, 35mm lens, eye-level, moving back in front of it/);
  assert.match(await kamera("It runs straight toward the camera.", "An over-the-shoulder shot, 35mm lens."), /A full-body shot, 35mm lens/);
  assert.match(await kamera("It runs up the wet steps.", "Over-the-shoulder tracking shot, 35mm lens, focus on the lamp ahead."), /Over-the-shoulder tracking shot, 35mm lens, focus on the lamp ahead/);
  // Çekim planındaki örnek ad promptta kalmaz.
  assert.match(await kamera("It turns the brass key.", "Close-up of the work being done, 85mm lens, push-in."), /Close-up, 85mm lens, push-in/);
});

test("robot mühendisi videosu: kusurlu paket modelleri tüketmez, her düzeltme turunun kendi modeli kalır", async () => {
  const p = paket(3);
  p.sahneler[1].seslendirme = "Karanlık şehrin en yüksek kulesinden aşağıya düşerken Selin son bir kez elini uzatıp eski panoya dokunmaya çalıştı.";
  const b = kur({ groq: () => p });
  await b.dokun("/uret kapı");
  // Hikâye 120b, görüntü qwen, editör 20b; söz düzeltmesi 120b'nin kalan hakkına sığan kısa istektir.
  assert.deepEqual(b.kayit.groq.slice(0, 4).map((g) => g.model), ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b", "openai/gpt-oss-120b"]);
  assert.match(b.kayit.groq[1].messages[1].content, /Hikâye:/);
  assert.match(b.kayit.groq[2].messages[1].content, /uzun seslendirme/);
  assert.match(b.kayit.groq[3].messages[1].content, /"seslendirmeler"/);
  const is = b.kuyruk()[0];
  assert.deepEqual(is.kusurlar, ["uzun seslendirme"]);
  assert.match(is.ai_izi, /gpt-oss-120b .*tamam; qwen3/);
});

test("robot mühendisi videosu: uzun tarif, vakit ve robotta ter AI'sız onarılır", async () => {
  const { son, is } = await uret((p) => {
    p.karakter = "A slim young android woman with smooth white ceramic skin, short black hair and bright blue eyes, a long red cotton scarf around her neck, a fitted dark grey sleeveless vest with a small badge, dark cargo trousers with worn knee pads, heavy black boots with scuffed toes, a round yellow light on each shoulder, a thin silver cable wrapped around her left wrist";
    p.dunya = "A flat concrete rooftop high over a dense city, cracked grey tiles with shallow puddles, a rusty waist-high iron railing along the edge, one tall steel control panel with a cracked glass dial, a row of old ventilation pipes with peeling paint, a narrow metal ladder with bent rungs, the pale walls of the stair tower covered in faded posters, a dark cloudy night with cold blue moonlight";
    p.nesne = "the control panel";
    for (const s of p.sahneler) s.prompt = `She grabs the control panel and pulls the lever. Sweat runs down her cheek. Morning light warms the tiles. ${s.prompt.replaceAll("It walks", "She walks")}`;
  });
  assert.doesNotMatch(son, /⚠️/);
  const [ilk] = is.sahne_promptlari;
  assert.ok(is.karakter.split(" ").length <= 66 && /^A slim young android woman/.test(is.karakter));
  assert.match(ilk, /one tall steel control panel/);
  assert.match(ilk, /cold blue moonlight/);
  assert.doesNotMatch(ilk, /Sweat|Morning|skin pores/);
});

test("robot mühendisi videosunun gerçek metni AI'sız onarılır, hiçbir cümle ortasından kesilmez", async () => {
  const karakter = "Selin is a twenty-five-year-old female android with a slim, agile body and matte white ceramic skin. Her face features soft, expressive blue eyes and a small, rounded nose. Her hair is short, sleek black synthetic fiber that moves fluidly. She wears a fitted, dark grey engineer jumpsuit with reinforced joints and a single glowing yellow core on her chest. A worn, red scarf is tied tightly around her neck, fluttering in the wind. Her hands are dexterous mechanical appendages with segmented fingers.";
  const dunya = "The scene takes place on the flat, concrete rooftop of a high-rise building in a futuristic city. The ground is cracked, stained with oil and rainwater, bordered by low rusted metal railings. In the background, a sprawling metropolis stretches out, its skyscrapers silhouetted against the sky. It is twilight, with a heavy, overcast sky in deep indigo and purple hues. The air is thick with static electricity and faint, glowing dust particles. The primary light source is the dim, emergency red glow from the city below and the soft, ambient blue moonlight filtering through the clouds.";
  const sahneler = [
    "Selin dives from the rooftop edge, her body streamlined against the falling air, arms tucked close to save energy for the final push. Her red scarf trails violently behind her, whipping against the wind as she accelerates, her black synthetic hair flattening against her skull. The camera tracks her descent in a dynamic over-the-shoulder shot, emphasizing the height and the speed of her fall.",
    "Selin extends her mechanical hand, fingers splayed wide, reaching for the glowing interface on the rooftop structure she is passing. Her expression is one of intense concentration, jaw tight, eyes narrowed against the rushing wind. The camera pushes in slowly on her face, capturing the sweat and dust on her skin.",
    "Selin's finger presses the central button, and a shockwave of light ripples out from the panel, illuminating her face in a warm gold. Her eyes widen in surprise, the tension in her shoulders releasing as the city below begins to glow. The camera pulls back to a waist-up medium shot, showing her suspended in the air, surrounded by the awakening city.",
  ];
  const { son, is } = await uret((p) => {
    Object.assign(p, { karakter, dunya, tarz: "anime" });
    sahneler.forEach((x, i) => { p.sahneler[i].prompt = x; });
  });
  assert.doesNotMatch(son, /⚠️/);
  const cumleler = (x) => x.split(/(?<=[.!?])\s+(?=[A-Z])/).map((c) => c.replace(/\.$/, ""));
  // Kalan her cümle özgün bir cümlenin başından başlar.
  for (const c of cumleler(is.karakter)) assert.ok(cumleler(karakter).some((x) => x.startsWith(c)), c);
  assert.match(is.karakter, /Her hair is short, sleek black synthetic fiber\. She wears a fitted, dark grey engineer jumpsuit/);
  assert.match(is.karakter, /A worn, red scarf is tied tightly around her neck$/);
  for (const p of is.sahne_promptlari) {
    assert.match(p, /Open air high above the streets of a city/);
    assert.match(p, /It is twilight/);
    assert.doesNotMatch(p, /electricity and faint\./);
    assert.match(p, /ambient blue light filtering/);
    assert.doesNotMatch(p, /flat, concrete rooftop|moonlight|sweat/);
  }
  assert.match(is.sahne_promptlari[1], /slowly on her face\./);
});

test("banka kartı videosu: etiket listesi, kahramansız başlangıç, koku, ses ve tarifte olmayan palto onarılır", async () => {
  const adam = (p) => {
    p.karakter = "male, mid-30s, 180 cm, lean build, short black hair, light stubble, wears a worn grey work shirt and faded blue jeans";
    for (const s of p.sahneler) s.prompt = s.prompt.replaceAll("It walks", "He walks");
  };
  const { son, is } = await uret((p) => {
    adam(p);
    p.sahneler[1].prompt = `Rain intensifies outside. His coat soaked, he leans on the table, a subtle scent of wet cement around him. The sound of distant traffic fades. ${p.sahneler[1].prompt}`;
  });
  assert.doesNotMatch(son, /⚠️/);
  assert.match(is.karakter, /^A man in his mid-30s, lean build/);
  const iki = is.sahne_promptlari[1];
  assert.match(iki, /green shadows\. His outfit soaked, he leans on the table\. Rain intensifies outside\./);
  assert.doesNotMatch(iki, /coat|scent|traffic/);
  assert.match(is.sahne_promptlari[0], /visible skin pores/);

  const ek = ", short black hair, light brown eyes, a grey cotton shirt and faded blue jeans";
  for (const [tarif, beklenen] of [
    ["Male child, 8 years old", "A boy, 8 years old"],
    ["Female teenager, slim build", "A teenage girl, slim build"],
    ["Male protagonist, late 40s", "A man in his late 40s"],
    ["Female elder, slim build", "An elderly woman, slim build"],
    ["Male slender, 180 cm", "A man, slender"], // boy ölçüsü çizilmez
    ["Female soldier, early 30s", "A woman working as a soldier in her early 30s"],
    ["A man in his 10, slim build, tan skin", "A boy, 10 years old, slim build, tan skin"], ["A young woman in her 12 years, pale skin", "A 12-year-old girl, pale skin"], ["A man in his 45, lean build", "A man, 45 years old, lean build"], ["A man in his 40s, lean build", "A man in his 40s, lean build"], ["A boy in his teens, lean build", "A boy in his teens, lean build"],
    ["Male lion, golden mane", "A male lion, golden mane"],
    ["Female android, white ceramic skin", "A female android, white ceramic skin"],
  ]) assert.equal((await uret((p) => { p.karakter = tarif + ek; })).is.karakter, beklenen + (/lion/.test(tarif) ? ek.replace(/, a grey cotton shirt.*/, "") : ek)); // hayvana giysi yazılmaz
  // "the man's face" özne değildir; bağıran kahramanın kendi sesi görünen bir eylemdir.
  const gecis = await uret((p) => {
    adam(p);
    p.karakter = p.karakter.replace("male,", "Male engineer,");
    p.sahneler[1].prompt = `The bulb flickers twice over the man's shocked face. He shields his eyes. ${p.sahneler[1].prompt}`;
    p.sahneler[2].prompt = `Her voice cracks as he shouts at the crew. ${p.sahneler[2].prompt}`;
  });
  assert.match(gecis.is.karakter, /^A man working as an engineer in his mid-30s, lean build/);
  assert.match(gecis.is.sahne_promptlari[1], /green shadows\. He shields his eyes\. The bulb/);
  assert.match(gecis.is.sahne_promptlari[2], /green shadows\. Her voice cracks/);
  assert.doesNotMatch(gecis.son, /⚠️/);
  assert.match((await uret((p) => { adam(p); p.sahneler[1].prompt = "The card suddenly glows. " + "Warm lantern light rolls over the wet leaves and mossy stones while the mist drifts. ".repeat(8); })).son, /eylemi olmayan/);
  assert.match((await uret((p) => { adam(p); p.sahneler[1].prompt = `He turns the card over, 28,000 TL printed on it. ${p.sahneler[1].prompt}`; })).son, /okunacak yazı/);
  assert.match((await uret((p) => { p.baslik = "Düşen Banka Kartı 28.000 TL'yi 8 TL'ye Çevirdi!"; })).son, /sonucu baştan/);
});

test("sabit yorum özdeyişle açılmaz, kendi sorusu kalır", async () => {
  const yorum = async (metin) => (await uret((p) => { p.ilk_yorum = metin; })).is.ilk_yorum;
  assert.equal(await yorum("Bazen en büyük hazine, bir dosta ait olan tek hatıradır. Sizce kapının arkasında başka ne var?"), "Sizce kapının arkasında başka ne var?");
  assert.equal(await yorum("Gerçek sevgi, en değerli olanından vazgeçebilmektir. Sizce feneri kim yaktı?"), "Sizce feneri kim yaktı?");
  // Soru gelmiyorsa ya da ilk cümle filmin kendisini anlatıyorsa yorum olduğu gibi kalır.
  for (const x of ["Bazen en küçük fener bütün kıyıyı aydınlatır.", "Bekçinin o fenere sarılması beni çok etkiledi. Sizce kapıyı kim çaldı?", "Bazı kapılar neden dışarı açılır? Siz ne dersiniz?", "Bazen en büyük hazine bir hatıradır. Ya siz?"]) assert.equal(await yorum(x), x);
});

test("kapak yazısı videonun kendi sözcüğünü taşımıyorsa kullanılmaz; bozuk aktarma cümlesi yakalanır", async () => {
  assert.equal((await uret((p) => { p.kapak = "BÜYÜK DİLEK"; })).is.kapak, "");
  assert.equal((await uret((p) => { p.kapak = "KAPIYI AÇMA!"; })).is.kapak, "KAPIYI AÇMA!");
  // 86 kapağın 27'si "... SIRRI" diyordu: yeri söyleyen soruya çevrilir, sıfatı atılır, ötekiler yeniden istenir. Adı benzeyen söz serbesttir.
  for (const [ham, son] of [["KAPININ ALTINDAKİ SIR", "KAPININ ALTINDA NE VAR?"], ["KAPININ İÇİNDEKİ로", "KAPININ İÇİNDE NE VAR?"], ["KAPININ ARDINDAKİ", "KAPININ ARDINDA NE VAR?"], ["Kapının Altındaki Büyük Sır", "Kapının Altında Ne Var?"], ["GİZEMLİ PASLI KAPI", "PASLI KAPI"], ["KAPININ SIRRI", ""], ["KAPIDAKİ BÜYÜK MÜCADELE", ""], ["KAPIYI AÇAN UMUT", ""], ["SIRTINDA PASLI KAPI", "SIRTINDA PASLI KAPI"]])
    assert.equal((await uret((p) => { p.kapak = ham; })).is.kapak, son, ham);
  // 319. deneme: konu "sürtünür" derken kapak "SÜRÜNÜYOR" diyordu. Filmde geçen sözcüğe harf eklenmez, adı benzeyen sözcük değişmez.
  const soran = async (soz, kapak) => (await uret((p) => { p.sahneler[1].seslendirme = soz; p.kapak = kapak; })).is.kapak;
  assert.equal(await soran("Kapı her gece duvara sürtünür ve ses çıkarır.", "KAPI NEDEN SÜRÜNÜYOR?"), "KAPI NEDEN SÜRTÜNÜYOR?");
  assert.equal(await soran("Kapı duvara sürtünür, adam yerde sürünür.", "KAPI NEDEN SÜRÜNÜYOR?"), "KAPI NEDEN SÜRÜNÜYOR?");
  assert.equal(await soran("Adam kapıyı gemiyle taşıdı.", "GEMİLER NEDEN DURDU?"), "GEMİLER NEDEN DURDU?");
  const soz = (metin) => uret((p) => { p.sahneler[1].seslendirme = metin; });
  assert.match((await soz("Adam ofisten çıkarken yeni planını hayata geçirecek diye bağırdı.")).son, /bozuk aktarma/);
  assert.doesNotMatch((await soz("Adam ofisten çıkarken yeni planını hayata geçireceğim diye bağırdı.")).son, /⚠️/);
  for (const metin of [
    "Yaşlı balıkçı limandaki herkese birazdan fırtına gelecek diye bağırdı.",
    "Kaptan elini kaldırıp limandaki herkese fırtına gelecek diye bağırdı.",
    "Yaşlı kadın o eski köprü birazdan çökecek diye haykırdı.",
    "Çocuk gözlerini sıkıca kapatıp bu gece annem dönecek diye fısıldadı.",
  ]) assert.doesNotMatch((await soz(metin)).son, /⚠️/, metin);
});

test("havada veya su altında geçen sahne kendi yerini ister; ana nesne dunya ve sahnede geçer; eksik ek yakalanır", async () => {
  const dusus = (yer, dunya) => (p) => {
    if (dunya) p.dunya = dunya;
    p.sahneler[1].yer = yer;
    p.sahneler[1].prompt = `It falls past the glass towers toward the street. ${p.sahneler[1].prompt}`;
  };
  assert.match((await uret(dusus(""))).son, /havada veya su altında/);
  assert.doesNotMatch((await uret(dusus("Elsewhere, in open air between the glass towers"))).son, /havada/);
  assert.doesNotMatch((await uret(dusus("", "Open air high above a dense city between two glass towers, warm amber light and deep green shadows"))).son, /havada/);
  // Ağırlıksız odada süzülmek yerinde olmaktır (327. deneme).
  assert.doesNotMatch((await uret((p) => { p.dunya = "Interior of a space station, white walls with metal handholds on the left, a round window on the right, soft amber light"; p.sahneler[1].prompt = `It hangs in the air beside the window. ${p.sahneler[1].prompt}`; })).son, /havada/);
  assert.doesNotMatch((await uret((p) => { p.sahneler[1].prompt = `It falls to its knees as rain falls past the lantern. ${p.sahneler[1].prompt}`; })).son, /⚠️/);
  const atla = (metin) => uret((p) => { p.sahneler[1].prompt = `${metin} ${p.sahneler[1].prompt}`; });
  assert.doesNotMatch((await atla("It jumps off the bench and runs.")).son, /havada/);
  assert.match((await atla("It jumps off the stone bridge.")).son, /havada/);
  // Havada duran toz, buhar ya da yapraksa kahraman yerdedir; özne kişi, hayvan ya da araçsa sahne havadadır.
  for (const x of ["A single speck of dust floats in the air.", "Thick steam from the pot hangs in the air.", "It waits with smoke suspended in the air.", "Golden leaves hang mid-air behind it."]) assert.doesNotMatch((await atla(x)).son, /havada/, x);
  for (const x of ["It hangs in the air, dust swirling below.", "A girl with snow in her hair floats in the air.", "Dust swirls while the drone floats in open air.", "The snow leopard hangs mid-air."]) assert.match((await atla(x)).son, /havada/, x);
  assert.match((await uret((p) => { p.nesne = "control panel"; })).son, /ana nesnesi/);
  // Kart videosu: alan hiç yazılmazsa ya da nesne yalnız adıyla geçerse her sahnede başka şey çizilir.
  assert.match((await uret((p) => { delete p.nesne; })).son, /nesne alanı/);
  assert.match((await uret((p) => { p.nesne = "the lantern"; p.dunya += ", an old lantern"; })).son, /rengi, malzemesi/);
  assert.doesNotMatch((await uret((p) => { p.nesne = "the lantern"; p.dunya += ", one brass lantern"; })).son, /⚠️/);

  const soz = (iki, uc) => uret((p) => { p.sahneler[1].seslendirme = iki; if (uc) p.sahneler[2].seslendirme = uc; });
  const kiz = "Işıklar geri gelirken Selin'in yorgun yüzü sonunda aydınlanıyor.";
  assert.match((await soz("Selin yüzünde şehrin ışığıyla birlikte yorgun bir gülümseme belirir.", kiz)).son, /tamlayan eki/);
  assert.doesNotMatch((await soz("Kızın yüzünde şehrin ışığıyla birlikte yorgun bir gülümseme belirir.")).son, /⚠️/);
  assert.match((await uret((p) => { p.baslik = "Robot Mühendisi Şehri Karanlıkta Bırakmadı"; })).son, /sonucu baştan/);
});

test("sahne metnine kopyalanan kahraman, eşya ve ikinci kişi tarifi adına iner: aynı kişi iki kez yazılmaz", async () => {
  const { is } = await uret((p) => {
    p.karakter = "A tall gaunt man in his late forties with pale blue eyes, short grey hair, a heavy navy blue raincoat and brown leather boots";
    p.nesne = { ad: "the giant fan", tarif: "a massive industrial steel fan, man-high, with rusted blades and a heavy iron base" };
    p.ikinci = { ad: "the shepherd boy", tarif: "a ten-year-old boy with short brown hair, a green wool vest, grey trousers and muddy boots" };
    p.sahneler[0].prompt = `${p.karakter}, runs from right to left toward the spinning carousel. His boots strike the cracked ground hard. ${p.sahneler[0].prompt}`;
    p.sahneler[1].prompt = `He pushes himself up on his knees. The massive industrial steel fan, man-high, with rusted blades and a heavy iron base, cuts through the thick mist. ${p.sahneler[1].prompt}`;
    p.sahneler[2].prompt = `He runs past the shepherd boy, a ten-year-old boy with short brown hair, a green wool vest, grey trousers and muddy boots, toward the gate. ${p.sahneler[2].prompt}`;
  });
  const [a, b, c] = is.sahne_promptlari;
  assert.equal(a.split("tall gaunt man").length, 2);
  assert.match(a, / He runs from right to left toward the spinning carousel\./);
  assert.equal(b.split("industrial steel fan").length, 2);
  assert.match(b, /The giant fan cuts through the thick mist/);
  assert.equal(c.split("green wool vest").length, 2);
  assert.match(c, /He runs past the shepherd boy toward the gate/);
});

test("sandaldaki kahraman suyun içinde yazılmaz; suda yürüyenin ve sandala tutunanın derinliği kalır", async () => {
  const SU = "The water stays around his waist and hides his legs.";
  const yaz = async (is) => {
    const b = await uret((p) => {
      p.karakter = "A tall gaunt man in his late forties with pale blue eyes, short grey hair, a heavy navy blue raincoat, dark trousers and brown leather boots";
      p.dunya = "A narrow wooden pier of wet grey planks, rough grey sea with steep choppy waves on the left, a brick warehouse on the right, late afternoon, heavy slate clouds";
      p.sahneler[1].yer = "";
      p.sahneler[1].prompt = `Waist-deep in the water, ${is} ${SU} His jaw is clenched against the rain. Waist-up medium tracking shot, 35mm lens.`;
    });
    return b.is.sahne_promptlari[1];
  };
  for (const is of [
    "he steers the small boat from right to left toward the cliffs.",
    "he pulls the oars with frantic strength, shoulders heaving.",
    "soaked, he rows the wooden rowboat through the flooded street.",
    "he kneels in the small red dinghy and ties the wet rope with both hands.",
    "he heaves the empty net bags over the side of the boat, throwing his weight back. He throws the heavy net into the churning sea.",
  ]) {
    const x = await yaz(is);
    assert.ok(!/waist-deep|stays around|Elsewhere/i.test(x), x);
    assert.ok(x.includes(is.split(" ").slice(-3).join(" ")) && x.includes("His jaw is clenched"), x);
  }
  for (const is of [
    "he pushes the boat toward the shore, back bending hard.",
    "he wades toward the drifting boat with both arms raised.",
    "he hauls the small boat by its rope, heels digging in.",
    "he heaves the crying child over the side of the boat with both arms.",
    "he bails out the sinking boat with a dented bucket.",
    "he grabs the oar floating past him with one hand.",
  ]) assert.match(await yaz(is), /Waist-deep in the water, .*stays around his waist/, is);
});

test("iki kolu yanındakilerin omzunda olan kahraman aynı anda dümen tutmaz", async () => {
  const yaz = async (metin) => (await uret((p) => {
    p.karakter = "A tall gaunt man in his late forties with pale blue eyes, short grey hair, a heavy navy blue raincoat, dark trousers and brown leather boots";
    p.sahneler[2].prompt = `${metin} The boy clings to the raincoat, cheek pressed to the wet cloth. Medium wide tracking shot, 35mm lens.`;
  })).is.sahne_promptlari[2];
  const kucak = "He pulls the boy and the dog close on the bench, one arm around each of them.";
  assert.doesNotMatch(await yaz(`${kucak} He steers the boat toward the shore, shoulders loose.`), /steers/);
  assert.match(await yaz(`${kucak} He lifts his chin and smiles down at the boy.`), /each of them\. He lifts his chin/);
  assert.match(await yaz("He pulls the wet rope with both hands, back bending. He steers the boat toward the shore."), /steers the boat/);
});

test("özne olmayan kahramanın tarifi nesne ve iyelik zamirine iner: \"knocks he over\" yazılmaz", async () => {
  const { is } = await uret((p) => {
    p.karakter = "A tall gaunt man in his late forties with pale blue eyes, short grey hair, a heavy navy blue raincoat and brown leather boots";
    const k = "a" + p.karakter.slice(1);
    p.sahneler[0].prompt = `A tall wave knocks ${k} over the railing. ${p.sahneler[0].prompt}`;
    p.sahneler[1].prompt = `The wet rope slips from ${k}'s hand. ${p.sahneler[1].prompt}`;
    p.sahneler[2].prompt = `The pier falls as ${k} jumps over the gap. ${p.sahneler[2].prompt}`;
  });
  const [a, b, c] = is.sahne_promptlari;
  assert.match(a, /knocks him over the railing/);
  assert.match(b, /slips from his hand/);
  assert.match(c, /falls as he jumps over the gap/);
});

test("suya giren kahramanın boş bırakılan yeri kıyının adından kurulur; rengi yazılmayan evlere renk adı verilir", async () => {
  const yerli = async (dunya, metin, yer = "") => {
    const { is } = await uret((p) => {
      p.dunya = dunya;
      p.sahneler[1].yer = yer;
      p.sahneler[1].prompt = `${metin} ${p.sahneler[1].prompt}`;
    });
    return is.sahne_promptlari[1];
  };
  const ISKELE = "A narrow wooden pier of wet grey planks, rough grey sea with steep choppy waves on the left, a brick warehouse on the right, late afternoon, heavy slate clouds";
  for (const metin of ["Waist-deep in the water, it wades toward the pier.", "It leaps from the pier and lands in the cold dark water.", "It swims hard against the current."]) {
    const x = await yerli(ISKELE, metin);
    assert.match(x, /Elsewhere, out in the open sea below the narrow wooden pier, steep choppy waves and white foam all around, late afternoon, heavy slate clouds/, metin);
    assert.ok(!x.includes("brick warehouse"), metin);
  }
  assert.match(await yerli("A quiet stone dock on a still lake, tall pines behind it, pale morning sky", "It dives into the cold lake."), /out in the open lake below the stone dock, water all around/);
  assert.match(await yerli("The wet steel deck of a cargo ship, rough sea on every side, dark storm clouds, late afternoon", "It is swept off the deck by a wave."), /out in the open sea beside the ship, steep choppy waves/);
  // Yazılmış yere, karada geçen sahneye, kara gömülene ve su basmış sokağa dokunulmaz.
  assert.match(await yerli(ISKELE, "It wades through the waves.", "Elsewhere, beside the black hull of a drifting ship"), /Elsewhere, beside the black hull/);
  for (const [dunya, metin] of [
    [ISKELE, "It runs along the pier beside the water."],
    [ISKELE, "It trudges waist-deep in the fresh snow along the planks."],
    [ISKELE, "It drops the anchor into the sea."],
    [ISKELE, "It plunges the long oar into the water."],
    [ISKELE, "It jumps back as the plank falls into the sea."],
    [ISKELE, "Its hat falls into the water."],
    [ISKELE, "The barrel crashes into the waves beside it."],
    [ISKELE, "It leaps onto the raft drifting in the waves."],
    ["A flooded narrow street between brick houses, an iron bridge at its end, grey rain", "It wades through the brown water."],
    ["A narrow street between brick houses, wet cobblestones, grey rain", "It splashes into the shallow water."],
  ]) assert.doesNotMatch(await yerli(dunya, metin), /Elsewhere/, metin);

  const renk = async (dunya) => (await uret((p) => { p.dunya = dunya; })).is.dunya;
  assert.match(await renk("A steep village street lined with colorful wooden houses, wet cobblestones, grey rain clouds"), /lined with red, yellow and blue wooden houses/);
  assert.match(await renk("A steep village street, colorful red houses on both sides, wet cobblestones, a colorful market"), /colorful red houses.*colorful market/);
});

const merakIstegi = (g) => g.messages[1].content.includes("iki saniyenin üstünde okunacak");
test("Açılış ayarı Sonu Başta iken işe merak sözü girer; kapalıyken istekler ve iş bugünküyle aynıdır", async () => {
  const yazdir = async (sozler, { kv = {}, p = paket(3), konu = "kayıp yıldız" } = {}) => {
    const b = kur({ kv: { wiz_acilis: "ac", ...kv }, groq: (g) => (merakIstegi(g) ? sozler && { sozler } : p) });
    await b.dokun(`/uret ${konu}`);
    const is = JSON.parse(b.store.get("uret_kuyruk"))[0], merak = b.kayit.groq.filter(merakIstegi);
    return { b, is, merak, sade: (({ id, tarih, sonu_basta, ai_izi, ...x }) => x)(is), oteki: b.kayit.groq.filter((g) => !merakIstegi(g)) };
  };
  const kapali = await yazdir(["Sis onu yutacak mı?"], { kv: { wiz_acilis: "" } }), acik = await yazdir(["Sis onu yutacak mı?"]);
  assert.deepEqual([kapali.merak.length, "sonu_basta" in kapali.is], [0, false]);
  assert.equal(acik.is.sonu_basta, "Sis onu yutacak mı?");
  assert.deepEqual([acik.sade, acik.oteki], [kapali.sade, kapali.oteki], "senaryonun kendisi değişmez");
  const [g] = acik.merak;
  assert.match(g.messages[1].content, /Hikâye:\n1\. .+\n2\. .+\n3\. .+\nFinal \(sezdirilmez\): Işığın kaynağı[\s\S]*Video, 2\. sahnenin en gergin iki saniyesiyle[\s\S]*3\. sahnede olanı söylemez/);
  // Uzun, sonu söyleyen, hikâyede geçen, beylik ve tek sözcüklü söz alınmaz; sıradaki uyan alınır, noktalaması tamamlanır.
  const [ilk] = acik.is.seslendirmeler;
  const kotu = ["Küçük robot sisin içinde yolunu nasıl bulup o kapıya varacak?", "Işığın kaynağı kendi feneri!", ilk, "Kaderi değişti.", "Neden?"];
  assert.equal((await yazdir([...kotu, "“Sis yolu yutuyor”"])).is.sonu_basta, "Sis yolu yutuyor.");
  // Hiçbiri uymazsa kurgunun sorusu, o da yoksa kapak yazısı okunur; ikisi de olmazsa parça sözsüz görünür.
  const sorulu = { ...paket(3), kurgu: { ...paket(3).kurgu, soru: "Fener kapıya kadar yanar mı?" } };
  assert.equal((await yazdir(kotu, { p: sorulu })).is.sonu_basta, "Fener kapıya kadar yanar mı?");
  assert.equal((await yazdir(null)).is.sonu_basta, "Ormandaki kapı.");
  assert.equal((await yazdir(null, { p: { ...paket(3), kapak: "ROBOT" } })).is.sonu_basta, true);
  // İki sahneli videoda çözümden önce gösterilecek an yoktur.
  const kisa = await yazdir(["Sis onu yutacak mı?"], { kv: { wiz_sure: "10" }, p: paket(2) });
  assert.deepEqual([kisa.merak.length, "sonu_basta" in kisa.is], [0, false]);
  // Kart sözü gösterir, "Yeniden Yaz" ayarı işin kendisinden alır.
  for (const [ayar, sonra] of [["ac", ""], ["", "ac"]]) {
    const { b, is } = await yazdir(["Sis onu yutacak mı?"], { kv: { wiz_acilis: ayar } });
    assert.equal(/⏪ Başta: “Sis onu yutacak mı\?”\n🎙 /.test(b.son().text), Boolean(ayar));
    await b.dokun(`/is ${is.id}`);
    assert.equal(/⏪ Sonu başta görünür: “Sis onu yutacak mı\?”/.test(b.son().text), Boolean(ayar));
    b.store.set("wiz_acilis", sonra);
    await b.dokun(`/uret_yenile ${is.id}`);
    assert.equal(JSON.parse(b.store.get("uret_kuyruk"))[0].sonu_basta, ayar ? "Sis onu yutacak mı?" : undefined);
  }
});

test("tekrarlayan kusurun çaresi görüntü tarifine girer ve iş hangi dersle yazıldığını taşır; ders yoksa istek değişmez", async () => {
  const yazdir = async (kv, konu = "kayıp yıldız") => {
    const b = kur({ kv, groq: () => paket(3) });
    await b.dokun(`/uret ${konu}`);
    return { istek: b.kayit.groq.map((g) => g.messages[1].content).find((m) => m.includes("\nHikâye:\n")), is: JSON.parse(b.store.get("uret_kuyruk"))[0] };
  };
  const kayit = { videolar: [], dersler: { yazi: { care: 1, ts: 1 } }, tutan: {} };
  const bos = await yazdir({});
  const dersli = await yazdir({ inceleme: JSON.stringify(kayit) });
  const kapali = await yazdir({ inceleme: JSON.stringify({ ...kayit, ogren: false }) });
  assert.equal(dersli.istek.replace(/Konu ve hikâyedeki yer, vakit, kişi, eşya, olay aynen kalır; onların söylemediği yerde şunlar geçerli: Kahramanın çevresini o yerin [^\n]*\n/, ""), bos.istek);
  assert.notEqual(dersli.istek, bos.istek);
  assert.equal(kapali.istek, bos.istek);
  assert.deepEqual([dersli.is.dersler, bos.is.dersler, kapali.is.dersler], [["yazi.1"], undefined, undefined]);
  // Gece pazarında geçen hikâyeye "vakit gündüz olsun, tenha yerde geçsin" denmez: ders önce hikâyeyi sabitler, geceye gece ışığı verir
  const dersler = Object.fromEntries(["fazla_kisi", "karanlik", "yazi"].map((k) => [k, { care: 0, ts: 1 }]));
  const gece = (await yazdir({ inceleme: JSON.stringify({ videolar: [], dersler, tutan: {} }) }, "gece yarısı kalabalık pazarda kaybolan çocuk")).istek;
  const ders = gece.split("\n").find((x) => x.startsWith("Konu ve hikâyedeki"));
  assert.match(gece, /^Konu: "gece yarısı kalabalık pazarda kaybolan çocuk"/m);
  assert.match(ders, /^Konu ve hikâyedeki yer, vakit, kişi, eşya, olay aynen kalır;.*geceyse yanındaki iri lamba/);
  assert.doesNotMatch(ders, /tenha|doğada|gündüz(?!se)/);
  const imzali = await yazdir({ wiz_imza: "Yeni Ad" }), imzasiz = await yazdir({ wiz_imza: "-" }); // köşedeki kanal adı da işe yazılır
  assert.deepEqual([bos.is.imza, imzali.is.imza, imzasiz.is.imza], [undefined, "Yeni Ad", ""]);
  assert.deepEqual([bos.is.abone, (await yazdir({ wiz_abone: "1" })).is.abone], [undefined, true]);
  // Konuyu bir izleyici istediyse sözü işle gider; kapalıysa ya da konu başkaysa gitmez
  const istek = "Karla kaplı adada yalnız kalan küçük robot, evine sinyal yollar", yorum_soz = JSON.stringify({ "karla kaplı adada yalnız kalan küçük robot evine sinyal yollar": { ts: 1, soz: "robot gelsin" } });
  assert.deepEqual([(await yazdir({ yorum_soz }, istek)).is.yorum, (await yazdir({ yorum_soz }, "Başka bir konu, denizde kaybolan küçük tekne")).is.yorum, (await yazdir({ yorum_soz, yorum_soz_kapali: "1" }, istek)).is.yorum], ["robot gelsin", undefined, undefined]);
});

test("Rastgele kanalın gerçek izlenmelerinden öğrenir: günde bir ölçülür, az veriyle ders çıkarılmaz", async () => {
  const video = (n, izlenme, ek = {}) => ({ id: `v${n}`, snippet: { title: `Video ${n} #shorts`, publishedAt: new Date(Date.now() - (ek.gun ?? 10) * 86400000).toISOString() }, statistics: { viewCount: String(izlenme) }, status: { privacyStatus: ek.gizli ? "private" : "public" } });
  const olc = async (videolar, kv = {}) => {
    // Karne aynı listeyi kendi ölçümü için ayrıca okur: burada yeni ölçülmüş sayılır.
    const b = kur({ kv: { video_olcum: JSON.stringify({ ts: Date.now() }), ...kv }, groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Uçmayı bilmeyen penguen buz pistinde rakip martıyı kızakla geçip kupayı düşürür", 9)] } : paket(6)) });
    const asil = globalThis.fetch;
    let okuma = 0;
    globalThis.fetch = async (url, init) => {
      const j = (x) => new Response(JSON.stringify(x));
      if (String(url).includes("/channels?")) return j({ items: [{ snippet: {}, statistics: {}, contentDetails: { relatedPlaylists: { uploads: "UU" } } }] });
      if (String(url).includes("maxResults=50")) okuma++;
      if (String(url).includes("/playlistItems?")) return j({ items: videolar.map((v) => ({ contentDetails: { videoId: v.id } })) });
      if (String(url).includes("/videos?part=snippet,statistics")) return j({ items: videolar });
      return asil(url, init);
    };
    await worker.scheduled({}, b.env);
    await worker.scheduled({}, b.env);
    await b.dokun("/uret_rastgele");
    return { okuma, istek: b.kayit.groq.find(kararIstegi).messages[1].content };
  };
  const cok = [900, 700, 500, 90, 80, 70, 30, 20, 10].map((x, i) => video(i, x));
  const { okuma, istek } = await olc([...cok, video(20, 5000, { gun: 1 }), video(21, 4000, { gizli: true }), video(22, 3000, { gun: 90 })]);
  assert.equal(okuma, 1); // iki zamanlayıcı turunda tek ölçüm
  assert.match(istek, /En çok izlenenler: "Video 0" \(900 izlenme\), "Video 1" \(700 izlenme\), "Video 2" \(500 izlenme\)\. En az izlenenler: "Video 6"/);
  assert.ok(!/Video 2[012]/.test(istek)); // yeni, gizli ve eskimiş video sayılmaz
  // Az video, az izlenme ya da birbirine yakın sonuç: fark rastlantıdır.
  for (const az of [cok.slice(0, 7), cok.map((v, i) => video(i, 40 - i)), cok.map((v, i) => video(i, 300 - i * 5)), []]) assert.doesNotMatch((await olc(az)).istek, /izlenenler/);
  // Bugün ölçüldüyse YouTube'a gidilmez, eldeki ders kullanılır.
  const taze = await olc(cok, { kanal_dersi: JSON.stringify({ ts: Date.now(), metin: "ESKİ DERS " }) });
  assert.equal(taze.okuma, 0);
  assert.match(taze.istek, /ESKİ DERS/);
  // YouTube boş dönerse (kota, kopuk ağ) dünkü ders silinmez.
  const kopuk = await olc([], { kanal_dersi: JSON.stringify({ ts: Date.now() - 2 * 86400000, metin: "ESKİ DERS " }) });
  assert.equal(kopuk.okuma, 1);
  assert.match(kopuk.istek, /ESKİ DERS/);
});

test("günlük kanal ölçümünü yazar yapar: zamanlayıcının 10 ms işlemci hakkı 50 videoya yetmez", async () => {
  const b = kur({ kv: { video_olcum: JSON.stringify({ ts: Date.now() }), hedef: JSON.stringify({ ts: Date.now() }) } });
  const yazar = (b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env));
  const asil = globalThis.fetch;
  let okuma = 0;
  globalThis.fetch = async (url, init) => {
    if (String(url).includes("/channels?")) return Response.json({ items: [{ contentDetails: { relatedPlaylists: { uploads: "UU" } } }] });
    if (String(url).includes("/playlistItems?")) return Response.json({ items: [{ contentDetails: { videoId: "v1" } }] });
    if (String(url).includes("/videos?part=snippet,statistics")) {
      okuma++;
      return Response.json({ items: [{ id: "v1", snippet: { title: "Bir", publishedAt: "2026-12-01T00:00:00Z" }, statistics: { viewCount: "500" }, status: { privacyStatus: "public" } }] });
    }
    return asil(url, init);
  };
  const oku = (k) => JSON.parse(b.store.get(k) ?? "null");
  await worker.scheduled({}, b.env);
  assert.deepEqual([okuma, oku("kanal_dersi"), oku("koc")], [0, null, null]);
  assert.ok(yazar.adlar().includes("olcum"));
  // Bot güncellenirken iki kez kesilen ölçüm Mert'e "senaryo yazılamadı" demez, sonraki tur yeniden ister.
  const mesaj = b.kayit.tg.length;
  yazar.depo("olcum").set("is", { update: { olcum: true }, deneme: 2, ts: Date.now() });
  await yazar.calistir();
  assert.deepEqual([okuma, b.kayit.tg.length], [0, mesaj]);
  await worker.scheduled({}, b.env);
  await yazar.calistir();
  assert.equal(okuma, 1);
  assert.ok(oku("kanal_dersi").ts > 0 && oku("koc").videolar.v1.izlenme === 500);
  await worker.scheduled({}, b.env);
  await yazar.calistir();
  assert.equal(okuma, 1); // günde bir
});

test("okunamayan kanal ertesi güne kalmaz: bir saat sonra yeniden okunur, nedenini /saglik söyler", async () => {
  const gun = 86400000, dun = JSON.stringify({ ts: Date.now() - 2 * gun, metin: "ESKİ DERS " });
  const b = kur({ kv: { kanal_dersi: dun, video_olcum: JSON.stringify({ ts: Date.now() }), hedef: JSON.stringify({ ts: Date.now() }) } });
  const asil = globalThis.fetch;
  let acik = false, liste = false, gizlilik = "public", okuma = 0;
  globalThis.fetch = async (url, init) => {
    const u = String(url);
    if (u.includes("/channels?")) return Response.json(acik ? { items: [{ contentDetails: { relatedPlaylists: { uploads: "UU" } } }] } : { error: { code: 403, errors: [{ reason: "quotaExceeded" }] } });
    if (u.includes("/playlistItems?")) okuma++;
    if (u.includes("/playlistItems?")) return Response.json(liste ? { items: [{ contentDetails: { videoId: "v1" } }] } : { error: { code: 503 } });
    if (u.includes("/videos?part=snippet,statistics")) return Response.json({ items: [{ id: "v1", snippet: { title: "Bir", publishedAt: "2026-12-01T00:00:00Z" }, statistics: { viewCount: "500" }, status: { privacyStatus: gizlilik } }] });
    return asil(url, init);
  };
  const ders = () => JSON.parse(b.store.get("kanal_dersi"));
  const koc = async () => (await saglik(b)).koc;
  await worker.scheduled({}, b.env);
  assert.equal(ders().metin, "ESKİ DERS ");
  assert.ok(Math.abs(Date.now() - gun + 3600000 - ders().ts) < 60000);
  assert.equal(await koc(), "henüz ölçülmedi; son okuma: kanal okunamadı (quotaExceeded)");
  acik = true;
  await worker.scheduled({}, b.env);
  assert.ok(ders().hata); // bir saat dolmadan yeniden sorulmaz
  const saatSonra = async () => {
    b.store.set("kanal_dersi", JSON.stringify({ ...ders(), ts: ders().ts - 3600000 }));
    await worker.scheduled({}, b.env);
  };
  await saatSonra();
  assert.equal(await koc(), "henüz ölçülmedi; son okuma: video listesi okunamadı (503)"); // kanal okundu, listesi okunamadı
  liste = true;
  await saatSonra();
  assert.match(await koc(), /^1 video(?!.*son okuma)/);
  assert.equal(ders().hata, undefined);
  // Nedeni yazılmadan boş kalmış eski kayıt (koç hiç ölçmemiş) da bir saat bekler, bir gün değil.
  const yarim = (dk) => b.store.set("kanal_dersi", JSON.stringify({ ts: Date.now() - dk * 60000, metin: "" }));
  b.store.delete("koc");
  yarim(50);
  await worker.scheduled({}, b.env);
  assert.equal(b.store.has("koc"), false);
  yarim(70);
  await worker.scheduled({}, b.env);
  assert.equal(b.store.has("koc"), true);
  // Bütün videolar gizliyse neden yazılır, YouTube'a ertesi güne kadar yeniden gidilmez.
  b.store.delete("koc");
  gizlilik = "private";
  yarim(70);
  await worker.scheduled({}, b.env);
  assert.equal(await koc(), "henüz ölçülmedi; son okuma: herkese açık video yok");
  const once = okuma;
  b.store.set("kanal_dersi", JSON.stringify({ ...ders(), ts: Date.now() - 70 * 60000 }));
  await worker.scheduled({}, b.env);
  assert.equal(okuma, once);
});

test("sahte soru, fiilsiz ve devrik biten cümle yakalanır; gerçek soru ve doğal cümle geçer", async () => {
  const soz = (metin) => uret((p) => { p.sahneler[1].seslendirme = metin; });
  for (const [metin, uyari] of [
    ["Kartal birden yön değiştirip küçük çocuğu kara bulutların üstüne taşıdı?", /soru işareti/],
    ["Kartal köprünün üstünden geçip korkan çocuğu alarak uzaklara doğru kaçtı?", /soru işareti/],
    ["Köprü tam çökerken kartal aniden kanat çırptı ve hızla yukarı!", /fiilsiz/],
    ["Kartal son anda yetişip düşen çocuğu tuttu güçlü ve kararlı.", /fiilsiz/],
    ["Rüzgâr köprüyü sallıyor, çocuk tehlikenin farkına varmaz hâlâ.", /fiilsiz/],
  ]) assert.match((await soz(metin)).son, uyari, metin);
  for (const metin of [
    "Peki bu eski köprü ikisini birden karşı kıyıya kadar taşıyabilir miydi?",
    "Ya eski köprü ikisi birden karşı kıyıya varmadan çökerse o zaman?",
    "Bu karanlık vadide küçük çocuğu ondan önce kim bulup kurtarabilirdi ki?",
    "Kartal küçük çocuğu kaptı ve kanatlarını açıp uzaklara doğru süzüldü!",
  ]) assert.doesNotMatch((await soz(metin)).son, /⚠️/, metin);
  // AI düzeltmezse bile soru tonuyla okunmaz.
  assert.match((await soz("Kartal birden yön değiştirip küçük çocuğu kara bulutların üstüne taşıdı?")).is.seslendirmeler[1], /taşıdı\.$/);
});

test("soru işareti unutulan soru işaretini alır; iç cümle, koşul ve ad olan neden kalır", async () => {
  const soz = async (metin) => (await uret((p) => { p.sahneler[1].seslendirme = metin; })).is.seslendirmeler[1];
  for (const metin of [
    "Kraliçe uyandı, şimdi çoban bu büyük öfkeyle nasıl başa çıkacak!",
    "Avcı çok yaklaştı, ama kartal yalnız kaçmaya mı çalışıyor!",
    "Peki kartal bu karanlık vadiye neden tek başına geri dönmüştü.",
    "Bu eski köprünün halatları ikisini birden taşıyabilecek mi!",
    "Avcı yaklaşıyor, peki bu küçük kartal tek başına ne yapacak!",
    "Fırtına geliyor. Küçük tekne bu dalgalardan nasıl kurtulacak!",
  ]) assert.match(await soz(metin), /\?$/, metin);
  for (const metin of [
    "Küçük çobanın o gece nasıl kurtulduğunu kimse bilmiyordu!",
    "Bu vadide sular yükseldi mi eski köprü çöker!",
    "Yaşlı kartalın geri dönmesi için asıl neden başkaydı!",
    "Küçük bir kıvılcım bütün vadide büyük yangına neden oldu!",
    "Küçük çoban karanlıkta nerede ışık görse oraya koşuyordu.",
    "Kartalın yuvasındaki o küçük taş güzel mi güzeldi!",
    "Küçük çoban peki dedi, ama ne olduğunu hiç anlamadı.",
    "Peki kartal ne yaptı? Hemen kalın halatı ikiye kesti!",
    "Küçük kartal nasıl kurtulacaktı? Çoban eski köprüyü fark etti.",
    "Bütün bunların arkasındaki neden küçük bir kıvılcımdı.",
    "Yaralı köpek nereden geldi, köyde bilen tek kişi yoktu!",
    "Nasıl bir ışıktı o, bütün karanlık vadi birden aydınlandı!",
    "Peki, dedi yaşlı kartal, ya birlikte uçarız ya hiç!",
  ]) assert.match(await soz(metin), /[.!]$/, metin);
});

test("büyük harfli başlık düzeltilir, sonucu söyleyen başlık kusurdur", async () => {
  const buyuk = await uret((p) => { p.baslik = "KARTALIN GÖKYÜZÜNDEKİ MUCİZESİ: IŞIK VE ÇOBAN"; });
  assert.equal(buyuk.is.baslik, "Kartalın Gökyüzündeki Mucizesi: Işık ve Çoban");
  assert.doesNotMatch(buyuk.son, /⚠️/);
  assert.match((await uret((p) => { p.baslik = "KARTALIN GÖKYÜZÜNDEKİ MUCİZE: ÇOBAN ÇOCUĞU KURTARILDI"; })).son, /sonucu baştan/);
  assert.doesNotMatch((await uret((p) => { p.baslik = "Kartal Çoban Çocuğu Son Anda Kurtardı mı?"; })).son, /⚠️/);
  assert.doesNotMatch((await uret((p) => { p.baslik = "Ormandaki Taş Kapı Gece Yarısı Neden Açıldı"; })).son, /⚠️/);
  assert.equal((await uret((p) => { p.baslik = "NASA'nın Kayıp Işığı Nereye Gitti?"; })).is.baslik, "NASA'nın Kayıp Işığı Nereye Gitti?");
});

test("yalnız duran veya bakan sahne ve olay örgüsü olmayan senaryo yeniden yazdırılır; hareketli sahneye dokunulmaz", async () => {
  const sahneli = (metin) => { const p = paket(3); p.sahneler[1].prompt = metin + " Warm lantern light rolls over wet leaves and mossy stones in the forest.".repeat(8); return p; };
  for (const [p, uyari] of [
    [sahneli("The robot stands still in front of the stone door and gazes at the amber glow."), /hareketsiz sahne/],
    [sahneli("It stands on the slippery rock beside the scrap metal."), /hareketsiz sahne/],
    [{ ...paket(3), kurgu: undefined }, /olay örgüsü eksik/],
    [{ ...paket(3), kurgu: { ...paket(3).kurgu, engel: "" } }, /olay örgüsü eksik/],
  ]) {
    const kotu = kur({ groq: () => p });
    await kotu.dokun("/uret kapı");
    assert.match(kotu.son().text, uyari);
    assert.match(kotu.kayit.groq.find(editor).messages[1].content, uyari);
    let n = 0;
    const iyi = kur({ groq: () => (n++ ? paket(3) : p) });
    await iyi.dokun("/uret kapı");
    assert.doesNotMatch(iyi.son().text, uyari);
  }
  for (const metin of ["The robot stops looking around, bursts out of the fog and leaps over a fallen trunk.", "It gazes up while the bridge collapses behind it.", "It stands up, slips on the wet step and grips the rail."]) {
    const b = kur({ groq: () => sahneli(metin) });
    await b.dokun("/uret kapı");
    assert.doesNotMatch(b.son().text, /⚠️/);
  }
});

const kararIstegi = (g) => g.messages[1].content.includes('"adaylar"');
const aday = (fikir, puan, ek = {}) => ({ fikir, tarz: "korku", sure: 30, bicim: "video", neden: "Kapının ardı son saniyeye kadar görünmüyor.", puan: { kanca: puan, merak: puan, duygu: puan, gorsellik: puan, paylasim: puan }, ...ek });

test("Rastgele hiçbir şey sormaz: en güçlü adayı, tarzı ve süreyi kendi seçer; pod açmaz", async () => {
  const zayif = "Yaşlı balıkçı fırtına kopmadan kıyıdaki son tekneyi kurtarmaya çalışır ama ip kopar";
  const guclu = "Genç dağcı çığ kapıyı örtmeden buz mağarasından kardeşini çıkarmak için koşar";
  const eski = "Küçük tilki kuruyan nehirde son su birikintisine yarışarak ulaşmaya çalışır";
  const b = kur({
    kv: { konu_gecmisi: JSON.stringify([eski]), wiz_res: "1080p60" },
    groq: (g) => (kararIstegi(g) ? { adaylar: [aday(zayif, 4), aday(eski, 10), aday(guclu, 8)] } : paket(6)),
  });
  await b.dokun("/uret_rastgele");
  const [is] = b.kuyruk();
  assert.deepEqual([is.konu, is.tarz, is.sure, is.sahneler, is.yayin_turu, is.cozunurluk], [guclu, "korku", 30, 6, "short", "1080p60"]);
  assert.match(b.son().text, /HER ŞEYE KARAR VERDİM[\s\S]*son saniyeye kadar/);
  assert.match(b.son().text, /⏱ (?:Tahmini|Pod açıkken)/, "ücret üretmeden önce görünür");
  assert.ok(!b.acti());
  // "Başkasını bul" önceki işi kuyrukta bırakmaz; AI susarsa da konu bulunur ama yarım paket kuyruğa girmez.
  const baska = dugmeler(b.son()).find((d) => d.callback_data.startsWith("/uret_rastgele ")).callback_data;
  await b.dokun(baska);
  assert.equal(b.kuyruk().length, 1);
  assert.notEqual(b.kuyruk()[0].id, is.id);
  const y = kur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday(guclu, 8, { tarz: "constructor", sure: 90, bicim: "x" })] } : paket(3)) });
  await y.yaz("rastgele");
  assert.deepEqual([y.kuyruk()[0].tarz, y.kuyruk()[0].sure, y.kuyruk()[0].yayin_turu], ["sinematik", 15, "short"]);
  const sus = kur({ groq: (g) => (kararIstegi(g) ? undefined : paket(3)) });
  await sus.dokun("/uret_rastgele");
  assert.equal(sus.kuyruk().length, 1);
});

test("prompt model sınırını aşmaz: ayrıntılardan tam cümle düşer; eylem, kamera ve görsel stil hiç kesilmez", async () => {
  const p = paket(3);
  p.sahneler[0].prompt = "The robot leaps over a fallen trunk. " + "Wet moss glistens on every stone while thin fog slides between the dark trunks. ".repeat(40) + "A low tracking shot follows its feet.";
  p.sahneler[1].prompt = "The robot rolls down the hill. " + "Wet moss glistens on every stone while thin fog slides between the dark trunks. ".repeat(40);
  const b = kur({ kv: { "wiz:k1": JSON.stringify({ tarz: "korku", fikir: "Kapı" }) }, groq: () => p });
  await b.dokun("/uret_sec k1");
  const [ilk] = b.kuyruk()[0].sahne_promptlari;
  assert.ok(ilk.length <= 1600 && ilk.length > 1400, String(ilk.length));
  assert.match(ilk, /leaps over a fallen trunk\. .*dark trunks\. A low tracking shot follows its feet\. Real live-action thriller film frame.*film grain\.$/);
  // Kamera hiç yazılmamışsa hazır bir hareket eklenir ve o da sınıra sığar.
  const ikinci = b.kuyruk()[0].sahne_promptlari[1];
  assert.ok(ikinci.length <= 1600 && ikinci.length > 1400, String(ikinci.length));
  assert.match(ikinci, /rolls down the hill\. .*Medium wide tracking shot from the side, moving beside it at walking speed, eye-level\. Real live-action thriller/);
});

test("07vl8b6t: ilk karede donan şimşek promptlardan çıkarılır, eylem ve şimşekle ilgisiz sözler kalır", async () => {
  const p = paket(3);
  p.sahneler[0].prompt = "It leaps over the wall as lightning strikes the mast. The view shows the storm raging outside, with lightning flashing in the distance. Lightning splits the sky above. " + p.sahneler[0].prompt;
  p.sahneler[1].prompt = "It jumps with lightning-fast reflexes. " + p.sahneler[1].prompt;
  const b = kur({ groq: () => p });
  await b.dokun("/uret kapı");
  const [a, c] = b.kuyruk()[0].sahne_promptlari;
  assert.match(a, /It leaps over the wall\. The view shows the storm raging outside\. Scene 1\./);
  assert.match(c, /lightning-fast reflexes/);
  assert.doesNotMatch(b.son().text, /şimşek/);
  p.sahneler[0].prompt = "Lightning strikes the old tower. " + "Warm light rolls over wet leaves and mossy stones. ".repeat(12);
  const d = kur({ groq: () => p });
  await d.dokun("/uret kapı");
  assert.match(d.son().text, /ilk karede donacak şimşek/);
});

test("şimşek konunun kendisiyse promptlarda kalır ve kusur sayılmaz", async () => {
  const p = paket(3);
  p.sahneler[0].prompt = "The thunderbolt splits the rock. " + p.sahneler[0].prompt;
  for (const konu of ["Yıldırım düşen ağaç", "ZEUS'un öfkesi", "Thor'un çekici", "şimşeğin peşinde"]) {
    const b = kur({ groq: () => p });
    await b.dokun(`/uret ${konu}`);
    assert.match(b.kuyruk()[0].sahne_promptlari[0], /thunderbolt splits the rock/, konu);
    assert.doesNotMatch(b.son().text, /⚠️/, konu);
  }
});

test("kamera cümlesi doğru tanınır: elde taşınan fener ve fışkıran su kamera değildir, takip çekimi kameradır", async () => {
  const eklenen = async (cumleler) => {
    const p = paket(3);
    cumleler.forEach((x, i) => { p.sahneler[i].prompt = p.sahneler[i].prompt + x; });
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0].sahne_promptlari.map((x) => /Full-body tracking shot moving back in front/.test(x) ? "önden" : /gentle push-in, the whole (?:head|face)|moving (?:back in front of|beside) it at \w+ speed/.test(x) ? "işe göre" : "");
  };
  assert.deepEqual(await eklenen(["It swings a handheld lantern.", "Water shot out of the wall as it ran.", "A fast tracking move follows it."]), ["işe göre", "işe göre", ""]);
  // Kameraya doğru koşmak ve elindeki kamera eylemdir: sahne çekim ölçeksiz kalmasın.
  assert.deepEqual(await eklenen(["It sprints straight toward the camera.", "It lifts its old brass camera.", "Behind it the camera glides over the water."]), ["önden", "işe göre", ""]);
});

test("gerçekçi oyunculuk: kameraya bakış ve hiç yakın çekim olmaması yeniden yazdırılır, sahne sahne ölçek istenir", async () => {
  const uret = async (ekler, konu = "kapı", is = "stares into") => {
    const p = paket(3);
    ekler.forEach((x, i) => { p.sahneler[i].prompt = p.sahneler[i].prompt.replace(/^Scene \d\.\s*/, "").replaceAll("walks slowly through", is) + x; });
    const b = kur({ groq: () => p });
    await b.dokun(`/uret ${konu}`);
    return { metin: b.son().text, istek: b.kayit.groq[1].messages[1].content, is: b.kuyruk()[0] };
  };
  const genis = ["A wide shot tracks it.", "A tracking shot follows it.", "A handheld shot drifts."];
  const a = await uret(genis);
  assert.match(a.metin, /hiç yakın çekim yok/);
  // Bütün sahneleri yürüyen ya da dans eden kahramanın filminden yüz çekimi istenmez, bel üstü çekimi de yüze çevrilmez.
  const danseden = await uret([...genis.slice(0, 2), "A medium shot drifts."], "kapı", "dances alone in");
  assert.doesNotMatch(danseden.metin, /hiç yakın çekim yok/);
  assert.match(danseden.is.sahne_promptlari[2], /A medium shot drifts/);
  // Bel üstü çekim varsa kod onu yakına çevirir; yüze yaklaşan kamera da yakın çekimdir.
  for (const son of ["A medium shot drifts.", "The camera pushes in slowly on her face."]) assert.doesNotMatch((await uret([genis[0], genis[1], son])).metin, /⚠️/, son);
  assert.match(a.istek, /1\) three-quarter front tracking shot showing the whole face, 2\) close-up of the face, 3\) waist-up medium shot;/);
  assert.doesNotMatch((await uret(["A wide shot tracks it.", "A close-up shot pushes in.", "A medium shot drifts."])).metin, /⚠️/);
  // Tam boy çekim hakkı dolunca sonraki bel üstü olur; kameraya koşan kahraman boydan kalır, o zaman kusur yazılır.
  const fazla = await uret(["A wide shot tracks it.", "A close-up shot pushes in.", "An establishing tracking shot drifts."]);
  assert.doesNotMatch(fazla.metin, /⚠️/);
  assert.match(fazla.is.sahne_promptlari[0], /A wide shot tracks it/);
  assert.match(fazla.is.sahne_promptlari[2], /\. A medium tracking shot drifts\./);
  // Çekimin yönü ve hareketi birlikte kalır; hiç yakın plan yoksa aynı çekim yakına alınırken de hareketi düşmez.
  assert.match((await uret(["A wide shot tracks it.", "A close-up shot pushes in.", "The camera holds a full body side tracking shot."])).is.sahne_promptlari[2], /holds a medium side tracking shot\./);
  assert.match((await uret(["A wide shot tracks it.", "The camera holds a full body side tracking shot.", "A handheld shot drifts."])).is.sahne_promptlari[1], /holds a close-up tracking shot\./);
  // Takılıp aynı sözü tekrarlayan yazar botun süresini bitirmesin: bu iki sahne eski desenlerle 24 saniye sürüyordu.
  const basla = process.cpuUsage(); // işlemci süresi: dolu makinede boşuna kalmasın
  await uret([`A ${"wide-".repeat(800)}view tracks it.`, "A close-up shot pushes in.", `A close-up holds. The camera shows a ${"wide-".repeat(800)}view.`]);
  const ms = Math.round(process.cpuUsage(basla).user / 1000);
  assert.ok(ms < 2500, `${ms} ms`);
  assert.match((await uret(["A wide shot tracks it.", "A close-up shot pushes in.", "An establishing tracking shot drifts."], "Kapıyı hep uzaktan göster")).metin, /çok fazla tam boy çekim/);
  assert.match((await uret(["It runs toward the camera. A wide shot.", "A close-up shot pushes in.", "It runs toward the camera. A full-body shot drifts."])).metin, /çok fazla tam boy çekim/);
  assert.doesNotMatch((await uret(["A wide shot tracks it.", "A close-up shot pushes in.", "A medium-wide shot drifts."])).metin, /⚠️/);
  // Kamera ya da seyirci konunun içindeyse kusur değildir.
  assert.doesNotMatch((await uret(["It turns the camera over and loads film."])).metin, /kameraya bakıyor/);
  assert.doesNotMatch((await uret(["It sings, facing the audience."], "Konser gecesi son şarkı")).metin, /kameraya bakıyor/);
  assert.doesNotMatch((await uret(["It looks at the camera on the table."], "Yaşlı fotoğrafçının son karesi")).metin, /kameraya bakıyor/);
  for (const konu of ["Fener bekçisi. Son sahnede kahraman ikisi arasında kalmış", "Fener bekçisi. 2. sahneyi değiştir, kamera daha yakın olsun"]) {
    assert.match((await uret(["It looks at the camera in its hands."], konu)).metin, /kameraya bakıyor/, konu);
  }
  // Lens, süre ve açı sözcükleri ölçek değildir.
  assert.doesNotMatch((await uret(["A long tracking shot at waist height.", "A wide-angle close-up shot pushes in.", "A wide-aperture medium shot drifts."])).metin, /⚠️/);
  assert.doesNotMatch((await uret(["A long-lens close shot of its face.", "A wide-angle tracking shot.", "A long tracking shot."])).metin, /⚠️/);
  // Fenerin merceğine bakmak kameraya bakmak değildir.
  assert.doesNotMatch((await uret(["In the lighthouse it stares into the lens."])).metin, /kameraya bakıyor/);
  // Kamera yazılmamış sahnelere eklenen hazır çekimlerde yakın plan zaten var.
  assert.doesNotMatch((await uret([])).metin, /⚠️/);
  // Bakışı kod çevirir; elindeki makineye bakan ya da sırtını dönen kahramanın cümlesine dokunulmaz, kusur yazılır.
  for (const [bakis, yeni] of [
    ["It looks directly at the camera.", "It looks ahead."], ["It poses for the camera.", "It poses."], ["It looks up at the camera.", "It looks up."],
    ["Its eyes locked on the camera, it runs.", "Its eyes fixed ahead, it runs."], ["It stares back into the lens.", "It stares ahead."], ["Its eyes meet the camera.", "Its eyes look ahead."],
    ["It turns, facing the camera.", "It turns, facing ahead."], ["It turns to the camera and lifts the lamp.", "It turns to look ahead and lifts the lamp."],
  ]) {
    const v = await uret([` ${bakis}`]);
    assert.doesNotMatch(v.metin, /⚠️/, bakis);
    assert.ok(v.is.sahne_promptlari[0].includes(` ${yeni} `), v.is.sahne_promptlari[0]);
  }
  for (const bakis of ["It runs, its back facing the camera.", "It stares into the lens of the old box."]) assert.match((await uret([` ${bakis}`])).metin, /kameraya bakıyor/, bakis);
  assert.doesNotMatch((await uret(["It looks at the door while the camera drifts closer."])).metin, /kameraya bakıyor/);
});

test("gerçekçi tarzların deri dokusu yalnız insan kahramana yazılır", async () => {
  const uret = async (karakter, tarz = "sinematik") => {
    const b = kur({ kv: { "wiz:k1": JSON.stringify({ tarz, fikir: "Kapı" }) }, groq: () => ({ ...paket(3), karakter }) });
    await b.dokun("/uret_sec k1");
    return b.kuyruk()[0].sahne_promptlari;
  };
  const adam = await uret("A rugged young man in his mid-twenties with hazel eyes, damp dark hair, a navy canvas jacket and brown boots");
  assert.ok(adam.every((x) => x.endsWith("visible skin pores, natural film grain, restrained color.")));
  for (const tarz of ["sinematik", "viral"]) {
    const baykus = await uret("A small brown owl with amber eyes, two feathered wings folded against its body, on taloned feet, wearing a scarf", tarz);
    assert.ok(baykus.every((x) => !x.includes("skin") && x.includes("true-to-life surface texture")), tarz);
  }
});

test("hikâye turu görüntüye en az 8 sn bırakır, söz payı yalnız editörden kesilir", async () => {
  const sureler = [];
  const asil = AbortSignal.timeout;
  AbortSignal.timeout = (ms) => { sureler.push(ms); return asil.call(AbortSignal, ms); };
  const saat = Date.now;
  let simdi = saat();
  Date.now = () => simdi;
  try {
    const b = kur({ groq: (g) => { if (!editor(g)) simdi += /senaristisin/.test(g.messages[0].content) ? 7000 : 5000; return paket(3); } });
    sureler.length = 0;
    await b.dokun("/uret kapı");
    // 24 sn bütçe: hikâye en çok 14 sn alır, 7 sn sürerse görüntüye 14, o da 5 sn sürerse editöre 24 - 12 - 4 = 8 sn kalır.
    assert.deepEqual(sureler.filter((x) => [14000, 8000].includes(x)), [14000, 14000, 8000], String(sureler));
  } finally {
    AbortSignal.timeout = asil;
    Date.now = saat;
  }
});

test("cümle uzunluğu anlatıcı sesinin okuma hızına göre denetlenir; ilk ve son cümle daha kısadır, seçilen ses senaryoya söylenir", async () => {
  const harf = (n, i) => `${["Kapı açılırken ", "Sular taşarken ", "Dağ yıkılırken "][i].repeat(9).slice(0, n - 7)}kaçtım.`;
  const uret = async (anlatici, uzunluklar, kv) => {
    const p = { ...paket(3), anlatici };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, seslendirme: harf(uzunluklar[i], i).replace(/\.$/, i ? "." : "!") }));
    const b = kur({ kv, groq: () => p });
    await b.dokun("/uret kapı");
    return { kusur: b.kuyruk()[0].kusurlar.join(), istek: b.kayit.groq[0].messages[1].content, son: b.kayit.groq.at(-1).messages[1].content };
  };
  assert.equal((await uret("sinematik", [72, 80, 72])).kusur, "");
  assert.equal((await uret("masal", [54, 62, 54])).kusur, "");
  for (const x of [[72, 80, 72], [54, 80, 54], [66, 62, 54], [54, 62, 66]]) assert.match((await uret("masal", x)).kusur, /uzun seslendirme/, x.join());
  assert.match((await uret("sinematik", [72, 45, 72])).kusur, /kısa seslendirme/);
  assert.match((await uret("masal", [72, 80, 72])).son, /İlk ve son cümle 6-8 kelime, en çok 54 harf, aradakiler 7-9 kelime, en çok 62 harf/);
  // Ses ayardan seçiliyse model başka ses seçemez ve sınırı baştan bilir.
  const elle = await uret("masal", [60, 68, 60], { wiz_anlatici: "korku" });
  assert.match(elle.istek, /"anlatici": "korku" .*değiştirme/);
  assert.match(elle.istek, /aradakiler 8-10 kelime, en çok 68 harf/);
  assert.equal(elle.kusur, "");
  // Dizinin ikinci bölümü yeniden yazılırken ses sabittir.
  const is = { id: "a", konu: "Tilki köprüyü geçer", tarz: "sinematik", sure: 15, sahneler: 3, yayin_turu: "short", anlatici: "masal", sahne_promptlari: ["x"], seslendirmeler: ["x"], dizi: { id: "d1", ad: "Tilki", bolum: 2, karakter: "A small red fox with a white tail tip", anlatici: "masal" } };
  const b = kur({ kv: { uret_kuyruk: JSON.stringify([is]) }, groq: () => paket(3) });
  await b.dokun("/uret_yenile a");
  assert.match(b.kayit.groq[0].messages[1].content, /"anlatici": "masal" .*değiştirme/);
});

test("başka alfabeden karışan harf sözde ve metinde kusurdur, öyle hashtag atılır", async () => {
  const dene = async (degis) => {
    const p = paket(3);
    degis(p);
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0];
  };
  const is = await dene((p) => { p.hashtagler = ["#kısaфильм", "#orman", "#hayat"]; });
  assert.deepEqual(is.etiketler, ["orman", "hayat"]);
  assert.deepEqual(is.kusurlar, []);
  assert.deepEqual((await dene((p) => { p.sahneler[1].seslendirme = "Robot ormanın içinde kapıya doğru бежит ve hiç durmadan koşar."; })).kusurlar, ["Türkçe olmayan harf"]);
  assert.deepEqual((await dene((p) => { p.ilk_yorum = "Kapıdan sızan 光 ilk göründüğünde ne düşündünüz?"; })).kusurlar, ["Türkçe olmayan harf"]);
});

test("07vl8b6t: kısa ve tekdüze sözler ile kısa başlık ayrı küçük istekle düzelir, görüntü promptları değişmez", async () => {
  const p = { ...paket(3), baslik: "Fenerin Gizli Gücü" };
  const kisa = ["Merdiven dönüyor, ama durmak lüks değil.", "Su kapıya kadar geldi ve fener söndü.", "Rüzgâr camı kırdı, geriye mum kaldı."];
  p.sahneler = p.sahneler.map((x, i) => ({ ...x, seslendirme: kisa[i] }));
  const soz = (g) => g.messages[1].content.includes('"seslendirmeler"');
  const iyi = [
    "Dev dalga geliyor ve bu feneri tek başıma yakmak zorundayım!",
    "Paslı kapı omzumun altında inliyor, peki arkamdaki su bekler mi?",
    "Islak merdivende ayağım kayıyor ama durmaya hiç vaktim yok.",
  ];
  const uret = async (cevap) => {
    const b = kur({ groq: (g) => (soz(g) ? cevap : p) });
    await b.dokun("/uret kapı");
    return { is: b.kuyruk()[0], metin: b.son().text, istek: b.kayit.groq.filter(soz) };
  };
  const ham = await uret({});
  assert.match(ham.metin, /kısa seslendirme, tekdüze anlatım, kısa başlık/);
  const a = await uret({ baslik: "Bu Feneri Kimse Yakmaya Cesaret Edemedi", seslendirmeler: iyi });
  assert.deepEqual(a.is.seslendirmeler, iyi);
  assert.equal(a.is.baslik, "Bu Feneri Kimse Yakmaya Cesaret Edemedi");
  assert.deepEqual(a.is.sahne_promptlari, ham.is.sahne_promptlari);
  assert.doesNotMatch(a.metin, /⚠️/);
  assert.equal(a.istek.length, 1);
  // Her söz kendi eksiğiyle yollanır; yalnız "kısa seslendirme" denince model aynı sözleri geri yolluyordu.
  assert.match(a.istek[0].messages[1].content, /durmak lüks değil\. \(KISA: 6 kelime; 7-9 kelime, en çok 64 harf olacak şekilde yeni bilgi ekleyerek uzat\)/);
  // Eksik ya da daha iyi olmayan yanıt eski sözleri ezmez; kusursuz paket bu isteği hiç atmaz.
  assert.deepEqual((await uret({ seslendirmeler: iyi.slice(0, 2) })).is.seslendirmeler, ham.is.seslendirmeler);
  const temiz = kur({ groq: () => paket(3) });
  await temiz.dokun("/uret kapı");
  assert.equal(temiz.kayit.groq.filter(soz).length, 0);
});

test("AI isteği + yanıt payı Groq'un dakikalık 8000 token sınırını aşmaz", async () => {
  const b = kur({ kv: { wiz_sure: "30" }, groq: () => paket(6) });
  await b.yaz("/uret " + "uzun bir konu anlatımı ".repeat(65));
  for (const g of b.kayit.groq) {
    const harf = g.messages.reduce((t, m) => t + m.content.length, 0);
    assert.ok(harf / 2.9 + g.max_tokens <= 7901 && g.max_tokens > 3000, `${harf} ${g.max_tokens}`);
  }
});

test("07vl8b6t videosundaki kusurlar: kahramansız dalga sahnesi ve sokak tarifiyle içeride geçen sahne yeniden yazdırılır", async () => {
  const DALGA = "The massive wave rises, its crest turning a deep, ominous green. The lighthouse beam strikes the wave directly, causing the water to shimmer and distort. The wave begins to split, sending shards of water flying in all directions.";
  const ODA = "He reaches the lighthouse room and twists the massive glass lens with both hands. The heavy glass groans as it aligns.";
  const SOKAK = "A crumbling stone coastal village at night, featuring wet cobblestone streets and weathered wooden fishing boats moored in the harbor";
  const ADAM = "A rugged young man in his mid-twenties with hazel eyes, damp dark hair, a navy canvas jacket and sturdy brown boots";
  const uret = async (karakter, dunya, sahneMetni) => {
    const p = { ...paket(3), karakter, dunya };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, prompt: (i === 1 ? sahneMetni : "He sprints up the wet stone steps.") + ` Rain number ${i} explodes off the rough stone wall and runs down in thin streams.`.repeat(6) }));
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    const e = b.kayit.groq.find(editor);
    return b.son().text + e.messages[1].content.split("Şunları sırayla")[0];
  };
  assert.match(await uret(ADAM, SOKAK, DALGA), /kahramanın eylemi olmayan sahne/);
  assert.match(await uret(ADAM, SOKAK, ODA), /iç mekânda geçiyor/);
  // Kahraman dalgaya karşı bir şey yapınca, kahraman insan değilken ya da dünya tarifi içeriyi anlatınca uyarı yok.
  assert.doesNotMatch(await uret(ADAM, SOKAK, "He dives behind the wall. " + DALGA), /eylemi olmayan|iç mekân/);
  assert.doesNotMatch(await uret("A towering ancient stone lighthouse with a rusted iron door, peeling white paint and one round glass lamp", SOKAK, DALGA), /eylemi olmayan/);
  assert.doesNotMatch(await uret(ADAM, "A round lantern room at night with wet stone walls, an iron floor and one huge glass lens in the middle", ODA), /iç mekân/);
  for (const yer of ["child's bedroom", "village bakery", "spaceship"]) {
    assert.doesNotMatch(await uret(ADAM, `A small ${yer} at night with worn wooden walls and one brass lamp`, "He leaps across the room and grabs the lamp under the low ceiling."), /iç mekân/);
  }
  // they, yalnız kahraman tarifi çoğulsa kahramandır.
  const ONLAR = "They sprint across the bridge and leap over the broken planks.";
  const COCUKLAR = "Two young boys with curly black hair, matching yellow raincoats, red rubber boots and small canvas backpacks";
  assert.doesNotMatch(await uret(COCUKLAR, SOKAK, ONLAR), /eylemi olmayan/);
  assert.match(await uret(ADAM, SOKAK, "The green waves rise and they crash over the stone wall."), /eylemi olmayan/);
  assert.match(await uret("A tired astronaut in a scratched white suit with an orange visor, grey gloves and a small blue flag patch", SOKAK, DALGA), /eylemi olmayan/);
});

test("ana mekânı yeniden yazan yer alanı ana mekânın kendisidir; editörün yarıda kestiği tarif tam hâliyle kalır", async () => {
  const KULUBE = "Interior of a small wooden lighthouse cottage, rough timber walls, stone floor, a heavy oak door on the left, a stone fireplace on the right at night";
  const ODA = "Inside the small round lantern room of the lighthouse, tall panes in iron frames, one massive glass lens";
  const uret = async (yerler, dunya, duzelt = (x) => x) => {
    const p = { ...paket(yerler.length), dunya };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, yer: yerler[i] }));
    const b = kur({ groq: (g) => (editor(g) ? duzelt(structuredClone(p)) : p) });
    await b.dokun("/uret kapı");
    return { yer: b.kuyruk()[0].sahne_promptlari.map((x) => x.split(". ")[1]), metin: b.son().text };
  };
  // Gerçek modelin yazdığı: kulübedeki sahneler kapısını ve ocağını kaybediyor, "ana mekâna hiç dönmüyor" diye boşuna düzelttiriliyordu.
  const a = await uret(["", ODA, "Inside the small wooden lighthouse cottage, rough timber walls, stone floor"], KULUBE);
  assert.deepEqual([a.yer[0], a.yer[2]], [KULUBE, KULUBE]);
  assert.match(a.yer[1], /^Inside the small round lantern room of the lighthouse, tall panes/);
  assert.doesNotMatch(a.metin, /ana mekâna hiç/);
  // Dışarıdan görünen kulübenin içi başka yerdir; iskelenin altındaki deniz de iskele değildir.
  const disi = await uret(["", "Inside the small wooden cabin, plank walls and an iron stove", ""], "A small wooden cabin on a frozen lake at night, snow-covered pines, one brass lamp by the door");
  assert.match(disi.yer[1], /^Inside the small wooden cabin, plank walls/);
  const kisa = await uret(["", ODA, ""], KULUBE, (p) => {
    p.sahneler[1].yer = "Inside the small round lantern room of the lighthouse";
    return p;
  });
  assert.match(kisa.yer[1], /tall panes in iron frames, one massive glass lens/);
  // Editör çelişen vakti atmışsa kestiği yer geri gelmez.
  const vakitli = await uret(["", `${ODA} at sunset`, ""], KULUBE, (p) => { p.sahneler[1].yer = ODA; return p; });
  assert.doesNotMatch(vakitli.yer[1], /sunset/);
});

test("başka yerde geçen sahnede dünya tarifi yerine o yer yazılır; aynı yer aynı cümleyle geçer, hikâye ana mekânda başlar", async () => {
  const ODA = "Inside the small round lantern room at the top of the old lighthouse, tall panes in iron frames, one massive glass lens.";
  const uret = async (yerler, ek = {}) => {
    const p = { ...paket(yerler.length), ...ek };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, yer: yerler[i] }));
    const b = kur({ kv: { wiz_sure: String(yerler.length * 5) }, groq: () => p });
    await b.dokun("/uret kapı");
    const is = b.kuyruk()[0];
    assert.equal(is.sahne_promptlari.length, yerler.length);
    return { sahneler: is.sahne_promptlari, metin: b.son().text, yer: is.sahne_promptlari.map((x) => x.split(". ")[1]), dunya: p.dunya };
  };
  const a = await uret([ODA, "", ODA, "the small round lantern room on top of the old lighthouse, tall panes in iron frames, one massive glass lens", "On the mossy roof! high above the pine forest.", ""]);
  const oda = ODA.replace(/\.$/, "");
  assert.deepEqual(a.yer, [a.dunya, a.dunya, oda, oda, "Elsewhere, on the mossy roof high above the pine forest, warm amber light and deep green shadows", a.dunya]);
  assert.doesNotMatch(a.metin, /⚠️/);
  const hep = await uret(["", ODA, ODA]);
  assert.deepEqual(hep.yer, [hep.dunya, oda, hep.dunya]);
  assert.match(hep.metin, /ana mekâna hiç dönmüyor/);
  // 312. deneme: duvardaki çatlak ikinci karede koridorda, üçüncüde hava kilidindeydi. Yarığı gösteren iki sahne birlikte ana mekâna döner; yarık yoksa ortadaki sahne kendi yerinde kalır.
  const US = "Interior of a circular lunar base corridor, metallic silver walls, polished dark grey flooring", KILIT = "Inside the small round airlock, metallic silver walls";
  const catlak = async (...sozler) => {
    const p = { ...paket(3), dunya: US };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, yer: i ? KILIT : "", prompt: `${x.prompt} ${i ? sozler[i - 1] : ""}`.trim() }));
    const b = kur({ kv: { wiz_sure: "15" }, groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0].sahne_promptlari.map((x) => x.split(". ")[1]);
  };
  assert.deepEqual(await catlak("Dust is sucked toward the thin crack in the wall.", "He presses a patch over the crack in the silver wall."), [US, US, US]);
  assert.equal((await catlak("Dust drifts past the wall.", "He presses a patch over the crack in the silver wall.")).filter((x) => x.startsWith(KILIT)).length, 1);
  // 259. deneme: dışarıda geçen filmde "illuminating the entire shelter" diyen final sığınaktan fırtınanın ortasına taşınmaz (45. paket).
  const SIGINAK = "Inside the dark metal shelter, made of corrugated iron and rusted beams", COL = "The desolate industrial wasteland features rusted steel structures and crumbling concrete ruins. The dark metal shelter stands on the right";
  const sonSahne = async (soz) => {
    const p = { ...paket(3), dunya: COL };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, yer: i ? SIGINAK : "", prompt: i === 2 ? `${x.prompt} ${soz}` : x.prompt }));
    const b = kur({ kv: { wiz_sure: "15" }, groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0].sahne_promptlari[2];
  };
  assert.match(await sonSahne("Blue light erupts from the box, illuminating the entire shelter."), /Inside the dark metal shelter/);
  assert.doesNotMatch(await sonSahne(""), /Inside the dark metal shelter/);
  // Suya giren kahraman iskelede çizilmesin diye deniz ayrı yerdir; aynı fırtına orada da görünür. Su altında ve içeride gökyüzü yazılmaz.
  const ISKELE = "A narrow stone harbor pier of wet granite slabs. The open water lies on the left, one brick warehouse stands on the right. Stormy late afternoon, heavy slate-gray clouds, cold diffuse light, a palette of gray, teal and rust";
  const DENIZ = "Elsewhere, out in the rough gray sea below the granite pier wall, steep choppy waves and white foam all around";
  const DIP = "Elsewhere, deep under water above the sandy seabed, green weed on every side";
  const ilkCumle = (x) => x.split(/(?<=[a-z])\. (?=[A-Z])/)[1];
  const su = await uret(["", DENIZ, DIP, "", ODA], { dunya: ISKELE });
  assert.equal(ilkCumle(su.sahneler[1]), `${DENIZ}, stormy late afternoon, heavy slate-gray clouds, cold diffuse light`);
  assert.doesNotMatch(ilkCumle(su.sahneler[2]) + ilkCumle(su.sahneler[4]), /clouds/);
  assert.equal((await uret(["", DENIZ, ""], { dunya: ISKELE.replace("heavy", "under a sky of heavy") })).yer[1].match(/sky/g).length, 1);
  const lamba = await uret(["", DENIZ, ""], { dunya: "A small bakery at night with worn wooden walls, warm light from one brass lamp" });
  assert.equal(lamba.yer[1], `${DENIZ}, at night`);
  // Dünya tarifi düşünce vakit de düşmesin: pencereli odada dışarısı, penceresiz yerde yalnız vakit yazılır.
  const MAGARA = "Inside a narrow wet cave with rough black walls";
  for (const [vakit, oda1, magara] of [
    ["at night under a violent storm", ", dark stormy night outside the windows", ", at night"],
    ["at sunset", ", sunset outside the windows", ", at sunset"],
    ["in the bright afternoon", ", daylight outside the windows", ""], // sahneler fener ışığında geçer: mağaranın içine gün ışığı yazılmaz (364, 369. denemeler)
    ["on foggy ground at night", ", dark foggy night outside the windows", ", at night"],
    ["in a thunderstorm at night", ", dark stormy night outside the windows", ", at night"],
    ["on rocky terrain by a train station at night", ", dark night outside the windows", ", at night"],
    ["in a rainforest with a snow globe and a storm lantern at night", ", dark night outside the windows", ", at night"],
  ]) {
    const v = await uret(["", ODA, "", ODA, MAGARA], { dunya: `A pine forest with one round mossy stone door, wet roots and tall ferns ${vakit}` });
    assert.deepEqual([v.yer[1], v.yer[3], v.yer[4]], [oda + oda1, oda + oda1, MAGARA + magara]);
    assert.doesNotMatch(v.metin, /vakit değişiyor/);
  }
  const bas = await uret(["", "", ""], { sahneler: paket(3).sahneler.map((x) => ({ ...x, prompt: "Inside the tower, it climbs. " + x.prompt })) });
  assert.ok(bas.sahneler.every((x) => x.includes(". Here inside the tower, it climbs. ")));
  // Ana mekân tarifi, yer sanılmasın diye bu iki sözcükle başlamaz.
  const ic = await uret(["", "", ""], { dunya: "Inside a round lantern room at night with wet stone walls and an iron floor" });
  assert.equal(ic.yer[0], "Interior of a round lantern room at night with wet stone walls and an iron floor");
});

test("gökyüzü rengi yalnız dünya tarifinden gelir; sahnenin yazdığı renk koddan düşer, düşmeyen yeniden yazdırılır", async () => {
  const gok = async (ek, dunya) => {
    const v = await uret((p) => { p.sahneler[1].prompt += ek; if (dunya) p.dunya = dunya; });
    return { son: v.son, sahne: v.is.sahne_promptlari[1] };
  };
  const GRI = "A misty pine forest under a heavy grey sky with one round moss-covered stone door taller than a man and warm amber light";
  const iz = sahne(2).prompt.split(/(?<=\.)\s/)[0];
  for (const [ek, kalan, giden, dunya] of [
    // Yalnız göğü anlatan cümle ya da yan cümle çıkar, sıfat düşer; cümledeki iş kalır.
    [" The clouds are tinted violet above the trees.", iz, /clouds|violet/],
    [" The sky slowly turns red.", iz, /\bsky\b/],
    [" A pink sky opens above the trees.", "A sky opens above the trees.", /pink/],
    [" It crosses under a violet evening sky.", "It crosses under an evening sky.", /violet/],
    [" It climbs, clouds tinted violet, rain on its lamp.", "It climbs, rain on its lamp.", /violet/],
    [" It leaps as the sky glows deep orange behind it.", "It leaps.", /orange/],
    [" The sky glows orange and it lifts the stone.", "It lifts the stone.", /orange/],
    [" It climbs under a sky streaked with pink and gold.", "It climbs under a sky.", /pink|gold\b/],
    // Dünya göğün rengini söylüyorsa sahne de onu söyler.
    [" The clouds are tinted deep violet above the trees.", "The clouds are tinted grey above the trees.", /violet/, GRI],
    [" An orange sky opens.", "A grey sky opens.", /orange/, GRI],
    [" The sky turns a deep crimson.", "The sky turns grey.", /crimson/, GRI],
  ]) {
    const v = await gok(ek, dunya);
    assert.doesNotMatch(v.son, /⚠️/, ek);
    assert.ok(v.sahne.includes(kalan), `${ek} -> ${v.sahne}`);
    assert.doesNotMatch(v.sahne, giden, ek);
  }
  // Rengi ayıklamak işi de götürecekse cümleye dokunulmaz, kusur yazılır.
  for (const ek of [" It leaps as the sky turns red and the bridge breaks.", " It lifts a red kite, clouds behind it."]) {
    const v = await gok(ek);
    assert.match(v.son, /gökyüzü rengi değişiyor/, ek);
    assert.ok(v.sahne.includes(ek), ek);
  }
  // Dünya tarifindeki renk, gökyüzüyle ilgisiz renk ve toz bulutu serbesttir.
  for (const ek of [" Deep green clouds of mist roll past.", " Its red scarf snaps in the wind.", " Under the open sky, its red scarf snaps.", " The sky above the red roofs is wide.", " A cloud of red dust rises."]) {
    const v = await gok(ek);
    assert.doesNotMatch(v.son, /⚠️/, ek);
    assert.ok(v.sahne.includes(ek.trim()), ek);
  }
});

test("durağan açılan sahnede kahramanın işi öne geçer; öne alınacak iş yoksa ya da yarım kalacaksa yeniden yazdırılır", async () => {
  const sahneli = async (metin, ek = () => {}) => {
    const v = await uret((p) => { p.sahneler[1].prompt = `${metin} ${"Warm lantern light rolls over wet leaves and mossy stones in the forest. ".repeat(6)}`; ek(p); });
    return { son: v.son, sahne: v.is.sahne_promptlari[1] };
  };
  const adam = (p) => { p.karakter = "A 70-year-old fisherman with a grey beard, rough hands and a yellow raincoat"; p.sahneler.forEach((x, i) => { if (i !== 1) x.prompt = x.prompt.replaceAll("It walks", "He walks").replaceAll("The robot", "The fisherman"); }); };
  for (const [metin, sira, ek] of [
    ["The robot stands still before the round door. It lifts the heavy brass lid with both arms.", "It lifts the heavy brass lid with both arms. The robot stands before the round door."],
    ["He stares at the dark water. Rain falls. He grabs the frayed rope and hauls it up.", "He grabs the frayed rope and hauls it up. He stares at the dark water. Rain falls.", adam],
  ]) {
    const v = await sahneli(metin, ek);
    assert.doesNotMatch(v.son, /hareketsiz sahne/, metin);
    assert.ok(v.sahne.includes(sira), v.sahne);
  }
  for (const [metin, ek] of [["It stands before the gate. It pushes it open with both arms."], ["It waits beside the door. Waves crash over the pier."], ["He watches the boy. The boy climbs over the wall.", adam]]) {
    const v = await sahneli(metin, ek);
    assert.match(v.son, /hareketsiz sahne/, metin);
    assert.ok(v.sahne.includes(metin.split(". ")[0]), metin);
  }
});

test("sınırı aşan sahnede önce kameranın son ayrıntıları, sonra ortak dünya tarifi kısalır; iş, ölçek ve vakit kalır", async () => {
  const YONLU = "A small stone harbour at night with a long wet wooden pier on the left. A tall white lighthouse stands on the right. Black waves beat the rough granite wall and white foam covers the old iron rings. Three empty fishing boats with peeling green paint rock beside the pier. Coils of thick brown rope and broken wooden crates lie on the wet stones";
  const IS = "It hauls the thick frayed rope over its dented shoulder";
  const yaz = (eylem, kamera) => uret((p) => {
    p.dunya = YONLU;
    for (const x of p.sahneler) x.prompt = `${eylem}. Cold rain streaks through the lamp light. ${kamera}.`;
  });
  const uzun = (n) => Array.from({ length: n }, (_, i) => `${["soft rim light on the wet stones", "slow push-in toward the lantern", "shallow focus on the frayed rope", "rain drops in the near foreground"][i % 4]}`).join(", ");
  const az = await yaz(IS, `An over-the-shoulder tracking shot follows from close behind, 35mm lens, ${uzun(40)}`);
  assert.doesNotMatch(az.son, /sınırı aşan/);
  for (const x of az.is.sahne_promptlari) {
    assert.ok(x.length <= 1600 && x.includes(`${IS}. `) && x.includes("An over-the-shoulder tracking shot follows from close behind, 35mm lens, soft rim"), x);
    assert.ok(x.includes("Black waves beat"), "kamera kısalınca sığıyorsa dünyaya dokunulmaz");
  }
  const cok = await yaz(`${IS} ${"and drags the heavy rusted iron hook over the rough wet granite stones ".repeat(13).trim()}`, "An over-the-shoulder tracking shot follows from close behind, 35mm lens");
  assert.doesNotMatch(cok.son, /sınırı aşan/);
  const dunya = cok.is.sahne_promptlari.map((x) => x.match(/A small stone harbour[\s\S]*?(?=\. It hauls)/)[0]);
  assert.equal(new Set(dunya).size, 1, "dünya bütün sahnelerde aynıdır");
  assert.ok(dunya[0].length < YONLU.length && /at night[\s\S]*on the left[\s\S]*on the right/.test(dunya[0]), dunya[0]);
  assert.ok(cok.is.sahne_promptlari.every((x) => x.length <= 1600));
  assert.match((await yaz(`${IS} ${"and drags the heavy rusted iron hook over the rough wet granite stones ".repeat(20).trim()}`, "A tracking shot")).son, /sınırı aşan/);
});

test("pod işi bitirirken eklenen iş ezilmez: bitenler ayrı tutulur, kuyruk anahtarına yazılmaz", async () => {
  const b = kur({ kv: { uret_kuyruk: JSON.stringify([{ id: "a1", baslik: "Biten" }, { id: "b2", baslik: "Bekleyen" }]) } });
  const once = b.store.get("uret_kuyruk");
  await b.api("/kuyruk_api/done", { id: "a1", sessiz: true });
  assert.equal(b.store.get("uret_kuyruk"), once);
  assert.deepEqual((await b.api("/kuyruk_api")).queue.map((k) => k.id), ["b2"]);
  await b.dokun("/uret_sil b2");
  assert.deepEqual(b.kuyruk(), []);
});

test("aynı düğmeye çift basmak ikinci işi veya ikinci podu oluşturmaz; sonra yeniden kullanılabilir", async () => {
  const b = kur({ kv: { "wiz:k1": JSON.stringify([{ fikir: "Işık saçan kapı", tarz: "anime" }]) }, groq: () => paket(3) });
  const hizli = globalThis.fetch; // gerçek servisler anında yanıt vermez; dokunuşlar üst üste binsin
  globalThis.fetch = async (...a) => { await new Promise((r) => setTimeout(r, 15)); return hizli(...a); };
  await Promise.all([b.dokun("/uret_sec k1.0"), b.dokun("/uret_sec k1.0")]);
  assert.equal(b.kuyruk().length, 1);
  await Promise.all([b.dokun("/uret_baslat"), b.dokun("/ac")]);
  assert.equal(b.kayit.runpod.filter((g) => g.islem === "ac").length, 1);
  await b.dokun("/uret_sec k1.0");
  assert.equal(b.kuyruk().length, 2);
});

test("senaryo hatası Oto-Fabrika'yı 60 sn susturmaz; pod yine de kapanırsa kalan sayı bildirilir", async () => {
  const b = kur({ pods: [acikPod], kv: { otofabrika_mode: "on", otofabrika_kalan: "2" } });
  await b.api("/kuyruk_api");
  const bekle = Number(b.store.get("otofabrika_bekle")) - Date.now();
  assert.ok(bekle > 0 && bekle <= 20000, String(bekle));
  await b.api("/kuyruk_api/done", { kapaniyor: true, message: "Pod kapatılıyor" });
  assert.match(b.son().text, /2 video üretilmedi/);
  assert.equal(dugmeler(b.son())[0].callback_data, "/otofabrika ac 2");
});

test("Rastgele hiçbir yoldan konu listesi göstermez: eski düğmeler, menüler ve yazılı istek", async () => {
  const menuler = kur();
  const yollar = new Set(["/uret_tarz karisik", "/uret_tarz"]);
  for (const ekran of ["/panel", "/kat_video"]) {
    await menuler.dokun(ekran);
    const d = dugmeler(menuler.son()).find((x) => x.text.includes("Rastgele"));
    assert.ok(d, ekran);
    yollar.add(d.callback_data);
  }
  const dene = async (is) => {
    const b = kur({ groq: (g) => (kararIstegi(g) ? undefined : paket(3)) });
    await is(b);
    assert.equal(b.kuyruk().length, 1);
    assert.ok(!b.kayit.tg.some((m) => /KONU SEÇ/.test(m.text || "")));
    assert.ok(!b.acti());
  };
  for (const yol of yollar) await dene((b) => b.dokun(yol));
  for (const yazi of ["🎲 Rastgele", "rasgele", "rastgele konu seç", "Rastgele video yap"]) await dene((b) => b.yaz(yazi));
});

test("selamın ardındaki kısa söz tek başınaymış gibi okunur", async () => {
  const ekran = async (yazi) => { const b = kur(); await b.yaz(yazi); return b.son()?.text; };
  for (const [selamli, duz] of [["günaydın kanka panel", "panel"], ["selam kanka yardım", "yardım"], ["iyi akşamlar tarzlar", "tarzlar"]]) assert.equal(await ekran(selamli), await ekran(duz), selamli);
});

test("Rastgele eski konuları hatırlar: ekleri değişmiş tekrar elenir, sıradaki modele yeni konu yazdırılır", async () => {
  const eski = "Emekli marangoz Cem dağ köyündeki eski kulenin çatısında sönen mum ışığını yeniden yakar";
  const tekrar = "Marangoz Cem emekliliğinde dağ köyünün kulesinde, çatıdaki mumun ışığını yakmaya tırmanır";
  const taze = "Uçmayı bilmeyen penguen buz pistinde rakip martıyı kızakla geçip kupayı düşürür";
  const doldur = Array.from({ length: 151 }, (_, i) => `konu${i}a konu${i}b konu${i}c konu${i}d`);
  let n = 0;
  const b = kur({
    kv: { konu_gecmisi: JSON.stringify([eski, ...doldur]), son_tarzlar: JSON.stringify(["korku", "anime"]) },
    groq: (g) => (kararIstegi(g) ? { adaylar: [aday(n++ ? taze : tekrar, 9, { tarz: "viral" })] } : paket(6)),
  });
  await b.dokun("/uret_rastgele");
  assert.equal(n, 2);
  assert.equal(b.kuyruk()[0].konu, taze);
  const gecmis = JSON.parse(b.store.get("konu_gecmisi"));
  assert.deepEqual([gecmis.length, gecmis.at(-1), gecmis.includes(eski)], [150, taze, false]);
  // Metin listesinden düşen konu dizinde kalır: aynı hikâye yine elenir.
  n = 0;
  await b.dokun("/uret_rastgele");
  assert.equal(n, 3);
  assert.notEqual(b.kuyruk()[1].konu, tekrar);
  assert.deepEqual(JSON.parse(b.store.get("son_tarzlar")).slice(0, 3), ["korku", "anime", "viral"]);
  const istek = b.kayit.groq.find(kararIstegi).messages[1].content;
  assert.ok(!istek.includes("- korku:") && !istek.includes("- anime:"));
  assert.equal(istek.match(/^- [a-z]+: /gm).length, 14); // kurayla gelen dokuz gerçekçi ve beş çizilen tarz
});

// Dizinde üç konu varken sıra gerçekten yaşanmış olaydadır.
const ucKonu = JSON.stringify(["Marangoz kulede mumu yakar", "Penguen buz pistinde kupayı düşürür", "Balıkçı fırtınada feneri taşır"]);
const gercekPaket = (n, ek = {}) => ({ ...paket(n), ...ek });

test("dört konudan biri gerçekten yaşanmış olaydır: konu yazdırılmaz, yazar yalnız bilinenleri görür, açıklama bunu söyler", async () => {
  const b = kur({ kv: { konu_gecmisi: ucKonu }, groq: () => gercekPaket(5) });
  await b.dokun("/uret_rastgele");
  const [is] = b.kuyruk();
  const olay = gercekOlay(is.konu);
  assert.ok(olay);
  assert.equal(b.kayit.groq.filter(kararIstegi).length, 0);
  assert.deepEqual([is.tarz, is.sure, is.sahneler], [olay.tarz, 25, 5]);
  assert.ok(is.aciklama.endsWith(GERCEK_NOTU));
  const [hikaye, goruntu] = ["Şimdi SENİN konun", "Her sahneye aynen eklenen görsel stil"].map((x) => b.kayit.groq.map((g) => g.messages.at(-1).content).find((m) => m.includes(x)));
  for (const x of olay.olgular) assert.ok(hikaye.includes(x));
  assert.ok(!hikaye.includes('"final_adaylari"') && goruntu.includes(olay.donem));
  assert.match(b.son().text, /iki ayrı kaynaktan doğrulandı/);
  // Anlatılan olay bir daha gelmez.
  assert.ok(JSON.parse(b.store.get("konu_gecmisi")).includes(is.konu));
});

test("yaşanmış olayı süsleyen söz videoya girmez: uydurma başlık geri çevrilir, bilgisini söylemeyen sahne bilginin kendisini okur", async () => {
  let n = 0;
  const b = kur({
    kv: { konu_gecmisi: ucKonu },
    groq: (g) => {
      const p = gercekPaket(5);
      if (!g.messages.at(-1).content.includes("Şimdi SENİN konun")) return p;
      if (!n++) p.baslik = "Tam 1987 Kilometre Yürüyen Kahraman";
      p.sahneler[1].seslendirme = "Tam 1987 kilometre boyunca hiç durmadan karların içinde yürüdü.";
      return p;
    },
  });
  await b.dokun("/uret_rastgele");
  const [is] = b.kuyruk();
  assert.ok(n >= 2);
  assert.ok(!JSON.stringify(is).includes("1987"));
  const { olgular } = gercekOlay(is.konu);
  assert.equal(is.seslendirmeler[1], `${olgular[1]}.`);
  assert.equal(is.seslendirmeler[4], `${olgular[4]}.`);
});

test("elle yazılan bilinen olay kaynaklı bilgilerle, bilinen çağ doğru görünümle yazılır", async () => {
  const istekler = (b) => ["Şimdi SENİN konun", "Her sahneye aynen eklenen görsel stil"].map((x) => b.kayit.groq.map((g) => g.messages.at(-1).content).find((m) => m.includes(x)));
  const b = kur({ groq: () => paket(3) });
  await b.yaz("/uret Nasreddin Hoca göle maya çalıyor");
  const [hikaye, goruntu] = istekler(b);
  assert.ok(hikaye.includes("Bu, bir Nasreddin Hoca fıkrası. Bilinenler") && hikaye.includes("ya tutarsa") && !hikaye.includes('"final_adaylari"') && !hikaye.includes("GERÇEKTEN YAŞANDI"));
  assert.ok(goruntu.includes("large round white turban") && goruntu.includes("Bilinen kişinin adını hiçbir alanda yazma") && !goruntu.includes("gerçekten yaşandı"));
  const [is] = b.kuyruk();
  assert.ok(is.aciklama.endsWith("Kaynak: bir Nasreddin Hoca fıkrası. Görüntüler yapay zekâyla çizildi."));
  assert.equal(is.seslendirmeler.at(-1).includes("ya tutarsa"), true);
  // Yanına kendi hikâyesini yazdıysa hikâye onundur, yalnız görünüş korunur.
  const c = kur({ groq: () => paket(3) });
  await c.yaz("/uret Nasreddin Hoca pazarda karpuz satarken eşeği karpuzları yiyor");
  const [h, g] = istekler(c);
  assert.ok(h.includes('"final_adaylari"') && h.includes("hazırcevap") && g.includes("large round white turban"));
});

test("çok kısa yazılan konu eksiğini tamamlar, iş emri olan konu da işin duruşunu ve kahramanın kimliğini alır", async () => {
  const yazdir = async (konu, emir) => {
    const b = kur({ groq: (g) => (g.messages.at(-1).content.includes("Bunu iş emrine çevir") ? emir : paket(3)) });
    b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
    await b.yaz(`/uret ${konu}`);
    await b.env.YAZAR.calistir();
    return ["Şimdi SENİN konun", "Her sahneye aynen eklenen görsel stil", "Bunu iş emrine çevir"].map((x) => b.kayit.groq.map((g) => g.messages.at(-1).content).find((m) => m.includes(x)) || "");
  };
  const bos = { kisiler: [], yer: "", olaylar: [], bilgi: [], son: "", ayrinti: [], sozler: [], istemez: [], duygu: "", gorunum: "", baslik: "" };
  const [h, g, e] = await yazdir("iki adam dövüşüyor", { ...bos, kisiler: [{ ad: "iki adam" }], olaylar: ["İki adam dövüşüyor."], ozet: "İki adamın dövüşmesinin anlatıldığı bir video." });
  assert.ok(h.includes('SENİN konun: "İki adam dövüşüyor."')); // konu videonun tarifi değil, olayın kendisidir
  assert.ok(e && h.includes("İŞ EMRİ") && h.includes("Konu kısa yazılmış") && h.includes("aralarında bir kol boyu mesafeyle"));
  assert.ok(g.includes("aralarında bir kol boyu mesafeyle"));
  // Veren ile alanı değiştiren iş emri düzelir: olay, konuyu yazanın kendi cümlesidir. Emir ayrıntı eklediyse ya da olay birden çoksa dokunulmaz.
  const [r] = await yazdir("kız çocuğu ağlayan robota çiçek veriyor", { ...bos, kisiler: [{ ad: "kız çocuğu" }, { ad: "robot" }], olaylar: ["Ağlayan robot, kız çocuğuna çiçek veriyor."], ozet: "Bir kız çocuğunun, ağlayan bir robota çiçek verdiği anı konu alan kısa bir video." });
  assert.ok(r.includes('SENİN konun: "Kız çocuğu ağlayan robota çiçek veriyor."') && r.includes("1) Kız çocuğu ağlayan robota çiçek veriyor.") && !r.includes("kız çocuğuna çiçek"));
  const [k] = await yazdir("iki adam dövüşüyor çok heyecanlı olsun", { ...bos, kisiler: [{ ad: "iki adam" }], olaylar: ["İki adam dövüşüyor."], ozet: "İki adam sokakta heyecanla dövüşüyor." });
  assert.ok(k.includes("1) İki adam dövüşüyor.") && !k.includes("dövüşüyor çok heyecanlı olsun."));
  const [c] = await yazdir("köpek kediyi kovalıyor, sonra kedi ağaca çıkıyor", { ...bos, kisiler: [{ ad: "köpek" }, { ad: "kedi" }], olaylar: ["Kedi köpeği kovalıyor.", "Kedi korkup ağaca çıkıyor."], ozet: "Bir kedinin köpeği kovalaması ve ağaca çıkması anlatılıyor." });
  assert.ok(c.includes("1) Köpek kediyi kovalıyor.\n2) Kedi korkup ağaca çıkıyor.") && !c.includes("Kedi köpeği"));
  // Özet yalnız videoyu tarif ediyorsa konu onun kendi cümlesidir: "gece" ve "Atatürk'ü bekleyen" düşmez (299, 307. denemeler). Sipariş cümlesinde olaylar kalır.
  const [n] = await yazdir("gece otobüste uyuyan çocuk", { ...bos, kisiler: [{ ad: "çocuk" }], olaylar: ["Çocuk otobüste uyuyor."], ozet: "Gece vaktinde bir otobüste uyuyan bir çocuğun hikâyesi anlatılıyor." });
  assert.ok(n.includes('SENİN konun: "Gece otobüste uyuyan çocuk."'));
  const [a] = await yazdir("annem beni tanımadı", { ...bos, ozet: "Anlatıcının annesinin onu tanıyamadığı durumun işlendiği bir video isteniyor." });
  assert.ok(a.includes('SENİN konun: "Annem beni tanımadı."') && a.includes("nazik ama yabancı bir yüzle"));
  const [v] = await yazdir("kedi ağaçtan inemiyor videosu yap", { ...bos, kisiler: [{ ad: "kedi" }], olaylar: ["Kedi ağaçtan inemiyor."], ozet: "Kedinin ağaçtan inemediğini anlatan bir video." });
  assert.ok(v.includes('SENİN konun: "Kedi ağaçtan inemiyor."'));
  // İşin satırı önce onun cümlesinde aranır: özet cümleyi çevirince ip köprü çığa kayıyordu (231. deneme).
  const [q, qg] = await yazdir("Çığ altında kalan köye ip köprüden erzak taşıyan genç kız", { ...bos, kisiler: [{ ad: "genç kız" }], olaylar: ["Genç kız ip köprü üzerinden erzak taşır."], ozet: "Çığ altında kalan bir köyde, genç bir kız ip köprü üzerinden erzak taşıyarak köye yardım etmeye çalışıyor." });
  assert.ok(q.includes("İp köprüyü iki yandan") && qg.includes("İp köprüyü iki yandan"));
  // Kişisi yazılmayan konuda "başkası eklenmez" denmez: olayı yaşayan biri gerekir.
  const [d] = await yazdir("deprem oluyor evde", { ...bos, olaylar: ["Evde deprem oluyor."], ozet: "Bir evde deprem oluyor." });
  assert.ok(d.includes("tek bir kahraman ve belirli tek bir yer seç") && !d.includes("Kişiler ve yerler iş emrindekilerdir"));
  // Yeri ve olayları anlatılan konu tamamlanmaz: hikâye onundur.
  const [u] = await yazdir("iki adam iskelede dövüşüyor sonra biri suya düşüyor öteki onu kurtarıyor", { ...bos, kisiler: [{ ad: "iki adam" }], yer: "iskele", olaylar: ["İki adam dövüşür.", "Biri suya düşer.", "Öteki onu kurtarır."], ozet: "İki adam iskelede dövüşür, biri suya düşer, öteki onu kurtarır." });
  assert.ok(!u.includes("Konu kısa yazılmış") && u.includes("Kişiler ve yerler iş emrindekilerdir"));
  // Bilinen olay iş emrine çevrilmez.
  const [f, , fe] = await yazdir("İstanbul'un fethi", { ...bos, olaylar: ["x"], ozet: "İstanbul'un fethi anlatılıyor işte." });
  assert.ok(!fe && f.includes("GERÇEKTEN YAŞANDI") && f.includes("karadan, tepenin üstünden"));
});

test("Gerçekten Yaşanmış düğmesi beş olay listeler; seçilen olay kendi bilgileriyle yazılır", async () => {
  const b = kur({ groq: () => paket(4) });
  await b.dokun("/uret_tarz yasanmis");
  const secim = dugmeler(b.son()).filter((d) => d.callback_data.startsWith("/uret_sec "));
  assert.equal(secim.length, 5);
  assert.ok(!b.store.has("konu_gecmisi")); // yalnız bakılan olay anlatılmış sayılmaz
  await b.dokun(secim[2].callback_data);
  assert.ok(b.son().text.includes(b.kuyruk()[0].konu) && gercekOlay(b.kuyruk()[0].konu));
  // Aynı olay çizimle de anlatılır: beş ayrı görünüm, olay yine gerçek.
  await b.dokun("/uret_tarz yasanmis cizim");
  await b.dokun(dugmeler(b.son()).find((d) => d.callback_data.startsWith("/uret_sec ")).callback_data);
  const is = b.kuyruk()[1];
  assert.ok(gercekOlay(is.konu) && cizgiDunyasi(is.tarz) && is.sahne_promptlari.every((x) => x.includes(TARZLAR[is.tarz].gorsel.split(",")[0])));
  assert.ok(!b.kayit.groq.some((g) => g.messages.at(-1).content.includes(is.konu) && g.messages.at(-1).content.includes("dünyanın tek garip kuralını")));
});

test("Bunu Bırak denen konunun tarzı akılda kalır ve kurada seyrekleşir; hiçbir tarz kapanmaz", async () => {
  const b = kur({ kv: { zevk: JSON.stringify(["korku"]) }, groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Uçmayı bilmeyen penguen buz pistinde rakip martıyı kızakla geçip kupayı düşürür", 9, { tarz: "viral" })] } : paket(6)) });
  await b.dokun("/uret_rastgele");
  assert.equal(b.store.get("zevk"), '["korku"]'); // başka konu istemek yeter, bırakmadıkça ders çıkmaz
  await b.dokun(`/uret_rastgele ${b.kuyruk()[0].id}`);
  assert.deepEqual(JSON.parse(b.store.get("zevk")), ["korku", "viral"]);
  const say = (agirlik) => Array.from({ length: 400 }, () => tarzAdaylari(() => true, TARZLAR, "", agirlik).some(([k]) => k === "korku")).filter(Boolean).length;
  const [sevilen, birakilan] = [say(tarzAgirligi([], ["korku", "korku", "korku"])), say(tarzAgirligi(["korku", "korku", "korku"], []))];
  assert.ok(sevilen > 330 && birakilan < 200 && birakilan > 40, `${sevilen} ${birakilan}`);
});

test("aynı cümle kalıbındaki aday, farklı kurulan adaya yenilir; her istekte konuların çekirdeği değişir", async () => {
  const kalip = "Küçük tamirci Ela fırtına balonları patlamadan önce kayıp dişçiyi bulmalı";
  const farkli = "Uçmayı bilmeyen penguen buz pistinde rakip martıyı kızakla geçip kupayı düşürür";
  const istekler = new Set();
  for (let i = 0; i < 5; i++) {
    const b = kur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday(kalip, 9), aday(farkli, 7)] } : paket(6)) });
    await b.dokun("/uret_rastgele");
    assert.equal(b.kuyruk()[0].konu, farkli);
    istekler.add(b.kayit.groq.find(kararIstegi).messages[1].content.split(/sen bul[^\n]*:\n/)[1].split("4. adayda")[0]);
  }
  assert.equal(istekler.size, 5);
  // Her çekirdek gerçekte işe yarayan bir yöntemdir; model yöntemi değil, onu yapan kahramanı bulur.
  for (const x of istekler) assert.equal(x.trim().split("\n").filter((y) => HAMLELER.some((h) => y.endsWith(h))).length, 3, x);
});

test("konu tohumlarının her birleşimi çekilebilir bir olaydır; doğa belgeselinin tohumu gerçek hayvan davranışıdır", () => {
  // "Kör bir haritacı, sular altında kalmış bir sarayda rüyaların satıldığı bir dükkâna giriyor" yapay zekâya ulaşılamayınca konu oluyordu.
  for (let i = 0; i < 300; i++) {
    const x = tohumKonu();
    assert.match(x, /^\p{Lu}[^.]+(?:yor|ıyor|iyor|uyor|üyor)\.$/u);
    assert.doesNotMatch(x.toLocaleLowerCase("tr"), /rüya|zaman|gölge|hafıza|kader|sonsuz|ayna|mektup|mesaj|şifre/, x);
    assert.ok(x.split(" ").length >= 8 && x.length <= 300, x);
  }
  const doga = tarzTohumu("doga");
  assert.ok(DOGA_ANLARI.some((x) => doga.toLocaleLowerCase("tr") === `${x}.`), doga);
  assert.match(tarzTohumu("fener"), /^Küçük robot Pıt, /);
  // "Genç bir postacı, eski bir saat kulesinin tepesinde ürküp kaçan beyaz bir atı sakinleştirmeye çalışıyor" (31 Aralık): olay yalnız geçebileceği yerde geçer.
  for (const [kisiler, yerler, olaylar] of TOHUMLAR) {
    let toplam = 0;
    for (const [olay, nerede, ister = 0] of olaylar)
      for (const y of nerede.split(" ")) {
        const uyan = kisiler.filter(([, g, degil = ""]) => g >= ister && !degil.split(" ").includes(y));
        assert.ok(yerler[y] && uyan.length > 4, `${olay} / ${y}`);
        toplam += uyan.length;
      }
    for (const [ad, , degil = ""] of kisiler) for (const y of degil.split(" ").filter(Boolean)) assert.ok(yerler[y], `${ad} / ${y}`);
    for (const y of Object.keys(yerler)) assert.ok(olaylar.some((x) => x[1].split(" ").includes(y)), y);
    assert.ok(toplam > 1800, String(toplam));
  }
  // Çocuk ağır yük kaldırmaz, dizboyu robotun paltosu ve şapkası yoktur.
  for (let i = 0; i < 400; i++) {
    const x = tohumKonu(), pit = tarzTohumu("fener");
    if (/çoban kızı|çırağı/.test(x)) assert.doesNotMatch(x, /piyano|fıçı|at arabası|devrilmiş ağaç|bronz çan/, x);
    assert.doesNotMatch(pit, /palto|şapka|piyano|kalas/, pit);
    assert.doesNotMatch(x, /kulesinin tepesinde[^.]*(?:\bat[ıi]|araba|eşe[kğ])/, x);
  }
  assert.equal(new Set(HAMLELER).size, HAMLELER.length);
});

test("okunan yazıya dayanan konu, gözle anlaşılan konuya yenilir; konu ölçüsü istekte yazar", async () => {
  const okunan = "Genç kurye fırtınada çatıya tırmanır ve kutudaki gizli mesajı bulunca donup kalır";
  const cekilir = "Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken halat kopar";
  const b = kur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday(okunan, 9), aday(cekilir, 7)] } : paket(6)) });
  await b.dokun("/uret_rastgele");
  assert.equal(b.kuyruk()[0].konu, cekilir);
  assert.match(b.kayit.groq.find(kararIstegi).messages[1].content, /En çok iki kişi, en çok iki mekân/);
  // "yazıyor", "yazın", "notasız" gibi sözcükler ceza almaz.
  const masum = "Küçük dansçı yazın kuruyan nehir yatağında kayalardan atlayıp kaçan keçisini yakalar";
  const c = kur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday(masum, 9), aday(cekilir, 7)] } : paket(6)) });
  await c.dokun("/uret_rastgele");
  assert.equal(c.kuyruk()[0].konu, masum);
});

test("suda yürüyenin derinliği yalnız sulu hikâyede istenir, ara plan ayrıntıya çarpan bir hareket ister", async () => {
  const istekler = async (konu) => {
    const b = kur({ groq: () => paket(3) });
    await b.dokun(`/uret ${konu}`);
    return b.kayit.groq[1].messages[1].content;
  };
  for (const konu of ["balıkçı kopan sandalın peşinden denize girer", "çoban taşan nehri geçer", "çocuk suya düşen topu alır", "kız dereden karşıya geçer", "kaptan kayığı çeker", "Itfaiyeci selde kalan köpeği taşır"]) {
    const istek = await istekler(konu);
    assert.match(istek, /"Waist-deep in the water, \[he\]" diye başlar, 2\. cümlesi "The water stays around \[his\] waist/, konu);
    assert.match(istek, /durmadan ÇARPAN hareket/);
  }
  for (const konu of ["çırak duvardaki gölgenin peşine düşer", "dedektif suçluyu susarak izler", "Selin tepede kapıyı arar", "aşçı sandalyenin altına bakar", "doktor derecesine bakar"]) assert.doesNotMatch(await istekler(konu), /Waist-deep/, konu);
});

test("minyatür filmde yazar kahramanın boyunu tarifin başına yazar, başka tarzda istenmez", async () => {
  const istek = async (tarz) => {
    const b = kur({ groq: () => ({ ...paket(3), tarz }) });
    await b.dokun("/uret fırıncı un çuvalını taşır");
    return b.kayit.groq[1].messages[1].content;
  };
  assert.match(await istek("mini"), /"karakter" boyuyla başlar \("A finger-high baker in his fifties/);
  assert.doesNotMatch(await istek("duygu"), /finger-high/);
});

test("yazara verilen çözülmüş örnek seçili sese, ses seçilmediyse tarza göredir; her örnek kendi sesinin süresine sığar", async () => {
  const istek = async (kv) => {
    const b = kur({ groq: () => paket(3), kv });
    await b.dokun("/uret kapı");
    return b.kayit.groq[0].messages[1].content;
  };
  assert.match(await istek({}), /Yaşlı postacı selde/);
  assert.match(await istek({ wiz_anlatici: "korku" }), /ıslak ayak izleri(?![\s\S]*Yaşlı postacı selde)/);
  assert.match(ornekHikaye("", "doga"), /penguen/);
  assert.match(ornekHikaye("masal", "korku"), /Küçük ayı/);
  assert.equal(ornekHikaye("", "viral"), ornekHikaye("sinematik"));
  // Doğa belgeselinde final gerçek bilgiden kurulur; başka tarzın isteği değişmez.
  const doga = JSON.parse(ornekHikaye("huzur", "doga").split("\n")[1]);
  assert.equal(doga.anlatici, "huzur");
  assert.equal(doga.kurgu.bilgi.length, 3);
  assert.equal(doga.kurgu.final_adaylari, undefined);
  const tarzli = async (tarz) => {
    const b = kur({ kv: { "wiz:k1": JSON.stringify({ tarz, fikir: "Ahtapot saklanır" }) }, groq: () => paket(3) });
    await b.dokun("/uret_sec k1");
    return b.kayit.groq[0].messages[1].content;
  };
  assert.match(await tarzli("doga"), /"bilgi": bu canlının(?![\s\S]*(?:"final_adaylari"|düşman sanılan kurtarıcı))/);
  assert.match(await tarzli("korku"), /düşman sanılan kurtarıcı/);
  // Efsanedeki yaratık sonunda "yansımaymış" diye yok sayılmaz; korkuda ise ürküten şeyin gündelik sebebi çıkar.
  assert.match(await tarzli("mitoloji"), /onu yok sayan final olmaz/);
  assert.doesNotMatch(await tarzli("korku"), /onu yok sayan final olmaz/);
  // Örnek sığmazsa model de sığmayan söz yazar: harf sınırları SES_HARF ile aynıdır.
  for (const [ton, harf] of Object.entries({ masal: 62, korku: 68, belgesel: 70, huzun: 72, eglence: 72, huzur: 76, macera: 80, sinematik: 80 })) {
    const metin = ornekHikaye(ton);
    assert.ok(metin.length < 2050, `${ton} ${metin.length}`);
    const o = JSON.parse(metin.slice(metin.indexOf("\n") + 1));
    assert.equal(o.anlatici, ton);
    assert.ok(o.kurgu.final_adaylari.includes(o.kurgu.final), ton);
    assert.ok(o.kurgu.donus.split(" ").length <= 12 && !/(?:birden|kendiliğinden|kopar|çöker|aralanır)/.test(o.kurgu.donus), `${ton}: dönüşü kahraman getirir`);
    assert.equal(o.acilis_adaylari.length, 3, ton);
    assert.equal(o.basamaklar.length, o.sahneler.length, ton);
    for (const y of o.basamaklar) assert.ok(y.split(" ").length <= 10, `${ton}: ${y}`);
    assert.equal(o.acilis_adaylari[0], o.sahneler[0].seslendirme, ton);
    for (const x of o.acilis_adaylari) assert.ok(x.length <= harf - 8 + 4 && x.length >= (harf - 8) * 0.65, `${ton}: ${x}`);
    assert.ok(o.baslik.length >= 30 && o.baslik.length <= 60, `${ton}: ${o.baslik}`);
    o.sahneler.forEach((x, i) => {
      const sinir = harf - (i === 1 ? 0 : 8);
      assert.ok(x.seslendirme.length <= sinir + 4 && x.seslendirme.length >= sinir * 0.65, `${ton} ${i + 1}: ${x.seslendirme.length}/${sinir}`);
      assert.match(x.seslendirme, /[.!?]$/);
    });
  }
});

test("yazar sözlerden önce her sahnenin öğreteceği yeni şeyi sıraya koyar", async () => {
  const iste = async (n, konu = "kapı") => {
    const b = kur({ kv: { wiz_sure: String(n * 5) }, groq: () => paket(n) });
    await b.dokun(`/uret ${konu}`);
    const istek = b.kayit.groq[0].messages[1].content;
    return istek.slice(istek.indexOf("Şimdi SENİN konun")).match(/"basamaklar": tam (\d+) öğelik dizi[^\n]*/) || [""];
  };
  for (const n of [3, 4, 5, 6]) {
    const [satir, adet] = await iste(n);
    assert.equal(adet, String(n));
    // Numara atlamaz, aynı basamak iki kez istenmez; amaç ikinci, dönüş sondan bir önceki, final son basamaktadır.
    const sira = satir.split("Sırayla: ")[1].split(". Her basamak")[0].split(/;? ?\d+\) /).slice(1);
    assert.equal(new Set(sira).size, n, satir);
    assert.match(sira[1], /^neyi ya da kimi istediği/);
    assert.match(sira.at(-2), /dönüş: kahramanın KENDİ yaptığı/);
    assert.match(sira.at(-1), /^final/);
  }
  assert.equal((await iste(1))[0], "");
});

test("yazara yüz yakınında bütün beden istenmez ve tek örnek verilmez", async () => {
  const b = kur({ groq: () => paket(3) });
  await b.dokun("/uret kapı");
  const istek = b.kayit.groq[1].messages[1].content;
  assert.match(istek, /Yüz yakınında aynı eylem yüz, omuz ve nefeste görünür/);
  assert.match(istek, /örnekleri kopyalama/);
  assert.doesNotMatch(istek, /slow precise/);
  // Dizinin sonraki bölümü yeri ve vakti buradan sürdürür.
  const [is] = b.kuyruk();
  assert.ok(is.dunya.length > 20 && is.sahne_promptlari[0].includes(is.dunya));
});

test("ara yakın plan sabit tariflerle işe eklenir; kusurlusu atılır, ilk sahneye ve art arda sahnelere konmaz", async () => {
  const ARA = "Rust flakes break loose as the lever moves. Macro insert shot of the copper claw on the rusted lever, eye-level, shallow depth of field, gentle push-in";
  const uret = async (aralar, ek = {}) => {
    const p = { ...paket(aralar.length), ...ek };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, ara: aralar[i] }));
    const b = kur({ kv: { wiz_sure: String(aralar.length * 5) }, groq: () => p });
    await b.dokun("/uret kapı");
    assert.match(b.kayit.groq[1].messages[1].content, /"ara"/);
    return { is: b.kuyruk()[0], p };
  };
  const { is, p } = await uret(["", ARA + ".", ARA]);
  assert.equal(is.ara_cekimler.length, 1); // üç sahnede bir: her biri ayrı üretimdir
  assert.equal(is.ara_cekimler[0].sahne, 2);
  assert.ok(is.ara_cekimler[0].prompt.startsWith(`${is.karakter}. ${p.dunya}. ${ARA}. `));
  assert.equal(is.sahne_promptlari.length, 3);
  const ARA2 = "Water pours over the copper gears as they turn. Macro insert shot of the copper gears under the mossy lid, eye-level, shallow depth of field, gentle push-in";
  assert.deepEqual((await uret([ARA, "", ARA, ARA, "", ARA2])).is.ara_cekimler.map((x) => x.sahne), [3, 6]);
  // Gerçek model iki sahneye aynı ara planı yazdı, hem de hareketsiz: aynısı bir kez çekilir, donuk olanı hiç.
  assert.deepEqual((await uret(["", "", ARA, "", "", `${ARA}.`.replace(/\.$/, "")])).is.ara_cekimler.map((x) => x.sahne), [3]);
  assert.ok(!("ara_cekimler" in (await uret(["", "Macro insert shot of the climbing rope, neon orange braided nylon, eye-level, shallow depth of field, gentle push-in", ""])).is));
  // Kare kodu ayrıntının adını bu kalıptan okur: başka yakın çekim sözü kalıba çevrilir.
  // Aynı ara plan sahne promptunun sonuna da yazılırsa oradan silinir.
  const cift = paket(3).sahneler.map((x, i) => (i === 1 ? { ...x, prompt: `${x.prompt} ${ARA}.` } : x));
  const { is: tek } = await uret(["", ARA, ""], { sahneler: cift });
  assert.equal(tek.ara_cekimler.length, 1);
  assert.ok(!/macro insert|Rust flakes break/i.test(tek.sahne_promptlari[1]), tek.sahne_promptlari[1]);
  assert.match((await uret(["", "Rust flakes fall one by one. Extreme close-up of a copper claw on the rusted lever", ""])).is.ara_cekimler[0].prompt, /Rust flakes fall one by one\. Macro insert shot of the copper claw/);
  // Yalnız çekim adı yazılmış ara plan donuk çıkar: hareketi sahnenin kahramansız çevre cümlesinden alır, öyle cümle yoksa atılır.
  const DONUK = "Macro insert shot of the crystal fragment, pale teal translucent shard, eye-level, shallow depth of field, gentle push-in.";
  const ekli = (cumle) => ({ sahneler: paket(3).sahneler.map((x, i) => (i === 1 ? { ...x, prompt: `${x.prompt} ${cumle}` } : x)) });
  assert.match((await uret(["", DONUK, ""], ekli("Grey dust pours from the widening crack in the slab."))).is.ara_cekimler[0].prompt, /Grey dust pours from the widening crack in the slab\. Macro insert shot of the crystal fragment/);
  assert.ok(!("ara_cekimler" in (await uret(["", DONUK, ""], ekli("The old man kicks up grey dust."))).is));
  assert.match((await uret(["", DONUK, ""], ekli("Waves crash against the dark hull."))).is.ara_cekimler[0].prompt, /Waves crash against the dark hull\. Macro/);
  for (const c of ["Snow rests on the pine branches.", "A thin layer of dust covers the wooden shelves.", "Wet sand and small stones lie on the path.", "Soft light reflects on the calm water."])
    assert.ok(!("ara_cekimler" in (await uret(["", DONUK, ""], ekli(c))).is), c);
  // Eli olmayan kahramanın filminde kendi kendine iş yapan iğnenin yerine çevrenin hareketi geçer; o da yoksa plan atılır, kimse yokken iğne uçmaz (2 Ocak 09:00).
  const IGNE = "The needle pierces the blue linen. Macro insert shot of the needle, silver steel, eye-level, shallow depth of field, gentle push-in.";
  assert.match((await uret(["", IGNE, ""], ekli("Grey dust pours from the widening crack in the slab."))).is.ara_cekimler[0].prompt, /Grey dust pours from the widening crack in the slab\. Macro insert shot of the needle/);
  assert.ok(!("ara_cekimler" in (await uret(["", IGNE, ""])).is));
  const INSAN = "A woman in her late 20s, wearing a blue blouse and dark trousers, long brown hair";
  assert.match((await uret(["", IGNE, ""], { karakter: INSAN })).is.ara_cekimler[0].prompt, /Fingers hold the needle as it pierces the blue linen\. Macro insert shot of the needle/);
  // Boş, kalıpsız, kısa, Türkçe, yazı okutan veya geniş çekim: sahneler kalır, ara plan düşer.
  for (const kotu of ["", null, "The copper claw closes around the rusted lever and rust flakes fall", "Close-up of the lever", "Paslı kolu kavrayan pençenin yakın planı, kolun üstünden pas dökülüyor", "Close-up of the rusted sign, the words on it glow brighter as the claw wipes the dust away", "Wide shot of the misty forest while the robot pulls the lever down with its claw"]) {
    const { is: x } = await uret(["", kotu, ""]);
    assert.ok(!("ara_cekimler" in x), String(kotu));
    assert.equal(x.sahne_promptlari.length, 3);
  }
  // Kendi kendine kopan malzeme gerçek modelde donuk kaldı, aynı kareye dalga çarpınca hareket geldi.
  const HALAT = "Macro insert shot of the frayed hemp rope on the wet granite edge, eye-level, shallow depth of field, gentle push-in";
  const kalir = async (hareket) => "ara_cekimler" in (await uret(["", `${hareket}. ${HALAT}`, ""])).is;
  for (const donuk of [
    "The wet hemp rope scrapes over the sharp granite edge of the pier, its tan fibers snapping one after another",
    "The old plank splits in two along its grain",
    "The seam strains and widens, the grey canvas tearing",
    "The hand-woven rope trembles, its tan fibers snapping one after another",
    "The wooden rung bends under the load and breaks in two",
  ]) assert.equal(await kalir(donuk), false, donuk);
  for (const canli of [
    "Waves slam into the granite edge and burst over the taut hemp rope, the rope jerking hard and flinging water off its frayed tan fibers",
    "Her fingers yank the taut rope again and again, its tan fibers snapping one after another",
    "The brass lock snaps shut and springs open again",
    "The lantern swings hard over the deep cracks in the stone",
    "The iron sled grinds forward, the pale ice cracking under it",
    "The steel runner grinds over the pale ice again and again, cracking",
    "The torrent hammers the wooden gate, its grey planks splitting one by one",
    "His knuckles grind over the frayed strap, the brown leather tearing",
  ]) assert.equal(await kalir(canli), true, canli);
});

test("etiket gibi başlayan kahraman tarifi cümleye döner; özel ad, meslek ve az bilinen hayvan doğru tanınır", async () => {
  const uret = async (karakter, ek = "") => {
    const p = { ...paket(3), karakter: `${karakter}, a worn leather collar, dusty coat, bright eyes and one small scar on the left side` };
    p.sahneler = p.sahneler.map((x) => ({ ...x, prompt: x.prompt.replace(/The robot|It /g, "It ") + ek }));
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return { bas: b.kuyruk()[0].karakter, editor: b.kayit.groq.find(editor)?.messages[1].content.split("Şunları sırayla")[0] || "" };
  };
  for (const [once, sonra] of [
    ["Old fisherman, 70s", "An old fisherman in his 70s"],
    ["Mr. Fox, a small red fox with a green hat", "Mr Fox, a small red fox with a green hat"],
    ["Captain Hunter, a tall man with a grey beard", "Captain Hunter, a tall man with a grey beard"],
    ["Captain with a grey beard", "A captain with a grey beard"],
    ["Young blacksmith, 25", "A young blacksmith, 25 years old"],
    ["Woman, 45", "A woman, 45 years old"],
    ["8-year-old boy", "An 8-year-old boy"],
    ["Human, male, late 30s", "A man in his late 30s"],
    ["German shepherd, 5 years old", "A German shepherd"], // hayvanın yaşı tariften düşer
    ["Selin, a young woman", "Selin, a young woman"],
    ["Selin is a tall engineer", "Selin is a tall engineer"],
    ["Two brothers, 10 and 12", "Two brothers, 10 and 12"],
  ]) assert.ok((await uret(once)).bas.startsWith(sonra + ","), `${once} -> ${(await uret(once)).bas}`);
  // Keçi, kunduz ve çoban köpeği de hayvandır: insan eli yazılırsa kusur sayılır. Çoban ve "German" insandır/değildir.
  for (const k of ["Baby goat", "A brown beaver", "German shepherd"]) assert.match((await uret(k, " Its hands grip the rope.")).editor, /insan uzvu/, k);
  assert.doesNotMatch((await uret("A young shepherd", " His hands grip the rope.")).editor, /insan uzvu/);
});

test("şafakta geçen hikâyede sabah ışığı silinmez, aynı vaktin adıyla kalır", async () => {
  const p = paket(3);
  p.dunya = "Interior of an old village bakery at dawn, soot-darkened brick walls, a domed stone oven and soft morning light, warm brown and cream palette";
  p.sahneler[2].prompt += " Morning light comes from the left and shines through the steam.";
  const b = kur({ groq: () => p });
  await b.dokun("/uret kapı");
  const [is] = b.kuyruk();
  assert.match(is.dunya, /soft dawn light/);
  assert.match(is.sahne_promptlari[2], /Dawn light comes from the left/);
  assert.doesNotMatch(b.son().text, /vakit/);
});

test("nesnenin rengi cümlenin sonraki parçasında yazılıysa kusur sayılmaz, hiç yazılmadıysa sayılır", async () => {
  const uret = async (cumle) => {
    const p = { ...paket(3), nesne: "loaf", dunya: `An old village bakery with brick walls and a long beech table. ${cumle}. Orange fire glow, warm brown palette` };
    p.sahneler[0].prompt += " The loaf slides over the flour.";
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.son().text + (b.kayit.groq.find(editor)?.messages[1].content.split("Şunları sırayla")[0] || "");
  };
  assert.doesNotMatch(await uret("A round loaf, golden and dusted with flour, rests on a peel"), /ana nesne/);
  assert.match(await uret("A loaf rests on a peel"), /ana nesnenin rengi/);
});

test("kahraman insan mı hayvan mı, tarifin baş isminden anlaşılır; eklenen a/an doğrudur", async () => {
  const uret = async (karakter) => {
    const p = { ...paket(3), karakter: `${karakter}, with calm eyes and a frayed red wool scarf` };
    p.sahneler[1].prompt = `The left hand grips the door ring. ${p.sahneler[1].prompt}`;
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0];
  };
  for (const x of ["A chef in his fifties holding a live lobster", "A baseball player with a wooden bat", "A farmer with a goat", "A bearded cook, 40, carrying a chicken", "A lean hiker with a robin red scarf", "A lion tamer in a red coat", "A shepherd boy and his dog", "A raven-haired bride", "A pigeon-toed clerk", "A small jockey"])
    assert.doesNotMatch((await uret(x)).kusurlar.join(), /hayvan/, x);
  for (const x of ["A mother bear", "A male lion", "A mother duck", "A guard dog with a scar", "A grey wolf one metre tall at the shoulder", "A young elephant calf", "A three-legged dog", "A one-eyed pirate parrot"])
    assert.match((await uret(x)).kusurlar.join(), /hayvanda insan uzvu/, x);
  for (const [x, y] of [["FBI officer, 40", "An FBI officer, 40 years old"], ["European man, 30", "A European man, 30 years old"], ["Italian chef, 50", "An Italian chef, 50 years old"], ["unusual man, 40", "An unusual man, 40 years old"], ["university student, 20", "A university student, 20 years old"]])
    assert.ok((await uret(x)).karakter.startsWith(y), x);
  // Virgülle ayrılan sıfatlar adı saklamasın (zoqp57jf): "A compact" robot değil, "A large" kartal değil sanılıyordu
  for (const x of ["A large, muscular golden eagle", "A tiny, fluffy, orange kitten"]) {
    const is = await uret(x);
    assert.match(is.kusurlar.join(), /hayvanda insan uzvu/, x);
    assert.ok(is.karakter.startsWith(x.replaceAll(",", "")), x);
  }
  for (const [x, y] of [["A compact, silver-copper robot about 30 cm tall", "A compact silver-copper robot about 30 cm tall,"], ["A cat-eyed, thin young woman", "A cat-eyed thin young woman"], ["Tall, thin old man", "A tall thin old man"], ["A 1.9-metre-tall, muscular man", "A 190-cm-tall muscular man"], ["Selin, young woman", "Selin, young woman"], ["A robot, small and round", "A robot, small and round"], ["An old luthier, thin man", "An old luthier, thin man"], ["Selin, a tall, thin woman", "Selin, a tall, thin woman"]]) {
    const is = await uret(x);
    assert.ok(is.karakter.startsWith(y), `${x} -> ${is.karakter}`);
    assert.doesNotMatch(is.kusurlar.join(), /hayvan/, x);
  }
});

test("dizide bölümün son görüntüsü eylemdir, ana eşyanın tarifi değil", async () => {
  const { bolumNotu } = await import("../video/telegram/dizi.js");
  const [karakter, dunya] = ["A small red fox", "A foggy stone pier at dawn"];
  const p = (eylem) => `${karakter}. ${dunya}. Second character: the boy, a thin boy in a green coat. Key object: the lantern, a small brass lantern with red glass. ${eylem} Soft film look.`;
  assert.match(bolumNotu({ karakter, dunya, sahne_promptlari: [p("It runs."), p("It hangs the lantern on the hook.")], seslendirmeler: ["a", "b"] }).son, /It hangs the lantern on the hook/);
});

test("hayvan yakın planda bir şey tutmaz: o sahne tam boya alınır, tuttuğu ara plan atılır; yalnız başı oynayan yakın plan kalır", async () => {
  const uret = async (eylem, ara = "") => {
    const p = { ...paket(3), karakter: "A large golden eagle with brown feathers, a hooked yellow beak, amber eyes and two wide wings folded on its back" };
    p.sahneler[1].prompt = `${eylem} ${"Wind ruffles the brown feathers while dry grass bends around the old wooden post and dust drifts past in the light. ".repeat(4)}`;
    p.sahneler[1].ara = ara;
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0];
  };
  const ARA = "The thin wire bends and springs back. Macro insert shot of the rusted wire around the post, eye-level, shallow depth of field, gentle push-in";
  const tutan = await uret("It pulls the wire with its beak. Extreme close-up of its head, 85mm lens, slow push-in.", ARA);
  assert.match(tutan.sahne_promptlari[1], /A wide full-body shot, 85mm lens/);
  assert.doesNotMatch(tutan.sahne_promptlari[1], /close-up/i);
  assert.equal(tutan.ara_cekimler.length, 1);
  assert.match((await uret("It turns its head and narrows its eyes. Close-up of its head, 85mm lens, push-in.")).sahne_promptlari[1], /Close-up of its head/);
  assert.ok(!(await uret("It turns its head sharply.", "The eagle grips the wire in its beak and pulls hard. Macro insert shot of the wire in the beak, eye-level, gentle push-in")).ara_cekimler);
});

test("Türkçe sözde yanlış yazılan büyük I düzelir, kalın ünlülü sözcüğe dokunulmaz", async () => {
  const p = { ...paket(3), baslik: "Iskelede Kalan Robot Neden Bekliyor?", kapak: "ISKELE KAPISI", aciklama: "Ihtiyar bir robot Iskelede bekliyor. Işık sönünce Irmak taşar mı? Siz olsanız ne yapardınız?" };
  p.sahneler[1].seslendirme = "Iki dalga arasında kalan Insan sesini yalnız o duyuyordu.";
  const b = kur({ groq: () => p });
  await b.dokun("/uret iskele");
  const [is] = b.kuyruk();
  assert.equal(is.baslik, "İskelede Kalan Robot Neden Bekliyor?");
  assert.equal(is.kapak, "İSKELE KAPISI");
  assert.match(is.aciklama, /^İhtiyar bir robot İskelede bekliyor\. Işık sönünce Irmak/);
  assert.equal(is.seslendirmeler[1], "İki dalga arasında kalan İnsan sesini yalnız o duyuyordu.");
});

test("editör bir alanı yazmazsa hikâyedeki hâli kalır: ara plan, eşya tarifi, yer ve anlatıcı kaybolmaz", async () => {
  const p = { ...paket(3), anlatici: "korku", baslik: "Kısa Başlık Burada", nesne: { ad: "the lantern", tarif: "a small dented brass lantern with a round red glass" } };
  p.sahneler[1].yer = "Inside the narrow stone passage behind the door, wet walls and a low ceiling";
  p.sahneler[1].ara = "Rust flakes fall from the swinging handle. Macro insert shot of the lantern in the copper claw, eye-level, shallow depth of field, gentle push-in";
  const duzelten = { ...JSON.parse(JSON.stringify(p)), baslik: "Ormandaki Kapı Neden Işık Saçıyor?", nesne: "the lantern", anlatici: "masal" };
  for (const x of duzelten.sahneler) { delete x.ara; delete x.yer; }
  const b = kur({ groq: (g) => (editor(g) ? duzelten : p) });
  await b.dokun("/uret kapı");
  const [is] = b.kuyruk();
  assert.equal(is.baslik, duzelten.baslik);
  assert.equal(is.anlatici, "korku");
  assert.match(is.sahne_promptlari[1], /Inside the narrow stone passage/);
  assert.match(is.sahne_promptlari[1], /Key object: the lantern, a small dented brass/);
  assert.equal(is.ara_cekimler.length, 1);
});

test("finali son cümleden önce söyleyen söz ve başlık yakalanır, o cümle yanılgısıyla birlikte yeniden yazdırılır", async () => {
  const kurgu = { ...paket(3).kurgu, kahraman: "genç kurye", soru: "Neden bu kadar acele ediyor?", ipucu: "Sırtındaki titreyen kutu", yanilgi: "İzleyici kutuda hastanın ilacı var sanır", final: "Aslında kutu kuryenin kendi kalp pillerini koruyordu" };
  const soz = (g) => g.messages[1].content.includes('"seslendirmeler"');
  let son = "Kutudaki ilaç değildi, kendi kalp pillerini taşıyordu.";
  const uret = async (ilk, baslik = "Kurye Çatılardan Neden Hiç Durmadan Koştu?", cevap = {}) => {
    const p = { ...paket(3), kurgu, baslik };
    p.sahneler[0].seslendirme = ilk;
    p.sahneler[2].seslendirme = son;
    const b = kur({ groq: (g) => (soz(g) ? cevap : p) });
    await b.dokun("/uret kurye çatılardan koşar");
    return { is: b.kuyruk()[0], istek: b.kayit.groq.find(soz)?.messages[1].content || "" };
  };
  const IYI = "Son köprü kapanıyordu ve kurye hâlâ karşıya geçemedi!";
  assert.deepEqual((await uret(IYI)).is.kusurlar, []);
  const sizan = "O kutu hastanın değil, kuryenin kendi kalbini koruyordu!";
  const k = await uret(sizan);
  assert.deepEqual(k.is.kusurlar, ["finali önceden söyleyen söz"]);
  assert.match(k.istek, /koruyordu! \(FİNALİ ELE VERİYOR: .*yanılgısı sürsün/);
  assert.match(k.istek, /taşıyordu\. \(final YALNIZ burada söylenir: Aslında kutu kuryenin kendi kalp pillerini koruyordu/);
  // Finalin yan yana iki sözcüğü ("kendi kalp") ipucunda geçse de sürprizi söyler.
  Object.assign(kurgu, { ipucu: "Kutunun kuryenin kalp ritmiyle titremesi" });
  assert.deepEqual((await uret("Hastayı değil, kendi kalbini durdurmamak için koşuyordu!")).is.kusurlar, ["finali önceden söyleyen söz"]);
  // Gerçek modelin yanıtı: ilk cümle düzeldi ama final ikinci cümleye taşındı. Düzelen cümle alınır, ötekiler korunur.
  const SON = "Kutudaki ilaç değildi, kendi kalp pillerini taşıyordu.";
  const kayan = await uret(sizan, undefined, { seslendirmeler: [IYI, "O kutu hastayı değil, kendi kalp pillerini koruyordu.", "Hastaneye ulaştığında pilin bittiği anlaşılmıştı."] });
  assert.deepEqual(kayan.is.seslendirmeler, [IYI, paket(3).sahneler[1].seslendirme, SON]);
  assert.deepEqual(kayan.is.kusurlar, []);
  Object.assign(kurgu, { ipucu: "Sırtındaki titreyen kutu" });
  assert.equal((await uret(sizan, undefined, { seslendirmeler: [IYI, paket(3).sahneler[1].seslendirme, "Kutudaki ilaç değildi, kendi kalp pillerini taşıyordu."] })).is.seslendirmeler[0], IYI);
  assert.match((await uret(IYI, "Kurye Neden Kendi Kalbini Sırtında Taşıyordu?")).is.kusurlar.join(), /sonucu baştan söyleyen başlık/);
  Object.assign(kurgu, { ipucu: "Kutunun kuryenin kalp ritmiyle titremesi" });
  assert.match((await uret(IYI, "Kurye Neden Kendi Kalbini Sırtında Taşıyordu?")).is.kusurlar.join(), /sonucu baştan söyleyen başlık/);
  assert.deepEqual((await uret(IYI, "Çatıda Kalp Atışı: Son Koşu Başladı")).is.kusurlar, []);
  assert.deepEqual((await uret("Su göğsüne kadar yükseldi, kutu kalbiyle birlikte titredi!")).is.kusurlar, []);
  Object.assign(kurgu, { ipucu: "Sırtındaki titreyen kutu" });
  const kapakli = async (kapak) => {
    const b = kur({ groq: () => ({ ...paket(3), kurgu, kapak }) });
    await b.dokun("/uret kurye çatılardan koşar");
    return b.kuyruk()[0].kapak;
  };
  assert.equal(await kapakli("KALBİMİ TAŞIYORUM"), "");
  assert.equal(await kapakli("KURYE DURMADI"), "KURYE DURMADI");
  // Engelin kendisi sır değildir: izleyici uçurumu zaten görüyor.
  Object.assign(kurgu, { engel: "Sis içinde bir uçurum", final: "Aslında köpek onu uçurumdan uzaklaştırıyordu" });
  son = "Köpek onu kovalamıyor, uçurumdan uzaklaştırıyordu.";
  for (const acik of ["Uçuruma yalnız üç adım kaldı, sis her yeri kapladı!", "Genç kurye uçurumun kenarında son anda durdu!"]) assert.deepEqual((await uret(acik)).is.kusurlar, [], acik);
  son = "Kutudaki ilaç değildi, kendi kalp pillerini taşıyordu.";
  Object.assign(kurgu, { engel: "Köprü birazdan çökecek", final: "Aslında kutu kuryenin kendi kalp pillerini koruyordu" });
  assert.match((await uret(IYI, "Kurye Kendi Kalp Pillerini Taşıyordu")).is.kusurlar.join(), /sonucu baştan söyleyen başlık/);
  // Final kurguda kalıp son sözde söylenmezse yalnız son cümle yenilenir.
  const IYI_SON = son;
  son = "İp koptu, bütün çanlar bir anda sessizce sustu.";
  assert.deepEqual((await uret(IYI)).is.kusurlar, ["son söz kurgudaki finali söylemiyor"]);
  const tamam = await uret(IYI, undefined, { seslendirmeler: [sizan, paket(3).sahneler[1].seslendirme, IYI_SON] });
  assert.deepEqual([tamam.is.seslendirmeler[0], tamam.is.seslendirmeler[2], tamam.is.kusurlar], [IYI, IYI_SON, []]);
  // Dört harften kısa ad da ekiyle tanınır; harfi benzeyen başka sözcük ("kuşak") o ad sayılmaz.
  Object.assign(kurgu, { engel: "Tavan arası karanlık", ipucu: "Duvardaki titreyen ışık", final: "Aslında ses sıkışmış bir kuşun kanadıydı" });
  for (const [x, kusur] of [["Meğer bütün gece çırpınan, minicik bir kuşmuş!", []], ["Meğer bütün gece sallanan, eski bir kuşakmış!", ["son söz kurgudaki finali söylemiyor"]]]) {
    son = x;
    assert.deepEqual((await uret("Tavan arasından gelen ses her gece biraz daha yaklaşıyor!")).is.kusurlar, kusur, x);
  }
  // "karınca" kar değildir: kahramanın adı finali söylemiş sayılmaz.
  Object.assign(kurgu, { engel: "Karıncalar tavan arasını sarmış", ipucu: "Duvar dibinde kesilmiş yapraklar", final: "Aslında karınca yaprağın üstünde mantar yetiştiriyordu" });
  son = "Meğer karınca o yaprağın üstünde mantar yetiştiriyormuş!";
  for (const x of ["Tavan arasında bir karınca kendinden büyük yükü sırtladı!", "Kendinden büyük yükü sırtlayan, minicik bir karıncaydı!"]) assert.deepEqual((await uret(x)).is.kusurlar, [], x);
});

test("son videoların açılışı, son sözü ve başlığı hatırlanır; yazara söylenir, benzeyen yeniden yazdırılır", async () => {
  const ESKI = { ilk: "Köyün çobanı bu gece sürüsünü suya sürdü!", son: "Sandıkta yalnız eski bir oyuncak yatıyordu.", baslik: "Köyün Kapısını Değiştiren Yeşil Sandık" };
  const uret = async (degis, duzelt, gecmis = [ESKI], konu = "kapı") => {
    const p = { ...paket(3), ...degis };
    if (degis.ilk) p.sahneler[0].seslendirme = degis.ilk;
    const b = kur({ kv: { soz_gecmisi: JSON.stringify(gecmis) }, groq: (g) => (editor(g) ? null : g.messages[1].content.includes("Kusurlar: ") && duzelt ? duzelt : p) });
    await b.dokun(`/uret ${konu}`);
    return { b, is: b.kuyruk()[0], istek: (parca) => b.kayit.groq.find((g) => g.messages[1].content.includes(parca))?.messages[1].content || "" };
  };
  const temiz = await uret({});
  assert.match(temiz.istek("Kanalın son videoları"), /ilk söz: "Köyün çobanı bu gece[\s\S]*başlık: "Köyün Kapısını/);
  assert.deepEqual(temiz.is.kusurlar, []);
  // Üretilen video da hafızaya girer, en eskisi düşer.
  const dolu = await uret({}, null, Array(12).fill(ESKI));
  const hafiza = JSON.parse(dolu.b.store.get("soz_gecmisi"));
  assert.deepEqual([hafiza.length, hafiza.at(-1)], [12, { ilk: dolu.is.seslendirmeler[0], son: dolu.is.seslendirmeler[2], baslik: dolu.is.baslik, kapak: dolu.is.kapak }]);
  assert.match(dolu.istek("Yıpranan sözcükler"), /kullanma: .*köyün/);
  // Aynı iki sözcükle başlayan açılış ve iki sözcüğü ortak başlık yeniden yazdırılır; sağlam cümlelere dokunulmaz.
  const BENZER = "Köyün çobanı kapıyı sırtlayıp ateşe doğru yürüyordu!";
  const YENI = "Kapı kapanmadan yetişmezse bütün orman karanlıkta kalacaktı!";
  const asil = paket(3);
  const duzelen = await uret({ ilk: BENZER, baslik: "Ormandaki Yeşil Sandık Neden Parlıyor?" }, { baslik: asil.baslik, seslendirmeler: [YENI, "x", "y"] });
  assert.match(duzelen.istek("Kusurlar: "), /ÖNCEKİ VİDEONUN SÖZÜNE BENZİYOR: "Köyün çobanı bu gece/);
  assert.deepEqual([duzelen.is.seslendirmeler, duzelen.is.baslik, duzelen.is.kusurlar], [[YENI, ...asil.sahneler.slice(1).map((x) => x.seslendirme)], asil.baslik, []]);
  assert.match((await uret({ ilk: BENZER })).is.kusurlar.join(), /önceki videonun açılışına/);
  // Yazarın öteki açılış adayı eskilere benzemiyorsa düzeltme isteği gerekmeden ilk söz olur.
  const adayli = await uret({ ilk: BENZER, acilis_adaylari: [BENZER, YENI] });
  assert.deepEqual([adayli.is.seslendirmeler[0], adayli.is.kusurlar, adayli.istek("Kusurlar: ")], [YENI, [], ""]);
  // Konunun kendi sözcükleri tekrar sayılmaz: dizinin kahramanı her bölümde aynıdır.
  assert.deepEqual((await uret({ ilk: BENZER }, null, [ESKI], "köyün çobanı")).is.kusurlar, []);
  // "Bu adam neden ...?" iki video üst üste açılış olmaz: önceki de soruysa aynı kipteki düz aday öne geçer. Önceki düzse ya da adayın kipi başkaysa yazarın seçtiği kalır.
  const SORU = "Ormandaki adam bu parlayan kapıya neden sırtını dönüyordu?", DUZ = "Kapı kapanırken adam ormana değil ışığa doğru koşuyordu!", ESKI_SORU = { ...ESKI, ilk: "Yaşlı değirmenci bu ağır kayığı neden kalaslarla çekiyordu?" };
  assert.equal((await uret({ ilk: SORU, acilis_adaylari: [SORU, DUZ] }, null, [ESKI_SORU])).is.seslendirmeler[0], DUZ);
  assert.equal((await uret({ ilk: SORU, acilis_adaylari: [SORU, "Kapı kapanırken adam ormana değil ışığa doğru koşuyor!"] }, null, [ESKI_SORU])).is.seslendirmeler[0], SORU);
});

test("benzerlik düzeltmesi sağlam hikâyeyi bozmaz; ağır kusurun düzeltmesi benzediği için geri çevrilmez", async () => {
  const kurgu = { kahraman: "Yaşlı bekçi", amac: "Feneri yakmak", engel: "Çöken köprü", final: "Aslında fener torununa yol gösteriyordu.", ipucu: "Fenerin altındaki küçük oyuncak", yanilgi: "Feneri gemi için yakıyor", soru: "Feneri kimin için yakıyor?", bedel: "Gemi kayaya çarpar", donus: "Köprü çöker" };
  const ILK = "Köprü çökerken herkes kaçıyordu, bekçi geri koştu!";
  const ORTA = "Bu fırtınada ve bu karanlıkta feneri kimin için yakıyordu ki?";
  const SON = "Aslında fener denize değil, kayıp torununa yol gösteriyordu.";
  const baslik = "Yaşlı Bekçi Fırtınada Neden Geri Koştu?";
  const uret = async (sozler, yanit, gecmis, bas = baslik) => {
    const p = { ...paket(3), kurgu, baslik: bas };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, seslendirme: sozler[i] }));
    const b = kur({ kv: { soz_gecmisi: JSON.stringify(gecmis) }, groq: (g) => (g.messages[1].content.includes("Kusurlar: ") ? yanit : p) });
    await b.dokun("/uret kapı");
    return { is: b.kuyruk()[0], istek: b.kayit.groq.find((g) => g.messages[1].content.includes("Kusurlar: "))?.messages[1].content || "" };
  };
  const ESKI = { ilk: "Köprü çökerken kimse geriye bakmadı!", son: "Aslında fener hiç yanmamıştı.", baslik: "Bir Balıkçının Uzun Gecesi" };
  assert.deepEqual((await uret([ILK, ORTA, SON], null, [])).is.kusurlar, []);
  // Yanıt iki benzerliği de giderip finali ilk söze taşıdı: sağlam hikâye kalır.
  const sizan = await uret([ILK, ORTA, SON], { baslik, seslendirmeler: ["Bekçi feneri kayıp torununa yol göstersin diye yaktı!", ORTA, "Meğer ışık denize değil, kayıp torununa yol gösteriyordu."] }, [ESKI]);
  assert.equal(sizan.is.seslendirmeler[0], ILK);
  assert.doesNotMatch(sizan.is.kusurlar.join(), /finali önceden/);
  // Final hiç söylenmiyordu; düzelen son söz eskisine benzese de alınır.
  const eksik = await uret(["Köprü sallanırken herkes kaçıyordu, bekçi geri koştu!", ORTA, "Sabah olunca kasabadaki bütün çanlar birden sustu."], { baslik, seslendirmeler: ["x", "y", SON] }, [ESKI]);
  assert.equal(eksik.is.seslendirmeler[2], "Fener denize değil, kayıp torununa yol gösteriyordu.");
  assert.deepEqual(eksik.is.kusurlar, ["önceki videonun açılışına ya da son sözüne benzeyen söz"]);
  // İki dolguyu silen yanıt finali ilk söze taşıdı: üslup düzelsin diye merak bozulmaz.
  const DOLGULU = [ILK.replace("geri", "tamamen geri"), ORTA.replace("kimin", "gerçekten kimin"), SON];
  const dolgu = await uret(DOLGULU, { baslik, seslendirmeler: ["Bekçi feneri kayıp torununa yol göstersin diye yaktı!", ORTA, "Meğer ışık denize değil, kayıp torununa yol gösteriyordu."] }, []);
  assert.deepEqual([dolgu.is.seslendirmeler[0], dolgu.is.kusurlar.join().includes("finali önceden")], [DOLGULU[0], false]);
  // Benzeyen başlık hangi başlığa benzediğini de söyler; kısa başlık yerine gelen sağlam başlık benzese de alınır.
  const BENZER = { ...ESKI, ilk: "a b", son: "c d", baslik: "Fırtınada Geri Koşan Yaşlı Kaptan" };
  assert.match((await uret([ILK, ORTA, SON], null, [BENZER])).istek, /Başlık: "Yaşlı Bekçi[^\n]*BENZİYOR: "Fırtınada Geri Koşan Yaşlı Kaptan"/);
  assert.equal((await uret([ILK, ORTA, SON], { baslik, seslendirmeler: [] }, [BENZER], "Yaşlı Bekçi")).is.baslik, baslik);
});

test("son sözde ortaya çıkan kişi son karede görünmüyorsa kusurdur; ana nesnenin tarifi elde duruşunu taşımaz", async () => {
  const KUSUR = "son sözde ortaya çıkan kişi son sahnenin prompt'unda ve ikinci alanında yok";
  const uret = async (son, ek = "", alan = {}, konu = "kapı") => {
    const p = { ...paket(3), ...alan };
    p.sahneler[2].seslendirme = son;
    p.sahneler[2].prompt += ek;
    const b = kur({ groq: () => p });
    await b.dokun(`/uret ${konu}`);
    return b.kuyruk()[0];
  };
  const TORUN = "Halatın ucunda kayık değil, küçük torunu vardı.";
  assert.ok((await uret(TORUN)).kusurlar.includes(KUSUR));
  assert.ok(!(await uret(TORUN, " The small grandson clings to the end of the rope.")).kusurlar.includes(KUSUR));
  for (const kisiyok of ["Mektubu yıllar önce torununa yazmıştı.", "Aradığı anahtar kapının eşiğinde duruyordu.", "Kapının ardında dev boğa kızgın bekliyordu.", "Bütün çocukluğu o sandıkta duruyordu.", "İçeride yalnız eski dedektif bekliyordu."])
    assert.ok(!(await uret(kisiyok)).kusurlar.includes(KUSUR), kisiyok);
  // Yalın sözcük kahramanın kendisi olabilir, ekli olan başka biridir.
  assert.ok(!(await uret("Kapı açıldığında genç kız gülümsüyordu.", "", {}, "genç kız kayıp kapıyı arar")).kusurlar.includes(KUSUR));
  assert.ok((await uret("Kapının ardında yıllardır kızı bekliyordu.", "", {}, "genç kız kayıp kapıyı arar")).kusurlar.includes(KUSUR));
  const nesne = { ad: "the lantern", tarif: "a dented brass lantern with a ring handle, the size of a mug, held between his hands" };
  const { sahne_promptlari } = await uret(TORUN, "", { nesne });
  assert.ok(sahne_promptlari.some((x) => x.includes("Key object: the lantern, a dented brass lantern with a ring handle, the size of a mug.")), sahne_promptlari[0]);
});

test("prompt sınırı aşılınca sürprizi gösteren cümle kalır; ikinci kişinin ve ana nesnenin tarifi kısalır", async () => {
  const p = paket(3);
  const GORUNEN = "The boy, revealed at the end of the rope, clings to the broken ice.";
  p.karakter = "A weathered man in his late sixties, short and stooped, with a thick salt-crusted white beard and deep-set pale blue eyes staring with desperate focus and a scar on his chin. He wears a heavy, oil-stained navy wool coat frayed at the cuffs, a rusted brass compass on a leather cord around his neck, and worn leather boots caked with frozen mud";
  p.dunya = "A narrow wooden pier extending into a frozen lake, the planks black and slick with ice, cracked and sagging under weight. The surrounding water is dark and still, encased in thick sheets of blue-grey ice. The sky is a uniform, heavy slate grey over a severe winter storm at dusk, with a cold palette of steel blues and muddy browns";
  p.ikinci = { ad: "the boy", tarif: "A shivering twelve-year-old boy with matted brown hair and pale, chapped lips, wearing a thin, torn red hooded jacket that offers little protection against the biting cold." };
  p.nesne = { ad: "the frayed rope", tarif: "A thick, natural fiber rope, dark brown and soaked, with visible fraying strands and a rough, knotted texture, long enough to span the distance from the pier to the water." };
  p.sahneler[2].prompt = `The man hauls the frayed rope hand over hand, his back arched and his boots sliding on the slick planks. His breath comes in thick clouds and his jaw is clenched tight. The planks behind him tilt and sink into the black water one after another. Meltwater runs along the rusted nail heads and drips from the edge of the last plank. ${GORUNEN} The ice around them splits in long white lines. Light from the lamp post hits his face from the left and leaves the other side in deep shadow. Waist-up medium tracking shot, eye level, following his pull.`;
  p.sahneler[1].prompt = p.sahneler[1].prompt.replace(/[^.]*$/, " Close-up shot of his face, eye level, slow push-in.");
  const b = kur({ groq: () => p });
  await b.dokun("/uret kapı");
  const son = b.kuyruk()[0].sahne_promptlari[2];
  assert.ok(son.length <= 1600 && son.includes(GORUNEN) && son.includes("Medium wide tracking shot"), son);
  assert.ok(son.includes("Light from the lamp post hits his face from the left") && !son.includes("Meltwater") && son.includes("pale blue eyes and a scar on his chin. He wears"), son);
  assert.ok(son.includes("wearing a thin, torn red hooded jacket. ") && !son.includes("little protection"), son);
  const nesne = son.match(/Key object: the ([^.]+)\./)[1];
  assert.ok(nesne.split(" ").length <= 26 && nesne.includes("dark brown and soaked"), nesne);
});

test("kahramanın sabit tarifinde o anın yüz ifadesi kalmaz, görünüşü kalır", async () => {
  const tarif = async (karakter) => {
    const b = kur({ groq: () => ({ ...paket(3), karakter }) });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0].karakter;
  };
  const BAS = "A young man in his early twenties, lean and wiry, with short messy brown hair and pale skin.";
  const CEKET = "He wears a dark grey waterproof jacket with an orange zipper pull";
  assert.equal(await tarif(`${BAS} ${CEKET}. His eyes are wide and urgent, his face streaked with rain.`), `${BAS} ${CEKET}. His face streaked with rain`);
  assert.equal(await tarif(`${BAS} His jaw is clenched. ${CEKET}, his gaze intense and focused.`), `${BAS} ${CEKET}`);
  // Baştaki ifade düşünce özneden yoksun yarım cümle kalmaz.
  for (const dusen of ["Her eyes are wide, filled with fear.", "His jaw is clenched, giving him a stern look."])
    assert.equal(await tarif(`${BAS} ${dusen} ${CEKET}.`), `${BAS} ${CEKET}`, dusen);
  for (const kalir of ["His eyes are wide and brown", "His face is lined with deep wrinkles", "His eyes are wide-set under thick brows", "His eyes are intense and dark", "His eyes are narrowed, pale blue under thick brows", "His face is tense, with a scar on the left cheek"])
    assert.ok((await tarif(`${BAS} ${kalir}. ${CEKET}.`)).includes(`${kalir}.`), kalir);
});

test("dünyanın düzeni ve ana nesnenin örtüsü prompttan düşmez; yazara yön, ipin iki ucu ve finalin izi söylenir", async () => {
  const p = paket(3);
  const DUZEN = "The open water lies on the left, one old brick warehouse stands on the right.";
  p.dunya = `A narrow stone harbor pier of bare wet granite slabs with broad stone steps leading down into the cold and restless water of the bay. Low waves roll against the worn blocks again and again and leave long streaks of foam behind them. ${DUZEN} Stormy late afternoon, heavy slate-gray clouds, cold diffuse light, a palette of gray, teal and rust`;
  p.nesne = { ad: "the blue rowboat", tarif: "a man-long wooden rowboat with peeling cobalt-blue planks, a patched gray canvas stretched over its front half like a low tent, held tight by a sailor" };
  for (const x of p.sahneler) x.prompt = x.prompt.replace(/\.?$/, ". The blue rowboat rocks nearby.");
  const b = kur({ groq: () => p });
  await b.dokun("/uret eşik");
  for (const x of b.kuyruk()[0].sahne_promptlari) {
    assert.ok(x.includes(DUZEN) && !x.includes("Low waves"), x);
    assert.ok(x.includes("planks, a patched gray canvas stretched over its front half like a low tent.") && !x.includes("sailor"), x);
  }
  const istek = b.kayit.groq[1].messages[1].content;
  for (const kural of [/bir yanda, ana yapı öteki yanda/, /hedefin yazıldığı yana gider/, /iki ucu da yazılır/, /onun yerde ya da suda görünen izi/, /suya giren kahraman iskelede çizilir/, /önünde karede yol kalır/, /hedefe koşarken hedef uzakta, önünde ya da yanında/, /olumsuz söz anılanı çizdirir/, /ne kadar yer kapladığı ve biçimiyle/]) assert.match(istek, kural);
  assert.match(b.kayit.groq[2].messages[1].content, /hedefin yazıldığı yana mı gidiyor/);
  // Yön yalnız mekânda öne geçer: yara izi ve cep uzun kahraman tarifinde montu düşürmez.
  const uzun = paket(3);
  uzun.karakter = "A lean fisherman in his early forties with a short salt-and-pepper beard and deep-set brown eyes under heavy brows. A thin pale scar runs on the left side of his forehead down to the edge of his thick and slightly crooked brow. A small worn leather pouch full of old hooks and lines sits on the right hip. He is wearing a faded navy wool coat with brass buttons, dark trousers and heavy brown boots";
  const u = kur({ groq: () => uzun });
  await u.dokun("/uret eşik");
  assert.match(u.kuyruk()[0].karakter, /navy wool coat/);
  // Groq'un dakikalık hakkı 8000 token (istek + 4200 yanıt), Türkçe metin 2,9 harf/token.
  assert.ok(b.kayit.groq[1].messages.map((x) => x.content).join("").length / 2.9 + 4200 < 8000, String(b.kayit.groq[1].messages.map((x) => x.content).join("").length));
});

test("yüzde asılı duran damla sahneden düşer, zemindeki ve havadaki su kalır; giysinin biçimi ve sudaki kadraj istenir", async () => {
  const p = paket(3);
  const KALAN = ["Soaked, he wades through the breaking waves, his beard dripping wet.", "Drops of rain burst on the stone steps of the temple.", "Water beads on the yellow oilskin of his coat."];
  const FIIL = "The rope drops from his hand and he wipes his face. Water drops fly from the blade past his face.";
  p.sahneler[1].prompt = `He climbs the wet stone steps two at a time. ${FIIL} ${p.sahneler[1].prompt}`;
  p.sahneler[0].prompt = `${KALAN[0]} Beads of water hang in his beard. ${KALAN[1]} His jaw is set, tiny droplets clinging to his brow. ${KALAN[2]} ${p.sahneler[0].prompt}`;
  const b = kur({ groq: () => p });
  await b.dokun("/uret kapı");
  const [x, fiilli] = b.kuyruk()[0].sahne_promptlari;
  assert.ok(fiilli.includes(FIIL), fiilli);
  for (const k of KALAN) assert.ok(x.includes(k), k + x);
  assert.ok(!x.includes("hang in his beard") && !x.includes("clinging to his brow") && x.includes("His jaw is set."), x);
  // Yakına çevrilen çekimin kamera hareketi silinmez, yoksa sahne durağan çıkar.
  const y = paket(3);
  y.sahneler.forEach((s, i) => { s.prompt = s.prompt.replaceAll("walks slowly through", "stares into").replace(/^Scene \d\.\s*|[^.]*\b(?:shot|camera|close-up)\b[^.]*\.?/gi, "") + [" Full-body wide tracking shot, eye-level.", " Medium tracking shot, 50mm lens, eye-level.", " Waist-up medium handheld shot, eye-level."][i]; });
  const yakin = kur({ groq: () => y });
  await yakin.dokun("/uret kapı");
  assert.match(yakin.kuyruk()[0].sahne_promptlari[1], /Close-up tracking shot, 50mm lens/);
  const istek = b.kayit.groq[1].messages[1].content;
  for (const kural of [/üst giysinin boyu ve yakası, pantolon ya da etek/, /collar, \[rengi\] \[alt giysi\]/, /farklı üst ve alt giysi/, /yüzde ya da sakalda damla yazma/, /kadraj bel üstünde kalır/, /diye yasaklama, olanı yaz/]) assert.match(istek, kural);
});

test("bir şey taşıyan kahramana kol sallatan söz verilmez; boş kolla koşana dokunulmaz", async () => {
  const p = paket(3);
  p.karakter = "A man in his early forties with a short beard, wearing a yellow oilskin raincoat and brown boots";
  p.sahneler[0].prompt = p.sahneler[0].prompt.replace(/^/, "He runs along the pier, legs driving, arms pumping. ");
  p.sahneler[2].prompt = p.sahneler[2].prompt.replace(/^/, "Soaked, he trudges up the stone steps, shoulders swaying step after step, hugging the brown puppy tight against his chest. ");
  const b = kur({ groq: () => p });
  await b.dokun("/uret kapı");
  const [kosan, , tasiyan] = b.kuyruk()[0].sahne_promptlari;
  assert.ok(kosan.includes("legs driving, arms pumping."), kosan);
  assert.ok(tasiyan.includes("up the stone steps, hugging the brown puppy tight against his chest."), tasiyan);
  assert.match(b.kayit.groq[1].messages[1].content, /iki elinin yeri bu cümlede yazılır/);
});

test("sınır aşılınca önce doku ve ön plan düşer, ışık ve finaldeki eşya kalır; yazara gerçekten sığan boy söylenir", async () => {
  const kos = async (ek, metin) => {
    const p = paket(3);
    p.karakter = "A lean man in his early forties with a short salt-and-pepper beard and deep-set brown eyes. He wears a mustard yellow oilskin raincoat with a torn left cuff, dark wool trousers and scuffed brown leather boots with thick soles and worn laces, and a faded gray wool cap";
    p.dunya = "A narrow stone harbor pier of wet granite slabs with rusted iron rings and broad stone steps leading down into the water. Beside it stands one old brick warehouse with a single dark green arched door and barred windows. Stormy late afternoon, heavy slate-gray clouds, cold diffuse light, a palette of gray, teal and rust";
    p.nesne = { ad: "the blue rowboat", tarif: "a man-long wooden rowboat with peeling cobalt-blue planks and a patched gray canvas cover over its bow" };
    Object.assign(p, ek);
    for (const i of [1, 2]) p.sahneler[i].prompt = metin;
    const b = kur({ kv: { "wiz:k1": JSON.stringify({ tarz: "sinematik", fikir: "Balıkçı kopan sandalın peşinden denize girer" }) }, groq: () => p });
    await b.dokun("/uret_sec k1");
    return { prompt: b.kuyruk()[0].sahne_promptlari, istek: b.kayit.groq.map((g) => g.messages[1].content) };
  };
  const DOKU = "Loose tan fibers stand up along the worn hemp and tiny beads of water cling to every one of them.";
  const ON = "The rope runs through a rusted iron ring in the near foreground while dark water heaves far away.";
  const ISIK = "Side light from the open warehouse door leaves the far side of his face in deep shadow, highlighting the spray that drifts past.";
  const BRANDA = "The blue rowboat rocks behind him with its gray canvas cover pulled wide open.";
  const { prompt, istek } = await kos({}, `Soaked, he hauls the thick hemp rope hand over hand, shoulders heaving, heels digging into the wet granite slabs of the pier. His whole weight leans back against the pull, teeth gritted, eyes locked on the far end of the rope. The rope jerks forward and squeezes water out of its strands onto the stone. ${DOKU} ${ON} ${BRANDA} ${ISIK} Waist-up medium handheld shot, 40mm lens, eye-level, drifting forward with his pull, focus on his hands and shoulders.`);
  for (const x of prompt.slice(1)) {
    assert.ok(x.length <= 1600 && x.length > 1450, String(x.length));
    assert.ok(x.includes("leaves the far side of his face in soft open shade") && !x.includes(DOKU) && x.includes("squeezes water out of its strands") && x.includes("40mm lens, eye-level, drifting forward with his pull"), x);
  }
  // Finalin izi (açılmış branda) yalnız son sahnede öne geçer.
  assert.ok(prompt[2].includes(BRANDA), prompt[2]);
  // Virgülden sonraki sıfat yorum değildir: cümle ortasından kesilmez, ya bütün kalır ya bütün düşer.
  const SIFAT = "His bare hands slide along the cold, glistening rope of the heavy old boat.";
  const { prompt: sifatli } = await kos({}, `Soaked, he hauls the thick hemp rope hand over hand, shoulders heaving, heels digging into the wet granite slabs of the pier. ${SIFAT} Rain hammers the worn, creaking planks of the old wooden pier all around him. ${DOKU} ${ON} ${BRANDA} ${ISIK} Waist-up medium handheld shot, 40mm lens, eye-level, drifting forward with his pull, focus on his hands and shoulders.`);
  for (const x of sifatli.slice(1)) assert.ok(x.includes(SIFAT) && x.includes("the worn, creaking planks of the old wooden pier") && !x.includes(DOKU), x);
  // Yazara ve editöre aynı boy söylenir; ikinci kişinin tarifi yer kapladığı için onun sahnesi daha kısadır.
  const boylar = istek.slice(1, 3).map((x) => x.match(/(\d+)-(\d+) kelime \(ikinci kişinin geçtiği sahnede (\d+)-(\d+) kelime\)/).slice(1).map(Number));
  assert.deepEqual(boylar[0], boylar[1]);
  const [, uzun, , kisi] = boylar[0];
  assert.ok(uzun >= 95 && uzun <= 110 && kisi >= 70 && kisi <= 85, String(boylar[0]));
});

test("kısaltma ve üç nokta sahne metnini bölmez", async () => {
  const uret = async (degis) => {
    const p = paket(3);
    p.karakter = "Dr. Kaya, a tall man in his fifties with silver hair and round glasses, wearing a white lab coat over a grey vest.";
    p.dunya = "St. Anna's old stone library at 3 a.m. with tall shelves, one green lamp and drifting dust.";
    degis(p);
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0];
  };
  const is = await uret((p) => { p.sahneler[0].prompt = "Dr. Kaya pulls the heavy shelf aside... then dives behind it. He looks up, eyes wide. A handheld tracking shot follows him."; });
  const ilk = is.sahne_promptlari[0];
  assert.ok(ilk.includes("St Anna's old stone library at 3 am with tall shelves"), ilk);
  assert.ok(ilk.includes("Dr Kaya pulls the heavy shelf aside, then dives behind it. He looks up"), ilk);
  assert.ok(!/\b(?:Dr|St)\./.test(is.sahne_promptlari.join(" ")));
});

test("koşan kuryenin cümlesi başta kalır: öne yalnız öznesi kahraman olan cümle alınır, sabit tarifte duygu kalmaz", async () => {
  const uret = async (prompt, alan = {}) => {
    const p = paket(3);
    p.karakter = "A young man in his early twenties, lean and wiry build, pale skin, short messy brown hair, brown eyes, wearing a soaked olive green jacket with a bright red zipper pull, carrying a white box on his back, breathless and desperate.";
    p.sahneler[0].prompt = prompt;
    const b = kur({ groq: () => ({ ...p, ...alan }) });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0].sahne_promptlari[0];
  };
  const KOSU = "The young courier sprints across the wet rooftops, legs driving hard against the slick concrete.";
  const KUTU = "The white box strapped to his back vibrates rapidly as he keeps his pace.";
  const KAMERA = "A handheld tracking shot follows him from behind, the background softly blurred.";
  const sirali = await uret(`${KOSU} ${KUTU} ${KAMERA}`);
  assert.ok(sirali.indexOf(KOSU) > 0 && sirali.indexOf(KOSU) < sirali.indexOf(KUTU), sirali);
  assert.ok(sirali.includes("carrying a white box on his back. "), sirali);
  const su = "Dark water crashes over the parapet and floods the narrow path.";
  const one = await uret(`${su} ${KUTU} He sprints across the wet rooftops, legs driving hard against the concrete. ${KAMERA}`);
  assert.ok(one.indexOf("He sprints") > 0 && one.indexOf("He sprints") < one.indexOf(su), one);
  // Kahraman başka biçimde anılsa da cümlesi yağmurun önüne geçer.
  const YAGMUR = "Rain hammers the wooden pier.";
  for (const [tarif, cumle] of [
    ["Two young brothers with short black hair, wearing matching yellow raincoats and brown leather boots", "They sprint toward the small boat, arms pumping hard."],
    ["Two young brothers with short black hair, wearing matching yellow raincoats and brown leather boots", "Both brothers sprint toward the small boat, arms pumping hard."],
    ["An old fisherman with a white beard and grey eyes, wearing a yellow oilskin coat and black rubber boots", "The fisherman pulls the rope hand over hand, shoulders heaving."],
    ["A young woman with long red hair and green eyes, wearing a worn blue wool coat and brown boots", "Suddenly she falls back against the wet planks, arms wide."],
    ["A young woman with long red hair and green eyes, wearing a worn blue wool coat and brown boots", "Behind the crates the young woman crouches low and crawls forward."],
    ["Elena, a young woman with long red hair and green eyes, wearing a worn blue wool coat and brown boots", "With one hand Elena grabs the rope and pulls."],
    ["A young android woman with silver eyes and short white hair, wearing a torn grey jumpsuit", "The android leaps across the gap and lands hard."],
    ["A retired judge with grey hair and tired brown eyes, wearing a long black robe and polished shoes", "The judge kicks the cellar door open."],
    ["A weary croupier with short grey hair and thin silver glasses. She wears a dark red vest and a white shirt.", "The croupier sprints between the tables, arms pumping."],
    ["A young woman chemist with short red hair and green eyes, wearing a stained white apron", "The chemist drags the heavy gate open."],
  ]) {
    const x = await uret(`${YAGMUR} ${cumle} ${KAMERA}`, { karakter: tarif });
    assert.ok(x.indexOf(cumle) > 0 && x.indexOf(cumle) < x.indexOf(YAGMUR), `${cumle} | ${x}`);
  }
  // "The android" kahramanın kendisidir: cümlesi başta kalır, ardından gelen "She" cümlesi önüne geçmez.
  const android = await uret(`The android pulls the wet rope with her whole body. She looks up, eyes wide. ${KAMERA}`, { karakter: "A young android woman with silver eyes and short white hair, wearing a torn grey jumpsuit" });
  assert.ok(android.indexOf("The android pulls") > 0 && android.indexOf("The android pulls") < android.indexOf("She looks up"), android);
  // Tarifte yanında duran hayvan kahraman değildir.
  const kedi = await uret(`The cat jumps onto the crate. She sprints toward the boat, arms pumping hard. ${KAMERA}`, { karakter: "A young woman with a black cat and green eyes, wearing a worn blue wool coat and brown boots" });
  assert.ok(kedi.indexOf("She sprints") > 0 && kedi.indexOf("She sprints") < kedi.indexOf("The cat jumps"), kedi);
  const ikinci = { ad: "the guard", tarif: "a broad middle-aged guard with a grey moustache, a dark blue uniform coat and a flat black cap" };
  const bekci = await uret(`The guard slams the iron gate shut. He throws his shoulder against the bars and pushes. ${KAMERA}`, { ikinci });
  assert.ok(bekci.indexOf("He throws") > 0 && bekci.indexOf("He throws") < bekci.indexOf("The guard slams"), bekci);
});

test("final görünen somut bir şeye dayanır; metin yerine nesne dönen alan boş sayılır", async () => {
  const p = paket(3);
  const b = kur({ groq: () => ({ ...p, kapak: { yazi: "KAPI" }, dunya: { yer: "x" } }) });
  await b.dokun("/uret kapı");
  assert.match(b.kayit.groq[0].messages[1].content, /tek karede görünen bir kişiye, hayvana veya eşyaya dayanır/);
  assert.ok(!JSON.stringify(b.kuyruk()).includes("[object"), JSON.stringify(b.kuyruk()));
});

test("dizi bölümünde final sondan ikinci sözde, merak son sözde kalır; etkileşimli bölümde final aranmaz", async () => {
  const kurgu = { ...paket(3).kurgu, kahraman: "yaşlı bekçi", soru: "Işığı kim söndürüyor?", ipucu: "Camdaki beyaz tüy", yanilgi: "İzleyici fırtına sanır", final: "Aslında ışığı yuva yapan yaşlı bir martı söndürüyordu" };
  const DIZI = 'bekçi feneri korur\n\nBu, "Sönen Fener" dizisinin 2. bölümü. Son cümle merak bıraksın.';
  const SECIM = "bekçi feneri korur\n\nBu ETKİLEŞİMLİ bir dizinin 2. bölümü. Hikâye ÇÖZÜLMEDEN biter.";
  const ILK = "Işık her gece aynı dakikada sönüyordu, peki neden?";
  const FINAL = "Feneri söndüren, içine yuva yapan yaşlı bir martıydı!";
  const KANCA = "Ama yuvadaki yumurtalardan biri bakırdandı.";
  const IZLER = "Ama merdivende ıslak ayak izleri duruyordu.";
  const soz = (g) => g.messages[1].content.includes('"seslendirmeler"');
  const uret = async (konu, sozler, cevap = {}) => {
    const p = { ...paket(3), kurgu };
    p.sahneler = p.sahneler.map((x, i) => ({ ...x, seslendirme: sozler[i] }));
    const b = kur({ groq: (g) => (soz(g) ? cevap : p) });
    await b.dokun(`/uret ${konu}`);
    return { is: b.kuyruk()[0], hikaye: b.kayit.groq[0].messages[1].content, istek: b.kayit.groq.find(soz)?.messages[1].content || "" };
  };
  const iyi = await uret(DIZI, [ILK, FINAL, KANCA]);
  assert.deepEqual(iyi.is.kusurlar, []);
  assert.match(iyi.hikaye, /finali sondan ikinci söz söyler/);
  // Aynı sözler tek başına bir videoda kusurdur.
  assert.deepEqual((await uret("bekçi feneri korur", [ILK, FINAL, KANCA])).is.kusurlar, ["finali önceden söyleyen söz"]);
  // İlk söz sızdırınca yalnız o yenilenir, sonraki bölümün merakı aynen kalır.
  const SIZAN = "Yaşlı bir martı feneri her gece söndürüyordu!";
  const k = await uret(DIZI, [SIZAN, FINAL, KANCA], { seslendirmeler: [ILK, FINAL, "Bekçi o geceden sonra feneri martıya bıraktı."] });
  assert.match(k.istek, /bakırdandı\. \(sonraki bölümün merakı: aynen kalsın\)/);
  assert.match(k.istek, /martıydı! \(final YALNIZ burada söylenir/);
  assert.deepEqual([k.is.seslendirmeler, k.is.kusurlar], [[ILK, FINAL, KANCA], []]);
  // Final hiç söylenmediyse kanca değil, sondan ikinci söz yenilenir.
  const yok = await uret(DIZI, [ILK, "Bekçi merdivenleri koşarak çıktı, nefesi kesilmişti!", IZLER], { seslendirmeler: [ILK, FINAL, KANCA] });
  assert.match(yok.istek, /kesilmişti! \(final YALNIZ/);
  assert.deepEqual([yok.is.seslendirmeler, yok.is.kusurlar], [[ILK, FINAL, IZLER], []]);
  assert.deepEqual((await uret(SECIM, [ILK, "Bekçi merdivenleri koşarak çıktı, nefesi kesilmişti!", "Önünde iki kapı duruyordu, zaman daralıyordu."])).is.kusurlar, []);
});

test("konu havada demiyorsa ana nesne asılı yazılmaz: köprünün taşı altı karede ipte sallandı", async () => {
  const kare = async (ad, tarif, konu = "köprünün çatlayan taşı") => {
    const p = { ...paket(3), nesne: { ad, tarif } };
    const son = ad.split(" ").at(-1);
    p.sahneler.forEach((x) => { x.prompt = `It drags the ${son} toward the door. ${x.prompt}`; });
    const b = kur({ groq: () => p });
    await b.dokun(`/uret ${konu}`);
    return b.kuyruk()[0].sahne_promptlari[0].match(/Key object: [^.]*/)?.[0];
  };
  const TAS = "a single ancient sandstone fragment, weathered and cracked, dangling from the bridge's central arch";
  assert.equal(await kare("the hanging stone", TAS), "Key object: the stone, a single ancient sandstone fragment, weathered and cracked");
  assert.match(await kare("the hanging stone", TAS, "havada asılı duran taş"), /^Key object: the hanging stone, /);
  // Asılı durmak eşyanın kendi biçimiyse ad kalır.
  assert.match(await kare("the hanging brass lamp", "a small dented brass lamp with a round red glass shade"), /^Key object: the hanging brass lamp, /);
});

test("örülen sepet yapıldığı sahnenin olayında yarım diye anılır, tarifi her sahnede aynı kalır (2 Ocak 09:00)", async () => {
  const p = { ...paket(3), nesne: { ad: "the basket", tarif: "a tiny two-handful woven willow basket, pale brown wood, slightly frayed edges" } };
  ["It weaves the willow twigs into a tight ring as it forms the small basket.", "It looks up at the dark sky.", "It hangs the basket on the door."].forEach((x, i) => { p.sahneler[i].prompt = `${x} ${p.sahneler[i].prompt}`; });
  const b = kur({ groq: () => p });
  await b.dokun("/uret fırtınada sepet ören robot");
  const kareler = b.kuyruk()[0].sahne_promptlari, tarif = (x) => x.match(/Key object: [^.]*/)?.[0];
  assert.match(tarif(kareler[0]), /^Key object: the basket, a tiny two-handful woven willow basket/);
  assert.equal(tarif(kareler[2]), tarif(kareler[0]));
  assert.match(kareler[0], /as it forms the small half-woven basket\./);
  assert.doesNotMatch(kareler.slice(1).join(" "), /half-woven/);
});

test("ana nesnenin tarifi onu anan sahnelere ve ara plana birebir aynı 'Key object' cümlesiyle girer; değişen hâli taşınmaz", async () => {
  const uret = async (nesne, degis = () => {}) => {
    const p = { ...paket(3), nesne };
    p.sahneler[0].prompt = `It lifts the lantern toward the door. ${p.sahneler[0].prompt}`;
    p.sahneler[2].prompt = `It hangs the lantern on the door. ${p.sahneler[2].prompt}`;
    p.sahneler[1].prompt = p.sahneler[1].prompt.replaceAll("lantern", "amber");
    p.sahneler[1].ara = "Rust flakes fall from the swinging handle. Macro insert shot of the lantern in the copper claw, eye-level, shallow depth of field, gentle push-in";
    degis(p);
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0];
  };
  const CUMLE = "Key object: the storm lantern, a small dented brass lantern with a round red glass and a wire handle. ";
  const nesne = { ad: "The storm lantern", tarif: "A small dented brass lantern with a round red glass and a wire handle, its lamp still unlit." };
  const is = await uret(nesne);
  assert.deepEqual(is.kusurlar, []);
  assert.deepEqual(is.sahne_promptlari.map((x) => x.includes(CUMLE)), [true, false, true]);
  assert.ok(is.sahne_promptlari[0].startsWith(`${is.karakter}. ${is.dunya}. ${CUMLE}It lifts the lantern`));
  assert.ok(is.ara_cekimler[0].prompt.startsWith(`${is.karakter}. ${is.dunya}. ${CUMLE}Rust flakes fall`));
  assert.match((await uret(nesne, (p) => { p.sahneler = paket(3).sahneler; p.dunya = "A misty pine forest with one round moss-covered stone door taller than a man, warm light"; p.sahneler.forEach((x) => { x.prompt = x.prompt.replaceAll("lantern", "amber"); }); })).kusurlar.join(), /ana nesnesi hiçbir sahnede/);
  // Tarifsiz nesne cümle olmaz, kusur olarak editöre gider.
  const eksik = await uret({ ad: "the lantern", tarif: "old" });
  assert.ok(!eksik.sahne_promptlari.join().includes("Key object"));
  assert.match(eksik.kusurlar.join(), /ana nesne/);
});

test("sabit kahramanlı videoda (Pıt, dizinin sonraki bölümü) ikinci kişi de tarifiyle çizilir, tarifi yoksa kusur sayılır", async () => {
  const uret = async (ikinci) => {
    const p = { ...paket(3), ikinci };
    p.sahneler[1].prompt += " The shepherd boy pushes the door from the other side.";
    const b = kur({ groq: () => p });
    await b.dokun("/uret Pıt kapıyı çobanla birlikte açar");
    assert.match(b.kuyruk()[0].karakter, /Pıt|robot/i);
    return { is: b.kuyruk()[0], editor: b.kayit.groq.find(editor)?.messages[1].content.split("Şunları sırayla")[0] || "" };
  };
  const { is } = await uret({ ad: "the shepherd boy", tarif: "a ten-year-old boy with short brown hair, a green wool vest, grey trousers and muddy boots" });
  assert.deepEqual(is.sahne_promptlari.map((x) => x.includes("Second character: the shepherd boy, a ten-year-old boy")), [false, true, false]);
  assert.match((await uret(null)).editor, /ikinci kişi var ama/);
});

test("bebek ve ufaklık diye anılan küçük yan kişi de tarifiyle çizilir; bebek arabası, yavru keçi ve büyük çocuk bebek sayılmaz (denetim, #1043)", async () => {
  const var_mi = async (cumle, tarif) => {
    const p = { ...paket(3), ikinci: { ad: "the grandson", tarif } };
    p.sahneler[1].prompt += ` ${cumle}`;
    const b = kur({ groq: () => p });
    await b.dokun("/uret Pıt torunu uyutur");
    return b.kuyruk()[0].sahne_promptlari[1].includes("Second character: the grandson");
  };
  const KUCUK = "a 2-year-old toddler boy with short brown hair, a green wool vest, grey trousers and soft boots", BUYUK = "a 15-year-old boy with short brown hair, a green wool vest, grey trousers and muddy boots";
  for (const x of ["The baby sleeps beside the warm stove.", "The infant reaches for the red blanket.", "He lifts the little one onto the chair."]) assert.equal(await var_mi(x, KUCUK), true, x);
  assert.equal(await var_mi("The baby stroller stands near the door.", KUCUK), false);
  assert.equal(await var_mi("The baby goat sleeps near the door.", KUCUK), false);
  assert.equal(await var_mi("The baby sleeps beside the warm stove.", BUYUK), false);
});

test("izletme gücü: masal girişi ve soyut son yeniden yazdırılır, somut sürpriz olduğu gibi kalır", async () => {
  const uret = async (ilk, son) => {
    const p = paket(3);
    p.sahneler[0].seslendirme = ilk;
    p.sahneler[2].seslendirme = son;
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0].kusurlar.join();
  };
  const ILK = "Köprü çökerken herkes kaçıyordu, yalnız bir postacı geri koştu!";
  const SON = "Mektupları üç yavru kediye yer açmak için boşaltmıştı.";
  assert.equal(await uret(ILK, SON), "");
  for (const x of ["Bir zamanlar sisli bir ormanda yolunu arayan küçük bir robot tek başına koşardı.", "Uzak bir ormanın derinliklerinde küçük ve yalnız bir bakır robot sessizce yaşıyordu."]) assert.match(await uret(x, SON), /yavaş açılış/, x);
  for (const x of ["Kartal çocuğu kayanın üzerine bıraktı, altın ışık yayıldı ve bir efsane doğdu.", "Kumların arasından fışkıran su, umudu yeniden yeşertti.", "Son anda baykuş kırık kanadıyla bile bu koca şehrin kaderini yeniden yazdı.", "Ödülünü alan küçük robot mutfakta parlıyor, peki sizin en büyük sırrınız ne?", "O küçük ayakkabı, kasabadaki bir yetimin tek dayanağıydı!"]) assert.match(await uret(ILK, x), /soyut veya klişe son/, x);
  for (const x of ["O kırık saat, babasından kalan tek hatırasıydı.", "Tek dayanağı olan duvara çarpan çoban, köpeğini kucağına aldı."]) assert.doesNotMatch(await uret(ILK, x), /soyut veya klişe son/, x);
});

test("Rastgele konuyu Türkçesi sağlam modele seçtirir, hikâyeyi yazan büyük modelin dakikalık hakkı dolmaz", async () => {
  const b = kur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] } : paket(6)) });
  await b.dokun("/uret_rastgele");
  assert.deepEqual(b.kayit.groq.slice(0, 3).map((g) => g.model), ["qwen/qwen3.8-27b", "openai/gpt-oss-120b", "qwen/qwen3.8-27b"]);
});

const juriIstegi = (g) => g.messages[1].content.includes("Her adayı şu sorularla sına");
const SECILEN = { fikir: "Yaşlı balıkçı, buz tutmuş iskeleden kopan halata asılıp batan kayığını kıyıya çekmeye çalışır", neden: "Halat her çekişte biraz daha kopar" };
const oy = (no, x = {}) => ({ no, yarar: "evet", acik: "evet", cekim: "evet", merak: "evet", kusur: "sonu belli", ...SECILEN, ...x });
const JURI = { ...SECILEN, oylar: [oy(1)] };
const ELENDI = { oylar: [oy(1, { yarar: "hayır" })] };
const hazirKur = (secenek = {}) =>
  kur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] } : juriIstegi(g) ? JURI : paket(6)), ...secenek });
const zaman = (b) => worker.scheduled({}, b.env, {});
const havuz = (b) => JSON.parse(b.store.get("hazir_rastgele") || "{}");

test("konuyu jüri değil kod seçer: mantıksız ya da anlaşılmayan aday elenir, eşitlikte puanı yüksek olan kalır", async () => {
  const [bir, iki, uc] = ["Küçük çocuk uçurtması için rüzgârı bakkaldan satın alıp borcunu gölgesiyle öder", "Yaşlı fırıncı sönen ateşi kendi sandalyesini yakarak canlandırıp ekmekleri şafağa yetiştirir", "Genç dağcı tipi bastırmadan çığ altında kalan köpeğini çıplak elleriyle kazarak arar"];
  const sec = async (oylar) => {
    const b = hazirKur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday(bir, 9), aday(iki, 8), aday(uc, 7)] } : juriIstegi(g) ? { oylar: [bir, iki, uc].map((fikir, i) => oy(i + 1, { fikir, ...oylar[i] })) } : paket(6)) });
    await zaman(b);
    return havuz(b).liste?.[0]?.karar.fikir;
  };
  assert.equal(await sec([{}, {}, {}]), bir);
  assert.equal(await sec([{ yarar: "Hayır, rüzgâr satılmaz" }, {}, {}]), iki);
  assert.equal(await sec([{ yarar: false }, { yarar: true, acik: true, cekim: true, merak: true }, { yarar: "Evet." }]), iki);
  assert.equal(await sec([{ acik: "hayır" }, { merak: "hayır" }, {}]), uc);
  // "Yaşlı bir sokak köpeği, küçük bir kuşu kanatları altına alarak taşıyor" öteki soruların hepsinden geçmişti.
  assert.equal(await sec([{ beden: "Hayır, köpeğin kanadı yoktur" }, { beden: "evet" }, {}]), iki);
  assert.equal(await sec([{ cekim: "hayır" }, { yarar: "hayır" }, { acik: "hayır" }]), bir);
  assert.equal(await sec([{ yarar: "hayır" }, { yarar: "hayır" }, { acik: "hayır" }]), undefined);
  // Sağlam cümle aynen kalır; düzeltilmişi ancak konunun ayrıntılarını koruyorsa alınır.
  assert.equal(await sec([{ fikir: "" }, {}, {}]), bir);
  assert.equal(await sec([{ yarar: "hayır" }, { fikir: "Yaşlı fırıncı, gün doğmadan yetişmesi gereken ekmekler için son çaresine başvuruyor" }, {}]), iki);
  const duzgun = iki.replace("canlandırıp ekmekleri şafağa yetiştirir", "canlandırır, ekmekleri şafağa yetiştirmeye çalışır");
  assert.equal(await sec([{ yarar: "hayır" }, { fikir: duzgun }, {}]), duzgun);
});

test("hazırlıkta konuyu iki model ayrı çekirdeklerden yazar, editör sekiz adayı birlikte sınar; biri susarsa öteki yeter", async () => {
  const dort = (kim) => Array.from({ length: 4 }, (_, i) => aday(`${kim} ${["halatı kemeriyle", "vagonu kumla", "kayığı fıçıyla", "çanı kalasla"][i]} durdurup ${["iskeleyi", "istasyonu", "limanı", "kuleyi"][i]} yıkılmaktan kurtarmaya çalışır`, 9));
  const calistir = async (gemma, groqAdaylari = dort("Yaşlı balıkçı")) => {
    const b = hazirKur({ groq: (g) => (kararIstegi(g) ? { adaylar: groqAdaylari } : juriIstegi(g) ? JURI : paket(6)) });
    const cf = [];
    b.env.AI = { run: async (model, g) => { cf.push(g); return { response: kararIstegi(g) ? gemma : juriIstegi(g) ? { oylar: [oy(6, { fikir: "", yarar: "evet" })] } : {} }; } };
    await zaman(b);
    return { b, istekler: [b.kayit.groq.find(kararIstegi), cf.find(kararIstegi)].map((g) => g.messages[1].content), juri: cf.find(juriIstegi).messages[1].content };
  };
  const x = await calistir({ adaylar: dort("Genç makinist") });
  const cekirdek = (m) => m.split(/sen bul[^\n]*:\n/)[1].split("4. adayda")[0];
  assert.notEqual(...x.istekler.map(cekirdek));
  assert.match(x.juri, /8 konu adayı/);
  assert.equal(havuz(x.b).liste[0].karar.fikir, "Genç makinist vagonu kumla durdurup istasyonu yıkılmaktan kurtarmaya çalışır");
  assert.match((await calistir({})).juri, /4 konu adayı/);
  assert.match((await calistir({ adaylar: dort("Genç makinist") }, [])).juri, /4 konu adayı/);
});

test("zamanlayıcı Rastgele'nin senaryosunu önceden yazar; düğmeye basınca AI beklenmeden o senaryo gelir", async () => {
  const b = hazirKur();
  await zaman(b);
  const [x] = havuz(b).liste;
  assert.equal(x.karar.fikir, JURI.fikir);
  assert.equal(x.paket.sahneler.length, 6);
  assert.equal(b.kayit.groq[0].model, "openai/gpt-oss-120b");
  // Hazırlık kuyruğa iş koymaz, pod açmaz, mesaj atmaz.
  assert.equal(b.kuyruk().length, 0);
  assert.ok(!b.acti());
  const once = b.kayit.groq.length;
  await b.dokun("/uret_rastgele");
  assert.equal(b.kayit.groq.length, once);
  const [is] = b.kuyruk();
  assert.equal(is.konu, JURI.fikir);
  assert.deepEqual(is.sahne_promptlari, x.paket.sahneler.map((k) => k.prompt));
  assert.match(b.son().text, /HER ŞEYE KARAR VERDİM[\s\S]*Halat her çekişte/);
  assert.equal(havuz(b).liste.length, 0);
  // "Yeniden Yaz" hazır metni geri getirmez, aynı konuyu yeniden yazdırır.
  await b.dokun(`/uret_yenile ${is.id}`);
  assert.ok(b.kayit.groq.length > once);
  const s = await saglik(b);
  assert.equal(s.hazir_senaryo, 0);
  assert.match(s.hazirlik, /1\. deneme: \d+ kusur/);
});

test("hazır senaryo Sonu Başta açıkken verilirse yalnız merak sözü yazılır; açıkken hazırlanan söz sonradan sorulmaz, ayar kapanınca işe girmez", async () => {
  const sozlu = (g) => (merakIstegi(g) ? { sozler: ["Sis onu yutacak mı?"] } : null);
  const calistir = async (hazirlarken, verirken) => {
    const b = hazirKur({ kv: { wiz_acilis: hazirlarken }, groq: (g) => sozlu(g) || (kararIstegi(g) ? { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] } : juriIstegi(g) ? JURI : paket(6)) });
    await zaman(b);
    const once = b.kayit.groq.length, merak = havuz(b).liste[0].paket.merak;
    b.store.set("wiz_acilis", verirken);
    await b.dokun("/uret_rastgele");
    return [merak, b.kayit.groq.slice(once).map(merakIstegi), b.kuyruk()[0].sonu_basta];
  };
  assert.deepEqual(await calistir("", "ac"), [undefined, [true], "Sis onu yutacak mı?"]);
  assert.deepEqual(await calistir("ac", "ac"), ["Sis onu yutacak mı?", [], "Sis onu yutacak mı?"]);
  assert.deepEqual(await calistir("ac", ""), ["Sis onu yutacak mı?", [], undefined]);
});

test("hazır senaryo en çok üç tane birikir; günlük deneme sınırlıdır, dört adayı da mantıksız bulan editör senaryo yazdırmaz", async (t) => {
  // Saat 21:00'den (UTC) sonra dolu havuz bir kez daha tazelenir: test o saatlerde koşunca kendiliğinden kalıyordu.
  // Günde iki yazım hakkı var (günde altı denemeden sonra, 2 Ocak): üç tane ancak ikinci gün birikir, dolu havuza gündüz bir aday yazılır.
  const saat = (n, gun = 0) => (t.mock.timers.reset(), t.mock.timers.enable({ apis: ["Date"], now: new Date().setUTCHours(n, 30, 0, 0) + gun * 864e5 }));
  const calistir = async (silinen, n = 12) => {
    const b = hazirKur();
    for (let i = 0; i < 8; i++) {
      saat(n, Math.floor(i / 4));
      ["konu_gecmisi", "konu_dizini", ...silinen].forEach((k) => b.store.delete(k));
      await zaman(b);
    }
    return havuz(b);
  };
  const havuzu = await calistir(["soz_gecmisi"]);
  assert.deepEqual([havuzu.liste.length, havuzu.deneme], [3, 1]);
  const aksam = await calistir(["soz_gecmisi"], 22);
  assert.deepEqual([aksam.liste.length, aksam.deneme], [3, 2]);
  saat(12);
  // Hazırdakinin sözlerini ve başlığını tekrarlayan ikinci senaryo havuza girmez.
  assert.equal((await calistir([])).liste.length, 1);
  saat(12);
  const dolu = hazirKur({ kv: { hazir_rastgele: JSON.stringify({ gun: new Date().toISOString().slice(0, 10), deneme: 9, liste: [] }) } });
  await zaman(dolu);
  assert.equal(dolu.kayit.groq.length, 0);
  const ret = kur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] } : ELENDI) });
  await zaman(ret);
  assert.equal(havuz(ret).liste.length, 0);
  // Bir kez daha aranır (iki aday, iki editör isteği), o da olmazsa nedeni yazılır.
  assert.equal(ret.kayit.groq.length, 4);
  assert.match(havuz(ret).son, /konu çıkmadı; .*editör adayların hepsini eledi/);
  let kac = 0;
  const ikinci = hazirKur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Genç dağcı çığ kapıyı örtmeden buz mağarasından kardeşini çıkarmak için koşar", 9)] } : juriIstegi(g) ? (kac++ ? JURI : ELENDI) : paket(6)) });
  await zaman(ikinci);
  assert.deepEqual([havuz(ikinci).liste.length, havuz(ikinci).deneme, kac], [1, 1, 2]);
});

test("üslup kusuru havuzda yarım sayılır: beylik açılış ve başlık girer, yanına ağır kusur eklenince girmez", async () => {
  const calistir = async (bozan = () => {}) => {
    const p = paket(6);
    p.baslik = "Ormandaki Gizemli Kapının Büyük Sırrı";
    p.sahneler[0].seslendirme = "Köyün kaderi bu karanlık ormanın ardında yatıyordu!";
    bozan(p);
    const b = hazirKur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] } : juriIstegi(g) ? JURI : p) });
    await zaman(b);
    return havuz(b);
  };
  const uslup = await calistir();
  assert.equal(uslup.liste.length, 1, uslup.son);
  assert.equal(uslup.liste[0].paket.kusurlar.length, 2);
  assert.equal((await calistir((p) => (p.sahneler[2].seslendirme = "Kapı durdu."))).liste.length, 0);
});

test("Groq modellerinin hepsi kaldırılsa bile senaryo yazılır: yerine geçen model izde görünür", async () => {
  const b = kur({ groq: () => paket(3) });
  const asil = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/openai/v1/models")) return Response.json({ data: [{ id: "moonshotai/kimi-k3" }, { id: "whisper-large-v3" }] });
    const g = String(url).includes("groq.com") && JSON.parse(init.body);
    if (g && !g.model.startsWith("moonshotai/")) return Response.json({ error: { message: `The model \`${g.model}\` does not exist or you do not have access to it.`, code: "model_not_found" } }, { status: 404 });
    return asil(url, init);
  };
  await b.dokun("/uret kapı");
  const [is] = b.kuyruk();
  assert.equal(is.sahne_promptlari.length, 3);
  assert.match(is.ai_izi, /gpt-oss-120b→kimi-k3 \d+\.\dsn tamam/);
  vekilleriUnut();
});

test("tarifi yazılmamış ikinci kişi tek başına ağır kusurdur: havuza girmez, kuyruktaki pod almadan önce yeniden yazılır", async () => {
  // 3fx2t8g5'in altıncı sahnesi: çocuğun tarifi yoktu, yerine kahraman çizildi.
  const cocuklu = (ikinci) => (p) => {
    p.sahneler[2].prompt += " The boy steps across the now solid bridge.";
    if (ikinci) p.ikinci = { ad: "the shepherd boy", tarif: "a ten-year-old boy with short brown hair, a green wool vest, grey trousers and muddy boots" };
    return p;
  };
  const havuzda = async (ikinci) => {
    const b = hazirKur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Genç dağcı çığ kapıyı örtmeden buz mağarasından kardeşini çıkarmak için koşar", 9)] } : juriIstegi(g) ? JURI : cocuklu(ikinci)(paket(6))) });
    await zaman(b);
    return havuz(b);
  };
  const tarifsiz = await havuzda(false);
  assert.equal(tarifsiz.liste.length, 0);
  assert.match(tarifsiz.son, /1 kusur \(ikinci kişi var ama/);
  const tarifli = await havuzda(true);
  assert.equal(tarifli.liste.length, 1, tarifli.son);

  let yanit = () => cocuklu(false)(paket(3));
  const b = kur({ groq: () => yanit() });
  await b.dokun("/uret kapı");
  assert.deepEqual(b.kuyruk()[0].kusurlar, ["ikinci kişi var ama ikinci alanında tarifi yok"]);
  assert.match(b.kayit.groq.find(editor).messages[1].content, /ikinci alanı \{"ad", "tarif"\} olarak doldurulsun/);
  yanit = () => cocuklu(true)(paket(3));
  const [is] = (await b.api("/kuyruk_api")).queue;
  assert.deepEqual(is.kusurlar, []);
  assert.match(is.sahne_promptlari[2], /Second character: the shepherd boy/);
});

test("editör aday numarasını karıştırsa da tarz ve süre, düzelttiği cümlenin adayından gelir", async () => {
  const b = hazirKur({ groq: (g) => (kararIstegi(g)
    ? { adaylar: [{ ...aday("Genç dağcı çığ kapıyı örtmeden buz mağarasından kardeşini çıkarmak için koşar", 9), tarz: "doga", sure: 15 }, aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 5)] }
    : juriIstegi(g) ? JURI : paket(6)) });
  await zaman(b);
  const { tarz, sure } = havuz(b).liste[0].karar;
  assert.deepEqual([tarz, sure], ["korku", 30]);
});

test("doğa belgeselinde konu, hikâye ve paket gerçek hayvan davranışına göre sınanır; başka tarzda sorulmaz", async () => {
  const sorular = async (tarz) => {
    const b = hazirKur({ groq: (g) => (kararIstegi(g) ? { adaylar: [{ ...aday(JURI.fikir, 9), tarz }] } : juriIstegi(g) ? JURI : { ...paket(6), sahneler: paket(6).sahneler.map((x, i) => (i ? x : { ...x, prompt: "A door." })) }) });
    b.env.AI = { run: async (model, { messages: [, { content }] }) => ({ response: content.includes("sonra soruları cevapla") ? SAGLAM : content.includes("Her adayı şu") ? JURI : paket(6) }) };
    const gorulen = [];
    const asil = b.env.AI.run;
    b.env.AI.run = (m, g) => (gorulen.push(g.messages[1].content), asil(m, g));
    await zaman(b);
    return [...gorulen, ...b.kayit.groq.map((g) => g.messages[1].content)].filter((x) => /gerçek bir doğa belgeseli/i.test(x));
  };
  const doga = await sorular("doga");
  for (const tur of [/Her adayı şu sorularla sına/, /sonra soruları cevapla/, /Şunları sırayla/]) assert.ok(doga.some((x) => tur.test(x)), String(tur));
  assert.deepEqual(await sorular("korku"), []);
});

test("başka bölgenin eski kopyası geri yazılsa da aynı hazır senaryo ikinci kez verilmez", async () => {
  const b = hazirKur();
  await zaman(b);
  const eski = b.store.get("hazir_rastgele");
  await b.dokun("/uret_rastgele");
  b.store.set("hazir_rastgele", eski);
  const once = b.kayit.groq.length;
  await b.dokun("/uret_rastgele");
  assert.ok(b.kayit.groq.slice(once).some(kararIstegi));
  b.store.set("hazir_rastgele", eski);
  assert.equal((await saglik(b)).hazir_senaryo, 0);
});

test("okunacak yazıya dayanan konu hazırlıkta editöre gösterilmez", async () => {
  const b = hazirKur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Genç postacı, fırtınada uçan mektubu yakalayıp yazısı silinmeden dedesine okumaya koşar", 10), aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 5)] } : juriIstegi(g) ? JURI : paket(6)) });
  await zaman(b);
  const juri = b.kayit.groq.find(juriIstegi).messages[1].content;
  assert.match(juri, /1 konu adayı/);
  assert.doesNotMatch(juri, /mektubu/);
});

test("kurallar değişince hazır senaryo atılmaz, yeni kurallardan geçirilir; geçemeyen atılır", async () => {
  const kur2 = async (degistir) => {
    const b = hazirKur();
    await zaman(b);
    const h = havuz(b);
    const [ilk] = h.liste;
    const asil = structuredClone(ilk);
    ilk.kod = "eski";
    degistir(ilk);
    b.store.set("hazir_rastgele", JSON.stringify({ ...h, deneme: 1 }));
    const once = b.kayit.groq.length;
    return { b, asil, once };
  };
  // Eski kuralla kurulmuş sahne metni, ham hâlinden yeniden kurulur; yapay zekâya gidilmez, günlük deneme harcanmaz.
  const { b, asil, once } = await kur2((x) => { x.paket.sahneler[0].prompt = "eski kuralla kurulmuş"; });
  await zaman(b);
  assert.deepEqual(havuz(b).liste.map((x) => [x.kod, x.paket.sahneler]), [[asil.kod, asil.paket.sahneler]]);
  assert.equal(havuz(b).deneme, 1);
  await b.dokun("/uret_rastgele");
  assert.equal(b.kayit.groq.length, once);
  assert.deepEqual(b.kuyruk()[0].sahne_promptlari, asil.paket.sahneler.map((x) => x.prompt));
  assert.ok(!("ham" in b.kuyruk()[0]));
  // Boş ayrıntı listesi tek kusur olsa da havuzda kalmaz.
  const l = await kur2((x) => { x.paket.ham.sahneler[1].prompt = `It pushes the gate, ${["edge wet", "crack wide", "weight low", "face dark"].map((y) => `the gate's ${y}`).join(", ")}. ${x.paket.ham.sahneler[1].prompt}`; });
  const yazarla = async (b) => { b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env); await b.dokun("/uret_rastgele"); await b.env.YAZAR.calistir(); }; // canlıda düğmenin işini yazar yapar
  await yazarla(l.b);
  assert.ok(l.b.kayit.groq.slice(l.once).some(kararIstegi));
  const c = await kur2((x) => { x.paket.ham.baslik = ""; });
  await yazarla(c.b);
  assert.ok(c.b.kayit.groq.slice(c.once).some(kararIstegi));
});

test("sağlık yoklaması ve yazarsız istek hazır senaryoları yeniden ölçmez: kodu eski üç senaryonun sayısı ve puanı aynen görünür (62. paketin geri alınan yayını)", async () => {
  const b = hazirKur();
  await zaman(b);
  const h = havuz(b), [ilk] = h.liste;
  // Kodu eski üç senaryonun ham hâli bozuk: kurallardan geçirilse üçü de düşerdi.
  const liste = [0, 1, 2].map((i) => ({ ...structuredClone(ilk), ts: ilk.ts - i * 1000, kod: "eski", puan: 70 + i, paket: { ...structuredClone(ilk.paket), ham: { baslik: "", sahneler: [] } } }));
  b.store.set("hazir_rastgele", JSON.stringify({ ...h, liste }));
  const s = await saglik(b);
  assert.deepEqual([s.hazir_senaryo, s.hazir_puan], [3, [70, 71, 72]]);
  assert.ok(havuz(b).liste.every((x) => x.kod === "eski"), "yoklama havuza yazmaz");
  // Yazara ulaşılamayan istekte senaryo olduğu gibi verilir, kalanlar eski koduyla bekler; onları yazar yeni kurallardan geçirir.
  const once = b.kayit.groq.length;
  await b.dokun("/uret_rastgele");
  assert.equal(b.kayit.groq.length, once);
  assert.deepEqual(b.kuyruk()[0].sahne_promptlari, ilk.paket.sahneler.map((x) => x.prompt));
  assert.deepEqual(havuz(b).liste.map((x) => [x.kod, x.puan]), [["eski", 70], ["eski", 71]]);
  assert.equal((await saglik(b)).hazir_senaryo, 2);
});

test("ayarı ya da biçimi değişen, eskiyen hazır senaryo olduğu gibi kullanılmaz", async () => {
  const hazirla = async (degistir) => {
    const b = hazirKur();
    await zaman(b);
    await degistir(b);
    const once = b.kayit.groq.length;
    await b.dokun("/uret_rastgele");
    return { is: b.kuyruk()[0], cagri: b.kayit.groq.slice(once), kalan: havuz(b).liste.length };
  };
  const oynat = (alan) => (b) => {
    const h = havuz(b);
    Object.assign(h.liste[0], alan);
    b.store.set("hazir_rastgele", JSON.stringify(h));
  };
  // Başka ses seçildi: konu kalır, senaryo o sese göre yeniden yazılır.
  const ses = await hazirla((b) => b.store.set("wiz_anlatici", "korku"));
  assert.equal(ses.is.konu, JURI.fikir);
  assert.ok(ses.cagri.length > 0 && !ses.cagri.some(kararIstegi));
  assert.ok((await hazirla(oynat({ ts: Date.now() - 8 * 86400000 }))).cagri.some(kararIstegi));
  // Ham hâli saklanmamış senaryo yeni kurallardan geçirilemez: bir gün yaşar. Saklanan iki gün sonra da durur.
  const ikiGun = { ts: Date.now() - 2 * 86400000 };
  assert.deepEqual((await hazirla(oynat(ikiGun))).cagri, []);
  assert.ok((await hazirla((b) => { oynat(ikiGun)(b); const h = havuz(b); delete h.liste[0].paket.ham; b.store.set("hazir_rastgele", JSON.stringify(h)); })).cagri.some(kararIstegi));
  const yatay = await hazirla((b) => b.store.set("wiz_yayin", "video"));
  assert.ok(yatay.cagri.some(kararIstegi));
  assert.equal(yatay.kalan, 1);
});

const okumaIstegi = (g) => g.messages[1].content.includes("ilk kez izleyen biri gibi");

test("son okuma yalnız kusurlu sözü değiştirir; yeni kusur getiren ya da sağlam sözü elleyen düzeltme alınmaz", async () => {
  const oku = async (okuma, secim = []) => {
    const b = hazirKur();
    b.env.AI = {
      run: async (model, istek) => {
        if (okumaIstegi(istek)) return { response: { okuma: okuma(istek) } };
        if (istek.messages[1].content.includes("iki yazım var")) return { response: { secim } };
        throw new Error("yalnız son okuma");
      },
    };
    await zaman(b);
    return havuz(b).liste[0].paket;
  };
  const dokunma = { kusur: "yok", yer: "", yeni: "" };
  const asil = await oku((g) => [...g.messages[1].content.matchAll(/Söz: /g)].map(() => dokunma));
  const sozler = asil.sahneler.map((x) => x.seslendirme);
  assert.doesNotMatch(asil.ai_izi, /son okuma/);
  const iyi = "Oysa bu 2. sahne hikâyeyi yorulmadan bir sonrakine taşır!";
  assert.notEqual(sozler[1], iyi);
  const yanit = (yeni) => sozler.map((_, i) => yeni[i] || dokunma);
  const degisen = await oku(() => yanit({ 1: { kusur: "bozuk", yer: "x", yeni: iyi } }));
  assert.deepEqual(degisen.sahneler.map((x) => x.seslendirme), sozler.map((x, i) => (i === 1 ? iyi : x)));
  assert.match(degisen.ai_izi, /son okuma: 2 bozuk \(yeniden yazıldı, eskisi: /);
  assert.deepEqual(degisen.ham.sahneler.map((x) => x.seslendirme), degisen.sahneler.map((x) => x.seslendirme));
  for (const yeni of [{ 1: { kusur: "yok", yer: "", yeni: iyi } }, { 1: { kusur: "bozuk", yer: "x", yeni: "Kısa." } }, { 1: { kusur: "cevapsiz", yer: "x", yeni: iyi } }])
    assert.deepEqual((await oku(() => yanit(yeni))).sahneler.map((x) => x.seslendirme), sozler);
  // Bozuk Türkçe dışındaki yargıları hakem onaylar: eskiyi seçer, "ayni" der ya da yanıt vermezse söz yerinde kalır.
  const ikinci = async (kusur, secim) => (await oku(() => yanit({ 1: { kusur, yer: "x", yeni: iyi } }), secim)).sahneler[1].seslendirme;
  assert.equal(await ikinci("tekrar", [{ no: 2, iyi: "B" }]), iyi);
  for (const secim of [[{ no: 2, iyi: "A" }], [{ no: 2, iyi: "ayni" }], []]) assert.equal(await ikinci("tekrar", secim), sozler[1]);
  assert.equal(await ikinci("amacsiz", [{ no: 2, iyi: "B" }]), iyi);
  assert.equal(await ikinci("bozuk", []), iyi);
  assert.deepEqual((await oku(() => [dokunma])).sahneler.map((x) => x.seslendirme), sozler, "eksik yanıt alınmaz");
  // 2 Ocak 15:00 videosu: "Veteriner köpeği yere bıraktı, annesiyle mutlu adımlarla yürüdü!" yerine "Köpeği yere bıraktı, aslında annesi için onu sırtına almıştı!" yazıldı; sorulmayan sebep görülen sonucun yerini almaz.
  const son = async (yeni) => (await oku(() => yanit({ [sozler.length - 1]: { kusur: "cevapsiz", yer: "x", yeni } }), ["A", "B"].map((iyi) => ({ no: sozler.length, iyi })))).sahneler.at(-1).seslendirme;
  assert.equal(await son("Robot kapıyı açtı, aslında kardeşi için onu saklamıştı!"), sozler.at(-1));
  assert.equal(await son("Robot kapıyı açtı ve kardeşine sımsıkı sarıldı!"), "Robot kapıyı açtı ve kardeşine sımsıkı sarıldı!");
  // 2 Ocak 18:00 videosu: son okuma "gömleğindeki çocuk figürü rüzgarda dalgalanıyor!" yazdı, figür filmin hiçbir yerinde yoktu; son söz soru da olamaz.
  for (const yeni of ["Robot kapıyı açtı, göğsündeki çocuk figürü rüzgârda dalgalandı!", "Robot açılan kapıdan kardeşine ulaşabildi mi?"]) assert.equal(await son(yeni), sozler.at(-1), yeni);
});

test("düzeltme turları susunca her videoya uyan başlığın yerine yazarın sağlam önerisi geçer, öneri yoksa uyarı kalır (2 Ocak 15:00 videosu)", async () => {
  const yaz = async (ek) => { const b = hazirKur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] } : juriIstegi(g) ? JURI : { ...paket(6), ...ek }) }); await zaman(b); return havuz(b).liste[0].paket; };
  const BOZUK = "Ormandaki Kapının Ardındaki Büyük Sır";
  const a = await yaz({ baslik: BOZUK, baslik_adaylari: [BOZUK, "Denizdeki kaptan pusulasını neden attı?", "Ormandaki robot kapıya neden fener tutuyor?"] });
  assert.equal(a.baslik, "Ormandaki robot kapıya neden fener tutuyor?", "konuyla ilgisiz öneri alınmaz");
  assert.ok(!a.kusurlar.some((k) => /beylik başlık/.test(k))); assert.equal(a.ham.baslik, a.baslik);
  const b = await yaz({ baslik: BOZUK, baslik_adaylari: undefined });
  assert.equal(b.baslik, BOZUK); assert.ok(b.kusurlar.some((k) => /beylik başlık/.test(k)));
  assert.equal((await yaz({ baslik_adaylari: ["Ormandaki robot kapıya neden fener tutuyor?"] })).baslik, paket(6).baslik, "sağlam başlık değişmez");
});

const elestiriIstegi = (g) => g.messages[1].content.includes("ilk kez gören biri gibi sırayla izle, sonra soruları");
const SAGLAM = { istek: "Fener sönmeden kapıya ulaşmak", sonuc: "oldu", olmaz: "yok", sans: "", ayni: "Yok.", yeni: "Işık kendi eski fenerinden geliyormuş", puan: { kanca: 6, merak: 6, surpriz: 5, duygu: 5, akis: 8 } };

test("hazırlıkta iki hikâye ayrı ayrı okunur: az kusurlusu, eşitse puanı yüksek olan seçilir", async () => {
  const kusurlu = { ...SAGLAM, sonuc: "boşta", olmaz: "Robot kapıyı eliyle söker", puan: { kanca: 9, merak: 9, surpriz: 9, duygu: 9, akis: 12 } };
  const YOL = ["Robot birinci yoldan sisin içine koşar ve feneri söner.", "Robot ikinci yoldan sisin içine koşar ve feneri söner."];
  let fikir;
  const dene = async (...cevap) => {
    let yazilan = 0;
    const b = hazirKur({
      groq: (g) => {
        const m = g.messages[1].content;
        if (kararIstegi(g)) return { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] };
        if (juriIstegi(g)) return fikir ? { fikir, oylar: [oy(1, { fikir })] } : JURI;
        if (elestiriIstegi(g)) return {};
        return m.includes("Şimdi SENİN konun") ? { ...paket(6), sahneler: paket(6).sahneler.map((x, i) => (i === 1 ? { ...x, olay: YOL[yazilan++] } : x)) } : paket(6);
      },
    });
    b.env.AI = {
      run: async (model, istek) => {
        const i = elestiriIstegi(istek) ? YOL.findIndex((x) => istek.messages[1].content.includes(x)) : -1;
        if (!cevap[i]) throw new Error("3040: kapasite yok");
        return { response: cevap[i] };
      },
    };
    await zaman(b);
    const goruntu = b.kayit.groq.map((g) => g.messages[1].content).find((m) => m.includes("\nHikâye:\n"));
    return [YOL.findIndex((x) => goruntu.includes(x)) + 1, havuz(b).liste[0].paket.ai_izi.match(/hikâye kusuru [^;]+/)[0]];
  };
  assert.deepEqual(await dene(kusurlu, SAGLAM), [2, "hikâye kusuru unutulan istek+olmaz iş / yok, söz kusuru 0/0, puanı 46/30: 2. seçildi (gpt-oss-120b)"]);
  assert.deepEqual(await dene(SAGLAM, kusurlu), [1, "hikâye kusuru yok / unutulan istek+olmaz iş, söz kusuru 0/0, puanı 30/46: 1. seçildi (gpt-oss-120b)"]);
  assert.equal((await dene(SAGLAM, { ...SAGLAM, puan: { ...SAGLAM.puan, duygu: "7" } }))[0], 2);
  assert.equal((await dene(SAGLAM, SAGLAM))[0], 1);
  assert.equal((await dene(SAGLAM, { ...SAGLAM, yeni: "" }))[0], 1);
  assert.match((await dene({ ...SAGLAM, olmaz: "Yok, olay gerçekçi", sans: null, ayni: false }, { ...SAGLAM, olmaz: "Yok olan köprüde koşuyor", yeni: "Yok, son söz görüneni söylüyor" }))[1], /kusuru yok \/ olmaz iş\+bilinen final,/);
  // Konunun canlısını ya da nedenini atan hikâye geride kalır.
  assert.match((await dene({ ...SAGLAM, eksik: "Develer hiç görünmüyor, koku yerine ayak tabanı var" }, { ...SAGLAM, eksik: "Yok" }))[1], /kusuru konudan sapma \/ yok,.*: 2\. seçildi/);
  // Konunun adını koyduğu araç filmde hiç geçmiyorsa editör görmese de kod görür; bedeniyle yaptığı iş ve eş adlı araç sapma değildir.
  for (const [konu, kusur] of [["Yaşlı balıkçı batan kayığı düdüğüyle iskeleye çağırırken iskele buz tutup çöker", "konudan sapma"], ["Yaşlı balıkçı elleriyle tuttuğu batan kayığı buz tutmuş iskeleye çekerken iskele çöker", "yok"], ["Yaşlı balıkçı lambasıyla batan kayığı aydınlatıp iskeleye çekerken iskele çöker", "yok"]]) {
    fikir = konu;
    assert.match((await dene(SAGLAM, SAGLAM))[1], new RegExp(`kusuru ${kusur} / ${kusur},`), konu);
  }
  // Okunamayan hikâye geride kalır; ikisi de okunamazsa ilkiyle sürer.
  assert.deepEqual(await dene(null, kusurlu), [2, "hikâye kusuru ? / unutulan istek+olmaz iş, söz kusuru 0/0, puanı ?/46: 2. seçildi (gpt-oss-120b)"]);
  assert.equal((await dene())[0], 1);
});

test("seçilen hikâyede mantık kusuru kalırsa yazar onu kusuruyla bir kez daha yazar; yenisi ancak daha iyi okunursa kalır", async () => {
  const kusurlu = { ...SAGLAM, sans: "Dalga kapıyı kendiliğinden açar" };
  const YOL = ["Robot sisin içine koşar ve feneri birden söner.", "Robot elindeki feneri kapıya yaslar ve kilidi açar."];
  const dene = async (ilk, sonraki, dolu = 0) => {
    const onarim = [];
    const yaz = (g) => {
      const tekrar = g.messages[1].content.includes("İzleyen editör şu kusurları buldu:");
      if (tekrar) onarim.push(g);
      if (tekrar && !sonraki) return {};
      return { ...paket(6), sahneler: paket(6).sahneler.map((x, i) => (i === 1 ? { ...x, olay: YOL[Number(tekrar)] } : x)) };
    };
    const b = hazirKur({
      groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] } : juriIstegi(g) ? JURI : g.messages[1].content.includes("Şimdi SENİN konun") ? yaz(g) : elestiriIstegi(g) ? {} : paket(6)),
    });
    b.env.AI = {
      run: async (model, g) => {
        if (!elestiriIstegi(g)) throw new Error("3040: kapasite yok");
        return { response: (g.messages[1].content.includes(YOL[1]) ? sonraki : ilk) || {} };
      },
    };
    const asil = globalThis.fetch;
    globalThis.fetch = async (url, init) => (String(init?.body).includes("İzleyen editör şu kusurları buldu:") && dolu-- > 0 ? new Response("{}", { status: 429, headers: { "retry-after": "0.01" } }) : asil(url, init));
    await zaman(b);
    const goruntu = b.kayit.groq.map((g) => g.messages[1].content).find((m) => m.includes("\nHikâye:\n"));
    return { onarim, kalan: YOL.findIndex((x) => goruntu.includes(x)), iz: havuz(b).liste[0].paket.ai_izi };
  };
  const duzelen = await dene(kusurlu, SAGLAM);
  assert.equal(duzelen.onarim.length, 1);
  assert.deepEqual([duzelen.kalan, duzelen.onarim[0].model], [1, "openai/gpt-oss-120b"]);
  const istek = duzelen.onarim[0].messages[1].content;
  assert.ok(istek.includes(YOL[0]) && istek.includes("Dönüşü kahraman getirmiyor: Dalga kapıyı kendiliğinden açar"));
  assert.match(duzelen.iz, /hikâye kusuru şans \/ şans, söz kusuru 0\/0, puanı 30\/30: 1\. seçildi \(gpt-oss-120b\);.* yeniden yazılan hikâyenin kusuru yok, söz kusuru 0, puanı 30: yenisi kaldı/);
  assert.doesNotMatch(duzelen.iz, /Dalga/, "herkese açık günlükte hikâyeden söz edilmez");
  // Canlıda (28 Ara, 4. deneme) dolan hakkın açılmasına bir saniye varken yeniden yazımdan vazgeçildi.
  assert.equal((await dene(kusurlu, SAGLAM, 1)).kalan, 1, "dakikalık hak dolduysa beklenir");
  // Daha iyi okunmayan, okunamayan ya da yazılamayan yenisi eskisinin yerini alamaz.
  for (const sonraki of [kusurlu, { ...kusurlu, olmaz: "Robot kapıyı eliyle söker" }, {}, null]) {
    const x = await dene(kusurlu, sonraki);
    assert.deepEqual([x.kalan, x.onarim.length], [0, 1]);
  }
  assert.equal((await dene(SAGLAM, SAGLAM)).onarim.length, 0, "sağlam hikâyeye dokunulmaz");
});

test("hazırlıkta hikâye dört kez yazılır, editör sağlamını seçer; dakikalık hakkı dolan model beklenir", async () => {
  const b = hazirKur();
  const cf = [];
  const dusunen = { ...paket(6), kurgu: { ...paket(6).kurgu, final: "Kayıkta uyuyan torunu vardı" } };
  b.env.AI = {
    run: async (model, istek) => {
      if (kararIstegi(istek)) return { response: {} }; // konuyu Groq'taki yazar bulur
      cf.push({ model, istek });
      const m = istek.messages[1].content;
      const c = elestiriIstegi(istek) ? SAGLAM : juriIstegi(istek) ? JURI : dusunen;
      // Üç yanıt biçimi de okunur: sohbet (çitli), düz ve Responses.
      if (juriIstegi(istek)) return { choices: [{ message: { content: "```json\n" + JSON.stringify(c) + "\n```" } }] };
      return model.includes("gemma") ? { response: c } : { output: [{ type: "reasoning", content: [{ text: "düşünüyorum {" }] }, { type: "message", content: [{ type: "output_text", text: "İşte: " + JSON.stringify(c) }] }] };
    },
  };
  const asil = globalThis.fetch;
  let dolu = 1;
  globalThis.fetch = async (url, init) => (String(url).includes("groq.com") && dolu-- > 0 ? new Response("{}", { status: 429, headers: { "retry-after": "0.01" } }) : asil(url, init));
  await zaman(b);
  assert.deepEqual(cf.map((x) => x.model.split("/").at(-1)), ["gemma-4-26b-a4b-it", "gpt-oss-120b", ...Array(5).fill("gemma-4-26b-a4b-it"), "gpt-oss-120b", "gemma-4-26b-a4b-it", "gemma-4-26b-a4b-it"]);
  assert.match(cf[2].istek.messages[1].content, /Şimdi SENİN konun/, "bir hikâyeyi de Groq'takinden başka bir model yazar");
  assert.ok([3, 4, 5, 6].every((i) => elestiriIstegi(cf[i].istek)), "dört hikâye de görüntüsü yazılmadan önce okunur");
  assert.ok(elestiriIstegi(cf[9].istek), "biten senaryo havuzdakilerle kıyaslanmak için bir kez daha okunur");
  assert.match(havuz(b).son, /; biten senaryonun hikâye kusuru yok, puanı 30/);
  assert.ok(okumaIstegi(cf[8].istek), "sözleri en son başka bir model izleyici gibi okur");
  assert.match(cf[7].istek.messages[0].content, /devamlılık/, "acelesi olmayan işte editör düşünen modeldir");
  assert.equal(cf[0].istek.chat_template_kwargs.enable_thinking, false);
  assert.ok(cf[1].istek.max_tokens > 8000);
  assert.equal(b.kayit.groq[0].model, "openai/gpt-oss-120b");
  assert.equal(havuz(b).liste[0].karar.fikir, JURI.fikir);
  assert.match(b.kayit.groq.find((g) => g.messages[1].content.includes("görsel stil")).messages[1].content, /Kayıkta uyuyan torunu vardı/);
  assert.match(havuz(b).son, /gemma-4-26b-a4b-it [\d.]+sn tamam/);
  // Cloudflare'e ulaşılamazsa hazırlık Groq'la sürer.
  const k = hazirKur();
  k.env.AI = { run: async () => { throw new Error("3036: günlük hak bitti"); } };
  await zaman(k);
  assert.equal(havuz(k).liste.length, 1);
  // Düğmeye basan bekletilmez: 429'da hemen sıradaki modele geçilir.
  const c = hazirKur();
  const asil2 = globalThis.fetch;
  let ilk = 1;
  globalThis.fetch = async (url, init) => (String(url).includes("groq.com") && ilk-- > 0 ? new Response("{}", { status: 429, headers: { "retry-after": "30" } }) : asil2(url, init));
  await c.dokun("/uret_rastgele");
  assert.equal(c.kayit.groq[0].model, "openai/gpt-oss-120b");
});

test("dört hikâyeden hangisi sağlamsa o çizilir; biri yazılamazsa kalanlar arasından seçilir", async () => {
  // Hikâyeler yalnız ikinci sözde ayrılır; okuyan yalnız "iyi" olana yüksek puan verir. Sıra: Cloudflare'deki 120b, Groq'un ilk ve ikinci hikâyesi, Gemma.
  const SOZ = ["biraz", "epeyce", "iyice", "birden"].map((x) => `Islak yapraklar kaydıkça paslı dizleri ${x} zorlandı.`);
  const cizilen = async (iyi, cfYazar = true) => {
    let yazilan = 0;
    const hikaye = (i) => ({ ...paket(6), sahneler: paket(6).sahneler.map((x, k) => (k === 1 ? { ...x, seslendirme: SOZ[i] } : x)) });
    const senaristMi = (g) => /senaristisin/.test(g.messages[0].content);
    const b = hazirKur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] } : senaristMi(g) ? hikaye(1 + (yazilan++ % 2)) : paket(6)) });
    b.env.AI = {
      run: async (model, g) => {
        if (senaristMi(g) && !cfYazar) throw new Error("3036: günlük hak bitti");
        const p = g.messages[1].content.includes(SOZ[iyi]) ? 9 : 3;
        return { response: kararIstegi(g) ? {} : juriIstegi(g) ? JURI : elestiriIstegi(g) ? { ...SAGLAM, puan: { kanca: p, merak: p, surpriz: p, duygu: p, akis: p } } : senaristMi(g) ? hikaye(model.includes("gemma") ? 3 : 0) : {} };
      },
    };
    await zaman(b);
    const istek = b.kayit.groq.find((g) => g.messages[1].content.includes("görsel stil")).messages[1].content;
    return SOZ.findIndex((x) => istek.includes(x));
  };
  assert.deepEqual([await cizilen(0), await cizilen(1), await cizilen(2), await cizilen(3)], [0, 1, 2, 3]);
  assert.deepEqual([await cizilen(1, false), await cizilen(2, false)], [1, 2]);
});

// Aynı gerçek senaryonun üç kopyası; konusu, yaşı ve puanı verilen gibidir.
const doluHavuz = async (kopyalar, groq) => {
  let kuruldu = false;
  const b = hazirKur({ groq: (g) => (kuruldu ? groq : okuyan(6))(g) });
  await zaman(b);
  kuruldu = true;
  const h = havuz(b);
  const [x] = h.liste;
  const liste = kopyalar.map((k, i) => ({ ...x, puan: 50, ...k, ts: Date.now() - 86400000 + i, ...(k.yas ? { ts: Date.now() - k.yas * 86400000 } : {}), karar: { ...x.karar, fikir: `${i}. hazır konu` } }));
  b.store.set("hazir_rastgele", JSON.stringify({ ...h, gun: "2026-01-01", liste }));
  ["konu_gecmisi", "konu_dizini", "soz_gecmisi"].forEach((k) => b.store.delete(k));
  return b;
};
const havuzKonulari = (b) => havuz(b).liste.map((x) => x.karar.fikir);
const okuyan = (puan, x = {}) => (g) =>
  kararIstegi(g) ? { adaylar: [aday("Yaşlı balıkçı kopan halata asılıp batan kayığı buz tutmuş iskeleye çekerken iskele çöker", 9)] } : juriIstegi(g) ? JURI : elestiriIstegi(g) ? { ...SAGLAM, puan: { kanca: puan, merak: puan, surpriz: puan, duygu: puan, akis: puan }, ...x } : paket(6);

test("Mert \"hayvan videosu yapma\" dediyse hazır havuzdaki hayvan konusu verilmez, öteki verilir (dilek.js)", async () => {
  const sec = async (dilek) => {
    const b = await doluHavuz([{ puan: 90 }, { puan: 40 }], okuyan(9)), h = havuz(b);
    h.liste[0].karar.fikir = "Köpeği kaybolan çocuk sisli yolda koşar"; // en yüksek puanlı
    b.store.set("hazir_rastgele", JSON.stringify(h));
    if (dilek) b.store.set("asistan_ders", JSON.stringify({ dilek: { konu: dilek } }));
    await b.dokun("🎲 Rastgele");
    const kalan = havuz(b).liste.map((x) => x.karar.fikir);
    return ["Köpeği kaybolan çocuk sisli yolda koşar", "1. hazır konu"].filter((x) => !kalan.includes(x));
  };
  assert.deepEqual(await sec(null), ["Köpeği kaybolan çocuk sisli yolda koşar"]);
  assert.deepEqual(await sec(["hayvan"]), ["1. hazır konu"]);
});

test("hazırlık yazarın kendi işlemci hakkıyla çalışır: kurallar değişse de aynı turda yeni aday yazılır, bot güncellenirse Mert'e mesaj gitmez", async () => {
  const eski = [{ puan: 80, kod: "eski" }, { puan: 40, kod: "eski" }, { puan: 70, kod: "eski" }];
  const b = await doluHavuz(eski, okuyan(9));
  b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
  await zaman(b);
  assert.ok(havuz(b).liste.every((x) => x.kod === "eski"), "zamanlayıcı işi yalnız yazara verir");
  await zaman(b); // yazım sürerken gelen ikinci tur yeni iş başlatmaz
  await b.env.YAZAR.calistir();
  assert.equal(havuz(b).deneme, 1);
  assert.equal(havuz(b).liste.length, 3);
  assert.ok(havuz(b).liste.every((x) => x.kod !== "eski"));
  assert.ok(!havuzKonulari(b).includes("1. hazır konu"), "en zayıfın yerine yenisi geçer");
  assert.equal(b.env.YAZAR.depo("hazir").has("is"), false);
  // Yazar yoksa zamanlayıcı kendi turunda yalnız eskileri yeni kurallardan geçirir.
  const c = await doluHavuz(eski, okuyan(9));
  await zaman(c);
  assert.deepEqual([havuz(c).deneme, havuz(c).liste.some((x) => x.kod === "eski")], [1, false]);
  // İki kez kesilen hazırlık sessizce bırakılır, sonraki tur baştan alır.
  const d = await doluHavuz(eski, okuyan(9));
  d.env.YAZAR = nesneTaklit(SenaryoYazari, d.env);
  await zaman(d);
  const depo = d.env.YAZAR.depo("hazir");
  depo.set("is", { ...depo.get("is"), deneme: 2 });
  const once = d.kayit.tg.length;
  await d.env.YAZAR.calistir();
  assert.equal(d.kayit.tg.length, once);
  assert.equal(depo.has("is"), false);
});

test("dolu havuz da yenilenir: kusursuz aday yalnız puanı en düşük senaryoyu geçerse onun yerine girer, sayı hiç azalmaz", async () => {
  const uc = [{ puan: 80 }, { puan: 40 }, { puan: 70 }];
  const guclu = await doluHavuz(uc, okuyan(9));
  await zaman(guclu);
  assert.deepEqual(havuzKonulari(guclu), ["0. hazır konu", "2. hazır konu", JURI.fikir]);
  assert.equal(havuz(guclu).liste[2].puan, 90);
  assert.match(havuz(guclu).son, /aday 90, en zayıf 40: yerine geçti/);
  const s = await saglik(guclu);
  assert.deepEqual([s.hazir_senaryo, s.hazir_puan], [3, [80, 70, 90]]);
  // Düğmeye basana en yüksek puanlı senaryo gelir.
  await guclu.dokun("/uret_rastgele");
  assert.equal(guclu.kuyruk()[0].konu, JURI.fikir);
  for (const zayif of [okuyan(4), okuyan(9, { olmaz: "3. sahnede çıplak elle ateşi tutuyor" })]) {
    const b = await doluHavuz(uc, zayif);
    await zaman(b);
    assert.deepEqual(havuzKonulari(b), ["0. hazır konu", "1. hazır konu", "2. hazır konu"]);
    assert.match(havuz(b).son, /havuz aynı kaldı/);
  }
  // Puanı yüksek ama kusurlu aday boş yere girer, dolu havuza girmez.
  const kusurlu = (g) => { const p = okuyan(9)(g); return p.sahneler ? { ...p, baslik: "Kısa" } : p; };
  const k = await doluHavuz(uc, kusurlu);
  await zaman(k);
  assert.ok(!havuzKonulari(k).includes(JURI.fikir));
});

test("puansız eski senaryolar yenilemeden önce okunur; okunamayanın yerine kimse geçmez", async () => {
  const puansiz = [{ puan: undefined }, { puan: undefined }, { puan: undefined }];
  const b = await doluHavuz(puansiz, okuyan(6));
  await zaman(b);
  assert.deepEqual(havuz(b).liste.map((x) => x.puan), [60, 60, 60]);
  const sus = await doluHavuz(puansiz, (g) => (elestiriIstegi(g) ? {} : okuyan(6)(g)));
  await zaman(sus);
  assert.deepEqual(havuzKonulari(sus), ["0. hazır konu", "1. hazır konu", "2. hazır konu"]);
});

test("aday yazılırken Rastgele'ye basılırsa hazır senaryo hemen gelir, aday boşalan yere girer", async () => {
  let basildi = false;
  const b = await doluHavuz([{ puan: 80 }, { puan: 60 }, { puan: 70 }], okuyan(2));
  const asil = globalThis.fetch;
  globalThis.fetch = async (url, init) => {
    if (!basildi && String(url).includes("groq.com") && String(init.body).includes("devamlılık")) {
      basildi = true;
      const once = b.kayit.groq.length;
      await b.dokun("/uret_rastgele");
      assert.equal(b.kayit.groq.length, once, "basana senaryo beklenmeden gelir");
    }
    return asil(url, init);
  };
  await zaman(b);
  assert.ok(basildi);
  assert.equal(b.kuyruk()[0].konu, "0. hazır konu");
  assert.deepEqual(havuzKonulari(b), ["1. hazır konu", "2. hazır konu", JURI.fikir]);
});

test("dolu havuz gündüz bir aday yazar, kalan hak gece silinmeden kullanılır; son gününe giren senaryonun yedeği önceden yazılır", async (t) => {
  let saat = 9;
  t.mock.method(Date.prototype, "getUTCHours", () => saat);
  const uc = [{ puan: 80 }, { puan: 80 }, { puan: 80 }];
  const b = await doluHavuz(uc, okuyan(3));
  const tur = async (kez) => {
    for (let i = 0; i < kez; i++) {
      ["konu_gecmisi", "konu_dizini", "soz_gecmisi"].forEach((k) => b.store.delete(k));
      await zaman(b);
    }
    return havuz(b).deneme;
  };
  assert.equal(await tur(4), 1);
  saat = 21;
  assert.equal(await tur(4), 2);
  const eski = await doluHavuz([{ puan: 80, yas: 6.5 }, { puan: 80 }, { puan: 80 }], okuyan(3));
  await zaman(eski);
  assert.deepEqual(havuzKonulari(eski), ["0. hazır konu", "1. hazır konu", "2. hazır konu", JURI.fikir]);
});

// Kahramanı kedi olan paket: 2. sahnede insan eli var.
const kedi = (el = true) => {
  const p = { ...paket(6), karakter: "A small orange tabby cat with green eyes, a torn left ear and a frayed red wool scarf" };
  if (el) p.sahneler[1].prompt = `The left hand grips the door ring. ${p.sahneler[1].prompt}`;
  return p;
};
const kisaTur = (g) => g.messages[1].content.includes("Görüntü tarifleri:");

test("kalan görüntü kusuru için yalnız kusurlu sahne, sahne numarası ve tutan sözcükle yeniden yazdırılır", async () => {
  const temiz = kedi(false).sahneler[1].prompt;
  const b = kur({ groq: (g) => (kisaTur(g) ? { sahneler: [{ no: 2, yer: "", prompt: `It hooks one paw through the door ring. ${temiz}` }] } : kedi()) });
  await b.dokun("/uret kapı");
  const istek = b.kayit.groq.find(kisaTur).messages[1].content;
  assert.match(istek, /- 2\. sahne \("hand"\): hayvanda insan uzvu\. Çözüm: paw/);
  const { sahneler } = JSON.parse(istek.match(/tarifleri:\n(.+)\n/)[1]);
  assert.deepEqual(sahneler.map((x) => x.no), [2]);
  assert.match(istek, /Öteki sahnelerin başı[^\n]*\n1\. /);
  const [is] = b.kuyruk();
  assert.doesNotMatch(is.kusurlar.join(), /insan uzvu/);
  assert.match(is.sahne_promptlari[1], /It hooks one paw through the door ring/);
  assert.equal(is.seslendirmeler[1], kedi().sahneler[1].seslendirme);
  assert.ok(!("nerede" in is));
  // Uzuv kahramanın kendi tarifindeyse sahneler suçlanmaz, karakter alanı düzelttirilir.
  const kollu = "A small orange tabby cat with two strong arms, green eyes, a torn left ear and a frayed red wool scarf";
  const k = kur({ groq: (g) => (kisaTur(g) ? { karakter: kollu.replace("strong arms", "white front paws"), sahneler: [] } : { ...kedi(false), karakter: kollu }) });
  await k.dokun("/uret kapı");
  assert.match(k.kayit.groq.find(kisaTur).messages[1].content, /- karakter alanı \("arms"\): hayvanda insan uzvu/);
  assert.doesNotMatch(k.kuyruk()[0].kusurlar.join(), /insan uzvu/);
  // Kusuru gidermeyen yanıt paketi değiştirmez, izde sebebi yazar.
  const c = kur({ groq: (g) => (kisaTur(g) ? { sahneler: [{ no: 2, prompt: `Its hand opens the heavy door. ${temiz}` }] } : kedi()) });
  await c.dokun("/uret kapı");
  assert.match(c.kuyruk()[0].kusurlar.join(), /hayvanda insan uzvu/);
  assert.match(c.kuyruk()[0].ai_izi, /düzeltme geçmedi: .*hayvanda insan uzvu/);
});

test("ay ışığı anlatılan açık gecede ayın yeri yazılır; bulutlu, kapalı ya da ayı zaten yazılmış yerde eklenmez", async () => {
  // Kaplumbağa senaryosunun gerçek dünyası (Görüntü thread'inin çizimi, 25 Aralık).
  const KUMSAL = "A vast moonlit sandy beach under a dark navy night sky. The ocean waves lie on the left, the dark dunes stand on the right. The wet sand reflects the shimmering moonlight, creating a silver path. The air is clear and cool";
  const dunyasi = async (dunya) => (await uret((p) => { p.dunya = dunya; })).is;
  const is = await dunyasi(KUMSAL);
  assert.equal(is.dunya, `${KUMSAL}. One full moon hangs high above the ocean waves on the left`);
  for (const x of is.sahne_promptlari) {
    assert.match(x, /One full moon hangs high above the ocean waves on the left\./);
    assert.ok(x.length <= 1600);
  }
  assert.match((await dunyasi("A quiet moonlit wheat field at night with one narrow dirt path, tall golden stalks and a low stone wall, deep blue and silver palette")).dunya, /One full moon hangs high in the sky on the left$/);
  assert.match((await dunyasi("A quiet harbor at night, cold moonlight falls from the right, the wooden pier lies on the left, the stone wall stands on the right, deep blue and silver palette")).dunya, /One full moon hangs high above the stone wall on the right$/);
  // Yer kalmayan uzun tarifte iskelenin ve fenerin yeri durur, ay yazılmaz
  const UZUN = "A wide quiet moonlit fishing harbor at night under a deep navy sky with scattered stars, calm black water, the old wooden pier lies on the left, the tall white lighthouse stands on the right, rows of small painted boats rocking gently, wet cobblestones reflecting cold silver light, weathered brick warehouses in the back, deep blue and silver palette";
  const uzun = (await dunyasi(UZUN)).dunya;
  assert.match(uzun, /pier lies on the left, the tall white lighthouse stands on the right/);
  assert.doesNotMatch(uzun, /One full moon/);
  const hilal = await uret((p) => { p.dunya = KUMSAL; p.sahneler[1].prompt = `A thin crescent moon shines behind it. ${p.sahneler[1].prompt}`; });
  assert.doesNotMatch(hilal.is.dunya, /One full moon/);
  for (const x of [
    KUMSAL.replace("The air is clear and cool", "Heavy storm clouds cover the sky"),
    KUMSAL.replace("The air is clear and cool", "A big pale moon rises over the dunes"),
    "A coral reef under the moonlit surface at night. The old wreck lies on the left, the tall kelp stands on the right. Deep blue and silver palette, drifting sand",
    "Interior of an old stone mill at night with a low beamed ceiling, one round moss-covered stone door on the right, pale moonlight through a small window",
    "A wide sandy beach at midday under a clear pale blue sky. The ocean waves lie on the left, the dark dunes stand on the right. Bright white sand and dry grass",
  ]) assert.doesNotMatch((await dunyasi(x)).dunya, /One full moon/, x);
});

test("ayazda kızaran yüz kırağı diye yazılmaz; buzlu cam ve kırağılı sakal olduğu gibi kalır", async () => {
  const { is } = await uret((p) => {
    p.karakter = "A man in his late 20s with a slim build, tanned skin with frost-nipped cheeks, short dark hair, a frost-covered beard, a neon orange parka and black boots";
    p.sahneler = p.sahneler.map((x) => ({ ...x, prompt: x.prompt.replaceAll("It walks", "He walks") }));
    p.sahneler[0].prompt = `He presses his frostbitten fingers against the frosted window. ${p.sahneler[0].prompt}`;
  });
  assert.match(is.karakter, /tanned skin with flushed cheeks/);
  assert.match(is.karakter, /frost-covered beard/);
  assert.match(is.sahne_promptlari[0], /his flushed fingers against the frosted window/);
});

test("'soaked to the chest' göğsü açık çizdiriyordu: karede yalnız 'soaked' kalır", async () => {
  const { is } = await uret((p) => {
    p.karakter = "A man in his 60s with a grey beard, a yellow raincoat and heavy brown boots";
    p.sahneler = [1, 2, 3].map((i) => ({ ...p.sahneler[i - 1], prompt: p.sahneler[i - 1].prompt.replaceAll("It walks", "He walks") }));
    p.sahneler[1].prompt = `He pulls the rope hand over hand, soaked to the chest, boots braced on the deck. ${p.sahneler[1].prompt}`;
  });
  assert.match(is.sahne_promptlari[1], /hand over hand, soaked, boots braced/);
  assert.doesNotMatch(is.sahne_promptlari.join(" "), /to the chest/);
});

test("merdivende geçen ilk sahne kendi yerini taşır; dünyada olmayan yapı hiçbir yerde anlatılmıyorsa kusurdur", async () => {
  // Yerel korku senaryosunun gerçek alanları; gerçek görüntü modeli kulübenin odasına merdiven çizmedi (Görüntü thread'i, 25 Aralık).
  const DUNYA = "Interior of a small wooden lighthouse cottage, rough timber walls, stone floor, a heavy oak door on the left, a stone fireplace on the right, warm lamp light";
  const calistir = (yer, cumle = "He runs up the steep wooden stairs, soaked, legs driving toward the upper level.", dunya = DUNYA) => uret((p) => {
    p.karakter = "A man in his 60s with a grey beard, a yellow raincoat and heavy brown boots";
    p.dunya = dunya;
    p.sahneler = [1, 2, 3].map((i) => ({ ...p.sahneler[i - 1], prompt: p.sahneler[i - 1].prompt.replaceAll("It walks", "He walks") }));
    p.sahneler[0].yer = yer;
    p.sahneler[0].prompt = `${cumle} ${p.sahneler[0].prompt}`;
  });
  const a = await calistir("Inside the steep wooden stairs of the lighthouse");
  assert.match(a.is.sahne_promptlari[0], /\. Inside a narrow stairwell with steep wooden stairs of the lighthouse[^.]*\. He runs up/);
  assert.doesNotMatch(a.is.sahne_promptlari[0], /lighthouse cottage/);
  for (const i of [1, 2]) assert.match(a.is.sahne_promptlari[i], /Interior of a small wooden lighthouse cottage/);
  assert.doesNotMatch(a.son, /yapıda geçiyor/);
  // Yer yazılmamışsa kusurdur; dünya merdiveni anlatıyorsa ya da yapı olayın yeri değilse değildir. İlgisiz yer ilk sahnede yine okunmaz.
  assert.match((await calistir("")).son, /yapıda geçiyor/);
  assert.doesNotMatch((await calistir("", undefined, `${DUNYA}, steep wooden stairs in the corner`)).son, /yapıda geçiyor/);
  assert.doesNotMatch((await calistir("", "He dives from the rooftop edge, reaching for the panel on the rooftop structure.")).son, /yapıda geçiyor/);
  for (const [cumle, dunya] of [
    ["He walks along the corridor.", "A hospital ward with long white corridors, pale green walls, a row of steel beds, cold light"],
    ["He runs up the stairs.", "A stone stairway winding up a grassy cliff above a grey sea, wooden railing, soft morning light"],
    ["He crawls through the tunnel toward the light.", "A dark underground mine passage with timber beams, rusty rails, wet rock walls, lantern light"],
    ["He leaps onto the roof of the moving train.", "A long steam train crossing a snowy valley, dark pines, grey sky, cold morning light"],
    ["He feels sweat run down the bridge of his nose.", DUNYA],
  ]) assert.doesNotMatch((await calistir("", cumle, dunya)).son, /yapıda geçiyor/, cumle);
  const salon = await calistir("Inside the wide marble staircase of the opera house", "He runs down the wide marble staircase.");
  assert.match(salon.is.sahne_promptlari[0], /\. Inside the wide marble staircase of the opera house/);
  assert.match((await calistir("Inside the small round lantern room", "He pushes the heavy oak door shut.")).is.sahne_promptlari[0], /lighthouse cottage/);
});

test("başka bir yerin içinde açılan film o yerde başlar: ilk sahnenin eşyaları yalnız yazılan yerdeyse yer okunur", async () => {
  // Altı yeni senaryonun denemesi (26 Aralık): fidanı seradaki tepsiden alan kadın Mars ovasının ortasında çizildi.
  const OVA = "A flat rust-red Martian plain with low dark rocks and wind ripples in the dust, the white dome greenhouse lies on the left, the squat metal capsule stands on the right, late afternoon under a butterscotch sky";
  const SERA = "Inside the dome greenhouse, curved white ribs, empty planting trays and hanging teal lamps";
  const calistir = (yer, cumle, otekiler = "") => uret((p) => {
    p.karakter = "A woman in her 30s with short copper-red hair, a fitted white pressure suit, thick grey gloves and heavy black boots";
    p.dunya = OVA;
    p.sahneler = [1, 2, 3].map((i) => ({ ...p.sahneler[i - 1], yer: i > 1 ? otekiler : yer, prompt: p.sahneler[i - 1].prompt.replaceAll("It walks", "She walks") }));
    p.sahneler[0].prompt = `${cumle} ${p.sahneler[0].prompt}`;
  });
  const TEPSI = "She lifts the glass jar out of the last planting tray, both gloves wrapped around it.";
  const a = await calistir(SERA, TEPSI);
  assert.match(a.is.sahne_promptlari[0], /\. Inside the dome greenhouse, curved white ribs[^.]*\. She lifts/);
  assert.doesNotMatch(a.is.sahne_promptlari[0], /Martian plain/);
  for (const i of [1, 2]) assert.match(a.is.sahne_promptlari[i], /Martian plain/);
  // Sahne dışarıdaki şeyleri anıyorsa, "Elsewhere" yazıldıysa ya da ana mekânda en az iki sahne kalmıyorsa film ana mekânda açılır.
  for (const [yer, cumle, otekiler] of [
    [SERA, "She runs over the low rocks toward the capsule through streaming dust, an empty planting tray in her hands."],
    [SERA.replace("Inside", "Elsewhere, in"), TEPSI],
    [SERA, TEPSI, "Inside the padded capsule cabin with one round window"],
    [SERA, "She pulls the door shut behind her."],
  ]) assert.match((await calistir(yer, cumle, otekiler)).is.sahne_promptlari[0], /Martian plain/, cumle);
});

test("ilk sahnedeki yer kusuru dunya'dan giderilir: o sahnenin yer alanı okunmaz", async () => {
  const p = paket(3);
  p.sahneler[0].prompt = `It climbs a ladder under the low ceiling. ${p.sahneler[0].prompt}`;
  const b = kur({ groq: (g) => (kisaTur(g) ? { sahneler: [], dunya: "Interior of an old stone mill with a low beamed ceiling, one round moss-covered stone door on the right, warm amber light" } : p) });
  await b.dokun("/uret kapı");
  const istek = b.kayit.groq.find(kisaTur).messages[1].content;
  assert.match(istek, /- 1\. sahne \("ceiling"\): sahne iç mekânda/);
  assert.match(istek, /1\. sahne her zaman dunya'nın anlattığı yerde geçer/);
  assert.match(istek, /değiştirdiysen "karakter", "dunya"/);
  assert.doesNotMatch(b.kuyruk()[0].kusurlar.join(), /iç mekânda/);
});

test("editör görüntüyü düzeltirken sözü bozarsa görüntüsü alınır, sözler eskisi gibi kalır", async () => {
  const bozuk = kedi(false);
  bozuk.sahneler.forEach((x) => { x.seslendirme = "Kısa söz."; });
  const b = kur({ groq: (g) => (g.messages[0].content.includes("devamlılık") ? bozuk : kedi()) });
  await b.dokun("/uret kapı");
  const [is] = b.kuyruk();
  assert.doesNotMatch(is.kusurlar.join(), /insan uzvu/);
  assert.deepEqual(is.seslendirmeler, kedi().sahneler.slice(0, 3).map((x) => x.seslendirme));
});

test("hazırlıkta dolan hakkın sebebi izde görünür, hesap numarası görünmez; beklemekle geçmeyecek istek beklenmez", async () => {
  const red = (neden, bekle) => new Response(JSON.stringify({ error: { message: `Rate limit reached for model \`x\` in organization \`org_gizli\` on ${neden}. Please try again`, code: "rate_limit_exceeded" } }), { status: 429, headers: { "retry-after": bekle } });
  const b = hazirKur();
  const asil = globalThis.fetch;
  // Bekleme süresi 60 sn: beklenseydi test o kadar sürerdi.
  const yanitlar = [red("output tokens per minute (OTPM): Limit 1000, Requested 1433", "60"), red("tokens per day (TPD): Limit 200000, Used 199000, Requested 7900", "900")];
  globalThis.fetch = async (url, init) => (String(url).includes("groq.com") && yanitlar.length ? yanitlar.shift() : asil(url, init));
  const once = Date.now();
  await zaman(b);
  assert.ok(Date.now() - once < 20000);
  assert.match(havuz(b).son, /hata 429 \(OTPM\): Limit 1000, Requested 1433; .*hata 429 \(TPD\): Limit 200000, Used 199000, Requested 7900/);
  assert.doesNotMatch(havuz(b).son, /org_/);
});

test("hazırlıkta beklenen hak bir daha dolu çıkarsa bir kez daha beklenir, üçüncüde sıradaki modele geçilir", async () => {
  const dene = async (kac) => {
    const b = hazirKur();
    const asil = globalThis.fetch;
    const cizen = [];
    globalThis.fetch = async (url, init) => {
      const g = String(url).includes("groq.com") && JSON.parse(init.body);
      if (!g || !g.messages[1].content.includes("görsel stil")) return asil(url, init);
      cizen.push(g.model.split("/").at(-1));
      return cizen.length <= kac ? new Response("{}", { status: 429, headers: { "retry-after": "0.01" } }) : asil(url, init);
    };
    await zaman(b);
    assert.equal(havuz(b).liste.length, 1);
    return cizen;
  };
  const [guclu, yedek] = ["gpt-oss-120b", "qwen3.8-27b"];
  assert.deepEqual(await dene(2), [guclu, guclu, guclu]);
  assert.deepEqual(await dene(3), [guclu, guclu, guclu, yedek]);
});

test("dışarıda geçen \"corridor of trees\" ve \"toward the attic hatch\" iç mekân sayılmaz; tarif zamire inerken cümle bozulmaz", async () => {
  const K = "a tall gaunt man in his late forties with pale blue eyes, short grey hair, a heavy navy blue raincoat and brown leather boots";
  const yaz = async (cumle) => {
    const { is } = await uret((p) => { p.karakter = "A" + K.slice(1); p.sahneler[1].prompt = `He runs hard along the path. ${cumle} ${p.sahneler[1].prompt}`; });
    return is;
  };
  const ic = /iç mekânda/;
  assert.doesNotMatch((await yaz("The corridor of trees closes above him.")).kusurlar.join(), ic);
  assert.doesNotMatch((await yaz("He climbs toward the attic hatch.")).kusurlar.join(), ic);
  assert.doesNotMatch((await yaz("He makes room for the boat.")).kusurlar.join(), ic);
  for (const c of ["The low ceiling drips above him.", "He reaches toward the ceiling with both hands.", "The corridor of the hospital stretches ahead."]) assert.match((await yaz(c)).kusurlar.join(), ic, c);
  for (const [cumle, sonuc] of [
    [`Suddenly ${K} slips on the moss.`, /Suddenly he slips on the moss/], [`Behind the crates ${K} crouches low.`, /Behind the crates he crouches low/],
    [`The dog and ${K} run together.`, /The dog and he run together/], [`The heavy rope drags ${K} towards the gate.`, /drags him towards the gate/],
    [`The wind hits ${K}, and the gate slams shut.`, /hits him, and the gate slams shut/], [`Behind ${K} stands a grey wall.`, /Behind him stands a grey wall/],
    [`The bear drags ${K} upstairs.`, /drags him upstairs/], [`The wind pushes ${K} indoors.`, /pushes him indoors/],
  ]) assert.match((await yaz(cumle)).sahne_promptlari[1], sonuc);
});

test("kullanıcının kendi yazdığı konu da hatırlanır", async () => {
  const b = kur({ groq: () => paket(3) });
  await b.dokun("/uret kapıdan geçen ışık");
  assert.deepEqual(JSON.parse(b.store.get("konu_gecmisi")), ["kapıdan geçen ışık"]);
});

test("hayvan kahramanda el ve kol olumsuz kalıpta bile prompta girmez; insan kahramana dokunulmaz", async () => {
  const yaz = async (tarif, ek) => {
    const p = paket(3);
    p.karakter = tarif;
    p.sahneler[1].prompt += ek;
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0].prompt;
  };
  const kus = await yaz(
    "A small brown owl with amber eyes, two feathered wings folded against its body, no human hands, no arms or fingers, on two taloned feet",
    " It grips the mirror with its talons without any hands or arms, and the clock hands spin backwards."
  );
  assert.match(kus, /against its body, on two taloned feet/);
  assert.match(kus, /with its talons, and the clock hands spin backwards/);
  assert.doesNotMatch(kus, /human hands|arms|fingers|any hands/);
  const insan = await yaz("A tall fisherman with a grey beard, rough hands, a yellow raincoat, no gloves and black rubber boots", " He waves without hands on the rail.");
  assert.match(insan, /rough hands/);
  assert.match(insan, /without hands on the rail/);
});

test("Rastgele'de biçim kullanıcının seçimidir: AI ne derse desin Short dikey, video yatay yazılır", async () => {
  for (const [secim, digeri, oran] of [["short", "video", "vertical 9:16"], ["video", "short", "widescreen 16:9"]]) {
    const b = kur({ groq: (g) => (kararIstegi(g) ? { adaylar: [aday("Uçmayı bilmeyen penguen rakip martıyı kızakla geçip kupayı düşürür", 9, { bicim: digeri })] } : paket(6)) });
    await b.dokun(`/uret_yayin ${secim}`);
    await b.dokun("/uret_rastgele");
    assert.equal(b.kuyruk()[0].yayin_turu, secim);
    assert.ok(b.kayit.groq.some((g) => g.messages[1].content.includes(oran)));
    const yedek = kur({ kv: { wiz_yayin: secim }, groq: (g) => (kararIstegi(g) ? undefined : paket(3)) });
    await yedek.dokun("/uret_rastgele");
    assert.equal(yedek.kuyruk()[0].yayin_turu, secim);
  }
});

test("Short /shorts/ adresiyle, yatay video youtu.be adresiyle paylaşılır", async () => {
  for (const [tur, ad, adres] of [["short", "📱 Short", "https://www.youtube.com/shorts/abcdefghijk"], ["video", "🖥 Video", "https://youtu.be/abcdefghijk"]]) {
    const b = kur({ kv: { uret_kuyruk: JSON.stringify([{ id: "a", konu: "K", yayin_turu: tur }]) } });
    await b.api("/kuyruk_api/done", { id: "a", message: `✅ HAZIR\n${ad} • 15 sn`, yayin: { videoId: "abcdefghijk", yorum: "", baslik: "B" } });
    assert.equal(dugmeler(b.son())[0].url, adres);
    await b.dokun("/yayinla abcdefghijk");
    assert.ok(b.son().text.includes(adres));
  }
});

test("konusuz istek konu sayılmaz, büyük İ ile yazılan kısa söz tanınır", async () => {
  for (const soz of ["Video yap", "bölüm yap", "video yap hemen", "Üret bir video", "fikir ver", "senaryo yaz", "fikir ver abi", "hikâye anlat kanka"]) {
    const b = kur({ groq: () => paket(3) });
    await b.yaz(soz);
    assert.ok(!b.kuyruk().some((k) => k.konu.toLocaleLowerCase("tr").includes(soz.toLocaleLowerCase("tr"))), soz); // konuyu bot seçebilir, sözün kendisi konu olmaz
    assert.ok(!b.kayit.groq.some((g) => /Konu: "|60 saniyelik/.test(JSON.stringify(g.messages.at(-1)))), soz);
  }
  const b = kur({ groq: () => paket(3) });
  await b.yaz("🎬Üret kızıl ejderha");
  assert.equal(JSON.parse(b.store.get("uret_kuyruk"))[0].konu, "kızıl ejderha");
  await b.yaz("İstatistik");
  assert.match(b.kayit.tg.at(-1).text, /İSTATİSTİK/);
});

test("iki işaretle yazılmış Türkçe harf (Mac, PDF) tek harfe döner: komut tanınır, konu ve metin temiz gider", async () => {
  const b = kur({ groq: () => paket(3) });
  await b.yaz("Üret küçük kuş".normalize("NFD"));
  assert.equal(b.kuyruk()[0].konu, "küçük kuş");
  await b.yaz("kuyruğu temizle".normalize("NFD"));
  assert.ok(dugmeler(b.son()).some((d) => d.callback_data === "/uret_temizle evet"));
});

test("AI'nin uzun tiresi, görünmez işareti ve ayrık harfi kuyruğa düz yazı olarak girer", async () => {
  const yaz = async (f) => {
    const p = paket(3);
    p.karakter = "A 22-year-old rosy-cheeked woman in her mid-twenties with grey-green eyes. She wears a deep-blue coat.";
    const cevir = (o) => (typeof o === "string" ? f(o) : Array.isArray(o) ? o.map(cevir) : o && typeof o === "object" ? Object.fromEntries(Object.entries(o).map(([k, v]) => [k, cevir(v)])) : o);
    const b = kur({ groq: () => cevir(p) });
    await b.dokun("/uret kapı");
    const { karakter, sahne_promptlari, seslendirme, baslik, kusurlar } = b.kuyruk()[0];
    return { karakter, sahne_promptlari, seslendirme, baslik, kusurlar };
  };
  const duz = await yaz((x) => x);
  const tire = (yeni) => (x) => x.replace(/(?<=\w)-(?=\w)/g, yeni);
  for (const f of [tire("\u2011"), tire("\u2012"), tire("\u2013"), tire("\u2212"), tire("\u00ad-"), (x) => x.replace(/ (?=[a-z])/g, " \u200b"), (x) => x.normalize("NFD")])
    assert.deepEqual(await yaz(f), duz);
});

test("İngilizce sahnedeki Türkçe ad senaryoyu düşürmez: düz harfle yazılır; Türkçe yazılmış sahne kuyruğa girmez", async () => {
  const uret = async (degis) => {
    const p = paket(3);
    p.karakter = "Ayşe, an elderly woman with silver hair and brown eyes. She wears a long green cardigan and black shoes.";
    degis(p);
    const b = kur({ groq: () => p });
    await b.dokun("/uret kapı");
    return b.kuyruk()[0];
  };
  const is = await uret((p) => {
    p.dunya = "A narrow cobbled street near Kız Kulesi at dusk, wet stones, one iron lamp and a stall that sells şiş kebab";
    p.ikinci = { ad: "Çağrı", tarif: "a tall young man with short black hair, a thin beard, a grey wool coat and brown boots" };
    p.sahneler[1].prompt = "Ayşe pulls Çağrı out of the way with both hands as the cart rolls past. Medium-wide shot.";
  });
  assert.match(is.karakter, /^Ayse, an elderly woman/);
  assert.match(is.sahne_promptlari[1], /near Kiz Kulesi at dusk.*sis kebab.*Second character: the man, a tall young man.*Ayse pulls the man/); // yan kişi özel adıyla değil tarifindeki adla anılır
  assert.ok(!/[ğşıİĞŞ]/.test(is.sahne_promptlari.join()));
  assert.equal(await uret((p) => { p.sahneler[1].prompt = "Yaşlı kadın ıslak taşların üstünde koşar ve kapıyı iki eliyle açar. Orta plan."; }), undefined);
});

test("uzun başlık ve editörün boş bıraktığı alan senaryoyu düşürmez", async () => {
  const uzun = "Ormanda ışık saçan kapının ardında bekleyen küçük robotun hiç bitmeyen gecesi ve kimsenin bilmediği sırrı";
  const b = kur({ groq: () => ({ ...paket(3), baslik: uzun }) });
  await b.dokun("/uret kapı");
  const { baslik, kusurlar } = b.kuyruk()[0];
  assert.ok(baslik.length <= 95 && baslik.endsWith("…") && uzun.startsWith(baslik.slice(0, -1)) && uzun[baslik.length - 1] === " ", baslik);
  assert.ok(kusurlar.some((k) => /kesilen başlık/.test(k)));
  const iki = kur({ groq: () => ({ ...paket(3), baslik: `Kapının ardında kim bekliyor? ${uzun}` }) });
  await iki.dokun("/uret kapı");
  assert.equal(iki.kuyruk()[0].baslik, "Kapının ardında kim bekliyor?");
  // Editör turu sahneleri düzeltip açıklamayı boş bırakırsa düzeltmesi atılmaz, ilk paketin metni kalır.
  const c = kur({ groq: (g) => (editor(g) ? { ...paket(3), aciklama: "", baslik: "", ilk_yorum: "", dunya: `${paket(3).dunya}, one brass bell` } : paket(3)) });
  await c.dokun("/uret kapı");
  const is = c.kuyruk()[0];
  assert.match(is.dunya, /one brass bell/);
  assert.deepEqual([is.baslik, is.ilk_yorum], [paket(3).baslik, paket(3).ilk_yorum]);
  assert.ok(is.aciklama.length > 40);
  const sarili = kur({ groq: () => ({ video: paket(3) }) });
  await sarili.dokun("/uret kapı");
  assert.equal(sarili.kuyruk().length, 1);
  // Etiketleri çıkınca boşalan açıklama hikâye turunda geri çevrilir, sıradaki model dener.
  let sira = 0;
  const d = kur({ groq: () => (sira++ ? paket(3) : { ...paket(3), aciklama: "Kapı. #orman #robot #gizem #kapı #gece #ışık" }) });
  await d.dokun("/uret kapı");
  assert.equal(d.kuyruk().length, 1);
});

test("hepsini kapatınca yarıda kalan iş üretiliyor görünmez; kapanmadıysa kayıt durur", async () => {
  for (const stopHata of [false, true]) {
    const b = kur({ stopHata, pods: [{ id: "p1", name: "mert-engine", desiredStatus: "RUNNING" }], kv: { uretim_durum: JSON.stringify({ id: "a", ts: Date.now() }) } });
    await b.dokun("/hepsinikapat");
    assert.equal(b.store.has("uretim_durum"), stopHata);
  }
});

test("yarım kesilmiş emoji poda gitmez: pod metni UTF-8'e çeviremez, yayın düşerdi", async () => {
  const is = { id: "film1", konu: "a😀", aciklama: `Film ${"😀".slice(0, 1)}`, etiketler: ["b"], alt: [{ baslik: `${"😀".slice(1)} son` }] };
  const [gelen] = (await kur({ kv: { uret_kuyruk: JSON.stringify([is]) } }).api("/kuyruk_api")).queue;
  assert.equal(gelen.aciklama, "Film ");
  assert.equal(gelen.alt[0].baslik, " son");
  assert.equal(gelen.konu, "a😀");
});

test("sesli yanıt da istemin cevabıdır; uzun metin emojinin ortasından kesilmez", async () => {
  const b = kur({ groq: () => paket(6) });
  const asil = globalThis.fetch;
  let duyulan = "";
  globalThis.fetch = async (url, init) => {
    if (String(url).endsWith("/getFile")) return new Response(JSON.stringify({ ok: true, result: { file_path: "voice/a.oga" } }));
    if (String(url).includes("/file/bot")) return new Response("ses");
    if (String(url).includes("audio/transcriptions")) return new Response(JSON.stringify({ text: duyulan }));
    return asil(url, init);
  };
  await b.dokun("/uret_konu");
  const istem = b.son();
  assert.ok(istem);
  duyulan = "Podu kapatan küçük robot";
  await b.gonder({ message: { voice: { file_id: "v1" }, from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: istem.text } } });
  assert.equal(b.kuyruk().length, 1);
  assert.match(b.kuyruk()[0].konu, /küçük robot/);

  duyulan = "a".repeat(3986) + "😀😀";
  await b.gonder({ message: { voice: { file_id: "v2" }, from: { id: 42 }, chat: { id: 42 } } });
  const uzun = b.kayit.tg.find((m) => m.text?.startsWith("🎙 Anladım") && m.text.length > 3000);
  assert.ok(uzun.text.isWellFormed());
});

test("senaryo yazılırken durdurulan Oto-Fabrika o işi kuyruğa eklemez", async () => {
  let b;
  const yaz = (durdur) => kur({ pods: [acikPod], kv: { otofabrika_mode: "on", otofabrika_kalan: "3" }, groq: () => { if (durdur) b.store.set("otofabrika_mode", "off"); return paket(3); } });
  b = yaz(false);
  await b.api("/kuyruk_api");
  assert.equal(b.kuyruk().length, 1);
  b = yaz(true);
  await b.api("/kuyruk_api");
  assert.equal(b.kuyruk().length, 0);
});

test("her hikâyeye uyan açılış ve başlık kusur sayılır, düzeltmeye kendi eksiğiyle gider; son söz \"Aslında\" ile başlamaz", async () => {
  const paketle = async (ilk, son, baslik, yanit, acilis_adaylari) => {
    const p = { ...paket(3), acilis_adaylari };
    p.sahneler[0].seslendirme = ilk;
    p.sahneler[2].seslendirme = son;
    p.baslik = baslik;
    const b = kur({ groq: (g) => (/"seslendirmeler": tam/.test(g.messages[1].content) ? yanit : p) });
    await b.dokun("/uret kapı");
    return { is: b.kuyruk()[0], istek: b.kayit.groq.map((g) => g.messages[1].content).find((x) => /"seslendirmeler": tam/.test(x)) || "" };
  };
  const BASLIK = "Robot ormandaki kapıyı neden sırtında taşıyor?";
  const son = "Kapıyı açan, robotun kendi elindeki sönük fenerdi.";
  for (const ilk of ["Köyün kaderi bu karanlık mağarada, tek bir kılıçtaydı!", "Hayatının en zorlu sınavı bu gece ormanda başlıyor!", "Balıkçı kadın bu kırık kâse için her şeyi riske attı!", "Her şey bu çürük kapının ardında saklıydı, kimse bilmiyordu!", "Robot, kardeşini kurtarmak için her şeyi göze aldı!"]) {
    const { istek } = await paketle(ilk, son, BASLIK, null);
    assert.match(istek, /1\. Görüntü[\s\S]*?BEYLİK: her hikâyeye uyar[\s\S]*?2\. Görüntü/, ilk);
  }
  for (const ilk of ["Köprü çökerken herkes kaçıyordu, yalnız robot geri koştu!", "Her şeyi tek bir kibrit başlattı, robot onu sakladı!", "İlk sınavını kazanan öğrenci bütün defterlerini yaktı!", "Her şeyini satan balıkçı bir tek küreğini sakladı!", "Hayatında ilk kez denize giren çoban sürüsünü suya sürdü!"]) {
    const { istek } = await paketle(ilk, son, BASLIK, null);
    assert.doesNotMatch(istek, /BEYLİK/, ilk);
  }
  for (const baslik of ["Ormandaki gizemli kapının ardındaki robot", "Küçük robotun ormandaki büyük mücadelesi", "Paslı kapının ardındaki inanılmaz olay", "Paslı kapıya eski çekiçle hayat vermek"]) assert.match((await paketle("Robot kapıyı sırtladı ve ateşe doğru koşmaya başladı!", son, baslik, null)).istek, /beylik başlık/, baslik);
  assert.doesNotMatch((await paketle("Robot kapıyı sırtladı ve ateşe doğru koşmaya başladı!", son, "Büyük savaş gemisini tek başına durduran robot", null)).istek, /beylik başlık/);
  assert.doesNotMatch((await paketle("Robot kapıyı sırtladı ve ateşe doğru koşmaya başladı!", son, "Robotun ormanda paylaştığı son sıcak ekmek", null)).istek, /beylik başlık/);
  const sozler = async (x) => (await paketle("Robot kapıyı sırtladı ve ateşe doğru koşmaya başladı!", x, BASLIK, null)).is.seslendirmeler.at(-1);
  assert.equal(await sozler("Aslında ışığı saçan, robotun kendi elindeki sönük fenerdi."), "Işığı saçan, robotun kendi elindeki sönük fenerdi.");
  // Atılınca çok kısalacak söz olduğu gibi kalır.
  assert.equal(await sozler("Aslında o kapı, robotun eviydi."), "Aslında o kapı, robotun eviydi.");
  assert.equal(await sozler("Meğer ışığı saçan, robotun kendi elindeki sönük fenermiş."), "Meğer ışığı saçan, robotun kendi elindeki sönük fenermiş.");
  // Beylik ilk söz, kusursuz ilk adayla değişir; sağlam ilk söze ve bozuk aday listesine dokunulmaz.
  const ilkSoz = async (ilk, adaylar) => (await paketle(ilk, son, BASLIK, null, adaylar)).is.seslendirmeler[0];
  const beylik = "Hayatının en zorlu sınavı bu gece ormanda başlıyor!";
  const saglam = "Robot kapıyı sırtladı ve ateşe doğru koşmaya başladı!";
  const iyi = "Bu ormanda tek başınaydı ama kapı ona cevap veriyordu!";
  assert.equal(await ilkSoz(beylik, ["Köyün kaderi bu eski kapının ardında gizliydi!", "Kısa kaldı!", iyi]), iyi);
  assert.equal(await ilkSoz(saglam, [iyi]), saglam);
  for (const bozuk of [undefined, "metin", [null, {}, 5], []]) assert.equal(await ilkSoz(beylik, bozuk), beylik);
});

// Canlıdaki gibi iki Durable Object bağlı bot.
function nesneli(secenek) {
  const b = kur(secenek);
  b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
  b.env.ORTAK = nesneTaklit(OrtakDeger, b.env);
  b.kuyrukta = async () => (await b.api("/kuyruk_api")).queue;
  return b;
}

test("düğmeyle istenen senaryoyu yazar nesnesi yazar: webhook beklemez, ikinci dokunuş ikinci iş açmaz, metin son okumadan geçer", async () => {
  const b = nesneli({ kv: { "wiz:k1": JSON.stringify({ tarz: "Anime", fikir: "Işık saçan kapı" }) }, groq: () => paket(3) });
  await b.dokun("/uret_sec k1");
  await b.dokun("/uret_sec k1");
  assert.equal(b.kayit.groq.length, 0);
  assert.equal(b.env.YAZAR.bekleyen(), 1);
  await b.env.YAZAR.calistir();
  const kuyruk = await b.kuyrukta();
  assert.equal(kuyruk.length, 1);
  assert.ok(b.kayit.tg.some((m) => /Özenle yazılıyor/.test(m.text)));
  assert.match(b.son().text, /KUYRUĞA EKLENDİ/);
  assert.equal(b.kayit.groq.filter((g) => g.messages[1].content.includes('"okuma"')).length > 0, true);
  // Biten yazar yeni işe açıktır.
  await b.dokun("/uret_sec k1");
  assert.equal(b.env.YAZAR.bekleyen(), 1);
});

test("yazarken bot güncellenirse senaryo bir kez baştan yazılır, yine kesilirse Mert'e söylenir", async () => {
  const b = nesneli({ groq: () => paket(3) });
  await b.dokun("/uret kayıp yıldız");
  const [ad] = b.env.YAZAR.adlar();
  const is = b.env.YAZAR.depo(ad).get("is");
  b.env.YAZAR.depo(ad).set("is", { ...is, deneme: 1 });
  await b.env.YAZAR.calistir();
  assert.equal((await b.kuyrukta()).length, 1);
  await b.dokun("/uret kayıp yıldız");
  b.env.YAZAR.depo(ad).set("is", { ...is, deneme: 2 });
  await b.env.YAZAR.calistir();
  assert.equal((await b.kuyrukta()).length, 1);
  assert.match(b.son().text, /iki kez yeniden başladı/);
  assert.equal(dugmeler(b.son())[0].callback_data, "/uret kayıp yıldız");
  assert.equal(b.env.YAZAR.depo(ad).size, 0);
});

test("düz yazıyla istenen rastgele de yazara gider; yarıda kalmış eski kayıt düğmeyi kilitlemez", async () => {
  const b = nesneli({ kv: { "wiz:k1": JSON.stringify({ tarz: "Anime", fikir: "Işık saçan kapı" }) }, groq: () => paket(3) });
  await b.yaz("rastgele video yap");
  assert.deepEqual([b.kayit.groq.length, b.env.YAZAR.bekleyen()], [0, 1]);
  await b.env.YAZAR.calistir();
  assert.equal((await b.kuyrukta()).length, 1);
  const { idFromName, depo } = b.env.YAZAR;
  await b.dokun("/uret_sec k1");
  const kayit = depo(idFromName("7:/uret_sec k1"));
  kayit.set("is", { ...kayit.get("is"), ts: Date.now() - 21 * 60000 });
  await b.dokun("/uret_sec k1");
  assert.ok(Date.now() - kayit.get("is").ts < 5000);
});

test("yazar nesnesine ulaşılamazsa senaryo eskisi gibi hemen yazılır", async () => {
  const b = nesneli({ groq: () => paket(3) });
  b.env.YAZAR.get = () => ({ fetch: async () => { throw new Error("overloaded"); } });
  await b.dokun("/uret kayıp yıldız");
  assert.equal((await b.kuyrukta()).length, 1);
});

test("KV başka bölgede eski kalsa da kuyruk doğru okunur; ortak kayda ulaşılamazsa KV'deki kopya kullanılır", async () => {
  const is = (id) => ({ id, konu: id, baslik: id, sahne_promptlari: ["a"], seslendirmeler: ["b"] });
  const b = nesneli({ kv: { uret_kuyruk: JSON.stringify([is("a1"), is("b2")]) } });
  assert.deepEqual((await b.kuyrukta()).map((x) => x.id), ["a1", "b2"]); // nesneye daha yazılmadı: KV'den
  const eski = b.store.get("uret_kuyruk");
  await b.dokun("/uret_sil a1");
  assert.deepEqual(JSON.parse(b.store.get("uret_kuyruk")).map((x) => x.id), ["b2"]);
  b.store.set("uret_kuyruk", eski);
  assert.deepEqual((await b.kuyrukta()).map((x) => x.id), ["b2"]);
  b.env.ORTAK.get = () => ({ fetch: async () => { throw new Error("overloaded"); } });
  assert.deepEqual((await b.kuyrukta()).map((x) => x.id), ["a1", "b2"]);
});

test("bağlı hesaplar ve yenilenen izinler ortak kayıttadır; üstüne yazılacak kayda ulaşılamazsa eski kopya verilmez", async () => {
  const b = nesneli();
  const kv = dayanikliKv(b.env).CHAT_MEMORY;
  for (const ad of ["sosyal_hesap", "anahtarlar", "yt_izin"]) {
    await kv.put(ad, '{"n":2}');
    b.store.set(ad, '{"n":1}');
    assert.deepEqual(await kv.get(ad, { type: "json", kesin: true }), { n: 2 }, ad);
  }
  b.env.ORTAK.get = () => ({ fetch: async () => { throw new Error("overloaded"); } });
  assert.deepEqual(await kv.get("sosyal_hesap", { type: "json" }), { n: 1 }, "ekran kopyayla da açılır");
  await assert.rejects(kv.get("sosyal_hesap", { type: "json", kesin: true }), /overloaded/);
});

test("botun kendi yazdığı özelliğin kaydı da ortaktır: zamanlayıcı bir dakika önce eklenen satırı ezmez", async () => {
  const b = nesneli();
  const kv = dayanikliKv(b.env).CHAT_MEMORY;
  await kv.put("ozellik_hatirlatici", "yeni");
  b.store.set("ozellik_hatirlatici", "eski");
  assert.equal(await kv.get("ozellik_hatirlatici"), "yeni");
});

test("Oto-Fabrika'nın ilk senaryosu pod açılmadan, sonrakiler pod üretirken yazılır; pod hiçbirini beklemez", async () => {
  const pods = [];
  const b = nesneli({ pods, groq: () => paket(3) });
  await b.dokun("/otofabrika ac 2");
  assert.deepEqual([b.acti(), b.kayit.groq.length, b.env.YAZAR.bekleyen()], [false, 0, 1]);
  assert.match(b.son().text, /senaryo yazılıyor, hazır olunca pod açılacak \(2 video\)/);
  assert.ok(!dugmeler(b.son()).some((d) => d.text.startsWith("▶️ Podu Aç")));
  await b.env.YAZAR.calistir();
  assert.equal(b.acti(), true);
  assert.match(b.son().text, /Pod: 🟢 Yeni A40 pod açıldı/);
  assert.ok(b.kayit.groq.some((g) => g.messages[1].content.includes('"okuma"'))); // metin son okumadan geçti
  assert.equal(b.kuyruk().length, 0); // pod isteyene kadar kuyruğa girmez
  pods.push(acikPod);
  let yazilan = b.kayit.groq.length;
  const [ilk] = await b.kuyrukta();
  assert.deepEqual([ilk.sahne_promptlari.length, b.kayit.groq.length], [3, yazilan]);

  await b.api("/kuyruk_api/done", { ilerleme: { is_id: ilk.id, baslik: "B", asama: "1/7" } });
  await b.api("/kuyruk_api/done", { ilerleme: { is_id: ilk.id, baslik: "B", asama: "2/7" } });
  assert.equal(b.env.YAZAR.bekleyen(), 1);
  await b.env.YAZAR.calistir();
  await b.api("/kuyruk_api/done", { ilerleme: { is_id: ilk.id, baslik: "B", asama: "3/7" } });
  assert.equal(b.env.YAZAR.bekleyen(), 0); // sıradaki hazır
  yazilan = b.kayit.groq.length;
  await b.api("/kuyruk_api/done", { id: ilk.id, sessiz: true });
  const [sonraki] = await b.kuyrukta();
  assert.ok(sonraki.id !== ilk.id && b.kayit.groq.length === yazilan);
  assert.match(b.son().text, /istediğin adet tamamlandı/);
  await b.api("/kuyruk_api/done", { ilerleme: { is_id: sonraki.id, baslik: "B", asama: "1/7" } });
  assert.equal(b.env.YAZAR.bekleyen(), 0);
  assert.equal(b.kayit.runpod.filter((g) => g.islem === "ac").length, 1);
});

test("Oto-Fabrika: yazılırken durdurulursa pod açılmaz, yazılan senaryo bir sonraki başlatmada kullanılır", async () => {
  const b = nesneli({ groq: () => paket(3) });
  await b.dokun("/otofabrika ac 1");
  const { YAZAR } = b.env;
  const durdur = b.env.CHAT_MEMORY.put;
  b.env.CHAT_MEMORY.put = async (k, v) => { await durdur(k, v); if (k === "otofabrika_hazir") await b.dokun("/otofabrika kapat"); };
  await YAZAR.calistir();
  b.env.CHAT_MEMORY.put = durdur;
  assert.equal(b.acti(), false);
  assert.match(b.son().text, /⚪ kapalı/);
  assert.equal((await b.kuyrukta()).length, 0);
  const yazilan = b.kayit.groq.length;
  await b.dokun("/otofabrika ac 1");
  assert.deepEqual([b.acti(), YAZAR.bekleyen(), b.kayit.groq.length], [true, 0, yazilan]);
  assert.equal((await b.kuyrukta()).length, 1);
  assert.equal(b.kayit.groq.length, yazilan);
  // Süre değişince saklanan 15 saniyelik senaryo verilmez.
  const c = nesneli({ kv: { otofabrika_hazir: b.store.get("otofabrika_hazir") || "null", otofabrika_mode: "on", otofabrika_kalan: "1" }, groq: () => paket(4) });
  c.store.set("otofabrika_hazir", JSON.stringify({ ts: Date.now(), imza: "başka", fikir: "x", tarz: "anime", paket: {} }));
  c.store.set("wiz_sure", "20");
  assert.equal((await c.kuyrukta())[0].sahne_promptlari.length, 4);
});

test("Oto-Fabrika: düz açılışla hazırlanan senaryo, Sonu Başta seçilince sonu başta üretilir", async () => {
  for (const [acilis, olur] of [["ac", true], ["kapat", false]]) {
    const b = nesneli({ groq: () => paket(3) });
    await b.dokun("/otofabrika ac 1");
    const durdur = b.env.CHAT_MEMORY.put;
    b.env.CHAT_MEMORY.put = async (k, v) => { await durdur(k, v); if (k === "otofabrika_hazir") await b.dokun("/otofabrika kapat"); };
    await b.env.YAZAR.calistir();
    b.env.CHAT_MEMORY.put = durdur;
    b.store.set("wiz_acilis", acilis);
    await b.dokun("/otofabrika ac 1");
    const [is] = await b.kuyrukta();
    assert.equal(Boolean(is.sonu_basta), olur);
  }
});

test("Oto-Fabrika: takımla başlayan üretim takımın süresi, kalitesi ve tarzıyla yapılır; ayarlar değişmez", async () => {
  const takimlar = JSON.stringify([{ id: "korku01", ad: "Gece Korku", a: { sure: "20", res: "1080p60" }, tarz: "korku" }]);
  const b = nesneli({ kv: { takimlar, otofabrika_takim: "korku01", otofabrika_mode: "on", otofabrika_kalan: "1" }, groq: () => paket(4) });
  const [is] = await b.kuyrukta();
  assert.deepEqual([is.sahne_promptlari.length, is.cozunurluk, is.tarz], [4, "1080p60", "korku"]);
  assert.equal(b.store.get("wiz_sure"), undefined);
});

test("Oto-Fabrika: yapay zekâ susarsa ya da bakiye azsa pod açılmaz", async () => {
  const b = nesneli({ groq: () => undefined });
  await b.dokun("/otofabrika ac 3");
  await b.env.YAZAR.calistir();
  assert.equal(b.acti(), false);
  assert.match(b.son().text, /pod kapalı, 3 video bekliyor[\s\S]*Pod: ⚠️ açılmadı[\s\S]*senaryo yazılamadı/);
  assert.equal(dugmeler(b.son())[0].callback_data, "/otofabrika ac 3");
  const az = nesneli({ bakiye: 1, groq: () => paket(3) });
  await az.dokun("/otofabrika ac 3");
  await az.env.YAZAR.calistir();
  assert.deepEqual([az.acti(), az.kayit.groq.length], [false, 0]);
  assert.ok(az.kayit.tg.some((m) => /Oto-Fabrika durdu: bakiye/.test(m.text)));
  assert.match(az.son().text, /⚪ kapalı/);
});

test("Oto-Fabrika: senaryo yazılırken pod işsiz kalırsa aceleyle ikincisi yazılmaz; başlat düğmesi süren yazımı pod açacak hâle getirir", async () => {
  const pods = [acikPod];
  const b = nesneli({ pods, kv: { otofabrika_mode: "on", otofabrika_kalan: "2" }, groq: () => paket(3) });
  await b.api("/kuyruk_api/done", { ilerleme: { is_id: "x", baslik: "B", asama: "1/7" } });
  assert.deepEqual([(await b.kuyrukta()).length, b.kayit.groq.length], [0, 0]);
  await b.api("/kuyruk_api/done", { kapaniyor: true, message: "Pod kapatılıyor" });
  assert.match(b.son().text, /senaryo daha bitmedi/);
  const [tus] = dugmeler(b.son());
  pods.length = 0;
  await b.dokun(tus.callback_data);
  await b.api("/kuyruk_api/done", { kapaniyor: true, message: "Pod kapatılıyor" });
  assert.match(b.son().text, /hazır olunca pod yeniden açılacak/);
  assert.equal(b.son().reply_markup, undefined);
  await b.env.YAZAR.calistir();
  assert.equal(b.acti(), true);
  assert.equal((await b.kuyrukta()).length, 1);
});

test("Oto-Fabrika: kapanmakta olan pod senaryoyu almazsa yenisi açılır; RunPod'a ulaşılamazsa ekran bunu söyler", async () => {
  const pods = [{ ...acikPod }];
  const b = nesneli({ pods, groq: () => paket(3) });
  await b.dokun("/otofabrika ac 1");
  const gercek = globalThis.setTimeout;
  globalThis.setTimeout = (is, ms, ...x) => {
    if (ms === 60000) pods.length = 0; // pod bu sırada listeden düştü
    return gercek(is, ms === 60000 ? 0 : ms, ...x);
  };
  try { await b.env.YAZAR.calistir(); } finally { globalThis.setTimeout = gercek; }
  assert.equal(b.kayit.runpod.filter((g) => g.islem === "ac").length, 1);
  assert.match(b.son().text, /Yeni A40 pod açıldı/);
  const c = nesneli({ runpodHata: { pods: [500, "down"] }, groq: () => paket(3) });
  await c.dokun("/otofabrika ac 1");
  await c.env.YAZAR.calistir();
  assert.equal(c.acti(), false);
  assert.match(c.son().text, /Pod: ⚠️ açılamadı: RunPod yanıt vermedi/);
  // Mert'in başlattığı seri üretim, senaryo yazıldıktan sonra da boş A40'ı bekler.
  const d = nesneli({ runpodHata: { ac: [400, "There are no longer any instances available"] }, groq: () => paket(3) });
  await d.dokun("/otofabrika ac 1");
  await d.env.YAZAR.calistir();
  assert.match(d.son().text, /1 video bekliyor[\s\S]*Pod: ⏳ Şu an boş A40 yok/);
});

test("tarif sığmayınca giysi değil beden sözü düşer, iki kişilik dövüşte vuran görünür (170. deneme)", async () => {
  const { is } = await uret((p) => {
    p.karakter = "A man in his late 50s, tall and lean with weathered skin, salt-and-pepper stubble, grey eyes, wearing a charcoal grey linen shirt, dark navy cotton trousers and worn brown leather boots; his single distinctive color is a deep ochre scarf wrapped loosely around his neck";
    p.ikinci = { ad: "the young boxer", tarif: "A man in his early 20s, athletic build, short buzzed dark hair, intense gaze, wearing a white sleeveless cotton tank top and black athletic shorts." };
    p.sahneler[1] = { ...p.sahneler[1], olay: "Genç boksör sert bir yumruk savururken antrenör yana kaçar.", prompt: "The trainer ducks sharply to the left from right to left toward the training ring. His eyes stay on the young boxer. Dust hangs in the pale light." };
  }, "iki adam dövüşüyor");
  assert.match(is.karakter, /leather boots, a deep ochre scarf wrapped loosely around his neck/);
  assert.match(is.sahne_promptlari[1], /Second character: the young boxer, [^.]*short buzzed dark hair, wearing a white sleeveless cotton tank top and black athletic shorts/);
  assert.match(is.sahne_promptlari[1], /ducks sharply to the left toward the training ring\. The young boxer throws one straight punch/);
});
test("Oto-Fabrika yazarı iki kez kesilirse yalnız pod bekleyen Mert'e söylenir", async () => {
  for (const [ac, soyler] of [[true, true], [undefined, false]]) {
    const b = nesneli({ kv: { otofabrika_mode: "on", otofabrika_kalan: "2" }, groq: () => paket(3) });
    b.env.YAZAR.depo("fabrika").set("is", { update: { fabrika: { ac, chatId: 42, messageId: 7 } }, deneme: 2, ts: Date.now() });
    await b.env.YAZAR.get("fabrika").fetch("https://yazar/"); // nesne kurulsun
    await new SenaryoYazari({ storage: { ...depoTaklit(b.env.YAZAR.depo("fabrika")) } }, b.env).alarm();
    assert.equal(b.kayit.tg.some((m) => /iki kez yeniden başladı/.test(m.text)), soyler);
    assert.deepEqual([b.acti(), b.env.YAZAR.depo("fabrika").size], [false, 0]);
  }
});
const depoTaklit = (d) => ({ get: async (k) => d.get(k), put: async (k, v) => void d.set(k, v), delete: async (k) => d.delete(k), setAlarm: async () => {} });

test("her kapak \"... DOKUNMA!\" olmaz: örnek konuya göre değişir, filmde karşılığı olmayan yasak ve art arda ikinci yasak yeniden istenir (1 Ocak)", async () => {
  const kapakIstegi = (g) => g.messages[1].content.includes("bu videonun kapak resmine"), ornekler = new Set();
  const calistir = async (kapak, cevap, { onceki, olay } = {}) => {
    const p = { ...paket(3), kapak }; if (olay) p.sahneler[1].olay = olay;
    const b = kur({ kv: onceki ? { soz_gecmisi: JSON.stringify([{ ilk: "Gemi battı.", son: "Ada göründü.", baslik: "Batan gemi nereye gidiyordu?", kapak: onceki }]) } : {}, groq: (g) => (kapakIstegi(g) ? cevap : p) });
    await b.dokun("/uret kapı");
    b.kayit.groq.forEach((g) => { const m = g.messages[1].content.match(/nesneyle merak \("([^"]+)" gibi\)/); if (m) ornekler.add(m[1]); });
    return [b.kuyruk()[0].kapak, b.kayit.groq.filter(kapakIstegi).length];
  };
  const IYI = { kapak: "KAPI NEDEN PASLI?" };
  assert.deepEqual(await calistir("KAPIYA DOKUNMA!", IYI), ["KAPI NEDEN PASLI?", 1]);
  assert.deepEqual(await calistir("KAPIDAN KAÇ!", IYI), ["KAPI NEDEN PASLI?", 1]);
  assert.equal((await calistir("KAPIYA DOKUNMA!", { kapak: "IŞIĞA DOKUNMA!" }))[0], "KAPIYA DOKUNMA!"); // daha iyisi gelmezse eldeki kalır
  assert.deepEqual(await calistir("KAPIYI AÇMA!", IYI), ["KAPIYI AÇMA!", 0]);
  assert.deepEqual(await calistir("KAPIYI AÇMA!", IYI, { onceki: "BEZİ ÇIKARMA!" }), ["KAPI NEDEN PASLI?", 1]);
  assert.deepEqual(await calistir("KAPIYI AÇMA!", IYI, { onceki: "GEMİ NEREDE?" }), ["KAPIYI AÇMA!", 0]);
  assert.deepEqual(await calistir("KAPIYA DOKUNMA!", IYI, { olay: "Robot kapıya dokununca eli yanar." }), ["KAPIYA DOKUNMA!", 0]);
  assert.deepEqual(await calistir("KAPIDAN KAÇ!", IYI, { olay: "Robot kapıdan kaçar." }), ["KAPIDAN KAÇ!", 0]);
  assert.equal(ornekler.size, 1);
  assert.doesNotMatch([...ornekler][0], /DOKUNMA/);
});
