// Yapay zekâsız onarım: bilinen hata türleri yama yazdırılmadan kapanır; boş yer bırakan düzeltme yalnız yapay zekâ susunca girer; kapı bu yolda da aynıdır.
import assert from "node:assert/strict";
import { test } from "node:test";
import { aliskanlik, bosYer, hazirAdaylar, yanlisAdaylar } from "../tools/onarim/hazir_yama.mjs";
import { hataOnar, kopyada, oynat } from "../tools/onarim/is.mjs";
import { ozellikKusuru, sinirla } from "../tools/onarim/kapi.mjs";
import { bozukBot, HATALAR, YANLISLAR } from "../tools/onarim/olcum.mjs";
import { ornekKaset } from "../tools/onarim/ornek.mjs";
import { ozellikYaz } from "../tools/onarim/ozellik_yaz.mjs";
import { yanlisOnar } from "../tools/onarim/yanlis.mjs";
import { boz, DOSYA, o, saglam, yama } from "./onarici_ornegi.mjs";

/** Onarır; yapay zekâ sırayla verilen yanıtları yazar, bitince susar. */
async function onar({ dosyalar, kaset }, yanitlar = [], testler = async () => "") {
  const sorulan = [];
  const s = await hataOnar({ dosyalar, kaset, testler, sor: async (m) => (sorulan.push(m.map((x) => x.content).join("\n")), yanitlar.length ? { metin: yanitlar.shift(), model: "deneme" } : { hata: "hakkı bitti" }) });
  return { ...s, sorulan };
}
/** Kuyruk ekranına bozuk satır konmuş bot. */
async function bozukEkran(...satirlar) {
  const dosyalar = { ...saglam, [DOSYA]: boz(saglam[DOSYA], satirlar.join("\n")) }, kaset = ornekKaset({ dokun: "/kuyruk" });
  return { dosyalar, kaset: { ...kaset, hata: await kopyada(dosyalar, async (k) => (await oynat(k, kaset)).hatalar[0]) } };
}
const ekran = (dosyalar, kaset) => kopyada(dosyalar, async (k) => (await oynat(k, kaset)).mesajlar);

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

test("yanlış gösteren ekran: bilinen yanlışın düzeltmesini ikinci göz onaylarsa girer, onaylamazsa yapay zekâya kalır", async () => {
  for (const h of YANLISLAR) {
    const bot = await bozukBot(h, saglam), sorulan = [];
    const sor = (yargi) => async (m, x) => (sorulan.push(x?.yargic ? "yargı" : "yama"), x?.yargic ? { metin: yargi } : { hata: "hakkı bitti" });
    const s = await yanlisOnar({ ...bot, istek: h[5], sor: sor("EVET"), testler: async () => "" });
    assert.deepEqual([s.durum, s.model, sorulan], ["onarildi", "hazır düzeltme", ["yargı"]], `${h[0]}: ${s.not}`);
    assert.deepEqual(await ekran({ ...bot.dosyalar, ...s.yeni }, h[4]), await ekran(saglam, h[4]), h[0]);
  }
  const h = YANLISLAR[0], bot = await bozukBot(h, saglam);
  const s = await yanlisOnar({ ...bot, istek: h[5], sor: async (m, x) => (x?.yargic ? { metin: "HAYIR: değil" } : { hata: "hakkı bitti" }), testler: async () => "" });
  assert.equal(s.durum, "ertele");
});

test("alışkanlık bu kodda en çok kullanılan karşılıktır; aynı adlı kayıt önce gelir, başkasınınki yabancı sayılır", () => {
  const kod = { "a.js": 'x(k.baslik || k.konu); y(k.baslik || k.konu); z(v.baslik || "Başlıksız"); t(v.baslik || w.ad);' };
  assert.deepEqual(aliskanlik(kod, "baslik", "k"), [{ ek: "|| k.konu", yabanci: false }, { ek: '|| "Başlıksız"', yabanci: true }]);
});

test("bozuk satırı düzelten aday, başka yerde e() ile yazılan alanı burada da kaçırır; beklenmeyen kayıt izde olmasa da bulunur", () => {
  const kod = {
    "panel.js": 'import { e } from "./menu.js";\nexport async function liste(o) {\n  const kayit = oku2(o);\n  const s = [];\n  s.push(`Video adı ${v.baslik}`);\n  return s;\n}\nconst x = `${e(kisa(k.baslik || "Adsız", 60))}`;\n',
    "menu.js": "export async function oku2(o) {\n  return 1;\n}\n",
  };
  const l = hazirAdaylar({ dosyalar: kod, hata: { ad: "EkranKusuru", mesaj: "metinde undefined", yigin: "" }, bozuk: ["Video adı undefined"], kosan: { "panel.js": ["liste"] } }).map((x) => x.kod);
  assert.ok(l[0].includes("const kayit = await oku2(o);"));
  assert.ok(l.some((x) => x.includes('${e(v.baslik || "Adsız")}`')) && !l.some((x) => /\$\{\(?v\.baslik \|\|/.test(x)), l.join("\n---\n"));
});

test("boş kalan yer görülür: içi boş kalın yazı, yalnız simge kalan düğme ve satır", () => {
  const m = (metin, ...yazi) => [{ metin, tuslar: yazi.map((y) => ({ yazi: y })) }];
  assert.ok(bosYer(m("🎬 <b></b>")));
  assert.equal(bosYer(m("tamam", "▶️ ", "⬅️", "⬅ Geri")), 1);
  assert.equal(bosYer(m("📺 \nDevam")), 1);
  assert.equal(bosYer(m("🎬 <b>Kapı</b>\n\n1. Kapı • 10 sn", "🏠 Ana Ekran")), 0);
});

test("yanlış türü şikâyetin sözüne göre aranır: ilgisiz yer değişmez", () => {
  const kosan = { [DOSYA]: ["kuyrukEkrani"] };
  assert.deepEqual(yanlisAdaylar({ dosyalar: saglam, kosan, sikayet: "renkler soluk" }), []);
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
