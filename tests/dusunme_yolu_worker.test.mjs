// Düşünme yolu: hangi mesaj ne ister, hesaplar doğru mu, hikâye yanlışlıkla emir sanılıyor mu.
import assert from "node:assert/strict";
import { test } from "node:test";
import { hesaplar, kanalOzeti, turleri, yayinSaati, yolMetni, zorMu } from "../video/telegram/dusunme_yolu.js";

const turu = (x) => Object.entries(turleri(x)).filter(([, v]) => v).map(([k]) => k).join(",");
const D = { bakiye: 10, dk: 30, usd: 2, kuyruk: { adet: 3, dk: 90, usd: 6 }, kira: 3 };
const SIMDI = Date.parse("2026-12-28T09:00:00Z"); // Pazartesi 12:00, İstanbul

test("mesajın türü anlaşılır", () => {
  for (const [soz, tur] of [
    ["10 dolarım var günde 3 video yapsam kaç gün yeter", "hesap"], ["kuyruktakiler kaçta biter", "hesap"], ["cuma 20 de çıkması için en geç kaçta başlatayım", "hesap"],
    ["ilk işi sil ikinciyi dikey yap sonra kaç param var söyle", "cok"], ["yarın 20:00 de kedi yağmurda 21:00 de köpek karda videosu çıksın ikisi de 20 saniye altyazısız", "cok"], ["param 5 dolardan fazlaysa sıradakileri başlat yoksa söyle", "kosul"],
    ["regex ne işe yarıyo örnek ver", "kod"], ["basit bi html sayfa kodu yaz", "kod"], ["bugün ne yapsam sence", "oneri"], ["bugün ne yapsam kanal büyür sence", "oneri,kanal"], ["kanal nasıl gidiyo", "kanal"], ["videolarım niye izlenmiyo", "kanal"], ["hangi video kötü gitmiş", "kanal"], ["hangisi tuttu", "oneri,kanal"], ["en son video ne zaman çıktı", ""], ["öyle değil yanlış anladın", "itiraz"], ["video nasıl yapılıyo anlatsana", "anlatim"],
    ["son videoyu sil", ""], ["kaç param kaldı", ""], ["başlığa kod adı kartal yaz", ""], ["kendi koduna yeni düğme ekle", ""], ["kuyrukta ne var", ""], ["kuyrukta kaç video var", ""], ["hangi hesaplar bağlı", ""], ["kuyrukta ne varsa sil", ""],
  ]) assert.equal(turu(soz), tur, soz);
});

test("kanal sorusu, başka işin sorusundan ve hikâyedeki kanaldan ayrılır", () => {
  for (const x of ["her şey iyi gidiyo mu", "video iyi gidiyor mu şu an", "hata var ne yapsam", "ne yapsam video açılmıyor", "ne yapsam da bakiye bitmese", "hangisi daha ucuz h100 mü a40 mı", "pod niye kötü gitti", "kedi balığı iyi tutar mı", "kanal için kapak yap", "Kanalın içinde mahsur kalan kedi videosu yap", "adam kapıyı iyi tutuyor, çocuğu kurtarıyor videosu yap", "Venedik kanalında gondolcu iyi gidiyor derken fırtına kopar", "son videoda ses niye kötü", "adam gizlice izleniyor en iyi arkadaşı onu arıyor"])
    assert.equal(turleri(x).kanal, false, x);
  for (const x of ["kanal nasıl", "kanalım nasıl gidiyo", "niye izlenmiyo videolar", "videolarım izlenmiyo", "hangisi tuttu", "ne çeksem", "nasıl bir video çeksem", "videolar kötü gitmiş niye", "son 5 videodan hangisi kötü gitmiş neden sence", "ne yapsam kanal büyür", "en çok izlenen videom hangisi", "youtubeda ne yapsam da izlenme artsa", "en iyi giden videoyu söyle"])
    assert.equal(turleri(x).kanal, true, x);
});

test("hikâyenin içindeki söz emir sayılmaz", () => {
  for (const soz of ["bir çocuk annesine yoksa beni unuttun mu diye soruyor annesi ona sarılıyor", "karga adamın kafasında dursun sonra uçsun", "yaşlı adam torununa denizi anlatıyor", `${"adam yürüyor ve kapıyı aç diye bağırıyor yoksa kırarım diyor ".repeat(6)}`])
    assert.equal(zorMu(turleri(soz)), false, soz);
});

test("hesabı kod yapar: gün, adet, bitiş saati, en geç başlama", () => {
  const h = (x) => hesaplar(x, D, SIMDI).join("\n");
  assert.match(h("20 dolarla günde 2 video kaç gün"), /\$20\.00 ile en çok 10 video[\s\S]*Günde 2 video: günde \$4\.00 video \+ \$3\.00 disk = \$7\.00; \$20\.00 yaklaşık 2,9 gün yeter/);
  assert.match(h("kaç video çıkar"), /\$10\.00 ile en çok 5 video/); // tutar yazmadıysa bakiye
  assert.match(h("5 video kaça gelir"), /5 video: 2 saat 30 dakika, \$10\.00/);
  assert.match(h("kuyruk kaçta biter"), /3 işin hepsi: 1 saat 35 dakika, \$6\.00; şimdi başlarsa Pazartesi 13:35/);
  assert.match(hesaplar("kuyruk kaçta biter", { ...D, uretiyor: true }, SIMDI).join("\n"), /şu an üretilen bitince/);
  assert.match(h("20:00 de çıkması için en geç ne zaman başlasın"), /20:00 için bir video en geç 19:10'de/);
  assert.match(h("saat 0:30 da yetişmesi için kaçta başlatayım"), /en geç 23:40'de/);
  assert.deepEqual(hesaplar("kaç video çıkar", { bakiye: 10 }), []); // ölçülmüş video yoksa uydurulmaz
});

test("gerek yoksa yönergeye hiçbir şey eklenmez", () => {
  assert.equal(yolMetni(turleri("son videoyu sil"), "son videoyu sil", D), "");
  assert.match(yolMetni(turleri("ilkini sil, ikinciyi dikey yap"), "", D), /BİRDEN ÇOK İSTEK/);
  const iki = "ilkini sil ikinciyi dikey yap sonra kaç param var söyle";
  assert.match(yolMetni(turleri(iki), iki, { bakiye: 7.5 }), /RunPod bakiyesidir, \$7\.50\./);
  assert.doesNotMatch(yolMetni(turleri("ilkini sil, ikinciyi dikey yap"), "ilkini sil, ikinciyi dikey yap", { bakiye: 7.5 }), /PARASINI/);
});

test("kanalın sayıları sıralanmış verilir: en iyi, en zayıf, son yayın; yeni ve gizli video zayıf sayılmaz", () => {
  const v = (id, gun, n, ek = {}) => ({ id, snippet: { title: `Video ${id}`, publishedAt: new Date(SIMDI - gun * 86400000).toISOString() }, statistics: { viewCount: String(n), likeCount: "3" }, status: { privacyStatus: "public" }, ...ek });
  const videolar = [v("a", 0.25, 4), v("b", 3, 900), v("c", 5, 40), v("d", 6, 1500), v("e", 9, 1, { status: { privacyStatus: "private" } })];
  const x = kanalOzeti({ kanal: { abone: 120, izlenme: 4000 }, videolar, olcu: (id) => (id === "c" ? "ortalama %31 izlendi" : ""), ders: "İlk söz soru olsun" }, SIMDI);
  assert.match(x, /120 abone, toplam 4\.000 izlenme\. Son yayın 6 saat önce/);
  assert.match(x, /En iyi giden: "Video d" 1\.500 izlenme[^]*İkinci: "Video b" 900[^]*En zayıf: "Video c" 40 izlenme, 3 beğeni, 5 gün önce \(ortalama %31 izlendi\)/);
  assert.match(x, /ortalaması 813 izlenme[^]*Ölçülen ders: İlk söz soru olsun/);
  assert.ok(!x.includes("Video e") && x.length < 900, String(x.length));
  assert.equal(kanalOzeti({ kanal: { abone: 1, izlenme: 0 }, videolar: [] }, SIMDI), "");
  const yol = yolMetni(turleri("bugün ne yapsam kanal büyür sence"), "bugün ne yapsam kanal büyür sence", { kanal: x });
  assert.match(yol, /KANALIN GERÇEK SAYILARI[^]*TEK yeni video konusu[^]*(?:bugün|yarın) \d\d:00 de/);
  assert.deepEqual([yayinSaati(SIMDI), yayinSaati(SIMDI + 5 * 3600000), yayinSaati(SIMDI + 11 * 3600000)], ["bugün 15:00", "bugün 21:00", "yarın 12:00"]);
  assert.match(yolMetni({ oneri: true }, "sence", {}), /DURUM'daki/); // YouTube bağlı değilse eldekiyle
});
