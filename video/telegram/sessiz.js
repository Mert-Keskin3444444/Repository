/**
 * Sessiz saatler (/sessiz): Mert'in seçtiği saatlerde mesajlar yine gelir ama telefon ötmez. Açık pod, azalan bakiye, kapanan YouTube
 * oturumu gibi beklemesi para ya da yayın kaybettiren haberler her saatte öter: gönderen, mesaja acil: true koyar (panel.js ciz'de o.acil).
 * Uygulayan yer tektir: cloudflare_worker.js tgCall.
 */
import { ANA, ciz, dugme, ist } from "./panel.js";

const KAYIT = "sessiz"; // { bas, bit }: Türkiye saatiyle gece yarısından dakika; kayıt yoksa kapalı
const HAZIR = ["22:00-07:00", "23:00-08:00", "00:00-09:00", "01:00-10:00"];
const ISTEM = "🌙 Hangi saatler sessiz olsun?";

let ara = null; // tgCall'a env gelmez; her istek başında anahtarliEnv tazeler, botun tek kullanıcısı vardır
export const sessizYukle = async (env) => { ara = JSON.parse((await env.CHAT_MEMORY.get(KAYIT)) || "null"); };

export function sessizMi(ts = Date.now()) {
  if (!ara) return false;
  const t = ist(ts), dk = t.getUTCHours() * 60 + t.getUTCMinutes();
  return ara.bas < ara.bit ? dk >= ara.bas && dk < ara.bit : dk >= ara.bas || dk < ara.bit;
}

const saatYaz = (dk) => `${String(Math.floor(dk / 60)).padStart(2, "0")}:${String(dk % 60).padStart(2, "0")}`;
export const sessizAdi = (x = ara) => (x ? `${saatYaz(x.bas)}-${saatYaz(x.bit)}` : "kapalı");

/** "23:00-08:00", "23 8", "11-8", "gece 11 ile sabah 8 arası", "gece yarısından 9'a kadar" → { bas, bit }; iki saat anlaşılmıyorsa null. */
export function araOku(metin) {
  const t = String(metin).toLocaleLowerCase("tr").replace(/gece yar[ıi]s[ıi]/g, "00:00 ");
  const saatler = [...t.matchAll(/(?:(gece|akşam|aksam|öğleden sonra|sabah)\s*(?:saat\s*)?)?(?<![\d:.])(\d{1,2})(?:[:.](\d{2}))?(?!\d)/g)].map(([, ne, s, d = "0"]) => {
    let saat = Number(s);
    if (ne && ne !== "sabah") saat = saat === 12 && ne === "gece" ? 0 : saat < 12 && (ne !== "gece" || saat > 5) ? saat + 12 : saat; // "gece 2" 02:00'dir, "gece 11" 23:00
    return saat <= 24 && Number(d) < 60 ? (saat % 24) * 60 + Number(d) : null;
  });
  let [bas, bit] = saatler;
  if (saatler.length !== 2 || saatler.includes(null) || bas === bit) return null;
  if (bit < bas && bas < 13 * 60 && !/gece|akşam|aksam|sabah|öğle/.test(t)) bas = (bas + 720) % 1440; // "11-8" gece 11'dir, sabah 11 değil
  return { bas, bit };
}

async function sessizEkrani(o, istek) {
  let not = null;
  if (/^(?:kapat|kapalı|kapali|kaldır|kaldir)/i.test(istek)) {
    ara = null;
    await o.env.CHAT_MEMORY.delete(KAYIT);
    not = "🔔 Sessiz saatler kapandı, her mesaj öter.";
  } else if (istek) {
    const yeni = araOku(istek);
    if (yeni) {
      ara = yeni;
      await o.env.CHAT_MEMORY.put(KAYIT, JSON.stringify(yeni));
      not = `✅ ${sessizAdi()} arası telefonun ötmez.`;
    } else not = "⚠️ Saatleri anlayamadım. Örnek: 23:00-08:00";
  }
  const secenek = HAZIR.map((x) => dugme(`${x === sessizAdi() ? "✅ " : ""}${x}`, `/sessiz ${x}`));
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🌙 <b>SESSİZ SAATLER</b>",
      "",
      `Şu an: <b>${sessizAdi()}</b>`,
      "Bu saatlerde mesajlar yine gelir ama telefonun ötmez: biten video, rapor, yorum, hatırlatma.",
      "",
      "🔔 Açık unutulan pod, azalan bakiye ve kapanan YouTube oturumu her saatte öter.",
    ],
    [secenek.slice(0, 2), secenek.slice(2), [dugme("✍️ Kendim Yazayım", "/sessiz yaz", "primary"), ara ? dugme("🔔 Kapat", "/sessiz kapat") : null].filter(Boolean), [dugme("⬅ Bildirimler", "/bildirimler"), ANA]]
  );
}

export async function sessizKomutu(cmd, parts, o) {
  if (cmd !== "/sessiz") return false;
  if (parts[1] === "yaz") {
    await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `${ISTEM}\nBu mesaja yanıt olarak yaz: 23:00-08:00 ya da "gece 11 ile sabah 8 arası" gibi.`, reply_markup: { force_reply: true, input_field_placeholder: "23:00-08:00" } });
  } else await sessizEkrani(o, parts.slice(1).join(" "));
  return true;
}

/** Saat isteminin yanıtıysa kaydeder. */
export async function sessizYaniti(o, istem, metin) {
  if (!String(istem || "").startsWith(ISTEM) || metin.startsWith("/")) return false;
  await sessizEkrani(o, metin);
  return true;
}
