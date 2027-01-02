// Bilinen hata türlerini yapay zekâya sormadan onaran ustalık: hatanın satır ve sütunundan bozuk ifadeyi bulur, bu kodda aynı alanın başka yerde nasıl
// korunduğuna bakar, olası küçük düzeltmeleri sıraya dizer. Hangisinin gerçekten kapattığına is.mjs kaseti oynatarak karar verir; burada hiçbir şey denenmez.
// Hakkı bitmez, uydurmaz, aynı hatada hep aynı sonucu verir. Bulamazsa ya da düzeltmesi ekranda boş yer bırakıyorsa iş yapay zekâya kalır.
import { calisanlar, yazanIslevler } from "./kaynak.mjs";
import { izi } from "./istem.mjs";
import { ACIK, bildirimler, KENDI_DOSYA } from "./kapi.mjs";
import { ornekDis, ornekKayit } from "./ornek.mjs";

/** Testler yapay zekâ yolunu ayrıca denesin diye HAZIR_YAMA=0 ile kapatılır; canlıda hep açıktır. */
const kapali = () => process.env.HAZIR_YAMA === "0";
const TERS_SINIRI = 90; // yanlış gösteren ekranda denenen tek yerlik değişiklik
export const HAZIR_SINIRI = 60; // bir hata için en çok bu kadar aday oynatılır: her biri saniyenin beşte biri
const YAZI = /^(?:trim|slice|split|replace|replaceAll|toLocaleLowerCase|toLocaleUpperCase|toLowerCase|toUpperCase|startsWith|endsWith|match|matchAll|padStart|padEnd|charAt|substring|normalize)$/;
const LISTE = /^(?:map|filter|find|findIndex|findLast|forEach|some|every|reduce|join|flatMap|sort|push|at|slice|entries|concat|reverse)$/;

// ───────── Koddan ifade okuma ─────────
const AC = { ")": "(", "]": "[", "}": "{" };
/** Kapanan ayraçtan geriye, açıldığı yer. Tırnak içi atlanır. */
function acilis(kod, i) {
  let derin = 0;
  for (; i >= 0; i--) {
    const c = kod[i];
    if (/["'`]/.test(c)) { for (i--; i >= 0 && (kod[i] !== c || kod[i - 1] === "\\"); i--); continue; }
    if (AC[c]) derin++;
    else if ("([{".includes(c) && !--derin) return i;
  }
  return -1;
}
/** Açılan ayraçtan ileriye, kapandığı yer. */
export function kapanis(kod, i) {
  let derin = 0;
  for (; i < kod.length; i++) {
    const c = kod[i];
    if (c === '"' || c === "'") { for (i++; i < kod.length && kod[i] !== c; i++) if (kod[i] === "\\") i++; continue; }
    if (c === "`") { i = sablonSonu(kod, i); continue; }
    if ("([{".includes(c)) derin++;
    else if (AC[c] && !--derin) return i;
  }
  return -1;
}
function sablonSonu(kod, i) {
  for (i++; i < kod.length && kod[i] !== "`"; i++) {
    if (kod[i] === "\\") i++;
    else if (kod[i] === "$" && kod[i + 1] === "{") i = kapanis(kod, i + 1);
    if (i < 0) return kod.length;
  }
  return i;
}
const bosluk = (kod, i) => { while (/\s/.test(kod[i] || "")) i--; return i; };
/** son: ifadenin son harfi. Dönen: "k.baslik", "list[0].ad", "bul(o, id)" gibi zincirin başladığı yer. */
function zincirBasi(kod, son) {
  for (let i = bosluk(kod, son); i >= 0; ) {
    if (kod[i] === ")" || kod[i] === "]") {
      i = acilis(kod, i);
      if (i < 0) return -1;
      const once = i - 1;
      if (/[\w$)\]]/.test(kod[once] || "") && !/\b(?:if|for|while|return|await|of|in|case|typeof)$/.test(kod.slice(Math.max(0, once - 7), once + 1))) { i = once; continue; }
      if (kod[once] === "." && kod[once - 1] === "?") { i = once - 2; continue; }
      return i;
    }
    if (!/[\w$]/.test(kod[i])) return i + 1;
    while (/[\w$]/.test(kod[i] || "")) i--;
    const nokta = bosluk(kod, i);
    if (kod[nokta] !== ".") return i + 1;
    if (kod[nokta - 1] === ".") return i + 1; // ...liste
    i = bosluk(kod, kod[nokta - 1] === "?" ? nokta - 2 : nokta - 1);
  }
  return 0;
}
/** İleriye doğru aynı zincirin sonu (içinde değil). */
function zincirSonu(kod, i) {
  for (;;) {
    while (/[\w$]/.test(kod[i] || "")) i++;
    if (kod[i] === "(" || kod[i] === "[") { i = kapanis(kod, i) + 1; continue; }
    const m = kod.slice(i).match(/^\s*\??\.(?!\.)(?=[\w$([])/);
    if (!m) return i;
    i += m[0].length;
  }
}
/** Bir parçadaki bütün ${...} ifadeleri: [{ bas, son }], iç içe olanlar da. */
function ifadeler(kod, bas, son) {
  const l = [];
  for (let i = kod.indexOf("${", bas); i >= 0 && i < son; i = kod.indexOf("${", i + 2)) {
    const k = kapanis(kod, i + 1);
    if (k > 0) l.push({ bas: i + 2, son: k });
  }
  return l;
}
const yeri = (kod, satir, sutun) => {
  const i = kod.split("\n").slice(0, satir - 1).reduce((n, s) => n + s.length + 1, 0) + sutun - 1;
  return kod[i] === "." && kod[i + 1] !== "." ? i + 1 : i; // k.baslik'ta sütun alanın adıdır, liste.find(...).baslik'ta önündeki nokta
};
/** Hatanın geçtiği yerler, sütunuyla. */
const konumlar = (yigin) => {
  const bilinen = new Set(izi(yigin).map((x) => `${x.dosya}:${x.satir}`));
  return [...String(yigin).matchAll(/\/([\w-]+\.js)(?:\?\S*)?:(\d+):(\d+)/g)].map(([, dosya, satir, sutun]) => ({ dosya, satir: +satir, sutun: +sutun })).filter((x) => bilinen.has(`${x.dosya}:${x.satir}`));
};
/** Adın, bu yerden önceki en yakın tanımı: { bas, son } değerinin yeri. En dıştaki işlevin başından öteye bakılmaz. */
function tanimi(kod, ad, once) {
  const islev = kod.slice(0, once).search(/\n(?:export |async |function |const |let |class )(?![\s\S]*\n(?:export |async |function |const |let |class ))/) + 1;
  let son = null;
  for (const m of kod.slice(islev, once).matchAll(new RegExp(`(?<![\\w$.])${ad.replace(/\$/g, "\\$")}\\s*=(?![=>])\\s*`, "g"))) son = islev + m.index + m[0].length;
  if (son === null) return null;
  let i = son;
  for (; i < kod.length; i++) {
    const c = kod[i];
    if ("([{".includes(c)) i = kapanis(kod, i);
    else if (c === '"' || c === "'") { for (i++; kod[i] !== c && i < kod.length; i++) if (kod[i] === "\\") i++; }
    else if (c === "`") i = sablonSonu(kod, i);
    else if (/[;,\n)\]}]/.test(c)) break;
    if (i < 0) return null;
  }
  return i < once + 1 ? { bas: son, son: i } : null;
}

// ───────── Bu kodun alışkanlığı ─────────
/**
 * Aynı alan başka yerde nasıl korunmuş: "k.baslik || k.konu" → [{ ek: "|| k.konu", yabanci: false }], en alışılmış önce.
 * alici: okunan nesnenin yazılışı ("k", "o.a.TARZLAR[d.tarz]"); yabanci: başka bir nesne için yazılmış söz, buraya uymayabilir.
 */
export function aliskanlik(dosyalar, alan, alici) {
  const adi = (x) => x.replace(/\[[^\]]*\]$/, "").match(/[\w$]+$/)?.[0] || "", say = new Map();
  for (const kod of Object.values(dosyalar)) for (const [, sahip, im, yerine] of kod.matchAll(new RegExp(`([\\w$.]+(?:\\[[^\\]\\n]*\\])?)\\??\\.${alan}\\s*(\\|\\||\\?\\?)\\s*("[^"\\n]*"|\\[\\]|\\{\\}|\\d+|[\\w$.]+)`, "g"))) {
    const kendi = yerine.startsWith(`${sahip}.`) && /^[\w$]+$/.test(yerine.slice(sahip.length + 1)) ? `${im} ${alici}.${yerine.slice(sahip.length + 1)}` : /^(?:"|\[|\{|\d)/.test(yerine) ? `${im} ${yerine}` : "";
    if (!kendi) continue;
    const x = say.get(kendi) || { ek: kendi, n: 0, ayni: false };
    x.n += adi(sahip) === adi(alici) ? 5 : 1;
    x.ayni ||= adi(sahip) === adi(alici);
    say.set(kendi, x);
  }
  return [...say.values()].sort((a, b) => b.n - a.n).map(({ ek, ayni }) => ({ ek, yabanci: !ayni && /"[^"]*\p{L}/u.test(ek) }));
}
/** Bu alan başka yerde ekrana e() ile mi yazılıyor? Öyleyse burada da öyle yazılır: başlıktaki < işareti sonraki hata olmasın. */
const kacisli = (dosyalar, alan) => Object.values(dosyalar).some((kod) => new RegExp(`\\be\\([^\\n\`}]*\\.${alan}\\b`).test(kod));
/** 0: bu kodun kendi yolu. 1: boş değer, ekranda boş yer bırakmıyorsa olur. 2: buraya uymayabilir, yalnız başka çare kalmazsa. */
const duzeyi = (ek, yabanci = false) => (yabanci && /\p{L}|0$/u.test(ek) ? 2 : /(?:""|0|\{\}|\[\])$/.test(ek) ? 1 : 0);

// ───────── Adaylar ─────────
const degis = (kod, bas, son, yeni) => kod.slice(0, bas) + yeni + kod.slice(son);
const tekSozcuk = (x) => /^[\w$.]+$/.test(x) || /\)$|\]$/.test(x);
const sar = (x, ek) => `(${x} ${ek})`;
/** İfade zaten ayraçların arasında tek başına duruyorsa ek parantezsiz yazılır. */
const sarYerinde = (kod, bas, son, x, ek) => ((/[(,[{=:?]\s*$|\$\{$/.test(kod.slice(Math.max(0, bas - 6), bas)) && !/\?\.\s*$|=>\s*\{$/.test(kod.slice(Math.max(0, bas - 6), bas)) && /^\s*[),\]};:]/.test(kod.slice(son, son + 4))) ? `${x} ${ek}` : sar(x, ek));
/** Ortak baş ve son harf sayısıyla ad benzerliği, 0-1. */
function benzer(a, b) {
  const [x, y] = [a.toLowerCase(), b.toLowerCase()];
  let bas = 0, son = 0;
  while (bas < Math.min(x.length, y.length) && x[bas] === y[bas]) bas++;
  while (son < Math.min(x.length, y.length) - bas && x.at(-1 - son) === y.at(-1 - son)) son++;
  return (bas + son) / Math.max(x.length, y.length);
}

function eksikDeger(dosyalar, { dosya, satir, sutun }, alan) {
  const kod = dosyalar[dosya], l = [];
  let i = yeri(kod, satir, sutun);
  // k.sayac.n += 1 yazımında sütun okunan alanın değil önündekinin adıdır.
  const onunde = kod.slice(i).match(/^([\w$]+)\s*\.(?=([\w$]+))/);
  if (onunde && onunde[1] !== alan && onunde[2] === alan) i += onunde[0].length;
  // Sütun alanın adını gösterir; k[0] gibi okumada ayracın içini.
  const nokta = bosluk(kod, i - 1), koseli = kod[nokta] === "[" || kod[i] === "[";
  if ((kod[nokta] !== "." && !koseli) || kod[nokta - 1] === "?") return l;
  const uc = koseli ? (kod[i] === "[" ? i : nokta) : nokta; // alıcıdan sonraki ilk im
  const son = bosluk(kod, uc - 1) + 1, bas = zincirBasi(kod, son - 1);
  if (bas < 0 || bas >= son) return l;
  const alici = kod.slice(bas, son), kok = alici.match(/^(.*)\.([\w$]+)$/s);
  const koy = (yeni, not, duzey = 0) => l.push({ dosya, kod: degis(kod, bas, son, yeni), not, duzey });
  // Sayaç artırılıyorsa boş nesneye yazmak saymayı sessizce yutar: nesne yerine konur, sayı sıfırdan başlar.
  const artis = !koseli && kod.slice(i).match(/^([\w$]+)\s*(\+\+|--|[-+]=)\s*/);
  if (artis && kok) {
    const sonra = i + artis[0].length, sonu = artis[2].endsWith("=") ? degerSonu(kod, sonra) : sonra, tam = `(${alici} ||= {}).${artis[1]} = (${alici}.${artis[1]} || 0) ${artis[2][0]} ${artis[2].endsWith("=") ? kod.slice(sonra, sonu).replace(/^.*[|?&].*$/s, (x) => `(${x})`) : 1}`;
    return [{ dosya, kod: degis(kod, bas, sonu, tam), not: "nesne", duzey: 0 }];
  }
  const yazi = YAZI.test(alan) && !(LISTE.test(alan) && !/ad|baslik|konu|not|metin|yazi|aciklama/i.test(alici)), liste = LISTE.test(alan) || /^\d+$/.test(alan) || alan === "length" || /Symbol\.iterator/.test(alan);
  // Number(...) içinde ya da hesapta boş kalan değer NaN olur: orada sıfır dışındaki karşılık sıralamayı ve toplamı sessizce bozar.
  const sayiYeri = !yazi && !liste && /Number\(\s*$|[-+*/]\s*$/.test(kod.slice(0, bas)), sayida = (duzey) => (sayiYeri ? 2 : duzey);
  if (kok) for (const { ek, yabanci } of aliskanlik(dosyalar, kok[2], kok[1].replace(/\?$/, "")).slice(0, 4)) koy(sar(alici, ek), "aliskanlik", sayida(duzeyi(ek, yabanci)));
  // Değer yukarıda bir ada verilmişse orada korunur: aynı ad aşağıda yine okunuyordur.
  const t = /^[\w$]+$/.test(alici) && tanimi(kod, alici, bas);
  if (t) {
    const deger = kod.slice(t.bas, t.son).trim(), kayit = deger.match(/^await oku\((\w+), ("[^"]+"|`[^`]+`)\)$/);
    if (kayit) for (const bosu of liste ? ["[]", "{}"] : ["{}", "[]"]) l.push({ dosya, kod: degis(kod, t.bas, t.son, `await oku(${kayit[1]}, ${kayit[2]}, ${bosu})`), not: "bos_kayit", duzey: 0 });
    if (!/[?|&]{2}|=>|\?[^.]/.test(deger) && deger.length < 200) for (const ek of liste ? ["|| []"] : yazi ? ['|| ""'] : ["|| {}"]) l.push({ dosya, kod: degis(kod, t.bas, t.son, `${/^await /.test(deger) ? `(${deger})` : deger} ${ek}`), not: "tanim", duzey: 1 });
  }
  // Alan hiç okunamayınca yerine ne geçecek: bu alan başka yerde neyle korunuyorsa o, yoksa kullanıldığı yere uyan boş değer.
  const okunan = kod[nokta] === "." ? kod.slice(nokta + 1).match(/^\s*[\w$]+/)?.[0] || "" : "", soruIle = degis(kod, uc, uc + (koseli ? 0 : 1), "?."), okunanSonu = uc + 2 + okunan.length;
  const soru = { dosya, kod: soruIle, not: "soru", duzey: sayida(1) };
  if (okunan && !/^\s*(?:\(|\|\||\?\?)/.test(soruIle.slice(okunanSonu))) {
    const bilinen = aliskanlik(dosyalar, okunan.trim(), alici).filter((x) => !x.ek.includes(alici)).slice(0, 2);
    const karsilik = [...bilinen, ...(sayiYeri ? ["|| 0"] : ['|| ""', "|| []", "|| 0"]).map((ek) => ({ ek, yabanci: !sayiYeri }))].filter((x, n, d) => d.findIndex((y) => y.ek === x.ek) === n);
    const ayrik = /[(,[{=:?]\s*$/.test(kod.slice(0, bas)) || kod.slice(bas - 2, bas) === "${";
    const sonra = soruIle.slice(okunanSonu), bitti = /^\s*[),\]};:]/.test(sonra);
    for (const [n, { ek, yabanci }] of karsilik.entries()) {
      if (n === bilinen.length) l.push(soru);
      l.push({ dosya, kod: ayrik && bitti ? `${soruIle.slice(0, okunanSonu)} ${ek}${sonra}` : `${soruIle.slice(0, bas)}(${soruIle.slice(bas, okunanSonu)} ${ek})${sonra}`, not: "soru_karsilik", duzey: duzeyi(ek, yabanci) });
    }
  } else l.push(soru);
  if (liste) koy(sar(alici, "|| []"), "liste", 1);
  if (yazi) koy(sar(alici, '|| ""'), "yazi", 1);
  if (!liste && !yazi) koy(sar(alici, "|| {}"), "nesne", 1);
  return l;
}

/** "x.find is not a function", "x is not iterable": çoğu kez yukarıda unutulmuş bir await. */
function islevDegil(dosyalar, { dosya, satir, sutun }, mesaj) {
  const kod = dosyalar[dosya], l = [], ifade = mesaj.match(/^([\w$.()?[\]]+?)(?:\.\w+)? is not (?:a function|iterable)/)?.[1] || "", ad = ifade.match(/^[\w$]+/)?.[0];
  const an = yeri(kod, satir, sutun);
  if (ad) {
    const t = tanimi(kod, ad, an);
    if (t && !/^await\b/.test(kod.slice(t.bas))) l.push({ dosya, kod: degis(kod, t.bas, t.bas, "await "), not: "await", duzey: 0 });
    // const [a, b] = await Promise.all([...]) içinden gelmiyorsa ad, dağıtılan bir nesnenin alanı olabilir: oradaki çağrıya da bakılır.
    if (!t) for (const m of kod.slice(0, an).matchAll(new RegExp(`(?:const|let) [{[][^=;]*\\b${ad}\\b[^=;]*[}\\]] = (?!await)`, "g"))) l.push({ dosya, kod: degis(kod, m.index + m[0].length, m.index + m[0].length, "await "), not: "await", duzey: 0 });
  }
  if (/is not iterable/.test(mesaj)) {
    const bas = zincirBasi(kod, zincirSonu(kod, an) - 1), son = zincirSonu(kod, an), x = kod.slice(bas, son);
    if (bas >= 0 && x) l.push({ dosya, kod: degis(kod, bas, son, sarYerinde(kod, bas, son, x, "|| []")), not: "liste", duzey: 1 });
  } else {
    const nokta = bosluk(kod, an - 1);
    if (kod[nokta] === ".") {
      const son = bosluk(kod, kod[nokta - 1] === "?" ? nokta - 2 : nokta - 1) + 1, bas = zincirBasi(kod, son - 1), x = kod.slice(bas, son), alan = kod.slice(an).match(/^\w+/)?.[0] || "";
      if (LISTE.test(alan)) l.push({ dosya, kod: degis(kod, bas, son, `(Array.isArray(${x}) ? ${x} : [])`), not: "liste", duzey: 1 });
      if (YAZI.test(alan)) l.push({ dosya, kod: degis(kod, bas, son, `String(${x} ?? "")`), not: "yazi", duzey: 1 });
    }
  }
  return l;
}

/** Başka dosyada duran ya da elindeki araçlardan (o.a) gelen ad içeri alınmadan kullanılmış: içeri alınır ya da önüne o.a konur. */
function alinmayanAd(dosyalar, { dosya, satir, sutun }, ad) {
  const kod = dosyalar[dosya], l = [], kacis = ad.replace(/\$/g, "\\$"), ciplak = new RegExp(`(?<![\\w$.])${kacis}(?=\\()`, "g");
  const bas = yeri(kod, islevBasi(kod, satir), 1), sonu = kod.indexOf("\n}", bas), govde = kod.slice(bas, sonu < 0 ? undefined : sonu);
  for (const [oteki, k] of Object.entries(dosyalar)) {
    if (oteki === dosya || !new RegExp(`^export (?:async )?(?:function|const|let) ${kacis}(?![\\w$])`, "m").test(k)) continue;
    const var_ = kod.match(new RegExp(`^import \\{ ?([^}]*?),? ?\\} from "\\./${oteki.replace(/\./g, "\\.")}";`, "m")), son = [...kod.matchAll(/^import [^;]*;\n/gm)].at(-1);
    const yer = var_ ? var_.index + var_[0].indexOf("{") + 1 : son ? son.index + son[0].length : 0;
    l.push({ dosya, kod: degis(kod, yer, yer, var_ ? ` ${ad},` : `import { ${ad} } from "./${oteki}";\n`), not: "ithal", duzey: 0 });
  }
  // Ekranların elindeki araç: kuyrukOku(env) → o.a.kuyrukOku(env)
  const arac = ["o.a", "a"].find((x) => new RegExp(`(?<![\\w$.])${x.replace(".", "\\.")}\\.${kacis}\\(`).test(Object.values(dosyalar).join("\n")) && (x === "a" ? /\ba\b/.test(govde.split("\n")[0]) || /\{[^}]*\ba\b[^}]*\} = o/.test(govde) : /\bo\b/.test(govde.split("\n")[0])));
  if (arac && ciplak.test(govde)) l.push({ dosya, kod: degis(kod, bas, bas + govde.length, govde.replace(ciplak, () => `${arac}.${ad}`)), not: "ithal", duzey: 0 });
  return l;
}

/** Atanan değerin bittiği yer. */
const degerSonu = (kod, j) => { for (; j < kod.length; j++) { if ("([{".includes(kod[j])) j = kapanis(kod, j); else if (kod[j] === "`") j = sablonSonu(kod, j); else if (/["']/.test(kod[j])) { for (const t = kod[j++]; kod[j] !== t; j++) if (kod[j] === "\\") j++; } else if (/[;,)\]}\n]/.test(kod[j])) return j; if (j < 0) return -1; } return -1; };
/** Mesajı düzeltmesini de söyleyen JavaScript hataları. Her birinde Node'un gösterdiği yer başkadır: atamada eşittirin önü, çağrıda işlevin adı, await'te satırın başı. */
function klasikHata(dosyalar, { dosya, satir, sutun }, m) {
  const kod = dosyalar[dosya], i = yeri(kod, satir, sutun), l = [];
  const koy = (bas, son, yeni, not, duzey = 0) => bas >= 0 && son >= bas && l.push({ dosya, kod: degis(kod, bas, son, yeni), not, duzey });
  const ac = kod.indexOf("(", i), kapa = ac < 0 ? -1 : kapanis(kod, ac), cagri = kapa > 0 && /^\w+$/.test(kod.slice(i, ac)) ? kod.slice(ac + 1, kapa) : null;
  if (/^Cannot set properties of /.test(m)) {
    const son = bosluk(kod, i - 1) + 1, bas = zincirBasi(kod, son - 1), alici = kod.slice(bas, son).match(/^([\s\S]+?)(?:\.[\w$]+|\[[^\[\]]*\])$/)?.[1];
    if (bas >= 0 && alici && /[.\]]/.test(alici)) koy(bas, bas + alici.length, `(${alici} ||= {})`, "nesne");
    const t = alici && /^[\w$]+$/.test(alici) && tanimi(kod, alici, bas), deger = t ? kod.slice(t.bas, t.son).trim() : "";
    if (t && !/\|\||\?\?|=>/.test(deger)) koy(t.bas, t.son, `${/^await /.test(deger) ? `(${deger})` : deger} || {}`, "nesne");
  } else if (/^Cannot destructure property /.test(m) || (/reading '/.test(m) && /[{,]\s*$/.test(kod.slice(Math.max(0, i - 40), i)))) { // varsayılanı olan alanda ({ ad = "" }) mesaj başkadır
    const ic = acilis(`${kod.slice(0, i)}}`, i), son = ic < 0 ? -1 : kapanis(kod, ic) + 1, esit = son > 0 && kod.slice(son).match(/^\s*=\s*/);
    if (esit) {
      const bas = son + esit[0].length, sonu = degerSonu(kod, bas), deger = kod.slice(bas, sonu);
      if (sonu > bas && !/\|\||\?\?/.test(deger)) koy(bas, sonu, /^await |\?[^.]/.test(deger) ? `(${deger}) || {}` : `${deger} || {}`, "nesne");
    } else if (son > 0 && /^\s*[,)]/.test(kod.slice(son))) koy(son, son, " = {}", "varsayilan");
  } else if (/^Assignment to constant variable/.test(m)) {
    const ad = kod.slice(0, bosluk(kod, i - 1) + 1).match(/[\w$]+$/)?.[0], t = ad && [...kod.slice(0, i).matchAll(new RegExp(`(?<![\\w$.])const (?=[^;\\n]*(?<![\\w$.])${ad.replace(/\$/g, "\\$")}(?![\\w$]))`, "g"))].at(-1);
    if (t) koy(t.index, t.index + 5, "let", "sabit");
  } else if (/^Invalid time value/.test(m)) {
    // Tarihi olmayan kayıt: okunan alan yoksa tarih hiç hesaplanmaz.
    const bas = zincirBasi(kod, bosluk(kod, i - 2)), yeni = kod.slice(bas, kapa + 1).match(/new Date\(/), zincir = kod.slice(Math.max(0, bas - 4), bas) === "new " ? bas - 4 : bas, son = zincirSonu(kod, bas);
    const icindeki = yeni || (/^new /.test(kod.slice(zincir)) && kod.slice(zincir, son).match(/^new Date\(/)), ilk = icindeki && (yeni ? bas + yeni.index : zincir) + 8, deger = icindeki ? kod.slice(ilk + 1, kapanis(kod, ilk)) : "";
    const alan = deger.match(/(?<![\w$.])[a-z_$][\w$]*(?:\??\.[\w$]+)*(?![\w$(])/)?.[0];
    if (alan) for (const [yerine, duzey] of kod.slice(zincir - 2, zincir) === "${" && kod[son] === "}" ? [['"tarihi yok"', 1]] : [['""', 1]]) koy(zincir, son, `${kod.slice(zincir - 2, zincir) === "${" ? "" : "("}${alan} ? ${kod.slice(zincir, son)} : ${yerine}${kod.slice(zincir - 2, zincir) === "${" ? "" : ")"}`, "tarihsiz", duzey);
  } else if (/^Invalid count value/.test(m) && cagri) koy(ac + 1, kapa, `Math.max(0, ${cagri})`, "eksi_sayi");
  else if (/^Reduce of empty array/.test(m) && cagri) for (const [x, duzey] of /=>\s*\(?\w+ [-+*] /.test(cagri) ? [["0", 0]] : [["{}", 1], ['""', 1], ["null", 1]]) koy(kapa, kapa, `, ${x}`, "bos_liste", duzey);
  else if (/^Cannot use 'in' operator/.test(m)) {
    const bas = i + (kod.slice(i).match(/^\s*in\s+/)?.[0].length || 0), son = zincirSonu(kod, bas);
    if (bas > i) koy(bas, son, `(${kod.slice(bas, son)} || {})`, "nesne");
  } else if (/JSON/.test(m)) {
    const yanit = kod.slice(i, kod.indexOf("\n", i)).match(/\.json\(\)(?!\.catch)/);
    if (cagri !== null && /JSON\.$/.test(kod.slice(0, i))) koy(i - 5, kapa + 1, `(() => { try { return JSON.parse(${cagri}); } catch { return {}; } })()`, "okunamayan", 1);
    else if (yanit) koy(i + yanit.index + 7, i + yanit.index + 7, ".catch(() => ({}))", "okunamayan", 1);
  } else if (/^Cannot access '/.test(m)) {
    // Kullanıldıktan sonra tanımlanan ad: tek satırlık tanımı, onu kullanan deyimin önüne alınır.
    const ad = m.match(/^Cannot access '([\w$]+)'/)?.[1], satirlar = kod.split("\n");
    let n = satir; while (n > 1 && !/^ {2}[^\s)}\]]/.test(satirlar[n - 1])) n--;
    const t = satirlar.findIndex((x, j) => j >= n && new RegExp(`^  (?:const|let) (?:${ad?.replace(/\$/g, "\\$")}|[{[][^=]*\\b${ad?.replace(/\$/g, "\\$")}\\b[^=]*[}\\]]) = .*;$`).test(x));
    if (ad && t > 0 && !satirlar.slice(n, t).some((x) => /^\S/.test(x))) { const [x] = satirlar.splice(t, 1); satirlar.splice(n - 1, 0, x); l.push({ dosya, kod: satirlar.join("\n"), not: "sira", duzey: 0 }); }
  } else if (/^[\w$.]+ is not a function/.test(m) && cagri === "") {
    // Kayıttaki bir bilgi işlev gibi çağrılmış: k.ad() → k.ad
    if (new RegExp(`"${kod.slice(i, ac).replace(/\$/g, "\\$")}\\\\?":`).test(JSON.stringify([ornekKayit(), ornekDis()]))) koy(ac, kapa + 1, "", "ad");
  }
  return l;
}

/** Yanlış ya da eski ad: aynı işlevde ve dosyada geçen en benzer adlar. */
function yanlisAd(dosyalar, { dosya, satir, sutun }, ad) {
  // Sütun adın değil "if"in ya da zincirin sonundaki çağrının yeri olabilir: x.map(...).filter(...) içinde .filter gösterilir. Önce sonrasına, yoksa öncesine bakılır.
  const kod = dosyalar[dosya], ilk = yeri(kod, satir, sutun), gecen = [...kod.slice(Math.max(0, ilk - 300), ilk + 300).matchAll(new RegExp(`(?<![\\w$.])${ad.replace(/\$/g, "\\$")}(?![\\w$])`, "g"))].map((m) => Math.max(0, ilk - 300) + m.index), an = gecen.find((n) => n >= ilk) ?? gecen.at(-1);
  if (an === undefined) return [];
  const bas = Math.max(0, kod.lastIndexOf("\n}\n", an)), sonu = kod.indexOf("\n}\n", an), islev = kod.slice(bas, sonu < 0 ? undefined : sonu);
  const adlar = new Set([...islev.matchAll(/(?<![\w$.])([A-Za-z_$][\w$]{1,})(?!\s*:)/g), ...kod.matchAll(/^(?:export )?(?:async )?(?:function|const|let) (\w+)/gm)].map((m) => m[1]).filter((x) => x !== ad && !/^(?:const|let|return|await|async|function|for|of|if|else|new|true|false|null|undefined)$/.test(x)));
  return [...adlar].map((x) => [benzer(ad, x), x]).filter(([n]) => n >= 0.45).sort((a, b) => b[0] - a[0]).slice(0, 8).map(([, x]) => ({ dosya, kod: degis(kod, an, an + ad.length, x), not: "ad", duzey: 0 }));
}

/**
 * Yamanın içinde kaldığı tek işlev, her çağrıda bu hatayı verir hâlde: { ad: "panel.js:kuyrukEkrani", kayitlar: adı içinde geçen kayıtlar, dosyalar }. Bütün ekranlar böyle açılınca hangisinin hatayı sessizce yuttuğu görülür.
 * Yama birden çok işleve dokunduysa ya da hata o işlevden geçmediyse null.
 */
export function hataVeren(dosyalar, yeni, hata) {
  if (!/^(?:Type|Reference|Range)Error$/.test(hata.ad)) return null;
  const degisen = Object.keys(yeni).flatMap((dosya) => {
    const [a, b] = [bildirimler(dosyalar[dosya] || ""), bildirimler(yeni[dosya])];
    return [...new Set([...a.keys(), ...b.keys()])].filter((ad) => a.get(ad) !== b.get(ad)).map((ad) => ({ dosya, ad }));
  });
  const [{ dosya, ad } = {}] = degisen, kod = dosyalar[dosya];
  if (degisen.length !== 1 || !kod || !konumlar(hata.yigin).some((x) => x.dosya === dosya && bildirimAdi(kod, islevBasi(kod, x.satir)) === ad)) return null;
  const m = kod.match(new RegExp(`^(?:export )?(?:async )?(?:function ${ad}(?=\\()|const ${ad} = (?:async )?(?:(?=\\()|\\w+(?= =>)))`, "m"));
  if (!m) return null;
  const at = `throw new ${hata.ad}(${JSON.stringify(String(hata.mesaj))});`, an = m.index + m[0].length, sonra = kod[an] === "(" ? kapanis(kod, an) + 1 : an, govde = kod.slice(sonra).match(/^\s*(?:=>\s*)?/)[0].length + sonra;
  return { ad: `${dosya}:${ad}`, kayitlar: [...new Set([...bildirimler(kod).get(ad).matchAll(/"(\w+)"/g)].map((x) => x[1]))], dosyalar: { ...dosyalar, [dosya]: kod[govde] === "{" ? `${kod.slice(0, govde + 1)} ${at}${kod.slice(govde + 1)}` : `${kod.slice(0, govde)}(() => { ${at} })() || ${kod.slice(govde)}` } };
}

/** Satırı içine alan en dıştaki bildirimin ilk satırı. */
const islevBasi = (kod, satir) => { const s = kod.split("\n"); let i = satir - 1; while (i > 0 && !/^(?:export |async |function |const |let |class )/.test(s[i])) i--; return i + 1; };
/** Bir kaydı süzerek okuyan işlev varsa ("gunlukOku"), aynı kaydı çıplak okuyan yer onu kullanır. */
function kayitOkuyan(dosyalar, adlar) {
  const l = [];
  for (const kod of Object.values(dosyalar)) for (const [, ad, govde] of kod.matchAll(/^(?:export )?(?:async function|const) (\w*Oku)\b([\s\S]*?)(?=\n(?:export|async|function|const|let|\/\*\*|\n|$))/gm)) {
    const kayit = govde.match(/\boku\(o, ("[^"]+")/)?.[1];
    if (kayit) for (const dosya of new Set(adlar)) for (const m of dosyalar[dosya].matchAll(new RegExp(`(?<![\\w$.])oku\\(o, ${kayit}(?:, [^()]*?)?\\)`, "g"))) if (new RegExp(`\\b${ad}\\b`).test(dosyalar[dosya].slice(0, m.index))) l.push({ dosya, kod: degis(dosyalar[dosya], m.index, m.index + m[0].length, `${ad}(o)`), not: "kayit_okuyan", duzey: 0 });
  }
  return l;
}

/** Bozuk satırı yazan işlevlerdeki ${...} ifadeleri: kaçırılmamış yazı e() ile, eksik değer aynı alanın alışılmış karşılığıyla ya da satırı atlayarak. */
const ORTADAKI = /^(?:ciz|tgCall|tgRender|reddiKurtar|runCommand|guncellemeIsle|dugmeCalistir|panelKomutu)$/;
const bildirimAdi = (kod, satir) => kod.split("\n")[satir - 1]?.match(/^(?:export )?(?:async )?(?:function\*? |const |let )\s*([\w$]+)/)?.[1] || "";
function bozukYazi(dosyalar, bozuk, kosan, isaret, yerler) {
  const l = [], yazan = yazanIslevler({ dosyalar, bozuk, kosan });
  // Satırın bütün sözü kayıttan geliyorsa onu yazan işlev adından bulunamaz: izdeki işlevlere bakılır.
  for (const y of yerler) if (!yazan.some((x) => x.dosya === y.dosya && x.satir === islevBasi(dosyalar[y.dosya], y.satir))) yazan.push({ dosya: y.dosya, satir: islevBasi(dosyalar[y.dosya], y.satir) });
  // İzde ekranı çizen işlev yoksa (yalnız ciz, runCommand ya da komutu karşılayan) yazan, o sırada çalışıp ekran çizenlerden biridir: izdeki dosyalardakiler önce.
  const ortada = (x) => ORTADAKI.test(bildirimAdi(dosyalar[x.dosya], x.satir)), izde = new Set(yerler.filter((y) => !ortada(y)).map((y) => y.dosya));
  const cizen = (govde) => /\b(?:ciz|tgRender|tgCall)\(/.test(govde || "");
  if (!yazan.some((x) => !ortada(x) && cizen(bildirimler(dosyalar[x.dosya]).get(bildirimAdi(dosyalar[x.dosya], x.satir))))) yazan.unshift(...calisanlar(dosyalar, kosan).filter((x) => !ORTADAKI.test(x.ad) && cizen(x.govde)).sort((a, b) => izde.has(b.dosya) - izde.has(a.dosya)));
  yazan.sort((a, b) => ortada(a) - ortada(b));
  if (!isaret) l.push(...kayitOkuyan(dosyalar, yazan.map((x) => x.dosya)));
  for (const { dosya, satir } of yazan.slice(0, 4)) {
    const kod = dosyalar[dosya], bas = yeri(kod, satir, 1), sonu = kod.indexOf("\n}", bas), son = sonu < 0 ? kod.length : sonu;
    const soz = new Set(bozuk.join(" ").match(/\p{L}{3,}/gu) || []);
    // Bozuk satırın sözlerini taşıyan kod satırları önce denenir.
    const puan = (i) => { const s = kod.slice(kod.lastIndexOf("\n", i) + 1, (kod.indexOf("\n", i) + 1 || kod.length + 1) - 1); return (s.match(/\p{L}{3,}/gu) || []).filter((w) => soz.has(w)).length; };
    // String(undefined) ekrana "undefined" yazar; eksik değer orada boş yazı olur.
    if (!isaret) for (const m of kod.slice(bas, son).matchAll(/(?<![\w$.])String\(([\w$]+(?:\??\.[\w$]+)*)\)/g)) l.push({ dosya, kod: degis(kod, bas + m.index, bas + m.index + m[0].length, `String(${m[1]} ?? "")`), not: "yazi", duzey: 1 });
    for (const x of ifadeler(kod, bas, son).sort((a, b) => puan(b.bas) - puan(a.bas))) {
      const ic = kod.slice(x.bas, x.son);
      if (ic.includes("\n") || ic.length > 160) continue;
      if (isaret) {
        if (!/^e\(/.test(ic) && !/^[\d\s+\-*/().]+$/.test(ic) && !/["'`][^"'`]*[<&]/.test(ic)) l.push({ dosya, kod: degis(kod, x.bas, x.son, `e(${ic})`), not: "kacis", duzey: 0 });
        continue;
      }
      const alanlar = [...ic.matchAll(/(?<![\w$.])([\w$]+(?:\??\.[\w$]+)+)(?![\w$(])/g)].map((m) => m[1]);
      for (const a of alanlar) {
        const [, kok, alan] = a.match(/^(.*?)\??\.([\w$]+)$/), ciplak = ic === a && /\be\b/.test(kod.slice(0, bas)) && kacisli(dosyalar, alan);
        if (ciplak) l.push({ dosya, kod: degis(kod, x.bas, x.son, `e(${ic})`), not: "kacis", duzey: 0 });
        for (const { ek, yabanci } of aliskanlik(dosyalar, alan, kok).slice(0, 2)) l.push({ dosya, kod: degis(kod, x.bas, x.son, ciplak ? `e(${a} ${ek})` : ic.replace(a, () => sar(a, ek))), not: "aliskanlik", duzey: duzeyi(ek, yabanci) });
      }
      // Sonucu bilinmeyen satır hiç yazılmaz: 0 ya da boşluk gerçek sanılır.
      const satirBasi = kod.lastIndexOf("\n", x.bas) + 1, satirSonu = kod.indexOf("\n", x.bas), s = kod.slice(satirBasi, satirSonu), ek = s.match(/^(\s*)((?:s|satirlar|l|y)\.push\(.*\);)$/);
      const kosul = [...new Set(alanlar)].filter((a) => !/^(?:o|env|Math|Number|String|Object)\b/.test(a));
      if (ek && kosul.length && kosul.length < 4) l.push({ dosya, kod: degis(kod, satirBasi, satirSonu, `${ek[1]}if (${kosul.join(" && ")}) ${ek[2]}`), not: "satiri_atla", duzey: 1 });
      if (tekSozcuk(ic)) l.push({ dosya, kod: degis(kod, x.bas, x.son, /NaN/.test(bozuk.join(" ")) ? `Number.isFinite(${ic}) ? ${ic} : "?"` : `${ic} ?? "?"`), not: "bilinmiyor", duzey: 2 });
    }
  }
  return l;
}

const ACIKLAMA = {
  await: "Bir kayıt daha okunmadan kullanılıyordu, artık okunması bekleniyor.",
  sabit: "Değişmez diye yazılmış bir değer sonradan değiştiriliyordu, artık değişebiliyor.",
  tarihsiz: "Tarihi yazılmamış bir kayıt ekranı durduruyordu, artık tarihi yok diye gösteriliyor.",
  eksi_sayi: "Hesap sıfırın altına düşünce çizim duruyordu, artık sıfırda kalıyor.",
  bos_liste: "Liste boşken toplama duruyordu, artık boş listeyle de çalışıyor.",
  okunamayan: "Karşı taraf bozuk yanıt verince ekran duruyordu, artık boş yanıt sayılıyor.",
  sira: "Bir değer hazırlanmadan kullanılıyordu, sırasını düzelttim.",
  ithal: "Ekran başka dosyadaki bir işlevi içeri almadan kullanıyordu, artık alıyor.",
  koruma: "Aranan kayıt bulunamayınca kod yine de onu okumaya çalışıyordu, artık orada duruyor.",
  varsayilan: "Bir işlev beklediği bilgi verilmeden çağrılınca duruyordu, artık onsuz da çalışıyor.",
  ad: "Kodda yanlış yazılmış bir ad vardı, doğrusuyla değiştirdim.",
  alan_adi: "Kodda yanlış yazılmış bir ad vardı, doğrusuyla değiştirdim.",
  kacis: "Başlıktaki < gibi bir işaret ekranı bozuyordu, artık olduğu gibi yazılıyor.",
  kayit_okuyan: "Bozuk bir kayıt hesabı şaşırtıyordu, artık yalnız sağlam kayıtlar sayılıyor.",
  satiri_atla: "Sonucu bilinmeyen satır artık bozuk yazı yerine hiç yazılmıyor.",
};
/** Düzeltmenin Mert'e söylenecek anlatımı. */
export const hazirAciklama = (not) => ACIKLAMA[not] || "Kayıtta ya da gelen yanıtta bir bilgi eksikti ve ekran bu yüzden açılmıyordu, artık eksik bilgiyle de açılıyor.";
/** Ekranda boş kalan yer: eksik değerin yerine konan boşluk Mert'in gözüne batar. */
export const bosYer = (mesajlar) => mesajlar.reduce((n, m) => n + (m.metin.match(/<(\w+)>\s*<\/\1>|•\s*•|""|«»/g) || []).length + m.metin.replace(/<[^>]+>/g, "").split("\n").filter((s) => /^\s*(?:\d+\.|•.*|.*•)\s*$|^[^\p{L}\d]+ $/u.test(s)).length + m.tuslar.filter((t) => !t.yazi?.trim() || /^[^\p{L}\d]+ $/u.test(t.yazi)).length, 0);

/** hata: tekrar.mjs'in gördüğü; bozuk: ekrandaki kusurlu satırlar (maskeli); kosan: o sırada çalışan işlevler. Dönen: [{ dosya, kod, not, duzey }], umut verenden zayıfa. */
export function hazirAdaylar({ dosyalar, hata, bozuk = [], kosan = {} }) {
  if (kapali()) return [];
  const m = String(hata.mesaj), yerler = konumlar(hata.yigin).filter((x) => dosyalar[x.dosya]);
  let l = [];
  const alan = m.match(/reading '(.+?)'/)?.[1], ad = m.match(/^(\S+) is not defined/)?.[1];
  const bekle = ["TypeError", "EkranKusuru"].includes(hata.ad) ? beklenmeyen(dosyalar, [...yerler.slice(0, 5), ...calisanlar(dosyalar, kosan)]) : [];
  if (alan) l = [...yerler.slice(0, 1).flatMap((y) => yanlisAlan(dosyalar, y)), ...bekle, ...yerler.slice(0, 1).flatMap((y) => eksikVarsayilan(dosyalar, y, alan)), ...yerler.slice(0, 2).flatMap((y, i) => (i ? cagriDegeri(dosyalar, y) : eksikDeger(dosyalar, y, alan))), ...yerler.slice(0, 1).flatMap((y) => eksikKoruma(dosyalar, y)), ...yerler.slice(1, 5).flatMap((y) => verilenKayit(dosyalar, y, okunanZincir(dosyalar, yerler[0])))];
  else if (/Cannot convert undefined or null to object/.test(m)) l = [...bekle, ...yerler.slice(0, 1).flatMap((y) => eksikNesne(dosyalar, y))];
  else if (/is not (?:a function|iterable)/.test(m)) l = yerler.slice(0, 1).flatMap((y) => [...tablodaYok(dosyalar, y, m), ...(/^b\.\w+ is not a function/.test(m) ? yanlisArac(dosyalar, y, m.match(/^b\.(\w+)/)[1]) : []), ...(/^(?:undefined|null|object null)/.test(m) ? eksikListe(dosyalar, y) : []), ...islevDegil(dosyalar, y, m), ...bekle]);
  else if (ad) l = yerler.slice(0, 1).flatMap((y) => [...alinmayanAd(dosyalar, y, ad), ...yanlisAd(dosyalar, y, ad)]);
  else if (/undefined|NaN|\[object/.test(m)) l = [...bekle, ...bozukYazi(dosyalar, bozuk, kosan, false, yerler.slice(0, 2))];
  else if (/etiket|kaçırılmamış|can't parse/.test(m)) l = bozukYazi(dosyalar, bozuk, kosan, true, yerler.slice(0, 5));
  if (/of (?:undefined|null)|undefined or null|^(?:undefined|null|object null)/.test(m)) l.splice(bekle.length, 0, ...bosOkuma(dosyalar, yerler.slice(0, 2).map((y) => y.dosya)));
  l.unshift(...yerler.slice(0, 1).flatMap((y) => klasikHata(dosyalar, y, m)));
  if (hata.ad === "TypeError" || /undefined|NaN/.test(m)) l.unshift(...tekGecenAd(dosyalar, [...yerler.slice(0, 5), ...(hata.ad === "TypeError" ? [] : calisanlar(dosyalar, kosan))]));
  return l.filter((x, i) => x.kod !== dosyalar[x.dosya] && l.findIndex((y) => y.dosya === x.dosya && y.kod === x.kod) === i);
}
/** Hata yardımcı bir işlevin içinde çıktıysa onu çağıran satırdaki değerler: kisa(k.not, 40) → kisa(k.not || "", 40). */
function cagriDegeri(dosyalar, { dosya, satir, sutun }) {
  const kod = dosyalar[dosya], ac = kod.indexOf("(", yeri(kod, satir, sutun));
  if (ac < 0) return [];
  const ic = kod.slice(ac + 1, kapanis(kod, ac)), l = [];
  for (const m of ic.matchAll(/(?<![\w$.])([\w$]+(?:\??\.[\w$]+)+)(?=\s*(?:,|$))/g)) {
    const [, kok, alan] = m[1].match(/^(.*?)\??\.([\w$]+)$/), bas = ac + 1 + m.index;
    for (const { ek, yabanci } of [...aliskanlik(dosyalar, alan, kok).slice(0, 3), { ek: '|| ""', yabanci: true }]) l.push({ dosya, kod: degis(kod, bas, bas + m[1].length, `${m[1]} ${ek}`), not: "cagri", duzey: duzeyi(ek, yabanci) });
  }
  return l;
}
/** "undefined is not iterable": dağıtılan ya da gezilen değer. */
function eksikListe(dosyalar, { dosya, satir, sutun }) {
  const kod = dosyalar[dosya], an = yeri(kod, satir, sutun), son = zincirSonu(kod, an), x = kod.slice(an, son), l = [];
  if (!x) return l;
  const t = /^[\w$]+$/.test(x) && tanimi(kod, x, an), deger = t && kod.slice(t.bas, t.son).trim(), kayit = deger && deger.match(/^await oku\((\w+), ("[^"]+"|`[^`]+`)\)$/);
  if (kayit) l.push({ dosya, kod: degis(kod, t.bas, t.son, `await oku(${kayit[1]}, ${kayit[2]}, [])`), not: "bos_kayit", duzey: 0 });
  l.push({ dosya, kod: degis(kod, an, son, sarYerinde(kod, an, son, x, "|| []")), not: "liste", duzey: 1 });
  return l;
}
/** Dosyanın kendi okuma yardımcısı, kayıt hiç yokken boş değer yerine null veriyorsa hatayı tek tek kullanıldığı yerler değil kaynağı kapatır. */
function bosOkuma(dosyalar, adlar) {
  return [...new Set(adlar)].flatMap((dosya) => [...dosyalar[dosya].matchAll(/(?<!\()await o\.a\.kvGet\((?:[^()]|\([^()]*\))*, null, "json"\)(?!\s*(?:\)|\|\||\?))/g)].flatMap((m) => ["{}", "[]"].map((bosu) => ({ dosya, kod: degis(dosyalar[dosya], m.index, m.index + m[0].length, `(${m[0]}) || ${bosu}`), not: "bos_kayit", duzey: 0 }))));
}
/** Object.entries(x), Object.keys(x): değer hiç yok. */
function eksikNesne(dosyalar, { dosya, satir, sutun }) {
  const kod = dosyalar[dosya], ac = kod.indexOf("(", yeri(kod, satir, sutun)), son = ac < 0 ? -1 : kapanis(kod, ac);
  return son < 0 ? [] : [{ dosya, kod: degis(kod, ac + 1, son, `${/^await /.test(kod.slice(ac + 1)) ? `(${kod.slice(ac + 1, son)})` : kod.slice(ac + 1, son)} || {}`), not: "nesne", duzey: 1 }];
}
// Botun kendi özelliklerinin elindeki araçlar (ozellik.js): sonucu beklenmesi gerekenler ve ötekiler.
const B_BEKLENEN = ["oku", "sakla", "kuyruk", "videolar", "izlenme", "kanal", "plan", "uretim", "yazdir", "ara", "goster", "bildir"];
export const B_ARACLARI = [...B_BEKLENEN, "sor", "dugme", "ekranDugmesi", "izle", "simdi", "gunu", "vakit", "tarih", "say", "para", "kisa", "e"];
/** "b.ekranaYaz is not a function": elindeki araçlardan adı en yakın olanı. */
function yanlisArac(dosyalar, { dosya, satir, sutun }, ad) {
  const kod = dosyalar[dosya], i = kod.indexOf(`b.${ad}`, Math.max(0, yeri(kod, satir, sutun) - ad.length - 4));
  return i < 0 || !KENDI_DOSYA.test(dosya) ? [] : B_ARACLARI.map((x) => [benzer(ad, x), x]).filter(([n]) => n >= 0.4).sort((a, b) => b[0] - a[0]).slice(0, 4).map(([, x]) => ({ dosya, kod: degis(kod, i + 2, i + 2 + ad.length, x), not: "ad", duzey: 0 }));
}
/** Çalışan işlevlerde (önce izdekiler) beklemeden çağrılmış async işlevler: sonucu bir söz (Promise) olarak okunuyordur, hata çok sonra ve başka yerde çıkabilir. */
function beklenmeyen(dosyalar, yerler) {
  const async_ = new Set(Object.values(dosyalar).flatMap((kod) => [...kod.matchAll(/^(?:export )?(?:async function (\w+)|const (\w+) = async\b)/gm)].map((m) => m[1] || m[2]))), l = [];
  // "async" yazmadan söz döndürenler de var (gecmisOku): ekip onları her yerde bekler.
  const beklenen = new Map();
  for (const kod of Object.values(dosyalar)) for (const [, ad] of kod.matchAll(/\bawait (\w+)\(/g)) beklenen.set(ad, (beklenen.get(ad) || 0) + 1);
  for (const [ad, n] of beklenen) if (n > 1) async_.add(ad);
  const elinden = new Set(B_BEKLENEN);
  for (const { dosya, satir } of yerler) {
    const kod = dosyalar[dosya], bas = yeri(kod, islevBasi(kod, satir), 1), sonu = kod.indexOf("\n}", bas);
    for (const m of kod.slice(bas, sonu < 0 ? undefined : sonu).matchAll(/((?:const|let) (?:\w+|[{[][^=;]*[}\]]) = \(?)((?:o\.a\.|b\.)?(\w+)\()/g)) if (m[2].startsWith("b.") ? KENDI_DOSYA.test(dosya) && elinden.has(m[3]) : async_.has(m[3])) l.push({ dosya, kod: degis(kod, bas + m.index + m[1].length, bas + m.index + m[1].length, "await "), not: "await", duzey: 0 });
    // Kendi özelliğinde: b.kuyruk().length → (await b.kuyruk()).length
    if (KENDI_DOSYA.test(dosya)) for (const m of kod.matchAll(/(?<!await\s+)(?<![\w$.])b\.(\w+)\([^()]*\)(?=\s*(?:\??\.|\[))/g)) if (elinden.has(m[1])) l.push({ dosya, kod: degis(kod, m.index, m.index + m[0].length, `(await ${m[0]})`), not: "await", duzey: 0 });
  }
  return l;
}
/** Yanlış yazılmış alan adı: "k.basliik" hiçbir yerde geçmiyor, "k.baslik" ise çok yerde. */
function yanlisAlan(dosyalar, { dosya, satir, sutun }) {
  const kod = dosyalar[dosya], i = yeri(kod, satir, sutun), nokta = bosluk(kod, i - 1);
  if (kod[nokta] !== ".") return [];
  const son = bosluk(kod, nokta - 1) + 1, ad = kod.slice(0, son).match(/\.([\w$]{4,})$/)?.[1];
  if (!ad) return [];
  const say = new Map();
  for (const k of Object.values(dosyalar)) for (const [, x] of k.matchAll(/\.([A-Za-z_$][\w$]{3,})(?!\w|\()/g)) say.set(x, (say.get(x) || 0) + 1);
  if (say.get(ad) > 1) return [];
  return [...say].filter(([x, n]) => n > 2 && x !== ad).map(([x]) => [benzer(ad, x), x]).filter(([n]) => n >= 0.7).sort((a, b) => b[0] - a[0]).slice(0, 3).map(([, x]) => ({ dosya, kod: degis(kod, son - ad.length, son, x), not: "ad", duzey: 0 }));
}

/** Yazım yanlışı mı: bir harf eksik, fazla, değişik ya da yer değiştirmiş. "izlenen" ile "izlenme" iki ayrı bilgidir, yanlış yazım sayılmaz. */
function birHarf(a, b) {
  if (a === b || Math.abs(a.length - b.length) > 1 || Math.min(a.length, b.length) < 4) return false;
  let bas = 0, son = 0;
  const kisa = Math.min(a.length, b.length);
  while (bas < kisa && a[bas] === b[bas]) bas++;
  while (son < kisa - bas && a.at(-1 - son) === b.at(-1 - son)) son++;
  const [x, y] = [a.slice(bas, a.length - son), b.slice(bas, b.length - son)];
  return Math.max(x.length, y.length) === 1 || (x.length === 2 && x[0] === y[1] && x[1] === y[0]);
}
/** Ekrana "undefined" yazan işlevlerde, botun bütün kodunda yalnız bir kez geçen alan adı: "liste.lengt", "k.basli". En benzeyen bilinen ad denenir. */
function tekGecenAd(dosyalar, islevler) {
  const say = new Map(), l = [], kayitta = JSON.stringify([ornekKayit(), ornekDis()]);
  for (const k of Object.values(dosyalar)) for (const [x] of k.matchAll(/(?<=\.)[A-Za-z_$][\w$]{2,}|(?<![\w$])[A-Za-z_$][\w$]{2,}(?=\s*:|"|'|\s*[,}=]\s*[^=>])/g)) say.set(x, (say.get(x) || 0) + 1); // alan olarak geçtiği yerler: işlev adı sayılmaz
  for (const { dosya, satir } of islevler) {
    const kod = dosyalar[dosya], bas = yeri(kod, islevBasi(kod, satir), 1), sonu = kod.indexOf("\n}", bas);
    for (const m of kod.slice(bas, sonu < 0 ? undefined : sonu).matchAll(/(?<=[\w$\])]\??\.)[A-Za-z_$][\w$]{2,}/g)) {
      if (say.get(m[0]) > 1 || new RegExp(`"${m[0].replace(/\$/g, "\\$")}\\\\?":`).test(kayitta)) continue; // kayıtlarda olan ad doğrudur
      for (const [, x] of [...say].filter(([x, n]) => n > 2 && birHarf(m[0], x)).map(([x, n]) => [n, x]).sort((a, b) => b[0] - a[0]).slice(0, 3)) l.push({ dosya, kod: degis(kod, bas + m.index, bas + m.index + m[0].length, x), not: "alan_adi", duzey: 0 });
    }
  }
  return l.filter((x, i) => l.findIndex((y) => y.dosya === x.dosya && y.kod === x.kod) === i).slice(0, 12);
}

/**
 * Hiç bulunamayan kayıt: işlevin geri kalanı onsuz bir işe yaramaz, başında durulur. Ne döneceği bu dosyadaki alışkanlıktan gelir:
 * aynı adı yoklayan satır ("if (!k) return ciz(o, ...)"), yoksa işlevin kendi erken dönüşü, yoksa null.
 */
function eksikKoruma(dosyalar, { dosya, satir, sutun }, verilen = "", kosul = "") {
  const kod = dosyalar[dosya], i = yeri(kod, satir, sutun), nokta = bosluk(kod, i - 1), son = bosluk(kod, nokta - 1) + 1, ad = verilen || (kod[nokta] === "." && kod[nokta - 1] !== "?" && kod.slice(0, son).match(/(?<![\w$.\])])[\w$]+$/)?.[0]);
  const ilk = islevBasi(kod, satir), satirlar = kod.split("\n");
  if (!ad || satir <= ilk) return [];
  let n = satir; // işlevin en dıştaki satırı: iç bloğun ya da çok satırlı ifadenin başı
  while (n > ilk && !/^ {2}[^\s)}\]]/.test(satirlar[n - 1])) n--;
  const onu = satirlar.slice(ilk - 1, n - 1).join("\n");
  if (n <= ilk || !new RegExp(`(?<![\\w$.])${ad.replace(/\$/g, "\\$")}(?![\\w$])`).test(onu) || /^ {2}(?:\?|:|\|\||&&)/.test(satirlar[n - 1])) return [];
  const say = new Map(), ekle = (x, p) => say.set(x, (say.get(x) || 0) + p);
  const yazilan = (x) => !/\$\{|=>/.test(x) || [...x.matchAll(/(?<![\w$."'])([a-z]\w*)(?=\.)/g)].every(([, y]) => y === "o" || new RegExp(`\\b${y}\\b`).test(onu)); // dönüşte geçen adlar burada da tanımlı olmalı
  for (const [, x] of kod.matchAll(new RegExp(`\\n *if \\(!${ad.replace(/\$/g, "\\$")}\\) return ?([^\\n]*);(?=\\n)`, "g"))) if (yazilan(x)) ekle(x, 3);
  for (const [, x] of satirlar.slice(ilk - 1, satir + 60).join("\n").split("\n}")[0].matchAll(/\n *if \([^\n]*\) return ?([^\n;]{0,40});/g)) if (/^(?:null|""|\[\]|\{\}|false|)$/.test(x)) ekle(x, 2);
  ekle("null", 1);
  if (/\bciz\(\s*o,/.test(kod) && /\bo\b/.test(satirlar[ilk - 1])) ekle(`ciz(o, ["⚠️ Bu bilgi şu an okunamadı. Birazdan yeniden dene."], [${/\bANA\b/.test(kod) ? "[ANA]" : ""}])`, 0.5); // sessiz kalan ekran onarım sayılmaz
  const koy = (x) => satirlar.toSpliced(n - 1, 0, `  if (!${kosul || ad}) return${x ? ` ${x}` : ""};`).join("\n");
  return [...say].sort((a, b) => b[1] - a[1]).slice(0, 5).map(([x, p]) => ({ dosya, kod: koy(x), not: "koruma", duzey: p >= 3 ? 0 : 1 }));
}
/** Kayıttan okunup hiç yoklanmadan başka işleve verilen ad: gecilen(h), ekran(o, { liste }). Hata o işlevin içinde çıkar, koruması burada durur. okunan: hatanın çıktığı zincir. */
function verilenKayit(dosyalar, y, okunan) {
  const kod = dosyalar[y.dosya], ac = kod.indexOf("(", yeri(kod, y.satir, y.sutun)), kapa = ac < 0 ? -1 : kapanis(kod, ac);
  if (kapa < 0) return [];
  return [...new Set([...[...kod.slice(ac, kapa + 1).matchAll(/(?<=[(,]\s*)[a-z]\w*(?=\s*[,)])/g)].map((m) => m[0]), ...(okunan.match(/(?<=\.)\w+$/) || [])])].filter((ad) => !/^(?:o|env)$/.test(ad)).flatMap((ad) => {
    const t = tanimi(kod, ad, ac), deger = t ? kod.slice(t.bas, t.son) : "";
    return /^\(?await |\.find(?:Last)?\(|\.at\(/.test(deger) && !/\|\||\?\?|,\s*(?:\[\]|\{\})\)/.test(deger) ? eksikKoruma(dosyalar, y, ad) : [];
  });
}
/** Hatanın çıktığı yerde noktadan önceki zincir: x.liste.map → "x.liste". */
function okunanZincir(dosyalar, { dosya, satir, sutun }) {
  const kod = dosyalar[dosya], nokta = bosluk(kod, yeri(kod, satir, sutun) - 1), son = bosluk(kod, nokta - 1) + 1, bas = kod[nokta] === "." ? zincirBasi(kod, son - 1) : -1;
  return bas < 0 ? "" : kod.slice(bas, son);
}
/** "EKRANLAR[cmd] is not a function": tabloda olmayan söz. Bu kod başka yerde Object.hasOwn ile bakar. */
function tablodaYok(dosyalar, y, mesaj) {
  const [, tablo, soz] = mesaj.match(/^(\w+)\[(\w+)\] is not a function/) || [];
  return tablo ? eksikKoruma(dosyalar, y, soz, `Object.hasOwn(${tablo}, ${soz})`) : [];
}
/** İşlev bu değeri almadan da çağrılıyor: { iz } → { iz = [] }. */
function eksikVarsayilan(dosyalar, { dosya, satir, sutun }, alan) {
  const kod = dosyalar[dosya], i = yeri(kod, satir, sutun), nokta = bosluk(kod, i - 1), ad = kod.slice(0, bosluk(kod, nokta - 1) + 1).match(/(?<![\w$.\])])[\w$]+$/)?.[0], bas = yeri(kod, islevBasi(kod, satir), 1), ac = kod.indexOf("(", bas);
  if (!ad || ac < 0 || ac > kod.indexOf("\n", bas)) return [];
  const kapa = kapanis(kod, ac), m = kod.slice(ac, kapa + 1).match(new RegExp(`(?<=[{,(] *)${ad.replace(/\$/g, "\\$")}(?= *[,})])`));
  return m ? (LISTE.test(alan) || alan === "length" ? ["[]"] : YAZI.test(alan) ? ['""'] : ["{}"]).map((x) => ({ dosya, kod: degis(kod, ac + m.index, ac + m.index + ad.length, `${ad} = ${x}`), not: "varsayilan", duzey: 0 })) : [];
}

// ───────── Hata vermeyen, yanlış gösteren ekran ─────────
// [şikâyetteki söz, koddaki yazım, doğrusu, dosyada bulunması gereken yardımcı]
const YANLIS_TURLERI = [
  [/saat|tarih|gün|geri|ileri/, /new Date\(([^()]+)\)\.toISOString\(\)\.slice\(11, ?16\)/g, "saatDk($1)", "saatDk"],
  [/saat|tarih|gün|geri|ileri/, /new Date\(([^()]+)\)\.toISOString\(\)\.slice\(0, ?10\)/g, "gun($1)", "gun"],
  [/saat|tarih|gün|geri|ileri/, /new Date\((?!Date\.now\(\) \+ 3)((?:[^()]|\(\))+)\)(?=\.(?:toISOString|getUTC\w+)\()/g, "new Date($1 + 3 * 3600000)", ""],
  [/toplam|hepsi|bütün|topla|yanlış hesap/, /\b(\w+)\[0\]\??\.(\w+)/g, "topla($1, (x) => x.$2)", "topla"],
  [/numara|sıra|sıfırdan|kaçıncı/, /\+ i(?=[})])/g, "+ i + 1", ""],
  [/numara|sıra|sıfırdan|kaçıncı/, /\$\{i\}/g, "${i + 1}", ""],
  [/ters|sıra|en yeni|en eski|en çok|en az|önce/, /\.sort\(\(a, b\) => a(\.[\w.]+) - b\1\)/g, ".sort((a, b) => b$1 - a$1)", ""],
  [/ters|sıra|en yeni|en eski|en çok|en az|önce/, /\.sort\(\(a, b\) => b(\.[\w.]+) - a\1\)/g, ".sort((a, b) => a$1 - b$1)", ""],
];
/** Mert'in "yanlış" dediği ekranı çizen işlevlerde, sözüne uyan bilinen yanlışların düzeltmeleri: [{ dosya, kod, not }]. Doğru mu, ikinci göz karar verir. */
export function yanlisAdaylar({ dosyalar, kosan, sikayet }) {
  if (kapali()) return [];
  const soz = sikayet.toLocaleLowerCase("tr"), l = [];
  for (const x of calisanlar(dosyalar, kosan)) {
    const kod = dosyalar[x.dosya], bas = yeri(kod, x.satir, 1);
    for (const [ne, desen, dogru, gerek] of YANLIS_TURLERI) {
      if (!ne.test(soz) || (gerek && !new RegExp(`\\b${gerek}\\b`).test(kod))) continue;
      for (const m of x.govde.matchAll(desen)) l.push({ dosya: x.dosya, kod: degis(kod, bas + m.index, bas + m.index + m[0].length, dogru.replace(/\$(\d)/g, (_, n) => m[n])), not: "yanlis" });
    }
  }
  return l.slice(0, HAZIR_SINIRI / 3);
}

// ───────── Tersine yazılmış yer ─────────
// Hata vermeyen yanlışın çoğu tek yerdedir: ters karşılaştırma, ters çıkarma, bir fazla sayma, ilki yerine sonu. [söz, desen, doğrusu]; söz uyuyorsa önce denenir.
const SAY = /fazla|eksik|kaç|say[ıi]|adet|toplam|tane/, SURE = /dakika|\bdk|saniye|\bsn|saat|süre|gün|uzun|kısa/, HANGI = /yok|duru|görün|gizli|olma|bit|hâlâ|hala|eksik|boş|ters|çık|geç|eski|karış|bekle|yanlış iş/, UC = /\bson|en |ilk|güncel|eski|yeni|rekor/;
const AD = "[A-Za-z_]\\w*(?:\\??\\.\\w+)*(?:\\(\\))?", SUZ = "\\.(filter|find|findIndex|some|every)\\(\\((\\w+)\\) => ";
const TERSLER = [
  [SAY, /\.length [+-] 1(?![\w.])/g, ".length"],
  [SAY, /(?<!![\w.?]*)\.length(?= ?[}),`])/g, ".length + 1"],
  [UC, /Math\.min\(/g, "Math.max("],
  [UC, /Math\.max\(/g, "Math.min("],
  [UC, /(?<=[\w)\]])\[0\]/g, ".at(-1)"],
  [UC, /\??\.at\(-1\)/g, "[0]"],
  [/eksi|negatif|ters|kal|kaç|fark|önce/, new RegExp(`(?<![\\w.)\\]*/] ?)(${AD}) - (${AD})(?=[)}\\s,;])`, "g"), "$2 - $1"],
  [/sıra|ters|en |önce|üst|alt/, /\.sort\(\((\w), (\w)\) => ([^;\n]*?)\b\1\b([^;\n]*?) - \3\2\4\)/g, ".sort(($1, $2) => $3$2$4 - $3$1$4)"],
  [/sıra|ters|en |önce|üst|alt/, /\.sort\(\((\w), (\w)\) => ([^;\n]*?)\b\2\b([^;\n]*?) - \3\1\4\)/g, ".sort(($1, $2) => $3$1$4 - $3$2$4)"],
  [/yüzde|oran|%|ortalama|başına|kaç/, new RegExp(`(?<![\\w.)\\]*/] ?)(${AD}) / (${AD})(?=[)}\\s,;])`, "g"), "$2 / $1"],
  [SURE, /\/ 1000(?![\d_])/g, "/ 60000"],
  [SURE, /\/ 60000(?![\d_])/g, "/ 1000"],
  [SURE, /\/ 60(?![\d_])/g, "/ 3600"],
  [SURE, /\/ 3600(?![\d_])/g, "/ 60"],
  [SURE, /\/ 3600(?:000|_000)/g, "/ 60000"],
  [HANGI, new RegExp(`${SUZ}!(\\2\\b[\\w.?]*)(?=\\)| &&| \\|\\|)`, "g"), ".$1(($2) => $3"],
  [HANGI, new RegExp(`${SUZ}(\\2\\b[\\w.?]*)(?=\\)| &&| \\|\\|)`, "g"), ".$1(($2) => !$3"],
  [HANGI, / !== /g, " === "],
  [HANGI, / === /g, " !== "],
  [HANGI, / <(=?) (?=[\w(])/g, " >$1 "],
  [HANGI, / >(=?) (?=[\w(])/g, " <$1 "],
];
/** Yanlış gösteren ekranı çizen işlevlerde, tek yeri tersine çevirmenin bütün adayları: [{ dosya, kod }]. siradan: her ekranda çalışanlar, sona kalır. Doğrusunu sonuca bakan seçer. */
export function tersAdaylar({ dosyalar, kosan, siradan = {}, sikayet }) {
  if (kapali()) return [];
  const soz = sikayet.toLocaleLowerCase("tr"), l = [], islevli = calisanlar(dosyalar, kosan), var_ = new Set(islevli.map((x) => x.kimlik));
  // Ekranın satırları bir listede durup işlevini orada taşıyabilir: o liste de aranır.
  const listeler = Object.keys(kosan).filter((dosya) => dosyalar[dosya] && ACIK(dosya) && !KENDI_DOSYA.test(dosya)).flatMap((dosya) => {
    const govde = bildirimler(dosyalar[dosya]), satirlar = dosyalar[dosya].split("\n");
    return kosan[dosya].filter((ad) => !var_.has(`${dosya}:${ad}`) && /=>/.test(govde.get(ad) || "")).map((ad) => ({ ad, dosya, govde: govde.get(ad), satir: satirlar.findIndex((s) => new RegExp(`^(?:export )?const ${ad} = [[{]`).test(s)) + 1 })).filter((x) => x.satir);
  });
  for (const x of [...islevli, ...listeler]) {
    const kod = dosyalar[x.dosya], bas = yeri(kod, x.satir, 1), ortak = siradan[x.dosya]?.includes(x.ad) ? 4 : /Komutu$/.test(x.ad) ? 2 : 0; // komutlar yalnız "bu söz bana mı" diye bakmış olabilir
    for (const [ne, desen, dogru] of TERSLER) for (const m of x.govde.matchAll(desen)) l.push({ dosya: x.dosya, sira: ortak + !ne.test(soz), kod: () => degis(kod, bas + m.index, bas + m.index + m[0].length, dogru.replace(/\$(\d)/g, (_, n) => m[n])) });
  }
  return l.sort((a, b) => a.sira - b.sira).slice(0, TERS_SINIRI).map((x) => ({ dosya: x.dosya, kod: x.kod() }));
}
