// Botla kendi sistemimizden konuşma ve botun kendi alıştırması. Kafes açar, bu yüzden adı onarici_ ile başlar: botun kendi test turu bunu koşmaz.
import assert from "node:assert/strict";
import { test } from "node:test";
import { dosyalariOku, kopyada } from "../tools/onarim/is.mjs";
import { alistirma, anladiMi, bilgiAlistirmasi, GOREVLER } from "../tools/onarim/alistirma.mjs";
import { BILGI, bilgiAdi, bilgiBul } from "../video/telegram/bilgi_defteri.js";
import { birMesaj, konusmaKusuru, konusmaOku, sohbetEt } from "../tools/onarim/sohbet.mjs";

test("kusuru iki çağrıyla kaydeden bot sözü anlamış sayılır, kaydetmeyen sayılmaz", () => {
  const cagri = (is) => ({ function: { name: is, arguments: "{}" } }), g = ["sorun_bildir", "", "kusur söylemek"], iki = [cagri("sorun_bildir"), cagri("ekran")];
  assert.equal(anladiMi({ cagrilar: iki, isler: ["✅ KAYDETTİM 🎬 Video"] }, g), true);
  assert.equal(anladiMi({ cagrilar: iki, isler: ["📼 GEÇMİŞ"] }, g), false);
  assert.equal(anladiMi({ cagrilar: [cagri("ekran")], isler: ["✅ KAYDETTİM"] }, ["ekran", "kuyruk", ""]), false);
});

test("sohbet ölçümü: soru kafesin dışında yanıtlanır, bot işi yapar; uzun ve teknik söz kusur sayılır", async () => {
  const dosyalar = dosyalariOku(new URL("../video/telegram", import.meta.url).pathname);
  const yanit = [{ metin: "", cagri: [{ id: "1", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler: [{ is: "ekran", deger: "kuyruk" }] }) } }] }];
  const [s] = await sohbetEt(dosyalar, ["listede bekleyenlere göz atasım geldi"], async (m, araclar) => anlamMi(m) ? HICBIRI : (assert.ok(m[0].content.length > 1000 && araclar.length), yanit.shift() || { hata: "bitti" }));
  assert.deepEqual([s.kusur, s.isler.length], ["", 1]);
  assert.match(s.yanit, /Başlık a1/);
  assert.equal(konusmaKusuru("Bakiyende 10 dolar var."), "");
  assert.match(konusmaKusuru("Bir. İki. Üç. Dört. Beş. Altı tane."), /uzun|yanıt/);
  assert.match(konusmaKusuru("Bunun için /kuyruk yaz."), /komut/);
});

test("botla kendi sistemimizden konuşulur: aynı sohbette önceki mesajları ve öğrendiğini hatırlar, düğmesine basılır", async () => {
  assert.deepEqual(konusmaOku("yaz: selam, nasılsın | kuyruğu aç"), ["selam, nasılsın", "kuyruğu aç"]);
  assert.equal(konusmaOku("kucuk,sohbet"), null);
  const dosyalar = dosyalariOku(new URL("../video/telegram", import.meta.url).pathname);
  const yanit = [{ metin: "Bunu yapamam, böyle bir özellik yok." }, { metin: "Bunu yapamam, böyle bir özellik yok." }, { metin: "Tamam." }]; // ikinci sözü kod tanır, modele sorulmaz
  const sorulan = [];
  const s = await sohbetEt(dosyalar, ["bekleyenlerin hepsini uçursana be kanka", "bekleyenlerin hepsini sil kanka", "Vazgeç", "bekleyenlerin hepsini uçursana"], async (m) => anlamMi(m) ? HICBIRI : (sorulan.push(m), yanit.shift() || { hata: "bitti" }));
  assert.match(s[1].yanit, /Dokunmadan yapmam/);
  assert.ok(s[1].tuslar.some((t) => t.yazi === "Vazgeç") && !s[2].kusur && s[2].isler.length === 0, JSON.stringify(s[2]).slice(0, 300));
  assert.match(sorulan[2].map((m) => m.content).join("\n"), /uçursana be kanka[^]*hepsini sil kanka/, "önceki mesajı hatırlar");
  assert.match(sorulan[2][1].content, /ÖĞRENDİKLERİN[^]*uçursana be kanka/, "öğrendiğini hatırlar");
});

// Tanımadığı sözün anlamını listeden seçtiren kısa çağrı (niyet.js); "0" hiçbiri demektir, söz sohbete gider.
const anlamMi = (m) => m[0].content.startsWith("Topics a Turkish owner"), HICBIRI = { metin: "0" };
const cagir = (ad, v) => ({ metin: "", cagri: [{ id: "1", type: "function", function: { name: ad, arguments: JSON.stringify(v) } }] });
test("kendi alıştırması: yanlış anladığı söz ancak dersle doğru anlaşılıyorsa öğrenilir, belirsiz söz sayılmaz", async () => {
  const dosyalar = dosyalariOku(new URL("../video/telegram", import.meta.url).pathname), gunluk = [];
  const dogru = (g) => cagir("yap", { islemler: [{ is: g[0], ...(g[1] && { deger: g[1] }) }] });
  const [g1, , g3] = [0, 1, 2].map((i) => GOREVLER[(i * 7) % GOREVLER.length]);
  const sozler = ["kanka kasayı bi gösterir misin ne kalmış", "şu garip şeyi göster bakayım hele", "gece susmasını istiyorum orayı aç bana"];
  const s = await alistirma({ dosyalar, sira: 0, yaz: (x) => gunluk.push(x), sor: async (m, x) => {
    if (anlamMi(m)) return HICBIRI;
    if (x.kendi) return { metin: sozler.map((y, i) => `${i + 1}. ${y}`).join("\n") };
    if (x.yargic) assert.match(m[0].content, /what the bot did: \{"is":"ekran","deger":"kuyruk"\}/);
    if (x.yargic) return { metin: m[0].content.includes(sozler[0]) ? "1" : "0" };
    assert.ok(x.olcum && x.alistirma && x.araclar.length);
    const soz = m.at(-1).content;
    if (soz === sozler[2]) return { metin: dogru(g3).cagri[0].function.arguments }; // işi çağırmak yerine yazdı: bot onu da yapar, yanlış sayılmaz
    return soz === sozler[0] && m[1].content.includes("ÖĞRENDİKLERİN") ? dogru(g1) : cagir("yap", { islemler: [{ is: "ekran", deger: "kuyruk" }] });
  } });
  assert.deepEqual([s.n, s.dogru, s.dersler], [2, 1, [{ soz: sozler[0], dogru: g1[2], isler: [{ is: "ekran", deger: "bakiye" }] }]], gunluk.join("\n"));
  assert.match(gunluk.join("\n"), /belirsiz bulundu/);
  assert.deepEqual(await alistirma({ dosyalar, sira: 0, sor: async () => ({ hata: "günlük hak doldu", dolu: true }) }), { n: 0, dogru: 0, dersler: [], yarim: true });
  const kodla = [], bildigi = await alistirma({ dosyalar, sira: 0, yaz: (x) => kodla.push(x), sor: async (m, x) => (assert.ok(x.kendi, "koddan anlaşılan söz yapay zekâya sorulmaz"), { metin: "1. bakiyeyi göster\n2. kuyruğu göster" }) });
  assert.deepEqual([bildigi.n, bildigi.dogru], [1, 1], kodla.join("\n"));
  assert.match(kodla.join("\n"), /✓ "bakiyeyi göster"[^]*\(yapay zekâsız\)[^]*– "kuyruğu göster" yapay zekâsız yanıtlandı: 📋 ÜRETİM KUYRUĞU/);
  const kesilen = await alistirma({ dosyalar, sira: 0, sor: async (m, x) => (x.kendi ? { metin: `1. ${sozler[0]}` } : { hata: "günlük hak doldu", dolu: true }) });
  assert.deepEqual(kesilen, { n: 0, dogru: 0, dersler: [], yarim: true });
});

test("bilgi alıştırması: bulamadığı soruluşu hakem onaylarsa öğrenir, başka konunun sorusunu öğrenmez", async () => {
  const [adlar, bilgi] = BILGI[0], [bildigi] = adlar.split(" | "), yeni = "sıfırdan bitene dek mutfakta neler dönüyo", alakasiz = "hafta sonu maç kaçta başlıyo acaba", gunluk = [];
  const sor = async (m, x) => x.kendi ? { metin: `1. ${bildigi}\n1. ${yeni}\n1. ${alakasiz}` } : (assert.ok(x.yargic || x.olcum), { metin: x.yargic && m[0].content.includes(yeni) ? "1" : "0" });
  const s = await bilgiAlistirmasi({ sira: 0, sor, yaz: (x) => gunluk.push(x) });
  assert.deepEqual(s, { n: 2, dogru: 1, bilgiler: [{ soz: yeni, bilgi: bilgiAdi(adlar) }] }, gunluk.join("\n"));
  assert.equal(bilgiBul(yeni, s.bilgiler)[0].karsilik, bilgi);
  assert.deepEqual(bilgiBul("son videoyu sil", s.bilgiler), []);
  assert.deepEqual(await bilgiAlistirmasi({ sira: 0, sor: async () => ({ hata: "günlük hak doldu" }) }), { n: 0, dogru: 0, bilgiler: [], yarim: true });
});

test("bilgi alıştırması canlıdaki yolu ölçer: benzerliğin bulamadığını konuyu seçen model bulursa doğru sayılır, hak bitince sorulmaz", async () => {
  const [adlar] = BILGI[0], yeniler = ["sıfırdan bitene dek mutfakta neler dönüyo nasıl", "perde arkasında ne dönüyo bu işin nasıl", "siz bunları ne şekilde ortaya çıkarıyosunuz"];
  const dene = async (secim) => {
    let secilen = 0, hakem = 0;
    const s = await bilgiAlistirmasi({ sira: 0, sor: async (m, x) => (x.kendi ? { metin: yeniler.map((y) => `1. ${y}`).join("\n") } : x.olcum ? (secilen++, assert.ok(x.alistirma && /Topics a Turkish/.test(m[0].content)), secim) : (hakem++, { metin: "1" })) });
    return [s.n, s.dogru, secilen, hakem, s.bilgiler.every((b) => b.bilgi === bilgiAdi(adlar))];
  };
  assert.deepEqual(await dene({ metin: "1" }), [3, 3, 3, 0, true]);
  assert.deepEqual(await dene({ metin: "0" }), [3, 0, 3, 3, true]);
  assert.deepEqual(await dene({ hata: "günlük hak doldu" }), [3, 0, 1, 3, true]);
});

test("sohbet sınavında senaryo yazılmış sayılır: iş kuyruğa girer, sonraki söz onu düzeltir, senaryo yazanın sorusu haktan yemez", async () => {
  const dosyalar = dosyalariOku(new URL("../video/telegram", import.meta.url).pathname), sorulan = [];
  const cagri = (v) => ({ metin: "", cagri: [{ id: "1", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler: [v] }) } }] });
  const s = await sohbetEt(dosyalar, ["komik bi kedi videosu yap", "yok köpek olsun, 20 saniye"], async (m) => {
    sorulan.push(m);
    const id = m[1].content.match(/düzeltmeleri bunun içindir: (\w+)/)?.[1];
    return id ? cagri({ is: "senaryo_degistir", id, metin: "köpek olsun", sure: 20 }) : cagri({ is: "video_ekle", konu: "Balık tutan kediler" });
  });
  assert.equal(sorulan.length, 2);
  assert.match(s[0].yanit, /Balık tutan kediler[^]*yazılmış sayıldı/);
  const son = JSON.parse(s[1].kv.uret_kuyruk).at(-1);
  assert.deepEqual([son.konu, son.sure, /köpek olsun/.test(son.istek)], ["Balık tutan kediler", 20, true], JSON.stringify(son));
});

test("günlük sorular yapay zekâya gitmez, yanına başka bilgi eklenmez; paranın yettiği video sayısı hesaptan söylenir", async () => {
  await kopyada(dosyalariOku(new URL("../video/telegram", import.meta.url).pathname), async (klasor) => {
    const yanit = async (soz) => (await birMesaj(klasor, soz, async () => assert.fail(`yapay zekâya gitti: ${soz}`), {})).yanit;
    assert.match(await yanit("bugün kaç video yüklendi"), /^Bugün 3 video bitti: [^$]*$/);
    assert.match(await yanit("kaç abonem var"), /^Kanalın 110 abonesi ve toplam 5\.000 izlenmesi var\./);
    assert.match(await yanit("onay bekleyen var mı"), /Video g1[^]*\[/);
    assert.match(await yanit("youtube bağlantısı koptu mu"), /YOUTUBE BAĞLI/, "durumunu söyler, yeniden bağlatmaz");
    assert.match(await yanit("instagram bağlı mı"), /SOSYAL MEDYA/);
    assert.match(await yanit("tiktok bağlantısı gitti mi"), /SOSYAL MEDYA/);
    assert.match(await yanit("tiktok'a gitti mi"), /^TikTok için son video: yüklenemedi, nedeni: video çok uzun/, "gönderilen videoyu sorar, bağlantıyı değil");
    let soru = "";
    await birMesaj(klasor, "yedek alıyor musun", async (m) => (soru = m.at(-1).content, { metin: "Haftada bir alırım." }), {}); // soru yedek aldırmaz
    assert.match(soru, /haftada bir tek dosya/);
    assert.match(await yanit("bugün kaç video yapabiliriz"), /50 video/, "paranın hesabını kod yapar");
  });
});
