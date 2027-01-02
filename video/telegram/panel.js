/**
 * Telegram yönetim paneli: ekranlar, iş ve video yönetimi, geçmiş, istatistik, ayarlar, günlük rapor.
 * Senaryo üretimi ve podun kendisi cloudflare_worker.js'tedir; oradaki yardımcılar `o.a` ile gelir
 * (Worker giriş dosyası işleyici dışında bir şey dışa aktaramaz).
 *
 * o = { env, chatId, messageId, a }. messageId doluysa ekran yerinde güncellenir.
 * Hiçbir ekran veya zamanlayıcı kendiliğinden pod açmaz.
 */
import { anlaticiAdi, anlaticiMi, ayarOzeti, secenekEkrani } from "./ayar.js";
import { sozMetni } from "./konusma.js";
import { isMuzigiSec, muzikAdi, muzikEkrani } from "./muzigim.js";
import { isSesDugmesi, isSesEkrani, isSesiSec } from "./sesim.js";
import { diziAyari, diziKonusu, diziUygula, diziyiYenile } from "./dizi.js";
import { secimKonusu, secimUygula } from "./etkilesim.js";
import { altyaziAdi, altyaziEkrani, altyaziMi } from "./gorunum.js";
import { izlenmeSatiri } from "./koc.js";
import { gunluSaat, takvimBosaldi } from "./takvim.js";
import { hedefZamanlayici } from "./hedef.js";
import { gunZamanlayici } from "./gunler.js";
import { planZamanlayici } from "./plan.js";
import { ilhamZamanlayici } from "./ilham.js";
import { kaliteSatiri } from "./inceleme.js";
import { kusurSozleri } from "./kalite_kapisi.js";
import { ekibeSoyle, kalanHaberler, videoHaberi } from "./haber.js";
import { karneZamanlayici } from "./karne.js";
import { otopilotAyari, otopilotZamanlayici, podSaati, podunIsleri } from "./otopilot.js";
import { yedekZamanlayici } from "./yedek.js";
import { yorumZamanlayici } from "./yorum.js";
import { ceviriSiraya, ceviriZamanlayici, cevrilmis } from "./ceviri.js";
import { listeSiraya, listeZamanlayici } from "./oynatma.js";
import { yayinKontrolZamanlayici } from "./yayin_kontrol.js";
import { cizmedenTuslari } from "./cizmeden.js";
import { SURUMLER } from "./sosyal_platform.js";
import { GROQ, modelDurumu } from "./model.js";
import { bostaSn, sureAdi } from "./kapanma.js";
import { baskaProje, KART, KART_ADI, KART_HIZI, KART_SAAT, KARTLAR } from "./runpod.js";
import { yetkiliTuslar } from "./yetki.js";
import { kendiRaporu, RAPOR_GUN, raporSatirlari } from "./kendi_rapor.js";

const SURUM = "13"; // komut listesi veya alt klavye değişince artır: Telegram'a yeniden kaydedilir
const GECMIS_SINIRI = 200;
const YEDEK_SURESI = 30 * 86400;
const SAATLER = [9, 12, 18, 21];
const VARSAYILAN_AYAR = { rapor: 21, uyari: 2, hatirlat: null };
const KALITELER = ["720p60", "1080p60", "4K60"];

const KOMUTLAR = [
  ["panel", "⚡ Ana ekran"],
  ["yeni", "🪄 Yeni video"],
  ["kuyruk", "📋 Üretim kuyruğu"],
  ["otopilot", "✈️ Her gün kendiliğinden üretim"],
  ["yayin", "📺 Yayın, takvim ve videolar"],
  ["hesaplar", "👥 Bağlı hesaplar: YouTube, TikTok, Instagram"],
  ["bakiye", "💰 Bakiye ve podlar"],
  ["kapanma", "⏱ Pod kapanma süresi"],
  ["ayarlar", "⚙️ Ayarlar"],
  ["key", "🔑 Key aç, kim kullanıyor gör"],
  ["bul", "🔎 Ekran, video ya da fikir ara"],
  ["rehber", "🧭 Ne kurulu, sırada ne var"],
  ["yenilikler", "🆕 Son eklenen özellikler"],
  ["yardim", "📖 Bütün komutlar"],
];

export const ALT_KLAVYE = {
  keyboard: [
    [{ text: "⚡ Panel" }, { text: "🪄 Yeni Video" }],
    [{ text: "📋 Kuyruk" }, { text: "📺 Yayın" }],
  ],
  resize_keyboard: true,
  is_persistent: true,
};

// ───────── Küçük yardımcılar ─────────
export const e = (x) => String(x ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
export const kisa = (x, n) => {
  const h = [...String(x ?? "").replace(/\s+/g, " ").trim()];
  return h.length > n ? `${h.slice(0, n - 1).join("")}…` : h.join("");
};
/** JSON.parse'a verilir: Mac'ten ya da PDF'ten yapıştırılan yazıda "ü" iki işaret (u + ¨) gelir; komut, konu ve altyazı tek harf bekler. */
export const birlesikHarf = (_, v) => (typeof v === "string" ? v.normalize("NFC").replace(/i\u0307/g, "i") : v);
/** Kopan bağlantı "fetch failed" ya da "Unexpected token" diye değil, ne yapılacağını söyleyen Türkçe bir cümleyle görünür. */
export const hataYazisi = (h) => {
  const m = String(h?.message || h);
  if (/\bKV\b.*\blimit exceeded/i.test(m)) return "bugünkü ücretsiz kayıt hakkı doldu, gece 03:00'te kendiliğinden yenilenir"; // Cloudflare sınırları 00:00 UTC'de sıfırlar
  if (/\bKV\b.*\b429\b/i.test(m)) return "çok hızlı dokunuldu, birkaç saniye sonra tekrar dene"; // aynı kayda saniyede bir yazılabilir
  return /fetch failed|network|connection|timed? ?out|timeout|aborted|valid JSON|unexpected (token|end)|ortak kayıt|durable object|overloaded/i.test(m) ? "bağlantı kurulamadı, birazdan tekrar dene" : m;
};
export const dugme = (text, komut, style) => ({ text, callback_data: komut, ...(style ? { style } : {}) });
export const baglanti = (text, url) => ({ text, url });
export const ANA = dugme("🏠 Ana Ekran", "/panel");
export const say = (n) => Number(n || 0).toLocaleString("tr-TR");
export const para = (n) => (n === null ? "okunamadı" : `$${Number(n || 0).toFixed(2)}`);
export const isaretli = (n) => (n > 0 ? `+${say(n)}` : say(n));
export const parcala = (d, n) => Array.from({ length: Math.ceil(d.length / n) }, (_, i) => d.slice(i * n, i * n + n));
const topla = (d, f) => d.reduce((t, x) => t + (Number(f(x)) || 0), 0);
export const ist = (ts = Date.now()) => new Date(ts + 3 * 3600000); // Türkiye yıl boyu UTC+3; alanlar getUTC* ile okunur
export const gun = (ts) => ist(ts).toISOString().slice(0, 10);
const saatDk = (ts) => ist(ts).toISOString().slice(11, 16);
export const tarih = (ts) => `${gun(ts).slice(8)}.${gun(ts).slice(5, 7)} ${saatDk(ts)}`;
export const cubuk = (oran, n = 10) => {
  const dolu = Math.round(Math.min(1, Math.max(0, oran)) * n);
  return "▰".repeat(dolu) + "▱".repeat(n - dolu);
};
export const once = (ts) => {
  const dk = Math.max(0, Math.round((Date.now() - Number(ts)) / 60000));
  return dk < 1 ? "şimdi" : dk < 60 ? `${dk} dk önce` : dk < 1440 ? `${Math.floor(dk / 60)} sa önce` : `${Math.floor(dk / 1440)} gün önce`;
};
const sureYaz = (saat) => (saat >= 48 ? `${Math.floor(saat / 24)} gün` : `${saat.toFixed(1)} saat`);
const turu = (y) => (y === "video" ? "🖥 Yatay" : "📱 Short");
/** Süren üretimin kaydı. Aşama yazısı bir saate yakın değişmeyebilir (4K kare üretimi, uzun film); podun 10 dakikada bir gelen haberi de sayılır. */
export async function uretimDurumu(kvGet, env) {
  const [d, nabiz] = await Promise.all([kvGet(env, "uretim_durum", null, "json"), kvGet(env, "uretim_nabiz", "0")]);
  return d && { ...d, nabiz: Number(nabiz) };
}
export const uretiyorMu = (d) => Boolean(d?.id) && Date.now() - Math.max(Number(d.ts || 0), Number(d.nabiz || 0)) < 40 * 60000;

/** Üretim aşamasının yaklaşık yüzdesi; metinler otonom_uretim.py ve otonom_render.py'den gelir. */
export function yuzde(asama) {
  const m = String(asama || "");
  const p = m.match(/parça (\d+)\/(\d+)/), konusan = m.match(/konuşan sahne (\d+)\/(\d+)/);
  if (/^2\/2/.test(m)) return 95;
  if (/son kurgu/i.test(m)) return 93;
  if (/60 fps/.test(m) && !/üretiliyor/.test(m)) return 80 + Math.round(0.12 * Number(m.match(/%(\d+)/)?.[1] || 0));
  if (/seslendirme yapılıyor/.test(m)) return 75;
  if (p) return 10 + Math.round((60 * Number(p[1])) / Math.max(1, Number(p[2])));
  if (konusan) return 10 + Math.round((30 * Number(konusan[1])) / Math.max(1, Number(konusan[2])));   // önce bunlar çizilir, kalan parçalar sonra
  return 5;
}

/** Aynı süre ve kalitedeki geçmiş üretimlere göre bitiş anı; benzeri yoksa, film ya da yalnız yükleme ise null. */
export async function tahminiBitis(o, isId) {
  const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === String(isId));
  const t = is && !is.hazir_video ? ortalama(await gecmisOku(o), is, true) : null;
  return t && Date.now() + Math.round(t.dk * 60000);
}
/** Aşama ve yaklaşık bitiş saati. Saat geçtiyse yazılmaz: tahmin tutmamıştır. */
export const asamaYazisi = (d) => (Number(d?.bitis) > Date.now() ? `${d.asama} • yaklaşık bitiş ${saatDk(d.bitis)}` : d?.asama);

export function ilerlemeMesaji(baslik, asama, bitis) {
  const y = yuzde(asama);
  return {
    text: `⚙️ <b>ÜRETİLİYOR</b>\n${e(baslik)}\n\n${cubuk(y / 100)} %${y}\n<i>${e(asamaYazisi({ asama, bitis }))}</i>`,
    parse_mode: "HTML",
    reply_markup: { inline_keyboard: [[dugme("📋 Kuyruk", "+/kuyruk"), dugme("⚡ Panel", "+/panel")]] },
  };
}

/** resim: yazının üstünde büyük duran örnek resmin adresi. */
export async function ciz(o, satirlar, tuslar, resim = "") {
  const govde = {
    chat_id: o.chatId,
    text: satirlar.filter((x) => x !== null && x !== undefined && x !== false).join("\n"),
    parse_mode: "HTML",
    link_preview_options: resim ? { url: resim, prefer_large_media: true, show_above_text: true } : { is_disabled: true },
    reply_markup: { inline_keyboard: yetkiliTuslar(o.env.YETKI, tuslar).filter((s) => s?.length) },
    ...(o.acil && { acil: true }), // sessiz saatlerde de öter (sessiz.js)
  };
  if (o.messageId) {
    const r = await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "editMessageText", { ...govde, message_id: o.messageId });
    if (r?.ok || /not modified/i.test(String(r?.description || ""))) return;
  }
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", govde);
}

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
const yaz = (o, k, v, ttl) => o.env.CHAT_MEMORY.put(k, JSON.stringify(v), ttl ? { expirationTtl: ttl } : undefined);
export const uretimOku = (o) => uretimDurumu(o.a.kvGet, o.env);
export const ayarlar = async (o) => ({ ...VARSAYILAN_AYAR, ...(await oku(o, "panel_ayar", {})) });

// ───────── Üretim geçmişi ─────────
const DURUMLAR = { yayinda: "✅", onay: "🔔", yuklenemedi: "⚠️", hata: "❌", gizli: "🔒", silindi: "🗑" };
const DURUM_ADI = { yayinda: "Yayında", onay: "Onayını bekliyor", yuklenemedi: "Hazır, YouTube'a yüklenemedi", hata: "Üretilemedi", gizli: "Gizli", silindi: "YouTube'dan silinmiş" };
export const gecmisOku = (o) => oku(o, "uretim_gecmis", []);

/** youtu.be ve watch adresi Short'u da yatay video kutusunda gösterir; Short yalnız /shorts/ adresiyle dikey açılır. */
export const izlemeAdresi = (videoId, tur) => (tur === "short" ? `https://www.youtube.com/shorts/${videoId}` : `https://youtu.be/${videoId}`);
export const videoAdresi = async (o, videoId) => izlemeAdresi(videoId, (await gecmisOku(o)).find((k) => k.videoId === videoId)?.tur);
/** Daemon'un ölçtüğü tür: 3 dakikayı aşan dikey film Short değildir. */
export const bildirimTuru = (metin) => (/📱 Short/.test(metin) ? "short" : /🖥 Video/.test(metin) ? "video" : "");

/** Video herkese açıldı: çevirisi ve oynatma listesi sıraya girer, zamanlayıcı yapar. */
const yayinaGirdi = (o, videoId) => Promise.all([ceviriSiraya(o, videoId), listeSiraya(o, videoId)]).catch(() => {});

/** Biten işi geçmişe yazar. Süre, maliyet ve adres daemon'un bildirim metnindedir (otonom_daemon._yayinla_ve_bitir). */
export async function gecmiseYaz(o, is, body) {
  const gecmis = await gecmisOku(o);
  // Daemon ulaşmayan bildirimi yineler: iş kuyruktan düştüyse ilk kayıt (ve sonradan değişen yayın durumu) korunur.
  if (!is && gecmis.some((k) => k.id === String(body.id))) return;
  const metin = String(body.message || "");
  const [, dk, usd] = metin.match(/(\d+) dk sürdü • ~\$([\d.]+)/) || [];
  const videoId = body.yayin?.videoId || (metin.match(/(?:youtu\.be\/|shorts\/|[?&]v=)([\w-]{11})/) || [])[1] || "";
  const neden = (metin.match(/^Neden: (.+)$/m) || [])[1];
  const kayit = {
    id: String(body.id),
    baslik: is?.baslik || body.yayin?.baslik || kisa(metin.split("\n")[0].replace(/^.*?:\s*/, ""), 90),
    tur: bildirimTuru(metin) || is?.yayin_turu || "short",
    sure: is?.sure || 0,
    res: is?.cozunurluk || "",
    videoId,
    durum: body.yayin ? "onay" : body.tekrar ? "yuklenemedi" : videoId ? "yayinda" : "hata",
    dk: Number(dk) || 0,
    usd: Number(usd) || 0,
    ts: Date.now(),
    ...(is?.tarz ? { tarz: is.tarz } : {}),
    ...(is && yakinPlanli(is) ? { kurgu: "sinema" } : {}),
    ...(is?.dizi ? { dizi: { id: is.dizi.id, bolum: is.dizi.bolum } } : {}),
    ...(is?.yeniden ? { yeniden: is.yeniden, ...(is.yayin_ani ? {} : { takvim_disi: true }) } : {}), // çizmeden düzeltildi (cizmeden.js): Mert saat vermediyse herkese kendisi açar
    ...(body.kapi ? { kapi: true, takvim_disi: true, kusur: body.kusur.slice(0, 12) } : {}), // kusurlu, Mert'in kararını bekliyor (kalite_kapisi.js)
    ...(body.tekrar && neden ? { neden: kisa(neden, 160) } : {}), // asistan "niye yüklenemedi" sorusuna bununla yanıt verir
  };
  if (is) {
    const { yeniden, ...yedek } = is; // yeniden üretilirse baştan çizilsin
    if (/^kurgu:/.test(yedek.hazir_video)) delete yedek.hazir_video;
    await yaz(o, `is_yedek:${kayit.id}`, yedek, YEDEK_SURESI);
  }
  // Yalnız yüklemesi tekrarlanan video yeni bir üretim değildir: ilk kaydın yerine geçer, süre ve maliyeti ona eklenir.
  const asil = is?.asil_id && gecmis.find((k) => k.id === is.asil_id);
  if (asil) {
    kayit.dk += asil.dk;
    kayit.usd += asil.usd;
  }
  await yaz(o, "uretim_gecmis", [kayit, ...gecmis.filter((k) => k.id !== kayit.id && k !== asil)].slice(0, GECMIS_SINIRI));
  if (kayit.durum === "yayinda") await yayinaGirdi(o, videoId);
  await videoHaberi(o, is, body); // en sonda: ekibe haber gidemese de kayıt tamamdır
}

export async function gecmisDurumu(o, videoId, durum) {
  const g = await gecmisOku(o);
  const k = g.find((x) => x.videoId === videoId);
  if (k && k.durum !== durum) {
    k.durum = durum;
    await yaz(o, "uretim_gecmis", g);
    if (durum === "yayinda") await yayinaGirdi(o, videoId);
  }
  const plan = await oku(o, "yayin_plani", []);
  if (plan.some((p) => p.videoId === videoId)) await yaz(o, "yayin_plani", plan.filter((p) => p.videoId !== videoId));
}

/** İşin videosuna yakın plan kesilecek mi? Kısa videoda ayar "sinema" olsa da senaryoda yakın plan yoktur. */
const yakinPlanli = (is) => is.kurgu !== "sade" && Boolean(is.ara_cekimler?.length);

/** Baştan çizilip biten video: film ve çizmeden düzeltme maliyet ölçüsü değildir. */
export const uretimMi = (k) => k.dk > 0 && k.durum !== "hata" && !k.yeniden && !String(k.id).startsWith("film_");

// Videoyu hangi kartın çizdiğini saat ücreti söyler: 30 Aralık 2026'ya kadar A40, 2 Ocak 2027'ye kadar H100, sonra yine A40. Ortalama yalnız
// bugünkü kartta çizilenlere bakar; öbür kartın süresi hız oranıyla çevrilir ve yalnız bu kartta hiç video yokken kullanılır.
const uzaklik = (k, kart) => Math.abs(Math.log(((Number(k.usd) || 0) * 60) / k.dk / kart.saat));
const cizenKart = (k) => Object.values(KARTLAR).reduce((a, b) => (uzaklik(k, b) < uzaklik(k, a) ? b : a));
const bukartta = (k) => cizenKart(k).id === KART;
const cevir = (k) => {
  const dk = (k.dk * cizenKart(k).hiz) / KART_HIZI;
  return { ...k, dk, usd: (dk * KART_SAAT) / 60 };
};
/** Süre ve tutar tahmininin dayandığı videolar: bugünkü kartta çizilenler, hiç yoksa öbür kartınkilerin çevrilmişi. */
export function olculen(gecmis) {
  const tam = gecmis.filter(uretimMi), yeni = tam.filter(bukartta);
  return yeni.length ? yeni : tam.map(cevir);
}

/** Kart değişince Mert'e bir kez yazar: son video öbür kartta çizilmiş, bot artık bununla açıyor. İlk kurulumda susar; gitmeyen haber sonraki turda yeniden denenir. */
async function kartHaberi(o) {
  const son = (await gecmisOku(o)).find(uretimMi);
  if (!son || bukartta(son) || (await o.a.kvGet(o.env, "kart_haberi")) === KART_ADI) return;
  const [az, cok] = KARTLAR[KART_ADI].dk, d = await otopilotAyari(o);
  let gitti = false;
  const tgCall = async (...x) => { const r = await o.a.tgCall(...x); gitti = Boolean(r?.ok); return r; };
  await ciz({ ...o, a: { ...o.a, tgCall } }, [
    `🖥 <b>KART DEĞİŞTİ: ${KART_ADI}</b>`,
    `Bundan sonra bütün videoların ${KART_ADI} kartıyla çizilir. Kartın saati ${para(KART_SAAT)}, öncekinin ${para(cizenKart(son).saat)}.`,
    `🎬 Video motoru aynı, Cosmos3. Bir video yaklaşık ${az}-${cok} dakika sürer ve ${para((KART_SAAT * cok) / 60)} kadar tutar. Bu bir tahmin, ilk video çıkınca gerçeği ekranlarda yazar.`,
    `⏳ Boş ${KART_ADI} yoksa iş bekler, başka karta geçmem.`,
    d.deneme ? `📅 Günde ${d.saatler.length} video: ${d.saatler.join(", ")}.` : null,
  ], [[dugme("📋 Kuyruk", "+/kuyruk"), dugme("⚡ Panel", "+/panel")]]);
  if (gitti) await o.env.CHAT_MEMORY.put("kart_haberi", KART_ADI);
}

/** Aynı kalite, süre ve kurgudaki, yoksa bütün başarılı üretimlerin ortalaması. yalnizAyni: benzeri yoksa null. */
export function ortalama(gecmis, is, yalnizAyni = false) {
  if (is?.bolumler || is?.yeniden) return null; // yeni üretim değiller: video ortalaması onlar için geçersiz
  const tam = olculen(gecmis);
  // Yakın planlı video daha uzun sürer; geçmişte yalnız onlar "sinema" işaretlidir.
  const ayni = is ? tam.filter((k) => k.res === is.cozunurluk && Number(k.sure) === Number(is.sure) && (k.kurgu === "sinema") === yakinPlanli(is)) : [];
  const d = (ayni.length || yalnizAyni ? ayni : tam).slice(0, 10);
  return d.length ? { dk: topla(d, (k) => k.dk) / d.length, usd: topla(d, (k) => k.usd) / d.length } : null;
}

/** Üretmeden önce görünen ön hesap. Ölçülmüş video yoksa süre uydurulmaz, yalnız podun saat ücreti yazar. */
export function onHesap(gecmis, is) {
  if (is.yeniden || is.bolumler || is.hazir_video) return "";
  const ayni = ortalama(gecmis, is, true), ort = ayni || ortalama(gecmis, is);
  if (!ort) return `⏱ Pod açıkken saati ${para(KART_SAAT)}; ilk videondan sonra tahmini süre ve ücret burada yazar`;
  if (!gecmis.some((k) => uretimMi(k) && bukartta(k))) return `⏱ Tahmini ${Math.max(1, Math.round(ort.dk))} dk • ${para(ort.usd)} (${KART_ADI} kartında henüz video çizilmedi, eski sürelerden hesaplandı)`;
  return `⏱ Tahmini ${Math.max(1, Math.round(ort.dk))} dk • ${para(ort.usd)} (${ayni ? "bu ayardaki son videolarının ortalaması" : "son videolarının ortalaması, ayarları farklı"})`;
}

// ───────── RunPod ve YouTube okumaları ─────────
export async function hesap(o) {
  const h = await o.a.runpodHesap(o.env, true).catch(() => null);
  if (!h) return null;
  // acik: botun sorumlu olduğu, ücret yazan podlar (başka projeninki sayılmaz). uretim: bunların kuyruğu üretenleri (deneme podu üretmez).
  const uretim = await o.a.uretimPodlari(o.env, h.pods);
  return { ...h, acik: h.pods.filter((p) => p.desiredStatus === "RUNNING" && (uretim.includes(p) || !baskaProje(p))), uretim };
}

export async function yt(token, yol, init = {}) {
  return fetch(`https://www.googleapis.com/youtube/v3/${yol}`, {
    ...init,
    signal: AbortSignal.timeout(9000),
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
  })
    .then((r) => r.json())
    .catch((h) => ({ error: { message: hataYazisi(h) } }));
}

export async function kanalOku(o, token) {
  const k = (await yt(token, "channels?part=snippet,statistics,contentDetails&mine=true"))?.items?.[0];
  if (!k) return null;
  const s = k.statistics || {};
  return {
    id: k.id,
    ad: k.snippet?.title || "Kanal",
    liste: k.contentDetails?.relatedPlaylists?.uploads || "",
    abone: Number(s.subscriberCount || 0),
    izlenme: Number(s.viewCount || 0),
    video: Number(s.videoCount || 0),
  };
}

export async function sonVideolar(token, liste, adet) {
  if (!liste) return [];
  const pl = await yt(token, `playlistItems?part=contentDetails&playlistId=${liste}&maxResults=${adet}`);
  const ids = (pl?.items || []).map((i) => i.contentDetails?.videoId).filter(Boolean);
  return ids.length ? (await yt(token, `videos?part=snippet,statistics,status&id=${ids.join(",")}`))?.items || [] : [];
}

const GIZLILIK = { public: "✅", private: "🔒", unlisted: "🔗" };
const GIZLILIK_ADI = { public: "Herkese açık", private: "Gizli", unlisted: "Liste dışı" };
export const ytKopuk = (o) => ciz(o, ["📺 <b>YouTube'a bağlanılamadı</b>", "Oturum yenilenemedi. Birazdan tekrar dene; sürerse Sistem Sağlığı ekranı nedeni gösterir."], [[dugme("🩺 Sistem Sağlığı", "/sistem"), ANA]]);

// ───────── Ekranlar ─────────
export const MOD_ADI = { auto: "🟢 otomatik", takvim: "🗓 takvimle", manuel: "⚪ onayınla" };
/** Açık pod ekibin denemesini üretirken Mert'in kuyrukta bekleyen, o podun almayacağı iş sayısı. "Üret"e basınca açık pod onları da alır. */
export const denemeDisi = async (o, kuyruk, h) => (kuyruk?.length && h?.uretim.length ? kuyruk.length - (await podunIsleri(o.env, kuyruk).catch(() => kuyruk)).length : 0);
const disiDugmesi = (n) => dugme(`▶️ Benimkileri de Üret (${n})`, "/uret_baslat", "success");
async function anaEkran(o) {
  const [h, durum, kuyruk, gecmis, mod, fabrika, kalan, plan, panelDurum, bekleyen] = await Promise.all([
    hesap(o),
    uretimOku(o),
    o.a.kuyrukOku(o.env).catch(() => null),
    gecmisOku(o),
    o.a.yayinModu(o.env),
    o.a.kvGet(o.env, "otofabrika_mode"),
    o.a.kvGet(o.env, "otofabrika_kalan", "0"),
    oku(o, "yayin_plani", []),
    oku(o, "panel_durum", {}),
    oku(o, "pod_bekliyor"),
  ]);
  const bekliyor = bekleyen && h && !h.uretim.length;
  const disi = await denemeDisi(o, kuyruk, h);
  if (o.klavye || (!o.messageId && panelDurum.klavye !== SURUM)) {
    await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `⌨️ Hızlı tuşlar hazır.${o.env.YETKI ? "" : "\n🧭 Neyin kurulu olduğunu, yeni özellikleri ve sırada ne olduğunu görmek için /rehber"}`, reply_markup: ALT_KLAVYE });
    if (!o.env.YETKI && panelDurum.klavye !== SURUM) await yaz(o, "panel_durum", { ...panelDurum, klavye: SURUM });
  }
  const onay = gecmis.filter((k) => k.durum === "onay").length;
  const bugun = gecmis.filter((k) => gun(k.ts) === gun());
  const ort = ortalama(gecmis);
  const uretiyor = uretiyorMu(durum) && (!h || h.uretim.length > 0); // pod kapandıysa son aşama artık geçerli değil
  const y = yuzde(durum?.asama);
  const s = [`⚡ <b>MERT ENGINE</b>  •  ${tarih()}`, ""];
  if (uretiyor) s.push("🎬 <b>Şu an üretiliyor</b>", e(kisa(durum.baslik, 80)), `${cubuk(y / 100)} %${y}`, `<i>${e(asamaYazisi(durum))} • ${once(durum.ts)}</i>`);
  else s.push(bekliyor ? `🎬 <b>Üretim</b>: ⏳ boş ${KART_ADI} bekleniyor, 15 dakikada bir deniyorum` : "🎬 <b>Üretim</b>: boşta");
  s.push(
    "",
    `📋 Kuyruk: <b>${kuyruk ? `${kuyruk.length} iş` : "okunamadı"}</b>`,
    disi ? `🧪 Açık pod deneme videosu üretiyor, senin <b>${disi} işin</b> bekliyor` : null,
    `🎞 Bugün: <b>${bugun.filter((k) => k.durum !== "hata").length} video</b>${bugun.length ? ` • ${para(topla(bugun, (k) => k.usd))}` : ""}`,
    onay ? `🔔 Onayını bekleyen: <b>${onay} video</b>` : null,
    plan.length ? `⏰ Zamanlanmış yayın: <b>${plan.length}</b> (ilki ${tarih(Math.min(...plan.map((p) => p.ts)))})` : null,
    fabrika === "on" && Number(kalan) > 0 ? `🏭 Oto-Fabrika: <b>${kalan} video daha</b>` : null,
    ""
  );
  if (h) {
    s.push(
      h.acik.length ? `🖥 Pod: 🟢 <b>${h.acik.length} açık</b> • ${para(topla(h.acik, (p) => p.costPerHr))}/sa` : "🖥 Pod: ⚪ kapalı",
      o.env.YETKI && !o.env.YETKI.pod ? null : `💰 Bakiye: <b>${para(h.bakiye)}</b>${h.bakiye === null ? "" : ort?.usd ? ` • yaklaşık ${Math.floor(h.bakiye / ort.usd)} video` : ` • ${(h.bakiye / KART_SAAT).toFixed(1)} sa ${KART_ADI}`}`
    );
  } else s.push("🖥 RunPod şu an yanıt vermiyor");
  s.push(`🚀 Yayın: ${MOD_ADI[mod]}`);
  await ciz(o, s, [
    [dugme("🎲 Rastgele", "/uret_rastgele", "primary"), dugme("🪄 Yeni Video", "/kat_video")],
    bekliyor ? [dugme(`✖️ ${KART_ADI} Beklemeyi Bırak`, "/uret_baslat birak")] : kuyruk?.length && h && !h.uretim.length ? [dugme(`▶️ Podu Aç ve Üret (${kuyruk.length})`, "/uret_baslat", "success")] : disi ? [disiDugmesi(disi)] : null,
    onay ? [dugme(`🔔 Onay Bekleyen (${onay})`, "/onaylar", "success")] : null,
    h?.acik.length ? [dugme(`🖥 Podlar (${h.acik.length} açık)`, "/podlar")] : null,
    [dugme(`📋 Kuyruk${kuyruk?.length ? ` (${kuyruk.length})` : ""}`, "/kuyruk"), dugme("📺 Yayın", "/kat_yt")],
    [dugme("⚙️ Ayarlar", "/ayarlar"), dugme("🔄 Yenile", "/panel")],
  ]);
}

export async function podEkrani(o, baslik = "") {
  const h = await hesap(o);
  if (!h) return ciz(o, [baslik && e(baslik), "🖥 <b>RunPod yanıt vermiyor</b>", "Pod durumu okunamadı, birazdan yenile."], [[dugme("🔄 Yenile", "/podlar"), ANA]]);
  const bizim = h.pods.filter((p) => h.acik.includes(p) || !baskaProje(p));
  const s = [baslik ? `${e(baslik)}\n` : null, `🖥 <b>PODLAR</b>  •  ${h.acik.length}/${bizim.length} açık  •  ${para(h.bakiye)}`];
  for (const p of h.pods) {
    const r = p.runtime;
    const g = r?.gpus?.[0];
    const acik = p.desiredStatus === "RUNNING";
    s.push(
      "",
      `${acik ? "🟢" : "⚪"} <b>${e(p.name)}</b> <code>${e(p.id)}</code>`,
      `${e(p.machine?.gpuDisplayName || "GPU")} • ${para(p.costPerHr)}/sa${acik ? (r ? ` • ${sureYaz(Number(r.uptimeInSeconds || 0) / 3600)} açık` : " • açılıyor") : ""}`,
      bizim.includes(p) ? null : "Başka projenin podu: bot onu kapatmaz, saymaz. RunPod sitesinden yönetilir.",
      g ? `GPU ${cubuk(Number(g.gpuUtilPercent || 0) / 100, 8)} %${g.gpuUtilPercent || 0} • VRAM %${g.memoryUtilPercent || 0}` : null
    );
  }
  if (!bizim.length) s.push("", "Kayıtlı üretim podu yok. Üretim başlatınca kendiliğinden açılır, iş bitince kapanır.");
  await ciz(o, s, [
    ...bizim.map((p) => (p.desiredStatus === "RUNNING" ? [dugme(`🛑 Kapat: ${kisa(p.name, 28)}`, `/kapat ${p.id}`, "danger")] : [dugme(`🟢 Aç: ${kisa(p.name, 28)}`, `/ac ${p.id}`)])),
    [dugme("🎥 Video Motoru", "/video_durum"), dugme("🔗 Pod Videoları", "/link")],
    [dugme("➕ Yeni Pod", "/yeni_pod"), bizim.length ? dugme("🗑 Pod Sil", "/sil_liste") : dugme("💸 GPU Fiyatları", "/gpulist")],
    h.acik.length > 1 ? [dugme("🛑 Hepsini Kapat", "/hepsinikapat", "danger")] : null,
    [dugme("🔄 Yenile", "/podlar"), ANA],
  ]);
}

async function kuyrukEkrani(o, sayfa = 0) {
  const [kuyruk, durum, gecmis, h] = await Promise.all([o.a.kuyrukOku(o.env), uretimOku(o), gecmisOku(o), hesap(o)]);
  const uretiyor = uretiyorMu(durum) && (!h || h.uretim.length > 0); // pod kapandıysa iş yarıda kalmıştır: başlatma düğmesi gizlenmesin
  const N = 8;
  const son = Math.max(0, Math.ceil(kuyruk.length / N) - 1);
  const p = Math.min(son, Math.max(0, Number(sayfa) || 0));
  const s = [`📋 <b>ÜRETİM KUYRUĞU</b>  •  ${kuyruk.length} iş`];
  const tahmin = kuyruk.map((k) => ortalama(gecmis, k)).filter(Boolean);
  if (tahmin.length) s.push(`Tahmini: ${Math.round(topla(tahmin, (t) => t.dk))} dk • ${para(topla(tahmin, (t) => t.usd))}`);
  if (uretiyor) s.push("", `⚙️ <b>${e(kisa(durum.baslik, 80))}</b>`, `${cubuk(yuzde(durum.asama) / 100)} %${yuzde(durum.asama)}`, `<i>${e(asamaYazisi(durum))} • ${once(durum.ts)}</i>`);
  const disi = await denemeDisi(o, kuyruk, h);
  if (disi) s.push("", `🧪 Açık pod deneme videosu üretiyor, senin ${disi} işin bekliyor.`);
  if (!kuyruk.length) s.push("", "Kuyruk boş. Yeni Video ile konu seç ya da doğrudan yaz:", "<code>/uret kayıp yıldızı arayan robot</code>");
  const dilim = kuyruk.slice(p * N, p * N + N);
  dilim.forEach((k, i) => {
    s.push("", `<b>${p * N + i + 1}.</b> ${uretiyor && k.id === durum.id ? "⚙️ " : ""}${e(kisa(k.baslik || k.konu, 90))}`, `     ${turu(k.yayin_turu)} • ${k.sure || 15} sn • ${e(k.cozunurluk || "720p60")}`);
  });
  if (kuyruk.length) s.push("", "Düzenlemek için numaraya dokun.");
  await ciz(o, s, [
    ...parcala(dilim.map((k, i) => dugme(`${p * N + i + 1}`, `/is ${k.id}`)), 4),
    son ? [p > 0 && dugme("◀️", `/kuyruk ${p - 1}`), dugme(`${p + 1}/${son + 1}`, `/kuyruk ${p}`), p < son && dugme("▶️", `/kuyruk ${p + 1}`)].filter(Boolean) : null,
    disi ? [disiDugmesi(disi)] : kuyruk.length && !uretiyor ? [dugme("▶️ Podu Aç ve Üret", "/uret_baslat", "success")] : null,
    [dugme("🪄 Yeni Video", "/kat_video", kuyruk.length ? undefined : "primary"), dugme("🔄 Yenile", "/kuyruk")],
    [...(kuyruk.length ? [dugme("🗑 Hepsini Sil", "/uret_temizle", "danger")] : []), ANA],
  ]);
}

/** Dizinin ve etkileşimli serinin sesi bölümden bölüme değişmez. */
const sesiSabit = (is) => Boolean(is.dizi || is.secim);
/** Yakın planı yazılmamış videoda iki seçenek aynı sonucu verir: düğme gösterilmez. */
const kurguDugmesi = (is) =>
  !is.ara_cekimler?.length ? [] : yakinPlanli(is) ? [dugme("⚡ Sade Kurgu (hızlı)", `/is_kurgu ${is.id} sade`)] : [dugme("🎬 Sinema Kurgusu", `/is_kurgu ${is.id} sinema`)];

async function isKarti(o, id, not = "") {
  const [kuyruk, durum, gecmis] = await Promise.all([o.a.kuyrukOku(o.env), uretimOku(o), gecmisOku(o)]);
  const i = kuyruk.findIndex((k) => String(k.id) === String(id));
  const is = kuyruk[i];
  if (!is) return ciz(o, ["Bu iş artık kuyrukta değil."], [[dugme("📋 Kuyruk", "/kuyruk"), dugme("🎞 Geçmiş", "/gecmis")], [ANA]]);
  const uretiliyor = uretiyorMu(durum) && durum.id === is.id;
  const s = [
    not ? `${not}\n` : null,
    `🎬 <b>${e(kisa(is.baslik || is.konu, 110))}</b>`,
    `${uretiliyor ? "⚙️ Şu an üretiliyor, değiştirilemez" : `Sıra ${i + 1}/${kuyruk.length}`} • ${turu(is.yayin_turu)} • ${is.sure || 15} sn • ${e(is.cozunurluk || "720p60")}`,
    [is.tarz && `🎨 ${e(is.foto?.tanitim ? "Ürün tanıtımı" : o.a.TARZLAR[is.tarz]?.ad || is.tarz)}`, is.anlatici && `🎙 ${anlaticiAdi(is.anlatici)}`, is.anlatici_kayit && "🎤 Klon ses", (is.muzik_kayit || is.muzik) && `🎵 ${e(muzikAdi(is))}`].filter(Boolean).join(" • ") || null,
    is.dizi ? `📺 ${e(is.dizi.ad)} • ${is.dizi.bolum}. bölüm` : null,
    is.yorum ? `💬 Başta görünen yorum: “${e(is.yorum)}”` : null,
    is.sonu_basta ? `⏪ Sonu başta görünür${typeof is.sonu_basta === "string" ? `: “${e(is.sonu_basta)}”` : ""}` : null,
    is.hazir_video && !/^kurgu:/.test(is.hazir_video) ? "📤 Video hazır, yalnız YouTube'a yeniden yüklenecek" : is.yeniden?.diller ? `🌍 ${is.yeniden.diller.map((d) => SURUMLER[d]?.ad).join(", ")} sürümü yapılacak, görüntüsü değişmez` : is.yeniden ? (is.yeniden.sahne ? `🎬 Yalnız ${is.yeniden.sahne}. sahnesi yeniden çizilecek` : "🎛 Çizmeden düzeltilecek, görüntüsü değişmez") : null,
    is.foto ? `${is.foto.tanitim ? "🛍 Ürün" : "📸 Kahraman"}: ${e(is.foto.ad)}, ${e(is.foto.tanim)}` : null,
    [is.ara_cekimler?.length && (yakinPlanli(is) ? "🎬 Sinema kurgusu" : "⚡ Sade kurgu"), is.bolumler ? "" : `🔤 Altyazı: ${altyaziAdi(is.altyazi)}`, is.kapak && `🖼 ${e(is.kapak)}`].filter(Boolean).join(" • ") || null,
    is.yayin_ani ? `🗓 Yayın: ${gunluSaat(is.yayin_ani)}` : null,
    (!uretiliyor && onHesap(gecmis, is)) || null,
    "",
    `🎯 ${e(kisa(is.konu, 300))}`,
    is.istek ? `🪄 İsteğin: ${e(kisa(is.istek, 200))}` : null,
    is.aciklama ? `\n📝 ${e(kisa(is.aciklama, 700))}` : null,
    is.etiketler?.length ? e(is.etiketler.map((h) => `#${h}`).join(" ")) : null,
    is.ilk_yorum ? `\n💬 ${e(kisa(is.ilk_yorum, 300))}` : null,
    is.bolumler ? `\n<blockquote expandable>🎞 ${e(kisa(is.bolumler.map((b, n) => `${n + 1}. ${b.baslik}`).join(" • "), 1500))}</blockquote>` : null,
    is.secim ? `\n🅰️ ${e(is.secim.a)}\n🅱️ ${e(is.secim.b)}` : null,
    is.seslendirmeler?.length ? `\n<blockquote expandable>${is.konusanlar ? "" : "🎙 "}${e(kisa(sozMetni(is), 1000))}</blockquote>` : null,
  ];
  if (uretiliyor || is.hazir_video) {
    return ciz(o, s, [is.bolumler ? null : [dugme("🎞 Sahne Promptları", `/uret_prompt ${is.id}`)], uretiliyor ? null : [dugme("🗑 Sil", `/is_sil ${is.id}`, "danger")], [dugme("⬅ Kuyruk", "/kuyruk"), ANA]]);
  }
  await ciz(o, s, [
    kuyruk.length > 1 ? [i > 0 && dugme("⏫ En Başa", `/is_tasi ${is.id} bas`), i > 0 && dugme("🔼", `/is_tasi ${is.id} yukari`), i < kuyruk.length - 1 && dugme("🔽", `/is_tasi ${is.id} asagi`)].filter(Boolean) : null,
    [dugme("✏️ Başlık", `/duzenle baslik ${is.id}`), dugme("✏️ Açıklama", `/duzenle aciklama ${is.id}`), dugme("✏️ Yorum", `/duzenle yorum ${is.id}`)],
    [dugme("🖼 Kapak Yazısı", `/duzenle kapak ${is.id}`), ...(is.bolumler ? [] : [dugme("🔤 Altyazı Stili", `/is_altyazi ${is.id}`)])],
    is.bolumler ? null : [sesiSabit(is) ? dugme("🎵 Müzik", `/is_muzik ${is.id}`) : dugme("🎙 Anlatıcı", `/is_anlatici ${is.id}`), ...kurguDugmesi(is)],
    is.bolumler ? null : KALITELER.map((k) => dugme(`${is.cozunurluk === k ? "✅ " : ""}${k.replace("60", "")}`, `/is_kalite ${is.id} ${k}`)),
    is.bolumler ? null : [dugme("🪄 Şunu Değiştir", `/duzenle istek ${is.id}`), dugme("🔁 Yeniden Yaz", `/uret_yenile ${is.id}`)],
    is.bolumler ? null : [dugme("🖼 Sahneleri Gör (ücretsiz)", `/onizle ${is.id}`), ...(is.foto?.tanitim ? [] : [dugme("🎣 Başka Açılış", `/acilis yaz ${is.id}`)])],
    [...(is.bolumler ? [] : [dugme("🎞 Sahne Promptları", `/uret_prompt ${is.id}`)]), dugme("🗑 Sil", `/is_sil ${is.id}`, "danger")],
    [dugme("⬅ Kuyruk", "/kuyruk"), ANA],
  ]);
}

/** Kuyruktaki işi yerinde değiştirir. degistir(is, kuyruk, sira) false dönerse yazmaz. */
export async function isDegistir(o, id, degistir) {
  const kuyruk = await o.a.kuyrukOku(o.env);
  const i = kuyruk.findIndex((k) => String(k.id) === String(id));
  if (i < 0) return false;
  if (degistir(kuyruk[i], kuyruk, i) !== false) await yaz(o, "uret_kuyruk", kuyruk);
  return true;
}

const FILM_NOTU = "⚠️ Film hazır bölümlerden birleşir; senaryosu ve kalitesi değişmez.";
const HAZIR_NOTU = "⚠️ Bu video hazır, yalnız YouTube'a yüklenecek; senaryosu ve görüntüsü değişmez.";
const URETIM_NOTU = "⚠️ Bu video şu an üretiliyor, değiştirilemez.";
const uretilenMi = (durum, id) => uretiyorMu(durum) && String(durum.id) === String(id);
/** Senaryosu ve görüntüsü artık değişmeyecek işin nedeni; değişebiliyorsa boş. */
export const sabitNotu = async (o, is) => (is?.bolumler ? FILM_NOTU : is?.hazir_video ? HAZIR_NOTU : is && uretilenMi(await uretimOku(o), is.id) ? URETIM_NOTU : "");

const OLDU = /^(✅|🗑|🔒)/u;
const OLMADI = /^(❌|⚠️|⏳|🚨|🔴|Hata)|yenilenemedi|bağlanılamadı|yanıt vermiyor|artık (yok|kuyrukta değil)|^Kuyruk boş|bulunamadı/u;
/**
 * Asistan ve site, komutun sonucunu ekrana gidecek metinden anlar. İş ve video kartında başlık ve senaryo da yazar;
 * "artık yok" diyen bir senaryo hata sayılmasın diye değişiklik yapan komutun kartı OLDU işaretlerinden biriyle başlar.
 */
export const basariliMi = (metin) => Boolean(metin) && (OLDU.test(metin) || !OLMADI.test(metin));
/** Hata notundan sonra gelen iş kartını atar: asistan ve sitede yalnız neden görünsün. */
export const nedeni = (metin) => String(metin).split("\n\n🎬")[0];

/** İşin senaryosunu kendi ayarları ve isteğiyle baştan yazar; kuyruğa dokunmaz. Yapay zekâ yanıt vermezse null döner. yerine: eskisine benzemesi kusur olmasın. */
async function yeniSenaryo(o, is, istek = "", { butce, yerine } = {}) {
  const ayar = { sure: Number(is.sure) || 15, res: is.cozunurluk, tts: is.tts, yayin: is.yayin_turu, sahne: is.sahneler || Math.ceil((Number(is.sure) || 15) / 5), altyazi: is.altyazi, kurgu: is.kurgu, acilis: is.sonu_basta ? "ac" : "kapat", konusma: is.konusanlar ? "acik" : "kapali", anlatici: is.anlatici_elle ? is.anlatici : "oto", cins: is.anlatici_cins, sesim: is.anlatici_kayit, imza: is.imza, abone: is.abone, muzik: is.muzik, muzigim: is.muzik_kayit, ...(is.secim?.bolum > 1 ? { karakter: is.secim.karakter } : {}) };
  const { dizi, karakter } = await diziAyari(o, is);
  if (karakter) ayar.karakter = karakter;
  if (is.foto) Object.assign(ayar, { karakter: is.karakter, foto: is.foto }); // kahraman Mert'in fotoğrafındaki, yeniden yazınca değişmez
  // Dizinin sesi bölümden bölüme değişmez: sözlerin boyu baştan ona göre yazılır.
  const ton = (is.secim?.bolum > 1 && is.secim.anlatici) || dizi?.anlatici;
  if (ton) ayar.ton = ton;
  if (yerine) ayar.yerine = yerine;
  const asilKonu = is.secim ? secimKonusu(is.konu, is.secim) : dizi ? diziKonusu(is.konu, dizi) : is.konu;
  // Dizi ve seçim bölümünün konusu kendi planından gelir; ötekilerde Mert'in yazdığından iş emri çıkarılır (istek.js).
  const bolum = is.secim || dizi;
  const konu = istek && bolum ? `${asilKonu}\n\nMert'in özel isteği (mutlaka uygula): ${istek.slice(-BOLUM_ISTEGI)}` : asilKonu;
  if (istek && !bolum) ayar.istek = istek;
  const paket = await o.a.uretimPaketi(o.env, konu, is.tarz || "", ayar, butce);
  if (!paket) return null;
  const kurulan = o.a.isKur(is.konu, is.tarz, ayar, paket);
  return { dizi, yeni: { ...(is.secim ? secimUygula(kurulan, is.secim) : dizi ? diziUygula(kurulan, dizi) : kurulan), id: is.id, ...(istek ? { istek } : {}), ...(is.yayin_ani ? { yayin_ani: is.yayin_ani } : {}), ...(is.yorum ? { yorum: is.yorum } : {}) } };
}

/**
 * Yazım dakikalar sürer: Mert bu arada kartta kaliteyi, altyazıyı ya da başlığı değiştirdiyse onunki kalır. Arada işin senaryosu da
 * yenilendiyse sesi ve metinleri o senaryonundur, yalnız üretim ayarları alınır.
 */
export function aradaDegisen(once, simdi) {
  const alanlar = ["cozunurluk", "altyazi", "kurgu", "yayin_ani", "anlatici_kayit", "muzik", "muzik_kayit", "sonu_basta"];
  if (String(once.seslendirmeler) === String(simdi.seslendirmeler)) alanlar.push("anlatici", "anlatici_elle", "baslik", "aciklama", "ilk_yorum", "kapak", "elle");
  return Object.fromEntries(alanlar.filter((k) => once[k] !== simdi[k]).map((k) => [k, simdi[k]]));
}

const ISTEK_HARF = 5000; // Mert'in ilk yazdığı ve sonraki düzeltmeleri
const BOLUM_ISTEGI = 600;
/** Senaryoyu yeniden yazar; yeni paket hazır olmadan eski işe dokunmaz. */
async function yenidenYaz(o, id, istek = "") {
  const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === String(id));
  if (!is) return isKarti(o, id);
  const sabit = await sabitNotu(o, is);
  if (sabit) return isKarti(o, id, sabit);
  const tumIstek = [is.istek, istek].filter(Boolean).join("\n").slice(-ISTEK_HARF);
  await ciz(o, [`⏳ <b>Senaryo yeniden yazılıyor</b>`, e(kisa(is.baslik || is.konu, 100)), istek ? `🪄 ${e(kisa(istek, 300))}` : null, o.env.YAZIM_NOTU?.trim()], []);
  // "Daha komik olsun" denen senaryo kendi eski hâline benzeyebilir; istek yoksa Mert bambaşkasını bekliyordur.
  const sonuc = await yeniSenaryo(o, is, tumIstek, istek ? { yerine: is.baslik } : {});
  if (!sonuc) return isKarti(o, id, "⚠️ Yapay zekâ şu an yanıt veremedi, eski senaryo aynen duruyor.");
  // Yazım dakikalar sürebilir: bu arada pod işi üretmeye başladıysa video eski senaryoyla çıkar, kayıt da öyle kalmalı.
  if (uretilenMi(await uretimOku(o), id)) return isKarti(o, id, URETIM_NOTU);
  const { yeni, dizi } = sonuc;
  const var_ = await isDegistir(o, id, (simdi, kuyruk, i) => void (kuyruk[i] = Object.assign(yeni, aradaDegisen(is, simdi))));
  if (var_ && dizi) await diziyiYenile(o, yeni);
  return isKarti(o, id, var_ ? `✅ Senaryo yenilendi.${yeni.kusurlar?.length ? ` ⚠️ ${e(yeni.kusurlar.join(", "))}` : ""}` : "");
}

// Pod yanıtı 60 sn bekler; kalan süre kuyruğu okumaya ve yazmaya yeter.
const SON_YAZIM_MS = 40000;
/**
 * Sıradaki iş iki ya da daha çok ağır kusurla kuyruğa girdiyse, pod almadan hemen önce bir kez daha yazılır. Düğmeye basıldığında modellerin
 * dakikalık hakkı dolu olabiliyor: 3fx2t8g5'in sahnelerini bu yüzden en zayıf model yazdı ve video öyle üretildi. Pod açılana kadar hak
 * tazelenir. Mert'in anlattığı hikâye (emirli) bu kısa sürede yeniden yazılmaz: iş emri çıkarılamaz, istediği ayrıntı sessizce düşerdi.
 * Yenisi daha az kusurlu değilse, iş elle değiştirildiyse (elle: başlık, kahraman, "aynı senaryoyu tekrar üret") ya da üretilmeye
 * başladıysa eskisi kalır.
 */
export async function kusurluyuYenile(o, kuyruk) {
  const [is] = kuyruk;
  const yuk = (x) => o.a.kusurYuku({ kusurlar: x.kusurlar || [] });
  if (!is || is.elle || is.emirli || is.bolumler || is.hazir_video || is.asil_id || yuk(is) < 2) return kuyruk;
  const anahtar = `son_yazim:${is.id}`;
  const [durum, denendi] = await Promise.all([uretimOku(o), oku(o, anahtar)]);
  if (denendi || uretilenMi(durum, is.id)) return kuyruk;
  await o.env.CHAT_MEMORY.put(anahtar, "1", { expirationTtl: 2 * 86400 });
  const sonuc = await yeniSenaryo(o, is, is.istek, { butce: SON_YAZIM_MS, yerine: is.baslik }).catch(() => null);
  if (!sonuc || yuk(sonuc.yeni) >= yuk(is)) return kuyruk;
  const { yeni, dizi } = sonuc;
  // Kuyruğu pod yazmaz: KV onun bölgesinde 60 sn eski kalır, bu 40 saniyede eklenen iş silinir, silinen iş geri gelirdi. Yenisi ayrı anahtara
  // yazılır, kuyrukOku eskisinin yerine koyar.
  await yaz(o, "uret_yenilenen", { eski: JSON.stringify(is), is: yeni });
  const son = await o.a.kuyrukOku(o.env);
  if (JSON.stringify(son.find((x) => x.id === yeni.id)) !== JSON.stringify(yeni)) return son; // yazılırken elle değiştirildi ya da silindi
  if (dizi) await diziyiYenile(o, yeni);
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: `🪄 Senaryoda kusur kalmıştı, üretimden hemen önce yeniden yazdım.\n🎬 ${yeni.baslik}\n\n🎙 ${yeni.seslendirmeler.join(" ")}`,
  });
  return son;
}

async function gecmisEkrani(o, sayfa = 0) {
  const g = await gecmisOku(o);
  const N = 8;
  const son = Math.max(0, Math.ceil(g.length / N) - 1);
  const p = Math.min(son, Math.max(0, Number(sayfa) || 0));
  const dilim = g.slice(p * N, p * N + N);
  const s = [`🎞 <b>ÜRETİM GEÇMİŞİ</b>  •  ${g.length} kayıt`];
  if (!g.length) s.push("", "Kayıt bu güncellemeyle başladı. Bundan sonra biten her video süresi ve maliyetiyle burada görünür; önceki videoların YouTube ekranında.");
  dilim.forEach((k, i) =>
    s.push("", `<b>${p * N + i + 1}.</b> ${DURUMLAR[k.durum] || "•"} ${e(kisa(k.baslik, 80))}`, `     ${tarih(k.ts)}${k.dk ? ` • ${k.dk} dk • ${para(k.usd)}` : ""}`)
  );
  if (g.length) s.push("", "✅ yayında  🔔 onay  ⚠️ yüklenemedi  ❌ hata  🔒 gizli");
  await ciz(o, s, [
    ...parcala(dilim.map((k, i) => dugme(`${p * N + i + 1}`, `/kayit ${k.id}`)), 4),
    son ? [p > 0 && dugme("◀️", `/gecmis ${p - 1}`), dugme(`${p + 1}/${son + 1}`, `/gecmis ${p}`), p < son && dugme("▶️", `/gecmis ${p + 1}`)].filter(Boolean) : null,
    [dugme("📺 YouTube Videolarım", "/videolar"), ANA],
  ]);
}

async function kayitKarti(o, id) {
  const [g, yedek, tekrar, adaylar, kalite] = await Promise.all([gecmisOku(o), oku(o, `is_yedek:${id}`), oku(o, `yt_tekrar:${id}`), oku(o, "kahraman_aday", []), kaliteSatiri(o, id)]);
  const k = g.find((x) => x.id === String(id));
  if (!k) return gecmisEkrani(o);
  await ciz(
    o,
    [
      `${DURUMLAR[k.durum]} <b>${e(k.baslik)}</b>`,
      `${DURUM_ADI[k.durum]} • ${tarih(k.ts)}`,
      `${turu(k.tur)} • ${k.sure || "?"} sn • ${e(k.res || "?")}${k.dk ? ` • ${k.dk} dk • ${para(k.usd)}` : ""}`,
      kalite,
      yedek?.konu ? `\n🎯 ${e(kisa(yedek.konu, 400))}` : null,
      k.videoId ? `\n${izlemeAdresi(k.videoId, k.tur)}` : null,
    ],
    [
      k.videoId ? [baglanti("▶️ İzle", izlemeAdresi(k.videoId, k.tur)), dugme("🛠 Videoyu Yönet", `/yt ${k.videoId}`)] : null,
      tekrar ? [dugme("📤 Yalnız Yüklemeyi Tekrarla", `/yukle_tekrar ${k.id}`, "success")] : null,
      yedek ? [dugme("🔁 Aynısını Yeniden Üret", `/tekrar ${k.id}`), ...(yedek.bolumler || yedek.foto?.tanitim ? [] : [yedek.secim ? dugme("🗳 Oylar", "/oylar") : dugme(yedek.dizi ? "➡️ Sonraki Bölüm" : "➡️ Devamını Yaz", `/devam ${k.id}`)])] : null,
      adaylar.some((x) => x.id === k.id) ? [dugme("⭐ Kahramanını Sakla", `/foto al ${k.id}`)] : null,
      [dugme("⬅ Geçmiş", "/gecmis"), ANA],
    ]
  );
}

/** Onay bekleyenleri YouTube'daki gerçek durumla eşitler: Studio'dan açılan veya silinen video listede kalmasın. */
async function onaylariEsitle(o) {
  const bekleyen = (await gecmisOku(o)).filter((k) => k.durum === "onay" && k.videoId).slice(0, 50);
  const token = bekleyen.length && (await o.a.ytAccessToken(o.env));
  const d = token && (await yt(token, `videos?part=status&id=${bekleyen.map((k) => k.videoId).join(",")}`));
  if (!Array.isArray(d?.items)) return; // okunamadıysa kayda dokunulmaz
  for (const { videoId, ts } of bekleyen) {
    const v = d.items.find((x) => x.id === videoId);
    if (v?.status?.privacyStatus === "public") await gecmisDurumu(o, videoId, "yayinda");
    // Yeni yüklenen video YouTube'un listesine geç düşebilir: ilk bir saat "silinmiş" sayılmaz.
    else if (!v && Date.now() - ts > 3600000) await gecmisDurumu(o, videoId, "silindi");
  }
}

async function onayEkrani(o) {
  await onaylariEsitle(o);
  const [g, plan] = await Promise.all([gecmisOku(o), oku(o, "yayin_plani", [])]);
  const d = g.filter((k) => k.durum === "onay" && k.videoId).slice(0, 10);
  const s = [`🔔 <b>ONAYINI BEKLEYENLER</b>  •  ${d.length} video`];
  if (!d.length) s.push("", "Bekleyen video yok.");
  d.forEach((k, i) => {
    const z = plan.find((p) => p.videoId === k.videoId);
    s.push("", `<b>${i + 1}.</b> ${e(kisa(k.baslik, 90))}`, `     ${z ? `⏰ ${tarih(z.ts)} yayınlanacak` : once(k.ts)}`, ...(k.kapi ? [`     🛡 ${e(kisa(kusurSozleri(k.kusur).join(" • "), 160))}`] : []));
  });
  await ciz(o, s, [...parcala(d.map((k, i) => dugme(`${i + 1}`, `/yt ${k.videoId}`)), 5), [dugme("🗓 Yayın Takvimi", "/takvim"), dugme("🔄 Yenile", "/onaylar")], [ANA]]);
}

async function videolarEkrani(o) {
  const token = await o.a.ytAccessToken(o.env);
  if (!token) return ytKopuk(o);
  const k = await kanalOku(o, token);
  const v = k ? await sonVideolar(token, k.liste, 10) : [];
  const s = [`📺 <b>${e(k?.ad || "YouTube")}</b>`, k ? `👥 ${say(k.abone)} abone • 👁 ${say(k.izlenme)} • 🎬 ${say(k.video)}` : "Kanal bilgisi alınamadı."];
  v.forEach((x, i) => {
    const t = x.statistics || {};
    s.push("", `<b>${i + 1}.</b> ${GIZLILIK[x.status?.privacyStatus] || ""} ${e(kisa(x.snippet?.title, 80))}`, `     👁 ${say(t.viewCount)}  👍 ${say(t.likeCount)}  💬 ${say(t.commentCount)}`);
  });
  if (k && !v.length) s.push("", "Henüz video yok.");
  if (v.length) s.push("", "Yönetmek için numaraya dokun.");
  await ciz(o, s, [
    ...parcala(v.map((x, i) => dugme(`${i + 1}`, `/yt ${x.id}`)), 5),
    [dugme("💬 Yorumlar", "/yorumlar"), dugme("📊 İstatistik", "/istatistik")],
    [dugme("🔔 Onaylar", "/onaylar"), dugme("🚀 Yayın Modu", "/yayin_mod")],
    [dugme("🌍 8 Dile Çeviri", "/ceviri"), dugme("📚 Oynatma Listeleri", "/listeler")],
    [dugme("💡 Yeni Başlık", "/basliklar"), dugme("🎣 Başka Açılış", "/acilis")],
    [dugme("🏠 Kanal Sayfam", "/vitrin"), dugme("🔄 Yenile", "/videolar")],
    [ANA],
  ]);
}

export async function videoKarti(o, id, not = "") {
  const token = await o.a.ytAccessToken(o.env);
  if (!token) return ytKopuk(o);
  const [d, plan, koc, cizmeden, gecmis] = await Promise.all([yt(token, `videos?part=snippet,statistics,status&id=${encodeURIComponent(id)}`), oku(o, "yayin_plani", []), oku(o, "koc"), cizmedenTuslari(o, id), gecmisOku(o)]);
  const v = d?.items?.[0];
  if (!v) return ciz(o, [`Video bulunamadı: ${e(d?.error?.message || id)}`], [[dugme("⬅ Videolarım", "/videolar"), ANA]]);
  const t = v.statistics || {};
  const g = v.status?.privacyStatus;
  const z = plan.find((p) => p.videoId === id);
  const kapida = gecmis.find((k) => k.videoId === id && k.kapi);
  const izl = Number(t.viewCount || 0);
  const adres = await videoAdresi(o, id);
  if (g === "public") await gecmisDurumu(o, id, "yayinda");
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `🎬 <b>${e(v.snippet?.title)}</b>`,
      `${GIZLILIK[g] || ""} ${GIZLILIK_ADI[g] || e(g)}${v.snippet?.publishedAt ? ` • ${tarih(Date.parse(v.snippet.publishedAt))}` : ""}`,
      z ? `⏰ ${tarih(z.ts)} kendiliğinden yayınlanacak` : null,
      ...(g !== "public" && kapida ? ["", ...kusurSozleri(kapida.kusur).map((x) => `🛡 ${e(x)}`)] : []),
      "",
      `👁 ${say(izl)} izlenme`,
      `👍 ${say(t.likeCount)} beğeni${izl ? ` (%${((100 * Number(t.likeCount || 0)) / izl).toFixed(1)})` : ""}`,
      `💬 ${say(t.commentCount)} yorum`,
      izlenmeSatiri(koc, id),
      v.snippet?.description ? `\n<blockquote expandable>${e(kisa(v.snippet.description, 900))}</blockquote>` : null,
    ],
    [
      g === "public"
        ? [baglanti("▶️ İzle", adres), dugme("🔒 Gizliye Al", `/yt_gizle ${id}`, "danger")]
        : [dugme("🚀 Herkese Aç", `/yayinla ${id}`, "success"), z ? dugme("⏰ Zamanı İptal Et", `/zamanla ${id} iptal`) : dugme("⏰ Zamanla", `/zamanla ${id}`)],
      g === "public" ? null : [baglanti("▶️ İzle", adres)],
      [dugme("💡 Yeni Başlık", `/basliklar yaz ${id}`), dugme("✏️ Başlık", `/duzenle ytbaslik ${id}`), dugme("✏️ Açıklama", `/duzenle ytaciklama ${id}`)],
      koc?.videolar?.[id]?.terk?.sahne === 1 ? [dugme("🎣 Başka Açılışla Dene", `/acilis yaz ${id}`)] : null,
      [dugme("🌍 8 Dile Çevir", `/ceviri ${id}`), dugme("🔄 Yenile", `/yt ${id}`)],
      cizmeden,
      [dugme("⬅ Videolarım", "/videolar"), ANA],
    ]
  );
}

/** Şimdiden sonraki ilk `n` yayın saati (İstanbul). */
function sonrakiSaatler(n, simdi = Date.now()) {
  const gece = Date.parse(`${gun(simdi)}T00:00:00Z`) - 3 * 3600000;
  return [0, 1, 2].flatMap((g) => SAATLER.map((s) => gece + (g * 24 + s) * 3600000)).filter((t) => t > simdi + 5 * 60000).slice(0, n);
}

/** Mert'in takvimden çıkardığı video toplu dizmeyle ya da podun yinelediği bildirimle geri girmesin; elle saat verince işaret kalkar. */
async function takvimDisi(o, id, disi) {
  const g = await gecmisOku(o);
  const k = g.find((x) => x.videoId === id);
  if (!k || Boolean(k.takvim_disi) === disi) return;
  if (disi) k.takvim_disi = true;
  else delete k.takvim_disi;
  await yaz(o, "uretim_gecmis", g);
}

async function zamanla(o, id, secim) {
  const plan = await oku(o, "yayin_plani", []);
  const digerleri = plan.filter((p) => p.videoId !== id);
  if (secim === "iptal") {
    await yaz(o, "yayin_plani", digerleri);
    await takvimDisi(o, id, true);
    return videoKarti(o, id, "✅ Zamanlama iptal edildi. Sen açmadıkça ya da yeni saat vermedikçe yayınlanmaz.");
  }
  const ts = Number(secim) * 1000;
  if (ts > Date.now()) {
    await yaz(o, "yayin_plani", [...digerleri, { videoId: id, ts }]);
    await takvimDisi(o, id, false);
    return videoKarti(o, id, `✅ ${tarih(ts)} için zamanlandı.`);
  }
  if (secim) return videoKarti(o, id, "⚠️ Seçilen saat geçti, zamanlanmadı. Yeni bir saat seç.");
  await ciz(
    o,
    ["⏰ <b>NE ZAMAN YAYINLANSIN?</b>", "Seçtiğin saatte (en geç 15 dakika içinde) herkese açılır ve ilk yorum atılır."],
    [...parcala(sonrakiSaatler(6).map((t) => dugme(`${gun(t) === gun() ? "Bugün" : gun(t) === gun(Date.now() + 86400000) ? "Yarın" : tarih(t).slice(0, 5)} ${saatDk(t)}`, `/zamanla ${id} ${t / 1000}`)), 2), [dugme("⬅ Geri", `/yt ${id}`)]]
  );
}

async function istatistikEkrani(o) {
  const [g, token, gunluk] = await Promise.all([gecmisOku(o), o.a.ytAccessToken(o.env), oku(o, "kanal_gunluk", [])]);
  const k = token ? await kanalOku(o, token) : null;
  const v = k ? await sonVideolar(token, k.liste, 25) : [];
  const s = ["📊 <b>İSTATİSTİK</b>", "", "<b>Üretim</b>"];
  for (const [ad, n] of [["Bugün", 1], ["7 gün", 7], ["30 gün", 30]]) {
    const sinir = gun(Date.now() - (n - 1) * 86400000);
    const d = g.filter((x) => gun(x.ts) >= sinir);
    s.push(`${ad}: ${d.filter((x) => x.durum !== "hata").length} video • ${d.filter((x) => x.durum === "hata").length} hata • Harcama: ${para(topla(d, (x) => x.usd))}`);
  }
  const ort = ortalama(g);
  if (ort) s.push(`Video başına ortalama: ${ort.dk.toFixed(0)} dk • ${para(ort.usd)}`);
  const gunler = Array.from({ length: 7 }, (_, i) => gun(Date.now() - (6 - i) * 86400000));
  const adet = gunler.map((d) => g.filter((x) => gun(x.ts) === d && x.durum !== "hata").length);
  if (Math.max(...adet)) s.push("", "<pre>" + gunler.map((d, i) => `${d.slice(8)}.${d.slice(5, 7)} ${"█".repeat(Math.round((10 * adet[i]) / Math.max(...adet)))} ${adet[i]}`).join("\n") + "</pre>");
  s.push("", "<b>Kanal</b>");
  if (k) {
    s.push(`👥 ${say(k.abone)} abone • 👁 ${say(k.izlenme)} izlenme • 🎬 ${say(k.video)} video`);
    // Ölçüm gece yarısı yapılır: "Bugün" bugünün ölçümünden, "7 gün" altı gün öncekinden sayılır (yukarıdaki üretim gibi)
    for (const [ad, n] of [["Bugün", 1], ["7 gün", 7], ["30 gün", 30]]) {
      const eski = gunluk.find((x) => x.gun === gun(Date.now() - (n - 1) * 86400000));
      if (eski) s.push(`${ad}: ${isaretli(k.abone - eski.abone)} abone • ${isaretli(k.izlenme - eski.izlenme)} izlenme`);
    }
    if (!gunluk.length) s.push("Büyüme karşılaştırması yarından itibaren görünür.");
    const en = v.filter((x) => x.status?.privacyStatus === "public").sort((a, b) => Number(b.statistics?.viewCount || 0) - Number(a.statistics?.viewCount || 0)).slice(0, 3);
    if (en.length) s.push("", "<b>Son 25 videonun en çok izlenenleri</b>");
    en.forEach((x, i) => s.push(`${["🥇", "🥈", "🥉"][i]} ${e(kisa(x.snippet?.title, 60))} • 👁 ${say(x.statistics?.viewCount)}`));
  } else s.push("YouTube verisi alınamadı.");
  await ciz(o, s, [[dugme("🏅 Haftalık Karne", "/karne"), dugme("🔎 İncelemeler", "/inceleme")], [dugme("💵 Para Kazanma Yolu", "/kazanc")], [dugme("🎞 Geçmiş", "/gecmis"), dugme("📺 Videolarım", "/videolar")], [dugme("🔄 Yenile", "/istatistik"), ANA]]);
}

async function finansEkrani(o) {
  const [h, g, ay] = await Promise.all([hesap(o), gecmisOku(o), ayarlar(o)]);
  if (!h) return ciz(o, ["💰 <b>RunPod yanıt vermiyor</b>", "Bakiye okunamadı, birazdan yenile."], [[dugme("🔄 Yenile", "/bakiye"), ANA]]);
  const ort = ortalama(g);
  const son7 = g.filter((k) => k.ts > Date.now() - 7 * 86400000);
  await ciz(
    o,
    [
      "💰 <b>FİNANS</b>",
      "",
      `Bakiye: <b>${para(h.bakiye)}</b>${ay.uyari && h.bakiye !== null && h.bakiye < ay.uyari ? " ⚠️" : ""}`,
      h.saatlik > 0 ? `Şu anki harcama: ${para(h.saatlik)}/saat (disk dahil)` : null,
      h.saatlik > 0 && h.bakiye !== null ? `Bu hızla: <b>${sureYaz(h.bakiye / h.saatlik)}</b> yeter` : null,
      `${KART_ADI} üretim: ${h.bakiye === null ? "" : `${(h.bakiye / KART_SAAT).toFixed(1)} saat `}(${para(KART_SAAT)}/saat)`,
      "",
      ort ? `Video başına: ${para(ort.usd)} → yaklaşık <b>${ort.usd && h.bakiye !== null ? Math.floor(h.bakiye / ort.usd) : "?"} video</b>` : "Video başına maliyet ilk üretimden sonra hesaplanır.",
      `Son 7 gün üretim: ${son7.length} iş • ${para(topla(son7, (k) => k.usd))}`,
      `Düşük bakiye uyarısı: ${ay.uyari ? `${para(ay.uyari)} altında` : "kapalı"}`,
    ],
    [
      [baglanti("💳 Bakiye Yükle", "https://www.runpod.io/console/user/billing")],
      [dugme("🔔 Uyarı Sınırı", "/uyari"), dugme("💸 GPU Fiyatları", "/gpulist")],
      [dugme("🖥 Podlar", "/podlar"), dugme("💾 Depolama", "/depolama")],
      [dugme("🔄 Yenile", "/bakiye"), ANA],
    ]
  );
}

export const saatAdi = (s) => (s === null || s === undefined ? "kapalı" : `${String(s).padStart(2, "0")}:00`);

async function ayarEkrani(o) {
  const [mod, video, sn] = await Promise.all([o.a.yayinModu(o.env), o.a.sihirbazAyar(o.env), bostaSn(o.env, o.a.kvGet)]);
  await ciz(
    o,
    [
      "⚙️ <b>AYARLAR</b>",
      "",
      `🎛 Yeni videolar: <b>${ayarOzeti(video)}</b>`,
      `🎙 Anlatıcı: <b>${anlaticiAdi(video.anlatici)}</b> • 🔤 Altyazı: <b>${altyaziAdi(video.altyazi)}</b>`,
      `🚀 Yayın modu: <b>${MOD_ADI[mod]}</b>`,
      `⏱ Pod iş bitince <b>${sureAdi(sn)}</b> sonra kapanır`,
    ],
    [
      [dugme("🎛 Video Ayarları", "/video_ayar", "primary"), dugme("🚀 Yayın Modu", "/yayin_mod")],
      [dugme("⏱ Kapanma Süresi", "/kapanma"), dugme("🔔 Bildirimler", "/bildirimler")],
      [dugme("💰 Para ve Podlar", "/bakiye"), dugme("🩺 Sistem", "/sistem")],
      [dugme("🔑 Key'ler", "/key"), ANA],
    ]
  );
}

const SECIMLER = {
  "/rapor_ayar": { alan: "rapor", ad: "🗞 GÜNLÜK RAPOR", ne: "Her gün seçtiğin saatte üretim, harcama, bakiye ve kanal özeti gelir.", degerler: SAATLER, yaz: saatAdi, ek: [dugme("🗞 Şimdi Göster", "/rapor")] },
  "/hatirlat": { alan: "hatirlat", ad: "⏰ ÜRETİM HATIRLATMASI", ne: "Her gün seçtiğin saatte üretimi başlatma düğmesi gelir. Pod yalnız sen dokununca açılır.", degerler: SAATLER, yaz: saatAdi },
  "/uyari": { alan: "uyari", ad: "🔔 DÜŞÜK BAKİYE UYARISI", ne: "Bakiye seçtiğin tutarın altına inince bir kez haber verir.", degerler: [1, 2, 5, 10], yaz: (d) => `$${d}` },
};

async function secimEkrani(o, komut, secim) {
  const t = SECIMLER[komut];
  const ay = await ayarlar(o);
  const deger = secim === "kapat" ? null : Number(secim);
  if (secim && (deger === null || t.degerler.includes(deger))) {
    ay[t.alan] = deger;
    await yaz(o, "panel_ayar", ay);
  }
  await ciz(
    o,
    [`<b>${t.ad}</b>`, t.ne],
    [
      t.degerler.map((d) => dugme(`${ay[t.alan] === d ? "✅ " : ""}${t.yaz(d)}`, `${komut} ${d}`)),
      [dugme(`${ay[t.alan] === null ? "✅ " : ""}Kapalı`, `${komut} kapat`), ...(t.ek || [])],
      [dugme("⬅ Bildirimler", "/bildirimler"), ANA],
    ]
  );
}

async function raporGonder(o) {
  const [h, g, token, kuyruk, gunluk] = await Promise.all([hesap(o), gecmisOku(o), o.a.ytAccessToken(o.env), o.a.kuyrukOku(o.env).catch(() => []), oku(o, "kanal_gunluk", [])]);
  const k = token ? await kanalOku(o, token) : null;
  const d = g.filter((x) => gun(x.ts) === gun());
  const onay = g.filter((x) => x.durum === "onay").length;
  // Ölçümler gece yarısınındır. Dünün ölçümünden bugüne kadarki fark tek sayı yazılınca dünkü artış iki raporda birden sayılıyordu.
  const [buGece, dunGece] = [0, 1].map((n) => gunluk.find((x) => x.gun === gun(Date.now() - n * 86400000)));
  const artis = (alan) => {
    const s = buGece ? [`bugün ${isaretli(k[alan] - buGece[alan])}`, dunGece && `dün ${isaretli(buGece[alan] - dunGece[alan])}`] : [dunGece && `dünden beri ${isaretli(k[alan] - dunGece[alan])}`];
    return s.some(Boolean) ? ` (${s.filter(Boolean).join(", ")})` : "";
  };
  const ort = ortalama(g);
  const kendi = await kendiRaporu(o.env).catch(() => null);
  await ciz(
    o,
    [
      `🗞 <b>GÜNLÜK RAPOR</b>  •  ${tarih()}`,
      "",
      `🎬 Bugün: <b>${d.filter((x) => x.durum !== "hata").length} video</b>${d.some((x) => x.durum === "hata") ? ` • ${d.filter((x) => x.durum === "hata").length} hata` : ""}${d.length ? ` • ${para(topla(d, (x) => x.usd))}` : ""}`,
      ...d.slice(0, 6).map((x) => `     ${DURUMLAR[x.durum]} ${e(kisa(x.baslik, 60))}`),
      `📋 Kuyrukta: ${kuyruk.length} iş${onay ? ` • 🔔 ${onay} onay bekliyor` : ""}`,
      k ? `📺 ${say(k.abone)} abone${artis("abone")} • ${say(k.izlenme)} izlenme${artis("izlenme")}` : "📺 YouTube verisi alınamadı",
      h ? `💰 Bakiye: ${h.bakiye === null ? "okunamadı" : para(h.bakiye)}${ort?.usd && h.bakiye !== null ? ` • yaklaşık ${Math.floor(h.bakiye / ort.usd)} video` : ""}${h.acik.length ? ` • 🟢 ${h.acik.length} pod açık` : ""}` : "💰 Bakiye okunamadı",
      ...(kendi ? ["", `🤖 <b>Son ${RAPOR_GUN} günde kendi başıma</b>`, ...raporSatirlari(kendi)] : []),
    ],
    [[dugme("📋 Kuyruk", "+/kuyruk"), dugme("📊 İstatistik", "+/istatistik")], [dugme("⚡ Panel", "+/panel")]]
  );
}

async function sistemEkrani(o) {
  const { env, a } = o;
  const olc = async (ad, is) => {
    const t = Date.now();
    try {
      const not = await is();
      return `🟢 <b>${ad}</b> • ${Date.now() - t} ms${not ? ` • ${e(kisa(not, 80))}` : ""}`;
    } catch (h) {
      return `🔴 <b>${ad}</b> • ${e(kisa(h?.message || h, 120))}`;
    }
  };
  const http = async (url, headers) => {
    const r = await fetch(url, { signal: AbortSignal.timeout(7000), headers: { "User-Agent": "MertEngineBot", ...headers } });
    if (!r.ok) throw new Error(`HTTP ${r.status}`);
    return r.json();
  };
  const sonuc = await Promise.all([
    olc("Telegram", async () => {
      const w = (await a.tgCall(env.TELEGRAM_BOT_TOKEN, "getWebhookInfo", {}))?.result;
      if (!w?.url) throw new Error("webhook kayıtlı değil");
      return w.pending_update_count ? `${w.pending_update_count} mesaj sırada` : "";
    }),
    olc("Kayıt deposu", async () => `${(await a.kuyrukOku(env)).length} iş kuyrukta`),
    olc("RunPod", async () => {
      const [{ bakiye }, nobet] = await Promise.all([a.podListesi(env), a.kvGet(env, "nobetci", null, "json")]);
      return `${para(bakiye)}${nobet?.runpod === "kapali" ? ", anahtarı yenile: pod açma izni eksik" : ""}`;
    }),
    olc("YouTube", async () => {
      const { token, kapali, biter } = await a.ytOturum(env);
      if (!token) throw new Error(kapali ? "oturum kapalı, Anahtarlar'dan yeniden bağla" : "Google şu an yanıt vermiyor");
      const k = await kanalOku(o, token);
      if (!k) throw new Error("kanal okunamadı (günlük kota dolmuş olabilir)");
      return biter ? `${k.ad}, izin ${tarih(biter)} tarihinde dolar` : k.ad;
    }),
    olc("Groq (senaryo)", async () => {
      const liste = (await http(`${GROQ}/models`, { Authorization: `Bearer ${env.GROQ_API_KEY}` })).data || [];
      const kalkan = await modelDurumu(env, liste);
      const adi = (x) => x.split("/").at(-1);
      return kalkan.length ? kalkan.map((x) => `${adi(x.model)} kaldırılmış, ${x.yerine ? `yerine ${adi(x.yerine)}` : "öteki modeller yazıyor"}`).join("; ") : `${liste.length} model`;
    }),
    olc("Bot güncellemesi", async () => {
      const r = (await http(`https://api.github.com/repos/${a.GITHUB_REPO}/actions/workflows/deploy-worker.yml/runs?per_page=1`, env.GITHUB_TOKEN ? { Authorization: `Bearer ${env.GITHUB_TOKEN}` } : {})).workflow_runs?.[0];
      if (r?.conclusion === "failure") throw new Error("son güncelleme başarısız, bot eski sürümde");
      return r ? `${once(Date.parse(r.updated_at))}: ${r.display_title}` : "";
    }),
  ]);
  await ciz(o, ["🩺 <b>SİSTEM SAĞLIĞI</b>", "", ...sonuc], [
    [dugme("🔑 Anahtarlar", "/anahtarlar"), dugme("🌐 Site", "+/site")],
    [dugme("🔬 Ar-Ge Radar", "/arge"), dugme("📖 Bütün Komutlar", "/yardim")],
    [dugme("🔧 Kendini Onarma", "/onarim"), dugme("🧩 Özelliklerim", "/ozellikler")],
    [dugme("⬅ Ayarlar", "/ayarlar"), ANA],
  ]);
}

const yardimEkrani = (o) =>
  ciz(
    o,
    [
      "📖 <b>NELER YAPABİLİRİM?</b>",
      "",
      "<b>🎬 Üretim</b>",
      "/yeni yeni video • /uret &lt;konu&gt; doğrudan ekle",
      "/kuyruk sırala, düzenle, sil • /uret_baslat podu aç ve üret",
      "/otopilot her gün kendiliğinden üretim • /fikir fikir defteri • /plan haftalık plan",
      "/otofabrika seri üretim • /video_durum motor • /link pod videoları",
      "/gecmis üretilenler • /senaryo &lt;konu&gt; yalnız metin",
      "/dizi aynı kahramanla süren bölümler • /altyazi yazı stili",
      "/trend gündemden özgün fikirler • /ilham beğendiğin kanallardan • /film bölümleri uzun videoda birleştir",
      "/secim &lt;konu&gt; A mı B mi diye biten bölüm • /oylar yorum oyları",
      "",
      "<b>📺 YouTube</b>",
      "/videolar yönet • /onaylar yayın bekleyenler",
      "/yorumlar izleyiciye hazır yanıtlar • /ceviri 8 dile çeviri • /listeler oynatma listeleri • /yayin_mod",
      "/basliklar az izlenen videoya yeni başlık • /acilis başka açılış • /vitrin kanal sayfan",
      "/takvim biten videolar her gün seçtiğin saatte çıksın",
      "/hesaplar bağlı hesapların: TikTok, Instagram ve başka YouTube kanalı bağla",
      "",
      "<b>💰 Para ve podlar</b>",
      "/bakiye • /gpulist • /depolama",
      "/podlar • /ac • /kapat • /hepsinikapat • /yeni_pod • /sil_liste",
      "/kapanma &lt;süre&gt; iş bitince pod ne kadar beklesin",
      "/sessiz &lt;saatler&gt; o saatlerde mesajlar ötmeden gelsin",
      "",
      "<b>📊 Takip ve ayar</b>",
      "/istatistik • /karne • /inceleme • /rapor • /ayarlar • /video_ayar • /sistem",
      "/anahtarlar YouTube, Groq, RunPod bağlantısını yenile • /yedek",
      "",
      "<b>🧠 Diğer</b>",
      "/bul &lt;söz&gt; botta ekran, video, fikir ara • /ara &lt;soru&gt; internette ara • /unut sohbeti unut",
      "/gelistir &lt;istek&gt; bota yeni özellik iste • /onarim hata defteri • /arge • /repo",
      "📷 Fotoğraf at: ne olduğunu söylerim, istersen filmin kahramanı yaparım • /foto kahramanların • /tanitim ürününe reklam videosu",
      "🆘 Takıldığın ekranın görüntüsünü at: neye basacağını söylerim",
      "🎬 Kendi videonu at: bağlı hesaplarında paylaşırım",
      "🎙 Ses kaydı at: söylediğini yaparım",
      "💬 Komut bilmen gerekmez: \"korku videosu ekle, 20 saniye olsun\", \"ikinci işi başa al\" gibi yaz, yaparım. Para harcatan, silen ve yayınlayan işte önce düğmeyle sorarım.",
    ],
    [[dugme("🧭 Rehber: Sırada Ne Var", "/rehber", "primary"), dugme("🔎 Bul", "/bul")], [dugme("🆕 Yenilikler", "/yenilikler")], [dugme("⚙️ Ayarlar", "/ayarlar"), ANA]]
  );

// ───────── Yanıtla düzenleme ─────────
// İstem mesajının ilk satırı hangi alanın düzenlendiğini taşır; ayrıca durum saklanmaz.
export const ALANLAR = {
  baslik: { ad: "Başlık", kaynak: "is", alan: "baslik", sinir: 100 },
  aciklama: { ad: "Açıklama", kaynak: "is", alan: "aciklama", sinir: 3000 },
  yorum: { ad: "İlk yorum", kaynak: "is", alan: "ilk_yorum", sinir: 500 },
  kapak: { ad: "Kapak yazısı", kaynak: "is", alan: "kapak", sinir: 40, ornek: "2-4 kelime en iyisi" },
  istek: { ad: "Senaryo isteği", kaynak: "istek", sinir: 3000, ornek: "Örn: daha komik olsun, finalde robot dans etsin" },
  ytbaslik: { ad: "Video başlığı", kaynak: "yt", alan: "title", sinir: 100 },
  ytaciklama: { ad: "Video açıklaması", kaynak: "yt", alan: "description", sinir: 4500 },
};

async function duzenleIste(o, alan, id) {
  const t = ALANLAR[alan];
  if (!t || !id) return anaEkran(o);
  let simdiki = "";
  if (t.kaynak === "is") {
    const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === id);
    if (!is) return isKarti(o, id);
    simdiki = is[t.alan];
  } else if (t.kaynak === "yt") {
    const token = await o.a.ytAccessToken(o.env);
    if (!token) return ytKopuk(o);
    simdiki = (await yt(token, `videos?part=snippet&id=${encodeURIComponent(id)}`))?.items?.[0]?.snippet?.[t.alan];
  }
  simdiki = String(simdiki || ""); // satır sonları korunur: Mert kopyalayıp düzeltince açıklama tek paragrafa inmesin
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: `✏️ ${t.ad} • #${id}\nYenisini bu mesaja yanıt olarak yaz (en çok ${t.sinir} karakter).${simdiki ? `\n\nŞu anki (dokununca kopyalanır):\n<code>${e(simdiki.slice(0, 3500))}</code>${simdiki.length > 3500 ? "\n⚠️ Metin uzun, sonu burada görünmüyor." : ""}` : ""}`,
    parse_mode: "HTML",
    reply_markup: { force_reply: true, input_field_placeholder: t.ornek || `Yeni ${t.ad.toLocaleLowerCase("tr")}` },
  });
}

/** Videonun başlığını (title) ya da açıklamasını (description) değiştirir: { hata } ya da { not: mesajın sonuna, video: önceki hâli }; video okunamazsa null. */
export async function ytDegistir(o, id, alan, yeni) {
  const token = await o.a.ytAccessToken(o.env);
  const v = token && (await yt(token, `videos?part=snippet,localizations,statistics,status&id=${encodeURIComponent(id)}`))?.items?.[0], s = v?.snippet;
  if (!s) return null;
  // videos.update gönderilmeyen alanları siler: mevcut değerlerin hepsi geri yollanır.
  const snippet = { title: s.title, description: s.description || "", categoryId: s.categoryId || "22", tags: s.tags || [] };
  for (const dil of ["defaultLanguage", "defaultAudioLanguage"]) if (s[dil]) snippet[dil] = s[dil];
  snippet[alan] = yeni;
  const r = await yt(token, "videos?part=snippet", { method: "PUT", body: JSON.stringify({ id, snippet }) });
  if (!r?.id) return { hata: r?.error?.message || "bilinmeyen hata" };
  const yenilenir = cevrilmis(v) && (await ceviriSiraya(o, id, true));
  const oteki = (await o.a.kopyaYazisi?.(o, id, alan, s[alan] || "", yeni)) || "";
  return {
    not: (yenilenir ? " Çevirilerini de birazdan yenilerim." : "") + oteki,
    video: { id, baslik: s.title, ts: Date.parse(s.publishedAt) || 0, izlenme: Number(v.statistics?.viewCount || 0), yayinda: v.status?.privacyStatus === "public" },
  };
}

/** Düzenleme istemine verilen yanıtı uygular. Mesaj böyle bir yanıt değilse false döner. */
export async function duzenlemeYaniti(o, istem, metin) {
  const [, ad, id] = String(istem || "").match(/^✏️ (.+?) • #([\w-]+)\n/) || [];
  const t = Object.values(ALANLAR).find((x) => x.ad === ad);
  if (!t || metin.startsWith("/") || (t.kaynak === "yt" && o.env.YETKI && !o.env.YETKI.pod)) return false;
  const yeni = metin.trim();
  const uyar = (m) => o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: m });
  if ([...yeni].length > t.sinir) {
    await uyar(`⚠️ ${[...yeni].length} karakter yazdın, sınır ${t.sinir}. Kısaltıp aynı mesaja tekrar yanıtla.`);
    return true;
  }
  if (t.kaynak !== "istek" && /[<>]/.test(yeni)) {
    await uyar("⚠️ YouTube < ve > işaretlerini kabul etmiyor. Onları çıkarıp aynı mesaja tekrar yanıtla.");
    return true;
  }
  if (t.kaynak !== "yt" && uretilenMi(await uretimOku(o), id)) await isKarti(o, id, URETIM_NOTU);
  else if (t.kaynak === "istek") await yenidenYaz(o, id, yeni);
  else if (t.kaynak === "is") {
    await isDegistir(o, id, (is) => void Object.assign(is, { [t.alan]: yeni, elle: true }));
    await isKarti(o, id, `✅ ${t.ad} değişti.`);
  } else {
    const r = await ytDegistir(o, id, t.alan, yeni);
    if (!r) await ytKopuk(o);
    else await videoKarti(o, id, r.hata ? `❌ Değiştirilemedi: ${e(r.hata)}` : `✅ ${t.ad} değişti.${r.not}`);
  }
  return true;
}

// ───────── Yönlendirici ─────────
const onayIste = (o, soru, evet, komut, geri) => ciz(o, soru, [[dugme(evet, komut, "danger"), dugme("Vazgeç", geri)]]);

/** Panel komutuysa çalıştırıp true döner; değilse dokunmaz. */
export async function panelKomutu(cmd, parts, o) {
  const [, p1 = "", p2 = ""] = parts;
  switch (cmd) {
    case "/start":
      await anaEkran({ ...o, klavye: true });
      return true;
    case "/panel":
      await anaEkran(o);
      return true;
    case "/yardim":
    case "/help":
      await yardimEkrani(o);
      return true;
    case "/yeni":
      await o.a.runCommand("/kat_video", o.env, o.chatId, o.messageId);
      return true;
    case "/podlar":
    case "/durum":
      await podEkrani(o);
      return true;
    case "/kuyruk":
    case "/uret_liste":
      await kuyrukEkrani(o, p1);
      return true;
    case "/is":
      await isKarti(o, p1);
      return true;
    case "/is_tasi": {
      let not = "✅ Sıra değişti.";
      await isDegistir(o, p1, (is, kuyruk, i) => {
        const hedef = p2 === "bas" ? 0 : p2 === "yukari" ? i - 1 : i + 1;
        if (hedef < 0 || hedef >= kuyruk.length || hedef === i) {
          not = hedef === i ? "✅ Zaten en başta." : `⚠️ Zaten en ${hedef < 0 ? "başta" : "sonda"}.`;
          return false;
        }
        kuyruk.splice(i, 1);
        kuyruk.splice(hedef, 0, is);
      });
      await isKarti(o, p1, not);
      return true;
    }
    case "/is_kalite": {
      let not = await sabitNotu(o, (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === p1));
      if (!not && KALITELER.includes(p2)) {
        await isDegistir(o, p1, (is) => (is.cozunurluk === p2 ? false : void (is.cozunurluk = p2)));
        not = `✅ Kalite ${p2.replace("60", "")}.`;
      }
      await isKarti(o, p1, not);
      return true;
    }
    case "/is_altyazi": {
      const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === p1);
      let not = await sabitNotu(o, is);
      if (is && !not && !p2) {
        await altyaziEkrani(o, is.altyazi || "oto", `/is_altyazi ${p1}`, `🔤 ALTYAZI STİLİ\n${kisa(is.baslik || is.konu, 90)}`, [dugme("⬅ Geri", `/is ${p1}`)]);
        return true;
      }
      if (is && !not && altyaziMi(p2)) {
        await isDegistir(o, p1, (k) => void (k.altyazi = p2));
        not = `✅ Altyazı: ${altyaziAdi(p2)}`;
      }
      await isKarti(o, p1, not);
      return true;
    }
    case "/is_anlatici": {
      const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === p1);
      let not = (await sabitNotu(o, is)) || (is && sesiSabit(is) ? "⚠️ Serinin sesi bölümden bölüme değişmez." : "");
      if (is && !not && !p2) {
        await secenekEkrani(o, "anlatici", is.anlatici_elle ? is.anlatici : "", `/is_anlatici ${p1}`, dugme("⬅ Geri", `/is ${p1}`), `🎬 ${e(kisa(is.baslik || is.konu, 90))}\nŞu an: ${anlaticiAdi(is.anlatici)}`, [await isSesDugmesi(o, is, `/is_anlatici ${p1}`), [dugme("🎵 Müzik", `/is_muzik ${p1}`)]]);
        return true;
      }
      if (is && !not && p2 === "klon") {
        await isSesEkrani(o, is, `/is_anlatici ${p1}`);
        return true;
      }
      if (is && !not && p2.startsWith("klon:")) not = await isSesiSec(o, p2.slice(5), (ses) => isDegistir(o, p1, (k) => void (k.anlatici_kayit = ses)));
      if (is && !not && anlaticiMi(p2)) {
        // "Oto" sesi boş bırakır: pod, sözlerin duygusundan seçer (otonom_audio.ruh_bul).
        await isDegistir(o, p1, (k) => void Object.assign(k, { anlatici: p2 === "oto" ? "" : p2, anlatici_elle: p2 !== "oto" }));
        not = `✅ Anlatıcı: ${anlaticiAdi(p2)}`;
      }
      await isKarti(o, p1, not);
      return true;
    }
    case "/is_muzik": {
      const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === p1);
      let not = await sabitNotu(o, is);
      if (is && !not && !p2) {
        await muzikEkrani(o, is, `/is_muzik ${p1}`, dugme("⬅ Geri", `/is ${p1}`), `🎬 ${e(kisa(is.baslik || is.konu, 90))}`);
        return true;
      }
      if (is && !not) {
        const secim = await isMuzigiSec(o, p2);
        if (secim.degistir) await isDegistir(o, p1, secim.degistir);
        not = secim.not;
      }
      await isKarti(o, p1, not);
      return true;
    }
    case "/is_kurgu": {
      const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === p1);
      let not = await sabitNotu(o, is);
      if (is && !not && kurguDugmesi(is).some((d) => d.callback_data.endsWith(` ${p2}`))) {
        await isDegistir(o, p1, (k) => void (k.kurgu = p2));
        not = p2 === "sade" ? "✅ Sade kurgu: yakın planlar çizilmez, üretim kısalır." : "✅ Sinema kurgusu.";
      }
      await isKarti(o, p1, not);
      return true;
    }
    case "/is_sil":
      await onayIste(o, ["🗑 <b>Bu iş kuyruktan silinsin mi?</b>"], "🗑 Evet, Sil", `/uret_sil ${p1}`, `/is ${p1}`);
      return true;
    case "/uret_yenile":
      await yenidenYaz(o, p1);
      return true;
    case "/duzenle":
      await duzenleIste(o, p1, p2);
      return true;
    case "/gecmis":
      await gecmisEkrani(o, p1);
      return true;
    case "/kayit":
      await kayitKarti(o, p1);
      return true;
    case "/tekrar": {
      const is = await oku(o, `is_yedek:${p1}`);
      if (!is) {
        await kayitKarti(o, p1);
        return true;
      }
      const kuyruk = await o.a.kuyrukOku(o.env);
      if (kuyruk.length >= 30) throw new Error("Kuyruk dolu (30 iş). Önce birkaçını üret veya sil.");
      const { hazir_video, asil_id, yayin_ani, ...temiz } = is; // eski dosyayı yeniden yüklemesin, gerçekten üretsin; ilk videonun yayın saati de geçmez
      const yeni = { ...temiz, elle: true, id: `${is.bolumler ? "film_" : ""}${Date.now().toString(36).slice(-6)}t` };
      await yaz(o, "uret_kuyruk", [...kuyruk, yeni]);
      await isKarti(o, yeni.id, "✅ Aynı senaryo kuyruğa eklendi.");
      return true;
    }
    case "/onaylar":
      await onayEkrani(o);
      return true;
    case "/videolar":
    case "/sonvideolar":
      await videolarEkrani(o);
      return true;
    case "/yt":
      await videoKarti(o, p1);
      return true;
    case "/yt_gizle": {
      if (p2 !== "evet") {
        await onayIste(o, ["🔒 <b>Video gizliye alınsın mı?</b>", "İzleyiciler göremez. İstediğin zaman yeniden açabilirsin."], "🔒 Evet, Gizle", `/yt_gizle ${p1} evet`, `/yt ${p1}`);
        return true;
      }
      const token = await o.a.ytAccessToken(o.env);
      const hata = token ? await o.a.ytGizlilik(token, p1, "private") : "YouTube bağlantısı yenilenemedi";
      if (!hata) await gecmisDurumu(o, p1, "gizli");
      await videoKarti(o, p1, hata ? `❌ Gizlenemedi: ${e(hata)}` : "🔒 Video gizliye alındı.");
      return true;
    }
    case "/zamanla":
      await zamanla(o, p1, p2);
      return true;
    case "/istatistik":
    case "/kanal":
      await istatistikEkrani(o);
      return true;
    case "/bakiye":
    case "/kat_finans":
      await finansEkrani(o);
      return true;
    case "/ayarlar":
    case "/kat_sistem":
      await ayarEkrani(o);
      return true;
    case "/rapor_ayar":
    case "/hatirlat":
    case "/uyari":
      await secimEkrani(o, cmd, p1);
      return true;
    case "/rapor":
    case "/ozet":
      await raporGonder(o);
      return true;
    case "/sistem":
    case "/ping":
      await sistemEkrani(o);
      return true;
    default:
      return false;
  }
}

// ───────── 15 dakikalık zamanlayıcı ─────────
/** Zamanlı yayın, düşük bakiye uyarısı, yarıda kalan üretim, günlük rapor, hatırlatma ve kanal ölçümü. acikPod: açık üretim podu sayısı, ucret: saatlik tutarları. RunPod okunamadıysa bakiye ve acikPod null gelir. */
export async function panelZamanlayici(o, bakiye, acikPod = null, ucret = 0) {
  const { env, a } = o;
  const simdi = Date.now();
  const bugun = gun(simdi);
  const saat = ist(simdi).getUTCHours();
  const [ay, eski, plan, uretim] = await Promise.all([ayarlar(o), oku(o, "panel_durum"), oku(o, "yayin_plani", []), uretimOku(o)]);
  // İlk çalışmada bugünü yapılmış say: güncelleme gelir gelmez rapor yağmasın.
  const d = eski?.rapor ? { ...eski } : { ...eski, rapor: bugun, hatirlat: bugun };
  const isler = [];

  const vakti = plan.filter((p) => p.ts <= simdi);
  if (vakti.length) {
    // Önce plandan düş: yayın yarıda kalırsa bot aynı videoyu her 15 dakikada yeniden denemesin, "Tekrar Dene" düğmesi gelir.
    await yaz(o, "yayin_plani", plan.filter((p) => p.ts > simdi));
    for (const p of vakti) isler.push(() => a.runCommand(`/yayinla ${p.videoId}`, env, o.chatId, null));
    if (vakti.length === plan.length) isler.push(() => takvimBosaldi(o));
  }
  isler.push(() => kalanHaberler(o));
  // Pod "bitti" demeden kapanmışsa (çökme, RunPod kesintisi) iş 40 dakika "üretiliyor" görünür ve kilitli kalırdı.
  // İki tur üst üste aranır: yeni biten işin kaydı KV'de bir dakika daha görünebilir.
  if (acikPod === 0 && uretim?.id) {
    if (d.yarida === uretim.id) {
      delete d.yarida;
      isler.push(async () => {
        await env.CHAT_MEMORY.delete("uretim_durum");
        if (!(await a.kuyrukOku(env)).some((k) => String(k.id) === String(uretim.id))) return;
        await ciz(o, ["⚠️ <b>ÜRETİM YARIDA KALDI</b>", e(kisa(uretim.baslik, 100)), `<i>${e(uretim.asama)}</i>`, "", "Pod kapanmış. İş kuyrukta duruyor, yeniden başlatabilirsin."], [[dugme("▶️ Podu Aç ve Üret", "/uret_baslat", "success")], [dugme("📋 Kuyruk", "+/kuyruk"), dugme("⚡ Panel", "+/panel")]]);
        await ekibeSoyle(o, `❌ Üretim yarıda kaldı, pod kapanmış • son aşama %${yuzde(uretim.asama)}`);
      });
    } else d.yarida = uretim.id;
  } else if (acikPod !== null) delete d.yarida;
  if (bakiye !== null && ay.uyari) {
    if (bakiye < ay.uyari && !d.uyarildi) {
      d.uyarildi = true;
      isler.push(() => ciz({ ...o, acil: true }, ["🔔 <b>BAKİYE AZALDI</b>", `Kalan: <b>${para(bakiye)}</b> (sınırın ${para(ay.uyari)})`], [[baglanti("💳 Bakiye Yükle", "https://www.runpod.io/console/user/billing")], [dugme("💰 Finans", "+/bakiye"), dugme("🔔 Sınırı Değiştir", "+/uyari")]]));
    } else if (bakiye >= ay.uyari && d.uyarildi) d.uyarildi = false;
  }
  if (ay.rapor === saat && d.rapor !== bugun) {
    d.rapor = bugun;
    isler.push(() => raporGonder(o));
  }
  if (ay.hatirlat === saat && d.hatirlat !== bugun) {
    d.hatirlat = bugun;
    isler.push(async () => {
      const n = (await a.kuyrukOku(env)).length;
      await ciz(o, ["⏰ <b>ÜRETİM VAKTİ</b>", n ? `Kuyrukta ${n} iş hazır.` : "Kuyruk boş, yeni bir video seçelim mi?"], [n ? [dugme("▶️ Podu Aç ve Üret", "/uret_baslat", "success")] : [dugme("🪄 Yeni Video", "+/kat_video", "primary")], [dugme("🏭 Oto-Fabrika", "+/otofabrika"), dugme("⚡ Panel", "+/panel")]]);
    });
  }
  if (d.kanal !== bugun) {
    isler.push(async () => {
      const token = await a.ytAccessToken(env);
      const k = token && (await kanalOku(o, token));
      if (!k) return;
      const g = (await oku(o, "kanal_gunluk", [])).filter((x) => x.gun !== bugun);
      await yaz(o, "kanal_gunluk", [...g, { gun: bugun, abone: k.abone, izlenme: k.izlenme, video: k.video }].slice(-92));
      d.kanal = bugun;
    });
  }
  isler.push(() => hedefZamanlayici(o));
  isler.push(() => gunZamanlayici(o));
  isler.push(() => planZamanlayici(o));
  isler.push(() => ilhamZamanlayici(o));
  isler.push(() => karneZamanlayici(o));
  isler.push(() => podSaati(o, acikPod, ucret));
  isler.push(() => kartHaberi(o));
  isler.push(() => otopilotZamanlayici(o, bakiye, acikPod));
  isler.push(() => yedekZamanlayici(o));
  isler.push(() => yorumZamanlayici(o));
  isler.push(() => ceviriZamanlayici(o));
  isler.push(() => listeZamanlayici(o));
  isler.push(() => yayinKontrolZamanlayici(o));
  if (d.komut !== SURUM) {
    isler.push(async () => {
      // Komut listesini yalnız kurucu görür; key'i olmayan botu açınca tek komut durur.
      await a.tgCall(env.TELEGRAM_BOT_TOKEN, "setMyCommands", { commands: [{ command: "start", description: "🔑 Key'ini gir" }] });
      const r = await a.tgCall(env.TELEGRAM_BOT_TOKEN, "setMyCommands", { commands: KOMUTLAR.map(([command, description]) => ({ command, description })), scope: { type: "chat", chat_id: env.TELEGRAM_USER_ID } });
      if (r?.ok) d.komut = SURUM;
    });
  }
  for (const is of isler) await is().catch(() => {}); // biri takılırsa diğerleri yine çalışsın
  if (JSON.stringify(d) !== JSON.stringify(eski)) await yaz(o, "panel_durum", d);
}
