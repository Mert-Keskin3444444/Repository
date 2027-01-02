// Yapay zekâsız onarım: bilinen hata türleri yama yazdırılmadan kapanır; boş yer bırakan düzeltme yalnız yapay zekâ susunca girer; kapı bu yolda da aynıdır.
import assert from "node:assert/strict";
import { test } from "node:test";
import { ozellikKusuru, sinirla } from "../tools/onarim/kapi.mjs";
import { bozukBot, HATALAR } from "../tools/onarim/olcum.mjs";
import { ozellikYaz } from "../tools/onarim/ozellik_yaz.mjs";
import { bozukEkran, DOSYA, ekran, o, onar, saglam, yama } from "./onarici_ornegi.mjs";

test("bilinen hata türleri yapay zekâya hiç sorulmadan kapanır, ekran eski hâline döner", async () => {
  // Yapay zekânın hiçbir ölçümde kapatamadığı ikisi ve üç ayrı tür
  for (const ad of ["gunsuz_olcum", "basliksiz_video", "unutulan_await", "yanlis_ad", "kacirilmamis_baslik"]) {
    const h = HATALAR.find((x) => x[0] === ad), bot = await bozukBot(h, saglam);
    assert.ok(bot.kaset.hata, ad);
    const s = await onar(bot);
    assert.deepEqual([s.durum, s.sorulan.length, s.model], ["onarildi", 0, "hazır düzeltme"], `${ad}: ${s.not}`);
    if (ad !== "basliksiz_video") assert.deepEqual(await ekran({ ...bot.dosyalar, ...s.yeni }, h[4]), await ekran(saglam, h[4]), ad); // onda ekran açılır ama uyarının sözü başkadır
  }
});

test("listede aranan bulunamayınca çöken okuma onarılır: Node orada sütunu alanın adına değil önündeki noktaya koyar", async () => {
  const kuyruk = `(await ${o}.a.kuyrukOku(${o}.env))`;
  await Promise.all([`${kuyruk}.find((k) => k.id === "yok").baslik`, `${kuyruk}.filter((k) => k.id === "yok")[0].baslik || "yok"`].map(async (ifade) => {
    const bot = await bozukEkran(`  const ilk = ${ifade};`), s = await onar(bot);
    assert.deepEqual([s.durum, s.sorulan.length], ["onarildi", 0], `${ifade}: ${s.not}`);
    assert.deepEqual(await ekran({ ...bot.dosyalar, ...s.yeni }, bot.kaset), await ekran(saglam, bot.kaset), ifade);
  }));
});

test("bir hatanın arkasından çıkan ikinci hata da aynı işte kapanır", async () => {
  const bot = await bozukEkran(`  const isler = (await ${o}.a.kuyrukOku(${o}.env)).map((k) => k.sesler.length);`, `  const kisiler = (await ${o}.a.kuyrukOku(${o}.env)).map((k) => k.kisi.ad);`);
  const s = await onar(bot);
  assert.deepEqual([s.durum, s.sorulan.length], ["onarildi", 0], s.not);
  assert.deepEqual(await ekran({ ...bot.dosyalar, ...s.yeni }, bot.kaset), await ekran(saglam, bot.kaset));
});

test("ekranda boş yer bırakan düzeltme önce yapay zekâya ipucu olur; o susarsa ya da yazamazsa kendisi girer", async () => {
  const satir = `  await ciz(${o}, [\`Not: \${(await ${o}.a.kuyrukOku(${o}.env))[0].notu.metin} •\`], []);`, bot = await bozukEkran(satir);
  const susan = await onar(bot);
  assert.deepEqual([susan.durum, susan.model, susan.sorulan.length], ["onarildi", "hazır düzeltme", 1], susan.not);
  assert.match(susan.sorulan[0], /A MECHANICAL FIX THAT STOPS THE ERROR[\s\S]*panel\.js\n- .*notu\.metin/);
  const yazan = await onar(bot, [yama(satir, satir.replace("await", `if ((await ${o}.a.kuyrukOku(${o}.env))[0].notu) await`))]);
  assert.deepEqual([yazan.durum, yazan.model], ["onarildi", "deneme"], yazan.not);
});

test("testleri bozan ya da korunan kodu değiştiren hazır düzeltme girmez", async () => {
  const bot = await bozukBot(HATALAR.find((h) => h[0] === "unutulan_await"), saglam);
  const s = await onar(bot, [], async () => "Testlerden geçmedi");
  assert.equal(s.durum, "ertele");
  assert.match(sinirla(saglam, { "keyler.js": `${saglam["keyler.js"]}\n// x` }).hata, /korunan dosya/);
  assert.match(sinirla(saglam, { "yok.js": "" }).hata, /korunan dosya/);
  assert.match(sinirla(saglam, { [DOSYA]: saglam[DOSYA] }).hata, /hiçbir şeyi değiştirmiyor/);
});

test("botun kendi yazdığı özellikte küçük unutkanlık elden düzelir, dosya yapay zekâya yeniden yazdırılmaz", async () => {
  const yanit = (govde, ek = "") => `NEDEN: Sırayı sayar.\nKOD:\n\`\`\`js\nexport default {\n  komut: "/sira_sayimi", ad: "🧮 Sıra Sayımı", aciklama: "Sıradakileri sayar",\n  async ekran(b) {\n${govde}\n  },\n${ek}};\n\`\`\`\nDENEME: {"dokun":"/sira_sayimi"}\nBEKLENEN: Sırada 3 video`;
  for (const [ne, metin] of Object.entries({
    "ada verirken await": yanit('    const l = b.kuyruk();\n    await b.goster([`Sırada ${l.length} video`]);'),
    "ifadenin içinde await": yanit('    await b.goster([`Sırada ${b.kuyruk().filter((x) => x.id).length} video`]);'),
    "aracın adı": yanit('    const l = await b.kuyruk();\n    await b.gosterim([`Sırada ${l.length} video`]);'),
    "yanlış yazılan ad": yanit('    const liste = await b.kuyruk();\n    await b.goster([`Sırada ${listee.length} video`]);'),
    "boş kayıt": yanit('    const k = await b.oku();\n    const l = await b.kuyruk();\n    await b.goster([`Sırada ${l.length} video`, k.notlar.join(" ")]);'),
    "boşta duran yanit": yanit('    const l = await b.kuyruk();\n    await b.goster([`Sırada ${l.length} video`]);', '  async yanit(b, metin) {\n    await b.goster([b.e(metin)]);\n  },\n'),
  })) {
    const yanitlar = [metin, "EVET"], sorulan = [];
    const s = await ozellikYaz({ dosyalar: saglam, istek: "sırada kaç video var söyle", sor: async (m, x) => (sorulan.push(x), { metin: yanitlar.shift() }), testler: async () => "" });
    assert.deepEqual([s.durum, s.denemeler.length, sorulan.length], ["onarildi", 0, 2], `${ne}: ${s.denemeler[0]?.neden || s.not}`);
    assert.ok(!ozellikKusuru(s.yeni["ozellik_sira_sayimi.js"]), ne);
  }
  // Ne yapacağı bilinmeyen hata yine yapay zekâya kalır.
  const yanitlar = [yanit("    throw new Error('olmaz');")];
  const s = await ozellikYaz({ dosyalar: saglam, istek: "sırada kaç video var söyle", sor: async () => (yanitlar.length ? { metin: yanitlar.shift() } : { hata: "hakkı bitti" }), testler: async () => "" });
  assert.deepEqual([s.durum, s.denemeler.length], ["ertele", 1]);
});
