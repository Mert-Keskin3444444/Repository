// Bilgi defteri: her soru kendi bilgisini bulur, iş isteyen söz ve hikâye bilgi almaz, defterdeki sayılar kodla aynıdır.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { VIDEO_AYAR } from "../video/telegram/ayar.js";
import { BILGI, bilgiBul, bilgiMetni, konuIstemi, konuOku, konuSorulur } from "../video/telegram/bilgi_defteri.js";
import { KART_SAAT } from "../video/telegram/runpod.js";
import { dizinKur } from "../video/telegram/soz_defteri.js";

const kaynak = (ad) => readFileSync(new URL(`../video/telegram/${ad}`, import.meta.url), "utf8");
const satiri = (soz) => BILGI.find(([sozler]) => sozler.split(" | ").some((s) => s.startsWith(soz)))[1];

test("defterdeki her söz kendi satırını bulur", () => {
  const ara = dizinKur(BILGI, 30);
  for (const [sozler, bilgi] of BILGI) for (const soz of sozler.split("|").map((s) => s.trim())) assert.equal(ara(soz, 1)[0]?.karsilik, bilgi, soz);
});

test("başka türlü sorulan soru da doğru bilgiyi bulur", () => {
  for (const [soru, soz] of [
    ["video nasıl yapılıyo baştan sona anlatsana", "video nasıl"], ["neden daha uzun video yapamıyoz 1 dakika olsa", "neden daha uzun"], ["eller niye bozuk çıkıyo sen napıyosun", "eller neden"],
    ["pod kapanınca videolar gidiyo mu", "pod kapanınca"], ["bizim videolar niye seedance gibi olmuyo", "neden seedance"], ["günde kaç video yükleyebiliyom", "günde kaç"],
    ["videonun başı niye önemli bu kadar", "videonun başı"], ["hatanı bulunca kodunu nasıl düzeltiyosun", "hatanı nasıl"], ["kodunda kuyruk nerde tutuluyo nasıl okuyosun", "kuyruk nerede"],
    ["niye para gidiyo pod kapalıyken", "pod saatlik"], ["kart yok diyo niye", "boş kart"], ["yapay zeka videoları yasaklanır mı", "yapay zeka videosu"], ["yuzler niye degisiyo sahnelerde", "yüzler neden"],
    ["youtube ne zaman para vercek bana", "youtube ne zaman"], ["tiktoka niye direk atamıyosun", "tiktok nasıl"], ["seri üretimle otopilot aynı şey mi", "otopilot ne"],
    ["altyazı niye kayık çıkıyo", "altyazı niye"], ["ses niye robot gibi çıkıyo", "ses niye robot"], ["ses niye kısık çıkıyo", "ses niye kısık"], ["noldu niye cevap vermiyosun", "yapay zeka yoğun"], ["niye geç cevap veriyosun", "yapay zeka yoğun"], ["yorumlara neden cevap vermiyosun", "yorumlara sen"], ["yedek alıyomusun sen", "yedek alıyor"], ["kendi sesimi eklesem olurmu", "kendi sesimi"], ["sessiz saat ne işe yarıyo", "sessiz saat"],
    ["disk parası niye yazıyo", "pod saatlik"], ["4k niye yok", "4k mı"], ["müzik nerden geliyo", "kendi müziğimi"], ["kendi sesimi kullanabilir miyim", "kendi sesimi"],
    ["internetten araştırabiliyo musun", "internete bak"], ["hava durumuna bakabilir misin", "internete bak"], ["haberleri biliyo musun", "internete bak"],
    ["videoyu sonradan düzeltebilir miyim", "bitmiş videoyu"], ["dizi yapabiliyo muyuz", "dizi nasıl"],
  ]) assert.equal(bilgiBul(soru)[0]?.karsilik, satiri(soz), soru);
});

test("kendini onarma sorusu, ona çok benzeyen video sorusuyla karışmaz", () => {
  for (const soz of ["sen kendini düzeltebiliyo musun nasıl yapıyosun", "kendi kendini düzeltiyo musun", "kendi kodunu nasıl onarıyosun", "kendini düzeltebilir misin"]) assert.equal(bilgiBul(soz)[0]?.karsilik, satiri("hatanı nasıl"), soz);
  for (const soz of ["videoyu düzeltebiliyo musun", "kedi videosunu düzeltebiliyo musun", "sesi düzeltebiliyo musun", "elleri nasıl düzeltiyosun", "sen kendi videonu nasıl düzeltiyosun"]) assert.notEqual(bilgiBul(soz)[0]?.karsilik, satiri("hatanı nasıl"), soz);
  assert.equal(bilgiMetni("kendini düzelt"), "");
  assert.notEqual(bilgiBul("kadın neden adama cevap vermiyor")[0]?.karsilik, satiri("yapay zeka yoğun"));
  for (const soz of ["yedek al", "4k yap", "4k olsun neden olmasın", "altyazıyı kapat", "sesi değiştir", "dizi yap", "müziği değiştir", "sessiz saati kapat", "yirmi saniye yatay video kalite 1080p"]) assert.equal(bilgiMetni(soz), "", soz); // iş isteyen söz bilgi almaz
});

test("iş isteyen söz, anlatılan hikâye ve durum sorusu bilgi almaz", () => {
  for (const soz of [
    "son videoyu sil", "ilk işi başa al", "kuyruktaki videoyu 20 saniye yap", "kaç param kaldı", "kuyrukta ne var", "pod açık mı", "2. sahnede kadının eli bozuk çıkmış", "yarın akşam 8de yayınla",
    "birincinin sesi kadın olsun", "son video kaç izlendi", "otopilotu aç", "bana yeni video fikri ver", "youtube bağlı mı", "bugün kaç video çıktı", "eller bozuk çıkmış yine", "bugün hava nasıl", "naber nasılsın",
    "yaşlı bir balıkçı neden denize küstüğünü torununa anlatıyor", "ormanda kaybolan bir çocuk ayı ile karşılaşıyor ve eve dönüyor", "bir adam pod gibi bir kapsülde uyanıyor nasıl çıkacağını bilmiyor",
  ]) assert.equal(bilgiMetni(soz), "", soz);
});

test("bilgi kısa ve sadedir, en çok iki tanesi eklenir", () => {
  for (const [, x] of BILGI) {
    assert.ok(x.length <= 620, `${x.length}: ${x.slice(0, 50)}`);
    assert.doesNotMatch(x, /\*\*|undefined|@|https?:|(?:^|\s)\/[a-z]/, x.slice(0, 50));
  }
  assert.ok(bilgiMetni("pod kapanınca videolar kaybolur mu").length < 1500);
});

test("defterdeki sayılar kodla aynıdır: kod değişince burası kırılır, bilgi de düzeltilir", () => {
  const sureler = Object.keys(VIDEO_AYAR.sure.degerler).map(Number), sayi = (ad, desen) => Number(kaynak(ad).match(desen)[1]);
  assert.match(satiri("neden daha uzun"), new RegExp(`en çok ${Math.max(...sureler)} saniye[\\s\\S]*en çok ${sayi("film.js", /EN_COK_SN = (\d+)/) / 60} dakikalık`));
  assert.ok(satiri("pod saatlik").includes(`${KART_SAAT} dolar`));
  assert.match(satiri("pod ne zaman kapanır"), new RegExp(`${sayi("kapanma.js", /VARSAYILAN_SN = (\d+)/)} saniye`));
  assert.match(satiri("pod kapanınca"), new RegExp(`${sayi("cizmeden.js", /const GUN = (\d+)/)} gün`));
  assert.match(satiri("kendi müziğimi"), new RegExp(`en çok ${sayi("muzigim.js", /EN_COK = (\d+)/)} müzik, dosya başına ${sayi("muzigim.js", /EN_BUYUK = (\d+)/)} MB`));
  assert.match(satiri("fikir defteri"), new RegExp(`En çok ${sayi("fikir.js", /(?:EN_COK|SINIR)\w* = (\d+)/)} fikir`));
  for (const n of ["500 abone", "1.000 abone", "3 milyon", "10 milyon", "20 milyon"]) assert.ok(satiri("youtube ne zaman para").includes(n), n);
});

test("yapay zekâya seçtirilen konu: numara satırına gider, anlaşılmayan yanıt bilgi sayılmaz", () => {
  const [{ content: liste }, soz] = konuIstemi("reels e nasıl atıcaz");
  assert.equal(soz.content, "reels e nasıl atıcaz");
  BILGI.forEach(([sozler, bilgi], i) => {
    assert.ok(liste.includes(`\n${i + 1}. ${sozler.split("|")[0].trim()}`), sozler);
    assert.equal(konuOku(`${i + 1}`)[0].karsilik, bilgi);
  });
  assert.equal(konuOku(" 2.")[0].karsilik, BILGI[1][1]);
  for (const c of ["0", "", null, "bilmiyorum", "999", "2027", "konu 4"]) assert.deepEqual(konuOku(c), [], String(c));
  assert.equal(konuIstemi("a")[0].content, liste, "uzun bölüm değişmez, önbellekten okunur");
  for (const s of ["reels e nasıl atıcaz", "adamların parmakları niye saçma oluyo", "gece telefon ötmesin diye ne var"]) assert.ok(konuSorulur(s), s);
  for (const s of ["altyazıyı kapatabilir misin", "podu açar mısın", "sırada ne varmış bi baksana kanka", "bugün hava nasıl olacak", "bu videonun müziği ne", "2. sahnede kolu niye yok", "son videoda niye köpek yok", "kedi videosu yap", "niye", "hikayede adam neden ağlıyor"]) assert.ok(!konuSorulur(s), s);
});
