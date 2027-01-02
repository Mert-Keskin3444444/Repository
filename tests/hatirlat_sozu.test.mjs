// "Yarın sabah 9 da bakiyeye bakmamı hatırlat", "gece 12 den sabah 8 e kadar bildirim atma", "250 nin yüzde 18i kaç": saati ve hesabı model değil kod okur.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { beforeEach, mock, test } from "node:test";
import { hatirlatma, hatirlatmaKomutu, hatirlatmaParcasi, sonrakiVakit } from "../video/telegram/hatirlat_sozu.js";
import { hesapCevabi } from "../video/telegram/hesap_sozu.js";
import { vakitOku } from "../video/telegram/ozellik.js";

const { default: worker, SenaryoYazari: Yazar } = await import("../video/telegram/cloudflare_worker.js");
const SIMDI = Date.parse("2027-01-01T09:40:00Z"), tr = (ts) => new Date(ts + 3 * 3600000).toISOString().slice(0, 16).replace("T", " "); // Cuma 12:40
beforeEach(() => {
  mock.timers.reset();
  mock.timers.enable({ apis: ["Date"], now: SIMDI });
});

function kur(yanitlar = []) {
  const store = new Map(), tg = [], ai = [];
  const env = { TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", GROQ_API_KEY: "G", CHAT_MEMORY: {
    get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
    put: async (k, v) => void store.set(k, String(v)), delete: async (k) => void store.delete(k), list: async () => ({ keys: [], list_complete: true }) } };
  globalThis.fetch = async (url, init = {}) => {
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    if (String(url).includes("api.telegram.org")) return tg.push(govde), Response.json({ ok: true, result: { message_id: 900 } });
    if (!String(url).includes("groq.com")) return Response.json({});
    ai.push(govde);
    const y = yanitlar.shift();
    return y ? Response.json({ choices: [{ message: y }] }) : Response.json({ error: { message: "rate limit" } });
  };
  const yaz = async (text, istem) => {
    const bitecek = [];
    tg.length = 0;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify({ message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, ...(istem && { reply_to_message: { text: istem } }) } }) }), env, { waitUntil: (p) => bitecek.push(p) });
    await Promise.all(bitecek);
    return tg.filter((m) => m?.text).map((m) => m.text).join("\n");
  };
  const tur = async (saat) => {
    mock.timers.setTime(Date.parse(saat));
    tg.length = 0;
    const kayit = new Map([["is", { update: { ozellik: true }, deneme: 0, ts: Date.now() }]]);
    await new Yazar({ storage: { get: async (k) => kayit.get(k), put: async (k, v) => void kayit.set(k, v), delete: async (k) => kayit.delete(k), setAlarm: async () => {} } }, env).alarm();
    return tg.filter((m) => m?.text).map((m) => m.text).join("\n");
  };
  return { store, tg, ai, yaz, tur, liste: () => JSON.parse(store.get("ozellik_hatirlatici") || "[]") };
}
const arac = (islemler) => ({ content: "", tool_calls: [{ id: "1", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler }) } }] });

test("hatırlatma sözü: gün, vakit, saat ve süre okunur, söz yapılacak işe çevrilir", () => {
  for (const [soz, vakit, ne, her] of [
    ["yarın sabah 9 da bakiyeye bakmamı hatırlat", "2027-01-02 09:00", "Bakiyeye bak"],
    ["akşam 8'de videoya bakmamı hatırlat", "2027-01-01 20:00", "Videoya bak"],
    ["akşam sekizde annemi aramamı hatırlat", "2027-01-01 20:00", "Annemi ara"],
    ["2 saat sonra yemeğe bak diye hatırlat", "2027-01-01 14:40", "Yemeğe bak"],
    ["yarım saat sonra su içmemi hatırlatsana", "2027-01-01 13:10", "Su iç"],
    ["bir buçuk saat sonra bankayı aramamı hatırlatır mısın", "2027-01-01 14:10", "Bankayı ara"],
    ["30 dk sonra hatırlat fırını kapat", "2027-01-01 13:10", "Fırını kapat"],
    ["10 dakikaya çayı hatırlat", "2027-01-01 12:50", "Çayı unutma"],
    ["15 ocakta saat 10 da toplantım olduğunu hatırlat", "2027-01-15 10:00", "Toplantım var"],
    ["ocağın 5inde vergiyi hatırlat", "2027-01-05 09:00", "Vergiyi unutma"],
    ["ayın 20 sinde kirayı hatırlat", "2027-01-20 09:00", "Kirayı unutma"],
    ["haftaya pazartesi 9 da faturayı ödememi hatırlat", "2027-01-04 09:00", "Faturayı öde"],
    ["pazar günü babamı ara hatırlat", "2027-01-03 09:00", "Babamı ara"],
    ["yarın saat 15:30 da 2 videoyu yayınlamamı hatırlat", "2027-01-02 15:30", "2 videoyu yayınla"],
    ["yarın akşam maç var unutturma", "2027-01-02 20:00", "Maç var"],
    ["yarın sabah 7 ye kadar ütüyü yapmamı hatırlat", "2027-01-02 07:00", "Ütüyü yap"],
    ["gece yarısı yedek almamı hatırlat", "2027-01-02 00:00", "Yedek al"],
    ["yarın 10 da Ahmet'i aramamı hatırlat", "2027-01-02 10:00", "Ahmet'i ara"],
    ["YARIN 9 DA KİRAYI YATIRMAMI HATIRLAT", "2027-01-02 09:00", "Kirayı yatır"],
    ["her sabah 9 da su içmemi hatırlat", "2027-01-02 09:00", "Su iç", 1],
    ["her pazartesi 10 da çöpü çıkarmamı hatırlat", "2027-01-04 10:00", "Çöpü çıkar", 7],
    ["her gün su içmemi hatırlat", "2027-01-02 09:00", "Su iç", 1],
    ["2 günde bir çiçeği sulamamı hatırlat", "2027-01-02 09:00", "Çiçeği sula", 2],
    ["her ayın 5 inde kirayı hatırlat", "2027-01-05 09:00", "Kirayı unutma", "ay"],
    ["iki gün sonra saat 5 te ara diye hatırlat", "2027-01-03 17:00", "Ara"],
    ["3 gün sonra yedek almayı hatırlat", "2027-01-04 09:00", "Yedek al"],
    ["saat 8 de maç var hatırlat", "2027-01-01 20:00", "Maç var"],
    ["saat 3 te çayı hatırlat", "2027-01-01 15:00", "Çayı unutma"],
    ["saat 12 de yemeği hatırlat", "2027-01-02 12:00", "Yemeği unutma"],
    ["08:00 de kalkmamı hatırlat", "2027-01-02 08:00", "Kalk"],
  ]) {
    const h = hatirlatma(soz, SIMDI);
    assert.deepEqual([h && tr(h.ts), h?.metin, h?.her], [vakit, ne, her], soz);
  }
  for (const soz of ["hatırlatmalarımı göster", "neyi hatırlatacaksın", "hatırlatmayı sil"]) assert.deepEqual(hatirlatma(soz, SIMDI), { ekran: true }, soz);
  for (const soz of ["5 dakikada bir su içmemi hatırlat", "2 saatte bir su içmemi hatırlat", "günde 10 kez su içmemi hatırlat", "her saat su içmemi hatırlat"]) assert.equal(hatirlatmaKomutu(soz, "", SIMDI), "/hatirlatici sik", soz);
});

test("bir sözde birkaç saat ya da birkaç gün: hepsi ayrı kurulur, öteki iş ve akşam yemeği saat sanılmaz", () => {
  for (const [soz, komut] of [
    ["her gün sabah akşam ilaç hatırlat", "01.01 20:00, 02.01 09:00 her gün İlaç"], ["her gün 9da ve 20de ilaç hatırlat", "01.01 20:00, 02.01 09:00 her gün İlaç"], // bitişik yazılan saat botu çökertiyordu
    ["her gün sabah öğlen akşam ilacımı içmemi hatırlat", "01.01 20:00, 02.01 09:00, 02.01 12:00 her gün İlacımı iç"],
    ["günde 3 kez ilacımı hatırlat", "01.01 14:00, 01.01 20:00, 02.01 09:00 her gün İlacımı unutma"],
    ["günde 2 litre su içmemi hatırlat", "02.01 09:00 her gün 2 litre su iç"],
    ["her gün 9, 15 ve 21 de ilacımı hatırlat", "01.01 15:00, 01.01 21:00, 02.01 09:00 her gün İlacımı unutma"],
    ["HER GÜN 9 DA VE 21 DE SU İÇMEMİ HATIRLAT", "01.01 21:00, 02.01 09:00 her gün Su iç"],
    ["her akşam 8 ve 10 da kapıyı kontrol etmemi hatırlat", "01.01 20:00, 01.01 22:00 her gün Kapıyı kontrol et"],
    ["yarın 10:00 ve 15:00 te ara diye hatırlat", "02.01 10:00, 02.01 15:00 Ara"],
    ["her pazartesi ve cuma 9 da çöpü hatırlat", "04.01 09:00, 08.01 09:00 her hafta Çöpü unutma"],
    ["haftada 3 kez spor yapmamı hatırlat", "04.01 09:00, 06.01 09:00, 08.01 09:00 her hafta Spor yap"],
    ["hafta içi sabah 7 de kalkmamı hatırlat", "04.01 07:00, 05.01 07:00, 06.01 07:00, 07.01 07:00, 08.01 07:00 her hafta Kalk"],
    ["her hafta sonu evi temizlememi hatırlat", "02.01 09:00, 03.01 09:00 her hafta Evi temizle"],
    ["hafta sonu evi temizlememi hatırlat", "02.01 09:00 Evi temizle"],
    ["yarın sabah akşam yemeğine et çıkarmamı hatırlat", "02.01 09:00 Akşam yemeğine et çıkar"],
    ["yarın 2 ve 3 numaralı videoyu yayınlamamı hatırlat", "02.01 09:00 2 ve 3 numaralı videoyu yayınla"],
  ]) {
    assert.equal(hatirlatmaKomutu(soz, "", SIMDI), `/hatirlatici kur ${komut}`, soz);
    const v = vakitOku(komut, SIMDI), yazi = (ts) => `${tr(ts).slice(8, 10)}.${tr(ts).slice(5, 7)} ${tr(ts).slice(11)}`;
    assert.equal([v.ts, ...(v.diger || [])].map(yazi).join(", "), komut.match(/^\d\d\.\d\d \d\d:\d\d(?:, \d\d\.\d\d \d\d:\d\d)*/)[0], soz);
  }
  assert.equal(hatirlatmaKomutu("yarın 9 da ve 21 de ilaç hatırlat, birinciyi sil", "", SIMDI), "");
});

test("hikâye cümlesi, geçmişi soran söz ve asıl üretim hatırlatması tek seferlik hatırlatma sanılmaz", () => {
  for (const soz of ["bu şarkı bana çocukluğumu hatırlatıyor", "kadın kocasına ilacını hatırlatan robot", "dedesinin saatini hatırlatan eski bir kutu bulur", "dün ne konuştuk hatırlat", "son videoda ne demiştim hatırlatsana", "geçen seferki konuyu hatırlat bana",
    "her gün 9 da üretimi başlatmayı hatırlat", "her gün 9 da video yapmamı hatırlat", "üretim hatırlatmasını kapat", "özel gün hatırlatma aç", "hatırlatıcı ekle bota", "bot bana hatırlatma yapabiliyor mu", "hatırlat", "1 saat sonra", "yarın 9 da video yap"])
    assert.equal(hatirlatma(soz, SIMDI), null, soz);
  // İki işli sözde öteki iş kaybolmaz: söz asistana gider.
  for (const soz of ["yarın 9 da bakiyeye bakmamı hatırlat bi de birinci videoyu sil", "birinciyi yatay yap, yarın sabah 8 de onu yüklememi hatırlat", "birinciyi sil yarın 9 da yüklememi hatırlat"]) assert.equal(hatirlatmaKomutu(soz, "", SIMDI), "", soz);
  assert.equal(hatirlatmaKomutu(hatirlatmaParcasi("birinciyi sil yarın 9 da yüklememi hatırlat"), "", SIMDI), "/hatirlatici kur 02.01 09:00 Yükle");
  assert.equal(hatirlatmaKomutu("fırını kapat 30 dk sonra hatırlat", "", SIMDI), "/hatirlatici kur 01.01 13:10 Fırını kapat");
});

test("özelliğin okuduğu vakit: eski yazılış bozulmaz, günlük söz de anlaşılır", () => {
  for (const [soz, vakit, ne, her] of [["18:30 videoya bak", "2027-01-01 18:30", "videoya bak"], ["yarın 9'da ara", "2027-01-02 09:00", "ara"], ["02.01 09:00 Kirayı yatır", "2027-01-02 09:00", "Kirayı yatır"], ["30.12 09:00 yükle", "2027-12-30 09:00", "yükle"], ["2 saat sonra ekmek al", "2027-01-01 14:40", "ekmek al"], ["her sabah 9 da su iç", "2027-01-02 09:00", "su iç", 1], ["05.01 09:00 her ay Kirayı unutma", "2027-01-05 09:00", "Kirayı unutma", "ay"]]) {
    const v = vakitOku(soz, SIMDI);
    assert.deepEqual([v && tr(v.ts), v?.metin, v?.her], [vakit, ne, her], soz);
  }
  for (const soz of ["merhaba", "3 video yap", "25:00 x"]) assert.equal(vakitOku(soz, SIMDI), null, soz);
});

test("yazılan söz hatırlatmayı kurar, vakti gelince bir kez haber verir; üretim hatırlatmasına dokunmaz", async () => {
  const b = kur();
  assert.match(await b.yaz("yarın sabah 9 da bakiyeye bakmamı hatırlat"), /02\.01 09:00 için yazdım: Bakiyeye bak/);
  assert.equal(b.ai.length, 0, "saat modele sorulmaz");
  assert.deepEqual(b.liste().map((x) => [tr(x.ts), x.metin]), [["2027-01-02 09:00", "Bakiyeye bak"]]);
  assert.equal([...b.store.keys()].some((k) => /hatirlatma/.test(k)), false);
  assert.match(await b.yaz("hatırlatmalarım neler"), /<b>1\.<\/b> 02\.01 09:00 • Bakiyeye bak/);
  assert.equal(await b.tur("2027-01-02T05:45:03Z"), "");
  assert.match(await b.tur("2027-01-02T06:00:03Z"), /🔔 Bakiyeye bak/);
  assert.equal(await b.tur("2027-01-02T06:15:03Z"), "");
  // Saatini Mert'in seçtiği hatırlatma sessiz saatte de öter.
  await b.yaz("gece 3 te kapıyı kontrol etmemi hatırlat");
  b.store.set("sessiz", JSON.stringify({ bas: 0, bit: 480 }));
  assert.match(await b.tur("2027-01-03T00:00:03Z"), /🔔 Kapıyı kontrol et/);
  assert.equal(b.tg.at(-1).disable_notification, undefined);
  await b.yaz("45 çarpı 12");
  assert.equal(b.tg.at(-1).disable_notification, true);
});

test("vakit yazılmamışsa sorulur ve yalnız saat yazmak yeter; neyi yazılmamışsa bir önceki söz hatırlatılır", async () => {
  const b = kur();
  const soru = await b.yaz("annemi aramamı hatırlat");
  assert.match(soru, /Ne zaman hatırlatayım: Annemi ara\?/);
  assert.equal(b.tg.at(-1).reply_markup.force_reply, true);
  assert.match(await b.yaz("akşam 8", soru), /01\.01 20:00 için yazdım: Annemi ara/);
  b.store.set("asistan_42", "[]");
  await b.yaz("45 çarpı 12");
  assert.match(await b.yaz("10 dakika sonra hatırlat"), /01\.01 12:50 için yazdım: 45 çarpı 12\n\n<i>En çok 15 dakika/);
  assert.match(await b.yaz("yarın sabah 7 ye alarm kur"), /02\.01 07:00 için yazdım: Alarm/);
});

test("her sabah hatırlatılan her sabah gelir; bot bir gün çalışmadıysa kaçan gün üst üste gelmez; mesaj hakkı dolarsa kaybolmaz", async () => {
  const b = kur();
  assert.match(await b.yaz("her sabah 9 da su içmemi hatırlat"), /Her gün, ilki 02\.01 09:00 için yazdım: Su iç/);
  assert.match(await b.tur("2027-01-02T06:00:03Z"), /🔔 Su iç/);
  assert.equal(tr(b.liste()[0].ts), "2027-01-03 09:00");
  assert.match(await b.tur("2027-01-05T08:00:03Z"), /🔔 Su iç/);
  assert.equal(tr(b.liste()[0].ts), "2027-01-06 09:00");
  await b.yaz("10 dakika sonra ekmek almamı hatırlat");
  const durum = JSON.parse(b.store.get("ozellik_durum"));
  durum.hatirlatici.n = { ...durum.hatirlatici.n, mesaj: 99 };
  b.store.set("ozellik_durum", JSON.stringify(durum));
  assert.equal(await b.tur("2027-01-05T08:15:03Z"), "");
  assert.match(await b.tur("2027-01-05T21:15:03Z"), /🔔 Ekmek al/); // gece yarısından sonra hak yenilenir
  // Ayın 31'i olmayan ayda son gün, sonraki ayda yine 31.
  const an = (x) => Date.parse(`${x}:00+03:00`), ocak = an("2027-01-31T09:00"), subat = sonrakiVakit(ocak, "ay", ocak, 31);
  assert.deepEqual([tr(subat), tr(sonrakiVakit(subat, "ay", subat, 31)), tr(sonrakiVakit(ocak, 2, an("2027-02-03T10:00")))], ["2027-02-28 09:00", "2027-03-31 09:00", "2027-02-04 09:00"]);
});

test("yinelenmesi yazılıp saati sorulan sözde yinelenme korunur; kapalı Hatırlatıcı istenince açılır; çok sık olanın yolu söylenir", async () => {
  const b = kur();
  assert.match(await b.yaz("her ayın 5 inde kirayı hatırlat"), /Her ay, ilki 05\.01 09:00 için yazdım: Kirayı unutma/);
  assert.match(await b.tur("2027-01-05T06:00:03Z"), /🔔 Kirayı unutma/);
  assert.deepEqual(b.liste().map((x) => [tr(x.ts), x.her]), [["2027-02-05 09:00", "ay"]]);
  assert.match(await b.yaz("hatırlatmalarımı göster"), /05\.02 09:00, her ay • Kirayı unutma/);
  assert.match(await b.yaz("2 saatte bir su içmemi hatırlat"), /günde en çok beş kez/);
  assert.match(await b.yaz("her gün sabah akşam vitamin almamı hatırlat"), /Her gün, ilkleri 05\.01 20:00, 06\.01 09:00 için yazdım: Vitamin al/);
  assert.match(await b.tur("2027-01-05T17:00:03Z"), /🔔 Vitamin al/);
  assert.deepEqual(b.liste().filter((x) => x.metin === "Vitamin al").map((x) => tr(x.ts)), ["2027-01-06 09:00", "2027-01-06 20:00"]);
  const durum = JSON.parse(b.store.get("ozellik_durum"));
  durum.hatirlatici.kapali = true;
  b.store.set("ozellik_durum", JSON.stringify(durum));
  assert.match(await b.yaz("yarın sabah 9 da su içmemi hatırlat"), /kapalıydı, açtım[^]*06\.01 09:00 için yazdım: Su iç/);
  assert.equal(JSON.parse(b.store.get("ozellik_durum")).hatirlatici.kapali, false);
});

test("model saati yanlış yazsa da Mert'in sözündeki saat geçer: tek seferlik hatırlatma ve sessiz saatler", async () => {
  const b = kur([arac([{ is: "ayar", id: "hatirlatma", deger: "9" }]), { content: "Tamam." }]);
  await b.yaz("bakiyeyi söyle bi de yarın sabah 9 da kirayı yatırmamı hatırlat");
  assert.deepEqual(b.liste().map((x) => [tr(x.ts), x.metin]), [["2027-01-02 09:00", "Kirayı yatır"]]);
  const s = kur([arac([{ is: "ayar", id: "sessiz_saatler", deger: "23:00-08:00" }])]);
  assert.match(await s.yaz("gece 12 den sabah 8 e kadar bildirim atma"), /00:00-08:00/);
});

test("kötü başlık söylenince ne olsun diye sorulmaz, o videoya üç öneri yazılır", async () => {
  const b = kur();
  b.store.set("uretim_gecmis", JSON.stringify([{ id: "x1", videoId: "vid12345678", baslik: "Kedi", durum: "yayinda", ts: SIMDI - 20 * 3600000 }]));
  const yanit = await b.yaz("dün attığın videonun başlığı kötüydü değiştirsene");
  assert.match(yanit, /yeni başlıklar yazıyorum/);
  assert.equal(b.ai.length, 0, "ne istediği modele sorulmaz");
});

test("kare, küp, karekök ve yarı", () => {
  for (const [s, y] of [["3 ün karesi kaç", "9 eder."], ["4'ün küpü kaç eder", "64 eder."], ["81 in karekökü kaç", "9 eder."], ["250 nin yarısı kaç", "125 eder."], ["3 ün karesi", ""], ["videonun 3. karesi kaç saniyede", ""]]) assert.equal(hesapCevabi(s), y, s);
});

test("yüzde ve dört işlem kodla hesaplanır; içinde başka söz olan cümle hesap sorusu sayılmaz", async () => {
  for (const [soz, yanit] of [["250 nin yüzde 18i kaç", "45 eder."], ["1500'ün %20'si ne kadar", "300 eder."], ["5 milyonun yüzde 2 si", "100.000 eder."], ["1000 liraya yüzde 20 indirim", "800 lira eder. İndirim 200 lira."], ["1000 liraya yüzde 20 zam gelirse ne olur", "1.200 lira eder. Artış 200 lira."], ["80 200 ün yüzde kaçı", "Yüzde 40 eder."], ["200 ün yüzde kaçı 80", "Yüzde 40 eder."],
    ["45 çarpı 12", "540 eder."], ["100 bölü 3 kaç", "33,33 eder."], ["12*45+3 kaç", "543 eder."], ["(3+4)*2=", "14 eder."], ["2,5 çarpı 4", "10 eder."], ["3 bin 500 artı 20", "3.520 eder."], ["1000 eksi 250 kaç kalır kanka", "750 eder."], ["7x8 kaç", "56 eder."]]) assert.equal(hesapCevabi(soz), yanit, soz);
  for (const soz of ["2 video yap", "1920x1080", "12/5", "9-10 arası yap", "saat 9 da 2 video", "5 çarpı işareti çiz", "100 dolar kaç lira", "3 kaç", "bir adam 3 elma alır", "15-20 saniye olsun", "2 kere izledim", "yüzde 20", "yüzde kaç bitti", "video yüzde kaçta", "video yüzde 60 ta mı", "3+1 ev kaç para", "10 bölü 0", "(3+4 kaç", "1e999 çarpı 2"]) assert.equal(hesapCevabi(soz), "", soz);
  const b = kur();
  assert.equal(await b.yaz("250 nin yüzde 18i kaç"), "45 eder.");
  assert.equal(await b.yaz("2 saat kaç dakika"), "120 dakika eder.");
  assert.match(await b.yaz("yılbaşına kaç gün var"), /^Yılbaşı 31 Aralık \d{4} /);
  assert.match(await b.yaz("japonyada saat kaç"), /^Japonya: saat \d\d:\d\d/);
  assert.equal(b.ai.length, 0);
});

test("'beni uyandır' alarmdır; saati söylenmeyen gün vakti sabah sayılır, hikâye alarm olmaz", () => {
  const simdi = Date.UTC(2027, 0, 2, 18, 0), saat = (x) => { const h = hatirlatma(x, simdi); return h && new Date(h.ts + 3 * 3600000).toISOString().slice(0, 16); };
  assert.equal(saat("beni yarın 7 de uyandırır mısın"), "2027-01-03T07:00");
  assert.equal(saat("yarın sabah 8 de beni uyandır"), "2027-01-03T08:00");
  assert.equal(saat("beni 1 saat sonra uyandır"), "2027-01-02T22:00");
  assert.equal(hatirlatma("adam köpeği uyandırıyor", simdi), null);
  assert.equal(hatirlatma("beni uyandırma", simdi), null);
});
