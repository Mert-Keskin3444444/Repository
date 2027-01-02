/**
 * İlk kullanıldığında derlenen kalıp. Cloudflare botu açarken en çok bir saniye işlemci verir; 1 Ocak 2027'de açılış 555 ms'ye çıkmış, yavaş
 * makinede yayın "Script startup exceeded CPU time limit" ile geri çevrilmişti. Bin dört yüz kalıbın çoğu o açılışta hiç sorulmaz.
 *
 * K.u`...`, K.i`...`, K.gi`...`: /.../u, /.../i, /.../gi ile aynı kalıptır. tembel(() => new RegExp(...)): parçalardan kurulan kalıp.
 * İkisi de RegExp gibi kullanılır: test, exec, replace, match, matchAll, split, source, flags, lastIndex. Yalnız dosya yüklenirken kurulan kalıplar içindir;
 * fonksiyonun içindeki /.../ zaten o satıra gelince derlenir.
 */
function Kalip(kur, kaynak, bayrak) { this.kur = kur; this.kaynak = kaynak; this.bayrak = bayrak; this.asil = null; this.son = 0; this.boy = 0; }
// Derlenen kalıp bellekte yer tutar (yazının bir harfi ~80 bayt): bir senaryo 2.400 kalıp derletip yığını 120 MB'a çıkarıyordu, Cloudflare'in sınırı 128 MB.
// 2 Ocak 2027, 21:00 denemesi: yazar iki kez yarıda öldürüldü, video çıkmadı. Toplam dolunca uzun süredir sorulmayan kalıplar bırakılır, gerekirse yeniden derlenir:
// yığın 78 MB, yazım yüzde on uzun. Sıradan bir mesaj bu payın yirmide birini bile doldurmaz.
const PAY = 200000, EK_YUK = 150;
let acik = [], dolu = 0, sira = 0;
function bosalt() {
  const eski = acik.sort((a, b) => b.son - a.son);
  acik = [], dolu = 0;
  for (const k of eski) {
    if (dolu < PAY / 2 || k.asil.lastIndex) acik.push(k), dolu += k.boy; // lastIndex: yazının ortasında kalmış arama baştan başlamasın
    else k.asil = null;
  }
}
function derlenmis(k) {
  k.son = ++sira;
  if (k.asil) return k.asil;
  const r = k.kur ? k.kur() : new RegExp(k.kaynak, k.bayrak);
  k.asil = r, k.boy = r.source.length + EK_YUK;
  acik.push(k), dolu += k.boy;
  if (dolu > PAY) bosalt();
  return r;
}
/** Bellekteki derlenmiş kalıplar: sayısı ve yazılarının toplam boyu. */
export const derliKalip = () => ({ sayi: acik.length, boy: dolu, pay: PAY });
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
