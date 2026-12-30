// Kapanan botun uyandırılması: tools/onarim/uyandir.mjs sahte Cloudflare'e karşı koşar, mühürlü yedek gerçek şifrelemeyle denenir.
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { createHash, createHmac } from "node:crypto";
import { appendFileSync, cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

process.env.CLOUDFLARE_API_TOKEN = "cf";
const { YEDEK_ANAHTAR, yedegiAc } = await import("../tools/onarim/sir.mjs");
const { sirYedekle } = await import("../video/telegram/sir_yedegi.js");
const { default: bot } = await import("../video/telegram/cloudflare_worker.js");
const { GIZLI_KAYIT } = await import("../video/telegram/kaset.js");
const KOK = fileURLToPath(new URL("..", import.meta.url));
const SIRLAR = { TELEGRAM_BOT_TOKEN: "7:gizli-jeton", GROQ_API_KEY: "gizli-ş-groq", YOUTUBE_REFRESH_TOKEN: "gizli-yt" };
const gun = (geri = 0) => new Date(Date.now() - geri * 86400000).toISOString().slice(0, 10);

const depoKur = (ek = {}) => {
  const store = new Map();
  return { store, ham: { ...SIRLAR, SURUM: "abc", YEDEK_ANAHTAR, ...ek, CHAT_MEMORY: { get: async (k, t) => { const v = store.get(k) ?? null; return v && t?.type === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v) } } };
};
const { store: yedekli, ham } = depoKur();
await sirYedekle(ham);

/** cf: { surumler: { kimlik: HTTP kodu }, canli: kimlik ya da null (silinmiş), sirlar }. Sahte wrangler aynı dosyayı değiştirir. */
async function kos(cf, neden = "", betik = "uyandir") {
  const klasor = mkdtempSync(join(tmpdir(), "uyandir-")), dosya = join(klasor, "cf.json"), giris = join(klasor, "video/telegram/giris.js"), istekler = join(klasor, "istekler");
  cpSync(join(KOK, "tools/onarim"), join(klasor, "tools/onarim"), { recursive: true });
  for (const k of ["telegram", "nobetci"]) mkdirSync(join(klasor, "video", k), { recursive: true });
  cpSync(join(KOK, "video/telegram/giris.js"), giris);
  const oku = () => JSON.parse(readFileSync(dosya, "utf8"));
  writeFileSync(dosya, JSON.stringify({ komutlar: [], sirlar: Object.keys(SIRLAR), konan: {}, saglik: { ok: true, nobet: new Date().toISOString(), dis_nobet: gun() }, ...cf }));
  writeFileSync(istekler, "");
  const kaydet = (url, status) => appendFileSync(istekler, `${JSON.stringify({ request: { url, method: "POST" }, response: { status } })}\n`);
  writeFileSync(join(klasor, "wrangler.mjs"), `
    import { readFileSync, writeFileSync } from "node:fs";
    const a = process.argv.slice(2), d = JSON.parse(readFileSync(${JSON.stringify(dosya)}, "utf8")), nerede = process.cwd().split("/").pop();
    d.komutlar.push([nerede, ...a.map((x) => x.replace(/^(SURUM|ONARIM_OZET|YEDEK_ANAHTAR):.*/, "$1"))].join(" "));
    const bitir = (kod) => { writeFileSync(${JSON.stringify(dosya)}, JSON.stringify(d)); process.exit(kod); };
    if (a[0] === "deployments") console.log("uyarı\\n" + JSON.stringify(Object.keys(d.surumler).map((v, i) => ({ created_on: new Date(1e12 - i * 1000).toISOString(), versions: [{ version_id: v, percentage: 100 }] })).reverse()));
    if (a[0] === "rollback") { if (!(a[1] in d.surumler)) bitir(1); d.canli = a[1]; }
    if (a[0] === "deploy" && nerede === "telegram") { if (d.yayinOlmaz) bitir(1); const kapali = readFileSync("giris.js", "utf8").includes("tatbikat"); d.canli = "yeni"; d.surumler.yeni = kapali && !d.kapanmaz ? 500 : 200; }
    if (a[0] === "secret" && a[1] === "list") console.log(JSON.stringify(d.sirlar.map((name) => ({ name, type: "secret_text" }))));
    if (a[0] === "secret" && a[1] === "bulk") { d.konan = JSON.parse(readFileSync(0, "utf8")); d.sirlar.push(...Object.keys(d.konan)); }
    if (a[0] === "tail" && !d.kayitKopuk) {
      let n = 0;
      setInterval(() => { const l = readFileSync(${JSON.stringify(istekler)}, "utf8").split("\\n").slice(0, -1); for (; n < l.length; n++) console.log(JSON.stringify({ outcome: "ok", event: JSON.parse(l[n]) }, null, 4)); }, 5);
    } else bitir(0);`);
  const sonuc = [];
  const sunucu = createServer(async (req, res) => {
    const govde = [];
    for await (const p of req) govde.push(p);
    if (req.url.endsWith("/tokens/verify")) {
      const y = cf.cfAnahtar?.[req.url.split("/")[1]] ?? { success: req.url.startsWith("/user/"), result: { status: "active" } };
      return res.writeHead(typeof y === "number" ? y : y.success ? 200 : 401).end(JSON.stringify(y));
    }
    if (req.url === "/tatbikat_izleme") {
      const adres = `http://${req.headers.host}`;
      kaydet(`${adres}/tatbikat_izleme`, 401);
      for (const ic of [`${adres}/onarim/yama`, "https://yazar/", "https://ortak/kuyruk"]) kaydet(ic, 200); // onarıcının ve botun kendi istekleri kullanım sayılmaz
      if (cf.kullaniliyor) kaydet(`${adres}/`, 200);
      return res.writeHead(401).end();
    }
    const d = oku(), kod = d.canli ? d.surumler[d.canli] : 404;
    if (d.uyandiran && d.canli === "yeni" && !--d.uyandiran) d.canli = "a"; // tatbikatta nöbetçinin çağırdığı uyandırıcı
    if (d.uyandiran !== undefined) writeFileSync(dosya, JSON.stringify(d));
    if (kod !== 200) return res.writeHead(kod).end("kapalı");
    if (["/onarim/sonuc", "/onarim/anahtar"].includes(req.url)) sonuc.push(JSON.parse(Buffer.concat(govde)));
    const yanit = { "/onarim/sir": yedekli.get("anahtar_yedegi"), "/onarim/durum": JSON.stringify({ uretiyor: Boolean(d.uretiyor) }), "/onarim/deneme": JSON.stringify({ surum: d.canli }) }[req.url];
    res.writeHead(200).end(yanit || JSON.stringify(d.saglik));
  });
  await new Promise((r) => sunucu.listen(0, "127.0.0.1", r));
  const p = spawn(process.execPath, [`tools/onarim/${betik}.mjs`], { cwd: klasor, env: { EN_COK_MS: "1500", SESSIZ_MS: "100", IZLEME_MS: "3000", PATH: process.env.PATH, HOME: klasor, CLOUDFLARE_API_TOKEN: "cf", ARA_MS: "1", NEDEN: neden, CLOUDFLARE_ACCOUNT_ID: "hesap", BOT_ADRESI: `http://127.0.0.1:${sunucu.address().port}`, CF_ADRESI: `http://127.0.0.1:${sunucu.address().port}`, WRANGLER: `${process.execPath} ${join(klasor, "wrangler.mjs")}` } });
  let cikti = "";
  for (const akis of [p.stdout, p.stderr]) akis.on("data", (x) => (cikti += x));
  const kod = await new Promise((r) => p.on("close", r));
  sunucu.close();
  const son = { ...oku(), cikti, sonuc, kod };
  assert.equal(readFileSync(giris, "utf8"), readFileSync(join(KOK, "video/telegram/giris.js"), "utf8"), "tatbikat kaynağı eski hâline getirir");
  rmSync(klasor, { recursive: true, force: true });
  for (const gizli of Object.values(SIRLAR)) assert.ok(!cikti.includes(gizli), "günlük herkese açık");
  return son;
}

test("sağlam bota dokunulmaz; geçici arıza ve dolan günlük hak kapanma sayılmaz", async () => {
  for (const kod of [200, 429, 520]) {
    const s = await kos({ surumler: { a: kod, b: 200 }, canli: "a" });
    assert.deepEqual([s.canli, s.komutlar], ["a", []], String(kod));
    assert.match(s.cikti, /Bot açık/);
  }
  const s = await kos({ surumler: { a: 200 }, canli: "a", saglik: { ok: true, nobet: new Date().toISOString(), dis_nobet: gun(), otopilot: "deneme, bugün 0/3 pod" } });
  assert.match(s.cikti, /Otopilot: deneme, bugün 0\/3 pod\n[\s\S]*Bot açık/);
});

test("açılmayan bot, çalışan en yakın önceki sürüme döner; bozuk olanlar atlanır", async () => {
  for (const kod of [500, 503]) {
    const s = await kos({ surumler: { a: kod, b: 500, c: 503, d: 200, e: 200 }, canli: "a" });
    assert.equal(s.canli, "d");
    assert.match(s.cikti, /önceki sürüme dönüldü/);
    assert.deepEqual([s.sonuc.length, s.sonuc[0].durum], [1, "uyandi"]);
  }
});

test("hiçbir sürüm açılmıyorsa bulunduğu sürümde kalır ve bunu söyler", async () => {
  const s = await kos({ surumler: { a: 500, b: 500 }, canli: "a" });
  assert.equal(s.canli, "a");
  assert.match(s.cikti, /::error::Canlı bot uyandırılamadı/);
});

test("silinen bot yeniden kurulur, gizli değerleri yedekten geri konur, nöbetçi yeniden bağlanır", async () => {
  const s = await kos({ surumler: {}, canli: null, sirlar: ["GROQ_API_KEY"] });
  assert.equal(s.canli, "yeni");
  const { GROQ_API_KEY, ...eksik } = SIRLAR;
  assert.deepEqual(s.konan, eksik, "canlıda duran değere dokunulmaz");
  assert.deepEqual(s.komutlar, ["telegram deploy --var SURUM --var ONARIM_OZET --var YEDEK_ANAHTAR", "telegram secret list", "telegram secret bulk", "nobetci deploy"]);
  assert.match(s.cikti, /2 gizli değer yedekten geri kondu[\s\S]*yeniden kuruldu/);
  assert.match(s.sonuc[0].yeni.yer, /yeniden kuruldu/);
  assert.match((await kos({ surumler: {}, canli: null, yayinOlmaz: true })).cikti, /::error::Canlı bot uyandırılamadı/);
});

test("duran zamanlayıcı yeniden kurulur, duran nöbetçi yeniden yayınlanır", async () => {
  const saglam = { surumler: { a: 200 }, canli: "a" }, saglik = { ok: true, nobet: new Date().toISOString(), dis_nobet: gun(1) };
  assert.deepEqual((await kos({ ...saglam, saglik })).komutlar, []);
  assert.deepEqual((await kos({ ...saglam, saglik }, "zaman")).komutlar, ["telegram triggers deploy"]);
  assert.deepEqual((await kos({ ...saglam, saglik: { ...saglik, nobet: new Date(Date.now() - 2 * 3600000).toISOString() } })).komutlar, ["telegram triggers deploy"]);
  assert.deepEqual((await kos({ ...saglam, saglik: { ...saglik, dis_nobet: gun(2) } })).komutlar, ["nobetci deploy"]);
  assert.deepEqual((await kos({ ...saglam, saglik: { ok: true } })).komutlar, [], "eski sürüm bu alanları vermez");
});

test("tatbikat: bot kapatılır, dışarıdan uyandırıldığı görülür; uyanmazsa sağlam sürüm geri konur, şart uymazsa bota dokunulmaz", async () => {
  const saglam = { surumler: { a: 200, z: 200 }, canli: "a" }, tatbikat = (ek) => kos({ ...saglam, ...ek }, "", "uyandir_tatbikat");
  const s = await tatbikat({ uyandiran: 6 });
  assert.deepEqual([s.kod, s.canli], [0, "a"], s.cikti);
  assert.match(s.cikti, /3 gizli değer tam[\s\S]*bot kapandı[\s\S]*Tatbikat başarılı/);
  assert.ok(!s.komutlar.some((k) => k.includes("rollback")));
  const u = await tatbikat({});
  assert.deepEqual([u.kod, u.canli], [1, "a"]);
  assert.match(u.cikti, /uyanmadı; sağlam sürüm buradan geri kondu/);
  for (const ek of [{ uretiyor: true }, { sirlar: ["GROQ_API_KEY"] }, { saglik: { ok: true, dis_nobet: "" } }]) {
    const x = await tatbikat(ek);
    assert.deepEqual([x.kod, x.canli, x.komutlar.some((k) => k.includes("deploy --var"))], [1, "a", false], x.cikti);
  }
  for (const [ek, neden] of [[{ kullaniliyor: true }, /şu an kullanılıyor/], [{ kayitKopuk: true }, /izlenemedi/]]) {
    const x = await tatbikat(ek);
    assert.deepEqual([x.kod, x.canli, x.komutlar.some((k) => k.includes("deploy --var"))], [1, "a", false], x.cikti);
    assert.match(x.cikti, neden);
  }
});

test("gizli değerler mühürlü saklanır: bot açamaz, yalnız yayın anahtarı açar; değişince yenilenir, anahtarsız bot yedeği ezmez", async () => {
  const kutu = yedekli.get("anahtar_yedegi");
  assert.match([...yedekli.keys()].join(), GIZLI_KAYIT, "hata kasetine ve yamaya girmez");
  for (const gizli of Object.values(SIRLAR)) assert.ok(!kutu.includes(gizli));
  assert.deepEqual(yedegiAc(JSON.parse(kutu)), SIRLAR, "yayında verilen değerler yedeğe girmez");
  await sirYedekle(ham);
  assert.equal(yedekli.get("anahtar_yedegi"), kutu, "değişmeyen yedek yeniden yazılmaz");
  await sirYedekle({ ...ham, GROQ_API_KEY: "yenisi" });
  assert.equal(yedegiAc(JSON.parse(yedekli.get("anahtar_yedegi"))).GROQ_API_KEY, "yenisi");
  const yeni = yedekli.get("anahtar_yedegi");
  await sirYedekle({ ...ham, TELEGRAM_BOT_TOKEN: undefined });
  await sirYedekle({ ...ham, YEDEK_ANAHTAR: undefined });
  assert.equal(yedekli.get("anahtar_yedegi"), yeni);
  yedekli.set("anahtar_yedegi", kutu);
});

test("mühürlü yedek dışarıya yalnız yayın anahtarıyla verilir; anahtarsız doğan bot da verebilir", async () => {
  const anahtar = createHmac("sha256", "cf").update("mert-engine-onarim-v1").digest("hex");
  const { TELEGRAM_BOT_TOKEN, GROQ_API_KEY, YOUTUBE_REFRESH_TOKEN, ...ciplak } = ham;
  const env = { ...ciplak, ONARIM_OZET: createHash("sha256").update(anahtar).digest("hex") };
  const iste = (headers) => bot.fetch(new Request("https://w/onarim/sir", { headers }), env, {});
  assert.equal((await iste({})).status, 401);
  assert.equal((await iste({ "x-onarim": "x" })).status, 401);
  assert.deepEqual(yedegiAc(await (await iste({ "x-onarim": anahtar })).json()), SIRLAR);
});

test("biten Cloudflare anahtarı önceden haber verilir: süresiz, uzun ömürlü ya da sorulamayan anahtarda susulur", async () => {
  const saglam = { surumler: { a: 200 }, canli: "a" }, bitis = (gunSonra) => ({ success: true, result: { status: "active", expires_on: new Date(Date.now() + (gunSonra + 0.5) * 86400000).toISOString() } });
  const kalan = async (cfAnahtar) => (await kos({ ...saglam, cfAnahtar })).sonuc;
  assert.deepEqual(await kalan({ user: bitis(9) }), [{ kalan: 9 }]);
  assert.deepEqual(await kalan({ user: { success: false }, accounts: bitis(3) }), [{ kalan: 3 }], "hesaba ait anahtar öbür adresten sorulur");
  assert.deepEqual(await kalan({ user: { success: false }, accounts: { success: false } }), [{ kalan: 0 }]);
  for (const x of [undefined, { user: bitis(60) }, { user: 503 }, { user: 429 }]) assert.deepEqual(await kalan(x), [], JSON.stringify(x));

  const anahtar = createHmac("sha256", "cf").update("mert-engine-onarim-v1").digest("hex"), tg = [];
  const env = { ...ham, ONARIM_OZET: createHash("sha256").update(anahtar).digest("hex") };
  globalThis.fetch = async (_url, { body }) => (tg.push(JSON.parse(body)), Response.json({ ok: true, result: {} }));
  const bildir = (kalanGun, headers = { "x-onarim": anahtar }) => bot.fetch(new Request("https://w/onarim/anahtar", { method: "POST", headers, body: JSON.stringify({ kalan: kalanGun }) }), env, {});
  assert.equal((await bildir(9, {})).status, 401);
  await bildir(9);
  await bildir(8);
  assert.equal(tg.length, 1, "üç günde bir");
  assert.match(tg[0].text, /9 GÜN SONRA BİTİYOR/);
  assert.ok(tg[0].reply_markup.inline_keyboard.flat().every((d) => d.url.startsWith("https://")));
});
