// Dizi modu, altyazı stili ve kapak: gerçek Worker girişi, sahte Telegram/YouTube/Groq.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { bolumNotu, diziKonusu, diziUygula, kisileriSabitle, yasayanBolumler } from "../video/telegram/dizi.js";
import { ALTYAZILAR, kapakZamanlayici } from "../video/telegram/gorunum.js";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { podAcan, runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker, SenaryoYazari, OrtakDeger } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const ROBOT = "A small round brushed-copper robot with one glowing amber eye, a dented left shoulder and a frayed red wool scarf";
const BASKA = "A tall thin silver robot with two blue square eyes, a long antenna, polished chrome plates and a tiny green backpack";
const VID = "abcdefghijk";
const JPG = Buffer.from("kapakresmi").toString("base64");
const paket = (ek = {}) => ({
  tarz: "pixar", baslik: "Işıklı Kapının Ardında Ne Var?", kapak: "Kapı Açılıyor!", aciklama: "Sisli ormanda yürüyen küçük robot ışık saçan bir kapı bulur. Sizce ardında ne var?", hashtagler: ["orman", "robot"], ilk_yorum: "Siz olsanız ne yapardınız?",
  karakter: ROBOT, dunya: "A misty pine forest with one round moss-covered stone door taller than a man, warm amber light and deep green shadows", anlatici: "masal",
  kurgu: { amac: "kapıya ulaşmak", engel: "sis büyüyor", donus: "kapı açılır", final: "içeri girer" },
  sahneler: [1, 2, 3].map((i) => ({ seslendirme: `Oysa bu ${i}. sahnede anlatıcının cümlesi hikâyeyi hiç durmadan bir sonrakine taşır!`, prompt: `It leaps number ${i} through a foggy pine forest while lantern light rolls over wet leaves and drifting mist.` })),
  ...ek,
});
const FIKIR = "Küçük bakır robot sisli ormanda kaybolan fenerini bulmak için yuvarlanan taşlardan kaçarak koşar";

function kur({ kv = {}, senaryo = () => paket(), plan = () => ({ fikir: FIKIR, ad: "Bakır Kalp", tarz: "pixar" }), islendi = "succeeded", kapakYaniti = { items: [{}] } } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const k = { tg: [], ai: [], istek: [], runpod: [], kapak: [] };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: {
      get: async (a, o) => { const v = store.get(a) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (a, v) => void store.set(a, v),
      delete: async (a) => void store.delete(a),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const j = (x) => Response.json(x);
    if (url.includes("api.telegram.org")) {
      const m = { metod: url.split("/").pop(), ...(init.body instanceof FormData ? Object.fromEntries(init.body) : JSON.parse(init.body)) };
      k.tg.push(m);
      if (m.text) assert.ok(m.text.length <= 4096 && !/undefined|NaN|\[object|\bnull\b/.test(m.text), m.text);
      for (const d of m.reply_markup?.inline_keyboard?.flat() || []) if (d.callback_data) assert.ok(Buffer.byteLength(d.callback_data) <= 64, d.callback_data);
      return j({ ok: true, result: { message_id: 900 } });
    }
    if (url.includes("runpod.io")) return runpodTaklit(url, init, k.runpod);
    if (url.includes("groq.com")) {
      const [s, u] = JSON.parse(init.body).messages.map((m) => m.content);
      k.ai.push(u);
      k.istek.push(JSON.parse(init.body));
      if (s.startsWith("Sen Mert'in Telegram botundaki")) return j({ choices: [{ message: { tool_calls: [{ id: "c", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler: b.islemler }) } }] } }] });
      const c = /dizi videolar yazan/.test(s) ? plan(u) : senaryo(u);
      return j({ choices: [{ message: { content: c ? JSON.stringify(c) : "bozuk{" } }] });
    }
    if (url.includes("oauth2.googleapis")) return j({ access_token: "tok" });
    if (url.includes("part=processingDetails")) return j({ items: islendi ? [{ id: VID, processingDetails: { processingStatus: islendi } }] : [] });
    if (url.includes("thumbnails/set")) { k.kapak.push([url, Buffer.from(init.body).toString()]); return j(kapakYaniti); }
    throw new Error("beklenmeyen istek: " + url);
  };
  const gonder = async (u) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(u) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const b = {
    env, store, k,
    dokun: (data, mesaj = 7) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: mesaj, chat: { id: 42 } } } }),
    yaz: (text, istem) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 }, ...(istem ? { reply_to_message: { text: istem } } : {}) } }),
    bildir: (g) => worker.fetch(new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": "K" }, body: JSON.stringify(g) }), env),
    json: (a) => JSON.parse(store.get(a) || "null"),
    son: () => k.tg.filter((m) => m.text).at(-1),
    tuslar: () => (k.tg.filter((m) => m.text).at(-1).reply_markup?.inline_keyboard || []).flat().map((d) => d.callback_data),
    podsuz: () => !k.runpod.some(podAcan),
  };
  b.ortam = {
    env, chatId: "42",
    a: { kvGet: async (_, a, v = null, t = "text") => (await env.CHAT_MEMORY.get(a, { type: t })) ?? v, ytAccessToken: async () => "tok", tgCall: async (_, metod, veri) => void k.tg.push({ metod, ...veri }) },
  };
  return b;
}
const uretildi = (is, ek = {}) => ({ id: is.id, baslik: is.baslik, durum: "yayinda", videoId: VID, ts: Date.now(), dizi: { id: is.dizi.id, bolum: is.dizi.bolum }, ...ek });

test("dizi: ikinci bölüm aynı kahraman, aynı anlatıcı ve önceki olayla yazılır", async () => {
  const b = kur({ senaryo: () => paket(b.json("diziler") ? { karakter: BASKA, anlatici: "korku" } : {}) });
  await b.dokun("/dizi_yeni");
  const [ilk] = b.json("uret_kuyruk");
  assert.deepEqual([ilk.dizi.bolum, ilk.dizi.ad, ilk.dizi.karakter, ilk.anlatici, ilk.kapak, ilk.altyazi], [1, "Bakır Kalp", ROBOT, "masal", "Kapı Açılıyor!", "oto"]);
  assert.match(ilk.baslik, / \| Bölüm 1$/);
  await b.dokun(b.tuslar().find((x) => x.startsWith("/dizi_bolum")));
  const iki = b.json("uret_kuyruk")[1];
  assert.deepEqual([iki.dizi.id, iki.dizi.bolum, iki.dizi.karakter, iki.anlatici, iki.tarz], [ilk.dizi.id, 2, ROBOT, "masal", "pixar"]);
  assert.ok(iki.sahne_promptlari.every((p) => p.startsWith(`${ROBOT}. `)), iki.sahne_promptlari[0]);
  assert.ok(b.k.ai.some((u) => u.includes("2. bölümü") && u.includes(ilk.seslendirmeler[0])));
  assert.deepEqual(b.json("diziler")[0].bolumler.map((x) => x.no), [1, 2]);
  await b.dokun(`/dizi_ac ${ilk.dizi.id}`);
  assert.match(b.son().text, /⏳ 2\./);
  assert.ok(b.podsuz());
});

test("dizi: aynı bölüm iki mesajdan istenirse bir kez yazılır; yazılırken başka yoldan eklendiyse ikincisi kuyruğa girmez", async () => {
  const b = kur();
  await b.dokun("/dizi_yeni");
  const { id } = b.json("diziler")[0];
  b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
  b.env.ORTAK = nesneTaklit(OrtakDeger, b.env);
  await b.dokun(`/dizi_bolum ${id}`);
  await b.dokun(`/dizi_bolum ${id}`); // aynı mesajda "yazılıyor" zaten duruyor
  assert.ok(!b.k.tg.some((m) => /zaten yazılıyor/.test(m.text)));
  await b.dokun(`/dizi_bolum ${id}`, 8);
  assert.match(b.son().text, /zaten yazılıyor/);
  assert.equal(b.env.YAZAR.bekleyen(), 1);
  await b.env.YAZAR.calistir();
  assert.deepEqual(b.json("uret_kuyruk").map((x) => x.dizi.bolum), [1, 2]);
  await b.dokun(`/dizi_bolum ${id}`, 8); // bitince sıradaki bölüm istenebilir
  assert.equal(b.env.YAZAR.bekleyen(), 1);

  const c = kur({ senaryo: () => {
    const [ilk, iki] = c.json("uret_kuyruk") || [];
    if (ilk && !iki) c.store.set("uret_kuyruk", JSON.stringify([ilk, { ...ilk, id: "site2", baslik: "Siteden | Bölüm 2", dizi: { ...ilk.dizi, bolum: 2 } }]));
    return paket();
  } });
  await c.dokun("/dizi_yeni");
  await c.dokun(`/dizi_bolum ${c.json("diziler")[0].id}`);
  assert.deepEqual(c.json("uret_kuyruk").map((x) => x.dizi.bolum), [1, 2]);
  assert.match(c.son().text, /2\. bölümü yazıldı, ikincisi kuyruğa EKLENMEDİ/);
  assert.deepEqual(c.tuslar().slice(0, 2), ["/is site2", `/dizi_bolum ${c.json("diziler")[0].id}`]);
});

// ───────── Bölümler arası yer, vakit ve kişi ─────────
const LIMAN = "A small stone harbor at night, wet black cobblestones, one tall iron lamp dark and unlit, thin fog over calm black water, deep blue palette";
const BEKCI = "the old keeper, a seventy-year-old man with a short white beard, a dark green wool coat and a round felt hat";
const sahne = (eylem, ek = {}) => `${ROBOT}. ${ek.yer || LIMAN}. ${ek.kisi === undefined ? "" : `Second character: ${ek.kisi}. `}${eylem} Mist rolls past. The camera tracks low. Style.`;
const LIMAN_ISI = {
  karakter: ROBOT, konu: "x", seslendirmeler: ["Robot limanda fenerini arıyor.", "Yaşlı bekçi ona anahtarı uzatıyor.", "Fener sonunda yanıyor ama deniz birden çekiliyor."],
  sahne_promptlari: [sahne("It runs along the pier."), sahne("It climbs the lamp.", { kisi: BEKCI }), sahne("It turns the brass wheel.", { yer: "Inside the lamp room, brass rails, at night" })],
};

test("konusuz dizi: planı önce Cloudflare modeli kurar, her seferinde başka ilham alır, eski konuyu tekrarlayan plan geçmez", async () => {
  const yeni = { fikir: "Yaşlı bir saat ustası öğle vakti yanardağın eteğindeki köyde sönen kule saatini kurmak için dişlileri sırtında taşır", ad: "Kule", tarz: "sinematik" };
  const b = kur({ kv: { konu_gecmisi: [FIKIR] }, plan: () => yeni });
  const cf = [];
  b.env.AI = { run: async (model, g) => { cf.push([model, g.messages[1].content]); return { choices: [{ message: { content: JSON.stringify({ fikir: FIKIR, ad: "Bakır Kalp", tarz: "pixar" }) } }] }; } };
  await b.dokun("/dizi_yeni");
  assert.match(cf[0][0], /gemma/);
  assert.match(cf[0][1], /Olay iskeleti: .+ Vakit: \S+.* İlham \(aynen kullanma\): .+\nŞu eski konulara benzemesin:\nKüçük bakır robot/);
  assert.equal(b.k.istek[0].model, "qwen/qwen3.8-27b", "tekrar eden planı sıradaki model yeniler");
  assert.match(b.json("uret_kuyruk")[0].konu, /^Yaşlı bir saat ustası/);
  await b.dokun("/dizi_yeni Bir balıkçı fırtınada kopan sandalını kurtarır");
  assert.doesNotMatch(cf.at(-1)[1], /İlham|benzemesin/, "Mert konu verdiyse ilham karışmaz");
  const c = kur({ kv: { diziler: [{ id: "d1", ad: "Bakır Kalp", tarz: "pixar", karakter: ROBOT, anlatici: "masal", bolumler: [] }] } });
  await c.dokun("/dizi_bolum d1");
  assert.ok(c.k.ai[0].includes(ROBOT) && !c.k.ai[0].includes("İlham"), "kahramanı kayıtlı diziye başka kahramanın ilhamı gitmez");
});

test("bölüm notu: olay, bittiği görüntü, mekân ve ikinci kişi sahne metinlerinden çıkar", () => {
  const n = bolumNotu(LIMAN_ISI);
  assert.deepEqual(n, {
    ozet: LIMAN_ISI.seslendirmeler.join(" "), dunya: LIMAN, kisiler: [{ ad: "old keeper", tarif: BEKCI }], esyalar: [],
    son: "Inside the lamp room, brass rails, at night. It turns the brass wheel.",
  });
  assert.equal(bolumNotu({ ...LIMAN_ISI, dunya: "A dark pier" }).dunya, "A dark pier");
  // Elle baştan yazılmış sahneler ve düz metinli eski kayıt uydurma bilgi üretmez.
  assert.deepEqual(bolumNotu({ konu: "Kayıp fener", sahne_promptlari: ["bambaşka", "metin"] }, ROBOT), { ozet: "Kayıp fener", son: "", dunya: "", kisiler: [], esyalar: [] });
  // Uzun bölümde olayı kuran cümle ile bittiği an kalır.
  const uzun = bolumNotu({ seslendirmeler: Array.from({ length: 6 }, (_, i) => `Cümle ${i} ${"uzunca bir anlatım ".repeat(4).trim()}.`) }).ozet;
  assert.ok(uzun.startsWith("Cümle 0") && uzun.includes("Cümle 5") && uzun.length <= 340, uzun);
});

test("ikinci bölüm yeri, vakti, son görüntüyü ve öteki kişiyi bilir; dönen kişinin tarifi değişmez", async () => {
  const GENC = "a young man with red hair and a bright yellow raincoat, long nose and thin glasses";
  const kv = { diziler: [{ id: "d1", ad: "Bakır Kalp", tarz: "pixar", karakter: ROBOT, anlatici: "masal", bolumler: [{ no: 1, id: "e1", baslik: "Fener | Bölüm 1", ozet: "eski özet", ts: 1 }] }], uret_kuyruk: [{ ...LIMAN_ISI, id: "e1", baslik: "Fener | Bölüm 1", dizi: { id: "d1", ad: "Bakır Kalp", bolum: 1, karakter: ROBOT, anlatici: "masal" } }] };
  const plan = (vakit) => () => ({ fikir: FIKIR, vakit, gecis: "ertesi sabah, aynı rıhtımda" });
  const b = kur({ kv, plan: plan("Gündüz"), senaryo: () => paket({ ikinci: { ad: "old keeper", tarif: GENC }, dunya: LIMAN.replace("at night", "in soft morning daylight") }) });
  await b.dokun("/dizi_bolum d1");
  const [planIstegi, senaryo] = [b.k.istek[0], b.k.istek.find((x) => x.messages[1].content.includes('"sahneler"'))];
  assert.notEqual(planIstegi.model, senaryo.model); // plan, senaryonun dakikalık hakkını yemez
  for (const x of [planIstegi, senaryo]) for (const y of [LIMAN, BEKCI, "It turns the brass wheel.", "deniz birden çekiliyor"]) assert.ok(x.messages[1].content.includes(y), y);
  assert.ok(senaryo.messages[1].content.includes('ertesi sabah, aynı rıhtımda; vakit gündüz (dunya alanında "in daylight")'));
  assert.ok(senaryo.messages[1].content.includes('anlatıcı sesi hep "masal"'));
  const is = b.json("uret_kuyruk")[1];
  assert.match(is.dizi.gecis, /ertesi sabah/);
  assert.ok(!/vakti plana/.test(b.son().text));
  assert.ok(!b.json("diziler")[0].bolumler[0].ozet.includes("eski özet"));
  // Yeniden yazılırken de önceki bölümün güncel notları gider.
  b.k.istek.length = 0;
  await b.dokun(`/uret_yenile ${is.id}`);
  assert.ok(b.k.istek[0].messages[1].content.includes(LIMAN) && b.k.istek[0].messages[1].content.includes("ertesi sabah"));

  const c = kur({ kv, plan: plan("gece"), senaryo: () => paket({ dunya: LIMAN.replace("at night", "in soft morning daylight") }) });
  await c.dokun("/dizi_bolum d1");
  assert.match(c.son().text, /vakti plana uymuyor \(gece/);
});

test("dönen ikinci kişi ilk tarifiyle, yeni kişi kendi tarifiyle kalır; sınırı aşan değişiklik yapılmaz", () => {
  const kisiler = [{ ad: "old keeper", tarif: BEKCI }];
  const is = { sahne_promptlari: [sahne("It waves.", { kisi: "the Old Keeper, a bald man in a $& red shirt" }), sahne("It runs.", { kisi: "the girl, a child in a blue dress" }), sahne("It stops.")] };
  const yeni = kisileriSabitle(is, kisiler);
  assert.deepEqual(yeni.sahne_promptlari, [sahne("It waves.", { kisi: BEKCI }), is.sahne_promptlari[1], is.sahne_promptlari[2]]);
  assert.equal(yeni.prompt, yeni.sahne_promptlari.join(" ||| "));
  const uzun = { sahne_promptlari: [sahne("x".repeat(1400), { kisi: "the old keeper, a man" })] };
  assert.deepEqual(kisileriSabitle(uzun, kisiler).sahne_promptlari, uzun.sahne_promptlari);
  assert.equal(diziUygula({ ...is, baslik: "B", aciklama: "A" }, { id: "d", ad: "A", bolum: 2, karakter: ROBOT, kisiler }).sahne_promptlari[0], yeni.sahne_promptlari[0]);
});

test("dönen kişi ve eşya yakın planda da sahnedeki tarifiyle kalır; birine sığmayan tarif hiçbirine yazılmaz", () => {
  const KART = "the bank card, a scratched blue plastic card with a small silver chip";
  const taninan = [{ ad: "bank card", tarif: KART }];
  const yakin = (tarif) => `Key object: ${tarif}. The card spins on the wet floor. Macro insert shot of the bank card, eye-level. Style.`;
  const is = { sahne_promptlari: [sahne("Key object: the bank card, a red plastic card. It runs."), sahne("It stops.")], ara_cekimler: [{ sahne: 1, prompt: yakin("the bank card, a red plastic card") }] };
  const yeni = kisileriSabitle(is, taninan);
  assert.equal(yeni.sahne_promptlari[0], sahne(`Key object: ${KART}. It runs.`));
  assert.deepEqual(yeni.ara_cekimler, [{ sahne: 1, prompt: yakin(KART) }]);
  // Tek sahneye sığmasa bile bütün videoda tek tarif kalır.
  const dolu = { ...is, sahne_promptlari: [is.sahne_promptlari[0], sahne(`Key object: the bank card, a red plastic card. ${"x".repeat(1390)}`)] };
  assert.ok(dolu.sahne_promptlari[1].length < 1750);
  const ayni = kisileriSabitle(dolu, taninan);
  assert.deepEqual([ayni.sahne_promptlari, ayni.ara_cekimler], [dolu.sahne_promptlari, dolu.ara_cekimler]);
  assert.ok(!("ara_cekimler" in kisileriSabitle({ sahne_promptlari: ["x"] }, taninan)));
});

test("dönen ana eşya bölümden bölüme aynı tarifle çizilir, eşya eylem sayılmaz", async () => {
  const FENER = "the storm lantern, a palm-sized brass lantern with a cracked green glass chimney and a rope handle";
  const isi = { ...LIMAN_ISI, id: "e1", baslik: "Fener | Bölüm 1", dizi: { id: "d1", ad: "Bakır Kalp", bolum: 1, karakter: ROBOT, anlatici: "masal" },
    sahne_promptlari: LIMAN_ISI.sahne_promptlari.map((x) => x.replace(/(It (?:runs|climbs|turns))/, `Key object: ${FENER}. $1`)) };
  const n = bolumNotu(isi, ROBOT);
  assert.deepEqual([n.esyalar, n.kisiler, n.son], [[{ ad: "storm lantern", tarif: FENER }], [{ ad: "old keeper", tarif: BEKCI }], "Inside the lamp room, brass rails, at night. It turns the brass wheel."]);
  const b = kur({
    kv: { diziler: [{ id: "d1", ad: "Bakır Kalp", tarz: "pixar", karakter: ROBOT, anlatici: "masal", bolumler: [{ no: 1, id: "e1", baslik: "Fener | Bölüm 1", ozet: "x", ts: 1 }] }], uret_kuyruk: [isi] },
    senaryo: () => paket({ nesne: { ad: "the storm lantern", tarif: "a tall square iron lantern with clear glass and a thin red handle" }, sahneler: paket().sahneler.map((x) => ({ ...x, prompt: `${x.prompt} The storm lantern swings.` })) }),
  });
  await b.dokun("/dizi_bolum d1");
  assert.ok(b.k.istek.find((x) => x.messages[1].content.includes('"sahneler"')).messages[1].content.includes(`Ana eşyalar: "${FENER}"`));
  const yeni = b.json("uret_kuyruk")[1];
  assert.ok(yeni.sahne_promptlari.some((x) => x.includes(`Key object: ${FENER}.`)), yeni.sahne_promptlari[0]);
  assert.ok(!yeni.prompt.includes("square iron lantern"));
  assert.deepEqual(b.json("diziler")[0].bolumler.map((x) => x.esyalar[0].tarif), [FENER, FENER]);
});

test("en uzun dizi notlarında bile senaryoya yeterli yanıt payı kalır", async () => {
  const u = (n) => "uzun söz ".repeat(200).slice(0, n);
  const kisi = (ad) => ({ ad, tarif: `the ${ad}, ${u(400)}` });
  const kv = { wiz_sure: "30", diziler: [{ id: "d1", ad: "Bakır Kalp Bakır Kalp Bakır Kalp Bakır K", tarz: "pixar", karakter: ROBOT, anlatici: "sinematik", bolumler: Array.from({ length: 9 }, (_, i) => ({ no: i + 1, id: `e${i}`, baslik: u(90), ozet: u(340), son: u(240), dunya: u(420), kisiler: [kisi(`man ${i}`)], ts: 1 })) }], uret_kuyruk: [{ id: "e8" }] };
  kv.uret_kuyruk = [{ id: "e8", konu: u(500), dunya: u(900), karakter: ROBOT, seslendirmeler: Array(6).fill(u(88)), sahne_promptlari: [sahne(u(300), { kisi: `the man 8, ${u(400)}` })] }];
  const b = kur({ kv, plan: () => ({ fikir: u(400), vakit: "gece", gecis: u(200) }), senaryo: () => paket({ sahneler: Array(6).fill(paket().sahneler[0]) }) });
  await b.dokun("/dizi_bolum d1");
  const s = b.k.istek.find((x) => x.messages[1].content.includes('"sahneler"'));
  assert.ok(s.max_tokens > 3000, String(s.max_tokens));
});

test("silinen veya üretilemeyen son bölümün numarası yeniden kullanılır, üretilmişe dokunulmaz", () => {
  const d = { id: "d1", bolumler: [1, 2, 3].map((no) => ({ no, id: `b${no}`, ts: 5 })) };
  const g = (id, durum, ek = {}) => ({ id, durum, ts: 9, ...ek });
  assert.equal(yasayanBolumler(d, [], [g("b1", "yayinda")]).length, 1);
  assert.equal(yasayanBolumler(d, [{ id: "b2" }], [g("b3", "hata")]).length, 2);
  assert.equal(yasayanBolumler(d, [], [g("yeniKimlik", "onay", { dizi: { id: "d1", bolum: 3 } })]).length, 3); // yüklemesi tekrarlandı
  assert.equal(yasayanBolumler(d, [], Array.from({ length: 200 }, () => g("x", "yayinda"))).length, 3);
});

test("yeniden yazma: tek bölümlü dizide kahraman değişebilir, ikinci bölümden sonra değişemez", async () => {
  let k = ROBOT;
  const b = kur({ senaryo: () => paket({ karakter: k }) });
  await b.dokun("/dizi_yeni");
  const { id } = b.json("uret_kuyruk")[0];
  k = BASKA;
  await b.dokun(`/uret_yenile ${id}`);
  assert.deepEqual([b.json("uret_kuyruk")[0].dizi.karakter, b.json("diziler")[0].karakter], [BASKA, BASKA]);
  await b.dokun(`/dizi_bolum ${b.json("diziler")[0].id}`);
  k = ROBOT;
  await b.dokun(`/uret_yenile ${id}`);
  await b.dokun(`/uret_yenile ${b.json("uret_kuyruk")[1].id}`);
  assert.deepEqual(b.json("uret_kuyruk").map((x) => [x.dizi.bolum, x.dizi.karakter]), [[1, BASKA], [2, BASKA]]);
  assert.match(b.json("uret_kuyruk")[1].baslik, /^[^|]+ \| Bölüm 2$/);
  assert.equal(b.json("diziler")[0].bolumler.length, 2);
});

const KLON = { acik: true, secili: "s1", sesler: [{ id: "s1", ad: "Benim", soz: "Merhaba, bu ses benim.", sn: 9, ts: 1 }] };
const MUZIGIM = { secili: "m1", liste: [{ id: "m1", ad: "Şarkım", sn: 95, ts: 1, dosya: ["Audio", "X"] }] };
const okuyan = (is) => [is.anlatici_cins, is.anlatici_kayit?.ses, is.imza, is.muzik, is.muzik_kayit?.id];

test("yeniden yazılan senaryoda seçilen anlatıcı, klon ses, imza ve müzik düzeyi durur", async () => {
  const b = kur({ kv: { sesim: KLON, muzigim: MUZIGIM, wiz_cins: "erkek", wiz_muzik: "kisik", wiz_imza: "Reymantis" } });
  await b.dokun("/uret küçük robot fenerini arar");
  const [is] = b.json("uret_kuyruk");
  assert.deepEqual(okuyan(is), ["erkek", "s1", "Reymantis", "kisik", "m1"]);
  for (const a of ["sesim", "muzigim", "wiz_cins", "wiz_muzik", "wiz_imza"]) b.store.delete(a); // genel ayar sonradan değişse de iş kendininkini taşır
  await b.dokun(`/uret_yenile ${is.id}`);
  assert.deepEqual(okuyan(b.json("uret_kuyruk")[0]), ["erkek", "s1", "Reymantis", "kisik", "m1"]);
});

test("dizinin sesi ilk bölümünküdür: arada klon ses ya da cins değişse de sonraki bölümler onu taşır", async () => {
  const dene = async (once, sonra) => {
    const b = kur({ kv: once });
    await b.dokun("/dizi_yeni");
    for (const k of Object.keys(once)) b.store.delete(k);
    for (const [k, v] of Object.entries(sonra)) b.store.set(k, typeof v === "string" ? v : JSON.stringify(v));
    await b.dokun(`/dizi_bolum ${b.json("diziler")[0].id}`);
    await b.dokun(`/uret_yenile ${b.json("uret_kuyruk")[1].id}`);
    return b.json("uret_kuyruk").map((x) => okuyan(x).slice(0, 2));
  };
  assert.deepEqual(await dene({ wiz_cins: "kadin" }, { sesim: KLON, wiz_cins: "erkek" }), [["kadin", undefined], ["kadin", undefined]]);
  assert.deepEqual(await dene({}, { sesim: KLON }), [[undefined, undefined], [undefined, undefined]]);
  assert.deepEqual(await dene({ sesim: KLON }, {}), [[undefined, "s1"], [undefined, "s1"]]);
});

test("Devamını Yaz eski videoyu dizinin ilk bölümü sayar; sonraki dokunuş aynı diziyi sürdürür", async () => {
  const eski = { id: "e1", baslik: "Kayıp Fener", konu: "fener", tarz: "🧸 3D Animasyon", anlatici: "huzur", sahne_promptlari: [`${ROBOT}. A forest. It runs.`], seslendirmeler: ["Robot fenerini kaybetti."] };
  const b = kur({ kv: { "is_yedek:e1": eski, uretim_gecmis: [{ id: "e1", durum: "yayinda", ts: 1 }] }, senaryo: () => paket({ karakter: BASKA }) });
  await b.dokun("/devam e1");
  const [iki] = b.json("uret_kuyruk");
  assert.deepEqual([iki.dizi.bolum, iki.dizi.karakter, iki.anlatici, iki.tarz], [2, ROBOT, "huzur", "pixar"]);
  assert.match(iki.dizi.onceki, /Robot fenerini kaybetti/);
  b.store.set("uret_kuyruk", "[]");
  b.store.set(`is_yedek:${iki.id}`, JSON.stringify(iki));
  b.store.set("uretim_gecmis", JSON.stringify([uretildi(iki), { id: "e1", durum: "yayinda", ts: 1 }]));
  await b.dokun(`/devam ${iki.id}`);
  assert.deepEqual([b.json("uret_kuyruk")[0].dizi.bolum, b.json("diziler").length], [3, 1]);
});

test("senaryo yazılamazsa kuyruk ve dizi değişmez, Tekrar Dene aynı planla sürer", async () => {
  let bozuk = true;
  const b = kur({ senaryo: () => (bozuk ? null : paket()) });
  await b.yaz("denizden korkan küçük korsan", "📺 Yeni dizi fikri\nKahramanı anlat");
  assert.ok(!b.json("uret_kuyruk") && !b.json("diziler"));
  assert.match(b.son().text, /EKLENMEDİ/);
  bozuk = false;
  await b.dokun(b.tuslar()[0]);
  assert.equal(b.json("uret_kuyruk").length, 1);
  assert.ok(b.k.ai.some((u) => u.includes("denizden korkan küçük korsan")));
});

test("eski Tekrar Dene, arada yazılan bölümü silmez ve aynı numarayı yeniden kullanmaz", async () => {
  let bozuk = false;
  const b = kur({ senaryo: () => (bozuk ? null : paket()) });
  await b.dokun("/dizi_yeni");
  const { id } = b.json("diziler")[0];
  bozuk = true;
  await b.dokun(`/dizi_bolum ${id}`);
  const eski = b.tuslar()[0];
  assert.match(eski, /^\/dizi_yaz /);
  bozuk = false;
  await b.dokun(`/dizi_bolum ${id}`);
  await b.dokun(eski);
  assert.deepEqual(b.json("uret_kuyruk").map((x) => x.dizi.bolum), [1, 2, 3]);
  assert.deepEqual(b.json("diziler")[0].bolumler.map((x) => x.id), b.json("uret_kuyruk").map((x) => x.id));
});

test("dizi adı değişir, silme onay ister ve kuyruğa dokunmaz", async () => {
  const b = kur();
  await b.dokun("/dizi_yeni");
  const { id } = b.json("diziler")[0];
  await b.dokun(`/dizi_yazdir ad ${id}`);
  await b.yaz("Paslı Yıldız", b.k.tg.filter((m) => m.text).at(-1).text);
  assert.equal(b.json("diziler")[0].ad, "Paslı Yıldız");
  await b.dokun(`/dizi_sil ${id}`);
  assert.equal(b.json("diziler").length, 1);
  await b.dokun(`/dizi_sil ${id} evet`);
  assert.deepEqual([b.json("diziler").length, b.json("uret_kuyruk").length], [0, 1]);
});

test("uzun başlık bölüm ekiyle 95 harfi aşmaz ve ek iki kez yazılmaz", () => {
  const d = { id: "d", ad: "A", bolum: 12, karakter: "x", anlatici: "" };
  const is = diziUygula(diziUygula({ baslik: "ş".repeat(95), aciklama: "a", anlatici: "masal" }, d), d);
  assert.ok([...is.baslik].length <= 95 && is.baslik.match(/Bölüm/g).length === 1);
  assert.equal(is.anlatici, "masal");
});

test("altyazı stili: varsayılan yeni işe, kart düğmesi yalnız o işe uygulanır", async () => {
  const b = kur();
  await b.dokun("/altyazi neon");
  assert.equal(b.tuslar().filter((x) => /^\/altyazi /.test(x)).length, Object.keys(ALTYAZILAR).length);
  await b.dokun("/dizi_yeni");
  const { id, altyazi } = b.json("uret_kuyruk")[0];
  assert.equal(altyazi, "neon");
  await b.dokun(`/is_altyazi ${id}`);
  assert.ok(b.tuslar().includes(`/is_altyazi ${id} karaoke`));
  await b.dokun(`/is_altyazi ${id} karaoke`);
  await b.dokun(`/is_altyazi ${id} constructor`);
  assert.deepEqual([b.json("uret_kuyruk")[0].altyazi, b.store.get("wiz_altyazi")], ["karaoke", "neon"]);
});

test("kapak: sohbete gider, Short işlenince bir kez takılır", async () => {
  const b = kur({ islendi: "processing" });
  await b.bildir({ kapak: { videoId: VID, baslik: "Kedi", short: true, jpg: JPG } });
  assert.deepEqual([b.k.tg[0].metod, b.k.tg[0].caption, b.k.tg[0].photo.size], ["sendPhoto", "🖼 Kapak: Kedi", 10]);
  await kapakZamanlayici(b.ortam);
  assert.equal(b.k.kapak.length, 0);
  const c = kur({ kv: Object.fromEntries(b.store) });
  await kapakZamanlayici(c.ortam);
  await kapakZamanlayici(c.ortam);
  assert.deepEqual([c.k.kapak.length, c.k.kapak[0][1], c.json("kapak_bekleyen"), c.store.has(`yt_kapak:${VID}`), c.k.tg.length], [1, "kapakresmi", [], false, 0]);
  const yatay = kur();
  await yatay.bildir({ kapak: { videoId: VID, baslik: "Kedi", short: false, jpg: JPG } });
  assert.equal(yatay.json("kapak_bekleyen"), null);
});

test("kapak: üç seçenek numaralı tek resimde gelir; seçilen, video işleniyorsa beklemeye alınır, işlendiyse hemen takılır", async () => {
  const [IKI, UC] = ["ikinci", "ucuncu"].map((x) => Buffer.from(x).toString("base64")), kapak = { videoId: VID, baslik: "Kedi | Ev", short: true, jpg: JPG, pano: Buffer.from("pano").toString("base64"), oteki: [IKI, UC] };
  const b = kur({ islendi: "processing" });
  await b.bildir({ kapak });
  const tuslar = JSON.parse(b.k.tg[0].reply_markup).inline_keyboard[0];
  assert.deepEqual([b.k.tg.length, b.k.tg[0].photo.size, tuslar.map((t) => t.text)], [1, 4, ["✅ 1", "2", "3"]]);
  await b.dokun(tuslar[1].callback_data);
  assert.match(b.k.tg.at(-1).text, /2\. kapağı seçtin\. YouTube videoyu işleyince/);
  assert.deepEqual([b.k.kapak.length, b.store.get(`yt_kapak:${VID}`), b.json("kapak_bekleyen").map((x) => x.baslik)], [0, IKI, ["Kedi   Ev"]]);
  const c = kur({ kv: Object.fromEntries(b.store) });
  await kapakZamanlayici(c.ortam);
  assert.deepEqual(c.k.kapak.map((x) => x[1]), ["ikinci"]);
  await c.dokun(`+/kapak_sec ${VID} 3`);
  assert.deepEqual(c.k.kapak.map((x) => x[1]), ["ikinci", "ucuncu"]);
  assert.match(c.k.tg.at(-1).text, /3\. kapak takıldı/);
  const d = kur({ kv: { [`yt_kapaklar:${VID}`]: ["", "Kedi", JPG, IKI].join("|") }, kapakYaniti: { error: { message: "forbidden" } } });
  await d.dokun(`+/kapak_sec ${VID} 2`);
  assert.match(d.k.tg.at(-1).text, /2\. kapak takılamadı: forbidden/);
  await d.dokun(`+/kapak_sec ${VID} 3`);
  assert.match(d.k.tg.at(-1).text, /artık saklanmıyor/);
  // Elle ve eksik yazılan komut yanıtsız kalmaz, hiçbir kapağı da değiştirmez
  const takilan = d.k.kapak.length;
  for (const [yazi, soz, tus] of [[`/kapak_sec ${VID}`, /Hangi kapak takılsın/, `+/kapak_sec ${VID} 1`], [`/kapak_sec ${VID} 9`, /Hangi kapak takılsın/, `+/kapak_sec ${VID} 1`], ["/kapak_sec", /altındaki numaralardan/, "+/videolar"], ["/kapak_sec 2", /altındaki numaralardan/, "+/videolar"], ["/kapak_sec BASKA_VIDEO", /artık saklanmıyor/, "+/yt BASKA_VIDEO"]]) {
    await d.dokun(yazi);
    assert.match(d.k.tg.at(-1).text, soz, yazi);
    assert.equal(d.k.tg.at(-1).reply_markup.inline_keyboard[0][0].callback_data, tus, yazi);
  }
  assert.equal(d.k.kapak.length, takilan);
});

test("kapak: YouTube reddederse üç denemeden sonra nedeni bir kez söylenir; silinen video beklemez", async () => {
  const kv = { kapak_bekleyen: [{ videoId: VID, baslik: "Kedi", deneme: 0, ts: Date.now() }], [`yt_kapak:${VID}`]: JPG };
  const b = kur({ kv, kapakYaniti: { error: { message: "forbidden" } } });
  for (let i = 0; i < 5; i++) await kapakZamanlayici(b.ortam);
  assert.deepEqual([b.k.kapak.length, b.k.tg.length, b.json("kapak_bekleyen")], [3, 1, []]);
  assert.match(b.k.tg[0].text, /forbidden/);
  // Yeni yüklenen video listede birkaç dakika görünmeyebilir: kapağı hemen atılmaz.
  const taze = kur({ kv, islendi: "" });
  await kapakZamanlayici(taze.ortam);
  assert.equal(taze.json("kapak_bekleyen").length, 1);
  const s = kur({ kv: { ...kv, kapak_bekleyen: [{ ...kv.kapak_bekleyen[0], ts: Date.now() - 2 * 3600000 }] }, islendi: "" });
  await kapakZamanlayici(s.ortam);
  assert.deepEqual([s.json("kapak_bekleyen"), s.k.tg.length, s.k.kapak.length], [[], 0, 0]);
});

test("asistan: dizi başlatır, sıradaki bölümü yazar, altyazıyı ve kapak yazısını değiştirir; pod açmaz", async () => {
  const b = kur();
  b.islemler = [{ is: "dizi_baslat", konu: "kayıp feneri arayan robot" }];
  await b.yaz("kayıp fenerini arayan robotla dizi başlatsana bana");
  const d = b.json("diziler")[0];
  b.islemler = [{ is: "dizi_bolum", id: d.id }];
  await b.yaz("o dizinin yeni bölümünü de ekle kuyruğa");
  assert.deepEqual(b.json("uret_kuyruk").map((x) => x.dizi.bolum), [1, 2]);
  const { id } = b.json("uret_kuyruk")[1];
  b.islemler = [{ is: "kuyruk_altyazi", id, deger: "tek" }, { is: "kuyruk_duzenle", id, alan: "kapak", metin: "Son Şans!" }, { is: "ayar", id: "altyazi", deger: "etiket" }, { is: "dizi_bolum", id: "yok" }];
  await b.yaz("ikincinin yazısı tek kelime olsun kapağında son şans yazsın");
  const iki = b.json("uret_kuyruk")[1];
  assert.deepEqual([iki.altyazi, iki.kapak, b.store.get("wiz_altyazi"), b.json("uret_kuyruk").length], ["tek", "Son Şans!", "etiket", 2]);
  assert.ok(b.podsuz() && b.k.tg.some((m) => /Böyle bir dizi yok/.test(m.text || "")));
});

test("izleyiciden ölçülen ders dizinin her bölümünün hikâye isteğine bir kez girer, görüntü isteğine girmez", async () => {
  const DERS = "Kanalın izleyicisinden ölçülen ders: İlk söz soruyla başlasın.\n";
  const b = kur({ kv: { koc: { ts: Date.now(), ders: "İlk söz soruyla başlasın.", videolar: {} } } });
  await b.dokun("/dizi_yeni");
  await b.dokun(b.tuslar().find((x) => x.startsWith("/dizi_bolum")));
  const hikaye = b.k.ai.filter((u) => u.includes("Şimdi SENİN konun"));
  assert.ok(hikaye.length >= 2 && hikaye.every((u) => u.split(DERS).length === 2));
  assert.ok(b.k.ai.every((u) => hikaye.includes(u) || !u.includes("ölçülen ders")));
  const derssiz = kur();
  await derssiz.dokun("/dizi_yeni");
  assert.ok(derssiz.k.ai.every((u) => !u.includes("ölçülen ders")));
});
