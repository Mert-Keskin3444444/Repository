// Görünümler: sahne prompt'una giren cümle kare tarafının okuduğu biçimde mi, konu listesi bitmeden dönüyor mu.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { cizgiTohumu } from "../video/telegram/konu.js";
import { konusurMu } from "../video/telegram/konusma.js";
import { cizgiDunyasi, cizilenMi, dokuMaddesi, GRUPLAR, gorunumAnahtarlari, gorunumKurali, tarzAdaylari, TARZLAR, turler, TURLER, turuOlur, yabanciDoku, tarifDerisiz } from "../video/telegram/tarz.js";

const py = (ad) => readFileSync(new URL(`../video/${ad}`, import.meta.url), "utf8");

test("görünüm cümlesi tek cümledir, sahneye yer bırakır; çizilen dünyayı kare ve yayın tarafı da çizim sayar, gerçekçisini saymaz", () => {
  const cizimler = ["otonom_kareler.py", "otonom_yayin.py"].map((ad) => new RegExp(py(ad).match(/^CIZIM = re\.compile\(r"([^"]+)", re\.I\)/m)[1], "i"));
  for (const [k, t] of Object.entries(TARZLAR)) {
    assert.ok(t.gorsel.length <= 190 && !/[.!?]\s|\.$/.test(t.gorsel), k);
    assert.ok(Object.hasOwn(GRUPLAR, t.grup), k);
    for (const r of cizimler) assert.equal(r.test(t.gorsel), t.grup !== "gercek", k);
    assert.equal(cizilenMi(t), t.grup !== "gercek", k);
    // Malzemesi olan görünümde sahne tarifi fotoğraf gibi anlatılmaz
    assert.equal(gorunumKurali(t).includes("gerçek çekim DEĞİLDİR"), Boolean(t.malzeme) || cizilenMi(t), k);
    assert.equal(gorunumKurali(t).includes("tek tonludur"), Boolean(t.tekTon), k);
    if (t.malzeme) assert.ok(cizgiDunyasi(k) && !/photo|realistic|film grain|\blens\b/i.test(t.gorsel.replace("grainy vintage film", "")), k);
  }
  assert.equal(new Set(Object.values(TARZLAR).map((t) => t.ad)).size, Object.keys(TARZLAR).length); // işler tarzı adıyla da saklar
  assert.ok(!cizgiDunyasi(undefined) && !cizgiDunyasi("constructor"));
});

test("Rastgele'ye her seferinde başka tarzlar sunulur; hepsinin sırası gelir, Mert kendi konusunu yazdıysa tam liste gider", () => {
  const gorulen = new Set();
  for (let i = 0; i < 200; i++) {
    const l = tarzAdaylari((k) => k !== "korku");
    assert.deepEqual([l.length, l.filter(([, t]) => cizilenMi(t)).length], [14, 5]);
    l.forEach(([k]) => gorulen.add(k));
  }
  assert.deepEqual(Object.keys(TARZLAR).filter((k) => !gorulen.has(k)).sort(), ["fener", "korku"]);
  assert.equal(tarzAdaylari(() => true, TARZLAR, "piksel bir kedi").length, Object.keys(TARZLAR).length - 1);
  for (const [k, t] of Object.entries(TARZLAR)) assert.equal(gorunumAnahtarlari.includes(`"${k}"`), Boolean(t.malzeme), k);
});

test("türler: çizilen görünümde her konuya ayrı tür, türü belli tarzda hiç; seçilen tür belgesele girmez", () => {
  const l = turler(Array(5).fill("piksel"));
  assert.ok(new Set(l).size === 5 && l.every((k) => Object.hasOwn(TURLER, k)));
  assert.deepEqual(turler(["korku", "doga", "mini"]), ["", "", ""]);
  assert.deepEqual(turler(["korku", "doga"], "komedi"), ["komedi", ""]);
  assert.deepEqual(turler(["korku"], "constructor"), [""]);
  assert.ok(turuOlur("piksel") && !turuOlur("doga"));
});

test("çizgi dünyasının tohumları tükenmez ve tam cümledir; dudak oynatan model yalnız insan yüzlü tarzda çalışır", () => {
  const l = new Set(Array.from({ length: 400 }, cizgiTohumu));
  assert.ok(l.size > 350, String(l.size)); // altı bin anlamlı birleşimden 400 çekiliş; eskiden 13.824 birleşimin çoğu mantıksızdı
  for (const x of l) assert.match(x, /^\p{Lu}[^.]+, [^.]+(?:yor)\.$/u);
  const acik = { konusma: "acik" };
  assert.deepEqual(["sinematik", "anime", "pixar", "western"].map((k) => konusurMu(acik, k)), [true, true, true, true]);
  assert.deepEqual(["piksel", "kece", "golge", "doga"].map((k) => konusurMu(acik, k)), [false, false, false, false]);
});

test("çizilen dünyanın kare metninde gerçek çekimin dokusu kalmaz, kendi malzemesi kalır", () => {
  const [piksel, kece, film] = ["piksel", "kece", "sinematik"].map((k) => yabanciDoku(TARZLAR[k]));
  for (const x of ["The surface of the grey metal is covered in fine grit.", "shallow depth of field", "shot on a 35mm lens"]) assert.ok(piksel(x) && kece(x) && !film(x), x);
  for (const t of Object.values(TARZLAR).filter((x) => x.malzeme)) {
    for (const x of ["The boulder is covered with fine grit.", "The flat stone shows a rough texture.", "Small black scuffs mark the green metal."]) assert.ok(yabanciDoku(t)(x), `${t.ad}: ${x}`);
    assert.ok(!yabanciDoku(t)(`The texture of the ${t.malzeme} catches the light.`), t.ad);
  }
  assert.ok(!kece("The fibers of the felted vest catch the light.") && !piksel("It pushes the grey boulder toward the edge."));
  assert.ok(dokuMaddesi(TARZLAR.kece).includes("felted wool") && dokuMaddesi(TARZLAR.sinematik).includes("gözenek"));
});

test("malzemesi yazılmayan çizimde de gerçek deri ve film greni yoktur (74. paket)", () => {
  for (const k of ["pixar", "anime", "mini", "fener"]) {
    const yabanci = yabanciDoku(TARZLAR[k]);
    for (const x of ["Visible skin pores and fine facial hair are sharp under the light.", "eye-level, natural film grain", "Individual eyebrow hairs stand out."]) assert.ok(yabanci(x), `${k}: ${x}`);
    for (const x of ["The fabric ripples softly in his hands.", "The wood grain of the old table shows.", "His short hair is brushed back."]) assert.ok(!yabanci(x), `${k}: ${x}`);
    assert.match(dokuMaddesi(TARZLAR[k]), /yüz pürüzsüzdür/, k);
  }
  assert.ok(!yabanciDoku(TARZLAR.sinematik)("Visible skin pores on his cheek."));
});

test("çizilen görünümde kişinin tarifinden gerçek derinin gözeneği düşer, gerçek çekimde kalır (349. deneme)", () => {
  const p = { karakter: "A man in his mid 20s, lean build, young skin with visible pores, dark tired eyes", ikinci: { ad: "the girl", tarif: "a girl, pale skin with visible skin pores and fine facial hair, green eyes" }, ucuncu: null };
  for (const k of ["kagit", "pixar", "kil"]) {
    const y = tarifDerisiz(p, TARZLAR[k]);
    assert.equal(y.karakter, "A man in his mid 20s, lean build, young skin, dark tired eyes", k);
    assert.equal(y.ikinci.tarif, "a girl, pale skin, green eyes", k);
  }
  assert.equal(tarifDerisiz(p, TARZLAR.sinematik), p);
});
