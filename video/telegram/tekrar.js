// Kanalın söz hafızası. Tek hikâyeye bakınca görünmeyen kusur: art arda videolar aynı kalıpla açılıp aynı kalıpla bitiyordu
// (yerelde yazılan 33 hikâyenin 22'sinde son söz "Aslında", 5'inde ilk söz "Köyün ..."). Son videoların sözleri yazara verilir, benzeyen yeniden yazdırılır.
export const SOZ_HAFIZASI = 12;
const YAZARA = 6; // istek Groq'un dakikalık 8000 token sınırına yakındır
// Kalıbı değil dili kuran sözcükler: tek başına tekrar sayılmaz. İlk beş harfle, kokler() gibi.
const BAGLAC = new Set(
  "her bir bu şu ve ya da de ki ile için gibi kadar daha en çok az ama fakat ancak yalnı sadec bile artık şimdi sonra önce hâlâ hala neden nasıl niye kim kimse hiç hiçbi şey şeyi şeyin tek tüm bütün kendi onu ona onun onlar beni bana sen siz biz var yok değil oldu olan olara olduğ olmuş etti eden mı mi mu mü yerin peki".split(" ")
);
const kokler = (x) => (String(x || "").toLocaleLowerCase("tr").match(/\p{L}+/gu) || []).map((k) => k.slice(0, 5));
const anlamli = (x, bilinen) => new Set(kokler(x).filter((k) => k.length > 2 && !BAGLAC.has(k) && !bilinen.has(k)));

/** Cümlenin tekrarladığı eski cümle: aynı iki sözcükle başlayan ya da konuda geçmeyen en az iki sözcüğü ortak olan. Yoksa "". */
export function benzeyen(cumle, eskiler, konu = "") {
  const bilinen = new Set(kokler(konu)); // dizinin kahramanı her bölümde aynıdır
  const [a, b] = kokler(cumle);
  const yeni = anlamli(cumle, bilinen);
  return (
    eskiler.find((e) => {
      const [c, d] = kokler(e);
      return (b && a === c && b === d && !(bilinen.has(a) && bilinen.has(b))) || [...anlamli(e, bilinen)].filter((k) => yeni.has(k)).length >= 2;
    }) || ""
  );
}

/** Aynı videonun iki sözü aynı bilgiyi mi veriyor? "Kardeşini yukarı çekmek yerine ipi buzun derinliklerine gömdü!" ... "Kardeşini yukarı
 *  çekmek yerine neden ipi aşağı gönderiyordu?": konudaki sözcükler de sayılır, izleyici için ikisi de tekrardır. */
export function ayniSoz(a, b) {
  const [x, y] = [a, b].map((c) => anlamli(c, new Set()));
  const ortak = [...x].filter((k) => y.has(k)).length;
  return ortak > 3 || (ortak === 3 && ortak / Math.min(x.size, y.size) >= 0.5);
}

/** İki cümle aynı sözcükleri aynı sırayla mı diziyor? "Kızının ilk adımlarını kutlamak için bu bisikleti bitirmeli miydi?" ... "Bu bisiklet,
 *  kızının ilk adımlarını kutlamak için yapılmıştı!": soru ile cevabı aynı eşyayı anabilir, ama dört anlamlı sözcüğü art arda yineleyemez. */
export function ayniDizi(a, b) {
  const [x, y] = [a, b].map(kokler);
  return x.some((_, i) =>
    y.some((_, j) => {
      let n = 0;
      while (x[i + n] && x[i + n] === y[j + n]) n++;
      return anlamli(x.slice(i, i + n).join(" "), new Set()).size > 3;
    })
  );
}

/** En az iki eski cümlede geçen, artık yıpranmış sözcükler (en yeni yazılışıyla). */
export function yipranan(eskiler) {
  const say = new Map();
  for (const e of eskiler) for (const k of anlamli(e, new Set())) say.set(k, (say.get(k) || 0) + 1);
  const yazilis = eskiler.join(" ").toLocaleLowerCase("tr").match(/\p{L}+/gu) || [];
  return [...say].filter(([, n]) => n >= 2).map(([k]) => yazilis.findLast((x) => x.slice(0, 5) === k));
}

/** Yazara giden uyarı. gecmis: [{ilk, son, baslik}], en yeni sonda. */
export function tekrarUyarisi(gecmis) {
  if (!gecmis.length) return "";
  const eskimis = ["ilk", "son", "baslik"].flatMap((alan) => yipranan(gecmis.map((x) => x[alan])));
  return (
    "Kanalın son videoları (yalnız kaçınmak için; izleyici bunları az önce izledi):\n" +
    gecmis.slice(-YAZARA).map((x) => `- ilk söz: "${x.ilk}" son söz: "${x.son}" başlık: "${x.baslik}"`).join("\n") +
    "\nİlk söz, son söz ve başlık bunların hiçbirine benzemesin: başka bir cümle kalıbı, başka sözcükler." +
    (eskimis.length ? ` Yıpranan sözcükler, konuda geçmiyorsa kullanma: ${[...new Set(eskimis)].slice(0, 20).join(", ")}.` : "") +
    "\n\n"
  );
}
