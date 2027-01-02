// Büyük konu listeleri yayında kodun dışındadır (video/telegram/veri.js, paket_hazirla.mjs): bot Cloudflare'in 3 MB sınırını aşmasın, listeler de eksilmesin.
import assert from "node:assert/strict";
import { mkdtempSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { after, test } from "node:test";
import { pathToFileURL } from "node:url";
import { ayir, hazirla } from "../video/telegram/paket_hazirla.mjs";

const klasor = mkdtempSync(join(tmpdir(), "paket-")), PAKET = join(klasor, "kod/"), VERI = join(klasor, "veri/");
after(() => rmSync(klasor, { recursive: true, force: true }));
const adlar = hazirla(PAKET, VERI), yazi = readFileSync(join(VERI, "listeler.json"), "utf8"), listeler = JSON.parse(yazi);
const paketten = (ad) => import(pathToFileURL(join(PAKET, ad)).href);
const satir = (n, ek = "") => Array.from({ length: n }, (_, i) => `  [["söz${i}\\\\p{L}*", "iş"], null, "${"doğrusu ".repeat(12)}"]${ek},`).join("\n");

test("Yalnız büyük ve saf liste koddan ayrılır; kalanı harfi harfine aynı kalır", () => {
  const raf = {}, buyuk = `const A = birKez(() => [\n${satir(1200)}\n]);`, yeni = ayir(`// baş\n${buyuk}\nconst b = A().length;\n`, raf);
  assert.equal(yeni, 'import { raftan } from "./veri.js";\n// baş\nconst A = birKez(() => raftan("A"));\nconst b = A().length;\n');
  assert.equal(raf.A.length, 1200);
  assert.equal(raf.A[3][0][0], "söz3\\p{L}*");
  for (const kalan of [
    `const A = birKez(() => [\n${satir(20)}\n]);`, // küçük
    `const A = birKez(() => [\n${satir(1200)}\n  [["x"], /kalıp/u, "y"],\n]);`, // düzenli ifade yazıya çevrilemez
    `const A = birKez(() => [\n${satir(1200)}\n  ...BASKA,\n]);`, // dosyanın başka adı
    `const A = birKez(() => [\n${satir(1200)}\n  [undefined],\n]);`, // JSON'da null olurdu
    `const A = [\n${satir(1200)}\n];`, // dosya açılırken okunan liste beklenemez
  ]) { const r = {}; assert.equal(ayir(kalan, r), kalan); assert.deepEqual(r, {}); }
  assert.throws(() => ayir(buyuk, { A: [1] }), /A adında iki büyük liste/);
});

test("Paket botun bütün dosyalarını taşır, en büyük liste kodda değil dosyadadır", () => {
  const KOK = new URL("../video/telegram/", import.meta.url), js = (k) => readdirSync(k).filter((x) => x.endsWith(".js")).sort();
  assert.deepEqual(js(PAKET), js(KOK));
  assert.ok(adlar.includes("SON_ISLER") && listeler.SON_ISLER.length > 4000, `ayrılanlar: ${adlar}`);
  const fark = readFileSync(new URL("yontem.js", KOK)).length - readFileSync(join(PAKET, "yontem.js")).length;
  assert.ok(fark > 2e6, `yontem.js yalnız ${fark} bayt küçüldü`);
  assert.ok(yazi.length < 20e6, "listeler.json sitenin dosya başına 25 MB sınırına yaklaştı"); // Türkçe harfle bayt ~%10 fazla
  assert.match(readFileSync(join(PAKET, "veri.js"), "utf8"), /^const DISARIDA = true;/m);
});

test("Listeler bir kez okunur, kopan okuma yinelenir ve bot konuyu kaynaktaki gibi tanır", async () => {
  const { listeleriGetir, listeDenemesi, raftan } = await paketten("veri.js");
  const [asil, yeni] = await Promise.all([import("../video/telegram/yontem.js"), paketten("yontem.js")]);
  const istenen = []; let bozuk = 1;
  const env = { ASSETS: { fetch: async (r) => { istenen.push(new URL(r.url).pathname); return bozuk-- > 0 ? new Response("", { status: 503 }) : new Response(yazi); } } };
  const sesli = console.error, hatalar = []; console.error = (x) => hatalar.push(x);
  try {
    assert.deepEqual(raftan("SON_ISLER"), []);
    assert.equal(yeni.konununIsi("Meddah"), ""); // listesiz başlayan iş durmaz
    await Promise.all([listeleriGetir(env), listeleriGetir(env)]); // aynı anda iki iş
    await listeleriGetir(env);
  } finally { console.error = sesli; }
  assert.deepEqual(istenen, ["/veri/listeler.json", "/veri/listeler.json"]);
  assert.ok(hatalar.includes("[veri] SON_ISLER okunmadan istendi") && hatalar.includes("[veri] listeler okunamadı: HTTP 503"), hatalar.join("\n"));
  assert.equal(await listeDenemesi(env), "");
  assert.match(await listeDenemesi({ ASSETS: { fetch: async () => new Response("", { status: 404 }) } }), /konu listeleri okunamadı: HTTP 404/);
  assert.equal(yeni.sozlukMetni(), asil.sozlukMetni());
  assert.equal(yeni.YONTEM_IZI(), asil.YONTEM_IZI()); // iz değişmezse hazır senaryolar yeniden yazılmaz
  // Listesiz başlamış olmak iz bırakmaz: listeler gelince bot konuyu kaynaktaki gibi tanır.
  for (const konu of ["Meddah", "Kameraman", "Yosun toplayan kadın", "Balıkçı ağını çeker"]) assert.equal(yeni.konununIsi(konu), asil.konununIsi(konu), konu);
  assert.ok(yeni.konununIsi("Meddah"));
});

test("Kaynaktan açılan bot liste okumaz", async () => {
  const { listeleriGetir, listeDenemesi } = await import("../video/telegram/veri.js");
  const env = { ASSETS: { fetch: async () => assert.fail("okunmamalı") } };
  await listeleriGetir(env);
  await listeleriGetir(undefined);
  assert.equal(await listeDenemesi(env), "");
});
