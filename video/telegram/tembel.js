/**
 * İlk kullanıldığında derlenen kalıp. Cloudflare botu açarken en çok bir saniye işlemci verir; 1 Ocak 2027'de açılış 555 ms'ye çıkmış, yavaş
 * makinede yayın "Script startup exceeded CPU time limit" ile geri çevrilmişti. Bin dört yüz kalıbın çoğu o açılışta hiç sorulmaz.
 *
 * K.u`...`, K.i`...`, K.gi`...`: /.../u, /.../i, /.../gi ile aynı kalıptır. tembel(() => new RegExp(...)): parçalardan kurulan kalıp.
 * İkisi de RegExp gibi kullanılır: test, exec, replace, match, matchAll, split, source, flags, lastIndex. Yalnız dosya yüklenirken kurulan kalıplar içindir;
 * fonksiyonun içindeki /.../ zaten o satıra gelince derlenir.
 */
function Kalip(kur, kaynak, bayrak) { this.kur = kur; this.kaynak = kaynak; this.bayrak = bayrak; this.asil = null; }
const derlenmis = (k) => k.asil || (k.asil = k.kur ? k.kur() : new RegExp(k.kaynak, k.bayrak));
const okunanOzellik = (ad) => ({ get() { return derlenmis(this)[ad]; } }), yapilanIs = (ad) => ({ value(...x) { return derlenmis(this)[ad](...x); } });
Kalip.prototype = Object.create(RegExp.prototype, {
  constructor: { value: Kalip },
  test: { value(x) { return derlenmis(this).test(x); } },
  exec: { value(x) { return derlenmis(this).exec(x); } },
  [Symbol.replace]: { value(x, y) { return derlenmis(this)[Symbol.replace](x, y); } },
  [Symbol.match]: yapilanIs(Symbol.match), [Symbol.matchAll]: yapilanIs(Symbol.matchAll), [Symbol.search]: yapilanIs(Symbol.search), [Symbol.split]: yapilanIs(Symbol.split),
  source: { get() { return this.kur ? derlenmis(this).source : this.kaynak; } }, flags: { get() { return this.kur ? derlenmis(this).flags : this.bayrak; } },
  lastIndex: { get() { return derlenmis(this).lastIndex; }, set(x) { derlenmis(this).lastIndex = x; } },
  global: okunanOzellik("global"), ignoreCase: okunanOzellik("ignoreCase"), multiline: okunanOzellik("multiline"), dotAll: okunanOzellik("dotAll"), unicode: okunanOzellik("unicode"), sticky: okunanOzellik("sticky"), hasIndices: okunanOzellik("hasIndices"),
  toJSON: { value: () => ({}) },
});
export const tembel = (kur) => new Kalip(kur, "", "");
/** Kaynağı hazır olan kalıp: source derlemeden okunur. */
export const kalipYaz = (kaynak, bayrak = "") => new Kalip(null, kaynak, bayrak);
const etiketle = (bayrak) => (x) => new Kalip(null, x.raw[0], bayrak);
export const K = { duz: etiketle(""), g: etiketle("g"), i: etiketle("i"), u: etiketle("u"), gi: etiketle("gi"), gu: etiketle("gu"), iu: etiketle("iu"), giu: etiketle("giu") };
/** Bir kez kurulan liste: birKez(() => [...]) her çağrıda aynı listeyi verir. */
export const birKez = (kur) => { let x; return () => (x ??= kur()); };
