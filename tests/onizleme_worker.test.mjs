// Sahne önizlemesi: gerçek Worker girişi ve yazar nesnesi, sahte Telegram ve sahte resim modeli.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { ortakStil, secilenSahneler } from "../video/telegram/onizleme.js";
import { nesneTaklit } from "./nesne_taklit.mjs";

const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const STIL = "Real film frame shot on 35mm. Soft grain.";
const is = (id, n = 3, ek = {}) => ({
  id, konu: "Fener", baslik: `Başlık ${id}`, karakter: "An old man in a yellow cap.", sure: n * 5, sahneler: n, cozunurluk: "720p60", tts: "oto", yayin_turu: "short",
  sahne_promptlari: Array.from({ length: n }, (_, i) => `An old man in a yellow cap. He does thing ${i}. ${STIL}`),
  seslendirmeler: Array.from({ length: n }, (_, i) => `Söz ${i + 1}`), ...ek,
});

/** cizim(form, sıra) hata fırlatabilir; telegram(metod) false dönerse resimler reddedilir. */
function kur({ kuyruk = [is("a1")], kv = {}, cizim = () => {}, telegram = () => true, inen = {} } = {}) {
  const store = new Map(Object.entries({ uret_kuyruk: kuyruk, ...kv }).map(([k, v]) => [k, JSON.stringify(v)]));
  const tg = [], cizilen = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
    AI: {
      run: async (model, { multipart }) => {
        assert.equal(model, "@cf/black-forest-labs/flux-2-klein-4b");
        const f = await new Response(multipart.body, { headers: { "content-type": multipart.contentType } }).formData();
        cizilen.push(f);
        cizim(f, cizilen.length - 1);
        return { image: Buffer.from(`resim${cizilen.length}`).toString("base64") };
      },
    },
  };
  env.YAZAR = nesneTaklit(SenaryoYazari, env);
  let no = 0;
  globalThis.fetch = async (url, init = {}) => {
    assert.ok(String(url).includes("api.telegram.org"), `beklenmeyen istek: ${url}`);
    const metod = String(url).split("/").pop();
    if (String(url).includes("/file/bot")) return new Response(inen[metod]);
    if (metod === "getFile") {
      const { file_id } = JSON.parse(init.body);
      return Response.json(file_id in inen ? { ok: true, result: { file_path: file_id } } : { ok: false, description: "wrong file_id" });
    }
    const form = init.body instanceof FormData ? init.body : null;
    const m = form ? { metod, form, medya: JSON.parse(form.get("media") || "null") } : { metod, ...JSON.parse(init.body) };
    tg.push(m);
    if (form && !telegram(m)) return Response.json({ ok: false, description: "Bad Request" });
    const foto = () => ({ photo: [{ file_id: "kucuk" }, { file_id: `f${++no}` }] });
    return Response.json({ ok: true, result: m.medya ? m.medya.map(foto) : form ? foto() : { message_id: 900 } });
  };
  const dokun = async (data, message_id = 7) => {
    const p = [];
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id, chat: { id: 42 } } } }) }), env, { waitUntil: (x) => p.push(x) });
    await Promise.all(p);
  };
  return { env, store, tg, cizilen, dokun, kos: async (d) => { await dokun(d); await env.YAZAR.calistir(); }, album: () => tg.filter((m) => m.form), metin: () => tg.filter((m) => m.text).map((m) => m.text).join("\n---\n"), json: (k) => JSON.parse(store.get(k) || "null") };
}
const tuslar = (m) => (m.reply_markup?.inline_keyboard || []).flat().map((d) => d.callback_data);

test("fotoğraftan filmin portresi fotoğrafa bakarak çizilir; fotoğraf inmezse tarifiyle çizilir", async () => {
  for (const [kucuk, bakti] of [["orta", true], ["yok", false], ["", false]]) {
    const b = kur({ kuyruk: [is("a1", 3, { foto: { dosya: "buyuk", kucuk, ad: "Pamuk", tanim: "beyaz kedi" } })], inen: { orta: "fotograf" } });
    await b.kos("/onizle a1");
    const [portre, ilk] = b.cizilen;
    assert.equal(b.cizilen.length, 4);
    assert.equal(portre.get("input_image_0") && (await portre.get("input_image_0").text()), bakti ? "fotograf" : null);
    assert.equal(portre.get("prompt").startsWith("The reference image is a photo or drawing of the main character"), bakti);
    assert.match(portre.get("prompt"), /An old man in a yellow cap, alone/);
    assert.equal(await ilk.get("input_image_0").text(), "resim1", "sahneler fotoğrafa değil portreye bakar");
  }
});

test("sahneler aynı kahramana bakılarak çizilir, albüm sözleriyle gelir, kart yerine döner", async () => {
  const b = kur();
  await b.kos("/is a1");
  assert.ok(tuslar(b.tg.at(-1)).includes("/onizle a1"));
  await b.kos("/onizle a1");
  const [portre, ...kareler] = b.cizilen;
  assert.equal(kareler.length, 3);
  assert.ok(!portre.get("input_image_0") && portre.get("prompt").startsWith("An old man in a yellow cap, alone") && portre.get("prompt").endsWith(STIL));
  assert.ok(Number(portre.get("width")) < 512 && Number(portre.get("height")) < 512, "model 512 pikselden küçük referans ister");
  for (const [i, f] of kareler.entries()) {
    assert.equal(await f.get("input_image_0").text(), "resim1");
    assert.ok(f.get("prompt").includes(`thing ${i}`) && Number(f.get("height")) > Number(f.get("width")));
  }
  const [album] = b.album();
  assert.deepEqual(album.medya.map((x) => x.caption), ["1/3 • Söz 1", "2/3 • Söz 2", "3/3 • Söz 3"]);
  for (const [i, x] of album.medya.entries()) assert.equal(await album.form.get(x.media.replace("attach://", "")).text(), `resim${i + 2}`);
  assert.ok(b.tg.some((m) => tuslar(m).includes("/duzenle istek a1") && tuslar(m).includes("/uret_baslat") && /Sahneler hazır/.test(m.text)));
  assert.ok(b.tg.at(-1).metod === "editMessageText" && /Başlık a1/.test(b.tg.at(-1).text), "çiziliyor yazan mesaj karta dönmeli");
  assert.equal(b.json("onizleme_gun").n, 4);
});

test("senaryo değişmediyse resimler yeniden çizilmez, değiştiyse çizilir", async () => {
  const b = kur();
  await b.kos("/onizle a1");
  await b.kos("/onizle a1");
  assert.equal(b.cizilen.length, 4);
  assert.deepEqual(b.album()[1].medya.map((x) => x.media), ["f1", "f2", "f3"]);
  b.store.set("uret_kuyruk", JSON.stringify([is("a1", 3, { karakter: "A young girl." })]));
  await b.kos("/onizle a1");
  assert.equal(b.cizilen.length, 8);
});

test("uzun ve yatay videoda aralıklı altı sahne yatay çizilir", async () => {
  assert.deepEqual(secilenSahneler(12), [0, 2, 4, 7, 9, 11]);
  assert.deepEqual(secilenSahneler(2), [0, 1]);
  const b = kur({ kuyruk: [is("u", 12, { yayin_turu: "video" })] });
  await b.kos("/onizle u");
  assert.equal(b.cizilen.length, 7);
  assert.ok(b.cizilen.every((f) => Number(f.get("width")) > Number(f.get("height"))));
  assert.equal(b.album()[0].medya.at(-1).caption, "12/12 • Söz 12");
  assert.match(b.metin(), /12 sahnenin 6 tanesi/);
});

test("günlük hak senaryo yazarına kalır: sınır dolunca çizilmez", async () => {
  const gun = new Date().toISOString().slice(0, 10);
  const b = kur({ kv: { onizleme_gun: { gun, n: 15 } } });
  await b.kos("/onizle a1");
  assert.equal(b.cizilen.length, 0);
  assert.match(b.metin(), /hakkı doldu/);
  const dun = kur({ kv: { onizleme_gun: { gun: "2026-01-01", n: 21 } } });
  await dun.kos("/onizle a1");
  assert.equal(dun.cizilen.length, 4);
  const cf = kur({ cizim: () => { throw new Error("4006: you have used up your daily free allocation of 10,000 neurons"); } });
  await cf.kos("/onizle a1");
  assert.equal(cf.cizilen.length, 1, "hak bitince öteki sahneler denenmez");
  assert.match(cf.metin(), /hakkı doldu/);
  assert.equal(cf.album().length, 0);
});

test("çizilemeyen sahne ötekileri durdurmaz ve yarım albüm saklanmaz", async () => {
  const b = kur({ cizim: (_, i) => { if (i === 2) throw new Error("model hatası"); } });
  await b.kos("/onizle a1");
  assert.deepEqual(b.album()[0].medya.map((x) => x.caption), ["1/3 • Söz 1", "3/3 • Söz 3"]);
  assert.match(b.metin(), /3 sahnenin 2 tanesi/);
  assert.equal(b.json("onizleme:a1"), null);
  const tek = kur({ kuyruk: [is("t", 1)] });
  await tek.kos("/onizle t");
  assert.equal(tek.album()[0].metod, "sendPhoto");
  assert.equal(tek.album()[0].form.get("caption"), "1/1 • Söz 1");
  const portresiz = kur({ cizim: (_, i) => { if (!i) throw new Error("portre"); } });
  await portresiz.kos("/onizle a1");
  assert.equal(portresiz.album()[0].medya.length, 3);
  assert.ok(!portresiz.cizilen[1].get("input_image_0") && !/reference image/.test(portresiz.cizilen[1].get("prompt")));
});

test("Telegram resimleri almazsa nedeni söylenir; saklanan resim silindiyse yeniden çizilir", async () => {
  const b = kur({ telegram: () => false });
  await b.kos("/onizle a1");
  assert.match(b.metin(), /Telegram'a gönderilemedi/);
  let ret = false;
  const c = kur({ telegram: (m) => !(ret && m.medya.some((x) => x.media.startsWith("f"))) });
  await c.kos("/onizle a1");
  ret = true;
  await c.kos("/onizle a1");
  assert.equal(c.cizilen.length, 8);
});

test("önizlenemeyen iş çizim hakkı harcamaz, çift dokunuş bir kez çizer", async () => {
  const b = kur({ kuyruk: [is("a1"), is("h", 3, { hazir_video: "/x.mp4" }), is("f", 0, { bolumler: [{ baslik: "b" }], sahne_promptlari: undefined })] });
  for (const id of ["yok", "h", "f"]) await b.kos(`/onizle ${id}`);
  assert.equal(b.cizilen.length, 0);
  await b.dokun("/onizle a1");
  await b.dokun("/onizle a1", 8);
  await b.env.YAZAR.calistir();
  assert.equal(b.cizilen.length, 4);
  assert.match(b.metin(), /Sahneler zaten çiziliyor/);
});

test("ortak stil bütün sahnelerin aynı kapanışıdır", () => {
  assert.equal(ortakStil([`A. B. ${STIL}`, `A. C. ${STIL}`]), STIL);
  assert.equal(ortakStil([`A. ${STIL}`]), "Soft grain.");
});
