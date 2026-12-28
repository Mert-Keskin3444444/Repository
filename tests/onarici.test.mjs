// Onarıcı uçtan uca: bot canlıda hata verir, onarıcı hatayı yeniden kurar, yapay zekâya yazdırır, dener, yayınlar.
// Botun kodu gerçek; Telegram, yapay zekâ, wrangler ve depo sahte. Bozuk onarımların canlı botu düşürmediği de burada denenir.
import assert from "node:assert/strict";
import { execFileSync, spawn } from "node:child_process";
import { createHash, createHmac } from "node:crypto";
import { cpSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, before, test } from "node:test";
import { fileURLToPath, pathToFileURL } from "node:url";
import { koy } from "../tools/onarim/olcum.mjs";
import { ornekKayit } from "../tools/onarim/ornek.mjs";
import { BASLIK, BOZUK, DOSYA, DUZGUN, ISLEV, boz, o, saglam, yama } from "./onarici_ornegi.mjs";

const KOK = fileURLToPath(new URL("../", import.meta.url));
const GIZLI = "Dedemin gizli hatırası";

let kok, uzak, canliYeri, sunucu, env, yz = [], sorulan = [], mesajlar = [];
const kv = new Map();
const git = (dizin, ...a) => execFileSync("git", ["-c", "user.name=t", "-c", "user.email=t@t", ...a], { cwd: dizin, encoding: "utf8", maxBuffer: 1 << 28 }).trim();
const canli = () => readFileSync(canliYeri, "utf8").split("\n");
const deftere = () => JSON.parse(kv.get("hata_defteri") || "[]");
const defterYaz = (d) => kv.set("hata_defteri", JSON.stringify(d));
const kuyrukVer = (degis) => kv.set("uret_kuyruk", JSON.stringify(ornekKayit().uret_kuyruk.map((x, i) => (i ? x : degis({ ...x, konu: GIZLI, baslik: GIZLI })))));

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
const dokun = (komut) => yolla({ callback_query: { id: "1", data: komut, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } });
const soyle = (text) => yolla({ update_id: 1, message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 } } });
async function yolla(guncelleme) {
  mesajlar = [];
  const bitecek = [];
  const istek = new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify(guncelleme) });
  await (await canliBot()).fetch(istek, env, { waitUntil: (p) => bitecek.push(p) });
  await Promise.all(bitecek);
  return mesajlar.filter((m) => m.text).map((m) => m.text).join("\n");
}

/** Zamanlanmış iş gibi: depoyu taze indirir, onarıcıyı bir kez çalıştırır. */
async function onarici(betik = "onar.mjs", ek = {}) {
  const depo = `${mkdtempSync(join(kok, "is-"))}/`;
  git(kok, "clone", "-q", "-b", "feat/evrim-motoru", uzak, depo);
  mesajlar = [];
  sorulan = [];
  const p = spawn(process.execPath, [`tools/onarim/${betik}`], {
    cwd: depo,
    env: { PATH: process.env.PATH, HOME: kok, DEPO: depo, DEPO_ADRESI: uzak, BOT_ADRESI: `http://127.0.0.1:${sunucu.address().port}`, WRANGLER: `${process.execPath} ${join(kok, "wrangler.mjs")}`, ARA_MS: "1", CF_ADRESI: "http://127.0.0.1:9", CLOUDFLARE_API_TOKEN: "cf", TARAMA_BOYU: "3", ...ek },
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
function kaynakKoy(kod) {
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
});
after(() => {
  sunucu.close();
  rmSync(kok, { recursive: true, force: true });
});

test("bot hatasını kendi onarır; işe yaramayan ve hatayı gizleyen yamalar geçmez", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kuyrukVer((x) => (delete x.seslendirmeler, x));
  assert.match(await dokun("/kuyruk"), /Hata/);
  assert.equal(deftere()[0].durum, "yeni");

  yz = [
    yama(BOZUK, `  try {\n  ${BOZUK}\n  } catch {}`), // gizleyen
    yama(BOZUK, `${DUZGUN}\n  // KIRMIZI`), // testi bozan
    yama(BOZUK, DUZGUN),
  ];
  const s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti);
  assert.equal(yz.length, 0);
  assert.match(sorulan[1], /ATTEMPT 1 FAILED: Hata try\/catch ile gizlenemez/);
  assert.match(sorulan[2], /Testlerden geçmedi: kırmızı satır yok/);
  assert.ok(!sorulan.join("").includes(GIZLI), "özel metin yapay zekâya gitti");
  assert.ok(s.kod.includes(DUZGUN) && !s.kod.includes(BOZUK) && !s.kod.includes("KIRMIZI"));
  assert.match(s.gecmis[0], /^Bot kendi hatasını onardı/);
  assert.match(s.soylenen, /Bir hatamı kendim onardım[\s\S]*Sesi yazılmamış iş/);
  assert.match(await dokun("/kuyruk"), /Dedemin gizli hatırası/); // canlı bot artık açılıyor
});

test("geri almak ekranı yeniden bozacaksa onarım yayında kalır ve Mert'e söylenir", async () => {
  await dokun(`/onarim geri ${deftere()[0].imza}`);
  const s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti);
  assert.match(s.soylenen, /Geri alamadım[\s\S]*Canlıda ekranlar bozuldu/);
  assert.ok(s.kod.includes(DUZGUN));
  assert.ok(!(await dokun("/kuyruk")).includes("Hata"));
});

test("canlıda açılmayan onarım geri alınır: bot eski sürümle çalışmaya devam eder", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kv.delete("hata_defteri");
  await dokun("/kuyruk");
  yz = [yama(BOZUK, DUZGUN)];
  writeFileSync(join(kok, "bozuk-yayin"), "");
  const s = await onarici();
  rmSync(join(kok, "bozuk-yayin"));
  assert.equal(deftere()[0].durum, "birakildi", s.cikti);
  assert.match(deftere()[0].not, /önceki sürüme döndüm/);
  assert.ok(s.kod.includes(BOZUK), "kod da geri alınmalı");
  assert.match(await dokun("/panel"), /MERT/i);
  assert.match((await onarici()).cikti, /yeni hata bulunmadı|hata buldum/); // aynı hataya ikinci kez yama yazılmaz
  assert.equal(deftere()[0].durum, "birakildi");
});

test("istenen özellik yazılır: ikinci model beğenmezse yeniden yazılır, yapay zekâ susarsa istek sırada kalır", async () => {
  kaynakKoy(saglam[DOSYA]);
  kuyrukVer((x) => x);
  kv.delete("hata_defteri");
  await dokun("/gelistir Kuyruk ekranı açılınca sesleri say");
  yz = [];
  await onarici();
  assert.deepEqual([deftere()[0].durum, deftere()[0].tur], ["yeni", 0]);

  const ozellik = (yazi) => yama(BASLIK, `${BASLIK}\n  await ${o}.a.tgCall(${o}.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: ${o}.chatId, text: "${yazi}" });`, `DENEME: {"dokun":"/kuyruk"}\nBEKLENEN: ${yazi}`);
  yz = [`OKU: ${DOSYA}:${ISLEV}`, ozellik("Ses: yazıldı"), "HAYIR: sayı yok", ozellik("6 ses var"), "EVET"];
  const s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti + sorulan.at(-1));
  assert.equal(s.gecmis[0], "Bota istenen özellik eklendi");
  assert.match(s.soylenen, /İstediğin değişiklik yayında/);
  assert.match(await dokun("/kuyruk"), /6 ses var/);

  await dokun(`/onarim geri ${deftere()[0].imza}`); // Mert beğenmedi
  const g = await onarici();
  assert.equal(deftere()[0].durum, "geri_alindi", g.cikti);
  assert.match(g.gecmis[0], /^Revert "Bota istenen/);
  assert.match(g.soylenen, /geri alındı/);
  assert.ok(!(await dokun("/kuyruk")).includes("6 ses var"));
});

test("yanlış gösteren ekran: Mert söyler, bot nedenini bulur; yapay zekâ başlıkları görmez, içerik dışarı çıkmaz", async () => {
  const YANLIS = [DOSYA, "Math.round(topla(tahmin, (t) => t.dk))", "Math.round(tahmin[0].dk)"];
  kaynakKoy(koy(YANLIS, saglam)[DOSYA]);
  kv.delete("hata_defteri");
  kuyrukVer((x) => x);
  kv.set("uretim_gecmis", JSON.stringify(ornekKayit().uretim_gecmis));
  assert.match(await dokun("/kuyruk"), /Tahmini: 20 dk/);
  await soyle(`hata var: ${GIZLI} ile öteki iki işin süresi kuyrukta toplanmıyor`);
  assert.match(mesajlar[0].text, /Deftere yazdım[\s\S]*Ekran: \/kuyruk/);
  const [k] = deftere();
  assert.deepEqual([k.ad, k.ekran, k.durum], ["yanlis", "/kuyruk", "yeni"]);
  assert.match(kv.get(`hata_kaset:${k.imza}`), /uret_kuyruk/);

  yz = [yama(YANLIS[2], "60"), "HAYIR: değer koda yazılmış", yama(YANLIS[2], YANLIS[1]), "EVET"];
  const s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti + sorulan.at(-1));
  assert.ok(!sorulan.join("").includes(GIZLI), "başlık yapay zekâya gitti");
  assert.match(sorulan[0], /COMPLAINT \(data\)[\s\S]*Xxxxxxx xxxxx/); // hangi işten söz edildiği maskeli de olsa görünür
  assert.match(sorulan[2], /YOUR LAST ANSWER FAILED: Sonucu okuyan ikinci model beğenmedi/);
  assert.match(s.soylenen, /Yazdığın hatayı düzelttim[\s\S]*Önce:[\s\S]*20 dk[\s\S]*Şimdi:[\s\S]*60 dk/);
  assert.match(s.gecmis[0], /^Bot, yanlış gösterdiği söylenen ekranı düzeltti$/);
  assert.match(await dokun("/kuyruk"), /Tahmini: 60 dk/);

  await soyle("hata var: kuyrukta fiyatlar yanlış");
  yz = ["OLMAZ: Fiyatlar kayıtlarla aynı."];
  assert.match((await onarici()).soylenen, /düzeltemedim[\s\S]*Fiyatlar kayıtlarla aynı/);
  assert.equal(deftere()[1].durum, "birakildi");
});

test("kendi değişikliği hata çıkardıysa üstüne yama yazılmaz, değişiklik geri alınır", async () => {
  const commit = kaynakKoy(boz(saglam[DOSYA]));
  defterYaz([{ imza: "eski", ad: "istek", yer: "eski iş", durum: "onarildi", degisti: Date.now() - 60000, commit }]);
  kuyrukVer((x) => (delete x.seslendirmeler, x));
  assert.match(await dokun("/kuyruk"), /Hata/);
  yz = [];
  const s = await onarici();
  assert.deepEqual(deftere().map((k) => k.durum), ["geri_alindi", "onarildi"], s.cikti);
  assert.equal(sorulan.length, 0);
  assert.ok(!(await dokun("/kuyruk")).includes("Hata"));
});

test("40 gün değişmeyen depoya nabız yazılır: GitHub zamanlanmış işi kapatmasın", async () => {
  const depo = mkdtempSync(join(kok, "eski-"));
  git(kok, "clone", "-q", "-b", "feat/evrim-motoru", uzak, depo);
  const eski = new Date(Date.now() - 41 * 86400000).toISOString();
  execFileSync("git", ["-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "eski"], { cwd: depo, env: { ...process.env, GIT_COMMITTER_DATE: eski } });
  git(depo, "push", "-q", "origin", "HEAD:feat/evrim-motoru");
  await dokun("/onarim kapat");
  assert.equal((await onarici()).gecmis[0], "Onarıcının nabzı");
  assert.equal((await onarici()).gecmis[1], "eski");
  await dokun("/onarim ac");
});

test("kapalıyken ve video üretilirken koda dokunulmaz", async () => {
  await dokun("/gelistir Kuyruk ekranını kısalt");
  await dokun("/onarim kapat");
  assert.match((await onarici()).cikti, /kapalı/);
  await dokun("/onarim ac");
  kv.set("uretim_durum", JSON.stringify({ id: "a1", baslik: "x", asama: "çizim", ts: Date.now() }));
  assert.match((await onarici()).cikti, /Video üretiliyor/);
  kv.delete("uretim_durum");
  assert.equal(deftere().at(-1).durum, "yeni");
});

test("tatbikat: bilerek bozulan sürüm canlıdan kendiliğinden kalkar", async () => {
  const once = canli().join();
  const { cikti } = await onarici("tatbikat.mjs");
  assert.match(cikti, /canlıda kırık: { '\/yardim': '.*tatbikat.*' }/); // bot açılıyor, yalnız o ekran kırık
  assert.match(cikti, /Tatbikat başarılı/);
  assert.equal(canli().join(), once);
  assert.match(await dokun("/yardim"), /./);
});

test("canlı bot çökerse önceki sürüme bir kez dönülür", async () => {
  kaynakKoy(saglam[DOSYA]);
  const [klasor] = canli();
  const bozukKlasor = mkdtempSync(join(kok, "cokuk-"));
  cpSync(klasor, bozukKlasor, { recursive: true });
  writeFileSync(join(bozukKlasor, "cloudflare_worker.js"), "throw new Error('açılmaz');");
  writeFileSync(`${canliYeri}-onceki`, readFileSync(canliYeri));
  writeFileSync(canliYeri, `${bozukKlasor}\nbozuk`);
  assert.match((await onarici()).cikti, /önceki sürüme dönüldü/);
  assert.equal(canli()[0], klasor);
});
