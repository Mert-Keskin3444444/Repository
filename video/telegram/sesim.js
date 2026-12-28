/**
 * Kendi sesim (/sesim): Mert ekrandaki metni bir kez sesli okur; isterse sonraki videoları onun sesi anlatır.
 *
 * Kayıt yalnız Telegram'da o anda konuşularak alınır: iletilen ses, dosya ya da metne uymayan söz kabul edilmez. Böylece başkasının sesi
 * kopyalanamaz ve motora kayıtla birlikte verilen söz (video/otonom_tts.py kayit_sozu) doğru olur. Kayıt KV'de durur, iş yalnız sözü taşır;
 * pod sesi /kuyruk_api/sesim adresinden alır. Silince kuyruktaki işleri bugünkü anlatıcı okur.
 */
import { ANA, ciz, dugme, tarih } from "./panel.js";

const AYAR = "sesim"; // { acik, soz, sn, ts }
const KAYIT = "sesim_kayit"; // base64 ogg
const ISTEM = "🎤 SESİNİ TANIT";
const OKUNACAK = "Merhaba, bu benim kendi sesim. Size öyle bir hikâye anlatacağım ki, inanamayacaksınız! Hazır mısınız? O zaman arkanıza yaslanın, başlıyoruz.";
const EN_AZ_SN = 7, EN_COK_SN = 18, EN_BUYUK = 1000000; // motor saniyede 7-24 harf dışındaki okumayı kullanmaz (otonom_audio.kendi_kaydi)
const TUTMA = 0.8; // okunan metnin en az bu kadarı duyulmalı

const kelimeler = (x) => String(x || "").toLocaleLowerCase("tr").replaceAll("â", "a").match(/[\p{L}\p{N}]+/gu) || [];

/** Söylenmesi gerekenin ne kadarı aynı sırayla duyuldu: 0-1. */
export function sozTutuyor(beklenen, duyulan) {
  const a = kelimeler(beklenen), b = kelimeler(duyulan);
  let satir = Array(b.length + 1).fill(0);
  for (const x of a) satir = b.reduce((yeni, y, j) => [...yeni, x === y ? satir[j] + 1 : Math.max(yeni[j], satir[j + 1])], [0]);
  return satir[b.length] / Math.max(a.length, b.length, 1);
}

/** Açıksa işe yazılacak kayıt sözü; kapalıysa ya da kayıt yoksa undefined. */
export const sesimSozu = async (env, kvGet) => {
  const x = await kvGet(env, AYAR, null, "json");
  return x?.acik ? x.soz : undefined;
};

async function sesimEkrani(o, x, not = "") {
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🎤 <b>KENDİ SESİM</b>",
      "",
      x ? `Durum: <b>${x.acik ? "🟢 videolarını senin sesin anlatıyor" : "⚪ kapalı"}</b>\nKayıt: ${x.sn} sn • ${tarih(x.ts)}` : "Bir kez kısa bir metin oku, videolarını senin sesin anlatsın.",
      "",
      "Seçtiğin anlatıcı havası o zaman yalnız müziği belirler. Konuşmalı videolarda kişiler kendi sesleriyle konuşur.",
    ],
    x
      ? [[dugme(x.acik ? "⚪ Kapat" : "🟢 Videoları Ben Anlatayım", `/sesim ${x.acik ? "kapat" : "ac"}`, x.acik ? undefined : "success")], [dugme("🎤 Yeniden Kaydet", "/sesim kaydet"), dugme("🗑 Kaydı Sil", "/sesim sil", "danger")], [dugme("⬅ Anlatıcı", "/video_ayar anlatici"), ANA]]
      : [[dugme("🎤 Sesimi Tanıt", "/sesim kaydet", "primary")], [dugme("⬅ Anlatıcı", "/video_ayar anlatici"), ANA]]
  );
}

/** Kendi ses komutuysa çalıştırıp true döner. */
export async function sesimKomutu(cmd, parts, o) {
  if (cmd !== "/sesim") return false;
  const { env, a } = o, kv = env.CHAT_MEMORY, is = String(parts[1] || "").toLowerCase();
  if (is === "kaydet") {
    await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
      chat_id: o.chatId,
      text: `${ISTEM}\nSessiz bir yerde, telefonu bir karış uzakta tutup bu mesaja sesli mesajla yanıt ver ve şunu canlı canlı, cümle aralarında kısacık durarak oku:\n\n${OKUNACAK}`,
      reply_markup: { force_reply: true, input_field_placeholder: "Mikrofona basılı tut ve oku" },
    });
    return true;
  }
  let x = await a.kvGet(env, AYAR, null, "json"), not = "";
  if (is === "sil" && x) {
    await kv.delete(KAYIT);
    await kv.delete(AYAR);
    x = null;
    not = "✅ Ses kaydın silindi. Videoları yine hazır anlatıcılar okur.";
  } else if (x && (is === "ac" || is === "kapat")) {
    x = { ...x, acik: is === "ac" };
    await kv.put(AYAR, JSON.stringify(x));
    not = x.acik ? "✅ Bundan sonra eklenen videoları senin sesin anlatacak." : "✅ Videoları yine hazır anlatıcılar okuyacak.";
  }
  await sesimEkrani(o, x, not);
  return true;
}

/** Ses tanıtma isteminin yanıtıysa kaydı alır. yaziyaDok: (file_id) → { text, error }. */
export async function sesimYaniti(o, msg, yaziyaDok) {
  if (!String(msg?.reply_to_message?.text || "").startsWith(`${ISTEM}\n`) || String(msg.text || "").startsWith("/")) return false;
  const { env, a } = o, ses = msg.voice;
  const olmadi = async (neden) => {
    await ciz(o, [`⚠️ ${neden}`], [[dugme("🎤 Yeniden Dene", "/sesim kaydet", "primary")], [dugme("⬅ Kendi Sesim", "/sesim"), ANA]]);
    return true;
  };
  if (!ses || msg.forward_origin) return olmadi("Kaydı o mesaja yanıt olarak, mikrofona basılı tutup kendin konuşarak gönder.");
  if (ses.duration < EN_AZ_SN || ses.duration > EN_COK_SN || ses.file_size > EN_BUYUK) return olmadi(`Kayıt ${ses.duration} sn sürdü. Metnin tamamını, 8-12 saniyede oku.`);
  const { text: duyulan, error } = await yaziyaDok(ses.file_id).catch(() => ({}));
  if (!duyulan) return olmadi(`Ses yazıya dökülemedi, kaydetmedim: ${String(error || "yanıt yok").replace(/[<>&]/g, " ").slice(0, 120)}`);
  const tutma = sozTutuyor(OKUNACAK, duyulan);
  if (tutma < TUTMA) return olmadi(`Okunan söz metne uymadı, kaydetmedim. Duyduğum: "${duyulan.replace(/[<>&]/g, " ").slice(0, 200)}"`);
  const yol = (await a.tgCall(env.TELEGRAM_BOT_TOKEN, "getFile", { file_id: ses.file_id }))?.result?.file_path;
  // Hata yutulur: adresinde botun anahtarı var, hata defterine düşmesin.
  const r = yol && (await fetch(`https://api.telegram.org/file/bot${env.TELEGRAM_BOT_TOKEN}/${yol}`, { signal: AbortSignal.timeout(15000) }).catch(() => null));
  if (!r?.ok) return olmadi("Kayıt Telegram'dan indirilemedi.");
  const bayt = new Uint8Array(await r.arrayBuffer());
  let ikili = "";
  for (let i = 0; i < bayt.length; i += 8192) ikili += String.fromCharCode(...bayt.subarray(i, i + 8192));
  // Bir kelimeyi farklı söylediyse motora gerçekten söylediği verilir: kayıtla söz ayrılırsa ilk cümle bozuk çıkar.
  const eski = await a.kvGet(env, AYAR, null, "json");
  const x = { acik: Boolean(eski?.acik), soz: tutma === 1 ? OKUNACAK : duyulan.replace(/\s+/g, " ").trim().slice(0, 400), sn: ses.duration, ts: Date.now() };
  await env.CHAT_MEMORY.put(KAYIT, btoa(ikili));
  await env.CHAT_MEMORY.put(AYAR, JSON.stringify(x));
  await sesimEkrani(o, x, `✅ Sesini tanıdım. ${x.acik ? "Bundan sonra eklenen videolarda bu kayıt kullanılır." : "Videoları sen anlatmak istersen aşağıdan aç."} Nasıl çıktığını ilk videoda duyacaksın.`);
  return true;
}

/** Podun istediği ham kayıt. */
export async function sesimKaydi(env) {
  const x = await env.CHAT_MEMORY.get(KAYIT);
  return x ? new Response(Uint8Array.from(atob(x), (h) => h.charCodeAt(0)), { headers: { "Content-Type": "audio/ogg" } }) : new Response("kayıt yok", { status: 404 });
}
