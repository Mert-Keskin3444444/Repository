// Ekran çizen işlevin elden gelen listeyi ya da kaydı yerinde değiştirip değiştirmediğine bakar (kapi.mjs ekranDisi).
// Satıra desenle bakmak yetmez: araya konan yorum, parçadan kurulan ad ve dağıtarak atama deseni atlatıyordu. Kod önce yorumundan ve yazısından arındırılır, sonra ayraçlar eşlenir.

const bosalt = (s) => s.replace(/[^\n]/g, " ");
const ONCE_IFADE = /(?:[(,=:[!&|?{};+\-*%~^<>]|(?<![\w$.])(?:return|typeof|case|in|of|do|else|void|delete|await|yield|throw)) ?$/;
const BELIRSIZ = "\u0001"; // "}" sonrasındaki "/": bölme mi düzenli ifade mi belli değil
/** Yorumu ve yazısı boşluğa çevrilmiş kod; yerler kaymaz. Şablon yazının ${...} içi koddur, kalır. */
export function yalin(kod) {
  const c = [], sablon = [], parantez = [];
  let i = 0, onceki = ";", kosulSonu = false; // onceki: son birkaç anlamlı harf
  const koy = (son, metin = bosalt(kod.slice(i, son))) => {
    c.push(metin), (i = son);
    onceki = metin.trim() ? `${onceki}${metin.length > 1 ? metin.trim().at(-1) : metin}`.slice(-14) : onceki.endsWith(" ") ? onceki : `${onceki} `;
  };
  const sablonYazisi = () => {
    let j = i;
    while (j < kod.length && kod[j] !== "`" && !(kod[j] === "$" && kod[j + 1] === "{")) j += kod[j] === "\\" ? 2 : 1;
    koy(j);
    if (kod[i] === "$") sablon.push(0), koy(i + 2, " {");
    else koy(i + 1, "`");
  };
  while (i < kod.length) {
    const x = kod[i], iki = kod.slice(i, i + 2);
    if (iki === "//") koy(kod.indexOf("\n", i) < 0 ? kod.length : kod.indexOf("\n", i));
    else if (iki === "/*") koy(kod.indexOf("*/", i + 2) < 0 ? kod.length : kod.indexOf("*/", i + 2) + 2);
    else if (x === '"' || x === "'") {
      let j = i + 1;
      while (j < kod.length && kod[j] !== x && kod[j] !== "\n") j += kod[j] === "\\" ? 2 : 1;
      koy(j + 1, `${x}${bosalt(kod.slice(i + 1, j))}${x}`);
    } else if (x === "`") koy(i + 1, "`"), sablonYazisi();
    else if (x === "/" && (ONCE_IFADE.test(onceki) || (kosulSonu && /\) ?$/.test(onceki)))) {
      let j = i + 1;
      for (let kume = false; j < kod.length && kod[j] !== "\n" && (kume || kod[j] !== "/"); j++) kod[j] === "\\" ? j++ : (kume = kod[j] === "[" || (kume && kod[j] !== "]"));
      koy(j + 1, `"${bosalt(kod.slice(i + 1, j))}"`);
    } else if (x === "/" && /\} ?$/.test(onceki)) koy(i + 1, BELIRSIZ);
    else if (x === "}" && sablon.at(-1) === 0) sablon.pop(), koy(i + 1, "}"), sablonYazisi();
    else {
      if (x === "(") parantez.push(/(?<![\w$.])(?:if|while|for|with) ?$/.test(onceki));
      if (x === ")") kosulSonu = Boolean(parantez.pop());
      if (sablon.length) sablon[sablon.length - 1] += x === "{" ? 1 : x === "}" ? -1 : 0;
      koy(i + 1, x);
    }
  }
  return c.join("");
}

const AC = { ")": "(", "]": "[", "}": "{" };
/** Her ayracın eşinin yeri. */
function esler(c) {
  const es = new Map(), acik = [];
  for (let i = 0; i < c.length; i++) {
    if ("([{".includes(c[i])) acik.push(i);
    else if (AC[c[i]] && c[acik.at(-1)] === AC[c[i]]) es.set(i, acik.at(-1)).set(acik.pop(), i);
  }
  return es;
}
const YERINDE = "copyWithin|fill|pop|push|reverse|shift|sort|splice|unshift";
const KOPYA = /\.\s*(?:map|filter|slice|flatMap|flat|concat|split|toSorted|toReversed)\s*$/, BILDIRIM = /(?<![\w$.])(?:const|let|var)\s*$/;
const DEYIM = /(?<![\w$.])(?:return|of|in|case|typeof|await|yield|else|do|void|delete|throw|const|let|var)\s*$/;

/** Elden ele gezen bir listeyi, kaydı ya da ortak bir nesneyi yerinde değiştiren yerler. İşlevin kendi açtığı liste (const s = [...]) ve yeni kopya ([...x].sort) sayılmaz. */
export function yerindeDegisen(kod) {
  const c = yalin(kod), es = esler(c), bulunan = [];
  const once = (i) => c.slice(0, i).trimEnd(), sonra = (i) => c.slice(i).trimStart();
  const yaz = (i, son = i) => bulunan.push(c.slice(Math.max(0, i - 24), son + 12).replace(/\s+/g, " ").trim());
  // Üye mi (x[0], f()[0]) yoksa yeni liste mi ([a, b])?
  const uye = (ac) => /[\w$)\]"'`}]$|\?\.$/.test(once(ac)) && !DEYIM.test(c.slice(0, ac)) && !/=>\s*\{[^{}]*\}\s*$/.test(once(ac));

  // Adı kaç yerde bağlanıyor: const, işlevin eline verilenler, catch. Birden çoksa hangisi olduğu belli değildir.
  const yerler = [];
  for (const m of c.matchAll(/(?<![\w$.])(?:const|let|var)\s+/g)) {
    const b = m.index + m[0].length;
    yerler.push(es.has(b) ? c.slice(b, es.get(b)) : c.slice(b).match(/^[\w$]*/)[0]);
  }
  for (const m of c.matchAll(/([\w$]+)\s*=>|(?<![\w$.])(?:function\*?|class)\s+([\w$]+)|,\s*([\w$]+)\s*=(?![=>])/g)) yerler.push(m[1] || m[2] || m[3]);
  for (const [ac, kapa] of es) {
    if (c[ac] !== "(" || kapa < ac) continue;
    if (/^=>|^\{/.test(sonra(kapa + 1)) && !/(?<![\w$.])(?:if|while|for|switch|with)$/.test(once(ac))) yerler.push(c.slice(ac, kapa));
  }
  const baglanan = (ad) => yerler.reduce((t, y) => t + [...y.matchAll(/[\w$]+/g)].filter((m) => m[0] === ad).length, 0);
  const kendi = new Set([...c.matchAll(/(?<![\w$.])const\s+([\w$]+)\s*=\s*\[/g)].filter((m) => /^[;,]/.test(sonra((es.get(m.index + m[0].length - 1) ?? c.length) + 1)) && baglanan(m[1]) === 1).map((m) => m[1]));

  for (const m of c.matchAll(new RegExp(String.raw`(?<![\w$])(?:${YERINDE})(?![\w$])`, "g"))) {
    const sahibi = once(m.index).match(/^([^]*?)\s*\??\.$/)?.[1]?.trimEnd(), son = sahibi?.length - 1;
    const ad = sahibi?.match(/(?<![\w$.]|\.\s*)[\w$]+$/)?.[0], ac = es.get(son);
    const yeni = ac !== undefined && (sahibi[son] === ")" ? KOPYA.test(c.slice(0, ac)) : sahibi[son] === "]" && !uye(ac) && /^\s*\.\.\./.test(c.slice(ac + 1)));
    if (sahibi === undefined || c[m.index + m[0].length] !== "(" || !(ad ? kendi.has(ad) : yeni)) yaz(m.index, m.index + m[0].length);
  }
  // Atama: solunda yalnız yeni bir ad ya da işlevin kendi değişkeni durabilir.
  for (const m of c.matchAll(/(?<![=!<>+\-*/%&|^?])(?:\*\*|<<|>>>?|&&|\|\||\?\?|[-+*/%&|^])?=(?![=>])/g)) {
    const sol = once(m.index), ad = sol.match(/[\w$]+$/)?.[0];
    if (ad ? /\.\s*[\w$]+$/.test(sol) || Object.hasOwn(globalThis, ad) : !(/[\]}]$/.test(sol) && BILDIRIM.test(c.slice(0, es.get(sol.length - 1))))) yaz(m.index);
  }
  for (const m of c.matchAll(/\+\+|--/g)) if (!/(?<![\w$.]|\.\s*)[\w$]+$/.test(once(m.index)) && !/^[\w$]+(?!\s*[\w$.?[(])/.test(sonra(m.index + 2))) yaz(m.index, m.index + 2);
  // Hesaplanan adla çağrı: x[ad](3); parçadan kurulan ad: x[["pu", "sh"].join("")].
  for (const [ac, kapa] of es) if (c[ac] === "[" && kapa > ac && uye(ac) && (/^(?:\?\.\s*)?[(`]/.test(sonra(kapa + 1)) || /\b(?:join|concat|fromCharCode)\b|`/.test(c.slice(ac, kapa)))) yaz(ac, kapa);
  for (const m of c.matchAll(/\u0001|(?<![\w$.])new\s+Promise(?![\w$])|(?<![\w$.])(?:delete|Reflect|Proxy|with|eval|globalThis)(?![\w$])|\.\s*(?:call|apply|bind|prototype|constructor|__\w+)(?![\w$])|(?<![\w$.])Object(?!\s*\.\s*(?:keys|values|entries|fromEntries|hasOwn)\s*\()|(?<![\w$.])for\s*(?:await\s*)?\(\s*(?!const\b|let\b)/g)) yaz(m.index, m.index + m[0].length);
  return bulunan;
}
