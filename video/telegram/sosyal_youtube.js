/**
 * Ek YouTube kanalları: video, ana kanaldaki gibi doğrudan YouTube'a yüklenir (poda gerek yoktur, kopya paylas.js'te).
 *
 * Yükleme sürdürülebilir oturumla yapılır ve oturumun adresi hemen kaydedilir: bot arada kesilirse YouTube'a kaç bayt aldığı sorulur, kalan
 * yollanır. Yanıtı kaybolan yükleme de böyle bulunur, kanala aynı video iki kez çıkmaz (developers.google.com/youtube/v3, 28 Aralık 2026).
 */
import { YuklemeHatasi } from "./buffer.js";
import { izlemeAdresi } from "./panel.js";
import { kapakResmi, videoAkisi } from "./paylas.js";
import { izinBitti } from "./sosyal_platform.js";

const API = "https://www.googleapis.com/youtube/v3/";
const YUKLEME = "https://www.googleapis.com/upload/youtube/v3/";
const ANLAMLAR = {
  uploadLimitExceeded: "kanal bugünlük yükleme sınırına ulaştı",
  quotaExceeded: "YouTube'un günlük istek hakkı doldu, gece yenilenir",
  youtubeSignupRequired: "bu Google hesabında YouTube kanalı yok",
};

/** Kanalın saklanan izniyle geçerli jeton. İzin kapanmışsa kanal yeniden bağlanmadan düzelmez. */
export async function kanalJetonu(env, izin) {
  const r = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    signal: AbortSignal.timeout(9000),
    headers: { "Content-Type": "application/x-www-form-urlencoded" },
    body: new URLSearchParams({ client_id: env.YOUTUBE_CLIENT_ID, client_secret: env.YOUTUBE_CLIENT_SECRET, refresh_token: izin, grant_type: "refresh_token" }),
  });
  const d = await r.json().catch(() => ({}));
  if (d.access_token) return d.access_token;
  const bitti = izinBitti(d.error);
  throw new YuklemeHatasi(bitti ? "kanalın YouTube izni kapanmış, yeniden bağlanmalı" : "Google oturumu yanıt vermedi", { anahtar: bitti });
}

async function hatasi(r) {
  const h = (await r.json().catch(() => ({}))).error || {};
  const kod = h.errors?.[0]?.reason || "";
  const bekle = /quota|LimitExceeded/i.test(kod) ? 6 * 3600 : 0;
  return new YuklemeHatasi(ANLAMLAR[kod] || h.message || `YouTube yanıt vermedi (HTTP ${r.status})`, { kalici: r.status >= 400 && r.status < 500 && r.status !== 429 && !bekle, anahtar: r.status === 401, bekle });
}

async function oturumAc(token, meta, govde) {
  const r = await fetch(`${YUKLEME}videos?uploadType=resumable&part=snippet,status&notifySubscribers=true`, {
    method: "POST",
    signal: AbortSignal.timeout(15000),
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json; charset=UTF-8", "X-Upload-Content-Length": String(meta.boyut), "X-Upload-Content-Type": "video/mp4" },
    body: JSON.stringify(govde),
  });
  const adres = r.headers.get("location");
  if (!r.ok || !adres) throw await hatasi(r);
  return adres;
}

/** Yarım kalan oturum: { video } bitmiş, { bas } buradan sürer, null oturum ölmüş. */
async function oturumuSor(token, adres, boyut) {
  const r = await fetch(adres, { method: "PUT", signal: AbortSignal.timeout(15000), headers: { Authorization: `Bearer ${token}`, "Content-Range": `bytes */${boyut}` }, body: "" });
  if (r.ok) return { video: (await r.json()).id };
  if (r.status === 308) return { bas: Number((r.headers.get("range") || "").match(/-(\d+)$/)?.[1] ?? -1) + 1 };
  if (r.status === 404 || r.status === 410) return null;
  throw await hatasi(r);
}

/** Videoyu yükler, YouTube kimliğini döner. `oturum`: yarım kalan yüklemenin adresi; `kaydet(adres)` yenisini hemen saklar. */
export async function kanalaYukle(env, token, id, meta, govde, oturum, kaydet) {
  let durum = oturum ? await oturumuSor(token, oturum, meta.boyut) : null;
  if (durum?.video) return durum.video;
  if (!durum) {
    oturum = await oturumAc(token, meta, govde);
    await kaydet(oturum);
    durum = { bas: 0 };
  }
  const son = meta.boyut - 1;
  const r = await fetch(oturum, {
    method: "PUT",
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "video/mp4", ...(durum.bas ? { "Content-Range": `bytes ${durum.bas}-${son}/${meta.boyut}` } : {}) },
    body: videoAkisi(env, id, meta, durum.bas, son),
    duplex: "half", // Node ister, Cloudflare yok sayar
  });
  if (r.status === 308) throw new YuklemeHatasi("yükleme yarıda kaldı");
  if (!r.ok) throw await hatasi(r);
  return (await r.json()).id;
}

/** Yayına çıkan videonun kapağı ve ilk yorumu. İkisi de videonun önüne geçmez: takılamazsa video yayında kalır, eksik alanında adı yazar. */
export async function kanaldaBitir(env, token, video, id, meta) {
  const eksik = [];
  const jpg = await kapakResmi(env, id);
  const kapak = jpg && (await fetch(`${YUKLEME}thumbnails/set?videoId=${video}`, { method: "POST", signal: AbortSignal.timeout(20000), headers: { Authorization: `Bearer ${token}`, "Content-Type": "image/jpeg" }, body: jpg }).catch(() => null));
  if (jpg && !kapak?.ok) eksik.push("kapak");
  if (meta.ilk_yorum) {
    const yorum = await fetch(`${API}commentThreads?part=snippet`, {
      method: "POST",
      signal: AbortSignal.timeout(9000),
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ snippet: { videoId: video, topLevelComment: { snippet: { textOriginal: meta.ilk_yorum } } } }),
    }).catch(() => null);
    if (!yorum?.ok) eksik.push("ilk yorum");
  }
  return { link: izlemeAdresi(video, meta.dikey && meta.sure <= 180 ? "short" : "video"), eksik: eksik.join(" ve ") };
}

/** Videonun kanaldaki durumu: null silinmiş, yoksa { gizlilik, islendi, red }. */
export async function kanaldaSor(token, video) {
  const r = await fetch(`${API}videos?part=status,processingDetails&id=${video}`, { signal: AbortSignal.timeout(9000), headers: { Authorization: `Bearer ${token}` } });
  if (!r.ok) throw await hatasi(r);
  const v = (await r.json()).items?.[0];
  return v ? { gizlilik: v.status?.privacyStatus, islendi: v.processingDetails?.processingStatus !== "processing", red: v.status?.rejectionReason || v.status?.failureReason || "" } : null;
}

/** Kanaldaki videoların ölçümleri: { video: { views, reactions, comments } } (buffer.js gonderiOlcumleri ile aynı adlar). YouTube bir istekte 50 video verir. */
export async function kanalOlcumleri(token, videolar) {
  const ellilik = Array.from({ length: Math.ceil(videolar.length / 50) }, (_, n) => videolar.slice(n * 50, (n + 1) * 50));
  const gelen = await Promise.all(
    ellilik.map(async (elli) => {
      const r = await fetch(`${API}videos?part=statistics&id=${elli.join(",")}`, { signal: AbortSignal.timeout(9000), headers: { Authorization: `Bearer ${token}` } });
      if (!r.ok) throw await hatasi(r);
      return (await r.json()).items || [];
    })
  );
  return Object.fromEntries(gelen.flat().map((v) => [v.id, { views: Number(v.statistics?.viewCount || 0), reactions: Number(v.statistics?.likeCount || 0), comments: Number(v.statistics?.commentCount || 0) }]));
}
