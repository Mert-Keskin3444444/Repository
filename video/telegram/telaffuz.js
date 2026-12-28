/**
 * Okunuş defteri (/telaffuz): anlatıcının yanlış okuduğu ad ya da kelime bir kez "yazılışı = okunuşu" diye yazılır, sonraki bütün videolarda
 * öyle okunur. Altyazıda ve başlıkta özgün yazılışı kalır.
 *
 * Defter işe yazılmaz: pod kuyruğu her sorduğunda günceli gider, kuyrukta bekleyen videolar da doğru okunur (video/runpod/tts.py okunuslar).
 */
import { ANA, ciz, dugme, e } from "./panel.js";

const KAYIT = "okunus"; // [[yazılışı, okunuşu]]
const ISTEM = "🗣 OKUNUŞ YAZ";
const EN_COK = 30, BOY = 40, SAYFA = 10;

export const okunusOku = (env, kvGet) => kvGet(env, KAYIT, [], "json");
const kucuk = (x) => x.toLocaleLowerCase("tr");
const temiz = (x) => String(x || "").normalize("NFC").replace(/["“”<>]/g, "").replace(/\s+/g, " ").trim();

/** "Shakespeare = Şekspir" satırları → [[yazılışı, okunuşu]]. Okunuş sese gider: harf, boşluk, kesme ve kısa çizgi dışında bir şey alınmaz. */
export function okunusCoz(metin) {
  return String(metin || "").split("\n").map((s) => s.split(/\s*(?:=|→|->)\s*/).map(temiz))
    .filter((x) => x.length === 2 && x.every((p) => p.length <= BOY) && /[\p{L}\p{N}]/u.test(x[0]) && /^\p{L}[\p{L}' -]*$/u.test(x[1]));
}

async function defterEkrani(o, defter, not = "") {
  const son = defter.slice(-SAYFA);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🗣 <b>OKUNUŞ DEFTERİ</b>",
      "",
      "Anlatıcı bir adı yanlış okursa doğrusunu buraya yaz. Bundan sonra üretilen bütün videolarda öyle okunur, altyazıda yazılışı değişmez.",
      defter.length ? "" : null,
      ...defter.map(([a, b]) => `• ${e(a)} → <b>${e(b)}</b>`),
    ],
    [
      defter.length < EN_COK ? [dugme("➕ Okunuş Ekle", "/telaffuz ekle", defter.length ? undefined : "primary")] : null,
      ...Array.from({ length: Math.ceil(son.length / 2) }, (_, i) => son.slice(i * 2, i * 2 + 2).map(([a], j) => dugme(`🗑 ${a.slice(0, 24)}`, `/telaffuz sil ${defter.length - son.length + i * 2 + j + 1}`))),
      [dugme("⬅ Anlatıcı", "/video_ayar anlatici"), ANA],
    ]
  );
}

export async function telaffuzKomutu(cmd, parts, o) {
  if (cmd !== "/telaffuz") return false;
  const { env, a } = o, is = String(parts[1] || "").toLowerCase();
  if (is === "ekle") {
    await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
      chat_id: o.chatId,
      text: `${ISTEM}\nYanlış okunan kelimeyi ve Türkçe okunuşunu, arasına eşittir koyarak bu mesaja yanıt olarak yaz. Birkaç kelimeyi alt alta yazabilirsin.\n\nShakespeare = Şekspir\nNew York = Nüv York`,
      reply_markup: { force_reply: true, input_field_placeholder: "Shakespeare = Şekspir" },
    });
    return true;
  }
  const defter = await okunusOku(env, a.kvGet);
  const silinen = is === "sil" ? defter[Number(parts[2]) - 1] : null;
  const yeni = silinen ? defter.filter((x) => x !== silinen) : defter;
  if (silinen) await env.CHAT_MEMORY.put(KAYIT, JSON.stringify(yeni));
  await defterEkrani(o, yeni, silinen ? `✅ ${e(silinen[0])} silindi, yazıldığı gibi okunur.` : "");
  return true;
}

export async function telaffuzYaniti(o, istem, metin) {
  if (!String(istem || "").startsWith(`${ISTEM}\n`) || metin.startsWith("/")) return false;
  const { env, a } = o, defter = await okunusOku(env, a.kvGet), gelen = okunusCoz(metin);
  // Aynı kelime yeniden yazılırsa yenisi geçer
  const yeni = [...defter.filter(([x]) => !gelen.some(([y]) => kucuk(x) === kucuk(y))), ...gelen].slice(0, EN_COK);
  if (!gelen.length) await defterEkrani(o, defter, "⚠️ Bunu anlayamadım, kaydetmedim. Şöyle yaz: Shakespeare = Şekspir (okunuşta yalnız harf olur).");
  else {
    await env.CHAT_MEMORY.put(KAYIT, JSON.stringify(yeni));
    await defterEkrani(o, yeni, `✅ ${gelen.length} okunuş kaydedildi.`);
  }
  return true;
}
