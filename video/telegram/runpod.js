// RunPod işlemleri. GraphQL 2027 başında kapanıyor (docs.runpod.io/sdks/graphql/configurations), yerini REST v2 aldı.
// v2 isteği reddederse (anahtarın yetkisi, beklenmedik alan) kapanana kadar eski yol iş görür. Ekranlar tek pod biçimi görür: GraphQL'inki.
const V2 = "https://api.runpod.io/v2";
const GQL = "https://api.runpod.io/graphql";
const SURE_MS = 10000; // düğmenin süresi 30 sn: v2 yanıtsız kalırsa eski yola da vakit kalsın
export const AG_DISKI = "n3ylkcqfn2"; // 400 GB, 2 Ocak 2027; eskisi (esp5gmxb9r, 700 GB) Mert onaylayana kadar yedekte durur
const BOLGE = "CA-MTL-1"; // ağ diski bu merkezde
// saat: dolar (güvenli bulut). hiz: aynı videoyu A40'a göre kaç kat hızlı bitirir (30 Aralık ölçüsü: 45 dakikalık video H100'de 26,4 dakika).
// dk: Cosmos3'le bir videonun beklenen süresi (A40'ınki tahmin, H100'ünki 2 Ocak ölçüsü).
export const KARTLAR = {
  A40: { id: "NVIDIA A40", gb: 48, saat: 0.59, hiz: 1, dk: [30, 40] },
  H100: { id: "NVIDIA H100 80GB HBM3", gb: 80, saat: 4.39, hiz: 1.7, dk: [12, 20] },
};
// Pod yalnız bu kartla açılır (Mert, 2 Ocak 2027: "a40 yap kanka en uygun maaliyet olarak", "kalıcı a 40 herşeye"). Kart değişecekse yalnız bu satır
// değişir: ekranlar, hesaplar ve bota yazılan haber (pod_bekle.js, kartHaberi) buradan okur. Saat ücretini pod da bilir, tutarı onunla hesaplar.
export const KART_ADI = "A40";
export const { id: KART, gb: KART_GB, saat: KART_SAAT, hiz: KART_HIZI } = KARTLAR[KART_ADI];
export const kartMi = (pod) => String(pod.machine?.gpuDisplayName || "").includes(KART_ADI);

// Yanıtsız istek kod 0 ile döner.
async function v2(env, yol, govde = null, sure = SURE_MS) {
  const r = await fetch(`${V2}/${yol}`, {
    method: govde ? "POST" : "GET",
    signal: AbortSignal.timeout(sure),
    headers: { Authorization: `Bearer ${env.RUNPOD_API_KEY}`, ...(govde ? { "Content-Type": "application/json" } : {}) },
    ...(govde ? { body: JSON.stringify(govde) } : {}),
  }).catch(() => null);
  if (!r) return { ok: false, kod: 0, veri: null, hata: "bağlantı kurulamadı" };
  const veri = r.status === 204 ? {} : await r.json().catch(() => null); // silme boş gövdeyle döner
  return { ok: r.ok && Boolean(veri), kod: r.status, veri, hata: veri?.detail || veri?.title || (r.ok ? "beklenmedik yanıt" : `HTTP ${r.status}`) };
}

/**
 * Botun anahtarı v2'de pod açıp kapatabiliyor mu: "acik", "kapali", emin olunamazsa null. Olmayan bir podu durdurmak istenir, hiçbir poda dokunulmaz:
 * yetkili anahtara "bulunamadı", yetkisize 401 ya da 403 gelir. Eski yol açıkken yetkisiz anahtar da çalışır görünür, kapandığı gün pod açılamazdı.
 */
export async function v2Yetkisi(env) {
  const { kod } = await v2(env, "pods/yetkidenemesi0/action", { action: "stop" });
  return kod === 404 ? "acik" : kod === 401 || kod === 403 ? "kapali" : null;
}

async function gql(env, query, variables = null) {
  const res = await fetch(`${GQL}?api_key=${encodeURIComponent(env.RUNPOD_API_KEY)}`, {
    method: "POST",
    signal: AbortSignal.timeout(SURE_MS),
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(variables ? { query, variables } : { query }),
  });
  const d = await res.json().catch(() => null);
  return { veri: d?.data || null, hata: (res.status < 500 && d?.errors?.[0]?.message) || "" };
}

// Yanıtsız, 5xx ya da okunamayan yanıt: istek işlenmiş olabilir. Yalnız 4xx kesin reddir. Eski yolda kesin ret, hata yazısıdır.
const kesinRet = (kod) => kod >= 400 && kod < 500;
const eskiYol = (env, query, variables) => gql(env, query, variables).catch(() => ({ veri: null, hata: "" }));
const ACILMIS_OLABILIR = "Pod yine de açılmış olabilir, yeniden denemeden önce Podlar ekranına bak.";

// Yeni açılan pod v2'de önce PROVISIONING, sonra STARTING görünür; ikisi de ücret yazar. Açık sayılmazsa ikinci pod açılırdı.
const durumAdi = (s) => (["PROVISIONING", "STARTING"].includes(s) ? "RUNNING" : s);
const podBicimi = (p) => ({
  id: p.id,
  name: p.name,
  desiredStatus: durumAdi(p.status),
  costPerHr: p.cost,
  memoryInGb: p.gpu?.memory,
  containerDiskInGb: p.disk,
  volumeInGb: p.mounts?.persistent?.size,
  machine: { gpuDisplayName: String(p.gpu?.id || (p.cpu ? "CPU" : "")).replace(/^NVIDIA (?:GeForce )?/, "") },
  runtime: p.runtime && { uptimeInSeconds: p.runtime.uptime, gpus: (p.runtime.gpus || []).map((g) => ({ gpuUtilPercent: g.util, memoryUtilPercent: g.memoryUtil })) },
});

const POD_ALANLARI = "id name desiredStatus costPerHr memoryInGb containerDiskInGb volumeInGb machine { gpuDisplayName } runtime { uptimeInSeconds gpus { gpuUtilPercent memoryUtilPercent } }";

/** Bakiye, saatlik harcama ve podlar. ayrinti: açık podların canlı yükü de okunur (v2 listede vermez, pod başına bir istek ister). Bakiye okunamazsa null. */
export async function runpodHesap(env, ayrinti = false) {
  const [p, b, s] = await Promise.all([v2(env, "pods"), v2(env, "billing/balance"), ayrinti ? v2(env, "account/limits") : null]);
  if (!Array.isArray(p.veri?.pods) || !Number.isFinite(b.veri?.balanceAmount)) {
    const { veri } = await gql(env, `{ myself { clientBalance currentSpendPerHr pods { ${POD_ALANLARI} } } }`).catch(() => ({}));
    const me = veri?.myself;
    if (me) return { yol: `eski (v2 ${p.kod}/${b.kod})`, bakiye: Number(me.clientBalance || 0), saatlik: Number(me.currentSpendPerHr || 0), pods: me.pods || [] };
    if (!Array.isArray(p.veri?.pods)) throw new Error(`RunPod yanıt vermedi: ${p.hata}`);
  }
  const pods = await Promise.all(
    p.veri.pods
      .filter((x) => x.status !== "TERMINATED")
      .map(async (x) => (ayrinti && x.status === "RUNNING" ? podBicimi({ ...x, runtime: (await v2(env, `pods/${x.id}`)).veri?.runtime || null }) : podBicimi(x)))
  );
  return { yol: "v2", bakiye: b.veri?.balanceAmount ?? null, saatlik: Number(s?.veri?.spendRate?.current || 0), pods };
}

export const podListesi = (env) => runpodHesap(env);

// Hesapta Mert'in başka projelerinin podları da durabilir (2 Ocak: yeni projesi 7/24 açık). Bot onları saymaz, alarm vermez, kapatmaz; açıklar diye üretimi de durdurmaz.
const BIZIM_POD = /^(?:mert|reymantis|deneme|kalite|test)/i;
export const baskaProje = (p) => !BIZIM_POD.test(String(p?.name || ""));

/** bosYok: şu an boş makine yok, pod kesin açılmadı. belirsiz: açılmış olabilir, ikinci istek gönderilmez. */
export async function yeniPodOlustur(env, ad = `mert-engine-${KART_ADI.toLowerCase()}-auto`) {
  const cevre = Object.fromEntries(["RUNPOD_API_KEY", "YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"].map((k) => [k, env[k]]).filter(([, v]) => v));
  cevre.MERT_GPU_HOURLY_USD = String(KART_SAAT);
  const image = "ghcr.io/mert-keskin3444444/mert-otonom:latest";
  const r = await v2(env, "pods", {
    name: ad,
    image,
    cloud: "SECURE",
    gpu: { id: KART, count: 1 },
    dataCenterIds: [BOLGE],
    disk: 40,
    mounts: { network: [{ volumeId: AG_DISKI, path: "/workspace" }] },
    ports: ["8080/http"],
    env: cevre,
  }, 20000);
  if (r.ok && r.veri.id) return { pod: podBicimi(r.veri), hata: "" };
  // Açılmış olabilecek podun üstüne ikinci istek çift ücret yazardı.
  if (!kesinRet(r.kod)) return { pod: null, belirsiz: true, hata: `${r.hata}. ${ACILMIS_OLABILIR}` };
  const dolu = (hata) => (/no (?:longer any )?instances|no resources|not have the resources/i.test(hata) ? { pod: null, bosYok: true, hata: `boş ${KART_ADI} yok, birkaç dakika sonra yeniden dene` } : null);
  if (dolu(r.hata)) return dolu(r.hata);
  const e = await eskiYol(env, "mutation($input: PodFindAndDeployOnDemandInput!) { podFindAndDeployOnDemand(input: $input) { id name desiredStatus } }", {
    input: {
      cloudType: "SECURE",
      gpuCount: 1,
      gpuTypeId: KART,
      volumeInGb: 0,
      containerDiskInGb: 40,
      networkVolumeId: AG_DISKI,
      name: ad,
      imageName: image,
      ports: "8080/http",
      env: Object.entries(cevre).map(([key, value]) => ({ key, value })),
      dockerArgs: "",
    },
  });
  const pod = e.veri?.podFindAndDeployOnDemand || null;
  if (!pod && !e.hata) return { pod, belirsiz: true, hata: `${r.hata}. ${ACILMIS_OLABILIR}` };
  return (!pod && dolu(e.hata)) || { pod, hata: e.hata || r.hata };
}

// Aynı podu iki kez açmak, kapatmak ya da silmek zararsızdır: v2 olmazsa eski yol her hatada denenir.
// belirsiz: istek işlenmiş olabilir ama podun durumunu kimse söylemedi. Çağıran o zaman ikinci pod açmaz.
async function podGecisi(env, id, action, acik, mutasyon) {
  const oldu = (durum) => (durum === "RUNNING") === acik;
  const r = await v2(env, `pods/${id}/action`, { action });
  if (r.ok && oldu(durumAdi(r.veri.status))) return { ok: true, hata: "" };
  // Pod zaten istenen durumdaysa geçiş 409 ile reddedilir; yanıtı kaybolan istek de işlenmiş olabilir. İkisini de podun kendisi söyler.
  const p = r.kod === 409 || !kesinRet(r.kod) ? await v2(env, `pods/${id}`) : null;
  if (p?.ok && oldu(durumAdi(p.veri.status))) return { ok: true, hata: "" };
  if (r.ok) return { ok: false, hata: `istek alındı, pod hâlâ ${(p.ok && p.veri.status) || r.veri.status || "belirsiz"} görünüyor`, belirsiz: true };
  const e = await eskiYol(env, mutasyon, { id });
  const durum = Object.values(e.veri || {})[0]?.desiredStatus;
  if (durum) return { ok: oldu(durum), hata: durum };
  return { ok: false, hata: e.hata || r.hata, belirsiz: !e.hata || (!kesinRet(r.kod) && !p.ok) };
}

export const podSurdur = (env, id) => podGecisi(env, id, "start", true, "mutation($id: String!) { podResume(input: { podId: $id, gpuCount: 1 }) { id desiredStatus } }");
export const podDurdur = (env, id) => podGecisi(env, id, "stop", false, "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }");

export async function podSil(env, id) {
  const r = await v2(env, `pods/${id}/action`, { action: "terminate" });
  if (r.ok) return { ok: true, hata: "" };
  const e = await eskiYol(env, "mutation($id: String!) { podTerminate(input: { podId: $id }) }", { id });
  return { ok: Boolean(e.veri) && !e.hata, hata: e.hata || r.hata };
}

export async function gpuFiyatlari(env) {
  const r = await v2(env, "catalog/gpus");
  if (Array.isArray(r.veri?.gpus)) return r.veri.gpus.map((g) => ({ id: g.id, displayName: g.name, memoryInGb: g.memory, securePrice: g.price?.secure, communityPrice: g.price?.community }));
  const e = await gql(env, "{ gpuTypes { id displayName memoryInGb securePrice communityPrice } }");
  return e.veri?.gpuTypes || [];
}

export async function agDiskleri(env) {
  const r = await v2(env, "network-volumes");
  if (Array.isArray(r.veri?.networkVolumes)) return r.veri.networkVolumes.map((v) => ({ id: v.id, name: v.name, size: v.size, type: v.type, dataCenterId: v.dataCenter }));
  const e = await gql(env, "{ myself { networkVolumes { id name size dataCenterId } } }");
  if (!e.veri?.myself) throw new Error(`RunPod yanıt vermedi: ${r.hata}`);
  return e.veri.myself.networkVolumes || [];
}
