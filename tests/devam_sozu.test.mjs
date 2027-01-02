// Önceki söze bağlı kısa sözler: önünde uyan bir şey varsa tam soruya ya da geri almaya çevrilir, yoksa boş döner.
import assert from "node:assert/strict";
import { test } from "node:test";
import { ayarSozu } from "../video/telegram/ayar_sozu.js";
import { devamSorusu, geriAlinacak, geriIsleri, yarimEmir } from "../video/telegram/devam_sozu.js";

const SIMDI = Date.parse("2027-01-06T10:00:00Z");
/** ["Mert'in sözü", "botun yanıtı"] çiftleri, sonuncusu en yeni. */
const sohbet = (...ciftler) => ciftler.flatMap(([m, b], i) => { const ts = SIMDI - (ciftler.length - i) * 60000; return [{ role: "user", ts, parts: [{ text: m }] }, { role: "model", yanit: ts, parts: [{ text: b }] }]; });

test("yalnız dönem söylenince az önceki soru o dönem için sorulur", () => {
  const bugun = ["bugün kaç video çıktı", "Bugün 2 video bitti."];
  assert.equal(devamSorusu("dün", sohbet(bugun), SIMDI), "dun kac video cikti");
  assert.equal(devamSorusu("peki geçen hafta?", sohbet(bugun, ["dün", "Dün 1 video bitti."]), SIMDI), "gecen hafta kac video cikti");
  assert.equal(devamSorusu("ya bu ay", sohbet(["dün ne kadar harcadık", "Dün $1."]), SIMDI), "bu ay ne kadar harcadik");
  for (const [soz, g] of [["dün", []], ["dün", sohbet(["bi fıkra anlat", "Temel bir gün..."])], ["dün", sohbet(["otopilot açık mı", "Açık."])], ["dün çok yoruldum", sohbet(bugun)], ["bugün hava nasıl", sohbet(bugun)], ["bu hafta yedi video yap", sohbet(bugun)]])
    assert.equal(devamSorusu(soz, g, SIMDI), "", soz);
  assert.equal(devamSorusu("dün", sohbet(bugun), SIMDI + 3600000), "", "bir saat sonra söylenen söz eski soruyu sürdürmez");
});

test("bakiyenin ve kuyruğun ardından sorulan kısa soru onları sorar", () => {
  const bakiye = sohbet(["ne kadar param var", "Bakiye $10.00. Günde yaklaşık $2 gidiyor."]), kuyruk = sohbet(["kuyrukta ne var", "Kuyrukta 3 video var, ilk sıradaki \"Ada\"."]), baska = sohbet(["son video kaç izlendi", "\"Ada\" 120 kez izlendi."]);
  for (const soz of ["yeter mi", "yetiyo mu", "ne kadar gider", "kaç gün gider"]) assert.equal(devamSorusu(soz, bakiye, SIMDI), "bakiye ne zaman biter", soz);
  for (const soz of ["kaç para tutar", "ne zaman biter", "toplam ne kadar sürer", "hepsi kaç dolar"]) assert.equal(devamSorusu(soz, kuyruk, SIMDI), "bi video kaç para", soz);
  for (const soz of ["yeter mi", "kaç para tutar", "ne zaman biter"]) assert.equal(devamSorusu(soz, baska, SIMDI), "", soz);
});

test("'geri al' yalnız botun en son söylediği ayar değişikliği içindir", () => {
  const isler = [{ is: "ayar", id: "muzik", deger: "normal" }], kayit = { ts: SIMDI - 60000, satir: "⚙️ Müzik: 🔇 Müziksiz", isler };
  for (const soz of ["geri al", "eski haline getir", "vazgeçtim", "tamam geri aç kanka", "eskisi gibi olsun", "onu geri getir"]) assert.ok(geriAlinacak(soz), soz);
  for (const soz of ["geri dönen asker", "podu geri aç", "vazgeçtim silme", "parayı geri al adamdan", "eski halini anlat"]) assert.ok(!geriAlinacak(soz), soz);
  assert.deepEqual(geriIsleri(kayit, sohbet(["müziği kapat", "⚙️ Müzik: 🔇 Müziksiz"]), SIMDI), { isler });
  assert.equal(geriIsleri(kayit, sohbet(["müziği kapat", "⚙️ Müzik: 🔇 Müziksiz"], ["videoyu gizle", "🔒 Gizliye alınacak: Ada"]), SIMDI), null);
  assert.equal(geriIsleri(null, [], SIMDI), null);
});

test("yarım emrin konusu az önceki sözden gelir; konu belirsizse ya da söz bir şey istemiyorsa boş kalır", () => {
  const d = { kuyruk: [{ id: "a1", baslik: "Ada" }, { id: "a2", baslik: "Liman" }], gecmis: [], u: null, h: { uretim: [] } };
  const is = (once, soz, simdi = SIMDI) => yarimEmir(soz, sohbet([once, "Tamam."]), simdi).reduce((r, x) => r || ayarSozu(d, x, [], [], simdi), null);
  const ayar = (id, deger) => ({ isler: [{ is: "ayar", id, deger }] });
  for (const [once, soz, bekle] of [
    ["müzik açık mı", "kapat", ayar("muzik", "yok")], ["altyazıyı kapat", "müziği de", ayar("muzik", "yok")], ["otopilot açık mı", "kapat o zaman", { isler: [{ is: "otopilot_kapat" }] }],
    ["sesi kadın yap artık", "yok erkek olsun", ayar("cins", "erkek")], ["sesi kadın yap artık", "erkek", ayar("cins", "erkek")], ["süreyi 30 yap", "yok 20 olsun", ayar("sure", "20")], ["süreyi 30 yap", "20", ayar("sure", "20")],
    ["dikey olsun artık", "yatay yap geri", ayar("bicim", "video")], ["kalite ne", "4k olsun", ayar("kalite", "4K60")], ["vds açık mı", "kapat o zaman", { isler: [{ is: "pod_kapat" }] }], ["takvimi aç", "istatistikleri de", { isler: [{ is: "ekran", deger: "istatistik" }] }],
    ["kaç video sırada", "hepsini sil", { isler: [{ is: "kuyruk_temizle" }] }], ["kuyrukta ne var", "bi tane daha ekle", { isler: [{ is: "video_ekle" }] }], ["otopilotu aç", "günde 3 tane olsun", { isler: [{ is: "otopilot", deger: "günde 3 video" }] }],
  ]) assert.deepEqual(is(once, soz), bekle, `${once} > ${soz}`);
  for (const [once, soz] of [
    ["müziği kapat", "tamam"], ["müziği kapat", "yok kapatma"], ["kuyruğu boşalt", "dur silme"], ["pod kapalı mı", "aç"], ["kuyrukta ne var", "bak"], ["bugün hava nasıl", "kapat"], ["son videoyu gizle", "kapat"], ["bu videonun müziği kötü", "kapat"], ["müzik ve altyazı açık mı", "kapat"], ["otopilot açık mı", "hepsini kapat"],
    ["süreyi 30 yap", "üret 5 video"], ["süreyi 30 yap", "15-20 saniye olsun"], ["sesi kadın yap", "kadın ağlıyor"], ["müzik açık mı", "altyazıyı kapat"], ["müzik açık mı", "kapatayım mı?"], ["müzik açık mı", "kapıyı kapat da gel hadi bakalım"],
  ]) assert.equal(is(once, soz), null, `${once} > ${soz}`);
  assert.equal(is("müzik açık mı", "kapat", SIMDI + 3600000), null, "bir saat önceki söz konu sayılmaz");
});
