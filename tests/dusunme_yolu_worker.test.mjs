// Düşünme yolu: hangi mesaj ne ister, hesaplar doğru mu, hikâye yanlışlıkla emir sanılıyor mu.
import assert from "node:assert/strict";
import { test } from "node:test";
import { yayinOku } from "../video/telegram/takvim.js";
import { baskaFiyat, disFiyat, durumlar, hesaplar, kanalOzeti, konusuzVideolar, sayilarTutar, turleri, yayinlariOku, yayinSaati, yolMetni, zorMu } from "../video/telegram/dusunme_yolu.js";

const turu = (x) => Object.entries(turleri(x)).filter(([, v]) => v).map(([k]) => k).join(",");
const D = { bakiye: 10, dk: 30, usd: 2, kuyruk: { adet: 3, dk: 90, usd: 6 }, kira: 3 };
const SIMDI = Date.parse("2026-12-28T09:00:00Z"); // Pazartesi 12:00, İstanbul

test("mesajın türü anlaşılır", () => {
  for (const [soz, tur] of [
    ["10 dolarım var günde 3 video yapsam kaç gün yeter", "hesap"], ["kuyruktakiler kaçta biter", "hesap"], ["cuma 20 de çıkması için en geç kaçta başlatayım", "hesap"],
    ["ilk işi sil ikinciyi dikey yap sonra kaç param var söyle", "cok"], ["yarın 20:00 de kedi yağmurda 21:00 de köpek karda videosu çıksın ikisi de 20 saniye altyazısız", "cok"], ["param 5 dolardan fazlaysa sıradakileri başlat yoksa söyle", "kosul"],
    ["regex ne işe yarıyo örnek ver", "kod"], ["basit bi html sayfa kodu yaz", "kod"], ["şu hatayı çözsene TypeError cannot read properties of undefined reading map", "kod"], ["IndexError list index out of range niye çıkıyo", "kod"], ["ImportError alıyorum yardım et", "kod"], ["bugün ne yapsam sence", "oneri"], ["bugün ne yapsam kanal büyür sence", "oneri,kanal"], ["kanal nasıl gidiyo", "kanal"], ["videolarım niye izlenmiyo", "kanal"], ["hangi video kötü gitmiş", "kanal"], ["hangisi tuttu", "oneri,kanal"], ["en son video ne zaman çıktı", ""], ["öyle değil yanlış anladın", "itiraz"], ["video nasıl yapılıyo anlatsana", "anlatim"],
    ["son videoyu sil", ""], ["kaç param kaldı", ""], ["başlığa kod adı kartal yaz", ""], ["kendi koduna yeni düğme ekle", ""], ["ekranda undefined yazıyor", ""], ["senin kodunda TypeError var düzelt", ""], ["bot TypeError hatası veriyo", ""], ["üretim KeyError ile durdu niye", ""], ["videoda bi hata var düzelt", ""], ["kuyrukta ne var", "durum"], ["sırada kaç iş var", "durum"], ["kuyrukta kaç video kaldı", "durum"], ["kuyrukta kaç dakikalık iş var", ""], ["sırada ne var ne zaman biter", "hesap,durum"], ["pod açık mı şuan para yiyo mu", "durum"], ["makine çalışıyo mu", "durum"], ["pod açık mı açıksa kapat", "kosul"], ["canım sıkkın bugün hiç izlenmiyo videolar", "kanal,duygu"], ["bıktım ya kimse izlemiyo", "duygu"], ["canım sıkkın diyen robot", ""], ["kuyrukta kaç video var", "durum"], ["hangi hesaplar bağlı", ""], ["kuyrukta ne varsa sil", ""],
  ]) assert.equal(turu(soz), tur, soz);
});

test("kanal sorusu, başka işin sorusundan ve hikâyedeki kanaldan ayrılır", () => {
  for (const x of ["her şey iyi gidiyo mu", "video iyi gidiyor mu şu an", "hata var ne yapsam", "ne yapsam video açılmıyor", "ne yapsam da bakiye bitmese", "hangisi daha ucuz h100 mü a40 mı", "pod niye kötü gitti", "kedi balığı iyi tutar mı", "kanal için kapak yap", "Kanalın içinde mahsur kalan kedi videosu yap", "adam kapıyı iyi tutuyor, çocuğu kurtarıyor videosu yap", "Venedik kanalında gondolcu iyi gidiyor derken fırtına kopar", "son videoda ses niye kötü", "adam gizlice izleniyor en iyi arkadaşı onu arıyor"])
    assert.equal(turleri(x).kanal, false, x);
  for (const x of ["izlenmeyen ada", "izlenme yok olan bir köyde geçsin", "abone ol yazısı koy"]) assert.ok(!turleri(x).kanal, x);
  for (const x of ["kanal nasıl", "kanalım nasıl gidiyo", "niye izlenmiyo videolar", "videolarım izlenmiyo", "hangisi tuttu", "ne çeksem", "nasıl bir video çeksem", "videolar kötü gitmiş niye", "son 5 videodan hangisi kötü gitmiş neden sence", "ne yapsam kanal büyür", "en çok izlenen videom hangisi", "youtubeda ne yapsam da izlenme artsa", "en iyi giden videoyu söyle", "moralim bozuk ya izlenme gelmiyo", "izlenmeler düştü", "abone artmıyo ya", "izlenmem çok az", "kanal büyümüyo"])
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
  assert.match(h("kuyruk kaçta biter"), /^Kuyruktaki 3 işin hepsi 1 saat 35 dakika sürer, \$6\.00 tutar; şimdi başlarsa Pazartesi 13:35 gibi biter\.$/);
  assert.match(hesaplar("kuyruk kaçta biter", { ...D, uretiyor: true }, SIMDI).join("\n"), /şu an üretilen bitince/);
  assert.match(h("20:00 de çıkması için en geç ne zaman başlasın"), /20:00 için bir video en geç 19:10'de/);
  assert.match(h("saat 0:30 da yetişmesi için kaçta başlatayım"), /en geç 23:40'de/);
  assert.deepEqual(hesaplar("kaç video çıkar", { bakiye: 10 }), []); // ölçülmüş video yoksa uydurulmaz
});

test("durum sorusunun yanıtı kayıttan tam cümleyle gelir", () => {
  const y = (x, ek) => durumlar(x, { ...D, acik: [], sirada: [], ...ek }).join(" "), pod = "pod açık mı şuan para yiyo mu";
  assert.equal(y(pod), "Hayır, pod kapalı, kart parası yazmıyor. Yalnız disk kirası işliyor, günde $3.00.");
  assert.equal(y(pod, { acik: [2.5] }), "Evet, pod açık, saatte $2.50 yazıyor. Şu an video üretmiyor.");
  assert.equal(y(pod, { acik: [2.5], uretilen: { ad: "Kedi", yuzde: 40 } }), 'Evet, pod açık, saatte $2.50 yazıyor. Şu an "Kedi" üretiliyor, %40 bitti.');
  // Söz sorulduğu yöne göre başlar.
  for (const soz of ["pod kapalı mı", "pod kapandı mı", "vds kapandımı", "podu kapattın mı", "kapandı mı pod"]) {
    assert.match(y(soz, { acik: [2.5] }), /^Hayır, pod açık, saatte/, soz);
    assert.match(y(soz), /^Evet, pod kapalı/, soz);
  }
  for (const soz of ["vds açık mı", "pod açıkmı", "para yiyomu", "h100 açık mı", "sunucu açık mı", "makineler çalışıyor mu", "pod açık kalmış mı", "vds açık mı kaldı", "pod açık unutulmuş mu"]) assert.ok(turleri(soz).durum && /^Evet, pod açık/.test(y(soz, { acik: [2.5] })), soz);
  assert.match(y("pod açık mı kapalı mı", { acik: [2.5] }), /^Pod açık/);
  for (const soz of ["çamaşır makinesi çalışıyor mu", "podlar çalışıyormuş", "adam pod açık mı diye bakıyor"]) assert.ok(!turleri(soz).durum, soz);
  for (const soz of ["bıktım eller hep bozuk", "bıktım artık şu yüzlerden", "moralim bozuk sesler yüzünden"]) assert.ok(!turleri(soz).duygu, soz);
  for (const soz of ["moralim bozuk izlenmiyo", "pes ediyorum elimden bişey gelmiyo"]) assert.ok(turleri(soz).duygu, soz);
  assert.equal(y(pod, { acik: null }), "RunPod şu an yanıt vermiyor, pod açık mı göremiyorum.");
  assert.equal(y("sırada ne var"), "Sırada video yok.");
  assert.equal(y("sırada ne var", { sirada: ["a", "b", "c", "d", "e", "f", "g"] }), 'Sırada 7 video var: "a", "b", "c", "d", "e" ve 2 video daha.');
});

test("her videonun kendi yayın saati ayrı okunur, gün ve vakit öncekinden sürer", () => {
  const oku = (x) => yayinlariOku(x, yayinOku, SIMDI).map((t) => new Date(t + 3 * 3600000).toISOString().slice(8, 16).replace("T", " "));
  // Gün saatten uzakta söylenir, vakitler saatsiz sayılır.
  for (const [soz, n] of [["yarın 3 video çıksın sabah öğlen akşam", 3], ["yarın sabah öğlen ve akşam video çıksın", 3], ["yarın 2 video yayınla sabah akşam", 2], ["yarın 10:00 da ve 18:00 de 2 video çıksın", 2], ["yarın 2 kedi videosu çıksın sabah akşam", 0], ["sabah akşam çalışan adam videosu çıksın", 0], ["yarın 3 video çıksın sabah akşam", 0], ["yarın 3 video çıksın", 0], ["3 video yayınla", 0]]) assert.equal(konusuzVideolar(soz, yayinOku, SIMDI), n, soz);
  // Gün adı saatten uzakta da okunur; her gün çıkacak yayın ve günü belirsiz söz tek güne yazılmaz; sayı ile saat karışmaz.
  for (const [soz, an] of [["pazartesi 3 video çıksın sabah öğlen akşam", ["04 09:00", "04 12:00", "04 20:00"]], ["2 video çıksın pazar günü sabah akşam", ["03 09:00", "03 20:00"]], ["yarın sabah öğlen akşam 3 video yayınla", ["29 09:00", "29 12:00", "29 20:00"]], ["yarın sabah öğlen akşam 3 tane video yayınla", ["29 09:00", "29 12:00", "29 20:00"]],
    ["yarın 9:00 12:00 ve 20:00 de video çıksın", ["29 09:00", "29 12:00", "29 20:00"]], ["yarın 9, 12 ve 20 de video çıksın", ["29 09:00", "29 12:00", "29 20:00"]], ["20:00 de pazar yerinde kedi 21:00 de köpek videosu çıksın", ["28 20:00", "28 21:00"]],
    ["her gün sabah akşam video çıksın", []], ["hergün sabah öğlen akşam kedi videosu yayınla", []], ["haftaya sabah akşam video çıksın", []], ["yarın ve öbür gün sabah akşam video çıksın", []]]) assert.deepEqual(oku(soz), an, soz);
  assert.equal(konusuzVideolar("salı 3 video çıksın sabah öğlen akşam", yayinOku, SIMDI), 3);
  assert.equal(new Set(oku("yarın 3 video çıksın sabah öğlen akşam").map((x) => x.slice(0, 2))).size, 1, "üçü de yarın");
  assert.deepEqual(oku("yarın 20:00 de kedi yağmurda 21:00 de köpek karda videosu çıksın ikisi de 20 saniye altyazısız"), ["29 20:00", "29 21:00"]);
  assert.deepEqual(oku("yarın akşam 8de kedi 9da köpek cuma 18:30da kuş videosu yayınla"), ["29 20:00", "29 21:00", "01 18:30"]);
  assert.deepEqual(oku("yarın 20:00 ve 21:00 de iki video çıksın"), ["29 20:00", "29 21:00"]);
  assert.deepEqual(oku("bugün 23:00 te kedi 01:00 de köpek videosu çıksın"), ["28 23:00", "29 01:00"]);
  assert.deepEqual(oku("yarın akşam 9da kedi 8de köpek videosu çıksın"), ["29 21:00", "29 20:00"]);
  // Başında sıfır olan saat söylenen vakti ezmez: "akşam 08:00" yirmidir
  assert.deepEqual(oku("akşam 08:00 de kedi, 09:00 da köpek videosu yayınla"), ["28 20:00", "28 21:00"]);
  assert.deepEqual(oku("akşam 08.30 da kedi 10.30 da köpek çıksın"), ["28 20:30", "28 22:30"]);
  assert.deepEqual(oku("bugün gece 11 de kedi 01:00 de köpek videosu çıksın"), ["28 23:00", "29 01:00"]);
  for (const x of ["yarın 20:00 de kedi videosu çıksın", "kedi 8 de uyanıyor 9 da evden kaçıyor", "2. sahnede kedi çıksın 3. sahnede köpek"]) assert.deepEqual(oku(x), [], x);
});

test("modelin yazdığı sayı hesapta yoksa anlaşılır", () => {
  const k = "20:00 için bir video en geç 19:28'de başlamalı\n$10.00 yaklaşık 2,9 gün yeter";
  for (const x of ["En geç 19:28'de başlat, 20:00'de çıkar.", "10 dolar yaklaşık 3 gün yeter.", "2.9 gün", "Rahatça yeter."]) assert.equal(sayilarTutar(x, k), true, x);
  for (const x of ["19:48'de başlatırsan 20:00'de yayınlanır.", "4 gün yeter", "$12 tutar"]) assert.equal(sayilarTutar(x, k), false, x);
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
  assert.match(x, /Son video: "Video a" 4 izlenme[^]*Daha yeni, izlenmesi en erken 2 günde oturur\./);
  assert.ok(!x.includes("Video e") && x.length < 1050, String(x.length));
  // "Neden az izlendi sence" yeni konu değil neden sorusudur: ölçüsüz sebep saydırılmaz.
  const neden = "son video neden az izlendi sence", nedenYolu = yolMetni(turleri(neden), neden, { kanal: x }, SIMDI);
  assert.ok(turleri(neden).kanal && /NEDENİNİ SORDU/.test(nedenYolu) && !/ÖNERİ İSTEDİ/.test(nedenYolu));
  assert.match(kanalOzeti({ kanal: { abone: 1, izlenme: 9 }, videolar: videolar.slice(1, 4) }, SIMDI), /Ortalamanın yüzde 111'i kadar izlendi/);
  assert.equal(kanalOzeti({ kanal: { abone: 1, izlenme: 0 }, videolar: [] }, SIMDI), "");
  const dert = "canım sıkkın bugün hiç izlenmiyo videolar";
  assert.match(yolMetni(turleri(dert), dert, { kanal: x }), /KANALIN GERÇEK SAYILARI[^]*MORALİ BOZUK[^]*yukarıdaki sayılardan/);
  const yol = yolMetni(turleri("bugün ne yapsam kanal büyür sence"), "bugün ne yapsam kanal büyür sence", { kanal: x });
  assert.match(yol, /KANALIN GERÇEK SAYILARI[^]*TEK yeni video konusu[^]*(?:bugün|yarın) \d\d:00 de/);
  assert.deepEqual([yayinSaati(SIMDI), yayinSaati(SIMDI + 5 * 3600000), yayinSaati(SIMDI + 11 * 3600000)], ["bugün 15:00", "bugün 21:00", "yarın 12:00"]);
  assert.match(yolMetni({ oneri: true }, "sence", {}), /DURUM'daki/); // YouTube bağlı değilse eldekiyle
});

test("yüklenememe sorusu tanınır; başka hesabın, fotoğrafın ve yüklenmiş videonun sözü karışmaz", () => {
  for (const soz of ["bi video yüklenememiş niye", "niye yüklenmiyo videolar", "youtube a yüklenemedi noldu", "niye yükleyemedin", "niye yuklenmedi", "hala niye yüklenmemiş ya", "videonun niye yüklenmediğini söyle"]) assert.ok(turleri(soz).yukleme, soz);
  for (const soz of ["fotoğraf niye yüklenmiyo", "instagrama niye yüklenmedi", "video yüklenmedi tekrar dene", "niye yüklenmiş bu", "niye yükledin", "neden yüklenmedi diye sordu adam", "site niye yüklenmiyor", "bot neden yüklenmiyor", "uygulama niye yüklenmiyo", "model neden yüklenmemiş", "videonun yüklenme süresi neden uzun", "gemiye yükleyemediği sandık neden ağır"]) assert.ok(!turleri(soz).yukleme, soz);
});

test("başka ürünün fiyatı ya da hikâyedeki para videonun hesabı sayılmaz", () => {
  for (const soz of ["youtube premium kaç para", "iphone kaç dolar", "h100 satın alsak kaç para", "10 dolar kaç lira", "euro kaç tl", "netflix ayda kaç dolar", "hikayede kadın kaç dolar buluyor", "claude kaç para ödüyorum", "ALTIN kaç lira", "spotify ne kadar", "araba ne kadar tutar"]) {
    assert.ok(baskaFiyat(soz) && disFiyat(soz), soz);
    assert.equal(turleri(soz).hesap, false, soz);
  }
  for (const soz of ["claude ne kadar akıllı", "telefon ne kadar uzakta dursun"]) assert.ok(!baskaFiyat(soz), soz);
  assert.ok(baskaFiyat("buffer ücretli mi kaç para") && !disFiyat("buffer ücretli mi kaç para")); // yanıtı bilgi defterindedir
  for (const soz of ["5 dolara kaç video çıkar", "bu parayla kaç video olur", "h100 kaç dolar saati", "altın bulan adam videosu kaç dolar tutar videoya ne kadar gider", "kaç dolar yeter mi bu kuyruğa", "araba videosu kaç dakika sürer", "telefon tutan kızın videosu kaçta biter", "pod kaç para yazar"]) {
    assert.ok(!baskaFiyat(soz), soz);
    assert.ok(turleri(soz).hesap, soz);
  }
});
