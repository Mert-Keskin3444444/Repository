import test from "node:test";
import assert from "node:assert/strict";
import { saatliSoz, saatliYanit, yapmaSozu, yapmaYaniti } from "../video/telegram/yapma_sozu.js";

const SIMDI = Date.parse("2026-12-28T12:00:00+03:00"); // Pazartesi
const HAL = { "bugün ne yayınlanacak": "Bugün için saati yazılmış video yok. Otopilotun bugün 18:00 için kurulu, her saatte bir video üretilir. Kuyrukta saati yazılmamış 3 video var.", "yarın ne yayınlanacak": 'Yarın 1 video herkese açılacak: "Kedi" saat 12:00. Kuyrukta saati yazılmamış 3 video var.', "otopilot açık mı": "Evet, otopilot açık, saatleri 09:00, 18:00. Ayarı için: /otopilot", "müzik açık mı": "Evet, yeni videolarda müzik: Sakin. Değiştirmek için: /ayarlar", "pod açık mı": "Hayır, pod kapalı, kart parası yazmıyor." };
const de = async (soz, { gecmis = [], hal = HAL, ...ek } = {}) => yapmaYaniti(soz, gecmis, { durum: async (s) => hal[s] || "", mod: "auto", ...ek }, SIMDI);
const bot = (text) => [{ role: "model", ts: SIMDI - 60000, parts: [{ text }] }];

test("\"yapma\" denen iş yapılmaz, kendiliğinden olacak şey söylenir", async () => {
  for (const s of ["pod açma", "sakın podu açma", "bugün pod açma", "pod açılmasın bugün"]) assert.deepEqual(await de(s), { yanit: 'Tamam, ben açmıyorum.\nOtopilotun bugün 18:00 için kurulu, her saatte bir video üretilir.\nOnu da istemiyorsan "otopilotu kapat" yaz.' }, s);
  for (const s of ["bugün video üretme", "video yapma artık", "bugünlük yeter", "para harcama", "hiçbir şey yapma", "bi süre video üretme", "bir süreliğine video çekme"]) assert.match((await de(s)).yanit, /başlatmıyorum\.\nOtopilotun bugün 18:00/, s);
  assert.match((await de("yarın yayınlama")).yanit, /^Tamam, ben yayına göndermiyorum\.\nYarın 1 video herkese açılacak: "Kedi" saat 12:00\.\nKurulu saati kaldırmak için: \/takvim$/);
  assert.match((await de("cumaya kadar video atma")).yanit, /Otopilot açık, saatleri 09:00, 18:00\.\n.*"otopilotu cumaya kadar durdur" yaz\./);
  for (const s of ["bi süre atma dinlenelim", "yarın atma biraz ara verelim"]) assert.match((await de(s)).yanit, /^Tamam, ben yayına göndermiyorum\./, s);
  assert.match((await de("3 gün video yapma")).yanit, /"otopilotu 3 gün durdur" yaz\./);
  assert.match((await de("cuma video atma")).yanit, /"cuma günü video yapma" yaz\./);
  assert.match((await de("podu kapatma")).yanit, /kendiliğinden kapanır.*\nPod kapalı, kart parası yazmıyor\.$/);
  assert.match((await de("podu iş bitince kapat")).yanit, /^Zaten öyle/);
  assert.equal((await de("müziği kapatma")).yanit, "Tamam, dokunmuyorum.\nYeni videolarda müzik: Sakin.");
  for (const s of ["silme", "ikinciyi silme", "silme onu", "videoları silme sakın", "son videoyu silme", "başlığı değiştirme", "kuyruğa dokunma"]) assert.deepEqual(await de(s), { yanit: "Tamam, dokunmuyorum." }, s);
  for (const s of ["yorumlara cevap verme", "yorumlara yanıt yazma", "gelen yorumlara dokunma"]) assert.deepEqual(await de(s), { yanit: "Tamam, yazmıyorum. Yorum yanıtı zaten sen dokunmadan gitmez." }, s);
  for (const s of ["başlığa emoji koyma", "başlıklarda emoji istemiyorum"]) assert.match((await de(s)).yanit, /^Başlıklara emoji koymuyorum/);
  assert.equal(yapmaSozu("boşuna açılmasın").bas, "Tamam, ben açmıyorum."); // listeden seçen model "podu kapat" sanıyordu
  for (const x of ["onu beklemeye al", "son videoyu beklet"]) assert.equal(yapmaSozu(x).bas, "Tamam, ben yayına göndermiyorum.", x);
  assert.equal(yapmaSozu("emoji koyma"), null); // sohbetin dileği, dilek.js
  assert.deepEqual(await de("geri alma"), { yanit: "Tamam, olduğu gibi kalıyor." });
});

test("yayına göndermeyeceğini söyleyen bot, kendiliğinden açılacak videoyu saklamaz", async () => {
  for (const s of ["yayınlama", "sakın yayınlama", "hemen atma", "şu videoyu yükleme", "beğenmedim yayınlama"]) assert.match((await de(s)).yanit, /göndermiyorum\.\nYarın 1 video herkese açılacak: "Kedi" saat 12:00\.\n.*\/takvim\nYeni biten video kendiliğinden herkese açılıyor.*\/yayin_mod$/, s);
  assert.equal((await de("yayınlama", { hal: {}, mod: "manuel" })).yanit, "Tamam, ben yayına göndermiyorum.\nYeni biten video senin onayını bekler.");
  assert.match((await de("yayınlama", { gecmis: bot("🚀 Herkese açılacak (onay düğmesi gösterildi, henüz yapılmadı)") })).yanit, /Düğmeye dokunmadıysan/);
});

test("süren üretim varken \"yapma\" ve \"bekle\" onu durdurmuş sayılmaz", async () => {
  for (const s of ["video yapma", "pod açma", "dur bi dakka"]) assert.match((await de(s, { uretilen: { id: "k1" } })).yanit, /Üretilen video sürüyor, onu da durdurmamı istersen "durdur" yaz\./, s);
  for (const s of ["dur bi dakka", "bi sn", "bekle biraz", "bi dakka kanka", "dur bekle"]) assert.deepEqual(await de(s), { yanit: "Tamam, bekliyorum." }, s);
  assert.equal(await de("bir dakika", { gecmis: bot("Video ne kadar sürsün?") }), null);
});

test("\"boşver\" yalnız konuşulan bir iş yokken geçiştirilir", async () => {
  for (const s of ["neyse boşver", "boşver onu"]) { assert.deepEqual(await de(s), { yanit: "Tamam, geçtik." }, s); assert.equal(await de(s, { gecmis: bot('"Kedi" kuyruğa eklendi.') }), null, s); }
  assert.deepEqual(await de("boşver", { gecmis: bot("Hangisini düzelteyim?") }), { yanit: "Tamam, geçtik." });
});

test("denemeleri durdur: yalnız denemeler sürüyorsa kapatır, Mert'in otopilotuna dokunmaz", async () => {
  const acik = { "otopilot açık mı": "Senin otopilotun kapalı. Ekibin günlük denemeleri açık, saatleri 09:00, 15:00, 21:00. Ayarı için: /otopilot", "bugün ne yayınlanacak": "Ekibin deneme videoları bugün 15:00, 21:00 için kurulu, her saatte bir video üretilir." };
  assert.deepEqual(await de("denemeleri durdur", { hal: acik }), { isler: [{ is: "otopilot_kapat" }] });
  assert.match((await de("denemeleri durdur")).yanit, /^Deneme videosu zaten yapılmıyor\. Otopilot açık/);
  assert.match((await de("bugün video yapma", { hal: acik })).yanit, /"denemeleri durdur" yaz\.$/);
});

test("saate bağlanan açma kapama hemen yapılmaz, o saatte hatırlatılır", async () => {
  for (const [s, k] of [["podu 1 saat sonra kapat", "28.12 13:00 Podu kapat"], ["yarın sabah podu aç", "29.12 09:00 Podu aç"], ["vds yi yarın 9 da aç", "29.12 09:00 Podu aç"], ["podu saat 11 de kapat kanka", "28.12 23:00 Podu kapat"], ["otopilotu yarın aç", "29.12 09:00 Otopilotu aç"]]) {
    const r = saatliSoz(s, SIMDI);
    assert.equal(r?.komut, `/hatirlatici kur ${k}`, s);
    assert.equal(r.simdi, "", s);
    assert.match(r.yanit, /saate bağlayamıyorum, o saatte sana hatırlatacağım/);
  }
  for (const [s, gun] of [["otopilotu cumaya kadar durdur", "01.01"], ["otopilotu bir hafta kapat", "04.01"], ["otopilota 3 gün ara ver", "31.12"], ["otopilotu kapat 1 hafta", "04.01"]]) {
    const yazilan = [], r = await saatliYanit(s, { kur: async (k) => yazilan.push(k), emir: (x) => (x === "otopilotu kapat" ? [{ is: "otopilot_kapat" }] : []) }, SIMDI);
    assert.deepEqual(r?.isler, [{ is: "otopilot_kapat" }], s);
    assert.deepEqual(yazilan, [`/hatirlatici kur ${gun} 09:00 Otopilotu aç`], s);
  }
});

test("benzeyen ama başka şey söyleyen söze karışmaz", async () => {
  for (const s of ["yapma ya", "atma kanka", "bekleme yapma", "video yükleme nasıl", "onu silme bunu sil", "videoyu silme gizle", "ikinciyi sil ama birinci kalsın", "kapıyı açma", "ışığı kapatma", "robot podu kapatma dedi", "açma yiyen çocuk", "bi daha böyle video yapma", "bana yazma", "pod açma mı", "müziği değiştirme ama sesi değiştir",
    "boşver ya canım sıkkın", "1 dakika", "bir dakika olsun video", "gizli kalsın", "podu kapatmayı unutma", "kedi beklesene dedi", "gerek yok altyazıya"]) assert.equal(await de(s), null, s);
  for (const s of ["podu kapat", "otopilotu kapat", "her sabah podu aç", "otopilotu her gün 9 da çalıştır", "podu iş bitince kapat", "pod yarın açılacak mı", "gece podu kapatan robot", "otopilotu geceleri kapat", "yarın 9 da video yap"]) assert.equal(saatliSoz(s, SIMDI), null, s);
  assert.ok(yapmaSozu("silme") && !yapmaSozu("silme?"));
});
