// Ürün tanıtımı: yalnız Mert'in yazdığı bilgi söylenmeli, uydurma iddia videoya girmemeli, ürün fotoğrafından çizilmeli, reklam olduğu yazılmalı.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { sayiOku, siraOku, sozeCevir, tanitimMi, urunuCoz, uydurulan } from "../video/telegram/tanitim.js";
import { nesneTaklit } from "./nesne_taklit.mjs";

const { default: worker, SenaryoYazari, OrtakDeger } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const TARIF = "A small round amber glass jar with a matte black screw lid and a cream paper label with a thin gold border around a green leaf mark";
const URUN = { insan: false, bilinen: "", kahraman: true, tur: "esya", cins: "jar", karakter: TARIF, tanim: "siyah kapaklı kehribar kavanoz", ad: "Mira" };
const BILGI = "Mira el kremi, içinde zeytinyağı var, kuru elleri yumuşatır, 149 TL, mira.com";
const gorsel = (i) => `${["Morning light slides across the jar", "A single hand twists the lid open and lifts it from the jar", "Steam from a cup drifts behind the jar"][i % 3]} on the wooden table, number ${["one", "two", "three", "four", "five", "six"][i]} of the set. ` + "The amber glass glows warmly while tiny water drops roll down the smooth curved side of the jar and the linen cloth moves in the draft. ".repeat(3) + "Macro shot, slow push-in.";
const METIN = {
  baslik: "Kuru Ellere Zeytinyağlı Mira El Kremi", kapak: "KURU ELLERE", hashtagler: ["elkremi", "bakım"], anlatici: "huzur",
  aciklama: "Mira el kremi içindeki zeytinyağıyla kuru elleri yumuşatır. Bağlantı aşağıda.", ilk_yorum: "Kışın elleriniz de kuruyor mu?",
  dunya: "A rustic wooden kitchen table beside a bright window on a winter morning with a folded linen cloth, a white ceramic cup and a small olive branch",
};
const sozlu = (sozler, ek = {}) => ({ ...METIN, ...ek, sahneler: sozler.map((seslendirme, i) => ({ seslendirme, prompt: gorsel(i) })) });
const SOZLER = ["Kışın ellerin bulaşıktan sonra çatlıyor mu?", "Mira el kremi, içindeki zeytinyağıyla kuru elleri yumuşatır.", "Mira şimdi 149 TL, bağlantısı açıklamada bekliyor."];

function kur({ gor = URUN, yaz = () => sozlu(SOZLER), denet = () => ({ sorunlar: [] }), kv = {} } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], sorulan = [], bakilan = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  env.YAZAR = nesneTaklit(SenaryoYazari, env);
  env.ORTAK = nesneTaklit(OrtakDeger, env);
  const b = { store, tg, sorulan, bakilan, gor, yaz, denet };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("/file/bot")) return new Response("\xff\xd8\xffresim");
    if (url.includes("api.telegram.org")) {
      const m = { metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") };
      tg.push(m);
      return Response.json(m.metod === "getFile" ? { ok: true, result: { file_path: `photos/${m.file_id}` } } : { ok: true, result: { message_id: 900 } });
    }
    if (url.includes("groq.com")) {
      const g = JSON.parse(init.body), icerik = g.messages.at(-1).content;
      const de = (x) => Response.json({ choices: [{ message: { content: typeof x === "string" ? x : JSON.stringify(x) } }] });
      if (Array.isArray(icerik)) { bakilan.push(icerik[0].text); return de(b.gor); }
      const metin = g.messages.map((m) => m.content).join("\n");
      sorulan.push(metin);
      return de((/Reklam denetçisisin/.test(metin) ? b.denet(metin) : b.yaz(metin, sorulan.length)) ?? "yok");
    }
    return Response.json({ ok: true });
  };
  const yolla = async (govde) => {
    const p = [];
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => p.push(x) });
    await Promise.all(p);
    await env.YAZAR.calistir();
  };
  const kimden = { from: { id: 42 }, chat: { id: 42 } };
  return Object.assign(b, {
    foto: (caption, istem) => yolla({ update_id: Math.random(), message: { message_id: 8, caption, photo: [{ file_id: "orta320", width: 320, height: 240 }, { file_id: "buyuk1280", width: 1280, height: 960 }], ...kimden, ...(istem ? { reply_to_message: { text: istem, from: { is_bot: true } } } : {}) } }),
    yanitla: (text, istem) => yolla({ update_id: Math.random(), message: { message_id: 8, text, ...kimden, reply_to_message: { text: istem, from: { is_bot: true } } } }),
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    son: () => tg.filter((m) => m.text).at(-1),
    tus: (ad) => tg.filter((m) => m.text).at(-1).reply_markup?.inline_keyboard?.flat().find((t) => t.text.includes(ad))?.callback_data,
    json: (k) => JSON.parse(store.get(k) || "null"),
    kuyruk: async () => (await (await worker.fetch(new Request("https://w/kuyruk_api", { headers: { "x-mert-key": "K" } }), env, {})).json()).queue,
  });
}
const urunIstemi = async (b) => { await b.dokun("/tanitim ekle"); return b.son().text; };

test("fotoğraf ve bilgisi tek mesajda gelince tanıtım kuyruğa girer: ürün fotoğrafından, sözler Mert'in yazdığından", async () => {
  const b = kur();
  await b.foto(BILGI, await urunIstemi(b));
  const [is] = await b.kuyruk();
  assert.ok(is, b.son().text);
  assert.deepEqual(is.foto, { dosya: "buyuk1280", kucuk: "orta320", ad: "Mira", tanim: "siyah kapaklı kehribar kavanoz", tanitim: { bilgi: BILGI } });
  assert.equal(is.karakter, TARIF);
  assert.equal(is.tarz, "tanitim");
  assert.equal(is.elle, true, "kendiliğinden yeniden yazılmaz");
  assert.equal(is.konusanlar, undefined);
  assert.equal(is.sahneler, is.seslendirmeler.length);
  assert.ok(is.sahneler >= 3 && is.sure === is.sahneler * 5);
  assert.ok(is.seslendirmeler.includes("Mira şimdi yüz kırk dokuz lira, bağlantısı açıklamada bekliyor."), is.seslendirmeler.join("|"));
  for (const x of is.sahne_promptlari) assert.ok(x.startsWith(TARIF) && /product commercial/.test(x), x);
  assert.match(is.aciklama, /🛒 https:\/\/mira\.com\n\nReklam: Bu video bir ürün tanıtımıdır\.$/);
  assert.match(is.ilk_yorum, /🛒 https:\/\/mira\.com$/);
  assert.match(b.son().text, /KUYRUĞA EKLENDİ[\s\S]*🛍 Ürün: Mira/);
  assert.doesNotMatch(b.son().text, /⚠️/);
  assert.equal(b.json("urunler")[0].bilgi, BILGI);
});

test("bilgi yazılmadan tanıtım başlamaz, sorulunca yazılan yanıtla sürer", async () => {
  const b = kur();
  await b.foto("Bunun reklamını yap");
  assert.match(b.son().text, /^✍️ ÜRÜN BİLGİSİ • #\w+\nÜrünün adı ne/);
  assert.equal(b.bakilan.length, 0);
  const istem = b.son().text;
  await b.yanitla("krem", istem);
  assert.match(b.son().text, /^✍️ ÜRÜN BİLGİSİ/);
  await b.yanitla(BILGI, istem);
  assert.equal((await b.kuyruk()).length, 1);
  assert.match(b.sorulan[0], /zeytinyağı var, kuru elleri yumuşatır/);
});

test("uydurma sayı, indirim, müşteri sözü ve marka adı videoya girmez; ikinci denemede ne olduğu söylenir", async () => {
  const kotu = [...SOZLER.slice(0, 2), "Bugün yüzde 50 indirimle kapında, sakın kaçırma!"];
  const b = kur({ yaz: (m) => (/uydurmaydı/.test(m) ? sozlu(SOZLER) : sozlu(kotu)) });
  await b.foto(BILGI, await urunIstemi(b));
  assert.equal((await b.kuyruk()).length, 1);
  assert.ok(!JSON.stringify(await b.kuyruk()).includes("indirim"));
  assert.match(b.sorulan.find((x) => /uydurmaydı/.test(x)), /şunlar uydurmaydı, yazma: 50/);
  const c = kur({ yaz: () => sozlu(kotu) });
  await c.foto(BILGI, await urunIstemi(c));
  assert.equal((await c.kuyruk()).length, 0);
  assert.match(c.son().text, /kuyruğa EKLENMEDİ/);
  assert.equal(c.json("urunler").length, 1, "yazılan bilgi kaybolmaz");
  c.yaz = () => sozlu(SOZLER);
  await c.dokun(c.tus("Tekrar Dene"));
  assert.equal((await c.kuyruk()).length, 1);
});

test("denetçinin bulduğu iddia bilgiye dayanan sözle değişir, düzeltme de uydurmaysa baştan yazılır", async () => {
  const lekeli = [SOZLER[0], "Mira el kremi iz bırakmadan saniyede emilir.", SOZLER[2]];
  const bulur = (yeni) => (m) => (/saniyede emilir/.test(m) ? { sorunlar: [{ alan: "soz2", uydurma: "iz bırakmadan saniyede emilir", yeni }] } : { sorunlar: [] });
  const b = kur({ yaz: () => sozlu(lekeli), denet: bulur(SOZLER[1]) });
  await b.foto(BILGI, await urunIstemi(b));
  assert.equal((await b.kuyruk())[0].seslendirmeler[1], SOZLER[1]);
  const c = kur({ yaz: (m) => sozlu(/uydurmaydı/.test(m) ? SOZLER : lekeli), denet: bulur("Mira doktorların önerdiği el kremidir.") });
  await c.foto(BILGI, await urunIstemi(c));
  assert.equal((await c.kuyruk())[0].seslendirmeler[1], SOZLER[1]);
});

test("insan görünen fotoğraf ve bilinen karakter ürün yapılmaz, 'women's bag' insan sayılmaz", async () => {
  for (const [gor, r] of [[{ ...URUN, insan: true }, /insan görünüyor/], [{ ...URUN, bilinen: "Pikachu" }, /bilinen bir çizgi film/], [{ ...URUN, kahraman: false }, /tek bir ürün seçemedim/]]) {
    const b = kur({ gor });
    await b.foto(BILGI, await urunIstemi(b));
    assert.match(b.son().text, r);
    assert.equal((await b.kuyruk()).length, 0);
    assert.equal(b.json("urunler"), null);
  }
  const tek = (x) => String(x || "").trim();
  const oku = (karakter) => urunuCoz(JSON.stringify({ ...URUN, karakter }), tek);
  assert.equal(oku("A women's brown leather handbag with two short handles, a brass buckle in the middle and white stitching along its edges").ad, "Mira");
  assert.equal(oku("A tall young woman with long brown hair, wearing a red knitted sweater with white stripes and a small silver necklace").ret, "insan");
});

test("sayılar söze çevrilir, uydurma sözcükler yakalanır", () => {
  assert.deepEqual([0, 7, 10, 100, 149, 201, 1000, 1250, 21000, 999999, 2000000].map(sayiOku), ["sıfır", "yedi", "on", "yüz", "yüz kırk dokuz", "iki yüz bir", "bin", "bin iki yüz elli", "yirmi bir bin", "dokuz yüz doksan dokuz bin dokuz yüz doksan dokuz", "iki milyon"]);
  for (const [x, y] of [["Yalnız 149 TL'ye senin.", "Yalnız yüz kırk dokuz liraya senin."], ["1.249,90 TL", "bin iki yüz kırk dokuz lira doksan kuruş"], ["₺75'ten başlar", "yetmiş beş liradan başlar"], ["%20 daha", "yüzde yirmi daha"], ["3 parça, 2,5 litre", "üç parça, iki virgül beş litre"], ["Yazı aynı kalır.", "Yazı aynı kalır."],
    ["1.5 litre su alır", "bir virgül beş litre su alır"], ["12.50 TL", "on iki lira elli kuruş"], ["1.299 TL", "bin iki yüz doksan dokuz lira"], ["12.500 adet", "on iki bin beş yüz adet"], ["1.05 kg", "bir virgül sıfır beş kg"],
    ["5. nesil işlemci", "beşinci nesil işlemci"], ["Fiyatı 5. Hemen al.", "Fiyatı beş. Hemen al."], ["3x güç", "üç kat güç"], ["10x15 cm", "on çarpı on beş cm"], ["500ml şişe", "beş yüz ml şişe"], ["2'li paket", "ikili paket"],
    ["Saat 18.30'a kadar", "Saat on sekiz otuza kadar"], ["09:00 ile 18:05 arası", "dokuz ile on sekiz sıfır beş arası"], ["249,00 TL'ye", "iki yüz kırk dokuz liraya"], ["31.12.2026 tarihine kadar", "otuz bir Aralık iki bin yirmi altı tarihine kadar"], ["7/24 destek", "yedi yirmi dört destek"]])
    assert.equal(sozeCevir(x), y);
  for (const x of ["Kremi 99 TL.", "En iyi krem bu.", "Kullanıcılar bayıldı.", "Elini Nivea gibi yumuşatır.", "Garantili sonuç verir."]) assert.ok(uydurulan(x, BILGI), x);
  for (const x of [SOZLER[0], SOZLER[1], SOZLER[2], "Kışın, Mira'nın kremi yeter."]) assert.equal(uydurulan(x, BILGI), "", x);
  assert.equal(uydurulan("Yüzde 20 indirimle", "mira, %20 indirim"), "");
  for (const [x, y] of [["Mira 249 TL", "mira 249,00 TL"], ["Mira 1299 TL", "mira 1.299 TL"], ["Mira 1,5 litre", "mira 1.5 litre"]]) assert.equal(uydurulan(x, y), "", x);
  assert.equal(uydurulan("Mira 15 litre", "mira 1.5 litre"), "15");
  assert.deepEqual([1, 2, 3, 4, 6, 9, 10, 20, 30, 40, 60, 100].map(siraOku), ["birinci", "ikinci", "üçüncü", "dördüncü", "altıncı", "dokuzuncu", "onuncu", "yirminci", "otuzuncu", "kırkıncı", "altmışıncı", "yüzüncü"]);
  const istek = (caption, reply_to_message) => tanitimMi({ caption, reply_to_message });
  for (const x of ["Bunun reklamını yap", "buna tanıtım videosu hazırlar mısın", "Reklam filmi çek"]) assert.equal(istek(x), true, x);
  for (const x of ["Bu reklam çıkıyor nasıl kapatırım", "bunun filmini yap", ""]) assert.equal(istek(x), false, x);
});

test("kayıtlı ürünün ekranı: bilgisi değişir, başkasının ürünü ücretli diye işaretlenir, silinir", async () => {
  const b = kur();
  await b.foto(BILGI, await urunIstemi(b));
  await b.dokun("/tanitim");
  await b.dokun(b.tus("Mira"));
  assert.match(b.son().text, /zeytinyağı var[\s\S]*Kendi ürünün/);
  await b.dokun(b.tus("Başkasının"));
  assert.match(b.son().text, /ücretli tanıtım diye bildirilir/);
  await b.dokun(b.tus("Bilgisini"));
  await b.yanitla("Mira el kremi artık lavantalı, kuru elleri yumuşatır, 149 TL", b.son().text);
  assert.match(b.son().text, /Bilgisi değişti[\s\S]*lavantalı/);
  await b.dokun(b.tus("Tanıtım Videosu Yap"));
  const is = (await b.kuyruk()).at(-1);
  assert.equal(is.foto.tanitim.reklam, true);
  assert.match(is.aciklama, /Reklam: Bu video ücretli iş birliğidir\.$/);
  assert.equal(b.bakilan.length, 1, "ürüne bir kez bakılır");
  const id = b.json("urunler")[0].id;
  await b.dokun(`/tanitim sil ${id}`);
  await b.dokun(b.tus("Evet, Sil"));
  assert.deepEqual(b.json("urunler"), []);
});

test("kuyruktaki tanıtım yeniden yazılınca yine tanıtım olur, devamı yazılmaz", async () => {
  const b = kur();
  await b.foto(BILGI, await urunIstemi(b));
  const [is] = await b.kuyruk();
  b.yaz = () => sozlu([SOZLER[0], "Zeytinyağlı Mira el kremi kuru elleri hemen yumuşatır.", SOZLER[2]]);
  await b.dokun(`/uret_yenile ${is.id}`);
  const [yeni] = await b.kuyruk();
  assert.match(yeni.seslendirmeler[1], /hemen yumuşatır/);
  assert.deepEqual(yeni.foto, is.foto);
  assert.match(yeni.aciklama, /ürün tanıtımıdır/);
  b.store.set(`is_yedek:${is.id}`, JSON.stringify(yeni));
  await b.dokun(`/devam ${is.id}`);
  assert.match(b.son().text, /devamı olmaz/);
});
