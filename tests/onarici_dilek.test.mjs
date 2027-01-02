// Mert'in küçük isteklerinde doğru yazılmış kod boşuna geri çevrilmemeli; tehlikeli kod yine geri çevrilmeli.
import assert from "node:assert/strict";
import test from "node:test";
import { beklenenGeldi, istekYap, kaybolan } from "../tools/onarim/gelistir.mjs";
import { dosyalariOku } from "../tools/onarim/is.mjs";
import { sozTekrari } from "../tools/onarim/kapi.mjs";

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
