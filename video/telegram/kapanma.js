/**
 * Podun kapanması. İş bitince pod kendini siler (otonom_daemon.py); ne kadar boş bekleyeceğini Mert buradan yazar ve pod süreyi her
 * kuyruk sorgusunda /kuyruk_api'den okur, açıkken değişse de geçerlidir. Pod kendini kapatamazsa bostaKalaniKapat kapatır.
 */
import { ANA, ciz, dugme, para } from "./panel.js";
import { podDurdur } from "./runpod.js";

const KAYIT = "pod_bosta_sn";
const VARSAYILAN_SN = 60;
const EN_AZ_SN = 30; // pod kuyruğa 5 saniyede bir bakar: daha kısası art arda gelen iki işin arasında da kapatırdı
const EN_COK_SN = 3600;
const A40_SAAT = 0.59;
const HAZIR = [30, 60, 120, 300, 600, 1800];
const ISTEM = "⏱ Pod boşta kaç saniye ya da dakika beklesin?";
const PAY_MS = 12 * 60000; // zamanlayıcı 15 dakikada bir bakar: pod kendi süresinin üstüne en az bir tur bekler, arşive yollanan video yarım kalmaz

export const bostaSn = async (env, kvGet) => Number(await kvGet(env, KAYIT)) || VARSAYILAN_SN;
export const sureAdi = (sn) => (sn < 60 || sn % 60 ? `${sn < 60 ? "" : `${Math.floor(sn / 60)} dk `}${sn % 60} sn` : `${sn / 60} dk`);

/** "90", "90 sn", "5 dakika", "1,5 dk", "yarım saat" → saniye; süre yoksa null. Birimsiz sayı 30'dan küçükse dakikadır. */
export function sureOku(metin) {
  const t = String(metin).toLocaleLowerCase("tr").replace(/yarım saat/, "30 dk").replace(/bir(?= (?:sa|da|dk))/, "1");
  const [, sayi, birim = ""] = t.match(/(\d+(?:[.,]\d+)?)\s*(saniye|sn|dakika|dk|saat|sa)?/) || [];
  if (!sayi) return null;
  const n = Number(sayi.replace(",", "."));
  const kat = /^sa(?:at)?$/.test(birim) ? 3600 : /^d/.test(birim) || (!birim && n < EN_AZ_SN) ? 60 : 1;
  return Math.round(n * kat);
}

async function kapanmaEkrani(o, metin) {
  const { env, a } = o;
  let sn = await bostaSn(env, a.kvGet);
  let not = null;
  if (metin) {
    const yeni = sureOku(metin);
    if (yeni === null) not = "⚠️ Süreyi anlayamadım. Örnek: 90 saniye, 5 dakika.";
    else if (yeni < EN_AZ_SN || yeni > EN_COK_SN) not = `⚠️ Süre ${sureAdi(EN_AZ_SN)} ile ${sureAdi(EN_COK_SN)} arasında olabilir, değişmedi.`;
    else {
      sn = yeni;
      await env.CHAT_MEMORY.put(KAYIT, String(sn));
      not = `✅ Pod artık işi bitince ${sureAdi(sn)} bekleyip kapanacak.`;
    }
  }
  const secenek = HAZIR.map((x) => dugme(`${x === sn ? "✅ " : ""}${sureAdi(x)}`, `/kapanma ${x} sn`));
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "⏱ <b>POD NE ZAMAN KAPANSIN?</b>",
      "",
      `İş bitince boş bekleme: <b>${sureAdi(sn)}</b> (en çok ${para((sn * A40_SAAT) / 3600)} tutar)`,
      "Bu süre içinde yeni iş gelmezse pod kendini siler. Kendini kapatamazsa ben kapatırım. Üretim sürerken hiç kapanmaz.",
    ],
    [secenek.slice(0, 3), secenek.slice(3), [dugme("✍️ Süreyi Kendim Yazayım", "/kapanma yaz", "primary")], [dugme("⬅ Ayarlar", "/ayarlar"), ANA]]
  );
}

export async function kapanmaKomutu(cmd, parts, o) {
  if (cmd !== "/kapanma") return false;
  if (parts[1] === "yaz") {
    await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `${ISTEM}\nBu mesaja yanıt olarak yaz: 90 saniye, 3 dakika gibi.`, reply_markup: { force_reply: true, input_field_placeholder: "Örn: 3 dakika" } });
  } else await kapanmaEkrani(o, parts.slice(1).join(" "));
  return true;
}

/** Süre isteminin yanıtıysa kaydeder. */
export async function kapanmaYaniti(o, istem, metin) {
  if (!String(istem || "").startsWith(ISTEM) || metin.startsWith("/")) return false;
  await kapanmaEkrani(o, metin);
  return true;
}

/** Üretecek işi olmayan açık üretim podunu kapatır. isVar: kuyrukta podun göreceği iş ya da süren üretim. Hâlâ açık olanları döndürür. */
export async function bostaKalaniKapat(o, pods, isVar) {
  const { env, a } = o;
  const kalan = [];
  for (const p of pods) {
    const k = `pod_bos:${p.id}`;
    const ilk = Number(await a.kvGet(env, k, "0"));
    if (isVar || !String(p.name || "").startsWith("mert-engine")) {
      if (ilk) await env.CHAT_MEMORY.delete(k);
      kalan.push(p);
      continue;
    }
    if (!ilk) await env.CHAT_MEMORY.put(k, String(Date.now()), { expirationTtl: 86400 });
    if (!ilk || Date.now() - ilk < PAY_MS + (await bostaSn(env, a.kvGet)) * 1000) continue; // kendi kapanması beklenir
    const { ok, hata } = await podDurdur(env, p.id);
    if (ok) await env.CHAT_MEMORY.delete(k);
    await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
      chat_id: env.TELEGRAM_USER_ID,
      text: ok
        ? `🛑 ${p.name} (${p.id}) işi bittiği hâlde ${Math.round((Date.now() - ilk) / 60000)} dakikadır açıktı, bakiyen erimesin diye kapattım.`
        : `🚨 ${p.name} (${p.id}) boşta duruyor ve KAPATILAMADI: ${hata}`,
      ...(ok ? {} : { reply_markup: { inline_keyboard: [[{ text: "🛑 Hepsini Kapat", callback_data: "/hepsinikapat" }, { text: "🖥 Podlar", callback_data: "/podlar" }]] } }),
    });
  }
  return kalan;
}
