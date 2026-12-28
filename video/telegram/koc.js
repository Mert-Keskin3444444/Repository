/**
 * Video koçu: yayındaki videoların sonuçlarından senariste tek cümlelik ders çıkarır (KV "koc").
 * Hangi konunun tuttuğuna kanalDersi bakar; burada bakılan, sözlerin nasıl yazıldığıdır.
 *
 * Günde bir, kanalDersiYenile'nin çektiği listeyle çalışır, videoları ikinci kez istemez. İzlenme süresi YouTube Analytics'ten gelir;
 * oturumun o izni yoksa ders izlenmeye göre çıkar. Örnek azsa ya da fark belirgin değilse ders boş kalır: rastlantı kural olmasın.
 */
const GUN_MS = 86400000;
const EN_COK_VIDEO = 30;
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

/** videolar: [{ sozler, izlenme, gun, sn?, yuzde? }]. En çok 200 harflik ders ya da "". */
export function kocDersi(videolar) {
  const d = videolar.filter((v) => v.gun >= OTURMA_GUN && v.izlenme >= EN_AZ_IZLENME);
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

/** Video başına ortalama izlenen saniye ve yüzde. İzin yoksa { hata }. */
async function izlenmeSuresi(token, idler) {
  const gun = (ms) => new Date(ms).toISOString().slice(0, 10);
  const q = new URLSearchParams({
    ids: "channel==MINE", startDate: gun(Date.now() - 90 * GUN_MS), endDate: gun(Date.now()), dimensions: "video",
    metrics: "views,averageViewDuration,averageViewPercentage", filters: `video==${idler.join(",")}`, sort: "-views", maxResults: String(idler.length),
  });
  try {
    const r = await fetch(`https://youtubeanalytics.googleapis.com/v2/reports?${q}`, { headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(10000) });
    const d = await r.json();
    if (!r.ok) return { hata: String(r.status) };
    return { sureler: Object.fromEntries((d.rows || []).map(([id, , sn, yuzde]) => [id, { sn: Math.round(sn), yuzde: Math.round(yuzde) }])) };
  } catch {
    return { hata: "ağ" };
  }
}

/** videolar: YouTube'un videos yanıtındaki öğeler. */
export async function kocYenile(env, kvGet, token, videolar) {
  const acik = videolar.filter((v) => v.status?.privacyStatus === "public").slice(0, EN_COK_VIDEO);
  if (!acik.length) return;
  const [{ sureler = {}, hata = "" }, gecmis] = await Promise.all([izlenmeSuresi(token, acik.map((v) => v.id)), kvGet(env, "uretim_gecmis", [], "json")]);
  const sonuc = await Promise.all(acik.map(async (v) => {
    const is = gecmis.find((k) => k.videoId === v.id);
    const yedek = is && (await kvGet(env, `is_yedek:${is.id}`, null, "json"));
    return {
      id: v.id, izlenme: Number(v.statistics?.viewCount || 0), begeni: Number(v.statistics?.likeCount || 0), ...sureler[v.id],
      gun: (Date.now() - Date.parse(v.snippet?.publishedAt)) / GUN_MS, sozler: yedek?.seslendirmeler,
    };
  }));
  await env.CHAT_MEMORY.put("koc", JSON.stringify({ ts: Date.now(), hata, ders: kocDersi(sonuc), videolar: Object.fromEntries(sonuc.map(({ id, gun, sozler, ...x }) => [id, x])) }));
}

const DERS_OMRU = 21 * GUN_MS;
/** Hikâye isteğinin satırı; ders yoksa ya da eskidiyse boş. */
export const kocSatiri = (koc) => (koc?.ders && Date.now() - koc.ts < DERS_OMRU ? `Kanalın izleyicisinden ölçülen ders: ${koc.ders}\n` : "");

/** Video kartının satırı; ölçüm yoksa null. */
export const izlenmeSatiri = (koc, id) => {
  const v = koc?.videolar?.[id];
  return v?.yuzde > 0 ? `⏱ Ortalama ${v.sn} saniye izlendi (%${v.yuzde})` : null;
};
/** /saglik için: "12 video, süre izni yok (403)" */
export const kocDurumu = (koc) => (koc ? `${Object.keys(koc.videolar).length} video${koc.hata ? `, izlenme süresi okunamadı (${koc.hata})` : ""}` : "henüz ölçülmedi");
