// Sahne önizlemesi: gerçek Worker girişi ve yazar nesnesi, sahte Telegram ve sahte resim modeli.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { kurucuBaglantisi } from "../video/telegram/site.js";
import { ortakStil, sahneIstegiUygula, sahneYaniti, secilenSahneler } from "../video/telegram/onizleme.js";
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
function kur({ kuyruk = [is("a1")], kv = {}, cizim = () => {}, telegram = () => true, inen = {}, groq } = {}) {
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
    if (groq && !String(url).includes("api.telegram.org")) return Response.json({ choices: [{ message: { content: JSON.stringify(groq(init)) } }] });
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
/** Mert'in bir isteme yanıtı, gerçek Worker girişinden. */
const yanitYaz = async (b, istem, text) => {
  await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ update_id: 5, message: { message_id: 50, text, from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: istem } } }) }), b.env, { waitUntil: () => assert.fail("yanıt yazarda işlenmeli") });
  await b.env.YAZAR.calistir();
};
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

test("çizilemeyen sahne ötekileri durdurmaz ve yarım albüm bütünmüş gibi yeniden yollanmaz", async () => {
  const b = kur({ cizim: (_, i) => { if (i === 2) throw new Error("model hatası"); } });
  await b.kos("/onizle a1");
  assert.deepEqual(b.album()[0].medya.map((x) => x.caption), ["1/3 • Söz 1", "3/3 • Söz 3"]);
  assert.match(b.metin(), /3 sahnenin 2 tanesi/);
  assert.deepEqual([b.json("onizleme:a1").eksik, b.json("onizleme:a1").kareler.map((x) => x.n)], [true, [0, 2]]);
  await b.kos("/onizle a1");
  assert.deepEqual([b.cizilen.length, b.album()[1].medya.length, b.json("onizleme:a1").eksik], [8, 3, undefined], "yeni istek eksik sahneyi de çizer");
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

/** Sahneleri çizdirir, numaraya basar ve istemi döndürür. yanitla: Mert'in yazısını sahte sahneDegistir ile işler. */
async function sahneSec(b, no = 2) {
  await b.kos("/onizle a1");
  const tus = b.tg.flatMap(tuslar).find((x) => x?.startsWith(`/sahne a1 ${no} `));
  assert.ok(tus && Buffer.byteLength(tus) <= 64);
  await b.dokun(tus);
  const istem = b.tg.at(-1);
  assert.ok(istem.reply_markup.force_reply && istem.text.includes(`Söz ${no}`));
  return istem.text;
}
const degistir = async (_, k, n, istek) => ({
  senaryo: { ...k, elle: true, sahne_promptlari: k.sahne_promptlari.map((p, i) => (i === n ? `An old man in a yellow cap. Night, ${istek}. ${STIL}` : p)), seslendirmeler: k.seslendirmeler.map((x, i) => (i === n ? "Yeni söz" : x)) },
});
const ortam = (b, sahneDegistir = degistir) => {
  const kvGet = async (env, k, y = null, tur) => (await env.CHAT_MEMORY.get(k, tur)) ?? y;
  const tgCall = async (_, metod, govde) => (await fetch(`https://api.telegram.org/botT/${metod}`, { method: "POST", body: JSON.stringify(govde) })).json();
  return { env: b.env, chatId: 42, messageId: null, a: { kvGet, tgCall, sahneDegistir, kuyrukOku: (env) => kvGet(env, "uret_kuyruk", [], "json") } };
};
const yanitla = (b, istem, metin, sahneDegistir) => sahneYaniti(ortam(b, sahneDegistir), istem, metin);

test("tek sahne değişir: yalnız o kare çizilir, öteki resimler ve sahneler aynı kalır", async () => {
  const b = kur();
  const istem = await sahneSec(b);
  assert.equal(await yanitla(b, istem, "yağmur yağsın"), true);
  const [is1] = b.json("uret_kuyruk");
  assert.deepEqual(is1.seslendirmeler, ["Söz 1", "Yeni söz", "Söz 3"]);
  assert.equal(b.cizilen.length, 6, "portre ve tek kare");
  assert.equal(b.cizilen[4].get("prompt"), b.cizilen[0].get("prompt"), "kahraman aynı portreden çizilir");
  assert.match(b.cizilen[5].get("prompt"), /Night, yağmur yağsın/);
  assert.equal(b.album().at(-1).form.get("caption"), "2/3 • Yeni söz");
  assert.equal(b.json("onizleme_gun").n, 6);
  const son = b.tg.findLast((m) => /2\. sahne değişti/.test(m.text));
  assert.deepEqual(tuslar(son).filter((x) => x.startsWith("/sahne")).map((x) => x.split(" ")[2]), ["1", "2", "3"]);
  assert.ok(b.tg.some((m) => m.metod === "deleteMessage"), "bekleme mesajı kalkar");
  await b.kos("/onizle a1");
  assert.equal(b.cizilen.length, 6, "öteki resimler saklı durur");
  assert.deepEqual(b.album().at(-1).medya.map((x) => x.media), ["f1", "f4", "f3"]);
  // Eski istem ve eski düğme yeni sahneyi bozmaz, öteki sahnenin eski düğmesi çalışır.
  await yanitla(b, istem, "gündüz olsun");
  assert.match(b.tg.at(-1).text, /senaryo o resimlerden sonra değişti/);
  await b.dokun(`/sahne a1 2 ${istem.match(/• (\w+)\n/)[1]}`);
  assert.match(b.tg.at(-1).text, /senaryo o resimlerden sonra değişti/);
  assert.deepEqual(b.json("uret_kuyruk"), [is1]);
  assert.equal(b.cizilen.length, 6);
});

test("üretime giren, arada yenilenen ya da silinen işte sahne değişmez", async () => {
  const uretim = { id: "a1", asama: "Kareler çiziliyor", ts: Date.now() };
  for (const [olay, uyari] of [
    [(b) => b.store.set("uretim_durum", JSON.stringify(uretim)), /üretiliyor/],
    [(b) => b.store.set("uret_kuyruk", JSON.stringify([is("a1", 3, { seslendirmeler: ["x", "y", "z"] })])), /sonra değişti/],
    [(b) => b.store.set("uret_kuyruk", "[]"), /sonra değişti|kuyrukta değil/],
  ])
    for (const once of [true, false]) {
      const b = kur(), istem = await sahneSec(b);
      if (once) olay(b);
      await yanitla(b, istem, "gece olsun", async (...x) => { olay(b); return degistir(...x); });
      assert.match(b.tg.at(-1).text, uyari);
      assert.ok(!/Yeni söz/.test(b.store.get("uret_kuyruk")));
      assert.equal(b.cizilen.length, 4);
    }
  // Yazım sürerken kartta değiştirilen kalite korunur.
  const b = kur(), istem = await sahneSec(b);
  await yanitla(b, istem, "gece olsun", async (...x) => { b.store.set("uret_kuyruk", JSON.stringify([is("a1", 3, { cozunurluk: "1080p60" })])); return degistir(...x); });
  assert.deepEqual(b.json("uret_kuyruk").map((x) => [x.cozunurluk, x.seslendirmeler[1]]), [["1080p60", "Yeni söz"]]);
});

test("sahne: hak dolunca metin yine değişir; yalnız söz değişince çizilmez; model susarsa eskisi durur", async () => {
  const gun = new Date().toISOString().slice(0, 10);
  const dolu = kur(), i1 = await sahneSec(dolu);
  dolu.store.set("onizleme_gun", JSON.stringify({ gun, n: 17 }));
  await yanitla(dolu, i1, "gece olsun");
  assert.equal(dolu.cizilen.length, 4);
  assert.ok(dolu.tg.some((m) => /çizim hakkı doldu/.test(m.text) && /Yeni söz/.test(m.text)));
  assert.equal(dolu.json("uret_kuyruk")[0].seslendirmeler[1], "Yeni söz");
  const soz = kur(), i2 = await sahneSec(soz);
  await yanitla(soz, i2, "sözü kısalt", async (_, k) => ({ senaryo: { ...k, seslendirmeler: ["Söz 1", "Kısa", "Söz 3"] } }));
  assert.equal(soz.cizilen.length, 4);
  assert.ok(soz.tg.some((m) => /resmi aynı/.test(m.text)));
  const sus = kur(), i3 = await sahneSec(sus);
  await yanitla(sus, i3, "gece olsun", async () => ({ hata: "Bunu yapamadım." }));
  assert.match(sus.tg.at(-1).text, /Bunu yapamadım\. Sahne olduğu gibi duruyor/);
  assert.ok(tuslar(sus.tg.at(-1)).some((x) => x.startsWith("/sahne a1 2 ")));
  assert.equal(await yanitla(sus, "başka mesaj", "gece olsun"), false);
  assert.equal(await yanitla(sus, i3, "/panel"), false);
});

test("asistan aynı yoldan numarayla değiştirir: olmayan sahnede kuyruğa dokunmaz", async () => {
  const b = kur();
  assert.equal(await sahneIstegiUygula(ortam(b), "a1", 4, "gece olsun"), false);
  assert.match(b.tg.at(-1).text, /Bu videoda 3 sahne var/);
  assert.equal(await sahneIstegiUygula(ortam(b), "a1", 0, "gece olsun"), true);
  assert.equal(b.json("uret_kuyruk")[0].seslendirmeler[0], "Yeni söz");
  assert.equal(b.cizilen.length, 2);
});

/** Gerçek sahneDegistir'in kabul ettiği tam senaryo; modelin yanıtı zinciri çana çevirir. */
function canli(isEk = {}, ek = {}) {
  const karakter = "A man in his late sixties, stout build, thick white beard, grey eyes behind round glasses, wearing a worn brown leather apron over a cream linen shirt, dark wool trousers and brown leather boots";
  const dunya = "A narrow stone harbor in bright daylight under a clear pale blue sky. The calm green sea lies on the left, the red brick boathouse stands on the right. Dry grey stones, thick ropes and stacked wooden crates line the quay";
  const eylem = [
    "He strides along the quay from right to left toward the sea, boots striking the stones, coat hem swinging. His jaw is set and his eyes stay fixed on the water. Loose ropes shift under his steps. Fine cracks run through the grey stone. Stacked crates stand in the foreground. Side light falls on his cheek. A waist-up tracking shot at eye level moves alongside him.",
    "He hauls a rusty chain out of a crate hand over hand, shoulders heaving, heels digging into the stones. The chain slides over the wood and drops in loops. Splinters lift from the worn plank. The boathouse stands behind him. Side light catches his sleeves. A close-up handheld shot at chest height follows his hands and face.",
    "He kneels and lays the chain on the stones, arms trembling, back bending low. The chain settles between his boots. The sea moves behind him. Side light rims his beard. A waist-up push-in shot at eye level ends on his face.",
  ];
  const stil = "Real film frame shot on 35mm, soft natural grain."; // işlerde tarz tek cümledir
  const kare = (x) => `${karakter}. ${dunya}. ${x} ${stil}`;
  const b = kur({
    ...ek,
    kuyruk: [is("a1", 3, { karakter, dunya, tarz: "sinematik", sahne_promptlari: eylem.map(kare), ...isEk, seslendirmeler: ["Yaşlı saatçi yıllar sonra o limana yeniden dönüyordu!", "Sandığın dibinden çıkan bu zincir kime aitti acaba?", "Çünkü o zinciri denize söz verdiği gün saklamıştı."] })],
    groq: () => ({ goruntu_degisir: true, yer_degisir: false, soz_degisir: false, yer: "", prompt: "He hauls a small brass bell on a rope out of a crate hand over hand, shoulders heaving, heels digging into the stones. The rope slides over the wood and drops in loops. Splinters lift from the worn plank. The boathouse stands behind him. Side light catches his sleeves. A close-up handheld shot at chest height follows his hands and face.", ara: "", seslendirme: "", ikinci: null }),
  });
  return { b, kareler: eylem.map(kare) };
}

test("uçtan uca: numaraya basılır, yanıt yazarda işlenir, gerçek sahneDegistir yalnız o sahneyi değiştirir", async () => {
  const { b, kareler } = canli();
  await b.kos("/onizle a1");
  await b.dokun(b.tg.flatMap(tuslar).find((x) => x?.startsWith("/sahne a1 2 ")));
  await yanitYaz(b, b.tg.at(-1).text, "zincir yerine çan çıkarsın");
  const [x] = b.json("uret_kuyruk");
  assert.match(x.sahne_promptlari[1], /brass bell/, b.metin());
  assert.deepEqual([x.sahne_promptlari[0], x.sahne_promptlari[2]], [kareler[0], kareler[2]]);
  assert.equal(b.cizilen.length, 6);
  assert.equal(b.cizilen[4].get("prompt"), b.cizilen[0].get("prompt"), "kahramanın portresi aynı kalır");
  assert.match(b.cizilen[5].get("prompt"), /brass bell/);
});

/** Sitenin kurucu oturumuyla istek; resim ucu ham yanıt döndürür. */
async function siteyle(b) {
  const ac = (uc, veri, oturum) => worker.fetch(new Request(`https://w/site/api/${uc}`, { method: veri ? "POST" : "GET", headers: oturum ? { "X-Site": "1", Cookie: `__Host-oturum=${oturum}` } : {}, body: veri && JSON.stringify(veri) }), b.env, {});
  const oturum = (await ac("giris", { kod: (await kurucuBaglantisi(b.env)).split("#giris=")[1] })).headers.get("set-cookie").match(/oturum=([^;]+)/)[1];
  return { ham: (uc) => ac(uc, null, oturum), istek: async (uc, veri) => (await ac(uc, veri, oturum)).json() };
}

test("site: sahneler podsuz çizilir, resim sitede açılır, albüm Telegram'da bir kez durur ve ikisi aynı kaydı kullanır", async () => {
  const b = kur({ inen: { f2: "bir", f4: "iki", f6: "uc" } });
  const s = await siteyle(b);
  assert.deepEqual((await s.istek("is?id=a1")).onizleme.kareler, []);
  assert.equal((await s.ham("kare?id=a1&n=0")).status, 404);
  const r = await s.istek("onizle", { id: "a1" });
  assert.ok(r.ok && r.yazim && /çiziliyor/.test(r.mesaj), JSON.stringify(r));
  assert.ok(!(await s.istek("onizle", { id: "a1" })).ok, "ikinci dokunuş ikinci çizim başlatmaz");
  assert.equal((await s.istek("durum")).yazimlar[0].cizim, true);
  await b.env.YAZAR.calistir();
  const [y] = (await s.istek("durum")).yazimlar;
  assert.deepEqual([y.sonuc.ok, y.sonuc.id, y.sonuc.mesaj], [true, "a1", "Sahneler çizildi."]);
  assert.deepEqual([b.cizilen.length, b.album().length, b.metin()], [4, 1, ""], "sohbete yalnız albüm düşer");
  const { onizleme } = await s.istek("is?id=a1");
  assert.deepEqual([onizleme.kareler.map((x) => x.n), onizleme.eksik, onizleme.izler.length], [[0, 1, 2], false, 3]);
  const kareler = b.json("onizleme:a1").kareler;
  b.env.CHAT_MEMORY.put("onizleme:a1", JSON.stringify({ ...b.json("onizleme:a1"), kareler: kareler.map((x, i) => ({ ...x, kimlik: `f${2 * i + 2}` })) }));
  const kare = await s.ham("kare?id=a1&n=2");
  assert.deepEqual([kare.status, kare.headers.get("content-type"), await kare.text()], [200, "image/jpeg", "uc"]);
  for (const n of ["", "9", "-1", "x"]) assert.equal((await s.ham(`kare?id=a1&n=${n}`)).status, 404, n);
  await b.kos("/onizle a1");
  assert.equal(b.cizilen.length, 4, "Telegram aynı resimleri kullanır");
  // Sahnenin sözü aynı kalsa da yeniden çizilen resmin izi değişir: sayfa sakladığı eski resmi göstermez.
  b.store.set("uret_kuyruk", JSON.stringify([{ ...b.json("uret_kuyruk")[0], yayin_turu: "video" }]));
  assert.deepEqual((await s.istek("is?id=a1")).onizleme.kareler, [], "biçim değişince eski resim geçmez");
  await s.istek("onizle", { id: "a1" });
  await b.env.YAZAR.calistir();
  const yeni = (await s.istek("is?id=a1")).onizleme;
  assert.deepEqual(yeni.izler, onizleme.izler);
  assert.ok(yeni.kareler.length === 3 && yeni.kareler.every((x, i) => x.iz && x.iz !== onizleme.kareler[i].iz));
});

test("site: çizilemeyen iş yazara gitmez, nedeni söylenir", async () => {
  const gun = new Date().toISOString().slice(0, 10);
  const b = kur({ kuyruk: [is("a1"), is("h1", 3, { hazir_video: true })], kv: { onizleme_gun: { gun, n: 16 } } });
  const s = await siteyle(b);
  assert.match((await s.istek("onizle", { id: "a1" })).mesaj, /hakkı doldu/);
  assert.match((await s.istek("onizle", { id: "yok" })).mesaj, /kuyrukta değil/);
  assert.equal((await s.istek("onizle", { id: "h1" })).ok, false);
  assert.equal((await s.istek("is?id=h1")).onizleme, null);
  assert.equal(b.cizilen.length, 0);
});

test("site: tek sahne değişir, resmi gerçek bot anahtarıyla gider, sohbete yazı düşmez; eskimiş sayfa dokunamaz", async () => {
  const { b, kareler } = canli({ foto: { dosya: "buyuk", kucuk: "orta", ad: "Pamuk", tanim: "beyaz kedi" } }, { inen: { orta: "fotograf" } });
  const s = await siteyle(b);
  const { izler } = (await s.istek("is?id=a1")).onizleme;
  for (const [veri, neden] of [[{ n: 1, iz: izler[1], metin: " " }, /Boş/], [{ n: 1, iz: izler[1], metin: "/sil" }, /işaretiyle/], [{ n: 7, iz: "", metin: "gece" }, /Bu sahne yok/], [{ n: "1", iz: izler[1], metin: "gece" }, /Bu sahne yok/]])
    assert.match((await s.istek("sahne", { id: "a1", ...veri })).mesaj, neden);
  const degis = async (iz) => {
    assert.ok((await s.istek("sahne", { id: "a1", n: 1, iz, metin: "zincir yerine çan çıkarsın" })).yazim);
    await b.env.YAZAR.calistir();
    return (await s.istek("durum")).yazimlar[0].sonuc;
  };
  for (const iz of ["eski", undefined]) assert.ok(!(await degis(iz)).ok);
  assert.deepEqual([b.cizilen.length, b.json("uret_kuyruk")[0].sahne_promptlari], [0, kareler]);
  const sonuc = await degis(izler[1]);
  assert.deepEqual([sonuc.ok, sonuc.id, sonuc.mesaj], [true, "a1", "2. sahne değişti, öteki sahneler aynı."]);
  const yeni = b.json("uret_kuyruk")[0].sahne_promptlari;
  assert.match(yeni[1], /brass bell/);
  assert.deepEqual([yeni[0], yeni[2]], [kareler[0], kareler[2]]);
  assert.ok(b.cizilen.length === 2 && b.cizilen[0].get("input_image_0"), "portre Mert'in fotoğrafına bakar");
  assert.deepEqual([b.album().length, b.tg.filter((m) => m.text).length], [1, 0]);
});
