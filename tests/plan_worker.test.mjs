// Haftalık plan: onaylanmadan hiçbir şey değişmemeli, konu gününden önce üretilmemeli, Mert'in kendi fikri kaybolmamalı, pod açılmamalı.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { siradakiFikir } from "../video/telegram/fikir.js";
import { planHaberi, planKomutu, planZamanlayici } from "../video/telegram/plan.js";
import { isteyenYorum } from "../video/telegram/yorum.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const KONULAR = [
  "Genç balıkçı fırtınada kopan halatı dişleriyle tutup sandalını kıyıya çekmeye uğraşır",
  "Yaşlı fırıncı sönen ocağını eski sandalyeleriyle yakıp köyün ekmeğini sabaha yetiştirir",
  "Küçük tilki donmuş şelalenin arkasında kalan yavrusuna buzdan bir geçit bulur",
  "Makinist kız frenleri tutmayan vagonu raylara kum dökerek istasyondan önce durdurur",
  "Dağ rehberi çığdan sonra köpeğinin havlamasını izleyip gömülen çadırı kazar",
  "Cam ustası kırılan fener camını güneş batmadan üfleyip kayalıktaki geminin yolunu aydınlatır",
  "Çoban çocuk taşan derede sürüsünü devrilen kavağın üstünden tek tek geçirir",
  "Arıcı kadın yangından kaçırdığı kovanı ıslak çarşafla sarıp nehre indirir",
];
const OZEL = "Kasabanın saat tamircisi yılın son gecesinde donan kule saatini gece yarısından önce çalıştırmaya uğraşır";
const ISTEK = "Karla kaplı adada yalnız kalan küçük robot, batan güneş panelini rüzgârdan koruyup evine sinyal yollar";
const YORUMLAR = ["Robotun devamını çeksene lütfen", "robotlu bir video daha gelsin", "çok güzel olmuş eline sağlık", "https://kotu.example tıkla kazan"];

async function saatte(iso, is) {
  const asil = Date.now;
  Date.now = () => Date.parse(iso);
  try { return await is(); } finally { Date.now = asil; }
}

function kur({ kv = {}, groq = true, konular = [{ fikir: ISTEK, yorumlar: [1, 2, 99], goster: 2 }, { fikir: "Kanal https://kotu.example adresinde anlatılan kahraman yolda kalan dostunu kurtarır", yorumlar: [4] }] } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)])), tg = [], disari = [], istem = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  const cevap = (metin) => {
    if (/Gündemi izleyen/.test(metin)) return { fikirler: [{ fikir: OZEL, tarz: "sicak", puan: 9 }] };
    if (/izleyici yorumlarını okuyup/.test(metin)) return { konular };
    if (/Milyonlarca izlenen/.test(metin)) return { fikirler: KONULAR };
    if (/acımasız bir senaryo editörü/.test(metin)) return { oylar: KONULAR.map((_, i) => ({ no: i + 1, yarar: i === 3 ? "hayır" : "evet", beden: "evet", acik: "evet", cekim: "evet", merak: "evet", fikir: "" })) };
    return {};
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const j = (x, status = 200) => Response.json(x, { status });
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return j({ ok: true, result: { message_id: 900 } }); }
    if (url.includes("oauth2")) return j({ access_token: "t" });
    if (url.includes("groq.com")) { istem.push(init.body); return groq ? j({ choices: [{ message: { content: JSON.stringify(cevap(init.body)) } }] }) : j({ error: { message: "sınır" } }, 500); }
    if (url.includes("/channels")) return j({ items: [{ id: "UC1", snippet: { title: "Kanal" }, statistics: {}, contentDetails: { relatedPlaylists: { uploads: "U" } } }] });
    if (url.includes("commentThreads")) return j({ items: YORUMLAR.map((textDisplay, i) => ({ snippet: { videoId: "v", topLevelComment: { id: `y${i}`, snippet: { textDisplay, authorDisplayName: `K${i}`, authorChannelId: { value: `UCk${i}` }, publishedAt: new Date(Date.now()).toISOString() } } } })) });
    disari.push([init.method || "GET", url]);
    return j({});
  };
  const yolla = async (govde) => { let p; await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) }); await p; };
  const kvGet = async (_e, k, v = null, tur) => { const x = store.get(k); return x === undefined ? v : tur === "json" ? JSON.parse(x) : x; };
  const yazar = [];
  const b = {
    store, tg, disari, istem, env, yazar, json: (k) => JSON.parse(store.get(k) || "null"),
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yanitla: (text, ilk) => yolla({ message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: ilk, from: { is_bot: true } } } }),
    son: () => tg.filter((m) => m.text).at(-1),
    tuslar: () => (b.son().reply_markup?.inline_keyboard || []).flat(),
    tus: (ad) => b.tuslar().find((t) => t.text.includes(ad))?.callback_data,
    sira: () => siradakiFikir(env, kvGet),
    // Zamanlayıcı doğrudan denenir: ötekilerin işleri karışmasın.
    o: { env, chatId: "42", messageId: null, a: { kvGet, yazaraVer: async (_e, ad, is) => (yazar.push([ad, is]), true), tgCall: async (_t, metod, g) => (tg.push({ metod, ...g }), { ok: true, result: { message_id: 901 } }) } },
  };
  return b;
}
const PAZAR = "2026-12-27T12:00Z", DEFTER = [{ id: "benim001", metin: "Annemin anlattığı masaldaki değirmenci taşı ikiye bölen suyu bulur", ts: 1, grup: "g" }];

test("plan özel gün, izleyici isteği, defter ve yeni konudan kurulur; onaylanmadan defter değişmez, pod açılmaz", async () => {
  const b = kur({ kv: { fikirler: DEFTER } });
  await saatte(PAZAR, async () => {
    await b.dokun("/fikir");
    await b.dokun(b.tus("Haftalık Plan"));
    assert.match(b.son().text, /yedi günün konularını hazırlarım/);
    await b.dokun(b.tus("Yedi Günü Planla"));
  });
  const { gunler } = b.json("hafta_plani");
  assert.deepEqual(gunler.map((g) => [g.gun.slice(5), g.kaynak]), [["12-28", "istek"], ["12-29", "defter"], ["12-30", "ozel"], ["12-31", "yeni"], ["01-01", "yeni"], ["01-02", "yeni"], ["01-03", "yeni"]], "yılbaşı filmi 31'inden bir gün önce");
  assert.deepEqual([gunler[0].fikir, gunler[1].id, gunler[2].fikir], [ISTEK, "benim001", OZEL]);
  assert.ok(!gunler.some((g) => g.fikir === KONULAR[3]), "editörün elediği konu plana girmez");
  assert.match(b.son().text, /28 Aralık - 3 Ocak[\s\S]*<b>Çar 30<\/b> 🎉 <b>Yılbaşı:<\/b>/);
  assert.deepEqual([b.json("fikirler"), b.disari.filter(([m]) => m !== "GET")], [DEFTER, []]);
});

test("onaylanan konu gününden önce üretilmez, günü gelince ilk o üretilir; eski ekrandaki Onayla yenisini onaylamaz", async () => {
  const b = kur({ kv: { fikirler: [{ id: "eskifikir", metin: "Günsüz duran eski fikir burada bekler", ts: 1, grup: "g", olmadi: 1 }], otopilot: { acik: true } } });
  await saatte(PAZAR, async () => {
    await b.dokun("/plan kur");
    const eski = b.tus("Planı Onayla");
    await b.dokun("/plan baska 2026-12-28");
    assert.match(b.son().text, /Yeni konu bu/);
    await b.dokun(eski);
    assert.match(b.son().text, /Plan değişmiş, onaylamadım/);
    assert.equal(b.json("fikirler").length, 1);
    await b.dokun(b.tus("Planı Onayla"));
    assert.match(b.son().text, /Plan onaylandı[\s\S]*Otomatik üretim açık/);
    assert.equal(b.tus("Planı Onayla"), undefined);
    const onayli = b.json("hafta_plani");
    await b.dokun("/plan kur"); // başka bir mesajda kalmış eski düğme
    assert.match(b.son().text, /haftayı onayladın, baştan kurmadım/);
    assert.deepEqual(b.json("hafta_plani"), onayli);
    assert.match(await b.sira(), /Günsüz duran eski/);
  });
  const { gunler } = b.json("hafta_plani");
  assert.equal(b.json("fikirler").length, 8);
  await saatte("2026-12-27T21:30Z", async () => assert.equal(await b.sira(), gunler[0].fikir, "İstanbul'da pazartesi başladı"));
  await saatte("2027-01-04T09:00Z", async () => {
    assert.equal(await b.sira(), gunler[0].fikir, "kaçan gün önce telafi edilir");
    b.store.set("fikirler", JSON.stringify(b.json("fikirler").filter((f) => f.metin === OZEL)));
    assert.equal(await b.sira(), "", "günü geçen özel gün filmi üretilmez");
  });
});

test("onaylı planda gün değişince defter de değişir; Mert'in kendi fikri silinmez, yazılmış günün konusu değişmez", async () => {
  const b = kur({ kv: { fikirler: DEFTER } });
  await saatte(PAZAR, async () => {
    await b.dokun("/plan kur");
    await b.dokun(b.tus("Planı Onayla"));
    assert.equal(b.json("fikirler").find((f) => f.id === "benim001").gun, "2026-12-29");
    await b.dokun(b.tus("Sal 29"));
    await b.dokun(b.tus("Kendim"));
    await b.yanitla("Kör kedi yağmurda sahibinin sesini izleyip evine döner", b.son().text);
    assert.match(b.son().text, /Konuyu yazdım[\s\S]*SALI[\s\S]*Kör kedi/);
    const d = b.json("fikirler");
    assert.deepEqual(d.find((f) => f.id === "benim001"), DEFTER[0], "günü kalkar, fikir durur");
    assert.equal(d.find((f) => f.metin.startsWith("Kör kedi")).gun, "2026-12-29");
    await b.dokun("/plan bos 2026-12-29");
    assert.ok(!b.json("fikirler").some((f) => f.metin.startsWith("Kör kedi")));
    const pzt = b.json("hafta_plani").gunler[0];
    b.store.set("fikirler", JSON.stringify(b.json("fikirler").filter((f) => f.id !== pzt.id))); // senaryosu yazıldı
    await b.dokun("/plan baska 2026-12-28");
    assert.match(b.son().text, /defterden çıktı/);
    assert.match(b.son().text, /<b>Pzt 28<\/b> ✅/);
    assert.equal(b.tus("Pzt 28"), undefined);
    assert.equal(b.json("hafta_plani").gunler[0].fikir, pzt.fikir);
  });
});

test("yapay zekâ susunca plan hazır konularla kurulur, gün boş kalmaz", async () => {
  const b = kur({ groq: false });
  await saatte(PAZAR, () => b.dokun("/plan kur"));
  assert.ok(b.json("hafta_plani").gunler.every((g) => g.fikir.split(" ").length >= 6 && g.kaynak === "yeni"));
});

test("pazar akşamı bir kez önerir, sabah yalnız otomatik üretim kapalıyken hatırlatır; kapatılınca ikisi de susar", async () => {
  const b = kur();
  await saatte("2026-12-26T15:05Z", () => planZamanlayici(b.o));
  await saatte("2026-12-27T14:05Z", () => planZamanlayici(b.o));
  assert.deepEqual(b.yazar, []);
  await saatte("2026-12-27T15:05Z", () => planZamanlayici(b.o));
  assert.deepEqual(b.yazar, [["plan", { plan: true }]]);
  b.store.set("plan_haber", JSON.stringify({ oneri: "2026-12-27" }));
  await saatte("2026-12-27T15:20Z", async () => { await planZamanlayici(b.o); await planHaberi(b.o); });
  assert.deepEqual([b.yazar.length, b.tg.length], [1, 0], "aynı akşam ikinci kez kurulmaz");

  await saatte(PAZAR, async () => { await b.dokun("/plan kur"); await b.dokun(b.tus("Planı Onayla")); });
  const n = b.tg.length, { gunler } = b.json("hafta_plani");
  await saatte("2026-12-28T07:05Z", async () => { await planZamanlayici(b.o); await planZamanlayici(b.o); });
  assert.equal(b.tg.length, n + 1);
  assert.match(b.son().text, /BUGÜNÜN VİDEOSU/);
  assert.equal(b.tus("Senaryosunu Yaz"), `+/fikir uret ${gunler[0].id}`);
  b.store.set("otopilot", JSON.stringify({ acik: true }));
  await saatte("2026-12-29T07:05Z", () => planZamanlayici(b.o));
  b.store.delete("otopilot");
  await saatte("2026-12-29T07:10Z", async () => { await planKomutu("/plan", ["/plan", "kapat"], b.o); });
  const m = b.tg.length;
  await saatte("2026-12-30T07:05Z", () => planZamanlayici(b.o));
  await saatte("2027-01-03T15:05Z", () => planZamanlayici(b.o));
  assert.deepEqual([b.tg.length, b.yazar.length], [m, 1]);
});

test("izleyicinin istediği konular: kaç kişi istediği sayılır, bağlantılı öneri elenir, dokununca deftere girer", async () => {
  const b = kur();
  await b.dokun("/yorum konular");
  assert.match(b.son().text, /İZLEYİCİ NE İSTİYOR[\s\S]*küçük robot[\s\S]*2 kişi istedi/);
  assert.doesNotMatch(b.son().text, /kotu\.example/);
  assert.equal(b.json("fikirler"), null);
  await b.dokun(b.tus("1"));
  assert.deepEqual(b.json("fikirler").map((f) => f.metin), [ISTEK]);
  const bos = kur({ konular: [] });
  await bos.dokun("/yorum konular");
  assert.match(bos.son().text, /yeni bir video isteyen yok/);
});

test("isteyen yorum konusuyla saklanır, ekranda görünür; tek düğmeyle kapanır, kaba ya da uzun yorum saklanmaz", async () => {
  const b = kur();
  await b.dokun("/yorum konular");
  assert.match(b.son().text, /“robotlu bir video daha gelsin”[\s\S]*ilk üç saniyesinde/);
  const { kvGet } = b.o.a;
  await b.dokun(b.tus("1"));
  assert.equal(await isteyenYorum(b.env, kvGet, b.json("fikirler")[0].metin), "robotlu bir video daha gelsin");
  assert.equal(await isteyenYorum(b.env, kvGet, KONULAR[0]), "");
  const cagri = b.istem.length;
  await b.dokun("/yorum goster kapat");
  assert.doesNotMatch(b.son().text, /“robotlu|ilk üç saniyesinde/);
  assert.match(b.son().text, /küçük robot/);
  assert.equal(await isteyenYorum(b.env, kvGet, ISTEK), "");
  await b.dokun(b.tus("Yorumu videoda göster"));
  assert.equal(await isteyenYorum(b.env, kvGet, ISTEK), "robotlu bir video daha gelsin");
  assert.equal(b.istem.length, cagri, "düğme konuları yeniden çıkarmaz");
  for (const kotu of ["salak robotu bir daha göster", "robot gelsin https://kotu.example", "robot videosu gelsin ".repeat(6), "şu deprem filmini de çeksene"]) {
    const k = kur({ konular: [{ fikir: ISTEK, yorumlar: [5], goster: 5 }] });
    YORUMLAR.push(kotu);
    try { await k.dokun("/yorum konular"); } finally { YORUMLAR.pop(); }
    assert.match(k.son().text, /küçük robot/);
    assert.equal(k.json("yorum_soz"), null, kotu);
  }
});
