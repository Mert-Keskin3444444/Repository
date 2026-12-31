// Yapay zekâsız onarım: bilinen hata türleri yama yazdırılmadan kapanır; boş yer bırakan düzeltme yalnız yapay zekâ susunca girer; kapı bu yolda da aynıdır.
import assert from "node:assert/strict";
import { test } from "node:test";
import { aliskanlik, bosYer, hataVeren, hazirAdaylar, tersAdaylar, yanlisAdaylar } from "../tools/onarim/hazir_yama.mjs";
import { hataOnar, kopyada, oynat } from "../tools/onarim/is.mjs";
import { ozellikKusuru, sinirla } from "../tools/onarim/kapi.mjs";
import { bozukBot, HATALAR, YANLISLAR } from "../tools/onarim/olcum.mjs";
import { ornekKaset, ornekKayit } from "../tools/onarim/ornek.mjs";
import { ozellikYaz } from "../tools/onarim/ozellik_yaz.mjs";
import { yanlisOnar } from "../tools/onarim/yanlis.mjs";
import { boz, DOSYA, ISLEV, o, saglam, yama } from "./onarici_ornegi.mjs";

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

test("listede aranan bulunamayınca çöken okuma onarılır: Node orada sütunu alanın adına değil önündeki noktaya koyar", async () => {
  const kuyruk = `(await ${o}.a.kuyrukOku(${o}.env))`;
  await Promise.all([`${kuyruk}.find((k) => k.id === "yok").baslik`, `${kuyruk}.filter((k) => k.id === "yok")[0].baslik || "yok"`].map(async (ifade) => {
    const bot = await bozukEkran(`  const ilk = ${ifade};`), s = await onar(bot);
    assert.deepEqual([s.durum, s.sorulan.length], ["onarildi", 0], `${ifade}: ${s.not}`);
    assert.deepEqual(await ekran({ ...bot.dosyalar, ...s.yeni }, bot.kaset), await ekran(saglam, bot.kaset), ifade);
  }));
});

test("dosyası kapalı, ekranı açık yerde de onarır: async yazmadan söz döndüren işlevde ve sağlam kayıtta [object gösteren ekranda unutulan await, izde görünmeyen işlevde kaçırılmamış başlık", async () => {
  const gecmis = ornekKayit().uretim_gecmis.map((k) => ({ ...k, baslik: '3 < 5 & <b>x</b> "y"' }));
  await Promise.all([
    ["kusur_soyle.js", "const gecmis = await gecmisOku(o), k = id", "const gecmis = gecmisOku(o), k = id", "/kusur"],
    ["kusur_soyle.js", "${e(kisa(k.baslik, 80))}`;\n  const gecerli", "${kisa(k.baslik, 80)}`;\n  const gecerli", "/kusur", { kv: { uretim_gecmis: gecmis } }],
    ["karne.js", "const kazanc = await kazancSatiri(o);", "const kazanc = kazancSatiri(o);", "/karne"],
  ].map(async ([dosya, bul, koy, dokun, ek]) => {
    assert.ok(saglam[dosya].includes(bul), bul);
    const dosyalar = { ...saglam, [dosya]: saglam[dosya].replace(bul, () => koy) }, kaset = { ...ornekKaset({ dokun }, ek), tara: true };
    const s = await onar({ dosyalar, kaset: { ...kaset, hata: await kopyada(dosyalar, async (k) => (await oynat(k, kaset)).hatalar[0]) } });
    assert.deepEqual([s.durum, s.sorulan.length, s.yeni?.[dosya] === saglam[dosya]], ["onarildi", 0, true], `${koy}: ${s.not}`);
  }));
});

/** Sağlam botun bir satırı bozulur; kaydı ve hatasıyla döner. */
async function kir(dosya, bul, koy, dokun, ek) {
  assert.equal(saglam[dosya].split(bul).length, 2, bul);
  const dosyalar = { ...saglam, [dosya]: saglam[dosya].replace(bul, () => koy) }, kaset = { ...ornekKaset({ dokun }, ek), tara: true };
  return { dosyalar, kaset: { ...kaset, hata: await kopyada(dosyalar, async (k) => (await oynat(k, kaset)).hatalar[0]) } };
}

const KUYRUK = ["cloudflare_worker.js", "!(biten || []).includes(String(x.id))", "!biten.includes(String(x.id))", "/kuyruk"]; // bütün ekranların kuyruğu okuduğu ortak işlev

test("zincirin içindeki yanlış ad ve String(undefined) da yapay zekâsız kapanır: Node zincirde sütunu sondaki çağrıya koyar", async () => {
  await Promise.all([
    ["rehber.js", "(liste) => liste.map(([var_", "(liste) => listeler.map(([var_", "/rehber"],
    ["panel.js", 'simdiki = String(simdiki || "");', "simdiki = String(simdiki);", "/duzenle kapak a1"],
  ].map(async (x) => {
    const bot = await kir(...x), s = await onar(bot);
    assert.deepEqual([s.durum, s.sorulan.length], ["onarildi", 0], `${x[2]}: ${s.not}`);
    assert.deepEqual(await ekran({ ...bot.dosyalar, ...s.yeni }, bot.kaset), await ekran(saglam, bot.kaset), x[2]);
  }));
});

test("ortak işlevin hatası onarılır: hatayı yutup 'okunamadı' gösteren ekranların düzelmesi bozulma sayılmaz", async () => {
  // /panel, /rapor ve /takvim kuyruk okunamayınca çökmez, eksik yazar: onarılınca onlar da değişir.
  const bot = await kir(...KUYRUK), s = await onar(bot);
  assert.deepEqual([s.durum, s.sorulan.length], ["onarildi", 0], s.not);
  for (const dokun of ["/kuyruk", "/panel", "/rapor"]) assert.deepEqual(await ekran({ ...bot.dosyalar, ...s.yeni }, ornekKaset({ dokun })), await ekran(saglam, ornekKaset({ dokun })), dokun);
});

test("ortak işlevin yanlış onarımı geçmez: sağlam ekranın sözünü değiştiren ve kuyruğu boş sayan yama geri döner", async () => {
  process.env.HAZIR_YAMA = "0";
  try {
    // Hata yalnız eksik kayıtta çıkıyor, ekran sağlam kayıtla düzgün açılıyor: hatayı kapatırken ekranın sayısını da değiştirmiş.
    const eksik = await bozukBot(HATALAR.find((x) => x[0] === "olcumsuz_kanal"), saglam), yeniden = `NEDEN: x\nDOSYA: panel.js\n<<<<<<< BUL\n  const s = k.statistics;\n=======\n  const s = { ...k.statistics, viewCount: 5, subscriberCount: 5 };\n>>>>>>> KOY\n`;
    assert.match((await onar(eksik, [yeniden])).denemeler[0].neden, /sağlam veriyle açılan \/\S+ ekranını değiştirdi/);
    // Kuyruğu boş saymak hatayı kapatır ama bekleyen işleri ekrandan düşürür.
    const bot = await kir(...KUYRUK), satir = bot.dosyalar[KUYRUK[0]].split("\n").find((x) => x.includes(KUYRUK[2]));
    const bos = await onar(bot, [`NEDEN: x\nDOSYA: ${KUYRUK[0]}\n<<<<<<< BUL\n${satir}\n=======\n  if (!biten) return [];\n${satir}\n>>>>>>> KOY\n`]);
    assert.match(bos.denemeler[0].neden, /uret_kuyruk kaydındaki satırlar ekrana gelmiyor/);
  } finally {
    delete process.env.HAZIR_YAMA;
  }
});

test("hatayı yutan ekranı bulmak için işlev yalnız yama tek işlevin içindeyse ve hata ondan geçtiyse susturulur", () => {
  const eski = { "a.js": "async function oku(o, x = {}) {\n  return x.y.z;\n}\nconst say = (l) => l.length;\nconst topla = async (l, { b } = {}) =>\n  l.map((x) => x.n);\n" }, yamali = (bul, koy) => ({ "a.js": eski["a.js"].replace(bul, koy) });
  const hata = (satir, ad = "TypeError") => ({ ad, mesaj: 'x "y"', yigin: `TypeError: x\n    at oku (file:///tmp/k/a.js:${satir}:12)` });
  const at = 'throw new TypeError("x \\"y\\"");';
  assert.ok(hataVeren(eski, yamali("x.y.z", "x.y?.z"), hata(2)).dosyalar["a.js"].startsWith(`async function oku(o, x = {}) { ${at}\n`));
  assert.ok(hataVeren(eski, yamali("l.length", "l?.length"), hata(4)).dosyalar["a.js"].includes(`const say = (l) => (() => { ${at} })() || l.length;`));
  assert.ok(hataVeren(eski, yamali("x.n", "x?.n"), hata(6)).dosyalar["a.js"].includes(`=>\n  (() => { ${at} })() || l.map(`));
  assert.deepEqual(hataVeren({ "a.js": 'const oku = (o) => o.kv("uret_kuyruk", []).x.y;\n' }, { "a.js": 'const oku = (o) => o.kv("uret_kuyruk", []).x?.y;\n' }, hata(1)).kayitlar, ["uret_kuyruk"]);
  assert.equal(hataVeren(eski, yamali("l.length", "l?.length"), hata(2)), null); // hata o işlevden geçmiyor
  assert.equal(hataVeren(eski, { "a.js": eski["a.js"].replace("x.y.z", "x.y?.z").replace("l.length", "0") }, hata(2)), null); // iki işlev değişmiş
  assert.equal(hataVeren(eski, yamali("x.y.z", "x.y?.z"), hata(2, "EkranKusuru")), null);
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

test("tek yeri ters yazılmış ekranda yapay zekâ kod yazmaz, denenen değişikliklerin sonucundan doğruyu seçer", async () => {
  const oku = `(await ${o}.a.kuyrukOku(${o}.env))`, satir = (yazi) => `  await ciz(${o}, [\`Sayım: ${yazi}\`], []);`;
  /** secim: seçenekleri görür, sırasını döner. */
  const dene = async (dogru, yanlis, istek, secim, yargi = () => "EVET") => {
    const dosyalar = { ...saglam, [DOSYA]: boz(saglam[DOSYA], satir(yanlis)) }, kaset = ornekKaset({ dokun: "/kuyruk" }), sorulan = [];
    const s = await yanlisOnar({ dosyalar, kaset, istek, testler: async () => "", sor: async (m, x) => {
      const secenek = m[1].content.split("TRIED CHANGES:\n")[1]?.split(/^\d+\)$/m).slice(1);
      sorulan.push(secenek ? "seçim" : x?.yargic ? "yargı" : "yama");
      return secenek ? { metin: String(secim(secenek)) } : x?.yargic ? { metin: yargi(m[1].content) } : { hata: "hakkı bitti" };
    } });
    return { ...s, sorulan, tamam: Boolean(s.yeni?.[DOSYA].includes(satir(dogru))) };
  };
  const dogruMu = (kod) => (x) => satir(kod).includes(x.split("→")[1].trim()), bul = (kod) => (l) => l.findIndex(dogruMu(kod)) + 1;
  for (const [dogru, yanlis, istek] of [
    [`\${${oku}.filter((x) => x.sure).length}`, `\${${oku}.filter((x) => !x.sure).length}`, "süresi olan işler görünmüyor"],
    [`\${${oku}.map((x) => x.baslik || x.konu)[0]}`, `\${${oku}.map((x) => x.baslik || x.konu).at(-1)}`, "sıradaki ilk iş yanlış, sonuncuyu yazıyor"],
  ]) {
    const s = await dene(dogru, yanlis, istek, bul(dogru));
    assert.deepEqual([s.durum, s.model, s.sorulan, s.tamam], ["onarildi", "seçerek düzeltme", ["seçim", "yargı"], true], `${istek}: ${s.not}`);
  }
  const [dogru, yanlis] = [`\${${oku}.length}`, `\${${oku}.length + 1}`];
  // Yanlış seçimi ikinci göz durdurur, kalanlardan bir kez daha seçilir; hiçbiri doğru değilse iş eskisi gibi yapay zekâya kalır.
  let kez = 0;
  const ikinci = await dene(dogru, yanlis, "sayı tutmuyor", (l) => (kez++ ? bul(dogru)(l) : l.findIndex((x) => !dogruMu(dogru)(x)) + 1), () => (kez > 1 ? "EVET" : "HAYIR: tutmuyor"));
  assert.deepEqual([ikinci.durum, ikinci.sorulan, ikinci.tamam], ["onarildi", ["seçim", "yargı", "seçim", "yargı"], true], ikinci.not);
  assert.deepEqual((await dene(dogru, yanlis, "sayı tutmuyor", () => 0)).sorulan, ["seçim", "yama"]);
});

test("yanlış türü şikâyetin sözüne göre aranır: ilgisiz yer değişmez", () => {
  const kosan = { [DOSYA]: ["kuyrukEkrani"] };
  assert.deepEqual(yanlisAdaylar({ dosyalar: saglam, kosan, sikayet: "renkler soluk" }), []);
});

test("ters yazılabilen her tür için doğrusu adaylar arasındadır, şikâyete uyan tür önce gelir", () => {
  for (const [dogru, yanlis] of [
    ["l.sort((a, b) => Number(b.x || 0) - Number(a.x || 0))", "l.sort((a, b) => Number(a.x || 0) - Number(b.x || 0))"], ["Math.max(...l)", "Math.min(...l)"], ["l.at(-1)", "l[0]"], ["l[0]", "l.at(-1)"],
    ["(bitis - bas)", "(bas - bitis)"], ["(biten / hepsi)", "(hepsi / biten)"], ["ms / 60000)", "ms / 1000)"], ["l.filter((x) => !x.gizli)", "l.filter((x) => x.gizli)"], ["l.filter((x) => x.acik)", "l.filter((x) => !x.acik)"],
    ["l.find((x) => x.id === id)", "l.find((x) => x.id !== id)"], ["l.filter((x) => x.ts > sinir)", "l.filter((x) => x.ts < sinir)"], ["`${l.length}`", "`${l.length + 1}`"], ["`${l.length + 1}`", "`${l.length}`"],
  ]) {
    const koy = (kod) => ({ ...saglam, [DOSYA]: boz(saglam[DOSYA], `  const deneme = [${kod}];`) });
    const l = tersAdaylar({ dosyalar: koy(yanlis), kosan: { [DOSYA]: [ISLEV] }, sikayet: "bu yanlış" });
    assert.ok(l.some((x) => x.kod === koy(dogru)[DOSYA]), `${yanlis} → ${dogru}`);
  }
  const dosyalar = { ...saglam, [DOSYA]: boz(saglam[DOSYA], "  const a = l.at(-1), b = sure / 1000;") };
  const ilk = (sikayet) => tersAdaylar({ dosyalar, kosan: { [DOSYA]: [ISLEV] }, sikayet }).findIndex((x) => x.kod.includes("b = sure / 60000"));
  assert.ok(ilk("dakika tutmuyor") < ilk("son video yanlış"));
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
