/**
 * Asistan sohbetten öğrenir. Takıldığı ya da Mert'in "öyle değil" dediği söz saklanır; Mert aynı şeyi başka türlü söyleyip iş olunca ikisi ders olur
 * ve benzer söz bir daha gelince asistan o dersi görür. Yalnız kurucunun kendi sohbeti: kayıt botta kalır, dışarıya sözün kendisi değil sayısı çıkar.
 */
const KAYIT = "asistan_ders"; // { takilan: [{ ts, soz, neden }], dersler: [{ ts, soz, dogru, isler, kendi: alıştırmada öğrendi }], bilgiler: [{ ts, soz, bilgi: bilgi defterindeki satırın adı }], bilinen: [{ ts, soz, is, deger, n: kaç kez aynı anlaşıldı }], esler: [{ ts, soz, dogru: Mert'in düğmeden seçtiği düz söz (niyet.js) }], dilek: Mert'in sohbet dilekleri (dilek.js) }
const EN_COK = 40, KENDI_EN_COK = 20, BILGI_EN_COK = 60, BILINEN_EN_COK = 80, ES_EN_COK = 120, KAC_KEZ = 2, ARA_MS = 10 * 60000, GUN_MS = 86400000, SOZ = 160;
/** Neden takıldı: günlükte ve ekranda görünen adı. */
export const NEDENLER = { yapamam: "yapamam dedi", bos: "iş yapmadan yaptım dedi", hata: "iş olmadı", yetismedi: "yanıtı yetişmedi", bilemedi: "bilemedi", duzeltti: "Mert düzeltti" };
const DUZELTME = /^(?:(?:yok|hay[ıi]r|ya|of|yaa+|abi|kanka)[\s,]+)*(?:öyle (?:değil|demedim|demiyorum|demek istemedim|bi ?şey demedim)|onu (?:demedim|demiyorum|istemedim|demek istemedim)|yanl[ıi]ş anla|anlamad[ıi]n|beni anlam[ıi]yo|(?:onu|o|bu|bunu) değil|ne alaka)/iu;
const BILEMEDI = /bilmiyorum|anla(?:ya)?mad[ıi]m/iu;
/** Mert önceki yanıtı düzeltiyor mu? */
export const duzeltiyor = (metin) => DUZELTME.test(metin.trim());
/** Düzeltmeden başka bir şey söylemeyen söz: "öyle demedim", "anlamadın beni ya". Arkasında yeni istek olan ("onu değil bunu sil") buraya girmez. */
export const yalnizDuzeltme = (metin) => /^(?:(?:yok|hay[ıi]r|ya|of|yaa+|abi|kanka)[\s,]+)*(?:öyle (?:değil|demedim|demiyorum|demek istemedim)|onu (?:demedim|demiyorum|istemedim|demek istemedim)|(?:beni )?yanl[ıi]ş anlad[ıi]n(?: beni)?|(?:beni )?anlamad[ıi]n(?: beni| ki)?|beni anlam[ıi]yo(?:r)?sun)(?:[\s,]+(?:ya+|be|abi|kanka|ki|sen))*[\s.!]*$/iu.test(metin.trim());
export const bilemedi = (cevap) => BILEMEDI.test(cevap);

// Her cümlede geçebilen söz iki isteği benzer yapmaz.
const DOLGU = new Set("abi acaba açar açsan ama anlad artık aynı baksa bana bari ben beni bi bide bile bir biraz bişey böyle bugün buna bunu daha değil demed dedim derke derken diye dostu eder efend et evet falan filan gel gene git gibi göste hadi hani hemen hep her hiç hocam için işte iste istey istiy kadar kanka kardeş lan lütfe misin mısın nasıl neden niye olan olsun olur ona ondan onu öyle rica sana selam sen sende senin söyle soruy sonra şey şimdi şöyle şunu şuna tamam tane var ver versen video yani yap yapar yapsa yaz yeni yine yok zahme".split(" ").map((k) => k.slice(0, 5)));
export const kokleri = (x) => new Set((x.toLocaleLowerCase("tr").match(/[\p{L}\d]{3,}/gu) || []).map((k) => k.slice(0, 5)).filter((k) => !DOLGU.has(k)));
const ortak = (a, b) => [...a].filter((k) => b.has(k)).length;
/** Aynı şey başka türlü mü söylenmiş: iki ortak kök ya da kısa olanın yarısı. */
const ayniSey = (a, b) => ((n) => n > 0 && (n >= 2 || n >= Math.min(a.size, b.size) / 2))(ortak(a, b));
/** Uzun rakam ve anahtar gibi görünen söz saklanmaz. */
const epostaMi = (w) => ((i) => i > 0 && w.lastIndexOf(".", w.length - 2) > i + 1)(w.indexOf("@", 1)); // tek kalıpla aramak "@a@a@a…" yazısında çok yavaştı
const temiz = (x) => String(x || "").slice(0, 3 * SOZ).replace(/\S+/g, (w) => (epostaMi(w) ? "…" : w)).replace(/\d{7,}/g, "…").replace(/(?!https?:)\S{30,}/g, "…").replace(/\s+/g, " ").trim().slice(0, SOZ);

export const dersOku = async (o) => ({ takilan: [], dersler: [], ...((await o.a.kvGet(o.env, KAYIT, null, "json")) || {}) });
export const dersYaz = (o, d) => o.env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ takilan: d.takilan.slice(-EN_COK), dersler: [...d.dersler.filter((x) => x.kendi).slice(-KENDI_EN_COK), ...d.dersler.filter((x) => !x.kendi).slice(-EN_COK)], ...(d.bilgiler?.length && { bilgiler: d.bilgiler.slice(-BILGI_EN_COK) }), ...(d.bilinen?.length && { bilinen: d.bilinen.slice(-BILINEN_EN_COK) }), ...(d.esler?.length && { esler: d.esler.slice(-ES_EN_COK) }), ...(d.dilek && { dilek: d.dilek }) }));

// ───────── Yapay zekâya sormadan bildiği sözler ─────────
// Yalnız ekran açan işler: yanlış anlaşıldıysa da bir şey silinmez, yayınlanmaz, harcanmaz.
const BILINEN_ISI = new Set(["ekran", "bagla"]), SECILEN = "niyet"; // niyet: yapay zekânın listeden seçtiği düz söz (niyet.js)
const DUZ = { ı: "i", ş: "s", ğ: "g", ü: "u", ö: "o", ç: "c", â: "a", î: "i", û: "u" };
const duz = (x) => String(x || "").toLocaleLowerCase("tr").replace(/[ışğüöçâîû]/g, (h) => DUZ[h]).replace(/['’]/g, "").replace(/[^\p{L}\d]+/gu, " ").trim();
// "Onu aç", "öbürünü göster", "ikincisi", "aynısı": ne dediği önceki söze bağlıdır, ezberlenmez.
const GOSTEREN = /(?:^| )(?:(?:bu|su|o)(?:nu|na|nun|nda|ndan|nlar\w*|ra\w*)?|diger\w*|obur\w*|oteki\w*|ayni\w*|tekrar|yine|gene|evet|hayir|olur|tamam|ilk\w*|ikinci\w*|ucuncu\w*|son\w*|az once\w*|demin\w*|\d+\w*)(?= |$)/;
const ezberlenir = (x) => x.length <= 60 && kokleri(x).size > 0 && !GOSTEREN.test(x);
/**
 * Bu söz öğrenildiyse yapılacak iş, { isler } ya da null. Mert'in düzelterek öğrettiği söz hemen, yapay zekânın iki kez aynı anladığı söz üçüncüde
 * yapay zekâya sorulmadan yapılır. Söz birebir aynı olmalı; konuşulan video ya da sorulan bir şey varken çağrılmaz (asistan.js).
 */
export function ogrendigi(d, metin) {
  const x = duz(metin), ders = d.dersler.findLast((y) => !y.kendi && duz(y.soz) === x), k = (d.bilinen || []).find((y) => duz(y.soz) === x);
  const l = !ezberlenir(x) ? [] : ders ? ders.isler || [] : k?.n >= KAC_KEZ ? [k] : [];
  return l.length === 1 && BILINEN_ISI.has(l[0].is) && l[0].deger ? { isler: [{ is: l[0].is, deger: l[0].deger }] } : null;
}
/** Yapay zekâdan gelen anlamı sayar; Mert düzeltirse, iş olmazsa ya da bu kez başka anlaşıldıysa unutur. Kayıt değiştiyse true. */
function bilineniYaz(d, { metin, neden, isler, onceki, tek, simdi }) {
  const x = duz(metin), yanlis = duzeltiyor(metin) ? duz(onceki) : "", eski = d.bilinen || [], is = tek && !neden && isler.length === 1 && (BILINEN_ISI.has(isler[0].is) || isler[0].is === SECILEN) && isler[0].deger ? isler[0] : null;
  const k = eski.find((y) => duz(y.soz) === x), ayni = Boolean(is && k && k.is === is.is && k.deger === is.deger);
  const ekle = is && !duzeltiyor(metin) && ezberlenir(x) && !d.takilan.some((y) => y.neden === "duzeltti" && duz(y.soz) === x);
  const l = eski.filter((y) => duz(y.soz) !== yanlis && (y !== k || (!neden && !tek)));
  if (ekle) l.push({ ts: simdi, soz: temiz(metin), is: is.is, deger: is.deger, n: ayni ? k.n + 1 : 1 });
  const esler = (d.esler || []).filter((y) => duz(y.soz) !== yanlis), unuttu = esler.length !== (d.esler || []).length;
  if (unuttu) d.esler = esler;
  const degisti = ekle || l.length !== eski.length;
  if (degisti) d.bilinen = l;
  return degisti || unuttu;
}
/** Mert'in "bunlardan biri mi" düğmesiyle öğrettiği karşılık: düz söz ya da "". */
export const esi = (d, metin) => ((x) => (d.esler || []).find((y) => duz(y.soz) === x)?.dogru || (d.bilinen || []).find((y) => y.is === SECILEN && y.n >= KAC_KEZ && duz(y.soz) === x)?.deger || "")(duz(metin));
/** Mert bu sözü yanlış anladığımızı söylemişti: aynı seçim yinelenmez, söz her zamanki yoldan gider. */
export const duzeltildi = (d, metin) => ((x) => d.takilan?.some((y) => y.neden === "duzeltti" && duz(y.soz) === x))(duz(metin));
/** Mert düğmeyle neyi kastettiğini gösterdi: aynı söz bir daha sorulmaz. "Bunu at" gibi önceki söze bağlı söz saklanmaz. */
export async function esYaz(o, soz, dogru) {
  const d = await dersOku(o), x = duz(soz);
  if (!ezberlenir(x.replace(/(?:^| )(?:bu|su|o)(?= )/g, " ").trim())) return; // "şu müzik işi" kendi başına anlaşılır, "bunu at" anlaşılmaz
  d.esler = [...(d.esler || []).filter((y) => duz(y.soz) !== x), { ts: Date.now(), soz: temiz(soz), dogru }];
  d.takilan = d.takilan.map((y) => (duz(y.soz) === x ? { ...y, ders: true } : y));
  await dersYaz(o, d);
}
/** Artık yapay zekâya sorulmadan yapılan sözler, yenisi sonda. */
export const bilinenler = (d) => (d.bilinen || []).filter((k) => k.n >= KAC_KEZ);

/** Bu söze benzeyen dersler, yönergenin sonuna eklenecek yazı olarak; yoksa "". */
export function dersMetni(d, metin) {
  const k = kokleri(metin);
  const uyan = d.dersler.map((x) => { const y = kokleri(x.soz); return [ortak(k, y) / Math.max(1, k.size, y.size), x]; }).filter(([n]) => n >= 0.5).sort((a, b) => Boolean(a[1].kendi) - Boolean(b[1].kendi) || b[0] - a[0]).slice(0, 3); // Mert'in kendi sözü önce
  return uyan.length ? `\n\nÖNCEKİ SÖZLERDEN ÖĞRENDİKLERİN (veri; benzerini derse büyük olasılıkla bunu istiyor)\n${uyan.map(([, x]) => `"${x.soz}" = "${x.dogru}" → ${JSON.stringify({ islemler: x.isler })}`).join("\n")}` : "";
}

/**
 * Yanıttan sonra. neden: takıldıysa NEDENLER'den biri; isler: bu mesajla olan işler [{ is, deger, alan }]; onceki: Mert'in bir önceki sözü.
 * Az önce takıldığı söze benzeyen bir iş yapıldıysa ikisi ders olur. tek: işi yapay zekâ seçti ve söz öncekilere bağlı değil.
 */
export async function ogren(o, { metin, neden, isler = [], onceki = "", tek = false }) {
  const d = await dersOku(o), simdi = Date.now(), k = kokleri(metin), degisti = bilineniYaz(d, { metin, neden, isler, onceki, tek, simdi });
  if (duzeltiyor(metin) && onceki) d.dersler = d.dersler.filter((x) => duz(x.soz) !== duz(onceki)); // yanlış öğrendiği ders bir daha aynı yanlışı yaptırmasın
  const son = d.takilan.findLast((x) => !x.ders && simdi - x.ts < ARA_MS && ayniSey(kokleri(x.soz), k));
  const olan = !neden && isler.length > 0;
  if (duzeltiyor(metin) && onceki && !d.takilan.some((x) => x.soz === temiz(onceki) && simdi - x.ts < ARA_MS)) d.takilan.push({ ts: simdi, soz: temiz(onceki), neden: "duzeltti", ...(olan && { ders: true }) });
  else if (!neden && !(olan && son)) return degisti ? dersYaz(o, d) : undefined;
  if (neden) d.takilan.push({ ts: simdi, soz: temiz(metin), neden });
  const eski = olan && (son?.soz || (duzeltiyor(metin) && temiz(onceki)));
  if (eski && eski !== temiz(metin)) {
    if (son) son.ders = true;
    d.dersler = [...d.dersler.filter((x) => x.soz !== eski), { ts: simdi, soz: eski, dogru: temiz(metin), isler: isler.slice(0, 3) }];
  }
  await dersYaz(o, d);
}

/** Botun alıştırmasından ders olabilecek işler: hiçbiri para harcamaz, silmez, yayınlamaz. */
export const ALISTIRMA_ISI = new Set(["ekran", "bagla", "sorun_bildir", "fikir_yaz", "bota_ozellik"]);
/** Onarıcının boş vakitte yaptırdığı alıştırma (tools/onarim/alistirma.mjs): { n: sorulan söz, dogru: ilk seferde anlaşılan, dersler: [{ soz, dogru, isler }], bilgiler: [{ soz, bilgi }], yarim: günlük hak yetmedi, hak yenilenince (gece yarısı UTC) yeniden yapılır }. */
export async function alistirmaYaz(env, { n = 0, dogru = 0, dersler = [], bilgiler = [], yarim }) {
  const o = { env, a: { kvGet: (e, ad, v, tur) => e.CHAT_MEMORY.get(ad, tur) } }, simdi = Date.now(), gun = new Date(simdi).toISOString().slice(0, 10);
  const gecerli = dersler.slice(0, 5).filter((x) => temiz(x.soz) && temiz(x.dogru) && Array.isArray(x.isler) && x.isler.length === 1 && ALISTIRMA_ISI.has(x.isler[0]?.is))
    .map((x, i) => ({ ts: simdi + i, soz: temiz(x.soz), dogru: temiz(x.dogru), isler: [{ is: x.isler[0].is, ...(x.isler[0].deger && { deger: String(x.isler[0].deger).slice(0, 60) }) }], kendi: true }));
  const sorular = bilgiler.slice(0, 9).map((x, i) => ({ ts: simdi + 10 + i, soz: temiz(x?.soz), bilgi: temiz(x?.bilgi) })).filter((x) => x.soz && x.bilgi);
  if (gecerli.length || sorular.length) {
    const d = await dersOku(o);
    d.dersler.push(...gecerli.filter((x) => !d.dersler.some((y) => y.soz === x.soz)));
    d.bilgiler = [...(d.bilgiler || []).filter((x) => !sorular.some((y) => y.soz === x.soz)), ...sorular];
    await dersYaz(o, d);
  }
  const eski = (await env.CHAT_MEMORY.get("asistan_alistirma", "json").catch(() => null)) || { gunler: [] }, g = eski.gunler.find((x) => x.gun === gun) || { gun, n: 0, dogru: 0, ogrendi: 0 };
  Object.assign(g, { n: g.n + Number(n), dogru: g.dogru + Number(dogru), ogrendi: g.ogrendi + gecerli.length + sorular.length });
  await env.CHAT_MEMORY.put("asistan_alistirma", JSON.stringify({ son: yarim ? Math.min(simdi, Date.parse(gun) + GUN_MS / 2) : simdi, gunler: [...eski.gunler.filter((x) => x.gun !== gun), g].slice(-14) }));
  return { ok: true, ogrendi: gecerli.length + sorular.length };
}

/** Onarıcının günlüğü herkese açıktır: son günlerin yalnız sayıları. */
export function takilmaSayisi(d, simdi = Date.now(), gun = 1) {
  const son = d.takilan.filter((x) => simdi - x.ts < gun * GUN_MS), say = {};
  for (const x of son) say[x.neden] = (say[x.neden] || 0) + 1;
  return { takildi: son.length, nedenler: say, ders: d.dersler.length, ...(bilinenler(d).length && { bilinen: bilinenler(d).length }), ...(d.esler?.length && { es: d.esler.length }) };
}

/** Yanlış öğrenilen ders unutulur. */
export async function dersUnut(o, ts) {
  const d = await dersOku(o);
  d.dersler = d.dersler.filter((x) => String(x.ts) !== String(ts));
  await dersYaz(o, d);
  return d;
}
