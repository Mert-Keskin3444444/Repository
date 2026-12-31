// Düşünme yolu: hangi mesaj ne ister, hesaplar doğru mu, hikâye yanlışlıkla emir sanılıyor mu.
import assert from "node:assert/strict";
import { test } from "node:test";
import { hesaplar, turleri, yolMetni, zorMu } from "../video/telegram/dusunme_yolu.js";

const turu = (x) => Object.entries(turleri(x)).filter(([, v]) => v).map(([k]) => k).join(",");
const D = { bakiye: 10, dk: 30, usd: 2, kuyruk: { adet: 3, dk: 90, usd: 6 }, kira: 3 };
const SIMDI = Date.parse("2026-12-28T09:00:00Z"); // Pazartesi 12:00, İstanbul

test("mesajın türü anlaşılır", () => {
  for (const [soz, tur] of [
    ["10 dolarım var günde 3 video yapsam kaç gün yeter", "hesap"], ["kuyruktakiler kaçta biter", "hesap"], ["cuma 20 de çıkması için en geç kaçta başlatayım", "hesap"],
    ["ilk işi sil ikinciyi dikey yap sonra kaç param var söyle", "cok"], ["param 5 dolardan fazlaysa sıradakileri başlat yoksa söyle", "kosul"],
    ["regex ne işe yarıyo örnek ver", "kod"], ["basit bi html sayfa kodu yaz", "kod"], ["bugün ne yapsam sence", "oneri"], ["öyle değil yanlış anladın", "itiraz"], ["video nasıl yapılıyo anlatsana", "anlatim"],
    ["son videoyu sil", ""], ["kaç param kaldı", ""], ["başlığa kod adı kartal yaz", ""], ["kendi koduna yeni düğme ekle", ""], ["kuyrukta ne var", ""], ["kuyrukta kaç video var", ""], ["hangi hesaplar bağlı", ""], ["kuyrukta ne varsa sil", ""],
  ]) assert.equal(turu(soz), tur, soz);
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
});
