// Botla kendi sistemimizden konuşma: Mert'in Telegram hesabı gerekmez, canlı bota ve sohbetine dokunulmaz. Botun kodunun kopyası uydurma kayıtla
// kafeste çalışır, ağa çıkmaz: yapay zekâya sorduğu dışarı alınır, yanıtı canlıda da ilk sorulan küçük model verir ve kasete konup mesaj baştan oynatılır.
// Kullanım (olcum.mjs, secim): "sohbet" ya da "yaz: ilk mesaj | yanıtına göre ikinci mesaj". Düğmeye basmak için düğmenin yazısı yazılır.
import { konuIstemi } from "../../video/telegram/bilgi_defteri.js";
import { niyetIstemi } from "../../video/telegram/niyet.js";
import { kopyada, oynat } from "./is.mjs";
import { ornekKaset } from "./ornek.mjs";

/** Günlük dilde sorular. Yeni video isteği yoktur: senaryo yazımı ölçümün bütün hakkını yer. */
export const SOHBET = [
  "kaç param kaldı bu parayla kaç video çıkar",
  "sırada ne var ne zaman biter",
  "pod açık mı şuan para yiyo mu",
  "bi video yüklenememiş niye",
  "son videoda kadının kolu iki tane çıkmış",
  "kuyrukta süre yanlış yazıyo",
  "en çok hangi ülkeden izliyolar",
  "sen kendini düzeltebiliyo musun nasıl yapıyosun",
  "canım sıkkın bugün hiç izlenmiyo videolar",
];
const EN_COK_SORU = 3, EN_COK_CUMLE = 5;

/** "yaz: a | b" seçimindeki mesajlar; başka seçimde null. */
export const konusmaOku = (secim) => /^\s*yaz\s*:/i.test(secim) ? secim.replace(/^\s*yaz\s*:/i, "").split("|").map((x) => x.trim()).filter(Boolean).slice(0, 8) : null;

/** Kuralların makineyle görülebilenleri: kısa, sade, boş yere "yaptım" demeyen yanıt. Kusursuzsa "". */
export function konusmaKusuru(yanit) {
  if (!yanit.trim()) return "yanıt yok";
  const cumle = yanit.split(/(?<=[.!?…])\s+|\n+/).filter((s) => /\p{L}{2}/u.test(s)).length;
  if (cumle > EN_COK_CUMLE) return `uzun: ${cumle} cümle`;
  if (/\*\*|^#+ |^\s*\|/m.test(yanit)) return "markdown var";
  if (/(?:^|\s)\/[a-z]\w+/.test(yanit)) return "komut adı var";
  const teknik = yanit.match(/\b(?:undefined|NaN|null|JSON|API|DURUM|webhook|kv)\b/);
  return teknik ? `teknik sözcük var: ${teknik[0]}` : "";
}

/**
 * Senaryo yazımı kafeste sorulmaz (ölçümün hakkını yer): yazılmış sayılır, iş kuyruğa girer ya da değişir. Böylece "yok köpek olsun" gibi
 * sonraki sözler canlıdaki gibi sınanır. Dönen: yeni kayıtlar, yazım yoksa null.
 */
export function yazilmisSay(kv, ts, islemler) {
  const isler = Object.keys(kv).filter((k) => k.startsWith("asistan_is:") && kv[k]), duzeltme = islemler.filter((v) => v.is === "senaryo_degistir");
  if (!isler.length && !duzeltme.length) return null;
  const kuyruk = JSON.parse(kv.uret_kuyruk || "[]"), ornek = kuyruk[0] || {};
  for (const v of [...isler.map((k) => JSON.parse(kv[k])), ...duzeltme]) {
    const alan = { ...(v.sure && { sure: v.sure }), ...(v.bicim && { yayin_turu: v.bicim }), ...(v.altyazi && { altyazi: v.altyazi }), ...(v.kalite && { cozunurluk: v.kalite }), ...(v.ses && { anlatici: v.ses }) }, eski = kuyruk.find((k) => k.id === v.id) || kuyruk[Number(v.id) - 1];
    if (v.is === "video_ekle") kuyruk.push({ ...ornek, id: v.kimlik, konu: v.konu, baslik: v.konu, istek: v.istek || v.konu, sure: 15, tarih: new Date(ts).toISOString(), ...alan });
    else if (eski) Object.assign(eski, alan, v.metin && { istek: [eski.istek, v.metin].filter(Boolean).join(". ") });
  }
  return { ...Object.fromEntries(isler.map((k) => [k, null])), uret_kuyruk: JSON.stringify(kuyruk) };
}

const mesajYaz = (m) => [m.metin.replace(/<[^>]+>/g, ""), m.tuslar.length && `[${m.tuslar.map((t) => t.yazi).join("] [")}]`].filter(Boolean).join("\n");

/** Botun listeden seçtirdiği kısa çağrılar: sorunun bilgi konusu (bilgi_defteri.js konuIstemi) ve tanımadığı sözün anlamı (niyet.js niyetIstemi). Yönergeleri asistanınkinden başkadır. */
const konuSorusu = (x) => [konuIstemi, niyetIstemi].some((f) => x.messages[0].content === f("")[0].content);
/** Model işi çağırmak yerine {"islemler": [...]} diye yazabiliyor, bot onu okuyup yapıyor (asistan.js yazilanCagri). Burada da iş sayılır, yoksa doğru yapılan iş yanlış görünür. */
const yaziyiCagir = (m) => {
  if (m.tool_calls?.length || !/"(?:islemler|is)"\s*:/.test(m.content)) return m;
  try {
    const v = JSON.parse(m.content.slice(m.content.indexOf("{"), m.content.lastIndexOf("}") + 1));
    return { ...m, content: "", tool_calls: [{ id: "yazi", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler: Array.isArray(v.islemler) ? v.islemler : [v] }) } }] };
  } catch {
    return m; // yarım çağrı: bot sıradaki modele geçer, ölçüm yazıyı olduğu gibi görür
  }
};

/** Tek mesaj ya da düğme. sor(mesajlar, araclar): { metin, cagri } ya da { hata }. ilkIs: ilk iş çağrısında durulur, iş çalıştırılmaz. Dönen: { yanit, isler, cagrilar, kusur, kv, tuslar } */
export async function birMesaj(klasor, yaz, sor, { kv, tuslar = [], ts = Date.parse("2026-12-28T09:00:00Z"), ilkIs = false }) {
  const sohbet = [], dugme = tuslar.find((t) => t.komut && t.yazi === yaz);
  const kaset = ornekKaset(dugme ? { dokun: dugme.komut } : { yaz }, { ts, kv });
  for (;;) {
    const s = await oynat(klasor, { ...kaset, sohbet });
    const soru = s.sorulan?.[sohbet.length];
    const isler = sohbet.flatMap((m) => (m.tool_calls || []).map((c) => `${c.function?.name} ${c.function?.arguments}`.slice(0, 300)));
    const cagrilar = sohbet.flatMap((m) => m.tool_calls || []);
    if (ilkIs && cagrilar.some((c) => !["bak", "ara"].includes(c.function?.name))) return { yanit: "", isler, cagrilar, kusur: "", kv, tuslar };
    const asistan = (s.sorulan || []).slice(0, sohbet.length).find((x) => !konuSorusu(x));
    const senaryo = asistan && soru && !konuSorusu(soru) && soru.messages[0].content !== asistan.messages[0].content; // yönergesi başka: soran asistan değil, senaryoyu yazan
    if (!soru || senaryo || (s.sorulan || []).slice(0, sohbet.length).filter((x) => !konuSorusu(x)).length >= EN_COK_SORU) {
      const yazilan = senaryo && yazilmisSay(s.kv, ts, cagrilar.flatMap((c) => { try { return JSON.parse(c.function.arguments).islemler || []; } catch { return []; } }));
      const yanit = s.cokme ? "" : s.mesajlar.filter((m) => !yazilan || !/senaryoyu tamamlayamadı|Senaryo (?:yeniden )?yazılıyor|şu an yanıt veremedi/.test(m.metin)).map(mesajYaz).concat(yazilan ? "(sınav: senaryo yazılmış sayıldı)" : []).join("\n---\n").slice(0, 1500);
      // İşin ya da ekranın kendi yazısı ölçülmez, yalnız modelin kendi sözü.
      const sozu = sohbet.at(-1)?.tool_calls ? "" : sohbet.at(-1)?.content || "";
      const silinen = Object.fromEntries(Object.keys(kaset.kv).filter((k) => !(k in s.kv)).map((k) => [k, null]));
      return { yanit, isler, cagrilar, soruldu: Boolean(asistan), kusur: s.cokme || (sozu ? konusmaKusuru(sozu) : yanit ? "" : "yanıt yok"), kv: { ...silinen, ...s.kv, ...yazilan }, tuslar: s.mesajlar.flatMap((m) => m.tuslar) };
    }
    const y = await sor(soru.messages, soru.tools);
    if (y.hata) return { yanit: "", isler, cagrilar, hata: y.hata, kusur: y.hata, kv, tuslar };
    sohbet.push(yaziyiCagir({ role: "assistant", content: y.metin || "", ...(y.cagri && { tool_calls: y.cagri }) }));
  }
}

/** Mesajlar aynı sohbette sırayla gider: bot öncekileri ve öğrendiklerini hatırlar. gor(mesaj, sonuç) her yanıttan sonra çağrılır. */
export const sohbetEt = (dosyalar, mesajlar, sor, gor = () => {}) =>
  kopyada(dosyalar, async (klasor) => {
    const sonuc = [];
    let durum = {};
    for (const yaz of mesajlar) {
      const s = await birMesaj(klasor, yaz, sor, durum);
      gor(yaz, s);
      sonuc.push(s);
      durum = { kv: s.kv, tuslar: s.tuslar, ts: (durum.ts || Date.parse("2026-12-28T09:00:00Z")) + 60000 };
    }
    return sonuc;
  });
