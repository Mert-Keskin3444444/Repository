// Asistanın konuşmasının ölçümü: uydurma kayıtla dolu bota günlük dille sorular yazılır, yanıtı canlıdaki küçük model verir. Bot kafeste çalışır,
// ağa çıkmaz: sorduğu soru dışarı alınır, yanıtı kasete konup aynı mesaj baştan oynatılır. Kullanım: olcum.mjs, secim "sohbet".
import { kopyada, oynat } from "./is.mjs";
import { ornekKaset } from "./ornek.mjs";

/** Mert'in yazım biçiminde sorular. Yeni video isteği yoktur: senaryo yazımı ölçümün bütün hakkını yer. */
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

/** Kuralların makineyle görülebilenleri: kısa, sade, boş yere "yaptım" demeyen yanıt. Kusursuzsa "". */
export function konusmaKusuru(yanit) {
  if (!yanit.trim()) return "yanıt yok";
  const cumle = yanit.split(/(?<=[.!?…])\s+|\n+/).filter((s) => /\p{L}{2}/u.test(s)).length;
  if (cumle > EN_COK_CUMLE) return `uzun: ${cumle} cümle`;
  if (/\*\*|^#+ |^\s*\|/m.test(yanit)) return "markdown var";
  if (/(?:^|\s)\/[a-z]\w+/.test(yanit)) return "komut adı var";
  if (/\b(?:undefined|NaN|null|JSON|API|DURUM|webhook|kv)\b/.test(yanit)) return `teknik sözcük var: ${yanit.match(/\b(?:undefined|NaN|null|JSON|API|DURUM|webhook|kv)\b/)[0]}`;
  return "";
}

/** sor(mesajlar, araclar): { metin, cagri } ya da { hata }. Dönen: { yanit, isler, kusur } */
export async function sohbetEt(dosyalar, yaz, sor) {
  return kopyada(dosyalar, async (klasor) => {
    const sohbet = [];
    for (;;) {
      const s = await oynat(klasor, { ...ornekKaset({ yaz }), sohbet });
      const soru = s.sorulan?.[sohbet.length];
      const isler = sohbet.flatMap((m) => (m.tool_calls || []).map((c) => `${c.function?.name} ${c.function?.arguments}`.slice(0, 300)));
      if (!soru || sohbet.length >= EN_COK_SORU) {
        const yanit = (s.cokme ? "" : s.mesajlar.map((m) => [m.metin.replace(/<[^>]+>/g, ""), m.tuslar.length && `[${m.tuslar.map((t) => t.yazi).join("] [")}]`].filter(Boolean).join("\n")).join("\n---\n")).slice(0, 1500);
        // İşin ya da ekranın kendi yazısı ölçülmez, yalnız modelin kendi sözü.
        const sozu = sohbet.at(-1)?.tool_calls ? "" : sohbet.at(-1)?.content || "";
        return { yanit, isler, kusur: s.cokme || (sozu ? konusmaKusuru(sozu) : yanit ? "" : "yanıt yok") };
      }
      const y = await sor(soru.messages, soru.tools);
      if (y.hata) return { yanit: "", isler, kusur: y.hata };
      sohbet.push({ role: "assistant", content: y.metin || "", ...(y.cagri && { tool_calls: y.cagri }) });
    }
  });
}
