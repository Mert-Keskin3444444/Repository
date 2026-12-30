// İstenen değişikliğin kodun neresinde olduğu: ekran kafeste açılır, onu yazan işlev bulunur; modelin yarım ya da yanlış yazdığı ad işi yakmaz.
import assert from "node:assert/strict";
import { test } from "node:test";
import { istekEkrani, istekYap, yerleriOku } from "../tools/onarim/gelistir.mjs";
import { ekranlariCek, kopyada } from "../tools/onarim/is.mjs";
import { ACIK } from "../tools/onarim/kapi.mjs";
import { ekranYerleri, islevler } from "../tools/onarim/kaynak.mjs";
import { saglam } from "./onarici_ornegi.mjs";

const yerler = ekranYerleri(saglam, await kopyada(saglam, (klasor) => ekranlariCek(klasor, true)));
const ekran = (komut) => yerler.find((x) => x.ekran === komut);

test("her ekranın kodu bulunur; değiştirilemeyen dosyanın ekranı kapalı sayılır", () => {
  for (const x of yerler) assert.ok(x.kapali ? !x.yazan.length || !ACIK(`${x.ekran.slice(1).split(" ")[0]}.js`) : x.yazan.length, x.ekran);
  for (const [komut, islev] of [["/kuyruk", "panel.js:kuyrukEkrani"], ["/istatistik", "panel.js:istatistikEkrani"], ["/dizi", "dizi.js:listeEkrani"], ["/gunler", "gunler.js:ekran"], ["/kazanc", "hedef.js:ekran"]]) assert.equal(ekran(komut).yazan[0], islev);
  for (const komut of ["/karne", "/takvim", "/otopilot", "/sosyal", "/key"]) assert.ok(ekran(komut).kapali, komut);
});

test("modelin yazdığı yer: dosyasız, yanlış dosyalı, yarım ad ya da ekranın komutu da anlaşılır", () => {
  const harita = islevler(saglam), oku = (m) => yerleriOku(m, harita, yerler).join(" ");
  for (const m of ["panel.js:kuyrukEkrani", "`kuyrukEkrani`", "/kuyruk", "ayar.js:kuyrukEkrani", "panel.js: kuyrukEkran"]) assert.equal(oku(`OKU: ${m}`), "panel.js:kuyrukEkrani", m);
  assert.equal(oku("OKU: panel.js:finansEkrani\nOKU: panel.js:isKarti"), "panel.js:finansEkrani panel.js:isKarti");
  for (const m of ["karne.js:ekran", "ekran", "panel.js"]) assert.equal(oku(`OKU: ${m}`), "", m); // birçok dosyada olan ad tahmin edilmez
});

test("isteğin sözünü ettiği ekran sözlerinden bulunur, belli değilse uydurulmaz", () => {
  for (const [istek, komut] of [
    ["kuyrukta toplam süre görünsün", "/kuyruk"], ["ana ekranda bugünkü harcama yazsın", "/panel"], ["geçmişte videonun kaç dakikada bittiği yazsın", "/gecmis"],
    ["bakiyenin kaç gün yeteceği yazsın", "/bakiye"], ["özel günlerde kaç gün kaldığı yazsın", "/gunler"], ["haftalık karnede en iyi gün yazsın", "/karne"], ["/rapor: dünkü abone farkı olsun", "/rapor"],
  ]) assert.equal(istekEkrani(istek, yerler)?.ekran, komut, istek);
  assert.equal(istekEkrani("daha güzel olsun", yerler), undefined);
});

test("model yeri yanlış yazınca iş bırakılmaz, ekranın kodu yine okunur; kapalı ekran için boşuna kod yazdırılmaz", async () => {
  const calis = async (istek, secim) => {
    const sorulan = [], sor = async (m) => (sorulan.push(m[1].content), sorulan.length === 1 ? { metin: secim } : { hata: "günlük hak doldu" });
    return { ...(await istekYap({ dosyalar: saglam, istek, sor, testler: async () => "" })), sorulan };
  };
  const s = await calis("istatistik ekranında ortalama izlenme yazsın", "OKU: istatistik.js:goster");
  assert.match(s.sorulan[0], /\/istatistik ".+" → panel\.js:istatistikEkrani[^]*\/karne ".+" → CLOSED/);
  assert.match(s.sorulan[1], /SOURCE:\n\/\/ panel\.js[^]*function istatistikEkrani\(/);
  const k = await calis("haftalık karnede en iyi gün yazsın", "OKU: karne.js:ekran");
  assert.deepEqual([k.durum, k.sorulan.length], ["birakildi", 1]);
  assert.match(k.not, /^\/karne ekranını kendim değiştiremem/);
  assert.match((await calis("daha güzel olsun", "OKU: bilmem")).not, /bulamadım/);
});
