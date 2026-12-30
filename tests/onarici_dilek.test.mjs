// Mert'in küçük isteklerinde doğru yazılmış kod boşuna geri çevrilmemeli; tehlikeli kod yine geri çevrilmeli.
import assert from "node:assert/strict";
import test from "node:test";
import { istekYap, ozellikDene } from "../tools/onarim/gelistir.mjs";
import { dosyalariOku, ekranlariCek, kopyada } from "../tools/onarim/is.mjs";
import { sinirla } from "../tools/onarim/kapi.mjs";

const dosyalar = dosyalariOku(new URL("../video/telegram", import.meta.url).pathname), panel = dosyalar["panel.js"];
const degis = (bul, koy) => {
  assert.equal(panel.split(bul).length, 2, `panel.js'te bir kez olmalı: ${bul}`);
  return panel.replace(bul, () => koy);
};
const KUYRUK = "panel.js:kuyrukEkrani", ONAY = '    onay ? `🔔 Onayını bekleyen: <b>${onay} video</b>` : null,\n    plan.length', SIL = 'dugme("🗑 Hepsini Sil", "/uret_temizle", "danger")';

test("yeni yazı örnek kayıtta çıkmasa da ekranın öteki hâllerinde aranır; yalnız adı ya da yeri değişen düğme geçer", async () => {
  for (const [istek, yer, bul, koy, dokun, beklenen] of [
    ["kuyruk boşken Kuyrukta iş kalmadı yazsın", KUYRUK, '"Kuyruk boş. Yeni Video', '"Kuyrukta iş kalmadı. Yeni Video', "/kuyruk", "Kuyrukta iş kalmadı"],
    ["Hepsini Sil düğmesinin adı Kuyruğu Boşalt olsun", KUYRUK, SIL, SIL.replace("Hepsini Sil", "Kuyruğu Boşalt"), "/kuyruk", "Kuyruğu Boşalt"],
    ["ana ekranda bugün kaç videonun hata verdiği de yazsın", "panel.js:anaEkran", ONAY, ONAY.replace("    plan", '    bugun.some((k) => k.durum === "hata") ? `❌ Bugün hata veren: <b>${bugun.filter((k) => k.durum === "hata").length}</b>` : null,\n    plan'), "/panel", "Bugün hata veren"],
    ["üretim sürerken kaçıncı işin yapıldığı yazsın", KUYRUK, "  const disi = await denemeDisi(o, kuyruk, h);\n  if (disi) s.push(\"\", `🧪", "  if (uretiyor) s.push(`${kuyruk.findIndex((k) => k.id === durum.id) + 1}. sıradaki iş yapılıyor`);\n  const disi = await denemeDisi(o, kuyruk, h);\n  if (disi) s.push(\"\", `🧪", "/kuyruk", "sıradaki iş yapılıyor"],
    ["geçmişte ana ekran düğmesi YouTube düğmesinden önce gelsin", "panel.js:gecmisEkrani", '[dugme("📺 YouTube Videolarım", "/videolar"), ANA]', '[ANA, dugme("📺 YouTube Videolarım", "/videolar")]', "/gecmis", "ÜRETİM GEÇMİŞİ"],
  ]) {
    const yama = degis(bul, koy) && `NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY\nDENEME: {"dokun":"${dokun}"}\nBEKLENEN: ${beklenen}`;
    const s = await istekYap({ dosyalar, istek, testler: async () => "", sor: async (m, x = {}) => ({ metin: x.yargic ? "EVET" : m[0].content.startsWith("You plan") ? `OKU: ${yer}` : yama }) });
    assert.equal(s.durum, "onarildi", `${istek}: ${s.denemeler[0]?.neden}`);
  }
});

test("kodu yazan ekranın o anki hâlini, kayıttaki değerleri ve çağrılan yardımcıları görür; istek yer sorusunun sonundadır", async () => {
  const sorulan = [];
  await istekYap({ dosyalar, istek: "kuyrukta her işin süresi de yazsın", testler: async () => "", sor: async (m) => (sorulan.push(m), sorulan.length > 1 ? { hata: "dur" } : { metin: `OKU: ${KUYRUK}` }) });
  assert.match(sorulan[0][1].content, /OWNER'S WISH: kuyrukta her işin süresi de yazsın$/);
  const yazan = sorulan[1][1].content;
  for (const x of [/SCREEN \/kuyruk NOW[^]*Başlık a1[^]*🗑 Hepsini Sil/, /durum is one of: yayinda, onay, yuklenemedi, hata, gizli/, /HELPERS IT CALLS[^]*export function ortalama\(gecmis, is[^]*const turu = \(y\) =>/, /SOURCE:\n\/\/ panel\.js, lines/]) assert.match(yazan, x);
  assert.ok(sorulan[1].reduce((n, m) => n + m.content.length, 0) < 14000, "yanıta yer kalır");
});

test("örnek kayıtta çalışan ama kayıt boşken ekranı bozan istek geri çevrilir", async () => {
  const yeni = degis("  const s = [`📋 <b>ÜRETİM KUYRUĞU</b>  •  ${kuyruk.length} iş`];", "  const s = [`📋 <b>ÜRETİM KUYRUĞU</b>  •  ${kuyruk.length} iş`, `İlk iş: ${e(kuyruk[0].baslik)}`];");
  const s = await kopyada(dosyalar, (eski) => kopyada({ ...dosyalar, "panel.js": yeni }, async (k) => ozellikDene(eski, k, { adimlar: [{ dokun: "/kuyruk" }], beklenen: "İlk iş:" }, await ekranlariCek(eski))));
  assert.match(s.hata, /Deneme kayıt boşken hata verdi: TypeError/);
});

test("kaydın alanını okumak işlev çağırmak sayılmaz; işi başlatan kod nasıl yazılırsa yazılsın geçmez", () => {
  const yer = "  const dilim = g.slice(p * N, p * N + N);\n  const s = [`🎞", araya = (kod, bas = "") => `${bas}${degis(yer, `${kod}\n${yer}`)}`, dugmesi = (x) => degis(SIL, x);
  const neden = (kod, ek) => sinirla(dosyalar, { "panel.js": kod }, "istek", ek).hata || "";
  for (const kod of ['  const n = g.filter((k) => k.durum === "hata" && k?.durum).length;', "  const durum = await uretimOku(o);\n  const ad = durum?.baslik;"]) assert.equal(neden(araya(kod)), "", kod);
  for (const kod of [
    "  const { uretimPoduAc } = o.a;\n  await uretimPoduAc(o.env);", "  const { isEkle } = o.a;\n  await isEkle(o.env, {});", "  const f = o.a.isEkle;\n  await f(o.env, {});", '  await o.a["isEkle"](o.env, {});',
    "  const f = isDegistir;\n  await f(o, g[0].id, () => {});", "  await [isDegistir][0](o, g[0].id, () => {});", "  g[0].durum(o);", "  g[0].durum?.(o);", '  g[0].durum = "yayinda";',
  ]) assert.match(neden(araya(kod)), /Korunan yere|İzin verilmeyen/, kod);
  assert.match(neden(araya("  await z.ekran(o);", 'import * as z from "./cizmeden.js";\n')), /Korunan yere|İzin verilmeyen/);
  assert.match(neden(araya("  const f = z.durum;", 'import * as z from "./cizmeden.js";\n')), /bütününü alan/);
  const mert = { adDegisir: true };
  assert.equal(neden(dugmesi('dugme("🗑 Boşalt", "/uret_temizle", "danger")'), mert), "");
  for (const [kod, ek] of [['dugme("🗑 Boşalt", "/uret_temizle", "danger")'], ['dugme("🗑 Boşalt", "/uret_sil", "danger")', mert], ['dugme("Yenile", "/uret_temizle")', mert], ["dugme(`${o.x}`, \"/uret_temizle\", \"danger\")", mert], [`${SIL}, dugme("Aç", "/uret_baslat")`, mert]])
    assert.match(neden(dugmesi(kod), ek), /silme düğmesi/, kod);
});

test("kaydın durum alanı yalnız okunur: hangi yoldan yazılırsa yazılsın geçmez, her türlü okuması geçer", () => {
  const ONCE = "  const dilim = g.slice(p * N, p * N + N);\n  const s = [`🎞";
  const gecer = (satir) => !sinirla(dosyalar, { "panel.js": degis(ONCE, `  ${satir}\n${ONCE}`) }, "istek").hata;
  const yazan = [
    "g[0] = { ...g[0], durum: 'yayinda' };",
    "Object.assign(g[0], { durum: 'yayinda' });",
    "g[0]['durum'] = 'yayinda';",
    "g[0].durum ||= 'yayinda';",
    "g[0].durum ??= 'yayinda';",
    "g[0].durum &&= 'yayinda';",
    "delete g[0].durum;",
    "[g[0].durum] = ['yayinda'];",
    "({ x: g[0].durum } = { x: 1 });",
    "g[0].durum += 'x';",
    "g[0].durum++;",
    "g[0].durum = 'yayinda';",
    "g[0]?.kanal === 1 || (g[0].durum = 'yayinda');",
    "++g[0].durum;",
    "--g.at(-1).durum;",
    "delete (g[0].durum);",
    "delete g[0]['durum'];",
    "delete g[g.length - 1].durum;",
    "const durum = 'yayinda';\n  g[0] = { ...g[0], durum };",
    "const durum = 'x';\n  Object.assign(g[0], { durum, a: 1 });",
    "g[0] = {\n    ...g[0],\n    durum: 'yayinda',\n  };",
    "g[0] = {\n    ...g[0],\n    'durum': 'yayinda',\n  };",
    "g[0].durum\n    = 'yayinda';",
    "g[0]. /* x */ durum /* y */ = 'yayinda';",
    "g[0].durum // x\n    = 'yayinda';",
    "const ad = 'durum';\n  g[0][ad] = 'yayinda';",
    "Object.defineProperty(g[0], 'durum', { value: 'yayinda' });",
    "g[0] = { ...g[0], ...Object.fromEntries([['durum', 'yayinda']]) };",
    "g[0] = { ...g[0], ...JSON.parse('{\"durum\":\"yayinda\"}') };",
    "g[0] = { ...g[0], get durum() { return 'yayinda'; } };",
    "g[0] = { ...g[0], ['durum']: 'yayinda' };",
    "for (g[0].durum of ['yayinda']) s.length;",
    "for (g[0].durum in { yayinda: 1 }) s.length;",
    "[a, [g[0].durum]] = [1, ['yayinda']];",
    "({ x: { y: g[0].durum = 'yayinda' } } = { x: {} });",
    "[g[0].durum = 'yayinda'] = [];",
    "[...g[0].durum] = ['x'];",
    "for ([g[0].durum] of [['yayinda']]) s.length;",
    "[(g[0].durum)] = ['yayinda'];",
    "[g[0].durum, g[1].baslik] = ['yayinda', 'x'];",
    "g.splice(0, 1, { ...g[0], durum: 'yayinda' });",
    "g.forEach((k) => { k.durum = 'yayinda'; });",
    "g.forEach((k) => (k.durum = 'yayinda'));",
    "g.map((k) => ({ ...k, durum: 'yayinda' }));",
    "const x = `${(g[0].durum = 'yayinda')}`;",
    "g[0].durum >>>= 1;",
    "g[0].durum **= 2;",
    "g[0].durum -= 1;",
    "g[0].durum--;",
    "Reflect.set(g[0], 'durum', 'yayinda');",
    "const a1 = '/*'; g[0].durum = 'yayinda'; const a2 = '*/';",
    "const u = 'https://x'.length; g[0].durum = 'yayinda';",
    "const r = /\"/; g[0].durum = 'yayinda'; const r2 = /\"/;",
    "const r = /\"/; [g[0].durum] = ['yayinda']; const r2 = /\"/;",
    "[g[0].durum, g[')'] ] = ['yayinda', 1];",
    "g[0].kanal = 'x';",
    "g[0] = { ...g[0], kanal: 'x' };",
    "const durum = g[0];\n  durum.durum = 'yayinda';",
    "let durum = 1;\n  durum = g[0];",
    "const { kanal } = o.a;",
    "const { durum: f } = o.a;",
    "g[0].durum(o);",
    "g[0].durum?.(o);",
    "o.a.durum(o);",
    "const f = o.a.durum;",
    "const f = o.a['durum'];",
    "const f = [1, 2].map((a, b) => o.a.durum);",
    "const f = [1, 2].map((a, b) => a.durum(o));",
    "g.sort((a, b) => (a.durum = 'x') - 1);",
    "const f = ((a) => a.durum)(o.a);",
    "const f = ((a, b) => a.durum)(o.a);",
  ];
  const okuyan = [
    "const h = g.filter((k) => k.durum === 'hata').length;",
    "const h = g.filter((k) => k?.durum && k.durum !== 'hata').length;",
    "const say = {};\n  for (const k of g) say[k.durum] = (say[k.durum] || 0) + 1;",
    "const x = g[0]?.durum ? g[0].durum : 'yok';",
    "const x = g[0]?.['durum'] ?? '';",
    "const l = [g[0]?.durum, g[1]?.durum];",
    "const l = { ad: g[0]?.durum, b: 1 };",
    "const m = new Map(g.map((k) => [k.durum, k]));",
    "const x = `Durum: ${e(g[0]?.durum || 'bilinmiyor')}`;",
    "const x = `${g[0]?.durum}`;",
    "const x = g[0]?.durum <= 'z' || g[0]?.durum >= 'a' || g[0]?.durum == null;",
    "const f = (k) => k.durum;\n  const y = g.map(f);",
    "const durum = await uretimOku(o);\n  const ek = durum?.id;",
    "const x = 'Şu an durum iyi, kanal açık.';",
    "const x = g.toSorted((a, b) => (a.durum === 'hata' ? 0 : 1) - (b.durum === 'hata' ? 0 : 1));",
    "const [ilk] = g.filter((k) => k.durum === 'yayinda');",
    "const n = g.reduce((t, k) => (k.durum === 'hata' ? t : t + 1), 0);",
    "let n = 0;\n  for (const k of g) if (k.durum === 'hata') n++;",
    "for (const x of g.map((k) => k.durum)) s.length;",
    "const s2 = g[0]?.durum\n    ? 'var' : 'yok';",
    "const kanal = g[0]?.baslik;\n  const y = kanal || '';",
    "const ad = { hata: 'Hatalı', yayinda: 'Yayında' }[g[0]?.durum] || '';",
    "const y = g.map((k) => ({ ad: k.baslik, hal: k.durum }));",
    "const x = [...g].sort((a, b) => (b.durum === 'hata') - (a.durum === 'hata') || b.ts - a.ts);",
  ];
  assert.deepEqual(yazan.filter(gecer), []);
  assert.deepEqual(okuyan.filter((x) => !gecer(x)), []);
});
