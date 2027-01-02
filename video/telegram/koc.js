/**
 * Video koçu: yayındaki videoların sonuçlarından senariste tek cümlelik ders çıkarır (KV "koc").
 * Hangi konunun tuttuğuna kanalDersi bakar; burada bakılan, sözlerin nasıl yazıldığıdır.
 *
 * Günde bir, kanalDersiYenile'nin çektiği listeyle çalışır, videoları ikinci kez istemez. İzlenme süresi YouTube Analytics'ten gelir;
 * oturumun o izni yoksa ders izlenmeye göre çıkar. Aynı izinle videonun hangi sahnesinde bırakıldığı da ölçülür. Örnek azsa ya da fark belirgin değilse ders boş kalır: rastlantı kural olmasın.
 */
import { raporSayfasi } from "./sosyal_platform.js";

const GUN_MS = 86400000;
const EN_COK_VIDEO = 50; // YouTube'un bir listede verdiği en çok: günde altı videoda son 18'i OTURMA_GUN dolmadığı için ders veremez
const GRUP = 4; // karşılaştırılan iki yanın her birinde en az bu kadar video
const OTURMA_GUN = 3; // yeni videonun izlenmesi henüz oturmamıştır
const EN_AZ_IZLENME = 100;

// "bir" çoğu zaman sayı değildir, aranmaz.
const SAYI = /\d|(?<!\p{L})(?:iki|üç|dört|beş|altı|yedi|sekiz|dokuz|on|yirmi|otuz|kırk|elli|yüz|bin)(?!\p{L})/u;
const ortanca = (l) => [...l].sort((a, b) => a - b)[Math.floor(l.length / 2)];

/**
 * İlk sözün ölçülebilen ve senaristin uygulayabileceği özellikleri. evet, hayir: o yan kazanırsa verilecek ders.
 * Sözün boyu yoktur: onu sesin okuma hızı belirler. Son söz de yoktur: dizi ve etkileşimli bölümün kendi kapanışı var.
 */
const OZELLIKLER = [
  { olc: (s) => /\?/.test(s), evet: "İlk söz soruyla başlasın", hayir: "İlk söz soru olmasın, doğrudan olayı söylesin" },
  { olc: (s) => SAYI.test(s.toLocaleLowerCase("tr")), evet: "İlk sözde belirli bir sayı ya da kalan süre geçsin" },
];

const TERK_VIDEO = 8; // YouTube bu raporu video video verir: her gün en eski ölçülen sekiz video yenilenir
const EN_AZ_TERK = 0.1;
const BASTA_SN = 2.4; // sonu başta gösteren açılışın ortalama boyu
/**
 * En çok bırakılan sahne: { sahne, bas, son (saniye), oran (o sahneye gelenlerden çıkanların payı) } ya da null.
 * satirlar: YouTube'un [videonun geçen bölümü 0,01-1, o an izleyenlerin oranı] noktaları. Sahneler eşit uzunluktadır (otonom_uretim).
 * Son sahne sayılmaz: orada çıkan, videoyu bitirmiştir. pay: videonun başına konan parçanın payı (otonom_basta.py), ilk sahnede sayılır.
 */
export function terkYeri(satirlar, sahne, sn, pay = 0) {
  if (satirlar.length < 50 || sahne < 3 || !(sn > 0)) return null;
  const s = [...satirlar].sort((a, b) => a[0] - b[0]);
  const yer = (i) => i && pay + (i / sahne) * (1 - pay), oran = (i) => s[Math.round(yer(i) * (s.length - 1))][1];
  const kayip = Array.from({ length: sahne - 1 }, (_, i) => (oran(i) > 0 ? 1 - oran(i + 1) / oran(i) : 0));
  const en = Math.max(...kayip), i = kayip.indexOf(en);
  return en < EN_AZ_TERK ? null : { sahne: i + 1, bas: Math.round(yer(i) * sn), son: Math.round(yer(i + 1) * sn), oran: Math.round(en * 100) };
}

/** İlk sahneyi geçip ikinciye kalanların yüzdesi; ölçülemiyorsa 0. Döngüyle 100'ü aşan oran 100 sayılır. */
export function ilkKalan(satirlar, sahne, pay = 0) {
  if (satirlar.length < 50 || sahne < 2) return 0;
  const s = [...satirlar].sort((a, b) => a[0] - b[0]), bas = s[0][1], son = s[Math.round((pay + (1 - pay) / sahne) * (s.length - 1))][1];
  return bas > 0 ? Math.min(100, Math.round((100 * son) / bas)) : 0;
}

/** Videoların çoğu aynı sahnede bırakılıyorsa o sahne için ders. */
function terkDersi(videolar) {
  const terkler = videolar.flatMap((v) => v.terk?.sahne || []);
  const [no, n] = Object.entries(Object.groupBy(terkler, (x) => x)).map(([k, l]) => [Number(k), l.length]).sort((a, b) => b[1] - a[1])[0] || [];
  if (!(n >= GRUP && n >= 0.6 * terkler.length)) return "";
  return `İzleyici en çok ${no}. sahnede çıkıyor (${terkler.length} videonun ${n} tanesinde): ${no === 1 ? "tehlike ilk cümlede görünsün, giriş yapılmasın" : "o sahnede yeni bir tehlike ya da beklenmedik bir dönüş başlasın"}.`;
}

/** videolar: [{ sozler, izlenme, gun, sn?, yuzde?, terk? }]. En çok 200 harflik ders ya da "". */
export function kocDersi(videolar) {
  const d = videolar.filter((v) => v.gun >= OTURMA_GUN && v.izlenme >= EN_AZ_IZLENME);
  const terk = terkDersi(d);
  if (terk) return terk;
  const sureli = d.filter((v) => v.yuzde > 0);
  // Döngüye giren Short'ta yüzde 100'ü aşar; yarının altı, videonun ortasından önce bırakıldığını söyler.
  if (sureli.length >= 2 * GRUP && ortanca(sureli.map((v) => v.yuzde)) < 50) {
    const sn = Math.max(1, Math.round(ortanca(sureli.map((v) => v.sn))));
    return `İzleyici ortalama ${sn}. saniyede bırakıyor: ${sn <= 5 ? "kahramanın neyi kaybedeceği ilk cümlede belli olsun" : "o saniyeden önce işler beklenmedik biçimde ters gitsin"}.`;
  }
  const puan = sureli.length === d.length ? (v) => v.yuzde : (v) => v.izlenme;
  const sozlu = d.filter((v) => v.sozler?.[0]);
  const farklar = OZELLIKLER.flatMap(({ olc, evet, hayir }) => {
    const [a, b] = [true, false].map((x) => sozlu.filter((v) => olc(v.sozler[0]) === x).map(puan));
    if (Math.min(a.length, b.length) < GRUP) return [];
    // Her video öteki yandaki her videoyla eşleşir: tek bir patlayan video dersi belirleyemez.
    const kazanan = a.reduce((t, x) => t + b.filter((y) => x > y).length, 0) / (a.length * b.length);
    const kaybeden = a.reduce((t, x) => t + b.filter((y) => x < y).length, 0) / (a.length * b.length);
    return [{ ders: evet, oran: kazanan, n: a.length }, ...(hayir ? [{ ders: hayir, oran: kaybeden, n: b.length }] : [])];
  });
  const [iyi] = farklar.filter((f) => f.oran >= 0.8).sort((x, y) => y.oran - x.oran);
  return iyi ? `${iyi.ders}; böyle yazılan ${iyi.n} video ötekilerden daha çok izlendi.` : "";
}

const RAPOR_YOK = { izin: "YouTube oturumunda izlenme raporu izni yok", api: "Google Cloud'da YouTube Analytics API açılmamış" };
/**
 * Raporu Mert'in bir kez açması gereken yer: { neden, tus }. Yeniden bağlama yalnız Google "bu oturumda o izin yok" deyince istenir:
 * nedeni bilinmeyen 403'te de istenince Mert bağladığı hâlde ekranlar her gün yeniden bağlatıyordu. Öteki hatalarda null döner.
 */
export const raporEksigi = (env, koc) =>
  RAPOR_YOK[koc?.hata]
    ? koc.hata === "api"
      ? { neden: `${RAPOR_YOK.api}. Aşağıdaki sayfada bir kez "Etkinleştir"e (Enable) bas, YouTube'u yeniden bağlaman gerekmez`, tus: { text: "📈 İzlenme Raporunu Aç", url: raporSayfasi(env) } }
      : { neden: RAPOR_YOK.izin, tus: { text: "🔑 Rapor İznini Ver", callback_data: "/youtube_bagla" } }
    : null;
/** YouTube yeniden bağlanınca: ölçüm ertesi günü beklemez, ekranlar verilmiş izni yeniden istemez. */
export async function kocTazele(kv) {
  const [koc, ders, hedef] = await Promise.all(["koc", "kanal_dersi", "hedef"].map((ad) => kv.get(ad, { type: "json" })));
  if (koc?.hata) await kv.put("koc", JSON.stringify({ ...koc, hata: "" }));
  if (hedef?.yaklasik) await kv.put("hedef", JSON.stringify({ ...hedef, ts: 0 }));
  if (ders) await kv.put("kanal_dersi", JSON.stringify({ ...ders, ts: 0 }));
}

/** YouTube Analytics raporu: { satirlar } ya da { hata }. */
async function rapor(token, ek) {
  const gun = (ms) => new Date(ms).toISOString().slice(0, 10);
  const q = new URLSearchParams({ ids: "channel==MINE", startDate: gun(Date.now() - 90 * GUN_MS), endDate: gun(Date.now()), ...ek });
  try {
    const r = await fetch(`https://youtubeanalytics.googleapis.com/v2/reports?${q}`, { headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(10000) });
    const d = await r.json();
    // "api": rapor servisi Google Cloud'da hiç açılmamış, YouTube'u yeniden bağlamak onu açmaz. "izin": oturum rapor izni olmadan verilmiş.
    if (!r.ok) {
      const nedenler = [...(d.error?.details || []), ...(d.error?.errors || [])].map((x) => x.reason).filter((x) => /^\w{1,60}$/.test(x));
      const biri = (desen) => nedenler.some((x) => desen.test(x));
      return { hata: biri(/^(?:SERVICE_DISABLED|accessNotConfigured)$/) ? "api" : biri(/^(?:ACCESS_TOKEN_SCOPE_INSUFFICIENT|insufficientPermissions)$/) ? "izin" : [r.status, nedenler[0]].filter(Boolean).join(" ") };
    }
    return { satirlar: d.rows || [] };
  } catch {
    return { hata: "ağ" };
  }
}

/** Video başına ortalama izlenen saniye ve yüzde. İzin yoksa { hata }. */
async function izlenmeSuresi(token, idler) {
  const { satirlar = [], hata } = await rapor(token, {
    dimensions: "video", metrics: "views,averageViewDuration,averageViewPercentage", filters: `video==${idler.join(",")}`, sort: "-views", maxResults: String(idler.length),
  });
  return { hata, sureler: Object.fromEntries(satirlar.map(([id, , sn, yuzde]) => [id, { sn: Math.round(sn), yuzde: Math.round(yuzde), boy: yuzde > 0 ? Math.round((100 * sn) / yuzde) : 0 }])) };
}

/** Sırası gelen videoların terk yerini yeniler; ötekilerde önceki ölçüm kalır. */
async function terkleriYenile(token, videolar) {
  const sirada = videolar.filter((v) => v.boy > 0 && v.sozler?.length >= 3 && v.gun >= OTURMA_GUN && v.izlenme >= EN_AZ_IZLENME).sort((a, b) => (a.terk?.ts || 0) - (b.terk?.ts || 0)).slice(0, TERK_VIDEO);
  for (const v of sirada) {
    const { satirlar, hata } = await rapor(token, { dimensions: "elapsedVideoTimeRatio", metrics: "audienceWatchRatio", filters: `video==${v.id}` });
    if (hata) return; // kota ya da ağ: kalanlar yarın
    const pay = v.basta ? Math.min(BASTA_SN / v.boy, 0.5) : 0;
    v.terk = { ts: Date.now(), kalan: ilkKalan(satirlar, v.sozler.length, pay), ...terkYeri(satirlar, v.sozler.length, v.boy, pay) };
  }
}

/** videolar: YouTube'un videos yanıtındaki öğeler. */
export async function kocYenile(env, kvGet, token, videolar) {
  const acik = videolar.filter((v) => v.status?.privacyStatus === "public").slice(0, EN_COK_VIDEO);
  if (!acik.length) return;
  const [{ sureler = {}, hata = "" }, gecmis, eski] = await Promise.all([izlenmeSuresi(token, acik.map((v) => v.id)), kvGet(env, "uretim_gecmis", [], "json"), kvGet(env, "koc", null, "json")]);
  const sonuc = await Promise.all(acik.map(async (v) => {
    const is = gecmis.find((k) => k.videoId === v.id);
    const yedek = is && (await kvGet(env, `is_yedek:${is.id}`, null, "json"));
    return {
      id: v.id, izlenme: Number(v.statistics?.viewCount || 0), begeni: Number(v.statistics?.likeCount || 0), ...sureler[v.id], terk: eski?.videolar?.[v.id]?.terk,
      gun: (Date.now() - Date.parse(v.snippet?.publishedAt)) / GUN_MS, sozler: yedek?.seslendirmeler, basta: Boolean(yedek?.sonu_basta),
    };
  }));
  if (!hata) await terkleriYenile(token, sonuc);
  await env.CHAT_MEMORY.put("koc", JSON.stringify({ ts: Date.now(), hata, ders: kocDersi(sonuc), videolar: Object.fromEntries(sonuc.map(({ id, gun, sozler, basta, ...x }) => [id, x])) }));
}

const DERS_OMRU = 21 * GUN_MS;
/** Hikâye isteğinin satırı; ders yoksa ya da eskidiyse boş. */
export const kocSatiri = (koc) => (koc?.ders && Date.now() - koc.ts < DERS_OMRU ? `Kanalın izleyicisinden ölçülen ders: ${koc.ders}\n` : "");

/** Video kartının satırları; ölçüm yoksa null. */
export const izlenmeSatiri = (koc, id) => {
  const v = koc?.videolar?.[id];
  if (v && RAPOR_YOK[koc.hata]) {
    const yol = koc.hata === "api" ? "Başka Açılış ekranındaki İzlenme Raporunu Aç düğmesiyle" : "Ayarlar → Sistem → Anahtarlar'dan YouTube'u yeniden bağlayınca";
    return `⏱ İzlenme süresi okunamıyor: ${RAPOR_YOK[koc.hata]}. ${yol} açılır.`;
  }
  const t = v?.terk;
  return [
    v?.yuzde > 0 && `⏱ Ortalama ${v.sn} saniye izlendi (%${v.yuzde})`,
    t?.sahne && `📉 En çok ${t.sahne}. sahnede bırakılıyor (${t.bas}-${t.son}. saniye): oraya gelenlerin yaklaşık %${t.oran} kadarı`,
  ].filter(Boolean).join("\n") || null;
};
/** /saglik için: "12 video, süre izni yok (403)" */
export const kocDurumu = (koc, okuma = "") => (koc ? `${Object.keys(koc.videolar).length} video${koc.hata ? `, izlenme süresi okunamadı (${koc.hata})` : ""}` : "henüz ölçülmedi") + (okuma ? `; son okuma: ${okuma}` : "");
