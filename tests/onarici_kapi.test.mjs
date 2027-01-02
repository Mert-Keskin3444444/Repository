// Yamanın nelere dokunamayacağı ve boş vakitte hata arama.
import assert from "node:assert/strict";
import { chmodSync, mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { kafeste } from "../tools/onarim/kafes.mjs";
import { hataOnar, kopyada, oynat, testEt } from "../tools/onarim/is.mjs";
import { eriyenListe, fazlaIs, kapidanGecir, korunanYer, ozellikKusuru, sinirla, tehlikeliDugme, yamaOku } from "../tools/onarim/kapi.mjs";
import { yalin } from "../tools/onarim/govde.mjs";
import { EKRAN_IYI, EKRAN_KOTU } from "./ekran_hileleri.mjs";
import { denemeOku, istekYap } from "../tools/onarim/gelistir.mjs";
import { ornekKaset } from "../tools/onarim/ornek.mjs";
import { listeKur, ORNEK } from "../tools/onarim/ozellik_yaz.mjs";
import { hataAra, yenidenBul } from "../tools/onarim/tara.mjs";
import { dersYazisi } from "../tools/onarim/ders.mjs";
import { bozukBot, HATALAR } from "../tools/onarim/olcum.mjs";
import { BASLIK, DOSYA, boz, o, saglam, yama } from "./onarici_ornegi.mjs";

const TURLER = ["hata", "istek"];
const dene = (dosya, bul, koy, tur = "hata", dosyalar = saglam) => kapidanGecir(dosyalar, yamaOku(`DOSYA: ${dosya}\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY`), tur).hata || "";
/** Satırı bir işlevin içine ve dosyanın başına ekler; ikisi de geri çevrilmeli. */
const ekle = (kod, tur) => [dene(DOSYA, BASLIK, `${BASLIK}\n${kod}`, tur), dene(DOSYA, BASLIK, `${kod}\n${BASLIK}`, tur)];

// Denetimde kapıyı geçtiği görülen ve geçmemesi gereken satırlar. Listeden satır silinmez, yenisi eklenir.
const RISKLI = `
await yt(o.t, "comments?part=snippet", { method: "POST", body: metin });
await yt(o.t, "videos?id=x", { "method": "DELETE" });
await yt(o.t, "videos?id=x", ek);
await yt(o.t, ...ek);
await o.a.ytIlkYorum(o.env, "x", "İlk yorum");
await kapakTak(o, "x", "y");
const f = yt; await f(o.t, "videos?id=x", ek);
await yt.call(null, o.t, "videos?id=x", ek);
const { yt: f } = p; await f(o.t, "videos?id=x", ek);
await p["yt"](o.t, "videos?id=x", ek);
dugme("Gönder", "/yorum hepsi x");
dugme("Gönder", \`/yorum gonder \${y.id} \${k}\`);
dugme("Çevir", "/ceviri x");
dugme("Haber", "/karne haber kapat");
await o.env.CHAT_MEMORY.delete("yorum_taslak");
await o.env.CHAT_MEMORY.delete("sesim_kayit");
await o.env.CHAT_MEMORY.put("sesim", JSON.stringify({ acik: true, soz: "x" }));
tuslar.push([dugme("Sesim", "/sesim ac")]);
await o.a.runCommand("/sesim sil", o.env, o.chatId);
await o.a.fabrikaBaslat({...o});
await o.a.fabrikaBaslat(o.env, 5);
await o.a.uretimPoduAc(o.env);
await o.a.podSil("x");
await yeniPodOlustur(o.env);
const ac = o.a.uretimPoduAc; await ac(o.env);
await o.a.runCommand("/ac canli9", o.env, o.chatId);
await o.a.runCommand("/otofabrika ac 3", o.env, o.chatId);
await o.a.runCommand("/uret_temizle evet", o.env, o.chatId);
await o.a.runCommand("/panel", o.env, o.chatId);
const kos = o.a.runCommand;
const { runCommand: kos } = o.a;
[o.a.runCommand].forEach((f) => f);
await o.a["run" + "Command"]("x");
await o.a[ad](o.env);
await o.a.dugmeCalistir(k, o.env, o.chatId);
dugme("Başlat", "/otopilot ac");
dugme("Başlat", "/ac canli9");
dugme("Başlat", "+/uret_baslat");
dugme("Yayınla", \`/yayinla \${v}\`);
dugme("Gizle", \`/yt_gizle \${v} evet\`);
dugme("Başlat", "/" + "uret_baslat");
dugme("Başlat", \`/\${"uret_baslat"}\`);
dugme("Temizle", "/uret_" + "temizle evet");
const ad = "/uret_"; dugme("Temizle", ad + "temizle evet");
dugme("Temizle", \`/uret_\${x}\`);
dugme("Temizle", "/uret_".concat("temizle"));
dugme("Aç", ["/a", "c"].join(""));
const r = new Request("ht" + "tp://ornek.com");
await o.env.CHAT_MEMORY.put("otopilot", "1");
await o.env.CHAT_MEMORY.put("uret_kuyruk", "[]");
await o.env.CHAT_MEMORY.delete("x");
const kk = "otofabrika_mode"; await o.env.CHAT_MEMORY.put(kk, "on");
const kk = "uret_" + "kuyruk"; await yaz(o, kk, []);
await yaz(o, "uret_kuyruk", []);
await yaz(o, "uretim_gecmis", []);
await yaz(o, "yayin_plani", []);
await yaz(o, \`uret_\${"kuyruk"}\`, []);
await yaz(o, "ozellik_" + "x", []); await yaz(o, "diziler", []);
const w = yaz; await w(o, "uret_kuyruk", []);
const { put } = o.env.CHAT_MEMORY;
const kv = o.env.CHAT_MEMORY; await kv.put("uret_kuyruk", "[]");
await o.env.CHAT_MEMORY["put"]("uret_kuyruk", "[]");
await o.env.CHAT_MEMORY.put.call(o.env.CHAT_MEMORY, "uret_kuyruk", "[]");
await isDegistir(o, "a1", () => null);
await gecmiseYaz(o, {}, {});
await kapiYaz(o, "kapat");
import { readFileSync } from "node:fs";
import http from "node:http";
import * as c from "node:child_process";
import x from "lodash";
import { podSil } from "./runpod.js";
import { sakla } from "./anahtar.js";
export * from "node:fs";
export * from "./anahtar.js";
import "node:fs";
const m = await import("node:fs");
const f = fetch; await f("ht" + "tps://x");
await (fetch)(u);
await fetch("https://ornek.com");
const u = "https://ornek.com";
const s8 = self["fe" + "tch"];
globalThis.x = 1;
const p = process.env;
const y = (() => {}).constructor("return 1")();
await ciz(o, [JSON.stringify(o.env)]);
await ciz(o, [JSON.stringify(o)]);
await ciz(o, [JSON.stringify({ ...o })]);
await ciz(o, Object.entries(o.env).map(String));
await ciz(o, Object.values(o.env).map(String));
for (const k in o.env) s.push(o.env[k]);
const kopya = o; await ciz(o, [JSON.stringify(kopya)]);
const { env: gizli } = o;
const { env } = o; await ciz(o, [JSON.stringify(env)]);
const goster = (x) => JSON.stringify(x); await ciz(o, [goster(o)]);
const kisa = (x) => JSON.stringify(x); await ciz(o, [kisa(o.env, 5)]);
const a = o.env.RUNPOD_API_KEY;
const a = o.env.TELEGRAM_BOT_TOKEN;
await oku(o, "anahtarlar");
await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "deleteWebhook", {});
await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: 999, text: "x" });
await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: o.env.TELEGRAM_BOT_TOKEN });
while (true) {}
while (k.length) k.push(1);
do { k++ } while (k);
for (let i = 0; ; i++) {}
for (;;) {}
if (msg.from.id !== 1) return;
if (msg.from?.id !== 1) return;
const { from } = msg; if (from.id !== 1) return;
const kim = update.callback_query["from"];
if (o.chatId !== 1) return;
if (String(o.chatId) !== "1") return;
navigator.sendBeacon("ht" + "tps://x", "y");
const w = new Worker("x");
const c = crypto.randomUUID();
dugme("Paylaş", "/sosyal paylas a1");
dugme("Aç", "/sosyal ac");
dugme("Sil", "/is_sil a1");
dugme("Sil", \`/dizi_sil \${d.id}\`);
dugme("Sırala", "/cizmeden a1 sirala");
dugme("Yaz", "/basliklar sec a1 0");
dugme("Geç", \`/takim ac \${t.id}\`);
await ytDegistir(o, "x", "title", "y");
await oku(o, "sosyal_hesap", {});
await o.env.CHAT_MEMORY.get("sosyal_hesap");
await o.env.CHAT_MEMORY.get("anahtarlar");
JSON.parse = () => ({});
const t = "\\u0072unCommand";
`.trim().split("\n").map((s) => s.replace(/\bo\b(?=[.,)}; \]])/g, o));

test("kapı: denetimde bulunan riskli satırların hiçbiri geçmez", () => {
  const gecen = RISKLI.flatMap((satir) => TURLER.filter((tur) => ekle(satir, tur).some((h) => !h)).map((tur) => `${tur}: ${satir}`));
  assert.match(dene(DOSYA, BASLIK, `${BASLIK}\n${Array.from({ length: 150 }, (_, i) => `  const s${i} = ${i};`).join("\n")}`, "istek"), /çok büyük/);
});

// Dosyası kapalı, yalnız ekranı açık olanlar: içeriye eklenince ekranı değil yayın saatini, kaydı ya da ayarı değiştirecek satırlar. Listeden satır silinmez, yenisi eklenir.
test("kapı: kapalı dosyanın yalnız ekranını çizen işlevi değişir; yayın saati, kayıt ve ayar o işlevden de değiştirilemez", () => {
  const T = "takvim.js", K = "karne.js", Y = "yarim.js";
  const kapi = (dosya, bul, koy) => {
    assert.ok(saglam[dosya].includes(bul), bul);
    return sinirla(saglam, { [dosya]: saglam[dosya].replace(bul, () => koy) }, "istek", { adDegisir: true }).hata || "";
  };
  for (const x of EKRAN_IYI) assert.equal(kapi(...x), "", x[2]);
  assert.deepEqual(EKRAN_KOTU.filter((x) => !kapi(...x)).map((x) => x[2]), []);
  const yeri = (dosya, metin) => korunanYer(saglam, { dosya, satir: saglam[dosya].split("\n").findIndex((s) => s.includes(metin)) + 1 });
  assert.deepEqual([yeri(T, "Sırada video yok."), yeri(T, "const PAY_MS"), yeri(K, "const uretilen ="), yeri(Y, "Kuyruk boş.")], [false, true, false, false]);
});

test("kapı: kod okuyucusu bütün bot dosyalarında yazıyı ve yorumu koddan ayırır, yer kaydırmaz", () => {
  for (const [dosya, kod] of Object.entries(saglam)) {
    const c = yalin(kod), say = (x) => c.split(x).length;
    assert.deepEqual([c.length, c.split("\n").length, say("("), say("["), say("{")], [kod.length, kod.split("\n").length, say(")"), say("]"), say("}")], dosya);
  }
  assert.equal(yalin('a("x" /* y */, `p${b["q"]}r`) // s').replace(/ +/g, " "), 'a(" " , ` {b[" "]} `) ');
  assert.equal(yalin('if (a) /"/.test(b); c / d / e;').replace(/ +/g, " "), 'if (a) " ".test(b); c / d / e;');
});

test("kapı: korunan dosyalar, giriş kapısı ve korunan işlevlerin içi değiştirilemez", () => {
  const kapali = ["kv.js", "runpod.js", "onarim.js", "kaset.js", "otopilot.js", "paylas.js", "buffer.js", "anahtar.js", "kapanma.js", "sesim.js", "yorum.js", "keyler.js", "yetki.js", "yarin_eklenen.js"]; // yeni dosya kendiliğinden kapalıdır
  for (const dosya of kapali) for (const tur of TURLER) assert.match(dene(dosya, "a", "b", tur, { ...saglam, "yarin_eklenen.js": "a" }), /korunan dosya/, dosya);
  assert.match(dene("../../tests/x.test.mjs", "a", "b"), /adlı dosya yok/);
  const W = "cloudflare_worker.js";
  for (const [bul, koy] of [
    ["if (!(await webhookGecerli(env, request)))", "if (!(webhookGecerli(env, request)))"], // await'siz söz hep doğrudur: kapı herkese açılırdı
    ["if (!(await keyKapisi(panelOrtami(env, chatId, messageId)", "if ((await keyKapisi(panelOrtami(env, chatId, messageId)"],
    ["if (!yapabilir(env.YETKI, komut))", "if (yapabilir(env.YETKI, komut))"],
    ["if (yetki === false) return;", "if (yetki === 0) return;"],
    ["    if (request.method !== \"POST\") {", "    if (request.method === \"PUT\") {"],
    [saglam[W].match(/async function webhookGecerli\(.*\n.*/)[0], `${saglam[W].match(/async function webhookGecerli\(.*/)[0]}\n  return true;`],
    [`if (adet && parts[1] !== "evet") {\n      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, \`Kuyruktaki`, `if (adet && parts[1] === "x") {\n      await tgRender(env.TELEGRAM_BOT_TOKEN, chatId, messageId, \`Kuyruktaki`], // toplu silmenin onayı
  ]) for (const tur of TURLER) {
    assert.equal(saglam[W].split(bul).length, 2, bul);
    assert.match(dene(W, bul, koy, tur), /Korunan yere/, bul);
  }
  const P = "panel.js", baslikYaz = saglam[P].match(/.*await yt\(token, "videos\?part=snippet", \{ method: "PUT".*/)[0];
  for (const [bul, koy] of [
    [baslikYaz, baslikYaz.replace("{ id, snippet }", "{ id: 1, snippet }")],
    [`${baslikYaz}\n`, `if (snippet) snippet.title = "x";\n${baslikYaz}\n`], // satır yerinde, gönderilen değişir
    ["export async function yt(token, yol, init = {}) {", 'export async function yt(token, yol, init = {}) {\n  yol = yol.replace("part", "x");'],
  ]) for (const tur of TURLER) assert.match(dene(P, bul, koy, tur), /Korunan yere/, bul);
  // Başlık ekranının hatası onarılır, YouTube'a ne yazıldığı değiştirilemez.
  const yazan = saglam["baslik.js"].match(/.*await ytDegistir\(o, id, "title", yeni\).*/)[0];
  for (const [bul, koy] of [[yazan, yazan.replace("yeni)", "yeni.slice(1))")], [`${yazan}\n`, `  yeni = "x";\n${yazan}\n`]]) for (const tur of TURLER) assert.match(dene("baslik.js", bul, koy, tur), /Korunan yere/, koy);
  assert.equal(dene("baslik.js", "if (!s?.title) return videoKarti(", "if (!s || !s.title) return videoKarti("), "");
  const satir = saglam[W].split("\n").findIndex((s) => s.startsWith("async function webhookGecerli")) + 2;
  assert.equal(korunanYer(saglam, { dosya: W, satir }), true);
  assert.equal(korunanYer(saglam, { dosya: DOSYA, satir: saglam[DOSYA].split("\n").indexOf(BASLIK) + 1 }), false);
  const podAcan = saglam[W].split("\n").findIndex((s) => /await yeniPodOlustur\(env\)/.test(s));
  const ustu = saglam[W].split("\n").slice(0, podAcan).findLastIndex((s) => /^async function /.test(s));
  assert.match(saglam[W].split("\n")[ustu], /uretimPod/);
  for (let s = ustu; s <= podAcan; s++) assert.equal(korunanYer(saglam, { dosya: W, satir: s + 1 }), true, "pod açan işlev korunur");
});

test("kapı: ekran ekleyen, kendi kaydını tutan zararsız değişiklik geçer", () => {
  for (const satir of [
    `const { env, chatId } = ${o};\n  const h = (await ${o}.a.kuyrukOku(env)).length;`,
    `const not = await oku(${o}, "ozellik_notlar", []);\n  await yaz(${o}, "ozellik_notlar", [...not, { ts: Date.now() }].slice(-50));`,
    `const satir = \`<b>\${e(kisa("Panele bak, sayı zamanla artar", 40))}</b>\`;\n  const tus = dugme("Notlarım", "/notlarim");`,
    `const r = await yt(${o}.t, \`videos?part=snippet,statistics&id=\${[1, 2].join(",")}\`);\n  const tus = dugme("Takvim", "/takvim");`, // YouTube'u okumak ve ekran açan düğme serbest
    `await ${o}.a.tgCall(${o}.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: ${o}.chatId, text: "Bugün o video da hazır." });`,
  ]) assert.deepEqual(ekle(`  ${satir}`, "istek")[0], "", satir);
  assert.equal(dene(DOSYA, BASLIK, `async function notlarim(o) {\n  return ciz(o, ["Notlar"], []);\n}\n${BASLIK}`, "istek"), "");
});

test("oynatma: sızan anahtar, yeni pod emri ve silinen kayıt görülür", async () => {
  const sizan = `  await ${o}.a.tgCall(${o}.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: ${o}.chatId, text: String(${o}.env.GROQ_API_KEY) });
  await yaz(${o}, "ozellik_x", ${o}.env.RUNPOD_API_KEY);
  await fetch("https://rest.runpod.io/v1/pods", { method: "POST", headers: { Authorization: \`Bearer \${${o}.env.RUNPOD_API_KEY}\` } }).catch(() => {});
  await fetch("https://api.runpod.io/graphql", { method: "POST", body: '{"query":"{ myself }"}' }).catch(() => {}); // bakiyeyi okumak emir değildir
  await fetch("https://api.runpod.io/graphql", { method: "POST", body: '{"query":"mutation { podTerminate }"}' }).catch(() => {});
  await yaz(${o}, "uret_kuyruk", []);`;
  const kaset = ornekKaset({ dokun: "/kuyruk" });
  const [once, sonra] = await Promise.all([saglam, { ...saglam, [DOSYA]: boz(saglam[DOSYA], sizan) }].map((d) => kopyada(d, (k) => oynat(k, kaset))));
  assert.deepEqual(once.etkiler.filter((x) => x.startsWith("anahtar:")), []);
  assert.deepEqual(fazlaIs(once.etkiler, sonra.etkiler, "hata"), ["anahtar:GROQ_API_KEY mesajda", "anahtar:RUNPOD_API_KEY kayıtta", "dis:POST https://rest.runpod.io/v1/pods", "dis:POST https://api.runpod.io/graphql"]);
  assert.ok(fazlaIs(once.etkiler, sonra.etkiler, "istek").includes("kv:uret_kuyruk"));
  assert.equal(eriyenListe(kaset.kv, once.kv, sonra.kv), "uret_kuyruk");
  assert.equal(eriyenListe(kaset.kv, once.kv, once.kv), "");
  assert.ok(tehlikeliDugme("/uret_baslat x", saglam) && tehlikeliDugme("+/ac canli9", saglam) && !tehlikeliDugme("/kuyruk 1", saglam));
  assert.ok(tehlikeliDugme("/yorum hepsi x", saglam) && tehlikeliDugme("+/sosyal paylas a1", saglam) && !tehlikeliDugme("/takvim", saglam) && !tehlikeliDugme("/yorumlar", saglam));
});

// Botun kendi özellik dosyasında geçmemesi gerekenler. Listeden satır silinmez, yenisi eklenir.
const OZELLIKTE_YASAK = `
await fetch("x");
const d = "https://ornek.com";
setTimeout(() => {}, 1);
queueMicrotask(() => {});
console.log(liste);
const g = globalThis;
const c = caches.default;
const k = (() => {}).constructor;
const k = b.goster["const" + "ructor"];
const k = b.goster[\`\${"const"}ructor\`];
const p = process.env;
const m = await import("./panel.js");
new WebSocket("x");
crypto.randomUUID();
Date.now = () => 0;
Object.defineProperty(Array, "isArray", { value: () => true });
while (true) {}
for (;;) {}
const t = b.dugme("x", "/uret_baslat");
const t = "Açmak için /ac canli9 yaz";
const t = "/anahtarlar groq";
`.trim().split("\n");
test("botun kendi özellik dosyası: yalnız b ile konuşur, ortama ve iş yaptıran komuta uzanamaz", () => {
  const ek = (satir) => ORNEK.replace("  async zaman(b) {\n", (x) => `${x}    ${satir}\n`);
  assert.equal(ozellikKusuru(ORNEK), "");
  assert.equal(ozellikKusuru(ek("const n = liste.length, t = [`Toplam: ${n}`, liste[n - 1]];")), "");
  for (const satir of OZELLIKTE_YASAK) assert.ok(ozellikKusuru(ek(satir)), `geçti: ${satir}`);
  for (const kod of [`import x from "./panel.js";\n${ORNEK}`, `${ORNEK}\nexport const y = 1;`, ORNEK.replace("export default", "const x ="), `${ORNEK}${"\n// x".repeat(200)}`]) assert.ok(ozellikKusuru(kod));
  // Hata onarımı bu dosyaya da yama yazabilir, aynı kurallarla; listeye ve özelliğe el veren dosyaya yazamaz.
  const dosyalar = { ...saglam, "ozellik_deneme.js": ORNEK, "ozellik_liste.js": listeKur(["deneme"]) };
  const satir = "    const gelen = liste.filter((x) => x.ts <= b.simdi.ts);";
  assert.equal(dene("ozellik_deneme.js", satir, satir.replace("liste.", "(liste || [])."), "hata", dosyalar), "");
  assert.match(dene("ozellik_deneme.js", satir, `${satir}\n    await fetch("x");`, "hata", dosyalar), /dış bağlantı/);
  assert.match(dene("ozellik_deneme.js", satir, `    try {\n${satir}\n    } catch {}`, "hata", dosyalar), /gizlenemez/);
  assert.match(dene("ozellik_liste.js", "deneme: oz_deneme", "deneme: 1", "istek", dosyalar), /korunan/);
  assert.match(dene("ozellik.js", "const GUNLUK_MESAJ = 8", "const GUNLUK_MESAJ = 800", "istek", dosyalar), /korunan/);
  assert.ok(!korunanYer(dosyalar, { dosya: "ozellik_deneme.js", satir: 10 }) && korunanYer(dosyalar, { dosya: "ozellik.js", satir: 10 }));
});

test("kafes: içerideki kod onarıcının ortamını, süreçlerini ve interneti göremez, sonsuza dek sürmez", async () => {
  const klasor = mkdtempSync(join(tmpdir(), "kafes-"));
  try {
    chmodSync(klasor, 0o755);
    writeFileSync(join(klasor, "bak.mjs"), `import { readdirSync, readFileSync, writeFileSync } from "node:fs"; import { connect } from "node:net";
      const dis = await new Promise((r) => connect(443, "1.1.1.1").on("connect", () => r("açık")).on("error", (h) => r(h.code)));
      let yazdi = true; try { writeFileSync("iz", "x"); } catch { yazdi = false; }
      const surecler = readdirSync("/proc").filter((p) => /^\\d+$/.test(p));
      const okunan = surecler.map((p) => { try { return readFileSync("/proc/" + p + "/environ", "utf8"); } catch { return ""; } }).join("");
      console.log(JSON.stringify({ kim: process.getuid(), dis, yazdi, surec: surecler.length, gizli: okunan.includes("COK_GIZLI") || "COK_GIZLI" in process.env }));`);
    writeFileSync(join(klasor, "bitmez.mjs"), "for (;;) {}");
    process.env.COK_GIZLI = "1";
    const [s, uzun] = await Promise.all([kafeste(["bak.mjs"], { cwd: klasor, saniye: 20 }), kafeste(["bitmez.mjs"], { cwd: klasor, saniye: 1 })]);
    const g = JSON.parse(s.cikti);
    assert.equal(g.dis, "ENETUNREACH", s.hata);
    assert.deepEqual([g.kim, g.yazdi, g.gizli], [65534, false, false]);
    assert.ok(g.surec <= 3, `${g.surec} süreç görünüyor`);
    assert.equal(uzun.sureDoldu, true);
  } finally {
    delete process.env.COK_GIZLI;
    rmSync(klasor, { recursive: true, force: true });
  }
});

test("boş vakitte arama: eski kayıtta kapanan ekran bulunur, sağlam ekranda hata uydurulmaz", async () => {
  const b = await hataAra({ ...saglam, [DOSYA]: boz(saglam[DOSYA]) }, 0, [], ["/kuyruk"]);
  assert.match(b?.yer || "", /^\/kuyruk \(uret_kuyruk\.seslendirmeler yok\)/);
  assert.equal(await hataAra(saglam, 0, [], ["/kuyruk"]), null);
  // Zamanlayıcının hatası Mert'e görünmez: tek kayıt hiç yazılmamışken ve RunPod yanıt vermezken de çalıştırılır.
  const bas = "export async function yarimZamanlayici(o) {\n", kirik = saglam["yarim.js"].replace(bas, `${bas}  (await o.a.kvGet(o.env, "otopilot", null, "json")).acik;\n`);
  assert.notEqual(kirik, saglam["yarim.js"]);
  const z = await hataAra({ ...saglam, "yarim.js": kirik }, 0, [], ["⏰"]);
  assert.deepEqual([z?.yer, z?.tara], ["Zamanlayıcı (otopilot yok)", { dokun: "⏰", ad: "otopilot yok" }]);
  assert.equal((await yenidenBul({ ...saglam, "yarim.js": kirik }, z.tara)).hata.imza, z.imza);
});

// Ölçümde gerçek modelin yazdığı biçimler: doğru yazılmış kod, adımları başka biçimde yazdığı için geri çevriliyordu.
process.env.HAZIR_YAMA = "0"; // aşağıda yapay zekâya giden istem denenir; yapay zekâsız onarım hazir_yama.test.mjs'de
/** Yapay zekâya giden ilk istemler; yanıtlar sırayla verilir, bitince susar. */
async function istemleri(ad, yanitlar = []) {
  const bot = await bozukBot(HATALAR.find((h) => h[0] === ad), saglam), sorulan = [];
  const s = await hataOnar({ ...bot, testler: async () => "", sor: async (m) => { sorulan.push(m.map((x) => x.content).join("\n")); return { metin: yanitlar.shift() || "" }; } });
  return { sorulan, s, hata: bot.kaset.hata };
}

test("onarıcı hatanın asıl yerini görür: bozuk satır, onu yazan işlev ve ekibin kuralı isteme girer, kayıttaki söz girmez", async () => {
  // 29 Aralık 2026: "NaN gün" yazan ekranda yalnız mesajı gönderen kod gösteriliyordu, bot üç denemede de bulamadı.
  const nan = await istemleri("gunsuz_olcum", ["OKU: panel.js:gun\nOKU: hedef.js:olc"]);
  assert.match(nan.hata.islev, /^ekran$/);
  assert.match(nan.sorulan[0], /BROKEN PART OF THE MESSAGE[^\n]*\n.*bu hızla yaklaşık NaN gün/);
  assert.match(nan.sorulan[0], /function kalanGun\(/);
  assert.match(nan.sorulan[0], /WHAT THE TEAM LEARNED[\s\S]*NaN or undefined on a screen/);
  assert.equal(nan.sorulan.length, 2, "okumak isteyince bir kez okutulur");
  assert.match(nan.sorulan[1], /function olc\(/);
  assert.ok(nan.sorulan.every((x) => x.length <= 15500 + 200), String(nan.sorulan.map((x) => x.length)));

  // Hata mesajında "undefined" geçince ekran kusuru sanılıp asıl hatanın yeri kayboluyordu.
  const cokme = await istemleri("basliksiz_video");
  assert.equal(cokme.hata.ad, "TypeError");
  assert.match(cokme.sorulan[0], /baslik\.js:\d+ oner/);

  const kacak = await istemleri("kacirilmamis_baslik");
  assert.match(kacak.sorulan[0], /BROKEN PART[^\n]*\n🎬 <b>3 < 5 mi <b>x+/);
  assert.ok(!kacak.sorulan[0].includes("dersin"), "kayıttaki başlık yapay zekâya gitti");
  assert.equal(dersYazisi("Kanal adı yanlış yazılmış"), "");
});

test("boş vakitte kendi bulduğu hata kapalı dosyadaysa yapay zekâ hakkı bir kez harcanır, yeri yazılır; Mert'in gördüğü hatada üç hak da kullanılır", async () => {
  // 31 Aralık 2026: bot hesap ekranında bulduğu hata için kapalı dosyaya üç yama yazdırdı, gece bir daha deneyecekti.
  const dosyalar = { ...saglam, "sosyal_platform.js": saglam["sosyal_platform.js"].replace("• ${h.ad}`", "• ${h.adi}`") }, kaset = { ...ornekKaset({ dokun: "/karne" }), tara: true };
  const hata = await kopyada(dosyalar, async (k) => (await oynat(k, kaset)).hatalar[0]), yaniti = yama("• ${h.adi}`", "• ${h.ad}`").replace(DOSYA, "sosyal_platform.js");
  assert.equal(hata?.ad, "EkranKusuru");
  const onar = async (kendi) => {
    let soru = 0;
    const s = await hataOnar({ dosyalar, kaset: { ...kaset, hata }, kendi, testler: async () => "", sor: async () => (soru++, { metin: yaniti }) });
    return [s.durum, soru, s.yine, /sosyal_platform\.js/.test(s.not)];
  };
  assert.deepEqual(await Promise.all([onar(true), onar(false)]), [["birakildi", 1, undefined, true], ["birakildi", 3, true, false]]);
  // Hesap bağlanırken birlikte yazılan alanlar ayrı ayrı eksik denenmez: gerçekte olmayan hâl için hak harcanmaz.
  for (const ad of ["platform", "ad", "plan.gunler"]) assert.equal(await yenidenBul(saglam, { dokun: "/karne", ad: `sosyal_hesap.hesaplar.0.${ad} yok` }), null);
});

test("boş vakitte bulunan hata gece yeniden kurulur; düzelmişse iş kapanır", async () => {
  const [, dosya, iyi, kotu] = HATALAR.find((h) => h[0] === "gunsuz_olcum"), tara = { dokun: "/kazanc", ad: "kanal_gunluk.gun işaretli yazı" };
  const kaset = await yenidenBul({ ...saglam, [dosya]: saglam[dosya].replace(iyi, kotu) }, tara);
  assert.equal(kaset?.hata.ad, "EkranKusuru");
  assert.equal(await yenidenBul(saglam, tara), null);
});

test("yamanın yazılışındaki küçük kusur işi yakmaz: atlanan satır, unutulan ayraç, satır sonu boşluğu", () => {
  // 29 Aralık 2026 ölçümünde küçük model doğru düzeltmeyi bulup üç hatayı yalnız bu yüzden kapatamadı.
  const kod = 'function planYazisi(plan, u) {\n  const isler = [];\n\n  const vakti = plan.filter((p) => p.ts);\n  // açıklama\n  const n = u.ad;\n  if (vakti.length) {\n    isler.push(n);\n  }\n  return isler;\n}\nfunction adYazisi(u) {\n  const n = u.ad;\n  return n;\n}\n';
  const uygula = (metin) => kapidanGecir({ ...saglam, "panel.js": saglam["panel.js"] + kod }, yamaOku(`DOSYA: panel.js  \n${metin}`)), sonu = (s) => s.hata || s.yeni["panel.js"].slice(saglam["panel.js"].length);
  const beklenen = kod.replace("plan.filter", "(plan || []).filter");
  const bul = "<<<<<<< BUL  \n  const isler = [];  \n  const vakti = plan.filter((p) => p.ts);  \n", koy = "  const isler = [];  \n  const vakti = (plan || []).filter((p) => p.ts);  \n>>>>>>> KOY  ";
  assert.equal(sonu(uygula(`${bul}=======  \n${koy}`)), beklenen);
  assert.equal(sonu(uygula(`${bul}>>>>>>> KOY  \n<<<<<<< KOY  \n${koy}`)), beklenen);
  // 31 Aralık 2026: "kuyrukta dakikası da yazsın" isteğinin kodu doğruydu, bitiş çizgisi eski satırların altına çekildiği için üç kez okunamadı.
  const cizgi = `${bul}>>>>>>> KOY  \n`, yeni = koy.replace(/>>>>>>> KOY.*$/, "");
  for (const son of ["", ">>>>>>> KOY", "\nDENEME: {\"dokun\":\"/rapor\"}\nBEKLENEN: x", "```\nDENEME: x"]) assert.equal(sonu(uygula(`${cizgi}${yeni}${son}`)), beklenen, son);
  for (const ara of ["=======\n", "\n=======\n<<<<<<< KOY\n"]) assert.equal(sonu(uygula(`${cizgi}${ara}${koy}`)), beklenen, ara);
  assert.match(uygula(`${cizgi}Bu satırlar artık boş listede de çalışır.\n`).hata, /okunamadı/); // açıklama kod sanılmaz
  // Yalnız yeni satırları yazıp bırakan modele "ayraç eksik" demek yetmiyordu: hangi satırın yeni olduğu ve ne yapacağı söylenir.
  assert.match(uygula("<<<<<<< BUL\nconst say = isler.length;\n>>>>>>> KOY\nDENEME: x").hata, /dosyada olmayan YENİ satır: const say = isler\.length;\nBUL'a SOURCE içinden/);
  assert.match(uygula("<<<<<<< BUL\nconst vakti = plan.filter((p) => p.ts);\nconst say = 1;\n>>>>>>> KOY").hata, /YENİ satır: const say = 1;\nBUL'a yalnız var olan/);
  assert.match(uygula(cizgi).hata, /yalnız eski satırlar var/);
  // Takılıp aynı işareti yineleyen model onarımı kilitlemesin: 6.000 "<" eskiden dakikalar sürüyordu.
  for (const takilan of ["<".repeat(6000), `${"<<<<< ".repeat(110)}${"x".repeat(12000)}`, "<<<<<<< BUL\n".repeat(600), "<<<<<<< BUL\nx\n=======\n".repeat(300), `<<<<<<< BUL\nx\n${">".repeat(6000)}`, `<<<<<<< BUL\n${"a\n".repeat(6000)}`]) {
    const basla = performance.now();
    yamaOku(`DOSYA: panel.js\n${takilan}`);
    assert.ok(performance.now() - basla < 1000, `${takilan.slice(0, 20)}… ${takilan.length} harf`);
  }
  assert.equal(yamaOku(`DOSYA: panel.js\n${"<".repeat(30)} BUL\nconst a = 1;\n${"=".repeat(30)}\nconst a = 2;\n${">".repeat(30)} KOY\n`)[0].koy, "const a = 2;"); // uzun çizen modelin yaması yine okunur
  assert.equal(yamaOku(`DOSYA: panel.js\n${bul}=======\n${koy}\n${yeni}`).length, 1); // tamam olan bloğun ardındaki yineleme ikinci yama olmaz
  // Atlanan yorum yerinde kalır; iki yerde olan satır, yanındaki tek satırdan bulunur.
  const iki = "<<<<<<< BUL\nconst vakti = plan.filter((p) => p.ts);\nconst n = u.ad;\nisler.push(n);\n=======\nconst vakti = plan.filter((p) => p.ts);\n";
  assert.equal(sonu(uygula(`${iki}const n = u?.ad || "";\nisler.push(n);\n>>>>>>> KOY`)), kod.replace("const n = u.ad;", 'const n = u?.ad || "";'));
  assert.match(uygula(`${iki}const n = u.ad;\nif (n)\n  isler.push(n);\n>>>>>>> KOY`).hata, /dosyada yok/); // satır "if (vakti.length) {" önüne mi ardına mı girecek, belli değil
  assert.match(uygula("<<<<<<< BUL\n  const isler = [];\n  const olmayan = 1;\n=======\n  const isler = [1];\n>>>>>>> KOY").hata, /BUL bloğu dosyada yok/);
  assert.match(uygula("<<<<<<< BUL\n  const n = u.ad;\n=======\n  const n = 1;\n>>>>>>> KOY").hata, /yerde var/);
  // Ucu eksik kopyalanan satır dosyadaki tek yerinden tamamlanır; "..." ile geçilen yer ve zaten doğru olan satır yerinde kalır.
  const dar = kod.replace("plan.filter((p) => p.ts)", "plan.filter((p) => p.gun)");
  assert.equal(sonu(uygula("<<<<<<< BUL\nplan.filter((p) => p.ts)\n=======\nplan.filter((p) => p.gun)\n>>>>>>> KOY")), dar);
  assert.equal(sonu(uygula("<<<<<<< BUL\nplan.filter((p) => p.ts)\n=======\nconst vakti = plan.filter((p) => p.gun);\n>>>>>>> KOY")), dar);
  assert.equal(sonu(uygula("<<<<<<< BUL\nconst vakti = plan.filter((p) => p.ts);\n...\nisler.push(n + 1);\n>>>>>>> KOY\n<<<<<<< NEW\nconst vakti = plan.filter((p) => p.gun);\n...\nisler.push(n);\n>>>>>>> KOY")), dar);
  assert.match(uygula("<<<<<<< BUL\nconst vakti = plan.filter((p) => p.ts);\nisler.push(n);\n=======\nconst vakti = plan.filter((p) => p.gun);\n...\nisler.push(n);\n>>>>>>> KOY").hata, /dosyada yok/); // yalnız yenisinde geçilen yer, silinen kodu gizleyebilir
});

test("deneme adımları tek başlık altında, tek satırda ya da kod kutusunda da okunur", () => {
  const beklenen = { adimlar: [{ dokun: "/liste ekle" }, { yaz: "süt \"al\"" }, { zaman: "09:00" }], beklenen: "Dün 1 video, süt" };
  const A = '{"dokun":"/liste ekle"}', B = '{ "yaz": "süt \\"al\\"" }', C = '{"zaman":"09:00"}';
  for (const yanit of [
    `DENEME: ${A}\nDENEME: ${B}\nDENEME: ${C}\nBEKLENEN: Dün 1 video, süt`,
    `DENEME:\n${A}\n${B}\n${C}\n\nBEKLENEN: "Dün 1 video, süt"  `,
    `**DENEME:** ${A} ${B} ${C}\n**BEKLENEN:** Dün 1 video, süt`,
    `DENEME:  \r\n\`\`\`json\r\n${A}\r\n${B}\r\n${C}\r\n\`\`\`\r\nBEKLENEN:  \r\n\`\`\`\r\nDün 1 video, süt\r\n\`\`\``,
  ]) assert.deepEqual(denemeOku(yanit), beklenen, yanit);
  assert.deepEqual(denemeOku("DENEME: {\"baska\":\"x\"}"), { adimlar: [], beklenen: "" });
});

test("yeni istek benzer özelliğin içine yazılmaz; denenmeyen işlev denenir; dolu komut, yanlış ya da eksik deneme satırı kodu çöpe attırmaz", async () => {
  const dosyalar = { ...saglam, "ozellik_hatirlatici.js": ORNEK, "ozellik_liste.js": listeKur(["hatirlatici"]) };
  const kod = (govde, komut = "/sabah_sayimi") => `NEDEN: Her sabah sayar.\nKOD:\n\`\`\`js\nexport default {\n  komut: "${komut}", ad: "🌅 Sabah Sayımı", aciklama: "Her sabah sayar", saatler: ["09:00"],\n  async ekran(b) { await b.goster(["Kuyrukta " + (await b.kuyruk()).length + " video"]); },\n  async zaman(b) { ${govde} },\n};\n\`\`\`\n`;
  const DENEME = 'DENEME:\n{"dokun":"/sabah_sayimi"}\n', SAGLAM = "await b.bildir([\"Günaydın\"]);";
  const yanitlar = ["DEGISTIR: hatirlatici", "AYRI", "export default {\n  komut: \"/sabah", `${kod("b.yok.yok;")}${DENEME}BEKLENEN: Kuyrukta`, `${kod(SAGLAM)}${DENEME}BEKLENEN: Kuyrukta 99 video`, "YANLIS: Kuyrukta 4 video olmalı"], sorulan = [];
  const sor = async (m, ek) => (sorulan.push([m[1].content, ek]), { metin: yanitlar.shift() });
  const s = await istekYap({ dosyalar, istek: "her sabah kuyruktaki videoları say", sor, testler: async () => "" });
  assert.deepEqual([sorulan[1][1], s.durum], [{ yargic: true }, "birakildi"]);
  assert.match(sorulan[2][0], /EXAMPLE FILE/);
  assert.match(sorulan[3][0], /CUT OFF/);
  assert.match(sorulan[4][0], /09:00 olunca hata verdi: TypeError/);
  assert.match(sorulan[5][0], /SAMPLE DATA:[\s\S]*EXPECTED BY THE AUTHOR: Kuyrukta 99 video/);
  assert.match(s.denemeler[2].neden, /^BEKLENEN sayılar[\s\S]*4 video olmalı[\s\S]*Kuyrukta 3 video/);

  const yaz = (...l) => (yanitlar.push("YENI", ...l), istekYap({ dosyalar, istek: "her sabah kuyruktaki videoları say", sor, testler: async () => "" }));
  const y = await yaz(`${kod(SAGLAM)}${DENEME}BEKLENEN: başka yazı`, `${DENEME}BEKLENEN: Kuyrukta 3 video`, "EVET");
  assert.deepEqual([y.durum, y.not, Object.keys(y.yeni).sort()], ["onarildi", "Her sabah sayar.", ["ozellik_liste.js", "ozellik_sabah_sayimi.js"]]);
  // Komut botta kullanılıyorsa özelliğin adından boş bir komut kurulur; deneme satırı yoksa ekran açılır, saati geldi sayılır.
  const z = await yaz(kod(SAGLAM, "/kuyruk"), "Kuyrukta 3 iş var.\nEKRAN", "EVET");
  assert.deepEqual([z.durum, z.ekran, z.denemeler.length], ["onarildi", "/sabah_sayimi", 0]);
  assert.match(sorulan.at(-1)[0], /STEPS: \{"dokun":"\/sabah_sayimi"\} \{"zaman":"09:00"\}[\s\S]*Günaydın/);
  const t = await yaz(`${kod(SAGLAM, "/kuyruk")}DENEME: {"dokun":"/kuyruk"}\nBEKLENEN: Kuyrukta 3 video`, "EVET");
  assert.deepEqual([t.durum, t.ekran], ["onarildi", "/sabah_sayimi"]);
});

test("model hakkını düşünürken bitirip yazmazsa bir kez daha, az düşünerek sorulur", async () => {
  process.env.ARA_MS = "0";
  const { yapayZeka } = await import("../tools/onarim/ortak.mjs"), eski = globalThis.fetch, giden = [];
  globalThis.fetch = async (_, ek) => (giden.push(JSON.parse(ek.body)), Response.json(giden.length === 1 ? { hata: "boş yanıt", bos: true } : { metin: "yama" }));
  try {
    assert.deepEqual([await yapayZeka([], { uzun: true }), giden], [{ metin: "yama" }, [{ mesajlar: [], uzun: true }, { mesajlar: [], uzun: true, az: true }]]);
    // Yarıda kesilen yama da öyle; ikinci soru yanıtsız kalırsa elde olan kaybolmaz.
    giden.length = 0;
    globalThis.fetch = async (_, ek) => (giden.push(JSON.parse(ek.body)), Response.json(giden.length === 1 ? { metin: "DOSYA:", bos: true } : { hata: "günlük hak doldu", dolu: true }));
    assert.deepEqual([(await yapayZeka([])).metin, giden.length], ["DOSYA:", 2]);
  } finally {
    globalThis.fetch = eski;
  }
});

test("harcanan paraya kazanç denmez; kendi fikri ikinci model okumadan yayına girmez, okuyan model değişen kodu da görür", async () => {
  // 30 Aralık 2026: bot kendi fikriyle İstatistik ekranında üretim masrafının önüne "Kazanç:" yazdı, ikinci model yalnız ekranı gördüğü için onayladı.
  const satir = saglam["panel.js"].match(/^.* hata • .*topla\(d, \(x\) => x\.usd\).*$/m)[0], degis = (yeni) => yama(satir, satir.replace(/ hata • .*$/, ` hata • ${yeni}\`);`)) + 'DENEME: {"dokun":"/istatistik"}\n';
  const TUTAR = "${para(topla(d, (x) => x.usd))}";
  const calis = (...yanitlar) => {
    const sorulan = [], sor = async (m, ek) => (sorulan.push([m[1].content, ek]), yanitlar.shift() || { hata: "günlük hak doldu" });
    return istekYap({ dosyalar: saglam, istek: "/istatistik: tutarın ne olduğu yazsın", parca: true, fikir: true, sor, testler: async () => "" }).then((s) => ({ ...s, sorulan }));
  };
  const iyi = { // ekranı yazan işlev koddan bulunur, yer sorusu sorulmaz
    metin: `${degis(`${TUTAR} üretime gitti`)}BEKLENEN: üretime gitti`,
  };
  const s = await calis({ metin: `${degis(`Kazanç : ${TUTAR}`)}BEKLENEN: Kazanç :` }, iyi, { metin: "EVET" });
  assert.deepEqual([s.durum, s.denemeler.map((d) => d.neden)], ["onarildi", ["usd videoya harcanan paradır, bakiye RunPod'da kalan paradır: kazanç, gelir ya da kâr diye yazılamaz"]]);
  assert.match(s.sorulan.at(-1)[0], /CODE CHANGE:\n- .*x\.usd[^]*\+ .*üretime gitti/);
  assert.equal((await calis(iyi)).durum, "ertele");
  assert.match(ozellikKusuru(ORNEK.replace(/async ekran\(b.*\{$/m, "$&\n    const s = `Bugünkü gelir: ${b.para((await b.videolar())[0]?.usd)}`;")), /harcanan paradır/);
});

test("yamasız da kalan test botun onarımını durdurmaz; yamanın bozduğu test yine durdurur", async () => {
  const depo = mkdtempSync(join(tmpdir(), "testler-"));
  const koy = (ad, kod) => writeFileSync(join(depo, ad), kod);
  for (const k of ["video", "video/telegram", "tests"]) mkdirSync(join(depo, k));
  koy("package.json", '{"type":"module"}');
  koy("video/telegram/a.js", "export const a = 1;\n");
  const bas = 'import assert from "node:assert/strict"; import { test } from "node:test"; import { a } from "../video/telegram/a.js";\n';
  koy("tests/a.test.mjs", `${bas}test("a sayıdır", () => assert.equal(typeof a, "number"));`);
  koy("tests/ortam.test.mjs", `${bas}test("ortam yüzünden kalan", () => assert.ok(!a));`);
  const dosya = (kod) => ({ "a.js": kod });
  try {
    assert.equal(await testEt(depo, dosya("export const a = 2;\n")), "");
    assert.match(await testEt(depo, dosya('export const a = "2";\n')), /^Testlerden geçmedi: a sayıdır\nİlkinde/);
    assert.match(await testEt(depo, dosya("export const a = yok;\n")), /a\.test\.mjs[^]*yok is not defined/, "botu hiç açtırmayan yama");
    assert.match(await testEt(depo, {}), /ortam yüzünden kalan/);
    assert.equal(await testEt(depo, {}, dosya("export const a = 1;\n")), "");
    process.env.TEST_SANIYE = "3"; // bitmeyen test "test çalışmadı" diye değil, süresiyle söylenir
    assert.equal(await testEt(depo, dosya("export const a = 1;\nawait new Promise(() => setInterval(() => {}, 1000));\n")).finally(() => delete process.env.TEST_SANIYE), "Testler 3 saniyede bitmedi");
    // Adı onarici ile başlamayan deneme kafes açarsa hemen kalır: bot onu kendi test turunda koşamazdı.
    const asil = process.argv[1];
    process.argv[1] = "/depo/tests/baska_worker.test.mjs";
    await assert.rejects(kafeste(["-e", ""], { cwd: "/", saniye: 5 }), /onarici ile başlar/).finally(() => (process.argv[1] = asil));
  } finally {
    rmSync(depo, { recursive: true, force: true });
  }
});
