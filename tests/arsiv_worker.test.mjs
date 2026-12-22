// Video arşivi geçidi: yetki, parça gidiş dönüşü, yer sınırı, silme.
import assert from "node:assert/strict";
import { createHash, randomBytes } from "node:crypto";
import { test } from "node:test";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const SHA = "a".repeat(64);
const R = randomBytes(32).toString("hex");
const DAL = "claude/project-thread-x1";

function kur({ bitis = Date.now() / 1000 + 3600, kv = {} } = {}) {
  const depo = new Map(Object.entries(kv));
  const env = {
    RUNPOD_API_KEY: "K",
    CHAT_MEMORY: {
      get: async (k) => (depo.has(k) ? new Response(depo.get(k).v).body : null),
      put: async (k, v, o) => void depo.set(k, { v: Buffer.from(await new Response(v).arrayBuffer()), metadata: o?.metadata }),
      delete: async (k) => void depo.delete(k),
      // sayfalı liste: gerçek KV de tek seferde hepsini vermez
      list: async ({ prefix, cursor = 0 }) => {
        const hepsi = [...depo].filter(([k]) => k.startsWith(prefix)).map(([name, d]) => ({ name, metadata: d.metadata }));
        return { keys: hepsi.slice(cursor, cursor + 2), list_complete: cursor + 2 >= hepsi.length, cursor: cursor + 2 };
      },
    },
  };
  const istenen = [];
  globalThis.fetch = async (url) => {
    istenen.push(String(url));
    const h = createHash("sha256").update(R).digest("hex");
    return String(url).endsWith(`/refs/heads/${DAL}/.arsiv/${h}.txt`) ? new Response(String(bitis)) : new Response("", { status: 404 });
  };
  const iste = (yol, method, headers, body) => worker.fetch(new Request("https://w" + yol, {
    method, body, headers: { ...headers, ...(body ? { "content-length": String(body.length) } : {}) },
  }), env, {});
  return { depo, istenen, pod: (y, m, b) => iste(y, m, { "x-mert-key": "K" }, b), oku: (y, m = "GET", b = `${DAL}:${R}`) => iste(y, m, { authorization: `Bearer ${b}` }), iste };
}
const bilgi = (x = {}) => JSON.stringify({ ad: "v.mp4", boyut: 6, parca: 2, sha256: SHA, ...x });

test("pod yazar, oturum bayt bayt aynısını okur, sonra siler", async () => {
  const a = kur();
  assert.equal((await a.pod("/arsiv/is1", "POST", bilgi())).status, 200);
  assert.equal((await a.pod("/arsiv/is1/0", "PUT", "abc")).status, 200);
  assert.equal((await a.pod("/arsiv/is1/1", "PUT", "def")).status, 200);
  assert.equal((await (await a.oku("/arsiv")).json()).videolar[0].tamam, false);
  await a.pod("/arsiv/is1", "POST", bilgi({ tamam: true }));
  assert.deepEqual((await (await a.oku("/arsiv")).json()).videolar, [{ id: "is1", boyut: 6, parca: 2, tamam: true }]);
  assert.equal(await (await a.oku("/arsiv/is1/0")).text() + await (await a.oku("/arsiv/is1/1")).text(), "abcdef");
  assert.equal((await a.oku("/arsiv/is1", "DELETE")).status, 200);
  assert.equal(a.depo.size, 0);
});

test("izinsiz, süresi dolmuş, başka daldan ya da başka R ile okunamaz", async () => {
  const a = kur();
  assert.equal((await a.iste("/arsiv", "GET", {})).status, 401);
  assert.equal((await a.iste("/arsiv", "GET", { "x-mert-key": "yanlis" })).status, 401);
  assert.equal((await a.oku("/arsiv", "GET", `${DAL}:${"z".repeat(64)}`)).status, 401);
  for (const dal of ["main", "pull/9/head", "claude/../main", "claude/a/b"]) assert.equal((await a.oku("/arsiv", "GET", `${dal}:${R}`)).status, 401);
  assert.equal((await kur({ bitis: Date.now() / 1000 - 1 }).oku("/arsiv")).status, 401);
  assert.equal((await kur({ bitis: Date.now() / 1000 + 9e6 }).oku("/arsiv")).status, 401);
});

test("okuma izni yazamaz, pod anahtarı silemez", async () => {
  const a = kur();
  assert.equal((await a.oku("/arsiv/is1", "POST")).status, 405);
  assert.equal((await a.pod("/arsiv/is1", "DELETE")).status, 405);
});

test("botun KV alanı dolmaz: toplam sınırı aşan video reddedilir, öncekiler durur", async () => {
  const a = kur();
  assert.equal((await a.pod("/arsiv/b1", "POST", bilgi({ boyut: 600 * 2 ** 20 }))).status, 200);
  assert.equal((await a.pod("/arsiv/b2", "POST", bilgi({ boyut: 200 * 2 ** 20 }))).status, 507);
  assert.equal((await a.pod("/arsiv/b1", "POST", bilgi({ boyut: 600 * 2 ** 20, tamam: true }))).status, 200);
  assert.equal(a.depo.size, 1);
});
