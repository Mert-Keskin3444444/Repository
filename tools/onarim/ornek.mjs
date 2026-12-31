// Deneme botunun örnek kayıtları ve dış yanıtları: gerçek biçimler, uydurma içerik. İstekler, tarama ve ölçüm bununla çalışır.
const VID = "abcdefghijk";
const SAAT = 3600000;
const is = (id, ek = {}) => ({
  id, konu: `Konu ${id}`, tarz: "anime", baslik: `Başlık ${id}`, aciklama: "Açıklama", etiketler: ["a", "b"], ilk_yorum: "Yorum", sahne_promptlari: ["p1", "p2"], seslendirmeler: ["s1", "s2"],
  sure: 10, sahneler: 2, cozunurluk: "720p60", tts: "oto", yayin_turu: "short", ...ek,
});
const kayit = (id, durum, ts, ek = {}) => ({ id, baslik: `Video ${id}`, tur: "short", sure: 10, res: "720p60", videoId: durum === "hata" ? "" : VID, durum, dk: durum === "hata" ? 0 : 20, usd: durum === "hata" ? 0 : 0.2, ts, ...ek });

export function ornekKayit(ts = Date.now()) {
  return {
    uret_kuyruk: [is("a1"), is("a2", { yayin_turu: "video", cozunurluk: "1080p60" }), is("a3", { hazir_video: "/x.mp4" })],
    uretim_gecmis: ["yayinda", "onay", "yuklenemedi", "hata", "gizli"].map((d, i) => kayit(`g${i}`, d, ts - i * 5 * SAAT)),
    "is_yedek:g0": is("g0"),
    "yt_tekrar:g2": is("g2", { hazir_video: "/x.mp4" }),
    webhook_dogrulandi: "1",
    yayin_plani: [{ videoId: VID, ts: ts + 24 * SAAT }],
    otopilot: { acik: true, mod: "saat", saatler: ["09:00", "18:00"], gunler: "12345", kota: 1, gunluk: 1, sinir: 10, acildi: ts - 48 * SAAT, itibaren: ts - 48 * SAAT },
    otopilot_gun: { gun: new Date(ts + 3 * SAAT).toISOString().slice(0, 10), verilen: 1 },
    video_olcum: { ts: ts - SAAT, olcum: [{ ts: ts - 26 * SAAT, v: { [VID]: 700 } }, { ts: ts - SAAT, v: { [VID]: 1200 } }], haber: {} },
    kanal_gunluk: [{ gun: "2026-12-26", abone: 100, izlenme: 4000, video: 8 }, { gun: "2026-12-27", abone: 105, izlenme: 4500, video: 9 }],
    sosyal_hesap: { baglantilar: [{ id: "b1", sahip: "s1", gizli: "x" }], hesaplar: [{ id: "h1", b: "b1", org: "o1", kanal: "k1", platform: "tiktok", ad: "Kanal", acik: true, plan: { gunler: [1, 3], saatler: [12] } }, { id: "h2", b: "b1", org: "o1", kanal: "k2", platform: "instagram", ad: "Kanal", acik: false, plan: null }] },
    sosyal_is: ["planli", "yayinda", "hata"].map((durum, i) => ({ id: `g${i}.h1`, v: `g${i}`, h: "h1", durum, ts: ts + i * SAAT, deneme: 0, ...(durum === "hata" ? { hata: "video çok uzun" } : durum === "yayinda" ? { link: "https://ornek.com/v", bitti: ts } : {}) })),
  };
}

const video = {
  id: VID, status: { privacyStatus: "private", embeddable: true }, statistics: { viewCount: "1200", likeCount: "60", commentCount: "4" },
  snippet: { title: "Video 1", description: "Eski açıklama", categoryId: "24", tags: ["x", "y"], defaultLanguage: "tr", publishedAt: "2026-12-20T10:00:00Z" },
};
const YT = "https://www.googleapis.com/youtube/v3/", POD = "https://api.runpod.io/v2/";
const DIS = {
  [`${YT}channels`]: { items: [{ id: "k", snippet: { title: "Kanal" }, statistics: { subscriberCount: "110", viewCount: "5000", videoCount: "9" }, contentDetails: { relatedPlaylists: { uploads: "UU" } } }] },
  [`${YT}playlistItems`]: { items: [{ contentDetails: { videoId: VID }, snippet: { resourceId: { videoId: VID } } }] },
  [`${YT}videos`]: { items: [video] },
  [`${YT}commentThreads`]: { items: [{ id: "y1", snippet: { totalReplyCount: 0, topLevelComment: { id: "y1", snippet: { authorDisplayName: "Ali", textDisplay: "Çok güzel", textOriginal: "Çok güzel", likeCount: 2, publishedAt: "2026-12-27T10:00:00Z", videoId: VID } }, videoId: VID } }] },
  "https://oauth2.googleapis.com/token": { access_token: "tok" },
  [`${POD}pods`]: { pods: [], pagination: { hasNextPage: false, nextCursor: null } },
  [`${POD}billing/balance`]: { balanceAmount: 10, billingMode: "PREPAID" },
  [`${POD}account/limits`]: { spendRate: { limit: 80, current: 0 }, serverlessWorkers: { limit: 10 } },
  [`${POD}catalog/gpus`]: { gpus: [{ id: "NVIDIA A40", name: "A40", memory: 48, price: { secure: 0.59, community: 0.35 } }] },
  [`${POD}network-volumes`]: { networkVolumes: [], pagination: { hasNextPage: false } },
  "https://api.groq.com/openai/v1/models": { data: [{ id: "openai/gpt-oss-120b" }, { id: "openai/gpt-oss-20b" }, { id: "qwen/qwen3.8-27b" }] },
};
export const ornekDis = () => Object.entries(DIS).flatMap(([url, x]) => ["GET", ...(/oauth2|videos$/.test(url) ? ["POST", "PUT"] : [])].map((metot) => ({ url, metot, durum: 200, govde: JSON.stringify(x) })));

const kisi = { from: { id: 42 }, chat: { id: 42 } };
/** Düğmeye basma ya da yazı yazma. adim: { dokun: "/kuyruk" } ya da { yaz: "merhaba", istem: "yanıt verilen mesaj" } */
export const guncelleme = ({ dokun, yaz, istem }) =>
  dokun ? { callback_query: { id: "1", data: dokun, from: kisi.from, message: { message_id: 7, chat: kisi.chat } } } : { update_id: 1, message: { message_id: 8, text: yaz, ...kisi, ...(istem ? { reply_to_message: { text: istem } } : {}) } };

/** Örnek kayıtla tek adımlık kaset. */
export function ornekKaset(adim, { kv = {}, dis = [], tur = "mesaj", ts = Date.parse("2026-12-28T09:00:00Z") } = {}) {
  const depo = { ...ornekKayit(ts), ...kv };
  return { tur, veri: tur === "mesaj" ? guncelleme(adim) : adim, ts, kv: Object.fromEntries(Object.entries(depo).map(([k, v]) => [k, typeof v === "string" || v === null ? v : JSON.stringify(v)])), ag: [...dis, ...ornekDis()], ai: [] };
}

/** Aynı ekranların başka hâlleri: [ad, ornekKaset'in ikinci değeri]. */
export function ornekHaller(ts = Date.parse("2026-12-28T09:00:00Z")) {
  const { uretim_gecmis: gecmis, uret_kuyruk: kuyruk } = ornekKayit(ts);
  const acik = { url: `${POD}pods`, metot: "GET", durum: 200, govde: JSON.stringify({ pods: [{ id: "p1", name: "mert-engine-h100-auto", status: "RUNNING", cost: 4.39, gpu: { id: "NVIDIA H100", count: 1 } }], pagination: { hasNextPage: false, nextCursor: null } }) };
  return [
    ["kayıt boşken", { kv: { uret_kuyruk: [], uretim_gecmis: [], yayin_plani: [], kanal_gunluk: [] } }],
    ["hepsi bugün üretilmişken", { kv: { uretim_gecmis: gecmis.map((k, i) => ({ ...k, ts: ts - i * 600000 })) } }],
    ["bakiye okunamazken", { dis: Array(6).fill({ url: `${POD}billing/balance`, metot: "GET", durum: 403, govde: JSON.stringify({ error: "forbidden" }) }) }],
    ["üretim sürerken", { kv: { uretim_durum: { id: kuyruk[0].id, baslik: kuyruk[0].baslik, asama: "çizim: parça 1/2", ts: ts - 60000 } }, dis: Array(6).fill(acik) }],
  ];
}
