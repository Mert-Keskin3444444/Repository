// Onarıcının uçtan uca denemelerinin ortamı: botun kodu gerçek; Telegram, yapay zekâ, wrangler ve depo sahte. onarici*.test.mjs kullanır;
// her dosya kendi süreci, kendi deposu ve kendi botuyla koşar, bu yüzden yan yana çalışabilirler.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { createHash, createHmac } from "node:crypto";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";
import { ornekKayit } from "../tools/onarim/ornek.mjs";
import { DOSYA, o, saglam } from "./onarici_ornegi.mjs";

const KOK = fileURLToPath(new URL("../", import.meta.url));
export const GIZLI = "Dedemin gizli hatırası";
process.env.HAZIR_YAMA = "0"; // bu denemeler yapay zekânın yazdığı yamaları dener; yapay zekâsız onarım kendi testinde ve hazir_yama.test.mjs'de

export let kok, uzak, canliYeri, sorulan = [], mesajlar = [];
let sunucu, env;
/** Yapay zekânın sırayla vereceği yanıtlar; bitince susar. */
export const yz = [];
export const yanitla = (liste) => void yz.splice(0, yz.length, ...liste);
export const kv = new Map();
export const git = (dizin, ...a) => execFileSync("git", ["-c", "user.name=t", "-c", "user.email=t@t", ...a], { cwd: dizin, encoding: "utf8", maxBuffer: 1 << 28 }).trim();
export const canli = () => readFileSync(canliYeri, "utf8").split("\n");
export const deftere = () => JSON.parse(kv.get("hata_defteri") || "[]");
export const defterYaz = (d) => kv.set("hata_defteri", JSON.stringify(d));
export const kuyrukVer = (degis) => kv.set("uret_kuyruk", JSON.stringify(ornekKayit().uret_kuyruk.map((x, i) => (i ? x : degis({ ...x, konu: GIZLI, baslik: GIZLI })))));

const dis = async (url, ek) => {
  const tg = String(url).match(/api\.telegram\.org\/bot[^/]+\/(\w+)/);
  if (tg) {
    mesajlar.push({ metod: tg[1], ...JSON.parse(ek.body) });
    return Response.json({ ok: true, result: { message_id: 5 } });
  }
  if (String(url).includes("api.groq.com")) {
    sorulan.push(JSON.parse(ek.body).messages.map((m) => m.content).join("\n"));
    const metin = yz.shift();
    return metin ? Response.json({ choices: [{ message: { content: metin } }] }) : Response.json({ error: { message: "rate limit" } }, { status: 429 });
  }
  return Response.json({});
};
const canliBot = async () => {
  const [klasor, surum] = canli();
  env.SURUM = surum;
  globalThis.fetch = dis;
  return (await import(pathToFileURL(join(klasor, "cloudflare_worker.js")).href)).default;
};
export const dokun = (komut) => yolla({ callback_query: { id: "1", data: komut, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } });
export const soyle = (text) => yolla({ update_id: 1, message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 } } });
async function yolla(guncelleme) {
  mesajlar = [];
  const bitecek = [];
  const istek = new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify(guncelleme) });
  await (await canliBot()).fetch(istek, env, { waitUntil: (p) => bitecek.push(p) });
  await Promise.all(bitecek);
  return mesajlar.filter((m) => m.text).map((m) => m.text).join("\n");
}

/** Zamanlanmış iş gibi: depoyu taze indirir, onarıcıyı bir kez çalıştırır. */
export async function onarici(betik = "onar.mjs", ek = {}) {
  for (const ad of kv.keys()) if (/^onarim_(?:yz|yargi):/.test(ad)) kv.delete(ad); // her deneme ayrı gün sayılır
  const depo = `${mkdtempSync(join(kok, "is-"))}/`;
  git(kok, "clone", "-q", "-b", "feat/evrim-motoru", uzak, depo);
  mesajlar = [];
  sorulan = [];
  // Tarama kapalı: dilimi saate göre döner, bottaki gizli bir kusur bu testleri yalnız günün o on dakikasında düşürüyordu (29 Aralık 2026,
  // yayın durdu). Taramanın kendisi onarici_kapi.test.mjs'de sabit dilimle denenir.
  const p = spawn(process.execPath, [`tools/onarim/${betik}`], {
    cwd: depo,
    env: { PATH: process.env.PATH, HOME: kok, DEPO: depo, DEPO_ADRESI: uzak, BOT_ADRESI: `http://127.0.0.1:${sunucu.address().port}`, WRANGLER: `${process.execPath} ${join(kok, "wrangler.mjs")}`, ARA_MS: "1", CF_ADRESI: "http://127.0.0.1:9", CLOUDFLARE_API_TOKEN: "cf", TARAMA_BOYU: "0", HAZIR_YAMA: "0", ...ek },
  });
  let cikti = "";
  p.stdout.on("data", (d) => (cikti += d));
  p.stderr.on("data", (d) => (cikti += d));
  const kod = await new Promise((r) => p.on("close", r));
  assert.equal(kod, 0, cikti);
  // Depo ve günlük herkese açık.
  for (const yer of [cikti, git(uzak, "log", "--all", "-p", "--format=%B", "-3")]) assert.ok(!yer.includes(GIZLI), "özel metin dışarı çıktı");
  return { cikti, soylenen: mesajlar.map((m) => m.text).join("\n"), kod: git(uzak, "show", `feat/evrim-motoru:video/telegram/${DOSYA}`), gecmis: git(uzak, "log", "--format=%s", "feat/evrim-motoru").split("\n") };
}
/** Depoya ve canlıya birlikte konan başlangıç hâli. */
export function kaynakKoy(kod) {
  const depo = mkdtempSync(join(kok, "kaynak-"));
  git(kok, "clone", "-q", "-b", "feat/evrim-motoru", uzak, depo);
  writeFileSync(join(depo, "video/telegram", DOSYA), kod);
  git(depo, "commit", "-qam", "başlangıç", "--allow-empty");
  git(depo, "push", "-q", "origin", "HEAD:feat/evrim-motoru");
  execFileSync(process.execPath, [join(kok, "wrangler.mjs"), "deploy", "--var", "SURUM:elle"], { cwd: join(depo, "video/telegram") });
  return git(depo, "rev-parse", "HEAD");
}

before(async () => {
  kok = mkdtempSync(join(tmpdir(), "onarici-"));
  uzak = join(kok, "uzak.git");
  canliYeri = join(kok, "canli");
  const depo = join(kok, "ilk");
  mkdirSync(join(depo, "video/telegram"), { recursive: true });
  mkdirSync(join(depo, "tests"));
  for (const [ad, kod] of Object.entries(saglam)) writeFileSync(join(depo, "video/telegram", ad), kod);
  writeFileSync(join(depo, "package.json"), '{"type":"module"}');
  cpSync(join(KOK, "tools/onarim"), join(depo, "tools/onarim"), { recursive: true });
  writeFileSync(join(depo, "tests/kucuk.test.mjs"), `import assert from "node:assert/strict"; import { readFileSync } from "node:fs"; import { test } from "node:test";
test("kırmızı satır yok", () => assert.ok(!readFileSync("video/telegram/${DOSYA}", "utf8").includes("KIRMIZI")));`);
  git(kok, "init", "-q", "-b", "feat/evrim-motoru", depo);
  git(depo, "add", ".");
  git(depo, "commit", "-qm", "ilk");
  git(kok, "clone", "-q", "--bare", depo, uzak);
  // Sahte wrangler: yayın klasörün kopyasıdır, geri dönüş bir önceki kopyayı gösterir.
  writeFileSync(join(kok, "wrangler.mjs"), `
    import { appendFileSync, cpSync, existsSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
    const a = process.argv.slice(2), canli = ${JSON.stringify(canliYeri)}, onceki = canli + "-onceki", not = canli + "-not";
    if (a[0] === "deployments") console.log(a.includes("--json") ? "{}" : existsSync(not) ? readFileSync(not, "utf8") : "");
    if (a[0] === "deploy") {
      const k = mkdtempSync(${JSON.stringify(join(kok, "surum-"))});
      cpSync(".", k, { recursive: true });
      writeFileSync(k + "/package.json", '{"type":"module"}');
      if (existsSync(${JSON.stringify(join(kok, "bozuk-yayin"))})) appendFileSync(k + "/cloudflare_worker.js", "\\nthrow new Error('açılmaz');");
      if (existsSync(canli)) writeFileSync(onceki, readFileSync(canli));
      writeFileSync(canli, k + "\\n" + a.find((x) => x.startsWith("SURUM:")).slice(6));
      writeFileSync(not, "");
    }
    if (a[0] === "rollback") { writeFileSync(canli, readFileSync(onceki)); writeFileSync(not, a.at(-1)); }
  `);
  env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", ONARIM_OZET: createHash("sha256").update(createHmac("sha256", "cf").update("mert-engine-onarim-v1").digest("hex")).digest("hex"),
    CHAT_MEMORY: { get: async (k, t) => { const v = kv.get(k) ?? null; return v && (t?.type || t) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void kv.set(k, String(v)), delete: async (k) => void kv.delete(k) },
  };
  sunucu = createServer(async (req, res) => {
    const govde = [];
    for await (const p of req) govde.push(p);
    try {
      const y = await (await canliBot()).fetch(new Request(`https://w${req.url}`, { method: req.method, headers: { "x-onarim": req.headers["x-onarim"] || "" }, body: req.method === "POST" ? Buffer.concat(govde) : undefined }), env, { waitUntil() {} });
      res.writeHead(y.status).end(Buffer.from(await y.arrayBuffer()));
    } catch {
      res.writeHead(500).end("error code: 1101");
    }
  });
  await new Promise((r) => sunucu.listen(0, "127.0.0.1", r));
  kaynakKoy(saglam[DOSYA]); // her dosya sağlam ve yayında bir botla başlar
});
after(() => {
  sunucu.close();
  rmSync(kok, { recursive: true, force: true });
});
