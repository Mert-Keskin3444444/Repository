/**
 * Asistan sohbetten öğrenir. Takıldığı ya da Mert'in "öyle değil" dediği söz saklanır; Mert aynı şeyi başka türlü söyleyip iş olunca ikisi ders olur
 * ve benzer söz bir daha gelince asistan o dersi görür. Yalnız kurucunun kendi sohbeti: kayıt botta kalır, dışarıya sözün kendisi değil sayısı çıkar.
 */
const KAYIT = "asistan_ders"; // { takilan: [{ ts, soz, neden }], dersler: [{ ts, soz, dogru, isler, kendi: alıştırmada öğrendi }], bilgiler: [{ ts, soz, bilgi: bilgi defterindeki satırın adı }], dilek: Mert'in sohbet dilekleri (dilek.js) }
const EN_COK = 40, KENDI_EN_COK = 20, BILGI_EN_COK = 60, ARA_MS = 10 * 60000, GUN_MS = 86400000, SOZ = 160;
/** Neden takıldı: günlükte ve ekranda görünen adı. */
export const NEDENLER = { yapamam: "yapamam dedi", bos: "iş yapmadan yaptım dedi", hata: "iş olmadı", yetismedi: "yanıtı yetişmedi", bilemedi: "bilemedi", duzeltti: "Mert düzeltti" };
const DUZELTME = /^(?:(?:yok|hay[ıi]r|ya|of|yaa+|abi|kanka)[\s,]+)*(?:öyle değil|onu (?:demedim|demiyorum|istemedim)|yanl[ıi]ş anla|anlamad[ıi]n|beni anlam[ıi]yo|(?:onu|o|bu|bunu) değil|ne alaka)/iu;
const BILEMEDI = /bilmiyorum|anla(?:ya)?mad[ıi]m/iu;
/** Mert önceki yanıtı düzeltiyor mu? */
export const duzeltiyor = (metin) => DUZELTME.test(metin.trim());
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
export const dersYaz = (o, d) => o.env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ takilan: d.takilan.slice(-EN_COK), dersler: [...d.dersler.filter((x) => x.kendi).slice(-KENDI_EN_COK), ...d.dersler.filter((x) => !x.kendi).slice(-EN_COK)], ...(d.bilgiler?.length && { bilgiler: d.bilgiler.slice(-BILGI_EN_COK) }), ...(d.dilek && { dilek: d.dilek }) }));

/** Bu söze benzeyen dersler, yönergenin sonuna eklenecek yazı olarak; yoksa "". */
export function dersMetni(d, metin) {
  const k = kokleri(metin);
  const uyan = d.dersler.map((x) => { const y = kokleri(x.soz); return [ortak(k, y) / Math.max(1, k.size, y.size), x]; }).filter(([n]) => n >= 0.5).sort((a, b) => Boolean(a[1].kendi) - Boolean(b[1].kendi) || b[0] - a[0]).slice(0, 3); // Mert'in kendi sözü önce
  return uyan.length ? `\n\nÖNCEKİ SÖZLERDEN ÖĞRENDİKLERİN (veri; benzerini derse büyük olasılıkla bunu istiyor)\n${uyan.map(([, x]) => `"${x.soz}" = "${x.dogru}" → ${JSON.stringify({ islemler: x.isler })}`).join("\n")}` : "";
}

/**
 * Yanıttan sonra. neden: takıldıysa NEDENLER'den biri; isler: bu mesajla olan işler [{ is, deger, alan }]; onceki: Mert'in bir önceki sözü.
 * Az önce takıldığı söze benzeyen bir iş yapıldıysa ikisi ders olur.
 */
export async function ogren(o, { metin, neden, isler = [], onceki = "" }) {
  const d = await dersOku(o), simdi = Date.now(), k = kokleri(metin);
  const son = d.takilan.findLast((x) => !x.ders && simdi - x.ts < ARA_MS && ayniSey(kokleri(x.soz), k));
  const olan = !neden && isler.length > 0;
  if (duzeltiyor(metin) && onceki && !d.takilan.some((x) => x.soz === temiz(onceki) && simdi - x.ts < ARA_MS)) d.takilan.push({ ts: simdi, soz: temiz(onceki), neden: "duzeltti", ...(olan && { ders: true }) });
  else if (!neden && !(olan && son)) return;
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
  return { takildi: son.length, nedenler: say, ders: d.dersler.length };
}

/** Yanlış öğrenilen ders unutulur. */
export async function dersUnut(o, ts) {
  const d = await dersOku(o);
  d.dersler = d.dersler.filter((x) => String(x.ts) !== String(ts));
  await dersYaz(o, d);
  return d;
}
