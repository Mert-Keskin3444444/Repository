// İlk kullanıldığında derlenen kalıplar (tembel.js): RegExp'in yerini tutar, hepsi derlenir, açılışta hiçbiri derlenmez.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { registerHooks } from "node:module";
import { test } from "node:test";

const KOK = new URL("../video/telegram/", import.meta.url);
const BENIM = ["cloudflare_worker.js", "mantik.js", "konu.js", "tarz.js", "gercekcilik.js", "anlasilir.js", "yontem.js", "taninan.js", "yazim.js", "soru.js", "deyim.js", "takim.js", "ilham.js", "hedef.js", "ceviri.js"];
registerHooks({
  load(url, baglam, sonraki) {
    const y = sonraki(url, baglam);
    if (!url.startsWith(KOK.href)) return y;
    const kod = String(y.source), adlar = [...kod.matchAll(/(?:^(?:export )?const |, )([\p{Lu}_\d]+) = /gmu)].map((m) => m[1]);
    return { ...y, source: `${kod}\nexport const __sabit = { ${[...new Set(adlar)].map((a) => `get ${a}() { return ${a}; }`).join(", ")} };\n` };
  },
});
const { K, birKez, derliKalip, kalipYaz, tembel } = await import(new URL("tembel.js", KOK));

test("tembel kalıp, RegExp gibi davranır", () => {
  const ciftler = [[K.gi`(el)(ma)?`, /(el)(ma)?/gi], [K.u`(?<!\p{L})gö[lz]`, /(?<!\p{L})gö[lz]/u], [K.duz`\s+`, /\s+/], [tembel(() => new RegExp("a(.)", "g")), /a(.)/g], [kalipYaz("^\\p{Lu}", "u"), /^\p{Lu}/u]];
  for (const [yeni, asil] of ciftler) for (const s of ["Elma elma el", "göz göl özgöl", "kar a yaz  a b", "", "Çam"]) {
    assert.equal(s.replace(yeni, (x, a) => `<${x}|${a}>`), s.replace(asil, (x, a) => `<${x}|${a}>`));
    assert.equal(s.replace(yeni, "$&$&"), s.replace(asil, "$&$&"));
    assert.deepEqual(s.match(yeni), s.match(asil));
    assert.deepEqual(s.split(yeni), s.split(asil));
    assert.equal(s.search(yeni), s.search(asil));
    yeni.lastIndex = asil.lastIndex = 0;
    assert.deepEqual([yeni.test(s), yeni.lastIndex, yeni.exec(s)], [asil.test(s), asil.lastIndex, asil.exec(s)]);
    yeni.lastIndex = asil.lastIndex = 0;
    if (asil.global) assert.deepEqual([...s.matchAll(yeni)], [...s.matchAll(asil)]), assert.equal(s.replaceAll(yeni, "-"), s.replaceAll(asil, "-"));
    assert.deepEqual([String(yeni), `${yeni}`, yeni.source, yeni.flags, yeni.global, yeni.unicode, JSON.stringify([yeni]), yeni instanceof RegExp], [String(asil), `${asil}`, asil.source, asil.flags, asil.global, asil.unicode, JSON.stringify([asil]), true]);
    assert.equal(String(new RegExp(yeni, "g")), String(new RegExp(asil, "g")));
  }
  let kez = 0;
  const liste = birKez(() => [++kez]);
  assert.equal(liste(), liste());
  assert.equal(kez, 1);
});

// 2 Ocak 2027, 21:00 denemesi: derlenen kalıplar bırakılmadığı için senaryo yazarı Cloudflare'in 128 MB'ını doldurup iki kez öldürüldü.
test("derlenen kalıplar belleği doldurmaz: payı aşınca eskiler bırakılır, sorulunca yeniden derlenir, yarım kalan arama kaldığı yerden sürer", () => {
  const { pay } = derliKalip(), yarim = K.g`o`, cok = Array.from({ length: 900 }, (_, i) => kalipYaz(`^x${i}(?:${"abc|".repeat(120)}son)$`, "u"));
  assert.ok(yarim.test("bol ot") && yarim.lastIndex === 2);
  for (const tur of [1, 2]) {
    for (const [i, k] of cok.entries()) {
      assert.ok(k.test(`x${i}son`) && !k.test(`x${i}so`), `${tur}. tur, ${i}`);
      assert.ok(derliKalip().boy <= pay);
    }
  }
  assert.ok(cok.filter((k) => k.asil).length < cok.length / 2 && cok.at(-1).asil);
  assert.deepEqual([yarim.lastIndex, yarim.test("bol ot"), yarim.lastIndex, yarim.test("bol ot")], [2, true, 5, false]);
  const ic = tembel(() => new RegExp(`(?:${cok[0].source})|${cok[1].source}`, "u")); // parçasını başka kalıptan alan
  assert.ok(ic.test("x1son") && !ic.test("x2son"));
});

test("botun açılışında senaryo dosyaları hiçbir kalıbı derlemez, sonra hepsi derlenir", async () => {
  // Açılış süresi bir saniyeyi geçen yayını Cloudflare geri çevirir (1 Ocak 2027).
  const Asil = globalThis.RegExp, erken = [];
  globalThis.RegExp = new Proxy(Asil, { construct(h, x) { const y = new Error().stack.split("\n")[2] || ""; if (BENIM.some((d) => y.includes(`/telegram/${d}`)) || y.includes("/tembel.js")) erken.push(`${y.trim()} ${String(x[0]).slice(0, 60)}`); return Reflect.construct(h, x, Asil); } });
  await import(new URL("cloudflare_worker.js", KOK));
  globalThis.RegExp = Asil;
  assert.deepEqual(erken, []);
  for (const d of BENIM) assert.doesNotMatch(readFileSync(new URL(d, KOK), "utf8"), /^(?:export )?const [\p{L}_]+ = (?:\/(?![/*])|new RegExp)/mu, `${d}: açılışta kurulan kalıp K.u\`...\` ya da tembel(() => new RegExp(...)) ile yazılır`);
  let sayi = 0;
  const gez = (x, d) => {
    if (x instanceof RegExp) return new RegExp(x.source, x.flags), sayi++;
    if (typeof x === "function") return String(x) === String(birKez(() => 0)) ? gez(x(), d) : 0;
    if (x && typeof x === "object" && d < 6) for (const y of x instanceof Map || x instanceof Set ? x : Object.values(x)) gez(y, d + 1);
    return 0;
  };
  for (const d of readdirSync(KOK).filter((x) => BENIM.includes(x))) {
    const { __sabit } = await import(new URL(d, KOK));
    for (const ad of Object.keys(__sabit)) {
      let x;
      try { x = __sabit[ad]; } catch { continue; }
      gez(x, 0);
    }
  }
  assert.ok(sayi > 5000, `${sayi} kalıp`);
});
