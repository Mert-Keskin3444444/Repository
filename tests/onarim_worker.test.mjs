// Yayın koruması: canlı bot denenir, yeni sürüm kırıksa önceki sürüme dönülür. Sahte wrangler ve sahte canlı bot.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createHash, createHmac } from "node:crypto";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { DENENEN_EKRANLAR, ekranKusuru } from "../video/telegram/onarim.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const ANAHTAR = "gizli";
const OZET = createHash("sha256").update(ANAHTAR).digest("hex");

function bot(kv = {}) {
  const yazilan = [], disari = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", ONARIM_OZET: OZET, SURUM: "abc",
    CHAT_MEMORY: { get: async (k, o) => { const v = kv[k] ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k) => void yazilan.push(k), delete: async (k) => void yazilan.push(k) },
  };
  globalThis.fetch = async (url) => { disari.push(String(url)); return Response.json({}); };
  const iste = (yol, anahtar = ANAHTAR) => worker.fetch(new Request("https://w" + yol, { headers: { "x-onarim": anahtar } }), env, {});
  return { env, yazilan, disari, iste };
}

test("deneme ucu anahtarsız açılmaz, botta yalnız anahtarın özeti durur", async () => {
  const b = bot();
  assert.equal((await b.iste("/onarim/deneme", "yanlis")).status, 401);
  delete b.env.ONARIM_OZET;
  assert.equal((await b.iste("/onarim/deneme", "")).status, 401);
});

test("bütün ekranlar canlı kayıtla denenir; sohbete mesaj gitmez, kayda yazılmaz", async () => {
  const b = bot({ uret_kuyruk: JSON.stringify([{ id: "a1", konu: "Kapı", baslik: "Kapı <3", sahne_promptlari: ["p"], seslendirmeler: ["s"], sure: 5 }]) });
  const { surum, ekranlar } = await (await b.iste("/onarim/deneme")).json();
  assert.equal(surum, "abc");
  assert.deepEqual(ekranlar, [...DENENEN_EKRANLAR, "zamanlayici"]);
  for (const e of ekranlar) assert.deepEqual(await (await b.iste("/onarim/deneme?ekran=" + encodeURIComponent(e))).json(), { surum: "abc", ekran: e, hata: "" });
  assert.deepEqual(b.yazilan, []);
  assert.ok(!b.disari.some((u) => u.includes("api.telegram.org")), b.disari.join("\n"));
  assert.equal((await b.iste("/onarim/deneme?ekran=/hepsinikapat")).status, 404); // listede olmayan komut çalışmaz
});

test("kırılan ekran denemede görünür", async () => {
  const b = bot({ uret_kuyruk: JSON.stringify([null]) });
  assert.match((await (await b.iste("/onarim/deneme?ekran=/kuyruk")).json()).hata, /^Hata: /);
});

test("deneme hata kaydı açıkken yapılır: kayıt yolu bozuksa yayın geri döner", async () => {
  const b = bot({ uret_kuyruk: "[]" });
  const okunan = [];
  const kv = b.env.CHAT_MEMORY.get;
  b.env.CHAT_MEMORY.get = async (ad, tur) => (ad === "uret_kuyruk" && okunan.push(tur?.type || tur), kv(ad, tur));
  assert.equal((await (await b.iste("/onarim/deneme?ekran=/kuyruk")).json()).hata, "");
  assert.ok(okunan.length && okunan.every((t) => t === "text"), "ekran kaydın üzerinden okumadı"); // kaset her kaydı metin olarak alır
  assert.deepEqual(b.yazilan, []);
});

test("zamanlayıcının bir turu da denenir: yuttuğu kod hatası görünür; anahtar kullanılmaz, kayda ve sohbete yazılmaz", async () => {
  const simdi = Date.now();
  const saglam = {
    uret_kuyruk: "[]", panel_durum: "{}", nobetci: JSON.stringify({ ts: 0 }), onarim_nabiz: String(simdi), hata_defteri: JSON.stringify([{ imza: "a", ad: "TypeError", yer: "/kuyruk", durum: "yeni", ilk: simdi, son: simdi }]),
    yayin_plani: JSON.stringify([{ videoId: "abcdefghijk", ts: simdi - 1000 }]),
    sosyal_hesap: JSON.stringify({ baglantilar: [{ id: "b1", sahip: "s1", gizli: "x.y" }], hesaplar: [{ id: "h1", b: "b1", org: "o1", kanal: "k1", platform: "tiktok", ad: "Kanal", acik: true }] }),
    anahtarlar: JSON.stringify({ RUNPOD_API_KEY: { v: "x.y" } }),
  };
  const b = bot(saglam);
  Object.assign(b.env, { YOUTUBE_CLIENT_ID: "c", YOUTUBE_CLIENT_SECRET: "gizli-cs", YOUTUBE_REFRESH_TOKEN: "gizli-rt", GITHUB_TOKEN: "gizli-gh", RUNPOD_API_KEY: "gizli-rp", GROQ_API_KEY: "gizli-gr" });
  const ag = [];
  globalThis.fetch = async (url, ek) => (ag.push(`${url} ${JSON.stringify([...new Headers(ek?.headers)])} ${ek?.body || ""}`), Response.json({}, { status: 401 }));
  const dene = async (x) => (await (await x.iste("/onarim/deneme?ekran=zamanlayici")).json()).hata;
  assert.equal(await dene(b), "");
  assert.deepEqual(b.yazilan, []);
  assert.ok(!/gizli-|telegram\.org|dispatches/.test(ag.join("\n")), ag.join("\n"));

  const kirik = bot({ ...saglam, yayin_plani: JSON.stringify([null]), uret_kuyruk: JSON.stringify([{ id: "a1", konu: "Dedemin gizli hatırası" }]) });
  assert.match(await dene(kirik), /^TypeError \(\w+\)$/); // yalnız hatanın adı ve yeri: günlük herkese açık
  assert.deepEqual(kirik.yazilan, []);
});

test("Telegram'ın reddedeceği ekran kusurludur", () => {
  const tus = (callback_data) => ({ inline_keyboard: [[{ text: "x", callback_data }]] });
  assert.equal(ekranKusuru({ text: "<b>Kuyruk</b> 3 &lt; 5", parse_mode: "HTML", reply_markup: tus("/kuyruk") }), "");
  assert.equal(ekranKusuru({ text: "3 < 5" }), "");
  for (const m of [{ text: " " }, { text: "<b>Kuyruk", parse_mode: "HTML" }, { text: "3 < 5", parse_mode: "HTML" }, { text: "<div>a</div>", parse_mode: "HTML" }, { text: "undefined iş" }, { text: "a", reply_markup: tus("/ş".repeat(30)) }]) assert.ok(ekranKusuru(m), JSON.stringify(m));
});

/** Canlı botun yerine geçen sunucu; sahte wrangler hangi sürümün canlı olduğunu dosyaya yazar. */
async function yayinla({ yeni, eski = () => ({}), yukleme = 0, redler = [], acilis = 300 }) {
  const klasor = mkdtempSync(join(tmpdir(), "yayin-"));
  const durum = join(klasor, "canli"), gunluk = join(klasor, "gunluk");
  writeFileSync(durum, "eski");
  writeFileSync(gunluk, "");
  writeFileSync(join(klasor, "wrangler.mjs"), `
    import { appendFileSync, readFileSync, writeFileSync } from "node:fs";
    const a = process.argv.slice(2), red = ${JSON.stringify(redler)}[readFileSync(${JSON.stringify(gunluk)}, "utf8").split("\\n").filter((x) => x.startsWith("deploy ")).length];
    appendFileSync(${JSON.stringify(gunluk)}, a.join(" ") + "\\n");
    if (a[0] === "deployments") console.log("uyarı\\n" + JSON.stringify({ author_email: "mert@ornek.com", versions: [{ version_id: "v-eski", percentage: 100 }] }));
    if (a[0] === "deploy" && red) { console.error(red + " mert@ornek.com"); process.exit(1); }
    if (a[0] === "deploy") { if (${yukleme}) process.exit(1); console.log("Worker Startup Time: ${acilis} ms"); console.log("Author: mert@ornek.com"); writeFileSync(${JSON.stringify(durum)}, "yeni"); }
    if (a[0] === "rollback") writeFileSync(${JSON.stringify(durum)}, "eski");
  `);
  const canli = () => readFileSync(durum, "utf8");
  const beklenen = createHmac("sha256", "cf").update("mert-engine-onarim-v1").digest("hex");
  const sunucu = createServer((req, res) => {
    const url = new URL(req.url, "http://x");
    assert.equal(req.headers["x-onarim"], beklenen);
    const ekran = url.searchParams.get("ekran");
    const r = (canli() === "yeni" ? yeni : eski)(ekran || url.pathname) || {};
    res.statusCode = r.durum || 200;
    res.end(JSON.stringify(url.pathname === "/saglik" ? { ok: true, ...r.saglik } : ekran ? { hata: r.hata || "" } : { surum: canli() === "yeni" ? "sha1" : "sha0", ekranlar: ["/panel", "/kuyruk"] }));
  });
  await new Promise((r) => sunucu.listen(0, r));
  const p = spawn(process.execPath, [fileURLToPath(new URL("../tools/onarim/yayinla.mjs", import.meta.url))], {
    env: { ...process.env, BOT_ADRESI: `http://127.0.0.1:${sunucu.address().port}`, WRANGLER: `${process.execPath} ${join(klasor, "wrangler.mjs")}`, ARA_MS: "1", GITHUB_SHA: "sha1", CLOUDFLARE_API_TOKEN: "cf" },
  });
  let cikti = "";
  p.stdout.on("data", (d) => (cikti += d));
  p.stderr.on("data", (d) => (cikti += d));
  const kod = await new Promise((r) => p.on("close", r));
  sunucu.close();
  assert.ok(!cikti.includes("mert@ornek.com") && !cikti.includes(beklenen), cikti);
  return { kod, cikti, canli: canli(), komutlar: readFileSync(gunluk, "utf8") };
}

test("sağlam sürüm yayında kalır", async () => {
  const s = await yayinla({ yeni: () => ({}) });
  assert.equal(s.kod, 0, s.cikti);
  assert.equal(s.canli, "yeni");
  assert.ok(!s.komutlar.includes("rollback"));
});

test("yayından sonra ilk yanıt eski sürümden gelirse bağlantı durumu yeniden sorulur, günlüğe düşer", async () => {
  let n = 0;
  const s = await yayinla({ yeni: (y) => (y === "/saglik" && ++n > 2 ? { saglik: { baglanti: "YouTube açık (süresiz izin)" } } : {}) });
  assert.equal(s.kod, 0, s.cikti);
  assert.match(s.cikti, /^Bağlantılar: YouTube açık \(süresiz izin\)$/m);
});

test("yeni sürümde ekran kırılırsa önceki sürüme dönülür ve iş kırmızı biter", async () => {
  const s = await yayinla({ yeni: (y) => (y === "/kuyruk" ? { hata: "Hata: x is not a function" } : {}) });
  assert.equal(s.kod, 1);
  assert.equal(s.canli, "eski");
  assert.match(s.komutlar, /rollback v-eski --yes/);
  assert.match(s.cikti, /Önceki sürüme dönüldü/);
});

test("hiç açılmayan bot da geri alınır", async () => {
  const s = await yayinla({ yeni: () => ({ durum: 500 }) });
  assert.deepEqual([s.kod, s.canli], [1, "eski"]);
});

test("yayından önce de kırık olan ekran ve bir kez tökezleyen istek geri dönüş sebebi değildir", async () => {
  const kirik = (y) => (y === "/kuyruk" ? { hata: "Hata: eski kusur" } : {});
  assert.deepEqual(((s) => [s.kod, s.canli])(await yayinla({ yeni: kirik, eski: kirik })), [0, "yeni"]);
  let n = 0;
  assert.deepEqual(((s) => [s.kod, s.canli])(await yayinla({ yeni: (y) => (y === "/panel" && n++ === 0 ? { durum: 503 } : {}) })), [0, "yeni"]);
});

test("günlük hak dolduysa (429) sürüm suçlanmaz; Cloudflare yüklemeyi reddederse geri dönülecek bir şey yoktur", async () => {
  assert.deepEqual(((s) => [s.kod, s.canli])(await yayinla({ yeni: () => ({ durum: 429 }), eski: () => ({ durum: 429 }) })), [0, "yeni"]);
  const s = await yayinla({ yeni: () => ({}), yukleme: 1 });
  assert.deepEqual([s.kod, s.canli, s.komutlar.includes("rollback")], [1, "eski", false]);
});

test("açılış süresi sınırı aşılırsa yayın iki kez daha denenir; başka hata hemen düşer", async () => {
  const UZUN = "Error: Script startup exceeded CPU time limit.\n [code: 10021]", kac = (s) => s.komutlar.split("\n").filter((x) => x.startsWith("deploy ")).length;
  const gecen = await yayinla({ yeni: () => ({}), redler: [UZUN, UZUN] });
  assert.deepEqual([gecen.kod, gecen.canli, kac(gecen)], [0, "yeni", 3], gecen.cikti);
  const dusen = await yayinla({ yeni: () => ({}), redler: [UZUN, UZUN, UZUN] });
  assert.deepEqual([dusen.kod, dusen.canli, kac(dusen)], [1, "eski", 3]);
  assert.match(dusen.cikti, /kabul etmedi/);
  const bozuk = await yayinla({ yeni: () => ({}), redler: ["Error: Unexpected token"] });
  assert.deepEqual([bozuk.kod, kac(bozuk)], [1, 1]);
  assert.match(bozuk.cikti, /Unexpected token/); // hatanın kendisi günlükte görünür
  assert.match((await yayinla({ yeni: () => ({}), acilis: 840 })).cikti, /açılışı 840 ms sürdü/);
  assert.doesNotMatch(gecen.cikti, /ms sürdü/);
});
