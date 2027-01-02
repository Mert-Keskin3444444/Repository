/**
 * Buffer: TikTok, Instagram ve öteki hesaplara video yükleyen aracı (developers.buffer.com, 28 Aralık 2026'da okundu).
 *
 * Neden Buffer: TikTok'un kendi API'si denetimden geçmemiş uygulamanın videosunu yalnız gizli yükler ve kişinin kendi hesabına yükleyen
 * araçları denetime almaz. Buffer onaylı bir uygulamadır; ücretsiz planı üç hesaba, hesap başına on planlı videoya izin verir.
 *
 * İstek hakkı (2 Ocak 2027'de okundu, guides/api-limits): 15 dakikada 150, günde 600, 30 günde hesap başına 1.000. Günde altı videoda video
 * ve hesap başına beş istek kalır; video yüklemek sayılmaz, durum sormak sayılır. Hesap başına günlük gönderi: TikTok 25, Instagram 50.
 */
const API = "https://api.buffer.com";
const YUKLEME = "https://uploads.buffer.com/uploads/url";

/**
 * kalici: aynı istek yeniden denense de geçmez. anahtar: anahtar geçersiz ya da yetkisi eksik. bekle: yeniden denemeden önce beklenecek saniye.
 * red: kurulmuş gönderiyi platform geri çevirdi, yeniden kurulabilir. yok: sorulan kayıt silinmiş. kota: Buffer'ın istek hakkı doldu.
 */
export class YuklemeHatasi extends Error {
  constructor(mesaj, { kalici = false, anahtar = false, bekle = 0, red = false, yok = false, kota = false } = {}) {
    super(mesaj);
    Object.assign(this, { kalici: kalici || anahtar || red || yok, anahtar, bekle, red, yok, kota });
  }
}
const GECERSIZ = "Buffer anahtarı geçersiz ya da süresi dolmuş";
const YETKISIZ = "Buffer anahtarının yetkisi eksik: anahtarı bütün kutular işaretli olarak yeniden oluştur";
const yogun = (r) => new YuklemeHatasi("Buffer'ın istek sınırı doldu", { kota: true, bekle: Number(r.headers.get("retry-after")) || 900 });

async function sorgu(anahtar, query, variables, sure = 15000) {
  const r = await fetch(API, {
    method: "POST",
    signal: AbortSignal.timeout(sure),
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${anahtar}` },
    body: JSON.stringify({ query, variables }),
  });
  if (r.status === 429) throw yogun(r);
  const v = await r.json().catch(() => ({}));
  const hata = v.errors?.[0];
  const kod = hata?.extensions?.code;
  if (r.status === 401 || kod === "UNAUTHORIZED") throw new YuklemeHatasi(GECERSIZ, { anahtar: true });
  if (r.status === 403 || kod === "FORBIDDEN") throw new YuklemeHatasi(YETKISIZ, { anahtar: true });
  if (kod === "RATE_LIMIT_EXCEEDED") throw yogun(r);
  if (hata || !v.data) throw new YuklemeHatasi(hata?.message || `Buffer yanıt vermedi (HTTP ${r.status})`, { yok: kod === "NOT_FOUND", kalici: r.status >= 400 && r.status < 500 });
  return v.data;
}

/** Anahtarın sahibi ve Buffer'a bağlı bütün hesaplar. */
export async function bufferHesaplari(anahtar) {
  const { account } = await sorgu(anahtar, "query { account { id organizations { id } } }");
  const kanallar = [];
  for (const { id } of account.organizations) {
    const { channels } = await sorgu(anahtar, "query($org: OrganizationId!) { channels(input: { organizationId: $org }) { id name displayName service type serviceId externalLink isDisconnected isLocked } }", { org: id });
    kanallar.push(...channels.map((k) => ({ ...k, org: id })));
  }
  return { sahip: account.id, kanallar };
}

/** Videoyu adresinden Buffer'a indirtir. hazir=false: indirme sürüyor, videoHazirMi ile sorulur. */
export async function videoyuVer(anahtar, org, adres, ad) {
  const r = await fetch(YUKLEME, {
    method: "POST",
    signal: AbortSignal.timeout(45000),
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${anahtar}`, Prefer: "wait=20" },
    body: JSON.stringify({ url: adres, metadata: { filename: ad, organizationId: org } }),
  });
  if (r.status === 429) throw yogun(r);
  if (r.status === 401) throw new YuklemeHatasi(GECERSIZ, { anahtar: true });
  if (r.status === 403) throw new YuklemeHatasi(YETKISIZ, { anahtar: true });
  const v = await r.json().catch(() => ({}));
  if (!r.ok || !v.id) throw new YuklemeHatasi(v.error?.message || v.error || `Buffer videoyu almadı (HTTP ${r.status})`, { kalici: r.status === 413 || r.status === 415 });
  return { id: v.id, hazir: v.status === "ready" };
}

export async function videoHazirMi(anahtar, org, id) {
  const { assets } = await sorgu(anahtar, "query($org: OrganizationId!, $ids: [AssetId!]!) { assets(input: { organizationId: $org, ids: $ids }) { edges { node { id status } } } }", { org, ids: [id] });
  const durum = assets.edges.find((x) => x.node.id === id)?.node.status;
  if (durum === "ready") return true;
  if (durum === "processing") return false;
  throw new YuklemeHatasi("Buffer videoyu okuyamadı", { kalici: false });
}

const GONDERI = "id status text dueAt externalLink error { message }";

/** Gönderiyi kurar. `ts` gelecekteyse Buffer tam o dakikada, değilse hemen yayınlar. */
export async function gonderiKur(anahtar, girdi) {
  const { createPost } = await sorgu(anahtar, `mutation($girdi: CreatePostInput!) { createPost(input: $girdi) { ... on PostActionSuccess { post { ${GONDERI} } } ... on MutationError { message } } }`, { girdi }, 25000);
  if (!createPost?.post) throw new YuklemeHatasi(createPost?.message || "Buffer gönderiyi kabul etmedi", { kalici: true });
  return createPost.post;
}

export const gonderiOku = async (anahtar, id) => (await sorgu(anahtar, `query($id: PostId!) { post(input: { id: $id }) { ${GONDERI} } }`, { id })).post;

const YENI_ONCE = [{ field: "createdAt", direction: "desc" }];
/** Yanıtı kaybolan kurma isteği gerçekte geçti mi? Aynı yazıyla o andan sonra kurulan gönderi varsa odur. */
export async function gonderiAra(anahtar, org, kanal, yazi, ts) {
  const { posts } = await sorgu(anahtar, `query($girdi: PostsInput!) { posts(first: 20, input: $girdi) { edges { node { ${GONDERI} createdAt } } } }`, {
    girdi: { organizationId: org, filter: { channelIds: [kanal], createdAt: { start: new Date(ts - 60000).toISOString() } }, sort: YENI_ONCE },
  });
  return posts.edges.map((x) => x.node).find((p) => p.text.trim() === yazi.trim() && Date.parse(p.createdAt) > ts - 60000) || null;
}

/** Son yayınlanan gönderilerin ölçümleri: { gönderi kimliği: { views: 12, reactions: 3, … } }. Buffer bunları günde bir kez yeniler.
 * En yeni 100 gönderi okunur (günde altı videoda 16 gün); daha eskisinin son okunan sayısı kalır (sosyal_sonuc.js). */
export async function gonderiOlcumleri(anahtar, org, kanallar, baslangic) {
  const { posts } = await sorgu(anahtar, "query($girdi: PostsInput!) { posts(first: 100, input: $girdi) { edges { node { id metrics { type value } } } } }", {
    girdi: { organizationId: org, filter: { channelIds: kanallar, status: ["sent"], createdAt: { start: new Date(baslangic).toISOString() } }, sort: YENI_ONCE },
  });
  return Object.fromEntries(posts.edges.filter((x) => x.node.metrics?.length).map((x) => [x.node.id, Object.fromEntries(x.node.metrics.map((m) => [m.type, m.value]))]));
}
