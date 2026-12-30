/**
 * Kalite Kapısı (Yayın Modu ekranındaki düğme): üretimden kusurlu çıkan video kendiliğinden herkese açılmaz.
 *
 * Kusuru podun kendi ölçümü söyler (video/otonom_kalite.py); incelemedeki görsel modelin sözü kapıyı kapatmaz. Kapı açıkken böyle video gizli
 * yüklenir, takvime girmez, öteki hesaplara gitmez: kusuru, kusurlu sahnelerin kareleri ve düğmeleriyle Mert'e gelir. Kusursuz video modu neyse
 * öyle yayınlanır. Mert'in otomatik yayın ayarını kod değiştirmez: kapı kapalı gelir, kusurlu ilk video yayınlanınca bir kez önerilir.
 *
 * Kayıtlar: kalite_kapisi "ac" ya da "kapat"; kapi_onerildi. Duran videonun geçmiş kaydında kapi: true ve kusur: [{ kod, sahne, an }] durur.
 */
import { dugme, kisa } from "./panel.js";
import { DENETCI, KUSURLAR } from "./inceleme.js";
import { baytlar } from "./kv.js";
import { gunluSaat } from "./takvim.js";

const KAYIT = "kalite_kapisi", ONERILDI = "kapi_onerildi";
const EN_COK_SATIR = 6;

/** Podun kodları (otonom_kalite.py): kare_ ile başlayan kare denetçisinin adıdır, gerisi burada ya da KUSURLAR'da yazar. */
const ADLAR = {
  yuz: "yüz, kişinin kendi portresine döndürülemedi",
  ana: "sahneler ortak kahraman görseli olmadan çizildi, kahraman değişmiş olabilir",
  gercek: "gerçek fotoğraf modeli tam çalışmadı, insanlar yapay durabilir",
  muzik: "müzik konamadı",
  altyazi: "altyazı yazılamadı",
  okuma: "anlatımda duyulan bir kusur kaldı",
  baska_ses: "sözleri seçtiğin ses yerine hazır anlatıcı okudu",
  dudak: "konuşanın dudağı söze uymuyor",
  bolum: "filmde bir bölüm eksik",
};
const adi = (kod) => ADLAR[kod] || KUSURLAR[kod.startsWith("kare_") ? DENETCI[kod.slice(5)] : kod]?.ad || "kare, tarifine uymuyor";
const gecerli = (kusur) => (Array.isArray(kusur) ? kusur : []).filter((k) => typeof k?.kod === "string").map((k) => ({ ...k, sahne: Array.isArray(k.sahne) ? k.sahne.map(Number).filter(Boolean) : [] }));

export const kapiAcik = async ({ env, a }) => (await a.kvGet(env, KAYIT)) === "ac";
export const kapiYaz = (o, deger) => o.env.CHAT_MEMORY.put(KAYIT, deger);
export const kapiTusu = (acik) => dugme(`🛡 Kalite Kapısı: ${acik ? "açık" : "kapalı"}`, `/yayin_mod kapi ${acik ? "kapat" : "ac"}`);

/** "3. sahne: el, kol ya da bacak bozuk" satırları; aynı ada çıkan kusurlar birleşir. */
export function kusurSozleri(kusur) {
  const adlar = new Map();
  for (const k of gecerli(kusur)) adlar.set(adi(k.kod), new Set([...(adlar.get(adi(k.kod)) || []), ...k.sahne]));
  const satirlar = [...adlar].map(([ad, s]) => (s.size ? `${[...s].sort((x, y) => x - y).join(", ")}. sahne: ${ad}` : ad[0].toLocaleUpperCase("tr") + ad.slice(1)));
  return satirlar.length > EN_COK_SATIR ? [...satirlar.slice(0, EN_COK_SATIR), `… ve ${satirlar.length - EN_COK_SATIR} kusur daha`] : satirlar;
}

/** Biten video kapıda durur mu? kapi: pod gizli yüklerken kapıyı açık okudu; o arada kapatılsa da video sorulmadan yayılmaz. */
export async function kapidaDurur(o, body) {
  return gecerli(body.kusur).length > 0 && (body.kapi === true || (await kapiAcik(o)));
}

/** Kapıda duran videonun bildirimi. ilk: izleme düğmesinin satırı, is: üretilen iş. */
export function kapiBildirimi(body, is, ilk) {
  const { videoId, baslik = "" } = body.yayin, kusur = gecerli(body.kusur), an = kusur.find((k) => Number.isFinite(k.an))?.an, ts = Number(is?.yayin_ani) || 0;
  const saatli = ts > Date.now() + 5 * 60000;
  const kalan = String(body.message || "").split("\n").slice(2); // ilk iki satır "onayını bekliyor" der
  return {
    text: [
      `🛡 KUSURLU ÇIKTI, SENİ BEKLİYOR: ${baslik}`,
      `YouTube'a gizli yüklendi, sen açmadıkça kimse görmez.${saatli ? ` ${gunluSaat(ts)} çıksın demiştin, o saate de konmadı.` : ""}`,
      "",
      ...kusurSozleri(kusur).map((x) => `⚠️ ${x}`),
      "",
      ...kalan,
    ].join("\n").slice(0, 4000),
    tuslar: [
      an === undefined ? ilk : [...ilk, { text: "👀 Bu Kareyi Gör", url: `https://youtu.be/${videoId}?t=${Math.max(0, Math.round(an))}` }],
      [dugme("🚀 Yine de Yayınla", `/yayinla ${videoId}`), is ? dugme("🔁 Yeniden Üret", `+/tekrar ${body.id}`) : null].filter(Boolean),
      [saatli ? dugme(`🗓 ${gunluSaat(ts)} Yayınla`, `/zamanla ${videoId} ${ts / 1000}`) : dugme("⏰ Zamanla", `+/zamanla ${videoId}`), dugme("✏️ Düzenle", `+/yt ${videoId}`)],
    ],
  };
}

/** Kapı kapalıyken kusurlu ilk video kendiliğinden açılınca bir kez önerilir. Döner: { text, tus } ya da null. */
export async function kapiOnerisi(o, kusur) {
  if (!gecerli(kusur).length || (await o.a.kvGet(o.env, KAYIT)) || (await o.a.kvGet(o.env, ONERILDI))) return null; // kapıyı kendisi kapattıysa da sorulmaz
  await o.env.CHAT_MEMORY.put(ONERILDI, "1");
  return {
    text: `🛡 Bu videoda kesin bir kusur var:\n${kusurSozleri(kusur).map((x) => `⚠️ ${x}`).join("\n")}\nİstersen Kalite Kapısı'nı aç: kusurlu çıkan video kendiliğinden yayınlanmaz, önce sana gelir. Bunu bir daha sormam.`,
    tus: dugme("🛡 Kalite Kapısı'nı Aç", "+/yayin_mod kapi ac"),
  };
}

/** Kusurlu sahnelerin başı, ortası ve sonu. Asıl bildirim çoktan gitti: resim gidemezse video yine kapıda durur. */
export async function kusurKareleri(o, v) {
  const resimler = (v?.resimler || []).splice(0).slice(0, 2), sahneler = (Array.isArray(v?.sahneler) ? v.sahneler : []).map(Number).filter(Boolean);
  for (const [i, jpg] of resimler.entries()) {
    const form = new FormData(), bunlar = sahneler.slice(2 * i, 2 * i + 2);
    form.append("chat_id", String(o.chatId));
    form.append("caption", `🛡 ${kisa(v.baslik, 90)}\n${bunlar.length > 1 ? `Üstte ${bunlar[0]}., altta ${bunlar[1]}. sahne` : `${bunlar[0]}. sahne`}: başı, ortası, sonu.`);
    form.append("disable_notification", "true");
    form.append("photo", new Blob([baytlar(jpg)], { type: "image/jpeg" }), "kusur.jpg");
    await fetch(`https://api.telegram.org/bot${o.env.TELEGRAM_BOT_TOKEN}/sendPhoto`, { method: "POST", body: form, signal: AbortSignal.timeout(15000) }).catch(() => {});
  }
}

/**
 * Öteki hesaplar bu videoyu bekler mi (sosyal_yayin.js)? YouTube'da Mert'in kararını bekleyen video hiçbir yere gitmez, yayınlanınca hepsi yola
 * çıkar. Bitiş haberi daha ulaşmadıysa podun işaretine bakılır; kapı açıkken işaretsiz kopya (İngilizce sürüm) da haberi bekler.
 */
export async function kapidaMi(o, meta) {
  const k = meta.youtube && (await o.a.kvGet(o.env, "uretim_gecmis", [], "json")).find((x) => x.videoId === meta.youtube);
  if (k) return k.durum !== "yayinda" && Boolean(k.kapi || meta.kapi);
  return meta.kapi === true || (Boolean(meta.youtube) && (await kapiAcik(o)));
}
