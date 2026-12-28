import assert from "node:assert/strict";
import { test } from "node:test";
import { GERCEK_OLAYLAR, gercekBasamak, gercekOlay, olguyaUydur, siradakiOlaylar, uydurma } from "../video/telegram/gercek.js";
import { TARZLAR } from "../video/telegram/tarz.js";

test("her gerçek olay iki ayrı siteden doğrulanmış, beş bilgisi ve sonu ele vermeyen tek cümlelik konusu var", () => {
  for (const x of GERCEK_OLAYLAR) {
    assert.ok(new Set(x.kaynak.map((u) => new URL(u).hostname)).size >= 2, x.ad);
    assert.equal(x.olgular.length, 5, x.ad);
    assert.ok(TARZLAR[x.tarz]?.grup === "gercek" && x.tarz !== "doga" && x.donem, x.ad); // doğa belgeselinin kuralları hayvanın türünü anlatır, olayı değil
    const n = x.konu.split(/\s+/).length;
    assert.ok(n >= 12 && n <= 24 && x.konu.length <= 200 && /^[^.]+\.$/.test(x.konu), `${x.ad}: ${n} kelime`);
    assert.ok(!/\d/.test(x.konu + x.olgular.join(" ")), x.ad); // sayı seslendirilecek: yazıyla durur
    assert.equal(gercekOlay(x.konu), x);
    assert.deepEqual(x.olgular.filter((o) => uydurma(o, x)), []);
  }
  assert.equal(new Set(GERCEK_OLAYLAR.map((x) => x.konu)).size, GERCEK_OLAYLAR.length);
});

test("olgularda yazmayan sayı ve tırnaklı söz uydurmadır; bir kez, altından ve yüzünden değildir", () => {
  const o = GERCEK_OLAYLAR.find((x) => x.ad === "Bobbie");
  for (const x of ["Yedi ay yürüdü.", "1924 kışında döndü.", "Dört bin kilometre yürüdü.", '"Eve dön" dedi.']) assert.ok(uydurma(x, o), x);
  for (const x of ["Altı ay sonra kapıdaydı!", "Bir gün yola çıktı.", "Patisi yüzünden topalladı, köprünün altından geçti."]) assert.ok(!uydurma(x, o), x);
});

test("anlatılan olay listeden düşer, hepsi anlatılınca liste boş kalır", () => {
  const ilk = GERCEK_OLAYLAR[0].konu;
  assert.ok(!siradakiOlaylar((k) => k !== ilk, 99).some((x) => x.konu === ilk));
  assert.deepEqual(siradakiOlaylar(() => false, 5), []);
});

test("her sahne kendi bilgisini söyler: süsleyen söz bilginin kendisiyle değişir, bilgiyi anlatan söz kalır", () => {
  const o = GERCEK_OLAYLAR.find((x) => x.ad === "Bobbie");
  // Deneme yazımında köpeğin kaybolduğu ve eve vardığı hiç söylenmemişti.
  const yazilan = ["Bobbie karlı dağları aşarken sadece evini arıyordu!", "Ailesi onu aradı, bulamayınca evine üzgün döndü.", "Nehirleri, ovaları ve karlı dağları yalnız başına geçti.",
    "Yabancılar ona yemek verdi ama o yine yola koyuldu!", "Bobbie altı ay sonra ailesine kavuşmak için her şeyi yaptı."];
  assert.deepEqual(olguyaUydur(yazilan, o), [`${o.olgular[0]}.`, ...yazilan.slice(1, 4), `${o.olgular[4]}.`]);
  // İlk söz konu cümlesini anlatınca da kalır.
  const nek = GERCEK_OLAYLAR.find((x) => x.ad === "Nek Chand");
  const acilis = "Nek Chand bisikletine kırık tabaklar doldurup yasak ormana giriyordu!";
  assert.deepEqual(olguyaUydur([acilis, "Tek bir adamın sabrı, şehre en büyük hazineyi bıraktı."], nek), [acilis, `${nek.olgular[4]}.`]);
  // Kısa videoda ilk ve son bilgi kalır, uzun videoda araya giren sahnenin sözüne dokunulmaz.
  assert.deepEqual(olguyaUydur(["a", "b", "c"], o), [0, 2, 4].map((i) => `${o.olgular[i]}.`));
  assert.deepEqual(olguyaUydur(Array.from({ length: 9 }, () => "x"), o).map((x) => x !== "x"), [true, false, true, false, true, false, true, false, true]);
  assert.match(gercekBasamak(3, o), /1\. sahne: 1\. bilgi; 2\. sahne: 3\. bilgi; 3\. sahne: 5\. bilgi\./);
  for (const x of GERCEK_OLAYLAR) for (const y of x.olgular) assert.ok(y.split(/\s+/).length <= 12, `${x.ad}: ${y}`); // seslendirilince sahneye sığar
});
