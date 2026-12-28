// Fikir defteri: yazılan fikir kaybolmamalı, otomatik üretim sırayla almalı, üretilen düşmeli, yazılamayan yolu kapatmamalı.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { fikirlereBol, fikirYazisi, siradakiFikir } from "../video/telegram/fikir.js";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { podAcan, runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker, SenaryoYazari, OrtakDeger } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const SOZLER = ["Küçük robot siste yalnız kalınca adımlarını hızlandırdı!", "Islak yapraklar kaydıkça paslı dizleri biraz zorlandı.", "Arkasındaki patika silinmiş, geri dönüş ihtimali bitmişti."];
const PAKET = {
  baslik: "Ormandaki Kapı Neden Işık Saçıyor?", kapak: "ORMANDAKİ KAPI", hashtagler: ["orman", "robot", "gizem"], nesne: null,
  aciklama: "Sisli bir ormanda yürüyen küçük robot, ışık saçan bir kapı bulur. Sizce kapının ardında ne var?",
  karakter: "A small round brushed-copper robot with one glowing amber eye, a dented left shoulder and a frayed red wool scarf",
  dunya: "A misty pine forest with one round moss-covered stone door taller than a man, warm amber light and deep green shadows",
  kurgu: { amac: "Fener sönmeden kapıya ulaşmalı", engel: "Sis yolu yutuyor", donus: "Kapı kendiliğinden açılır", final: "Işığın kaynağı kendi eski feneridir" },
  ilk_yorum: "Kapıdan sızan ışığı ilk gördüğünüzde ne düşündünüz?",
  sahneler: SOZLER.map((seslendirme, i) => ({ seslendirme, prompt: `Scene ${i + 1}. ` + "It walks slowly through a foggy pine forest while warm lantern light rolls over wet leaves and drifting mist. ".repeat(5) })),
};

function kur({ kv = {}, groq = () => PAKET } = {}) {
  const store = new Map(Object.entries({ karne_gun: new Date(Date.now() + 3 * 3600000).toISOString().slice(0, 10), ...kv })), tg = [], runpod = [], istekler = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  env.YAZAR = nesneTaklit(SenaryoYazari, env);
  env.ORTAK = nesneTaklit(OrtakDeger, env);
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) tg.push(JSON.parse(init.body || "{}"));
    else if (url.includes("runpod.io")) return runpodTaklit(url, init, runpod, { pods: [], bakiye: 10, hata: {}, gql: () => ({ data: {} }) });
    else if (url.includes("groq.com")) {
      const g = JSON.parse(init.body).messages.map((m) => m.content).join("\n");
      istekler.push(g);
      return Response.json({ choices: [{ message: { content: JSON.stringify(groq(g) ?? "yok") } }] });
    }
    return Response.json({ ok: true, result: { message_id: 9 } });
  };
  const yolla = async (govde) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const son = () => tg.filter((m) => m.text).at(-1);
  const mesaj = (text, ek) => yolla({ update_id: Math.random(), message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, ...ek } });
  const b = {
    store, env, son, istekler, yaz: mesaj, yazar: () => env.YAZAR.calistir(),
    dokun: (data, message_id = 7) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id, chat: { id: 42 } } } }),
    yanitla: async (text) => { await mesaj(text, { reply_to_message: { text: son().text } }); await b.yazar(); },
    tuslar: () => son().reply_markup.inline_keyboard.flat(),
    tus: (ad) => b.tuslar().find((t) => t.text.includes(ad))?.callback_data,
    fikirler: () => JSON.parse(store.get("fikirler") || "[]"),
    metinler: () => b.fikirler().map((f) => f.metin),
    kuyruk: async () => (await (await worker.fetch(new Request("https://w/kuyruk_api", { headers: { "x-mert-key": "K" } }), env, {})).json()).queue,
    acti: () => runpod.some(podAcan),
  };
  return b;
}
const kvGet = async (env, k, v = null, tur) => (await env.CHAT_MEMORY.get(k, tur)) ?? v;
const siradaki = (b) => siradakiFikir(b.env, kvGet);
const defter = (...m) => JSON.stringify(m.map((metin, i) => ({ id: `abcdef${i}`, metin, ts: 1, grup: `g${i}` })));

test("mesaj fikirlere bölünür: satır, madde, paragraf; yarım satır öncekine eklenir", () => {
  assert.deepEqual(fikirlereBol("Karda kalan postacı\nUzayda çay demleyen astronot"), ["Karda kalan postacı", "Uzayda çay demleyen astronot"]);
  assert.deepEqual(fikirlereBol("1. Karda kalan postacı\nköye ilaç yetiştirir\n2) Balıkçı ve ahtapot"), ["Karda kalan postacı köye ilaç yetiştirir", "Balıkçı ve ahtapot"]);
  assert.deepEqual(fikirlereBol("Postacı karda kalır.\nAtı kaçar.\n\nBalıkçı ahtapotla dost olur."), ["Postacı karda kalır. Atı kaçar.", "Balıkçı ahtapotla dost olur."]);
  assert.deepEqual(fikirlereBol("Postacı karda kalır,\nAtı kaçar\nsonra onu bulur"), ["Postacı karda kalır, Atı kaçar sonra onu bulur"]);
  assert.deepEqual(fikirlereBol(" \n-\n42\n"), []);
});

test("düz yazıdaki fikir ayrılır, başka mesaja dokunulmaz", () => {
  for (const [yazi, fikir] of [
    ["fikir: karda kalan postacı", "karda kalan postacı"], ["YENİ FİKİR: Işıklı kapı", "Işıklı kapı"], ["Fikrim şu: İhtiyar balıkçı", "İhtiyar balıkçı"],
    ["Şunu fikirlere ekle: karda kalan postacı", "karda kalan postacı"], ["fikir defterine yaz karda kalan postacı", "karda kalan postacı"], ["Karda kalan postacı, bunu fikirlerime ekle.", "Karda kalan postacı"],
    ["karda kalan postacı deftere yaz", "karda kalan postacı"], ["fikir:\nBir\nİki", "Bir\nİki"],
    ["bunu deftere yaz", null], ["Bu fikri de fikir defterine ekle.", null], ["deftere yaz", null], ["fikir:", null], ["Onu fikirlere ekle", null], ["Bunu arayan adam deftere yaz", "Bunu arayan adam"],
    ["bana bir fikir ver", ""], ["fikir ver", ""], ["bir fikrim var, şunu üret", ""], ["fikir yaz bana", ""], ["bu fikir nasıl sence", ""], ["postacı defterine not yazar ve kaybeder", ""], ["/uret fikir: x", ""], ["kuyruk", ""],
  ]) assert.equal(fikirYazisi(yazi), fikir, yazi);
});

test("fikir eklenir, listelenir, öne alınır, silinip geri alınır; aynısı iki kez girmez", async () => {
  const b = kur();
  await b.dokun("/fikir");
  assert.match(b.son().text, /Defter boş/);
  await b.dokun("/fikir yaz");
  assert.ok(b.son().reply_markup.force_reply);
  await b.yanitla("Karda kalan postacı köye ilaç yetiştirir\nBalıkçı <ahtapotla> dost olur");
  assert.match(b.son().text, /✅ 2 fikir eklendi[^]*<b>2\.<\/b> Balıkçı &lt;ahtapotla&gt;/);
  await b.yaz("fikir: Uzayda çay demleyen astronot");
  await b.yaz("Fikir: uzayda çay demleyen astronot!");
  assert.match(b.son().text, /zaten defterinde/);
  assert.equal(b.istekler.length, 0, "yapay zekâya sorulmaz");
  assert.equal(b.fikirler().length, 3);
  const [, , ucuncu] = b.fikirler();
  await b.dokun(`/fikir ac ${ucuncu.id}`);
  assert.match(b.son().text, /3\. FİKİR[^]*Uzayda çay/);
  await b.dokun(b.tus("En Öne Al"));
  assert.match(b.metinler()[0], /^Uzayda/);
  await b.dokun(`/fikir sil ${b.fikirler()[1].id}`);
  assert.deepEqual(b.metinler().map((x) => x.split(" ")[0]), ["Uzayda", "Balıkçı"]);
  await b.dokun(b.tus("Geri Al"));
  assert.deepEqual(b.metinler().map((x) => x.split(" ")[0]), ["Uzayda", "Karda", "Balıkçı"]);
  await b.dokun(`/fikir ac yokyok1`);
  assert.match(b.son().text, /artık defterde değil/);
  await b.yaz("fikirlerim");
  assert.match(b.son().text, /3 fikir/);
});

test("satır satır yazılan tek hikâye bir düğmeyle birleşir", async () => {
  const b = kur({ kv: { fikirler: defter("Eski fikir burada") } });
  await b.yaz("fikir: Postacı karda kalır.\nAtı kaçar.\nKöye yürüyerek varır.");
  assert.equal(b.fikirler().length, 4);
  await b.dokun(b.tus("Tek Fikir"));
  assert.deepEqual(b.metinler(), ["Eski fikir burada", "Postacı karda kalır. Atı kaçar. Köye yürüyerek varır."]);
});

test("defter dolunca sığmayan söylenir, uzun defter sayfalanır, düğmeler Telegram sınırına sığar", async () => {
  const b = kur({ kv: { fikirler: defter(...Array.from({ length: 49 }, (_, i) => `Numara ${i} olan fikir`)) } });
  await b.yaz("fikir: Yeni birinci\nYeni ikinci");
  assert.match(b.son().text, /✅ 50\. sıraya eklendi\. 1 tanesi sığmadı/);
  assert.equal(b.fikirler().length, 50);
  assert.match(b.son().text, /<b>50\.<\/b> Yeni birinci/);
  await b.dokun(b.tus("Önceki"));
  assert.match(b.son().text, /<b>31\.<\/b>/);
  assert.ok(b.tuslar().every((t) => Buffer.byteLength(t.callback_data) <= 64));
  await b.yaz("fikir: bir tane daha");
  assert.match(b.son().text, /Defter dolu/);
});

test("Oto-Fabrika konuyu sırayla defterden alır; üretime verilen düşer, kalan durur", async () => {
  const b = kur({ kv: { fikirler: defter("Işık saçan kapıyı bulan robot", "Karda kalan postacı") } });
  await b.dokun("/otofabrika");
  assert.match(b.son().text, /Sıradaki konu defterinden: <i>Işık saçan kapıyı bulan robot/);
  await b.dokun("/otofabrika ac 1");
  await b.yazar();
  assert.equal(b.acti(), true);
  assert.equal(b.fikirler().length, 2, "senaryo üretime verilmeden fikir düşmez");
  const [is] = await b.kuyruk();
  assert.equal(is.konu, "Işık saçan kapıyı bulan robot");
  assert.deepEqual(b.metinler(), ["Karda kalan postacı"]);
  assert.ok(!b.istekler.some((g) => g.includes('"adaylar"')), "bot ayrıca konu aramaz");
});

test("senaryosu yazılmış fikir silinirse o senaryo üretilmez, sıradaki fikir yazılır", async () => {
  const b = kur({ kv: { fikirler: defter("Işık saçan kapıyı bulan robot", "Karda kalan postacı") } });
  await b.dokun("/otofabrika ac 1");
  await b.yazar();
  await b.dokun("/fikir sil abcdef0");
  assert.equal((await b.kuyruk())[0].konu, "Karda kalan postacı");
  assert.deepEqual(b.metinler(), []);
});

test("üç kez yazılamayan fikir atlanır ve ekranda söylenir; öne alınca yeniden denenir", async () => {
  const b = kur({ kv: { fikirler: defter("Bozuk fikir bu", "Karda kalan postacı"), otofabrika_mode: "on", otofabrika_kalan: "1" }, groq: (g) => (g.includes("Bozuk fikir") ? null : PAKET) });
  assert.equal((await b.kuyruk()).length, 0);
  assert.equal(await siradaki(b), "Karda kalan postacı", "yazılamayan fikir yolu kapatmaz");
  await b.dokun("/fikir ac abcdef0");
  assert.match(b.son().text, /⏳ Senaryosu yazılamadı/);
  const asil = Date.now;
  try {
    const saatte = (s) => { Date.now = () => asil() + s * 3600000; b.store.delete("otofabrika_bekle"); };
    saatte(0.9);
    assert.equal(await siradaki(b), "Karda kalan postacı");
    for (const [saat, olmadi] of [[1.1, 2], [7.2, 3]]) {
      saatte(saat);
      assert.equal((await b.kuyruk()).length, 0);
      assert.equal(b.fikirler()[0].olmadi, olmadi);
      assert.equal(await siradaki(b), "Karda kalan postacı");
    }
    saatte(100);
    assert.equal(await siradaki(b), "Karda kalan postacı", "üçüncüden sonra kendiliğinden denenmez");
  } finally {
    Date.now = asil;
  }
  b.store.delete("otofabrika_bekle");
  assert.equal((await b.kuyruk())[0].konu, "Karda kalan postacı");
  await b.dokun("/fikir");
  assert.match(b.son().text, /⚠️ Bozuk fikir/);
  await b.dokun("/fikir ac abcdef0");
  await b.dokun(b.tus("En Öne Al"));
  assert.equal("olmadi" in b.fikirler()[0] || "bekle" in b.fikirler()[0], false);
});

test("yapay zekâ susunca defter tükenmez: her fikir bir kez denenir, sonra bekler", async () => {
  const b = kur({ kv: { fikirler: defter("Bir fikir burada", "İki fikir burada", "Üç fikir burada"), otofabrika_mode: "on", otofabrika_kalan: "1" }, groq: () => null });
  for (let i = 0; i < 8; i++) {
    b.store.delete("otofabrika_bekle");
    await b.kuyruk();
  }
  assert.deepEqual(b.fikirler().map((f) => f.olmadi), [1, 1, 1]);
});

test("aynı fikrin iki ayrı mesajdaki düğmesi tek senaryo yazdırır", async () => {
  const b = kur({ kv: { fikirler: defter("Karda kalan postacı") } });
  await b.dokun("/fikir uret abcdef0", 7);
  await b.dokun("/fikir uret abcdef0", 9);
  assert.match(b.son().text, /zaten yazılıyor/);
  await b.yazar();
  assert.equal((await b.kuyruk()).length, 1);
});

test("\"bunu deftere yaz\" yanıtlanan mesajı alır, tek başına yazılınca deftere bir şey girmez", async () => {
  const b = kur();
  await b.yaz("bunu deftere yaz");
  assert.match(b.son().text, /Hangi fikri yazacağımı göremedim/);
  await b.yaz("bunu fikirlere ekle", { reply_to_message: { text: "✅ Kuyruğa eklendi", from: { is_bot: true } } });
  await b.yazar();
  assert.deepEqual(b.metinler(), []);
  await b.yaz("bunu fikirlere ekle", { reply_to_message: { text: "Karda kalan postacı köye ilaç yetiştirir", from: { id: 42 } } });
  await b.yazar();
  assert.deepEqual(b.metinler(), ["Karda kalan postacı köye ilaç yetiştirir"]);
});

test("defter otomatik üretime kapatılınca konuyu bot bulur, fikir yerinde kalır", async () => {
  const b = kur({ kv: { fikirler: defter("Karda kalan postacı") }, groq: (g) => (g.includes('"adaylar"') ? { adaylar: [{ fikir: "Paslı saat kulesinin bekçisi bir gece bütün şehrin zamanını durduruyor", tarz: "tarih" }] } : PAKET) });
  await b.dokun("/fikir oto kapat");
  assert.match(b.son().text, /⚪ Defter duruyor/);
  b.store.set("otofabrika_mode", "on");
  b.store.set("otofabrika_kalan", "1");
  assert.match((await b.kuyruk())[0].konu, /^Paslı saat kulesinin/);
  assert.deepEqual(b.metinler(), ["Karda kalan postacı"]);
  await b.dokun("/fikir oto ac");
  assert.equal(b.store.has("fikir_kapali"), false);
});

test("Senaryosunu Yaz fikri kuyruğa koyar, pod açmaz; yazılamazsa fikir durur", async () => {
  let sustu = true;
  const b = kur({ kv: { fikirler: defter("Işık saçan kapıyı bulan robot") }, groq: () => (sustu ? null : PAKET) });
  await b.dokun("/fikir uret abcdef0");
  await b.yazar();
  assert.match(b.son().text, /kuyruğa EKLENMEDİ/);
  assert.equal(b.fikirler().length, 1);
  sustu = false;
  await b.dokun(b.tus("Tekrar Dene"));
  await b.yazar();
  assert.match(b.son().text, /KUYRUĞA EKLENDİ/);
  assert.equal((await b.kuyruk())[0].konu, "Işık saçan kapıyı bulan robot");
  assert.deepEqual([b.fikirler(), b.acti()], [[], false]);
});
