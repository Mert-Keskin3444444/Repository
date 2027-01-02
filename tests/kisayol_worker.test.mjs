// Kısayollar sözü yapay zekâya göstermeden iş yapar: yalnız açık emri tanımalı. "video yap dedim" adı "dedim" olan bir video başlatıyordu.
import assert from "node:assert/strict";
import { readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";

const KAYNAK = new URL("../video/telegram/cloudflare_worker.js", import.meta.url);
const kopya = join(tmpdir(), `kisayol_worker_${process.pid}.mjs`);
writeFileSync(kopya, readFileSync(KAYNAK, "utf8").replace(/from "\.\//g, `from "${new URL("./", KAYNAK).href}`) + "\nexport { detectNaturalIntent };\n");
const { detectNaturalIntent } = await import(pathToFileURL(kopya).href).finally(() => rmSync(kopya, { force: true }));

test("önceki işten söz eden cümle yeni video, senaryo ya da arama başlatmaz: asistan okur", () => {
  for (const soz of [
    "video yap dedim", "üret dedim sana", "video yap demedim", "video yap şimdi değil", "video yap yarın", "video yap olur mu", "üret bakalım", "video yap artık yeter",
    "üret kalanları", "üret kuyruktakileri", "üret sıradakini", "üret ikinciyi", "üret hepsini", "üret aynısını", "video yap bununla", "üret fikirlerden", "video yap iki tane", "üret 5 video", "video yap dikey", "bölüm yap devamını",
    "video yap lan", "video yap bişey", "video yap herhangi bir şey", "video yap kafana göre", "video yap rastgele", "video yap sen seç", "üret beklemeden", "üret durma", "üret sırayla", "video yap youtube için", "video yap bugünlük",
    "üret 20 saniyelik", "video yap on beş saniye", "video yap yarına", "üret önceki gibi", "üret en iyisini", "üret allah aşkına", "video yap ben çıkıyorum", "video yap bu", "video yap komik", "üret kedi",
    "senaryo kötü olmuş değiştir", "senaryo güzel olmuş", "senaryo hazır mı", "senaryo değiştir", "hikaye çok kısa kalmış", "hikaye beğenmedim", "fikir var mı", "fikir güzelmiş yapalım", "fikir olarak sakla",
    "senaryo beklemede", "senaryo neden yazmıyor", "senaryo ekranı", "hikaye anlatma bana", "fikir at ortaya", "fikir lazım acil", "ara dur", "bul gel", "google drive",
    "ara verelim mi", "ara ver biraz", "ara sıra bana haber ver", "bul hatayı", "bul dünkü videoyu", "araştır kendini", "google bağla", "internetten müzik indir",
  ]) assert.equal(detectNaturalIntent(soz), null, soz);
});

test("içinde ekran adı geçen dilek, yakınma ve hikâye o ekranı açmaz", () => {
  for (const soz of [
    "müziğin sesini indir", "sesi biraz indir", "kamerayı indir", "link bozuk", "link çalışmıyor", "açıklamaya link ekle", "panel bozuk", "menü çok karışık", "buton basmıyor", "yardım et bana", "yardım eden köpek videosu",
    "boşta duran köpek 20 saniye beklesin", "boşta bekleyen adam 10 saniye dursun", "kuş 5 ile 8 arası ötme", "horoz sabah 5 ile 6 arası ötmesin",
    "terk edilmiş makine odasında varillerin arkasına saklanan çocuk", "sunucu odasında neon ışıklar altında bir hacker", "çalışan kadın kaçıyor", "başka bir makine yapan mucit dede", "benim video kötü", "benim son videom neden az izlendi",
  ]) assert.equal(detectNaturalIntent(soz), null, soz);
});

test("açık emir kısayoldan geçmeyi sürdürür", () => {
  for (const [soz, komut] of [
    ["üret robot köpek", "/uret robot köpek"], ["video yap su altında şehir", "/uret su altında şehir"], ["üret silah ustası", "/uret silah ustası"], ["üret muz yiyen maymun", "/uret muz yiyen maymun"],
    ["üret kimsesiz çocuk", "/uret kimsesiz çocuk"], ["üret sonbahar ormanı", "/uret sonbahar ormanı"], ["senaryo yaz uzay gemisi", "/senaryo yaz uzay gemisi"], ["hikaye karlı dağda kurt", "/senaryo karlı dağda kurt"],
    ["ara hava nasıl", "/ara hava nasıl"], ["ara dondurma nasıl yapılır", "/ara dondurma nasıl yapılır"], ["ara tiktok komisyonu ne kadar", "/ara tiktok komisyonu ne kadar"], ["fikir defterini aç", "/fikir"], ["videoyu indir", "/link"], ["videonun linkini at", "/link"], ["link nerede", "/link"],
    ["menüyü aç", "/panel"], ["komut listesi", "/panel"], ["benim video nerede", "/sonvideolar"], ["çalışan pod var mı", "/podlar"], ["sunucu neden kapalı", "/podlar"], ["pod ne alemde", "/podlar"], ["yeni pod kur", "/yeni_pod"], ["podu kapat", "/kapat"], ["boşta 10 dakika kalsın", "/kapanma 600 sn"], ["iş bittikten sonra 2 dk dur", "/kapanma 120 sn"], ["23'ten 8'e kadar beni rahatsız etme", "/sessiz 23'ten 8'e kadar beni rahatsız etme"], ["gece 12 ile 8 arası sessiz ol", "/sessiz gece 12 ile 8 arası sessiz ol"], ["podu aç", "/ac"], ["saatlik kaç dolar", "/gpulist"], ["kaç dolar kaldı", "/bakiye"],
  ]) assert.equal(detectNaturalIntent(soz), komut, soz);
});

test("haftalık ve aylık özet karneyi açar, günlük özet yerinde kalır (49. paket)", () => {
  for (const soz of ["haftalık özet", "haftanın özeti", "haftalık rapor", "haftanın raporu"]) assert.equal(detectNaturalIntent(soz), "/karne", soz);
  for (const soz of ["aylık özet", "ayın özeti", "aylık rapor"]) assert.equal(detectNaturalIntent(soz), "/karne 30", soz);
  for (const soz of ["özet", "günlük özet"]) assert.equal(detectNaturalIntent(soz), "/ozet", soz);
  for (const soz of ["Ay'ın yüzeyinde yürüyen robotun özeti", "haftalık filmi hazırla"]) assert.notEqual(detectNaturalIntent(soz), "/karne 30", soz);
});

test("ekran kartının anlamını soran fiyat ekranına düşmez; fiyatını soran bakiyeye değil fiyata gider (71. paket)", () => {
  for (const soz of ["gpu nedir", "gpu ne", "GPU nedir?", "ekran kartı nedir", "gpu ne işe yarar", "gpu ne demek", "Hangi ekran kartı kullanıyorsun"]) assert.equal(detectNaturalIntent(soz), null, soz);
  for (const soz of ["gpu", "gpu fiyatları", "gpu ne kadar", "gpu kaç dolar", "fiyat ne"]) assert.equal(detectNaturalIntent(soz), "/gpulist", soz);
  for (const soz of ["kaç dolar kaldı", "bakiyem"]) assert.equal(detectNaturalIntent(soz), "/bakiye", soz);
});

test("\"bakayım\" sözünün konuşma dili bakiye ekranını açmaz (72. paket)", () => {
  for (const soz of ["söyle bakiyim", "göster bakiyim", "bi bakiyim", "at bakiyim videoyu", "videoya bakiyorum"]) assert.notEqual(detectNaturalIntent(soz), "/bakiye", soz);
  for (const soz of ["söyle bakiyim", "göster bakiyim"]) assert.equal(detectNaturalIntent(soz), null, soz);
  for (const soz of ["dolar kaç", "Dolar kaç?", "dolar ne kadar", "peki dolar kaç şu an", "1 dolar ne kadar"]) assert.equal(detectNaturalIntent(soz), null, soz); // kuru asistan söyler, Finans ekranı açılmaz
  for (const soz of ["kaç dolar kaldı", "kaç dolar var", "bakiye kaç dolar", "dolar", "bakiye ne kadar", "kaç para kaldı"]) assert.equal(detectNaturalIntent(soz), "/bakiye", soz);
  for (const soz of ["bakiyem kaç", "bakiyi göster", "bakiye", "bakiyemi söyle"]) assert.equal(detectNaturalIntent(soz), "/bakiye", soz);
});

test("vakti söylenen pod sözü düğme ekranını açmaz, hatırlatmaya gider; vakitsiz söz eskisi gibi kalır", () => {
  for (const soz of ["podu akşam kapat", "podu 1 saat sonra kapat", "yarın sabah podu aç", "podu saat 22 de kapat", "öğlen vds aç"]) assert.equal(detectNaturalIntent(soz), null, soz);
  for (const [soz, komut] of [["podu kapat fatura yazmasın", "/podlar"], ["podu aç sonra video üret", "/podlar"], ["podu kapat", "/kapat"], ["podu şimdi kapat", "/kapat"], ["tüm podları kapat", "/hepsinikapat"]]) assert.equal(detectNaturalIntent(soz), komut, soz);
});
