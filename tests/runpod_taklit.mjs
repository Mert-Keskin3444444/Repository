// RunPod REST v2'nin deneme taklidi: yanıtlar resmî şemanın (api.runpod.io/v2/openapi.json) alanlarını taşır, her istek kayda adıyla yazılır.
import assert from "node:assert/strict";

const ISLEM = { start: "surdur", stop: "durdur", terminate: "sil" };
const DURUM = { surdur: "STARTING", durdur: "EXITED" };
export const degistiren = (g) => g.islem !== "oku";
export const podAcan = (g) => g.islem === "ac" || g.islem === "surdur";

/** hata: {islem: [kod, açıklama] ya da isteğin gövdesinden bunu üreten işlev}. yetki: anahtar yetkisi denemesinin yanıtı. kartlar: diskin merkezinde boş kartlar. gql: eski yolun yanıtı; verilmezse eski yola gitmek hatadır. */
export async function runpodTaklit(url, init, kayit, { pods = [], bakiye = 10, saatlik = 0, hata = {}, gql = null, yetki = 404, kartlar = [] } = {}) {
  const govde = init.body ? JSON.parse(init.body) : null;
  if (url.includes("/graphql")) {
    assert.ok(gql, "eski RunPod yoluna gidildi");
    kayit.push({ islem: "eski", query: govde.query, variables: govde.variables });
    return Response.json(gql(govde));
  }
  assert.equal(init.headers.Authorization, "Bearer K");
  if (url.endsWith("/pods/yetkidenemesi0/action")) return Response.json({}, { status: yetki }); // v2Yetkisi: olmayan pod, hiçbir poda dokunmaz
  const [kaynak, id, eylem] = new URL(url).pathname.replace(/^\/v2\//, "").split("/");
  if (id === "datacenters") {
    kayit.push({ islem: "oku", id: eylem, yol: new URL(url).pathname });
    return Response.json({ id: eylem, gpuAvailability: kartlar.map((k) => ({ id: k, name: k, availability: "LOW" })) });
  }
  const islem = eylem ? ISLEM[govde.action] : kaynak === "pods" && govde ? "ac" : "oku";
  kayit.push({ islem, id, govde, yol: new URL(url).pathname });
  const h = hata[islem] || hata[kaynak];
  const sorun = typeof h === "function" ? h(govde) : h;
  if (sorun) return Response.json({ title: "Error", status: sorun[0], detail: sorun[1] }, { status: sorun[0] });
  const bicim = (p, tek) => ({
    id: p.id, name: p.name, status: p.desiredStatus, cost: p.costPerHr ?? 0.59, disk: 40, env: { GIZLI: "x" }, mounts: { network: [{ volumeId: "esp5gmxb9r", path: "/workspace" }] },
    gpu: { id: "NVIDIA A40", count: 1, memory: p.memoryInGb ?? 50, vcpuCount: 9 },
    // Canlı yük listede gelmez, yalnız tek pod sorulunca gelir.
    runtime: tek && p.runtime ? { uptime: p.runtime.uptimeInSeconds, gpus: p.runtime.gpus.map((g) => ({ util: g.gpuUtilPercent, memoryUtil: g.memoryUtilPercent })) } : null,
  });
  const pod = pods.find((p) => p.id === id);
  if (islem === "ac") return Response.json(bicim({ id: "yeni1", name: govde.name, desiredStatus: "PROVISIONING" }), { status: 201 });
  if (islem === "sil") return new Response(null, { status: 204 });
  if (eylem) return Response.json(bicim({ id, name: "p", ...pod, desiredStatus: DURUM[islem] }));
  if (id && kaynak === "pods") return pod ? Response.json(bicim(pod, true)) : Response.json({ title: "Not Found", status: 404, detail: "pod not found" }, { status: 404 });
  const yanit = {
    pods: { pods: pods.map((p) => bicim(p)), pagination: { hasNextPage: false, nextCursor: null } },
    billing: { balanceAmount: bakiye, billingMode: "PREPAID" },
    account: { spendRate: { limit: 80, current: saatlik }, serverlessWorkers: { limit: 10 } },
    catalog: { gpus: [{ id: "NVIDIA A40", name: "A40", memory: 48, price: { secure: 0.59, community: 0.35 } }] },
    "network-volumes": { networkVolumes: [{ id: "esp5gmxb9r", name: "disk", size: 600, dataCenter: "CA-MTL-1", type: "HIGH_PERFORMANCE" }], pagination: { hasNextPage: false } },
  }[kaynak];
  assert.ok(yanit, `beklenmeyen RunPod yolu: ${url}`);
  return Response.json(yanit);
}
