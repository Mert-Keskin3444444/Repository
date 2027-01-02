// Mert'in sözünden ne istediği yapay zekâsız bulunur: kısaltma, harfi eksik yazı, sırası karışık cümle. Belli olmayan söz iş sayılmaz, sorulur.
import assert from "node:assert/strict";
import { test } from "node:test";
import { anlatilanVideo, kavramAdlari, niyetBul, niyetOku, niyetler, yanitOlur } from "../video/telegram/niyet.js";

test("bambaşka söylenen istek botun bildiği düz söze çevrilir", () => {
  const SOZLER = {
    "son video ne durumda": ["sn vido nldu", "son atılan video nasıl olmuş"], "niye yüklenmedi": ["yklenmedi hla", "yüklemedin mi hala", "yükleme başarısız mı oldu"], "pod açık mı": ["pd açkmı", "makine boşa mı çalışıyo"],
    "bugün kaç video yüklendi": ["bu gün kaç vidyo attık", "saat 9 daki çıktımı"], "sırada ne var": ["akşam 9 daki video ne olcak konusu"], "yarın hangi video çıkacak": ["yarınki video konusu belli mi"], "dünkü video kaç izlendi": ["dün attığımız video kaç kişi izlemiş"],
    "müziği kıs": ["müzik sesi çok baskın"], "altyazı büyük olsun": ["altyazılar küçük görünüyo", "yazı okunmuyo"], "anlatıcı hep erkek olsun": ["ses tonunu kalın yap"], "anlatıcının sesini değiştir": ["başka ses dene"], "videolar çok kısa": ["biraz daha uzun olsun videolar"],
    "videolar kaç fps": ["60 fps mi bu videolar"], "günde 1 video yap": ["günde 3 tane çok 1 e düşür"], "her gün saat 9 da yayınla": ["her sabah 9 da at"], "her gün saat 18 da yayınla": ["her akşam 6 da yükle"], "akşam 8 de yayınla": ["akşam 8 e al"],
    "kuyruğu boşalt": ["hepsini iptal et"], "son videoyu sil": ["bu videoyu beğenmedim sil"], "son videoyu yayınla": ["bunu youtubeye at"], "beğenmedim": ["sonu saçma bitmiş", "hareketler robot gibi"], "kişinin yüzü değişiyor": ["kadının yüzü değişiyo sahneler arasında"],
    "ağız sesle uyuşmuyor": ["ağız sesle uyuşmuyo"], "video başına ne kadar harcıyoruz": ["bi videonun maliyeti ne"], "karne": ["abone artıyo mu", "ortalama ne kadar izliyolar"], "etiketleri değiştir": ["açıklamaya etiket ekle"], "süper olmuş": ["çok iyi iş çıkardın"], "boşver": ["sonra yaparız", "unut gitsin"],
  };
  for (const x of ["ben onaylamadan yayınlama", "bana sormadan yükleme"]) assert.equal(niyetBul(x).kesin, "yayınlamadan önce bana sor", x);
  for (const x of ["adam birden başka adama dönüşüyo", "videodaki adam değişiyor"]) assert.equal(niyetBul(x).kesin, "kişinin yüzü değişiyor", x);
  for (const [soz, l] of Object.entries(SOZLER)) for (const x of l) assert.equal(niyetBul(x).kesin, soz, x);
});

test("yazıyla yazılan sayı okunur, sayısı olmayan söze boş saatli düğme çıkmaz", () => {
  for (const [x, soz] of [["her gün sekizde yayınla", "her gün saat 8 da yayınla"], ["akşam yedide at", "akşam 7 de yayınla"], ["günde üç video at", "günde 3 video yap"]]) assert.equal(niyetBul(x).kesin, soz, x);
  for (const x of ["akşam yayınla", "saatinde yayınla", "yarım saat sonra yayınla", "her gün yayınla"]) for (const a of niyetBul(x).adaylar) assert.ok(!/ {2}|0:00/.test(`${a.ad}|${a.soz}`), `${x}: ${a.ad}`);
});

test("iki işe gelen söz yapılmaz, anlamları sorulur", () => {
  const adlar = (x) => ((n) => (assert.ok(n.sor && !n.kesin, x), n.adaylar.map((a) => a.soz)))(niyetBul(x));
  assert.deepEqual(adlar("at gitsin"), ["son videoyu yayınla", "son videoyu sil"]);
  assert.deepEqual(adlar("önce ben göreyim sonra yayınla").slice(0, 1), ["yayınlamadan önce bana sor"]);
  assert.deepEqual(adlar("bu hikayenin devamı gelsin").slice(0, 1), ["dizi"]);
  assert.deepEqual(adlar("yarım kalan işi bitir"), ["üretimi başlat", "niye yüklenmedi"]);
  assert.deepEqual(adlar("bi daha yap"), ["aynısını yap", "yeni video yap"]);
  assert.deepEqual(adlar("sil"), ["son videoyu sil", "kuyruğu boşalt"]);
  // Pod açan düğme hiçbir sözden doğrudan çıkmaz, açma düğmesinin durduğu ekran önerilir.
  assert.ok(adlar("makineyi çalıştır").includes("podları göster"));
  for (const n of niyetler()) assert.ok(!/pod.*(?:aç|başlat)$/.test(n.soz), n.soz);
});

test("botun işi olmayan, yarısı anlaşılmayan ya da hikâye anlatan söz niyet sayılmaz", () => {
  for (const x of ["podu açan adamın videosu", "müziği çok seven bir kızın hikâyesi", "kuyrukta bekleyen adam sıkılıp gider", "köpeğimin gözü bozuk", "elma bozuk çıktı", "izlanda", "fıkra anlat", "abim yarın geliyo", "dolar kaç", "video nasıl yapılıyor", "nasıl daha çok izleniriz", "ne yükleyeyim",
    "bugün hava çok güzel", "kardeşim hasta oldu", "bana bir video ekle yağmurda dans eden çocuk"]) assert.equal(niyetBul(x).kesin, "", x);
});

test("önceki söze bağlı söz tek başına okunmaz; tek video için istenen ayar bütün videolara yapılmaz", () => {
  for (const x of ["bunu sil", "oldu mu", "değiştir", "tamam"]) assert.ok(!niyetBul(x, false).kesin && !niyetBul(x, false).sor, x);
  assert.equal(niyetBul("müzik sesi çok baskın", false).kesin, "müziği kıs");
  assert.equal(niyetBul("altyazı olmasın").kesin, "altyazıyı kapat");
  assert.equal(niyetBul("bunda altyazı olmasın").kesin, "");
});

test("yapay zekâ yokken video isteği hikâyesinden tanınır", () => {
  for (const x of ["deniz altında kaybolan bi balık hikayesi yap", "uzayda yalnız kalan astronot yapsana", "yaşlı adam ile köpeğinin dostluğu olsun", "komik bi kedi videosu çek", "bi tane de korkunç bişey yap"]) assert.ok(anlatilanVideo(x), x);
  for (const x of ["bana şaka yap", "altyazı büyük olsun", "yeni video yap", "kapağı değiştir", "bugün hava çok güzel"]) assert.ok(!anlatilanVideo(x), x);
});

test("tablodaki her kavram tanımlıdır, düz söz başka bir niyete çevrilmez", () => {
  const ad = kavramAdlari();
  for (const n of niyetler()) {
    for (const k of [...n.gerek.flat(), ...n.olur]) assert.ok(ad.has(k.split(".")[0]), `${n.ad}: ${k}`);
    const { kesin } = niyetBul(n.soz);
    assert.ok(!kesin || kesin === n.soz || niyetler().some((m) => m.ad === n.ad && m.soz === kesin), `${n.soz} → ${kesin}`);
  }
});

test("kendi fikrini söyleyecek olana fikir önerilmez", () => {
  for (const soz of ["bi fikrim var", "önerim var sana"]) assert.notEqual(niyetBul(soz).kesin, "bana konu öner", soz);
  for (const [soz, duz] of [["bi öneri ver ne çekelim", "bana konu öner"], ["cüzdanda ne var ne yok", "bakiyem ne kadar"], ["başka birisi okusun", "anlatıcının sesini değiştir"], ["neler değişti sende", "yenilikler"], ["kapaktaki yazı olmamış", "kapağı değiştir"]]) assert.equal(niyetBul(soz).kesin, duz, soz);
});

test("modelin seçtiği satır okunur, söze uymayan türü geri çevrilir", () => {
  for (const [cevap, soz] of [["podu (makineyi, sunucuyu, vds'yi) kapat", "podu kapat"], ["Bakiyem ne kadar.", "bakiyem ne kadar"], ["müzik kıs", "müziği kıs"], ["0", ""], ["", ""], [null, ""], ["bilmiyorum", ""], ["video", ""]]) assert.equal(niyetOku(cevap), soz, String(cevap));
  for (const [metin, soz, olur] of [["podu niye hep kapatıyosun", "podu kapat", false], ["sabahki niye patladı", "niye yüklenmedi", true], ["kanal nasıl gidiyo", "karne", true], ["instagramı nasıl bağlıcam", "instagram bağla", true], ["yarına video hazırla", "yarın hangi video çıkacak", false], ["yarınki video hazır mı", "yarın hangi video çıkacak", true], ["videoyu baştan yap", "aynısını yap", true]]) assert.equal(yanitOlur(metin, soz), olur, metin);
  for (const { soz } of niyetler()) assert.ok(niyetOku(soz) === soz || !niyetOku(soz), `${soz} → ${niyetOku(soz)}`);
});
