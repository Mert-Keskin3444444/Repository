// Botun kendi yazdığı özelliklerin yeri: ekranı, kaydı ve saati var; botun geri kalanına ve Mert'in ayarlarına dokunamaz.
// Bot kendi özelliklerini ekleyip çıkarabildiği için deneme, botun o anki özelliklerine değil buradaki örneklere bakar.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { join } from "node:path";
import { after, before, beforeEach, mock, test } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";
import { mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { dosyalariOku } from "../tools/onarim/is.mjs";
import { listeKur, ORNEK } from "../tools/onarim/ozellik_yaz.mjs";

const SABAH = `export default {
  komut: "/sabah", ad: "🌅 Sabah", aciklama: "Her sabah yazar", saatler: ["09:00", "18:30"], gunler: [1, 3],
  async ekran(b) { await b.goster(["Kuyruk: " + (await b.kuyruk()).length], [[b.ekranDugmesi("Kuyruk", "/kuyruk")]]); },
  async zaman(b) { await b.bildir(["Günaydın " + b.simdi.saat]); },
};`;
const KOTU = `export default {
  komut: "/kotu", ad: "Kötü", aciklama: "Sınırları zorlar", surekli: true,
  async ekran(b, [ne]) {
    if (ne === "pod") b.ekranDugmesi("Başlat", "/uret_baslat");
    if (ne === "elle") return b.goster(["x"], [[{ text: "Başlat", callback_data: ["/uret", "baslat"].join("_") }]]);
    if (ne === "uzun") b.dugme("x", "x".repeat(70));
    if (ne === "buyuk") await b.sakla("x".repeat(30000));
    if (ne === "cok") for (let i = 0; i < 12; i++) await b.bildir(["mesaj " + i]);
    if (ne === "gun") return b.goster([[b.simdi.gun, b.simdi.dun, b.gunu(Date.parse("2026-12-27T20:59:00Z")), b.gunu(Date.parse("2026-12-27T21:00:00Z"))].join(" ")]);
    if (ne === "el") return b.goster([Object.keys(b).sort().join(" ")]);
    await b.goster(["Tamam"]);
  },
  async zaman(b) { b.yok.yok; },
};`;
const YALNIZ_SAAT = `export default {
  komut: "/dun_ozeti", ad: "📊 Dün Özeti", aciklama: "Dünü özetler", saatler: ["12:00"],
  async zaman(b) { await b.bildir(["Özet hazır"]); },
};`;
const ORNEKLER = { hatirlatici: ORNEK, kotu: KOTU, dun_ozeti: YALNIZ_SAAT, sabah: SABAH, ...Object.fromEntries([1, 2, 3, 4].map((n) => [`ek${n}`, SABAH.replace("/sabah", `/ek${n}`).replace("🌅 Sabah", `Ek ${n}`).replace("[1, 3]", "[7]")])) };

let klasor, worker, Yazar, OZ, store, tg, env, aglar;
before(async () => {
  klasor = mkdtempSync(join(tmpdir(), "ozellik-"));
  const dosyalar = Object.fromEntries(Object.entries(dosyalariOku(fileURLToPath(new URL("../video/telegram", import.meta.url)))).filter(([ad]) => !/^ozellik_/.test(ad)));
  for (const [ad, kod] of Object.entries({ ...dosyalar, "package.json": '{"type":"module"}', "ozellik_liste.js": listeKur(Object.keys(ORNEKLER)), ...Object.fromEntries(Object.entries(ORNEKLER).map(([k, kod]) => [`ozellik_${k}.js`, kod])) })) writeFileSync(join(klasor, ad), kod);
  ({ default: worker, SenaryoYazari: Yazar } = await import(pathToFileURL(join(klasor, "cloudflare_worker.js")).href));
  OZ = await import(pathToFileURL(join(klasor, "ozellik.js")).href);
});
after(() => rmSync(klasor, { recursive: true, force: true }));
beforeEach(() => {
  mock.timers.reset();
  mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-28T05:50:00Z") }); // Pazartesi 08:50
  store = new Map();
  tg = [];
  aglar = [];
  env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    CHAT_MEMORY: { get: async (k, t) => { const v = store.get(k) ?? null; return v && (t?.type || t) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, String(v)), delete: async (k) => void store.delete(k), list: async () => ({ keys: [], list_complete: true }) },
  };
  globalThis.fetch = async (url, ek) => {
    const m = String(url).match(/api\.telegram\.org\/bot[^/]+\/(\w+)/)?.[1];
    if (m) tg.push({ metod: m, ...JSON.parse(ek?.body || "{}") });
    else aglar.push(String(url));
    return Response.json({ ok: true, result: { message_id: 5 } });
  };
});
const yolla = async (u) => {
  tg = [];
  const bitecek = [];
  await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify(u) }), env, { waitUntil: (p) => bitecek.push(p) });
  await Promise.all(bitecek);
  return yazilar();
};
const kisi = { from: { id: 42 }, chat: { id: 42 } };
const dokun = (data) => yolla({ callback_query: { id: "1", data, from: kisi.from, message: { message_id: 7, chat: kisi.chat } } });
const yaz = (text, istem) => yolla({ update_id: 1, message: { message_id: 8, text, ...kisi, reply_to_message: { text: istem } } });
const yazilar = () => tg.filter((m) => m.text).map((m) => m.text).join("\n");
const tuslar = () => tg.filter((m) => m.text).at(-1).reply_markup.inline_keyboard.flat().map((d) => d.callback_data);
/** Yazarın özellik turu, canlıda zamanlayıcının uyandırdığı gibi. */
const tur = async (saat) => {
  if (saat) mock.timers.setTime(Date.parse(saat));
  tg = [];
  const kayit = new Map([["is", { update: { ozellik: true }, deneme: 0, ts: Date.now() }]]);
  await new Yazar({ storage: { get: async (k) => kayit.get(k), put: async (k, v) => void kayit.set(k, v), delete: async (k) => kayit.delete(k), setAlarm: async () => {} } }, env).alarm();
  return yazilar();
};

test("hatırlatıcı: sorulur, yazılır, vakti gelince bir kez haber verir, silinir", async () => {
  assert.match(await dokun("/hatirlatici"), /Bekleyen hatırlatma yok/);
  await dokun("/hatirlatici ekle");
  const soru = tg.at(-1).text;
  assert.equal(tg.at(-1).reply_markup.force_reply, true);
  assert.match(await yaz("videoya bak", soru), /Saati ve neyi/);
  assert.match(await yaz("yarın 9:30 <videoya> bak", soru), /29\.12 09:30 için yazdım: &lt;videoya&gt; bak/);
  await yaz("09:10 su iç", soru);
  assert.equal(await tur(), "");
  assert.match(await tur("2026-12-28T06:15:03Z"), /🔔 su iç/);
  assert.equal(await tur("2026-12-28T06:30:03Z"), "");
  assert.match(await dokun("/hatirlatici"), /<b>1\.<\/b> 29\.12 09:30/);
  const sil = tuslar().find((k) => k.startsWith("/hatirlatici sil"));
  assert.match(await dokun(sil), /Bekleyen hatırlatma yok/);
});

test("saatli özellik gününde ve saatinde bir kez çalışır; kapatılınca susar", async () => {
  assert.equal(await tur("2026-12-28T05:45:00Z"), "");
  assert.match(await tur("2026-12-28T06:00:02Z"), /Günaydın 09:00/);
  assert.equal(await tur("2026-12-28T06:15:02Z"), "");
  assert.match(await tur("2026-12-28T16:30:02Z"), /Günaydın 19:30/); // 18:30'da bot çalışamamışsa iki saat içinde yetişir
  assert.equal(await tur("2026-12-29T06:00:02Z"), ""); // Salı değil
  await dokun("/ozellikler kapat sabah");
  assert.match(yazilar(), /kapalı/);
  assert.equal(await tur("2026-12-30T06:00:02Z"), "");
  assert.match(await dokun("/ozellikler ac sabah"), /Kuyruk: 0/);
  assert.match(await tur("2026-12-30T06:15:02Z"), /Günaydın/);
});

test("yalnız saatinde yazan özelliğin ekranını bot çizer", async () => {
  assert.match(await dokun("/dun_ozeti"), /📊 Dün Özeti[\s\S]*Dünü özetler[\s\S]*her gün 12:00[\s\S]*kendisi yazar/);
  assert.ok(tuslar().includes("/ozellikler kapat dun_ozeti"));
  assert.match(await tur("2026-12-28T09:00:02Z"), /Özet hazır/);
});

test("bozuk özellik ötekileri ve zamanlayıcıyı durdurmaz; hatası deftere girer", async () => {
  assert.match(await tur("2026-12-28T06:00:02Z"), /Günaydın/); // KOTU ondan önce çalışıp hata verdi
  const [k] = JSON.parse(store.get("hata_defteri"));
  assert.deepEqual([k.ad, k.durum], ["TypeError", "yeni"]);
  // Zamanlayıcı özellik kodunu kendisi çalıştırmaz, yazara bırakır.
  const verilen = [];
  env.YAZAR = { idFromName: (ad) => ad, get: (ad) => ({ fetch: async (_, ek) => { verilen.push([ad, JSON.parse(ek.body)]); return new Response("alindi"); } }) };
  tg = [];
  await worker.scheduled({}, env);
  assert.deepEqual(verilen.find(([ad]) => ad === "ozellik"), ["ozellik", { ozellik: true }]);
  assert.ok(!yazilar().includes("Günaydın"));
});

test("özelliğin eli kısadır: iş yaptıran düğme, uzun düğme, büyük kayıt ve mesaj yağmuru geçmez", async () => {
  for (const ne of ["pod", "elle", "uzun", "buyuk"]) assert.match(await dokun(`/kotu ${ne}`), /^Hata:/, ne);
  await dokun("/kotu cok");
  assert.equal(tg.filter((m) => /mesaj \d/.test(m.text)).length, 8);
  // Yeni bir yetenek eklenirken burası bilerek değiştirilir: anahtar, env ve başka kayıt özelliğe verilmez.
  assert.match(await dokun("/kotu el"), /ara bildir dugme e ekranDugmesi goster gundem gunu izle izlenme kanal kisa kuyruk oku para plan sakla say simdi sonraki sor tarih uretim vakit videolar yazdir/);
  assert.deepEqual([...store.keys()].filter((k) => !/^(ozellik_|hata_|onarim_)/.test(k)).filter((k) => /kuyruk|gecmis|plan|ayar/.test(k)), []);
});

test("özellikler ekranı sayfalıdır, en çok sekiz seçenek gösterir; yazımı yanlış özellik ayırt edilir", async () => {
  const gorulen = new Set();
  for (const k of ["/ozellikler", "/ozellikler 1", "/ozellikler 9"]) {
    await dokun(k);
    assert.ok(tuslar().length <= 8, `${k}: ${tuslar().length}`);
    for (const t of tuslar()) gorulen.add(t);
  }
  for (const k of Object.keys(ORNEKLER)) assert.ok(gorulen.has(`/${k}`), k);
  const saglam = { komut: "/abc", ad: "A", aciklama: "b", ekran() {} };
  assert.equal(OZ.ozellikKusuru(saglam), "");
  for (const [ek, desen] of [[{ komut: "/Abc" }, /komut/], [{ ad: "A: b" }, /ad en çok/], [{ zaman() {} }, /saatler ya da surekli/], [{ zaman() {}, saatler: ["09:10"] }, /çeyrek/], [{ surekli: true }, /zaman işlevi/], [{ ekran: 1 }, /ekran/], [{ zaman() {}, saatler: ["09:00"], gunler: [0] }, /gunler/]]) assert.match(OZ.ozellikKusuru({ ...saglam, ...ek }), desen);
});

test("yazıdaki vakit okunur", () => {
  const oku = (m) => { const v = OZ.vakitOku(m, Date.parse("2026-12-28T09:00:20Z")); return v && [new Date(v.ts + 3 * 3600000).toISOString().slice(0, 16), v.metin]; };
  assert.deepEqual(oku("18:30 videoya bak"), ["2026-12-28T18:30", "videoya bak"]);
  assert.deepEqual(oku("yarın 9'da Ali'yi ara"), ["2026-12-29T09:00", "Ali'yi ara"]);
  assert.deepEqual(oku("saat 9’da su iç"), ["2026-12-28T21:00", "su iç"]); // öğlen 12'de yazılan "9", yarın sabah değil en yakın gelecek 9'dur
  assert.deepEqual(oku("saat 09:00 da su iç"), ["2026-12-29T09:00", "su iç"]);
  assert.deepEqual(oku("05.01 saat 10:00 rapor"), ["2027-01-05T10:00", "rapor"]);
  assert.deepEqual(oku("3 video 18.00 yayınla"), ["2026-12-28T18:00", "3 video yayınla"]);
  for (const m of ["videoya bak", "25:10 x", "3 video yap"]) assert.equal(oku(m), null, m);
});

test("alt ekranda kapatma değil özelliğin ana ekranına dönüş düğmesi durur, iki kez konmaz", async () => {
  await dokun("/hatirlatici");
  assert.ok(tuslar().includes("/ozellikler kapat hatirlatici"));
  await dokun("/hatirlatici sil 1");
  assert.ok(tuslar().includes("/hatirlatici") && !tuslar().includes("/ozellikler kapat hatirlatici"));
  await yaz("18:30 videoya bak", "🧩 ⏰ Hatırlatıcı: Saat kaçta, neyi hatırlatayım?"); // yanıtında kendi "Hepsi" düğmesi var
  assert.equal(tuslar().filter((k) => k === "/hatirlatici").length, 1);
});

test("özellik günleri İstanbul saatiyle karşılaştırır", async () => {
  assert.match(await dokun("/kotu gun"), /2026-12-28 2026-12-27 2026-12-27 2026-12-28/);
});

test("zamanlayıcıyı çalıştıran her test botun kendi özelliklerini susturur: yeni özellik ne o testleri ne yayını bozar", () => {
  // 30 Aralık 2026: her akşam 20.00'de yazan özellik iki ayrı testin mesaj sayısını bozdu, bu yüzden üç denemede de eklenemedi.
  const klasor = fileURLToPath(new URL("./", import.meta.url));
  const eksik = readdirSync(klasor).filter((f) => f.endsWith(".test.mjs") && !["kendi_ozellik_worker.test.mjs", "dis_nobetci.test.mjs"].includes(f)).filter((f) => {
    const kod = readFileSync(join(klasor, f), "utf8");
    return /\bscheduled\b|panelZamanlayici/.test(kod) && !/^import "\.\/ozelliksiz\.mjs";$/m.test(kod.split(/^import .*video\/telegram/m)[0]);
  });
  assert.deepEqual(eksik, [], 'bu dosyalarda ilk satıra import "./ozelliksiz.mjs"; yaz');
});
