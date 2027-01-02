// Mesajı düzeltmesini de söyleyen JavaScript hataları: her tür gerçekten çalıştırılıp bozulur, ilk aday çalıştırılır ve doğru sonucu vermesi beklenir.
import assert from "node:assert/strict";
import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { hazirAdaylar } from "../tools/onarim/hazir_yama.mjs";

// [işlevin gövdesi, verilen değer, mesajda geçen, onarılınca dönen]
const TURLER = [
  ["const o = {}; o[k.ad].say = 1; return o;", { ad: "a" }, "Cannot set properties", { a: { say: 1 } }],
  ["const o = { a: {} }; o.a.b.c += k.n || 2; return o;", {}, "reading 'c'", { a: { b: { c: 2 } } }],
  ["const o = { a: {} }; o.a.b.c++; return o;", {}, "reading 'c'", { a: { b: { c: 1 } } }],
  ["const { ad = \"yok\" } = k.kisi; return ad;", {}, "reading 'ad'", "yok"],
  ["const { ad } = k.kisi; return ad || \"yok\";", {}, "Cannot destructure", "yok"],
  ["const [a = 1, b = 2] = k.liste; return a + b;", {}, "not iterable", 3],
  ["const n = 1; n += 2; return n;", {}, "Assignment to constant", 3],
  ["return `Yayın: ${new Date(k.ts).toISOString().slice(0, 10)}`;", {}, "Invalid time value", "Yayın: tarihi yok"],
  ["return new Intl.DateTimeFormat(\"tr\", { timeZone: \"Europe/Istanbul\" }).format(new Date(k.ts)) + \"!\";", {}, "Invalid time value", "!"],
  ["return `${\"█\".repeat(10 - k.n)}|`;", { n: 12 }, "Invalid count value", "|"],
  ["return k.liste.reduce((a, b) => a + b);", { liste: [] }, "Reduce of empty array", 0],
  ["return \"ad\" in k.kisi;", {}, "'in' operator", false],
  ["return JSON.parse(k.metin).ad || \"yok\";", { metin: "<html>" }, "JSON", "yok"],
  ["return (await new Response(k.metin).json()).ad || \"yok\";", { metin: "<html>" }, "JSON", "yok"],
  ["return Object.keys(k.kisi).length;", {}, "undefined or null", 0],
  ["return k.baslik();", { baslik: "Ada" }, "is not a function", "Ada"],
  ["const a = b + 1;\n  const b = 2;\n  return a + b;", {}, "before initialization", 5],
];

test("bilinen JavaScript hatalarının ilk adayı hatayı kapatır ve doğru sonucu verir", async () => {
  const yer = mkdtempSync(join(tmpdir(), "klasik-"));
  try {
    for (const [i, [govde, girdi, mesaj, sonuc]] of TURLER.entries()) {
      const kod = `export async function dene(k) {\n  ${govde}\n}\n`, calis = async (ad, x) => { writeFileSync(join(yer, ad), x); return (await import(pathToFileURL(join(yer, ad)).href)).dene(structuredClone(girdi)); };
      const hata = await calis(`kart${i}.js`, kod).then(() => null, (h) => h);
      assert.ok(hata?.message.includes(mesaj), `${govde}: ${hata?.message}`);
      const l = hazirAdaylar({ dosyalar: { [`kart${i}.js`]: kod }, hata: { ad: hata.name, mesaj: hata.message, yigin: hata.stack.includes("file://") ? hata.stack : `${hata.stack}` } });
      assert.ok(l.length, `${govde}: aday yok`);
      const [ilk] = l.sort((a, b) => a.duzey - b.duzey);
      assert.deepEqual(await calis(`kart${i}_y.js`, ilk.kod).catch((h) => h.message), sonuc, ilk.kod);
    }
  } finally {
    rmSync(yer, { recursive: true, force: true });
  }
});

test("doğru yazılmış benzer koda dokunulmaz", () => {
  const dene = (kod, mesaj, yer) => hazirAdaylar({ dosyalar: { "kart.js": kod }, hata: { ad: "TypeError", mesaj, yigin: `TypeError: ${mesaj}\n    at dene (file:///tmp/kart.js:${yer})` } });
  // Sabit başka işlevde tanımlıysa ya da değer zaten korunuyorsa aday çıkmaz.
  assert.ok(!dene("export function dene(k) {\n  const { ad } = k.kisi || {};\n  return ad;\n}\n", "Cannot destructure property 'ad' of 'undefined' as it is undefined.", "2:11").some((x) => x.not === "nesne"));
  assert.ok(!dene("export function dene(k) {\n  return k.bilinmeyenIs();\n}\n", "k.bilinmeyenIs is not a function", "2:12").some((x) => x.kod.includes("return k.bilinmeyenIs;")));
});
