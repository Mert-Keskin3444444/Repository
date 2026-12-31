/**
 * Podun kapanması. İş bitince pod kendini siler (otonom_daemon.py); ne kadar boş bekleyeceğini Mert buradan yazar ve pod süreyi her
 * kuyruk sorgusunda /kuyruk_api'den okur, açıkken değişse de geçerlidir. Pod kendini kapatamazsa bostaKalaniKapat kapatır.
 */
import { ANA, ciz, dugme, para } from "./panel.js";
import { KART_SAAT, podDurdur } from "./runpod.js";

const KAYIT = "pod_bosta_sn";
const VARSAYILAN_SN = 60;
const EN_AZ_SN = 30; // pod kuyruğa 5 saniyede bir bakar: daha kısası art arda gelen iki işin arasında da kapatırdı
const EN_COK_SN = 3600;
const HAZIR = [30, 60, 120, 300, 600, 1800];
const ISTEM = "⏱ Pod boşta kaç saniye ya da dakika beklesin?";
const PAY_MS = 12 * 60000; // zamanlayıcı 15 dakikada bir bakar: pod kendi süresinin üstüne en az bir tur bekler, arşive yollanan video yarım kalmaz
const MESGUL_MS = 45 * 60000; // denemeden sonraki ek çizim en çok 40 dakika sürer (otonom_daemon.py KIYAS_SEC); pod başlarken bir kez haber verir

export const bostaSn = async (env, kvGet) => Number(await kvGet(env, KAYIT)) || VARSAYILAN_SN;
export const sureAdi = (sn) => (sn < 60 || sn % 60 ? `${sn < 60 ? "" : `${Math.floor(sn / 60)} dk `}${sn % 60} sn` : `${sn / 60} dk`);

const BIRLER = { bir: 1, iki: 2, uc: 3, dort: 4, bes: 5, alti: 6, yedi: 7, sekiz: 8, dokuz: 9 };
const ONLAR = { on: 10, yirmi: 20, otuz: 30, kirk: 40, elli: 50, altmis: 60, yetmis: 70, seksen: 80, doksan: 90 };
const YAZIYLA = new RegExp(`\\b(?:(${Object.keys(ONLAR).join("|")})\\b ?)?(?:(${Object.keys(BIRLER).join("|")})\\b)?(?= ?(?:bucuk )?(?:sn|saniye|dk|dakika|saat))`, "g");
const kati = (birim) => (birim[0] === "d" ? 60 : birim.startsWith("sa") && birim !== "saniye" ? 3600 : 1);

/** "90", "90 sn", "5 dakika", "1,5 dk", "1 dk 30 sn", "bir buçuk dakika", "yarım saat" → saniye; süre yoksa null. Birimsiz sayı 30'dan küçükse dakikadır. */
export function sureOku(metin) {
  const t = String(metin).toLocaleLowerCase("tr").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i").replace(/\s+/g, " ")
    .replace(/yarim saat/g, "30 dk").replace(/ceyrek saat/g, "15 dk").replace(/yarim (?=dakika|dk)/g, "0.5 ")
    .replace(YAZIYLA, (tam, on, bir) => (on || bir ? String((ONLAR[on] || 0) + (BIRLER[bir] || 0)) : tam))
    .replace(/(\d+) ?bucuk/g, "$1.5").replace(/\b(\d+):(\d\d)\b/g, "$1 dk $2 sn");
  const parcalar = [...t.matchAll(/(\d+(?:[.,]\d+)?) ?(saniye|sn|dakika|dk|saat|sa\b)?/g)].map((m) => ({ n: Number(m[1].replace(",", ".")), birim: m[2], bas: m.index, son: m.index + m[0].length }));
  if (!parcalar.length) return null;
  const ilk = parcalar.findIndex((p) => p.birim);
  if (ilk < 0) return Math.round(parcalar[0].n * (parcalar[0].n < EN_AZ_SN ? 60 : 1));
  let onceki = { ...parcalar[ilk], kat: kati(parcalar[ilk].birim) };
  let toplam = onceki.n * onceki.kat;
  // "1 dk 30 sn", "1 dakika 30": hemen ardından gelen daha küçük birim eklenir.
  for (const p of parcalar.slice(ilk + 1)) {
    const kat = p.birim ? kati(p.birim) : onceki.kat / 60;
    if (kat < 1 || kat >= onceki.kat || !/^ ?(?:ve )?$/.test(t.slice(onceki.son, p.bas))) break;
    toplam += p.n * kat;
    onceki = { ...p, kat };
  }
  return Math.round(toplam);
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
      `İş bitince boş bekleme: <b>${sureAdi(sn)}</b> (en çok ${para((sn * KART_SAAT) / 3600)} tutar)`,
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
    if (Date.now() - Number(await a.kvGet(env, `pod_nabiz:mesgul_${p.id}`, "0")) < MESGUL_MS) continue;
    const { ok, hata } = await podDurdur(env, p.id);
    if (ok) await env.CHAT_MEMORY.delete(k);
    await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
      chat_id: env.TELEGRAM_USER_ID,
      acil: !ok,
      text: ok
        ? `🛑 ${p.name} (${p.id}) işi bittiği hâlde ${Math.round((Date.now() - ilk) / 60000)} dakikadır açıktı, bakiyen erimesin diye kapattım.`
        : `🚨 ${p.name} (${p.id}) boşta duruyor ve KAPATILAMADI: ${hata}`,
      ...(ok ? {} : { reply_markup: { inline_keyboard: [[{ text: "🛑 Hepsini Kapat", callback_data: "/hepsinikapat" }, { text: "🖥 Podlar", callback_data: "/podlar" }]] } }),
    });
  }
  return kalan;
}
