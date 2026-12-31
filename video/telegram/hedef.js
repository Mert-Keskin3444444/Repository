/**
 * Para kazanma yolu (/kazanc): kanal YouTube İş Ortağı Programı'nın iki basamağına ne kadar yakın, hangi yol daha kısa, günde kaç izlenme gerek.
 *
 * Sınırlar support.google.com/youtube/answer/72851, 13429240 ve 12843009 (28 Aralık 2026). 1 Şubat 2027'den sonra başvuranlardan reklam geliri
 * için iki katı istenir, birinci basamak değişmez. Shorts izlenmesi 90 günlük, izlenme süresi 365 günlük kayan penceredir; Shorts'un süresi
 * saate sayılmaz. Ölçüm günde bir YouTube Analytics'ten gelir; o izin yoksa kanalın günlük toplamından yaklaşık hesaplanır.
 * Kayıt "hedef": { ts, abone, video, kanal, shorts, saat, rapor: son raporun anı ya da yaklasik, basamak: haberi verilmiş en yüksek basamak }.
 */
import { raporEksigi } from "./koc.js";
import { ANA, baglanti, ciz, cubuk, dugme, gun, kanalOku, say, sonVideolar } from "./panel.js";

const GUN = 86400000;
const TAZE_MS = 6 * 3600000;
export const DEGISIM = Date.parse("2027-02-01T00:00:00Z");
/** Reklam geliri için istenen Shorts izlenmesi ve saat 1 Şubat 2027'de iki katına çıkar. */
export const basamaklar = (simdi = Date.now()) => [
  { ne: "üyelik, Süper Teşekkür, alışveriş", abone: 500, video: 3, shorts: 3e6, saat: 3000 },
  { ne: "reklam geliri", abone: 1000, video: 0, shorts: simdi < DEGISIM ? 1e7 : 2e7, saat: simdi < DEGISIM ? 4000 : 8000 },
];

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
/** Kanalın günlük ölçümleri. Alanı eksik eski bir gün atlanır: farkı alınınca ekrana NaN yazdırıyordu. */
const gunlukOku = async (o) => (await oku(o, "kanal_gunluk", [])).filter((x) => /^\d{4}-\d\d-\d\d$/.test(x?.gun) && Number.isFinite(x.abone) && Number.isFinite(x.izlenme));
const yuzde = (n, hedef) => Math.min(100, Math.floor((100 * n) / hedef));

/** Analytics'ten 90 günün Shorts izlenmesi ve bir yılın Shorts dışı saati; izin yoksa null. */
async function rapor(token, simdi) {
  const sor = async (gunSayisi, metrics) => {
    const q = new URLSearchParams({ ids: "channel==MINE", startDate: gun(simdi - gunSayisi * GUN), endDate: gun(simdi), metrics, dimensions: "creatorContentType" });
    const r = await fetch(`https://youtubeanalytics.googleapis.com/v2/reports?${q}`, { headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(10000) });
    return r.ok ? (await r.json()).rows || [] : null;
  };
  const topla = (satirlar, uyan) => satirlar.filter(([tur]) => uyan(/short/i.test(tur))).reduce((t, [, n]) => t + (Number(n) || 0), 0);
  try {
    // Program "kaydırıp geçmeyen" izlenmeyi sayar; rapor onu vermezse bütün izlenmeler sayılır.
    const [izlenme, dakika] = await Promise.all([sor(90, "engagedViews").then((x) => x || sor(90, "views")), sor(365, "estimatedMinutesWatched")]);
    return izlenme && dakika && { shorts: topla(izlenme, (kisa) => kisa), saat: Math.round(topla(dakika, (kisa) => !kisa) / 60) };
  } catch {
    return null;
  }
}

/** Kanalı ölçüp kaydeder; YouTube okunamazsa null. */
async function olc(o, simdi = Date.now()) {
  const token = await o.a.ytAccessToken(o.env);
  const k = token && (await kanalOku(o, token));
  if (!k) return null;
  const [eski, r, son, gunluk] = await Promise.all([oku(o, "hedef"), rapor(token, simdi), sonVideolar(token, k.liste, 10), gunlukOku(o)]);
  const ilk = gunluk.find((x) => x.gun >= gun(simdi - 90 * GUN));
  const kayit = {
    ts: simdi, abone: k.abone, kanal: k.id, basamak: eski?.basamak || 0,
    video: son.filter((v) => v.status?.privacyStatus === "public" && Date.parse(v.snippet?.publishedAt) > simdi - 90 * GUN).length,
    // Rapor bir gün gelmezse son hâli durur; üç gündür gelmiyorsa izin yok demektir.
    ...(r ? { ...r, rapor: simdi } : simdi - (eski?.rapor || 0) < 3 * GUN ? { shorts: eski.shorts, saat: eski.saat, rapor: eski.rapor } : { shorts: ilk ? Math.max(0, k.izlenme - ilk.izlenme) : 0, saat: 0, yaklasik: true }),
  };
  await o.env.CHAT_MEMORY.put("hedef", JSON.stringify(kayit));
  return kayit;
}

const izlenmeTamam = (h, b) => h.shorts >= b.shorts || h.saat >= b.saat;
const gecti = (h, b) => h.abone >= b.abone && h.video >= b.video && izlenmeTamam(h, b);
/** Geçilen en yüksek basamak: 0, 1 ya da 2. */
export const gecilen = (h, simdi = Date.now()) => basamaklar(simdi).filter((b) => gecti(h, b)).length;
/** Basamağın yüzdesi: abone ile izlenmenin geride olanı. İzlenmede kısa olan yol sayılır. */
const yolu = (h, b) => Math.min(yuzde(h.abone, b.abone), Math.max(yuzde(h.shorts, b.shorts), yuzde(h.saat, b.saat)));

/** Haftalık karnenin satırı; ölçüm yoksa null. */
export async function kazancSatiri(o) {
  const h = await oku(o, "hedef");
  if (!h) return null;
  const n = gecilen(h);
  return n === 2 ? "💵 Para kazanma şartlarının ikisi de tamam." : `💵 Para kazanmanın ${n + 1}. basamağı: <b>%${yolu(h, basamaklar()[n])}</b>`;
}

/** Son 30 günün hızıyla kaç günde dolar; hız bilinmiyorsa boş. */
function kalanGun(h, hedef, gunluk, simdi) {
  const eski = gunluk.find((x) => x.gun >= gun(simdi - 30 * GUN)), gecen = eski ? Math.round((Date.parse(gun(simdi)) - Date.parse(eski.gun)) / GUN) : 0;
  if (gecen < 7) return "";
  const hiz = (h.abone - eski.abone) / gecen;
  if (hiz <= 0) return "son ayda artmadı";
  const n = Math.ceil((hedef - h.abone) / hiz);
  return n > 730 ? "bu hızla iki yıldan uzun" : n > 60 ? `bu hızla yaklaşık ${Math.round(n / 30)} ay` : `bu hızla yaklaşık ${n} gün`;
}

const satir = (ikon, n, hedef, ne, ek = "", birim = "") => (n >= hedef ? `✅ ${say(n)} ${ne}` : `${ikon} <b>${say(n)}</b> / ${say(hedef)} ${ne}\n${cubuk(n / hedef)} %${yuzde(n, hedef)}${birim ? ` • Kalan: ${say(hedef - n)} ${birim}` : ""}${ek ? ` • ${ek}` : ""}`);

async function ekran(o, h) {
  const tuslar = [[dugme("🏅 Karne", "/karne"), dugme("📊 İstatistik", "/istatistik")], [dugme("🔄 Yenile", "/kazanc yenile"), ANA]];
  if (!h) return ciz(o, ["💵 <b>PARA KAZANMA YOLU</b>", "YouTube verisi şu an alınamadı. Birazdan yenile."], tuslar);
  const simdi = Date.now(), gunluk = await gunlukOku(o), n = gecilen(h, simdi), liste = basamaklar(simdi), b = liste[Math.min(n, 1)];
  const s = ["💵 <b>PARA KAZANMA YOLU</b>", ""];
  if (n) s.push(`✅ <b>1. basamak tamam:</b> ${liste[0].ne}`, "");
  if (n === 2) s.push(`✅ <b>2. basamak tamam:</b> ${b.ne}`, "", "Başvurmadıysan aşağıdaki düğmeden YouTube Studio'nun Kazanç sayfasını aç.");
  else {
    s.push(`<b>${n + 1}. basamak: ${b.ne}</b>`, satir("👥", h.abone, b.abone, "abone", kalanGun(h, b.abone, gunluk, simdi)));
    if (b.video) s.push(h.video >= b.video ? "✅ Son 90 günde 3 video" : `🎬 Son 90 günde <b>${h.video}</b> / ${b.video} video`);
    if (izlenmeTamam(h, b)) s.push(h.shorts >= b.shorts ? `✅ ${say(h.shorts)} Shorts izlenmesi` : `✅ ${say(h.saat)} saat izlenme`);
    else {
      s.push("", "Ve şu ikisinden biri:", satir("📱", h.shorts, b.shorts, `${h.yaklasik ? "izlenme" : "Shorts izlenmesi"}, 90 günde`, "", "izlenme"), satir("⏱", h.saat, b.saat, "saat uzun video izlenmesi, bir yılda", "", "saat"));
      const hafta = gunluk.find((x) => x.gun === gun(simdi - 7 * GUN)), bugun = gunluk.find((x) => x.gun === gun(simdi));
      const gunde = hafta && bugun ? Math.max(0, Math.round((bugun.izlenme - hafta.izlenme) / 7)) : Math.round(h.shorts / 90);
      if (yuzde(h.shorts, b.shorts) >= yuzde(h.saat, b.saat)) s.push("", `💡 Kısa yolun Shorts: günde <b>${say(Math.ceil(b.shorts / 90))}</b> izlenme gerekiyor, ${hafta && bugun ? "son 7 günde" : "son 90 günde"} günde ${say(gunde)} aldın.`);
      else s.push("", `💡 Kısa yolun uzun video: ${say(b.saat - h.saat)} saat daha izlenmen gerekiyor.`);
    }
    if (!n) s.push("", `<b>2. basamak: ${liste[1].ne}</b>`, `${say(liste[1].abone)} abone ve ${say(liste[1].shorts)} Shorts izlenmesi ya da ${say(liste[1].saat)} saat.`);
    if (simdi < DEGISIM) s.push("", "⚠️ YouTube 1 Şubat 2027'den sonra başvuranlardan reklam geliri için iki katını isteyecek: 20 milyon Shorts izlenmesi ya da 8.000 saat.");
  }
  // Neyin eksik olduğunu video koçu bilir.
  const eksik = h.yaklasik ? raporEksigi(o.env, await oku(o, "koc")) : null;
  s.push("", h.yaklasik ? `<i>YouTube raporu okunamadığı için izlenme kanalın toplamından yaklaşık hesaplandı, izlenme saati okunamadı.${eksik ? ` Nedeni: ${eksik.neden}.` : ""}</i>` : "<i>Kesin sayı YouTube Studio'nun Kazanç sayfasındadır, burası birkaç gün farklı olabilir.</i>");
  await ciz(o, s, [
    [baglanti("🌐 YouTube Studio'da Kazanç", `https://studio.youtube.com/channel/${h.kanal}/monetization`)],
    eksik ? [eksik.tus] : null,
    ...tuslar,
  ]);
}

/** Kazanç komutuysa çalıştırıp true döner. */
export async function hedefKomutu(cmd, parts, o) {
  if (cmd !== "/kazanc") return false;
  const h = await oku(o, "hedef");
  await ekran(o, h && parts[1] !== "yenile" && Date.now() - h.ts < TAZE_MS ? h : (await olc(o)) || h);
  return true;
}

/** Günde bir ölçtürür. İşi yazar yapar: zamanlayıcının 10 ms'lik işlemci hakkı doluya yakın. */
export async function hedefZamanlayici(o) {
  const eski = await oku(o, "hedef");
  if (eski && gun(eski.ts) === gun(Date.now())) return;
  if (!(await o.a.yazaraVer(o.env, "kazanc", { kazanc: true }))) await gunlukOlcum(o);
}

/** Ölçer; yeni bir basamak geçilince Mert'e bir kez yazar. */
export async function gunlukOlcum(o) {
  const h = await olc(o);
  const n = h ? gecilen(h) : 0;
  if (!h || n <= h.basamak) return;
  // Önce kayıt: mesaj yarıda kalırsa her 15 dakikada yinelenmesin.
  await o.env.CHAT_MEMORY.put("hedef", JSON.stringify({ ...h, basamak: n }));
  await ciz(
    o,
    [
      n === 2 ? "🎉 <b>REKLAM GELİRİ İÇİN BAŞVURABİLİRSİN</b>" : "🎉 <b>PARA KAZANMANIN İLK BASAMAĞINI GEÇTİN</b>",
      `👥 ${say(h.abone)} abone • 📱 90 günde ${say(h.shorts)} Shorts izlenmesi • ⏱ bir yılda ${say(h.saat)} saat`,
      "",
      `Artık şunlara başvurabilirsin: ${basamaklar()[n - 1].ne}. Başvurmadıysan YouTube Studio'nun Kazanç sayfasını aç.`,
    ],
    [[baglanti("🌐 Başvur", `https://studio.youtube.com/channel/${h.kanal}/monetization`)], [dugme("💵 Para Kazanma Yolu", "+/kazanc"), dugme("⚡ Panel", "+/panel")]]
  );
}
