// Yapay zekâsız onarımın koruma dersleri: bulunamayan kayıt, tabloda olmayan söz, verilmeyen değer ve hiçbir yerde geçmeyen alan adı.
import assert from "node:assert/strict";
import { test } from "node:test";
import { hazirAdaylar } from "../tools/onarim/hazir_yama.mjs";
import { kopyada, oynat } from "../tools/onarim/is.mjs";
import { ornekKaset } from "../tools/onarim/ornek.mjs";
import { boz, DOSYA, ekran, o, onar, saglam } from "./onarici_ornegi.mjs";

/** Kodda » işareti hatanın izindeki yerlerdir: ilki çıktığı yer, sonrakiler onu çağıranlar. Dönen adaylarda yeni: eklenen ya da değişen satır. */
function adaylar(kod, mesaj) {
  const yerler = [];
  const duz = kod.split("\n").map((s, i) => { for (let n; (n = s.indexOf("»")) >= 0; s = s.slice(0, n) + s.slice(n + 1)) yerler.push(`${i + 1}:${n + 1}`); return s; });
  const dosyalar = { "kart.js": duz.join("\n"), "oteki.js": "export const a = (k) => k.baslik + k.baslik + k.baslik;\n" };
  const hata = { ad: "TypeError", mesaj, yigin: `TypeError: ${mesaj}\n${yerler.map((y, n) => `    at f${n} (file:///tmp/kart.js:${y})`).join("\n")}` };
  return hazirAdaylar({ dosyalar, hata }).map((x) => ({ ...x, yeni: x.kod.split("\n").find((s, i) => s !== duz[i]).trim() }));
}

test("bulunamayan kayıt işlevin başında karşılanır, ne döneceği dosyanın alışkanlığından gelir", () => {
  const kod = (ek) => `${ek}export async function kart(o, id) {\n  const g = await gecmisOku(o);\n  const k = g.find((x) => x.id === id);\n  return ciz(o, [k.»baslik], []);\n}\n`;
  const hata = "Cannot read properties of undefined (reading 'baslik')", var_ = (l, s) => l.some((x) => x.yeni === s);
  assert.ok(var_(adaylar(kod(""), hata), "if (!k) return null;"));
  assert.ok(var_(adaylar(kod(""), hata), 'if (!k) return ciz(o, ["⚠️ Bu bilgi şu an okunamadı. Birazdan yeniden dene."], []);'), "ekran sessiz kalmasın diye");
  const l = adaylar(kod('export function sil(o, k) {\n  if (!k) return ciz(o, ["Video yok."], []);\n  return 1;\n}\n'), hata);
  assert.deepEqual(l.filter((x) => x.not === "koruma").map((x) => [x.yeni, x.duzey])[0], ['if (!k) return ciz(o, ["Video yok."], []);', 0], "aynı adı yoklayan satır önce denenir");
  // Döngünün içindeki ad işlevin başında tanımlı değildir, oraya koruma konmaz.
  assert.ok(!adaylar('export function liste(g) {\n  return g.map((k) => k.baslik.»slice(0, 5));\n}\n', "Cannot read properties of undefined (reading 'slice')").some((x) => x.not === "koruma"));
});

test("hata çağrılan işlevde çıksa da koruma, kaydı yoklamadan verene konur", () => {
  const kod = (oku) => `const gecti = (h) => h.»abone > 5;\nexport async function satir(o) {\n  const h = ${oku};\n  return »gecti(h) ? "Tamam" : "Az kaldı";\n}\n`, hata = "Cannot read properties of null (reading 'abone')";
  const koruma = (k) => adaylar(k, hata).filter((x) => x.yeni === "if (!h) return null;");
  assert.equal(koruma(kod('await oku(o, "hedef")')).length, 1);
  assert.equal(koruma(kod('await oku(o, "hedef", {})')).length, 0, "boş değeri olan okuma zaten korunuyor");
  const ic = `const ekran = (o, x) => x.liste.»map((b) => b.ad);\nexport async function oner(o) {\n  const liste = await yazdir(o);\n  const x = { ts: 1, liste };\n  return »ekran(o, x);\n}\n`;
  assert.ok(adaylar(ic, "Cannot read properties of null (reading 'map')").some((x) => x.yeni === "if (!liste) return null;"), "nesnenin içinde verilen değer");
});

test("tabloda olmayan söz ve verilmeyen değer", () => {
  const tablo = 'const EKRANLAR = { "/a": ac };\nexport async function komut(cmd, o) {\n  await »EKRANLAR[cmd](o);\n  return true;\n}\n';
  assert.ok(adaylar(tablo, "EKRANLAR[cmd] is not a function").some((x) => x.yeni.startsWith("if (!Object.hasOwn(EKRANLAR, cmd)) return")));
  const eksik = "export async function sor(env, { sure = 5, iz } = {}) {\n  iz.»push(sure);\n  return iz;\n}\n";
  assert.equal(adaylar(eksik, "Cannot read properties of undefined (reading 'push')")[0].yeni, "export async function sor(env, { sure = 5, iz = [] } = {}) {");
});

test("botun hiçbir yerinde geçmeyen alan adı en benzeyen bilinen adla değişir; kayıtta olan ad değişmez", async () => {
  const [ilk] = adaylar("export function yaz(k) {\n  return k.basli.»slice(0, 4);\n}\n", "Cannot read properties of undefined (reading 'slice')");
  assert.deepEqual([ilk.yeni, ilk.not], ["return k.baslik.slice(0, 4);", "alan_adi"]);
  assert.ok(!adaylar("export function yaz(k) {\n  return k.seslendirmeler.»slice(0, 4);\n}\n", "Cannot read properties of undefined (reading 'slice')").some((x) => x.not === "alan_adi"), "örnek kayıtta olan ad");
  assert.ok(!adaylar("export function yaz(k) {\n  return k.baslama.»slice(0, 4);\n}\n", "Cannot read properties of undefined (reading 'slice')").some((x) => x.not === "alan_adi"), "benzeyen ama başka bir bilgi");
  // Uçtan uca: eksik değer "?" ya da 0 yazılarak örtülmez, adın kendisi düzelir.
  const kod = boz(saglam[DOSYA], `  const kac = (await ${o}.a.kuyrukOku(${o}.env)).lengt;\n  await ${o}.a.tgCall(${o}.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: ${o}.chatId, text: \`Sırada \${kac} iş\` });`);
  const dosyalar = { ...saglam, [DOSYA]: kod }, kaset = { ...ornekKaset({ dokun: "/kuyruk" }), tara: true };
  const bot = { dosyalar, kaset: { ...kaset, hata: await kopyada(dosyalar, async (k) => (await oynat(k, kaset)).hatalar[0]) } };
  assert.equal(bot.kaset.hata?.ad, "EkranKusuru");
  const s = await onar(bot), metin = (await ekran({ ...bot.dosyalar, ...s.yeni }, bot.kaset)).map((m) => m.metin).join("\n");
  assert.deepEqual([s.durum, s.sorulan.length], ["onarildi", 0], s.not);
  assert.match(metin, /Sırada \d+ iş/);
});

test("içeri alınmadan kullanılan işlev alınır, ekranın elindeki araç önündeki adıyla çağrılır", () => {
  const hata = "baslikYap is not defined", kod = (ust) => `${ust}export function kart(k) {\n  return »baslikYap(k);\n}\n`;
  const dene = (ust) => hazirAdaylar({ dosyalar: { "kart.js": kod(ust).replace("»", ""), "oteki.js": "export const baslikYap = (k) => k.baslik;\n" }, hata: { ad: "ReferenceError", mesaj: hata, yigin: `ReferenceError: ${hata}\n    at kart (file:///tmp/kart.js:${ust.split("\n").length + 1}:10)` } })[0].kod;
  assert.match(dene('import { kisa } from "./oteki.js";\n\n'), /^import \{ baslikYap, kisa \} from "\.\/oteki\.js";\n\nexport/);
  assert.match(dene('import { ANA } from "./panel.js";\n\n'), /^import \{ ANA \} from "\.\/panel\.js";\nimport \{ baslikYap \} from "\.\/oteki\.js";\n\nexport/);
  const araci = "export const biri = (o) => o.a.kuyrukOku(o.env);\nexport async function say(o) {\n  return (await »kuyrukOku(o.env)).length;\n}\n";
  assert.equal(adaylar(araci, "kuyrukOku is not defined")[0].yeni, "return (await o.a.kuyrukOku(o.env)).length;");
});
