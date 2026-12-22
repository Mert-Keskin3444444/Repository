// Telegram Worker uçtan uca testleri: gerçek fetch() girişi, sahte Telegram/RunPod/Groq/YouTube.
import assert from "node:assert/strict";
import { test } from "node:test";

const worker = (await import(process.env.WORKER_JS || "../video/telegram/cloudflare_worker.js")).default;
const ID = "42";

const sahne = (i) => ({
  seslendirme: `Bu ${i}. sahnenin anlatıcı cümlesi burada biter.`,
  prompt: `Scene ${i}: a small robot walks through a foggy forest, slow dolly shot, warm light`,
});
const paket = (n) => ({
  baslik: "Ormandaki Kapı Neden Işık Saçıyor?",
  aciklama: "Sisli bir ormanda yürüyen küçük robot, ışık saçan bir kapı bulur. Sizce kapının ardında ne var? #orman",
  hashtagler: ["#orman", "robot", "gizem"],
  ilk_yorum: "Kapıdan sızan ışığı ilk gördüğünüzde ne düşündünüz?",
  sahneler: Array.from({ length: n }, (_, i) => sahne(i + 1)),
});

function kur({ pods = [], kv = {}, groq, bakiye = 10, stopHata = false, tgEdit } = {}) {
  const store = new Map(Object.entries(kv));
  const kayit = { tg: [], gql: [], groq: [], yt: [] };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: ID, RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    const j = (x) => new Response(JSON.stringify(x));
    if (url.includes("api.telegram.org")) {
      const metod = url.split("/").pop();
      kayit.tg.push({ metod, ...govde });
      if (metod === "editMessageText" && tgEdit) return j(tgEdit);
      return j({ ok: true, result: { message_id: 900 } });
    }
    if (url.includes("runpod.io")) {
      kayit.gql.push(govde);
      const q = govde.query;
      if (q.includes("podFindAndDeploy")) return j({ data: { podFindAndDeployOnDemand: { id: "yeni1", name: "mert-engine-a40-auto", desiredStatus: "RUNNING" } } });
      if (q.includes("podStop")) return j(stopHata ? { errors: [{ message: "pod not found" }] } : { data: { podStop: { id: "x", desiredStatus: "EXITED" } } });
      if (q.includes("podResume")) return j({ errors: [{ message: "no gpu" }] });
      return j({ data: { myself: { clientBalance: bakiye, pods } } });
    }
    if (url.includes("groq.com")) {
      kayit.groq.push(govde);
      const c = groq?.(govde);
      return j({ choices: [{ message: { content: c === undefined ? "bozuk{" : JSON.stringify(c) } }] });
    }
    if (url.includes("oauth2.googleapis")) return j({ access_token: "tok" });
    if (url.includes("googleapis.com/youtube")) {
      kayit.yt.push({ url, metod: init.method || "GET", govde });
      if (url.includes("commentThreads")) return j({ id: "yorum1" });
      if (init.method === "PUT") return j({ id: "vid", status: govde.status, snippet: govde.snippet });
      return j({ items: [{ id: "vid", status: { privacyStatus: "private", embeddable: true, license: "youtube", publicStatsViewable: true }, snippet: { title: "B", description: "D", categoryId: "24", tags: ["x", "y"] } }] });
    }
    throw new Error("beklenmeyen istek: " + url);
  };
  const gonder = async (update) => {
    let is;
    await worker.fetch(new Request("https://w/", { method: "POST", body: JSON.stringify(update) }), env, { waitUntil: (p) => (is = p) });
    await is;
  };
  return {
    env, store, kayit,
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yaz: (text) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 } } }),
    api: async (yol, body) => (await worker.fetch(new Request("https://w" + yol, { method: body ? "POST" : "GET", headers: { "x-mert-key": "K" }, body: body && JSON.stringify(body) }), env, {})).json(),
    kuyruk: () => JSON.parse(store.get("uret_kuyruk") || "[]"),
    son: () => kayit.tg.filter((m) => m.text).at(-1),
    acti: () => kayit.gql.some((g) => /podFindAndDeploy|podResume/.test(g.query)),
  };
}
const acikPod = { id: "canli9", name: "mert-engine-a40-auto", desiredStatus: "RUNNING" };
const dugmeler = (m) => m.reply_markup.inline_keyboard.flat();

test("Short/Video seçimi pod kapalıyken de sihirbazın ilk ekranında görünür", async () => {
  const b = kur();
  await b.dokun("/uret_sihirbaz");
  const veri = dugmeler(b.son()).map((d) => d.callback_data);
  assert.ok(veri.includes("/uret_yayin short") && veri.includes("/uret_yayin video"));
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
    const istek = b.kayit.groq.at(-1).messages[1].content;
    assert.ok(istek.includes(bicim) && !istek.includes(bicim === "16:9" ? "9:16" : "16:9"));
  });
}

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
  assert.equal(b.kayit.gql.find((g) => g.query.includes("podStop")).variables.id, "canli9");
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

test("pod hakkında soru sormak pod açmaz veya kapatmaz", async () => {
  for (const soru of ["pod açık mı", "pod kapalı mı", "pod neden kapandı"]) {
    const b = kur({ pods: [acikPod], groq: () => ({ action: "podlar" }) });
    await b.yaz(soru);
    assert.ok(!b.kayit.gql.some((g) => g.query.includes("mutation")), soru);
  }
  const b = kur({ pods: [acikPod] });
  await b.yaz("podu kapat");
  assert.ok(b.kayit.gql.some((g) => g.query.includes("podStop")));
});

test("Oto-Fabrika yalnız izin verilen adet kadar iş üretir", async () => {
  const b = kur({ pods: [acikPod], groq: (g) => (g.messages[1].content.includes('"fikir"') ? { fikir: "Zamanı durduran saat kulesi", tarz: "Anime" } : paket(3)) });
  await b.dokun("/otofabrika ac 1");
  const [is] = (await b.api("/kuyruk_api")).queue;
  assert.equal(is.konu, "Zamanı durduran saat kulesi");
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
  assert.equal(mesgul.kayit.tg.length, 0);
  const bosta = kur({ pods: [acikPod] });
  await worker.scheduled({}, bosta.env);
  assert.match(bosta.son().text, /ALARM/);
});

test("anahtarsız kuyruk API'si ve yabancı kullanıcı reddedilir", async () => {
  const b = kur();
  assert.equal((await worker.fetch(new Request("https://w/kuyruk_api"), b.env, {})).status, 401);
  await worker.fetch(new Request("https://w/", { method: "POST", body: JSON.stringify({ message: { text: "/hepsinikapat", from: { id: 1 }, chat: { id: 1 } } }) }), b.env, {});
  assert.equal(b.kayit.gql.length, 0);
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
  assert.deepEqual(b.kayit.gql.filter((g) => g.query.includes("podStop")).map((g) => g.variables.id), ["olu"]);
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
