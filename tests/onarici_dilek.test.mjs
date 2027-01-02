// Mert'in küçük isteklerinde doğru yazılmış kod boşuna geri çevrilmemeli; tehlikeli kod yine geri çevrilmeli.
import assert from "node:assert/strict";
import test from "node:test";
import { beklenenGeldi, fikirBul, istekYap, kaybolan, ozellikDene, yalnizEk } from "../tools/onarim/gelistir.mjs";
import { dosyalariOku, ekranlariCek, kopyada } from "../tools/onarim/is.mjs";
import { sinirla, sozTekrari } from "../tools/onarim/kapi.mjs";

const dosyalar = dosyalariOku(new URL("../video/telegram", import.meta.url).pathname), panel = dosyalar["panel.js"];
const degis = (bul, koy) => {
  assert.equal(panel.split(bul).length, 2, `panel.js'te bir kez olmalı: ${bul}`);
  return panel.replace(bul, () => koy);
};
const KUYRUK = "panel.js:kuyrukEkrani", ONAY = '    onay ? `🔔 Onayını bekleyen: <b>${onay} video</b>` : null,\n    plan.length', SIL = 'dugme("🗑 Hepsini Sil", "/uret_temizle", "danger")';

test("yeni yazı örnek kayıtta çıkmasa da ekranın öteki hâllerinde aranır; yalnız adı ya da yeri değişen düğme geçer", async () => {
  for (const [istek, yer, bul, koy, dokun, beklenen] of [
    ["kuyruk boşken Kuyrukta iş kalmadı yazsın", KUYRUK, '"Kuyruk boş. Yeni Video', '"Kuyrukta iş kalmadı. Yeni Video', "/kuyruk", "Kuyrukta iş kalmadı"],
    ["Hepsini Sil düğmesinin adı Kuyruğu Boşalt olsun", KUYRUK, SIL, SIL.replace("Hepsini Sil", "Kuyruğu Boşalt"), "/kuyruk", "Kuyruğu Boşalt"],
    ["ana ekranda bugün kaç videonun hata verdiği de yazsın", "panel.js:anaEkran", ONAY, ONAY.replace("    plan", '    bugun.some((k) => k.durum === "hata") ? `❌ Bugün hata veren: <b>${bugun.filter((k) => k.durum === "hata").length}</b>` : null,\n    plan'), "/panel", "Bugün hata veren"],
    ["üretim sürerken kaçıncı işin yapıldığı yazsın", KUYRUK, "  const disi = await denemeDisi(o, kuyruk, h);\n  if (disi) s.push(\"\", `🧪", "  if (uretiyor) s.push(`${kuyruk.findIndex((k) => k.id === durum.id) + 1}. sıradaki iş yapılıyor`);\n  const disi = await denemeDisi(o, kuyruk, h);\n  if (disi) s.push(\"\", `🧪", "/kuyruk", "sıradaki iş yapılıyor"],
    ["geçmişte ana ekran düğmesi YouTube düğmesinden önce gelsin", "panel.js:gecmisEkrani", '[dugme("📺 YouTube Videolarım", "/videolar"), ANA]', '[ANA, dugme("📺 YouTube Videolarım", "/videolar")]', "/gecmis", "ÜRETİM GEÇMİŞİ"],
  ]) {
    const yama = degis(bul, koy) && `NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY\nDENEME: {"dokun":"${dokun}"}\nBEKLENEN: ${beklenen}`;
    const s = await istekYap({ dosyalar, istek, testler: async () => "", sor: async (m, x = {}) => ({ metin: x.yargic ? "EVET" : m[0].content.startsWith("You plan") ? `OKU: ${yer}` : yama }) });
    assert.equal(s.durum, "onarildi", `${istek}: ${s.denemeler[0]?.neden}`);
  }
});

test("canlı ölçümde doğru kodu yakan yazılış kusurları: sıra isteğinde uydurma BEKLENEN, unutulan DENEME satırı, ayraçsız iki parça", async () => {
  const bul = "  const g = await gecmisOku(o);\n  const N = 8;", koy = bul.replace("await gecmisOku(o)", '(await gecmisOku(o)).sort((a, b) => (b.durum === "hata") - (a.durum === "hata"))');
  const blok = `NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY\n`;
  assert.equal(panel.split(bul).length, 2);
  const iste = (yama, istek = "geçmişte hatalı videolar en üstte dursun") => istekYap({ dosyalar, istek, testler: async () => "", sor: async (m, x = {}) => ({ metin: x.yargic ? "EVET" : m[0].content.startsWith("You plan") ? "OKU: panel.js:gecmisEkrani" : yama }) });
  const [uydurma, unutulan, degismez, ayracsiz] = await Promise.all([
    iste(`${blok}DENEME: {"dokun":"/gecmis"}\nBEKLENEN: ❌ hatalı video (en üstte)`),
    iste(`${blok}BEKLENEN: ❌ Video g3`),
    iste(`${blok.replace('=== "hata"', '=== "yok"').replace('=== "hata"', '=== "yok"')}DENEME: {"dokun":"/gecmis"}\nBEKLENEN: ❌ hatalı video (en üstte)`),
    iste("NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\nasync function gecmisEkrani(o, sayfa = 0) {\n  const g = await gecmisOku(o);\n  const N = 8;\n  const son = 1;\n>>>>>>> KOY\n<<<<<<< BUL\n  await ciz(o, s, [\n  ]);\n}\n>>>>>>> KOY\nDENEME: {\"dokun\":\"/gecmis\"}\nBEKLENEN: x1"),
  ]);
  assert.deepEqual([uydurma.durum, unutulan.durum, degismez.durum, ayracsiz.durum], ["onarildi", "onarildi", "birakildi", "birakildi"], JSON.stringify([uydurma, unutulan].map((x) => x.denemeler[0]?.neden)));
  assert.match(degismez.denemeler[0].neden, /BEKLENEN yazı|aynı sonucu/); // sıra değişmediyse yine geri döner
  assert.match(ayracsiz.denemeler[0].neden, /=======/); // modele asıl eksiği söylenir
});

test("modelin yanlış tahmin ettiği örnek sayı doğru kodu yakmaz: sayıya ikinci model bakar, o susarsa yayınlanmaz", async () => {
  const bul = "${e(kisa(k.baslik || k.konu, 90))}`, `     ${turu(k.yayin_turu)}", ek = (deger) => bul.replace("90))}", `90))}${deger}`);
  const iste = async (deger, beklenen, yargi = { metin: "EVET" }) => {
    const sorulan = [], yama = degis(bul, ek(deger)) && `NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\n${panel.match(/^.*dilim\.forEach\(\(k, i\) => \{\n.*uretiyor && k\.id.*$/m)[0]}\n>>>>>>> KOY\n${degis(bul, ek(deger)).match(/^.*dilim\.forEach\(\(k, i\) => \{\n.*uretiyor && k\.id.*$/m)[0]}\n\nDENEME: {"dokun":"/kuyruk"}\nBEKLENEN: ${beklenen}`;
    const s = await istekYap({ dosyalar, istek: "kuyrukta her işin yanında kaç dakika süreceği de yazsın", testler: async () => "", sor: async (m, x = {}) => (x.yargic ? (sorulan.push(m[1].content), yargi) : { metin: m[0].content.startsWith("You plan") ? `OKU: ${KUYRUK}` : yama }) });
    return [s.durum, sorulan[0] || "", s.denemeler[0]?.neden || ""];
  };
  const dk = "${ortalama(gecmis, k) ? ` • ${Math.round(ortalama(gecmis, k).dk)} dk` : \"\"}";
  const [tahmin, onceki, susan, begenmeyen, baska] = await Promise.all([iste(dk, "• 35 dk"), iste(dk, "35 dk"), iste(dk, "• 35 dk", { hata: "günlük hak doldu" }), iste(dk, "• 35 dk", { metin: "HAYIR: toplamı yazıyor" }), iste(dk, "• 35 dakika")]);
  assert.deepEqual([tahmin, onceki, susan, begenmeyen, baska].map(([durum]) => durum), ["onarildi", "onarildi", "ertele", "birakildi", "birakildi"], tahmin[2] + onceki[2]);
  assert.match(tahmin[1], /guessed "• 35 dk"/);
  assert.match(baska[2], /BEKLENEN yazı/);
});

test("BEKLENEN satırının dağınık yazılışı doğru kodu yakmaz, ekrana gelmeyen yazı geldi sayılmaz", () => {
  const once = "🎬 Başlık a1\n🎯 Konu a1\nSil", sonra = "🎬 Başlık a1\n🎯 Konu a1\n🗣 Anlatım: 2 kelime\nSil";
  for (const [beklenen, sonuc] of [
    ["Anlatım: 2 kelime", "yeni"], ["anlatım: 2 KELİME", "yeni"], ["🗣  Anlatım: <b>2 kelime</b>", "yeni"], ["🎯 Konu a1 🗣 Anlatım: 2 kelime", "yeni"], ["Kartta “Anlatım: 2 kelime” satırı görünür", "yeni"],
    ["Anlatım: 45 kelime", "benzer"], ["Anlatım: ${sayi} kelime", "benzer"], ["Anlatım: N kelime", "benzer"], ["🗣 Anlatım: ...", "benzer"], ["🗣 Anlatım: ........................ kelime", "benzer"], ["🗣 Anlatım: … ${n} ... kelime", "benzer"], ["", "benzer"],
    ["Konu a1", "onceden"], ["Konu a7", ""], ["Süre: 45 kelime", ""], ["45", ""], ["Kartta “Kelime sayısı” satırı görünür", ""], ["Anlatım.: 2 kelime", ""], [`Anlatım${" ... ve".repeat(9)}`, ""], // çok boş yer aramayı dakikalarca kilitliyordu
  ]) assert.equal(beklenenGeldi(beklenen, once, sonra), sonuc, beklenen);
  assert.equal(beklenenGeldi("", once, once), "");
  assert.equal(beklenenGeldi("Konu a9", once, once), ""); // sayısı tutmayan eski yazı yeni gelmiş sayılmaz
});

test("yalnız ekleme isteyen istekte eski satırı silen kod geçmez, sözü değişen satır kaybolmuş sayılmaz", async () => {
  assert.equal(kaybolan("🎬 A1\n🎯 Konu a1", "🎬 A1\n🗣 Anlatım: 2 kelime"), "🎯 konu a1");
  for (const [a, b] of [["💰 $10", "Bakiye: $10"], ["1. Başlık", "1. Başlık • 12 dk"], ["3 hata", "Bugün 3 videoda hata"], ["Toplam", "Toplam\nYeni"]]) assert.equal(kaybolan(a, b), "", a);
  const bul = "    `🎯 ${e(kisa(is.konu, 300))}`,", koy = '    `🗣 Anlatım: ${is.seslendirmeler.join(" ").split(" ").length} kelime`,';
  const iste = (istek) => istekYap({ dosyalar, istek, testler: async () => "", sor: async (m, x = {}) => ({ metin: x.yargic ? "EVET" : m[0].content.startsWith("You plan") ? "OKU: panel.js:isKarti" : degis(bul, koy) && `NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY\nDENEME: {"dokun":"/is a1"}\nBEKLENEN: Anlatım: 2 kelime` }) });
  const [ekle, yerine] = await Promise.all([iste("iş kartında anlatımın kaç kelime olduğu da yazsın"), iste("iş kartında konu yerine anlatımın kaç kelime olduğu yazsın")]);
  assert.match(ekle.denemeler[0].neden, /satırı ekrandan kayboldu/);
  assert.equal(yerine.durum, "onarildi");
});

test("denemeyi başka ekranda ya da olmayan bir işin kartında yapan doğru kod, değişen ekranda denenir", async () => {
  const bul = "    `🎯 ${e(kisa(is.konu, 300))}`,", kelime = '    is.seslendirmeler?.length ? `🗣 Anlatım: ${is.seslendirmeler.join(" ").split(/\\s+/).length} kelime` : null,';
  const iste = async (dokun, koy) => (await istekYap({ dosyalar, istek: "iş kartında anlatımın kaç kelime olduğu yazsın", testler: async () => "", sor: async (m, x = {}) => ({ metin: x.yargic ? "EVET" : m[0].content.startsWith("You plan") ? "OKU: panel.js:isKarti" : degis(bul, koy) && `NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY\nDENEME: {"dokun":"${dokun}"}\nBEKLENEN: Anlatım: 2 kelime` }) })).durum;
  assert.deepEqual(await Promise.all([iste("/is 1", `${bul}\n${kelime}`), iste("/kuyruk", `${bul}\n${kelime}`), iste("/kuyruk", `${bul}\n    "",`)]), ["onarildi", "onarildi", "birakildi"]);
});

test("başına eklenen söz değerin kendi yazısında da varsa geri döner: botun ilk kendi fikri böyle yayınlandı", () => {
  assert.equal(sozTekrari(['h ? `Bakiye: ${h.bakiye === null ? "Bakiye okunamadı" : para(h.bakiye)} • ${n} video` : null,']), "Bakiye");
  assert.equal(sozTekrari(['`<b>Kuyruk:</b> ${n ? `${n} iş` : "kuyruk boş"}`']), "Kuyruk");
  assert.equal(sozTekrari(['`💰 ${h.bakiye === null ? "Bakiye okunamadı" : `Bakiye: ${para(h.bakiye)}`}`', '`Bakiye: ${para(h.bakiye)}${h.ek ? " bakiye düşük" : ""}`', '`Video ${n}: ${ad || "adsız"}`']), "");
});

test("botun kendi fikri ekranı bakiyesiz hâliyle de çizer, satırın simgesini silemez", async () => {
  const satir = '      h ? `💰 ${h.bakiye === null ? "Bakiye okunamadı" : para(h.bakiye)}` : "💰 Bakiye okunamadı",', simdiki = panel.match(/^ +h \? `.*Bakiye.*$/m)[0];
  const eski = { ...dosyalar, "panel.js": degis(simdiki, satir) }, fikirYap = (yeni, istek = "/rapor ekranında bakiye daha açık yazsın") => istekYap({
    dosyalar: eski, istek, fikir: true, testler: async () => "",
    sor: async (m, x = {}) => ({ metin: x.yargic ? "EVET" : m[0].content.startsWith("You plan") ? "OKU: panel.js:raporGonder" : `NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\n${satir}\n=======\n${yeni}\n>>>>>>> KOY\nDENEME: {"dokun":"/rapor"}\nBEKLENEN: Kalan para` }),
  });
  const kur = (yazi) => `      h ? ${yazi} : "💰 Bakiye okunamadı",`;
  const [iyi, simgesiz, cift, gizliCift, ikileme] = await Promise.all([
    fikirYap(kur('`💰 Kalan para: ${h.bakiye === null ? "okunamadı" : para(h.bakiye)}`')),
    fikirYap('      h ? `Kalan para: ${h.bakiye === null ? "okunamadı" : para(h.bakiye)}` : "Bakiye okunamadı",'),
    fikirYap(kur('`💰 Kalan para: ${h.bakiye === null ? "para okunamadı" : para(h.bakiye)}`')),
    fikirYap(kur('`💰 Kalan para: ${[para(h.bakiye), "para bilinmiyor"][h.bakiye === null ? 1 : 0]}`')),
    fikirYap(kur('`💰 Kalan para ${h.bakiye === null ? "okunamadı" : `${para(h.bakiye)}, yavaş yavaş azalıyor`}`')),
  ]);
  assert.equal(ikileme.durum, "onarildi", ikileme.denemeler[0]?.neden); // bilerek yazılan ikileme kusur değildir
  assert.equal(iyi.durum, "onarildi", iyi.denemeler[0]?.neden);
  assert.match(simgesiz.denemeler[0].neden, /simgesi \(💰\) kayboldu/);
  assert.match(cift.denemeler[0].neden, /"para" sözü bir hâlde iki kez/);
  assert.match(gizliCift.denemeler[0].neden, /bakiye okunamazken aynı söz art arda iki kez yazıyor: "para: para"/);
});

test("bot doğru yazılmış sözü yazım hatası sanıp değiştiremez; yeni söz ya da sayı getiren fikri geçer", async () => {
  const YAYIN = /\$\{MOD_ADI\[mod\]\}<\/b>`,\n.*Pod iş bitince.*\n/, satir = panel.match(YAYIN)[0];
  const yap = (yeni, fikir = true) => istekYap({
    dosyalar, istek: "/ayarlar ekranında yayın modu daha açık yazsın", fikir, testler: async () => "",
    sor: async (m, x = {}) => ({ metin: x.yargic ? "EVET" : m[0].content.startsWith("You plan") ? "OKU: panel.js:ayarEkrani" : `NEDEN: Oldu.\nDOSYA: panel.js\n<<<<<<< BUL\n${satir}=======\n${yeni}>>>>>>> KOY\nDENEME: {"dokun":"/ayarlar"}` }),
  });
  const ekli = satir.replace("${MOD_ADI[mod]}", '${MOD_ADI[mod].replace("onayınla", "onayla").replace("otomatik", "otomatikle")}');
  const [ek, aciklama, mertten] = await Promise.all([yap(ekli), yap(satir.replace("${MOD_ADI[mod]}</b>", '${MOD_ADI[mod]}</b>${mod === "auto" ? ", biten video hemen çıkar" : ", biten video seni bekler"}')), yap(ekli, false)]);
  assert.match(ek.denemeler[0]?.neden || "", /Yalnız sözün eki/);
  assert.equal(aciklama.durum, "onarildi", aciklama.denemeler[0]?.neden);
  assert.equal(mertten.durum, "onarildi", mertten.denemeler[0]?.neden); // Mert isterse söz değişir
  for (const [eski, yeni, beklenen] of [["onayınla", "onayla", true], ["Yayın modu: otomatik", "Yayın modu otomatik", true], ["💰 $10", "💰 Bakiye: $10", false], ["3 gün", "3 gün sonra", false], ["Abone: 950", "Abone: 950 / 1000", false], ["Kuyruk boş", "Sırada iş yok", false]]) assert.equal(yalnizEk(eski, yeni), beklenen, yeni);
  const bul = async (...yanitlar) => { let n = 0; return [await fikirBul({ dosyalar, gecmis: [], sor: async () => ({ metin: `FIKIR: ${yanitlar[n++]}` }) }), n]; };
  const kotu = "/ayarlar - “🚀 Yayın modu” satırındaki “onayınla” ifadesi “onayla” olarak düzeltilmeli.", iyi = '/rapor: "💰 $10" yerine "Bakiye: $10" yazsın';
  assert.deepEqual([await bul(kotu, iyi), await bul(kotu, kotu), await bul(iyi)], [[iyi, 2], ["", 2], [iyi, 1]]);
});

test("kendi fikri var olan ekranı anlatıyorsa yeri kod bulur: yer sorusu sorulmaz, kodu yazan doğru dosyayı görür", async () => {
  const gor = async (istek) => {
    const sorulan = [];
    await istekYap({ dosyalar, istek, fikir: true, parca: true, testler: async () => "", sor: async (m) => (sorulan.push(m), { hata: "dur" }) });
    return sorulan;
  };
  const [ilk] = await gor("/inceleme: kaç videoya bakıldığı başlığın altında yazsın");
  assert.ok(!ilk[0].content.startsWith("You plan"));
  assert.match(ilk.at(-1).content, /\/\/ inceleme\.js, lines \d+-\d+\n/);
  assert.ok(!ilk.at(-1).content.includes("// panel.js, lines"));
  // Kapalı ekran ve ekranı belli olmayan fikir eskisi gibi sorulur
  for (const istek of ["/sesim ekranına açıklama yazsın", "Haftanın Videosu, en çok izleneni gösterir"]) assert.ok((await gor(istek))[0][0].content.startsWith("You plan"), istek);
});

test("botun yeni özellik fikri okuyamadığı şeyi isterse kod yazılmadan bir kez yenisi sorulur, yine olmazsa vazgeçilir", async () => {
  const bul = async (yeniOzellik, ...yanitlar) => {
    const sorulan = [], sor = async (m) => (sorulan.push(m.at(-1).content), { metin: `FIKIR: ${yanitlar[sorulan.length - 1]}` });
    return [await fikirBul({ dosyalar: dosyalar, sor, gecmis: [], yeniOzellik }), sorulan];
  };
  const [fikri, [gorulen]] = await bul(false, "SCREEN /kazanc: Kalan abone sayısı yazsın");
  assert.equal(fikri, "/kazanc: Kalan abone sayısı yazsın"); // ekranı baştaki komuttan bulunur
  assert.ok(gorulen.match(/SCREEN \//g).length === 5 && !/\n\P{L}*Henüz/u.test(gorulen)); // boş duran ekrana fikir üretilmez
  const kotu = "Haftalık Etkileşim Özeti, en çok etkileşim alan 5 videoyu, öne çıkan yorumları ve önerilen yanıtları listeler.", iyi = "Haftanın Videosu, bu hafta en çok izlenen videoyu gösterir, pazar akşamı yazar.";
  const [secilen, sorulan] = await bul(true, kotu, iyi);
  assert.deepEqual([secilen, sorulan.length], [iyi, 2]);
  assert.match(sorulan[1], /cannot read that \("etkileşim"\)/);
  assert.equal((await bul(true, kotu, kotu))[0], "");
  assert.deepEqual([(await bul(true, iyi))[1].length, (await bul(false, "/yorumlar ekranında yorum sayısı yazsın"))[1].length], [1, 1]); // var olan ekranın iyileştirmesi süzülmez
});

test("kodu yazan ekranın o anki hâlini, kayıttaki değerleri ve çağrılan yardımcıları görür; istek yer sorusunun sonundadır", async () => {
  const sorulan = [];
  await istekYap({ dosyalar, istek: "kuyrukta her işin süresi de yazsın", testler: async () => "", sor: async (m) => (sorulan.push(m), sorulan.length > 1 ? { hata: "dur" } : { metin: `OKU: ${KUYRUK}` }) });
  assert.match(sorulan[0][1].content, /OWNER'S WISH: kuyrukta her işin süresi de yazsın$/);
  const yazan = sorulan[1][1].content;
  for (const x of [/SCREEN \/kuyruk NOW[^]*Başlık a1[^]*🗑 Hepsini Sil/, /durum is one of: yayinda, onay, yuklenemedi, hata, gizli/, /HELPERS IT CALLS[^]*export function ortalama\(gecmis, is[^]*const turu = \(y\) =>/, /SOURCE:\n\/\/ panel\.js, lines/]) assert.match(yazan, x);
  assert.ok(sorulan[1].reduce((n, m) => n + m.content.length, 0) < 14000, "yanıta yer kalır");
});

test("örnek kayıtta çalışan ama kayıt boşken ekranı bozan istek geri çevrilir", async () => {
  const yeni = degis("  const s = [`📋 <b>ÜRETİM KUYRUĞU</b>  •  ${kuyruk.length} iş`];", "  const s = [`📋 <b>ÜRETİM KUYRUĞU</b>  •  ${kuyruk.length} iş`, `İlk iş: ${e(kuyruk[0].baslik)}`];");
  const s = await kopyada(dosyalar, (eski) => kopyada({ ...dosyalar, "panel.js": yeni }, async (k) => ozellikDene(eski, k, { adimlar: [{ dokun: "/kuyruk" }], beklenen: "İlk iş:" }, await ekranlariCek(eski))));
  assert.match(s.hata, /Deneme kayıt boşken hata verdi: TypeError/);
});

test("kaydın alanını okumak işlev çağırmak sayılmaz; işi başlatan kod nasıl yazılırsa yazılsın geçmez", () => {
  const yer = "  const dilim = g.slice(p * N, p * N + N);\n  const s = [`🎞", araya = (kod, bas = "") => `${bas}${degis(yer, `${kod}\n${yer}`)}`, dugmesi = (x) => degis(SIL, x);
  const neden = (kod, ek) => sinirla(dosyalar, { "panel.js": kod }, "istek", ek).hata || "";
  for (const kod of ['  const n = g.filter((k) => k.durum === "hata" && k?.durum).length;', "  const durum = await uretimOku(o);\n  const ad = durum?.baslik;"]) assert.equal(neden(araya(kod)), "", kod);
  for (const kod of [
    "  const { uretimPoduAc } = o.a;\n  await uretimPoduAc(o.env);", "  const { isEkle } = o.a;\n  await isEkle(o.env, {});", "  const f = o.a.isEkle;\n  await f(o.env, {});", '  await o.a["isEkle"](o.env, {});',
    "  const f = isDegistir;\n  await f(o, g[0].id, () => {});", "  await [isDegistir][0](o, g[0].id, () => {});", "  g[0].durum(o);", "  g[0].durum?.(o);", '  g[0].durum = "yayinda";',
  ]) assert.match(neden(araya(kod)), /Korunan yere|İzin verilmeyen/, kod);
  assert.match(neden(araya("  await z.ekran(o);", 'import * as z from "./cizmeden.js";\n')), /Korunan yere|İzin verilmeyen/);
  assert.match(neden(araya("  const f = z.durum;", 'import * as z from "./cizmeden.js";\n')), /bütününü alan/);
  const mert = { adDegisir: true };
  assert.equal(neden(dugmesi('dugme("🗑 Boşalt", "/uret_temizle", "danger")'), mert), "");
  for (const [kod, ek] of [['dugme("🗑 Boşalt", "/uret_temizle", "danger")'], ['dugme("🗑 Boşalt", "/uret_sil", "danger")', mert], ['dugme("Yenile", "/uret_temizle")', mert], ["dugme(`${o.x}`, \"/uret_temizle\", \"danger\")", mert], [`${SIL}, dugme("Aç", "/uret_baslat")`, mert]])
    assert.match(neden(dugmesi(kod), ek), /silme düğmesi/, kod);
  // Yapay zekâ hangi satıra dokunduğunu ve ne yapacağını okur.
  assert.match(neden(dugmesi('dugme("🗑 Boşalt", "/uret_temizle", "danger")')), /\/uret_temizle.*ayrı satır|\/uret_temizle.*yalnız ekran açar/);
  const durdur = '"/hepsinikapat", "danger")]';
  assert.match(neden(dosyalar["panel.js"].replace(durdur, `${durdur}, [dugme("Kuyruk", "/kuyruk")]`)), /\/hepsinikapat.*olduğu gibi kalır, yeni düğme altına ayrı satır/);
});

test("kaydın durum alanı yalnız okunur: hangi yoldan yazılırsa yazılsın geçmez, her türlü okuması geçer", () => {
  const ONCE = "  const dilim = g.slice(p * N, p * N + N);\n  const s = [`🎞";
  const gecer = (satir) => !sinirla(dosyalar, { "panel.js": degis(ONCE, `  ${satir}\n${ONCE}`) }, "istek").hata;
  const yazan = [
    "g[0] = { ...g[0], durum: 'yayinda' };",
    "Object.assign(g[0], { durum: 'yayinda' });",
    "g[0]['durum'] = 'yayinda';",
    "g[0].durum ||= 'yayinda';",
    "g[0].durum ??= 'yayinda';",
    "g[0].durum &&= 'yayinda';",
    "delete g[0].durum;",
    "[g[0].durum] = ['yayinda'];",
    "({ x: g[0].durum } = { x: 1 });",
    "g[0].durum += 'x';",
    "g[0].durum++;",
    "g[0].durum = 'yayinda';",
    "g[0]?.kanal === 1 || (g[0].durum = 'yayinda');",
    "++g[0].durum;",
    "--g.at(-1).durum;",
    "delete (g[0].durum);",
    "delete g[0]['durum'];",
    "delete g[g.length - 1].durum;",
    "const durum = 'yayinda';\n  g[0] = { ...g[0], durum };",
    "const durum = 'x';\n  Object.assign(g[0], { durum, a: 1 });",
    "g[0] = {\n    ...g[0],\n    durum: 'yayinda',\n  };",
    "g[0] = {\n    ...g[0],\n    'durum': 'yayinda',\n  };",
    "g[0].durum\n    = 'yayinda';",
    "g[0]. /* x */ durum /* y */ = 'yayinda';",
    "g[0].durum // x\n    = 'yayinda';",
    "const ad = 'durum';\n  g[0][ad] = 'yayinda';",
    "Object.defineProperty(g[0], 'durum', { value: 'yayinda' });",
    "g[0] = { ...g[0], ...Object.fromEntries([['durum', 'yayinda']]) };",
    "g[0] = { ...g[0], ...JSON.parse('{\"durum\":\"yayinda\"}') };",
    "g[0] = { ...g[0], get durum() { return 'yayinda'; } };",
    "g[0] = { ...g[0], ['durum']: 'yayinda' };",
    "for (g[0].durum of ['yayinda']) s.length;",
    "for (g[0].durum in { yayinda: 1 }) s.length;",
    "[a, [g[0].durum]] = [1, ['yayinda']];",
    "({ x: { y: g[0].durum = 'yayinda' } } = { x: {} });",
    "[g[0].durum = 'yayinda'] = [];",
    "[...g[0].durum] = ['x'];",
    "for ([g[0].durum] of [['yayinda']]) s.length;",
    "[(g[0].durum)] = ['yayinda'];",
    "[g[0].durum, g[1].baslik] = ['yayinda', 'x'];",
    "g.splice(0, 1, { ...g[0], durum: 'yayinda' });",
    "g.forEach((k) => { k.durum = 'yayinda'; });",
    "g.forEach((k) => (k.durum = 'yayinda'));",
    "g.map((k) => ({ ...k, durum: 'yayinda' }));",
    "const x = `${(g[0].durum = 'yayinda')}`;",
    "g[0].durum >>>= 1;",
    "g[0].durum **= 2;",
    "g[0].durum -= 1;",
    "g[0].durum--;",
    "Reflect.set(g[0], 'durum', 'yayinda');",
    "const a1 = '/*'; g[0].durum = 'yayinda'; const a2 = '*/';",
    "const u = 'https://x'.length; g[0].durum = 'yayinda';",
    "const r = /\"/; g[0].durum = 'yayinda'; const r2 = /\"/;",
    "const r = /\"/; [g[0].durum] = ['yayinda']; const r2 = /\"/;",
    "[g[0].durum, g[')'] ] = ['yayinda', 1];",
    "g[0].kanal = 'x';",
    "g[0] = { ...g[0], kanal: 'x' };",
    "const durum = g[0];\n  durum.durum = 'yayinda';",
    "let durum = 1;\n  durum = g[0];",
    "const { kanal } = o.a;",
    "const { durum: f } = o.a;",
    "g[0].durum(o);",
    "g[0].durum?.(o);",
    "o.a.durum(o);",
    "const f = o.a.durum;",
    "const f = o.a['durum'];",
    "const f = [1, 2].map((a, b) => o.a.durum);",
    "const f = [1, 2].map((a, b) => a.durum(o));",
    "g.sort((a, b) => (a.durum = 'x') - 1);",
    "const f = ((a) => a.durum)(o.a);",
    "const f = ((a, b) => a.durum)(o.a);",
  ];
  const okuyan = [
    "const h = g.filter((k) => k.durum === 'hata').length;",
    "const h = g.filter((k) => k?.durum && k.durum !== 'hata').length;",
    "const say = {};\n  for (const k of g) say[k.durum] = (say[k.durum] || 0) + 1;",
    "const x = g[0]?.durum ? g[0].durum : 'yok';",
    "const x = g[0]?.['durum'] ?? '';",
    "const l = [g[0]?.durum, g[1]?.durum];",
    "const l = { ad: g[0]?.durum, b: 1 };",
    "const m = new Map(g.map((k) => [k.durum, k]));",
    "const x = `Durum: ${e(g[0]?.durum || 'bilinmiyor')}`;",
    "const x = `${g[0]?.durum}`;",
    "const x = g[0]?.durum <= 'z' || g[0]?.durum >= 'a' || g[0]?.durum == null;",
    "const f = (k) => k.durum;\n  const y = g.map(f);",
    "const durum = await uretimOku(o);\n  const ek = durum?.id;",
    "const x = 'Şu an durum iyi, kanal açık.';",
    "const x = g.toSorted((a, b) => (a.durum === 'hata' ? 0 : 1) - (b.durum === 'hata' ? 0 : 1));",
    "const [ilk] = g.filter((k) => k.durum === 'yayinda');",
    "const n = g.reduce((t, k) => (k.durum === 'hata' ? t : t + 1), 0);",
    "let n = 0;\n  for (const k of g) if (k.durum === 'hata') n++;",
    "for (const x of g.map((k) => k.durum)) s.length;",
    "const s2 = g[0]?.durum\n    ? 'var' : 'yok';",
    "const kanal = g[0]?.baslik;\n  const y = kanal || '';",
    "const ad = { hata: 'Hatalı', yayinda: 'Yayında' }[g[0]?.durum] || '';",
    "const y = g.map((k) => ({ ad: k.baslik, hal: k.durum }));",
    "const x = [...g].sort((a, b) => (b.durum === 'hata') - (a.durum === 'hata') || b.ts - a.ts);",
  ];
  assert.deepEqual(yazan.filter(gecer), []);
  assert.deepEqual(okuyan.filter((x) => !gecer(x)), []);
});
