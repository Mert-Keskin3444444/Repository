// Fotoğraftan film: Mert'in fotoğrafı doğru kahramana dönüşmeli, gerçek insan ve bilinen karakter film olmamalı, kahraman yeniden yazımda değişmemeli.
import assert from "node:assert/strict";
import { baytlar } from "../video/telegram/kv.js";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { kahramaniCoz } from "../video/telegram/foto.js";
import { YALIN_KONU } from "../video/telegram/konu.js";
import { nesneTaklit } from "./nesne_taklit.mjs";

const { default: worker, SenaryoYazari, OrtakDeger } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const TARIF = "A slender white cat with a black cap over its ears and forehead split by a white blaze, black patches on its back, pale green eyes and a pink nose";
const KEDI = { insan: false, bilinen: "", kahraman: true, tur: "hayvan", karakter: `${TARIF}.`, tanim: "siyah maskeli beyaz kedi", ad: "Pamuk" };
const FIKIR = "Kedi Pamuk, fırtınadan önce limandaki son balıkçı teknesine yetişmek için buzlu iskeleden atlamak zorunda kalır.";
const SOZLER = ["Pamuk buzlu iskelede kayınca tekne kıyıdan ayrıldı!", "Dalgalar yükseldikçe sandıklar birer birer devrildi.", "Son sıçrayışta güvertede kendi yavrusunu buldu."];
const PAKET = {
  baslik: "Pamuk Son Tekneye Yetişebilecek mi?", kapak: "SON TEKNE", hashtagler: ["kedi", "liman", "macera"], nesne: null, tarz: "duygu",
  aciklama: "Beyaz kedi Pamuk, fırtına kopmadan limandaki son tekneye yetişmeye çalışır. Sizce güvertede onu kim bekliyor?",
  karakter: "A fat orange dog with a hat", dunya: "A snowy wooden harbor pier at dawn with blue fishing boats and stacked wooden crates",
  kurgu: { amac: "Tekneye yetişmeli", engel: "Buz kaydırıyor", donus: "Sandıklar devrilir", final: "Yavrusunu bulur" },
  ilk_yorum: "Pamuk sizce tekneden bir daha iner mi?",
  sahneler: SOZLER.map((seslendirme, i) => ({ seslendirme, prompt: `Scene ${i + 1}. ` + "It leaps across the icy wooden planks while the blue boats rock in the grey waves and snow blows past. ".repeat(5) })),
};

function kur({ gorsel = KEDI, fikirler = [{ fikir: FIKIR, tarz: "duygu", puan: 9 }], kv = {}, yazarVar = true } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], bakilan = [], sorulan = [], inen = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", POD_ESKI_ANAHTAR: "ESKI", GROQ_API_KEY: "G",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  if (yazarVar) env.YAZAR = nesneTaklit(SenaryoYazari, env);
  env.ORTAK = nesneTaklit(OrtakDeger, env);
  const b = { store, tg, bakilan, sorulan, inen, env, gorsel, fikirler, paket: PAKET };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("/file/bot")) { inen.push(url.split("/").pop()); return new Response("\xff\xd8\xffresim"); }
    if (url.includes("api.telegram.org")) {
      const m = { metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") };
      tg.push(m);
      return Response.json(m.metod === "getFile" ? { ok: m.file_id !== "yok", result: { file_path: `photos/${m.file_id}` } } : { ok: true, result: { message_id: 900 } });
    }
    if (url.includes("groq.com")) {
      const g = JSON.parse(init.body), icerik = g.messages.at(-1).content;
      if (Array.isArray(icerik)) { bakilan.push(icerik); return b.gorsel ? Response.json({ choices: [{ message: { content: JSON.stringify(b.gorsel) } }] }) : Response.json({ error: { message: "limit" } }, { status: 429 }); }
      sorulan.push(g.messages.map((m) => m.content).join("\n"));
      return Response.json({ choices: [{ message: { content: JSON.stringify(/5 özgün, kurmaca kısa film/.test(icerik) ? { fikirler } : b.paket || "yok") } }] });
    }
    return Response.json({ ok: true });
  };
  const yolla = async (govde) => {
    const p = [];
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => p.push(x) });
    await Promise.all(p);
    await env.YAZAR?.calistir();
  };
  const kimden = { from: { id: 42 }, chat: { id: 42 } };
  return Object.assign(b, {
    foto: (caption, ek) => yolla({ update_id: Math.random(), message: { message_id: 8, caption, photo: [{ file_id: "kucuk90", width: 90, height: 67 }, { file_id: "orta320", width: 320, height: 240 }, { file_id: "buyuk1280", width: 1280, height: 960 }], ...kimden, ...ek } }),
    yaz: (text, ek) => yolla({ update_id: Math.random(), message: { message_id: 8, text, ...kimden, ...ek } }),
    dokun: (data, mesaj) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 }, ...mesaj } } }),
    son: () => tg.filter((m) => m.text).at(-1),
    tuslar: () => tg.filter((m) => m.text).at(-1).reply_markup?.inline_keyboard?.flat() || [],
    json: (k) => JSON.parse(store.get(k) || "null"),
    kuyruk: async () => (await (await worker.fetch(new Request("https://w/kuyruk_api", { headers: { "x-mert-key": "K" } }), env, {})).json()).queue,
    liste: async () => JSON.parse(store.get("kahramanlar") || "[]"),
  });
}

test("filmi istenen fotoğraf kahramana, kahraman kuyruktaki filme dönüşür", async () => {
  const b = kur();
  await b.foto("Bunun filmini yap");
  assert.match(b.bakilan[0][1].image_url.url, /^data:image\/jpeg;base64,/);
  assert.deepEqual(b.inen, ["buyuk1280"]);
  const [is] = await b.kuyruk();
  assert.deepEqual(is.foto, { dosya: "buyuk1280", kucuk: "orta320", ad: "Pamuk", tanim: "siyah maskeli beyaz kedi" });
  assert.equal(is.karakter, TARIF, "kahraman senaristin yazdığı köpek değil, fotoğraftaki kedidir");
  assert.ok(is.sahne_promptlari.every((p) => p.startsWith(TARIF)));
  assert.equal(is.konu, FIKIR);
  assert.equal(is.tarz, "duygu");
  assert.match(b.son().text, /KUYRUĞA EKLENDİ[\s\S]*📸 Kahraman: Pamuk, siyah maskeli beyaz kedi/);
  assert.equal((await b.liste())[0].ad, "Pamuk");
  assert.ok([...b.store.values()].every((v) => !v.includes("resim") && !v.includes(Buffer.from("resim").toString("base64").slice(0, 6))), "fotoğrafın kendisi KV'ye yazılmaz");
  await b.dokun(`/is ${is.id}`);
  assert.match(b.son().text, /📸 Kahraman: Pamuk/);
  // Yeniden yazılınca kahraman ve fotoğraf durur
  await b.dokun(`/uret_yenile ${is.id}`);
  const [yeni] = await b.kuyruk();
  assert.deepEqual([yeni.id, yeni.karakter, yeni.foto], [is.id, TARIF, is.foto]);
});

test("altına olay yazılırsa hikâye onunkidir, bot konu aramaz", async () => {
  const b = kur();
  await b.foto("Pamuk'un çizgi filmini yap, karda kayıp yavrusunu arasın ve fenerin tepesinde bulsun");
  assert.ok(!b.sorulan.some((s) => /5 özgün, kurmaca kısa film/.test(s)));
  const [is] = await b.kuyruk();
  assert.equal(is.tarz, "pixar");
  assert.match(is.istek, /^Kahraman: Pamuk, siyah maskeli beyaz kedi\. Pamuk'un çizgi filmini yap, karda kayıp/);
});

test("istek yazılmamış fotoğraf yorumlanır, filmi tek düğmeyle istenir", async () => {
  for (const [yazi, film] of [["", false], ["Bu videodaki yazı bozuk çıkmış, düzelt ve yeniden yap", false], ["şu videoyu düzgün yap", false], ["yap bakalım bunun filmini", true], ["Pamuk başrolde oynasın", true], ["bunu kısa filme çevir", true], ["Bu videoda ne var?", false], ["bu filmi nasıl çekmişler", false], ["Bunu filmin kahramanı yap", true], ["bundan kısa bir animasyon video üret", true],
    ["bunun filmini yapar mısın", true], ["Bunu bir videoya çevirsene", true], ["kısa bir masal hazırlayabilir misin", true], ["BUNUN FİLMİNİ İSTİYORUM", true], ["Bunun filmini yapıver", true],
    ...["video üretilirken bu hata çıktı", "video yaparken bu hata geldi", "film hazırlanırken bu ekran çıktı", "video oluşturulamadı diyor", "Video hazırlanıyor yazıyor ama gelmiyor", "video yapamıyorum bu hata", "video üretimi bitti mi", "Botum film yapıyor ama kare böyle", "dünkü film çekiminde çıktı bu", "yeni video yap dedim bu hatayı verdi", "kahramanı yapamıyorum"].map((x) => [x, false])]) {
    const b = kur();
    await b.foto(yazi);
    assert.equal((await b.kuyruk()).length, film ? 1 : 0, yazi);
    if (film) continue;
    const tus = b.tuslar().find((t) => /Filmin Kahramanı/.test(t.text));
    assert.ok(tus.callback_data.length <= 64);
    await b.dokun(tus.callback_data);
    assert.equal((await b.kuyruk())[0].foto.dosya, "buyuk1280");
    assert.notEqual(b.son().message_id, 7, "fotoğrafın yorumu silinmez");
  }
});

test("gerçek insan ve bilinen karakter film olmaz, okunamayan fotoğraf yeniden denenir", async () => {
  for (const [gorsel, soz] of [
    [{ ...KEDI, insan: true }, /gerçek bir insan görünüyor/], [{ ...KEDI, insan: undefined }, /şu an bakamadım/], [{ ...KEDI, insan: "belki" }, /şu an bakamadım/], [{ ...KEDI, bilinen: "Mickey Mouse" }, /bilinen bir karaktere/], [{ ...KEDI, kahraman: false }, /tek bir kahraman seçemedim/],
    [{ ...KEDI, karakter: "A young woman with long brown hair, green eyes, a red dress, white shoes and a small silver necklace" }, /gerçek bir insan görünüyor/], [null, /şu an bakamadım/], [{ ...KEDI, karakter: "kedi" }, /şu an bakamadım/],
  ]) {
    const b = kur({ gorsel });
    await b.foto("bunun filmini yap");
    assert.match(b.son().text, soz);
    assert.deepEqual([await b.kuyruk(), await b.liste()], [[], []]);
    const tekrar = b.tuslar().find((t) => /Tekrar/.test(t.text));
    assert.equal(Boolean(tekrar), /bakamadım/.test(b.son().text));
    if (!tekrar) continue;
    b.gorsel = KEDI;
    await b.dokun(tekrar.callback_data);
    assert.equal((await b.kuyruk()).length, 1);
  }
  const temiz = (x) => String(x ?? "").trim();
  const tarifi = (karakter, cins) => kahramaniCoz(JSON.stringify({ ...KEDI, karakter, cins }), temiz).karakter;
  const KORGI = "A small tan and white corgi with tall pointed ears, a white blaze between its brown eyes and short white legs";
  assert.equal(tarifi(KORGI, "Dog"), KORGI.replace("corgi", "corgi dog"));
  for (const cins of ["cat", "", undefined, "small dog", "42"]) assert.equal(tarifi(TARIF, cins), TARIF);
  assert.equal(kahramaniCoz(JSON.stringify({ ...KEDI, bilinen: "none" }), temiz).ad, "Pamuk");
  assert.equal(kahramaniCoz(JSON.stringify({ ...KEDI, tur: "cizim", karakter: TARIF.replace("slender white cat", "smiling girl drawn in blue") }), temiz).tur, "cizim");
});

test("kayıtlı kahramanla yeni film, ad değiştirme ve silme", async () => {
  const b = kur();
  await b.foto("bunun filmini yap");
  const { id } = (await b.liste())[0], bakis = b.bakilan.length;
  await b.dokun("/foto");
  assert.ok(b.tuslar().some((t) => t.callback_data === `/foto ac ${id}`));
  await b.dokun(`/foto ad ${id}`);
  await b.yaz("Boncuk", { reply_to_message: { text: b.son().text } });
  assert.equal((await b.liste())[0].ad, "Boncuk");
  await b.dokun(`/foto konu ${id}`);
  await b.yaz("Çatıda mahsur kalan yavru kuşu kurtarmaya çalışsın", { reply_to_message: { text: b.son().text } });
  const son = (await b.kuyruk()).at(-1);
  assert.match(son.istek, /^Kahraman: Boncuk.*Çatıda mahsur kalan/);
  assert.equal(son.karakter, TARIF);
  assert.equal(b.bakilan.length, bakis, "kayıtlı kahraman için fotoğraf yeniden okunmaz");
  await b.dokun(`/foto sil ${id}`);
  assert.equal((await b.liste()).length, 1, "silmeden önce sorulur");
  await b.dokun(`/foto sil ${id} evet`);
  assert.equal((await b.liste()).length, 0);
  assert.ok((await b.kuyruk()).every((k) => k.foto.dosya === "buyuk1280"), "kuyruktaki filmler fotoğrafını taşır");
  await b.dokun(`/foto ac ${id}`);
  assert.match(b.son().text, /artık kayıtlı değil/);
});

test("konu istemine gelen fotoğraf da film olur; fotoğraflı mesajın düğmesi fotoğrafı yeniden işlemez", async () => {
  for (const [ekran, yazi] of [["/uret_konu", ""], ["/uret_konu", "karda kayıp yavrusunu arasın ve fenerin tepesinde bulsun"], ["/foto konu k1", ""]]) {
    const b = kur({ kv: { kahramanlar: [{ id: "k1", ad: "Boncuk", tanim: "kedi", tur: "hayvan", karakter: TARIF, dosya: "d", kucuk: "k", ts: 1 }] } });
    await b.dokun(ekran);
    await b.foto(yazi, { reply_to_message: { text: b.son().text } });
    const [is] = await b.kuyruk();
    assert.equal(is.foto.dosya, "buyuk1280", ekran + yazi);
    assert.equal(is.istek?.includes("fenerin tepesinde") || false, Boolean(yazi));
  }
  const b = kur();
  await b.dokun("/panel", { photo: [{ file_id: "eski", width: 900, height: 900 }], caption: "bunun filmini yap" });
  assert.match(b.son().text, /MERT ENGINE/);
  assert.deepEqual([b.inen, await b.kuyruk()], [[], []]);
});

test("hikâye bulunamayınca Tekrar Dene istenen tarzı korur", async () => {
  const b = kur({ fikirler: [] });
  await b.foto("bunun çizgi filmini yap");
  assert.match(b.son().text, /hikâye bulamadım/);
  b.fikirler.push({ fikir: FIKIR, tarz: "duygu", puan: 9 });
  await b.dokun(b.tuslar().find((t) => /Tekrar/.test(t.text)).callback_data);
  assert.equal((await b.kuyruk())[0].tarz, "pixar");
});

test("fotoğraf istemine gelen fotoğraf film olur, yazı olmaz; belge de kabul edilir", async () => {
  const b = kur();
  await b.dokun("/foto ekle");
  const istem = { reply_to_message: { text: b.son().text } };
  await b.yaz("beyaz bir kedi", istem);
  assert.match(b.son().text, /fotoğraf bekliyorum/);
  await b.foto("", istem);
  assert.equal((await b.kuyruk()).length, 1);
  await b.foto("filmini yap", { photo: undefined, document: { file_id: "belge1", mime_type: "image/png", file_size: 900000, thumbnail: { file_id: "ufak", width: 320, height: 200 } } });
  assert.deepEqual((({ dosya, kucuk }) => [dosya, kucuk])((await b.kuyruk())[1].foto), ["belge1", "ufak"]);
  await b.foto("filmini yap", { photo: undefined, document: { file_id: "dev", mime_type: "image/png", file_size: 9000000 } });
  assert.equal((await b.kuyruk()).length, 2, "görsel modele sığmayan belge film olmaz");
  assert.match(b.son().text, /normal fotoğraf olarak/);
});

test("senaryo yazılamazsa yeniden denenen iş kahramanını unutmaz", async () => {
  const b = kur();
  b.paket = null;
  await b.foto("bunun filmini yap");
  assert.match(b.son().text, /kuyruğa EKLENMEDİ/);
  b.paket = PAKET;
  await b.dokun(b.tuslar().find((t) => /Tekrar/.test(t.text)).callback_data);
  const [is] = await b.kuyruk();
  assert.deepEqual([is.karakter, is.foto.dosya, is.konu], [TARIF, "buyuk1280", FIKIR]);
});

test("filmin devamı da aynı fotoğraftaki kahramanla yazılır", async () => {
  const b = kur();
  await b.foto("bunun filmini yap");
  const [is] = await b.kuyruk();
  b.store.set("uretim_gecmis", JSON.stringify([{ id: is.id, durum: "yayinda", ts: Date.now() }]));
  b.store.set(`is_yedek:${is.id}`, JSON.stringify(is));
  await b.dokun(`/devam ${is.id}`);
  const devam = (await b.kuyruk()).find((k) => k.dizi);
  assert.deepEqual([devam.dizi.bolum, devam.karakter, devam.foto], [2, TARIF, is.foto]);
});

test("pod fotoğrafı yalnız geçerli anahtarla alır", async () => {
  const b = kur();
  const iste = (yol, anahtar) => worker.fetch(new Request(`https://w/kuyruk_api/foto${yol}`, { headers: { "x-mert-key": anahtar } }), b.env, {});
  const r = await iste("?dosya=buyuk12800", "K");
  assert.deepEqual([r.status, r.headers.get("content-type"), await r.text()], [200, "image/jpeg", await new Response("\xff\xd8\xffresim").text()]);
  for (const anahtar of ["baska", "ESKI"]) assert.equal((await iste("?dosya=buyuk12800", anahtar)).status, 401, anahtar);
  for (const yol of ["", "?dosya=", "?dosya=../../x", "?dosya=a"]) assert.equal((await iste(yol, "K")).status, 404, yol);
});

const BALIKCI = "A 60-year-old man with a short white beard, green eyes, a yellow raincoat and black rubber boots";
const VIDEO_IS = { id: "is12ab", baslik: "Fırtınada <Son> Ağ", konu: "Yaşlı balıkçı Hasan fırtınada son ağını kurtarmaya çalışır", karakter: BALIKCI, tarz: "sinematik" };
const JPG = Buffer.from("\xff\xd8\xff\xe0ana-gorsel", "latin1").toString("base64");
const pod = (b, govde) => worker.fetch(new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": "K" }, body: JSON.stringify(govde) }), b.env, { waitUntil() {} });

test("biten videonun kahramanı saklanır ve yeni filmde kendi resmi, tarifi ve tarzıyla oynar", async () => {
  const b = kur({ fikirler: [{ fikir: "Balıkçı Hasan, sisli limanda batan sandaldaki köpeği kurtarmak için buz gibi suya ip atar.", tarz: "korku", puan: 9 }], kv: { "is_yedek:is12ab": VIDEO_IS, uretim_gecmis: [{ id: "is12ab", baslik: "Ağ", durum: "yayinda", tur: "short", ts: 1 }] } });
  await b.dokun("/foto video");
  assert.match(b.son().text, /Henüz yok/);
  await pod(b, { kahraman: { is: "is12ab", jpg: JPG } });
  for (const bozuk of [{ is: "yokboyle", jpg: JPG }, { is: "is12ab/..", jpg: JPG }, { is: "is12ab", jpg: "PGh0bWw+" }]) await pod(b, { kahraman: bozuk });
  await b.dokun("/foto video");
  assert.match(b.son().text, /1\.<\/b> Fırtınada &lt;Son&gt; Ağ/);
  assert.equal(b.tuslar().filter((t) => /^\/foto al/.test(t.callback_data)).length, 1); // kaydı olmayan iş ve resim olmayan dosya alınmaz
  await b.dokun("/kayit is12ab");
  assert.ok(b.tuslar().some((t) => t.callback_data === "/foto al is12ab"), b.son().text);

  // Telegram resmi alıp dosya kimliği verir; ad ve kısa tarif konudan gelir
  const asil = globalThis.fetch, giden = [];
  globalThis.fetch = async (url, init = {}) => {
    if (String(url).endsWith("/sendPhoto")) {
      giden.push(Buffer.from(await init.body.get("photo").arrayBuffer()).toString("base64"));
      return Response.json(b.telegramYok ? { ok: false } : { ok: true, result: { photo: [{ file_id: "k320", width: 180, height: 320 }, { file_id: "b900", width: 900, height: 1600 }] } });
    }
    if (String(url).includes("groq.com") && /kahramanını tanıtırsın/.test(init.body)) return Response.json({ choices: [{ message: { content: JSON.stringify({ ad: "Hasan", tanim: "sarı yağmurluklu yaşlı balıkçı" }) } }] });
    return asil(url, init);
  };
  b.telegramYok = true;
  await b.dokun("/foto al is12ab");
  assert.match(b.son().text, /şu an kaydedilemedi/);
  assert.equal((await b.liste()).length, 0);
  b.telegramYok = false;
  await b.dokun(b.tuslar().find((t) => /Tekrar/.test(t.text)).callback_data);
  assert.equal(giden.at(-1), JPG);
  const [k] = await b.liste();
  assert.deepEqual([k.id, k.ad, k.tur, k.tarz, k.karakter, k.dosya, k.kucuk], ["is12ab", "Hasan", "kisi", "sinematik", BALIKCI, "b900", "k320"]);
  await b.dokun("/foto al is12ab");
  assert.match(b.son().text, /zaten kayıtlı/);
  assert.equal(giden.length, 2);

  await b.dokun("/foto yap is12ab");
  const [is] = await b.kuyruk();
  assert.deepEqual([is.karakter, is.tarz, is.foto], [BALIKCI, "sinematik", { dosya: "b900", kucuk: "k320", ad: "Hasan", tanim: "sarı yağmurluklu yaşlı balıkçı" }]);
  assert.match(b.sorulan.find((x) => /5 özgün, kurmaca kısa film/.test(x)), /işini konuşarak değil yaparak halleder/);
  assert.equal(b.bakilan.length, 0, "kendi çizdiğimiz resim görsel modele sorulmaz");
});

test("yalnız son sekiz videonun kahramanı bekler, eskisinin resmi silinir", async () => {
  const b = kur({ kv: Object.fromEntries([...Array(9).keys()].map((i) => [`is_yedek:is0${i}`, { ...VIDEO_IS, id: `is0${i}` }])) });
  for (let i = 0; i < 9; i++) await pod(b, { kahraman: { is: `is0${i}`, jpg: JPG } });
  assert.deepEqual([...b.store.keys()].filter((k) => k.startsWith("kahraman_resim:")).sort(), [...Array(8).keys()].map((i) => `kahraman_resim:is0${i + 1}`));
});

test("resmin baytları base64'ten eksiksiz çözülür", () => {
  const b = Buffer.from(Array.from({ length: 1000 }, (_, i) => (i * 37) % 256));
  assert.deepEqual(Buffer.from(baytlar(b.toString("base64"))), b);
});

test("fotoğrafın fikri tek işli, yalın bir cümledir: altı kelimelik fikir elenmez", async () => {
  const b = kur({ fikirler: [{ fikir: "Pamuk karlı bahçede kuyruğunu patisiyle yakalar.", tarz: "duygu", puan: 9 }] });
  await b.foto("bunun filmini yap");
  const [is] = await b.kuyruk();
  assert.match(is.konu, /kuyruğunu patisiyle yakalar/);
  const istem = b.sorulan.find((x) => /5 özgün, kurmaca kısa film/.test(x));
  assert.ok(istem.includes(YALIN_KONU) && !/dönüm\)/.test(istem));
});
