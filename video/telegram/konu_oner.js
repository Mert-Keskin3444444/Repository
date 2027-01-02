/**
 * "Hayvanlı 3 konu öner": küçük model sohbette "renkli kanat hareketleriyle kısa bir film" gibi çekilemeyen konular yazıyordu. Konular artık önce elle
 * yazılmış hazır sahnelerden gelir (konu_tohumu.js); hazır sahnesi olmayan ya da biten isteği videoların konusunu yazan modeller yazar, başka bir model sınar.
 * Liste numaralıdır: dokunulan ya da "ikinciyi yap" denen konu senaryoya gider. Beğenilmezse ("bunlar olmaz, daha komik olsun") istek birleştirilip yenisi bulunur.
 */
import { DOGA_ANLARI, karisikKonu, karistir, konuSade } from "./konu.js";
import { TEMA_SAHNE, TUR_SAHNE } from "./konu_tohumu.js";
import { konusmali, konusurMu } from "./konusma.js";
import { kimyasalli, kisitliKonu } from "./mantik.js";
import { tarzAdaylari } from "./tarz.js";
import { sade as sadeSoz } from "./soru_kalibi.js";
import { hassasMi } from "./trend.js";

const H = "[a-zA-ZÀ-ɏ]", soz = (x) => new RegExp(`(?<!${H})(?:${x})(?!${H})`, "u"), kucuk = (x) => String(x).toLocaleLowerCase("tr").replace(/\s+/g, " ").trim();
const VER = `(?:[oö]ner|[uü]ret|bul|ver|s[oö]yle|sun|d[uü][sş][uü]n|at|yaz|[sş]ey\\s+yap)(?:sene|sana|(?:[ıiuü]|[ae]|[ae]bil[ıi])r m[ıiuü]s[ıiuü]n(?:[ıi]z)?|[ıiuü]n|e?sen)?`;
const KONU = "(?:video )?(?:konu(?:su|lar[ıi]?)?|fikir(?:leri?)?|fikri)";
const KOMIK = `(?:kom[iı]k|g[uü]ld[uü]r|g[uü]lmel|e[gğ]lencel|mizah|sakar)${H}*`, GERILIM = `(?:kork|gerilim|[uü]rper|gizem|esrar|karanl[ıi]k)${H}*`, DUYGU = `(?:duygu|a[gğ]lat|dokunakl|i[cç] [ıi]s[ıi]t|h[uü]z[uü]n|aile|sevgi|anlaml)${H}*`;
const TUR = [["komik", soz(KOMIK)], ["gerilim", soz(GERILIM)], ["duygu", soz(DUYGU)]];
const HAYVAN = `(?:hayvan|kedi|k[oö]pe[kğ]|ku[sş]|(?<!konu |konusu |fikir |fikri |bana )at(?:l[ıi])?(?!${H})|penguen|ay[ıi](?!${H})|aslan|balina|bal[ıi]k(?![cç][ıi])|horoz|tavuk|ke[cç]i|koyun|kuzu|e[sş]ek|deve|tilki|kurt|rakun|z[uü]rafa|mart[ıi]|maymun|fil(?!${H})|tav[sş]an|kaplumba[gğ]a|sincap|yunus|orman canl)`;
const HAYVANLI = new RegExp(`(?<!${H})${HAYVAN}(?! (?:sene|bana|bi|bir|konu))`, "u"), HAYVAN_BASI = new RegExp(`^${HAYVAN}`, "u");
const TEMA = TEMA_SAHNE.map(([d, l]) => [new RegExp(`(?<!${H})(?:${d})`, "u"), l]), TEMALAR = TEMA_SAHNE.flatMap(([, l]) => l), TUM = [...new Set([...Object.values(TUR_SAHNE).flat(), ...TEMALAR])];
// İstekten bu sözler çıkınca geriye bir şey kalmıyorsa hazır sahne isteği karşılar; kalıyorsa ("penguenli") yalnız onu anan sahne ya da model karşılar.
const BOS_SOZ = new RegExp(`(?<!${H})(?:video(?:su|lar[ıi]?|m|luk)?|k[ıi]sa|konu(?![sş])${H}*|konusu${H}*|fik(?:ir|ri)${H}*|[oö]neri(?!r m)${H}*|yap|yapsana|bana|bize|bi|bir|iki|[uü][cç]|d[oö]rt|be[sş]|tane|adet|\\d+|yeni|g[uü]zel|tatl[ıi]|sevimli|[sş]irin|iyi|olsun|olmaz|olmad[ıi]|olmam[ıi][sş]|yok|ya|abi|abla|kanka${H}*|karde[sş]im|hocam|reis|ama|de|da|bunlar${H}*|daha|ba[sş]ka${H}*|be[gğ]enme${H}*|hayvan${H}*|l[uü]tfen|hepsi|s[ıi]k[ıi]c[ıi]|farkl[ıi]|de[gğ]i[sş]ik|i[cç]in(?:de)?|uygun${H}*|yar[ıi]n|bug[uü]n|ak[sş]am|hemen|hadi|[sş][oö]yle|b[oö]yle|[sş]imdi|ortaya|acaba|biraz|[cç]ok|ne|yaps?ak|yapal[ıi]m|payla[sş]sa[km]|hangi|tutar|sence|[cç]eksek|[cç]ekelim|laz[ıi]m|acil|var|m[ıiuü]|m[ıiuü]s[ıiuü]n|akl[ıi]na|akl[ıi]nda|geliyo${H}*|iste${H}*|(?:bi)?[sş]ey${H}*|(?!at yar|yaz tatil)${VER})(?!${H})`, "gu");
const sade = (x) => x.replace(/[^a-zA-ZÀ-ɏ\d]+/gu, " ").replace(BOS_SOZ, " ").replace(/[^a-zA-ZÀ-ɏ]+/gu, " ").trim();

const SAYILI = soz("(?<!(?:bu|[sş]u|o|son|ilk|hangi) )(?:\\d+|iki|[uü][cç]|d[oö]rt|be[sş])(?: tane| adet)?(?: \\S+){0,2} (?:konu|fikir)(?:su)?$");
const ISTER = soz(`${KONU}(?: (?:falan|filan|bi|bir|[sş]eyler))? ${VER}|${KONU}(?:n)? (?:laz[ıi]m|var m[ıi] akl[ıi]nda)|akl[ıi]na (?:bi |bir )?${KONU} gel(?:iyo|iyor|di) ?mu?|ne konusu (?:yapsak|[cç]eksek|yapal[ıi]m)|(?:bug[uü]n|yar[ıi]n|ak[sş]am|sence|[sş]imdi) ne payla[sş]sa[km]|^(?:(?:bug[uü]n|yar[ıi]n|ak[sş]am|sence|[sş]imdi|ya|abi|kanka) )*ne (?:[cç]eksek|[cç]ekelim|videosu (?:[cç]eksek|yapsak|[cç]ekelim|yapal[ıi]m))(?: (?:sence|bug[uü]n|yar[ıi]n|ya|abi|kanka))*$|^(?:(?:sence|ya|abi|kanka) )*(?:bug[uü]n ne yap(?:sak|al[ıi]m)|ne yap(?:sak|al[ıi]m) bug[uü]n)(?: (?:sence|ya|abi|kanka))*$|^(?!.*(?:kapa[kğ]|sahne|foto|resim|para(?!${H})|banka))(?:\\S+ ){1,4}ne (?:[cç]eksek|[cç]ekelim|[cç]ekebiliriz)(?: (?:sence|ya|abi|kanka))*$|^(?:\\S+ ){1,3}i[cç]in ne (?:yapsak|[cç]eksek)(?: (?:sence|ya|abi|kanka))*$|hangi konu(?:lar)? tutar|ba[sş]ka ${KONU}|(?:video |konu |fikir )(?:konusu )?[oö]neri(?:si|leri?|n)?|^(?:\\S+ )?(?:yeni |ba[sş]ka )?(?:bi |bir )?fik(?:ir|rin) var m[ıi](?: \\S+)?$`);
// İstekten sonra gelen söz dileği tarif etmeli: "konu öner robotlu olsun". "Konu yaz kedi balık tutuyor" konunun kendisidir, "başka konu konuşalım" sohbettir.
const DILEK = new RegExp(`(?:ols?un|olmas[ıi]n|ge[cç]sin|ge[cç]en|hakk[ıi]nda|[uü]zerine|ilgili|konulu|l[ıiuü]|s[ıiuü]z|${KOMIK}|${GERILIM}|${DUYGU})$`, "u");
// Konusu sorulan eski video, deftere yazılan fikir ve videoyla ilgisiz öneri bu istek değildir.
const DEGIL = soz(`videonun|videodaki|son video${H}*|s[ıi]radaki${H}*|kuyru${H}*|defter${H}*|konusunu|fikrimi|fikirlerim|ba[sş]l[ıi]k${H}*|a[cç][ıi]klama${H}*|haz[ıi]rlad[ıi][gğ]${H}*|hediye${H}*|ne yesem|yemek (?:fikri|tarifi)${H}*|tatil (?:fikri|yeri|[oö]ner)${H}*|isim|logo|diye|diyen|dedi|g[uü]ndem${H}*|trend${H}*`), ICIN = /(\S+) i[cç]in (?:bana )?(?:bi |bir |\d )?fikir/u, BIZIM_ICIN = soz(`video${H}*|kanal${H}*|shorts?${H}*|yar[ıi]n|bug[uü]n|ak[sş]am`);
const BEGENMEDI = soz(`olmaz|olmad[ıi]|olmam[ıi][sş]|be[gğ]enme${H}*|ba[sş]ka(?:lar[ıi]n[ıi]|s[ıi]n[ıi])?|daha (?!sonra|[oö]nce|haz[ıi]r|ne|var|yok|de[gğ]il|bit|gel|ol|yap|[cç][ıi]k|ba[sş]la)${H}+|yenisi${H}*|yenilerini|farkl[ıi]|s[ıi]k[ıi]c[ıi]|klasik|sarmad[ıi]|k[oö]t[uü]|de[gğ]i[sş]ik|bunlar de[gğ]il`), SECTI = soz(`(?:birinci|ikinci|[uü][cç][uü]nc[uü]|d[oö]rd[uü]nc[uü]|be[sş]inci|ilk|son)${H}*|\\d(?: ?(?:\\.|nolu|numara)${H}*|[ıiuü]?n?[cç]?[ıiuü]${H}*)|yap|[cç]ek|ekle|ba[sş]la`);
// "Yeni videoyu daha sonra yayınla", "video daha hazır olmadı mı", "bu olmadı sil" listeyi değil başka bir işi anlatır.
const DEVAM_DEGIL = soz(`ses${H}*|altyaz${H}*|s[uü]re${H}*|saniye${H}*|dakika${H}*|m[uü]zi[kğ]${H}*|kapa[kğ]${H}*|kuyru${H}*|bakiye${H}*|pod${H}*|bot${H}*|ekran${H}*|video${H}*|yay[ıi]n${H}*|y[uü]kle${H}*|payla[sş]${H}*|sil${H}*|i[sş](?:i|ler${H}*)?|link${H}*|kalite${H}*|sonra|[oö]nce${H}*|bekle${H}*|bakar[ıi]m|neydi|nerede|ne zaman|konu[sş]al[ıi]m`), SAYI = { bir: 1, bi: 1, iki: 2, üç: 3, uc: 3, dört: 4, dort: 4, beş: 5, bes: 5 };
const KAYIT = "konu_onerisi", OMUR_MS = 3600000, BASLIK = "💡 KONU ÖNERİLERİ";
/** Sohbetteki son yanıt öneri listesi miydi: "daha komik olsun" ancak o zaman listeyi düzeltir. */
export const oneriMi = (yazi) => String(yazi || "").startsWith(BASLIK);

const istekMi = (x) => {
  if (SAYILI.test(x)) return true;
  const m = ISTER.exec(x), kuyruk = m && sade(x.slice(m.index + m[0].length));
  return Boolean(m) && (!kuyruk || DILEK.test(kuyruk) || DILEK.test(x.trim()));
};
/** Mesaj konu önerisi istiyorsa { adet, istek, olmaz }, değilse null. eski: az önce gösterilen liste (onerilenler). */
export function konuIstegi(metin, eski = null) {
  const x = kucuk(metin).replace(/[.!?,]+/gu, " ").replace(/\s+/g, " ").trim(), n = x.split(" ").length;
  if (!eski && !/konu|fi[kg]|[oö]ner|payla[sş]sa|ne [cç]ek|ne yap(?:sak|al[ıi]m)/u.test(x)) return null; // her mesaj buradan geçer, desenler ilk kullanımda derlenir
  // "Robotlu olsun" listeyi düzeltir, "yatay olsun" düzeltmez: dilek bilinen bir tür ya da konu olmalı.
  const diler = /olsun$/u.test(x) && [HAYVANLI, ...TUR.map(([, d]) => d), ...TEMA.map(([d]) => d)].some((d) => d.test(x));
  const devam = eski && n <= 12 && (BEGENMEDI.test(x) || diler) && !DEVAM_DEGIL.test(x) && !SECTI.test(x.replace(/daha \S+|(?:bi)?[sş]ey(?:ler)? yap\S*/gu, " "));
  if (!devam && (n > 20 || !istekMi(x) || DEGIL.test(x) || (ICIN.test(x) && !BIZIM_ICIN.test(x.match(ICIN)[1])))) return null;
  const adet = Number(x.match(/(?<!\d)([1-9]\d?)(?!\d)(?= (?:\S+ ){0,3}(?:konu|fik))/u)?.[1]) || SAYI[x.match(/(?<!\S)(bir|iki|üç|uc|dört|dort|beş|bes)(?= (?:\S+ ){0,3}(?:konu|fik))/u)?.[1]] || (devam && eski.konular.length) || 3;
  return { adet: Math.min(5, adet), istek: [devam && eski.istek, String(metin).trim()].filter(Boolean).join(". ").slice(-400), olmaz: eski?.konular || [] };
}
/** Bir saat içinde gösterilen liste: { ts, istek, konular }; yoksa null. */
export const onerilenler = async (o) => { const k = await o.env.CHAT_MEMORY.get(KAYIT, "json").catch(() => null); return k?.konular?.length && Date.now() - k.ts < OMUR_MS ? k : null; };
// "2", "2 yi", "ikiyi", "2 numaralı olan", "ikinci konuyu", "sonuncusu". "İki video yap" sayıdır, seçim değildir.
const SIRA = [["ilk|birinci", 1, "bir"], ["ikinci", 2, "iki"], ["ucuncu", 3, "uc"], ["dorduncu", 4, "dort"], ["besinci", 5, "bes"]], HAL = "(?: ?(?:yi|yu|i|u|ini|ni|nu|si|su|sini|sunu|den|dan|sinden|sundan))?", OLAN = "(?: (?:olan(?:i|ini)?|konu(?:yu|su)?|fikir|fikri|video(?:yu|su)?))?";
const SIRALAR = [...SIRA.map(([ad, n, soz_]) => `(?:${ad}|${n} ?(?:nci|inci|uncu)|(?:${n}|${soz_}) ?(?:nolu|numara(?:li)?))${HAL}${OLAN}|${n}${HAL}|${soz_} ?(?:yi|u|i)`), `son(?:uncu(?:su|yu|sunu)?|unu)?(?: konu(?:yu|su)?)?`];
const ISTE = "yap(?:alim|sana|ar misin)?|yaz(?:alim|sana)?|cek(?:elim|sene)?|uret(?:elim|sene)?|olsun|olur|guzel(?:mis)?|iyi(?:ymis)?|super(?:mis)?|hosuma gitti|begendim|sectim|sec(?:elim|tim)?|ekle(?:yelim|sene)?|basla(?:yalim|t)?", LAF = "tamam|hadi|o zaman|bence|ya|abi|kanka|peki|bana|su|o|bu|hemen|cok|en", SEN = "(?:sen )?(?:(?:en iyi(?:si|sini|yi)|birini|hangisini istersen|istedigini|kafana goreni)? ?(?:sen )?(?:sec|karar ver|bil)(?:sene)?)|fark ?etmez(?: sen sec)?|hangisi (?:olursa olsun|iyiyse)(?: (?:onu )?(?:yap|o olsun))?|sana birakiyorum|kafana gore(?: (?:yap|sec))?|en iyisi(?:ni yap| hangisiyse o| olsun)";
let SECIM;
/** Listeden seçilen konular: "2", "ikincisi güzel", "sonuncuyu yap 20 saniye", "sen seç", "hepsini yap" → { isler } ya da { yanit }. Yapay zekâ hakkı bitince de listeden konu seçilebilsin. */
export function konuSecimi(metin, liste) {
  const ham = sadeSoz(metin), [, sn] = ham.match(/ (\d{2,3}) ?(?:saniye(?:lik)?|sn)(?: olsun)?$/) || [], x = ham.replace(/ \d{2,3} ?(?:saniye(?:lik)?|sn)(?: olsun)?$/, "");
  if (!liste || !x || x.length > 50) return null;
  const n = liste.konular.length, is = (i) => ({ is: "video_ekle", konu: liste.konular[i], ...(liste.tarzlar?.[i] && { tarz: liste.tarzlar[i] }), ...(sn && { sure: Number(sn) }) });
  const sarili = (k) => new RegExp(`^(?:(?:${LAF}) )*(?:${k})(?: (?:${LAF}|${ISTE}))*$`);
  SECIM ||= { sira: SIRALAR.map(sarili), sen: sarili(SEN), hepsi: sarili("(?:hepsi|ucu|besi|tumu)(?:ni|nu|nude|nide)? (?:de )?(?:yap|cek|uret|ekle|yaz)(?:alim|elim|sana|sene)?") };
  const sira = SECIM.sira.findIndex((r) => r.test(x));
  if (sira >= 0 || /^\d{1,2}$/.test(x)) return sira < 0 || (sira < 5 && sira >= n) ? { yanit: `Listede ${n} konu var, 1 ile ${n} arasında bir numara yaz.` } : { isler: [is(sira === 5 ? n - 1 : sira)] };
  return SECIM.sen.test(x) ? { isler: [is(0)] } : SECIM.hepsi.test(x) ? { isler: liste.konular.map((_, i) => is(i)) } : null;
}
/** "İkinciyi yap" dendiğinde model konuyu tam görsün: sohbet geçmişinde uzun liste kesik durur. */
export const oneriNotu = (k) => (k ? `\n\nAZ ÖNCE ÖNERDİĞİN KONULAR:\n${k.konular.map((x, i) => `${i + 1}) ${x}`).join("\n")}\nMert sırasını söyleyip yapmanı isterse video_ekle çağır, konu alanına o cümleyi aynen yaz.` : "");

// "Kedisiz", "kedi olmaz", "kedi olmasın": o konu çıkar. Savaşı anlatan sahne savaş sözünü taşımaz, eşi buradadır.
const ISTEMEZ = new RegExp(`(?<!${H})(${H}{3,}?)(?:s[ıiuü]z|(?:l[ıiuü]|l[ae]r)? (?:olmaz|olmas[ıi]n|istem${H}+|de[gğ]il|ge[cç]mesin))(?!${H})`, "gu"), ISTEMEZ_DEGIL = /^(?:bunlar|[sş]unlar|hi[cç]biri|konu|fikir|b[oö]yle|[oö]yle|yok|hepsi)/u;
export const ESI = [[/^sava[sş]/u, new RegExp(`sava[sş]|asker|nöbetçi|okçu|şövalye|(?<!${H})(?:sur(?:u|un|lar${H}*)?(?!${H})|kılı[cç])`, "u")], [/^hayvan/u, HAYVANLI], [/^(?:[cç]ocuk|bebek)/u, /çocuk|bebek|kız|torun|kardeş|öğrenci|şehzade/u], [/^insan/u, /sahib|yolcu|pazarc|gelin|seyis|adam|çocu|sürücü|balıkç|çiftçi|korucu|kampç|dağc|denizci|yüzücü|anne|köylü|torun|dede|kız|bekçi|usta|çoban|postacı|itfaiyeci/u]];

/**
 * İsteğin türüne ve konusuna uyan hazır sahneler, karışık sırayla. sart: isteğin hazır sahnelerle karşılanmayan sözü ("penguenli", "düğünde geçen");
 * doluysa liste yalnız o sözü anan sahnelerdir, örnek ise modele biçimi göstermek içindir.
 */
export function tohumlar(istek) {
  let x = kucuk(istek).replace(/[.!?,]+/gu, " ").replace(/\s+/g, " ");
  const atilan = [...x.matchAll(ISTEMEZ)].map(([, k]) => k).filter((k) => !ISTEMEZ_DEGIL.test(k));
  for (const k of atilan) x = x.replace(ISTEMEZ, (b, y) => (y === k ? " " : b)).replace(new RegExp(`(?<!${H})${k}${H}*`, "gu"), " ");
  const atan = atilan.map((k) => ESI.find(([r]) => r.test(k))?.[1] || new RegExp(`(?<!${H})${k}`, "u")), atanTur = TUR.filter(([, d]) => atilan.some((k) => d.test(k))).flatMap(([t]) => TUR_SAHNE[t]), uyar = (t) => !atanTur.includes(t) && !atan.some((r) => r.test(t));
  const turler = TUR.filter(([, d]) => d.test(x)).map(([t]) => t), hayvan = HAYVANLI.test(x);
  const agir = turler.length && !turler.includes("komik"); // gerilim ve duygu isteyene gülünç sahne verilmez
  const turde = turler.length ? turler.flatMap((t) => TUR_SAHNE[t]) : hayvan ? TUR_SAHNE.komik : Object.values(TUR_SAHNE).flat();
  // Aynı sözün tuttuğu konular birleşir ("tarihi"), ayrı sözlerinkinin kesişimi aranır ("karda robot").
  const obek = new Map();
  for (const [d, l] of TEMA) { const m = d.exec(x); if (m) obek.set(m.index, [...(obek.get(m.index) || []), [agir ? d : new RegExp(`(?<!${H})${m[0]}`, "u"), l]]); }
  const obekler = [...obek.values()], icinde = (t) => obekler.every((o) => o.some(([d, l]) => l.includes(t) || d.test(t)));
  let liste;
  if (obekler.length) liste = [...(agir ? [] : TEMALAR), ...turde].filter(icinde);
  else if (atilan.some((k) => k.startsWith("insan"))) liste = [...turde, ...TEMALAR, ...DOGA_ANLARI].filter((t) => HAYVAN_BASI.test(t) || DOGA_ANLARI.includes(t));
  else if (hayvan) liste = [...(agir ? turde : [...turde, ...TEMALAR]).filter((t) => HAYVAN_BASI.test(t)), ...(turler.length ? [] : DOGA_ANLARI)];
  else liste = [...turde, ...(turler.length ? [] : TEMALAR)];
  liste = [...new Set(liste)].filter(uyar);
  const sil = (y, d) => y.replace(new RegExp(`${d.source}${H}*`, "gu"), " ");
  const kalan = sade(liste.length >= (obekler.length > 1 || agir ? 2 : 1) ? [...TUR.map(([, d]) => d), ...TEMA.map(([d]) => d)].reduce(sil, x) : x), kok = kalan.replace(/(?<!\S)(?:ge[cç]\S*|olan|ile|ilgili|hakk[ıi]nda|[uü]zerine|konulu|temal[ıi]|ve)(?!\S)/gu, " ").trim();
  if (!kok) return { sart: "", liste: karistir(liste), ornek: [] };
  const kokler = kok.split(/\s+/).map((k) => (k.length < 7 ? k.replace(/(?<=..)(?:l[ıiuü]|[dt][ae])$/u, "") : k)).map((k) => new RegExp(k.length > 3 ? `(?<!${H})${k.slice(0, k.length > 5 ? 5 : 4)}` : `(?<!${H})${k}(?!${H})`, "u"));
  return { sart: kalan, liste: karistir([...new Set([...TUM, ...DOGA_ANLARI])].filter((t) => uyar(t) && kokler.every((k) => k.test(t)))), ornek: karistir(liste.length > 2 ? liste : turde).slice(0, 3) };
}

// Yazan model kendi konusunu beğenir: "penguen kapıda çiçek açar" yazan da geçer not verdi. Başka bir model her konuyu tek tek sınar, seçimi kod yapar.
async function sinananlar(o, adaylar, istek, butce) {
  const oylar = await o.a.groqJson(
    o.env,
    "Sen acımasız bir senaryo editörüsün. SADECE geçerli JSON döndür.",
    `İstek: "${istek.replace(/"/g, "'")}"\nVideo konusu adayları:\n${adaylar.map((x, i) => `${i + 1}. ${x.fikir}`).join("\n")}\n\nHer adaya şu soruları tek tek sor, yalnız "evet" ya da "hayır" de:\n` +
      '"olur": gerçek hayatta böyle bir iş yapılır mı, sonucu o işten mi doğuyor? (HAYIR: penguen kapıda çiçek açar; kedi topu çakmakla kar topu yapar; balonlar çiçek tarlasına dönüşür)\n' +
      '"gorulur": on yaşındaki çocuk tek bir somut görüntü canlandırıyor mu? Ne yapıldığı belirsizse ya da birbiriyle ilgisiz işler sıralanmışsa hayır.\n"istek": isteği tam karşılıyor mu?\n' +
      `JSON: {"oylar": [aynı sırayla ${adaylar.length} aday, her biri {"no", "olur", "gorulur", "istek"}]}`,
    { maxTokens: 700, temperature: 0, butce, modeller: [...o.a.KONU_MODELLER.slice(1), o.a.KONU_MODELLER[0]], gecerli: (x) => (Array.isArray(x?.oylar) && x.oylar.length === adaylar.length ? x.oylar : null) }
  );
  const evet = (x) => /^(?:evet|true)/i.test(String(x));
  return oylar ? adaylar.filter((_, i) => evet(oylar[i]?.olur) && evet(oylar[i]?.gorulur) && evet(oylar[i]?.istek)) : adaylar;
}

/**
 * Konular: [{ fikir, tarz }]. Önce daha önce önerilmemiş hazır sahneler verilir: yapay zekâya "giydirmesi" söylenince sonuna "meraklı bir çocuk gibi" ekledi, iyileştirmedi.
 * Hazır sahnesi olmayan ya da bitmiş istek modele yazdırılır; az çıkabilir, hiç çıkmazsa [].
 */
export async function konulariYaz(o, { adet, istek, olmaz }) {
  const { env, a } = o, hafiza = await a.konuHafizasi(env), { sart, liste, ornek } = tohumlar(istek), secilen = [];
  if (hafiza.dizin.istenmez?.(istek.replace(ISTEMEZ, " "))) hafiza.dizin.istenmez = null; // "hayvan videosu yapma" demişti, şimdi kendisi kedili konu istiyor: son sözü geçer
  const yeni = (f) => !olmaz.includes(f) && !secilen.some((x) => x.fikir === f) && a.konuYeni(hafiza.dizin, f);
  const hazirla = (l) => l.forEach((t) => { const fikir = t[0].toLocaleUpperCase("tr") + t.slice(1); if (secilen.length < adet && yeni(fikir)) secilen.push({ fikir, tarz: "" }); });
  hazirla(liste);
  if (secilen.length < adet) {
    const [ayar, ders] = await Promise.all([a.sihirbazAyar(env), a.kvGet(env, "kanal_dersi", null, "json")]), butce = env.YAZIM_NOTU ? 60000 : 12000, iste = adet - secilen.length + 3;
    const uyar = (k) => !konusmali(ayar) || konusurMu(ayar, k), tarzlar = tarzAdaylari(uyar, a.TARZLAR), eski = [...olmaz, ...secilen.map((x) => x.fikir)];
    const uygun = (x) => {
      const l = (Array.isArray(x?.fikirler) ? x.fikirler : []).map((f) => ({ fikir: konuSade(a.tekSatir(f?.fikir).slice(0, 300)).replace(/[.!]+$/, ""), tarz: a.tekSatir(f?.tarz).toLowerCase() }))
        .filter(({ fikir: f }, i, h) => f.split(" ").length >= 5 && !karisikKonu(f) && !(/(?:ge[cç]en|l[ıiuü])$/u.test(sart) && kucuk(f).includes(sart)) && !hassasMi(f) && !kimyasalli(f) && !kisitliKonu(f) && yeni(f) && h.findIndex((y) => y.fikir === f) === i);
      return l.length ? l : null;
    };
    const l = await a.groqJson(
      env,
      "Milyonlarca izlenen kısa videoların yaratıcı yönetmenisin. Klişe fikir vermezsin; Türkçen kusursuz ve doğaldır. SADECE geçerli JSON döndür.",
      `Kanal sahibi senden video konusu istiyor. İsteği: "${istek.replace(/"/g, "'")}"\n${eski.length ? `Şunlara hiç benzemesin:\n${eski.map((x) => `- ${x}`).join("\n")}\n` : ""}\n${iste} konu yaz. ` +
        // Şart olduğu gibi verilince her konu "Denizde geçen bir deniz yıldızı" diye başladı.
        (sart ? `İstekteki "${sart}" sözünü her cümle yerine getirsin: yer söylendiyse olay tam orada, oranın kendi eşyalarıyla olsun; hayvan, kişi ya da eşya söylendiyse işi yapan o olsun. Sözün kendisini cümleye yazma, yeri ya da kahramanı adıyla yaz. ` : "Hepsi isteğe uysun. ") +
        `Olay her konuda başka.\nHer konu en çok 16 kelimelik yalın bir Türkçe cümledir: kim, nerede, gözle görülen hangi işi yapıyor ve hemen ardından beklenmedik ne oluyor. On yaşındaki çocuk bir duyuşta gözünde canlandırır. Sonuna süs, duygu ya da yorum eklenmez.\n` +
        "Her canlı kendi gerçek bedeniyle iş görür, eşya gerçekte ne işe yararsa onu yapar, hiçbir şey başka bir şeye dönüşmez. Gerçek kişi, marka, telifli karakter ve ekranda okunması gereken yazı olmaz.\n" +
        `Biçim örneği, bunları yazma: ${karistir(ornek.length ? ornek : liste).slice(0, 4).map((x) => `"${x}"`).join(", ")}.\n${konusmali(ayar) ? a.konuTarifi(ayar).olcu : ""}\n${ders?.metin || ""}\n` +
        `Tarzlar:\n${tarzlar.map(([k, t]) => `- ${k}: ${t.yon}`).join("\n")}\n\nJSON: {"fikirler":[{"fikir":"...","tarz":"yukarıdaki anahtarlardan biri"}]}`,
      { maxTokens: 1500, temperature: 0.8, butce, modeller: a.KONU_MODELLER, gecerli: uygun }
    );
    for (const { fikir, tarz } of l ? await sinananlar(o, l, istek, butce) : []) if (secilen.length < adet) secilen.push({ fikir, tarz: Object.hasOwn(a.TARZLAR, tarz) && uyar(tarz) ? tarz : "" });
  }
  if (secilen.length) await a.konuHatirla(env, hafiza, secilen.map((x) => x.fikir));
  return secilen;
}

/** İsteği karşılar, sohbete yazılacak metni döndürür. */
export async function konuOner(o, istek) {
  const { env, a } = o, bekle = "💡 Konuları düşünüyorum...";
  const kart = o.messageId || (await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: bekle }))?.result?.message_id;
  if (o.messageId) await a.tgRender(env.TELEGRAM_BOT_TOKEN, o.chatId, kart, bekle);
  const ciz = (metin, tuslar) => a.tgRender(env.TELEGRAM_BOT_TOKEN, o.chatId, kart, metin, { inline_keyboard: tuslar }).then(() => metin);
  const l = await konulariYaz(o, istek).catch(() => []);
  if (!l.length) return ciz("Şu an iyi bir konu çıkaramadım, sıradan bir şey yazmak istemedim. Birazdan yeniden iste ya da Rastgele'ye dokun.", [[{ text: "🎲 Rastgele", callback_data: "/uret_rastgele" }]]);
  const k = Date.now().toString(36);
  await env.CHAT_MEMORY.put(`wiz:${k}`, JSON.stringify(l), { expirationTtl: 86400 });
  await env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ ts: Date.now(), istek: istek.istek, konular: l.map((x) => x.fikir), tarzlar: l.map((x) => x.tarz || "") }), { expirationTtl: 2 * OMUR_MS / 1000 });
  return ciz(`${BASLIK}\n\n${l.map((x, i) => `${i + 1}) ${x.fikir}`).join("\n\n")}\n\nNumaraya dokun ya da "ikinciyi yap" yaz. Beğenmediysen nasıl olsun yaz, yenisini bulurum.`,
    [l.map((_, i) => ({ text: `${i + 1}`, callback_data: `/uret_sec ${k}.${i}` })), [{ text: "🔄 Başka Konular", callback_data: "/konu_oner" }]]);
}
/** "🔄 Başka Konular" düğmesi. */
export async function konuOnerKomutu(cmd, o) {
  if (cmd !== "/konu_oner") return false;
  const k = await onerilenler(o);
  await konuOner(o, { adet: k?.konular.length || 3, istek: k?.istek || "kısa video konusu", olmaz: k?.konular || [] });
  return true;
}
