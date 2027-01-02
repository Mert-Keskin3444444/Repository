// 🎬 Sahneyi Değiştir: biten videonun yalnız seçilen sahnesi değişmeli, önce ücretsiz taslağı görünmeli, Mert basmadan sıraya girmemeli.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { ekranKusuru } from "../video/telegram/onarim.js";
import { nesneTaklit } from "./nesne_taklit.mjs";

const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const VID = "abcdefghijk", VID2 = "ABCDEFGHIJK", KOMUT = "/cizmeden a1";
const KARAKTER = "A man in his late sixties, stout build, thick white beard, grey eyes behind round glasses, wearing a worn brown leather apron over a cream linen shirt, dark wool trousers and brown leather boots";
const DUNYA = "A narrow stone harbor in bright daylight under a clear pale blue sky. The calm green sea lies on the left, the red brick boathouse stands on the right. Dry grey stones, thick ropes and stacked wooden crates line the quay";
const EYLEM = [
  "He strides along the quay from right to left toward the sea, boots striking the stones, coat hem swinging. His jaw is set and his eyes stay fixed on the water. Loose ropes shift under his steps. Fine cracks run through the grey stone. Stacked crates stand in the foreground. Side light falls on his cheek. A waist-up tracking shot at eye level moves alongside him.",
  "He hauls a rusty chain out of a crate hand over hand, shoulders heaving, heels digging into the stones. The chain slides over the wood and drops in loops. Splinters lift from the worn plank. The boathouse stands behind him. Side light catches his sleeves. A close-up handheld shot at chest height follows his hands and face.",
  "He kneels and lays the chain on the stones, arms trembling, back bending low. The chain settles between his boots. The sea moves behind him. Side light rims his beard. A waist-up push-in shot at eye level ends on his face.",
];
const kare = (x) => `${KARAKTER}. ${DUNYA}. ${x} Real film frame shot on 35mm, soft natural grain.`;
const SOZLER = ["Yaşlı saatçi yıllar sonra o limana yeniden dönüyordu!", "Sandığın dibinden çıkan bu zincir kime aitti acaba?", "Çünkü o zinciri denize söz verdiği gün saklamıştı."];
const IS = {
  id: "a1", konu: "fener", tarz: "sinematik", baslik: "Fener <1>", karakter: KARAKTER, dunya: DUNYA, sahne_promptlari: EYLEM.map(kare), prompt: EYLEM.map(kare).join(" ||| "), seslendirmeler: SOZLER,
  ara_cekimler: [{ sahne: 1, prompt: kare("Macro insert shot of the rope.") }, { sahne: 2, prompt: kare("Macro insert shot of the chain.") }], sure: 15, sahneler: 3, cozunurluk: "720p60", tts: "oto", yayin_turu: "short",
};
const CAN = "He hauls a small brass bell on a rope out of a crate hand over hand, shoulders heaving, heels digging into the stones. The rope slides over the wood and drops in loops. Splinters lift from the worn plank. The boathouse stands behind him. Side light catches his sleeves. A close-up handheld shot at chest height follows his hands and face.";
const yazar = (prompt) => ({ goruntu_degisir: true, yer_degisir: false, soz_degisir: true, yer: "", prompt, ara: "", seslendirme: "Sandığın dibinden çıkan bu çan kime aitti acaba?", ikinci: null });

function kur({ is = {}, kayit = {}, sakli = { sahne: true }, kv = {}, groq = () => yazar(CAN), cizim = () => {}, asistan = [] } = {}) {
  const tg = [], cizilen = [], istemler = [];
  const store = new Map(Object.entries({
    "is_yedek:a1": { ...IS, ...is }, kurgu_sakli: sakli ? [{ id: "a1", ts: Date.now(), cins: "kadin", ruh: "huzun", ...sakli }] : [], uret_kuyruk: [],
    uretim_gecmis: [{ id: "a1", baslik: IS.baslik, videoId: VID, durum: "yayinda", tur: "short", sure: 15, res: "720p60", dk: 20, usd: 0.2, ts: 1, ...kayit }], ...kv,
  }).map(([k, v]) => [k, JSON.stringify(v)]));
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k), list: async () => ({ keys: [], list_complete: true }) },
    AI: {
      run: async (_, { multipart }) => {
        const f = await new Response(multipart.body, { headers: { "content-type": multipart.contentType } }).formData();
        cizilen.push(f.get("prompt"));
        cizim();
        return { image: Buffer.from("resim").toString("base64") };
      },
    },
  };
  env.YAZAR = nesneTaklit(SenaryoYazari, env);
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) {
      const metod = url.split("/").pop();
      if (init.body instanceof FormData) {
        tg.push({ metod, form: init.body });
        return Response.json({ ok: true, result: { photo: [{ file_id: "f1" }] } });
      }
      const m = { metod, ...JSON.parse(init.body || "{}") };
      tg.push(m);
      if (m.text && m.reply_markup?.inline_keyboard) assert.equal(ekranKusuru(m), "", m.text);
      return Response.json({ ok: true, result: { message_id: 900 } });
    }
    if (url.includes("groq.com")) {
      const { messages } = JSON.parse(init.body);
      if (messages[0].content.startsWith("Sen Mert'in Telegram botundaki")) return Response.json({ choices: [{ message: { tool_calls: [{ id: "c1", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler: asistan }) } }] } }] });
      istemler.push(messages.at(-1).content);
      return Response.json({ choices: [{ message: { content: JSON.stringify(groq()) } }] });
    }
    if (url.includes("oauth2")) return Response.json({ access_token: "tok" });
    if (url.includes("/youtube/v3/videos")) return Response.json({ items: [{ id: VID, status: { privacyStatus: "private" }, statistics: { viewCount: "5" }, snippet: { title: "Fener" } }] });
    assert.ok(!url.includes("runpod.io") || !init.method || init.method === "GET", `pod işlemi: ${url}`);
    return Response.json({ items: [] });
  };
  const gonder = async (u) => {
    const p = [];
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(u) }), env, { waitUntil: (x) => p.push(x) });
    await Promise.all(p);
    await env.YAZAR.calistir();
    return tg.filter((m) => m.text).at(-1);
  };
  return {
    env, store, tg, cizilen, istemler,
    dokun: (data) => gonder({ callback_query: { id: String(Math.random()), data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    soyle: (text) => gonder({ update_id: Math.random(), message: { message_id: 9, text, from: { id: 42 }, chat: { id: 42 } } }),
    yanitla: (text, istem) => gonder({ update_id: Math.random(), message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: istem } } }),
    pod: async (body) => assert.equal((await worker.fetch(new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": "K" }, body: JSON.stringify(body) }), env, {})).status, 200),
    json: (k) => JSON.parse(store.get(k) || "null"),
  };
}
const veri = (m) => m.reply_markup.inline_keyboard.flat().map((d) => d.callback_data).filter(Boolean);

test("düğme yalnız kareleri de saklı videoda çıkar; saklı değilse yalnız baştan üretme önerilir", async () => {
  const b = kur({ sakli: null });
  let d = veri(await b.dokun(`/yt ${VID}`));
  assert.ok(d.includes("/tekrar a1") && !d.some((x) => x.startsWith("/cizmeden")));
  assert.deepEqual(veri(await b.dokun(`${KOMUT} sahne 2`)).filter((x) => x.endsWith(" a1")), ["/tekrar a1", "/kayit a1"]);
  await b.pod({ sakli: [{ id: "a1", ts: Date.now(), sahne: true }], sessiz: true });
  d = veri(await b.dokun(`/yt ${VID}`));
  assert.ok(d.includes(KOMUT) && d.includes(`${KOMUT} sahne`) && !d.includes("/tekrar a1"));
  assert.ok(veri(await b.dokun(KOMUT)).includes(`${KOMUT} sahne`));
  // Kareleri saklanmamış eski kayıt: ses ve altyazı düzelir, sahne değişmez
  const e = kur({ sakli: {} });
  d = veri(await e.dokun(`/yt ${VID}`));
  assert.ok(d.includes(KOMUT) && !d.includes(`${KOMUT} sahne`));
  assert.ok(!veri(await e.dokun(KOMUT)).includes(`${KOMUT} sahne`));
  const m = await e.dokun(`${KOMUT} sahne 2 ayni`);
  assert.match(m.text, /kareleri saklı değil[\s\S]*baştan üretilir/);
  assert.ok(veri(m).includes("/tekrar a1"));
  assert.equal(e.json("cizmeden_taslak"), null);
});

test("sahne seçilir, istek yazılır, taslağı gelir; yalnız Sıraya Koy kuyruğa yazar ve yalnız o sahneyi değiştirir", async () => {
  const b = kur();
  let m = await b.dokun(`${KOMUT} sahne`);
  assert.match(m.text, /<b>2\.<\/b> 5-10\. saniye\nSandığın dibinden/);
  assert.deepEqual(veri(m).slice(0, 3), [1, 2, 3].map((n) => `${KOMUT} sahne ${n}`));
  m = await b.dokun(`${KOMUT} sahne 2`);
  assert.match(m.text, /Yaklaşık 15 dakika sürer, podun açılışıyla birlikte tahmini \$0\.18/);
  await b.dokun(`${KOMUT} sahne 2 yaz`);
  assert.equal(b.tg.at(-1).reply_markup.force_reply, true);
  m = await b.yanitla("zincir yerine çan çıkarsın", b.tg.at(-1).text);
  assert.match(m.text, /hızlı taslaktır[\s\S]*<b>2\. sahne<\/b> baştan çizilir, isteğin: zincir yerine çan çıkarsın[\s\S]*Yaklaşık 15 dakika[\s\S]*gizli yüklenir/);
  assert.equal(b.tg.filter((x) => x.form).length, 1, "taslak yollandı");
  assert.match(b.cizilen.at(-1), /brass bell/);
  assert.match(b.istemler[0], /seslendirme bu sahnede değişmez/);
  assert.deepEqual(b.json("uret_kuyruk"), []);
  // İkinci istek taslağın üstüne yazılır
  await b.dokun(`${KOMUT} sahne 2 yaz`);
  assert.match(b.tg.at(-1).text, /Şimdiki isteğin: zincir yerine çan çıkarsın/);
  await b.yanitla("çan küçük olsun", b.tg.at(-1).text);
  assert.match(b.istemler.at(-1), /brass bell/);

  await b.dokun(`${KOMUT} sirala`);
  const [yeni] = b.json("uret_kuyruk");
  assert.match(yeni.sahne_promptlari[1], /brass bell/);
  assert.deepEqual([yeni.sahne_promptlari[0], yeni.sahne_promptlari[2], yeni.seslendirmeler], [IS.sahne_promptlari[0], IS.sahne_promptlari[2], SOZLER]);
  assert.equal(yeni.prompt, yeni.sahne_promptlari.join(" ||| "));
  assert.deepEqual(yeni.ara_cekimler, [IS.ara_cekimler[0]], "eski sahnenin yakın planı yenisinde kalmaz");
  assert.deepEqual([yeni.hazir_video, yeni.yeniden], ["kurgu:a1", { asil: "a1", eski: VID, ses: false, ton: false, sahne: 2, paylas: false }]);
  assert.equal(b.json("cizmeden_taslak"), null);
  assert.match((await b.dokun(`/is ${yeni.id}`)).text, /Yalnız 2\. sahnesi yeniden çizilecek/);
  // Yüklemesi tekrarlanan düzeltmede sahne yeniden çizilmez, kart da öyle demez
  b.store.set("uret_kuyruk", JSON.stringify([{ ...yeni, hazir_video: "/workspace/outputs/x.mp4" }]));
  assert.match((await b.dokun(`/is ${yeni.id}`)).text, /^(?![\s\S]*yeniden çizilecek)[\s\S]*yalnız YouTube'a yeniden yüklenecek/);
  b.store.set("uret_kuyruk", JSON.stringify([yeni]));
  await b.pod({ id: yeni.id, message: "✅ HAZIR, ONAYINI BEKLİYOR: Fener\n📱 Short • 15 sn • 720p60 • 15 dk sürdü • ~$0.15", yayin: { videoId: VID2, yorum: "", baslik: "Fener" } });
  const haber = b.tg.filter((x) => x.text).at(-1);
  assert.match(haber.text, /Yalnız 2\. sahnesi yeniden çizildi\. Eski video olduğu gibi duruyor/);
  assert.ok(veri(haber).includes(`+/yt_gizle ${VID}`));
});

test("aynı sahne baştan çizilir, sesle birlikte de seçilir; seçim silinir", async () => {
  const b = kur();
  let m = await b.dokun(`${KOMUT} sahne 3 ayni`);
  assert.match(m.text, /<b>3\. sahne<\/b> baştan çizilir, tarifi aynı kalır/);
  assert.equal(b.cizilen.length, 0);
  assert.ok(!veri(await b.dokun(`${KOMUT} sil`)).includes(`${KOMUT} sirala`));
  await b.dokun(`${KOMUT} sahne 3 ayni`);
  await b.dokun(`${KOMUT} ses erkek`);
  await b.dokun(`${KOMUT} sirala`);
  const [yeni] = b.json("uret_kuyruk");
  assert.deepEqual([yeni.sahne_promptlari, yeni.anlatici_cins, yeni.yeniden.sahne, yeni.yeniden.ses], [IS.sahne_promptlari, "erkek", 3, true]);
});

test("konuşan yüzlü ve olmayan sahne seçilmez, nedeni yazılır", async () => {
  const b = kur({ is: { konusanlar: [null, { kim: "Can" }, null] } });
  const m = await b.dokun(`${KOMUT} sahne`);
  assert.deepEqual(veri(m).filter((x) => /sahne \d/.test(x)), [`${KOMUT} sahne 1`, `${KOMUT} sahne 3`]);
  for (const [komut, neden] of [["sahne 2 ayni", /kişi ekranda konuşuyor/], ["sahne 2", /kişi ekranda konuşuyor/], ["sahne 9 yaz", /Bu videoda 3 sahne var/], ["sahne -1 ayni", /Hangisi değişsin/]]) assert.match((await b.dokun(`${KOMUT} ${komut}`)).text, neden, komut);
  await b.yanitla("gece olsun", "🎬 SAHNE DEĞİŞİKLİĞİ • 2 • #a1\nBu sahne");
  assert.equal(b.istemler.length, 0);
  assert.equal(b.json("cizmeden_taslak"), null);
});

test("yapay zekâ susarsa seçim değişmez; çizim hakkı dolsa da istek yazılır", async () => {
  const istem = "🎬 SAHNE DEĞİŞİKLİĞİ • 2 • #a1\nBu sahnenin görüntüsünde ne değişsin?";
  const sus = kur({ groq: () => ({}) });
  assert.match((await sus.yanitla("çan olsun", istem)).text, /⚠️ Yapay zekâ/);
  assert.equal(sus.json("cizmeden_taslak"), null);
  const dolu = kur({ kv: { onizleme_gun: { gun: new Date().toISOString().slice(0, 10), n: 17 } } });
  assert.match((await dolu.yanitla("çan olsun", istem)).text, /çizim hakkı doldu/);
  assert.match(dolu.json("cizmeden_taslak").sahne.prompt, /brass bell/);
  const yok = kur({ cizim: () => { throw new Error("5xx"); } });
  assert.match((await yok.yanitla("çan olsun", istem)).text, /şu an çizemedim/);
});

test("sahnesi değişen video kendi görüntüsünden düzeltilir: ikinci sahnesi de değişir, sesi yeniden okunmaz", async () => {
  const kayit = { id: "b2", videoId: VID2, durum: "onay", yeniden: { asil: "a1", eski: VID, ses: true, ton: false, sahne: 2, paylas: false } };
  const kv = { "is_yedek:b2": { ...IS, id: "b2", anlatici_cins: "erkek" }, kurgu_sakli: [{ id: "b2", ts: Date.now(), cins: "erkek", ruh: "huzun", sahne: true }] };
  const b = kur({ kayit, kv });
  assert.ok(veri(await b.dokun("/cizmeden b2")).includes("/cizmeden b2 sahne"));
  await b.dokun("/cizmeden b2 sahne 1 ayni");
  await b.dokun("/cizmeden b2 sirala");
  const [yeni] = b.json("uret_kuyruk");
  assert.deepEqual([yeni.hazir_video, yeni.yeniden], ["kurgu:b2", { asil: "b2", eski: VID2, ses: false, ton: false, sahne: 1, paylas: false }]);
  // Asılın kaydı dursa da yenisininki yoksa düğme çıkmaz: asıldan yapılan düzeltme değişen sahneyi geri getirirdi
  const c = kur({ kayit, kv: { ...kv, kurgu_sakli: [{ id: "a1", ts: Date.now(), cins: "kadin", ruh: "huzun", sahne: true }] } });
  assert.match((await c.dokun("/cizmeden b2")).text, /saklı değil/);
});

test("sahnesi değişen videoda Mert'in yüklediği müzik kalır; ilk kez yayınlanacaksa öteki dillerin süresi ve ücreti de yazılır", async () => {
  const muzik_kayit = { id: "m1", ad: "Şarkım" };
  const hesap = (id, dil, acik = true) => ({ id, b: "1", org: "o", kanal: `k${id}`, platform: "tiktok", ad: `h${id}`, acik, dil });
  const kv = { sosyal_hesap: { hesaplar: [hesap("1", "en"), hesap("2", "de"), hesap("3", "es", false), hesap("4")] }, muzigim: { secili: "", liste: [] } };
  const b = kur({ is: { muzik_kayit }, kayit: { durum: "onay" }, kv });
  assert.doesNotMatch((await b.dokun(KOMUT)).text, /hâli de/);
  const m = await b.dokun(`${KOMUT} sahne 2 ayni`);
  assert.match(m.text, /🎵 Müzik: 🎼 Şarkım\n/);
  assert.match(m.text, /🗣 İngilizce ve Almanca hâli de yenisinden yapılır, yaklaşık 8 dakika ve \$0\.08 ekler/);
  await b.dokun(`${KOMUT} sirala`);
  const [yeni] = b.json("uret_kuyruk");
  assert.deepEqual([yeni.muzik_kayit, yeni.yeniden], [muzik_kayit, { asil: "a1", eski: VID, ses: false, ton: false, sahne: 2, paylas: true }]);
  // Yayınlanan videonun öteki dilleri çoktan çıktı: ikincisi yapılmaz, bedeli de yazılmaz
  assert.doesNotMatch((await kur({ kv }).dokun(`${KOMUT} sahne 2 ayni`)).text, /hâli de/);
});

test("sahnesi değişen videonun öteki dildeki sürümü asıldan değil onun kendi görüntüsünden yapılır, sahne yeniden çizilmez", async () => {
  const kayit = { id: "b2", videoId: VID2, durum: "yayinda", yeniden: { asil: "a1", eski: VID, ses: false, ton: false, sahne: 2, paylas: false } };
  const hesap = { id: "1", b: "1", org: "o", kanal: "k1", platform: "tiktok", ad: "h1", acik: true, dil: "es" };
  const b = kur({ kayit, kv: { "is_yedek:b2": { ...IS, id: "b2", yeniden: kayit.yeniden }, kurgu_sakli: [{ id: "b2", ts: Date.now(), cins: "erkek", ruh: "huzun", sahne: true }], sosyal_hesap: { hesaplar: [hesap] } } });
  assert.ok(veri(await b.dokun("/cizmeden b2")).includes("/cizmeden b2 dil"));
  await b.dokun("/cizmeden b2 dil es");
  const [yeni] = b.json("uret_kuyruk");
  assert.deepEqual([yeni.hazir_video, yeni.yeniden], ["kurgu:b2", { asil: "b2", eski: VID2, diller: ["es"], kim: "b2", ses: false, ton: false }]);
});

test("sohbette biten videonun tek sahnesi söylenince yalnız onun taslağı gelir, video baştan yazılmaz", async () => {
  const istek = (ek) => ({ is: "yeniden_uret", id: VID, ...ek });
  for (const [soz, asistan, no, ek = {}] of [
    ["son videonun 2. sahnesinde zincir yerine çan çıkarsın", [istek({ metin: "zincir yerine çan", sahne: 2 })], 2],
    ["ikinci sahnede zincir yerine çan olsun, sözleri aynı kalsın", [{ is: "cizmeden_duzelt", id: "a1", metin: "çan olsun" }], 2],
    ["son sahnede çan olsun", [{ is: "senaryo_degistir", id: "a1", metin: "çan olsun" }], 3],
    ["2. sahnede çan çıksın, müziği de biraz kıs, neon altyazı koy", [istek({ metin: "çan çıksın", altyazi: "neon" })], 2, { muzik: "kisik", altyazi: "neon" }],
    ["1. sahnede çan olsun, 2. sahnede yağmur yağsın", [istek({ metin: "çan ve yağmur" })], 1],
  ]) {
    const b = kur({ asistan });
    const m = await b.soyle(soz);
    const { sahne, ...oteki } = b.json("cizmeden_taslak");
    assert.equal(sahne.no, no, soz);
    assert.match(sahne.prompt, /brass bell/, soz);
    assert.deepEqual(oteki, { id: "a1", ...ek }, soz);
    assert.match(m.text, new RegExp(`hızlı taslaktır[\\s\\S]*<b>${no}\\. sahne</b> baştan çizilir`), soz);
    assert.ok(veri(m).includes(`${KOMUT} sirala`), soz);
    assert.equal(b.tg.filter((x) => x.form).length, 1, soz);
    assert.deepEqual(b.json("uret_kuyruk"), [], "sıraya koymak Mert'e kalır");
    assert.equal(b.tg.some((x) => /Bir seferde bir sahne/.test(x.text)), soz.startsWith("1. sahnede"), soz);
  }
  // Yapay zekâ iki sahneyi iki ayrı iş yazdı: ikincisi ilkinin taslağını ezmez
  const iki = kur({ asistan: [istek({ metin: "1. sahnede çan olsun" }), istek({ metin: "2. sahnede yağmur yağsın" })] });
  await iki.soyle("son videonun 1. sahnesinde çan olsun, 2. sahnesinde yağmur yağsın");
  assert.equal(iki.json("cizmeden_taslak").sahne.no, 1);
  assert.ok(iki.tg.some((x) => /yalnız 1\. sahne değişecek[\s\S]*Bir seferde bir sahne/.test(x.text)) && !iki.json("asistan_bekleyen"));
  // Ne değişeceğini söylemedi: o sahnenin ekranı açılır, taslak hakkı harcanmaz
  for (const [soz, ekran] of [["son videonun 2. sahnesini değiştir", /2\. SAHNE/], ["ikinci sahne kötü olmuş, baştan çiz", /2\. SAHNE/], ["1. ve 2. sahneyi değiştir", /Hangisi değişsin/], ["2. sahnenin eli bozuk", /KAYDETTİM[^]*2\. sahneyi baştan çizerim/], ["2. sahnedeki müzik çok yüksek", /BU VİDEONUN MÜZİĞİ/]]) {
    const b = kur({ asistan: [istek({ metin: "sahneyi değiştir" })] });
    assert.match((await b.soyle(soz)).text, ekran, soz);
    assert.deepEqual([b.cizilen.length, b.json("cizmeden_taslak")], [0, null], soz);
  }
  const yok = kur({ asistan: [istek({ metin: "çan olsun" })] });
  assert.match((await yok.soyle("son videonun 5. sahnesinde çan olsun")).text, /videosunda 3 sahne var/);
});

test("sohbette sahnenin sözü, bütün hikâye ya da saklı olmayan video söylenirse eski yol sürer", async () => {
  for (const [soz, ek, kurulum = {}] of [
    ["son videonun 2. sahnesinde anlatıcı merhaba desin", { metin: "anlatıcı merhaba desin" }],
    ["son videoyu 20 saniye yap, 2. sahnede çan olsun", { metin: "2. sahnede çan olsun", sure: 20 }],
    ["son videonun hikâyesi değişsin, her sahnede çan olsun", { metin: "her sahnede çan olsun" }],
    ["son videonun 2. sahnesinde çan olsun", { metin: "çan olsun" }, { sakli: {} }],
    ["son videonun 2. sahnesinde çan olsun", { metin: "çan olsun" }, { is: { konusanlar: [null, "ana", null] } }],
  ]) {
    const b = kur({ asistan: [{ is: "yeniden_uret", id: VID, ...ek }], ...kurulum });
    await b.soyle(soz);
    assert.equal(b.json("cizmeden_taslak"), null, soz);
    assert.ok(b.tg.some((x) => /isteğine göre yeniden yazılıyor/.test(x.text)), soz);
  }
});
