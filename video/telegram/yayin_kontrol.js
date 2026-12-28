/**
 * Yayın kontrolü: açılan video, açıldıktan bir saat ve bir gün sonra YouTube'dan sorulur. Reddedildiyse, bazı ülkelerde kapatıldıysa, yaş sınırı
 * konduysa ya da işlenemediyse Mert bunu izlenme gelmeyince değil o gün öğrenir. Sorun yoksa susar; bir video için en çok bir kez yazar.
 *
 * Kayıt: yayin_kontrol { videoId: sıradaki bakışın anı, 0 bitti }.
 */
import { baglanti, ciz, dugme, e, gecmisOku, kisa } from "./panel.js";

const SAAT = 3600000;
const GUN = 24 * SAAT;
const EN_ESKI = 7 * GUN; // özellik gelmeden çok önce açılmış videolar için haber yağmasın
const SON = 30;
const EN_COK = 5;
const RET = {
  copyright: "telif hakkı", claim: "telif hakkı talebi", trademark: "marka hakkı", inappropriate: "uygunsuz içerik", termsOfUse: "kullanım koşulları", duplicate: "aynı video daha önce yüklenmiş",
  length: "süresi çok uzun", legal: "yasal şikâyet", uploaderAccountSuspended: "kanal askıya alınmış", uploaderAccountClosed: "kanal kapatılmış",
};

const ulkeAdi = (k) => { try { return new Intl.DisplayNames(["tr"], { type: "region" }).of(k); } catch { return k; } };
/** Türkiye başta, en çok üç ad. */
const ulkeYaz = (l) => [...l].sort((a, b) => (b === "TR") - (a === "TR")).slice(0, 3).map(ulkeAdi).join(", ") + (l.length > 3 ? "..." : "");

/** Videonun izlenmesini engelleyen durumlar; sağlamsa boş liste. sonBakis: bir gün geçti, hâlâ süren işlem artık kusurdur. */
export function yayinKusurlari({ status: s = {}, contentDetails: c = {}, processingDetails: p = {} }, sonBakis) {
  if (s.uploadStatus === "rejected") return [`YouTube videoyu reddetti: ${RET[s.rejectionReason] || "neden belirtmedi"}. Kimse izleyemez, Studio'dan itiraz edebilirsin.`];
  if (s.uploadStatus === "failed" || ["failed", "terminated"].includes(p.processingStatus)) return ["YouTube videoyu işleyemedi, açılmıyor. Kanaldan silip yeniden üretmek gerekir."];
  const { blocked, allowed } = c.regionRestriction || {};
  return [
    ["private", "unlisted"].includes(s.privacyStatus) && `Kanalda herkese açık değil, ${s.privacyStatus === "private" ? "gizli" : "liste dışı"} duruyor. Sen kapatmadıysan YouTube kapatmıştır.`,
    blocked?.length && `${blocked.length} ülkede kapalı: ${ulkeYaz(blocked)}. Çoğunlukla müzikteki telif talebinden olur.`,
    allowed && (allowed.length ? `Yalnız ${allowed.length} ülkede açık: ${ulkeYaz(allowed)}.` : "Bütün ülkelerde kapalı.") + (allowed.includes("TR") ? "" : " Türkiye'de izlenemiyor."),
    c.contentRating?.ytRating === "ytAgeRestricted" && "18 yaş sınırı konmuş: oturum açmayan izleyemez, YouTube da önermez.",
    s.madeForKids && !s.selfDeclaredMadeForKids && "YouTube \"çocuklara özel\" saymış: yorumlar ve bildirimler kapanır, reklam geliri düşer.",
    sonBakis && p.processingStatus === "processing" && "Bir gündür işleniyor, izleyicide açılmıyor olabilir.",
  ].filter(Boolean);
}

/** 15 dakikalık zamanlayıcı çağırır; vakti gelen video yoksa hiçbir yere bağlanmaz. */
export async function yayinKontrolZamanlayici(o) {
  const { env, a } = o, simdi = Date.now();
  const [gecmis, eski] = await Promise.all([gecmisOku(o), a.kvGet(env, "yayin_kontrol", {}, "json")]);
  const yayinda = gecmis.slice(0, SON).filter((k) => k.videoId && k.durum === "yayinda");
  const vakti = yayinda.filter((k) => { const t = eski[k.videoId] ?? k.ts + SAAT; return t && t <= simdi; });
  if (!vakti.length) return;
  const token = await a.ytAccessToken(env);
  if (!token) return;
  const r = await fetch(`https://www.googleapis.com/youtube/v3/videos?part=snippet,status,contentDetails,processingDetails&id=${vakti.map((k) => k.videoId).join(",")}`, {
    signal: AbortSignal.timeout(8000),
    headers: { Authorization: `Bearer ${token}` },
  }).then((x) => x.json()).catch(() => null);
  if (!Array.isArray(r?.items)) return;
  const yeni = Object.fromEntries(yayinda.filter((k) => k.videoId in eski).map((k) => [k.videoId, eski[k.videoId]]));
  const sorunlu = [];
  for (const k of vakti) {
    const v = r.items.find((x) => x.id === k.videoId); // yanıtta yoksa silinmiştir
    const acildi = Date.parse(v?.snippet?.publishedAt) || k.ts, yas = simdi - acildi; // takvimle açılan video üretildiği an değil, o an yayına girer
    if (v && yas < SAAT) yeni[k.videoId] = acildi + SAAT;
    else {
      const kusur = v && yas < EN_ESKI ? yayinKusurlari(v, yas >= GUN) : [];
      if (kusur.length) sorunlu.push({ id: k.videoId, ad: v.snippet?.title || k.baslik, kusur });
      yeni[k.videoId] = v && !kusur.length && yas < GUN ? acildi + GUN : 0;
    }
  }
  // Önce kayıt: yazılamazsa aynı uyarı her 15 dakikada bir gelirdi.
  await env.CHAT_MEMORY.put("yayin_kontrol", JSON.stringify(yeni));
  if (!sorunlu.length) return;
  const liste = sorunlu.slice(0, EN_COK);
  await ciz(
    o,
    ["📡 <b>YOUTUBE'DA SORUN VAR</b>", ...liste.flatMap((x) => ["", `🎬 <b>${e(kisa(x.ad, 90))}</b>`, ...x.kusur.map((k) => `• ${e(k)}`)]), sorunlu.length > EN_COK ? `\n…ve ${sorunlu.length - EN_COK} video daha.` : null],
    liste.map((x) => [baglanti("📺 Studio'da Aç", `https://studio.youtube.com/video/${x.id}/edit`), dugme(liste.length > 1 ? `🎬 ${kisa(x.ad, 24)}` : "🎬 Video Kartı", `+/yt ${x.id}`)])
  );
}
