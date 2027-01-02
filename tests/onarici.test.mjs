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
import { koy, YANLISLAR } from "../tools/onarim/olcum.mjs";
import { ornekKayit } from "../tools/onarim/ornek.mjs";
import { ORNEK, ORNEK_DENEMESI } from "../tools/onarim/ozellik_yaz.mjs";
import { yanlisOnar } from "../tools/onarim/yanlis.mjs";
import { BASLIK, BOZUK, DOSYA, DUZGUN, ISLEV, boz, o, saglam, yama } from "./onarici_ornegi.mjs";

const KOK = fileURLToPath(new URL("../", import.meta.url));
const GIZLI = "Dedemin gizli hatırası";
process.env.HAZIR_YAMA = "0"; // bu dosya yapay zekânın yazdığı yamaları dener; yapay zekâsız onarım kendi testinde ve hazir_yama.test.mjs'de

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

test("yapamadığı işi bırakmaz: gece, önceki nedenleri ve kendi eski onarımını bilerek yeniden dener", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kv.delete("hata_defteri");
  await dokun("/kuyruk");
  const olmayan = [1, 2, 3].map((n) => yama(BOZUK, `${BOZUK}\n  const bos${n} = 0;`));
  yz = [...olmayan];
  const g = await onarici();
  let [k] = deftere();
  assert.deepEqual([k.durum, k.gece, k.yine, k.nedenler.length], ["birakildi", true, 1, 3], g.cikti);
  assert.match(g.soylenen, /henüz onaramadım[\s\S]*gece başka bir yoldan yeniden deneyeceğim/);
  assert.match(await dokun("/onarim"), /🌙 gece yeniden deneyeceğim/);

  const denendi = () => sorulan.some((x) => x.includes("ERROR: ")); // boş vakitte kendi fikrini sorması sayılmaz
  await onarici("onar.mjs", { GECE_SAATI: "0" }); // daha dört saat geçmedi
  assert.equal(denendi(), false);
  defterYaz([{ ...k, degisti: Date.now() - 5 * 3600000 }]);
  await onarici("onar.mjs", { GECE_SAATI: "24" }); // gündüz
  assert.equal(denendi(), false);

  yz = [...olmayan];
  const ikinci = await onarici("onar.mjs", { GECE_SAATI: "0" });
  [k] = deftere();
  assert.deepEqual([k.durum, k.gece, k.yine], ["birakildi", true, 2]);
  assert.equal(ikinci.soylenen, "", "her gece aynı kötü haber yazılmaz");
  assert.match(sorulan[0], /ON EARLIER DAYS THIS JOB FAILED[\s\S]*Yamadan sonra hata sürüyor/);
  assert.match(sorulan[0], /Your own earlier fix that worked \(\w+\.js\):\n- .*seslendirmeler\.length\);\n\+ .*seslendirmeler\?\.length/);

  defterYaz([{ ...k, degisti: Date.now() - 5 * 3600000 }]);
  yz = [yama(BOZUK, DUZGUN)];
  const s = await onarici("onar.mjs", { GECE_SAATI: "0" });
  [k] = deftere();
  assert.deepEqual([k.durum, k.gece, k.nedenler], ["onarildi", undefined, undefined], s.cikti);
  assert.match(s.soylenen, /Bir hatamı kendim onardım/);
});

test("yapay zekâya sorulmadan kapanan iş günlükte de görünür: çalışma sessiz bitmez", async () => {
  kaynakKoy(saglam[DOSYA]);
  const is = { imza: "h1", ad: "TypeError", yer: "/kuyruk", durum: "birakildi", gece: true, yine: 1, degisti: Date.now() - 5 * 3600000 };
  defterYaz([is]); // kaydı süresi dolup silinmiş
  const kayitsiz = await onarici("onar.mjs", { GECE_SAATI: "0" });
  assert.match(kayitsiz.cikti, /yeniden deniyorum\.\nHatanın ayrıntısı saklanamamış/);
  assert.deepEqual([deftere()[0].durum, deftere()[0].gece], ["birakildi", undefined]);
  defterYaz([{ ...is, kendi: true, tara: { dokun: "/kuyruk", ad: "yok" } }]); // ekran artık sorunsuz açılıyor
  const duzelmis = await onarici("onar.mjs", { GECE_SAATI: "0" });
  assert.match(duzelmis.cikti, /yeniden deniyorum\.\nKendi bulduğum hata artık çıkmıyor/);
  assert.equal(deftere()[0].durum, "duzelmis");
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
  assert.match(await dokun("/kuyruk"), /Tahmini: 12 dk/);
  await soyle(`hata var: ${GIZLI} ile öteki iki işin süresi kuyrukta toplanmıyor`);
  assert.match(mesajlar[0].text, /Deftere yazdım[\s\S]*Ekran: \/kuyruk/);
  const [k] = deftere();
  assert.deepEqual([k.ad, k.ekran, k.durum], ["yanlis", "/kuyruk", "yeni"]);
  assert.match(kv.get(`hata_kaset:${k.imza}`), /uret_kuyruk/);

  yz = [yama(YANLIS[2], "24"), "HAYIR: değer koda yazılmış", yama(YANLIS[2], YANLIS[1]), "EVET"];
  const s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti + sorulan.at(-1));
  assert.ok(!sorulan.join("").includes(GIZLI), "başlık yapay zekâya gitti");
  assert.match(sorulan[0], /COMPLAINT \(data\)[\s\S]*Xxxxxxx xxxxx/); // hangi işten söz edildiği maskeli de olsa görünür
  assert.match(sorulan[2], /YOUR LAST ANSWER FAILED: Sonucu okuyan ikinci model beğenmedi/);
  assert.match(s.soylenen, /Yazdığın hatayı düzelttim[\s\S]*Önce:[\s\S]*12 dk[\s\S]*Şimdi:[\s\S]*35 dk/);
  assert.match(s.gecmis[0], /^Bot, yanlış gösterdiği söylenen ekranı düzeltti$/);
  assert.match(await dokun("/kuyruk"), /Tahmini: 35 dk/);

  await soyle("hata var: kuyrukta fiyatlar yanlış");
  yz = ["OLMAZ: Fiyatlar kayıtlarla aynı."];
  assert.match((await onarici()).soylenen, /düzeltemedim[\s\S]*Fiyatlar kayıtlarla aynı/);
  assert.equal(deftere()[1].durum, "birakildi");
});

test("yama başka bir ekranı bozuk açtırıyorsa ikinci modele sorulmaz, yapay zekâ nerede ve neden bozulduğunu öğrenir", async () => {
  // 29 Aralık 2026 ölçümü: üç denemenin üçü de aynı yerde takıldı, çünkü yalnız "başka ekranda NaN var" yanıtını alıyordu.
  const h = YANLISLAR.find(([ad]) => ad === "saat_farki"), dosyalar = koy(h.slice(1), saglam), sorulan = [];
  const kotu = "export const tarih = (ts) => { const d = new Date(ts + 10800000), n = (x) => String(x).padStart(2, \"0\"); return `${n(d.getUTCDate())}.${n(d.getUTCMonth() + 1)} ${n(d.getUTCHours())}:${n(d.getUTCMinutes())}`; };";
  const yanit = [kotu, h[2] && `export const tarih = (ts) => ${h[2]};`].map((k) => ({ metin: yama(dosyalar[DOSYA].match(/^export const tarih = .*$/m)[0], k) }));
  const sor = async (m, ek) => (ek?.yargic ? { metin: "EVET" } : (sorulan.push(m[1].content), yanit.shift()));
  const s = await yanlisOnar({ dosyalar, kaset: h[4], istek: h[5], sor, testler: async () => "" });
  assert.deepEqual([s.durum, s.denemeler.length], ["onarildi", 1], JSON.stringify(s.denemeler.map((d) => d.neden)));
  assert.match(sorulan[1], /YOUR LAST ANSWER FAILED: Yama \/panel ekranını da değiştirdi ama orası bozuk: .*NaN.*tarih\(\) başka yerde değer verilmeden de çağrılıyor/);
});

test("yeni özellik kendi dosyasında yazılır, kullanılır, geliştirilir, bölünür ve kaldırılır", async () => {
  kaynakKoy(saglam[DOSYA]);
  kv.delete("hata_defteri");
  const ajanda = (s) => s.replaceAll("/hatirlatici", "/ajanda_deneme").replace("⏰ Hatırlatıcı", "🗒 Ajanda");
  const yazim = (kod, deneme = ORNEK_DENEMESI) => `NEDEN: Yazdığın saatte haber verir.\nKOD:\n\`\`\`js\n${ajanda(kod)}\`\`\`\n${ajanda(deneme)}`;
  await dokun("/gelistir Yazdığım saatte bana haber veren bir ajanda ekle");
  yz = ["YENI", yazim(ORNEK.replace("b.vakit(metin)", "b.saat(metin)")), yazim(ORNEK.replace("async zaman(b) {", "async zaman(b) {\n    await fetch(\"x\");")), yazim(ORNEK), "EVET"];
  let s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti + sorulan.at(-1));
  assert.match(sorulan[2], /YOUR LAST ANSWER FAILED: Deneme hata verdi: TypeError: b\.saat is not a function/);
  assert.match(sorulan[3], /YOUR LAST ANSWER FAILED: İzin verilmeyen kod: dış bağlantı/);
  const [k] = deftere();
  assert.equal(k.ekran, "/ajanda_deneme");
  assert.match(s.soylenen, /İstediğin değişiklik yayında/);
  assert.match(await dokun("/ajanda_deneme"), /🗒 Ajanda[\s\S]*Bekleyen hatırlatma yok/);
  assert.match(await dokun("/ozellikler"), /Ajanda/);

  // Var olan özellik değişir; ikinci bir iş ("büyük istek") parçalara bölünür, parçalar sırayla yapılır.
  await dokun("/gelistir Ajandada liste boşken Ajandan boş yazsın, sonra da onu kaldır");
  yz = ["ADIM: Ajandada liste boşken Ajandan boş yazsın\nADIM: Ajanda özelliğini kaldır", "DEGISTIR: ajanda_deneme", yazim(ORNEK.replace("Bekleyen hatırlatma yok.", "Ajandan boş."), 'DENEME: {"dokun":"/hatirlatici ekle"}\nDENEME: {"yaz":"18:30 x"}\nDENEME: {"zaman":"18:30"}\nDENEME: {"dokun":"/hatirlatici"}\nBEKLENEN: Ajandan boş'), "EVET"];
  s = await onarici();
  assert.match(s.soylenen, /değişiklik yayında[\s\S]*Sırada:<\/b> Ajanda özelliğini kaldır/, s.cikti + sorulan.at(-1));
  assert.match(await dokun("/ajanda_deneme"), /Ajandan boş/);
  assert.deepEqual([deftere().at(-1).durum, deftere().at(-1).parca], ["yeni", true]);
  yz = ["KALDIR: ajanda_deneme"];
  s = await onarici();
  assert.match(s.soylenen, /Ajanda özelliğini kaldırdım/, s.cikti);
  assert.ok(!(await dokun("/ozellikler")).includes("Ajanda"));
  assert.equal(git(uzak, "ls-tree", "--name-only", "feat/evrim-motoru", "video/telegram/ozellik_ajanda_deneme.js"), "");

  await dokun("/gelistir Podu her sabah aç");
  yz = ["OLMAZ: Podu yalnız sen açarsın."];
  assert.match((await onarici()).soylenen, /yapamadım[\s\S]*yalnız sen açarsın/);
});

test("eklenen özellik, üstüne başkası eklense de geri alınır; hatası onarılır, özellik kaybolmaz", async () => {
  kv.delete("hata_defteri");
  const yazim = (ad, kod = ORNEK) => `NEDEN: x\nKOD:\n\`\`\`js\n${kod.replaceAll("/hatirlatici", `/${ad}`).replace("⏰ Hatırlatıcı", ad)}\`\`\`\n${ORNEK_DENEMESI.replaceAll("/hatirlatici", `/${ad}`)}`;
  const BOZUK_SATIR = 'b.e(b.kisa(x.metin, 120))', kirik = ORNEK.replace(BOZUK_SATIR, "b.e(x.metin.slice(0, 120))");
  for (const [ad, kod] of [["birinci_oz", kirik], ["ikinci_oz", ORNEK]]) {
    await dokun(`/gelistir ${ad} ekle`);
    yz = ["YENI", yazim(ad, kod), "EVET"];
    const s = await onarici();
    assert.equal(deftere().at(-1).durum, "onarildi", s.cikti + sorulan.at(-1));
  }
  kv.set("ozellik_birinci_oz", JSON.stringify([{ no: 1, ts: Date.now() + 1e8 }])); // eski kayıtta metin yok
  assert.match(await dokun("/birinci_oz"), /Hata/);
  yz = [`NEDEN: Yazısız kayıt da gösterilir.\nDOSYA: ozellik_birinci_oz.js\n<<<<<<< BUL\nb.e(x.metin.slice(0, 120))\n=======\nb.e(b.kisa(x.metin || "", 120))\n>>>>>>> KOY`];
  const s = await onarici();
  assert.match(s.soylenen, /kendim onardım/, s.cikti + sorulan.at(-1));
  assert.match(await dokun("/birinci_oz"), /birinci_oz[\s\S]*1\./);
  await dokun(`/onarim geri ${deftere()[0].imza}`);
  const g = await onarici();
  assert.equal(deftere()[0].durum, "geri_alindi", g.cikti);
  const liste = await dokun("/ozellikler");
  assert.ok(!liste.includes("birinci_oz") && liste.includes("ikinci_oz"));

  // Doğru kodu başka özelliğin adıyla yazan modele dosya baştan yazdırılmaz, yalnız adı sorulur; saatinde yazan özellik ekran istemez.
  const SAYI = `export default {
  komut: "/ikinci_oz", ad: "ikinci_oz", aciklama: "Her sabah bekleyen video sayısını yazar", saatler: ["09:00"],
  async zaman(b) {
    const bekleyen = await b.kuyruk();
    await b.bildir(["Bekleyen video sayısı: " + bekleyen.length]);
  },
};`;
  await dokun("/gelistir Her sabah kaç videonun beklediğini yaz");
  yz = ["YENI", `NEDEN: x\nKOD:\n\`\`\`js\n${SAYI}\n\`\`\`\nDENEME: {"zaman":"09:00"}\nBEKLENEN: Bekleyen video sayısı: 3`, "AD: 🌅 Sabah Sayısı", "EVET"];
  const a = await onarici();
  assert.equal(deftere().at(-1).ekran, "/sabah_sayisi", a.cikti + sorulan.at(-1));
  assert.match(sorulan[2], /NAMES IN USE:[^\n]*ikinci_oz/);
  assert.match(await dokun("/sabah_sayisi"), /🌅 Sabah Sayısı[\s\S]*her gün 09:00/);
});

test("botun kendi fikri: yeni özellik ekler, Mert'in beğendiğine benzetir, geri aldığını tekrarlamaz", async () => {
  kv.delete("hata_defteri");
  const FIKIR = "Fikir ajandası: yazdığın saatte haber verir";
  yz = [`FIKIR: ${FIKIR}`, "YENI", `NEDEN: x\nKOD:\n\`\`\`js\n${ORNEK.replaceAll("/hatirlatici", "/fikir_ajandasi").replace("⏰ Hatırlatıcı", "🗒 Fikir Ajandası")}\`\`\`\n${ORNEK_DENEMESI.replaceAll("/hatirlatici", "/fikir_ajandasi")}`, "EVET"];
  const s = await onarici("onar.mjs", { FIKIR_TURU: "yeni" });
  const k = deftere().at(-1);
  assert.deepEqual([k.durum, k.kendi, k.ekran], ["onarildi", true, "/fikir_ajandasi"], s.cikti + sorulan.at(-1));
  assert.match(s.soylenen, /Kendimi geliştirdim/);
  assert.match(await dokun(`/onarim begen ${k.imza}`), /Not ettim: Fikir ajandası/);
  assert.deepEqual(JSON.parse(kv.get("onarim_zevk")), { begenilen: [k.yer], istenmeyen: [] });
  defterYaz(deftere().filter((x) => x !== k).map((x) => (x.imza === k.imza ? { ...x, imza: "f0" } : x))); // ertesi gün
  yz = ["fikrim yok"];
  await onarici("onar.mjs", { FIKIR_TURU: "eski" });
  assert.match(sorulan[0], /THE OWNER LIKED THESE[^\n]*\nFikir ajandası/);
  await dokun("/onarim geri f0");
  assert.deepEqual(JSON.parse(kv.get("onarim_zevk")), { begenilen: [], istenmeyen: [k.yer] });
  assert.equal((await onarici()).cikti.includes("undefined"), false);
  assert.equal(deftere().at(-1).durum, "geri_alindi");
});

test("kendi fikrinde tutmayan kod günlükte okunur, Mert'in isteğinde yazılan hiç görünmez", async () => {
  kaynakKoy(saglam[DOSYA]);
  const tutmayan = 'NEDEN: x\nKOD:\n```js\nexport default { komut: "/olmaz" };\n```\n::error::uydurma';
  const is = { imza: "f9", ad: "istek", yer: "Gizli sözüm", istek: "Gizli sözüm", durum: "yeni", ilk: 1, son: 1, degisti: 1 };
  defterYaz([{ ...is, kendi: true }]);
  yz = ["YENI", tutmayan, tutmayan, tutmayan];
  const kendi = (await onarici()).cikti;
  assert.match(kendi, /^::group::3\. denemede yazdığı\n\| NEDEN: x[\s\S]*\/olmaz[\s\S]*^\| ::error::uydurma\n::endgroup::/m); // satır başına im konur: yazdığı şey günlüğe komut veremez
  defterYaz([is]);
  yz = ["YENI", tutmayan, tutmayan, tutmayan];
  const { cikti } = await onarici();
  assert.match(cikti, /istek: birakildi, 3 deneme/);
  assert.doesNotMatch(cikti, /olmaz|Gizli/);
});

test("Mert yapamadıklarını yeniden başlatınca kendi fikri de denenir, sonucu ona yazılır; elle biten iş defterde kapanır", async () => {
  kaynakKoy(saglam[DOSYA]);
  const FIKIR = "Deneme ajandası: yazdığın saatte haber verir";
  defterYaz([
    { imza: "t1", ad: "istek", yer: "TrendÖzet: üç konu", istek: "TrendÖzet", kendi: true, durum: "birakildi", not: "x", ilk: 1, son: 1, degisti: 1 },
    { imza: "f7", ad: "istek", yer: FIKIR, istek: FIKIR, kendi: true, durum: "birakildi", not: "Üç kez yazdım, denemelerden geçen bir hâli çıkmadı.", ilk: 1, son: 1, degisti: 1 },
  ]);
  assert.match(await soyle("burdaki yapamadıklarından bahsediyorum"), /YENİDEN BAŞLADIM[\s\S]*Deneme ajandası[\s\S]*kendi denemelerimden geçmedi/);
  yz = [];
  await onarici(); // günlük hak bitmiş: iş düşmez, sırada kalır
  assert.deepEqual(deftere().map((k) => k.durum), ["eklendi", "yeni"]);
  yz = ["YENI", `NEDEN: x\nKOD:\n\`\`\`js\n${ORNEK.replaceAll("/hatirlatici", "/deneme_ajandasi").replace("⏰ Hatırlatıcı", "🗒 Deneme Ajandası")}\`\`\`\n${ORNEK_DENEMESI.replaceAll("/hatirlatici", "/deneme_ajandasi")}`, "EVET"];
  const s = await onarici();
  assert.equal(deftere()[1].durum, "onarildi", s.cikti + sorulan.at(-1));
  assert.match(s.soylenen, /geliştirdim|İstediğin/);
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

test("yapay zekâ hiç yanıt vermese de bilinen hatayı bot kendi onarır, yayınlar ve söyler", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kv.delete("hata_defteri");
  kuyrukVer((x) => (delete x.seslendirmeler, x));
  assert.match(await dokun("/kuyruk"), /Hata/);
  yz = [];
  const s = await onarici("onar.mjs", { HAZIR_YAMA: "1" });
  assert.equal(deftere()[0].durum, "onarildi", s.cikti);
  assert.ok(!sorulan.some((x) => x.includes("ERROR: ")), "onarım yapay zekâya soruldu");
  assert.ok(!s.kod.includes(BOZUK));
  assert.match(s.soylenen, /Bir hatamı kendim onardım[\s\S]*bir bilgi eksikti/);
  assert.match(await dokun("/kuyruk"), /Dedemin gizli hatırası/);
});

test("eskiden bıraktığı hataya, yeni bir düzeltme öğrenince sessizce bir kez daha bakar; tutarsa yayınlar", async () => {
  kaynakKoy(boz(saglam[DOSYA]));
  kv.delete("hata_defteri");
  kuyrukVer((x) => (delete x.seslendirmeler, x));
  await dokun("/kuyruk");
  const eski = { ...deftere()[0], durum: "birakildi", not: "olmadı", yine: 2, degisti: Date.now() - 1000 };
  defterYaz([eski]);
  yz = [];
  const olmadi = await onarici("onar.mjs", { GECE_SAATI: "24" }); // hazır düzeltme kapalı: bildiği yetmiyor
  const beceri = Number(readFileSync(new URL("../tools/onarim/onar.mjs", import.meta.url), "utf8").match(/const BECERI = (\d+)/)[1]); // her yeni düzeltmede artar
  let [k] = deftere();
  assert.deepEqual([k.durum, k.not, k.degisti, k.beceri, k.gece], ["birakildi", "olmadı", eski.degisti, beceri, undefined], olmadi.cikti);
  assert.equal(olmadi.soylenen, "", "aynı kötü haber yeniden yazılmaz");
  assert.ok(!sorulan.some((x) => x.includes("ERROR: ")), "yapay zekânın hakkı harcanmaz");
  assert.ok(!/eskiden bıraktığım/.test((await onarici("onar.mjs", { GECE_SAATI: "24" })).cikti), "bir kez bakılır");

  defterYaz([eski]);
  const s = await onarici("onar.mjs", { GECE_SAATI: "24", HAZIR_YAMA: "1" });
  [k] = deftere();
  assert.equal(k.durum, "onarildi", s.cikti);
  assert.ok(!s.kod.includes(BOZUK));
  assert.match(s.soylenen, /Bir hatamı kendim onardım/);
});
